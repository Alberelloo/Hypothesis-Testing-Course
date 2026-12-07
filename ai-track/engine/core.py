"""Сборка варианта (specs/AI-22.md, AI-22b): validate_seed → resolve → generate → схема → checks."""
from dataclasses import dataclass

from . import ENGINE_VERSION
from .checks import CheckResult
from .io import canonical_json
from .pack import BreakageSpec
from .params import params_sha256, resolve
from .seeds import validate_seed


class SchemaError(Exception):
    """Нарушение схемы таблиц студента или утечка истины в таблицы (ENG-2, ENG-5)."""


@dataclass(frozen=True)
class Variant:
    pack: str
    scenario: str
    seed: int
    params: dict
    params_sha256: str
    breakages: tuple
    tables: dict
    truth: dict
    checks: list
    accepted: bool


def _check_schema(pack, expected, tables, truth, breakage_specs):
    if sorted(tables) != sorted(expected):
        raise SchemaError(f"таблицы {sorted(tables)} не совпадают с заявленными {sorted(expected)}")
    for name in expected:
        if name not in pack.tables:
            raise SchemaError(f"таблица {name!r} не описана в паке {pack.name!r}")
        spec, df = pack.tables[name], tables[name]
        if list(df.columns) != spec.column_names:
            raise SchemaError(f"{name}: столбцы {list(df.columns)} ≠ TableSpec {spec.column_names}")
    leaked = sorted({c for name in expected for c in tables[name].columns} & set(truth))
    if leaked:
        raise SchemaError(f"ENG-2: поля истины в таблицах студента: {leaked}")
    # ENG-5: ключ строки уникален. Поломка нарушает схему намеренно — её обнаруживает заявленная
    # самопроверка сценария (ENG-3, ENG-4). Снимается проверка только для таблиц из `violates_unique`
    # включённых поломок; поломка без объявления (`None`) снимает её со всех таблиц (Р5 спеки).
    exempt = set()
    for b in breakage_specs:
        if b.violates_unique is None:
            exempt.update(expected)
        else:
            unknown = sorted(set(b.violates_unique) - set(expected))
            if unknown:
                raise SchemaError(f"поломка {b.name!r}: violates_unique содержит неизвестные таблицы {unknown}")
            exempt.update(b.violates_unique)
    for name in expected:
        if name in exempt:
            continue
        key = pack.tables[name].key
        if tables[name].duplicated(subset=key).any():
            raise SchemaError(f"ENG-5: ключ {key} таблицы {name!r} не уникален")


def _breakage_specs(scenario):
    specs = {}
    for b in scenario.allowed_breakages:
        spec = BreakageSpec(b) if isinstance(b, str) else b
        if not isinstance(spec, BreakageSpec):
            raise TypeError(f"поломка должна быть str или BreakageSpec: {b!r}")
        specs[spec.name] = spec
    return specs

def build_variant(pack, scenario, seed, overrides=None, breakages=(), strict=True) -> Variant:
    """Вариант сценария на зерне: таблицы студента, истина, самопроверки, признак принятия."""
    seed = validate_seed(seed)
    if isinstance(scenario, str):
        scenario = pack.scenarios[scenario]
    params = resolve(scenario.params, overrides, strict=strict)
    if isinstance(breakages, str):
        raise ValueError(f"breakages — последовательность имён, а не строка: {breakages!r}")
    breakages = tuple(sorted(set(breakages)))
    allowed = _breakage_specs(scenario)
    unknown = [b for b in breakages if b not in allowed]
    if unknown:
        raise ValueError(f"неизвестные поломки {unknown}; допустимы {sorted(allowed)}")
    tables, truth = scenario.generate(seed, params, breakages)
    truth = dict(truth)
    truth["breakages"] = ",".join(breakages)
    canonical_json(truth)  # истина — только скаляры Python (TypeError иначе)
    # Набор таблиц может зависеть от параметров (DL-10: `orders_pre` только при pre_period = true).
    expected = scenario.tables_for(params) if hasattr(scenario, "tables_for") else scenario.tables
    _check_schema(pack, expected, tables, truth, [allowed[b] for b in breakages])
    results = list(scenario.checks(tables, truth, params, seed))
    for r in results:
        if not isinstance(r, CheckResult):
            raise TypeError(f"проверка вернула {type(r).__name__}, ожидался CheckResult")
    return Variant(pack=pack.name, scenario=scenario.name, seed=seed, params=params,
                   params_sha256=params_sha256(pack.name, scenario.name, params, ENGINE_VERSION),
                   breakages=breakages, tables=tables, truth=truth, checks=results,
                   accepted=all(r.passed for r in results))
