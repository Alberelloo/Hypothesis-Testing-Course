"""Машинные проверки шага K2 «Сколько кластеров нужно» — каркас p5-cluster, тип шага design.

n_plan_matches_tool    — общий объём равен вызову инструмента; доли групп сходятся с округлением по сплиту.
de_from_icc            — дизайн-эффект для равных и неравных размеров пересчитывается из ICC, среднего и CV.
clusters_match_formula — наивное число пользователей и число кластеров плана с дизайн-эффектом считаются формулами;
                         наивный план занижает число пользователей, план с дизайн-эффектом — больше.
mde_consistency        — MDE на уровне пользователей и наивный MDE посчитаны из текущих размеров; наивный MDE меньше,
                         а текущий близок к плановому.
"""
from statistics import NormalDist

# n_plan_matches_tool
assert n_plan_total == sample_size(p_base, mde_plan, share_b, alpha, power), \
    "n_plan_matches_tool: общий объём не равен вызову инструмента sample_size"
assert n_plan_b == math.ceil(n_plan_total * share_b), "n_plan_matches_tool: число B не равно округлению по сплиту"
assert n_plan_a == n_plan_total - n_plan_b, "n_plan_matches_tool: число A не равно остатку"
assert n_plan_a > 0 and n_plan_b > 0, "n_plan_matches_tool: в плане нет одной из групп"
assert n_plan_total > 0 and n_plan_a + n_plan_b == n_plan_total, "n_plan_matches_tool: объём по группам не сходится"

# de_from_icc
assert abs(icc_hat - 1.0) < 1e-12, "de_from_icc: ICC сессионной копии исхода равен единице"
assert math.isclose(de_equal, 1.0 + (m_bar - 1.0) * icc_hat, abs_tol=1e-12), \
    "de_from_icc: DE для равных размеров не пересчитывается из ICC"
assert math.isclose(de_unequal, 1.0 + ((1.0 + cluster_cv ** 2) * m_bar - 1.0) * icc_hat, abs_tol=1e-12), \
    "de_from_icc: DE для неравных размеров не пересчитывается из ICC, среднего и CV"
assert de_unequal > de_equal > 1.0, "de_from_icc: DE для неравных размеров не больше DE для равных"

# clusters_match_formula
assert naive_users_a == math.ceil(n_plan_a / m_bar) and naive_users_b == math.ceil(n_plan_b / m_bar), \
    "clusters_match_formula: наивное число пользователей не считается делением сессий на среднее"
assert de_sessions_a == math.ceil(n_plan_a * de_unequal) and de_sessions_b == math.ceil(n_plan_b * de_unequal), \
    "clusters_match_formula: сессии плана с DE не равны сессиям инструмента, умноженным на DE"
assert de_clusters_a == math.ceil(de_sessions_a / m_bar) and de_clusters_b == math.ceil(de_sessions_b / m_bar), \
    "clusters_match_formula: кластеры плана с DE не считаются делением сессий на среднее"
assert naive_users_a < n_plan_a and naive_users_b < n_plan_b, \
    "clusters_match_formula: наивный сессионный план не занижает число пользователей"
assert de_clusters_a > n_plan_a and de_clusters_b > n_plan_b, \
    "clusters_match_formula: план с дизайн-эффектом не больше плана на уровне пользователя"

# mde_consistency


def _power_at(mde, n_a_mde, n_b_mde, p0, level):
    p1 = p0 + mde
    pooled = (n_a_mde * p0 + n_b_mde * p1) / (n_a_mde + n_b_mde)
    se0 = math.sqrt(pooled * (1.0 - pooled) * (1.0 / n_a_mde + 1.0 / n_b_mde))
    se1 = math.sqrt(p0 * (1.0 - p0) / n_a_mde + p1 * (1.0 - p1) / n_b_mde)
    z_alpha = NormalDist().inv_cdf(1.0 - level / 2.0)
    return NormalDist().cdf((mde - z_alpha * se0) / se1)


assert abs(_power_at(mde_current, n_a, n_b, p_base, alpha) - power) < 1e-3, \
    "mde_consistency: MDE при текущем числе пользователей не даёт плановую мощность"
assert abs(_power_at(mde_naive, sessions_a, sessions_b, p_base, alpha) - power) < 1e-3, \
    "mde_consistency: наивный MDE не даёт плановую мощность при текущем числе сессий"
assert mde_naive < mde_current, "mde_consistency: наивный MDE не меньше текущего"
assert mde_current <= mde_plan + 1e-9, "mde_consistency: текущего числа пользователей не хватает на плановый MDE"
assert abs(mde_current / mde_plan - 1.0) <= 0.05, "mde_consistency: текущий MDE далёк от планового"
print("K2: объём и доли групп совпадают с инструментом; DE пересчитан из ICC; наивный план занижает число "
      "пользователей, план с DE больше; MDE текущий и наивный согласованы с размерами")
