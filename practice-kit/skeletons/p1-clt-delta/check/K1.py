"""Машинные проверки шага K1 «Эффект и доверительный интервал по трём метрикам» — каркас p1-clt-delta,
тип estimate.

counts_match_key       — счётчики очистки и групп сходятся с ключом.
primary_matches_key    — доли, эффект, интервал, SE и p-value основной метрики совпадают с ключом.
guardrail_matches_key  — доли регистраций, эффект, SE, верхняя граница и p-value неухудшения сходятся с ключом.
ratio_matches_key      — отношение, дисперсии по формуле, эффект, интервал и p-value совпадают с ключом.
decision_matches_key   — строки decision и aov_vs_zero согласованы с числами и планом.
"""
KEY = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
OBS = KEY["observed"]
COUNTS = KEY["counts"]

# counts_match_key
assert n_a == COUNTS["n_a"] and n_b == COUNTS["n_b"], "counts_match_key: размеры групп не совпадают с ключом"
assert x_a == OBS["x_a"] and x_b == OBS["x_b"], "counts_match_key: первые заказы не совпадают с ключом"
assert g_a == OBS["g_a"] and g_b == OBS["g_b"], "counts_match_key: регистрации не совпадают с ключом"
assert visitors_clean == n_a + n_b == COUNTS["visitors_rows_clean"], \
    "counts_match_key: население не совпадает с ключом"
assert first_orders == OBS["x_a"] + OBS["x_b"] and first_orders == COUNTS["first_orders"], \
    "counts_match_key: первые заказы не из ключа"
assert dup_rows == COUNTS["dup_rows"] and both_group_visitors == COUNTS["both_group_visitors"], \
    "counts_match_key: дубли или двойные группы не совпадают с ключом"
assert users_new == COUNTS["users_new_clean"] and users_existing == COUNTS["users_existing"], \
    "counts_match_key: пользователи не совпадают с ключом"
assert orders_clean == COUNTS["first_orders"] + COUNTS["repeat_orders"] + COUNTS["existing_orders"]

# primary_matches_key
assert abs(conv_a - OBS["p_a"]) < 1e-8 and abs(conv_b - OBS["p_b"]) < 1e-8, \
    "primary_matches_key: доли групп не совпадают с ключом"
assert abs(conv_effect - OBS["effect_primary"]) < 1e-8, "primary_matches_key: эффект не совпадает с ключом"
assert abs(conv_rel - OBS["relative_primary"]) < 1e-8, "primary_matches_key: относительный эффект не совпадает"
assert abs(conv_se - OBS["se_primary"]) < 1e-8, "primary_matches_key: SE разности не совпадает с ключом"
assert abs(conv_p - OBS["p_primary"]) < 1e-8, "primary_matches_key: p-value не совпадает с ключом"
assert abs(conv_ci_lo - OBS["ci_primary"][0]) < 1e-8 and abs(conv_ci_hi - OBS["ci_primary"][1]) < 1e-8, \
    "primary_matches_key: интервал не совпадает с ключом"
assert conv_p == primary["p_value"], "primary_matches_key: p-value не из effect_estimate"
assert abs(conv_effect - (x_b / n_b - x_a / n_a)) < 1e-12, "primary_matches_key: эффект не B − A"
assert abs(conv_a - x_a / n_a) < 1e-12 and abs(conv_b - x_b / n_b) < 1e-12, \
    "primary_matches_key: знаменатель не все назначенные очищенные посетители"

# guardrail_matches_key
assert abs(reg_a - OBS["reg_a"]) < 1e-8 and abs(reg_b - OBS["reg_b"]) < 1e-8, \
    "guardrail_matches_key: доли регистраций не совпадают с ключом"
assert abs(reg_effect - OBS["effect_guard"]) < 1e-8, "guardrail_matches_key: эффект не совпадает с ключом"
assert abs(reg_se - OBS["se_guard"]) < 1e-8, "guardrail_matches_key: SE не совпадает с ключом"
assert abs(reg_upper - OBS["ni_upper"]) < 1e-8, "guardrail_matches_key: верхняя граница не совпадает с ключом"
assert abs(p_ni - OBS["p_ni"]) < 1e-8, "guardrail_matches_key: p_ni не совпадает с ключом"
assert abs(reg_margin_abs - OBS["guard_margin_abs"]) < 1e-8, \
    "guardrail_matches_key: граница не совпадает с ключом"
assert bool(ni["proven"]) == bool(OBS["ni_proven"]), "guardrail_matches_key: вердикт не совпадает с ключом"
assert abs(reg_a - g_a / n_a) < 1e-12 and abs(reg_b - g_b / n_b) < 1e-12, \
    "guardrail_matches_key: знаменатель не назначенные новые посетители"
z_one = NormalDist().inv_cdf(1.0 - alpha)
assert abs(reg_upper - (reg_effect + z_one * reg_se)) < 1e-9, \
    "guardrail_matches_key: верхняя граница не из одностороннего интервала"

# ratio_matches_key — дисперсия отношения дельта-методом по посетителям (две эквивалентные формы)
for group, r_hat, var_hat, se_hat in (("A", aov_a, ratio_var_a, se_ratio_a),
                                       ("B", aov_b, ratio_var_b, se_ratio_b)):
    frame = visitor_level.loc[visitor_level["group"] == group]
    x = frame["first_revenue"].to_numpy(dtype=float)
    y = frame["first_order"].to_numpy(dtype=float)
    n = len(x)
    mx, my = float(x.mean()), float(y.mean())
    sxx, syy = float(x.var(ddof=1)), float(y.var(ddof=1))
    sxy = float(np.cov(x, y, ddof=1)[0, 1])
    expected_ratio = float(x.sum() / y.sum())
    closed = (sxx / my ** 2 - 2.0 * mx * sxy / my ** 3 + mx ** 2 * syy / my ** 4) / n
    linearized = float((x - expected_ratio * y).var(ddof=1)) / (n * my ** 2)
    assert abs(r_hat - expected_ratio) < 1e-9, f"ratio_matches_key: отношение группы {group} не ΣX/ΣY"
    assert abs(var_hat - closed) < 1e-9, f"ratio_matches_key: Var группы {group} не по формуле отношения"
    assert abs(var_hat - linearized) < 1e-9, f"ratio_matches_key: Var группы {group} не Var(X−r̂Y)/(n·Ȳ²)"
    assert abs(se_hat - math.sqrt(var_hat)) < 1e-9, f"ratio_matches_key: SE группы {group} не из дисперсии"
    assert var_hat > 0.0, f"ratio_matches_key: дисперсия группы {group} не положительна"
    assert abs(r_hat - OBS["r_a" if group == "A" else "r_b"]) < 1e-8, \
        f"ratio_matches_key: r̂ группы {group} не совпадает с ключом"
    assert abs(var_hat - OBS["var_ratio_a" if group == "A" else "var_ratio_b"]) < 1e-4 * max(1.0, var_hat), \
        f"ratio_matches_key: Var группы {group} не совпадает с ключом"
expected_se = math.sqrt(ratio_var_a + ratio_var_b)
assert abs(aov_se - expected_se) < 1e-9, "ratio_matches_key: SE разности не sqrt(Var_A + Var_B)"
assert abs(aov_effect - (aov_b - aov_a)) < 1e-9, "ratio_matches_key: эффект не r_B − r_A"
assert abs(aov_rel - (aov_b / aov_a - 1.0)) < 1e-12, "ratio_matches_key: относительный эффект не r_B/r_A − 1"
assert abs(aov_ci_lo - (aov_effect - z_alpha * expected_se)) < 1e-9 and \
    abs(aov_ci_hi - (aov_effect + z_alpha * expected_se)) < 1e-9, \
    "ratio_matches_key: интервал не из нормальной аппроксимации"
assert abs(aov_p - math.erfc(abs(aov_effect / expected_se) / math.sqrt(2.0))) < 1e-9, \
    "ratio_matches_key: p-value не из z-статистики"
assert abs(aov_effect - OBS["effect_ratio"]) < 1e-6 and abs(aov_rel - OBS["relative_ratio"]) < 1e-8, \
    "ratio_matches_key: эффект отношения не совпадает с ключом"
assert abs(aov_ci_lo - OBS["ci_ratio"][0]) < 1e-6 and abs(aov_ci_hi - OBS["ci_ratio"][1]) < 1e-6, \
    "ratio_matches_key: интервал отношения не совпадает с ключом"
assert abs(aov_p - OBS["p_ratio"]) < 1e-8 and abs(aov_se - OBS["se_ratio"]) < 1e-6, \
    "ratio_matches_key: SE или p-value отношения не совпадают с ключом"

# naive_vs_delta: наивная SE по первым заказам = SD выручки первых заказов / sqrt(число первых заказов);
# при одном первом заказе на посетителя она совпадает с дельта-методом до округления (R2).
for group, x_group, naive_hat, delta_hat in (("A", x_a, naive_se_a, se_ratio_a),
                                              ("B", x_b, naive_se_b, se_ratio_b)):
    frame = visitor_level.loc[visitor_level["group"] == group]
    rev = frame.loc[frame["first_order"] == 1, "first_revenue"].to_numpy(dtype=float)
    assert len(rev) == x_group, f"naive_vs_delta: число первых заказов группы {group} не равно x_{group.lower()}"
    naive_expected = float(rev.std(ddof=1)) / math.sqrt(len(rev))
    assert abs(naive_hat - naive_expected) < 1e-9, \
        f"naive_vs_delta: наивная SE группы {group} не равна SD/√n заказов"
    assert abs(delta_hat - math.sqrt(ratio_var_a if group == "A" else ratio_var_b)) < 1e-9, \
        f"naive_vs_delta: SE дельта-метода группы {group} не из дисперсии"
    assert naive_hat > 0.0 and abs(naive_hat - delta_hat) <= 0.01 * delta_hat, \
        f"naive_vs_delta: наивная SE группы {group} расходится с дельта-методом больше 1 %"
expected_vs = ("совпадают до округления" if (
    format_number(naive_se_a, "f1") == format_number(se_ratio_a, "f1")
    and format_number(naive_se_b, "f1") == format_number(se_ratio_b, "f1")) else "расходятся")
assert naive_vs_delta == expected_vs, \
    "naive_vs_delta: строка сравнения не согласована с числами naive_se/SE дельта-метода"
assert naive_vs_delta in ("совпадают до округления", "расходятся")

# decision_matches_key
expected_decision = "rollout" if primary["proven"] and ni["proven"] else "hold"
assert decision == expected_decision == KEY["verdict"]["decision"], \
    "decision_matches_key: решение не следует правилу плана или ключу"
assert decision in ("rollout", "hold"), "decision_matches_key: решение вне rollout/hold"
if decision == "rollout":
    assert conv_p < alpha and conv_ci_lo > 0.0 and bool(ni["proven"]), \
        "decision_matches_key: выкатка без условий правила"
else:
    assert not (conv_p < alpha and conv_ci_lo > 0.0 and bool(ni["proven"])), \
        "decision_matches_key: hold при выполненных условиях"
expected_zero = ("нижняя граница выше нуля" if aov_ci_lo > 0.0
                 else "интервал накрывает ноль" if aov_ci_hi > 0.0 else "верхняя граница ниже нуля")
assert aov_vs_zero == expected_zero, "decision_matches_key: строка aov_vs_zero не по интервалу среднего чека"
assert aov_vs_zero in ("нижняя граница выше нуля", "интервал накрывает ноль", "верхняя граница ниже нуля")

print("K1: счётчики, основная метрика, guardrail и отношение совпали с ключом; решение и aov_vs_zero — по числам")
