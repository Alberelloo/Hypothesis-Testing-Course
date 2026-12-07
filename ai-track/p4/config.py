"""AI-17: конфигурация P4 — подсхема `p4-package.schema.json#/properties/config` (ADR 0033 D5.2, D5.4)."""
from __future__ import annotations

import json
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parents[2]
PACKAGE_SCHEMA = ROOT / "ai-track" / "contracts" / "p4-package.schema.json"


class ConfigError(ValueError):
    """Конфигурация P4 невалидна или запрашивает режим, недоступный до калибровки."""


def config_schema() -> dict:
    return json.loads(PACKAGE_SCHEMA.read_text(encoding="utf-8"))["properties"]["config"]


def default_config() -> dict:
    """P4 выключен, режим формирующий (D5.3, D5.4)."""
    return {"p4": "off", "mode": "formative", "finalizer_role": "teacher"}


def validate_config(cfg) -> dict:
    validator = jsonschema.Draft202012Validator(config_schema())
    errors = sorted(f"{'/'.join(map(str, e.path)) or '<корень>'}: {e.message}" for e in validator.iter_errors(cfg))
    if errors:
        raise ConfigError("конфигурация P4 не проходит подсхему config: " + "; ".join(errors))
    if cfg["mode"] == "summative":
        raise ConfigError("итоговый режим требует записи калибровки AI-19; пороги PPA-01…PPA-03")
    return dict(cfg)


def load_config(path=None) -> dict:
    """Без пути — значения по умолчанию; иначе JSON-файл (обычно local/ преподавателя)."""
    if path is None:
        return validate_config(default_config())
    try:
        cfg = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ConfigError(f"не удалось прочитать конфигурацию: {exc}") from exc
    return validate_config(cfg)
