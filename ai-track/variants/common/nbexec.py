"""Исполнение code-ячеек ноутбука по `id` (specs/AI-30.md, решение 2).

Метод ноутбука исполняется из самого ноутбука, а не копией его кода: `run_cells` берёт `source` перечисленных
code-ячеек и исполняет их по порядку в одном пространстве имён. Графики не рисуются (`MPLBACKEND=Agg`,
`plt.show` и `display` — no-op), строки-магии (`%…`, `!…`) заменяются на `pass` с тем же отступом.
Модуль ничего не пишет на диск, кроме каталога `cwd`, в котором исполняются ячейки.
"""
import contextlib
import json
import os
from pathlib import Path

os.environ.setdefault("MPLBACKEND", "Agg")


class CellError(RuntimeError):
    """Ячейка ноутбука упала при исполнении; `cell_id` — какая, `__cause__` — исходное исключение."""

    def __init__(self, cell_id, exc):
        super().__init__(f"ячейка {cell_id}: {type(exc).__name__}: {exc}")
        self.cell_id = cell_id


def load_notebook(ipynb) -> dict:
    return json.loads(Path(ipynb).read_text(encoding="utf-8"))


def code_cells(nb) -> dict:
    """{id: source} для code-ячеек ноутбука."""
    return {c["id"]: "".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code" and "id" in c}


def strip_magics(source: str) -> str:
    """Строки, чей `lstrip()` начинается с `%` или `!`, → `pass` с тем же отступом."""
    out = []
    for line in source.split("\n"):
        body = line.lstrip()
        if body.startswith(("%", "!")):
            line = line[: len(line) - len(body)] + "pass"
        out.append(line)
    return "\n".join(out)


def _noop(*args, **kwargs):
    return None


@contextlib.contextmanager
def _quiet_plots():
    import matplotlib
    matplotlib.use("Agg", force=True)
    import matplotlib.pyplot as plt
    saved = plt.show
    plt.show = _noop
    try:
        yield plt
    finally:
        plt.show = saved
        plt.close("all")


@contextlib.contextmanager
def _chdir(path):
    old = os.getcwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(old)


def run_cells(ipynb, ids, cwd, namespace=None) -> dict:
    """Исполняет code-ячейки `ids` ноутбука `ipynb` по порядку в `namespace` (по умолчанию новом); → namespace.

    `ipynb` — путь или уже загруженный ноутбук (dict). Ячейки исполняются с текущим каталогом `cwd`.
    При падении ячейки — `CellError`; `namespace` сохраняет состояние до упавшей ячейки.
    """
    nb = ipynb if isinstance(ipynb, dict) else load_notebook(ipynb)
    cells = code_cells(nb)
    missing = [i for i in ids if i not in cells]
    if missing:
        raise KeyError(f"нет code-ячеек с id: {missing}")
    ns = {"__name__": "__nbexec__"} if namespace is None else namespace
    ns["display"] = _noop
    with _chdir(cwd), _quiet_plots() as plt:
        for cell_id in ids:
            code = compile(strip_magics(cells[cell_id]), f"<{cell_id}>", "exec")
            try:
                exec(code, ns)
            except Exception as exc:  # noqa: BLE001 — переупаковка с id ячейки
                raise CellError(cell_id, exc) from exc
            finally:
                plt.close("all")
    return ns
