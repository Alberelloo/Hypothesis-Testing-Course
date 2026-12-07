"""Методы анализа сценария П5, переписанные для пака ecom (specs/AI-23.md).

Источник: `П5/data/generate_data.py` (генератор П5 пак не импортирует).
Отличие от П5 — только в том, что константы (ICC, множитель допуска, число в группе B, α, уровень Уилсона)
приходят аргументами из `pack.toml`, а генератор перестановок — аргументом `rng`.
Функции принимают `pd.DataFrame` студента (`assignments`, `orders`) и возвращают результат.
"""
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats


def store_table(df, cluster_col="store_id", group_col="group", value_col="delivery_min", treatment="B"):
    """Одна строка на даркстор (по возрастанию store_id): в группе B ли, число заказов n, сумма s и сумма
    квадратов ss времени доставки. Источник: П5, функция `store_table`."""
    g = df.groupby(cluster_col)
    return pd.DataFrame({
        "is_b": g[group_col].first() == treatment,
        "n": g[value_col].size().astype(float),
        "s": g[value_col].sum(),
        "ss": (df[value_col] ** 2).groupby(df[cluster_col]).sum(),
    })


def anova_icc(df, cluster, value):
    """ANOVA-оценка ICC с m0 для неравных групп (формула лекции 12). Источник: П5, функция `anova_icc`."""
    groups = df.groupby(cluster)[value]
    sizes, means = groups.size(), groups.mean()
    n, k = sizes.sum(), len(sizes)
    grand = df[value].mean()
    msb = (sizes * (means - grand) ** 2).sum() / (k - 1)
    msw = ((df[value] - groups.transform("mean")) ** 2).sum() / (n - k)
    m0 = (n - (sizes ** 2).sum() / n) / (k - 1)
    return (msb - msw) / (msb + (m0 - 1) * msw)


def donner_se(icc, m_bar, k):
    """SE оценки ICC по Доннеру для k равных кластеров размера m̄ (при неравных — приближение).
    Источник: П5, выражение `icc_se` в функции `analyze`."""
    return np.sqrt(2 * (1 - icc) ** 2 * (1 + (m_bar - 1) * icc) ** 2 / (m_bar * (m_bar - 1) * (k - 1)))


def rates_closed_form(n, s, ss, treated):
    """p-значения трёх методов для каждой строки матрицы назначений treated (reps × k), закрытые формулы.

    naive — Welch по заказам; cluster — CR1 (k/(k-1) * (N-1)/(N-2)) и t с k - 1 df;
    agg — t-тест Стьюдента по средним дарксторов. Источник: П5, функция `_rates_closed_form`.
    """
    k = len(n)
    N = n.sum()
    t1, t0 = treated, ~treated
    n1, n0 = (n * t1).sum(axis=1), (n * t0).sum(axis=1)
    s1, s0 = (s * t1).sum(axis=1), (s * t0).sum(axis=1)
    ss1, ss0 = (ss * t1).sum(axis=1), (ss * t0).sum(axis=1)
    y1, y0 = s1 / n1, s0 / n0
    diff = y1 - y0
    # Welch по заказам
    v1 = (ss1 - n1 * y1 ** 2) / (n1 - 1)
    v0 = (ss0 - n0 * y0 ** 2) / (n0 - 1)
    a1, a0 = v1 / n1, v0 / n0
    se_naive = np.sqrt(a1 + a0)
    df_w = (a1 + a0) ** 2 / (a1 ** 2 / (n1 - 1) + a0 ** 2 / (n0 - 1))
    p_naive = 2 * stats.t.sf(np.abs(diff / se_naive), df_w)
    # CR1 по дарксторам
    psi = s - n * np.where(t1, y1[:, None], y0[:, None])
    cr0 = (psi ** 2 * t1).sum(axis=1) / n1 ** 2 + (psi ** 2 * t0).sum(axis=1) / n0 ** 2
    se_cl = np.sqrt(cr0 * k / (k - 1) * (N - 1) / (N - 2))
    p_cluster = 2 * stats.t.sf(np.abs(diff / se_cl), k - 1)
    # t-тест Стьюдента по средним дарксторов
    m = s / n
    k1, k0 = t1.sum(axis=1), t0.sum(axis=1)
    m1, m0 = (m * t1).sum(axis=1) / k1, (m * t0).sum(axis=1) / k0
    q1 = ((m - m1[:, None]) ** 2 * t1).sum(axis=1)
    q0 = ((m - m0[:, None]) ** 2 * t0).sum(axis=1)
    sp = np.sqrt((q1 + q0) / (k - 2) * (1 / k1 + 1 / k0))
    p_agg = 2 * stats.t.sf(np.abs((m1 - m0) / sp), k - 2)
    return p_naive, p_cluster, p_agg, se_naive, se_cl


def placebo(assignments, orders, reps, n_treat, alpha, rng):
    """Доли p < alpha трёх методов на reps перестановках дарксторов n_treat / k − n_treat на тех же данных.

    Доля = (число перестановок с p < alpha) / reps — как в П5; это не перестановочное p-значение, поправка +1
    не применяется. При θ = 0 каждая перестановка — честный A/A; доли условны при реализованных u_j.
    Источник: П5, функция `placebo` (там n_treat = k // 2, rng = default_rng(seed + PLACEBO_SEED_SHIFT)).
    """
    st = store_table(orders.merge(assignments, on="store_id"))
    n, s, ss = st["n"].to_numpy(float), st["s"].to_numpy(float), st["ss"].to_numpy(float)
    k = len(n)
    treated = np.argsort(rng.random((reps, k)), axis=1) < n_treat
    p_naive, p_cluster, p_agg, _, _ = rates_closed_form(n, s, ss, treated)
    return {"naive": float(np.mean(p_naive < alpha)), "cluster": float(np.mean(p_cluster < alpha)),
            "agg": float(np.mean(p_agg < alpha))}


def wilson(p_hat, reps, conf):
    """Интервал Уилсона для доли. Источник: П5, функция `wilson` (там conf = 0.99 по умолчанию)."""
    z = stats.norm.ppf(1 - (1 - conf) / 2)
    centre = (p_hat + z ** 2 / (2 * reps)) / (1 + z ** 2 / reps)
    half = z * np.sqrt(p_hat * (1 - p_hat) / reps + z ** 2 / (4 * reps ** 2)) / (1 + z ** 2 / reps)
    return centre - half, centre + half


def analyze(assignments, orders, icc, tol_se):
    """Результаты на реальном назначении. Источник: П5, функция `analyze` (там icc = ICC, tol_se = 3).

    `icc` — параметр DGP (для дизайн-эффектов и SE Доннера); `icc_hat` — оценка по всем дарксторам, как в П5.
    """
    df = orders.merge(assignments, on="store_id")
    df["B"] = (df["group"] == "B").astype(int)
    a, b = df.loc[df.B == 0, "delivery_min"], df.loc[df.B == 1, "delivery_min"]
    naive = stats.ttest_ind(b, a, equal_var=False)
    se_naive = np.sqrt(a.var() / len(a) + b.var() / len(b))
    fit = smf.ols("delivery_min ~ B", df).fit(cov_type="cluster", cov_kwds={"groups": df["store_id"]},
                                              use_t=True)
    st = store_table(df)
    means = df.groupby("store_id")["delivery_min"].mean()
    agg = stats.ttest_ind(means[st["is_b"]], means[~st["is_b"]])
    sizes = st["n"].to_numpy(float)
    m_bar, cv = sizes.mean(), sizes.std() / sizes.mean()
    k = len(sizes)
    icc_se = donner_se(icc, m_bar, k)
    return {
        "df": df, "st": st, "fit": fit,
        "k": k, "m_mean_realized": m_bar, "cv_realized": cv,
        "de_equal": 1 + (m_bar - 1) * icc, "de_unequal": 1 + ((1 + cv ** 2) * m_bar - 1) * icc,
        "icc_se": icc_se, "icc_tol": tol_se * icc_se, "icc_hat": anova_icc(df, "store_id", "delivery_min"),
        "naive_p": float(naive.pvalue), "se_naive": float(se_naive),
        "cluster_p": float(fit.pvalues["B"]), "se_cluster": float(fit.bse["B"]),
        "cluster_df": float(fit.df_resid_inference), "agg_p": float(agg.pvalue),
    }
