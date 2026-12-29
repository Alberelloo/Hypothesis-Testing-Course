"""Эталон шага K3 «Бизнес-записка: эффект на пользователя, на день, прогноз» — каркас p1-clt-delta, тип шага decide.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: оценки и интервалы (K1); таблицы и фигура (K2); план — правило решения, users_per_day, horizon_days.
Артефакт: бизнес-записка markdown в выводе и таблица «показатель → значение».
Инструменты: format_number.
Проверки: check/K3.py — report_sections, decision_consistent, business_numbers_consistent.
"""
NUMBERS = (
    "orders_per_day",
    "rev_user_a",
    "rev_user_b",
    "rev_user_effect",
    "revenue_per_day",
    "horizon_days",
    "projection",
    "orders_projection",
    "decision",
    "next_step",
    "decision_sections",
)

alpha = float(plan["alpha"])
users_per_day = int(plan["users_per_day"])
horizon_days = publish("horizon_days", int(plan["horizon_days"]), "int")

# ---- Эффект на пользователя и перевод на день и горизонт плана
orders_per_day = publish("orders_per_day", (conv_b - conv_a) * users_per_day, "f1")
rev_user_a = publish("rev_user_a", float(u_a["revenue"].mean()), "f0")
rev_user_b = publish("rev_user_b", float(u_b["revenue"].mean()), "f0")
rev_user_effect = publish("rev_user_effect", rev_user_b - rev_user_a, "f1")
revenue_per_day = publish("revenue_per_day", rev_user_effect * users_per_day, "f0")
projection = publish("projection", revenue_per_day * horizon_days, "f0")
orders_projection = publish("orders_projection", orders_per_day * horizon_days, "f1")

# ---- Решение по правилу плана: по основной метрике p-value ниже alpha и нижняя граница ДИ выше нуля
decision_code = "rollout" if (conv_p < alpha and conv_ci_lo > 0.0) else "hold"
decision = publish("decision", decision_code, "decision")

# Следующий шаг — по коду решения плана: rollout и hold получают разные рекомендации.
if decision_code == "rollout":
    next_step = publish("next_step",
                        "Выкатить изменение поэтапно и следить за обеими метриками; при смене метрики или горизонта "
                        "пересчитать прогноз.", "str")
else:
    next_step = publish("next_step",
                        "Не выкатывать: эффект по основной метрике не проходит правило плана; собрать объём или "
                        "изменить изменение, при пересчёте — то же правило.", "str")

# Вторая половина фразы о мощности — по вычисленному сравнению MDE с эффектом, а не по сиду.
if mde_ratio_vs_effect == "больше":
    power_note = "мощность на таком эффекте ниже плановой"
else:
    power_note = "эффект не меньше MDE — мощность на таком эффекте не ниже плановой"

decision_text = f"""## Решение
{format_number(decision, 'decision')}: по основной метрике двусторонний p-value {format_number(conv_p, 'p5')} при alpha {format_number(alpha, 'f2')} и нижняя граница интервала {format_number(conv_ci_lo, 'pp2')}. Правило плана: выкатка, если по основной метрике p-value ниже alpha и нижняя граница интервала выше нуля; вторая метрика зафиксирована заранее и приведена справочно.

## Основание
Конверсия в заказ: A — {format_number(conv_a, 'pct2')}, B — {format_number(conv_b, 'pct2')}, эффект {format_number(conv_effect, 'pp2')} ({format_number(conv_rel, 'pct1')}), интервал {format_number((conv_ci_lo, conv_ci_hi), 'ci:pp2')}, p-value {format_number(conv_p, 'p5')}. Выручка на сессию: A — {format_number(ratio_a, 'f1')} ₽, B — {format_number(ratio_b, 'f1')} ₽, эффект {format_number(ratio_effect, 'f1')} ₽ ({format_number(ratio_rel, 'pct2')}), интервал {format_number((ratio_ci_lo, ratio_ci_hi), 'ci:f1')} ₽, p-value {format_number(ratio_p, 'p3')}; вторая метрика — справочно. На пользователя: {format_number(rev_user_effect, 'f1')} ₽ выручки. На день: {format_number(orders_per_day, 'f1')} заказа и {format_number(revenue_per_day, 'f0')} ₽. Горизонт плана {format_number(horizon_days, 'int')} дней: {format_number(orders_projection, 'f1')} заказа и {format_number(projection, 'f0')} ₽.

## Условия
Метрики зафиксированы заранее, поправок на множественность нет. SRM проверен до оценок: p-value {format_number(srm_pvalue, 'p3')} при пороге {format_number(float(plan['srm_threshold']), 'p3')}. MDE основной метрики {format_number(mde_share_abs, 'f4')} при плановом {format_number(mde_abs_plan, 'f4')}; относительный MDE отношения {format_number(mde_ratio_rel, 'pct2')} от базы — {mde_ratio_vs_effect} фактического относительного эффекта {format_number(ratio_rel, 'pct2')} — {power_note}. Прогноз исходит из прежнего дневного объёма пользователей и сохранения эффекта на горизонте; при смене объёма или выгорании эффекта — пересчитать. Интервал — частотная процедура; правило решения — из плана теста.

## Следующий шаг
{next_step}"""

decision_sections = publish("decision_sections",
                            sum(1 for line in decision_text.splitlines() if line.startswith("## ")), "int")

business_table = pd.DataFrame([
    {"показатель": "эффект на пользователя, конверсия", "значение": format_number(conv_effect, "pp2")},
    {"показатель": "эффект на пользователя, выручка", "значение": format_number(rev_user_effect, "f1") + " ₽"},
    {"показатель": "заказы в день", "значение": format_number(orders_per_day, "f1")},
    {"показатель": "выручка в день", "значение": format_number(revenue_per_day, "f0") + " ₽"},
    {"показатель": "горизонт плана, дней", "значение": format_number(horizon_days, "int")},
    {"показатель": "прогноз заказов за горизонт", "значение": format_number(orders_projection, "f1")},
    {"показатель": "прогноз выручки за горизонт", "значение": format_number(projection, "f0") + " ₽"},
    {"показатель": "решение по правилу плана", "значение": format_number(decision, "decision")},
])

print(f"K3: решение {format_number(decision, 'decision')}; на пользователя {format_number(rev_user_effect, 'f1')} ₽, "
      f"на день {format_number(orders_per_day, 'f1')} заказа и {format_number(revenue_per_day, 'f0')} ₽, "
      f"за {format_number(horizon_days, 'int')} дней {format_number(orders_projection, 'f1')} заказа и "
      f"{format_number(projection, 'f0')} ₽")
print(decision_text)
print(business_table.to_string(index=False))
business_table
