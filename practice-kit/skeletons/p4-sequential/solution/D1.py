"""Эталон шага D1 «План последовательного теста: окно, взгляды, границы, запас» — каркас p4-sequential, тип design.

Входы: условия плана из data/plan.json (базовая доля, MDE, сплит, уровни, поток в день, минимальная длительность);
инструменты каркаса sample_size, gst_boundaries, msprt_radius.
Артефакт: таблица плана теста, таблица границ (день, доля информации, потраченный уровень, граница OBF, граница Pocock),
мощность к концу окна и запас выборки, параметры всегда-валидного резерва.
Части `# %%` — ячейки teacher-ноутбука; проверки — check/D1.py (исполняются на сборке).
"""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

plan = json.loads(Path("data/plan.json").read_text(encoding="utf-8"))
DAYS_PER_WEEK = 7

# %% Фиксированный ориентир и окно из целых недель

NUMBERS = (
    "p_base", "mde_abs", "share_b", "users_per_day", "min_days", "alpha_plan", "power_plan", "n_fixed", "n_fixed_a",
    "n_fixed_b", "days_needed", "weeks_window", "days_window", "n_max", "n_max_a", "n_max_b", "looks", "look_first",
    "look_last", "z_fixed", "alpha_spent_first_obf", "alpha_spent_first_pocock", "obf_b_first", "obf_b_last",
    "pocock_b_first", "pocock_b_last", "pocock_b_min", "drift_max", "n_paths", "power_at_nmax", "power_mcse",
    "power_pocock_nmax",
    "power_gap_pocock", "inflation_factor", "n_gst_required", "days_gst_required", "weeks_gst_required", "window_ok",
    "v_max", "c_tau", "tau", "tau_over_mde", "msprt_z_max", "msprt_vs_obf_last",
)

p_base = publish("p_base", float(plan["p_base"]), "pct2", kind="condition")
mde_abs = publish("mde_abs", float(plan["mde_abs"]), "pp2", kind="condition")
share_b = publish("share_b", float(plan["share_b"]), "pct1", kind="condition")
users_per_day = publish("users_per_day", float(plan["users_per_day"]), "f0", kind="condition")
min_days = publish("min_days", int(plan["min_days"]), "int", kind="condition")
alpha = float(plan["alpha"])
power_plan = float(plan["power"])
alpha_plan = publish("alpha_plan", alpha, "pct1", kind="condition")
power_plan = publish("power_plan", power_plan, "pct1", kind="condition")

# Ориентир — объём фиксированного теста на MDE; окно — целые недели, вмещающие этот объём (недельный цикл потока)
n_fixed = publish("n_fixed", int(sample_size(p_base, mde_abs, share_b, alpha, power_plan)), "int")
n_fixed_a = publish("n_fixed_a", int(round(n_fixed * (1.0 - share_b))), "int")
n_fixed_b = publish("n_fixed_b", int(round(n_fixed * share_b)), "int")
days_needed = publish("days_needed", int(math.ceil(n_fixed / users_per_day)), "int")
weeks_window = publish("weeks_window", int(math.ceil(days_needed / DAYS_PER_WEEK)), "int")
days_window = publish("days_window", DAYS_PER_WEEK * weeks_window, "int")
n_max = publish("n_max", int(round(users_per_day * days_window)), "int")
n_max_a = publish("n_max_a", int(round(n_max * (1.0 - share_b))), "int")
n_max_b = publish("n_max_b", int(round(n_max * share_b)), "int")
assert days_window <= int(plan["days"]), "окно длиннее лога"
window_ratio = n_max / n_fixed

# Расписание взглядов: ежедневно с минимальной длительности до конца окна — днями входа, не датами
look_days = np.arange(min_days, days_window + 1)
looks = publish("looks", int(len(look_days)), "int")
look_first = publish("look_first", int(look_days[0]), "int")
look_last = publish("look_last", int(look_days[-1]), "int")
t_k = [float(d) / days_window for d in look_days]

# %% Функции траты и границы: расчёт Лана–ДеМетса на расписании взглядов

z_fixed = publish("z_fixed", float(_NORM.inv_cdf(1.0 - alpha / 2.0)), "f2")
alpha_spent_first_obf = publish("alpha_spent_first_obf",
                                float(2.0 * (1.0 - _NORM.cdf(z_fixed / math.sqrt(t_k[0])))), "f4")
alpha_spent_first_pocock = publish("alpha_spent_first_pocock",
                                   float(alpha * math.log(1.0 + (math.e - 1.0) * t_k[0])), "f4")
boundaries_obf = gst_boundaries(t_k, alpha, "obf")
boundaries_pocock = gst_boundaries(t_k, alpha, "pocock")
obf_b_first = publish("obf_b_first", float(boundaries_obf[0]), "f2")
obf_b_last = publish("obf_b_last", float(boundaries_obf[-1]), "f2")
pocock_b_first = publish("pocock_b_first", float(boundaries_pocock[0]), "f2")
pocock_b_last = publish("pocock_b_last", float(boundaries_pocock[-1]), "f2")
pocock_b_min = publish("pocock_b_min", float(min(boundaries_pocock)), "f2")
boundaries = boundaries_obf          # план теста — функция траты O'Brien–Fleming — из правила плана
spent_obf = [float(2.0 * (1.0 - _NORM.cdf(z_fixed / math.sqrt(t)))) for t in t_k]
spent_pocock = [float(alpha * math.log(1.0 + (math.e - 1.0) * t)) for t in t_k]
boundary_table = pd.DataFrame({
    "день": look_days, "доля информации t": [f"{t:.2f}" for t in t_k],
    "потрачено OBF": [f"{a:.4f}" for a in spent_obf], "граница OBF": [f"{b:.2f}" for b in boundaries_obf],
    "потрачено Pocock": [f"{a:.4f}" for a in spent_pocock], "граница Pocock": [f"{b:.2f}" for b in boundaries_pocock]})
display(boundary_table)


# %% Мощность к концу окна и запас выборки: броуновские траектории со сдвигом MDE

def bm_paths(t, drift, n_paths, seed):
    """Броуновские траектории z-статистики со сдвигом drift (ожидаемое Z при t = 1): Z_k = [W(t_k) + drift·t_k]/√t_k."""
    t = np.asarray(t, dtype=float)
    rng = np.random.default_rng(seed)
    increments = rng.standard_normal((n_paths, len(t))) * np.sqrt(np.diff(np.r_[0.0, t]))
    return (np.cumsum(increments, axis=1) + drift * t) / np.sqrt(t)


def gst_power(bounds, t, drift, n_paths=20000, seed=11):
    """Мощность группового последовательного плана: доля траекторий, пересёкших хотя бы одну границу."""
    crossed = np.abs(bm_paths(t, drift, n_paths, seed)) >= np.asarray(bounds)
    return float(crossed.any(axis=1).mean())


def se_at(n_total, p_a, p_b, share):
    """Стандартная ошибка разности долей при объёме n_total и сплите share (доля B) — без объединения, при H1."""
    return math.sqrt(p_a * (1.0 - p_a) / (n_total * (1.0 - share)) + p_b * (1.0 - p_b) / (n_total * share))


p_b = p_base + mde_abs
drift_max = publish("drift_max", float(mde_abs / se_at(n_max, p_base, p_b, share_b)), "f2")
N_PATHS = 20000
n_paths = publish("n_paths", N_PATHS, "int")
power_at_nmax = publish("power_at_nmax", gst_power(boundaries, t_k, drift_max, N_PATHS), "f3")
power_mcse = publish("power_mcse", math.sqrt(power_at_nmax * (1.0 - power_at_nmax) / N_PATHS), "f3")
power_pocock_nmax = publish("power_pocock_nmax", gst_power(boundaries_pocock, t_k, drift_max, N_PATHS), "f3")
power_gap_pocock = publish("power_gap_pocock", power_at_nmax - power_pocock_nmax, "f3")


# %% Запас выборки: какой максимальный объём возвращает плановую мощность; вмещает ли его окно

def power_if(inflation, seed=12):
    """Мощность плана при объёме n_fixed·inflation: сдвиг — MDE, делённый на SE при этом объёме."""
    return gst_power(boundaries, t_k, mde_abs / se_at(n_fixed * inflation, p_base, p_b, share_b), N_PATHS, seed)


lo_if, hi_if = 1.0, 1.6
assert power_if(hi_if) >= power_plan, "запас 1.6 недостаточен для плановой мощности"
for _ in range(30):
    mid = 0.5 * (lo_if + hi_if)
    if power_if(mid) < power_plan:
        lo_if = mid
    else:
        hi_if = mid
inflation_factor = publish("inflation_factor", hi_if, "f3")
n_gst_required = publish("n_gst_required", int(math.ceil(n_fixed * hi_if)), "int")
days_gst_required = publish("days_gst_required", int(math.ceil(n_gst_required / users_per_day)), "int")
weeks_gst_required = publish("weeks_gst_required", int(math.ceil(days_gst_required / DAYS_PER_WEEK)), "int")
window_ok = publish("window_ok", "окно вмещает запас" if days_window >= days_gst_required else "окно короче запаса", "str")
window_ratio = n_max / n_fixed

# %% Всегда-валидный резерв: τ из максимальной информации плана и его граница к концу окна

# τ² = c / V_max, c = ln(1/α²) + ln(1 + ln(1/α²)) — правило плана из лекции: τ порядка MDE
p_bar_max = (n_max_a * p_base + n_max_b * p_b) / n_max
v_max = publish("v_max", 1.0 / (p_bar_max * (1.0 - p_bar_max) * (1.0 / n_max_a + 1.0 / n_max_b)), "int")
c_tau = publish("c_tau", math.log(1.0 / alpha ** 2) + math.log(1.0 + math.log(1.0 / alpha ** 2)), "f2")
tau = publish("tau", math.sqrt(c_tau / v_max), "f5")
tau_over_mde = publish("tau_over_mde", tau / mde_abs, "f2")
msprt_z_max = publish("msprt_z_max", float(msprt_radius(v_max, tau, alpha) * math.sqrt(v_max)), "f2")
msprt_vs_obf_last = publish("msprt_vs_obf_last", msprt_z_max - obf_b_last, "f2")

plan_table = pd.DataFrame([
    {"параметр плана": "гипотеза", "значение": "H0: эффект B − A по основной метрике = 0; H1: ≠ 0 (двусторонняя)"},
    {"параметр плана": "роли метрик", "значение": "основная — конверсия в заказ; контрольная — доля ошибок оплаты "
                                                  "(неухудшение границей плана + тест на вред); вторичной нет: "
                                                  "вторая последовательная гипотеза делила бы уровень значимости"},
    {"параметр плана": "MDE / базовая доля / сплит", "значение": f"{mde_abs:.4f} абсолютно / {p_base:.2%} / доля B {share_b:.2f}"},
    {"параметр плана": "уровень значимости / мощность", "значение": f"{alpha} / {power_plan}"},
    {"параметр плана": "фиксированный тест", "значение": f"{n_fixed} (A {n_fixed_a}, B {n_fixed_b}), {days_needed} дней; "
                                                          f"порог |Z| {z_fixed:.2f}"},
    {"параметр плана": "окно / максимальный объём", "значение": f"{weeks_window} нед. = {days_window} дн., {n_max} "
                                                               f"(A {n_max_a}, B {n_max_b}), {window_ratio:.2f} от фиксированного"},
    {"параметр плана": "взгляды", "значение": f"ежедневно с {look_first}-го по {look_last}-й день: {looks} взглядов, "
                                             f"доля информации t = {t_k[0]:.2f}…{t_k[-1]:.2f}"},
    {"параметр плана": "функция траты", "значение": f"O'Brien–Fleming: граница {obf_b_first:.2f} → {obf_b_last:.2f} "
                                                   f"(Pocock {pocock_b_first:.2f} → {pocock_b_last:.2f})"},
    {"параметр плана": "мощность к концу окна", "значение": f"{power_at_nmax:.3f} ± {power_mcse:.3f} (MCSE, "
                                                           f"{N_PATHS} траекторий); Pocock {power_pocock_nmax:.3f}"},
    {"параметр плана": "запас выборки", "значение": f"R = {inflation_factor:.3f}: {n_gst_required} = {days_gst_required} дн. "
                                                   f"= {weeks_gst_required} нед.; {window_ok}"},
    {"параметр плана": "всегда-валидный резерв", "значение": f"τ = {tau:.5f} ({tau_over_mde:.2f} MDE); граница mSPRT "
                                                             f"к концу окна |Z| ≥ {msprt_z_max:.2f} против {obf_b_last:.2f} у плана"},
])
display(plan_table)
