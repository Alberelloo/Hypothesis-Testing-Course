"""Тесты AI-22d (дефект ядра, найденный в AI-23): набор таблиц сценария может зависеть от параметров.

`build_variant` сверяет таблицы с `scenario.tables_for(params)`, если сценарий его определяет, иначе со
`scenario.tables` (DL-10: `orders_pre` пака ecom — только при `pre_period = true`).
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ai-track"))
from engine.core import SchemaError, build_variant  # noqa: E402
from engine.packs._toy import PACK as TOY  # noqa: E402


class _Dyn:
    """Сценарий `_toy`, у которого `events` объявлена только при theta ≠ 0."""

    def __init__(self, base, drop_events):
        self.base, self.drop_events = base, drop_events
        self.name, self.params = "dyn", base.params
        self.allowed_breakages, self.tables = [], ["units"]

    def tables_for(self, params):
        return ["units"] if params["theta"] == 0 else ["units", "events"]

    def generate(self, seed, params, breakages):
        tables, truth = self.base.generate(seed, params, breakages)
        if self.drop_events:
            tables.pop("events")
        return tables, truth

    def checks(self, tables, truth, params, seed):
        return []


def test_tables_for_used_when_defined():
    base = TOY.scenarios["clusters"]
    v = build_variant(TOY, _Dyn(base, drop_events=False), 1, {"theta": 0.5})
    assert sorted(v.tables) == ["events", "units"]
    v = build_variant(TOY, _Dyn(base, drop_events=True), 1, {"theta": 0.0})
    assert sorted(v.tables) == ["units"]
    with pytest.raises(SchemaError):
        build_variant(TOY, _Dyn(base, drop_events=False), 1, {"theta": 0.0})


def test_static_tables_without_tables_for():
    v = build_variant(TOY, "clusters", 1)
    assert sorted(v.tables) == sorted(TOY.scenarios["clusters"].tables)
