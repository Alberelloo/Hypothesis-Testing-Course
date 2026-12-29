"""Машинные проверки шага L1 «Данные: очистка журнала заказов и население теста» — каркас p1-clt-delta,
тип data-prep.

counts_consistent        — счётчики трёх файлов до и после очистки сходятся; посетители = A + B.
one_row_per_visitor      — в очищенном населении один посетитель — одна строка; дублей и посетителей из обеих
                           групп не осталось; у посетителя одна регистрация и один первый заказ.
orders_match_log         — заказы сходятся с журналом по пользователю, числу и сумме; первый заказ — самый ранний.
prepaid_matches_threshold — prepaid согласован с порогом группы на всех очищенных строках.
"""
KEY = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
OBS = KEY["observed"]
COUNTS = KEY["counts"]

# counts_consistent
assert visitors_raw == len(visitors_raw_df) == visitors_clean + 2 * both_group_visitors, \
    "counts_consistent: посетители до и после очистки не сходятся"
assert visitors_clean == n_a + n_b == len(visitors_ok) == COUNTS["visitors_rows_clean"], \
    "counts_consistent: посетители не равны сумме групп или не совпадают с ключом"
assert (n_a, n_b) == (COUNTS["n_a"], COUNTS["n_b"]), "counts_consistent: размеры групп не совпадают с ключом"
assert both_group_visitors == COUNTS["both_group_visitors"], "counts_consistent: двойные группы не совпадают с ключом"
both_users = users_raw_df[users_raw_df["visitor_id"].isin(both_ids)]
assert users_raw == len(users_raw_df) == users_new + users_existing + len(both_users), \
    "counts_consistent: пользователи не распадаются на новые, существующие и исключённых"
assert users_new == COUNTS["users_new_clean"] and users_existing == COUNTS["users_existing"], \
    "counts_consistent: новые или существующие пользователи не совпадают с ключом"
assert users_new == int(visitor_level["registered"].sum()), \
    "counts_consistent: зарегистрировавшиеся не равны числу новых пользователей в окне"
assert orders_raw == len(orders_raw_df) == dup_rows + orders_after_dups, \
    "counts_consistent: строки заказов до и после удаления дублей не сходятся"
assert orders_clean == first_orders + repeat_orders + existing_orders, \
    "counts_consistent: первые, повторные и существующие не складываются в очищенный журнал"
assert first_orders == OBS["x_a"] + OBS["x_b"] == COUNTS["first_orders"], \
    "counts_consistent: число первых заказов не совпадает с ключом"
assert repeat_orders == COUNTS["repeat_orders"] and existing_orders == COUNTS["existing_orders"], \
    "counts_consistent: повторные или существующие заказы не совпадают с ключом"
assert orders_clean == COUNTS["first_orders"] + COUNTS["repeat_orders"] + COUNTS["existing_orders"]
assert dup_rows == COUNTS["dup_rows"], "counts_consistent: дубли не совпадают с ключом"

# one_row_per_visitor
assert visitors_ok["visitor_id"].is_unique and not visitors_ok.duplicated().any(), \
    "one_row_per_visitor: в очищенном населении остались дубли или повторы посетителей"
assert not visitors_ok["visitor_id"].isin(both_ids).any(), "one_row_per_visitor: посетитель из обеих групп остался"
assert set(visitors_ok["group"]) <= {"A", "B"}, "one_row_per_visitor: группа вне A/B"
assert len(visitor_level) == visitors_clean == len(visitors_ok), "one_row_per_visitor: не один уровень на посетителя"
assert visitor_level["visitor_id"].is_unique, "one_row_per_visitor: посетитель не уникален в таблице анализа"
assert set(visitor_level["registered"]) <= {0, 1} and set(visitor_level["first_order"]) <= {0, 1}, \
    "one_row_per_visitor: признаки не бинарны"
assert int(visitor_level["first_order"].sum()) == first_orders == int((visitor_level["first_revenue"] > 0).sum()), \
    "one_row_per_visitor: первый заказ и его выручка не совпадают по счётчику"
assert float(visitor_level.loc[visitor_level["first_order"] == 0, "first_revenue"].abs().sum()) == 0.0, \
    "one_row_per_visitor: у посетителя без первого заказа есть выручка"
assert users_new_df["user_id"].is_unique and users_existing_df["user_id"].is_unique
assert not visitors_ok.duplicated("visitor_id").any()

# orders_match_log
assert not orders_dedup.duplicated().any(), "orders_match_log: в журнале остались точные дубли"
assert orders_clean == len(orders_ok), "orders_match_log: счётчик заказов не равен таблице"
assert len(orders_new) + len(orders_grp[orders_grp["user_id"].isin(existing_ids)]) == orders_clean, \
    "orders_match_log: заказы новых и существующих не складываются в очищенный журнал"
assert orders_new["user_id"].isin(new_ids).all(), "orders_match_log: в заказах новых есть чужой пользователь"
assert not orders_ok["user_id"].isin(set(users_raw_df.loc[users_raw_df["visitor_id"].isin(both_ids), "user_id"])).any(), \
    "orders_match_log: заказ исключённого посетителя остался в населении"
assert first_orders_df["user_id"].is_unique, "orders_match_log: у пользователя больше одного первого заказа"
assert set(first_orders_df["user_id"]) == set(orders_new["user_id"]), \
    "orders_match_log: не у всех покупателей найден первый заказ"
mins = orders_new.groupby("user_id")["order_date"].min()
assert (first_orders_df.set_index("user_id")["order_date"] == mins.loc[first_orders_df["user_id"]]).all(), \
    "orders_match_log: первый заказ не самый ранний"
assert repeat_orders == len(orders_new) - first_orders, "orders_match_log: повторные не равны остатку журнала"
assert (orders_ok["revenue"] > 0).all() and (orders_ok["items"] >= 1).all() and set(orders_ok["prepaid"]) <= {0, 1}, \
    "orders_match_log: значения заказа вне допустимых"

# prepaid_matches_threshold
assert prepaid_mismatches == 0, "prepaid_matches_threshold: prepaid расходится с порогом группы"
assert (orders_grp["prepaid"].to_numpy() == expected_prepaid).all(), \
    "prepaid_matches_threshold: есть строка, где prepaid не равен revenue ≥ порога"
assert set(orders_grp.loc[orders_grp["group"] == "B", "prepaid"]) <= {0, 1}
assert int(plan["threshold_a"]) > int(plan["threshold_b"]) > 0, "prepaid_matches_threshold: пороги не из плана"

print("L1: счётчики трёх файлов, один уровень на посетителя, первый заказ и prepaid проверены; SRM — на шаге A1")
