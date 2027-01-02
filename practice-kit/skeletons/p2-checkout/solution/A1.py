"""Эталон шага A1 «Проверка плана на данных: сплит и условия теста» — каркас p2-checkout, тип validate.

Входы: счётчики групп и таблица пользователя (L1), план и условия (D1).
Артефакт: таблица проверок плана — сплит против плана (хи-квадрат, одна степень свободы), базовая доля,
условия нормального приближения, MDE при фактическом объёме.
Части `# %%` — ячейки teacher-ноутбука; проверки — check/A1.py (исполняются на сборке).
"""
import math
from statistics import NormalDist

import pandas as pd

# %% Проверка сплита

NUMBERS = (
    "share_b_hat", "srm_expected_b", "srm_chi2", "srm_pvalue", "p_a", "p_pool", "np_min",
    "mde_share_abs", "mde_share_rel", "mde_vs_plan", "volume_verdict",
)

n_total = n_a + n_b
share_b_hat = publish("share_b_hat", n_b / n_total, "pct1")
srm_expected_b = publish("srm_expected_b", n_total * share_b, "int")
expected_a = n_total * (1.0 - share_b)
srm_chi2 = publish("srm_chi2",
                   (n_a - expected_a) ** 2 / expected_a + (n_b - srm_expected_b) ** 2 / srm_expected_b, "f2")
srm_pvalue = publish("srm_pvalue", math.erfc(math.sqrt(srm_chi2 / 2.0)), "p3")   # P(χ² с 1 d.f. ≥ x)

# %% Базовая доля и условия нормального приближения

x_a_log = int(user_level.loc[user_level["group"] == "A", "order"].sum())
x_b_log = int(user_level.loc[user_level["group"] == "B", "order"].sum())
p_a = publish("p_a", x_a_log / n_a, "pct2")
p_pool = publish("p_pool", (x_a_log + x_b_log) / n_total, "pct2")
np_min = publish("np_min", min(n_a * p_pool, n_a * (1.0 - p_pool), n_b * p_pool, n_b * (1.0 - p_pool)), "int")

# %% MDE при фактическом объёме

z_alpha = NormalDist().inv_cdf(1.0 - alpha / 2.0)
z_power = NormalDist().inv_cdf(power)
mde_plan = float(plan["mde_abs"])
mde_share_abs = publish("mde_share_abs",
                        (z_alpha + z_power) * math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n_a + 1.0 / n_b)), "pp2")
mde_share_rel = publish("mde_share_rel", mde_share_abs / p_pool, "pct1")
mde_vs_plan = publish("mde_vs_plan", mde_share_abs / mde_plan, "pct1")
volume_verdict = publish("volume_verdict", "хватает" if mde_share_abs <= mde_plan else "не хватает", "str")

# %% Таблица проверок

checks_table = pd.DataFrame([
    {"проверка": "сплит: доля B против плана (хи-квадрат, 1 d.f.)",
     "результат": (f"{format_number(share_b_hat, 'pct1')} против {format_number(share_b, 'pct1')}; "
                   f"p-value {format_number(srm_pvalue, 'p3')} при пороге {format_number(srm_threshold, 'p3')}"),
     "вердикт": "ок" if srm_pvalue >= srm_threshold else "стоп"},
    {"проверка": "базовая доля A против плана",
     "результат": f"{format_number(p_a, 'pct2')} против {format_number(p_base, 'pct2')}",
     "вердикт": "ок" if abs(p_a - p_base) <= 2.0 * math.sqrt(p_base * (1.0 - p_base) / n_a) else "внимание"},
    {"проверка": "условия нормального приближения: n·p и n·(1−p) в каждой группе",
     "результат": f"не меньше {format_number(np_min, 'int')} при объединённой доле {format_number(p_pool, 'pct2')}",
     "вердикт": "ок" if np_min >= 5 else "стоп"},
    {"проверка": "MDE при фактическом объёме против плана",
     "результат": (f"{format_number(mde_share_abs, 'pp2')} = {format_number(mde_vs_plan, 'pct1')} от "
                   f"{format_number(mde_plan, 'pp2')}"),
     "вердикт": volume_verdict},
])
display(checks_table)
