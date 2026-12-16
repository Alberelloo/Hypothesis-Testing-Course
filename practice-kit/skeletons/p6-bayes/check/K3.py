"""Машинные проверки шага K3 «Вывод для продакта и ответ коллеге» — каркас p6-bayes, тип шага decide.

report_sections            — отчёт состоит из четырёх разделов формата «Решение → основание → условия → следующий шаг».
decision_matches_rule      — решение в отчёте — решение по правилу плана целиком (потери и контрольная метрика, ключ кейса);
                             следующий шаг с ним согласован.
colleague_reply_consistent — ответ коллеги называет вероятность превосходства на раннем срезе и потери против порога плана.
pvalue_matches_key         — двустороннее p-value на моменте решения совпадает с истиной; расхождение с P(B > A) посчитано верно.
"""
truth = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
key, verdict = truth["observed"], truth["verdict"]

# report_sections
assert list(report["раздел"]) == ["Решение", "Основание", "Условия", "Следующий шаг"], "report_sections: разделы отчёта не «Решение → основание → условия → следующий шаг»"
assert report["текст"].str.len().min() >= 40, "report_sections: раздел отчёта пуст или слишком краток"
conditions = report.loc[report["раздел"] == "Условия", "текст"].iloc[0]
for word in ("SRM", "приор", "ценность", "очищены"):
    assert word in conditions, f"report_sections: в условиях нет «{word}»"
assert "один раз" in conditions and "накрытия" in conditions, "report_sections: в условиях нет момента остановки или оговорки об интервале"

# decision_matches_rule
decision_text = report.loc[report["раздел"] == "Решение", "текст"].iloc[0]
assert decision_final in decision_text, "decision_matches_rule: в разделе «Решение» нет вердикта по правилу потерь"
assert decision_plan in decision_text, "decision_matches_rule: в разделе «Решение» нет решения по плану целиком — без контрольной метрики"
launch_final, launch_early = True, True
for prior_name in PRIORS:
    if not sens[("итоговый", prior_name)]["launch"]:
        launch_final = False
    if not sens[("ранний", prior_name)]["launch"]:
        launch_early = False
if decision_final.startswith("одно"):
    assert (loss_rub_final < eps_rub) == launch_final, "decision_matches_rule: решение не соответствует правилу потерь"
else:
    assert not launch_final and "зависит от приора" in decision_text, "decision_matches_rule: решение зависит от приора, а отчёт это скрывает"
if launch_final:
    assert f"запас до порога {format_number(loss_margin_rub, 'int')} ₽" in decision_text and abs(loss_margin_rub - (eps_rub - loss_rub_final)) <= 1e-9 >= 0.0 and loss_margin_rub >= 0, \
        "decision_matches_rule: запас до порога посчитан неверно или не назван"
# Контрольная метрика — второе условие плана: вердикт неухудшения совпадает с ключом кейса, код решения — оба условия;
# когда правило потерь и частотный тест согласны по основной метрике, решение равно вердикту ключа.
assert ni_proven is verdict["ni_proven"], "decision_matches_rule: вердикт неухудшения по контрольной метрике не совпадает с ключом"
assert decision_code == ("rollout" if launch_final and ni_proven else "hold"), \
    "decision_matches_rule: решение не учитывает оба условия плана — потери и контрольную метрику"
if launch_final == verdict["primary_significant"]:
    assert decision_code == verdict["decision"], "decision_matches_rule: решение по плану расходится с вердиктом ключа"
assert ("не доказано" in decision_text) == (not ni_proven), "decision_matches_rule: раздел «Решение» неверно говорит о контрольной метрике"
if decision_code == "rollout":
    assert "выкатка B" in what_next and "не запускать" not in what_next, "decision_matches_rule: следующий шаг противоречит решению"
else:
    assert "не запускать" in what_next and "выкатка" not in what_next, "decision_matches_rule: следующий шаг противоречит решению"
    if launch_final:
        assert ni_verdict in what_next and format_number(ni_upper, "pp3") in what_next, \
            "decision_matches_rule: следующий шаг не называет причину hold — контрольную метрику с числом"
assert report.loc[report["раздел"] == "Следующий шаг", "текст"].iloc[0] == what_next, "decision_matches_rule: раздел «Следующий шаг» не равен тексту шага"
assert "продлевать" in what_next or "следить" in what_next, "decision_matches_rule: следующий шаг не называет ни контроля, ни запрета на продление"

# colleague_reply_consistent
assert format_number(p_early_flat, "f4") in colleague_reply and format_number(colleague_threshold, "f2") in colleague_reply, "colleague_reply_consistent: в ответе нет P(B > A) раннего среза или порога коллеги"
assert format_number(loss_ratio_early, "f2") in colleague_reply and format_number(loss_rub_early, "int") in colleague_reply, "colleague_reply_consistent: в ответе нет потерь раннего среза"
above = p_early_flat > colleague_threshold
assert ("выше порога" in colleague_reply) == above, "colleague_reply_consistent: ответ неверно говорит о превышении порога коллеги"
assert colleague_verdict in colleague_reply or colleague_verdict.capitalize() in colleague_reply, "colleague_reply_consistent: ответ не содержит вывода по правилу плана"
if not launch_early:
    assert "не запускать" in colleague_verdict, "colleague_reply_consistent: правило плана на раннем срезе не выполнено, а ответ это не говорит"
assert f"дня {format_number(decision_day, 'int')}" in colleague_reply, "colleague_reply_consistent: ответ не называет момент решения из плана"

# pvalue_matches_key
final_row = pvalue_table.loc[pvalue_table["срез"] == "итоговый"].iloc[0]
# Истина хранит наблюдения с десятью знаками — допуск 1e-6 много меньше любой ошибки пересчёта и много больше округления
assert abs(float(final_row["p-value двустороннее"]) - key["p_primary"]) <= 1e-6 and abs(float(final_row["z"]) - key["z_primary"]) <= 1e-6, \
    "pvalue_matches_key: p-value или z на моменте решения не совпадают с истиной"
assert verdict["primary_significant"] == (p_two_final < float(plan["alpha"])), "pvalue_matches_key: значимость по истине не соответствует p-value"
assert abs(gap_final - abs(p_final_flat - (1.0 - p_one_final))) <= 5e-5 and abs(gap_early - abs(p_early_flat - (1.0 - p_one_early))) <= 5e-5, \
    "pvalue_matches_key: расхождение P(B > A) с 1 − p-value посчитано неверно"
assert list(pvalue_table["срез"]) == ["ранний", "итоговый"] and pvalue_table["расхождение"].min() >= 0.0, "pvalue_matches_key: таблица p-value неполна"
print("K3: отчёт из четырёх разделов; решение по правилу плана — потери и контрольная метрика, вердикт неухудшения совпал с ключом; ответ коллеге с числами раннего среза; p-value совпал с истиной")
