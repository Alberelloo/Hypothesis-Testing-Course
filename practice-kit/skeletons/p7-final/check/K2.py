"""Машинные проверки шага K2 «Графики и таблица к решению» — каркас p7-final, тип шага present.

weekly_table_matches_key  — суммы по неделям и объединённый эффект совпадают с ключом кейса.
guard_picture_matches_key — числа контрольной метрики в таблице совпадают с ключом.
"""
truth = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
key = truth["observed"]

# weekly_table_matches_key
assert weeks == len(weekly) == math.ceil(int(plan["days"]) / 7), "weekly_table_matches_key: число недель не соответствует окну плана"
assert list(weekly["неделя"]) == list(range(1, weeks + 1)), "weekly_table_matches_key: недели идут не подряд"
assert int(weekly["A"].sum()) == key["n_a"] and int(weekly["B"].sum()) == key["n_b"], \
    "weekly_table_matches_key: суммы по неделям не равны размерам групп из ключа"
assert int(weekly["заказы A"].sum()) == key["x_a"] and int(weekly["заказы B"].sum()) == key["x_b"], \
    "weekly_table_matches_key: заказы по неделям не равны заказам из ключа"
pooled_effect = key["x_b"] / key["n_b"] - key["x_a"] / key["n_a"]
assert abs(pooled_effect - key["effect_primary"]) <= 1e-9, "weekly_table_matches_key: объединённый эффект не совпадает с ключом"
assert effect_weekly_min <= effect_weekly_first <= effect_weekly_max, "weekly_table_matches_key: эффект первой недели вне диапазона"
assert effect_weekly_min <= effect_weekly_last <= effect_weekly_max, "weekly_table_matches_key: эффект последней недели вне диапазона"
assert weekly["p-value"].between(0.0, 1.0).all() and abs(p_weekly_max - float(weekly["p-value"].max())) <= 1e-12, \
    "weekly_table_matches_key: p-value по неделям некорректны"
assert weekly["доля группы B"].between(0.0, 1.0).all(), "weekly_table_matches_key: доли групп по неделям некорректны"

# guard_picture_matches_key
assert abs(ni_upper - key["ni_upper"]) <= 1e-9 and abs(effect_guard - key["effect_guard"]) <= 1e-9, \
    "guard_picture_matches_key: числа контрольной метрики не совпадают с ключом"
values = guard_picture.set_index("величина")["значение"]
assert values.loc["граница неухудшения из плана"] == float(plan["ni_margin"]), "guard_picture_matches_key: граница плана искажена"
assert (values.loc["верхняя граница одностороннего интервала"] > values.loc["граница неухудшения из плана"]) != key["ni_proven"], \
    "guard_picture_matches_key: соотношение верхней границы и границы плана противоречит ключу"
print("K2: таблица по неделям и числа контрольной метрики совпадают с ключом")
