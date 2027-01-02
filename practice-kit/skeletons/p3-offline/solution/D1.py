"""Эталон шага D1 «План пилота на своём логе: объём, недели и порог окупаемости» — каркас p3-offline, тип design.

Входы: план data/plan.json (метрики, параметры дизайна, порог окупаемости, правило решения); история — исходы
группы A из таблицы «пользователь × группа» (L1).
Артефакт: таблица плана, таблица объёма и бюджета, таблица мощности (формула и инъекция эффекта на истории),
таблица разброса оценки при пересплите истории.
Части `# %%` — ячейки teacher-ноутбука; проверки — check/D1.py (исполняются на сборке).
"""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

plan = json.loads(Path("data/plan.json").read_text(encoding="utf-8"))
alpha = float(plan["alpha"])
power = float(plan["power"])
ni_margin = float(plan["ni_margin"])
srm_threshold = float(plan["srm_threshold"])
p_base = float(plan["p_base"])
breakeven = float(plan["mde_abs"])       # порог окупаемости плана = MDE: эффект ниже него запуск не оправдывает
share_b = float(plan["share_b"])
users_per_day = float(plan["users_per_day"])
DAYS_PER_WEEK = 7
INJECT_REPEATS = 800                     # повторов инъекции: MCSE мощности около 0.015 при мощности около 0.8
SEED_INJECT = 2027
SEED_SPLIT = 2024

# %% Таблица плана

NUMBERS = (
    "p_base", "breakeven", "breakeven_rel", "share_b", "n_plan", "n_a_plan", "n_b_plan", "days_needed",
    "weeks_design", "days_pool", "n_pool", "budget_ok", "users_per_day", "n_half", "p_history", "inject_repeats", "power_formula",
    "power_injection", "power_mcse", "power_half_formula", "power_half", "power_half_mcse", "power_verdict",
    "sd_repeats", "sd_split", "sd_split_mcse", "se_theory", "sd_ratio",
)

roles = {m["role"]: m["name"] for m in plan["metrics"]}
plan_table = pd.DataFrame([
    {"пункт плана": "гипотеза и сторона теста", "значение": f"`{roles['primary']}` в группе B выше; тест двусторонний"},
    {"пункт плана": "роли метрик", "значение": (f"основная — `{roles['primary']}`; контрольная — `{roles['guard']}`; "
                                                 f"вторичная — `{roles['secondary']}`")},
    {"пункт плана": "уровень значимости", "значение": format_number(alpha, "f2")},
    {"пункт плана": "мощность", "значение": format_number(power, "f2")},
    {"пункт плана": "порог окупаемости (MDE плана)", "значение": format_number(breakeven, "pp2") + " абсолютно"},
    {"пункт плана": "граница неухудшения", "значение": format_number(ni_margin, "pp3")},
    {"пункт плана": "порог проверки сплита", "значение": format_number(srm_threshold, "p3")},
    {"пункт плана": "доля группы B", "значение": format_number(share_b, "pct1")},
    {"пункт плана": "правило решения", "значение": plan["decision_rule"]},
])
display(plan_table)

# %% Объём по инструменту, полные недели и бюджет против пула

p_base = publish("p_base", p_base, "pct2", kind="condition")
breakeven = publish("breakeven", breakeven, "pp2", kind="condition")
breakeven_rel = publish("breakeven_rel", breakeven / p_base, "pct1")
share_b = publish("share_b", share_b, "pct1", kind="condition")
n_plan = publish("n_plan", sample_size(p_base, breakeven, share_b, alpha, power), "int")
n_b_plan = math.ceil(n_plan * share_b)
n_a_plan = publish("n_a_plan", n_plan - n_b_plan, "int")
n_b_plan = publish("n_b_plan", n_b_plan, "int")
days_needed = publish("days_needed", math.ceil(n_plan / users_per_day), "int")
weeks_design = publish("weeks_design", math.ceil(days_needed / DAYS_PER_WEEK), "int")
days_pool = publish("days_pool", int(plan["days"]), "int", kind="condition")
n_pool = publish("n_pool", n_users, "int")
budget_ok = publish("budget_ok", "хватает" if weeks_design * DAYS_PER_WEEK <= days_pool else "не хватает", "str")
users_per_day = publish("users_per_day", users_per_day, "f0", kind="condition")

volume_table = pd.DataFrame([
    {"объём": "фиксированный тест при пороге окупаемости", "пользователей": n_plan, "A": n_a_plan, "B": n_b_plan,
     "дней потока": days_needed, "полных недель": weeks_design},
    {"объём": "записанный лог", "пользователей": n_pool, "A": n_a, "B": n_b, "дней потока": days_observed,
     "полных недель": weeks_total},
])
display(volume_table)

# %% Мощность при пороге окупаемости: формула и инъекция эффекта на истории

history = user_level.loc[user_level["group"] == "A", "order"].to_numpy(dtype=float)   # исходы контроля — история
p_history = float(history.mean())
n_half = publish("n_half", n_plan // 2, "int")
p_history = publish("p_history", p_history, "pct2")
inject_repeats = publish("inject_repeats", INJECT_REPEATS, "int")
power_formula = publish("power_formula", power_at_volume(n_a_plan, n_b_plan, p_history, breakeven, alpha), "f3")
n_half_b = math.ceil(n_half * share_b)
power_half_formula = publish("power_half_formula",
                             power_at_volume(n_half - n_half_b, n_half_b, p_history, breakeven, alpha), "f3")


def injection_power(n_total: int, repeats: int, seed: int) -> tuple[float, float]:
    """Мощность инъекцией: единицы истории пересэмплируются с возвращением до объёма n_total, метка группы
    рисуется заново с плановым сплитом, не-конвертированные в B переводятся в конвертированные с вероятностью
    q = MDE / (1 − доля истории) — в ожидании это даёт абсолютный сдвиг MDE. Мощность — доля повторов с p-value
    ниже alpha; MCSE — стандартная ошибка этой доли."""
    rng = np.random.default_rng(seed)
    n_b = math.ceil(n_total * share_b)
    n_a = n_total - n_b
    q = breakeven / (1.0 - p_history)
    hits = 0
    for _ in range(repeats):
        y = history[rng.integers(0, len(history), size=n_total)]
        is_b = rng.random(n_total) < share_b
        flip = is_b & (y == 0.0) & (rng.random(n_total) < q)
        y_b = y + flip.astype(float)
        res = z_test_props(int(y[~is_b].sum()), int((~is_b).sum()), int(y_b[is_b].sum()), int(is_b.sum()), alpha)
        hits += res["p_value"] < alpha
    estimate = hits / repeats
    return estimate, math.sqrt(estimate * (1.0 - estimate) / repeats)


power_injection, power_mcse = injection_power(n_plan, INJECT_REPEATS, SEED_INJECT)
power_injection = publish("power_injection", power_injection, "f3")
power_mcse = publish("power_mcse", power_mcse, "f4")
power_half, power_half_mcse = injection_power(n_half, INJECT_REPEATS, SEED_INJECT + 1)
power_half = publish("power_half", power_half, "f3")
power_half_mcse = publish("power_half_mcse", power_half_mcse, "f4")
power_verdict = publish("power_verdict",
                        "формула подтверждается на истории" if abs(power_injection - power_formula) <= 3.0 * power_mcse
                        else "формула и история расходятся", "str")

power_table = pd.DataFrame([
    {"объём": f"{n_plan} (план)", "мощность по формуле": format_number(power_formula, "f3"),
     "мощность инъекцией": format_number(power_injection, "f3"), "MCSE": format_number(power_mcse, "f4"),
     "вывод": power_verdict},
    {"объём": f"{n_half} (половина)", "мощность по формуле": format_number(power_half_formula, "f3"),
     "мощность инъекцией": format_number(power_half, "f3"), "MCSE": format_number(power_half_mcse, "f4"),
     "вывод": "половинный объём теряет мощность"},
])
display(power_table)

# %% Разброс оценки при пересплите истории против теоретической SE; таблица дизайна

sd_repeats = publish("sd_repeats", INJECT_REPEATS, "int")
rng_split = np.random.default_rng(SEED_SPLIT)
relabel = np.zeros(sd_repeats)
for i in range(sd_repeats):
    y = history[rng_split.integers(0, len(history), size=n_plan)]
    is_b = rng_split.random(n_plan) < share_b
    relabel[i] = y[is_b].mean() - y[~is_b].mean()
sd_split = publish("sd_split", float(np.std(relabel, ddof=1)), "f5")
sd_split_mcse = publish("sd_split_mcse", sd_split / math.sqrt(2.0 * (sd_repeats - 1)), "f5")
se_theory = publish("se_theory", math.sqrt(p_history * (1.0 - p_history) * (1.0 / n_a_plan + 1.0 / n_b_plan)), "f5")
sd_ratio = publish("sd_ratio", sd_split / se_theory, "f3")

history_table = pd.DataFrame([
    {"величина": "SD оценки при пересплите истории", "значение": format_number(sd_split, "f5"),
     "MCSE": format_number(sd_split_mcse, "f5")},
    {"величина": "теоретическая SE при том же объёме", "значение": format_number(se_theory, "f5"), "MCSE": "—"},
    {"величина": "отношение SD / SE", "значение": format_number(sd_ratio, "f3"), "MCSE": "—"},
])
design_table = pd.DataFrame([
    {"параметр": "порог окупаемости", "значение": f"{format_number(breakeven, 'pp2')} абсолютно = {format_number(breakeven_rel, 'pct1')} к базе"},
    {"параметр": "объём фиксированного теста", "значение": f"{n_plan} (A {n_a_plan}, B {n_b_plan})"},
    {"параметр": "длительность", "значение": f"{days_needed} дней → {weeks_design} полных недель при {format_number(users_per_day, 'f0')} пользователях в день"},
    {"параметр": "бюджет", "значение": f"лог {days_pool} дней, {n_pool} пользователей — {budget_ok}"},
    {"параметр": "мощность при пороге окупаемости", "значение": f"формула {format_number(power_formula, 'f3')}, инъекция {format_number(power_injection, 'f3')} ± {format_number(power_mcse, 'f4')}"},
])
display(history_table)
display(design_table)
