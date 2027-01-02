"""Машинные проверки шага D1 «План теста до данных» — каркас p2-checkout, тип design.

plan_table_complete  — в таблице плана все пункты: гипотеза, сторона, роли трёх метрик, уровень, мощность,
                       граница, порог сплита, доля B, правило решения; значения — из файла плана.
volume_by_tool       — плановый объём равен sample_size на параметрах плана; доли групп сходятся; MDE
                       относительный — к базовой доли; равный сплит — тот же инструмент.
split_and_duration   — цена сплита — отношение объёмов минус единица; дни — объём/поток с округлением вверх;
                       недели — целые; окно плана не короче расчёта.
"""
KEY = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))

# plan_table_complete
assert list(plan_table.columns) == ["пункт плана", "значение"], "plan_table_complete: столбцы таблицы плана не по правилу"
items = list(plan_table["пункт плана"])
assert items == ["гипотеза", "сторона теста по основной метрике", "роли метрик", "уровень значимости", "мощность",
                 "граница неухудшения", "порог проверки сплита", "доля группы B", "правило решения"], \
    "plan_table_complete: пункты таблицы плана не по списку"
vals = dict(zip(plan_table["пункт плана"], plan_table["значение"]))
assert vals["уровень значимости"] == format_number(alpha, "f2") and alpha == float(plan["alpha"]), \
    "plan_table_complete: уровень значимости не из плана"
assert vals["мощность"] == format_number(power, "f2") and power == float(plan["power"]), \
    "plan_table_complete: мощность не из плана"
assert vals["граница неухудшения"] == format_number(ni_margin, "pp3") and ni_margin == float(plan["ni_margin"]), \
    "plan_table_complete: граница неухудшения не из плана"
assert vals["порог проверки сплита"] == format_number(srm_threshold, "p3") and srm_threshold == float(plan["srm_threshold"]), \
    "plan_table_complete: порог сплита не из плана"
assert vals["сторона теста по основной метрике"] == ("двусторонний" if plan["primary_two_sided"] else "односторонний"), \
    "plan_table_complete: сторона теста не по флагу плана"
assert all(plan[m] in vals["роли метрик"] for m in ("metric_primary", "metric_guard", "metric_secondary")), \
    "plan_table_complete: не все три метрики плана названы в ролях"
assert vals["правило решения"] == plan["decision_rule"], "plan_table_complete: правило решения не из плана"

# volume_by_tool
assert n_plan == sample_size(float(plan["p_base"]), float(plan["mde_abs"]), float(plan["share_b"]),
                             float(plan["alpha"]), float(plan["power"])), "volume_by_tool: объём не sample_size(план)"
assert p_base == float(plan["p_base"]) and mde_abs == float(plan["mde_abs"]) and share_b == float(plan["share_b"]), \
    "volume_by_tool: условия плана переписаны"
assert abs(mde_rel - mde_abs / p_base) < 1e-12, "volume_by_tool: относительный MDE не к базовой доли"
assert n_a_plan + n_b_plan == n_plan and n_b_plan == math.ceil(n_plan * share_b), \
    "volume_by_tool: доли групп не сходятся с объёмом"
assert 0.0 < share_b < 1.0, "volume_by_tool: доля B вне (0, 1)"
assert n_plan_equal == sample_size(p_base, mde_abs, EQUAL_SPLIT, alpha, power), \
    "volume_by_tool: равный сплит не тем же инструментом"
assert n_plan >= n_plan_equal > 0, "volume_by_tool: при неравном сплите объём не больше равного"

# split_and_duration
assert abs(split_cost_rel - (n_plan / n_plan_equal - 1.0)) < 1e-12, "split_and_duration: цена сплита не отношение объёмов"
assert split_cost_rel >= 0.0, "split_and_duration: цена сплита отрицательна"
assert days_window == int(plan["days"]), "split_and_duration: окно плана не из файла"
assert days_needed == math.ceil(n_plan / float(plan["users_per_day"])), "split_and_duration: дни не объём/поток с округлением вверх"
assert duration_weeks == math.ceil(days_needed / DAYS_PER_WEEK) and duration_weeks >= 1, \
    "split_and_duration: недели не целые сверху дней"
assert days_window >= days_needed, "split_and_duration: окно теста короче расчётной длительности"

print("D1: таблица плана полная и из файла; объём — sample_size на плане, доли групп и равный сплит сходятся; "
      "цена сплита, дни и недели — по формулам; окно плана не короче расчёта")
