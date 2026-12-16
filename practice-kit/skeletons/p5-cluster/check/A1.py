"""Машинные проверки шага A1 «Наивный анализ и его цена: перестановки на уровне кластеров» — каркас p5-cluster.

repeats_enough                — число повторов и MCSE выбраны по требуемой точности; доли пересчитаны верно.
naive_inflates                — наивный тест по сессиям на сессионной копии конверсии выше уровня значимости более
                                чем на две MCSE.
correct_hold                  — агрегация к пользователю и CR1 держат уровень в пределах двух MCSE.
direction_depends_on_metric   — наивный тест по естественной доле сессий с заказом не завышает уровень так, как
                                наивный тест по копии конверсии.
"""
# repeats_enough
assert placebo_repeats == 1000, "repeats_enough: число повторов не то, что записано в плане перестановок"
assert placebo_seed == 2026, "repeats_enough: сид перестановок не зафиксирован"
assert math.isclose(placebo_mcse, math.sqrt(alpha * (1.0 - alpha) / placebo_repeats), abs_tol=1e-12), \
    "repeats_enough: MCSE плана пересчитана неверно"
assert placebo_mcse <= 0.15 * alpha, "repeats_enough: число повторов слишком мало — MCSE велика относительно уровня"
for key in ("naive_copy", "agg_user", "cr1", "naive_natural"):
    assert 0 <= hits[key] <= placebo_repeats, f"repeats_enough: счётчик {key} вне диапазона"
assert math.isclose(fpr_naive_copy, hits["naive_copy"] / placebo_repeats, abs_tol=1e-15), \
    "repeats_enough: доля наивного теста не совпадает со счётчиком"
assert math.isclose(fpr_agg_user, hits["agg_user"] / placebo_repeats, abs_tol=1e-15), \
    "repeats_enough: доля агрегации не совпадает со счётчиком"
assert math.isclose(fpr_cr1, float(hits["cr1"]) / placebo_repeats, abs_tol=1e-15), \
    "repeats_enough: доля CR1 не совпадает со счётчиком"
assert math.isclose(fpr_naive_natural, hits["naive_natural"] / placebo_repeats, abs_tol=1e-15), \
    "repeats_enough: доля естественной сессионной метрики не совпадает со счётчиком"
for rate, mcse in ((fpr_naive_copy, mcse_naive_copy), (fpr_agg_user, mcse_agg_user),
                   (fpr_cr1, mcse_cr1), (fpr_naive_natural, mcse_naive_natural)):
    assert math.isclose(mcse, math.sqrt(rate * (1.0 - rate) / placebo_repeats), abs_tol=1e-4), \
        "repeats_enough: MCSE доли пересчитана неверно"

# naive_inflates
assert fpr_naive_copy >= alpha + 2.0 * mcse_naive_copy, \
    "naive_inflates: наивный тест по сессиям на сессионной копии не превысил уровень на две MCSE"
assert fpr_naive_copy > fpr_agg_user and fpr_naive_copy > fpr_cr1, \
    "naive_inflates: наивная единица не хуже корректной — что-то не так с перестановками"

# correct_hold
assert abs(fpr_agg_user - alpha) <= 2.0 * mcse_agg_user, \
    "correct_hold: агрегация к пользователю не держит уровень в пределах двух MCSE"
assert abs(fpr_cr1 - alpha) <= 2.0 * mcse_cr1, \
    "correct_hold: CR1 по пользователям не держит уровень в пределах двух MCSE"

# direction_depends_on_metric
assert fpr_naive_natural <= alpha + 2.0 * mcse_naive_natural, \
    "direction_depends_on_metric: естественная сессионная метрика завышает уровень — направление не то"
assert fpr_naive_natural < fpr_naive_copy, \
    "direction_depends_on_metric: естественная сессионная метрика не ниже наивной копии конверсии"
print("A1: наивный тест по сессиям на сессионной копии завышает уровень; агрегация к пользователю и CR1 держат "
      "уровень; естественная сессионная метрика не завышает его так — единица анализа задаётся дизайном")
