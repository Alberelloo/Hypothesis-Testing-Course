"""Тесты ENV-07: главная страница, чистка паспорта, пустые титулы, дубль заголовка.

Спека не отделена от бэклога; инварианты ENV-25/26/41/42 — из IMPROVEMENT-BACKLOG.md.
Только stdlib + pytest + фикстура built_site; браузер и Node не запускаются.
env/build.py загружается importlib из ROOT/env/build.py; ноутбук — json.loads.
"""
import importlib.util
import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from exec_helpers import ROOT, build_site
from hours_canon import HOURS


def _load_env_build():
    spec = importlib.util.spec_from_file_location("env_build", str(ROOT / "env" / "build.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


env = _load_env_build()


def _env_dir(site):
    return site.out / "env"


def _all_lessons(site):
    return json.loads((_env_dir(site) / "manifest.json").read_text(encoding="utf-8"))["lessons"]


def _manifest(site):
    return json.loads((_env_dir(site) / "manifest.json").read_text(encoding="utf-8"))


def _data(site, slug):
    return json.loads((_env_dir(site) / "data" / f"{slug}.json").read_text(encoding="utf-8"))


def _src(*parts):
    return (ROOT.joinpath(*parts)).read_text(encoding="utf-8")


def _atx_title(src):
    first = src.split("\n", 1)[0]
    m = re.match(r"^ {0,3}#{1,6}\s+(.+?)\s*$", first)
    return m.group(1).rstrip("#").strip() if m else None


def _canon_key(l):
    return f"{l['number']:02d}" if l["kind"] == "theory" else f"П{l['number']}"


# ---------------------------------------------------------------- ENV-25 (главная)

def test_ENV25_blocks_cover_all_lessons_with_type_and_hours(built_site):
    manifest = _manifest(built_site)
    lessons = manifest["lessons"]
    assert len(lessons) == 24

    blocks = manifest["blocks"]
    assert len(blocks) == 7, "главная строится по модулям M1–M7 из PLAN.md"
    slugs_in_blocks = [s for b in blocks for s in b["slugs"]]
    assert len(slugs_in_blocks) == 24
    assert len(set(slugs_in_blocks)) == 24, "занятие встречается ровно в одном блоке"
    assert set(slugs_in_blocks) == {l["slug"] for l in lessons}
    for b in blocks:
        assert b["id"].startswith("M") and b["title"], b
        assert b["slugs"], b["id"]

    for l in lessons:
        assert l["kind"] in ("theory", "practice"), l["slug"]
        assert l["hours"] == HOURS[_canon_key(l)], l["slug"]
        assert l["block"] is not None, l["slug"]
        assert isinstance(l["about"], str) and l["about"].strip(), l["slug"]

    js = _src("env", "js", "index.js")
    assert "manifest.blocks" in js
    # ENV-20 (решение заказчика): режим один — чтение. Действия «Вести» больше нет, отдельной кнопки
    # «Читать» тоже нет: название занятия — ссылка на read.html#<slug>. Проверка ENV-25 «на главной есть
    # Вести» заменена противоположной и более сильной (все 24 занятия открываются по названию —
    # tests/test_ENV20.py::test_env84_main_single_read_mode_title_is_link), а не ослаблена.
    assert "Вести" not in js and "'Читать'" not in js and "lesson-action" not in js
    assert "presenter.html" not in js and "audience.html" not in js
    assert "title.href = 'read.html#' + l.slug" in js
    assert "l.hours" in js


# ---------------------------------------------------------------- ENV-26 (паспорт)

# Страницы среды и их приводные данные. source-ячейки data/*.json и notebooks/*.ipynb
# исключены намеренно: это байт-в-байт контент занятия (ENV-01-B, ENV-1), а не «страница среды».
def test_ENV26_no_passport_plaque_on_pages(built_site):
    env_dir = _env_dir(built_site)
    bad = ("Мини-блок", "Время:", "Статус:")
    page_files = ["index.html", "read.html", "audience.html", "presenter.html", "manifest.json"]
    for rel in page_files:
        text = (env_dir / rel).read_text(encoding="utf-8")
        for token in bad:
            assert token not in text, (rel, token)
    for p in list((env_dir / "js").glob("*.js")) + list((env_dir / "css").glob("*.css")):
        text = p.read_text(encoding="utf-8")
        for token in bad:
            assert token not in text, (p.name, token)
    for p in (env_dir / "notes").glob("*.json"):
        text = p.read_text(encoding="utf-8")
        for token in bad:
            assert token not in text, (p.name, token)

    # Источник плашки убран: в манифесте нет readme.passport, в чтении нет .passport.
    manifest = _manifest(built_site)
    for l in manifest["lessons"]:
        assert "readme" not in l, l["slug"]
    read_js = _src("env", "js", "read.js")
    assert "passport" not in read_js


# ---------------------------------------------------------------- ENV-41 (пустые слайды)

def _strip_heading(src):
    first = src.split("\n", 1)[0]
    if re.match(r"^\s{0,3}#{1,6}\s+\S", first):
        idx = src.find("\n")
        return "" if idx == -1 else src[idx + 1:]
    return src


def _cell_visible(cell, title_cell):
    if cell.get("type") == "markdown":
        src = cell.get("source", "")
        if title_cell:
            src = _strip_heading(src)
        return bool(src.strip())
    if cell.get("type") == "code":
        return bool((cell.get("source") or "").strip()) or bool(cell.get("outputs"))
    return bool((cell.get("source") or "").strip())


def _slide_has_content(slide, cells):
    title_i = None
    for i in slide["cells"]:
        c = cells[i]
        if c.get("type") == "markdown" and _atx_title(c.get("source", "")):
            title_i = i
            break
    return any(_cell_visible(cells[i], i == title_i) for i in slide["cells"])


def test_ENV41_no_empty_slide(built_site):
    for l in _all_lessons(built_site):
        data = _data(built_site, l["slug"])
        for s in data["slides"]:
            if not _slide_has_content(s, data["cells"]):
                assert s.get("subtitle"), (l["id"], s["n"])
                assert re.match(r"^(Лекция|Практика) · \d+(?:\.\d+)? ч$", s["subtitle"]), (l["id"], s["n"])
    # Заявленный кейс: первый слайд лекции 10 не пуст.
    d10 = _data(built_site, "l10")
    assert d10["slides"][0].get("subtitle") == "Лекция · 1.5 ч"
    r = _src("env", "js", "render.js")
    assert "slide.subtitle" in r
    assert "slide-subtitle" in r


def test_ENV41_add_subtitles_synthetic():
    # Титульный слайд из одного заголовка получает подзаголовок; слайд с телом — нет.
    data = {
        "cells": [
            {"i": 0, "type": "markdown", "source": "# Титул\n", "outputs": [], "role": "content"},
            {"i": 1, "type": "markdown", "source": "текст\n", "outputs": [], "role": "content"},
        ],
        "slides": [
            {"n": 0, "cells": [0]},
            {"n": 1, "cells": [1]},
        ],
    }
    env._add_subtitles(data, "Лекция", 1.5)
    assert data["slides"][0]["subtitle"] == "Лекция · 1.5 ч"
    assert "subtitle" not in data["slides"][1]


# ---------------------------------------------------------------- ENV-42 (дубль заголовка)

def _norm_title(t):
    s = t.lower()
    s = re.sub(r"^\s*\d+\s*\.\s*", "", s)              # «1.»
    s = re.sub(r"^\s*(?:п\s*\d+|\d+)\s*\.?\s*", "", s)  # «01.» / «П1.»
    s = re.sub(r"\([^)]*\)", "", s)                      # «(Sequential testing)»
    s = re.sub(r"[^0-9a-zа-яё]+", "", s)
    return s


def test_ENV42_title_not_duplicated(built_site):
    for l in _all_lessons(built_site):
        data = _data(built_site, l["slug"])
        h1 = l["id"] + ". " + l["title"]
        first_heading = None
        for c in data["cells"]:
            if c["role"] in ("notes", "skip"):
                continue
            if c["type"] == "markdown":
                t = _atx_title(c.get("source", ""))
                if t is not None:
                    first_heading = t
                    break
        assert first_heading is not None, l["slug"]
        assert _norm_title(first_heading) == _norm_title(h1), l["slug"]

    r = _src("env", "js", "render.js")
    assert "export function normalizeTitle" in r
    assert r.index("нормализация заголовка") < r.index("export function renderSlideCells")
    read_js = _src("env", "js", "read.js")
    assert "normalizeTitle" in read_js
    assert "titleCell" in read_js
