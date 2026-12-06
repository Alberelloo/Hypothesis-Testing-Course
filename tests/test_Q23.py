"""Тесты Q23: П4 `cell-032` печатает минимум отношения ширины mSPRT (1.46) и долю выборки GST при 2 MDE
(39.45%, два знака — решение формана круга 2); `cell-033` сверяется с выводом по значению, её «40%» заменено на «39%»
(единственная правка текста по п. 3 спеки; двойное округление 39.45 → 40 запрещено).

Спека: specs/Q23.md, раздел «Инварианты для тестов». Объект: `1. Дизайн и анализ экспериментов/П4. Последовательное
тестирование/practice.ipynb`.
- BASE = родитель первого коммита «Q23:»; REV = последний коммит «Q23:», меняющий *.ipynb (env `Q23_REV` переопределяет).
  HEAD не используется: тесты задачи проверяют коммит задачи.
- Ноутбук парсится через json.loads (без nbformat); ячейки ищутся по `id`.
- Числа сверяются по значению через tests/numcheck.py (NUM_RE, confirm/unconfirmed). Аналитический минимум
  отношения ширин пересчитывается в тесте (brentq + norm.ppf), не копируется из текста.

Детекторы: каждый инвариант проверен на BASE (должен падать) и/или на мутации в памяти (должен падать).
INV-5 (slow): префикс П4 до cell-032 исполняется nbclient ядром из .venv-tests; stream cell-032 равен сохранённому.
"""
import copy
import difflib
import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
import numcheck  # noqa: E402  (Q11: сверка чисел по значению)
from exec_helpers import ROOT, execute_notebook  # noqa: E402

C1 = "1. Дизайн и анализ экспериментов"
P4_DIR = f"{C1}/П4. Последовательное тестирование"
NB = f"{P4_DIR}/practice.ipynb"
CELL_OBJ = "cell-032"   # графики + печать (Q23: + две строки печати)
CELL_TXT = "cell-033"   # markdown «Что видно на графиках»

# Правка source cell-032 из specs/Q23.md, п. 1 «Требуемого результата» (после строки печати GST, перед `operating`).
ANCHOR = 'print(f"GST при MDE: мощность {gst_power_mde:.3f}, средняя выборка {gst_share_mde:.1%} от Nmax")\n'
INSERT = r'''width_plan = msprt_radius(V_curve, TAU) / fixed_radius
print(f"mSPRT, τ = план: минимум ширины {width_plan.min():.2f} обычного интервала при выборке {share[width_plan.argmin()]:.0%} от Nmax")
print(f"GST при 2 MDE: средняя выборка {gst_share_2:.2%} от Nmax")
'''

# Решение формана (круг 2): в cell-033 единственная замена «40%» → «39%» (gst_share_2 = 0.39454 → 39%)
OLD_033 = "против 40% при эффекте 2 MDE"
NEW_033 = "против 39% при эффекте 2 MDE"
RE_TXT_GST2 = re.compile(r"против (\d+)% при эффекте 2 MDE")

# INV-2: разбор stdout cell-032 (регулярки из specs/Q23.md; круг 2 — доля GST с двумя знаками)
RE_MIN = re.compile(r"минимум ширины (\d\.\d{2}) обычного интервала при выборке (\d+)% от Nmax")
RE_GST2 = re.compile(r"GST при 2 MDE: средняя выборка (\d+\.\d{2})% от Nmax")
SHARE_LO, SHARE_HI = 85, 120       # выборка минимума ∈ [85%, 120%] (Критерий приёмки 3)
RATIO_TOL = 0.01                   # |напечатанное − аналитическое| ≤ 0.01 (INV-2)

# Q-INV-B: белый список коммитов «Q23:» (specs/Q23.md, «Границы»)
WHITELIST = {NB, "tests/test_Q23.py", "tests/test_Q05.py", "tests/README.md", "specs/Q23.md",
             "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md"}
WHITELIST_RE = re.compile(r"^reports/[^/]*Q23[^/]*$")

# INV-5: сетевой блок как в B06c/Q22 (ядро не должно ходить в сеть)
NET_BLOCK_SRC = r'''
import socket as _s
_LOOP = ("127.0.0.1", "localhost", "::1")
_orig_connect = _s.socket.connect
def _connect(self, addr):
    host = addr[0] if isinstance(addr, tuple) else addr
    if isinstance(host, str) and host in _LOOP:
        return _orig_connect(self, addr)
    raise OSError("сеть заблокирована в тесте Q23")
def _connect_ex(self, addr):
    raise OSError("сеть заблокирована в тесте Q23")
_s.socket.connect = _connect
_s.socket.connect_ex = _connect_ex
'''
PID_RE = re.compile(r"/tmp/ipykernel_\d+/")


# ---------------------------------------------------------------- общие хелперы

def _git_bytes(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT, capture_output=True,
                          check=True, stdin=subprocess.DEVNULL).stdout


def _git(*args):
    return _git_bytes(*args).decode("utf-8")


def _find_base():
    rows = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H%x09%s").splitlines()]
    first = next(h for h, s in rows if s.startswith("Q23:"))
    return _git("rev-parse", first + "^").strip()


def _find_rev():
    env = os.environ.get("Q23_REV")
    if env:
        return _git("rev-parse", env).strip()
    for ln in _git("log", "--format=%H%x09%s", "--", "*.ipynb").splitlines():
        h, s = ln.split("\t", 1)
        if s.startswith("Q23:"):
            return h
    raise AssertionError("нет коммита «Q23:», меняющего *.ipynb")


BASE = _find_base()
REV = _find_rev()


def _nb(rev):
    return json.loads(_git_bytes("show", f"{rev}:{NB}").decode("utf-8"))


def _by_id(nb, cid):
    m = [c for c in nb["cells"] if c.get("id") == cid]
    assert len(m) == 1, f"ячейка {cid}: найдено {len(m)}"
    return m[0]


def _text(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _src(cell):
    return _text(cell.get("source"))


def _canon(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False)


def _stdout(cell):
    return "".join(_text(o.get("text")) for o in cell.get("outputs", [])
                   if o.get("output_type") == "stream" and o.get("name", "stdout") == "stdout")


def _norm(s):
    return PID_RE.sub("/tmp/ipykernel_<PID>/", s)


def _tokens(src):
    return [m.group(0) for m in numcheck.NUM_RE.finditer(src)]


def _analytic_min_ratio(alpha_primary=0.025):
    """Аналитический минимум отношения ширин mSPRT / обычный интервал (specs/Q23.md, «Математическая корректность»).

    r²/(z²V) = (1 + 1/u)·(ln(1+u) + 2 ln(1/α)) / z², u = τ²/V. Производная по u обращается в 0 при
    u − ln(1+u) = 2 ln(1/α); решение — brentq. z = norm.ppf(1 − α/2), α = ALPHA_PRIMARY = 0.025.
    Возвращает (u*, ratio*, ratio на сетке u — для проверки, что стационарная точка — минимум).
    """
    from scipy.optimize import brentq
    from scipy.stats import norm
    L = 2 * math.log(1 / alpha_primary)
    u_star = brentq(lambda u: u - math.log1p(u) - L, 1.0, 100.0)
    z = norm.ppf(1 - alpha_primary / 2)

    def ratio(u):
        return math.sqrt((1 + 1 / u) * (math.log1p(u) + L) / z ** 2)

    grid_min = min(ratio(10 ** k) for k in [i / 2000 for i in range(-4000, 6001)])  # u ∈ [0.01, 1000]
    return u_star, ratio(u_star), grid_min


# ---------------------------------------------------------------- INV-1: числа cell-033 подтверждены cell-032

def _unconfirmed_033(nb):
    cell32 = _by_id(nb, CELL_OBJ)
    return numcheck.unconfirmed(_tokens(_src(_by_id(nb, CELL_TXT))), [cell32], ("id", "pct"))


def test_inv_1_rev_cell_033_numbers_confirmed_by_cell_032_output():
    """INV-1 (Q-INV-C, крит. 2 и 4): каждое число cell-033 подтверждается выводом cell-032 по значению (id, pct),
    кроме «2.5» — источник ALPHA_PRIMARY (ожидаемое исключение спеки)."""
    nb = _nb(REV)
    unc = _unconfirmed_033(nb)
    print(f"\nREV={REV[:9]}: токены cell-033 = {_tokens(_src(_by_id(nb, CELL_TXT)))}; не подтверждены = {unc}")
    assert set(unc) <= {"2.5"}, f"не подтверждены выводом cell-032 (кроме 2.5): {sorted(set(unc) - {'2.5'})}"


def test_inv_1_rev_2_5_is_alpha_primary_source():
    """INV-1 (источник исключения «2.5»): в REV ALPHA = 0.05 и ALPHA_PRIMARY = ALPHA / 2 = 0.025."""
    src_all = "\n".join(_src(c) for c in _nb(REV)["cells"] if c.get("cell_type") == "code")
    assert "ALPHA = 0.05" in src_all and "ALPHA_PRIMARY = ALPHA / 2" in src_all


def test_inv_1_detector_base_unconfirmed_contains_1_46_and_40():
    """INV-1 (детектор на BASE): в родителе «1.46» и «40» не подтверждены выводом cell-032."""
    unc = _unconfirmed_033(_nb(BASE))
    print(f"\nBASE={BASE[:9]}: не подтверждены = {unc}")
    assert "1.46" in unc and "40" in unc, unc


def test_inv_1_detector_mutated_1_66_in_memory_fails():
    """INV-1 (детектор в памяти): «1.46» заменено на «1.66» в cell-033 REV — детектор обязан назвать «1.66»."""
    nb = _nb(REV)
    c = _by_id(nb, CELL_TXT)
    c["source"] = _src(c).replace("1.46", "1.66")
    unc = _unconfirmed_033(nb)
    print(f"\nмутация 1.46→1.66 в памяти: не подтверждены = {unc}")
    assert "1.66" in unc, unc


# ---------------------------------------------------------------- INV-2: stdout cell-032 — напечатанные значения

def _inv2_errors(nb):
    errs = []
    out = _stdout(_by_id(nb, CELL_OBJ))
    m1 = RE_MIN.search(out)
    m2 = RE_GST2.search(out)
    if not m1:
        errs.append(f"в stdout cell-032 нет строки «минимум ширины … при выборке …%»: {out!r}")
    if not m2:
        errs.append(f"в stdout cell-032 нет строки «GST при 2 MDE: средняя выборка …%»: {out!r}")
    if not m1:
        return errs
    ratio_printed = float(m1.group(1))
    share = int(m1.group(2))
    if not (SHARE_LO <= share <= SHARE_HI):
        errs.append(f"выборка минимума {share}% вне [{SHARE_LO}%, {SHARE_HI}%]")
    u_star, ratio_star, grid_min = _analytic_min_ratio()
    if abs(ratio_printed - ratio_star) > RATIO_TOL:
        errs.append(f"напечатанный минимум {ratio_printed} ≠ аналитический {ratio_star:.4f} (±{RATIO_TOL})")
    return errs


def test_inv_2_rev_stream_cell_032_printed_minimum_and_gst_share():
    """INV-2 (крит. 2 и 3): stdout cell-032 на REV содержит напечатанный минимум ширины (1.46 при 103%, ±0.01 от
    аналитического) и долю GST при 2 MDE."""
    nb = _nb(REV)
    out = _stdout(_by_id(nb, CELL_OBJ))
    print(f"\nREV stdout cell-032: {out!r}")
    u_star, ratio_star, grid_min = _analytic_min_ratio()
    print(f"аналитика: u* = {u_star:.4f}, ratio* = {ratio_star:.4f}, минимум по сетке u = {grid_min:.4f}")
    errs = _inv2_errors(nb)
    assert errs == [], errs


def test_inv_2_analytic_stationary_point_is_minimum():
    """INV-2 (проверка пересчёта): стационарная точка u − ln(1+u) = 2 ln 40 даёт минимум отношения по сетке u."""
    u_star, ratio_star, grid_min = _analytic_min_ratio()
    print(f"\nu* = {u_star:.6f}, ratio* = {ratio_star:.6f}, min по сетке = {grid_min:.6f}")
    assert abs(u_star - math.log1p(u_star) - 2 * math.log(40)) < 1e-9
    assert ratio_star <= grid_min + 1e-9 and abs(ratio_star - 1.463) <= RATIO_TOL, (ratio_star, grid_min)


def test_inv_2_detector_mutated_1_66_in_stream_fails():
    """INV-2 (детектор в памяти): «1.46» → «1.66» в stdout cell-032 — проверка обязана упасть."""
    nb = _nb(REV)
    c = _by_id(nb, CELL_OBJ)
    idx = next(i for i, o in enumerate(c["outputs"]) if o.get("output_type") == "stream"
               and o.get("name", "stdout") == "stdout" and "минимум ширины" in _text(o.get("text")))
    c["outputs"][idx]["text"] = _text(c["outputs"][idx]["text"]).replace("ширины 1.46", "ширины 1.66")
    errs = _inv2_errors(nb)
    print(f"\nмутация 1.46→1.66 в stream в памяти: ошибки = {errs}")
    assert errs and any("1.66" in e for e in errs), errs


def test_inv_2_detector_base_without_lines_fails():
    """INV-2 (детектор на BASE): в родителе строк минимума и GST при 2 MDE нет — проверка обязана упасть."""
    errs = _inv2_errors(_nb(BASE))
    print(f"\nBASE: ошибки = {errs}")
    assert errs, "на BASE проверка прошла, хотя строк нет"


# ---------------------------------------------------------------- INV-3: source cell-032 = BASE + вставка; остальное = BASE

def _inv3_errors(base, rev):
    errs = []
    for k in ("metadata", "nbformat", "nbformat_minor"):
        if base.get(k) != rev.get(k):
            errs.append(f"верхнеуровневое {k} различается")
    ids_b = [c.get("id") for c in base["cells"]]
    ids_r = [c.get("id") for c in rev["cells"]]
    if ids_b != ids_r:
        errs.append("списки id различаются или порядок другой")
    rb = {c.get("id"): c for c in base["cells"]}
    rr = {c.get("id"): c for c in rev["cells"]}
    for cid in ids_b:
        cb, cr = rb[cid], rr.get(cid)
        if cr is None:
            continue
        if cid == CELL_OBJ:
            diff = sorted(k for k in set(cb) | set(cr) if k not in ("source", "outputs") and cb.get(k) != cr.get(k))
            if diff:
                errs.append(f"{cid}: различаются ключи {diff} (разрешены только source, outputs)")
            if [o.get("output_type") for o in cb.get("outputs", [])] != \
               [o.get("output_type") for o in cr.get("outputs", [])]:
                errs.append(f"{cid}: состав типов outputs изменился: "
                            f"{[o.get('output_type') for o in cr.get('outputs', [])]}")
            for t in ("display_data", "execute_result"):
                ob = [o for o in cb.get("outputs", []) if o.get("output_type") == t]
                orr = [o for o in cr.get("outputs", []) if o.get("output_type") == t]
                if _canon(ob) != _canon(orr):
                    errs.append(f"{cid}: {t} ≠ BASE")
            if cb.get("execution_count") != cr.get("execution_count"):
                errs.append(f"{cid}: execution_count {cr.get('execution_count')} ≠ BASE {cb.get('execution_count')}")
        elif cid == CELL_TXT:
            # Круг 2: допускается только замена «против 40% при эффекте 2 MDE» → «против 39%…» (п. 3 + решение формана)
            if _canon({k: v for k, v in cb.items() if k != "source"}) != \
               _canon({k: v for k, v in cr.items() if k != "source"}):
                errs.append(f"{cid}: кроме source различаются ключи")
            if _src(cb).count(OLD_033) != 1:
                errs.append(f"BASE {cid}: нет единственного «{OLD_033}»")
            elif _src(cr) != _src(cb).replace(OLD_033, NEW_033, 1):
                errs.append(f"{cid}: source ≠ BASE с единственной заменой «40%» → «39%» (п. 3, решение формана)")
        elif _canon(cb) != _canon(cr):
            errs.append(f"{cid}: ≠ BASE (как json)")
    return errs


def test_inv_3_rev_source_cell_032_equals_base_plus_insert():
    """INV-3 (структурный, крит. 1): source cell-032 на REV = BASE с вставкой трёх строк из спеки после строки печати GST."""
    base_src = _src(_by_id(_nb(BASE), CELL_OBJ))
    assert base_src.count(ANCHOR) == 1, "якорь вставки не единственный в BASE"
    expected = base_src.replace(ANCHOR, ANCHOR + INSERT, 1)
    got = _src(_by_id(_nb(REV), CELL_OBJ))
    assert got == expected, "source cell-032 на REV отличается от BASE+вставка (diff ниже)\n" + \
        "\n".join(difflib.unified_diff(expected.splitlines(), got.splitlines(), "expected", "rev", lineterm=""))


def test_inv_3_rev_other_cells_and_cell_032_display_execute_equal_base():
    """INV-3 (структурный, крит. 1 и 5; Q-INV-D): на REV все ячейки кроме cell-032 равны BASE как json; в cell-032
    display_data и execute_result равны BASE, execution_count прежний, состав типов outputs прежний."""
    errs = _inv3_errors(_nb(BASE), _nb(REV))
    print(f"\nINV-3 на REV, ошибки: {errs}")
    assert errs == [], errs


def test_inv_3_detector_mutated_png_in_memory_fails():
    """INV-3 (детектор в памяти): PNG-строка display_data cell-032 в копии REV изменена — проверка обязана упасть."""
    rev = copy.deepcopy(_nb(REV))
    c = _by_id(rev, CELL_OBJ)
    dd = next(o for o in c["outputs"] if o.get("output_type") == "display_data")
    dd["data"]["image/png"] = "AAAA" + dd["data"]["image/png"][4:]
    errs = _inv3_errors(_nb(BASE), rev)
    print(f"\nмутация PNG в памяти: ошибки = {errs}")
    assert any(CELL_OBJ in e and "display_data" in e for e in errs), errs


def test_inv_3_detector_base_source_fails():
    """INV-3 (детектор на BASE): на родителе source cell-032 не равен BASE+вставка."""
    base_src = _src(_by_id(_nb(BASE), CELL_OBJ))
    assert base_src != base_src.replace(ANCHOR, ANCHOR + INSERT, 1)


def test_inv_3_detector_base_cell_033_differs_from_expected_39():
    """INV-3 (детектор на BASE, круг 2): на родителе cell-033 ещё «против 40%» — ожидаемый текст «против 39%» не совпадает,
    то есть проверка rev_other_cells действительно видит правку."""
    base_033 = _src(_by_id(_nb(BASE), CELL_TXT))
    assert base_033.count(OLD_033) == 1
    assert base_033 != base_033.replace(OLD_033, NEW_033, 1)
    errs = _inv3_errors(_nb(BASE), _nb(BASE))          # BASE против себя: cell-033 обязана дать ошибку
    assert any(CELL_TXT in e for e in errs), errs


# ---------------------------------------------------------------- INV-4: LATER_EDITS в test_Q05 и его A-INV-3

def _load_q05():
    spec = importlib.util.spec_from_file_location("test_Q05_for_q23", TESTS / "test_Q05.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _run_q05_a_inv_3(extra_env=None):
    env = dict(os.environ)
    env.pop("Q05_LATER_FROM", None)
    env.update(extra_env or {})
    return subprocess.run(
        [sys.executable, "-m", "pytest", "tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source",
         "-q", "-p", "no:cacheprovider"],
        cwd=str(ROOT), env=env, capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=600)


def test_inv_4_later_edits_maps_cell_032_and_cell_033_to_q23():
    """INV-4 (структурный, крит. 7; круг 2): test_Q05.LATER_EDITS содержит cell-032 → 'Q23' и cell-033 → 'Q23'
    (cell-033 менялась: «40%» → «39%» по решению формана)."""
    mod = _load_q05()
    print(f"\nLATER_EDITS = {mod.LATER_EDITS}")
    assert mod.LATER_EDITS.get("cell-032") == "Q23"
    assert mod.LATER_EDITS.get("cell-033") == "Q23"


def test_inv_4_a_inv_3_green_on_head():
    """INV-4 (крит. 7): A-INV-3 test_Q05 на HEAD (Q05_LATER_FROM по умолчанию) зелёный."""
    r = _run_q05_a_inv_3()
    print("\n" + r.stdout[-1500:] + r.stderr[-500:])
    assert r.returncode == 0, "A-INV-3 на HEAD красный"


def test_inv_4_a_inv_3_red_naming_cell_032_when_later_from_base():
    """INV-4 (детектор): при Q05_LATER_FROM=BASE запись Q23 не применяется — A-INV-3 красный и называет cell-032."""
    r = _run_q05_a_inv_3({"Q05_LATER_FROM": BASE})
    out = r.stdout + r.stderr
    print("\n" + out[-1500:])
    assert r.returncode != 0, "при Q05_LATER_FROM=BASE A-INV-3 зелёный — детектор не работает"
    assert "cell-032" in out, "красный A-INV-3 не назвал cell-032"


# ---------------------------------------------------------------- Q-INV-B: белый список коммитов «Q23:» (не slow)

def test_q_inv_b_q23_commits_touch_only_whitelisted_files():
    """Q-INV-B (белый список спеки): каждый коммит «Q23:» меняет только файлы белого списка."""
    errs = []
    n = 0
    for ln in _git("log", "--format=%H%x09%s").splitlines():
        h, s = ln.split("\t", 1)
        if not s.startswith("Q23:"):
            continue
        n += 1
        for f in [x for x in _git("show", "--name-only", "--format=", h).splitlines() if x]:
            if f not in WHITELIST and not WHITELIST_RE.match(f):
                errs.append(f"{h[:9]}: {f}")
    print(f"\nкоммиты Q23: {n}; вне белого списка: {errs}")
    assert n >= 1
    assert errs == [], errs


# ---------------------------------------------------------------- INV-5: сверка доли GST с текстом (двойное округление)

PROBE_ID = "q23-probe-gst2"
PROBE_SRC = "print(repr(gst_share_2))\n"   # служебная ячейка ТОЛЬКО в копии префикса в памяти, не в ноутбуке


def _share_errors(gst2_fraction, text033):
    """Круг 2 (решение формана): round(100·gst_share_2) обязан равняться целому «против N%» в cell-033.
    Двойное округление (39.45 → 39.5 → 40) даёт «40» при значении 0.39454 → ошибка."""
    m = RE_TXT_GST2.search(text033)
    if not m:
        return ["в cell-033 нет «против N% при эффекте 2 MDE»"]
    k, r = int(m.group(1)), round(100 * gst2_fraction)
    return [] if r == k else [f"round(100·gst_share_2) = {r} ≠ {k} в тексте cell-033 (двойное округление?)"]


def test_inv_5_fast_share_text_matches_saved_stream_and_detector_39_to_40():
    """INV-5 (быстрая часть круга 2): доля GST из сохранённого stream (два знака) по округлению даёт «39» в cell-033;
    в памяти «39» → «40» проверка обязана упасть."""
    nb = _nb(REV)
    m = RE_GST2.search(_stdout(_by_id(nb, CELL_OBJ)))
    assert m, "нет строки «GST при 2 MDE: средняя выборка …%» в stream cell-032"
    frac = float(m.group(1)) / 100
    txt = _src(_by_id(nb, CELL_TXT))
    print(f"\nсохранённое: {m.group(1)}% → round = {round(100 * frac)}; текст cell-033: {RE_TXT_GST2.search(txt).group(0)}")
    assert _share_errors(frac, txt) == []
    mutated = txt.replace(NEW_033, "против 40% при эффекте 2 MDE")
    errs = _share_errors(frac, mutated)
    print(f"мутация 39→40 в памяти: ошибки = {errs}")
    assert errs, "детектор двойного округления не сработал на «40»"


@pytest.mark.slow
def test_inv_5_slow_prefix_to_cell_032_executes_and_stream_equals_saved(tmp_path):
    """INV-5 (slow, исполняемость; круг 2): префикс П4 до cell-032 включительно исполняется nbclient ядром из .venv-tests
    без ошибок; stdout cell-032 прогона равен сохранённому на REV (пути ipykernel нормализованы). Служебная ячейка
    `print(repr(gst_share_2))` добавлена только в память (после cell-032); её значение: round(100·gst_share_2) обязан
    равняться целому «против N%» в cell-033 REV; в памяти «39» → «40» — проверка обязана упасть."""
    assert ".venv-tests" in sys.executable, f"тест должен идти из .venv-tests: {sys.executable}"
    saved_nb = _nb(REV)
    idx = next(i for i, c in enumerate(saved_nb["cells"]) if c.get("id") == CELL_OBJ)
    prefix = copy.deepcopy(saved_nb)
    probe = {"cell_type": "code", "id": PROBE_ID, "metadata": {}, "execution_count": None,
             "outputs": [], "source": PROBE_SRC}
    prefix["cells"] = prefix["cells"][: idx + 1] + [probe]

    work = tmp_path / "p4"
    shutil.copytree(ROOT / P4_DIR, work, ignore=shutil.ignore_patterns("*.ipynb"))
    netdir = tmp_path / "netblock"
    netdir.mkdir()
    (netdir / "sitecustomize.py").write_text(NET_BLOCK_SRC, encoding="utf-8")
    path = os.path.dirname(sys.executable) + os.pathsep + os.environ.get("PATH", "")

    # backend=None: MPLBACKEND не задан (как B06c/Q22)
    import nbformat
    prefix = nbformat.reads(json.dumps(prefix, ensure_ascii=False), as_version=4)
    run = execute_notebook(prefix, cwd=work, backend=None, cell_timeout=900, total_timeout=2400,
                           extra_env={"PYTHONPATH": str(netdir), "PATH": path})
    errs = [c.get("id") for c in run.cells if c.get("cell_type") == "code"
            for o in c.get("outputs", []) if o.get("output_type") == "error"]
    got = _norm(_stdout(_by_id(run, CELL_OBJ)))
    saved = _norm(_stdout(_by_id(saved_nb, CELL_OBJ)))
    probe_out = _stdout(_by_id(run, PROBE_ID)).strip()
    print(f"\nпрефикс: {len(prefix['cells'])} ячеек; ячейки с ошибками: {errs}\n"
          f"stdout прогона: {got!r}\nstdout сохранённый: {saved!r}\n"
          f"gst_share_2 (repr, прогон) = {probe_out}")
    assert not errs, f"ячейки с ошибками: {errs}"
    assert got == saved, "stream cell-032 прогона ≠ сохранённому"
    assert probe_out, "служебная ячейка не вывела gst_share_2"
    frac = float(probe_out)
    txt = _src(_by_id(saved_nb, CELL_TXT))
    print(f"round(100·gst_share_2) = {round(100 * frac)}; текст cell-033: {RE_TXT_GST2.search(txt).group(0)}")
    assert _share_errors(frac, txt) == [], _share_errors(frac, txt)
    errs_mut = _share_errors(frac, txt.replace(NEW_033, "против 40% при эффекте 2 MDE"))
    print(f"мутация 39→40 в памяти: ошибки = {errs_mut}")
    assert errs_mut, "детектор двойного округления не сработал на «40» в прогоне"
