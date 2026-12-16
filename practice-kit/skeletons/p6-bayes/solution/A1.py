"""Эталон шага A1 «Чувствительность к приору: срезы × приоры, точно и Монте-Карло» — каркас p6-bayes, тип шага validate.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: план и функции-инструменты (D1); таблицы событий и назначений с двумя правилами очистки.
Артефакт: таблица чувствительности «срез × приор» (P(B > A) точно и Монте-Карло, потери, решение по правилу потерь —
первое условие плана) и счётчики срезов.
Инструменты: p_gt_sum, p_gt_quad, expected_loss_sum, expected_loss_quad, mc_samples, mcse_mean, launch_by_loss.
Проверки: check/A1.py — p_gt_a_exact_matches_key, mc_within_mcse, same_decision_matches_key.
"""
NUMBERS = (
    "rows_raw",
    "rows_after_dups",
    "users_excluded",
    "rows_clean",
    "mismatch_rows",
    "n_early_a",
    "x_early_a",
    "n_early_b",
    "x_early_b",
    "conv_early_a",
    "conv_early_b",
    "n_final_a",
    "x_final_a",
    "n_final_b",
    "x_final_b",
    "conv_final_a",
    "conv_final_b",
    "srm_pvalue",
    "p_early_flat",
    "p_early_weak",
    "p_early_strong",
    "p_final_flat",
    "p_final_weak",
    "p_final_strong",
    "p_mc_early_flat",
    "mcse_early_flat",
    "p_mc_early_strong",
    "mcse_early_strong",
    "p_mc_final_flat",
    "mcse_final_flat",
    "diff_early",
    "diff_ci_early",
    "diff_final",
    "diff_ci_final",
    "loss_early_flat",
    "loss_early_strong",
    "loss_final_flat",
    "loss_final_strong",
    "loss_rub_early",
    "loss_rub_final",
    "loss_ratio_early",
    "loss_ratio_final",
    "decision_early",
    "decision_final",
    "same_decision_early",
    "same_decision_final",
    "mc_draws",
    "mc_draws_needed",
)

# ---- Данные кейса: два правила очистки, симметричные группам и опирающиеся на признаки до воздействия
# (те же правила, что в практике про грязные логи). Третья проверка — группа события против назначения.
events = pd.read_csv("data/sessions.csv")
assign = pd.read_csv("data/assignments.csv")
rows_raw = publish("rows_raw", len(events), "int")
events = events.drop_duplicates()                      # правило 1: точный дубль строки — повторная отправка события
rows_after_dups = publish("rows_after_dups", len(events), "int")
groups_per_user = assign.groupby("user_id")["group"].nunique()
bad_users = groups_per_user[groups_per_user > 1].index
users_excluded = publish("users_excluded", len(bad_users), "int")
events = events[~events["user_id"].isin(bad_users)].copy()   # правило 2: пользователь в обеих группах — целиком
rows_clean = publish("rows_clean", len(events), "int")
assigned = assign.drop_duplicates("user_id").set_index("user_id")
mismatch_rows = publish("mismatch_rows",
                        int((events["group"].to_numpy() != assigned.loc[events["user_id"], "group"].to_numpy()).sum()),
                        "int")
events["day_no"] = (pd.to_datetime(events["date"]) - pd.to_datetime(plan["start_date"])).dt.days + 1


def slice_counts(frame, last_day):
    """Счётчики среза «все сессии не позднее `last_day`-го дня окна»: (n_a, x_a, n_b, x_b)."""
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


# Условие до всякого апостериора: сплит не сломан — p-value SRM не ниже порога плана
srm_pvalue = publish("srm_pvalue", srm_p(n_final_a, n_final_b, float(plan["share_b"])), "p3")

# ---- Чувствительность: срез × приор. Точно — конечной суммой; контроль — квадратурой и Монте-Карло с MCSE.
mc_draws = publish("mc_draws", PLAN["mc_draws"], "int")
SLICES = (("ранний", n_early_a, x_early_a, n_early_b, x_early_b),
          ("итоговый", n_final_a, x_final_a, n_final_b, x_final_b))
sens = {}
sens_rows = []
max_pq = 0.0
for slice_name, n_a, x_a, n_b, x_b in SLICES:
    for prior_name, (a0, b0) in PRIORS.items():
        a_post_a, b_post_a = a0 + x_a, b0 + n_a - x_a          # апостериор: Beta(a + x, b + n − x)
        a_post_b, b_post_b = a0 + x_b, b0 + n_b - x_b
        y = posterior_grid(a_post_a, b_post_a, a_post_b, b_post_b)
        p_exact = p_gt_sum(a_post_a, b_post_a, a_post_b, b_post_b)
        max_pq = max(max_pq, p_exact * (1.0 - p_exact))
        p_quad = p_gt_quad(a_post_a, b_post_a, a_post_b, b_post_b, y)
        loss = expected_loss_sum(a_post_a, b_post_a, a_post_b, b_post_b)
        loss_quad = expected_loss_quad(a_post_a, b_post_a, a_post_b, b_post_b, y)
        first, second = mc_samples(a_post_a, b_post_a, a_post_b, b_post_b, PLAN["mc_draws"], PLAN["mc_seed"])
        p_mc = float((second > first).mean())
        mcse = mcse_mean(p_mc, PLAN["mc_draws"])
        loss_mc = float(np.maximum(first - second, 0.0).mean())
        loss_rub = loss * value_per_order * horizon_users
        sens[(slice_name, prior_name)] = {
            "a_post_a": a_post_a, "b_post_a": b_post_a, "a_post_b": a_post_b, "b_post_b": b_post_b,
            "p_exact": p_exact, "p_quad": p_quad, "p_mc": p_mc, "mcse": mcse,
            "loss": loss, "loss_quad": loss_quad, "loss_mc": loss_mc, "loss_rub": loss_rub,
            "ratio": loss_rub / eps_rub, "launch": launch_by_loss(loss), "first": first, "second": second,
        }
        sens_rows.append({
            "срез": slice_name, "приор": prior_name,
            "вес приора": (a0 + b0) / (a0 + b0 + n_a),
            "P(B > A) точно": p_exact, "P(B > A) квадратура": p_quad,
            "P(B > A) Монте-Карло": p_mc, "MCSE": mcse,
            "отклонение, MCSE": abs(p_mc - p_exact) / mcse,
            "потери L(B)": loss, "потери, ₽": loss_rub, "доля от порога": loss_rub / eps_rub,
            "решение": LAUNCH_TEXT[launch_by_loss(loss)],
        })
sens_table = pd.DataFrame(sens_rows)


def same_decision(slice_name):
    """Решение одно при всех приорах плана — или нет; текст для таблицы."""
    launches = []
    for prior_name in PRIORS:
        launches.append(sens[(slice_name, prior_name)]["launch"])
    if len(set(launches)) == 1:
        return "одно при всех приорах — " + LAUNCH_TEXT[launches[0]]
    return "разное — решение зависит от приора"


p_early_flat = publish("p_early_flat", sens[("ранний", "плоский")]["p_exact"], "f4")
p_early_weak = publish("p_early_weak", sens[("ранний", "слабый")]["p_exact"], "f4")
p_early_strong = publish("p_early_strong", sens[("ранний", "сильный")]["p_exact"], "f4")
p_final_flat = publish("p_final_flat", sens[("итоговый", "плоский")]["p_exact"], "f4")
p_final_weak = publish("p_final_weak", sens[("итоговый", "слабый")]["p_exact"], "f4")
p_final_strong = publish("p_final_strong", sens[("итоговый", "сильный")]["p_exact"], "f4")
p_mc_early_flat = publish("p_mc_early_flat", sens[("ранний", "плоский")]["p_mc"], "f4")
mcse_early_flat = publish("mcse_early_flat", sens[("ранний", "плоский")]["mcse"], "f4")
p_mc_early_strong = publish("p_mc_early_strong", sens[("ранний", "сильный")]["p_mc"], "f4")
mcse_early_strong = publish("mcse_early_strong", sens[("ранний", "сильный")]["mcse"], "f4")
p_mc_final_flat = publish("p_mc_final_flat", sens[("итоговый", "плоский")]["p_mc"], "f4")
mcse_final_flat = publish("mcse_final_flat", sens[("итоговый", "плоский")]["mcse"], "f4")

# Интервал разности конверсий — по сэмплам Монте-Карло при плоском приоре: это описание апостериора, не доверительный интервал
tail = (1.0 - PLAN["level"]) / 2.0
diff_early_sample = sens[("ранний", "плоский")]["second"] - sens[("ранний", "плоский")]["first"]
diff_final_sample = sens[("итоговый", "плоский")]["second"] - sens[("итоговый", "плоский")]["first"]
diff_early = publish("diff_early", float(diff_early_sample.mean()), "pp2")
diff_early_q = np.quantile(diff_early_sample, [tail, 1.0 - tail])
diff_ci_early = publish("diff_ci_early", (float(diff_early_q[0]), float(diff_early_q[1])), "ci:pp2")
diff_final = publish("diff_final", float(diff_final_sample.mean()), "pp2")
diff_final_q = np.quantile(diff_final_sample, [tail, 1.0 - tail])
diff_ci_final = publish("diff_ci_final", (float(diff_final_q[0]), float(diff_final_q[1])), "ci:pp2")

# Потери и решение по правилу потерь — первое условие плана; второе (контрольная метрика) и итог — на шаге оценки
loss_early_flat = publish("loss_early_flat", sens[("ранний", "плоский")]["loss"], "pp5")
loss_early_strong = publish("loss_early_strong", sens[("ранний", "сильный")]["loss"], "pp5")
loss_final_flat = publish("loss_final_flat", sens[("итоговый", "плоский")]["loss"], "pp5")
loss_final_strong = publish("loss_final_strong", sens[("итоговый", "сильный")]["loss"], "pp5")
loss_rub_early = publish("loss_rub_early", sens[("ранний", "плоский")]["loss_rub"], "int")
loss_rub_final = publish("loss_rub_final", sens[("итоговый", "плоский")]["loss_rub"], "int")
loss_ratio_early = publish("loss_ratio_early", sens[("ранний", "плоский")]["ratio"], "f2")
loss_ratio_final = publish("loss_ratio_final", sens[("итоговый", "плоский")]["ratio"], "f2")
decision_early = publish("decision_early", same_decision("ранний"), "str")
decision_final = publish("decision_final", same_decision("итоговый"), "str")
same_decision_early = publish("same_decision_early", "да" if decision_early.startswith("одно") else "нет", "str")
same_decision_final = publish("same_decision_final", "да" if decision_final.startswith("одно") else "нет", "str")

# Число сэмплов под требуемую MCSE: S ≥ p·(1 − p)/target², где p·(1 − p) взято по наибольшему среди всех расчётов
mc_draws_needed = publish("mc_draws_needed", math.ceil(max_pq / PLAN["mc_se_target"] ** 2), "int")

slices_table = pd.DataFrame([
    {"срез": "ранний", "A: пользователей": n_early_a, "A: заказов": x_early_a, "конверсия A": format_number(conv_early_a, "pct2"),
     "B: пользователей": n_early_b, "B: заказов": x_early_b, "конверсия B": format_number(conv_early_b, "pct2")},
    {"срез": "итоговый", "A: пользователей": n_final_a, "A: заказов": x_final_a, "конверсия A": format_number(conv_final_a, "pct2"),
     "B: пользователей": n_final_b, "B: заказов": x_final_b, "конверсия B": format_number(conv_final_b, "pct2")},
])
print(f"A1: P(B > A) на раннем срезе — плоский {format_number(p_early_flat, 'f4')}, слабый {format_number(p_early_weak, 'f4')}, "
      f"сильный {format_number(p_early_strong, 'f4')}; на итоговом — {format_number(p_final_flat, 'f4')}, {format_number(p_final_weak, 'f4')}, "
      f"{format_number(p_final_strong, 'f4')}; Монте-Карло {format_number(p_mc_early_flat, 'f4')} (MCSE {format_number(mcse_early_flat, 'f4')}); "
      f"потери в долях порога: ранний {format_number(loss_ratio_early, 'f2')}, итоговый {format_number(loss_ratio_final, 'f2')}; "
      f"решение: {decision_early} / {decision_final}")
print(slices_table.to_string(index=False))
sens_table
