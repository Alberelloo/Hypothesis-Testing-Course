"""Эталон шага D1 «План последовательного теста» — каркас p4-sequential, тип шага design.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: параметры плана из data/plan.json.
Артефакт: таблица плана последовательного теста, таблица границ, правило остановки.
Инструменты: sample_size.
Проверки: check/D1.py — n_fixed_matches_tool, window_covers_fixed, boundaries_spend_alpha, power_at_nmax_ok.
"""
NUMBERS = (
    "n_fixed",
    "n_fixed_a",
    "n_fixed_b",
    "days_needed",
    "weeks_window",
    "days_window",
    "n_max",
    "n_max_a",
    "n_max_b",
    "looks",
    "obf_b_first",
    "obf_b_last",
    "pocock_b_first",
    "pocock_b_last",
    "pocock_b_min",
    "inflation_factor",
    "n_gst_required",
    "days_gst_required",
    "power_at_nmax",
    "power_mcse",
    "min_days",
    "tau",
    "v_max",
)

mde_abs = float(plan["mde_abs"])
alpha = float(plan["alpha"])
power_plan = float(plan["power"])
share_b = float(plan["share_b"])
per_day = int(plan["users_per_day"])

# Фиксированный тест — точка отсчёта: инструмент каркаса, деление по сплиту с округлением вверх
n_fixed = publish("n_fixed", int(sample_size(plan["p_base"], mde_abs, share_b, alpha, power_plan)), "int")
n_fixed_b = math.ceil(n_fixed * share_b)
n_fixed_a = publish("n_fixed_a", n_fixed - n_fixed_b, "int")
n_fixed_b = publish("n_fixed_b", n_fixed_b, "int")

# Окно в целых неделях, покрывающее объём фиксированного теста; максимальный объём — поток на дни окна
days_needed = publish("days_needed", math.ceil(n_fixed / per_day), "int")
weeks_window = publish("weeks_window", math.ceil(days_needed / 7), "int")
days_window = publish("days_window", 7 * weeks_window, "int")
n_max = publish("n_max", days_window * per_day, "int")
n_max_b = math.ceil(n_max * share_b)
n_max_a = publish("n_max_a", n_max - n_max_b, "int")
n_max_b = publish("n_max_b", n_max_b, "int")

# Минимальная длительность: остановка не раньше целой недели (эффект новизны, неполный недельный цикл)
min_days = publish("min_days", 7, "int")

# Взгляды — по дневной сетке с дня минимальной длительности до конца окна: доли информации при равномерном потоке;
# границы считаются на расписании самих взглядов, а не на всех днях окна
look_days = np.arange(min_days, days_window + 1)
looks = publish("looks", len(look_days), "int")
t_k = look_days / days_window


def spending_obf(t, alpha):
    """Накопленная трата α типа O'Brien–Fleming к доле информации t: 2·[1 − Φ(z_{α/2}/√t)], при t = 1 равна α."""
    t = np.asarray(t, dtype=float)
    z_half = NormalDist().inv_cdf(1.0 - alpha / 2.0)
    out = np.empty(len(t))
    for k in range(len(t)):
        out[k] = 2.0 * (1.0 - NormalDist().cdf(z_half / math.sqrt(t[k])))
    out[t >= 1.0] = alpha
    return out


def spending_pocock(t, alpha):
    """Накопленная трата α типа Pocock к доле информации t: α·ln[1 + (e − 1)·t]."""
    return alpha * np.log1p((math.e - 1.0) * np.asarray(t, dtype=float))


def ld_boundaries(spending, t, z_max=7.0, step=0.01):
    """Границы Лана–ДеМетса численным интегрированием (Armitage–McPherson–Rowe).

    Плотность z-статистики на сетке переносится с взгляда на взгляд через условное нормальное
    распределение Z_k | Z_{k-1} ~ N(ρ·Z_{k-1}, 1 − ρ²), ρ = sqrt(t_{k-1}/t_k), только по области
    продолжения |Z_{k-1}| < b_{k-1}; граница b_k выбирается так, чтобы масса за ней равнялась приросту траты.
    При нулевой гипотезе плотность симметрична, поэтому верхний хвост — половина прироста.
    """
    t = np.asarray(t, dtype=float)
    grid = np.arange(-z_max, z_max + step / 2, step)
    w = np.full(grid.shape, step)
    w[0] = w[-1] = step / 2.0
    density = np.exp(-grid ** 2 / 2.0) / math.sqrt(2.0 * math.pi)
    alive = np.ones(grid.shape, dtype=bool)
    half = grid >= 0
    bounds, prev_t, spent = [], 0.0, 0.0
    for k in range(len(t)):
        if k == 0:
            # первый взгляд: плотность стандартная нормальная, граница — точный квантиль
            bounds.append(float(NormalDist().inv_cdf(1.0 - spending[0] / 2.0)))
            alive = np.abs(grid) < bounds[-1]
            prev_t = float(t[0])
            spent = float(spending[0])
            continue
        rho = math.sqrt(prev_t / t[k])
        sd = math.sqrt(1.0 - rho ** 2)
        kernel = np.exp(-(grid[:, None] - rho * grid[None, :]) ** 2 / (2.0 * sd ** 2)) / (sd * math.sqrt(2.0 * math.pi))
        density = kernel @ (density * w * alive)
        tail = np.cumsum((density * w)[::-1])[::-1]
        target = (spending[k] - spent) / 2.0
        b = float(np.interp(target, tail[half][::-1], grid[half][::-1]))
        bounds.append(b)
        spent = float(spending[k])
        alive = np.abs(grid) < b
        prev_t = float(t[k])
    return np.array(bounds)


def bm_paths(t, drift, n_paths, seed):
    """Броуновские траектории z-статистики со сдвигом drift (ожидаемое Z при t = 1): Z_k = [W(t_k) + drift·t_k]/√t_k."""
    t = np.asarray(t, dtype=float)
    rng = np.random.default_rng(seed)
    increments = rng.standard_normal((n_paths, len(t))) * np.sqrt(np.diff(np.r_[0.0, t]))
    return (np.cumsum(increments, axis=1) + drift * t) / np.sqrt(t)


def gst_power(boundaries, t, drift, n_paths=4000, seed=1):
    """Мощность группового последовательного плана: доля траекторий, пересёкших хотя бы одну границу."""
    crossed = np.abs(bm_paths(t, drift, n_paths, seed)) >= np.asarray(boundaries)
    return float(crossed.any(axis=1).mean())


def se_at(n_total, p_a, p_b, share_b):
    """Стандартная ошибка разности долей при объёме n_total и сплите share_b (доля B)."""
    n_b = n_total * share_b
    return math.sqrt(p_a * (1.0 - p_a) / (n_total - n_b) + p_b * (1.0 - p_b) / n_b)


p_b = plan["p_base"] + mde_abs
drift_max = mde_abs / se_at(n_max, plan["p_base"], p_b, share_b)
alpha_obf = spending_obf(t_k, alpha)
alpha_pocock = spending_pocock(t_k, alpha)
boundaries_obf = ld_boundaries(alpha_obf, t_k)
boundaries_pocock = ld_boundaries(alpha_pocock, t_k)
obf_b_first = publish("obf_b_first", float(boundaries_obf[0]), "f2")
obf_b_last = publish("obf_b_last", float(boundaries_obf[-1]), "f2")
pocock_b_first = publish("pocock_b_first", float(boundaries_pocock[0]), "f2")
pocock_b_last = publish("pocock_b_last", float(boundaries_pocock[-1]), "f2")
pocock_b_min = publish("pocock_b_min", float(boundaries_pocock.min()), "f2")

# Выбор функции траты: план берёт функцию с меньшей границей первого взгляда — остановка ранняя реальнее;
# цена — более низкая граница последнего взгляда
spending_name = "Pocock" if boundaries_obf[0] > boundaries_pocock[0] else "O'Brien-Fleming"
boundaries = boundaries_pocock if spending_name == "Pocock" else boundaries_obf
alpha_cum = alpha_pocock if spending_name == "Pocock" else alpha_obf

# Мощность при максимальном объёме и её MCSE
n_paths_plan = 4000
power_at_nmax = publish("power_at_nmax", gst_power(boundaries, t_k, drift_max, n_paths_plan, seed=11), "f4")
power_mcse = publish("power_mcse", math.sqrt(power_at_nmax * (1.0 - power_at_nmax) / n_paths_plan), "f4")


def power_if(inflation):
    """Мощность плана при объёме n_fixed·inflation (сдвиг — MDE, делённый на SE при этом объёме)."""
    return gst_power(boundaries, t_k, mde_abs / se_at(n_fixed * inflation, plan["p_base"], p_b, share_b), 2000, seed=12)


# Инфляция выборки: подбором (бисекция) находим множитель объёма с плановой мощностью
lo_if, hi_if = 1.0, 1.6
for _ in range(40):
    mid = 0.5 * (lo_if + hi_if)
    if power_if(mid) < power_plan:
        lo_if = mid
    else:
        hi_if = mid
inflation_factor = publish("inflation_factor", hi_if, "f3")
n_gst_required = publish("n_gst_required", math.ceil(n_fixed * hi_if), "int")
days_gst_required = publish("days_gst_required", math.ceil(n_gst_required / per_day), "int")

# Параметр τ всегда-валидного теста из максимального объёма: τ² = c / V_max, c = −2·ln α + ln(−2·ln α + 1);
# τ — масштаб эффекта в смеси, получается порядка MDE
p_bar_max = (n_max_a * plan["p_base"] + n_max_b * p_b) / n_max
v_max = publish("v_max", 1.0 / (p_bar_max * (1.0 - p_bar_max) * (1.0 / n_max_a + 1.0 / n_max_b)), "int")
c_tau = -2.0 * math.log(alpha) + math.log(-2.0 * math.log(alpha) + 1.0)
tau = publish("tau", math.sqrt(c_tau / v_max), "f4")

plan_table = pd.DataFrame([
    {"параметр": "гипотеза", "значение": "H0: эффект B − A по основной метрике = 0; H1: ≠ 0 (двусторонняя)"},
    {"параметр": "роль: основная", "значение": plan["metric_primary"]},
    {"параметр": "роль: вторичная", "значение": plan["metric_secondary"]},
    {"параметр": "роль: контрольная", "значение": plan["metric_guard"] + " (неухудшение, граница из плана; всегда-валидный интервал)"},
    {"параметр": "MDE", "значение": f"{mde_abs:.4f} абсолютно"},
    {"параметр": "сплит", "значение": f"доля B {share_b:.2f}"},
    {"параметр": "уровень значимости / мощность", "значение": f"{alpha} / {power_plan}"},
    {"параметр": "размер выборки фиксированного теста", "значение": f"{n_fixed} (A {n_fixed_a}, B {n_fixed_b}), {days_needed} дней"},
    {"параметр": "окно / максимальный объём", "значение": f"{weeks_window} недель, {days_window} дней, {n_max} (A {n_max_a}, B {n_max_b})"},
    {"параметр": "взгляды", "значение": f"ежедневно с {min_days}-го по {days_window}-й день, {looks} взглядов; границы — на расписании взглядов"},
    {"параметр": "функция траты", "значение": f"{spending_name}: граница первого взгляда {boundaries[0]:.2f}, последнего {boundaries[-1]:.2f} против "
                                                 f"{boundaries_obf[0]:.2f} и {boundaries_obf[-1]:.2f} у O'Brien-Fleming"},
    {"параметр": "мощность при максимальном объёме", "значение": f"{power_at_nmax:.3f} ± {power_mcse:.3f} (MCSE)"},
    {"параметр": "цена взглядов", "значение": f"инфляция {inflation_factor:.3f}: {n_gst_required} вместо {n_fixed}, "
                                                         f"{days_gst_required} дней"},
    {"параметр": "минимальная длительность", "значение": f"{min_days} дней"},
    {"параметр": "τ всегда-валидного теста (масштаб эффекта в смеси)", "значение": f"{tau:.4f} при V_max {v_max:.0f}; MDE {mde_abs:.4f}"},
    {"параметр": "правило остановки", "значение": f"первый день не раньше {min_days}-го, когда основная метрика пересекла границу "
                                                  f"и по контрольной доказано неухудшение; иначе — конец окна"},
])
boundary_table = pd.DataFrame({
    "взгляд (день)": look_days, "доля информации": t_k,
    "трата α накопленная": alpha_cum, "граница": boundaries,
    "граница O'Brien-Fleming": boundaries_obf})
print(f"D1: фиксированный тест {n_fixed} → окно {weeks_window} нед. ({days_window} дней, {n_max}), {looks} взглядов с {min_days}-го дня; "
      f"трата {spending_name}: граница первого взгляда {boundaries[0]:.2f} (OBF {boundaries_obf[0]:.2f}), "
      f"мощность {power_at_nmax:.3f} ± {power_mcse:.3f}; инфляция {inflation_factor:.3f} → {n_gst_required}; τ {tau:.4f}")
plan_table, boundary_table
