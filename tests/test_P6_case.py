"""PF-6-4: кейс П6 «Кластерные A/B-тесты на практике» — case ↔ skeleton, requires, needs, [plan], билеты.

§10.4 P6-01: NUMBERS_COUNT = 164, requires (4), needs, fmt, [plan], case ↔ skeleton, tickets ↔ lecture 12.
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
import p6_01_baseline as BASE            # noqa: E402

KIT = ROOT / "practice-kit"
CASE = "p6-cluster-ecom"
SKEL_ID = "p6-cluster"
CASE_DIR = KIT / "cases" / CASE
SKEL = KIT / "skeletons" / SKEL_ID
NUMBERS_COUNT = 164
ALLOWED = ["0", "1", "2"]
FMT = {"alpha": "f2", "power": "f2"}  # [fmt] conditions; ni_margin/srm_threshold печатаются шагами (pp2/p3)


def _case():
    return tomllib.loads((CASE_DIR / "case.toml").read_text(encoding="utf-8"))


def _skel():
    return tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))


def _domain():
    return tomllib.loads((KIT / "domains" / "ecom-marketplace" / "domain.toml").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def kit(tmp_path_factory):
    out = tmp_path_factory.mktemp("p6_case") / "kit"
    summary = B.build(CASE, out=out, reviewer="tests/test_P6_case.py")
    load = lambda n: json.loads((out / n).read_text(encoding="utf-8"))   # noqa: E731
    return {"out": out, "summary": summary, "numbers": load("numbers.json"), "truth": load("data/truth.json"),
            "manifest": load("manifest.json"), "nb": load("practice.ipynb")}


def test_case_skeleton_pair():
    case, skel = _case(), _skel()
    assert case["id"] == CASE and case["skeleton"] == SKEL_ID == skel["id"]
    assert case["domain"] == "ecom-marketplace"
    assert skel["schema"] == "practice-skeleton/4" == S.SCHEMA_V4
    assert skel["checks_mode"] == "build"
    assert case["seed"] == BASE.CANONICAL_SEED == 8296
    assert len(skel["tools"]) == 20
    assert skel["tools"] == ["sample_size", "_diff_props", "z_test_props", "ni_test", "apply_decision_rule",
                             "format_number", "mcse_proportion", "format_number_p6", "publish_p6",
                             "cluster_summary", "icc_anova", "design_effect", "_ib_cf", "_ib_ix", "t_sf",
                             "t_quantile", "cr1_diff", "mde_at_counts", "perm_pvalue", "perm_ci_inversion"]
    assert skel["extra_rubrics"] == ["rubrics/decide.md"]
    assert skel["lectures"] == ["12"]
    assert skel["ticket_lecture"] == "12" and skel["ticket_order"] == "review-then-ticket"
    assert skel["hours"] == 1.5


def test_requires_seed_8296():
    req = {r["id"]: r for r in _skel()["requires"]}
    assert list(req) == ["srm_ok", "base_rate", "guard_rate", "primary_missed"]
    assert (req["srm_ok"]["metric"], req["srm_ok"]["lo"], req["srm_ok"]["hi"]) == ("srm_pvalue", 0.001, 1.0)
    assert (req["base_rate"]["metric"], req["base_rate"]["lo"], req["base_rate"]["hi"]) == ("p_base", 0.05, 0.5)
    assert (req["guard_rate"]["metric"], req["guard_rate"]["lo"], req["guard_rate"]["hi"]) == ("guard_base", 0.002, 0.05)
    assert (req["primary_missed"]["metric"], req["primary_missed"]["lo"], req["primary_missed"]["hi"]) == (
        "p_primary", 0.05, 1.0)
    assert BASE.CANONICAL_SEED == 8296 and BASE.SEED_FREE_START == 4257


def test_needs_closed_by_domain():
    skel, dom = _skel(), _domain()
    assert set(skel["needs"]) <= set(dom["entities"])
    assert skel["allowed_constants"] == ALLOWED


def test_fmt_conditions_published():
    dom = _domain()
    for k, fmt in FMT.items():
        assert dom["fmt"][k] == fmt


def test_numbers_registry_164(kit):
    rows = kit["numbers"]
    assert len(rows) == NUMBERS_COUNT == len({r["key"] for r in rows})
    kinds = {}
    for r in rows:
        kinds[r.get("kind")] = kinds.get(r.get("kind"), 0) + 1
    assert kinds == {"output": 145, "condition": 16, "constant": 3}, kinds
    n = {r["key"]: r for r in rows}
    for k, fmt in FMT.items():
        assert k in n and n[k]["fmt"] == fmt and n[k].get("kind") == "condition", k
    for k in ALLOWED:
        assert k in n and n[k].get("kind") == "constant", k


def test_canonical_numbers_and_verdict(kit):
    t = kit["truth"]
    assert t["seed"] == 8296 and t["case"] == "p6-cluster-ecom"
    assert t["verdict"] == {"primary_significant": False, "guard_harm_detected": False,
                            "ni_proven": False, "decision": "hold"}
    n = {r["key"]: r["value"] for r in kit["numbers"]}
    assert n["n_a"] == 12530 and n["n_b"] == 12590
    assert n["x_a"] == 971 and n["x_b"] == 1041
    assert n["decision"] == "hold"
    assert n["verdict_user"] == "не значим" and n["verdict_naive"] == "значим"
    assert n["p_perm"] >= 0.05 and n["ni_verdict"] == "неухудшение не доказано"


def test_case_context_params_plan():
    case = _case()
    assert set(B.CONTEXT_KEYS) <= set(case["context"])
    assert case["expect"] == {"primary_significant": False, "guard_harm_detected": False, "ni_proven": False}
    for k in ("p_base", "effect_primary", "guard_base", "effect_guard", "share_b", "alpha", "power",
              "mde_abs", "ni_margin", "srm_threshold", "n_dup_rows", "n_both_groups", "mobile_share"):
        assert k in case["params"], k
    assert case["data"] == {"users_per_day": 1800, "days": 14, "start_date": "2026-10-05"}
    plan = case["plan"]
    assert plan["fields"] == {"level": 0.95, "perm_repeats": 2000, "perm_seed": 12, "level_tol_mcse": 3}
    assert len(plan["metrics"]) == 2
    assert [m["role"] for m in plan["metrics"]] == ["primary", "guard"]
    assert "неухудшение" in plan["decision_rule"] and "hold" in plan["decision_rule"]
    assert "seed_select" in case and len(case["seed_select"]) == 2


def test_tickets_lecture_12():
    tk = tomllib.loads((SKEL / "tickets.toml").read_text(encoding="utf-8"))
    assert tk["schema"] == "practice-tickets/2"
    assert tk["lecture"] == "12" and tk["practice"] == "p6-cluster"
    assert len(tk["topics"]) == 11 and len(tk["ticket"]) == 30
    assert [c["id"] for c in tk["ticket"]] == [f"p6-{i:02d}" for i in range(1, 31)]


def test_student_data_base(kit):
    out = kit["out"]
    names = sorted(p.name for p in (out / "student" / "data").iterdir())
    assert "truth.json" not in names
    for name in names:
        assert (out / "student" / "data" / name).read_bytes() == (out / "data" / name).read_bytes()
    assert len(json.loads((out / "student" / "practice.ipynb").read_text(encoding="utf-8"))["cells"]) == 8
