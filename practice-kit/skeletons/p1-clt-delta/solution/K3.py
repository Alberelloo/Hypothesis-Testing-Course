"""Эталон шага K3 «Записка для product-менеджера: решение, деньги, риски» — каркас p1-clt-delta,
тип decide.

Входы: оценки и интервалы (K1); таблицы и фигура (K2); план — правило решения, visitors_per_day, horizon_days.
Артефакт: записка markdown из пяти разделов и таблица «показатель → значение».
Проверки: check/K3.py — report_sections, decision_consistent, business_numbers_consistent.
"""
NUMBERS = (
    "horizon_days",
    "rev_per_visitor_a",
    "rev_per_visitor_b",
    "delta_rev_per_visitor",
    "delta_first_orders_per_day",
    "delta_rev_per_day_full",
    "forecast_delta_30d",
    "forecast_first_orders_30d",
    "decision_sections",
    "next_step",
)

alpha = float(plan["alpha"])
visitors_per_day = int(plan["visitors_per_day"])
horizon_days = publish("horizon_days", int(plan["horizon_days"]), "int")

# ---- Выручка на нового посетителя по первым заказам (повторные не включены) = конверсия × средний чек первого заказа; перевод на день и горизонт
rev_per_visitor_a = publish("rev_per_visitor_a", conv_a * aov_a, "f0")
rev_per_visitor_b = publish("rev_per_visitor_b", conv_b * aov_b, "f0")
delta_rev_per_visitor = publish("delta_rev_per_visitor", rev_per_visitor_b - rev_per_visitor_a, "f1")
delta_first_orders_per_day = publish("delta_first_orders_per_day", conv_effect * visitors_per_day, "f1")
delta_rev_per_day_full = publish("delta_rev_per_day_full", delta_rev_per_visitor * visitors_per_day, "f0")
forecast_delta_30d = publish("forecast_delta_30d", delta_rev_per_day_full * horizon_days, "f0")
forecast_first_orders_30d = publish("forecast_first_orders_30d", delta_first_orders_per_day * horizon_days, "f1")

# ---- Следующий шаг — по коду решения плана: rollout и hold получают разные рекомендации
if decision == "rollout":
    next_step = publish("next_step",
                        "Выкатить снижение порога предоплаты на всех поэтапно и следить за конверсией в первый заказ, "
                        "долей регистраций и средним чеком первого заказа; при смене объёма или условий — пересчитать.",
                        "str")
else:
    next_step = publish("next_step",
                        "Не выкатывать: правило плана не выполнено; назвать причину остановки и следующий шаг — "
                        "новый объём или новый дизайн теста.", "str")

if decision == "rollout":
    decision_sentence = ("Основная метрика надёжно отличима от нуля и направлена в плюс: нижняя граница интервала "
                         f"{format_number(conv_ci_lo, 'pp2')} выше нуля; по guardrail неухудшение доказано — верхняя "
                         f"граница {format_number(reg_upper, 'pp2')} не выше границы плана "
                         f"{format_number(reg_margin_abs, 'pp2')}.")
else:
    decision_sentence = ("Правило плана не выполнено: эффект основной метрики не отличим от нуля надёжно или "
                         "неухудшение по guardrail не доказано.")

if aov_effect > 0:
    aov_direction = "вырос"
elif aov_effect < 0:
    aov_direction = "снизился"
else:
    aov_direction = "не изменился"

ni_sentence = ("неухудшение доказано" if ni["proven"] else "неухудшение не доказано")

decision_text = f"""## Решение
{format_number(decision, 'decision')}: {decision_sentence}

## Что это значит для продукта
Конверсия в первый заказ у новых посетителей: A — {format_number(conv_a, 'pct2')}, B — {format_number(conv_b, 'pct2')}, эффект {format_number(conv_effect, 'pp2')} ({format_number(conv_rel, 'pct1')}); это {format_number(delta_first_orders_per_day, 'f1')} первых заказов в день при прежнем потоке новых посетителей. Доля регистраций: A — {format_number(reg_a, 'pct2')}, B — {format_number(reg_b, 'pct2')}, эффект {format_number(reg_effect, 'pp2')}.

## Деньги
Выручка на нового посетителя по первым заказам, повторные не включены = конверсия × средний чек первого заказа: A — {format_number(rev_per_visitor_a, 'f0')} ₽, B — {format_number(rev_per_visitor_b, 'f0')} ₽, разность {format_number(delta_rev_per_visitor, 'f1')} ₽. Выручка в день при полной раскатке — {format_number(delta_rev_per_day_full, 'f0')} ₽; прогноз на горизонт {format_number(horizon_days, 'int')} дней — {format_number(forecast_delta_30d, 'f0')} ₽ и {format_number(forecast_first_orders_30d, 'f1')} первых заказов. Средний чек первого заказа {aov_direction}: A — {format_number(aov_a, 'f1')} ₽, B — {format_number(aov_b, 'f1')} ₽, эффект {format_number(aov_effect, 'f1')} ₽ ({format_number(aov_rel, 'pct2')}), интервал {format_number((aov_ci_lo, aov_ci_hi), 'ci:f1')} ₽ — {aov_vs_zero}; метрика зафиксирована заранее и приводится справочно.

## Риски и условия
Guardrail: доля новых регистраций, верхняя граница одностороннего интервала {format_number(reg_upper, 'pp2')} не выше границы плана {format_number(reg_margin_abs, 'pp2')} — {ni_sentence}. Допущения прогноза: прежний дневной объём новых посетителей и сохранение эффекта на горизонте; при смене объёма или выгорании эффекта — пересчитать. После раскатки наблюдать за конверсией в первый заказ, долей регистраций и средним чеком первого заказа. Сплит проверен до оценок; метрики зафиксированы заранее; интервал — частотная процедура.

## Следующий шаг
{next_step}"""

decision_sections = publish("decision_sections",
                            sum(1 for line in decision_text.splitlines() if line.startswith("## ")), "int")

business_table = pd.DataFrame([
    {"показатель": "эффект на посетителя, конверсия", "значение": format_number(conv_effect, "pp2")},
    {"показатель": "эффект на посетителя, выручка", "значение": format_number(delta_rev_per_visitor, "f1") + " ₽"},
    {"показатель": "первые заказы в день", "значение": format_number(delta_first_orders_per_day, "f1")},
    {"показатель": "выручка в день", "значение": format_number(delta_rev_per_day_full, "f0") + " ₽"},
    {"показатель": "горизонт плана, дней", "значение": format_number(horizon_days, "int")},
    {"показатель": "прогноз первых заказов за горизонт", "значение": format_number(forecast_first_orders_30d, "f1")},
    {"показатель": "прогноз выручки за горизонт", "значение": format_number(forecast_delta_30d, "f0") + " ₽"},
    {"показатель": "доля регистраций, верхняя граница", "значение": format_number(reg_upper, "pp2")},
    {"показатель": "решение по правилу плана", "значение": format_number(decision, "decision")},
])

print(f"K3: решение {format_number(decision, 'decision')}; выручка на нового посетителя по первым заказам "
      f"(повторные не включены) {format_number(delta_rev_per_visitor, 'f1')} ₽, "
      f"на день {format_number(delta_first_orders_per_day, 'f1')} первых заказов и {format_number(delta_rev_per_day_full, 'f0')} ₽, "
      f"за {format_number(horizon_days, 'int')} дней {format_number(forecast_first_orders_30d, 'f1')} первых заказов и "
      f"{format_number(forecast_delta_30d, 'f0')} ₽")
print(decision_text)
print(business_table.to_string(index=False))
business_table
