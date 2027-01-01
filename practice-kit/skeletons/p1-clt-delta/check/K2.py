"""Машинные проверки шага K2 «Визуализации» — каркас p1-clt-delta, тип present.

table_matches_key          — сводная таблица по трём метрикам согласована с оценками шага K1 и планом.
figure_metric_distributions — «Метрики в группах»: три панели по метрикам плана; доли — значения групп с
                             усами интервала, средний чек — ECDF выручки первых заказов и средние групп.
effect_band_drawn          — «Накопленный эффект по дням»: эффект B − A и полоса 95 % ДИ по дням
                             назначения, последняя точка = оценке K1, ноль и граница плана на месте.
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

# figure_metric_distributions — данные фигуры «Метрики в группах»: три метрики плана, доли и ECDF
gmetrics = dists["metrics"]
assert len(gmetrics) == 3, "figure_metric_distributions: панелей не три"
assert [p["metric"] for p in gmetrics] == [m["name"] for m in metrics], \
    "figure_metric_distributions: панели не по метрикам плана"
assert [p["kind"] for p in gmetrics] == ["share", "share", "ecdf"], \
    "figure_metric_distributions: вид панели не доля/доля/ECDF"
assert [p["unit"] for p in gmetrics] == ["%", "%", "₽"], \
    "figure_metric_distributions: единицы панелей не %/%/₽"
p0, p1, p2 = gmetrics
for p, a_hat, b_hat in ((p0, conv_a, conv_b), (p1, reg_a, reg_b)):
    assert abs(p["a"] - a_hat * 100.0) < 1e-9 and abs(p["b"] - b_hat * 100.0) < 1e-9, \
        "figure_metric_distributions: столбцы групп не из оценок K1"
    assert abs(p["a_lo"] - (a_hat - z_alpha * math.sqrt(a_hat * (1.0 - a_hat) / n_a)) * 100.0) < 1e-9, \
        "figure_metric_distributions: нижний ус группы A не z·sqrt(p(1−p)/n)"
    assert abs(p["a_hi"] - (a_hat + z_alpha * math.sqrt(a_hat * (1.0 - a_hat) / n_a)) * 100.0) < 1e-9, \
        "figure_metric_distributions: верхний ус группы A не z·sqrt(p(1−p)/n)"
    assert abs(p["b_lo"] - (b_hat - z_alpha * math.sqrt(b_hat * (1.0 - b_hat) / n_b)) * 100.0) < 1e-9, \
        "figure_metric_distributions: нижний ус группы B не z·sqrt(p(1−p)/n)"
    assert abs(p["b_hi"] - (b_hat + z_alpha * math.sqrt(b_hat * (1.0 - b_hat) / n_b)) * 100.0) < 1e-9, \
        "figure_metric_distributions: верхний ус группы B не z·sqrt(p(1−p)/n)"
    assert p["a_lo"] < p["a"] < p["a_hi"] and p["b_lo"] < p["b"] < p["b_hi"], \
        "figure_metric_distributions: интервал группы не содержит её значения"
assert abs(p2["a"] - aov_a) < 1e-9 and abs(p2["b"] - aov_b) < 1e-9, \
    "figure_metric_distributions: средние чека групп не из оценок K1"
assert abs(p2["a_lo"] - (aov_a - z_alpha * math.sqrt(ratio_var_a))) < 1e-9 and \
    abs(p2["a_hi"] - (aov_a + z_alpha * math.sqrt(ratio_var_a))) < 1e-9, \
    "figure_metric_distributions: интервал среднего чека A не из дисперсии дельта-метода"
assert abs(p2["b_lo"] - (aov_b - z_alpha * math.sqrt(ratio_var_b))) < 1e-9 and \
    abs(p2["b_hi"] - (aov_b + z_alpha * math.sqrt(ratio_var_b))) < 1e-9, \
    "figure_metric_distributions: интервал среднего чека B не из дисперсии дельта-метода"
assert len(p2["values_a"]) == x_a and len(p2["values_b"]) == x_b, \
    "figure_metric_distributions: ECDF не по выручке первых заказов групп"
assert np.array_equal(np.sort(np.asarray(p2["values_a"], dtype=float)), np.sort(rev_first_a)), \
    "figure_metric_distributions: ECDF группы A не по выручке первых заказов"
assert np.array_equal(np.sort(np.asarray(p2["values_b"], dtype=float)), np.sort(rev_first_b)), \
    "figure_metric_distributions: ECDF группы B не по выручке первых заказов"
assert abs(float(np.mean(p2["values_a"])) - aov_a) < 1e-9 and \
    abs(float(np.mean(p2["values_b"])) - aov_b) < 1e-9, \
    "figure_metric_distributions: среднее группы не равно среднему чеку K1"

# Заголовок-вывод следует интервалу эффекта (границы K1), а не знаку разницы точек групп
for p, lo, hi in ((p0, conv_ci_lo, conv_ci_hi),
                  (p1, reg_effect - ci_half_reg, reg_effect + ci_half_reg),
                  (p2, aov_ci_lo, aov_ci_hi)):
    if lo > 0.0:
        exp = "интервал выше нуля"
    elif hi < 0.0:
        exp = "интервал ниже нуля"
    else:
        exp = "интервал накрывает ноль"
    assert abs(p["effect_lo"] - lo) < 1e-12 and abs(p["effect_hi"] - hi) < 1e-12, \
        "figure_metric_distributions: границы эффекта заголовка не из оценок K1"
    assert p["verdict"] == exp, "figure_metric_distributions: заголовок-вывод не следует интервалу эффекта"
    assert p["headline"] == p["title"] + ": " + exp, \
        "figure_metric_distributions: headline не собран из метрики и вывода по интервалу"
assert all(("B выше A" not in p["headline"]) and ("A выше B" not in p["headline"]) for p in gmetrics), \
    "figure_metric_distributions: заголовок-вывод всё ещё по знаку разницы точек, а не по интервалу"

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

print("K2: сводная таблица совпала с оценками K1; метрики в группах — доли с усами и ECDF среднего чека; "
      "накопленный эффект по дням с полосой интервала, нулём и границей плана; последняя точка = оценке K1")
