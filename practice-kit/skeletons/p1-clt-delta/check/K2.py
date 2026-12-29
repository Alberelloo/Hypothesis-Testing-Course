"""Машинные проверки шага K2 «Таблицы и графики для заказчика» — каркас p1-clt-delta, тип шага present.

table_matches_key   — сводная таблица согласована с оценками шага K1.
figure_two_panels   — панелей две, по метрике на панель; оси подписаны единицами метрик из плана.
ci_drawn            — у каждой панели и группы есть точка и интервал; границы содержат точку и не вырождены;
                      SVG-фигура содержит две панели, четыре интервала и четыре точки.
"""
# table_matches_key
assert int(table_rows) == 2 and len(summary_table) == 2, "table_matches_key: в сводной таблице не две метрики"
row0, row1 = summary_table.iloc[0], summary_table.iloc[1]
for i, row in enumerate((row0, row1)):
    assert row["метрика"] == metrics[i]["name"], f"table_matches_key: метрика строки {i} не из плана"
    assert row["единица"] == metrics[i]["unit"], f"table_matches_key: единица строки {i} не из плана"
assert row0["A"] == format_number(conv_a, "pct2") and row0["B"] == format_number(conv_b, "pct2"), \
    "table_matches_key: доли групп A/B не совпадают с оценкой"
assert row0["эффект"] == format_number(conv_effect, "pp2") and row0["эффект, отн."] == format_number(conv_rel, "pct1"), \
    "table_matches_key: эффект доли не совпадает с оценкой"
assert row0["ДИ"] == format_number((conv_ci_lo, conv_ci_hi), "ci:pp2"), "table_matches_key: ДИ доли не из оценки"
assert row0["p-value"] == format_number(conv_p, "p5"), "table_matches_key: p-value доли не из оценки"
assert row1["A"] == format_number(ratio_a, "f1") + " ₽" and row1["B"] == format_number(ratio_b, "f1") + " ₽", \
    "table_matches_key: оценки отношения не совпадают с оценкой"
assert row1["эффект"] == format_number(ratio_effect, "f1") + " ₽" and \
    row1["эффект, отн."] == format_number(ratio_rel, "pct2"), "table_matches_key: эффект отношения не из оценки"
assert row1["ДИ"] == format_number((ratio_ci_lo, ratio_ci_hi), "ci:f1") + " ₽", "table_matches_key: ДИ отношения не из оценки"
assert row1["p-value"] == format_number(ratio_p, "p3"), "table_matches_key: p-value отношения не из оценки"

# figure_two_panels
assert int(panels) == 2 and len(figure["panels"]) == 2, "figure_two_panels: панелей не две"
assert [p["title"] for p in figure["panels"]] == [metrics[0]["name"], metrics[1]["name"]], \
    "figure_two_panels: панели не по метрикам плана"
assert [p["unit"] for p in figure["panels"]] == [metrics[0]["unit"], metrics[1]["unit"]], \
    "figure_two_panels: ось панели не подписана единицей метрики из плана"
assert metrics[0]["unit"] != metrics[1]["unit"], "figure_two_panels: метрики не различаются единицей"
for p in figure["panels"]:
    assert [g["group"] for g in p["groups"]] == ["A", "B"], "figure_two_panels: на панели не две группы A/B"
assert len(chart_table) == 4, "figure_two_panels: в таблице для графика не четыре строки (метрика × группа)"
assert set(chart_table["группа"]) == {"A", "B"} and chart_table["метрика"].nunique() == 2, \
    "figure_two_panels: таблица для графика не покрывает две метрики и две группы"
assert chart_table["единица"].nunique() == 2, "figure_two_panels: у метрик не две разные единицы"

# ci_drawn
share_g = figure["panels"][0]["groups"]
ratio_g = figure["panels"][1]["groups"]
assert abs(share_g[0]["point"] - conv_a) < 1e-12 and abs(share_g[1]["point"] - conv_b) < 1e-12, \
    "ci_drawn: точки доли не совпадают с оценками групп"
assert abs(ratio_g[0]["point"] - ratio_a) < 1e-12 and abs(ratio_g[1]["point"] - ratio_b) < 1e-12, \
    "ci_drawn: точки отношения не совпадают с оценками групп"
for g, p_hat, n_group in ((share_g[0], conv_a, n_a), (share_g[1], conv_b, n_b)):
    assert g["lo"] < g["point"] < g["hi"], "ci_drawn: интервал доли не содержит точку или вырожден"
    half = z_alpha * math.sqrt(p_hat * (1.0 - p_hat) / n_group)
    assert abs((g["hi"] - g["lo"]) / 2.0 - half) < 1e-9 and abs(g["point"] - g["lo"] - half) < 1e-9, \
        "ci_drawn: границы интервала доли не p ± z·sqrt(p(1−p)/n)"
for g, r_hat, se_hat in ((ratio_g[0], ratio_a, se_ratio_a), (ratio_g[1], ratio_b, se_ratio_b)):
    assert g["lo"] < g["point"] < g["hi"], "ci_drawn: интервал отношения не содержит точку или вырожден"
    half = z_alpha * se_hat
    assert abs((g["hi"] - g["lo"]) / 2.0 - half) < 1e-9 and abs(g["point"] - g["lo"] - half) < 1e-9, \
        "ci_drawn: границы интервала отношения не r ± z·SE дельта-метода"
assert abs(ci_half_share - (conv_ci_hi - conv_ci_lo) / 2.0) < 1e-12, \
    "ci_drawn: полуширина интервала эффекта доли не из оценки"
assert abs(ci_half_ratio - (ratio_ci_hi - ratio_ci_lo) / 2.0) < 1e-12, \
    "ci_drawn: полуширина интервала эффекта отношения не из оценки"
assert abs(ci_half_share - z_alpha * conv_se) < 1e-12 and abs(ci_half_ratio - z_alpha * ratio_se) < 1e-12, \
    "ci_drawn: полуширина не z·SE эффекта"
assert figure_svg.count('<g class="panel">') == 2, "ci_drawn: в SVG-фигуре не две панели"
assert figure_svg.count('class="ci"') == 4, "ci_drawn: в SVG-фигуре не четыре интервала"
assert figure_svg.count('class="point"') == 4, "ci_drawn: в SVG-фигуре не четыре точки"
for p in figure["panels"]:
    assert f'ось: {p["unit"]}' in figure_svg, "ci_drawn: на панели SVG нет подписи оси единицей метрики"
    assert f'>{p["title"]}<' in figure_svg, "ci_drawn: у панели SVG нет заголовка"

print("K2: сводная таблица совпала с оценками K1; фигура 1 × 2 с осями-единицами; точки и интервалы нарисованы")
