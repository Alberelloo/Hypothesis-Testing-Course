"""P1-04-1: блок «Дельта-метод» в лекции 02 — инварианты P4-I1 и P4-I2 (часть про лекцию 02).

Состояние P1-04 перекрыто задачей P1-05-1 (specs/P1-05.md §3): блок `l02-delta-method` переписан по
эталону a0816c8e — полный вывод формулы и таблица из 8 строк. Здесь остаются инварианты P1-04:
P4-I1 — одна markdown-ячейка `l02-delta-method` сразу после `gM_Ap0KwRdda`, `<details>` сбалансирован;
P4-I2 — дельта-метод описан через $\\nabla g^{\\top}\\Sigma\\,\\nabla g$ и формулу отношения, без `z_i`.
Полное содержание блока (12 разделов §3.2, таблица «когда какой метод», запреты, побайтность
остальных ячеек) — `tests/test_P1_05_lecture.py`.
"""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NB = (ROOT / "1. Дизайн и анализ экспериментов"
      / "02. Введение в тестирование гипотез и дизайн AB" / "lecture.ipynb")
CID = "l02-delta-method"
ANCHOR = "gM_Ap0KwRdda"
SHA256 = "ea2d66d39af9bd3e2c1189b9459975ed4cdc973e33f7c27955b3ca960c9fbdf7"   # состояние P1-07-0


def _src(cell):
    src = cell.get("source") or ""
    return src if isinstance(src, str) else "".join(src)


def _cid(cell):
    return cell.get("id") or (cell.get("metadata") or {}).get("id")


def _load():
    return json.loads(NB.read_text(encoding="utf-8"))


def _block():
    nb = _load()
    cells = nb["cells"]
    ids = [_cid(c) for c in cells]
    assert ids.count(CID) == 1, f"ячейка {CID}: найдено {ids.count(CID)}"
    return nb, cells[ids.index(CID)], ids


def test_p104_lecture_block():
    """P4-I1: ячейка на месте (сразу после gM_Ap0KwRdda), markdown, без outputs/счётчика/slideshow; sha256 source —
    зарегистрированный (состояние P1-05-1); `<details>`/`<summary>` сбалансированы — внешняя обёртка блока и
    справка «Что значит O_p(1)» (два вложенных details)."""
    nb, cell, ids = _block()
    i = ids.index(CID)
    assert i == ids.index(ANCHOR) + 1, "блок должен стоять сразу после ячейки про ratio-метрики"
    assert cell["cell_type"] == "markdown"
    assert cell.get("id") == CID and (cell.get("metadata") or {}) == {"id": CID, "toc": False}  # L02-02d: metadata.toc=false
    assert set(cell) == {"cell_type", "id", "metadata", "source"}   # без execution_count, outputs, slideshow
    assert "execution_count" not in cell and "outputs" not in cell
    assert hashlib.sha256(_src(cell).encode("utf-8")).hexdigest() == SHA256
    assert nb["nbformat"] == 4

    src = _src(cell)
    assert src.startswith("<details open><summary>")
    assert src.rstrip().endswith("</details>")
    assert src.count("<details") == src.count("</details>") == 2
    assert src.count("<details open>") == 1 and src.count("<details>") == 1
    assert src.count("<summary>") == src.count("</summary>") == 2
    assert re.search(r"</summary>\n\n", src), "после summary нужна пустая строка"
    assert "\n\n</details>" in src, "перед </details> нужна пустая строка"
    assert "metadata" not in src and "slideshow" not in src
    for anchor in ("**Задача.**", "**Шаг 2. Градиент (разложение Тейлора).**", "#### Таблица «Когда какой метод»",
                   "#### Условия применимости и проверка", "**Рецепт.**"):
        assert anchor in src, anchor


def test_p104_terminology_lecture02():
    r"""P4-I2 (лекция 02): дельта-метод — это квадратичная форма $\nabla g^\top\Sigma\nabla g$ и явная формула
    отношения; `z_i`-линеаризации нет; слово «линеаризация» из блока убрано (P1-05-1)."""
    _, cell, _ = _block()
    src = _src(cell)
    assert r"\nabla g^{\top}\Sigma\,\nabla g" in src
    assert r"\widehat{\mathrm{Var}}(\hat r)=" in src and r"s_{XY}" in src
    assert "z_i" not in src
    assert "линеаризац" not in src.lower()
