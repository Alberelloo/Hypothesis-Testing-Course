"""Эталон шага K1 «ICC, дизайн-эффект и корректная SE: три способа посчитать одно и то же» — каркас p6-cluster, тип estimate.

Входы: очищенный журнал и таблица «пользователь × группа» шага L1, ICC шага A1, план (базовая доля, MDE, сплит, α, мощность),
инструменты каркаса (z_test_props, cr1_diff, design_effect, sample_size, mde_at_counts).
Артефакт: таблица оценок «метод → единица → эффект → SE → интервал → p → вердикт» (пользователь, наивный по сессиям,
CR1 по кластерам, естественная сессия), таблица дизайн-эффектов (равные размеры, неравные, эмпирический), таблица плана
(пользователи, сессии, кластеры) и MDE, который каждый способ реально замечает.
Части `# %%` — ячейки teacher-ноутбука; проверки — check/K1.py (исполняются на сборке).
"""
import math

import numpy as np

# %% Основная метрика на уровне пользователя: единица анализа = единица рандомизации

NUMBERS = (
    "x_a", "x_b", "conv_a", "conv_b", "effect_user", "se_user", "z_user", "p_user", "ci_user", "relative_user", "verdict_user",
    "x_copy_a", "x_copy_b", "conv_copy_a", "conv_copy_b", "effect_naive", "se_naive", "z_naive", "p_naive", "ci_naive", "verdict_naive",
    "effect_natural", "se_natural", "p_natural", "ci_natural", "verdict_natural", "se_underestimate_pct",
    "df_cr1", "t_cr1", "se_cr1", "p_cr1", "ci_cr1", "verdict_cr1", "se_ratio", "de_empirical",
    "se_cr1_natural", "p_cr1_natural", "de_natural_empirical",
    "de_equal", "de_unequal", "de_equal_under_pct", "de_gap_pct",
    "n_a_plan", "n_b_plan", "n_plan", "n_plan_group", "users_naive_plan", "sessions_needed", "clusters_needed", "plan_ratio_clusters",
    "mde_user", "mde_naive_sessions", "mde_cluster", "mde_verdict",
)

alpha = float(plan["alpha"])
is_b = (users["group"] == "B").to_numpy()
k = users["sessions"].to_numpy(dtype=float)
y = users["order"].to_numpy(dtype=float)
ky = k * y

# Основная метрика — доля пользователей с заказом: каждый кластер входит в оценку один раз, с равным весом.
x_a = publish_p6("x_a", int(y[~is_b].sum()), "int")
x_b = publish_p6("x_b", int(y[is_b].sum()), "int")
primary = z_test_props(x_a, n_a, x_b, n_b, alpha)
conv_a = publish_p6("conv_a", primary["p_a"], "pct2")
conv_b = publish_p6("conv_b", primary["p_b"], "pct2")
effect_user = publish_p6("effect_user", primary["effect"], "pp2")
se_user = publish_p6("se_user", primary["se"], "pp2")
z_user = publish_p6("z_user", primary["z"], "f2")
p_user = publish_p6("p_user", primary["p_value"], "p3")
ci_user = publish_p6("ci_user", primary["ci"], "ci:pp2")
relative_user = publish_p6("relative_user", primary["relative"], "pct1")
verdict_user = publish_p6("verdict_user", "значим" if p_user < alpha else "не значим", "str")

# %% Наивный тест по сессиям: копия конверсии пользователя и естественная сессия

# Копия: заказ пользователя приписан каждой его сессии — в каждой группе «успехов» столько, сколько сессий у покупателей.
sess = events.merge(users[["user_id", "order"]], on="user_id", suffixes=("", "_user"))
sess_b = (sess["group"] == "B").to_numpy()
x_copy_a = publish_p6("x_copy_a", int(sess.loc[~sess_b, "order_user"].sum()), "int")
x_copy_b = publish_p6("x_copy_b", int(sess.loc[sess_b, "order_user"].sum()), "int")
naive = z_test_props(x_copy_a, sessions_a, x_copy_b, sessions_b, alpha)
conv_copy_a = publish_p6("conv_copy_a", naive["p_a"], "pct2")
conv_copy_b = publish_p6("conv_copy_b", naive["p_b"], "pct2")
effect_naive = publish_p6("effect_naive", naive["effect"], "pp2")
se_naive = publish_p6("se_naive", naive["se"], "pp2")
z_naive = publish_p6("z_naive", naive["z"], "f2")
p_naive = publish_p6("p_naive", naive["p_value"], "p3")
ci_naive = publish_p6("ci_naive", naive["ci"], "ci:pp2")
verdict_naive = publish_p6("verdict_naive", "значим" if p_naive < alpha else "не значим", "str")

# Естественная сессия с заказом: успех — сессия, в которой стоит заказ; их столько же, сколько покупателей.
natural = z_test_props(x_a, sessions_a, x_b, sessions_b, alpha)
effect_natural = publish_p6("effect_natural", natural["effect"], "pp2")
se_natural = publish_p6("se_natural", natural["se"], "pp2")
p_natural = publish_p6("p_natural", natural["p_value"], "p3")
ci_natural = publish_p6("ci_natural", natural["ci"], "ci:pp2")
verdict_natural = publish_p6("verdict_natural", "значим" if p_natural < alpha else "не значим", "str")
se_underestimate_pct = publish_p6("se_underestimate_pct", (1.0 - se_naive / se_user), "pct0")

# %% Кластерно-робастная SE (CR1) и эмпирический дизайн-эффект

# CR1 на копии: оценка та же, что у наивного теста (взвешенная по сессиям), но SE из разброса остатков кластеров,
# df — по числу кластеров. Эмпирический дизайн-эффект — квадрат отношения SE: он и есть честная «цена» кластеров.
cr1 = cr1_diff(ky, k, is_b, alpha)
se_cr1 = publish_p6("se_cr1", cr1["se"], "pp2")
df_cr1 = publish_p6("df_cr1", int(cr1["df"]), "int")
t_cr1 = publish_p6("t_cr1", cr1["t"], "f2")
p_cr1 = publish_p6("p_cr1", cr1["p_value"], "p3")
ci_cr1 = publish_p6("ci_cr1", cr1["ci"], "ci:pp2")
verdict_cr1 = publish_p6("verdict_cr1", "значим" if p_cr1 < alpha else "не значим", "str")
se_ratio = publish_p6("se_ratio", se_cr1 / se_naive, "f3")
de_empirical = publish_p6("de_empirical", se_ratio ** 2, "f3")

# Та же кластерная SE для естественной метрики: здесь она нужна для сверки — наивный тест по ней уровня не завышал.
cr1_nat = cr1_diff(y, k, is_b, alpha)
se_cr1_natural = publish_p6("se_cr1_natural", cr1_nat["se"], "pp2")
p_cr1_natural = publish_p6("p_cr1_natural", cr1_nat["p_value"], "p3")
de_natural_empirical = publish_p6("de_natural_empirical", (se_cr1_natural / se_natural) ** 2, "f3")

# %% Дизайн-эффект: равные размеры, неравные размеры, эмпирический

# Формула с равными размерами занижает: при CV > 0 в средний размер входит поправка 1 + CV².
de_equal = publish_p6("de_equal", design_effect(icc_copy, m_bar, 0.0), "f3")
de_unequal = publish_p6("de_unequal", design_effect(icc_copy, m_bar, cluster_cv), "f3")
de_equal_under_pct = publish_p6("de_equal_under_pct", 1.0 - de_equal / de_unequal, "pct0")
de_gap_pct = publish_p6("de_gap_pct", de_empirical / de_unequal - 1.0, "pct0")

# %% План: сколько нужно пользователей, сессий и кластеров; какой MDE каждый способ реально замечает

# План по основной метрике — пользователи: общий размер выборки — инструмент каркаса, делёж — по сплиту плана.
p_base, mde_abs, share_b, power = float(plan["p_base"]), float(plan["mde_abs"]), float(plan["share_b"]), float(plan["power"])
n_plan = sample_size(p_base, mde_abs, share_b, alpha, power)
n_a_plan = int(round(n_plan * (1.0 - share_b)))
n_b_plan = int(n_plan - n_a_plan)
n_a_plan = publish_p6("n_a_plan", int(n_a_plan), "int")
n_b_plan = publish_p6("n_b_plan", int(n_b_plan), "int")
n_plan = publish_p6("n_plan", n_a_plan + n_b_plan, "int")
n_plan_group = publish_p6("n_plan_group", n_b_plan, "int")

# Наивный план по сессиям: «наблюдений» столько же, сколько пользователей в плане, — и пользователей нужно меньше.
users_naive_plan = publish_p6("users_naive_plan", math.ceil(n_plan_group / m_bar), "int")
# Честный план для сессионной копии: наблюдений нужно в design_effect раз больше — считаем с неравными размерами.
sessions_needed = publish_p6("sessions_needed", math.ceil(n_plan_group * de_unequal), "int")
clusters_needed = publish_p6("clusters_needed", math.ceil(sessions_needed / m_bar), "int")
plan_ratio_clusters = publish_p6("plan_ratio_clusters", clusters_needed / users_naive_plan, "f2")

# MDE при текущих размерах: пользовательский тест, наивный по сессиям (его обещание) и кластерный по сессиям (реальность):
# у кластерного теста «эффективных наблюдений» столько, сколько сессий, делённых на эмпирический дизайн-эффект.
mde_user = publish_p6("mde_user", mde_at_counts(n_a, n_b, p_base, alpha, power), "pp2")
mde_naive_sessions = publish_p6("mde_naive_sessions", mde_at_counts(sessions_a, sessions_b, p_base, alpha, power), "pp2")
mde_cluster = publish_p6("mde_cluster", mde_at_counts(sessions_a / de_empirical, sessions_b / de_empirical, p_base, alpha, power), "pp2")
mde_verdict = publish_p6("mde_verdict", "наивный план обещает больше, чем кластерный тест замечает" if mde_naive_sessions < mde_cluster
                                   else "наивный план обещает не больше, чем кластерный тест замечает", "str")

ci_col = f"{format_number_p6(level, 'pct0')} интервал, п.п."


def ci_text(ci):
    return f"[{format_number_p6(ci[0], 'pp2')}; {format_number_p6(ci[1], 'pp2')}]"


estimate_table = pd.DataFrame([
    {"метод": "пользователь (агрегация), z", "единица": "пользователь", "наблюдений": format_number_p6(n_users, "int"),
     "эффект, п.п.": format_number_p6(effect_user, "pp2"), "SE, п.п.": format_number_p6(se_user, "pp2"), ci_col: ci_text(ci_user),
     "p": format_number_p6(p_user, "p3"), "вердикт": verdict_user},
    {"метод": "наивный z по сессиям, копия", "единица": "сессия", "наблюдений": format_number_p6(n_sessions, "int"),
     "эффект, п.п.": format_number_p6(effect_naive, "pp2"), "SE, п.п.": format_number_p6(se_naive, "pp2"), ci_col: ci_text(ci_naive),
     "p": format_number_p6(p_naive, "p3"), "вердикт": verdict_naive},
    {"метод": "CR1 по кластерам, копия", "единица": "сессия + кластер", "наблюдений": format_number_p6(n_sessions, "int"),
     "эффект, п.п.": format_number_p6(cr1["effect"], "pp2"), "SE, п.п.": format_number_p6(se_cr1, "pp2"), ci_col: ci_text(ci_cr1),
     "p": format_number_p6(p_cr1, "p3"), "вердикт": verdict_cr1},
    {"метод": "наивный z по сессиям, естественная метрика", "единица": "сессия", "наблюдений": format_number_p6(n_sessions, "int"),
     "эффект, п.п.": format_number_p6(effect_natural, "pp2"), "SE, п.п.": format_number_p6(se_natural, "pp2"), ci_col: ci_text(ci_natural),
     "p": format_number_p6(p_natural, "p3"), "вердикт": verdict_natural},
    {"метод": "CR1 по кластерам, естественная метрика", "единица": "сессия + кластер", "наблюдений": format_number_p6(n_sessions, "int"),
     "эффект, п.п.": format_number_p6(cr1_nat["effect"], "pp2"), "SE, п.п.": format_number_p6(se_cr1_natural, "pp2"), ci_col: "—",
     "p": format_number_p6(p_cr1_natural, "p3"), "вердикт": "значим" if p_cr1_natural < alpha else "не значим"},
])
de_table = pd.DataFrame([
    {"как считан дизайн-эффект": "формула, равные размеры: 1 + (m̄ − 1)·ICC", "значение": format_number_p6(de_equal, "f3"),
     "что означает": "занижает: не учитывает разброс размеров"},
    {"как считан дизайн-эффект": "формула, неравные размеры: 1 + ((1 + CV²)·m̄ − 1)·ICC", "значение": format_number_p6(de_unequal, "f3"),
     "что означает": "плановое значение при известном ICC"},
    {"как считан дизайн-эффект": "эмпирически: (SE_CR1 / SE_наив)²", "значение": format_number_p6(de_empirical, "f3"),
     "что означает": "цена кластеров на этих данных"},
    {"как считан дизайн-эффект": "естественная метрика, эмпирически", "значение": format_number_p6(de_natural_empirical, "f3"),
     "что означает": "заказ не более одного на пользователя — цена другая"},
])
plan_table = pd.DataFrame([
    {"способ планировать": "по основной метрике — пользователи", "пользователей на группу": format_number_p6(n_plan_group, "int"),
     "сессий на группу": "—", "кластеров на группу": format_number_p6(n_plan_group, "int")},
    {"способ планировать": "наивно по сессиям (сессии = наблюдения)", "пользователей на группу": format_number_p6(users_naive_plan, "int"),
     "сессий на группу": format_number_p6(n_plan_group, "int"), "кластеров на группу": format_number_p6(users_naive_plan, "int")},
    {"способ планировать": "по сессиям с дизайн-эффектом", "пользователей на группу": format_number_p6(clusters_needed, "int"),
     "сессий на группу": format_number_p6(sessions_needed, "int"), "кластеров на группу": format_number_p6(clusters_needed, "int")},
])
mde_table = pd.DataFrame([
    {"способ": "пользовательский тест при текущих размерах", "MDE, п.п.": format_number_p6(mde_user, "pp2")},
    {"способ": "наивный по сессиям — его обещание при текущих размерах", "MDE, п.п.": format_number_p6(mde_naive_sessions, "pp2")},
    {"способ": "кластерный по сессиям при текущих размерах — реальность", "MDE, п.п.": format_number_p6(mde_cluster, "pp2")},
])
display(estimate_table)
display(de_table)
display(plan_table)
display(mde_table)
print(f"K1: пользовательский тест: эффект {format_number_p6(effect_user, 'pp2')}, SE {format_number_p6(se_user, 'pp2')}, p = {format_number_p6(p_user, 'p3')} — {verdict_user}; "
      f"наивный по сессиям: p = {format_number_p6(p_naive, 'p3')} — {verdict_naive}; CR1: SE {format_number_p6(se_cr1, 'pp2')}, p = {format_number_p6(p_cr1, 'p3')} — {verdict_cr1}; "
      f"DE: равные {format_number_p6(de_equal, 'f3')}, неравные {format_number_p6(de_unequal, 'f3')}, эмпирический {format_number_p6(de_empirical, 'f3')}; "
      f"план: {format_number_p6(n_plan_group, 'int')} пользователей на группу, наивно {format_number_p6(users_naive_plan, 'int')}, с DE {format_number_p6(clusters_needed, 'int')}")
