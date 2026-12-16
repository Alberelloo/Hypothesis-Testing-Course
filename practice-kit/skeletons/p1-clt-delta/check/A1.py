"""Машинные проверки шага A1 «Карта покрытия ДИ: value, ratio, перцентиль» — каркас p1-clt-delta,
тип шага validate.

coverage_correct  — покрытие корректных методов на большом n в допуске трёх MCSE от заявленного уровня.
naive_below       — наивный расчёт на малом n ниже заявленного уровня больше чем на три MCSE.
repeats_reported  — число повторов, бутстреп-сэмплов и MCSE согласованы с таблицей покрытия.
"""
LEVEL = 0.95

# coverage_correct
assert abs(cov_value_large - LEVEL) <= 3.0 * coverage_mcse, \
    "coverage_correct: нормальный интервал для value-метрики на большом n вне допуска MCSE"
assert abs(cov_ratio_delta_large - LEVEL) <= 3.0 * coverage_mcse, \
    "coverage_correct: дельта-метод для ratio-метрики на большом n вне допуска MCSE"
assert abs(cov_q_cluster_large - LEVEL) <= 3.0 * coverage_mcse_q, \
    "coverage_correct: кластерный бутстреп перцентиля на большом n вне допуска MCSE"
assert n_large == max(N_GRID) and q_n_large == max(Q_GRID), "coverage_correct: большое n не последнее в сетке"
assert n_large > n_small and q_n_large > q_n_small, "coverage_correct: сетка объёмов не растёт"

# naive_below
assert cov_value_small < LEVEL - 3.0 * coverage_mcse, \
    "naive_below: нормальный интервал при малом n не показал недобор покрытия"
assert cov_ratio_naive_small < LEVEL - 3.0 * coverage_mcse, \
    "naive_below: наивный расчёт отношения по сессиям при малом n не показал недобор покрытия"

# repeats_reported
assert repeats >= 100 and q_repeats >= 100 and q_draws >= 50, "repeats_reported: слишком мало повторов или сэмплов"
assert abs(coverage_mcse - math.sqrt(LEVEL * (1.0 - LEVEL) / repeats)) < 1e-12, \
    "repeats_reported: MCSE доли не соответствует числу повторов"
assert abs(coverage_mcse_q - math.sqrt(LEVEL * (1.0 - LEVEL) / q_repeats)) < 1e-12, \
    "repeats_reported: MCSE перцентильной карты не соответствует числу повторов"
assert len(coverage_table) == len(N_GRID) * 3 + len(Q_GRID) * 2, "repeats_reported: в таблице не все строки сетки"
assert coverage_table["method"].nunique() == 5, "repeats_reported: в таблице не пять методов"
assert coverage_table["coverage"].between(0.0, 1.0).all() and (coverage_table["width"] > 0.0).all(), \
    "repeats_reported: покрытие вне [0; 1] или ширина не положительна"

print("A1: покрытие корректных методов на большом n в допуске MCSE; наивный расчёт на малом n недобирает уровень")
