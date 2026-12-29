"""Эталон шага A1 «Проверка плана на данных: SRM и MDE двух метрик» — каркас p1-clt-delta, тип шага validate.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: очищенный журнал и таблица «пользователь × группа» (L1); план — data/plan.json (две метрики, alpha,
power, share_b, srm_threshold, mde_abs_plan).
Артефакт: таблица SRM и таблица MDE: метрика, единица, базовый уровень, SE, MDE абсолютный и относительный.
Инструменты: sample_size (сверка MDE доли обращением).
Проверки: check/A1.py — srm_ok, two_metrics_fixed, mde_share_consistent, mde_ratio_consistent.
"""
from statistics import NormalDist

NUMBERS = (
    "srm_pvalue",
    "share_b_hat",
    "p_pool",
    "mde_share_abs",
    "mde_share_rel",
    "r_a",
    "se_ratio_a",
    "r_b",
    "se_ratio_b",
    "mde_ratio_abs",
    "mde_ratio_rel",
    "volume_share",
    "mde_ratio_vs_effect",
    "n_min_share",
    "mde_abs_plan",
)

alpha = float(plan["alpha"])
power = float(plan["power"])
z_alpha = NormalDist().inv_cdf(1.0 - alpha / 2.0)
z_power = NormalDist().inv_cdf(power)
metrics = plan["metrics"]
assert len(metrics) == 2, "план фиксирует две метрики"


def srm_p(n_a, n_b, share):
    """p-value хи-квадрат (одна степень свободы) счётчиков групп против сплита плана."""
    total = n_a + n_b
    expected_b = total * share
    chi2 = (n_b - expected_b) ** 2 / expected_b + (n_a - (total - expected_b)) ** 2 / (total - expected_b)
    return math.erfc(math.sqrt(chi2 / 2.0))


# ---- SRM: сплит против плана; пока p-value ниже порога, оценки не считаются
srm_pvalue = publish("srm_pvalue", srm_p(n_a, n_b, float(plan["share_b"])), "p3")
share_b_hat = publish("share_b_hat", n_b / (n_a + n_b), "f4")
assert srm_pvalue >= float(plan["srm_threshold"]), "SRM сработал: оценки не считаются"
srm_table = pd.DataFrame([
    {"группа": "A", "пользователей": n_a, "доля": format_number(n_a / (n_a + n_b), "f4")},
    {"группа": "B", "пользователей": n_b, "доля": format_number(share_b_hat, "f4")},
])
print(f"A1: SRM p-value {format_number(srm_pvalue, 'p3')} при пороге {plan['srm_threshold']}; доля B {share_b_hat:.4f}")
print(srm_table.to_string(index=False))

# ---- MDE основной метрики (доля пользователей с заказом): объединённая доля, фактические объёмы групп
x_a = int(users.loc[users["group"] == "A", "orders"].sum())
x_b = int(users.loc[users["group"] == "B", "orders"].sum())
p_a_hat = x_a / n_a
p_b_hat = x_b / n_b
p_pool = publish("p_pool", (x_a + x_b) / (n_a + n_b), "f4")
se_share = math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n_a + 1.0 / n_b))
mde_share_abs = publish("mde_share_abs", (z_alpha + z_power) * se_share, "f4")
mde_share_rel = publish("mde_share_rel", mde_share_abs / p_a_hat, "pct2")
mde_abs_plan = publish("mde_abs_plan", float(plan["mde_abs_plan"]), "f3")
n_min_share = publish("n_min_share", sample_size(p_pool, mde_abs_plan, share_b_hat, alpha, power), "int")


# ---- Дисперсия отношения дельта-методом по пользователям: formula отношения с s_X², s_Y², s_XY
def ratio_delta_stats(frame):
    """r̂ = ΣX/ΣY; Var(r̂) = 1/n [s_X²/Ȳ² − 2 X̄ s_XY/Ȳ³ + X̄² s_Y²/Ȳ⁴] (выборочные, ddof=1)."""
    x = frame["revenue"].to_numpy(dtype=float)
    y = frame["sessions"].to_numpy(dtype=float)
    n = len(x)
    mx, my = float(x.mean()), float(y.mean())
    sxx = float(x.var(ddof=1))
    syy = float(y.var(ddof=1))
    sxy = float(np.cov(x, y, ddof=1)[0, 1])
    var = (sxx / my ** 2 - 2.0 * mx * sxy / my ** 3 + mx ** 2 * syy / my ** 4) / n
    return float(x.sum() / y.sum()), float(var), n, mx, my, sxx, syy, sxy


ratio_a_raw, ratio_var_a, n_ratio_a, mx_a, my_a, sxx_a, syy_a, sxy_a = ratio_delta_stats(
    users.loc[users["group"] == "A"])
ratio_b_raw, ratio_var_b, n_ratio_b, mx_b, my_b, sxx_b, syy_b, sxy_b = ratio_delta_stats(
    users.loc[users["group"] == "B"])
r_a = publish("r_a", ratio_a_raw, "f1")
se_ratio_a = publish("se_ratio_a", math.sqrt(ratio_var_a), "f1")
r_b = publish("r_b", ratio_b_raw, "f1")
se_ratio_b = publish("se_ratio_b", math.sqrt(ratio_var_b), "f1")
ratio_se_mde = math.sqrt(ratio_var_a + ratio_var_b)
mde_ratio_abs = publish("mde_ratio_abs", (z_alpha + z_power) * ratio_se_mde, "f1")
mde_ratio_rel = publish("mde_ratio_rel", mde_ratio_abs / r_a, "pct2")
ratio_effect_preview = r_b - r_a
ratio_rel_preview = r_b / r_a - 1.0
# Выводы об объёме — строки по правилу плана, а не утверждения под конкретный сид:
# основная метрика — MDE не выше планового; отношение — относительный MDE против фактического относительного эффекта.
volume_share = publish("volume_share", "хватает" if mde_share_abs <= mde_abs_plan else "не хватает", "str")
mde_ratio_vs_effect = publish(
    "mde_ratio_vs_effect", "больше" if mde_ratio_rel > ratio_rel_preview else "не больше", "str")

mde_table = pd.DataFrame([
    {"метрика": metrics[0]["name"], "единица": metrics[0]["unit"], "базовый уровень": format_number(p_a_hat, "pct2"),
     "SE": format_number(se_share, "f4"), "MDE абс.": format_number(mde_share_abs, "pp2"),
     "MDE отн.": format_number(mde_share_rel, "pct2"), "плановый MDE": format_number(mde_abs_plan, "pp2"),
     "объём": volume_share},
    {"метрика": metrics[1]["name"], "единица": metrics[1]["unit"], "базовый уровень": format_number(r_a, "f1") + " ₽",
     "SE": format_number(ratio_se_mde, "f1") + " ₽", "MDE абс.": format_number(mde_ratio_abs, "f1") + " ₽",
     "MDE отн.": format_number(mde_ratio_rel, "pct2"), "плановый MDE": "—",
     "объём": "MDE > эффекта" if mde_ratio_vs_effect == "больше" else "MDE ≤ эффекта"},
])
print(f"A1: MDE доли {format_number(mde_share_abs, 'f4')} ({format_number(mde_share_rel, 'pct2')}) при плановом "
      f"{format_number(mde_abs_plan, 'f4')}; плановый объём {format_number(n_min_share, 'int')} при фактическом "
      f"{format_number(n_users, 'int')}")
print(f"A1: отношение A {format_number(r_a, 'f1')} ₽ (SE {format_number(se_ratio_a, 'f1')}), "
      f"B {format_number(r_b, 'f1')} ₽ (SE {format_number(se_ratio_b, 'f1')}); MDE {format_number(mde_ratio_abs, 'f1')} ₽ "
      f"({format_number(mde_ratio_rel, 'pct2')}) против фактического эффекта {format_number(ratio_effect_preview, 'f1')} ₽ "
      f"({format_number(ratio_rel_preview, 'pct1')})")
print(mde_table.to_string(index=False))
mde_table
