"""AI-24c (specs/AI-24c.md): построители ключей make_key.py, нормальное приближение MC-долей, доработки AI-27.

AI24c-INV-1 (структурный: нет key*.py, есть make_key.py, нет ссылок на старые модули),
AI24c-INV-2 (normal_approx_ok на границах; отбраковка П5-кандидата с причиной),
AI24c-INV-3 (П3 на ТЕСТОВОЙ синтетической панели: nb_assert, tolerated, self_checks.mc_normal_approx),
AI24c-INV-4 (тексты), AI24c-INV-5 (фикстуры ключей изменились только на self_checks.mc_normal_approx),
дополнение формана (по ревью AI-30): STOP сборки П4 — ненулевой код.
"""
import copy
import csv
import dataclasses
import json
import re
import subprocess
import sys
from pathlib import Path

import jsonschema
import pytest

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
from _ai_p3_panels import network_blocked  # noqa: E402

ROOT = TESTS.parent
AI = ROOT / "ai-track"
sys.path.insert(0, str(AI))
from engine.core import build_variant  # noqa: E402
from engine.packs.ecom import PACK  # noqa: E402
from variants.common.mc import MC_NORMAL_MIN, normal_approx_ok  # noqa: E402
from variants.p3 import build as B3  # noqa: E402
from variants.p3 import make_key as K3  # noqa: E402
from variants.p4 import build as B4  # noqa: E402
from variants.p5 import build as B5  # noqa: E402
from variants.p5 import make_key as K5  # noqa: E402

ROW_SCHEMA = json.loads((AI / "contracts" / "registry-row.schema.json").read_text(encoding="utf-8"))
OLD_REF = re.compile(r"variants[./]p[345][./]key(\.py|\b)(?!build)")
P5_FIXTURE = AI / "fixtures" / "engine-p5"
P3_FIXTURE = AI / "fixtures" / "variants-p3"
P5_ENTROPY = 20261207
P3_ENTROPY = 20261209
P3_PANEL_SEED = 7
MC_KEY = "mc_normal_approx"
# ENV-37d-fix2: build.main П3 (B3) идёт через make_key.open_panel → weekly_panel старого generate_pilots.py и
# панель Rossmann; 2429754 (ENV-37d) удалил генератор, cell-006 читает sales.csv/stores.csv. INV-3a/3b (сборка П3 на
# синтетической панели) ждут редизайна варианта — отдельная задача; остальные инварианты AI-24c не затронуты.
VARIANT_REDESIGN = ("ENV-37d-fix2: вариант П3 AI-трека построен на удалённых в 2429754 generate_pilots.py/pilot_stores.csv "
                    "и kagglehub-панели; нужен редизайн под data/generate_data.py — отдельная задача")


def _registry(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


# ---------------------------------------------------------------- AI24c-INV-1
def test_inv1_no_key_modules_and_no_old_refs():
    # файлы, как test_AI_10 INV-1 (каталоги fixtures/key, */keys — не модули; решение формана 2)
    assert [str(p) for p in AI.rglob("key*") if p.is_file() and "__pycache__" not in p.parts] == []
    for pn in ("p3", "p4", "p5"):
        assert (AI / "variants" / pn / "make_key.py").exists(), pn
    files = [p for ext in ("py", "md", "toml") for p in AI.rglob(f"*.{ext}") if "__pycache__" not in p.parts]
    files += sorted(TESTS.glob("test_AI_*.py"))
    hits = []
    for p in files:
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if OLD_REF.search(line):
                hits.append(f"{p.relative_to(ROOT)}:{i}")
    assert hits == []


def test_inv1_detector():
    old = "key"   # склейка: сам тест не должен содержать старых ссылок (его тоже сканирует INV-1)
    for bad in (f"from variants.p5.{old} import X", f"variants/p3/{old}.py", f"import variants.p4.{old}"):
        assert OLD_REF.search(bad), bad
    for ok in ("from variants.p5.make_key import X", "variants/p3/make_key.py"):
        assert not OLD_REF.search(ok), ok


# ---------------------------------------------------------------- AI24c-INV-2
def test_inv2_normal_approx_boundaries():
    m = MC_NORMAL_MIN
    r = 100 * m
    table = [
        ((m / r, r), True),                      # R·p = MIN ровно
        (((m - 0.1) / r, r), False),             # R·p чуть меньше MIN
        ((1 - m / r, r), True),                  # R(1−p) = MIN
        ((1 - (m - 1) / r, r), False),           # R(1−p) < MIN
        ((0.5, 2 * m - 1), False),               # R·p = R(1−p) < MIN
    ]
    for (p, reps), expected in table:
        assert normal_approx_ok(p, reps) is expected, (p, reps)


def _p5_bad_variant():
    """Принятый вариант фикстуры П5 с подменённой истиной: placebo_naive_rate, при которой R(1−p) < MIN."""
    rows = _registry(P5_FIXTURE / "registry.csv")
    seed = int(next(r["seed"] for r in rows if r["status"] == "accepted"))
    v = build_variant(PACK, B5.SCENARIO, seed)
    assert v.accepted
    reps = int(v.truth["placebo_reps"])
    truth = {**v.truth, "placebo_naive_rate": 1 - (MC_NORMAL_MIN / 2) / reps}
    return dataclasses.replace(v, truth=truth), v


def test_inv2_p5_make_key_refuses():
    bad, good = _p5_bad_variant()
    key = K5.make_key(good, "v-000000000001", "0" * 40)
    assert key["self_checks"][MC_KEY] is True
    with pytest.raises(ValueError, match=MC_KEY) as e:
        K5.make_key(bad, "v-000000000001", "0" * 40)
    assert "placebo_naive_rate" in str(e.value)


def test_inv2_p5_make_variants_rejects(monkeypatch):
    bad, _ = _p5_bad_variant()
    monkeypatch.setattr(B5, "build_variant", lambda *a, **k: bad)
    rows, accepted = B5.make_variants(P5_ENTROPY, 1, 1)
    assert accepted == [] and len(rows) == 1
    (row,) = rows
    assert row["status"] == "rejected" and row["reason"] == f"{MC_KEY}: placebo_naive_rate"
    jsonschema.validate(row, ROW_SCHEMA)


# ---------------------------------------------------------------- AI24c-INV-3
def _append_assert(panel, cell):
    nb = copy.deepcopy(panel.nb)
    c = next(c for c in nb["cells"] if c.get("id") == cell)
    c["source"] = list(c["source"]) + ["\nassert False, 'AI-24c: подложенный срыв'\n"]
    return dataclasses.replace(panel, nb=nb)


def _p3_main(tmp_path, monkeypatch, stage, cell, first_only):
    """build.main П3 на синтетической панели без scikit-learn; в ячейку `cell` этапа `stage` подложен assert."""
    monkeypatch.setattr(K3, "sklearn_available", lambda: False)
    orig = getattr(K3, stage)
    calls = []

    def patched(panel, *args, **kwargs):
        calls.append(1)
        if not first_only or len(calls) == 1:
            panel = _append_assert(panel, cell)
        return orig(panel, *args, **kwargs)

    monkeypatch.setattr(K3, stage, patched)
    out = tmp_path / "out"
    with network_blocked():
        code = B3.main(["--out", str(out), "--n-accepted", "1", "--max-candidates", "10", "--entropy",
                        str(P3_ENTROPY), "--synthetic-panel", str(P3_PANEL_SEED), "--allow-dirty"])
    rows = _registry(out / "registry.csv")
    for r in rows:
        jsonschema.validate(r, ROW_SCHEMA)
    return code, rows, out


@pytest.mark.skip(reason=VARIANT_REDESIGN)
def test_inv3a_key_cell_assert_rejects_candidate(tmp_path, monkeypatch):
    code, rows, _ = _p3_main(tmp_path, monkeypatch, "run_key_cells", "cell-098", first_only=True)
    assert code == 0
    assert rows[0]["status"] == "rejected" and rows[0]["reason"].startswith("nb_assert:cell-098"), rows[0]
    assert sum(r["status"] == "accepted" for r in rows) == 1
    assert B3.rejection_counts(rows).get("nb_assert") == 1


@pytest.mark.skip(reason=VARIANT_REDESIGN)
def test_inv3b_tolerated_assert_in_reason(tmp_path, monkeypatch):
    code, rows, out = _p3_main(tmp_path, monkeypatch, "run_candidate", "cell-045", first_only=False)
    assert code == 0
    acc = [r for r in rows if r["status"] == "accepted"]
    assert len(acc) == 1, acc
    (mark,) = [part for part in acc[0]["reason"].split("; ") if part.startswith("tolerated:")]
    assert "cell-045" in mark.removeprefix("tolerated:").split(","), acc[0]["reason"]
    (key_path,) = (out / "keys" / K3.TASK_ID).glob("*.json")
    key = json.loads(key_path.read_text(encoding="utf-8"))
    assert key["self_checks"][K3.ADV_FLAG] is False and MC_KEY not in key["self_checks"]


def test_inv3c_p3_key_mc_flag_matches_rule():
    (key_path,) = (P3_FIXTURE / "keys" / K3.TASK_ID).glob("*.json")
    key = json.loads(key_path.read_text(encoding="utf-8"))
    assert key["self_checks"][K3.ADV_FLAG] is True
    (ref,) = key["reference"]["adv_perm_p"].values()
    assert key["self_checks"][MC_KEY] is normal_approx_ok(ref["value"], K3.ADV_REPS)


def test_inv3c_with_tolerated():
    assert B3._with_tolerated("", ()) == ""
    assert B3._with_tolerated("", ("cell-012", "cell-045")) == "tolerated:cell-012,cell-045"
    assert B3._with_tolerated("x", ("cell-045",)) == "x; tolerated:cell-045"


# ---------------------------------------------------------------- AI24c-INV-4
def test_inv4_texts():
    grader = (AI / "grader" / "README.md").read_text(encoding="utf-8")
    assert "П5 — отбраковка варианта" in grader and "self_checks.mc_normal_approx" in grader
    teacher = (AI / "cases" / "p5-group" / "teacher.md").read_text(encoding="utf-8").splitlines()
    rate_rows = [line for line in teacher if re.match(r"\| `placebo_\w+_rate`", line)]
    assert len(rate_rows) == 3 and all("make_key.py" in line for line in rate_rows)
    p3 = (AI / "variants" / "p3" / "README.md").read_text(encoding="utf-8")
    assert "Клоппера–Пирсона" in p3 and "< 0.02" in p3
    (m3,) = [line for line in p3.splitlines() if line.startswith("| M3 |")]
    assert "cell-078" in m3 and "cell-103" in m3
    (doc_m3,) = [line for line in K3.accept.__doc__.splitlines() if line.strip().startswith("M3")]
    assert "cell-078" in doc_m3 and "cell-103" in doc_m3
    p4 = (AI / "variants" / "p4" / "README.md").read_text(encoding="utf-8")
    assert "MC-долей нет, проверка не нужна" in p4 and "0.3–4.3 %" in p4


# ---------------------------------------------------------------- AI24c-INV-5
def _git_out(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout


def fixture_key_diffs(repo, fixture_rel, grep="^AI-24c:"):
    """Ключи фикстуры `fixture_rel` на последнем коммите задачи, менявшем её, против BASE24C.

    BASE24C — родитель самого раннего коммита `grep`. Сравниваются версии из git (`git show <commit>:path`), а не
    рабочее дерево: позднейшие законные правки фикстуры другими задачами (например, AI-41) тест не задевают.
    Отличие допускается только в `self_checks.mc_normal_approx` (= true) и `generator.commit`. → список ошибок.
    Нет коммитов задачи или ни один не менял фикстуру — `LookupError` (явный отказ, а не «HEAD»).
    """
    commits = _git_out(repo, "log", "--format=%H", "--grep", grep).split()
    if not commits:
        raise LookupError(f"нет коммитов {grep!r}: сверять нечего")
    base = _git_out(repo, "rev-parse", f"{commits[-1]}^").strip()
    touched = _git_out(repo, "log", "-1", "--format=%H", "--grep", grep, "--", f"{fixture_rel}/keys").split()
    if not touched:
        raise LookupError(f"коммиты {grep!r} не меняли {fixture_rel}/keys")
    task = touched[0]
    keys = [k for k in _git_out(repo, "ls-tree", "-r", "--name-only", task, "--", f"{fixture_rel}/keys").split()
            if k.endswith(".json")]
    if not keys:
        return [f"{fixture_rel}/keys: нет ключей на {task}"]
    errors = []
    for rel in keys:
        old = json.loads(_git_out(repo, "show", f"{base}:{rel}"))
        new = json.loads(_git_out(repo, "show", f"{task}:{rel}"))
        if new.get("self_checks", {}).pop(MC_KEY, None) is not True:
            errors.append(f"{rel}: нет self_checks.{MC_KEY} = true")
        old.get("generator", {}).pop("commit", None)
        new.get("generator", {}).pop("commit", None)
        if new != old:
            errors.append(f"{rel}: отличие сверх {MC_KEY} и generator.commit")
    return errors


@pytest.mark.parametrize("fixture", [P5_FIXTURE, P3_FIXTURE], ids=["p5", "p3"])
def test_inv5_fixture_keys_only_mc_flag(fixture):
    """Отличие ключей фикстуры на коммите AI-24c от BASE24C — только mc_normal_approx (и generator.commit)."""
    assert fixture_key_diffs(ROOT, fixture.relative_to(ROOT).as_posix()) == []


def _witness_repo(tmp_path, task_key, extra=None):
    """Временный репозиторий: база (ключ без флага) → коммит «AI-24c:» с `task_key` → [коммит `extra`]."""
    repo = tmp_path / "repo"
    keys = repo / "fx" / "keys"
    keys.mkdir(parents=True)
    git = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    base_key = {"generator": {"commit": "a" * 40}, "self_checks": {"C0": True}, "reference": {"x": 1}}
    (keys / "v.json").write_text(json.dumps(base_key), encoding="utf-8")
    subprocess.run(git + ["add", "-A"], check=True)
    subprocess.run(git + ["commit", "-q", "-m", "база"], check=True)
    (keys / "v.json").write_text(json.dumps(task_key), encoding="utf-8")
    subprocess.run(git + ["commit", "-q", "-am", "AI-24c: ключи"], check=True)
    if extra is not None:
        (keys / "v.json").write_text(json.dumps(extra), encoding="utf-8")
        subprocess.run(git + ["commit", "-q", "-am", "AI-41: known_errors"], check=True)
    return repo, keys / "v.json"


def test_inv5_witness(tmp_path):
    """Свидетель: правки рабочего дерева и позднейших задач не влияют; подмена на коммите AI-24c — ловится."""
    good = {"generator": {"commit": "b" * 40}, "self_checks": {"C0": True, MC_KEY: True}, "reference": {"x": 1}}
    later = {**good, "known_errors": [{"misconception_id": "MC-trust-5b"}]}
    repo, key = _witness_repo(tmp_path / "ok", good, extra=later)
    key.write_text(json.dumps({"сломано": True}), encoding="utf-8")       # рабочее дерево
    assert fixture_key_diffs(repo, "fx") == []
    bad = {**good, "reference": {"x": 2}}
    repo, _ = _witness_repo(tmp_path / "bad", bad)
    assert fixture_key_diffs(repo, "fx") != []
    no_flag = {**good, "self_checks": {"C0": True}}
    repo, _ = _witness_repo(tmp_path / "noflag", no_flag)
    assert fixture_key_diffs(repo, "fx") != []
    with pytest.raises(LookupError):
        fixture_key_diffs(repo, "fx", grep="^AI-99x:")


# ---------------------------------------------------------------- дополнение формана: STOP П4
def test_p4_stop_nonzero_exit(tmp_path, monkeypatch):
    class _Session:
        def __init__(self, *a, **k):
            pass

    cand = [B4.Candidate.__new__(B4.Candidate)]
    monkeypatch.setattr(B4, "Session", _Session)
    monkeypatch.setattr(B4, "make_variants", lambda *a, **k: ([], [("v-000000000001", None)], cand))
    monkeypatch.setattr(B4, "write_outputs", lambda *a, **k: None)
    monkeypatch.setattr(B4, "summary_lines", lambda *a, **k: [])
    monkeypatch.setattr(B4, "cost", lambda *a, **k: {"stop": True})
    code = B4.main(["--out", str(tmp_path / "out"), "--n-accepted", "1", "--allow-dirty"])
    assert code == B4.EXIT_STOP and code != 0
    monkeypatch.setattr(B4, "cost", lambda *a, **k: {"stop": False})
    assert B4.main(["--out", str(tmp_path / "out"), "--n-accepted", "1", "--allow-dirty"]) == 0
