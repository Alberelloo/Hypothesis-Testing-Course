"""P1-09 (волны 1–2): teacher П1 после третьего фидбека — теория на месте, критерии таблицей,
display-таблицы, связные итоги, без notes, фигуры 2×3 и кумулятивная сетка 3×2, ссылки 6 id.

Сюда же перенесены инварианты P1-08 (бывший tests/test_P1_08_teacher.py): I2 — нет дубля кейса,
I3 — закрытый список стоп-фраз, I4 — критерии таблицей с •, I5 — html+plain таблицы,
I6/I11 — фигуры по контракту и с оформлением, I7/I8 — записка markdown-ячейкой над фигурой и без
ветвления, I9 — ключи реестра, I12 — оговорка про задержку, I13 — nbconvert.

Все xfail волны 1 сняты: тесты идут по существу.
"""
import ast
import base64
import html as html_lib
import json
import re
import struct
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
STEPS = ["L1", "A1", "K1", "K2"]
SUMMARY = "Что нужно было сделать"

FORMULA_BLOCKS = {
    "A1.n1": {"srm-chi2"},
    "A1.n2": {"mde"},
    "A1.n3": {"delta-example"},
    "K1.n1": {"z-share"},
    "K1.n2": {"ni-test", "alt-direction"},
    "K1.n3": {"delta-example"},
}
REF_IDS = {"delta-example", "ni-test", "mde", "srm-chi2", "z-share", "alt-direction"}
NEW_KEYS = ("cum_first_orders_a", "cum_first_orders_b", "cum_registered_a", "cum_registered_b",
            "cum_revenue_a", "cum_revenue_b", "cum_diff_first_orders", "cum_diff_registered",
            "cum_diff_revenue")
NEW_STOP_PHRASES = ("Разбор: где ошибаются", "Типичная ошибка", "Почему привлекательно", "Что было бы",
                    "Инструменты: входы и выходы", "куда смотреть в лекции")

# Закрытый список стоп-фраз (specs/P1-08.md §6 I3 + specs/P1-09.md §6): «Что проверяли» — метка
# фидбека №1; «Машина», «Формат ответа», `check/`, `.py` — сервисный язык рубрик; «пять разделов» —
# старая записка; «лес эффектов», «панел» — убранный лес эффектов; «на светлом фоне», «обеих темах» —
# старые слова о фигурах; «В ноутбуке» — язык рубрик; «Что не нужно», «Средне» — колонки грейдера;
# «display(Markdown» — старая записка; P1-09 §6 — удалённые разборы и справочник T-props.
# P1-10 §6: закрытый список стоп-фраз (заменяет список P1-08/P1-09; «панел» и старые слова о фигурах
# из списка ушли — новая рубрика present.md говорит «панели» и «ось не от нуля»)
STOP_PHRASES = ("P1-0", "P1-05", "P1-09", "I11", "build.py", "tests/", "инвариант", "маркер",
                "tools-doc", "T-code", "K3", "Отчёт для бизнес-заказчика", "Записка для бизнес-заказчика",
                "записке следующего шага", "уходит в записку", "эффект на день словами")


def _src(cell):
    return cell["source"] if isinstance(cell["source"], str) else "".join(cell["source"])


def _practice(cell):
    return (cell.get("metadata") or {}).get("practice") or {}


def _role(cell):
    return _practice(cell).get("role")


def _markdown(nb):
    return "\n".join(_src(c) for c in nb["cells"] if c["cell_type"] == "markdown")


def _blocks():
    doc = json.loads((CASE_DIR / "llm" / "blocks.json").read_text(encoding="utf-8"))
    return doc["blocks"]


def _step_cells(nb, step):
    return [c for c in nb["cells"] if _practice(c).get("id") == step and _role(c) in ("discussion", "solution")]


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("p1_09_teacher") / "kit"
    B.build(CASE, out=out, reviewer="tests/test_P1_09_teacher.py")
    load = lambda name: json.loads((out / name).read_text(encoding="utf-8"))   # noqa: E731
    return {"out": out, "nb": load("practice.ipynb"), "numbers": load("numbers.json"),
            "manifest": load("manifest.json")}


# ---------------------------------------------------------------- I1: теория на месте
def test_i1_theory_on_place(built):
    blocks = _blocks()
    bad = []
    for key, refs in FORMULA_BLOCKS.items():
        text = blocks.get(key, "")
        if "$" not in text:
            bad.append(key + ": нет формулы")
            continue
        got = set(re.findall(r"\{\{ref\.([a-z0-9-]+)\}\}", text))
        if got != refs:
            bad.append("%s: refs %r != %r" % (key, sorted(got), sorted(refs)))
        if text.count("$$") > 2:
            bad.append(key + ": больше одного $$…$$")
    others = [k for k, v in blocks.items() if "$" in str(v) and k not in FORMULA_BLOCKS]
    if others:
        bad.append("$ вне шести формул: %r" % others[:5])
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    ids = [b.get("id") for b in skel.get("block", [])]
    if "M-delta" in ids or (SKEL / "text" / "M-delta.md").exists():
        bad.append("M-delta ещё есть")
    if "T-props" in ids or (SKEL / "text" / "T-props.md").exists():
        bad.append("T-props ещё есть")
    md = _markdown(built["nb"])
    for word in ("Шаг 1", "выведем", "доказательств", "align", "cases"):
        if word in md:
            bad.append("запрещённое слово %r" % word)
    assert not bad, bad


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
    assert not hits, hits


# ---------------------------------------------------------------- I3: нет execute_result
def test_i3_no_execute_result_and_tables_html(built):
    nb = built["nb"]
    results = [o for c in nb["cells"] for o in (c.get("outputs") or [])
               if o.get("output_type") == "execute_result"]
    tables = [o["data"] for c in nb["cells"] for o in (c.get("outputs") or [])
              if o.get("output_type") == "display_data" and "text/html" in (o.get("data") or {})]
    assert not results, "execute_result: %d" % len(results)
    assert len(tables) >= 12, "html-таблиц %d < 12" % len(tables)
    assert not any("text/plain" not in t or "style=" in t["text/html"] for t in tables)


# ---------------------------------------------------------------- I4: итоги — связный текст без жаргона
_FORBIDDEN_WORD = re.compile(r"(?<![A-Za-zА-Яа-яЁё])(?:SD|SE|ITT|SRM|ddof|alpha|df|p_ni)(?![A-Za-zА-Яа-яЁё])")
_IDENT_RX = re.compile(r"[A-Za-zА-Яа-яЁё0-9]+_[A-Za-zА-Яа-яЁё0-9]+")
_NUM_RX = re.compile(r"\d+(?:[.,]\d+)?")


def _sentences(text):
    t = text.replace("п.п.", "пп").replace("т. е.", "то есть")
    return [p for p in re.split(r"(?<=[.!?])\s+", t) if p.strip()]


def _forbidden_tokens(text):
    out = []
    if "`" in text:
        out.append("backtick")
    if "√" in text:
        out.append("√")
    if "$" in text:
        out.append("$")
    out += sorted(set(_FORBIDDEN_WORD.findall(text)))
    if _IDENT_RX.search(text):
        out.append("идентификатор")
    if "наивная SE" in text:
        out.append("наивная SE")
    return out


def test_i4_summaries_plain_language(built):
    nb = built["nb"]
    summaries, reports = [], []
    for c in nb["cells"]:
        if c["cell_type"] != "markdown":
            continue
        head, _, body = _src(c).partition("\n")
        if head.strip() == "### Что получилось":
            summaries.append((c["id"], body.strip()))
        if head.strip() == "### Записка для бизнес-заказчика":
            reports.append((c["id"], body.strip()))
    bad = []
    if len(summaries) != 4:
        bad.append("«Что получилось»: %d" % len(summaries))
    if len(reports) != 0:
        bad.append("записка: %d" % len(reports))
    for cid, body in summaries:
        wc = len(body.split())
        if not 90 <= wc <= 140:
            bad.append("%s: слов %d" % (cid, wc))
        sents = _sentences(body)
        if not 4 <= len(sents) <= 7:
            bad.append("%s: предложений %d" % (cid, len(sents)))
        for sent in sents:
            if len(sent.split()) > 30:
                bad.append("%s: предложение > 30 слов" % cid)
            if len(_NUM_RX.findall(sent)) > 4:
                bad.append("%s: чисел в предложении > 4" % cid)
        bad += ["%s: %s" % (cid, tok) for tok in _forbidden_tokens(body)]
    for cid, body in reports:
        paras = [p for p in re.split(r"\n\s*\n", body) if p.strip()]
        if len(paras) != 2:
            bad.append("%s: абзацев %d" % (cid, len(paras)))
        for para in paras:
            wc = len(para.split())
            if not 60 <= wc <= 110:
                bad.append("%s: слов в абзаце %d" % (cid, wc))
            if not 4 <= len(_sentences(para)) <= 7:
                bad.append("%s: предложений в абзаце %d" % (cid, len(_sentences(para))))
            for sent in _sentences(para):
                if len(sent.split()) > 30 or len(_NUM_RX.findall(sent)) > 4:
                    bad.append("%s: длинное предложение или > 4 чисел" % cid)
            bad += ["%s: %s" % (cid, tok) for tok in _forbidden_tokens(para)]
    assert not bad, bad


# ---------------------------------------------------------------- I5: notes нет
def test_i5_no_notes(built):
    nb = built["nb"]
    cells = [c for c in nb["cells"] if "Разбор: где ошибаются" in _src(c)]
    files = sorted(p.name for p in (SKEL / "text").glob("*-notes.md"))
    build_src = (KIT / "kit" / "build.py").read_text(encoding="utf-8")
    bad = []
    if cells:
        bad.append("ячеек «Разбор»: %d" % len(cells))
    if files:
        bad.append("файлов *-notes.md: %r" % files)
    if "-notes" in build_src:
        bad.append("ветка notes ещё в build.py")
    assert not bad, bad
    # последняя ячейка шага — «Что получилось», без <details>
    for step in STEPS:
        step_cells = [c for c in nb["cells"] if _practice(c).get("id") == step]
        last = step_cells[-1]
        assert _practice(last).get("role") == "discussion"
        assert _src(last).startswith("### Что получилось") and "<details" not in _src(last), step


# ---------------------------------------------------------------- захват фигур (I6, I7)
@pytest.fixture(scope="module")
def captured(tmp_path_factory):
    seen = []
    state = {"cell": None}
    orig_display, orig_exec = B._display_data, B.exec_cell

    def spy_display(obj):
        if type(obj).__name__ == "Figure":
            seen.append((state["cell"], obj))
        return orig_display(obj)

    def spy_exec(ns, source, cell_id, *args, **kwargs):
        state["cell"] = cell_id
        try:
            return orig_exec(ns, source, cell_id, *args, **kwargs)
        finally:
            state["cell"] = None

    B._display_data, B.exec_cell = spy_display, spy_exec
    try:
        out = tmp_path_factory.mktemp("p1_09_capture") / "kit"
        B.build(CASE, out=out, reviewer="tests/test_P1_09_teacher.py")
    finally:
        B._display_data, B.exec_cell = orig_display, orig_exec
    nb = json.loads((out / "practice.ipynb").read_text(encoding="utf-8"))
    by_id = {c["id"]: c for c in nb["cells"]}
    by_step = {}
    for cell_id, fig in seen:
        step = _practice(by_id[cell_id]).get("id")
        by_step.setdefault(step, []).append(fig)
    return {"out": out, "nb": nb, "figs": seen, "by_step": by_step}


def _grid(fig):
    for ax in fig.axes:
        ss = getattr(ax, "get_subplotspec", lambda: None)()
        if ss is not None:
            gs = ss.get_gridspec()
            return gs.nrows, gs.ncols
    return None, None


def _png_count(nb, step):
    return sum(1 for c in nb["cells"] if _practice(c).get("id") == step
               for o in (c.get("outputs") or [])
               if o.get("output_type") == "display_data" and "image/png" in (o.get("data") or {}))


def test_i6_k2_grid_2x3(captured):
    figs = captured["by_step"].get("K2", [])
    k2_src = (SKEL / "solution" / "K2.py").read_text(encoding="utf-8")
    bad = []
    if len(figs) != 1:
        bad.append("фигур K2: %d (нужна одна 2×3)" % len(figs))
    else:
        fig = figs[0]
        if len(fig.axes) != 6:
            bad.append("осей K2: %d" % len(fig.axes))
        if _grid(fig) != (2, 3):
            bad.append("сетка K2: %r" % (_grid(fig),))
    if _png_count(captured["nb"], "K2") != 1:
        bad.append("PNG K2: %d" % _png_count(captured["nb"], "K2"))
    if '"levels"' not in k2_src or '"effect"' not in k2_src:
        bad.append("в K2.py нет rows levels/effect")
    assert not bad, bad


def test_i6_figures_contract(captured):
    by_step = captured["by_step"]
    bad = []
    if len(by_step.get("L1", [])) < 1:
        bad.append("L1: нет PNG")
    if len(by_step.get("K1", [])) != 1:
        bad.append("K1: фигур %d, а нужна 1 (гистограмма AOV)" % len(by_step.get("K1", [])))
    k2 = by_step.get("K2", [])
    if len(k2) != 1 or len(k2[0].axes) != 6 or _grid(k2[0]) != (2, 3):
        bad.append("K2: одна фигура 2×3 (6 осей), а сейчас %r" % (
            [(len(f.axes), _grid(f)) for f in k2],))
    assert not bad, bad
    src = "\n".join(p.read_text(encoding="utf-8") for p in sorted((SKEL / "solution").glob("*.py")))
    assert "forest" not in src, "в solution остался forest"
    assert "panels" not in src, "в solution остался panels"
    assert "ECDF" not in src and "ecdf" not in src, "в K2 остался ECDF"


# ---------------------------------------------------------------- I9: 88 прежних ключей не изменились
def test_i9_old_keys_unchanged(built):
    snap_path = ROOT / "tests" / "p1_09_baseline_numbers.json"
    assert snap_path.is_file()
    doc = json.loads(snap_path.read_text(encoding="utf-8"))
    if isinstance(doc, dict):
        doc = doc.get("numbers", doc)
    if isinstance(doc, dict):
        base = {k: (v["value"] if isinstance(v, dict) and "value" in v else v) for k, v in doc.items()}
    else:
        base = {r["key"]: r["value"] for r in doc}
    assert len(base) == 88
    cur = {r["key"]: r["value"] for r in built["numbers"]}
    assert len(cur) == 79, len(cur)
    changed = [k for k, v in base.items() if k in cur and cur[k] != v]
    assert not changed, changed[:10]
    # P1-10: 18 K3-ключей ушли; из снимка 88 (до 9 новых cum_*) отсутствуют 9 старых K3-ключей
    missing = set(base) - set(cur)
    assert missing == {"horizon_days", "rev_per_visitor_a", "rev_per_visitor_b", "delta_rev_per_visitor",
                       "delta_first_orders_per_day", "delta_rev_per_day_full", "forecast_delta_30d",
                       "forecast_first_orders_30d", "max_conversion_delay_days"}, sorted(missing)


# ---------------------------------------------------------------- I10: ссылки
def test_i10_refs(built):
    refs = tomllib.loads((KIT / "kit" / "refs.toml").read_text(encoding="utf-8"))["refs"]
    blocks = _blocks()
    all_blocks = "\n".join(str(v) for v in blocks.values())
    assert set(refs) == REF_IDS, sorted(set(refs) ^ REF_IDS)
    for rid in sorted(REF_IDS):
        assert f"{{{{ref.{rid}}}}}" in all_blocks, "ref.%s не используется" % rid
    md = _markdown(built["nb"])
    links = re.findall(r"\[([^\]]+)\]\(([^)]*lectures/[^)]*)\)", md)
    assert links, "нет относительных ссылок на лекцию"
    for text, href in links:
        assert not href.startswith("http"), href
        assert "lectures/" in href


# ---------------------------------------------------------------- I12: 79 ключей
def test_i12_numbers_count(built):
    assert len(built["numbers"]) == 79


# ---------------------------------------------------------------- I13: nbconvert
def test_i13_nbconvert(built, rendered):
    html = rendered
    bad = []
    n_img = html.count("<img")
    if n_img != 3:
        bad.append("<img: %d" % n_img)
    if html.count("<details") != 4:
        bad.append("<details: %d" % html.count("<details"))
    details = re.findall(r"<details[^>]*>.*?</details>", html, flags=re.S)
    crit = [d for d in details if "Что нужно было сделать" in d]
    if len(crit) != 4 or any("<table" not in d for d in crit):
        bad.append("критериальные <details> без <table>")
    # P1-10: tools-doc (T-code) удалён — <pre> выходов не должно быть
    pres = re.findall(r"<pre[^>]*>.*?</pre>", html, flags=re.S)
    out_pre = [p for p in pres if "<span" not in p]
    if out_pre:
        bad.append("выходных <pre>: %d" % len(out_pre))
    if "$" not in html and "\\(" not in html:
        bad.append("в HTML нет формул")
    if html.count("<table") < 14:
        bad.append("<table: %d < 14" % html.count("<table"))
    assert not bad, bad


# ---------------------------------------------------------------- I14: стоп-фразы §6
def test_i14_stop_phrases(built):
    md = _markdown(built["nb"])
    hits = [p for p in NEW_STOP_PHRASES if p in md]
    assert not hits, hits


# ---------------------------------------------------------------- общий рендер nbconvert (I13 P1-08)
@pytest.fixture(scope="module")
def rendered(built):
    proc = subprocess.run([sys.executable, "-m", "nbconvert", "--to", "html", "--stdout",
                           str(built["out"] / "practice.ipynb")],
                          cwd=str(ROOT), capture_output=True)
    assert proc.returncode == 0, proc.stderr.decode("utf-8", "replace")[-2000:]
    return proc.stdout.decode("utf-8")


# ---------------------------------------------------------------- I4: критерии — таблица с • пунктами
_TABLE_ROW_RX = re.compile(r"^\|\s*\*\*(.+?)\*\*\s*\|\s*(.*?)\s*\|\s*$")


def _criteria_table(text):
    """Разобрать ячейку критериев P1-09 §4.2: `[(критерий, '• …<br>• …'), …]`."""
    rows = []
    for line in text.split("\n"):
        m = _TABLE_ROW_RX.match(line.strip())
        if m:
            rows.append((m.group(1), m.group(2)))
    return rows


def test_i4_criteria_tables_with_bullets(built):
    nb = built["nb"]
    for step in STEPS:
        cells = [c for c in _step_cells(nb, step)
                 if f"<summary>{SUMMARY}</summary>" in _src(c)]
        assert len(cells) == 1, (step, "ровно одна discussion-ячейка критериев")
        cell = cells[0]
        assert cell["cell_type"] == "markdown" and _role(cell) == "discussion"
        text = _src(cell)
        assert "<details>" in text and "<summary>" + SUMMARY + "</summary>" in text
        assert "| Критерий | Что нужно было сделать |" in text and "|---|---|" in text
        rows = _criteria_table(text)
        assert len(rows) == 4, (step, [h for h, _ in rows])
        for (head, body), (needle, _label) in zip(rows, S.RUBRIC_ASPECTS):
            assert needle in head.lower(), (step, head, needle)
            parts = body.split("<br>")
            assert 2 <= len(parts) <= 4, (step, head, "пунктов: %d" % len(parts))
            for part in parts:
                assert part.startswith("• "), (step, head, part[:40])
                rest = part[2:].strip()
                assert rest and rest[0].islower(), (step, head, "не со строчной: " + rest[:40])
        assert "Что не нужно" not in text and "Средне" not in text, step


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
    assert not bad, bad


def test_i13_nbconvert_renders_tables_and_images(built, rendered):
    nb = built["nb"]
    html_tables = _html_tables(nb)
    pngs = [o for cell in nb["cells"] for o in (cell.get("outputs") or [])
            if o.get("output_type") == "display_data" and "image/png" in (o.get("data") or {})]
    assert rendered.count("<table") >= len(html_tables)
    assert rendered.count("<img") >= len(pngs) and rendered.count("<img") >= 3
    details = re.findall(r"<details[^>]*>.*?</details>", rendered, flags=re.S)
    criteria_details = [d for d in details if SUMMARY in d]
    assert len(criteria_details) == 4, len(criteria_details)
    for block in criteria_details:
        assert "<table" in block
        body_rows = re.findall(r"<tr[^>]*>", block.split("<tbody")[-1]) if "<tbody" in block else []
        assert len(body_rows) == 4, len(body_rows)
    assert rendered.count("<details") == 4, rendered.count("<details")
    # <pre> табличных выводов (не исходники кода — в них <span>) не длиннее 100 знаков
    pres = [html_lib.unescape(p) for p in re.findall(r"<pre[^>]*>(.*?)</pre>", rendered, flags=re.S)
            if "<span" not in p]
    bad = [t for t in pres if any(len(line.rstrip()) > 100 for line in t.split("\n"))]
    assert not bad


def test_i11_figure_axes_labelled_grid_legend_markers(captured):
    bad = []
    for step in STEPS:
        for fig in captured["by_step"].get(step, []):
            has_legend = bool(fig.legends) or any(ax.get_legend() is not None for ax in fig.axes)
            if not has_legend:
                bad.append((step, "нет легенды"))
            for ax in fig.axes:
                xl, yl = ax.get_xlabel(), ax.get_ylabel()
                if not xl.strip() or not yl.strip():
                    bad.append((step, "пустая подпись оси"))
                if not any(u in (xl + " " + yl).lower() for u in ("%", "₽", "п.п.", "день", "шт.")):
                    bad.append((step, "единица оси: %r / %r" % (xl[:30], yl[:30])))
                if not ax.get_title().strip():
                    bad.append((step, "нет заголовка"))
                lines = ax.get_lines()
                # у линии-графика маркер обязателен; гистограмма и столбцы — не линии (столбцы/патчи)
                if lines and not any(line.get_marker() not in (None, "None", "") for line in lines):
                    bad.append((step, "у линий нет маркеров"))
                if not lines and not ax.patches:
                    bad.append((step, "нет ни линий, ни столбцов"))
                grids = ax.get_xgridlines() + ax.get_ygridlines()
                if not grids or not grids[0].get_visible():
                    bad.append((step, "сетка выключена"))
    assert not bad, bad


# ---------------------------------------------------------------- I7: записка — md-ячейка над фигурой
# ---------------------------------------------------------------- I8: нет ветвления записки в K3 по decision
# ---------------------------------------------------------------- I9: ключи реестра
# ---------------------------------------------------------------- I12: оговорка про «по дням»
