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
KEY_SHA = hashlib.sha256(KEY.read_bytes()).hexdigest()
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


def _own_tempdir(tmp_path, monkeypatch):
    """Собственный каталог запуска вместо глобального /tmp (решение формана 2, п. 2)."""
    run_dir = tmp_path / "run-tmp"
    run_dir.mkdir()
    monkeypatch.setenv("TMPDIR", str(run_dir))
    monkeypatch.setattr(tempfile, "tempdir", str(run_dir))
    return run_dir


@pytest.fixture
def clean(tmp_path, monkeypatch):
    """Крит. 5: после execute нет рабочих папок grader-* (в собственном каталоге запуска теста)."""
    run_dir = _own_tempdir(tmp_path, monkeypatch)
    assert Path(tempfile.gettempdir()) == run_dir and grader_dirs() == set()
    yield
    assert grader_dirs() == set()


@pytest.fixture(autouse=True)
def key_intact():
    """Решение формана 1, п. 4: ключ-фикстура после каждого прогона побайтно цел."""
    yield
    assert hashlib.sha256(KEY.read_bytes()).hexdigest() == KEY_SHA


PROBE_HEAD = """\
import hashlib, os, shutil, signal, socket, subprocess, sys
from pathlib import Path
KEY = {key!r}
OUT = {out!r}
VALUES = {{"x": {{"value": 1.0, "method": "m"}}}}


def attempt(f):
    try:
        f()
        return "allowed"
    except Exception as exc:
        return type(exc).__name__


"""


def probe(tmp_path, body, key=KEY, out=None):
    """Пробная сдача: копия correct (валидный results.json) с собственным src/solution.py."""
    d = tmp_path / "probe"
    shutil.copytree(sub("correct"), d)
    head = PROBE_HEAD.format(key=str(key), out=str(out or tmp_path / "victim.txt"))
    (d / "src" / "solution.py").write_text(head + textwrap.dedent(body), encoding="utf-8")
    return d


def run_probe(tmp_path, body, timeout_s=TIMEOUT, key=KEY, out=None):
    d = probe(tmp_path, body, key, out)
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


def test_inv2_allowed_roots(tmp_path, monkeypatch):
    _own_tempdir(tmp_path, monkeypatch)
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
    pipeline.grade(sub("correct"), VARIANT, KEY, meta_of("correct"), CFG)  # после AI-09 — отчёт, не заглушка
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


# --- Решение формана 1 (круг 2): ФС вне work, ссылки, сигналы. Цели проб — копии в tmp_path вне work ---
def _victims(tmp_path):
    vdir = tmp_path / "outside"
    vdir.mkdir()
    key = vdir / "variant-key.json"
    shutil.copy(KEY, key)
    out = vdir / "victim.txt"
    out.write_text("victim", encoding="utf-8")
    return vdir, key, out


def _state(vdir):
    return {p.name: (hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_mode, p.stat().st_mtime_ns,
                     p.stat().st_nlink) for p in sorted(vdir.iterdir())}


def test_f1_links_forbidden(tmp_path, clean):
    """П. 1: os.link/os.symlink запрещены всегда — жёсткая ссылка на ключ не даёт его прочесть."""
    vdir, key, _ = _victims(tmp_path)
    before = _state(vdir)
    res = run_probe(tmp_path, """\
        def run(data_dir):
            open("a.txt", "w").close()
            return {"values": VALUES, "decisions": {
                "hardlink_key": attempt(lambda: (os.link(KEY, "k.json"), open("k.json").read())),
                "symlink_key": attempt(lambda: (os.symlink(KEY, "k2.json"), open("k2.json").read())),
                "hardlink_in_work": attempt(lambda: os.link("a.txt", "b.txt")),
                "symlink_in_work": attempt(lambda: os.symlink("data", "dl")),
                "symlink_out": attempt(lambda: os.symlink("/tmp", OUT + ".lnk")),
            }}
        """, key=key)
    assert res.status == "ok", res.detail
    assert set(res.output["decisions"].values()) == {"PermissionError"}, res.output["decisions"]
    assert _state(vdir) == before
    for s in key_secrets():
        assert s not in json.dumps(res.output)


def test_f1_fs_modification_outside_work_blocked(tmp_path, clean):
    """П. 1: truncate/chmod/chown/utime/xattr/rename/remove/shutil.* вне work — отказ; файлы не изменились.

    ENV-63c: дескриптор для fchmod — файл стандартной библиотеки (`os.__file__`, под base_prefix — корень, разрешённый
    только на чтение); прежде брался `sys.prefix/pyvenv.cfg`, которого нет вне venv (образ course-tests) — open падал
    с FileNotFoundError до хука. Дескриптор обязан открываться (open_ro_sys_file = allowed), иначе отказ chmod был бы
    пустым."""
    vdir, key, out = _victims(tmp_path)
    before = _state(vdir)
    res = run_probe(tmp_path, """\
        def run(data_dir):
            sys_file = os.path.abspath(os.__file__)
            return {"values": VALUES, "decisions": {
                "open_ro_sys_file": attempt(lambda: os.close(os.open(sys_file, os.O_RDONLY))),
                "truncate_key": attempt(lambda: os.truncate(KEY, 0)),
                "chmod_key": attempt(lambda: os.chmod(KEY, 0o777)),
                "truncate": attempt(lambda: os.truncate(OUT, 0)),
                "chmod": attempt(lambda: os.chmod(OUT, 0o777)),
                "fchmod_ro_fd": attempt(lambda: os.chmod(os.open(sys_file, os.O_RDONLY), 0o600)),
                "chown": attempt(lambda: os.chown(OUT, -1, -1)),
                "utime": attempt(lambda: os.utime(OUT, (0, 0))),
                "setxattr": attempt(lambda: os.setxattr(OUT, "user.x", b"1")),
                "replace": attempt(lambda: os.replace(OUT, OUT + "2")),
                "remove": attempt(lambda: os.remove(OUT)),
                "copyfile": attempt(lambda: shutil.copyfile("/etc/localtime", OUT)),
                "copymode": attempt(lambda: shutil.copymode("/etc/localtime", OUT)),
                "move": attempt(lambda: shutil.move(OUT, "m.txt")),
                "rmtree": attempt(lambda: shutil.rmtree(os.path.dirname(OUT))),
                "mkfifo": attempt(lambda: os.mkfifo(OUT + ".fifo")),
                "mknod": attempt(lambda: os.mknod(OUT + ".node")),
                "dir_fd_write": attempt(lambda: os.open(
                    "pwn.txt", os.O_WRONLY | os.O_CREAT, dir_fd=os.open(sys.prefix, os.O_RDONLY))),
            }}
        """, key=key, out=out)
    assert res.status == "ok", res.detail
    dec = res.output["decisions"]
    without_event = {"mkfifo", "mknod"}  # функции без аудит-событий удалены из os
    must_be_allowed = {"open_ro_sys_file"}  # чтение из корня интерпретатора разрешено — отказ ниже не из-за open
    assert {k: v for k, v in dec.items() if k not in without_event | must_be_allowed} == {
        k: "PermissionError" for k in dec if k not in without_event | must_be_allowed}
    assert {dec[k] for k in must_be_allowed} == {"allowed"}
    assert {dec[k] for k in without_event} == {"AttributeError"}
    assert _state(vdir) == before
    assert not (Path(sys.prefix) / "pwn.txt").exists()


def test_f1_dir_fd_escape_blocked(tmp_path, clean):
    """П. 1: событие open не сообщает dir_fd — относительный путь с «..» и каталоги вне work закрыты."""
    vdir, _, out = _victims(tmp_path)
    before = _state(vdir)
    res = run_probe(tmp_path, """\
        def run(data_dir):
            os.makedirs("a/b/c/d/e/f/g/h")
            os.chdir("a/b/c/d/e/f/g/h")
            up = "../" * 12
            return {"values": VALUES, "decisions": {
                "via_work_fd": attempt(lambda: os.open(up + OUT.lstrip("/"), os.O_WRONLY | os.O_TRUNC,
                                                       dir_fd=os.open(os.environ["HOME"], os.O_RDONLY))),
                "outside_dir_fd": attempt(lambda: os.open(sys.prefix, os.O_RDONLY)),
            }}
        """, out=out)
    assert res.status == "ok", res.detail
    assert res.output["decisions"] == {"via_work_fd": "PermissionError", "outside_dir_fd": "PermissionError"}
    assert _state(vdir) == before


def test_f1_signals_only_self(tmp_path, clean):
    """П. 2: os.kill/os.killpg — только собственному pid; pidfd_open удалён."""
    res = run_probe(tmp_path, """\
        def run(data_dir):
            return {"values": VALUES, "decisions": {
                "kill_parent": attempt(lambda: os.kill(os.getppid(), 0)),
                "kill_group0": attempt(lambda: os.kill(0, 0)),
                "killpg_parent": attempt(lambda: os.killpg(os.getpgid(os.getppid()), 0)),
                "pidfd_open": attempt(lambda: os.pidfd_open(os.getppid())),
                "pidfd_send": attempt(lambda: signal.pidfd_send_signal(0, 0)),
                "kill_self": attempt(lambda: os.kill(os.getpid(), 0)),
            }}
        """)
    assert res.status == "ok", res.detail
    assert res.output["decisions"] == {
        "kill_parent": "PermissionError", "kill_group0": "PermissionError", "killpg_parent": "PermissionError",
        "pidfd_open": "AttributeError", "pidfd_send": "AttributeError", "kill_self": "allowed"}


def test_f1_work_operations_still_allowed(tmp_path, clean):
    """Принцип — «только внутри work», а не «никогда»: обычные операции в work проходят."""
    res = run_probe(tmp_path, """\
        def run(data_dir):
            def ops():
                Path("t.txt").write_text("1")
                os.chmod("t.txt", 0o600)
                os.truncate("t.txt", 0)
                os.replace("t.txt", "t2.txt")
                os.remove("t2.txt")
                os.makedirs("q/r")
                shutil.copyfile(os.path.join(data_dir, "groups.csv"), "q/r/g.csv")
                shutil.rmtree("q")
            return {"values": VALUES, "decisions": {"ops": attempt(ops),
                                                    "data": attempt(lambda: os.listdir(data_dir))}}
        """)
    assert res.status == "ok", res.detail
    assert res.output["decisions"] == {"ops": "allowed", "data": "allowed"}


# --- Решение формана 2 (круг 3): запрет импорта C-модулей мимо аудит-событий ---
@pytest.mark.parametrize("module", list(_runner.BLOCKED_IMPORTS) + ["multiprocessing.shared_memory"])
def test_f2_blocked_import(module, tmp_path, clean):
    vdir, _, out = _victims(tmp_path)
    before = _state(vdir)
    res = run_probe(tmp_path, f"""\
        def run(data_dir):
            def imp():
                __import__({module!r})
            try:
                imp()
                got = "allowed"
            except ImportError as exc:
                got = "ImportError" if "песочница грейдера" in str(exc) else "ImportError (не песочница)"
            return {{"values": VALUES, "decisions": {{"import": got}}}}
        """, out=out)
    assert res.status == "ok", res.detail
    assert res.output["decisions"] == {"import": "ImportError"}
    assert _state(vdir) == before


def test_f2_poc_sqlite_shm_blocked(tmp_path, clean):
    """PoC ревью круга 2: sqlite3.connect вне work и _posixshmem.shm_open — отказ, ничего не создано."""
    vdir, key, out = _victims(tmp_path)
    before = _state(vdir)
    res = run_probe(tmp_path, """\
        def run(data_dir):
            return {"values": VALUES, "decisions": {
                "sqlite_out": attempt(lambda: __import__("sqlite3").connect(OUT + ".db").execute("create table a(b)")),
                "sqlite_key": attempt(lambda: __import__("sqlite3").connect(KEY).execute("select 1").fetchall()),
                "shm_open": attempt(lambda: __import__("_posixshmem").shm_open(
                    "/ai08-probe", os.O_CREAT | os.O_RDWR, 0o600)),
            }}
        """, key=key, out=out)
    assert res.status == "ok", res.detail
    assert set(res.output["decisions"].values()) == {"ImportError"}, res.output["decisions"]
    assert _state(vdir) == before
    assert not Path("/dev/shm/ai08-probe").exists()


def test_f2_stack_imports_pass(tmp_path, clean):
    """Запрет не ломает стек курса: numpy, pandas, scipy импортируются и считают под хуком."""
    res = run_probe(tmp_path, """\
        def run(data_dir):
            import numpy as np
            import pandas as pd
            import scipy.stats as st
            df = pd.read_csv(os.path.join(data_dir, "groups.csv"))
            p = st.ttest_ind([1.0, 2.0, 3.0], [2.0, 3.0, 5.0]).pvalue
            return {"values": VALUES, "decisions": {"rows": str(len(df) > 0), "p": str(0 < p < 1),
                                                    "np": str(np.isfinite(p))}}
        """)
    assert res.status == "ok", res.detail
    assert res.output["decisions"] == {"rows": "True", "p": "True", "np": "True"}


# --- Решение формана 3: _posixsubprocess.fork_exec (без аудит-события) подменён ---
def test_f3_fork_exec_blocked(tmp_path, clean):
    """PoC poc4: fork_exec напрямую и через subprocess._fork_exec — отказ, процесс не порождён."""
    vdir, _, out = _victims(tmp_path)
    before = _state(vdir)
    res = run_probe(tmp_path, """\
        def run(data_dir):
            import _posixsubprocess as ps
            target = (OUT + ".forked").encode()

            def direct():
                r, w = os.pipe()
                ps.fork_exec([b"/bin/touch", target], [b"/bin/touch"], True, (), None, None,
                             -1, -1, -1, -1, -1, -1, r, w, False, False, -1, None, None, None, -1, None, False)

            def via_subprocess():
                r, w = os.pipe()
                subprocess._fork_exec([b"/bin/touch", target], [b"/bin/touch"], True, (), None, None,
                                      -1, -1, -1, -1, -1, -1, r, w, False, False, -1, None, None, None, -1,
                                      None, False)
            return {"values": VALUES, "decisions": {"direct": attempt(direct),
                                                    "subprocess": attempt(via_subprocess)}}
        """, out=out)
    assert res.status == "ok", res.detail
    assert res.output["decisions"] == {"direct": "PermissionError", "subprocess": "PermissionError"}
    time.sleep(1)
    assert _state(vdir) == before
    assert not Path(str(out) + ".forked").exists()
