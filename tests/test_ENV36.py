"""ENV-36 — истина пилота П3 вынесена из данных в отдельный файл.

Диагноз (IMPROVEMENT-BACKLOG.md, ENV-36): `П3/data/pilot_stores.csv` содержал столбцы
`traffic_uplift`, `check_uplift`, `stockout_if_treated` — это истина пилота (эффекты, известные
генератору), и она уезжала ученику вместе с данными. Ключ не был отделён от данных, в отличие от
П5/П6 (`data/truth.csv`), которые `env/practice.py` вырезает из раздачи.

Решение: `data/generate_pilots.py` пишет два файла — `pilot_stores.csv` (только наблюдаемые
признаки) и `truth_pilot.csv` (истина). Имя `truth*` — это ровно то, что `env/practice.py`
исключает из student-раздачи (`_copy_handout_data_src`) и по чему считает числа-эталон
(`key_numbers`). Ноутбук читает истину из `truth_pilot.csv` теми же именами (`traffic_up`,
`check_up`, `stockout`), поэтому выводы ячеек и фигуры не меняются.

Инварианты (буквы — по постановке задачи, ENV-36):

  ENV-36 (а)  структурный  в `data/pilot_stores.csv` нет ни одного столбца истины: столбцы —
                           ровно закрытый список `store, in_pool, business_list`.
  ENV-36 (б)  структурный  `data/truth_pilot.csv` есть в git и содержит истину: магазины совпадают
                           с `pilot_stores.csv`, три столбца эффектов, значения согласованы с
                           `TRUE_PARAMS` генератора.
  ENV-36 (в)  структурный  student-раздача П3 (`env/practice.py`) не содержит `truth_pilot.csv`,
                           а `pilot_stores.csv` в ней есть байт-в-байт.
  ENV-36 (г)  детектор     если вернуть `traffic_uplift` в `pilot_stores.csv` во временной копии,
                           красный и закрытый список столбцов, и детектор утечки чисел эталона.
  ENV-36 (д)  структурный  ноутбук читает истину из `truth_pilot.csv` (те же имена переменных),
                           и ни одна ячейка не читает столбцы истины из `pilot_stores.csv`.
  ENV-36 (е)  структурный  `figures/p3/manifest.json` собран по текущему ноутбуку (sha256 совпадает):
                           числа сценария те же, фигуры перевыгнаны, `--verify` не STALE.
"""
import ast
import hashlib
import importlib.util
import json
import subprocess
import types
from pathlib import Path

import pandas as pd

from exec_helpers import ROOT

COURSE = ROOT / '1. Дизайн и анализ экспериментов'
SLUG = 'p3'
DATA_COLUMNS = ['store', 'in_pool', 'business_list']                    # ENV-36 (а): закрытый список
TRUTH_COLUMNS = ['store', 'traffic_uplift', 'check_uplift', 'stockout_if_treated']
EFFECT_COLUMNS = ['traffic_uplift', 'check_uplift']                       # float-эффекты (stockout — флаг 0/1)
FORBIDDEN = ('traffic_uplift', 'check_uplift', 'stockout_if_treated')


def _lesson():
    hits = [d for d in COURSE.iterdir() if d.is_dir() and d.name.split('. ', 1)[0] == 'П3']
    assert len(hits) == 1, hits
    return hits[0]


LESSON = _lesson()
DATA = LESSON / 'data'
NOTEBOOK = LESSON / 'practice.ipynb'


def _practice():
    """`env/practice.py` — генератор student-версии (ENV-08): правила вырезания ключа."""
    spec = importlib.util.spec_from_file_location('practice_u36', str(ROOT / 'env' / 'practice.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _true_params():
    """`TRUE_PARAMS` генератора — литерал из источника (импорт модуля тянет kagglehub)."""
    src = (DATA / 'generate_pilots.py').read_text(encoding='utf-8')
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(getattr(t, 'id', None) == 'TRUE_PARAMS' for t in node.targets):
            return ast.literal_eval(node.value)
    raise AssertionError('в generate_pilots.py нет TRUE_PARAMS')


def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def data_errors(data_dir):
    """ENV-36 (а/г): столбцы `pilot_stores.csv` — ровно закрытый список наблюдаемых признаков.

    Пустой список = норма. Нарушение называет столбец: любой столбец истины (по имени) или
    сверх списка. Детектор работает на любой копии каталога данных (см. тест (г))."""
    path = Path(data_dir) / 'pilot_stores.csv'
    if not path.is_file():
        return [f'нет файла {path.name}']
    cols = list(pd.read_csv(path, nrows=0).columns)
    errors = [f'столбец истины в данных ученика: {c}' for c in cols if c in FORBIDDEN]
    errors += [f'столбец сверх закрытого списка: {c}' for c in cols if c not in DATA_COLUMNS]
    errors += [f'нет наблюдаемого столбца: {c}' for c in DATA_COLUMNS if c not in cols]
    return errors


def truth_tokens(data_dir):
    """Числа столбцов-эффектов `truth*.csv` в том виде, как они записаны в файле (ENV-36 г).

    Столбец `store` и флаг `stockout_if_treated` не берутся: их значения (номера магазинов, 0/1)
    встречаются и в наблюдаемых данных и ничего не доказывают."""
    tokens = set()
    data_dir = Path(data_dir)
    for path in sorted(data_dir.glob('truth*.csv')):
        header = path.read_text(encoding='utf-8').splitlines()[0].split(',')
        keep = [i for i, name in enumerate(header) if name in EFFECT_COLUMNS]
        for line in path.read_text(encoding='utf-8').splitlines()[1:]:
            fields = line.split(',')
            tokens |= {fields[i] for i in keep if i < len(fields)}
    return tokens


def leak_errors(data_dir, handout_dir):
    """ENV-36 (в/г): в файлах раздачи нет чисел эталона (иначе ключ уехал ученику).

    Аналог `env/practice.py::_check_leaks` (S1) для файлов данных: числа, которые есть только
    в `truth*.csv`, не должны встречаться в копии, которую получает ученик."""
    handout_dir = Path(handout_dir)
    if not handout_dir.is_dir():
        return [f'нет каталога раздачи: {handout_dir}']
    shown = set()
    for path in sorted(handout_dir.rglob('*')):
        if path.is_file() and path.suffix.lower() in ('.csv', '.json'):
            shown |= set(path.read_text(encoding='utf-8').replace('\r', '').replace('\n', ',').split(','))
    return [f'число эталона в раздаче: {tok}' for tok in sorted(truth_tokens(data_dir) & shown)]


def _notebook():
    return json.loads(NOTEBOOK.read_text(encoding='utf-8'))


def _code_text(nb):
    return '\n'.join(''.join(c.get('source', [])) for c in nb['cells'] if c['cell_type'] == 'code')


# ---------------------------------------------------------------- ENV-36 (а)

def test_ENV36_pilot_data_has_no_truth_columns():
    """ENV-36 (а): в `data/pilot_stores.csv` нет столбцов истины; столбцы — закрытый список."""
    assert data_errors(DATA) == []
    cols = list(pd.read_csv(DATA / 'pilot_stores.csv', nrows=0).columns)
    assert cols == DATA_COLUMNS, cols
    assert not [c for c in cols if c in FORBIDDEN]
    assert len(pd.read_csv(DATA / 'pilot_stores.csv')) == 855


# ---------------------------------------------------------------- ENV-36 (б)

def test_ENV36_truth_file_present_in_git():
    """ENV-36 (б): `truth_pilot.csv` существует и лежит в git (иначе сценарий не воспроизводится)."""
    path = DATA / 'truth_pilot.csv'
    assert path.is_file(), path
    rel = path.relative_to(ROOT).as_posix()
    r = subprocess.run(['git', '-c', 'core.quotepath=off', 'ls-files', '--error-unmatch', '--', rel],
                       cwd=str(ROOT), capture_output=True, text=True, encoding='utf-8')
    assert r.returncode == 0, f'{rel} не отслеживается git: {r.stderr.strip()}'


def test_ENV36_truth_file_is_truth():
    """ENV-36 (б): `truth_pilot.csv` — те же магазины, три столбца эффектов, значения = легенда генератора."""
    truth = pd.read_csv(DATA / 'truth_pilot.csv')
    pilot = pd.read_csv(DATA / 'pilot_stores.csv')
    assert list(truth.columns) == TRUTH_COLUMNS, list(truth.columns)
    assert truth['store'].is_unique
    assert truth['store'].tolist() == pilot['store'].tolist(), 'магазины истины и данных расходятся'
    assert set(truth['stockout_if_treated'].unique()) <= {0, 1}
    assert truth['stockout_if_treated'].sum() == int((60 + 20) / 3)       # int(80 · STOCKOUT_SHARE)

    params = _true_params()
    traffic = float(truth['traffic_uplift'].mean())
    tol = 4 * params['store_noise'] / len(truth) ** 0.5
    assert abs(traffic - params['traffic_uplift']) <= tol, f'{traffic:.5f} vs {params["traffic_uplift"]}'
    # формат магазина в панели Rossmann, поэтому проверяем только средний чек по всей сети:
    # он лежит между двумя параметрами легенды (a-формат и прочие).
    check = float(truth['check_uplift'].mean())
    assert params['check_uplift_other'] <= check <= params['check_uplift_a'], check


def test_ENV36_truth_values_absent_from_data():
    """ENV-36 (б/в): числа эффектов не встречаются в наблюдаемых данных ученика."""
    shown = (DATA / 'pilot_stores.csv').read_text(encoding='utf-8')
    leaked = sorted(tok for tok in truth_tokens(DATA) if tok in shown.split(','))
    assert leaked == [], leaked[:5]


# ---------------------------------------------------------------- ENV-36 (в)

def test_ENV36_handout_excludes_truth_file(tmp_path):
    """ENV-36 (в): `env/practice.py` не копирует `truth_pilot.csv` в раздачу, а данные — копирует."""
    practice = _practice()
    lesson = types.SimpleNamespace(folder=LESSON, slug=SLUG, notebook=NOTEBOOK)
    dest = tmp_path / 'handout_data'
    rels = practice.copy_handout_data(lesson, dest)

    assert 'pilot_stores.csv' in rels
    assert not [r for r in rels if Path(r).name.startswith('truth')], rels
    assert not (dest / 'truth_pilot.csv').exists()
    assert _sha256(dest / 'pilot_stores.csv') == _sha256(DATA / 'pilot_stores.csv')
    assert leak_errors(DATA, dest) == []


# ---------------------------------------------------------------- ENV-36 (г)

def test_ENV36_detector_returned_column(tmp_path):
    """ENV-36 (г): возврат `traffic_uplift` в `pilot_stores.csv` (копия) — красный детектор."""
    truth = pd.read_csv(DATA / 'truth_pilot.csv')
    data = tmp_path / 'data'
    data.mkdir()
    (data / 'truth_pilot.csv').write_bytes((DATA / 'truth_pilot.csv').read_bytes())
    broken = pd.read_csv(DATA / 'pilot_stores.csv').merge(truth[['store', 'traffic_uplift']], on='store')
    broken.to_csv(data / 'pilot_stores.csv', index=False)

    errs = data_errors(data)
    assert errs and any('traffic_uplift' in e for e in errs), errs
    practice = _practice()
    dest = tmp_path / 'handout_broken'
    practice._copy_handout_data_src(data, dest)          # раздача копирует данные как есть
    assert leak_errors(data, dest), 'детектор утечки чисел эталона не сработал'


# ---------------------------------------------------------------- ENV-36 (д)

def test_ENV36_notebook_reads_truth_separately():
    """ENV-36 (д): истина читается из `truth_pilot.csv`; из `pilot_stores.csv` — только наблюдаемое."""
    nb = _notebook()
    code = _code_text(nb)
    for col in FORBIDDEN:
        assert f'pilot["{col}"]' not in code, f'ноутбук читает {col} из данных ученика'
        assert f"pilot['{col}']" not in code
    assert 'truth_pilot.csv' in code
    cell = next(c for c in nb['cells'] if c.get('id') == 'cell-041')
    src = ''.join(cell['source'])
    for name, col in (('traffic_up', 'traffic_uplift'), ('check_up', 'check_uplift'),
                      ('stockout', 'stockout_if_treated')):
        assert f'{name} = truth["{col}"]' in src, (name, col)
    assert len(nb['cells']) == 108, 'состав ячеек ноутбука изменился — числа сценария под угрозой'


# ---------------------------------------------------------------- ENV-36 (е)

def test_ENV36_figures_rebuilt_for_current_notebook():
    """ENV-36 (е): манифест фигур собран по текущему ноутбуку (иначе `build.py --verify` — STALE)."""
    manifest = json.loads((ROOT / 'figures' / SLUG / 'manifest.json').read_text(encoding='utf-8'))
    assert manifest['notebook_sha256'] == _sha256(NOTEBOOK), 'figures/p3 не перевыгнан под ноутбук'
    assert manifest['figures'], 'в манифесте нет фигур'
    for fig in manifest['figures']:
        for side in ('light', 'dark'):
            p = ROOT / 'figures' / SLUG / fig[side]
            assert p.is_file(), p
            assert _sha256(p) == fig[f'{side}_sha256'], f'{p.name}: sha256 не совпал'
