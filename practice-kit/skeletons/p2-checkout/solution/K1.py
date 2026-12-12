"""Эталон шага K1 «Качество данных и SRM» — каркас p2-checkout, тип шага data-prep.

КОНТРАКТ (ENV-34a): реализация (ENV-34b) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: table_assign, table_events, D1.
Артефакт: таблица качества данных и вывод о доверии.
Инструменты: не требуются.
Проверки: check/K1.py — counts_match_key, srm_ok.
"""
# Ключи, которые эталон пишет в реестр чисел; тексты каркаса ссылаются на них как n.<ключ> (плейсхолдер n).
NUMBERS = (
    "rows_raw",    # строк событий до очистки
    "rows_clean",  # строк событий после очистки
    "n_a",         # единиц в группе A
    "n_b",         # единиц в группе B
    "srm_pvalue",  # p-value SRM против сплита плана
    "rows_after_dups",   # строк событий после удаления точных дублей
    "both_rows",         # строк событий, удалённых вместе с пользователями из обеих групп
    "mismatch_rows",     # строк событий, чья группа разошлась с назначением
    "users_excluded",    # пользователей, исключённых из-за неоднозначного назначения
)

plan = json.loads(Path("data/plan.json").read_text(encoding="utf-8"))
events = pd.read_csv("data/sessions.csv")
assign = pd.read_csv("data/assignments.csv")
rows_raw = publish("rows_raw", len(events), "int")

# Правило 1 — точные дубли строк: повторная отправка события, копия не несёт ничего нового; симметрично группам.
events = events.drop_duplicates()
dup_rows = rows_raw - len(events)
rows_after_dups = publish("rows_after_dups", len(events), "int")

# Правило 2 — пользователь в обеих группах: назначение неоднозначно, пользователь исключается целиком — в обеих группах.
groups_per_user = assign.groupby("user_id")["group"].nunique()
bad_users = groups_per_user[groups_per_user > 1].index
users_excluded = publish("users_excluded", len(bad_users), "int")
events = events[~events["user_id"].isin(bad_users)]
rows_clean = publish("rows_clean", len(events), "int")
both_rows = publish("both_rows", rows_after_dups - rows_clean, "int")

# Сверка с назначениями: у оставшихся пользователей одна запись о группе, и она совпадает в событиях и назначениях.
assigned = assign.drop_duplicates("user_id").set_index("user_id")["group"]
mismatch_rows = publish("mismatch_rows", int((events["group"].to_numpy() != assigned.loc[events["user_id"]].to_numpy()).sum()), "int")
missing_cells = int(events[["user_id", "group", "order", "revenue"]].isna().sum().sum())

# Единица анализа — пользователь: заказ и ошибка оплаты — «был хоть раз», выручка — сумма.
users = events.groupby("user_id", as_index=False).agg(group=("group", "first"), day=("date", "min"),
                                                      order=("order", "max"), revenue=("revenue", "sum"),
                                                      payment_error=("payment_error", "max"))
n_a = publish("n_a", int((users["group"] == "A").sum()), "int")
n_b = publish("n_b", int((users["group"] == "B").sum()), "int")

# SRM: критерий хи-квадрат долей групп против сплита плана.
total = n_a + n_b
expected_b = total * plan["share_b"]
chi2 = (n_a - (total - expected_b)) ** 2 / (total - expected_b) + (n_b - expected_b) ** 2 / expected_b
srm_pvalue = publish("srm_pvalue", math.erfc(math.sqrt(chi2 / 2.0)), "p3")

quality = pd.DataFrame([
    {"проверка": "точные дубли строк", "нашлось": int(dup_rows), "что сделано": "копии удалены", "строк затронуто": int(dup_rows)},
    {"проверка": "пользователь в обеих группах", "нашлось": int(users_excluded), "что сделано": "пользователи исключены целиком", "строк затронуто": int(both_rows)},
    {"проверка": "группа события ≠ назначению", "нашлось": int(mismatch_rows), "что сделано": "не потребовалось", "строк затронуто": 0},
    {"проверка": "пропуски в ключевых полях", "нашлось": missing_cells, "что сделано": "не потребовалось", "строк затронуто": 0},
])
print(f"Доля группы B после очистки: {n_b / total:.4f} против сплита плана {plan['share_b']:.4f}; "
      f"p-value SRM: {srm_pvalue:.4f}")
quality
