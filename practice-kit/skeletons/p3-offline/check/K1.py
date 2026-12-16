"""Машинные проверки шага K1 «Эффект, разложение выручки и окупаемость» — каркас p3-offline, тип шага estimate.

effect_matches_key       — эффект, интервал, p-value, стандартная ошибка и счётчики основной метрики совпадают с ключом.
decomposition_consistent — разложение выручки на трафик и чек сходится; средний чек совпадает с ключом.
payback_rule             — порог окупаемости равен MDE плана; вывод об окупаемости согласован с нижней границей интервала.
"""
truth = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
obs = truth["observed"]
counts = truth["counts"]

# effect_matches_key
assert n_a == counts["n_a"] and n_b == counts["n_b"], "effect_matches_key: объёмы групп не совпадают с ключом"
assert x_a == obs["x_a"] and x_b == obs["x_b"], "effect_matches_key: заказы групп не совпадают с ключом"
assert abs(effect_primary - obs["effect_primary"]) < 1e-9, "effect_matches_key: эффект не совпадает с ключом"
assert abs(p_primary - obs["p_primary"]) < 1e-9 and abs(se_primary - obs["se_primary"]) < 1e-9, "effect_matches_key: p-value или стандартная ошибка не совпадают с ключом"
assert abs(ci_primary[0] - obs["ci_primary"][0]) < 1e-9 and abs(ci_primary[1] - obs["ci_primary"][1]) < 1e-9, "effect_matches_key: интервал не совпадает с ключом"
assert abs(p_a_hat - obs["p_a"]) < 1e-9 and abs(p_b_hat - obs["p_b"]) < 1e-9, "effect_matches_key: доли групп не совпадают с ключом"

# decomposition_consistent
assert abs(decomp_gap) < 1e-12, "decomposition_consistent: относительный эффект выручки не равен произведению эффектов конверсии и чека"
assert abs(aov_a - obs["aov_a"]) < 1e-8 and abs(aov_b - obs["aov_b"]) < 1e-8, "decomposition_consistent: средний чек не совпадает с ключом"
assert abs(aov_effect - obs["effect_secondary"]) < 1e-8, "decomposition_consistent: эффект среднего чека не совпадает с ключом"
assert abs(aov_ci[0] - obs["ci_secondary"][0]) < 1e-8 and abs(aov_ci[1] - obs["ci_secondary"][1]) < 1e-8, "decomposition_consistent: интервал среднего чека не совпадает с ключом"
assert abs(rel_traffic - primary["relative"]) < 1e-12 and abs(rel_check - aov["relative"]) < 1e-12, "decomposition_consistent: части разложения не равны относительным эффектам"
assert abs(rev_relative - ((1.0 + primary["relative"]) * (1.0 + aov["relative"]) - 1.0)) < 1e-12, "decomposition_consistent: тождество выручки нарушено"
assert rev_a > 0.0 and rev_b > 0.0 and p_aov >= 0.0 and p_rev >= 0.0, "decomposition_consistent: уровни выручки или p-value не положительны"

# payback_rule
assert abs(breakeven - float(plan["mde_abs"])) < 1e-12, "payback_rule: порог окупаемости не равен MDE плана"
expected_ok = "да" if float(primary["ci"][0]) > breakeven else "нет"
assert payback_ok == expected_ok, "payback_rule: вывод об окупаемости не согласован с нижней границей интервала"
assert abs(ci_low - float(primary["ci"][0])) < 1e-12, "payback_rule: нижняя граница не совпадает с интервалом эффекта"
if expected_ok == "да":
    assert payback_phrase.startswith("нижняя граница интервала выше порога окупаемости"), "payback_rule: фраза не согласована с доказанной окупаемостью"
elif float(primary["effect"]) > breakeven:
    assert payback_phrase.startswith("точечная оценка выше порога окупаемости") and "не доказана" in payback_phrase, "payback_rule: фраза не согласована со случаем «значимо, но не доказана»"
else:
    assert payback_phrase.startswith("точечная оценка ниже порога окупаемости"), "payback_rule: фраза не согласована со случаем «оценка ниже порога»"
print("K1: эффект, интервал и средний чек совпадают с ключом; разложение выручки на трафик и чек сходится; "
      "порог окупаемости равен MDE плана, вывод об окупаемости согласован с нижней границей интервала")
