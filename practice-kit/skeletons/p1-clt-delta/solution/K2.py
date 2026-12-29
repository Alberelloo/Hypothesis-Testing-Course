"""Эталон шага K2 «Таблица и график для заказчика: три метрики с интервалами» — каркас p1-clt-delta,
тип present.

Входы: оценки, интервалы и p-value (K1); дисперсии отношения по группам (A1); план.
Артефакт: сводная таблица по трём метрикам, таблица для графика и фигура 1 × 3 (точка-интервал по группам).
Фигура — SVG на currentColor: видна в светлой и тёмной теме ноутбука.
Проверки: check/K2.py — table_matches_key, figure_three_panels, ci_drawn.
"""
NUMBERS = (
    "table_rows",
    "panels",
    "ci_half_share",
    "ci_half_reg",
    "ci_half_ratio",
)

summary_table = pd.DataFrame([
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

# ---- Точка-интервал по группам: доля — нормальный интервал доли, отношение — интервал по SE дельта-метода
share_groups = []
for group, p_hat, n_group in (("A", conv_a, n_a), ("B", conv_b, n_b)):
    half = z_alpha * math.sqrt(p_hat * (1.0 - p_hat) / n_group)
    share_groups.append({"group": group, "point": float(p_hat), "lo": float(p_hat - half), "hi": float(p_hat + half),
                         "label": format_number(p_hat, "pct2") + " " + format_number((p_hat - half, p_hat + half), "ci:pct2")})
reg_groups = []
for group, p_hat, n_group in (("A", reg_a, n_a), ("B", reg_b, n_b)):
    half = z_alpha * math.sqrt(p_hat * (1.0 - p_hat) / n_group)
    reg_groups.append({"group": group, "point": float(p_hat), "lo": float(p_hat - half), "hi": float(p_hat + half),
                       "label": format_number(p_hat, "pct2") + " " + format_number((p_hat - half, p_hat + half), "ci:pct2")})
aov_groups = []
for group, r_hat, se_hat in (("A", aov_a, se_ratio_a), ("B", aov_b, se_ratio_b)):
    half = z_alpha * se_hat
    aov_groups.append({"group": group, "point": float(r_hat), "lo": float(r_hat - half), "hi": float(r_hat + half),
                       "label": format_number(r_hat, "f1") + " ₽ " + format_number((r_hat - half, r_hat + half), "ci:f1") + " ₽"})
figure = {"panels": [
    {"title": metrics[0]["name"], "unit": metrics[0]["unit"], "groups": share_groups},
    {"title": metrics[1]["name"], "unit": metrics[1]["unit"], "groups": reg_groups},
    {"title": metrics[2]["name"], "unit": metrics[2]["unit"], "groups": aov_groups},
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
    '<svg width="1750" height="260" class="figure-three-panels" role="img" '
    'aria-label="Три метрики плана: оценки групп A и B с интервалами" style="color: inherit">',
    "<style>.figure-three-panels text{fill:currentColor;font-family:inherit}"
    ".figure-three-panels .ci{stroke:currentColor}"
    ".figure-three-panels .point{fill:currentColor}</style>",
    _svg_panel(figure["panels"][0], 90, 34, 330, 180),
    _svg_panel(figure["panels"][1], 660, 34, 330, 180),
    _svg_panel(figure["panels"][2], 1230, 34, 330, 180),
    "</svg>",
])

table_rows = publish("table_rows", int(len(summary_table)), "int")
panels = publish("panels", int(len(figure["panels"])), "int")
ci_half_share = publish("ci_half_share", (conv_ci_hi - conv_ci_lo) / 2.0, "pp2")
ci_half_reg = publish("ci_half_reg", (reg_upper - reg_effect), "pp2")
ci_half_ratio = publish("ci_half_ratio", (aov_ci_hi - aov_ci_lo) / 2.0, "f1")

print(f"K2: сводная таблица — {format_number(table_rows, 'int')} строки; фигура — {format_number(panels, 'int')} панели; "
      f"полуширина интервала эффекта доли {format_number(ci_half_share, 'pp2')}, guardrail {format_number(ci_half_reg, 'pp2')}, "
      f"отношения {format_number(ci_half_ratio, 'f1')} ₽")
print(summary_table.to_string(index=False))
print(figure_svg)
summary_table
