"""AI-38: загрузчик providers.toml — выбор провайдеров P4 (секция [transcription]; AI-18 добавит [analyst]).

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

ALLOWED = {"transcription": {"provider", "glossary", "language"}}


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
            if not isinstance(v, str):
                raise ValueError(f"providers.toml: [{section}].{k} должен быть строкой")
    return cfg
