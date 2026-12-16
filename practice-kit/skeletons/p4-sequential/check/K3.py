"""Машинные проверки шага K3 «Решение и регламент» — каркас p4-sequential, тип шага decide.

decision_follows_rule — решение совпадает с правилом плана в день остановки и с ключом кейса.
report_matches_key    — числа отчёта совпадают с шагом оценки и ключом; разделы — «Решение → основание → условия → следующий шаг».
regulation_consistent — в регламенте продление взглядов за максимальный объём запрещено и назван всегда-валидный тест; следующий шаг согласован с решением.
"""
verdict = truth["verdict"]
# decision_follows_rule
expected = "rollout" if (abs(z_stop) >= b_stop and effect_stop > 0.0 and ni_upper_stop <= ni_margin and not harm_k[:s + 1].any()) else "hold"
assert decision == expected, "decision_follows_rule: решение не следует правилу плана в день остановки"
assert primary_ok == (abs(z_stop) >= b_stop and effect_stop > 0.0) and ni_ok_stop == (ni_upper_stop <= ni_margin), "decision_follows_rule: условия правила записаны неверно"
assert decision == verdict["decision"] == ("rollout" if verdict["primary_significant"] and verdict["ni_proven"] and not verdict["guard_harm_detected"] else "hold"), \
    "decision_follows_rule: решение по правилу остановки расходится с вердиктом ключа по всему логу"
assert DECISION_TEXT[decision] in report["содержание"].iloc[0], "decision_follows_rule: отчёт не содержит текст решения"

# report_matches_key
assert list(report["раздел"]) == ["Решение", "Основание", "Условия", "Следующий шаг"], "report_matches_key: разделы отчёта не по формату"
assert math.isclose(effect_lb_daily, round(ci_repeat_stop[0] * int(plan["users_per_day"]))) and effect_lb_daily < effect_point_daily, \
    "report_matches_key: эффект в единицах владельца не по нижней границе повторного интервала"
assert effect_lb_daily >= 0 and math.isclose(effect_point_daily, round(effect_stop * int(plan["users_per_day"]))), "report_matches_key: точечный эффект в единицах владельца пересчитан неверно"
assert str(stop_day) in report["содержание"].iloc[0] and str(last_condition) in report["содержание"].iloc[0], "report_matches_key: отчёт не называет день и условие остановки"
assert f"{effect_stop:.4f}" in report["содержание"].iloc[1] and f"{ni_upper_stop:.4f}" in report["содержание"].iloc[1], "report_matches_key: числа отчёта не совпадают с шагом оценки"
assert f"{fpr_extend:.3f}" in report["содержание"].iloc[2] and fpr_extend > fpr_gst, "report_matches_key: основание запрета продления не совпадает с проверкой правил"

# regulation_consistent
assert len(regulation) == 5 and set(regulation["правило"]) == {"взгляды по расписанию плана", "минимальная длительность", "продление за максимальный объём",
                                                             "отчёт в день остановки", "контрольная метрика"}, "regulation_consistent: состав регламента неполный"
row_ext = regulation[regulation["правило"] == "продление за максимальный объём"].iloc[0]
assert "границами плана" in row_ext["запрещено"] and "mSPRT" in row_ext["разрешено"], \
    "regulation_consistent: продление границ не запрещено или всегда-валидный тест не назван"
assert regulation["запрещено"].str.len().min() > 0 and regulation["разрешено"].str.len().min() > 0, "regulation_consistent: пустая ячейка в регламенте"
assert (decision == "rollout") == next_step.startswith("раскатываем"), "regulation_consistent: следующий шаг не согласован с решением"
assert "mSPRT" in next_step or decision == "hold", "regulation_consistent: при выкатке не назван способ контроля на полной волне"
print("K3: решение следует правилу плана и совпадает с ключом; отчёт в заданном формате с числами шага оценки; регламент запрещает "
      "продление границ за окно и называет всегда-валидный тест")
