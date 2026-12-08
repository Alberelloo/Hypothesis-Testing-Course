"""Интерфейс доменного пака (specs/AI-22.md, AI-22b): схемы таблиц, метрики, сценарии."""
from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class FieldSpec:
    name: str
    dtype: str
    unit: str
    description: str


@dataclass(frozen=True)
class TableSpec:
    name: str
    columns: list  # list[FieldSpec], порядок = порядок столбцов в выводе
    key: list  # list[str], уникальный ключ строки (ENG-5)

    @property
    def column_names(self):
        return [c.name for c in self.columns]


@dataclass(frozen=True)
class MetricSpec:
    name: str
    unit: str
    definition: str


@dataclass(frozen=True)
class BreakageSpec:
    """Поломка сценария. `violates_unique` — таблицы, ключ которых поломка вправе нарушать (ENG-5);
    `None` — без объявления (Р5: в режиме с такой поломкой уникальность ключей снимается со всех таблиц)."""

    name: str
    violates_unique: tuple | None = None


@runtime_checkable
class Scenario(Protocol):
    """Сценарий пака: параметры, допустимые поломки, таблицы студента, генерация и самопроверки."""

    name: str
    params: list  # list[ParamSpec]
    allowed_breakages: list  # list[str | BreakageSpec]; str ≡ BreakageSpec(name)
    tables: list  # list[str] — имена таблиц студента; если набор зависит от параметров, сценарий
    # дополнительно определяет `tables_for(params) -> list[str]` (используется `build_variant` вместо `tables`)

    def generate(self, seed, params, breakages):
        """→ (tables: dict[str, DataFrame], truth: dict скаляров)."""

    def checks(self, tables, truth, params, seed):
        """→ list[CheckResult] в порядке сценария."""


@dataclass(frozen=True)
class Pack:
    name: str
    tables: dict = field(default_factory=dict)  # dict[str, TableSpec]
    metrics: dict = field(default_factory=dict)  # dict[str, MetricSpec]
    scenarios: dict = field(default_factory=dict)  # dict[str, Scenario]
