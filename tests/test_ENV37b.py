"""ENV-37b — практики П5 и П6 переведены на единую схему данных (specs/ENV-37.md §A–F).

Спека: схема и валидатор — `env/schema.py`, конвертер — `env/schema_convert.py` (ENV-37a).
Здесь проверяется миграция двух практик и что числа не изменились (ENV-158):

  ENV-152/155/156  реальные `data/` П5 и П6 проходят валидатор без единой ошибки; конверсионная
                   метрика без выручки у П6 `users.csv` объявлена в манифесте (`metric`), и без
                   объявления валидатор снова требует `revenue_rub` (ENV-37b-fix);
  ENV-153          в данных и в коде чтения ноутбуков нет запрещённых имён (`variant`, `day`,
                   `amount_rub`, …); отрицательный контроль — возврат `variant` в копию;
  ENV-158          файлы «до» (собранные из закоммиченных по обратному маппингу) дают тот же
                   каталог после конвертера: `--diff` пуст, числа совпадают;
  §E               `data/manifest.json` формата `practice-data/1` совпадает с файлами (строки,
                   sha256, колонки), сид и истина — как в ключе; раздача без манифеста и truth*;
  §B               П6: `day`→`date` через `start_date` = 2026-11-02 (понедельник), ключ истины
                   содержит `start_date` с `unit=date`;
  числа ноутбуков  выводы сохранённых ячеек совпадают с пересчётом по данным (курс проверяет
                   себя: число в тексте = вывод кода = данные), а не только «тесты зелёные».

Медленный тест (`slow`) — два прогона генераторов: файлы байт-в-байт и равны закоммиченным.
"""
import csv
import importlib.util
import io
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
    spec = importlib.util.spec_from_file_location(name, str(ENV / f'{name}.py'))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


schema = _load('schema')
conv = _load('schema_convert')
practice = _load('practice')

# PLAN-REG: номера П5 ↔ П6 поменялись (П5 — Байесовские, П6 — Кластерные). Переменные ниже — по
# смысловому имени старой нумерации: P5 = кластерная практика (папка П6), P6 = байесовская (папка П5).
P5_FOLDER = next(d for d in COURSE.iterdir() if d.is_dir() and d.name.startswith('П6.'))
P6_FOLDER = next(d for d in COURSE.iterdir() if d.is_dir() and d.name.startswith('П5.'))
P5, P6 = P5_FOLDER / 'data', P6_FOLDER / 'data'

P5_GRAIN = {'assignments.csv': 'assign_cluster', 'orders.csv': 'obs_cluster', 'truth.csv': 'truth'}
P6_GRAIN = {'users.csv': 'obs', 'second_run.csv': 'obs', 'plan.csv': 'plan', 'truth.csv': 'truth'}
START_DATE = '2026-11-02'      # понедельник, день 1 теста П6 (START_DATE генератора)

# ENV-37b-fix: дыра схемы §A закрыта объявлением метрики. У П6 `users.csv` денег нет по построению
# (конверсия без выручки), поэтому таблица объявляет метрику в манифесте: `"metric": {"users.csv":
# "converted"}`. Тогда `revenue_rub` для неё не обязателен, `converted` остаётся обязательным,
# а без объявления прежнее требование §A возвращается (отрицательный контроль ниже).
P6_KNOWN_GAP = []              # разрешённых ошибок больше нет: П6 по схеме, как П5


# ---------------------------------------------------------------- helpers

def _read(path):
    with open(path, encoding='utf-8', newline='') as fh:
        reader = csv.reader(fh)
        header = next(reader)
        return header, [row for row in reader]


def _write(dir_path, name, header, rows):
    path = Path(dir_path) / name
    with open(path, 'w', encoding='utf-8', newline='') as fh:
        writer = csv.writer(fh, lineterminator='\n')
        writer.writerow(header)
        writer.writerows(rows)
    return path


def _manifest(dir_path):
    return schema.load_manifest(dir_path)


def _files(dir_path):
    """{имя: байты} содержимого каталога данных. `__pycache__/` не входит: каталог ignored, появляется в `data/`
    от импорта `generate_data.py` как модуля и переезжает с copytree в рабочую копию — это не данные (ENV-62).
    Любая другая запись обязана быть файлом: не-файл → IsADirectoryError, как и прежде, — это находка."""
    return {p.name: p.read_bytes() for p in sorted(Path(dir_path).iterdir())
            if not (p.name == "__pycache__" and p.is_dir())}


def _errors(dir_path):
    return schema.validate_practice_data(dir_path, _manifest(dir_path))


def _codes(errors):
    return [(e['code'], e['file'], e['column']) for e in errors]


def _nb(path):
    return json.loads(path.read_text(encoding='utf-8'))


def _cell_text(cell):
    """Текст `source` и потоковых выводов ячейки (для поиска чисел в сохранённом выводе)."""
    src = cell.get('source') or ''
    src = ''.join(src) if isinstance(src, list) else src
    out = []
    for o in cell.get('outputs') or []:
        if o.get('output_type') == 'stream':
            text = o.get('text') or ''
            out.append(''.join(text) if isinstance(text, list) else text)
        elif 'data' in o and 'text/plain' in o['data']:
            text = o['data']['text/plain']
            out.append(''.join(text) if isinstance(text, list) else text)
    return src, ''.join(out)


def _output_with(nb, pattern):
    """Текст вывода первой ячейки, где встречается `pattern` (строка — по потоку выводов)."""
    rx = re.compile(pattern)
    for cell in nb['cells']:
        if cell.get('cell_type') != 'code':
            continue
        src, out = _cell_text(cell)
        if rx.search(out):
            return out
    raise AssertionError(f'в ноутбуке нет вывода по шаблону {pattern!r}')


# ---------------------------------------------------------------- данные П5/П6 по схеме

def test_env37b_p5_validates_real_data():
    """ENV-152/155/156: реальные `data/` П5 проходят валидатор без единой ошибки."""
    assert _errors(P5) == []


def test_env37b_p6_validates_real_data():
    """ENV-152/155/156: `data/` П6 проходит валидатор без единой ошибки (метрика объявлена в манифесте)."""
    assert _codes(_errors(P6)) == P6_KNOWN_GAP
    assert _errors(P6) == []


def test_env37b_manifests_follow_practice_data_1():
    """§E: манифесты П5/П6 — `practice-data/1`, строки/sha256/колонки совпадают с файлами."""
    for data, name, seed, grain in ((P5, 'П5', 4, P5_GRAIN), (P6, 'П6', 3, P6_GRAIN)):
        manifest = _manifest(data)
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
        assert truth['file'] == 'truth.csv' and truth['rows'] == len(_read(data / 'truth.csv')[1])
        assert _errors(data) == [], name
        # значений истины в манифесте нет: только имя файла, строки, sha256
        flat = json.dumps(manifest, ensure_ascii=False)
        assert 'theta_' not in flat and 'uplift' not in flat


def test_env37b_manifest_declares_conversion_metric():
    """ENV-37b-fix: у П6 метрика без денег объявлена в манифесте — `users.csv` → `converted`."""
    manifest = _manifest(P6)
    assert manifest.get('metric') == {'users.csv': 'converted'}, manifest.get('metric')
    assert schema.OBS_METRICS == ('converted',)
    assert schema.METRICS_BY_ROLE['obs'] == ('converted',)
    assert _errors(P6) == []


def test_env37b_p5_truth_has_long_key():
    """§D: ключ П5 — длинный, 20 прежних ключей, `seed` = 4, значения прежние."""
    header, rows = _read(P5 / 'truth.csv')
    assert header == ['scope', 'key', 'value', 'kind', 'unit']
    assert len(rows) == 20 and {row[0] for row in rows} == {'global'}
    by_key = {row[1]: row[2] for row in rows}
    assert by_key['seed'] == '4' and by_key['k'] == '40'
    assert {row[3] for row in rows} <= set(schema.TRUTH_KINDS)
    assert {row[4] for row in rows} <= set(schema.TRUTH_UNITS)


def test_env37b_p6_time_and_key():
    """§B: `date` — от `start_date` (понедельник); ключ истины содержит `start_date` c `unit=date`."""
    assert schema.is_monday(START_DATE)
    header, rows = _read(P6 / 'truth.csv')
    assert header == ['scope', 'key', 'value', 'kind', 'unit']
    key_row = [row for row in rows if row[1] == 'start_date']
    assert key_row and key_row[0][2] == START_DATE and key_row[0][4] == 'date', key_row

    header, rows = _read(P6 / 'users.csv')
    assert header == ['user_id', 'group', 'date', 'converted']
    dates = sorted({row[2] for row in rows})
    assert dates[0] == START_DATE and len(dates) == 14, dates
    assert all(schema.is_date(d) for d in dates)

    header, rows = _read(P6 / 'second_run.csv')
    assert header == ['user_id', 'group', 'converted', 'revenue_rub', 'date']
    assert {row[4] for row in rows} == {START_DATE}     # снимок второго запуска: день старта


# ---------------------------------------------------------------- детектор и имена

def test_env37b_forbidden_names_gone(tmp_path):
    """ENV-153: в данных и в коде чтения ноутбуков нет запрещённых имён.

    Данные — заголовки CSV. Ноутбуки — строковые литералы-имена колонок в code-ячейках:
    `variant`, `day`, `amount_rub`, `amount`, `booked`, `assign_date`, `store`, `revenue`.
    """
    for data in (P5, P6):
        for path in sorted(data.glob('*.csv')):
            header, _ = _read(path)
            for col in header:
                assert schema.forbidden_reason(col) is None, (path.name, col)

    rx = re.compile(r'''["'](variant|day|amount_rub|amount|booked|assign_date|store|revenue|week)["']''')
    for folder in (P5_FOLDER, P6_FOLDER):
        nb = _nb(folder / 'practice.ipynb')
        for i, cell in enumerate(nb['cells']):
            if cell.get('cell_type') != 'code':
                continue
            src = ''.join(cell['source']) if isinstance(cell['source'], list) else cell['source']
            hits = rx.findall(src)
            assert not hits, f'{folder.name}: ячейка {i} обращается к старым именам {hits}'


def test_env37b_detector_variant_returns_red(tmp_path):
    """Отрицательный контроль ENV-153: вернули `variant` в копию `users.csv` — валидатор красный."""
    broken = tmp_path / 'data'
    shutil.copytree(P6, broken)
    header, rows = _read(broken / 'users.csv')
    _write(broken, 'users.csv', header + ['variant'], [row + ['A'] for row in rows])
    manifest = schema.manifest_for_dir(broken, 'П6', P6_GRAIN, 3, truth_file='truth.csv')
    schema.save_manifest(manifest, broken)
    errors = schema.validate_practice_data(broken, manifest)
    assert ('column.forbidden', 'users.csv', 'variant') in _codes(errors), _codes(errors)


# ---------------------------------------------------------------- ENV-37b-fix: метрика без денег

def test_env37b_fix_metric_removed_requires_revenue(tmp_path):
    """Отрицательный контроль: без объявления метрики `revenue_rub` снова обязателен (ошибка).

    `users.csv` без выручки — единственная таблица, где объявление метрики что-то меняет:
    у `second_run.csv` деньги есть, он обязан остаться зелёным.
    """
    broken = tmp_path / 'data'
    shutil.copytree(P6, broken)
    manifest = schema.load_manifest(broken)
    del manifest['metric']
    schema.save_manifest(manifest, broken)
    codes = _codes(schema.validate_practice_data(broken, schema.load_manifest(broken)))
    assert ('column.required', 'users.csv', 'revenue_rub') in codes, codes
    assert ('column.required', 'second_run.csv', 'revenue_rub') not in codes, codes


def test_env37b_fix_metric_declaration_checked(tmp_path):
    """Объявление метрики проверяется: роль без метрик, метрика вне §A, метрики нет в файле."""
    broken = tmp_path / 'data'
    shutil.copytree(P6, broken)
    manifest = schema.load_manifest(broken)

    manifest['metric'] = {'plan.csv': 'converted'}          # у роли plan метрик нет
    codes = _codes(schema.validate_practice_data(broken, manifest))
    assert ('metric.role', 'plan.csv', 'converted') in codes, codes

    manifest['metric'] = {'users.csv': 'delivery_min'}      # роль obs вправе объявить только converted
    codes = _codes(schema.validate_practice_data(broken, manifest))
    assert ('metric.unknown', 'users.csv', 'delivery_min') in codes, codes

    header, rows = _read(broken / 'users.csv')
    _write(broken, 'users.csv', [c for c in header if c != 'converted'],
           [[row[i] for i, c in enumerate(header) if c != 'converted'] for row in rows])
    manifest = schema.manifest_for_dir(broken, 'П6', P6_GRAIN, 3, truth_file='truth.csv',
                                      metric={'users.csv': 'converted'})
    codes = _codes(schema.validate_practice_data(broken, manifest))
    assert ('column.metric', 'users.csv', 'converted') in codes, codes


# ---------------------------------------------------------------- ENV-37b-fix: идемпотентность

def test_env37b_fix_check_on_converted_data_is_clean(tmp_path):
    """(б) `--check` на уже сконвертированных П5/П6: 0 нарушений, 0 ошибок миграции, файлы не меняются."""
    for prefix, data in (('П5', P5), ('П6', P6)):
        d = tmp_path / prefix
        shutil.copytree(data, d)
        before = _files(d)
        assert set(before) >= set(P5_GRAIN if prefix == 'П5' else P6_GRAIN) | {'manifest.json', 'generate_data.py'}
        proc = subprocess.run([sys.executable, str(ENV / 'schema_convert.py'), '--check', str(d)],
                              capture_output=True, text=True, encoding='utf-8', cwd=str(ROOT))
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert 'нарушений 0' in proc.stdout, proc.stdout
        assert 'ошибок миграции 0' in proc.stdout, proc.stdout
        assert _files(d) == before, prefix


def test_env37b_fix_apply_twice_same_bytes(tmp_path):
    """(г) `--apply` дважды подряд → те же байты; второй прогон ничего не меняет, данные = закоммиченные."""
    for prefix, data, start in (('П5', P5, None), ('П6', P6, START_DATE)):
        d = tmp_path / prefix
        shutil.copytree(data, d)
        once = conv.apply_dir(d, prefix, start, out=io.StringIO())
        assert once['problems'] == [], once['problems']
        first = _files(d)
        twice = conv.apply_dir(d, prefix, start, out=io.StringIO())
        assert twice['problems'] == [], twice['problems']
        assert _files(d) == first, prefix
        assert first == _files(data), prefix
        assert set(first) == set(P5_GRAIN if prefix == 'П5' else P6_GRAIN) | {'manifest.json', 'generate_data.py'}


# ---------------------------------------------------------------- числа не изменились (ENV-158)

def _p5_before(tmp_path):
    """Старый формат П5 из закоммиченного: ключ снова широкий `key,value`, остальные файлы те же."""
    before = tmp_path / 'p5-before'
    shutil.copytree(P5, before)
    (before / 'manifest.json').unlink()
    header, rows = _read(P5 / 'truth.csv')
    ki, vi = header.index('key'), header.index('value')
    _write(before, 'truth.csv', ['key', 'value'], [[row[ki], row[vi]] for row in rows])
    return before


def _p6_before(tmp_path):
    """Старый формат П6 из закоммиченного: `group`→`variant`, `date`→`day`, `revenue_rub`→`amount_rub`,
    ключ — широкий `parameter,value` (со строкой `start_date`, добавленной миграцией).

    `date` в `second_run.csv` остаётся: это объявленная доменная ступень миграции 37b (у второго
    запуска нет дней, все строки датированы днём старта), а не переименование.
    """
    before = tmp_path / 'p6-before'
    shutil.copytree(P6, before)
    (before / 'manifest.json').unlink()
    import datetime
    start = datetime.date.fromisoformat(START_DATE)

    header, rows = _read(P6 / 'users.csv')
    gi, di, ci = header.index('group'), header.index('date'), header.index('converted')
    ui = header.index('user_id')
    out = []
    for row in rows:
        day = (datetime.date.fromisoformat(row[di]) - start).days + 1
        out.append([row[ui], row[gi], str(day), row[ci]])
    _write(before, 'users.csv', ['user_id', 'variant', 'day', 'converted'], out)

    header, rows = _read(P6 / 'second_run.csv')
    gi, ci, ri, di = header.index('group'), header.index('converted'), header.index('revenue_rub'), header.index('date')
    ui = header.index('user_id')
    _write(before, 'second_run.csv', ['user_id', 'variant', 'converted', 'amount_rub', 'date'],
           [[row[ui], row[gi], row[ci], row[ri], row[di]] for row in rows])

    header, rows = _read(P6 / 'truth.csv')
    ki, vi = header.index('key'), header.index('value')
    _write(before, 'truth.csv', ['parameter', 'value'], [[row[ki], row[vi]] for row in rows])
    return before


def test_env37b_p5_numbers_unchanged(tmp_path):
    """ENV-158: конвертер из старого формата П5 даёт ровно закоммиченные файлы (`--diff` пуст)."""
    before = _p5_before(tmp_path)
    res = conv.diff_dirs(before, P5, 'П5')
    assert res['problems'] == [], res['problems']
    assert {t['name'] for t in res['tables']} == set(P5_GRAIN)
    assert _errors(P5) == []


def test_env37b_p6_numbers_unchanged(tmp_path):
    """ENV-158: конвертер из старого формата П6 даёт закоммиченные файлы (`--diff` пуст), `day→date`
    пересчитывается из `start_date` без изменения чисел."""
    before = _p6_before(tmp_path)
    res = conv.diff_dirs(before, P6, 'П6', start_date=START_DATE)
    assert res['problems'] == [], res['problems']
    assert {t['name'] for t in res['tables']} == set(P6_GRAIN)
    # тот же набор чисел: суммы конверсий и выручки по группам
    header, rows = _read(before / 'second_run.csv')
    gi, ci, ri = header.index('variant'), header.index('converted'), header.index('amount_rub')
    old = {(row[gi], row[ci]) for row in rows}
    header, rows = _read(P6 / 'second_run.csv')
    gi, ci = header.index('group'), header.index('converted')
    assert old == {(row[gi], row[ci]) for row in rows}


def test_env37b_handout_without_truth_and_manifest(tmp_path):
    """§D: student-раздача П5/П6 не содержит `truth*`, `generate*.py` и `manifest.json` (в нём сид)."""
    for folder, slug in ((P5_FOLDER, 'p5'), (P6_FOLDER, 'p6')):
        lesson = types.SimpleNamespace(folder=folder, slug=slug, notebook=folder / 'practice.ipynb')
        dest = tmp_path / slug
        rels = practice.copy_handout_data(lesson, dest)
        assert rels, slug
        assert not [r for r in rels if Path(r).name.startswith('truth')], rels
        assert 'manifest.json' not in rels, rels
        assert not [r for r in rels if Path(r).name.startswith('generate')], rels
        copied = {r for r in rels}
        for file in (P5_GRAIN if slug == 'p5' else P6_GRAIN):
            if file == 'truth.csv':
                continue
            assert file in copied, (slug, file)


# ---------------------------------------------------------------- числа ноутбуков (ключ)

def test_env37b_p5_notebook_numbers_match_data():
    """Выводы ячеек П5 совпадают с пересчётом по данным: k = 40, N = 19016, m̄ из `orders.csv`."""
    header, rows = _read(P5 / 'orders.csv')
    si = header.index('store_id')
    sizes = {}
    for row in rows:
        sizes[row[si]] = sizes.get(row[si], 0) + 1
    k, n = len(sizes), len(rows)
    mean = n / k
    text = _output_with(_nb(P5_FOLDER / 'practice.ipynb'), r'k = \d+, m')
    m = re.search(r'k = (\d+), m̄ = ([\d.]+), CV = ([\d.]+)', text)
    assert m, text
    assert int(m.group(1)) == k and abs(float(m.group(2)) - mean) < 0.05, (m.groups(), k, mean)
    n_out = re.search(r'всего N = (\d+)', text)
    assert n_out and int(n_out.group(1)) == n


def test_env37b_p6_notebook_numbers_match_data():
    """Выводы ячеек П6 совпадают с пересчётом по данным: счётчики срезов и суммы оплат."""
    header, rows = _read(P6 / 'users.csv')
    gi, ci, di = header.index('group'), header.index('converted'), header.index('date')
    start = min(row[di] for row in rows)
    counts = {}
    for row in rows:
        if row[di] == start:
            counts.setdefault(row[gi], [0, 0])
            counts[row[gi]][0] += int(row[ci])
            counts[row[gi]][1] += 1
    text = _output_with(_nb(P6_FOLDER / 'practice.ipynb'), r'ранний срез')
    x, n_ = re.search(r'A: x = (\d+), n = (\d+)', text).groups()
    assert (int(x), int(n_)) == tuple(counts['A']), (x, n_, counts['A'])

    header, rows = _read(P6 / 'second_run.csv')
    ri, ci = header.index('revenue_rub'), header.index('converted')
    paid = sorted({int(float(row[ri])) for row in rows if row[ci] == '1'})
    text = _output_with(_nb(P6_FOLDER / 'practice.ipynb'), r'суммы оплаты в данных')
    assert re.search(r'\[([\d, ]+)\]', text), text
    shown = [int(v) for v in re.findall(r'\d+', re.search(r'\[([\d, ]+)\]', text).group(1))]
    assert shown == paid, (shown, paid)


# ---------------------------------------------------------------- генераторы (slow)

@pytest.mark.slow
def test_env37b_generators_reproduce_committed_data(tmp_path):
    """§E/ENV-157: два прогона генератора дают те же файлы, и они равны закоммиченным данным."""
    for folder, data, names in ((P5_FOLDER, P5, ('assignments.csv', 'orders.csv', 'truth.csv', 'manifest.json')),
                                (P6_FOLDER, P6, ('users.csv', 'plan.csv', 'second_run.csv', 'truth.csv',
                                                 'manifest.json'))):
        gen = data / 'generate_data.py'
        outs = []
        for tag in ('a', 'b'):
            out = tmp_path / f'{data.parent.name[:2]}-{tag}'
            out.mkdir()
            proc = subprocess.run([sys.executable, str(gen), '--out', str(out)],
                                  capture_output=True, cwd=str(ROOT))
            assert proc.returncode == 0, proc.stderr.decode('utf-8', 'replace')[-2000:]
            outs.append(out)
        for name in names:
            a, b, committed = ((out / name).read_bytes() for out in (outs[0], outs[1], data))
            assert a == b == committed, f'{data.parent.name}: {name}'
        assert _errors(data) == [], data.name
