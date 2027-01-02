"""Эталон шага A1 «Проверки пилота: сплит, баланс групп и мощность на данных» — каркас p3-offline, тип validate.

Входы: таблица «пользователь × группа» и счётчики (L1), план и бюджет (D1).
Артефакт: таблица проверок — сплит в целом и по разрезам (хи-квадрат против сплита плана), баланс платформы (PSI),
условия нормального приближения, MDE и мощность при фактическом объёме — по пользователям и наивно по сессиям.
Части `# %%` — ячейки teacher-ноутбука; проверки — check/A1.py (исполняются на сборке).
"""
import math
from statistics import NormalDist

import pandas as pd

PSI_THRESHOLD = 0.1                      # порог PSI — константа метода, а не результат

# %% Сплит в целом и по разрезам

NUMBERS = (
    "share_b_hat", "srm_expected_b", "srm_chi2", "srm_pvalue", "srm_segments", "srm_min_pvalue", "p_a", "p_pool",
    "np_min", "mobile_a", "mobile_b", "psi", "psi_threshold", "balance_verdict", "se_users", "se_sessions",
    "se_ratio", "mde_users", "mde_sessions", "mde_vs_breakeven", "power_users", "power_sessions", "volume_verdict",
)

n_total = n_a + n_b
share_b_hat = publish("share_b_hat", n_b / n_total, "pct1")
srm_expected_b = publish("srm_expected_b", n_total * share_b, "int")
srm_expected_a = n_total * (1.0 - share_b)
srm_chi2 = publish("srm_chi2", (n_a - srm_expected_a) ** 2 / srm_expected_a
                   + (n_b - srm_expected_b) ** 2 / srm_expected_b, "f2")
srm_pvalue = publish("srm_pvalue", math.erfc(math.sqrt(srm_chi2 / 2.0)), "p3")   # P(χ²₁ ≥ x)


def chi2_pvalue(n_a_s: int, n_b_s: int, share: float) -> float:
    """p-value хи-квадрат с одной степенью свободы: счётчики A и B разреза против сплита плана `share`."""
    total = n_a_s + n_b_s
    e_b = total * share
    e_a = total - e_b
    chi2 = (n_b_s - e_b) ** 2 / e_b + (n_a_s - e_a) ** 2 / e_a
    return math.erfc(math.sqrt(chi2 / 2.0))


segments = []
for col, label in (("platform", "платформа"), ("week", "неделя входа")):
    for value, part in user_level.groupby(col):
        a_s = int((part["group"] == "A").sum())
        b_s = int((part["group"] == "B").sum())
        p_s = chi2_pvalue(a_s, b_s, share_b)
        segments.append({"разрез": label, "значение": value, "A": a_s, "B": b_s,
                         "доля B": format_number(b_s / (a_s + b_s), "pct1"), "p-value": format_number(p_s, "p3"),
                         "p": p_s})
srm_table = pd.DataFrame(segments).drop(columns="p")
srm_segments = publish("srm_segments", len(srm_table), "int")
srm_min_pvalue = publish("srm_min_pvalue", min(s["p"] for s in segments), "p3")
display(srm_table)

# %% Баланс платформы: PSI

platforms = sorted(user_level["platform"].unique())
group_a = user_level[user_level["group"] == "A"]
group_b = user_level[user_level["group"] == "B"]
shares_a = group_a["platform"].value_counts(normalize=True).reindex(platforms, fill_value=0.0)
shares_b = group_b["platform"].value_counts(normalize=True).reindex(platforms, fill_value=0.0)
mobile_a = publish("mobile_a", float(shares_a.get("mobile", 0.0)), "pct1")
mobile_b = publish("mobile_b", float(shares_b.get("mobile", 0.0)), "pct1")
psi = publish("psi", psi_balance(list(shares_a), list(shares_b)), "f4")
psi_threshold = publish("psi_threshold", PSI_THRESHOLD, "f2")
balance_verdict = publish("balance_verdict", "сбалансировано" if psi < PSI_THRESHOLD else "разбаланс", "str")
display(pd.DataFrame([{"платформа": p, "доля в A": format_number(shares_a[p], "pct1"),
                       "доля в B": format_number(shares_b[p], "pct1")} for p in platforms]))

# %% MDE и мощность при фактическом объёме: по пользователям и наивно по сессиям

x_a_log = int(group_a["order"].sum())
x_b_log = int(group_b["order"].sum())
p_a = publish("p_a", x_a_log / n_a, "pct2")
p_pool = publish("p_pool", (x_a_log + x_b_log) / n_total, "pct2")
np_min = publish("np_min", min(n_a * p_pool, n_a * (1.0 - p_pool), n_b * p_pool, n_b * (1.0 - p_pool)), "int")
z_alpha = NormalDist().inv_cdf(1.0 - alpha / 2.0)
z_power = NormalDist().inv_cdf(power)
se_users = publish("se_users", math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n_a + 1.0 / n_b)), "pp3")
sessions_a = int(group_a["sessions"].sum())
sessions_b = int(group_b["sessions"].sum())
se_sessions = publish("se_sessions", math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / sessions_a + 1.0 / sessions_b)), "pp3")
se_ratio = publish("se_ratio", se_users / se_sessions, "f2")
mde_users = publish("mde_users", (z_alpha + z_power) * se_users, "pp2")
mde_sessions = publish("mde_sessions", (z_alpha + z_power) * se_sessions, "pp2")
mde_vs_breakeven = publish("mde_vs_breakeven", mde_users / breakeven, "pct1")
power_users = publish("power_users", power_at_volume(n_a, n_b, p_pool, breakeven, alpha), "f3")
power_sessions = publish("power_sessions", power_at_volume(sessions_a, sessions_b, p_pool, breakeven, alpha), "f3")
volume_verdict = publish("volume_verdict", "хватает" if mde_users <= breakeven else "не хватает", "str")
display(pd.DataFrame([
    {"единица анализа": "пользователь (верно)", "n A": n_a, "n B": n_b, "SE": format_number(se_users, "pp3"),
     "MDE": format_number(mde_users, "pp2"), "мощность при пороге окупаемости": format_number(power_users, "f3")},
    {"единица анализа": "сессия (наивно)", "n A": sessions_a, "n B": sessions_b, "SE": format_number(se_sessions, "pp3"),
     "MDE": format_number(mde_sessions, "pp2"), "мощность при пороге окупаемости": format_number(power_sessions, "f3")},
]))

# %% Таблица проверок

checks_table = pd.DataFrame([
    {"проверка": "сплит в целом: доля B против плана (хи-квадрат, 1 d.f.)",
     "результат": f"{format_number(share_b_hat, 'pct1')} против {format_number(share_b, 'pct1')}, "
                  f"p-value {format_number(srm_pvalue, 'p3')}",
     "вердикт": "ок" if srm_pvalue >= srm_threshold else "стоп"},
    {"проверка": "сплит по разрезам: платформа и неделя входа",
     "результат": f"минимальное p-value {format_number(srm_min_pvalue, 'p3')} по {srm_segments} разрезам "
                  f"при пороге {format_number(srm_threshold, 'p3')}",
     "вердикт": "ок" if srm_min_pvalue >= srm_threshold else "стоп"},
    {"проверка": "баланс платформы (PSI)",
     "результат": f"PSI {format_number(psi, 'f4')} при пороге {format_number(psi_threshold, 'f2')}",
     "вердикт": "ок" if psi < PSI_THRESHOLD else "внимание"},
    {"проверка": "условия нормального приближения: n·p и n·(1−p)",
     "результат": f"минимальное ожидаемое число {format_number(np_min, 'int')}", "вердикт": "ок" if np_min >= 5 else "стоп"},
    {"проверка": "MDE при фактическом объёме против порога окупаемости",
     "результат": f"{format_number(mde_users, 'pp2')} = {format_number(mde_vs_breakeven, 'pct1')} от порога; "
                  f"мощность {format_number(power_users, 'f3')}", "вердикт": volume_verdict},
])
display(checks_table)
