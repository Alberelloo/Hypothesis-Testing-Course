"""Стадия 2: execute — двойной изолированный прогон кода студента (спека AI-08, implementation.md §3.2).

Песочница — аудит-хук stdlib в дочернем процессе (_runner.py) + чистое окружение + таймаут на КАЖДЫЙ
прогон (DL-15, PPA-11). Пределы гарантии — README, раздел «Песочница».
"""
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from jsonschema import Draft202012Validator

from . import contracts

RUNNER = Path(__file__).resolve().parent / "_runner.py"
STATUSES = ("ok", "error", "timeout", "nondeterministic")
CHILD_ENV = {
    "PATH": "/usr/bin:/bin",
    "LANG": "C.UTF-8",
    "LC_ALL": "C.UTF-8",
    "PYTHONHASHSEED": "0",
    "PYTHONDONTWRITEBYTECODE": "1",
    "OMP_NUM_THREADS": "1",
    "OPENBLAS_NUM_THREADS": "1",
    "MKL_NUM_THREADS": "1",
    "NUMEXPR_NUM_THREADS": "1",
}  # + HOME=<work>, TMPDIR=<work>/tmp; больше ничего (переменные родителя не наследуются)


@dataclass(frozen=True)
class ExecResult:
    status: str
    runs: int
    output: dict | None
    detail: str


class _Fail(Exception):
    def __init__(self, status, detail):
        super().__init__(detail)
        self.status, self.detail = status, detail


def _values_validator():
    schema = contracts.validator("results").schema
    return Draft202012Validator(schema["properties"]["values"])


def _has_symlink(src: Path) -> bool:
    if src.is_symlink():
        return True
    if not src.is_dir():
        return False
    for dirpath, dirnames, filenames in os.walk(src, followlinks=False):
        for name in dirnames + filenames:
            if (Path(dirpath) / name).is_symlink():
                return True
    return False


def _child_env(work: Path) -> dict:
    env = dict(CHILD_ENV)
    env["HOME"] = str(work)
    env["TMPDIR"] = str(work / "tmp")
    return env


def _bad_constant(name):
    raise ValueError(name)


def _parse(stdout: bytes):
    lines = stdout.decode("utf-8", errors="replace").splitlines()
    if not lines:
        raise _Fail("error", "bad output")
    line = lines[-1]
    try:
        data = json.loads(line, parse_constant=_bad_constant)
    except ValueError:
        raise _Fail("error", "bad output") from None
    if not isinstance(data, dict) or set(data) != {"values", "decisions"}:
        raise _Fail("error", "bad output")
    if any(_values_validator().iter_errors(data["values"])):
        raise _Fail("error", "bad output")
    dec = data["decisions"]
    if not isinstance(dec, dict) or not all(isinstance(v, str) for v in dec.values()):
        raise _Fail("error", "bad output")
    return line.encode("utf-8"), {"values": data["values"], "decisions": dec}


def _error_detail(returncode: int, stderr: bytes) -> str:
    lines = [s.strip() for s in stderr.decode("utf-8", errors="replace").splitlines() if s.strip()]
    if returncode == 1 and lines and lines[-1].isidentifier():
        return lines[-1]
    return f"exit {returncode}"


def _run_once(submission_dir: Path, variant_dir: Path, timeout_s):
    work = Path(tempfile.mkdtemp(prefix="grader-")).resolve()
    try:
        src = submission_dir / "src"
        if src.is_dir():
            shutil.copytree(src, work / "src", symlinks=True)
        else:
            (work / "src").mkdir()
        shutil.copytree(variant_dir / "data", work / "data")
        (work / "tmp").mkdir()
        proc = subprocess.Popen(
            [sys.executable, "-s", "-P", str(RUNNER), str(work)],
            cwd=work, env=_child_env(work), stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        try:
            out, err = proc.communicate(timeout=timeout_s)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)  # start_new_session: pgid == pid
            except ProcessLookupError:
                pass
            proc.wait()
            for pipe in (proc.stdout, proc.stderr):
                pipe.close()
            raise _Fail("timeout", "timeout") from None
        if proc.returncode != 0:
            raise _Fail("error", _error_detail(proc.returncode, err))
        return _parse(out)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def execute(submission_dir, variant_dir, timeout_s) -> ExecResult:
    """Два прогона solution.run на копии данных варианта; таймаут timeout_s — на каждый прогон (DL-15)."""
    submission_dir, variant_dir = Path(submission_dir), Path(variant_dir)
    if _has_symlink(submission_dir / "src"):
        return ExecResult("error", 0, None, "symlink")
    outputs = []
    for _ in range(2):
        try:
            outputs.append(_run_once(submission_dir, variant_dir, timeout_s))
        except _Fail as f:
            return ExecResult(f.status, len(outputs), None, f.detail)
    (b1, out1), (b2, _) = outputs
    if b1 != b2:
        return ExecResult("nondeterministic", 2, None, "")
    return ExecResult("ok", 2, out1, "")
