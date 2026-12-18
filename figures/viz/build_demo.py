"""figures/viz/build_demo.py — детерминированные данные и 16 SVG демо-архетипов course_viz.

Генератор только готовит готовые данные (numpy, фиксированный SEED; формулы для иллюстрации) и
вызывает архетипы course_viz с save=<figures/viz/demo-<имя>>. Сам пакет course_viz статистику не
считает. Повторный прогон байт-равен. Запуск: python figures/viz/build_demo.py.
"""
import sys
from math import erf, pi, sqrt
from pathlib import Path
from statistics import NormalDist

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import course_viz
from course_viz import archetypes

VIZ = ROOT / "figures" / "viz"
SEED = 20261218
TARGET_POWER = 0.8
ALPHA = 0.05
Z_TWO_SIDED = NormalDist().inv_cdf(1.0 - ALPHA / 2.0)


def _phi(values):
    """Нормальная функция распределения (только для подготовки демо-данных, не для пакета)."""
    arr = np.asarray(values, dtype=float)
    flat = np.array([0.5 * (1.0 + erf(float(v) / sqrt(2.0))) for v in arr.ravel()], dtype=float)
    return flat.reshape(arr.shape)


def data_two_bells():
    x = np.linspace(-4.0, 5.0, 500)
    sigma = 1.0
    density0 = np.exp(-0.5 * ((x / sigma) ** 2)) / (sigma * sqrt(2.0 * pi))
    density1 = np.exp(-0.5 * (((x - 1.5) / sigma) ** 2)) / (sigma * sqrt(2.0 * pi))
    threshold = NormalDist().inv_cdf(1.0 - ALPHA)
    return {"dist0": (x, density0), "dist1": (x, density1),
            "threshold": threshold, "labels": ("H0", "H1")}


def data_power_curve():
    n = np.logspace(2.0, 4.0, 80)
    delta = 0.2
    power = _phi(delta * np.sqrt(n) - Z_TWO_SIDED) + _phi(-delta * np.sqrt(n) - Z_TWO_SIDED)
    hit = np.where(power >= TARGET_POWER)[0]
    mde = float(n[hit[0]]) if hit.size else None
    return {"n": n, "power": power, "mde": mde, "target": TARGET_POWER}


def data_design_plane():
    n_axis = np.linspace(50.0, 1000.0, 60)
    mde_axis = np.linspace(0.05, 0.5, 60)
    n_grid, mde_grid = np.meshgrid(n_axis, mde_axis)
    power_grid = _phi(mde_grid * np.sqrt(n_grid) - Z_TWO_SIDED) + _phi(
        -mde_grid * np.sqrt(n_grid) - Z_TWO_SIDED)
    return {"n_grid": n_grid, "mde_grid": mde_grid, "power_grid": power_grid,
            "point": (300.0, 0.2)}


def data_aa_barometer():
    rng = np.random.default_rng(SEED)
    reps = 20000
    draws = rng.random((reps, 20))
    looks = (1, 2, 5, 20)
    labels = ["один взгляд", "2 взгляда", "5 взглядов", "20 взглядов"]
    fpr = np.array([float((draws[:, :k] <= ALPHA).any(axis=1).mean()) for k in looks])
    return {"labels": labels, "fpr": fpr, "nominal": ALPHA}


def data_trajectory_boundary():
    rng = np.random.default_rng(SEED + 1)
    steps = 200
    t = np.linspace(0.05, 1.0, steps)
    walk = np.cumsum(rng.normal(size=steps)) / np.sqrt(np.arange(1, steps + 1, dtype=float))
    stat = walk + 2.0 * t
    boundary = 2.0 / np.sqrt(t)
    return {"t": t, "stat": stat, "boundary": boundary}


def data_forest():
    estimates = np.array([0.12, 0.25, 0.08, 0.31, 0.18])
    ci_low = np.array([0.02, 0.10, -0.05, 0.12, 0.05])
    ci_high = np.array([0.22, 0.40, 0.21, 0.50, 0.31])
    labels = ["Когорта A", "Когорта B", "Когорта C", "Когорта D", "Когорта E"]
    return {"estimates": estimates, "ci_low": ci_low, "ci_high": ci_high,
            "labels": labels, "pooled": (0.18, 0.11, 0.25)}


def data_effect_ci():
    estimates = np.array([0.040, 0.025, -0.010, 0.018])
    ci_low = np.array([-0.010, 0.005, -0.040, -0.002])
    ci_high = np.array([0.090, 0.045, 0.020, 0.038])
    labels = ["вариант A", "вариант B", "вариант C", "вариант D"]
    return {"estimates": estimates, "ci_low": ci_low, "ci_high": ci_high,
            "labels": labels, "threshold": 0.02}


def data_funnel():
    rng = np.random.default_rng(SEED + 2)
    count = 30
    se = rng.uniform(0.02, 0.12, count)
    center = 0.1
    z = NormalDist().inv_cdf(0.975)
    effect = center + rng.normal(0.0, 1.0, count) * se
    se_grid = np.linspace(0.02, 0.12, 60)
    curves = [(center - z * se_grid, se_grid), (center + z * se_grid, se_grid)]
    return {"effect": effect, "se": se, "contour": {"center": center, "curves": curves}}


ARCHETYPES = (
    ("two_bells", data_two_bells),
    ("power_curve", data_power_curve),
    ("design_plane", data_design_plane),
    ("aa_barometer", data_aa_barometer),
    ("trajectory_boundary", data_trajectory_boundary),
    ("forest", data_forest),
    ("effect_ci", data_effect_ci),
    ("funnel", data_funnel),
)
BUILDERS = dict(ARCHETYPES)


def render(name, builder=None, save=None):
    """Рисует один архетип по готовым данным; save=<stem> пишет пару light/dark."""
    if name not in BUILDERS:
        raise KeyError(name)
    if builder is None:
        builder = BUILDERS[name]
    return getattr(archetypes, name)(**builder(), save=save)


def main():
    import matplotlib.pyplot as plt

    course_viz.setup("light")
    for name, builder in ARCHETYPES:
        figure = render(name, builder, save=VIZ / f"demo-{name}")
        plt.close(figure)
    files = sorted(p.name for p in VIZ.glob("demo-*-*.svg"))
    print(f"course_viz demo: архетипов {len(ARCHETYPES)}, SVG {len(files)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
