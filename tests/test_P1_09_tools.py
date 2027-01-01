"""P1-09-1: типизированный блок P1-09 в tools.py — `effect_estimate`, копии `sample_size`/`format_number`,
`RatioStats`/`ratio_delta_stats`; эквивалентность легаси-функциям и ошибки контракта (§4.7.1–4.7.3).

Канонические счётчики — реестр сборки `.course-tools/work/p109/w1/numbers.json` (при отсутствии
строится в tmp). Случайные входы — `random.Random(5101)`; сравнение — `math.isclose(abs_tol=1e-12)`.
"""
import json
import math
import random
import sys
from statistics import NormalDist
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from practice_kit import build as B      # noqa: E402
from practice_kit import tools as T      # noqa: E402

KIT = ROOT / "practice-kit"
CASE = "p1-clt-delta-ecom"
TOL = 1e-12


def _close(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return bool(a) == bool(b)
    if isinstance(a, (tuple, list)):
        return len(a) == len(b) and all(_close(x, y) for x, y in zip(a, b))
    if a is None or b is None:
        return a is b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(float(a), float(b), rel_tol=0.0, abs_tol=TOL)
    return a == b


@pytest.fixture(scope="module")
def reg(tmp_path_factory):
    path = ROOT / ".course-tools" / "work" / "p109" / "w1" / "numbers.json"
    if path.is_file():
        rows = json.loads(path.read_text(encoding="utf-8"))
    else:
        out = tmp_path_factory.mktemp("p1_09_tools") / "kit"
        B.build(CASE, out=out, reviewer="tests/test_P1_09_tools.py")
        rows = json.loads((out / "numbers.json").read_text(encoding="utf-8"))
    return {r["key"]: r["value"] for r in rows}


def _share_group(x, n):
    return [1.0] * x + [0.0] * (n - x)


def test_effect_estimate_matches_legacy(reg):
    alpha = reg["alpha"]
    n_a, n_b = int(reg["n_a"]), int(reg["n_b"])
    x_a, x_b = round(reg["conv_a"] * n_a), round(reg["conv_b"] * n_b)
    a, b = _share_group(x_a, n_a), _share_group(x_b, n_b)
    got = T.effect_estimate(a, b, alpha=alpha)
    leg = T.z_test_props(x_a, n_a, x_b, n_b, alpha)
    for ok, lk in (("estimate_a", "p_a"), ("estimate_b", "p_b"), ("effect", "effect"),
                   ("relative", "relative"), ("se", "se"), ("z", "z"), ("p_value", "p_value")):
        assert _close(got[ok], leg[lk]), (ok, got[ok], leg[lk])
    assert _close(got["ci"], leg["ci"])
    assert _close(got["se_null"], T._diff_props(x_a, n_a, x_b, n_b)[3])

    g_a, g_b = round(reg["reg_a"] * n_a), round(reg["reg_b"] * n_b)
    ga, gb = _share_group(g_a, n_a), _share_group(g_b, n_b)
    margin = reg["reg_margin_abs"]
    got = T.effect_estimate(ga, gb, test="non-inferiority", alternative="greater", margin=margin, alpha=alpha)
    leg = T.ni_test(g_a, n_a, g_b, n_b, margin, alpha)
    for ok, lk in (("p_harm", "p_harm"), ("bound", "upper"), ("p_ni", "p_ni"), ("se", "se"), ("effect", "effect")):
        assert _close(got[ok], leg[lk]), (ok, got[ok], leg[lk])
    assert bool(got["proven"]) == bool(leg["proven"])

    rng = random.Random(5101)
    for _ in range(200):
        na, nb = rng.randint(2, 2000), rng.randint(2, 2000)
        xa = round(rng.uniform(0.001, 0.6) * na)
        xb = round(rng.uniform(0.001, 0.6) * nb)
        if xa == 0 or xb == 0:
            continue           # estimate_a == 0 → relative ZeroDivisionError и в легаси, и в effect_estimate
        aa, bb = _share_group(xa, na), _share_group(xb, nb)
        got = T.effect_estimate(aa, bb, alpha=alpha)
        leg = T.z_test_props(xa, na, xb, nb, alpha)
        for ok, lk in (("estimate_a", "p_a"), ("estimate_b", "p_b"), ("effect", "effect"),
                       ("relative", "relative"), ("se", "se"), ("z", "z"), ("p_value", "p_value")):
            assert _close(got[ok], leg[lk]), (ok, got[ok], leg[lk])
        assert _close(got["ci"], leg["ci"])
        margin = rng.uniform(0.01, 0.05)
        got = T.effect_estimate(aa, bb, test="non-inferiority", alternative="greater", margin=margin, alpha=alpha)
        leg = T.ni_test(xa, na, xb, nb, margin, alpha)
        for ok, lk in (("p_harm", "p_harm"), ("bound", "upper"), ("p_ni", "p_ni"), ("se", "se"), ("effect", "effect")):
            assert _close(got[ok], leg[lk]), (ok, got[ok], leg[lk])
        assert bool(got["proven"]) == bool(leg["proven"])

    for _ in range(200):
        na, nb = rng.randint(5, 300), rng.randint(5, 300)
        xa = [rng.uniform(0.0, 10.0) for _ in range(na)]
        ya = [float(rng.choice((1, 2, 3))) for _ in range(na)]
        xb = [rng.uniform(0.0, 10.0) for _ in range(nb)]
        yb = [float(rng.choice((1, 2, 3))) for _ in range(nb)]
        ra, va = T.var_ratio_delta(xa, ya)
        rb, vb = T.var_ratio_delta(xb, yb)
        got = T.effect_estimate((xa, ya), (xb, yb), metric="ratio", alpha=alpha)
        # оракул легаси-формулы ratio_effect (удалена из tools.py в P1-09-2): та же нормальная
        # аппроксимация, те же операции — effect = r_B − r_A, SE = sqrt(var_a + var_b)
        _eff = rb - ra
        _se = math.sqrt(va + vb)
        _z = _eff / _se
        _zc = NormalDist().inv_cdf(1.0 - alpha / 2.0)
        leg = {"r_a": ra, "r_b": rb, "effect": _eff, "relative": _eff / ra, "se": _se, "z": _z,
               "ci": (_eff - _zc * _se, _eff + _zc * _se),
               "p_value": math.erfc(abs(_z) / math.sqrt(2.0))}
        for ok, lk in (("estimate_a", "r_a"), ("estimate_b", "r_b"), ("effect", "effect"),
                       ("relative", "relative"), ("se", "se"), ("z", "z"), ("p_value", "p_value")):
            assert _close(got[ok], leg[lk]), (ok, got[ok], leg[lk])
        assert _close(got["ci"], leg["ci"])


def _legacy_head_ns():
    src = (KIT / "kit" / "tools.py").read_text(encoding="utf-8")
    head = src[:src.index(B.TOOLS_P1_05_MARKER)]
    ns = {}
    exec(head, ns)
    return ns


def test_format_number_block_matches_v1():
    ns = _legacy_head_ns()
    v1 = ns["format_number"]

    def old(value, fmt):
        if fmt.startswith("rub"):
            return f"{float(value):,.{int(fmt[3:])}f}".replace(",", " ") + " ₽"
        return v1(value, fmt)

    values = [0, 0.0004, 0.0499, 0.5, 1, 12.3456, 1234567.891, -3.2]
    fmts = ["int", "f0", "f2", "f4", "p2", "p3", "pp1", "pp2", "pct1", "rub0"]
    for value in values:
        for fmt in fmts:
            assert T.format_number(value, fmt) == old(value, fmt), (value, fmt)
    for value in values:
        pair = (value, value + 0.1)
        for fmt in ["ci:f2", "ci:pp2", "ci:pct1"]:
            assert T.format_number(pair, fmt) == old(pair, fmt), (pair, fmt)
    for value in ("rollout", "hold"):
        assert T.format_number(value, "decision") == old(value, "decision")
    for value in ("rollout", "hold", "просто строка"):
        assert T.format_number(value, "str") == old(value, "str")


def test_sample_size_block_matches_v1():
    ns = _legacy_head_ns()
    v1 = ns["sample_size"]
    rng = random.Random(5101)
    for _ in range(100):
        p_base = rng.uniform(0.01, 0.4)
        mde = rng.uniform(0.005, 0.3)
        share_b = rng.uniform(0.1, 0.9)
        alpha = rng.choice((0.01, 0.05, 0.1))
        power = rng.uniform(0.5, 0.95)
        assert T.sample_size(p_base, mde, share_b, alpha, power) == v1(p_base, mde, share_b, alpha, power)
    for args in ((0.2, 0.0, 0.5, 0.05, 0.8), (0.2, 0.01, 1.5, 0.05, 0.8), (0.2, 0.01, 0.5, 0.0, 0.8)):
        with pytest.raises(ValueError):
            T.sample_size(*args)


def test_ratio_delta_stats_consistent():
    rng = random.Random(5101)
    for _ in range(100):
        n = rng.randint(2, 100)
        x = [rng.uniform(0.0, 10.0) for _ in range(n)]
        y = [float(rng.choice((1, 2, 3))) for _ in range(n)]
        r, var = T.var_ratio_delta(x, y)
        st = T.ratio_delta_stats(x, y)
        assert st.r == r and st.var == var
        assert st.n == n
        assert isinstance(st, T.RatioStats)


def test_effect_estimate_errors():
    with pytest.raises(ValueError):
        T.effect_estimate([], [1, 0])                      # пустая группа
    with pytest.raises(ValueError):
        T.effect_estimate([0, 2], [1, 0])                  # значение доли вне {0, 1}
    with pytest.raises(ValueError):
        T.effect_estimate(([1.0, 2.0], [1.0]), ([1.0, 2.0], [1.0, 2.0]), metric="ratio")   # длины пар
    with pytest.raises(ValueError):
        T.effect_estimate(([1.0], [1.0]), ([1.0, 2.0], [1.0, 2.0]), metric="ratio")      # < 2
    with pytest.raises(ValueError):
        T.effect_estimate(([1.0, 2.0], [0.0, 0.0]), ([1.0, 2.0], [1.0, 2.0]), metric="ratio")  # среднее знам. = 0
    with pytest.raises(ValueError):
        T.effect_estimate([1, 0], [1, 0], alpha=0.0)
    with pytest.raises(ValueError):
        T.effect_estimate([1, 0], [1, 0], metric="median")
    with pytest.raises(ValueError):
        T.effect_estimate([1, 0], [1, 0], alternative="up")
    with pytest.raises(ValueError):
        T.effect_estimate([1, 0], [1, 0], test="equivalence")
    with pytest.raises(ValueError):
        T.effect_estimate([1, 0], [1, 0], test="non-inferiority", alternative="greater")   # margin None
    with pytest.raises(ValueError):
        T.effect_estimate([1, 0], [1, 0], test="non-inferiority", margin=0.01)            # two-sided нельзя
    with pytest.raises(ZeroDivisionError):
        T.effect_estimate([0, 0, 0], [1, 0, 0])                                            # estimate_a == 0
