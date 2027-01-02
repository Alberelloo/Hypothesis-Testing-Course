"""Машинные проверки шага K2 «Сводка и фигура для владельца» — каркас p2-checkout, тип present.

table_matches_key           — сводная таблица по трём метрикам согласована с оценками K1 и планом; вердикты —
                              строки, вычисленные из чисел.
figure_metric_distributions — строка 1 фигуры 2×2 «значения групп с интервалом»: основная и контрольная метрики,
                              значения A/B равны оценкам в единицах панели, интервалы пересчитаны независимо из
                              n_a, n_b и z_alpha; масштаб оси — по правилу полуширины; сетка 2×2.
effect_band_drawn           — строка 2 фигуры «накопленный эффект по дням назначения»: эффект B − A и полоса
                              интервала по обеим метрикам, последняя точка = оценке K1, ноль и граница плана на месте.
"""
KEY = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))

# table_matches_key
assert int(table_rows) == 3 and len(summary_table) == 3, "table_matches_key: в сводной таблице не три метрики"
assert list(summary_table.columns) == ["метрика", "A", "B", "эффект B − A", "интервал", "p-value", "вердикт"], \
    "table_matches_key: столбцы сводной таблицы не по правилу"
assert list(summary_table["метрика"]) == [f"{plan['metric_primary']} (основная)", f"{plan['metric_guard']} (контрольная)",
                                          f"{plan['metric_secondary']} (вторичная)"], \
    "table_matches_key: имена метрик не из плана с их ролью"
r0, r1, r2 = summary_table.iloc[0], summary_table.iloc[1], summary_table.iloc[2]
assert r0["A"] == format_number(p_a, "pct2") and r0["B"] == format_number(p_b, "pct2") and \
    r0["эффект B − A"] == format_number(effect_primary, "pp3"), "table_matches_key: основная метрика не из оценок K1"
assert r0["интервал"] == format_number((ci_primary_lo, ci_primary_hi), "ci:pp3") and \
    r0["p-value"] == format_number(p_primary, "p3"), "table_matches_key: интервал или p-value основной не из оценки"
assert r0["вердикт"] == ("эффект есть: " if p_primary < alpha else "эффект не доказан: ") + \
    _interval_verdict(ci_primary_lo, ci_primary_hi), "table_matches_key: вердикт основной не вычислен из чисел"
assert r1["A"] == format_number(guard_a, "pct2") and r1["B"] == format_number(guard_b, "pct2") and \
    r1["эффект B − A"] == format_number(effect_guard, "pp2"), "table_matches_key: контрольная метрика не из оценок K1"
assert r1["интервал"] == "верхняя граница " + format_number(ni_upper, "pp3") + " при границе плана " + \
    format_number(ni_margin, "pp3"), "table_matches_key: столбец интервала контрольной не называет границу плана"
assert r1["p-value"] == format_number(p_guard_one_sided, "p3") and r1["вердикт"] == _harm_verdict(), \
    "table_matches_key: p-value или вердикт контрольной не из оценок"
assert r1["вердикт"].startswith("вред есть" if p_guard_one_sided < alpha else "вред не доказан") and \
    r1["вердикт"].endswith(ni_verdict), "table_matches_key: вердикт контрольной не согласован с числами"
assert r2["A"] == format_number(aov_a, "f1") + " ₽" and r2["B"] == format_number(aov_b, "f1") + " ₽" and \
    r2["эффект B − A"] == format_number(effect_secondary, "f1") + " ₽", "table_matches_key: средний чек не из оценок K1"
assert r2["интервал"] == format_number(ci_secondary, "ci:f1") + " ₽" and \
    r2["p-value"] == format_number(p_secondary_holm, "p3"), \
    "table_matches_key: интервал или p-value (с поправкой) вторичной не из оценки"
assert r2["вердикт"] == _interval_verdict(ci_secondary[0], ci_secondary[1]), \
    "table_matches_key: вердикт вторичной не вычислен из чисел"

# figure_metric_distributions — строка 1 фигуры 2×2: две метрики решения, значения A/B и их интервалы
assert gmetrics["rows"] == ["levels", "effect"] and \
    gmetrics["cols"] == [plan["metric_primary"], plan["metric_guard"]], \
    "figure_metric_distributions: сетка фигуры не levels/effect по основной и контрольной"
assert len(levels) == 2 and [p["key"] for p in levels] == ["conv", "guard"], \
    "figure_metric_distributions: панелей не две — конверсия/ошибки оплаты"
assert [p["title"] for p in levels] == [plan["metric_primary"], plan["metric_guard"]] and \
    [p["unit"] for p in levels] == ["%", "%"], "figure_metric_distributions: заголовки или единицы панелей не из плана"
p0, p1 = levels
for p, a_hat, b_hat in ((p0, p_a, p_b), (p1, guard_a, guard_b)):
    assert abs(p["a"] - a_hat * 100.0) < 1e-9 and abs(p["b"] - b_hat * 100.0) < 1e-9, \
        "figure_metric_distributions: значения групп не из оценок K1"
    for suffix, grp_hat, grp_n in (("a", a_hat, n_a), ("b", b_hat, n_b)):
        half = z_alpha * math.sqrt(grp_hat * (1.0 - grp_hat) / grp_n) * 100.0
        assert abs(p[suffix + "_ci"][0] - (grp_hat * 100.0 - half)) < 1e-9 and \
            abs(p[suffix + "_ci"][1] - (grp_hat * 100.0 + half)) < 1e-9, \
            "figure_metric_distributions: интервал группы не z·sqrt(p(1−p)/n)"
        assert p[suffix + "_ci"][0] < p[suffix] < p[suffix + "_ci"][1], \
            "figure_metric_distributions: интервал группы не содержит её значения"
for p in levels:
    hw, (ylo, yhi) = p["hw_max"], p["ylim"]
    assert hw > 0.0 and abs(hw - max(p["a_ci"][1] - p["a"], p["b_ci"][1] - p["b"])) < 1e-12, \
        "figure_metric_distributions: hw_max не наибольшая полуширина интервалов групп"
    assert abs(ylo - max(0.0, min(p["a_ci"][0], p["b_ci"][0]) - 1.5 * hw)) < 1e-9 * max(1.0, abs(ylo)) and \
        abs(yhi - (max(p["a_ci"][1], p["b_ci"][1]) + 1.5 * hw)) < 1e-9 * max(1.0, abs(yhi)), \
        "figure_metric_distributions: пределы оси не «min lo − 1,5·hw» / «max hi + 1,5·hw»"
    assert p["a_ci"][0] > ylo and p["b_ci"][0] > ylo and p["a_ci"][1] < yhi and p["b_ci"][1] < yhi, \
        "figure_metric_distributions: интервал группы выходит за пределы оси"
    assert p["axis_from_zero"] == (ylo == 0.0), "figure_metric_distributions: axis_from_zero не по нижнему пределу оси"
    if not p["axis_from_zero"]:
        assert yhi - ylo <= 10.0 * hw, \
            "figure_metric_distributions: ось слишком высокая — усы интервалов занимают меньше 10 % высоты оси"
        assert "ось не от нуля" in p["headline"], \
            "figure_metric_distributions: разрыв оси не назван в заголовке панели"
    assert p["headline"].startswith(p["title"] + ": итог за окно с интервалом"), \
        "figure_metric_distributions: заголовок панели не «<метрика>: итог за окно с интервалом»"

# effect_band_drawn — полоса накопленного эффекта: дни, ряды, последняя точка = K1, опорные линии
days_band = effect_band["days"]
assert days_band == list(range(1, int(plan["days"]) + 1)), "effect_band_drawn: дни полосы не покрывают окно плана"
band = effect_band["rows"]
assert len(band) == 2 and [r["metric"] for r in band] == [plan["metric_primary"], plan["metric_guard"]] and \
    [r["unit"] for r in band] == ["п.п.", "п.п."], "effect_band_drawn: ряды не по основной и контрольной метрикам плана"
for row in band:
    assert len(row["effect"]) == len(row["lo"]) == len(row["hi"]) == len(days_band), \
        "effect_band_drawn: длины ряда, интервала и дней не совпадают"
    assert all(row["lo"][i] < row["effect"][i] < row["hi"][i] for i in range(len(days_band))), \
        "effect_band_drawn: интервал не содержит эффект или вырожден"
    assert abs(row["zero"]) < 1e-15, "effect_band_drawn: ноль не отмечен"
e0, e1 = band
assert e0["reference"] is None, "effect_band_drawn: у основной метрики лишняя опорная линия"
assert e1["reference"] is not None and abs(e1["reference"] - ni_margin * 100.0) < 1e-12, \
    "effect_band_drawn: на ряду контрольной метрики не отмечена граница плана"
assert abs(e0["effect"][-1] - effect_primary * 100.0) < 1e-9 and abs(e0["lo"][-1] - ci_primary_lo * 100.0) < 1e-9 and \
    abs(e0["hi"][-1] - ci_primary_hi * 100.0) < 1e-9, \
    "effect_band_drawn: последняя точка основной не равна оценке K1"
assert abs(e1["effect"][-1] - effect_guard * 100.0) < 1e-9 and e1["hi"][-1] > e1["reference"], \
    "effect_band_drawn: последняя точка контрольной не равна сдвигу K1 или верх полосы не выше границы"
assert e0["effect"] == list(daily["эффект, п.п."]) and e1["effect"] == list(daily_tables["payment_error"]["эффект, п.п."]), \
    "effect_band_drawn: ряды не из таблиц накопленного эффекта K1"
assert abs(ci_half_conv - (ci_primary_hi - ci_primary_lo) / 2.0) < 1e-12 and \
    abs(ci_half_conv - z_alpha * se_primary) < 1e-12, "effect_band_drawn: полуширина интервала основной не из оценки"
assert abs(ci_half_guard - (ni_upper - effect_guard)) < 1e-12 and abs(ci_half_guard - z_one * ni["se"]) < 1e-12, \
    "effect_band_drawn: полуширина одностороннего интервала контрольной не из оценки"
assert abs(ci_half_aov - (ci_secondary[1] - ci_secondary[0]) / 2.0) < 1e-12 and \
    abs(ci_half_aov - z_alpha * se_secondary) < 1e-12, "effect_band_drawn: полуширина интервала среднего чека не из оценки"

print("K2: сводная таблица совпала с оценками K1 и вердикты вычислены из чисел; одна фигура 2×2 — строка 1 "
      "значения A и B с интервалами по основной и контрольной, строка 2 накопленный эффект по дням назначения "
      "с полосой интервала, нулём и границей плана; последняя точка = оценке K1")
