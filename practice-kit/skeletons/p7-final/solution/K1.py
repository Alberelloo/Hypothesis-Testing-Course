"""Эталон шага K1 «Эффект со снижением дисперсии и спорный guardrail» — каркас p7-final, тип шага estimate.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: таблица «пользователь × группа» (L1), план (D1), проверка критериев (A1).
Артефакт: таблица эффектов по ролям и таблица снижения дисперсии.
Инструменты: z_test_props, z_test_means, ni_test.
Проверки: check/K1.py — counts_match_key, effect_primary_within, variance_reduction_small,
guardrail_one_sided_within, ni_verdict_matches_key.
"""
NUMBERS = (
    "effect_primary",
    "relative_primary",
    "se_plain",
    "ci_primary",
    "p_primary",
    "se_strat",
    "se_cuped",
    "rho_sessions",
    "variance_reduction_strat",
    "variance_reduction_cuped",
    "effect_secondary",
    "ci_secondary",
    "p_secondary",
    "p_secondary_adj",
    "effect_guard",
    "p_guard_one_sided",
    "ni_upper",
    "ni_p",
    "ni_power_actual",
)

is_b = users["group"].to_numpy() == "B"
x_a, x_b = int(users.loc[~is_b, "order"].sum()), int(users.loc[is_b, "order"].sum())

# Основная метрика — z-тест долей без снижения дисперсии
primary = z_test_props(x_a, n_a, x_b, n_b, plan["alpha"])
effect_primary = publish("effect_primary", primary["effect"], "pp2")
relative_primary = publish("relative_primary", primary["relative"], "pct1")
se_plain = publish("se_plain", primary["se"], "f4")
ci_primary = publish("ci_primary", primary["ci"], "ci:pp2")
p_primary = publish("p_primary", primary["p_value"], "p3")

# Стратификация по платформе: эффекты слоёв с весами — долями слоёв в группе A
strata = []
for platform, part in users.groupby("platform"):
    a, b = part[part["group"] == "A"], part[part["group"] == "B"]
    p_a_s, p_b_s = a["order"].mean(), b["order"].mean()
    strata.append((len(a) / n_a, p_b_s - p_a_s,
                   p_a_s * (1.0 - p_a_s) / len(a) + p_b_s * (1.0 - p_b_s) / len(b)))
effect_strat, var_strat = 0.0, 0.0
for weight, effect_s, var_s in strata:
    effect_strat += weight * effect_s
    var_strat += weight * weight * var_s
se_strat = publish("se_strat", math.sqrt(var_strat), "f4")
variance_reduction_strat = publish("variance_reduction_strat", 1.0 - se_strat ** 2 / se_plain ** 2, "pct2")

# CUPED по числу сессий: y − θ·(x − x̄), θ = cov(y, x) / var(x)
y = users["order"].to_numpy(dtype=float)
k = users["sessions"].to_numpy(dtype=float)
theta = np.cov(y, k, ddof=1)[0, 1] / k.var(ddof=1)
y_cuped = y - theta * (k - k.mean())
effect_cuped = y_cuped[is_b].mean() - y_cuped[~is_b].mean()
se_cuped = publish("se_cuped", math.sqrt(y_cuped[is_b].var(ddof=1) / n_b + y_cuped[~is_b].var(ddof=1) / n_a), "f4")
rho_sessions = publish("rho_sessions", float(np.corrcoef(y, k)[0, 1]), "f5")
variance_reduction_cuped = publish("variance_reduction_cuped", 1.0 - se_cuped ** 2 / se_plain ** 2, "pct2")

# Вторичная метрика — среди покупателей, с поправкой внутри объявленного семейства
buyers_a = users.loc[(users["group"] == "A") & (users["order"] == 1), "revenue"]
buyers_b = users.loc[(users["group"] == "B") & (users["order"] == 1), "revenue"]
secondary = z_test_means(buyers_a.mean(), buyers_a.var(ddof=1), len(buyers_a),
                         buyers_b.mean(), buyers_b.var(ddof=1), len(buyers_b), plan["alpha"])
family = int(plan["secondary_family_size"])
effect_secondary = publish("effect_secondary", secondary["effect"], "f2")
ci_secondary = publish("ci_secondary", secondary["ci"], "ci:f2")
p_secondary = publish("p_secondary", secondary["p_value"], "p3")
p_secondary_adj = publish("p_secondary_adj", min(1.0, family * p_secondary), "p3")

# Контрольная метрика — односторонний тест на вред (p-value при H0 с объединённой долей)
# и проверка неухудшения с границей плана (интервал по оценке без объединения)
g_a, g_b = int(users.loc[~is_b, "payment_error"].sum()), int(users.loc[is_b, "payment_error"].sum())
harm = z_test_props(g_a, n_a, g_b, n_b, plan["alpha"], alternative="greater")
ni = ni_test(g_a, n_a, g_b, n_b, plan["ni_margin"], plan["alpha"])
effect_guard = publish("effect_guard", harm["effect"], "pp2")
p_guard_one_sided = publish("p_guard_one_sided", harm["p_value"], "p3")
ni_upper = publish("ni_upper", ni["upper"], "pp3")
ni_p = publish("ni_p", ni["p_ni"], "p3")
ni_power_actual = publish("ni_power_actual",
                          NormalDist().cdf((plan["ni_margin"] - z_one * ni["se"]) / ni["se"]), "pct1")

effects = pd.DataFrame([
    {"метрика": plan["metric_primary"], "роль": "основная", "эффект": effect_primary, "se": se_plain,
     "интервал": f"[{ci_primary[0]:.4f}; {ci_primary[1]:.4f}]", "p-value": p_primary,
     "вердикт": "эффект доказан" if primary["p_value"] < plan["alpha"] and ci_primary[0] > 0 else "не доказан"},
    {"метрика": plan["metric_secondary"] + " (покупатели)", "роль": "вторичная", "эффект": effect_secondary,
     "se": secondary["se"], "интервал": f"[{ci_secondary[0]:.1f}; {ci_secondary[1]:.1f}]",
     "p-value": p_secondary_adj, "вердикт": "эффект доказан" if p_secondary_adj < plan["alpha"] else "не доказан"},
    {"метрика": plan["metric_guard"], "роль": "контрольная", "эффект": effect_guard, "se": ni["se"],
     "интервал": f"верхняя граница {ni_upper:.5f} (B − A = {harm['effect']:+.5f})", "p-value": p_guard_one_sided,
     "вердикт": f"{'вред есть' if p_guard_one_sided < plan['alpha'] else 'вред не доказан'}; "
                f"{'неухудшение доказано' if ni['proven'] else 'неухудшение не доказано'}"},
])
variance_table = pd.DataFrame([
    {"оценка": "без снижения дисперсии", "эффект": effect_primary, "se": se_plain, "корреляция": "—",
     "выигрыш по дисперсии": "—"},
    {"оценка": "стратификация по платформе", "эффект": effect_strat, "se": se_strat, "корреляция": "—",
     "выигрыш по дисперсии": variance_reduction_strat},
    {"оценка": "CUPED по числу сессий", "эффект": effect_cuped, "se": se_cuped, "корреляция": rho_sessions,
     "выигрыш по дисперсии": variance_reduction_cuped},
])
print(f"K1: эффект {effect_primary:+.4f} [{ci_primary[0]:+.4f}; {ci_primary[1]:+.4f}], p = {p_primary:.4f}; "
      f"guardrail {effect_guard:+.5f}, верхняя граница {ni_upper:.5f} против {plan['ni_margin']:.5f} — "
      f"{'неухудшение доказано' if ni['proven'] else 'неухудшение не доказано'} "
      f"(мощность {ni_power_actual:.1%}); CUPED ρ = {rho_sessions:+.3f}")
effects, variance_table
