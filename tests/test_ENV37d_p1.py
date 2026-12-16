"""ENV-37d, П1 — синтетическая популяция практики «ЦПТ. Дельта-метод. Построение оценок и ДИ» (specs/ENV-37.md §A–F).

Ноутбук практики не менялся: переход на `data/` меняет все производные от данных числа, поэтому
по правилу задачи («меняются числа — остановись и опиши») миграция ноутбука вынесена в отдельную
задачу (reports/coder-ENV-37d-p1.md). Здесь проверяются данные и их готовность к миграции:

  ENV-152/154/155/156  `data/` П1 проходит валидатор без единой ошибки: роль `events`
                     (`user_id,ts,event,amount_rub`), `ts` UTC с `Z` внутри окна от понедельника,
                     `amount_rub` пусто ⇔ `event != purchase` (в П1 покупок без суммы нет);
  ENV-153             в `data/` нет запрещённых имён; отрицательный контроль — возврат `amount`
                     в копию краснеет (`column.forbidden`), пустая сумма и чужой `kind` — тоже;
  §D                  ключ длинный (`scope,key,value,kind,unit`), `kind`/`unit` закрытые, `start_date` —
                     понедельник; значения `realised` (средний чек, p95, выручка, доля повторных)
                     равны пересчёту по `events.csv` — числа подтверждены кодом, а не набраны;
  §E                  `manifest.json` формата `practice-data/1` совпадает с файлами (строки, sha256,
                     колонки), `data_seed` = ключ `seed`; раздача без `truth*`, `generate*.py`, `manifest.json`;
  ENV-157             два прогона генератора байт-в-байт равны закоммиченным данным;
  §F                  `--check` на П1 пока отвечает исключением 37a (П1 нет в маппинге конвертера —
                     границы задачи не разрешают править `env/schema_convert.py`; дыра закрыта
                     фиксацией сообщения); с маппингом `events`/`truth_long` в памяти `check_dir`
                     даёт 0 нарушений и 0 ошибок — данных для `--check` достаточно;
  содержание          популяция годится для практики: тяжёлый правый хвост выручки, заказы одного
                     клиента похожи (наивный ДИ по заказам занижает дисперсию среднего чека вдвое+),
                     доля повторных заказов внутри (0, 1) — конверсия осмысленна.
"""
import csv
import json
import math
import re
import shutil
import subprocess
import sys
import types
from datetime import date, timedelta
from pathlib import Path

from exec_helpers import ROOT

COURSE = ROOT / '1. Дизайн и анализ экспериментов'
ENV = ROOT / 'env'


def _load(name):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, str(ENV / f'{name}.py'))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


schema = _load('schema')
conv = _load('schema_convert')
practice = _load('practice')

P1 = next(d for d in COURSE.iterdir() if d.is_dir() and d.name.startswith('П1.')) / 'data'
GRAIN = {'events.csv': 'events', 'truth.csv': 'truth'}
SEED = 2028
START_DATE = '2025-09-01'
TRUTH_KEYS = {
    'seed', 'start_date', 'n_days', 'n_users',
    'share_retail', 'share_smb', 'share_wholesale',
    'base_orders_retail', 'base_orders_smb', 'base_orders_wholesale',
    'lam_orders_retail', 'lam_orders_smb', 'lam_orders_wholesale',
    'order_median_retail', 'order_median_smb', 'order_median_wholesale',
    'sigma_customer', 'sigma_within',
    'n_orders', 'mean_revenue_rub', 'repeat_rate', 'aov_rub', 'p95_order_rub',
}
REALISED = ('mean_revenue_rub', 'repeat_rate', 'aov_rub', 'p95_order_rub')


# ---------------------------------------------------------------- helpers

def _read(path):
    with open(path, encoding='utf-8', newline='') as fh:
        reader = csv.reader(fh)
        return next(reader), [row for row in reader]


def _errors(data):
    return schema.validate_practice_data(data, schema.load_manifest(data))


def _codes(errors):
    return [(e['code'], e['file'], e['column']) for e in errors]


def _key_map(data):
    header, rows = _read(Path(data) / 'truth.csv')
    assert header == ['scope', 'key', 'value', 'kind', 'unit']
    return {row[1]: row for row in rows}


def _copy_data(tmp_path, name='data'):
    dest = tmp_path / name
    shutil.copytree(P1, dest)
    return dest


def _rewrite_manifest_columns(data, rename):
    manifest = schema.load_manifest(data)
    for t in manifest['tables']:
        t['columns'] = [rename.get(c, c) for c in t['columns']]
    schema.save_manifest(manifest, data)


def _population(data):
    """Клиенты и заказы из `events.csv` (stdlib): суммы, счётчики, суммы заказов по клиентам."""
    header, rows = _read(Path(data) / 'events.csv')
    ui, ai = header.index('user_id'), header.index('amount_rub')
    sums, counts, values = {}, {}, {}
    for row in rows:
        u, a = row[ui], float(row[ai])
        sums[u] = sums.get(u, 0.0) + a
        counts[u] = counts.get(u, 0) + 1
        values.setdefault(u, []).append(a)
    return sums, counts, values


def _mean(xs):
    return math.fsum(xs) / len(xs)


def _var(xs, ddof=1):
    m = _mean(xs)
    return math.fsum((x - m) ** 2 for x in xs) / (len(xs) - ddof)


# ---------------------------------------------------------------- данные по схеме

def test_env37d_p1_real_data_validates_clean():
    """ENV-152/154/155/156: реальные `data/` П1 проходят валидатор без единой ошибки."""
    assert _errors(P1) == []


def test_env37d_p1_events_time_and_missing():
    """ENV-154/155: `purchase` с суммой > 0 (2 знака), `ts` UTC `Z` в окне от понедельника, заказ = (user_id, ts)."""
    header, rows = _read(P1 / 'events.csv')
    assert header == ['user_id', 'ts', 'event', 'amount_rub']
    assert all(len(r) == 4 and all(c != '' for c in r) for r in rows)
    ui, ti, ei, ai = range(4)
    assert {r[ei] for r in rows} == {'purchase'}
    assert all(float(r[ai]) > 0 and re.fullmatch(r'\d+\.\d{2}', r[ai]) for r in rows)
    start = date.fromisoformat(START_DATE)
    end = start + timedelta(days=int(_key_map(P1)['n_days'][2]))
    seen = set()
    for r in rows:
        assert schema.is_ts(r[ti]), r
        day = date.fromisoformat(r[ti][:10])
        assert start <= day < end, r
        key = (r[ui], r[ti])
        assert key not in seen, f'два события одного заказа: {key}'
        seen.add(key)
    assert len({r[ui] for r in rows}) == int(_key_map(P1)['n_users'][2])


def test_env37d_p1_forbidden_names_gone_in_data(tmp_path):
    """ENV-153: в шапках `data/` нет запрещённых имён; детектор: `amount` → `column.forbidden`."""
    for name in ('events.csv', 'truth.csv'):
        header, _ = _read(P1 / name)
        assert not [c for c in header if schema.forbidden_reason(c)], header
    data = _copy_data(tmp_path)
    path = data / 'events.csv'
    path.write_text(path.read_text(encoding='utf-8').replace('user_id,ts,event,amount_rub',
                                                              'user_id,ts,event,amount', 1), encoding='utf-8')
    _rewrite_manifest_columns(data, {'amount_rub': 'amount'})
    codes = _codes(_errors(data))
    assert ('column.forbidden', 'events.csv', 'amount') in codes
    assert ('column.required', 'events.csv', 'amount_rub') in codes


def test_env37d_p1_detector_empty_amount_and_bad_kind_red(tmp_path):
    """Детектор §C/§D: пустая сумма покупки и чужой `kind` в ключе краснеют."""
    data = _copy_data(tmp_path)
    header, rows = _read(data / 'events.csv')
    ai = header.index('amount_rub')
    rows[0][ai] = ''
    with open(data / 'events.csv', 'w', encoding='utf-8', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)
    assert ('value.empty', 'events.csv', 'amount_rub') in _codes(_errors(data))

    data = _copy_data(tmp_path, 'data2')
    path = data / 'truth.csv'
    path.write_text(path.read_text(encoding='utf-8').replace(',realised,₽', ',truth,₽', 1), encoding='utf-8')
    codes = _codes(_errors(data))
    assert [c for c in codes if c[0] == 'truth.kind' and c[1] == 'truth.csv'], codes


# ---------------------------------------------------------------- ключ истины §D

def test_env37d_p1_truth_long_key_from_generator():
    """§D: ключ длинный, `scope=global`, закрытые `kind`/`unit`, `start_date` — понедельник, сид = data_seed."""
    header, rows = _read(P1 / 'truth.csv')
    assert header == ['scope', 'key', 'value', 'kind', 'unit']
    assert {r[0] for r in rows} == {'global'} and len(rows) == len(TRUTH_KEYS)
    by_key = _key_map(P1)
    assert set(by_key) == TRUTH_KEYS
    assert {r[3] for r in rows} <= set(schema.TRUTH_KINDS)
    assert {r[4] for r in rows} <= set(schema.TRUTH_UNITS)
    assert by_key['seed'][2] == str(SEED) == str(schema.load_manifest(P1)['data_seed'])
    assert by_key['start_date'][2] == START_DATE and by_key['start_date'][4] == 'date'
    assert schema.is_monday(START_DATE)
    assert all(by_key[k][3] == 'realised' for k in REALISED)
    assert by_key['n_users'][3] == by_key['n_orders'][3] == 'count'
    assert {by_key[k][4] for k in ('mean_revenue_rub', 'aov_rub', 'p95_order_rub')} == {'₽'}
    assert by_key['repeat_rate'][4] == 'доля'


def test_env37d_p1_truth_realised_recomputed_from_events():
    """§D/числа: `realised`-значения ключа равны пересчёту по `events.csv` (допуск 1e-9 относительный)."""
    by_key = _key_map(P1)
    sums, counts, values = _population(P1)
    rev = list(sums.values())
    n_ord = [counts[u] for u in sums]
    orders = [a for v in values.values() for a in v]
    p95 = sorted(orders)[min(max(math.ceil(len(orders) * 0.95), 1), len(orders)) - 1]
    expect = {
        'n_users': len(sums), 'n_orders': len(orders),
        'mean_revenue_rub': _mean(rev), 'repeat_rate': sum(1 for k in n_ord if k > 1) / len(n_ord),
        'aov_rub': math.fsum(rev) / sum(n_ord), 'p95_order_rub': p95,
    }
    for key, want in expect.items():
        got = float(by_key[key][2])
        assert math.isclose(got, want, rel_tol=1e-9, abs_tol=0), (key, got, want)


def test_env37d_p1_population_fits_lesson():
    """Содержание: тяжёлый хвост выручки (p99/медиана > 10), кластеризация заказов клиента
    (наивная дисперсия среднего чека занижена более чем вдвое против дельта-метода по клиентам),
    доля повторных заказов внутри (0, 1)."""
    sums, counts, values = _population(P1)
    rev = sorted(sums.values())
    median = rev[len(rev) // 2]
    p99 = rev[min(math.ceil(len(rev) * 0.99), len(rev)) - 1]
    assert p99 / median > 10
    repeat = sum(1 for k in counts.values() if k > 1) / len(counts)
    assert 0.5 < repeat < 0.95
    orders = [a for v in values.values() for a in v]
    r_hat = math.fsum(orders) / len(orders)
    naive_var = _var(orders) / len(orders)
    xs, ys = list(sums.values()), list(counts.values())
    mx, my = _mean(xs), _mean(ys)
    vx, vy = _var(xs), _var(ys)
    cxy = math.fsum((x - mx) * (y - my) for x, y in zip(xs, ys)) / (len(xs) - 1)
    delta_var = (vx / my**2 + mx**2 * vy / my**4 - 2 * mx * cxy / my**3) / len(xs)
    assert r_hat > 0 and delta_var / naive_var > 2, (delta_var, naive_var)


# ---------------------------------------------------------------- манифест §E, раздача

def test_env37d_p1_manifest_follows_practice_data_1():
    """§E: манифест `practice-data/1`, строки/sha256/колонки и truth sha256 совпадают с файлами; истины нет."""
    manifest = schema.load_manifest(P1)
    assert manifest['schema'] == schema.SCHEMA_ID and manifest['practice'] == 'П1'
    assert manifest['data_seed'] == SEED and manifest['timezone'] == 'UTC'
    assert manifest['grain'] == GRAIN
    header, rows = _read(P1 / 'events.csv')
    (entry,) = manifest['tables']
    assert entry['name'] == 'events.csv' and entry['rows'] == len(rows) == int(_key_map(P1)['n_orders'][2])
    assert entry['columns'] == header and entry['sha256'] == schema._sha256(P1 / 'events.csv')
    truth = manifest['truth']
    assert truth['file'] == 'truth.csv' and truth['rows'] == len(TRUTH_KEYS)
    assert truth['sha256'] == schema._sha256(P1 / 'truth.csv')
    flat = json.dumps(manifest, ensure_ascii=False)
    assert 'aov_rub' not in flat and 'p95_order_rub' not in flat and 'repeat_rate' not in flat


def test_env37d_p1_data_files_lf_without_bom():
    """§E: файлы `data/` — UTF-8 без BOM, `\n`."""
    for path in sorted(P1.iterdir()):
        if path.suffix in ('.csv', '.json', '.py'):
            raw = path.read_bytes()
            assert not raw.startswith(b'\xef\xbb\xbf') and b'\r' not in raw, path.name


def test_env37d_p1_handout_without_truth_and_manifest(tmp_path):
    """§D: раздача П1 — только `events.csv`, без `truth*`, `generate*.py` и `manifest.json`."""
    lesson = types.SimpleNamespace(folder=P1.parent, slug='p1', notebook=P1.parent / 'practice.ipynb')
    rels = practice.copy_handout_data(lesson, tmp_path / 'p1')
    assert rels == ['events.csv'], rels


# ---------------------------------------------------------------- конвертер §F

def test_env37d_p1_check_excluded_until_converter_mapping():
    """§F (дыра, к фиксу): `--check` на П1 отвечает исключением 37a и не пишет в `data/`; данные не меняются."""
    before = {p.name: p.read_bytes() for p in P1.iterdir()}
    proc = subprocess.run([sys.executable, str(ENV / 'schema_convert.py'), '--check', str(P1)],
                          capture_output=True, text=True, encoding='utf-8', cwd=str(ROOT))
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert 'practice П1' in proc.stdout and 'П1: исключение 37a' in proc.stdout
    assert 'нарушений 0, ошибок миграции 1' in proc.stdout
    assert {p.name: p.read_bytes() for p in P1.iterdir()} == before


def test_env37d_p1_ready_for_check_once_mapped(monkeypatch):
    """§F: с маппингом `events`/`truth_long` для П1 в памяти `check_dir` даёт 0 нарушений и 0 ошибок —
    данных достаточно, не хватает только записи конвертера (за границами задачи)."""
    monkeypatch.setattr(conv, 'EXCLUDED', {k: v for k, v in conv.EXCLUDED.items() if k != 'П1'})
    monkeypatch.setitem(conv.TABLES, 'П1', {'events.csv': {'role': 'events'},
                                            'truth.csv': {'role': 'truth', 'truth_long': True}})
    result = conv.check_dir(P1)
    assert result['practice'] == 'П1' and result['errors'] == []
    assert [f['name'] for f in result['files']] == ['events.csv', 'truth.csv']
    assert result['violations'] == [] and result['data_seed'] == SEED
    assert [f['name'] for f in result['files']] == ['events.csv', 'truth.csv']


# ---------------------------------------------------------------- генератор §E

def test_env37d_p1_generator_reproduces_committed_data(tmp_path):
    """ENV-157: два прогона генератора дают те же файлы, и они равны закоммиченным данным."""
    outs = []
    for tag in ('a', 'b'):
        out = tmp_path / tag
        out.mkdir()
        proc = subprocess.run([sys.executable, str(P1 / 'generate_data.py'), '--out', str(out)],
                              capture_output=True, cwd=str(ROOT))
        assert proc.returncode == 0, proc.stderr.decode('utf-8', 'replace')[-2000:]
        outs.append(out)
    for name in ('events.csv', 'truth.csv', 'manifest.json'):
        a = (outs[0] / name).read_bytes()
        assert a == (outs[1] / name).read_bytes() == (P1 / name).read_bytes(), name


# ---------------------------------------------------------------- ноутбук §F

def test_env37d_p1_notebook_on_data_without_network():
    """Ноутбук П1 читает `data/events.csv`, не тянет сеть (kagglehub/%pip/URL данных) и не хранит
    констант истины: `TRUE_AOV`/`TRUE_P95` — вычисления, ключ `truth.csv` читает только check-ячейка."""
    nb = json.loads((P1.parent / 'practice.ipynb').read_text(encoding='utf-8'))
    code = [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code']
    assert any('pd.read_csv("data/events.csv")' in s for s in code)
    assert not any('kagglehub' in s or '%pip' in s or 'http' in s for s in code)
    assert not any(re.search(r'^TRUE_\w+\s*=\s*[\d.]+', s, re.M) for s in code)
    readers = [s for s in code if 'truth.csv' in s and 'read_csv' in s]
    assert len(readers) == 1 and 'exists()' in readers[0] and 'assert' in readers[0], readers
    md = ' '.join(''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'markdown')
    assert 'Online Retail' not in md and 'kagglehub' not in md
