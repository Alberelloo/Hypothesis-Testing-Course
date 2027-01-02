"""Эталон шага L1 «Данные: чистим журнал событий» — каркас p2-checkout, тип data-prep.

Входы: назначения, журнал событий, таблица заказов.
Артефакт: счётчики до и после каждого правила, таблица качества, таблица «пользователь × группа × заказ ×
ошибка оплаты × выручка», сверка с таблицей заказов.
Части `# %%` — ячейки teacher-ноутбука; проверки — check/L1.py (исполняются на сборке).
"""
import pandas as pd

# %% Чтение и счётчики до очистки

NUMBERS = (
    "rows_raw", "dup_rows", "rows_after_dups", "users_excluded", "both_rows", "rows_clean", "mismatch_rows",
    "n_orders", "orders_matched", "orders_excluded", "n_users", "n_a", "n_b",
)

sessions_raw = pd.read_csv("data/sessions.csv")
assignments = pd.read_csv("data/assignments.csv")
orders = pd.read_csv("data/orders.csv")
rows_raw = publish("rows_raw", len(sessions_raw), "int")

# %% Правило 1 — точные дубли строк: повторная отправка

sessions = sessions_raw.drop_duplicates().copy()
dup_rows = publish("dup_rows", rows_raw - len(sessions), "int")
rows_after_dups = publish("rows_after_dups", len(sessions), "int")

# %% Правило 2 — пользователь в обеих группах: исключается целиком

groups_per_user = sessions.groupby("user_id")["group"].nunique()
both_ids = set(groups_per_user[groups_per_user > 1].index)
users_excluded = publish("users_excluded", len(both_ids), "int")
both_rows = publish("both_rows", int(sessions["user_id"].isin(both_ids).sum()), "int")
sessions = sessions[~sessions["user_id"].isin(both_ids)].copy()

# %% Правило 3 — группа журнала против назначения; таблица качества

assign = assignments[["user_id", "group"]].rename(columns={"group": "group_assign"}).drop_duplicates("user_id")
checked = sessions.merge(assign, on="user_id", how="left")
assert checked["group_assign"].notna().all(), "в журнале есть пользователи без назначения"
mismatch = checked["group"] != checked["group_assign"]
mismatch_rows = publish("mismatch_rows", int(mismatch.sum()), "int")
sessions = sessions.loc[~mismatch.to_numpy()].copy()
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

# %% Таблица «пользователь × группа» и сверка с заказами

user_level = (sessions.groupby(["user_id", "group"])
              .agg(order=("order", "max"), payment_error=("payment_error", "max"),
                   revenue=("revenue", "sum"), sessions=("session_id", "count"))
              .reset_index())
order_session_ids = set(sessions.loc[sessions["order"] == 1, "session_id"])
n_orders = publish("n_orders", len(orders), "int")
orders_matched = publish("orders_matched", int(orders["session_id"].isin(order_session_ids).sum()), "int")
orders_excluded = publish("orders_excluded", int(orders["user_id"].isin(both_ids).sum()), "int")
n_users = publish("n_users", len(user_level), "int")
n_a = publish("n_a", int((user_level["group"] == "A").sum()), "int")
n_b = publish("n_b", int((user_level["group"] == "B").sum()), "int")

by_group = user_level.groupby("group").agg(пользователей=("user_id", "count"),
                                           с_заказом=("order", "sum"),
                                           с_ошибкой_оплаты=("payment_error", "sum"),
                                           выручка=("revenue", "sum"))
display(user_level.head())
display(by_group)
