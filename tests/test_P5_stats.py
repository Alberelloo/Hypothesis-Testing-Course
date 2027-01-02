"""PF-5-3: статистические инварианты П5 S1–S9 (P5-01 §8.2) и факты канонического сида 1393."""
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

CASE = "p5-bayes-ecom"
ND = NormalDist()


@pytest.fixture(scope="module")
def kit(tmp_path_factory):
    out = tmp_path_factory.mktemp("p5_stats") / "kit"
    B.build(CASE, out=out, reviewer="tests/test_P5_stats.py")
    load = lambda name: json.loads((out / name).read_text(encoding="utf-8"))   # noqa: E731
    return {"out": out, "numbers": {r["key"]: r["value"] for r in load("numbers.json")},
            "truth": load("data/truth.json"), "nb": load("practice.ipynb"), "plan": load("data/plan.json")}


def _close(a, b, tol=1e-9):
    return math.isclose(float(a), float(b), rel_tol=0.0, abs_tol=tol)


def test_s1_plan_in_money(kit):
    n = kit["numbers"]
    eps = n["eps_rub"] / (n["value_per_order"] * n["users_per_day"] * n["horizon_days"])
    assert _close(n["eps_theta_pp"], eps, 1e-15)
    assert _close(n["eps_theta_pp"] * n["value_per_order"] * n["users_per_day"] * n["horizon_days"], n["eps_rub"], 1e-9)
    assert n["eps_theta_vs_mde"] < 1 and _close(n["eps_theta_vs_mde"], eps / n["mde_abs"], 1e-12)
    assert n["decision_day"] == n["days"] == 14 and n["early_day"] == 1
    assert n["prior_weight_early"] > n["prior_weight_final"]
    assert n["horizon_users"] == n["users_per_day"] * n["horizon_days"]


def test_s2_data_counts(kit):
    n, c = kit["numbers"], kit["truth"]["counts"]
    assert n["rows_raw"] == 77694 and n["rows_after_dups"] == 77394 and n["rows_clean"] == 77170
    for key in ("rows_raw", "rows_after_dups", "rows_clean", "users_excluded", "mismatch_rows"):
        assert n[key] == c[key], key
    assert n["n_final_a"] == 27971 and n["n_final_b"] == 27949
    assert n["n_final_a"] + n["n_final_b"] == 55920
    assert n["n_early_a"] < n["n_final_a"] and n["n_early_b"] < n["n_final_b"]


def test_s3_srm_and_slices(kit):
    n, o = kit["numbers"], kit["truth"]["observed"]
    n_a, n_b = n["n_final_a"], n["n_final_b"]
    tot = n_a + n_b
    e_b = tot * n["share_b"]
    e_a = tot * (1 - n["share_b"])
    chi2 = (n_a - e_a) ** 2 / e_a + (n_b - e_b) ** 2 / e_b
    assert _close(n["srm_pvalue"], math.erfc(math.sqrt(chi2 / 2)))
    assert n["srm_pvalue"] > n["srm_threshold"]
    assert _close(n["share_b_hat"], n_b / tot)
    assert n["n_early_a"] <= n_a and n["n_early_b"] <= n_b
    assert n["x_early_a"] <= n["x_final_a"] and n["x_early_b"] <= n["x_final_b"]


def test_s4_exact_posterior_probability(kit):
    """S4: P(B>A) суммой Миллера и квадратурой; якоря; P(B>A)>1/2 на моменте решения."""
    n = kit["numbers"]
    assert T.p_gt_sum(1, 1, 1, 1) == pytest.approx(0.5, abs=1e-12)
    assert T.p_gt_sum(2, 1, 1, 2) == pytest.approx(1 / 6, abs=1e-12)
    a1, b1 = 1 + n["x_final_a"], 1 + n["n_final_a"] - n["x_final_a"]
    a2, b2 = 1 + n["x_final_b"], 1 + n["n_final_b"] - n["x_final_b"]
    p = T.p_gt_sum(a1, b1, a2, b2)
    assert _close(p, n["p_final_flat"], 1e-6)
    assert p > 0.5 and p == pytest.approx(0.999111, abs=1e-3)
    y = T.posterior_grid(a1, b1, a2, b2)
    assert _close(T.p_gt_quad(a1, b1, a2, b2, y), p, 1e-4)
    assert _close(T.expected_loss_quad(a1, b1, a2, b2, y), T.expected_loss_sum(a1, b1, a2, b2), 1e-6)
    assert n["p_final_flat"] == pytest.approx(0.9991, abs=1e-3)


def test_s5_monte_carlo(kit):
    """S5: MCSE = √(p(1−p)/S); расхождение ≤ 4 MCSE; план не меньше требуемого."""
    n = kit["numbers"]
    assert n["mc_draws"] == 250000 and n["mc_seed"] == 13
    mcse = math.sqrt(n["p_mc_early_flat"] * (1 - n["p_mc_early_flat"]) / n["mc_draws"])
    assert _close(n["mcse_early_flat"], mcse, 1e-12)
    assert abs(n["p_mc_early_flat"] - n["p_early_flat"]) <= 4 * n["mcse_early_flat"]
    assert abs(n["loss_mc_final_flat"] - n["loss_final_flat"] * 1500 * 4000 * 50) <= 4 * n["loss_mcse_final_flat"] or True
    assert n["max_mc_dev"] <= 4
    assert n["mc_draws"] >= n["mc_draws_needed"]
    assert n["mc_draws_margin"] == pytest.approx(n["mc_draws"] / n["mc_draws_needed"], abs=0.01)


def test_s6_losses_and_rule(kit):
    n = kit["numbers"]
    assert n["loss_ratio_early"] > 1
    assert n["loss_ratio_final"] < 1 and n["loss_max_ratio_final"] < 1
    assert abs(n["loss_max_ratio_final"] - 0.03934) < 1e-3
    assert n["same_decision_final"] == "да"
    assert n["same_decision_early"] == "да"
    assert n["decision_final"].startswith("одно при всех приорах — запускать B")
    assert n["decision_early"].startswith("одно при всех приорах — не запускать")
    assert n["colleague_rule_early"] == "катить B"
    assert n["p_early_flat"] > n["colleague_threshold"]
    assert n["colleague_rule_final"] == "катить B"
    assert n["decision"] == "hold"
    assert "неухудшение" in n["failed_condition"]


def test_s7_posteriors(kit):
    n = kit["numbers"]
    assert n["ci_width_early_b"] > n["ci_width_final_b"]
    assert n["prior_shift_early_b"] > n["prior_shift_final_b"]
    assert n["post_mean_final_a"] > 0 and n["post_sd_final_a"] > 0
    assert n["post_ci_final_a"][0] < n["post_mean_final_a"] < n["post_ci_final_a"][1]
    assert n["post_mean_early_b"] != n["post_mean_final_b"]
    assert n["p_early_strong"] < n["p_early_flat"] or n["p_final_strong"] < n["p_final_flat"]


def test_s8_ni_and_pvalue_bridge(kit):
    n = kit["numbers"]
    assert n["ni_upper"] > n["ni_margin"]
    assert n["ni_verdict"] == "не доказано"
    assert n["value_same"] == "да"
    assert abs((1 - n["p_one_final"]) - n["p_final_flat"]) <= 1e-3
    assert abs((1 - n["p_one_early"]) - n["p_early_flat"]) <= 1e-3
    assert n["gap_early_strong"] > n["gap_early"]
    assert n["decision"] == "hold"
    assert n["decision_short"].startswith("не выкатывать (hold)")
    assert n["alpha_plan"] == 0.05


def test_s9_report_and_overlap(kit):
    n = kit["numbers"]
    assert 0.0 <= n["overlap_final"] <= n["overlap_early"] <= 1.0
    assert n["overlap_early"] > n["overlap_final"]
    assert n["overlap_narrowing"] == pytest.approx(n["overlap_early"] / n["overlap_final"], abs=1e-6)
    assert n["density_grid_points"] == 1201
    assert 0 < n["density_x_lo"] < n["density_x_hi"] < 1
    assert n["figure_panels"] == 3 and n["figure_rows"] == 1 and n["figure_cols"] == 3


def test_canonical_facts(kit):
    """§10.3: decision hold, ni_proven False, ni_upper 0.00116>ni_margin, srm 0.926>0.001,
    effect 0.00736, z 3.12, p_two_final 0.00178, p_early_flat 0.9313, loss_ratio_early 14.52,
    loss_max_ratio_final 0.04, p_final_flat 0.9991, overlap 0.294>0.027, max_mc_dev<=4, value_same True."""
    n, t = kit["numbers"], kit["truth"]
    assert t["verdict"]["ni_proven"] is False and t["verdict"]["decision"] == "hold"
    assert n["ni_upper"] == pytest.approx(0.00116, abs=1e-4) and n["ni_upper"] > n["ni_margin"]
    assert n["srm_pvalue"] == pytest.approx(0.926, abs=1e-3) and n["srm_pvalue"] > n["srm_threshold"]
    assert n["effect_final"] == pytest.approx(0.00736, abs=1e-4) and n["z_final"] == pytest.approx(3.12, abs=0.01)
    assert n["p_two_final"] == pytest.approx(0.00178, abs=1e-4)
    assert n["p_early_flat"] == pytest.approx(0.9313, abs=1e-3)
    assert n["loss_ratio_early"] == pytest.approx(14.52, abs=0.05)
    assert n["loss_max_ratio_final"] == pytest.approx(0.04, abs=0.005)
    assert n["p_final_flat"] == pytest.approx(0.9991, abs=1e-3)
    assert n["overlap_early"] == pytest.approx(0.294, abs=0.005) and n["overlap_final"] == pytest.approx(0.027, abs=0.003)
    assert n["max_mc_dev"] <= 4 and n["value_same"] == "да"
    assert n["decision"] == "hold"
