"""Эталон шага K3 «Отчёт для бизнес-заказчика» — каркас p1-clt-delta, тип decide.

Входы: оценки и интервалы (K1); таблицы и фигуры (K2); план — правило решения, visitors_per_day, horizon_days.
Артефакт: деньги на нового посетителя, в день и на месяц; записка для бизнес-заказчика двумя абзацами
(нарратив K3.n2 — markdown-ячейка перед этим кодом) и статическая сетка 3×2: строка — метрика,
колонка 1 — накопленные счётчики по календарной дате события к дню, колонка 2 — разность накопленного
B − A.
Части `# %%` — ячейки teacher-ноутбука; проверки — check/K3.py (исполняются на сборке).
"""

# %% Деньги на нового посетителя и на месяц

NUMBERS = (
    "horizon_days",
    "rev_per_visitor_a",
    "rev_per_visitor_b",
    "delta_rev_per_visitor",
    "delta_first_orders_per_day",
    "delta_rev_per_day_full",
    "forecast_delta_30d",
    "forecast_first_orders_30d",
    "max_conversion_delay_days",
    "cum_first_orders_a",
    "cum_first_orders_b",
    "cum_registered_a",
    "cum_registered_b",
    "cum_revenue_a",
    "cum_revenue_b",
    "cum_diff_first_orders",
    "cum_diff_registered",
    "cum_diff_revenue",
)


visitors_per_day = int(plan["visitors_per_day"])
horizon_days = publish("horizon_days", int(plan["horizon_days"]), "int")

# ---- Выручка на нового посетителя по первым заказам (повторные не включены) = конверсия × средний чек
# первого заказа; перевод на день и месяц при текущем потоке новых посетителей
rev_per_visitor_a = publish("rev_per_visitor_a", conv_a * aov_a, "rub0")
rev_per_visitor_b = publish("rev_per_visitor_b", conv_b * aov_b, "rub0")
delta_rev_per_visitor = publish("delta_rev_per_visitor", rev_per_visitor_b - rev_per_visitor_a, "rub0")
delta_first_orders_per_day = publish("delta_first_orders_per_day", conv_effect * visitors_per_day, "f1")
delta_rev_per_day_full = publish("delta_rev_per_day_full", delta_rev_per_visitor * visitors_per_day, "rub0")
forecast_delta_30d = publish("forecast_delta_30d", delta_rev_per_day_full * horizon_days, "rub0")
forecast_first_orders_30d = publish("forecast_first_orders_30d", delta_first_orders_per_day * horizon_days, "f1")

# ---- Максимальная задержка первого заказа от назначения, дней: сколько времени было у самого позднего
# первого заказа. Оговорка про «по дням»: у поздних дней меньше времени на заказ — показатели занижены.
_pair = first_orders_df[["visitor_id", "order_date"]].merge(
    visitor_level[["visitor_id", "assign_date"]], on="visitor_id", how="left")
_delay = (pd.to_datetime(_pair["order_date"]) - pd.to_datetime(_pair["assign_date"])).dt.days
max_conversion_delay_days = publish("max_conversion_delay_days", int(_delay.max()), "int")

# %% Записка для бизнес-заказчика

import matplotlib.pyplot as plt

start_ts = pd.Timestamp(plan["start_date"])
days = list(range(1, int(plan["days"]) + 1))
order_dates = pd.to_datetime(first_orders_df["order_date"])
reg_dates = pd.to_datetime(users_new_df["reg_date"])
day_dates = [start_ts + pd.Timedelta(days=d - 1) for d in days]

# dynamics: строки — три метрики плана; колонка 1 — накопленные счётчики по календарной дате события
# (первые заказы с order_date ≤ date(t), регистрации с reg_date ≤ date(t), выручка первых заказов с
# order_date ≤ date(t)), колонка 2 — разность накопленного B − A. Ряды ступенчатые и не убывают.
dynamics = {"days": days, "cols": ["cumulative", "diff"], "rows": []}
for key, title, unit in (("conv", "Первые заказы", "шт."),
                         ("reg", "Регистрации новых посетителей", "шт."),
                         ("aov", "Выручка первых заказов", "₽")):
    a_vals, b_vals = [], []
    for day in day_dates:
        if key == "conv":
            a_vals.append(int(((first_orders_df["group"] == "A") & (order_dates <= day)).sum()))
            b_vals.append(int(((first_orders_df["group"] == "B") & (order_dates <= day)).sum()))
        elif key == "reg":
            a_vals.append(int(((users_new_df["group"] == "A") & (reg_dates <= day)).sum()))
            b_vals.append(int(((users_new_df["group"] == "B") & (reg_dates <= day)).sum()))
        else:
            a_vals.append(float(first_orders_df.loc[(first_orders_df["group"] == "A")
                                                    & (order_dates <= day), "revenue"].sum()))
            b_vals.append(float(first_orders_df.loc[(first_orders_df["group"] == "B")
                                                    & (order_dates <= day), "revenue"].sum()))
    dynamics["rows"].append({"key": key, "title": title, "unit": unit,
                             "a": a_vals, "b": b_vals,
                             "diff": [b - a for a, b in zip(a_vals, b_vals)]})

# Девять новых ключей реестра: итоги окна по накопленным счётчикам и их разности B − A.
cum_first_orders_a = publish("cum_first_orders_a", int(dynamics["rows"][0]["a"][-1]), "int")
cum_first_orders_b = publish("cum_first_orders_b", int(dynamics["rows"][0]["b"][-1]), "int")
cum_registered_a = publish("cum_registered_a", int(dynamics["rows"][1]["a"][-1]), "int")
cum_registered_b = publish("cum_registered_b", int(dynamics["rows"][1]["b"][-1]), "int")
cum_revenue_a = publish("cum_revenue_a", float(dynamics["rows"][2]["a"][-1]), "rub0")
cum_revenue_b = publish("cum_revenue_b", float(dynamics["rows"][2]["b"][-1]), "rub0")
cum_diff_first_orders = publish("cum_diff_first_orders", int(dynamics["rows"][0]["diff"][-1]), "int")
cum_diff_registered = publish("cum_diff_registered", int(dynamics["rows"][1]["diff"][-1]), "int")
cum_diff_revenue = publish("cum_diff_revenue", float(dynamics["rows"][2]["diff"][-1]), "rub0")

tick_labels = [(start_ts + pd.Timedelta(days=d - 1)).strftime("%d.%m") for d in days]
shown_labels = [lab if (i % 2 == 0 or i == len(days) - 1) else "" for i, lab in enumerate(tick_labels)]

fig, axes = plt.subplots(3, 2, figsize=(17.0, 15.5))
fig.patch.set_facecolor("white")
for i, row in enumerate(dynamics["rows"]):
    # Колонка 1 — накоплено к дню: ступенчатые неубывающие линии групп A и B, подписи последних точек.
    ax = axes[i, 0]
    ax.set_facecolor("white")
    top = 0.0
    for group, color, marker in (("A", "tab:blue", "o"), ("B", "tab:orange", "s")):
        vals = np.asarray(row[group.lower()], dtype=float)
        top = max(top, float(np.max(vals)))
        ax.plot(days, vals, drawstyle="steps-post", color=color, marker=marker, markersize=5,
                linewidth=2.0, label=f"Группа {group}")
        ax.annotate(f"{vals[-1]:,.0f} {row['unit']}".replace(",", " "), xy=(days[-1], vals[-1]),
                    xytext=(6, 6 if group == "B" else -6), textcoords="offset points",
                    ha="left", va="bottom" if group == "B" else "top", fontsize=9)
    ax.set_title(row["title"] + ": накоплено к дню", fontsize=11)
    ax.set_xlabel("День окна")
    ax.set_ylabel(row["title"] + ", " + row["unit"])
    ax.set_xticks(days)
    ax.set_xticklabels(shown_labels)
    ax.set_xlim(days[0] - 0.4, days[-1] + 1.8)
    ax.set_ylim(0.0, top * 1.15)
    ax.grid(True, alpha=0.3)

    # Колонка 2 — разность накопленного B − A: одна линия, ноль штрихом, подпись последней точки.
    ax = axes[i, 1]
    ax.set_facecolor("white")
    diff = np.asarray(row["diff"], dtype=float)
    ax.plot(days, diff, drawstyle="steps-post", color="tab:purple", marker="o", markersize=5,
            linewidth=2.0, label="разность B − A")
    ax.axhline(0.0, color="0.35", linestyle="--", linewidth=1.2, label="ноль")
    last = float(diff[-1])
    ax.annotate(f"{last:+,.0f} {row['unit']}".replace(",", " "), xy=(days[-1], last),
                xytext=(-6, 12), textcoords="offset points", ha="right", fontsize=10)
    ax.set_title(row["title"] + ": за окно " + f"{last:+,.0f} ".replace(",", " ") + row["unit"], fontsize=11)
    ax.set_xlabel("День окна")
    ax.set_ylabel("Разность B − A, " + row["unit"])
    ax.set_xticks(days)
    ax.set_xticklabels(shown_labels)
    ax.set_xlim(days[0] - 0.4, days[-1] + 0.8)
    lo_d, hi_d = min(0.0, float(diff.min())), max(0.0, float(diff.max()))
    span = max(hi_d - lo_d, 1.0)
    ax.set_ylim(lo_d - 0.12 * span, hi_d + 0.22 * span)
    ax.grid(True, alpha=0.3)

legend_handles = [plt.Line2D([0], [0], color="tab:blue", marker="o", label="Группа A: накоплено"),
                  plt.Line2D([0], [0], color="tab:orange", marker="s", label="Группа B: накоплено"),
                  plt.Line2D([0], [0], color="tab:purple", marker="o", label="разность B − A"),
                  plt.Line2D([0], [0], color="0.35", linestyle="--", label="ноль")]
fig.suptitle("Накоплено к дню и разность B − A: первые заказы, регистрации, выручка первых заказов",
             fontsize=14, y=0.995)
fig.legend(handles=legend_handles, loc="upper center", bbox_to_anchor=(0.5, 0.975), ncol=4, frameon=False)
fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.955])
display(fig)
