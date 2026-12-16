#!/usr/bin/env python3
"""Генератор синтетических данных практики П1 «ЦПТ. Дельта-метод. Построение оценок и ДИ».

ENV-37d (specs/ENV-37.md §A–E), ADR 0043 D10: данные семинаров синтетические, без сети.
Схема `practice-data/1` (`env/schema.py`):

* `events.csv` — роль `events`: одна строка = один оформленный заказ клиента
  (`event = purchase`, `amount_rub` — сумма заказа в ₽, `ts` — момент заказа, UTC).
  Пара `(user_id, ts)` идентифицирует заказ: у клиента моменты заказов строго растут.
* `truth.csv` — роль `truth`, длинный ключ (§D): параметры генератора (`param`) и истина
  популяции (`realised`) — ровно те величины, которые ноутбук практики называет
  «генеральной совокупностью»: средний чек, p95 суммы заказа, средняя выручка клиента,
  доля клиентов с повторным заказом.
* `manifest.json` — §E (`schema.manifest_for_dir`), `data_seed` = SEED.

Популяция устроена так, чтобы практика показывала то, что показывает (иначе данные не годятся):

1. три сегмента клиентов — розница (88 %), малый бизнес (12 %), опт (0,3 %) — дают тяжёлый правый хвост
    выручки: десяток оптовиков приносят сотни тысяч при медиане около тысячи, а средний класс между
    розницей и оптом плотный — иначе кластерный ДИ «разваливается» на малых выборках;
2. у клиента есть общий масштаб заказа (случайный эффект клиента, sigma_customer = 0,85), поэтому заказы
   одного клиента похожи, а наивный ДИ по заказам для среднего чека и p95 антиконсервативен —
   именно это сравнивает практика (iid против кластерного): покрытие наивного ДИ около 40 %,
   кластерного — 0,88–0,94.

Параметры подобраны так, чтобы качественные выводы практики (покрытие в таблицах ячеек 26, 36, 46)
совпадали с прежними выводами на реальных данных; числа в тексте ноутбука — из выводов ячеек.

Воспроизводимость: `numpy.random.default_rng(SEED)`, два прогона байт-в-байт; сеть не нужна.
Запуск: `python data/generate_data.py [--out DIR]` (по умолчанию — папка рядом с файлом).
"""
import argparse
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'env'))
import schema  # noqa: E402
from schema_convert import TRUTH_COLUMNS  # noqa: E402

SEED = 2028                      # сид данных; SEED ноутбука (2026) — сид симуляции (ADR 0036 D5)
START_DATE = '2025-09-01'        # понедельник: начало окна истории — 52 недели (§B)
N_DAYS = 364
N_USERS = 5900                   # размер популяции клиентов

# Параметры генератора: доли сегментов; заказов на клиента = base + Poisson(lam);
# ln суммы заказа ~ N(ln(order_median сегмента) + эффект клиента ~ N(0, sigma_customer), sigma_within).
TRUE_PARAMS = {
    'share_retail': 0.877, 'share_smb': 0.12, 'share_wholesale': 0.003,
    'base_orders_retail': 1, 'base_orders_smb': 3, 'base_orders_wholesale': 10,
    'lam_orders_retail': 1.7, 'lam_orders_smb': 7.0, 'lam_orders_wholesale': 30.0,
    'order_median_retail': 270.0, 'order_median_smb': 650.0, 'order_median_wholesale': 1600.0,
    'sigma_customer': 0.85, 'sigma_within': 0.50,
}
_SEGMENTS = ('retail', 'smb', 'wholesale')          # порядок совпадает с TRUE_PARAMS по суффиксу

# key: (kind, unit) — закрытые множества schema.TRUTH_KINDS / schema.TRUTH_UNITS (§D)
TRUTH_META = {
    'seed': ('seed', '—'),
    'start_date': ('param', 'date'),
    'n_days': ('param', '—'),
    'n_users': ('count', 'пользователь'),
    'share_retail': ('param', 'доля'), 'share_smb': ('param', 'доля'), 'share_wholesale': ('param', 'доля'),
    'base_orders_retail': ('param', 'заказ'), 'base_orders_smb': ('param', 'заказ'),
    'base_orders_wholesale': ('param', 'заказ'),
    'lam_orders_retail': ('param', 'заказ'), 'lam_orders_smb': ('param', 'заказ'),
    'lam_orders_wholesale': ('param', 'заказ'),
    'order_median_retail': ('param', '₽'), 'order_median_smb': ('param', '₽'),
    'order_median_wholesale': ('param', '₽'),
    'sigma_customer': ('param', '—'), 'sigma_within': ('param', '—'),
    'n_orders': ('count', 'заказ'),
    'mean_revenue_rub': ('realised', '₽'),
    'repeat_rate': ('realised', 'доля'),
    'aov_rub': ('realised', '₽'),
    'p95_order_rub': ('realised', '₽'),
}

GRAIN = {'events.csv': 'events', 'truth.csv': 'truth'}
EVENTS_COLUMNS = ['user_id', 'ts', 'event', 'amount_rub']


def quantile_order_stat(x, p: float) -> float:
    """Порядковая статистика X_(ceil(n p)) — та же точечная оценка квантиля, что в ноутбуке."""
    xs = np.sort(np.asarray(x, float))
    k = min(max(math.ceil(len(xs) * p), 1), len(xs))
    return float(xs[k - 1])


def _fmt(value) -> str:
    """Число ключа истины в текст: целое — без точки, вещественное — `repr` float64 без потерь."""
    if isinstance(value, (int, np.integer)):
        return str(int(value))
    if isinstance(value, (float, np.floating)):
        return repr(float(value))
    return str(value)


def generate(seed: int = SEED):
    """Популяция практики: (events, truth) — DataFrame `events.csv` и словарь ключа истины."""
    rng = np.random.default_rng(seed)
    p = TRUE_PARAMS

    def seg_of(key):
        return np.array([p[f'{key}_{s}'] for s in _SEGMENTS])[seg]

    # сегмент клиента: одна равномерная величина и кумулятивные доли (wholesale, smb, retail)
    u = rng.random(N_USERS)
    seg = np.where(u < p['share_wholesale'], 2, np.where(u < p['share_wholesale'] + p['share_smb'], 1, 0))
    n_orders = seg_of('base_orders') + rng.poisson(seg_of('lam_orders'))
    # масштаб заказа клиента: медиана сегмента × exp(эффект клиента); разброс внутри клиента — exp(eps)
    log_scale = np.log(seg_of('order_median')) + rng.normal(0.0, p['sigma_customer'], N_USERS)
    total = int(n_orders.sum())
    amount = np.round(np.exp(np.repeat(log_scale, n_orders)
                             + rng.normal(0.0, p['sigma_within'], total)), 2)
    # моменты заказов равномерны в окне истории; у клиента — строго по возрастанию (заказ = (user_id, ts))
    user_id = np.sort(rng.choice(np.arange(10001, 100000), size=N_USERS, replace=False))
    starts = np.concatenate([[0], np.cumsum(n_orders)])
    offsets = np.empty(total, dtype=np.int64)
    last = N_DAYS * 86400 - 1000     # запас: сдвиг строго-возрастающих моментов ≤ число заказов клиента
    for i in range(N_USERS):
        a, b = starts[i], starts[i + 1]
        if b > a:
            t = np.sort(rng.integers(0, last, size=b - a))
            k = np.arange(b - a)
            offsets[a:b] = np.maximum.accumulate(t - k) + k
    events = pd.DataFrame({
        'user_id': np.repeat(user_id, n_orders),
        'ts': (pd.to_datetime(START_DATE) + pd.to_timedelta(offsets, unit='s')).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'event': 'purchase',
        'amount_rub': amount,
    }).sort_values(['ts', 'user_id'], kind='stable').reset_index(drop=True)
    events = events[EVENTS_COLUMNS]

    # истина популяции — по сгенерированным (уже округлённым) суммам; клиент = группа его заказов
    by_user = events.groupby('user_id', sort=True)['amount_rub'].agg(['sum', 'size'])
    revenue, orders_of = by_user['sum'], by_user['size']
    values = {'seed': seed, 'start_date': START_DATE, 'n_days': N_DAYS, 'n_users': N_USERS, **p}
    values.update({
        'n_orders': int(len(events)),
        'mean_revenue_rub': float(revenue.mean()),
        'repeat_rate': float((orders_of > 1).mean()),
        'aov_rub': float(revenue.sum() / orders_of.sum()),
        'p95_order_rub': quantile_order_stat(events['amount_rub'].to_numpy(), 0.95),
    })
    truth = {key: values[key] for key in TRUTH_META}       # KeyError, если ключа нет в values
    return events, truth


def truth_table(truth):
    """`truth.csv`: длинный ключ §D (`scope,key,value,kind,unit`), порядок ключей — TRUTH_META."""
    rows = [['global', key, _fmt(truth[key]), *TRUTH_META[key]] for key in TRUTH_META]
    return pd.DataFrame(rows, columns=list(TRUTH_COLUMNS))


def write_csv(df, path, float_format=None):
    """UTF-8 без BOM, `\n`, без индекса (правило файлов data/ практики); деньги — 2 знака."""
    df.to_csv(path, index=False, lineterminator='\n', encoding='utf-8', float_format=float_format)


def main(argv=None):
    ap = argparse.ArgumentParser(description='Генератор данных практики П1 (practice-data/1)')
    ap.add_argument('--out', default=str(Path(__file__).resolve().parent), help='каталог data/')
    out = Path(ap.parse_args(argv).out)
    out.mkdir(parents=True, exist_ok=True)
    events, truth = generate(SEED)
    write_csv(events, out / 'events.csv', float_format='%.2f')
    write_csv(truth_table(truth), out / 'truth.csv')
    schema.save_manifest(schema.manifest_for_dir(out, 'П1', GRAIN, SEED, truth_file='truth.csv'), out)
    print(f'П1: events.csv — {len(events)} заказов, {events["user_id"].nunique()} клиентов; '
          f'truth.csv — {len(truth)} ключей; data_seed {SEED}')


if __name__ == '__main__':
    main()
