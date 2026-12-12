"""Эталон шага V1 «Критерий до запуска» — каркас p2-checkout, тип шага validate.

КОНТРАКТ (ENV-34a): реализация (ENV-34b) написана поверх параметров плана кейса и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: D1 (план теста).
Артефакт: таблица повторов и вывод о годности критерия.
Инструменты: не требуются.
Проверки: check/V1.py — fpr_within, power_within.
"""
# Ключи, которые эталон пишет в реестр чисел; тексты каркаса ссылаются на них как n.<ключ> (плейсхолдер n).
NUMBERS = (
    "repeats",     # число повторов
    "fpr",         # доля ложных срабатываний на A/A-повторах
    "fpr_mcse",    # MCSE доли ложных срабатываний
    "power",       # мощность на A/B-повторах при MDE плана
    "power_mcse",  # MCSE мощности
)

# Число повторов выбирается по требуемой точности (MCSE), а не по результату; сид повторов — константа домена.
repeats = publish("repeats", 10000, "int")
SIM_SEED = 2026
rng = np.random.default_rng(SIM_SEED)

# Биномиальная схема: по группе рисуется число успехов; счётчики A общие для плана без эффекта и с эффектом.
x_a = rng.binomial(n_a_plan, plan["p_base"], size=repeats)
x_b_aa = rng.binomial(n_b_plan, plan["p_base"], size=repeats)
x_b_ab = rng.binomial(n_b_plan, plan["p_base"] + mde_abs, size=repeats)


def z_pvalues(x_a, n_a, x_b, n_b):
    """p-value двустороннего z-теста для каждой пары счётчиков — статистика инструмента z_test_props."""
    pooled = (x_a + x_b) / (n_a + n_b)
    se0 = np.sqrt(pooled * (1.0 - pooled) * (1.0 / n_a + 1.0 / n_b))
    z = (x_b / n_b - x_a / n_a) / se0
    p_values = []
    for value in z:
        p_values.append(math.erfc(abs(value) / math.sqrt(2.0)))
    return np.array(p_values)


def reject_rate(p_values):
    """Доля повторов с отказом от H0 на уровне значимости плана."""
    return float(np.mean(p_values < plan["alpha"]))


fpr = publish("fpr", reject_rate(z_pvalues(x_a, n_a_plan, x_b_aa, n_b_plan)), "pct1")
fpr_mcse = publish("fpr_mcse", math.sqrt(fpr * (1.0 - fpr) / repeats), "pct1")
power = publish("power", reject_rate(z_pvalues(x_a, n_a_plan, x_b_ab, n_b_plan)), "pct1")
power_mcse = publish("power_mcse", math.sqrt(power * (1.0 - power) / repeats), "pct1")

check_table = pd.DataFrame([
    {"план": "A/A (эффекта нет)", "повторов": repeats, "доля": fpr, "цель плана": plan["alpha"], "MCSE": fpr_mcse},
    {"план": "A/B (эффект = MDE)", "повторов": repeats, "доля": power, "цель плана": plan["power"], "MCSE": power_mcse},
])

# Распределение p-value на A/A-повторах: при верной статистике критерия оно близко к равномерному.
p_aa = z_pvalues(x_a, n_a_plan, x_b_aa, n_b_plan)
shares = np.histogram(p_aa, bins=10, range=(0.0, 1.0))[0] / repeats
edges = []
for i in range(10):
    edges.append(f"[{i / 10:.1f}; {(i + 1) / 10:.1f}]")
print("Доля A/A-повторов по интервалам p-value:")
print(pd.DataFrame({"интервал p-value": edges, "доля повторов": shares}).to_string(index=False))
check_table
