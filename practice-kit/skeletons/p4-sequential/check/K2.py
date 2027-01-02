"""Машинные проверки шага K2 «Отчёт владельцу» — каркас p4-sequential, тип present.

table_from_numbers     — сводная таблица по двум метрикам и решению собрана из опубликованных чисел K1.
cohorts_consistent     — когорты недель входа покрывают всех пользователей; минимум, максимум, максимум p-value —
                         из таблицы; неоднородность — Q Кокрана и p-value по формулам (эталоны 3,84 → 0,05);
                         вердикт — по уровню значимости плана.
figure_trajectory_boundary — фигура 1 × 2: слева оси «доля данных» и «статистика», траектория в окне из таблицы,
                         граница плана — пунктир из массива на днях взглядов, порог фиксированного теста — горизонталь,
                         точка остановки с gid и из чисел, печать допущения; справа четыре интервала из чисел K1,
                         опорные линии ноль, MDE и весь лог; легенда снаружи называет элементы.
"""
# table_from_numbers
assert len(plot_table) == 3 and plot_table.loc[0, "A"] == format_number(p_a_stop, "pct2") and plot_table.loc[0, "B"] == format_number(p_b_stop, "pct2"), \
    "table_from_numbers: значения групп не из K1"
assert plot_table.loc[0, "интервал в день остановки"] == f"повторный 95% [{format_number(ci_repeat_stop_lo, 'f4')}; {format_number(ci_repeat_stop_hi, 'f4')}]", \
    "table_from_numbers: интервал основной метрики не из K1"
assert plot_table.loc[1, "интервал в день остановки"] == f"верхняя граница {format_number(ni_upper_stop, 'f4')} против {format_number(ni_margin, 'pp3')}", \
    "table_from_numbers: интервал контрольной метрики не из K1"
assert plot_table.loc[2, "эффект B − A"] == decision and plot_table.loc[2, "тест"] == stop_verdict, "table_from_numbers: решение не из K1"

# cohorts_consistent
assert list(cohorts["неделя входа"]) == sorted(users["week"].unique().tolist()) and int(cohorts["A"].sum() + cohorts["B"].sum()) == n_users, \
    "cohorts_consistent: когорты не покрывают всех пользователей"
assert abs(effect_week_min - float(cohorts["эффект"].min())) < 1e-12 and abs(effect_week_max - float(cohorts["эффект"].max())) < 1e-12 \
    and abs(week_p_max - float(cohorts["p"].max())) < 1e-12, "cohorts_consistent: минимум, максимум или p-value не из таблицы"
w_check = 1.0 / cohorts["se"] ** 2
theta_check = float((w_check * cohorts["эффект"]).sum() / w_check.sum())
assert abs(heterogeneity_q - float((w_check * (cohorts["эффект"] - theta_check) ** 2).sum())) < 1e-12 \
    and 0.0 <= heterogeneity_p <= 1.0 and abs(heterogeneity_p - chi2_sf(heterogeneity_q, len(cohorts) - 1)) < 1e-12 \
    and abs(chi2_sf(3.84, 1) - 0.05) < 1e-3 and abs(chi2_sf(7.81, 3) - 0.05) < 1e-3, \
    "cohorts_consistent: Q Кокрана или p-value не по формулам"
assert cohorts_verdict == ("разброс по когортам в пределах шума" if heterogeneity_p >= alpha
                           else "разброс по когортам больше шума — смотреть состав и сезонность"), "cohorts_consistent: вердикт не по порогу"

# figure_trajectory_boundary
assert figure_panels == 2 and fig.axes[0].get_gridspec().get_geometry()[:2] == (1, 2), "figure_trajectory_boundary: сетка не 1 × 2"
ax = fig.axes[0]
assert ax.get_xlabel().startswith("доля данных") and ax.get_ylabel().startswith("статистика"), \
    "figure_trajectory_boundary: оси не «доля данных» и «статистика»"
by_label = {line.get_label(): line for line in ax.get_lines()}
assert {"статистика плана (данные)", "за окном — не для решения", "граница остановки плана", "порог фиксированного теста", "день остановки"} <= set(by_label), \
    f"figure_trajectory_boundary: нет обязательных элементов {sorted(by_label)}"
share_expected = traj["n"].to_numpy() / float(n_max)
in_win_expected = np.arange(days_total) < days_window
assert np.allclose(by_label["статистика плана (данные)"].get_xdata(), share_expected[in_win_expected]) \
    and np.allclose(by_label["статистика плана (данные)"].get_ydata(), traj["z"].to_numpy()[in_win_expected]), \
    "figure_trajectory_boundary: траектория в окне не из таблицы"
assert by_label["статистика плана (данные)"].get_linestyle() == "-" and by_label["граница остановки плана"].get_linestyle() == "--", \
    "figure_trajectory_boundary: траектория не сплошная или граница не пунктир"
assert np.allclose(by_label["граница остановки плана"].get_xdata(), share_expected[look_days - 1]) \
    and np.allclose(by_label["граница остановки плана"].get_ydata(), boundaries), "figure_trajectory_boundary: граница не из массива на днях взглядов"
assert np.allclose(by_label["порог фиксированного теста"].get_ydata(), [z_fixed, z_fixed]), "figure_trajectory_boundary: порог фиксированного теста не z_fixed"
stop_line = by_label["день остановки"]
assert stop_line.get_gid() == "stop-point" and np.allclose(stop_line.get_xdata(), [share_expected[stop_day - 1]]) \
    and np.allclose(stop_line.get_ydata(), [traj["z"].iloc[stop_day - 1]]), "figure_trajectory_boundary: точка остановки не из чисел"
stamps = [t for t in ax.texts if t.get_gid() == "stamp-assumption"]
assert len(stamps) == 1 and stamps[0].get_text().startswith("Свойство модели, не константа"), "figure_trajectory_boundary: нет печати допущения"
assert ax.get_title(loc="left").startswith("Траектория против границы"), "figure_trajectory_boundary: заголовок-вывод не тот"
ax2 = fig.axes[1]
right_labels = [line.get_label() for line in ax2.get_lines()]
expected_rows = [("день остановки: наивный 95%", ci_naive_stop_lo, ci_naive_stop_hi), ("день остановки: повторный 95%", ci_repeat_stop_lo, ci_repeat_stop_hi),
                 ("день остановки: всегда-валидный 95%", ci_cs_stop_lo, ci_cs_stop_hi), ("конец окна: повторный 95%", ci_at_nmax_lo, ci_at_nmax_hi)]
for label, lo, hi in expected_rows:
    line = next(l for l in ax2.get_lines() if l.get_label() == label)
    assert np.allclose(line.get_xdata(), [lo, hi]), f"figure_trajectory_boundary: интервал «{label}» не из чисел K1"
assert ax2.get_xlabel().startswith("эффект B − A") and ax2.get_title(loc="left").startswith("Интервал, не p"), \
    "figure_trajectory_boundary: правая панель не «эффект» и не «интервал, не p»"
ref_lines = {line.get_label(): float(line.get_xdata()[0]) for line in ax2.get_lines()
             if line.get_label() in ("ноль эффекта", "MDE плана", "весь лог (за окном)")}
assert set(ref_lines) == {"ноль эффекта", "MDE плана", "весь лог (за окном)"} \
    and ref_lines["ноль эффекта"] == 0.0 and abs(ref_lines["MDE плана"] - mde_abs) < 1e-12 \
    and abs(ref_lines["весь лог (за окном)"] - float(effect_full)) < 1e-12, "figure_trajectory_boundary: опорные линии не ноль, MDE и весь лог"
legend_labels = [t.get_text() for t in fig.legends[0].get_texts()]
assert legend_labels[:5] == ["статистика плана (данные)", "за окном — не для решения", "граница остановки плана", "порог фиксированного теста",
                             "день остановки"], "figure_trajectory_boundary: легенда не называет элементы траектории"
assert abs(t_stop_share - row_stop["n"] / n_max) < 1e-12 and abs(saving_share - (1.0 - t_stop_share)) < 1e-12, \
    "figure_trajectory_boundary: доля данных и экономия не из объёма остановки"
assert len(reading) == 4, "figure_trajectory_boundary: таблица чтения не из четырёх вопросов"

print("K2: сводная таблица и когорты из чисел K1, фигура 1 × 2 — траектория против границы по доле данных с точкой остановки "
      "и печатью допущения, интервалы из чисел, легенда снаружи")
