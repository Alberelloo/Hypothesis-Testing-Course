"""Машинные проверки шага L1 «Данные: чистим журнал событий» — каркас p2-checkout, тип data-prep.

counts_consistent — счётчики журнала сходятся до и после каждого правила и с ключом; население = A + B.
one_row_per_user  — в таблице пользователя один пользователь — одна строка; дублей и «двойных» не осталось;
                    группа — из назначения; признаки бинарны.
orders_match_log  — заказы таблицы заказов либо находят свою сессию с заказом, либо принадлежат исключённым
                    пользователям; выручка заказа совпадает с журналом; одна сессия — не более одного заказа.
"""
KEY = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
COUNTS = KEY["counts"]

# counts_consistent
assert rows_raw == len(sessions_raw) == COUNTS["rows_raw"], "counts_consistent: строки до очистки не совпадают с ключом"
assert dup_rows == rows_raw - len(sessions_raw.drop_duplicates()) == COUNTS["dup_rows"], \
    "counts_consistent: дубли не совпадают с ключом"
assert rows_after_dups == rows_raw - dup_rows == COUNTS["rows_after_dups"], "counts_consistent: строки после дублей не сходятся"
assert users_excluded == len(both_ids) == COUNTS["users_excluded"], "counts_consistent: исключённые пользователи не совпадают с ключом"
assert both_rows == COUNTS["both_rows"], "counts_consistent: строки «двойных» пользователей не совпадают с ключом"
assert mismatch_rows == COUNTS["mismatch_rows"], "counts_consistent: расхождения группы с назначением не совпадают с ключом"
assert rows_clean == rows_after_dups - both_rows - mismatch_rows == len(sessions) == COUNTS["rows_clean"], \
    "counts_consistent: очищенный журнал не сходится по счётчикам"
assert n_users == n_a + n_b == len(user_level) and (n_a, n_b) == (COUNTS["n_a"], COUNTS["n_b"]), \
    "counts_consistent: население не равно сумме групп или не совпадает с ключом"
assert n_orders == COUNTS["n_orders"] and orders_matched + orders_excluded == n_orders, \
    "counts_consistent: заказы не распадаются на найденные в журнале и исключённые"
assert list(quality["строк после"]) == [rows_after_dups, rows_after_dups - both_rows, rows_clean], \
    "counts_consistent: таблица качества не по счётчикам"

# one_row_per_user
assert user_level["user_id"].is_unique and not sessions.duplicated().any(), \
    "one_row_per_user: в таблице пользователя или журнале остались дубли"
assert not user_level["user_id"].isin(both_ids).any(), "one_row_per_user: исключённый пользователь остался в населении"
assert set(user_level["group"]) <= {"A", "B"}, "one_row_per_user: группа вне A/B"
assert not sessions["user_id"].isin(both_ids).any(), "one_row_per_user: строки исключённых пользователей остались в журнале"
merged = user_level.merge(assign, on="user_id", how="left")
assert (merged["group"] == merged["group_assign"]).all(), "one_row_per_user: группа пользователя не из назначения"
assert set(user_level["order"]) <= {0, 1} and set(user_level["payment_error"]) <= {0, 1}, \
    "one_row_per_user: признаки не бинарны"
assert int(user_level["order"].sum()) == int(sessions.loc[sessions.groupby("user_id")["order"].transform("max") == 1].groupby("user_id")["order"].max().sum()), \
    "one_row_per_user: покупатели не равны пользователям с сессией заказа"

# orders_match_log
order_rows = sessions.loc[sessions["order"] == 1]
assert not order_rows["session_id"].duplicated().any(), "orders_match_log: сессия с заказом не уникальна в журнале"
assert orders_matched == int(orders["session_id"].isin(order_rows["session_id"]).sum()) == len(order_rows), \
    "orders_match_log: заказы, нашедшие сессию, не равны сессиям с заказом"
assert orders_excluded == int(orders["user_id"].isin(both_ids).sum()), "orders_match_log: исключённые заказы не принадлежат исключённым"
assert not orders.loc[~orders["session_id"].isin(order_rows["session_id"]), "user_id"].isin(user_level["user_id"]).any(), \
    "orders_match_log: заказ без сессии принадлежит пользователю населения"
rev_sessions = order_rows.groupby("session_id")["revenue"].sum()
rev_orders = orders[orders["session_id"].isin(order_rows["session_id"])].groupby("session_id")["revenue"].sum()
assert (rev_sessions.sort_index() == rev_orders.sort_index()).all(), "orders_match_log: выручка заказа не совпадает с журналом"
assert int(((sessions["revenue"] > 0) != (sessions["order"] == 1)).sum()) == 0, \
    "orders_match_log: выручка есть без заказа или заказ без выручки"
user_revenue = sessions.groupby("user_id")["revenue"].sum()
assert all(abs(user_revenue[uid] - rev) < 1e-9 for uid, rev in user_level.set_index("user_id")["revenue"].items()), \
    "orders_match_log: выручка пользователя не сумма по его сессиям"

print("L1: счётчики сходятся с ключом, один пользователь — одна строка с группой из назначения, "
      "заказы сверены с журналом; сплит — на шаге A1")
