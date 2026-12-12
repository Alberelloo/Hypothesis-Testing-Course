"""Эталон шага K3 «Отчёт владельцу» — каркас p2-checkout, тип шага decide.

КОНТРАКТ (ENV-34a): реализация (ENV-34b) написана поверх оценок шага K2 и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: K2.
Артефакт: отчёт владельцу.
Инструменты: apply_decision_rule.
Проверки: check/K3.py — report_table_matches_key, decision_follows_rule.
"""
# Ключи, которые эталон пишет в реестр чисел; тексты каркаса ссылаются на них как n.<ключ> (плейсхолдер n).
NUMBERS = (
    "effect_primary_daily", # эффект основной метрики в единицах, понятных владельцу, за день
    "decision",    # решение по правилу плана
)

plan = json.loads(Path("data/plan.json").read_text(encoding="utf-8"))
alpha = plan["alpha"]
decision = publish("decision", apply_decision_rule(primary, ni, alpha), "decision")
effect_primary_daily = publish("effect_primary_daily", effect_primary * plan["users_per_day"], "int")

# Итоговая таблица отчёта — из оценок шага K2: по каждой метрике её роль и вердикт, который эта роль поддерживает.
primary_ok = primary["p_value"] < alpha and primary["ci"][0] > 0.0
report_table = pd.DataFrame([
    {"метрика": plan["metric_primary"], "роль": "основная", "A": primary["p_a"], "B": primary["p_b"],
     "эффект": effect_primary, "нижняя": primary["ci"][0], "верхняя": primary["ci"][1],
     "p-value": p_primary,
     "вердикт": "эффект есть, интервал выше нуля" if primary_ok else "эффект не доказан"},
    {"метрика": plan["metric_secondary"], "роль": "вторичная", "A": secondary["mean_a"], "B": secondary["mean_b"],
     "эффект": secondary["effect"], "нижняя": secondary["ci"][0], "верхняя": secondary["ci"][1],
     "p-value": p_secondary_holm,
     "вердикт": "эффект есть" if p_secondary_holm < alpha else "эффект не доказан"},
    {"метрика": plan["metric_guard"], "роль": "контрольная", "A": ni["p_a"], "B": ni["p_b"],
     "эффект": ni["effect"], "нижняя": float("nan"), "верхняя": ni_upper,
     "p-value": p_guard_one_sided,
     "вердикт": ("вред есть; " if p_guard_one_sided < alpha else "вред не доказан; ")
                + ("неухудшение доказано" if ni["proven"] else "вред больше границы не доказан")},
])
print(f"Решение: {format_number(decision, 'decision')}; эффект основной метрики — около {effect_primary_daily} "
      f"{plan['metric_primary']} в день при полной выкатке")
report_table
