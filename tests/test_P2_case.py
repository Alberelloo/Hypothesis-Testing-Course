"""PF-2-3: кейс П2 «A/B-тест на z-тесте — новый чекаут» — case ↔ skeleton, requires, needs, fmt, реестр.

§10.3 P2-01: NUMBERS_COUNT = 83, requires, needs, fmt, case ↔ skeleton.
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
import p2_02_baseline as BASE            # noqa: E402

KIT = ROOT / "practice-kit"
CASE = "p2-checkout-ecom"
SKEL_ID = "p2-checkout"
CASE_DIR = KIT / "cases" / CASE
SKEL = KIT / "skeletons" / SKEL_ID
NUMBERS_COUNT = 83
ALLOWED = ["0.001", "0.05", "0.95", "1", "2"]
FMT = {"alpha": "f2", "power": "f2", "ni_margin": "pp3", "srm_threshold": "p3"}


def _case():
    return tomllib.loads((CASE_DIR / "case.toml").read_text(encoding="utf-8"))


def _skel():
    return tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))


def _domain():
    return tomllib.loads((KIT / "domains" / "ecom-marketplace" / "domain.toml").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def kit(tmp_path_factory):
    out = tmp_path_factory.mktemp("p2_case") / "kit"
    summary = B.build(CASE, out=out, reviewer="tests/test_P2_case.py")
    load = lambda n: json.loads((out / n).read_text(encoding="utf-8"))   # noqa: E731
    return {"out": out, "summary": summary, "numbers": load("numbers.json"), "truth": load("data/truth.json"),
            "manifest": load("manifest.json"), "nb": load("practice.ipynb")}


def test_case_skeleton_pair():
    case, skel = _case(), _skel()
    assert case["id"] == CASE and case["skeleton"] == SKEL_ID == skel["id"]
    assert case["domain"] == "ecom-marketplace"
    assert skel["schema"] == "practice-skeleton/4" == B.S.SCHEMA_V4
    assert skel["checks_mode"] == "build"
    assert case["seed"] == BASE.CANONICAL_SEED == 2038
    assert skel["tools"] == ["sample_size", "_diff_props", "z_test_props", "ni_test", "z_test_means",
                             "apply_decision_rule", "format_number"]
    assert skel["extra_rubrics"] == ["rubrics/decide.md"]
    assert skel["lectures"] == ["02", "04", "П1"]
    assert skel["ticket_lecture"] == "02" and skel["ticket_order"] == "review-then-ticket"
    assert skel["hours"] == 1.5


def test_requires_seed_2038():
    skel = _skel()
    req = {r["id"]: r for r in skel["requires"]}
    assert list(req) == ["srm_ok", "base_rate"]
    assert (req["srm_ok"]["metric"], req["srm_ok"]["lo"], req["srm_ok"]["hi"]) == ("srm_pvalue", 0.001, 1.0)
    assert (req["base_rate"]["metric"], req["base_rate"]["lo"], req["base_rate"]["hi"]) == ("p_base", 0.05, 0.5)
    assert _case()["seed"] == 2038
    assert BASE.CANONICAL_SEED == 2038 and BASE.SEED_FREE_START == 2040


def test_needs_closed_by_domain():
    skel, dom = _skel(), _domain()
    assert skel["needs"] == ["unit", "group", "order", "metric_primary", "metric_primary_unit",
                             "metric_secondary", "metric_guard", "table_assign", "table_events",
                             "table_orders"]
    assert set(skel["needs"]) <= set(dom["entities"])
    assert skel["allowed_constants"] == ALLOWED


def test_fmt_conditions_published():
    """fmt домена: alpha f2, power f2, ni_margin pp3, srm_threshold p3 → они в numbers как condition."""
    dom = _domain()
    for k, fmt in FMT.items():
        assert dom["fmt"][k] == fmt
    skel = _skel()
    rows = None
    # в самом каркасе fmt не объявляется — только в домене; шагам эти ключи не публиковать
    assert "fmt" not in skel


def test_numbers_registry_83(kit):
    rows = kit["numbers"]
    assert len(rows) == NUMBERS_COUNT == len({r["key"] for r in rows})
    n = {r["key"]: r for r in rows}
    for k, fmt in FMT.items():
        assert k in n and n[k]["fmt"] == fmt and n[k].get("kind") == "condition", k
    assert sum(1 for r in rows if r.get("kind") == "constant") == 5
    assert sum(1 for r in rows if r.get("kind") == "condition") == 9


def test_canonical_numbers_and_verdict(kit):
    assert kit["truth"]["seed"] == 2038
    assert kit["truth"]["verdict"] == {"primary_significant": True, "guard_harm_detected": True,
                                       "ni_proven": False, "decision": "hold"}
    n = {r["key"]: r["value"] for r in kit["numbers"]}
    assert n["decision"] == "hold" and n["ni_proven"] is False if "ni_proven" in n else n["decision"] == "hold"
    assert n["n_a"] == 89670 and n["n_b"] == 22270 and n["x_a"] == 28585 and n["x_b"] == 7560
    assert n["g_a"] == 846 and n["g_b"] == 259
    assert n["p_primary"] < 0.05 and n["ci_primary_lo"] > 0


def test_case_context_and_brief():
    case = _case()
    assert set(B.CONTEXT_KEYS) <= set(case["context"])
    assert case["expect"] == {"primary_significant": True, "guard_harm_detected": True, "ni_proven": False}
    for k in ("p_base", "effect_primary", "guard_base", "effect_guard", "share_b", "alpha", "power",
              "mde_abs", "ni_margin", "srm_threshold", "n_dup_rows", "n_both_groups", "mobile_share"):
        assert k in case["params"], k
    assert case["data"]["start_date"] == "2026-10-05"
    assert case["data"]["users_per_day"] == 8000 and case["data"]["days"] == 14


def test_student_data_base(kit):
    out = kit["out"]
    names = sorted(p.name for p in (out / "student" / "data").iterdir())
    assert "truth.json" not in names
    for name in names:
        assert (out / "student" / "data" / name).read_bytes() == (out / "data" / name).read_bytes()
    assert len(json.loads((out / "student" / "practice.ipynb").read_text(encoding="utf-8"))["cells"]) == 8
