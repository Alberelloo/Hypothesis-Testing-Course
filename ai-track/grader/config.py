"""Единственный читатель конфига в пакете: делегирует ai-track/config/pre_pilot.py.

Допуски грейдера (PPA-09, PPA-10) и таймаут (PPA-11) читаются только здесь (спека AI-09).
"""
import importlib.util
import math
import numbers
from dataclasses import dataclass
from pathlib import Path

from . import GraderInputError

_PRE_PILOT = Path(__file__).resolve().parents[1] / "config" / "pre_pilot.py"


def load(path=None) -> dict:
    spec = importlib.util.spec_from_file_location("_ai_pre_pilot", _PRE_PILOT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.load(path)


@dataclass(frozen=True)
class Tolerances:
    rel: float       # PPA-09: относительный допуск замкнутой формы
    k: float         # PPA-10: множитель MCSE для Монте-Карло
    timeout_s: float  # PPA-11: таймаут одного прогона execute (DL-15)


def _positive(value, what):
    if isinstance(value, bool) or not isinstance(value, numbers.Real) or not math.isfinite(value) or not value > 0:
        raise GraderInputError(f"конфиг: {what} должен быть положительным конечным числом")
    return value


def _section(cfg, name, keys, ppa):
    try:
        sec = cfg[name]
        return [sec[k] for k in keys]
    except (KeyError, TypeError):
        raise GraderInputError(f"конфиг: {ppa}: нет {name}." + "/".join(keys)) from None


def tolerances(cfg) -> Tolerances:
    rel, kind = _section(cfg, "ppa_09", ("value", "kind"), "PPA-09")
    if kind != "rel":
        raise GraderInputError("конфиг: PPA-09: ppa_09.kind должен быть \"rel\"")
    rel = _positive(rel, "PPA-09: ppa_09.value")
    (k,) = _section(cfg, "ppa_10", ("k",), "PPA-10")
    k = _positive(k, "PPA-10: ppa_10.k")
    timeout, unit = _section(cfg, "ppa_11", ("value", "unit"), "PPA-11")
    if unit != "s":
        raise GraderInputError("конфиг: PPA-11: ppa_11.unit должен быть \"s\"")
    timeout = _positive(timeout, "PPA-11: ppa_11.value")
    return Tolerances(rel=rel, k=k, timeout_s=timeout)
