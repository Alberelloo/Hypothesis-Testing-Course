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
