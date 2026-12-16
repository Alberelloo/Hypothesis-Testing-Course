"""Машинные проверки шага D1 «План последовательного теста» — каркас p4-sequential, тип шага design.

n_fixed_matches_tool  — размер выборки совпадает с инструментом каркаса и разделён по сплиту плана.
window_covers_fixed   — окно в целых неделях покрывает объём фиксированного теста; максимальный объём — поток на дни окна.
boundaries_spend_alpha — трата монотонна и в сумме равна α; границы положительны, последняя не ниже порога фиксированного теста.
power_at_nmax_ok      — мощность при максимальном объёме не ниже плановой; инфляция не меньше единицы и объём с инфляцией влезает в окно.
"""
z_two = NormalDist().inv_cdf(1.0 - alpha / 2.0)

# n_fixed_matches_tool
assert n_fixed == int(sample_size(plan["p_base"], mde_abs, share_b, alpha, power_plan)), "n_fixed_matches_tool: размер не совпадает с инструментом каркаса"
assert n_fixed_a + n_fixed_b == n_fixed and n_fixed_b == math.ceil(n_fixed * share_b), "n_fixed_matches_tool: деление по сплиту не сходится"
assert abs(n_fixed_b / n_fixed - share_b) < 1.0 / n_fixed, "n_fixed_matches_tool: доля B в объёме отличается от сплита плана больше чем на одного пользователя"

# window_covers_fixed
assert days_needed == math.ceil(n_fixed / per_day) and per_day == int(plan["users_per_day"]), "window_covers_fixed: дни фиксированного теста считаны неверно"
assert weeks_window == math.ceil(days_needed / 7) and days_window == 7 * weeks_window, "window_covers_fixed: окно не в целых неделях"
assert n_max == days_window * per_day and n_max >= n_fixed, "window_covers_fixed: максимальный объём не покрывает объём фиксированного теста"
assert n_max - per_day * 7 < n_fixed, "window_covers_fixed: окно больше, чем нужно для объёма фиксированного теста"
assert n_max_a + n_max_b == n_max and n_max_b == math.ceil(n_max * share_b), "window_covers_fixed: максимальный объём не разделён по сплиту"
assert looks == days_window - min_days + 1 == len(t_k) == len(boundaries) == len(boundaries_obf) == len(look_days), \
    "window_covers_fixed: число взглядов не равно дням окна с дня минимальной длительности"
assert math.isclose(float(t_k[-1]), 1.0) and math.isclose(float(t_k[0]), min_days / days_window) and (np.diff(t_k) > 0).all(), \
    "window_covers_fixed: доли информации не идут от первого взгляда до единицы"

# boundaries_spend_alpha
for name, cumulative, bounds in (("O'Brien-Fleming", alpha_obf, boundaries_obf), ("Pocock", alpha_pocock, boundaries_pocock)):
    assert (np.diff(cumulative) > 0).all(), f"boundaries_spend_alpha: трата {name} не монотонна"
    assert math.isclose(float(cumulative[-1]), alpha, abs_tol=1e-12), f"boundaries_spend_alpha: суммарная трата {name} не равна α"
    assert (bounds > 0).all() and bounds[-1] >= z_two, f"boundaries_spend_alpha: последняя граница {name} ниже порога фиксированного теста"
assert math.isclose(float(boundaries_obf[0]), NormalDist().inv_cdf(1.0 - alpha_obf[0] / 2.0), abs_tol=1e-12), \
    "boundaries_spend_alpha: граница первого взгляда O'Brien-Fleming не равна точному квантилю"
assert math.isclose(float(boundaries_pocock[0]), NormalDist().inv_cdf(1.0 - alpha_pocock[0] / 2.0), abs_tol=1e-12), \
    "boundaries_spend_alpha: граница первого взгляда Pocock не равна точному квантилю"
assert boundaries_obf[0] > boundaries_pocock[0], "boundaries_spend_alpha: граница первого взгляда O'Brien-Fleming не строже Pocock"
assert math.isclose(boundaries_obf[0], obf_b_first) and math.isclose(boundaries_pocock[-1], pocock_b_last), "boundaries_spend_alpha: опубликованные границы не совпадают с таблицей"
assert (boundaries == (boundaries_pocock if spending_name == "Pocock" else boundaries_obf)).all(), "boundaries_spend_alpha: границы плана не совпадают с выбранной функцией траты"

# power_at_nmax_ok
assert 0.0 <= power_mcse <= 0.01, "power_at_nmax_ok: MCSE мощности больше допустимой"
assert power_at_nmax + 3 * power_mcse >= power_plan, "power_at_nmax_ok: мощность при максимальном объёме ниже плановой"
assert math.isclose(inflation_factor, hi_if) and 1.0 <= inflation_factor <= 1.6, "power_at_nmax_ok: инфляция вне коридора поиска"
assert n_gst_required == math.ceil(n_fixed * inflation_factor) and n_gst_required <= n_max, "power_at_nmax_ok: объём с инфляцией не влезает в окно"
assert min_days == 7 and min_days < days_window, "power_at_nmax_ok: минимальная длительность не целая неделя внутри окна"
assert tau > 0 and math.isclose(tau, math.sqrt(c_tau / v_max)), "power_at_nmax_ok: τ не согласован с максимальным объёмом"
print("D1: объём фиксированного теста совпадает с инструментом, окно в целых неделях покрывает его, границы тратят α точно, "
      "мощность при максимальном объёме не ниже плановой")
