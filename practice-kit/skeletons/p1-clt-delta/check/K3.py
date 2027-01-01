"""Машинные проверки шага K3 «Отчёт для бизнес-заказчика» — каркас p1-clt-delta, тип decide.

report_consistent           — факты, которые утверждает записка: выкатка, значимый эффект конверсии с нижней
                              границей выше нуля, неухудшение доказано, средний чек незначим, деньги
                              положительны; max_conversion_delay_days — максимум задержки первого заказа.
decision_consistent         — решение следует правилу плана и согласовано с ключом.
business_numbers_consistent — формулы денег: на нового посетителя, в день и за месяц при текущем потоке;
                              только первые заказы.
dynamics_grid_drawn         — сетка 3×2: три метрики × накоплено к дню | разность накопленного B − A;
                              ряды не убывают, последние точки равны независимому пересчёту итогов окна,
                              девять новых ключей реестра опубликованы.
"""
KEY = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
OBS = KEY["observed"]

# report_consistent — факты, которые утверждает записка (нарратив K3.n2, P1-08 §4.5)
assert decision == "rollout", "report_consistent: записка утверждает выкатку, а решение плана — hold"
assert conv_p < alpha, "report_consistent: записка называет эффект значимым, а p-value не ниже alpha"
assert conv_ci_lo > 0.0, "report_consistent: записка называет интервал выше нуля — нижняя граница не выше"
assert bool(ni["proven"]), "report_consistent: записка говорит о доказанном неухудшении — вердикт иной"
assert aov_p > alpha, "report_consistent: записка называет средний чек незначимым, а p-value не выше alpha"
assert delta_rev_per_visitor > 0.0, "report_consistent: прирост выручки на посетителя не положителен"
assert forecast_delta_30d > 0.0, "report_consistent: прогноз выручки в месяц не положителен"
_d = first_orders_df[["visitor_id", "order_date"]].merge(
    visitor_level[["visitor_id", "assign_date"]], on="visitor_id", how="left")
_delay = (pd.to_datetime(_d["order_date"]) - pd.to_datetime(_d["assign_date"])).dt.days
assert (_delay >= 0).all(), "report_consistent: задержка первого заказа отрицательна"
assert max_conversion_delay_days == int(_delay.max()), \
    "report_consistent: max_conversion_delay_days не максимум задержки первого заказа"

# decision_consistent
expected = "rollout" if primary["proven"] and ni["proven"] else "hold"
assert decision == expected == KEY["verdict"]["decision"], "decision_consistent: решение не по правилу плана или ключу"
assert decision in ("rollout", "hold"), "decision_consistent: решение вне rollout/hold"
if decision == "rollout":
    assert conv_p < alpha and conv_ci_lo > 0.0 and bool(ni["proven"]), \
        "decision_consistent: выкатка без обоих условий правила"
else:
    assert not (conv_p < alpha and conv_ci_lo > 0.0 and bool(ni["proven"])), \
        "decision_consistent: hold при выполненных условиях"
assert conv_p == primary["p_value"] and conv_ci_lo == primary["ci"][0], \
    "decision_consistent: условия правила не из оценок основной метрики"

# business_numbers_consistent — только формулы и ключ; текст записки проверяет check_markdown на сборке
assert abs(delta_first_orders_per_day - OBS["delta_first_orders_per_day"]) < 1e-6, \
    "business_numbers_consistent: первые заказы в день не совпадают с ключом"
assert abs(delta_first_orders_per_day - conv_effect * visitors_per_day) < 1e-9, \
    "business_numbers_consistent: первые заказы в день не равны эффекту конверсии × visitors_per_day"
assert abs(rev_per_visitor_a - OBS["rev_per_visitor_a"]) < 1e-6 and \
    abs(rev_per_visitor_b - OBS["rev_per_visitor_b"]) < 1e-6, \
    "business_numbers_consistent: выручка на посетителя не совпадает с ключом"
assert abs(rev_per_visitor_a - conv_a * aov_a) < 1e-9 and abs(rev_per_visitor_b - conv_b * aov_b) < 1e-9, \
    "business_numbers_consistent: выручка на посетителя не равна конверсии × среднему чеку"
assert abs(delta_rev_per_visitor - (rev_per_visitor_b - rev_per_visitor_a)) < 1e-9, \
    "business_numbers_consistent: разность выручки на посетителя не равна разности групп"
assert abs(delta_rev_per_visitor - OBS["delta_rev_per_visitor"]) < 1e-6, \
    "business_numbers_consistent: разность выручки на посетителя не совпадает с ключом"
assert abs(delta_rev_per_day_full - delta_rev_per_visitor * visitors_per_day) < 1e-6, \
    "business_numbers_consistent: выручка в день не равна разности на посетителя × visitors_per_day"
assert abs(delta_rev_per_day_full - OBS["delta_rev_per_day_full"]) < 1e-4, \
    "business_numbers_consistent: выручка в день не совпадает с ключом"
assert abs(forecast_delta_30d - delta_rev_per_day_full * horizon_days) < 1e-6, \
    "business_numbers_consistent: прогноз не равен выручке в день × horizon_days"
assert abs(forecast_delta_30d - OBS["forecast_delta_30d"]) < 1e-4, \
    "business_numbers_consistent: прогноз не совпадает с ключом"
assert abs(forecast_first_orders_30d - delta_first_orders_per_day * horizon_days) < 1e-6, \
    "business_numbers_consistent: прогноз первых заказов не равен заказам в день × horizon_days"
assert horizon_days == int(plan["horizon_days"]), "business_numbers_consistent: горизонт не из плана"
assert visitors_per_day == int(plan["visitors_per_day"]), "business_numbers_consistent: поток не из плана"

# dynamics_grid_drawn — сетка 3×2: метрики плана × (накопленные счётчики к дню | разность накопленного)
assert dynamics["cols"] == ["cumulative", "diff"], \
    "dynamics_grid_drawn: столбцы сетки не накоплено к дню / разность накопленного"
assert dynamics["days"] == list(range(1, int(plan["days"]) + 1)), \
    "dynamics_grid_drawn: дни сетки не покрывают окно плана"
drows = dynamics["rows"]
assert len(drows) == 3, "dynamics_grid_drawn: строк сетки не три"
assert [r["key"] for r in drows] == ["conv", "reg", "aov"], \
    "dynamics_grid_drawn: строки сетки не первые заказы / регистрации / выручка"
assert [r["title"] for r in drows] == ["Первые заказы", "Регистрации новых посетителей",
                                       "Выручка первых заказов"], \
    "dynamics_grid_drawn: заголовки строк не по метрикам плана"
assert [r["unit"] for r in drows] == ["шт.", "шт.", "₽"], "dynamics_grid_drawn: единицы строк не шт./шт./₽"
for row in drows:
    for g in ("a", "b"):
        vals = np.asarray(row[g], dtype=float)
        assert len(vals) == len(dynamics["days"]), \
            "dynamics_grid_drawn: длина ряда не равна числу дней окна"
        assert np.all(np.isfinite(vals)), "dynamics_grid_drawn: в ряду сетки не конечное значение"
        assert np.all(np.diff(vals) >= 0), "dynamics_grid_drawn: накопленный ряд убывает"
    d = np.asarray(row["diff"], dtype=float)
    assert len(d) == len(dynamics["days"]), "dynamics_grid_drawn: длина разности не равна числу дней окна"
    assert np.allclose(d, np.asarray(row["b"], dtype=float) - np.asarray(row["a"], dtype=float),
                       atol=1e-9, rtol=0.0), "dynamics_grid_drawn: разность не равна B − A по дням"
    assert d[-1] == row["b"][-1] - row["a"][-1], "dynamics_grid_drawn: последняя разность не равна b[-1] − a[-1]"

# Последние точки — независимый пересчёт итогов окна из данных первого заказа и регистраций.
_fo = first_orders_df
assert drows[0]["a"][-1] == int((_fo["group"] == "A").sum()) == cum_first_orders_a, \
    "dynamics_grid_drawn: итог первых заказов A не равен числу строк first_orders_df"
assert drows[0]["b"][-1] == int((_fo["group"] == "B").sum()) == cum_first_orders_b, \
    "dynamics_grid_drawn: итог первых заказов B не равен числу строк first_orders_df"
assert drows[1]["a"][-1] == int((users_new_df["group"] == "A").sum()) == \
    int(visitor_level.loc[visitor_level["group"] == "A", "registered"].sum()) == cum_registered_a, \
    "dynamics_grid_drawn: итог регистраций A не равен числу новых пользователей группы A"
assert drows[1]["b"][-1] == int((users_new_df["group"] == "B").sum()) == \
    int(visitor_level.loc[visitor_level["group"] == "B", "registered"].sum()) == cum_registered_b, \
    "dynamics_grid_drawn: итог регистраций B не равен числу новых пользователей группы B"
assert abs(drows[2]["a"][-1] - float(_fo.loc[_fo["group"] == "A", "revenue"].sum())) < 1e-6 and \
    abs(drows[2]["a"][-1] - cum_revenue_a) < 1e-6, \
    "dynamics_grid_drawn: итог выручки A не равен сумме revenue первых заказов группы A"
assert abs(drows[2]["b"][-1] - float(_fo.loc[_fo["group"] == "B", "revenue"].sum())) < 1e-6 and \
    abs(drows[2]["b"][-1] - cum_revenue_b) < 1e-6, \
    "dynamics_grid_drawn: итог выручки B не равен сумме revenue первых заказов группы B"
assert cum_diff_first_orders == drows[0]["diff"][-1] and cum_diff_registered == drows[1]["diff"][-1] \
    and cum_diff_revenue == drows[2]["diff"][-1], \
    "dynamics_grid_drawn: разности реестра не равны последним точкам строк"
for _key in ("cum_first_orders_a", "cum_first_orders_b", "cum_registered_a", "cum_registered_b",
             "cum_revenue_a", "cum_revenue_b", "cum_diff_first_orders", "cum_diff_registered",
             "cum_diff_revenue"):
    assert _key in REGISTRY, ("dynamics_grid_drawn: ключ реестра не опубликован: " + _key)

print("K3: факты записки подтверждены числами; решение по правилу плана; деньги на посетителя, в день и за "
      "месяц при текущем потоке согласованы; сетка 3×2 — накопленные счётчики и разность B − A, ряды не "
      "убывают, последние точки = итоги окна")
