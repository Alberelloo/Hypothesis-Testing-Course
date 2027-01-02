"""Эталон шага K1 «Оценка по плану взглядов: траектория, день остановки, честный интервал, решение» — каркас p4-sequential, тип estimate.

Входы: таблица «пользователь × группа» с днём входа (L1); границы, τ, окно (D1); пороги плана (ni_margin, уровни).
Инструменты: msprt_log_lambda, msprt_radius, always_valid_p, apply_decision_rule_sequential.
Артефакт: таблица взглядов (день, n, эффект, SE, Z, граница, повторный интервал, всегда-валидный p), таблица условий
остановки по контрольной метрике, таблица трёх оценок (остановка / конец окна / весь лог) с тремя интервалами, решение.
Части `# %%` — ячейки teacher-ноутбука; проверки — check/K1.py (исполняются на сборке).
"""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

plan = json.loads(Path("data/plan.json").read_text(encoding="utf-8"))

# %% Дневная кумулятивная траектория основной метрики против границ плана

NUMBERS = (
    "p_a_stop", "p_b_stop", "effect_cross", "se_cross", "z_cross", "b_cross", "cross_day", "cross_verdict",
    "g_a_stop", "g_b_stop", "effect_g_stop", "se_g_stop", "tau_g", "g_radius_stop", "ni_upper_stop",
    "ni_day", "ni_verdict", "g_log_lambda_stop", "harm_threshold", "harm_day", "harm_verdict", "stop_day",
    "stopped_early", "last_condition", "stop_verdict", "n_stop", "n_stop_a", "n_stop_b", "effect_stop", "se_stop",
    "z_stop", "b_stop", "ci_naive_stop_lo", "ci_naive_stop_hi", "ci_repeat_stop_lo", "ci_repeat_stop_hi", "ci_cs_stop_lo",
    "ci_cs_stop_hi", "p_always_stop", "msprt_day", "radius_cs_stop", "effect_at_nmax", "se_at_nmax", "ci_at_nmax_lo",
    "ci_at_nmax_hi", "effect_full", "se_full", "ci_full_lo", "ci_full_hi", "optimism_se", "optimism_phrase",
    "primary_ok_phrase", "decision", "effect_point_daily", "effect_lb_daily",
)

alpha = float(plan["alpha"])
ni_margin = float(plan["ni_margin"])
look_days = np.arange(min_days, days_window + 1)
group = users["group"].to_numpy()
day_u = users["day"].to_numpy()


def daily_cumulative(flag: str) -> pd.DataFrame:
    """Кумулятивные оценки эффекта B − A по дням входа: все пользователи, вошедшие не позже дня d.

    SE считается без объединения (для оценки и интервалов), Z — с объединением по доле в обоих группах (для теста H0).
    """
    x = users[flag].to_numpy(dtype=float)
    rows = []
    for d in range(1, days_total + 1):
        m = day_u <= d
        n_a_d, n_b_d = int(((group == "A") & m).sum()), int(((group == "B") & m).sum())
        x_a, x_b = x[(group == "A") & m].sum(), x[(group == "B") & m].sum()
        p_a_d, p_b_d = x_a / n_a_d, x_b / n_b_d
        se = math.sqrt(p_a_d * (1.0 - p_a_d) / n_a_d + p_b_d * (1.0 - p_b_d) / n_b_d)
        p_pool = (x_a + x_b) / (n_a_d + n_b_d)
        se0 = math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n_a_d + 1.0 / n_b_d))
        rows.append({"день": d, "n": n_a_d + n_b_d, "p_a": p_a_d, "p_b": p_b_d, "эффект": p_b_d - p_a_d, "se": se,
                     "z": (p_b_d - p_a_d) / se0, "V": 1.0 / se ** 2})
    return pd.DataFrame(rows)


traj = daily_cumulative("order")
traj["граница"] = np.nan
traj.loc[look_days - 1, "граница"] = boundaries
looks_table = traj.loc[look_days - 1].copy()
display(looks_table.round(4))

in_looks = traj.loc[look_days - 1]
crossed_mask = in_looks["z"].abs().to_numpy() >= np.asarray(boundaries)
primary_crossed = bool(crossed_mask.any())
cross_idx = int(crossed_mask.argmax()) if primary_crossed else len(look_days) - 1
cross_day = publish("cross_day", int(look_days[cross_idx]) if primary_crossed else 0, "int")
z_cross = publish("z_cross", float(in_looks["z"].iloc[cross_idx]), "f2")
b_cross = publish("b_cross", float(boundaries[cross_idx]), "f2")
effect_cross = publish("effect_cross", float(in_looks["эффект"].iloc[cross_idx]), "f4")
se_cross = publish("se_cross", float(in_looks["se"].iloc[cross_idx]), "f4")
cross_verdict = publish("cross_verdict",
                        f"граница пересечена в день {look_days[cross_idx]}" if primary_crossed else "граница не пересечена за окно",
                        "str")
# Всегда-валидный p-value основной метрики по дням с первого (резерв для отчёта вне расписания)
log_lambda_primary = [msprt_log_lambda(float(r["z"]), float(r["V"]), tau) for _, r in traj.iterrows()]
msprt_day = publish("msprt_day", int(next((i + 1 for i, ll in enumerate(log_lambda_primary) if ll >= math.log(1.0 / alpha)), 0)),
                    "int")

# %% Контрольная метрика: всегда-валидная верхняя граница для неухудшения и тест на вред

traj_g = daily_cumulative("payment_error")
g_window = traj_g.loc[days_window - 1]
g_bar = (g_window["p_a"] + g_window["p_b"]) / 2.0
# V_g,max — информация контрольной метрики к концу окна по плану (сплит 1:1): n_max / (4·ḡ·(1 − ḡ)); τ — то же правило, что для основной
v_g_max = n_max / (4.0 * g_bar * (1.0 - g_bar))
tau_g = publish("tau_g", math.sqrt(c_tau / v_g_max), "f5")
harm_threshold = publish("harm_threshold", math.log(2.0 / alpha), "f2")
radius_g = np.asarray([msprt_radius(float(v), tau_g, 2.0 * alpha) for v in traj_g["V"]])
upper_g = traj_g["эффект"].to_numpy() + radius_g
log_lambda_g = [msprt_log_lambda(float(r["z"]), float(r["V"]), tau_g) for _, r in traj_g.iterrows()]
ni_mask = np.asarray([upper_g[d - 1] <= ni_margin for d in look_days])
harm_looks = np.asarray([d for d in look_days if log_lambda_g[d - 1] >= harm_threshold and traj_g["эффект"].iloc[d - 1] > 0])
ni_day = publish("ni_day", int(look_days[ni_mask.argmax()]) if ni_mask.any() else 0, "int")
ni_verdict = publish("ni_verdict", f"неухудшение доказано в день {look_days[ni_mask.argmax()]}" if ni_mask.any()
                     else "неухудшение не доказано за окно", "str")
harm_day = publish("harm_day", int(harm_looks[0]) if len(harm_looks) else 0, "int")
harm_verdict = publish("harm_verdict", f"тест на вред сработал в день {harm_looks[0]}" if len(harm_looks)
                       else "тест на вред не сработал за окно", "str")
harm_ok = bool(len(harm_looks) == 0)
guard_table = traj_g.loc[look_days - 1].copy()
guard_table["верхняя граница"] = upper_g[look_days - 1]
guard_table["ln Λ"] = [log_lambda_g[d - 1] for d in look_days]
guard_table["порог вреда"] = harm_threshold
display(guard_table[["день", "p_a", "p_b", "эффект", "se", "верхняя граница", "ln Λ", "порог вреда"]].round(4))

# %% День остановки по правилу плана: пересечение ∧ неухудшение доказано ∧ вреда нет

ready = crossed_mask & ni_mask & np.asarray([d not in set(harm_looks) for d in look_days])
stopped = bool(ready.any())
stop_pos = int(ready.argmax()) if stopped else len(look_days) - 1
stop_day = publish("stop_day", int(look_days[stop_pos]), "int")
stopped_early = publish("stopped_early", int(stopped), "int")
if stopped:
    last_condition = publish("last_condition", "пересечение границы" if cross_day >= ni_day else "неухудшение по контрольной метрике",
                             "str")
else:
    missing = [name for name, ok in (("пересечение границы", primary_crossed), ("неухудшение по контрольной метрике", bool(ni_mask[stop_pos])),
                                     ("отсутствие вреда", harm_ok)) if not ok]
    last_condition = publish("last_condition", "не выполнено: " + ", ".join(missing), "str")
stop_verdict = publish("stop_verdict", f"тест остановлен в день {look_days[stop_pos]}" if stopped
                       else f"до конца окна условия не выполнены, отчёт на {look_days[stop_pos]}-й день", "str")
row_stop = traj.loc[look_days[stop_pos] - 1]
n_stop = publish("n_stop", int(row_stop["n"]), "int")
n_stop_a = publish("n_stop_a", int((group[day_u <= stop_day] == "A").sum()), "int")
n_stop_b = publish("n_stop_b", int((group[day_u <= stop_day] == "B").sum()), "int")
p_a_stop = publish("p_a_stop", float(row_stop["p_a"]), "pct2")
p_b_stop = publish("p_b_stop", float(row_stop["p_b"]), "pct2")
effect_stop = publish("effect_stop", float(row_stop["эффект"]), "f4")
se_stop = publish("se_stop", float(row_stop["se"]), "f4")
z_stop = publish("z_stop", float(row_stop["z"]), "f2")
b_stop = publish("b_stop", float(boundaries[stop_pos]), "f2")
row_g_stop = traj_g.loc[look_days[stop_pos] - 1]
g_a_stop = publish("g_a_stop", float(row_g_stop["p_a"]), "pct2")
g_b_stop = publish("g_b_stop", float(row_g_stop["p_b"]), "pct2")
effect_g_stop = publish("effect_g_stop", float(row_g_stop["эффект"]), "f4")
se_g_stop = publish("se_g_stop", float(row_g_stop["se"]), "f4")
g_radius_stop = publish("g_radius_stop", float(radius_g[stop_day - 1]), "f4")
ni_upper_stop = publish("ni_upper_stop", float(upper_g[look_days[stop_pos] - 1]), "f4")
g_log_lambda_stop = publish("g_log_lambda_stop", float(log_lambda_g[look_days[stop_pos] - 1]), "f2")
ni_ok = bool(ni_mask[stop_pos])
effect_positive = bool(effect_stop > 0)

# %% Честный интервал в день остановки: наивный, повторный, всегда-валидный; цена ожидания

ci_naive_stop_lo = publish("ci_naive_stop_lo", effect_stop - z_fixed * se_stop, "f4")
ci_naive_stop_hi = publish("ci_naive_stop_hi", effect_stop + z_fixed * se_stop, "f4")
ci_repeat_stop_lo = publish("ci_repeat_stop_lo", effect_stop - b_stop * se_stop, "f4")
ci_repeat_stop_hi = publish("ci_repeat_stop_hi", effect_stop + b_stop * se_stop, "f4")
radius_cs_stop = publish("radius_cs_stop", float(msprt_radius(float(row_stop["V"]), tau, alpha)), "f4")
ci_cs_stop_lo = publish("ci_cs_stop_lo", effect_stop - radius_cs_stop, "f4")
ci_cs_stop_hi = publish("ci_cs_stop_hi", effect_stop + radius_cs_stop, "f4")
p_always_stop = publish("p_always_stop", float(always_valid_p(log_lambda_primary[: int(look_days[stop_pos])])), "p3")
row_nmax = traj.loc[days_window - 1]
effect_at_nmax = publish("effect_at_nmax", float(row_nmax["эффект"]), "f4")
se_at_nmax = publish("se_at_nmax", float(row_nmax["se"]), "f4")
ci_at_nmax_lo = publish("ci_at_nmax_lo", float(row_nmax["эффект"] - boundaries[-1] * row_nmax["se"]), "f4")
ci_at_nmax_hi = publish("ci_at_nmax_hi", float(row_nmax["эффект"] + boundaries[-1] * row_nmax["se"]), "f4")
row_full = traj.loc[days_total - 1]
effect_full = publish("effect_full", float(row_full["эффект"]), "f4")
se_full = publish("se_full", float(row_full["se"]), "f4")
ci_full_lo = publish("ci_full_lo", float(row_full["эффект"] - z_fixed * row_full["se"]), "f4")
ci_full_hi = publish("ci_full_hi", float(row_full["эффект"] + z_fixed * row_full["se"]), "f4")
optimism_se = publish("optimism_se", (effect_stop - effect_at_nmax) / se_stop, "f2")
optimism_phrase = publish("optimism_phrase", "оценка на остановке выше оценки конца окна" if optimism_se > 0
                          else "оценка на остановке не выше оценки конца окна", "str")
estimates_table = pd.DataFrame([
    {"оценка": "день остановки", "день": int(look_days[stop_pos]), "n": int(row_stop["n"]), "эффект": format_number(effect_stop, "f4"),
     "наивный 95%": f"[{format_number(ci_naive_stop_lo, 'f4')}; {format_number(ci_naive_stop_hi, 'f4')}]",
     "повторный 95%": f"[{format_number(ci_repeat_stop_lo, 'f4')}; {format_number(ci_repeat_stop_hi, 'f4')}]",
     "всегда-валидный 95%": f"[{format_number(ci_cs_stop_lo, 'f4')}; {format_number(ci_cs_stop_hi, 'f4')}]",
     "p": format_number(p_always_stop, "p3")},
    {"оценка": "конец окна (если бы не останавливались)", "день": days_window, "n": int(row_nmax["n"]),
     "эффект": format_number(effect_at_nmax, "f4"), "наивный 95%": f"[{format_number(ci_at_nmax_lo, 'f4')}; {format_number(ci_at_nmax_hi, 'f4')}]",
     "повторный 95%": f"[{format_number(ci_at_nmax_lo, 'f4')}; {format_number(ci_at_nmax_hi, 'f4')}]",
     "всегда-валидный 95%": "—", "p": "—"},
    {"оценка": "весь лог (за окном — только для владельца, не для решения)", "день": days_total, "n": int(row_full["n"]),
     "эффект": format_number(effect_full, "f4"), "наивный 95%": f"[{format_number(ci_full_lo, 'f4')}; {format_number(ci_full_hi, 'f4')}]",
     "повторный 95%": "—", "всегда-валидный 95%": "—", "p": "—"},
])
display(estimates_table)

# %% Решение по правилу плана и единицы владельца: заказы в день по нижней границе повторного интервала

ni_result = {"proven": ni_ok, "upper": ni_upper_stop, "margin": ni_margin, "day": ni_day}
primary_ok_phrase = publish("primary_ok_phrase", "да" if (primary_crossed and stopped) else "нет", "str")
decision = publish("decision", apply_decision_rule_sequential(primary_crossed and stopped, effect_positive, ni_result, not harm_ok),
                   "str")
effect_point_daily = publish("effect_point_daily", float(effect_stop * users_per_day), "f0")
effect_lb_daily = publish("effect_lb_daily", float(ci_repeat_stop_lo * users_per_day), "f0")
decision_table = pd.DataFrame([
    {"условие правила": "статистика пересекла границу плана взглядов", "значение": f"|Z| = {abs(z_stop):.2f} против {b_stop:.2f}",
     "выполнено": "да" if (primary_crossed and stopped) else "нет"},
    {"условие правила": "эффект положителен", "значение": f"{format_number(effect_stop, 'f4')}", "выполнено": "да" if effect_positive else "нет"},
    {"условие правила": "неухудшение доказано: верхняя граница ≤ ni_margin",
     "значение": f"{format_number(ni_upper_stop, 'f4')} против {format_number(ni_margin, 'pp3')}", "выполнено": "да" if ni_ok else "нет"},
    {"условие правила": "тест на вред не сработал", "значение": f"ln Λ = {g_log_lambda_stop:.2f} против {harm_threshold:.2f}",
     "выполнено": "да" if harm_ok else "нет"},
    {"условие правила": "решение", "значение": decision, "выполнено": "—"},
    {"условие правила": "эффект владельца, заказов в день (точка; низ повторного интервала)",
     "значение": f"{format_number(effect_point_daily, 'f0')}; {format_number(effect_lb_daily, 'f0')}", "выполнено": "—"},
])
display(decision_table)
