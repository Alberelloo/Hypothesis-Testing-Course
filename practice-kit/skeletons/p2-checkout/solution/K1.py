"""Эталон шага K1 «Эффект и интервал по трём метрикам» — каркас p2-checkout, тип estimate.

Входы: таблица пользователя, счётчики групп и назначения (L1), план и условия, z_alpha (D1, A1).
Артефакт: оценки по основной (двусторонний z-тест и интервал), контрольной (односторонний тест на вред,
неухудшение против границы плана) и вторичной (z-тест средних, поправка Холма внутри семейства) метрикам;
слово решения по правилу плана; эффект в заказах в день; накопленный эффект по дням назначения — справочно.
Части `# %%` — ячейки teacher-ноутбука; проверки — check/K1.py (исполняются на сборке).
"""
import math
from statistics import NormalDist

import pandas as pd

z_one = NormalDist().inv_cdf(1.0 - alpha)
ni_margin = float(plan["ni_margin"])

# %% Основная метрика — двусторонний z-тест и интервал

NUMBERS = (
    "x_a", "x_b", "p_b", "effect_primary", "relative_primary", "se_primary", "z_primary", "ci_primary",
    "ci_primary_lo", "ci_primary_hi", "p_primary",
    "g_a", "g_b", "guard_a", "guard_b", "effect_guard", "p_guard_one_sided", "ni_upper", "ni_lower",
    "ni_p", "ni_margin_rel", "ni_verdict",
    "aov_a", "aov_b", "effect_secondary", "relative_secondary", "se_secondary", "ci_secondary",
    "p_secondary", "family_size", "p_secondary_holm",
    "decision", "effect_primary_daily", "days_positive",
)

grp = user_level["group"]
x_a = publish("x_a", int(user_level.loc[grp == "A", "order"].sum()), "int")
x_b = publish("x_b", int(user_level.loc[grp == "B", "order"].sum()), "int")
# Сторона теста — из плана: двусторонний; если план объявил односторонний, его альтернатива — рост в B.
primary = z_test_props(x_a, n_a, x_b, n_b, alpha, "two-sided" if plan["primary_two_sided"] else "greater")
p_b = publish("p_b", primary["p_b"], "pct2")
effect_primary = publish("effect_primary", primary["effect"], "pp3")
relative_primary = publish("relative_primary", primary["relative"], "pct1")
se_primary = publish("se_primary", primary["se"], "pp3")
z_primary = publish("z_primary", primary["z"], "f2")
ci_primary = publish("ci_primary", primary["ci"], "ci:pp3")
ci_primary_lo = publish("ci_primary_lo", primary["ci"][0], "pp3")
ci_primary_hi = publish("ci_primary_hi", primary["ci"][1], "pp3")
p_primary = publish("p_primary", primary["p_value"], "p3")

# %% Контрольная метрика — вред и неухудшение

g_a = publish("g_a", int(user_level.loc[grp == "A", "payment_error"].sum()), "int")
g_b = publish("g_b", int(user_level.loc[grp == "B", "payment_error"].sum()), "int")
harm = z_test_props(g_a, n_a, g_b, n_b, alpha, "greater")      # вред: рост доли в B, SE с объединением при H0
ni = ni_test(g_a, n_a, g_b, n_b, ni_margin, alpha)             # неухудшение: SE без объединения, граница плана
guard_a = publish("guard_a", ni["p_a"], "pct2")
guard_b = publish("guard_b", ni["p_b"], "pct2")
effect_guard = publish("effect_guard", ni["effect"], "pp2")
p_guard_one_sided = publish("p_guard_one_sided", harm["p_value"], "p3")
ni_upper = publish("ni_upper", ni["upper"], "pp3")
ni_lower = publish("ni_lower", ni["effect"] - z_one * ni["se"], "pp3")
ni_p = publish("ni_p", ni["p_ni"], "p3")
ni_margin_rel = publish("ni_margin_rel", ni_margin / guard_a, "pct1")
ni_verdict = publish("ni_verdict", "доказано" if ni["proven"] else "не доказано", "str")

# %% Вторичная метрика — средний чек покупателя, поправка Холма внутри семейства

rev_a = user_level.loc[(grp == "A") & (user_level["order"] == 1), "revenue"].to_numpy(dtype=float)
rev_b = user_level.loc[(grp == "B") & (user_level["order"] == 1), "revenue"].to_numpy(dtype=float)
secondary = z_test_means(rev_a.mean(), rev_a.var(ddof=1), len(rev_a), rev_b.mean(), rev_b.var(ddof=1), len(rev_b), alpha)
aov_a = publish("aov_a", secondary["mean_a"], "f1")
aov_b = publish("aov_b", secondary["mean_b"], "f1")
effect_secondary = publish("effect_secondary", secondary["effect"], "f1")
relative_secondary = publish("relative_secondary", secondary["relative"], "pct1")
se_secondary = publish("se_secondary", secondary["se"], "f1")
ci_secondary = publish("ci_secondary", secondary["ci"], "ci:f1")
p_secondary = publish("p_secondary", secondary["p_value"], "p3")
family_size = publish("family_size", int(plan["secondary_family_size"]), "int", kind="condition")
p_secondary_holm = publish("p_secondary_holm", min(1.0, p_secondary * family_size), "p3")   # Холм при m = 1

# %% Решение по правилу плана, эффект в заказах в день, таблица оценок

decision = publish("decision", apply_decision_rule(primary, ni, alpha), "decision")
effect_primary_daily = publish("effect_primary_daily", effect_primary * float(plan["users_per_day"]), "int")
estimates_table = pd.DataFrame([
    {"метрика": f"`{plan['metric_primary']}` (основная)", "A": format_number(p_a, "pct2"), "B": format_number(p_b, "pct2"),
     "эффект B − A": format_number(effect_primary, "pp3"),
     "интервал": format_number((ci_primary_lo, ci_primary_hi), "ci:pp3"),
     "p-value": format_number(p_primary, "p3"), "вердикт": "эффект есть" if p_primary < alpha else "не значимо"},
    {"метрика": f"`{plan['metric_guard']}` (контрольная)", "A": format_number(guard_a, "pct2"),
     "B": format_number(guard_b, "pct2"), "эффект B − A": format_number(effect_guard, "pp2"),
     "интервал": f"[{format_number(ni_lower, 'pp3')}; {format_number(ni_upper, 'pp3')}]",
     "p-value": format_number(p_guard_one_sided, "p3"),
     "вердикт": ("вред есть" if p_guard_one_sided < alpha else "вред не доказан") + "; неухудшение " + ni_verdict},
    {"метрика": f"`{plan['metric_secondary']}` (вторичная)", "A": format_number(aov_a, "f1") + " ₽",
     "B": format_number(aov_b, "f1") + " ₽", "эффект B − A": format_number(effect_secondary, "f1") + " ₽",
     "интервал": format_number(ci_secondary, "ci:f1") + " ₽", "p-value": format_number(p_secondary_holm, "p3"),
     "вердикт": "интервал накрывает ноль" if ci_secondary[0] <= 0.0 <= ci_secondary[1] else "интервал не накрывает ноль"},
])
display(estimates_table)

# %% Накопленный эффект по дням назначения — справочно

start_ts = pd.Timestamp(plan["start_date"])
assign_day = (assignments[["user_id", "assign_date"]].drop_duplicates("user_id"))
assign_day = assign_day.assign(day=(pd.to_datetime(assign_day["assign_date"]) - start_ts).dt.days + 1)
ul = user_level.merge(assign_day[["user_id", "day"]], on="user_id", how="left")
assert ul["day"].notna().all() and ul["day"].between(1, int(plan["days"])).all(), "дата назначения вне окна"
days = list(range(1, int(plan["days"]) + 1))
daily_tables = {}
for key in ("order", "payment_error"):
    rows = []
    for t in days:
        part = ul[ul["day"] <= t]
        a_t = part[part["group"] == "A"]
        b_t = part[part["group"] == "B"]
        r = z_test_props(int(a_t[key].sum()), len(a_t), int(b_t[key].sum()), len(b_t), alpha)
        rows.append({"день": t, "A": len(a_t), "B": len(b_t), "эффект, п.п.": r["effect"] * 100.0,
                     "низ": r["ci"][0] * 100.0, "верх": r["ci"][1] * 100.0})
    daily_tables[key] = pd.DataFrame(rows)
daily = daily_tables["order"]
days_positive = publish("days_positive", int((daily["эффект, п.п."] > 0.0).sum()), "int")
display(daily.round(3))
