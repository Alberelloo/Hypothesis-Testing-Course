"""Машинные проверки шага K2 «Где ДИ ломаются: покрытие и ширина от n» — каркас p1-clt-delta,
тип шага present.

coverage_table_matches_key — таблица для графиков совпадает с числами карты покрытия.
three_curves               — не меньше трёх методов, у каждого не меньше двух значений n.
width_shrinks              — средняя ширина интервала убывает с ростом n для каждой метрики и метода.
"""
# coverage_table_matches_key
def _cov(metric, method, n):
    row = coverage_table[(coverage_table["metric"] == metric) & (coverage_table["method"] == method)
                         & (coverage_table["n"] == n)]
    assert len(row) == 1, f"coverage_table_matches_key: нет строки {metric}/{method}/{n}"
    return float(row["coverage"].iloc[0])


assert abs(_cov("value", "normal", n_small) - cov_value_small) < 1e-12, \
    "coverage_table_matches_key: value normal на малом n не совпадает"
assert abs(_cov("value", "normal", n_large) - cov_value_large) < 1e-12, \
    "coverage_table_matches_key: value normal на большом n не совпадает"
assert abs(_cov("ratio", "delta_cluster", n_small) - cov_ratio_delta_small) < 1e-12, \
    "coverage_table_matches_key: ratio delta на малом n не совпадает"
assert abs(_cov("ratio", "naive_sessions", n_small) - cov_ratio_naive_small) < 1e-12, \
    "coverage_table_matches_key: ratio naive на малом n не совпадает"
assert abs(_cov("percentile", "bootstrap_cluster", q_n_small) - cov_q_cluster_small) < 1e-12, \
    "coverage_table_matches_key: перцентиль cluster на малом n не совпадает"
assert abs(_cov("percentile", "bootstrap_naive", q_n_large) - cov_q_naive_large) < 1e-12, \
    "coverage_table_matches_key: перцентиль naive на большом n не совпадает"

# three_curves
assert curves >= 3, "three_curves: в таблице меньше трёх методов"
assert set(coverage_table["metric"]) == {"value", "ratio", "percentile"}, "three_curves: в таблице не три метрики"
by_method = coverage_table.groupby("method")["n"].nunique()
assert (by_method >= 2).all(), "three_curves: у метода меньше двух значений n"
assert n_values >= 2, "three_curves: в таблице меньше двух значений n"

# width_shrinks
for (metric, method), part in coverage_table.groupby(["metric", "method"]):
    ordered = part.sort_values("n")
    first, last = float(ordered["width"].iloc[0]), float(ordered["width"].iloc[-1])
    assert last < first, f"width_shrinks: ширина не убывает для {metric}/{method}"
assert width_value_large < width_value_small and width_ratio_large < width_ratio_small, \
    "width_shrinks: ширина value- или ratio-метрики не убывает"
assert width_q_large < width_q_small, "width_shrinks: ширина перцентиля не убывает"
assert 0.0 < width_shrink < 1.0, "width_shrinks: коэффициент сжатия ширины вне (0; 1)"

print("K2: таблица для графиков совпадает с картой покрытия; кривых не меньше трёх; ширина убывает с ростом n")
