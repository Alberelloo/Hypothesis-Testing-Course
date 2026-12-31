"""Эталон шага K1 «Эффект и доверительный интервал по трём метрикам» — каркас p1-clt-delta, тип estimate.

Входы: очищенное население посетителей (L1); дисперсии отношения по группам (A1); план.
Артефакт: таблица оценок по трём метрикам, таблица компонент дисперсии отношения, лес эффектов с
интервалами и гистограмма выручки первого заказа (PNG).
Части `# %%` — ячейки teacher-ноутбука; проверки — check/K1.py (исполняются на сборке).
"""

# %% Основная метрика: конверсия в первый заказ

NUMBERS = (
    "conv_a",
    "conv_b",
    "conv_effect",
    "conv_rel",
    "conv_se",
    "conv_p",
    "conv_ci_lo",
    "conv_ci_hi",
    "reg_a",
    "reg_b",
    "reg_effect",
    "reg_se",
    "reg_p_harm",
    "reg_upper",
    "p_ni",
    "aov_a",
    "aov_b",
    "aov_effect",
    "aov_rel",
    "aov_se",
    "aov_p",
    "aov_ci_lo",
    "aov_ci_hi",
    "naive_se_a",
    "naive_se_b",
    "naive_vs_delta",
    "decision",
    "aov_vs_zero",
)


alpha = float(plan["alpha"])
u_a = visitor_level.loc[visitor_level["group"] == "A"]
u_b = visitor_level.loc[visitor_level["group"] == "B"]
x_a = int(u_a["first_order"].sum())
x_b = int(u_b["first_order"].sum())
g_a = int(u_a["registered"].sum())
g_b = int(u_b["registered"].sum())

# ---- Основная метрика: ITT-доля назначенных новых посетителей с первым заказом, z_test_props
primary = z_test_props(x_a, n_a, x_b, n_b, alpha)
conv_a = publish("conv_a", primary["p_a"], "pct2")
conv_b = publish("conv_b", primary["p_b"], "pct2")
conv_effect = publish("conv_effect", primary["effect"], "pp2")
conv_rel = publish("conv_rel", primary["relative"], "pct1")
conv_se = publish("conv_se", primary["se"], "pp2")
conv_p = publish("conv_p", primary["p_value"], "p5")
conv_ci_lo = publish("conv_ci_lo", primary["ci"][0], "pp2")
conv_ci_hi = publish("conv_ci_hi", primary["ci"][1], "pp2")

# %% Guardrail: доля регистраций против границы плана

# ---- Guardrail: доля зарегистрировавшихся среди назначенных новых посетителей, ni_test против границы
ni = ni_test(g_a, n_a, g_b, n_b, reg_margin_abs, alpha)
reg_a = publish("reg_a", ni["p_a"], "pct2")
reg_b = publish("reg_b", ni["p_b"], "pct2")
reg_effect = publish("reg_effect", ni["effect"], "pp2")
reg_se = publish("reg_se", ni["se"], "pp4")
reg_p_harm = publish("reg_p_harm", ni["p_harm"], "p3")
reg_upper = publish("reg_upper", ni["upper"], "pp2")
p_ni = publish("p_ni", ni["p_ni"], "p3")

# %% Средний чек первого заказа: дельта-метод и наивная SE

# ---- Вторичная метрика: средний чек первого заказа = Σвыручки первых заказов / Σ первых заказов
aov_eff = ratio_effect(r_a, ratio_var_a, r_b, ratio_var_b, alpha)
aov_a = publish("aov_a", r_a, "f1")
aov_b = publish("aov_b", r_b, "f1")
aov_effect = publish("aov_effect", aov_eff["effect"], "f1")
aov_rel = publish("aov_rel", aov_eff["relative"], "pct2")
aov_se = publish("aov_se", aov_eff["se"], "f1")
aov_p = publish("aov_p", aov_eff["p_value"], "p3")
aov_ci_lo = publish("aov_ci_lo", aov_eff["ci"][0], "f1")
aov_ci_hi = publish("aov_ci_hi", aov_eff["ci"][1], "f1")

# ---- Наивная SE по первым заказам: SD выручки первых заказов / sqrt(число первых заказов).
# При одном первом заказе на посетителя формулы совпадают; при нескольких событиях на посетителя
# и положительной корреляции значений внутри него наивная формула занижает (лекция 02).
rev_first_a = u_a.loc[u_a["first_order"] == 1, "first_revenue"].to_numpy(dtype=float)
rev_first_b = u_b.loc[u_b["first_order"] == 1, "first_revenue"].to_numpy(dtype=float)
naive_se_a = publish("naive_se_a", float(rev_first_a.std(ddof=1)) / math.sqrt(len(rev_first_a)), "f2")
naive_se_b = publish("naive_se_b", float(rev_first_b.std(ddof=1)) / math.sqrt(len(rev_first_b)), "f2")
naive_same = (format_number(naive_se_a, "f1") == format_number(se_ratio_a, "f1")
              and format_number(naive_se_b, "f1") == format_number(se_ratio_b, "f1"))
naive_vs_delta = publish("naive_vs_delta",
                         "совпадают до округления" if naive_same else "расходятся", "str")

if aov_ci_lo > 0.0:
    aov_zero = "нижняя граница выше нуля"
elif aov_ci_hi > 0.0:
    aov_zero = "интервал накрывает ноль"
else:
    aov_zero = "верхняя граница ниже нуля"
aov_vs_zero = publish("aov_vs_zero", aov_zero, "str")

# %% Правило плана и таблица оценок

# ---- Решение по правилу плана: основная метрика значима и нижняя граница выше нуля + неухудшение доказано
decision = publish("decision", apply_decision_rule(primary, ni, alpha), "decision")

estimates = pd.DataFrame([
    {"роль": "primary", "метрика": metrics[0]["name"], "единица": metrics[0]["unit"],
     "A": format_number(conv_a, "pct2"), "B": format_number(conv_b, "pct2"),
     "эффект": format_number(conv_effect, "pp2"), "эффект, отн.": format_number(conv_rel, "pct1"),
     "интервал": format_number((conv_ci_lo, conv_ci_hi), "ci:pp2"), "p-value": format_number(conv_p, "p5")},
    {"роль": "guardrail", "метрика": metrics[1]["name"], "единица": metrics[1]["unit"],
     "A": format_number(reg_a, "pct2"), "B": format_number(reg_b, "pct2"),
     "эффект": format_number(reg_effect, "pp2"),
     "эффект, отн.": format_number(reg_effect / reg_a, "pct2"),
     "интервал": "верхняя граница " + format_number(reg_upper, "pp2"),
     "p-value": format_number(p_ni, "p3")},
    {"роль": "secondary", "метрика": metrics[2]["name"], "единица": metrics[2]["unit"],
     "A": format_number(aov_a, "f1") + " ₽", "B": format_number(aov_b, "f1") + " ₽",
     "эффект": format_number(aov_effect, "f1") + " ₽", "эффект, отн.": format_number(aov_rel, "pct2"),
     "интервал": format_number((aov_ci_lo, aov_ci_hi), "ci:f1") + " ₽", "p-value": format_number(aov_p, "p3")},
])
ratio_components = pd.DataFrame([
    {"группа": "A", "n": n_ratio_a, "среднее X, ₽": format_number(mx_a, "f1"),
     "среднее Y": format_number(my_a, "f3"), "s_X²": format_number(sxx_a, "f0"),
     "s_Y²": format_number(syy_a, "f3"), "s_XY": format_number(sxy_a, "f2"),
     "r̂, ₽": format_number(r_a, "f1"), "Var(r̂)": format_number(ratio_var_a, "f1"),
     "SE(r̂)": format_number(se_ratio_a, "f2")},
    {"группа": "B", "n": n_ratio_b, "среднее X, ₽": format_number(mx_b, "f1"),
     "среднее Y": format_number(my_b, "f3"), "s_X²": format_number(sxx_b, "f0"),
     "s_Y²": format_number(syy_b, "f3"), "s_XY": format_number(sxy_b, "f2"),
     "r̂, ₽": format_number(r_b, "f1"), "Var(r̂)": format_number(ratio_var_b, "f1"),
     "SE(r̂)": format_number(se_ratio_b, "f2")},
])

display(estimates)
display(ratio_components)

# %% Лес эффектов и гистограмма выручки первого заказа

import textwrap

import matplotlib.pyplot as plt

# Лес эффектов: одна панель на метрику; доли — в п.п., чек — в рублях. Для guardrail на панели
# показан двусторонний интервал эффекта и отдельной линией — граница плана; вердикт остаётся за
# односторонней верхней границей reg_upper.
forest = {"panels": [
    {"title": metrics[0]["name"], "unit": "п.п.", "point": conv_effect * 100.0,
     "lo": conv_ci_lo * 100.0, "hi": conv_ci_hi * 100.0, "zero": 0.0, "reference": None,
     "reference_label": ""},
    {"title": metrics[1]["name"], "unit": "п.п.", "point": reg_effect * 100.0,
     "lo": (reg_effect - z_alpha * reg_se) * 100.0, "hi": (reg_effect + z_alpha * reg_se) * 100.0,
     "zero": 0.0, "reference": reg_margin_abs * 100.0, "reference_label": "граница плана"},
    {"title": metrics[2]["name"], "unit": "₽", "point": aov_effect,
     "lo": aov_ci_lo, "hi": aov_ci_hi, "zero": 0.0, "reference": None, "reference_label": ""},
]}
forest_table = pd.DataFrame([
    {"метрика": p["title"], "единица": p["unit"], "эффект": p["point"],
     "нижняя граница": p["lo"], "верхняя граница": p["hi"], "граница плана": p["reference"]}
    for p in forest["panels"]
])


def draw_effect_forest(data):
    fig, axes = plt.subplots(1, len(data["panels"]), figsize=(16.0, 5.8))
    fig.patch.set_facecolor("white")
    for ax, panel in zip(axes, data["panels"]):
        ax.set_facecolor("white")
        ax.errorbar([panel["point"]], [0],
                    xerr=[[panel["point"] - panel["lo"]], [panel["hi"] - panel["point"]]],
                    fmt="o", color="tab:blue", ecolor="tab:blue", capsize=5, markersize=7)
        ax.axvline(panel["zero"], color="0.35", linewidth=1.0, label="ноль")
        if panel["reference"] is not None:
            ax.axvline(panel["reference"], color="tab:red", linewidth=1.5, linestyle="--",
                       label="граница плана")
        ax.set_yticks([])
        ax.set_title(textwrap.fill(panel["title"], 34), fontsize=11)
        ax.set_xlabel("Эффект, " + panel["unit"])
        ax.legend(loc="best", frameon=False, fontsize=8)
    fig.suptitle("Эффект по трём метрикам плана: оценка и интервал", fontsize=13)
    fig.tight_layout()
    return fig


draw_effect_forest(forest)
plt.show()

# Гистограмма выручки первого заказа по группам: длинный правый хвост в обеих группах
upper = float(max(rev_first_a.max(), rev_first_b.max()))
bins = np.arange(0.0, upper + 500.0, 500.0)
fig, ax = plt.subplots(figsize=(13.0, 5.8))
fig.patch.set_facecolor("white")
ax.set_facecolor("white")
ax.hist(rev_first_a, bins=bins, color="tab:blue", alpha=0.55, label="Группа A", edgecolor="white")
ax.hist(rev_first_b, bins=bins, color="tab:orange", alpha=0.55, label="Группа B", edgecolor="white",
        hatch="//")
ax.set_xlabel("Выручка первого заказа, ₽")
ax.set_ylabel("Число первых заказов")
ax.set_title("Выручка первого заказа: длинный правый хвост в обеих группах")
ax.legend(frameon=False)
fig.tight_layout()

display(forest_table)
plt.show()
