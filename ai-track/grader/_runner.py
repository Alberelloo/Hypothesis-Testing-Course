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
# Принцип (решение формана 1): всё, что меняет файловую систему, — только внутри work.
# Событие -> индексы аргументов-путей, которые должны лежать в work; путь-дескриптор (int) — отказ.
_MODIFY_EVENTS = {
    "os.remove": (0,), "os.rmdir": (0,), "os.mkdir": (0,), "os.rename": (0, 1),  # os.replace -> os.rename
    "os.chmod": (0,), "os.chown": (0,), "os.utime": (0,), "os.chflags": (0,), "os.lchflags": (0,),
    "os.setxattr": (0,), "os.removexattr": (0,),
    "shutil.copymode": (1,), "shutil.copystat": (1,), "shutil.move": (0, 1), "shutil.rmtree": (0,),
    "shutil.chown": (0,),
}
# Событие -> (индексы путей для чтения, индексы путей для записи).
_COPY_EVENTS = {
    "shutil.copyfile": ((0,), (1,)), "shutil.copytree": ((0,), (1,)),
    "shutil.make_archive": ((2,), (0,)), "shutil.unpack_archive": ((0,), (1,)),
}
# Ссылка — путь к чужому файлу: запрещены всегда, в том числе внутри work.
_LINK_EVENTS = frozenset({"os.link", "os.symlink"})
# Сигналы: os.kill/os.killpg — только собственному pid (killpg: процесс — лидер своей группы,
# start_new_session). signal.pthread_kill адресуется потоку своего же процесса — разрешён.
_SIGNAL_EVENTS = frozenset({"os.kill", "os.killpg"})
# Функции без аудит-событий, которые меняют ФС или адресуются к чужим процессам: удаляются из модулей
# до импорта кода студента (предел: модуль можно пересоздать через importlib — README, «Песочница»).
_REMOVED = (("os", "mkfifo"), ("os", "mknod"), ("os", "pidfd_open"),
            ("posix", "mkfifo"), ("posix", "mknod"), ("posix", "pidfd_open"),
            ("signal", "pidfd_send_signal"), ("_signal", "pidfd_send_signal"))
# Решение формана 2: C-модули, которые работают с ФС, памятью или процессами мимо событий open/os.*, —
# запрет импорта (событие import; отказ — ImportError, чтобы необязательные импорты библиотек деградировали
# штатно). Подмодули запрещены вместе с пакетом. ctypes/_ctypes/subprocess/_posixsubprocess сюда не входят:
# pandas импортирует их при загрузке (README, «Песочница», пределы).
BLOCKED_IMPORTS = ("sqlite3", "_sqlite3", "_posixshmem", "multiprocessing", "_multiprocessing", "cffi",
                   "_cffi_backend", "_ctypes_test")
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

    def check(p, roots, event, allow_fd=True):
        if isinstance(p, int) and not isinstance(p, bool):
            if not allow_fd:
                deny(event)  # дескриптор: путь не проверить, а fchmod/fchown работают и на чтение
            return
        if p is None:
            return
        raw = os.fsdecode(os.fspath(p))
        # Относительный путь с «..» запрещён: событие open не сообщает dir_fd, и такой путь мог бы
        # разрешиться относительно чужого каталога, а не cwd.
        if not os.path.isabs(raw) and ".." in Path(raw).parts:
            deny(event)
        rp = _resolve(raw)
        if not _under(rp, roots):
            deny(event)

    def hook(event, args):
        if event == "import":
            name = args[0] if args else ""
            if isinstance(name, str) and any(name == m or name.startswith(m + ".") for m in BLOCKED_IMPORTS):
                raise ImportError(f"песочница грейдера: import {name}")
        elif event == "open":
            path, mode, flags = (tuple(args) + (None, None, None))[:3]
            writing = bool((flags or 0) & _WRITE_FLAGS) or (
                isinstance(mode, str) and any(c in mode for c in "wax+"))
            check(path, write_roots if writing else read_roots, event)
            # Каталог вне work не открывается: дескриптор каталога — это dir_fd, которого хук не видит.
            if path is not None and not isinstance(path, int):
                rp = _resolve(path)
                if not _under(rp, write_roots) and os.path.isdir(rp):
                    deny(event)
        elif event in _LIST_EVENTS:
            check(args[0] if args else ".", read_roots, event)
        elif event in ("glob.glob", "glob.glob/2"):
            root_dir = args[2] if event == "glob.glob/2" and len(args) > 2 else None
            base = _glob_dir(args[0])
            if root_dir is not None and not os.path.isabs(base):
                base = os.path.join(os.fsdecode(os.fspath(root_dir)), base)
            check(base, read_roots, event)
        elif event in _MODIFY_EVENTS:
            for i in _MODIFY_EVENTS[event]:
                if i < len(args):
                    check(args[i], write_roots, event, allow_fd=False)
        elif event in _COPY_EVENTS:
            reads, writes = _COPY_EVENTS[event]
            for i in reads:
                if i < len(args):
                    check(args[i], read_roots, event, allow_fd=False)
            for i in writes:
                if i < len(args):
                    check(args[i], write_roots, event, allow_fd=False)
        elif event == "os.truncate":
            # Путь — только в work; дескриптор пропускается: на запись открыть можно только файл в work.
            check(args[0], write_roots, event)
        elif event in _LINK_EVENTS:
            deny(event)
        elif event in _SIGNAL_EVENTS:
            if args[0] != os.getpid():
                deny(event)
        elif event.startswith("socket.") or event in _BLOCKED_EXACT:
            deny(event)

    return hook


def remove_unaudited():
    """Удаляет из модулей функции без аудит-событий (_REMOVED); вызывается до импорта кода студента."""
    import posix
    import signal
    import _signal
    mods = {"os": os, "posix": posix, "signal": signal, "_signal": _signal}
    for mod, name in _REMOVED:
        if hasattr(mods[mod], name):
            delattr(mods[mod], name)


def _fork_exec_denied(*args, **kwargs):
    raise PermissionError("песочница грейдера: _posixsubprocess.fork_exec")


def disable_fork_exec():
    """Решение формана 3: fork_exec порождает процесс без аудит-события — подменяется после взвода хука.

    Модули импортируются здесь (pandas всё равно загрузит их), подмена видна и прямому импорту
    `_posixsubprocess`, и `subprocess._fork_exec`. Пересоздание модуля через importlib — предел (README).
    """
    import _posixsubprocess
    import subprocess
    _posixsubprocess.fork_exec = _fork_exec_denied
    subprocess._fork_exec = _fork_exec_denied


def _default(o):
    if type(o).__module__ == "numpy" and getattr(o, "ndim", None) == 0 and hasattr(o, "item"):
        return o.item()
    raise TypeError(type(o).__name__)


def main(argv):
    work = Path(argv[1]).resolve()
    real_stdout = sys.stdout
    remove_unaudited()
    sys.addaudithook(make_hook(work))
    disable_fork_exec()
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
