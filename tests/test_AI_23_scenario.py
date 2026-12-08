"""Тесты AI-23 (specs/AI-23.md): INV-23-3 (схема таблиц, пред-период DL-10, ENG-5), INV-23-5 (самопроверка падает
на θ = 5), решение формана 1 (ICC по контрольным дарксторам; смещение ANOVA-оценки на параметрах П5)."""
import hashlib
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ai-track"))
from engine.checks import first_failure  # noqa: E402
from engine.core import build_variant  # noqa: E402
from engine.io import write_tables  # noqa: E402
from engine.packs.ecom import PACK, methods  # noqa: E402
from engine.params import resolve  # noqa: E402

SC = PACK.scenarios["p5_clusters"]
P5_ASSIGN = ["store_id", "group"]
P5_ORDERS = ["order_id", "store_id", "delivery_min"]
CHECK_ORDER = ["C0", "C1", "C2", "C3", "C4", "closed_form", "C5"]
PRE = {"pre_period": True}


def _variant(seed, overrides=None, strict=True):
    return build_variant(PACK, SC, seed, overrides, strict=strict)


@pytest.fixture(scope="module")
def pairs():
    """{seed: (вариант при pre_period = false, вариант при true)} на зёрнах 1…20."""
    return {s: (_variant(s), _variant(s, PRE, strict=False)) for s in range(1, 21)}


# ---------------------------------------------------------------- INV-23-3
def test_inv_23_3_schema_seed_1(pairs):
    off, on = pairs[1]
    assert list(off.tables) == ["assignments", "orders"]
    assert list(off.tables["assignments"].columns) == P5_ASSIGN
    assert list(off.tables["orders"].columns) == P5_ORDERS
    assert [c.name for c in off.checks] == CHECK_ORDER
    assert "orders_pre" in on.tables
    pre = on.tables["orders_pre"]
    assert list(pre.columns) == P5_ORDERS and "group" not in pre.columns
    assert set(pre["store_id"]) == set(on.tables["assignments"]["store_id"])
    assert [c.name for c in on.checks] == CHECK_ORDER + ["PRE"]
    assert "pre_corr_expected" not in off.truth and "pre_corr_hat" not in off.truth
    assert {"pre_corr_expected", "pre_corr_hat"} <= set(on.truth)
    expected_truth = {"k", "m_mean_realized", "cv_realized", "icc", "sigma_e", "sigma_u", "theta", "tau",
                      "theta_cluster_avg", "theta_unit_avg", "de_equal", "de_unequal", "icc_se", "icc_tol",
                      "icc_hat", "naive_p", "se_naive", "cluster_p", "se_cluster", "cluster_df", "agg_p", "de_emp",
                      "placebo_reps", "placebo_naive_rate", "placebo_cluster_rate", "placebo_agg_rate",
                      "breakages"}
    assert set(off.truth) == expected_truth


def test_inv_23_3_unique_keys_seeds_1_5(pairs):
    for s in range(1, 6):
        for v in pairs[s]:
            for name, df in v.tables.items():
                assert not df.duplicated(subset=PACK.tables[name].key).any(), (s, name)


def _csv_bytes(df):
    return df.to_csv(index=False, lineterminator="\n").encode("utf-8")


def test_inv_23_3a_pre_period_does_not_shift_p5_data(pairs):
    for s in range(1, 6):
        off, on = pairs[s]
        for name in ("assignments", "orders"):
            assert _csv_bytes(off.tables[name]) == _csv_bytes(on.tables[name]), (s, name)
        strip = {k: v for k, v in on.truth.items() if not k.startswith("pre_")}
        assert strip == off.truth, s


_CHILD = """
import hashlib, sys, tempfile
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from engine.core import build_variant
from engine.io import write_tables
from engine.packs.ecom import PACK
v = build_variant(PACK, "p5_clusters", 3, {"pre_period": True}, strict=False)
with tempfile.TemporaryDirectory() as d:
    paths = write_tables(v.tables, d)
    for name in sorted(paths):
        print(name, hashlib.sha256(Path(paths[name]).read_bytes()).hexdigest())
"""


def test_inv_23_3b_pre_period_deterministic_across_processes():
    outs = []
    for hashseed in ("0", "1"):
        env = dict(os.environ, PYTHONHASHSEED=hashseed)
        res = subprocess.run([sys.executable, "-c", _CHILD, str(ROOT / "ai-track")], capture_output=True,
                             text=True, env=env, stdin=subprocess.DEVNULL, timeout=120, check=True)
        outs.append(res.stdout)
    assert outs[0] == outs[1]
    assert [line.split()[0] for line in outs[0].splitlines()] == ["assignments", "orders", "orders_pre"]


def test_inv_23_3c_pre_check_passes_seeds_1_20(pairs):
    for s in range(1, 21):
        pre = pairs[s][1].checks[-1]
        assert pre.name == "PRE" and pre.passed, (s, pre)


def test_inv_23_3d_pre_check_fails_on_permuted_stores(pairs):
    for s in range(1, 21):
        v = pairs[s][1]
        tables = dict(v.tables)
        ids = np.sort(tables["assignments"]["store_id"].to_numpy())
        rng = np.random.default_rng(0)
        mapping = dict(zip(ids, rng.permutation(ids)))
        tables["orders_pre"] = tables["orders_pre"].assign(store_id=tables["orders_pre"]["store_id"].map(mapping))
        pre = SC.checks(tables, v.truth, v.params, s)[-1]
        assert pre.name == "PRE" and not pre.passed, (s, pre)


# ---------------------------------------------------------------- INV-23-5
def test_inv_23_5_theta_5_fails_on_c2():
    for s in range(1, 21):
        v = _variant(s, {"theta": 5.0}, strict=False)
        assert not v.accepted, s
        assert first_failure(v) == "C2", (s, [(c.name, c.passed, c.observed) for c in v.checks])


# ---------------------------------------------------------------- решение формана 1
def test_icc_check_uses_control_only():
    """При θ ≠ 0 или τ > 0 (решение формана 2 — режим «по контролю») observed C3 не зависит от θ и τ."""
    for s in range(1, 6):
        obs = []
        for ov in ({"theta": 5.0}, {"theta": -3.0}, {"theta": 5.0, "tau": 2.0}):
            c3 = [c for c in _variant(s, ov, strict=False).checks if c.name == "C3"][0]
            assert "контроль" in c3.rule, c3.rule
            obs.append(c3.observed)
        assert obs[0] == obs[1] == obs[2], (s, obs)


def test_icc_control_bias_negligible_on_p5_params():
    """ANOVA-оценка ICC по k_A ≈ 20 контрольным дарксторам при параметрах П5: верхняя 95%-граница |смещения|
    (|среднее − icc| + 2·MCSE по 200 зёрнам) меньше 0.1 допуска C3 (c3_tol_se · SE Доннера при m̄_A, k_A).
    Это проверка на одном DGP (параметры П5), а не общее свойство оценки."""
    p = resolve(SC.params, {"placebo_reps": 100}, strict=False)
    icc = p["icc"]
    hats, tols = [], []
    for s in range(1, 201):
        tables, _ = SC.generate(s, p, ())
        a, o = tables["assignments"], tables["orders"]
        ctrl = o[o["store_id"].isin(a.loc[a["group"] == "A", "store_id"])]
        sizes = ctrl.groupby("store_id").size()
        hats.append(methods.anova_icc(ctrl, "store_id", "delivery_min"))
        tols.append(SC.thresholds["c3_tol_se"] * methods.donner_se(icc, sizes.mean(), len(sizes)))
    hats = np.array(hats)
    bias_upper = abs(hats.mean() - icc) + 2 * hats.std(ddof=1) / np.sqrt(len(hats))
    print(f"bias = {hats.mean() - icc:.6f}, upper = {bias_upper:.6f}, mean tol = {np.mean(tols):.6f}")
    assert bias_upper < 0.1 * np.mean(tols)


def test_param_domain_checks():
    for bad in ({"n_treat": 39}, {"cv_sizes": 0.0}, {"m_min": 600}, {"sigma_e": 0.0}, {"alpha": 0.0}):
        p = resolve(SC.params, bad, strict=False)
        with pytest.raises(ValueError):
            SC.generate(1, p, ())
