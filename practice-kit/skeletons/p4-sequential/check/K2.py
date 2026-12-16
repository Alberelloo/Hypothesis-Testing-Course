"""Машинные проверки шага K2 «Дашборд последовательного теста» — каркас p4-sequential, тип шага present.

trajectory_matches_key — последний день траектории совпадает с ключом кейса; отметка остановки одна и стоит на дне шага оценки.
cohorts_match_key      — суммы по когортам равны объёмам и заказам из ключа; объединённый эффект совпадает с ключом.
cohorts_stable         — каждая когорта значима, разброс эффектов по когортам невелик (в единицах SE когорты).
"""
# trajectory_matches_key
assert len(plot_table) == days_total and int(plot_table["отметка остановки"].sum()) == 1, "trajectory_matches_key: отметок остановки не одна"
assert int(plot_table.loc[plot_table["отметка остановки"], "день"].iloc[0]) == stop_day, "trajectory_matches_key: отметка не на дне остановки"
assert abs(float(plot_table["эффект"].iloc[-1]) - key["effect_primary"]) < 1e-9, "trajectory_matches_key: последний день траектории не совпадает с ключом"
assert math.isclose(float(plot_table["z"].iloc[-1]), key["z_primary"], abs_tol=1e-9), "trajectory_matches_key: z последнего дня не совпадает с ключом"
assert plot_table.loc[plot_table["за окном"] | ~plot_table["взгляд"], "граница"].isna().all() \
    and plot_table.loc[plot_table["взгляд"], "граница"].notna().all() and int(plot_table["взгляд"].sum()) == looks, \
    "trajectory_matches_key: границы расставлены не по дням взглядов"
assert plot_table["доля информации"].loc[~plot_table["за окном"]].between(0.0, 1.0).all(), "trajectory_matches_key: доли информации вне [0, 1]"

# cohorts_match_key
assert int(cohorts["A"].sum()) == key["n_a"] and int(cohorts["B"].sum()) == key["n_b"], "cohorts_match_key: объёмы по когортам не равны ключу"
assert int(cohorts["заказы A"].sum()) == key["x_a"] and int(cohorts["заказы B"].sum()) == key["x_b"], "cohorts_match_key: заказы по когортам не равны ключу"
assert abs(key["x_b"] / key["n_b"] - key["x_a"] / key["n_a"] - key["effect_primary"]) < 1e-9, "cohorts_match_key: объединённый эффект не совпадает с ключом"
assert len(cohorts) == weeks and int((cohorts["A"] + cohorts["B"]).sum()) == n_a + n_b, "cohorts_match_key: когорты не покрывают таблицу пользователей"

# cohorts_stable
assert (cohorts["p-value"] < alpha).all() and week_p_max < alpha, "cohorts_stable: есть когорта с незначимым эффектом"
assert effect_range_se <= 4.0, "cohorts_stable: разброс эффектов по когортам велик"
assert math.isclose(effect_week_min, float(cohorts["эффект"].min())) and math.isclose(effect_week_max, float(cohorts["эффект"].max())), \
    "cohorts_stable: опубликованные крайние эффекты не совпадают с таблицей"
print("K2: траектория и когорты совпадают с ключом, отметка остановки одна, эффект по когортам устойчив")
