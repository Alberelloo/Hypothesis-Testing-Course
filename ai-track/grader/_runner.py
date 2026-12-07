"""Дочерний процесс грейдера (AI-08): запускает solution.run под аудит-хуком.

Запуск: python -s -P _runner.py <work>. Ответ — одна строка канонического JSON в настоящий stdout.
Предел: аудит-хук видит только Python-уровень; нативный код его обходит (см. README, «Песочница»).
"""
import importlib.util
import json
import os
import sys
from pathlib import Path

SYSTEM_READ_ROOTS = ("/dev/null", "/dev/urandom", "/usr/share/zoneinfo", "/etc/localtime")

_BLOCKED_EXACT = frozenset({
    "urllib.Request", "subprocess.Popen", "os.system", "os.exec", "os.posix_spawn", "os.spawn",
    "os.fork", "os.forkpty",
})
_LIST_EVENTS = frozenset({"os.listdir", "os.scandir"})
_MODIFY_EVENTS = frozenset({"os.remove", "os.rename", "os.rmdir", "os.mkdir"})
_WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_TRUNC


def allowed_roots(work) -> list:
    """Корни, из которых коду студента разрешено чтение (без побочных эффектов)."""
    roots = [Path(work), Path(sys.prefix), Path(sys.base_prefix), Path(sys.exec_prefix),
             Path(sys.base_exec_prefix)] + [Path(p) for p in SYSTEM_READ_ROOTS]
    out = []
    for r in roots:
        r = r.resolve()
        if r not in out:
            out.append(r)
    return out


def _under(path, roots):
    return any(path == r or r in path.parents for r in roots)


def _resolve(p):
    if isinstance(p, int) or p is None:
        return None
    if isinstance(p, bytes):
        p = os.fsdecode(p)
    return Path(os.fspath(p)).resolve()


def _glob_dir(pattern):
    if isinstance(pattern, bytes):
        pattern = os.fsdecode(pattern)
    pattern = os.fspath(pattern)
    cut = min((i for i, c in enumerate(pattern) if c in "*?["), default=len(pattern))
    return os.path.dirname(pattern[:cut]) or "."


def make_hook(work):
    work = Path(work).resolve()
    read_roots = allowed_roots(work)
    write_roots = [work]

    def deny(event):
        raise PermissionError(f"песочница грейдера: {event}")

    def check(p, roots, event):
        rp = _resolve(p)
        if rp is not None and not _under(rp, roots):
            deny(event)

    def hook(event, args):
        if event == "open":
            path, mode, flags = (tuple(args) + (None, None, None))[:3]
            writing = bool((flags or 0) & _WRITE_FLAGS) or (
                isinstance(mode, str) and any(c in mode for c in "wax+"))
            check(path, write_roots if writing else read_roots, event)
        elif event in _LIST_EVENTS:
            check(args[0] if args else ".", read_roots, event)
        elif event in ("glob.glob", "glob.glob/2"):
            root_dir = args[2] if event == "glob.glob/2" and len(args) > 2 else None
            base = _glob_dir(args[0])
            if root_dir is not None and not os.path.isabs(base):
                base = os.path.join(os.fsdecode(os.fspath(root_dir)), base)
            check(base, read_roots, event)
        elif event in _MODIFY_EVENTS:
            check(args[0], write_roots, event)
            if event == "os.rename" and len(args) > 1:
                check(args[1], write_roots, event)
        elif event.startswith("socket.") or event in _BLOCKED_EXACT:
            deny(event)

    return hook


def _default(o):
    if type(o).__module__ == "numpy" and getattr(o, "ndim", None) == 0 and hasattr(o, "item"):
        return o.item()
    raise TypeError(type(o).__name__)


def main(argv):
    work = Path(argv[1]).resolve()
    real_stdout = sys.stdout
    sys.addaudithook(make_hook(work))
    sys.path.insert(0, str(work / "src"))
    spec = importlib.util.spec_from_file_location("solution", work / "src" / "solution.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["solution"] = module
    spec.loader.exec_module(module)
    sys.stdout = sys.stderr
    try:
        result = module.run(str(work / "data"))
    finally:
        sys.stdout = real_stdout
    line = json.dumps({"values": result["values"], "decisions": result["decisions"]}, sort_keys=True,
                      separators=(",", ":"), allow_nan=False, default=_default)
    real_stdout.write(line + "\n")
    real_stdout.flush()


if __name__ == "__main__":
    try:
        main(sys.argv)
    except BaseException as exc:  # noqa: BLE001 — любое исключение кода студента -> код 1
        sys.stderr.write("\n" + type(exc).__name__ + "\n")
        sys.stderr.flush()
        os._exit(1)
    sys.exit(0)
