"""Машинные проверки шага K3 «Решение и регламент» — каркас p3-offline, тип шага decide.

decision_follows_rule — решение следует правилу плана и совпадает с ключом кейса.
report_matches_key    — числа отчёта совпадают с шагами оценки и дизайна; разделы отчёта в заданном формате.
regulation_consistent — регламент полон, запрещает неверную единицу и продление без плана, следующий шаг согласован с решением.
"""
truth = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
verdict = truth["verdict"]
obs = truth["observed"]

# decision_follows_rule
expected = "rollout" if (primary["p_value"] < alpha and float(primary["ci"][0]) > 0.0
                         and float(primary["ci"][0]) > breakeven and ni["proven"]) else "hold"
assert decision == expected, "decision_follows_rule: решение не следует правилу плана"
assert primary_ok == ("да" if (primary["p_value"] < alpha and float(primary["ci"][0]) > 0.0) else "нет"), "decision_follows_rule: условие значимости записано неверно"
assert payback_met == ("да" if float(primary["ci"][0]) > breakeven else "нет"), "decision_follows_rule: условие окупаемости записано неверно"
assert ni_ok_stop == ("да" if ni["proven"] else "нет"), "decision_follows_rule: условие неухудшения записано неверно"
assert decision == verdict["decision"], "decision_follows_rule: решение расходится с вердиктом ключа"
assert decision == ("rollout" if verdict["primary_significant"] and verdict["ni_proven"] and verdict["decision"] == "rollout" else "hold"), "decision_follows_rule: вердикт ключа не согласован с решением"
assert DECISION_TEXT[decision] in report["содержание"].iloc[0], "decision_follows_rule: отчёт не содержит текст решения"

# report_matches_key
assert list(report["раздел"]) == ["Решение", "Основание", "Условия", "Следующий шаг"], "report_matches_key: разделы отчёта не по формату"
per_day_k3_check = int(plan["users_per_day"])
assert order_units_point == int(round(float(primary["effect"]) * per_day_k3_check)), "report_matches_key: точечная оценка в заказах в день пересчитана неверно"
assert order_units_lb == int(round(float(primary["ci"][0]) * per_day_k3_check)), "report_matches_key: нижняя граница в заказах в день пересчитана неверно"
assert order_units_threshold == int(round(float(breakeven) * per_day_k3_check)), "report_matches_key: порог окупаемости в заказах в день пересчитан неверно"
assert order_units_lb <= order_units_threshold <= order_units_point or order_units_point < order_units_threshold, "report_matches_key: порядок точечной оценки, нижней границы и порога не согласован"
assert str(order_units_lb) in report["содержание"].iloc[1] and str(order_units_point) in report["содержание"].iloc[1], "report_matches_key: числа отчёта не совпадают с шагом оценки"
assert str(order_units_threshold) in report["содержание"].iloc[1], "report_matches_key: порог окупаемости не назван в отчёте в единицах владельца"
assert units_phrase_lb.startswith(str(order_units_lb)) and units_phrase_point.startswith(str(order_units_point)), "report_matches_key: словесная форма числа не согласована с числом"
assert str(order_units_lb) in units_phrase_lb and "в день" in units_phrase_lb, "report_matches_key: единицы владельца не «в день»"
assert (decision == "rollout") == next_step.startswith("раскатывать"), "report_matches_key: следующий шаг не согласован с решением"
assert next_step in report["содержание"].iloc[3], "report_matches_key: следующий шаг не совпадает с разделом отчёта"
assert abs(float(primary["effect"]) - obs["effect_primary"]) < 1e-9, "report_matches_key: эффект не совпадает с ключом"

# regulation_consistent
assert regulation_rules == len(regulation) == 5, "regulation_consistent: число правил регламента не равно пяти"
assert set(regulation["правило"]) == {"единица анализа", "сопоставимость групп", "порог окупаемости",
                                     "контрольная метрика", "решение и следующий шаг"}, "regulation_consistent: состав регламента неполный"
assert regulation["разрешено"].str.len().min() > 0 and regulation["запрещено"].str.len().min() > 0, "regulation_consistent: пустая ячейка регламента"
row_unit = regulation[regulation["правило"] == "единица анализа"].iloc[0]
assert "пользовател" in row_unit["разрешено"] and "сесси" in row_unit["запрещено"], "regulation_consistent: единица анализа не названа или сессии не запрещены"
row_pay = regulation[regulation["правило"] == "порог окупаемости"].iloc[0]
assert "нижн" in row_pay["разрешено"] and "до данных" in row_pay["основание"], "regulation_consistent: правило порога окупаемости неполное"
row_guard = regulation[regulation["правило"] == "контрольная метрика"].iloc[0]
assert "неухудшение" in row_guard["разрешено"] and "незначимо" in row_guard["основание"], "regulation_consistent: правило контрольной метрики неполное"
row_bal = regulation[regulation["правило"] == "сопоставимость групп"].iloc[0]
assert "ITT" in row_bal["основание"] and "после воздействия" in row_bal["запрещено"], "regulation_consistent: правило сопоставимости неполное"
assert "без нового плана" in regulation[regulation["правило"] == "решение и следующий шаг"].iloc[0]["запрещено"], "regulation_consistent: продление без плана не запрещено"
print("K3: решение следует правилу плана и совпадает с ключом; отчёт в заданном формате с числами шага оценки; "
      "регламент полон и запрещает неверную единицу и продление без плана")
