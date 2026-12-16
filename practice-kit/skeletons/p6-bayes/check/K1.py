"""Машинные проверки шага K1 «Потери в рублях и решение по плану» — каркас p6-bayes, тип шага estimate.

counts_match_key        — счётчики после очистки и на моменте решения совпадают с истиной генератора.
loss_matches_key        — потери Монте-Карло в пределах MCSE от точных; рубли, доля порога и запас складываются;
                          решение — правило плана целиком: потери и неухудшение по контрольной метрике (ключ кейса).
value_condition_checked — интервал разности средних чеков посчитан инструментом и совпадает с истиной; флаг верен.
"""
truth = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
key, counts, verdict = truth["observed"], truth["counts"], truth["verdict"]

# counts_match_key
assert rows_raw == counts["rows_raw"] and rows_after_dups == counts["rows_after_dups"], "counts_match_key: строки до и после дублей не совпадают с истиной"
assert users_excluded == counts["users_excluded"] and rows_clean == counts["rows_clean"], "counts_match_key: исключённые пользователи или чистые строки не совпадают с истиной"
assert (n_final_a, x_final_a, n_final_b, x_final_b) == (key["n_a"], key["x_a"], key["n_b"], key["x_b"]), \
    "counts_match_key: счётчики момента решения не совпадают с истиной"
assert int(final_users["order"].sum()) == key["x_a"] + key["x_b"], "counts_match_key: число заказов момента решения не совпадает с истиной"
orders_all = pd.read_csv("data/orders.csv")
assert len(orders_all) == counts["n_orders"] and int(orders_all["user_id"].isin(bad_users).sum()) == counts["n_orders"] - key["x_a"] - key["x_b"], \
    "counts_match_key: таблица заказов не совпадает с истиной: заказы исключённых пользователей не отделены от покупателей групп"
assert srm_pvalue >= float(plan["srm_threshold"]) and abs(srm_pvalue - key["srm_pvalue"]) <= 1e-9, "counts_match_key: p-value SRM не совпадает с истиной"
assert (n_buyers_a, n_buyers_b) == (key["x_a"], key["x_b"]), "counts_match_key: число покупателей в таблице заказов не совпадает с истиной"

# loss_matches_key
launch_final = True
for pair in sens:
    row = sens[pair]
    if pair[0] == "итоговый" and not row["launch"]:
        launch_final = False
    loss_mcse = mcse_sd(np.maximum(row["first"] - row["second"], 0.0))
    assert abs(row["loss_mc"] - row["loss"]) <= 4.0 * loss_mcse, "loss_matches_key: потери Монте-Карло вышли за допуск MCSE"
    assert abs(row["ratio"] - row["loss_rub"] / eps_rub) <= 1e-12 and row["launch"] == (row["loss_rub"] < eps_rub), \
        "loss_matches_key: доля от порога или решение не следуют правилу плана"
    picture = loss_table.loc[(loss_table["срез"] == pair[0]) & (loss_table["приор"] == pair[1])].iloc[0]
    assert picture["решение"] == LAUNCH_TEXT[row["launch"]] and abs(picture["потери, ₽"] - row["loss_rub"]) <= 1e-9, \
        "loss_matches_key: таблица потерь расходится с расчётом"
assert abs(loss_mcse_final_flat / (value_per_order * horizon_users) - mcse_sd(np.maximum(final_flat["first"] - final_flat["second"], 0.0))) <= 1e-15, \
    "loss_matches_key: MCSE потерь на моменте решения не соответствует сэмплам"
assert loss_margin_rub == eps_rub - loss_rub_final and (loss_margin_rub > 0) == sens[("итоговый", "плоский")]["launch"], \
    "loss_matches_key: запас до порога не равен разности порога и потерь"
assert decision_final.startswith("одно при всех приорах — запускать") == launch_final, \
    "loss_matches_key: текст решения не соответствует правилу плана"
assert decision_box["значение"].str.contains(decision_final, regex=False).any(), "loss_matches_key: в таблице решения нет вердикта по правилу потерь"
# Второе условие плана — контрольная метрика из файла плана: счётчики, интервал и вердикт неухудшения совпадают
# с ключом кейса; решение по плану целиком — оба условия, а не только потери.
assert (guard_users_a, guard_users_b) == (key["g_a"], key["g_b"]), "loss_matches_key: пользователи с ошибками оплаты не совпадают с ключом"
# Истина хранит наблюдения с десятью знаками — допуск 1e-9 много больше округления ключа и много меньше любой ошибки пересчёта
assert abs(guard_rate_a - key["guard_a"]) <= 1e-9 and abs(guard_rate_b - key["guard_b"]) <= 1e-9, \
    "loss_matches_key: доли ошибок оплаты не совпадают с ключом"
assert abs(ni_upper - key["ni_upper"]) <= 1e-9 and abs(ni_p - key["ni_p"]) <= 1e-9, \
    "loss_matches_key: интервал или p-value неухудшения не совпадают с ключом"
# p-value против вреда в ni_test — на стандартной ошибке без объединения, в ключе (z_test_props) — с объединением при H0:
# расхождение — доли десятитысячной (допуск 1e-6), вердикт по вреду обязан совпасть
assert abs(guard_p - key["p_guard_one_sided"]) <= 1e-6 and harm_detected is verdict["guard_harm_detected"], \
    "loss_matches_key: p-value против вреда или вердикт по вреду не совпадают с ключом"
assert ni_proven is verdict["ni_proven"] and ni_verdict == ("доказано" if ni_proven else "не доказано"), \
    "loss_matches_key: вердикт неухудшения не совпадает с ключом"
assert decision_code == ("rollout" if launch_final and ni_proven else "hold"), \
    "loss_matches_key: решение по плану не следует правилу — потери при всех приорах и неухудшение по контрольной метрике"
assert decision_plan.startswith("запускать B: ") == (decision_code == "rollout") and decision_plan.startswith("не запускать (hold): ") == (decision_code == "hold"), \
    "loss_matches_key: текст решения не соответствует коду решения"
assert ni_text in decision_plan and decision_final in decision_plan and ("не доказано" in decision_plan) == (not ni_proven), \
    "loss_matches_key: текст решения называет не оба условия плана или неверно говорит о неухудшении"
assert decision_box.loc[decision_box["пункт"] == "решение по плану", "значение"].item() == decision_plan, \
    "loss_matches_key: таблица решения расходится с решением по плану"
if launch_final == verdict["primary_significant"]:
    assert decision_code == verdict["decision"], "loss_matches_key: решение по плану расходится с вердиктом ключа"
for slice_name, n_a, x_a, n_b, x_b in SLICES:
    flat = posterior_table.loc[posterior_table["срез"] == slice_name].set_index("группа")
    for group, n_g, x_g in (("A", n_a, x_a), ("B", n_b, x_b)):
        assert abs(flat.loc[group, "апостериорное среднее"] - (1.0 + x_g) / (2.0 + n_g)) <= 1e-12, \
            "loss_matches_key: апостериорное среднее при плоском приоре не равно (1 + x)/(2 + n)"
        assert flat.loc[group, "нижняя граница"] < flat.loc[group, "апостериорное среднее"] < flat.loc[group, "верхняя граница"], \
            "loss_matches_key: апостериорный интервал не содержит среднее"
    tail_mass = beta_ix(np.array([flat.loc["B", "нижняя граница"], flat.loc["B", "верхняя граница"]]), 1.0 + x_b, 1.0 + n_b - x_b)
    assert abs(float(tail_mass[0]) - (1.0 - PLAN["level"]) / 2.0) <= 1e-9 and abs(float(tail_mass[1]) - (1.0 + PLAN["level"]) / 2.0) <= 1e-9, \
        "loss_matches_key: интервал не равнохвостый на уровне плана"
assert (final_post.loc["A", "верхняя граница"] - final_post.loc["A", "нижняя граница"]) < (early_post.loc["A", "верхняя граница"] - early_post.loc["A", "нижняя граница"]), \
    "loss_matches_key: интервал не сузился к моменту решения"

# value_condition_checked
assert abs(aov["mean_a"] - key["aov_a"]) <= 1e-6 and abs(aov["mean_b"] - key["aov_b"]) <= 1e-6, "value_condition_checked: средние чеки не совпадают с истиной"
assert abs(aov["p_value"] - key["p_secondary"]) <= 1e-9 and abs(aov["effect"] - key["effect_secondary"]) <= 1e-9, \
    "value_condition_checked: разность средних чеков или p-value не совпадают с истиной"
assert aov["ci"][0] < aov["ci"][1] and 0.0 <= aov["p_value"] <= 1.0 and abs(aov["z"] - aov["effect"] / aov["se"]) <= 1e-12, \
    "value_condition_checked: интервал или статистика среднего чека некорректны"
assert value_same == ("да" if aov["ci"][0] <= 0.0 <= aov["ci"][1] else "нет"), "value_condition_checked: флаг «ценность одинакова» не соответствует интервалу"
print("K1: счётчики совпали с истиной; потери в рублях складываются с порогом; решение по правилу плана — потери и контрольная метрика, вердикт неухудшения совпал с ключом; условие про ценность заказа проверено инструментом")
