"""course_viz.archetypes — 8 архетипов v1: готовые данные -> рисунок.

Библиотека только рисует: массивы (эффекты, мощности, FPR, границы, интервалы) приходят
готовыми из ноутбука/генератора; тесты, распределения и выборки в пакете не считаются.
Роли и цвета — только через core.color(role); обязательные подписи — title_takeaway,
оси, stamp_assumption и legend_outside там, где они требуются спекой VIS-03.
Каждая функция возвращает Figure; при save=<stem> сохраняет пару light/dark (core.save_pair).
"""
import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Polygon

from .core import (
    _ensure_setup,
    color,
    fig as make_fig,
    legend_outside,
    log_axis,
    save_pair,
    stamp_assumption,
    title_takeaway,
)


def _axes(ax, kind):
    _ensure_setup()
    if ax is None:
        figure, ax = make_fig(kind)
    else:
        figure = ax.figure
    return figure, ax


def _finish(figure, save):
    if save is not None:
        save_pair(figure, save)
    return figure


def _as_curve(data):
    """Готовая кривая (x, плотность) или выборка (тогда плотность — гистограмма, детерминированно)."""
    try:
        arr = np.asarray(data, dtype=float)
    except (TypeError, ValueError):
        arr = None
    if arr is not None and arr.ndim == 2 and arr.shape[0] == 2:
        return arr[0], arr[1]
    if isinstance(data, (tuple, list)) and len(data) == 2:
        x = np.asarray(data[0], dtype=float)
        y = np.asarray(data[1], dtype=float)
        if x.ndim == 1 and y.ndim == 1 and x.shape == y.shape:
            return x, y
    if arr is None:
        arr = np.asarray(data, dtype=float).ravel()
    else:
        arr = arr.ravel()
    counts, edges = np.histogram(arr, bins=40, density=True)
    centers = 0.5 * (edges[1:] + edges[:-1])
    return centers, counts


def two_bells(dist0, dist1, threshold=None, labels=("H0", "H1"), ax=None, save=None, title=None):
    """Два колокола H0/H1 и порог: alpha-зона H0 за порогом, beta-зона H1 до порога, мощность — H1 за порогом."""
    x0, y0 = _as_curve(dist0)
    x1, y1 = _as_curve(dist1)
    figure, ax = _axes(ax, "wide2")
    if threshold is None:
        lo = max(float(x0.min()), float(x1.min()))
        hi = min(float(x0.max()), float(x1.max()))
        xs = np.linspace(lo, hi, 400)
        threshold = float(xs[np.argmin(np.abs(np.interp(xs, x0, y0) - np.interp(xs, x1, y1)))])
    threshold = float(threshold)
    ax.plot(x0, y0, color=color("h0"), linewidth=2.0, label=str(labels[0]))
    ax.plot(x1, y1, color=color("h1"), linewidth=2.0, label=str(labels[1]))
    ax.axvline(threshold, color=color("neutral"), linestyle="--", linewidth=1.4, label="порог")
    grid_hi = max(float(x0.max()), float(x1.max()))
    grid_lo = min(float(x0.min()), float(x1.min()))
    right = np.linspace(threshold, grid_hi, 200)
    left = np.linspace(grid_lo, threshold, 200)
    ax.fill_between(right, 0, np.interp(right, x0, y0, left=0.0, right=0.0),
                    color=color("h0"), alpha=0.18, linewidth=0, label="α (H0 за порогом)")
    ax.fill_between(left, 0, np.interp(left, x1, y1, left=0.0, right=0.0),
                    color=color("h1"), alpha=0.14, linewidth=0, label="β (H1 до порога)")
    ax.fill_between(right, 0, np.interp(right, x1, y1, left=0.0, right=0.0),
                    color=color("h1"), alpha=0.30, linewidth=0, label="мощность (H1 за порогом)")
    ax.set_xlabel("θ")
    ax.set_ylabel("плотность")
    ax.set_ylim(bottom=0.0)
    title_takeaway(ax, title or f"{labels[0]}/{labels[1]}: мощность = площадь под {labels[1]} за порогом")
    stamp_assumption(ax, "Свойство модели, не константа: порог и кривые заданы готовыми")
    legend_outside(ax)
    return _finish(figure, save)


def power_curve(n, power, mde=None, target=0.8, ax=None, save=None, title=None):
    """Кривая мощности против n, горизонталь цели 80 % и вертикаль точки достижения."""
    n = np.asarray(n, dtype=float)
    power = np.asarray(power, dtype=float)
    figure, ax = _axes(ax, "wide2")
    ax.plot(n, power, color=color("h0"), linewidth=2.0, label="мощность")
    ax.axhline(float(target), color=color("target"), linestyle="--", linewidth=1.4,
               label=f"цель {float(target) * 100:.0f} %")
    marker = mde
    if marker is None:
        hit = np.where(power >= float(target))[0]
        if hit.size:
            marker = n[hit[0]]
    if marker is not None:
        ax.axvline(float(marker), color=color("neutral"), linestyle="--", linewidth=1.2, label="точка достижения")
    if n.size and float(n.min()) > 0 and float(n.max()) / float(n.min()) >= 10.0:
        log_axis(ax, "x")
    ax.set_xlabel("n")
    ax.set_ylabel("мощность")
    ax.set_ylim(0.0, 1.02)
    title_takeaway(ax, title or "Мощность растёт с n — ищите n под целевую мощность")
    legend_outside(ax)
    return _finish(figure, save)


def design_plane(n_grid, mde_grid, power_grid, point=None, ax=None, save=None, title=None):
    """Дизайн-плоскость n x MDE: две зоны мощности (h0 -> target), линии уровня, точка текущего дизайна."""
    n_grid = np.asarray(n_grid, dtype=float)
    mde_grid = np.asarray(mde_grid, dtype=float)
    power_grid = np.asarray(power_grid, dtype=float)
    figure, ax = _axes(ax, "square")
    lo, hi = float(power_grid.min()), float(power_grid.max())
    if hi > lo:
        split = 0.8 if lo < 0.8 < hi else 0.5 * (lo + hi)
        levels = [lo, split, hi]
    else:
        levels = [lo - 0.5, lo + 0.5]
    cmap = ListedColormap([color("h0"), color("target")])
    filled = ax.contourf(n_grid, mde_grid, power_grid, levels=levels, cmap=cmap)
    if len(levels) > 2:
        ax.contour(n_grid, mde_grid, power_grid, levels=levels[1:-1],
                   colors=[color("neutral")], linestyles="--", linewidths=1.2)
    figure.colorbar(filled, ax=ax, label="мощность")
    if point is not None:
        px, py = float(point[0]), float(point[1])
        ax.plot([px], [py], linestyle="none", marker="o", markersize=9, color=color("h1"))
        ax.annotate("текущий дизайн", xy=(px, py), xytext=(6, 6), textcoords="offset points",
                    color=color("text"))
    ax.set_xlabel("n")
    ax.set_ylabel("MDE")
    title_takeaway(ax, title or "Дизайн-плоскость n × MDE: цвет — мощность, точка — текущий дизайн")
    stamp_assumption(ax, "Свойство модели, не константа: плоскость посчитана по готовой сетке")
    return _finish(figure, save)


def aa_barometer(labels, fpr, nominal=0.05, ax=None, save=None, title=None):
    """Столбики FPR по методам (h1 при превышении номинала, h0 иначе) и линия номинала alpha."""
    labels = [str(v) for v in labels]
    fpr = np.asarray(fpr, dtype=float)
    figure, ax = _axes(ax, "wide2")
    pos = np.arange(len(fpr), dtype=float)
    bar_colors = [color("h1") if value > float(nominal) else color("h0") for value in fpr]
    ax.bar(pos, fpr, width=0.6, color=bar_colors)
    ax.axhline(float(nominal), color=color("target"), linestyle="--", linewidth=1.5)
    ax.set_xticks(pos)
    ax.set_xticklabels(labels)
    ax.set_xlabel("метод")
    ax.set_ylabel("доля ложных срабатываний")
    top = max(float(nominal) * 1.6, float(fpr.max()) * 1.25 if fpr.size else 0.0)
    ax.set_ylim(0.0, top)
    handles = [
        Patch(facecolor=color("h0"), label="не выше номинала"),
        Patch(facecolor=color("h1"), label="выше номинала"),
        Line2D([0], [0], color=color("target"), linestyle="--", linewidth=1.5,
               label=f"номинал α = {float(nominal):g}"),
    ]
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=False, borderaxespad=0.0)
    title_takeaway(ax, title or "Прямая честности: ложные срабатывания держатся у номинала α")
    stamp_assumption(ax, "Свойство модели, не константа: номинал задан, доли — готовые оценки")
    return _finish(figure, save)


def trajectory_boundary(t, stat, boundary, ax=None, save=None, title=None):
    """Траектория статистики во времени с готовой границей остановки и отмеченными пересечениями."""
    t = np.asarray(t, dtype=float)
    stat = np.asarray(stat, dtype=float)
    boundary = np.asarray(boundary, dtype=float)
    if boundary.shape != stat.shape:
        boundary = np.interp(t, t.ravel()[:boundary.size], boundary.ravel())
    figure, ax = _axes(ax, "wide2")
    ax.plot(t, stat, color=color("h0"), linewidth=2.0, label="статистика")
    ax.plot(t, boundary, color=color("h1"), linestyle="--", linewidth=1.5, label="граница остановки")
    crossed = stat >= boundary
    if bool(np.any(crossed)):
        ax.plot(t[crossed], stat[crossed], linestyle="none", marker="o", markersize=5,
                color=color("h1"), label="пересечение")
    ax.set_xlabel("доля данных")
    ax.set_ylabel("статистика")
    title_takeaway(ax, title or "Траектория и граница: пересечение — сигнал остановки")
    stamp_assumption(ax, "Свойство модели, не константа: граница задана готовой, а не пересчитана")
    legend_outside(ax)
    return _finish(figure, save)


def _ci_rows(estimates, ci_low, ci_high):
    est = np.asarray(estimates, dtype=float).ravel()
    lo = np.asarray(ci_low, dtype=float).ravel()
    hi = np.asarray(ci_high, dtype=float).ravel()
    if not (est.shape == lo.shape == hi.shape):
        raise ValueError("estimates, ci_low и ci_high должны быть одной длины")
    return est, lo, hi


def forest(estimates, ci_low, ci_high, labels=None, pooled=None, ax=None, save=None, title=None):
    """Лес мета-анализа: точка+интервал на исследование (h0), общий эффект-ромб (h1), линия нуля."""
    est, lo, hi = _ci_rows(estimates, ci_low, ci_high)
    count = int(est.size)
    names = [str(v) for v in labels] if labels is not None else [f"исследование {i + 1}" for i in range(count)]
    figure, ax = _axes(ax, "single")
    rows = np.arange(count, dtype=float)
    ax.errorbar(est, rows, xerr=np.vstack([est - lo, hi - est]), fmt="o", color=color("h0"),
                ecolor=color("h0"), elinewidth=1.6, capsize=3, markersize=6)
    ax.axvline(0.0, color=color("neutral"), linestyle="--", linewidth=1.2)
    yticks = list(rows)
    ylabels = list(names)
    y_bottom = count - 0.5
    if pooled is not None:
        pooled_values = np.asarray(pooled, dtype=float).ravel()
        y_pooled = float(count)
        if pooled_values.size == 1:
            ax.plot([float(pooled_values[0])], [y_pooled], linestyle="none", marker="D",
                    markersize=9, color=color("h1"))
        else:
            p, pl, ph = (float(v) for v in pooled_values[:3])
            ax.add_patch(Polygon([[pl, y_pooled], [p, y_pooled - 0.35], [ph, y_pooled], [p, y_pooled + 0.35]],
                                 closed=True, facecolor=color("h1"), edgecolor=color("h1")))
        yticks.append(y_pooled)
        ylabels.append("общий эффект")
        y_bottom = count + 0.6
    ax.set_yticks(yticks)
    ax.set_yticklabels(ylabels)
    ax.set_ylim(y_bottom, -0.6)
    ax.set_xlabel("эффект")
    handles = [
        Line2D([0], [0], color=color("h0"), marker="o", linestyle="none", markersize=6, label="исследование"),
        Line2D([0], [0], color=color("h1"), marker="D", linestyle="none", markersize=8, label="общий эффект"),
        Line2D([0], [0], color=color("neutral"), linestyle="--", linewidth=1.2, label="нулевой эффект"),
    ]
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=False, borderaxespad=0.0)
    title_takeaway(ax, title or "Лес мета-анализа: ромб — общий эффект, интервалы — неопределённость")
    return _finish(figure, save)


def effect_ci(estimates, ci_low, ci_high, labels=None, threshold=None, ax=None, save=None, title=None):
    """Шаблон вывода: точка+интервал (h0) и порог решения (target, пунктир); интервал, а не p."""
    est, lo, hi = _ci_rows(estimates, ci_low, ci_high)
    count = int(est.size)
    names = [str(v) for v in labels] if labels is not None else [f"вариант {i + 1}" for i in range(count)]
    threshold = 0.0 if threshold is None else float(threshold)
    figure, ax = _axes(ax, "single")
    rows = np.arange(count, dtype=float)
    ax.errorbar(est, rows, xerr=np.vstack([est - lo, hi - est]), fmt="o", color=color("h0"),
                ecolor=color("h0"), elinewidth=1.8, capsize=3, markersize=7)
    ax.axvline(threshold, color=color("target"), linestyle="--", linewidth=1.5)
    ax.set_yticks(rows)
    ax.set_yticklabels(names)
    ax.set_ylim(count - 0.5, -0.5)
    ax.set_xlabel("эффект")
    handles = [
        Line2D([0], [0], color=color("h0"), marker="o", linestyle="none", markersize=6, label="оценка и интервал"),
        Line2D([0], [0], color=color("target"), linestyle="--", linewidth=1.5, label="порог решения"),
    ]
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=False, borderaxespad=0.0)
    title_takeaway(ax, title or "Вывод — интервал, не p: смотрите, где лежит граница порога")
    return _finish(figure, save)


def funnel(effect, se, contour=None, ax=None, save=None, title=None):
    """Воронка: эффект против SE (ось y инвертирована), готовые контуры воронки, вертикаль общего эффекта."""
    effect = np.asarray(effect, dtype=float).ravel()
    se = np.asarray(se, dtype=float).ravel()
    figure, ax = _axes(ax, "single")
    center = None
    curves = []
    if isinstance(contour, dict):
        center = contour.get("center")
        curves = list(contour.get("curves") or [])
    elif contour is not None:
        curves = list(contour)
    if center is None:
        center = float(np.mean(effect))
    ax.scatter(effect, se, s=28, color=color("h0"), zorder=3)
    for index, curve in enumerate(curves):
        cx, cy = curve
        ax.plot(np.asarray(cx, dtype=float), np.asarray(cy, dtype=float),
                color=color("neutral"), linestyle="--", linewidth=1.1)
    ax.axvline(float(center), color=color("h1"), linewidth=1.5)
    ax.invert_yaxis()
    ax.set_xlabel("эффект")
    ax.set_ylabel("SE")
    handles = [
        Line2D([0], [0], color=color("h0"), marker="o", linestyle="none", markersize=6, label="сравнения"),
        Line2D([0], [0], color=color("h1"), linewidth=1.5, label="общий эффект"),
        Line2D([0], [0], color=color("neutral"), linestyle="--", linewidth=1.1, label="контур воронки"),
    ]
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=False, borderaxespad=0.0)
    title_takeaway(ax, title or "Воронка: малые SE — теснее к общему эффекту; разброс — гетерогенность")
    stamp_assumption(ax, "Свойство модели, не константа: контур задан готовым; ось SE инвертирована")
    return _finish(figure, save)
