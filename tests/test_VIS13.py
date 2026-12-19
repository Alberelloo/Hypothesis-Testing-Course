"""VIS-13 — ре-бейзлайн стражей ENV-58 и VIS-09c после VIS-08a (без ослабления; specs/VIS-13.md).

Постановка — specs/VIS-13.md (Т.1–Т.5, инварианты VIS-105…VIS-107). VIS-08a изменила корпус л02: Т.3 сняла
статичный дубль c41 (позиционные id сдвинулись c77→c76, c101→c100), Т.5 вынесла 2 base64-иллюстрации в assets/,
Т.6 перекрасила FWER-ячейку (бывш. c101, теперь c100). Задача возвращает двум стражам точные ожидания фактам на
диске и добавляет контроль «ожидания = фактам» с детекторами. Тест не содержит литерала числа слайдов (ENV-181),
не импортирует site/build_site.py и не запускает перевыгонку.

Инварианты:
  VIS-105 (контентный+детектор)  ENV-58 зелёный: в markdown л02 `data:image/…;base64` нет (0 вхождений); файлы
                                 `assets/l02_evidence_pyramid.png` (ячейка `#6`) и `assets/l02_pregnancy_test.jpeg`
                                 (`EKCHvEqVdW_c`) существуют и упомянуты в своих ячейках; `C100_SHA256` теста ENV-58
                                 == sha256(`figures/l02/c100-{light,dark}.svg`); `OLD_CELLS` ⊆ ячейкам манифеста,
                                 без c41/c77/c101 и с c76/c100 (13 ячеек, 16 пар); детектор — base64 в любой
                                 markdown-ячейке л02 красный.
  VIS-106 (контентный+детектор)  VIS-09c (VIS-79/82) зелёный: `C100_*` == sha256 файлов c100; `REPORT_TOTALS` ==
                                 {static_figures 203, interact_sets 35, lessons_with_figures 23, svg_files 1244};
                                 `l02.static_figures` == 18; VIS-82 обращается к c100 (не c101); детекторы подмены
                                 sha/totals красные; VIS-80/VIS-83 (и VIS-99 в test_VIS08a.py) не правятся.
  VIS-107 (структурный+детекторы)  дифф START..<закрывающий VIS-13> ⊆ «Разрешённые пути», путей из «Не входит»
                                 (figures/, env/, ноутбуки, test_VIS08a.py, test_AI_core_untouched.py, test_V1.py,
                                 test_VIZ_figures.py, reports/viz-figures.json, ADR, бэклог/PROGRESS) нет;
                                 детекторы списков и синтетической истории.
"""
import ast
import copy
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
COURSE = ROOT / '1. Дизайн и анализ экспериментов'
FIG = ROOT / 'figures'
TESTS = ROOT / 'tests'
REPORT_PATH = ROOT / 'reports' / 'viz-figures.json'

if str(TESTS) not in sys.path:
    sys.path.insert(0, str(TESTS))

SPEC_COMMIT = '1953ff6'          # коммит спеки specs/VIS-13.md (первое изменение по задаче)
REPORT_TOTALS = {'static_figures': 203, 'interact_sets': 35, 'lessons_with_figures': 23, 'svg_files': 1244}
L02_STATIC_FIGURES = 18
OLD_CELLS_COUNT = 13
OLD_PAIRS = 16
REMOVED_IDS = ('c41', 'c77', 'c101')
ADDED_IDS = ('c76', 'c100')

# VIS-105: две бывшие base64-иллюстрации л02 — теперь файлы assets/ в тех же ячейках (T.5 VIS-08a).
ILLUSTRATION_FILES = {
    '#6': 'assets/l02_evidence_pyramid.png',           # пирамида иерархии доказательности
    'EKCHvEqVdW_c': 'assets/l02_pregnancy_test.jpeg',  # ошибки I и II рода
}
DATA_IMAGE_BASE64 = re.compile(r'data:image/[a-z0-9.+-]+;base64,', re.I)

# VIS-107: «Разрешённые пути» и «Не входит» specs/VIS-13.md.
ALLOWED_RX = [
    r'^specs/VIS-13\.md$',
    r'^tests/test_VIS13\.py$',
    r'^tests/test_ENV58\.py$',
    r'^tests/test_VIS09c\.py$',
    r'^tests/test_ENV01\.py$',
    r'^tests/README\.md$',
    r'^reports/(coder|tester|reviewer)-VIS-13\.md$',
    r'^reports/cycles/VIS-13-.*\.json$',
]
FORBIDDEN_RX = [
    r'^figures/',
    r'^env/',
    r'^design/',
    r'^course_viz/',
    r'^site/',
    r'^docs/decisions/',
    r'^specs/(?!VIS-13\.md$)',
    r'^IMPROVEMENT-BACKLOG\.md$',
    r'^docs/PROGRESS\.md$',
    r'^reports/viz-figures\.json$',
    r'^tests/(test_VIS08a|test_AI_core_untouched|test_VIS06|test_V1|test_VIZ_figures|test_VIS09b|'
    r'test_VIS01|test_VIS02b|test_VIS03|test_VIS04|test_VIS07)\.py$',
    r'^1\. Дизайн и анализ экспериментов/[^/]*/(lecture|practice)\.ipynb$',
]

# VIS-106: в tests/test_VIS09c.py относительно коммита спеки правятся только VIS-79/VIS-82 и их helper.
VIS09C_REBASELINE_FNS = {
    '_figure_identity_problems',
    'test_inv_vis79_figures_rebuilt_bytes_unchanged',
    'test_inv_79_detector_changed_svg_or_tool_sha_caught',
    'test_inv_vis82_hero_requires_svg_font_at_least_n',
}


# ---------------------------------------------------------------- общие помощники

def _load_module(name):
    spec = importlib.util.spec_from_file_location(f'vis13_{name}', TESTS / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@lru_cache(maxsize=None)
def _env58():
    return _load_module('test_ENV58')


@lru_cache(maxsize=None)
def _vis09c():
    return _load_module('test_VIS09c')


def _notebook_path():
    hits = [d for d in COURSE.iterdir() if d.is_dir() and d.name.split('. ', 1)[0] == '02']
    assert len(hits) == 1, hits
    return hits[0] / 'lecture.ipynb'


def _load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def _cid(cell):
    return (cell.get('metadata') or {}).get('id') or cell.get('id')


def _src(cell):
    s = cell['source']
    return ''.join(s) if isinstance(s, list) else s


def _git(*args, cwd=ROOT):
    try:
        r = subprocess.run(['git', '-c', 'core.quotepath=off', *args], cwd=cwd, capture_output=True,
                           stdin=subprocess.DEVNULL)
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


def _function_sources(src):
    out = {}
    for node in ast.parse(src).body:
        if isinstance(node, ast.FunctionDef):
            out[node.name] = '\n'.join(src.splitlines()[node.lineno - 1:node.end_lineno])
    return out


def _function_source(rel, name):
    return _function_sources((TESTS / rel).read_text(encoding='utf-8')).get(name)


# ---------------------------------------------------------------- VIS-105: ENV-58 зелёный по факту

def base64_offenders(nb):
    """VIS-105: любое вхождение `data:image/…;base64` в markdown л02 — нарушение (T.5 VIS-08a: base64 → assets)."""
    out = []
    for k, c in enumerate(nb.get('cells') or []):
        if c.get('cell_type') != 'markdown':
            continue
        for m in DATA_IMAGE_BASE64.finditer(_src(c)):
            out.append((_cid(c) or f'#{k}', m.group(0)))
    return out


def illustration_problems(nb, notebook_dir):
    """VIS-105: файлы двух бывших base64-иллюстраций существуют и упомянуты в своих markdown-ячейках."""
    problems = []
    by_index = {f'#{k}': c for k, c in enumerate(nb.get('cells') or [])}
    by_id = {_cid(c): c for c in nb.get('cells') or [] if _cid(c)}
    for key, rel in sorted(ILLUSTRATION_FILES.items()):
        cell = by_index.get(key) if key.startswith('#') else by_id.get(key)
        if cell is None or cell.get('cell_type') != 'markdown':
            problems.append(f'02: markdown-ячейка {key} иллюстрации не найдена')
            continue
        if rel not in _src(cell):
            problems.append(f'02: markdown-ячейка {key}: нет ссылки на {rel}')
        if not (Path(notebook_dir) / rel).is_file():
            problems.append(f'02: файл иллюстрации отсутствует: {rel}')
    return problems


def _manifest_by_cell(manifest):
    by_cell = {}
    for f in manifest.get('figures') or []:
        by_cell.setdefault(f.get('cell'), []).append(f)
    return by_cell


def manifest_rebase_problems(old_cells, sha_map, manifest, fig_dir):
    """VIS-105: OLD_CELLS ⊆ манифесту l02 (13 ячеек, 16 пар; без c41/c77/c101, с c76/c100);
    C100_SHA256 == sha256 файлов c100-{light,dark}.svg и записям манифеста."""
    problems = []
    by_cell = _manifest_by_cell(manifest)
    missing = sorted(set(old_cells) - set(by_cell))
    if missing:
        problems.append(f'OLD_CELLS не в манифесте l02: {missing}')
    for gone in REMOVED_IDS:
        if gone in old_cells:
            problems.append(f'OLD_CELLS содержит снятый/сдвинутый id {gone}')
    for need in ADDED_IDS:
        if need not in old_cells:
            problems.append(f'OLD_CELLS не содержит {need}')
    if len(old_cells) != OLD_CELLS_COUNT:
        problems.append(f'OLD_CELLS: {len(old_cells)} ячеек вместо {OLD_CELLS_COUNT}')
    pairs = sum(len(v) for k, v in by_cell.items() if k in old_cells)
    if pairs != OLD_PAIRS:
        problems.append(f'OLD_CELLS: {pairs} пар вместо {OLD_PAIRS}')
    for gone in ('c41', 'c101'):
        if gone in by_cell:
            problems.append(f'манифест l02 всё ещё содержит {gone}')
    entries = by_cell.get('c100') or []
    if len(entries) != 1:
        problems.append(f'манифест l02: c100 записей {len(entries)} вместо 1')
    else:
        entry = entries[0]
        for side in ('light', 'dark'):
            name = entry.get(side)
            if name != f'c100-{side}.svg':
                problems.append(f'манифест l02: c100.{side} = {name!r}, ожидается c100-{side}.svg')
            path = Path(fig_dir) / (name or '')
            actual = hashlib.sha256(path.read_bytes()).hexdigest() if name and path.is_file() else None
            if actual is None:
                problems.append(f'нет файла {name}')
                continue
            if sha_map.get(side) != actual:
                problems.append(f'C100_SHA256[{side!r}] != sha256 файла {name}')
            if entry.get(f'{side}_sha256') != actual:
                problems.append(f'манифест l02: c100.{side}_sha256 != sha256 файла {name}')
    return problems


def test_vis105_env58_guard_matches_fact():
    """VIS-105: ENV-58 зелёный — base64 в markdown л02 = 0; файлы иллюстраций на месте и в своих ячейках;
    C100_SHA256 = sha файлов c100; OLD_CELLS ⊆ манифесту (13, без c41/c77/c101, с c76/c100), пар 16."""
    env58 = _env58()
    nb = _load(_notebook_path())
    assert base64_offenders(nb) == []
    assert env58.base64_image_errors(nb) == []
    assert env58.ILLUSTRATIONS == {}, 'T.5 VIS-08a: base64 → assets, перечень base64-иллюстраций пуст'
    assert illustration_problems(nb, _notebook_path().parent) == []
    assert env58.illustration_file_errors(nb) == []
    manifest = json.loads((FIG / 'l02' / 'manifest.json').read_text(encoding='utf-8'))
    problems = manifest_rebase_problems(env58.OLD_CELLS, env58.C100_SHA256, manifest, FIG / 'l02')
    assert problems == [], problems
    assert not hasattr(env58, 'C101_SHA256'), 'C101_SHA256 не переименован в C100_SHA256'
    assert env58.OLD_CELLS <= set(_manifest_by_cell(manifest)), sorted(env58.OLD_CELLS - set(_manifest_by_cell(manifest)))


def test_vis105_detector_base64_return_is_red():
    """VIS-105, детектор: вставка base64 в любую markdown-ячейку л02 — красная (детектор ENV-58 и свой скан)."""
    env58 = _env58()
    nb = _load(_notebook_path())
    assert env58.base64_image_errors(nb) == [] and base64_offenders(nb) == []
    markdown = [k for k, c in enumerate(nb['cells']) if c['cell_type'] == 'markdown']
    assert markdown
    for k in markdown:
        cell = nb['cells'][k]
        original = cell['source']
        for payload in ('![x](data:image/png;base64,iVBORw0KGgo=)',
                        '<img alt="x" src="data:image/png;base64,R0lG">'):
            cell['source'] = [_src({'source': original}), '\n', payload]
            assert env58.base64_image_errors(nb), (k, payload)
            assert base64_offenders(nb), (k, payload)
        cell['source'] = original
        assert env58.base64_image_errors(nb) == [] and base64_offenders(nb) == [], k


def test_vis105_detector_missing_or_renamed_illustration_is_red(tmp_path):
    """VIS-105, детектор: удаление файла иллюстрации или переименование ссылки в ячейке — красные."""
    nb = _load(_notebook_path())
    nbdir = _notebook_path().parent
    assert illustration_problems(nb, nbdir) == []
    assets = tmp_path / 'assets'
    assets.mkdir()
    (assets / 'l02_pregnancy_test.jpeg').write_bytes((nbdir / 'assets' / 'l02_pregnancy_test.jpeg').read_bytes())
    assert illustration_problems(nb, tmp_path) == [
        '02: файл иллюстрации отсутствует: assets/l02_evidence_pyramid.png']
    bad = copy.deepcopy(nb)
    cell = bad['cells'][6]
    cell['source'] = [_src(cell).replace('assets/l02_evidence_pyramid.png', 'assets/l02_evidence_pyramid_old.png')]
    assert illustration_problems(bad, nbdir) == [
        '02: markdown-ячейка #6: нет ссылки на assets/l02_evidence_pyramid.png']


# ---------------------------------------------------------------- VIS-106: VIS-09c зелёный по факту

def report_totals_problems(report, expected=None):
    expected = REPORT_TOTALS if expected is None else expected
    problems = []
    totals = report.get('totals') or {}
    for key, want in expected.items():
        if totals.get(key) != want:
            problems.append(f'totals.{key} = {totals.get(key)!r}, ожидается {want!r}')
    return problems


def l02_static_problems(report):
    got = ((report.get('lessons') or {}).get('l02') or {}).get('static_figures')
    if got != L02_STATIC_FIGURES:
        return [f'l02.static_figures = {got!r}, ожидается {L02_STATIC_FIGURES}']
    return []


def vis82_cell_problems(src):
    problems = []
    if "('c15', 'c18', 'c100')" not in src:
        problems.append('VIS-82: кортеж фигур l02 не (c15, c18, c100)')
    if 'c101' in src:
        problems.append('VIS-82: остался c101')
    return problems


def vis106_unchanged_problems(base_src, cur_src):
    """VIS-106: в tests/test_VIS09c.py относительно коммита спеки правятся только VIS-79/VIS-82 и их helper;
    VIS-80/VIS-83 (и прочие стражи) не изменены."""
    problems = []
    base, cur = _function_sources(base_src), _function_sources(cur_src)
    for name in sorted(set(base) | set(cur)):
        if name in VIS09C_REBASELINE_FNS:
            continue
        if name not in cur:
            problems.append(f'VIS-09c: функция {name} удалена')
        elif name not in base:
            problems.append(f'VIS-09c: добавлена функция {name}')
        elif base[name] != cur[name]:
            problems.append(f'VIS-09c: функция {name} изменена (вне VIS-79/VIS-82 VIS-13)')
    return problems


def test_vis106_vis09c_guard_matches_fact():
    """VIS-106: VIS-09c VIS-79/82 зелёные — C100_* = sha файлов c100; totals 203/35/23/1244; l02.static_figures == 18;
    VIS-82 обращается к c100 (не c101); VIS-79 refs/детектор — c100."""
    vis = _vis09c()
    manifest = json.loads((FIG / 'l02' / 'manifest.json').read_text(encoding='utf-8'))
    entries = _manifest_by_cell(manifest).get('c100') or []
    assert len(entries) == 1, entries
    entry = entries[0]
    files = {}
    for side in ('light', 'dark'):
        path = FIG / 'l02' / f'c100-{side}.svg'
        files[side] = hashlib.sha256(path.read_bytes()).hexdigest()
        assert entry.get(side) == f'c100-{side}.svg'
        assert entry.get(f'{side}_sha256') == files[side]
    assert vis.C100_LIGHT == files['light'] and vis.C100_DARK == files['dark']
    assert not hasattr(vis, 'C101_LIGHT') and not hasattr(vis, 'C101_DARK')
    assert vis._figure_identity_problems('l02', manifest) == []
    assert vis.REPORT_TOTALS == REPORT_TOTALS, vis.REPORT_TOTALS
    report = json.loads(REPORT_PATH.read_text(encoding='utf-8'))
    assert report_totals_problems(report) == [], report_totals_problems(report)
    assert l02_static_problems(report) == [], l02_static_problems(report)
    assert report['lessons']['l02']['interact_sets'] == 2
    src82 = _function_source('test_VIS09c.py', 'test_inv_vis82_hero_requires_svg_font_at_least_n')
    assert src82 is not None
    assert vis82_cell_problems(src82) == [], vis82_cell_problems(src82)
    src79 = _function_source('test_VIS09c.py', '_figure_identity_problems')
    assert src79 and "'c100'" in src79 and 'c101' not in src79
    det79 = _function_source('test_VIS09c.py', 'test_inv_79_detector_changed_svg_or_tool_sha_caught')
    assert det79 and "cell = 'c100' if slug == 'l02' else 'gen026'" in det79 and 'c101' not in det79


def test_vis106_detector_sha_and_totals_substitution_is_red():
    """VIS-106, детекторы: подмена sha256 c100 в манифесте, totals отчёта, static_figures l02 и откат VIS-82
    на c101 — красные."""
    vis = _vis09c()
    manifest = json.loads((FIG / 'l02' / 'manifest.json').read_text(encoding='utf-8'))
    assert vis._figure_identity_problems('l02', manifest) == []
    for side in ('light_sha256', 'dark_sha256'):
        mutant = copy.deepcopy(manifest)
        entry = next(f for f in mutant['figures'] if f.get('cell') == 'c100')
        entry[side] = '0' * 64
        assert vis._figure_identity_problems('l02', mutant), side
    report = json.loads(REPORT_PATH.read_text(encoding='utf-8'))
    assert report_totals_problems(report) == [] and l02_static_problems(report) == []
    for key, wrong in (('static_figures', REPORT_TOTALS['static_figures'] + 1),
                       ('interact_sets', REPORT_TOTALS['interact_sets'] + 1),
                       ('lessons_with_figures', REPORT_TOTALS['lessons_with_figures'] + 1),
                       ('svg_files', REPORT_TOTALS['svg_files'] + 1)):
        mutant = copy.deepcopy(report)
        mutant['totals'][key] = wrong
        assert report_totals_problems(mutant), key
    mutant = copy.deepcopy(report)
    mutant['lessons']['l02']['static_figures'] = L02_STATIC_FIGURES + 1
    assert l02_static_problems(mutant), 'подмена static_figures l02 не поймана'
    src82 = _function_source('test_VIS09c.py', 'test_inv_vis82_hero_requires_svg_font_at_least_n')
    assert vis82_cell_problems(src82) == []
    assert vis82_cell_problems(src82.replace("'c100'", "'c101'", 1)), 'откат VIS-82 на c101 не пойман'


def test_vis106_vis80_vis83_not_weakened():
    """VIS-106: VIS-80/VIS-83 не ослаблены — их тесты не правятся относительно коммита спеки VIS-13; детектор
    ослабления VIS-80 ловится."""
    base = _git('show', f'{SPEC_COMMIT}:tests/test_VIS09c.py')
    if base is None:
        pytest.skip('нет git-объекта коммита спеки VIS-13 (1953ff6)')
    base_src = base.decode('utf-8')
    cur_src = (TESTS / 'test_VIS09c.py').read_text(encoding='utf-8')
    assert base_src != cur_src, 'tests/test_VIS09c.py не ре-бейзлайнен'
    problems = vis106_unchanged_problems(base_src, cur_src)
    assert problems == [], problems
    base_fns, cur_fns = _function_sources(base_src), _function_sources(cur_src)
    for name in ('test_inv_vis80_ai_core_layer', 'test_inv_vis83_reading_marked_equals_auto',
                 'test_inv_vis83_corpus_reading_independent_of_labels',
                 'test_inv_80_detector_ai_core_layer_non_additive_red',
                 'test_inv_83_detector_label_dependent_reading_caught'):
        assert name in base_fns and base_fns[name] == cur_fns.get(name), name
    mutant = cur_src.replace('assert len(ai.PINNED_EDITS_VIS09C) == 39',
                             'assert len(ai.PINNED_EDITS_VIS09C) >= 0', 1)
    assert mutant != cur_src
    assert any('test_inv_vis80_ai_core_layer' in p for p in vis106_unchanged_problems(base_src, mutant))


def test_vis106_vis99_not_weakened():
    """VIS-106: VIS-99 (test_VIS08a.py) не ослаблен — функция не правится относительно коммита спеки VIS-13."""
    base = _git('show', f'{SPEC_COMMIT}:tests/test_VIS08a.py')
    if base is None:
        pytest.skip('нет git-объекта коммита спеки VIS-13 (1953ff6)')
    base_fns = _function_sources(base.decode('utf-8'))
    cur_fns = _function_sources((TESTS / 'test_VIS08a.py').read_text(encoding='utf-8'))
    base_fn = base_fns.get('test_inv_vis99_slideshow_unchanged')
    cur_fn = cur_fns.get('test_inv_vis99_slideshow_unchanged')
    assert base_fn and cur_fn, 'VIS-99 отсутствует в test_VIS08a.py'
    assert base_fn == cur_fn, 'VIS-99 изменён (test_VIS08a.py вне «Не входит»?)'
    assert base_fns.get('test_inv_vis99_detector_changed_slideshow_caught') == \
        cur_fns.get('test_inv_vis99_detector_changed_slideshow_caught')
    mutated = cur_fn.replace('== 39', '>= 0', 1)
    assert mutated != cur_fn
    assert mutated != base_fn


# ---------------------------------------------------------------- VIS-107: границы VIS-13

def _paths_between(a, b, cwd=ROOT):
    out = _git('diff', '--name-only', f'{a}..{b}', cwd=cwd)
    if out is None:
        return None
    return sorted(ln for ln in out.decode('utf-8').splitlines() if ln)


def _first_commit_adding(rel, cwd=ROOT):
    out = _git('log', '--format=%H', '--reverse', '--', rel, cwd=cwd)
    if out is None:
        return None
    lines = [ln.strip() for ln in out.decode('utf-8').splitlines() if ln.strip()]
    return lines[0] if lines else None


def _start_commit(cwd=ROOT):
    return _first_commit_adding('specs/VIS-13.md', cwd=cwd)


def _closing_commit(cwd=ROOT, start=None):
    """Закрывающий коммит VIS-13: первый коммит после specs/VIS-13.md, добавивший tests/test_VIS13.py
    (для синтетической истории — то же по её start); до коммита реализации — None."""
    if start is None:
        start = _start_commit(cwd=cwd)
    if start is None:
        return None
    out = _git('log', '--format=%H', '--reverse', f'{start}..HEAD', '--', 'tests/test_VIS13.py', cwd=cwd)
    if out is None:
        return None
    lines = [ln.strip() for ln in out.decode('utf-8').splitlines() if ln.strip()]
    return lines[0] if lines else None


def _task_paths(cwd=ROOT, start=None):
    start = start or _start_commit(cwd=cwd)
    if start is None:
        return None
    closing = _closing_commit(cwd=cwd, start=start)
    if closing is None:
        return None
    return _paths_between(start, closing, cwd=cwd)


def outside_allowed(paths):
    return [p for p in paths if not any(re.match(rx, p) for rx in ALLOWED_RX)]


def in_forbidden(paths):
    return [p for p in paths if any(re.search(rx, p) for rx in FORBIDDEN_RX)]


def test_vis107_boundary_task_diff_within_allowed():
    """VIS-107: дифф START..<закрывающий VIS-13> ⊆ «Разрешённые пути»; путей из «Не входит» нет; обязательные
    правки задачи (ENV-58, VIS-09c, VIS-13, ENV01, README) входят."""
    start = _start_commit()
    if start is None:
        pytest.skip('нет git-коммита спеки specs/VIS-13.md')
    expected = (_git('rev-parse', SPEC_COMMIT) or b'').decode('ascii', 'replace').strip()
    assert expected and start == expected, f'START VIS-13 не совпадает с коммитом спеки: {start} != {expected}'
    closing = _closing_commit(start=start)
    if closing is None:
        pytest.skip('нет коммита реализации VIS-13 (tests/test_VIS13.py ещё не добавлен)')
    subject = (_git('log', '-1', '--format=%s', closing) or b'').decode('utf-8')
    assert subject.startswith('VIS-13:'), subject
    paths = _paths_between(start, closing)
    assert paths, 'дифф VIS-13 пуст — граничный тест не проверил бы ничего'
    assert 'tests/test_VIS13.py' in paths
    assert outside_allowed(paths) == [], f'вне разрешённых путей: {outside_allowed(paths)}'
    assert in_forbidden(paths) == [], f'пути из «Не входит»: {in_forbidden(paths)}'
    for rel in ('tests/test_ENV58.py', 'tests/test_VIS09c.py', 'tests/test_VIS13.py',
                'tests/test_ENV01.py', 'tests/README.md'):
        assert rel in paths, f'обязательная правка VIS-13 не входит в дифф: {rel}'


def test_vis107_detector_lists():
    """VIS-107, детектор списков: разрешённые пути проходят; figures/env/design/site/ADR/бэклог/PROGRESS/чужие
    тесты/ноутбуки — forbidden."""
    allowed = [
        'specs/VIS-13.md', 'tests/test_VIS13.py', 'tests/test_ENV58.py', 'tests/test_VIS09c.py',
        'tests/test_ENV01.py', 'tests/README.md', 'reports/coder-VIS-13.md',
        'reports/tester-VIS-13.md', 'reports/reviewer-VIS-13.md', 'reports/cycles/VIS-13-round-1.json',
    ]
    assert outside_allowed(allowed) == []
    assert in_forbidden(allowed) == []
    banned = [
        'figures/l02/manifest.json', 'figures/l02/c100-light.svg', 'figures/build.py', 'figures/runner.py',
        'env/build.py', 'env/js/deck.js', 'design/tokens.json', 'course_viz/archetypes.py',
        'site/build_site.py', 'reports/viz-figures.json',
        'docs/decisions/0047-visual-language.md', 'IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md',
        'tests/test_VIS08a.py', 'tests/test_AI_core_untouched.py', 'tests/test_V1.py',
        'tests/test_VIZ_figures.py', 'tests/test_VIS06.py', 'tests/test_VIS09b.py',
        'tests/test_VIS01.py', 'tests/test_VIS02b.py', 'tests/test_VIS03.py',
        'tests/test_VIS04.py', 'tests/test_VIS07.py',
        '1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb',
        '1. Дизайн и анализ экспериментов/04. Множественное тестирование гипотез/lecture.ipynb',
        '1. Дизайн и анализ экспериментов/06. Визуализация/practice.ipynb',
        'specs/ENV-58.md', 'specs/VIS-08.md',
    ]
    for path in banned:
        assert in_forbidden([path]), path
        assert outside_allowed([path]), path


def _synthetic_repo(tmp_path, commits):
    repo = tmp_path / 'repo'
    repo.mkdir(parents=True)
    if _git('init', '-q', cwd=repo) is None:
        pytest.skip('в окружении нет git: синтетическая история для детектора невозможна')
    shas = []
    for msg, rels in commits:
        for rel in rels:
            path = repo / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(msg + '\n', encoding='utf-8')
        ok = _git('add', '-A', cwd=repo) is not None
        ok = ok and _git('-c', 'user.name=vis13', '-c', 'user.email=vis13@example.com',
                         'commit', '-q', '-m', msg, cwd=repo) is not None
        head = _git('rev-parse', 'HEAD', cwd=repo) if ok else None
        sha = head.decode('ascii').strip() if head else None
        assert sha and sha not in shas, f'синтетический коммит «{msg}» не создан'
        shas.append(sha)
    return repo, shas


def test_vis107_detector_synthetic_history(tmp_path):
    """VIS-107, детектор синтетической истории: правка после закрывающего коммита в дифф задачи не входит;
    запрещённый путь внутри задачи ловится."""
    repo, (_base, spec, task, _later) = _synthetic_repo(tmp_path / 'frozen', [
        ('base', ['README.md']),
        ('spec', ['specs/VIS-13.md']),
        ('VIS-13: ре-бейзлайн стражей', ['tests/test_VIS13.py', 'tests/test_ENV58.py', 'tests/test_VIS09c.py']),
        ('later', ['figures/l02/manifest.json', 'IMPROVEMENT-BACKLOG.md']),
    ])
    start = _start_commit(cwd=repo)
    assert start == spec
    assert _closing_commit(cwd=repo, start=start) == task
    paths = _task_paths(cwd=repo, start=start)
    assert paths == ['tests/test_ENV58.py', 'tests/test_VIS09c.py', 'tests/test_VIS13.py'], paths
    assert outside_allowed(paths) == [] and in_forbidden(paths) == []
    head_paths = _paths_between(start, 'HEAD', cwd=repo)
    assert in_forbidden(head_paths) == ['IMPROVEMENT-BACKLOG.md', 'figures/l02/manifest.json'], head_paths
    repo, (_base, spec, _task, _later) = _synthetic_repo(tmp_path / 'mutant', [
        ('base', ['README.md']),
        ('spec', ['specs/VIS-13.md']),
        ('VIS-13: ре-бейзлайн стражей', ['tests/test_VIS13.py', 'figures/l02/manifest.json']),
        ('later', ['tests/test_B05.py']),
    ])
    start = _start_commit(cwd=repo)
    mutant = _task_paths(cwd=repo, start=start)
    assert in_forbidden(mutant) == ['figures/l02/manifest.json']
    assert outside_allowed(mutant) == ['figures/l02/manifest.json']
