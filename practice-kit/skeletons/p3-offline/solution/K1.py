"""Эталон шага K1 «Эффект, окупаемость и устойчивость» — каркас p3-offline, тип estimate.

Входы: таблица «пользователь × группа» (L1), порог окупаемости и граница неухудшения (D1), доли и SE (A1).
Артефакт: таблица эффекта основной метрики в долях и в заказах в день, таблица окупаемости (нижняя граница
против порога), разложение выручки на пользователя (конверсия × средний чек покупателя), таблица устойчивости
(платформы, перевзвешивание, ITT против исключения ошибок оплаты), контрольная метрика, решение по правилу плана.
Части `# %%` — ячейки teacher-ноутбука; проверки — check/K1.py (исполняются на сборке).
"""
import math
from statistics import NormalDist

import pandas as pd

z_alpha = NormalDist().inv_cdf(1.0 - alpha / 2.0)

# %% Основная метрика: эффект, интервал и единицы владельца — заказы в день

NUMBERS = (
    "p_b", "effect_primary", "relative_primary", "se_primary", "ci_low", "ci_high", "p_primary", "z_primary",
    "effect_primary_daily", "effect_lb_daily", "breakeven_daily", "ci_low_margin", "n_payback", "n_payback_ratio",
    "payback_ok", "payback_phrase", "aov_a", "aov_b", "aov_effect", "aov_relative", "aov_ci", "p_aov", "rev_a",
    "rev_b", "rev_effect", "rev_relative", "rev_ci", "p_rev", "decomp_gap", "platform_effect_mobile",
    "platform_effect_desktop", "platform_ci_mobile", "platform_ci_desktop", "platform_overlap", "weighted_effect",
    "weighted_gap", "effect_excl", "n_excl", "guard_a", "guard_b", "effect_guard", "p_guard_one_sided", "ni_upper",
    "ni_p", "ni_verdict", "primary_ok", "decision", "decision_reason",
)

x_a = int(group_a["order"].sum())
x_b = int(group_b["order"].sum())
primary = z_test_props(x_a, n_a, x_b, n_b, alpha)
p_b = publish("p_b", primary["p_b"], "pct2")
effect_primary = publish("effect_primary", primary["effect"], "pp2")
relative_primary = publish("relative_primary", primary["relative"], "pct1")
se_primary = publish("se_primary", primary["se"], "pp2")
ci_primary = primary["ci"]
ci_low = publish("ci_low", ci_primary[0], "pp2")
ci_high = publish("ci_high", ci_primary[1], "pp2")
p_primary = publish("p_primary", primary["p_value"], "p3")
z_primary = publish("z_primary", primary["z"], "f2")
effect_primary_daily = publish("effect_primary_daily", effect_primary * users_per_day, "f1")
effect_lb_daily = publish("effect_lb_daily", ci_low * users_per_day, "f1")
breakeven_daily = publish("breakeven_daily", breakeven * users_per_day, "f1")

effect_table = pd.DataFrame([
    {"метрика": roles["primary"], "A": format_number(p_a, "pct2"), "B": format_number(p_b, "pct2"),
     "эффект B − A": format_number(effect_primary, "pp2"), "относительно": format_number(relative_primary, "pct1"),
     "интервал": format_number(ci_primary, "ci:pp2"), "p-value": format_number(p_primary, "p3")},
])
display(effect_table)

# %% Порог окупаемости: нижняя граница интервала против порога и объём, которым его можно доказать

ci_low_margin = publish("ci_low_margin", ci_low - breakeven, "pp2")
if effect_primary > breakeven:
    # При сохранении точечной оценки SE должна упасть до (эффект − порог) / z: объём растёт как (z·SE / разница)².
    n_payback = publish("n_payback", math.ceil(n_total * (z_alpha * se_primary / (effect_primary - breakeven)) ** 2), "int")
else:
    n_payback = publish("n_payback", 0, "int")        # точечная оценка не выше порога: объёмом не решается
n_payback_ratio = publish("n_payback_ratio", n_payback / n_total, "f2")
if ci_low >= breakeven:
    payback_ok, payback_phrase = "да", "нижняя граница интервала не ниже порога окупаемости — окупаемость доказана"
elif effect_primary > breakeven:
    payback_ok, payback_phrase = "нет", ("точечная оценка выше порога окупаемости, но нижняя граница интервала "
                                         "ниже — окупаемость не доказана")
else:
    payback_ok, payback_phrase = "нет", "точечная оценка не выше порога окупаемости — окупаемость не доказана"
payback_ok = publish("payback_ok", payback_ok, "str")
payback_phrase = publish("payback_phrase", payback_phrase, "str")

payback_table = pd.DataFrame([
    {"строка": "точечная оценка", "в долях": format_number(effect_primary, "pp2"),
     "в заказах в день": format_number(effect_primary_daily, "f1")},
    {"строка": "нижняя граница интервала", "в долях": format_number(ci_low, "pp2"),
     "в заказах в день": format_number(effect_lb_daily, "f1")},
    {"строка": "порог окупаемости", "в долях": format_number(breakeven, "pp2"),
     "в заказах в день": format_number(breakeven_daily, "f1")},
    {"строка": "запас нижней границы над порогом", "в долях": format_number(ci_low_margin, "pp2"),
     "в заказах в день": format_number(ci_low_margin * users_per_day, "f1")},
])
display(payback_table)

# %% Разложение выручки на пользователя: конверсия × средний чек покупателя

buyers_a = group_a.loc[group_a["order"] == 1, "revenue"].to_numpy(dtype=float)
buyers_b = group_b.loc[group_b["order"] == 1, "revenue"].to_numpy(dtype=float)
aov = z_test_means(float(buyers_a.mean()), float(buyers_a.var(ddof=1)), len(buyers_a),
                   float(buyers_b.mean()), float(buyers_b.var(ddof=1)), len(buyers_b), alpha)
aov_a = publish("aov_a", aov["mean_a"], "rub0")
aov_b = publish("aov_b", aov["mean_b"], "rub0")
aov_effect = publish("aov_effect", aov["effect"], "rub0")
aov_relative = publish("aov_relative", aov["relative"], "pct1")
aov_ci = publish("aov_ci", aov["ci"], "ci:f0")
p_aov = publish("p_aov", aov["p_value"], "p3")
rev_a_arr = group_a["revenue"].to_numpy(dtype=float)
rev_b_arr = group_b["revenue"].to_numpy(dtype=float)
rev = z_test_means(float(rev_a_arr.mean()), float(rev_a_arr.var(ddof=1)), len(rev_a_arr),
                   float(rev_b_arr.mean()), float(rev_b_arr.var(ddof=1)), len(rev_b_arr), alpha)
rev_a = publish("rev_a", rev["mean_a"], "rub0")
rev_b = publish("rev_b", rev["mean_b"], "rub0")
rev_effect = publish("rev_effect", rev["effect"], "rub0")
rev_relative = publish("rev_relative", rev["relative"], "pct1")
rev_ci = publish("rev_ci", rev["ci"], "ci:f0")
p_rev = publish("p_rev", rev["p_value"], "p3")
decomp_gap = publish("decomp_gap", rev["relative"] - ((1.0 + primary["relative"]) * (1.0 + aov["relative"]) - 1.0), "f8")

display(pd.DataFrame([
    {"слагаемое": roles["primary"], "A": format_number(p_a, "pct2"), "B": format_number(p_b, "pct2"),
     "эффект": format_number(effect_primary, "pp2"), "относительно": format_number(relative_primary, "pct1"),
     "интервал": format_number(ci_primary, "ci:pp2"), "p-value": format_number(p_primary, "p3")},
    {"слагаемое": roles["secondary"] + " покупателя", "A": aov_a, "B": aov_b, "эффект": aov_effect,
     "относительно": format_number(aov_relative, "pct1"), "интервал": format_number(aov_ci, "ci:f0") + " ₽",
     "p-value": format_number(p_aov, "p3")},
    {"слагаемое": "выручка на пользователя", "A": rev_a, "B": rev_b, "эффект": rev_effect,
     "относительно": format_number(rev_relative, "pct1"), "интервал": format_number(rev_ci, "ci:f0") + " ₽",
     "p-value": format_number(p_rev, "p3")},
]))

# %% Устойчивость: платформы, перевзвешивание по составу, ITT против исключения ошибок оплаты

platform_rows = []
plat_effects = {}
plat_cis = {}
for plat in platforms:
    a_p = group_a[group_a["platform"] == plat]
    b_p = group_b[group_b["platform"] == plat]
    r = z_test_props(int(a_p["order"].sum()), len(a_p), int(b_p["order"].sum()), len(b_p), alpha)
    plat_effects[plat] = r["effect"]
    plat_cis[plat] = r["ci"]
    platform_rows.append({"платформа": plat, "A": len(a_p), "B": len(b_p), "доля A": format_number(r["p_a"], "pct2"),
                          "доля B": format_number(r["p_b"], "pct2"), "эффект": format_number(r["effect"], "pp2"),
                          "интервал": format_number(r["ci"], "ci:pp2"), "p-value": format_number(r["p_value"], "p3")})
platform_table = pd.DataFrame(platform_rows)
platform_effect_mobile = publish("platform_effect_mobile", plat_effects["mobile"], "pp2")
platform_effect_desktop = publish("platform_effect_desktop", plat_effects["desktop"], "pp2")
platform_ci_mobile = publish("platform_ci_mobile", plat_cis["mobile"], "ci:pp2")
platform_ci_desktop = publish("platform_ci_desktop", plat_cis["desktop"], "ci:pp2")
platform_overlap = publish("platform_overlap", "пересекаются" if plat_cis["mobile"][0] <= plat_cis["desktop"][1]
                           and plat_cis["desktop"][0] <= plat_cis["mobile"][1] else "не пересекаются", "str")
weights = user_level["platform"].value_counts(normalize=True)
weighted_effect = publish("weighted_effect", sum(float(weights[p]) * plat_effects[p] for p in platforms), "pp2")
weighted_gap = publish("weighted_gap", weighted_effect - effect_primary, "f6")
excl_a = group_a[group_a["payment_error"] == 0]
excl_b = group_b[group_b["payment_error"] == 0]
excl = z_test_props(int(excl_a["order"].sum()), len(excl_a), int(excl_b["order"].sum()), len(excl_b), alpha)
effect_excl = publish("effect_excl", excl["effect"], "pp2")
n_excl = publish("n_excl", n_total - len(excl_a) - len(excl_b), "int")
display(platform_table)
display(pd.DataFrame([
    {"оценка": "ITT — все пользователи", "эффект": format_number(effect_primary, "pp2"),
     "интервал": format_number(ci_primary, "ci:pp2")},
    {"оценка": "исключены пользователи с ошибкой оплаты", "эффект": format_number(effect_excl, "pp2"),
     "интервал": format_number(excl["ci"], "ci:pp2")},
    {"оценка": "перевзвешивание по платформе", "эффект": format_number(weighted_effect, "pp2"),
     "интервал": "расхождение с ITT " + format_number(weighted_gap, "f6")},
]))

# %% Контрольная метрика: вред и неухудшение в границу плана

g_a = int(group_a["payment_error"].sum())
g_b = int(group_b["payment_error"].sum())
guard = ni_test(g_a, n_a, g_b, n_b, ni_margin, alpha)
guard_a = publish("guard_a", guard["p_a"], "pct2")
guard_b = publish("guard_b", guard["p_b"], "pct2")
effect_guard = publish("effect_guard", guard["effect"], "pp3")
p_guard_one_sided = publish("p_guard_one_sided", guard["p_harm"], "p3")
ni_upper = publish("ni_upper", guard["upper"], "pp3")
ni_p = publish("ni_p", guard["p_ni"], "p3")
ni_verdict = publish("ni_verdict", "доказано" if guard["proven"] else "не доказано", "str")

# %% Решение по правилу плана; таблица оценок

primary_ok = publish("primary_ok", "да" if p_primary < alpha and ci_low > 0.0 else "нет", "str")
ni_ok = "да" if guard["proven"] else "нет"
decision = publish("decision", apply_decision_rule_payback(primary, guard, breakeven, alpha), "decision")
decision_reason = publish("decision_reason",
                          f"значимость и интервал выше нуля — {primary_ok}; окупаемость по нижней границе — {payback_ok}; "
                          f"неухудшение контрольной метрики — {ni_ok}", "str")
estimates_table = pd.DataFrame([
    {"метрика": roles["primary"] + " (основная)", "A": format_number(p_a, "pct2"), "B": format_number(p_b, "pct2"),
     "эффект B − A": format_number(effect_primary, "pp2"), "интервал": format_number(ci_primary, "ci:pp2"),
     "p-value": format_number(p_primary, "p3"), "вердикт": payback_phrase},
    {"метрика": roles["secondary"] + " (вторичная)", "A": aov_a, "B": aov_b, "эффект B − A": aov_effect,
     "интервал": format_number(aov_ci, "ci:f0") + " ₽", "p-value": format_number(p_aov, "p3"),
     "вердикт": "интервал накрывает ноль" if aov["ci"][0] <= 0.0 <= aov["ci"][1] else "интервал не накрывает ноль"},
    {"метрика": roles["guard"] + " (контрольная)", "A": format_number(guard_a, "pct2"),
     "B": format_number(guard_b, "pct2"), "эффект B − A": format_number(effect_guard, "pp3"),
     "интервал": "верхняя граница " + format_number(ni_upper, "pp3") + " при границе плана " + format_number(ni_margin, "pp3"),
     "p-value": format_number(p_guard_one_sided, "p3"), "вердикт": "неухудшение " + ni_verdict},
    {"метрика": "решение по правилу плана", "A": "—", "B": "—", "эффект B − A": "—", "интервал": decision_reason,
     "p-value": "—", "вердикт": decision},
])
display(estimates_table)
