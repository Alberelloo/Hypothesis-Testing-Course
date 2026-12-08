"""AI-17: конфигурация P4 — подсхема `p4-package.schema.json#/properties/config` (ADR 0033 D5.2, D5.4)."""
from __future__ import annotations

import json
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parents[2]
PACKAGE_SCHEMA = ROOT / "ai-track" / "contracts" / "p4-package.schema.json"
CALIBRATION_SCHEMA = ROOT / "ai-track" / "p4" / "schemas" / "calibration-record.schema.json"


class ConfigError(ValueError):
    """Конфигурация P4 невалидна или запрашивает режим, недоступный до калибровки."""


def config_schema() -> dict:
    return json.loads(PACKAGE_SCHEMA.read_text(encoding="utf-8"))["properties"]["config"]


def default_config() -> dict:
    """P4 выключен, режим формирующий (D5.3, D5.4)."""
    return {"p4": "off", "mode": "formative", "finalizer_role": "teacher"}


def calibration_errors(record) -> list[str]:
    """Ошибки записи калибровки по calibration-record.schema.json (AI-19)."""
    schema = json.loads(CALIBRATION_SCHEMA.read_text(encoding="utf-8"))
    return sorted(f"{'/'.join(map(str, e.path)) or '<корень>'}: {e.message}"
                  for e in jsonschema.Draft202012Validator(schema).iter_errors(record))


def validate_config(cfg, calibration_record=None) -> dict:
    """summative — только с валидной записью калибровки AI-19, где summative_allowed = true (INV-11).

    Совпадение записи с текущими моделью, промптом и рубрикой (D5.5) проверяет batch.py.
    """
    validator = jsonschema.Draft202012Validator(config_schema())
    errors = sorted(f"{'/'.join(map(str, e.path)) or '<корень>'}: {e.message}" for e in validator.iter_errors(cfg))
    if errors:
        raise ConfigError("конфигурация P4 не проходит подсхему config: " + "; ".join(errors))
    if cfg["mode"] == "summative":
        if calibration_record is None:
            raise ConfigError("итоговый режим требует записи калибровки AI-19; пороги PPA-01…PPA-03")
        errs = calibration_errors(calibration_record)
        if errs:
            raise ConfigError("запись калибровки AI-19 не проходит схему: " + "; ".join(errs))
        if calibration_record["summative_allowed"] is not True:
            raise ConfigError("запись калибровки AI-19: summative_allowed = false, причины "
                              f"{calibration_record['reasons']}")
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
