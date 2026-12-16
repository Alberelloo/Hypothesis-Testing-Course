"""Машинные проверки шага K1 «Прогон логов по дням и остановка» — каркас p4-sequential, тип шага estimate.

stop_day_matches_replay — день пересечения, день неухудшения и день остановки совпадают с независимым проходом по таблице.
full_log_matches_key    — объёмы групп и эффект по всему логу совпадают с ключом кейса.
intervals_consistent    — в день остановки |z| не ниже границы; повторный интервал шире наивного, всегда-валидный не уже повторного.
guardrail_follows_rule  — верхняя граница по контрольной метрике равна текущему минимуму, день неухудшения — первый с границей не выше плана.
"""
# stop_day_matches_replay
chk_days, chk_cross = [], []
for d in range(1, days_total + 1):
    part = users[users["day"] <= d]
    a = part[part["group"] == "A"]
    b = part[part["group"] == "B"]
    pooled = part["order"].mean()
    chk_days.append((b["order"].mean() - a["order"].mean()) /
                    math.sqrt(pooled * (1.0 - pooled) * (1.0 / len(a) + 1.0 / len(b))))
    if min_days <= d <= days_window and abs(chk_days[-1]) >= boundaries[d - min_days]:
        chk_cross.append(d)
assert np.allclose(chk_days, z_k, atol=1e-12), "stop_day_matches_replay: траектория z не совпадает с независимым проходом"
assert cross_day == (min(chk_cross) if chk_cross else days_window), "stop_day_matches_replay: день пересечения не совпадает с повторным проходом"
assert stop_day_gst == cross_day and cross_day >= min_days, "stop_day_matches_replay: остановка по границе раньше минимальной длительности"
assert ni_day <= stop_day, "stop_day_matches_replay: неухудшение доказано позже дня остановки"
assert stop_day == max(stop_day_gst, min(ni_day, days_total)) or stop_day == days_window, \
    "stop_day_matches_replay: день остановки не равен более позднему из условий правила"
assert stop_day >= min_days and stop_day <= days_window, "stop_day_matches_replay: день остановки вне окна или раньше минимальной длительности"

# full_log_matches_key
assert int(cum["n_a"].iloc[-1]) == key["n_a"] and int(cum["n_b"].iloc[-1]) == key["n_b"], "full_log_matches_key: объёмы групп не совпадают с ключом"
assert int(cum["x_a"].iloc[-1]) == key["x_a"] and int(cum["x_b"].iloc[-1]) == key["x_b"], "full_log_matches_key: заказы не совпадают с ключом"
assert abs(effect_full - key["effect_primary"]) < 1e-9, "full_log_matches_key: эффект по всему логу не совпадает с ключом"
assert abs(cum_g["эффект"].iloc[-1] - key["effect_guard"]) < 1e-9, "full_log_matches_key: эффект контрольной метрики не совпадает с ключом"

# intervals_consistent
assert crossed_k[s], "intervals_consistent: в день остановки граница не пересечена"
assert abs(z_stop) >= b_stop and abs(z_stop - chk_days[s]) < 1e-12, "intervals_consistent: z не соответствует независимому проходу"
assert ci_repeat_stop[0] <= ci_naive_stop[0] and ci_repeat_stop[1] >= ci_naive_stop[1], "intervals_consistent: повторный интервал не шире наивного"
assert ci_cs_stop[0] <= ci_repeat_stop[0] and ci_cs_stop[1] >= ci_repeat_stop[1], "intervals_consistent: всегда-валидный интервал уже повторного"
assert ci_repeat_stop[0] > 0.0 and 0.0 <= p_always_stop <= 1.0, "intervals_consistent: повторный интервал накрывает ноль или всегда-валидный p вне [0, 1]"
assert math.isclose(optimism_se, (effect_stop - effect_at_nmax) / se_stop), "intervals_consistent: завышение пересчитано неверно"

# guardrail_follows_rule
assert math.isclose(ni_upper_stop, float(upper_run[s])), "guardrail_follows_rule: верхняя граница не равна текущему минимуму"
assert ni_upper_stop == min(upper_g[:s + 1]), "guardrail_follows_rule: текущий минимум границы не совпадает с проходом по дням"
first_ni = days_total
for day in range(days_total):
    if upper_run[day] <= ni_margin:
        first_ni = day + 1
        break
assert ni_day == first_ni, "guardrail_follows_rule: день неухудшения — не первый день с границей не выше плана"
assert ni_upper_stop <= ni_margin, "guardrail_follows_rule: к дню остановки неухудшение не доказано"
assert harm_day == 0 or harm_day > stop_day, "guardrail_follows_rule: сигнал вреда сработал не позже остановки"
print("K1: дни пересечения, неухудшения и остановки совпадают с повторным проходом; объёмы и эффект по всему логу — с ключом; "
      "интервалы согласованы; контрольная метрика следует правилу")
