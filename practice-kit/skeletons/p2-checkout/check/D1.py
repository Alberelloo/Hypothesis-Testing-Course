"""Машинные проверки шага D1 «План теста до данных» — каркас p2-checkout (инварианты результата, ADR 0043 D3).

КОНТРАКТ (ENV-34a): реализация — 34b/34c-П2 (сделана в ENV-34b). Ожидаемые значения проверка берёт из плана
кейса (`data/plan.json`), а не из литералов в коде; провал падает с сообщением инварианта.

  n_matches_tool              — размер выборки плана совпадает с расчётом инструмента sample_size на параметрах кейса;
  duration_weeks              — длительность выражена целым числом недель и не короче минимума плана.
"""

# Самопроверка шага D1: план против инструмента каркаса.
assert n_plan == sample_size(plan["p_base"], mde_abs, share_b, plan["alpha"], plan["power"]), \
    "n_matches_tool: n_plan не совпадает с расчётом инструмента sample_size на параметрах плана"
days_needed = math.ceil(n_plan / plan["users_per_day"])
assert float(duration_weeks).is_integer() and duration_weeks >= math.ceil(days_needed / 7), \
    "duration_weeks: длительность — целое число недель, не короче потребности плана"
assert mde_abs == plan["mde_abs"] and share_b == plan["share_b"], \
    "параметры плана изменены: план фиксируется до данных"
print("D1: план сходится с инструментом каркаса")
