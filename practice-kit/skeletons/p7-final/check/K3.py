"""Машинные проверки шага K3 «Письменное решение владельцу» — каркас p7-final, тип шага decide.

report_table_matches_key  — числа отчёта совпадают с ключом кейса.
decision_follows_rule     — решение совпадает с правилом плана и ключом.
next_step_sized_for_ni    — если неухудшение не доказано, объём следующего теста равен расчёту шага валидации.
"""
truth = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
key, verdict = truth["observed"], truth["verdict"]

# report_table_matches_key
assert abs(effect_primary_daily - key["effect_primary_daily"]) <= 1e-6, "report_table_matches_key: эффект в заказах в день не совпадает с ключом"
assert abs(effect_primary - key["effect_primary"]) <= 1e-9 and abs(p_primary - key["p_primary"]) <= 1e-9, \
    "report_table_matches_key: основная метрика в отчёте не совпадает с ключом"
assert abs(ni_upper - key["ni_upper"]) <= 1e-9 and abs(effect_guard - key["effect_guard"]) <= 1e-9, \
    "report_table_matches_key: контрольная метрика в отчёте не совпадает с ключом"
assert abs(p_secondary_adj - key["p_secondary"]) <= 1e-9, "report_table_matches_key: вторичная метрика в отчёте не совпадает с ключом"
assert list(report_table["роль"]) == ["основная", "вторичная", "контрольная"], "report_table_matches_key: в отчёте не все роли метрик"
assert list(report["раздел"]) == ["Решение", "Основание", "Условия", "Следующий шаг"], \
    "report_table_matches_key: отчёт не в формате «Решение → основание → условия → следующий шаг»"

# decision_follows_rule
assert decision in ("hold", "rollout"), "decision_follows_rule: код решения вне словаря плана"
assert decision == verdict["decision"] == apply_decision_rule(primary, ni, plan["alpha"]), \
    "decision_follows_rule: решение не совпадает с правилом плана или ключом"
assert decision == ("rollout" if verdict["primary_significant"] and verdict["ni_proven"] else "hold"), \
    "decision_follows_rule: решение не следует из условий ключа"
assert primary_ok == verdict["primary_significant"] and ni["proven"] == verdict["ni_proven"], \
    "decision_follows_rule: условия правила не совпадают с ключом"

# next_step_sized_for_ni
if not ni["proven"]:
    assert next_step_n == n_ni_plan and next_step_n > 0, "next_step_sized_for_ni: объём следующего теста не равен расчёту под неухудшение"
    assert "не продлевается" in next_step, "next_step_sized_for_ni: текущий тест нельзя продлевать после просмотра результата"
else:
    assert next_step_n == 0, "next_step_sized_for_ni: при доказанном неухудшении новый тест не нужен"
if not primary_ok:
    assert next_step_n == 0, "next_step_sized_for_ni: при недоказанной основной метрике следующий шаг — новый план, а не объём под неухудшение"
print(f"K3: решение {decision} следует правилу плана; следующий шаг согласован с объёмом под неухудшение")
