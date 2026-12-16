"""Эталон шага A1 «Критерии до анализа» — каркас p7-final, тип шага validate.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: таблица «пользователь × группа» (L1), план (D1).
Артефакт: таблица проверки критериев (критерий, повторы, доля, цель, MCSE, вывод), мощность неухудшения
по формуле и по пересплитам, объём под плановую мощность неухудшения.
Инструменты: z_test_props, z_test_means, ni_test.
Проверки: check/A1.py — fpr_within, ni_rate_matches_theory, ni_size_matches_simulation.
"""
NUMBERS = (
    "aa_repeats",
    "fpr_primary",
    "fpr_primary_mcse",
    "fpr_revenue",
    "fpr_revenue_mcse",
    "ni_rate_aa",
    "ni_rate_aa_mcse",
    "guard_rate_pooled",
    "ni_power_theory",
    "n_ni_plan",
    "n_ni_a",
    "n_ni_b",
    "ni_days_needed",
    "ni_weeks_needed",
)

aa_repeats = publish("aa_repeats", 2000, "int")
conv = users["order"].to_numpy(dtype=np.int64)
err = users["payment_error"].to_numpy(dtype=np.int64)
rev = users["revenue"].to_numpy(dtype=float)

# A/A пересплитом: метка группы рисуется заново и не зависит от исходов — на одних данных это план «эффекта нет»
rng = np.random.default_rng(2026)
rejects_primary, rejects_revenue, ni_proven = 0, 0, 0
p_values_primary = []
for _ in range(aa_repeats):
    lab = rng.random(len(users)) < share_b
    a, b = ~lab, lab
    n_a_r, n_b_r = int(a.sum()), int(b.sum())
    primary = z_test_props(int(conv[a].sum()), n_a_r, int(conv[b].sum()), n_b_r, plan["alpha"])
    p_values_primary.append(primary["p_value"])
    rev_a, rev_b = rev[a], rev[b]
    secondary = z_test_means(rev_a.mean(), rev_a.var(ddof=1), n_a_r, rev_b.mean(), rev_b.var(ddof=1), n_b_r,
                             plan["alpha"])
    ni = ni_test(int(err[a].sum()), n_a_r, int(err[b].sum()), n_b_r, plan["ni_margin"], plan["alpha"])
    rejects_primary += int(primary["p_value"] < plan["alpha"])
    rejects_revenue += int(secondary["p_value"] < plan["alpha"])
    ni_proven += int(ni["proven"])

fpr_primary = publish("fpr_primary", rejects_primary / aa_repeats, "pct1")
fpr_primary_mcse = publish("fpr_primary_mcse", math.sqrt(plan["alpha"] * (1.0 - plan["alpha"]) / aa_repeats), "pct2")
fpr_revenue = publish("fpr_revenue", rejects_revenue / aa_repeats, "pct1")
fpr_revenue_mcse = publish("fpr_revenue_mcse", math.sqrt(plan["alpha"] * (1.0 - plan["alpha"]) / aa_repeats), "pct2")
ni_rate_aa = publish("ni_rate_aa", ni_proven / aa_repeats, "pct1")
ni_rate_aa_mcse = publish("ni_rate_aa_mcse", math.sqrt(ni_rate_aa * (1.0 - ni_rate_aa) / aa_repeats), "pct2")

# Мощность неухучшения при отсутствии вреда — по формуле: P(оценка + z·se ≤ граница) = Φ(граница/se − z)
guard_rate_pooled = publish("guard_rate_pooled", float(err.sum()) / len(err), "pct2")
se_g = math.sqrt(guard_rate_pooled * (1.0 - guard_rate_pooled) * (1.0 / n_a + 1.0 / n_b))
z_one = NormalDist().inv_cdf(1.0 - plan["alpha"])
ni_power_theory = publish("ni_power_theory", NormalDist().cdf((plan["ni_margin"] - z_one * se_g) / se_g), "pct1")

# Объём под плановую мощность неухудшения при отсутствии вреда: se ≤ граница / (z_α + z_мощности)
z_power = NormalDist().inv_cdf(plan["power"])
n_ni_exact = guard_rate_pooled * (1.0 - guard_rate_pooled) * (1.0 / share_b + 1.0 / (1.0 - share_b)) \
    * ((z_one + z_power) / plan["ni_margin"]) ** 2
n_ni_plan = publish("n_ni_plan", math.ceil(n_ni_exact), "int")
n_ni_b = publish("n_ni_b", math.ceil(n_ni_plan * share_b), "int")
n_ni_a = publish("n_ni_a", n_ni_plan - n_ni_b, "int")
ni_days_needed = publish("ni_days_needed", math.ceil(n_ni_plan / int(plan["users_per_day"])), "int")
ni_weeks_needed = publish("ni_weeks_needed", math.ceil(ni_days_needed / 7), "int")

criteria_check = pd.DataFrame([
    {"критерий": "основная метрика, z-тест долей", "повторы": aa_repeats, "доля": fpr_primary,
     "цель плана": plan["alpha"], "MCSE": fpr_primary_mcse, "вывод": "годится" if abs(fpr_primary - plan["alpha"]) <= 3 * fpr_primary_mcse else "не годится"},
    {"критерий": "вторичная метрика среди покупателей, сравнение средних", "повторы": aa_repeats, "доля": fpr_revenue,
     "цель плана": plan["alpha"], "MCSE": fpr_revenue_mcse, "вывод": "годится" if abs(fpr_revenue - plan["alpha"]) <= 3 * fpr_revenue_mcse else "не годится"},
    {"критерий": "неухудшение: доля пересплитов с доказанным неухудшением", "повторы": aa_repeats, "доля": ni_rate_aa,
     "цель плана": ni_power_theory, "MCSE": ni_rate_aa_mcse, "вывод": "совпадает с формулой" if abs(ni_rate_aa - ni_power_theory) <= 3 * ni_rate_aa_mcse else "расходится с формулой"},
])
ni_size_table = pd.DataFrame([
    {"величина": "мощность неухудшения по формуле при объёме теста", "значение": ni_power_theory},
    {"величина": "мощность неухудшения по пересплитам", "значение": ni_rate_aa},
    {"величина": "объём под плановую мощность неухудшения", "значение": f"{n_ni_plan} (A {n_ni_a}, B {n_ni_b})"},
    {"величина": "дней потока / недель", "значение": f"{ni_days_needed} / {ni_weeks_needed}"},
])
histogram, bins = np.histogram(p_values_primary, bins=10)
print(f"A1: FPR первичной {fpr_primary:.3f} ± {3 * fpr_primary_mcse:.3f}, вторичной {fpr_revenue:.3f}; "
      f"неухудшение доказано на {ni_rate_aa:.1%} пересплитов (формула {ni_power_theory:.1%}); "
      f"объём под мощность {n_ni_plan} пользователей — {ni_weeks_needed} недель")
print("p-value первичной по децилям:", histogram.tolist())
criteria_check, ni_size_table
