"""Эталон шага K2 «Визуализации» — каркас p1-clt-delta, тип present.

Входы: оценки, интервалы и p-value (K1); дисперсии отношения по группам (A1); план.
Артефакт: сводная таблица по трём метрикам, фигура «Метрики в группах» (1×3: доли A и B с
интервалами и ECDF среднего чека) и фигура «Накопленный эффект по дням» (3×1: эффект B − A с
полосой интервала и опорными линиями).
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


def _share_half(p, n):
    """Полуширина интервала доли группы: z·sqrt(p·(1−p)/n) — та же нормальная аппроксимация, что в K1."""
    return z_alpha * math.sqrt(p * (1.0 - p) / n)


def _interval_verdict(lo, hi):
    """Заголовок-вывод по интервалу эффекта: где ноль относительно границ — а не знак разницы точек."""
    if lo > 0.0:
        return "интервал выше нуля"
    if hi < 0.0:
        return "интервал ниже нуля"
    return "интервал накрывает ноль"


# Данные фигуры: три метрики плана. Для долей — значение группы и усы её интервала; для среднего чека —
# среднее группы и эмпирическая функция распределения выручки первых заказов.
dists = {"metrics": [
    {"kind": "share", "metric": metrics[0]["name"], "title": "Конверсия в первый заказ", "unit": "%",
     "effect_lo": conv_ci_lo, "effect_hi": conv_ci_hi,
     "verdict": _interval_verdict(conv_ci_lo, conv_ci_hi),
     "a": conv_a * 100.0, "b": conv_b * 100.0,
     "a_lo": (conv_a - _share_half(conv_a, n_a)) * 100.0,
     "a_hi": (conv_a + _share_half(conv_a, n_a)) * 100.0,
     "b_lo": (conv_b - _share_half(conv_b, n_b)) * 100.0,
     "b_hi": (conv_b + _share_half(conv_b, n_b)) * 100.0},
    {"kind": "share", "metric": metrics[1]["name"], "title": "Доля регистраций", "unit": "%",
     "effect_lo": reg_effect - ci_half_reg, "effect_hi": reg_effect + ci_half_reg,
     "verdict": _interval_verdict(reg_effect - ci_half_reg, reg_effect + ci_half_reg),
     "a": reg_a * 100.0, "b": reg_b * 100.0,
     "a_lo": (reg_a - _share_half(reg_a, n_a)) * 100.0,
     "a_hi": (reg_a + _share_half(reg_a, n_a)) * 100.0,
     "b_lo": (reg_b - _share_half(reg_b, n_b)) * 100.0,
     "b_hi": (reg_b + _share_half(reg_b, n_b)) * 100.0},
    {"kind": "ecdf", "metric": metrics[2]["name"], "title": "Средний чек первого заказа", "unit": "₽",
     "effect_lo": aov_ci_lo, "effect_hi": aov_ci_hi,
     "verdict": _interval_verdict(aov_ci_lo, aov_ci_hi),
     "a": aov_a, "b": aov_b,
     "a_lo": aov_a - z_alpha * math.sqrt(ratio_var_a), "a_hi": aov_a + z_alpha * math.sqrt(ratio_var_a),
     "b_lo": aov_b - z_alpha * math.sqrt(ratio_var_b), "b_hi": aov_b + z_alpha * math.sqrt(ratio_var_b),
     "values_a": rev_first_a, "values_b": rev_first_b},
]}
for _panel in dists["metrics"]:
    _panel["headline"] = _panel["title"] + ": " + _panel["verdict"]

fig, axes = plt.subplots(1, 3, figsize=(19.0, 6.8))
fig.patch.set_facecolor("white")
for ax, panel in zip(axes, dists["metrics"]):
    ax.set_facecolor("white")
    if panel["kind"] == "share":
        vals = [panel["a"], panel["b"]]
        lo = [panel["a_lo"], panel["b_lo"]]
        hi = [panel["a_hi"], panel["b_hi"]]
        ax.bar([0], [vals[0]], width=0.55, color="tab:blue", label="Группа A")
        ax.bar([1], [vals[1]], width=0.55, color="tab:orange", label="Группа B", hatch="//",
               edgecolor="white")
        ax.errorbar([0, 1], vals,
                    yerr=[[vals[0] - lo[0], vals[1] - lo[1]], [hi[0] - vals[0], hi[1] - vals[1]]],
                    fmt="none", ecolor="0.2", elinewidth=1.5, capsize=7)
        ax.set_xticks([0, 1])
        ax.set_xticklabels(["A", "B"])
        ax.set_xlim(-0.7, 1.7)
        ax.set_ylim(0.0, max(hi) * 1.18)
        for x_, v_, hi_ in zip([0, 1], vals, hi):
            ax.text(x_, hi_ + max(hi) * 0.015, f"{v_:.2f} %", ha="center", va="bottom", fontsize=10)
        ax.set_xlabel("Группа")
        ax.set_ylabel(panel["title"] + ", " + panel["unit"])
    else:
        for group, values, mean in (("A", panel["values_a"], panel["a"]),
                                    ("B", panel["values_b"], panel["b"])):
            s = np.sort(np.asarray(values, dtype=float))
            ecdf = np.arange(1, len(s) + 1) / len(s) * 100.0
            color = "tab:blue" if group == "A" else "tab:orange"
            ax.plot(s, ecdf, drawstyle="steps-post", color=color, linewidth=2.0,
                    marker="o" if group == "A" else "s", markersize=3.0,
                    markevery=max(1, len(s) // 25), label=f"Группа {group}: ECDF")
            ax.axvline(mean, color=color, linestyle="--", linewidth=1.4,
                       label=f"среднее {group}: {mean:.0f} ₽")
        ax.set_xlabel(panel["title"] + ", " + panel["unit"])
        ax.set_ylabel("Доля первых заказов, %")
        ax.set_ylim(0.0, 105.0)
    ax.set_title(panel["headline"], fontsize=12)
    ax.grid(True, alpha=0.3)

handles = [Patch(facecolor="tab:blue", label="Группа A"),
           Patch(facecolor="tab:orange", label="Группа B"),
           Line2D([0], [0], color="tab:blue", linestyle="--", linewidth=1.4, label="среднее A: ECDF"),
           Line2D([0], [0], color="tab:orange", linestyle="--", linewidth=1.4, label="среднее B: ECDF")]
fig.suptitle("Метрики в группах: доли с 95 % ДИ и распределение среднего чека", fontsize=14, y=0.985)
fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 0.955), ncol=4, frameon=False)
fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.93])
plt.show()

# %% Накопленный эффект по дням

start_ts = pd.Timestamp(plan["start_date"])
days = list(range(1, int(plan["days"]) + 1))
vl = visitor_level[["visitor_id", "group", "assign_date", "registered", "first_order", "first_revenue"]].copy()
vl["assign_day"] = (pd.to_datetime(vl["assign_date"]) - start_ts).dt.days + 1

# Для каждого дня t — посетители, назначенные в дни ≤ t, со своим исходом за окно:
# накопленная выборка растёт только за счёт новых дней назначения.
conv_eff, conv_lo, conv_hi = [], [], []
reg_eff, reg_lo, reg_hi = [], [], []
aov_eff, aov_lo, aov_hi = [], [], []
for t in days:
    part = vl[vl["assign_day"] <= t]
    fa = part[part["group"] == "A"]
    fb = part[part["group"] == "B"]
    c = z_test_props(int(fa["first_order"].sum()), len(fa), int(fb["first_order"].sum()), len(fb), alpha)
    conv_eff.append(c["effect"] * 100.0)
    conv_lo.append(c["ci"][0] * 100.0)
    conv_hi.append(c["ci"][1] * 100.0)
    r = z_test_props(int(fa["registered"].sum()), len(fa),
                     int(fb["registered"].sum()), len(fb), alpha)
    reg_eff.append(r["effect"] * 100.0)
    reg_lo.append(r["ci"][0] * 100.0)
    reg_hi.append(r["ci"][1] * 100.0)
    ra, va = var_ratio_delta(fa["first_revenue"].to_numpy(dtype=float),
                             fa["first_order"].to_numpy(dtype=float))
    rb, vb = var_ratio_delta(fb["first_revenue"].to_numpy(dtype=float),
                             fb["first_order"].to_numpy(dtype=float))
    aov_eff.append(rb - ra)
    aov_lo.append(rb - ra - z_alpha * math.sqrt(va + vb))
    aov_hi.append(rb - ra + z_alpha * math.sqrt(va + vb))

effect_band = {"days": days, "rows": [
    {"metric": metrics[0]["name"], "title": "Конверсия в первый заказ", "unit": "п.п.",
     "effect": conv_eff, "lo": conv_lo, "hi": conv_hi, "zero": 0.0, "reference": None},
    {"metric": metrics[1]["name"], "title": "Доля регистраций", "unit": "п.п.",
     "effect": reg_eff, "lo": reg_lo, "hi": reg_hi, "zero": 0.0,
     "reference": reg_margin_abs * 100.0},
    {"metric": metrics[2]["name"], "title": "Средний чек первого заказа", "unit": "₽",
     "effect": aov_eff, "lo": aov_lo, "hi": aov_hi, "zero": 0.0, "reference": None},
]}

tick_labels = [(start_ts + pd.Timedelta(days=d - 1)).strftime("%d.%m") for d in days]
shown_labels = [lab if (i % 2 == 0 or i == len(days) - 1) else "" for i, lab in enumerate(tick_labels)]

fig, axes = plt.subplots(3, 1, figsize=(13.5, 15.5))
fig.patch.set_facecolor("white")
for ax, row in zip(axes, effect_band["rows"]):
    ax.set_facecolor("white")
    y = np.asarray(row["effect"], dtype=float)
    lo = np.asarray(row["lo"], dtype=float)
    hi = np.asarray(row["hi"], dtype=float)
    ax.fill_between(days, lo, hi, color="tab:blue", alpha=0.18, label="95 % ДИ")
    ax.plot(days, y, color="tab:blue", marker="o", linewidth=2.0, label="эффект B − A")
    ax.axhline(row["zero"], color="0.35", linestyle="--", linewidth=1.2, label="ноль")
    if row["reference"] is not None:
        ax.axhline(row["reference"], color="tab:red", linestyle="--", linewidth=1.4,
                   label="граница плана регистраций")
    if lo[-1] > 0.0:
        verdict = "интервал выше нуля"
    elif hi[-1] < 0.0:
        verdict = "интервал ниже нуля"
    else:
        verdict = "интервал накрывает ноль"
    ax.set_title(row["title"] + ": к концу окна " + verdict, fontsize=12)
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

band_handles = [Line2D([0], [0], color="tab:blue", marker="o", label="эффект B − A"),
                Patch(facecolor="tab:blue", alpha=0.2, label="95 % ДИ"),
                Line2D([0], [0], color="0.35", linestyle="--", label="ноль"),
                Line2D([0], [0], color="tab:red", linestyle="--", label="граница плана регистраций")]
fig.suptitle("Накопленный эффект B − A по дням назначения", fontsize=14, y=0.995)
fig.legend(handles=band_handles, loc="upper center", bbox_to_anchor=(0.5, 0.975), ncol=4, frameon=False)
fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.95])
plt.show()
