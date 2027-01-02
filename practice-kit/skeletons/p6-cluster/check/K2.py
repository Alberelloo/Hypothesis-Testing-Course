"""Машинные проверки шага K2 «Отчёт владельцу: интервал, а не p — три способа на одной фигуре» — каркас p6-cluster.

perm_consistent   — p-value перестановочного теста по правилу «+1» пересчитан из массива статистик; интервал накрывает ноль
                    и оценку и согласован с CR1 в пределах 0,1 п.п. на границу; вердикт — «не значим» (свойство кейса).
guard_consistent  — счётчики контрольной метрики — из таблицы кластеров; верхняя граница пересчитана; свойства кейса: вред не
                    замечен, неухудшение не доказано.
decision_by_rule  — решение — по правилу плана из результатов шага K1 и теста неухудшения; текст причины называет оба условия.
figure_invariants — фигура 1 × 3, три оценки, ноль накрывают ровно кластерные интервалы.
"""
import math

from practice_kit.tools import DECISION_TEXT, apply_decision_rule, ni_test

# perm_pvalue — инструмент PF-6-1 преамбулы тетради (как apply_decision_rule — PF-2-1).

# perm_consistent
recount = sum(1 for a in intercepts if abs(a) >= abs(t_obs))
assert n_extreme == recount and math.isclose(p_perm, (recount + 1.0) / (len(intercepts) + 1.0), rel_tol=1e-12), \
    "perm_consistent: p-value перестановочного теста не пересчитан по правилу «+1»"
assert len(intercepts) == int(perm_repeats), "perm_consistent: число перестановок не равно плану"
assert math.isclose(p_perm, perm_pvalue(t_obs, intercepts)["p_value"], rel_tol=1e-12), "perm_consistent: инструмент и пересчёт расходятся"
assert p_perm >= alpha and verdict_perm == "не значим", "perm_consistent: перестановочный тест значим — свойство кейса нарушено"
assert ci_perm[0] < 0.0 < ci_perm[1] and ci_perm[0] <= effect_naive <= ci_perm[1], "perm_consistent: интервал не накрывает ноль или оценку"
assert abs(ci_perm[0] - ci_cr1[0]) <= 0.001 and abs(ci_perm[1] - ci_cr1[1]) <= 0.001, \
    "perm_consistent: перестановочный интервал расходится с CR1 более чем на 0,1 п.п."
assert width_naive < width_user < width_cr1 and abs(width_perm - width_cr1) <= 0.001, \
    "perm_consistent: ширины интервалов не упорядочены: наивный < пользовательский < кластерный"
for lo, hi in (ci_user, ci_naive, ci_cr1, ci_perm):
    assert math.isfinite(lo) and math.isfinite(hi) and lo < hi, "perm_consistent: интервал не конечен или перевёрнут"

# guard_consistent
assert g_a + g_b == int(users["payment_error"].sum()), "guard_consistent: счётчики контрольной метрики не из таблицы кластеров"
ni_check = ni_test(g_a, n_a, g_b, n_b, float(ni_margin), alpha)
assert math.isclose(ni_upper, ni_check["upper"], rel_tol=1e-12) and math.isclose(guard_effect, ni_check["effect"], rel_tol=1e-12), \
    "guard_consistent: тест неухудшения не пересчитан"
assert ni_verdict == "неухудшение не доказано" and not ni_check["proven"], "guard_consistent: неухудшение доказано — свойство кейса нарушено"
assert harm_verdict == "вред не замечен" and ni_check["p_harm"] >= alpha, "guard_consistent: вред замечен — свойство кейса нарушено"
assert ni_upper > float(ni_margin), "guard_consistent: верхняя граница не выше границы плана — вердикт не согласован"

# decision_by_rule
assert decision_code == "hold" == apply_decision_rule(primary, ni, alpha), "decision_by_rule: решение не по правилу плана"
assert format_number_p6(decision, "decision") == DECISION_TEXT[decision_code] and decision_plan.startswith(DECISION_TEXT[decision_code]), \
    "decision_by_rule: текст решения не из словаря правил"
assert "первое условие" in failed_condition and "второе условие" in failed_condition, "decision_by_rule: причина не называет оба условия"
assert "накрывает ноль" in failed_condition and "не доказано" in failed_condition, "decision_by_rule: причина не соответствует свойствам кейса"
assert report_rows == 4 and answer_colleague, "decision_by_rule: сводка владельцу не из четырёх строк или без ответа коллеге"

# figure_invariants
assert figure_panels == figure_cols == figure_points == 3 and figure_rows == 1, "figure_invariants: фигура не 1 × 3 с тремя оценками"
covering = sum(1 for lo, hi in (ci_naive, ci_cr1, ci_perm) if lo <= 0.0 <= hi)
assert figure_zero_covered == covering == 2, "figure_invariants: число интервалов, накрывающих ноль, не равно двум"
# заголовок панели — две строки (метод / вердикт и p): бокс текста целиком внутри полотна (v1.1 — приёмка figure_light.png)
fig.canvas.draw()
_renderer = fig.canvas.get_renderer()
for _ax in fig.axes:
    _title = next(_t for _t in (_ax.title, _ax._left_title, _ax._right_title) if _t.get_text())
    _bb = _title.get_window_extent(_renderer)
    assert _bb.x1 <= fig.bbox.x1 + 0.5 and _bb.x0 >= -0.5, "figure_invariants: заголовок панели выходит за край полотна"
print("K2: перестановочный тест и интервал пересчитаны и согласованы с CR1; контрольная метрика и решение — по правилу плана (hold); "
      "фигура 1 × 3: ноль накрывают кластерные интервалы, наивный — нет")
