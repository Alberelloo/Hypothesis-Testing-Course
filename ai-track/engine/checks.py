"""Самопроверки сценария (specs/AI-22.md; AI-22b — `CheckResult`, AI-22c — остальное).

Без `assert`: под `python -O` проверки не должны исчезать (Р2).
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class CheckResult:
    name: str
    passed: bool
    observed: float | None
    rule: str


class ScenarioCheckFailed(Exception):
    """Вариант не принят: `failures` — проваленные проверки (`CheckResult`) в порядке сценария."""

    def __init__(self, failures):
        self.failures = list(failures)
        names = ", ".join(f.name for f in self.failures)
        super().__init__(f"проваленные самопроверки: {names}")


def first_failure(variant):
    """Имя первой проваленной проверки в порядке сценария; `None`, если все пройдены."""
    for result in variant.checks:
        if not result.passed:
            return result.name
    return None


def require(variant):
    """Бросает `ScenarioCheckFailed`, если вариант не принят; иначе возвращает его."""
    if not variant.accepted:
        raise ScenarioCheckFailed([r for r in variant.checks if not r.passed])
    return variant
