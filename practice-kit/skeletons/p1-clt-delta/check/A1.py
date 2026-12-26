"""Машинные проверки шага A1 «Карта покрытия ДИ: value, ratio, перцентиль» — каркас p1-clt-delta,
тип шага validate.

coverage_correct     — покрытие корректных методов на большом n в допуске трёх MCSE своей строки.
small_n_undercovers  — нормальный интервал для value и дельта-метод для ratio на малом n ниже заявленного
                       уровня больше чем на три MCSE своей строки.
naive_below          — наивный расчёт отношения по сессиям на малом n ниже заявленного уровня больше чем
                       на три MCSE своей строки.
repeats_reported     — число повторов, бутстреп-сэмплов и MCSE согласованы с таблицей покрытия; MCSE строки
                       равна sqrt(p̂(1−p̂)/R) с R = repeats или q_repeats.
"""
LEVEL = 0.95


def _row(metric, method, n):
    part = coverage_table[(coverage_table["metric"] == metric)
                          & (coverage_table["method"] == method)
                          & (coverage_table["n"] == n)]
    assert len(part) == 1, f"A1: нет ровно одной строки {metric}/{method}/n={n}"
    return part.iloc[0]


def _below(row):
    return row["coverage"] < LEVEL - 3.0 * row["mcse"]


def _within(row):
    return abs(row["coverage"] - LEVEL) <= 3.0 * row["mcse"]


# coverage_correct — по построчной MCSE
for metric, method, n in (("value", "normal", n_large), ("ratio", "delta_cluster", n_large),
                          ("percentile", "bootstrap_cluster", q_n_large)):
    row = _row(metric, method, n)
    assert _within(row), f"coverage_correct: {metric}/{method} на большом n вне допуска трёх MCSE своей строки"
assert n_large == max(N_GRID) and q_n_large == max(Q_GRID), "coverage_correct: большое n не последнее в сетке"
assert n_large > n_small and q_n_large > q_n_small, "coverage_correct: сетка объёмов не растёт"

# small_n_undercovers — оба корректных метода на малом n
assert _below(_row("value", "normal", n_small)), \
    "small_n_undercovers: нормальный интервал для value на малом n не показал недобор покрытия"
assert _below(_row("ratio", "delta_cluster", n_small)), \
    "small_n_undercovers: дельта-метод для ratio на малом n не показал недобор покрытия"

# naive_below — только наивный расчёт отношения по сессиям на малом n
assert _below(_row("ratio", "naive_sessions", n_small)), \
    "naive_below: наивный расчёт отношения по сессиям на малом n не показал недобор покрытия"

# repeats_reported
assert repeats >= 100 and q_repeats >= 100 and q_draws >= 50, "repeats_reported: слишком мало повторов или сэмплов"
assert abs(coverage_mcse - math.sqrt(LEVEL * (1.0 - LEVEL) / repeats)) < 1e-12, \
    "repeats_reported: MCSE доли не соответствует числу повторов"
assert abs(coverage_mcse_q - math.sqrt(LEVEL * (1.0 - LEVEL) / q_repeats)) < 1e-12, \
    "repeats_reported: MCSE перцентильной карты не соответствует числу повторов"
R = np.where(coverage_table["metric"] == "percentile", q_repeats, repeats)
expected_mcse = np.sqrt(coverage_table["coverage"] * (1.0 - coverage_table["coverage"]) / R)
assert ((coverage_table["mcse"] - expected_mcse).abs() < 1e-12).all(), \
    "repeats_reported: MCSE строки не равна sqrt(p*(1-p)/R)"
assert len(coverage_table) == len(N_GRID) * 3 + len(Q_GRID) * 2, "repeats_reported: в таблице не все строки сетки"
assert coverage_table["method"].nunique() == 5, "repeats_reported: в таблице не пять методов"
assert coverage_table["coverage"].between(0.0, 1.0).all() and (coverage_table["width"] > 0.0).all(), \
    "repeats_reported: покрытие вне [0; 1] или ширина не положительна"

print("A1: покрытие корректных методов на большом n в допуске MCSE своей строки; на малом n недобирают "
      "value, дельта-метод и наивный расчёт по сессиям")
