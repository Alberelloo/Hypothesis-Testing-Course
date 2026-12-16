"""Эталон шага K3 «Письменное решение владельцу» — каркас p7-final, тип шага decide.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: таблица эффектов (K1), таблицы к графикам (K2), объём под неухудшение (A1), план (D1).
Артефакт: отчёт владельцу в формате «Решение → основание → условия → следующий шаг».
Инструменты: apply_decision_rule.
Проверки: check/K3.py — report_table_matches_key, decision_follows_rule, next_step_sized_for_ni.
"""
NUMBERS = (
    "decision",
    "effect_primary_daily",
    "next_step_n",
    "next_step",
)

# Решение — только по правилу плана: правило применяет инструмент каркаса, а не мнение аналитика
decision = publish("decision", apply_decision_rule(primary, ni, plan["alpha"]), "decision")

# Эффект в единицах владельца: дополнительные заказы в день при полной выкатке
effect_primary_daily = publish("effect_primary_daily", effect_primary * int(plan["users_per_day"]), "f1")

# Следующий шаг зависит от того, какое именно условие правила не выполнено
primary_ok = primary["p_value"] < plan["alpha"] and primary["ci"][0] > 0.0
if not primary_ok:
    reason = "основная метрика не доказана: интервал не лежит выше нуля"
    next_step_n, next_step = 0, "новый тест с новым планом; текущий тест не продлевается"
elif not ni["proven"]:
    reason = "неухудшение не доказано: верхняя граница одностороннего интервала выше границы плана"
    next_step_n = n_ni_plan
    next_step = "новый тест с объёмом, рассчитанным под неухудшение, или пересмотр границы с владельцем; текущий тест не продлевается"
else:
    reason = "основная метрика доказана, неухудшение доказано"
    next_step_n, next_step = 0, "поэтапная выкатка с контролем метрик на полной волне"
next_step_n = publish("next_step_n", next_step_n, "int")
next_step = publish("next_step", next_step, "str")

report_table = pd.DataFrame([
    {"метрика": plan["metric_primary"], "роль": "основная", "эффект": effect_primary,
     "интервал": f"[{ci_primary[0]:+.4f}; {ci_primary[1]:+.4f}]", "p-value": p_primary,
     "вердикт": "эффект доказан" if primary_ok else "не доказан"},
    {"метрика": plan["metric_secondary"] + " (покупатели)", "роль": "вторичная", "эффект": effect_secondary,
     "интервал": f"[{ci_secondary[0]:+.1f}; {ci_secondary[1]:+.1f}]", "p-value": p_secondary_adj,
     "вердикт": "эффект доказан" if p_secondary_adj < plan["alpha"] else "не доказан"},
    {"метрика": plan["metric_guard"], "роль": "контрольная", "эффект": effect_guard,
     "интервал": f"верхняя граница {ni_upper:+.5f}", "p-value": p_guard_one_sided,
     "вердикт": f"{'вред есть' if p_guard_one_sided < plan['alpha'] else 'вред не доказан'}; "
                f"{'неухудшение доказано' if ni['proven'] else 'неухудшение не доказано'}"},
])
report = pd.DataFrame([
    {"раздел": "Решение", "текст": ("выкатывать (rollout)" if decision == "rollout" else "не выкатывать (hold)")
     + f"; {effect_primary_daily:+.1f} заказов в день при полной выкатке"},
    {"раздел": "Основание", "текст": reason + f"; эффект {effect_primary:+.4f} [{ci_primary[0]:+.4f}; {ci_primary[1]:+.4f}], "
     f"p-value {p_primary:.4f}; верхняя граница по контрольной метрике {ni_upper:+.5f} против границы {plan['ni_margin']:.5f}"},
    {"раздел": "Условия", "текст": f"тест остановлен один раз по истечении окна; SRM не сработал; критерии проверены "
     f"пересплитом; мощность неухудшения при объёме теста — {ni_power_actual:.1%}; параметры плана не менялись"},
    {"раздел": "Следующий шаг", "текст": next_step + (f" (объём {next_step_n})" if next_step_n else "")},
])
print(f"K3: решение {decision}; {reason}; следующий шаг: {next_step}")
report_table, report
