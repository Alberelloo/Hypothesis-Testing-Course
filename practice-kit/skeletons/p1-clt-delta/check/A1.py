"""Машинные проверки шага A1 «Проверка плана на данных: SRM и MDE двух метрик» — каркас p1-clt-delta,
тип шага validate.

srm_ok               — p-value SRM сходится с ключом и не ниже порога плана.
two_metrics_fixed    — план фиксирует ровно две метрики: основная доля и вторичная отношение, с единицами.
mde_share_consistent — MDE доли равен формуле по объединённой доле; плановый объём — через sample_size;
                       обращение sample_size при фактическом объёме согласовано с MDE формулы.
mde_ratio_consistent — MDE отношения равен формуле через дисперсию дельта-метода по группам.
"""
KEY = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))

# srm_ok
assert abs(srm_pvalue - KEY["observed"]["srm_pvalue"]) < 1e-8, "srm_ok: p-value SRM не совпадает с ключом"
assert srm_pvalue >= float(plan["srm_threshold"]), "srm_ok: p-value SRM ниже порога плана — оценки не считаются"
assert abs(share_b_hat - n_b / (n_a + n_b)) < 1e-12, "srm_ok: доля B не равна счётчикам групп"
assert n_a == KEY["counts"]["n_a"] and n_b == KEY["counts"]["n_b"], "srm_ok: размеры групп не совпадают с ключом"

# two_metrics_fixed
assert isinstance(metrics, list) and len(metrics) == 2, "two_metrics_fixed: в плане не две метрики"
assert [m["role"] for m in metrics] == ["primary", "secondary"], "two_metrics_fixed: роли метрик не primary/secondary"
assert [m["kind"] for m in metrics] == ["share", "ratio"], "two_metrics_fixed: виды метрик не доля/отношение"
assert all(isinstance(m.get("unit"), str) and m["unit"].strip() for m in metrics), \
    "two_metrics_fixed: у метрики нет единицы"
assert all(isinstance(m.get("name"), str) and m["name"].strip() for m in metrics), \
    "two_metrics_fixed: у метрики нет имени"
assert metrics[0]["name"] != metrics[1]["name"], "two_metrics_fixed: метрики не различаются"

# mde_share_consistent — формула по объединённой доле и фактическим объёмам групп
expected_share = (z_alpha + z_power) * math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n_a + 1.0 / n_b))
assert abs(mde_share_abs - expected_share) < 1e-12, \
    "mde_share_consistent: MDE доли не равен формуле (z+zp)·sqrt(p(1−p)(1/nA+1/nB))"
assert abs(p_pool - (x_a + x_b) / (n_a + n_b)) < 1e-12, "mde_share_consistent: p_pool не объединённая доля"
assert abs(mde_share_rel - mde_share_abs / p_a_hat) < 1e-12, \
    "mde_share_consistent: относительный MDE доли не к доле группы A"
assert mde_abs_plan == float(plan["mde_abs_plan"]), "mde_share_consistent: плановый MDE не из плана"
assert n_min_share == sample_size(p_pool, mde_abs_plan, share_b_hat, alpha, power), \
    "mde_share_consistent: плановый объём не равен sample_size на параметрах плана"
# обращение sample_size при фактическом объёме: какое mde_abs даёт тот же размер выборки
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
     f"({mde_share_abs:.6f}) больше допуска 0.0005 — разные приближения")

# mde_ratio_consistent
expected_ratio = (z_alpha + z_power) * math.sqrt(ratio_var_a + ratio_var_b)
assert abs(mde_ratio_abs - expected_ratio) < 1e-9, \
    "mde_ratio_consistent: MDE отношения не равен (z+zp)·sqrt(Var_A+Var_B)"
assert abs(se_ratio_a ** 2 - ratio_var_a) < 1e-12 and abs(se_ratio_b ** 2 - ratio_var_b) < 1e-12, \
    "mde_ratio_consistent: SE групп не квадратный корень из дисперсий дельта-метода"
assert abs(mde_ratio_rel - mde_ratio_abs / r_a) < 1e-12, "mde_ratio_consistent: относительный MDE не к r_a"
assert ratio_var_a > 0.0 and ratio_var_b > 0.0 and mde_ratio_abs > 0.0, "mde_ratio_consistent: дисперсия не положительна"
assert abs(r_a - float(users.loc[users["group"] == "A", "revenue"].sum()
                       / users.loc[users["group"] == "A", "sessions"].sum())) < 1e-9, \
    "mde_ratio_consistent: r_a не равен отношению сумм"
assert abs(r_b - float(users.loc[users["group"] == "B", "revenue"].sum()
                       / users.loc[users["group"] == "B", "sessions"].sum())) < 1e-9, \
    "mde_ratio_consistent: r_b не равен отношению сумм"

print("A1: SRM в допуске; две метрики плана; MDE доли — формула и обращение sample_size; MDE отношения — "
      "дисперсия дельта-метода по группам")
