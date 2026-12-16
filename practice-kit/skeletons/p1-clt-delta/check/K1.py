"""Машинные проверки шага K1 «Оценки и ДИ: value, ratio, перцентиль» — каркас p1-clt-delta,
тип шага estimate.

counts_match_key        — счётчики очистки и групп сходятся с ключом.
conversion_matches_key  — конверсия, эффект, интервал и p-value совпадают с ключом.
aov_matches_key         — средние чеки, эффект, интервал и p-value совпадают с ключом.
value_metric_consistent — средняя выручка на пользователя, разность и интервал согласованы с дисперсиями.
delta_method_consistent — SE отношения равно формуле дельта-метода по пользователям; эффект и интервал согласованы.
percentile_ci_brackets  — бутстреп-интервал перцентиля содержит точечную оценку.
"""
KEY = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))

# counts_match_key
assert n_a == KEY["counts"]["n_a"] and n_b == KEY["counts"]["n_b"], "counts_match_key: размеры групп не совпадают с ключом"
assert x_a == KEY["observed"]["x_a"] and x_b == KEY["observed"]["x_b"], "counts_match_key: покупатели не совпадают с ключом"
assert n_orders == int(KEY["observed"]["x_a"]) + int(KEY["observed"]["x_b"]) == n_buyers_a + n_buyers_b, \
    "counts_match_key: очищенные заказы не равны числу покупателей из ключа"
assert n_users == KEY["counts"]["n_a"] + KEY["counts"]["n_b"], "counts_match_key: пользователи не совпадают с ключом"
assert rows_raw == KEY["counts"]["rows_raw"] and rows_clean == KEY["counts"]["rows_clean"], \
    "counts_match_key: строки очистки не совпадают с ключом"
assert dup_rows == KEY["counts"]["dup_rows"] and users_excluded == KEY["counts"]["users_excluded"], \
    "counts_match_key: дубли или двойные группы не совпадают с ключом"

# conversion_matches_key
obs = KEY["observed"]
assert abs(conv_a - obs["p_a"]) < 1e-8 and abs(conv_b - obs["p_b"]) < 1e-8, \
    "conversion_matches_key: доли групп не совпадают с ключом"
assert abs(conv_effect - obs["effect_primary"]) < 1e-8, "conversion_matches_key: эффект не совпадает с ключом"
assert abs(conv_ci[0] - obs["ci_primary"][0]) < 1e-8 and abs(conv_ci[1] - obs["ci_primary"][1]) < 1e-8, \
    "conversion_matches_key: интервал не совпадает с ключом"
assert abs(conv_p - obs["p_primary"]) < 1e-8, "conversion_matches_key: p-value не совпадает с ключом"

# aov_matches_key
assert abs(aov_a - obs["aov_a"]) < 1e-6 and abs(aov_b - obs["aov_b"]) < 1e-6, \
    "aov_matches_key: средние чеки не совпадают с ключом"
assert abs(aov_effect - obs["effect_secondary"]) < 1e-6, "aov_matches_key: разность средних чеков не совпадает с ключом"
assert abs(aov_ci[0] - obs["ci_secondary"][0]) < 1e-6 and abs(aov_ci[1] - obs["ci_secondary"][1]) < 1e-6, \
    "aov_matches_key: интервал среднего чека не совпадает с ключом"
assert abs(aov_p - obs["p_secondary"]) < 1e-6, "aov_matches_key: p-value среднего чека не совпадает с ключом"

# value_metric_consistent
mean_a = float(users.loc[users["group"] == "A", "revenue"].mean())
mean_b = float(users.loc[users["group"] == "B", "revenue"].mean())
var_a = float(users.loc[users["group"] == "A", "revenue"].var(ddof=1))
var_b = float(users.loc[users["group"] == "B", "revenue"].var(ddof=1))
effect_value = mean_b - mean_a
se_value = math.sqrt(var_a / n_a + var_b / n_b)
assert abs(rev_user_a - mean_a) < 1e-9 and abs(rev_user_b - mean_b) < 1e-9, \
    "value_metric_consistent: средние выручки на пользователя не совпадают с таблицей пользователей"
assert abs(rev_user_effect - effect_value) < 1e-9, "value_metric_consistent: разность средних не совпадает с формой"
assert abs(rev_user_ci[0] - (effect_value - Z * se_value)) < 1e-9 and \
    abs(rev_user_ci[1] - (effect_value + Z * se_value)) < 1e-9, \
    "value_metric_consistent: интервал разности не совпадает с нормальной аппроксимацией"

# delta_method_consistent
for group, ratio, se_delta in (("A", ratio_a, se_delta_a), ("B", ratio_b, se_delta_b)):
    frame = users.loc[users["group"] == group]
    r = frame["revenue"].to_numpy(dtype=float)
    k = frame["sessions"].to_numpy(dtype=float)
    expected_ratio = float(r.sum() / k.sum())
    expected_se = math.sqrt(float((r - expected_ratio * k).var(ddof=1)) / len(r)) / float(k.mean())
    assert abs(ratio - expected_ratio) < 1e-9, f"delta_method_consistent: отношение группы {group} не совпадает"
    assert abs(se_delta - expected_se) < 1e-9, f"delta_method_consistent: SE группы {group} не совпадает с формулой"
effect_ratio = ratio_b - ratio_a
se_diff = math.sqrt(se_delta_a ** 2 + se_delta_b ** 2)
assert abs(rev_sess_effect - effect_ratio) < 1e-9, "delta_method_consistent: эффект отношения не совпадает"
assert abs(rev_sess_se_delta - se_diff) < 1e-9, "delta_method_consistent: SE разности не совпадает с формулой"
assert abs(rev_sess_ci[0] - (effect_ratio - Z * se_diff)) < 1e-9 and \
    abs(rev_sess_ci[1] - (effect_ratio + Z * se_diff)) < 1e-9, \
    "delta_method_consistent: интервал отношения не согласован с SE"
assert rev_sess_se_delta > 0.0 and rev_sess_se_naive > 0.0, "delta_method_consistent: SE должны быть положительны"

# percentile_ci_brackets
assert q95_ci_a[0] <= q95_a <= q95_ci_a[1] and q95_ci_a[0] < q95_ci_a[1], \
    "percentile_ci_brackets: интервал группы A не содержит точечную оценку или вырожден"
assert q95_ci_b[0] <= q95_b <= q95_ci_b[1] and q95_ci_b[0] < q95_ci_b[1], \
    "percentile_ci_brackets: интервал группы B не содержит точечную оценку или вырожден"

print("K1: счётчики, конверсия и средний чек совпали с ключом; value-, ratio- и перцентильные оценки согласованы")
