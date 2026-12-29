"""Эталон шага A1 «Проверка плана на данных: SRM и MDE трёх метрик» — каркас p1-clt-delta, тип validate.

Входы: очищенное население посетителей (L1); план — data/plan.json (три метрики, alpha, power, share_b,
srm_threshold, mde_abs_plan, guard_margin_rel, guard_margin_abs).
Артефакт: таблица SRM, таблица MDE, граница guardrail в п.п.
Инструменты: sample_size (сверка MDE доли), var_ratio_delta (дисперсия отношения).
Проверки: check/A1.py — srm_ok, three_metrics_fixed, mde_share_consistent, mde_ratio_consistent,
guard_margin_consistent.
"""
from statistics import NormalDist

NUMBERS = (
    "srm_chi2",
    "share_b_hat",
    "srm_p",
    "p_a_hat",
    "p_pool",
    "mde_share_abs",
    "mde_share_rel",
    "mde_abs_plan",
    "n_min_share",
    "volume_share",
    "r_a",
    "se_ratio_a",
    "r_b",
    "se_ratio_b",
    "mde_ratio_abs",
    "mde_ratio_rel",
    "mde_ratio_vs_effect",
    "reg_margin_abs",
)

alpha = float(plan["alpha"])
power = float(plan["power"])
z_alpha = NormalDist().inv_cdf(1.0 - alpha / 2.0)
z_power = NormalDist().inv_cdf(power)
metrics = plan["metrics"]
assert len(metrics) == 3, "план фиксирует три метрики"
assert [m["role"] for m in metrics] == ["primary", "guardrail", "secondary"]

# ---- SRM: сплит против плана; пока p-value ниже порога, оценки не считаются
total = n_a + n_b
share_plan = float(plan["share_b"])
expected_b = total * share_plan
chi2 = (n_b - expected_b) ** 2 / expected_b + (n_a - (total - expected_b)) ** 2 / (total - expected_b)
srm_chi2 = publish("srm_chi2", chi2, "f2")
share_b_hat = publish("share_b_hat", n_b / total, "f4")
srm_p = publish("srm_p", math.erfc(math.sqrt(chi2 / 2.0)), "p3")
assert srm_p >= float(plan["srm_threshold"]), "SRM сработал: оценки не считаются"
srm_table = pd.DataFrame([
    {"группа": "A", "посетителей": n_a, "доля": format_number(n_a / total, "f4")},
    {"группа": "B", "посетителей": n_b, "доля": format_number(share_b_hat, "f4")},
])
print(f"A1: SRM chi2 {format_number(srm_chi2, 'f2')}, p-value {format_number(srm_p, 'p3')} при пороге "
      f"{plan['srm_threshold']}; доля B {share_b_hat:.4f}")
print(srm_table.to_string(index=False))

# ---- MDE основной метрики (ITT-доля первого заказа): объединённая доля, фактические объёмы групп
u_a = visitor_level.loc[visitor_level["group"] == "A"]
u_b = visitor_level.loc[visitor_level["group"] == "B"]
x_a = int(u_a["first_order"].sum())
x_b = int(u_b["first_order"].sum())
p_a_hat = publish("p_a_hat", x_a / n_a, "pct2")
p_pool = publish("p_pool", (x_a + x_b) / total, "f4")
se_share = math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n_a + 1.0 / n_b))
mde_share_abs = publish("mde_share_abs", (z_alpha + z_power) * se_share, "f4")
mde_share_rel = publish("mde_share_rel", mde_share_abs / p_a_hat, "pct2")
mde_abs_plan = publish("mde_abs_plan", float(plan["mde_abs_plan"]), "f3")
n_min_share = publish("n_min_share", sample_size(p_pool, mde_abs_plan, share_b_hat, alpha, power), "int")

# ---- Дисперсия отношения дельта-методом по посетителям: r̂ = ΣX/ΣY; формула — лекция 02,
# ячейка l02-delta-method, раздел «Сквозной пример: отношение двух средних — шаги 1–4».
def ratio_delta_stats(frame):
    x = frame["first_revenue"].to_numpy(dtype=float)
    y = frame["first_order"].to_numpy(dtype=float)
    n = len(x)
    mx, my = float(x.mean()), float(y.mean())
    sxx = float(x.var(ddof=1))
    syy = float(y.var(ddof=1))
    sxy = float(np.cov(x, y, ddof=1)[0, 1])
    r, var = var_ratio_delta(x, y)
    return float(r), float(var), n, mx, my, sxx, syy, sxy


ratio_a_raw, ratio_var_a, n_ratio_a, mx_a, my_a, sxx_a, syy_a, sxy_a = ratio_delta_stats(u_a)
ratio_b_raw, ratio_var_b, n_ratio_b, mx_b, my_b, sxx_b, syy_b, sxy_b = ratio_delta_stats(u_b)
r_a = publish("r_a", ratio_a_raw, "f1")
se_ratio_a = publish("se_ratio_a", math.sqrt(ratio_var_a), "f1")
r_b = publish("r_b", ratio_b_raw, "f1")
se_ratio_b = publish("se_ratio_b", math.sqrt(ratio_var_b), "f1")
ratio_se_mde = math.sqrt(ratio_var_a + ratio_var_b)
mde_ratio_abs = publish("mde_ratio_abs", (z_alpha + z_power) * ratio_se_mde, "f1")
mde_ratio_rel = publish("mde_ratio_rel", mde_ratio_abs / r_a, "pct2")
ratio_effect_preview = r_b - r_a
ratio_rel_preview = r_b / r_a - 1.0
volume_share = publish("volume_share", "хватает" if mde_share_abs <= mde_abs_plan else "не хватает", "str")
mde_ratio_vs_effect = publish(
    "mde_ratio_vs_effect", "больше" if mde_ratio_rel > ratio_rel_preview else "не больше", "str")

# ---- Граница guardrail в абсолютных единицах: та же граница плана, что и guard_margin_rel × p_reg_base
reg_margin_abs = publish("reg_margin_abs", float(plan["guard_margin_abs"]), "pp2")
assert reg_margin_abs > 0.0

mde_table = pd.DataFrame([
    {"метрика": metrics[0]["name"], "единица": metrics[0]["unit"], "базовый уровень": format_number(p_a_hat, "pct2"),
     "SE": format_number(se_share, "f4"), "MDE абс.": format_number(mde_share_abs, "pp2"),
     "MDE отн.": format_number(mde_share_rel, "pct2"), "плановый MDE": format_number(mde_abs_plan, "pp2"),
     "объём": volume_share},
    {"метрика": metrics[1]["name"], "единица": metrics[1]["unit"],
     "базовый уровень": format_number(float(u_a["registered"].mean()), "pct2"),
     "SE": format_number(math.sqrt(float(u_a["registered"].mean()) * (1 - float(u_a["registered"].mean())) / n_a
                                   + float(u_b["registered"].mean()) * (1 - float(u_b["registered"].mean())) / n_b),
                         "f4"),
     "MDE абс.": "—", "MDE отн.": "—", "плановый MDE": "—", "объём": "—"},
    {"метрика": metrics[2]["name"], "единица": metrics[2]["unit"], "базовый уровень": format_number(r_a, "f1") + " ₽",
     "SE": format_number(ratio_se_mde, "f1") + " ₽", "MDE абс.": format_number(mde_ratio_abs, "f1") + " ₽",
     "MDE отн.": format_number(mde_ratio_rel, "pct2"), "плановый MDE": "—",
     "объём": "MDE > эффекта" if mde_ratio_vs_effect == "больше" else "MDE ≤ эффекта"},
])
print(f"A1: MDE доли {format_number(mde_share_abs, 'f4')} ({format_number(mde_share_rel, 'pct2')}) при плановом "
      f"{format_number(mde_abs_plan, 'f4')}; плановый объём {format_number(n_min_share, 'int')} при фактическом "
      f"{format_number(n_a + n_b, 'int')}; вывод об объёме: {volume_share}")
print(f"A1: отношение A {format_number(r_a, 'f1')} ₽ (SE {format_number(se_ratio_a, 'f1')}), "
      f"B {format_number(r_b, 'f1')} ₽ (SE {format_number(se_ratio_b, 'f1')}); MDE {format_number(mde_ratio_abs, 'f1')} ₽ "
      f"({format_number(mde_ratio_rel, 'pct2')}) против фактического эффекта {format_number(ratio_effect_preview, 'f1')} ₽ "
      f"({format_number(ratio_rel_preview, 'pct1')}) — {mde_ratio_vs_effect}")
print(f"A1: граница guardrail {format_number(reg_margin_abs, 'pp2')}")
print(mde_table.to_string(index=False))
mde_table
