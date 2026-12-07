"""Тесты AI-23b (specs/AI-23.md, «Решение формана 2»): правило C3 — при θ = 0 и τ = 0 ICC и допуск по всем
дарксторам, как в П5; истина хранит значения, по которым вариант принят; тождество вердиктов C0–C5 пака и
`check_scenario` П5 на одних таблицах (DL-08)."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ai-track"))
from engine.core import build_variant  # noqa: E402
from engine.packs.ecom import PACK  # noqa: E402
from engine.params import resolve  # noqa: E402

GEN = ROOT / "1. Дизайн и анализ экспериментов" / "П5. Кластерные AB тесты на практике" / "data" / "generate_data.py"
SC = PACK.scenarios["p5_clusters"]
P = resolve(SC.params, {}, strict=True)


def _p5():
    spec = importlib.util.spec_from_file_location("gen_p5_ai23b", GEN)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


P5 = _p5()


def _p5_first_failure(a, o, seed):
    """Имя первой проваленной проверки check_scenario П5 (по префиксу сообщения assert); None — все пройдены."""
    try:
        P5.check_scenario(a, o, seed=seed)
    except AssertionError as e:
        msg = str(e)
        return msg.split(":")[0] if msg.startswith("C") else "closed_form"
    return None


def _pack_first_failure(results):
    return next((c.name for c in results if not c.passed), None)


def _divergences(seeds):
    out = []
    for s in seeds:
        v = build_variant(PACK, SC, s)
        engine_tables = (v.tables["assignments"], v.tables["orders"], v.checks)
        a, o = P5.generate(s)
        p5_tables = (a, o, SC.checks({"assignments": a, "orders": o}, {}, P, s))
        for src, (ta, to, res) in (("engine", engine_tables), ("p5gen", p5_tables)):
            ours, theirs = _pack_first_failure(res), _p5_first_failure(ta, to, s)
            if ours != theirs:
                out.append((src, s, ours, theirs))
    return out


def test_verdicts_identical_with_p5_seeds_1_20():
    assert _divergences(range(1, 21)) == []


@pytest.mark.slow
def test_verdicts_identical_with_p5_seeds_1_300():
    assert _divergences(range(1, 301)) == []


def test_c3_all_stores_when_no_treatment_and_truth_matches():
    for s in range(1, 6):
        v = build_variant(PACK, SC, s)
        ref = P5.analyze(v.tables["assignments"], v.tables["orders"])
        for key in ("icc_hat", "icc_se", "icc_tol"):
            assert v.truth[key] == float(ref[key]), (s, key)
        c3 = [c for c in v.checks if c.name == "C3"][0]
        assert c3.observed == v.truth["icc_hat"] and "все дарксторы" in c3.rule
        assert c3.passed == (abs(v.truth["icc_hat"] - v.truth["icc"]) <= v.truth["icc_tol"])


def test_truth_icc_is_control_based_when_treated():
    for s in range(1, 6):
        v = build_variant(PACK, SC, s, {"theta": 5.0}, strict=False)
        c3 = [c for c in v.checks if c.name == "C3"][0]
        assert "контроль" in c3.rule and c3.observed == v.truth["icc_hat"]
        assert f"{v.truth['icc_tol']:.4f}" in c3.rule
        assert c3.passed == (abs(v.truth["icc_hat"] - v.truth["icc"]) <= v.truth["icc_tol"])
