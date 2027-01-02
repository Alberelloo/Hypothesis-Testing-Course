"""Эталон шага K1 «Оценка по плану: апостериоры, потери в рублях, два условия, сверка с p-value» — каркас p5-bayes, тип estimate.

Входы: счётчики и чувствительность A1, план D1 (порог, приоры, момент решения, уровни), журнал сессий и заказов.
Артефакт: таблица апостериоров при плоском приоре (среднее, sd, интервал по срезам и группам), таблица потерь по всем
приорам (точно, Монте-Карло с MCSE, рубли, доля порога, решение), контрольная метрика и условие «ценность заказа
одинакова», таблица «вероятность превосходства и p-value», решение по плану из двух условий.
Части `# %%` — ячейки teacher-ноутбука; проверки — check/K1.py (исполняются на сборке).
"""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

# %% Апостериоры при плоском приоре: средние, sd, равнохвостые интервалы

NUMBERS = (
    "post_mean_early_a", "post_mean_early_b", "post_sd_early_a", "post_sd_early_b", "post_ci_early_a", "post_ci_early_b",
    "post_mean_final_a", "post_mean_final_b", "post_sd_final_a", "post_sd_final_b", "post_ci_final_a", "post_ci_final_b",
    "ci_width_early_b", "ci_width_final_b", "ci_narrowing", "prior_shift_early_b", "prior_shift_final_b",
    "loss_mc_final_flat", "loss_mcse_final_flat", "loss_max_ratio_final", "loss_margin_rub", "loss_deficit_early_rub",
    "guard_users_a", "guard_users_b", "guard_rate_a", "guard_rate_b", "guard_p", "ni_upper", "ni_p", "ni_verdict",
    "n_buyers_a", "n_buyers_b", "aov_a", "aov_b", "aov_ci", "aov_p", "value_same",
    "effect_early", "z_early", "p_two_early", "p_one_early", "effect_final", "z_final", "p_two_final", "p_one_final",
    "gap_early", "gap_final", "gap_early_strong", "freq_verdict_early", "freq_verdict_final",
    "loss_condition_final", "decision", "failed_condition", "decision_plan",
)

# Апостериор при плоском приоре — Beta(1 + x, 1 + n − x): среднее, sd и равнохвостый интервал уровня плана. Интервал —
# утверждение о параметре при этом приоре, а не частотная гарантия покрытия; ширина растёт с неопределённостью, не с объёмом.
post_rows = []
for slice_name, n_a, x_a, n_b, x_b in SLICES:
    for group, n_g, x_g in (("A", n_a, x_a), ("B", n_b, x_b)):
        a_post, b_post = 1.0 + x_g, 1.0 + n_g - x_g
        lo, hi = beta_interval(a_post, b_post, level)
        post_rows.append({"срез": slice_name, "группа": group, "пользователей": n_g, "заказов": x_g, "конверсия": x_g / n_g,
                          "апостериорное среднее": beta_mean(a_post, b_post), "sd": beta_sd(a_post, b_post),
                          "нижняя граница": lo, "верхняя граница": hi})
posterior_table = pd.DataFrame(post_rows)
early_post = posterior_table.loc[posterior_table["срез"] == "ранний"].set_index("группа")
final_post = posterior_table.loc[posterior_table["срез"] == "момент решения"].set_index("группа")
post_mean_early_a = publish("post_mean_early_a", float(early_post.loc["A", "апостериорное среднее"]), "pct2")
post_mean_early_b = publish("post_mean_early_b", float(early_post.loc["B", "апостериорное среднее"]), "pct2")
post_sd_early_a = publish("post_sd_early_a", float(early_post.loc["A", "sd"]), "pp3")
post_sd_early_b = publish("post_sd_early_b", float(early_post.loc["B", "sd"]), "pp3")
post_ci_early_a = publish("post_ci_early_a", (float(early_post.loc["A", "нижняя граница"]), float(early_post.loc["A", "верхняя граница"])), "ci:pct2")
post_ci_early_b = publish("post_ci_early_b", (float(early_post.loc["B", "нижняя граница"]), float(early_post.loc["B", "верхняя граница"])), "ci:pct2")
post_mean_final_a = publish("post_mean_final_a", float(final_post.loc["A", "апостериорное среднее"]), "pct2")
post_mean_final_b = publish("post_mean_final_b", float(final_post.loc["B", "апостериорное среднее"]), "pct2")
post_sd_final_a = publish("post_sd_final_a", float(final_post.loc["A", "sd"]), "pp3")
post_sd_final_b = publish("post_sd_final_b", float(final_post.loc["B", "sd"]), "pp3")
post_ci_final_a = publish("post_ci_final_a", (float(final_post.loc["A", "нижняя граница"]), float(final_post.loc["A", "верхняя граница"])), "ci:pct2")
post_ci_final_b = publish("post_ci_final_b", (float(final_post.loc["B", "нижняя граница"]), float(final_post.loc["B", "верхняя граница"])), "ci:pct2")
ci_width_early_b = publish("ci_width_early_b", float(early_post.loc["B", "верхняя граница"] - early_post.loc["B", "нижняя граница"]), "pp2")
ci_width_final_b = publish("ci_width_final_b", float(final_post.loc["B", "верхняя граница"] - final_post.loc["B", "нижняя граница"]), "pp2")
ci_narrowing = publish("ci_narrowing", ci_width_early_b / ci_width_final_b, "f1")
# Сдвиг апостериорного среднего B сильным приором относительно плоского: на раннем срезе заметен, на моменте решения — нет
prior_shift_early_b = publish("prior_shift_early_b", abs(beta_mean(sens[("ранний", "сильный")]["a_post_b"], sens[("ранний", "сильный")]["b_post_b"]) - post_mean_early_b), "pp3")
prior_shift_final_b = publish("prior_shift_final_b", abs(beta_mean(sens[("момент решения", "сильный")]["a_post_b"], sens[("момент решения", "сильный")]["b_post_b"]) - post_mean_final_b), "pp3")
print(f"K1: апостериорные средние — ранний срез A {format_number(post_mean_early_a, 'pct2')} (sd {format_number(post_sd_early_a, 'pp3')}), "
      f"B {format_number(post_mean_early_b, 'pct2')} (sd {format_number(post_sd_early_b, 'pp3')}); момент решения A {format_number(post_mean_final_a, 'pct2')}, "
      f"B {format_number(post_mean_final_b, 'pct2')}; интервал B сузился с {format_number(ci_width_early_b, 'pp2')} до {format_number(ci_width_final_b, 'pp2')} "
      f"в {format_number(ci_narrowing, 'f1')} раза; сдвиг сильным приором {format_number(prior_shift_early_b, 'pp3')} → {format_number(prior_shift_final_b, 'pp3')}")
display(posterior_table)

# %% Потери на моменте решения: точно, Монте-Карло с MCSE, запас или дефицит до порога

loss_rows = []
for slice_name, n_a, x_a, n_b, x_b in SLICES:
    for prior_name in PRIORS:
        row = sens[(slice_name, prior_name)]
        loss_rows.append({"срез": slice_name, "приор": prior_name, "L(B) точно": row["loss"], "L(B) Монте-Карло": row["loss_mc"],
                          "MCSE потерь": row["loss_mcse"], "потери, ₽": row["loss_rub"], "доля от порога": row["ratio"],
                          "решение по правилу потерь": LAUNCH_TEXT[row["launch"]]})
loss_table = pd.DataFrame(loss_rows)
final_flat = sens[("момент решения", "плоский")]
loss_mc_final_flat = publish("loss_mc_final_flat", final_flat["loss_mc"] * value_per_order * horizon_users, "int")
loss_mcse_final_flat = publish("loss_mcse_final_flat", final_flat["loss_mcse"] * value_per_order * horizon_users, "int")
loss_max_ratio_final = publish("loss_max_ratio_final", max(sens[("момент решения", p)]["ratio"] for p in PRIORS), "f2")
loss_margin_rub = publish("loss_margin_rub", eps_rub - loss_rub_final, "int")
loss_deficit_early_rub = publish("loss_deficit_early_rub", loss_rub_early - eps_rub, "int")
print(f"K1: потери на моменте решения Монте-Карло — {format_number(loss_mc_final_flat, 'int')} ₽ (MCSE {format_number(loss_mcse_final_flat, 'int')} ₽) "
      f"против точных {format_number(loss_rub_final, 'int')} ₽; не выше {format_number(loss_max_ratio_final, 'f2')} порога при любом приоре; "
      f"запас до порога {format_number(loss_margin_rub, 'int')} ₽; на раннем срезе дефицит {format_number(loss_deficit_early_rub, 'int')} ₽")

# %% Второе условие — контрольная метрика; условие моста — ценность заказа одинакова

# Контрольная метрика — заслон, а не цель: неухудшение доказано, если верхняя граница одностороннего интервала разности
# долей (B − A) не выше границы из файла плана; инструмент — частотный, как в остальных практиках курса. Пользователь —
# случай ошибки, если хоть одна его сессия в окне отмечена ошибкой оплаты; счётчики — по очищенным пользователям до момента решения.
users_guard = events.loc[events["day_no"] <= decision_day].groupby("user_id", as_index=False) \
    .agg(group=("group", "first"), error=("payment_error", "max"))
assert len(users_guard) == n_final_a + n_final_b, "K1: пользователи на моменте решения не совпадают со счётчиками A1"
guard_users_a = publish("guard_users_a", int(((users_guard["group"] == "A") & (users_guard["error"] == 1)).sum()), "int")
guard_users_b = publish("guard_users_b", int(((users_guard["group"] == "B") & (users_guard["error"] == 1)).sum()), "int")
ni = ni_test(guard_users_a, n_final_a, guard_users_b, n_final_b, ni_margin, alpha_plan)
guard_rate_a = publish("guard_rate_a", ni["p_a"], "pct2")
guard_rate_b = publish("guard_rate_b", ni["p_b"], "pct2")
guard_p = publish("guard_p", ni["p_harm"], "p3")
ni_upper = publish("ni_upper", ni["upper"], "pp3")
ni_p = publish("ni_p", ni["p_ni"], "p3")
ni_proven = bool(ni["proven"])
ni_verdict = publish("ni_verdict", "доказано" if ni_proven else "не доказано", "str")
ni_text = (f"по контрольной метрике «{guard_metric}» неухудшение {ni_verdict}: верхняя граница {format_number(ni_upper, 'pp3')} "
           f"{'не выше' if ni_proven else 'выше'} границы {format_number(ni_margin, 'pp3')} из файла плана (доля ошибок: A "
           f"{format_number(guard_rate_a, 'pct2')}, B {format_number(guard_rate_b, 'pct2')})")
harm_detected = bool(ni["p_harm"] < alpha_plan)

# Условие моста: средние чеки покупателей A и B — инструмент каркаса (нормальная аппроксимация к Уэлчу); если интервал
# разности не накрывает ноль, перевод потерь в рубли неверен и ценность надо пересчитывать, а не игнорировать.
orders = pd.read_csv("data/orders.csv")
orders = orders[~orders["user_id"].isin(bad_users)]
order_day = (pd.to_datetime(orders["date"]) - pd.to_datetime(plan["start_date"])).dt.days + 1
assert int(order_day.max()) <= decision_day, "K1: заказы выходят за окно плана"
buy_a = orders.loc[orders["group"] == "A", "revenue"].astype(float)
buy_b = orders.loc[orders["group"] == "B", "revenue"].astype(float)
aov = z_test_means(float(buy_a.mean()), float(buy_a.var(ddof=1)), len(buy_a), float(buy_b.mean()), float(buy_b.var(ddof=1)), len(buy_b), alpha_plan)
n_buyers_a = publish("n_buyers_a", len(buy_a), "int")
n_buyers_b = publish("n_buyers_b", len(buy_b), "int")
aov_a = publish("aov_a", aov["mean_a"], "int")
aov_b = publish("aov_b", aov["mean_b"], "int")
aov_ci = publish("aov_ci", aov["ci"], "ci:f0")
aov_p = publish("aov_p", aov["p_value"], "p3")
value_same = publish("value_same", "да" if aov["ci"][0] <= 0.0 <= aov["ci"][1] else "нет", "str")
print(f"K1: контрольная метрика — {ni_text}; условие моста: ценность заказа одинакова — {value_same} (интервал разности "
      f"{format_number(aov_ci, 'ci:f0')} ₽, p-value {format_number(aov_p, 'p3')})")

# %% Сверка с p-value: вероятность превосходства при плоском приоре против одностороннего теста

# Частотный z-тест на тех же счётчиках: двусторонний p-value — правило частотного плана; одностороннее дополнение 1 − p —
# ближайший частотный аналог P(B > A). При плоском приоре они почти совпадают; приор их разводит: p-value приора не знает.
pvalue_rows = []
for slice_name, n_a, x_a, n_b, x_b in SLICES:
    two = z_test_props(x_a, n_a, x_b, n_b, alpha_plan, "two-sided")
    one = z_test_props(x_a, n_a, x_b, n_b, alpha_plan, "greater")
    row_flat, row_strong = sens[(slice_name, "плоский")], sens[(slice_name, "сильный")]
    pvalue_rows.append({"срез": slice_name, "эффект B − A": two["effect"], "z": two["z"], "p двустороннее": two["p_value"],
                        "p одностороннее": one["p_value"], "1 − p одностороннее": 1.0 - one["p_value"],
                        "P(B > A) плоский": row_flat["p_exact"], "расхождение, плоский": row_flat["p_exact"] - (1.0 - one["p_value"]),
                        "P(B > A) сильный": row_strong["p_exact"], "расхождение, сильный": row_strong["p_exact"] - (1.0 - one["p_value"])})
pvalue_table = pd.DataFrame(pvalue_rows)
pe, pf = pvalue_rows
effect_early = publish("effect_early", pe["эффект B − A"], "pp2")
z_early = publish("z_early", pe["z"], "f2")
p_two_early = publish("p_two_early", pe["p двустороннее"], "p3")
p_one_early = publish("p_one_early", pe["p одностороннее"], "p3")
effect_final = publish("effect_final", pf["эффект B − A"], "pp2")
z_final = publish("z_final", pf["z"], "f2")
p_two_final = publish("p_two_final", pf["p двустороннее"], "p3")
p_one_final = publish("p_one_final", pf["p одностороннее"], "p3")
gap_early = publish("gap_early", abs(pe["расхождение, плоский"]), "f4")
gap_final = publish("gap_final", abs(pf["расхождение, плоский"]), "f4")
gap_early_strong = publish("gap_early_strong", abs(pe["расхождение, сильный"]), "f4")
freq_verdict_early = publish("freq_verdict_early", "эффект значим" if pe["p двустороннее"] < alpha_plan and pe["1 − p одностороннее"] > 0.5 else "эффект не значим", "str")
freq_verdict_final = publish("freq_verdict_final", "эффект значим" if pf["p двустороннее"] < alpha_plan and pf["1 − p одностороннее"] > 0.5 else "эффект не значим", "str")
print(f"K1: p-value двустороннее — ранний срез {format_number(p_two_early, 'p3')} (z = {format_number(z_early, 'f2')}), момент решения "
      f"{format_number(p_two_final, 'p3')} (z = {format_number(z_final, 'f2')}); P(B > A) при плоском приоре расходится с дополнением "
      f"одностороннего p-value на {format_number(gap_early, 'f4')} и {format_number(gap_final, 'f4')}, при сильном на раннем — {format_number(gap_early_strong, 'f4')}")
display(pvalue_table)

# %% Решение по плану целиком: оба условия, невыполненное названо

# Первое условие — потери ниже порога при каждом приоре; второе — неухудшение по контрольной метрике. Решение — инструмент
# правила плана; текст называет оба условия с числами и, если итог hold, — какое условие не выполнено.
loss_condition_final = publish("loss_condition_final", decision_final, "str")
launch_final = all(sens[("момент решения", p)]["launch"] for p in PRIORS)
decision_code = decide_by_plan(launch_final, ni)
decision = publish("decision", decision_code, "decision")
if decision_code == "rollout":
    failed_condition = "нет: оба условия выполнены"
elif not launch_final:
    failed_condition = "первое — потери при запуске B не ниже порога хотя бы при одном приоре"
elif not ni_proven and harm_detected:
    failed_condition = "второе — по контрольной метрике обнаружен вред, неухудшение не доказано"
elif not ni_proven:
    failed_condition = "второе — неухудшение по контрольной метрике не доказано (верхняя граница выше границы плана)"
failed_condition = publish("failed_condition", failed_condition, "str")
decision_plan = publish("decision_plan", f"{format_number(decision_code, 'decision')}: первое условие — {loss_condition_final}; {ni_text}", "str")
decision_box = pd.DataFrame([
    {"пункт": "момент решения", "значение": f"конец дня {format_number(decision_day, 'int')}"},
    {"пункт": "правило плана", "значение": decision_rule},
    {"пункт": "первое условие — правило потерь", "значение": f"{loss_condition_final}; при плоском приоре {format_number(loss_rub_final, 'int')} ₽ = "
                                                              f"{format_number(loss_ratio_final, 'f2')} порога, запас до порога {format_number(loss_margin_rub, 'int')} ₽"},
    {"пункт": "второе условие — контрольная метрика", "значение": ni_text},
    {"пункт": "условие моста — ценность заказа", "значение": f"одинакова в группах — {value_same}: интервал разности средних чеков "
                                                             f"{format_number(aov_ci, 'ci:f0')} ₽, p-value {format_number(aov_p, 'p3')}"},
    {"пункт": "решение по плану", "значение": format_number(decision_code, "decision")},
    {"пункт": "невыполненное условие", "значение": failed_condition},
    {"пункт": "ранний срез — не момент решения", "значение": f"правило коллеги: {colleague_rule_early} (P(B > A) {format_number(p_early_flat, 'f4')} против "
                                                            f"порога {format_number(colleague_threshold, 'f2')}); потери {format_number(loss_rub_early, 'int')} ₽ = "
                                                            f"{format_number(loss_ratio_early, 'f2')} порога — {decision_early}"},
])
print(f"K1: решение по плану — {format_number(decision_code, 'decision')}; невыполненное условие: {failed_condition}")
display(decision_box)
display(loss_table)
