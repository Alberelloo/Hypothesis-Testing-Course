"""Эталон шага D1 «Дизайн пилота: объём, мощность инъекцией и бюджет» — каркас p3-offline, тип шага design.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: параметры плана data/plan.json; исходы пользователей из шага L1.
Артефакт: таблица дизайна, таблица мощности, таблица разброса на истории.
Инструменты: sample_size.
Проверки: check/D1.py — n_fixed_matches_tool, design_budget_ok, power_injection_ok,
power_bought_by_units, sd_history_consistent.
"""
NUMBERS = (
    "n_fixed",
    "n_fixed_a",
    "n_fixed_b",
    "n_design",
    "n_design_a",
    "n_design_b",
    "n_half",
    "days_needed",
    "weeks_design",
    "days_pool",
    "n_pool",
    "breakeven",
    "inject_repeats",
    "power_injection",
    "power_mcse",
    "power_half",
    "power_half_mcse",
    "sd_repeats",
    "sd_aa",
    "sd_aa_mcse",
    "se_theory",
)

mde_abs = float(plan["mde_abs"])
alpha = float(plan["alpha"])
power_plan = float(plan["power"])
per_day = int(plan["users_per_day"])
days_pool = publish("days_pool", int(plan["days"]), "int")
n_pool = publish("n_pool", len(users), "int")
breakeven = publish("breakeven", mde_abs, "pp2")

# Фиксированный тест — точка отсчёта: инструмент каркаса, деление по сплиту с округлением вверх
n_fixed = publish("n_fixed", int(sample_size(plan["p_base"], mde_abs, share_b, alpha, power_plan)), "int")
n_fixed_b = math.ceil(n_fixed * share_b)
n_fixed_a = publish("n_fixed_a", n_fixed - n_fixed_b, "int")
n_fixed_b = publish("n_fixed_b", n_fixed_b, "int")

# Выбранный дизайн: тот же объём, дни и недели при дневном потоке, бюджет против пула
n_design = publish("n_design", n_fixed, "int")
n_design_a = publish("n_design_a", n_fixed_a, "int")
n_design_b = publish("n_design_b", n_fixed_b, "int")
days_needed = publish("days_needed", math.ceil(n_fixed / per_day), "int")
weeks_design = publish("weeks_design", math.ceil(days_needed / 7), "int")
n_half = publish("n_half", n_design // 2, "int")

y_all = users["order"].to_numpy().astype(float)
n_history = len(y_all)
p_hat = float(y_all.mean())
z_crit = float(NormalDist().inv_cdf(1.0 - alpha / 2.0))


def injection_power(n_sample, repeats, seed):
    """Мощность инъекцией: единицы истории пересэмплируются с возвращением, метка группы рисуется заново,
    не-конвертированные в B переводятся в конвертированных с вероятностью q = MDE / (1 − базовая доля)."""
    rng = np.random.default_rng(seed)
    nb = math.ceil(n_sample * share_b)
    na = n_sample - nb
    q = mde_abs / (1.0 - p_hat)
    hits = 0
    for _ in range(repeats):
        idx = rng.integers(0, n_history, size=n_sample)
        y = y_all[idx]
        perm = rng.permutation(n_sample)
        ya = y[perm[:na]]
        yb = y[perm[na:]].copy()
        flip = (yb == 0) & (rng.random(nb) < q)
        yb = yb + flip.astype(float)
        xa = float(ya.sum())
        xb = float(yb.sum())
        pa = xa / na
        pb = xb / nb
        pool = (xa + xb) / n_sample
        se = math.sqrt(pool * (1.0 - pool) * (1.0 / na + 1.0 / nb))
        z = (pb - pa) / se
        if abs(z) > z_crit:
            hits += 1
    power = hits / repeats
    mcse = math.sqrt(power * (1.0 - power) / repeats)
    return float(power), float(mcse)


# Мощность выбранного дизайна при пороге окупаемости и мощность при половинном объёме
inject_repeats = publish("inject_repeats", 800, "int")
power_injection = injection_power(n_design, 800, 2027)[0]
power_injection = publish("power_injection", power_injection, "f3")
power_mcse = publish("power_mcse", math.sqrt(power_injection * (1.0 - power_injection) / inject_repeats), "f4")
power_half = injection_power(n_half, 800, 2028)[0]
power_half = publish("power_half", power_half, "f3")
power_half_mcse = publish("power_half_mcse", math.sqrt(power_half * (1.0 - power_half) / inject_repeats), "f4")

# Разброс оценки на истории: пересплит меток на уровне пользователя при выбранном объёме
sd_repeats = publish("sd_repeats", 800, "int")
rng_sd = np.random.default_rng(2024)
sd_effects = []
for _ in range(800):
    idx = rng_sd.integers(0, n_history, size=n_design)
    y = y_all[idx]
    is_b = rng_sd.random(n_design) < share_b
    sd_effects.append(float(y[is_b].mean() - y[~is_b].mean()))
sd_aa = publish("sd_aa", float(np.std(sd_effects, ddof=1)), "f5")
sd_aa_mcse = publish("sd_aa_mcse", sd_aa / math.sqrt(2.0 * (sd_repeats - 1)), "f5")
se_theory = publish("se_theory", math.sqrt(p_hat * (1.0 - p_hat) * (1.0 / n_fixed_a + 1.0 / n_fixed_b)), "f5")

design_table = pd.DataFrame([
    {"параметр": "базовая доля", "значение": f"{plan['p_base']:.4f}"},
    {"параметр": "порог окупаемости (MDE)", "значение": f"{mde_abs:.4f} абсолютно"},
    {"параметр": "сплит", "значение": f"доля B {share_b:.2f}"},
    {"параметр": "уровень значимости / мощность", "значение": f"{alpha} / {power_plan}"},
    {"параметр": "объём фиксированного теста", "значение": f"{n_fixed} (A {n_fixed_a}, B {n_fixed_b})"},
    {"параметр": "выбранный дизайн", "значение": f"{n_design} пользователей, A {n_design_a}, B {n_design_b}"},
    {"параметр": "дни и недели", "значение": f"{days_needed} дней, {weeks_design} недель при {per_day} пользователях в день"},
    {"параметр": "бюджет", "значение": f"пул {days_pool} дней, {n_pool} пользователей; хватает: {days_needed <= days_pool}"},
    {"параметр": "порог окупаемости", "значение": f"{breakeven:.4f}: нижняя граница интервала должна быть выше"},
])
power_table = pd.DataFrame([
    {"объём": n_design, "повторы": inject_repeats, "мощность": f"{power_injection:.3f}",
     "MCSE": f"{power_mcse:.4f}", "вывод": "плановая мощность с учётом MCSE"},
    {"объём": n_half, "повторы": inject_repeats, "мощность": f"{power_half:.3f}",
     "MCSE": f"{power_half_mcse:.4f}", "вывод": "половинный объём теряет мощность"},
])
history_table = pd.DataFrame([
    {"величина": "SD оценки на истории", "значение": f"{sd_aa:.5f}", "MCSE": f"{sd_aa_mcse:.5f}"},
    {"величина": "теоретическая SE", "значение": f"{se_theory:.5f}", "MCSE": "—"},
    {"величина": "отношение SD / SE", "значение": f"{sd_aa / se_theory:.3f}", "MCSE": "—"},
])
print(f"D1: фиксированный объём {n_fixed} (A {n_fixed_a}, B {n_fixed_b}) → {days_needed} дней, {weeks_design} недель, "
      f"пул {n_pool}; мощность инъекцией {power_injection:.3f} ± {power_mcse:.3f} (план {power_plan}); "
      f"половинный объём {power_half:.3f} ± {power_half_mcse:.3f}; SD на истории {sd_aa:.5f} против SE {se_theory:.5f}; "
      f"порог окупаемости {breakeven:.4f}")
design_table, power_table, history_table
