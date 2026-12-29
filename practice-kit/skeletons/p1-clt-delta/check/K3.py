"""Машинные проверки шага K3 «Бизнес-записка: эффект на пользователя, на день, прогноз» — каркас p1-clt-delta,
тип шага decide.

report_sections            — в записке четыре непустых раздела формата «Решение → основание → условия →
                             следующий шаг».
decision_consistent        — решение следует правилу плана: p-value основной метрики ниже alpha и нижняя
                             граница ДИ выше нуля.
business_numbers_consistent — числа записки согласованы с оценками и планом: заказы в день равны ключу,
                             день = пользователь × users_per_day, прогноз = день × horizon_days.
"""
KEY = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
TITLES = ["Решение", "Основание", "Условия", "Следующий шаг"]

# report_sections
lines = decision_text.splitlines()
headings = [line[3:].strip() for line in lines if line.startswith("## ")]
assert decision_sections == 4, "report_sections: разделов не четыре"
assert headings == TITLES, f"report_sections: заголовки разделов не совпадают с форматом: {headings}"
for title in TITLES:
    start = next(j for j, line in enumerate(lines) if line.strip() == f"## {title}")
    end = next((j for j in range(start + 1, len(lines)) if lines[j].startswith("## ")), len(lines))
    body = "\n".join(lines[start + 1:end]).strip()
    assert body, f"report_sections: раздел «{title}» пуст"
assert set(business_table.columns) == {"показатель", "значение"}, "report_sections: в таблице записки не те столбцы"
assert len(business_table) >= 6, "report_sections: в таблице записки меньше шести показателей"

# decision_consistent
expected = "rollout" if (conv_p < alpha and conv_ci_lo > 0.0) else "hold"
assert decision == expected, "decision_consistent: решение не следует правилу плана"
assert decision in ("rollout", "hold"), "decision_consistent: решение вне rollout/hold"
assert format_number(decision, "decision") in decision_text, "decision_consistent: решения нет в записке"
if decision == "rollout":
    assert conv_p < alpha and conv_ci_lo > 0.0, "decision_consistent: выкатка без обоих условий правила"
else:
    assert not (conv_p < alpha and conv_ci_lo > 0.0), "decision_consistent: hold при выполненных условиях"
assert "поправок на множественность нет" in decision_text, "decision_consistent: не названы условия множественности"
assert "справочно" in decision_text, "decision_consistent: вторая метрика не названа справочной"
assert "выкатка, если" in decision_text, "decision_consistent: правило решения не названо в записке"
assert business_table["значение"].str.contains(decision).any(), \
    "decision_consistent: таблица записки не называет решение"

# business_numbers_consistent
obs = KEY["observed"]
assert abs(orders_per_day - obs["effect_primary_daily"]) < 1e-6, \
    "business_numbers_consistent: заказы в день не равны effect_primary_daily ключа"
assert abs(orders_per_day - (conv_b - conv_a) * users_per_day) < 1e-9, \
    "business_numbers_consistent: заказы в день не равны эффекту конверсии × users_per_day"
assert abs(rev_user_a - float(users.loc[users["group"] == "A", "revenue"].mean())) < 1e-9, \
    "business_numbers_consistent: выручка на пользователя A не из таблицы пользователей"
assert abs(rev_user_b - float(users.loc[users["group"] == "B", "revenue"].mean())) < 1e-9, \
    "business_numbers_consistent: выручка на пользователя B не из таблицы пользователей"
assert abs(rev_user_effect - (rev_user_b - rev_user_a)) < 1e-9, \
    "business_numbers_consistent: эффект на пользователя не равен разности групп"
assert abs(revenue_per_day - rev_user_effect * users_per_day) < 1e-6, \
    "business_numbers_consistent: выручка в день не равна эффекту на пользователя × users_per_day"
assert abs(projection - revenue_per_day * horizon_days) < 1e-6, \
    "business_numbers_consistent: прогноз не равен выручке в день × horizon_days"
assert abs(orders_projection - orders_per_day * horizon_days) < 1e-6, \
    "business_numbers_consistent: прогноз заказов не равен заказам в день × horizon_days"
assert horizon_days == int(plan["horizon_days"]), "business_numbers_consistent: горизонт не из плана"
assert users_per_day == int(plan["users_per_day"]), "business_numbers_consistent: поток не из плана"
for text_value in (format_number(rev_user_effect, "f1"), format_number(orders_per_day, "f1"),
                   format_number(revenue_per_day, "f0"), format_number(horizon_days, "int"),
                   format_number(projection, "f0"), format_number(orders_projection, "f1")):
    assert text_value in decision_text, f"business_numbers_consistent: числа {text_value!r} нет в записке"
for row in business_table.itertuples(index=False):
    assert "₽" not in row.значение or row.значение.endswith("₽"), "business_numbers_consistent: единица строки таблицы"
assert any("прогноз выручки" in v for v in business_table["показатель"]), \
    "business_numbers_consistent: в таблице нет прогноза выручки"

print("K3: записка из четырёх разделов; решение по правилу плана; числа на пользователя, день и горизонт согласованы")
