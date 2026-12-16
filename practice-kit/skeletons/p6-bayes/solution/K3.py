"""Эталон шага K3 «Вывод для продакта и ответ коллеге» — каркас p6-bayes, тип шага decide.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: счётчики и чувствительность (A1), потери, контрольная метрика и решение по плану (K1), картина (K2), план (D1).
Артефакт: таблица «вероятность превосходства и p-value» по срезам, отчёт владельцу из четырёх разделов
(решение — оба условия плана: потери и контрольная метрика) и ответ коллеге с числами раннего среза.
Инструменты: z_test_props.
Проверки: check/K3.py — report_sections, decision_matches_rule, colleague_reply_consistent, pvalue_matches_key.
"""
NUMBERS = (
    "z_early",
    "p_one_early",
    "p_two_early",
    "z_final",
    "p_one_final",
    "p_two_final",
    "gap_early",
    "gap_final",
    "colleague_verdict",
    "what_next",
)

# ---- P(B > A) рядом с p-value: один и тот же эффект, разные вопросы. Одностороннее p-value отвечает
# «как часто при H0 эффект не меньше увиденного», P(B > A) — «какова масса апостериора правее нуля при этом приоре».
pv_rows = []
pv = {}
for slice_name, n_a, x_a, n_b, x_b in SLICES:
    one = z_test_props(x_a, n_a, x_b, n_b, float(plan["alpha"]), alternative="greater")
    two = z_test_props(x_a, n_a, x_b, n_b, float(plan["alpha"]))
    p_flat = sens[(slice_name, "плоский")]["p_exact"]
    pv[slice_name] = {"one": one, "two": two, "p_flat": p_flat}
    pv_rows.append({
        "срез": slice_name, "эффект B − A": two["effect"], "z": two["z"],
        "p-value двустороннее": two["p_value"], "p-value одностороннее": one["p_value"],
        "1 − p-value одностороннее": 1.0 - one["p_value"], "P(B > A) плоский": p_flat,
        "расхождение": abs(p_flat - (1.0 - one["p_value"])),
        "P(B > A) слабый": sens[(slice_name, "слабый")]["p_exact"], "P(B > A) сильный": sens[(slice_name, "сильный")]["p_exact"],
    })
pvalue_table = pd.DataFrame(pv_rows)
z_early = publish("z_early", pv["ранний"]["two"]["z"], "f2")
p_one_early = publish("p_one_early", pv["ранний"]["one"]["p_value"], "p3")
p_two_early = publish("p_two_early", pv["ранний"]["two"]["p_value"], "p3")
z_final = publish("z_final", pv["итоговый"]["two"]["z"], "f2")
p_one_final = publish("p_one_final", pv["итоговый"]["one"]["p_value"], "p3")
p_two_final = publish("p_two_final", pv["итоговый"]["two"]["p_value"], "p3")
gap_early = publish("gap_early", abs(pv["ранний"]["p_flat"] - (1.0 - pv["ранний"]["one"]["p_value"])), "pp5")
gap_final = publish("gap_final", abs(pv["итоговый"]["p_flat"] - (1.0 - pv["итоговый"]["one"]["p_value"])), "pp5")
# Для печати — форматы реестра; числовая таблица остаётся для проверок
pvalue_table_text = pvalue_table.copy()
for column, fmt in (("эффект B − A", "pp2"), ("z", "f2"), ("p-value двустороннее", "p3"), ("p-value одностороннее", "p3"),
                    ("1 − p-value одностороннее", "f4"), ("P(B > A) плоский", "f4"), ("P(B > A) слабый", "f4"), ("P(B > A) сильный", "f4")):
    texts = []
    for value in pvalue_table[column]:
        texts.append(format_number(value, fmt))
    pvalue_table_text[column] = texts
gaps = []
for value in pvalue_table["расхождение"]:
    gaps.append(f"{value:.1e}")
pvalue_table_text["расхождение"] = gaps

# ---- Отчёт владельцу: Решение → основание → условия → следующий шаг. Решение — по правилу плана целиком (K1):
# правило потерь при всех приорах И неухудшение по контрольной метрике из файла плана; следующий шаг — по коду решения.
launch_final = True
for prior_name in PRIORS:
    if not sens[("итоговый", prior_name)]["launch"]:
        launch_final = False
launch_early = True
for prior_name in PRIORS:
    if not sens[("ранний", prior_name)]["launch"]:
        launch_early = False
guard_note = (f"верхняя граница {format_number(ni_upper, 'pp3')} "
              f"{'не выше' if ni_proven else 'выше'} границы {format_number(float(plan['ni_margin']), 'pp3')} из файла плана")
if launch_early:
    early_note = "на раннем срезе правило потерь тоже выполнено"
else:
    early_note = "на раннем срезе правило потерь не выполнено — не запускать"
if decision_code == "rollout":
    final_note = "на моменте решения оба условия плана выполнены"
elif launch_final:
    final_note = f"на моменте решения правило потерь выполнено, но второе условие плана — неухудшение по контрольной метрике — {ni_verdict} ({guard_note}): итог — не запускать (hold)"
else:
    final_note = "на моменте решения правило потерь не выполнено"
colleague_verdict = publish("colleague_verdict", early_note + "; " + final_note, "str")
if decision_code == "rollout":
    what_next = publish("what_next", "поэтапная выкатка B: на полной волне следить за конверсией, средним чеком и долей ошибок оплаты; "
                                     "при изменении ценности заказа или горизонта пересчитать порог до следующего решения", "str")
elif launch_final:
    if harm_detected:
        why_hold = "доля ошибок оплаты в B выше границы плана — вред обнаружен"
    else:
        why_hold = "данные не различают разницу с границей плана — интервал шире границы, «не доказано» здесь не «безвредно»"
    what_next = publish("what_next", f"B не запускать (hold): правило потерь выполнено, но неухудшение по контрольной метрике {ni_verdict} "
                                     f"({guard_note}): {why_hold}; границу и объём следующего теста согласовать заново до данных, "
                                     f"этот тест не продлевать и не досматривать", "str")
else:
    what_next = publish("what_next", f"B не запускать (hold): правило потерь не выполнено ({decision_final}); "
                                     f"приор и порог согласовать до следующего теста, этот тест не продлевать", "str")
# Запас (или дефицит) до порога в рублях — при плоском приоре; пометка о чувствительности — по флагу решения.
# Числа в текстах — в форматах реестра (format_number): те же строки, что в плейсхолдерах разбора.
if loss_margin_rub >= 0:
    margin_text = f"запас до порога {format_number(loss_margin_rub, 'int')} ₽"
else:
    margin_text = f"дефицит до порога {format_number(-loss_margin_rub, 'int')} ₽"
if same_decision_final == "да":
    robust_text = "решение одно при всех приорах плана"
else:
    robust_text = "решение зависит от приора: " + decision_final
dups_removed = rows_raw - rows_after_dups
report = pd.DataFrame([
    {"раздел": "Решение", "текст": f"{decision_plan}; {margin_text} на горизонте {format_number(horizon_days, 'int')} дней"},
    {"раздел": "Основание", "текст": f"на моменте решения ожидаемые потери при плоском приоре {format_number(loss_rub_final, 'int')} ₽ = "
                                      f"{format_number(loss_ratio_final, 'f2')} порога, при сильном {format_number(loss_ratio_final_strong, 'f2')} порога; "
                                      f"P(B > A) от {format_number(p_final_flat, 'f4')} до {format_number(p_final_strong, 'f4')} по приорам плана; "
                                      f"p-value двустороннее {format_number(p_two_final, 'p3')}; потери Монте-Карло {format_number(loss_mc_final_flat, 'int')} ₽ "
                                      f"при MCSE {format_number(loss_mcse_final_flat, 'int')} ₽; контрольная метрика «{plan['metric_guard']}»: "
                                      f"доля ошибок A {format_number(guard_rate_a, 'pct2')}, B {format_number(guard_rate_b, 'pct2')}, "
                                      f"{guard_note}, p-value против вреда {format_number(guard_p, 'p3')}"},
    {"раздел": "Условия", "текст": f"данные очищены: {format_number(dups_removed, 'int')} дублей, {format_number(users_excluded, 'int')} пользователей "
                                   f"в обеих группах; SRM p-value {format_number(srm_pvalue, 'p3')}; тест остановлен один раз — в конце дня "
                                   f"{format_number(decision_day, 'int')}; {robust_text}; ценность заказа одинакова в группах — {value_same} "
                                   f"(p-value {format_number(aov_p, 'p3')}); контрольная метрика — частотный заслон с границей из файла плана, "
                                   f"потери по ней не считают; апостериорный интервал описывает конверсию при этой модели и приоре, "
                                   f"а не частоту накрытия"},
    {"раздел": "Следующий шаг", "текст": what_next},
])

# ---- Ответ коллеге: по плану, а не по спору о приорах — числа раннего среза
above = p_early_flat > colleague_threshold
if above:
    versus_threshold = f"это выше порога {format_number(colleague_threshold, 'f2')} правила коллеги"
else:
    versus_threshold = f"это ниже порога {format_number(colleague_threshold, 'f2')} правила коллеги: само правило коллеги не выполнено"
colleague_reply = (
    f"P(B > A) на раннем срезе — {format_number(p_early_flat, 'f4')} при плоском приоре и {format_number(p_early_weak, 'f4')} "
    f"при слабом: {versus_threshold}. Но при сильном приоре из плана — {format_number(p_early_strong, 'f4')}, а ожидаемые потери "
    f"{format_number(loss_rub_early, 'int')} ₽ = {format_number(loss_ratio_early, 'f2')} порога: вероятность превосходства не учитывает, "
    f"сколько мы теряем при ошибке. {colleague_verdict.capitalize()}; решаем в конце дня {format_number(decision_day, 'int')}, как записано в плане."
)
print(pvalue_table_text.to_string(index=False))
print(colleague_reply)
report
