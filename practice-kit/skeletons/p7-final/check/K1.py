"""Машинные проверки шага K1 «Эффект со снижением дисперсии и спорный guardrail» — каркас p7-final.

counts_match_key              — счётчики очистки из самостоятельной работы совпадают с ключом кейса.
effect_primary_within         — эффект, ошибка, интервал и p-value основной метрики совпадают с ключом.
variance_reduction_small      — ковариаты не предсказывают метрику: корреляция и выигрыш в пределах шума,
                                оценки со снижением дисперсии — та же величина, что без него.
guardrail_one_sided_within    — односторонний тест на вред совпадает с ключом и согласован с границей плана.
ni_verdict_matches_key        — верхняя граница, p-value и вердикт неухудшения совпадают с ключом.
"""
truth = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
key_counts, key = truth["counts"], truth["observed"]

# counts_match_key — счётчики шага L1: в самостоятельной фазе ключ недоступен, сверка переносена сюда
counts = {"rows_raw": rows_raw, "dup_rows": dup_rows, "rows_after_dups": rows_after_dups,
          "users_excluded": users_excluded, "both_rows": both_rows, "rows_clean": rows_clean,
          "mismatch_rows": mismatch_rows, "n_a": n_a, "n_b": n_b, "n_orders": n_orders}
for name, value in counts.items():
    assert value == key_counts[name], f"counts_match_key: {name} = {value}, в ключе {key_counts[name]}"
assert x_a == key["x_a"] and x_b == key["x_b"], "counts_match_key: заказы в группах не совпадают с ключом"
assert g_a == key["g_a"] and g_b == key["g_b"], "counts_match_key: ошибки оплаты в группах не совпадают с ключом"
assert abs(share_b_hat - key["share_b_hat"]) <= 1e-9, "counts_match_key: доля группы B не совпадает с ключом"
assert abs(srm_pvalue - key["srm_pvalue"]) <= 1e-9, "counts_match_key: p-value SRM не совпадает с ключом"

# effect_primary_within
assert abs(effect_primary - key["effect_primary"]) <= 1e-9, "effect_primary_within: эффект не совпадает с ключом"
assert abs(relative_primary - key["relative_primary"]) <= 1e-9, "effect_primary_within: относительный эффект не совпадает с ключом"
assert abs(se_plain - key["se_primary"]) <= 1e-9, "effect_primary_within: стандартная ошибка не совпадает с ключом"
assert abs(ci_primary[0] - key["ci_primary"][0]) <= 1e-9 and abs(ci_primary[1] - key["ci_primary"][1]) <= 1e-9, \
    "effect_primary_within: интервал не совпадает с ключом"
assert abs(p_primary - key["p_primary"]) <= 1e-9, "effect_primary_within: p-value не совпадает с ключом"

# variance_reduction_small
assert abs(rho_sessions) < 0.05, "variance_reduction_small: число сессий предсказывает конверсию — ковариата не предназначена для CUPED"
assert abs(variance_reduction_strat) < 0.02 and abs(variance_reduction_cuped) < 0.02, \
    "variance_reduction_small: выигрыш по дисперсии за пределами шума — проверьте ковариату и веса"
assert abs(effect_strat - effect_primary) <= 4.0 * se_plain and abs(effect_cuped - effect_primary) <= 4.0 * se_plain, \
    "variance_reduction_small: оценка со снижением дисперсии оценивает другую величину"

# guardrail_one_sided_within
assert abs(effect_guard - key["effect_guard"]) <= 1e-9, "guardrail_one_sided_within: сдвиг контрольной метрики не совпадает с ключом"
assert abs(p_guard_one_sided - key["p_guard_one_sided"]) <= 1e-9, "guardrail_one_sided_within: односторонний p-value не совпадает с ключом"
assert p_guard_one_sided == harm["p_value"] and 0.0 <= p_guard_one_sided <= 1.0, \
    "guardrail_one_sided_within: это должен быть односторонний тест на вред"
assert abs(p_secondary - key["p_secondary"]) <= 1e-9 and abs(effect_secondary - key["effect_secondary"]) <= 1e-9, \
    "guardrail_one_sided_within: вторичная метрика не совпадает с ключом"
assert abs(ci_secondary[0] - key["ci_secondary"][0]) <= 1e-6 and abs(ci_secondary[1] - key["ci_secondary"][1]) <= 1e-6, \
    "guardrail_one_sided_within: интервал вторичной метрики не совпадает с ключом"
assert p_secondary_adj <= p_secondary and p_secondary_adj <= 1.0, "guardrail_one_sided_within: поправка не может увеличивать p-value"

# ni_verdict_matches_key
assert abs(ni_upper - key["ni_upper"]) <= 1e-9, "ni_verdict_matches_key: верхняя граница не совпадает с ключом"
assert abs(ni_p - key["ni_p"]) <= 1e-9, "ni_verdict_matches_key: p-value неухудшения не совпадает с ключом"
assert ni["proven"] == key["ni_proven"] == truth["verdict"]["ni_proven"] == (ni_upper <= plan["ni_margin"]), \
    "ni_verdict_matches_key: вердикт неухудшения не совпадает с ключом или противоречит границе плана"
assert (p_guard_one_sided < plan["alpha"]) == truth["verdict"]["guard_harm_detected"], \
    "ni_verdict_matches_key: вердикт «вред есть» не совпадает с ключом"
print(f"K1: счётчики и эффекты совпадают с ключом; guardrail {effect_guard:+.5f}, неухудшение "
      f"{'доказано' if ni['proven'] else 'не доказано'} — как в ключе")
