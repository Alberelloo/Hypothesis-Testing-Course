"""Машинные проверки шага A1 «Критерии до анализа» — каркас p7-final, тип шага validate.

fpr_within                   — доли ложных срабатываний обеих метрик в пределах трёх MCSE от уровня значимости.
ni_rate_matches_theory       — доля пересплитов с доказанным неухудшением совпадает с формулой в пределах трёх MCSE.
ni_size_matches_simulation   — на объёме из формулы симуляция даёт плановую мощность в пределах трёх MCSE.
"""
# fpr_within
assert aa_repeats >= 100, "fpr_within: число повторов слишком мало для оценки доли"
assert fpr_primary_mcse < plan["alpha"] / 10 and fpr_revenue_mcse < plan["alpha"] / 10, \
    "fpr_within: точность MCSE недостаточна — увеличьте число повторов"
assert rejects_primary / aa_repeats == fpr_primary and rejects_revenue / aa_repeats == fpr_revenue, \
    "fpr_within: доли не соответствуют счётчикам отказов"
assert abs(fpr_primary - plan["alpha"]) <= 3 * fpr_primary_mcse, \
    "fpr_within: доля ложных срабатываний основной метрики вне трёх MCSE от уровня значимости"
assert abs(fpr_revenue - plan["alpha"]) <= 3 * fpr_revenue_mcse, \
    "fpr_within: доля ложных срабатываний вторичной метрики вне трёх MCSE от уровня значимости"
assert len(p_values_primary) == aa_repeats and 0.0 <= min(p_values_primary) and max(p_values_primary) <= 1.0, \
    "fpr_within: p-value пересплитов не сохранены или вне [0, 1]"

# ni_rate_matches_theory
assert ni_proven / aa_repeats == ni_rate_aa, "ni_rate_matches_theory: доля не соответствует счётчику"
assert abs(ni_rate_aa - ni_power_theory) <= 3 * ni_rate_aa_mcse, \
    "ni_rate_matches_theory: мощность неухудшения по пересплитам расходится с формулой"
se_check = math.sqrt(guard_rate_pooled * (1.0 - guard_rate_pooled) * (1.0 / n_a + 1.0 / n_b))
assert math.isclose(ni_power_theory, NormalDist().cdf((plan["ni_margin"] - NormalDist().inv_cdf(1.0 - plan["alpha"]) * se_check) / se_check), rel_tol=1e-9), \
    "ni_rate_matches_theory: формула мощности неухудшения даёт другое число"

# ni_size_matches_simulation — симуляция биномиальной схемы на объёме из формулы (свой сид, не зависящий от пересплитов)
p = float(err.sum()) / len(err)
rng_ni = np.random.default_rng(2026)
repeats = 2000
x_a = rng_ni.binomial(n_ni_a, p, size=repeats)
x_b = rng_ni.binomial(n_ni_b, p, size=repeats)
p_a, p_b = x_a / n_ni_a, x_b / n_ni_b
se_sim = np.sqrt(p_a * (1.0 - p_a) / n_ni_a + p_b * (1.0 - p_b) / n_ni_b)
upper_sim = (p_b - p_a) + z_one * se_sim
sim_power = float((upper_sim <= plan["ni_margin"]).mean())
mcse_sim = math.sqrt(plan["power"] * (1.0 - plan["power"]) / repeats)
assert abs(sim_power - plan["power"]) <= 3 * mcse_sim, \
    f"ni_size_matches_simulation: на объёме {n_ni_plan} симуляция даёт мощность {sim_power:.3f} вне трёх MCSE от плана"
z_power = NormalDist().inv_cdf(plan["power"])
n_exact = guard_rate_pooled * (1.0 - guard_rate_pooled) * (1.0 / float(plan["share_b"]) + 1.0 / (1.0 - float(plan["share_b"]))) \
    * ((z_one + z_power) / plan["ni_margin"]) ** 2
assert n_ni_plan == math.ceil(n_exact), "ni_size_matches_simulation: объём под неухудшение не соответствует формуле"
assert n_ni_a + n_ni_b == n_ni_plan and n_ni_b == math.ceil(n_ni_plan * float(plan["share_b"])), \
    "ni_size_matches_simulation: объём под неухудшение не разделён по сплиту плана"
print(f"A1: FPR в норме; мощность неухудшения по пересплитам {ni_rate_aa:.3f} против формулы {ni_power_theory:.3f}; "
      f"симуляция на объёме {n_ni_plan}: {sim_power:.3f}")
