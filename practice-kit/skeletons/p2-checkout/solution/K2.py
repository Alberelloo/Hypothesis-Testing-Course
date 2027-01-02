"""Эталон шага K2 «Сводка и фигура для владельца» — каркас p2-checkout, тип present.

Входы: оценки, интервалы и p-value (K1), накопленные эффекты по дням (K1), счётчики групп (L1), план.
Артефакт: сводная таблица по трём метрикам с вердиктами-строками и одна фигура 2×2: строка 1 — значения A и B
с интервалами 1−α по основной и контрольной метрикам, строка 2 — накопленный эффект B − A по дням назначения с
полосой интервала, нулём и границей плана (контрольная).
Части `# %%` — ячейки teacher-ноутбука; проверки — check/K2.py (исполняются на сборке).
"""
import math

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

# %% Сводная таблица по трём метрикам

NUMBERS = ("table_rows", "ci_half_conv", "ci_half_guard", "ci_half_aov")


def _interval_verdict(lo: float, hi: float) -> str:
    """Заголовок-вывод по интервалу эффекта: где ноль относительно границ — а не знак разницы точек."""
    if lo > 0.0:
        return "интервал выше нуля"
    if hi < 0.0:
        return "интервал ниже нуля"
    return "интервал накрывает ноль"


def _harm_verdict() -> str:
    """Вердикт по контрольной метрике — два утверждения: есть ли вред и доказано ли неухудшение в границу."""
    harm = "вред есть" if p_guard_one_sided < alpha else "вред не доказан"
    return harm + "; неухудшение " + ni_verdict


metric_labels = [f"{plan['metric_primary']} (основная)", f"{plan['metric_guard']} (контрольная)",
                 f"{plan['metric_secondary']} (вторичная)"]
primary_verdict = ("эффект есть: " if p_primary < alpha else "эффект не доказан: ") + \
    _interval_verdict(ci_primary_lo, ci_primary_hi)
summary_table = pd.DataFrame([
    {"метрика": metric_labels[0], "A": format_number(p_a, "pct2"), "B": format_number(p_b, "pct2"),
     "эффект B − A": format_number(effect_primary, "pp3"),
     "интервал": format_number((ci_primary_lo, ci_primary_hi), "ci:pp3"),
     "p-value": format_number(p_primary, "p3"), "вердикт": primary_verdict},
    {"метрика": metric_labels[1], "A": format_number(guard_a, "pct2"), "B": format_number(guard_b, "pct2"),
     "эффект B − A": format_number(effect_guard, "pp2"),
     "интервал": "верхняя граница " + format_number(ni_upper, "pp3") + " при границе плана " + format_number(ni_margin, "pp3"),
     "p-value": format_number(p_guard_one_sided, "p3"), "вердикт": _harm_verdict()},
    {"метрика": metric_labels[2], "A": format_number(aov_a, "f1") + " ₽", "B": format_number(aov_b, "f1") + " ₽",
     "эффект B − A": format_number(effect_secondary, "f1") + " ₽",
     "интервал": format_number(ci_secondary, "ci:f1") + " ₽",
     "p-value": format_number(p_secondary_holm, "p3"),
     "вердикт": _interval_verdict(ci_secondary[0], ci_secondary[1])},
])
table_rows = publish("table_rows", int(len(summary_table)), "int")
display(summary_table)

# %% Полуширины интервалов — мера точности из оценок, а не из подписей

ci_half_conv = publish("ci_half_conv", (ci_primary_hi - ci_primary_lo) / 2.0, "pp3")
ci_half_guard = publish("ci_half_guard", ni_upper - effect_guard, "pp3")
ci_half_aov = publish("ci_half_aov", (ci_secondary[1] - ci_secondary[0]) / 2.0, "f1")


def _share_half(p: float, n: int) -> float:
    """Полуширина интервала доли группы: z·sqrt(p·(1−p)/n) — та же нормальная аппроксимация, что в K1."""
    return z_alpha * math.sqrt(p * (1.0 - p) / n)


# Строка 1 фигуры: две метрики решения. Значение группы и усы её интервала по формуле доли группы.
levels = [
    {"key": "conv", "title": plan["metric_primary"], "unit": "%",
     "a": p_a * 100.0, "b": p_b * 100.0,
     "a_ci": ((p_a - _share_half(p_a, n_a)) * 100.0, (p_a + _share_half(p_a, n_a)) * 100.0),
     "b_ci": ((p_b - _share_half(p_b, n_b)) * 100.0, (p_b + _share_half(p_b, n_b)) * 100.0)},
    {"key": "guard", "title": plan["metric_guard"], "unit": "%",
     "a": guard_a * 100.0, "b": guard_b * 100.0,
     "a_ci": ((guard_a - _share_half(guard_a, n_a)) * 100.0, (guard_a + _share_half(guard_a, n_a)) * 100.0),
     "b_ci": ((guard_b - _share_half(guard_b, n_b)) * 100.0, (guard_b + _share_half(guard_b, n_b)) * 100.0)},
]
gmetrics = {"rows": ["levels", "effect"], "cols": [plan["metric_primary"], plan["metric_guard"]]}

# %% Накопленный эффект по дням назначения

days = list(daily["день"])
start_ts = pd.Timestamp(plan["start_date"])
effect_band = {"days": days, "rows": [
    {"metric": plan["metric_primary"], "title": plan["metric_primary"], "unit": "п.п.",
     "effect": [float(v) for v in daily_tables["order"]["эффект, п.п."]],
     "lo": [float(v) for v in daily_tables["order"]["низ"]],
     "hi": [float(v) for v in daily_tables["order"]["верх"]],
     "zero": 0.0, "reference": None},
    {"metric": plan["metric_guard"], "title": plan["metric_guard"], "unit": "п.п.",
     "effect": [float(v) for v in daily_tables["payment_error"]["эффект, п.п."]],
     "lo": [float(v) for v in daily_tables["payment_error"]["низ"]],
     "hi": [float(v) for v in daily_tables["payment_error"]["верх"]],
     "zero": 0.0, "reference": ni_margin * 100.0},
]}

tick_labels = [(start_ts + pd.Timedelta(days=d - 1)).strftime("%d.%m") for d in days]
shown_labels = [lab if i % 2 == 0 else "" for i, lab in enumerate(tick_labels)]

fig, axes = plt.subplots(2, 2, figsize=(13.0, 10.0))
fig.patch.set_facecolor("white")

# Строка 1: итоговые значения групп A и B с интервалами 1−α — столбцы A и B, усы интервала, подписи значений.
# Ось значений не от нуля: разрыв отмечен на оси и назван в заголовке панели — иначе усы в долях процента не видны.
for j, panel in enumerate(levels):
    ax = axes[0, j]
    ax.set_facecolor("white")
    hw_max = max(panel["a_ci"][1] - panel["a"], panel["b_ci"][1] - panel["b"])
    lo_all = min(panel["a_ci"][0], panel["b_ci"][0])
    hi_all = max(panel["a_ci"][1], panel["b_ci"][1])
    ylim_lo = max(0.0, lo_all - 1.5 * hw_max)
    ylim_hi = hi_all + 1.5 * hw_max
    panel["hw_max"] = hw_max
    panel["ylim"] = (ylim_lo, ylim_hi)
    panel["axis_from_zero"] = ylim_lo == 0.0
    vals = [panel["a"], panel["b"]]
    los = [panel["a_ci"][0], panel["b_ci"][0]]
    his = [panel["a_ci"][1], panel["b_ci"][1]]
    ax.bar([0], [vals[0] - ylim_lo], bottom=ylim_lo, width=0.55, color="tab:blue", label="Группа A")
    ax.bar([1], [vals[1] - ylim_lo], bottom=ylim_lo, width=0.55, color="tab:orange", hatch="//",
           edgecolor="white", label="Группа B")
    ax.errorbar([0, 1], vals, yerr=[[vals[k] - los[k] for k in range(2)], [his[k] - vals[k] for k in range(2)]],
                fmt="none", ecolor="0.2", elinewidth=1.5, capsize=7)
    for x_, v_, hi_ in zip((0, 1), vals, his):
        label = f"{v_:.2f} {panel['unit']}"
        ax.text(x_, hi_ + 0.3 * hw_max, label, ha="center", va="bottom", fontsize=10)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["A", "B"])
    ax.set_xlim(-0.7, 1.7)
    ax.set_ylim(ylim_lo, ylim_hi)
    if panel["axis_from_zero"]:
        headline = panel["title"] + ": итог за окно с интервалом"
    else:
        for dy in (0.0, 0.03):
            ax.plot([-0.012, 0.012], [dy - 0.012, dy + 0.012], transform=ax.transAxes, color="0.3",
                    linewidth=1.0, clip_on=False, gid="axis-break")
        headline = panel["title"] + ": итог за окно с интервалом\n(ось не от нуля)"
    panel["headline"] = headline
    ax.set_title(headline, fontsize=12)
    ax.set_xlabel("Группа")
    ax.set_ylabel(panel["title"] + ", " + panel["unit"])
    ax.grid(True, alpha=0.3)

# Строка 2: накопленный эффект B − A по дням назначения — полоса интервала, ноль, граница плана.
for j, row in enumerate(effect_band["rows"]):
    ax = axes[1, j]
    ax.set_facecolor("white")
    y = np.asarray(row["effect"], dtype=float)
    lo = np.asarray(row["lo"], dtype=float)
    hi = np.asarray(row["hi"], dtype=float)
    ax.fill_between(days, lo, hi, color="tab:blue", alpha=0.18, label="интервал 1−α")
    ax.plot(days, y, color="tab:blue", marker="o", linewidth=2.0, label="эффект B − A")
    ax.axhline(row["zero"], color="0.35", linestyle="--", linewidth=1.2, label="ноль")
    if row["reference"] is not None:
        ax.axhline(row["reference"], color="tab:red", linestyle="--", linewidth=1.4, label="граница плана")
    verdict = _interval_verdict(float(lo[-1]), float(hi[-1])) if row["reference"] is None else _harm_verdict()
    ax.set_title(row["title"] + ": к концу окна\n" + verdict, fontsize=12)
    ax.set_xlabel(f"День назначения в окне (1–{int(plan['days'])})")
    ax.set_ylabel("Эффект B − A, " + row["unit"])
    ax.set_xticks(days)
    ax.set_xticklabels(shown_labels)
    ax.set_xlim(days[0] - 0.4, days[-1] + 0.4)
    ax.set_ylim(min(float(lo.min()), 0.0) - 0.15 * (float(hi.max()) - float(lo.min())),
                max(float(hi.max()), 0.0) + 0.22 * (float(hi.max()) - float(lo.min())))
    ax.annotate(f"{y[-1]:+.2f} {row['unit']}", xy=(days[-1], y[-1]), xytext=(-6, 14),
                textcoords="offset points", ha="right", fontsize=10)
    ax.grid(True, alpha=0.3)

handles = [Patch(facecolor="tab:blue", label="Группа A"),
           Patch(facecolor="tab:orange", hatch="//", edgecolor="white", label="Группа B"),
           Line2D([0], [0], color="tab:blue", marker="o", label="эффект B − A"),
           Patch(facecolor="tab:blue", alpha=0.2, label="интервал 1−α"),
           Line2D([0], [0], color="0.35", linestyle="--", label="ноль"),
           Line2D([0], [0], color="tab:red", linestyle="--", label="граница плана")]
fig.suptitle("Две метрики решения: значения групп с интервалом (верх) и накопленный эффект B − A по дням "
             "назначения (низ)", fontsize=14, y=0.995)
fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 0.972), ncol=6, frameon=False)
fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.945])
plt.show()
