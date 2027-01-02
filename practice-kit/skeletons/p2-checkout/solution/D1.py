"""Эталон шага D1 «План теста до данных» — каркас p2-checkout, тип design.

Входы: план теста data/plan.json (гипотеза, стороны, роли метрик, параметры дизайна, правило решения).
Артефакт: таблица плана и таблица объёма — MDE в абсолютных и относительных единицах, размер выборки
инструментом sample_size при сплите плана и при равном, цена неравного сплита, длительность в днях и неделях.
Части `# %%` — ячейки teacher-ноутбука; проверки — check/D1.py (исполняются на сборке).
"""
import json
import math
from pathlib import Path

import pandas as pd

plan = json.loads(Path("data/plan.json").read_text(encoding="utf-8"))
alpha = float(plan["alpha"])
power = float(plan["power"])
ni_margin = float(plan["ni_margin"])
srm_threshold = float(plan["srm_threshold"])
p_base = float(plan["p_base"])
mde_abs = float(plan["mde_abs"])
share_b = float(plan["share_b"])
EQUAL_SPLIT = 0.5                      # равный сплит — точка сравнения для цены неравного
DAYS_PER_WEEK = 7

# %% Таблица плана

NUMBERS = (
    "p_base", "mde_abs", "mde_rel", "share_b", "n_plan", "n_a_plan", "n_b_plan",
    "n_plan_equal", "split_cost_rel", "days_window", "days_needed", "duration_weeks",
)

plan_table = pd.DataFrame([
    {"пункт плана": "гипотеза", "значение": f"`{plan['metric_primary']}` в группе B выше"},
    {"пункт плана": "сторона теста по основной метрике",
     "значение": "двусторонний" if plan["primary_two_sided"] else "односторонний"},
    {"пункт плана": "роли метрик",
     "значение": (f"основная — `{plan['metric_primary']}`; контрольная — `{plan['metric_guard']}`; "
                  f"вторичная — `{plan['metric_secondary']}`")},
    {"пункт плана": "уровень значимости", "значение": format_number(alpha, "f2")},
    {"пункт плана": "мощность", "значение": format_number(power, "f2")},
    {"пункт плана": "граница неухудшения", "значение": format_number(ni_margin, "pp3")},
    {"пункт плана": "порог проверки сплита", "значение": format_number(srm_threshold, "p3")},
    {"пункт плана": "доля группы B", "значение": format_number(share_b, "pct1")},
    {"пункт плана": "правило решения", "значение": plan["decision_rule"]},
])
display(plan_table)

# %% Объём выборки по плану

p_base = publish("p_base", p_base, "pct2", kind="condition")
mde_abs = publish("mde_abs", mde_abs, "pp2", kind="condition")
mde_rel = publish("mde_rel", mde_abs / p_base, "pct1")
share_b = publish("share_b", share_b, "pct1", kind="condition")
n_plan = publish("n_plan", sample_size(p_base, mde_abs, share_b, alpha, power), "int")
n_b = math.ceil(n_plan * share_b)
n_a_plan = publish("n_a_plan", n_plan - n_b, "int")
n_b_plan = publish("n_b_plan", n_b, "int")

# %% Цена неравного сплита и длительность

n_plan_equal = publish("n_plan_equal", sample_size(p_base, mde_abs, EQUAL_SPLIT, alpha, power), "int")
split_cost_rel = publish("split_cost_rel", n_plan / n_plan_equal - 1.0, "pct1")
days_window = publish("days_window", int(plan["days"]), "int", kind="condition")
days_needed = publish("days_needed", math.ceil(n_plan / float(plan["users_per_day"])), "int")
duration_weeks = publish("duration_weeks", math.ceil(days_needed / DAYS_PER_WEEK), "int")

volume_table = pd.DataFrame([
    {"сплит": f"план: доля B {format_number(share_b, 'pct1')}", "размер выборки": n_plan,
     "группа A": n_a_plan, "группа B": n_b_plan},
    {"сплит": "равный", "размер выборки": n_plan_equal, "группа A": math.ceil(n_plan_equal * EQUAL_SPLIT),
     "группа B": n_plan_equal - math.ceil(n_plan_equal * EQUAL_SPLIT)},
])
volume_table.loc[len(volume_table)] = {
    "сплит": "цена неравного сплита", "размер выборки": format_number(split_cost_rel, "pct1"),
    "группа A": f"нужно дней: {days_needed}", "группа B": f"недель: {duration_weeks}"}
display(volume_table)
