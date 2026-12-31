"""Эталон шага K2 «Визуализации» — каркас p1-clt-delta, тип present.

Входы: оценки, интервалы и p-value (K1); дисперсии отношения по группам (A1); план.
Артефакт: сводная таблица по трём метрикам, лес эффектов (три панели) и накопленная конверсия в
первый заказ по дням для групп A и B — PNG-фигуры.
Части `# %%` — ячейки teacher-ноутбука; проверки — check/K2.py (исполняются на сборке).
"""

# %% Сводная таблица для заказчика

NUMBERS = (
    "table_rows",
    "panels",
    "ci_half_share",
    "ci_half_reg",
    "ci_half_ratio",
)


summary_table = pd.DataFrame([
    {"роль": "primary", "метрика": metrics[0]["name"], "единица": metrics[0]["unit"],
     "A": format_number(conv_a, "pct2"), "B": format_number(conv_b, "pct2"),
     "эффект": format_number(conv_effect, "pp2"), "эффект, отн.": format_number(conv_rel, "pct1"),
     "интервал": format_number((conv_ci_lo, conv_ci_hi), "ci:pp2"), "p-value": format_number(conv_p, "p5")},
    {"роль": "guardrail", "метрика": metrics[1]["name"], "единица": metrics[1]["unit"],
     "A": format_number(reg_a, "pct2"), "B": format_number(reg_b, "pct2"),
     "эффект": format_number(reg_effect, "pp2"),
     "эффект, отн.": format_number(reg_effect / reg_a, "pct2"),
     "интервал": "верхняя граница " + format_number(reg_upper, "pp2"),
     "p-value": format_number(p_ni, "p3")},
    {"роль": "secondary", "метрика": metrics[2]["name"], "единица": metrics[2]["unit"],
     "A": format_number(aov_a, "f1") + " ₽", "B": format_number(aov_b, "f1") + " ₽",
     "эффект": format_number(aov_effect, "f1") + " ₽", "эффект, отн.": format_number(aov_rel, "pct2"),
     "интервал": format_number((aov_ci_lo, aov_ci_hi), "ci:f1") + " ₽", "p-value": format_number(aov_p, "p3")},
])

table_rows = publish("table_rows", int(len(summary_table)), "int")
display(summary_table)

# %% Лес эффектов трёх метрик

panels = publish("panels", int(len(forest["panels"])), "int")
ci_half_share = publish("ci_half_share", (conv_ci_hi - conv_ci_lo) / 2.0, "pp2")
ci_half_reg = publish("ci_half_reg", z_alpha * reg_se, "pp2")   # двусторонний, как на панели; reg_upper — односторонняя
ci_half_ratio = publish("ci_half_ratio", (aov_ci_hi - aov_ci_lo) / 2.0, "f1")

import matplotlib.pyplot as plt

display(forest_table)
draw_effect_forest(forest)
plt.show()

# %% Накопленная конверсия в первый заказ по дням

# Доля назначенных к дню t новых посетителей группы, чей первый заказ уже случился к этому дню.
start_ts = pd.Timestamp(plan["start_date"])
vl = visitor_level[["visitor_id", "group", "assign_date", "first_order"]].copy()
vl["assign_day"] = (pd.to_datetime(vl["assign_date"]) - start_ts).dt.days
fo = first_orders_df[["visitor_id", "order_date"]].copy()
fo["first_day"] = (pd.to_datetime(fo["order_date"]) - start_ts).dt.days
vl = vl.merge(fo, on="visitor_id", how="left")

rows = []
for day in range(int(plan["days"])):
    for group in ("A", "B"):
        part = vl[(vl["group"] == group) & (vl["assign_day"] <= day)]
        came = part["first_day"].le(day).fillna(False)
        rows.append({"день": day + 1, "группа": group, "назначено": int(len(part)),
                     "первые заказы": int(came.sum()),
                     "накопленная конверсия": float(came.mean()) if len(part) else float("nan")})
cumulative = pd.DataFrame(rows)

fig, ax = plt.subplots(figsize=(13.0, 5.8))
fig.patch.set_facecolor("white")
ax.set_facecolor("white")
for group, color, marker in (("A", "tab:blue", "o"), ("B", "tab:orange", "s")):
    part = cumulative[cumulative["группа"] == group]
    ax.plot(part["день"], part["накопленная конверсия"] * 100.0, marker=marker, linewidth=2,
            color=color, label=f"Группа {group}")
ax.set_xlabel("День окна теста")
ax.set_ylabel("Накопленная конверсия в первый заказ, %")
ax.set_title("Накопленная конверсия в первый заказ по дням окна")
ax.legend(frameon=False)
fig.tight_layout()

display(cumulative)
plt.show()
