"""Эталон шага K2 «Отчёт владельцу: плотности, потери против порога, ответ коллеге» — каркас p5-bayes, тип present.

Входы: апостериоры, потери и решение K1/A1 (числа без повторного округления), инструменты каркаса.
Артефакт: две таблицы для владельца (апостериоры и решение; потери по приорам), сетка плотностей и коэффициент
перекрытия на двух срезах, фигура 1 × 3 (плотности раннего среза, плотности момента решения, потери в долях порога
против линии порога), чтение фигуры и ответ коллеге.
Части `# %%` — ячейки teacher-ноутбука; проверки — check/K2.py (исполняются на сборке).
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

# %% Две таблицы для владельца: что с конверсией и что с деньгами

NUMBERS = (
    "overlap_early", "overlap_final", "overlap_narrowing", "density_grid_points", "density_x_lo", "density_x_hi",
    "mean_gap_early", "mean_gap_final", "figure_panels", "figure_rows", "figure_cols", "loss_points",
    "owner_rows", "answer_colleague", "decision_short",
)

# Владелец читает две таблицы: «что с конверсией» (апостериоры при плоском приоре и вероятность превосходства) и
# «что с деньгами и решением» (потери по приорам, второе условие, итог). Числа — из K1/A1, без нового округления.
owner_conversion = pd.DataFrame([
    {"срез": "ранний (день {})".format(format_number(early_day, "int")),
     "конверсия A": f"{format_number(post_mean_early_a, 'pct2')} (интервал {format_number(post_ci_early_a, 'ci:pct2')})",
     "конверсия B": f"{format_number(post_mean_early_b, 'pct2')} (интервал {format_number(post_ci_early_b, 'ci:pct2')})",
     "P(B > A) при плоском приоре": format_number(p_early_flat, "f4"),
     "частотный тест (двустороннее p)": f"z = {format_number(z_early, 'f2')}, p = {format_number(p_two_early, 'p3')} — {freq_verdict_early}"},
    {"срез": "момент решения (день {})".format(format_number(decision_day, "int")),
     "конверсия A": f"{format_number(post_mean_final_a, 'pct2')} (интервал {format_number(post_ci_final_a, 'ci:pct2')})",
     "конверсия B": f"{format_number(post_mean_final_b, 'pct2')} (интервал {format_number(post_ci_final_b, 'ci:pct2')})",
     "P(B > A) при плоском приоре": format_number(p_final_flat, "f4"),
     "частотный тест (двустороннее p)": f"z = {format_number(z_final, 'f2')}, p = {format_number(p_two_final, 'p3')} — {freq_verdict_final}"},
])
owner_money = sens_table.copy()
owner_money["P(B > A)"] = [format_number(r["p_exact"], "f4") for r in sens.values()]
owner_money = owner_money[["срез", "приор", "P(B > A)", "потери L(B)", "потери, ₽", "доля от порога", "решение по правилу потерь"]]
decision_short = publish("decision_short", f"{format_number(decision_code, 'decision')}: {failed_condition}", "str")
owner_rows = publish("owner_rows", len(owner_conversion) + len(owner_money), "int")
print(f"K2: решение для владельца — {decision_short}")
display(owner_conversion)
display(owner_money)
display(decision_box)

# %% Сетки плотностей и перекрытие: ранний срез против момента решения

# Плотности — апостериорные Beta(1 + x, 1 + n − x) при плоском приоре на общей сетке конверсии; перекрытие — интеграл
# минимума двух плотностей (доля «общей» площади, от нуля до единицы): с объёмом плотности сжимаются и перекрытие убывает.
# Это те же числа K1, увиденные глазами, а не новый расчёт.
density_grid_points = publish("density_grid_points", 1201, "int")
density_x_lo = publish("density_x_lo", float(early_post.loc["A", "нижняя граница"]) - 3.0 * post_sd_early_a, "pct1")
density_x_hi = publish("density_x_hi", float(early_post.loc["B", "верхняя граница"]) + 3.0 * post_sd_early_b, "pct1")
density_step = (density_x_hi - density_x_lo) / (density_grid_points - 1)
x_grid = np.array([density_x_lo + i * density_step for i in range(density_grid_points)])
dens = {}
for slice_name in ("ранний", "момент решения"):
    n_a, x_a, n_b, x_b = next(s[1:] for s in SLICES if s[0] == slice_name)
    for group, n_g, x_g in (("A", n_a, x_a), ("B", n_b, x_b)):
        dens[(slice_name, group)] = np.array([beta_pdf(x, 1.0 + x_g, 1.0 + n_g - x_g) for x in x_grid])
overlap_early = publish("overlap_early", simpson(x_grid, np.minimum(dens[("ранний", "A")], dens[("ранний", "B")])), "f3")
overlap_final = publish("overlap_final", simpson(x_grid, np.minimum(dens[("момент решения", "A")], dens[("момент решения", "B")])), "f3")
overlap_narrowing = publish("overlap_narrowing", overlap_early / overlap_final, "f1")
mean_gap_early = publish("mean_gap_early", post_mean_early_b - post_mean_early_a, "pp2")
mean_gap_final = publish("mean_gap_final", post_mean_final_b - post_mean_final_a, "pp2")
print(f"K2: перекрытие плотностей — ранний срез {format_number(overlap_early, 'f3')}, момент решения {format_number(overlap_final, 'f3')} "
      f"(в {format_number(overlap_narrowing, 'f1')} раза меньше); расстояние между средними {format_number(mean_gap_early, 'pp2')} → "
      f"{format_number(mean_gap_final, 'pp2')} при sd {format_number(post_sd_early_b, 'pp3')} → {format_number(post_sd_final_b, 'pp3')}")

# %% Фигура 1 × 3: плотности на двух срезах и потери против порога

# Слева и в центре — архетип «две плотности и зона перекрытия» (visual-design): оси «θ» и «плотность», зона перекрытия
# серым, средние — вертикальными пунктирами; справа — потери в долях порога против линии порога, логарифмическая шкала
# подписана явно. Все числа на фигуре — из тетради шагов D1–K1; matplotlib только рисует.
fig, axes = plt.subplots(1, 3, figsize=(18.0, 6.0))
fig.patch.set_facecolor("white")
x_pct = x_grid * 100.0
def overlap_word(overlap):
    return "перекрытие" if overlap >= 0.1 else "разделились"


titles = {"ранний": f"Ранний срез (день {format_number(early_day, 'int')}): {overlap_word(overlap_early)}, P(B > A) = {format_number(p_early_flat, 'f4')}",
          "момент решения": f"Момент решения (день {format_number(decision_day, 'int')}): {overlap_word(overlap_final)}, P(B > A) = {format_number(p_final_flat, 'f4')}"}
means = {("ранний", "A"): post_mean_early_a, ("ранний", "B"): post_mean_early_b,
         ("момент решения", "A"): post_mean_final_a, ("момент решения", "B"): post_mean_final_b}
for ax, slice_name in zip(axes[:2], ("ранний", "момент решения")):
    ax.set_facecolor("white")
    ax.fill_between(x_pct, np.minimum(dens[(slice_name, "A")], dens[(slice_name, "B")]), color="0.75", alpha=0.7, linewidth=0,
                    label="зона перекрытия")
    ax.plot(x_pct, dens[(slice_name, "A")], color="tab:blue", linewidth=2.0, linestyle="-", label="A: апостериорная плотность θ_A")
    ax.plot(x_pct, dens[(slice_name, "B")], color="tab:orange", linewidth=2.0, linestyle="--", label="B: апостериорная плотность θ_B")
    ax.axvline(means[(slice_name, "A")] * 100.0, color="tab:blue", linestyle=":", linewidth=1.2)
    ax.axvline(means[(slice_name, "B")] * 100.0, color="tab:orange", linestyle=":", linewidth=1.2)
    ax.annotate(f"среднее B − A = {format_number(mean_gap_early if slice_name == 'ранний' else mean_gap_final, 'pp2')}",
                xy=(means[(slice_name, "B")] * 100.0, float(dens[(slice_name, "B")].max())), xytext=(8, 0), textcoords="offset points",
                fontsize=9, color="tab:orange", va="center")
    ax.set_xlabel("конверсия θ: доля пользователей с заказом, %")
    ax.set_ylabel("плотность апостериорного распределения θ")
    ax.set_title(titles[slice_name], fontsize=11, loc="left")
    ax.grid(True, alpha=0.3)
    ax.set_xlim(float(density_x_lo) * 100.0, float(density_x_hi) * 100.0)
axes[0].text(0.0, -0.19, "Свойство модели, не константа: плотности — апостериоры при плоском приоре; потери — при приорах плана",
             transform=axes[0].transAxes, ha="left", va="top", fontsize=9, color="0.35", gid="stamp-assumption")

# Справа: потери L(B) в долях порога плана — точка на каждый «срез × приор»; линия порога = 1; логарифмическая шкала
ax = axes[2]
ax.set_facecolor("white")
slice_color = {"ранний": "tab:red", "момент решения": "tab:green"}
prior_marker = {"плоский": "o", "слабый": "s", "сильный": "^"}
prior_offset = {"плоский": -0.18, "слабый": 0.0, "сильный": 0.18}
slice_y = {"ранний": 1.0, "момент решения": 0.0}
loss_points = publish("loss_points", len(SLICES) * len(PRIORS), "int")
for slice_name in ("ранний", "момент решения"):
    for prior_name in PRIORS:
        ratio = sens[(slice_name, prior_name)]["ratio"]
        ax.plot([ratio], [slice_y[slice_name] + prior_offset[prior_name]], marker=prior_marker[prior_name], color=slice_color[slice_name],
                linestyle="none", markersize=9, label=f"{'ранний срез' if slice_name == 'ранний' else 'момент решения'} · {prior_name} приор",
                gid=f"loss-point-{SLICE_EN[slice_name]}-{prior_name}")
        ax.annotate(format_number(ratio, "f2"), xy=(ratio, slice_y[slice_name] + prior_offset[prior_name]), xytext=(7, 0),
                    textcoords="offset points", fontsize=9, color=slice_color[slice_name], va="center")
ax.axvline(1.0, color="0.35", linestyle="--", linewidth=1.5, label="порог плана")
ax.set_xscale("log")
ratios_all = [r["ratio"] for r in sens.values()]
ax.set_xlim(min(ratios_all) / 2.5, max(ratios_all) * 3.0)
ax.set_yticks([1.0, 0.0])
ax.set_yticklabels(["ранний срез", "момент решения"], fontsize=10)
ax.set_xlabel("ожидаемые потери L(B) в долях порога плана (лог. шкала)")
ax.set_title(f"Потери против порога {format_number(eps_rub, 'int')} ₽: слева от линии — запускать", fontsize=11, loc="left")
ax.grid(True, axis="x", alpha=0.3)
figure_panels = publish("figure_panels", int(len(fig.axes)), "int")
figure_rows = publish("figure_rows", 1, "int")
figure_cols = publish("figure_cols", 3, "int")

handles = [Line2D([0], [0], color="tab:blue", linewidth=2.0, label="A: апостериорная плотность θ_A"),
           Line2D([0], [0], color="tab:orange", linewidth=2.0, linestyle="--", label="B: апостериорная плотность θ_B"),
           Patch(facecolor="0.75", label="зона перекрытия"),
           Line2D([0], [0], marker="o", linestyle="none", color="tab:red", markersize=8, label="ранний срез · плоский приор"),
           Line2D([0], [0], marker="s", linestyle="none", color="tab:red", markersize=8, label="ранний срез · слабый приор"),
           Line2D([0], [0], marker="^", linestyle="none", color="tab:red", markersize=8, label="ранний срез · сильный приор"),
           Line2D([0], [0], marker="o", linestyle="none", color="tab:green", markersize=8, label="момент решения · плоский приор"),
           Line2D([0], [0], marker="s", linestyle="none", color="tab:green", markersize=8, label="момент решения · слабый приор"),
           Line2D([0], [0], marker="^", linestyle="none", color="tab:green", markersize=8, label="момент решения · сильный приор"),
           Line2D([0], [0], color="0.35", linestyle="--", linewidth=1.5, label=f"порог плана: потери = {format_number(eps_rub, 'int')} ₽")]
fig.suptitle(f"Плотности сжались к моменту решения; потери при плоском приоре — {format_number(loss_ratio_early, 'f2')} и "
             f"{format_number(loss_ratio_final, 'f2')} порога; итог решают оба условия плана", fontsize=14, y=0.995)
fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 0.96), ncol=5, frameon=False, fontsize=9)
fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.90])
plt.show()

# %% Чтение фигуры и ответ коллеге

# Чтение: три вопроса владельца к фигуре — «насколько уверенно B впереди», «сколько стоит ошибка», «что мешало катить».
# Ответ коллеге: его правило читает левую и среднюю панели (кто впереди), но не правую (сколько стоит ошибка) и не
# видит контрольную метрику — на раннем срезе оно может катить B при потерях выше порога.
reading = pd.DataFrame([
    {"вопрос к фигуре": "насколько уверенно B впереди?", "ответ": f"перекрытие плотностей {format_number(overlap_early, 'f3')} на раннем срезе против "
                                                                  f"{format_number(overlap_final, 'f3')} на моменте решения; P(B > A) {format_number(p_early_flat, 'f4')} → {format_number(p_final_flat, 'f4')}"},
    {"вопрос к фигуре": "сколько стоит ошибка, если B на самом деле не лучше?", "ответ": f"{format_number(loss_rub_early, 'int')} ₽ = {format_number(loss_ratio_early, 'f2')} порога на раннем срезе против "
                                                                                      f"{format_number(loss_rub_final, 'int')} ₽ = {format_number(loss_ratio_final, 'f2')} порога на моменте решения при любом приоре"},
    {"вопрос к фигуре": "что решило итог на моменте решения?", "ответ": f"первое условие: {decision_final}; {ni_text} — {format_number(decision_code, 'decision')}"},
    {"вопрос к фигуре": "правило коллеги на раннем срезе?", "ответ": f"P(B > A) {format_number(p_early_flat, 'f4')} против порога {format_number(colleague_threshold, 'f2')} — {colleague_rule_early}; "
                                                                  f"правило потерь: {decision_early}"},
])
answer_colleague = publish("answer_colleague", f"На раннем срезе P(B > A) {format_number(p_early_flat, 'f4')} {'выше' if p_early_flat > colleague_threshold else 'не выше'} "
                            f"порога {format_number(colleague_threshold, 'f2')}, потери {format_number(loss_rub_early, 'int')} ₽ = {format_number(loss_ratio_early, 'f2')} порога плана — "
                            f"{'катить нельзя: правило «кто впереди» не отвечает «сколько стоит ошибка»' if loss_rub_early >= eps_rub else 'по потерям срез проходит, но решение принимает только момент решения'}; "
                            f"на моменте решения потери {format_number(loss_rub_final, 'int')} ₽, неухудшение по контрольной метрике — {ni_verdict}; "
                            f"итог {format_number(decision_code, 'decision')}", "str")
display(reading)
print(f"K2: коллеге — {answer_colleague}")
