"""Пак `_toy` — тестовая фикстура ядра движка (specs/AI-22.md, AI-22b). Не домен."""
import numpy as np
import pandas as pd

from ...checks import CheckResult
from ...pack import FieldSpec, MetricSpec, Pack, TableSpec
from ...params import ParamSpec
from ...primitives import (balanced_assignment, cluster_effects, cluster_sizes, cluster_treatment_effects,
                           icc_to_sigma_u, normal_outcomes, unit_ids)
from ...seeds import stream

UNITS = TableSpec("units", [
    FieldSpec("unit_id", "str", "", "идентификатор единицы"),
    FieldSpec("cluster_id", "str", "", "идентификатор кластера (единица рандомизации)"),
    FieldSpec("group", "str", "", "A — контроль, B — воздействие"),
], key=["unit_id"])
EVENTS = TableSpec("events", [
    FieldSpec("event_id", "str", "", "идентификатор события"),
    FieldSpec("unit_id", "str", "", "единица, к которой относится событие"),
    FieldSpec("value", "float", "у.е.", "значение метрики события"),
], key=["event_id"])

PARAMS = [
    ParamSpec("k", "кластеров", 12, (4, 20), (12, 12), "int"),
    ParamSpec("n_treat", "кластеров", 6, (1, 19), (6, 6), "int"),
    ParamSpec("m_mean", "единиц", 20.0, (5.0, 50.0), (20.0, 20.0), "float"),
    ParamSpec("cv", "доля", 0.3, (0.0, 1.0), (0.3, 0.3), "float"),
    ParamSpec("min_size", "единиц", 5, (2, 50), (5, 5), "int"),
    ParamSpec("mu", "у.е.", 10.0, (-100.0, 100.0), (10.0, 10.0), "float"),
    ParamSpec("sigma_e", "у.е.", 2.0, (0.1, 10.0), (2.0, 2.0), "float"),
    ParamSpec("icc", "доля", 0.3, (0.0, 0.9), (0.2, 0.4), "float"),
    ParamSpec("theta", "у.е.", 0.5, (-10.0, 10.0), (0.0, 1.0), "float"),
    ParamSpec("tau", "у.е.", 0.0, (0.0, 5.0), (0.0, 1.0), "float"),
    ParamSpec("decimals", "знаков", 2, (0, 6), (2, 2), "int"),
    ParamSpec("dup_share", "доля", 0.1, (0.0, 1.0), (0.1, 0.1), "float"),
    ParamSpec("icc_tol_se", "SE", 2.0, (0.5, 10.0), (2.0, 2.0), "float"),
]


def anova_icc(values, clusters):
    """ANOVA-оценка ICC с m0 для неравных групп."""
    df = pd.DataFrame({"v": values, "c": clusters})
    g = df.groupby("c")["v"]
    sizes, means = g.size(), g.mean()
    n, k = sizes.sum(), len(sizes)
    grand = df["v"].mean()
    msb = (sizes * (means - grand) ** 2).sum() / (k - 1)
    msw = ((df["v"] - g.transform("mean")) ** 2).sum() / (n - k)
    m0 = (n - (sizes ** 2).sum() / n) / (k - 1)
    return float((msb - msw) / (msb + (m0 - 1) * msw))


def donner_se(icc, m, k):
    """SE ICC по Доннеру для равных групп размера m (приближение при неравных)."""
    return float(np.sqrt(2 * (1 - icc) ** 2 * (1 + (m - 1) * icc) ** 2 / (m * (m - 1) * (k - 1))))


class ToyScenario:
    name = "clusters"
    params = PARAMS
    allowed_breakages = ["duplicate_events"]
    tables = ["units", "events"]

    def generate(self, seed, params, breakages):
        p = params
        k = p["k"]
        sizes = cluster_sizes(stream(seed, "sizes"), k, p["m_mean"], p["cv"], p["min_size"])
        sigma_u = icc_to_sigma_u(p["icc"], p["sigma_e"])
        u = cluster_effects(stream(seed, "u"), k, sigma_u)
        treated = balanced_assignment(stream(seed, "assign"), k, p["n_treat"])
        theta_j = cluster_treatment_effects(stream(seed, "theta_j"), k, p["theta"], p["tau"])
        cidx, y = normal_outcomes(stream(seed, "events"), sizes, p["mu"], u, theta_j, treated,
                                  p["sigma_e"], p["decimals"])
        n = len(y)
        width = len(str(n))
        cluster_id = unit_ids("C", k, 2)
        uid = unit_ids("U", n, width)
        units = pd.DataFrame({"unit_id": uid, "cluster_id": cluster_id[cidx],
                              "group": np.where(treated[cidx], "B", "A")})
        events = pd.DataFrame({"event_id": unit_ids("E", n, width), "unit_id": uid, "value": y})
        if "duplicate_events" in breakages:
            rng = stream(seed, "breakage:duplicate_events")
            n_dup = max(1, int(round(p["dup_share"] * n)))
            rows = np.sort(rng.choice(n, n_dup, replace=False))
            events = pd.concat([events, events.iloc[rows]]).sort_values("event_id", kind="stable")
            events = events.reset_index(drop=True)
        m_bar = float(sizes.mean())
        truth = {
            "k": int(k), "n_units": int(n), "theta": float(p["theta"]),
            "theta_cluster_avg": float(theta_j.mean()),
            "theta_unit_avg": float((sizes * theta_j).sum() / sizes.sum()),
            "icc": float(p["icc"]), "sigma_u": sigma_u, "sigma_e": float(p["sigma_e"]),
            "m_mean_realized": m_bar, "cv_realized": float(sizes.std() / m_bar),
        }
        return {"units": units, "events": events}, truth

    def checks(self, tables, truth, params, seed):
        events, units = tables["events"], tables["units"]
        n_dup = int(events.duplicated(subset=["event_id"]).sum())
        return [
            CheckResult("event_id_unique", n_dup == 0, float(n_dup), "число повторов event_id = 0"),
            self._icc_check(events, units, truth, params),
        ]

    @staticmethod
    def _icc_check(events, units, truth, params):
        """ICC — только по контрольным кластерам (group = A): там y = mu + u_j + e_ij при любых θ, τ.

        Допуск — `icc_tol_se` асимптотических SE Доннера при реализованных m̄_A, k_A (по таблице units);
        при малом k_A SE Доннера консервативна, доля отказов ниже номинала двустороннего правила.
        """
        ctrl = units[units["group"] == "A"]
        sizes_a = ctrl.groupby("cluster_id").size()
        k_a = len(sizes_a)
        if k_a < 2:
            return CheckResult("icc_within_tol", False, None,
                               f"не применимо: контрольных кластеров {k_a} < 2 — ICC по контролю не оценить")
        merged = events.merge(ctrl[["unit_id", "cluster_id"]], on="unit_id", how="inner")
        icc_hat = anova_icc(merged["value"].to_numpy(), merged["cluster_id"].to_numpy())
        tol = params["icc_tol_se"] * donner_se(truth["icc"], float(sizes_a.mean()), k_a)
        return CheckResult("icc_within_tol", abs(icc_hat - truth["icc"]) <= tol, icc_hat,
                           f"|ICC_hat(контроль) − icc| ≤ icc_tol_se · SE_Доннер(icc, m̄_A, k_A) = {tol:.4f}")

PACK = Pack(
    name="_toy",
    tables={"units": UNITS, "events": EVENTS},
    metrics={"value_mean": MetricSpec("value_mean", "у.е.", "среднее value по событиям")},
    scenarios={"clusters": ToyScenario()},
)
