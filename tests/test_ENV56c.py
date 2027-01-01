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


def reader_title(num):
    """Видимое имя занятия в README читки: у 01 — «01. Бутстреп» (L01-01), у П2 — имя после В-6 (PLAN-REG)."""
    if num == "01":
        return "01. Бутстреп"
    if num == "П2":
        return "П2. Тестирование новой страницы чекаута. A/B-тест на z-тесте"
    return reader_name(num)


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
    """Таблицы «Лекции» / «Практики» раздела «Список материалов» читки (README-PR) — как в исходнике."""
    return src.readme_tables(text)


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
def test_env174_tables_presentation_text_and_reader_links(exported):
    """README-PR в читке: таблицы «Лекции» (17) и «Практики» (7) — тексты ячеек из презентации, ссылки —
    на каталожные папки читки (лекции — сосед, практики — `../practices/<NN. …>/`)."""
    text = exported["tree"]["lectures/README.md"].decode("utf-8")
    tables = reader_tables(text)
    assert [t for t, _, _ in tables] == ["Лекции", "Практики"], [t for t, _, _ in tables]
    lec_pres, prac_pres = src.presentation_tables()
    # PLAN-REG: в README курса практики перенумерованы (П5 ↔ П6); строки презентации — по старым номерам.
    prac_pres = [prac_pres[i] for i in (0, 1, 2, 3, 5, 4, 6)]
    (_, lec_head, lec_rows), (_, prac_head, prac_rows) = tables
    assert lec_head == ["№", "Лекция", "Цель и умения", "Термины"], lec_head
    assert prac_head == ["№", "Практика", "Цель и умения", "Термины"], prac_head
    assert len(lec_rows) == 17 and len(prac_rows) == 7
    seen = []
    for r, p in zip(lec_rows, lec_pres):
        num, link, goal, terms = r
        assert link == f"[{reader_title(num)}](<{reader_link(num)}>)", (num, link)
        assert goal == p[2] and terms == p[3], num
        seen.append(num)
    for r, p in zip(prac_rows, prac_pres):
        num, link, goal, terms = r
        pnum = "П" + num
        name = reader_name(pnum)
        title = "Тестирование новой страницы чекаута. A/B-тест на z-тесте" if pnum == "П2" else p[1]
        assert link == f"[{title}](<../practices/{name}/>)", (pnum, link)
        assert goal == p[2] and terms == p[3], pnum
        seen.append(pnum)
    assert sorted(seen) == sorted(ALL_NUMS)


def test_env174_theme_card_follows_plan_and_tables_cover_24(exported):
    text = exported["tree"]["lectures/README.md"].decode("utf-8")
    order = src.plan_order()
    card = src.theme_card(text)
    assert [t for t, _ in card] == src.THEMES, card
    assert [n for _, ns in card for n in ns] == order, "Mermaid-карта не в рекомендуемом порядке PLAN.md"
    rec = [l for l in text.splitlines() if l.startswith("Рекомендуемый порядок:")]
    assert len(rec) == 1 and [x.strip() for x in rec[0].split(":", 1)[1].strip().split("→")] == order
    rows = [(t, r) for t, _, rs in reader_tables(text) for r in rs]
    nums = [("П" + r[0] if t == "Практики" else r[0]) for t, r in rows]
    assert sorted(nums) == sorted(ALL_NUMS) and len(nums) == 24
    # уровни (классы Mermaid) и опоры/часы практик (export.json) — как прежде; см. ENV56a/ENV56b
    block = text[text.index("```mermaid\n"):]
    base = re.search(r"^\s*class ([\w,]+) base\s*$", block, re.M).group(1).split(",")
    adv = re.search(r"^\s*class ([\w,]+) adv\s*$", block, re.M).group(1).split(",")
    to_num = {("nP" + n[1:]): "П" + n[1:] for n in ALL_NUMS if n[0] == "П"}
    to_num.update({f"n{n}": n for n in ALL_NUMS if n[0] != "П"})
    assert {to_num[x] for x in base} == set(src.BASE), base
    assert {to_num[x] for x in adv} == set(src.ADVANCED), adv
    doc = exported["doc"]
    hours = {i["id"]: i["hours"] for i in doc["items"] if i["kind"] != "bank"}
    for n in ALL_NUMS:
        assert hours[n] == pytest.approx(hc.HOURS[n]), n


def test_env174_mermaid_nodes_clicks_match_tables_and_plan(exported):
    text = exported["tree"]["lectures/README.md"].decode("utf-8")
    s = text.index("```mermaid\n") + len("```mermaid\n")
    block = text[s:text.index("\n```", s)]
    nodes = dict(re.findall(r'^\s*(n\w+)\["([^"]+)"\]\s*$', block, re.M))
    clicks = re.findall(r'^\s*click (n\w+) href "([^"]+)"\s*$', block, re.M)
    assert len(nodes) == 24 and len(clicks) == 24
    num_by_node = {("nP" + n[1:]): "П" + n[1:] for n in ALL_NUMS if n[0] == "П"}
    num_by_node.update({f"n{n}": n for n in ALL_NUMS if n[0] != "П"})
    rows = [(t, r) for t, _, rs in reader_tables(text) for r in rs]
    table_nums = [("П" + r[0] if t == "Практики" else r[0]) for t, r in rows]
    assert {num_by_node[k] for k in nodes} == set(table_nums) == set(ALL_NUMS)
    # PLAN-REG-2: порядок строк `click` в README курса не совпадает с порядком узлов (REG-1 переставил
    # узлы/цепочки, строки click остались в прежнем порядке) — сверяем покрытие, а не порядок
    assert {num_by_node[k] for k, _ in clicks} == {n for _, ns in src.theme_card(text) for n in ns}, \
        "click покрывают не все узлы карты"
    for node, href in clicks:
        assert href == reader_link(num_by_node[node]), (node, href)
    assert block.count("subgraph") == 6 and "flowchart LR" in block
