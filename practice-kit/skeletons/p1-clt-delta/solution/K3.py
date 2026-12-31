"""Эталон шага K3 «Отчёт для бизнес-заказчика» — каркас p1-clt-delta, тип decide.

Входы: оценки и интервалы (K1); таблицы и фигура (K2); план — правило решения, visitors_per_day, horizon_days.
Артефакт: записка markdown из пяти разделов, таблица «показатель → значение» и её PNG-таблица денег.
Части `# %%` — ячейки teacher-ноутбука; проверки — check/K3.py (исполняются на сборке).
"""

# %% Деньги на нового посетителя и на месяц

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

# ---- Выручка на нового посетителя по первым заказам (повторные не включены) = конверсия × средний чек
# первого заказа; перевод на день и месяц при текущем потоке новых посетителей
rev_per_visitor_a = publish("rev_per_visitor_a", conv_a * aov_a, "f0")
rev_per_visitor_b = publish("rev_per_visitor_b", conv_b * aov_b, "f0")
delta_rev_per_visitor = publish("delta_rev_per_visitor", rev_per_visitor_b - rev_per_visitor_a, "f1")
delta_first_orders_per_day = publish("delta_first_orders_per_day", conv_effect * visitors_per_day, "f1")
delta_rev_per_day_full = publish("delta_rev_per_day_full", delta_rev_per_visitor * visitors_per_day, "f0")
forecast_delta_30d = publish("forecast_delta_30d", delta_rev_per_day_full * horizon_days, "f0")
forecast_first_orders_30d = publish("forecast_first_orders_30d", delta_first_orders_per_day * horizon_days, "f1")

# %% Решение и записка для бизнес-заказчика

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

## Что это значит для бизнеса

Конверсия в первый заказ у новых посетителей: A — {format_number(conv_a, 'pct2')}, B — {format_number(conv_b, 'pct2')}, эффект {format_number(conv_effect, 'pp2')} ({format_number(conv_rel, 'pct1')}); это {format_number(delta_first_orders_per_day, 'f1')} первых заказов в день при прежнем потоке новых посетителей. Доля регистраций: A — {format_number(reg_a, 'pct2')}, B — {format_number(reg_b, 'pct2')}, эффект {format_number(reg_effect, 'pp2')} — guardrail.

## Деньги

Выручка на нового посетителя по первым заказам, повторные не включены = конверсия × средний чек первого заказа: A — {format_number(rev_per_visitor_a, 'f0')} ₽, B — {format_number(rev_per_visitor_b, 'f0')} ₽, разность {format_number(delta_rev_per_visitor, 'f1')} ₽. При текущем потоке новых посетителей прирост выручки — {format_number(delta_rev_per_day_full, 'f0')} ₽ в день и {format_number(forecast_delta_30d, 'f0')} ₽ за месяц ({format_number(horizon_days, 'int')} дней); это {format_number(forecast_first_orders_30d, 'f1')} дополнительных первых заказов за месяц. Допущение: в деньги входят только первые заказы, повторные не включены; поток новых посетителей и эффект сохраняются на месяц. Средний чек первого заказа {aov_direction}: A — {format_number(aov_a, 'f1')} ₽, B — {format_number(aov_b, 'f1')} ₽, эффект {format_number(aov_effect, 'f1')} ₽ ({format_number(aov_rel, 'pct2')}), интервал {format_number((aov_ci_lo, aov_ci_hi), 'ci:f1')} ₽ — {aov_vs_zero}; метрика зафиксирована заранее и приводится справочно.

## Риски и допущения

Guardrail: доля новых регистраций, верхняя граница одностороннего интервала {format_number(reg_upper, 'pp2')} не выше границы плана {format_number(reg_margin_abs, 'pp2')} — {ni_sentence}. Сплит проверен до оценок; метрики зафиксированы заранее; поправок на множественность нет; интервал — частотная процедура. Допущения прогноза: прежний дневной объём новых посетителей и сохранение эффекта на горизонте; при смене объёма или выгорании эффекта — пересчитать. После раскатки наблюдать за конверсией в первый заказ, долей регистраций и средним чеком первого заказа.

## Следующий шаг

{next_step}"""

decision_sections = publish("decision_sections",
                            sum(1 for line in decision_text.splitlines() if line.startswith("## ")), "int")

from IPython.display import Markdown

display(Markdown(decision_text))

# %% Таблица денег

business_table = pd.DataFrame([
    {"показатель": "выручка на нового посетителя, A", "значение": format_number(rev_per_visitor_a, "f0") + " ₽"},
    {"показатель": "выручка на нового посетителя, B", "значение": format_number(rev_per_visitor_b, "f0") + " ₽"},
    {"показатель": "разность выручки на нового посетителя (только первые заказы)",
     "значение": format_number(delta_rev_per_visitor, "f1") + " ₽"},
    {"показатель": "разность выручки в день при текущем потоке",
     "значение": format_number(delta_rev_per_day_full, "f0") + " ₽"},
    {"показатель": "прогноз выручки за месяц при текущем потоке",
     "значение": format_number(forecast_delta_30d, "f0") + " ₽"},
    {"показатель": "прогноз первых заказов за месяц",
     "значение": format_number(forecast_first_orders_30d, "f1")},
    {"показатель": "горизонт плана, дней", "значение": format_number(horizon_days, "int")},
    {"показатель": "доля регистраций, верхняя граница", "значение": format_number(reg_upper, "pp2")},
    {"показатель": "решение по правилу плана", "значение": format_number(decision, "decision")},
])

import matplotlib.pyplot as plt

fig, ax = plt.subplots(figsize=(12.5, 6.4))
fig.patch.set_facecolor("white")
ax.set_facecolor("white")
ax.axis("off")
ax.set_title("Деньги: только первые заказы, поток новых посетителей сохраняется", fontsize=13)
tab = ax.table(cellText=business_table.to_numpy(), colLabels=list(business_table.columns),
               loc="center", cellLoc="left", colWidths=[0.68, 0.32])
tab.auto_set_font_size(False)
tab.set_fontsize(9)
tab.scale(1.0, 1.5)
for (row, _col), cell in tab.get_celld().items():
    cell.set_edgecolor("0.6")
    if row == 0:
        cell.set_facecolor("0.9")
fig.tight_layout()

display(business_table)
plt.show()
