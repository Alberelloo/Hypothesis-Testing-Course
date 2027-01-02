"""Эталон шага L1 «Данные: единица анализа — пользователь» — каркас p3-offline, тип data-prep.

Входы: назначения, журнал сессий, таблица заказов; окно и порог сплита — data/plan.json.
Артефакт: счётчики до и после каждого правила, таблица качества, таблица «пользователь × группа» (одна строка
на единицу анализа: заказ, ошибка оплаты, выручка, число сессий, платформа, день входа), недельная и дневная сетки.
Части `# %%` — ячейки teacher-ноутбука; проверки — check/L1.py (исполняются на сборке).
"""
import json
import math
from pathlib import Path

import pandas as pd

plan = json.loads(Path("data/plan.json").read_text(encoding="utf-8"))
start = pd.Timestamp(plan["start_date"])
DAYS_PER_WEEK = 7

# %% Чтение и счётчики до очистки

NUMBERS = (
    "rows_raw", "dup_rows", "rows_after_dups", "users_excluded", "both_rows", "rows_clean", "mismatch_rows",
    "n_orders", "orders_matched", "orders_excluded", "n_users", "n_a", "n_b", "weeks_total", "week_entries_min",
    "days_observed", "day_entries_min", "day_entries_max",
)

sessions_raw = pd.read_csv("data/sessions.csv")
assignments = pd.read_csv("data/assignments.csv")
orders = pd.read_csv("data/orders.csv")
rows_raw = publish("rows_raw", len(sessions_raw), "int")
display(sessions_raw.head())

# %% Правило 1 — точные дубли строк: повторная отправка события

sessions = sessions_raw.drop_duplicates().copy()
dup_rows = publish("dup_rows", rows_raw - len(sessions), "int")
rows_after_dups = publish("rows_after_dups", len(sessions), "int")

# %% Правило 2 — пользователь в обеих группах: назначение неоднозначно, единица исключается целиком

groups_per_user = assignments.groupby("user_id")["group"].nunique()
both_ids = set(groups_per_user[groups_per_user > 1].index)
users_excluded = publish("users_excluded", len(both_ids), "int")
both_rows = publish("both_rows", int(sessions["user_id"].isin(both_ids).sum()), "int")
sessions = sessions[~sessions["user_id"].isin(both_ids)].copy()
n_orders_raw = len(orders)
orders = orders[~orders["user_id"].isin(both_ids)].copy()
n_orders = publish("n_orders", len(orders), "int")
orders_excluded = publish("orders_excluded", n_orders_raw - n_orders, "int")

# %% Правило 3 — группа журнала против назначения; таблица качества

assign = assignments.drop_duplicates("user_id")[["user_id", "group"]].rename(columns={"group": "group_assign"})
checked = sessions.merge(assign, on="user_id", how="left")
assert checked["group_assign"].notna().all(), "в журнале есть пользователи без назначения"
mismatch_rows = publish("mismatch_rows", int((checked["group"] != checked["group_assign"]).sum()), "int")
sessions = checked.loc[checked["group"] == checked["group_assign"]].drop(columns="group_assign").copy()
rows_clean = publish("rows_clean", len(sessions), "int")

quality = pd.DataFrame([
    {"правило": "точные дубли строк — повторные отправки", "строк до": rows_raw, "удалено": dup_rows,
     "строк после": rows_after_dups},
    {"правило": "пользователь в обеих группах — исключается целиком", "строк до": rows_after_dups,
     "удалено": both_rows, "строк после": rows_after_dups - both_rows},
    {"правило": "группа журнала не совпадает с назначением", "строк до": rows_after_dups - both_rows,
     "удалено": mismatch_rows, "строк после": rows_clean},
])
display(quality)

# %% Таблица «пользователь × группа»: одна строка на единицу анализа

user_level = (sessions.groupby("user_id")
              .agg(order=("order", "max"), payment_error=("payment_error", "max"),
                   revenue=("revenue", "sum"), sessions=("session_id", "count"))
              .reset_index()
              .merge(assignments.drop_duplicates("user_id")[["user_id", "group", "assign_date", "platform"]],
                     on="user_id", how="inner"))
user_level["day"] = (pd.to_datetime(user_level["assign_date"]) - start).dt.days + 1
user_level["week"] = (user_level["day"] - 1) // DAYS_PER_WEEK + 1
order_session_ids = set(sessions.loc[sessions["order"] == 1, "session_id"])
orders_matched = publish("orders_matched", int(orders["session_id"].isin(order_session_ids).sum()), "int")
n_users = publish("n_users", len(user_level), "int")
n_a = publish("n_a", int((user_level["group"] == "A").sum()), "int")
n_b = publish("n_b", int((user_level["group"] == "B").sum()), "int")

by_group = user_level.groupby("group").agg(пользователей=("user_id", "count"), сессий=("sessions", "sum"),
                                           с_заказом=("order", "sum"), с_ошибкой_оплаты=("payment_error", "sum"),
                                           выручка=("revenue", "sum"))
display(user_level.head())
display(by_group)

# %% Недельная и дневная сетки входов: пилот шёл дольше плана?

weeks_total = publish("weeks_total", math.ceil(int(plan["days"]) / DAYS_PER_WEEK), "int")
weekly = (user_level.pivot_table(index="week", columns="group", values=["user_id", "order", "revenue"],
                                 aggfunc={"user_id": "count", "order": "sum", "revenue": "sum"})
          .fillna(0).astype(int).reindex(range(1, weeks_total + 1), fill_value=0))
weekly.columns = [f"{metric}_{group}" for metric, group in weekly.columns]
week_entries_min = publish("week_entries_min", int(weekly[["user_id_A", "user_id_B"]].sum(axis=1).min()), "int")
daily_entries = (user_level.groupby("day")["user_id"].count()
                 .reindex(range(1, int(plan["days"]) + 1), fill_value=0).rename("пользователей"))
days_observed = publish("days_observed", int((daily_entries > 0).sum()), "int")
day_entries_min = publish("day_entries_min", int(daily_entries.min()), "int")
day_entries_max = publish("day_entries_max", int(daily_entries.max()), "int")
display(weekly)
display(daily_entries.to_frame().T)
