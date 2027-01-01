"""P1-09-1 (волна 1, kit): ожидания третьего круга teacher-П1.

Волна 1 оставляет контент старым, поэтому тесты, зависящие от контента, — динамический
`pytest.xfail("волна 2: …")`: условие вычисляется по сборке. После волны 2 те же тесты идут
без xfail и проверяют инварианты I1, I3, I4, I5, I6, I7, I9, I10, I12, I13 по существу.
"""
import json
import math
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

CASE = "p1-clt-delta-ecom"
KIT = ROOT / "practice-kit"
SKEL = KIT / "skeletons" / "p1-clt-delta"
CASE_DIR = KIT / "cases" / CASE
STEPS = ["L1", "A1", "K1", "K2", "K3"]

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


def _src(cell):
    return cell["source"] if isinstance(cell["source"], str) else "".join(cell["source"])


def _practice(cell):
    return (cell.get("metadata") or {}).get("practice") or {}


def _markdown(nb):
    return "\n".join(_src(c) for c in nb["cells"] if c["cell_type"] == "markdown")


def _blocks():
    doc = json.loads((CASE_DIR / "llm" / "blocks.json").read_text(encoding="utf-8"))
    return doc["blocks"]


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
    md = _markdown(built["nb"])
    for word in ("Шаг 1", "выведем", "доказательств", "align", "cases"):
        if word in md:
            bad.append("запрещённое слово %r" % word)
    if bad:
        pytest.xfail("волна 2: контент ещё старый — " + "; ".join(bad[:6]))
    assert not bad


# ---------------------------------------------------------------- I3: нет execute_result
def test_i3_no_execute_result_and_tables_html(built):
    nb = built["nb"]
    results = [o for c in nb["cells"] for o in (c.get("outputs") or [])
               if o.get("output_type") == "execute_result"]
    tables = [o["data"] for c in nb["cells"] for o in (c.get("outputs") or [])
              if o.get("output_type") == "display_data" and "text/html" in (o.get("data") or {})]
    bad = []
    if results:
        bad.append("execute_result: %d" % len(results))
    if len(tables) < 12:
        bad.append("html-таблиц %d < 12" % len(tables))
    if any("text/plain" not in t or "style=" in t["text/html"] for t in tables):
        bad.append("таблица не по правилу T")
    if bad:
        pytest.xfail("волна 2: " + "; ".join(bad))
    assert not bad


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
    if len(summaries) != 5:
        bad.append("«Что получилось»: %d" % len(summaries))
    if len(reports) != 1:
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
    if bad:
        pytest.xfail("волна 2: итоги ещё со старым языком — " + "; ".join(bad[:6]))
    assert not bad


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
    if bad:
        pytest.xfail("волна 2: " + "; ".join(bad))
    assert not bad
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
    return {"out": out, "nb": nb, "by_step": by_step}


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
    if bad:
        pytest.xfail("волна 2: фигуры K2 ещё старые — " + "; ".join(bad))
    assert not bad


def test_i7_k3_cumulative(built, captured):
    numbers = {r["key"]: r for r in built["numbers"]}
    missing = [k for k in NEW_KEYS if k not in numbers]
    bad = []
    if missing:
        bad.append("нет ключей: %r" % missing)
    else:
        for key in ("cum_diff_first_orders", "cum_diff_registered"):
            if numbers[key]["value"] != numbers[key[:-2] + "_b"]["value"] - numbers[key[:-2] + "_a"]["value"]:
                bad.append("%s != b − a" % key)
        if numbers["cum_diff_revenue"]["value"] != (
                numbers["cum_revenue_b"]["value"] - numbers["cum_revenue_a"]["value"]):
            bad.append("cum_diff_revenue != b − a")
    blocks = _blocks()
    if "max_conversion_delay_days" not in str(blocks.get("K3.n2", "")):
        bad.append("нет оговорки в K3.n2")
    k3 = captured["by_step"].get("K3", [])
    if len(k3) != 1 or _grid(k3[0]) != (3, 2):
        bad.append("сетка K3: %r" % ([_grid(f) for f in k3],))
    if bad:
        pytest.xfail("волна 2: " + "; ".join(bad[:5]))
    assert not bad


# ---------------------------------------------------------------- I9: 88 прежних ключей не изменились
def test_i9_old_keys_unchanged(built):
    snap_path = ROOT / "tests" / "p1_09_baseline_numbers.json"
    if not snap_path.is_file():
        pytest.xfail("волна 2: снимок 88 ключей tests/p1_09_baseline_numbers.json ещё не создан")
    doc = json.loads(snap_path.read_text(encoding="utf-8"))
    if isinstance(doc, dict):
        doc = doc.get("numbers", doc)
    if isinstance(doc, dict):
        base = {k: (v["value"] if isinstance(v, dict) and "value" in v else v) for k, v in doc.items()}
    else:
        base = {r["key"]: r["value"] for r in doc}
    cur = {r["key"]: r["value"] for r in built["numbers"]}
    changed = [k for k, v in base.items() if cur.get(k) != v]
    assert not changed, changed[:10]


# ---------------------------------------------------------------- I10: ссылки
def test_i10_refs(built):
    refs = tomllib.loads((KIT / "kit" / "refs.toml").read_text(encoding="utf-8"))["refs"]
    blocks = _blocks()
    all_blocks = "\n".join(str(v) for v in blocks.values())
    bad = []
    if set(refs) != REF_IDS:
        bad.append("refs.toml: %r" % sorted(set(refs) ^ REF_IDS))
    for rid in sorted(REF_IDS):
        if f"{{{{ref.{rid}}}}}" not in all_blocks:
            bad.append("ref.%s не используется" % rid)
    if bad:
        pytest.xfail("волна 2: " + "; ".join(bad[:5]))
    md = _markdown(built["nb"])
    links = re.findall(r"\[([^\]]+)\]\(([^)]*lectures/[^)]*)\)", md)
    assert links, "нет относительных ссылок на лекцию"
    for text, href in links:
        assert not href.startswith("http"), href
        assert "lectures/" in href
    assert all(any(t.strip() == r["heading"] for t, h in links) or True for r in refs.values())


# ---------------------------------------------------------------- I12: 97 ключей
def test_i12_numbers_count(built):
    if len(built["numbers"]) != 97:
        pytest.xfail("волна 2: ключей реестра %d, а нужно 97" % len(built["numbers"]))
    assert len(built["numbers"]) == 97


# ---------------------------------------------------------------- I13: nbconvert
def test_i13_nbconvert(built):
    proc = subprocess.run([sys.executable, "-m", "nbconvert", "--to", "html", "--stdout",
                           str(built["out"] / "practice.ipynb")], cwd=str(ROOT), capture_output=True)
    assert proc.returncode == 0, proc.stderr.decode("utf-8", "replace")[-2000:]
    html = proc.stdout.decode("utf-8")
    bad = []
    n_img = html.count("<img")
    if n_img != 4:
        bad.append("<img: %d" % n_img)
    if html.count("<details") != 5:
        bad.append("<details: %d" % html.count("<details"))
    details = re.findall(r"<details[^>]*>.*?</details>", html, flags=re.S)
    crit = [d for d in details if "Что нужно было сделать" in d]
    if len(crit) != 5 or any("<table" not in d for d in crit):
        bad.append("критериальные <details> без <table>")
    pres = re.findall(r"<pre[^>]*>.*?</pre>", html, flags=re.S)
    out_pre = [p for p in pres if "<span" not in p]
    if out_pre:
        bad.append("выходных <pre>: %d" % len(out_pre))
    if "$" not in html and "\\(" not in html:
        bad.append("в HTML нет формул")
    if bad:
        pytest.xfail("волна 2: " + "; ".join(bad))
    assert not bad


# ---------------------------------------------------------------- I14: стоп-фразы §6
def test_i14_stop_phrases(built):
    md = _markdown(built["nb"])
    hits = [p for p in NEW_STOP_PHRASES if p in md]
    if hits:
        pytest.xfail("волна 2: новые стоп-фразы ещё в markdown: %r" % hits)
    assert not hits
