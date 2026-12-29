"""Машинные проверки шага K2 «Таблица и график для заказчика: три метрики с интервалами» — каркас p1-clt-delta,
тип present.

table_matches_key    — сводная таблица по трём метрикам согласована с оценками шага K1 и планом.
figure_three_panels  — панелей три, по метрике на панель; оси подписаны единицами метрик из плана.
ci_drawn             — у каждой панели и группы точка и интервал; границы содержат точку; SVG содержит три панели,
                       шесть интервалов, шесть точек и работает в обеих темах (currentColor).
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

# figure_three_panels
assert int(panels) == 3 and len(figure["panels"]) == 3, "figure_three_panels: панелей не три"
assert [p["title"] for p in figure["panels"]] == [metrics[0]["name"], metrics[1]["name"], metrics[2]["name"]], \
    "figure_three_panels: панели не по метрикам плана"
assert [p["unit"] for p in figure["panels"]] == [metrics[0]["unit"], metrics[1]["unit"], metrics[2]["unit"]], \
    "figure_three_panels: ось панели не подписана единицей метрики из плана"
assert len({m["unit"] for m in metrics}) == 3, "figure_three_panels: у метрик не три разные единицы"
for p in figure["panels"]:
    assert [g["group"] for g in p["groups"]] == ["A", "B"], "figure_three_panels: на панели не две группы A/B"
assert len(chart_table) == 6, "figure_three_panels: в таблице для графика не шесть строк (метрика × группа)"
assert set(chart_table["группа"]) == {"A", "B"} and chart_table["метрика"].nunique() == 3, \
    "figure_three_panels: таблица для графика не покрывает три метрики и две группы"
assert chart_table["единица"].nunique() == 3, "figure_three_panels: у метрик не три разные единицы"

# ci_drawn
primary_g = figure["panels"][0]["groups"]
reg_g = figure["panels"][1]["groups"]
aov_g = figure["panels"][2]["groups"]
assert abs(primary_g[0]["point"] - conv_a) < 1e-12 and abs(primary_g[1]["point"] - conv_b) < 1e-12, \
    "ci_drawn: точки основной метрики не совпадают с оценками групп"
assert abs(reg_g[0]["point"] - reg_a) < 1e-12 and abs(reg_g[1]["point"] - reg_b) < 1e-12, \
    "ci_drawn: точки guardrail не совпадают с оценками групп"
assert abs(aov_g[0]["point"] - aov_a) < 1e-12 and abs(aov_g[1]["point"] - aov_b) < 1e-12, \
    "ci_drawn: точки среднего чека не совпадают с оценками групп"
for g, p_hat, n_group in ((primary_g[0], conv_a, n_a), (primary_g[1], conv_b, n_b)):
    assert g["lo"] < g["point"] < g["hi"], "ci_drawn: интервал основной доли не содержит точку"
    half = z_alpha * math.sqrt(p_hat * (1.0 - p_hat) / n_group)
    assert abs((g["hi"] - g["lo"]) / 2.0 - half) < 1e-9 and abs(g["point"] - g["lo"] - half) < 1e-9, \
        "ci_drawn: границы интервала доли не p ± z·sqrt(p(1−p)/n)"
for g, p_hat, n_group in ((reg_g[0], reg_a, n_a), (reg_g[1], reg_b, n_b)):
    assert g["lo"] < g["point"] < g["hi"], "ci_drawn: интервал guardrail не содержит точку"
    half = z_alpha * math.sqrt(p_hat * (1.0 - p_hat) / n_group)
    assert abs((g["hi"] - g["lo"]) / 2.0 - half) < 1e-9 and abs(g["point"] - g["lo"] - half) < 1e-9, \
        "ci_drawn: границы интервала guardrail не p ± z·sqrt(p(1−p)/n)"
for g, r_hat, se_hat in ((aov_g[0], aov_a, se_ratio_a), (aov_g[1], aov_b, se_ratio_b)):
    assert g["lo"] < g["point"] < g["hi"], "ci_drawn: интервал отношения не содержит точку"
    half = z_alpha * se_hat
    assert abs((g["hi"] - g["lo"]) / 2.0 - half) < 1e-9 and abs(g["point"] - g["lo"] - half) < 1e-9, \
        "ci_drawn: границы интервала отношения не r ± z·SE дельта-метода"
assert abs(ci_half_share - (conv_ci_hi - conv_ci_lo) / 2.0) < 1e-12 and \
    abs(ci_half_share - z_alpha * conv_se) < 1e-12, "ci_drawn: полуширина интервала доли не из оценки"
assert abs(ci_half_reg - (reg_upper - reg_effect)) < 1e-12 and \
    abs(ci_half_reg - NormalDist().inv_cdf(1.0 - alpha) * reg_se) < 1e-12, \
    "ci_drawn: полуширина интервала guardrail не из оценки"
assert abs(ci_half_ratio - (aov_ci_hi - aov_ci_lo) / 2.0) < 1e-12 and \
    abs(ci_half_ratio - z_alpha * aov_se) < 1e-12, "ci_drawn: полуширина интервала отношения не из оценки"
assert figure_svg.count('<g class="panel">') == 3, "ci_drawn: в SVG-фигуре не три панели"
assert figure_svg.count('class="ci"') == 6, "ci_drawn: в SVG-фигуре не шесть интервалов"
assert figure_svg.count('class="point"') == 6, "ci_drawn: в SVG-фигуре не шесть точек"
for p in figure["panels"]:
    assert f'ось: {p["unit"]}' in figure_svg, "ci_drawn: на панели SVG нет подписи оси единицей метрики"
    assert f'>{p["title"]}<' in figure_svg, "ci_drawn: у панели SVG нет заголовка"
assert "currentColor" in figure_svg and "figure-three-panels" in figure_svg, \
    "ci_drawn: фигура не на currentColor (должна работать в обеих темах)"

print("K2: сводная таблица по трём метрикам совпала с оценками K1; фигура 1 × 3 с осями-единицами; "
      "точки и интервалы нарисованы; обе темы через currentColor")
