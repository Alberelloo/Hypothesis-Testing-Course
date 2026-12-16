"""Машинные проверки шага D1 «План до данных: порог потерь, приоры, момент решения» — каркас p6-bayes, тип шага design.

eps_theta_matches_plan — порог в конверсии переведён из рублей и обратно без расхождения; горизонт — поток × дни.
priors_declared        — три приора с разными весами; центр слабого — на базовой доле плана, центр сильного — ниже.
decision_moment_fixed  — момент решения — конец окна плана, ранний срез раньше; правило применяет сам инструмент;
                           правило плана — два условия: потери и неухудшение по контрольной метрике из файла плана.
"""
# eps_theta_matches_plan
assert abs(eps_theta * value_per_order * horizon_users - eps_rub) <= 1e-6 * eps_rub, \
    "eps_theta_matches_plan: порог в конверсии не переводится обратно в рубли"
assert abs(float(format_number(eps_theta, "pp5").split()[0]) / 100.0 - eps_theta) <= 0.5e-7, "eps_theta_matches_plan: порог в п.п. не соответствует расчёту"
assert eps_rub == PLAN["eps_rub"] and value_per_order == PLAN["value_per_order"], "eps_theta_matches_plan: порог или ценность отличаются от плана"
assert horizon_users == int(plan["users_per_day"]) * horizon_days and horizon_days == PLAN["horizon_days"], \
    "eps_theta_matches_plan: горизонт не равен произведению дневного потока и дней"
assert 0.0 < eps_theta < float(plan["mde_abs"]), "eps_theta_matches_plan: порог потерь не меньше MDE частотного плана — правило слабее плана"

# priors_declared
assert list(priors_table["приор"]) == ["плоский", "слабый", "сильный"], "priors_declared: в плане не три приора"
assert priors_table["a + b"].is_monotonic_increasing and priors_table["a + b"].nunique() == 3, \
    "priors_declared: веса приоров не различаются"
assert (priors_table[["a", "b"]] > 0.0).all().all(), "priors_declared: параметры приора должны быть положительными"
weak = priors_table.loc[priors_table["приор"] == "слабый"].iloc[0]
strong = priors_table.loc[priors_table["приор"] == "сильный"].iloc[0]
assert abs(weak["центр"] - float(plan["p_base"])) <= 0.01, "priors_declared: центр слабого приора не на базовой доле плана"
assert strong["центр"] < 0.5 * weak["центр"], "priors_declared: центр сильного приора должен заметно отличаться от базовой доли"
assert priors_table["источник"].str.len().min() >= 20, "priors_declared: у приора не записан источник"
assert abs(prior_weight_early - strong["вес на раннем срезе"]) <= 1e-12, "priors_declared: вес сильного приора на раннем срезе не соответствует таблице"
assert abs(prior_weight_final - strong["вес на моменте решения"]) <= 1e-12, "priors_declared: вес сильного приора на моменте решения не соответствует таблице"
assert prior_weight_early > prior_weight_final, "priors_declared: вес приора не может расти с объёмом данных"

# decision_moment_fixed
assert decision_day == int(plan["days"]) and early_day == PLAN["early_day"] and 1 <= early_day < decision_day, \
    "decision_moment_fixed: момент решения — конец окна плана, ранний срез — раньше"
assert n_early_plan == int(round(int(plan["users_per_day"]) * float(plan["share_b"]))), "decision_moment_fixed: объём раннего среза не соответствует потоку"
assert n_final_plan == int(round(int(plan["users_per_day"]) * int(plan["days"]) * float(plan["share_b"]))), \
    "decision_moment_fixed: объём на моменте решения не соответствует потоку и окну"
assert {"порог потерь в конверсии eps_theta", "правило решения", "ранний срез", "момент решения"} <= set(bayes_plan["параметр"]), \
    "decision_moment_fixed: в таблице плана нет порога, правила или момента решения"
assert decision_rule in set(bayes_plan["значение"]), "decision_moment_fixed: правило решения в таблице отличается от плана"
assert launch_by_loss(0.5 * eps_theta) is True and launch_by_loss(2.0 * eps_theta) is False, \
    "decision_moment_fixed: правило плана применено неверно"
assert "контрольная метрика (второе условие)" in set(bayes_plan["параметр"]), \
    "decision_moment_fixed: в таблице плана нет второго условия — контрольной метрики"
assert plan["metric_guard"] in decision_rule and format_number(float(plan["ni_margin"]), "pp3") in decision_rule, \
    "decision_moment_fixed: правило решения не называет контрольную метрику и границу из файла плана"
assert decide_by_plan(True, {"proven": True}) == "rollout" and decide_by_plan(False, {"proven": True}) == "hold" \
    and decide_by_plan(True, {"proven": False}) == "hold", \
    "decision_moment_fixed: правило плана не учитывает неухудшение по контрольной метрике"
assert PLAN["level"] == 0.95 and 0.0 < colleague_threshold < 1.0, "decision_moment_fixed: уровень интервала или порог коллеги вне допустимого"
print("D1: порог потерь переведён в конверсию и обратно; три приора с весами; момент решения — конец окна, ранний срез — не решение; правило плана — потери и контрольная метрика")
