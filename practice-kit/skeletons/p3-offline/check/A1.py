"""Машинные проверки шага A1 «Цена неверной единицы анализа: A/A на истории» — каркас p3-offline, тип шага validate.

repeats_enough               — число повторов и MCSE выбраны по требуемой точности; доли пересчитаны верно.
naive_unit_inflates          — наивный тест по сессиям для признаков, постоянных внутри единицы, выше уровня значимости
                                более чем на две MCSE.
correct_unit_holds_level     — тест по единице рандомизации держит уровень в пределах двух MCSE.
direction_depends_on_within_user — естественная сессионная метрика не завышает уровень так, как наивная склейка.
"""
# repeats_enough
assert aa_repeats == 2000, "repeats_enough: число повторов не то, что записано в плане A/A"
assert math.isclose(fpr_mcse, math.sqrt(alpha * (1.0 - alpha) / aa_repeats), abs_tol=1e-12), "repeats_enough: MCSE пересчитана неверно"
assert fpr_mcse <= 0.1 * alpha, "repeats_enough: число повторов слишком мало — MCSE больше десятой доли уровня"
counts_ok = True
for key in ("mobile_session", "mobile_user", "order_rep_session", "order_session", "order_user"):
    if hits[key] < 0 or hits[key] > aa_repeats:
        counts_ok = False
assert counts_ok, "repeats_enough: счётчики пересплита не сходятся"
assert math.isclose(fpr_mobile_session, hits["mobile_session"] / aa_repeats), "repeats_enough: доля мобильных по сессиям не совпадает со счётчиком"
assert math.isclose(fpr_mobile_user, hits["mobile_user"] / aa_repeats), "repeats_enough: доля мобильных по пользователям не совпадает со счётчиком"
assert math.isclose(fpr_order_rep_session, hits["order_rep_session"] / aa_repeats), "repeats_enough: доля склейки не совпадает со счётчиком"
assert math.isclose(fpr_order_session, hits["order_session"] / aa_repeats), "repeats_enough: естественная сессионная доля не совпадает со счётчиком"
assert math.isclose(fpr_order_user, hits["order_user"] / aa_repeats), "repeats_enough: доля заказов по пользователям не совпадает со счётчиком"

# naive_unit_inflates
tol = 2.0 * fpr_mcse
assert fpr_mobile_session >= alpha + tol, "naive_unit_inflates: наивный тест по сессиям для платформы не превысил уровень на две MCSE"
assert fpr_order_rep_session >= alpha + tol, "naive_unit_inflates: наивная склейка исхода пользователя на сессии не превысила уровень на две MCSE"
assert fpr_mobile_session > fpr_mobile_user and fpr_order_rep_session > fpr_order_user, "naive_unit_inflates: наивная единица не хуже корректной — что-то не так с пересплитом"

# correct_unit_holds_level
assert abs(fpr_mobile_user - alpha) <= tol, "correct_unit_holds_level: тест по пользователям для платформы не держит уровень в пределах двух MCSE"
assert abs(fpr_order_user - alpha) <= tol, "correct_unit_holds_level: тест по пользователям для заказа не держит уровень в пределах двух MCSE"

# direction_depends_on_within_user
assert fpr_order_session <= alpha + tol, "direction_depends_on_within_user: естественная сессионная метрика завышает уровень — направление не то"
assert fpr_order_session < fpr_order_rep_session, "direction_depends_on_within_user: естественная сессионная метрика не ниже наивной склейки"
assert fpr_mobile_session > fpr_order_session, "direction_depends_on_within_user: признак, постоянный внутри пользователя, не завышает уровень сильнее естественной сессионной метрики"
print("A1: наивный тест по сессиям для признаков, постоянных внутри пользователя, завышает уровень; тест по пользователям "
      "держит уровень; естественная сессионная метрика консервативна — единица анализа задаётся дизайном")
