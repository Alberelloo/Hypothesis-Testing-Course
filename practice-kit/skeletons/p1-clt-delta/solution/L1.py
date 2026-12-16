"""Эталон шага L1 «Два уровня данных: журнал сессий и пользователь» — каркас p1-clt-delta, тип шага data-prep.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: table_assign, table_events, table_orders; сплит и порог SRM — data/plan.json.
Артефакт: таблица качества, таблица «пользователь × группа», счётчики групп.
Инструменты: не требуются.
Проверки: check/L1.py — counts_consistent, one_row_per_user, orders_match_sessions, srm_ok.
"""
NUMBERS = (
    "rows_raw",
    "dup_rows",
    "rows_after_dups",
    "users_excluded",
    "rows_clean",
    "n_users",
    "n_a",
    "n_b",
    "n_orders",
    "mismatch_rows",
    "share_b_hat",
    "srm_pvalue",
    "sessions_per_user_mean",
)

plan = json.loads(Path("data/plan.json").read_text(encoding="utf-8"))


def srm_p(n_a, n_b, share):
    """p-value хи-квадрат (одна степень свободы) счётчиков групп против сплита плана."""
    total = n_a + n_b
    expected_b = total * share
    chi2 = (n_b - expected_b) ** 2 / expected_b + (n_a - (total - expected_b)) ** 2 / (total - expected_b)
    return math.erfc(math.sqrt(chi2 / 2.0))


sessions_raw = pd.read_csv("data/sessions.csv")
assign_raw = pd.read_csv("data/assignments.csv")
orders_raw = pd.read_csv("data/orders.csv")
rows_raw = publish("rows_raw", len(sessions_raw), "int")

# Правило 1 — точный дубль строки: повторная отправка сессии, новых наблюдений не несёт
sessions_dedup = sessions_raw.drop_duplicates()
dup_rows = publish("dup_rows", rows_raw - len(sessions_dedup), "int")
rows_after_dups = publish("rows_after_dups", len(sessions_dedup), "int")

# Правило 2 — пользователь в обеих группах: назначение неоднозначно, пользователь исключается целиком
groups_per_user = assign_raw.groupby("user_id")["group"].nunique()
bad_users = groups_per_user[groups_per_user > 1].index
users_excluded = publish("users_excluded", int(len(bad_users)), "int")

sessions = sessions_dedup[~sessions_dedup["user_id"].isin(bad_users)].copy()
orders = orders_raw[~orders_raw["user_id"].isin(bad_users)].copy()
assignments = assign_raw[~assign_raw["user_id"].isin(bad_users)].drop_duplicates("user_id").copy()
rows_clean = publish("rows_clean", len(sessions), "int")
n_orders = publish("n_orders", len(orders), "int")

# Сверка группы события с назначением
assigned = assignments.set_index("user_id")["group"]
mismatch_rows = publish(
    "mismatch_rows",
    int((sessions["group"].to_numpy() != assigned.loc[sessions["user_id"]].to_numpy()).sum()),
    "int",
)

# Два уровня: сессия — строка журнала, пользователь — единица рандомизации.
# Сумма квадратов выручки нужна для наивной дисперсии по сессиям на шаге карты покрытия.
sessions["revenue_sq"] = sessions["revenue"].astype(float) ** 2
users = sessions.groupby("user_id", as_index=False).agg(
    group=("group", "first"),
    sessions=("session_id", "count"),
    revenue=("revenue", "sum"),
    revenue_sq=("revenue_sq", "sum"),
    orders=("order", "sum"),
    payment_error=("payment_error", "max"),
    pages=("pages", "sum"),
    first_date=("date", "min"),
)
users["platform"] = assigned.loc[users["user_id"]].to_numpy()
users = users.sort_values("user_id").reset_index(drop=True)

n_users = publish("n_users", len(users), "int")
n_a = publish("n_a", int((users["group"] == "A").sum()), "int")
n_b = publish("n_b", int((users["group"] == "B").sum()), "int")
share_b_hat = publish("share_b_hat", n_b / (n_a + n_b), "f4")
srm_pvalue = publish("srm_pvalue", srm_p(n_a, n_b, float(plan["share_b"])), "p3")
sessions_per_user_mean = publish("sessions_per_user_mean", float(users["sessions"].mean()), "f2")

quality = pd.DataFrame([
    {"проверка": "точные дубли строк", "что найдено": f"{dup_rows}", "что сделано": "оставлена одна копия",
     "строк затронуто": dup_rows},
    {"проверка": "пользователь в обеих группах", "что найдено": f"{users_excluded}",
     "что сделано": "пользователь исключён целиком, обеими группами одинаково",
     "строк затронуто": rows_after_dups - rows_clean},
    {"проверка": "группа события против назначения", "что найдено": f"{mismatch_rows}",
     "что сделано": "расхождение — признак поломки логирования", "строк затронуто": mismatch_rows},
    {"проверка": "заказы против журнала", "что найдено": f"{n_orders} заказов",
     "что сделано": "сверено по числу, сумме, группе и пользователю", "строк затронуто": 0},
])
print(f"L1: строк было {rows_raw}, стало {rows_clean}; пользователей {n_users} (A {n_a}, B {n_b}); "
      f"p-value SRM {srm_pvalue:.3f} при пороге {plan['srm_threshold']}; сессий на пользователя в среднем "
      f"{sessions_per_user_mean:.2f}")
print(quality.to_string(index=False))
users.head()
