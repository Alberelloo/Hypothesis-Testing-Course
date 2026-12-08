"""Синтетический Rossmann — ТЕСТОВАЯ синтетика для CI без сети (specs/AI-27.md, решение 4; DL-16).

Это не данные курса и не замена Rossmann: студенты работают с настоящей панелью закреплённой версии, ключи считает
преподаватель на ней же. Синтетика доказывает только работоспособность кода, исполнения ячеек ноутбука и отбора;
доля принятых кандидатов на ней не оценивает долю на Rossmann (другая структура сезонности).

`write(dir, seed, seasonal=True)` пишет `train.csv` и `store.csv` в формате Kaggle — столбцы, которые читают
ноутбук П3 и его генератор: `Store, Date, Sales, Customers, Open` и `Store, StoreType, Assortment,
CompetitionDistance, Promo2` (последние три читает ячейка проверки групп раздела 7). 300 магазинов, даты
2013-01-01…2015-07-31, воскресенье — выходной. У `N_SEASONAL` магазинов повторяющийся летний пик: амплитуда магазина
одна и та же в 2013, 2014 и 2015 годах, поэтому «плацебо год назад показывает рост» воспроизводимо. `seasonal=False`
— та же панель без пика (для негативного теста отбора). У `N_GAPPY` магазинов простой в 2014 году — их отсекает
отбор магазинов ноутбука.
"""
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

N_STORES = 300
N_SEASONAL = 60
N_GAPPY = 5
DATE_START, DATE_END = "2013-01-01", "2015-07-31"
GAP_START, GAP_END = "2014-03-03", "2014-04-27"   # простой: магазин закрыт 8 недель
STORE_TYPES = ("a", "a", "b", "c", "d")
ASSORTMENTS = ("a", "c", "a", "b")
LOG_DAILY_CUSTOMERS = 7.8                           # ≈ 2400 покупателей в день
LOG_CHECK = 2.3                                     # средний чек ≈ 10
SD_STORE_LEVEL, SD_STORE_CHECK = 0.3, 0.1
SD_WEEK, SD_DAY, SD_DAY_CHECK, SD_COMMON = 0.03, 0.05, 0.03, 0.025
AMPLITUDE = (0.08, 0.14)                            # амплитуда летнего пика (лог), своя у магазина
# Форма пика задана календарными датами, а не числами дня года: это форма тестовой синтетики, не калибровка.
# Подъём с 20 апреля до 9 июня, плато до 28 августа, спад до 7 октября (день года — по невисокосному 2013-му).
SEASON_DATES = ("2013-04-20", "2013-06-09", "2013-08-28", "2013-10-07")
RAMP_UP_START, RAMP_UP_END, PLATEAU_END, RAMP_DOWN = (pd.Timestamp(d).day_of_year for d in SEASON_DATES)


def _season_shape(doy):
    up = np.clip((doy - RAMP_UP_START) / (RAMP_UP_END - RAMP_UP_START), 0, 1)
    down = np.clip((RAMP_DOWN - doy) / (RAMP_DOWN - PLATEAU_END), 0, 1)
    s = np.minimum(up, down)
    return s * s * (3 - 2 * s)                      # плавная ступень


def frames(seed, seasonal=True):
    """(train, store) — таблицы в формате Kaggle; train отсортирован как в Kaggle: дата по убыванию, магазин по возрастанию."""
    rng = np.random.default_rng(seed)
    dates = pd.date_range(DATE_START, DATE_END, freq="D")
    stores = np.arange(1, N_STORES + 1)
    n_d, n_s = len(dates), len(stores)
    week = ((dates - dates[0]).days // 7).to_numpy()
    n_w = int(week.max()) + 1

    level = rng.normal(LOG_DAILY_CUSTOMERS, SD_STORE_LEVEL, n_s)
    check = rng.normal(LOG_CHECK, SD_STORE_CHECK, n_s)
    amp = np.zeros(n_s)
    seasonal_idx = rng.choice(n_s, N_SEASONAL, replace=False)
    amp_draw = rng.uniform(*AMPLITUDE, N_SEASONAL)
    if seasonal:
        amp[seasonal_idx] = amp_draw
    season = _season_shape(dates.day_of_year.to_numpy())[:, None] * amp[None, :]

    common = rng.normal(0, SD_COMMON, n_w)[week][:, None]
    weekly_shock = rng.normal(0, SD_WEEK, (n_w, n_s))[week]
    log_cust = level + season + common + weekly_shock + rng.normal(0, SD_DAY, (n_d, n_s))
    log_check = check + rng.normal(0, SD_DAY_CHECK, (n_d, n_s))

    open_ = np.ones((n_d, n_s), dtype=int)
    open_[dates.day_of_week.to_numpy() == 6] = 0
    gappy = rng.choice(np.setdiff1d(np.arange(n_s), seasonal_idx), N_GAPPY, replace=False)
    gap = np.asarray((dates >= GAP_START) & (dates <= GAP_END))
    open_[np.ix_(gap, gappy)] = 0

    customers = np.where(open_ == 1, np.round(np.exp(log_cust)), 0).astype(int)
    sales = np.where(open_ == 1, np.round(np.exp(log_cust + log_check)), 0).astype(int)
    train = pd.DataFrame({
        "Store": np.tile(stores, n_d),
        "Date": np.repeat(dates.strftime("%Y-%m-%d").to_numpy(), n_s),
        "Sales": sales.ravel(),
        "Customers": customers.ravel(),
        "Open": open_.ravel(),
    })
    train = train.iloc[np.lexsort((train["Store"].to_numpy(), -np.repeat(np.arange(n_d), n_s)))]

    distance = np.round(np.exp(rng.normal(7.5, 1.0, n_s)), -1)
    distance[rng.choice(n_s, 3, replace=False)] = np.nan
    store = pd.DataFrame({
        "Store": stores,
        "StoreType": [STORE_TYPES[i % len(STORE_TYPES)] for i in range(n_s)],
        "Assortment": [ASSORTMENTS[i % len(ASSORTMENTS)] for i in range(n_s)],
        "CompetitionDistance": distance,
        "Promo2": rng.integers(0, 2, n_s),
    })
    return train, store


def write(dir, seed, seasonal=True) -> dict:
    """Пишет `train.csv`, `store.csv` в `dir`; → {имя файла: sha256}."""
    out = Path(dir)
    out.mkdir(parents=True, exist_ok=True)
    train, store = frames(seed, seasonal)
    train.to_csv(out / "train.csv", index=False)
    store.to_csv(out / "store.csv", index=False)
    return {name: hashlib.sha256((out / name).read_bytes()).hexdigest() for name in ("train.csv", "store.csv")}
