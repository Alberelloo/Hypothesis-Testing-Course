"""Машинные проверки шага K1 «Эффект, окупаемость и устойчивость» — каркас p3-offline, тип estimate.

effect_matches_key      — эффект, интервал, z, p-value и заказы в день по основной метрике совпадают с ключом.
payback_rule            — запас нижней границы над порогом, объём для доказательства окупаемости (минимальный:
                          на единицу меньше — уже не хватает) и фраза-вердикт — из чисел.
decomposition_consistent — средний чек покупателя и выручка на пользователя — z_test_means по тем же массивам;
                          тождество выручка = конверсия × чек выполняется с невязкой ближе 1e-9.
robust_consistent       — эффекты по платформам, перевзвешивание и оценка без ошибок оплаты пересчитаны;
                          интервалы платформ и вердикт пересечения — из чисел.
guardrail_follows_rule  — контрольная метрика: вред, верхняя граница, p-value неухудшения — как в ключе.
decision_follows_rule   — решение — инструмент apply_decision_rule_payback по трём условиям; причина перечисляет их.
"""
import math
from statistics import NormalDist

KEY = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
OBS = KEY["observed"]

# effect_matches_key
assert x_a == OBS["x_a"] and x_b == OBS["x_b"], "effect_matches_key: счётчики заказов не совпадают с ключом"
for name, key in (("p_a", "p_a"), ("p_b", "p_b"), ("effect_primary", "effect_primary"),
                  ("relative_primary", "relative_primary"), ("se_primary", "se_primary"), ("z_primary", "z_primary")):
    assert abs(globals()[name] - OBS[key]) < 5e-5, f"effect_matches_key: {name} не совпадает с ключом"
assert abs(ci_low - OBS["ci_primary"][0]) < 5e-5 and abs(ci_high - OBS["ci_primary"][1]) < 5e-5, \
    "effect_matches_key: интервал не совпадает с ключом"
assert abs(p_primary - OBS["p_primary"]) < 1e-9, "effect_matches_key: p-value не совпадает с ключом"
assert abs(effect_primary_daily - OBS["effect_primary_daily"]) < 1e-6, "effect_matches_key: эффект в заказах в день не из ключа"
assert abs(effect_lb_daily - ci_low * users_per_day) < 1e-9 and abs(breakeven_daily - breakeven * users_per_day) < 1e-9, \
    "effect_matches_key: нижняя граница и порог в заказах в день не «доля × поток»"

# payback_rule
assert abs(ci_low_margin - (ci_low - breakeven)) < 1e-12, "payback_rule: запас не «нижняя граница минус порог»"
if effect_primary > breakeven:
    n_required = math.ceil(n_total * (z_alpha * se_primary / (effect_primary - breakeven)) ** 2)
    assert n_payback == n_required, "payback_rule: объём для доказательства окупаемости не (z·SE/разница)² от фактического"
    se_at = lambda n: se_primary * math.sqrt(n_total / n)   # SE падает как 1/√n при сохранении точечной оценки
    assert effect_primary - z_alpha * se_at(n_payback) >= breakeven > effect_primary - z_alpha * se_at(n_payback - 1), \
        "payback_rule: объём не минимален — на единицу меньше нижняя граница всё ещё не ниже порога"
else:
    assert n_payback == 0, "payback_rule: при эффекте не выше порога объём должен быть 0"
assert abs(n_payback_ratio - n_payback / n_total) < 1e-12, "payback_rule: отношение объёма не из чисел"
if ci_low >= breakeven:
    expected = "да", "нижняя граница интервала не ниже порога окупаемости — окупаемость доказана"
elif effect_primary > breakeven:
    expected = "нет", ("точечная оценка выше порога окупаемости, но нижняя граница интервала ниже — "
                       "окупаемость не доказана")
else:
    expected = "нет", "точечная оценка не выше порога окупаемости — окупаемость не доказана"
assert (payback_ok, payback_phrase) == expected, "payback_rule: вердикт или фраза не из сравнения с порогом"

# decomposition_consistent
for name, key in (("aov_a", "aov_a"), ("aov_b", "aov_b"), ("aov_effect", "effect_secondary"),
                  ("aov_relative", "relative_secondary"), ("p_aov", "p_secondary")):
    assert abs(globals()[name] - OBS[key]) < 5e-5, f"decomposition_consistent: {name} не совпадает с ключом"
assert abs(aov_ci[0] - OBS["ci_secondary"][0]) < 1e-6 and abs(aov_ci[1] - OBS["ci_secondary"][1]) < 1e-6, \
    "decomposition_consistent: интервал среднего чека не совпадает с ключом"
assert len(buyers_a) == x_a and len(buyers_b) == x_b, "decomposition_consistent: покупатели — не пользователи с заказом"
assert abs(rev_a - p_a * aov_a) < 1e-6 and abs(rev_b - p_b * aov_b) < 1e-6, \
    "decomposition_consistent: выручка на пользователя ≠ конверсия × средний чек покупателя"
assert abs(decomp_gap) < 1e-9, "decomposition_consistent: относительное тождество расходится больше 1e-9"

# robust_consistent
for plat, published in (("mobile", platform_effect_mobile), ("desktop", platform_effect_desktop)):
    a_p = group_a[group_a["platform"] == plat]
    b_p = group_b[group_b["platform"] == plat]
    r = z_test_props(int(a_p["order"].sum()), len(a_p), int(b_p["order"].sum()), len(b_p), alpha)
    assert abs(published - r["effect"]) < 1e-12, f"robust_consistent: эффект по платформе {plat} не пересчёту"
overlap = platform_ci_mobile[0] <= platform_ci_desktop[1] and platform_ci_desktop[0] <= platform_ci_mobile[1]
assert platform_overlap == ("пересекаются" if overlap else "не пересекаются"), \
    "robust_consistent: вердикт пересечения интервалов платформ не из интервалов"
weights_manual = user_level["platform"].value_counts(normalize=True)
assert abs(weighted_effect - sum(float(weights_manual[p]) * e for p, e in (("mobile", platform_effect_mobile),
                                                                           ("desktop", platform_effect_desktop)))) < 1e-12, \
    "robust_consistent: перевзвешенный эффект не Σ(доля платформы × эффект платформы)"
assert abs(weighted_gap - (weighted_effect - effect_primary)) < 1e-12, \
    "robust_consistent: расхождение с оценкой на всех не «перевзвешенная минус ITT»"
assert n_excl == g_a + g_b and n_excl > 0, "robust_consistent: исключены не пользователи с ошибкой оплаты"
assert abs(effect_excl - z_test_props(int(excl_a["order"].sum()), len(excl_a), int(excl_b["order"].sum()), len(excl_b), alpha)["effect"]) < 1e-12, \
    "robust_consistent: эффект без ошибок оплаты не пересчёту"

# guardrail_follows_rule
assert g_a == OBS["g_a"] and g_b == OBS["g_b"], "guardrail_follows_rule: счётчики ошибок оплаты не совпадают с ключом"
for name, key in (("guard_a", "guard_a"), ("guard_b", "guard_b"), ("effect_guard", "effect_guard"),
                  ("p_guard_one_sided", "p_guard_one_sided"), ("ni_upper", "ni_upper"), ("ni_p", "ni_p")):
    assert abs(globals()[name] - OBS[key]) < 5e-5, f"guardrail_follows_rule: {name} не совпадает с ключом"
assert guard["proven"] == (ni_upper <= ni_margin) == OBS["ni_proven"], "guardrail_follows_rule: вердикт неухудшения не из границы"
assert ni_verdict == ("доказано" if guard["proven"] else "не доказано"), "guardrail_follows_rule: текст вердикта не из proven"

# decision_follows_rule
expected_code = "rollout" if (p_primary < alpha and ci_low > 0.0 and ci_low >= breakeven and guard["proven"]) else "hold"
assert decision == expected_code == KEY["verdict"]["decision"], "decision_follows_rule: решение не по правилу плана с порогом"
assert primary_ok == ("да" if p_primary < alpha and ci_low > 0.0 else "нет"), \
    "decision_follows_rule: primary_ok не из p-value и нижней границы"
assert decision_reason == (f"значимость и интервал выше нуля — {primary_ok}; окупаемость по нижней границе — {payback_ok}; "
                           f"неухудшение контрольной метрики — {'да' if guard['proven'] else 'нет'}"), \
    "decision_follows_rule: причина решения не перечисляет три условия"
assert format_number(decision, "decision") == {"hold": "не выкатывать (hold)", "rollout": "выкатывать (rollout)"}[decision], \
    "decision_follows_rule: текст решения не из формата decision"

print("K1: эффект и интервал как в ключе, вердикт окупаемости и объём для её доказательства — из чисел, выручка "
      "разложена в конверсия × чек с нулевой невязкой, эффекты по платформам пересчитаны, интервалы и вердикт "
      "пересечения — из чисел, оценка без ошибок оплаты пересчитана, вердикты контрольной метрики — из чисел, "
      "решение — по правилу плана")
