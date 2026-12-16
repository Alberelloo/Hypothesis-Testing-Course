"""Машинные проверки шага D1 «План теста» — каркас p7-final, тип шага design.

n_matches_tool   — размер выборки совпадает с инструментом каркаса и разделён по сплиту плана.
duration_weeks   — длительность в неделях вмещает размер выборки, а на неделю меньше — уже нет.
"""
# n_matches_tool
tool_n = int(sample_size(plan["p_base"], float(plan["mde_abs"]), float(plan["share_b"]), plan["alpha"], plan["power"]))
assert n_plan == tool_n, "n_matches_tool: размер выборки отличается от инструмента каркаса"
assert n_a_plan + n_b_plan == n_plan, "n_matches_tool: части сплита не складываются в размер выборки"
assert n_b_plan == math.ceil(n_plan * float(plan["share_b"])), "n_matches_tool: группа B не соответствует сплиту плана"
assert n_b_plan < n_a_plan, "n_matches_tool: при сплите плана группа B не может быть больше группы A"
assert abs(mde_abs - float(plan["mde_abs"])) < 1e-12 and abs(mde_rel - mde_abs / float(plan["p_base"])) < 1e-12, \
    "n_matches_tool: MDE не соответствует плану"

# duration_weeks
per_day = int(plan["users_per_day"])
assert days_needed == math.ceil(n_plan / per_day), "duration_weeks: дни не соответствуют размеру выборки и потоку"
assert duration_weeks == math.ceil(days_needed / 7), "duration_weeks: недели не соответствуют дням"
assert (duration_weeks - 1) * 7 * per_day < n_plan <= duration_weeks * 7 * per_day, \
    "duration_weeks: длительность в неделях не вмещает размер выборки (или вмещает с запасом в неделю)"
assert duration_weeks * 7 >= days_needed, "duration_weeks: окно короче нужного числа дней"
assert len(plan_table) >= 10 and {"гипотеза", "правило решения", "правило остановки"} <= set(plan_table["параметр"]), \
    "duration_weeks: в таблице плана нет гипотезы или правил решения и остановки"
assert criteria["мощность рассчитана"].str.startswith("да").sum() == 1, \
    "duration_weeks: в списке критериев должно быть ровно одно «да» — расчёт мощности основного эффекта"
print("D1: размер выборки совпадает с инструментом и сплитом плана; длительность — минимальные целые недели под размер")
