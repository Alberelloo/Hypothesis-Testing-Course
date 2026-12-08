"""СИНТЕТИЧЕСКАЯ ФИКСТУРА ГРЕЙДЕРА (AI-06): недетерминированное решение — генератор без зерна."""
from pathlib import Path

import numpy as np
import pandas as pd

REPS = 2000


def run(data_dir, seed=11) -> dict:
    df = pd.read_csv(Path(data_dir) / "groups.csv")
    x_a = df.loc[df["group"] == "A", "metric"].to_numpy()
    x_b = df.loc[df["group"] == "B", "metric"].to_numpy()
    diff = x_b.mean() - x_a.mean()
    se = np.sqrt(x_a.var(ddof=1) / len(x_a) + x_b.var(ddof=1) / len(x_b))
    x = np.concatenate([x_a, x_b])
    n, n_b = len(x), len(x_b)
    obs = abs(diff)
    rng = np.random.default_rng()  # ошибка: зерно не передано, параметр seed проигнорирован
    count = 0
    for _ in range(REPS):
        idx = rng.permutation(n)
        d = abs(x[idx[:n_b]].mean() - x[idx[n_b:]].mean())
        count += d >= obs
    return {
        "values": {
            "diff_mean": {"value": float(diff), "method": "mean_diff"},
            "t_stat": {"value": float(diff / se), "method": "welch"},
            "perm_p": {"value": int(count) / REPS, "method": "permutation", "reps": REPS, "seed": seed},
        },
        "decisions": {"primary_method": "welch", "sample_id": str(rng.integers(2**62))},
    }
