"""Машинные проверки шага A1 «Проверки перед оценками: ICC метрик, уровень теста на перестановках кластеров» — каркас p6-cluster.

icc_consistent             — ICC копии равен единице, страниц — около нуля; дизайн-эффекты пересчитываются через design_effect.
repeats_enough             — число повторов и MCSE — из плана перестановок; доли пересчитаны из счётчиков верно.
naive_inflates             — наивный тест по сессиям на копии конверсии выше уровня более чем на LEVEL_TOL_MCSE MCSE.
correct_hold               — агрегация к пользователю и CR1 держат уровень в пределах LEVEL_TOL_MCSE MCSE.
direction_depends_on_metric — наивный тест по естественной сессионной метрике не завышает уровень так, как наивный по копии.
"""
# icc_consistent
assert icc_copy == 1.0, "icc_consistent: ICC копии конверсии не равен единице"
assert abs(icc_pages) < 0.02, "icc_consistent: ICC страниц далеко от нуля — страницы зависят от пользователя?"
assert math.isclose(de_copy, design_effect(1.0, m_bar, cluster_cv), rel_tol=1e-12), "icc_consistent: дизайн-эффект копии не пересчитывается"
assert math.isclose(de_pages, design_effect(icc_pages, m_bar, cluster_cv), rel_tol=1e-12), "icc_consistent: дизайн-эффект страниц не пересчитывается"
assert de_copy > de_pages and de_copy > 1.3, "icc_consistent: дизайн-эффекты не упорядочены как ICC"
assert abs(de_pages - 1.0) < 0.03, "icc_consistent: дизайн-эффект страниц не близок к единице"

# repeats_enough
assert perm_repeats == int(plan["perm_repeats"]) and perm_seed == int(plan["perm_seed"]), "repeats_enough: план перестановок не из файла плана"
assert math.isclose(mcse_at_alpha, math.sqrt(alpha * (1.0 - alpha) / perm_repeats), rel_tol=1e-12), "repeats_enough: MCSE при α пересчитана неверно"
assert mcse_at_alpha <= 0.1 * alpha, "repeats_enough: число повторов слишком мало — MCSE велика относительно уровня"
assert math.isclose(p_min, 1.0 / (perm_repeats + 1.0), rel_tol=1e-12), "repeats_enough: минимальное p-value не 1/(R + 1)"
for hits_key, fpr_key, mcse_key in (("hits_naive_copy", "fpr_naive_copy", "mcse_naive_copy"), ("hits_agg_user", "fpr_agg_user", "mcse_agg_user"),
                                    ("hits_cr1", "fpr_cr1", "mcse_cr1"), ("hits_naive_natural", "fpr_naive_natural", "mcse_naive_natural")):
    hits_v, fpr_v, mcse_v = globals()[hits_key], globals()[fpr_key], globals()[mcse_key]
    assert 0 <= hits_v <= perm_repeats, f"repeats_enough: счётчик {hits_key} вне диапазона"
    assert math.isclose(fpr_v, hits_v / perm_repeats, rel_tol=1e-12), f"repeats_enough: доля {fpr_key} не совпадает со счётчиком"
    assert math.isclose(mcse_v, mcse_proportion(fpr_v, perm_repeats), rel_tol=1e-12), f"repeats_enough: MCSE {mcse_key} пересчитана неверно"
assert level_tol_mcse == LEVEL_TOL_MCSE == 3, "repeats_enough: допуск уровня не три MCSE"

# naive_inflates
assert fpr_naive_copy >= alpha + LEVEL_TOL_MCSE * mcse_naive_copy, "naive_inflates: наивный тест по сессиям не превысил уровень на три MCSE"
assert fpr_naive_copy > fpr_agg_user and fpr_naive_copy > fpr_cr1, "naive_inflates: наивная единица не хуже корректной — что-то не так с перестановками"
assert math.isclose(naive_inflation_pp, fpr_naive_copy - alpha, rel_tol=1e-12), "naive_inflates: превышение уровня не равно разности"
assert level_verdict_naive == "выше уровня", "naive_inflates: вердикт наивного теста не «выше уровня»"

# correct_hold
assert abs(fpr_agg_user - alpha) <= LEVEL_TOL_MCSE * mcse_agg_user, "correct_hold: агрегация к пользователю не держит уровень"
assert abs(fpr_cr1 - alpha) <= LEVEL_TOL_MCSE * mcse_cr1, "correct_hold: CR1 по кластерам не держит уровень"
assert level_verdict_agg == "держит уровень" and level_verdict_cr1 == "держит уровень", "correct_hold: вердикты корректных методов не «держит уровень»"

# direction_depends_on_metric
assert fpr_naive_natural <= alpha + LEVEL_TOL_MCSE * mcse_naive_natural, "direction_depends_on_metric: естественная метрика завышает уровень"
assert fpr_naive_natural < fpr_naive_copy, "direction_depends_on_metric: естественная метрика не ниже наивной копии конверсии"
assert level_verdict_natural in ("держит уровень", "ниже уровня (консервативен)"), "direction_depends_on_metric: вердикт по естественной метрике — «выше уровня»"
print("A1: ICC копии равен единице, страниц — около нуля; наивный тест по сессиям завышает уровень, "
      "агрегация и CR1 держат его; естественная сессионная метрика не завышает — единица анализа задаётся дизайном")
