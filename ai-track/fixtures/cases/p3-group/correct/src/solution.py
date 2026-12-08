"""ФИКСТУРА (specs/AI-28.md, DL-23): эталонное решение кейса p3-group-offline, не раздаётся студентам.

Только для сквозного теста грейдера на синтетической панели (`ai-track/variants/p3/synthetic_rossmann.py`, не
данные курса) и фикстурной легенде `ai-track/fixtures/variants-p3/`; ожидается all_passed. Функции — копия
ячеек practice.ipynb П3 (cell-004, cell-006, cell-011, cell-014, cell-025, cell-028, cell-041, cell-066,
cell-069, cell-070, cell-076, cell-077): песочница грейдера ноутбук не читает. Дрейф ноутбука против копии
ловит AI28-INV-4 (сверка с исполнением ячеек ноутбука на той же панели).
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import nnls

# cell-004
SEED = 2027
PRE_WEEKS = 12
POST_WEEKS = 6
WAVE1_START = pd.Timestamp("2015-02-02")
WAVE2_START = pd.Timestamp("2015-05-04")
FULL_WEEKS = ("2013-01-07", "2015-07-26")     # cell-006: только полные недели
YEAR_WEEKS = 52


def weekly_panel(sales: pd.DataFrame) -> pd.DataFrame:
    """cell-006: недельные суммы выручки, покупателей и открытых дней по магазину."""
    sales = sales[sales["Date"].between(*FULL_WEEKS)].copy()
    sales["week"] = sales["Date"].dt.to_period("W-SUN").dt.start_time
    return (sales.groupby(["week", "Store"])
            .agg(revenue=("Sales", "sum"), customers=("Customers", "sum"), open_days=("Open", "sum"))
            .reset_index())


def good_stores(weekly: pd.DataFrame, min_open_days: int = 4) -> pd.Index:
    """cell-011."""
    revenue = weekly.pivot(index="week", columns="Store", values="revenue")
    open_days = weekly.pivot(index="week", columns="Store", values="open_days")
    good = (revenue > 0).all() & (open_days >= min_open_days).all()
    return revenue.columns[good]


def make_pairs(features: np.ndarray) -> np.ndarray:
    """cell-025."""
    dist = ((features[:, None] - features[None]) ** 2).sum(axis=2).astype(float)
    np.fill_diagonal(dist, np.inf)
    used = np.zeros(len(features), bool)
    pairs = []
    for i in np.argsort(dist.min(axis=1)):
        if used[i]:
            continue
        candidates = np.where(used, np.inf, dist[i])
        j = int(candidates.argmin())
        if np.isfinite(candidates[j]):
            used[i] = used[j] = True
            pairs.append((i, j))
    return np.array(pairs)


def store_features(pre: np.ndarray) -> np.ndarray:
    """cell-028."""
    level = pre.mean(axis=0)
    return np.c_[3 * level, (pre - level).T]


def apply_pilot(matrix, treated, t0, uplift, stockout=None):
    """cell-041."""
    result = matrix.copy()
    effect = np.tile(uplift[treated], (POST_WEEKS, 1))
    if stockout is not None:
        effect[2:4, stockout[treated]] = 0
    result[t0:t0 + POST_WEEKS, treated] += effect
    return result


def did_estimate(matrix, treated, control, t0) -> dict:
    """cell-069."""
    delta = matrix[t0:t0 + POST_WEEKS].mean(axis=0) - matrix[t0 - PRE_WEEKS:t0].mean(axis=0)
    a, b = delta[treated], delta[control]
    effect = a.mean() - b.mean()
    se = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return {"effect": effect, "se": se, "low": effect - 1.96 * se, "high": effect + 1.96 * se}


def match_controls(features, treated, candidates) -> np.ndarray:
    """cell-076."""
    dist = ((features[treated][:, None] - features[candidates][None]) ** 2).sum(axis=2)
    taken, chosen = set(), []
    for row in dist:
        j = next(q for q in np.argsort(row) if q not in taken)
        taken.add(j)
        chosen.append(candidates[j])
    return np.array(chosen)


def yoy_estimate(matrix, treated, control, t0) -> dict:
    """cell-076."""
    now = matrix[t0:t0 + POST_WEEKS].mean(axis=0) - matrix[t0 - PRE_WEEKS:t0].mean(axis=0)
    last = (matrix[t0 - YEAR_WEEKS:t0 - YEAR_WEEKS + POST_WEEKS].mean(axis=0)
            - matrix[t0 - YEAR_WEEKS - PRE_WEEKS:t0 - YEAR_WEEKS].mean(axis=0))
    delta = now - last
    a, b = delta[treated], delta[control]
    effect = a.mean() - b.mean()
    se = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return {"effect": effect, "se": se, "low": effect - 1.96 * se, "high": effect + 1.96 * se}


def synth_effect(matrix, treated, candidates, t0, weeks_back: int = 60) -> float:
    """cell-077."""
    start = max(0, t0 - weeks_back)
    pre = matrix[start:t0] - matrix[start:t0].mean(axis=0)
    a = np.r_[pre[:, candidates], 100 * np.ones((1, len(candidates)))]
    w = nnls(a, np.r_[pre[:, treated].mean(axis=1), 100])[0]
    w = w / w.sum()
    gain = matrix[t0:t0 + POST_WEEKS].mean(axis=0) - matrix[start:t0].mean(axis=0)
    return gain[treated].mean() - (gain[candidates] * w).sum()


def second_wave(sales: pd.DataFrame, store_info: pd.DataFrame, pilot: pd.DataFrame) -> dict:
    """Разделы 1, 5, 6 ноутбука на панели и легенде: оценки второй волны (cell-070, cell-077)."""
    weekly = weekly_panel(sales)
    good = good_stores(weekly)
    revenue = weekly.pivot(index="week", columns="Store", values="revenue")[good]
    y_rev = np.log(revenue)
    Y = y_rev.to_numpy()
    WEEKS, STORES = y_rev.index, y_rev.columns.to_numpy()
    n_all = Y.shape[1]
    missing = set(STORES) - set(store_info.index)
    if missing:
        raise ValueError(f"store.csv: нет {len(missing)} магазинов панели")

    pilot = pilot.set_index("store").loc[STORES]
    pool_idx = np.where(pilot["in_pool"] == 1)[0]
    t1, t2 = WEEKS.get_loc(WAVE1_START), WEEKS.get_loc(WAVE2_START)
    rng = np.random.default_rng(SEED)
    pairs = pool_idx[make_pairs(store_features(Y[t1 - PRE_WEEKS:t1, pool_idx]))]
    flip = rng.integers(0, 2, len(pairs)).astype(bool)
    treated1 = np.where(flip, pairs[:, 0], pairs[:, 1])
    traffic_up = pilot["traffic_uplift"].to_numpy()
    check_up = pilot["check_uplift"].to_numpy()
    stockout = pilot["stockout_if_treated"].to_numpy().astype(bool)
    Y1 = apply_pilot(Y, treated1, t1, traffic_up + check_up, stockout)

    business_idx = np.where(pilot["business_list"] == 1)[0]
    rest2 = np.setdiff1d(np.arange(n_all), np.r_[business_idx, treated1])
    Y2 = apply_pilot(Y1, business_idx, t2, traffic_up + check_up)

    matched2 = match_controls(store_features(Y2[t2 - PRE_WEEKS:t2]), business_idx, rest2)
    return {
        "naive": did_estimate(Y2, business_idx, rest2, t2),
        "placebo": did_estimate(Y2, business_idx, rest2, t2 - YEAR_WEEKS),
        "matched": did_estimate(Y2, business_idx, matched2, t2),
        "synth": synth_effect(Y2, business_idx, rest2, t2),
        "yoy": yoy_estimate(Y2, business_idx, rest2, t2),
    }


def values_of(est: dict) -> dict:
    return {
        "naive_did_effect": {"value": float(est["naive"]["effect"]), "method": "did_all"},
        "naive_did_se": {"value": float(est["naive"]["se"]), "method": "did_all"},
        "placebo_effect": {"value": float(est["placebo"]["effect"]), "method": "did_all"},
        "placebo_se": {"value": float(est["placebo"]["se"]), "method": "did_all"},
        "did_matched_effect": {"value": float(est["matched"]["effect"]), "method": "did_matched"},
        "synth_effect": {"value": float(est["synth"]), "method": "synth_nnls"},
        "yoy_effect": {"value": float(est["yoy"]["effect"]), "method": "did_yoy"},
        "yoy_se": {"value": float(est["yoy"]["se"]), "method": "did_yoy"},
    }


def run(data_dir) -> dict:
    data = Path(data_dir)
    sales = pd.read_csv(data / "train.csv", parse_dates=["Date"], low_memory=False)
    store_info = pd.read_csv(data / "store.csv").set_index("Store")
    pilot = pd.read_csv(data / "pilot_stores.csv")
    est = second_wave(sales, store_info, pilot)
    return {
        "values": values_of(est),
        "decisions": {"decision": "new_randomized_wave", "primary_estimate": "yoy",
                      "second_wave_as_evidence": "no"},
    }


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    task = json.loads((root / "task.json").read_text(encoding="utf-8"))
    out = run("data")
    doc = {"task_id": task["task_id"], "contract_version": task["contract_version"],
           "variant_id": task["variant_id"], **out}
    (root / "results.json").write_text(
        json.dumps(doc, sort_keys=True, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
