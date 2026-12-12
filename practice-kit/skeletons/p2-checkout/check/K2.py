"""Машинные проверки шага K2 «Эффект и роли метрик» — каркас p2-checkout (инварианты результата, ADR 0043 D3).

КОНТРАКТ (ENV-34a): реализация — 34b/34c-П2 (сделана в ENV-34b). Ожидаемые значения проверка берёт из ключа
кейса (`data/truth.json`), а не из литералов в коде; провал падает с сообщением инварианта.

  effect_primary_within       — эффект по основной метрике совпадает с ключом в пределах накапливаемой ошибки округления;
  ci_primary_within           — доверительный интервал основной метрики совпадает с ключом в пределах накапливаемой ошибки округления;
  guardrail_one_sided_within  — p-value одностороннего теста на вред по контрольной метрике совпадает с ключом;
  ni_verdict_matches_key      — вердикт проверки неухудшения по границе из плана совпадает с ключом.
"""

# Проверка шага K2 — сверка с ключом кейса; допуск — накопленная ошибка округления.
truth = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
key = truth["observed"]
assert abs(effect_primary - key["effect_primary"]) <= 1e-6, \
    "effect_primary_within: эффект основной метрики разошёлся с ключом"
assert all(abs(a - b) <= 1e-6 for a, b in zip(ci_primary, key["ci_primary"])), \
    "ci_primary_within: доверительный интервал основной метрики разошёлся с ключом"
assert abs(p_primary - key["p_primary"]) <= 1e-6, "effect_primary_within: p-value основной метрики разошёлся с ключом"
assert abs(p_guard_one_sided - key["p_guard_one_sided"]) <= 1e-6, \
    "guardrail_one_sided_within: p-value одностороннего теста на вред разошёлся с ключом"
assert abs(ni_upper - key["ni_upper"]) <= 1e-6 and abs(ni_p - key["ni_p"]) <= 1e-6, \
    "guardrail_one_sided_within: интервал и p-value неухудшения разошлись с ключом"
assert ni["proven"] == truth["verdict"]["ni_proven"] == (ni_upper <= plan["ni_margin"]), \
    "ni_verdict_matches_key: вердикт неухудшения разошёлся с ключом или с границей плана"
assert abs(p_secondary_holm - min(1.0, key["p_secondary"] * family)) <= 1e-6, \
    "effect_primary_within: p-value вторичной метрики разошёлся с ключом"
print("K2: оценки по ролям метрик совпадают с ключом")
