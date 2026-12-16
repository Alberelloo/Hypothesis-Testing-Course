"""Эталон шага A1 «Где метод перестаёт защищать» — каркас p4-sequential, тип шага validate.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: таблица «пользователь × группа» с дневной сеткой (L1); границы, τ, окно и минимальная длительность (D1).
Артефакт: таблица проверки правил остановки (пересплит), таблица оценки при остановке (симуляция).
Инструменты: не требуются.
Проверки: check/A1.py — fpr_gst_within, peeking_inflates, extension_inflates, msprt_holds_level,
stopped_estimate_biased, repeated_ci_covers.
"""
NUMBERS = (
    "aa_repeats",
    "fpr_mcse",
    "fpr_peek",
    "fpr_gst",
    "fpr_extend",
    "fpr_msprt",
    "n_paths",
    "stopped_share_half",
    "stopped_ratio_half",
    "stopped_ratio_half_mcse",
    "stopped_share",
    "stop_share_mean",
    "stopped_ratio_mde",
    "stopped_ratio_mde_mcse",
    "coverage_naive_half",
    "coverage_repeated_half",
    "coverage_cs_half",
    "coverage_half_mcse",
    "coverage_naive",
    "coverage_repeated",
    "coverage_cs",
    "coverage_mcse",
    "coverage_nominal",
)


def msprt_log_lambda(z, V, tau):
    """Логарифм отношения правдоподобия mSPRT: Z ~ N(θ√V, 1), θ ~ N(0, τ²) с масштабом τ в единицах эффекта, u = V·τ²."""
    u = np.asarray(V, dtype=float) * tau ** 2
    return -0.5 * np.log1p(u) + z ** 2 * u / (2.0 * (1.0 + u))


def msprt_radius(V, tau, alpha):
    """Радиус всегда-валидного интервала по z-шкале: интервал = оценка ± r/√V (двусторонний уровень 1 − α)."""
    u = np.asarray(V, dtype=float) * tau ** 2
    return np.sqrt(2.0 * (1.0 + u) / u * (math.log(1.0 / alpha) + 0.5 * np.log1p(u)))


def always_valid_p(log_lambda):
    """Всегда-валидный p-value: exp(−max logΛ) по взглядам до текущего включительно; не выше единицы."""
    return np.minimum(1.0, np.exp(-np.maximum.accumulate(log_lambda, axis=-1)))


z_two = NormalDist().inv_cdf(1.0 - alpha / 2.0)
days_total = int(plan["days"])
day_idx = users["day"].to_numpy() - 1
conv = users["order"].to_numpy().astype(float)
log_threshold = math.log(1.0 / alpha)
boundaries_ext = np.r_[boundaries, np.full(days_total - days_window, boundaries[-1])]   # за окном — граница последнего взгляда


def daily_z(is_b):
    """Накопленная к каждому дню z-статистика (объединённая оценка доли) и информация V по метрике order."""
    n_b = np.cumsum(np.bincount(day_idx, weights=is_b.astype(float), minlength=days_total))
    x_b = np.cumsum(np.bincount(day_idx, weights=is_b * conv, minlength=days_total))
    x_all = np.cumsum(np.bincount(day_idx, weights=conv, minlength=days_total))
    n_all = np.cumsum(np.bincount(day_idx, minlength=days_total))
    n_a, x_a = n_all - n_b, x_all - x_b
    p_a, p_b = x_a / n_a, x_b / n_b
    p_bar = x_all / n_all
    se0 = np.sqrt(p_bar * (1.0 - p_bar) * (1.0 / n_a + 1.0 / n_b))
    z = (p_b - p_a) / se0
    V = 1.0 / (p_bar * (1.0 - p_bar) * (1.0 / n_a + 1.0 / n_b))
    return z, V


# Пересплит: метка группы рисуется заново и не зависит от исходов — план «эффекта нет» на наших данных
aa_repeats = publish("aa_repeats", 2500, "int")
rng = np.random.default_rng(seed=2024)
hits = {"peek": 0, "gst": 0, "extend": 0, "msprt": 0}
for _ in range(aa_repeats):
    is_b = rng.random(len(users)) < share_b
    z, V = daily_z(is_b)
    hits["peek"] += int((np.abs(z[:days_window]) >= z_two).any())
    hits["gst"] += int((np.abs(z[min_days - 1:days_window]) >= boundaries).any())       # взгляды плана — с дня min_days
    hits["extend"] += int((np.abs(z[min_days - 1:]) >= boundaries_ext).any())           # те же взгляды, но за окном
    hits["msprt"] += int((msprt_log_lambda(z, V, tau) >= log_threshold).any())
fpr = {}
for rule, count in hits.items():
    fpr[rule] = count / aa_repeats
fpr_peek = publish("fpr_peek", fpr["peek"], "f3")
fpr_gst = publish("fpr_gst", fpr["gst"], "f3")
fpr_extend = publish("fpr_extend", fpr["extend"], "f3")
fpr_msprt = publish("fpr_msprt", fpr["msprt"], "f3")
fpr_mcse = publish("fpr_mcse", math.sqrt(alpha * (1.0 - alpha) / aa_repeats), "f4")
tol = 3.0 * fpr_mcse


def verdict_within(x, target, tol):
    return "годится: в пределах 3 MCSE" if abs(x - target) <= tol else "не годится: вышло за 3 MCSE"


def verdict_above(x, target, tol):
    return "не годится: уровень превышен" if x >= target + tol else "не превышает уровень"


def verdict_below(x, target, tol):
    return "годится: уровень не превышен" if x <= target + tol else "не годится: уровень превышен"


stop_rules = pd.DataFrame([
    {"правило остановки": "подглядывание: ежедневный z-тест с порогом фиксированного теста, внутри окна",
     "повторы": aa_repeats, "доля ложных срабатываний": f"{fpr_peek:.3f}", "цель": f"{alpha}",
     "MCSE": f"{fpr_mcse:.4f}", "вывод": verdict_above(fpr_peek, alpha, tol)},
    {"правило остановки": f"границы плана ({spending_name}): взгляды с {min_days}-го дня внутри окна",
     "повторы": aa_repeats, "доля ложных срабатываний": f"{fpr_gst:.3f}", "цель": f"{alpha} ± 3 MCSE",
     "MCSE": f"{fpr_mcse:.4f}", "вывод": verdict_within(fpr_gst, alpha, tol)},
    {"правило остановки": f"границы плана, продолженные за окно до {days_total}-го дня с границей последнего взгляда",
     "повторы": aa_repeats, "доля ложных срабатываний": f"{fpr_extend:.3f}", "цель": f"{alpha}",
     "MCSE": f"{fpr_mcse:.4f}", "вывод": verdict_above(fpr_extend, alpha, tol)},
    {"правило остановки": f"mSPRT с τ из плана, по всему логу ({days_total} дней)",
     "повторы": aa_repeats, "доля ложных срабатываний": f"{fpr_msprt:.3f}", "цель": f"не выше {alpha} + 3 MCSE",
     "MCSE": f"{fpr_mcse:.4f}", "вывод": verdict_below(fpr_msprt, alpha, tol)},
])

# Оценка в день остановки: броуновские траектории при максимальном объёме с двумя сдвигами — MDE плана
# и вдвое меньшим; знак смещения оценки зависит от истинного эффекта, поэтому смотрят оба случая
n_paths = publish("n_paths", 5000, "int")


def stopping_study(drift, seed):
    """Остановленные траектории со сдвигом drift: отношение оценки в день остановки к истине и покрытие интервалов."""
    z_paths = bm_paths(t_k, drift, n_paths, seed=seed)
    crossed = np.abs(z_paths) >= boundaries
    stopped = crossed.any(axis=1)
    stop_idx = np.where(stopped, crossed.argmax(axis=1), len(t_k) - 1)
    t_stop = t_k[stop_idx]
    z_stop = z_paths[np.arange(n_paths), stop_idx]
    b_stop = boundaries[stop_idx]
    drift_stop = drift * np.sqrt(t_stop)                      # истинный эффект по шкале z в день остановки
    est_stop = z_stop * np.sqrt(t_stop)                       # оценка в единицах SE максимального объёма
    ratios = (est_stop / drift)[stopped]
    inside = {"naive": np.abs(z_stop - drift_stop) <= z_two,
              "repeated": np.abs(z_stop - drift_stop) <= b_stop,
              "cs": np.abs(z_stop - drift_stop) <= msprt_radius(t_stop * v_max, tau, alpha)}   # в z-шкале: Z ± r(V)
    coverage = {}
    for kind, cover in inside.items():
        coverage[kind] = float(cover[stopped].mean())
    return {"stopped": stopped, "t_stop": t_stop, "ratios": ratios, "share": float(stopped.mean()),
            "ratio": float(ratios.mean()), "ratio_mcse": float(ratios.std(ddof=1) / math.sqrt(len(ratios))),
            "coverage": coverage, "z_stop": z_stop, "b_stop": b_stop}


study_half = stopping_study(drift_max / 2.0, seed=7)   # эффект в половину MDE: остановки редки, отбор по экстремальности сильный
study_mde = stopping_study(drift_max, seed=7)          # эффект MDE: плановая мощность
stopped_share_half = publish("stopped_share_half", study_half["share"], "f3")
stopped_ratio_half = publish("stopped_ratio_half", study_half["ratio"], "f3")
stopped_ratio_half_mcse = publish("stopped_ratio_half_mcse", study_half["ratio_mcse"], "f3")
stopped_share = publish("stopped_share", study_mde["share"], "f3")
stop_share_mean = publish("stop_share_mean", float(study_mde["t_stop"][study_mde["stopped"]].mean()), "f3")
stopped_ratio_mde = publish("stopped_ratio_mde", study_mde["ratio"], "f3")
stopped_ratio_mde_mcse = publish("stopped_ratio_mde_mcse", study_mde["ratio_mcse"], "f3")
coverage_naive_half = publish("coverage_naive_half", study_half["coverage"]["naive"], "f3")
coverage_naive = publish("coverage_naive", study_mde["coverage"]["naive"], "f3")
coverage_repeated_half = publish("coverage_repeated_half", study_half["coverage"]["repeated"], "f3")
coverage_repeated = publish("coverage_repeated", study_mde["coverage"]["repeated"], "f3")
coverage_cs_half = publish("coverage_cs_half", study_half["coverage"]["cs"], "f3")
coverage_cs = publish("coverage_cs", study_mde["coverage"]["cs"], "f3")
coverage_half_mcse = publish("coverage_half_mcse", math.sqrt((1.0 - alpha) * alpha / int(study_half["stopped"].sum())), "f4")
coverage_mcse = publish("coverage_mcse", math.sqrt((1.0 - alpha) * alpha / int(study_mde["stopped"].sum())), "f4")
tol_cov = 3.0 * coverage_mcse
tol_half = 3.0 * coverage_half_mcse
coverage_nominal = publish("coverage_nominal", 1.0 - alpha, "f2")


def bias_verdict(ratio, mcse):
    if ratio - 1.0 > 3.0 * mcse:
        return "завышена более чем на 3 MCSE"
    if 1.0 - ratio > 3.0 * mcse:
        return "занижена более чем на 3 MCSE"
    return "в пределах 3 MCSE от истины"


stop_table = pd.DataFrame([
    {"сдвиг": "половина MDE", "величина": "доля траекторий, остановленных внутри окна", "значение": f"{stopped_share_half:.3f}",
     "MCSE": "—", "вывод": "останавливается меньшинство: отбор по экстремальности сильный"},
    {"сдвиг": "половина MDE", "величина": "отношение оценки в день остановки к истинному эффекту",
     "значение": f"{stopped_ratio_half:.3f}", "MCSE": f"{stopped_ratio_half_mcse:.3f}",
     "вывод": bias_verdict(stopped_ratio_half, stopped_ratio_half_mcse)},
    {"сдвиг": "половина MDE", "величина": "покрытие наивного интервала в день остановки", "значение": f"{coverage_naive_half:.3f}",
     "MCSE": f"{coverage_half_mcse:.4f}",
     "вывод": "ниже номинала более чем на 3 MCSE" if coverage_naive_half < 1.0 - alpha - tol_half else "не ниже номинала"},
    {"сдвиг": "половина MDE", "величина": "покрытие повторного интервала (граница взгляда)", "значение": f"{coverage_repeated_half:.3f}",
     "MCSE": f"{coverage_half_mcse:.4f}", "вывод": "не ниже номинала" if coverage_repeated_half >= 1.0 - alpha - tol_half else "ниже номинала"},
    {"сдвиг": "половина MDE", "величина": "покрытие всегда-валидного интервала", "значение": f"{coverage_cs_half:.3f}",
     "MCSE": f"{coverage_half_mcse:.4f}", "вывод": "не ниже номинала" if coverage_cs_half >= 1.0 - alpha - tol_half else "ниже номинала"},
    {"сдвиг": "MDE", "величина": "доля траекторий, остановленных внутри окна", "значение": f"{stopped_share:.3f}",
     "MCSE": "—", "вывод": "останавливается большая часть траекторий со сдвигом MDE"},
    {"сдвиг": "MDE", "величина": "средняя доля информации в день остановки", "значение": f"{stop_share_mean:.3f}",
     "MCSE": "—", "вывод": "остановка — раньше конца окна"},
    {"сдвиг": "MDE", "величина": "отношение оценки в день остановки к истинному эффекту",
     "значение": f"{stopped_ratio_mde:.3f}", "MCSE": f"{stopped_ratio_mde_mcse:.3f}",
     "вывод": bias_verdict(stopped_ratio_mde, stopped_ratio_mde_mcse)},
    {"сдвиг": "MDE", "величина": "покрытие наивного интервала в день остановки", "значение": f"{coverage_naive:.3f}",
     "MCSE": f"{coverage_mcse:.4f}",
     "вывод": "ниже номинала более чем на 3 MCSE" if coverage_naive < 1.0 - alpha - tol_cov else "не ниже номинала"},
    {"сдвиг": "MDE", "величина": "покрытие повторного интервала (граница взгляда)", "значение": f"{coverage_repeated:.3f}",
     "MCSE": f"{coverage_mcse:.4f}", "вывод": "не ниже номинала" if coverage_repeated >= 1.0 - alpha - tol_cov else "ниже номинала"},
    {"сдвиг": "MDE", "величина": "покрытие всегда-валидного интервала", "значение": f"{coverage_cs:.3f}",
     "MCSE": f"{coverage_mcse:.4f}", "вывод": "не ниже номинала" if coverage_cs >= 1.0 - alpha - tol_cov else "ниже номинала"},
])
print(f"A1: пересплит {aa_repeats}: подглядывание {fpr_peek:.3f}, границы {fpr_gst:.3f}, "
      f"продление {fpr_extend:.3f}, mSPRT {fpr_msprt:.3f} (MCSE {fpr_mcse:.4f}); оценка при остановке: половина MDE ×{stopped_ratio_half:.3f} "
      f"(доля {stopped_share_half:.3f}), MDE ×{stopped_ratio_mde:.3f} (доля {stopped_share:.3f}); "
      f"покрытие наивный {coverage_naive_half:.3f} / {coverage_naive:.3f}, повторный {coverage_repeated_half:.3f} / {coverage_repeated:.3f}, "
      f"всегда-валидный {coverage_cs_half:.3f} / {coverage_cs:.3f} (половина MDE / MDE)")
stop_rules, stop_table
