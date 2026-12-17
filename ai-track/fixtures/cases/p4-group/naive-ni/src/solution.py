"""ФИКСТУРА (specs/AI-31.md, DL-23): неверное решение кейса p4-group-sequential, не раздаётся студентам.

Ошибка: в ni_upper_min сдана верхняя граница обычного одностороннего 95 % ДИ роста отмен на день остановки GST
(known_errors ключа, MC-sequential-1a) вместо минимума верхней границы доверительной последовательности; остальное
как в correct. Ожидается correctness = fail у ni_upper_min с misconception_id = MC-sequential-1a.
Только для сквозного теста грейдера на фикстурном варианте `ai-track/fixtures/variants-p4/`.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

# cell-004
ALPHA = 0.05
ALPHA_PRIMARY = ALPHA / 2
P_BASE = 0.05
MDE = 0.005
N_DAY = 3_000
PLAN_DAYS = 14
N_MAX = PLAN_DAYS * N_DAY              # cell-026
N_PATHS = 1_000_000                    # условие кейса: n_paths = 10⁶ для границ GST (cell-015)

norm = stats.norm


def obf_spending(t, alpha):
    """cell-012."""
    return 2 * norm.sf(norm.ppf(1 - alpha / 2) / np.sqrt(t))


def null_paths(looks: np.ndarray, n_paths: int, seed: int = 11) -> np.ndarray:
    """cell-012."""
    rng = np.random.default_rng(seed)
    gaps = np.sqrt(np.diff(looks, prepend=0.0))
    walk = rng.standard_normal((n_paths, len(looks)), dtype=np.float32) * gaps
    return np.cumsum(walk, axis=1) / np.sqrt(looks)


def gst_boundaries(spending, looks, alpha: float = ALPHA_PRIMARY, n_paths: int = N_PATHS, seed: int = 11):
    """cell-015."""
    looks = np.asarray(looks, dtype=float)
    z = np.abs(null_paths(looks, n_paths, seed))
    alive = np.ones(n_paths, dtype=bool)
    spent, bounds = 0.0, []
    for i, t in enumerate(looks):
        step = float(spending(t, alpha)) - spent
        spent += step
        values = z[alive, i]
        k = int(step * n_paths)
        bound = np.partition(values, -k)[-k] if k >= 100 else norm.isf(step / 2)
        bounds.append(bound)
        alive[alive] = values < bound
    return np.array(bounds)


def msprt_log_lambda(diff, V, tau: float):
    """cell-029."""
    return 0.5 * np.log(V / (V + tau ** 2)) + diff ** 2 * tau ** 2 / (2 * V * (V + tau ** 2))


def msprt_radius(V, tau: float, alpha: float = ALPHA_PRIMARY):
    """cell-029."""
    return np.sqrt(2 * V * (V + tau ** 2) / tau ** 2 * (np.log(1 / alpha) + 0.5 * np.log((V + tau ** 2) / V)))


def always_valid_p(diff, V, tau: float) -> np.ndarray:
    """cell-029."""
    return np.minimum.accumulate(np.minimum(1.0, np.exp(-msprt_log_lambda(diff, V, tau))))


def tau_from_plan(V_plan: float, alpha: float = ALPHA_PRIMARY) -> float:
    """cell-029."""
    c = -2 * np.log(alpha) + np.log(-2 * np.log(alpha) + 1)
    return float(np.sqrt(c * V_plan))


# cell-030
SIGMA2_DIFF = P_BASE * (1 - P_BASE) + (P_BASE + MDE) * (1 - P_BASE - MDE)
TAU = tau_from_plan(SIGMA2_DIFF / N_MAX)

# cell-037
CHECK_MEDIAN, CHECK_SIGMA = 12_000, 1.2
CAP = float(np.round(stats.lognorm.ppf(0.99, CHECK_SIGMA, scale=CHECK_MEDIAN), -3))


def history_revenue(n: int, seed: int = 7) -> np.ndarray:
    """cell-037."""
    rng = np.random.default_rng(seed)
    booked = rng.random(n) < P_BASE
    return booked * rng.lognormal(np.log(CHECK_MEDIAN), CHECK_SIGMA, n)


def daily_cumulative(df: pd.DataFrame, metric: str) -> pd.DataFrame:
    """cell-050."""
    grouped = (df.assign(square=df[metric] ** 2).groupby(["day", "group"])
               .agg(n=(metric, "size"), total=(metric, "sum"), squares=("square", "sum")).unstack().cumsum())
    n_a, n_b = grouped[("n", "A")], grouped[("n", "B")]
    mean_a, mean_b = grouped[("total", "A")] / n_a, grouped[("total", "B")] / n_b
    var_a = grouped[("squares", "A")] / n_a - mean_a ** 2
    var_b = grouped[("squares", "B")] / n_b - mean_b ** 2
    return pd.DataFrame({"n_a": n_a, "n_b": n_b, "mean_a": mean_a, "mean_b": mean_b,
                         "diff": mean_b - mean_a, "V": var_a / n_a + var_b / n_b})


def replay_gst(cum: pd.DataFrame, spending, n_max: int = N_MAX, alpha: float = ALPHA_PRIMARY) -> pd.DataFrame:
    """cell-054."""
    share = ((cum["n_a"] + cum["n_b"]) / (2 * n_max)).clip(upper=1).to_numpy().copy()
    share[-1] = 1.0
    bounds = gst_boundaries(spending, share, alpha)
    z = (cum["diff"] / np.sqrt(cum["V"])).to_numpy()
    return cum.assign(share=share, z=z, bound=bounds, radius=bounds * np.sqrt(cum["V"]), crossed=np.abs(z) >= bounds)


def replay_msprt(cum: pd.DataFrame, tau: float, alpha: float = ALPHA_PRIMARY) -> pd.DataFrame:
    """cell-054."""
    pvalue = always_valid_p(cum["diff"].to_numpy(), cum["V"].to_numpy(), tau)
    return cum.assign(p_always=pvalue, radius=msprt_radius(cum["V"], tau, alpha), crossed=pvalue <= alpha)


def first_day(result: pd.DataFrame):
    """cell-055."""
    return int(result.index[result["crossed"].argmax()]) if result["crossed"].any() else None


def cohort_effects(df: pd.DataFrame, metric: str = "converted", period: int = 7) -> pd.DataFrame:
    """cell-071."""
    cohort = (df["day"] - 1) // period + 1
    grouped = df.groupby([cohort, "group"])[metric].agg(["mean", "var", "size"]).unstack()
    effect = grouped[("mean", "B")] - grouped[("mean", "A")]
    se = np.sqrt(grouped[("var", "A")] / grouped[("size", "A")] + grouped[("var", "B")] / grouped[("size", "B")])
    return pd.DataFrame({"effect": effect, "se": se, "low": effect - 1.96 * se, "high": effect + 1.96 * se})


def analyse(logs: pd.DataFrame) -> dict:
    """Разделы 5, 7, 9 ноутбука на логах варианта: cell-047, cell-055, cell-057, cell-072, cell-086, q06-p4-ni-min."""
    logs = logs.copy()
    logs["day"] = (logs["date"] - logs["date"].min()).dt.days + 1
    logs["revenue_capped"] = logs["revenue_rub"].clip(upper=CAP)
    plan_logs = logs[logs["day"] <= PLAN_DAYS]

    gst_conv = replay_gst(daily_cumulative(plan_logs, "converted"), obf_spending)
    stop_day = first_day(gst_conv)

    capped_hist = np.minimum(history_revenue(3_000_000), CAP)
    tau_rev = tau_from_plan(2 * capped_hist.var() / N_MAX)
    p_cancel = 0.009
    tau_cancel = tau_from_plan(2 * p_cancel * (1 - p_cancel) / N_MAX, alpha=2 * ALPHA)

    weekly = cohort_effects(logs)
    msprt_full = replay_msprt(daily_cumulative(logs, "converted"), TAU)
    full_rev = replay_msprt(daily_cumulative(logs, "revenue_capped"), tau_rev)
    full_cancel = replay_msprt(daily_cumulative(logs, "cancelled"), tau_cancel, alpha=2 * ALPHA)
    harm = (full_cancel["diff"] - full_cancel["radius"]) > 0
    harm_day = int(full_cancel.index[harm.argmax()]) if harm.any() else None
    upper_cancel = full_cancel["diff"] + full_cancel["radius"]
    return {"stop_day": stop_day, "msprt_full": msprt_full, "full_rev": full_rev, "full_cancel": full_cancel,
            "harm_day": harm_day, "upper_cancel": upper_cancel, "weekly": weekly}


def naive_upper(cum: pd.DataFrame, day: int) -> float:
    """Ошибка: верхняя граница обычного одностороннего 95 % ДИ на день, выбранный подглядыванием."""
    row = cum.loc[day]
    return float(row["diff"] + norm.ppf(0.95) * np.sqrt(row["V"]))


def values_of(a: dict) -> dict:
    stop = a["stop_day"]
    conv, rev, cancel, weekly = a["msprt_full"], a["full_rev"], a["full_cancel"], a["weekly"]
    return {
        "stop_day_gst": {"value": stop, "method": "gst_obf_replay"},
        "msprt_conv_first_day": {"value": first_day(conv), "method": "msprt"},
        "conv_diff_stop": {"value": float(conv.loc[stop, "diff"]), "method": "msprt"},
        "conv_radius_stop": {"value": float(conv.loc[stop, "radius"]), "method": "msprt"},
        "rev_diff_d28": {"value": float(rev.loc[28, "diff"]), "method": "msprt"},
        "rev_radius_d28": {"value": float(rev.loc[28, "radius"]), "method": "msprt"},
        "cancel_diff_d28": {"value": float(cancel.loc[28, "diff"]), "method": "msprt_alpha10"},
        "cancel_radius_d28": {"value": float(cancel.loc[28, "radius"]), "method": "msprt_alpha10"},
        "harm_day": {"value": a["harm_day"], "method": "msprt_alpha10"},
        "ni_upper_min": {"value": naive_upper(cancel, stop), "method": "msprt_alpha10"},   # ошибка: обычный ДИ
        "ni_upper_min_day": {"value": int(a["upper_cancel"].idxmin()), "method": "msprt_alpha10"},
        "cohort_w1_effect": {"value": float(weekly.loc[1, "effect"]), "method": "cohort_wald"},
        "cohort_w4_effect": {"value": float(weekly.loc[4, "effect"]), "method": "cohort_wald"},
    }


def run(data_dir) -> dict:
    logs = pd.read_csv(Path(data_dir) / "hotdeals_ab.csv", parse_dates=["date"])
    return {
        "values": values_of(analyse(logs)),
        "decisions": {"rollout": "no", "primary_metric_verdict": "effect_shown", "cancel_ni": "not_shown"},
    }


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    task = json.loads((root / "task.json").read_text(encoding="utf-8"))
    out = run("data")
    doc = {"task_id": task["task_id"], "contract_version": task["contract_version"],
           "variant_id": task["variant_id"], **out}
    (root / "results.json").write_text(
        json.dumps(doc, sort_keys=True, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
