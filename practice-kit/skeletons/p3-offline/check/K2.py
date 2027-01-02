"""Машинные проверки шага K2 «Сводка и фигура для владельца» — каркас p3-offline, тип present.

table_matches_key       — сводная таблица: три строки, значения — из опубликованных чисел, полуширины — из интервалов.
cumulative_consistent   — накопленные таблицы покрывают все дни входа; последняя точка совпадает с K1; счётчики
                          пользователей растут; числа дней — из колонок таблиц.
figure_metric_distributions — фигура из двух строк по трём метрикам: строки «значения групп с интервалом» и «накопленный эффект», столбцы —
                          основная, вторичная и контрольная метрики; усы и полосы — из массивов; опорные линии —
                          порог окупаемости и граница плана (у вторичной метрики нет); разрыв оси — только когда ось
                          не от нуля.
"""
import math

KEY = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
OBS = KEY["observed"]

# table_matches_key
assert table_rows == len(summary_table) == 3, "table_matches_key: в сводной таблице не три метрики"
assert list(summary_table["метрика"]) == [f"{roles['primary']} (основная)", f"{roles['guard']} (контрольная)",
                                          f"{roles['secondary']} (вторичная)"], "table_matches_key: метрики не в порядке ролей"
assert summary_table.loc[0, "A"] == format_number(p_a, "pct2") and summary_table.loc[0, "B"] == format_number(p_b, "pct2"), \
    "table_matches_key: значения групп не из оценок K1"
assert summary_table.loc[0, "интервал"] == format_number((ci_low, ci_high), "ci:pp2"), "table_matches_key: интервал не из K1"
assert summary_table.loc[1, "вердикт"] == ("вред есть" if p_guard_one_sided < alpha else "вред не доказан") + "; неухудшение " + ni_verdict, \
    "table_matches_key: вердикт контрольной метрики не из p-value и proven"
assert summary_table.loc[0, "вердикт"] == ("эффект есть: " if p_primary < alpha else "эффект не доказан: ") \
       + _interval_verdict(ci_low, ci_high) + "; окупаемость: " + payback_phrase, \
    "table_matches_key: вердикт основной метрики не из p-value, интервала и фразы окупаемости"
assert abs(ci_half_conv - (ci_high - ci_low) / 2.0) < 1e-12 and abs(ci_half_conv - OBS["se_primary"] * z_alpha) < 1e-9, \
    "table_matches_key: полуширина конверсии не z·SE"
assert abs(ci_half_guard - z_alpha * math.sqrt(guard_a * (1.0 - guard_a) / n_a + guard_b * (1.0 - guard_b) / n_b)) < 1e-15, \
    "table_matches_key: полуширина контрольной метрики не z·SE по долям групп"
assert abs(ci_half_aov - (aov_ci[1] - aov_ci[0]) / 2.0) < 1e-9, "table_matches_key: полуширина среднего чека не из интервала"

# cumulative_consistent
assert days == list(range(1, int(plan["days"]) + 1)), "cumulative_consistent: дни входа не покрывают окно плана"
for key, table in cumulative_tables.items():
    assert list(table["день"]) == days and table["A"].is_monotonic_increasing and table["B"].is_monotonic_increasing, \
        f"cumulative_consistent: накопленная таблица {key} не по дням или счётчики не растут"
    assert table["низ"].le(table["эффект"]).all() and table["эффект"].le(table["верх"]).all(), \
        f"cumulative_consistent: в {key} эффект вне интервала"
last = cumulative_tables["order"].iloc[-1]
assert abs(last["эффект"] - effect_primary) < 1e-12 and abs(last["низ"] - ci_low) < 1e-12 and abs(last["верх"] - ci_high) < 1e-12, \
    "cumulative_consistent: последняя точка накопленной конверсии не совпадает с K1"
last_rev = cumulative_tables["revenue"].iloc[-1]
assert int(last_rev["A"]) == len(buyers_a) and int(last_rev["B"]) == len(buyers_b), \
    "cumulative_consistent: последняя точка накопленного среднего чека — не все покупатели K1"
assert abs(last_rev["эффект"] - aov_effect) < 1e-9 and abs(last_rev["низ"] - aov_ci[0]) < 1e-6, \
    "cumulative_consistent: последняя точка накопленного среднего чека не совпадает с K1"
last_g = cumulative_tables["payment_error"].iloc[-1]
assert abs(last_g["эффект"] - effect_guard) < 1e-12, "cumulative_consistent: последняя точка контрольной метрики не совпадает с K1"
assert days_positive == int((cumulative_tables["order"]["эффект"] > 0.0).sum()), \
    "cumulative_consistent: число дней с положительным эффектом не из таблицы"
assert days_payback == int((cumulative_tables["order"]["низ"] >= breakeven).sum()), \
    "cumulative_consistent: число дней с доказанной окупаемостью не из таблицы"
assert len(tick_labels) == len(days) and tick_labels[0] == start_ts.strftime("%d.%m"), "cumulative_consistent: подписи дат не из плана"

# figure_metric_distributions
assert gmetrics == {"rows": ["levels", "effect"], "cols": [roles["primary"], roles["secondary"], roles["guard"]]}, \
    "figure_metric_distributions: распределение метрик по строкам и столбцам не 2×3"
assert [p["key"] for p in levels] == ["order", "revenue", "payment_error"] and [r["metric"] for r in effect_band["rows"]] == \
    [roles["primary"], roles["secondary"], roles["guard"]], "figure_metric_distributions: порядок панелей не основной/вторичная/контрольная"
assert [r["reference"] for r in effect_band["rows"]] == [breakeven * 100.0, None, ni_margin * 100.0], \
    "figure_metric_distributions: опорные линии не порог окупаемости и граница плана"
assert [r["verdict"] for r in effect_band["rows"]] == ["окупаемость: " + payback_ok, _interval_verdict(aov_ci[0], aov_ci[1]), _harm_verdict()], \
    "figure_metric_distributions: заголовки-выводы нижней строки не из вердиктов K1"
axes_shape = fig.axes[0].get_gridspec().get_geometry()[:2]
assert axes_shape == (2, 3), f"figure_metric_distributions: сетка фигуры {axes_shape}, а не (2, 3)"
for j, panel in enumerate(levels):
    ax = axes[0, j]
    bars = [p for p in ax.patches]
    assert len(bars) == 2 and abs(bars[0].get_width() - 0.55) < 1e-12, "figure_metric_distributions: строка 1 — не два столбца A и B"
    assert abs(bars[0].get_y() + bars[0].get_height() - panel["a"]) < 1e-9, "figure_metric_distributions: верх столбца A не значение A"
    assert panel["ylim"][0] < min(panel["a_ci"][0], panel["b_ci"][0]), "figure_metric_distributions: усы обрезаны осью"
    break_marks = [l for l in ax.lines if l.get_gid() == "axis-break"]
    assert len(break_marks) == (0 if panel["axis_from_zero"] else 2), \
        "figure_metric_distributions: разрыв оси стоит не только когда ось не от нуля"
    assert ("ось не от нуля" in ax.get_title()) == (not panel["axis_from_zero"]), \
        "figure_metric_distributions: заголовок панели не называет разрыв оси"
    assert ax.get_ylabel() == panel["title"] + ", " + panel["unit"] and ax.get_xticklabels()[0].get_text() == "A", \
        "figure_metric_distributions: подписи осей и групп не из метрик"
for j, row in enumerate(effect_band["rows"]):
    ax = axes[1, j]
    fills = [c for c in ax.collections if hasattr(c, "get_paths")]
    assert len(fills) >= 1, "figure_metric_distributions: нет полосы интервала"
    line = [l for l in ax.lines if len(l.get_xdata()) == len(days) and l.get_label() == "эффект B − A"]
    assert len(line) == 1 and np.allclose(line[0].get_ydata(), np.asarray(row["effect"]) * row["scale"]), \
        "figure_metric_distributions: линия эффекта не из накопленной таблицы"
    hlines = [l for l in ax.lines if len(l.get_xdata()) == 2 and l.get_ydata()[0] == l.get_ydata()[1]]
    expected_refs = [0.0] + ([row["reference"]] if row["reference"] is not None else [])
    assert sorted(float(l.get_ydata()[0]) for l in hlines) == sorted(expected_refs), \
        "figure_metric_distributions: опорные линии — не ноль и линия плана"
    assert row["scale"] * min(row["lo"]) >= ax.get_ylim()[0] and row["scale"] * max(row["hi"]) <= ax.get_ylim()[1], \
        "figure_metric_distributions: полоса интервала обрезана осью"
    assert ax.get_xlabel() == f"День входа в окне (1–{int(plan['days'])})", "figure_metric_distributions: подпись оси дней не из плана"
assert [l.get_label() for l in fig.legends[0].get_lines()] == ["эффект B − A", "ноль", "опорная линия плана"], \
    "figure_metric_distributions: легенда не называет элементы"

print("K2: сводная таблица по трём метрикам из чисел K1, накопленные эффекты по дням входа сходятся с итоговыми оценками, "
      "фигура 2×3 — значения групп с интервалами и накопленные эффекты с полосой, нулём и опорной линией плана")
