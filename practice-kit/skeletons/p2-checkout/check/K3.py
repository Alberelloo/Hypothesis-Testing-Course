"""Машинные проверки шага K3 «Отчёт владельцу» — каркас p2-checkout (инварианты результата, ADR 0043 D3).

КОНТРАКТ (ENV-34a): реализация — 34b/34c-П2 (сделана в ENV-34b). Ожидаемые значения проверка берёт из ключа
кейса (`data/truth.json`), а не из литералов в коде; провал падает с сообщением инварианта.

  report_table_matches_key    — таблица отчёта совпадает с оценками ключа по каждой метрике;
  decision_follows_rule       — решение совпадает с тем, что даёт правило плана на числах кейса.
"""

# Проверка шага K3 — таблица отчёта и решение против ключа кейса.
truth = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
key = truth["observed"]
row = report_table.iloc[0]
got = tuple(row[c] for c in ("A", "B", "эффект", "нижняя", "верхняя", "p-value"))
expected = (key["p_a"], key["p_b"], key["effect_primary"], key["ci_primary"][0], key["ci_primary"][1],
            key["p_primary"])
assert all(abs(a - b) <= 1e-6 for a, b in zip(got, expected)), \
    "report_table_matches_key: строка основной метрики разошлась с ключом"
row = report_table.iloc[2]
assert abs(row["p-value"] - key["p_guard_one_sided"]) <= 1e-6 and abs(row["верхняя"] - key["ni_upper"]) <= 1e-6, \
    "report_table_matches_key: строка контрольной метрики разошлась с ключом"
assert abs(row["B"] - key["guard_b"]) <= 1e-6 and abs(row["A"] - key["guard_a"]) <= 1e-6, \
    "report_table_matches_key: доли групп контрольной метрики разошлись с ключом"
assert abs(effect_primary_daily - key["effect_primary_daily"]) <= 1e-6, \
    "report_table_matches_key: эффект в единицах владельца разошёлся с ключом"
assert decision == truth["verdict"]["decision"], \
    "decision_follows_rule: решение не совпадает с правилом плана на числах кейса"
print("K3: таблица отчёта и решение совпадают с ключом")
