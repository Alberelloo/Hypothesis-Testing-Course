"""Машинные проверки шага A1 «Проверки перед апостериором: чистота журнала, сплит, срезы, чувствительность к приору» —
каркас p5-bayes, тип validate.

cleaning_matches_key     — счётчики очистки совпадают с ключом кейса (истина генератора): дубли, исключённые пользователи,
                           строки до и после; расхождений группы с назначением нет; журнал покрывает окно плана.
srm_consistent           — хи-квадрат и p-value сплита по формулам; доля B — из счётчиков; p-value и доля — как в ключе;
                           вердикт — по порогу плана.
slices_match_key         — счётчики момента решения совпадают с ключом; конверсии — из счётчиков; ранний срез — часть
                           момента решения; счётчики не зависят от порядка строк журнала.
exact_vs_quadrature      — сумма Миллера верна на аналитических примерах; потери симметричны: L(B) − L(A) = E[θ_B] − E[θ_A];
                           квадратура сходится с суммой на пороге вывода части 3 (QUAD_GAP_TOL = 1e-9; сам зазор — FP-шум,
                           поэтому печатается утверждение о пороге); апостериор — Beta(a + x, b + n − x) при каждом приоре.
mc_within_mcse           — MCSE по формулам; Монте-Карло в пределах 4 MCSE от точного расчёта по вероятности и потерям;
                           число сэмплов — не меньше требуемого под MCSE.
same_decision_matches_key — потери в рублях и доли порога — из точных потерь; решение по правилу потерь — сравнение
                           с порогом плана; текст «одно при всех приорах» согласован с ним; правило коллеги — по вероятности
                           при плоском приоре против его порога.
"""
KEY = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
COUNTS = KEY["counts"]
OBS = KEY["observed"]

# cleaning_matches_key
assert rows_raw == COUNTS["rows_raw"] and rows_after_dups == COUNTS["rows_after_dups"] and rows_raw - rows_after_dups == COUNTS["dup_rows"], \
    "cleaning_matches_key: строки до и после дублей не совпадают с ключом"
assert users_excluded == COUNTS["users_excluded"] == len(bad_users) and rows_after_dups - rows_clean == COUNTS["both_rows"], \
    "cleaning_matches_key: исключённые пользователи или их строки не совпадают с ключом"
assert rows_clean == COUNTS["rows_clean"] and mismatch_rows == COUNTS["mismatch_rows"] == 0, "cleaning_matches_key: чистый журнал не совпадает с ключом"
assert int(events["day_no"].min()) == 1 and int(events["day_no"].max()) == days, "cleaning_matches_key: журнал не покрывает окно плана"

# srm_consistent
total = n_final_a + n_final_b
expected_b = total * share_b
chi2 = (n_final_b - expected_b) ** 2 / expected_b + (n_final_a - (total - expected_b)) ** 2 / (total - expected_b)
assert abs(share_b_hat - n_final_b / total) < 1e-12 and abs(share_b_hat - OBS["share_b_hat"]) < 1e-9, "srm_consistent: доля B не из счётчиков или не как в ключе"
assert abs(srm_pvalue - math.erfc(math.sqrt(chi2 / 2.0))) < 1e-12 and abs(srm_pvalue - OBS["srm_pvalue"]) < 1e-9, "srm_consistent: p-value сплита не по формуле или не как в ключе"
assert srm_verdict == ("сплит в норме" if srm_pvalue >= srm_threshold else "стоп: сплит нарушен"), "srm_consistent: вердикт сплита не по порогу плана"
assert len(slices_table) == 2, "srm_consistent: таблица срезов не из двух строк"

# slices_match_key
assert n_final_a == OBS["n_a"] and n_final_b == OBS["n_b"] and x_final_a == OBS["x_a"] and x_final_b == OBS["x_b"], \
    "slices_match_key: счётчики момента решения не совпадают с ключом"
assert abs(conv_final_a - x_final_a / n_final_a) < 1e-15 and abs(conv_final_b - x_final_b / n_final_b) < 1e-15 \
    and abs(conv_early_a - x_early_a / n_early_a) < 1e-15 and abs(conv_early_b - x_early_b / n_early_b) < 1e-15, "slices_match_key: конверсии не из счётчиков"
assert 0 < x_early_a <= n_early_a <= n_final_a and 0 < x_early_b <= n_early_b <= n_final_b and x_early_a <= x_final_a and x_early_b <= x_final_b, \
    "slices_match_key: ранний срез — не часть момента решения"
assert slice_counts(events.sample(frac=1.0, random_state=1), early_day) == (n_early_a, x_early_a, n_early_b, x_early_b) \
    and slice_counts(events.sample(frac=1.0, random_state=2), decision_day) == (n_final_a, x_final_a, n_final_b, x_final_b), \
    "slices_match_key: счётчики зависят от порядка строк"

# exact_vs_quadrature
# Примеры: Beta(1, 1) против Beta(1, 1) — симметрия даёт 1/2; Beta(1, 2) против Beta(2, 1): ∫ 2(1 − y)·y² dy = 1/6
assert abs(p_gt_sum(1.0, 1.0, 1, 1.0) - 0.5) < 1e-12 and abs(p_gt_sum(2.0, 1.0, 1, 2.0) - 1.0 / 6.0) < 1e-12, "exact_vs_quadrature: сумма Миллера неверна на примерах"
flat_early, flat_final = sens[("ранний", "плоский")], sens[("момент решения", "плоский")]
assert abs((expected_loss_sum(flat_early["a_post_a"], flat_early["b_post_a"], flat_early["a_post_b"], flat_early["b_post_b"])
            - expected_loss_sum(flat_early["a_post_b"], flat_early["b_post_b"], flat_early["a_post_a"], flat_early["b_post_a"]))
           - (beta_mean(flat_early["a_post_a"], flat_early["b_post_a"]) - beta_mean(flat_early["a_post_b"], flat_early["b_post_b"]))) < 1e-12, \
    "exact_vs_quadrature: L(B) − L(A) не равна разности апостериорных средних E[θ_A] − E[θ_B]"
assert QUAD_GAP_TOL == 1e-9 and quad_gap_ok is True \
    and float((exact_table["потери квадратура"] - exact_table["потери точно"]).abs().max()) < 1e-6, \
    "exact_vs_quadrature: квадратура не сошлась с суммой на пороге 1e-9 (как в выводе части 3)"
for (slice_name, prior_name), row in sens.items():
    n_a, x_a, n_b, x_b = next(s[1:] for s in SLICES if s[0] == slice_name)
    a0, b0 = PRIORS[prior_name]
    assert (row["a_post_a"], row["b_post_a"], row["a_post_b"], row["b_post_b"]) == (a0 + x_a, b0 + n_a - x_a, a0 + x_b, b0 + n_b - x_b), \
        "exact_vs_quadrature: апостериор не Beta(a + x, b + n − x)"
assert len(exact_table) == len(PRIORS) * len(SLICES) == 6, "exact_vs_quadrature: таблица точных расчётов не полна"
assert p_early_flat == flat_early["p_exact"] and p_early_weak == sens[("ранний", "слабый")]["p_exact"] \
    and p_early_strong == sens[("ранний", "сильный")]["p_exact"] and p_final_flat == flat_final["p_exact"] \
    and p_final_weak == sens[("момент решения", "слабый")]["p_exact"] and p_final_strong == sens[("момент решения", "сильный")]["p_exact"], \
    "exact_vs_quadrature: опубликованные вероятности не из таблицы"
assert p_final_flat > 0.5, "exact_vs_quadrature: при моменте решения B не впереди — сценарий кейса не тот"

# mc_within_mcse
for (slice_name, prior_name), row in sens.items():
    assert abs(row["mcse"] - math.sqrt(row["p_mc"] * (1.0 - row["p_mc"]) / mc_draws)) < 1e-15, "mc_within_mcse: MCSE не по формуле"
    assert abs(row["p_mc"] - row["p_exact"]) <= 4.0 * row["mcse"], f"mc_within_mcse: Монте-Карло вне 4 MCSE от суммы ({slice_name}, {prior_name})"
    assert abs(row["loss_mc"] - row["loss"]) <= 4.0 * row["loss_mcse"], f"mc_within_mcse: потери Монте-Карло вне 4 MCSE от суммы ({slice_name}, {prior_name})"
    first, second = mc_samples(row["a_post_a"], row["b_post_a"], row["a_post_b"], row["b_post_b"], mc_draws, mc_seed)
    assert abs(row["loss_mcse"] - float(np.std([max(f - s, 0.0) for f, s in zip(first, second)], ddof=1) / math.sqrt(mc_draws))) < 1e-15, \
        "mc_within_mcse: MCSE потерь не равна sd/√S"
assert max_mc_dev <= 4.0 and abs(max_mc_dev - max(r["dev_mcse"] for r in sens.values())) < 1e-12, "mc_within_mcse: максимум отклонения не из таблицы"
worst = max(r["p_exact"] * (1.0 - r["p_exact"]) for r in sens.values())
assert mc_draws_needed == math.ceil(worst / mc_se_target ** 2) and mc_draws >= mc_draws_needed and abs(mc_draws_margin - mc_draws / mc_draws_needed) < 1e-12, \
    "mc_within_mcse: число сэмплов под требуемую MCSE не по формуле или меньше требуемого"
assert len(mc_table) == 6 and p_mc_early_flat == flat_early["p_mc"] and mcse_early_flat == flat_early["mcse"] \
    and p_mc_early_strong == sens[("ранний", "сильный")]["p_mc"] and p_mc_final_flat == flat_final["p_mc"], "mc_within_mcse: опубликованные числа не из таблицы"

# same_decision_matches_key
for (slice_name, prior_name), row in sens.items():
    assert abs(row["loss_rub"] - row["loss"] * value_per_order * horizon_users) < 1e-6 and abs(row["ratio"] - row["loss_rub"] / eps_rub) < 1e-12, \
        "same_decision_matches_key: рубли или доля порога не из потерь"
    assert row["launch"] == (row["loss"] < eps_theta), "same_decision_matches_key: решение по правилу потерь не сравнение с порогом"
for slice_name, text, flag in (("ранний", decision_early, same_decision_early), ("момент решения", decision_final, same_decision_final)):
    launches = [sens[(slice_name, p)]["launch"] for p in PRIORS]
    assert (text.startswith("одно") and launches[0] is launches[1] is launches[2] and flag == "да") \
        or (text.startswith("разное") and len(set(launches)) == 2 and flag == "нет"), "same_decision_matches_key: текст решения не согласован с запусками"
assert loss_early_flat == flat_early["loss"] and loss_final_flat == flat_final["loss"] and loss_early_strong == sens[("ранний", "сильный")]["loss"] \
    and loss_final_strong == sens[("момент решения", "сильный")]["loss"], "same_decision_matches_key: потери не из таблицы чувствительности"
assert loss_rub_early == flat_early["loss_rub"] and loss_rub_final == flat_final["loss_rub"] and loss_ratio_early == flat_early["ratio"] \
    and loss_ratio_final == flat_final["ratio"] and loss_ratio_early_strong == sens[("ранний", "сильный")]["ratio"] \
    and loss_ratio_final_strong == sens[("момент решения", "сильный")]["ratio"], "same_decision_matches_key: рубли или доли не из таблицы"
assert colleague_rule_early == ("катить B" if p_early_flat > colleague_threshold else "не катить B") \
    and colleague_rule_final == ("катить B" if p_final_flat > colleague_threshold else "не катить B"), "same_decision_matches_key: правило коллеги не по вероятности"
assert len(sens_table) == 6 and list(sens_table["срез"]) == [s for s in ("ранний", "момент решения") for _ in PRIORS], "same_decision_matches_key: таблица потерь не полна"

print("A1: очистка и сплит сходятся с ключом, срезы воспроизводимы, сумма и квадратура согласованы, Монте-Карло в пределах MCSE, "
      "решение по правилу потерь — сравнение с порогом при всех приорах")
