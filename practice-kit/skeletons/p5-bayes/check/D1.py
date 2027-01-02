"""Машинные проверки шага D1 «План до данных: порог потерь в рублях, приоры, момент решения» — каркас p5-bayes, тип design.

eps_theta_matches_plan  — порог в конверсии получен обратным делением из рублей и обращается обратным умножением;
                          пользователи горизонта — из потока и горизонта; порог ниже MDE частотного плана.
priors_declared         — приоры — целые положительные пары из файла плана; центр слабого — на базовой доле, сильного —
                          заметно ниже; веса — по формуле (a + b)/(a + b + n) из ожидаемых объёмов и убывают с объёмом.
decision_moment_fixed   — момент решения — конец окна плана, ранний срез — раньше; правило — два условия про потери
                          и контрольную метрику, без вероятности превосходства; правило коллеги — не из плана.
"""

# eps_theta_matches_plan
assert eps_rub == float(plan["eps_rub"]) and value_per_order == float(plan["value_per_order"]) and horizon_days == int(plan["horizon_days"]), \
    "eps_theta_matches_plan: порог, ценность и горизонт не из файла плана"
assert abs(eps_theta - eps_rub / (value_per_order * horizon_users)) < 1e-18 \
    and abs(eps_theta * value_per_order * horizon_users - eps_rub) < 1e-6, "eps_theta_matches_plan: порог не обращается в рубли"
assert horizon_users == int(round(users_per_day * horizon_days)), "eps_theta_matches_plan: пользователи горизонта не из потока и горизонта"
assert 0.0 < eps_theta < mde_abs and abs(eps_theta_vs_mde - eps_theta / mde_abs) < 1e-15, "eps_theta_matches_plan: порог не ниже MDE или доля не та"

# priors_declared
for prior_name, en in (("плоский", "flat"), ("слабый", "weak"), ("сильный", "strong")):
    assert PRIORS[prior_name] == (int(plan[f"prior_{en}_a"]), int(plan[f"prior_{en}_b"])) and all(v >= 1 for v in PRIORS[prior_name]), \
        f"priors_declared: приор {prior_name} не из файла плана или не целые положительные"
assert weak_centre_gap <= 0.005 and strong_centre <= 0.5 * p_base, "priors_declared: центры слабого и сильного приоров не там, где заявлено"
assert len(priors_table) == 3 and list(priors_table["приор"]) == list(PRIORS), "priors_declared: таблица приоров не полна"
for row in prior_rows:
    a0, b0 = PRIORS[row["приор"]]
    assert abs(row["центр"] - beta_mean(a0, b0)) < 1e-15 \
        and abs(row["вес на раннем срезе"] - (a0 + b0) / (a0 + b0 + n_early_plan)) < 1e-15 \
        and abs(row["вес на моменте решения"] - (a0 + b0) / (a0 + b0 + n_final_plan)) < 1e-15, "priors_declared: веса не по формуле"
assert abs(prior_weight_early - sum(PRIORS["сильный"]) / (sum(PRIORS["сильный"]) + n_early_plan)) < 1e-12, \
    "priors_declared: вес сильного приора на раннем срезе не тот"
assert prior_weight_early > prior_weight_final, "priors_declared: вес приора не убывает с объёмом"
assert list(priors_table["вес на раннем срезе"]) == sorted(priors_table["вес на раннем срезе"]), "priors_declared: веса не упорядочены по силе"

# decision_moment_fixed
assert decision_day == int(plan["days"]) == days and 1 <= early_day < decision_day, "decision_moment_fixed: момент решения или ранний срез не из плана"
assert n_early_plan == int(round(users_per_day * share_b)) and n_final_plan == int(round(users_per_day * days * share_b)), \
    "decision_moment_fixed: ожидаемые объёмы групп не из потока, сплита и окна"
assert "потери" in decision_rule and "ni_margin" in decision_rule and "hold" in decision_rule and "P(B > A)" not in decision_rule, \
    "decision_moment_fixed: правило плана — потери и контрольная метрика, без вероятности превосходства"
assert colleague_threshold == float(plan["colleague_threshold"]) and 0.5 < colleague_threshold < 1.0, "decision_moment_fixed: порог коллеги не из плана"
assert level == float(plan["level"]) and mc_draws == int(plan["mc_draws"]) and mc_seed == int(plan["mc_seed"]) and guard_metric == "доля ошибок оплаты", \
    "decision_moment_fixed: параметры интервала, Монте-Карло или контрольная метрика не из плана"

print("D1: порог потерь обращается в рубли, приоры объявлены с источниками и весами, момент решения и правило из двух условий зафиксированы")
