"""Сценарий `p5_clusters` пака ecom: механизмы семинара П5 через примитивы ядра (specs/AI-23.md).

M1 неравные размеры дарксторов, M2 случайный эффект через ICC, M3 полная рандомизация n_treat / k − n_treat,
M4 аддитивный эффект θ (+ гетерогенность τ), M5 время доставки с округлением, M6 пред-период (DL-10, выключен
по умолчанию), M7 плацебо-перестановки. Числа (пороги, уровни, параметры) — только из `pack.toml`.
"""
import numpy as np
import pandas as pd
from scipy import stats

from ...checks import CheckResult
from ...primitives import (balanced_assignment, cluster_effects, cluster_sizes, cluster_treatment_effects,
                           icc_to_sigma_u, normal_outcomes, pre_period_outcomes, unit_ids)
from ...seeds import offset_stream, stream
from . import methods

STORE_PREFIX, STORE_WIDTH = "DS", 2


def validate(p):
    """Границы домена, которые нельзя выразить замкнутым интервалом `domain` в pack.toml."""
    if not 2 <= p["n_treat"] <= p["k"] - 2:
        raise ValueError(f"n_treat = {p['n_treat']} вне [2; k − 2], k = {p['k']}")
    if not p["cv_sizes"] > 0:
        raise ValueError(f"cv_sizes = {p['cv_sizes']} должно быть > 0")
    if not p["m_min"] <= p["m_mean"]:
        raise ValueError(f"m_min = {p['m_min']} > m_mean = {p['m_mean']}")
    if not p["sigma_e"] > 0:
        raise ValueError(f"sigma_e = {p['sigma_e']} должно быть > 0")
    if not 0 <= p["icc"] < 1:
        raise ValueError(f"icc = {p['icc']} вне [0; 1)")
    if not 0 < p["alpha"] < 1:
        raise ValueError(f"alpha = {p['alpha']} вне (0; 1)")


def _orders_frame(cluster_index, y, store_id):
    return pd.DataFrame({
        "order_id": np.arange(1, len(y) + 1),
        "store_id": store_id[cluster_index],
        "delivery_min": y,
    })


def pre_corr(orders, orders_pre, assignments):
    """r — корреляция Пирсона по дарксторам между средним orders_pre и средним orders, центрированным по группе
    (вычитается среднее средних своей группы — убирает θ). Дарксторы — по возрастанию store_id."""
    post = orders.groupby("store_id")["delivery_min"].mean()
    pre = orders_pre.groupby("store_id")["delivery_min"].mean().reindex(post.index)
    group = assignments.set_index("store_id")["group"].reindex(post.index)
    centered = post - post.groupby(group).transform("mean")
    return float(np.corrcoef(pre.to_numpy(float), centered.to_numpy(float))[0, 1])


def pre_corr_expected(sigma_u, sigma_e, sizes):
    """ρ = σ_u² / (σ_u² + σ_e²·mean_j(1/m_j)) — корреляция смеси по реализованным размерам (DL-10)."""
    sizes = np.asarray(sizes, dtype=float)
    return float(sigma_u ** 2 / (sigma_u ** 2 + sigma_e ** 2 * np.mean(1 / sizes)))


def icc_c3(assignments, orders, p, tol_se, r):
    """ICC для C3 и истины (решение формана 2, specs/AI-23.md): часть данных без воздействия.

    При θ = 0 и τ = 0 воздействия нет ни у одного даркстора — оценка и допуск по всем k дарксторам, ровно как в П5
    (значения из `r = methods.analyze`). Иначе — только по контрольным (group = A), где y = μ + u_j + e при любых
    θ, τ; SE Доннера — при реализованных m̄_A, k_A (ANOVA-оценка при малом k смещена вниз — см. README пака).
    """
    if p["theta"] == 0 and p["tau"] == 0:
        return {"scope": "все дарксторы", "k_used": int(r["k"]), "icc_hat": float(r["icc_hat"]),
                "icc_se": float(r["icc_se"]), "icc_tol": float(r["icc_tol"])}
    ctrl_ids = assignments.loc[assignments["group"] == "A", "store_id"]
    ctrl = orders[orders["store_id"].isin(ctrl_ids)]
    sizes_a = ctrl.groupby("store_id").size()
    k_a = len(sizes_a)
    if k_a < 2:
        return {"scope": "контроль", "k_used": k_a, "icc_hat": None, "icc_se": None, "icc_tol": None}
    se = float(methods.donner_se(p["icc"], float(sizes_a.mean()), k_a))
    return {"scope": "контроль", "k_used": k_a, "icc_hat": float(methods.anova_icc(ctrl, "store_id", "delivery_min")),
            "icc_se": se, "icc_tol": float(tol_se * se)}


class P5Clusters:
    name = "p5_clusters"
    allowed_breakages = []  # только механизмы П5 (ENG-3 для П5 — «поломка» в методе, ADR 0031 D1)

    def __init__(self, params, thresholds, tables, tables_pre):
        self.params = params
        self.thresholds = dict(thresholds)
        self.tables = list(tables)
        self._tables_pre = list(tables_pre)

    def tables_for(self, params):
        """Таблицы студента при данных параметрах: `orders_pre` — только при `pre_period = true` (DL-10)."""
        return self.tables + (self._tables_pre if params["pre_period"] else [])

    def generate(self, seed, params, breakages):
        p = params
        validate(p)
        k = p["k"]
        sizes = cluster_sizes(stream(seed, "sizes"), k, p["m_mean"], p["cv_sizes"], p["m_min"])  # M1
        sigma_u = icc_to_sigma_u(p["icc"], p["sigma_e"])
        u = cluster_effects(stream(seed, "u"), k, sigma_u)  # M2
        is_b = balanced_assignment(stream(seed, "assign"), k, p["n_treat"])  # M3
        theta_j = cluster_treatment_effects(stream(seed, "tau"), k, p["theta"], p["tau"])  # M4
        cidx, y = normal_outcomes(stream(seed, "orders"), sizes, p["mu"], u, theta_j, is_b,
                                  p["sigma_e"], p["decimals"])  # M5
        store_id = unit_ids(STORE_PREFIX, k, STORE_WIDTH)
        assignments = pd.DataFrame({"store_id": store_id, "group": np.where(is_b, "B", "A")})
        orders = _orders_frame(cidx, y, store_id)
        tables = {"assignments": assignments, "orders": orders}

        r = methods.analyze(assignments, orders, p["icc"], self.thresholds["c3_tol_se"])
        c3 = icc_c3(assignments, orders, p, self.thresholds["c3_tol_se"], r)
        rates = methods.placebo(assignments, orders, p["placebo_reps"], p["n_treat"], p["alpha"],
                                offset_stream(seed, p["placebo_seed_offset"]))  # M7
        truth = {
            "k": int(k), "m_mean_realized": float(r["m_mean_realized"]), "cv_realized": float(r["cv_realized"]),
            "icc": float(p["icc"]), "sigma_e": float(p["sigma_e"]), "sigma_u": sigma_u,
            "theta": float(p["theta"]), "tau": float(p["tau"]),
            "theta_cluster_avg": float(theta_j.mean()),
            "theta_unit_avg": float((sizes * theta_j).sum() / sizes.sum()),
            "de_equal": float(r["de_equal"]), "de_unequal": float(r["de_unequal"]),
            "icc_se": c3["icc_se"], "icc_tol": c3["icc_tol"], "icc_hat": c3["icc_hat"],
            "naive_p": r["naive_p"], "se_naive": r["se_naive"], "cluster_p": r["cluster_p"],
            "se_cluster": r["se_cluster"], "cluster_df": r["cluster_df"], "agg_p": r["agg_p"],
            "de_emp": float((r["se_cluster"] / r["se_naive"]) ** 2),
            "placebo_reps": int(p["placebo_reps"]), "placebo_naive_rate": rates["naive"],
            "placebo_cluster_rate": rates["cluster"], "placebo_agg_rate": rates["agg"],
        }
        if p["pre_period"]:  # M6: свой поток "pre"; при false не создаётся и не тратится (DL-10)
            pidx, y_pre = pre_period_outcomes(stream(seed, "pre"), sizes, p["mu"], u, p["sigma_e"], p["decimals"])
            tables["orders_pre"] = _orders_frame(pidx, y_pre, store_id)
            truth["pre_corr_expected"] = pre_corr_expected(sigma_u, p["sigma_e"], sizes)
            truth["pre_corr_hat"] = pre_corr(orders, tables["orders_pre"], assignments)
        return tables, truth

    def checks(self, tables, truth, params, seed):
        """C0, C1, C2, C3, C4, closed_form, C5 — в порядке и с порогами `check_scenario` П5; PRE — после C5,
        только при `pre_period = true` (DL-10). Всё пересчитывается по таблицам; из `truth` — только σ_u, σ_e."""
        p, th = params, self.thresholds
        assignments, orders = tables["assignments"], tables["orders"]
        k, n_treat, alpha = p["k"], p["n_treat"], p["alpha"]
        out = []

        # C0: данные корректны
        counts = assignments["group"].value_counts()
        c0 = (bool(orders["delivery_min"].min() > 0) and len(assignments) == k
              and int(counts.get("B", 0)) == n_treat and int(counts.get("A", 0)) == k - n_treat
              and len(counts) == 2 and bool(orders["order_id"].is_unique))
        out.append(CheckResult("C0", c0, float(orders["delivery_min"].min()),
                               "min delivery_min > 0; дарксторов k, в B — n_treat, в A — k − n_treat; "
                               "order_id уникален"))

        r = methods.analyze(assignments, orders, p["icc"], th["c3_tol_se"])
        # C1: наивный Welch по заказам — ложная значимость
        out.append(CheckResult("C1", r["naive_p"] < th["c1_naive_p_max"], r["naive_p"],
                               f"naive_p < {th['c1_naive_p_max']}"))
        # C2: кластерный вывод — значимости нет
        c2 = (r["cluster_df"] == k - 1 and r["cluster_p"] > th["c2_p_min"] and r["agg_p"] > th["c2_p_min"])
        out.append(CheckResult("C2", c2, r["cluster_p"],
                               f"cluster_df = k − 1; cluster_p > {th['c2_p_min']} и agg_p > {th['c2_p_min']}"))
        out.append(self._icc_check(assignments, orders, p, th, r))
        # C4: эмпирический DE согласуется с de_unequal
        de_emp = (r["se_cluster"] / r["se_naive"]) ** 2
        lo, hi = stats.chi2.ppf(th["c4_quantiles"], k - 2) / (k - 2)
        out.append(CheckResult("C4", bool(lo * r["de_unequal"] <= de_emp <= hi * r["de_unequal"]), float(de_emp),
                               f"de_emp ∈ [{lo:.4f}; {hi:.4f}] · de_unequal (квантили χ²_(k−2)/(k−2))"))
        # закрытые формулы плацебо совпадают со statsmodels и scipy на реальном назначении
        st = r["st"]
        n, s, ss = st["n"].to_numpy(float), st["s"].to_numpy(float), st["ss"].to_numpy(float)
        p_n, p_c, p_a, se_n, se_c = methods.rates_closed_form(n, s, ss, st["is_b"].to_numpy()[None, :])
        pairs = [(p_n[0], r["naive_p"]), (p_c[0], r["cluster_p"]), (p_a[0], r["agg_p"]),
                 (se_n[0], r["se_naive"]), (se_c[0], r["se_cluster"])]
        rtol = th["closed_form_rtol"]
        worst = max(abs(got - ref) - rtol * abs(ref) for got, ref in pairs)  # ≤ 0 ⇔ все пары в допуске
        cf = all(np.isclose(got, ref, rtol=rtol, atol=0) for got, ref in pairs)
        out.append(CheckResult("closed_form", bool(cf), float(worst),
                               f"max(|закрытая − statsmodels/scipy| − rtol·|ref|) ≤ 0, rtol = {rtol}"))
        # C5: доли p < alpha на перестановках
        reps = p["placebo_reps"]
        rates = methods.placebo(assignments, orders, reps, n_treat, alpha,
                                offset_stream(seed, p["placebo_seed_offset"]))
        mcse = np.sqrt(alpha * (1 - alpha) / reps)
        half = th["c5_band_slack"] + th["c5_band_mcse_mult"] * mcse
        band = (max(th["c5_band_floor"], alpha - half), min(th["c5_band_ceil"], alpha + half))
        naive_lo = methods.wilson(rates["naive"], reps, th["c5_naive_wilson_conf"])[0]
        c5 = (rates["naive"] >= th["c5_naive_min"] and naive_lo > th["c5_naive_wilson_lo_min"]
              and all(band[0] <= rates[m] <= band[1] for m in ("cluster", "agg")))
        out.append(CheckResult("C5", bool(c5), rates["cluster"],
                               f"naive ≥ {th['c5_naive_min']} и Уилсон_lo > {th['c5_naive_wilson_lo_min']}; "
                               f"cluster, agg ∈ [{band[0]:.4f}; {band[1]:.4f}]"))
        if p["pre_period"]:
            out.append(self._pre_check(tables, truth, th, k))
        return out

    @staticmethod
    def _icc_check(assignments, orders, p, th, r):
        """C3: ANOVA-оценка ICC в пределах c3_tol_se · SE Доннера (решения формана 1 и 2, specs/AI-23.md)."""
        c3 = icc_c3(assignments, orders, p, th["c3_tol_se"], r)
        if c3["icc_hat"] is None:
            return CheckResult("C3", False, None,
                               f"не применимо: контрольных дарксторов {c3['k_used']} < 2 — ICC по контролю не оценить")
        return CheckResult("C3", abs(c3["icc_hat"] - p["icc"]) <= c3["icc_tol"], c3["icc_hat"],
                           f"|ICC_hat({c3['scope']}) − icc| ≤ c3_tol_se · SE_Доннер(icc, m̄, k) = {c3['icc_tol']:.4f}, "
                           f"k = {c3['k_used']}")

    @staticmethod
    def _pre_check(tables, truth, th, k):
        """PRE (DL-10): |atanh(r) − atanh(ρ)| ≤ pre_corr_tol_se / sqrt(k − 4)."""
        orders = tables["orders"]
        r = pre_corr(orders, tables["orders_pre"], tables["assignments"])
        rho = pre_corr_expected(truth["sigma_u"], truth["sigma_e"], orders.groupby("store_id").size())
        tol = th["pre_corr_tol_se"] / np.sqrt(k - 4)
        ok = bool(abs(np.arctanh(r) - np.arctanh(rho)) <= tol)
        return CheckResult("PRE", ok, r, f"|atanh(r) − atanh(ρ = {rho:.4f})| ≤ pre_corr_tol_se / sqrt(k − 4)")
