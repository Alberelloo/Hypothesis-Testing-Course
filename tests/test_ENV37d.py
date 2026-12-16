"""ENV-37d — практика П3 переведена с Rossmann/Kaggle на синтетические данные единой схемы
(specs/ENV-37.md §A–F; генератор — `data/generate_data.py`, вся панель порождается без сети).

Что проверяется:

  §A–C/ENV-152/155/156  реальные `data/` П3: датировки `YYYY-MM-DD`, только открытые дни (пн–сб, кроме
                        праздников), выручка > 0, ключ-композит без дублей; валидатор schema (роль `panel`
                        и паспорт магазина зарегистрированы в env/schema.py, ENV-37d-fix) даёт 0 ошибок;
  §D                   ключ истины `truth_pilot.csv` длинный (`scope,key,value,kind,unit`), `kind`/`unit` из
                       закрытых списков, значения — константы генератора (TRUE_PARAMS); `--check` П3 — rc 0;
  §E                   `manifest.json` practice-data/1: строки/sha256/колонки совпадают с файлами, `data_seed`
                       2042, grain по ролям; раздача без `truth*`, `manifest.json`, `generate*.py`, в заголовках
                       раздачи нет имён ключа; детектор: колонка ключа в копии наблюдений краснеет, правка
                       значения в `sales.csv` ловится sha256 манифеста;
  ENV-157              генератор воспроизводит закоммиченные файлы (быстрый тест — один прогон; slow — два);
  ENV-153/36           в коде ноутбука нет kagglehub и старых имён Rossmann (`Store`, `Sales`, `StoreType`…),
                       чтение идёт по словарю схемы; ключ читают только solution-ячейки;
  числа                выводы ноутбука о данных (магазины/недели/строки, 855 пригодных, 80/60/20 пула,
                       40 в списке, 26 с нехваткой) равны пересчёту по CSV.
"""
import csv
import json
import re
import shutil
import subprocess
import sys
import types
from pathlib import Path

import pytest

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

P3_DIR = next(d for d in COURSE.iterdir() if d.is_dir() and d.name.startswith('П3.'))
P3 = P3_DIR / 'data'
GEN = P3 / 'generate_data.py'
GRAIN = {'sales.csv': 'panel', 'stores.csv': 'legend', 'truth_pilot.csv': 'truth'}
SEED = 2042
PASSPORT = ('store_type', 'assortment', 'competition_distance', 'promo2')
STORE_KEYS = {'traffic_uplift', 'check_uplift', 'stockout_if_treated'}
GLOBAL_KEYS = {'check_uplift_a', 'check_uplift_other', 'traffic_uplift_mean', 'store_noise', 'seed',
               'start_date', 'wave2_start'}


# ---------------------------------------------------------------- helpers

def _read(path):
    with open(path, encoding='utf-8', newline='') as fh:
        reader = csv.reader(fh)
        return next(reader), [row for row in reader]


def _write(dir_path, name, header, rows):
    path = Path(dir_path) / name
    with open(path, 'w', encoding='utf-8', newline='') as fh:
        writer = csv.writer(fh, lineterminator='\n')
        writer.writerow(header)
        writer.writerows(rows)
    return path


def _errors(data):
    return schema.validate_practice_data(data, schema.load_manifest(data))


def _codes(errors):
    return {(e['code'], e['file'], e['column']) for e in errors}


def _nb():
    return json.loads((P3_DIR / 'practice.ipynb').read_text(encoding='utf-8'))


def _cell_src(cell):
    s = cell.get('source') or ''
    return ''.join(s) if isinstance(s, list) else s


def _cell_out(cell):
    out = []
    for o in cell.get('outputs') or []:
        if o.get('output_type') == 'stream':
            t = o.get('text') or ''
            out.append(''.join(t) if isinstance(t, list) else t)
        elif 'data' in o and 'text/plain' in o['data']:
            t = o['data']['text/plain']
            out.append(''.join(t) if isinstance(t, list) else t)
    return ''.join(out)


def _output_with(nb, pattern):
    rx = re.compile(pattern)
    for cell in nb['cells']:
        if cell.get('cell_type') == 'code' and rx.search(_cell_out(cell)):
            return _cell_out(cell)
    raise AssertionError(f'в ноутбуке нет вывода по шаблону {pattern!r}')


def _tree(d):
    return {p.relative_to(d).as_posix(): p.read_bytes()
            for p in sorted(Path(d).rglob('*')) if p.is_file() and '__pycache__' not in p.parts}


def _truth(data):
    header, rows = _read(Path(data) / 'truth_pilot.csv')
    assert header == ['scope', 'key', 'value', 'kind', 'unit']
    return {(row[0], row[1]): row for row in rows}


def _run_gen(out):
    proc = subprocess.run([sys.executable, str(GEN), '--out', str(out)],
                          capture_output=True, cwd=str(ROOT))
    assert proc.returncode == 0, proc.stderr.decode('utf-8', 'replace')[-2000:]
    for pyc in P3.glob('__pycache__'):
        shutil.rmtree(pyc, ignore_errors=True)


def _tmp_copy(tmp_path, name='П3-copy'):
    """Копия `data/` П3 во временной папке: детекторы ломают копию, оригинал не трогают.
    Имя папки начинается с «П3», чтобы `practice_of()` распознал практику в `--check`."""
    dest = Path(tmp_path) / name
    shutil.copytree(P3, dest, ignore=shutil.ignore_patterns('__pycache__'))
    return dest


# ---------------------------------------------------------------- данные по схеме

def test_env37d_p3_dates_open_days_and_key():
    """§B/§C: `date` YYYY-MM-DD пн–сб, праздники закрыты, выручка > 0, ключ (store_id, date) уникален."""
    import pandas as pd
    sales = pd.read_csv(P3 / 'sales.csv')
    assert list(sales.columns) == ['store_id', 'date', 'revenue_rub', 'customers']
    assert sales['date'].str.fullmatch(r'\d{4}-\d{2}-\d{2}').all()
    dates = pd.to_datetime(sales['date'])
    # 133 недель с пн 2013-01-07: 7 января — праздник (сеть закрыта), последнее воскресенье 2015-07-26 закрыто
    assert dates.min() == pd.Timestamp('2013-01-08') and dates.max() == pd.Timestamp('2015-07-25')
    assert not (dates.dt.day_of_week == 6).any(), 'воскресенья закрыты'
    holidays = {'01-01', '01-07', '03-08', '05-01', '12-25', '12-26'}
    assert not dates.dt.strftime('%m-%d').isin(holidays).any(), 'праздники закрыты всей сетью'
    assert (sales['revenue_rub'] > 0).all() and (sales['customers'] > 0).all()
    assert sales['customers'].dtype.kind == 'i' and sales['revenue_rub'].dtype.kind == 'f'
    assert not sales.duplicated(['store_id', 'date']).any()
    assert sales['store_id'].nunique() == 1115 and len(sales) == 845696


def test_env37d_p3_passport_and_legend():
    """§A: паспорт = словарь + флаги легенды; 855 пригодных, пул 80 (60 формата a), список 40, 26 без товара."""
    import pandas as pd
    stores = pd.read_csv(P3 / 'stores.csv')
    assert list(stores.columns) == ['store_id', *PASSPORT, 'in_pool', 'business_list']
    assert len(stores) == 1115 and stores['store_id'].astype(str).tolist() == [str(i) for i in range(1, 1116)]
    for col in ('in_pool', 'business_list', 'promo2'):
        assert set(stores[col]) <= {0, 1}, col
    pool, listed = stores[stores['in_pool'] == 1], stores[stores['business_list'] == 1]
    assert len(pool) == 80 and (pool['store_type'] == 'a').sum() == 60
    assert len(listed) == 40 and not (pool['store_id'].isin(listed['store_id'])).any()
    assert '13' not in pool['store_id'].astype(str).tolist() and 13 not in pool['store_id'].tolist()
    # пригодные магазины: все 133 недели с продажами и ≥ 4 открытыми днями — ровно 855
    sales = pd.read_csv(P3 / 'sales.csv')
    sales['week'] = pd.to_datetime(sales['date']).dt.to_period('W-SUN')
    grid = sales.groupby(['week', 'store_id']).size().unstack()
    good = grid.columns[(grid.notna().all()) & (grid >= 4).all()]
    assert len(good) == 855 and 13 not in good
    assert set(pool['store_id']) <= set(good) and set(listed['store_id']) <= set(good)
    # ключ истины: параметры сценария (`global`) + истина по каждому пригодному магазину (пилот набирают из них)
    truth = _truth(P3)
    scopes = {s for s, _ in truth}
    assert scopes == {'global', *map(str, good)}
    stockout = {int(s) for (s, k), row in truth.items() if k == 'stockout_if_treated' and row[2] == '1.0'}
    assert len(stockout) == 26 and stockout <= set(pool['store_id'])


def test_env37d_p3_validates_clean():
    """ENV-152/155/156 + §A: валидатор на П3 — 0 ошибок (роль `panel` и паспорт магазина в env/schema.py,
    ENV-37d-fix); ни одной ошибки утечки/даты/запрещённого имени/манифеста."""
    errors = _errors(P3)
    assert errors == [], errors
    assert not [c for c in _codes(errors) if c[0] in ('truth.leak', 'column.forbidden', 'date.format',
                                                      'manifest.sha256', 'manifest.rows', 'manifest.columns',
                                                      'table.undeclared', 'role.unknown', 'column.unknown')]


def test_env37d_p3_check_zero(tmp_path):
    """§F: `--check` на П3 — rc 0, 0 нарушений, 0 ошибок миграции, ничего не пишет; П3 не в исключениях."""
    d = _tmp_copy(tmp_path)
    before = _tree(d)
    proc = subprocess.run([sys.executable, '-m', 'env.schema_convert', '--check', str(d)],
                          capture_output=True, text=True, encoding='utf-8', cwd=str(ROOT))
    assert _tree(d) == before
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert 'нарушений 0, ошибок миграции 0' in proc.stdout, proc.stdout
    assert 'П3' not in conv.EXCLUDED
    assert set(conv.EXCLUDED) == set(), conv.EXCLUDED


def test_env37d_manifest_follows_practice_data_1():
    """§E: манифест practice-data/1, строки/sha256/колонки и sha ключа совпадают с файлами; значений истины нет."""
    manifest = schema.load_manifest(P3)
    assert manifest['schema'] == schema.SCHEMA_ID and manifest['practice'] == 'П3'
    assert manifest['data_seed'] == SEED and manifest['timezone'] == 'UTC'
    assert manifest['grain'] == GRAIN
    tables = {t['name']: t for t in manifest['tables']}
    assert set(tables) == set(GRAIN) - {'truth_pilot.csv'}
    for file in tables:
        header, rows = _read(P3 / file)
        entry = tables[file]
        assert entry['rows'] == len(rows) and entry['columns'] == header, file
        assert entry['sha256'] == schema._sha256(P3 / file), file
    truth = manifest['truth']
    assert truth['file'] == 'truth_pilot.csv'
    assert truth['rows'] == len(_read(P3 / 'truth_pilot.csv')[1]) == 855 * 3 + 7
    assert truth['sha256'] == schema._sha256(P3 / 'truth_pilot.csv')
    flat = json.dumps(manifest, ensure_ascii=False)
    assert 'stockout' not in flat and 'uplift' not in flat and '0.05' not in flat


def test_env37d_truth_long_key_from_generator():
    """§D: ключ длинный, kind/unit из закрытых списков, значения — константы TRUE_PARAMS генератора."""
    truth = _truth(P3)
    kinds = {row[3] for row in truth.values()}
    units = {row[4] for row in truth.values()}
    assert kinds <= set(schema.TRUTH_KINDS) and units <= set(schema.TRUTH_UNITS)
    glob = {k: row for (s, k), row in truth.items() if s == 'global'}
    assert set(glob) == GLOBAL_KEYS
    assert glob['seed'][2] == str(SEED) and glob['seed'][3] == 'seed'
    assert glob['start_date'][2] == '2015-02-02' and glob['wave2_start'][2] == '2015-05-04'
    assert glob['start_date'][4] == glob['wave2_start'][4] == 'date'
    assert glob['check_uplift_a'][2] == '0.05' and glob['check_uplift_other'][2] == '0.025'
    assert glob['check_uplift_a'][4] == glob['check_uplift_other'][4] == 'доля'
    assert -0.012 - 0.002 < float(glob['traffic_uplift_mean'][2]) < -0.012 + 0.002
    stores = {k for s, k in truth if s != 'global'}
    assert stores == STORE_KEYS
    per_store = {(s, k): row[2] for (s, k), row in truth.items() if s != 'global'}
    assert all(v in ('0.0', '1.0') for (s, k), v in per_store.items() if k == 'stockout_if_treated')
    # эффект чека по магазинам — параметры сценария плюс шум 0.01: средние по форматам ≈ 0.05 / 0.025
    import pandas as pd
    stores = pd.read_csv(P3 / 'stores.csv', dtype={'store_id': str})
    stores['check'] = [float(per_store.get((s, 'check_uplift'), 'nan')) for s in stores['store_id']]
    is_a = stores['store_type'] == 'a'
    assert abs(stores.loc[is_a, 'check'].mean() - 0.05) < 0.005
    assert abs(stores.loc[~is_a, 'check'].mean() - 0.025) < 0.005
    assert -0.02 < stores['check'].min() and stores['check'].max() < 0.1


def test_env37d_data_files_lf_without_bom():
    """§E: CSV и манифест — UTF-8 без BOM, `\\n`; в data/ нет старых файлов Rossmann."""
    for path in list(P3.glob('*.csv')) + [P3 / 'manifest.json']:
        raw = path.read_bytes()
        assert not raw.startswith(b'\xef\xbb\xbf') and b'\r\n' not in raw, path.name
    names = {p.name for p in P3.iterdir() if p.name != '__pycache__'}
    assert names == {'generate_data.py', 'sales.csv', 'stores.csv', 'truth_pilot.csv', 'manifest.json'}, names
    assert 'kagglehub' not in GEN.read_text(encoding='utf-8')


# ---------------------------------------------------------------- генератор

def test_env37d_generator_reproduces_committed_data(tmp_path):
    """ENV-157 (быстрый): один прогон генератора = закоммиченные файлы байт-в-байт; сид в манифесте."""
    out = tmp_path / 'a'
    out.mkdir()
    _run_gen(out)
    for path in sorted(P3.glob('*.csv')) + [P3 / 'manifest.json']:
        assert (out / path.name).read_bytes() == path.read_bytes(), path.name
    assert json.loads((out / 'manifest.json').read_text(encoding='utf-8'))['data_seed'] == SEED


@pytest.mark.slow
def test_env37d_generator_two_runs_same_bytes(tmp_path):
    """ENV-157/§E (slow): два прогона — байт-в-байт одинаковые файлы (и равны закоммиченным)."""
    outs = []
    for tag in ('a', 'b'):
        out = tmp_path / tag
        out.mkdir()
        _run_gen(out)
        outs.append(out)
    for path in sorted(P3.glob('*.csv')) + [P3 / 'manifest.json']:
        a, b = (outs[0] / path.name).read_bytes(), (outs[1] / path.name).read_bytes()
        assert a == b == path.read_bytes(), path.name
    assert not (P3 / '__pycache__').exists()


# ---------------------------------------------------------------- раздача и детектор

def _handout(tmp_path, src=P3):
    lesson = types.SimpleNamespace(folder=P3_DIR, slug='p3', notebook=P3_DIR / 'practice.ipynb')
    dest = tmp_path / 'handout' / 'data'
    if src != P3:
        lesson = types.SimpleNamespace(folder=tmp_path, slug='p3', notebook=tmp_path / 'practice.ipynb')
        rels = practice._copy_handout_data_src(src, dest)
    else:
        rels = practice.copy_handout_data(lesson, dest)
    return dest, rels


def _truth_names_in_headers(dest):
    names = STORE_KEYS | GLOBAL_KEYS
    found = set()
    for path in sorted(Path(dest).glob('*.csv')):
        header, _ = _read(path)
        found |= {(path.name, c) for c in header if c in names or c.startswith('truth')}
    return found


def test_env37d_handout_without_truth_and_key_names(tmp_path):
    """§D/§E: раздача П3 без `truth*`, `manifest.json`, `generate*.py`; в заголовках раздачи нет имён ключа."""
    dest, rels = _handout(tmp_path)
    assert {Path(r).name for r in rels} == {'sales.csv', 'stores.csv'}, rels
    assert not [r for r in rels if Path(r).name.startswith(('truth', 'generate'))], rels
    assert 'manifest.json' not in rels
    assert _truth_names_in_headers(dest) == set()
    for r in rels:
        assert (dest / r).read_bytes() == (P3 / Path(r).name).read_bytes(), r


def test_env37d_detector_truth_column_in_copy_red(tmp_path):
    """Детектор: колонка ключа (`stockout_if_treated`) в копии паспорта — валидатор и раздача краснеют."""
    broken = _tmp_copy(tmp_path, 'П3-broken')
    header, rows = _read(broken / 'stores.csv')
    truth = _truth(broken)
    _write(broken, 'stores.csv', header + ['stockout_if_treated'],
           [row + [truth.get((row[0], 'stockout_if_treated'), ['', '', '0.0'])[2]] for row in rows])
    manifest = schema.manifest_for_dir(broken, 'П3', GRAIN, SEED, truth_file='truth_pilot.csv')
    schema.save_manifest(manifest, broken)
    codes = _codes(_errors(broken))
    assert ('column.forbidden', 'stores.csv', 'stockout_if_treated') in codes, codes   # имя ключа ≠ колонка данных
    assert codes - _codes(_errors(P3)) == {('column.forbidden', 'stores.csv', 'stockout_if_treated'),
                                           ('column.extra', 'stores.csv', 'stockout_if_treated')}
    _, rels = _handout(tmp_path, src=broken)
    assert 'stores.csv' in rels and _truth_names_in_headers(tmp_path / 'handout' / 'data') == {('stores.csv', 'stockout_if_treated')}


def test_env37d_detector_edited_value_breaks_manifest_sha(tmp_path):
    """Детектор: правка одного значения `stores.csv` (без пересборки манифеста) ловится sha256 манифеста."""
    broken = _tmp_copy(tmp_path)
    header, rows = _read(broken / 'stores.csv')
    vi = header.index('competition_distance')
    rows[0][vi] = str(int(rows[0][vi]) + 1)
    _write(broken, 'stores.csv', header, rows)
    codes = _codes(_errors(broken))
    assert ('manifest.sha256', 'stores.csv', '') in codes, codes
    assert codes == {('manifest.sha256', 'stores.csv', '')}
    assert _codes(_errors(P3)) == set()


def test_env37d_detector_edited_sales_value_breaks_manifest_sha(tmp_path):
    """Детектор: правка значения `sales.csv` без пересборки манифеста ловится sha256 манифеста."""
    broken = _tmp_copy(tmp_path, 'П3-sales')
    header, rows = _read(broken / 'sales.csv')
    vi = header.index('revenue_rub')
    rows[0][vi] = f'{float(rows[0][vi]) + 1:.2f}'
    _write(broken, 'sales.csv', header, rows)
    codes = _codes(_errors(broken))
    assert ('manifest.sha256', 'sales.csv', '') in codes, codes
    assert codes == {('manifest.sha256', 'sales.csv', '')}


# ---------------------------------------------------------------- ноутбук

ROSSMANN_NAMES = ('kagglehub', 'dataset_download', '"Store"', '"Sales"', '"Date"', '"Open"', '"Customers"',
                  'StoreType', 'Assortment', 'CompetitionDistance', 'Promo2', 'pilot_stores')


def test_env37d_notebook_reads_schema_names_only():
    """ENV-153/ENV-36: в коде ноутбука нет kagglehub и старых имён; чтение — по словарю схемы."""
    nb = _nb()
    code = [(i, c) for i, c in enumerate(nb['cells']) if c.get('cell_type') == 'code']
    text = '\n'.join(_cell_src(c) for _, c in code)
    for old in ROSSMANN_NAMES:
        assert old not in text, old
    for new in ('Path("data/sales.csv")', 'Path("data/stores.csv")', 'quote(REPO_PATH)', '"store_id"', '"date"',
                '"revenue_rub"', '"store_type"', '"assortment"', '"competition_distance"', '"promo2"',
                '"in_pool"', '"business_list"'):
        assert new in text, new
    readers = [_cell_src(c) for _, c in code if 'read_csv' in _cell_src(c)]
    assert len(readers) == 2 and all('RAW + quote(' in r for r in readers)
    # конвенция репозитория (B01 INV-3a): LOCAL_PATH/REPO_PATH пары + сырой URL + quote(REPO_PATH) в той же ячейке
    first = readers[0]
    for name in ('sales.csv', 'stores.csv'):
        assert f'LOCAL_PATH = Path("data/{name}")' in first and f'REPO_PATH = "1. Дизайн и анализ экспериментов/П3. Тестирование в оффлайн/data/{name}"' in first
    assert first.count('quote(REPO_PATH)') == 2 and 'raw.githubusercontent.com/Alberelloo/Hypothesis-Testing-Course/main/' in first


def test_env37d_truth_reaches_notebook_only_via_key_file():
    """§D: ключ истины ноутбук читает только из `truth_pilot.csv` (одна ячейка сценария); констант
    генератора (`TRUE_PARAMS`) и значений ключа в коде нет — в раздаче файл отсутствует (тест выше)."""
    nb = _nb()
    code = [(i, c) for i, c in enumerate(nb['cells']) if c.get('cell_type') == 'code']
    readers = [c for _, c in code if practice.KEY_RX.search(_cell_src(c))]
    assert len(readers) == 1 and readers[0]['id'] == 'cell-041'
    src = _cell_src(readers[0])
    assert 'TRUTH_PATH = Path("data/truth_pilot.csv")' in src and 'quote(TRUTH_REPO_PATH)' in src and 'apply_pilot' in src
    text = '\n'.join(_cell_src(c) for _, c in code)
    assert 'TRUE_PARAMS' not in text
    assert text.count('truth[') == 3          # traffic_uplift, check_uplift, stockout_if_treated — только в ячейке чтения


def test_env37d_notebook_numbers_match_data():
    """Выводы о данных = пересчёт по CSV: 1115 магазинов, 133 недели, 845 696 строк, 855 пригодных, пул 80/60/20."""
    import pandas as pd
    nb = _nb()
    text = _output_with(nb, r'Магазинов: \d+, недель: \d+, строк: [\d,]+')
    m = re.search(r'Магазинов: (\d+), недель: (\d+), строк: ([\d,]+)', text)
    sales = pd.read_csv(P3 / 'sales.csv', usecols=['store_id', 'date'])
    weeks = pd.to_datetime(sales['date']).dt.to_period('W-SUN').nunique()
    assert (int(m.group(1)), int(m.group(2)), int(m.group(3).replace(',', ''))) == (sales['store_id'].nunique(), weeks, len(sales))
    text = _output_with(nb, r'Осталось \d+ из \d+ магазинов')
    left, total = map(int, re.search(r'Осталось (\d+) из (\d+)', text).groups())
    assert (left, total) == (855, 1115)
    stores = pd.read_csv(P3 / 'stores.csv')
    pool, listed = stores[stores['in_pool'] == 1], stores[stores['business_list'] == 1]
    text = _output_with(nb, r'Пул первой волны: \d+ магазинов')
    m = re.search(r'Пул первой волны: (\d+) магазинов, форматы: (\{[^}]*\})', text)
    assert int(m.group(1)) == len(pool) == 80
    assert eval(m.group(2)) == pool['store_type'].value_counts().to_dict()   # noqa: S307 — литерал вывода ячейки
    text = _output_with(nb, r'Вторая волна: \d+ магазинов из списка директора')
    assert int(re.search(r'Вторая волна: (\d+) магазинов', text).group(1)) == len(listed) == 40


def test_env37d_notebook_outputs_executed_on_synthetic_data():
    """Выводы ноутбука — от синтетических данных (seed 2042), не от Rossmann: ICC 0.76 / DE 27.6 (Rossmann: 0.73 / 26.7),
    между 0.119 / внутри 0.038 (Rossmann 0.106 / 0.036), строк 845 696 (Rossmann 1 004 945)."""
    nb = _nb()
    text = _output_with(nb, r'ICC = [\d.]+')
    assert 'между магазинами 0.119, внутри магазина 0.038' in text
    assert 'ICC = 0.76, эффект дизайна для 36 дней пилота: 27.6' in text
    assert 'ICC = 0.73' not in text and '26.7' not in text and '0.106' not in text
    all_text = '\n'.join(_cell_out(c) for c in nb['cells'])
    assert '1,004,945' not in all_text and '10.88%' not in all_text
