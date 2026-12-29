"""Эталон шага L1 «Данные: очистка журнала заказов и население теста» — каркас p1-clt-delta, тип data-prep.

Входы: visitors.csv, users.csv, orders.csv; план — data/plan.json.
Артефакт: таблица качества, таблица «посетитель × группа», счётчики трёх файлов.
Проверки: check/L1.py — counts_consistent, one_row_per_visitor, orders_match_log, prepaid_matches_threshold.
"""
NUMBERS = (
    "visitors_raw",
    "both_group_visitors",
    "visitors_clean",
    "n_a",
    "n_b",
    "users_raw",
    "users_new",
    "users_existing",
    "orders_raw",
    "dup_rows",
    "orders_after_dups",
    "orders_clean",
    "first_orders",
    "repeat_orders",
    "existing_orders",
    "prepaid_mismatches",
)

plan = json.loads(Path("data/plan.json").read_text(encoding="utf-8"))
visitors_raw_df = pd.read_csv("data/visitors.csv")
users_raw_df = pd.read_csv("data/users.csv")
orders_raw_df = pd.read_csv("data/orders.csv")

visitors_raw = publish("visitors_raw", int(len(visitors_raw_df)), "int")

# Правило 1 — точный дубль строки заказа: повторная отправка, новых наблюдений не несёт
orders_dedup = orders_raw_df.drop_duplicates().copy()
orders_raw = publish("orders_raw", int(len(orders_raw_df)), "int")
dup_rows = publish("dup_rows", int(orders_raw - len(orders_dedup)), "int")
orders_after_dups = publish("orders_after_dups", int(len(orders_dedup)), "int")

# Правило 2 — посетитель назначен в обе группы: назначение неоднозначно, он исключается целиком
groups_per_visitor = visitors_raw_df.groupby("visitor_id")["group"].nunique()
both_ids = groups_per_visitor[groups_per_visitor > 1].index
both_group_visitors = publish("both_group_visitors", int(len(both_ids)), "int")
visitors_ok = (visitors_raw_df[~visitors_raw_df["visitor_id"].isin(both_ids)]
               .drop_duplicates("visitor_id").sort_values("visitor_id").reset_index(drop=True).copy())
visitors_clean = publish("visitors_clean", int(len(visitors_ok)), "int")
n_a = publish("n_a", int((visitors_ok["group"] == "A").sum()), "int")
n_b = publish("n_b", int((visitors_ok["group"] == "B").sum()), "int")
assert visitors_clean == n_a + n_b == len(visitors_ok)

# Пользователи: новые — visitor_id > 0 и reg_date в окне; существующие — visitor_id = 0, до окна
start = str(plan["start_date"])
end = (pd.Timestamp(start) + pd.Timedelta(days=int(plan["days"]) - 1)).strftime("%Y-%m-%d")
span = (users_raw_df["reg_date"] >= start) & (users_raw_df["reg_date"] <= end)
users_raw = publish("users_raw", int(len(users_raw_df)), "int")
users_new_df = users_raw_df[(users_raw_df["visitor_id"] > 0) & span
                            & users_raw_df["visitor_id"].isin(visitors_ok["visitor_id"])].copy()
users_new_df = users_new_df.merge(visitors_ok[["visitor_id", "group"]], on="visitor_id", how="left")
users_existing_df = users_raw_df[users_raw_df["visitor_id"] == 0].copy()
users_new = publish("users_new", int(len(users_new_df)), "int")
users_existing = publish("users_existing", int(len(users_existing_df)), "int")
assert users_new_df["user_id"].is_unique and users_existing_df["user_id"].is_unique

new_ids = set(users_new_df["user_id"])
existing_ids = set(users_existing_df["user_id"])
orders_ok = orders_dedup[orders_dedup["user_id"].isin(new_ids | existing_ids)].copy()
orders_clean = publish("orders_clean", int(len(orders_ok)), "int")

# Проверка воздействия: prepaid согласован с порогом группы; существующие — threshold_a
orders_grp = orders_ok.merge(users_new_df[["user_id", "visitor_id", "group"]], on="user_id", how="left")
threshold = np.where(orders_grp["group"].to_numpy() == "B", int(plan["threshold_b"]), int(plan["threshold_a"]))
expected_prepaid = (orders_grp["revenue"].to_numpy() >= threshold).astype(int)
prepaid_mismatches = publish(
    "prepaid_mismatches", int((orders_grp["prepaid"].to_numpy() != expected_prepaid).sum()), "int")

# Первый заказ — самый ранний заказ пользователя в окне; повторные — всё остальное
orders_new = orders_grp[orders_grp["user_id"].isin(new_ids)].copy()
orders_new = orders_new.sort_values(["user_id", "order_date", "order_id"], kind="stable").reset_index(drop=True)
first_orders_df = orders_new.drop_duplicates("user_id", keep="first").copy()
first_orders = publish("first_orders", int(len(first_orders_df)), "int")
repeat_orders = publish("repeat_orders", int(len(orders_new) - len(first_orders_df)), "int")
existing_orders = publish("existing_orders", int(orders_grp["user_id"].isin(existing_ids).sum()), "int")
assert orders_clean == first_orders + repeat_orders + existing_orders

# Один уровень на посетителя: группа, регистрация, первый заказ, выручка первого заказа
first_by_visitor = first_orders_df.set_index("visitor_id")["revenue"]
visitor_level = visitors_ok[["visitor_id", "group", "assign_date", "platform"]].copy()
visitor_level["registered"] = visitor_level["visitor_id"].isin(users_new_df["visitor_id"]).astype(int)
visitor_level["first_order"] = visitor_level["visitor_id"].isin(first_by_visitor.index).astype(int)
visitor_level["first_revenue"] = visitor_level["visitor_id"].map(first_by_visitor).fillna(0).astype(float)

quality = pd.DataFrame([
    {"проверка": "точные дубли строк заказов", "что найдено": f"{dup_rows}", "что сделано": "оставлена одна копия",
     "строк затронуто": dup_rows},
    {"проверка": "посетитель в обеих группах", "что найдено": f"{both_group_visitors}",
     "что сделано": "посетитель исключён целиком вместе с пользователями и заказами",
     "строк затронуто": visitors_raw - visitors_clean},
    {"проверка": "prepaid против порога группы", "что найдено": f"{prepaid_mismatches}",
     "что сделано": "расхождение — признак поломки логирования", "строк затронуто": prepaid_mismatches},
    {"проверка": "заказы: первые, повторные, существующие", "что найдено": f"{orders_clean}",
     "что сделано": "сверено по числу и сумме", "строк затронуто": 0},
])
print(f"L1: посетителей {visitors_raw} → {visitors_clean} (A {n_a}, B {n_b}); пользователей {users_raw}: "
      f"новых {users_new}, существующих {users_existing}; заказов {orders_raw} → {orders_after_dups} → "
      f"{orders_clean}; дублей {dup_rows}, обе группы {both_group_visitors}, расхождений prepaid "
      f"{prepaid_mismatches}; первых {first_orders}, повторных {repeat_orders}, существующих {existing_orders}")
print(quality.to_string(index=False))
visitor_level.head()
