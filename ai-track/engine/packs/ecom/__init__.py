"""Доменный пак ecom: дарксторы, заказы, сценарий П5 (specs/AI-23.md; ADR 0033 D4.1, D4.5).

Схема таблиц, метрики, параметры и пороги читаются из `pack.toml` — единственного места чисел пака.
"""
import tomllib
from pathlib import Path

from ...pack import FieldSpec, MetricSpec, Pack, TableSpec
from ...params import ParamSpec
from .scenario_p5 import P5Clusters

TOML_PATH = Path(__file__).with_name("pack.toml")


def _bounds(raw):
    return None if raw is None else tuple(raw)


def load_config(path=TOML_PATH):
    """Содержимое `pack.toml` (dict)."""
    with open(path, "rb") as f:
        return tomllib.load(f)


def build_pack(cfg):
    tables = {
        name: TableSpec(name, [FieldSpec(f["name"], f["dtype"], f["unit"], f["description"]) for f in t["fields"]],
                        key=list(t["key"]))
        for name, t in cfg["tables"].items()
    }
    metrics = {name: MetricSpec(name, m["unit"], m["definition"]) for name, m in cfg["metrics"].items()}
    sc = cfg["scenarios"]["p5_clusters"]
    params = [ParamSpec(name, s["unit"], s["default"], _bounds(s.get("domain")), _bounds(s.get("corridor")),
                        s["kind"]) for name, s in sc["params"].items()]
    scenario = P5Clusters(params, sc["checks"], sc["tables"], sc["tables_pre"])
    return Pack(name=cfg["name"], tables=tables, metrics=metrics, scenarios={scenario.name: scenario})


PACK = build_pack(load_config())

__all__ = ["PACK", "TOML_PATH", "build_pack", "load_config"]
