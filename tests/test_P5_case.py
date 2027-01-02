"""PF-5-3: кейс П5 «Байесовские A/B-тесты» — case ↔ skeleton, requires, needs, fmt, [plan], билеты.

§10.3 P5-01: NUMBERS_COUNT = 153, requires, needs, fmt, [plan] (mc_draws, decision_rule),
case ↔ skeleton, билеты ↔ лекция 13.
"""
import json
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from practice_kit import build as B      # noqa: E402
from practice_kit import schema as S     # noqa: E402
import p5_01_baseline as BASE            # noqa: E402

KIT = ROOT / "practice-kit"
CASE = "p5-bayes-ecom"
SKEL_ID = "p5-bayes"
CASE_DIR = KIT / "cases" / CASE
SKEL = KIT / "skeletons" / SKEL_ID
NUMBERS_COUNT = 153
ALLOWED = ["0", "1", "2"]
FMT = {"alpha": "f2", "power": "f2", "ni_margin": "pp3", "srm_threshold": "p3"}


def _case():
    return tomllib.loads((CASE_DIR / "case.toml").read_text(encoding="utf-8"))


def _skel():
    return tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))


def _domain():
    return tomllib.loads((KIT / "domains" / "ecom-marketplace" / "domain.toml").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def kit(tmp_path_factory):
    out = tmp_path_factory.mktemp("p5_case") / "kit"
    summary = B.build(CASE, out=out, reviewer="tests/test_P5_case.py")
    load = lambda n: json.loads((out / n).read_text(encoding="utf-8"))   # noqa: E731
    return {"out": out, "summary": summary, "numbers": load("numbers.json"), "truth": load("data/truth.json"),
            "manifest": load("manifest.json"), "nb": load("practice.ipynb")}


def test_case_skeleton_pair():
    case, skel = _case(), _skel()
    assert case["id"] == CASE and case["skeleton"] == SKEL_ID == skel["id"]
    assert case["domain"] == "ecom-marketplace"
    assert skel["schema"] == "practice-skeleton/4" == S.SCHEMA_V4
    assert skel["checks_mode"] == "build"
    assert case["seed"] == BASE.CANONICAL_SEED == 1393
    assert len(skel["tools"]) == 28
    assert skel["tools"][:7] == ["sample_size", "_diff_props", "z_test_props", "ni_test", "z_test_means",
                                 "apply_decision_rule", "format_number"]
    assert skel["tools"][-1] == "decide_by_plan" and "beta_mean" in skel["tools"]
    assert skel["extra_rubrics"] == ["rubrics/decide.md"]
    assert skel["lectures"] == ["13"]
    assert skel["ticket_lecture"] == "13" and skel["ticket_order"] == "review-then-ticket"
    assert skel["hours"] == 1.5


def test_requires_seed_1393():
    req = {r["id"]: r for r in _skel()["requires"]}
    assert list(req) == ["srm_ok", "base_rate"]
    assert (req["srm_ok"]["metric"], req["srm_ok"]["lo"], req["srm_ok"]["hi"]) == ("srm_pvalue", 0.001, 1.0)
    assert (req["base_rate"]["metric"], req["base_rate"]["lo"], req["base_rate"]["hi"]) == ("p_base", 0.05, 0.5)
    assert BASE.CANONICAL_SEED == 1393 and BASE.SEED_FREE_START == 1395


def test_needs_closed_by_domain():
    skel, dom = _skel(), _domain()
    assert set(skel["needs"]) <= set(dom["entities"])
    assert skel["allowed_constants"] == ALLOWED


def test_fmt_conditions_published():
    dom = _domain()
    for k, fmt in FMT.items():
        assert dom["fmt"][k] == fmt


def test_numbers_registry_153(kit):
    rows = kit["numbers"]
    assert len(rows) == NUMBERS_COUNT == len({r["key"] for r in rows})
    kinds = {}
    for r in rows:
        kinds[r.get("kind")] = kinds.get(r.get("kind"), 0) + 1
    assert kinds == {"output": 130, "condition": 20, "constant": 3}, kinds
    n = {r["key"]: r for r in rows}
    for k, fmt in FMT.items():
        assert k in n and n[k]["fmt"] == fmt and n[k].get("kind") == "condition", k
    for k in ALLOWED:
        assert k in n and n[k].get("kind") == "constant", k


def test_canonical_numbers_and_verdict(kit):
    t = kit["truth"]
    assert t["seed"] == 1393 and t["case"] == "p5-bayes-ecom"
    assert t["verdict"] == {"primary_significant": True, "guard_harm_detected": False,
                            "ni_proven": False, "decision": "hold"}
    n = {r["key"]: r["value"] for r in kit["numbers"]}
    assert n["n_final_a"] == 27971 and n["n_final_b"] == 27949
    assert n["x_final_a"] == 2269 and n["x_final_b"] == 2473
    assert n["decision"] == "hold"
    assert n["p_final_flat"] > 0.5 and n["p_two_final"] < 0.05


def test_case_context_params_plan():
    case = _case()
    assert set(B.CONTEXT_KEYS) <= set(case["context"])
    assert case["expect"] == {"primary_significant": True, "guard_harm_detected": False, "ni_proven": False}
    for k in ("p_base", "effect_primary", "guard_base", "effect_guard", "share_b", "alpha", "power",
              "mde_abs", "ni_margin", "srm_threshold", "n_dup_rows", "n_both_groups", "mobile_share"):
        assert k in case["params"], k
    assert case["data"] == {"users_per_day": 4000, "days": 14, "start_date": "2026-10-05"}
    plan = case["plan"]
    assert plan["fields"]["mc_draws"] == 250000
    assert plan["fields"]["mc_seed"] == 13 and plan["fields"]["mc_se_target"] == 0.001
    assert plan["fields"]["eps_rub"] == 5000 and plan["fields"]["value_per_order"] == 1500
    assert plan["fields"]["early_day"] == 1 and plan["fields"]["colleague_threshold"] == 0.9
    assert plan["fields"]["prior_strong_a"] == 75 and plan["fields"]["prior_strong_b"] == 2925
    assert "потери" in plan["decision_rule"] and "неухудшение" in plan["decision_rule"]
    assert len(plan["metrics"]) == 3


def test_tickets_lecture_13():
    tk = tomllib.loads((SKEL / "tickets.toml").read_text(encoding="utf-8"))
    assert tk["schema"] == "practice-tickets/2"
    assert tk["lecture"] == "13" and tk["practice"] == "p5-bayes"
    assert len(tk["topics"]) == 11 and len(tk["ticket"]) == 30
    assert [c["id"] for c in tk["ticket"]] == [f"p5-{i:02d}" for i in range(1, 31)]


def test_student_data_base(kit):
    out = kit["out"]
    names = sorted(p.name for p in (out / "student" / "data").iterdir())
    assert "truth.json" not in names
    for name in names:
        assert (out / "student" / "data" / name).read_bytes() == (out / "data" / name).read_bytes()
    assert len(json.loads((out / "student" / "practice.ipynb").read_text(encoding="utf-8"))["cells"]) == 8
