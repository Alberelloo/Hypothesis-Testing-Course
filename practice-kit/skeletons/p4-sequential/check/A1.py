"""Машинные проверки шага A1 «Где метод перестаёт защищать» — каркас p4-sequential, тип шага validate.

fpr_gst_within            — доля ложных срабатываний границ плана в пределах трёх MCSE от уровня значимости.
peeking_inflates          — подглядывание с порогом фиксированного теста превышает уровень не менее чем на три MCSE.
extension_inflates        — границы, продолженные за максимальный объём, превышают уровень не менее чем на три MCSE.
msprt_holds_level         — всегда-валидный тест не превышает уровень более чем на три MCSE.
stopped_estimate_biased    — оценка в день остановки смещена: при маленьком эффекте завышена, при эффекте MDE занижена (более чем на три MCSE).
repeated_ci_covers        — повторный и всегда-валидный интервалы накрывают не реже номинала минус три MCSE при обоих сдвигах; наивный при маленьком эффекте накрывает реже номинала.
"""
# fpr_gst_within
counts_ok = True
for count in hits.values():
    counts_ok = counts_ok and 0 <= count <= aa_repeats
assert set(hits) == {"peek", "gst", "extend", "msprt"} and counts_ok, \
    "fpr_gst_within: счётчики пересплита не сходятся"
assert math.isclose(fpr_mcse, math.sqrt(alpha * (1.0 - alpha) / aa_repeats)), "fpr_gst_within: MCSE пересчитана неверно"
assert fpr_mcse <= 0.1 * alpha, "fpr_gst_within: число повторов слишком мало — MCSE не меньше десятой доли уровня"
assert math.isclose(fpr_gst, hits["gst"] / aa_repeats), "fpr_gst_within: опубликованная доля не совпадает со счётчиком"
assert abs(fpr_gst - alpha) <= 3.0 * fpr_mcse, "fpr_gst_within: границы плана не держат уровень в пределах трёх MCSE"

# peeking_inflates
assert fpr_peek >= alpha + 3.0 * fpr_mcse, "peeking_inflates: подглядывание не превысило уровень"
assert fpr_peek > fpr_gst, "peeking_inflates: подглядывание не хуже границ плана — что-то не так с пересплитом"

# extension_inflates
assert fpr_extend >= alpha + 3.0 * fpr_mcse, "extension_inflates: продление взглядов за окно не превысило уровень"
assert fpr_extend > fpr_gst and len(boundaries_ext) == days_total - min_days + 1, "extension_inflates: продление короче лога или не хуже границ внутри окна"

# msprt_holds_level
assert fpr_msprt <= alpha + 3.0 * fpr_mcse, "msprt_holds_level: всегда-валидный тест превысил уровень"
assert math.isclose(fpr_msprt, hits["msprt"] / aa_repeats), "msprt_holds_level: опубликованная доля не совпадает со счётчиком"

# stopped_estimate_biased
assert n_paths == len(study_half["stopped"]) == len(study_mde["stopped"]), "stopped_estimate_biased: число траекторий не сходится"
assert int(study_half["stopped"].sum()) > 0.05 * n_paths and int(study_mde["stopped"].sum()) > 0.5 * n_paths, \
    "stopped_estimate_biased: остановленных траекторий слишком мало для вывода"
assert stopped_ratio_half - 1.0 > 3.0 * stopped_ratio_half_mcse, "stopped_estimate_biased: при маленьком эффекте оценка не завышена"
assert 1.0 - stopped_ratio_mde > 3.0 * stopped_ratio_mde_mcse, "stopped_estimate_biased: при эффекте MDE оценка не занижена"
assert math.isclose(stopped_ratio_half, float(study_half["ratios"].mean())) and math.isclose(stopped_ratio_mde, float(study_mde["ratios"].mean())), \
    "stopped_estimate_biased: отношения пересчитаны неверно"

# repeated_ci_covers
assert coverage_repeated_half >= 1.0 - alpha - 3.0 * coverage_half_mcse and coverage_repeated >= 1.0 - alpha - 3.0 * coverage_mcse, \
    "repeated_ci_covers: повторный интервал накрывает реже номинала"
assert coverage_cs_half >= 1.0 - alpha - 3.0 * coverage_half_mcse and coverage_cs >= 1.0 - alpha - 3.0 * coverage_mcse, \
    "repeated_ci_covers: всегда-валидный интервал накрывает реже номинала"
assert coverage_naive_half <= 1.0 - alpha - 3.0 * coverage_half_mcse, "repeated_ci_covers: наивный интервал при маленьком эффекте не просел по покрытию"
for study in (study_half, study_mde):
    assert (study["b_stop"] >= z_two).all() and (msprt_radius(study["t_stop"] * v_max, tau, alpha) >= study["b_stop"]).all(), \
        "repeated_ci_covers: повторный интервал не шире наивного или всегда-валидный уже повторного"
print("A1: границы плана держат уровень, подглядывание и продление его превышают, mSPRT уровень не превышает; "
      "оценка при остановке смещена (знак зависит от эффекта), наивный интервал при маленьком эффекте накрывает реже номинала, "
      "повторный и всегда-валидный — не реже")
