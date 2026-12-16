"""ENV-37a — единая схема данных практик: схема, валидатор, конвертер старых файлов.

Спека specs/ENV-37.md §A–F. Инварианты 37a:
  ENV-152 структурный — валидатор закрыт: роль таблицы, колонка, запрещённые имена; исключений нет
                        (ENV-37d-fix: роль `panel` и паспорт точки добавлены 37d по §A, П1/П3 в маппинге);
  ENV-154 (часть)   — время: `date`/`ts` по формату §B, `start_date` — понедельник, `day`/`assign_date` нет;
  ENV-155 контентный — отсутствие значения §C: «нет покупки» = 0, `converted=1 ⇒ revenue_rub>0`,
                       `cancelled ≤ converted`, пусто только в `events.amount_rub` ⇔ `event ≠ purchase`;
  ENV-156 (часть)   — истина только в `truth*.csv`, её значений нет в данных наблюдения (1e-9);
  ENV-158 (часть)   — конвертер не меняет чисел: `--diff` до/после пуст (1e-9), подмена числа — красный;
  ENV-152/37d-fix   — реальные `data/` П1 и П3: `--check` → 0 нарушений / 0 ошибок; детекторы: роль `panel`
                        вне §A и подмена колонки паспорта — красные.

Только stdlib и копии `data/` практик во временном каталоге: сами данные не правятся.
"""
import csv
import hashlib
import importlib.util
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from exec_helpers import ROOT

COURSE = ROOT / '1. Дизайн и анализ экспериментов'
ENV = ROOT / 'env'


def _load(name):
    """Загрузить `env/<name>.py` как модуль (соседний `schema` регистрируется в sys.modules)."""
    spec = importlib.util.spec_from_file_location(name, str(ENV / f'{name}.py'))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


schema = _load('schema')
conv = _load('schema_convert')


# ---------------------------------------------------------------- helpers

def _write(dir_path, name, header, rows):
    p = Path(dir_path) / name
    with open(p, 'w', encoding='utf-8', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)
    return p


def _read(path):
    with open(path, encoding='utf-8', newline='') as fh:
        reader = csv.reader(fh)
        return next(reader), [row for row in reader]


def _practice_dir(prefix):
    hits = [d for d in COURSE.iterdir() if d.is_dir() and d.name.split('.')[0].strip() == prefix]
    assert len(hits) == 1, hits
    return hits[0] / 'data'


GRAIN = {
    'assign.csv': 'assign',
    'assign_cluster.csv': 'assign_cluster',
    'obs.csv': 'obs',
    'obs_cluster.csv': 'obs_cluster',
    'panel.csv': 'panel',
    'events.csv': 'events',
    'pre.csv': 'pre',
    'plan.csv': 'plan',
    'legend.csv': 'legend',
}

TRUTH = [['global', 'start_date', '2026-09-07', 'param', 'date'],
         ['global', 'theta', '0.05', 'param', 'доля'],
         ['global', 'seed', '2026', 'seed', '—']]


def _valid_set(dir_path):
    """Синтетический корректный набор: все десять ролей (девять §A + `panel` 37d), §A–D соблюдены."""
    dir_path = Path(dir_path)
    dir_path.mkdir(parents=True, exist_ok=True)
    _write(dir_path, 'assign.csv', ['user_id', 'group', 'date', 'platform'],
           [['1', 'A', '2026-09-07', 'android'], ['2', 'B', '2026-09-08', 'ios']])
    _write(dir_path, 'assign_cluster.csv', ['store_id', 'group'],
           [['DS01', 'A'], ['DS02', 'B']])
    _write(dir_path, 'obs.csv', ['user_id', 'group', 'date', 'converted', 'revenue_rub', 'cancelled'],
           [['1', 'A', '2026-09-07', '1', '100.5', '0'],
            ['2', 'B', '2026-09-08', '0', '0.0', '0']])
    _write(dir_path, 'obs_cluster.csv', ['order_id', 'store_id', 'delivery_min'],
           [['1', 'DS01', '52.2'], ['2', 'DS02', '41.0']])
    # ENV-37d-fix: панель точка-день (П3 `sales.csv`): `date` по §B, метрики из словаря.
    _write(dir_path, 'panel.csv', ['store_id', 'date', 'revenue_rub', 'customers'],
           [['DS01', '2026-09-07', '11145.44', '1103'], ['DS02', '2026-09-08', '23170.99', '1292']])
    _write(dir_path, 'events.csv', ['user_id', 'ts', 'event', 'amount_rub'],
           [['1', '2026-09-07T10:00:00Z', 'purchase', '100.5'],
            ['2', '2026-09-08T10:05:00Z', 'exposure', '']])
    _write(dir_path, 'pre.csv', ['user_id', 'pre_revenue_rub_1', 'pre_revenue_rub_2'],
           [['1', '0.0', '10.0'], ['2', '5.0', '0.0']])
    _write(dir_path, 'plan.csv', ['parameter', 'value', 'unit', 'fixed_on'],
           [['eps_rub', '5000', '₽', '2026-09-01']])
    # ENV-37d-fix: паспорт точки = легенда + ковариаты до воздействия (П3 `stores.csv`).
    _write(dir_path, 'legend.csv', ['store_id', 'store_type', 'assortment', 'competition_distance',
                                    'promo2', 'in_pool', 'business_list'],
           [['DS01', 'a', 'a', '3518', '1', '0', '0'], ['DS02', 'c', 'b', '1175', '0', '1', '0']])
    _write(dir_path, 'truth.csv', ['scope', 'key', 'value', 'kind', 'unit'], TRUTH)
    return dir_path


def _manifest(dir_path, seed=2026):
    return schema.manifest_for_dir(dir_path, 'П2', GRAIN, seed, truth_file='truth.csv')


def _codes(errors):
    return [e['code'] for e in errors]


def _mutation(tmp_path, table, mutate, tag=None):
    """Копия корректного набора с одной мутацией таблицы `table`; вернуть (dir, manifest)."""
    d = _valid_set(tmp_path / (tag or table))
    header, rows = _read(d / f'{table}.csv')
    header, rows = mutate(header, rows)
    _write(d, f'{table}.csv', header, rows)
    return d, _manifest(d)


# ---------------------------------------------------------------- ENV-152: схема закрыта

def test_env152_validator_accepts_correct_set(tmp_path):
    """Корректный набор по всем десяти ролям (девять §A + `panel`) проходит валидатор без ошибок."""
    d = _valid_set(tmp_path / 'ok')
    assert schema.validate_practice_data(d, _manifest(d)) == []


def test_env152_forbidden_column_red(tmp_path):
    """Отрицательный контроль ENV-152: `variant` в obs — красный с файлом и колонкой."""
    def mutate(header, rows):
        return header + ['variant'], [row + ['A'] for row in rows]
    d, manifest = _mutation(tmp_path, 'obs', mutate)
    errs = schema.validate_practice_data(d, manifest)
    assert 'column.forbidden' in _codes(errs), errs
    hit = [e for e in errs if e['code'] == 'column.forbidden']
    assert hit[0]['file'] == 'obs.csv' and hit[0]['column'] == 'variant'


def test_env152_roles_and_names_closed():
    """ENV-152/153: десять ролей (девять §A + `panel` 37d), закрытый список запрещённых имён,
    словарь знает панель и паспорт точки; исключений нет — все семь практик в маппинге конвертера."""
    assert tuple(schema.ROLES) == ('assign', 'assign_cluster', 'obs', 'obs_cluster', 'panel', 'events',
                                   'pre', 'plan', 'legend', 'truth')
    assert schema.ROLES['panel']['required'] == ('store_id', 'date')
    assert schema.ROLES['panel']['allowed'] == ('revenue_rub', 'customers')
    assert 'panel' in schema.OBSERVATION_ROLES and 'panel' not in schema.SNAPSHOT_ROLES
    for name in ('variant', 'day', 'assign_date', 'revenue', 'amount', 'store', 'booked',
                 'week', 'is_treatment', 'DATE'):
        assert schema.forbidden_reason(name), name
    for name in ('traffic_uplift', 'check_uplift', 'stockout_if_treated', 'true_theta',
                 'theta_A', 'params', 'seed'):
        assert schema.forbidden_reason(name), name
    assert schema.forbidden_reason('revenue_rub') is None
    # ENV-37d-fix: паспорт точки — в словаре и в `allowed` роли `legend`; типы — по фактическим данным П3.
    assert schema.ROLES['legend']['allowed'] == ('store_type', 'assortment', 'competition_distance', 'promo2')
    assert schema.COLUMNS['store_type'][0] == schema.COLUMNS['assortment'][0] == 'str'
    assert schema.COLUMNS['competition_distance'][0] == 'int64'
    assert schema.COLUMNS['promo2'][0] == 'int8' and 'promo2' in schema.FLAG_COLUMNS
    assert schema.COLUMNS['customers'][0] == 'int64'
    assert conv.EXCLUDED == {}
    assert set(conv.TABLES) == {'П1', 'П2', 'П3', 'П4', 'П5', 'П6', 'П7'}
    assert set(conv.TRUTH_META) >= {'П1', 'П3'}


def test_env152_unknown_role_and_column_red(tmp_path):
    """Роль вне §A и колонка вне словаря — ошибки с файлом и колонкой."""
    d = _valid_set(tmp_path / 'unknown_column')
    header, rows = _read(d / 'obs.csv')
    _write(d, 'obs.csv', header + ['unknown_metric'], [row + ['1'] for row in rows])
    errs = schema.validate_practice_data(d, _manifest(d))
    assert 'column.unknown' in _codes(errs), errs
    assert [e for e in errs if e['code'] == 'column.unknown'][0]['column'] == 'unknown_metric'

    d = _valid_set(tmp_path / 'unknown_role')
    manifest = _manifest(d)
    manifest['grain']['obs.csv'] = 'timeseries'              # роль вне §A (`panel` с 37d — легальна)
    assert 'role.unknown' in _codes(schema.validate_practice_data(d, manifest))


def test_env152_panel_and_passport_detectors_red(tmp_path):
    """ENV-152/37d-fix, отрицательные контроли: (а) роль `panel` вне манифеста → `table.undeclared` /
    `role.unknown`; (б) лишняя колонка паспорта → `column.extra` + `column.unknown`; (в) `promo2` не 0/1,
    `date` панели не по §B, `customers` не целое — красные; (г) `panel` без `date` — `column.required`."""
    # (а) роль panel не объявлена / неизвестна
    d = _valid_set(tmp_path / 'undeclared')
    manifest = _manifest(d)
    del manifest['grain']['panel.csv']
    assert 'table.undeclared' in _codes(schema.validate_practice_data(d, manifest))
    manifest = _manifest(d)
    manifest['grain']['panel.csv'] = 'lines'                 # `lines` в §A объявлен на будущее (37d), не реализован
    assert 'role.unknown' in _codes(schema.validate_practice_data(d, manifest))

    # (б) колонка паспорта вне словаря/роли
    def extra_passport(header, rows):
        return header + ['store_format'], [row + ['x'] for row in rows]
    d, manifest = _mutation(tmp_path, 'legend', extra_passport, tag='legend_extra')
    errs = schema.validate_practice_data(d, manifest)
    assert {('column.extra', 'legend.csv', 'store_format'), ('column.unknown', 'legend.csv', 'store_format')} \
        <= set((e['code'], e['file'], e['column']) for e in errs), errs

    # (в) типы/значения панели и паспорта
    def bad_promo(header, rows):
        rows = [list(row) for row in rows]
        rows[0][header.index('promo2')] = '2'
        return header, rows
    d, manifest = _mutation(tmp_path, 'legend', bad_promo, tag='legend_promo')
    assert 'value.flag' in _codes(schema.validate_practice_data(d, manifest))

    def bad_distance(header, rows):
        rows = [list(row) for row in rows]
        rows[0][header.index('competition_distance')] = '1.5 km'
        return header, rows
    d, manifest = _mutation(tmp_path, 'legend', bad_distance, tag='legend_dist')
    assert 'value.int' in _codes(schema.validate_practice_data(d, manifest))

    def bad_panel_date(header, rows):
        rows = [list(row) for row in rows]
        rows[0][header.index('date')] = '2013/01/08'
        return header, rows
    d, manifest = _mutation(tmp_path, 'panel', bad_panel_date, tag='panel_date')
    assert 'time.date' in _codes(schema.validate_practice_data(d, manifest))

    def bad_customers(header, rows):
        rows = [list(row) for row in rows]
        rows[0][header.index('customers')] = '1103.5'
        return header, rows
    d, manifest = _mutation(tmp_path, 'panel', bad_customers, tag='panel_customers')
    assert 'value.int' in _codes(schema.validate_practice_data(d, manifest))

    def ts_in_panel(header, rows):
        return header + ['ts'], [row + ['2026-09-07T10:00:00Z'] for row in rows]
    d, manifest = _mutation(tmp_path, 'panel', ts_in_panel, tag='panel_ts')
    assert 'column.extra' in _codes(schema.validate_practice_data(d, manifest))   # ts только в events (§B)

    # (г) panel без даты: время панели не снимок
    def drop_date(header, rows):
        keep = [i for i, c in enumerate(header) if c != 'date']
        return [header[i] for i in keep], [[row[i] for i in keep] for row in rows]
    d, manifest = _mutation(tmp_path, 'panel', drop_date, tag='panel_no_date')
    errs = schema.validate_practice_data(d, manifest)
    assert ('column.required', 'panel.csv', 'date') in set((e['code'], e['file'], e['column']) for e in errs), errs


# ---------------------------------------------------------------- ENV-37b-fix: метрика без денег

def _obs_without_money(d):
    """`obs.csv` без `revenue_rub`: конверсионная метрика без выручки (как П6 `users.csv`)."""
    header, rows = _read(Path(d) / 'obs.csv')
    keep = [i for i, c in enumerate(header) if c != 'revenue_rub']
    _write(d, 'obs.csv', [header[i] for i in keep], [[row[i] for i in keep] for row in rows])
    return Path(d)


def test_env152_obs_metric_declared_without_money(tmp_path):
    """ENV-37b-fix: `obs` с объявленной в манифесте метрикой `converted` не требует `revenue_rub`.

    Без объявления действует §A: `revenue_rub` обязателен — тест держит обе стороны правила
    и отрицательные контроли объявления (роль без метрик, метрика вне §A, метрики нет в файле).
    """
    d = _obs_without_money(_valid_set(tmp_path / 'conv'))
    declared = schema.manifest_for_dir(d, 'П2', GRAIN, 2026, truth_file='truth.csv',
                                       metric={'obs.csv': 'converted'})
    assert schema.validate_practice_data(d, declared) == []

    plain = schema.manifest_for_dir(d, 'П2', GRAIN, 2026, truth_file='truth.csv')
    errs = schema.validate_practice_data(d, plain)
    assert ('column.required', 'obs.csv', 'revenue_rub') == (errs[0]['code'], errs[0]['file'],
                                                            errs[0]['column']), errs

    wrong = schema.manifest_for_dir(d, 'П2', GRAIN, 2026, truth_file='truth.csv',
                                    metric={'obs.csv': 'delivery_min'})
    assert 'metric.unknown' in _codes(schema.validate_practice_data(d, wrong))

    no_role = schema.manifest_for_dir(d, 'П2', GRAIN, 2026, truth_file='truth.csv',
                                      metric={'plan.csv': 'converted'})
    assert 'metric.role' in _codes(schema.validate_practice_data(d, no_role))

    header, rows = _read(d / 'obs.csv')
    keep = [i for i, c in enumerate(header) if c != 'converted']
    _write(d, 'obs.csv', [header[i] for i in keep], [[row[i] for i in keep] for row in rows])
    missing = schema.manifest_for_dir(d, 'П2', GRAIN, 2026, truth_file='truth.csv',
                                      metric={'obs.csv': 'converted'})
    codes = _codes(schema.validate_practice_data(d, missing))
    assert 'column.metric' in codes and 'column.required' in codes, codes


def test_env37_convert_table_is_idempotent():
    """§F/ENV-37b-fix: новая схема не конвертируется второй раз; `start_date` — параметр с `unit=date`."""
    spec = conv.table_spec('П6', 'users.csv')
    header = ['user_id', 'group', 'date', 'converted']
    rows = [['1', 'A', '2026-11-02', '1'], ['2', 'B', '2026-11-03', '0']]
    new_header, new_rows, report = conv.convert_table(header, rows, spec, 'П6', start_date='2026-11-02')
    assert new_header == header and new_rows == rows, (new_header, new_rows)
    assert any('day→date не нужен' in n for n in report['notes']), report['notes']

    truth_spec = conv.table_spec('П6', 'truth.csv')
    long_header = ['scope', 'key', 'value', 'kind', 'unit']
    long_rows = [['global', 'start_date', '2026-11-02', 'param', 'date'],
                 ['global', 'theta_A', '0.04', 'param', 'доля']]
    h, r, _ = conv.convert_table(long_header, long_rows, truth_spec, 'П6')
    assert h == long_header and r == long_rows, (h, r)

    wide_header, wide_rows = ['parameter', 'value'], [['start_date', '2026-11-02'], ['theta_A', '0.04']]
    _, r, _ = conv.convert_table(wide_header, wide_rows, truth_spec, 'П6')
    assert r[0] == ['global', 'start_date', '2026-11-02', 'param', 'date'], r[0]
    assert r[1] == ['global', 'theta_A', '0.04', 'param', 'доля'], r[1]


def test_env154_date_ts_rules(tmp_path):
    """`date` только YYYY-MM-DD, `ts` только эксZ и только в events, `start_date` — понедельник."""
    assert schema.is_monday('2026-09-07') and schema.is_monday('2026-11-02')
    assert not schema.is_monday('2026-09-08')
    assert schema.is_ts('2026-09-07T10:00:00Z') and not schema.is_ts('2026-09-07T10:00:00')
    assert schema.is_date('2026-09-07') and not schema.is_date('07.09.2026')

    def bad_date(header, rows):
        rows = [list(row) for row in rows]
        rows[0][header.index('date')] = '07.09.2026'
        return header, rows
    d, manifest = _mutation(tmp_path, 'obs', bad_date)
    errs = schema.validate_practice_data(d, manifest)
    assert 'time.date' in _codes(errs), errs
    assert [e for e in errs if e['code'] == 'time.date'][0]['row'] == 2

    def ts_in_obs(header, rows):
        return header + ['ts'], [row + ['2026-09-07 10:00:00'] for row in rows]
    d, manifest = _mutation(tmp_path, 'obs', ts_in_obs, tag='obs_ts')
    errs = schema.validate_practice_data(d, manifest)
    assert 'column.extra' in _codes(errs), errs           # ts только в events (§B)
    assert 'time.ts' in _codes(errs), errs

    def bad_start(header, rows):
        rows = [list(row) for row in rows]
        rows[0][header.index('value')] = '2026-09-08'     # вторник
        return header, rows
    d, manifest = _mutation(tmp_path, 'truth', bad_start)
    errs = schema.validate_practice_data(d, manifest)
    assert 'time.start_date' in _codes(errs), errs


def test_env154_forbidden_time_names_red(tmp_path):
    """`day` и `assign_date` как колонки — красные: время производное, не хранится (§B)."""
    for name in ('day', 'assign_date'):
        def mutate(header, rows, name=name):
            return header + [name], [row + ['1'] for row in rows]
        d, manifest = _mutation(tmp_path, 'obs', mutate, tag=name)
        errs = schema.validate_practice_data(d, manifest)
        assert 'column.forbidden' in _codes(errs), (name, errs)


# ---------------------------------------------------------------- ENV-155: отсутствие значения

def test_env155_missing_values(tmp_path):
    """§C: пустота только в events.amount_rub ⇔ не purchase; нет покупки = 0; cancelled ≤ converted."""
    d = _valid_set(tmp_path / 'ok')
    assert schema.validate_practice_data(d, _manifest(d)) == []

    def purchase_without_amount(header, rows):
        rows = [list(row) for row in rows]
        rows[0][header.index('amount_rub')] = ''
        return header, rows
    d, manifest = _mutation(tmp_path, 'events', purchase_without_amount, tag='events_empty')
    assert 'value.empty' in _codes(schema.validate_practice_data(d, manifest))

    def empty_in_obs(header, rows):
        rows = [list(row) for row in rows]
        rows[1][header.index('revenue_rub')] = ''
        return header, rows
    d, manifest = _mutation(tmp_path, 'obs', empty_in_obs, tag='obs_empty')
    assert 'value.empty' in _codes(schema.validate_practice_data(d, manifest))

    def na_token(header, rows):
        rows = [list(row) for row in rows]
        rows[1][header.index('revenue_rub')] = 'NA'
        return header, rows
    d, manifest = _mutation(tmp_path, 'obs', na_token, tag='obs_na')
    assert 'value.empty_token' in _codes(schema.validate_practice_data(d, manifest))

    def purchase_zero(header, rows):
        rows = [list(row) for row in rows]
        rows[0][header.index('converted')] = '1'
        rows[0][header.index('revenue_rub')] = '0.0'
        return header, rows
    d, manifest = _mutation(tmp_path, 'obs', purchase_zero, tag='obs_purchase_zero')
    errs = schema.validate_practice_data(d, manifest)
    assert 'value.purchase_revenue' in _codes(errs), errs

    def no_purchase_with_revenue(header, rows):
        rows = [list(row) for row in rows]
        rows[1][header.index('converted')] = '0'
        rows[1][header.index('revenue_rub')] = '10.0'
        return header, rows
    d, manifest = _mutation(tmp_path, 'obs', no_purchase_with_revenue, tag='obs_zero')
    assert 'value.no_purchase' in _codes(schema.validate_practice_data(d, manifest))

    def cancelled_gt_converted(header, rows):
        rows = [list(row) for row in rows]
        rows[1][header.index('cancelled')] = '1'
        return header, rows
    d, manifest = _mutation(tmp_path, 'obs', cancelled_gt_converted, tag='obs_cancelled')
    assert 'value.cancelled' in _codes(schema.validate_practice_data(d, manifest))

    def exposure_with_amount(header, rows):
        rows = [list(row) for row in rows]
        rows[1][header.index('amount_rub')] = '0'
        return header, rows
    d, manifest = _mutation(tmp_path, 'events', exposure_with_amount, tag='events_amount')
    assert 'value.event_amount' in _codes(schema.validate_practice_data(d, manifest))


# ---------------------------------------------------------------- ENV-156: истина только в ключе

def test_env156_truth_leak_red(tmp_path):
    """§D: колонка наблюдения, повторяющая значение ключа (1e-9), — красная; истина — только в truth*."""
    def leak(header, rows):
        return header + ['checkout_time_sec'], [row + ['0.05'] for row in rows]
    d, manifest = _mutation(tmp_path, 'obs', leak, tag='leak')
    errs = schema.validate_practice_data(d, manifest)
    assert 'truth.leak' in _codes(errs), errs
    assert [e for e in errs if e['code'] == 'truth.leak'][0]['column'] == 'checkout_time_sec'

    def truth_column(header, rows):
        return header + ['true_theta'], [row + ['0.05'] for row in rows]
    d, manifest = _mutation(tmp_path, 'obs', truth_column, tag='true_theta')
    assert 'column.forbidden' in _codes(schema.validate_practice_data(d, manifest))

    def short_truth(header, rows):
        return ['scope', 'key', 'value', 'unit'], [[r[0], r[1], r[2], r[4]] for r in rows]
    d, manifest = _mutation(tmp_path, 'truth', short_truth, tag='truth_short')
    errs = schema.validate_practice_data(d, manifest)
    assert 'column.required' in _codes(errs), errs


def test_env156_truth_must_be_long_key(tmp_path):
    """§D: `truth*` без колонки `key` — ошибка; ключ вне closed kind/unit — ошибка."""
    d = _valid_set(tmp_path / 'kinds')
    header, rows = _read(d / 'truth.csv')
    rows[1][header.index('kind')] = 'magic'
    rows[2][header.index('unit')] = 'штука'
    _write(d, 'truth.csv', header, rows)
    errs = schema.validate_practice_data(d, _manifest(d))
    assert 'truth.kind' in _codes(errs) and 'truth.unit' in _codes(errs)


# ---------------------------------------------------------------- ENV-154/§E: манифест

def test_env37_manifest_requires_data_seed(tmp_path):
    """§E: без `data_seed` манифест неполон — ошибка `manifest.data_seed`."""
    d = _valid_set(tmp_path / 'seed')
    manifest = _manifest(d)
    del manifest['data_seed']
    errs = schema.validate_practice_data(d, manifest)
    assert 'manifest.data_seed' in _codes(errs), errs


def test_env37_manifest_missing_and_wrong_schema(tmp_path):
    """§E: нет манифеста — ошибка; schema != practice-data/1 — ошибка."""
    d = _valid_set(tmp_path / 'no_manifest')
    assert 'manifest.missing' in _codes(schema.validate_practice_data(d, None))
    manifest = _manifest(d)
    manifest['schema'] = 'practice-data/0'
    assert 'manifest.schema' in _codes(schema.validate_practice_data(d, manifest))


def test_env37_manifest_sha256_and_rows(tmp_path):
    """§E: rows и sha256 в манифесте сверяются с файлами."""
    d = _valid_set(tmp_path / 'sha')
    manifest = _manifest(d)
    entry = [t for t in manifest['tables'] if t['name'] == 'obs.csv'][0]
    entry['rows'] = 999
    entry['sha256'] = '0' * 64
    codes = _codes(schema.validate_practice_data(d, manifest))
    assert 'manifest.rows' in codes and 'manifest.sha256' in codes


# ---------------------------------------------------------------- конвертер: П5 и П2

def _copy_data(tmp_path, prefix, suffix):
    dst = tmp_path / f'{prefix}-{suffix}'
    shutil.copytree(_practice_dir(prefix), dst)
    return dst


def _tree(dir_path):
    return {p.relative_to(dir_path).as_posix(): p.read_bytes()
            for p in sorted(Path(dir_path).rglob('*')) if p.is_file()}


def _column_sum(path, column):
    header, rows = _read(path)
    i = header.index(column)
    return sum(float(row[i]) for row in rows if row[i] != '')


def test_env37_converter_p5_new_schema_and_numbers(tmp_path):
    """ENV-158: П5 → новая схема (роли, длинный ключ), числа не изменились, валидатор зелёный.

    ENV-37b перевёл П5 на схему, поэтому «старый» каталог здесь — уже каталог схемы:
    конвертер обязан отработать как no-op по числам, а источник остаться байт-в-байт.
    """
    old = _copy_data(tmp_path, 'П5', 'old')
    before = _tree(old)
    new = _copy_data(tmp_path, 'П5', 'new')
    res = conv.apply_dir(new, 'П5')
    assert res['problems'] == [], res['problems']
    assert sorted(res['applied']) == ['assignments.csv', 'orders.csv', 'truth.csv']

    header, rows = _read(new / 'truth.csv')
    assert header == ['scope', 'key', 'value', 'kind', 'unit']
    assert len(rows) == len(_read(old / 'truth.csv')[1]) == 20
    assert {row[0] for row in rows} == {'global'}
    kinds = {row[3] for row in rows}
    assert kinds <= set(schema.TRUTH_KINDS), kinds
    assert [row[2] for row in rows if row[1] == 'seed'][0] == '4'

    assert _read(new / 'assignments.csv')[0] == ['store_id', 'group']
    assert _read(new / 'orders.csv')[0] == ['order_id', 'store_id', 'delivery_min']

    res = conv.diff_dirs(old, new, 'П5')
    assert res['problems'] == [], res['problems']
    assert _column_sum(old / 'orders.csv', 'delivery_min') == _column_sum(new / 'orders.csv', 'delivery_min')

    manifest = schema.manifest_for_dir(new, 'П5',
                                       {'assignments.csv': 'assign_cluster', 'orders.csv': 'obs_cluster'},
                                       4, truth_file='truth.csv')
    assert schema.validate_practice_data(new, manifest) == []
    assert _tree(old) == before              # источник конвертера не переписан (ENV-37b: П5 уже по схеме)


def test_env37_converter_p2_rename_and_numbers(tmp_path):
    """§F: `revenue`→`revenue_rub` в П2; значения и статистики те же, запрещённого имени нет.

    ENV-37c перевёл П2 на схему, поэтому «старый» каталог здесь — уже каталог схемы:
    конвертер обязан отработать как no-op по числам, а источник остаться байт-в-байт.
    Ключ истины (`truth.csv`, длинный формат) объявлен в маппинге с ENV-37c-fix и не
    пересобирается — повторная запись даёт те же байты.
    """
    old = _copy_data(tmp_path, 'П2', 'old')
    new = _copy_data(tmp_path, 'П2', 'new')
    before = _tree(old)
    res = conv.apply_dir(new, 'П2')
    assert res['problems'] == [], res['problems']
    assert 'truth.csv' in res['applied'], res
    assert _read(new / 'truth.csv')[0] == ['scope', 'key', 'value', 'kind', 'unit']
    header, _ = _read(new / 'checkout_ab.csv')
    assert header == ['user_id', 'date', 'group', 'converted', 'revenue_rub',
                      'checkout_time_sec', 'payment_error']
    assert 'revenue' not in header
    assert _column_sum(old / 'checkout_ab.csv', 'revenue_rub') == _column_sum(new / 'checkout_ab.csv', 'revenue_rub')
    assert _tree(old) == before              # источник не переписан (ENV-37c: П2 уже по схеме)
    assert conv.diff_dirs(old, new, 'П2')['problems'] == []


def test_env37_check_writes_nothing(tmp_path):
    """`--check` ничего не пишет в `data/` и печатает отчёт по ролям и нарушениям."""
    d = _copy_data(tmp_path, 'П5', 'check')
    before = _tree(d)
    proc = subprocess.run([sys.executable, str(ENV / 'schema_convert.py'), '--check', str(d)],
                          capture_output=True, text=True, encoding='utf-8', cwd=str(ROOT))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert 'practice П5' in proc.stdout
    assert 'truth.csv → truth' in proc.stdout
    assert 'нарушений 0' in proc.stdout
    assert _tree(d) == before


def test_env37_diff_detector_red(tmp_path):
    """Детектор: подмена одного числа в копии после конвертации → `--diff` красный."""
    old = _copy_data(tmp_path, 'П2', 'old')
    new = _copy_data(tmp_path, 'П2', 'new')
    conv.apply_dir(new, 'П2')
    header, rows = _read(new / 'checkout_ab.csv')
    i = header.index('revenue_rub')
    rows[0][i] = str(float(rows[0][i]) + 1.0)
    _write(new, 'checkout_ab.csv', header, rows)
    res = conv.diff_dirs(old, new, 'П2')
    assert res['problems'], 'подмена числа не замечена'
    assert any('revenue_rub' in p for p in res['problems']), res['problems']


def test_env37_converter_refuses_excluded_practices(tmp_path):
    """ENV-37d-fix: закрытый список исключений пуст — конвертер знает все практики с `data/` (П1…П7);
    практика вне маппинга (П8) отказывает явной ошибкой, а не молчит и не пишет в каталог."""
    assert conv.EXCLUDED == {}
    for practice in ('П1', 'П2', 'П3', 'П4', 'П5', 'П6', 'П7'):
        assert conv.table_spec(practice, 'truth.csv') or practice == 'П3', practice
    assert conv.table_spec('П3', 'truth_pilot.csv') == {'role': 'truth', 'truth_long': True}
    unknown = Path(tmp_path) / 'П8. Нет такой'
    unknown.mkdir()
    _write(unknown, 'events.csv', ['user_id', 'ts', 'event', 'amount_rub'],
           [['1', '2026-09-07T10:00:00Z', 'purchase', '1.0']])
    res = conv.convert_dir(unknown, 'П8')
    assert res['errors'] == ['П8: нет маппинга миграции'], res['errors']
    assert res['tables'] == {} and (unknown / 'events.csv').is_file()


def test_env37_check_p1_and_p3_real_data_clean(tmp_path):
    """ENV-37d-fix/§F: `--check` на реальных `data/` П1 и П3 — rc 0, 0 нарушений, 0 ошибок миграции,
    роли из маппинга (`events`/`truth`, `panel`/`legend`/`truth`), каталог не меняется ни байтом.
    Данные П3 порождаются генератором (перегенерация с другим сидом структуру не меняет), поэтому
    тест держит структуру и валидатор, а не sha256 конкретного сида."""
    expected = {
        'П1': {'events.csv': 'events', 'truth.csv': 'truth'},
        'П3': {'sales.csv': 'panel', 'stores.csv': 'legend', 'truth_pilot.csv': 'truth'},
    }
    for practice, roles in expected.items():
        d = _copy_data(tmp_path, practice, 'check')
        before = _tree(d)
        proc = subprocess.run([sys.executable, str(ENV / 'schema_convert.py'), '--check', str(d)],
                              capture_output=True, text=True, encoding='utf-8', cwd=str(ROOT))
        assert proc.returncode == 0, f'{practice}: {proc.stdout}{proc.stderr}'
        assert f'practice {practice}' in proc.stdout, proc.stdout
        for name, role in roles.items():
            assert f'{name} → {role}' in proc.stdout, (practice, name, proc.stdout)
        assert 'нарушений 0, ошибок миграции 0' in proc.stdout, proc.stdout
        assert _tree(d) == before
        # валидатор по манифесту практики — тот же результат, что и через конвертер
        assert schema.validate_practice_data(d, schema.load_manifest(d)) == [], practice


# ---------------------------------------------------------------- форма модуля

def test_env37_schema_modules_are_stdlib():
    """Схема и конвертер — только stdlib: без pandas и numpy (§«Только stdlib»)."""
    for name in ('schema.py', 'schema_convert.py'):
        text = (ENV / name).read_text(encoding='utf-8')
        assert not re.search(r'^\s*(?:import|from)\s+(?:pandas|numpy)\b', text, re.M), name
    assert re.search(r'^\s*import csv$', (ENV / 'schema_convert.py').read_text(encoding='utf-8'), re.M)
