"""Машинные проверки шага K1 «ICC, дизайн-эффект и корректная SE: три способа посчитать одно и то же» — каркас p6-cluster.

counts_match_key        — успехи пользовательского теста — заказы; успехи копии — сессии покупателей; знаменатели — L1.
primary_matches_key     — основной результат — пользовательский тест; его свойство кейса (не значим) выполнено.
icc_de_consistent       — дизайн-эффекты пересчитываются через design_effect; эмпирический близок к формуле с неравными размерами.
naive_vs_correct_level  — наивный тест по сессиям значим, пользовательский и CR1 — нет; SE упорядочены: наивная < пользовательской < CR1.
plan_consistent         — план по пользователям, сессиям и кластерам пересчитывается; MDE упорядочены: наивный < пользовательский < кластерный.
"""
# counts_match_key
assert x_a + x_b == n_orders, "counts_match_key: успехи пользовательского теста не равны числу заказов"
assert x_a == int(y[~is_b].sum()) and x_b == int(y[is_b].sum()), "counts_match_key: успехи групп не совпадают с таблицей кластеров"
assert math.isclose(x_copy_a, float(ky[~is_b].sum()), rel_tol=1e-12) and math.isclose(x_copy_b, float(ky[is_b].sum()), rel_tol=1e-12), \
    "counts_match_key: успехи копии не равны сумме k·y по кластерам группы"
assert x_copy_a > x_a and x_copy_b > x_b, "counts_match_key: копия не приписала заказ каждой сессии покупателя"
assert sessions_a + sessions_b == n_sessions and int(k.sum()) == n_sessions, "counts_match_key: знаменатели сессий не сходятся с L1"

# primary_matches_key
assert primary["p_a"] == conv_a and primary["p_b"] == conv_b and verdict_user == "не значим" and p_user >= alpha, \
    "primary_matches_key: основной результат — не пользовательский тест или свойство кейса нарушено"
assert math.isclose(effect_user, conv_b - conv_a, abs_tol=1e-12), "primary_matches_key: эффект не равен разности долей"
assert ci_user[0] < effect_user < ci_user[1], "primary_matches_key: эффект вне своего интервала"

# icc_de_consistent
assert math.isclose(de_equal, design_effect(icc_copy, m_bar, 0.0), rel_tol=1e-12), "icc_de_consistent: DE равных размеров не пересчитывается"
assert math.isclose(de_unequal, design_effect(icc_copy, m_bar, cluster_cv), rel_tol=1e-12), "icc_de_consistent: DE неравных размеров не пересчитывается"
assert math.isclose(de_unequal, de_copy, rel_tol=1e-12), "icc_de_consistent: DE неравных размеров не равен DE шага A1"
assert de_equal < de_unequal and de_equal_under_pct > 0.05, "icc_de_consistent: равные размеры не занижают DE"
assert abs(de_gap_pct) <= 0.05, "icc_de_consistent: эмпирический DE расходится с формулой более чем на 5 %"
assert math.isclose(de_empirical, (se_cr1 / se_naive) ** 2, rel_tol=1e-12), "icc_de_consistent: эмпирический DE не квадрат отношения SE"
assert abs(de_natural_empirical - 1.0) < 0.05, "icc_de_consistent: эмпирический DE естественной метрики не близок к единице"

# naive_vs_correct_level
assert p_naive < alpha and verdict_naive == "значим", "naive_vs_correct_level: наивный тест по сессиям не значим — сценарий не тот"
assert p_cr1 >= alpha and verdict_cr1 == "не значим", "naive_vs_correct_level: CR1 по кластерам значим — кластерная SE не сработала"
assert math.isclose(cr1["effect"], effect_naive, rel_tol=1e-12), "naive_vs_correct_level: оценка CR1 не совпадает с наивной — разные оценки"
assert se_naive < se_user < se_cr1, "naive_vs_correct_level: SE не упорядочены: наивная < пользовательская < CR1"
assert se_underestimate_pct > 0.05, "naive_vs_correct_level: наивная SE недооценивает менее чем на 5 % — эффект кластеров не показателен"
assert ci_cr1[0] < 0.0 < ci_cr1[1] and ci_naive[0] > 0.0, "naive_vs_correct_level: интервалы не согласованы с вердиктами"
assert df_cr1 == n_users - 1 and p_cr1_natural >= alpha, "naive_vs_correct_level: df CR1 не по числу кластеров или естественная метрика значима"

# plan_consistent
assert n_plan == n_a_plan + n_b_plan and n_plan_group == n_b_plan, "plan_consistent: план не складывается"
assert n_plan == sample_size(p_base, mde_abs, share_b, alpha, power) and n_a_plan == int(round(n_plan * (1.0 - share_b))), \
    "plan_consistent: sample_size не пересчитан"
assert users_naive_plan == math.ceil(n_plan_group / m_bar), "plan_consistent: наивный план по сессиям не пересчитан"
assert sessions_needed == math.ceil(n_plan_group * de_unequal) and clusters_needed == math.ceil(sessions_needed / m_bar), \
    "plan_consistent: план с дизайн-эффектом не пересчитан"
assert users_naive_plan < n_plan_group < clusters_needed, "plan_consistent: планы не упорядочены: наивный < пользовательский < кластерный"
assert mde_naive_sessions < mde_user < mde_cluster, "plan_consistent: MDE не упорядочены: наивный < пользовательский < кластерный"
for counts, mde in (((n_a, n_b), mde_user), ((sessions_a, sessions_b), mde_naive_sessions),
                    ((sessions_a / de_empirical, sessions_b / de_empirical), mde_cluster)):
    assert math.isclose(mde, mde_at_counts(counts[0], counts[1], p_base, alpha, power), rel_tol=1e-9), "plan_consistent: MDE не пересчитан"
share_b_hat_users, share_b_hat_sessions = n_b / n_users, sessions_b / (sessions_a + sessions_b)
assert abs(sample_size(p_base, mde_user, share_b_hat_users, alpha, power) - n_users) <= 2 \
    and abs(sample_size(p_base, mde_naive_sessions, share_b_hat_sessions, alpha, power) - (sessions_a + sessions_b)) <= 2, \
    "plan_consistent: sample_size на MDE не возвращает текущий размер"
print("K1: счётчики сходятся, основной результат — пользовательский тест (не значим); наивный по сессиям значим, CR1 нет; "
      "SE упорядочены; дизайн-эффекты согласованы; план и MDE пересчитаны")
