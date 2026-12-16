"""Эталон шага K1 «Оценки и ДИ: value, ratio, перцентиль» — каркас p1-clt-delta, тип шага estimate.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: очищенный журнал и таблица «пользователь × группа» (L1); карта покрытия и помощники (A1); план.
Артефакт: таблица оценок (метрика, A, B, эффект, ДИ, p-value), таблица отношения с двумя SE, таблица перцентиля.
Инструменты: z_test_props, z_test_means, order_stat_quantile, cluster_bootstrap_quantile_ci.
Проверки: check/K1.py — counts_match_key, conversion_matches_key, aov_matches_key, value_metric_consistent,
delta_method_consistent, percentile_ci_brackets.
"""
NUMBERS = (
    "conv_a",
    "conv_b",
    "conv_effect",
    "conv_ci",
    "conv_p",
    "aov_a",
    "aov_b",
    "aov_effect",
    "aov_ci",
    "aov_p",
    "rev_user_a",
    "rev_user_b",
    "rev_user_effect",
    "rev_user_ci",
    "rev_sess_a",
    "rev_sess_b",
    "rev_sess_effect",
    "rev_sess_ci",
    "rev_sess_se_delta",
    "rev_sess_se_naive",
    "q95_a",
    "q95_b",
    "q95_ci_a",
    "q95_ci_b",
    "n_buyers_a",
    "n_buyers_b",
)

alpha = float(plan["alpha"])
u_a = users.loc[users["group"] == "A"]
u_b = users.loc[users["group"] == "B"]
x_a = int(u_a["orders"].sum())
x_b = int(u_b["orders"].sum())

# ---- Основная метрика: доля пользователей с заказом, z-тест для двух долей
primary = z_test_props(x_a, n_a, x_b, n_b, alpha)
conv_a = publish("conv_a", primary["p_a"], "pct2")
conv_b = publish("conv_b", primary["p_b"], "pct2")
conv_effect = publish("conv_effect", primary["effect"], "pp2")
conv_ci = publish("conv_ci", primary["ci"], "ci:pp2")
conv_p = publish("conv_p", primary["p_value"], "p3")

# ---- Средний чек по покупателям: сравнение двух средних инструментом каркаса
buy_a = orders.loc[orders["group"] == "A", "revenue"].astype(float)
buy_b = orders.loc[orders["group"] == "B", "revenue"].astype(float)
n_buyers_a = publish("n_buyers_a", len(buy_a), "int")
n_buyers_b = publish("n_buyers_b", len(buy_b), "int")
aov = z_test_means(float(buy_a.mean()), float(buy_a.var(ddof=1)), len(buy_a),
                   float(buy_b.mean()), float(buy_b.var(ddof=1)), len(buy_b), alpha)
aov_a = publish("aov_a", aov["mean_a"], "f0")
aov_b = publish("aov_b", aov["mean_b"], "f0")
aov_effect = publish("aov_effect", aov["effect"], "f1")
aov_ci = publish("aov_ci", aov["ci"], "ci:f0")
aov_p = publish("aov_p", aov["p_value"], "p3")

# ---- Value-метрика: средняя выручка на пользователя, разность средних по нормальной аппроксимации
value_test = z_test_means(float(u_a["revenue"].mean()), float(u_a["revenue"].var(ddof=1)), n_a,
                          float(u_b["revenue"].mean()), float(u_b["revenue"].var(ddof=1)), n_b, alpha)
rev_user_a = publish("rev_user_a", value_test["mean_a"], "f0")
rev_user_b = publish("rev_user_b", value_test["mean_b"], "f0")
rev_user_effect = publish("rev_user_effect", value_test["effect"], "f1")
rev_user_ci = publish("rev_user_ci", value_test["ci"], "ci:f0")


# ---- Ratio-метрика: выручка на сессию = сумма выручки / сумма сессий.
# Дельта-метод по линейной переменной r_i − R·s_i на уровне пользователя (кластеры).
def ratio_delta_se(frame):
    r = frame["revenue"].to_numpy(dtype=float)
    k = frame["sessions"].to_numpy(dtype=float)
    ratio = float(r.sum() / k.sum())
    z_lin = r - ratio * k
    se = math.sqrt(float(z_lin.var(ddof=1)) / len(r)) / float(k.mean())
    return ratio, se


ratio_a, se_delta_a = ratio_delta_se(u_a)
ratio_b, se_delta_b = ratio_delta_se(u_b)
rev_sess_a = publish("rev_sess_a", ratio_a, "f1")
rev_sess_b = publish("rev_sess_b", ratio_b, "f1")
rev_sess_effect = publish("rev_sess_effect", ratio_b - ratio_a, "f1")
se_delta_diff = math.sqrt(se_delta_a ** 2 + se_delta_b ** 2)
rev_sess_se_delta = publish("rev_sess_se_delta", se_delta_diff, "f2")
rev_sess_ci = publish("rev_sess_ci", (ratio_b - ratio_a - Z * se_delta_diff,
                                      ratio_b - ratio_a + Z * se_delta_diff), "ci:f1")

# Наивная SE по сессиям: каждая сессия — самостоятельное наблюдение, вложенность не учитывается
sess_a = sessions.loc[sessions["group"] == "A", "revenue"].astype(float)
sess_b = sessions.loc[sessions["group"] == "B", "revenue"].astype(float)
se_naive_diff = math.sqrt((float(sess_a.var(ddof=1)) / len(sess_a)) + (float(sess_b.var(ddof=1)) / len(sess_b)))
rev_sess_se_naive = publish("rev_sess_se_naive", se_naive_diff, "f2")

# ---- Верхний перцентиль выручки сессии: точка и кластерный бутстреп по пользователям
mask_a = (users["group"] == "A").to_numpy()
mask_b = (users["group"] == "B").to_numpy()
q95_a = publish("q95_a", order_stat_quantile(sessions.loc[sessions["group"] == "A", "revenue"].to_numpy(dtype=float),
                                             Q_LEVEL), "int")
q95_b = publish("q95_b", order_stat_quantile(sessions.loc[sessions["group"] == "B", "revenue"].to_numpy(dtype=float),
                                             Q_LEVEL), "int")
ci_q_a = cluster_bootstrap_quantile_ci(U[mask_a], counts[mask_a], Q_LEVEL, draws=300, seed=2031)
ci_q_b = cluster_bootstrap_quantile_ci(U[mask_b], counts[mask_b], Q_LEVEL, draws=300, seed=2032)
q95_ci_a = publish("q95_ci_a", ci_q_a, "ci:f0")
q95_ci_b = publish("q95_ci_b", ci_q_b, "ci:f0")

estimates = pd.DataFrame([
    {"метрика": "конверсия в заказ", "A": format_number(conv_a, "pct2"), "B": format_number(conv_b, "pct2"),
     "эффект": format_number(conv_effect, "pp2"), "ДИ": format_number(conv_ci, "ci:pp2"),
     "p-value": format_number(conv_p, "p3")},
    {"метрика": "средний чек, ₽", "A": format_number(aov_a, "f0"), "B": format_number(aov_b, "f0"),
     "эффект": format_number(aov_effect, "f1"), "ДИ": format_number(aov_ci, "ci:f0"),
     "p-value": format_number(aov_p, "p3")},
    {"метрика": "выручка на пользователя, ₽", "A": format_number(rev_user_a, "f0"),
     "B": format_number(rev_user_b, "f0"), "эффект": format_number(rev_user_effect, "f1"),
     "ДИ": format_number(rev_user_ci, "ci:f0"), "p-value": "—"},
    {"метрика": "выручка на сессию, ₽", "A": format_number(rev_sess_a, "f1"), "B": format_number(rev_sess_b, "f1"),
     "эффект": format_number(rev_sess_effect, "f1"), "ДИ": format_number(rev_sess_ci, "ci:f1"), "p-value": "—"},
    {"метрика": "верхний перцентиль сессии, ₽", "A": format_number(q95_a, "int") + " " + format_number(q95_ci_a, "ci:f0"),
     "B": format_number(q95_b, "int") + " " + format_number(q95_ci_b, "ci:f0"), "эффект": "—", "ДИ": "—",
     "p-value": "—"},
])
ratio_table = pd.DataFrame([
    {"группа": g, "выручка на сессию, ₽": format_number(r, "f1"), "SE дельта-метода, ₽": format_number(se_d, "f2"),
     "наивная SE по сессиям, ₽": format_number(se_n, "f2")}
    for g, r, se_d, se_n in (("A", ratio_a, se_delta_a, math.sqrt(float(sess_a.var(ddof=1)) / len(sess_a))),
                             ("B", ratio_b, se_delta_b, math.sqrt(float(sess_b.var(ddof=1)) / len(sess_b))))
])
print(f"K1: конверсия {format_number(conv_a, 'pct2')} → {format_number(conv_b, 'pct2')}, эффект "
      f"{format_number(conv_effect, 'pp2')}, ДИ {format_number(conv_ci, 'ci:pp2')}; средний чек "
      f"{format_number(aov_a, 'f0')} → {format_number(aov_b, 'f0')} ₽; выручка на сессию "
      f"{format_number(rev_sess_a, 'f1')} → {format_number(rev_sess_b, 'f1')} ₽, SE разности дельта-методом "
      f"{format_number(rev_sess_se_delta, 'f2')} ₽ против наивной по сессиям {format_number(rev_sess_se_naive, 'f2')} ₽")
print(estimates.to_string(index=False))
print(ratio_table.to_string(index=False))
print(f"Перцентиль выручки сессии: A {format_number(q95_a, 'int')} ₽ {format_number(q95_ci_a, 'ci:f0')}, "
      f"B {format_number(q95_b, 'int')} ₽ {format_number(q95_ci_b, 'ci:f0')}")
estimates
