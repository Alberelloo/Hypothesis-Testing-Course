"""Эталон шага K1 «ICC, дизайн-эффект и корректная SE» — каркас p5-cluster, тип шага estimate.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: очищенный журнал, таблица «пользователь × группа» и размеры кластеров из шага L1; план теста.
Артефакт: таблица оценок (пользователь, наивный тест по сессиям, CR1) и таблица ICC/дизайн-эффекта.
Инструменты: z_test_props, ni_test (для шага K3).
Проверки: check/K1.py — counts_match_key, primary_matches_key, icc_de_consistent, naive_vs_correct_level.
"""
NUMBERS = (
    "x_a",
    "x_b",
    "sessions_a",
    "sessions_b",
    "rate_a",
    "rate_b",
    "effect_user",
    "se_user",
    "p_user",
    "ci_user",
    "effect_naive",
    "se_naive",
    "p_naive",
    "ci_naive",
    "effect_cr1",
    "se_cr1",
    "p_cr1",
    "ci_cr1",
    "df_cr1",
    "icc_hat",
    "de_equal",
    "de_unequal",
    "de_empirical",
    "se_ratio",
)

from scipy import stats as scipy_stats

alpha = float(plan["alpha"])

# Основной анализ: единица анализа — пользователь (единица рандомизации)
group_a = users[users["group"] == "A"]
group_b = users[users["group"] == "B"]
x_a = publish("x_a", int(group_a["order"].sum()), "int")
x_b = publish("x_b", int(group_b["order"].sum()), "int")
primary = z_test_props(x_a, n_a, x_b, n_b, alpha)
rate_a = publish("rate_a", float(primary["p_a"]), "pct2")
rate_b = publish("rate_b", float(primary["p_b"]), "pct2")
effect_user = publish("effect_user", float(primary["effect"]), "pp2")
se_user = publish("se_user", float(primary["se"]), "pp2")
p_user = publish("p_user", float(primary["p_value"]), "p3")
ci_user = publish("ci_user", (float(primary["ci"][0]), float(primary["ci"][1])), "ci:pp2")

# Наивный тест по сессиям: исход пользователя приписан каждой его сессии
user_order = users.set_index("user_id")["order"]
session_order_copy = user_order.loc[events["user_id"]].to_numpy(dtype=float)
session_is_b = (events["group"].to_numpy() == "B")
sessions_a = publish("sessions_a", int((~session_is_b).sum()), "int")
sessions_b = publish("sessions_b", int(session_is_b.sum()), "int")
x_na = int(session_order_copy[~session_is_b].sum())
x_nb = int(session_order_copy[session_is_b].sum())
naive = z_test_props(x_na, sessions_a, x_nb, sessions_b, alpha)
effect_naive = publish("effect_naive", float(naive["effect"]), "pp2")
se_naive = publish("se_naive", float(naive["se"]), "pp2")
p_naive = publish("p_naive", float(naive["p_value"]), "p3")
ci_naive = publish("ci_naive", (float(naive["ci"][0]), float(naive["ci"][1])), "ci:pp2")

# ICC сессионной копии исхода: ANOVA по кластерам-пользователям с поправкой на неравные размеры
sess = pd.DataFrame({"user_id": events["user_id"].to_numpy(), "y": session_order_copy})
grouped = sess.groupby("user_id")["y"]
sizes_s = grouped.size()
means_s = grouped.mean()
n_sess = len(sess)
k_sess = len(sizes_s)
grand = float(sess["y"].mean())
msb = float((sizes_s * (means_s - grand) ** 2).sum() / (k_sess - 1))
msw = float(((sess["y"] - grouped.transform("mean")) ** 2).sum() / (n_sess - k_sess))
m0 = float((n_sess - (sizes_s ** 2).sum() / n_sess) / (k_sess - 1))
icc_hat_value = 1.0 if abs(msw) < 1e-12 else float((msb - msw) / (msb + (m0 - 1.0) * msw))
icc_hat = publish("icc_hat", icc_hat_value, "f3")

cluster_sizes = users["sessions"].to_numpy(dtype=float)
m_bar_local = float(cluster_sizes.mean())
cv_local = float(cluster_sizes.std(ddof=0) / m_bar_local)
de_equal = publish("de_equal", 1.0 + (m_bar_local - 1.0) * icc_hat_value, "f3")
de_unequal = publish("de_unequal", 1.0 + ((1.0 + cv_local ** 2) * m_bar_local - 1.0) * icc_hat_value, "f3")

# Кластерно-робастная SE (CR1) для сессионной копии: разность по сессиям, дисперсия по кластерам
is_b_user = (users["group"] == "B").to_numpy()
y_user = users["order"].to_numpy(dtype=float)
k_user = users["sessions"].to_numpy(dtype=float)
G = len(y_user)
N = int(k_user.sum())
n_b_sess = float(k_user[is_b_user].sum())
n_a_sess = float(k_user[~is_b_user].sum())
mean_b_sess = float((k_user * y_user)[is_b_user].sum() / n_b_sess)
mean_a_sess = float((k_user * y_user)[~is_b_user].sum() / n_a_sess)
w = k_user ** 2
S1 = float((w[is_b_user] * (y_user[is_b_user] - mean_b_sess) ** 2).sum())
S0 = S1 + float((w[~is_b_user] * (y_user[~is_b_user] - mean_a_sess) ** 2).sum())
var_cr1 = (S0 + S1 * ((n_a_sess / n_b_sess) ** 2 - 1.0)) / n_a_sess ** 2
var_cr1 = var_cr1 * (G / (G - 1.0)) * ((N - 1.0) / (N - 2.0))
effect_cr1_value = mean_b_sess - mean_a_sess
se_cr1_value = math.sqrt(var_cr1)
df_cr1_value = G - 1
t_crit = float(scipy_stats.t.ppf(1.0 - alpha / 2.0, df_cr1_value))
effect_cr1 = publish("effect_cr1", effect_cr1_value, "pp2")
se_cr1 = publish("se_cr1", se_cr1_value, "pp2")
p_cr1 = publish("p_cr1", float(2.0 * scipy_stats.t.sf(abs(effect_cr1_value / se_cr1_value), df_cr1_value)), "p3")
ci_cr1 = publish(
    "ci_cr1",
    (effect_cr1_value - t_crit * se_cr1_value, effect_cr1_value + t_crit * se_cr1_value),
    "ci:pp2",
)
df_cr1 = publish("df_cr1", int(df_cr1_value), "int")
se_ratio = publish("se_ratio", se_cr1_value / float(naive["se"]), "f3")
de_empirical = publish("de_empirical", (se_cr1_value / float(naive["se"])) ** 2, "f3")

estimates = pd.DataFrame([
    {"метрика": "конверсия в заказ", "единица": "пользователь (основной)", "A": rate_a, "B": rate_b,
     "эффект": effect_user, "SE": se_user, "интервал": ci_user, "p-value": p_user},
    {"метрика": "конверсия, приписанная сессиям", "единица": "сессия (наивный)", "A": naive["p_a"], "B": naive["p_b"],
     "эффект": effect_naive, "SE": se_naive, "интервал": ci_naive, "p-value": p_naive},
    {"метрика": "конверсия, приписанная сессиям", "единица": "пользователь (CR1)", "A": naive["p_a"], "B": naive["p_b"],
     "эффект": effect_cr1, "SE": se_cr1, "интервал": ci_cr1, "p-value": p_cr1},
])
design_effect_table = pd.DataFrame([
    {"показатель": "ICC сессионной копии", "значение": icc_hat},
    {"показатель": "среднее число сессий на пользователя", "значение": m_bar_local},
    {"показатель": "CV размеров кластеров", "значение": cv_local},
    {"показатель": "DE при равных размерах", "значение": de_equal},
    {"показатель": "DE при неравных размерах", "значение": de_unequal},
    {"показатель": "эмпирический DE (SE CR1 / SE наивная)^2", "значение": de_empirical},
])
print(f"K1: на пользователя эффект {effect_user:.4f} (p {p_user:.4f}), наивный по сессиям {effect_naive:.4f} "
      f"(p {p_naive:.4f}), CR1 SE {se_cr1:.4f} (p {p_cr1:.4f}); ICC {icc_hat:.3f}, DE равных {de_equal:.3f}, "
      f"DE неравных {de_unequal:.3f}, эмпирический DE {de_empirical:.3f}, SE CR1/SE наивная {se_ratio:.3f}")
estimates, design_effect_table
