"""Эталон шага L1 «Кластеры в журнале: пользователь и его сессии» — каркас p5-cluster, тип шага data-prep.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: table_assign, table_events, table_orders; сплит, окно и порог SRM — data/plan.json.
Артефакт: таблица качества данных, таблица «группа × пользователи × сессии × заказы», распределение размеров
кластеров и их сводка.
Инструменты: не требуются.
Проверки: check/L1.py — counts_consistent, one_row_per_user, orders_match_sessions, cluster_structure, srm_ok.
"""
NUMBERS = (
    "rows_raw",
    "dup_rows",
    "rows_after_dups",
    "users_excluded",
    "both_rows",
    "rows_clean",
    "mismatch_rows",
    "missing_cells",
    "orders_link_bad",
    "n_orders",
    "n_users",
    "n_a",
    "n_b",
    "share_b_hat",
    "srm_pvalue",
    "m_bar",
    "cluster_cv",
    "cluster_min",
    "cluster_max",
    "clusters_gt1",
)

plan = json.loads(Path("data/plan.json").read_text(encoding="utf-8"))
share_b = float(plan["share_b"])
events = pd.read_csv("data/sessions.csv")
assign = pd.read_csv("data/assignments.csv")
orders = pd.read_csv("data/orders.csv")
rows_raw = publish("rows_raw", len(events), "int")

# Правило 1 — точный дубль строки журнала: повторная отправка события, новых наблюдений не несёт
events = events.drop_duplicates()
dup_rows = publish("dup_rows", rows_raw - len(events), "int")
rows_after_dups = publish("rows_after_dups", len(events), "int")

# Правило 2 — пользователь в обеих группах: назначение неоднозначно, единица исключается целиком
groups_per_user = assign.groupby("user_id")["group"].nunique()
bad_users = groups_per_user[groups_per_user > 1].index
users_excluded = publish("users_excluded", len(bad_users), "int")
events = events[~events["user_id"].isin(bad_users)].copy()
orders = orders[~orders["user_id"].isin(bad_users)].copy()
rows_clean = publish("rows_clean", len(events), "int")
both_rows = publish("both_rows", rows_after_dups - rows_clean, "int")

# Сверка журнала с назначениями: группа события и назначение пользователя должны совпадать
assigned = assign[~assign["user_id"].isin(bad_users)].drop_duplicates("user_id").set_index("user_id")
mismatch_rows = publish(
    "mismatch_rows",
    int((events["group"].to_numpy() != assigned.loc[events["user_id"], "group"].to_numpy()).sum()),
    "int",
)
missing_cells = publish(
    "missing_cells",
    int(events[["user_id", "session_id", "date", "group", "order", "revenue", "payment_error"]]
        .isna().sum().sum()),
    "int",
)

# Сверка заказов с журналом: у заказа есть событие с заказом, совпадают пользователь, группа и сумма
ordered = events[events["order"] == 1].set_index("session_id")
linked = orders["session_id"].isin(ordered.index)
linked_orders = orders[linked]
session_rows = ordered.loc[linked_orders["session_id"]]
orders_without_session = int((~linked).sum())
sessions_without_order = int(len(ordered) - len(linked_orders))
revenue_mismatch = int((linked_orders["revenue"].to_numpy() != session_rows["revenue"].to_numpy()).sum())
group_mismatch = int((linked_orders["group"].to_numpy() != session_rows["group"].to_numpy()).sum())
user_mismatch = int((linked_orders["user_id"].to_numpy() != session_rows["user_id"].to_numpy()).sum())
orders_link_bad = publish(
    "orders_link_bad",
    orders_without_session + sessions_without_order + revenue_mismatch + group_mismatch + user_mismatch,
    "int",
)
n_orders = publish("n_orders", len(orders), "int")

# Таблица «пользователь × группа»: одна строка на единицу рандомизации, сессии — счётчик внутри неё
users = events.groupby("user_id", as_index=False).agg(
    group=("group", "first"),
    first_date=("date", "min"),
    last_date=("date", "max"),
    sessions=("session_id", "count"),
    pages=("pages", "sum"),
    order=("order", "max"),
    revenue=("revenue", "sum"),
    payment_error=("payment_error", "max"),
)
users["platform"] = assigned.loc[users["user_id"], "platform"].to_numpy()
n_users = publish("n_users", len(users), "int")
n_a = publish("n_a", int((users["group"] == "A").sum()), "int")
n_b = publish("n_b", int((users["group"] == "B").sum()), "int")
share_b_hat = publish("share_b_hat", n_b / n_users, "f4")

# SRM против сплита плана: хи-квадрат с одной степенью свободы
total = n_a + n_b
expected_b = total * share_b
chi2 = (n_b - expected_b) ** 2 / expected_b + (n_a - (total - expected_b)) ** 2 / (total - expected_b)
srm_pvalue = publish("srm_pvalue", math.erfc(math.sqrt(chi2 / 2.0)), "p3")

# Размеры кластеров: от них зависит дизайн-эффект
sizes = users["sessions"].to_numpy(dtype=float)
m_bar = publish("m_bar", float(sizes.mean()), "f3")
cluster_cv = publish("cluster_cv", float(sizes.std(ddof=0) / sizes.mean()), "f3")
cluster_min = publish("cluster_min", int(sizes.min()), "int")
cluster_max = publish("cluster_max", int(sizes.max()), "int")
clusters_gt1 = publish("clusters_gt1", int((sizes > 1).sum()), "int")

quality = pd.DataFrame([
    {"проверка": "точные дубли строк", "что найдено": f"{dup_rows}", "что сделано": "оставлена одна копия",
     "строк затронуто": dup_rows},
    {"проверка": "пользователь в обеих группах", "что найдено": f"{users_excluded}",
     "что сделано": "пользователь исключён целиком, обеими группами одинаково", "строк затронуто": both_rows},
    {"проверка": "группа события против назначения", "что найдено": f"{mismatch_rows}",
     "что сделано": "расхождение — признак поломки логирования, эффекты не считаются", "строк затронуто": mismatch_rows},
    {"проверка": "пропуски в ключевых колонках", "что найдено": f"{missing_cells}", "что сделано": "нет",
     "строк затронуто": missing_cells},
    {"проверка": "заказы против журнала", "что найдено": f"{orders_link_bad}", "что сделано": "нет",
     "строк затронуто": orders_link_bad},
])

group_table = pd.DataFrame([
    {"группа": "A", "пользователи": n_a,
     "сессии": int(users.loc[users["group"] == "A", "sessions"].sum()),
     "заказы": int(users.loc[users["group"] == "A", "order"].sum()),
     "выручка": int(users.loc[users["group"] == "A", "revenue"].sum()),
     "ошибки оплаты": int(users.loc[users["group"] == "A", "payment_error"].sum())},
    {"группа": "B", "пользователи": n_b,
     "сессии": int(users.loc[users["group"] == "B", "sessions"].sum()),
     "заказы": int(users.loc[users["group"] == "B", "order"].sum()),
     "выручка": int(users.loc[users["group"] == "B", "revenue"].sum()),
     "ошибки оплаты": int(users.loc[users["group"] == "B", "payment_error"].sum())},
])

size_distribution = users["sessions"].value_counts().sort_index().rename_axis("сессий").reset_index(name="пользователей")
cluster_summary = pd.DataFrame([
    {"показатель": "число кластеров (пользователей)", "значение": n_users},
    {"показатель": "среднее число сессий на кластер", "значение": round(m_bar, 3)},
    {"показатель": "CV размеров кластеров", "значение": round(cluster_cv, 3)},
    {"показатель": "минимум сессий", "значение": cluster_min},
    {"показатель": "максимум сессий", "значение": cluster_max},
    {"показатель": "кластеров больше одной сессии", "значение": clusters_gt1},
])
print(f"L1: строк было {rows_raw}, стало {rows_clean}; пользователей {n_users} (A {n_a}, B {n_b}); "
      f"p-value SRM {srm_pvalue:.4f} при пороге {plan['srm_threshold']}; сессий на кластер в среднем {m_bar:.3f}, "
      f"CV {cluster_cv:.3f}, от {cluster_min} до {cluster_max}; сходимость заказов: расхождений {orders_link_bad}")
quality, group_table, size_distribution, cluster_summary
