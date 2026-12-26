"""Эталон шага A1 «Карта покрытия ДИ: value, ratio, перцентиль» — каркас p1-clt-delta, тип шага validate.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: очищенный журнал и таблица «пользователь × группа» (L1); уровень значимости — data/plan.json.
Артефакт: таблица покрытия и ширины интервалов по метрикам, методам и объёмам n.
Инструменты: не требуются.
Проверки: check/A1.py — coverage_correct, small_n_undercovers, naive_below, repeats_reported.
"""
from statistics import NormalDist

NUMBERS = (
    "repeats",
    "q_repeats",
    "q_draws",
    "coverage_mcse",
    "coverage_mcse_q",
    "n_small",
    "n_large",
    "q_n_small",
    "q_n_large",
    "pop_value",
    "pop_ratio",
    "pop_q95",
    "cov_value_small",
    "cov_value_large",
    "cov_ratio_delta_small",
    "cov_ratio_delta_large",
    "cov_ratio_naive_small",
    "cov_ratio_naive_large",
    "cov_q_cluster_small",
    "cov_q_cluster_large",
    "cov_q_naive_small",
    "cov_q_naive_large",
)

ALPHA = float(plan["alpha"])
Q_LEVEL = 0.95
Z = NormalDist().inv_cdf(1.0 - ALPHA / 2.0)
N_GRID = (30, 100, 300, 1000)        # объёмы выборки пользователей для value- и ratio-метрик
Q_GRID = (100, 300, 1000)            # объёмы для перцентиля (число сэмплов бутстрепа дороже)
REPEATS = 400                        # повторов на объём для value/ratio
Q_REPEATS = 150                      # повторов на объём для перцентиля
Q_DRAWS = 80                         # бутстреп-сэмплов внутри одного повтора перцентиля
SIM_SEED = 2028                      # сид прогона: зафиксирован, чтобы расчёт повторялся


def order_stat_quantile(values, q):
    """Порядковая статистика X_(ceil(n·q)) — та же точечная оценка квантиля, что на шаге оценки."""
    xs = np.sort(np.asarray(values, dtype=float))
    k = min(max(int(math.ceil(len(xs) * q)), 1), len(xs))
    return float(xs[k - 1])


def _naive_bootstrap_q_draws(values, q, draws, rng):
    """Наивный бутстреп квантиля: пересэмплируются отдельные наблюдения (сессии)."""
    n = len(values)
    idx = rng.integers(0, n, size=(int(draws), n))
    srt = np.sort(values[idx], axis=1)
    k = min(max(int(math.ceil(n * q)), 1), n) - 1
    return srt[:, k]


def _cluster_bootstrap_q_draws(U, lens, q, draws, rng):
    """Кластерный бутстреп квантиля: пересэмплируются единицы (пользователи) со всеми их сессиями.

    `U` — матрица «пользователь × сессии» с выручкой в ячейках и -inf в пустых; `lens` — число сессий.
    В каждой строке после сортировки -inf стоят первыми, поэтому квантиль берётся со сдвигом на число пустых.
    """
    n = U.shape[0]
    idx = rng.integers(0, n, size=(int(draws), n))
    vals = U[idx].reshape(int(draws), -1)
    totals = lens[idx].sum(axis=1)
    pad = vals.shape[1] - totals
    srt = np.sort(vals, axis=1)
    pos = pad + np.minimum(np.maximum(np.ceil(totals * q).astype(int), 1), totals) - 1
    return srt[np.arange(int(draws)), pos]


def cluster_bootstrap_quantile_ci(U, lens, q, draws=300, seed=0):
    """Перцентильный бутстреп-интервал квантиля уровня q по кластерам (пользователям)."""
    rng = np.random.default_rng(int(seed))
    qs = _cluster_bootstrap_q_draws(U, lens, q, draws, rng)
    return float(np.quantile(qs, 0.025)), float(np.quantile(qs, 0.975))


# ---- Эмпирическая популяция: весь очищенный журнал. Это не параметры генератора, а значения на логе.
revenue = users["revenue"].to_numpy(dtype=float)
sess_count = users["sessions"].to_numpy(dtype=float)
revenue_sq = users["revenue_sq"].to_numpy(dtype=float)
n_pop = len(users)
population_value = float(revenue.mean())
population_ratio = float(revenue.sum() / sess_count.sum())
population_q95 = order_stat_quantile(sessions["revenue"].to_numpy(dtype=float), Q_LEVEL)

repeats = publish("repeats", REPEATS, "int")
q_repeats = publish("q_repeats", Q_REPEATS, "int")
q_draws = publish("q_draws", Q_DRAWS, "int")
coverage_mcse = publish("coverage_mcse", math.sqrt(Q_LEVEL * (1.0 - Q_LEVEL) / REPEATS), "f4")
coverage_mcse_q = publish("coverage_mcse_q", math.sqrt(Q_LEVEL * (1.0 - Q_LEVEL) / Q_REPEATS), "f4")
n_small = publish("n_small", N_GRID[0], "int")
n_large = publish("n_large", N_GRID[-1], "int")
q_n_small = publish("q_n_small", Q_GRID[0], "int")
q_n_large = publish("q_n_large", Q_GRID[-1], "int")
pop_value = publish("pop_value", population_value, "f0")
pop_ratio = publish("pop_ratio", population_ratio, "f1")
pop_q95 = publish("pop_q95", population_q95, "int")

coverage_rows = []
cov_value, cov_ratio_delta, cov_ratio_naive = {}, {}, {}
rng = np.random.default_rng(SIM_SEED)

for n in N_GRID:
    idx = rng.integers(0, n_pop, size=(REPEATS, n))
    vals = revenue[idx]
    kv = sess_count[idx]
    # value-метрика: средняя выручка на пользователя, нормальный интервал по выборке пользователей
    means = vals.mean(axis=1)
    se = vals.std(axis=1, ddof=1) / math.sqrt(n)
    hit = np.abs(means - population_value) <= Z * se
    cov_value[n] = float(hit.mean())
    coverage_rows.append({"metric": "value", "method": "normal", "n": n, "coverage": cov_value[n],
                          "mcse": math.sqrt(cov_value[n] * (1.0 - cov_value[n]) / REPEATS),
                          "width": float((2.0 * Z * se).mean())})
    # ratio-метрика: выручка на сессию = сумма выручки / сумма сессий
    total_r = vals.sum(axis=1)
    total_s = kv.sum(axis=1)
    ratio_hat = total_r / total_s
    z_lin = vals - ratio_hat[:, None] * kv
    se_delta = np.sqrt(z_lin.var(axis=1, ddof=1) / n) / kv.mean(axis=1)
    hit_delta = np.abs(ratio_hat - population_ratio) <= Z * se_delta
    cov_ratio_delta[n] = float(hit_delta.mean())
    coverage_rows.append({"metric": "ratio", "method": "delta_cluster", "n": n, "coverage": cov_ratio_delta[n],
                          "mcse": math.sqrt(cov_ratio_delta[n] * (1.0 - cov_ratio_delta[n]) / REPEATS),
                          "width": float((2.0 * Z * se_delta).mean())})
    # наивный расчёт по сессиям: каждая сессия считается независимым наблюдением
    sq = revenue_sq[idx].sum(axis=1)
    var_naive = np.maximum(sq - total_s * ratio_hat ** 2, 0.0) / (total_s - 1.0)
    se_naive = np.sqrt(var_naive / total_s)
    hit_naive = np.abs(ratio_hat - population_ratio) <= Z * se_naive
    cov_ratio_naive[n] = float(hit_naive.mean())
    coverage_rows.append({"metric": "ratio", "method": "naive_sessions", "n": n, "coverage": cov_ratio_naive[n],
                          "mcse": math.sqrt(cov_ratio_naive[n] * (1.0 - cov_ratio_naive[n]) / REPEATS),
                          "width": float((2.0 * Z * se_naive).mean())})

# ---- Перцентиль выручки сессии: матрица «пользователь × сессии» для кластерного бутстрепа
counts = users["sessions"].to_numpy(dtype=int)
max_k = int(counts.max())
offsets = np.concatenate(([0], np.cumsum(counts)))
sessions_sorted = sessions.sort_values(["user_id", "session_id"], kind="stable")
flat_revenue = sessions_sorted["revenue"].to_numpy(dtype=float)
pos_in_user = np.arange(len(flat_revenue)) - np.repeat(offsets[:-1], counts)
U = np.full((n_pop, max_k), -np.inf)
U[np.repeat(np.arange(n_pop), counts), pos_in_user] = flat_revenue

q_rng = np.random.default_rng(SIM_SEED + 1)
cov_q_cluster, cov_q_naive = {}, {}
for n in Q_GRID:
    hit_cluster = hit_naive = 0
    width_cluster, width_naive = [], []
    for _ in range(Q_REPEATS):
        uidx = q_rng.integers(0, n_pop, size=n)
        Us = U[uidx]
        Cl = counts[uidx]
        valid = Us[np.isfinite(Us)]
        total = len(valid)
        qs_naive = _naive_bootstrap_q_draws(valid, Q_LEVEL, Q_DRAWS, q_rng)
        lo, hi = np.quantile(qs_naive, [0.025, 0.975])
        hit_naive += int(lo <= population_q95 <= hi)
        width_naive.append(hi - lo)
        qs_cluster = _cluster_bootstrap_q_draws(Us, Cl, Q_LEVEL, Q_DRAWS, q_rng)
        lo, hi = np.quantile(qs_cluster, [0.025, 0.975])
        hit_cluster += int(lo <= population_q95 <= hi)
        width_cluster.append(hi - lo)
    cov_q_naive[n] = hit_naive / Q_REPEATS
    cov_q_cluster[n] = hit_cluster / Q_REPEATS
    coverage_rows.append({"metric": "percentile", "method": "bootstrap_naive", "n": n,
                          "coverage": cov_q_naive[n],
                          "mcse": math.sqrt(cov_q_naive[n] * (1.0 - cov_q_naive[n]) / Q_REPEATS),
                          "width": float(np.mean(width_naive))})
    coverage_rows.append({"metric": "percentile", "method": "bootstrap_cluster", "n": n,
                          "coverage": cov_q_cluster[n],
                          "mcse": math.sqrt(cov_q_cluster[n] * (1.0 - cov_q_cluster[n]) / Q_REPEATS),
                          "width": float(np.mean(width_cluster))})

coverage_table = pd.DataFrame(coverage_rows)

cov_value_small = publish("cov_value_small", cov_value[N_GRID[0]], "f3")
cov_value_large = publish("cov_value_large", cov_value[N_GRID[-1]], "f3")
cov_ratio_delta_small = publish("cov_ratio_delta_small", cov_ratio_delta[N_GRID[0]], "f3")
cov_ratio_delta_large = publish("cov_ratio_delta_large", cov_ratio_delta[N_GRID[-1]], "f3")
cov_ratio_naive_small = publish("cov_ratio_naive_small", cov_ratio_naive[N_GRID[0]], "f3")
cov_ratio_naive_large = publish("cov_ratio_naive_large", cov_ratio_naive[N_GRID[-1]], "f3")
cov_q_cluster_small = publish("cov_q_cluster_small", cov_q_cluster[Q_GRID[0]], "f3")
cov_q_cluster_large = publish("cov_q_cluster_large", cov_q_cluster[Q_GRID[-1]], "f3")
cov_q_naive_small = publish("cov_q_naive_small", cov_q_naive[Q_GRID[0]], "f3")
cov_q_naive_large = publish("cov_q_naive_large", cov_q_naive[Q_GRID[-1]], "f3")

print(f"A1: популяция — {n_pop} пользователей; средняя выручка на пользователя {format_number(pop_value, 'f0')} ₽, "
      f"выручка на сессию {format_number(pop_ratio, 'f1')} ₽, верхний перцентиль выручки сессии {format_number(pop_q95, 'int')} ₽")
print(f"Покрытие: value normal {format_number(cov_value_small, 'f3')} → {format_number(cov_value_large, 'f3')} "
      f"(n = {n_small} → {n_large}); ratio delta {format_number(cov_ratio_delta_small, 'f3')} → "
      f"{format_number(cov_ratio_delta_large, 'f3')}, naive {format_number(cov_ratio_naive_small, 'f3')} → "
      f"{format_number(cov_ratio_naive_large, 'f3')}; перцентиль cluster {format_number(cov_q_cluster_small, 'f3')} → "
      f"{format_number(cov_q_cluster_large, 'f3')}, naive {format_number(cov_q_naive_small, 'f3')} → "
      f"{format_number(cov_q_naive_large, 'f3')}")
coverage_table
