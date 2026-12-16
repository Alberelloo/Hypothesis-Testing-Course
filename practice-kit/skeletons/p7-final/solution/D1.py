"""Эталон шага D1 «План теста» — каркас p7-final, тип шага design.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: параметры плана из data/plan.json.
Артефакт: таблица плана теста, правило решения, список критериев плана с пометкой о расчёте мощности.
Инструменты: sample_size.
Проверки: check/D1.py — n_matches_tool, duration_weeks.
"""
NUMBERS = (
    "mde_abs",
    "mde_rel",
    "share_b",
    "n_plan",
    "n_b_plan",
    "n_a_plan",
    "days_needed",
    "duration_weeks",
    "n_plan_equal",
)

mde_abs = publish("mde_abs", float(plan["mde_abs"]), "pp2")
mde_rel = publish("mde_rel", mde_abs / float(plan["p_base"]), "pct1")
share_b = publish("share_b", float(plan["share_b"]), "f2")

# Размер выборки — инструмент каркаса для двух долей при сплите плана; деление по сплиту — с округлением вверх
n_plan = publish("n_plan", int(sample_size(plan["p_base"], mde_abs, share_b, plan["alpha"], plan["power"])), "int")
n_b_plan = publish("n_b_plan", math.ceil(n_plan * share_b), "int")
n_a_plan = publish("n_a_plan", n_plan - n_b_plan, "int")

# Длительность: дни с округлением вверх, затем целые недели (окно содержит целое число недельных циклов)
per_day = int(plan["users_per_day"])
days_needed = publish("days_needed", math.ceil(n_plan / per_day), "int")
duration_weeks = publish("duration_weeks", math.ceil(days_needed / 7), "int")

# Цена неравного сплита: тот же инструмент при равном сплите
n_plan_equal = publish("n_plan_equal",
                       int(sample_size(plan["p_base"], mde_abs, 0.5, plan["alpha"], plan["power"])), "int")

plan_table = pd.DataFrame([
    {"параметр": "гипотеза", "значение": "H0: эффект B − A по основной метрике = 0; H1: ≠ 0 (двусторонняя)"},
    {"параметр": "роль: основная", "значение": plan["metric_primary"]},
    {"параметр": "роль: вторичная", "значение": plan["metric_secondary"] + " (покупатели; семейство из плана)"},
    {"параметр": "роль: контрольная", "значение": plan["metric_guard"] + " (неухудшение, граница из плана)"},
    {"параметр": "MDE", "значение": f"{mde_abs:.4f} абсолютно, {mde_rel:.4f} относительно"},
    {"параметр": "сплит", "значение": f"доля B {share_b:.2f}"},
    {"параметр": "уровень значимости / мощность", "значение": f"{plan['alpha']} / {plan['power']}"},
    {"параметр": "размер выборки", "значение": f"{n_plan} (A {n_a_plan}, B {n_b_plan}); для равного сплита {n_plan_equal}"},
    {"параметр": "длительность", "значение": f"{days_needed} дней → {duration_weeks} недель при {per_day} в день"},
    {"параметр": "правило решения", "значение": plan["decision_rule"]},
    {"параметр": "правило остановки", "значение": f"тест останавливается один раз по истечении окна; {plan['srm_rule']}"},
])

# Мощность рассчитана только для основного эффекта; неухудшение — на шаге валидации
criteria = pd.DataFrame([
    {"критерий": "основная метрика, двусторонний z-тест", "для чего решение": "есть ли эффект",
     "мощность рассчитана": "да (размер выборки выше)"},
    {"критерий": "контрольная метрика, проверка неухудшения", "для какого решения": "нет ли вреда сверх границы",
     "мощность рассчитана": "нет — шаг валидации"},
])
print(f"D1: MDE {mde_abs:.4f} ({mde_rel:.1%}); размер {n_plan} (A {n_a_plan}, B {n_b_plan}), "
      f"{days_needed} дней, {duration_weeks} недель; равный сплит стоил бы {n_plan_equal}")
plan_table, criteria
