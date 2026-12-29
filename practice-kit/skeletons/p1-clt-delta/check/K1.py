"""Машинные проверки шага K1 «Эффект и доверительный интервал по двум метрикам» — каркас p1-clt-delta,
тип шага estimate.

counts_match_key         — счётчики очистки и групп сходятся с ключом.
conversion_matches_key   — доли, эффект, интервал и p-value доли совпадают с ключом.
delta_method_consistent  — дисперсия отношения по группам равна формуле через s_X², s_Y², s_XY и равна
                           Var(X−r̂Y)/(n·Ȳ²); эффект, SE и интервал согласованы.
ratio_effect_consistent  — разность, SE, интервал и p-value отношения независимо пересчитаны из CSV.
scenario_ratio_significant — p-value отношения ниже уровня значимости плана на этом сиде.
"""
KEY = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))

# counts_match_key
assert n_a == KEY["counts"]["n_a"] and n_b == KEY["counts"]["n_b"], "counts_match_key: размеры групп не совпадают с ключом"
assert x_a == KEY["observed"]["x_a"] and x_b == KEY["observed"]["x_b"], "counts_match_key: покупатели не совпадают с ключом"
assert n_orders == int(KEY["observed"]["x_a"]) + int(KEY["observed"]["x_b"]), \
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
assert abs(conv_ci_lo - obs["ci_primary"][0]) < 1e-8 and abs(conv_ci_hi - obs["ci_primary"][1]) < 1e-8, \
    "conversion_matches_key: интервал не совпадает с ключом"
assert abs(conv_p - obs["p_primary"]) < 1e-8, "conversion_matches_key: p-value не совпадает с ключом"
assert abs(conv_rel - obs["relative_primary"]) < 1e-8, "conversion_matches_key: относительный эффект не совпадает с ключом"
assert abs(conv_se - obs["se_primary"]) < 1e-8, "conversion_matches_key: SE разности не совпадает с ключом"

# delta_method_consistent — две алгебраически эквивалентные формы дисперсии отношения по группам
for group, r_hat, var_hat, se_hat in (("A", r_a, ratio_var_a, se_ratio_a), ("B", r_b, ratio_var_b, se_ratio_b)):
    frame = users.loc[users["group"] == group]
    x = frame["revenue"].to_numpy(dtype=float)
    y = frame["sessions"].to_numpy(dtype=float)
    n = len(x)
    mx, my = float(x.mean()), float(y.mean())
    sxx, syy = float(x.var(ddof=1)), float(y.var(ddof=1))
    sxy = float(np.cov(x, y, ddof=1)[0, 1])
    expected_ratio = float(x.sum() / y.sum())
    closed = (sxx / my ** 2 - 2.0 * mx * sxy / my ** 3 + mx ** 2 * syy / my ** 4) / n
    linearized = float((x - expected_ratio * y).var(ddof=1)) / (n * my ** 2)
    assert abs(r_hat - expected_ratio) < 1e-9, f"delta_method_consistent: отношение группы {group} не равно ΣX/ΣY"
    assert abs(var_hat - closed) < 1e-9, f"delta_method_consistent: Var группы {group} не равна формуле отношения"
    assert abs(var_hat - linearized) < 1e-9, \
        f"delta_method_consistent: Var группы {group} не равна Var(X−r̂Y)/(n·Ȳ²)"
    assert abs(se_hat - math.sqrt(var_hat)) < 1e-9, f"delta_method_consistent: SE группы {group} не из дисперсии"
    assert var_hat > 0.0, f"delta_method_consistent: дисперсия группы {group} не положительна"
expected_se = math.sqrt(ratio_var_a + ratio_var_b)
assert abs(ratio_se - expected_se) < 1e-9, "delta_method_consistent: SE разности не равна sqrt(Var_A + Var_B)"
assert abs(ratio_effect - (r_b - r_a)) < 1e-9, "delta_method_consistent: эффект отношения не равен r_B − r_A"
assert abs(ratio_ci_lo - (ratio_effect - z_alpha * expected_se)) < 1e-9, \
    "delta_method_consistent: нижняя граница интервала отношения не из нормальной аппроксимации"
assert abs(ratio_ci_hi - (ratio_effect + z_alpha * expected_se)) < 1e-9, \
    "delta_method_consistent: верхняя граница интервала отношения не из нормальной аппроксимации"
assert abs(ratio_p - math.erfc(abs(ratio_effect / expected_se) / math.sqrt(2.0))) < 1e-9, \
    "delta_method_consistent: p-value отношения не из z-статистики"
# относительный эффект и его ДИ — второй шаг дельта-метода
expected_rel = r_b / r_a - 1.0
expected_rel_se = math.sqrt((r_b ** 2 / r_a ** 4) * ratio_var_a + ratio_var_b / r_a ** 2)
assert abs(ratio_rel - expected_rel) < 1e-9, "delta_method_consistent: относительный эффект не r_B/r_A − 1"
assert abs(ratio_rel_ci_lo - (expected_rel - z_alpha * expected_rel_se)) < 1e-9 and \
    abs(ratio_rel_ci_hi - (expected_rel + z_alpha * expected_rel_se)) < 1e-9, \
    "delta_method_consistent: интервал относительного эффекта не из второго шага дельта-метода"

# ratio_effect_consistent — независимый пересчёт из CSV (без переменных эталонов)
raw_sessions = pd.read_csv("data/sessions.csv")
raw_assign = pd.read_csv("data/assignments.csv")
dedup = raw_sessions.drop_duplicates()
multi = raw_assign.groupby("user_id")["group"].nunique()
bad = multi[multi > 1].index
clean = dedup[~dedup["user_id"].isin(bad)]
by_user = clean.groupby("user_id").agg(group=("group", "first"), revenue=("revenue", "sum"),
                                       sessions=("session_id", "count"))
res = {}
for group in ("A", "B"):
    part = by_user.loc[by_user["group"] == group]
    xx = part["revenue"].to_numpy(dtype=float)
    yy = part["sessions"].to_numpy(dtype=float)
    rr = float(xx.sum() / yy.sum())
    vv = float((xx - rr * yy).var(ddof=1)) / (len(xx) * float(yy.mean()) ** 2)
    res[group] = (rr, vv)
ra, va = res["A"]
rb, vb = res["B"]
delta = rb - ra
se_csv = math.sqrt(va + vb)
p_csv = math.erfc(abs(delta / se_csv) / math.sqrt(2.0))
assert abs(ratio_a - ra) < 1e-9 and abs(ratio_b - rb) < 1e-9, "ratio_effect_consistent: оценки не сходятся с CSV"
assert abs(ratio_effect - delta) < 1e-9, "ratio_effect_consistent: разность не сходится с CSV"
assert abs(ratio_se - se_csv) < 1e-9, "ratio_effect_consistent: SE не сходится с CSV"
assert abs(ratio_ci_lo - (delta - z_alpha * se_csv)) < 1e-9 and \
    abs(ratio_ci_hi - (delta + z_alpha * se_csv)) < 1e-9, "ratio_effect_consistent: интервал не сходится с CSV"
assert abs(ratio_p - p_csv) < 1e-9, "ratio_effect_consistent: p-value не сходится с CSV"

# scenario_ratio_significant — сценарий канонического сида 5100: p-value отношения ниже alpha.
# На соседних сидах (--seed для kit_seed) значимость отношения не гарантирована (например, 5103: p = 0.158),
# поэтому проверка сценария не валит сборку соседнего сида.
if KEY["seed"] == 5100:
    assert ratio_p < alpha, "scenario_ratio_significant: p-value отношения не ниже alpha на каноническом сиде"

print("K1: счётчики и конверсия совпали с ключом; дисперсия отношения — формула и альтернативная форма; "
      "эффект, интервал и p-value пересчитаны из CSV; p_ratio < alpha")
