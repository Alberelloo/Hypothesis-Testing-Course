"""Тесты AI-30 (specs/AI-30.md, решение формана 1): варианты и ключ П4 по зерну генератора.

AI30-INV-1 паритет на seed = 2027 (критерий 1); INV-2 детерминизм build.py (критерий 2); INV-3 состав cells.toml
и nbexec без сети; INV-4 поля ключа вне CSV и валидность ключей (критерии 3, 6); INV-5 отбор accept() и
исчерпание лимита (критерии 4, 5); INV-6 артефакты не в git, фикстура, ID банка (критерий 7); INV-7 (slow) доля
принятых на N = 200 (критерий 5). Медленные (> 60 с) помечены `slow`.
"""
import contextlib
import csv
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import textwrap
import time
import tomllib
from pathlib import Path

import jsonschema
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
AI = ROOT / "ai-track"
sys.path.insert(0, str(AI))
from grader.compare import check_key  # noqa: E402
from variants.common.nbexec import load_notebook, run_cells, strip_magics  # noqa: E402
from variants.p4 import build as B  # noqa: E402
from variants.p4.make_key import KNOWN_ERRORS_PATH, TASK_ID, make_key, reference_values, task_fields  # noqa: E402

import later_edits as le  # noqa: E402  (ENV-25b: записи поздних правок)

BUILD = AI / "variants" / "p4" / "build.py"
CELLS = AI / "variants" / "p4" / "cells.toml"
FIXTURE = AI / "fixtures" / "variants-p4"
CONTRACTS = AI / "contracts"
KEY_SCHEMA = json.loads((CONTRACTS / "variant-key.schema.json").read_text(encoding="utf-8"))
ROW_SCHEMA = json.loads((CONTRACTS / "registry-row.schema.json").read_text(encoding="utf-8"))
TASK_SCHEMA = json.loads((CONTRACTS / "task.schema.json").read_text(encoding="utf-8"))
COURSE = ROOT / "1. Дизайн и анализ экспериментов"
BANK = COURSE / "bank"
CSV_COLUMNS = ["user_id", "date", "group", "booked", "revenue", "cancelled"]
FIXTURE_FIRST_LINE = "ФИКСТУРА — не рабочий вариант: entropy публична, ключ восстанавливается из кода."
ENTROPY_FIRST_ACCEPTED = 20261330      # первый кандидат этой энтропии принят — быстрая сборка с --n-accepted 1
BASE = "d74dd70"
MC_RE = re.compile(r"\*ID:\* `(MC-[a-z]+-[1-5][a-d])`")


def _p4_dir() -> Path:
    found = sorted(ROOT.glob("*/П4. */"))
    assert len(found) == 1, found
    return found[0]


def _nb():
    return load_notebook(_p4_dir() / "practice.ipynb")


def _cell(nb, cell_id):
    return next(c for c in nb["cells"] if c.get("id") == cell_id)


def _run(out, *extra, entropy=ENTROPY_FIRST_ACCEPTED, n=1):
    return subprocess.run([sys.executable, str(BUILD), "--out", str(out), "--n-accepted", str(n),
                           "--entropy", str(entropy), *extra],
                          capture_output=True, text=True, cwd=str(out.parent))


def _tree(d):
    return {str(p.relative_to(d)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(d.rglob("*")) if p.is_file()}


def _registry(d):
    with open(d / "registry.csv", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


@pytest.fixture(scope="module")
def session(tmp_path_factory):
    return B.Session(tmp_path_factory.mktemp("p4session"))


@pytest.fixture(scope="module")
def default_ns(session):
    """Пространство имён ноутбука на данных по умолчанию (seed = 2027) и MCSE границ."""
    df = session.gen["generate"](session.gen["SEED"])
    ns, _ = session.namespace(df)
    session.run_data(session.cells["data"], ns)
    return ns, B.gst_mcse(ns)


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("p4build") / "out"
    r = _run(out, "--allow-dirty")
    assert r.returncode == 0, r.stderr
    assert str(ENTROPY_FIRST_ACCEPTED) not in r.stdout + r.stderr, "entropy напечатана"
    return out


# ---------------------------------------------------------------- AI30-INV-1 (критерий 1)
def test_inv_1_parity_default_seed(session, default_ns):
    ns, mcse = default_ns
    assert session.gen["SEED"] == 2027
    csv_default = (_p4_dir() / "data" / "hotdeals_ab.csv").read_bytes()
    assert (session.workdir / "data" / B.CSV_NAME).read_bytes() == csv_default, "CSV генератора ≠ файл по умолчанию"
    ok, reason = B.accept(ns, mcse)
    assert ok, reason
    key = make_key(ns, "v-000000000000", 2027, "0" * 40)
    ref = {f: next(iter(m.values()))["value"] for f, m in key["reference"].items()}
    assert ref["stop_day_gst"] == 6
    assert ref["harm_day"] == 20
    assert f"{100 * ref['ni_upper_min']:+.3f}" == "+0.297"
    assert ref["ni_upper_min_day"] == 11
    assert f"{ref['cancel_p1_d14']:.3f}" == "0.016"

    nb = _nb()
    # cell-086: таблица отчёта (text/plain) и строка вреда (stream)
    outs = _cell(nb, "cell-086")["outputs"]
    plain = "".join(next(o for o in outs if o["output_type"] == "execute_result")["data"]["text/plain"])
    with pd.option_context("display.width", 80, "display.max_columns", 20):
        assert repr(ns["report"]) == plain
    assert list(ns["report"].columns) == ["День 6", "День 14", "День 28"]
    for d in (6, 14, 28):
        assert ns["report"].loc["Конверсия, п.п.", f"День {d}"] == ns["status"](ns["msprt_full"], d, 100)
    stream = "".join(o["text"] if isinstance(o["text"], str) else "".join(o["text"])
                     for o in outs if o["output_type"] == "stream")
    assert stream == f"Вред по отменам виден с дня: {ns['harm_day']}\n"
    # q06-p4-ni-min: вывод ячейки посимвольно
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        run_cells(nb, ["q06-p4-ni-min"], session.workdir, namespace=dict(ns))
    expected = "".join("".join(o["text"]) for o in _cell(nb, "q06-p4-ni-min")["outputs"]
                       if o["output_type"] == "stream")
    assert buf.getvalue() == expected


# ---------------------------------------------------------------- AI30-INV-2 (критерий 2)
def test_inv_2_deterministic(tmp_path, built):
    out = tmp_path / "second"
    r = _run(out, "--allow-dirty")
    assert r.returncode == 0, r.stderr
    a, b = _tree(built), _tree(out)
    assert a and a == b
    assert any(k.endswith(".json") and k.startswith("keys/") for k in a)
    assert any(k.endswith(B.CSV_NAME) for k in a)


def test_inv_2_refuses_out_inside_repo():
    inside = ROOT / "ai-track" / "_ai30_out_should_not_exist"
    r = subprocess.run([sys.executable, str(BUILD), "--out", str(inside), "--n-accepted", "1", "--allow-dirty"],
                       capture_output=True, text=True)
    assert r.returncode == 2 and not inside.exists()


def test_inv_2_refuses_under_python_O(tmp_path):
    """Решение формана 2, п. 3: M0 опирается на assert генератора — под -O сборка отказывает (код 2)."""
    out = tmp_path / "out"
    r = subprocess.run([sys.executable, "-O", str(BUILD), "--out", str(out), "--n-accepted", "1", "--allow-dirty"],
                       capture_output=True, text=True, cwd=str(tmp_path))
    assert r.returncode == 2 and "-O" in r.stderr and not out.exists()


# ---------------------------------------------------------------- AI30-INV-3
def test_inv_3_cells_exist_code_no_stub():
    cfg = tomllib.loads(CELLS.read_text(encoding="utf-8"))
    nb = _nb()
    by_id = {c.get("id"): c for c in nb["cells"]}
    ids = cfg["plan"] + cfg["data"]
    assert len(ids) == len(set(ids))
    assert cfg["m1_gate"] in cfg["data"]
    for cid in ids:
        assert cid in by_id, f"нет ячейки {cid}"
        assert by_id[cid]["cell_type"] == "code", cid
        assert "NotImplementedError" not in "".join(by_id[cid]["source"]), cid


def test_inv_3_strip_magics():
    src = "x = 1\n    %matplotlib inline\n!pip install foo\ny = '%s' % x"
    assert strip_magics(src) == "x = 1\n    pass\npass\ny = '%s' % x"


_GUARD = textwrap.dedent('''
    import socket, sys
    class _NoSocket:
        def __init__(self, *a, **k):
            raise RuntimeError("socket.socket: сетевой вызов запрещён")
    socket.socket = _NoSocket
    try:
        socket.socket()
    except RuntimeError:
        pass
    else:
        raise SystemExit("подмена socket.socket не действует")
    sys.path.insert(0, sys.argv[1])
    import tempfile
    from pathlib import Path
    from variants.p4 import build as B
    s = B.Session(Path(tempfile.mkdtemp()))
    assert (s.course / "data" / "hotdeals_ab.csv").exists()
    c = s.evaluate(s.gen["SEED"])
    print("OK", c.accepted, c.reason)
''')


def test_inv_3_nbexec_no_network():
    r = subprocess.run([sys.executable, "-c", _GUARD, str(AI)], capture_output=True, text=True, cwd=str(ROOT))
    assert r.returncode == 0, r.stderr[-2000:]
    assert "OK True" in r.stdout


# ---------------------------------------------------------------- AI30-INV-4 (критерии 3, 6)
def _check_tree(d, with_csv):
    task = json.loads((FIXTURE / "task.json").read_text(encoding="utf-8"))
    jsonschema.validate(task, TASK_SCHEMA)
    assert task["fields"] == task_fields()
    rows = _registry(d)
    assert rows
    for row in rows:
        jsonschema.validate(row, ROW_SCHEMA)
    accepted = {r["variant_id"] for r in rows if r["status"] == "accepted"}
    keys = sorted((d / "keys" / TASK_ID).glob("*.json"))
    assert {k.stem for k in keys} == accepted and accepted
    for k in keys:
        key = json.loads(k.read_text(encoding="utf-8"))
        jsonschema.validate(key, KEY_SCHEMA)
        assert check_key(task, key) == []
        assert set(key["reference"]) == {f["name"] for f in task["fields"]}
        names = set(key["reference"]) | set(key["dgp_truth"])
        assert not names & set(CSV_COLUMNS)
        assert all(v is True for v in key["self_checks"].values())
        data_dir = d / "data" / k.stem
        assert not [p for p in data_dir.rglob("*") if p.name.startswith(("key", "truth"))]
        manifest = json.loads((data_dir / "manifest.json").read_text(encoding="utf-8"))
        assert [m["path"] for m in manifest] == [f"data/{B.CSV_NAME}"]
        if with_csv:
            csv_path = data_dir / B.CSV_NAME
            assert hashlib.sha256(csv_path.read_bytes()).hexdigest() == manifest[0]["sha256"]
            df = pd.read_csv(csv_path)
            assert list(df.columns) == CSV_COLUMNS and len(df) == manifest[0]["rows"]
        else:
            assert not list(data_dir.glob("*.csv"))


def test_inv_4_fixture():
    _check_tree(FIXTURE, with_csv=False)
    task = json.loads((FIXTURE / "task.json").read_text(encoding="utf-8"))
    vid = task["variant_id"]
    assert task["data"] == json.loads((FIXTURE / "data" / vid / "manifest.json").read_text(encoding="utf-8"))


def test_inv_4_fresh_build(built):
    _check_tree(built, with_csv=True)


# ---------------------------------------------------------------- AI30-INV-5 (критерии 4, 5)
def test_inv_5_accept_m2_shifted_bound(default_ns):
    ns, mcse = default_ns
    stop = B.stop_day(ns)
    g = ns["gst_conv"].copy()
    g.loc[stop, "bound"] = abs(g.loc[stop, "z"])
    g.loc[stop, "crossed"] = True
    ok, reason = B.accept({**ns, "gst_conv": g}, mcse)
    assert not ok and reason.startswith("M2: observed="), reason


def test_inv_5_accept_m1_range(default_ns):
    """M1 (решение формана 2): день остановки есть и в [2; 13]; иначе причина M1."""
    ns, mcse = default_ns
    g = ns["gst_conv"].copy()
    g["crossed"] = False
    assert B.accept({**ns, "gst_conv": g}, mcse) == (False, "M1: observed=None")
    g.loc[g.index[-1], "crossed"] = True
    assert B.accept({**ns, "gst_conv": g}, mcse) == (False, "M1: observed=14")
    assert (B.MIN_STOP_DAY, B.MAX_STOP_DAY) == (2, 13)


def test_inv_5_accept_m4_no_harm(default_ns):
    ns, mcse = default_ns
    ok, reason = B.accept({**ns, "harm_day": None}, mcse)
    assert (ok, reason) == (False, "M4: observed=None")


def test_inv_5_accept_c3(default_ns):
    ns, mcse = default_ns
    raw = ns["_raw"].copy()
    raw.loc[raw["group"] == "B", "cancelled"] = 0
    ok, reason = B.accept({**ns, "_raw": raw}, mcse)
    assert not ok and reason.startswith("C3"), reason
    assert B.check_name(reason) == "M0"


def test_inv_5_exhaustion_exit_2(tmp_path, monkeypatch):
    calls = []

    def reject(ns, mcse):
        calls.append(1)
        return False, "M8: observed=0"

    monkeypatch.setattr(B, "accept", reject)
    out = tmp_path / "out"
    code = B.main(["--out", str(out), "--n-accepted", "1", "--max-candidates", "1",
                   "--entropy", str(ENTROPY_FIRST_ACCEPTED), "--allow-dirty"])
    assert code == 2 and calls == [1]
    rows = _registry(out)
    assert len(rows) == 1 and rows[0]["status"] == "rejected" and rows[0]["reason"] == "M8: observed=0"


def test_inv_5_summary_lines_have_ci():
    cands = [B.Candidate(1, False, "M1: observed=9", seconds=1.0), B.Candidate(2, False, "C3: x", seconds=2.0)]
    lines = B.summary_lines(cands, [])
    assert lines[0].startswith("принято: 0/2 = 0.000 [0.000; ")
    for name in B.CHECK_NAMES:
        assert any(line.startswith(f"отбраковано по {name}: ") and "[" in line for line in lines), name
    assert any(line.startswith("отбраковано по M0: 1/2") for line in lines)


# ---------------------------------------------------------------- AI30-INV-6 (критерий 7)
def test_inv_6_artifacts_not_in_git():
    files = subprocess.run(["git", "-C", str(ROOT), "ls-files"], check=True, capture_output=True,
                           text=True).stdout.splitlines()
    bad = [f for f in files if not f.startswith("ai-track/fixtures/")
           and (f.endswith("registry.csv") or re.search(r"keys/.*\.json$", f))]
    assert not bad, bad
    assert not [f for f in files if f.startswith("ai-track/fixtures/variants-p4/") and f.endswith(".csv")
                and not f.endswith("registry.csv")]
    # ENV-25b: practice.ipynb после базы менял только блок ENV-09e-p4 (3ea4960; запись P4_LATER_EDITS в test_AI_31):
    # README.md и data/*.csv П4 записей не имеют и строго равны базе, состав папки — как в базе.
    p4 = _p4_dir().relative_to(ROOT).as_posix()
    assert le.tracked(p4 + "/") == le.tracked(p4 + "/", BASE), "состав файлов П4 изменился"
    watched = [f for f in le.tracked(p4 + "/") if f.endswith(("practice.ipynb", "README.md"))
               or "/data/" in f and f.endswith(".csv")]
    assert watched and f"{p4}/practice.ipynb" in watched, watched
    errs = le.untouched_errors(BASE, watched, {f"{p4}/practice.ipynb": "ENV-09e"},
                               os.environ.get("AI31_LATER_FROM", "HEAD"))
    assert not errs, "\n".join(errs)


def test_inv_6_p4_record_detector_is_red():
    """ENV-25b (детектор INV-6): правка README.md или data/*.csv П4 в памяти — красная и называет файл; без записи
    (родитель коммита ENV-09e-p4) красная по practice.ipynb. Защита самого слоя — test_AI_31."""
    p4 = _p4_dir().relative_to(ROOT).as_posix()
    rels = [f for f in le.tracked(p4 + "/") if f.endswith(("practice.ipynb", "README.md"))
            or "/data/" in f and f.endswith(".csv")]
    edits = {f"{p4}/practice.ipynb": "ENV-09e"}
    assert le.untouched_errors(BASE, rels, edits, "HEAD") == []
    for rel in (f"{p4}/README.md", *[f for f in rels if f.endswith(".csv")]):
        errs = le.untouched_errors(BASE, rels, edits, "HEAD", {rel: le.rev_text(BASE, rel) + "\nправка\n"})
        assert errs == [f"{rel}: изменён относительно базы {BASE}"], (rel, errs)
    nb_rel = f"{p4}/practice.ipynb"
    sha = le.named_commits(nb_rel, BASE, "ENV-09e", "HEAD")[0][0]
    parent = le.git("rev-parse", f"{sha}^").decode().strip()
    errs = le.untouched_errors(BASE, rels, edits, parent)
    assert errs == [f"{nb_rel}: изменён относительно базы {BASE}, санкционированной записи нет"], errs


def test_inv_6_fixture_readme_and_entropy():
    text = (FIXTURE / "README.md").read_text(encoding="utf-8")
    assert text.split("\n", 1)[0] == FIXTURE_FIRST_LINE
    m = re.search(r"--entropy (\d+)", text)
    assert m and int(m.group(1)) != 2027


def test_inv_6_known_error_ids_in_bank():
    ids = set()
    for p in BANK.glob("*.md"):
        ids |= set(MC_RE.findall(p.read_text(encoding="utf-8")))
    errs = tomllib.loads(KNOWN_ERRORS_PATH.read_text(encoding="utf-8"))
    assert errs
    assert any(e["field"] == "ni_upper_min" for e in errs.values())
    for e in errs.values():
        assert e["misconception_id"] in ids, e


def test_inv_5_cost_criterion_and_budget():
    """Решение формана 3: STOP по t̄/p_lo > max_minutes_per_variant; лимит кандидатов по умолчанию — из бюджета."""
    budget = tomllib.loads((AI / "variants" / "p4" / "build.toml").read_text(encoding="utf-8"))
    assert budget == B.load_budget() and budget["max_minutes_per_variant"] == 60
    assert B.default_max_candidates(1, budget) == -(-60 * 60 // budget["seconds_per_candidate_ref"])
    cands = [B.Candidate(i, i < 3, "" if i < 3 else "M3: observed=0.1", seconds=6.0) for i in range(200)]
    c = B.cost(cands, [(None, x) for x in cands if x.accepted], budget)
    lo, _ = B.proportion_ci(3, 200, 0.95, "clopper-pearson")
    assert c["p_lo"] == lo and abs(c["upper_s"] - 6.0 / lo) < 1e-9 and not c["stop"]
    none = [B.Candidate(i, False, "M3: observed=0.1", seconds=6.0) for i in range(200)]
    c0 = B.cost(none, [], budget)
    assert c0["stop"] and c0["upper_s"] == float("inf")
    lines = B.summary_lines(none, [], 30, budget)
    assert any(line.startswith("стоимость на принятый вариант:") for line in lines)
    assert any(line.startswith("на N = 30:") for line in lines)
    assert any(line.startswith("STOP:") for line in lines)


# ---------------------------------------------------------------- AI30-INV-7 (slow, критерий 5, решение формана 3)
@pytest.mark.slow
def test_inv_7_acceptance_rate_200(session):
    t0 = time.perf_counter()
    rows, accepted, cands = B.make_variants(777001, 200, 200, session)
    elapsed = time.perf_counter() - t0
    assert len(cands) == 200 and len(rows) == 200
    budget = B.load_budget()
    lines = B.summary_lines(cands, accepted, 30, budget)
    print("\n".join(lines))
    print(f"всего {elapsed:.0f} с на 200 кандидатов")
    c = B.cost(cands, accepted, budget)
    assert not c["stop"], (f"STOP: t̄/p_lo = {c['upper_s'] / 60:.1f} мин > "
                           f"{budget['max_minutes_per_variant']} мин на вариант")
