"""L01-02: убрать «Проверьте себя» из лекции 01 и вернуть номера списков с KaTeX в чтении."""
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


def test_li_with_katex_markers_are_inside_scroll_container():
    css = CSS.read_text(encoding="utf-8")
    rule = (
        ".read .markdown li:has(.katex):not(:has(.katex-display)):not(:has(> p)) "
        "{ list-style-position: inside; }"
    )
    assert rule in css
    # loose-списки (<li><p>…): не делаем сам li scroll-контейнером, иначе «inside» ломает
    # блочный пункт (номер уезжает на отдельную строку / теряется). Скроллится p, маркер — outside.
    loose_rule = (
        ".read .markdown li:has(> p):has(.katex):not(:has(.katex-display)) "
        "{ overflow: visible; list-style-position: outside; }"
    )
    assert loose_rule in css
    # исходное правило горизонтального скролла сохранено
    assert ".read .markdown li:has(.katex):not(:has(.katex-display)) { overflow-x: auto; overflow-y: hidden; }" in css
