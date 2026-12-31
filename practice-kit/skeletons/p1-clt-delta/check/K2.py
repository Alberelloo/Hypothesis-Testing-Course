"""Машинные проверки шага K2 «Визуализации» — каркас p1-clt-delta, тип present.

table_matches_key   — сводная таблица по трём метрикам согласована с оценками шага K1 и планом.
figure_three_panels — лес эффектов: три панели по метрикам плана, оси с единицами; данные фигуры,
                      а не строки вёрстки.
ci_drawn            — точка внутри интервала, границы из оценок
                      (z·SE для доли и guardrail, дельта-метод для отношения), ссылка на ноль / границу
                      плана; накопленная конверсия по дням согласована с итоговой конверсией групп.
"""
# table_matches_key
assert int(table_rows) == 3 and len(summary_table) == 3, "table_matches_key: в сводной таблице не три метрики"
assert list(summary_table["роль"]) == ["primary", "guardrail", "secondary"], \
    "table_matches_key: роли строк не primary/guardrail/secondary"
for i in range(3):
    row = summary_table.iloc[i]
    assert row["метрика"] == metrics[i]["name"], f"table_matches_key: метрика строки {i} не из плана"
    assert row["единица"] == metrics[i]["unit"], f"table_matches_key: единица строки {i} не из плана"
r0, r1, r2 = summary_table.iloc[0], summary_table.iloc[1], summary_table.iloc[2]
assert r0["A"] == format_number(conv_a, "pct2") and r0["B"] == format_number(conv_b, "pct2"), \
    "table_matches_key: доли групп A/B не совпадают с оценкой"
assert r0["эффект"] == format_number(conv_effect, "pp2") and r0["эффект, отн."] == format_number(conv_rel, "pct1"), \
    "table_matches_key: эффект основной метрики не совпадает с оценкой"
assert r0["интервал"] == format_number((conv_ci_lo, conv_ci_hi), "ci:pp2"), \
    "table_matches_key: интервал основной метрики не из оценки"
assert r0["p-value"] == format_number(conv_p, "p5"), "table_matches_key: p-value основной метрики не из оценки"
assert r1["A"] == format_number(reg_a, "pct2") and r1["B"] == format_number(reg_b, "pct2"), \
    "table_matches_key: доли регистраций не совпадают с оценкой"
assert r1["эффект"] == format_number(reg_effect, "pp2"), "table_matches_key: эффект guardrail не из оценки"
assert r1["эффект, отн."] == format_number(reg_effect / reg_a, "pct2"), \
    "table_matches_key: относительный эффект guardrail не из оценки"
assert r1["интервал"] == "верхняя граница " + format_number(reg_upper, "pp2"), \
    "table_matches_key: верхняя граница guardrail не из оценки"
assert r1["p-value"] == format_number(p_ni, "p3"), "table_matches_key: p_ni не из оценки"
assert r2["A"] == format_number(aov_a, "f1") + " ₽" and r2["B"] == format_number(aov_b, "f1") + " ₽", \
    "table_matches_key: оценки среднего чека не совпадают с оценкой"
assert r2["эффект"] == format_number(aov_effect, "f1") + " ₽" and \
    r2["эффект, отн."] == format_number(aov_rel, "pct2"), "table_matches_key: эффект среднего чека не из оценки"
assert r2["интервал"] == format_number((aov_ci_lo, aov_ci_hi), "ci:f1") + " ₽", \
    "table_matches_key: интервал среднего чека не из оценки"
assert r2["p-value"] == format_number(aov_p, "p3"), "table_matches_key: p-value среднего чека не из оценки"

# figure_three_panels — лес эффектов: данные, по которым нарисованы панели
assert int(panels) == 3 and len(forest["panels"]) == 3, "figure_three_panels: панелей не три"
assert [p["title"] for p in forest["panels"]] == [metrics[0]["name"], metrics[1]["name"], metrics[2]["name"]], \
    "figure_three_panels: панели не по метрикам плана"
assert [p["unit"] for p in forest["panels"]] == ["п.п.", "п.п.", "₽"], \
    "figure_three_panels: оси панелей не подписаны единицами эффекта (п.п. / ₽)"
assert len(forest_table) == 3 and list(forest_table["единица"]) == ["п.п.", "п.п.", "₽"], \
    "figure_three_panels: в таблице фигуры не три строки с единицами"
assert [p["zero"] for p in forest["panels"]] == [0.0, 0.0, 0.0], \
    "figure_three_panels: на панелях не отмечен ноль"
assert forest["panels"][1]["reference"] is not None and \
    abs(forest["panels"][1]["reference"] - reg_margin_abs * 100.0) < 1e-12, \
    "figure_three_panels: на панели guardrail не отмечена граница плана"
assert forest["panels"][0]["reference"] is None and forest["panels"][2]["reference"] is None, \
    "figure_three_panels: у метрик без границы плана лишняя опорная линия"

# ci_drawn — границы интервалов из оценок, а не набраны в подписи
p0, p1, p2 = forest["panels"]
assert abs(p0["point"] - conv_effect * 100.0) < 1e-9, "ci_drawn: точка основной метрики не из эффекта"
assert abs(p0["lo"] - conv_ci_lo * 100.0) < 1e-9 and abs(p0["hi"] - conv_ci_hi * 100.0) < 1e-9, \
    "ci_drawn: границы основной метрики не из её интервала"
assert abs(p1["point"] - reg_effect * 100.0) < 1e-9, "ci_drawn: точка guardrail не из эффекта"
assert abs(p1["lo"] - (reg_effect - z_alpha * reg_se) * 100.0) < 1e-9 and \
    abs(p1["hi"] - (reg_effect + z_alpha * reg_se) * 100.0) < 1e-9, \
    "ci_drawn: границы guardrail не эффект ± z·SE"
assert abs(p2["point"] - aov_effect) < 1e-9, "ci_drawn: точка отношения не из эффекта"
assert abs(p2["lo"] - aov_ci_lo) < 1e-9 and abs(p2["hi"] - aov_ci_hi) < 1e-9, \
    "ci_drawn: границы отношения не из его интервала"
for p in forest["panels"]:
    assert p["lo"] < p["point"] < p["hi"], "ci_drawn: интервал не содержит точку или вырожден"
assert abs(ci_half_share - (conv_ci_hi - conv_ci_lo) / 2.0) < 1e-12 and \
    abs(ci_half_share - z_alpha * conv_se) < 1e-12, "ci_drawn: полуширина интервала доли не из оценки"
assert abs(ci_half_reg - z_alpha * reg_se) < 1e-12 and \
    abs(ci_half_reg - (reg_effect + z_alpha * reg_se - (reg_effect - z_alpha * reg_se)) / 2.0) < 1e-12, \
    "ci_drawn: полуширина двустороннего интервала guardrail не из оценки"
assert abs(ci_half_ratio - (aov_ci_hi - aov_ci_lo) / 2.0) < 1e-12 and \
    abs(ci_half_ratio - z_alpha * aov_se) < 1e-12, "ci_drawn: полуширина интервала отношения не из оценки"

# Накопленная конверсия по дням: обе группы, все дни окна, итог = оценке конверсии
assert len(cumulative) == 2 * int(plan["days"]), "ci_drawn: в накопленной конверсии не все дни и группы"
assert set(cumulative["группа"]) == {"A", "B"}, "ci_drawn: в накопленной конверсии не две группы"
assert sorted(int(d) for d in cumulative["день"].unique()) == list(range(1, int(plan["days"]) + 1)), \
    "ci_drawn: дни накопленной конверсии не покрывают окно"
for group, conv_group in (("A", conv_a), ("B", conv_b)):
    part = cumulative[cumulative["группа"] == group].sort_values("день")
    assert (part["назначено"].diff().dropna() >= 0).all(), \
        f"ci_drawn: назначенные к дню в группе {group} убывают"
    assert (part["первые заказы"].diff().dropna() >= 0).all(), \
        f"ci_drawn: первые заказы к дню в группе {group} убывают"
    assert abs(float(part["накопленная конверсия"].iloc[-1]) - conv_group) < 1e-12, \
        f"ci_drawn: итог накопленной конверсии группы {group} не равен оценке конверсии"
    assert (part["накопленная конверсия"] >= 0.0).all() and (part["накопленная конверсия"] <= 1.0).all(), \
        f"ci_drawn: накопленная конверсия группы {group} вне [0; 1]"

print("K2: сводная таблица совпала с оценками K1; лес эффектов из трёх панелей с осями-единицами; "
      "границы интервалов из оценок; накопленная конверсия по дням согласована с итогом")
