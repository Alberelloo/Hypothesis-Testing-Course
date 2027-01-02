"""Машинные проверки шага K2 «Отчёт владельцу: плотности, потери против порога, ответ коллеге» — каркас p5-bayes, тип present.

posterior_table_matches_key — таблицы владельца собраны из чисел K1/A1 без нового округления (строки равны format_number
                             от тех же значений); строк — по числу срезов и «срез × приор»; краткое решение — из решения и
                             невыполненного условия K1.
loss_picture_matches_key   — сетка плотностей — linspace из границ K1; плотности — beta_pdf на сетке при плоском приоре;
                             перекрытие — интеграл минимума двух плотностей в [0, 1], убывает к моменту решения; расстояния
                             между средними и число точек потерь — из тех же чисел.
figure_density_checks      — фигура 1 × 3: в двух плотностных панелях ровно по одной tab:blue сплошной и tab:orange пунктирной
                             кривой с данными сетки (допуск 1e-9), по одной серой заливке перекрытия, по две вертикали на средних;
                             в панели потерь — логарифмическая ось с пометкой, ровно шесть точек «срез × приор» на местах
                             (допуск 1e-12) и одна линия порога на 1; штамп допущения; легенда на фигуре, не на панели.
"""

# posterior_table_matches_key
assert len(owner_conversion) == 2 and list(owner_conversion["срез"])[0].startswith("ранний") and list(owner_conversion["срез"])[1].startswith("момент решения"), \
    "posterior_table_matches_key: таблица конверсии не из двух срезов"
assert owner_conversion.loc[0, "P(B > A) при плоском приоре"] == format_number(p_early_flat, "f4") \
    and owner_conversion.loc[1, "P(B > A) при плоском приоре"] == format_number(p_final_flat, "f4"), "posterior_table_matches_key: вероятности в таблице не из K1"
assert owner_conversion.loc[1, "конверсия B"] == f"{format_number(post_mean_final_b, 'pct2')} (интервал {format_number(post_ci_final_b, 'ci:pct2')})" \
    and owner_conversion.loc[0, "конверсия A"] == f"{format_number(post_mean_early_a, 'pct2')} (интервал {format_number(post_ci_early_a, 'ci:pct2')})", \
    "posterior_table_matches_key: средние и интервалы в таблице не из K1"
assert format_number(z_final, "f2") in owner_conversion.loc[1, "частотный тест (двустороннее p)"] and format_number(p_two_final, "p3") in owner_conversion.loc[1, "частотный тест (двустороннее p)"], \
    "posterior_table_matches_key: частотный тест в таблице не из K1"
assert len(owner_money) == len(SLICES) * len(PRIORS) == 6 and owner_rows == len(owner_conversion) + len(owner_money) == 8, "posterior_table_matches_key: таблица денег не полна"
assert list(owner_money["P(B > A)"]) == [format_number(r["p_exact"], "f4") for r in sens.values()] \
    and list(owner_money["потери, ₽"]) == list(sens_table["потери, ₽"]) and list(owner_money["доля от порога"]) == list(sens_table["доля от порога"]), \
    "posterior_table_matches_key: таблица денег не из таблицы чувствительности A1"
assert decision_short == f"{format_number(decision_code, 'decision')}: {failed_condition}", "posterior_table_matches_key: краткое решение не из K1"

# loss_picture_matches_key
lo_k1 = float(early_post.loc["A", "нижняя граница"]) - 3.0 * post_sd_early_a
hi_k1 = float(early_post.loc["B", "верхняя граница"]) + 3.0 * post_sd_early_b
assert density_x_lo == lo_k1 and density_x_hi == hi_k1 and density_grid_points == 1201 and len(x_grid) == 1201 \
    and x_grid[0] == density_x_lo and abs(x_grid[-1] - density_x_hi) < 1e-12 and np.allclose(np.diff(x_grid), density_step, rtol=0, atol=1e-15), \
    "loss_picture_matches_key: сетка плотностей не из границ K1 или не равномерна"
for (slice_name, group), values in dens.items():
    n_a, x_a, n_b, x_b = next(s[1:] for s in SLICES if s[0] == slice_name)
    n_g, x_g = (n_a, x_a) if group == "A" else (n_b, x_b)
    for idx in (0, 600, 1200):
        assert abs(values[idx] - beta_pdf(x_grid[idx], 1.0 + x_g, 1.0 + n_g - x_g)) < 1e-12, f"loss_picture_matches_key: плотность {slice_name}/{group} не beta_pdf на сетке"
    # сетка обрезает хвосты за тремя sd: интеграл отличим от единицы в шестом-пятом знаке
    assert abs(simpson(x_grid, values) - 1.0) < 1e-5, f"loss_picture_matches_key: плотность {slice_name}/{group} не интегрируется в единицу"
assert abs(overlap_early - simpson(x_grid, np.minimum(dens[("ранний", "A")], dens[("ранний", "B")]))) < 1e-12 \
    and abs(overlap_final - simpson(x_grid, np.minimum(dens[("момент решения", "A")], dens[("момент решения", "B")]))) < 1e-12, \
    "loss_picture_matches_key: перекрытие не интеграл минимума плотностей"
assert 0.0 <= overlap_final < overlap_early <= 1.0 and abs(overlap_narrowing - overlap_early / overlap_final) < 1e-12, "loss_picture_matches_key: перекрытие не убывает к моменту решения"
assert mean_gap_early == post_mean_early_b - post_mean_early_a and mean_gap_final == post_mean_final_b - post_mean_final_a and loss_points == 6, \
    "loss_picture_matches_key: расстояния между средними или число точек не из K1"

# figure_density_checks
assert len(fig.axes) == 3 and figure_panels == 3 and figure_rows == 1 and figure_cols == 3 and tuple(fig.get_size_inches()) == (18.0, 6.0), \
    "figure_density_checks: фигура не 1 × 3 нужного размера"
for ax, slice_name in zip(fig.axes[:2], ("ранний", "момент решения")):
    solid = [l for l in ax.lines if l.get_color() == "tab:blue" and l.get_linestyle() == "-"]
    dashed = [l for l in ax.lines if l.get_color() == "tab:orange" and l.get_linestyle() == "--"]
    assert len(solid) == 1 and len(dashed) == 1, f"figure_density_checks: в панели «{slice_name}» не по одной плотности A и B"
    np.testing.assert_allclose(solid[0].get_xdata(), x_grid * 100.0, rtol=0, atol=1e-9)
    np.testing.assert_allclose(solid[0].get_ydata(), dens[(slice_name, "A")], rtol=1e-9, atol=1e-12)
    np.testing.assert_allclose(dashed[0].get_ydata(), dens[(slice_name, "B")], rtol=1e-9, atol=1e-12)
    assert len(ax.collections) == 1 and np.allclose(ax.collections[0].get_facecolor()[0][:3], 0.75), f"figure_density_checks: заливка перекрытия в панели «{slice_name}» не одна серая"
    verticals = sorted(float(l.get_xdata()[0]) for l in ax.lines if l.get_linestyle() == ":")
    assert len(verticals) == 2 and all(abs(v - m * 100.0) < 1e-9 for v, m in zip(verticals, sorted((means[(slice_name, "A")], means[(slice_name, "B")])))), \
        f"figure_density_checks: вертикали средних в панели «{slice_name}» не на апостериорных средних"
    assert "конверсия" in ax.get_xlabel() and "%" in ax.get_xlabel() and "плотность" in ax.get_ylabel(), f"figure_density_checks: подписи осей панели «{slice_name}» без единиц"
    assert f"P(B > A) = {format_number(p_early_flat if slice_name == 'ранний' else p_final_flat, 'f4')}" in ax.get_title(loc="left"), \
        f"figure_density_checks: заголовок панели «{slice_name}» не из реестра"
    assert ax.get_legend() is None, "figure_density_checks: легенда на панели, а не снаружи"
ax3 = fig.axes[2]
points = [l for l in ax3.lines if l.get_linestyle() == "None"]
assert len(points) == 6 and ax3.get_xscale() == "log", "figure_density_checks: в панели потерь не шесть точек или ось не логарифмическая"
for l in points:
    slice_en, prior_name = l.get_gid().replace("loss-point-", "").split("-", 1)
    slice_name = {"early": "ранний", "final": "момент решения"}[slice_en]
    ratio = sens[(slice_name, prior_name)]["ratio"]
    assert abs(float(l.get_xdata()[0]) - ratio) < 1e-12 and abs(float(l.get_ydata()[0]) - (slice_y[slice_name] + prior_offset[prior_name])) < 1e-12, \
        f"figure_density_checks: точка потерь «{slice_name}/{prior_name}» не на доле порога"
    assert l.get_marker() == prior_marker[prior_name] and l.get_color() == slice_color[slice_name], "figure_density_checks: маркер или цвет точки не из канона «приор/срез»"
threshold = [l for l in ax3.lines if l.get_linestyle() == "--"]
assert len(threshold) == 1 and float(threshold[0].get_xdata()[0]) == 1.0, "figure_density_checks: линия порога не одна или не на единице"
xr = ax3.get_xlim()
assert xr[0] < min(r["ratio"] for r in sens.values()) and xr[1] > max(r["ratio"] for r in sens.values()) and xr[0] < 1.0 < xr[1], \
    "figure_density_checks: масштаб панели потерь обрезает точки или порог"
assert "лог. шкала" in ax3.get_xlabel() and "долях порога" in ax3.get_xlabel() and format_number(eps_rub, "int") in ax3.get_title(loc="left") \
    and [t.get_text() for t in ax3.get_yticklabels()] == ["ранний срез", "момент решения"], \
    "figure_density_checks: ось потерь без пометки логарифмической шкалы или подписей срезов"
stamps = [t for ax in fig.axes for t in ax.texts if t.get_gid() == "stamp-assumption"]
assert len(stamps) == 1 and stamps[0].get_text().startswith("Свойство модели, не константа"), "figure_density_checks: штамп допущения не один"
assert len(fig.legends) == 1 and len(fig.legends[0].get_texts()) == 10 and all(ax.get_legend() is None for ax in fig.axes), "figure_density_checks: легенда не на фигуре или не из десяти элементов"
assert format_number(loss_ratio_early, "f2") in fig._suptitle.get_text() and format_number(loss_ratio_final, "f2") in fig._suptitle.get_text(), "figure_density_checks: числа заголовка не из реестра"

print("K2: таблицы владельца из чисел K1/A1, перекрытие — интеграл минимума плотностей, фигура 1 × 3 собрана из сетки и потерь без новых чисел")
