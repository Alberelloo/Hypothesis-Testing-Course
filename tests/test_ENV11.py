"""Тесты ENV-11: главная страница v2 и оглавление v2.

Инварианты ENV-53…ENV-57 — из IMPROVEMENT-BACKLOG.md (задача ENV-11). Только stdlib + pytest
и фикстура built_site; браузер и Node не запускаются. env/build.py загружается importlib.
"""
import importlib.util
import json
import re
from pathlib import Path

from exec_helpers import ROOT


def _load_env_build():
    spec = importlib.util.spec_from_file_location("env_build", str(ROOT / "env" / "build.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


env = _load_env_build()


def _manifest(site):
    return json.loads((site.out / "env" / "manifest.json").read_text(encoding="utf-8"))


def _src(*parts):
    return (ROOT.joinpath(*parts)).read_text(encoding="utf-8")


# Канон порядка прохождения (PLAN.md §«Порядок прохождения»), зафиксирован заказчиком ENV-11.
PLAN_ORDER = [
    ("M1", ["l01", "l02", "p1"]),
    ("M2", ["l04", "l08", "l06", "l07", "p2"]),
    ("M3", ["l05", "l03"]),
    ("M4", ["l09", "l10", "p4"]),
    ("M5", ["l11", "l12", "p3", "p5"]),
    ("M6", ["l13", "p6", "l14", "l15"]),
    ("M7", ["l16", "l17", "p7"]),
]


# ---------------------------------------------------------------- ENV-53 (порядок + шаги)

def test_ENV53_order_matches_plan_and_steps_monotonic(built_site):
    manifest = _manifest(built_site)
    # Парсер PLAN.md (один источник правды для manifest.blocks) отдаёт канон.
    parsed = [(b["id"], b["slugs"]) for b in env._parse_blocks(ROOT / "PLAN.md")]
    assert parsed == PLAN_ORDER
    # Манифест, по которому строит главную index.js, совпадает с каноном.
    assert [(b["id"], b["slugs"]) for b in manifest["blocks"]] == PLAN_ORDER

    # Шаг внутри блока — позиция в порядке прохождения (1..N, монотонно), а не номер занятия.
    js = _src("env", "js", "index.js")
    assert "manifest.blocks" in js
    assert "idx + 1" in js
    # Порядок не сортируется по номеру занятия (не переопределяется в JS).
    assert ".sort(" not in js


# ---------------------------------------------------------------- ENV-54 (одна строка, без рамок)

def test_ENV54_single_line_description_under_limit(built_site):
    for l in _manifest(built_site)["lessons"]:
        about = l["about"]
        assert isinstance(about, str) and about.strip(), l["slug"]
        assert "\n" not in about, l["slug"]
        assert len(about) <= 120, (l["slug"], len(about), about)


def test_ENV54_no_card_frame_on_lesson_rows(built_site):
    css = _src("env", "css", "app.css")
    m = re.search(r"\.lesson-row\s*\{([^}]*)\}", css)
    assert m, "нет правила .lesson-row"
    body = m.group(1)
    # Рамка-карточка на элементе занятия запрещена: нет рамки, фона и скругления.
    assert "border" not in body
    assert "background" not in body
    assert "border-radius" not in body


def test_ENV54_first_sentence_truncates_on_word_boundary():
    # Первое предложение целиком, если влезает в лимит.
    assert env._first_sentence("Первое. Второе.", 120) == "Первое."
    # Длинное первое предложение режется по границе слова (не рвёт слово) и завершается «…».
    s = " ".join(["слово"] * 30) + ". Хвост."
    r = env._first_sentence(s, 120)
    assert len(r) <= 120
    assert r.endswith("…"), r
    assert r[:-1].endswith("слово"), r


# ---------------------------------------------------------------- ENV-55 (три признака иерархии)

def test_ENV55_toc_levels_distinguished_by_three_properties(built_site):
    css = _src("env", "css", "app.css")
    for lvl in ("toc-l0", "toc-l1", "toc-l2", "toc-l3"):
        m = re.search(r"\.toc-sidebar\s+\." + lvl + r"\s*\{([^}]*)\}", css)
        assert m, f"нет правила {lvl}"
        body = m.group(1)
        assert "padding-left" in body, lvl
        assert "font-size" in body, lvl
        assert "font-weight" in body and "color" in body, lvl


# ---------------------------------------------------------------- ENV-56 (нет дубля номера)

def test_ENV56_no_double_numbering_in_toc(built_site):
    presenter = _src("env", "js", "presenter.js")
    read = _src("env", "js", "read.js")
    css = _src("env", "css", "app.css")
    # Префикс-номер слайда (span.toc-num «N. ») убран; заголовок несёт свою нумерацию сам.
    assert "toc-num" not in presenter
    assert "toc-num" not in read
    assert "toc-num" not in css
    assert "(n + 1)" not in presenter


# ---------------------------------------------------------------- ENV-57 (сдержанный активный пункт)

def test_ENV57_active_item_uses_thin_left_bar_not_outline(built_site):
    css = _src("env", "css", "app.css")
    base = re.search(r"\.toc-sidebar\s+a\s*\{([^}]*)\}", css)
    assert base, "нет базового правила .toc-sidebar a"
    assert "border-left: 2px" in base.group(1), "тонкая (2px) полоса слева задаётся в базовом правиле"
    cur = re.search(r"\.toc-sidebar\s+a\.current\s*\{([^}]*)\}", css)
    assert cur, "нет правила .toc-sidebar a.current"
    body = cur.group(1)
    assert "border-left-color" in body, "активный пункт подсвечивается полосой слева"
    assert "outline" not in body, "нет широкой обводки на всю ширину"
    assert "box-shadow" not in body, "старая широкая полоса (inset box-shadow) убрана"


# ---------------------------------------------------------------- ENV-59 (понятные подписи, без кодов M/П)

def test_ENV59_no_module_or_practice_code_captions(built_site):
    """ENV-59: в отрендеренной главной нет подписей-аббревиатур вида ``\\bM\\d\\b`` / ``\\bП\\d\\b``.

    Главную строит index.js из manifest.blocks. Подписи больше не берут сырой код:
    чип навигации — короткое имя модуля (block.short), заголовок блока — «Модуль N · Название»,
    номер практики — обычная цифра («Практика 1»). Технический id блока остаётся только якорем.
    """
    manifest = _manifest(built_site)
    js = _src("env", "js", "index.js")

    # Сырой код блока больше не печатается подписью (ни чипом, ни заголовком модуля).
    assert "textContent = block.id" not in js, "чип навигации не должен печатать block.id"
    assert "code.textContent = block.id" not in js, "заголовок модуля не должен печатать block.id"
    assert "'Модуль ' + moduleNumber" in js, "заголовок блока — «Модуль N · Название»"
    assert "block.short" in js, "чип навигации берёт короткое имя модуля"

    # Номер практики — обычная цифра, тип — словом («Практика 1», не «Практика П1»).
    assert "П' + l.number" not in js, "номер практики больше не «П» + число"
    assert "'Практика'" in js, "тип практики печатается словом"
    assert "padStart(2, '0')" in js, "номер лекции остаётся «01…17»"

    # Подписи модулей (короткое имя чипа и название заголовка) не содержат кодов M\\d / П\\d.
    for b in manifest["blocks"]:
        assert re.search(r"\bM\d\b", b["short"]) is None, (b["id"], "short", b["short"])
        assert re.search(r"\bП\d\b", b["short"]) is None, (b["id"], "short", b["short"])
        assert re.search(r"\bM\d\b", b["title"]) is None, (b["id"], "title", b["title"])
        assert re.search(r"\bП\d\b", b["title"]) is None, (b["id"], "title", b["title"])
