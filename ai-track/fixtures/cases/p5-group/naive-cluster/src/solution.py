"""ФИКСТУРА (specs/AI-12.md, DL-23): неверное решение кейса p5-group-clusters, не раздаётся студентам.

Ошибка: в cluster_p сдан наивный p-value Уэлча по заказам (known_errors ключа, MC-trust-4a); остальное как в correct.
Ожидается correctness = fail у cluster_p с misconception_id = MC-trust-4a.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ALPHA = 0.05          # уровень значимости плацебо, двусторонний
REPS = 1000           # число перестановок = mc.reps задачи
TREATMENT = "B"


def load(data_dir) -> pd.DataFrame:
    """Заказы с группой даркстора: одна строка — один заказ, столбец B = 1 для группы B."""
    assignments = pd.read_csv(Path(data_dir) / "assignments.csv")
    orders = pd.read_csv(Path(data_dir) / "orders.csv")
    df = orders.merge(assignments, on="store_id", validate="many_to_one")
    df["B"] = (df["group"] == TREATMENT).astype(int)
    return df


def store_sums(df: pd.DataFrame) -> pd.DataFrame:
    """По даркстору: в группе B ли, число заказов n, сумма s и сумма квадратов ss времени доставки."""
    g = df.groupby("store_id")
    return pd.DataFrame({"is_b": g["B"].first() == 1, "n": g["delivery_min"].size().astype(float),
                         "s": g["delivery_min"].sum(), "ss": (df["delivery_min"] ** 2).groupby(df["store_id"]).sum()})


def anova_icc(df: pd.DataFrame) -> float:
    """ANOVA-оценка ICC с m0 = (N − Σm_j²/N)/(k − 1) (лекция 12)."""
    groups = df.groupby("store_id")["delivery_min"]
    sizes, means = groups.size(), groups.mean()
    n, k = sizes.sum(), len(sizes)
    grand = df["delivery_min"].mean()
    msb = (sizes * (means - grand) ** 2).sum() / (k - 1)
    msw = ((df["delivery_min"] - groups.transform("mean")) ** 2).sum() / (n - k)
    m0 = (n - (sizes ** 2).sum() / n) / (k - 1)
    return float((msb - msw) / (msb + (m0 - 1) * msw))


def pvalues(n, s, ss, treated):
    """p-value Уэлча по заказам, CR1 с t(k − 1) и Стьюдента по средним дарксторов; строка treated — назначение."""
    k, N = len(n), n.sum()
    t1, t0 = treated, ~treated
    n1, n0 = (n * t1).sum(axis=1), (n * t0).sum(axis=1)
    y1, y0 = (s * t1).sum(axis=1) / n1, (s * t0).sum(axis=1) / n0
    diff = y1 - y0
    v1 = ((ss * t1).sum(axis=1) - n1 * y1 ** 2) / (n1 - 1)
    v0 = ((ss * t0).sum(axis=1) - n0 * y0 ** 2) / (n0 - 1)
    a1, a0 = v1 / n1, v0 / n0
    se_naive = np.sqrt(a1 + a0)
    df_w = (a1 + a0) ** 2 / (a1 ** 2 / (n1 - 1) + a0 ** 2 / (n0 - 1))
    p_naive = 2 * stats.t.sf(np.abs(diff / se_naive), df_w)
    psi = s - n * np.where(t1, y1[:, None], y0[:, None])
    cr0 = (psi ** 2 * t1).sum(axis=1) / n1 ** 2 + (psi ** 2 * t0).sum(axis=1) / n0 ** 2
    se_cl = np.sqrt(cr0 * k / (k - 1) * (N - 1) / (N - 2))
    p_cluster = 2 * stats.t.sf(np.abs(diff / se_cl), k - 1)
    m = s / n
    k1, k0 = t1.sum(axis=1), t0.sum(axis=1)
    m1, m0 = (m * t1).sum(axis=1) / k1, (m * t0).sum(axis=1) / k0
    q = ((m - m1[:, None]) ** 2 * t1).sum(axis=1) + ((m - m0[:, None]) ** 2 * t0).sum(axis=1)
    p_agg = 2 * stats.t.sf(np.abs((m1 - m0) / np.sqrt(q / (k - 2) * (1 / k1 + 1 / k0))), k - 2)
    return p_naive, p_cluster, p_agg, se_naive, se_cl


def placebo(st: pd.DataFrame, reps, seed) -> dict:
    """Доли p < ALPHA на reps перестановках меток дарксторов с тем же числом дарксторов в B (без поправки +1)."""
    n, s, ss = (st[c].to_numpy(float) for c in ("n", "s", "ss"))
    k, n_treat = len(n), int(st["is_b"].sum())
    rng = np.random.default_rng(seed)
    treated = np.argsort(rng.random((reps, k)), axis=1) < n_treat
    p_naive, p_cluster, p_agg, _, _ = pvalues(n, s, ss, treated)
    return {"naive": float(np.mean(p_naive < ALPHA)), "cluster": float(np.mean(p_cluster < ALPHA)),
            "agg": float(np.mean(p_agg < ALPHA))}


def run(data_dir, seed=0) -> dict:
    df = load(data_dir)
    st = store_sums(df)
    real = st["is_b"].to_numpy()[None, :]
    n, s, ss = (st[c].to_numpy(float) for c in ("n", "s", "ss"))
    p_naive, p_cluster, p_agg, se_naive, se_cl = (float(x[0]) for x in pvalues(n, s, ss, real))
    rates = placebo(st, REPS, seed)
    mc = {"method": "permutation", "reps": REPS, "seed": seed}
    return {
        "values": {
            "icc_hat": {"value": anova_icc(df), "method": "anova"},
            "se_naive": {"value": se_naive, "method": "welch_orders"},
            "naive_p": {"value": p_naive, "method": "welch_orders"},
            "se_cluster": {"value": se_cl, "method": "cr1_t_kminus1"},
            "cluster_p": {"value": p_naive, "method": "cr1_t_kminus1"},  # ошибка: p по заказам
            "agg_p": {"value": p_agg, "method": "student_store_means"},
            "de_emp": {"value": (se_cl / se_naive) ** 2, "method": "cr1_over_welch_sq"},
            "placebo_naive_rate": {"value": rates["naive"], **mc},
            "placebo_cluster_rate": {"value": rates["cluster"], **mc},
            "placebo_agg_rate": {"value": rates["agg"], **mc},
        },
        "decisions": {"primary_method": "student_store_means", "ship": "no"},
    }


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    task = json.loads((root / "task.json").read_text(encoding="utf-8"))
    out = run("data")
    doc = {"task_id": task["task_id"], "contract_version": task["contract_version"],
           "variant_id": task["variant_id"], **out}
    (root / "results.json").write_text(
        json.dumps(doc, sort_keys=True, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
