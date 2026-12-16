"""Эталон шага K2 «Графики и таблица к решению» — каркас p7-final, тип шага present.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: таблица эффектов (K1), таблица «пользователь × группа» (L1), план (D1).
Артефакт: таблица эффекта по неделям, таблица контрольной метрики; два графика строятся по ним в рабочей ячейке.
Инструменты: z_test_props.
Проверки: check/K2.py — weekly_table_matches_key, guard_picture_matches_key.
"""
NUMBERS = (
    "weeks",
    "effect_weekly_first",
    "effect_weekly_last",
    "effect_weekly_min",
    "effect_weekly_max",
    "p_weekly_max",
)

# Динамика эффекта по неделям первого визита — та же статистика, что в целом, внутри недели
weekly_rows = []
for week, part in users.groupby("week"):
    a, b = part[part["group"] == "A"], part[part["group"] == "B"]
    res = z_test_props(int(a["order"].sum()), len(a), int(b["order"].sum()), len(b), plan["alpha"])
    weekly_rows.append({"неделя": int(week), "A": len(a), "B": len(b), "заказы A": int(a["order"].sum()),
                        "заказы B": int(b["order"].sum()), "конверсия A": res["p_a"], "конверсия B": res["p_b"],
                        "эффект": res["effect"], "интервал": f"[{res['ci'][0]:+.4f}; {res['ci'][1]:+.4f}]",
                        "p-value": res["p_value"]})
weekly = pd.DataFrame(weekly_rows).sort_values("неделя").reset_index(drop=True)
weekly["доля группы B"] = weekly["B"] / (weekly["A"] + weekly["B"])
weeks = publish("weeks", len(weekly), "int")
effect_weekly_first = publish("effect_weekly_first", float(weekly["эффект"].iloc[0]), "pp2")
effect_weekly_last = publish("effect_weekly_last", float(weekly["эффект"].iloc[-1]), "pp2")
effect_weekly_min = publish("effect_weekly_min", float(weekly["эффект"].min()), "pp2")
effect_weekly_max = publish("effect_weekly_max", float(weekly["эффект"].max()), "pp2")
p_weekly_max = publish("p_weekly_max", float(weekly["p-value"].max()), "p3")

# Спорный guardrail на одной шкале: оценка, верхняя граница одностороннего интервала, граница плана
guard_picture = pd.DataFrame([
    {"величина": "оценка сдвига (B − A)", "значение": effect_guard, "что видно": "близко к нулю"},
    {"величина": "верхняя граница одностороннего интервала", "значение": ni_upper,
     "что видно": "выше границы плана" if ni_upper > plan["ni_margin"] else "не выше границы плана"},
    {"величина": "граница неухудшения из плана", "значение": float(plan["ni_margin"]), "что видно": "порог решения"},
    {"величина": "мощность неухудшения при объёме теста", "значение": ni_power_actual, "что видно": "низкая"},
])

print(f"K2: эффект по неделям от {effect_weekly_min:+.4f} до {effect_weekly_max:+.4f}; максимальный p-value {p_weekly_max:.3f}; "
      f"guardrail: оценка {effect_guard:+.5f}, верхняя граница {ni_upper:.5f}, граница плана {plan['ni_margin']:.5f}")
weekly, guard_picture
