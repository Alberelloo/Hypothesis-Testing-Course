"""Эталон шага D1 «План теста до данных» — каркас p2-checkout, тип шага design.

КОНТРАКТ (ENV-34a): реализация (ENV-34b) написана поверх параметров плана кейса и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: нет (шаг до данных; параметры плана — вход кейса).
Артефакт: таблица плана и правило решения.
Инструменты: sample_size.
Проверки: check/D1.py — n_matches_tool, duration_weeks.
"""
# Ключи, которые эталон пишет в реестр чисел; тексты каркаса ссылаются на них как n.<ключ> (плейсхолдер n).
NUMBERS = (
    "n_plan",      # плановый размер выборки — обе группы вместе
    "duration_weeks", # длительность теста в целых неделях
    "mde_abs",     # MDE плана в абсолютных долях
    "share_b",     # доля группы B в сплите
)

# Параметры плана — из файла плана кейса (`data/plan.json`): зафиксированы до данных и после не меняются.
plan = json.loads(Path("data/plan.json").read_text(encoding="utf-8"))
mde_abs = publish("mde_abs", plan["mde_abs"], "pp2", kind="condition")
share_b = publish("share_b", plan["share_b"], "pct1", kind="condition")

# Размер выборки — инструмент каркаса: двусторонняя альтернатива и параметры плана.
n_plan = publish("n_plan", sample_size(plan["p_base"], mde_abs, share_b, plan["alpha"], plan["power"]), "int")
n_b_plan = math.ceil(n_plan * share_b)
n_a_plan = n_plan - n_b_plan

# Длительность — целые недели: чтобы эффект не смешивался с недельной сезонностью, округляем вверх.
days_needed = math.ceil(n_plan / plan["users_per_day"])
duration_weeks = publish("duration_weeks", max(1, math.ceil(days_needed / 7)), "int")

plan_table = pd.DataFrame([
    {"параметр": "гипотеза", "значение": f"H₀: {plan['metric_primary']} в группе B равна A; H₁: не равна (двусторонний тест)"},
    {"параметр": "метрики и роли", "значение": f"основная — {plan['metric_primary']}; вторичная — "
                                              f"{plan['metric_secondary']}; контрольная — {plan['metric_guard']}"},
    {"параметр": "MDE", "значение": f"абсолютный {format_number(mde_abs, 'pp2')}, относительный "
                                   f"{format_number(mde_abs / plan['p_base'], 'pct1')}; из решения владельца"},
    {"параметр": "сплит", "значение": f"доля группы B {format_number(share_b, 'pct1')}; цена — больше выборки, чем при равном"},
    {"параметр": "уровень значимости", "значение": format_number(plan["alpha"], "f2")},
    {"параметр": "мощность", "значение": format_number(plan["power"], "f2")},
    {"параметр": "размер выборки", "значение": f"{n_plan}: {n_a_plan} в A + {n_b_plan} в B (инструмент sample_size)"},
    {"параметр": "длительность", "значение": f"{duration_weeks} нед.; правило остановки — по плану, без подглядывания"},
    {"параметр": "правило решения", "значение": plan["decision_rule"]},
])
plan_table
