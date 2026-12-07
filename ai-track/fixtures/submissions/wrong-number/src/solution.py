"""СИНТЕТИЧЕСКАЯ ФИКСТУРА ГРЕЙДЕРА (AI-06): ошибка в числе — среднее B делится на n_B + 1."""
from pathlib import Path

import numpy as np
import pandas as pd

REPS = 2000


def perm_p(x_a, x_b, seed, reps=REPS):
    """Перестановочный p-value для |mean(B) − mean(A)| (алгоритм P спеки AI-06, без ошибки)."""
    x = np.concatenate([x_a, x_b])
    n, n_b = len(x), len(x_b)
    obs = abs(x_b.mean() - x_a.mean())
    rng = np.random.default_rng(seed)
    count = 0
    for _ in range(reps):
        idx = rng.permutation(n)
        d = abs(x[idx[:n_b]].mean() - x[idx[n_b:]].mean())
        count += d >= obs
    return int(count) / reps


def run(data_dir, seed=11) -> dict:
    df = pd.read_csv(Path(data_dir) / "groups.csv")
    x_a = df.loc[df["group"] == "A", "metric"].to_numpy()
    x_b = df.loc[df["group"] == "B", "metric"].to_numpy()
    mean_b = x_b.sum() / (len(x_b) + 1)  # ошибка: знаменатель n_B + 1
    diff = mean_b - x_a.mean()
    se = np.sqrt(x_a.var(ddof=1) / len(x_a) + x_b.var(ddof=1) / len(x_b))
    return {
        "values": {
            "diff_mean": {"value": float(diff), "method": "mean_diff"},
            "t_stat": {"value": float(diff / se), "method": "welch"},
            "perm_p": {"value": perm_p(x_a, x_b, seed), "method": "permutation", "reps": REPS, "seed": seed},
        },
        "decisions": {"primary_method": "welch"},
    }
