"""Машинные проверки шага K3 «Отчёт для бизнес-заказчика» — каркас p1-clt-delta, тип decide.

report_sections             — в записке пять непустых разделов формата: «Решение», «Что это значит для
                              бизнеса», «Деньги», «Риски и допущения», «Следующий шаг».
decision_consistent         — решение следует правилу плана и согласовано с ключом.
business_numbers_consistent — числа записки согласованы с оценками и планом: на нового посетителя,
                              в день и за месяц при текущем потоке; только первые заказы.
"""
KEY = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
OBS = KEY["observed"]
TITLES = ["Решение", "Что это значит для бизнеса", "Деньги", "Риски и допущения", "Следующий шаг"]

# report_sections
lines = decision_text.splitlines()
headings = [line[3:].strip() for line in lines if line.startswith("## ")]
assert decision_sections == 5, "report_sections: разделов не пять"
assert headings == TITLES, f"report_sections: заголовки разделов не совпадают с форматом: {headings}"
for title in TITLES:
    start = next(j for j, line in enumerate(lines) if line.strip() == f"## {title}")
    end = next((j for j in range(start + 1, len(lines)) if lines[j].startswith("## ")), len(lines))
    body = "\n".join(lines[start + 1:end]).strip()
    assert body, f"report_sections: раздел «{title}» пуст"
assert set(business_table.columns) == {"показатель", "значение"}, "report_sections: в таблице записки не те столбцы"
assert len(business_table) >= 6, "report_sections: в таблице записки меньше шести показателей"
assert "p-value" not in decision_text, "report_sections: в записке жаргон p-value"
assert "p_value" not in decision_text and "p-value" not in " ".join(business_table["показатель"].tolist())

# decision_consistent
expected = apply_decision_rule(primary, ni, alpha)
assert decision == expected == KEY["verdict"]["decision"], "decision_consistent: решение не по правилу плана или ключу"
assert decision in ("rollout", "hold"), "decision_consistent: решение вне rollout/hold"
assert format_number(decision, "decision") in decision_text, "decision_consistent: решения нет в записке"
if decision == "rollout":
    assert conv_p < alpha and conv_ci_lo > 0.0 and bool(ni["proven"]), \
        "decision_consistent: выкатка без обоих условий правила"
else:
    assert not (conv_p < alpha and conv_ci_lo > 0.0 and bool(ni["proven"])), \
        "decision_consistent: hold при выполненных условиях"
assert "метрики зафиксированы заранее" in decision_text, "decision_consistent: не названы условия плана"
assert "справочно" in decision_text, "decision_consistent: средний чек не назван справочной метрикой"
assert "решение по правилу плана" in " ".join(business_table["показатель"].tolist()), \
    "decision_consistent: таблица записки не называет решение"

# business_numbers_consistent
assert abs(delta_first_orders_per_day - OBS["delta_first_orders_per_day"]) < 1e-6, \
    "business_numbers_consistent: первые заказы в день не совпадают с ключом"
assert abs(delta_first_orders_per_day - conv_effect * visitors_per_day) < 1e-9, \
    "business_numbers_consistent: первые заказы в день не равны эффекту конверсии × visitors_per_day"
assert abs(rev_per_visitor_a - OBS["rev_per_visitor_a"]) < 1e-6 and \
    abs(rev_per_visitor_b - OBS["rev_per_visitor_b"]) < 1e-6, \
    "business_numbers_consistent: выручка на посетителя не совпадает с ключом"
assert abs(rev_per_visitor_a - conv_a * aov_a) < 1e-9 and abs(rev_per_visitor_b - conv_b * aov_b) < 1e-9, \
    "business_numbers_consistent: выручка на посетителя не равна конверсии × среднему чеку"
assert abs(delta_rev_per_visitor - (rev_per_visitor_b - rev_per_visitor_a)) < 1e-9, \
    "business_numbers_consistent: разность выручки на посетителя не равна разности групп"
assert abs(delta_rev_per_visitor - OBS["delta_rev_per_visitor"]) < 1e-6, \
    "business_numbers_consistent: разность выручки на посетителя не совпадает с ключом"
assert abs(delta_rev_per_day_full - delta_rev_per_visitor * visitors_per_day) < 1e-6, \
    "business_numbers_consistent: выручка в день не равна разности на посетителя × visitors_per_day"
assert abs(delta_rev_per_day_full - OBS["delta_rev_per_day_full"]) < 1e-4, \
    "business_numbers_consistent: выручка в день не совпадает с ключом"
assert abs(forecast_delta_30d - delta_rev_per_day_full * horizon_days) < 1e-6, \
    "business_numbers_consistent: прогноз не равен выручке в день × horizon_days"
assert abs(forecast_delta_30d - OBS["forecast_delta_30d"]) < 1e-4, \
    "business_numbers_consistent: прогноз не совпадает с ключом"
assert abs(forecast_first_orders_30d - delta_first_orders_per_day * horizon_days) < 1e-6, \
    "business_numbers_consistent: прогноз первых заказов не равен заказам в день × horizon_days"
assert horizon_days == int(plan["horizon_days"]), "business_numbers_consistent: горизонт не из плана"
assert visitors_per_day == int(plan["visitors_per_day"]), "business_numbers_consistent: поток не из плана"
for text_value in (format_number(rev_per_visitor_a, "rub0"), format_number(rev_per_visitor_b, "rub0"),
                   format_number(delta_rev_per_visitor, "rub0"), format_number(delta_first_orders_per_day, "f1"),
                   format_number(delta_rev_per_day_full, "rub0"), format_number(horizon_days, "int"),
                   format_number(forecast_delta_30d, "rub0"), format_number(forecast_first_orders_30d, "f1")):
    assert text_value in decision_text, f"business_numbers_consistent: числа {text_value!r} нет в записке"
assert next_step in decision_text, "business_numbers_consistent: следующего шага нет в записке"
for row in business_table.itertuples(index=False):
    assert "₽" not in row.значение or row.значение.endswith("₽"), "business_numbers_consistent: единица строки таблицы"
assert any("прогноз выручки" in v for v in business_table["показатель"]), \
    "business_numbers_consistent: в таблице нет прогноза выручки"
assert "неухудшение доказано" in decision_text or "неухудшение не доказано" in decision_text, \
    "business_numbers_consistent: вердикт guardrail не назван словами"
assert "не выше границы плана" in decision_text, "business_numbers_consistent: граница guardrail не названа числом"
assert "средний чек первого заказа" in decision_text and "справочно" in decision_text, \
    "business_numbers_consistent: средний чек не разобран отдельно"
assert "по первым заказам, повторные не включены" in decision_text, \
    "business_numbers_consistent: не уточнено, что выручка на нового посетителя — по первым заказам без повторных"
assert "за месяц" in decision_text.lower() and "при текущем потоке" in decision_text.lower(), \
    "business_numbers_consistent: деньги на месяц при текущем потоке не названы"
assert any("на нового посетителя" in v for v in business_table["показатель"]) and \
    any("в день" in v for v in business_table["показатель"]) and \
    any("за месяц" in v for v in business_table["показатель"]), \
    "business_numbers_consistent: в таблице денег нет посетителя, дня или месяца"

print("K3: записка из пяти разделов; решение по правилу плана; деньги на посетителя, в день и за месяц "
      "при текущем потоке согласованы; средний чек и guardrail названы")
