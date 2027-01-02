"""Эталон шага A1 «Проверки перед оценками: ICC метрик, уровень теста на перестановках кластеров» — каркас p6-cluster,
тип validate.

Входы: очищенный журнал и таблица «пользователь × группа» шага L1, план (уровень значимости, число перестановок и сид
перестановок из data/plan.json), инструменты каркаса (icc_anova, design_effect, mcse_proportion).
Артефакт: таблица «метрика → ICC → дизайн-эффект», план перестановок с MCSE, таблица уровня четырёх методов
(доля p < α, MCSE, вердикт), таблица проверок шага.
Части `# %%` — ячейки teacher-ноутбука; проверки — check/A1.py (исполняются на сборке).
"""
import numpy as np
from scipy.stats import norm

# Допуск «держит уровень»: доля ложных срабатываний в пределах LEVEL_TOL_MCSE стандартных ошибок Монте-Карло от α.
# Три MCSE — порог, при котором корректный метод ошибается реже трёх раз на тысячу сидов; «выше уровня» — больше.
LEVEL_TOL_MCSE = 3

# %% ICC — свойство метрики: копия конверсии пользователя и страницы

NUMBERS = (
    "icc_copy", "icc_pages", "de_copy", "de_pages",
    "mcse_at_alpha", "p_min",
    "hits_naive_copy", "hits_agg_user", "hits_cr1", "hits_naive_natural",
    "fpr_naive_copy", "mcse_naive_copy", "fpr_agg_user", "mcse_agg_user", "fpr_cr1", "mcse_cr1",
    "fpr_naive_natural", "mcse_naive_natural", "naive_inflation_pp", "level_tol_mcse",
    "level_verdict_naive", "level_verdict_agg", "level_verdict_cr1", "level_verdict_natural", "a1_verdict",
)

alpha = float(plan["alpha"])
sess = events.merge(users[["user_id", "order", "sessions"]], on="user_id", suffixes=("", "_user"))
assert len(sess) == rows_clean, "A1: журнал не сходится с таблицей кластеров"
cluster_ids = sess["user_id"].tolist()

# «Копия конверсии»: заказ пользователя приписан каждой его сессии — так получается, если заказы прицепить к сессиям
# по user_id. Внутри кластера значения неразличимы, ICC равен единице — наблюдения не добавляют информации о пользователе.
icc_copy = publish_p6("icc_copy", icc_anova(sess["order_user"].tolist(), cluster_ids), "f3")
# Страницы за сессию — свойство сессии, а не пользователя: ICC около нуля. Для естественной метрики «сессия с
# заказом» ANOVA-оценка не информативна (семь из десяти кластеров — одиночные сессии, заказ не более одного на
# пользователя), её свойство проверяется перестановками ниже.
icc_pages = publish_p6("icc_pages", icc_anova(sess["pages"].tolist(), cluster_ids), "f3")
de_copy = publish_p6("de_copy", design_effect(icc_copy, m_bar, cluster_cv), "f3")
de_pages = publish_p6("de_pages", design_effect(icc_pages, m_bar, cluster_cv), "f3")

# %% Уровень четырёх методов на перестановках кластеров

# План перестановок — до сравнения: число повторов даёт MCSE доли при p = α; минимальное p-value перестановочного теста.
# Число повторов и сид перестановок — поля плана, опубликованы в реестр шагом L1.
mcse_at_alpha = publish_p6("mcse_at_alpha", mcse_proportion(alpha, perm_repeats), "f4")
p_min = publish_p6("p_min", 1.0 / (perm_repeats + 1.0), "f4")
level_tol_mcse = publish_p6("level_tol_mcse", LEVEL_TOL_MCSE, "int", "condition")

# Исходы фиксированы; метка группы рисуется заново на уровне кластера — пользователя. Число кластеров в группе B
# равно наблюдённому (полная рандомизация n_b из G). Для каждой перестановки — четыре p-value: наивный тест по сессиям
# на копии, агрегация к пользователю, CR1 на копии, наивный тест по естественной сессионной метрике.
k = users["sessions"].to_numpy(dtype=np.int64)
y = users["order"].to_numpy(dtype=np.int64)
is_b_arr = users["group"].to_numpy() == "B"
ky, k2y, k2 = k * y, k * k * y, k * k
k_total, y_total, ky_total, k2y_total, k2_total = (int(a.sum()) for a in (k, y, ky, k2y, k2))
g_clusters = int(len(k))
n_b_clusters = int(is_b_arr.sum())
n_a_clusters = g_clusters - n_b_clusters
rng = np.random.default_rng(perm_seed)
hits = {"naive_copy": 0, "agg_user": 0, "cr1": 0, "naive_natural": 0}
BATCH = 50
for start in range(0, perm_repeats, BATCH):
    b = min(BATCH, perm_repeats - start)
    idx = np.argsort(rng.random((b, g_clusters)), axis=1)[:, :n_b_clusters]
    lab = np.zeros((b, g_clusters), dtype=np.int64)
    lab[np.arange(b)[:, None], idx] = 1
    kb, yb, kyb, k2yb, k2b = lab @ k, lab @ y, lab @ ky, lab @ k2y, lab @ k2
    ka, ya, kya, k2ya, k2a = k_total - kb, y_total - yb, ky_total - kyb, k2y_total - k2yb, k2_total - k2b
    # 1. наивный тест по сессиям на копии: доли — отношения сумм, SE — как у независимых сессий
    p_b, p_a = kyb / kb, kya / ka
    pooled = (kyb + kya) / (kb + ka)
    se_naive = np.sqrt(pooled * (1.0 - pooled) * (1.0 / kb + 1.0 / ka))
    hits["naive_copy"] += int((2.0 * norm.sf(np.abs((p_b - p_a) / se_naive)) < alpha).sum())
    # 2. агрегация к кластеру: доля пользователей с заказом, обычный z-тест двух долей
    q_b, q_a = yb / n_b_clusters, ya / n_a_clusters
    pooled_u = (yb + ya) / g_clusters
    se_user = np.sqrt(pooled_u * (1.0 - pooled_u) * (1.0 / n_b_clusters + 1.0 / n_a_clusters))
    hits["agg_user"] += int((2.0 * norm.sf(np.abs((q_b - q_a) / se_user)) < alpha).sum())
    # 3. CR1 на копии: остатки кластеров e_i = k_i y_i − k_i·p̂_g, сумма квадратов — по кластерам группы
    s_b = k2yb - 2.0 * p_b * kyb + p_b ** 2 * k2b
    s_a = k2ya - 2.0 * p_a * kya + p_a ** 2 * k2a
    var_cr1 = (s_a / ka ** 2 + s_b / kb ** 2) * g_clusters / (g_clusters - 1.0) * (k_total - 1.0) / (k_total - 2.0)
    hits["cr1"] += int((2.0 * norm.sf(np.abs((p_b - p_a) / np.sqrt(var_cr1))) < alpha).sum())
    # 4. наивный тест по естественной сессионной метрике: заказ ровно в одной сессии, знаменатель — сессии
    r_b, r_a = yb / kb, ya / ka
    pooled_s = (yb + ya) / (kb + ka)
    se_s = np.sqrt(pooled_s * (1.0 - pooled_s) * (1.0 / kb + 1.0 / ka))
    hits["naive_natural"] += int((2.0 * norm.sf(np.abs((r_b - r_a) / se_s)) < alpha).sum())

hits_naive_copy = publish_p6("hits_naive_copy", hits["naive_copy"], "int")
hits_agg_user = publish_p6("hits_agg_user", hits["agg_user"], "int")
hits_cr1 = publish_p6("hits_cr1", hits["cr1"], "int")
hits_naive_natural = publish_p6("hits_naive_natural", hits["naive_natural"], "int")
fpr_naive_copy = publish_p6("fpr_naive_copy", hits["naive_copy"] / perm_repeats, "f3")
mcse_naive_copy = publish_p6("mcse_naive_copy", mcse_proportion(fpr_naive_copy, perm_repeats), "f4")
fpr_agg_user = publish_p6("fpr_agg_user", hits["agg_user"] / perm_repeats, "f3")
mcse_agg_user = publish_p6("mcse_agg_user", mcse_proportion(fpr_agg_user, perm_repeats), "f4")
fpr_cr1 = publish_p6("fpr_cr1", hits["cr1"] / perm_repeats, "f3")
mcse_cr1 = publish_p6("mcse_cr1", mcse_proportion(fpr_cr1, perm_repeats), "f4")
fpr_naive_natural = publish_p6("fpr_naive_natural", hits["naive_natural"] / perm_repeats, "f3")
mcse_naive_natural = publish_p6("mcse_naive_natural", mcse_proportion(fpr_naive_natural, perm_repeats), "f4")
naive_inflation_pp = publish_p6("naive_inflation_pp", (fpr_naive_copy - alpha), "pp2")


def level_verdict(rate, mcse):
    if rate > alpha + LEVEL_TOL_MCSE * mcse:
        return "выше уровня"
    if rate < alpha - LEVEL_TOL_MCSE * mcse:
        return "ниже уровня (консервативен)"
    return "держит уровень"


level_verdict_naive = publish_p6("level_verdict_naive", level_verdict(fpr_naive_copy, mcse_naive_copy), "str")
level_verdict_agg = publish_p6("level_verdict_agg", level_verdict(fpr_agg_user, mcse_agg_user), "str")
level_verdict_cr1 = publish_p6("level_verdict_cr1", level_verdict(fpr_cr1, mcse_cr1), "str")
level_verdict_natural = publish_p6("level_verdict_natural", level_verdict(fpr_naive_natural, mcse_naive_natural), "str")

# %% Таблица проверок шага и вывод

icc_table = pd.DataFrame([
    {"метрика на строке журнала": "копия конверсии пользователя (заказ приписан каждой его сессии)", "ICC": format_number_p6(icc_copy, "f3"),
     "дизайн-эффект": format_number_p6(de_copy, "f3"), "что признаёт тест по строкам": "каждую сессию — как отдельного пользователя"},
    {"метрика на строке журнала": "страницы за сессию", "ICC": format_number_p6(icc_pages, "f3"),
     "дизайн-эффект": format_number_p6(de_pages, "f3"), "что признаёт тест по строкам": "сессии независимыми — свойство сессии"},
])
level_table = pd.DataFrame([
    {"метод": "наивный z по сессиям, копия конверсии", "доля p < α": format_number_p6(fpr_naive_copy, "pct1"), "MCSE": format_number_p6(mcse_naive_copy, "f4"),
     "вердикт": level_verdict_naive},
    {"метод": "агрегация к пользователю, z по долям", "доля p < α": format_number_p6(fpr_agg_user, "pct1"), "MCSE": format_number_p6(mcse_agg_user, "f4"),
     "вердикт": level_verdict_agg},
    {"метод": "CR1 по кластерам на копии", "доля p < α": format_number_p6(fpr_cr1, "pct1"), "MCSE": format_number_p6(mcse_cr1, "f4"),
     "вердикт": level_verdict_cr1},
    {"метод": "наивный z по сессиям, естественная метрика", "доля p < α": format_number_p6(fpr_naive_natural, "pct1"),
     "MCSE": format_number_p6(mcse_naive_natural, "f4"), "вердикт": level_verdict_natural},
])
checks_table = pd.DataFrame([
    {"проверка": "SRM по кластерам", "результат": f"доля B {format_number_p6(share_b_hat, 'pct2')}, p = {format_number_p6(srm_pvalue, 'p3')}",
     "вердикт": srm_verdict},
    {"проверка": "SRM по наблюдениям", "результат": f"доля B {format_number_p6(share_b_sessions, 'pct2')}, p = {format_number_p6(srm_pvalue_sessions, 'p3')}",
     "вердикт": srm_verdict_sessions},
    {"проверка": "ICC копии конверсии", "результат": f"{format_number_p6(icc_copy, 'f3')}", "вердикт": "строки не независимы — сессии не добавляют информации"},
    {"проверка": "уровень наивного теста по сессиям", "результат": f"{format_number_p6(fpr_naive_copy, 'pct1')} при α = {format_number_p6(alpha, 'pct0')}",
     "вердикт": level_verdict_naive},
    {"проверка": "уровень агрегации и CR1", "результат": f"{format_number_p6(fpr_agg_user, 'pct1')} и {format_number_p6(fpr_cr1, 'pct1')}",
     "вердикт": f"{level_verdict_agg}; {level_verdict_cr1}"},
    {"проверка": "уровень наивного теста по естественной метрике", "результат": f"{format_number_p6(fpr_naive_natural, 'pct1')}",
     "вердикт": level_verdict_natural},
])
journal_state = ("журнал чист" if mismatch_rows == 0 and missing_cells == 0 and orders_link_bad == 0 else "журнал требует разбора")
a1_verdict = publish_p6("a1_verdict", f"{journal_state}, {srm_verdict}; уровень наивного теста по сессиям — {level_verdict_naive}, "
                                   f"на пользователях — {level_verdict_agg}, CR1 — {level_verdict_cr1}; эффекты считаем "
                                   f"на уровне пользователей и с кластерной SE", "str")
display(icc_table)
display(level_table)
display(checks_table)
print(f"A1: ICC копии {format_number_p6(icc_copy, 'f3')} (DE {format_number_p6(de_copy, 'f3')}), страниц {format_number_p6(icc_pages, 'f3')}; "
      f"из {format_number_p6(perm_repeats, 'int')} перестановок кластеров наивный тест по сессиям "
      f"ошибается в {format_number_p6(fpr_naive_copy, 'pct1')} случаев (MCSE {format_number_p6(mcse_naive_copy, 'f4')}), агрегация — "
      f"{format_number_p6(fpr_agg_user, 'pct1')}, CR1 — {format_number_p6(fpr_cr1, 'pct1')}")
