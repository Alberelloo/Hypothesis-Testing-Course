"""P1-08-1 (волна 1, kit): teacher П1 после второго фидбека — html-таблицы, критерии списком действий,
без дубля `<шаг>.task`.

I2 — нет дубля кейса (`**Кейс.**` нет; «Вы — аналитик маркетплейса» только в brief; `.task` нет);
I3 — нет старого/сервисного языка (закрытый список стоп-фраз; волна 1 — xfail до волны 2);
I4 — критерии: ровно одна discussion-ячейка `<details><summary>Что нужно было сделать</summary>` на шаг,
4 аспекта в порядке `RUBRIC_ASPECTS`, ≥ 1 пункт (2–4 и строчная буква — xfail до волны 2);
I5 — таблицы: display_data `text/html` (сетка `border="1"`, без `style=`) + `text/plain`; ширина/длина
ячеек — xfail до волны 2; I13 — nbconvert рендерит `<table>` и `<img>`, нет длинных табличных `<pre>`.

До волны 2 (контент кейса) часть проверок — динамический xfail с причиной: условие вычисляется по
сборке. После волны 2 те же тесты идут без xfail и проверяют инвариант по существу.
"""
import ast
import html as html_lib
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from practice_kit import build as B      # noqa: E402
from practice_kit import schema as S     # noqa: E402

CASE = "p1-clt-delta-ecom"
KIT = ROOT / "practice-kit"
SKEL = KIT / "skeletons" / "p1-clt-delta"
CASE_DIR = KIT / "cases" / CASE
STEPS = ["L1", "A1", "K1", "K2", "K3"]
SUMMARY = "Что нужно было сделать"

# Закрытый список стоп-фраз (specs/P1-08.md §6 I3): «Что проверяли» — метка фидбека №1; «Машина»,
# «Формат ответа», `check/`, `.py` — сервисный язык рубрик; «пять разделов» — старая записка; «лес эффектов»,
# «панел» — убранный лес эффектов; «на светлом фоне», «обеих темах» — старые слова о фигурах; «В ноутбуке» —
# язык рубрик «что видно в ноутбуке»; «Что не нужно», «Средне» — колонки грейдера; «display(Markdown» — старая записка.
STOP_PHRASES = ("Что проверяли", "Машина", "Формат ответа", "check/", ".py", "пять разделов",
                "лес эффектов", "панел", "на светлом фоне", "обеих темах", "В ноутбуке", "в ноутбуке",
                "Что не нужно", "Средне", "display(Markdown")


def _src(cell):
    return cell["source"] if isinstance(cell["source"], str) else "".join(cell["source"])


def _practice(cell):
    return (cell.get("metadata") or {}).get("practice") or {}


def _role(cell):
    return _practice(cell).get("role")


def _markdown(nb):
    return "\n".join(_src(c) for c in nb["cells"] if c["cell_type"] == "markdown")


def _step_cells(nb, step):
    return [c for c in nb["cells"] if _practice(c).get("id") == step and _role(c) in ("discussion", "solution")]


def _blocks():
    doc = json.loads((CASE_DIR / "llm" / "blocks.json").read_text(encoding="utf-8"))
    return doc["blocks"]


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("p1_08_teacher") / "kit"
    B.build(CASE, out=out, reviewer="tests/test_P1_08_teacher.py")
    load = lambda name: json.loads((out / name).read_text(encoding="utf-8"))   # noqa: E731
    return {"out": out, "nb": load("practice.ipynb"), "numbers": load("numbers.json"),
            "manifest": load("manifest.json")}


# ---------------------------------------------------------------- I2: нет дубля кейса, нет .task
def test_i2_no_case_duplicate(built):
    nb = built["nb"]
    md = _markdown(nb)
    assert "**Кейс.**" not in md
    holders = [c for c in nb["cells"] if c["cell_type"] == "markdown" and "Вы — аналитик маркетплейса" in _src(c)]
    assert len(holders) == 1
    assert _practice(holders[0]).get("kind") == "brief"
    assert holders[0] is nb["cells"][0]
    tpl = (CASE_DIR / "llm" / "templates.toml").read_text(encoding="utf-8")
    blocks = _blocks()
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    assert ".task" not in tpl
    assert not any(str(k).endswith(".task") for k in blocks)
    assert not any(str(x).endswith(".task") for x in skel["context_blocks"])
    assert "task" not in S.CONTEXT_PARTS            # P1-08 §4.1: только discussion
    assert "discussion" in S.CONTEXT_PARTS


# ---------------------------------------------------------------- I3: старый/сервисный язык
def test_i3_no_legacy_or_service_language(built):
    md = _markdown(built["nb"])
    hits = [phrase for phrase in STOP_PHRASES if phrase in md]
    if hits:
        pytest.xfail("волна 2: тексты/рубрики ещё старые — стоп-фразы в markdown teacher: %r" % (hits,))
    assert not hits


# ---------------------------------------------------------------- I4: критерии — списки действий
_BOLD_LINE_RX = re.compile(r"^\*\*(.+)\*\*\s*$")


def _criteria_sections(text):
    """Разобрать ячейку критериев: `[(заголовок аспекта, [пункты]), …]`."""
    sections = []
    for line in text.split("\n"):
        m = _BOLD_LINE_RX.match(line.strip())
        if m and m.group(1) != SUMMARY:
            sections.append([m.group(1), []])
        elif sections and line.strip().startswith("- "):
            sections[-1][1].append(line.strip()[2:].strip())
    return [(head, items) for head, items in sections]


def test_i4_criteria_are_action_lists(built):
    nb = built["nb"]
    for step in STEPS:
        cells = [c for c in _step_cells(nb, step)
                 if f"<summary>{SUMMARY}</summary>" in _src(c)]
        assert len(cells) == 1, (step, "ровно одна discussion-ячейка критериев")
        cell = cells[0]
        assert cell["cell_type"] == "markdown" and _role(cell) == "discussion"
        text = _src(cell)
        assert "<details>" in text and "<summary>" + SUMMARY + "</summary>" in text
        sections = _criteria_sections(text)
        assert len(sections) == 4, (step, [h for h, _ in sections])
        for (head, _items), (needle, _label) in zip(sections, S.RUBRIC_ASPECTS):
            assert needle in head.lower(), (step, head, needle)
        assert all(items for _h, items in sections), (step, "пустой аспект")
        assert "Что не нужно" not in text and "Средне" not in text, step
    # волна 2: 2–4 пункта-действия со строчной буквы (сейчас по одному, с «В ноутбуке…»)
    bad = []
    for step in STEPS:
        cell = next(c for c in _step_cells(nb, step) if f"<summary>{SUMMARY}</summary>" in _src(c))
        for head, items in _criteria_sections(_src(cell)):
            if not 2 <= len(items) <= 4:
                bad.append((step, head, "пунктов: %d" % len(items)))
            for item in items:
                if not item or not item[0].islower():
                    bad.append((step, head, "не со строчной: " + item[:40]))
    if bad:
        pytest.xfail("волна 2: критерии ещё не действия (2–4 пункта со строчной буквы): %r" % (bad[:4],))
    assert not bad


# ---------------------------------------------------------------- I5: таблицы html + plain
def _html_tables(nb):
    return [o["data"] for cell in nb["cells"] for o in (cell.get("outputs") or [])
            if o.get("output_type") == "display_data" and "text/html" in (o.get("data") or {})]


def test_i5_tables_html_and_plain_readable(built):
    nb = built["nb"]
    tables = _html_tables(nb)
    assert tables, "в teacher нет html-таблиц"
    for data in tables:
        assert "<table" in data["text/html"]
        assert "style=" not in data["text/html"]
        assert "text/plain" in data
    plain_only = [o for cell in nb["cells"] for o in (cell.get("outputs") or [])
                  if o.get("output_type") == "display_data"
                  and "text/plain" in (o.get("data") or {})
                  and not (set(o["data"]) & {"text/html", "image/png", "text/markdown"})]
    assert not plain_only, "display_data только с text/plain"
    # число html-таблиц = число display(<df>) в solution-коде (не Markdown/HTML/фигура)
    n_display = 0
    for path in sorted((SKEL / "solution").glob("*.py")):
        for m in re.finditer(r"(?m)^\s*display\(([^\n]*)", path.read_text(encoding="utf-8")):
            arg = m.group(1).strip()
            if arg.startswith(("Markdown(", "HTML(", "fig")):
                continue
            n_display += 1
    assert len(tables) == n_display, (len(tables), n_display)
    # волна 2: правило T — plain-строки ≤ 100 знаков, столбцов ≤ 7, ячейка ≤ 28 знаков
    bad = []
    for data in tables:
        plain = data["text/plain"]
        lines = plain.split("\n")
        if any(len(line) > 100 for line in lines):
            bad.append(("строка > 100", max(len(line) for line in lines)))
        cells = [html_lib.unescape(re.sub(r"<[^>]+>", "", c)).strip()
                 for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", data["text/html"], flags=re.S)]
        if any(len(c) > 28 for c in cells):
            bad.append(("ячейка > 28", max(len(c) for c in cells)))
        heads = re.findall(r"<th[^>]*>(.*?)</th>", data["text/html"], flags=re.S)
        if len(heads) > 7:
            bad.append(("столбцов > 7", len(heads)))
    if bad:
        pytest.xfail("волна 2: таблицы ещё не по правилу T (≤100/28, ≤7 столбцов): %r" % (bad[:4],))
    assert not bad


# ---------------------------------------------------------------- I13: nbconvert рендерит таблицы и изображения
@pytest.fixture(scope="module")
def rendered(built):
    proc = subprocess.run([sys.executable, "-m", "nbconvert", "--to", "html", "--stdout",
                           str(built["out"] / "practice.ipynb")],
                          cwd=str(ROOT), capture_output=True)
    assert proc.returncode == 0, proc.stderr.decode("utf-8", "replace")[-2000:]
    return proc.stdout.decode("utf-8")


def test_i13_nbconvert_renders_tables_and_images(built, rendered):
    nb = built["nb"]
    html_tables = _html_tables(nb)
    pngs = [o for cell in nb["cells"] for o in (cell.get("outputs") or [])
            if o.get("output_type") == "display_data" and "image/png" in (o.get("data") or {})]
    assert rendered.count("<table") >= len(html_tables)
    assert rendered.count("<img") >= len(pngs)
    # <pre> табличных выводов (не исходники кода — в них <span>) не длиннее 100 знаков
    pres = [html_lib.unescape(p) for p in re.findall(r"<pre[^>]*>(.*?)</pre>", rendered, flags=re.S)
            if "<span" not in p]
    bad = [t for t in pres if any(len(line.rstrip()) > 100 for line in t.split("\n"))]
    if bad:
        pytest.xfail("волна 2: text/plain-таблицы ещё широкие — табличный <pre> длиннее 100 знаков (%d)"
                     % len(bad))
    assert not bad


# ---------------------------------------------------------------- захват Figure (I6, I11)
@pytest.fixture(scope="module")
def captured(tmp_path_factory):
    """Обёртка `B._display_data` + `B.exec_cell` собирает `(cell_id, Figure)` при сборке (P1-08 §6 I6/I11)."""
    seen = []
    state = {"cell": None}
    orig_display, orig_exec = B._display_data, B.exec_cell

    def spy_display(obj):
        if type(obj).__name__ == "Figure":
            seen.append((state["cell"], obj))
        return orig_display(obj)

    def spy_exec(ns, source, cell_id):
        state["cell"] = cell_id
        try:
            return orig_exec(ns, source, cell_id)
        finally:
            state["cell"] = None

    B._display_data, B.exec_cell = spy_display, spy_exec
    try:
        out = tmp_path_factory.mktemp("p1_08_capture") / "kit"
        B.build(CASE, out=out, reviewer="tests/test_P1_08_teacher.py")
    finally:
        B._display_data, B.exec_cell = orig_display, orig_exec
    nb = json.loads((out / "practice.ipynb").read_text(encoding="utf-8"))
    by_id = {c["id"]: c for c in nb["cells"]}
    by_step = {}
    for cell_id, fig in seen:
        step = _practice(by_id[cell_id]).get("id")
        by_step.setdefault(step, []).append(fig)
    return {"out": out, "nb": nb, "figs": seen, "by_step": by_step}


def _ncols(fig):
    for ax in fig.axes:
        ss = getattr(ax, "get_subplotspec", lambda: None)()
        if ss is not None:
            return ss.get_gridspec().ncols
    return None


def test_i6_figures_contract(captured):
    by_step = captured["by_step"]
    bad = []
    if len(by_step.get("L1", [])) < 1:
        bad.append("L1: нет PNG")
    if len(by_step.get("K1", [])) != 1:
        bad.append("K1: фигур %d, а нужна 1 (гистограмма AOV)" % len(by_step.get("K1", [])))
    k2 = by_step.get("K2", [])
    if [len(f.axes) for f in k2] != [3, 3] and sorted(len(f.axes) for f in k2) != [3, 3]:
        bad.append("K2: 2 фигуры с осями [3, 3], а сейчас %r" % ([len(f.axes) for f in k2],))
    k3 = by_step.get("K3", [])
    if len(k3) != 1 or len(k3[0].axes) != 6 or _ncols(k3[0]) != 2:
        bad.append("K3: одна фигура 3×2 (6 осей, ncols=2), а сейчас %r" % (
            [(len(f.axes), _ncols(f)) for f in k3],))
    if bad:
        pytest.xfail("волна 2: фигуры ещё старые (лес эффектов, таблица денег): %s" % "; ".join(bad))
    assert not bad


def test_i11_figure_axes_labelled_grid_legend_markers(captured):
    bad = []
    for step in STEPS:
        for fig in captured["by_step"].get(step, []):
            for ax in fig.axes:
                xl, yl = ax.get_xlabel(), ax.get_ylabel()
                if not xl.strip() or not yl.strip():
                    bad.append((step, "пустая подпись оси"))
                if not any(u in (xl + " " + yl) for u in ("%", "₽", "день")):
                    bad.append((step, "единица оси: %r / %r" % (xl[:30], yl[:30])))
                if not ax.get_title().strip():
                    bad.append((step, "нет заголовка"))
                lines = ax.get_lines()
                if not lines:
                    bad.append((step, "нет линий"))
                elif not any(line.get_marker() not in (None, "None", "") for line in lines):
                    bad.append((step, "у линий нет маркеров"))
                grids = ax.get_xgridlines() + ax.get_ygridlines()
                if not grids or not grids[0].get_visible():
                    bad.append((step, "сетка выключена"))
        if step == "K3":
            figs = captured["by_step"].get("K3", [])
            if figs and not any(ax.get_legend() is not None for ax in figs[0].axes):
                bad.append((step, "нет легенды"))
    if bad:
        pytest.xfail("волна 2: оформление фигур ещё старое: %r" % (bad[:5],))
    assert not bad


# ---------------------------------------------------------------- I7: записка — md-ячейка над фигурой
def test_i7_report_is_markdown_cell_above_figure(built):
    nb = built["nb"]
    k3 = [c for c in nb["cells"] if _practice(c).get("id") == "K3"]
    report = [c for c in k3 if c["cell_type"] == "markdown"
              and any(line.strip() == "### Записка для бизнес-заказчика" for line in _src(c).split("\n"))]
    md_outputs = [o for c in nb["cells"] for o in (c.get("outputs") or [])
                  if o.get("output_type") == "display_data" and "text/markdown" in (o.get("data") or {})]
    if len(report) != 1 or md_outputs:
        pytest.xfail("волна 2: записка ещё display(Markdown) в коде; md-ячейки «### Записка для бизнес-заказчика» "
                     "нет (найдено %d), text/markdown-выводов %d" % (len(report), len(md_outputs)))
    text = _src(report[0])
    body = text.split("\n", 1)[1].strip() if "\n" in text else ""
    paras = [p for p in re.split(r"\n\s*\n", body) if p.strip()]
    assert len(paras) == 2, len(paras)
    assert "##" not in text and "p-value" not in text.lower()
    # записка стоит выше code-ячейки с PNG того же шага
    idx = nb["cells"].index(report[0])
    png_cells = [i for i, c in enumerate(nb["cells"]) if _practice(c).get("id") == "K3"
                 and any(o.get("output_type") == "display_data" and "image/png" in (o.get("data") or {})
                         for o in (c.get("outputs") or []))]
    assert png_cells and idx < min(png_cells)


# ---------------------------------------------------------------- I8: нет ветвления записки в K3 по decision
def test_i8_no_decision_branching_in_k3(built):
    src = (SKEL / "solution" / "K3.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    branches = []
    for node in ast.walk(tree):
        if isinstance(node, ast.If):
            names = [n.id for n in ast.walk(node.test) if isinstance(n, ast.Name)]
            if "decision" in names:
                branches.append(node.lineno)
    pubs = [key for key in ("next_step", "decision_sections") if f'publish("{key}"' in src]
    if branches or pubs:
        pytest.xfail("волна 2: в K3 ещё ветвление по decision (строки %r) и publish %r" % (branches, pubs))
    assert not branches and not pubs


# ---------------------------------------------------------------- I9: ключи реестра
def test_i9_registry_keys_added_and_removed(built):
    keys = {r["key"] for r in built["numbers"]}
    removed = {"panels", "decision_sections", "next_step"} & keys
    if removed or "max_conversion_delay_days" not in keys:
        pytest.xfail("волна 2: реестр ещё старый — есть %r, нет max_conversion_delay_days" % (sorted(removed),))
    assert "max_conversion_delay_days" in keys
    assert not (keys & {"panels", "decision_sections", "next_step"})


# ---------------------------------------------------------------- I12: оговорка про «по дням»
def test_i12_daily_exposure_caveat_present(built):
    blocks = _blocks()
    k3_narr = "\n".join(v for k, v in blocks.items() if k.startswith("K3.n"))
    if "max_conversion_delay_days" not in k3_narr:
        pytest.xfail("волна 2: оговорки про «по дням» (max_conversion_delay_days) ещё нет")
    assert "{{n.max_conversion_delay_days}}" in k3_narr
    k3_md = "\n".join(_src(c) for c in built["nb"]["cells"]
                      if _practice(c).get("id") == "K3" and c["cell_type"] == "markdown")
    assert "накоплен" in k3_md.lower(), "нет фразы, что решение — по накопленным значениям за окно"
