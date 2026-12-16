"""Машинные проверки шага D1 «Дизайн пилота: объём, мощность инъекцией и бюджет» — каркас p3-offline, тип шага design.

n_fixed_matches_tool  — объём совпадает с инструментом каркаса и разделён по сплиту плана; выбранный объём равен ему.
design_budget_ok      — дни и недели покрывают объём, бюджет не больше пула записанного лога.
power_injection_ok    — мощность выбранного дизайна инъекцией в пределах трёх MCSE от плановой.
power_bought_by_units — мощность при половинном объёме ниже плановой с учётом MCSE.
sd_history_consistent — SD оценки на истории согласована с теоретической стандартной ошибкой; порог равен MDE плана.
"""
# n_fixed_matches_tool
assert n_fixed == int(sample_size(plan["p_base"], mde_abs, share_b, alpha, power_plan)), "n_fixed_matches_tool: размер не совпадает с инструментом каркаса"
assert n_fixed_a + n_fixed_b == n_fixed and n_fixed_b == math.ceil(n_fixed * share_b), "n_fixed_matches_tool: деление по сплиту не сходится"
assert abs(n_fixed_b / n_fixed - share_b) < 1.0 / n_fixed, "n_fixed_matches_tool: доля B в объёме отличается от сплита плана больше чем на одного пользователя"
assert n_design == n_fixed and n_design_a == n_fixed_a and n_design_b == n_fixed_b, "n_fixed_matches_tool: выбранный дизайн не равен объёму инструмента"

# design_budget_ok
assert days_pool == int(plan["days"]) and per_day == int(plan["users_per_day"]), "design_budget_ok: окно или дневной поток не из плана"
assert days_needed == math.ceil(n_fixed / per_day) and days_needed == math.ceil(n_design / per_day), "design_budget_ok: дни под объём посчитаны неверно"
assert weeks_design == math.ceil(days_needed / 7), "design_budget_ok: недели посчитаны неверно"
assert days_needed <= days_pool and n_fixed <= n_pool, "design_budget_ok: объём не влезает в пул записанного лога"
assert n_pool == len(users) == n_a + n_b, "design_budget_ok: пул не равен таблице пользователей"

# power_injection_ok
assert inject_repeats == 800 and 0.0 <= power_mcse <= 0.1 * power_plan, "power_injection_ok: число повторов или MCSE не годятся"
assert math.isclose(power_mcse, math.sqrt(power_injection * (1.0 - power_injection) / inject_repeats), abs_tol=1e-12), "power_injection_ok: MCSE пересчитана неверно"
assert abs(power_injection - power_plan) <= 3.0 * power_mcse, "power_injection_ok: мощность инъекцией вышла за три MCSE от плановой"

# power_bought_by_units
assert n_half == n_design // 2, "power_bought_by_units: половинный объём посчитан неверно"
assert power_half < power_injection, "power_bought_by_units: половинный объём не теряет мощность"
assert power_half + 3.0 * power_half_mcse < power_plan, "power_bought_by_units: половинный объём не ниже плановой мощности с учётом MCSE"
assert math.isclose(power_half_mcse, math.sqrt(power_half * (1.0 - power_half) / inject_repeats), abs_tol=1e-12), "power_bought_by_units: MCSE половинного объёма пересчитана неверно"

# sd_history_consistent
assert sd_repeats == 800 and sd_aa > 0.0 and se_theory > 0.0, "sd_history_consistent: разброс или теоретическая SE не положительны"
assert abs(sd_aa / se_theory - 1.0) <= 0.1, "sd_history_consistent: SD на истории расходится с теоретической SE больше чем на десятую долю"
assert math.isclose(sd_aa_mcse, sd_aa / math.sqrt(2.0 * (sd_repeats - 1)), abs_tol=1e-12), "sd_history_consistent: MCSE SD пересчитана неверно"
assert breakeven == float(plan["mde_abs"]) and breakeven > 0.0, "sd_history_consistent: порог окупаемости не равен MDE плана"
print("D1: объём совпадает с инструментом, бюджет в пуле, мощность инъекцией в пределах трёх MCSE от плановой, "
      "половинный объём её теряет, разброс на истории согласован с теоретической SE")
