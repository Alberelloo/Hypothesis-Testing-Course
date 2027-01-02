"""Машинные проверки шага A1 «Проверка плана на данных: сплит и условия теста» — каркас p2-checkout, тип validate.

srm_ok               — доля B, хи-квадрат и p-value проверки сплита совпадают с ключом; критерий — против сплита
                       плана с одной степенью свободы; сплит в допуске.
base_rate_checked    — базовая доля группы A и объединённая доля совпадают с ключом.
normal_conditions    — ожидаемые числа успехов и неудач в каждой группе не малы (ключ и пересчёт).
mde_share_consistent — MDE при фактическом объёме сходится с формулой и с обращением sample_size (бисекция с
                       допуском, как в П1); вердикт объёма и вердикты таблицы — из чисел.
"""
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

# base_rate_checked
assert x_a_log == OBS["x_a"] and x_b_log == OBS["x_b"], "base_rate_checked: счётчики заказов не совпадают с ключом"
assert abs(p_a - OBS["p_a"]) < 1e-6 and abs(p_a - x_a_log / n_a) < 1e-12, "base_rate_checked: доля A не совпадает с ключом"
assert abs(p_pool - (x_a_log + x_b_log) / n_total) < 1e-12 and min(p_a, x_b_log / n_b) <= p_pool <= max(p_a, x_b_log / n_b), \
    "base_rate_checked: объединённая доля не взвешенная сумма долей групп"
assert abs(p_base - float(plan["p_base"])) < 1e-12, "base_rate_checked: базовая доля плана переписана"

# normal_conditions
expected = [n_a * p_pool, n_a * (1.0 - p_pool), n_b * p_pool, n_b * (1.0 - p_pool)]
assert np_min == min(expected) and np_min >= 100, "normal_conditions: ожидаемые числа не те или малы"

# mde_share_consistent
assert z_alpha == NormalDist().inv_cdf(1.0 - alpha / 2.0) and z_power == NormalDist().inv_cdf(power), \
    "mde_share_consistent: z-квантили не из плана"
assert abs(mde_plan - float(plan["mde_abs"])) < 1e-12, "mde_share_consistent: плановый MDE не из плана"
assert abs(mde_share_abs - (z_alpha + z_power) * math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n_a + 1.0 / n_b))) < 1e-12, \
    "mde_share_consistent: MDE не (z_{1−α/2} + z_{power})·sqrt(p̄(1−p̄)(1/n_A+1/n_B))"
assert abs(mde_share_rel - mde_share_abs / p_pool) < 1e-12 and abs(mde_vs_plan - mde_share_abs / mde_plan) < 1e-12, \
    "mde_share_consistent: относительные MDE не из абсолютного"
assert volume_verdict == ("хватает" if mde_share_abs <= mde_plan else "не хватает"), \
    "mde_share_consistent: вердикт объёма не из сравнения с планом"
assert list(checks_table["вердикт"]) == [
    "ок" if srm_pvalue >= srm_threshold else "стоп",
    "ок" if abs(p_a - p_base) <= 2.0 * math.sqrt(p_base * (1.0 - p_base) / n_a) else "внимание",
    "ок" if np_min >= 5 else "стоп", volume_verdict], "mde_share_consistent: вердикты таблицы не из чисел"
# Обращение sample_size: MDE, при котором инструмент даёт фактический объём, — бисекцией; допуск как в П1.
lo, hi = 1e-9, 0.2
for _ in range(100):
    mid = (lo + hi) / 2.0
    if sample_size(p_pool, mid, share_b_hat, alpha, power) > n_total:
        lo = mid
    else:
        hi = mid
mde_tool = (lo + hi) / 2.0
assert abs(mde_tool - mde_share_abs) < 5e-4, \
    (f"mde_share_consistent: обращение sample_size ({mde_tool:.6f}) расходится с MDE формулы "
     f"({mde_share_abs:.6f}) больше допуска 0.0005")

print("A1: сплит в допуске (хи-квадрат и p-value как в ключе), базовая доля и условия приближения проверены, "
      "MDE при фактическом объёме сходится с формулой и с обращением sample_size")
