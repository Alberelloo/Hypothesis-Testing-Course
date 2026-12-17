"""ENV-56c — инварианты репозитория читки на **экспорте** и на **собранном сайте** (specs/ENV-56.md, ENV-171…174).

56a проверял исходник (README курса), 56b — структуру экспорта и паспорт; здесь то, что раньше не покрывалось:

  ENV-171  паспорт читателя — на всех страницах сайта (`docs/**/*.md` и markdown-ячейки `*.ipynb`) нет строк
           паспорта `**Курс:**` / `**Статус:**` / `**Мини-блок:**`; `**Время:**` встречается только в шапке
           разминки `> **Семинар:** … · **Время:** N–M минут` страниц банка (`course-1/bank/*.md`) — это не
           паспорт, а шапка разминки. Легенда карты («Сплошная рамка узла — …») и ссылка на «Лекторий»
           на странице курса отсутствуют (ADR 0046).
  ENV-172  внутренних упоминаний нет ни в одном из README экспорта (корневой, `lectures/README.md`,
           `practices/README.md`, 24 README занятий) — те же регулярные выражения, что в 56a.
  ENV-173  линкчек (`tests/linkcheck.py`): (а) все относительные ссылки `*.md` экспорта и markdown-ячеек
           ноутбуков разрешаются в файл/каталог внутри корня; (б) на сайте (`--source repo`) все ссылки
           страниц — в файл/каталог `docs` или страницу (`page_url`); банк со страницы курса и с главной —
           `course-1/bank/index.md`; репозитория источника и `lectures/bank/` на страницах нет.
           Детекторы: дописанная битая ссылка в копии экспорта / копии сайта — ровно она и попадает в отчёт.
  ENV-174  карта в экспорте (`lectures/README.md`): 7 тем, 24 строки-ссылки, уровни, часы, порядок = PLAN.md,
           Mermaid = таблице (click href = путь из таблицы, порядок click = порядку строк) — 56a покрывал
           только исходник, здесь — читка с перенумерованными практиками.

Экспорт и сборка — fixtures 56b (`exported`, `built`): неглубокий клон HEAD → `practice_kit export` →
`build_site.py --source repo --reader <экспорт>`.
"""
import json
import re
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_ENV56 as src  # noqa: E402  — константы исходника: THEMES, BASE, ADVANCED, plan_order, INTERNAL_RX
import hours_canon as hc  # noqa: E402
import linkcheck as lc  # noqa: E402
from test_ENV56b import exported, built  # noqa: E402,F401 — pytest fixtures (свой экземпляр на модуль)

ALL_NUMS = src.ALL_NUMS
H3 = re.compile(r"^### (.+)$", re.M)
PASSPORT_MARKS = ("**Курс:**", "**Статус:**", "**Мини-блок:**")
WARMUP_HEADER = "> **Семинар:**"
# ENV-59: страница «Практики» (`practices/README.md` читки) — часы практики в строке опор; это `items[].hours`
# export.json (test_ENV59 сверяет), не паспорт: строка допускается только на этой странице и только в таком виде.
PRACTICES_PAGE = "course-1/practices.md"
PRACTICES_DEPS = "**Основывается на:**"
PRACTICES_HOURS_RX = re.compile(r"· \*\*Время:\*\* [\d.]+ ч$")


def reader_name(num):
    """Имя папки занятия в читке: лекция — имя исходника; практика `ПN. X` → `17+N. X`."""
    name = src.CORPUS[num].name
    return name if num[0].isdigit() else f"{17 + int(num[1:]):02d}. {name[4:]}"


def reader_link(num):
    """Ссылка на папку занятия из `lectures/README.md`: лекция — сосед, практика — `../practices/…`."""
    name = reader_name(num)
    return f"{name}/" if num[0].isdigit() else f"../practices/{name}/"


def markdown_cells(path):
    nb = json.loads(Path(path).read_text(encoding="utf-8"))
    return ["".join(c["source"]) for c in nb["cells"] if c.get("cell_type") == "markdown"]


def site_pages(docs):
    """`[(rel, текст)]` — все страницы сайта: `*.md` и markdown-ячейки `*.ipynb`."""
    out = []
    for p in sorted(Path(docs).rglob("*")):
        if p.suffix == ".md":
            out.append((p.relative_to(docs).as_posix(), p.read_text(encoding="utf-8")))
        elif p.suffix == ".ipynb":
            for i, text in enumerate(markdown_cells(p)):
                out.append((f"{p.relative_to(docs).as_posix()}#cell{i}", text))
    return out


def reader_tables(text):
    """[(тема, заголовок, [[ячейки], …])] — таблицы под `### <тема>` раздела «Список материалов» читки."""
    s = text.index("## Список материалов\n")
    e = text.find("\n## ", s + 1)
    out, cur = [], None
    for line in text[s:e if e != -1 else len(text)].splitlines():
        h = H3.match(line)
        if h:
            cur = [h.group(1).strip(), None, []]
            out.append(cur)
            continue
        if cur is None or not line.startswith("|"):
            continue
        cells = src.split_row(line)
        if cells[0] == "№":
            cur[1] = cells
        elif not all(re.fullmatch(r"-+", c) for c in cells):
            cur[2].append(cells)
    return [tuple(x) for x in out]


# ---------------------------------------------------------------- ENV-171: паспорт читателя
def test_env171_no_passport_on_site_pages(built):
    docs = built["out"] / "docs"
    pages = site_pages(docs)
    assert len(pages) >= 24 + 9 + 2, len(pages)                       # 24 занятия, банк, главная, страница курса
    warmup = 0
    for rel, text in pages:
        for mark in PASSPORT_MARKS:
            assert mark not in text, f"{rel}: строка паспорта «{mark}»"
        for line in text.splitlines():
            if "**Время:**" not in line:
                continue
            is_warmup_header = rel.startswith("course-1/bank/") and line.startswith(WARMUP_HEADER)
            # ENV-59: на странице «Практики» — только строка опор практики (часы = items[].hours, test_ENV59)
            is_practice_hours = rel == PRACTICES_PAGE and line.startswith(PRACTICES_DEPS) \
                and PRACTICES_HOURS_RX.search(line) is not None
            assert is_warmup_header or is_practice_hours, f"{rel}: «**Время:**» вне шапки разминки: {line!r}"
            warmup += is_warmup_header
    assert warmup >= 1, "шапка разминки банка с временем не найдена (правило ENV-171 устарело)"
    course = (docs / "course-1" / "index.md").read_text(encoding="utf-8")
    assert "Сплошная рамка узла" not in course and "пунктир" not in course, "легенда карты осталась на странице"
    assert "«Лекторий»" not in course and "env/index.html" not in course, "ссылка на непубликуемый бандл"


# ---------------------------------------------------------------- ENV-172: без внутренних упоминаний
def _reader_readmes(exported):
    tree = exported["tree"]
    yield "README.md", tree["README.md"].decode("utf-8")
    yield "lectures/README.md", tree["lectures/README.md"].decode("utf-8")
    yield "practices/README.md", tree["practices/README.md"].decode("utf-8")
    for num in ALL_NUMS:
        name = reader_name(num)
        rel = f"lectures/{name}" if num[0].isdigit() else f"practices/{name}"
        yield f"{rel}/README.md", tree[f"{rel}/README.md"].decode("utf-8")


@pytest.mark.parametrize("kind", ["generated", "lessons"])
def test_env172_no_internals_in_reader_readmes(exported, kind):
    bad = []
    for rel, text in _reader_readmes(exported):
        is_lesson = "/README.md" in rel
        if (kind == "lessons") != is_lesson:
            continue
        for rx, name in src.INTERNAL_RX:
            if name == "M1-M7" and is_lesson:          # в README занятий M2/M3 — метки сценариев (как в 56a)
                continue
            if re.search(rx, text):
                bad.append((rel, name))
    assert not bad, bad


def test_env172_reader_readme_set_is_27(exported):
    assert len(list(_reader_readmes(exported))) == 27


# ---------------------------------------------------------------- ENV-173: линкчек
def test_env173_export_links_resolve(exported):
    report = lc.check_export(exported["out"], notebooks=True)
    assert report["links"] > 150 and report["problems"] == [], lc.format_report(report)


def test_env173_site_links_resolve(built):
    report = lc.check_site(built["out"] / "docs")
    assert report["links"] > 100 and report["problems"] == [], lc.format_report(report)


def test_env173_no_source_repo_or_internal_bank_paths(exported, built):
    pages = site_pages(built["out"] / "docs")
    for rel, text in pages:
        assert lc.SOURCE_REPO not in text, f"{rel}: репозиторий источника на странице"
        assert "lectures/bank/" not in text, f"{rel}: внутренний путь банка на странице"
    for rel, text in _reader_readmes(exported):
        assert "lectures/bank/" not in text, rel


def test_env173_bank_link_from_course_and_index(built):
    docs = built["out"] / "docs"
    for page in ("index.md", "course-1/index.md"):
        links = [lc.target_path(t) for _, t in lc.iter_targets((docs / page).read_text(encoding="utf-8"))]
        resolved = {lc._resolve(docs / Path(page).parent, t, docs)[0] for t in links if t}
        assert lc.BANK_PAGE in resolved, (page, resolved)


def test_env173_linkcheck_detects_broken_link_in_export_copy(exported, tmp_path):
    copy = tmp_path / "reader"
    shutil.copytree(exported["out"], copy)
    readme = next((copy / "practices").glob("18.*/README.md"))
    readme.write_text(readme.read_text(encoding="utf-8") + "\n[битая](data/missing.csv)\n", encoding="utf-8")
    report = lc.check_export(copy)
    assert [(w.split(":")[0], t, r) for w, t, r in report["problems"]] == [
        (readme.relative_to(copy).as_posix(), "data/missing.csv", "нет файла или каталога")], report["problems"]


def test_env173_linkcheck_detects_broken_link_in_site_copy(built, tmp_path):
    copy = tmp_path / "docs"
    shutil.copytree(built["out"] / "docs", copy)
    page = copy / "course-1" / "index.md"
    # `../env/index.html` — корень сайта без такого файла (так выглядела ссылка на «Лекторий» из 56b);
    # `nope.md` — рядом со страницей; `../../outside.md` — за пределами docs (сайт публикуется без соседних каталогов).
    page.write_text(page.read_text(encoding="utf-8")
                    + "\n[а](../env/index.html) [б](nope.md) [в](../../outside.md)\n", encoding="utf-8")
    problems = sorted((t, r) for _, t, r in lc.check_site(copy)["problems"])
    assert problems == [("../../outside.md", "вне docs (не публикуется)"),
                        ("../env/index.html", "нет файла, каталога или страницы"),
                        ("nope.md", "нет файла, каталога или страницы")], problems


# ---------------------------------------------------------------- ENV-174: карта в экспорте
def test_env174_seven_themes_24_rows_levels_hours(exported):
    tables = reader_tables(exported["tree"]["lectures/README.md"].decode("utf-8"))
    assert [t for t, _, _ in tables] == src.THEMES
    rows = [(t, r) for t, _, rs in tables for r in rs]
    assert len(rows) == 24, len(rows)
    seen = []
    for theme, r in rows:
        num, material, level, deps, hours = r
        seen.append(num)
        name = reader_name(num)
        assert material == f"[{name}](<{reader_link(num)}>)", (num, material)
        assert level == ("база" if num in src.BASE else "продвинутый"), (num, level)
        assert float(hours) == pytest.approx(hc.HOURS[num]), (num, hours)
        assert deps == (", ".join(src.DEPS[num]) if num[0] == "П" else ""), (num, deps)
    assert sorted(seen) == sorted(ALL_NUMS)


def test_env174_rows_and_order_follow_plan(exported):
    text = exported["tree"]["lectures/README.md"].decode("utf-8")
    order = src.plan_order()
    pos = {n: i for i, n in enumerate(order)}
    for _, _, rs in reader_tables(text):
        ps = [pos[r[0]] for r in rs]
        assert ps == sorted(ps), "строки темы не в рекомендуемом порядке"
    rec = [l for l in text.splitlines() if l.startswith("Рекомендуемый порядок:")]
    assert len(rec) == 1 and [x.strip() for x in rec[0].split(":", 1)[1].strip().split("→")] == order


def test_env174_mermaid_equals_tables(exported):
    text = exported["tree"]["lectures/README.md"].decode("utf-8")
    s = text.index("```mermaid\n") + len("```mermaid\n")
    block = text[s:text.index("\n```", s)]
    nodes = dict(re.findall(r'^\s*(n\w+)\["([^"]+)"\]\s*$', block, re.M))
    clicks = re.findall(r'^\s*click (n\w+) href "([^"]+)"\s*$', block, re.M)
    assert len(nodes) == 24 and len(clicks) == 24
    rows = [(t, r) for t, _, rs in reader_tables(text) for r in rs]
    num_by_name = {reader_name(n): n for n in ALL_NUMS}
    assert set(nodes.values()) == set(num_by_name)
    assert [num_by_name[nodes[k]] for k, _ in clicks] == [r[0] for _, r in rows], "порядок click ≠ порядку строк"
    for node, href in clicks:
        assert href == reader_link(num_by_name[nodes[node]]), (node, href)
    assert block.count("subgraph") == 7 and "flowchart LR" in block
