"""Машинные проверки шага K1 «ICC, дизайн-эффект и корректная SE» — каркас p5-cluster, тип шага estimate.

counts_match_key         — счётчики групп, пользователей и сессий сходятся с ключом.
primary_matches_key      — доли, эффект, интервал и p-value основной метрики на уровне пользователя сходятся с ключом.
icc_de_consistent        — ICC и формулы DE согласованы с размерами кластеров; эмпирический DE согласуется с формулой
                           для неравных размеров; кластерная SE больше наивной.
naive_vs_correct_level   — наивный p-value по сессиям ниже α, а основной и кластерно-робастный — не ниже;
                           интервал наивного теста исключает ноль, кластерный — накрывает.
"""
truth = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
obs = truth["observed"]
counts = truth["counts"]

# counts_match_key
assert n_a == obs["n_a"] == counts["n_a"], "counts_match_key: объём группы A не совпадает с ключом"
assert n_b == obs["n_b"] == counts["n_b"], "counts_match_key: объём группы B не совпадает с ключом"
assert x_a == obs["x_a"] and x_b == obs["x_b"], "counts_match_key: заказы групп не совпадают с ключом"
assert n_users == n_a + n_b and n_users == counts["n_a"] + counts["n_b"], "counts_match_key: пользователи не сходятся"
assert sessions_a + sessions_b == rows_clean == counts["rows_clean"], "counts_match_key: сессии не сходятся с ключом"
assert sessions_a > 0 and sessions_b > 0, "counts_match_key: в группе нет сессий"

# primary_matches_key
assert abs(rate_a - obs["p_a"]) < 1e-9 and abs(rate_b - obs["p_b"]) < 1e-9, \
    "primary_matches_key: доли групп не совпадают с ключом"
assert abs(effect_user - obs["effect_primary"]) < 1e-9, "primary_matches_key: эффект не совпадает с ключом"
assert abs(se_user - obs["se_primary"]) < 1e-9 and abs(p_user - obs["p_primary"]) < 1e-9, \
    "primary_matches_key: стандартная ошибка или p-value не совпадают с ключом"
assert abs(ci_user[0] - obs["ci_primary"][0]) < 1e-9 and abs(ci_user[1] - obs["ci_primary"][1]) < 1e-9, \
    "primary_matches_key: интервал не совпадает с ключом"

# icc_de_consistent
assert abs(icc_hat - 1.0) < 1e-12, "icc_de_consistent: ICC сессионной копии исхода с постоянным внутри пользователя исходом равен единице"
assert math.isclose(de_equal, 1.0 + (m_bar - 1.0) * icc_hat, abs_tol=1e-12), \
    "icc_de_consistent: DE для равных размеров не пересчитывается из ICC"
assert math.isclose(de_unequal, 1.0 + ((1.0 + cluster_cv ** 2) * m_bar - 1.0) * icc_hat, abs_tol=1e-12), \
    "icc_de_consistent: DE для неравных размеров не пересчитывается из ICC, среднего и CV"
assert de_unequal > de_equal > 1.0, "icc_de_consistent: DE для неравных размеров не больше DE для равных"
assert abs(effect_cr1 - effect_naive) < 1e-12, "icc_de_consistent: CR1 оценивает ту же разность по сессиям"
assert se_cr1 > se_naive, "icc_de_consistent: кластерная SE не больше наивной"
assert math.isclose(de_empirical, (se_cr1 / se_naive) ** 2, abs_tol=1e-12), \
    "icc_de_consistent: эмпирический DE не равен квадрату отношения SE"
assert 0.90 * de_unequal <= de_empirical <= 1.10 * de_unequal, \
    "icc_de_consistent: эмпирический DE не согласуется с формулой для неравных размеров"

# naive_vs_correct_level
assert p_naive < alpha, "naive_vs_correct_level: наивный p-value по сессиям не ниже α"
assert p_user >= alpha, "naive_vs_correct_level: основной p-value на уровне пользователя ниже α"
assert p_cr1 >= alpha, "naive_vs_correct_level: кластерно-робастный p-value ниже α"
assert ci_naive[0] > 0.0 or ci_naive[1] < 0.0, "naive_vs_correct_level: интервал наивного теста не исключает ноль"
assert ci_cr1[0] <= 0.0 <= ci_cr1[1], "naive_vs_correct_level: кластерный интервал не накрывает ноль"
assert ci_user[0] <= 0.0 <= ci_user[1], "naive_vs_correct_level: основной интервал не накрывает ноль"
print("K1: счётчики и основной эффект совпадают с ключом; ICC и DE пересчитаны; эмпирический DE согласуется с "
      "формулой; наивный тест по сессиям ложнозначим, основной и CR1 — нет")
