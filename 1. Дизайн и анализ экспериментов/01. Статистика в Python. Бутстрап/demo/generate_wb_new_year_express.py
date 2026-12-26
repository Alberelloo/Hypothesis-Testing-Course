"""Служебный генератор синтетических данных для мини-демо «Новогодний экспресс» (лекция 01).

Создаёт `demo/wb_new_year_express_daily.csv` — 120 дней (2025-09-22 … 2026-01-19) плюс одна
намеренно дублирующаяся строка: `pre` = 84 дня (2025-09-22…2025-12-14), `activity` = 22 дня
(2025-12-15…2026-01-05), `post` = 14 дней (2026-01-06…2026-01-19).

Baseline-модель: тренд + день недели + праздничный календарь, обучается только на `pre`.
`dau_cf`/`d7_cf` — её значения: на `pre` — fitted, на `activity`/`post` — forecast.

Дефекты выгрузки (намеренно, для запроса 1 демо):
- одна полностью дублирующаяся строка в `pre`;
- одно пропущенное значение `dau` в `pre`;
- один выраженный выброс `dau` в `pre`.

У `d7` последние 7 дат — NaN: семидневное окно возврата для этих когорт не закрылось.
Запуск из папки лекции 01: `python demo/generate_wb_new_year_express.py`.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 2026
LIFT_DAU = 0.05          # положительный сдвиг DAU в activity относительно baseline
LIFT_D7 = 0.008          # сдвиг D7 в activity (0.8 п.п.)
HOLIDAY_START = pd.Timestamp("2025-12-28")
HOLIDAY_END = pd.Timestamp("2026-01-10")
# Праздничный календарь — экзогенная поправка baseline (её нельзя оценить по pre: праздников там нет).
HOLIDAY_UPLIFT_DAU = 0.10
HOLIDAY_UPLIFT_D7 = 0.012


def _features(dates: pd.DatetimeIndex) -> np.ndarray:
    t = np.arange(len(dates), dtype=float)
    wd = dates.day_of_week.to_numpy()
    holiday = np.asarray((dates >= HOLIDAY_START) & (dates <= HOLIDAY_END), dtype=float)
    cols = [np.ones(len(dates)), t, holiday]
    for k in range(6):                       # дамми дня недели: база — понедельник
        cols.append((wd == k + 1).astype(float))
    return np.column_stack(cols)


def _fit(y: np.ndarray, x: np.ndarray) -> np.ndarray:
    return np.linalg.lstsq(x, y, rcond=None)[0]


def main(out_path: Path | None = None) -> None:
    rng = np.random.default_rng(SEED)
    dates = pd.date_range("2025-09-22", "2026-01-19", freq="D")
    period = np.where(dates < pd.Timestamp("2025-12-15"), "pre",
                      np.where(dates <= pd.Timestamp("2026-01-05"), "activity", "post"))

    x = _features(dates)
    pre_mask = period == "pre"
    idx = np.where(pre_mask)[0]
    weekend = np.asarray(dates.day_of_week >= 5, dtype=float)
    holiday = np.asarray((dates >= HOLIDAY_START) & (dates <= HOLIDAY_END), dtype=float)

    # --- baseline-модель DAU: лог-линейная (тренд + день недели + праздники), обучаем только на pre ---
    base_dau = 900_000.0 * (1.0 + 0.0025 * np.arange(len(dates), dtype=float) / 84.0) * (1.0 + 0.06 * weekend)
    dau_cf = np.exp(x @ _fit(np.log(base_dau[idx]), x[idx])) * (1.0 + HOLIDAY_UPLIFT_DAU * holiday)

    # --- baseline-модель D7: линейная (тренд + день недели + праздники), обучаем только на pre ---
    base_d7 = 0.30 + 0.0004 * np.arange(len(dates), dtype=float) / 84.0 - 0.020 * weekend
    d7_cf = x @ _fit(base_d7[idx], x[idx]) + HOLIDAY_UPLIFT_D7 * holiday

    # --- фактические значения ---
    dau_noise = rng.normal(0.0, 0.015, len(dates))        # относительный шум DAU
    d7_noise = rng.normal(0.0, 0.006, len(dates))         # абсолютный шум D7
    dau = dau_cf * (1.0 + dau_noise)
    d7 = d7_cf + d7_noise
    act = period == "activity"
    dau[act] = dau[act] * (1.0 + LIFT_DAU)                # понятный положительный lift в activity
    d7[act] = d7[act] + LIFT_D7
    post = period == "post"
    dau[post] = dau_cf[post] * (1.0 + dau_noise[post])
    d7[post] = d7_cf[post] + d7_noise[post]

    # --- дефекты выгрузки: пропуск dau и выброс (только pre) ---
    miss_day = 41                                           # 2025-11-02
    spike_day = 55                                          # 2025-11-16
    dau[spike_day] = dau_cf[spike_day] * 1.55               # выраженный выброс

    # --- D7 последних 7 дат: окно не закрылось ---
    d7[-7:] = np.nan
    d7 = np.clip(d7, 0.0, 1.0)

    dau_rounded = np.round(dau)
    dau_rounded[miss_day] = np.nan
    df = pd.DataFrame({
        "date": dates.strftime("%Y-%m-%d"),
        "period": period,
        "dau": pd.array(dau_rounded, dtype="Int64"),
        "dau_cf": np.round(dau_cf, 1),
        "d7": np.round(d7, 5),
        "d7_cf": np.round(d7_cf, 5),
        "d7_cohort_n": np.round(dau).astype(int),
    })
    # полностью дублирующаяся строка в pre (2025-10-15, индекс 23)
    dup_day = 23
    df = pd.concat([df.iloc[: dup_day + 1], df.iloc[[dup_day]], df.iloc[dup_day + 1:]], ignore_index=True)

    out_path = out_path or (Path(__file__).resolve().parent / "wb_new_year_express_daily.csv")
    df.to_csv(out_path, index=False, encoding="utf-8")
    print(f"записан {out_path}: {df.shape[0]} строк (из них 1 дубль), колонки {list(df.columns)}")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
