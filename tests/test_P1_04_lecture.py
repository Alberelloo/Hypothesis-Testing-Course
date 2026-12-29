"""P1-04-1: блок «Дельта-метод» в лекции 02 — инварианты P4-I1 и P4-I2 (часть про лекцию 02).

P4-I1  одна markdown-ячейка `l02-delta-method` сразу после `gM_Ap0KwRdda`; `source` по sha256; `<details>`
       сбалансирован; есть элементы (а)–(з) §2.3; чисел-результатов вне формул нет.
P4-I2  дельта-метод описан через $\\nabla g^{\\top}\\Sigma\\,\\nabla g$ и формулу отношения; линеаризация —
       отдельный приём проверки гипотезы, а не способ расчёта дисперсии; `z_i`-линеаризации нет.

Терминология P4-I2 для кита (`practice-kit/.../M-delta.md`, тексты кейса, `templates.toml`) — вне этого файла:
её проверяет тест кита после P1-04-3.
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
SHA256 = "3e0122324b6f5f4d422797053f017516ae7b912e5fcbd11cbb99be0362b464e7"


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
    """P4-I1: ячейка на месте (сразу после gM_Ap0KwRdda), markdown, без outputs/счётчика/slideshow, sha256 source —
    записанный; `<details>` и `<summary>` по одному, пустая строка после summary и перед `</details>`;
    элементы (а)–(з) §2.3; цифр вне формул нет (кроме номера занятия в отсылке «занятие 05» из Приложения A)."""
    nb, cell, ids = _block()
    i = ids.index(CID)
    assert i == ids.index(ANCHOR) + 1, "блок должен стоять сразу после ячейки про ratio-метрики"
    assert cell["cell_type"] == "markdown"
    assert cell.get("id") == CID and (cell.get("metadata") or {}) == {"id": CID}
    assert set(cell) == {"cell_type", "id", "metadata", "source"}   # без execution_count, outputs, slideshow
    assert "execution_count" not in cell and "outputs" not in cell
    assert hashlib.sha256(_src(cell).encode("utf-8")).hexdigest() == SHA256
    # поле id/metadata.id — аддитивный id, как у новых markdown-ячеек слоёв (l02-sources и т. п.)
    assert nb["nbformat"] == 4

    src = _src(cell)
    assert src.startswith("<details><summary>")
    assert src.rstrip().endswith("</details>")
    assert src.count("<details>") == src.count("</details>") == 1
    assert src.count("<summary>") == src.count("</summary>") == 1
    assert re.search(r"</summary>\n\n", src), "после summary нужна пустая строка"
    assert "\n\n</details>" in src, "перед </details> нужна пустая строка"
    assert "metadata" not in src and "slideshow" not in src

    anchors = {
        "а": ["три приёма: дельта-метод, линеаризация и бутстреп по пользователям",
              "здесь — именно **дельта-метод**"],
        "б": ["ряд Тейлора", r"\nabla g(\theta)^{\top}(\hat\theta-\theta)",
              r"\tfrac{1}{n}\,\nabla g(\theta)^{\top}\Sigma\,\nabla g(\theta)"],
        "в": [r"r=\mu_X/\mu_Y", r"\hat r=\bar X/\bar Y", "не среднее индивидуальных отношений",
              r"\sigma_X^{2}", r"\sigma_Y^{2}", r"\sigma_{XY}", r"s_X^{2}", r"s_Y^{2}", r"s_{XY}",
              "plug-in", "Доверительный интервал"],
        "г": ["Абсолютный", "uplift",
              r"\widehat{\mathrm{Var}}(\hat\Delta)=\widehat{\mathrm{Var}}(\hat r_A)+\widehat{\mathrm{Var}}(\hat r_B)",
              r"\widehat{\mathrm{Var}}(\hat u)=", "второй шаг дельта-метода"],
        "д": ["независимыми наблюдениями", r"1+(\bar m-1)\rho", "уровне единицы рандомизации"],
        "е": ["**Условия применимости.**", "дифференцируема", r"\mu_Y>0", "единицы независимы"],
        "ж": ["**Линеаризация — другой приём.**", r"L_i=X_i-\hat r_A\,Y_i", "проверки гипотезы",
              "лишь приближённо"],
        "з": ["**Когда какой метод.**", "| Value", "| Ratio", "Перцентиль", "кластерный бутстреп",
              "кластеризованные события"],
    }
    for el, need in anchors.items():
        missing = [a for a in need if a not in src]
        assert not missing, f"элемент ({el}) §2.3: нет якорей {missing}"

    outside = re.sub(r"\$\$.*?\$\$", " ", src, flags=re.S)
    outside = re.sub(r"\$[^$\n]+\$", " ", outside)
    outside = re.sub(r"занятие\s+\d+", "занятие NN", outside)   # отсылка Приложения A, не число-результат
    assert not re.search(r"\d", outside), re.findall(r".{0,25}\d.{0,25}", outside)


def test_p104_terminology_lecture02():
    r"""P4-I2 (лекция 02): дельта-метод — это квадратичная форма $\nabla g^\top\Sigma\nabla g$ и явная формула
    отношения; линеаризация описана отдельным абзацем как приём проверки гипотезы; `z_i`-линеаризации нет."""
    _, cell, _ = _block()
    src = _src(cell)
    assert r"\nabla g^{\top}\Sigma\,\nabla g" in src
    assert r"\widehat{\mathrm{Var}}(\hat r)=" in src and r"s_{XY}" in src
    assert "**Линеаризация — другой приём.**" in src
    assert "проверки гипотезы, а не расчёта дисперсии отношения" in src
    assert "z_i" not in src and "z_i =" not in src
    assert "R̂·s_i" not in src and "r_i − R̂" not in src
    # слово «линеаризация» в блоке — только про различение приёмов и отдельный абзац о другом приёме
    assert len(re.findall(r"[Лл]инеаризаци", src)) == 2
