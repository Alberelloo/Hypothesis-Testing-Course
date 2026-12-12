"""Машинные проверки шага K1 «Качество данных и SRM» — каркас p2-checkout (инварианты результата, ADR 0043 D3).

КОНТРАКТ (ENV-34a): реализация — 34b/34c-П2 (сделана в ENV-34b). Ожидаемые значения проверка берёт из ключа
кейса (`data/truth.json`) и плана, а не из литералов в коде; провал падает с сообщением инварианта.

  counts_match_key            — счётчики строк до и после каждого правила очистки совпадают с ключом кейса;
  srm_ok                      — p-value SRM против сплита плана не ниже единого порога курса.
"""

# Проверка шага K1 — сверка с ключом кейса; допуск — накопленная ошибка округления.
truth = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
key = truth["counts"]
names = ("rows_raw", "rows_after_dups", "users_excluded", "rows_clean", "both_rows", "mismatch_rows", "n_a", "n_b")
got = (rows_raw, rows_after_dups, users_excluded, rows_clean, both_rows, mismatch_rows, n_a, n_b)
assert got == tuple(key[name] for name in names), \
    f"counts_match_key: счётчики очистки разошлись с ключом: {dict(zip(names, got))}"
assert len(assign[assign["user_id"].isin(events["user_id"])]) == events["user_id"].nunique(), \
    "counts_match_key: у пользователя после очистки должно быть ровно одно назначение"
assert missing_cells == 0, "counts_match_key: в ключевых полях остались пропуски"
assert abs(srm_pvalue - truth["observed"]["srm_pvalue"]) <= 1e-6, \
    "counts_match_key: p-value SRM разошёлся с ключом"
assert srm_pvalue >= plan["srm_threshold"], \
    "srm_ok: доли групп расходятся со сплитом плана — эффекты не считаются, пока не найдена причина"
print("K1: счётчики очистки и SRM совпадают с ключом")
