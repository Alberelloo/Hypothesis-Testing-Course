"""Минимальный загрузчик предпилотной конфигурации (DL-07, спека AI-05).

Других читателей конфига здесь нет: AI-09, AI-19, AI-38 читают свои секции сами.
"""
import tomllib
import warnings
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parent / "pre_pilot.toml"


def load(path=None) -> dict:
    """Читает pre_pilot.toml (по умолчанию — рядом с модулем) в словарь секций ppa_NN."""
    p = Path(path) if path is not None else DEFAULT_PATH
    with p.open("rb") as f:
        return tomllib.load(f)


def glossary_path(cfg) -> str | None:
    """Путь к глоссарию PPA-16 или None, если он не задан (пустая строка) — с предупреждением, не молча.

    Существование файла не проверяется (это AI-38).
    """
    value = cfg["ppa_16"]["glossary_path"]
    if value == "":
        warnings.warn("PPA-16: глоссарий не задан (glossary_path пуст)", UserWarning, stacklevel=2)
        return None
    return value
