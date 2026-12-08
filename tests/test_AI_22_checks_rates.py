"""Тесты AI-22 (specs/AI-22.md): INV-22-4 — самопроверки и доля выполнения условий (критерии 7, 8; ENG-4)."""
import subprocess
import sys
from pathlib import Path

import pytest
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ai-track"))
from engine.checks import ScenarioCheckFailed, first_failure, require  # noqa: E402
from engine.core import build_variant  # noqa: E402
from engine.packs._toy import PACK as TOY  # noqa: E402
from engine.rates import acceptance_rate, proportion_ci  # noqa: E402


def test_criterion_7_breakage_detected_on_seeds_1_20():
    for s in range(1, 21):
        broken = build_variant(TOY, "clusters", s, breakages=("duplicate_events",))
        assert broken.accepted is False, s
        assert first_failure(broken) == "event_id_unique", s
        with pytest.raises(ScenarioCheckFailed) as exc:
            require(broken)
        assert exc.value.failures[0].name == "event_id_unique"
        clean = build_variant(TOY, "clusters", s)
        assert {c.name: c.passed for c in clean.checks}["event_id_unique"] is True, s


def test_criterion_7_checks_survive_python_O():
    code = ("import sys; sys.path.insert(0, sys.argv[1]);"
            "from engine.core import build_variant; from engine.packs._toy import PACK;"
            "v = build_variant(PACK, 'clusters', 1, breakages=('duplicate_events',));"
            "print(v.accepted, v.checks[0].passed)")
    out = subprocess.run([sys.executable, "-O", "-c", code, str(ROOT / "ai-track")], check=True,
                         capture_output=True, text=True).stdout.strip()
    assert out == "False False"


def test_criterion_8_acceptance_rate_cp():
    rep = acceptance_rate(TOY, "clusters", seeds=range(1, 201), conf=0.95, method="clopper-pearson")
    print(rep, rep.fail_counts)
    assert rep.n == 200 and rep.rate == rep.accepted / rep.n
    assert rep.lo <= rep.rate <= rep.hi
    assert sum(rep.fail_counts.values()) == rep.n - rep.accepted
    ref = stats.binomtest(rep.accepted, rep.n).proportion_ci(0.95, "exact")
    assert abs(rep.lo - ref.low) <= 1e-12 and abs(rep.hi - ref.high) <= 1e-12


def test_inv_22_4_fail_counts_with_breakage():
    rep = acceptance_rate(TOY, "clusters", seeds=range(1, 21), conf=0.95, method="clopper-pearson",
                          breakages=("duplicate_events",))
    print(rep, rep.fail_counts)
    assert rep.accepted == 0 and rep.fail_counts == {"event_id_unique": 20}
    assert rep.lo == 0.0


@pytest.mark.parametrize("x,n", [(0, 10), (10, 10), (3, 17), (0, 1), (1, 1), (199, 200)])
def test_criterion_8_cp_matches_binomtest(x, n):
    lo, hi = proportion_ci(x, n, 0.95, "clopper-pearson")
    ref = stats.binomtest(x, n).proportion_ci(0.95, "exact")
    assert abs(lo - ref.low) <= 1e-12 and abs(hi - ref.high) <= 1e-12
    if x == 0:
        assert lo == 0
    if x == n:
        assert hi == 1


@pytest.mark.parametrize("x,n", [(0, 10), (10, 10), (3, 17), (150, 200)])
def test_wilson_matches_binomtest(x, n):
    lo, hi = proportion_ci(x, n, 0.9, "wilson")
    ref = stats.binomtest(x, n).proportion_ci(0.9, "wilson")
    assert abs(lo - ref.low) <= 1e-12 and abs(hi - ref.high) <= 1e-12


def test_proportion_ci_rejects_bad_input():
    for args in [(1, 0, 0.95, "wilson"), (5, 4, 0.95, "wilson"), (1, 4, 1.0, "wilson"), (1, 4, 0.95, "exact")]:
        with pytest.raises(ValueError):
            proportion_ci(*args)


def _icc_observed(seed, overrides):
    v = build_variant(TOY, "clusters", seed, overrides=overrides)
    return {c.name: c.observed for c in v.checks}["icc_within_tol"]


def test_icc_check_does_not_depend_on_theta_tau():
    for s in range(1, 21):
        base = _icc_observed(s, {})
        for ov in [{"theta": 1.0}, {"tau": 1.0}, {"theta": 1.0, "tau": 1.0}]:
            assert _icc_observed(s, ov) == base, (s, ov)


def test_icc_check_not_applicable_with_one_control_cluster():
    v = build_variant(TOY, "clusters", 1, overrides={"k": 4, "n_treat": 3}, strict=False)
    c = {c.name: c for c in v.checks}["icc_within_tol"]
    assert c.passed is False and c.observed is None and "не применимо" in c.rule
    assert v.accepted is False
