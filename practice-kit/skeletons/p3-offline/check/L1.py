"""Машинные проверки шага L1 «Данные: единица анализа — пользователь» — каркас p3-offline, тип data-prep.

counts_consistent — счётчики правил, групп и заказов совпадают с ключом и сходятся арифметически.
one_row_per_user  — в таблице «пользователь × группа» одна строка на пользователя, группа одна, день и неделя входа
                    в окне плана, флаги — нули и единицы.
orders_match_log  — каждый заказ — сессия с order = 1 в очищенном журнале; заказы исключённых пользователей учтены.
grids_complete    — недельная и дневная сетки покрывают окно плана; числа недель и дней — из плана.
"""
import json
import math
from pathlib import Path

KEY = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
OBS = KEY["observed"]
CNT = KEY["counts"]

# counts_consistent
assert rows_raw == CNT["rows_raw"] and dup_rows == CNT["dup_rows"] and rows_after_dups == CNT["rows_after_dups"], \
    "counts_consistent: счётчики строк до и после дедупликации не совпадают с ключом"
assert rows_raw - dup_rows == rows_after_dups, "counts_consistent: строки после дедупликации не «до минус удалено»"
assert users_excluded == CNT["users_excluded"] and both_rows == CNT["both_rows"] and rows_clean == CNT["rows_clean"], \
    "counts_consistent: исключённые пользователи, их строки и чистые строки не совпадают с ключом"
assert mismatch_rows == CNT["mismatch_rows"] and rows_after_dups - both_rows - mismatch_rows == rows_clean, \
    "counts_consistent: чистые строки не «после дедупликации минус обе группы минус расхождения»"
assert n_a == OBS["n_a"] == CNT["n_a"] and n_b == OBS["n_b"] == CNT["n_b"], "counts_consistent: счётчики групп не из ключа"
assert n_users == n_a + n_b and n_orders + orders_excluded == CNT["n_orders"], \
    "counts_consistent: пользователи не A + B или заказы с исключёнными не сходятся с ключом"
assert list(quality["строк после"]) == [rows_after_dups, rows_after_dups - both_rows, rows_clean] \
    and list(quality["удалено"]) == [dup_rows, both_rows, mismatch_rows], "counts_consistent: таблица качества не из счётчиков"

# one_row_per_user
assert user_level["user_id"].is_unique and len(user_level) == n_users, "one_row_per_user: строка не одна на пользователя"
assert set(user_level["group"]) == {"A", "B"}, "one_row_per_user: группы не A и B"
assert user_level["day"].between(1, int(plan["days"])).all(), "one_row_per_user: день входа вне окна плана"
assert ((user_level["day"] - 1) // DAYS_PER_WEEK + 1 == user_level["week"]).all(), "one_row_per_user: неделя не из дня"
assert set(user_level["order"]) <= {0, 1} and set(user_level["payment_error"]) <= {0, 1}, "one_row_per_user: флаги не 0/1"
assert user_level["sessions"].sum() == rows_clean, "one_row_per_user: сессии в таблице не равны чистым строкам журнала"

# orders_match_log
assert orders_matched == n_orders == int(user_level["order"].sum()), \
    "orders_match_log: заказы не совпадают с сессиями заказа и с таблицей пользователей"
assert orders_excluded == CNT["n_orders"] - n_orders, "orders_match_log: заказы исключённых пользователей не учтены"

# grids_complete
assert weeks_total == math.ceil(int(plan["days"]) / DAYS_PER_WEEK) and days_observed == int(plan["days"]), \
    "grids_complete: число недель или наблюдённых дней не из окна плана"
assert list(weekly.index) == list(range(1, weeks_total + 1)), "grids_complete: недельная сетка не покрывает окно"
assert int(weekly["user_id_A"].sum() + weekly["user_id_B"].sum()) == n_users, "grids_complete: недельная сетка теряет пользователей"
assert int(weekly["order_A"].sum() + weekly["order_B"].sum()) == n_orders, "grids_complete: недельная сетка теряет заказы"
assert week_entries_min == int(weekly[["user_id_A", "user_id_B"]].sum(axis=1).min()), "grids_complete: минимум недели не из сетки"
assert list(daily_entries.index) == list(range(1, int(plan["days"]) + 1)) and int(daily_entries.sum()) == n_users, \
    "grids_complete: дневная сетка не покрывает окно или теряет пользователей"
assert day_entries_min == int(daily_entries.min()) and day_entries_max == int(daily_entries.max()), \
    "grids_complete: минимум и максимум дня не из сетки"

print("L1: счётчики правил сходятся с ключом, таблица «пользователь × группа» — одна строка на единицу анализа, "
      "заказы сверены с журналом, недельная и дневная сетки покрывают окно плана")
