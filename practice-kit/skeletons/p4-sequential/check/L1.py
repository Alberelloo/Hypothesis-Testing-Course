"""Машинные проверки шага L1 «Логи под последовательный анализ» — каркас p4-sequential, тип шага data-prep.

counts_consistent     — счётчики складываются; после очистки у каждого пользователя одна группа и нет копий строк.
orders_match_events   — каждый заказ ссылается на событие с заказом, суммы и группы совпадают.
srm_ok                — p-value SRM в целом не ниже порога плана.
diagnosis_complete    — разрезы покрывают всю таблицу; минимальный p-value по разрезам не ниже порога плана.
daily_grid_complete   — в сетке все дни окна, накопленные объёмы растут и в конце равны таблице пользователей.
"""
# counts_consistent
assert rows_raw == dup_rows + rows_after_dups, "counts_consistent: сырые строки не равны сумме дублей и строк после дублей"
assert rows_after_dups == rows_clean + both_rows, "counts_consistent: строки после дублей не равны сумме чистых и исключённых"
assert users_excluded == len(bad_users) and users_excluded > 0, "counts_consistent: пользователи в обеих группах не найдены"
assert both_rows >= 2 * users_excluded, "counts_consistent: исключённые пользователи уносят меньше строк, чем у них есть"
assert mismatch_rows == 0, "counts_consistent: группа события расходится с назначением — эффекты не считаются"
assert missing_cells == 0, "counts_consistent: в ключевых колонках есть пропуски"
assert len(events) == rows_clean and not events.duplicated().any(), "counts_consistent: в чистых событиях остались дубли"
assert not events.duplicated(["session_id", "group"]).any(), "counts_consistent: копия сессии в одной группе"
assert events.groupby("user_id")["group"].nunique().max() == 1, "counts_consistent: пользователь остался в двух группах"
assert not events["user_id"].isin(bad_users).any(), "counts_consistent: строки исключённого пользователя остались в событиях"
assert not orders["user_id"].isin(bad_users).any(), "counts_consistent: заказы исключённого пользователя остались в заказах"
assert len(users) == events["user_id"].nunique() == n_users == n_a + n_b, "counts_consistent: таблица пользователей не совпадает с событиями"
assert set(users["user_id"]) == set(events["user_id"]), "counts_consistent: состав пользователей отличается от событий"
assert int(users["order"].sum()) == int(events["order"].sum()), "counts_consistent: заказы в таблице пользователей не равны заказам в событиях"
assert math.isclose(users["revenue"].sum(), events["revenue"].sum()), "counts_consistent: выручка в таблице пользователей не равна выручке событий"

# orders_match_events
assert orders_without_event == 0, "orders_match_events: есть заказ без события"
assert sessions_without_order == 0, "orders_match_events: есть событие с заказом без строки заказа"
assert revenue_mismatch == 0 and group_mismatch == 0, "orders_match_events: сумма или группа заказа расходится с событием"

# srm_ok
assert 0.0 <= srm_pvalue <= 1.0, "srm_ok: p-value вне [0, 1]"
assert srm_pvalue >= plan["srm_threshold"], "srm_ok: SRM против сплита плана — данные нельзя использовать до локализации причины"
assert abs(share_b_hat - n_b / (n_a + n_b)) < 1e-12, "srm_ok: доля группы B не соответствует таблице пользователей"

# diagnosis_complete
assert srm_segments == len(diagnosis) == 2 + users["platform"].nunique() + users["week"].nunique(), \
    "diagnosis_complete: в таблице диагноза не все разрезы"
assert diagnosis["p-value SRM"].between(0.0, 1.0).all(), "diagnosis_complete: p-value по разрезу вне [0, 1]"
for label in ("платформа", "неделя первого визита"):
    part = diagnosis[diagnosis["разрез"] == label]
    assert int(part["A"].sum()) == n_a and int(part["B"].sum()) == n_b, f"diagnosis_complete: разрез «{label}» не покрывает таблицу"
assert int(diagnosis.loc[diagnosis["разрез"] == "популяция: все назначенные", "A"].iloc[0]) \
    + int(diagnosis.loc[diagnosis["разрез"] == "популяция: все назначенные", "B"].iloc[0]) == n_users + users_excluded, \
    "diagnosis_complete: назначенные пользователи не равны вошедшим в анализ плюс исключённые"
assert srm_min_pvalue >= plan["srm_threshold"], "diagnosis_complete: SRM сработал в разрезе — локализуйте поломку"

# daily_grid_complete
assert days_total == len(daily_grid) == len(grid_days), "daily_grid_complete: в сетке не все дни окна"
assert list(daily_grid["день"]) == list(range(1, days_total + 1)), "daily_grid_complete: дни окна идут не подряд"
assert users["day"].between(1, days_total).all(), "daily_grid_complete: день первого визита вышел за окно"
assert (np.diff(daily_grid["накоплено A"]) >= 0).all() and (np.diff(daily_grid["накоплено B"]) >= 0).all(), \
    "daily_grid_complete: накопленный объём убывает"
assert int(daily_grid["накоплено A"].iloc[-1]) == n_a and int(daily_grid["накоплено B"].iloc[-1]) == n_b, \
    "daily_grid_complete: накопленный объём в конце не равен таблице пользователей"
assert int(daily_grid["вошло A"].sum()) == n_a and int(daily_grid["вошло B"].sum()) == n_b, \
    "daily_grid_complete: вошедшие за окно не равны таблице пользователей"
assert day_entries_min > 0, "daily_grid_complete: есть день без пользователей"
print("L1: счётчики складываются, заказы сверены с событиями, SRM в целом и по разрезам не ниже порога, дневная сетка полная")
