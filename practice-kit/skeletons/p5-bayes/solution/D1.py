"""Эталон шага D1 «План до данных: порог потерь в рублях, приоры, момент решения» — каркас p5-bayes, тип design.

Входы: условия плана из data/plan.json (базовая доля, MDE, сплит, уровни, поток в день, окно; байесовские поля —
порог потерь в рублях, ценность заказа, горизонт, приоры, уровень интервала, параметры Монте-Карло).
Артефакт: порог потерь в конверсии с обратной проверкой, таблица приоров с источниками и весами, таблица
байесовского плана с правилом из двух условий и моментом решения.
Части `# %%` — ячейки teacher-ноутбука; проверки — check/D1.py (исполняются на сборке).
"""
import json
import math
from pathlib import Path

import pandas as pd

plan = json.loads(Path("data/plan.json").read_text(encoding="utf-8"))

# %% Условия плана до данных

NUMBERS = (
    "p_base", "mde_abs", "share_b", "alpha_plan", "ni_margin", "srm_threshold", "users_per_day", "days", "level",
    "mc_draws", "mc_se_target", "mc_seed",
    "eps_rub", "value_per_order", "horizon_days", "horizon_users", "eps_theta_pp", "eps_theta_vs_mde",
    "early_day", "decision_day", "colleague_threshold", "n_early_plan", "n_final_plan", "prior_weight_early",
    "prior_weight_final", "weak_centre_gap", "strong_centre",
    "decision_rule",
)

p_base = publish("p_base", float(plan["p_base"]), "pct2", kind="condition")
mde_abs = publish("mde_abs", float(plan["mde_abs"]), "pp2", kind="condition")
share_b = publish("share_b", float(plan["share_b"]), "pct1", kind="condition")
alpha_plan = publish("alpha_plan", float(plan["alpha"]), "pct1", kind="condition")
ni_margin = publish("ni_margin", float(plan["ni_margin"]), "pp3", kind="condition")
srm_threshold = publish("srm_threshold", float(plan["srm_threshold"]), "p3", kind="condition")
users_per_day = publish("users_per_day", float(plan["users_per_day"]), "f0", kind="condition")
days = publish("days", int(plan["days"]), "int", kind="condition")
level = publish("level", float(plan["level"]), "pct1", kind="condition")
mc_draws = publish("mc_draws", int(plan["mc_draws"]), "int", kind="condition")
mc_se_target = publish("mc_se_target", float(plan["mc_se_target"]), "f3", kind="condition")
mc_seed = publish("mc_seed", int(plan["mc_seed"]), "int", kind="condition")
guard_metric = next(m["name"] for m in plan["metrics"] if m["role"] == "guard")
secondary_metric = next(m["name"] for m in plan["metrics"] if m["role"] == "secondary")

# %% Мост в рубли: порог потерь в конверсии и обратная проверка

# Порог потерь, ценность заказа и горизонт — решение владельца с аналитиком до данных, а не результат теста.
# Потери в конверсии × ценность заказа × пользователи горизонта = потери в рублях; порог получается обратным делением
# и проверяется обратным умножением — расхождение означало бы перепутанные единицы.
eps_rub = publish("eps_rub", float(plan["eps_rub"]), "int", kind="condition")
value_per_order = publish("value_per_order", float(plan["value_per_order"]), "int", kind="condition")
horizon_days = publish("horizon_days", int(plan["horizon_days"]), "int", kind="condition")
horizon_users = publish("horizon_users", int(round(users_per_day * horizon_days)), "int")
eps_theta = eps_rub / (value_per_order * horizon_users)
eps_theta_pp = publish("eps_theta_pp", eps_theta, "pp5")
assert abs(eps_theta * value_per_order * horizon_users - eps_rub) < 1e-6 * eps_rub, "порог не обращается в рубли: единицы перепутаны"
# Порог много меньше MDE частотного плана: правило потерь замечает и мелкий эффект, который частотный тест не заметил бы
eps_theta_vs_mde = publish("eps_theta_vs_mde", eps_theta / mde_abs, "f4")

# %% Приоры: источники и вес на срезах

# Приоры — до данных, с источником: плоский без информации; слабый — центр на базовой доле плана, около сотни
# наблюдений; сильный — оценка по другой странице (поиск), где конверсия заметно ниже, вес — тысячи наблюдений.
# Вес приора — (a + b)/(a + b + n): доля «псевдонаблюдений» приора в апостериоре группы на данном объёме.
PRIORS = {
    "плоский": (int(plan["prior_flat_a"]), int(plan["prior_flat_b"])),
    "слабый": (int(plan["prior_weak_a"]), int(plan["prior_weak_b"])),
    "сильный": (int(plan["prior_strong_a"]), int(plan["prior_strong_b"])),
}
PRIOR_SOURCE = {
    "плоский": "нет информации о конверсии: любое значение равновозможно",
    "слабый": "историческая конверсия этой же страницы, около сотни наблюдений",
    "сильный": "оценка по другой странице (поиск), где конверсия заметно ниже; вес — тысячи наблюдений",
}
early_day = publish("early_day", int(plan["early_day"]), "int", kind="condition")
decision_day = publish("decision_day", days, "int")
colleague_threshold = publish("colleague_threshold", float(plan["colleague_threshold"]), "f2", kind="condition")
n_early_plan = publish("n_early_plan", int(round(users_per_day * share_b)), "int")
n_final_plan = publish("n_final_plan", int(round(users_per_day * days * share_b)), "int")
prior_rows = []
for prior_name, (a0, b0) in PRIORS.items():
    prior_rows.append({
        "приор": prior_name, "a": a0, "b": b0, "a + b": a0 + b0, "центр": beta_mean(a0, b0),
        "вес на раннем срезе": (a0 + b0) / (a0 + b0 + n_early_plan),
        "вес на моменте решения": (a0 + b0) / (a0 + b0 + n_final_plan),
        "источник": PRIOR_SOURCE[prior_name],
    })
priors_table = pd.DataFrame(prior_rows)
prior_weight_early = publish("prior_weight_early", float(priors_table.loc[priors_table["приор"] == "сильный", "вес на раннем срезе"].iloc[0]), "pct1")
prior_weight_final = publish("prior_weight_final", float(priors_table.loc[priors_table["приор"] == "сильный", "вес на моменте решения"].iloc[0]), "pct1")
weak_centre_gap = publish("weak_centre_gap", abs(beta_mean(*PRIORS["слабый"]) - p_base), "pp2")
strong_centre = publish("strong_centre", beta_mean(*PRIORS["сильный"]), "pct1")
display(priors_table)

# %% Правило решения и момент решения

# Правило — два условия, оба до данных: ожидаемые потери L(B) ниже порога eps_theta при каждом приоре плана
# (первое) и неухудшение по контрольной метрике частотным тестом с границей ni_margin из файла плана (второе).
# Потери по контрольной метрике не считают: её заслон — граница, согласованная владельцем, а не цена ошибки.
# Тексты правила потерь: по нему на шаге A1 сравнивают приоры и срезы; итог по плану — после второго условия (K1).
LAUNCH_TEXT = {True: "запускать B по правилу потерь (потери ниже порога; второе условие — неухудшение по контрольной метрике)",
               False: "не запускать по правилу потерь (потери не ниже порога)"}
decision_rule = publish("decision_rule", str(plan["decision_rule"]), "str", kind="condition")
bayes_plan = pd.DataFrame([
    {"параметр": "порог ожидаемых потерь", "значение": f"{format_number(eps_rub, 'int')} ₽ на горизонте решения"},
    {"параметр": "ценность одного заказа", "значение": f"{format_number(value_per_order, 'int')} ₽; условие моста — одинакова в группах, проверяется на шаге оценки"},
    {"параметр": "горизонт решения", "значение": f"{format_number(horizon_days, 'int')} дней полной выкатки = {format_number(horizon_users, 'int')} пользователей"},
    {"параметр": "порог потерь в конверсии", "значение": f"{eps_theta:.3e} = {format_number(eps_theta_pp, 'pp5')} — {format_number(eps_theta_vs_mde, 'f4')} MDE частотного плана; обратное умножение даёт порог в рублях"},
    {"параметр": "правило решения", "значение": decision_rule},
    {"параметр": "контрольная метрика (второе условие)", "значение": f"{guard_metric}: неухудшение доказано, если верхняя граница "
                                                                      f"одностороннего интервала уровня 1 − {format_number(alpha_plan, 'pct1')} не выше "
                                                                      f"{format_number(ni_margin, 'pp3')} — граница из файла плана; иначе — hold"},
    {"параметр": "ранний срез", "значение": f"конец дня {format_number(early_day, 'int')}: посмотреть, не решать"},
    {"параметр": "момент решения", "значение": f"конец дня {format_number(decision_day, 'int')}: одно решение по правилу плана — потери и контрольная метрика"},
    {"параметр": "правило коллеги (в план не входит)", "значение": f"P(B > A) выше {format_number(colleague_threshold, 'f2')} — катить B: отвечает «кто впереди», а не «сколько стоит ошибка»"},
    {"параметр": "Монте-Карло", "значение": f"{format_number(mc_draws, 'int')} сэмплов на расчёт, сид {format_number(mc_seed, 'int')}, требуемая MCSE {format_number(mc_se_target, 'f3')}"},
])
print(f"D1: порог {format_number(eps_rub, 'int')} ₽ = {eps_theta:.3e} по конверсии ({format_number(eps_theta_pp, 'pp5')} = "
      f"{format_number(eps_theta_vs_mde, 'f4')} MDE); сильный приор весит {format_number(prior_weight_early, 'pct1')} на раннем срезе и "
      f"{format_number(prior_weight_final, 'pct1')} на моменте решения; момент решения — день {format_number(decision_day, 'int')}")
display(bayes_plan)
