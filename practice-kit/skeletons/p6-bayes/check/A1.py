"""Машинные проверки шага A1 «Чувствительность к приору» — каркас p6-bayes, тип шага validate.

p_gt_a_exact_matches_key  — точная сумма совпадает с независимой квадратурой; P(B > A) + P(A > B) = 1;
                            разность потерь вариантов равна разности апостериорных средних (тождество).
mc_within_mcse            — Монте-Карло в пределах четырёх MCSE и одного сэмпла от точного значения.
same_decision_matches_key — решение по правилу плана совпадает с пересчётом по квадратуре; флаг «решение одно» верен.
"""
# ---- счётчики: очистка и срезы складываются
assert rows_raw > rows_after_dups > rows_clean and users_excluded > 0, "p_gt_a_exact_matches_key: правила очистки ничего не нашли"
assert mismatch_rows == 0, "p_gt_a_exact_matches_key: группа события расходится с назначением — эффекты не считаются"
assert not events.duplicated().any(), "p_gt_a_exact_matches_key: в чистых событиях остались дубли"
assert events.groupby("user_id")["group"].nunique().max() == 1, "p_gt_a_exact_matches_key: пользователь остался в двух группах"
final_users = events.groupby("user_id", as_index=False).agg(group=("group", "first"), order=("order", "max"))
assert n_final_a + n_final_b == len(final_users) == events["user_id"].nunique(), "p_gt_a_exact_matches_key: итоговый срез не покрывает всех пользователей"
assert int((final_users["group"] == "A").sum()) == n_final_a and int((final_users["group"] == "B").sum()) == n_final_b, \
    "p_gt_a_exact_matches_key: размеры групп итогового среза не совпадают с таблицей пользователей"
early_users = final_users[final_users["user_id"].isin(events.loc[events["day_no"] <= early_day, "user_id"])]
assert len(early_users) == n_early_a + n_early_b, "p_gt_a_exact_matches_key: ранний срез не совпадает с сессиями первого дня"
assert n_early_a <= n_final_a and n_early_b <= n_final_b and x_early_a <= x_final_a and x_early_b <= x_final_b, \
    "p_gt_a_exact_matches_key: ранний срез не вложен в итоговый"

# p_gt_a_exact_matches_key
assert len(sens) == len(sens_table) == len(PRIORS) * len(SLICES), "p_gt_a_exact_matches_key: не все пары «срез × приор» посчитаны"
# Условие до всякого апостериора: сплит не сломан (SRM не ниже порога плана), иначе апостериор считать нельзя
assert srm_pvalue >= float(plan["srm_threshold"]) and srm_p(n_final_a, n_final_b, float(plan["share_b"])) == srm_pvalue, \
    "p_gt_a_exact_matches_key: SRM ниже порога плана или p-value SRM пересчитан неверно"
max_pq = 0.0
for pair in sens:
    row = sens[pair]
    assert 0.0 <= row["p_exact"] <= 1.0 and 0.0 <= row["p_mc"] <= 1.0, "p_gt_a_exact_matches_key: вероятность вне [0, 1]"
    assert abs(row["p_exact"] - row["p_quad"]) <= 1e-6, "p_gt_a_exact_matches_key: сумма и квадратура для P(B > A) разошлись"
    assert abs(row["p_exact"] + p_gt_sum(row["a_post_b"], row["b_post_b"], row["a_post_a"], row["b_post_a"]) - 1.0) <= 1e-9, \
        "p_gt_a_exact_matches_key: P(B > A) + P(A > B) ≠ 1"
    # Квадратура — контроль реализации: хвосты бета-функции в ней известны с относительной точностью ~1e-9, а подынтегральное
    # выражение потерь — разность близких чисел, поэтому допуск относительный 1e-4 (ошибка реализации была бы порядка самих потерь)
    assert abs(row["loss"] - row["loss_quad"]) <= 1e-12 + 1e-4 * row["loss"], "p_gt_a_exact_matches_key: сумма и квадратура для потерь разошлись"
    loss_other = expected_loss_sum(row["a_post_b"], row["b_post_b"], row["a_post_a"], row["b_post_a"])
    mean_diff = beta_mean(row["a_post_b"], row["b_post_b"]) - beta_mean(row["a_post_a"], row["b_post_a"])
    assert abs((loss_other - row["loss"]) - mean_diff) <= 1e-10 * max(1.0, abs(mean_diff)), \
        "p_gt_a_exact_matches_key: разность потерь L(A) − L(B) не равна разности апостериорных средних B и A"
    assert row["loss"] >= -1e-12 and row["loss_rub"] == row["loss"] * value_per_order * horizon_users, \
        "p_gt_a_exact_matches_key: потери отрицательны или не переведены в рубли"
    x_a_key, n_a_key = (x_early_a, n_early_a) if pair[0] == "ранний" else (x_final_a, n_final_a)
    assert row["a_post_a"] == PRIORS[pair[1]][0] + x_a_key and row["b_post_a"] == PRIORS[pair[1]][1] + n_a_key - x_a_key, \
        "p_gt_a_exact_matches_key: апостериорные параметры не равны Beta(a + x, b + n − x)"
    max_pq = max(max_pq, row["p_exact"] * (1.0 - row["p_exact"]))

# mc_within_mcse
for pair in sens:
    row = sens[pair]
    assert abs(row["p_mc"] - row["p_exact"]) <= 4.0 * row["mcse"] + 1.0 / mc_draws, "mc_within_mcse: Монте-Карло вышло за допуск для P(B > A)"
    loss_mcse = mcse_sd(np.maximum(row["first"] - row["second"], 0.0))
    assert abs(row["loss_mc"] - row["loss"]) <= 4.0 * loss_mcse, "mc_within_mcse: Монте-Карло вышло за допуск для потерь"
    assert row["mcse"] == mcse_mean(row["p_mc"], mc_draws) and len(row["first"]) == len(row["second"]) == mc_draws, \
        "mc_within_mcse: MCSE не соответствует числу сэмплов"
    assert abs(float((row["second"] - row["first"]).mean()) - (beta_mean(row["a_post_b"], row["b_post_b"]) - beta_mean(row["a_post_a"], row["b_post_a"]))) \
        <= 4.0 * mcse_sd(row["second"] - row["first"]), "mc_within_mcse: средняя разность сэмплов не соответствует апостериорным средним"
assert mc_draws_needed == math.ceil(max_pq / PLAN["mc_se_target"] ** 2), "mc_within_mcse: число сэмплов под MCSE посчитано неверно"

# same_decision_matches_key
for slice_name, decision_text in (("ранний", decision_early), ("итоговый", decision_final)):
    launches, quad_launches = [], []
    for prior_name in PRIORS:
        row = sens[(slice_name, prior_name)]
        launches.append(row["launch"])
        quad_launches.append(row["loss_quad"] < eps_theta)
        assert row["launch"] == (row["loss"] < eps_theta) and abs(row["ratio"] - row["loss_rub"] / eps_rub) <= 1e-12, \
            "same_decision_matches_key: решение не следует правилу плана"
    assert launches == quad_launches, "same_decision_matches_key: решение по сумме и по квадратуре разошлись"
    assert same_decision(slice_name) == decision_text, "same_decision_matches_key: текст решения не соответствует пересчёту"
    assert decision_text.startswith("одно") == (len(set(launches)) == 1), "same_decision_matches_key: флаг «решение одно» неверен"
assert (same_decision_early == "да") == decision_early.startswith("одно") and (same_decision_final == "да") == decision_final.startswith("одно"), \
    "same_decision_matches_key: флаги «решение одно» не соответствуют текстам"
print("A1: сумма и квадратура совпадают, тождества для вероятности и потерь выполнены; Монте-Карло в пределах MCSE; флаги решения верны")
