"""Эталон шага A1 «Наивный анализ и его цена: перестановки на уровне кластеров» — каркас p5-cluster, тип шага validate.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: очищенный журнал, таблица «пользователь × группа» и размеры кластеров из шага L1.
Артефакт: таблица перестановок по метрикам и методам с MCSE и выводом.
Инструменты: не требуются (CR1 и t-распределение считаются по формулам).
Проверки: check/A1.py — repeats_enough, naive_inflates, correct_hold, direction_depends_on_metric.
"""
NUMBERS = (
    "placebo_repeats",
    "placebo_seed",
    "placebo_mcse",
    "fpr_naive_copy",
    "fpr_agg_user",
    "fpr_cr1",
    "fpr_naive_natural",
    "mcse_naive_copy",
    "mcse_agg_user",
    "mcse_cr1",
    "mcse_naive_natural",
)

from scipy import stats as scipy_stats

alpha = float(plan["alpha"])
k = users["sessions"].to_numpy(dtype=float)          # размеры кластеров
y = users["order"].to_numpy(dtype=float)             # исход пользователя: заказ 0/1
is_b_obs = (users["group"] == "B").to_numpy()
G = len(y)
N = int(k.sum())
n_b_users = int(is_b_obs.sum())

# Сессионная копия исхода: исход пользователя приписан каждой его сессии
ko = k * y
total_ko = float(ko.sum())

placebo_repeats = publish("placebo_repeats", 1000, "int")
placebo_seed = publish("placebo_seed", 2026, "int")
rng = np.random.default_rng(placebo_seed)
a_weight = k ** 2
total_a = float(a_weight.sum())
total_ay = float((a_weight * y).sum())

hits = {"naive_copy": 0, "agg_user": 0, "cr1": 0, "naive_natural": 0}
batch = 50
for start in range(0, placebo_repeats, batch):
    size = min(batch, placebo_repeats - start)
    labels = np.zeros((size, G), dtype=bool)
    for row in range(size):
        labels[row, rng.permutation(G)[:n_b_users]] = True
    # Наивный тест по сессиям на сессионной копии конверсии
    n1 = labels @ k
    n0 = N - n1
    x1 = labels @ ko
    x0 = total_ko - x1
    p1, p0 = x1 / n1, x0 / n0
    pooled = (x1 + x0) / (n1 + n0)
    se0 = np.sqrt(pooled * (1.0 - pooled) * (1.0 / n1 + 1.0 / n0))
    p_naive_copy = 2.0 * scipy_stats.norm.sf(np.abs((p1 - p0) / se0))
    hits["naive_copy"] += int((p_naive_copy < alpha).sum())
    # Агрегация к пользователю: один исход на пользователя
    n1u = labels.sum(axis=1)
    n0u = G - n1u
    x1u = labels @ y
    x0u = float(y.sum()) - x1u
    p1u, p0u = x1u / n1u, x0u / n0u
    pooled_u = (x1u + x0u) / G
    se0_u = np.sqrt(pooled_u * (1.0 - pooled_u) * (1.0 / n1u + 1.0 / n0u))
    p_agg = 2.0 * scipy_stats.norm.sf(np.abs((p1u - p0u) / se0_u))
    hits["agg_user"] += int((p_agg < alpha).sum())
    # Естественная доля сессий с заказом: заказ стоит в одной сессии пользователя
    x1n = labels @ y
    x0n = float(y.sum()) - x1n
    p1n, p0n = x1n / n1, x0n / n0
    pooled_n = (x1n + x0n) / (n1 + n0)
    se0_n = np.sqrt(pooled_n * (1.0 - pooled_n) * (1.0 / n1 + 1.0 / n0))
    p_natural = 2.0 * scipy_stats.norm.sf(np.abs((p1n - p0n) / se0_n))
    hits["naive_natural"] += int((p_natural < alpha).sum())
    # CR1: разность по сессиям, SE по кластерам, p-value по t с G − 1 степенями свободы
    B1 = labels @ (a_weight * y)
    B0 = (labels @ a_weight) - B1
    A1s = total_ay - B1
    A0s = total_a - total_ay - B0
    m1, m0 = x1 / n1, x0 / n0
    S1 = (1.0 - m1) ** 2 * B1 + m1 ** 2 * B0
    S0 = S1 + (1.0 - m0) ** 2 * A1s + m0 ** 2 * A0s
    var_cr = (S0 + S1 * ((n0 / n1) ** 2 - 1.0)) / n0 ** 2
    var_cr = var_cr * (G / (G - 1.0)) * ((N - 1.0) / (N - 2.0))
    z_cr = (m1 - m0) / np.sqrt(var_cr)
    p_cr1 = 2.0 * scipy_stats.t.sf(np.abs(z_cr), G - 1)
    hits["cr1"] += int((p_cr1 < alpha).sum())

placebo_mcse = publish("placebo_mcse", math.sqrt(alpha * (1.0 - alpha) / placebo_repeats), "f4")
fpr_naive_copy = publish("fpr_naive_copy", hits["naive_copy"] / placebo_repeats, "f3")
fpr_agg_user = publish("fpr_agg_user", hits["agg_user"] / placebo_repeats, "f3")
fpr_cr1 = publish("fpr_cr1", float(hits["cr1"]) / placebo_repeats, "f3")
fpr_naive_natural = publish("fpr_naive_natural", hits["naive_natural"] / placebo_repeats, "f3")
mcse_naive_copy = publish("mcse_naive_copy", math.sqrt(fpr_naive_copy * (1.0 - fpr_naive_copy) / placebo_repeats), "f4")
mcse_agg_user = publish("mcse_agg_user", math.sqrt(fpr_agg_user * (1.0 - fpr_agg_user) / placebo_repeats), "f4")
mcse_cr1 = publish("mcse_cr1", math.sqrt(fpr_cr1 * (1.0 - fpr_cr1) / placebo_repeats), "f4")
mcse_naive_natural = publish(
    "mcse_naive_natural", math.sqrt(fpr_naive_natural * (1.0 - fpr_naive_natural) / placebo_repeats), "f4"
)

naive_verdict = "выше уровня: исход повторён в каждой сессии пользователя"
agg_verdict = "уровень держится: единица анализа совпадает с рандомизацией"
cr1_verdict = "уровень держится: SE считана по кластерам, p-value по t"
natural_verdict = "уровень не завышен: внутри пользователя заказ не более одного"
placebo_table = pd.DataFrame([
    {"метрика": "конверсия пользователя, приписанная его сессиям", "метод": "наивный тест по сессиям",
     "повторы": placebo_repeats, "доля p < α": fpr_naive_copy, "MCSE": mcse_naive_copy,
     "отклонение в MCSE": (fpr_naive_copy - alpha) / mcse_naive_copy, "вывод": naive_verdict},
    {"метрика": "конверсия пользователя, приписанная его сессиям", "метод": "агрегация к пользователю",
     "повторы": placebo_repeats, "доля p < α": fpr_agg_user, "MCSE": mcse_agg_user,
     "отклонение в MCSE": (fpr_agg_user - alpha) / mcse_agg_user, "вывод": agg_verdict},
    {"метрика": "конверсия пользователя, приписанная его сессиям", "метод": "CR1 по пользователям",
     "повторы": placebo_repeats, "доля p < α": fpr_cr1, "MCSE": mcse_cr1,
     "отклонение в MCSE": (fpr_cr1 - alpha) / mcse_cr1, "вывод": cr1_verdict},
    {"метрика": "естественная доля сессий с заказом", "метод": "наивный тест по сессиям",
     "повторы": placebo_repeats, "доля p < α": fpr_naive_natural, "MCSE": mcse_naive_natural,
     "отклонение в MCSE": (fpr_naive_natural - alpha) / mcse_naive_natural, "вывод": natural_verdict},
])
print(f"A1: перестановок {placebo_repeats} (сид {placebo_seed}, MCSE плана {placebo_mcse:.4f}); сессионная копия: "
      f"наивный по сессиям {fpr_naive_copy:.3f}, агрегация {fpr_agg_user:.3f}, CR1 {fpr_cr1:.3f}; естественная "
      f"сессионная {fpr_naive_natural:.3f} при уровне {alpha}")
placebo_table
