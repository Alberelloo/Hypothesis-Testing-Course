"""Тесты V8 (тестер): легенда power_demo в лекции 15 не закрывает пересечения кривых с 0.8 (specs/V8.md).

REV = 7927622 (последний коммит «V8:», меняющий 15), BASE = 5a58855 (= 7927622^). Для 15 BASE совпадает с
родителем первого «V8:» (497bf31): блоб ноутбука одинаков (проверяется в test_inv_3_base_equals_parent_first_v8).
Ноутбуки и исходники читаются через `git show`, рабочее дерево не трогается.

Слои:
- INV-1 контентный: gen030 (REV) исполняется в namespace-заглушке (Agg, interact/SelectionSlider — заглушки),
  power_demo(0.8); bbox легенды (window extent, пиксели) отстоит от точек (n_80, 0.8) обеих кривых на ≥ 10 px и
  лежит внутри ax.bbox. Детектор: та же проверка на BASE краснеет.
- INV-2 структурный: source gen030 REV = BASE с ровно одной заменой loc='upper left' -> loc='lower right';
  ax.get_legend()._loc == 4 при прогоне INV-1.
- INV-3 структурный (Q-INV-D): вне gen030/gen031 ячейки равны BASE целиком; gen030 — только source, outputs == [];
  gen031 — только data['image/png'] единственного вывода; round-trip indent 1; коммиты «V8:» в белом списке.
  Детекторы: мутация source другой code-ячейки в памяти и мутация text/plain gen031 краснят сравнение.
- INV-4 исполняемость, slow: прогон 15 (REV) по протоколу V7 в .venv-tests; тексты выводов code-ячеек, кроме
  gen030 (виджет), совпадают с REV, расхождения ровно {gen012, gen018} (решение формана, specs/V8.md).
"""
import copy
import difflib
import io
import json
import math
import os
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
from scipy import stats  # noqa: E402

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
from exec_helpers import ROOT, execute_notebook  # noqa: E402

# plt.show в ноутбуке — no-op: тесты рисуют в память, окна не нужны.
plt.show = lambda *a, **k: None

DIR = "1. Дизайн и анализ экспериментов/15. Interleaving тестирование"
NB_PATH = f"{DIR}/lecture.ipynb"
REV = "7927622f6796cf4094bd78ed397fa4459b0a2d00"
BASE = "5a58855de2eac726d1eff4fab72af82d87dfcabd"
FIRST_V8_PARENT = "497bf314cf1840c944f097a035c5440a62b97fad"
LEGEND_CELL = "gen030"
FIGURE_CELL = "gen031"
WIDGET_CELLS_EXPECTED_MISMATCH = {"gen012", "gen018"}  # решение формана (specs/V8.md)
MIN_GAP_PX = 10.0
ALPHA = 0.05
# Значения из картинки 15_08 (σ_B = 0.8), по спеке достаточны для INV-1.
NEEDED = {0.8: {"A/B": 24247, "Interleaving": 4634, "Выигрыш": 5.23}}
LIFT = {0.8: 0.03}
LEGEND_OLD = "    ax.legend(loc='upper left')\n"
LEGEND_NEW = "    ax.legend(loc='lower right')\n"
WHITELIST_RX = [re.compile(r"^" + re.escape(NB_PATH) + "$"),
                re.compile(r"^tests/test_V8\.py$"),
                re.compile(r"^tests/README\.md$"),
                re.compile(r"^specs/V8\.md$"),
                re.compile(r"^reports/.*V8.*$"),
                re.compile(r"^docs/PROGRESS\.md$"),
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


def _cid(cell):
    return cell.get("id") or (cell.get("metadata") or {}).get("id")


def _src(cell) -> str:
    return "".join(cell["source"])


def _s(v) -> str:
    return "".join(v) if isinstance(v, list) else (v or "")


def _cell(nb, cid):
    return next(c for c in nb["cells"] if _cid(c) == cid)


# ---------------------------------------------------------------- INV-1: геометрия легенды (пиксели)

def _run_power_demo(src: str, rev_label: str):
    """Исполняет source gen030 в namespace-заглушке и вызывает power_demo(0.8). Возвращает (fig, ax)."""
    ns = {
        "np": np, "stats": stats, "plt": plt, "ALPHA": ALPHA, "RED": "C3", "BLUE": "C0",
        "interact": lambda *a, **k: None,          # виджет не строим
        "SelectionSlider": lambda **k: None,
        "sigma_levels": [0.8],
        "needed_by_sigma": NEEDED, "lift_by_sigma": LIFT,
    }
    exec(compile(src, f"<gen030:{rev_label}>", "exec"), ns)
    ns["power_demo"](0.8)
    fig = plt.gcf()
    fig.canvas.draw()
    return fig, fig.axes[0]


def _legend_report(src: str, rev_label: str):
    """Для источника gen030: зазоры (px) от bbox легенды до точек (n_80, 0.8) обеих кривых, loc, внутри ли bbox."""
    fig, ax = _run_power_demo(src, rev_label)
    try:
        leg = ax.get_legend()
        renderer = fig.canvas.get_renderer()
        bb = leg.get_window_extent(renderer)
        gaps = {}
        for label in ("A/B", "Interleaving"):
            px, py = ax.transData.transform((NEEDED[0.8][label], 0.8))
            dx = max(bb.x0 - px, 0.0, px - bb.x1)
            dy = max(bb.y0 - py, 0.0, py - bb.y1)
            gaps[label] = math.hypot(dx, dy)
        ab = ax.bbox
        inside = (bb.x0 >= ab.x0 - 1e-6 and bb.x1 <= ab.x1 + 1e-6 and bb.y0 >= ab.y0 - 1e-6 and bb.y1 <= ab.y1 + 1e-6)
        return {"gaps": gaps, "loc_code": leg._loc, "legend_bbox": tuple(round(v, 1) for v in bb.extents),
                "inside_axes": inside}
    finally:
        plt.close(fig)


def _legend_violations(src: str, rev_label: str):
    rep = _legend_report(src, rev_label)
    out = [f"{k}: зазор {v:.1f} px < {MIN_GAP_PX:g} px" for k, v in rep["gaps"].items() if v < MIN_GAP_PX]
    if not rep["inside_axes"]:
        out.append("легенда выходит за ax.bbox")
    return out, rep


# ---------------------------------------------------------------- INV-1

def test_inv_1_legend_clear_of_crossings_rev():
    """INV-1 (крит. 1): на REV легенда power_demo(0.8) не закрывает точки (n_80, 0.8) обеих кривых."""
    src = _src(_cell(_nb(REV), LEGEND_CELL))
    viol, rep = _legend_violations(src, REV[:7])
    print("INV-1 REV:", rep, "нарушения:", viol)
    assert viol == [], viol


def test_inv_1_detector_base_legend_covers_crossing():
    """INV-1 детектор: та же проверка на BASE (loc='upper left') краснеет."""
    src = _src(_cell(_nb(BASE), LEGEND_CELL))
    viol, rep = _legend_violations(src, BASE[:7])
    print("INV-1 BASE (детектор):", rep, "нарушения:", viol)
    assert viol, "детектор не сработал: на BASE легенда не закрывает ни одну точку"


# Дополнительная проверка INV-1 в рендере ноутбука: rcParams из gen002 (sns.set_theme(style="whitegrid",
# font_scale=1.1), figure.facecolor, axes.grid, grid.alpha) и алиас Arial -> Liberation Sans (протокол V7).
# Без них размер шрифта легенды в ноутбуке не воспроизводится (см. отчёт тестера). Выполняется в подпроцессе,
# чтобы глобальные rcParams и fontManager тестового процесса не менялись.
_NOTEBOOK_RENDER_PROBE = r'''
import dataclasses, json, math, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager as fm
from scipy import stats
import seaborn as sns
plt.show = lambda *a, **k: None
fm.fontManager.ttflist += [dataclasses.replace(e, name="Arial") for e in fm.fontManager.ttflist
                           if e.name == "Liberation Sans"]
font_path = fm.findfont(fm.FontProperties(family=["Arial"]))
sns.set_theme(style="whitegrid", font_scale=1.1)
plt.rcParams["figure.facecolor"] = "white"
plt.rcParams["axes.grid"] = True
plt.rcParams["grid.alpha"] = 0.3
payload = json.loads(sys.stdin.read())
ns = {"np": np, "stats": stats, "plt": plt, "ALPHA": payload["alpha"], "RED": "C3", "BLUE": "C0",
      "interact": lambda *a, **k: None, "SelectionSlider": lambda **k: None, "sigma_levels": [0.8],
      "needed_by_sigma": {0.8: payload["needed"]["0.8"]}, "lift_by_sigma": {0.8: payload["lift"]["0.8"]}}
exec(compile(payload["src"], "gen030", "exec"), ns)
ns["power_demo"](0.8)
fig = plt.gcf()
fig.canvas.draw()
ax = fig.axes[0]
leg = ax.get_legend()
bb = leg.get_window_extent(fig.canvas.get_renderer())
gaps = {}
for label in ("A/B", "Interleaving"):
    px, py = ax.transData.transform((payload["needed"]["0.8"][label], 0.8))
    dx = max(bb.x0 - px, 0.0, px - bb.x1)
    dy = max(bb.y0 - py, 0.0, py - bb.y1)
    gaps[label] = math.hypot(dx, dy)
print(json.dumps({"font_path": font_path, "gaps": gaps, "loc_code": leg._loc,
                  "legend_bbox": [float(v) for v in bb.extents]}))
'''


def _notebook_render_report(src: str):
    payload = {"src": src, "alpha": ALPHA, "lift": {"0.8": LIFT[0.8]},
               "needed": {"0.8": NEEDED[0.8]}}
    env = dict(os.environ)
    env.pop("MPLBACKEND", None)
    proc = subprocess.run([sys.executable, "-c", _NOTEBOOK_RENDER_PROBE], input=json.dumps(payload),
                          capture_output=True, text=True, encoding="utf-8", env=env, timeout=300)
    assert proc.returncode == 0, proc.stderr[-2000:]
    return json.loads(proc.stdout.strip().splitlines()[-1])


def test_inv_1_notebook_rendering_rev_clear():
    """INV-1 (рендер ноутбука, дополнительно): на REV под rcParams gen002 и Arial-алиасом легенда не закрывает
    точки обеих кривых."""
    rep = _notebook_render_report(_src(_cell(_nb(REV), LEGEND_CELL)))
    print("INV-1 рендер ноутбука REV:", rep)
    assert "Liberation" in rep["font_path"]
    assert all(g >= MIN_GAP_PX for g in rep["gaps"].values()), rep["gaps"]


def test_inv_1_notebook_rendering_detector_base_covers():
    """INV-1 детектор (рендер ноутбука, дополнительно): на BASE под тем же рендером легенда закрывает точку
    пересечения синей кривой с 0.8 (зазор < 10 px)."""
    rep = _notebook_render_report(_src(_cell(_nb(BASE), LEGEND_CELL)))
    print("INV-1 рендер ноутбука BASE (детектор):", rep)
    assert any(g < MIN_GAP_PX for g in rep["gaps"].values()), rep["gaps"]


# ---------------------------------------------------------------- INV-2

def test_inv_2_single_line_replacement():
    """INV-2 (крит. 2): source gen030 REV = BASE с ровно одной заменой строки legend."""
    b = _src(_cell(_nb(BASE), LEGEND_CELL))
    r = _src(_cell(_nb(REV), LEGEND_CELL))
    assert b.count(LEGEND_OLD) == 1, "в BASE нет ровно одной строки upper left"
    assert r == b.replace(LEGEND_OLD, LEGEND_NEW), "source gen030 REV отличается от BASE не одной заменой"
    diff = [ln for ln in difflib.ndiff(b.splitlines(), r.splitlines()) if ln[:1] in "+-"]
    print("INV-2 diff gen030:", diff)
    assert diff == ["- " + LEGEND_OLD.rstrip("\n"), "+ " + LEGEND_NEW.rstrip("\n")]


def test_inv_2_loc_code_lower_right():
    """INV-2: при прогоне gen030 REV легенда получает loc 'lower right' (код 4)."""
    src = _src(_cell(_nb(REV), LEGEND_CELL))
    rep = _legend_report(src, REV[:7])
    print("INV-2 loc_code:", rep["loc_code"])
    assert rep["loc_code"] == 4


# ---------------------------------------------------------------- INV-3

def _struct_violations(bn, rn):
    """Q-INV-D: список нарушений REV против BASE; пустой список = разрешено только gen030 (source) и gen031 (PNG)."""
    out = []
    bt = {k: v for k, v in bn.items() if k != "cells"}
    rt = {k: v for k, v in rn.items() if k != "cells"}
    if bt != rt:
        out.append("верхний уровень ноутбука (metadata/nbformat) изменён")
    if [_cid(c) for c in bn["cells"]] != [_cid(c) for c in rn["cells"]]:
        return out + ["список id ячеек различается"]
    for cb, cr in zip(bn["cells"], rn["cells"]):
        cid = _cid(cr)
        if cid == LEGEND_CELL:
            kb = {k: v for k, v in cb.items() if k != "source"}
            kr = {k: v for k, v in cr.items() if k != "source"}
            if kb != kr:
                out.append(f"{cid}: изменено что-то кроме source")
            if cr.get("outputs") != []:
                out.append(f"{cid}: outputs REV не пусты: {cr.get('outputs')!r}")
        elif cid == FIGURE_CELL:
            kb = {k: v for k, v in cb.items() if k != "outputs"}
            kr = {k: v for k, v in cr.items() if k != "outputs"}
            if kb != kr:
                out.append(f"{cid}: изменено что-то кроме outputs")
            if len(cb["outputs"]) != 1 or len(cr["outputs"]) != 1:
                out.append(f"{cid}: число выводов != 1")
                continue
            ob, orr = cb["outputs"][0], cr["outputs"][0]
            if {k: v for k, v in ob.items() if k != "data"} != {k: v for k, v in orr.items() if k != "data"}:
                out.append(f"{cid}: output_type/metadata/execution_count вывода изменены")
            db, dr = ob.get("data", {}), orr.get("data", {})
            if set(db) != set(dr):
                out.append(f"{cid}: набор MIME различается: {sorted(db)} != {sorted(dr)}")
            for mime in set(db) | set(dr):
                if mime == "image/png":
                    continue
                if db.get(mime) != dr.get(mime):
                    out.append(f"{cid}: MIME {mime} изменён (разрешён только image/png)")
        else:
            if cb != cr:
                out.append(f"{cid}: ячейка изменена (не разрешено)")
    return out


def test_inv_3_rest_of_notebook_equals_base():
    """INV-3 (Q-INV-D): REV против BASE — вне gen030/gen031 всё равно; в gen030 только source; в gen031 только PNG."""
    bn, rn = _nb(BASE), _nb(REV)
    viol = _struct_violations(bn, rn)
    print("INV-3 нарушения:", viol)
    assert viol == []
    png_b = _cell(bn, FIGURE_CELL)["outputs"][0]["data"]["image/png"]
    png_r = _cell(rn, FIGURE_CELL)["outputs"][0]["data"]["image/png"]
    print("INV-3 gen031 image/png меняется:", png_b != png_r)
    assert png_b != png_r, "PNG gen031 не перенесён (равен BASE)"
    tp = _cell(rn, FIGURE_CELL)["outputs"][0]["data"]["text/plain"]
    print("INV-3 gen031 text/plain REV:", tp)
    assert tp == ["<Figure size 950x420 with 1 Axes>"]


def test_inv_3_detector_mutated_other_cell_fails():
    """INV-3 детектор: мутация source другой code-ячейки 15 в памяти краснит сравнение."""
    bn, rn = _nb(BASE), copy.deepcopy(_nb(REV))
    other = next(c for c in rn["cells"] if c["cell_type"] == "code" and _cid(c) not in (LEGEND_CELL, FIGURE_CELL))
    other["source"] = list(other["source"]) + ["\n# мутант\n"]
    viol = _struct_violations(bn, rn)
    print("INV-3 мутант source", _cid(other), "->", viol)
    assert viol, "детектор не сработал на мутации source"


def test_inv_3_detector_mutated_text_plain_fails():
    """INV-3 детектор: мутация text/plain gen031 краснит сравнение."""
    bn, rn = _nb(BASE), copy.deepcopy(_nb(REV))
    _cell(rn, FIGURE_CELL)["outputs"][0]["data"]["text/plain"] = ["<Figure size 950x421 with 1 Axes>"]
    viol = _struct_violations(bn, rn)
    print("INV-3 мутант text/plain ->", viol)
    assert viol, "детектор не сработал на мутации text/plain"


def test_inv_3_roundtrip_indent1():
    """INV-3: формат round-trip indent 1 на REV и BASE."""
    for rev in (BASE, REV):
        raw = _raw(rev)
        rt = json.dumps(json.loads(raw), indent=1, ensure_ascii=False) + "\n"
        print(f"INV-3 round-trip {rev[:7]}:", rt == raw)
        assert rt == raw, f"round-trip indent 1 не выполнен для {rev[:7]}"


def test_inv_3_base_equals_parent_first_v8():
    """INV-3: BASE = родитель REV; блоб 15 на BASE равен блобу родителя первого «V8:» (497bf31)."""
    parent = _git("rev-parse", f"{REV}^").decode().strip()
    assert parent == BASE
    blob_base = _git("rev-parse", f"{BASE}:{NB_PATH}").decode().strip()
    blob_first = _git("rev-parse", f"{FIRST_V8_PARENT}:{NB_PATH}").decode().strip()
    print("INV-3 blob BASE", blob_base, "blob 497bf31", blob_first)
    assert blob_base == blob_first


def test_inv_3_commits_whitelist():
    """INV-3: коммиты «V8:», достижимые из HEAD, меняют только файлы из белого списка."""
    log = _git("log", "HEAD", "--format=%H%x00%s").decode("utf-8").splitlines()
    commits = [line.split("\x00")[0] for line in log if line.split("\x00")[1].startswith("V8:")]
    assert commits, "нет коммитов «V8:»"
    bad = []
    touched = {}
    for h in commits:
        files = _git("-c", "core.quotepath=off", "show", "--name-only", "--format=", h).decode("utf-8").splitlines()
        touched[h[:7]] = files
        for f in files:
            if not any(rx.match(f) for rx in WHITELIST_RX):
                bad.append((h[:7], f))
    print("коммиты «V8:»:", touched, "вне белого списка:", bad)
    assert bad == []


# ---------------------------------------------------------------- INV-4 (slow)

@pytest.mark.slow
def test_inv_4_execution_matches_rev(tmp_path):
    """INV-4: прогон 15 (REV) по протоколу V7 (backend None, IPYTHONDIR с алиасом Arial, < /dev/null);
    тексты выводов code-ячеек, кроме gen030, равны REV; расхождения ровно {gen012, gen018}."""
    font = subprocess.run([sys.executable, "-c", FONT_ALIAS + (
        "from matplotlib import font_manager as fm\n"
        "print(fm.findfont(fm.FontProperties(family=['Arial'])))\n")],
        capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=300, check=True)
    font_path = font.stdout.strip().splitlines()[-1]
    print("INV-4 алиас Arial ->", font_path)
    assert font_path.endswith("LiberationSans-Regular.ttf")

    tree = tmp_path / "tree"
    tree.mkdir()
    archive = _git("archive", REV, "--", DIR)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tf:
        tf.extractall(tree, filter="data")
    cwd = tree / DIR
    ipdir = tmp_path / "ipython"
    (ipdir / "profile_default" / "startup").mkdir(parents=True)
    (ipdir / "profile_default" / "startup" / "00-arial-alias.py").write_text(FONT_ALIAS, encoding="utf-8")

    rev_nb = _nb(REV)
    run_nb = json.loads(_raw(REV))
    for c in run_nb["cells"]:  # nbclient читает source строкой; REV-кэш не трогаем
        c["source"] = _src(c)
    executed = execute_notebook(run_nb, cwd=cwd, backend=None, cell_timeout=900, total_timeout=2400,
                                extra_env={"IPYTHONDIR": str(ipdir)})
    tokens = [str(tmp_path), str(tree)]

    def norm(s):
        for t in tokens:
            s = s.replace(t, "<DIR>")
        return s

    def texts(cell):
        res = []
        for o in cell.get("outputs", []):
            if o.get("output_type") == "stream":
                res.append(("stream", o.get("name"), norm(_s(o.get("text")))))
            elif o.get("output_type") in ("execute_result", "display_data"):
                for mime in ("text/plain", "text/html"):
                    if mime in o.get("data", {}):
                        res.append((mime, norm(_s(o["data"][mime]))))
        return res

    mism = {}
    checked = 0
    for idx, (rc, ec) in enumerate(zip(rev_nb["cells"], executed.cells)):
        if rc["cell_type"] != "code":
            continue
        checked += 1
        cid = _cid(rc)
        assert _cid(ec) == cid, f"ячейка {idx}: id {_cid(ec)} != {cid}"
        if cid == LEGEND_CELL:  # виджет interact: outputs пусты на REV, в прогоне не сравниваем
            continue
        a, b = texts(rc), texts(ec)
        if a != b:
            mism[cid] = (a[:2], b[:2])
    print(f"INV-4: code-ячеек {checked}, расхождения: {sorted(mism)}")
    for cid, (a, b) in mism.items():
        print(f"  {cid}: REV {a!r}")
        print(f"  {cid}: прогон {b!r}")
    assert set(mism) == WIDGET_CELLS_EXPECTED_MISMATCH, (
        f"расхождения {sorted(mism)} != {sorted(WIDGET_CELLS_EXPECTED_MISMATCH)} (стоп по протоколу)")
    # сам gen031 — текст обязан совпасть (exact, без исключения по FIG_RX)
    assert "gen031" not in mism
