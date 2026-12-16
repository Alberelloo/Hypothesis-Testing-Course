"""Машинные проверки шага K2 «Сопоставимость групп, платформы и контрольная метрика» — каркас p3-offline, тип шага estimate.

platform_balance_ok        — доли и PSI пересчитаны из таблицы, PSI ниже порога, вывод согласован с числами.
platform_effects_match_key — эффекты по платформам пересчитываются, перевзвешенный эффект согласован с общим.
guardrail_follows_rule     — эффект и верхняя граница контрольной метрики совпадают с ключом, вердикт следует правилу плана.
itt_matches_key            — основная оценка ITT совпадает с ключом, исключение по ошибке оплаты пересчитано верно.
"""
truth = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
obs = truth["observed"]
verdict = truth["verdict"]

# platform_balance_ok
assert abs(mobile_a - float((group_a["platform"] == "mobile").mean())) < 1e-12, "platform_balance_ok: доля mobile в A пересчитана неверно"
assert abs(mobile_b - float((group_b["platform"] == "mobile").mean())) < 1e-12, "platform_balance_ok: доля mobile в B пересчитана неверно"
psi_check = 0.0
for plat in ("mobile", "desktop"):
    pa = float((group_a["platform"] == plat).mean())
    pb = float((group_b["platform"] == plat).mean())
    if pa > 0.0 and pb > 0.0:
        psi_check += (pb - pa) * math.log(pb / pa)
assert abs(psi - psi_check) < 1e-12, "platform_balance_ok: PSI пересчитан неверно"
assert abs(psi_threshold - 0.1) < 1e-12, "platform_balance_ok: порог PSI не равен объявленному"
assert psi < psi_threshold, "platform_balance_ok: платформа несбалансирована — PSI выше порога"
assert balance_phrase.startswith("платформа сбалансирована"), "platform_balance_ok: вывод не согласован с PSI"
assert int((group_a["platform"] == "mobile").sum() + (group_a["platform"] == "desktop").sum()) == n_a, "platform_balance_ok: платформы группы A не покрывают таблицу"
assert int((group_b["platform"] == "mobile").sum() + (group_b["platform"] == "desktop").sum()) == n_b, "platform_balance_ok: платформы группы B не покрывают таблицу"

# platform_effects_match_key
assert len(platform_table) == platforms == 2, "platform_effects_match_key: число платформ не равно двум"
for plat in ("mobile", "desktop"):
    a = group_a[group_a["platform"] == plat]
    b = group_b[group_b["platform"] == plat]
    res_plat = z_test_props(int(a["order"].sum()), int(len(a)), int(b["order"].sum()), int(len(b)), alpha)
    assert abs(float(plat_effects[plat]["effect"]) - float(res_plat["effect"])) < 1e-12, "platform_effects_match_key: эффект платформы не пересчитывается"
    assert abs(float(plat_effects[plat]["p_value"]) - float(res_plat["p_value"])) < 1e-12, "platform_effects_match_key: p-value платформы не пересчитан"
assert set(platform_table["платформа"]) == {"mobile", "desktop"}, "platform_effects_match_key: состав платформ не mobile и desktop"
weight_share = users["platform"].value_counts(normalize=True)
weighted_check = 0.0
for plat in weight_share.index:
    weighted_check += float(weight_share[plat]) * float(plat_effects[str(plat)]["effect"])
assert abs(weighted_effect - weighted_check) < 1e-12, "platform_effects_match_key: перевзвешенный эффект пересчитан неверно"
assert abs(weighted_gap - (weighted_effect - float(primary["effect"]))) < 1e-12, "platform_effects_match_key: разрыв перевзвешенного и общего эффекта пересчитан неверно"
assert abs(weighted_effect - float(primary["effect"])) < 1e-3, "platform_effects_match_key: перевзвешенный эффект расходится с общим"
assert platform_effect_min <= platform_effect_max and platform_effect_min <= float(primary["effect"]) <= platform_effect_max, "platform_effects_match_key: общий эффект вне диапазона платформенных"
assert 0.0 <= platform_p_max <= 1.0, "platform_effects_match_key: p-value по платформам вне [0, 1]"

# guardrail_follows_rule
assert abs(guard_effect - obs["effect_guard"]) < 1e-9, "guardrail_follows_rule: эффект контрольной метрики не совпадает с ключом"
assert abs(guard_upper - obs["ni_upper"]) < 1e-9, "guardrail_follows_rule: верхняя граница не совпадает с ключом"
assert abs(guard_p - obs["p_guard_one_sided"]) < 1e-9, "guardrail_follows_rule: p-value теста на вред не совпадает с ключом"
assert abs(guard_a_rate - obs["guard_a"]) < 1e-9 and abs(guard_b_rate - obs["guard_b"]) < 1e-9, "guardrail_follows_rule: доли ошибок оплаты не совпадают с ключом"
assert ni["proven"] == verdict["ni_proven"] == obs["ni_proven"], "guardrail_follows_rule: вердикт неухудшения не совпадает с ключом"
assert ni_verdict == ("неухудшение доказано" if ni["proven"] else "неухудшение не доказано"), "guardrail_follows_rule: текст вердикта не согласован с проверкой"
assert abs(float(plan["ni_margin"]) - 0.0005) < 1e-12, "guardrail_follows_rule: граница неухудшения не из плана"
assert ni["proven"] == (ni["upper"] <= float(plan["ni_margin"])), "guardrail_follows_rule: вердикт не следует правилу верхней границы"

# itt_matches_key
assert abs(float(primary["effect"]) - obs["effect_primary"]) < 1e-9, "itt_matches_key: ITT-эффект не совпадает с ключом"
excl_a = group_a[group_a["payment_error"] == 0]
excl_b = group_b[group_b["payment_error"] == 0]
excl_check = z_test_props(int(excl_a["order"].sum()), int(len(excl_a)),
                          int(excl_b["order"].sum()), int(len(excl_b)), alpha)
assert abs(effect_excl - float(excl_check["effect"])) < 1e-12, "itt_matches_key: эффект без пострадавших пересчитан неверно"
assert n_excl == len(users) - len(excl_a) - len(excl_b) == int(group_a["payment_error"].sum() + group_b["payment_error"].sum()), "itt_matches_key: число исключённых не равно числу ошибок оплаты"
assert "ITT" in itt_phrase, "itt_matches_key: основная оценка не названа ITT"
print("K2: платформа сбалансирована по PSI, эффекты по платформам и перевзвешивание согласованы, контрольная метрика "
      "совпадает с ключом и вердиктом, ITT-эффект совпадает с ключом")
