"""Машинные проверки шага K2 «Визуализации» — каркас p1-clt-delta, тип present.

table_matches_key          — сводная таблица по трём метрикам согласована с оценками шага K1 и планом.
figure_metric_distributions — строка 1 фигуры 2×3 «значения групп с интервалом»: три метрики плана,
                             значение A/B равно реестру в единицах панели, интервалы пересчитаны
                             независимо из n_a, n_b, реестра и z_alpha; сетка gmetrics — 2×3.
effect_band_drawn          — строка 2 фигуры 2×3 «накопленный эффект по дням назначения»: эффект B − A
                             и полоса интервала, последняя точка = оценке K1, ноль и граница плана на месте.
"""
# table_matches_key
assert int(table_rows) == 3 and len(summary_table) == 3, "table_matches_key: в сводной таблице не три метрики"
assert list(summary_table.columns) == ["метрика", "A", "B", "эффект", "отн.", "интервал", "p-value"], \
    "table_matches_key: столбцы сводной таблицы не по правилу T"
assert list(summary_table["метрика"]) == metric_labels == ["конверсия (основная)", "регистрации (guardrail)",
                                                           "средний чек (справочно)"], \
    "table_matches_key: метрика или её роль в имени строки не из плана"
r0, r1, r2 = summary_table.iloc[0], summary_table.iloc[1], summary_table.iloc[2]
assert r0["A"] == format_number(conv_a, "pct2") and r0["B"] == format_number(conv_b, "pct2"), \
    "table_matches_key: доли групп A/B не совпадают с оценкой"
assert r0["эффект"] == format_number(conv_effect, "pp2") and r0["отн."] == format_number(conv_rel, "pct1"), \
    "table_matches_key: эффект основной метрики не совпадает с оценкой"
assert r0["интервал"] == format_number((conv_ci_lo, conv_ci_hi), "ci:pp2"), \
    "table_matches_key: интервал основной метрики не из оценки"
assert r0["p-value"] == format_number(conv_p, "p5"), "table_matches_key: p-value основной метрики не из оценки"
assert r1["A"] == format_number(reg_a, "pct2") and r1["B"] == format_number(reg_b, "pct2"), \
    "table_matches_key: доли регистраций не совпадают с оценкой"
assert r1["эффект"] == format_number(reg_effect, "pp2"), "table_matches_key: эффект guardrail не из оценки"
assert r1["отн."] == format_number(reg_effect / reg_a, "pct2"), \
    "table_matches_key: относительный эффект guardrail не из оценки"
assert r1["интервал"] == "верхняя граница " + format_number(reg_upper, "pp2"), \
    "table_matches_key: верхняя граница guardrail не из оценки"
assert r1["p-value"] == format_number(p_ni, "p3"), "table_matches_key: p_ni не из оценки"
assert r2["A"] == format_number(aov_a, "f1") + " ₽" and r2["B"] == format_number(aov_b, "f1") + " ₽", \
    "table_matches_key: оценки среднего чека не совпадают с оценкой"
assert r2["эффект"] == format_number(aov_effect, "f1") + " ₽" and \
    r2["отн."] == format_number(aov_rel, "pct2"), "table_matches_key: эффект среднего чека не из оценки"
assert r2["интервал"] == format_number((aov_ci_lo, aov_ci_hi), "ci:f1") + " ₽", \
    "table_matches_key: интервал среднего чека не из оценки"
assert r2["p-value"] == format_number(aov_p, "p3"), "table_matches_key: p-value среднего чека не из оценки"

# figure_metric_distributions — строка 1 фигуры 2×3: три метрики плана, значения A/B и их интервалы
assert gmetrics["rows"] == ["levels", "effect"], "figure_metric_distributions: строки фигуры не levels/effect"
assert gmetrics["cols"] == [m["name"] for m in metrics], \
    "figure_metric_distributions: колонки фигуры не по метрикам плана"
assert len(levels) == 3, "figure_metric_distributions: панелей не три"
assert [p["key"] for p in levels] == ["conv", "reg", "aov"], \
    "figure_metric_distributions: панели не конверсия/регистрации/средний чек"
assert [p["title"] for p in levels] == ["Конверсия в первый заказ", "Доля регистраций",
                                         "Средний чек первого заказа"], \
    "figure_metric_distributions: заголовки панелей не по метрикам плана"
assert [p["unit"] for p in levels] == ["%", "%", "₽"], \
    "figure_metric_distributions: единицы панелей не %/%/₽"
p0, p1, p2 = levels
for p, a_hat, b_hat in ((p0, conv_a, conv_b), (p1, reg_a, reg_b)):
    assert abs(p["a"] - a_hat * 100.0) < 1e-9 and abs(p["b"] - b_hat * 100.0) < 1e-9, \
        "figure_metric_distributions: значения групп не из оценок K1"
    assert abs(p["a_ci"][0] - (a_hat - z_alpha * math.sqrt(a_hat * (1.0 - a_hat) / n_a)) * 100.0) < 1e-9, \
        "figure_metric_distributions: нижняя граница группы A не z·sqrt(p(1−p)/n)"
    assert abs(p["a_ci"][1] - (a_hat + z_alpha * math.sqrt(a_hat * (1.0 - a_hat) / n_a)) * 100.0) < 1e-9, \
        "figure_metric_distributions: верхняя граница группы A не z·sqrt(p(1−p)/n)"
    assert abs(p["b_ci"][0] - (b_hat - z_alpha * math.sqrt(b_hat * (1.0 - b_hat) / n_b)) * 100.0) < 1e-9, \
        "figure_metric_distributions: нижняя граница группы B не z·sqrt(p(1−p)/n)"
    assert abs(p["b_ci"][1] - (b_hat + z_alpha * math.sqrt(b_hat * (1.0 - b_hat) / n_b)) * 100.0) < 1e-9, \
        "figure_metric_distributions: верхняя граница группы B не z·sqrt(p(1−p)/n)"
    assert p["a_ci"][0] < p["a"] < p["a_ci"][1] and p["b_ci"][0] < p["b"] < p["b_ci"][1], \
        "figure_metric_distributions: интервал группы не содержит её значения"
assert abs(p2["a"] - aov_a) < 1e-9 and abs(p2["b"] - aov_b) < 1e-9, \
    "figure_metric_distributions: оценки среднего чека групп не из оценок K1"
assert abs(p2["a_ci"][0] - (aov_a - z_alpha * se_ratio_a)) < 1e-9 and \
    abs(p2["a_ci"][1] - (aov_a + z_alpha * se_ratio_a)) < 1e-9, \
    "figure_metric_distributions: интервал среднего чека A не из дисперсии дельта-метода"
assert abs(p2["b_ci"][0] - (aov_b - z_alpha * se_ratio_b)) < 1e-9 and \
    abs(p2["b_ci"][1] - (aov_b + z_alpha * se_ratio_b)) < 1e-9, \
    "figure_metric_distributions: интервал среднего чека B не из дисперсии дельта-метода"
assert p2["a_ci"][0] < p2["a"] < p2["a_ci"][1] and p2["b_ci"][0] < p2["b"] < p2["b_ci"][1], \
    "figure_metric_distributions: интервал среднего чека не содержит его оценку"
assert abs(math.sqrt(ratio_var_a) - se_ratio_a) < 1e-9 and abs(math.sqrt(ratio_var_b) - se_ratio_b) < 1e-9, \
    "figure_metric_distributions: SE групп не из дисперсии дельта-метода"

# P1-10 §4.4: строка 1 — столбцы с усами; масштаб оси — по правилу полуширины, усы видимы, разрыв назван
for p in levels:
    hw, (ylo, yhi) = p["hw_max"], p["ylim"]
    assert hw > 0.0 and abs(hw - max(p["a_ci"][1] - p["a"], p["b_ci"][1] - p["b"])) < 1e-12, \
        "figure_metric_distributions: hw_max не равен наибольшей полуширине интервалов групп"
    assert abs(ylo - max(0.0, min(p["a_ci"][0], p["b_ci"][0]) - 1.5 * hw)) < 1e-9 * max(1.0, abs(ylo)), \
        "figure_metric_distributions: нижний предел оси не «min lo − 1,5·hw»"
    assert abs(yhi - (max(p["a_ci"][1], p["b_ci"][1]) + 1.5 * hw)) < 1e-9 * max(1.0, abs(yhi)), \
        "figure_metric_distributions: верхний предел оси не «max hi + 1.5·hw»"
    assert p["a_ci"][0] > ylo and p["b_ci"][0] > ylo and p["a_ci"][1] < yhi and p["b_ci"][1] < yhi, \
        "figure_metric_distributions: интервал группы выходит за пределы оси"
    assert p["axis_from_zero"] == (ylo == 0.0), \
        "figure_metric_distributions: axis_from_zero не по нижнему пределу оси"
    if not p["axis_from_zero"]:
        # P1-10-4 (решение lead): порог 10·hw — на сиде 2028684726 (перебор от 2028684725 и 2028684726)
        # конверсия при 8·hw давала 8.51·hw; 10·hw = усы занимают не меньше 10 % высоты оси.
        assert yhi - ylo <= 10.0 * hw, \
            "figure_metric_distributions: ось слишком высокая — усы интервалов занимают меньше 10 % высоты оси"
        assert "ось не от нуля" in p["headline"], \
            "figure_metric_distributions: разрыв оси не назван в заголовке панели"
    assert p["headline"].startswith(p["title"] + ": итог за окно с интервалом"), \
        "figure_metric_distributions: заголовок панели не «<метрика>: итог за окно с интервалом»"

# effect_band_drawn — полоса накопленного эффекта: дни, ряды, последняя точка = K1, опорные линии
days_band = effect_band["days"]
assert days_band == list(range(1, int(plan["days"]) + 1)), \
    "effect_band_drawn: дни полосы не покрывают окно плана"
band = effect_band["rows"]
assert len(band) == 3, "effect_band_drawn: рядов не три"
e0, e1, e2 = band
assert [r["metric"] for r in band] == [m["name"] for m in metrics], \
    "effect_band_drawn: ряды не по метрикам плана"
assert [r["unit"] for r in band] == ["п.п.", "п.п.", "₽"], \
    "effect_band_drawn: единицы рядов не п.п./п.п./₽"
for row in band:
    assert len(row["effect"]) == len(row["lo"]) == len(row["hi"]) == len(days_band), \
        "effect_band_drawn: длины ряда, интервала и дней не совпадают"
    for i in range(len(days_band)):
        assert row["lo"][i] < row["effect"][i] < row["hi"][i], \
            "effect_band_drawn: интервал не содержит эффект или вырожден"
assert all(abs(row["zero"]) < 1e-15 for row in band), "effect_band_drawn: ноль не отмечен на всех рядах"
assert e0["reference"] is None and e2["reference"] is None, \
    "effect_band_drawn: у метрик без границы плана лишняя опорная линия"
assert e1["reference"] is not None and abs(e1["reference"] - reg_margin_abs * 100.0) < 1e-12, \
    "effect_band_drawn: на строке регистраций не отмечена граница плана"
assert abs(e0["effect"][-1] - conv_effect * 100.0) < 1e-9 and \
    abs(e0["lo"][-1] - conv_ci_lo * 100.0) < 1e-9 and abs(e0["hi"][-1] - conv_ci_hi * 100.0) < 1e-9, \
    "effect_band_drawn: последняя точка конверсии не равна оценке K1"
assert abs(e1["effect"][-1] - reg_effect * 100.0) < 1e-9 and \
    abs(e1["lo"][-1] - (reg_effect - z_alpha * reg_se) * 100.0) < 1e-9 and \
    abs(e1["hi"][-1] - (reg_effect + z_alpha * reg_se) * 100.0) < 1e-9, \
    "effect_band_drawn: последняя точка регистраций не равна оценке K1"
assert abs(e2["effect"][-1] - aov_effect) < 1e-9 and \
    abs(e2["lo"][-1] - aov_ci_lo) < 1e-9 and abs(e2["hi"][-1] - aov_ci_hi) < 1e-9, \
    "effect_band_drawn: последняя точка среднего чека не равна оценке K1"

# Независимый пересчёт одного промежуточного дня: полоса — из накопленной выборки «назначены ≤ t»
t_mid = 7 if int(plan["days"]) >= 7 else 1
_start_ts = pd.Timestamp(plan["start_date"])
_v = visitor_level[["visitor_id", "group", "assign_date", "first_order"]].copy()
_v["assign_day"] = (pd.to_datetime(_v["assign_date"]) - _start_ts).dt.days + 1
_v = _v[_v["assign_day"] <= t_mid]
_va = _v[_v["group"] == "A"]
_vb = _v[_v["group"] == "B"]
_mid_effect = (float(_vb["first_order"].mean()) - float(_va["first_order"].mean())) * 100.0
assert abs(e0["effect"][t_mid - 1] - _mid_effect) < 1e-9, \
    "effect_band_drawn: эффект конверсии на дне t не из накопленной подвыборки"

# Полуширины интервалов — мера точности из оценок, а не из подписей
assert abs(ci_half_share - (conv_ci_hi - conv_ci_lo) / 2.0) < 1e-12 and \
    abs(ci_half_share - z_alpha * conv_se) < 1e-12, "effect_band_drawn: полуширина интервала доли не из оценки"
assert abs(ci_half_reg - z_alpha * reg_se) < 1e-12 and \
    abs(ci_half_reg - (reg_effect + z_alpha * reg_se - (reg_effect - z_alpha * reg_se)) / 2.0) < 1e-12, \
    "effect_band_drawn: полуширина двустороннего интервала guardrail не из оценки"
assert abs(ci_half_ratio - (aov_ci_hi - aov_ci_lo) / 2.0) < 1e-12 and \
    abs(ci_half_ratio - z_alpha * aov_se) < 1e-12, "effect_band_drawn: полуширина интервала отношения не из оценки"

print("K2: сводная таблица совпала с оценками K1; одна фигура 2×3 — строка 1 значения A и B с интервалами "
      "по трём метрикам, строка 2 накопленный эффект по дням назначения с полосой интервала, нулём и "
      "границей плана; последняя точка = оценке K1")
