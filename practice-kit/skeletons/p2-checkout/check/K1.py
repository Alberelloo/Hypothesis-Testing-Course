"""Машинные проверки шага K1 «Эффект и интервал по трём метрикам» — каркас p2-checkout, тип estimate.

counts_match_key       — счётчики успехов по трём метрикам совпадают с ключом и с таблицей пользователя.
primary_matches_key    — эффект, z, интервал и p-value основной метрики: SE с объединением при H0, без —
                         в интервале; сторона теста из плана; всё совпадает с ключом.
guardrail_matches_key  — тест на вред (односторонний, SE с объединением) и неухудшение (SE без объединения,
                         верхняя граница против границы плана) совпадают с ключом; вердикты согласованы.
secondary_matches_key  — средний чек по покупателям, z-тест средних, поправка Холма внутри семейства плана.
decision_matches_key   — слово решения по правилу плана совпадает с ключом и с вердиктами; эффект в день.
daily_table_consistent — накопленный эффект по дням: последняя точка равна оценке K1 по обеим метрикам.
"""
KEY = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
OBS = KEY["observed"]
V = KEY["verdict"]

# counts_match_key
assert (x_a, x_b, g_a, g_b) == (OBS["x_a"], OBS["x_b"], OBS["g_a"], OBS["g_b"]), \
    "counts_match_key: счётчики не совпадают с ключом"
assert x_a == int(user_level.loc[user_level["group"] == "A", "order"].sum()) and \
    x_b == int(user_level.loc[user_level["group"] == "B", "order"].sum()), "counts_match_key: заказы не из таблицы пользователя"
assert g_a == int(user_level.loc[user_level["group"] == "A", "payment_error"].sum()) and \
    g_b == int(user_level.loc[user_level["group"] == "B", "payment_error"].sum()), \
    "counts_match_key: ошибки оплаты не из таблицы пользователя"
assert len(rev_a) == x_a and len(rev_b) == x_b, "counts_match_key: покупателей не равно заказам (у покупателя один заказ)"

# primary_matches_key
alternative = "two-sided" if plan["primary_two_sided"] else "greater"
assert primary == z_test_props(x_a, n_a, x_b, n_b, alpha, alternative), "primary_matches_key: не тот же вызов инструмента"
assert primary["p_a"] == p_a and primary["p_b"] == p_b, "primary_matches_key: доли групп не из счётчиков"
assert abs(p_b - OBS["p_b"]) < 1e-9 and abs(effect_primary - OBS["effect_primary"]) < 1e-9 and \
    abs(relative_primary - OBS["relative_primary"]) < 1e-9, \
    "primary_matches_key: доля B, эффект или относительный эффект не совпадают с ключом"
se_pooled = math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n_a + 1.0 / n_b))
se_unpooled = math.sqrt(p_a * (1.0 - p_a) / n_a + p_b * (1.0 - p_b) / n_b)
assert abs(z_primary - effect_primary / se_pooled) < 1e-9 and abs(se_primary - se_unpooled) < 1e-9, \
    "primary_matches_key: z не по SE с объединением или интервал не по SE без объединения"
assert abs(z_primary - OBS["z_primary"]) < 1e-6 and abs(se_primary - OBS["se_primary"]) < 1e-9, \
    "primary_matches_key: z или SE не совпадают с ключом"
assert abs(ci_primary_lo - (effect_primary - z_alpha * se_primary)) < 1e-12 and \
    abs(ci_primary_hi - (effect_primary + z_alpha * se_primary)) < 1e-12, \
    "primary_matches_key: интервал не Δ ± z_{1−α/2}·SE"
assert abs(ci_primary_lo - OBS["ci_primary"][0]) < 1e-9 and abs(ci_primary_hi - OBS["ci_primary"][1]) < 1e-9, \
    "primary_matches_key: границы интервала не совпадают с ключом"
assert abs(p_primary - OBS["p_primary"]) < 1e-9 and \
    abs(p_primary - math.erfc(abs(z_primary) / math.sqrt(2.0))) < 1e-12, \
    "primary_matches_key: p-value не 2·(1−Φ(|z|))"
assert ci_primary_lo > 0.0 and p_primary < alpha and V["primary_significant"] is True, \
    "primary_matches_key: эффект основной метрики не значим — не тот кейс"

# guardrail_matches_key
assert harm == z_test_props(g_a, n_a, g_b, n_b, alpha, "greater"), \
    "guardrail_matches_key: тест на вред не тот же вызов инструмента"
assert ni == ni_test(g_a, n_a, g_b, n_b, ni_margin, alpha) and abs(ni_margin - float(plan["ni_margin"])) < 1e-12, \
    "guardrail_matches_key: тест неухудшения не на границе плана"
assert abs(harm["effect"] - ni["effect"]) < 1e-12, "guardrail_matches_key: сдвиг в тесте на вред и в неухудшении не совпал"
assert abs(guard_a - OBS["guard_a"]) < 1e-9 and abs(guard_b - OBS["guard_b"]) < 1e-9 and \
    abs(effect_guard - OBS["effect_guard"]) < 1e-9, "guardrail_matches_key: доли или сдвиг не совпадают с ключом"
assert abs(p_guard_one_sided - OBS["p_guard_one_sided"]) < 1e-6, \
    "guardrail_matches_key: p-value вреда не совпадает с ключом"
assert abs(ni["se"] - OBS["se_guard"]) < 1e-9 and \
    abs(ni["se"] - math.sqrt(guard_a * (1.0 - guard_a) / n_a + guard_b * (1.0 - guard_b) / n_b)) < 1e-12, \
    "guardrail_matches_key: SE неухудшения не без объединения"
assert abs(ni_upper - OBS["ni_upper"]) < 1e-9 and abs(ni_upper - (effect_guard + z_one * ni["se"])) < 1e-12, \
    "guardrail_matches_key: верхняя граница не Δ + z_{1−α}·SE"
assert abs(ni_p - OBS["ni_p"]) < 1e-6 and \
    abs(ni_p - 0.5 * math.erfc((ni_margin - effect_guard) / ni["se"] / math.sqrt(2.0))) < 1e-12, \
    "guardrail_matches_key: p-value неухудшения не P(H0: вред ≥ δ)"
assert abs(ni_lower - (effect_guard - z_one * ni["se"])) < 1e-12, "guardrail_matches_key: нижняя граница не Δ − z_{1−α}·SE"
assert ni["proven"] is False and ni_verdict == "не доказано" and V["ni_proven"] is False and \
    V["guard_harm_detected"] is True, "guardrail_matches_key: вердикты не совпадают с ключом"
assert ni["proven"] == (ni_upper <= ni_margin) and p_guard_one_sided < alpha, \
    "guardrail_matches_key: proven не из верхней границы или вред не значим"
assert abs(ni_margin_rel - ni_margin / guard_a) < 1e-12, "guardrail_matches_key: граница в долях базовой доли не та"

# secondary_matches_key
assert secondary == z_test_means(rev_a.mean(), rev_a.var(ddof=1), len(rev_a), rev_b.mean(), rev_b.var(ddof=1),
                                 len(rev_b), alpha), "secondary_matches_key: не тот же вызов z_test_means"
assert abs(aov_a - OBS["aov_a"]) < 1e-6 and abs(aov_b - OBS["aov_b"]) < 1e-6 and \
    abs(effect_secondary - OBS["effect_secondary"]) < 1e-6 and abs(relative_secondary - OBS["relative_secondary"]) < 1e-9, \
    "secondary_matches_key: средние, эффект или относительный эффект не совпадают с ключом"
assert abs(se_secondary - OBS["se_secondary"]) < 1e-6 and \
    abs(se_secondary - math.sqrt(rev_a.var(ddof=1) / len(rev_a) + rev_b.var(ddof=1) / len(rev_b))) < 1e-9, \
    "secondary_matches_key: SE не sqrt(s²_A/n_A + s²_B/n_B)"
assert abs(ci_secondary[0] - OBS["ci_secondary"][0]) < 1e-6 and abs(ci_secondary[1] - OBS["ci_secondary"][1]) < 1e-6, \
    "secondary_matches_key: интервал не совпадает с ключом"
assert abs(p_secondary - OBS["p_secondary"]) < 1e-6, "secondary_matches_key: p-value не совпадает с ключом"
assert family_size == int(plan["secondary_family_size"]) == OBS["secondary_family_size"] == 1, \
    "secondary_matches_key: размер семейства не из плана"
assert abs(p_secondary_holm - min(1.0, p_secondary * family_size)) < 1e-12, \
    "secondary_matches_key: поправка Холма при m = 1 не мин(1, p·m)"
assert ci_secondary[0] <= 0.0 <= ci_secondary[1], "secondary_matches_key: интервал не накрывает ноль — не тот кейс"

# decision_matches_key
assert decision == apply_decision_rule(primary, ni, alpha) == V["decision"] == "hold", \
    "decision_matches_key: решение не по правилу плана или не совпадает с ключом"
assert decision == ("rollout" if (p_primary < alpha and ci_primary_lo > 0.0 and ni["proven"]) else "hold"), \
    "decision_matches_key: правило не «эффект значим, интервал выше нуля и неухудшение доказано»"
assert abs(effect_primary_daily - effect_primary * float(plan["users_per_day"])) < 1e-9 and \
    abs(effect_primary_daily - OBS["effect_primary_daily"]) < 0.01, \
    "decision_matches_key: эффект в заказах в день не эффект × поток или не совпадает с ключом"
assert list(estimates_table["метрика"]) == [f"`{plan['metric_primary']}` (основная)", f"`{plan['metric_guard']}` (контрольная)",
                                            f"`{plan['metric_secondary']}` (вторичная)"], \
    "decision_matches_key: строки таблицы оценок не по трём метрикам плана"
assert list(estimates_table.columns) == ["метрика", "A", "B", "эффект B − A", "интервал", "p-value", "вердикт"], \
    "decision_matches_key: столбцы таблицы оценок не по правилу"
assert estimates_table["вердикт"].iloc[1].endswith(ni_verdict) and \
    estimates_table["вердикт"].iloc[1].startswith("вред есть" if p_guard_one_sided < alpha else "вред не доказан"), \
    "decision_matches_key: вердикт контрольной метрики не из чисел"

# daily_table_consistent
assert list(daily["день"]) == list(range(1, int(plan["days"]) + 1)) and \
    list(daily.columns) == ["день", "A", "B", "эффект, п.п.", "низ", "верх"], \
    "daily_table_consistent: дни не покрывают окно плана или столбцы не по правилу"
assert daily["A"].is_monotonic_increasing and daily["B"].is_monotonic_increasing and \
    int(daily["A"].iloc[-1]) == n_a and int(daily["B"].iloc[-1]) == n_b, \
    "daily_table_consistent: накопленные счётчики не растут до n_a, n_b"
assert abs(float(daily["эффект, п.п."].iloc[-1]) - effect_primary * 100.0) < 1e-9 and \
    abs(float(daily["низ"].iloc[-1]) - ci_primary_lo * 100.0) < 1e-9 and \
    abs(float(daily["верх"].iloc[-1]) - ci_primary_hi * 100.0) < 1e-9, \
    "daily_table_consistent: последняя точка основной метрики не равна оценке K1"
assert days_positive == int((daily["эффект, п.п."] > 0.0).sum()) and 0 <= days_positive <= int(plan["days"]), \
    "daily_table_consistent: счётчик положительных дней не из таблицы"
g_daily = daily_tables["payment_error"]
assert list(g_daily["день"]) == list(range(1, int(plan["days"]) + 1)) and \
    abs(float(g_daily["эффект, п.п."].iloc[-1]) - effect_guard * 100.0) < 1e-9 and \
    int(g_daily["A"].iloc[-1]) == n_a and int(g_daily["B"].iloc[-1]) == n_b, \
    "daily_table_consistent: таблица контрольной метрики не сводится к оценке K1"
assert all(float(row["низ"]) < float(row["эффект, п.п."]) < float(row["верх"]) for _, row in daily.iterrows()) and \
    all(float(row["низ"]) < float(row["эффект, п.п."]) < float(row["верх"]) for _, row in g_daily.iterrows()), \
    "daily_table_consistent: интервал не содержит эффект"

print("K1: счётчики, эффекты, интервалы и p-value трёх метрик совпадают с ключом; стороны тестов — из плана; "
      "решение по правилу плана — hold; накопленный эффект по дням сводится к оценке за окно")
