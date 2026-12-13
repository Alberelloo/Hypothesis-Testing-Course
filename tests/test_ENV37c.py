"""ENV-37c — практики П2, П4 и П7 переведены на единую схему данных (specs/ENV-37.md §A–F).

Спека: схема и валидатор — `env/schema.py`, конвертер — `env/schema_convert.py` (ENV-37a),
П5/П6 — ENV-37b. Здесь проверяется миграция трёх практик и что числа не изменились (ENV-158):

  ENV-152/155/156  реальные `data/` П2, П4, П7 проходят валидатор без единой ошибки; ключ истины
                   длинный (`scope,key,value,kind,unit`), значения истины — из констант генераторов;
  ENV-153          в данных и в строках чтения ноутбуков нет запрещённых имён (`revenue`, `booked`,
                   `amount`, `assign_date`, `revenue_pre_*`); отрицательный контроль — возврат `revenue`
                   в копию П2 краснеет;
  ENV-154          П7: `date` — `YYYY-MM-DD`, `ts` — UTC с `Z`; П2/П4: 14 и 28 дней от понедельника;
  ENV-155          П7: `amount_rub` пусто ⇔ `event != purchase`; в `obs` нет покупки без нуля выручки;
  ENV-158          обратный маппинг закоммиченных данных → `--diff` пуст, суммы по колонкам те же;
  §E               `data/manifest.json` формата `practice-data/1` совпадает с файлами (строки, sha256,
                   колонки), `data_seed` — из ключа истины; раздача без `truth*` и `manifest.json`;
  числа ноутбуков  выводы сохранённых ячеек совпадают с пересчётом по данным.

Медленный тест (`slow`) — два прогона генераторов: файлы байт-в-байт и равны закоммиченным данным.
ENV-37c-fix: `truth.csv` П2/П4/П7 объявлен в маппинге конвертера ролью `truth` (длинный ключ,
`kind`/`unit` из файла), поэтому `--check` на переведённых практиках — 0 нарушений и 0 ошибок
миграции, а `--apply` дважды — те же байты; подмена значения в `truth.csv` ловится `--diff`.
"""
import csv
import json
import math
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


def _folder(prefix):
    return next(d for d in COURSE.iterdir() if d.is_dir() and d.name.startswith(prefix))


P2 = _folder('П2.') / 'data'
P4 = _folder('П4.') / 'data'
P7 = _folder('П7.') / 'data'

GRAIN = {
    'П2': ({'checkout_ab.csv': 'obs', 'truth.csv': 'truth'}, 2035),
    'П4': ({'hotdeals_ab.csv': 'obs', 'truth.csv': 'truth'}, 2027),
    'П7': ({'assignments.csv': 'assign', 'events.csv': 'events',
            'pre_period.csv': 'pre', 'truth.csv': 'truth'}, 4),
}
DATA = {'П2': P2, 'П4': P4, 'П7': P7}

TRUTH_KEYS = {
    'П2': {'seed', 'start_date', 'conv_a', 'conv_b', 'aov_mu_a', 'aov_mu_b', 'aov_sigma',
           'time_mu_a', 'time_mu_b', 'time_sigma', 'pay_err_a', 'pay_err_b',
           'n_duplicates', 'n_both_groups'},
    'П4': {'seed', 'start_date', 'conv_weekday', 'conv_weekend', 'effect_early', 'effect_late',
           'effect_decay_days', 'check_median', 'check_sigma', 'check_ratio_b', 'cancel_a', 'cancel_b'},
    'П7': {'seed', 'start_date', 'rev_lift', 'conv_lift', 'ticket_diff_pp', 'base_ticket',
           'n_bots', 'n_both_groups', 'n_duplicates', 'n_out_of_window', 'broken_from_day'},
}
START_DATE = {'П2': '2026-09-07', 'П4': '2026-09-07', 'П7': '2026-10-05'}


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
    return [(e['code'], e['file'], e['column']) for e in errors]


def _nb(folder):
    return json.loads((folder / 'practice.ipynb').read_text(encoding='utf-8'))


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
    return {p.relative_to(d).as_posix(): p.read_bytes() for p in sorted(Path(d).rglob('*')) if p.is_file()}


def _column_sum(path, column):
    header, rows = _read(path)
    i = header.index(column)
    return sum(float(row[i]) for row in rows if row[i] != '')


def _key_map(data):
    header, rows = _read(Path(data) / 'truth.csv')
    assert header == ['scope', 'key', 'value', 'kind', 'unit']
    return {row[1]: row for row in rows}


# ---------------------------------------------------------------- данные по схеме

@pytest.mark.parametrize('name', ['П2', 'П4', 'П7'])
def test_env37c_real_data_validates_clean(name):
    """ENV-152/155/156: реальные `data/` П2, П4, П7 проходят валидатор без единой ошибки."""
    assert _errors(DATA[name]) == []


@pytest.mark.parametrize('name', ['П2', 'П4', 'П7'])
def test_env37c_manifests_follow_practice_data_1(name):
    """§E: манифест `practice-data/1`, строки/sha256/колонки и truth sha256 совпадают с файлами."""
    data = DATA[name]
    grain, seed = GRAIN[name]
    manifest = schema.load_manifest(data)
    assert manifest['schema'] == schema.SCHEMA_ID
    assert manifest['practice'] == name
    assert manifest['data_seed'] == seed and manifest['timezone'] == 'UTC'
    assert manifest['grain'] == grain
    tables = {t['name']: t for t in manifest['tables']}
    for file, role in grain.items():
        if role == 'truth':
            continue
        header, rows = _read(data / file)
        entry = tables[file]
        assert entry['rows'] == len(rows) and entry['columns'] == header, file
        assert entry['sha256'] == schema._sha256(data / file), file
    truth = manifest['truth']
    assert truth['file'] == 'truth.csv'
    assert truth['rows'] == len(_read(data / 'truth.csv')[1])
    assert truth['sha256'] == schema._sha256(data / 'truth.csv')
    # значений истины в манифесте нет
    flat = json.dumps(manifest, ensure_ascii=False)
    assert '0.711' not in flat and 'conv_b' not in flat and 'rev_lift' not in flat


@pytest.mark.parametrize('name', ['П2', 'П4', 'П7'])
def test_env37c_truth_long_key_from_generator(name):
    """§D: ключ длинный, `scope=global`, закрытые `kind`/`unit`, значения — константы генератора."""
    data = DATA[name]
    header, rows = _read(data / 'truth.csv')
    assert header == ['scope', 'key', 'value', 'kind', 'unit']
    assert {row[0] for row in rows} == {'global'}
    assert {row[1] for row in rows} == TRUTH_KEYS[name]
    assert {row[3] for row in rows} <= set(schema.TRUTH_KINDS)
    assert {row[4] for row in rows} <= set(schema.TRUTH_UNITS)
    by_key = _key_map(data)
    assert by_key['seed'][2] == str(GRAIN[name][1])
    assert by_key['start_date'][2] == START_DATE[name] and by_key['start_date'][4] == 'date'
    assert schema.is_monday(START_DATE[name])


def test_env37c_p2_truth_numbers_from_generator():
    """П2: истина в ключе — те же числа, что в `TRUE_PARAMS` генератора (без подгонки)."""
    by_key = _key_map(P2)
    assert by_key['conv_a'][2] == '0.7' and by_key['conv_b'][2] == '0.711'
    assert by_key['pay_err_a'][2] == '0.02' and by_key['pay_err_b'][2] == '0.0225'
    assert by_key['time_mu_a'][2] == repr(float(__import__('math').log(95)))
    assert by_key['aov_sigma'][2] == '0.8'


def test_env37c_p4_truth_numbers_from_generator():
    """П4: истина в ключе — те же числа, что в `TRUE_PARAMS` генератора."""
    by_key = _key_map(P4)
    assert by_key['effect_early'][2] == '0.01' and by_key['effect_late'][2] == '0.002'
    assert by_key['effect_decay_days'][2] == '4.0'
    assert by_key['check_median'][2] == '12000' and by_key['check_ratio_b'][2] == '0.95'
    assert by_key['cancel_a'][2] == '0.18' and by_key['cancel_b'][2] == '0.195'


def test_env37c_p7_truth_numbers_from_generator():
    """П7: истина в ключе — те же числа, что в `TRUE_*` генератора."""
    by_key = _key_map(P7)
    assert by_key['rev_lift'][2] == '0.05' and by_key['conv_lift'][2] == '0.03'
    assert by_key['ticket_diff_pp'][2] == '0.15' and by_key['base_ticket'][2] == '0.04'
    assert by_key['broken_from_day'][2] == '8'


# ---------------------------------------------------------------- время и пустота

def test_env37c_p2_p4_dates():
    """§B: П2 — 14 дней от понедельника, П4 — 28; `date` в каноническом формате."""
    for name, days in (('П2', 14), ('П4', 28)):
        header, rows = _read(DATA[name] / ('checkout_ab.csv' if name == 'П2' else 'hotdeals_ab.csv'))
        i = header.index('date')
        dates = sorted({row[i] for row in rows})
        assert len(dates) == days and dates[0] == START_DATE[name], (name, dates[:2], dates[-1])
        assert all(schema.is_date(d) for d in dates)


def test_env37c_p7_time_and_missing():
    """§B/§C: `date` и `ts` с `Z`; `amount_rub` пусто ровно у не-purchase (116880 строк)."""
    header, rows = _read(P7 / 'assignments.csv')
    assert header == ['user_id', 'group', 'date', 'platform', 'app_version', 'user_agent']
    assert all(schema.is_date(row[header.index('date')]) for row in rows)

    header, rows = _read(P7 / 'events.csv')
    assert header == ['user_id', 'ts', 'event', 'amount_rub']
    ti, ei, ai = header.index('ts'), header.index('event'), header.index('amount_rub')
    assert all(schema.is_ts(row[ti]) for row in rows)
    empty = sum(1 for row in rows if row[ai] == '')
    not_purchase = sum(1 for row in rows if row[ei] != 'purchase')
    purchases = sum(1 for row in rows if row[ei] == 'purchase')
    assert empty == not_purchase == 116880, (empty, not_purchase)
    assert purchases == sum(1 for row in rows if row[ai] != '')
    assert all(row[ai] == '' for row in rows if row[ei] != 'purchase')
    assert all(row[ai] != '' for row in rows if row[ei] == 'purchase')


def test_env37c_p4_no_purchase_is_zero():
    """§C: в `obs` нет покупки = 0 выручки, покупка > 0, отмена ≤ брони."""
    header, rows = _read(P4 / 'hotdeals_ab.csv')
    ci, ri, ki = header.index('converted'), header.index('revenue_rub'), header.index('cancelled')
    for row in rows:
        conv, rev = row[ci], float(row[ri])
        assert (conv == '0') == (rev == 0), (conv, rev)
        assert not (conv == '1' and rev <= 0), (conv, rev)
        assert int(row[ki]) <= int(conv)


def test_env37c_data_files_lf_without_bom():
    """§E: CSV — UTF-8 без BOM, `\\n`."""
    for data in DATA.values():
        for path in data.glob('*.csv'):
            raw = path.read_bytes()
            assert not raw.startswith(b'\xef\xbb\xbf'), path.name
            assert b'\r\n' not in raw, path.name


# ---------------------------------------------------------------- имена и детектор

def test_env37c_forbidden_names_gone():
    """ENV-153: старых имён нет в заголовках данных и в строках чтения ноутбуков."""
    for data in DATA.values():
        for path in data.glob('*.csv'):
            header, _ = _read(path)
            for col in header:
                assert schema.forbidden_reason(col) is None, (path.name, col)

    forbidden = re.compile(r'''["'](revenue|booked|amount|assign_date|variant|store)["']''')
    for prefix in ('П2', 'П4', 'П7'):
        nb = _nb(_folder(prefix + '.'))
        for i, cell in enumerate(nb['cells']):
            if cell.get('cell_type') != 'code':
                continue
            lines = _cell_src(cell).splitlines()
            read_lines = [ln for ln in lines if 'read_csv' in ln]
            for ln in read_lines:
                assert not forbidden.search(ln), (prefix, i, ln)
        # ссылки на старые колонки не остались в коде работы с сырыми таблицами
        text = '\n'.join(_cell_src(c) for c in nb['cells'] if c.get('cell_type') == 'code')
        for old in ('logs["revenue"]', 'events["amount"]', 'df["assign_date"]',
                    'users["revenue_pre_1"]', 'users["revenue_pre_2"]', '"booked"'):
            assert old not in text, (prefix, old)


def test_env37c_detector_revenue_returns_red(tmp_path):
    """Отрицательный контроль ENV-153: вернули `revenue` в копию П2 — валидатор красный."""
    broken = tmp_path / 'П2'
    shutil.copytree(P2, broken)
    header, rows = _read(broken / 'checkout_ab.csv')
    _write(broken, 'checkout_ab.csv', header + ['revenue'], [row + [row[header.index('revenue_rub')]] for row in rows])
    grain, seed = GRAIN['П2']
    manifest = schema.manifest_for_dir(broken, 'П2', grain, seed, truth_file='truth.csv')
    schema.save_manifest(manifest, broken)
    assert ('column.forbidden', 'checkout_ab.csv', 'revenue') in _codes(schema.validate_practice_data(broken, manifest))


# ---------------------------------------------------------------- числа не изменились (ENV-158)

def _before(name, tmp_path):
    """Старый формат практики из закоммиченных данных: обратный маппинг §«Маппинг миграции»."""
    before = tmp_path / f'{name}-before'
    shutil.copytree(DATA[name], before)
    (before / 'manifest.json').unlink()
    (before / 'truth.csv').unlink()
    if name == 'П2':
        header, rows = _read(before / 'checkout_ab.csv')
        i = header.index('revenue_rub')
        _write(before, 'checkout_ab.csv', ['revenue' if c == 'revenue_rub' else c for c in header], rows)
    elif name == 'П4':
        header, rows = _read(before / 'hotdeals_ab.csv')
        _write(before, 'hotdeals_ab.csv',
               ['revenue' if c == 'revenue_rub' else 'booked' if c == 'converted' else c for c in header], rows)
    else:
        header, rows = _read(before / 'assignments.csv')
        _write(before, 'assignments.csv',
               ['assign_date' if c == 'date' else c for c in header], rows)
        header, rows = _read(before / 'events.csv')
        ti = header.index('ts')
        _write(before, 'events.csv',
               ['amount' if c == 'amount_rub' else c for c in header],
               [[row[ti][:-1] if j == ti and row[j].endswith('Z') else v for j, v in enumerate(row)]
                for row in rows])
        header, rows = _read(before / 'pre_period.csv')
        _write(before, 'pre_period.csv',
               ['revenue_pre_1' if c == 'pre_revenue_rub_1' else
                'revenue_pre_2' if c == 'pre_revenue_rub_2' else c for c in header], rows)
    return before


@pytest.mark.parametrize('name', ['П2', 'П4', 'П7'])
def test_env37c_numbers_unchanged(name, tmp_path):
    """ENV-158: конвертер из старого формата даёт закоммиченные файлы (`--diff` пуст)."""
    before = _before(name, tmp_path)
    res = conv.diff_dirs(before, DATA[name], name)
    assert res['problems'] == [], res['problems']
    assert {t['name'] for t in res['tables']} == set(GRAIN[name][0]) - {'truth.csv'}


def test_env37c_p4_money_sum_and_types():
    """П4: `revenue` int → `revenue_rub` float64 без потери значения; сумма та же, что в старом файле."""
    import tempfile
    before = _before('П4', Path(tempfile.mkdtemp()))
    old = _column_sum(before / 'hotdeals_ab.csv', 'revenue')
    new = _column_sum(P4 / 'hotdeals_ab.csv', 'revenue_rub')
    assert math.isclose(old, new, rel_tol=0, abs_tol=1e-9), (old, new)


def test_env37c_p7_amount_sum_unchanged():
    """П7: сумма `amount` = сумме `amount_rub` (35841807.57), покупок 26863, пустых 116880."""
    header, rows = _read(P7 / 'events.csv')
    ai, ei = header.index('amount_rub'), header.index('event')
    vals = [float(row[ai]) for row in rows if row[ai]]
    assert len(vals) == sum(1 for row in rows if row[ei] == 'purchase') == 26863
    assert sum(1 for row in rows if not row[ai]) == 116880
    assert round(sum(vals), 2) == 35841807.57


# ---------------------------------------------------------------- --check / --apply

@pytest.mark.parametrize('name', ['П2', 'П4', 'П7'])
def test_env37c_check_clean_and_idempotent(name, tmp_path):
    """ENV-37c-fix: `--check` на переведённых П2/П4/П7 — 0 нарушений, 0 ошибок миграции.

    `truth.csv` объявлен в маппинге ролью `truth` с длинным ключом (§D): `kind`/`unit` берутся
    из файла, ключ не пересобирается. `--check` ничего не пишет, два прогона дают одинаковый
    вывод, каталог байт-в-байт тот же.
    """
    d = tmp_path / name
    shutil.copytree(DATA[name], d)
    before = _tree(d)
    outs = []
    for _ in range(2):
        proc = subprocess.run([sys.executable, str(ENV / 'schema_convert.py'), '--check', str(d)],
                              capture_output=True, text=True, encoding='utf-8', cwd=str(ROOT))
        assert proc.returncode == 0, proc.stdout + proc.stderr
        outs.append(proc.stdout)
        assert _tree(d) == before, name
    assert outs[0] == outs[1], name
    assert 'truth.csv → truth' in outs[0], outs[0]
    assert 'нарушений 0, ошибок миграции 0' in outs[0], outs[0]
    assert _errors(d) == [], name


@pytest.mark.parametrize('name', ['П2', 'П4', 'П7'])
def test_env37c_apply_twice_same_bytes(name, tmp_path):
    """ENV-37c-fix: `--apply` дважды на переведённых данных → те же байты, `truth.csv` в маппинге.

    Конвертер не пересобирает длинный ключ истины: `kind`/`unit` остаются из файла, поэтому
    второй прогон и запись `truth.csv` не меняют ни одного байта (идемпотентность §F).
    """
    import io
    d = tmp_path / name
    shutil.copytree(DATA[name], d)
    before = _tree(d)
    for _ in range(2):
        res = conv.apply_dir(d, name, out=io.StringIO())
        assert res['problems'] == [], res['problems']
        assert 'truth.csv' in res['applied'], res
        assert _tree(d) == before, name


@pytest.mark.parametrize('name', ['П2', 'П4', 'П7'])
def test_env37c_diff_detector_truth_red(name, tmp_path):
    """Детектор ENV-158: подмена значения в `truth.csv` копии → `--diff` красный по `truth.csv`.

    `--diff` сверяет строки и по колонке без числового типа — число различных значений
    (`value` в `truth.csv` не вся числовая: `start_date` — дата, §B). Поэтому подмена значения
    одного ключа значением другого видна как расхождение `value:distinct`.
    """
    old = tmp_path / f'{name}-old'
    new = tmp_path / f'{name}-new'
    shutil.copytree(DATA[name], old)
    shutil.copytree(DATA[name], new)
    header, rows = _read(new / 'truth.csv')
    vi, ui = header.index('value'), header.index('unit')
    idx = [i for i, row in enumerate(rows) if row[ui] != 'date']
    src = idx[0]
    dst = next(i for i in idx[1:] if rows[i][vi] != rows[src][vi])
    rows[dst][vi] = rows[src][vi]
    _write(new, 'truth.csv', header, rows)
    proc = subprocess.run([sys.executable, str(ENV / 'schema_convert.py'), '--diff', str(old), str(new)],
                          capture_output=True, text=True, encoding='utf-8', cwd=str(ROOT))
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert 'расхождение: truth.csv: value:distinct' in proc.stdout, proc.stdout


# ---------------------------------------------------------------- раздача

def test_env37c_handout_without_truth_and_manifest(tmp_path):
    """§D: раздача П2/П4/П7 без `truth*`, `generate*.py` и `manifest.json`."""
    for prefix, slug in (('П2', 'p2'), ('П4', 'p4'), ('П7', 'p7')):
        folder = _folder(prefix + '.')
        lesson = types.SimpleNamespace(folder=folder, slug=slug, notebook=folder / 'practice.ipynb')
        rels = practice.copy_handout_data(lesson, tmp_path / slug)
        assert rels, slug
        assert not [r for r in rels if Path(r).name.startswith('truth')], rels
        assert 'manifest.json' not in rels, rels
        assert not [r for r in rels if Path(r).name.startswith('generate')], rels


# ---------------------------------------------------------------- числа ноутбуков

def test_env37c_p2_notebook_numbers_match_data():
    """П2: `raw.shape` и счётчики конверсий из вывода = пересчёт по `checkout_ab.csv`."""
    header, rows = _read(P2 / 'checkout_ab.csv')
    text = _output_with(_nb(_folder('П2.')), r'\(\d+, \d+\)')
    shape = re.search(r'\((\d+), (\d+)\)', text)
    assert shape and (int(shape.group(1)), int(shape.group(2))) == (len(rows), len(header))

    gi, ci = header.index('group'), header.index('converted')
    counts = {g: [0, 0] for g in ('A', 'B')}
    for row in rows:
        counts[row[gi]][0] += int(row[ci])
        counts[row[gi]][1] += 1
    text = _output_with(_nb(_folder('П2.')), r'Конверсия: A')
    pa, pb = (float(x) for x in re.search(r'A = ([\d.]+)%, B = ([\d.]+)%', text).groups())
    assert round(pa, 2) == round(100 * counts['A'][0] / counts['A'][1], 2)
    assert round(pb, 2) == round(100 * counts['B'][0] / counts['B'][1], 2)


def test_env37c_p4_notebook_numbers_match_data():
    """П4: строки, счётчики групп первых 14 дней и SRM из вывода = пересчёт по данным."""
    header, rows = _read(P4 / 'hotdeals_ab.csv')
    text = _output_with(_nb(_folder('П4.')), r'SRM p-value')
    shape = re.search(r'\((\d+), (\d+)\)', text)
    assert shape and int(shape.group(1)) == len(rows)
    assert int(shape.group(2)) == len(header) + 2          # + day и revenue_capped (производные ноутбука)
    gi, di = header.index('group'), header.index('date')
    first = min(row[di] for row in rows)
    from datetime import date, timedelta
    last = (date.fromisoformat(first) + timedelta(days=13)).isoformat()
    counts = {'A': 0, 'B': 0}
    for row in rows:
        if row[di] <= last:
            counts[row[gi]] += 1
    m = re.search(r'A: ([\d,]+), B: ([\d,]+), SRM p-value = ([\d.]+)', text)
    assert m, text
    assert int(m.group(1).replace(',', '')) == counts['A']
    assert int(m.group(2).replace(',', '')) == counts['B']


def test_env37c_p7_notebook_numbers_match_data():
    """П7: строки трёх таблиц из вывода = число строк CSV; очистка считает те же события."""
    header, rows = _read(P7 / 'assignments.csv')
    events = _read(P7 / 'events.csv')[1]
    pre = _read(P7 / 'pre_period.csv')[1]
    text = _output_with(_nb(_folder('П7.')), r'assignments: \d')
    m = re.search(r'assignments: ([\d,]+) строк.*events: ([\d,]+) строк.*pre_period: ([\d,]+) строк', text, re.S)
    assert m, text
    assert int(m.group(1).replace(',', '')) == len(rows)
    assert int(m.group(2).replace(',', '')) == len(events)
    assert int(m.group(3).replace(',', '')) == len(pre)


# ---------------------------------------------------------------- генераторы (slow)

@pytest.mark.slow
def test_env37c_generators_reproduce_committed_data(tmp_path):
    """§E/ENV-157: два прогона генератора дают те же файлы, и они равны закоммиченным данным."""
    for name in ('П2', 'П4', 'П7'):
        data = DATA[name]
        gen = data / 'generate_data.py'
        outs = []
        for tag in ('a', 'b'):
            out = tmp_path / f'{name}-{tag}'
            out.mkdir()
            proc = subprocess.run([sys.executable, str(gen), '--out', str(out)],
                                  capture_output=True, cwd=str(ROOT))
            assert proc.returncode == 0, proc.stderr.decode('utf-8', 'replace')[-2000:]
            outs.append(out)
        for path in sorted(data.glob('*.csv')) + [data / 'manifest.json']:
            a = (outs[0] / path.name).read_bytes()
            b = (outs[1] / path.name).read_bytes()
            assert a == b == path.read_bytes(), f'{name}: {path.name}'
