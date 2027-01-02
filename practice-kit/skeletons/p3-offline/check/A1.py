"""Машинные проверки шага A1 «Проверки пилота: сплит, баланс групп и мощность на данных» — каркас p3-offline, тип validate.

srm_ok               — доля B, хи-квадрат и p-value сплита совпадают с ключом; критерий — против сплита плана
                        с одной степенью свободы; разрезы — платформа и неделя входа, каждый сверен пересчётом.
balance_checked      — доли платформ и PSI пересчитаны; вердикт — против константы метода.
mde_power_consistent — доли и объединённая доля — из счётчиков; MDE по пользователям и наивно по сессиям — та же
                        формула с разными объёмами; мощность — формула через Φ; вердикты таблицы — из чисел;
                        MDE сходится с обращением sample_size (бисекция с допуском, как в П1).
"""
import math
from statistics import NormalDist

KEY = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
OBS = KEY["observed"]

# srm_ok
assert n_a == OBS["n_a"] and n_b == OBS["n_b"], "srm_ok: счётчики групп не совпадают с ключом"
assert abs(share_b_hat - n_b / (n_a + n_b)) < 1e-12 and abs(share_b_hat - OBS["share_b_hat"]) < 1e-9, \
    "srm_ok: доля группы B не совпадает с ключом"
n_total = n_a + n_b
assert srm_expected_b == int(round(n_total * share_b)) and abs(srm_expected_b - n_total * share_b) < 1.0, \
    "srm_ok: ожидаемый счётчик B не из сплита плана"
chi2 = ((n_a - n_total * (1.0 - share_b)) ** 2 / (n_total * (1.0 - share_b))
        + (n_b - n_total * share_b) ** 2 / (n_total * share_b))
assert abs(srm_chi2 - chi2) < 1e-9 and srm_chi2 >= 0.0, "srm_ok: хи-квадрат не сумма (O−E)²/E по группам"
assert abs(srm_pvalue - math.erfc(math.sqrt(srm_chi2 / 2.0))) < 1e-12 and 0.0 <= srm_pvalue <= 1.0, \
    "srm_ok: p-value не P(χ²₁ ≥ x)"
assert abs(srm_pvalue - OBS["srm_pvalue"]) < 5e-5, "srm_ok: p-value сплита не совпадает с ключом"
assert srm_pvalue >= srm_threshold and OBS["srm_pvalue"] >= float(plan["srm_threshold"]), \
    "srm_ok: сплит не в допуске — эффекты считать нельзя"
assert srm_segments == len(srm_table) == len(platforms) + weeks_total, "srm_ok: разрезы — не платформа и неделя входа"
assert list(srm_table["разрез"].unique()) == ["платформа", "неделя входа"], "srm_ok: порядок разрезов не как в таблице"
recomputed = []
for _, part in user_level.groupby("platform"):
    recomputed.append(chi2_pvalue(int((part["group"] == "A").sum()), int((part["group"] == "B").sum()), share_b))
for _, part in user_level.groupby("week"):
    recomputed.append(chi2_pvalue(int((part["group"] == "A").sum()), int((part["group"] == "B").sum()), share_b))
assert all(abs(a - b) < 1e-12 for a, b in zip(recomputed, [chi2_pvalue(r["A"], r["B"], share_b) for _, r in srm_table.iterrows()])), \
    "srm_ok: p-value разрезов не совпадают с пересчётом по таблице пользователей"
assert abs(srm_min_pvalue - min(recomputed)) < 1e-12 and srm_min_pvalue >= srm_threshold, \
    "srm_ok: минимальное p-value разрезов не из пересчёта или ниже порога"

# balance_checked
assert abs(mobile_a - float(shares_a["mobile"])) < 1e-12 and abs(mobile_b - float(shares_b["mobile"])) < 1e-12, \
    "balance_checked: доли мобильных не из таблицы пользователей"
psi_manual = sum((b - a) * math.log(b / a) for a, b in zip(shares_a, shares_b) if a > 0.0 and b > 0.0)
assert abs(psi - psi_manual) < 1e-12 and psi >= 0.0, "balance_checked: PSI не Σ(p_b − p_a)·ln(p_b/p_a)"
assert psi_threshold == PSI_THRESHOLD == 0.1, "balance_checked: порог PSI не константа метода"
assert balance_verdict == ("сбалансировано" if psi < PSI_THRESHOLD else "разбаланс"), "balance_checked: вердикт не из чисел"
assert abs(sum(shares_a) - 1.0) < 1e-12 and abs(sum(shares_b) - 1.0) < 1e-12, "balance_checked: доли платформ не сумма 1"

# mde_power_consistent
assert x_a_log == OBS["x_a"] and x_b_log == OBS["x_b"], "mde_power_consistent: счётчики заказов не совпадают с ключом"
assert abs(p_a - OBS["p_a"]) < 1e-6 and abs(p_a - x_a_log / n_a) < 1e-12, "mde_power_consistent: доля A не совпадает с ключом"
assert abs(p_pool - (x_a_log + x_b_log) / n_total) < 1e-12 and min(p_a, x_b_log / n_b) <= p_pool <= max(p_a, x_b_log / n_b), \
    "mde_power_consistent: объединённая доля не взвешенная сумма долей групп"
expected = [n_a * p_pool, n_a * (1.0 - p_pool), n_b * p_pool, n_b * (1.0 - p_pool)]
assert np_min == min(expected) and np_min >= 100, "mde_power_consistent: ожидаемые числа не те или малы"
assert z_alpha == NormalDist().inv_cdf(1.0 - alpha / 2.0) and z_power == NormalDist().inv_cdf(power), \
    "mde_power_consistent: z-квантили не из плана"
assert abs(se_users - math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n_a + 1.0 / n_b))) < 1e-15, \
    "mde_power_consistent: SE по пользователям не из объединённой доли и счётчиков"
assert sessions_a == int(group_a["sessions"].sum()) and sessions_b == int(group_b["sessions"].sum()) and sessions_a > n_a, \
    "mde_power_consistent: число сессий не из таблицы пользователей"
assert abs(se_sessions - math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / sessions_a + 1.0 / sessions_b))) < 1e-15, \
    "mde_power_consistent: наивная SE не из числа сессий"
assert abs(se_ratio - se_users / se_sessions) < 1e-12 and se_ratio > 1.0, "mde_power_consistent: отношение SE не из чисел или ≤ 1"
assert abs(mde_users - (z_alpha + z_power) * se_users) < 1e-12 and abs(mde_sessions - (z_alpha + z_power) * se_sessions) < 1e-12, \
    "mde_power_consistent: MDE не (z_{1−α/2} + z_{power})·SE"
assert abs(mde_vs_breakeven - mde_users / breakeven) < 1e-12 and mde_sessions < mde_users, \
    "mde_power_consistent: относительный MDE не из абсолютного или наивный MDE не меньше"
for power_value, n_a_v, n_b_v in ((power_users, n_a, n_b), (power_sessions, sessions_a, sessions_b)):
    se_v = math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n_a_v + 1.0 / n_b_v))
    assert abs(power_value - (NormalDist().cdf(breakeven / se_v - z_alpha) + NormalDist().cdf(-breakeven / se_v - z_alpha))) < 1e-12, \
        "mde_power_consistent: мощность не Φ(MDE/SE − z_{1−α/2}) + Φ(−MDE/SE − z_{1−α/2})"
assert power_sessions > power_users, "mde_power_consistent: наивная мощность не выше мощности по пользователям"
assert volume_verdict == ("хватает" if mde_users <= breakeven else "не хватает"), \
    "mde_power_consistent: вердикт объёма не из сравнения с порогом окупаемости"
assert list(checks_table["вердикт"]) == [
    "ок" if srm_pvalue >= srm_threshold else "стоп",
    "ок" if srm_min_pvalue >= srm_threshold else "стоп",
    "ок" if psi < PSI_THRESHOLD else "внимание",
    "ок" if np_min >= 5 else "стоп", volume_verdict], "mde_power_consistent: вердикты таблицы не из чисел"
# Обращение sample_size: MDE, при котором инструмент даёт фактический объём, — бисекцией; допуск как в П1.
lo, hi = 1e-9, 0.2
for _ in range(100):
    mid = (lo + hi) / 2.0
    if sample_size(p_pool, mid, share_b_hat, alpha, power) > n_total:
        lo = mid
    else:
        hi = mid
mde_tool = (lo + hi) / 2.0
assert abs(mde_tool - mde_users) < 5e-4, \
    (f"mde_power_consistent: обращение sample_size ({mde_tool:.6f}) расходится с MDE формулы "
     f"({mde_users:.6f}) больше допуска 0.0005")

print("A1: сплит в целом и по разрезам в допуске (хи-квадрат и p-value как в ключе), платформа сбалансирована, "
      "MDE и мощность при фактическом объёме сходятся с формулой, с Φ и с обращением sample_size; наивная единица "
      "завышает точность")
