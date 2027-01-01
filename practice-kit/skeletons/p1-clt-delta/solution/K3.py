"""Эталон шага K3 «Отчёт для бизнес-заказчика» — каркас p1-clt-delta, тип decide.

Входы: оценки и интервалы (K1); таблицы и фигуры (K2); план — правило решения, visitors_per_day, horizon_days.
Артефакт: деньги на нового посетителя, в день и на месяц; записка для бизнес-заказчика двумя абзацами
(нарратив K3.n2 — markdown-ячейка перед этим кодом) и статическая сетка 3×2 «метрика × накопленное | по дням».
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
grid = visitor_level[["visitor_id", "group", "assign_date", "registered", "first_order", "first_revenue"]].copy()
grid["assign_day"] = (pd.to_datetime(grid["assign_date"]) - start_ts).dt.days + 1


def _pct(num, den):
    """Доля в процентах: числитель и знаменатель — счётчики, пустой знаменатель даёт nan."""
    return 100.0 * float(num) / float(den) if den else float("nan")


# dynamics: строки — три метрики плана; столбцы — накопленное значение к дню t и значение по дням
# назначения. Накопленное: посетители, назначенные в дни ≤ t, со своим исходом за окно.
# По дням: посетители, назначенные ровно в день t, и их исход за всё окно (поздние дни занижены).
dynamics = {"rows": [], "cols": ["accumulated", "daily"], "days": days}
for key, title, unit, m_name in (
        ("conv", "Конверсия в первый заказ", "%", metrics[0]["name"]),
        ("reg", "Доля регистраций", "%", metrics[1]["name"]),
        ("aov", "Средний чек первого заказа", "₽", metrics[2]["name"]),
):
    acc = {"a": [], "b": []}
    daily = {"a": [], "b": []}
    for t in days:
        for group in ("A", "B"):
            g = group.lower()
            part = grid[(grid["group"] == group) & (grid["assign_day"] <= t)]
            if key == "conv":
                acc[g].append(_pct(int(part["first_order"].sum()), len(part)))
            elif key == "reg":
                acc[g].append(_pct(int(part["registered"].sum()), len(part)))
            else:
                hit = part["first_order"] == 1
                acc[g].append(float(part.loc[hit, "first_revenue"].mean()) if hit.any() else float("nan"))
            today = grid[(grid["group"] == group) & (grid["assign_day"] == t)]
            if key == "conv":
                daily[g].append(_pct(int(today["first_order"].sum()), len(today)))
            elif key == "reg":
                daily[g].append(_pct(int(today["registered"].sum()), len(today)))
            else:
                hit = today["first_order"] == 1
                daily[g].append(float(today.loc[hit, "first_revenue"].mean()) if hit.any() else float("nan"))
    dynamics["rows"].append({"key": key, "metric": m_name, "title": title, "unit": unit,
                             "accumulated": acc, "daily": daily})

tick_labels = [(start_ts + pd.Timedelta(days=d - 1)).strftime("%d.%m") for d in days]
shown_labels = [lab if (i % 2 == 0 or i == len(days) - 1) else "" for i, lab in enumerate(tick_labels)]

fig, axes = plt.subplots(3, 2, figsize=(17.0, 15.5))
fig.patch.set_facecolor("white")
for i, row in enumerate(dynamics["rows"]):
    for j, col in enumerate(dynamics["cols"]):
        ax = axes[i, j]
        ax.set_facecolor("white")
        top = 0.0
        last_a = float(row[col]["a"][-1])
        last_b = float(row[col]["b"][-1])
        for group, color, marker in (("A", "tab:blue", "o"), ("B", "tab:orange", "s")):
            vals = np.asarray(row[col][group.lower()], dtype=float)
            top = max(top, float(np.nanmax(vals)))
            ax.plot(days, vals, color=color, marker=marker, markersize=5, linewidth=2.0,
                    label=f"Группа {group}")
            # подпись большей из двух последних точек — над точкой, меньшей — под ней: так две подписи
            # расходятся в разные стороны и не накладываются, даже когда значения почти равны
            is_upper = vals[-1] >= last_b if group == "A" else vals[-1] > last_a
            ax.annotate(f"{vals[-1]:.2f} {row['unit']}", xy=(days[-1], vals[-1]),
                        xytext=(6, 6 if is_upper else -6), textcoords="offset points",
                        ha="left", va="bottom" if is_upper else "top", fontsize=9)
        ax.set_title(row["title"] + (": накоплено к дню" if col == "accumulated" else ": по дням назначения"),
                     fontsize=11)
        ax.set_xlabel("День назначения в окне (1–14)")
        ax.set_ylabel(row["title"] + ", " + row["unit"])
        ax.set_xticks(days)
        ax.set_xticklabels(shown_labels)
        ax.set_xlim(days[0] - 0.4, days[-1] + 0.6)
        ax.set_ylim(0.0, top * 1.15)
        ax.grid(True, alpha=0.3)

legend_handles = [plt.Line2D([0], [0], color="tab:blue", marker="o", label="Группа A"),
                  plt.Line2D([0], [0], color="tab:orange", marker="s", label="Группа B")]
fig.suptitle("Динамика трёх метрик: накоплено к дню и по дням назначения", fontsize=14, y=0.995)
fig.legend(handles=legend_handles, loc="upper center", bbox_to_anchor=(0.5, 0.975), ncol=2, frameon=False)
fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.955])
display(fig)
