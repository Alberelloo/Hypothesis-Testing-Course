"""Тесты AI-22 (specs/AI-22.md): INV-22-2 (ENG-2, ENG-5), INV-22-3 (ENG-3, критерий 5), критерии 4 и 6."""
import dataclasses
import importlib
import pkgutil
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ai-track"))
import engine.packs  # noqa: E402
from engine.core import SchemaError, build_variant  # noqa: E402
from engine.pack import BreakageSpec, FieldSpec, Pack, TableSpec  # noqa: E402
from engine.packs._toy import PACK as TOY  # noqa: E402
from engine.primitives import balanced_assignment, cluster_treatment_effects  # noqa: E402
from engine.seeds import stream  # noqa: E402


def _all_packs():
    packs = []
    for info in pkgutil.iter_modules(engine.packs.__path__):
        if info.ispkg:
            packs.append(importlib.import_module(f"engine.packs.{info.name}").PACK)
    return packs


def test_inv_22_2_no_truth_in_tables_and_unique_keys():
    packs = _all_packs()
    assert "_toy" in {p.name for p in packs}
    for pack in packs:
        for name, scenario in pack.scenarios.items():
            v = build_variant(pack, scenario, 1)
            cols = {c for t in v.tables.values() for c in t.columns}
            assert cols & set(v.truth) == set(), (pack.name, name)
            for tname, df in v.tables.items():
                key = pack.tables[tname].key
                assert not df.duplicated(subset=key).any(), (pack.name, name, tname)
                assert list(df.columns) == pack.tables[tname].column_names


class _Leaky:
    """Подменный сценарий: кладёт поле истины `theta` в таблицу units."""

    def __init__(self, base):
        self.base = base
        self.name, self.params = "leaky", base.params
        self.allowed_breakages, self.tables = base.allowed_breakages, base.tables

    def generate(self, seed, params, breakages):
        tables, truth = self.base.generate(seed, params, breakages)
        tables["units"] = tables["units"].assign(theta=truth["theta"])
        return tables, truth

    def checks(self, tables, truth, params, seed):
        return self.base.checks(tables, truth, params, seed)


class _DupKey(_Leaky):
    """Подменный сценарий: дублирует строку events без объявленной поломки."""

    def generate(self, seed, params, breakages):
        tables, truth = self.base.generate(seed, params, breakages)
        ev = tables["events"]
        tables["events"] = ev.iloc[np.r_[np.arange(len(ev)), 0]].reset_index(drop=True)
        return tables, truth


def test_criterion_4_leak_raises_schema_error():
    base = TOY.scenarios["clusters"]
    units = TOY.tables["units"]
    leaky_units = TableSpec("units", units.columns + [FieldSpec("theta", "float", "", "утечка")], units.key)
    pack = dataclasses.replace(TOY, tables={**TOY.tables, "units": leaky_units})
    with pytest.raises(SchemaError, match="ENG-2"):
        build_variant(pack, _Leaky(base), 1)


def test_eng_5_duplicate_key_in_clean_mode_raises():
    with pytest.raises(SchemaError, match="ENG-5"):
        build_variant(TOY, _DupKey(TOY.scenarios["clusters"]), 1)


def test_schema_column_order_enforced():
    base = TOY.scenarios["clusters"]

    class _Reordered(_Leaky):
        def generate(self, seed, params, breakages):
            tables, truth = base.generate(seed, params, breakages)
            tables["events"] = tables["events"][["unit_id", "event_id", "value"]]
            return tables, truth

    with pytest.raises(SchemaError):
        build_variant(TOY, _Reordered(base), 1)


def test_inv_22_3_breakages_in_truth():
    assert build_variant(TOY, "clusters", 1).truth["breakages"] == ""
    v = build_variant(TOY, "clusters", 1, breakages=("duplicate_events",))
    assert v.truth["breakages"] == "duplicate_events"
    assert v.breakages == ("duplicate_events",)
    with pytest.raises(ValueError):
        build_variant(TOY, "clusters", 1, breakages=("no_such_breakage",))


def test_criterion_6_balanced_assignment():
    for s in range(1, 51):
        a = balanced_assignment(stream(s, "assign"), 12, 5)
        assert a.dtype == bool and len(a) == 12 and int(a.sum()) == 5


def test_criterion_6_tau_zero_does_not_consume_stream():
    rng = stream(7, "theta_j")
    eff = cluster_treatment_effects(rng, 10, 0.5, 0.0)
    assert np.array_equal(eff, np.full(10, 0.5))
    assert rng.random() == stream(7, "theta_j").random()
    rng2 = stream(7, "theta_j")
    cluster_treatment_effects(rng2, 10, 0.5, 1.0)
    assert rng2.random() != stream(7, "theta_j").random()


def test_heterogeneity_truth_targets():
    v0 = build_variant(TOY, "clusters", 3)
    assert v0.truth["theta_cluster_avg"] == v0.truth["theta_unit_avg"] == v0.truth["theta"]
    v1 = build_variant(TOY, "clusters", 3, overrides={"tau": 1.0})
    assert v1.truth["theta_cluster_avg"] != v1.truth["theta_unit_avg"]


class _DupByBreakage(_Leaky):
    """Подменный сценарий: поломка `dup` с `violates_unique=("events",)` дублирует строку таблицы `target`."""

    def __init__(self, base, target):
        super().__init__(base)
        self.target = target
        self.allowed_breakages = [BreakageSpec("dup", violates_unique=("events",)), "legacy"]

    def generate(self, seed, params, breakages):
        tables, truth = self.base.generate(seed, params, ())
        if breakages:
            df = tables[self.target]
            tables[self.target] = df.iloc[np.r_[np.arange(len(df)), 0]].reset_index(drop=True)
        return tables, truth


def test_breakage_violates_unique_only_declared_tables():
    base = TOY.scenarios["clusters"]
    v = build_variant(TOY, _DupByBreakage(base, "events"), 1, breakages=("dup",))
    assert v.truth["breakages"] == "dup"
    with pytest.raises(SchemaError, match="ENG-5.*units"):
        build_variant(TOY, _DupByBreakage(base, "units"), 1, breakages=("dup",))
    # поломка без объявления (str) — Р5: снимает проверку со всех таблиц
    build_variant(TOY, _DupByBreakage(base, "units"), 1, breakages=("legacy",))


def test_breakage_violates_unique_unknown_table():
    base = TOY.scenarios["clusters"]
    sc = _DupByBreakage(base, "events")
    sc.allowed_breakages = [BreakageSpec("dup", violates_unique=("no_such_table",))]
    with pytest.raises(SchemaError, match="violates_unique"):
        build_variant(TOY, sc, 1, breakages=("dup",))
