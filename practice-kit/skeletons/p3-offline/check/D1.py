"""Машинные проверки шага D1 «План пилота на своём логе: объём, недели и порог окупаемости» — каркас p3-offline, тип design.

plan_table_complete — таблица плана — все пункты файла плана, правило решения — дословно из файла.
volume_by_tool     — объём, дни и недели — инструмент sample_size по параметрам плана и потоку, с округлением вверх.
budget_consistent  — бюджет против пула: пул — записанный лог, недель дизайна хватает; история — исходы группы A.
power_injection_ok — мощность инъекцией: MCSE — из доли, формула и инъекция — в пределах трёх MCSE, половинный
                     объём теряет мощность.
split_sd_consistent — SD пересплита истории против теоретической SE: MCSE оценки SD и отношение — из чисел.
"""
import math
from statistics import NormalDist

KEY = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
OBS = KEY["observed"]
plan_file = json.loads(Path("data/plan.json").read_text(encoding="utf-8"))

# plan_table_complete
assert list(plan_table["пункт плана"]) == [
    "гипотеза и сторона теста", "роли метрик", "уровень значимости", "мощность", "порог окупаемости (MDE плана)",
    "граница неухудшения", "порог проверки сплита", "доля группы B", "правило решения"], "plan_table_complete: пункты таблицы"
assert plan_table.set_index("пункт плана").loc["правило решения", "значение"] == plan_file["decision_rule"], \
    "plan_table_complete: правило решения не дословно из файла плана"
assert [m["role"] for m in plan_file["metrics"]] == ["primary", "secondary", "guard"] and roles["primary"] == plan_file["metrics"][0]["name"], \
    "plan_table_complete: роли метрик не из файла плана"
assert abs(p_base - float(plan_file["p_base"])) < 1e-12 and abs(breakeven - float(plan_file["mde_abs"])) < 1e-12, \
    "plan_table_complete: базовая доля и порог окупаемости не из файла плана"
assert abs(breakeven_rel - breakeven / p_base) < 1e-12 and abs(share_b - float(plan_file["share_b"])) < 1e-12, \
    "plan_table_complete: относительный порог или доля B не из плана"

# volume_by_tool
assert n_plan == sample_size(p_base, breakeven, share_b, alpha, power), "volume_by_tool: объём не инструментом sample_size"
assert n_a_plan + n_b_plan == n_plan and n_b_plan == math.ceil(n_plan * share_b), "volume_by_tool: группы не из сплита плана"
assert days_needed == math.ceil(n_plan / users_per_day) and abs(users_per_day - float(plan_file["users_per_day"])) < 1e-12, \
    "volume_by_tool: дни не «объём / поток» с округлением вверх"
assert weeks_design == math.ceil(days_needed / DAYS_PER_WEEK) and n_half == n_plan // 2, \
    "volume_by_tool: недели не округлены вверх или половинный объём не половина"

# budget_consistent
assert n_pool == n_users and days_pool == int(plan_file["days"]), "budget_consistent: пул не из записанного лога"
assert weeks_design * DAYS_PER_WEEK <= days_pool and n_pool >= n_plan, "budget_consistent: бюджет кейса не покрывает дизайн"
assert budget_ok == ("хватает" if weeks_design * DAYS_PER_WEEK <= days_pool else "не хватает"), "budget_consistent: вердикт не из чисел"
assert len(history) == n_a and abs(p_history - OBS["p_a"]) < 1e-9, "budget_consistent: история — не исходы группы A"

# power_injection_ok
for est, mcse, formula in ((power_injection, power_mcse, power_formula), (power_half, power_half_mcse, power_half_formula)):
    assert abs(mcse - math.sqrt(est * (1.0 - est) / inject_repeats)) < 1e-12, "power_injection_ok: MCSE не sqrt(p(1−p)/R)"
    assert 0.0 <= est <= 1.0 and 0.0 <= formula <= 1.0, "power_injection_ok: мощность вне [0; 1]"
    assert abs(est - formula) <= 3.0 * mcse, \
        f"power_injection_ok: инъекция {est:.3f} и формула {formula:.3f} разошлись больше трёх MCSE ({mcse:.4f})"
assert abs(power_formula - power_at_volume(n_a_plan, n_b_plan, p_history, breakeven, alpha)) < 1e-12, \
    "power_injection_ok: мощность по формуле не power_at_volume при объёме плана"
z_crit = NormalDist().inv_cdf(1.0 - alpha / 2.0)
se_plan = math.sqrt(p_history * (1.0 - p_history) * (1.0 / n_a_plan + 1.0 / n_b_plan))
assert abs(power_formula - (NormalDist().cdf(breakeven / se_plan - z_crit) + NormalDist().cdf(-breakeven / se_plan - z_crit))) < 1e-12, \
    "power_injection_ok: формула мощности не Φ(MDE/SE − z) + Φ(−MDE/SE − z)"
assert power_half < power_injection and power_half_formula < power_formula, "power_injection_ok: половинный объём не теряет мощность"
assert power_verdict == ("формула подтверждается на истории" if abs(power_injection - power_formula) <= 3.0 * power_mcse
                         else "формула и история расходятся"), "power_injection_ok: вердикт не из чисел"
assert list(power_table["объём"]) == [f"{n_plan} (план)", f"{n_half} (половина)"], "power_injection_ok: таблица мощности не из чисел"

# split_sd_consistent
assert sd_repeats == inject_repeats == 800, "split_sd_consistent: число пересплитов не 800"
assert abs(sd_split_mcse - sd_split / math.sqrt(2.0 * (sd_repeats - 1))) < 1e-12, "split_sd_consistent: MCSE оценки SD не SD/√(2(R−1))"
assert abs(se_theory - math.sqrt(p_history * (1.0 - p_history) * (1.0 / n_a_plan + 1.0 / n_b_plan))) < 1e-12, \
    "split_sd_consistent: теоретическая SE не из истории и объёма плана"
assert abs(sd_ratio - sd_split / se_theory) < 1e-12, "split_sd_consistent: отношение SD/SE не из чисел"
assert abs(sd_split - se_theory) <= 3.0 * sd_split_mcse, \
    f"split_sd_consistent: SD пересплита {sd_split:.5f} и SE {se_theory:.5f} разошлись больше трёх MCSE"
assert 0.0 < sd_split < 1.0 and len(relabel) == sd_repeats and abs(float(np.std(relabel, ddof=1)) - sd_split) < 1e-15, \
    "split_sd_consistent: SD не разброс пересплитов истории"

print("D1: план переписан в таблицу дословно, объём — инструментом с округлением до полных недель, бюджет кейса покрывает "
      "дизайн, мощность инъекцией подтверждает формулу в пределах трёх MCSE, SD пересплита — в пределах трёх MCSE от SE")
