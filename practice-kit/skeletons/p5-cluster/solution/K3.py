"""Эталон шага K3 «Решение для владельца» — каркас p5-cluster, тип шага decide.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: эффект, ICC, дизайн-эффект и обе SE (K1); число кластеров и MDE (K2); правило плана.
Артефакт: таблица условий правила и отчёт из четырёх разделов «Решение → основание → условия → следующий шаг».
Инструменты: ni_test, apply_decision_rule, DECISION_TEXT.
Проверки: check/K3.py — decision_follows_rule, report_matches_key, naive_not_evidence.
"""
NUMBERS = (
    "g_a",
    "g_b",
    "guard_a_rate",
    "guard_b_rate",
    "guard_effect",
    "ni_upper",
    "ni_p_harm",
    "primary_ok",
    "ni_ok",
    "decision",
    "next_step",
    "report_sections",
)

alpha = float(plan["alpha"])
group_a = users[users["group"] == "A"]
group_b = users[users["group"] == "B"]
g_a = publish("g_a", int(group_a["payment_error"].sum()), "int")
g_b = publish("g_b", int(group_b["payment_error"].sum()), "int")
ni = ni_test(g_a, n_a, g_b, n_b, float(plan["ni_margin"]), alpha)
guard_a_rate = publish("guard_a_rate", float(ni["p_a"]), "pct2")
guard_b_rate = publish("guard_b_rate", float(ni["p_b"]), "pct2")
guard_effect = publish("guard_effect", float(ni["effect"]), "pp2")
ni_upper = publish("ni_upper", float(ni["upper"]), "pp3")
ni_p_harm = publish("ni_p_harm", float(ni["p_harm"]), "p3")

primary_ok_bool = bool(primary["p_value"] < alpha and float(primary["ci"][0]) > 0.0)
ni_ok_bool = bool(ni["proven"])
primary_ok = publish("primary_ok", "да" if primary_ok_bool else "нет", "str")
ni_ok = publish("ni_ok", "да" if ni_ok_bool else "нет", "str")
decision = publish("decision", apply_decision_rule(primary, ni, alpha), "decision")

if decision == "rollout":
    next_step = "выкатывать поэтапно; на полной волне следить за основной и контрольной метрикой по правилу плана"
else:
    next_step = ("новый план: число пользователей на группу из шага «Сколько кластеров нужно» и правило решения, "
                 "зафиксированное до данных; текущий тест не продлевать")
publish("next_step", next_step, "str")

conditions = pd.DataFrame([
    {"условие": "основная метрика на уровне пользователя: p-value ниже α и нижняя граница интервала выше нуля",
     "выполнено": "да" if primary_ok_bool else "нет",
     "основание": f"эффект {primary['effect']:.4f}, интервал [{primary['ci'][0]:.4f}; {primary['ci'][1]:.4f}], "
                  f"p-value {primary['p_value']:.4g}"},
    {"условие": "неухудшение по контрольной метрике: верхняя граница одностороннего интервала не выше границы плана",
     "выполнено": "да" if ni_ok_bool else "нет",
     "основание": f"верхняя граница {ni['upper']:.4f} против границы {plan['ni_margin']:.4f}, "
                  f"p-value теста на вред {ni['p_harm']:.4g}"},
])
report = pd.DataFrame([
    {"раздел": "Решение",
     "содержание": f"{DECISION_TEXT[decision]}; основная метрика на уровне пользователя: "
                   f"{'условие выполнено' if primary_ok_bool else 'условие не выполнено'}; неухудшение: "
                   f"{'доказано' if ni_ok_bool else 'не доказано'}"},
    {"раздел": "Основание",
     "содержание": f"эффект на пользователя {primary['effect']:.4f} с интервалом "
                   f"[{primary['ci'][0]:.4f}; {primary['ci'][1]:.4f}], p-value {primary['p_value']:.4g}; наивный тест "
                   f"по сессиям даёт p-value {p_naive:.4g} при заниженной SE {se_naive:.4f}; кластерно-робастный тест "
                   f"CR1 — p-value {p_cr1:.4g}, SE {se_cr1:.4f}. Наивная значимость не является основанием для решения: "
                   f"она показывает цену неверной единицы анализа"},
    {"раздел": "Условия",
     "содержание": f"единица анализа — пользователь; ICC сессионной копии {icc_hat:.3f} и дизайн-эффект для "
                   f"неравных размеров {de_unequal:.3f} относятся к этой метрике, уровню и горизонту; перестановки "
                   f"на уровне кластеров: {placebo_repeats} повторов, сид {placebo_seed}; число пользователей на "
                   f"группу по плану — {n_plan_b}; достижимый MDE при текущем объёме — {mde_current:.4f}"},
    {"раздел": "Следующий шаг", "содержание": next_step},
])
report_sections = publish("report_sections", len(report), "int")
print(f"K3: {DECISION_TEXT[decision]}; значимость основной метрики — {'да' if primary_ok_bool else 'нет'} "
      f"(p {p_user:.4g}), неухудшение — {'да' if ni_ok_bool else 'нет'} (верхняя граница {ni_upper:.4f} против "
      f"{plan['ni_margin']:.4f}); наивный p-value {p_naive:.4g} не основание; {next_step}")
conditions, report
