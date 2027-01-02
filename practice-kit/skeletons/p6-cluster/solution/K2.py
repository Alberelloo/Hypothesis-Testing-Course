"""Эталон шага K2 «Отчёт владельцу: интервал, а не p — три способа на одной фигуре» — каркас p6-cluster, тип present.

Входы: оценки шага K1 (пользовательский тест, наивный по сессиям, CR1), таблица «пользователь × группа», план
(уровень, число повторов и сид перестановок, граница неухудшения, правило решения), инструменты каркаса
(perm_pvalue, perm_ci_inversion, ni_test, apply_decision_rule).
Артефакт: перестановочный тест по кластерам и интервал обращением, тест неухудшения по контрольной метрике, решение
по правилу плана, фигура 1 × 3 (наивный / CR1 / перестановочный интервал с пользовательской полосой-опорой),
сводная таблица «вопрос → ответ» и ответ коллеге.
Части `# %%` — ячейки teacher-ноутбука; проверки — check/K2.py (исполняются на сборке).
"""
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import numpy as np

# %% Перестановочный тест по кластерам и интервал обращением

NUMBERS = (
    "n_extreme", "p_perm", "ci_perm", "verdict_perm", "width_user", "width_naive", "width_cr1", "width_perm",
    "g_a", "g_b", "guard_a", "guard_b", "guard_effect", "guard_se", "guard_p_harm", "ni_upper", "ni_p", "ni_verdict", "harm_verdict",
    "decision", "decision_plan", "failed_condition", "report_rows", "answer_colleague",
    "figure_panels", "figure_rows", "figure_cols", "figure_points", "figure_zero_covered",
)

# Исходы фиксированы, метка группы рисуется заново на уровне кластера — пользователя. Статистика — та же, что у наивного
# теста (доли по сессиям на копии конверсии). Для перестановки l: T*(l, τ) = a_l − τ·c_l, где a_l — разность долей
# после сдвига исходов на τ у кластеров B, c_l — насколько «исходно-B» сессии в этой перестановке чаще оказались в B, чем в A.
# Наблюдаемая статистика при l = исходные метки: T = T_obs − τ. Интервал — множество τ, при которых тест не отвергает.
alpha = float(plan["alpha"])
level_plan = float(plan["level"])
k = users["sessions"].to_numpy(dtype=float)
y = users["order"].to_numpy(dtype=float)
ky = k * y
is_b_arr = users["group"].to_numpy() == "B"
kb_orig = k * is_b_arr
k_total, ky_total, kb_total = float(k.sum()), float(ky.sum()), float(kb_orig.sum())
g_clusters = int(len(k))
n_b_clusters = int(is_b_arr.sum())
rng = np.random.default_rng(int(perm_seed))
intercepts, slopes = [], []
BATCH = 50
for start in range(0, int(perm_repeats), BATCH):
    b = min(BATCH, int(perm_repeats) - start)
    idx = np.argsort(rng.random((b, g_clusters)), axis=1)[:, :n_b_clusters]
    lab = np.zeros((b, g_clusters))
    lab[np.arange(b)[:, None], idx] = 1.0
    kb, kyb, kbb = lab @ k, lab @ ky, lab @ kb_orig
    ka, kya, kba = k_total - kb, ky_total - kyb, kb_total - kbb
    intercepts.extend((kyb / kb - kya / ka).tolist())
    slopes.extend((kbb / kb - kba / ka).tolist())
t_obs = effect_naive
perm = perm_pvalue(t_obs, intercepts)
n_extreme = publish_p6("n_extreme", perm["n_extreme"], "int")
p_perm = publish_p6("p_perm", perm["p_value"], "p3")
verdict_perm = publish_p6("verdict_perm", "значим" if p_perm < alpha else "не значим", "str")
ci_perm = publish_p6("ci_perm", perm_ci_inversion(t_obs, intercepts, slopes, alpha), "ci:pp2")
width_user = publish_p6("width_user", ci_user[1] - ci_user[0], "pp2")
width_naive = publish_p6("width_naive", ci_naive[1] - ci_naive[0], "pp2")
width_cr1 = publish_p6("width_cr1", ci_cr1[1] - ci_cr1[0], "pp2")
width_perm = publish_p6("width_perm", ci_perm[1] - ci_perm[0], "pp2")

# %% Контрольная метрика: тест неухудшения

# Вред — рост доли пользователей с ошибкой оплаты. Неухудшение доказано, если верхняя граница одностороннего
# интервала не выше границы плана; иначе второе условие правила не выполнено — что бы ни было по основной метрике.
g_a = publish_p6("g_a", int(users.loc[users["group"] == "A", "payment_error"].sum()), "int")
g_b = publish_p6("g_b", int(users.loc[users["group"] == "B", "payment_error"].sum()), "int")
ni = ni_test(g_a, n_a, g_b, n_b, float(ni_margin), alpha)
guard_a = publish_p6("guard_a", ni["p_a"], "pct2")
guard_b = publish_p6("guard_b", ni["p_b"], "pct2")
guard_effect = publish_p6("guard_effect", ni["effect"], "pp2")
guard_se = publish_p6("guard_se", ni["se"], "pp2")
guard_p_harm = publish_p6("guard_p_harm", ni["p_harm"], "p3")
ni_upper = publish_p6("ni_upper", ni["upper"], "pp2")
ni_p = publish_p6("ni_p", ni["p_ni"], "p3")
ni_verdict = publish_p6("ni_verdict", "неухудшение доказано" if ni["proven"] else "неухудшение не доказано", "str")
harm_verdict = publish_p6("harm_verdict", "вред замечен" if ni["p_harm"] < alpha else "вред не замечен", "str")

# %% Решение по правилу плана

decision_code = apply_decision_rule(primary, ni, alpha)
decision = publish_p6("decision", decision_code, "decision")
first_ok = primary["p_value"] < alpha and primary["ci"][0] > 0.0
first_text = ("эффект значим и интервал выше нуля" if first_ok else
              f"p = {format_number_p6(p_user, 'p3')} при α = {format_number_p6(alpha, 'pct1')}, интервал [{format_number_p6(ci_user[0], 'pp2')}; "
              f"{format_number_p6(ci_user[1], 'pp2')}] накрывает ноль — рост конверсии не доказан")
second_text = (f"неухудшение доказано: верхняя граница {format_number_p6(ni_upper, 'pp2')} не выше {format_number_p6(ni_margin, 'pp2')}"
               if ni["proven"] else
               f"неухудшение не доказано: верхняя граница {format_number_p6(ni_upper, 'pp2')} выше границы плана {format_number_p6(ni_margin, 'pp2')}")
failed_condition = publish_p6("failed_condition", "первое условие — " + first_text + "; второе условие — " + second_text, "str")
decision_plan = publish_p6("decision_plan", f"{format_number_p6(decision_code, 'decision')}: {failed_condition}", "str")

# %% Фигура 1 × 3: интервал, а не p

# Архетип «эффект с интервалом» (visual-design): ось — «эффект B − A», в каждой панели одна оценка с интервалом
# уровня плана и пользовательский интервал серой полосой-опорой; ноль — пунктир. Числа — из тетради шагов K1–K2.
fig, axes = plt.subplots(1, 3, figsize=(18.0, 5.6), sharex=True, sharey=True)
fig.patch.set_facecolor("white")
panels = [
    ("Наивный z по сессиям (копия конверсии)", effect_naive, ci_naive, p_naive, verdict_naive, "tab:red"),
    ("CR1 по кластерам (сессии + кластерная SE)", effect_naive, ci_cr1, p_cr1, verdict_cr1, "tab:orange"),
    ("Перестановочный тест по кластерам", effect_naive, ci_perm, p_perm, verdict_perm, "tab:green"),
]
figure_zero_covered = 0
for ax, (title, point, ci, p_val, verdict, color) in zip(axes, panels):
    ax.set_facecolor("white")
    ax.axvspan(ci_user[0] * 100.0, ci_user[1] * 100.0, color="0.80", alpha=0.6, linewidth=0, label="пользовательский интервал — опора")
    ax.axvline(0.0, color="0.35", linestyle="--", linewidth=1.4, label="ноль: эффекта нет")
    ax.plot([ci[0] * 100.0, ci[1] * 100.0], [0.0, 0.0], color=color, linewidth=3.0, solid_capstyle="butt")
    ax.plot([ci[0] * 100.0, ci[0] * 100.0], [-0.18, 0.18], color=color, linewidth=2.0)
    ax.plot([ci[1] * 100.0, ci[1] * 100.0], [-0.18, 0.18], color=color, linewidth=2.0)
    ax.plot([point * 100.0], [0.0], marker="o", color=color, markersize=10, linestyle="none", label="оценка эффекта и интервал")
    ax.annotate(f"{format_number_p6(point, 'pp2')} [{format_number_p6(ci[0], 'pp2')}; {format_number_p6(ci[1], 'pp2')}]",
                xy=(point * 100.0, 0.0), xytext=(0, 14), textcoords="offset points", ha="center", fontsize=10, color=color)
    # Заголовок панели — две строки (метод / вердикт и p): одна строка третьей панели уходила за край полотна (v1.1)
    ax.set_title(f"{title}\n{verdict}, p = {format_number_p6(p_val, 'p3')}", fontsize=11, loc="left")
    ax.set_xlabel("эффект B − A: доля сессий с заказом (копия), п.п.")
    ax.set_yticks([])
    ax.set_ylim(-0.6, 0.6)
    ax.grid(True, axis="x", alpha=0.3)
    if ci[0] <= 0.0 <= ci[1]:
        figure_zero_covered += 1
axes[0].set_ylabel("одна оценка на панель")
axes[0].text(0.0, -0.21, "Допущение перестановки и CR1: постоянный аддитивный эффект на пользователя; ICC копии — из шага A1",
             transform=axes[0].transAxes, ha="left", va="top", fontsize=9, color="0.35", gid="stamp-assumption")
figure_zero_covered = publish_p6("figure_zero_covered", int(figure_zero_covered), "int")
figure_panels = publish_p6("figure_panels", int(len(fig.axes)), "int")
figure_rows = publish_p6("figure_rows", 1, "int")
figure_cols = publish_p6("figure_cols", 3, "int")
figure_points = publish_p6("figure_points", len(panels), "int")

lo_all = min(ci_user[0], ci_naive[0], ci_cr1[0], ci_perm[0]) * 100.0
hi_all = max(ci_user[1], ci_naive[1], ci_cr1[1], ci_perm[1]) * 100.0
pad = 0.15 * (hi_all - lo_all)
axes[0].set_xlim(lo_all - pad, hi_all + pad)
level_text = format_number_p6(level, "pct0")
handles = [Line2D([0], [0], marker="o", color="0.25", markersize=9, linestyle="-", linewidth=3, label=f"оценка эффекта и интервал {level_text}"),
           Patch(facecolor="0.80", alpha=0.6, label=f"пользовательский интервал (агрегация): [{format_number_p6(ci_user[0], 'pp2')}; {format_number_p6(ci_user[1], 'pp2')}]"),
           Line2D([0], [0], color="0.35", linestyle="--", linewidth=1.4, label="ноль: эффекта нет")]
fig.suptitle(f"Интервал, а не p: наивный по сессиям — {verdict_naive} (p = {format_number_p6(p_naive, 'p3')}), "
             f"CR1 — {verdict_cr1} (p = {format_number_p6(p_cr1, 'p3')}), перестановочный — {verdict_perm} (p = {format_number_p6(p_perm, 'p3')}); "
             f"ноль накрывают {format_number_p6(figure_zero_covered, 'int')} из {format_number_p6(len(panels), 'int')} интервалов",
             fontsize=12.5, y=0.995)
fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 0.955), ncol=3, frameon=False, fontsize=9)
fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.90])
plt.show()

# %% Сводка владельцу: решение → основание → условия → следующий шаг

# Чтение фигуры: вопрос владельца один — «можно выкатывать?». Ответ по правилу плана: решение, основание (какая единица
# и какой тест), условия (что должно было быть верно) и следующий шаг (что делать с объёмом и журналом).
# Следующий шаг — из решения: «держать» — добрать кластеры до плана или закончить с выводом о ненайденном эффекте;
# «выкатывать» — выкатывать и следить за контрольной метрикой.
next_step_text = (f"для MDE {format_number_p6(mde_abs, 'pp2')} по основной метрике нужно "
                  f"{format_number_p6(n_plan_group, 'int')} пользователей на группу — сейчас {format_number_p6(n_b, 'int')}; "
                  f"добрать объём или закончить тест с выводом «эффект до {format_number_p6(mde_user, 'pp2')} не замечен»"
                  if decision_code == "hold" else
                  f"выкатывать на всех и следить за контрольной метрикой ({plan['metrics'][1]['name']}); план следующего теста — по кластерам")
report = pd.DataFrame([
    {"вопрос владельца": "Решение", "ответ": format_number_p6(decision_code, "decision")},
    {"вопрос владельца": "Основание", "ответ": f"основная метрика — на уровне пользователей: {format_number_p6(effect_user, 'pp2')} "
     f"[{format_number_p6(ci_user[0], 'pp2')}; {format_number_p6(ci_user[1], 'pp2')}], p = {format_number_p6(p_user, 'p3')}; "
     f"на сессиях с кластерной SE: p = {format_number_p6(p_cr1, 'p3')} (CR1), p = {format_number_p6(p_perm, 'p3')} (перестановочный)"},
    {"вопрос владельца": "Условия", "ответ": failed_condition},
    {"вопрос владельца": "Следующий шаг", "ответ": next_step_text},
])
report_rows = publish_p6("report_rows", int(len(report)), "int")
display(report)

# Ответ коллеге, который посчитал по строкам журнала; его вердикт — наивный тест из K1.
answer_colleague = publish_p6("answer_colleague",
                           (f"Твой тест по строкам говорит «{verdict_naive}», но считает сессии независимыми, а заказ в журнале "
                            f"приписан каждой сессии покупателя — ICC копии "
                           f"{format_number_p6(icc_copy, 'f3')}, дизайн-эффект {format_number_p6(de_unequal, 'f3')}. На перестановках кластеров "
                           f"такой тест ошибается в {format_number_p6(fpr_naive_copy, 'pct1')} случаев при α = {format_number_p6(alpha, 'pct1')}. "
                           f"С кластерной SE p = {format_number_p6(p_cr1, 'p3')}, перестановочный p = {format_number_p6(p_perm, 'p3')}, "
                           f"на пользователях p = {format_number_p6(p_user, 'p3')}; по контрольной метрике {ni_verdict}. Решение: "
                           f"{format_number_p6(decision_code, 'decision')}"), "str")
print(f"K2: перестановочный p = {format_number_p6(p_perm, 'p3')} ({format_number_p6(n_extreme, 'int')} из {format_number_p6(perm_repeats, 'int')}), "
      f"интервал [{format_number_p6(ci_perm[0], 'pp2')}; {format_number_p6(ci_perm[1], 'pp2')}]; контрольная метрика: {ni_verdict} "
      f"(верхняя граница {format_number_p6(ni_upper, 'pp2')}); решение — {format_number_p6(decision_code, 'decision')}")
