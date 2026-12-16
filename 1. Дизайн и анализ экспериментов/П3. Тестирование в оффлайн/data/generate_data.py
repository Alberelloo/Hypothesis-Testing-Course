"""
Генератор данных семинара П3 «Тестирование в оффлайн» — синтетическая сеть дрогери-магазинов
(specs/ENV-37.md, задача ENV-37d; ADR 0043 D10).

Раньше история продаж бралась из открытого датасета Rossmann Store Sales (Kaggle), а генератор только
выбирал магазины пилота. Теперь вся панель синтетическая: магазины с паспортом, дневные продажи
и покупатели, сезоны сети, пропуски данных — порождаются здесь, без сети и внешних файлов.
Калибровочные цели — агрегаты того датасета (масштаб выручки, сезонность, доли форматов, доля
выбывших магазинов); ни одна строка реальных продаж в генератор не входит. Учебный смысл сохранён:
оффлайн A/B на магазинах, DiD и ловушки (единица анализа, неслучайный список директора, перекос
по форматам, нехватка товара).

Модель (логарифмы; t — неделя, i — магазин, d — день):

    y_id   = W_it + dow_d + e_id + c_id                       дневной логарифм выручки
    W_it   = L_i + S_t + (A_i + U_i,год) · g_t + E_it + R_it + eps_it     недельный уровень
    L_i    ~ N(mu_формат, LEVEL_SD²)      уровень магазина (различия между магазинами)
    S_t    сезон сети (предновогодний пик, январь, Пасха, лето) + тренд + промо через неделю + шум
    g_t    профиль сезона «летника» относительно зимы (0 зимой, 0.45 в марте–апреле, 1 в мае–августе);
           A_i — сила сезона у магазина, коррелированная с его уровнем (SUMMER_LEVEL_RHO = 0.7: крупные
           магазины чаще «летники», поэтому список директора — одновременно крупные и сезонные), U_i,год ~
           ~ N(0, SUMMER_YEAR_SD²) — колебание сезонной силы год к году (отсюда возврат к среднему в списке
           директора: отбор шёл по лету 2013)
    E_it   ежегодный локальный пик магазина (своя неделя года; отсюда «лидеры роста» повторяются)
    R_it   случайное блуждание магазина — медленный дрейф, который не усредняется (полка MDE)
    eps_it недельный шум магазина
    e_id, c_id   дневной шум трафика и чека (чек точнее: его шум меньше)

Легенда пилота строится по прежним правилам (самопроверка C0–C3): список директора — 40 магазинов
с самым сильным летним пиком 2013 года; пул первой волны — 60 магазинов формата a и 20 прочих;
нехватка товара — в трети самых крупных магазинов пула. Истинные эффекты — TRUE_PARAMS (не менялись).

Файлы (схема practice-data/1, specs/ENV-37 §A–E):
    sales.csv        панель магазин-день, только открытые дни: store_id, date, revenue_rub, customers
    stores.csv       паспорт магазина и лёгенда пула: store_id, store_type, assortment,
                     competition_distance, promo2, in_pool, business_list
    truth_pilot.csv  ключ истины длинным форматом: scope, key, value, kind, unit
    manifest.json    practice-data/1: data_seed, grain, строки и sha256 таблиц

Два запуска дают байт-в-байт одинаковые файлы (seed 2042). Выручка — в денежных единицах сети
(колонка `revenue_rub` по словарю схемы), числа округлены: выручка — до копейки, покупатели — целые.

Запуск: python generate_data.py [--out DIR] [--seed N]   (по умолчанию — папка скрипта и SEED; перезаписывает файлы)
"""

import argparse
import csv
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np

_ROOT = Path(__file__).resolve().parents[3]
if str(_ROOT / "env") not in sys.path:
    sys.path.insert(0, str(_ROOT / "env"))
import schema  # noqa: E402  (env/schema.py: манифест practice-data/1, specs/ENV-37 §E)

SEED = 2042
DATA_START, DATA_END = "2013-01-07", "2015-07-26"   # 133 полные недели с понедельника
N_WEEKS, N_STORES = 133, 1115
WAVE1_START, WAVE2_START = "2015-02-02", "2015-05-04"
PRE_WEEKS, POST_WEEKS = 12, 6
POOL_FORMAT_A, POOL_OTHER = 60, 20                  # формат a чаще подходит под зону
BUSINESS_SIZE = 40
STOCKOUT_SHARE = 1 / 3                              # товар заканчивается в самых крупных магазинах

TRUE_PARAMS = {
    "check_uplift_a": 0.050,         # средний чек в формате a
    "check_uplift_other": 0.025,     # средний чек в остальных форматах
    "traffic_uplift": -0.012,        # часть покупателей раздражает консультант
    "store_noise": 0.010,            # разброс эффекта между магазинами
}

# ---- паспорт сети (калибровка: Rossmann — 602/348/148/17 форматов, 855 магазинов без дыр) ----
FORMATS = ("a", "d", "c", "b")
FORMAT_P = (0.54, 0.31, 0.14, 0.01)
LEVEL_BY_FORMAT = {"a": 0.0, "d": -0.06, "c": -0.12, "b": 0.10}   # формат a крупнее остальных
LEVEL_MEAN = 8.82                   # логарифм среднедневной выручки магазина формата a (подобран:
LEVEL_SD = 0.32                     #   средняя неделя магазина пула до пилота ≈ 43.6 тыс.)
ASSORTMENTS = ("a", "c", "b")
ASSORTMENT_P = {"a": (0.72, 0.28, 0.0), "d": (0.85, 0.15, 0.0), "c": (0.55, 0.45, 0.0), "b": (0.0, 0.0, 1.0)}
COMPETITION_MEDIAN, COMPETITION_SIGMA = 2300, 1.1     # дистанция до конкурента, м (lognormal)
PROMO2_P = 0.5
AVG_CHECK_LOG, AVG_CHECK_SD = np.log(9.1), 0.12       # средний чек магазина, денежных единиц

# ---- пропуски данных: 260 магазинов не проходят отбор, остаётся 855 ----
N_NO_DATA_2014 = 180                # нет данных 2014-07-28 … 2015-01-25 (26 недель)
N_RENOVATION = 79                   # ремонт 2–4 недели: открыто 1–3 дня в неделю
GAP_STORE = 13                      # магазин 13: нет данных полгода
HOLIDAYS = ("01-01", "01-07", "03-08", "05-01", "12-25", "12-26")   # выходные всей сети (ММ-ДД)

# ---- динамика ----
COMMON_SHOCK_SD = 0.11              # сетевой шум недели
PROMO_AMP = 0.12                    # промо через неделю: ±12% к уровню
SUMMER_AMP_SD, SUMMER_YEAR_SD = 0.05, 0.03   # разброс DiD случайного окна 40+40 за 6 недель ≈ 1.1% (ячейка 37)
SUMMER_LEVEL_RHO = 0.7              # связь силы сезона с уровнем магазина: крупные магазины чаще «летники»
                                    # (отсюда список директора виден против случайного контроля по уровню продаж)
EVENT_AMP_SD = 0.10                 # ежегодный локальный пик магазина
DRIFT_SD = 0.008                    # шаг случайного блуждания магазина (медленный дрейф)
WEEK_NOISE_SD = 0.045               # недельный шум магазина
DOW_LOG_REV = (0.165, 0.028, -0.015, -0.006, 0.043, -0.184)      # пн…сб, лог-выручка (Rossmann)
DOW_LOG_CUST = (0.072, -0.036, -0.070, -0.047, -0.007, -0.218)   # пн…сб, лог-трафик
DAY_CUST_SD, DAY_CHECK_SD = 0.11, 0.05                          # дневной шум трафика и чека

GRAIN = {"sales.csv": "panel", "stores.csv": "legend", "truth_pilot.csv": "truth"}
TRUTH_META = {                      # ключ истины → (kind, unit) из закрытых списков §D
    "traffic_uplift": ("param", "доля"), "check_uplift": ("param", "доля"),
    "stockout_if_treated": ("param", "—"),
    "check_uplift_a": ("param", "доля"), "check_uplift_other": ("param", "доля"),
    "traffic_uplift_mean": ("param", "доля"), "store_noise": ("param", "доля"),
    "start_date": ("param", "date"), "wave2_start": ("param", "date"), "seed": ("seed", "—"),
}


def _week_of_year(day: date) -> float:
    """Неделя года 0…52 (непрерывная) для круговых сезонных функций."""
    return (day.timetuple().tm_yday - 1) / 7.0


def _bump(w, center, width):
    """Круговой гауссов бамп: 1 в `center` недели года, спадает с шириной `width` недель."""
    dist = np.abs(np.asarray(w, dtype=float) - center)
    dist = np.minimum(dist, 52.18 - dist)
    return np.exp(-(dist ** 2) / (2 * width ** 2))


def network_week(weeks, rng):
    """S_t: общий для всех магазинов лог-эффект недели — сезон, тренд, промо и шум сети."""
    w = np.array([_week_of_year(d) for d in weeks])
    season = (0.28 * _bump(w, 50.5, 1.5) - 0.22 * _bump(w, 2.0, 2.0)
              + 0.08 * _bump(w, 15.0, 1.0) - 0.05 * _bump(w, 31.0, 5.0))
    trend = 0.02 * np.arange(len(weeks)) / 52.18
    promo = PROMO_AMP * np.where(np.arange(len(weeks)) % 2 == 0, 1.0, -1.0)
    return season + trend + promo + rng.normal(0, COMMON_SHOCK_SD, len(weeks))


def summer_profile(weeks):
    """g_t: профиль сезона магазина-«летника» относительно зимы: 0 до 8-й недели года, 0.45 к 13-й
    (март–апрель), 1 к 22-й (май–июнь) и до 34-й, спад к 38-й. Отбор директора шёл по пику июля–августа,
    но такие магазины уже заметно выше зимы в марте–апреле (плацебо второй волны положительно)."""
    w = np.array([_week_of_year(d) for d in weeks])
    up = 0.45 * np.clip((w - 8) / 5, 0, 1) + 0.55 * np.clip((w - 13) / 9, 0, 1)
    return up * np.clip((38 - w) / 4, 0, 1)


def calendar():
    """(weeks, day_str, dow, is_holiday): 133 недель × 7 дней, `dow` 0 = понедельник."""
    start = date.fromisoformat(DATA_START)
    weeks, day_str, dow, holiday = [], [], [], []
    for t in range(N_WEEKS):
        monday = start + timedelta(days=7 * t)
        weeks.append(monday)
        row_str, row_dow, row_hol = [], [], []
        for d in range(7):
            day = monday + timedelta(days=d)
            row_str.append(day.isoformat())
            row_dow.append(d)
            row_hol.append(day.strftime("%m-%d") in HOLIDAYS)
        day_str.append(row_str)
        dow.append(row_dow)
        holiday.append(row_hol)
    return weeks, day_str, np.array(dow), np.array(holiday)


def passport(rng, n=N_STORES):
    """Паспорт сети: формат, ассортимент, конкурент, промо — по одному значению на магазин."""
    fmt_idx = rng.choice(len(FORMATS), n, p=FORMAT_P)
    store_type = np.array(FORMATS)[fmt_idx]
    assortment = np.array([ASSORTMENTS[rng.choice(3, p=ASSORTMENT_P[f])] for f in store_type])
    competition = np.round(rng.lognormal(np.log(COMPETITION_MEDIAN), COMPETITION_SIGMA, n)).astype(int)
    promo2 = (rng.random(n) < PROMO2_P).astype(int)
    return {"store_type": store_type, "assortment": assortment,
            "competition_distance": competition, "promo2": promo2}


def openness(rng):
    """Открыт ли магазин i в день d недели t: (N_WEEKS, 7, N_STORES) bool.

    База: понедельник–суббота, кроме сетевых выходных. Поверх — пропуски данных трёх видов
    (N_NO_DATA_2014 + N_RENOVATION + GAP_STORE магазинов), из-за которых отбор в пул проходят 855.
    """
    weeks, _, _, holiday = calendar()
    open_ = np.ones((N_WEEKS, 7, N_STORES), dtype=bool)
    open_[:, 6, :] = False                                   # воскресенье — выходной всей сети
    open_[holiday] = False
    order = rng.permutation(np.delete(np.arange(N_STORES), GAP_STORE - 1))   # все магазины, кроме 13
    no_data, renovation = order[:N_NO_DATA_2014], order[N_NO_DATA_2014:N_NO_DATA_2014 + N_RENOVATION]
    first = weeks.index(date(2014, 7, 28))
    open_[first:first + 26, :, no_data] = False              # 26 недель без данных (вторая половина 2014)
    for i in renovation:                                     # ремонт: 2–4 недели по 1–3 открытых дня
        t0, length, days = int(rng.integers(10, N_WEEKS - 20)), int(rng.integers(2, 5)), int(rng.integers(1, 4))
        open_[t0:t0 + length, days:, i] = False
    t0 = int(rng.integers(10, N_WEEKS - 60))
    open_[t0:t0 + 26, :, GAP_STORE - 1] = False              # магазин 13: полгода без данных
    return open_


def panel(rng, open_, store_type):
    """Дневные продажи: словарь массивов по открытым дням (t, d, i, revenue, customers) и недельная W."""
    weeks, day_str, _, _ = calendar()
    t_idx = np.arange(N_WEEKS)
    fmt_level = np.array([LEVEL_BY_FORMAT[f] for f in store_type])
    level = LEVEL_MEAN + fmt_level + rng.normal(0, LEVEL_SD, N_STORES)
    year = np.array([d.year for d in weeks]) - 2013                    # 2013, 2014, 2015
    summer_store = rng.normal(0, 1, N_STORES)
    if SUMMER_LEVEL_RHO:
        z_level = (level - level.mean()) / level.std()
        summer_store = SUMMER_LEVEL_RHO * z_level + np.sqrt(1 - SUMMER_LEVEL_RHO ** 2) * summer_store
    summer_amp = SUMMER_AMP_SD * summer_store
    summer_amp = summer_amp[None, :] + rng.normal(0, SUMMER_YEAR_SD, (3, N_STORES))[year]   # пик магазина + год к году
    event_amp = rng.normal(0, EVENT_AMP_SD, N_STORES)
    event_week = rng.uniform(0, 52.18, N_STORES)
    w = np.array([_week_of_year(d) for d in weeks])
    dist = np.abs(w[:, None] - event_week[None, :])
    dist = np.minimum(dist, 52.18 - dist)
    event = event_amp[None, :] * np.clip(1.0 - dist, 0, 1)              # треугольник ±1 неделя
    drift = np.cumsum(rng.normal(0, DRIFT_SD, (N_WEEKS, N_STORES)), axis=0)
    drift -= drift.mean(axis=0, keepdims=True)
    eps = rng.normal(0, WEEK_NOISE_SD, (N_WEEKS, N_STORES))
    W = (level[None, :] + network_week(weeks, rng)[:, None] + summer_amp * summer_profile(weeks)[:, None]
         + event + drift + eps)
    check = AVG_CHECK_LOG + rng.normal(0, AVG_CHECK_SD, N_STORES)
    e = rng.normal(0, DAY_CUST_SD, (N_WEEKS, 7, N_STORES))
    c = rng.normal(0, DAY_CHECK_SD, (N_WEEKS, 7, N_STORES))
    dow_r = np.array(DOW_LOG_REV) - np.mean(DOW_LOG_REV)               # пн…сб, центрировано
    dow_c = np.array(DOW_LOG_CUST) - np.mean(DOW_LOG_CUST)
    t, d, i = np.nonzero(open_)
    log_cust = W[t, i] - check[i] + dow_c[d] + e[t, d, i]
    log_check = check[i] + (dow_r[d] - dow_c[d]) + c[t, d, i]
    customers = np.maximum(1, np.round(np.exp(log_cust))).astype(int)
    revenue = np.round(customers * np.exp(log_check), 2)
    days = np.array(day_str)
    return {"t": t, "d": d, "i": i, "date": days[t, d], "revenue": revenue, "customers": customers,
            "open_days": open_.sum(axis=1).T, "W": W, "summer_amp": summer_amp, "drift": drift,
            "level": level, "eps": eps, "event": event}


def weekly_revenue(panel_):
    """Сумма дневной выручки по неделям и магазинам (N_STORES × N_WEEKS); нет дней — 0."""
    rev = np.zeros((N_WEEKS, N_STORES))
    np.add.at(rev, (panel_["t"], panel_["i"]), panel_["revenue"])
    return rev.T


def good_mask(panel_):
    """Магазин без дыр: каждая неделя ≥ 4 открытых дня и выручка > 0."""
    weekly = weekly_revenue(panel_)
    return (weekly > 0).all(axis=1) & (panel_["open_days"] >= 4).all(axis=1)


def director_score(window):
    """Ранг магазинов для «списка директора»: летний пик 2013 года — средний логарифм выручки июля–августа
    против марта–апреля (окна — понедельники [lo, hi), как в legend); чем больше, тем выше в списке."""
    return window("2013-07-01", "2013-09-02") - window("2013-03-04", "2013-05-06")


def legend(rng, weekly, good, store_type):
    """Лёгенда пилота и истина: список директора — топ-40 по director_score, пул и нехватка — как раньше."""
    stores = np.where(good)[0]
    log_rev = np.log(weekly[good].T)                 # недели × магазины без дыр
    weeks, _, _, _ = calendar()
    monday = np.array(weeks)

    def window(lo, hi):                       # средний логарифм по неделям с понедельником в [lo, hi)
        rows = (monday >= date.fromisoformat(lo)) & (monday < date.fromisoformat(hi))
        return log_rev[rows].mean(axis=0)

    score = director_score(window)
    business = stores[np.argsort(-score)[:BUSINESS_SIZE]]         # список директора: топ-40 по летнему пику 2013
    rest = np.setdiff1d(stores, business)
    is_a_rest = store_type[rest] == "a"
    pool = np.r_[rng.choice(rest[is_a_rest], POOL_FORMAT_A, replace=False),
                 rng.choice(rest[~is_a_rest], POOL_OTHER, replace=False)]
    start = date.fromisoformat(WAVE1_START)
    pre = log_rev[(monday >= start - timedelta(weeks=PRE_WEEKS)) & (monday < start)].mean(axis=0)
    pos = {s: k for k, s in enumerate(stores)}
    largest = pool[np.argsort(-pre[[pos[s] for s in pool]])[:int(len(pool) * STOCKOUT_SHARE)]]

    is_a = store_type[stores] == "a"
    traffic = TRUE_PARAMS["traffic_uplift"] + rng.normal(0, TRUE_PARAMS["store_noise"], len(stores))
    check = np.where(is_a, TRUE_PARAMS["check_uplift_a"], TRUE_PARAMS["check_uplift_other"]) \
        + rng.normal(0, TRUE_PARAMS["store_noise"], len(stores))
    return {"stores": stores, "in_pool": np.isin(stores, pool).astype(int),
            "business_list": np.isin(stores, business).astype(int),
            "stockout_if_treated": np.isin(stores, largest).astype(int),
            "traffic_uplift": np.round(traffic, 5), "check_uplift": np.round(check, 5)}


def check_scenario(legend_, weekly, good, store_type, params=TRUE_PARAMS):
    """Самопроверка C0–C3: структура сети, легенда и параметры; возвращает наблюдаемые величины."""
    stores, pool, listed = legend_["stores"], legend_["in_pool"] == 1, legend_["business_list"] == 1
    stockout = legend_["stockout_if_treated"] == 1
    is_a = store_type[stores] == "a"
    assert int(good.sum()) == 855 and not good[GAP_STORE - 1], "C0: без дыр должно остаться 855 магазинов без №13"
    assert (pool & listed).sum() == 0 and int(listed.sum()) == BUSINESS_SIZE, "C1: список директора из 40 магазинов вне пула"
    assert (int((pool & is_a).sum()), int((pool & ~is_a).sum())) == (POOL_FORMAT_A, POOL_OTHER), "C1: состав пула 60 + 20"
    assert int(stockout.sum()) == int(len(stores[pool]) * STOCKOUT_SHARE) and not (stockout & ~pool).any(), \
        "C2: нехватка товара — в трети самых крупных магазинов пула"
    assert params["check_uplift_a"] > params["check_uplift_other"] > 0 > params["traffic_uplift"], "C3: легенда нарушена"
    check_a, check_other = legend_["check_uplift"][is_a].mean(), legend_["check_uplift"][~is_a].mean()
    assert check_a > check_other, "C3: средний check_uplift формата a не выше прочих"
    return {"n_good": int(good.sum()), "pool_a": int((pool & is_a).sum()), "pool_other": int((pool & ~is_a).sum()),
            "n_business": int(listed.sum()), "n_stockout": int(stockout.sum()),
            "check_mean_a": round(float(check_a), 5), "check_mean_other": round(float(check_other), 5),
            "traffic_mean": round(float(legend_["traffic_uplift"].mean()), 5)}


def generate(seed=SEED):
    """Порождает всё: словарь с панелью дней, паспортом, лёгендой и истиной."""
    rng = np.random.default_rng(seed)
    store = passport(rng)
    open_ = openness(rng)
    days = panel(rng, open_, store["store_type"])
    weekly = weekly_revenue(days)
    good = good_mask(days)
    leg = legend(rng, weekly, good, store["store_type"])
    return {"seed": seed, "days": days, "passport": store, "good": good, "legend": leg, "weekly": weekly}


def sales_rows(data):
    """Строки sales.csv (store_id, date, revenue_rub, customers), отсортированные по магазину и дню."""
    d = data["days"]
    order = np.lexsort((d["d"], d["t"], d["i"]))      # магазин, затем неделя, затем день
    i = d["i"][order]
    return list(zip((i + 1).tolist(), d["date"][order].tolist(),
                    [f"{x:.2f}" for x in d["revenue"][order]], d["customers"][order].tolist()))


def stores_rows(data):
    """Строки stores.csv: паспорт + флаги пула, по возрастанию номера магазина."""
    p, leg = data["passport"], data["legend"]
    flags = {int(s): (int(a), int(b)) for s, a, b in zip(leg["stores"], leg["in_pool"], leg["business_list"])}
    return [(i + 1, p["store_type"][i], p["assortment"][i], int(p["competition_distance"][i]), int(p["promo2"][i]),
             *flags.get(i, (0, 0))) for i in range(N_STORES)]


def truth_rows(data):
    """Строки truth_pilot.csv в длинном формате §D: истина по магазинам пула отбора + параметры сценария."""
    leg = data["legend"]
    rows = []
    for key in ("traffic_uplift", "check_uplift", "stockout_if_treated"):
        kind, unit = TRUTH_META[key]
        rows += [(str(int(s) + 1), key, repr(float(v)), kind, unit)
                 for s, v in zip(leg["stores"], leg[key])]
    glob = {"check_uplift_a": TRUE_PARAMS["check_uplift_a"], "check_uplift_other": TRUE_PARAMS["check_uplift_other"],
            "traffic_uplift_mean": TRUE_PARAMS["traffic_uplift"], "store_noise": TRUE_PARAMS["store_noise"]}
    rows += [("global", k, repr(float(v)), *TRUTH_META[k]) for k, v in glob.items()]
    rows += [("global", "seed", str(data["seed"]), *TRUTH_META["seed"])]
    rows += [("global", "start_date", WAVE1_START, *TRUTH_META["start_date"]),
             ("global", "wave2_start", WAVE2_START, *TRUTH_META["wave2_start"])]
    return rows


def write_csv(path, header, rows):
    """CSV схемы §E: UTF-8 без BOM, `\\n`, строки — как переданы (без переформатирования чисел)."""
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("--out", default=str(Path(__file__).resolve().parent))
    parser.add_argument("--seed", type=int, default=SEED, help="сид данных (data_seed в манифесте)")
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    data = generate(args.seed)
    checks = check_scenario(data["legend"], data["weekly"], data["good"], data["passport"]["store_type"])
    write_csv(out / "sales.csv", ["store_id", "date", "revenue_rub", "customers"], sales_rows(data))
    write_csv(out / "stores.csv", ["store_id", "store_type", "assortment", "competition_distance", "promo2",
                                   "in_pool", "business_list"], stores_rows(data))
    write_csv(out / "truth_pilot.csv", ["scope", "key", "value", "kind", "unit"], truth_rows(data))
    manifest = schema.manifest_for_dir(out, "П3", GRAIN, args.seed, truth_file="truth_pilot.csv")
    schema.save_manifest(manifest, out)
    print(f"seed {args.seed}; sales: {len(data['days']['t'])} строк, stores: {N_STORES}, good: {checks['n_good']}")
    print("C0–C3 выполнены:", checks)
