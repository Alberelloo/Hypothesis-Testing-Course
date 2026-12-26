"""Эталон шага K3 «Какой ДИ отдать в библиотеку метрик» — каркас p1-clt-delta, тип шага decide.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: карта покрытия (A1), таблица для графиков (K2), оценки и интервалы (K1).
Артефакт: решение для библиотеки метрик (четыре раздела) и таблица «метрика → процедура → минимальный n →
условия → запрет».
Инструменты: format_number.
Проверки: check/K3.py — report_sections, decision_consistent.
"""
NUMBERS = (
    "n_min_value",
    "n_min_ratio",
    "n_min_q",
    "n_min_all",
    "decision_sections",
)

LEVEL = 0.95


def first_n(metric, method):
    """Первая точка сетки, где покрытие входит в допуск трёх MCSE своей строки."""
    part = coverage_table[(coverage_table["metric"] == metric) & (coverage_table["method"] == method)].sort_values("n")
    ok = part[(part["coverage"] - LEVEL).abs() <= 3.0 * part["mcse"]]
    assert len(ok) > 0, f"first_n: для {metric}/{method} покрытие не вошло в допуск"
    return int(ok["n"].iloc[0])


n_min_value = publish("n_min_value", first_n("value", "normal"), "int")
n_min_ratio = publish("n_min_ratio", first_n("ratio", "delta_cluster"), "int")
n_min_q = publish("n_min_q", first_n("percentile", "bootstrap_cluster"), "int")
n_min_all = publish("n_min_all", max(n_min_value, n_min_ratio, n_min_q), "int")
mcse_value_small = float(coverage_table.loc[
    (coverage_table["metric"] == "value") & (coverage_table["method"] == "normal")
    & (coverage_table["n"] == n_small), "mcse"].iloc[0])
mcse_q_large = float(coverage_table.loc[
    (coverage_table["metric"] == "percentile") & (coverage_table["method"] == "bootstrap_cluster")
    & (coverage_table["n"] == q_n_large), "mcse"].iloc[0])

decision_text = f"""## Решение
В библиотеку метрик отдаём три процедуры. Для value-метрик — нормальный интервал по пользователям с минимальным n = {format_number(n_min_value, 'int')}. Для ratio-метрик — дельта-метод с кластерной дисперсией по пользователям с минимальным n = {format_number(n_min_ratio, 'int')}. Для перцентилей — кластерный бутстреп по пользователям с минимальным n = {format_number(n_min_q, 'int')}. Наивный расчёт по сессиям в библиотеку не отдаём.

## Основание
На малом n = {format_number(n_small, 'int')} нормальный интервал для средней выручки накрывал цель в {format_number(cov_value_small, 'f3')} случаев при заявленном уровне 0.95 — покрытие недобирает больше трёх MCSE своей строки ({format_number(mcse_value_small, 'f4')}). На большом n = {format_number(n_large, 'int')} покрытие {format_number(cov_value_large, 'f3')} входит в допуск трёх MCSE в этой сетке. Дельта-метод на большом n даёт {format_number(cov_ratio_delta_large, 'f3')}, кластерный бутстреп перцентиля — {format_number(cov_q_cluster_large, 'f3')} при MCSE строки {format_number(mcse_q_large, 'f4')}. Общий минимальный объём в этой сетке — n не меньше {format_number(n_min_all, 'int')}.

## Условия
Минимальный n получен на этом логе и этой единице рандомизации; при смене метрики, единицы или хвоста покрытие пересчитывается заново. Интервал читается как частотная процедура и не является высказыванием о вероятности для фиксированного параметра. Прогон показывает следствие при данных предпосылках и не является доказательством для других данных. Наивный расчёт по сессиям запрещён как основная процедура.

## Следующий шаг
Зафиксировать процедуры в библиотеке метрик с этим порогом и пересчитывать карту покрытия при добавлении метрики, смене единицы рандомизации или изменении устройства хвоста."""

decision_sections = publish("decision_sections",
                            sum(1 for line in decision_text.splitlines() if line.startswith("## ")), "int")

library_table = pd.DataFrame([
    {"метрика": "value-метрики (средняя выручка на пользователя)",
     "процедура": "нормальный интервал по пользователям",
     "минимальный n": format_number(n_min_value, "int"),
     "условие применимости": "покрытие проверено на этой метрике и этом хвосте",
     "запрещённый приём": "переносить порог на другую метрику без пересчёта"},
    {"метрика": "ratio-метрики (выручка на сессию)",
     "процедура": "дельта-метод с кластерной дисперсией по пользователям",
     "минимальный n": format_number(n_min_ratio, "int"),
     "условие применимости": "знаменатель положителен, единицы независимы, кластеры учтены",
     "запрещённый приём": "наивная SE по сессиям как основная"},
    {"метрика": "перцентили (верхний перцентиль выручки сессии)",
     "процедура": "кластерный бутстреп по пользователям",
     "минимальный n": format_number(n_min_q, "int"),
     "условие применимости": "пересэмплируется единица рандомизации, число сэмплов названо",
     "запрещённый приём": "бутстреп по сессиям без проверки покрытия"},
])

print(f"K3: минимальные объёмы — value {format_number(n_min_value, 'int')}, ratio {format_number(n_min_ratio, 'int')}, "
      f"перцентиль {format_number(n_min_q, 'int')}; общий порог {format_number(n_min_all, 'int')}; "
      f"разделов в решении {format_number(decision_sections, 'int')}")
print(decision_text)
library_table
