"""L01-02: убрать «Проверьте себя» из лекции 01 и вернуть номера списков с KaTeX в чтении.

L01-03: CSS-часть L01-02 заменена — скролл живёт на обёртке `.li-scroll`, а не на `<li>`.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NB = ROOT / "1. Дизайн и анализ экспериментов" / "01. Статистика в Python. Бутстрап" / "lecture.ipynb"
CSS = ROOT / "env" / "css" / "app.css"


def _nb():
    return json.loads(NB.read_text(encoding="utf-8"))


def test_l01_self_check_removed():
    nb = _nb()
    assert len(nb["cells"]) == 95
    ids = [(c.get("metadata") or {}).get("id") for c in nb["cells"]]
    assert "b12a-01-check" not in ids
    text = "\n".join("".join(c.get("source", [])) for c in nb["cells"])
    assert "Проверьте себя" not in text
    # deck-слайды не потеряны: удалённый блок не был слайдом
    assert len([c for c in nb["cells"] if (c.get("metadata") or {}).get("slideshow")]) == 45


def test_li_scroll_lives_on_wrapper_not_li():
    css = CSS.read_text(encoding="utf-8")
    # L01-03: скролл перенесён с li на обёртку; `<li>` не scroll-контейнер и не inside.
    code = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    assert ".read .markdown li:has(" not in code
    assert "list-style-position" not in code
    assert ".read .markdown li > .li-scroll" in code
