"""Тесты V11 (тестер): траектории SPRT лекции 09 различимы без цвета (specs/V11.md).

BASE = родитель первого коммита «V11:», меняющего 09 (ddae4f6^); REV = последний такой коммит. Ноутбук и
исходники читаются через `git show`, рабочее дерево не трогается.

Фикстура `_run_prefix(rev)`: exec source code-ячеек 09 от первой до ячейки SY-4Cth72bUE включительно в одном
namespace (matplotlib Agg, plt.show -> no-op, IPython-магии `%`/`!` пропускаются построчно). Затем
`fig = plt.gcf()` и `fig.canvas.draw()`.

Слои:
- INV-1 контентный (крит. 1, 3): пути зелёные = сплошные, красные = пунктир, числа путей на панелях равны BASE,
  сумма 40. Детектор: BASE (красные сплошные) краснит проверку.
- INV-2 контентный (крит. 2): одна fig.legend уровня фигуры, своих легенд у осей нет, тексты, стиль маркеров,
  extent внутри fig.bbox и не пересекает tightbbox осей. Детектор: BASE (легенда в осях) краснит проверку.
- INV-3 структурный (крит. 4, Q-INV-D): все ячейки 09, кроме SY-4Cth72bUE, равны BASE; у SY-4Cth72bUE различаются
  только source и outputs; source равен BASE с заменами п. 1–3 спеки (rect bottom из [0.05, 0.15]); outputs —
  ровно один display_data с image/png; round-trip indent 2; коммиты «V11:» в белом списке. Детекторы:
  мутанты в памяти (markdown idx 14 и outputs code-ячейки idx 15) краснят сравнение.
- INV-4 slow (исполняемость): полный прогон 09 (REV) по протоколу в .venv-tests; stream, text/plain, text/html всех
  code-ячеек равны REV; исключение — <Figure size …> и виджеты gen007/gen036 (ровно это множество).
"""
import copy
import difflib
import io
import json
import re
import subprocess
import sys
import tarfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pytest  # noqa: E402
from matplotlib.colors import same_color  # noqa: E402


TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
from exec_helpers import ROOT, execute_notebook  # noqa: E402

# plt.show в ноутбуке — no-op: тесты рисуют в память, окна не нужны.
plt.show = lambda *a, **k: None

DIR = "1. Дизайн и анализ экспериментов/09. Последовательное тестирование"
NB_PATH = f"{DIR}/lecture.ipynb"
SPRT_ID = "SY-4Cth72bUE"
WIDGET_IDS = {"gen007", "gen036"}  # интерактивные ячейки: outputs == [] на BASE и REV (исключение INV-4)
GREEN = "#55A868"
RED = "#C44E52"
LEGEND_TEXTS = ["Закончился отвержением H0", "Закончился принятием H0"]
WHITELIST_RX = [re.compile(re.escape(NB_PATH) + "$"), re.compile(r"^tests/test_V11\.py$"),
                re.compile(r"^tests/README\.md$"), re.compile(r"^specs/V11\.md$"),
                re.compile(r"^reports/.*V11.*$"), re.compile(r"^docs/PROGRESS\.md$"),
                re.compile(r"^IMPROVEMENT-BACKLOG\.md$")]
FIG_RX = re.compile(r"^<Figure size \d+x\d+ with \d+ Axes>$")

# Замены п. 1–3 спеки (source ячейки SY-4Cth72bUE относительно BASE).
PLOT_OLD = ("ax.plot(np.arange(1, stop + 1), path[:stop], color=GREEN if decision else RED, linewidth=0.8, "
            "alpha=0.7)")
PLOT_NEW = ("ax.plot(np.arange(1, stop + 1), path[:stop], color=GREEN if decision else RED, "
            "linestyle='-' if decision else (0, (6, 3)), linewidth=0.8, alpha=0.7)")
LEGEND_OLD = ("axes[1].plot([], [], color=GREEN, label='Закончился отвержением H0')\n"
              "axes[1].plot([], [], color=RED, label='Закончился принятием H0')\n"
              "axes[1].legend(loc='center right')\n")
LEGEND_NEW = ("handles = [Line2D([], [], color=GREEN, linestyle='-', linewidth=1.5, label='Закончился отвержением H0'),\n"
              "           Line2D([], [], color=RED, linestyle=(0, (6, 3)), linewidth=1.5, label='Закончился принятием H0')]\n"
              "fig.legend(handles=handles, loc='lower center', ncol=2, frameon=False)\n")
IMPORT_LINE = "from matplotlib.lines import Line2D\n"
TIGHT_OLD = "plt.tight_layout()"
TIGHT_RX = re.compile(r"plt\.tight_layout\(rect=\(0, ([0-9.]+), 1, 1\)\)")


# ---------------------------------------------------------------- загрузка из git

def _git(*args) -> bytes:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, check=True,
                          stdin=subprocess.DEVNULL).stdout


def _resolve_revs():
    """BASE — родитель первого «V11:», меняющего 09; REV — последний такой коммит (порядок git log)."""
    log = _git("log", "--all", "--format=%H%x00%s", "--", NB_PATH).decode("utf-8").splitlines()
    v11 = [line.split("\x00")[0] for line in log if line.split("\x00")[1].startswith("V11:")]
    assert v11, "нет коммитов «V11:», меняющих 09"
    rev = v11[0]  # git log: новейший первым
    first = v11[-1]
    base = _git("rev-parse", f"{first}^").decode().strip()
    return base, rev


BASE, REV = _resolve_revs()

_RAW = {}


def _raw(rev: str) -> str:
    if rev not in _RAW:
        _RAW[rev] = _git("show", f"{rev}:{NB_PATH}").decode("utf-8")
    return _RAW[rev]


def _nb(rev: str) -> dict:
    return json.loads(_raw(rev))


def _src(cell) -> str:
    return "".join(cell["source"])


def _s(v) -> str:
    return "".join(v) if isinstance(v, list) else (v or "")


def _cid(cell):
    return cell.get("id") or (cell.get("metadata") or {}).get("id")


def _cell(nb, cid):
    return next(c for c in nb["cells"] if _cid(c) == cid)


def _sprt_idx(nb) -> int:
    idx = [i for i, c in enumerate(nb["cells"]) if _cid(c) == SPRT_ID]
    assert len(idx) == 1, f"ячейка {SPRT_ID} не найдена однозначно: {idx}"
    return idx[0]


# ---------------------------------------------------------------- фикстура: исполнение префикса в памяти

def _clean(src: str) -> str:
    """Пропускает IPython-магии построчно (`%…`, `!…`)."""
    return "\n".join(ln for ln in src.splitlines() if not ln.lstrip().startswith(("%", "!")))


_NS = {}


def _run_prefix(rev: str):
    """Исполняет code-ячейки 09 от первой до SPRT_ID включительно; возвращает (namespace, fig)."""
    if rev not in _NS:
        nb = _nb(rev)
        stop = _sprt_idx(nb)
        ns = {"__name__": f"v11_{rev[:7]}"}
        for i, c in enumerate(nb["cells"][: stop + 1]):
            if c["cell_type"] != "code":
                continue
            exec(compile(_clean(_src(c)), f"<{rev[:7]}:{_cid(c)}>", "exec"), ns)
        fig = plt.gcf()
        fig.canvas.draw()
        _NS[rev] = (ns, fig)
    return _NS[rev]


# ---------------------------------------------------------------- проверки (общие для REV и BASE)

def _path_lines(ax):
    """Пути траекторий: Line2D с len(xdata) > 1 и цветом GREEN или RED (axhline-границы чёрные — отсеиваются)."""
    out = []
    for ln in ax.lines:
        if len(ln.get_xdata()) > 1:
            if same_color(ln.get_color(), GREEN):
                out.append(("green", ln))
            elif same_color(ln.get_color(), RED):
                out.append(("red", ln))
    return out


def _style_violations(fig):
    """INV-1: зелёные сплошные, красные пунктирные; по панелям — число путей; сумма 40."""
    out, counts = [], []
    for k, ax in enumerate(fig.axes[:2]):
        paths = _path_lines(ax)
        g = [ln for kind, ln in paths if kind == "green"]
        r = [ln for kind, ln in paths if kind == "red"]
        counts.append((len(g), len(r)))
        if len(g) + len(r) != 40:
            out.append(f"панель {k}: путей {len(g) + len(r)} != 40")
        for ln in g:
            if ln.get_linestyle() != "-":
                out.append(f"панель {k}: зелёный путь со стилем {ln.get_linestyle()!r}")
        for ln in r:
            if ln.get_linestyle() == "-":
                out.append(f"панель {k}: красный путь сплошной (стиль '-')")
    return out, counts


def _legend_violations(fig):
    """INV-2: одна fig.legend, своих легенд у осей нет, тексты, стиль хэндлов, extent внутри фигуры и вне осей."""
    out = []
    fig.canvas.draw()
    if len(fig.legends) != 1:
        out.append(f"fig.legends: {len(fig.legends)} != 1")
    for k, ax in enumerate(fig.axes):
        if ax.get_legend() is not None:
            out.append(f"ось {k}: собственная легенда")
    if len(fig.legends) != 1:
        return out
    leg = fig.legends[0]
    texts = [t.get_text() for t in leg.get_texts()]
    if texts != LEGEND_TEXTS:
        out.append(f"тексты легенды {texts!r}")
    hs = list(leg.legend_handles)
    if len(hs) == 2:
        if not same_color(hs[0].get_color(), GREEN) or hs[0].get_linestyle() != "-":
            out.append(f"хэндл 0: {hs[0].get_color()!r} {hs[0].get_linestyle()!r}")
        if not same_color(hs[1].get_color(), RED) or hs[1].get_linestyle() == "-":
            out.append(f"хэндл 1: {hs[1].get_color()!r} {hs[1].get_linestyle()!r}")
    else:
        out.append(f"хэндлов {len(hs)} != 2")
    r = fig.canvas.get_renderer()
    e = leg.get_window_extent(r)
    fb = fig.bbox
    if not (e.x0 >= fb.x0 and e.x1 <= fb.x1 and e.y0 >= fb.y0 and e.y1 <= fb.y1):
        out.append(f"легенда вне фигуры: {tuple(round(v, 1) for v in e.extents)} не в {tuple(round(v, 1) for v in fb.extents)}")
    for k, ax in enumerate(fig.axes):
        tb = ax.get_tightbbox(r)
        if e.x0 < tb.x1 and tb.x0 < e.x1 and e.y0 < tb.y1 and tb.y0 < e.y1:
            out.append(f"легенда пересекает tightbbox оси {k}")
    return out


def _expected_rev_source(base_src: str, rect_bottom: str) -> str:
    """Эталон source ячейки SY-4Cth72bUE: BASE + замены п. 1–3 спеки."""
    s = base_src
    for old, new in ((PLOT_OLD, PLOT_NEW), (LEGEND_OLD, LEGEND_NEW), (TIGHT_OLD, f"plt.tight_layout(rect=(0, {rect_bottom}, 1, 1))")):
        assert s.count(old) == 1, f"в BASE строка не встречается ровно один раз: {old[:50]!r}"
        s = s.replace(old, new)
    return IMPORT_LINE + s


def _compare_nb(bn, rn):
    """Q-INV-D: список нарушений REV против BASE; пустой список = всё по спеке."""
    out = []
    if {k: v for k, v in bn.items() if k != "cells"} != {k: v for k, v in rn.items() if k != "cells"}:
        out.append("верхний уровень ноутбука (kernelspec, metadata, nbformat) различается")
    if [_cid(c) for c in bn["cells"]] != [_cid(c) for c in rn["cells"]]:
        return out + ["список ячеек различается"]
    sprt = _sprt_idx(bn)
    for i, (bc, rc) in enumerate(zip(bn["cells"], rn["cells"])):
        if i != sprt:
            if bc != rc:
                out.append(f"ячейка {i} {_cid(bc)} отличается от BASE")
            continue
        if bc["cell_type"] != rc["cell_type"]:
            out.append("тип ячейки SPRT отличается")
        if bc.get("metadata") != rc.get("metadata") or bc.get("execution_count") != rc.get("execution_count"):
            out.append("metadata или execution_count SPRT-ячейки отличаются")
        if _src(bc) == _src(rc) and bc.get("outputs") == rc.get("outputs"):
            out.append("SPRT-ячейка не изменена (ожидались source и outputs)")
    return out


def _roundtrip_ok(raw: str) -> bool:
    return json.dumps(json.loads(raw), indent=2, ensure_ascii=False) + "\n" == raw


def _changed_lines(a: str, b: str):
    al, bl = a.split("\n"), b.split("\n")
    changed = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, al, bl, autojunk=False).get_opcodes():
        if op != "equal":
            changed += ["-" + x for x in al[i1:i2]] + ["+" + x for x in bl[j1:j2]]
    return changed


# ---------------------------------------------------------------- INV-1

def test_inv_1_paths_style_rev():
    """INV-1: на REV зелёные пути сплошные, красные пунктирные, по 40 путей на панели."""
    _, fig = _run_prefix(REV)
    v, counts = _style_violations(fig)
    print("INV-1 REV (зелёные, красные) по панелям:", counts)
    assert v == []


def test_inv_1_counts_equal_base():
    """INV-1: число зелёных и красных путей на каждой панели равно BASE."""
    _, fig_r = _run_prefix(REV)
    _, fig_b = _run_prefix(BASE)
    _, cr = _style_violations(fig_r)
    _, cb = _style_violations(fig_b)
    print("INV-1 REV:", cr, "BASE:", cb)
    assert cr == cb
    assert all(g + r == 40 for g, r in cr)


def test_inv_1_detector_base_fails():
    """Детектор INV-1: на BASE красные пути сплошные — проверка стиля падает."""
    _, fig_b = _run_prefix(BASE)
    v, _ = _style_violations(fig_b)
    print("INV-1 детектор BASE:", v[:4], "...всего", len(v))
    assert v, "на BASE проверка стиля не нашла нарушения (детектор слеп)"


# ---------------------------------------------------------------- INV-2

def test_inv_2_single_figure_legend_rev():
    """INV-2: одна fig.legend вне осей, у осей легенд нет, тексты, стиль хэндлов, геометрия."""
    _, fig = _run_prefix(REV)
    v = _legend_violations(fig)
    r = fig.canvas.get_renderer()
    if fig.legends:
        e = fig.legends[0].get_window_extent(r)
        print("INV-2 REV extent легенды:", tuple(round(x, 1) for x in e.extents), "fig.bbox:",
              tuple(round(x, 1) for x in fig.bbox.extents))
    print("INV-2 REV нарушения:", v)
    assert v == []


def test_inv_2_detector_base_fails():
    """Детектор INV-2: на BASE легенда у осей, fig.legends пуст — проверка падает."""
    _, fig_b = _run_prefix(BASE)
    v = _legend_violations(fig_b)
    print("INV-2 детектор BASE:", v)
    assert v, "на BASE проверка легенды не нашла нарушения (детектор слеп)"


# ---------------------------------------------------------------- INV-3

def test_inv_3_only_sprt_cell_changed_rev():
    """INV-3 (Q-INV-D): все ячейки, кроме SPRT, равны BASE; у SPRT меняются только source и outputs."""
    bn, rn = _nb(BASE), _nb(REV)
    v = _compare_nb(bn, rn)
    print("INV-3 нарушения:", v)
    assert v == []


def test_inv_3_source_equals_base_with_replacements():
    """INV-3: source SPRT-ячейки равен BASE с заменами п. 1–3; rect bottom в [0.05, 0.15]."""
    bn, rn = _nb(BASE), _nb(REV)
    i = _sprt_idx(rn)
    rev_src = _src(rn["cells"][i])
    m = TIGHT_RX.findall(rev_src)
    print("INV-3 rect bottom в REV:", m)
    assert len(m) == 1, f"tight_layout(rect=…) встречается {len(m)} раз"
    bottom = m[0]
    assert 0.05 <= float(bottom) <= 0.15, f"нижняя граница rect {bottom} вне [0.05, 0.15]"
    expected = _expected_rev_source(_src(bn["cells"][i]), bottom)
    diff = _changed_lines(expected, rev_src)
    print("INV-3 diff эталон/REV:", diff)
    assert rev_src == expected


def test_inv_3_outputs_single_png():
    """INV-3: outputs SPRT-ячейки — ровно один display_data с image/png."""
    rn = _nb(REV)
    outs = _cell(rn, SPRT_ID)["outputs"]
    kinds = [(o["output_type"], sorted(o.get("data", {}).keys())) for o in outs]
    print("INV-3 outputs:", kinds)
    assert len(outs) == 1
    assert outs[0]["output_type"] == "display_data"
    assert "image/png" in outs[0]["data"]


def test_inv_3_roundtrip_indent2():
    """INV-3: формат round-trip (indent 2) на BASE и REV."""
    for rev in (BASE, REV):
        assert _roundtrip_ok(_raw(rev)), f"round-trip indent 2 не выполнен для {rev[:7]}"


def test_inv_3_detector_mutant_markdown_detected():
    """Детектор INV-3: мутация ячейки idx 14 (markdown, metadata) в памяти — сравнение краснеет."""
    bn, rn = _nb(BASE), copy.deepcopy(_nb(REV))
    rn["cells"][14]["metadata"]["mutant"] = True
    v = _compare_nb(bn, rn)
    print("INV-3 мутант idx 14:", v)
    assert v


def test_inv_3_detector_mutant_outputs_detected():
    """Детектор INV-3: мутация outputs соседней code-ячейки idx 15 (gen015) в памяти — сравнение краснеет."""
    bn, rn = _nb(BASE), copy.deepcopy(_nb(REV))
    assert rn["cells"][15]["cell_type"] == "code"
    o = next(o for o in rn["cells"][15]["outputs"] if "text/plain" in o.get("data", {}))
    o["data"]["text/plain"] = _s(o["data"]["text/plain"]) + "\nмутант"
    v = _compare_nb(bn, rn)
    print("INV-3 мутант outputs idx 15:", v)
    assert v


def test_inv_3_commits_whitelist():
    """INV-3: коммиты «V11:» меняют только файлы из белого списка."""
    log = _git("log", "--all", "--format=%H%x00%s").decode("utf-8").splitlines()
    commits = [line.split("\x00")[0] for line in log if line.split("\x00")[1].startswith("V11:")]
    assert commits, "нет коммитов «V11:»"
    bad = []
    for h in commits:
        files = _git("-c", "core.quotepath=off", "show", "--name-only", "--format=", h).decode("utf-8").splitlines()
        for f in files:
            if not any(rx.match(f) for rx in WHITELIST_RX):
                bad.append((h[:7], f))
    print("коммиты «V11:»:", [h[:7] for h in commits], "вне белого списка:", bad)
    assert bad == []


def test_inv_3_math_rect_note_crossings():
    """Оговорка спеки: число путей без пересечения границы за 4000 наблюдений на каждой панели (запись, не провал)."""
    ns, _ = _run_prefix(REV)
    rng = np.random.default_rng(666)
    counts = []
    for true_p in (ns["P1"], ns["P0"]):
        x = (rng.random((40, 4000)) < true_p).astype(np.int8)
        llr = ns["sprt_paths"](x, ns["P0"], ns["P1"])
        _, _, any_crossed = ns["sprt_decide"](llr, ns["lower"], ns["upper"])
        counts.append(int((~any_crossed).sum()))
    print("оговорка: (~any_crossed).sum() по панелям:", counts)
    assert all(c >= 0 for c in counts)


# ---------------------------------------------------------------- INV-4 (slow)

def _merge_streams(outs):
    res = []
    for o in outs:
        if o.get("output_type") == "stream" and res and res[-1].get("output_type") == "stream" \
                and res[-1].get("name") == o.get("name"):
            res[-1] = {"output_type": "stream", "name": o["name"], "text": _s(res[-1]["text"]) + _s(o["text"])}
        else:
            res.append(o)
    return res


@pytest.mark.slow
def test_inv_4_execution_matches_rev(tmp_path):
    """INV-4: полный прогон 09 (REV) по протоколу V7 (backend None, IPYTHONDIR с алиасом Arial, cell_timeout 900).

    Тексты stream / text/plain / text/html code-ячеек равны REV. Исключения: `<Figure size …>` в D; виджеты
    gen007 и gen036 — ровно это множество ячеек, где REV имеет outputs == [], а прогон даёт widget-вывод.
    Смежные stream-чанки склеиваются (nbclient режет один вывод на части; текст идентичен).
    """
    tree = tmp_path / "tree"
    tree.mkdir()
    archive = _git("archive", REV, "--", DIR)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tf:
        tf.extractall(tree, filter="data")
    cwd = tree / DIR
    ipdir = tmp_path / "ipython"
    (ipdir / "profile_default" / "startup").mkdir(parents=True)
    (ipdir / "profile_default" / "startup" / "00-arial-alias.py").write_text(
        "import dataclasses\n"
        "from matplotlib import font_manager as fm\n"
        "fm.fontManager.ttflist += [dataclasses.replace(e, name=\"Arial\") for e in fm.fontManager.ttflist\n"
        "                           if e.name == \"Liberation Sans\"]   # метрически совместим с Arial\n",
        encoding="utf-8")

    nb = _nb(REV)
    run_nb = json.loads(_raw(REV))
    for c in run_nb["cells"]:  # nbclient читает source строкой; REV-кэш не трогаем
        c["source"] = _src(c)
    executed = execute_notebook(run_nb, cwd=cwd, backend=None, cell_timeout=900, total_timeout=3600,
                                extra_env={"IPYTHONDIR": str(ipdir)})

    tokens = [str(tmp_path), str(tree)]

    def norm(s):
        for t in tokens:
            s = s.replace(t, "<DIR>")
        return s

    def texts(cell, fig_ok):
        res = []
        for o in _merge_streams(cell.get("outputs", [])):
            if o.get("output_type") == "stream":
                res.append(("stream", o.get("name"), norm(_s(o.get("text")))))
            elif o.get("output_type") in ("execute_result", "display_data"):
                for mime in ("text/plain", "text/html"):
                    if mime in o.get("data", {}):
                        t = norm(_s(o["data"][mime]))
                        if fig_ok and FIG_RX.match(t):
                            continue
                        res.append((mime, t))
        return res

    mism, widget_run = [], []
    checked = 0
    for idx, (rc, ec) in enumerate(zip(nb["cells"], executed.cells)):
        if rc["cell_type"] != "code":
            continue
        checked += 1
        cid = _cid(rc)
        if _cid(ec) != cid:
            mism.append(f"{idx}: id {_cid(ec)} != {cid}")
            continue
        if not rc.get("outputs") and ec.get("outputs"):
            widget_run.append(cid)  # REV пуст, прогон дал вывод: должно быть только виджетами
        fig_ok = cid == SPRT_ID or _cell_has_fig(rc)
        a, b = texts(rc, fig_ok), texts(ec, fig_ok)
        if not rc.get("outputs") and cid in WIDGET_IDS:
            continue
        if a != b:
            mism.append(f"{idx} {cid}: REV {a[:2]!r} != прогон {b[:2]!r}")
    print(f"INV-4: code-ячеек {checked}, REV пуст, прогон дал вывод: {sorted(widget_run)}, расхождений {len(mism)}")
    for m in mism:
        print("  ", m)
    assert sorted(widget_run) == sorted(WIDGET_IDS), f"множество виджетов: {sorted(widget_run)}"
    assert mism == []


def _cell_has_fig(cell) -> bool:
    """Ячейка D: в outputs есть image/png (рисунок), значит «<Figure size …>» допустим в text/plain."""
    return any("image/png" in o.get("data", {}) for o in cell.get("outputs", []))
