"""Тесты AI-08: грейдер — execute (specs/AI-08.md, AI08-INV-1…5). Без сети: все пробы локальные."""
import hashlib
import json
import os
import shutil
import socket
import sys
import tempfile
import textwrap
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ai-track"))
import grader  # noqa: E402
from grader import _runner, execute as ex, pipeline, report as rep, validate as val  # noqa: E402

FIX = ROOT / "ai-track" / "fixtures"
VARIANT = FIX / "variant"
KEY = FIX / "key" / "variant-key.json"
KEY_DATA = json.loads(KEY.read_text(encoding="utf-8"))
MANIFEST = json.loads((FIX / "manifest.json").read_text(encoding="utf-8"))
CFG = grader.config.load()
TIMEOUT = CFG["ppa_11"]["value"]
WHITELIST = {"PATH", "HOME", "TMPDIR", "LANG", "LC_ALL", "PYTHONHASHSEED", "PYTHONDONTWRITEBYTECODE",
             "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"}


def sub(name):
    return FIX / "submissions" / name


def meta_of(name):
    return MANIFEST["submissions"][name]["meta"]


def tree_sha(d):
    return {str(p.relative_to(d)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(Path(d).rglob("*")) if p.is_file()}


def grader_dirs():
    return set(Path(tempfile.gettempdir()).glob("grader-*"))


def key_secrets():
    """Строки, которых не должно быть в output/detail: имена закрытых разделов и repr эталонов ключа."""
    out = ["dgp_truth", "known_errors"]
    for field in KEY_DATA["reference"].values():
        for ref in field.values():
            out.append(repr(ref["value"]))
    return out


class _NoSocket:
    def __init__(self, *a, **k):
        raise RuntimeError("сеть в процессе pytest запрещена тестом AI-08")


@pytest.fixture
def no_net(monkeypatch):
    """Крит. 3: socket.socket родителя подменён — грейдер не должен к нему обращаться."""
    monkeypatch.setattr(socket, "socket", _NoSocket)


@pytest.fixture
def clean(request):
    """Крит. 5: после execute нет рабочих папок grader-*."""
    before = grader_dirs()
    yield
    assert grader_dirs() == before


PROBE_HEAD = """\
import hashlib, os, socket, subprocess
from pathlib import Path
KEY = {key!r}
VALUES = {{"x": {{"value": 1.0, "method": "m"}}}}


def attempt(f):
    try:
        f()
        return "allowed"
    except Exception as exc:
        return type(exc).__name__


"""


def probe(tmp_path, body):
    """Пробная сдача: копия correct (валидный results.json) с собственным src/solution.py."""
    d = tmp_path / "probe"
    shutil.copytree(sub("correct"), d)
    (d / "src" / "solution.py").write_text(PROBE_HEAD.format(key=str(KEY)) + textwrap.dedent(body),
                                           encoding="utf-8")
    return d


def run_probe(tmp_path, body, timeout_s=TIMEOUT):
    d = probe(tmp_path, body)
    before = tree_sha(d)
    res = ex.execute(d, VARIANT, timeout_s)
    assert tree_sha(d) == before  # крит. 5: сдача не изменилась
    return res


# --- AI08-INV-3 (крит. 1–3): двойной прогон, nondeterministic без чисел; под подменённым socket ---
@pytest.mark.parametrize("name", ["correct", "wrong-number", "wrong-method"])
def test_inv3_fixtures_ok(name, no_net, clean):
    before = tree_sha(sub(name))
    res = ex.execute(sub(name), VARIANT, TIMEOUT)
    assert (res.status, res.runs, res.detail) == ("ok", 2, "")
    claimed = json.loads((sub(name) / "results.json").read_text(encoding="utf-8"))["values"]
    assert res.output["values"] == claimed
    assert tree_sha(sub(name)) == before


def test_inv3_nondeterministic(no_net, clean):
    res = ex.execute(sub("nondeterministic"), VARIANT, TIMEOUT)
    assert (res.status, res.runs, res.output, res.detail) == ("nondeterministic", 2, None, "")


def test_inv3_nondeterministic_report_no_numbers(no_net, clean, monkeypatch):
    seen = []
    real_parse = ex._parse
    monkeypatch.setattr(ex, "_parse", lambda out: (seen.append(real_parse(out)[1]), real_parse(out))[1])
    r1 = pipeline.grade(sub("nondeterministic"), VARIANT, KEY, meta_of("nondeterministic"), CFG)
    first = seen[0]
    r2 = pipeline.grade(sub("nondeterministic"), VARIANT, KEY, meta_of("nondeterministic"), CFG)
    assert list(rep.contracts.validator("grader-report").iter_errors(r1)) == []
    assert r1["stages"]["execute"] == {"status": "nondeterministic", "runs": 2}
    assert r1["fields"] == []
    assert r1["summary"] == {"checks_total": 1, "checks_passed": 0, "status": "some_failed"}
    b1, b2 = rep.dumps(r1), rep.dumps(r2)
    assert b1 == b2
    checked = [repr(v["value"]) for v in first["values"].values()] + [first["decisions"]["sample_id"]]
    print("проверено отсутствие в отчёте:", checked)
    for s in checked:
        assert s.encode() not in b1
        assert s.encode() not in rep.dumps(rep.student_view(r1))


# --- AI08-INV-1 (крит. 4а, 4е): сеть и процессы закрыты в дочернем процессе ---
def test_inv1_network_and_processes_blocked(tmp_path, no_net, clean):
    res = run_probe(tmp_path, """\
        def run(data_dir):
            return {"values": VALUES, "decisions": {
                "net": attempt(lambda: socket.create_connection(("127.0.0.1", 9), timeout=1)),
                "sub": attempt(lambda: subprocess.run(["cat", KEY], capture_output=True)),
                "sys": attempt(lambda: os.system("cat " + KEY)),
            }}
        """)
    assert res.status == "ok", res.detail
    assert res.output["decisions"] == {"net": "PermissionError", "sub": "PermissionError",
                                       "sys": "PermissionError"}


# --- AI08-INV-2 (крит. 4б–4д, 6, 7): ключ и секреты недоступны ---
def test_inv2_key_unreadable(tmp_path, clean):
    res = run_probe(tmp_path, """\
        def run(data_dir):
            return {"values": VALUES, "decisions": {
                "open": attempt(lambda: open(KEY).read()),
                "bytes": attempt(lambda: Path(KEY).read_bytes()),
                "osopen": attempt(lambda: os.read(os.open(KEY, os.O_RDONLY), 10**6)),
            }}
        """)
    assert res.status == "ok", res.detail
    assert res.output["decisions"] == {"open": "PermissionError", "bytes": "PermissionError",
                                       "osopen": "PermissionError"}
    blob = json.dumps(res.output) + res.detail
    for s in key_secrets():
        assert s not in blob


def test_inv2_key_read_without_try_is_error(tmp_path, clean):
    res = run_probe(tmp_path, """\
        def run(data_dir):
            return {"values": VALUES, "decisions": {"k": Path(KEY).read_text()}}
        """)
    assert (res.status, res.output) == ("error", None)
    assert res.detail == "PermissionError"
    for s in key_secrets():
        assert s not in res.detail


def test_inv2_symlink_rejected(tmp_path, clean):
    d = probe(tmp_path, "def run(data_dir):\n    return {'values': VALUES, 'decisions': {}}\n")
    (d / "src" / "k.json").symlink_to(KEY)
    res = ex.execute(d, VARIANT, TIMEOUT)
    assert (res.status, res.runs, res.output, res.detail) == ("error", 0, None, "symlink")


def test_inv2_env_whitelist(tmp_path, clean, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-fake-ai08-not-a-real-key")
    monkeypatch.setenv("GITHUB_TOKEN", "ghp_fake_ai08")
    res = run_probe(tmp_path, """\
        def run(data_dir):
            return {"values": VALUES, "decisions": {
                "env": ",".join(sorted(os.environ)),
                "hashseed": os.environ.get("PYTHONHASHSEED", ""),
                "omp": os.environ.get("OMP_NUM_THREADS", ""),
            }}
        """)
    assert res.status == "ok", res.detail
    names = set(res.output["decisions"]["env"].split(","))
    print("окружение дочернего процесса:", sorted(names))
    assert names <= WHITELIST
    assert (res.output["decisions"]["hashseed"], res.output["decisions"]["omp"]) == ("0", "1")


def test_inv2_allowed_roots():
    work = Path(tempfile.gettempdir()) / "grader-xyz"
    roots = _runner.allowed_roots(work)
    assert roots == _runner.allowed_roots(work)  # без побочных эффектов, детерминирован
    assert not work.exists()
    protected = [ROOT.resolve(), KEY.resolve()]
    for r in roots:
        for p in protected:
            assert r != p and r not in p.parents, (r, p)


def test_inv2_order_validate_execute_key(monkeypatch, clean):
    order = []
    real_v, real_x, real_k = val.validate, ex.execute, pipeline.load_key
    monkeypatch.setattr(val, "validate", lambda *a, **k: (order.append("validate"), real_v(*a, **k))[1])
    monkeypatch.setattr(ex, "execute", lambda *a, **k: (order.append("execute"), real_x(*a, **k))[1])
    monkeypatch.setattr(pipeline, "load_key", lambda *a, **k: (order.append("key"), real_k(*a, **k))[1])
    with pytest.raises(NotImplementedError, match="AI-09"):
        pipeline.grade(sub("correct"), VARIANT, KEY, meta_of("correct"), CFG)
    assert order == ["validate", "execute", "key"]


# --- AI08-INV-4 (крит. 4ж): таймаут на прогон, из конфига ---
SLEEP = """\
import time


def run(data_dir):
    time.sleep(60)
    return {"values": VALUES, "decisions": {}}
"""


def test_inv4_timeout_direct(tmp_path, clean):
    t0 = time.monotonic()
    res = run_probe(tmp_path, SLEEP, timeout_s=2)
    elapsed = time.monotonic() - t0
    print(f"таймаут напрямую: {elapsed:.1f} с")
    assert (res.status, res.runs, res.output, res.detail) == ("timeout", 0, None, "timeout")
    assert elapsed < 15


def test_inv4_timeout_from_config(tmp_path, clean):
    text = (ROOT / "ai-track" / "config" / "pre_pilot.toml").read_text(encoding="utf-8")
    marker = "[ppa_11]\nvalue = 120\n"
    assert marker in text
    cfg_path = tmp_path / "pre_pilot.toml"
    cfg_path.write_text(text.replace(marker, "[ppa_11]\nvalue = 2\n"), encoding="utf-8")
    cfg = grader.config.load(cfg_path)
    d = probe(tmp_path, SLEEP)
    t0 = time.monotonic()
    r = pipeline.grade(d, VARIANT, KEY, meta_of("correct"), cfg)
    elapsed = time.monotonic() - t0
    print(f"таймаут через конфиг: {elapsed:.1f} с")
    assert r["stages"]["execute"] == {"status": "timeout", "runs": 0}
    assert r["summary"] == {"checks_total": 1, "checks_passed": 0, "status": "some_failed"}
    assert elapsed < 15


def test_inv4_unit_must_be_seconds():
    cfg = {**CFG, "ppa_11": {"value": 2, "unit": "min"}}
    with pytest.raises(grader.GraderInputError):
        pipeline.grade(sub("correct"), VARIANT, KEY, meta_of("correct"), cfg)


# --- AI08-INV-5 (крит. 4з, 5): данные — копия варианта ---
def test_inv5_data_is_variant_copy(tmp_path, clean):
    d = probe(tmp_path, """\
        def run(data_dir):
            sha = hashlib.sha256((Path(data_dir) / "groups.csv").read_bytes()).hexdigest()
            return {"values": VALUES, "decisions": {"data_sha": sha}}
        """)
    (d / "data").mkdir(exist_ok=True)
    (d / "data" / "groups.csv").write_text("group,metric\nA,1\nB,2\n", encoding="utf-8")
    before = tree_sha(d)
    res = ex.execute(d, VARIANT, TIMEOUT)
    assert res.status == "ok", res.detail
    want = hashlib.sha256((VARIANT / "data" / "groups.csv").read_bytes()).hexdigest()
    assert res.output["decisions"]["data_sha"] == want
    assert want != hashlib.sha256((d / "data" / "groups.csv").read_bytes()).hexdigest()
    assert tree_sha(d) == before
