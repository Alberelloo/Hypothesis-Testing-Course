"""Машинные проверки шага L1 «Кластеры в журнале: пользователь и его сессии» — каркас p5-cluster.

counts_consistent      — счётчики складываются; после очистки у пользователя одна группа и нет дублей строк.
one_row_per_user       — пользователь один раз в таблице назначений (кроме исключённых) и в таблице пользователей;
                         заказ на пользователя не больше одного.
orders_match_sessions  — каждый заказ ссылается на событие с заказом, пользователь, сумма и группа совпадают.
cluster_structure      — число кластеров, среднее, CV, минимум и максимум пересчитываются из таблицы пользователей;
                         сумма размеров равна числу чистых строк журнала.
srm_ok                 — p-value SRM не ниже порога плана; доля группы B соответствует таблице.
"""
# counts_consistent
assert rows_raw == dup_rows + rows_after_dups, "counts_consistent: сырые строки не равны сумме дублей и строк после дублей"
assert rows_after_dups == rows_clean + both_rows, "counts_consistent: строки после дублей не равны сумме чистых и исключённых"
assert users_excluded > 0 and users_excluded == len(bad_users), "counts_consistent: пользователи в обеих группах не найдены"
assert math.isclose(rows_clean + both_rows, rows_after_dups), "counts_consistent: баланс строк после очистки нарушен"
assert len(events) == rows_clean and not events.duplicated().any(), "counts_consistent: в чистых событиях остались дубли"
assert not events["user_id"].isin(bad_users).any(), "counts_consistent: строки исключённого пользователя остались в журнале"
assert not orders["user_id"].isin(bad_users).any(), "counts_consistent: заказы исключённого пользователя остались в заказах"
assert mismatch_rows == 0, "counts_consistent: группа события расходится с назначением — эффекты не считаются"
assert missing_cells == 0, "counts_consistent: в ключевых колонках есть пропуски"
assert n_users == n_a + n_b, "counts_consistent: число пользователей не равно сумме групп"
assert set(users["group"]) == {"A", "B"}, "counts_consistent: в группах не A и B"

# one_row_per_user
assert users["user_id"].is_unique, "one_row_per_user: пользователь встречается в таблице пользователей больше одного раза"
assert set(users["user_id"]) == set(events["user_id"]), "one_row_per_user: состав пользователей не совпадает с журналом"
assert events.groupby("user_id")["group"].nunique().max() == 1, "one_row_per_user: у пользователя больше одной группы"
assert (users["order"] <= 1).all() and (users["order"] >= 0).all(), "one_row_per_user: заказов на пользователя не 0 или 1"
assert len(assign) - assign["user_id"].nunique() == users_excluded, \
    "one_row_per_user: в назначениях лишние строки не объясняются исключёнными пользователями"
assert assign.loc[assign["user_id"].isin(bad_users), "group"].nunique() >= 2, \
    "one_row_per_user: у исключённого пользователя не две группы"
clean_assign = assign[~assign["user_id"].isin(bad_users)]
assert clean_assign["user_id"].is_unique, "one_row_per_user: после очистки у пользователя больше одного назначения"

# orders_match_sessions
assert orders_link_bad == 0, "orders_match_sessions: заказы не сходятся с журналом по пользователю, группе или сумме"
assert orders_without_session == 0, "orders_match_sessions: есть заказ без события с заказом"
assert sessions_without_order == 0, "orders_match_sessions: есть событие с заказом без строки заказа"
assert revenue_mismatch == 0 and group_mismatch == 0 and user_mismatch == 0, \
    "orders_match_sessions: сумма, группа или пользователь заказа расходятся с журналом"
assert n_orders == len(orders) == int(events["order"].sum()), \
    "orders_match_sessions: число заказов не равно числу событий с заказом"
assert int(orders["revenue"].sum()) == int(events.loc[events["order"] == 1, "revenue"].sum()), \
    "orders_match_sessions: выручка заказов не равна выручке событий с заказом"

# cluster_structure
sizes_check = users["sessions"].to_numpy(dtype=float)
assert n_users == len(users) == len(sizes_check), "cluster_structure: число кластеров не совпадает с таблицей пользователей"
assert int(sizes_check.sum()) == rows_clean, "cluster_structure: сумма размеров не равна числу чистых строк журнала"
assert math.isclose(m_bar, float(sizes_check.mean()), abs_tol=1e-12), "cluster_structure: среднее не пересчитывается"
assert math.isclose(cluster_cv, float(sizes_check.std(ddof=0) / sizes_check.mean()), abs_tol=1e-12), \
    "cluster_structure: CV не пересчитывается из размеров (ddof=0?)"
assert cluster_min == int(sizes_check.min()) and cluster_max == int(sizes_check.max()), \
    "cluster_structure: минимум или максимум размера не совпадает с таблицей"
assert clusters_gt1 == int((sizes_check > 1).sum()), "cluster_structure: число кластеров больше одной сессии не совпадает"
assert cluster_min >= 1 and cluster_max > 1 and clusters_gt1 > 0, \
    "cluster_structure: нет кластеров с несколькими наблюдениями — структура не проверена"

# srm_ok
total_check = n_a + n_b
expected_b = total_check * share_b
chi2_check = (n_b - expected_b) ** 2 / expected_b + (n_a - (total_check - expected_b)) ** 2 / (total_check - expected_b)
assert math.isclose(srm_pvalue, math.erfc(math.sqrt(chi2_check / 2.0)), abs_tol=1e-12), \
    "srm_ok: p-value SRM пересчитан неверно"
assert 0.0 <= srm_pvalue <= 1.0 and srm_pvalue >= plan["srm_threshold"], \
    "srm_ok: SRM против сплита плана — данные нельзя использовать до локализации причины"
assert math.isclose(share_b_hat, n_b / total_check, abs_tol=1e-12), "srm_ok: доля группы B не соответствует таблице"
print("L1: счётчики складываются, у пользователя одна группа и один заказ, заказы сходятся с журналом, "
      "размеры кластеров пересчитаны, SRM не ниже порога плана")
