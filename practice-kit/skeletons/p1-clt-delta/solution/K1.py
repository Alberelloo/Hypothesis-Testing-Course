"""Эталон шага K1 «Эффект и доверительный интервал по двум метрикам» — каркас p1-clt-delta, тип шага estimate.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: очищенный журнал и таблица «пользователь × группа» (L1); дисперсии отношения по группам (A1); план.
Артефакт: таблица оценок (метрика, единица, A, B, эффект, ДИ, p-value) и таблица компонент дисперсии отношения.
Инструменты: z_test_props (доля).
Проверки: check/K1.py — counts_match_key, conversion_matches_key, delta_method_consistent,
ratio_effect_consistent, scenario_ratio_significant.
"""
NUMBERS = (
    "conv_a",
    "conv_b",
    "conv_effect",
    "conv_rel",
    "conv_se",
    "conv_p",
    "conv_ci_lo",
    "conv_ci_hi",
    "ratio_a",
    "ratio_b",
    "ratio_effect",
    "ratio_rel",
    "ratio_rel_ci_lo",
    "ratio_rel_ci_hi",
    "ratio_se",
    "ratio_p",
    "ratio_ci_lo",
    "ratio_ci_hi",
)

alpha = float(plan["alpha"])
u_a = users.loc[users["group"] == "A"]
u_b = users.loc[users["group"] == "B"]
x_a = int(u_a["orders"].sum())
x_b = int(u_b["orders"].sum())

# ---- Основная метрика: доля пользователей с заказом, z_test_props двух долей
primary = z_test_props(x_a, n_a, x_b, n_b, alpha)
conv_a = publish("conv_a", primary["p_a"], "pct2")
conv_b = publish("conv_b", primary["p_b"], "pct2")
conv_effect = publish("conv_effect", primary["effect"], "pp2")
conv_rel = publish("conv_rel", primary["relative"], "pct1")
conv_se = publish("conv_se", primary["se"], "pp2")
conv_p = publish("conv_p", primary["p_value"], "p5")
conv_ci_lo = publish("conv_ci_lo", primary["ci"][0], "pp2")
conv_ci_hi = publish("conv_ci_hi", primary["ci"][1], "pp2")

# ---- Отношение «выручка на сессию»: оценка и дисперсия — из шага A1 (дельта-метод по пользователям)
ratio_a = publish("ratio_a", r_a, "f1")
ratio_b = publish("ratio_b", r_b, "f1")
ratio_effect = publish("ratio_effect", r_b - r_a, "f1")
ratio_rel = publish("ratio_rel", r_b / r_a - 1.0, "pct2")
ratio_se = publish("ratio_se", math.sqrt(ratio_var_a + ratio_var_b), "f1")
ratio_z = (r_b - r_a) / ratio_se
ratio_p = publish("ratio_p", math.erfc(abs(ratio_z) / math.sqrt(2.0)), "p3")
ratio_ci_lo = publish("ratio_ci_lo", (r_b - r_a) - z_alpha * ratio_se, "f1")
ratio_ci_hi = publish("ratio_ci_hi", (r_b - r_a) + z_alpha * ratio_se, "f1")

# ---- Относительный эффект и его ДИ: второй шаг дельта-метода для h(r_A, r_B) = r_B / r_A
ratio_rel_var = (r_b ** 2 / r_a ** 4) * ratio_var_a + ratio_var_b / r_a ** 2
ratio_rel_se = math.sqrt(ratio_rel_var)
ratio_rel_ci_lo = publish("ratio_rel_ci_lo", (r_b / r_a - 1.0) - z_alpha * ratio_rel_se, "pct2")
ratio_rel_ci_hi = publish("ratio_rel_ci_hi", (r_b / r_a - 1.0) + z_alpha * ratio_rel_se, "pct2")

estimates = pd.DataFrame([
    {"метрика": metrics[0]["name"], "единица": metrics[0]["unit"],
     "A": format_number(conv_a, "pct2"), "B": format_number(conv_b, "pct2"),
     "эффект": format_number(conv_effect, "pp2"), "эффект, отн.": format_number(conv_rel, "pct1"),
     "ДИ": format_number((conv_ci_lo, conv_ci_hi), "ci:pp2"), "p-value": format_number(conv_p, "p5")},
    {"метрика": metrics[1]["name"], "единица": metrics[1]["unit"],
     "A": format_number(ratio_a, "f1") + " ₽", "B": format_number(ratio_b, "f1") + " ₽",
     "эффект": format_number(ratio_effect, "f1") + " ₽", "эффект, отн.": format_number(ratio_rel, "pct2"),
     "ДИ": format_number((ratio_ci_lo, ratio_ci_hi), "ci:f1") + " ₽", "p-value": format_number(ratio_p, "p3")},
])
ratio_components = pd.DataFrame([
    {"группа": "A", "n": n_ratio_a, "среднее X, ₽": format_number(mx_a, "f1"), "среднее Y, сессий": format_number(my_a, "f3"),
     "s_X²": format_number(sxx_a, "f0"), "s_Y²": format_number(syy_a, "f3"), "s_XY": format_number(sxy_a, "f2"),
     "r̂, ₽": format_number(r_a, "f1"), "Var(r̂)": format_number(ratio_var_a, "f1"), "SE(r̂)": format_number(se_ratio_a, "f2")},
    {"группа": "B", "n": n_ratio_b, "среднее X, ₽": format_number(mx_b, "f1"), "среднее Y, сессий": format_number(my_b, "f3"),
     "s_X²": format_number(sxx_b, "f0"), "s_Y²": format_number(syy_b, "f3"), "s_XY": format_number(sxy_b, "f2"),
     "r̂, ₽": format_number(r_b, "f1"), "Var(r̂)": format_number(ratio_var_b, "f1"), "SE(r̂)": format_number(se_ratio_b, "f2")},
])
print(f"K1: конверсия {format_number(conv_a, 'pct2')} → {format_number(conv_b, 'pct2')}, эффект "
      f"{format_number(conv_effect, 'pp2')} ({format_number(conv_rel, 'pct1')}), ДИ "
      f"{format_number((conv_ci_lo, conv_ci_hi), 'ci:pp2')}, p-value {format_number(conv_p, 'p5')}")
print(f"K1: выручка на сессию {format_number(ratio_a, 'f1')} → {format_number(ratio_b, 'f1')} ₽, эффект "
      f"{format_number(ratio_effect, 'f1')} ₽ ({format_number(ratio_rel, 'pct2')}), SE дельта-метода "
      f"{format_number(ratio_se, 'f1')} ₽, ДИ {format_number((ratio_ci_lo, ratio_ci_hi), 'ci:f1')} ₽, "
      f"p-value {format_number(ratio_p, 'p3')}; относительный эффект ДИ "
      f"{format_number((ratio_rel_ci_lo, ratio_rel_ci_hi), 'ci:pct2')}")
print(estimates.to_string(index=False))
print(ratio_components.to_string(index=False))
estimates
