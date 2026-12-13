"""
Генератор легенды для практики П3 «Тестирование в оффлайн».

История продаж настоящая: открытый датасет Rossmann Store Sales. В репозитории её нет,
ноутбук скачивает данные с Kaggle. Пилот вымышленный: скрипт только выбирает магазины
и задаёт, насколько изменились бы их показатели, если бы там появилась бьюти-зона.

Одна строка pilot_stores.csv — один магазин, только наблюдаемые признаки:

    store                номер магазина в Rossmann
    in_pool              входит в пул первой волны (0/1)
    business_list        входит в список директора для второй волны (0/1)

Истина пилота — отдельный файл truth_pilot.csv (эффекты, известные генератору; в раздачу
ученику не входит, ноутбук читает его из репозитория):

    store                номер магазина в Rossmann
    traffic_uplift       изменение логарифма числа покупателей, если зона есть
    check_uplift         изменение логарифма среднего чека, если зона есть
    stockout_if_treated  если магазин попадёт в пилот, на 3-4 неделе закончится товар (0/1)

Истинные эффекты заданы в TRUE_PARAMS. Не подсматривайте в них до раздела 9.

Запуск: python generate_pilots.py  (перезаписывает pilot_stores.csv и truth_pilot.csv рядом со скриптом)
"""

from pathlib import Path

import kagglehub
import numpy as np
import pandas as pd

SEED = 2027
DATA_START, DATA_END = "2013-01-07", "2015-07-26"   # полные недели с понедельника по воскресенье
WAVE1_START = "2015-02-02"
PRE_WEEKS = 12
POOL_FORMAT_A, POOL_OTHER = 60, 20                  # формат a чаще подходит под зону
BUSINESS_SIZE = 40
STOCKOUT_SHARE = 1 / 3                              # товар заканчивается в самых крупных магазинах

TRUE_PARAMS = {
    "check_uplift_a": 0.050,         # средний чек в формате a
    "check_uplift_other": 0.025,     # средний чек в остальных форматах
    "traffic_uplift": -0.012,        # часть покупателей раздражает консультант
    "store_noise": 0.010,            # разброс эффекта между магазинами
}


def weekly_panel():
    """Собирает недельные продажи и оставляет магазины без дыр в данных."""
    path = kagglehub.dataset_download("pratyushakar/rossmann-store-sales")
    sales = pd.read_csv(f"{path}/train.csv", parse_dates=["Date"], low_memory=False)
    info = pd.read_csv(f"{path}/store.csv").set_index("Store")
    sales = sales[sales["Date"].between(DATA_START, DATA_END)].copy()
    sales["week"] = sales["Date"].dt.to_period("W-SUN").dt.start_time
    weekly = sales.groupby(["week", "Store"]).agg(revenue=("Sales", "sum"), open_days=("Open", "sum")).reset_index()
    revenue = weekly.pivot(index="week", columns="Store", values="revenue")
    open_days = weekly.pivot(index="week", columns="Store", values="open_days")
    good = (revenue > 0).all() & (open_days >= 4).all()
    return revenue.loc[:, good], info


def generate(seed=SEED, params=TRUE_PARAMS):
    rng = np.random.default_rng(seed)
    revenue, info = weekly_panel()
    log_rev = np.log(revenue)
    stores = log_rev.columns.to_numpy()
    formats = info.loc[stores, "StoreType"].to_numpy()

    # Список директора: самый сильный летний пик в отчёте за 2013 год.
    weeks = log_rev.index
    summer = log_rev[(weeks >= "2013-07-01") & (weeks < "2013-09-02")].mean()
    spring = log_rev[(weeks >= "2013-03-04") & (weeks < "2013-05-06")].mean()
    business = (summer - spring).sort_values(ascending=False).index[:BUSINESS_SIZE]

    rest = np.setdiff1d(stores, business)
    is_a = info.loc[rest, "StoreType"].to_numpy() == "a"
    pool = np.r_[rng.choice(rest[is_a], POOL_FORMAT_A, replace=False),
                 rng.choice(rest[~is_a], POOL_OTHER, replace=False)]

    start = pd.Timestamp(WAVE1_START)
    pre = log_rev[(weeks >= start - pd.Timedelta(weeks=PRE_WEEKS)) & (weeks < start)].mean()
    largest = pre[pool].sort_values(ascending=False).index[:int(len(pool) * STOCKOUT_SHARE)]

    check = np.where(formats == "a", params["check_uplift_a"], params["check_uplift_other"])
    table = pd.DataFrame({
        "store": stores,
        "in_pool": np.isin(stores, pool).astype(int),
        "business_list": np.isin(stores, business).astype(int),
        "traffic_uplift": (params["traffic_uplift"] + rng.normal(0, params["store_noise"], len(stores))).round(5),
        "check_uplift": (check + rng.normal(0, params["store_noise"], len(stores))).round(5),
        "stockout_if_treated": np.isin(stores, largest).astype(int),
    })
    return table


def check_scenario(table, revenue, info, params=TRUE_PARAMS):
    """Самопроверка легенды: условия C0–C3 на таблице generate() и панели weekly_panel().

    revenue — недельная выручка (индекс — недели, столбцы — магазины), info — store.csv с индексом Store.
    Нарушение бросает AssertionError с префиксом "C<n>: ". Возвращает наблюдаемые величины.
    Офлайн (без Kaggle) самопроверка выполнена на синтетической панели; на настоящей панели её запускает
    преподаватель — это внешняя проверка, а не утверждение о магазинах Rossmann.
    """
    cols = ["store", "in_pool", "business_list", "traffic_uplift", "check_uplift", "stockout_if_treated"]
    assert list(table.columns) == cols, f"C0: столбцы {list(table.columns)} вместо {cols}"
    assert table["store"].is_unique, "C0: номера магазинов повторяются"
    assert set(table["store"]) == set(revenue.columns), "C0: магазины таблицы не совпадают с магазинами панели"
    for col in ("in_pool", "business_list", "stockout_if_treated"):
        assert table[col].isin([0, 1]).all(), f"C0: флаг {col} не из {{0, 1}}"
    for col in ("traffic_uplift", "check_uplift"):
        assert np.isfinite(table[col].to_numpy(dtype=float)).all(), f"C0: {col} не конечен"

    stores = table["store"].to_numpy()
    is_a = info.loc[stores, "StoreType"].to_numpy() == "a"
    pool = table["in_pool"].to_numpy() == 1
    listed = table["business_list"].to_numpy() == 1
    pool_a, pool_other = int((pool & is_a).sum()), int((pool & ~is_a).sum())
    assert (pool_a, pool_other) == (POOL_FORMAT_A, POOL_OTHER), \
        f"C1: в пуле {pool_a} магазинов формата a и {pool_other} прочих вместо {POOL_FORMAT_A} и {POOL_OTHER}"
    assert int(listed.sum()) == BUSINESS_SIZE, f"C1: в списке директора {int(listed.sum())} магазинов"
    assert not (pool & listed).any(), "C1: пул и список директора пересекаются"

    log_rev = np.log(revenue)
    weeks = log_rev.index
    summer = log_rev[(weeks >= "2013-07-01") & (weeks < "2013-09-02")].mean()
    spring = log_rev[(weeks >= "2013-03-04") & (weeks < "2013-05-06")].mean()
    top = set((summer - spring).sort_values(ascending=False).index[:BUSINESS_SIZE])
    assert set(stores[listed]) == top, "C2: список директора — не самый сильный летний пик 2013 года"
    stockout = table["stockout_if_treated"].to_numpy() == 1
    assert not (stockout & ~pool).any(), "C2: нехватка товара вне пула"
    start = pd.Timestamp(WAVE1_START)
    pre = log_rev[(weeks >= start - pd.Timedelta(weeks=PRE_WEEKS)) & (weeks < start)].mean()
    n_out = int(int(pool.sum()) * STOCKOUT_SHARE)
    largest = set(pre[stores[pool]].sort_values(ascending=False).index[:n_out])
    assert set(stores[stockout]) == largest, f"C2: нехватка товара не в {n_out} самых крупных магазинах пула"

    assert params["check_uplift_a"] > params["check_uplift_other"] > 0 > params["traffic_uplift"], \
        "C3: параметры нарушают легенду (чек a > чек прочих > 0 > трафик)"
    assert params["store_noise"] > 0, "C3: store_noise должен быть положительным"
    check_a = float(table.loc[is_a, "check_uplift"].mean())
    check_other = float(table.loc[~is_a, "check_uplift"].mean())
    assert check_a > check_other, f"C3: средний check_uplift формата a {check_a:.4f} не выше прочих {check_other:.4f}"
    traffic = float(table["traffic_uplift"].mean())
    tol = 4 * params["store_noise"] / np.sqrt(len(table))
    assert abs(traffic - params["traffic_uplift"]) <= tol, \
        f"C3: средний traffic_uplift {traffic:.5f} дальше {tol:.5f} от параметра {params['traffic_uplift']}"

    return {"n_stores": len(table), "pool_a": pool_a, "pool_other": pool_other, "n_business": int(listed.sum()),
            "n_stockout": int(stockout.sum()), "check_mean_a": check_a, "check_mean_other": check_other,
            "traffic_mean": traffic}


def scenario_truth(params=TRUE_PARAMS):
    """Истина сценария: TRUE_PARAMS и эффект на выручку (в логарифмах трафик и чек складываются)."""
    truth = dict(params)
    truth["revenue_uplift_a"] = params["check_uplift_a"] + params["traffic_uplift"]
    truth["revenue_uplift_other"] = params["check_uplift_other"] + params["traffic_uplift"]
    return dict(sorted(truth.items()))


if __name__ == "__main__":
    table = generate()
    # Истина пилота — отдельным файлом: в данных ученика остаются только наблюдаемые признаки.
    truth_cols = ["traffic_uplift", "check_uplift", "stockout_if_treated"]
    table.drop(columns=truth_cols).to_csv(Path(__file__).with_name("pilot_stores.csv"), index=False)
    table[["store"] + truth_cols].to_csv(Path(__file__).with_name("truth_pilot.csv"), index=False)
    print(table.shape, table[["in_pool", "business_list", "stockout_if_treated"]].sum().to_dict())
    checks = check_scenario(table, *weekly_panel())
    print("C0–C3 выполнены:", checks)
