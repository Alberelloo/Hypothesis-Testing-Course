"""Машинные проверки шага K1 «Потери в рублях и решение по плану» — каркас p6-bayes, тип шага estimate.

counts_match_key        — счётчики после очистки и на моменте решения совпадают с истиной генератора.
loss_matches_key        — потери Монте-Карло в пределах MCSE от точных; рубли, доля порога и запас складываются;
                          решение — правило плана.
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
assert decision_box["значение"].str.contains(decision_final).any(), "loss_matches_key: в таблице решения нет вердикта по плану"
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
print("K1: счётчики совпали с истиной; потери в рублях складываются с порогом; решение по правилу; условие про ценность заказа проверено инструментом")
