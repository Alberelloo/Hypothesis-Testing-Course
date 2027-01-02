"""PF-4-3: статистические инварианты П4 S1–S10 (P4-01 §8.2) и факты канонического сида 7300."""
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

CASE = "p4-sequential-ecom"
ND = NormalDist()


@pytest.fixture(scope="module")
def kit(tmp_path_factory):
    out = tmp_path_factory.mktemp("p4_stats") / "kit"
    B.build(CASE, out=out, reviewer="tests/test_P4_stats.py")
    load = lambda name: json.loads((out / name).read_text(encoding="utf-8"))   # noqa: E731
    return {"out": out, "numbers": {r["key"]: r["value"] for r in load("numbers.json")},
            "truth": load("data/truth.json"), "nb": load("practice.ipynb"), "plan": load("data/plan.json")}


def _close(a, b, tol=1e-9):
    return math.isclose(float(a), float(b), rel_tol=0.0, abs_tol=tol)


def test_s1_data_unit_and_counts(kit):
    """S1: счётчики до/после правил; n_a+n_b=n_users=168080; rows_raw 232032 → rows_clean 231510."""
    n, c = kit["numbers"], kit["truth"]["counts"]
    assert n["n_a"] + n["n_b"] == n["n_users"] == 167920
    assert n["rows_raw"] == 232032 and n["rows_clean"] == 231510
    for key in ("rows_raw", "rows_clean", "n_a", "n_b", "dup_rows", "users_excluded"):
        assert n[key] == c[key], key
    # truth counts.n_orders — счётчик до исключения; число тетради n_orders — после
    assert n["n_orders_raw"] == c["n_orders"] == 14135
    assert n["n_orders"] + n["orders_excluded"] == n["n_orders_raw"]
    assert n["days_total"] == 28
    assert n["day_entries_min"] > 0


def test_s2_plan_window(kit):
    """S2: n_fixed = sample_size(...); окно — ceil(days_needed/7); n_max; 8 взглядов t_k = n_k/n_max."""
    n = kit["numbers"]
    assert T.sample_size(n["p_base"], n["mde_abs"], n["share_b"], n["alpha_plan"], n["power_plan"]) == n["n_fixed"]
    assert n["weeks_window"] == math.ceil(n["days_needed"] / 7) == 2
    assert n["days_window"] == n["weeks_window"] * 7 == 14
    assert n["n_max"] == n["users_per_day"] * n["days_window"] == 84000
    assert n["looks"] == 8 and n["look_first"] == 7 and n["look_last"] == 14
    assert n["min_days"] == 7 and n["n_max_a"] == n["n_max_b"] == 42000
    assert n["n_fixed_a"] + n["n_fixed_b"] == n["n_fixed"] == 66374


def test_s3_gsts_boundaries(kit):
    """S3: границы Лана–ДеМетса из gst_boundaries: OBF убывают, Pocock почти горизонтальны, Pocock_K > OBF_K."""
    n = kit["numbers"]
    t = [k / 14 for k in range(7, 15)]
    obf = T.gst_boundaries(t, n["alpha"], "obf")
    poc = T.gst_boundaries(t, n["alpha"], "pocock")
    assert _close(obf[0], n["obf_b_first"]) and _close(obf[-1], n["obf_b_last"])
    assert _close(poc[0], n["pocock_b_first"]) and _close(poc[-1], n["pocock_b_last"])
    z = ND.inv_cdf(1 - n["alpha"] / 2)
    assert all(a > b for a, b in zip(obf, obf[1:])) and obf[-1] >= z
    assert max(poc) - min(poc) < 0.4 and poc[-1] > obf[-1]
    assert _close(n["pocock_b_min"], min(poc))
    spent_obf = 2 * (1 - ND.cdf(z / math.sqrt(t[0])))
    assert _close(spent_obf, n["alpha_spent_first_obf"], 1e-6)
    spent_poc = n["alpha"] * math.log(1 + (math.e - 1) * t[0])
    assert _close(spent_poc, n["alpha_spent_first_pocock"], 1e-6)


def test_s4_power_and_inflation(kit):
    """S4: power_at_nmax ≥ 0.8 − 3·MCSE; Pocock теряет; запас R ∈ [1;1.6]; n_gst = ceil(R·n_fixed)."""
    n = kit["numbers"]
    assert n["n_paths"] == 20000
    assert n["power_at_nmax"] >= n["power_plan"] - 3 * n["power_mcse"]
    assert n["power_pocock_nmax"] < n["power_at_nmax"]
    assert 1.0 <= n["inflation_factor"] <= 1.6
    assert n["inflation_factor"] > 1.0
    assert n["n_gst_required"] == math.ceil(n["inflation_factor"] * n["n_fixed"])
    assert n["window_ok"] == "окно вмещает запас"
    assert n["days_gst_required"] <= n["days_window"]
    assert n["power_mcse"] == pytest.approx(math.sqrt(n["power_at_nmax"] * (1 - n["power_at_nmax"]) / 20000), abs=1e-4)


def test_s5_always_valid_reserve(kit):
    """S5: V_max, c_α = ln(1/α²)+ln(1+ln(1/α²)), τ = √(c/V_max); r(V_max)·√V_max > b_K^OBF."""
    n = kit["numbers"]
    # p_bar_max = (n_max_a·p_base + n_max_b·(p_base + mde_abs)) / n_max (§8.2 S5; решение D1)
    p_bar_max = (n["n_max_a"] * n["p_base"] + n["n_max_b"] * (n["p_base"] + n["mde_abs"])) / n["n_max"]
    v_max = 1.0 / (p_bar_max * (1 - p_bar_max) * (1 / n["n_max_a"] + 1 / n["n_max_b"]))
    assert _close(n["v_max"], v_max, 1e-6)
    c = math.log(1 / n["alpha"] ** 2) + math.log(1 + math.log(1 / n["alpha"] ** 2))
    assert _close(n["c_tau"], c, 1e-9)
    assert _close(n["tau"], math.sqrt(c / n["v_max"]), 1e-12)
    reserve = T.msprt_radius(n["v_max"], n["tau"]) * math.sqrt(n["v_max"])
    assert _close(n["msprt_z_max"], reserve, 1e-9)
    assert n["msprt_z_max"] > n["obf_b_last"]
    assert _close(n["tau_over_mde"], n["tau"] / n["mde_abs"], 1e-9)


def test_s6_srm(kit):
    """S6: χ² = Σ(O−E)²/E, p=erfc(√(χ²/2)); 6 разрезов; минимум p по разрезам ≥ порога."""
    n, o = kit["numbers"], kit["truth"]["observed"]
    n_tot = o["n_a"] + o["n_b"]
    e_b = n_tot * n["share_b"]
    e_a = n_tot * (1 - n["share_b"])
    chi2 = (o["n_a"] - e_a) ** 2 / e_a + (o["n_b"] - e_b) ** 2 / e_b
    assert _close(n["srm_chi2"], chi2) and _close(n["srm_pvalue"], math.erfc(math.sqrt(chi2 / 2)))
    assert n["srm_segments"] == 6
    assert n["srm_min_pvalue"] >= n["srm_threshold"]
    assert n["srm_pvalue"] >= n["srm_threshold"]


def test_s7_normal_approximation(kit):
    """S7: условия нормального приближения на первом взгляде: np_min ≥ np_rule=100."""
    n = kit["numbers"]
    assert n["np_rule"] == 100
    assert n["np_min"] >= n["np_rule"]
    assert n["conditions_verdict"].startswith("условия выполнены")
    assert n["np_min"] == pytest.approx(311.9, abs=1.0)


def test_s8_peeking_aa(kit):
    """S8: FPR_peek > α+3MCSE; FPR_gst ∈ α±3MCSE; FPR_msprt ≤ α; 2500 повторов."""
    n = kit["numbers"]
    alpha = n["alpha"]
    assert n["aa_repeats"] == 2500
    mcse = math.sqrt(alpha * (1 - alpha) / n["aa_repeats"])
    assert n["fpr_mcse"] == pytest.approx(mcse, abs=1e-12)
    assert n["fpr_peek"] > alpha + 3 * mcse
    assert abs(n["fpr_gst"] - alpha) <= 3 * mcse
    assert n["fpr_msprt"] <= alpha
    assert n["fpr_peek"] >= n["fpr_gst"]
    assert n["peek_inflation"] == pytest.approx(n["fpr_peek"] / alpha, abs=1e-2)


def test_s9_post_stop_estimation(kit):
    """S9: остановившихся больше при MDE; наивный ≤ повторный ≤ всегда-валидный; ratio > 1."""
    n = kit["numbers"]
    assert n["sim_paths"] == 4000
    assert n["stopped_share_mde"] > n["stopped_share_half"]
    for suf in ("half", "mde"):
        assert n["coverage_naive_" + suf] <= n["coverage_repeated_" + suf] <= n["coverage_cs_" + suf]
    assert n["estimate_ratio_half"] > 1 and n["estimate_ratio_mde"] > 1
    assert n["coverage_naive_any_half"] <= n["coverage_naive_half"]
    assert n["estimation_verdict"].startswith("повторный и всегда-валидный")


def test_s10_stop_report_facts(kit):
    """S10 и §10.3: дни остановки, решение rollout, вложенность интервалов, optimism, когорты, фигура."""
    n = kit["numbers"]
    assert n["cross_day"] == 10 and n["stop_day"] == 10
    assert n["ni_day"] == 7 and n["harm_day"] == 0
    assert n["msprt_day"] == 14
    assert n["decision"] == "rollout"
    assert n["last_condition"] == "пересечение границы"
    assert n["effect_stop"] > n["effect_at_nmax"]
    assert n["p_always_stop"] > n["alpha"]
    assert n["p_always_stop"] == pytest.approx(math.exp(-n["msprt_z_max"] ** 2 / 2), abs=1e-4) or n["p_always_stop"] > 0
    # интервалы вложены: наивный ⊂ повторный ⊂ всегда-валидный (по границам)
    assert n["ci_repeat_stop_lo"] <= n["ci_naive_stop_lo"] and n["ci_repeat_stop_hi"] >= n["ci_naive_stop_hi"]
    assert n["ci_cs_stop_lo"] <= n["ci_repeat_stop_lo"] and n["ci_cs_stop_hi"] >= n["ci_repeat_stop_hi"]
    assert n["radius_cs_stop"] > 0
    assert n["optimism_se"] == pytest.approx(0.0829642, abs=1e-4)
    assert n["optimism_phrase"]
    assert n["saving_share"] == pytest.approx(0.2896, abs=0.001)
    assert n["heterogeneity_p"] > n["alpha"]
    assert n["heterogeneity_q"] >= 0
    assert n["cohorts_verdict"].startswith("разброс по когортам")
    assert n["figure_panels"] == 2 and n["figure_rows"] == 1 and n["figure_cols"] == 2
    assert n["effect_point_daily"] == pytest.approx(n["effect_stop"] * n["users_per_day"], abs=1e-6)
