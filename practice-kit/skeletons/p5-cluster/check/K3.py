"""Машинные проверки шага K3 «Решение для владельца» — каркас p5-cluster, тип шага decide.

decision_follows_rule — решение следует правилу плана и совпадает с ключом; условия записаны верно.
report_matches_key    — разделы отчёта в заданном формате; числа совпадают с шагами оценки и дизайна;
                        следующий шаг согласован с решением.
naive_not_evidence    — наивный p-value по сессиям ниже α, а решение — hold; вывод не опирается на наивную значимость.
"""
truth = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
obs = truth["observed"]
verdict = truth["verdict"]

# decision_follows_rule
assert g_a == obs["g_a"] and g_b == obs["g_b"], "decision_follows_rule: счётчики контрольной метрики не совпадают с ключом"
assert abs(guard_a_rate - obs["guard_a"]) < 1e-9 and abs(guard_b_rate - obs["guard_b"]) < 1e-9, \
    "decision_follows_rule: доли контрольной метрики не совпадают с ключом"
assert abs(ni_upper - obs["ni_upper"]) < 1e-9, "decision_follows_rule: верхняя граница неухудшения не совпадает с ключом"
assert bool(ni_ok_bool) == bool(obs["ni_proven"]), "decision_follows_rule: вердикт неухудшения не совпадает с ключом"
expected_primary_ok = bool(primary["p_value"] < alpha and float(primary["ci"][0]) > 0.0)
assert primary_ok_bool == expected_primary_ok, "decision_follows_rule: условие основной метрики записано неверно"
assert primary_ok == ("да" if expected_primary_ok else "нет"), "decision_follows_rule: строка условия основной метрики неверна"
assert ni_ok == ("да" if ni_ok_bool else "нет"), "decision_follows_rule: строка условия неухудшения неверна"
assert decision == apply_decision_rule(primary, ni, alpha), "decision_follows_rule: решение не следует правилу плана"
assert decision == verdict["decision"], "decision_follows_rule: решение не совпадает с ключом"
assert list(conditions["выполнено"]) == [primary_ok, ni_ok], "decision_follows_rule: таблица условий не совпадает с флагами"
assert len(conditions) == 2, "decision_follows_rule: в таблице условий не две строки"

# report_matches_key
assert report_sections == 4 and len(report) == 4, "report_matches_key: в отчёте не четыре раздела"
assert list(report["раздел"]) == ["Решение", "Основание", "Условия", "Следующий шаг"], \
    "report_matches_key: разделы отчёта не в формате «Решение → основание → условия → следующий шаг»"
assert f"{primary['effect']:.4f}" in report["содержание"].iloc[1], "report_matches_key: в основании нет эффекта шага оценки"
assert f"{primary['ci'][0]:.4f}" in report["содержание"].iloc[1] and f"{primary['ci'][1]:.4f}" in report["содержание"].iloc[1], \
    "report_matches_key: в основании нет интервала шага оценки"
assert f"{primary['p_value']:.4g}" in report["содержание"].iloc[1], "report_matches_key: в основании нет p-value шага оценки"
assert f"{p_naive:.4g}" in report["содержание"].iloc[1] and f"{p_cr1:.4g}" in report["содержание"].iloc[1], \
    "report_matches_key: в основании нет сравнения с наивным и кластерным тестами"
assert str(n_plan_b) in report["содержание"].iloc[2], "report_matches_key: в условиях нет числа пользователей на группу"
assert f"{mde_current:.4f}" in report["содержание"].iloc[2], "report_matches_key: в условиях нет достижимого MDE"
assert report["содержание"].iloc[3] == next_step, "report_matches_key: следующий шаг отчёта не совпадает с решением"
if decision == "hold":
    assert "новый план" in next_step and "не продлевать" in next_step, \
        "report_matches_key: при hold следующий шаг не требует нового плана и не запрещает продление"
elif decision == "rollout":
    assert "поэтапно" in next_step, "report_matches_key: при rollout следующий шаг не про поэтапный выкат"

# naive_not_evidence
assert p_naive < alpha, "naive_not_evidence: наивный p-value по сессиям не ниже α"
assert p_user >= alpha and p_cr1 >= alpha, "naive_not_evidence: корректный тест отверг нулевую — сценарий не тот"
assert decision == "hold" and primary_ok == "нет", "naive_not_evidence: решение не hold при незначимой основной метрике"
assert "не является основанием" in report["содержание"].iloc[1], \
    "naive_not_evidence: в основании не сказано, что наивная значимость не является основанием"
print("K3: решение следует правилу плана и совпадает с ключом; отчёт из четырёх разделов с числами шагов; "
      "наивная значимость не является основанием решения")
