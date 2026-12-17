"""ENV-59: страница «Практики» сайта из репозитория читки (specs/ENV-56.md, открытый вопрос 5; ADR 0046).

`practices/README.md` экспорта (генерирует `export.py::_practices_readme`: на каждую практику — заголовок-имя
папки, ссылка на папку, опоры, время, «Отрабатывается») с ENV-59 публикуется страницей сайта
`course-1/practices.md` в режиме `--source repo` — в nav сразу после «Обзор курса». Инварианты:

  - страница построена кодом рабочего дерева: H1 «Практики», 7 разделов `## <NN. имя папки>` в порядке
    `export.json`; каждая ссылка читки на папку занятия («Открыть практику», опоры) — страница стенда
    (`p1.ipynb`, `l01.ipynb`), ссылка на карту курса (`../lectures/README.md` в читке) — страница курса
    (`index.md`); угловых ссылок `(<…>)`, путей читки и репозитория источника на странице нет;
  - часы: `**Время:** X ч` в каждом разделе = `items[].hours` export.json (канон, не набраны руками); ENV-171
    допускает `**Время:**` на странице только в этой строке;
  - линкчек сайта — 0 проблем, страница проверена (детектор: дописанная на страницу битая ссылка — ровно она);
  - nav: строка «Практики» сразу после «Обзор курса», банк — следом, заголовок курса без «# » (H1 читки без
    номера, ENV-56a); детектор — без строки nav страница недостижима (проверка красная);
  - `--source source`: страницы и строки nav нет (файла читки в source-режиме не существует), сборка rc 0.

Экспорт и сборка — fixtures 56b (`exported`, `built`): неглубокий клон HEAD → `practice_kit export` →
`build_site.py --source repo --reader <экспорт>` кодом рабочего дерева.
"""
import os
import re
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import linkcheck as lc  # noqa: E402
from test_ENV56b import _run, built, exported  # noqa: E402,F401  (fixtures — свой экземпляр на модуль)

PRACTICE_IDS = [f"П{n}" for n in range(1, 8)]
PAGE = "course-1/practices.md"
NAV_COURSE = '  - "Курс 1. Дизайн и анализ экспериментов":'
NAV_OVERVIEW = "    - Обзор курса: course-1/index.md"
NAV_PRACTICES = f"    - Практики: {PAGE}"
ANGLE_RX = re.compile(r"\[([^\]]+)\]\(<([^>]+)>\)")
LINK_RX = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
SECTION_RX = re.compile(r"(?m)^## (\d{2})\. (.+)$")
DEPS_RX = re.compile(r"(?m)^\*\*Основывается на:\*\* (.*) · \*\*Время:\*\* ([\d.]+) ч$")


def catalog_page(target):
    """Ссылка читки на папку занятия → страница стенда: `lectures/01. X/`, `../lectures/01. X/` → `l01.ipynb`;
    `19. X/` (практика) → `p2.ipynb`."""
    num = int(re.match(r"(?:\.\./)?(?:lectures/)?(\d{2})\. ", target).group(1))
    return f"l{num:02d}.ipynb" if num <= 17 else f"p{num - 17}.ipynb"


def nav_practices_line(config_text):
    """Детектор nav: строка «Практики» сразу после «Обзор курса» того же курса — она сама; иначе None."""
    lines = config_text.split("\n")
    try:
        i = lines.index(NAV_OVERVIEW)
    except ValueError:
        return None
    return lines[i + 1] if lines[i + 1] == NAV_PRACTICES else None


def page_text(out):
    return (Path(out) / "docs" / PAGE).read_text(encoding="utf-8")


def practice_items(doc):
    return [i for i in doc["items"] if i["kind"] == "practice"]


# ------------------------------------------------------------------ страница построена, ссылки — страницы стенда
def test_env59_practices_page_links_are_site_pages(exported, built):
    items = practice_items(exported["doc"])
    assert [i["id"] for i in items] == PRACTICE_IDS
    assert f"practices page: {PAGE}, nav lines added: 1" in built["proc"].stdout
    text = page_text(built["out"])
    assert text.startswith("# Практики\n") and text.count("\n### Отрабатывается\n") == 7
    names = [i["path"].split("/", 1)[1] for i in items]            # «18. ЦПТ. …» — папки читки
    assert all(re.match(r"\d{2}\. ", n) for n in names)
    assert SECTION_RX.findall(text) == [(n[:2], n[4:]) for n in names]
    # Каждая ссылка читки на папку занятия → страница стенда, в том же порядке и с теми же подписями;
    # ссылка на карту курса (`../lectures/README.md`) → страница курса.
    src = (exported["out"] / "practices" / "README.md").read_text(encoding="utf-8")
    assert "[карте курса](../lectures/README.md)" in src
    angle = ANGLE_RX.findall(src)
    assert sum(label == "Открыть практику" for label, _ in angle) == 7 and len(angle) > 7   # + опоры практик
    expected = [("карте курса", "index.md")] + [(label, catalog_page(target)) for label, target in angle]
    assert LINK_RX.findall(text) == expected
    assert "(<" not in text and "../" not in text and "lectures/" not in text and "practices/" not in text
    assert lc.SOURCE_REPO not in text and "lectures/bank/" not in text


def test_env59_hours_on_page_equal_export(exported, built):
    hours = {i["id"]: i["hours"] for i in practice_items(exported["doc"])}
    text = page_text(built["out"])
    sections = re.split(r"(?m)^## ", text)[1:]
    assert len(sections) == 7 and text.count("**Время:**") == 7
    for sec in sections:
        num = int(sec[:2])
        m = DEPS_RX.search(sec)
        assert m, sec[:80]
        assert float(m.group(2)) == hours[f"П{num - 17}"], f"П{num - 17}: {m.group(2)} ч против {hours[f'П{num - 17}']}"
        for label, target in LINK_RX.findall(m.group(1)):   # подпись опоры = имя папки читки → та же страница
            assert catalog_page(label + "/") == target, (label, target)


# ------------------------------------------------------------------ линкчек: 0 проблем, детектор
def test_env59_site_linkcheck_zero_and_page_checked(built, tmp_path):
    docs = built["out"] / "docs"
    report = lc.check_site(docs)
    assert report["problems"] == [], lc.format_report(report)
    page_url = lc._site_page_url()
    targets = lc.site_targets(docs, page_url)
    checked = 0
    for _, target in lc.iter_targets(page_text(built["out"])):
        tp = lc.target_path(target)
        if tp is None:
            continue
        checked += 1
        resolved = [lc._resolve(docs / base, tp, docs) for base in lc._site_bases(docs, PAGE, page_url)]
        assert any(not out and (rel in targets or rel.rstrip("/") in targets) for rel, out in resolved), target
    assert checked == len(LINK_RX.findall(page_text(built["out"]))) == 27   # карта + «Открыть практику» ×7 + опоры
    # Детектор: дописанная на страницу битая ссылка — в отчёте ровно она
    copy = tmp_path / "docs"
    shutil.copytree(docs, copy)
    page = copy / PAGE
    page.write_text(page.read_text(encoding="utf-8") + "\n[битая](nope.md)\n", encoding="utf-8")
    problems = lc.check_site(copy)["problems"]
    assert [(w.rsplit(":", 1)[0], t, r) for w, t, r in problems] == [(PAGE, "nope.md", "нет файла, каталога или страницы")]


# ------------------------------------------------------------------ nav: после «Обзор курса», детектор
def test_env59_nav_has_practices_after_overview(built):
    config = (built["out"] / "mkdocs.yml").read_text(encoding="utf-8")
    lines = config.split("\n")
    assert nav_practices_line(config) == NAV_PRACTICES and lines.count(NAV_PRACTICES) == 1
    i = lines.index(NAV_PRACTICES)
    assert lines[i - 2:i] == [NAV_COURSE, NAV_OVERVIEW]            # заголовок курса без «# », «Обзор курса» перед
    assert lines[i + 1].lstrip().startswith('- "Разминки · ')       # банк — следом, порядок остального не менялся
    # Детектор: без строки nav страница недостижима — проверка красная (страница в docs при этом есть)
    assert nav_practices_line(config.replace(NAV_PRACTICES + "\n", "")) is None
    assert nav_practices_line(config.replace(NAV_OVERVIEW + "\n", "")) is None
    assert nav_practices_line(config.replace(NAV_PRACTICES, f"    - Практики: {PAGE[:-3]}.ipynb")) is None


# ------------------------------------------------------------------ source-режим: страницы нет, сборка rc 0
@pytest.fixture(scope="module")
def source_built(tmp_path_factory):
    out = tmp_path_factory.mktemp("env59_site") / "site_build"
    env = dict(os.environ, SITE_BUILD_DIR=str(out))
    env.pop("COURSE_READER_DIR", None)
    proc = _run([str(ROOT / "site" / "build_site.py")], cwd=ROOT, env=env)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return {"out": out, "proc": proc}


def test_env59_source_mode_has_no_practices_page(source_built):
    assert "lessons: 24" in source_built["proc"].stdout and "practices page" not in source_built["proc"].stdout
    assert not (source_built["out"] / "docs" / PAGE).exists()
    config = (source_built["out"] / "mkdocs.yml").read_text(encoding="utf-8")
    assert "practices.md" not in config and "Практики" not in config and NAV_OVERVIEW in config
