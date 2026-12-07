"""Параметры сценария: спецификация, разрешение с переопределениями, отпечаток (specs/AI-22.md, AI-22a).

`strict=False` — только для негативных тестов и исследований (ENG-4); реестр (AI-24) вызывает `strict=True`.
"""
import hashlib
from dataclasses import dataclass

from .io import canonical_json

KINDS = ("int", "float", "bool", "str")


@dataclass(frozen=True)
class ParamSpec:
    name: str
    unit: str
    default: object
    domain: tuple | None  # (lo, hi), включительно; None для bool/str
    corridor: tuple | None  # (lo, hi), включительно; None для bool/str
    kind: str


def _typed(spec: ParamSpec, value):
    """Проверка типа по `kind`; int для float приводится к float (единый отпечаток)."""
    if spec.kind not in KINDS:
        raise ValueError(f"{spec.name}: неизвестный kind {spec.kind!r}")
    if spec.kind == "bool":
        ok = type(value) is bool
    elif spec.kind == "str":
        ok = type(value) is str
    elif spec.kind == "int":
        ok = type(value) is int
    else:
        ok = type(value) in (int, float)
        if ok:
            value = float(value)
    if not ok:
        raise TypeError(f"{spec.name}: ожидался {spec.kind}, получено {type(value).__name__}: {value!r}")
    return value


def _inside(value, bounds) -> bool:
    lo, hi = bounds
    return lo <= value <= hi


def resolve(specs, overrides=None, strict=True) -> dict:
    """Значения по умолчанию + переопределения.

    Неизвестное имя → `KeyError`; вне `domain` → `ValueError` всегда;
    вне `corridor` → `ValueError` при `strict=True`.
    """
    by_name = {}
    for spec in specs:
        if spec.name in by_name:
            raise ValueError(f"параметр {spec.name!r} задан дважды")
        by_name[spec.name] = spec
    overrides = dict(overrides or {})
    unknown = sorted(set(overrides) - set(by_name))
    if unknown:
        raise KeyError(f"неизвестные параметры: {unknown}")
    resolved = {}
    for name, spec in by_name.items():
        value = _typed(spec, overrides.get(name, spec.default))
        if spec.domain is not None and not _inside(value, spec.domain):
            raise ValueError(f"{name} = {value!r} вне domain {spec.domain}")
        if strict and spec.corridor is not None and not _inside(value, spec.corridor):
            raise ValueError(f"{name} = {value!r} вне corridor {spec.corridor} (strict=True)")
        resolved[name] = value
    return resolved


def params_sha256(pack, scenario, params, engine_version) -> str:
    """sha256 (hex) от `canonical_json` пака, сценария, параметров и версии движка."""
    payload = {"pack": pack, "scenario": scenario, "params": params, "engine_version": engine_version}
    return hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()
