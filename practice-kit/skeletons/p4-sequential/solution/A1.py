"""Эталон шага A1 «Проверки перед прогоном: сплит, поток, где метод перестаёт защищать» — каркас p4-sequential, тип validate.

Входы: таблица «пользователь × группа» с днём входа и дневная сетка (L1); границы, τ, окно (D1); условия плана.
Артефакт: таблица сплита по разрезам, таблица условий нормального приближения на первом взгляде и к концу окна,
таблица A/A-пересплитов (цена подглядывания четырёх правил остановки), таблица оценки после остановки
(завышение и покрытие интервалов при эффекте половина MDE и MDE), сводка проверок с вердиктами.
Части `# %%` — ячейки teacher-ноутбука; проверки — check/A1.py (исполняются на сборке).
"""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

plan = json.loads(Path("data/plan.json").read_text(encoding="utf-8"))

# %% Сплит в целом и по разрезам: платформа и неделя входа

NUMBERS = (
    "share_b_hat", "srm_expected_b", "srm_chi2", "srm_pvalue", "srm_segments", "srm_min_pvalue", "split_verdict",
    "n_first_look", "n_first_a", "n_first_b", "n_aa_users", "n_window", "n_window_a", "n_window_b", "share_b_window",
    "g_share_window",
    "np_min", "np_rule", "conditions_verdict", "aa_repeats", "fpr_mcse", "fpr_peek", "fpr_gst", "fpr_extend",
    "fpr_msprt", "peek_inflation", "aa_verdict", "sim_paths", "stopped_share_half", "estimate_ratio_half",
    "coverage_naive_half", "coverage_repeated_half", "coverage_cs_half", "coverage_naive_any_half", "coverage_cs_any_half",
    "stopped_share_mde", "estimate_ratio_mde", "coverage_naive_mde", "coverage_repeated_mde", "coverage_cs_mde",
    "coverage_mcse_half", "coverage_mcse_mde", "estimation_verdict",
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
    for value, part in users.groupby(col):
        a_s = int((part["group"] == "A").sum())
        b_s = int((part["group"] == "B").sum())
        p_s = chi2_pvalue(a_s, b_s, share_b)
        segments.append({"разрез": label, "значение": value, "A": a_s, "B": b_s,
                         "доля B": format_number(b_s / (a_s + b_s), "pct1"), "p-value": format_number(p_s, "p3"),
                         "p": p_s})
srm_table = pd.DataFrame(segments).drop(columns="p")
srm_segments = publish("srm_segments", len(srm_table), "int")
srm_min_pvalue = publish("srm_min_pvalue", min(s["p"] for s in segments), "p3")
split_verdict = publish("split_verdict", "сплит в норме" if srm_min_pvalue >= float(plan["srm_threshold"])
                        else "стоп: сплит нарушен", "str")
display(srm_table)

# %% Поток и условия нормального приближения: на первом взгляде и к концу окна

day_idx = users["day"].to_numpy() - 1
cum_a = np.cumsum(np.bincount(day_idx[users["group"].to_numpy() == "A"], minlength=days_total))
cum_b = np.cumsum(np.bincount(day_idx[users["group"].to_numpy() == "B"], minlength=days_total))
first_pos = int(min_days) - 1
window_pos = int(days_window) - 1
n_first_a = publish("n_first_a", int(cum_a[first_pos]), "int")
n_first_b = publish("n_first_b", int(cum_b[first_pos]), "int")
n_first_look = publish("n_first_look", int(cum_a[first_pos] + cum_b[first_pos]), "int")
n_window_a = publish("n_window_a", int(cum_a[window_pos]), "int")
n_window_b = publish("n_window_b", int(cum_b[window_pos]), "int")
n_window = publish("n_window", int(cum_a[window_pos] + cum_b[window_pos]), "int")
share_b_window = publish("share_b_window", float(cum_b[window_pos] / (cum_a[window_pos] + cum_b[window_pos])), "pct1")
g_share_window = publish("g_share_window",
                         float(users.loc[users["day"] <= days_window, "payment_error"].mean()), "pct2")

# Условие z-теста для долей: в каждой группе на каждом взгляде не меньше 100 успехов и 100 неудач
NP_RULE = 100
np_rule = publish("np_rule", NP_RULE, "int")
expected = []
for pos, label, n_by_group in ((first_pos, "первый взгляд", (n_first_a, n_first_b)),
                               (window_pos, "конец окна", (n_window_a, n_window_b))):
    for metric, p_model in (("основная: план p_base / p_base + MDE", (p_base, p_base + mde_abs)),
                            ("контрольная: доля ошибок на окне", (g_share_window, g_share_window))):
        for g, n_g, p_g in zip(("A", "B"), n_by_group, p_model):
            expected.append({"когда": label, "метрика": metric, "группа": g, "n": n_g,
                             "успехов": int(n_g * p_g), "неудач": int(n_g * (1.0 - p_g)),
                             "n·p·(1−p)": n_g * p_g * (1.0 - p_g)})
expected_table = pd.DataFrame(expected)
np_min = publish("np_min", float(expected_table["n·p·(1−p)"].min()), "f0")
conditions_verdict = publish("conditions_verdict",
                             "условия выполнены с первого взгляда" if (expected_table["успехов"].min() >= NP_RULE
                                                                       and expected_table["неудач"].min() >= NP_RULE)
                             else "стоп: мало успехов или неудач", "str")
display(expected_table)

# %% A/A-пересплиты пользователей внутри окна: цена подглядывания для четырёх правил остановки

AA_REPEATS = 2500
aa_repeats = publish("aa_repeats", AA_REPEATS, "int")
fpr_mcse = publish("fpr_mcse", math.sqrt(alpha * (1.0 - alpha) / AA_REPEATS), "f3")
rng = np.random.default_rng(2024)
in_window = users["day"].to_numpy() <= days_window
u_day = day_idx[in_window]
u_order = users["order"].to_numpy()[in_window].astype(float)
n_u = int(in_window.sum())
n_aa_users = publish("n_aa_users", n_u, "int")
bound_by_day = np.full(days_total, np.nan)
bound_by_day[min_days - 1:days_window] = boundaries
# «продление»: до конца окна действует план, затем расписание меняется — границы пересчитаны под окно в целый лог
extend_by_day = np.full(days_total, np.nan)
extend_by_day[min_days - 1:days_window] = boundaries
extend_by_day[days_window:] = gst_boundaries([float(d) / days_total for d in range(days_window + 1, days_total + 1)],
                                             alpha, "obf")
hit_peek = hit_gst = hit_extend = hit_msprt = 0
for _ in range(AA_REPEATS):
    is_b = rng.random(n_u) < 0.5
    n_b_d = np.cumsum(np.bincount(u_day, weights=is_b.astype(float), minlength=days_total))
    x_b_d = np.cumsum(np.bincount(u_day, weights=is_b * u_order, minlength=days_total))
    n_d = np.cumsum(np.bincount(u_day, minlength=days_total))
    x_d = np.cumsum(np.bincount(u_day, weights=u_order, minlength=days_total))
    n_a_d, x_a_d = n_d - n_b_d, x_d - x_b_d
    p_a_d, p_b_d = x_a_d / n_a_d, x_b_d / n_b_d
    p_bar_d = x_d / n_d
    se2 = p_bar_d * (1.0 - p_bar_d) * (1.0 / n_a_d + 1.0 / n_b_d)
    z_d = (p_b_d - p_a_d) / np.sqrt(se2)
    hit_peek += int(np.any(np.abs(z_d) >= z_fixed))
    hit_gst += int(np.any(np.abs(z_d[min_days - 1:days_window]) >= boundaries))
    hit_extend += int(np.any(np.abs(z_d[min_days - 1:]) >= extend_by_day[min_days - 1:]))
    v_d = 1.0 / se2
    u_mix = v_d * tau * tau
    log_lambda = -0.5 * np.log(1.0 + u_mix) + z_d * z_d * u_mix / (2.0 * (1.0 + u_mix))
    hit_msprt += int(np.any(log_lambda >= math.log(1.0 / alpha)))
fpr_peek = publish("fpr_peek", hit_peek / AA_REPEATS, "f3")
fpr_gst = publish("fpr_gst", hit_gst / AA_REPEATS, "f3")
fpr_extend = publish("fpr_extend", hit_extend / AA_REPEATS, "f3")
fpr_msprt = publish("fpr_msprt", hit_msprt / AA_REPEATS, "f3")
peek_inflation = publish("peek_inflation", fpr_peek / alpha, "f1")
aa_table = pd.DataFrame([
    {"правило остановки": "подглядывание ежедневно с порогом фиксированного теста", "ложных срабатываний": f"{fpr_peek:.3f}",
     "против уровня": f"{peek_inflation:.1f}×", "гарантия": "нет"},
    {"правило остановки": "план: взгляды с минимальной длительности до конца окна, границы O'Brien–Fleming",
     "ложных срабатываний": f"{fpr_gst:.3f}", "против уровня": f"{fpr_gst / alpha:.1f}×", "гарантия": "ошибка I рода ≤ уровень"},
    {"правило остановки": "продление: после окна границы пересчитаны под целый лог", "ложных срабатываний": f"{fpr_extend:.3f}",
     "против уровня": f"{fpr_extend / alpha:.1f}×", "гарантия": "нет: расписание изменилось после начала"},
    {"правило остановки": "mSPRT ежедневно с τ плана", "ложных срабатываний": f"{fpr_msprt:.3f}",
     "против уровня": f"{fpr_msprt / alpha:.1f}×", "гарантия": "ошибка I рода ≤ уровень при любом расписании"},
])
display(aa_table)
aa_verdict = publish(
    "aa_verdict",
    "план держит уровень, подглядывание завышает его кратно, mSPRT консервативен" if abs(fpr_gst - alpha) <= 3.0 * fpr_mcse
    and fpr_peek > alpha + 3.0 * fpr_mcse and fpr_msprt <= alpha else "ошибка I рода плана вне коридора MCSE — разбираться",
    "str")
extend_note = ("продление в пределах MCSE от уровня — гарантии не даёт, но на этом расписании добавка мала"
               if abs(fpr_extend - alpha) <= 3.0 * fpr_mcse else "продление за пределами MCSE от уровня — не делать")

# %% Оценка после остановки: завышение и покрытие интервалов при эффекте MDE/2 и MDE (модель плана, броуновские траектории)

SIM_PATHS = 4000
sim_paths = publish("sim_paths", SIM_PATHS, "int")
coverage_mcse_half = publish("coverage_mcse_half", math.sqrt(0.95 * 0.05 / SIM_PATHS), "f3")
coverage_mcse_mde = publish("coverage_mcse_mde", math.sqrt(0.95 * 0.05 / SIM_PATHS), "f3")
V_k = np.asarray(t_k) * v_max
se_k = 1.0 / np.sqrt(V_k)
radius_k = np.asarray([msprt_radius(v, tau, alpha) for v in V_k])


def stopped_estimates(drift, seed):
    """Оценка на взгляде остановки (или на последнем взгляде) и её интервалы для траекторий со сдвигом drift."""
    z = bm_paths(t_k, drift, SIM_PATHS, seed)
    crossed = np.abs(z) >= np.asarray(boundaries)
    stopped = crossed.any(axis=1)
    k_stop = np.where(stopped, crossed.argmax(axis=1), len(t_k) - 1)
    effect = z[np.arange(SIM_PATHS), k_stop] * se_k[k_stop]
    true_effect = drift / math.sqrt(v_max)
    naive = np.abs(effect - true_effect) <= z_fixed * se_k[k_stop]
    repeated = np.abs(effect - true_effect) <= np.asarray(boundaries)[k_stop] * se_k[k_stop]
    cs = np.abs(effect - true_effect) <= radius_k[k_stop]
    return stopped, effect, true_effect, naive, repeated, cs, np.abs(z * se_k - true_effect) <= radius_k, \
        np.abs(z * se_k - true_effect) <= z_fixed * se_k


# две генерации — эффект MDE/2 и MDE — с одним и тем же сидом 77: разница только в сдвиге
stopped_half, effect_half, true_half, naive_half, repeated_half, cs_half, cs_any_half, naive_any_half = \
    stopped_estimates(0.5 * drift_max, 77)
stopped_mde, effect_mde, true_mde, naive_mde, repeated_mde, cs_mde, cs_any_mde, naive_any_mde = \
    stopped_estimates(drift_max, 77)
stopped_share_half = publish("stopped_share_half", float(stopped_half.mean()), "f3")
estimate_ratio_half = publish("estimate_ratio_half",
                              float(np.mean(effect_half[stopped_half] / true_half)) if stopped_half.any() else float("nan"), "f2")
coverage_naive_half = publish("coverage_naive_half", float(naive_half.mean()), "f3")
coverage_repeated_half = publish("coverage_repeated_half", float(repeated_half.mean()), "f3")
coverage_cs_half = publish("coverage_cs_half", float(cs_half.mean()), "f3")
coverage_naive_any_half = publish("coverage_naive_any_half", float(naive_any_half.all(axis=1).mean()), "f3")
coverage_cs_any_half = publish("coverage_cs_any_half", float(cs_any_half.all(axis=1).mean()), "f3")
stopped_share_mde = publish("stopped_share_mde", float(stopped_mde.mean()), "f3")
estimate_ratio_mde = publish("estimate_ratio_mde",
                             float(np.mean(effect_mde[stopped_mde] / true_mde)) if stopped_mde.any() else float("nan"), "f2")
coverage_naive_mde = publish("coverage_naive_mde", float(naive_mde.mean()), "f3")
coverage_repeated_mde = publish("coverage_repeated_mde", float(repeated_mde.mean()), "f3")
coverage_cs_mde = publish("coverage_cs_mde", float(cs_mde.mean()), "f3")
rows = [{"истинный эффект": "MDE/2", "остановились до конца окна": format_number(stopped_half.mean(), "pct1"),
         "оценка/истина у остановившихся": format_number(estimate_ratio_half, "f2"),
         "покрытие наивного интервала": format_number(coverage_naive_half, "f3"),
         "покрытие повторного интервала": format_number(coverage_repeated_half, "f3"),
         "покрытие всегда-валидного": format_number(coverage_cs_half, "f3")},
        {"истинный эффект": "MDE", "остановились до конца окна": format_number(stopped_mde.mean(), "pct1"),
         "оценка/истина у остановившихся": format_number(estimate_ratio_mde, "f2"),
         "покрытие наивного интервала": format_number(coverage_naive_mde, "f3"),
         "покрытие повторного интервала": format_number(coverage_repeated_mde, "f3"),
         "покрытие всегда-валидного": format_number(coverage_cs_mde, "f3")}]
estimation_table = pd.DataFrame(rows)
estimation_verdict = publish(
    "estimation_verdict",
    "повторный и всегда-валидный интервалы накрывают на любом взгляде, наивный — только на одном" if
    min(coverage_repeated_half, coverage_cs_half, coverage_repeated_mde, coverage_cs_mde) >= 1.0 - alpha - 3.0 * coverage_mcse_half
    and coverage_naive_any_half < 0.95 - 3.0 * coverage_mcse_half and coverage_cs_any_half >= 0.95 - 3.0 * coverage_mcse_half
    else "покрытие вне ожидаемого коридора — разбираться", "str")
display(estimation_table)

# %% Сводка проверок: каждая с числом и вердиктом

checks_table = pd.DataFrame([
    {"проверка": "сплит в целом", "результат": f"p-value {format_number(srm_pvalue, 'p3')} против порога "
     f"{format_number(float(plan['srm_threshold']), 'p3')}", "вердикт": "ок" if srm_pvalue >= float(plan["srm_threshold"]) else "стоп"},
    {"проверка": "сплит по разрезам", "результат": f"минимальное p-value {format_number(srm_min_pvalue, 'p3')} по "
     f"{srm_segments} разрезам", "вердикт": "ок" if srm_min_pvalue >= float(plan["srm_threshold"]) else "стоп"},
    {"проверка": "поток по дням", "результат": f"входы от {day_entries_min} до {day_entries_max} в день при "
     f"{format_number(users_per_day, 'f0')} в плане", "вердикт": "ок" if day_entries_min >= 0.8 * users_per_day else "стоп"},
    {"проверка": "условия z-теста с первого взгляда", "результат": f"минимальное n·p·(1−p) {format_number(np_min, 'f0')}, "
     f"успехов и неудач ≥ {np_rule}", "вердикт": "ок" if conditions_verdict.startswith("условия выполнены") else "стоп"},
    {"проверка": "ошибка I рода плана на A/A", "результат": f"{format_number(fpr_gst, 'f3')} ± {format_number(fpr_mcse, 'f3')} "
     f"(MCSE) против уровня {alpha}", "вердикт": "ок" if abs(fpr_gst - alpha) <= 3.0 * fpr_mcse else "стоп"},
    {"проверка": "продление за окно на A/A", "результат": f"{format_number(fpr_extend, 'f3')} ± {format_number(fpr_mcse, 'f3')}: "
     f"{extend_note}", "вердикт": "не делать"},
    {"проверка": "оценка после остановки", "результат": estimation_verdict, "вердикт": "отчитывать повторный интервал"},
])
display(checks_table)
