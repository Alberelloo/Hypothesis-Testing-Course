"""P1-04-2: необязательная таблица `[plan]` кейса и необязательные ключи контекста (specs/P1-04.md §4).

`practice-case/2` версию не меняет: без `[plan]` план прежний (П2–П7, литерал ниже), с `[plan]` —
`metrics` с именами домена, показываемые ключи `[params]`/`[data]`, скалярные `fields` и правила.
`_check_keys` получает `optional`: отсутствие необязательного ключа и его присутствие — не ошибка,
неизвестный ключ и отсутствие обязательного — ошибка.
"""
import copy
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0, str(ROOT))

from practice_kit import build as B      # noqa: E402

KIT = ROOT / "practice-kit"
CASES = KIT / "cases"

# Литерал `_plan` без `[plan]` — из build.py до P1-04-2 (JSON-ключи и значения П2–П7 побайтно прежние).
LEGACY_PLAN = {
    "metric_primary": "конверсия в заказ",
    "metric_secondary": "средний чек",
    "metric_guard": "доля ошибок оплаты",
    "primary_two_sided": True,
    "secondary_family_size": 1,
    "p_base": 0.32,
    "mde_abs": 0.01,
    "share_b": 0.2,
    "alpha": 0.05,
    "power": 0.8,
    "ni_margin": 0.002,
    "srm_threshold": 0.001,
    "users_per_day": 8000,
    "days": 14,
    "start_date": "2026-10-05",
    "decision_rule": ("rollout, если по основной метрике двусторонний p-value ниже alpha и нижняя граница "
                      "интервала уровня 1 − alpha выше нуля, а по контрольной метрике неухудшение доказано: "
                      "верхняя граница одностороннего интервала не выше ni_margin; иначе hold"),
    "srm_rule": "p-value критерия хи-квадрат против сплита плана ниже srm_threshold — эффекты не считаются",
}


def _case(case_id):
    case = tomllib.loads((CASES / case_id / "case.toml").read_text(encoding="utf-8"))
    domain = tomllib.loads((KIT / "domains" / case["domain"] / "domain.toml").read_text(encoding="utf-8"))
    return case, domain["entities"]


def test_constants_optional_sets():
    # P1-05: к необязательным полям кейса добавился id генератора `dgp` (отсутствие = ecom-checkout/1).
    assert B.CASE_OPTIONAL == frozenset(("plan", "dgp"))
    assert B.CONTEXT_OPTIONAL == frozenset(("if_harm_detected", "if_harm_missed", "if_ni_failed", "if_ni_proven"))
    assert B.PLAN_METRIC_KINDS == ("share", "value", "ratio", "percentile")


def test_plan_legacy_without_plan_is_literal_for_p2():
    case, entities = _case("p2-checkout-ecom")
    assert "plan" not in case
    assert B._plan(case, entities) == LEGACY_PLAN


def test_plan_with_plan_shape():
    case, entities = _case("p2-checkout-ecom")
    doc = copy.deepcopy(case)
    doc["plan"] = {
        "metrics": [
            {"role": "primary", "metric": "metric_primary", "kind": "share", "unit": "доля пользователей"},
            {"role": "secondary", "metric": "metric_secondary", "kind": "value", "unit": "средний чек, ₽"},
        ],
        "fields": {"horizon_days": 30, "mde_abs_plan": 0.02},
        "show": ["alpha", "power", "share_b", "srm_threshold", "users_per_day", "days", "start_date"],
        "decision_rule": "выкатка, если p < alpha и нижняя граница выше нуля; иначе hold",
        "srm_rule": "ниже порога — эффекты не считаются",
    }
    B._validate_plan(doc, entities, "case.toml")
    plan = B._plan(doc, entities)
    assert "metric_primary" not in plan and "ni_margin" not in plan
    assert plan["metrics"] == [
        {"role": "primary", "name": entities["metric_primary"], "kind": "share", "unit": "доля пользователей"},
        {"role": "secondary", "name": entities["metric_secondary"], "kind": "value", "unit": "средний чек, ₽"},
    ]
    assert plan["alpha"] == doc["params"]["alpha"] and plan["power"] == doc["params"]["power"]
    assert plan["share_b"] == doc["params"]["share_b"]
    assert plan["users_per_day"] == doc["data"]["users_per_day"] == 8000
    assert plan["days"] == doc["data"]["days"] and plan["start_date"] == doc["data"]["start_date"]
    assert plan["horizon_days"] == 30 and plan["mde_abs_plan"] == 0.02
    assert plan["decision_rule"] == doc["plan"]["decision_rule"]
    assert plan["srm_rule"] == doc["plan"]["srm_rule"]
    assert set(plan) == {"metrics", *doc["plan"]["show"], *doc["plan"]["fields"], "decision_rule", "srm_rule"}


def _with_plan():
    case, entities = _case("p2-checkout-ecom")
    case = copy.deepcopy(case)
    case["plan"] = {
        "metrics": [{"role": "primary", "metric": "metric_primary", "kind": "share", "unit": "доля"}],
        "fields": {"horizon_days": 30},
        "show": ["alpha"],
        "decision_rule": "правило",
        "srm_rule": "правило",
    }
    return case, entities


@pytest.mark.parametrize("mutate, needle", [
    (lambda p: p.update({"metrics": []}), "metrics"),
    (lambda p: p["metrics"][0].update({"kind": "median"}), "kind"),
    (lambda p: p["metrics"][0].update({"metric": "metric_unknown"}), "metric"),
    (lambda p: p["metrics"][0].update({"unit": "  "}), "unit"),
    (lambda p: p["metrics"].append(dict(p["metrics"][0])), "роли"),
    (lambda p: p.update({"show": ["alpha", "no_such_key"]}), "show"),
    (lambda p: p["fields"].update({"horizon_days": "тридцать"}), "fields"),
    (lambda p: p.update({"decision_rule": 5}), "decision_rule"),
    (lambda p: p.update({"unknown": 1}), "неизвестные поля"),
    (lambda p: p["metrics"][0].pop("unit"), "обязательных"),
])
def test_plan_validation_rejects_bad_plan(mutate, needle):
    case, entities = _with_plan()
    mutate(case["plan"])
    with pytest.raises(B.BuildError, match=needle):
        B._validate_plan(case, entities, "case.toml")


def test_check_keys_optional_present_absent_and_unknown():
    B._check_keys({"a": 1}, frozenset({"a"}), "x")
    B._check_keys({"a": 1, "opt": 2}, frozenset({"a"}), "x", optional=frozenset({"opt"}))
    with pytest.raises(B.BuildError, match="неизвестные поля"):
        B._check_keys({"a": 1, "opt": 2}, frozenset({"a"}), "x")
    with pytest.raises(B.BuildError, match="нет обязательных полей"):
        B._check_keys({"a": 1}, frozenset({"a", "opt"}), "x", optional=frozenset({"opt"}))
    with pytest.raises(B.BuildError, match="неизвестные поля"):
        B._check_keys({"a": 1, "zzz": 2}, frozenset({"a"}), "x", optional=frozenset({"opt"}))


def test_all_cases_have_required_context_keys():
    """P2–P7 и P1: обязательные ключи контекста на месте; лишних — нет."""
    paths = sorted(CASES.glob("*/case.toml"))
    assert len(paths) >= 7
    for path in paths:
        case = tomllib.loads(path.read_text(encoding="utf-8"))
        context = case["context"]
        assert set(B.CONTEXT_KEYS) <= set(context), (path.parent.name, sorted(set(B.CONTEXT_KEYS) - set(context)))
        assert set(context) <= (set(B.CONTEXT_KEYS) | set(B.CONTEXT_OPTIONAL)), path.parent.name
        assert set(B.CASE_KEYS) <= set(case), path.parent.name
        assert set(case) <= (set(B.CASE_KEYS) | set(B.CASE_OPTIONAL)), path.parent.name
