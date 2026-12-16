"""Машинные проверки шага L1 «Отбор единиц, таблица „пользователь × группа“ и недельная сетка» — каркас p3-offline.

counts_consistent      — счётчики складываются; после очистки у каждого пользователя одна группа и нет дублей строк.
orders_match_events    — каждый заказ ссылается на событие с заказом, суммы и группы совпадают.
srm_ok                 — p-value SRM в целом не ниже порога плана; доля группы B честная.
diagnosis_complete     — разрезы покрывают всю таблицу; минимальный p-value по разрезам не ниже порога плана.
weekly_grid_complete   — в недельной и дневной сетках все недели и дни окна; суммы равны таблице единиц.
selected_units_complete — у каждой отобранной единицы одна группа, наблюдения внутри окна и хотя бы одна сессия.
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
assert int(users["order"].sum()) == int(events["order"].sum()) == len(orders), "counts_consistent: заказы в таблице пользователей не равны событиям и заказам"
assert math.isclose(users["revenue"].sum(), events["revenue"].sum()), "counts_consistent: выручка таблицы пользователей не равна выручке событий"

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
for label in ("платформа", "неделя входа"):
    part = diagnosis[diagnosis["разрез"] == label]
    assert int(part["A"].sum()) == n_a and int(part["B"].sum()) == n_b, f"diagnosis_complete: разрез «{label}» не покрывает таблицу"
assert int(diagnosis.loc[diagnosis["разрез"] == "популяция: все назначенные", "A"].iloc[0]) \
    + int(diagnosis.loc[diagnosis["разрез"] == "популяция: все назначенные", "B"].iloc[0]) == n_users + users_excluded, \
    "diagnosis_complete: назначенные пользователи не равны вошедшим в анализ плюс исключённые"
assert srm_min_pvalue >= plan["srm_threshold"], "diagnosis_complete: SRM сработал в разрезе — локализуйте поломку"

# weekly_grid_complete
assert weeks_total == math.ceil(days_total / 7) == len(weekly_grid), "weekly_grid_complete: недель в сетке не столько, сколько в окне"
assert list(weekly_grid["неделя"]) == list(range(1, weeks_total + 1)), "weekly_grid_complete: недели идут не подряд"
assert (weekly_grid["пользователи A"] > 0).all() and (weekly_grid["пользователи B"] > 0).all(), "weekly_grid_complete: в неделе нет обеих групп"
assert int(weekly_grid["пользователи A"].sum()) == n_a and int(weekly_grid["пользователи B"].sum()) == n_b, "weekly_grid_complete: пользователи по неделям не равны таблице единиц"
assert int(weekly_grid["заказы A"].sum() + weekly_grid["заказы B"].sum()) == int(users["order"].sum()), "weekly_grid_complete: заказы по неделям не равны таблице единиц"
assert int(weekly_grid["выручка A"].sum() + weekly_grid["выручка B"].sum()) == int(users["revenue"].sum()), "weekly_grid_complete: выручка по неделям не равна таблице единиц"
assert week_entries_min > 0, "weekly_grid_complete: есть неделя без единиц"
assert days_total == len(daily_grid) and list(daily_grid["день"]) == list(range(1, days_total + 1)), "weekly_grid_complete: дни окна идут не подряд"
assert int(daily_grid["вошло"].sum()) == n_users, "weekly_grid_complete: вошедшие за окно не равны таблице единиц"
assert days_observed == int((daily_grid["вошло"] > 0).sum()) == days_total, "weekly_grid_complete: есть день без единиц"
assert day_entries_min == int(daily_grid["вошло"].min()) and day_entries_max == int(daily_grid["вошло"].max()), "weekly_grid_complete: крайние входы дня не совпадают с сеткой"
assert users["week"].between(1, weeks_total).all(), "weekly_grid_complete: неделя входа вышла за окно"

# selected_units_complete
assert len(selected) == n_users == n_a + n_b, "selected_units_complete: отобраны не все единицы"
assert set(selected["user_id"]) == set(users["user_id"]), "selected_units_complete: состав отобранных единиц не совпадает с таблицей"
assert selected["day"].between(1, days_total).all() and selected["last_day"].between(1, days_total).all(), "selected_units_complete: наблюдения единицы вышли за окно"
assert (selected["last_day"] >= selected["day"]).all(), "selected_units_complete: последний день раньше первого"
assert (selected["sessions"] > 0).all(), "selected_units_complete: у отобранной единицы нет сессий"
assert set(selected["group"]) == {"A", "B"}, "selected_units_complete: в группах не A и B"
print("L1: счётчики складываются, заказы сверены с событиями, SRM в целом и по разрезам не ниже порога, "
      "недельная и дневная сетки полные, отобранные единицы целые")
