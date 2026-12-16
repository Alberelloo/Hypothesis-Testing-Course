"""Эталон шага K2 «Где ДИ ломаются: покрытие и ширина от n» — каркас p1-clt-delta, тип шага present.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: таблица покрытия и ширины (A1).
Артефакт: таблица для графиков (метрика, метод, n, покрытие, MCSE, средняя ширина) и сводка ширины
на малом и большом n; сами графики рисует студент в рабочей ячейке.
Инструменты: не требуются.
Проверки: check/K2.py — coverage_table_matches_key, three_curves, width_shrinks.
"""
NUMBERS = (
    "curves",
    "table_rows",
    "n_values",
    "width_value_small",
    "width_value_large",
    "width_ratio_small",
    "width_ratio_large",
    "width_q_small",
    "width_q_large",
    "width_shrink",
)

METRIC_TEXT = {
    "value": "средняя выручка на пользователя",
    "ratio": "выручка на сессию",
    "percentile": "верхний перцентиль выручки сессии",
}
METHOD_TEXT = {
    "normal": "нормальный интервал",
    "delta_cluster": "дельта-метод с кластерами",
    "naive_sessions": "наивно по сессиям",
    "bootstrap_cluster": "кластерный бутстреп",
    "bootstrap_naive": "наивный бутстреп по сессиям",
}


def width_at(metric, method, n):
    row = coverage_table[(coverage_table["metric"] == metric) & (coverage_table["method"] == method)
                         & (coverage_table["n"] == n)]
    assert len(row) == 1, f"width_at: нет строки {metric}/{method}/{n}"
    return float(row["width"].iloc[0])


curves = publish("curves", int(coverage_table["method"].nunique()), "int")
table_rows = publish("table_rows", int(len(coverage_table)), "int")
n_values = publish("n_values", int(coverage_table["n"].nunique()), "int")
width_value_small = publish("width_value_small", width_at("value", "normal", N_GRID[0]), "int")
width_value_large = publish("width_value_large", width_at("value", "normal", N_GRID[-1]), "int")
width_ratio_small = publish("width_ratio_small", width_at("ratio", "delta_cluster", N_GRID[0]), "f1")
width_ratio_large = publish("width_ratio_large", width_at("ratio", "delta_cluster", N_GRID[-1]), "f1")
width_q_small = publish("width_q_small", width_at("percentile", "bootstrap_cluster", Q_GRID[0]), "int")
width_q_large = publish("width_q_large", width_at("percentile", "bootstrap_cluster", Q_GRID[-1]), "int")
width_shrink = publish("width_shrink", width_value_large / width_value_small, "f3")

picture_table = coverage_table.copy()
picture_table["метрика"] = picture_table["metric"].map(METRIC_TEXT)
picture_table["метод"] = picture_table["method"].map(METHOD_TEXT)
picture_table = picture_table[["метрика", "метод", "n", "coverage", "mcse", "width"]]
picture_table = picture_table.rename(columns={
    "n": "n, пользователей", "coverage": "покрытие", "mcse": "MCSE", "width": "средняя ширина, ₽"})

print(f"K2: таблица для графиков — {format_number(table_rows, 'int')} строк, {format_number(curves, 'int')} кривых "
      f"на {format_number(n_values, 'int')} значениях n; ширина нормального интервала для средней выручки на "
      f"пользователя {format_number(width_value_small, 'int')} ₽ при n = {format_number(n_small, 'int')} и "
      f"{format_number(width_value_large, 'int')} ₽ при n = {format_number(n_large, 'int')}; сжатие "
      f"{format_number(width_shrink, 'f3')}")
picture_table
