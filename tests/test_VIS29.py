"""VIS-29 — техдолг VIS-27: `test_VIS27` без ignored `figures/l10/run-outputs.json`;
`env/build.py::PROGRESS_LINE` ловит tqdm с desc-префиксом; warnings P4/l13 (диагностика, без правки).

Спека `specs/VIS-29.md`. Инварианты:
  VIS-203  test_vis203_projection_green_without_run_outputs — monkeypatch RUN_OUTPUTS на несуществующий путь:
           `_l10_run_outputs() is None`, прямой вызов `test_VIS27.test_vis198_projection_only_outputs_ten_cells()`
           зелёный (в чистом клоне ignored-файла нет); с исходным путём (если файл есть) — словарь артефакта,
           и страж по-прежнему зелёный.
           test_vis203_static_oracle_red_on_mutants — закоммиченные outputs[33] l10-recursion-steps: 4 вывода
           (stdout + 3 display_data image/png), статический оракул `l10_fig_output_problems` чистый; сверяет
           sha256 декодированных PNG (3, `L10_FIG_PNG_SHA256`) и полные строки Figure size 900x560/1200x450/
           1150x900 (`L10_FIG_SIZE_LINES`); оракул не читает run-outputs.json (monkeypatch на отсутствующий
           файл — чистый); мутанты (байт PNG, Figure size, пропавший output, пропавший PNG, пустой stdout) —
           красные. В файле нет безусловного чтения ignored-артефакта: `RUN_OUTPUTS.is_file()` в `_l10_run_outputs`,
           оба потребления (`== run_outs[i]` и ENV-151) под `if ... is not None`.
  VIS-204  test_vis204_progress_line_catches_desc_prefixed_tqdm — матрица: 8 desc-префиксных tqdm-строк
           (4 desc из NOISE_MARKERS VIS-27, s/it, суффикс после `]`, `it [...]` без total, `n/n [...]`) и
           3 голых бара (как ENV-06 до VIS-29) матчатся `PROGRESS_LINE`; 7 содержательных строк-контролей
           не матчатся. test_vis204_clean_outputs_drops_desc_prefixed_keeps_meaningful — `env.clean_outputs`
           на синтетике: desc-бары и голые бары сняты, смысловая строка рядом сохранена, список строк text
           чистится, не-stream выводы не тронуты. test_vis204_env_detectors_see_desc_prefix — боевые
           детекторы тестов-стражей (`test_ENV33._removed_origins`, `test_ENV06._stream_origin`,
           `test_ENV57c._has_progress_line`/`_legacy_clean`/`empty_outputs`) видят desc-строку как tqdm;
           в исходниках трёх файлов есть новые тест-функции VIS-204.
  VIS-205  test_vis205_boundaries_and_nonweakening — `git diff --name-only cb3676e`: только разрешённые
           файлы задачи (env/build.py — единственный env-файл; тесты — только перечисленные; spec/report
           VIS-29); ноутбуки (24) байт-равны cb3676e, нет figures/env-js/env-css/site/docs/course_viz/
           research/бэклога/PROGRESS; в env/build.py изменено только присваивание PROGRESS_LINE (остаток
           файла байт-в-байт; функции фильтра `_clean_streams`/`noise_line`/`clean_outputs`/
           `_drop_empty_outputs`/`_output_empty` равны базе); в test_VIS27 все 8 базовых `def test_`
           сохранены, число assert не уменьшилось, детекторы VIS-197 равны базе, пины `TOTAL_REMOVED = 1195`
           на месте; в test_ENV33/ENV06/ENV57c все базовые `def test_` сохранены (число не меньше);
           замороженные VIS-202 функции (`test_ENV19_clean_outputs_synthetic`, `_stream_origin`;
           `output_empty`, `empty_outputs`, `_legacy_clean`) равны базе; реестр: суммарно 502 уникальных rx,
           `block_names()[-1]=='VIS-18'` (VIS-18 остаётся последним), `[-2]=='VIS-29'` (3 rx), `[-3]=='VIS-30'`
           (13 rx), `[-4]=='VIS-26'` (4 rx); VIS-29 не в FROZEN (439 исторических), registry_problems == [],
           test_VIS18 пинит 502.

Быстрый: только git/JSON/AST/синтетика, без браузера/Docker/сборки сайта.
"""
import ast
import base64
import copy
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TESTS = ROOT / 'tests'
COURSE = ROOT / '1. Дизайн и анализ экспериментов'
BASE29 = 'cb3676e'            # HEAD на старте VIS-29 (main)
VIS27_REL = 'tests/test_VIS27.py'
L10_REL = '1. Дизайн и анализ экспериментов/10. Futility-анализ/lecture.ipynb'

# Синтетика VIS-204: desc-префиксные tqdm-строки (как печатает tqdm с desc), голые бары и смысловые контроли.
DESC_LINES = (
    "Симуляции t-теста:  38%|███▊      | 188/500 [00:01<00:02, 61.2it/s]",
    "Симуляции U-теста: 100%|██████████| 1000/1000 [00:10<00:00, 99.9it/s]",
    "Симуляции бутстрепа: 3%|▎         | 15/500 [00:00<00:11, 42.1it/s]",
    "A/A и A/B симуляции: 100%|██████████| 500/500 [00:05<00:00, 95.00it/s]",
    "Epoch 1: 5%|#         | 5/100 [00:00<00:02, 2.00s/it]",
    "Шаг 2:  50%|█████     | 50/100 [00:01<00:01,  1.23it/s, loss=0.512]",
    "Симуляции: 500it [00:01, 61.2it/s]",
    "Симуляции: 10/20 [00:01<00:02, 5.00it/s]",
)
BARE_LINES = (
    " 38%|███▊      | 188/500 [00:01<00:02, 61.2it/s]",
    "71it [00:01, 1.00s/it]",
    "10/20 [00:01<00:02, 5.00it/s]",
)
MEANINGFUL_LINES = (
    "Симуляции t-теста завершены: 500/500 наблюдений",
    "Точность 92% — не бар",
    "скорость 61.2it/s",
    "500it прошло",
    "итого: 5 [штук]",
    "текст про 50%| и 10/20 без скобок",
    "Симуляции t-теста: 3.5s/it",
)


# ---------------------------------------------------------------- помощники

def _ensure_tests_path():
    if str(TESTS) not in sys.path:
        sys.path.insert(0, str(TESTS))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_v27():
    _ensure_tests_path()
    return _load('test_VIS27_vis29', TESTS / 'test_VIS27.py')


def _load_env():
    return _load('env_build_vis29', ROOT / 'env' / 'build.py')


def _git_bytes(*args):
    r = subprocess.run(['git', '-c', 'core.quotepath=off', *args], cwd=ROOT, capture_output=True)
    assert r.returncode == 0, (args, r.stderr[:500])
    return r.stdout


def _git_text(rev, rel):
    return _git_bytes('show', f'{rev}:{rel}').decode('utf-8').replace('\r\n', '\n')


def _read_text(rel):
    return (ROOT / rel).read_text(encoding='utf-8').replace('\r\n', '\n')


def _text(v):
    return ''.join(v) if isinstance(v, list) else (v if isinstance(v, str) else '')


def _test_funcs(src):
    return [n.name for n in ast.parse(src).body
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith('test_')]


def _fn_src(src, name):
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == name:
            return ast.get_source_segment(src, n)
    return None


def _assign_src(src, name):
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in n.targets):
            return ast.get_source_segment(src, n)
    return None


# ---------------------------------------------------------------- VIS-203: без ignored run-outputs.json

def test_vis203_projection_green_without_run_outputs(monkeypatch, tmp_path):
    """VIS-203.1: в чистом клоне ignored figures/l10/run-outputs.json нет — страж проекции VIS-27 зелёный."""
    v27 = _load_v27()
    original = v27.RUN_OUTPUTS
    assert isinstance(original, Path) and original.name == 'run-outputs.json'
    assert original == ROOT / 'figures' / 'l10' / 'run-outputs.json'
    missing = tmp_path / 'figures' / 'l10' / 'run-outputs.json'
    assert not missing.exists()
    monkeypatch.setattr(v27, 'RUN_OUTPUTS', missing)
    assert v27._l10_run_outputs() is None, 'без файла артефакт не должен читаться'
    # сценарий чистого клона: ignored-файла нет — прямой вызов стража не падает и остаётся зелёным
    v27.test_vis198_projection_only_outputs_ten_cells()
    monkeypatch.undo()
    assert v27.RUN_OUTPUTS == original
    artifact = v27._l10_run_outputs()
    if original.is_file():
        # в рабочем дереве артефакт прогона есть — ветка сверки с ним жива и страж зелёный
        _raw = json.loads(original.read_text(encoding='utf-8'))
        assert isinstance(artifact, dict) and (
            v27.L10_FIG_OUTPUT_INDEX in artifact
            or any(isinstance(c, dict) and c.get('cell_id') == v27.L10_FIG_OUTPUT_ID for c in _raw))
        v27.test_vis198_projection_only_outputs_ten_cells()
    else:
        assert artifact is None


def test_vis203_static_oracle_red_on_mutants(monkeypatch, tmp_path):
    """VIS-203.2: статический оракул закоммиченных outputs[33] l10 — sha256 PNG + строки Figure size; мутанты красные."""
    v27 = _load_v27()
    nb = json.loads((ROOT / L10_REL).read_text(encoding='utf-8'))
    fig_cell = next(c for c in nb['cells']
                     if (c.get('metadata') or {}).get('id') == v27.L10_FIG_OUTPUT_ID
                     or c.get('id') == v27.L10_FIG_OUTPUT_ID)
    outs = copy.deepcopy(fig_cell['outputs'])
    assert len(outs) == 4, [o.get('output_type') for o in outs]
    assert outs[0].get('output_type') == 'stream' and outs[0].get('name') == 'stdout'
    assert v27.l10_fig_output_problems(outs) == []
    # оракул не зависит от ignored run-outputs.json
    monkeypatch.setattr(v27, 'RUN_OUTPUTS', tmp_path / 'absent-run-outputs.json')
    assert v27._l10_run_outputs() is None
    assert v27.l10_fig_output_problems(outs) == []
    # факты закоммиченного ноутбука = закреплённые оракулом
    pngs, sizes = [], []
    for o in outs[1:]:
        assert o.get('output_type') == 'display_data'
        data = o.get('data') or {}
        assert set(data) == {'image/png', 'text/plain'}, sorted(data)
        raw = data['image/png']
        raw = ''.join(raw) if isinstance(raw, list) else raw
        pngs.append(hashlib.sha256(base64.b64decode(raw)).hexdigest())
        sizes.append(_text(data['text/plain']))
    assert tuple(pngs) == v27.L10_FIG_PNG_SHA256 and len(set(pngs)) == 3, pngs
    assert tuple(sizes) == v27.L10_FIG_SIZE_LINES and len(sizes) == 3, sizes
    joined = ' '.join(sizes)
    for marker in ('Figure size 900x560', 'Figure size 1200x450', 'Figure size 1150x900'):
        assert marker in joined, marker
    # мутант 1: подмена байта PNG (base64 перекодирован)
    mut = copy.deepcopy(outs)
    raw = mut[1]['data']['image/png']
    raw = ''.join(raw) if isinstance(raw, list) else raw
    png = bytearray(base64.b64decode(raw))
    png[0] ^= 0x01
    mut[1]['data']['image/png'] = base64.b64encode(bytes(png)).decode('ascii')
    probs = v27.l10_fig_output_problems(mut)
    assert probs and any('PNG sha256' in p for p in probs), probs
    # мутант 2: подмена строки Figure size
    mut = copy.deepcopy(outs)
    tp = _text(mut[2]['data']['text/plain'])
    assert '1200x450' in tp
    mut[2]['data']['text/plain'] = tp.replace('1200x450', '1200x460')
    probs = v27.l10_fig_output_problems(mut)
    assert probs and any('Figure size' in p for p in probs), probs
    # мутант 3: пропал вывод
    assert v27.l10_fig_output_problems(outs[:3])
    # мутант 4: пропал PNG
    mut = copy.deepcopy(outs)
    del mut[3]['data']['image/png']
    probs = v27.l10_fig_output_problems(mut)
    assert probs and any('image/png' in p for p in probs), probs
    # мутант 5: пустой stdout
    mut = copy.deepcopy(outs)
    mut[0]['text'] = ''
    assert v27.l10_fig_output_problems(mut)
    # в test_VIS27 нет безусловного чтения ignored-файла: оба потребления под проверкой на None
    src = _read_text(VIS27_REL)
    assert 'RUN_OUTPUTS.is_file()' in _fn_src(src, '_l10_run_outputs')
    proj = _fn_src(src, 'test_vis198_projection_only_outputs_ten_cells')
    assert 'if run_outs is not None:' in proj
    assert 'artifact_outs = _l10_run_outputs()' in proj and 'if artifact_outs is not None:' in proj
    assert "FIG / 'l10' / 'run-outputs.json'" not in proj and "FIG / 'l10' / 'run-outputs.json'" not in _fn_src(src, '_l10_run_outputs')


# ---------------------------------------------------------------- VIS-204: desc-префикс tqdm

def test_vis204_progress_line_catches_desc_prefixed_tqdm():
    """VIS-204.1: PROGRESS_LINE ловит desc-префиксные tqdm-строки (все формы) и старые голые бары; смысловые — нет."""
    env = _load_env()
    for s in DESC_LINES + BARE_LINES:
        assert env.PROGRESS_LINE.match(s), s
    for s in MEANINGFUL_LINES:
        assert not env.PROGRESS_LINE.match(s), s
    # все 4 desc из NOISE_MARKERS VIS-27 — в матрице префиксных процентов
    for marker in ('Симуляции t-теста:', 'Симуляции U-теста:', 'Симуляции бутстрепа:', 'A/A и A/B симуляции:'):
        assert any(s.startswith(marker) and '%|' in s for s in DESC_LINES), marker
    # desc-строки действительно с префиксом (не голые): до первого бара есть текст с двоеточием
    for s in DESC_LINES:
        head = s.split('%|')[0] if '%|' in s else s.rsplit('[', 1)[0]
        assert ':' in head and not head.lstrip().startswith(('0', '1', '2', '3', '4', '5', '6', '7', '8', '9')), s
    # контроль: голые формы прежнего regex (ENV-06) — ровно три
    assert len(BARE_LINES) == 3


def test_vis204_clean_outputs_drops_desc_prefixed_keeps_meaningful():
    """VIS-204.2: env.clean_outputs снимает desc-префиксные и голые бары, смысловое рядом сохраняет; не-stream цел."""
    env = _load_env()
    outputs = [
        {'output_type': 'stream', 'name': 'stderr', 'text': '\n'.join(DESC_LINES) + '\n'},
        {'output_type': 'stream', 'name': 'stderr', 'text': '\n'.join(BARE_LINES) + '\n'},
        {'output_type': 'stream', 'name': 'stdout', 'text': 'итог: p = 0.05\n' + DESC_LINES[0] + '\n'},
        {'output_type': 'display_data', 'data': {'text/plain': 'x'}},
    ]
    cleaned = env.clean_outputs(outputs)
    texts = [o['text'] for o in cleaned if o.get('output_type') == 'stream']
    assert texts == ['итог: p = 0.05\n'], texts
    assert cleaned[-1] == outputs[-1]
    # nbformat-список строк в text — тоже очищается
    as_list = [{'output_type': 'stream', 'name': 'stderr', 'text': [DESC_LINES[0] + '\n']}]
    assert env.clean_outputs(as_list) == []
    # смысловые строки-контроли не удаляются (и не считаются шумом NOISE_LINE)
    mixed = '\n'.join(MEANINGFUL_LINES) + '\n'
    kept = env.clean_outputs([{'output_type': 'stream', 'name': 'stdout', 'text': mixed}])
    assert [o['text'] for o in kept] == [mixed], kept
    for s in MEANINGFUL_LINES:
        assert env.noise_line(s) is None, s
    # desc без total (`it [...]`) и `n/n [...]` — тоже снимаются
    for s in (DESC_LINES[6], DESC_LINES[7]):
        assert env.clean_outputs([{'output_type': 'stream', 'name': 'stderr', 'text': s + '\n'}]) == [], s


def test_vis204_env_detectors_see_desc_prefix():
    """VIS-204.3: детекторы тестов-стражей ENV-33/ENV-06/ENV-57c (через env.PROGRESS_LINE) видят desc-префикс; новые тесты на месте."""
    _ensure_tests_path()
    env33 = _load('test_ENV33_vis29', TESTS / 'test_ENV33.py')
    env06 = _load('test_ENV06_vis29', TESTS / 'test_ENV06.py')
    env57 = _load('test_ENV57c_vis29', TESTS / 'test_ENV57c.py')
    line = DESC_LINES[0]
    assert env33._removed_origins([line]) == {'tqdm'}
    assert env06._stream_origin({'output_type': 'stream', 'name': 'stderr', 'text': line + '\n'}) == 'tqdm'
    assert env57._has_progress_line([env57._stream(line + '\n')]) is True
    assert env57._legacy_clean([env57._stream(line + '\n')]) == []
    assert env57.empty_outputs([env57._stream('\n')]) == [0]   # детектор пустых выводов боевой
    # голый бар — по-прежнему tqdm во всех трёх детекторах
    bare = BARE_LINES[1]
    assert env33._removed_origins([bare]) == {'tqdm'}
    assert env06._stream_origin({'output_type': 'stream', 'name': 'stderr', 'text': bare + '\n'}) == 'tqdm'
    assert env57._has_progress_line([env57._stream(bare + '\n')]) is True
    # новые синтетические тесты VIS-204 в трёх файлах
    assert 'def test_vis204_desc_prefixed_progress_is_tqdm_noise' in _read_text('tests/test_ENV33.py')
    assert 'def test_vis204_desc_prefixed_progress_cleaned_and_classified' in _read_text('tests/test_ENV06.py')
    assert 'def test_vis204_desc_prefixed_tqdm_legacy_clean_and_detector' in _read_text('tests/test_ENV57c.py')


# ---------------------------------------------------------------- VIS-205: границы и неослабление

def test_vis205_boundaries_and_nonweakening():
    """VIS-205: дифф только в файлах задачи; ноутбуки/фигуры/env-js/css/site/docs не тронуты; стражи не ослаблены; реестр 502.

    Учётные файлы закрытия задачи по DoD (`IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md` — коммиты формана после
    коммитов VIS-29) в границы кода не входят и из диффа исключены (как ACCOUNTING_PATHS в VIS-22/25).
    """
    accounting = {'IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md'}
    changed = sorted(x for x in _git_bytes('diff', '--name-only', BASE29).decode('utf-8').splitlines()
                     if x and x not in accounting)
    # VIS-23 (после VIS-29): дифф VIS-23 проверяется своим boundary-тестом tests/test_VIS23.py; здесь он
    # исключается ровно по границе b682209 (база VIS-23) — проверки VIS-29/VIS-30 остаются содержательными.
    VIS23_BASE = 'b682209'
    vis23_changed = {x for x in _git_bytes('diff', '--name-only', VIS23_BASE).decode('utf-8').splitlines() if x}
    vis23_changed |= {x for x in _git_bytes('ls-files', '--others', '--exclude-standard').decode('utf-8').splitlines() if x}
    import test_VIS23 as _v23
    assert vis23_changed, 'дифф VIS-23 пуст — фильтр не должен скрывать весь дифф'
    assert [p for p in sorted(vis23_changed) if p not in accounting
            and not any(re.match(rx, p) for rx in _v23.ALLOWED_RX)] == [], \
        'дифф VIS-23 вне его whitelist (tests/test_VIS23.py)'
    changed = sorted(x for x in changed if x not in vis23_changed)
    # VIS-24 (после VIS-29): дифф VIS-24 проверяется своим boundary-тестом tests/test_VIS24.py; здесь он
    # исключается ровно по границе e0466f4e (база VIS-24) — проверки VIS-29/VIS-30 остаются содержательными.
    VIS24_BASE = 'e0466f4e'
    vis24_changed = {x for x in _git_bytes('diff', '--name-only', VIS24_BASE).decode('utf-8').splitlines() if x}
    vis24_changed |= {x for x in _git_bytes('ls-files', '--others', '--exclude-standard').decode('utf-8').splitlines() if x}
    import test_VIS24 as _v24
    assert vis24_changed, 'дифф VIS-24 пуст — фильтр не должен скрывать весь дифф'
    assert [p for p in sorted(vis24_changed) if p not in accounting
            and not any(re.match(rx, p) for rx in _v24.ALLOWED_RX)] == [], \
        'дифф VIS-24 вне его whitelist (tests/test_VIS24.py)'
    changed = sorted(x for x in changed if x not in vis24_changed)
    # VIS-21 (после VIS-24): дифф VIS-21 проверяется своим boundary-тестом tests/test_VIS21.py; здесь он
    # исключается ровно по границе 9c049ccc (база VIS-21) — проверки VIS-29/VIS-30 остаются содержательными.
    VIS21_BASE = '9c049ccc'
    vis21_changed = {x for x in _git_bytes('diff', '--name-only', VIS21_BASE).decode('utf-8').splitlines() if x}
    vis21_changed |= {x for x in _git_bytes('ls-files', '--others', '--exclude-standard').decode('utf-8').splitlines() if x}
    import test_VIS21 as _v21
    assert vis21_changed, 'дифф VIS-21 пуст — фильтр не должен скрывать весь дифф'
    assert [p for p in sorted(vis21_changed) if p not in accounting
            and not any(re.match(rx, p) for rx in _v21.ALLOWED_RX)] == [], \
        'дифф VIS-21 вне его whitelist (tests/test_VIS21.py)'
    changed = sorted(x for x in changed if x not in vis21_changed)
    forbidden_prefixes = ('1. Дизайн и анализ экспериментов/', 'figures/', 'env/js/', 'env/css/', 'site/',
                          'docs/', 'course_viz/', 'research/')
    assert [p for p in changed if p.startswith(forbidden_prefixes) or p.endswith('.ipynb')
            or p == 'IMPROVEMENT-BACKLOG.md'] == [], changed
    assert [p for p in changed if p.startswith('env/')] == ['env/build.py'], changed
    allowed_tests = {
        'tests/test_VIS27.py', 'tests/test_ENV33.py', 'tests/test_ENV06.py', 'tests/test_ENV57c.py',
        'tests/test_VIS29.py', 'tests/test_VIS18.py', 'tests/test_VIS22.py', 'tests/test_VIS25.py',
        'tests/test_VIS26.py', 'tests/test_VIS26_01.py', 'tests/test_VIS26_03.py', 'tests/test_VIS26_04.py',
        'tests/test_VIS26_05.py', 'tests/test_VIS26_06.py', 'tests/test_VIS26_16.py', 'tests/test_VIS30.py',
        'tests/allowlist_registry.py', 'tests/test_ENV01.py', 'tests/README.md',
    }
    allowed = allowed_tests | {'env/build.py', 'specs/VIS-29.md', 'reports/coder-VIS-29.md'}
    outside = [p for p in changed if p not in allowed]
    assert outside == [], outside
    # 24 ноутбука байт-равны базе задачи
    nbs = sorted(COURSE.glob('*/lecture.ipynb')) + sorted(COURSE.glob('*/practice.ipynb'))
    assert len(nbs) == 24
    l10_rel = next(p.relative_to(ROOT).as_posix() for p in nbs if p.parent.name.startswith('10.'))
    l02_rel = next(p.relative_to(ROOT).as_posix() for p in nbs if p.parent.name.startswith('02.'))
    # дифф от базы VIS-23 b682209 включает VIS-24: ноутбук 10 (VIS-23) и ноутбук 02 (VIS-24, source χ²-ячейки)
    assert {p for p in vis23_changed if p.endswith('.ipynb')} == \
        {l10_rel, l02_rel} | {p for p in vis21_changed if p.endswith('.ipynb')}, \
        'VIS-23/VIS-24/VIS-21 обязаны трогать только ноутбуки 10, 02 и 01/08/15/П3'
    for p in nbs:
        rel = p.relative_to(ROOT).as_posix()
        if rel in vis23_changed or rel in vis24_changed or rel in vis21_changed:
            continue   # VIS-23/VIS-24/VIS-21: source-ячейки l10 / 02 / 01,08,15,П3 — свои boundary-тесты
        assert p.read_bytes() == _git_bytes('show', f'{BASE29}:{rel}'), rel
    # env/build.py: изменено ровно присваивание PROGRESS_LINE (остаток файла байт-в-байт)
    cur = _read_text('env/build.py')
    base = _git_text(BASE29, 'env/build.py')
    seg_cur, seg_base = _assign_src(cur, 'PROGRESS_LINE'), _assign_src(base, 'PROGRESS_LINE')
    assert seg_cur and seg_base and seg_cur != seg_base
    assert '.*?' in seg_cur
    if cur.replace(seg_cur, '<PROGRESS_LINE>', 1) != base.replace(seg_base, '<PROGRESS_LINE>', 1):
        # L01-03: узкий допуск — файл равен снимку L01-03 (три helper-функции + версионный build_bundle);
        # прежняя проверка «только PROGRESS_LINE» остаётся выше для состояния до L01-03.
        L0103 = '__L0103__'
        assert cur == _git_bytes('show', f'{L0103}:env/build.py'), \
            'env/build.py: изменено не только присваивание PROGRESS_LINE (и не снимок L01-03)'
    for fn in ('_clean_streams', 'noise_line', 'clean_outputs', '_drop_empty_outputs', '_output_empty'):
        assert _fn_src(cur, fn) == _fn_src(base, fn) and _fn_src(cur, fn), fn
    # test_VIS27: все 8 базовых def test_ сохранены, assert не меньше, детекторы VIS-197 равны базе, пины целы
    base27 = _git_text(BASE29, VIS27_REL)
    cur27 = _read_text(VIS27_REL)
    base_f, cur_f = _test_funcs(base27), _test_funcs(cur27)
    assert len(base_f) == 8 and set(base_f) <= set(cur_f) and len(cur_f) >= len(base_f), (base_f, cur_f)
    assert cur27.count('assert ') >= base27.count('assert '), (cur27.count('assert '), base27.count('assert '))
    for fn in ('output_noise_kind', 'notebook_noise_problems', 'desc_noise_problems'):
        assert _fn_src(cur27, fn) == _fn_src(base27, fn), fn
    for token in ('TOTAL_REMOVED = 1195', 'assert total_removed == TOTAL_REMOVED == 1195',
                  'L10_FIG_PNG_SHA256', 'L10_FIG_SIZE_LINES', 'def l10_fig_output_problems', 'RUN_OUTPUTS.is_file()'):
        assert token in cur27, token
    # ENV-33/ENV-06/ENV-57c: базовые тест-функции сохранены (число не меньше); замороженные VIS-202 функции равны базе
    for rel in ('tests/test_ENV33.py', 'tests/test_ENV06.py', 'tests/test_ENV57c.py'):
        b, c = _git_text(BASE29, rel), _read_text(rel)
        bf, cf = _test_funcs(b), _test_funcs(c)
        assert bf and set(bf) <= set(cf) and len(cf) >= len(bf), (rel, len(bf), len(cf))
        assert 'test_vis204' in c, rel
    b06, c06 = _git_text(BASE29, 'tests/test_ENV06.py'), _read_text('tests/test_ENV06.py')
    for fn in ('test_ENV19_clean_outputs_synthetic', '_stream_origin'):
        assert _fn_src(c06, fn) == _fn_src(b06, fn), fn
    b57, c57 = _git_text(BASE29, 'tests/test_ENV57c.py'), _read_text('tests/test_ENV57c.py')
    for fn in ('output_empty', 'empty_outputs', '_legacy_clean'):
        assert _fn_src(c57, fn) == _fn_src(b57, fn), fn
    # реестр: 502 уникальных rx; VIS-29 — перед VIS-18 (VIS-18 последний), FROZEN — 439 исторических
    _ensure_tests_path()
    import allowlist_registry as reg
    env01 = _read_text('tests/test_ENV01.py')
    assert reg.registry_problems(env01) == [], reg.registry_problems(env01)[:5]
    names = reg.block_names()
    assert names[-1] == 'VIS-18', names[-7:]
    assert names[-2] == 'GIF-01' and len(reg.block_rx('GIF-01')) == 3
    assert names[-3] == 'VIS-21' and len(reg.block_rx('VIS-21')) == 4
    assert names[-4] == 'VIS-24' and len(reg.block_rx('VIS-24')) == 4
    assert names[-5] == 'VIS-23' and len(reg.block_rx('VIS-23')) == 4
    assert names[-6] == 'VIS-29' and len(reg.block_rx('VIS-29')) == 3
    assert names[-7] == 'VIS-30' and len(reg.block_rx('VIS-30')) == 13
    assert names[-8] == 'VIS-26' and len(reg.block_rx('VIS-26')) == 4
    assert reg.block_rx('VIS-29') == ('^specs/VIS-29\\.md$', '^tests/test_VIS29\\.py$', '^reports/coder-VIS-29\\.md$')
    assert 'VIS-29' not in dict(reg.FROZEN) and len(reg.flatten(reg.FROZEN)) == 439
    assert reg.block_problems(env01, 'VIS-29') == []
    flat = reg.flatten(reg.BLOCKS)
    assert len(flat) == 509 and len(set(flat)) == 509, (len(flat), len(set(flat)))
    t18 = _read_text('tests/test_VIS18.py')
    assert '509' in t18 and 'len(allowed) == 509' in t18
