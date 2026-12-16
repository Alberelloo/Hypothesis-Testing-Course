"""Эталон шага L1 «Логи под последовательный анализ» — каркас p4-sequential, тип шага data-prep.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: table_assign, table_events, table_orders; сплит и окно — data/plan.json.
Артефакт: таблица качества данных, таблица диагноза сплитования, таблица «пользователь × группа», дневная сетка.
Инструменты: не требуются.
Проверки: check/L1.py — counts_consistent, orders_match_events, srm_ok, diagnosis_complete, daily_grid_complete.
"""
NUMBERS = (
    "rows_raw",
    "dup_rows",
    "rows_after_dups",
    "users_excluded",
    "rows_clean",
    "both_rows",
    "mismatch_rows",
    "n_orders",
    "n_users",
    "n_a",
    "n_b",
    "share_b_hat",
    "srm_pvalue",
    "srm_segments",
    "srm_min_pvalue",
    "days_total",
    "day_entries_min",
    "day_entries_max",
)

plan = json.loads(Path("data/plan.json").read_text(encoding="utf-8"))
share_b = float(plan["share_b"])
days_total = publish("days_total", int(plan["days"]), "int")
start = pd.Timestamp(plan["start_date"])
events = pd.read_csv("data/sessions.csv")
assign = pd.read_csv("data/assignments.csv")
orders = pd.read_csv("data/orders.csv")
rows_raw = publish("rows_raw", len(events), "int")


def srm_p(n_a, n_b, share):
    """p-value хи-квадрат (одна степень свободы) счётчиков групп против сплита плана."""
    total = n_a + n_b
    expected_b = total * share
    chi2 = (n_b - expected_b) ** 2 / expected_b + (n_a - (total - expected_b)) ** 2 / (total - expected_b)
    return math.erfc(math.sqrt(chi2 / 2.0))


# Правило 1 — точный дубль строки: повторная отправка события, новых наблюдений не несёт
events = events.drop_duplicates()
dup_rows = publish("dup_rows", rows_raw - len(events), "int")
rows_after_dups = publish("rows_after_dups", len(events), "int")

# Правило 2 — пользователь в обеих группах: назначение неоднозначно, пользователь исключается целиком
# (обеими группами одинаково — правило симметрично и опирается на признак до воздействия)
groups_per_user = assign.groupby("user_id")["group"].nunique()
bad_users = groups_per_user[groups_per_user > 1].index
users_excluded = publish("users_excluded", len(bad_users), "int")
events = events[~events["user_id"].isin(bad_users)].copy()
rows_clean = publish("rows_clean", len(events), "int")
both_rows = publish("both_rows", rows_after_dups - rows_clean, "int")

# Сверка событий с назначениями: группа в событии и в таблице назначений должна совпадать
assigned = assign.drop_duplicates("user_id").set_index("user_id")
mismatch_rows = publish("mismatch_rows",
                         int((events["group"].to_numpy() != assigned.loc[events["user_id"], "group"].to_numpy()).sum()),
                         "int")
missing_cells = int(events[["user_id", "session_id", "date", "group", "order", "revenue", "payment_error"]]
                    .isna().sum().sum())

# Сверка заказов с событиями: у заказа есть событие с признаком заказа, сумма и группа совпадают
n_orders = publish("n_orders", len(orders), "int")
orders = orders[~orders["user_id"].isin(bad_users)]
ordered = events[events["order"] == 1].set_index("session_id")
linked = orders["session_id"].isin(ordered.index)
linked_orders = orders[linked]
session_rows = ordered.loc[linked_orders["session_id"]]
orders_without_event = int((~linked).sum())
sessions_without_order = int(len(ordered) - len(linked_orders))
revenue_mismatch = int((linked_orders["revenue"].to_numpy() != session_rows["revenue"].to_numpy()).sum())
group_mismatch = int((linked_orders["group"].to_numpy() != session_rows["group"].to_numpy()).sum())

# Таблица «пользователь × группа»: заказ и ошибка оплаты — «был хоть раз», выручка — сумма;
# день первого визита — целое число от 1 до days_total: единица последовательного анализа
users = events.groupby("user_id", as_index=False).agg(
    group=("group", "first"), first_date=("date", "min"), last_date=("date", "max"),
    sessions=("session_id", "count"), pages=("pages", "sum"), order=("order", "max"),
    revenue=("revenue", "sum"), payment_error=("payment_error", "max"))
users["platform"] = assigned.loc[users["user_id"], "platform"].to_numpy()
first_day = (pd.to_datetime(users["first_date"]) - start).dt.days
users["day"] = (first_day + 1).astype(int)
users["week"] = first_day // 7 + 1
n_users = publish("n_users", len(users), "int")
n_a = publish("n_a", int((users["group"] == "A").sum()), "int")
n_b = publish("n_b", int((users["group"] == "B").sum()), "int")
share_b_hat = publish("share_b_hat", n_b / (n_a + n_b), "f4")
srm_pvalue = publish("srm_pvalue", srm_p(n_a, n_b, share_b), "p3")

# Дневная сетка: вошло в день (по дню первого визита) и накоплено к концу дня — по группам
grid_days = np.arange(1, days_total + 1)
by_day = users.groupby("day")["group"].value_counts().unstack(fill_value=0).reindex(grid_days, fill_value=0)
entered_a = by_day["A"].to_numpy(dtype=int)
entered_b = by_day["B"].to_numpy(dtype=int)
daily_grid = pd.DataFrame({
    "день": grid_days, "вошло A": entered_a, "вошло B": entered_b,
    "накоплено A": np.cumsum(entered_a), "накоплено B": np.cumsum(entered_b)})
daily_grid["накоплено всего"] = daily_grid["накоплено A"] + daily_grid["накоплено B"]
day_entries_min = publish("day_entries_min", int((entered_a + entered_b).min()), "int")
day_entries_max = publish("day_entries_max", int((entered_a + entered_b).max()), "int")

# Диагноз сплитования: популяция (все назначенные против вошедших в анализ), платформа, неделя первого визита
all_assigned = assign.drop_duplicates("user_id")["group"].value_counts()
diagnosis_rows = [
    {"разрез": "популяция: все назначенные", "значение": "все", "A": int(all_assigned.get("A", 0)),
     "B": int(all_assigned.get("B", 0))},
    {"разрез": "популяция: вошли в анализ", "значение": "все", "A": n_a, "B": n_b},
]
for column, label in (("platform", "платформа"), ("week", "неделя первого визита")):
    for value, part in users.groupby(column):
        diagnosis_rows.append({"разрез": label, "значение": str(value),
                               "A": int((part["group"] == "A").sum()), "B": int((part["group"] == "B").sum())})
diagnosis = pd.DataFrame(diagnosis_rows)
diagnosis["доля B"] = diagnosis["B"] / (diagnosis["A"] + diagnosis["B"])
p_by_segment = []
for a, b in zip(diagnosis["A"], diagnosis["B"]):
    p_by_segment.append(srm_p(a, b, share_b))
diagnosis["p-value SRM"] = p_by_segment
srm_segments = publish("srm_segments", len(diagnosis), "int")
srm_min_pvalue = publish("srm_min_pvalue", float(diagnosis["p-value SRM"].min()), "p3")

quality = pd.DataFrame([
    {"проверка": "точные дубли строк", "что найдено": f"{dup_rows}", "что сделано": "оставлена одна копия",
     "строк затронуто": dup_rows},
    {"проверка": "пользователь в обеих группах", "что найдено": f"{users_excluded}",
     "что сделано": "пользователь исключён целиком, обеими группами одинаково", "строк затронуто": both_rows},
    {"проверка": "группа события против назначения", "что найдено": f"{mismatch_rows}",
     "что сделано": "расхождение — признак поломки логирования, эффекты не считаются", "строк затронуто": mismatch_rows},
    {"проверка": "пропуски в ключевых колонках", "что найдено": f"{missing_cells}", "что сделано": "нет",
     "строк затронуто": missing_cells},
    {"проверка": "заказы против событий", "что найдено": f"{orders_without_event} без события, "
     f"{sessions_without_order} событий без заказа, {revenue_mismatch} расхождений сумм, {group_mismatch} групп",
     "что сделано": "нет", "строк затронуто": 0},
])
print(f"L1: строк было {rows_raw}, стало {rows_clean}; пользователей {n_users} (A {n_a}, B {n_b}); "
      f"p-value SRM {srm_pvalue:.3f}, минимум по разрезам {srm_min_pvalue:.3f} при пороге {plan['srm_threshold']}; "
      f"дневная сетка {days_total} дней, входы от {day_entries_min} до {day_entries_max}")
quality, diagnosis, users.head(), daily_grid
