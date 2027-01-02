"""Эталон шага L1 «Кластеры в журнале: пользователь и его сессии» — каркас p6-cluster, тип data-prep.

Входы: журнал сессий, назначения и заказы (data/), план (data/plan.json): сплит и порог SRM.
Артефакт: таблица качества данных, таблица «группа × пользователи × сессии × заказы», распределение размеров
кластеров и сводка размеров; p-value SRM по кластерам (пользователям — единице рандомизации) и по наблюдениям (сессиям).
Части `# %%` — ячейки teacher-ноутбука; проверки — check/L1.py (исполняются на сборке).
"""
import json
import math
from pathlib import Path

import pandas as pd

# %% Очистка журнала: два правила и сверка с назначениями

NUMBERS = (
    "p_base", "mde_abs", "share_b", "alpha_plan", "power_plan", "ni_margin", "srm_threshold", "users_per_day", "days", "start_date",
    "level", "perm_repeats", "perm_seed",
    "rows_raw", "dup_rows", "rows_after_dups", "users_excluded", "both_rows", "rows_clean", "mismatch_rows", "missing_cells",
    "orders_without_session", "sessions_without_order", "orders_field_mismatch", "orders_link_bad", "n_orders", "max_orders_per_user",
    "n_users", "n_a", "n_b", "n_sessions", "sessions_a", "sessions_b", "share_b_hat", "srm_pvalue", "srm_verdict",
    "share_b_sessions", "srm_pvalue_sessions", "srm_verdict_sessions",
    "n_clusters", "m_bar", "cluster_cv", "cluster_min", "cluster_max", "clusters_gt1", "share_multi",
    "users_1_session", "users_2_sessions", "users_3_sessions", "users_a_multi", "users_b_multi",
)

plan = json.loads(Path("data/plan.json").read_text(encoding="utf-8"))
# Условия плана — из файла, код шагов их читает и не переписывает; в тетрадь они приходят из реестра.
p_base = publish_p6("p_base", float(plan["p_base"]), "pct1", kind="condition")
mde_abs = publish_p6("mde_abs", float(plan["mde_abs"]), "pp2", kind="condition")
share_b = publish_p6("share_b", float(plan["share_b"]), "pct1", kind="condition")
alpha = publish_p6("alpha_plan", float(plan["alpha"]), "pct1", kind="condition")
power = publish_p6("power_plan", float(plan["power"]), "pct0", kind="condition")
ni_margin = publish_p6("ni_margin", float(plan["ni_margin"]), "pp2", kind="condition")
srm_threshold = publish_p6("srm_threshold", float(plan["srm_threshold"]), "p3", kind="condition")
users_per_day = publish_p6("users_per_day", int(plan["users_per_day"]), "int", kind="condition")
days = publish_p6("days", int(plan["days"]), "int", kind="condition")
start_date = publish_p6("start_date", str(plan["start_date"]), "str", kind="condition")
level = publish_p6("level", float(plan["level"]), "pct0", kind="condition")
perm_repeats = publish_p6("perm_repeats", int(plan["perm_repeats"]), "int", kind="condition")
perm_seed = publish_p6("perm_seed", int(plan["perm_seed"]), "int", kind="condition")
events = pd.read_csv("data/sessions.csv")
assign = pd.read_csv("data/assignments.csv")
orders = pd.read_csv("data/orders.csv")
rows_raw = publish_p6("rows_raw", len(events), "int")

# Правило 1 — точный дубль строки журнала: повторная отправка события, новых наблюдений не несёт.
events = events.drop_duplicates()
dup_rows = publish_p6("dup_rows", rows_raw - len(events), "int")
rows_after_dups = publish_p6("rows_after_dups", len(events), "int")

# Правило 2 — пользователь в обеих группах: назначение неоднозначно, кластер исключается целиком — обеими группами
# одинаково и по признаку до воздействия. Сначала эти строки исключаются из журнала, потом — из заказов.
groups_per_user = assign.groupby("user_id")["group"].nunique()
bad_users = groups_per_user[groups_per_user > 1].index
users_excluded = publish_p6("users_excluded", len(bad_users), "int")
events = events[~events["user_id"].isin(bad_users)].copy()
orders = orders[~orders["user_id"].isin(bad_users)].copy()
rows_clean = publish_p6("rows_clean", len(events), "int")
both_rows = publish_p6("both_rows", rows_after_dups - rows_clean, "int")

# Сверка журнала с назначениями: группа каждой сессии — группа её пользователя по таблице назначений.
assigned = assign[~assign["user_id"].isin(bad_users)].drop_duplicates("user_id").set_index("user_id")
mismatch_rows = publish_p6("mismatch_rows",
                        int((events["group"].to_numpy() != assigned.loc[events["user_id"], "group"].to_numpy()).sum()), "int")
missing_cells = publish_p6("missing_cells",
                        int(events[["user_id", "session_id", "date", "group", "order", "revenue", "payment_error"]].isna().sum().sum()),
                        "int")

# %% Заказы против журнала и таблица «пользователь × группа»

# Заказ — не больше одного на пользователя, и он стоит ровно в одной сессии: таблица заказов должна сойтись с журналом
# по сессии, пользователю, группе и сумме. Расхождение — признак поломки логирования, а не свойство кластеров.
ordered = events[events["order"] == 1].set_index("session_id")
linked = orders["session_id"].isin(ordered.index)
linked_orders = orders[linked]
session_rows = ordered.loc[linked_orders["session_id"]]
orders_without_session = publish_p6("orders_without_session", int((~linked).sum()), "int")
sessions_without_order = publish_p6("sessions_without_order", int(len(ordered) - len(linked_orders)), "int")
orders_field_mismatch = publish_p6("orders_field_mismatch",
                                int((linked_orders["revenue"].to_numpy() != session_rows["revenue"].to_numpy()).sum()
                                    + (linked_orders["group"].to_numpy() != session_rows["group"].to_numpy()).sum()
                                    + (linked_orders["user_id"].to_numpy() != session_rows["user_id"].to_numpy()).sum()), "int")
orders_link_bad = publish_p6("orders_link_bad", orders_without_session + sessions_without_order + orders_field_mismatch, "int")
n_orders = publish_p6("n_orders", len(orders), "int")

# Таблица «пользователь × группа»: одна строка на единицу рандомизации — кластер; сессии — счётчик внутри неё.
users = events.groupby("user_id", as_index=False).agg(
    group=("group", "first"),
    sessions=("session_id", "count"),
    pages=("pages", "sum"),
    order=("order", "max"),
    revenue=("revenue", "sum"),
    payment_error=("payment_error", "max"),
)
users["platform"] = assigned.loc[users["user_id"], "platform"].to_numpy()
max_orders_per_user = publish_p6("max_orders_per_user", int(events.groupby("user_id")["order"].sum().max()), "int")
n_users = publish_p6("n_users", len(users), "int")
n_a = publish_p6("n_a", int((users["group"] == "A").sum()), "int")
n_b = publish_p6("n_b", int((users["group"] == "B").sum()), "int")
n_sessions = publish_p6("n_sessions", int(users["sessions"].sum()), "int")

# %% Сплит: по кластерам и по наблюдениям

# SRM считают по единице рандомизации — по пользователям; по сессиям — для сверки: доли чуть разные, вердикт тот же.
share_b_hat = publish_p6("share_b_hat", n_b / n_users, "f4")


def srm_pvalue_of(count_b, total, share):
    expected_b = total * share
    chi2 = (count_b - expected_b) ** 2 / expected_b + ((total - count_b) - (total - expected_b)) ** 2 / (total - expected_b)
    return math.erfc(math.sqrt(chi2 / 2.0))


srm_pvalue = publish_p6("srm_pvalue", srm_pvalue_of(n_b, n_users, share_b), "p3")
srm_verdict = publish_p6("srm_verdict", "сплит в норме" if srm_pvalue >= srm_threshold else "стоп: сплит нарушен", "str")
sessions_a = publish_p6("sessions_a", int(users.loc[users["group"] == "A", "sessions"].sum()), "int")
sessions_b = publish_p6("sessions_b", int(users.loc[users["group"] == "B", "sessions"].sum()), "int")
share_b_sessions = publish_p6("share_b_sessions", sessions_b / n_sessions, "f4")
srm_pvalue_sessions = publish_p6("srm_pvalue_sessions", srm_pvalue_of(sessions_b, n_sessions, share_b), "p3")
srm_verdict_sessions = publish_p6("srm_verdict_sessions",
                               "сплит в норме" if srm_pvalue_sessions >= srm_threshold else "стоп: сплит нарушен", "str")

# %% Размеры кластеров: от них зависит дизайн-эффект

# Размер кластера — число сессий пользователя. CV считается с делителем на число кластеров — как в формуле
# дизайн-эффекта шага оценки.
sizes = users["sessions"].to_numpy(dtype=float)
summary = cluster_summary(sizes)
n_clusters = publish_p6("n_clusters", int(summary["n_clusters"]), "int")
m_bar = publish_p6("m_bar", float(summary["m_bar"]), "f3")
cluster_cv = publish_p6("cluster_cv", float(summary["cv"]), "f3")
cluster_min = publish_p6("cluster_min", int(summary["min"]), "int")
cluster_max = publish_p6("cluster_max", int(summary["max"]), "int")
clusters_gt1 = publish_p6("clusters_gt1", int((sizes > 1).sum()), "int")
share_multi = publish_p6("share_multi", clusters_gt1 / n_clusters, "pct1")
users_1_session = publish_p6("users_1_session", int((sizes == 1).sum()), "int")
users_2_sessions = publish_p6("users_2_sessions", int((sizes == 2).sum()), "int")
users_3_sessions = publish_p6("users_3_sessions", int((sizes == 3).sum()), "int")
users_a_multi = publish_p6("users_a_multi", int(((sizes > 1) & (users["group"].to_numpy() == "A")).sum()), "int")
users_b_multi = publish_p6("users_b_multi", int(((sizes > 1) & (users["group"].to_numpy() == "B")).sum()), "int")
size_distribution = pd.DataFrame([
    {"сессий у пользователя": k, "пользователей": int((sizes == k).sum()),
     "доля кластеров": format_number_p6(float((sizes == k).mean()), "pct1"),
     "доля сессий": format_number_p6(float(sizes[sizes == k].sum() / n_sessions), "pct1")}
    for k in range(1, cluster_max + 1)
])
cluster_table = pd.DataFrame([
    {"показатель": "число кластеров (пользователей)", "значение": format_number_p6(n_clusters, "int")},
    {"показатель": "среднее число сессий на кластер m̄", "значение": format_number_p6(m_bar, "f3")},
    {"показатель": "CV размеров кластеров", "значение": format_number_p6(cluster_cv, "f3")},
    {"показатель": "минимум сессий", "значение": format_number_p6(cluster_min, "int")},
    {"показатель": "максимум сессий", "значение": format_number_p6(cluster_max, "int")},
    {"показатель": "кластеров больше одной сессии", "значение": format_number_p6(clusters_gt1, "int")},
])

# %% Таблица качества данных и сводка шага

quality = pd.DataFrame([
    {"проверка": "точные дубли строк", "что найдено": f"{format_number_p6(dup_rows, 'int')}", "что сделано": "оставлена одна копия",
     "строк затронуто": int(dup_rows)},
    {"проверка": "пользователь в обеих группах", "что найдено": f"{format_number_p6(users_excluded, 'int')}",
     "что сделано": "кластер исключён целиком, обеими группами одинаково", "строк затронуто": int(both_rows)},
    {"проверка": "группа сессии против назначения", "что найдено": f"{format_number_p6(mismatch_rows, 'int')}",
     "что сделано": "расхождение — поломка логирования, эффекты не считаются", "строк затронуто": int(mismatch_rows)},
    {"проверка": "пропуски в ключевых колонках", "что найдено": f"{format_number_p6(missing_cells, 'int')}", "что сделано": "нет",
     "строк затронуто": int(missing_cells)},
    {"проверка": "заказы против журнала", "что найдено": f"{format_number_p6(orders_link_bad, 'int')}", "что сделано": "нет",
     "строк затронуто": int(orders_link_bad)},
    {"проверка": "SRM по кластерам (пользователям)", "что найдено": f"доля B {format_number_p6(share_b_hat, 'pct2')}, p = {format_number_p6(srm_pvalue, 'p3')}",
     "что сделано": srm_verdict, "строк затронуто": 0},
])
group_table = pd.DataFrame([
    {"группа": "A", "пользователи (кластеры)": int(n_a), "сессии (наблюдения)": int(sessions_a),
     "заказы": int(users.loc[users["group"] == "A", "order"].sum()),
     "выручка": int(users.loc[users["group"] == "A", "revenue"].sum()),
     "ошибки оплаты": int(users.loc[users["group"] == "A", "payment_error"].sum()),
     "кластеров с несколькими сессиями": int(users_a_multi)},
    {"группа": "B", "пользователи (кластеры)": int(n_b), "сессии (наблюдения)": int(sessions_b),
     "заказы": int(users.loc[users["group"] == "B", "order"].sum()),
     "выручка": int(users.loc[users["group"] == "B", "revenue"].sum()),
     "ошибки оплаты": int(users.loc[users["group"] == "B", "payment_error"].sum()),
     "кластеров с несколькими сессиями": int(users_b_multi)},
])
display(quality)
display(group_table)
display(size_distribution)
display(cluster_table)
print(f"L1: строк было {format_number_p6(rows_raw, 'int')}, стало {format_number_p6(rows_clean, 'int')}; кластеров {format_number_p6(n_clusters, 'int')} "
      f"(A {format_number_p6(n_a, 'int')}, B {format_number_p6(n_b, 'int')}), наблюдений {format_number_p6(n_sessions, 'int')}; SRM по кластерам "
      f"p = {format_number_p6(srm_pvalue, 'p3')} — {srm_verdict}; на кластер {format_number_p6(m_bar, 'f3')} сессий, CV {format_number_p6(cluster_cv, 'f3')}")
