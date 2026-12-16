"""Машинные проверки шага K2 «Картины для продакта» — каркас p6-bayes, тип шага present.

posterior_table_matches_key — таблица апостериоров совпадает с истиной; сетка равномерна, накрывает оба апостериора,
                              плотности неотрицательны и интегрируются в единицу.
loss_picture_matches_key    — таблица потерь полна (срез × приор), доли от порога и решения следуют расчёту.
"""
truth = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
key = truth["observed"]

# posterior_table_matches_key
picture_final = picture_posterior.loc[picture_posterior["срез"] == "итоговый"].set_index("группа")
picture_early = picture_posterior.loc[picture_posterior["срез"] == "ранний"].set_index("группа")
for group, n_key, x_key, n_early, x_early in (("A", key["n_a"], key["x_a"], n_early_a, x_early_a),
                                               ("B", key["n_b"], key["x_b"], n_early_b, x_early_b)):
    assert int(picture_final.loc[group, "пользователей"]) == n_key and int(picture_final.loc[group, "заказов"]) == x_key, \
        "posterior_table_matches_key: итоговый срез в таблице не совпадает с истиной"
    assert int(picture_early.loc[group, "пользователей"]) == n_early and int(picture_early.loc[group, "заказов"]) == x_early, \
        "posterior_table_matches_key: ранний срез в таблице не совпадает со счётчиками"
    assert abs(picture_final.loc[group, "конверсия"] - x_key / n_key) <= 1e-15, "posterior_table_matches_key: конверсия в таблице неверна"
assert list(picture_posterior.columns) == ["срез", "группа", "пользователей", "заказов", "конверсия", "апостериорное среднее", "sd", "интервал"], \
    "posterior_table_matches_key: в таблице для владельца нет готового интервала — сырые границы читаются хуже"
for i in range(len(picture_posterior)):
    lo_t, hi_t = picture_posterior["интервал"].iloc[i].strip("[]").split(";")
    assert float(lo_t) < picture_posterior["апостериорное среднее"].iloc[i] < float(hi_t), "posterior_table_matches_key: интервал в таблице не содержит среднее"
counts = {"ранний": (n_early_a, x_early_a, n_early_b, x_early_b), "итоговый": (n_final_a, x_final_a, n_final_b, x_final_b)}
for slice_name, grid in grids.items():
    n_a, x_a, n_b, x_b = counts[slice_name]
    assert len(grid) == grid_points and bool(np.all(np.diff(grid) > 0.0)), "posterior_table_matches_key: сетка не равномерна"
    assert abs((grid[-1] - grid[0]) / (grid_points - 1) - (grid[1] - grid[0])) <= 1e-15, "posterior_table_matches_key: шаг сетки неоднороден"
    assert 0.0 < grid[0] < grid[-1] < 1.0, "posterior_table_matches_key: сетка выходит за пределы конверсии"
    for a_post, b_post in ((1.0 + x_a, 1.0 + n_a - x_a), (1.0 + x_b, 1.0 + n_b - x_b)):
        m_g, sd_g = beta_mean(a_post, b_post), beta_sd(a_post, b_post)
        assert grid[0] <= m_g - 7.5 * sd_g and m_g + 7.5 * sd_g <= grid[-1], "posterior_table_matches_key: сетка не накрывает апостериор целиком"
    part = density_grid.loc[density_grid["срез"] == slice_name]
    assert np.allclose(part["конверсия"].to_numpy(), grid), "posterior_table_matches_key: таблица плотностей не соответствует сетке"
    assert (part[["плотность A", "плотность B"]] >= 0.0).all().all(), "posterior_table_matches_key: плотность отрицательна"
    for col, a_post, b_post in (("плотность A", 1.0 + x_a, 1.0 + n_a - x_a), ("плотность B", 1.0 + x_b, 1.0 + n_b - x_b)):
        assert abs(simpson(grid, part[col].to_numpy()) - 1.0) <= 1e-6, "posterior_table_matches_key: плотность не интегрируется в единицу"
        for j in (0, grid_points // 2, grid_points - 1):
            assert abs(float(part[col].iloc[j]) - float(beta_pdf(grid[j:j + 1], a_post, b_post)[0])) <= 1e-15, \
                "posterior_table_matches_key: плотность в таблице не соответствует Beta(a + x, b + n − x)"
assert abs(mass_early_a - 1.0) <= 1e-6 and abs(mass_final_b - 1.0) <= 1e-6, "posterior_table_matches_key: масса плотности не равна единице"

# loss_picture_matches_key
assert len(loss_picture) == len(PRIORS) * len(SLICES), "loss_picture_matches_key: в таблице потерь не все пары «срез × приор»"
assert set(loss_picture["срез"]) == {"ранний", "итоговый"} and set(loss_picture["приор"]) == set(PRIORS), "loss_picture_matches_key: срезы или приоры в таблице неполны"
for i in range(len(loss_picture)):
    row = loss_picture.iloc[i]
    calc = sens[(row["срез"], row["приор"])]
    assert abs(row["доля от порога"] - calc["ratio"]) <= 1e-12 and row["порог"] == 1.0, "loss_picture_matches_key: доля от порога не соответствует расчёту"
    assert abs(row["потери, ₽"] - row["потери L(B)"] * value_per_order * horizon_users) <= 1e-6, "loss_picture_matches_key: потери в рублях не соответствуют потерям в конверсии"
    assert row["решение"] == LAUNCH_TEXT[calc["launch"]], "loss_picture_matches_key: решение в таблице не соответствует правилу плана"
    assert row["доля от порога"] < 1.0 if calc["launch"] else row["доля от порога"] >= 1.0, "loss_picture_matches_key: точка потерь и порог не согласованы с решением"
assert abs(loss_ratio_max_early - float(ratio_early.max())) <= 0.005 and abs(loss_ratio_min_final - float(ratio_final.min())) <= 0.005, \
    "loss_picture_matches_key: крайние доли потерь не соответствуют таблице"
assert float(ratio_final.min()) < float(ratio_early.min()), "loss_picture_matches_key: картина не показывает, что потери снизились к моменту решения"
print("K2: таблица апостериоров совпадает с истиной; сетки равномерны и накрывают апостериоры; массы равны единице; таблица потерь полна")
