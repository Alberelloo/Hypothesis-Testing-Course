"""Машинные проверки шага L1 «Кластеры в журнале: пользователь и его сессии» — каркас p6-cluster (тип data-prep).

counts_consistent      — счётчики до и после очистки сходятся; дублей строк не осталось; у кластера одна группа.
one_row_per_user       — пользователь один раз в таблице пользователей; заказ на пользователя не больше одного.
orders_match_sessions  — заказы сходятся с журналом по сессии, пользователю, группе и сумме; группа сессии — с назначением.
cluster_structure      — сводка размеров пересчитывается из таблицы пользователей; сумма размеров равна чистым строкам журнала.
srm_ok                 — p-value SRM по кластерам (пользователям) не ниже порога плана; по сессиям вердикт тот же.
"""
import numpy as np

# counts_consistent
assert rows_after_dups == rows_raw - dup_rows, "counts_consistent: строки после дублей не сходятся"
assert rows_clean == rows_after_dups - both_rows, "counts_consistent: строки после исключения кластеров не сходятся"
assert not events.duplicated().any(), "counts_consistent: в журнале остались точные дубли строк"
assert users["group"].isin(["A", "B"]).all() and events["user_id"].isin(users["user_id"]).all(), \
    "counts_consistent: пользователь журнала без строки в таблице кластеров"
assert not set(events["user_id"]) & set(bad_users), "counts_consistent: исключённый кластер остался в журнале"

# one_row_per_user
assert users["user_id"].is_unique, "one_row_per_user: пользователь встречается в таблице кластеров больше одного раза"
assert assigned.index.is_unique, "one_row_per_user: пользователь встречается в назначениях больше одного раза"
assert max_orders_per_user <= 1, "one_row_per_user: у пользователя больше одного заказа — журнал не сходится с генератором"
assert n_users == n_a + n_b, "one_row_per_user: группы не складываются в число кластеров"

# orders_match_sessions
assert orders_link_bad == orders_without_session + sessions_without_order + orders_field_mismatch, \
    "orders_match_sessions: счётчик расхождений не складывается из составляющих"
assert orders_link_bad == 0 and mismatch_rows == 0 and missing_cells == 0, \
    "orders_match_sessions: журнал не сходится с назначениями или заказами — эффекты считать нельзя"
assert n_orders == int(users["order"].sum()) == int(events["order"].sum()), \
    "orders_match_sessions: число заказов не сходится с таблицей кластеров и журналом"

# cluster_structure
sizes_check = users["sessions"].to_numpy(dtype=float)
assert n_clusters == n_users and int(sizes_check.sum()) == n_sessions == rows_clean, \
    "cluster_structure: число кластеров или сумма размеров не сходится с чистым журналом"
assert abs(m_bar - float(sizes_check.mean())) < 1e-9, "cluster_structure: средний размер пересчитан неверно"
assert abs(cluster_cv - float(sizes_check.std(ddof=0) / sizes_check.mean())) < 1e-9, "cluster_structure: CV размеров пересчитан неверно"
assert cluster_min == int(sizes_check.min()) and cluster_max == int(sizes_check.max()), "cluster_structure: крайние размеры не те"
assert clusters_gt1 == int((sizes_check > 1).sum()) == users_a_multi + users_b_multi, "cluster_structure: число кластеров с несколькими сессиями не сходится"
assert users_1_session + users_2_sessions + users_3_sessions == n_clusters, "cluster_structure: распределение размеров не складывается в число кластеров"
assert cluster_max == 3, "cluster_structure: распределение размеров уходит за три сессии — таблица распределения неполна"
assert m_bar > 1.0, "cluster_structure: кластеров с несколькими наблюдениями нет — практике нечего показывать"

# srm_ok
assert srm_pvalue >= srm_threshold and srm_verdict == "сплит в норме", "srm_ok: сплит по кластерам не проходит — эффекты не считаются"
assert abs(share_b_hat - n_b / n_users) < 1e-12, "srm_ok: доля группы B не сходится со счётчиками"
assert sessions_a + sessions_b == n_sessions, "srm_ok: сессии групп не складываются в число наблюдений"
assert srm_pvalue_sessions >= srm_threshold and srm_verdict_sessions == "сплит в норме", \
    "srm_ok: вердикт SRM по наблюдениям расходится с вердиктом по кластерам"
print("L1: счётчики сходятся, кластер один раз в таблице с одной группой, заказы сходятся с журналом, размеры пересчитаны, "
      "SRM в норме по кластерам и по наблюдениям")
