"""Эталон шага K2 «Дашборд последовательного теста» — каркас p4-sequential, тип шага present.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: таблица траектории и таблицы остановки (K1), таблица «пользователь × группа» (L1), план (D1).
Артефакт: таблица траектории для графика, таблица эффектов по когортам, таблица трёх оценок.
Графики студенты строят по этим таблицам в рабочей ячейке; сборка ноутбука таблиц не рисует.
Инструменты: z_test_props.
Проверки: check/K2.py — trajectory_matches_key, cohorts_match_key, cohorts_stable.
"""
NUMBERS = (
    "weeks",
    "effect_week_min",
    "effect_week_max",
    "week_p_max",
    "effect_range_se",
    "effect_stop_rel",
    "effect_nmax_rel",
    "effect_full_rel",
)

# Таблица траектории для графика: доля информации — только внутри окна; границы — только в дни взглядов;
# отметка остановки — один день
plot_table = trajectory[["день", "эффект", "z", "граница", "взгляд", "за окном"]].copy()
plot_table["доля информации"] = np.where(plot_table["за окном"], np.nan, plot_table["день"] / days_window)
plot_table["отметка остановки"] = plot_table["день"] == stop_day

# Когорты недели первого визита: эффект, интервал уровня плана и p-value — инструментом каркаса
weeks = publish("weeks", int(users["week"].nunique()), "int")
cohort_rows = []
for w, part in users.groupby("week"):
    a = part[part["group"] == "A"]
    b = part[part["group"] == "B"]
    res = z_test_props(int(a["order"].sum()), len(a), int(b["order"].sum()), len(b), alpha)
    cohort_rows.append({"неделя первого визита": int(w), "A": len(a), "B": len(b),
                        "заказы A": int(a["order"].sum()), "заказы B": int(b["order"].sum()),
                        "эффект": res["effect"], "интервал": f"[{res['ci'][0]:.4f}; {res['ci'][1]:.4f}]",
                        "p-value": res["p_value"], "se": res["se"]})
cohorts = pd.DataFrame(cohort_rows).sort_values("неделя первого визита").reset_index(drop=True)
effect_week_min = publish("effect_week_min", float(cohorts["эффект"].min()), "pp2")
effect_week_max = publish("effect_week_max", float(cohorts["эффект"].max()), "pp2")
week_p_max = publish("week_p_max", float(cohorts["p-value"].max()), "p3")
effect_range_se = publish("effect_range_se", float((cohorts["эффект"].max() - cohorts["эффект"].min()) / cohorts["se"].mean()), "f2")

# Три оценки на одной шкале: относительный эффект (к доле группы A) — в день остановки, в конце окна, по всему логу
effect_stop_rel = publish("effect_stop_rel", effect_stop / float(cum["p_a"].iloc[s]), "pct1")
effect_nmax_rel = publish("effect_nmax_rel", effect_at_nmax / float(at_nmax["p_a"]), "pct1")
effect_full_rel = publish("effect_full_rel", effect_full / float(full["p_a"]), "pct1")
estimates = pd.DataFrame([
    {"оценка": "день остановки", "день": stop_day, "эффект": f"{effect_stop:.4f}", "относительно": f"{effect_stop_rel:.1f}%",
     "интервал": f"[{ci_repeat_stop[0]:.4f}; {ci_repeat_stop[1]:.4f}]", "правило": "повторный интервал (граница взгляда)"},
    {"оценка": "конец окна", "день": days_window, "эффект": f"{effect_at_nmax:.4f}", "относительно": f"{effect_nmax_rel:.1f}%",
     "интервал": f"[{ci_at_nmax[0]:.4f}; {ci_at_nmax[1]:.4f}]", "правило": "фиксированный анализ"},
    {"оценка": "весь лог", "день": days_total, "эффект": f"{effect_full:.4f}", "относительно": f"{effect_full_rel:.1f}%",
     "интервал": f"[{ci_full[0]:.4f}; {ci_full[1]:.4f}]", "правило": "фиксированный анализ (за окном — только для сравнения)"},
])
print(f"K2: отметка остановки — день {stop_day}; когорты {weeks}: эффект от {effect_week_min:.4f} до {effect_week_max:.4f}, "
      f"максимальный p {week_p_max:.3f}, разброс {effect_range_se:.2f} SE; относительно: остановка {effect_stop_rel:.1f}%, "
      f"окно {effect_nmax_rel:.1f}%, весь лог {effect_full_rel:.1f}%")
plot_table, cohorts, estimates
