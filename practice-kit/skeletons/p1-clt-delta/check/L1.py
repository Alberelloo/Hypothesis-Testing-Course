"""Машинные проверки шага L1 «Два уровня данных: журнал сессий и пользователь» — каркас p1-clt-delta,
тип шага data-prep.

counts_consistent      — счётчики до и после очистки сходятся; пользователи = A + B; заказы = числу заказов журнала.
one_row_per_user       — в очищенном журнале нет дублей, одна строка назначения на пользователя, строки пользователей уникальны.
orders_match_sessions  — заказы сходятся с журналом по числу, сумме, группе, пользователю и дате.
srm_ok                 — p-value SRM не ниже порога плана; расхождений группы с назначением нет.
"""
# counts_consistent
assert rows_raw == len(sessions_raw), "counts_consistent: число строк до очистки не совпадает с журналом"
assert rows_raw - dup_rows == rows_after_dups, "counts_consistent: дубли не сходятся с числом строк после удаления"
both_after_dedup = int(sessions_dedup[sessions_dedup["user_id"].isin(bad_users)].shape[0])
assert rows_after_dups - rows_clean == both_after_dedup, "counts_consistent: исключение двойных групп не сходится по строкам"
assert n_users == n_a + n_b == len(users), "counts_consistent: пользователи не равны сумме групп"
assert n_orders == len(orders) == int(sessions["order"].sum()), "counts_consistent: заказы не сходятся с журналом"
assert abs(share_b_hat - n_b / (n_a + n_b)) < 1e-12, "counts_consistent: доля B не равна счётчикам групп"
assert abs(sessions_per_user_mean - float(users["sessions"].mean())) < 1e-12, "counts_consistent: сессий на пользователя не сходится"

# one_row_per_user
assert not sessions.duplicated().any(), "one_row_per_user: в очищенном журнале остались точные дубли"
assert sessions["session_id"].is_unique, "one_row_per_user: идентификатор сессии повторяется"
assert assignments["user_id"].is_unique and users["user_id"].is_unique, "one_row_per_user: пользователь не уникален"
assert set(assignments["user_id"]) == set(users["user_id"]), "one_row_per_user: пользователи не совпадают с назначениями"
assert len(users) == sessions["user_id"].nunique(), "one_row_per_user: число пользователей не равно числу в журнале"
assert not sessions["user_id"].isin(bad_users).any() and not orders["user_id"].isin(bad_users).any(), \
    "one_row_per_user: пользователь из обеих групп остался в данных"

# orders_match_sessions
ordered = sessions[sessions["order"] == 1]
assert len(ordered) == n_orders, "orders_match_sessions: число заказов не равно числу сессий с заказом"
assert set(ordered["session_id"]) == set(orders["session_id"]), "orders_match_sessions: заказы и сессии не совпадают по id"
joined = orders.merge(
    ordered[["session_id", "user_id", "date", "group", "revenue"]],
    on="session_id", how="left", suffixes=("_order", "_session"), validate="one_to_one")
assert len(joined) == len(orders), "orders_match_sessions: заказ не сходится с сессией по id"
for column in ("user_id", "date", "group", "revenue"):
    assert (joined[f"{column}_order"] == joined[f"{column}_session"]).all(), \
        f"orders_match_sessions: расхождение поля {column}"
assert float(orders["revenue"].sum()) == float(sessions["revenue"].sum()), "orders_match_sessions: сумма выручки не сходится"
assert mismatch_rows == 0, "orders_match_sessions: группа события расходится с назначением"

# srm_ok
assert srm_pvalue >= float(plan["srm_threshold"]), "srm_ok: p-value SRM ниже порога плана — оценки не считаются"
assert set(users["group"]) <= {"A", "B"}, "srm_ok: в данных группа вне A/B"

print("L1: счётчики, уникальность, сходимость заказов и SRM проверены")
