"""PF-3-3: кейс П3 «Тестирование в оффлайн» — case ↔ skeleton, requires, needs, fmt, реестр, билеты.

§10.3 P3-01: NUMBERS_COUNT = 133, requires, needs, fmt, case ↔ skeleton, билеты ↔ лекция 06.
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
import p3_02_baseline as BASE            # noqa: E402

KIT = ROOT / "practice-kit"
CASE = "p3-offline-ecom"
SKEL_ID = "p3-offline"
CASE_DIR = KIT / "cases" / CASE
SKEL = KIT / "skeletons" / SKEL_ID
NUMBERS_COUNT = 133
ALLOWED = ["0.001", "0.05", "0.1", "0.95", "1", "2"]
FMT = {"alpha": "f2", "power": "f2", "ni_margin": "pp3", "srm_threshold": "p3"}


def _case():
    return tomllib.loads((CASE_DIR / "case.toml").read_text(encoding="utf-8"))


def _skel():
    return tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))


def _domain():
    return tomllib.loads((KIT / "domains" / "ecom-marketplace" / "domain.toml").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def kit(tmp_path_factory):
    out = tmp_path_factory.mktemp("p3_case") / "kit"
    summary = B.build(CASE, out=out, reviewer="tests/test_P3_case.py")
    load = lambda n: json.loads((out / n).read_text(encoding="utf-8"))   # noqa: E731
    return {"out": out, "summary": summary, "numbers": load("numbers.json"), "truth": load("data/truth.json"),
            "manifest": load("manifest.json"), "nb": load("practice.ipynb")}


def test_case_skeleton_pair():
    case, skel = _case(), _skel()
    assert case["id"] == CASE and case["skeleton"] == SKEL_ID == skel["id"]
    assert case["domain"] == "ecom-marketplace"
    assert skel["schema"] == "practice-skeleton/4" == S.SCHEMA_V4
    assert skel["checks_mode"] == "build"
    assert case["seed"] == BASE.CANONICAL_SEED == 3412
    assert skel["tools"] == ["sample_size", "_diff_props", "z_test_props", "ni_test", "z_test_means",
                             "apply_decision_rule", "format_number", "power_at_volume", "psi_balance",
                             "apply_decision_rule_payback"]
    assert skel["extra_rubrics"] == ["rubrics/decide.md"]
    assert skel["lectures"] == ["02", "05", "06"]
    assert skel["ticket_lecture"] == "06" and skel["ticket_order"] == "ticket-then-review"
    assert skel["hours"] == 3.0


def test_requires_seed_3412():
    req = {r["id"]: r for r in _skel()["requires"]}
    assert list(req) == ["srm_ok", "base_rate", "guard_rate", "primary_detected"]
    assert (req["srm_ok"]["metric"], req["srm_ok"]["lo"], req["srm_ok"]["hi"]) == ("srm_pvalue", 0.001, 1.0)
    assert (req["base_rate"]["metric"], req["base_rate"]["lo"], req["base_rate"]["hi"]) == ("p_base", 0.05, 0.5)
    assert (req["guard_rate"]["metric"], req["guard_rate"]["lo"], req["guard_rate"]["hi"]) == ("guard_base", 0.002, 0.05)
    assert (req["primary_detected"]["metric"], req["primary_detected"]["lo"], req["primary_detected"]["hi"]) == ("p_primary", 0.0, 0.05)
    assert BASE.CANONICAL_SEED == 3412 and BASE.SEED_FREE_START == 3413


def test_needs_closed_by_domain():
    skel, dom = _skel(), _domain()
    assert set(skel["needs"]) <= set(dom["entities"])
    assert "metric_primary" in skel["needs"] and "table_events" in skel["needs"]
    assert skel["allowed_constants"] == ALLOWED


def test_fmt_conditions_published():
    dom = _domain()
    for k, fmt in FMT.items():
        assert dom["fmt"][k] == fmt


def test_numbers_registry_133(kit):
    rows = kit["numbers"]
    assert len(rows) == NUMBERS_COUNT == len({r["key"] for r in rows})
    kinds = {}
    for r in rows:
        kinds[r.get("kind")] = kinds.get(r.get("kind"), 0) + 1
    assert kinds == {"output": 118, "condition": 9, "constant": 6}, kinds
    n = {r["key"]: r for r in rows}
    for k, fmt in FMT.items():
        assert k in n and n[k]["fmt"] == fmt and n[k].get("kind") == "condition", k
    for k in ALLOWED:
        assert k in n and n[k].get("kind") == "constant", k


def test_canonical_numbers_and_verdict(kit):
    assert kit["truth"]["seed"] == 3412
    assert kit["truth"]["verdict"] == {"primary_significant": True, "guard_harm_detected": False,
                                       "ni_proven": False, "decision": "hold"}
    n = {r["key"]: r["value"] for r in kit["numbers"]}
    o = kit["truth"]["observed"]
    assert n["n_a"] == 21003 and n["n_b"] == 20917 and o["x_a"] == 1660 and o["x_b"] == 1951
    assert o["g_a"] == 323 and o["g_b"] == 308 and n["guard_a"] == pytest.approx(323 / 21003)
    assert n["p_primary"] < 0.05 and n["ci_low"] > 0
    assert n["decision"] == "hold"


def test_case_context_and_params():
    case = _case()
    assert set(B.CONTEXT_KEYS) <= set(case["context"])
    assert case["expect"] == {"primary_significant": True, "guard_harm_detected": False, "ni_proven": False}
    for k in ("p_base", "effect_primary", "guard_base", "effect_guard", "share_b", "alpha", "power",
              "mde_abs", "ni_margin", "srm_threshold", "n_dup_rows", "n_both_groups", "mobile_share"):
        assert k in case["params"], k
    assert case["data"] == {"users_per_day": 1500, "days": 28, "start_date": "2026-10-05"}


def test_tickets_lecture_06():
    tk = tomllib.loads((SKEL / "tickets.toml").read_text(encoding="utf-8"))
    assert tk["schema"] == "practice-tickets/2"
    assert tk["lecture"] == "06" and tk["practice"] == "p3-offline"
    assert len(tk["topics"]) == 11 and len(tk["ticket"]) == 30
    assert [c["id"] for c in tk["ticket"]] == [f"p3-{i:02d}" for i in range(1, 31)]
    assert all(c.get("topic") and c.get("question") for c in tk["ticket"])


def test_student_data_base(kit):
    out = kit["out"]
    names = sorted(p.name for p in (out / "student" / "data").iterdir())
    assert "truth.json" not in names
    for name in names:
        assert (out / "student" / "data" / name).read_bytes() == (out / "data" / name).read_bytes()
    assert len(json.loads((out / "student" / "practice.ipynb").read_text(encoding="utf-8"))["cells"]) == 8
