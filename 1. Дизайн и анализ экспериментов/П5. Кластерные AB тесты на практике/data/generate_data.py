"""
Генератор синтетических данных для семинара П5 «Кластерные AB тесты на практике».

Сценарий задан заранее: данные синтетические, а SEED выбран как первое зерно, начиная с 1, на котором
выполняются учебные условия C0–C5 (проверяются assert-ами при запуске). Это фиксация сценария,
а не свойство реальных данных.

Сервис доставки меняет алгоритм назначения курьеров. Курьеры у даркстора общие, поэтому рандомизируют
дарксторы: K = 40, ровно 20 в группе A (старый алгоритм) и 20 в группе B (новый), полная рандомизация.
Метрика — время доставки заказа, мин. Модель:

    y_ij = MU + u_j + THETA * T_j + e_ij,   u_j ~ N(0, sigma_u^2),  e_ij ~ N(0, SIGMA_E^2),
    ICC = sigma_u^2 / (sigma_u^2 + SIGMA_E^2).

Истинный эффект THETA = 0: алгоритм не влияет на время доставки. Размеры дарксторов неравные:
m_j = max(50, round(LogNormal(mu_ln, sigma_ln))), sigma_ln = sqrt(ln(1 + CV^2)),
mu_ln = ln(M_MEAN) - sigma_ln^2 / 2. Время доставки округляется до 0.1 мин.

Файлы слушателя (схема practice-data/1, specs/ENV-37 §A):
    assignments.csv  store_id, group (A|B)
    orders.csv       order_id, store_id, delivery_min
Ключ (известная истина и результаты проверок):
    truth.csv        scope, key, value, kind, unit — длинный формат §D
Манифест данных:
    manifest.json    practice-data/1 (specs/ENV-37 §E): seed, grain, строки и sha256 таблиц

Обозначения в truth.csv: m_mean_realized — средний размер даркстора m̄; cv_realized — коэффициент вариации
размеров std / mean с ddof = 0 (как в лекции 12, где sum(m_j^2) / N = (1 + CV^2) * m̄ точно);
de_equal = 1 + (m̄ - 1) * ICC; de_unequal = 1 + ((1 + CV^2) * m̄ - 1) * ICC;
icc_se = sqrt(2 (1 - ICC)^2 (1 + (m̄ - 1) ICC)^2 / (m̄ (m̄ - 1) (k - 1))) (Donner, равные группы размера m̄);
icc_tol = 3 * icc_se; naive_p — Welch по заказам; cluster_p — OLS с кластерной SE (CR1, t с k - 1 df);
agg_p — t-тест Стьюдента по средним дарксторов; placebo_* — доли p < ALPHA на placebo_reps перестановках
дарксторов 20/20 на тех же данных (генератор перестановок — default_rng(placebo_seed)).

Запуск: python generate_data.py [--out DIR] [--reps N]   (по умолчанию — папка скрипта, N = 1000)
"""

import argparse
import io
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

_ROOT = Path(__file__).resolve().parents[3]
if str(_ROOT / "env") not in sys.path:
    sys.path.insert(0, str(_ROOT / "env"))
import schema  # noqa: E402  (env/schema.py: манифест practice-data/1, specs/ENV-37 §E)
import schema_convert  # noqa: E402  (единый словарь kind/unit ключа истины)

SEED = 4                      # первое зерно с 1, на котором выполняются C0–C5 (см. docstring)
K = 40                        # дарксторов, по 20 в группе
M_MEAN = 500                  # средний размер даркстора, заказов
CV_SIZES = 0.6                # коэффициент вариации размеров (в генераторе)
M_MIN = 50
MU = 40.0                     # среднее время доставки, мин
SIGMA_E = 8.0                 # разброс заказов внутри даркстора, мин
ICC = 0.05
SIGMA_U = SIGMA_E * np.sqrt(ICC / (1 - ICC))
THETA = 0.0                   # истинный эффект, мин
ALPHA = 0.05
PLACEBO_REPS = 1000
PLACEBO_SEED_SHIFT = 10_000   # placebo_seed = seed + PLACEBO_SEED_SHIFT: поток, независимый от данных

TRUTH_KEYS = ["seed", "k", "m_mean_realized", "cv_realized", "icc", "sigma_e", "sigma_u", "theta",
              "de_equal", "de_unequal", "icc_se", "icc_tol", "naive_p", "cluster_p", "agg_p",
              "placebo_reps", "placebo_seed", "placebo_naive_rate", "placebo_cluster_rate", "placebo_agg_rate"]


def generate(seed=SEED):
    """Возвращает (assignments, orders) — таблицы слушателя."""
    rng = np.random.default_rng(seed)
    sigma_ln = np.sqrt(np.log(1 + CV_SIZES ** 2))
    mu_ln = np.log(M_MEAN) - sigma_ln ** 2 / 2
    sizes = np.maximum(M_MIN, np.round(rng.lognormal(mu_ln, sigma_ln, K))).astype(int)
    u = rng.normal(0.0, SIGMA_U, K)
    is_b = rng.permutation(np.arange(K) < K // 2)
    store_id = np.array([f"DS{j + 1:02d}" for j in range(K)])

    store_of_order = np.repeat(np.arange(K), sizes)
    e = rng.normal(0.0, SIGMA_E, sizes.sum())
    y = MU + u[store_of_order] + THETA * is_b[store_of_order] + e
    orders = pd.DataFrame({
        "order_id": np.arange(1, sizes.sum() + 1),
        "store_id": store_id[store_of_order],
        "delivery_min": np.round(y, 1),
    })
    assignments = pd.DataFrame({"store_id": store_id, "group": np.where(is_b, "B", "A")})
    return assignments, orders


# ---------------------------------------------------------------- методы анализа (как в эталоне ноутбука)
def store_table(df, cluster_col="store_id", group_col="group", value_col="delivery_min", treatment="B"):
    """Одна строка на даркстор (по возрастанию store_id): в группе B ли, число заказов n, сумма s и сумма
    квадратов ss времени доставки. Тот же код, что в ноутбуке (блок 4)."""
    g = df.groupby(cluster_col)
    return pd.DataFrame({
        "is_b": g[group_col].first() == treatment,
        "n": g[value_col].size().astype(float),
        "s": g[value_col].sum(),
        "ss": (df[value_col] ** 2).groupby(df[cluster_col]).sum(),
    })


def anova_icc(df, cluster, value):
    """ANOVA-оценка ICC с m0 для неравных групп (формула лекции 12)."""
    groups = df.groupby(cluster)[value]
    sizes, means = groups.size(), groups.mean()
    n, k = sizes.sum(), len(sizes)
    grand = df[value].mean()
    msb = (sizes * (means - grand) ** 2).sum() / (k - 1)
    msw = ((df[value] - groups.transform("mean")) ** 2).sum() / (n - k)
    m0 = (n - (sizes ** 2).sum() / n) / (k - 1)
    return (msb - msw) / (msb + (m0 - 1) * msw)


def _rates_closed_form(n, s, ss, treated):
    """p-значения трёх методов для каждой строки матрицы назначений treated (reps × k), закрытые формулы.

    naive — Welch по заказам; cluster — CR1 (k/(k-1) * (N-1)/(N-2)) и t с k - 1 df;
    agg — t-тест Стьюдента по средним дарксторов.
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


def placebo(assignments, orders, reps=PLACEBO_REPS, seed=SEED):
    """Доли p < ALPHA трёх методов на reps перестановках дарксторов 20/20 на тех же данных.

    При THETA = 0 каждая перестановка — честный A/A. Доли условны при реализованных u_j.
    """
    st = store_table(orders.merge(assignments, on="store_id"))
    n, s, ss = st["n"].to_numpy(float), st["s"].to_numpy(float), st["ss"].to_numpy(float)
    k = len(n)
    rng = np.random.default_rng(seed + PLACEBO_SEED_SHIFT)
    treated = np.argsort(rng.random((reps, k)), axis=1) < k // 2
    p_naive, p_cluster, p_agg, _, _ = _rates_closed_form(n, s, ss, treated)
    return {"naive": float(np.mean(p_naive < ALPHA)), "cluster": float(np.mean(p_cluster < ALPHA)),
            "agg": float(np.mean(p_agg < ALPHA))}


def wilson(p_hat, reps, conf=0.99):
    """Интервал Уилсона для доли."""
    z = stats.norm.ppf(1 - (1 - conf) / 2)
    centre = (p_hat + z ** 2 / (2 * reps)) / (1 + z ** 2 / reps)
    half = z * np.sqrt(p_hat * (1 - p_hat) / reps + z ** 2 / (4 * reps ** 2)) / (1 + z ** 2 / reps)
    return centre - half, centre + half


def analyze(assignments, orders):
    """Результаты на реальном назначении и учебные константы для truth.csv."""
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
    icc_se = np.sqrt(2 * (1 - ICC) ** 2 * (1 + (m_bar - 1) * ICC) ** 2 / (m_bar * (m_bar - 1) * (k - 1)))
    return {
        "df": df, "st": st, "fit": fit,
        "k": k, "m_mean_realized": m_bar, "cv_realized": cv,
        "de_equal": 1 + (m_bar - 1) * ICC, "de_unequal": 1 + ((1 + cv ** 2) * m_bar - 1) * ICC,
        "icc_se": icc_se, "icc_tol": 3 * icc_se, "icc_hat": anova_icc(df, "store_id", "delivery_min"),
        "naive_p": float(naive.pvalue), "se_naive": float(se_naive),
        "cluster_p": float(fit.pvalues["B"]), "se_cluster": float(fit.bse["B"]),
        "cluster_df": float(fit.df_resid_inference), "agg_p": float(agg.pvalue),
    }


def check_scenario(assignments, orders, reps=PLACEBO_REPS, seed=SEED):
    """C0–C5 на данных зерна seed. Возвращает словарь truth (ключи TRUTH_KEYS) и сводку проверок."""
    # C0: данные корректны
    assert orders["delivery_min"].min() > 0, "C0: неположительное время доставки"
    assert (assignments["group"].value_counts() == K // 2).all() and len(assignments) == K, "C0: не 20/20"
    assert orders["order_id"].is_unique, "C0: order_id не уникален"
    r = analyze(assignments, orders)
    # C1: наивный Welch по заказам — ложная значимость
    assert r["naive_p"] < 0.01, f"C1: naive_p={r['naive_p']}"
    # C2: кластерный вывод — значимости нет
    assert r["cluster_df"] == K - 1, f"C2: df={r['cluster_df']}"
    assert r["cluster_p"] > 0.20 and r["agg_p"] > 0.20, f"C2: cluster_p={r['cluster_p']}, agg_p={r['agg_p']}"
    # C3: ANOVA-оценка ICC в пределах 3·SE
    assert abs(r["icc_hat"] - ICC) <= r["icc_tol"], f"C3: icc_hat={r['icc_hat']}, tol={r['icc_tol']}"
    # C4: эмпирический DE согласуется с de_unequal
    de_emp = (r["se_cluster"] / r["se_naive"]) ** 2
    lo, hi = stats.chi2.ppf([0.005, 0.995], K - 2) / (K - 2)
    assert lo * r["de_unequal"] <= de_emp <= hi * r["de_unequal"], f"C4: de_emp={de_emp}"
    # закрытые формулы placebo совпадают со statsmodels и scipy на реальном назначении
    st = r["st"]
    n, s, ss = st["n"].to_numpy(float), st["s"].to_numpy(float), st["ss"].to_numpy(float)
    real = st["is_b"].to_numpy()[None, :]
    p_n, p_c, p_a, se_n, se_c = _rates_closed_form(n, s, ss, real)
    for got, ref in [(p_n[0], r["naive_p"]), (p_c[0], r["cluster_p"]), (p_a[0], r["agg_p"]),
                     (se_n[0], r["se_naive"]), (se_c[0], r["se_cluster"])]:
        assert np.isclose(got, ref, rtol=1e-8, atol=0), f"закрытая формула {got} != {ref}"
    # C5: доли p < ALPHA на многих перестановках
    rates = placebo(assignments, orders, reps=reps, seed=seed)
    mcse = np.sqrt(ALPHA * (1 - ALPHA) / reps)
    band = (max(0.025, ALPHA - (0.02 + 2 * mcse)), min(0.085, ALPHA + (0.02 + 2 * mcse)))  # и не шире [0.025; 0.085]
    assert rates["naive"] >= 0.40 and wilson(rates["naive"], reps)[0] > 0.20, f"C5: naive={rates['naive']}"
    for name in ("cluster", "agg"):
        assert band[0] <= rates[name] <= band[1], f"C5: {name}={rates[name]}, полоса {band}"
    truth = {
        "seed": seed, "k": r["k"], "m_mean_realized": r["m_mean_realized"], "cv_realized": r["cv_realized"],
        "icc": ICC, "sigma_e": SIGMA_E, "sigma_u": SIGMA_U, "theta": THETA,
        "de_equal": r["de_equal"], "de_unequal": r["de_unequal"], "icc_se": r["icc_se"], "icc_tol": r["icc_tol"],
        "naive_p": r["naive_p"], "cluster_p": r["cluster_p"], "agg_p": r["agg_p"],
        "placebo_reps": reps, "placebo_seed": seed + PLACEBO_SEED_SHIFT,
        "placebo_naive_rate": rates["naive"], "placebo_cluster_rate": rates["cluster"],
        "placebo_agg_rate": rates["agg"],
    }
    summary = {"icc_hat": r["icc_hat"], "de_emp": de_emp, "se_naive": r["se_naive"],
               "se_cluster": r["se_cluster"], **{f"rate_{k}": v for k, v in rates.items()}}
    return truth, summary


def write_csv(frame, path):
    """CSV схемы §E: UTF-8 без BOM, `\\n`, без индекса (pandas на Windows иначе пишет CRLF)."""
    buf = io.StringIO()
    frame.to_csv(buf, index=False, lineterminator="\n")
    Path(path).write_text(buf.getvalue(), encoding="utf-8", newline="")


def write_truth(truth, path):
    """truth.csv в длинном формате §D: scope,key,value,kind,unit; числа с полной точностью repr."""
    meta = schema_convert.TRUTH_META["П5"]
    rows = [("global", key, repr(float(truth[key])) if isinstance(truth[key], float) else str(truth[key]),
             *meta[key]) for key in TRUTH_KEYS]
    write_csv(pd.DataFrame(rows, columns=list(schema_convert.TRUTH_COLUMNS)), path)


GRAIN = {"assignments.csv": "assign_cluster", "orders.csv": "obs_cluster", "truth.csv": "truth"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("--out", default=str(Path(__file__).resolve().parent))
    parser.add_argument("--reps", type=int, default=PLACEBO_REPS)
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    assignments, orders = generate(SEED)
    write_csv(assignments, out / "assignments.csv")
    write_csv(orders, out / "orders.csv")
    truth, summary = check_scenario(assignments, orders, reps=args.reps, seed=SEED)
    write_truth(truth, out / "truth.csv")
    manifest = schema.manifest_for_dir(out, "П5", GRAIN, SEED, truth_file="truth.csv",
                                       metric={"orders.csv": "delivery_min"})
    schema.save_manifest(manifest, out)
    print(f"assignments: {len(assignments)}, orders: {len(orders)}")
    print("C0–C5 выполнены:", {k: round(float(v), 4) for k, v in {**truth, **summary}.items()})
