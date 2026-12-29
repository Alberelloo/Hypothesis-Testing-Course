"""Машинные проверки шага A1 «Проверка плана на данных: SRM и MDE трёх метрик» — каркас p1-clt-delta,
тип validate.

srm_ok                — p-value SRM сходится с ключом и не ниже порога плана.
three_metrics_fixed   — план фиксирует ровно три метрики: основная доля, guardrail-доля, вторичное отношение.
mde_share_consistent  — MDE основной доли равен формуле по объединённой доле; обращение sample_size согласно.
mde_ratio_consistent  — MDE отношения равен формуле через дисперсию дельта-метода по посетителям.
guard_margin_consistent — граница guardrail в п.п. равна guard_margin_rel × p_reg_base и совпадает с планом.
"""
KEY = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
OBS = KEY["observed"]

# srm_ok
assert abs(srm_p - OBS["srm_p"]) < 1e-8, "srm_ok: p-value SRM не совпадает с ключом"
assert srm_p >= float(plan["srm_threshold"]), "srm_ok: p-value SRM ниже порога плана — оценки не считаются"
assert abs(share_b_hat - n_b / (n_a + n_b)) < 1e-12, "srm_ok: доля B не равна счётчикам групп"
assert n_a == KEY["counts"]["n_a"] and n_b == KEY["counts"]["n_b"], "srm_ok: размеры групп не совпадают с ключом"
assert abs(srm_chi2 - OBS["srm_chi2"]) < 1e-8, "srm_ok: хи-квадрат не совпадает с ключом"

# three_metrics_fixed
assert isinstance(metrics, list) and len(metrics) == 3, "three_metrics_fixed: в плане не три метрики"
assert [m["role"] for m in metrics] == ["primary", "guardrail", "secondary"], \
    "three_metrics_fixed: роли метрик не primary/guardrail/secondary"
assert [m["kind"] for m in metrics] == ["share", "share", "ratio"], \
    "three_metrics_fixed: виды метрик не share/share/ratio"
assert all(isinstance(m.get("unit"), str) and m["unit"].strip() for m in metrics), \
    "three_metrics_fixed: у метрики нет единицы"
assert all(isinstance(m.get("name"), str) and m["name"].strip() for m in metrics), \
    "three_metrics_fixed: у метрики нет имени"
assert len({m["name"] for m in metrics}) == 3, "three_metrics_fixed: метрики не различаются"

# mde_share_consistent — формула по объединённой доле и фактическим объёмам групп
expected_share = (z_alpha + z_power) * math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n_a + 1.0 / n_b))
assert abs(mde_share_abs - expected_share) < 1e-12, \
    "mde_share_consistent: MDE доли не равен формуле (z+zp)·sqrt(p(1−p)(1/nA+1/nB))"
assert abs(p_pool - (x_a + x_b) / (n_a + n_b)) < 1e-12, "mde_share_consistent: p_pool не объединённая доля"
assert abs(p_a_hat - x_a / n_a) < 1e-12, "mde_share_consistent: p_a_hat не доля группы A"
assert abs(mde_share_rel - mde_share_abs / p_a_hat) < 1e-12, \
    "mde_share_consistent: относительный MDE доли не к доле группы A"
assert mde_abs_plan == float(plan["mde_abs_plan"]), "mde_share_consistent: плановый MDE не из плана"
assert n_min_share == sample_size(p_pool, mde_abs_plan, share_b_hat, alpha, power), \
    "mde_share_consistent: плановый объём не равен sample_size на параметрах плана"
lo, hi = 1e-9, 0.2
for _ in range(100):
    mid = (lo + hi) / 2.0
    if sample_size(p_pool, mid, share_b_hat, alpha, power) > n_a + n_b:
        lo = mid
    else:
        hi = mid
mde_tool = (lo + hi) / 2.0
assert abs(mde_tool - mde_share_abs) < 5e-4, \
    (f"mde_share_consistent: обращение sample_size ({mde_tool:.6f}) расходится с MDE формулы "
     f"({mde_share_abs:.6f}) больше допуска 0.0005")
assert volume_share == ("хватает" if mde_share_abs <= mde_abs_plan else "не хватает"), \
    "mde_share_consistent: строка об объёме не по правилу"

# mde_ratio_consistent
expected_ratio = (z_alpha + z_power) * math.sqrt(ratio_var_a + ratio_var_b)
assert abs(mde_ratio_abs - expected_ratio) < 1e-9, \
    "mde_ratio_consistent: MDE отношения не равен (z+zp)·sqrt(Var_A+Var_B)"
assert abs(se_ratio_a ** 2 - ratio_var_a) < 1e-12 and abs(se_ratio_b ** 2 - ratio_var_b) < 1e-12, \
    "mde_ratio_consistent: SE групп не квадратный корень из дисперсий дельта-метода"
assert abs(mde_ratio_rel - mde_ratio_abs / r_a) < 1e-12, "mde_ratio_consistent: относительный MDE не к r_a"
assert ratio_var_a > 0.0 and ratio_var_b > 0.0 and mde_ratio_abs > 0.0, \
    "mde_ratio_consistent: дисперсия не положительна"
for group, r_hat, var_hat in (("A", r_a, ratio_var_a), ("B", r_b, ratio_var_b)):
    frame = visitor_level.loc[visitor_level["group"] == group]
    x = frame["first_revenue"].to_numpy(dtype=float)
    y = frame["first_order"].to_numpy(dtype=float)
    rr, vv = var_ratio_delta(x, y)
    assert abs(r_hat - rr) < 1e-9, f"mde_ratio_consistent: r_{group} не равен ΣX/ΣY"
    assert abs(r_hat - OBS["r_a" if group == "A" else "r_b"]) < 1e-8, \
        f"mde_ratio_consistent: r_{group} не совпадает с ключом"
    assert abs(var_hat - vv) < 1e-9, f"mde_ratio_consistent: Var_{group} не по формуле отношения"
assert mde_ratio_vs_effect == ("больше" if mde_ratio_rel > (r_b / r_a - 1.0) else "не больше"), \
    "mde_ratio_consistent: строка сравнения MDE с эффектом не по правилу"

# guard_margin_consistent
assert abs(reg_margin_abs - float(plan["guard_margin_abs"])) < 1e-12, \
    "guard_margin_consistent: граница не из плана"
assert abs(reg_margin_abs - KEY["params"]["guard_margin_abs"]) < 1e-9, \
    "guard_margin_consistent: граница не совпадает с ключом"
expected_margin = float(plan["guard_margin_rel"]) * float(KEY["params"]["p_reg_base"])
assert abs(reg_margin_abs - expected_margin) < 1e-12, \
    "guard_margin_consistent: граница не равна guard_margin_rel × p_reg_base"
assert 0.0 < reg_margin_abs < 0.2, "guard_margin_consistent: граница вне разумного коридора"

print("A1: SRM в допуске; три метрики плана; MDE доли — формула и обращение sample_size; "
      "MDE отношения — дисперсия дельта-метода; граница guardrail в п.п.")
