"""Помощники тестов: сборка сайта в изолированный каталог и исполнение ноутбуков с таймаутами (Q10).

Правила (ADR 0027):
- сайт в тестах собирают только через `build_site` / фикстуру `built_site` (tests/conftest.py);
  писать в `ROOT/site_build` из тестов нельзя;
- ноутбуки исполняют только через `execute_notebook`: он называет ячейку, на которой завис прогон,
  и ограничивает весь ноутбук (`total_timeout`).
"""
import contextlib
import math
import os
import subprocess
import sys
import time
from collections import namedtuple
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SiteBuild = namedtuple("SiteBuild", ["proc", "out"])

# Бэкенд matplotlib для ядра: "Agg" -> MPLBACKEND=Agg, None -> MPLBACKEND удаляется из окружения ядра.
# Ключ — номер занятия Курса I. Значения подтверждены диагнозом Q10 (ADR 0027).
NOTEBOOK_BACKEND = {"02": "Agg", "05": "Agg", "16": None}


def build_site(root: Path = ROOT, dest: Path | None = None, timeout: int = 900) -> SiteBuild:
    """Запускает `site/build_site.py` дерева `root`.

    `dest` задан -> сборка идёт в `dest` через `SITE_BUILD_DIR`.
    `dest is None` -> переменная удаляется из окружения, результат в `root/site_build`; допустимо только
    для worktree (`root != ROOT`), иначе ValueError. Для BASE до Q10 (скрипт не знает переменную)
    использовать только `dest=None`. `os.environ` не меняется.
    """
    root = Path(root)
    env = dict(os.environ)
    if dest is not None:
        env["SITE_BUILD_DIR"] = str(dest)
        out = Path(dest)
    else:
        if root.resolve() == ROOT.resolve():
            raise ValueError("build_site(ROOT) без dest запрещён: тесты не пишут в ROOT/site_build")
        env.pop("SITE_BUILD_DIR", None)
        out = root / "site_build"
    proc = subprocess.run(
        [sys.executable, "-I", str(root / "site" / "build_site.py")], cwd=root, env=env,
        stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", timeout=timeout)
    return SiteBuild(proc, out)


class NotebookTimeout(AssertionError):
    """Таймаут исполнения ноутбука: `kind` = "cell" (лимит ячейки) или "notebook" (лимит всего ноутбука)."""

    def __init__(self, index, cell_id, kind, detail=""):
        self.index, self.cell_id, self.kind = index, cell_id, kind
        what = "ячейки" if kind == "cell" else "всего ноутбука"
        super().__init__(f"NotebookTimeout: ячейка {index}, id={cell_id}: таймаут {what} ({kind}). {detail}".strip())


def _cell_id(cell):
    cid = cell.get("id") or (cell.get("metadata") or {}).get("id") or (cell.get("metadata") or {}).get("cell_id")
    return cid or "?"


@contextlib.contextmanager
def _kernel_env(backend, extra_env):
    """Выставляет окружение до запуска ядра и восстанавливает его в finally."""
    keys = {"MPLBACKEND", *(extra_env or {})}
    saved = {k: os.environ.get(k) for k in keys}
    try:
        if backend is None:
            os.environ.pop("MPLBACKEND", None)
        else:
            os.environ["MPLBACKEND"] = backend
        for k, v in (extra_env or {}).items():
            os.environ[k] = str(v)
        yield
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def execute_notebook(nb, *, cwd, backend, cell_timeout, total_timeout=2400, allow_errors=False,
                     record_timing=False, extra_env=None, lesson=None, kernel_name="python3"):
    """Исполняет ноутбук поячеечно; возвращает исполненный `nb` (NotebookNode).

    `backend` обязателен: "Agg" или None (см. NOTEBOOK_BACKEND). Если `lesson` есть в таблице и `backend`
    с ней не совпадает -> ValueError. `cell_timeout` ограничивает одну ячейку — число секунд либо
    вызываемый `fn(index, cell) -> int` для поячеечного лимита (нужно прогону фигур ENV-09: `interact`-ячейки
    коротким лимитом, тяжёлые — большим). `total_timeout` — весь прогон (отсчёт после старта ядра).
    Превышение -> NotebookTimeout(index, cell_id, kind). CellExecutionError пробрасывается как есть.
    Трекеры nbclient сбрасываются, как в `NotebookClient.execute()`.
    """
    if lesson is not None and lesson in NOTEBOOK_BACKEND and NOTEBOOK_BACKEND[lesson] != backend:
        raise ValueError(f"занятие {lesson}: backend={backend!r}, в NOTEBOOK_BACKEND {NOTEBOOK_BACKEND[lesson]!r}")
    from nbclient import NotebookClient
    from nbclient.exceptions import CellTimeoutError
    from nbformat import NotebookNode, from_dict

    def _cell_timeout(index, cell):
        return int(cell_timeout(index, cell)) if callable(cell_timeout) else int(cell_timeout)

    if not isinstance(nb, NotebookNode):
        nb = from_dict(nb)
    client = NotebookClient(nb, timeout=max(1, _cell_timeout(0, nb.cells[0])), kernel_name=kernel_name,
                            allow_errors=allow_errors, record_timing=record_timing,
                            resources={"metadata": {"path": str(cwd)}})
    client.reset_execution_trackers()
    with _kernel_env(backend, extra_env):
        with client.setup_kernel():
            t0 = time.monotonic()  # отсчёт total_timeout — после старта ядра
            for index, cell in enumerate(nb.cells):
                remaining = total_timeout - (time.monotonic() - t0)
                if remaining <= 0:
                    raise NotebookTimeout(index, _cell_id(cell), "notebook", f"лимит {total_timeout} с")
                ct = _cell_timeout(index, cell)
                by_cell = ct <= remaining
                client.timeout = max(1, math.ceil(min(ct, remaining)))  # ceil: int() обрезал бы 2.99 до 2 с
                try:
                    client.execute_cell(cell, index, execution_count=client.code_cells_executed + 1)
                except CellTimeoutError as e:
                    kind = "cell" if by_cell else "notebook"
                    lim = ct if by_cell else total_timeout
                    raise NotebookTimeout(index, _cell_id(cell), kind, f"лимит {lim} с") from e
            client.set_widgets_metadata()
    return nb
