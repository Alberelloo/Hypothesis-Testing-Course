"""Машинные проверки шага A1 «Проверки перед прогоном» — каркас p4-sequential, тип validate.

split_consistent     — хи-квадрат и p-value сплита по формулам; таблица разрезов покрывает платформы и недели входа;
                        минимум p-value и вердикт согласованы с порогом плана.
conditions_consistent — накопленные объёмы на первом взгляде и к концу окна из дневной сетки; ожидаемые счётчики —
                        из объёмов и долей; минимум n·p·(1−p) — из таблицы; вердикт — по правилу 100.
aa_consistent        — повторности и MCSE по формулам; доли ложных срабатываний в [0, 1]; вердикты согласованы
                        с неравенствами, которые они объявляют; подглядывание не реже плана.
estimation_consistent — остановившихся больше при MDE, чем при MDE/2; повторный интервал накрывает не реже наивного,
                        всегда-валидный — не реже повторного; наивный на всех взглядах — не реже, чем на одном;
                        вердикт согласован с условиями.
"""
KEY = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
OBS = KEY["observed"]

# split_consistent
total = n_a + n_b
assert abs(share_b_hat - n_b / total) < 1e-12 and abs(srm_expected_b - total * share_b) < 1e-9, "split_consistent: доля B не из групп"
assert abs(srm_chi2 - ((n_a - srm_expected_a) ** 2 / srm_expected_a + (n_b - srm_expected_b) ** 2 / srm_expected_b)) < 1e-9 \
    and abs(srm_pvalue - math.erfc(math.sqrt(srm_chi2 / 2.0))) < 1e-12, "split_consistent: хи-квадрат или p-value не по формулам"
assert srm_segments == len(srm_table) == users["platform"].nunique() + users["week"].nunique() \
    and abs(srm_min_pvalue - min(s["p"] for s in segments)) < 1e-12 and abs(srm_pvalue - OBS["srm_pvalue"]) < 1e-9, \
    "split_consistent: разрезы, минимум p-value или p-value сплита не из таблицы и truth.json"
threshold = float(plan["srm_threshold"])
assert split_verdict == ("сплит в норме" if srm_min_pvalue >= threshold else "стоп: сплит нарушен"), "split_consistent: вердикт сплита"

# conditions_consistent
assert n_first_look == int(daily_grid["накоплено всего"].iloc[min_days - 1]) and n_first_a == int(daily_grid["накоплено A"].iloc[min_days - 1]) \
    and n_window == int(daily_grid["накоплено всего"].iloc[days_window - 1]) == n_aa_users \
    and n_window_a + n_window_b == n_window, "conditions_consistent: объёмы на первый взгляд и конец окна не из дневной сетки"
assert abs(share_b_window - n_window_b / n_window) < 1e-12, "conditions_consistent: доля B к концу окна не из объёмов"
assert ((expected_table["успехов"] + expected_table["неудач"]) <= expected_table["n"]).all() \
    and ((expected_table["успехов"] + expected_table["неудач"]) >= expected_table["n"] - 1).all() \
    and (expected_table["n"].tolist() == [n_first_a, n_first_b, n_first_a, n_first_b, n_window_a, n_window_b, n_window_a, n_window_b]), \
    "conditions_consistent: ожидаемые счётчики не из объёмов взглядов"
assert abs(np_min - float(expected_table["n·p·(1−p)"].min())) < 1e-9, "conditions_consistent: минимум n·p·(1−p) не из таблицы"
assert conditions_verdict == ("условия выполнены с первого взгляда" if expected_table["успехов"].min() >= np_rule
                              and expected_table["неудач"].min() >= np_rule else "стоп: мало успехов или неудач"), \
    "conditions_consistent: вердикт условий не по правилу"

# aa_consistent
assert aa_repeats == 2500 and abs(fpr_mcse - math.sqrt(alpha * (1.0 - alpha) / aa_repeats)) < 1e-12, "aa_consistent: MCSE не по формуле"
assert all(0.0 <= f <= 1.0 for f in (fpr_peek, fpr_gst, fpr_extend, fpr_msprt)) and fpr_peek >= fpr_gst, \
    "aa_consistent: доли ложных срабатываний вне [0, 1] или подглядывание реже плана"
assert abs(peek_inflation - fpr_peek / alpha) < 1e-9, "aa_consistent: кратность подглядывания не из доли"
assert aa_verdict == ("план держит уровень, подглядывание завышает его кратно, mSPRT консервативен"
                      if abs(fpr_gst - alpha) <= 3.0 * fpr_mcse and fpr_peek > alpha + 3.0 * fpr_mcse and fpr_msprt <= alpha
                      else "ошибка I рода плана вне коридора MCSE — разбираться"), "aa_consistent: вердикт A/A не из неравенств"
assert len(aa_table) == 4 and aa_table["ложных срабатываний"].tolist() == [f"{f:.3f}" for f in (fpr_peek, fpr_gst, fpr_extend, fpr_msprt)], \
    "aa_consistent: таблица A/A не из долей"

# estimation_consistent
assert sim_paths == 4000 and abs(coverage_mcse_half - math.sqrt(0.95 * 0.05 / sim_paths)) < 1e-12, "estimation_consistent: MCSE покрытия"
assert stopped_share_mde > stopped_share_half and stopped_share_half > 0.0, "estimation_consistent: при MDE останавливаются не чаще"
assert coverage_repeated_half >= coverage_naive_half and coverage_repeated_mde >= coverage_naive_mde \
    and coverage_cs_half >= coverage_repeated_half and coverage_cs_mde >= coverage_repeated_mde, \
    "estimation_consistent: интервалы не упорядочены по ширине (наивный ≤ повторный ≤ всегда-валидный)"
assert coverage_naive_any_half <= coverage_naive_half and coverage_cs_any_half <= coverage_cs_half, \
    "estimation_consistent: одновременное покрытие не может быть выше покрытия на одном взгляде"
assert estimate_ratio_half > 1.0 and estimate_ratio_mde > 1.0, "estimation_consistent: оценка у остановившихся не завышена"
assert estimation_verdict == ("повторный и всегда-валидный интервалы накрывают на любом взгляде, наивный — только на одном"
                              if min(coverage_repeated_half, coverage_cs_half, coverage_repeated_mde, coverage_cs_mde)
                              >= 1.0 - alpha - 3.0 * coverage_mcse_half
                              and coverage_naive_any_half < 0.95 - 3.0 * coverage_mcse_half
                              and coverage_cs_any_half >= 0.95 - 3.0 * coverage_mcse_half
                              else "покрытие вне ожидаемого коридора — разбираться"), "estimation_consistent: вердикт не из условий"
assert len(estimation_table) == 2 and len(checks_table) == 7, "estimation_consistent: таблицы оценок или проверок не того размера"

print("A1: сплит и условия нормального приближения сходятся с данными и truth.json, A/A-пересплиты и оценка после остановки "
      "согласованы с вердиктами")
