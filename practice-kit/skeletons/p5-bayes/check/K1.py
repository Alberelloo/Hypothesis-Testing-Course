"""Машинные проверки шага K1 «Оценка по плану: апостериоры, потери в рублях, два условия, сверка с p-value» — каркас p5-bayes,
тип estimate.

posteriors_match_key   — апостериорные средние и sd — формулы Beta(1 + x, 1 + n − x); интервалы равнохвостые (хвосты по уровню),
                         ширина и сужение — из таблицы; сильный приор сдвигает среднее сильнее на раннем срезе.
loss_matches_key       — потери в таблице — из A1; Монте-Карло в пределах 4 MCSE от точных; запас и дефицит — разности с порогом;
                         максимум доли порога на моменте решения — по всем приорам.
ni_matches_key         — счётчики контрольной метрики, верхняя граница, p-value и вердикт неухудшения — инструментом каркаса
                         и как в ключе; текст условия — из этих чисел.
value_condition_checked — средние чеки и интервал разности — инструментом каркаса и как в ключе; флаг «ценность одинакова» —
                         накрытие нуля интервалом; заказы — после очистки и внутри окна.
pvalue_matches_key     — z, эффект и двустороннее p-value на моменте решения — как в ключе; одностороннее — по z; расхождение
                         P(B > A) с дополнением одностороннего p-value — из таблицы; вердикты частотного теста — по уровню.
decision_matches_rule  — решение — инструмент правила плана из двух условий; текст называет оба условия; невыполненное условие
                         названо верно; ранний срез в решение не входит.
"""
KEY = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
OBS = KEY["observed"]
tail = (1.0 - level) / 2.0

# posteriors_match_key
for post, en in ((early_post, "early"), (final_post, "final")):
    for group, g in (("A", "a"), ("B", "b")):
        n_g, x_g = int(post.loc[group, "пользователей"]), int(post.loc[group, "заказов"])
        mean, sd = post.loc[group, "апостериорное среднее"], post.loc[group, "sd"]
        lo, hi = post.loc[group, "нижняя граница"], post.loc[group, "верхняя граница"]
        assert abs(mean - (1.0 + x_g) / (2.0 + n_g)) < 1e-15 and abs(mean - beta_mean(1.0 + x_g, 1.0 + n_g - x_g)) < 1e-15, \
            f"posteriors_match_key: среднее {en}/{group} не Beta(1 + x, 1 + n − x)"
        assert abs(sd - beta_sd(1.0 + x_g, 1.0 + n_g - x_g)) < 1e-15 and abs(post.loc[group, "конверсия"] - x_g / n_g) < 1e-15, \
            f"posteriors_match_key: sd или конверсия {en}/{group} не по формулам"
        assert lo < mean < hi and abs(beta_cdf(lo, 1.0 + x_g, 1.0 + n_g - x_g) - tail) < 1e-9 \
            and abs(beta_cdf(hi, 1.0 + x_g, 1.0 + n_g - x_g) - (1.0 - tail)) < 1e-9, f"posteriors_match_key: интервал {en}/{group} не равнохвостый уровня плана"
published = {("early", "A"): (post_mean_early_a, post_sd_early_a, post_ci_early_a), ("early", "B"): (post_mean_early_b, post_sd_early_b, post_ci_early_b),
             ("final", "A"): (post_mean_final_a, post_sd_final_a, post_ci_final_a), ("final", "B"): (post_mean_final_b, post_sd_final_b, post_ci_final_b)}
for (en, group), (mean_pub, sd_pub, ci_pub) in published.items():
    post = early_post if en == "early" else final_post
    assert mean_pub == post.loc[group, "апостериорное среднее"] and sd_pub == post.loc[group, "sd"] \
        and ci_pub == (post.loc[group, "нижняя граница"], post.loc[group, "верхняя граница"]), f"posteriors_match_key: опубликованные числа {en}/{group} не из таблицы"
assert len(posterior_table) == 4, "posteriors_match_key: таблица апостериоров не из четырёх строк"
assert abs(ci_width_early_b - (post_ci_early_b[1] - post_ci_early_b[0])) < 1e-15 and abs(ci_width_final_b - (post_ci_final_b[1] - post_ci_final_b[0])) < 1e-15 \
    and abs(ci_narrowing - ci_width_early_b / ci_width_final_b) < 1e-12 and ci_width_early_b > ci_width_final_b and post_sd_early_b > post_sd_final_b, \
    "posteriors_match_key: ширины интервалов или сужение не из таблицы"
assert abs(prior_shift_early_b - abs(beta_mean(sens[("ранний", "сильный")]["a_post_b"], sens[("ранний", "сильный")]["b_post_b"]) - post_mean_early_b)) < 1e-15 \
    and prior_shift_early_b > prior_shift_final_b, "posteriors_match_key: сдвиг сильным приором не из апостериоров или не убывает с объёмом"

# loss_matches_key
assert len(loss_table) == 6 and all(loss_table.loc[i, "L(B) точно"] == sens[(loss_table.loc[i, "срез"], loss_table.loc[i, "приор"])]["loss"] for i in loss_table.index), \
    "loss_matches_key: точные потери в таблице не из A1"
assert all(abs(loss_table.loc[i, "L(B) Монте-Карло"] - loss_table.loc[i, "L(B) точно"]) <= 4.0 * loss_table.loc[i, "MCSE потерь"] for i in loss_table.index), \
    "loss_matches_key: потери Монте-Карло вне 4 MCSE от точных"
assert abs(loss_mc_final_flat - final_flat["loss_mc"] * value_per_order * horizon_users) < 1e-6 \
    and abs(loss_mcse_final_flat - final_flat["loss_mcse"] * value_per_order * horizon_users) < 1e-6, "loss_matches_key: потери Монте-Карло в рублях не из A1"
assert loss_margin_rub == eps_rub - loss_rub_final and loss_deficit_early_rub == loss_rub_early - eps_rub and loss_deficit_early_rub > 0, \
    "loss_matches_key: запас или дефицит до порога не разности с порогом плана"
assert loss_max_ratio_final == max(sens[("момент решения", p)]["ratio"] for p in PRIORS), "loss_matches_key: максимум доли порога не по всем приорам"

# ni_matches_key
assert guard_users_a == OBS["g_a"] and guard_users_b == OBS["g_b"] and len(users_guard) == n_final_a + n_final_b \
    and 0 <= guard_users_a <= n_final_a and 0 <= guard_users_b <= n_final_b, "ni_matches_key: счётчики контрольной метрики не совпадают с ключом"
ni_again = ni_test(guard_users_a, n_final_a, guard_users_b, n_final_b, ni_margin, alpha_plan)
assert abs(ni_upper - ni_again["upper"]) < 1e-15 and abs(ni_p - ni_again["p_ni"]) < 1e-15 and abs(guard_p - ni_again["p_harm"]) < 1e-15 \
    and ni_proven == ni_again["proven"], "ni_matches_key: неухудшение посчитано не инструментом каркаса"
assert abs(ni_upper - OBS["ni_upper"]) < 1e-9 and abs(ni_p - OBS["ni_p"]) < 1e-9 and ni_proven == OBS["ni_proven"], "ni_matches_key: неухудшение не как в ключе"
assert abs(guard_rate_a - ni["p_a"]) < 1e-15 and abs(guard_rate_b - ni["p_b"]) < 1e-15, "ni_matches_key: доли ошибок не из ni_test"
assert ni_verdict == ("доказано" if ni_proven else "не доказано") and format_number(ni_upper, "pp3") in ni_text \
    and ("не выше" if ni_proven else "выше") in ni_text and ni_verdict in ni_text, "ni_matches_key: вердикт или текст условия не из чисел"

# value_condition_checked
assert n_buyers_a == int((orders["group"] == "A").sum()) and n_buyers_b == int((orders["group"] == "B").sum()) \
    and n_buyers_a + n_buyers_b == len(orders) and not orders["user_id"].isin(bad_users).any(), "value_condition_checked: покупатели не из очищенной таблицы заказов"
aov_again = z_test_means(float(buy_a.mean()), float(buy_a.var(ddof=1)), len(buy_a), float(buy_b.mean()), float(buy_b.var(ddof=1)), len(buy_b), alpha_plan)
assert aov["ci"] == aov_again["ci"] and aov["p_value"] == aov_again["p_value"] and aov_ci == aov["ci"] and aov_p == aov["p_value"], "value_condition_checked: средние чеки не инструментом каркаса"
assert abs(aov_a - OBS["aov_a"]) < 1e-6 and abs(aov_b - OBS["aov_b"]) < 1e-6 and all(abs(x - y) < 1e-6 for x, y in zip(aov_ci, OBS["ci_secondary"])) \
    and abs(aov_p - OBS["p_secondary"]) < 1e-9, "value_condition_checked: средние чеки не как в ключе"
assert value_same == ("да" if aov["ci"][0] <= 0.0 <= aov["ci"][1] else "нет"), "value_condition_checked: флаг «ценность одинакова» не накрытию нуля"

# pvalue_matches_key
for row, en in ((pe, "early"), (pf, "final")):
    n_a, x_a, n_b, x_b = next(s[1:] for s in SLICES if s[0] == row["срез"])
    two = z_test_props(x_a, n_a, x_b, n_b, alpha_plan, "two-sided")
    assert row["z"] == two["z"] and row["p двустороннее"] == two["p_value"] and row["p одностороннее"] == z_test_props(x_a, n_a, x_b, n_b, alpha_plan, "greater")["p_value"], \
        f"pvalue_matches_key: z или p-value {en} не инструментом каркаса"
    assert abs(row["1 − p одностороннее"] - (1.0 - row["p одностороннее"])) < 1e-15 and row["эффект B − A"] == two["effect"], f"pvalue_matches_key: эффект {en} не тот"
    assert abs(row["расхождение, плоский"] - (sens[(row["срез"], "плоский")]["p_exact"] - row["1 − p одностороннее"])) < 1e-15 \
        and abs(row["расхождение, сильный"] - (sens[(row["срез"], "сильный")]["p_exact"] - row["1 − p одностороннее"])) < 1e-15, f"pvalue_matches_key: расхождение {en} не из таблицы"
assert abs(p_two_final - OBS["p_primary"]) < 1e-9 and abs(z_final - OBS["z_primary"]) < 1e-9 and abs(effect_final - OBS["effect_primary"]) < 1e-9, \
    "pvalue_matches_key: p-value, z или эффект на моменте решения не как в ключе"
assert gap_early == abs(pe["расхождение, плоский"]) and gap_final == abs(pf["расхождение, плоский"]) and gap_early_strong == abs(pe["расхождение, сильный"]) \
    and gap_early_strong > gap_early and gap_final < gap_early, "pvalue_matches_key: расхождения не из таблицы или не упорядочены"
assert freq_verdict_final == ("эффект значим" if pf["p двустороннее"] < alpha_plan and pf["1 − p одностороннее"] > 0.5 else "эффект не значим") \
    and freq_verdict_early == ("эффект значим" if pe["p двустороннее"] < alpha_plan and pe["1 − p одностороннее"] > 0.5 else "эффект не значим"), \
    "pvalue_matches_key: вердикты частотного теста не по уровню плана"
assert len(pvalue_table) == 2, "pvalue_matches_key: таблица не из двух срезов"

# decision_matches_rule
assert launch_final == all(sens[("момент решения", p)]["launch"] for p in PRIORS) and decision_code == decide_by_plan(launch_final, ni) \
    and decision == ("rollout" if launch_final and ni_proven else "hold"), "decision_matches_rule: решение не инструмент правила плана"
assert loss_condition_final == decision_final and decision_plan.startswith(format_number(decision_code, "decision")) and ni_text in decision_plan, \
    "decision_matches_rule: текст решения не называет оба условия"
expected_failed = ("нет: оба условия выполнены" if decision_code == "rollout" else
                   "первое — потери при запуске B не ниже порога хотя бы при одном приоре" if not launch_final else
                   "второе — по контрольной метрике обнаружен вред, неухудшение не доказано" if harm_detected else
                   "второе — неухудшение по контрольной метрике не доказано (верхняя граница выше границы плана)")
assert failed_condition == expected_failed and (decision_code == "rollout") == failed_condition.startswith("нет"), "decision_matches_rule: невыполненное условие названо неверно"
assert len(decision_box) == 8 and decision_rule in decision_box["значение"].tolist() and colleague_rule_early in decision_box["значение"].iloc[7], \
    "decision_matches_rule: таблица решения не полна"

print("K1: апостериоры, потери, неухудшение, ценность и p-value сходятся с инструментами и ключом; решение — правило плана из двух условий")
