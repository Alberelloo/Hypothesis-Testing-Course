"""Эталон шага L1 «Логи под последовательный анализ: единица, чистота, дневная сетка» — каркас p4-sequential, тип data-prep.

Входы: назначения, журнал сессий, таблица заказов; окно и сплит — data/plan.json.
Артефакт: таблица качества (счётчики до и после каждого правила), сверка заказов с событиями, таблица
«пользователь × группа» с днём первого визита (единица последовательного анализа), дневная сетка входов.
Части `# %%` — ячейки teacher-ноутбука; проверки — check/L1.py (исполняются на сборке).
"""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

plan = json.loads(Path("data/plan.json").read_text(encoding="utf-8"))
start = pd.Timestamp(plan["start_date"])
DAYS_PER_WEEK = 7

# %% Чтение журналов и счётчики до очистки

NUMBERS = (
    "rows_raw", "dup_rows", "rows_after_dups", "users_excluded", "both_rows", "rows_clean", "mismatch_rows",
    "missing_cells", "n_orders_raw", "n_orders", "orders_excluded", "orders_without_event", "sessions_without_order",
    "revenue_mismatch", "group_mismatch", "orders_link_problems", "n_users", "n_a", "n_b", "days_total",
    "day_entries_mean", "day_entries_min", "day_entries_max", "flow_ratio_max", "first_week_share",
)

sessions_raw = pd.read_csv("data/sessions.csv")
assignments = pd.read_csv("data/assignments.csv")
orders = pd.read_csv("data/orders.csv")
days_total = publish("days_total", int(plan["days"]), "int")
rows_raw = publish("rows_raw", len(sessions_raw), "int")
display(sessions_raw.head())

# %% Правило 1 — точные дубли строк: повторная отправка события, новых наблюдений не несёт

sessions = sessions_raw.drop_duplicates().copy()
dup_rows = publish("dup_rows", rows_raw - len(sessions), "int")
rows_after_dups = publish("rows_after_dups", len(sessions), "int")

# %% Правило 2 — пользователь в обеих группах: назначение неоднозначно, единица исключается целиком и симметрично

groups_per_user = assignments.groupby("user_id")["group"].nunique()
both_ids = set(groups_per_user[groups_per_user > 1].index)
users_excluded = publish("users_excluded", len(both_ids), "int")
both_rows = publish("both_rows", int(sessions["user_id"].isin(both_ids).sum()), "int")
sessions = sessions[~sessions["user_id"].isin(both_ids)].copy()
n_orders_raw = publish("n_orders_raw", len(orders), "int")
orders = orders[~orders["user_id"].isin(both_ids)].copy()
n_orders = publish("n_orders", len(orders), "int")
orders_excluded = publish("orders_excluded", n_orders_raw - n_orders, "int")

# %% Правило 3 — группа журнала против назначения, пропуски; таблица качества

assign = assignments.drop_duplicates("user_id")[["user_id", "group"]].rename(columns={"group": "group_assign"})
checked = sessions.merge(assign, on="user_id", how="left")
assert checked["group_assign"].notna().all(), "в журнале есть пользователи без назначения"
mismatch_rows = publish("mismatch_rows", int((checked["group"] != checked["group_assign"]).sum()), "int")
sessions = checked.loc[checked["group"] == checked["group_assign"]].drop(columns="group_assign").copy()
rows_clean = publish("rows_clean", len(sessions), "int")
key_columns = ["user_id", "session_id", "date", "group", "order", "revenue", "payment_error"]
missing_cells = publish("missing_cells", int(sessions[key_columns].isna().sum().sum()), "int")

quality = pd.DataFrame([
    {"правило": "точные дубли строк — повторные отправки", "строк до": rows_raw, "удалено": dup_rows,
     "строк после": rows_after_dups},
    {"правило": "пользователь в обеих группах — исключается целиком", "строк до": rows_after_dups,
     "удалено": both_rows, "строк после": rows_after_dups - both_rows},
    {"правило": "группа журнала не совпадает с назначением", "строк до": rows_after_dups - both_rows,
     "удалено": mismatch_rows, "строк после": rows_clean},
    {"правило": "пропуски в ключевых колонках — строк затронуто", "строк до": rows_clean,
     "удалено": int(sessions[key_columns].isna().any(axis=1).sum()), "строк после": rows_clean},
])
display(quality)

# %% Сверка заказов с событиями: у каждого заказа — событие с признаком заказа, сумма и группа совпадают

ordered = sessions[sessions["order"] == 1].set_index("session_id")
linked = orders["session_id"].isin(ordered.index)
linked_orders = orders[linked]
session_rows = ordered.loc[linked_orders["session_id"]]
orders_without_event = publish("orders_without_event", int((~linked).sum()), "int")
sessions_without_order = publish("sessions_without_order", int(len(ordered) - len(linked_orders)), "int")
revenue_mismatch = publish("revenue_mismatch",
                           int((linked_orders["revenue"].to_numpy() != session_rows["revenue"].to_numpy()).sum()), "int")
group_mismatch = publish("group_mismatch",
                         int((linked_orders["group"].to_numpy() != session_rows["group"].to_numpy()).sum()), "int")
orders_link_problems = publish("orders_link_problems",
                               orders_without_event + sessions_without_order + revenue_mismatch + group_mismatch, "int")
link_table = pd.DataFrame([
    {"проверка": "заказ без события с признаком заказа", "расхождений": orders_without_event},
    {"проверка": "событие с заказом без строки в таблице заказов", "расхождений": sessions_without_order},
    {"проверка": "сумма заказа ≠ сумма события", "расхождений": revenue_mismatch},
    {"проверка": "группа заказа ≠ группа события", "расхождений": group_mismatch},
])
display(link_table)

# %% Таблица «пользователь × группа» с днём первого визита и дневная сетка входов

users = (sessions.groupby("user_id", as_index=False)
         .agg(group=("group", "first"), first_date=("date", "min"), sessions=("session_id", "count"),
              order=("order", "max"), revenue=("revenue", "sum"), payment_error=("payment_error", "max")))
users["platform"] = (assignments.drop_duplicates("user_id").set_index("user_id")
                     .loc[users["user_id"], "platform"].to_numpy())
first_day = (pd.to_datetime(users["first_date"]) - start).dt.days
users["day"] = (first_day + 1).astype(int)
users["week"] = first_day // DAYS_PER_WEEK + 1
n_users = publish("n_users", len(users), "int")
n_a = publish("n_a", int((users["group"] == "A").sum()), "int")
n_b = publish("n_b", int((users["group"] == "B").sum()), "int")
display(users.head())

# Дневная сетка: вошло в день (по дню первого визита) и накоплено к концу дня — по группам
grid_days = np.arange(1, days_total + 1)
by_day = users.groupby("day")["group"].value_counts().unstack(fill_value=0).reindex(grid_days, fill_value=0)
entered_a, entered_b = by_day["A"].to_numpy(dtype=int), by_day["B"].to_numpy(dtype=int)
entered = entered_a + entered_b
daily_grid = pd.DataFrame({"день": grid_days, "вошло A": entered_a, "вошло B": entered_b,
                           "вошло всего": entered, "накоплено A": np.cumsum(entered_a),
                           "накоплено B": np.cumsum(entered_b)})
daily_grid["накоплено всего"] = daily_grid["накоплено A"] + daily_grid["накоплено B"]
day_entries_mean = publish("day_entries_mean", float(entered.mean()), "f0")
day_entries_min = publish("day_entries_min", int(entered.min()), "int")
day_entries_max = publish("day_entries_max", int(entered.max()), "int")
flow_ratio_max = publish("flow_ratio_max", float(entered.max() / entered.mean()), "f3")
first_week_share = publish("first_week_share", float(entered[:DAYS_PER_WEEK].sum() / entered.sum()), "f3")
display(daily_grid)
