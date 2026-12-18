"""course_viz — библиотека архетипов объясняющих фигур курса (VIS-03).

Только рисует: принимает готовые данные, значения стиля берёт из design/tokens.json и
figures/fonts/*.ttf. Статистику не считает; scipy/pandas/statsmodels не импортирует.
"""
from . import archetypes, core
from .archetypes import (
    aa_barometer,
    design_plane,
    effect_ci,
    forest,
    funnel,
    power_curve,
    trajectory_boundary,
    two_bells,
)
from .core import (
    color,
    fig,
    legend_outside,
    log_axis,
    save_pair,
    setup,
    stamp_assumption,
    title_takeaway,
)

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "core",
    "archetypes",
    "setup",
    "fig",
    "color",
    "title_takeaway",
    "stamp_assumption",
    "log_axis",
    "legend_outside",
    "save_pair",
    "two_bells",
    "power_curve",
    "design_plane",
    "aa_barometer",
    "trajectory_boundary",
    "forest",
    "effect_ci",
    "funnel",
]
