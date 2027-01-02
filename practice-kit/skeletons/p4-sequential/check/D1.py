"""Машинные проверки шага D1 «План последовательного теста» — каркас p4-sequential, тип design.

plan_window_consistent — фиксированный объём из инструмента; окно из целых недель вмещает его и не длиннее лога;
                         максимальный объём из потока; взгляды ежедневные с минимальной длительности до конца окна,
                         доли информации растут до 1.
boundaries_valid       — первая граница равна квантилю потраченного уровня; границы OBF убывают и не ниже порога
                         фиксированного теста; Pocock почти горизонтальны; потраченное к концу равно уровню; таблица
                         границ построена из массивов.
power_and_inflation    — мощность из траекторий с MCSE; Pocock теряет в мощности; запас выборки — бисекция: слева мощность
                         ниже плановой, справа не ниже; объём, дни и недели запаса — из множителя; вердикт окна согласован.
reserve_consistent     — информация, константа и τ плана всегда-валидного резерва по формулам; граница резерва к концу
                         окна выше последней границы плана.
"""
# plan_window_consistent
assert n_fixed == int(sample_size(p_base, mde_abs, share_b, alpha, power_plan)) and n_fixed_a + n_fixed_b == n_fixed, \
    "plan_window_consistent: фиксированный объём не из инструмента"
assert days_needed == math.ceil(n_fixed / users_per_day) and weeks_window == math.ceil(days_needed / DAYS_PER_WEEK) \
    and days_window == DAYS_PER_WEEK * weeks_window and days_window <= days_total, \
    "plan_window_consistent: окно не целые недели под фиксированный объём или длиннее лога"
assert n_max == int(round(users_per_day * days_window)) and n_max_a + n_max_b == n_max, \
    "plan_window_consistent: максимальный объём не из потока и окна"
assert looks == days_window - min_days + 1 == len(look_days) and look_first == min_days and look_last == days_window, \
    "plan_window_consistent: расписание взглядов не ежедневное от минимальной длительности до конца окна"
assert all(b > a for a, b in zip(t_k, t_k[1:])) and abs(t_k[-1] - 1.0) < 1e-12 and abs(t_k[0] - min_days / days_window) < 1e-12, \
    "plan_window_consistent: доли информации не растут до 1"

# boundaries_valid
assert abs(obf_b_first - _NORM.inv_cdf(1.0 - alpha_spent_first_obf / 2.0)) < 1e-9, \
    "boundaries_valid: первая граница OBF не равна квантилю потраченного уровня"
assert abs(alpha_spent_first_pocock - alpha * math.log(1.0 + (math.e - 1.0) * t_k[0])) < 1e-12, "boundaries_valid: трата Pocock не по формуле"
assert all(b > b_next for b, b_next in zip(boundaries_obf, boundaries_obf[1:])) and boundaries_obf[-1] >= z_fixed, \
    "boundaries_valid: границы OBF не убывают или ниже порога фиксированного теста"
assert boundaries_pocock[0] == pocock_b_min and pocock_b_last > pocock_b_first and pocock_b_last < obf_b_first, \
    "boundaries_valid: границы Pocock не почти горизонтальны"
assert abs(spent_obf[-1] - alpha) < 1e-12 and abs(spent_pocock[-1] - alpha) < 1e-12, "boundaries_valid: к концу потрачено не уровень"
assert len(boundary_table) == looks and list(boundary_table["день"]) == [int(d) for d in look_days] \
    and boundary_table["граница OBF"].tolist() == [f"{b:.2f}" for b in boundaries_obf] \
    and boundary_table["граница Pocock"].tolist() == [f"{b:.2f}" for b in boundaries_pocock], \
    "boundaries_valid: таблица границ не из массивов"
assert boundaries == boundaries_obf, "boundaries_valid: план теста не на границах O'Brien–Fleming"

# power_and_inflation
assert abs(power_mcse - math.sqrt(power_at_nmax * (1.0 - power_at_nmax) / N_PATHS)) < 1e-12, "power_and_inflation: MCSE не из мощности"
assert power_at_nmax >= power_plan - 3.0 * power_mcse and power_pocock_nmax < power_at_nmax \
    and abs(power_gap_pocock - (power_at_nmax - power_pocock_nmax)) < 1e-12, \
    "power_and_inflation: мощность к концу окна ниже плановой или Pocock не теряет"
assert 1.0 <= inflation_factor <= 1.6 and power_if(inflation_factor) >= power_plan and power_if(lo_if) < power_plan \
    and inflation_factor - lo_if < 1e-6, "power_and_inflation: множитель запаса не решает бисекцию"
assert n_gst_required == math.ceil(n_fixed * inflation_factor) and days_gst_required == math.ceil(n_gst_required / users_per_day) \
    and weeks_gst_required == math.ceil(days_gst_required / DAYS_PER_WEEK), "power_and_inflation: объём, дни и недели запаса не из множителя"
assert window_ok == ("окно вмещает запас" if days_window >= days_gst_required else "окно короче запаса"), \
    "power_and_inflation: вердикт окна не согласован с запасом"

# reserve_consistent
assert abs(v_max - 1.0 / (p_bar_max * (1.0 - p_bar_max) * (1.0 / n_max_a + 1.0 / n_max_b))) < 1e-6, "reserve_consistent: V_max не по формуле"
assert abs(c_tau - (math.log(1.0 / alpha ** 2) + math.log(1.0 + math.log(1.0 / alpha ** 2)))) < 1e-12 \
    and abs(tau - math.sqrt(c_tau / v_max)) < 1e-12 and abs(tau_over_mde - tau / mde_abs) < 1e-12, \
    "reserve_consistent: константа или τ резерва не по формулам"
assert abs(msprt_z_max - msprt_radius(v_max, tau, alpha) * math.sqrt(v_max)) < 1e-9 and msprt_z_max > obf_b_last \
    and abs(msprt_vs_obf_last - (msprt_z_max - obf_b_last)) < 1e-12, "reserve_consistent: граница резерва к концу окна не выше плана"
assert len(plan_table) == 11, "reserve_consistent: в таблице плана не 11 строк"

print("D1: окно и взгляды из фиксированного объёма, границы Лана–ДеМетса валидны, мощность и запас из траекторий, "
      "резерв mSPRT по формулам")
