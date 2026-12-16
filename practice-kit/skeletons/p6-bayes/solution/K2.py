"""Эталон шага K2 «Картины для продакта: апостериоры и потери против порога» — каркас p6-bayes, тип шага present.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: счётчики и чувствительность (A1), таблицы апостериоров и потерь (K1).
Артефакт: таблица апостериоров, таблица «потери против порога» по срезам и приорам и две сетки плотностей
(ранний и итоговый срезы, плоский приор) — по ним студент рисует графики в рабочей ячейке; сам каркас
графиков не рисует.
Инструменты: posterior_grid, beta_pdf, simpson.
Проверки: check/K2.py — posterior_table_matches_key, loss_picture_matches_key.
"""
NUMBERS = (
    "grid_points",
    "grid_lo_early",
    "grid_hi_early",
    "grid_lo_final",
    "grid_hi_final",
    "mass_early_a",
    "mass_final_b",
    "loss_ratio_max_early",
    "loss_ratio_min_final",
)

# ---- Картина 1: апостериоры групп (плоский приор) на обоих срезах — одна таблица и сетки плотностей.
picture_posterior = posterior_table.copy()
interval_text = []
for i in range(len(picture_posterior)):
    interval_text.append(f"[{picture_posterior['нижняя граница'].iloc[i]:.5f}; {picture_posterior['верхняя граница'].iloc[i]:.5f}]")
picture_posterior = picture_posterior.assign(интервал=interval_text)
picture_posterior = picture_posterior.drop(columns=["нижняя граница", "верхняя граница"])
grid_rows = []
grids = {}
for slice_name, n_a, x_a, n_b, x_b in SLICES:
    y = posterior_grid(1.0 + x_a, 1.0 + n_a - x_a, 1.0 + x_b, 1.0 + n_b - x_b)
    grids[slice_name] = y
    for j in range(len(y)):
        grid_rows.append({
            "срез": slice_name, "конверсия": float(y[j]),
            "плотность A": float(beta_pdf(y[j:j + 1], 1.0 + x_a, 1.0 + n_a - x_a)[0]),
            "плотность B": float(beta_pdf(y[j:j + 1], 1.0 + x_b, 1.0 + n_b - x_b)[0]),
        })
density_grid = pd.DataFrame(grid_rows)
grid_points = publish("grid_points", len(grids["ранний"]), "int")
grid_lo_early = publish("grid_lo_early", float(grids["ранний"][0]), "pct2")
grid_hi_early = publish("grid_hi_early", float(grids["ранний"][-1]), "pct2")
grid_lo_final = publish("grid_lo_final", float(grids["итоговый"][0]), "pct2")
grid_hi_final = publish("grid_hi_final", float(grids["итоговый"][-1]), "pct2")
mass_early_a = publish("mass_early_a", simpson(grids["ранний"], beta_pdf(grids["ранний"], 1.0 + x_early_a, 1.0 + n_early_a - x_early_a)), "f6")
mass_final_b = publish("mass_final_b", simpson(grids["итоговый"], beta_pdf(grids["итоговый"], 1.0 + x_final_b, 1.0 + n_final_b - x_final_b)), "f6")

# ---- Картина 2: потери против порога — все приоры и оба среза на одной шкале «доля от порога»; порог — единица.
loss_picture = sens_table[["срез", "приор", "P(B > A) точно", "потери L(B)", "потери, ₽", "доля от порога", "решение"]].copy()
loss_picture["порог"] = 1.0
ratio_early = loss_picture.loc[loss_picture["срез"] == "ранний", "доля от порога"]
ratio_final = loss_picture.loc[loss_picture["срез"] == "итоговый", "доля от порога"]
loss_ratio_max_early = publish("loss_ratio_max_early", float(ratio_early.max()), "f2")
loss_ratio_min_final = publish("loss_ratio_min_final", float(ratio_final.min()), "f2")

# Для печати — те же форматы реестра, что в плейсхолдерах разбора; числовая таблица остаётся для проверок и графика
loss_picture_text = loss_picture.copy()
for column, fmt in (("P(B > A) точно", "f4"), ("потери L(B)", "pp5"), ("потери, ₽", "int"), ("доля от порога", "f2")):
    texts = []
    for value in loss_picture[column]:
        texts.append(format_number(value, fmt))
    loss_picture_text[column] = texts
print(f"K2: сетка по {format_number(grid_points, 'int')} точкам; масса плотности A на раннем срезе {format_number(mass_early_a, 'f6')}, "
      f"B на итоговом {format_number(mass_final_b, 'f6')}; потери в долях порога: ранний срез до {format_number(loss_ratio_max_early, 'f2')}, "
      f"итоговый от {format_number(loss_ratio_min_final, 'f2')}")
print(loss_picture_text.to_string(index=False))
print(f"density_grid: {format_number(len(density_grid), 'int')} точек сетки ({format_number(grid_points, 'int')} на срез) — таблица для графиков плотностей")
picture_posterior
