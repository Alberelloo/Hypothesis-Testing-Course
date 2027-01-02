"""Машинные проверки шага K1 «Оценка по плану взглядов» — каркас p4-sequential, тип estimate.

trajectory_consistent — траектория по всем дням лога; накопленные объёмы из дневной сетки; конец лога совпадает с truth.json
                        (эффект, Z полной выборки); границы стоят только на днях взглядов и равны плану.
crossing_logic        — маска пересечения = |Z| ≥ граница на днях взглядов; день пересечения — первый или нуль; числа и
                        вердикт пересечения — из таблицы взглядов.
guard_logic           — верхняя граница = эффект + радиус mSPRT с 2α; неухудшение = граница ≤ ni_margin на взглядах;
                        вред = ln Λ ≥ ln(2/α) при положительном эффекте; дни и вердикты — из массивов.
stop_logic            — остановка = пересечение ∧ неухудшение ∧ нет вреда на одном взгляде; день — первый такой или конец
                        окна; выполненные условия и вердикты согласованы.
intervals_consistent  — наивный, повторный и всегда-валидный интервалы по формулам; всегда-валидный p — по максимуму ln Λ
                        до дня остановки; «если бы ждали» — конец окна и весь лог; оптимизм — разница в SE.
decision_consistent   — решение по инструменту из четырёх условий; заказы в день — эффект и низ повторного интервала × поток.
"""
KEY = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
OBS = KEY["observed"]

# trajectory_consistent
assert len(traj) == days_total and list(traj["день"]) == list(range(1, days_total + 1)), "trajectory_consistent: траектория не по всем дням"
assert traj["n"].tolist() == daily_grid["накоплено всего"].tolist(), "trajectory_consistent: накопленные объёмы не из дневной сетки"
assert abs(float(traj["эффект"].iloc[-1]) - OBS["effect_primary"]) < 1e-9 and abs(float(traj["z"].iloc[-1]) - OBS["z_primary"]) < 1e-6, \
    "trajectory_consistent: конец лога не совпадает с truth.json"
assert traj["граница"].notna().sum() == looks and np.allclose(traj["граница"].dropna().to_numpy(), boundaries), \
    "trajectory_consistent: границы не только на днях взглядов или не равны плану"
assert abs(float(traj["n"].iloc[days_window - 1]) - n_window) < 1e-9 and abs(float(traj_g["n"].iloc[days_window - 1]) - n_window) < 1e-9, \
    "trajectory_consistent: объём к концу окна не из A1"

# crossing_logic
assert np.array_equal(crossed_mask, np.abs(traj["z"].to_numpy()[look_days - 1]) >= np.asarray(boundaries)), "crossing_logic: маска не из |Z| ≥ b"
assert cross_day == (int(look_days[crossed_mask.argmax()]) if primary_crossed else 0) and primary_crossed == bool(crossed_mask.any()), \
    "crossing_logic: день пересечения не первый или нуль"
ref_day = cross_day if primary_crossed else days_window
assert abs(z_cross - float(traj["z"].iloc[ref_day - 1])) < 1e-12 and abs(b_cross - boundaries[cross_idx]) < 1e-12, \
    "crossing_logic: Z или граница пересечения не из таблицы взглядов"
assert cross_verdict == (f"граница пересечена в день {cross_day}" if primary_crossed else "граница не пересечена за окно"), \
    "crossing_logic: вердикт пересечения не согласован"
assert msprt_day == int(next((i + 1 for i, ll in enumerate(log_lambda_primary) if ll >= math.log(1.0 / alpha)), 0)), \
    "crossing_logic: день mSPRT не из последовательности ln Λ"

# guard_logic
assert np.allclose(upper_g, traj_g["эффект"].to_numpy() + np.asarray([msprt_radius(float(v), tau_g, 2.0 * alpha) for v in traj_g["V"]])), \
    "guard_logic: верхняя граница не эффект + радиус с 2α"
assert np.array_equal(ni_mask, np.asarray([upper_g[d - 1] <= ni_margin for d in look_days])), "guard_logic: маска неухудшения не по границе ≤ ni_margin"
assert ni_day == (int(look_days[ni_mask.argmax()]) if ni_mask.any() else 0) and ni_verdict == (
    f"неухудшение доказано в день {ni_day}" if ni_mask.any() else "неухудшение не доказано за окно"), "guard_logic: день или вердикт неухудшения"
assert harm_day == int(harm_looks[0]) if len(harm_looks) else harm_day == 0, "guard_logic: день вреда не первый с ln Λ ≥ порога"
assert abs(harm_threshold - math.log(2.0 / alpha)) < 1e-12 and harm_verdict == (
    f"тест на вред сработал в день {harm_day}" if len(harm_looks) else "тест на вред не сработал за окно"), "guard_logic: порог или вердикт вреда"
assert abs(ni_upper_stop - upper_g[stop_day - 1]) < 1e-12 and abs(g_radius_stop - (ni_upper_stop - effect_g_stop)) < 1e-9, \
    "guard_logic: граница и радиус контрольной метрики в день остановки не из массивов"

# stop_logic
assert np.array_equal(ready, crossed_mask & ni_mask & np.asarray([d not in set(harm_looks) for d in look_days])), "stop_logic: маска остановки не из трёх условий"
assert stop_day == int(look_days[ready.argmax()] if ready.any() else look_days[-1]) and stopped_early == int(bool(ready.any())), \
    "stop_logic: день остановки не первый готовый или не конец окна"
assert ni_ok == bool(ni_mask[stop_pos]) and effect_positive == (effect_stop > 0.0) and harm_ok == (len(harm_looks) == 0), \
    "stop_logic: условия в день остановки не из массивов"
assert stop_verdict == (f"тест остановлен в день {stop_day}" if stopped else f"до конца окна условия не выполнены, отчёт на {stop_day}-й день"), \
    "stop_logic: вердикт остановки не согласован"
assert int(row_stop["n"]) == n_stop == n_stop_a + n_stop_b and n_stop == int(daily_grid["накоплено всего"].iloc[stop_day - 1]), \
    "stop_logic: объём в день остановки не из сетки"

# intervals_consistent
assert abs(ci_naive_stop_hi - ci_naive_stop_lo - 2.0 * z_fixed * se_stop) < 1e-12 \
    and abs(ci_repeat_stop_hi - ci_repeat_stop_lo - 2.0 * b_stop * se_stop) < 1e-12 \
    and abs(ci_cs_stop_hi - ci_cs_stop_lo - 2.0 * radius_cs_stop) < 1e-12 \
    and abs(radius_cs_stop - msprt_radius(float(row_stop["V"]), tau, alpha)) < 1e-9, "intervals_consistent: интервалы не по формулам"
assert abs((ci_naive_stop_lo + ci_naive_stop_hi) / 2.0 - effect_stop) < 1e-12 and abs((ci_repeat_stop_lo + ci_repeat_stop_hi) / 2.0 - effect_stop) < 1e-12 \
    and abs((ci_cs_stop_lo + ci_cs_stop_hi) / 2.0 - effect_stop) < 1e-12, "intervals_consistent: интервалы не центрированы на оценке"
assert ci_repeat_stop_lo <= ci_naive_stop_lo <= ci_naive_stop_hi <= ci_repeat_stop_hi <= ci_cs_stop_hi, \
    "intervals_consistent: интервалы не вложены (наивный ⊂ повторный ⊂ всегда-валидный)"
assert abs(p_always_stop - math.exp(-max(log_lambda_primary[: int(stop_day)]))) < 1e-12 and p_always_stop == min(1.0, p_always_stop), \
    "intervals_consistent: всегда-валидный p не по максимуму ln Λ до дня остановки"
assert abs(effect_at_nmax - float(traj["эффект"].iloc[days_window - 1])) < 1e-12 and abs(ci_at_nmax_lo - (effect_at_nmax - boundaries[-1] * se_at_nmax)) < 1e-12 \
    and abs(effect_full - float(traj["эффект"].iloc[-1]) - 0.0) < 1e-12 and abs(ci_full_lo - (effect_full - z_fixed * se_full)) < 1e-12, \
    "intervals_consistent: «если бы ждали» не из траектории"
assert abs(optimism_se - (effect_stop - effect_at_nmax) / se_stop) < 1e-12 and optimism_phrase == (
    "оценка на остановке выше оценки конца окна" if optimism_se > 0 else "оценка на остановке не выше оценки конца окна"), \
    "intervals_consistent: оптимизм не по формуле"

# decision_consistent
ni_result_expected = {"proven": ni_ok, "upper": ni_upper_stop, "margin": ni_margin, "day": ni_day}
assert decision == apply_decision_rule_sequential(primary_crossed and stopped, effect_positive, ni_result_expected, not harm_ok), \
    "decision_consistent: решение не из инструмента"
assert (decision == "rollout") == (stopped and effect_positive and ni_ok and harm_ok), "decision_consistent: rollout не равен четырём условиям"
assert abs(effect_point_daily - effect_stop * users_per_day) < 1e-9 and abs(effect_lb_daily - ci_repeat_stop_lo * users_per_day) < 1e-9, \
    "decision_consistent: заказы в день не из эффекта и низа интервала"
assert len(estimates_table) == 3 and len(decision_table) == 6, "decision_consistent: таблицы не того размера"

print("K1: траектория и конец лога сходятся с truth.json, пересечение, неухудшение, вред и день остановки — из массивов; "
      "интервалы по формулам; решение по инструменту из четырёх условий")
