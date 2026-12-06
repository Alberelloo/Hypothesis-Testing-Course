"""Тесты V7 (тестер): графы лекции 08 читаются (specs/V7.md).

REV = baa2a7a (последний коммит «V7:», меняющий 08), BASE = 8450a27 (родитель). Ноутбуки и исходники читаются
через `git show`, рабочее дерево не трогается. draw_graph / show_procedure исполняются в памяти (Agg, plt.show -> no-op).
Все геометрические проверки идут после fig.canvas.draw(), координаты — в пикселях (window extent).

Слои:
- INV-1 контентный: подписи рёбер внутри панели и ближе к своему ребру; случаи (a), (b), (c = gen115).
  Детектор: на BASE случай (a) краснеет.
- INV-2 структурный: show_procedure для m = 1…5: осей = панелей, ≤ 2 рядов, ≤ 3 колонок; m = 6 -> ValueError.
  Детектор: на BASE m = 5 даёт 5 колонок.
- INV-3 контентный: gen115 без пересечений рёбер, рёбра не задевают чужие вершины, подписи не налезают.
  Детектор: на BASE краснеет.
- INV-4 структурный: ширина/высота PNG (IHDR) ячеек show_procedure. Детектор: на BASE gen042 шире.
- INV-5 структурный (Q-INV-D): вне 1SJ03 ∪ D ячейки равны BASE; в 1SJ03 меняется только тело draw_graph /
  show_procedure; в D меняются только outputs (у gen115 ещё source в разрешённых строках); round-trip indent 2;
  коммиты «V7:» в белом списке. Детектор: мутант outputs вне D краснит сравнение.
- INV-6 исполняемость, slow: прогон 08 (REV) по протоколу в .venv-tests; тексты выводов code-ячеек равны REV.
"""
import base64
import difflib
import io
import json
import math
import os
import re
import struct
import subprocess
import sys
import tarfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pytest  # noqa: E402

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
from exec_helpers import ROOT, execute_notebook  # noqa: E402

# plt.show в ноутбуке — no-op: тесты рисуют в память, окна не нужны.
plt.show = lambda *a, **k: None

DIR = "1. Дизайн и анализ экспериментов/08. Графическое Тестирование"
NB_PATH = f"{DIR}/lecture.ipynb"
REV = "baa2a7a875f432b49deda31558d47636aae3f58d"
BASE = "8450a27e1c10e1b950d4418333ccec541a955f53"
DEF_ID = "1SJ03tGlgZvo"
GEN115_ID = "gen115"
SPEC_PNG_IDS = ("Y1zw5LXDk46D", "gen042", "f3H3PL65mlmG", "IVjyDivJnJeg", "XUiwjxHrsb2c")
# D, зафиксированное по правилу спеки («в source есть draw_graph( или show_procedure(», кроме 1SJ03tGlgZvo).
EXPECTED_D = {
    "gen017", "Y1zw5LXDk46D", "gen035", "gen042", "gen049", "1LG56Kw_mIZq", "gen054", "f3H3PL65mlmG",
    "gen058", "gen062", "IVjyDivJnJeg", "XUiwjxHrsb2c", "gen069", "gen119", "gen100", "gen115",
}
LITERAL_PNG_BOUND = 3 * 4.6 / 3.9 * 1.15  # INV-4 из спеки: ширина/высота ≤ 3·4.6/3.9·1.15 ≈ 4.07
FIG_RX = re.compile(r"^<Figure size \d+x\d+ with \d+ Axes>$")
DEF_RX = re.compile(r"def (draw_graph|show_procedure)\(")
GEN115_ALLOWED_RX = re.compile(r"^(atm_pos = |fig, ax = plt\.subplots\(figsize=|draw_graph\(ax, atm_weights)")
WHITELIST_RX = [re.compile(re.escape(NB_PATH) + "$"), re.compile(r"^tests/test_V7\.py$"),
                re.compile(r"^tests/README\.md$"), re.compile(r"^specs/V7\.md$"),
                re.compile(r"^reports/.*V7.*$"), re.compile(r"^docs/PROGRESS\.md$"),
                re.compile(r"^IMPROVEMENT-BACKLOG\.md$")]
FONT_ALIAS = (
    "import dataclasses\n"
    "from matplotlib import font_manager as fm\n"
    "fm.fontManager.ttflist += [dataclasses.replace(e, name=\"Arial\") for e in fm.fontManager.ttflist\n"
    "                           if e.name == \"Liberation Sans\"]   # метрически совместим с Arial\n"
)


# ---------------------------------------------------------------- загрузка из git и ноутбука

def _git(*args) -> bytes:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, check=True,
                          stdin=subprocess.DEVNULL).stdout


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


def _cell(nb, cid):
    return next(c for c in nb["cells"] if c.get("id") == cid)


def _d_ids(nb) -> set:
    return {c["id"] for c in nb["cells"] if c["cell_type"] == "code" and c.get("id") != DEF_ID
            and ("draw_graph(" in _src(c) or "show_procedure(" in _src(c))}


_NS = {}


def _ns(rev: str) -> dict:
    """Namespace с исполненной ячейкой 1SJ03tGlgZvo (определения draw_graph, show_procedure, run_steps, …)."""
    if rev not in _NS:
        ns = {"__name__": f"v7_{rev[:7]}"}
        exec(compile(_src(_cell(_nb(rev), DEF_ID)), f"<{rev[:7]}:{DEF_ID}>", "exec"), ns)
        _NS[rev] = ns
    return _NS[rev]


# ---------------------------------------------------------------- геометрия (пиксели)

def _edge_list(G, removed=()):
    """Рёбра в порядке zip(*np.nonzero(G)) без удалённых вершин — как в draw_graph."""
    return [(int(i), int(j)) for i, j in zip(*np.nonzero(G)) if i not in removed and j not in removed]


def _rad(G, i, j) -> float:
    return 0.18 if G[j, i] > 0 else 0.0


def _poly(Pi, Pj, rad, n=50):
    """Ломаная ребра: прямая (rad = 0) или квадратичная Безье arc3, контрольная точка M + rad·(Δy, −Δx)."""
    t = np.linspace(0.0, 1.0, n)[:, None]
    if rad == 0:
        return Pi + t * (Pj - Pi)
    d = Pj - Pi
    C = (Pi + Pj) / 2 + rad * np.array([d[1], -d[0]])
    return (1 - t) ** 2 * Pi + 2 * (1 - t) * t * C + t ** 2 * Pj


def _orient(a, b, c):
    return (b[..., 0] - a[..., 0]) * (c[..., 1] - a[..., 1]) - (b[..., 1] - a[..., 1]) * (c[..., 0] - a[..., 0])


def _seg_cross(P1, P2, Q1, Q2):
    """Матрица (k, l): пересекаются ли отрезки P1[a]–P2[a] и Q1[b]–Q2[b] (касание считается)."""
    p1, p2 = P1[:, None, :], P2[:, None, :]
    q1, q2 = Q1[None, :, :], Q2[None, :, :]
    d1, d2 = _orient(q1, q2, p1), _orient(q1, q2, p2)
    d3, d4 = _orient(p1, p2, q1), _orient(p1, p2, q2)
    return (d1 * d2 <= 0) & (d3 * d4 <= 0)


def _polys_cross(A, B) -> bool:
    return bool(_seg_cross(A[:-1], A[1:], B[:-1], B[1:]).any())


def _pt_poly_dist(pt, A) -> float:
    ab = A[1:] - A[:-1]
    ap = pt[None, :] - A[:-1]
    t = np.clip((ap * ab).sum(1) / np.maximum((ab * ab).sum(1), 1e-12), 0.0, 1.0)
    return float(np.hypot(*(pt[None, :] - (A[:-1] + t[:, None] * ab)).T).min())


def _poly_hits_rect(A, rect) -> bool:
    x0, y0, x1, y1 = rect
    if ((A[:, 0] >= x0) & (A[:, 0] <= x1) & (A[:, 1] >= y0) & (A[:, 1] <= y1)).any():
        return True
    corners = np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], dtype=float)
    return bool(_seg_cross(A[:-1], A[1:], corners, np.roll(corners, -1, axis=0)).any())


def _rect_overlap(a, b) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _label_violations(ax, G, pos, removed=()):
    """INV-1: подписи рёбер (первые ax.texts в порядке рёбер) внутри ax.bbox и ближе 0.08·диагонали к своему ребру."""
    fig = ax.figure
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    P = ax.transData.transform(np.asarray(pos, dtype=float))
    bb = ax.bbox
    diag = math.hypot(bb.width, bb.height)
    edges, texts = _edge_list(G, removed), list(ax.texts)
    if len(texts) < len(edges):
        return [f"подписей {len(texts)} < рёбер {len(edges)}"]
    out = []
    for (i, j), t in zip(edges, texts):
        e = t.get_window_extent(renderer=r)
        if not (e.x0 >= bb.x0 and e.x1 <= bb.x1 and e.y0 >= bb.y0 and e.y1 <= bb.y1):
            out.append(f"ребро {i}->{j}, подпись '{t.get_text()}' вне панели: extent={tuple(round(v, 1) for v in e.extents)}"
                       f", bbox={tuple(round(v, 1) for v in bb.extents)}")
        d = P[j] - P[i]
        target = (P[i] + P[j]) / 2 + _rad(G, i, j) / 2 * np.array([d[1], -d[0]])
        c = np.array([(e.x0 + e.x1) / 2, (e.y0 + e.y1) / 2])
        dist = float(np.hypot(*(c - target)))
        if dist > 0.08 * diag:
            out.append(f"ребро {i}->{j}, подпись '{t.get_text()}': расстояние {dist:.1f} px > 0.08·диагонали "
                       f"({0.08 * diag:.1f} px)")
    return out


def _gen115_code(rev: str) -> str:
    lines = _src(_cell(_nb(rev), GEN115_ID)).splitlines(keepends=True)
    idx = next(i for i, line in enumerate(lines) if line.strip() == "plt.show()")
    return "".join(lines[:idx + 1])


def _run_gen115(rev: str):
    ns = dict(_ns(rev))  # поверхностная копия: функции видят глобалы 1SJ03, cell пишет свои переменные
    exec(compile(_gen115_code(rev), f"<{rev[:7]}:gen115>", "exec"), ns)
    return ns["fig"], ns["ax"], ns


# ---------------------------------------------------------------- INV-1

def _check_case_a(rev: str):
    ns = _ns(rev)
    fig, ax = plt.subplots(figsize=(4.6, 3.9))
    try:
        G = np.array([[0, 1], [1, 0]])
        ns["draw_graph"](ax, np.array([0.5, 0.5]), G, ["H1", "H2"])
        return _label_violations(ax, G, ns["circle_layout"](2))
    finally:
        plt.close(fig)


def _panel_specs(ns, weights, G, p, alpha):
    rejected, fw, fG, _, history = ns["run_steps"](weights, G, p, alpha, range(len(weights)))
    panels = [(step["G"], tuple(i for i in range(len(weights)) if i not in step["active"])) for step in history]
    panels.append((fG, tuple(rejected)))
    return panels


def _check_case_b(rev: str):
    ns = _ns(rev)
    G = (1 - np.eye(3)) / 2  # Холм, m = 3: ½ вне диагонали
    w, p = np.full(3, 1 / 3), np.array([0.01, 0.02, 0.03])
    plt.close("all")
    ns["show_procedure"](w, G, p, 0.05)
    fig = plt.gcf()
    out = []
    try:
        panels = _panel_specs(ns, w, G, p, 0.05)
        if len(fig.axes) != len(panels):
            return [f"осей {len(fig.axes)} != панелей {len(panels)}"]
        pos = ns["circle_layout"](3)
        for k, (ax, (Gk, removed)) in enumerate(zip(fig.axes, panels), 1):
            out += [f"панель {k}: {v}" for v in _label_violations(ax, Gk, pos, removed)]
    finally:
        plt.close(fig)
    return out


def _check_case_c(rev: str):
    fig, ax, ns = _run_gen115(rev)
    try:
        return _label_violations(ax, ns["atm_G"], ns["atm_pos"])
    finally:
        plt.close(fig)


# ---------------------------------------------------------------- INV-2

def _synthetic(m: int):
    w = np.full(m, 1 / m)
    G = np.zeros((m, m)) if m == 1 else (1 - np.eye(m)) / (m - 1)  # Холм: G = (1 − I)/(m − 1)
    return w, G, np.full(m, 1e-6)


def _check_inv2(ns, m: int):
    plt.close("all")
    w, G, p = _synthetic(m)
    try:
        df = ns["show_procedure"](w, G, p, 0.05)
    except ValueError as e:
        return [] if m == 6 else [f"m={m}: ValueError: {e}"]
    if m == 6:
        return [f"m=6: ValueError не брошен (панелей {len(df) + 1})"]
    fig = plt.gcf()
    out = []
    try:
        fig.canvas.draw()
        panels = len(df) + 1
        if len(df) != m:
            out.append(f"m={m}: шагов {len(df)} != {m}")
        if len(fig.axes) != panels:
            out.append(f"m={m}: видимых осей {len(fig.axes)} != панелей {panels}")
        for ax in fig.axes:
            rows, cols = ax.get_subplotspec().get_geometry()[:2]
            if rows > 2 or cols > 3:
                out.append(f"m={m}: сетка {rows}x{cols} (допустимо ≤2 рядов, ≤3 колонок)")
                break
    finally:
        plt.close(fig)
    return out


# ---------------------------------------------------------------- INV-3

def _check_inv3(rev: str):
    fig, ax, ns = _run_gen115(rev)
    try:
        fig.canvas.draw()
        r = fig.canvas.get_renderer()
        G, pos = np.asarray(ns["atm_G"]), np.asarray(ns["atm_pos"], dtype=float)
        P = ax.transData.transform(pos)
        sizes = [float(c.get_sizes()[0]) for c in ax.collections]  # один scatter на вершину
        if len(sizes) != len(pos):
            return [f"scatter-вершин {len(sizes)} != {len(pos)}"]
        radius = [math.sqrt(s) / 2 * fig.dpi / 72 for s in sizes]
        edges = _edge_list(G)
        polys = {e: _poly(P[e[0]], P[e[1]], _rad(G, *e)) for e in edges}
        out = []
        for a in range(len(edges)):
            for b in range(a + 1, len(edges)):
                ea, eb = edges[a], edges[b]
                if not set(ea) & set(eb) and _polys_cross(polys[ea], polys[eb]):
                    out.append(f"пересекаются рёбра {ea} и {eb} (без общей вершины)")
        for v in range(len(pos)):
            for e in edges:
                if v in e:
                    continue
                dmin = _pt_poly_dist(P[v], polys[e])
                if dmin < radius[v] + 2:
                    out.append(f"вершина {v} в {dmin:.1f} px от ребра {e} (радиус {radius[v]:.1f} + 2 px)")
        texts = list(ax.texts)
        if len(texts) < len(edges):
            return out + [f"подписей {len(texts)} < рёбер {len(edges)}"]
        rects = [tuple(t.get_window_extent(renderer=r).extents) for t in texts[:len(edges)]]
        for a in range(len(edges)):
            for b in range(a + 1, len(edges)):
                if _rect_overlap(rects[a], rects[b]):
                    out.append(f"подписи рёбер {edges[a]} и {edges[b]} налезают друг на друга")
            for e in edges:
                if e != edges[a] and _poly_hits_rect(polys[e], rects[a]):
                    out.append(f"подпись ребра {edges[a]} задевает ребро {e}")
        return out
    finally:
        plt.close(fig)


# ---------------------------------------------------------------- INV-4

def _show_procedure_cells(nb):
    return [c for c in nb["cells"] if c["cell_type"] == "code" and c.get("id") != DEF_ID
            and "show_procedure(" in _src(c)]


def _png_size(b64: str):
    b = base64.b64decode(b64)
    assert b[:8] == b"\x89PNG\r\n\x1a\n", "не PNG"
    return struct.unpack(">II", b[16:24])


def _check_png(nb, literal: bool):
    """INV-4: для каждой ячейки show_procedure ширина/высота PNG ≤ 3·panel_width/panel_height·1.15.
    literal=True — спека дословно (3·4.6/3.9·1.15) для ячеек SPEC_PNG_IDS; иначе — собственная высота панели."""
    out, log = [], []
    for c in _show_procedure_cells(nb):
        src = _src(c)
        pw = float(re.search(r"panel_width=([\d.]+)", src).group(1)) if "panel_width=" in src else 4.6
        ph = float(re.search(r"panel_height=([\d.]+)", src).group(1)) if "panel_height=" in src else 3.9
        bound = LITERAL_PNG_BOUND if literal else 3 * pw / ph * 1.15
        pngs = [o["data"]["image/png"] for o in c.get("outputs", []) if "image/png" in o.get("data", {})]
        if not pngs:
            out.append(f"{c['id']}: нет PNG-вывода")
            continue
        for b64 in pngs:
            w, h = _png_size(b64)
            log.append(f"{c['id']}: {w}x{h}, w/h={w / h:.3f}, порог {bound:.3f}")
            if w / h > bound:
                out.append(f"{c['id']}: w/h={w / h:.3f} > {bound:.3f}")
    return out, log


# ---------------------------------------------------------------- INV-5

def _outside(src: str):
    """Строки исходника вне тел draw_graph/show_procedure (заголовки def — тоже вне тела)."""
    out, inside = [], False
    for line in src.split("\n"):
        if DEF_RX.match(line):
            out.append(line)
            inside = True
            continue
        if inside and line[:1] not in (" ", "\t", ""):
            inside = False
        if not inside:
            out.append(line)
    return out


def _changed_lines(a: str, b: str):
    al, bl = a.split("\n"), b.split("\n")
    changed = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, al, bl, autojunk=False).get_opcodes():
        if op != "equal":
            changed += al[i1:i2] + bl[j1:j2]
    return changed


def _outputs_diff(ob, orr, cid):
    out = []
    if len(ob) != len(orr):
        return [f"{cid}: число выводов {len(ob)} != {len(orr)}"]
    for k, (x, y) in enumerate(zip(ob, orr)):
        if x.get("output_type") != y.get("output_type"):
            out.append(f"{cid}[{k}]: тип вывода {x.get('output_type')} != {y.get('output_type')}")
            continue
        if x["output_type"] == "stream":
            if (x.get("name"), _s(x.get("text"))) != (y.get("name"), _s(y.get("text"))):
                out.append(f"{cid}[{k}]: stream отличается")
            continue
        dx, dy = x.get("data", {}), y.get("data", {})
        if set(dx) != set(dy):
            out.append(f"{cid}[{k}]: набор MIME {sorted(dx)} != {sorted(dy)}")
        for mime in set(dx) & set(dy):
            if mime.startswith("image/"):
                continue  # PNG перерисован (INV-4), сравнению не подлежит
            tx, ty = _s(dx[mime]), _s(dy[mime])
            if mime == "text/plain" and FIG_RX.match(tx) and FIG_RX.match(ty):
                continue  # «<Figure size …>» разрешён по спеке
            if tx != ty:
                out.append(f"{cid}[{k}]: {mime} отличается: {tx[:60]!r} != {ty[:60]!r}")
        if x.get("execution_count") != y.get("execution_count"):
            out.append(f"{cid}[{k}]: execution_count отличается")
    return out


def _compare_nb(bn, rn):
    """Q-INV-D: список нарушений REV против BASE; пустой список = всё по спеке."""
    out = []
    if [c.get("id") for c in bn["cells"]] != [c.get("id") for c in rn["cells"]]:
        return ["список id ячеек различается"]
    D = _d_ids(rn)
    if D != EXPECTED_D:
        out.append(f"D != зафиксированному: лишние {sorted(D - EXPECTED_D)}, пропущены {sorted(EXPECTED_D - D)}")
    for cb, cr in zip(bn["cells"], rn["cells"]):
        cid = cr.get("id", "?")
        if cid == DEF_ID:
            kb = {k: v for k, v in cb.items() if k != "source"}
            kr = {k: v for k, v in cr.items() if k != "source"}
            if kb != kr:
                out.append(f"{cid}: метаданные/outputs изменены")
            if _outside(_src(cb)) != _outside(_src(cr)):
                out.append(f"{cid}: изменено что-то вне тел draw_graph/show_procedure")
        elif cid in EXPECTED_D:
            kb = {k: v for k, v in cb.items() if k not in ("outputs", "source")}
            kr = {k: v for k, v in cr.items() if k not in ("outputs", "source")}
            if kb != kr:
                out.append(f"{cid}: метаданные ячейки изменены")
            if _src(cb) != _src(cr):
                if cid != GEN115_ID:
                    out.append(f"{cid}: source изменён (не разрешено)")
                else:
                    bad = [ln for ln in _changed_lines(_src(cb), _src(cr)) if not GEN115_ALLOWED_RX.match(ln)]
                    if bad:
                        out.append(f"{cid}: source изменён вне разрешённых строк: {bad}")
            out += _outputs_diff(cb.get("outputs", []), cr.get("outputs", []), cid)
        elif cb != cr:
            out.append(f"{cid}: ячейка вне D и DEF отличается от BASE")
    return out


def _roundtrip_ok(raw: str) -> bool:
    return json.dumps(json.loads(raw), indent=2, ensure_ascii=False) + "\n" == raw


# ---------------------------------------------------------------- тесты INV-1

def test_inv_1_case_a_draw_graph_labels_rev():
    """INV-1 (a): draw_graph([0.5, 0.5], [[0,1],[1,0]]) — подписи в панели и у своего ребра."""
    v = _check_case_a(REV)
    print("INV-1(a) REV нарушений:", len(v), v)
    assert v == []


def test_inv_1_detector_base_case_a_fails():
    """Детектор INV-1: на BASE случай (a) обязан краснеть."""
    v = _check_case_a(BASE)
    print("INV-1(a) BASE нарушений:", len(v), v[:2])
    assert v, "детектор не сработал на BASE"


def test_inv_1_case_b_show_procedure_labels_rev():
    """INV-1 (b): show_procedure([1/3]*3, Холм, [0.01, 0.02, 0.03], 0.05) — подписи каждой панели."""
    v = _check_case_b(REV)
    print("INV-1(b) REV нарушений:", len(v), v)
    assert v == []


def test_inv_1_case_c_gen115_labels_rev():
    """INV-1 (c): подписи gen115 у своих рёбер и внутри панели."""
    v = _check_case_c(REV)
    print("INV-1(c) REV нарушений:", len(v), v)
    assert v == []


# ---------------------------------------------------------------- тесты INV-2

@pytest.mark.parametrize("m", [1, 2, 3, 4, 5])
def test_inv_2_show_procedure_grid_rev(m):
    """INV-2: show_procedure на m = 1…5 — осей = m+1, ≤ 2 рядов, ≤ 3 колонок."""
    v = _check_inv2(_ns(REV), m)
    print(f"INV-2 m={m} REV нарушений:", v)
    assert v == []


def test_inv_2_m6_value_error_rev():
    """INV-2: 7 панелей (m = 6) -> ValueError."""
    ns = _ns(REV)
    w, G, p = _synthetic(6)
    assert len(ns["run_steps"](w, G, p, 0.05, range(6))[4]) == 6, "премиса: m = 6 даёт 6 шагов"
    with pytest.raises(ValueError, match="панелей"):
        ns["show_procedure"](w, G, p, 0.05)


def test_inv_2_detector_base_fails():
    """Детектор INV-2: на BASE m = 5 даёт 5 колонок (и m = 6 не бросает ValueError)."""
    v5 = _check_inv2(_ns(BASE), 5)
    v6 = _check_inv2(_ns(BASE), 6)
    print("INV-2 BASE m=5:", v5, "| m=6:", v6)
    assert v5 and v6


# ---------------------------------------------------------------- тесты INV-3

def test_inv_3_gen115_geometry_rev():
    """INV-3: gen115 — без пересечений, вершины не задеты, подписи не налезают и не задевают чужие рёбра."""
    v = _check_inv3(REV)
    print("INV-3 REV нарушений:", len(v), v)
    assert v == []


def test_inv_3_detector_base_gen115_fails():
    """Детектор INV-3: на BASE gen115 падает (пересечения ε-рёбер)."""
    v = _check_inv3(BASE)
    print("INV-3 BASE нарушений:", len(v), v[:4])
    assert v


# ---------------------------------------------------------------- тесты INV-4

def test_inv_4_png_width_rev():
    """INV-4: PNG ячеек show_procedure по IHDR; пять ячеек спеки — с литеральным порогом из спеки."""
    nb = _nb(REV)
    spec_cells = [c for c in _show_procedure_cells(nb) if c["id"] in SPEC_PNG_IDS]
    assert {c["id"] for c in spec_cells} == set(SPEC_PNG_IDS), "все пять ячеек спеки должны вызывать show_procedure"
    v_spec, log_spec = _check_png({"cells": spec_cells}, literal=True)
    v_all, log_all = _check_png(nb, literal=False)
    print("INV-4 REV литерал (спека):")
    print("\n".join(log_spec))
    print("INV-4 REV собственный порог по всем show_procedure:")
    print("\n".join(log_all))
    assert v_spec == [] and v_all == []


def test_inv_4_detector_base_gen042_wider():
    """Детектор INV-4: на BASE у gen042 отношение сторон больше порога."""
    cell = _cell(_nb(BASE), "gen042")
    v, log = _check_png({"cells": [cell]}, literal=True)
    print("INV-4 BASE gen042:", log, v)
    assert v, "детектор не сработал: gen042 на BASE не шире порога"


# ---------------------------------------------------------------- тесты INV-5

def test_inv_5_outside_d_equals_base():
    """INV-5 (Q-INV-D): REV против BASE — ячейки вне 1SJ03 ∪ D равны целиком; в D меняются только outputs
    (и source gen115 в разрешённых строках); в 1SJ03 — только тела draw_graph/show_procedure."""
    v = _compare_nb(_nb(BASE), _nb(REV))
    print("INV-5 нарушений:", len(v), v)
    assert v == []


def test_inv_5_mutant_outside_d_detected():
    """Детектор INV-5: мутация outputs ячейки вне D в памяти краснит сравнение."""
    bn, rn = _nb(BASE), _nb(REV)
    cell = next(c for c in bn["cells"] if c["cell_type"] == "code" and c.get("id") not in EXPECTED_D | {DEF_ID})
    cell["outputs"] = list(cell.get("outputs", [])) + [{"output_type": "stream", "name": "stdout", "text": "мутант\n"}]
    v = _compare_nb(bn, rn)
    print("INV-5 мутант вне D:", cell["id"], v)
    assert v


def test_inv_5_mutant_in_d_text_detected():
    """Детектор INV-5: мутация текста вывода ячейки D (не PNG, не Figure size) краснит сравнение."""
    bn = _nb(BASE)
    cell = _cell(bn, "gen042")
    for o in cell["outputs"]:
        if "text/plain" in o.get("data", {}) and not FIG_RX.match(_s(o["data"]["text/plain"])):
            o["data"]["text/plain"] = _s(o["data"]["text/plain"]) + "\nмутант"
            break
    v = _compare_nb(bn, _nb(REV))
    print("INV-5 мутант D:", v)
    assert v


def test_inv_5_roundtrip_indent2():
    """INV-5: формат round-trip (indent 2) на REV и BASE."""
    for rev in (REV, BASE):
        assert _roundtrip_ok(_raw(rev)), f"round-trip indent 2 не выполнен для {rev[:7]}"


def test_inv_5_commits_whitelist():
    """INV-5: коммиты «V7:» меняют только файлы из белого списка."""
    log = _git("log", "--all", "--format=%H%x00%s").decode("utf-8").splitlines()
    commits = [line.split("\x00")[0] for line in log if line.split("\x00")[1].startswith("V7:")]
    assert commits, "нет коммитов «V7:»"
    bad = []
    for h in commits:
        files = _git("-c", "core.quotepath=off", "show", "--name-only", "--format=", h).decode("utf-8").splitlines()
        for f in files:
            if not any(rx.match(f) for rx in WHITELIST_RX):
                bad.append((h[:7], f))
    print("коммиты «V7:»:", [h[:7] for h in commits], "вне белого списка:", bad)
    assert bad == []


# ---------------------------------------------------------------- INV-6 (slow)

@pytest.mark.slow
def test_inv_6_execution_matches_rev(tmp_path):
    """INV-6: прогон 08 (REV) по протоколу (backend None, IPYTHONDIR с алиасом Arial); тексты выводов code-ячеек
    равны REV. В D у текста «<Figure size …>» допускается отличие (спека)."""
    tree = tmp_path / "tree"
    tree.mkdir()
    archive = _git("archive", REV, "--", DIR)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tf:
        tf.extractall(tree, filter="data")
    cwd = tree / DIR
    ipdir = tmp_path / "ipython"
    (ipdir / "profile_default" / "startup").mkdir(parents=True)
    (ipdir / "profile_default" / "startup" / "00-arial-alias.py").write_text(FONT_ALIAS, encoding="utf-8")

    nb = _nb(REV)
    run_nb = json.loads(_raw(REV))
    for c in run_nb["cells"]:  # nbclient читает source строкой; REV-кэш не трогаем
        c["source"] = _src(c)
    executed = execute_notebook(run_nb, cwd=cwd, backend=None, cell_timeout=900,
                                extra_env={"IPYTHONDIR": str(ipdir)})
    d_ids = _d_ids(nb)
    mism = []
    tokens = [str(tmp_path), str(tree)]

    def norm(s):
        for t in tokens:
            s = s.replace(t, "<DIR>")
        return s

    def texts(cell, fig_ok):
        res = []
        for o in cell.get("outputs", []):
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

    base_by_id = {c.get("id"): c for c in _nb(BASE)["cells"]}
    skipped = []
    checked = 0
    for idx, (rc, ec) in enumerate(zip(nb["cells"], executed.cells)):
        if rc["cell_type"] != "code":
            continue
        checked += 1
        cid = rc.get("id")
        if ec.get("id") != cid:
            mism.append(f"{idx}: id {ec.get('id')} != {cid}")
            continue
        # Исключение виджетов (ревью V7, круг 2): пусто на REV и на BASE по id, в исходнике interact(/interactive(.
        src = _src(rc)
        if (not rc.get("outputs") and not base_by_id.get(cid, {}).get("outputs")
                and ("interact(" in src or "interactive(" in src)):
            skipped.append(cid)
            continue
        fig_ok = cid in d_ids
        a, b = texts(rc, fig_ok), texts(ec, fig_ok)
        if a != b:
            mism.append(f"{idx} {cid}: REV {a[:2]!r} != прогон {b[:2]!r}")
    print(f"INV-6: code-ячеек {checked}, пропущено виджетов {sorted(skipped)}, расхождений {len(mism)}")
    for m in mism:
        print("  ", m)
    assert sorted(skipped) == ["gen069", "gen105"], f"пропущены не те ячейки: {sorted(skipped)}"
    assert mism == []
