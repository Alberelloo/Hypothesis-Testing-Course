"""PF-6-4: статистические инварианты П6 S1–S12 (P6-01 §8.2) на канонической сборке 8296."""
import json
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from practice_kit import build as B      # noqa: E402
from practice_kit import tools as T      # noqa: E402

CASE = "p6-cluster-ecom"


@pytest.fixture(scope="module")
def kit(tmp_path_factory):
    out = tmp_path_factory.mktemp("p6_stats") / "kit"
    B.build(CASE, out=out, reviewer="tests/test_P6_stats.py")
    load = lambda name: json.loads((out / name).read_text(encoding="utf-8"))   # noqa: E731
    return {"out": out, "numbers": {r["key"]: r["value"] for r in load("numbers.json")},
            "truth": load("data/truth.json"), "nb": load("practice.ipynb"), "plan": load("data/plan.json")}


def _close(a, b, tol=1e-9):
    return math.isclose(float(a), float(b), rel_tol=0.0, abs_tol=tol)


def _p_chi2(a, b, share_b):
    total = a + b
    e_b = total * share_b
    e_a = total - e_b
    chi2 = (a - e_a) ** 2 / e_a + (b - e_b) ** 2 / e_b
    return math.erfc(math.sqrt(chi2 / 2)), chi2


def test_s1_cleaning_and_clusters(kit):
    n = kit["numbers"]
    assert n["rows_raw"] - n["dup_rows"] == n["rows_after_dups"]
    assert n["rows_after_dups"] - n["both_rows"] == n["rows_clean"] == n["n_sessions"]
    assert n["rows_clean"] == n["sessions_a"] + n["sessions_b"]
    assert n["users_excluded"] == 80
    assert n["mismatch_rows"] == n["missing_cells"] == n["orders_link_bad"] == 0
    assert n["n_a"] + n["n_b"] == n["n_users"]
    assert n["n_clusters"] == n["n_users"]
    assert n["max_orders_per_user"] <= 1
    assert n["orders_without_session"] == n["sessions_without_order"] == n["orders_field_mismatch"] == 0
    assert n["x_a"] + n["x_b"] == n["n_orders"] == 2012


def test_s2_srm(kit):
    n = kit["numbers"]
    p, _ = _p_chi2(n["n_a"], n["n_b"], n["share_b"])
    assert _close(n["srm_pvalue"], p, 1e-9)
    ps, _ = _p_chi2(n["sessions_a"], n["sessions_b"], n["share_b"])
    assert _close(n["srm_pvalue_sessions"], ps, 1e-9)
    assert n["srm_pvalue"] > n["srm_threshold"]
    assert n["srm_verdict"] == "сплит в норме" and n["srm_verdict_sessions"] == "сплит в норме"


def test_s3_cluster_structure(kit):
    n = kit["numbers"]
    assert n["n_clusters"] == n["n_users"] == 25120
    assert _close(n["m_bar"], n["n_sessions"] / n["n_users"], 1e-12)
    assert n["cluster_min"] == 1 and n["cluster_max"] == 3
    assert n["users_1_session"] + n["users_2_sessions"] + n["users_3_sessions"] == n["n_users"]
    assert n["users_1_session"] + 2 * n["users_2_sessions"] + 3 * n["users_3_sessions"] == n["n_sessions"]
    assert _close(n["cluster_cv"], 0.4570264747685922, 1e-9)


def test_s4_icc_and_design_effect(kit):
    n = kit["numbers"]
    assert n["icc_copy"] == 1.0 and abs(n["icc_pages"]) < 0.02
    assert _close(n["de_copy"], T.design_effect(n["icc_copy"], n["m_bar"], n["cluster_cv"]), 1e-9)
    assert _close(n["de_pages"], T.design_effect(n["icc_pages"], n["m_bar"], n["cluster_cv"]), 1e-9)
    assert n["de_copy"] > n["de_pages"] and n["de_copy"] > 1.3 and abs(n["de_pages"] - 1) < 0.03
    assert _close(n["de_equal"], 1 + (n["m_bar"] - 1) * n["icc_copy"], 1e-9)


def test_s5_permutation_plan(kit):
    n = kit["numbers"]
    assert n["perm_repeats"] == 2000 and n["perm_seed"] == 12
    mcse = math.sqrt(n["alpha"] * (1 - n["alpha"]) / n["perm_repeats"])
    assert _close(n["mcse_at_alpha"], mcse, 1e-12)
    assert n["mcse_at_alpha"] <= 0.1 * n["alpha"]
    assert _close(n["p_min"], 1 / (n["perm_repeats"] + 1), 1e-15)
    assert n["level_tol_mcse"] == 3
    for name in ("fpr_naive_copy", "fpr_agg_user", "fpr_cr1", "fpr_naive_natural"):
        assert 0 <= n[name] <= 1
        assert 0 <= n["hits_" + name[4:]] <= n["perm_repeats"]


def test_s6_naive_level(kit):
    n, alpha = kit["numbers"], kit["numbers"]["alpha"]
    assert n["fpr_naive_copy"] >= alpha + 3 * n["mcse_naive_copy"]
    assert n["fpr_naive_copy"] > n["fpr_agg_user"] and n["fpr_naive_copy"] > n["fpr_cr1"]
    assert _close(n["naive_inflation_pp"], n["fpr_naive_copy"] - alpha, 1e-12)
    assert "выше уровня" in n["level_verdict_naive"]


def test_s7_correct_level(kit):
    n, alpha = kit["numbers"], kit["numbers"]["alpha"]
    assert abs(n["fpr_agg_user"] - alpha) <= 3 * n["mcse_agg_user"]
    assert abs(n["fpr_cr1"] - alpha) <= 3 * n["mcse_cr1"]
    assert "держит" in n["level_verdict_agg"] and "держит" in n["level_verdict_cr1"]


def test_s8_direction_depends_on_metric(kit):
    n, alpha = kit["numbers"], kit["numbers"]["alpha"]
    assert n["fpr_naive_natural"] <= alpha + 3 * n["mcse_naive_natural"]
    assert n["fpr_naive_natural"] < n["fpr_naive_copy"]
    assert ("держ" in n["level_verdict_natural"]) or ("консерв" in n["level_verdict_natural"])


def test_s9_estimates_and_plan(kit):
    n, t = kit["numbers"], kit["truth"]["observed"]
    assert n["x_a"] + n["x_b"] == n["n_orders"]
    assert n["x_copy_a"] > n["x_a"] and n["x_copy_b"] > n["x_b"]
    assert n["x_copy_a"] == 1338 and n["x_copy_b"] == 1450
    assert _close(n["effect_user"], n["conv_b"] - n["conv_a"], 1e-9)
    assert n["verdict_user"] == "не значим" and n["p_user"] >= n["alpha"]
    assert n["p_naive"] < n["alpha"] and n["verdict_naive"] == "значим"
    assert n["p_cr1"] >= n["alpha"] and n["verdict_cr1"] == "не значим"
    assert n["se_naive"] < n["se_user"] < n["se_cr1"]
    assert n["se_underestimate_pct"] > 0.05
    assert n["ci_naive"][0] > 0 and n["ci_cr1"][0] <= 0 <= n["ci_cr1"][1]
    assert n["df_cr1"] == n["n_users"] - 1
    assert n["p_cr1_natural"] >= n["alpha"]
    assert n["de_equal"] < n["de_unequal"] == n["de_copy"]
    assert n["de_equal_under_pct"] > 0.05 and abs(n["de_gap_pct"]) <= 0.05
    assert _close(n["de_empirical"], (n["se_cr1"] / n["se_naive"]) ** 2, 1e-9)
    assert abs(n["de_natural_empirical"] - 1) < 0.05
    assert n["users_naive_plan"] < n["n_plan_group"] < n["clusters_needed"]
    assert n["mde_naive_sessions"] < n["mde_user"] < n["mde_cluster"]
    assert n["n_plan"] == 24416 and n["n_plan_group"] == 12208
    assert n["sessions_needed"] == 20353 and n["clusters_needed"] == 14759
    assert _close(n["mde_user"], T.mde_at_counts(n["n_a"], n["n_b"], n["p_base"], n["alpha"], n["power"]), 1e-9)


def test_s10_permutation_test(kit):
    n = kit["numbers"]
    assert _close(n["p_perm"], (n["n_extreme"] + 1) / (n["perm_repeats"] + 1), 1e-15)
    assert n["p_perm"] >= n["alpha"] and n["verdict_perm"] == "не значим"
    assert n["ci_perm"][0] <= 0 <= n["ci_perm"][1]
    assert n["ci_perm"][0] <= n["effect_user"] <= n["ci_perm"][1]
    assert abs(n["ci_perm"][0] - n["ci_cr1"][0]) <= 0.001
    assert abs(n["ci_perm"][1] - n["ci_cr1"][1]) <= 0.001
    assert n["width_naive"] < n["width_user"] < n["width_cr1"]
    assert abs(n["width_perm"] - n["width_cr1"]) <= 0.001
    for key in ("ci_naive", "ci_user", "ci_cr1", "ci_perm"):
        lo, hi = n[key]
        assert math.isfinite(lo) and math.isfinite(hi) and lo < hi


def test_s11_guard_and_decision(kit):
    n, o = kit["numbers"], kit["truth"]["observed"]
    assert n["g_a"] + n["g_b"] == o["g_a"] + o["g_b"] == 368
    ni = T.ni_test(n["g_a"], n["n_a"], n["g_b"], n["n_b"], n["ni_margin"], n["alpha"])
    assert _close(n["ni_upper"], ni["upper"], 1e-12)
    assert _close(n["guard_effect"], ni["effect"], 1e-12)
    assert n["ni_verdict"] == "неухудшение не доказано" and n["harm_verdict"] == "вред не замечен"
    assert n["ni_upper"] > n["ni_margin"]
    assert n["decision"] == "hold" and n["decision_plan"].startswith("не выкатывать (hold): ")
    assert n["failed_condition"] in n["decision_plan"] and n["report_rows"] == 4


def test_s12_figure(kit):
    n = kit["numbers"]
    assert n["figure_rows"] == 1
    assert n["figure_cols"] == n["figure_panels"] == n["figure_points"] == 3
    assert n["figure_zero_covered"] == 2
    src = (ROOT / "practice-kit" / "skeletons" / "p6-cluster" / "solution" / "K2.py").read_text(encoding="utf-8")
    for token in ("axvspan", "axvline", "legend", "stamp-assumption"):
        assert token in src, token


def test_figure_invariants(kit):
    """S12/I5: числовые инварианты фигуры K2.n4 и её разметки в эталоне (без GUI, Agg-совместимо)."""
    n = kit["numbers"]
    assert (n["figure_rows"], n["figure_cols"], n["figure_panels"], n["figure_points"]) == (1, 3, 3, 3)
    assert n["figure_zero_covered"] == 2
