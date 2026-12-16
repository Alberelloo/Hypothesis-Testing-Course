"""Эталон шага K1 «Потери в рублях и решение по плану» — каркас p6-bayes, тип шага estimate.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: счётчики, чувствительность и решение по правилу (A1); план (D1); таблица заказов.
Артефакт: таблица апостериоров (среднее, sd, интервал по срезам и группам), таблица потерь в рублях
по всем приорам, решение по плану и проверка условия «ценность заказа одинакова в группах».
Инструменты: beta_interval, beta_mean, beta_sd, mcse_sd, z_test_means, launch_by_loss.
Проверки: check/K1.py — counts_match_key, loss_matches_key, value_condition_checked.
"""
NUMBERS = (
    "post_mean_early_a",
    "post_mean_early_b",
    "post_sd_early_a",
    "post_sd_early_b",
    "post_mean_final_a",
    "post_mean_final_b",
    "post_sd_final_a",
    "post_sd_final_b",
    "post_ci_early_a",
    "post_ci_early_b",
    "post_ci_final_a",
    "post_ci_final_b",
    "prior_shift_early_b",
    "loss_mc_final_flat",
    "loss_mcse_final_flat",
    "loss_ratio_early_strong",
    "loss_ratio_final_strong",
    "loss_margin_rub",
    "n_buyers_a",
    "n_buyers_b",
    "aov_a",
    "aov_b",
    "aov_ci",
    "aov_p",
    "value_same",
)

# ---- Апостериоры при плоском приоре: своды по группам и срезам. Интервал равнохвостый, уровень — из плана.
post_rows = []
for slice_name, n_a, x_a, n_b, x_b in SLICES:
    for group, n_g, x_g in (("A", n_a, x_a), ("B", n_b, x_b)):
        a_post, b_post = 1.0 + x_g, 1.0 + n_g - x_g
        lo, hi = beta_interval(a_post, b_post, PLAN["level"])
        post_rows.append({
            "срез": slice_name, "группа": group, "пользователей": n_g, "заказов": x_g, "конверсия": x_g / n_g,
            "апостериорное среднее": beta_mean(a_post, b_post), "sd": beta_sd(a_post, b_post),
            "нижняя граница": lo, "верхняя граница": hi,
        })
posterior_table = pd.DataFrame(post_rows)
early_post = posterior_table.loc[posterior_table["срез"] == "ранний"].set_index("группа")
final_post = posterior_table.loc[posterior_table["срез"] == "итоговый"].set_index("группа")

post_mean_early_a = publish("post_mean_early_a", early_post.loc["A", "апостериорное среднее"], "pct2")
post_mean_early_b = publish("post_mean_early_b", early_post.loc["B", "апостериорное среднее"], "pct2")
post_sd_early_a = publish("post_sd_early_a", early_post.loc["A", "sd"], "pp3")
post_sd_early_b = publish("post_sd_early_b", early_post.loc["B", "sd"], "pp3")
post_mean_final_a = publish("post_mean_final_a", final_post.loc["A", "апостериорное среднее"], "pct2")
post_mean_final_b = publish("post_mean_final_b", final_post.loc["B", "апостериорное среднее"], "pct2")
post_sd_final_a = publish("post_sd_final_a", final_post.loc["A", "sd"], "pp3")
post_sd_final_b = publish("post_sd_final_b", final_post.loc["B", "sd"], "pp3")
post_ci_early_a = publish("post_ci_early_a", (early_post.loc["A", "нижняя граница"], early_post.loc["A", "верхняя граница"]), "ci:pct2")
post_ci_early_b = publish("post_ci_early_b", (early_post.loc["B", "нижняя граница"], early_post.loc["B", "верхняя граница"]), "ci:pct2")
post_ci_final_a = publish("post_ci_final_a", (final_post.loc["A", "нижняя граница"], final_post.loc["A", "верхняя граница"]), "ci:pct2")
post_ci_final_b = publish("post_ci_final_b", (final_post.loc["B", "нижняя граница"], final_post.loc["B", "верхняя граница"]), "ci:pct2")

# Насколько сильный приор сдвигает апостериорное среднее B на раннем срезе относительно плоского
strong_early = sens[("ранний", "сильный")]
prior_shift_early_b = publish("prior_shift_early_b", abs(beta_mean(strong_early["a_post_b"], strong_early["b_post_b"]) - post_mean_early_b), "pp3")

# ---- Потери в рублях по всем приорам: точно, Монте-Карло с MCSE, доля от порога и решение по правилу плана
loss_rows = []
for slice_name, n_a, x_a, n_b, x_b in SLICES:
    for prior_name in PRIORS:
        row = sens[(slice_name, prior_name)]
        loss_rows.append({
            "срез": slice_name, "приор": prior_name,
            "L(B) точно": row["loss"], "L(B) Монте-Карло": row["loss_mc"],
            "MCSE потерь": mcse_sd(np.maximum(row["first"] - row["second"], 0.0)),
            "потери, ₽": row["loss_rub"], "доля от порога": row["ratio"], "решение": LAUNCH_TEXT[row["launch"]],
        })
loss_table = pd.DataFrame(loss_rows)
final_flat = sens[("итоговый", "плоский")]
loss_mc_final_flat = publish("loss_mc_final_flat", final_flat["loss_mc"] * value_per_order * horizon_users, "int")
loss_mcse_final_flat = publish("loss_mcse_final_flat", mcse_sd(np.maximum(final_flat["first"] - final_flat["second"], 0.0)) * value_per_order * horizon_users, "int")
loss_ratio_early_strong = publish("loss_ratio_early_strong", sens[("ранний", "сильный")]["ratio"], "f2")
loss_ratio_final_strong = publish("loss_ratio_final_strong", sens[("итоговый", "сильный")]["ratio"], "f2")
loss_margin_rub = publish("loss_margin_rub", eps_rub - loss_rub_final, "int")

# ---- Условие перевода в рубли: ценность заказа одинакова в группах. Средний чек покупателей A и B —
# инструмент каркаса (нормальная аппроксимация к Уэлчу); различие — повод пересчитать ценность, а не игнорировать.
orders = pd.read_csv("data/orders.csv")
orders = orders[~orders["user_id"].isin(bad_users)]
buy_a = orders.loc[orders["group"] == "A", "revenue"].astype(float)
buy_b = orders.loc[orders["group"] == "B", "revenue"].astype(float)
aov = z_test_means(float(buy_a.mean()), float(buy_a.var(ddof=1)), len(buy_a),
                   float(buy_b.mean()), float(buy_b.var(ddof=1)), len(buy_b), float(plan["alpha"]))
n_buyers_a = publish("n_buyers_a", len(buy_a), "int")
n_buyers_b = publish("n_buyers_b", len(buy_b), "int")
aov_a = publish("aov_a", aov["mean_a"], "int")
aov_b = publish("aov_b", aov["mean_b"], "int")
aov_ci = publish("aov_ci", aov["ci"], "ci:f0")
aov_p = publish("aov_p", aov["p_value"], "p3")
value_same = publish("value_same", "да" if aov["ci"][0] <= 0.0 <= aov["ci"][1] else "нет", "str")

decision_box = pd.DataFrame([
    {"пункт": "момент решения", "значение": f"конец дня {format_number(decision_day, 'int')}"},
    {"пункт": "правило плана", "значение": decision_rule},
    {"пункт": "потери при плоском приоре", "значение": f"{format_number(loss_rub_final, 'int')} ₽ = {format_number(loss_ratio_final, 'f2')} порога"},
    {"пункт": "потери при сильном приоре", "значение": f"{format_number(sens[('итоговый', 'сильный')]['loss_rub'], 'int')} ₽ = {format_number(loss_ratio_final_strong, 'f2')} порога"},
    {"пункт": "запас до порога", "значение": f"{format_number(loss_margin_rub, 'int')} ₽"},
    {"пункт": "решение", "значение": decision_final},
    {"пункт": "условие «ценность заказа одинакова»", "значение": f"{value_same}: интервал разности средних чеков {format_number(aov_ci, 'ci:f0')} ₽, p-value {format_number(aov_p, 'p3')}"},
])
print(f"K1: на моменте решения потери {format_number(loss_rub_final, 'int')} ₽ = {format_number(loss_ratio_final, 'f2')} порога при плоском приоре и "
      f"{format_number(loss_ratio_final_strong, 'f2')} порога при сильном; {decision_final}; ценность заказа одинакова — {value_same} (p-value {format_number(aov_p, 'p3')})")
print(posterior_table.to_string(index=False))
print(decision_box.to_string(index=False))
loss_table
