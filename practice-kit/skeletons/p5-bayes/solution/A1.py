"""Эталон шага A1 «Проверки перед апостериором: чистота журнала, сплит, срезы, чувствительность к приору» — каркас p5-bayes,
тип validate.

Входы: журнал сессий и назначения (data/), план D1 (приоры, срезы, параметры Монте-Карло), инструменты каркаса.
Артефакт: счётчики очистки, таблица срезов с p-value сплита, таблица чувствительности «срез × приор»: P(B > A) точно
(сумма Миллера), квадратурой и Монте-Карло с MCSE; потери и решение по правилу потерь — первое условие плана — при всех
приорах; флаг «решение одно при всех приорах».
Части `# %%` — ячейки teacher-ноутбука; проверки — check/A1.py (исполняются на сборке).
"""
import json
import math
from pathlib import Path

import pandas as pd

# Порог расхождения «сумма Миллера / квадратура». В выводе — утверждение о пороге, а не само число: последние знаки
# разности почти равных величин — плавающий FP-шум платформы, а тетрадь сборки должна быть побайтно воспроизводима.
QUAD_GAP_TOL = 1e-9

# %% Очистка журнала: три правила, симметричные группам

NUMBERS = (
    "rows_raw", "rows_after_dups", "users_excluded", "rows_clean", "mismatch_rows",
    "n_early_a", "x_early_a", "n_early_b", "x_early_b", "conv_early_a", "conv_early_b",
    "n_final_a", "x_final_a", "n_final_b", "x_final_b", "conv_final_a", "conv_final_b", "share_b_hat", "srm_pvalue", "srm_verdict",
    "p_early_flat", "p_early_weak", "p_early_strong", "p_final_flat", "p_final_weak", "p_final_strong",
    "p_mc_early_flat", "mcse_early_flat", "p_mc_early_strong", "mcse_early_strong", "p_mc_final_flat", "mcse_final_flat",
    "max_mc_dev", "mc_draws_needed", "mc_draws_margin",
    "loss_early_flat", "loss_early_strong", "loss_final_flat", "loss_final_strong", "loss_rub_early", "loss_rub_final",
    "loss_ratio_early", "loss_ratio_final", "loss_ratio_early_strong", "loss_ratio_final_strong",
    "decision_early", "decision_final", "same_decision_early", "same_decision_final", "colleague_rule_early", "colleague_rule_final",
)

# Правила опираются на признаки до воздействия и не смотрят на результат: точный дубль строки — повторная отправка
# события; пользователь, попавший в обе группы, исключается целиком — его группой могла стать любая из двух;
# третья проверка — группа события против назначения.
events = pd.read_csv("data/sessions.csv")
assign = pd.read_csv("data/assignments.csv")
rows_raw = publish("rows_raw", len(events), "int")
events = events.drop_duplicates()
rows_after_dups = publish("rows_after_dups", len(events), "int")
groups_per_user = assign.groupby("user_id")["group"].nunique()
bad_users = groups_per_user[groups_per_user > 1].index
users_excluded = publish("users_excluded", len(bad_users), "int")
events = events[~events["user_id"].isin(bad_users)].copy()
rows_clean = publish("rows_clean", len(events), "int")
assigned = assign.drop_duplicates("user_id").set_index("user_id")
mismatch_rows = publish("mismatch_rows", int((events["group"].to_numpy() != assigned.loc[events["user_id"], "group"].to_numpy()).sum()), "int")
assert mismatch_rows == 0, "A1: группа события расходится с назначением — разбираться до всякого апостериора"
events["day_no"] = (pd.to_datetime(events["date"]) - pd.to_datetime(plan["start_date"])).dt.days + 1

# %% Сплит и счётчики срезов


def slice_counts(frame, last_day):
    """Счётчики среза «все сессии не позднее `last_day`-го дня окна»: (n_a, x_a, n_b, x_b) по пользователям."""
    part = frame[frame["day_no"] <= last_day]
    users_part = part.groupby("user_id", as_index=False).agg(group=("group", "first"), order=("order", "max"))
    a = users_part[users_part["group"] == "A"]
    b = users_part[users_part["group"] == "B"]
    return len(a), int(a["order"].sum()), len(b), int(b["order"].sum())


n_early_a, x_early_a, n_early_b, x_early_b = slice_counts(events, early_day)
n_final_a, x_final_a, n_final_b, x_final_b = slice_counts(events, decision_day)
n_early_a = publish("n_early_a", n_early_a, "int")
x_early_a = publish("x_early_a", x_early_a, "int")
n_early_b = publish("n_early_b", n_early_b, "int")
x_early_b = publish("x_early_b", x_early_b, "int")
conv_early_a = publish("conv_early_a", x_early_a / n_early_a, "pct2")
conv_early_b = publish("conv_early_b", x_early_b / n_early_b, "pct2")
n_final_a = publish("n_final_a", n_final_a, "int")
x_final_a = publish("x_final_a", x_final_a, "int")
n_final_b = publish("n_final_b", n_final_b, "int")
x_final_b = publish("x_final_b", x_final_b, "int")
conv_final_a = publish("conv_final_a", x_final_a / n_final_a, "pct2")
conv_final_b = publish("conv_final_b", x_final_b / n_final_b, "pct2")


def srm_p(n_a, n_b, share):
    """p-value хи-квадрат (одна степень свободы) счётчиков групп против сплита плана."""
    total = n_a + n_b
    expected_b = total * share
    chi2 = (n_b - expected_b) ** 2 / expected_b + (n_a - (total - expected_b)) ** 2 / (total - expected_b)
    return math.erfc(math.sqrt(chi2 / 2.0))


# Условие до всякого апостериора: сплит не сломан — p-value проверки сплита не ниже порога плана (на моменте решения)
share_b_hat = publish("share_b_hat", n_final_b / (n_final_a + n_final_b), "pct1")
srm_pvalue = publish("srm_pvalue", srm_p(n_final_a, n_final_b, share_b), "p3")
srm_verdict = publish("srm_verdict", "сплит в норме" if srm_pvalue >= srm_threshold else "стоп: сплит нарушен", "str")
slices_table = pd.DataFrame([
    {"срез": "ранний (день {})".format(format_number(early_day, "int")), "A: пользователей": n_early_a, "A: заказов": x_early_a,
     "конверсия A": format_number(conv_early_a, "pct2"), "B: пользователей": n_early_b, "B: заказов": x_early_b,
     "конверсия B": format_number(conv_early_b, "pct2")},
    {"срез": "момент решения (день {})".format(format_number(decision_day, "int")), "A: пользователей": n_final_a, "A: заказов": x_final_a,
     "конверсия A": format_number(conv_final_a, "pct2"), "B: пользователей": n_final_b, "B: заказов": x_final_b,
     "конверсия B": format_number(conv_final_b, "pct2")},
])
print(f"A1: сплит — доля B {format_number(share_b_hat, 'pct1')} против {format_number(share_b, 'pct1')} плана, p-value {format_number(srm_pvalue, 'p3')}: {srm_verdict}")
display(slices_table)

# %% Точно: сумма Миллера и квадратура

# Чувствительность «срез × приор»: апостериор группы — Beta(a + x, b + n − x) при приоре (a, b) и счётчиках (n, x).
# P(B > A) — точно конечной суммой (формула Миллера; a второго апостериора целое) и квадратурой Симпсона по сетке,
# накрывающей оба апостериора; расхождение двух точных расчётов — точность сетки, а не случайность.
SLICES = (("ранний", n_early_a, x_early_a, n_early_b, x_early_b), ("момент решения", n_final_a, x_final_a, n_final_b, x_final_b))
SLICE_EN = {"ранний": "early", "момент решения": "final"}
sens = {}
sens_rows = []
max_pq = 0.0
for slice_name, n_a, x_a, n_b, x_b in SLICES:
    for prior_name, (a0, b0) in PRIORS.items():
        a_post_a, b_post_a = a0 + x_a, b0 + n_a - x_a
        a_post_b, b_post_b = a0 + x_b, b0 + n_b - x_b
        y = posterior_grid(a_post_a, b_post_a, a_post_b, b_post_b)
        p_exact = p_gt_sum(a_post_a, b_post_a, a_post_b, b_post_b)
        max_pq = max(max_pq, p_exact * (1.0 - p_exact))
        p_quad = p_gt_quad(a_post_a, b_post_a, a_post_b, b_post_b, y)
        loss = expected_loss_sum(a_post_a, b_post_a, a_post_b, b_post_b)
        loss_quad = expected_loss_quad(a_post_a, b_post_a, a_post_b, b_post_b, y)
        loss_rub = loss * value_per_order * horizon_users
        sens[(slice_name, prior_name)] = {
            "a_post_a": a_post_a, "b_post_a": b_post_a, "a_post_b": a_post_b, "b_post_b": b_post_b,
            "p_exact": p_exact, "p_quad": p_quad, "loss": loss, "loss_quad": loss_quad, "loss_rub": loss_rub,
            "ratio": loss_rub / eps_rub, "launch": loss_below_threshold(loss, eps_theta),
        }
        sens_rows.append({"срез": slice_name, "приор": prior_name, "P(B > A) точно": p_exact, "P(B > A) квадратура": p_quad,
                          "потери точно": loss, "потери квадратура": loss_quad})
exact_table = pd.DataFrame(sens_rows)
p_early_flat = publish("p_early_flat", sens[("ранний", "плоский")]["p_exact"], "f4")
p_early_weak = publish("p_early_weak", sens[("ранний", "слабый")]["p_exact"], "f4")
p_early_strong = publish("p_early_strong", sens[("ранний", "сильный")]["p_exact"], "f4")
p_final_flat = publish("p_final_flat", sens[("момент решения", "плоский")]["p_exact"], "f4")
p_final_weak = publish("p_final_weak", sens[("момент решения", "слабый")]["p_exact"], "f4")
p_final_strong = publish("p_final_strong", sens[("момент решения", "сильный")]["p_exact"], "f4")
max_quad_gap = float((exact_table["P(B > A) квадратура"] - exact_table["P(B > A) точно"]).abs().max())
quad_gap_ok = bool(max_quad_gap <= QUAD_GAP_TOL)
print(f"A1: P(B > A) — ранний срез: плоский {format_number(p_early_flat, 'f4')}, слабый {format_number(p_early_weak, 'f4')}, "
      f"сильный {format_number(p_early_strong, 'f4')}; момент решения: {format_number(p_final_flat, 'f4')}, "
      f"{format_number(p_final_weak, 'f4')}, {format_number(p_final_strong, 'f4')}; максимум расхождения сумма/квадратура "
      f"{'не выше' if quad_gap_ok else 'выше'} 1e-9 — {'точность сетки' if quad_gap_ok else 'сетка слишком груба'}")

# %% Монте-Карло и его стандартная ошибка

# Монте-Карло — контроль точного расчёта, а не доказательство: доля сэмплов с θ_B > θ_A против суммы, в пределах MCSE;
# число сэмплов под требуемую MCSE: S ≥ p·(1 − p)/target² по наихудшему p из всех расчётов.
mc_rows = []
for (slice_name, prior_name), row in sens.items():
    first, second = mc_samples(row["a_post_a"], row["b_post_a"], row["a_post_b"], row["b_post_b"], mc_draws, mc_seed)
    p_mc = sum(1 for f, s in zip(first, second) if s > f) / mc_draws
    row["p_mc"] = p_mc
    row["mcse"] = mcse_proportion(p_mc, mc_draws)
    row["loss_mc"] = sum(max(f - s, 0.0) for f, s in zip(first, second)) / mc_draws
    row["loss_mcse"] = mcse_mean([max(f - s, 0.0) for f, s in zip(first, second)])
    row["dev_mcse"] = abs(p_mc - row["p_exact"]) / row["mcse"]
    mc_rows.append({"срез": slice_name, "приор": prior_name, "P(B > A) Монте-Карло": p_mc, "MCSE": row["mcse"],
                    "отклонение, MCSE": row["dev_mcse"], "потери Монте-Карло": row["loss_mc"], "MCSE потерь": row["loss_mcse"]})
mc_table = pd.DataFrame(mc_rows)
p_mc_early_flat = publish("p_mc_early_flat", sens[("ранний", "плоский")]["p_mc"], "f4")
mcse_early_flat = publish("mcse_early_flat", sens[("ранний", "плоский")]["mcse"], "f4")
p_mc_early_strong = publish("p_mc_early_strong", sens[("ранний", "сильный")]["p_mc"], "f4")
mcse_early_strong = publish("mcse_early_strong", sens[("ранний", "сильный")]["mcse"], "f4")
p_mc_final_flat = publish("p_mc_final_flat", sens[("момент решения", "плоский")]["p_mc"], "f4")
mcse_final_flat = publish("mcse_final_flat", sens[("момент решения", "плоский")]["mcse"], "f4")
max_mc_dev = publish("max_mc_dev", float(mc_table["отклонение, MCSE"].max()), "f2")
mc_draws_needed = publish("mc_draws_needed", math.ceil(max_pq / mc_se_target ** 2), "int")
mc_draws_margin = publish("mc_draws_margin", mc_draws / math.ceil(max_pq / mc_se_target ** 2), "f1")
print(f"A1: Монте-Карло — ранний/плоский {format_number(p_mc_early_flat, 'f4')} против {format_number(p_early_flat, 'f4')} "
      f"(MCSE {format_number(mcse_early_flat, 'f4')}); максимум отклонения {format_number(max_mc_dev, 'f2')} MCSE; "
      f"под требуемую MCSE нужно {format_number(mc_draws_needed, 'int')} сэмплов — взят запас {format_number(mc_draws_margin, 'f1')}×")
display(mc_table)

# %% Потери и решение одно при всех приорах


def same_decision(slice_name):
    """Решение по правилу потерь одно при всех приорах плана — или зависит от приора; текст для таблицы."""
    launches = [sens[(slice_name, prior_name)]["launch"] for prior_name in PRIORS]
    if len(set(launches)) == 1:
        return "одно при всех приорах — " + LAUNCH_TEXT[launches[0]]
    return "разное — решение зависит от приора"


def colleague_rule(slice_name):
    """Правило коллеги «P(B > A) выше порога — катить B» на срезе при плоском приоре: в план не входит."""
    p_flat = sens[(slice_name, "плоский")]["p_exact"]
    return "катить B" if p_flat > colleague_threshold else "не катить B"


loss_early_flat = publish("loss_early_flat", sens[("ранний", "плоский")]["loss"], "pp5")
loss_early_strong = publish("loss_early_strong", sens[("ранний", "сильный")]["loss"], "pp5")
loss_final_flat = publish("loss_final_flat", sens[("момент решения", "плоский")]["loss"], "pp5")
loss_final_strong = publish("loss_final_strong", sens[("момент решения", "сильный")]["loss"], "pp5")
loss_rub_early = publish("loss_rub_early", sens[("ранний", "плоский")]["loss_rub"], "int")
loss_rub_final = publish("loss_rub_final", sens[("момент решения", "плоский")]["loss_rub"], "int")
loss_ratio_early = publish("loss_ratio_early", sens[("ранний", "плоский")]["ratio"], "f2")
loss_ratio_final = publish("loss_ratio_final", sens[("момент решения", "плоский")]["ratio"], "f2")
loss_ratio_early_strong = publish("loss_ratio_early_strong", sens[("ранний", "сильный")]["ratio"], "f2")
loss_ratio_final_strong = publish("loss_ratio_final_strong", sens[("момент решения", "сильный")]["ratio"], "f2")
decision_early = publish("decision_early", same_decision("ранний"), "str")
decision_final = publish("decision_final", same_decision("момент решения"), "str")
same_decision_early = publish("same_decision_early", "да" if decision_early.startswith("одно") else "нет", "str")
same_decision_final = publish("same_decision_final", "да" if decision_final.startswith("одно") else "нет", "str")
colleague_rule_early = publish("colleague_rule_early", colleague_rule("ранний"), "str")
colleague_rule_final = publish("colleague_rule_final", colleague_rule("момент решения"), "str")
sens_table = pd.DataFrame([
    {"срез": slice_name, "приор": prior_name,
     "вес приора": format_number(PRIORS[prior_name][0] + PRIORS[prior_name][1], "int") + " наблюдений",
     "P(B > A)": f"{format_number(row['p_exact'], 'f4')} (Монте-Карло {format_number(row['p_mc'], 'f4')}, MCSE {format_number(row['mcse'], 'f4')})",
     "потери L(B)": format_number(row["loss"], "pp5"), "потери, ₽": format_number(row["loss_rub"], "int"),
     "доля от порога": format_number(row["ratio"], "f2"), "решение по правилу потерь": LAUNCH_TEXT[row["launch"]]}
    for (slice_name, prior_name), row in sens.items()
])
print(f"A1: потери на раннем срезе — {format_number(loss_rub_early, 'int')} ₽ = {format_number(loss_ratio_early, 'f2')} порога при плоском "
      f"приоре, на моменте решения — {format_number(loss_rub_final, 'int')} ₽ = {format_number(loss_ratio_final, 'f2')} порога; правило потерь: "
      f"ранний — {decision_early}; момент решения — {decision_final}; правило коллеги: ранний — {colleague_rule_early}, "
      f"момент решения — {colleague_rule_final}")
display(sens_table)
