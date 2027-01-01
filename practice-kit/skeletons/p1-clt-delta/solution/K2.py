"""Эталон шага K2 «Визуализации» — каркас p1-clt-delta, тип present.

Входы: оценки, интервалы и p-value (K1); дисперсии отношения по группам (A1); план.
Артефакт: сводная таблица по трём метрикам и одна фигура 2×3: строка 1 — значения A и B с
интервалами 1−α по трём метрикам, строка 2 — накопленный эффект B − A по дням назначения с полосой
интервала и опорными линиями.
Части `# %%` — ячейки teacher-ноутбука; проверки — check/K2.py (исполняются на сборке).
"""

# %% Сводная таблица эффектов

NUMBERS = (
    "table_rows",
    "ci_half_share",
    "ci_half_reg",
    "ci_half_ratio",
)

summary_table = pd.DataFrame([
    {"метрика": metric_labels[0],
     "A": format_number(conv_a, "pct2"), "B": format_number(conv_b, "pct2"),
     "эффект": format_number(conv_effect, "pp2"), "отн.": format_number(conv_rel, "pct1"),
     "интервал": format_number((conv_ci_lo, conv_ci_hi), "ci:pp2"), "p-value": format_number(conv_p, "p5")},
    {"метрика": metric_labels[1],
     "A": format_number(reg_a, "pct2"), "B": format_number(reg_b, "pct2"),
     "эффект": format_number(reg_effect, "pp2"),
     "отн.": format_number(reg_effect / reg_a, "pct2"),
     "интервал": "верхняя граница " + format_number(reg_upper, "pp2"),
     "p-value": format_number(p_ni, "p3")},
    {"метрика": metric_labels[2],
     "A": format_number(aov_a, "f1") + " ₽", "B": format_number(aov_b, "f1") + " ₽",
     "эффект": format_number(aov_effect, "f1") + " ₽", "отн.": format_number(aov_rel, "pct2"),
     "интервал": format_number((aov_ci_lo, aov_ci_hi), "ci:f1") + " ₽", "p-value": format_number(aov_p, "p3")},
])

table_rows = publish("table_rows", int(len(summary_table)), "int")
display(summary_table)

# %% Метрики в группах

import math

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

ci_half_share = publish("ci_half_share", (conv_ci_hi - conv_ci_lo) / 2.0, "pp2")
ci_half_reg = publish("ci_half_reg", z_alpha * reg_se, "pp2")
ci_half_ratio = publish("ci_half_ratio", (aov_ci_hi - aov_ci_lo) / 2.0, "f1")


def _share_half(p: float, n: int) -> float:
    """Полуширина интервала доли группы: z·sqrt(p·(1−p)/n) — та же нормальная аппроксимация, что в K1."""
    return z_alpha * math.sqrt(p * (1.0 - p) / n)


def _interval_verdict(lo: float, hi: float) -> str:
    """Заголовок-вывод по интервалу эффекта: где ноль относительно границ — а не знак разницы точек."""
    if lo > 0.0:
        return "интервал выше нуля"
    if hi < 0.0:
        return "интервал ниже нуля"
    return "интервал накрывает ноль"


# Строка 1 фигуры: три метрики плана. Для долей — значение группы и усы её интервала по формуле доли
# группы; для среднего чека — оценка отношения и интервал из дисперсии дельта-метода.
levels = [
    {"key": "conv", "title": "Конверсия в первый заказ", "unit": "%",
     "a": conv_a * 100.0, "b": conv_b * 100.0,
     "a_ci": ((conv_a - _share_half(conv_a, n_a)) * 100.0,
              (conv_a + _share_half(conv_a, n_a)) * 100.0),
     "b_ci": ((conv_b - _share_half(conv_b, n_b)) * 100.0,
              (conv_b + _share_half(conv_b, n_b)) * 100.0)},
    {"key": "reg", "title": "Доля регистраций", "unit": "%",
     "a": reg_a * 100.0, "b": reg_b * 100.0,
     "a_ci": ((reg_a - _share_half(reg_a, n_a)) * 100.0,
              (reg_a + _share_half(reg_a, n_a)) * 100.0),
     "b_ci": ((reg_b - _share_half(reg_b, n_b)) * 100.0,
              (reg_b + _share_half(reg_b, n_b)) * 100.0)},
    {"key": "aov", "title": "Средний чек первого заказа", "unit": "₽",
     "a": aov_a, "b": aov_b,
     "a_ci": (aov_a - z_alpha * math.sqrt(ratio_var_a), aov_a + z_alpha * math.sqrt(ratio_var_a)),
     "b_ci": (aov_b - z_alpha * math.sqrt(ratio_var_b), aov_b + z_alpha * math.sqrt(ratio_var_b))},
]
gmetrics = {"rows": ["levels", "effect"], "cols": [m["name"] for m in metrics]}

# %% Накопленный эффект по дням назначения

start_ts = pd.Timestamp(plan["start_date"])
days = list(range(1, int(plan["days"]) + 1))
vl = visitor_level[["visitor_id", "group", "assign_date", "registered", "first_order", "first_revenue"]].copy()
vl["assign_day"] = (pd.to_datetime(vl["assign_date"]) - start_ts).dt.days + 1

# Для каждого дня t — посетители, назначенные в дни ≤ t, со своим исходом за окно:
# накопленная выборка растёт только за счёт новых дней назначения.
conv_eff, conv_lo, conv_hi = [], [], []
reg_eff, reg_lo, reg_hi = [], [], []
aov_band_eff, aov_band_lo, aov_band_hi = [], [], []
for t in days:
    part = vl[vl["assign_day"] <= t]
    fa = part[part["group"] == "A"]
    fb = part[part["group"] == "B"]
    c = effect_estimate(fa["first_order"].to_numpy(dtype=float), fb["first_order"].to_numpy(dtype=float),
                        alpha=alpha)
    conv_eff.append(c["effect"] * 100.0)
    conv_lo.append(c["ci"][0] * 100.0)
    conv_hi.append(c["ci"][1] * 100.0)
    r = effect_estimate(fa["registered"].to_numpy(dtype=float), fb["registered"].to_numpy(dtype=float),
                        alpha=alpha)
    reg_eff.append(r["effect"] * 100.0)
    reg_lo.append(r["ci"][0] * 100.0)
    reg_hi.append(r["ci"][1] * 100.0)
    a = effect_estimate((fa["first_revenue"].to_numpy(dtype=float), fa["first_order"].to_numpy(dtype=float)),
                        (fb["first_revenue"].to_numpy(dtype=float), fb["first_order"].to_numpy(dtype=float)),
                        metric="ratio", alpha=alpha)
    aov_band_eff.append(a["effect"])
    aov_band_lo.append(a["ci"][0])
    aov_band_hi.append(a["ci"][1])

effect_band = {"days": days, "rows": [
    {"metric": metrics[0]["name"], "title": "Конверсия в первый заказ", "unit": "п.п.",
     "effect": conv_eff, "lo": conv_lo, "hi": conv_hi, "zero": 0.0, "reference": None},
    {"metric": metrics[1]["name"], "title": "Доля регистраций", "unit": "п.п.",
     "effect": reg_eff, "lo": reg_lo, "hi": reg_hi, "zero": 0.0,
     "reference": reg_margin_abs * 100.0},
    {"metric": metrics[2]["name"], "title": "Средний чек первого заказа", "unit": "₽",
     "effect": aov_band_eff, "lo": aov_band_lo, "hi": aov_band_hi, "zero": 0.0, "reference": None},
]}

tick_labels = [(start_ts + pd.Timedelta(days=d - 1)).strftime("%d.%m") for d in days]
shown_labels = [lab if i % 2 == 0 else "" for i, lab in enumerate(tick_labels)]

fig, axes = plt.subplots(2, 3, figsize=(17.0, 11.0))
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
        label = f"{v_:.2f} %" if panel["unit"] == "%" else f"{v_:.1f} ₽"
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
        ax.axhline(row["reference"], color="tab:red", linestyle="--", linewidth=1.4,
                   label="граница плана регистраций")
    verdict = _interval_verdict(float(lo[-1]), float(hi[-1]))
    ax.set_title(row["title"] + ": к концу окна\n" + verdict, fontsize=12)
    ax.set_xlabel("День назначения в окне (1–14)")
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
           Line2D([0], [0], color="tab:red", linestyle="--", label="граница плана регистраций")]
fig.suptitle("Три метрики: значения групп с интервалом (верх) и накопленный эффект B − A по дням "
             "назначения (низ)", fontsize=14, y=0.995)
fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 0.972), ncol=6, frameon=False)
fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.945])
plt.show()
