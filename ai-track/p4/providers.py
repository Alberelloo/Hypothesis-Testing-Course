"""AI-38: загрузчик providers.toml — выбор провайдеров P4 (секции [transcription] и [analyst], AI-18).

Закрытый набор ключей: лишний ключ или секция — ValueError. Глоссарий и язык живут здесь, а не в
ai-track/config/pre_pilot.toml (test_AI_05 сверяет его секции точно); значение ppa_16.glossary_path заморожено (PPA-16).
Приватный providers.toml лежит рядом (вне git); без него читается providers.example.toml.
"""
from __future__ import annotations

import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_PATH = HERE / "providers.toml"
EXAMPLE_PATH = HERE / "providers.example.toml"

ALLOWED = {"transcription": {"provider", "glossary", "language"},
           "analyst": {"provider", "price_in_usd_per_mtok", "price_out_usd_per_mtok", "price_source", "price_date"}}
# Цены тарифа (USD за 10^6 токенов) — факты тарифа с источником и датой, не допущения пилота; числа.
NUMERIC = {"analyst": {"price_in_usd_per_mtok", "price_out_usd_per_mtok"}}


def load(path=None) -> dict:
    p = Path(path) if path is not None else (DEFAULT_PATH if DEFAULT_PATH.exists() else EXAMPLE_PATH)
    with p.open("rb") as f:
        cfg = tomllib.load(f)
    for section, body in cfg.items():
        if section not in ALLOWED:
            raise ValueError(f"providers.toml: неизвестная секция {section!r}; допустимы {sorted(ALLOWED)}")
        extra = set(body) - ALLOWED[section]
        if extra:
            raise ValueError(f"providers.toml: лишние ключи в [{section}]: {sorted(extra)}")
        for k, v in body.items():
            if k in NUMERIC.get(section, ()):
                if isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0:
                    raise ValueError(f"providers.toml: [{section}].{k} должен быть неотрицательным числом")
            elif not isinstance(v, str):
                raise ValueError(f"providers.toml: [{section}].{k} должен быть строкой")
    return cfg
