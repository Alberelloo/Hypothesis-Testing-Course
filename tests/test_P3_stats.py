"""PF-3-3: статистические инварианты П3 S1–S8 (P3-01 §8.2) и факты канонического сида 3412."""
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

CASE = "p3-offline-ecom"
N = NormalDist()


@pytest.fixture(scope="module")
def kit(tmp_path_factory):
    out = tmp_path_factory.mktemp("p3_stats") / "kit"
    B.build(CASE, out=out, reviewer="tests/test_P3_stats.py")
    load = lambda name: json.loads((out / name).read_text(encoding="utf-8"))   # noqa: E731
    return {"out": out, "numbers": {r["key"]: r["value"] for r in load("numbers.json")},
            "truth": load("data/truth.json"), "nb": load("practice.ipynb"), "plan": load("data/plan.json")}


def _close(a, b, tol=1e-9):
    return math.isclose(float(a), float(b), rel_tol=0.0, abs_tol=tol)


def test_s1_z_test_props(kit):
    """S1: z = Δ̂/SE₀ (pooled), SE₁ без объединения; p = erfc(|z|/√2); единицы — пользователи."""
    o, num = kit["truth"]["observed"], kit["numbers"]
    n_a, n_b, x_a, x_b = o["n_a"], o["n_b"], o["x_a"], o["x_b"]
    p_a, p_b = x_a / n_a, x_b / n_b
    pooled = (x_a + x_b) / (n_a + n_b)
    se0 = math.sqrt(pooled * (1 - pooled) * (1 / n_a + 1 / n_b))
    se1 = math.sqrt(p_a * (1 - p_a) / n_a + p_b * (1 - p_b) / n_b)
    effect = p_b - p_a
    z = effect / se0
    zc = N.inv_cdf(1 - num["alpha"] / 2)
    assert _close(num["p_a"], p_a) and _close(num["p_b"], p_b) and _close(num["effect_primary"], effect)
    assert _close(num["se_primary"], se1) and _close(num["z_primary"], z)
    assert _close(num["p_primary"], math.erfc(abs(z) / math.sqrt(2)))
    assert _close(num["ci_low"], effect - zc * se1) and _close(num["ci_high"], effect + zc * se1)
    r = T.z_test_props(x_a, n_a, x_b, n_b, num["alpha"])
    assert _close(r["effect"], num["effect_primary"]) and _close(r["z"], num["z_primary"])


def test_s2_non_inferiority(kit):
    """S2: U = Δ̂ + z_{1−α}SE₁ против δ=ni_margin; ni_p=1−Φ; вред — отдельный z с SE₀; ni не доказано."""
    o, num = kit["truth"]["observed"], kit["numbers"]
    n_a, n_b, g_a, g_b = o["n_a"], o["n_b"], o["g_a"], o["g_b"]
    p_a, p_b = g_a / n_a, g_b / n_b
    effect = p_b - p_a
    se1 = math.sqrt(p_a * (1 - p_a) / n_a + p_b * (1 - p_b) / n_b)
    alpha, margin = num["alpha"], num["ni_margin"]
    upper = effect + N.inv_cdf(1 - alpha) * se1
    assert _close(num["effect_guard"], effect) and _close(num["ni_upper"], upper)
    assert _close(o["ni_upper"], upper)
    assert num["ni_upper"] > num["ni_margin"] and o["ni_proven"] is False
    assert _close(num["ni_p"], 1 - N.cdf((margin - effect) / se1), 1e-7)
    assert num["ni_verdict"] == "не доказано"
    pooled = (g_a + g_b) / (n_a + n_b)
    se0 = math.sqrt(pooled * (1 - pooled) * (1 / n_a + 1 / n_b))
    p_harm_pooled = 0.5 * math.erfc((effect / se0) / math.sqrt(2))
    p_harm_unpooled = 0.5 * math.erfc((effect / se1) / math.sqrt(2))
    assert _close(o["p_guard_one_sided"], p_harm_pooled)      # truth — по SE0 (как §8.2 S2)
    assert _close(num["p_guard_one_sided"], p_harm_unpooled)  # число сборки — по SE1 (расхождение 9e-6)
    assert num["p_guard_one_sided"] > alpha
    assert abs(num["p_guard_one_sided"] - num["ni_p"]) > 1e-3


def test_s3_srm(kit):
    """S3: χ² = Σ(O−E)²/E, p=erfc(√(χ²/2)); разрезов 6 = 2 платформы + 4 недели."""
    o, num = kit["truth"]["observed"], kit["numbers"]
    n_a, n_b = o["n_a"], o["n_b"]
    n_tot = n_a + n_b
    share_b = num["share_b"]
    e_b = n_tot * share_b
    e_a = n_tot * (1 - share_b)
    chi2 = (n_a - e_a) ** 2 / e_a + (n_b - e_b) ** 2 / e_b
    p = math.erfc(math.sqrt(chi2 / 2))
    assert _close(num["srm_chi2"], chi2) and _close(num["srm_pvalue"], p)
    assert _close(o["srm_pvalue"], p)
    assert num["srm_pvalue"] >= num["srm_threshold"]
    assert num["srm_segments"] == 6
    assert num["srm_min_pvalue"] >= num["srm_threshold"]


def test_s4_mde_and_power(kit):
    """S4: MDE = (z_{1−α/2}+z_{1−β})·sqrt(p̄(1−p̄)(1/nA+1/nB)); мощность = power_at_volume; MDE > breakeven."""
    o, num = kit["truth"]["observed"], kit["numbers"]
    p_pool = (o["x_a"] + o["x_b"]) / (o["n_a"] + o["n_b"])
    mde = (N.inv_cdf(1 - num["alpha"] / 2) + N.inv_cdf(num["power"])) * math.sqrt(
        p_pool * (1 - p_pool) * (1 / o["n_a"] + 1 / o["n_b"]))
    assert _close(num["mde_users"], mde)
    assert _close(num["mde_vs_breakeven"], mde / num["breakeven"], 1e-6)
    assert num["mde_vs_breakeven"] < 1 and num["volume_verdict"] == "хватает"   # mde 0.00768 < breakeven 0.01
    pw = T.power_at_volume(o["n_a"], o["n_b"], p_pool, num["breakeven"], num["alpha"])
    assert _close(num["power_users"], pw, 1e-12)     # мощность при пороге окупаемости (1.00 п.п.)
    assert num["power_users"] > num["power"]


def test_s5_power_injection_and_split(kit):
    """S5: инъекция (R=800) против формулы — < 3 MCSE; пересплит — |sd_split/se_theory − 1| < 3 MCSE_sd."""
    num = kit["numbers"]
    assert num["sd_repeats"] == 800 and num["inject_repeats"] == 800
    assert abs(num["power_injection"] - num["power_formula"]) < 3 * num["power_mcse"]
    assert abs(num["power_half"] - num["power_half_formula"]) < 3 * num["power_half_mcse"]
    assert abs(num["power_mcse"] - math.sqrt(num["power_injection"] * (1 - num["power_injection"]) / 800)) < 1e-12
    assert abs(num["sd_split"] / num["se_theory"] - 1) < 3 / math.sqrt(2 * (num["sd_repeats"] - 1))
    assert _close(num["sd_ratio"], num["sd_split"] / num["se_theory"], 1e-12)


def test_s6_secondary_and_decomposition(kit):
    """S6: AOV по покупателям (ddof=1); тождество rev = conv × aov (|decomp_gap|<1e-9); наивная сессионная SE ×1.17."""
    o, num = kit["truth"]["observed"], kit["numbers"]
    assert _close(num["aov_effect"], num["aov_b"] - num["aov_a"])
    assert _close(num["aov_effect"], o["effect_secondary"])
    assert num["aov_ci"][0] < 0 < num["aov_ci"][1]
    assert abs(num["decomp_gap"]) < 1e-9
    assert num["se_ratio"] == pytest.approx(1.17, abs=0.01)
    assert num["p_rev"] < num["alpha"]
    assert num["p_aov"] > num["alpha"]


def test_s7_decision_rule(kit):
    """S7: rollout ⇔ p<α ∧ ci_lo>0 ∧ ci_lo≥breakeven ∧ proven; reason перечисляет все невыполненные."""
    o, num = kit["truth"]["observed"], kit["numbers"]
    assert num["p_primary"] < num["alpha"] and num["ci_low"] > 0
    assert num["effect_primary"] > num["breakeven"] and num["ci_low"] < num["breakeven"]
    assert o["ni_proven"] is False
    assert num["primary_ok"] == "да" and num["payback_ok"] == "нет"
    assert num["decision"] == "hold" == kit["truth"]["verdict"]["decision"]
    assert "значимость и интервал выше нуля — да" in num["decision_reason"]
    assert "окупаемость по нижней границе — нет" in num["decision_reason"]
    assert "неухудшение контрольной метрики — нет" in num["decision_reason"]
    assert num["n_payback"] > o["n_a"] + o["n_b"]


def test_s8_cumulative_days(kit):
    """S8: по дням входа; days_positive=28, days_payback=0; дневной эффект = effect_primary·users_per_day."""
    o, num = kit["truth"]["observed"], kit["numbers"]
    assert num["days_positive"] == 28 == num["days_pool"]
    assert num["days_payback"] == 0 == num["days_observed"] - num["days_positive"]
    assert _close(num["effect_primary_daily"], num["effect_primary"] * num["users_per_day"], 1e-6)
    assert _close(o["effect_primary_daily"], num["effect_primary_daily"], 1e-6)


def test_canonical_facts(kit):
    """§10.3: платформы пересекаются, weighted_gap<1e-3, effect_excl близок, ci_half_guard<ci_half_conv."""
    num = kit["numbers"]
    assert num["platform_overlap"] == "пересекаются"
    assert num["platform_ci_mobile"][0] > 0 and num["platform_ci_desktop"][0] > 0
    assert abs(num["weighted_gap"]) < 1e-3
    assert abs(num["effect_excl"] - num["effect_primary"]) < 0.1 * num["effect_primary"]
    assert num["ci_half_guard"] < num["ci_half_conv"]
    assert num["ci_half_aov"] > num["ci_half_conv"]
    assert num["n_excl"] > 0
    assert num["primary_ok"] == "да" and num["payback_ok"] == "нет" and num["decision"] == "hold"
    assert num["p_guard_one_sided"] > num["alpha"] and num["ni_upper"] > num["ni_margin"]
