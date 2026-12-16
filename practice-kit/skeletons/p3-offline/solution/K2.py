"""Эталон шага K2 «Сопоставимость групп, платформы и контрольная метрика» — каркас p3-offline, тип шага estimate.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: таблица «пользователь × группа» (L1), эффект и интервал (K1), граница неухудшения из плана (D1).
Артефакт: таблица баланса, таблица эффектов по платформам, таблица устойчивости с контрольной метрикой.
Инструменты: z_test_props, ni_test.
Проверки: check/K2.py — platform_balance_ok, platform_effects_match_key, guardrail_follows_rule, itt_matches_key.
"""
NUMBERS = (
    "mobile_a",
    "mobile_b",
    "psi",
    "psi_threshold",
    "balance_phrase",
    "platforms",
    "platform_effect_min",
    "platform_effect_max",
    "platform_p_max",
    "weighted_effect",
    "weighted_gap",
    "guard_a_rate",
    "guard_b_rate",
    "guard_effect",
    "guard_upper",
    "guard_p",
    "ni_verdict",
    "effect_excl",
    "n_excl",
    "itt_phrase",
)

platforms_order = ["mobile", "desktop"]
a_share = group_a["platform"].value_counts(normalize=True).reindex(platforms_order, fill_value=0.0)
b_share = group_b["platform"].value_counts(normalize=True).reindex(platforms_order, fill_value=0.0)
mobile_a = publish("mobile_a", float(a_share["mobile"]), "f4")
mobile_b = publish("mobile_b", float(b_share["mobile"]), "f4")
psi_value = 0.0
for plat in platforms_order:
    pa = float(a_share[plat])
    pb = float(b_share[plat])
    if pa > 0.0 and pb > 0.0:
        psi_value += (pb - pa) * math.log(pb / pa)
psi = publish("psi", float(psi_value), "p3")
psi_threshold = publish("psi_threshold", 0.1, "f2")
if psi < psi_threshold:
    balance_phrase = "платформа сбалансирована: PSI ниже порога"
else:
    balance_phrase = "дисбаланс платформы: PSI выше порога"
publish("balance_phrase", balance_phrase, "str")

# Эффект по платформам и перевзвешивание по доле платформ в выборке
platform_rows = []
plat_effects = {}
for plat in platforms_order:
    a = group_a[group_a["platform"] == plat]
    b = group_b[group_b["platform"] == plat]
    res_plat = z_test_props(int(a["order"].sum()), int(len(a)), int(b["order"].sum()), int(len(b)), alpha)
    plat_effects[plat] = res_plat
    platform_rows.append({"платформа": plat, "A": int(len(a)), "B": int(len(b)),
                          "заказы A": int(a["order"].sum()), "заказы B": int(b["order"].sum()),
                          "эффект": float(res_plat["effect"]), "p-value": float(res_plat["p_value"])})
platform_table = pd.DataFrame(platform_rows)
platforms = publish("platforms", len(platform_rows), "int")
platform_effect_min = publish("platform_effect_min",
                              float(platform_table["эффект"].min()), "pp2")
platform_effect_max = publish("platform_effect_max",
                              float(platform_table["эффект"].max()), "pp2")
platform_p_max = publish("platform_p_max", float(platform_table["p-value"].max()), "p3")
weight_share = users["platform"].value_counts(normalize=True)
weighted = 0.0
for plat in weight_share.index:
    weighted += float(weight_share[plat]) * float(plat_effects[str(plat)]["effect"])
weighted_effect = publish("weighted_effect", float(weighted), "pp2")
weighted_gap = publish("weighted_gap", float(weighted - float(primary["effect"])), "f8")

# Контрольная метрика: неухудшение по одностороннему интервалу уровня 1 − alpha
g_a = int(group_a["payment_error"].sum())
g_b = int(group_b["payment_error"].sum())
ni = ni_test(g_a, n_a, g_b, n_b, float(plan["ni_margin"]), alpha)
harm = z_test_props(g_a, n_a, g_b, n_b, alpha, alternative="greater")
guard_a_rate = publish("guard_a_rate", float(ni["p_a"]), "pct2")
guard_b_rate = publish("guard_b_rate", float(ni["p_b"]), "pct2")
guard_effect = publish("guard_effect", float(ni["effect"]), "pp3")
guard_upper = publish("guard_upper", float(ni["upper"]), "pp3")
guard_p = publish("guard_p", float(harm["p_value"]), "p3")
ni_verdict = publish("ni_verdict", "неухудшение доказано" if ni["proven"] else "неухудшение не доказано", "str")

# ITT — по всем назначенным; исключение пользователей с ошибкой оплаты — признак после воздействия
excl_a = group_a[group_a["payment_error"] == 0]
excl_b = group_b[group_b["payment_error"] == 0]
excl = z_test_props(int(excl_a["order"].sum()), int(len(excl_a)),
                    int(excl_b["order"].sum()), int(len(excl_b)), alpha)
effect_excl = publish("effect_excl", float(excl["effect"]), "pp2")
n_excl = publish("n_excl", int(len(users) - len(excl_a) - len(excl_b)), "int")
itt_phrase = "основная оценка — ITT по всем назначенным; исключение пользователей с ошибкой оплаты — признак после воздействия и основной оценкой быть не может"
publish("itt_phrase", itt_phrase, "str")

balance_table = pd.DataFrame([
    {"платформа": "mobile", "A": int((group_a["platform"] == "mobile").sum()),
     "B": int((group_b["platform"] == "mobile").sum()),
     "доля A": f"{a_share['mobile']:.4f}", "доля B": f"{b_share['mobile']:.4f}", "PSI": f"{psi:.3g}",
     "порог": f"{psi_threshold:.2f}", "вывод": balance_phrase},
    {"платформа": "desktop", "A": int((group_a["platform"] == "desktop").sum()),
     "B": int((group_b["platform"] == "desktop").sum()),
     "доля A": f"{a_share['desktop']:.4f}", "доля B": f"{b_share['desktop']:.4f}", "PSI": f"{psi:.3g}",
     "порог": f"{psi_threshold:.2f}", "вывод": balance_phrase},
])
platform_table_out = platform_table.copy()
platform_table_out["перевзвешенный"] = weighted_effect
platform_table_out["общий"] = float(primary["effect"])
stability_table = pd.DataFrame([
    {"сценарий": "ITT (все назначенные)", "эффект": f"{primary['effect']:.4f}",
     "интервал": f"[{primary['ci'][0]:.4f}; {primary['ci'][1]:.4f}]", "вывод": "основная оценка"},
    {"сценарий": "исключены пользователи с ошибкой оплаты", "эффект": f"{excl['effect']:.4f}",
     "интервал": f"[{excl['ci'][0]:.4f}; {excl['ci'][1]:.4f}]", "вывод": itt_phrase},
    {"сценарий": "контрольная метрика: доля ошибок оплаты", "эффект": f"{ni['effect']:.4f}",
     "интервал": f"верхняя граница {ni['upper']:.4f} против {plan['ni_margin']:.4f}", "вывод": ni_verdict},
])
print(f"K2: платформа mobile A {a_share['mobile']:.4f}, B {b_share['mobile']:.4f}, PSI {psi:.3g} при пороге {psi_threshold:.2f}; "
      f"эффект по платформам {platform_effect_min:.4f}…{platform_effect_max:.4f}, перевзвешенный {weighted:.4f} против общего "
      f"{primary['effect']:.4f}; ITT {primary['effect']:.4f} против исключения {excl['effect']:.4f} (исключено {n_excl}); "
      f"контрольная метрика: верхняя граница {ni['upper']:.4f} против {plan['ni_margin']:.4f} — {ni_verdict}")
balance_table, platform_table_out, stability_table
