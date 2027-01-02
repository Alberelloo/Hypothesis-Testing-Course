"""PF-2-3: статистические инварианты П2 S1–S8 (P2-01 §8.2) на канонической сборке.

Все числа — из канонической сборки (`data/truth.json`, `numbers.json`), независимая перепроверка
формул — stdlib (`math`, `statistics.NormalDist`), без повтора кода инструментов.
"""
import json
import math
import sys
from pathlib import Path
from statistics import NormalDist

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from practice_kit import build as B      # noqa: E402
from practice_kit import tools as T      # noqa: E402
import p2_02_baseline as BASE            # noqa: E402

CASE = "p2-checkout-ecom"
N = NormalDist()


@pytest.fixture(scope="module")
def kit(tmp_path_factory):
    out = tmp_path_factory.mktemp("p2_stats") / "kit"
    B.build(CASE, out=out, reviewer="tests/test_P2_stats.py")
    load = lambda name: json.loads((out / name).read_text(encoding="utf-8"))   # noqa: E731
    return {"out": out, "numbers": {r["key"]: r["value"] for r in load("numbers.json")},
            "truth": load("data/truth.json"), "nb": load("practice.ipynb"), "plan": load("data/plan.json")}


def _close(a, b, tol=1e-9):
    return math.isclose(float(a), float(b), rel_tol=0.0, abs_tol=tol)


def test_s1_z_test_props(kit):
    """S1: z = Δ̂/SE₀, SE₀ pooled; интервал по SE₁ без объединения; p = erfc(|z|/√2)."""
    o, num = kit["truth"]["observed"], kit["numbers"]
    n_a, n_b, x_a, x_b = o["n_a"], o["n_b"], o["x_a"], o["x_b"]
    alpha = num["alpha"]
    p_a, p_b = x_a / n_a, x_b / n_b
    pooled = (x_a + x_b) / (n_a + n_b)
    se0 = math.sqrt(pooled * (1 - pooled) * (1 / n_a + 1 / n_b))
    se1 = math.sqrt(p_a * (1 - p_a) / n_a + p_b * (1 - p_b) / n_b)
    effect = p_b - p_a
    z = effect / se0
    zc = N.inv_cdf(1 - alpha / 2)
    assert _close(o["p_a"], p_a) and _close(o["p_b"], p_b) and _close(o["effect_primary"], effect)
    assert _close(o["se_primary"], se1) and _close(o["z_primary"], z)
    assert _close(o["p_primary"], math.erfc(abs(z) / math.sqrt(2)))
    assert _close(o["ci_primary"][0], effect - zc * se1) and _close(o["ci_primary"][1], effect + zc * se1)
    assert _close(num["ci_primary_lo"], o["ci_primary"][0]) and _close(num["ci_primary_hi"], o["ci_primary"][1])
    # то же через инструмент
    r = T.z_test_props(x_a, n_a, x_b, n_b, alpha)
    assert _close(r["effect"], o["effect_primary"]) and _close(r["se"], o["se_primary"])
    assert _close(r["z"], o["z_primary"]) and _close(r["p_value"], o["p_primary"])


def test_s2_non_inferiority(kit):
    """S2: U = Δ̂ + z_{1−α}·SE₁ ≤ δ ⇔ proven; p_ni = 1 − Φ((δ − Δ̂)/SE₁); вред — отдельный
    односторонний z-тест с SE₀ (pooled), поэтому p_guard_one_sided ≠ ni p."""
    o, num = kit["truth"]["observed"], kit["numbers"]
    n_a, n_b, g_a, g_b = o["n_a"], o["n_b"], o["g_a"], o["g_b"]
    alpha, margin = num["alpha"], num["ni_margin"]
    p_a_g, p_b_g = g_a / n_a, g_b / n_b
    effect = p_b_g - p_a_g
    se1 = math.sqrt(p_a_g * (1 - p_a_g) / n_a + p_b_g * (1 - p_b_g) / n_b)
    upper = effect + N.inv_cdf(1 - alpha) * se1
    assert _close(o["effect_guard"], effect) and _close(o["se_guard"], se1)
    assert _close(o["ni_upper"], upper)
    assert o["ni_proven"] is bool(upper <= margin) and o["ni_proven"] is False
    p_ni = 1 - N.cdf((margin - effect) / se1)
    assert _close(o["ni_p"], p_ni, 1e-7)
    # вред: отдельный односторонний z-тест с pooled SE₀
    pooled = (g_a + g_b) / (n_a + n_b)
    se0 = math.sqrt(pooled * (1 - pooled) * (1 / n_a + 1 / n_b))
    p_harm = 0.5 * math.erfc((effect / se0) / math.sqrt(2))
    assert _close(o["p_guard_one_sided"], p_harm)
    assert abs(o["p_guard_one_sided"] - o["ni_p"]) > 1e-3
    r = T.ni_test(g_a, n_a, g_b, n_b, margin, alpha)
    assert _close(r["upper"], upper) and _close(r["p_ni"], p_ni, 1e-7) and r["proven"] is False
    assert not _close(r["p_harm"], o["p_guard_one_sided"])


def test_s3_srm(kit):
    """S3: χ² = Σ (O−E)²/E, 1 d.f., p = erfc(√(χ²/2)); E — из сплита плана (share_b)."""
    o, num = kit["truth"]["observed"], kit["numbers"]
    n_a, n_b = o["n_a"], o["n_b"]
    n_tot = n_a + n_b
    share_b = num["share_b"]
    e_b = n_tot * share_b
    e_a = n_tot * (1 - share_b)
    chi2 = (n_a - e_a) ** 2 / e_a + (n_b - e_b) ** 2 / e_b
    p = math.erfc(math.sqrt(chi2 / 2))
    assert _close(num["srm_chi2"], chi2) and _close(o["srm_pvalue"], p)
    assert _close(num["srm_pvalue"], p)
    assert num["srm_pvalue"] >= num["srm_threshold"]
    assert _close(o["share_b_hat"], n_b / n_tot)


def test_s4_mde_at_actual_volume(kit):
    """S4: MDE = (z_{1−α/2} + z_{1−β})·sqrt(p̄(1−p̄)(1/n_A+1/n_B)); при n·p ≥ 5; вердикт по плану."""
    o, num = kit["truth"]["observed"], kit["numbers"]
    p_pool = (o["x_a"] + o["x_b"]) / (o["n_a"] + o["n_b"])
    mde = (N.inv_cdf(1 - num["alpha"] / 2) + N.inv_cdf(num["power"])) * math.sqrt(
        p_pool * (1 - p_pool) * (1 / o["n_a"] + 1 / o["n_b"]))
    assert _close(num["mde_share_abs"], mde)
    assert _close(num["mde_vs_plan"], mde / num["mde_abs"], 1e-6)
    assert num["volume_verdict"] == ("хватает" if mde <= num["mde_abs"] else "не хватает")
    assert num["np_min"] == pytest.approx(
        min(o["n_a"] * p_pool, o["n_a"] * (1 - p_pool), o["n_b"] * p_pool, o["n_b"] * (1 - p_pool)), abs=0.51)
    assert num["np_min"] >= 5
    # S4-обращение: sample_size на плановых входах даёт объём того же порядка (не больше 5e-4 отн.)
    assert T.sample_size(num["p_base"], num["mde_abs"], num["share_b"], num["alpha"], num["power"]) == num["n_plan"]


def test_s5_holm_m1(kit):
    """S5: при m = 1 поправка Холма тривиальна: p_adj = min(1, p·m) = p; семейство — только вторичные."""
    o, num = kit["truth"]["observed"], kit["numbers"]
    assert num["family_size"] == 1
    assert _close(num["p_secondary_holm"], min(1.0, o["p_secondary"] * num["family_size"]))
    assert _close(num["p_secondary_holm"], num["p_secondary"])


def test_s6_decision_rule(kit):
    """S6: rollout ⇔ p_primary < α ∧ ci_lo > 0 ∧ proven; иначе hold."""
    o, num = kit["truth"]["observed"], kit["numbers"]
    rollout = num["p_primary"] < num["alpha"] and num["ci_primary_lo"] > 0 and o["ni_proven"]
    assert num["decision"] == ("rollout" if rollout else "hold")
    assert num["decision"] == "hold"
    assert kit["truth"]["verdict"]["decision"] == num["decision"]
    assert kit["truth"]["verdict"]["primary_significant"] is (num["p_primary"] < num["alpha"])
    assert kit["truth"]["verdict"]["ni_proven"] is bool(o["ni_proven"])


def test_s7_aov_by_buyers(kit):
    """S7: средний чек — по покупателям (не по orders.csv): n = x_a+x_b для AOV; SE Уэлча с ddof=1."""
    o, num = kit["truth"]["observed"], kit["numbers"]
    assert _close(num["aov_a"], o["aov_a"]) and _close(num["aov_b"], o["aov_b"])
    assert _close(num["effect_secondary"], num["aov_b"] - num["aov_a"])
    assert _close(num["se_secondary"], o["se_secondary"])
    assert _close(num["relative_secondary"], num["effect_secondary"] / num["aov_a"], 1e-8)
    # SE = sqrt(s_A²/n_A + s_B²/n_B): по определению положительна и много меньше средней
    assert num["se_secondary"] > 0 and num["se_secondary"] < num["aov_a"]
    # интервал среднего чека накрывает ноль
    assert num["ci_secondary"][0] < 0 < num["ci_secondary"][1]


def test_s8_daily_effect(kit):
    """S8: накопленный эффект по дням назначения; последняя точка = оценке K1; дни > 0 — из таблицы."""
    o, num = kit["truth"]["observed"], kit["numbers"]
    assert _close(num["effect_primary_daily"], num["effect_primary"] * kit["plan"]["users_per_day"], 1e-6)
    assert _close(o["effect_primary_daily"], num["effect_primary_daily"], 1e-6)
    assert num["days_positive"] == num["days_window"] == 14
    assert num["table_rows"] == 3
    # дневная величина — эффект × пользователей в день; это не оценка p-value и не решение
    assert num["decision"] == "hold"
