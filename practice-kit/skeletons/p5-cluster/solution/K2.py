"""Эталон шага K2 «Сколько кластеров нужно» — каркас p5-cluster, тип шага design.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: размеры кластеров (L1), ICC и DE (K1), план теста (p_base, MDE, сплит, alpha, power).
Артефакт: таблица плана (пользователи/сессии/кластеры) и таблица MDE.
Инструменты: sample_size.
Проверки: check/K2.py — n_plan_matches_tool, de_from_icc, clusters_match_formula, mde_consistency.
"""
NUMBERS = (
    "n_plan_total",
    "n_plan_a",
    "n_plan_b",
    "naive_users_a",
    "naive_users_b",
    "de_sessions_a",
    "de_sessions_b",
    "de_clusters_a",
    "de_clusters_b",
    "mde_plan",
    "mde_current",
    "mde_naive",
)

p_base = float(plan["p_base"])
share_b = float(plan["share_b"])
alpha = float(plan["alpha"])
power = float(plan["power"])
mde_plan_value = float(plan["mde_abs"])

# План на уровне пользователя: объём инструментом и деление по сплиту плана
n_plan_total_value = sample_size(p_base, mde_plan_value, share_b, alpha, power)
n_plan_total = publish("n_plan_total", n_plan_total_value, "int")
n_plan_b_value = math.ceil(n_plan_total_value * share_b)
n_plan_a_value = n_plan_total_value - n_plan_b_value
n_plan_a = publish("n_plan_a", n_plan_a_value, "int")
n_plan_b = publish("n_plan_b", n_plan_b_value, "int")

# Наивный сессионный план: те же сессии на группу, переведённые в пользователей через среднее
naive_users_a = publish("naive_users_a", math.ceil(n_plan_a_value / m_bar), "int")
naive_users_b = publish("naive_users_b", math.ceil(n_plan_b_value / m_bar), "int")

# План с дизайн-эффектом для сессионной копии метрики (ICC равен единице)
de_sessions_a = publish("de_sessions_a", math.ceil(n_plan_a_value * de_unequal), "int")
de_sessions_b = publish("de_sessions_b", math.ceil(n_plan_b_value * de_unequal), "int")
de_clusters_a = publish("de_clusters_a", math.ceil(de_sessions_a / m_bar), "int")
de_clusters_b = publish("de_clusters_b", math.ceil(de_sessions_b / m_bar), "int")


def mde_for_counts(n_a_cur, n_b_cur, p0, level, target_power):
    """MDE, который замечается двусторонним z-тестом с мощностью target_power при данных размерах групп."""
    z_alpha = NormalDist().inv_cdf(1.0 - level / 2.0)
    z_power = NormalDist().inv_cdf(target_power)

    def excess(mde):
        p1 = p0 + mde
        pooled = (n_a_cur * p0 + n_b_cur * p1) / (n_a_cur + n_b_cur)
        se0 = math.sqrt(pooled * (1.0 - pooled) * (1.0 / n_a_cur + 1.0 / n_b_cur))
        se1 = math.sqrt(p0 * (1.0 - p0) / n_a_cur + p1 * (1.0 - p1) / n_b_cur)
        return (mde - z_alpha * se0) / se1 - z_power

    lo, hi = 1e-9, 1.0 - p0 - 1e-9
    for _ in range(100):
        mid = (lo + hi) / 2.0
        if excess(mid) > 0.0:
            hi = mid
        else:
            lo = mid
    return hi


mde_plan = publish("mde_plan", mde_plan_value, "f4")
mde_current = publish("mde_current", mde_for_counts(n_a, n_b, p_base, alpha, power), "f4")
mde_naive = publish("mde_naive", mde_for_counts(sessions_a, sessions_b, p_base, alpha, power), "f4")

plan_table = pd.DataFrame([
    {"план": "пользователи (единица рандомизации)", "сессии A": "—", "сессии B": "—",
     "кластеры A": n_plan_a, "кластеры B": n_plan_b,
     "вывод": "столько пользователей на группу нужно основной метрике"},
    {"план": "наивный сессионный (без DE)", "сессии A": n_plan_a, "сессии B": n_plan_b,
     "кластеры A": naive_users_a, "кластеры B": naive_users_b,
     "вывод": "занижает число пользователей: сессии одного пользователя не независимы"},
    {"план": "сессионная копия с DE", "сессии A": de_sessions_a, "сессии B": de_sessions_b,
     "кластеры A": de_clusters_a, "кластеры B": de_clusters_b,
     "вывод": "DE для неравных размеров при ICC этой метрики"},
])
mde_table = pd.DataFrame([
    {"показатель": "MDE плана", "значение": mde_plan},
    {"показатель": "MDE при текущем числе пользователей", "значение": mde_current},
    {"показатель": "MDE, обещанный наивным сессионным планом", "значение": mde_naive},
])
print(f"K2: объём инструмента {n_plan_total} (A {n_plan_a}, B {n_plan_b}); наивный сессионный план — "
      f"{naive_users_a} и {naive_users_b} пользователей на группу; с DE — {de_clusters_a} и {de_clusters_b} "
      f"кластеров; MDE плана {mde_plan:.4f}, текущий {mde_current:.4f}, наивный {mde_naive:.4f}")
plan_table, mde_table
