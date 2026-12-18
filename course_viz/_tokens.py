"""Чтение единого источника значений курса: design/tokens.json и figures/fonts/*.ttf.

Пакет course_viz только читает токены и шрифты (ADR 0047 D1/D2); литералов цветов в коде нет.
Токены читаются один раз при импорте модуля.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOKENS_PATH = ROOT / "design" / "tokens.json"
FONTS_DIR = ROOT / "figures" / "fonts"

with open(TOKENS_PATH, encoding="utf-8") as _f:
    TOKENS = json.load(_f)

PALETTE_DATA = dict(TOKENS["palette"]["data"])
THEMES = TOKENS["themes"]
FIGURE_LIGHT = TOKENS["figure"]["light"]
ROLES = TOKENS["roles"]


def token_path(path):
    """Значение по точечному пути в tokens.json (например, 'figure.light.axes-edge')."""
    node = TOKENS
    for part in path.split("."):
        node = node[part]
    return node
