"""Эталон шага K1 «Эффект, разложение выручки и окупаемость» — каркас p3-offline, тип шага estimate.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: таблица «пользователь × группа» (L1), порог окупаемости из плана (D1).
Артефакт: таблица эффекта, таблица разложения выручки, таблица окупаемости.
Инструменты: z_test_props, z_test_means.
Проверки: check/K1.py — effect_matches_key, decomposition_consistent, payback_rule.
"""
NUMBERS = (
    "effect_primary",
    "relative_primary",
    "ci_primary",
    "p_primary",
    "se_primary",
    "p_a_hat",
    "p_b_hat",
    "aov_a",
    "aov_b",
    "aov_effect",
    "aov_relative",
    "aov_ci",
    "p_aov",
    "rev_a",
    "rev_b",
    "rev_effect",
    "rev_relative",
    "rev_ci",
    "p_rev",
    "rel_traffic",
    "rel_check",
    "decomp_gap",
    "ci_low",
    "payback_ok",
    "payback_phrase",
)

group_a = users[users["group"] == "A"]
group_b = users[users["group"] == "B"]
n_a = int(len(group_a))
n_b = int(len(group_b))
x_a = int(group_a["order"].sum())
x_b = int(group_b["order"].sum())

# Эффект основной метрики: разность долей по единице анализа
primary = z_test_props(x_a, n_a, x_b, n_b, alpha)
effect_primary = publish("effect_primary", float(primary["effect"]), "pp2")
relative_primary = publish("relative_primary", float(primary["relative"]), "pct1")
ci_primary = publish("ci_primary", (float(primary["ci"][0]), float(primary["ci"][1])), "ci:pp2")
p_primary = publish("p_primary", float(primary["p_value"]), "p3")
se_primary = publish("se_primary", float(primary["se"]), "pp2")
p_a_hat = publish("p_a_hat", float(primary["p_a"]), "pct2")
p_b_hat = publish("p_b_hat", float(primary["p_b"]), "pct2")

# Средний чек среди покупателей
buyers_a = group_a.loc[group_a["order"] == 1, "revenue"].to_numpy(dtype=float)
buyers_b = group_b.loc[group_b["order"] == 1, "revenue"].to_numpy(dtype=float)
aov = z_test_means(float(buyers_a.mean()), float(buyers_a.var(ddof=1)), int(len(buyers_a)),
                   float(buyers_b.mean()), float(buyers_b.var(ddof=1)), int(len(buyers_b)), alpha)
aov_a = publish("aov_a", float(aov["mean_a"]), "f1")
aov_b = publish("aov_b", float(aov["mean_b"]), "f1")
aov_effect = publish("aov_effect", float(aov["effect"]), "f1")
aov_relative = publish("aov_relative", float(aov["relative"]), "pct1")
aov_ci = publish("aov_ci", (float(aov["ci"][0]), float(aov["ci"][1])), "ci:f1")
p_aov = publish("p_aov", float(aov["p_value"]), "p3")

# Выручка на пользователя и разложение: выручка = конверсия × средний чек
rev_a_values = group_a["revenue"].to_numpy(dtype=float)
rev_b_values = group_b["revenue"].to_numpy(dtype=float)
rev = z_test_means(float(rev_a_values.mean()), float(rev_a_values.var(ddof=1)), int(len(rev_a_values)),
                   float(rev_b_values.mean()), float(rev_b_values.var(ddof=1)), int(len(rev_b_values)), alpha)
rev_a = publish("rev_a", float(rev["mean_a"]), "f1")
rev_b = publish("rev_b", float(rev["mean_b"]), "f1")
rev_effect = publish("rev_effect", float(rev["effect"]), "f1")
rev_relative = publish("rev_relative", float(rev["relative"]), "pct1")
rev_ci = publish("rev_ci", (float(rev["ci"][0]), float(rev["ci"][1])), "ci:f1")
p_rev = publish("p_rev", float(rev["p_value"]), "p3")
rel_traffic = publish("rel_traffic", float(primary["relative"]), "pct1")
rel_check = publish("rel_check", float(aov["relative"]), "pct1")
decomp_gap = publish("decomp_gap",
                     float(rev["relative"] - ((1.0 + primary["relative"]) * (1.0 + aov["relative"]) - 1.0)),
                     "f8")

# Окупаемость: порог из плана (publish breakeven — шаг D1), сравниваем нижнюю границу интервала с порогом
ci_low = publish("ci_low", float(primary["ci"][0]), "pp2")
if ci_low > breakeven:
    payback_ok = "да"
    payback_phrase = "нижняя граница интервала выше порога окупаемости — окупаемость доказана"
elif float(primary["effect"]) > breakeven:
    payback_ok = "нет"
    payback_phrase = "точечная оценка выше порога окупаемости, но нижняя граница интервала ниже — окупаемость не доказана"
else:
    payback_ok = "нет"
    payback_phrase = "точечная оценка ниже порога окупаемости — окупаемость не доказана"
publish("payback_ok", payback_ok, "str")
publish("payback_phrase", payback_phrase, "str")

effect_table = pd.DataFrame([
    {"метрика": "конверсия в заказ", "A": f"{primary['p_a']:.4f}", "B": f"{primary['p_b']:.4f}",
     "эффект": f"{primary['effect']:.4f}", "SE": f"{primary['se']:.4f}",
     "интервал": f"[{primary['ci'][0]:.4f}; {primary['ci'][1]:.4f}]", "p-value": f"{primary['p_value']:.4g}"},
    {"метрика": "выручка на пользователя", "A": f"{rev['mean_a']:.1f}", "B": f"{rev['mean_b']:.1f}",
     "эффект": f"{rev['effect']:.1f}", "SE": f"{rev['se']:.1f}",
     "интервал": f"[{rev['ci'][0]:.1f}; {rev['ci'][1]:.1f}]", "p-value": f"{rev['p_value']:.4g}"},
    {"метрика": "средний чек покупателя", "A": f"{aov['mean_a']:.1f}", "B": f"{aov['mean_b']:.1f}",
     "эффект": f"{aov['effect']:.1f}", "SE": f"{aov['se']:.1f}",
     "интервал": f"[{aov['ci'][0]:.1f}; {aov['ci'][1]:.1f}]", "p-value": f"{aov['p_value']:.4g}"},
])
decomp_table = pd.DataFrame([
    {"часть": "конверсия (трафик)", "относительный эффект": f"{primary['relative']:.4%}",
     "интервал": f"[{primary['ci'][0] / primary['p_a']:.4%}; {primary['ci'][1] / primary['p_a']:.4%}]"},
    {"часть": "средний чек (чек)", "относительный эффект": f"{aov['relative']:.4%}",
     "интервал": f"[{aov['ci'][0] / aov['mean_a']:.4%}; {aov['ci'][1] / aov['mean_a']:.4%}]"},
    {"часть": "выручка на пользователя", "относительный эффект": f"{rev['relative']:.4%}",
     "интервал": f"[{rev['ci'][0] / rev['mean_a']:.4%}; {rev['ci'][1] / rev['mean_a']:.4%}]"},
    {"часть": "невязка разложения", "относительный эффект": f"{rev['relative'] - ((1.0 + primary['relative']) * (1.0 + aov['relative']) - 1.0):.2e}",
     "интервал": "—"},
])
payback_table = pd.DataFrame([
    {"величина": "точечная оценка эффекта", "значение": f"{primary['effect']:.4f}"},
    {"величина": "нижняя граница интервала", "значение": f"{primary['ci'][0]:.4f}"},
    {"величина": "порог окупаемости (MDE плана)", "значение": f"{breakeven:.4f}"},
    {"величина": "вывод", "значение": payback_phrase},
])
print(f"K1: эффект конверсии {primary['effect']:.4f} [{primary['ci'][0]:.4f}; {primary['ci'][1]:.4f}], "
      f"p {primary['p_value']:.3g}; разложение: конверсия {primary['relative']:.4%} × чек {aov['relative']:.4%} = "
      f"выручка {rev['relative']:.4%} (невязка {decomp_gap:.2e}); порог окупаемости {breakeven:.4f}; {payback_ok}: {payback_phrase}")
effect_table, decomp_table, payback_table
