"""Эталон шага K2 «Отчёт владельцу: траектория против границы, три оценки, устойчивость» — каркас p4-sequential, тип present.

Входы: траектории и таблицы K1 (traj, traj_g, оценки), границы D1, когорты недели входа (L1).
Артефакт: сводная таблица по двум метрикам, таблица эффекта по неделям входа, фигура 1 × 2 (слева — траектория
статистики против границы плана по доле данных, справа — три оценки с интервалами), чтение фигуры.
Части `# %%` — ячейки teacher-ноутбука; проверки — check/K2.py (исполняются на сборке).
"""
import json
import math
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

plan = json.loads(Path("data/plan.json").read_text(encoding="utf-8"))

# %% Сводная таблица по метрикам решения

NUMBERS = (
    "effect_week_min", "effect_week_max", "week_p_max", "heterogeneity_q", "heterogeneity_p", "cohorts_verdict",
    "t_stop_share", "saving_share", "figure_panels", "figure_rows", "figure_cols",
)

plot_table = pd.DataFrame([
    {"метрика": "основная: конверсия в заказ", "A": format_number(p_a_stop, "pct2"), "B": format_number(p_b_stop, "pct2"),
     "эффект B − A": format_number(effect_stop, "f4"),
     "интервал в день остановки": f"повторный 95% [{format_number(ci_repeat_stop_lo, 'f4')}; {format_number(ci_repeat_stop_hi, 'f4')}]",
     "тест": f"|Z| = {abs(z_stop):.2f} ≥ границы {b_stop:.2f}; всегда-валидный p = {format_number(p_always_stop, 'p3')}",
     "решение": "пересечение" if primary_crossed else "нет"},
    {"метрика": "контрольная: доля ошибок оплаты", "A": format_number(g_a_stop, "pct2"), "B": format_number(g_b_stop, "pct2"),
     "эффект B − A": format_number(effect_g_stop, "f4"),
     "интервал в день остановки": f"верхняя граница {format_number(ni_upper_stop, 'f4')} против {format_number(ni_margin, 'pp3')}",
     "тест": f"ln Λ = {g_log_lambda_stop:.2f} < порога {harm_threshold:.2f}",
     "решение": "неухудшение доказано, вреда нет" if (ni_ok and harm_ok) else "стоп"},
    {"метрика": "решение по правилу плана", "A": "—", "B": "—", "эффект B − A": decision, "интервал в день остановки": "—",
     "тест": stop_verdict, "решение": f"{format_number(effect_point_daily, 'f0')} заказов в день; низ интервала "
     f"{format_number(effect_lb_daily, 'f0')}"},
])
display(plot_table)

# %% Устойчивость: эффект по неделям входа — когорты внутри окна и за ним

week_rows = []
for wk, part in users.groupby("week"):
    a_part, b_part = part[part["group"] == "A"], part[part["group"] == "B"]
    res = z_test_props(int(a_part["order"].sum()), len(a_part), int(b_part["order"].sum()), len(b_part))
    week_rows.append({"неделя входа": int(wk), "дни": f"{(int(wk) - 1) * 7 + 1}–{int(wk) * 7}", "A": len(a_part), "B": len(b_part),
                      "p_a": float(a_part["order"].mean()), "p_b": float(b_part["order"].mean()), "эффект": res["effect"],
                      "se": res["se"], "z": res["z"], "p": res["p_value"]})
cohorts = pd.DataFrame(week_rows)
effect_week_min = publish("effect_week_min", float(cohorts["эффект"].min()), "f4")
effect_week_max = publish("effect_week_max", float(cohorts["эффект"].max()), "f4")
week_p_max = publish("week_p_max", float(cohorts["p"].max()), "p3")
# Неоднородность эффекта по когортам — критерий Кокрана Q: взвешенная сумма квадратов отклонений от общего эффекта,
# при одинаковых эффектах распределена приближённо как хи-квадрат с числом степеней свободы «когорты − 1».


def chi2_sf(x: float, k: int) -> float:
    """Верхний хвост хи-квадрат с k степенями свободы — регулярризованная гамма Q(k/2, x/2) рядом или непрерывной дробью."""
    a, xx = k / 2.0, x / 2.0
    if xx <= 0.0:
        return 1.0
    if xx < a + 1.0:
        term, total = 1.0 / a, 1.0 / a
        for n in range(1, 500):
            term *= xx / (a + n)
            total += term
            if abs(term) < abs(total) * 1e-14:
                break
        return min(1.0, max(0.0, 1.0 - math.exp(-xx + a * math.log(xx) - math.lgamma(a)) * total))
    tiny = 1e-300
    b, c, d = xx + 1.0 - a, 1.0 / tiny, 1.0 / (xx + 1.0 - a)
    h = d
    for i in range(1, 500):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        if abs(d) < tiny:
            d = tiny
        c = b + an / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-14:
            break
    return min(1.0, max(0.0, math.exp(-xx + a * math.log(xx) - math.lgamma(a)) * h))


w = 1.0 / cohorts["se"] ** 2
theta_w = float((w * cohorts["эффект"]).sum() / w.sum())
heterogeneity_q = publish("heterogeneity_q", float((w * (cohorts["эффект"] - theta_w) ** 2).sum()), "f2")
heterogeneity_p = publish("heterogeneity_p", chi2_sf(heterogeneity_q, len(cohorts) - 1), "p3")
cohorts_verdict = publish("cohorts_verdict", "разброс по когортам в пределах шума" if heterogeneity_p >= alpha
                          else "разброс по когортам больше шума — смотреть состав и сезонность", "str")
display(cohorts.round(4))

# %% Фигура 1 × 2: траектория статистики против границы плана; три оценки с интервалами

t_stop_share = publish("t_stop_share", float(row_stop["n"] / n_max), "f2")
saving_share = publish("saving_share", float(1.0 - row_stop["n"] / n_max), "pct1")
fig, axes = plt.subplots(1, 2, figsize=(14.0, 6.0))
fig.patch.set_facecolor("white")
share_data = traj["n"].to_numpy() / float(n_max)
z_path = traj["z"].to_numpy()

# Слева: архетип trajectory_boundary — оси «доля данных» и «статистика»; граница — пунктир, траектория — сплошная
ax = axes[0]
ax.set_facecolor("white")
in_win = np.arange(days_total) < days_window
ax.plot(share_data[in_win], z_path[in_win], color="tab:blue", linewidth=2.0, label="статистика плана (данные)")
ax.plot(share_data[~in_win], z_path[~in_win], color="tab:blue", linewidth=1.4, linestyle=":", alpha=0.55,
       label="за окном — не для решения")
look_pos = look_days - 1
ax.plot(share_data[look_pos], boundaries, color="tab:red", linestyle="--", linewidth=1.6, marker="_", markersize=10,
        label="граница остановки плана")
ax.plot(share_data[look_pos], [-b for b in boundaries], color="tab:red", linestyle="--", linewidth=1.6, marker="_",
        markersize=10)
ax.axhline(z_fixed, color="0.45", linestyle="-", linewidth=0.9, label="порог фиксированного теста")
ax.axhline(-z_fixed, color="0.45", linestyle="-", linewidth=0.9)
ax.axhline(0.0, color="0.75", linewidth=0.8)
stop_t = float(share_data[stop_day - 1])
ax.plot([stop_t], [z_path[stop_day - 1]], linestyle="none", marker="o", markersize=9, color="tab:red", label="день остановки",
        gid="stop-point")
ax.axvspan(float(share_data[days_window - 1]), float(share_data[-1]), color="0.92", zorder=0)
ax.annotate(f"остановка: день {stop_day}, t = {stop_t:.2f}", xy=(stop_t, z_path[stop_day - 1]), xytext=(8, 10),
            textcoords="offset points", fontsize=9, color="tab:red")
ax.annotate(f"минимальная длительность: день {int(min_days)}", xy=(float(share_data[min_days - 1]), -boundaries[0]),
            xytext=(6, -14), textcoords="offset points", fontsize=9, color="0.3")
ax.set_xlabel("доля данных: накопленный объём к максимальному объёму окна")
ax.set_ylabel("статистика: Z эффекта B − A по кумулятивным данным")
ax.set_title(f"Траектория против границы: пересечение в день {int(stop_day)}, экономия {format_number(saving_share, 'pct1')} окна"
             if primary_crossed else "Траектория против границы: пересечения нет", fontsize=11, loc="left")
ax.text(0.0, -0.19, "Свойство модели, не константа: граница — расчёт при H0 для расписания плана; траектория — данные запуска",
        transform=ax.transAxes, ha="left", va="top", fontsize=9, color="0.35", gid="stamp-assumption")
ax.grid(True, alpha=0.3)
ax.set_xlim(0.0, float(share_data[-1]) * 1.02)

# Справа: оценка эффекта в день остановки и «если бы ждали» — интервалы, а не p; ноль и MDE — опорные линии
ax = axes[1]
ax.set_facecolor("white")
rows_fig = [
    {"label": "день остановки: наивный 95%", "y": 3, "effect": effect_stop, "lo": ci_naive_stop_lo, "hi": ci_naive_stop_hi,
     "color": "0.55", "ls": "-"},
    {"label": "день остановки: повторный 95%", "y": 2, "effect": effect_stop, "lo": ci_repeat_stop_lo, "hi": ci_repeat_stop_hi,
     "color": "tab:red", "ls": "-"},
    {"label": "день остановки: всегда-валидный 95%", "y": 1, "effect": effect_stop, "lo": ci_cs_stop_lo, "hi": ci_cs_stop_hi,
     "color": "tab:purple", "ls": "-"},
    {"label": "конец окна: повторный 95%", "y": 0, "effect": effect_at_nmax, "lo": ci_at_nmax_lo, "hi": ci_at_nmax_hi,
     "color": "tab:blue", "ls": "-"},
]
for r in rows_fig:
    ax.plot([r["lo"], r["hi"]], [r["y"], r["y"]], color=r["color"], linewidth=2.0, linestyle=r["ls"], label=r["label"])
    ax.plot([r["lo"], r["lo"]], [r["y"] - 0.12, r["y"] + 0.12], color=r["color"], linewidth=1.5)
    ax.plot([r["hi"], r["hi"]], [r["y"] - 0.12, r["y"] + 0.12], color=r["color"], linewidth=1.5)
    ax.plot([r["effect"]], [r["y"]], marker="o", color=r["color"], markersize=6)
    ax.annotate(f"[{r['lo']:.4f}; {r['hi']:.4f}]", xy=(r["hi"], r["y"]), xytext=(6, -3), textcoords="offset points",
                fontsize=8.5, color=r["color"], va="center")
ax.axvline(0.0, color="0.35", linestyle="--", linewidth=1.2, label="ноль эффекта")
ax.axvline(mde_abs, color="tab:orange", linestyle="--", linewidth=1.3, label="MDE плана")
ax.axvline(float(effect_full), color="0.55", linestyle=":", linewidth=1.3, label="весь лог (за окном)")
ax.set_yticks([r["y"] for r in rows_fig])
ax.set_yticklabels([r["label"] for r in rows_fig], fontsize=9)
ax.set_xlabel("эффект B − A по конверсии в заказ (абсолютные доли)")
ax.set_title("Интервал, не p: в день остановки и если бы ждали конца окна", fontsize=11, loc="left")
ax.grid(True, axis="x", alpha=0.3)
ax.set_ylim(-0.6, 3.6)
figure_panels = publish("figure_panels", int(len(fig.axes)), "int")
figure_rows = publish("figure_rows", 1, "int")
figure_cols = publish("figure_cols", 2, "int")

handles = [Line2D([0], [0], color="tab:blue", linewidth=2.0, label="статистика плана (данные)"),
           Line2D([0], [0], color="tab:blue", linewidth=1.4, linestyle=":", alpha=0.55, label="за окном — не для решения"),
           Line2D([0], [0], color="tab:red", linestyle="--", linewidth=1.6, label="граница остановки плана"),
           Line2D([0], [0], color="0.45", linewidth=0.9, label="порог фиксированного теста"),
           Line2D([0], [0], marker="o", linestyle="none", color="tab:red", markersize=8, label="день остановки"),
           Patch(facecolor="tab:red", label="повторный интервал 95%"), Patch(facecolor="tab:purple", label="всегда-валидный 95%"),
           Patch(facecolor="0.55", label="наивный 95%")]
fig.suptitle("Отчёт владельцу: где траектория пересекла границу плана и с каким интервалом отчитывать эффект", fontsize=14,
             y=0.995)
fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 0.965), ncol=4, frameon=False)
fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.93])
plt.show()

# %% Чтение фигуры: что видит владелец

reading = pd.DataFrame([
    {"вопрос владельца": "когда можно было остановиться?", "ответ": f"день {int(stop_day)}: доля данных {stop_t:.2f}, "
     f"экономия {format_number(saving_share, 'pct1')} окна; до дня {int(min_days)} не смотрели"},
    {"вопрос владельца": "почему не в день первого взгляда?", "ответ": f"|Z| в день {int(min_days)} = {abs(z_path[min_days - 1]):.2f} "
     f"против границы {boundaries[0]:.2f}"},
    {"вопрос владельца": "какой эффект отчитывать?", "ответ": f"{format_number(effect_stop, 'f4')} с повторным интервалом "
     f"[{format_number(ci_repeat_stop_lo, 'f4')}; {format_number(ci_repeat_stop_hi, 'f4')}] — {format_number(effect_lb_daily, 'f0')} "
     f"заказов в день по нижней границе"},
    {"вопрос владельца": "а если бы ждали конца окна?", "ответ": f"{format_number(effect_at_nmax, 'f4')}; разница с оценкой остановки "
     f"{optimism_se:+.2f} SE"},
])
display(reading)
