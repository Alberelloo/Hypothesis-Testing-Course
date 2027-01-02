"""Машинные проверки шага L1 «Логи под последовательный анализ» — каркас p4-sequential, тип data-prep.

counts_consistent    — счётчики правил сходятся: было − дубли = после дубли; − двойные − расхождения = чисто; заказы сырые −
                        исключённые = заказы; таблица качества построена из тех же чисел.
users_match_key      — таблица «пользователь × группа» сходится с truth.json: пользователи, группы, строки.
orders_match_events  — каждый заказ связан с событием с признаком заказа, суммы и группы совпадают.
daily_grid_complete  — дневная сетка покрывает все дни плана; накопления к концу равны числам пользователей; день первого
                        визита и неделя — из дат плана.
"""
import math

KEY = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
COUNTS = KEY["counts"]

# counts_consistent
assert rows_raw - dup_rows == rows_after_dups and rows_after_dups - both_rows - mismatch_rows == rows_clean, \
    "counts_consistent: счётчики правил не сходятся"
assert n_orders_raw - orders_excluded == n_orders, "counts_consistent: заказы сырые − исключённые ≠ заказы"
assert rows_raw == COUNTS["rows_raw"] and dup_rows == COUNTS["dup_rows"] and rows_after_dups == COUNTS["rows_after_dups"] \
    and users_excluded == COUNTS["users_excluded"] and both_rows == COUNTS["both_rows"] and rows_clean == COUNTS["rows_clean"] \
    and mismatch_rows == COUNTS["mismatch_rows"] and n_orders_raw == COUNTS["n_orders"], \
    "counts_consistent: счётчики не совпадают с truth.json"
assert list(quality["строк до"]) == [rows_raw, rows_after_dups, rows_after_dups - both_rows, rows_clean] \
    and list(quality["удалено"])[:3] == [dup_rows, both_rows, mismatch_rows], "counts_consistent: таблица качества не из счётчиков"
assert int(quality.loc[3, "удалено"]) == int(sessions[["user_id", "session_id", "date", "group", "order", "revenue", "payment_error"]]
                                            .isna().any(axis=1).sum()) and missing_cells == 0, \
    "counts_consistent: пропуски в ключевых колонках не нуль или не из таблицы"

# users_match_key
assert n_users == len(users) == n_a + n_b and n_a == COUNTS["n_a"] and n_b == COUNTS["n_b"], \
    "users_match_key: пользователи и группы не совпадают с truth.json"
assert users["user_id"].is_unique and set(users["group"]) == {"A", "B"} and int(users["sessions"].sum()) == rows_clean, \
    "users_match_key: таблица не по одному пользователю, группы не A/B или число сессий ≠ чистых строк"
assert not set(sessions["user_id"]) & both_ids, "users_match_key: в чистых сессиях остались пользователи из обеих групп"

# orders_match_events
assert orders_link_problems == orders_without_event + sessions_without_order + revenue_mismatch + group_mismatch == 0, \
    "orders_match_events: не все заказы связаны с событиями"
assert n_orders == int(users["order"].sum()) and int(sessions["order"].sum()) == n_orders, \
    "orders_match_events: число заказов ≠ число пользователей с заказом ≠ число событий с заказом"

# daily_grid_complete
assert days_total == int(plan["days"]) and list(daily_grid["день"]) == list(range(1, days_total + 1)), \
    "daily_grid_complete: сетка не покрывает дни плана"
assert int(daily_grid["накоплено всего"].iloc[-1]) == n_users and int(daily_grid["накоплено A"].iloc[-1]) == n_a \
    and int(daily_grid["накоплено B"].iloc[-1]) == n_b, "daily_grid_complete: накопления к концу не равны пользователям"
assert daily_grid["вошло всего"].sum() == n_users and int(daily_grid["вошло всего"].min()) == day_entries_min \
    and int(daily_grid["вошло всего"].max()) == day_entries_max, "daily_grid_complete: входы по дням не из сетки"
assert abs(flow_ratio_max - day_entries_max / day_entries_mean) < 1e-9 and abs(first_week_share - entered[:7].sum() / n_users) < 1e-12, \
    "daily_grid_complete: отношение потока и доля первой недели не из сетки"
assert users["day"].min() == 1 and users["day"].max() == days_total and (users["week"] == (users["day"] - 1) // 7 + 1).all(), \
    "daily_grid_complete: день или неделя первого визита не из дат плана"
assert (pd.to_datetime(users["first_date"]) == start + pd.to_timedelta(users["day"] - 1, unit="D")).all(), \
    "daily_grid_complete: день входа не совпадает с датой первого визита и датой старта плана"

print("L1: счётчики правил и заказов сходятся с truth.json, таблица «пользователь × группа» полна, дневная сетка покрывает окно")
