"""Эталон шага K2 «Таблицы и графики для заказчика» — каркас p1-clt-delta, тип шага present.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: оценки, интервалы и p-value (K1); дисперсии отношения по группам (A1); план.
Артефакт: сводная таблица, таблица для графика и фигура 1 × 2 (точка-ДИ по группам для обеих метрик).
Фигура — SVG, собранный чистым Python: библиотеки графиков в сборке практик запрещены (ENV-166).
Инструменты: не требуются.
Проверки: check/K2.py — table_matches_key, figure_two_panels, ci_drawn.
"""
NUMBERS = (
    "table_rows",
    "panels",
    "ci_half_share",
    "ci_half_ratio",
)

summary_table = pd.DataFrame([
    {"метрика": metrics[0]["name"], "единица": metrics[0]["unit"],
     "A": format_number(conv_a, "pct2"), "B": format_number(conv_b, "pct2"),
     "эффект": format_number(conv_effect, "pp2"), "эффект, отн.": format_number(conv_rel, "pct1"),
     "ДИ": format_number((conv_ci_lo, conv_ci_hi), "ci:pp2"), "p-value": format_number(conv_p, "p5")},
    {"метрика": metrics[1]["name"], "единица": metrics[1]["unit"],
     "A": format_number(ratio_a, "f1") + " ₽", "B": format_number(ratio_b, "f1") + " ₽",
     "эффект": format_number(ratio_effect, "f1") + " ₽", "эффект, отн.": format_number(ratio_rel, "pct2"),
     "ДИ": format_number((ratio_ci_lo, ratio_ci_hi), "ci:f1") + " ₽", "p-value": format_number(ratio_p, "p3")},
])

# ---- Точка-ДИ по группам для каждой метрики: доля — нормальный интервал доли, отношение — дельта-метод
share_groups = []
for group, p_hat, n_group in (("A", conv_a, n_a), ("B", conv_b, n_b)):
    half = z_alpha * math.sqrt(p_hat * (1.0 - p_hat) / n_group)
    share_groups.append({"group": group, "point": float(p_hat), "lo": float(p_hat - half), "hi": float(p_hat + half),
                         "label": format_number(p_hat, "pct2") + " " + format_number((p_hat - half, p_hat + half), "ci:pct2")})
ratio_groups = []
for group, r_hat, se_hat in (("A", ratio_a, se_ratio_a), ("B", ratio_b, se_ratio_b)):
    half = z_alpha * se_hat
    ratio_groups.append({"group": group, "point": float(r_hat), "lo": float(r_hat - half), "hi": float(r_hat + half),
                         "label": format_number(r_hat, "f1") + " ₽ " + format_number((r_hat - half, r_hat + half), "ci:f1") + " ₽"})
figure = {"panels": [
    {"title": metrics[0]["name"], "unit": metrics[0]["unit"], "groups": share_groups},
    {"title": metrics[1]["name"], "unit": metrics[1]["unit"], "groups": ratio_groups},
]}

chart_table = pd.DataFrame([
    {"метрика": p["title"], "единица": p["unit"], "группа": g["group"], "точка": g["point"],
     "нижняя граница": g["lo"], "верхняя граница": g["hi"]}
    for p in figure["panels"] for g in p["groups"]
])


def _esc(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _svg_panel(panel, x0, y0, w, h):
    values = [g["lo"] for g in panel["groups"]] + [g["hi"] for g in panel["groups"]]
    vmin, vmax = min(values), max(values)
    pad = (vmax - vmin) * 0.12 or 1.0
    vmin, vmax = vmin - pad, vmax + pad

    def xmap(v):
        return x0 + (v - vmin) / (vmax - vmin) * w

    parts = ['<g class="panel">', f'<text class="title" x="{x0}" y="{y0 - 12}">{_esc(panel["title"])}</text>']
    for i, g in enumerate(panel["groups"]):
        yy = y0 + 26 + i * 30
        parts.append(f'<text class="group" x="{x0 - 16}" y="{yy + 5}">{_esc(g["group"])}</text>')
        parts.append(f'<line class="ci" x1="{xmap(g["lo"]):.2f}" y1="{yy}" x2="{xmap(g["hi"]):.2f}" y2="{yy}"/>')
        parts.append(f'<circle class="point" cx="{xmap(g["point"]):.2f}" cy="{yy}" r="4"/>')
        parts.append(f'<text class="value" x="{x0 + w + 8}" y="{yy + 5}">{_esc(g["label"])}</text>')
    parts.append(f'<text class="axis-label" x="{x0}" y="{y0 + h - 6}">ось: {_esc(panel["unit"])}</text>')
    parts.append("</g>")
    return "\n".join(parts)


figure_svg = "\n".join([
    '<svg width="1120" height="250" class="figure-two-panels">',
    _svg_panel(figure["panels"][0], 70, 30, 280, 180),
    _svg_panel(figure["panels"][1], 600, 30, 280, 180),
    "</svg>",
])

table_rows = publish("table_rows", int(len(summary_table)), "int")
panels = publish("panels", int(len(figure["panels"])), "int")
ci_half_share = publish("ci_half_share", (conv_ci_hi - conv_ci_lo) / 2.0, "pp2")
ci_half_ratio = publish("ci_half_ratio", (ratio_ci_hi - ratio_ci_lo) / 2.0, "f1")

print(f"K2: сводная таблица — {format_number(table_rows, 'int')} строки; фигура — {format_number(panels, 'int')} панели; "
      f"полуширина интервала эффекта доли {format_number(ci_half_share, 'pp2')}, отношения {format_number(ci_half_ratio, 'f1')} ₽")
print(summary_table.to_string(index=False))
print(figure_svg)
summary_table
