"""VIS-07 — объясняющие ячейки лекций 06/07/09 (specs/VIS-07.md): новые ячейки на course_viz, перевыгонка трёх
занятий, слой PINNED_EDITS_VIS07, ре-бейзлайн пилотной базы и превью.

Инварианты:
  VIS-19  структурный + детектор       новые ячейки 06/07/09 с устойчивыми id l0N-*; существующие ячейки (source,
                                       outputs, cell_type, metadata, id) байт-в-байт равны базе 027243d (VIS-04).
  VIS-20  контентный (fast) + детектор числа в markdown «Что показывает вывод» == выводу названной code-ячейки по
                                       значению (numcheck/Q11, допуск по последнему знаку); источник — run-outputs.json
                                       (и/или сохранённые выводы ячейки); подмена числа — красная.
  VIS-21  структурный + исполняемость  interact-кадры в бюджетах: --verify --lesson 6/7/9 (без docker — skip);
                                       новых overrides в interact.json нет; статус/сетка новых interact[] — ok/static, <= grid.
  VIS-64  структурный + детектор       граница инструмента: дифф задачи не трогает TOOL_FILES, figures/build.py,
                                       restyle_gif/fix_dark_svg/build_preview, course_viz); tool_sha256 24 манифестов =
                                       _env_hashes(занятие)[2].
  VIS-65  структурный + исполняемость  свежесть 3 пилотных манифестов: tool/notebook/requirements sha256 = источникам,
                                       notebook_sha256 = sha256 ноутбука, cache_key сходится; --verify OK (без docker — skip).
  VIS-66  контентный (fast) + детекторы ядро 06/07: критерий 1 test_AI_core_untouched зелёный, слой PINNED_EDITS_VIS07
                                       регистрирует ровно новые ячейки 06/07 (якорь, sha256, exec), «## Источники»
                                       последняя и на якоре ENV-67.
  VIS-67  структурный (fast, JSON+HTML) отчёт/базы/превью согласованы: fingerprint == пересчёту, viz-figures-baseline.json
                                       байт-равен базе, пилотная база == отчёту и нарушения не выросли, preview.html
                                       содержит пары всех фигур пилота; детекторы подмен.
  VIS-68  структурный + детекторы      границы диффа START..<закрывающий VIS-07> ⊆ «Разрешённые пути», путей из
                                       «Не входит» нет; детекторы списков и синтетической истории.
"""
import copy
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from exec_helpers import ROOT

import numcheck  # noqa: E402  (Q11: сверка чисел по значению)

COURSE = ROOT / '1. Дизайн и анализ экспериментов'
FIG = ROOT / 'figures'
TESTS = ROOT / 'tests'
REPORT_PATH = ROOT / 'reports' / 'viz-figures.json'
PILOT_BASELINE_PATH = TESTS / 'fixtures' / 'viz-figures-pilot-baseline.json'
VIZ_BASELINE_PATH = TESTS / 'fixtures' / 'viz-figures-baseline.json'
PREVIEW_HTML = FIG / 'viz' / 'preview.html'

PILOT_KEYS = ('06', '07', '09')
PILOT_SLUGS = ('l06', 'l07', 'l09')
SLUG = {'06': 'l06', '07': 'l07', '09': 'l09'}
BASE = '027243d'          # закрывающий коммит VIS-04 (specs/VIS-07.md, §Статус)
BASE_AI04 = 'd74dd70'     # база test_AI_core_untouched (content-accepted)
MANIFEST_SLUGS = 24

NEW_CELLS = {
    '06': ['l06-design-plane-intro', 'l06-design-plane', 'l06-design-plane-result', 'l06-roi', 'l06-roi-result'],
    '07': ['l07-s-cloud-intro', 'l07-s-cloud', 'l07-s-cloud-result'],
    '09': ['l09-boundary-intro', 'l09-boundary', 'l09-boundary-result'],
}
RESULT_MD = {
    '06': {'l06-design-plane-result': 'l06-design-plane', 'l06-roi-result': 'l06-roi'},
    '07': {'l07-s-cloud-result': 'l07-s-cloud'},
    '09': {'l09-boundary-result': 'l09-boundary'},
}
# VIS-20: явный список производных Q11 (все числа наших markdown напечатаны в том же масштабе — "id").
VIS20_DERIVATIONS = ('id',)

TOOL_FILES = [
    'figures/runner.py', 'figures/restyle.py', 'figures/palette.py', 'figures/rc/matplotlibrc',
    'figures/style/dark.mplstyle', 'figures/heavy.json', 'figures/interact.json', 'figures/timeouts.json',
    'tests/exec_helpers.py',
]
TOOL_FORBIDDEN_RX = [
    r'^figures/(runner|restyle|palette|build|restyle_gif|fix_dark_svg)\.py$',
    r'^figures/rc/', r'^figures/style/',
    r'^figures/(heavy|interact|timeouts)\.json$',
    r'^figures/viz/build_preview\.py$',
    r'^course_viz/',
]


# ---------------------------------------------------------------- общие помощники

def _git(*args, cwd=ROOT):
    try:
        r = subprocess.run(['git', '-c', 'core.quotepath=off', *args], cwd=cwd, capture_output=True)
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


def _show(rev, rel):
    out = _git('show', f'{rev}:{rel}')
    return out


def _load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def _sha256_path(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 16), b''):
            h.update(chunk)
    return h.hexdigest()


def _cell_id(cell):
    return (cell.get('metadata') or {}).get('id') or cell.get('id')


def _src(cell):
    s = cell.get('source', '')
    return ''.join(s) if isinstance(s, list) else (s or '')


def _nb_path(key):
    return next(COURSE.glob(key + '*/lecture.ipynb'))


def _load_nb(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def _load_build():
    spec = importlib.util.spec_from_file_location('figures_build_vis07', str(FIG / 'build.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_test_module(name):
    spec = importlib.util.spec_from_file_location(name, str(TESTS / f'{name}.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------- VIS-19: новые ячейки и база

def vis19_problems(cur_nb, base_nb, key):
    """VIS-19: новые ячейки — ровно перечисленный список с устойчивыми id; существующие ячейки (все JSON-ключи,
    включая outputs и metadata) равны базе 027243d; порядок существующих сохранён."""
    problems = []
    base_ids = [_cell_id(c) for c in base_nb['cells']]
    cur_ids = [_cell_id(c) for c in cur_nb['cells']]
    new_ids = [cid for cid in cur_ids if cid not in base_ids]
    if new_ids != NEW_CELLS[key]:
        problems.append(f'{key}: новые ячейки {new_ids} != {NEW_CELLS[key]}')
    rest = [c for c in cur_nb['cells'] if _cell_id(c) in base_ids]
    if [ _cell_id(c) for c in rest] != base_ids:
        problems.append(f'{key}: состав/порядок существующих ячеек изменён')
    else:
        for b, c in zip(base_nb['cells'], rest):
            if b != c:
                diff = sorted(k for k in set(b) | set(c) if b.get(k) != c.get(k))
                problems.append(f'{key}: существующая ячейка {_cell_id(b)} изменена ({diff})')
    for c in cur_nb['cells']:
        cid = _cell_id(c)
        if cid in NEW_CELLS[key]:
            if not str(cid).startswith(f'l{key}-'):
                problems.append(f'{key}: id новой ячейки {cid!r} без префикса l{key}-')
            if c.get('metadata', {}).get('id') != cid:
                problems.append(f'{key}: metadata.id новой ячейки {cid!r} не совпадает с id')
            if key == '06' and c.get('id') != cid:
                problems.append(f'{key}: top-level id новой ячейки {cid!r} не совпадает с metadata.id')
    return problems


def test_inv_vis19_new_cells_stable_and_existing_equal_base():
    """VIS-19: в 06/07/09 добавлены только перечисленные новые ячейки; существующие равны базе 027243d."""
    for key in PILOT_KEYS:
        rel = _nb_path(key).relative_to(ROOT).as_posix()
        base_bytes = _show(BASE, rel)
        assert base_bytes is not None, f'нет базы {BASE}:{rel}'
        base_nb = json.loads(base_bytes.decode('utf-8'))
        cur_nb = _load_nb(ROOT / rel)
        problems = vis19_problems(cur_nb, base_nb, key)
        assert problems == [], problems


def test_inv_vis19_detector_existing_cell_or_new_id_mutation_caught():
    """VIS-19, детектор: правка существующей ячейки (source/outputs/metadata), лишняя/пропавшая/переименованная
    новая ячейка — красные."""
    for key in PILOT_KEYS:
        rel = _nb_path(key).relative_to(ROOT).as_posix()
        base_nb = json.loads(_show(BASE, rel).decode('utf-8'))
        cur_nb = _load_nb(ROOT / rel)
        assert vis19_problems(cur_nb, base_nb, key) == []
        base_ids = {_cell_id(c) for c in base_nb['cells']}
        existing = next(c for c in cur_nb['cells'] if _cell_id(c) in base_ids and c.get('cell_type') == 'code')
        bad = copy.deepcopy(cur_nb)
        _pinned = next(c for c in bad['cells'] if _cell_id(c) == _cell_id(existing))
        _pinned['source'] = list(_pinned['source']) + ['# правка']
        assert vis19_problems(bad, base_nb, key), key
        bad = copy.deepcopy(cur_nb)
        _pinned = next(c for c in bad['cells'] if _cell_id(c) == _cell_id(existing))
        _pinned['outputs'] = [{'output_type': 'stream', 'name': 'stdout', 'text': ['x']}]
        assert vis19_problems(bad, base_nb, key), key
        bad = copy.deepcopy(cur_nb)
        new_cell = next(c for c in bad['cells'] if _cell_id(c) == NEW_CELLS[key][0])
        new_cell['metadata']['id'] = 'l0x-переименовано'
        assert vis19_problems(bad, base_nb, key), key
        bad = copy.deepcopy(cur_nb)
        bad['cells'].append({'cell_type': 'markdown', 'metadata': {'id': 'l06-лишняя'}, 'source': ['x']})
        assert vis19_problems(bad, base_nb, key), key
        bad = copy.deepcopy(cur_nb)
        bad['cells'] = [c for c in bad['cells'] if _cell_id(c) != NEW_CELLS[key][-1]]
        assert vis19_problems(bad, base_nb, key), key


# ---------------------------------------------------------------- VIS-20: числа markdown == вывод

def _code_cell_outputs(slug, code_id):
    """Выводы code-ячейки для numcheck: run-outputs.json (прогон фигур) или сохранённые выводы ноутбука."""
    ro_path = FIG / slug / 'run-outputs.json'
    if ro_path.is_file():
        ro = _load_json(ro_path)
        cell = next((c for c in ro if c.get('cell_id') == code_id), None)
        if cell is not None:
            return {'cell_type': 'code', 'outputs': cell.get('outputs') or []}
    nb = _load_nb(_nb_path(slug[1:]))
    cell = next((c for c in nb['cells'] if _cell_id(c) == code_id), None)
    assert cell is not None, f'{slug}: нет code-ячейки {code_id}'
    return {'cell_type': 'code', 'outputs': cell.get('outputs') or []}


def vis20_problems(md_text, code_cell):
    """VIS-20: числа markdown, не подтверждённые по значению выводом названной code-ячейки (Q11/numcheck)."""
    tokens = [m.group(0) for m in numcheck.NUM_RE.finditer(md_text)]
    return numcheck.unconfirmed(tokens, [code_cell], VIS20_DERIVATIONS)


def vis20_tokens(md_text):
    return [m.group(0) for m in numcheck.NUM_RE.finditer(md_text)]


def test_inv_vis20_markdown_numbers_confirmed_by_code_output():
    """VIS-20: каждое число в новых markdown «Что показывает вывод» подтверждено выводом названной code-ячейки."""
    for key in PILOT_KEYS:
        nb = _load_nb(_nb_path(key))
        by_id = {_cell_id(c): c for c in nb['cells']}
        for md_id, code_id in RESULT_MD[key].items():
            md_text = _src(by_id[md_id])
            assert 'Что показывает вывод' in md_text, md_id
            assert vis20_tokens(md_text), md_id
            problems = vis20_problems(md_text, _code_cell_outputs(SLUG[key], code_id))
            assert problems == [], f'{key}/{md_id} -> {code_id}: {problems}'


def test_inv_vis20_detector_substituted_number_caught():
    """VIS-20, детектор: подмена числа в markdown «Что показывает вывод» на число вне вывода — красная."""
    for key in PILOT_KEYS:
        nb = _load_nb(_nb_path(key))
        by_id = {_cell_id(c): c for c in nb['cells']}
        for md_id, code_id in RESULT_MD[key].items():
            md_text = _src(by_id[md_id])
            code_cell = _code_cell_outputs(SLUG[key], code_id)
            assert vis20_problems(md_text, code_cell) == []
            mutated = re.sub(numcheck.NUM_RE, '999', md_text, count=1)
            assert mutated != md_text
            assert vis20_problems(mutated, code_cell), (key, md_id)


# ---------------------------------------------------------------- VIS-21: interact-кадры и бюджеты

def interact_problems(manifests, grid):
    """VIS-21: новые interact[] (l07-s-cloud, l09-boundary) имеют статус ok/static закрытого множества и сетку ≤ grid."""
    problems = []
    statuses = {'ok', 'static'}
    for slug, cell in (('l07', 'l07-s-cloud'), ('l09', 'l09-boundary')):
        manifest = manifests.get(slug)
        if manifest is None:
            problems.append(f'{slug}: нет манифеста')
            continue
        entries = [e for e in (manifest.get('interact') or []) if e.get('cell') == cell]
        if len(entries) != 1:
            problems.append(f'{slug}/{cell}: записей interact {len(entries)} (ожидалась 1)')
            continue
        e = entries[0]
        if e.get('status') not in statuses:
            problems.append(f'{slug}/{cell}: статус {e.get("status")!r} вне {sorted(statuses)}')
        if e.get('status') == 'ok':
            grid_values = e.get('grid') or []
            if len(grid_values) > grid:
                problems.append(f'{slug}/{cell}: сетка {len(grid_values)} > grid {grid}')
            frames = e.get('frames') or []
            if len(frames) != len(grid_values):
                problems.append(f'{slug}/{cell}: кадров {len(frames)} != сетке {len(grid_values)}')
    return problems


def override_problems(cfg_text, base_text):
    """VIS-21: `figures/interact.json` не изменён против базы (новых overrides нет); сравнение по JSON-структуре."""
    problems = []
    cfg = json.loads(cfg_text)
    if cfg != json.loads(base_text):
        problems.append('figures/interact.json изменён относительно базы (новые overrides запрещены)')
    if cfg.get('overrides'):
        problems.append(f'figures/interact.json: overrides не пуст: {cfg.get("overrides")!r}')
    return problems


def test_inv_vis21_interact_budgets_and_no_overrides():
    """VIS-21: interact.json не тронут (overrides пуст), новые interact[] в закрытом множестве статусов и сетке ≤ grid."""
    cfg_path = FIG / 'interact.json'
    base_text = _show(BASE, 'figures/interact.json')
    assert base_text is not None
    assert override_problems(cfg_path.read_text(encoding='utf-8'), base_text.decode('utf-8')) == []
    cfg = _load_json(cfg_path)
    grid = int(cfg.get('grid', 20))
    manifests = {slug: _load_json(FIG / slug / 'manifest.json') for slug in ('l06', 'l07', 'l09')}
    assert interact_problems(manifests, grid) == []


def test_inv_vis21_detector_bad_status_or_override_caught():
    """VIS-21, детектор: статус вне закрытого множества, сетка больше grid, лишний override — красные."""
    cfg = _load_json(FIG / 'interact.json')
    grid = int(cfg.get('grid', 20))
    manifests = {slug: _load_json(FIG / slug / 'manifest.json') for slug in ('l07', 'l09')}
    assert interact_problems(manifests, grid) == []
    bad = copy.deepcopy(manifests)
    entry = next(e for e in bad['l07']['interact'] if e['cell'] == 'l07-s-cloud')
    entry['status'] = 'weird'
    assert interact_problems(bad, grid)
    bad = copy.deepcopy(manifests)
    entry = next(e for e in bad['l09']['interact'] if e['cell'] == 'l09-boundary')
    entry['grid'] = list(entry['grid']) + [{'index': len(entry['grid']), 'value': 'x'}]
    assert interact_problems(bad, grid)
    base_text = _show(BASE, 'figures/interact.json').decode('utf-8')
    cfg_base = json.loads(base_text)
    cfg_bad = copy.deepcopy(cfg_base)
    cfg_bad['overrides'] = [{'lesson': 'l07', 'cell': 'l07-s-cloud', 'grid': 5}]
    assert override_problems(json.dumps(cfg_bad), base_text)


@pytest.mark.parametrize('key', PILOT_KEYS)
def test_inv_vis21_verify_interact_budgets(key):
    """VIS-21 (исполняемость): `figures/build.py --verify --lesson 6/7/9` OK (нужен docker; без docker — skip)."""
    if not shutil.which('docker'):
        pytest.skip('build.py --verify сверяет id docker-образа (нужен docker)')
    r = subprocess.run([sys.executable, str(FIG / 'build.py'), '--lesson', key, '--verify'],
                       cwd=str(ROOT), capture_output=True, timeout=300)
    out = (r.stdout + r.stderr).decode('utf-8', errors='replace')
    assert r.returncode == 0, f'{key}: {out}'


# ---------------------------------------------------------------- границы задачи (VIS-64/VIS-68)

def _first_commit_adding(rel, after, cwd=ROOT):
    out = _git('log', '--format=%H', '--reverse', f'{after}..HEAD', '--', rel, cwd=cwd)
    if out is None:
        return None
    lines = [ln.strip() for ln in out.decode('utf-8').splitlines() if ln.strip()]
    return lines[0] if lines else None


def _start_commit(cwd=ROOT, after=BASE):
    return _first_commit_adding('specs/VIS-07.md', after, cwd=cwd)


def _closing_commit(cwd=ROOT, start=None):
    """Первый коммит после START, добавивший tests/test_VIS07.py; до коммита — None."""
    start = start or _start_commit(cwd=cwd)
    if start is None:
        return None
    out = _git('log', '--format=%H', '--reverse', f'{start}..HEAD', '--', 'tests/test_VIS07.py', cwd=cwd)
    if out is None:
        return None
    lines = [ln.strip() for ln in out.decode('utf-8').splitlines() if ln.strip()]
    return lines[0] if lines else None


def _paths(base, end=None, cwd=ROOT):
    if end is not None:
        out = _git('diff', '--name-only', base, end, cwd=cwd)
        if out is None:
            return None
        return [ln for ln in out.decode('utf-8').splitlines() if ln]
    diff = _git('diff', '--name-only', base, cwd=cwd)
    untracked = _git('ls-files', '--others', '--exclude-standard', cwd=cwd)
    if diff is None or untracked is None:
        return None
    return sorted({ln for ln in diff.decode('utf-8').splitlines()
                   + untracked.decode('utf-8').splitlines() if ln})


def _task_paths(cwd=ROOT, start=None):
    start = start or _start_commit(cwd=cwd)
    if start is None:
        return None
    end = _closing_commit(cwd=cwd, start=start)
    return _paths(start, end, cwd=cwd) if end else _paths(start, cwd=cwd)


ALLOWED_RX = [
    r'^specs/VIS-07\.md$',
    r'^tests/test_VIS07\.py$',
    r'^tests/test_AI_core_untouched\.py$',
    r'^tests/test_VIS06\.py$',
    r'^tests/test_ENV01\.py$',
    r'^tests/README\.md$',
    r'^1\. Дизайн и анализ экспериментов/(06|07|09)[^/]*/lecture\.ipynb$',
    r'^figures/(l06|l07|l09)/',
    r'^figures/viz/preview\.html$',
    r'^reports/viz-figures\.json$',
    r'^tests/fixtures/viz-figures-pilot-baseline\.json$',
    r'^reports/(coder|tester|reviewer)-VIS-07\.md$',
    r'^reports/cycles/VIS-07-.*\.json$',
]
FORBIDDEN_RX = [
    r'^figures/(runner|restyle|restyle_gif|fix_dark_svg|build|palette)\.py$',
    r'^figures/rc/', r'^figures/style/', r'^figures/fonts/',
    r'^figures/(heavy|interact|timeouts)\.json$',
    r'^figures/viz/(?!preview\.html$)',
    r'^course_viz/',
    r'^tests/exec_helpers\.py$',
    r'^tests/test_VIZ_figures\.py$', r'^tests/viz-figures-config\.json$',
    r'^tests/fixtures/viz-figures-baseline\.json$',
    r'^tests/test_VIS01\.py$', r'^tests/test_VIS02b\.py$', r'^tests/test_VIS03\.py$',
    r'^env/', r'^design/', r'^site/', r'^docs/decisions/',
    r'^IMPROVEMENT-BACKLOG\.md$', r'^docs/PROGRESS\.md$', r'^README\.md$',
    r'^1\. Дизайн и анализ экспериментов/(?!(?:06|07|09)[^/]*/lecture\.ipynb$)[^/]+/(?:lecture|practice)\.ipynb$',
]


def outside_allowed(paths):
    return [p for p in paths if not any(re.match(rx, p) for rx in ALLOWED_RX)]


def in_forbidden(paths):
    return [p for p in paths if any(re.search(rx, p) for rx in FORBIDDEN_RX)]


def tool_sha_problems(manifests, build):
    """VIS-64: tool_sha256 каждого манифеста = _env_hashes(занятие)[2]."""
    problems = []
    for path, manifest in manifests:
        lesson = build._find_lesson(manifest['slug'])
        tool_sha = build._env_hashes(lesson)[2]
        if manifest.get('tool_sha256') != tool_sha:
            problems.append(f'{path.parent.name}: tool_sha256 != _env_hashes(занятие)[2]')
    return problems


def _manifests():
    paths = sorted(p for p in FIG.glob('*/manifest.json') if re.fullmatch(r'(l\d{2}|p\d)', p.parent.name))
    return [(p, _load_json(p)) for p in paths]


def test_inv_vis64_tool_boundary_and_tool_sha():
    """VIS-64: дифф задачи не трогает TOOL_FILES/build.py/restyle_gif/fix_dark_svg/build_preview/course_viz;
    tool_sha256 всех 24 манифестов = _env_hashes(занятие)[2]."""
    build = _load_build()
    task = _task_paths()
    if task is None:
        pytest.skip('нет git-объектов для диффа VIS-07')
    assert task, 'дифф VIS-07 пуст — граничный тест не проверил бы ничего'
    hits = [p for p in task if any(re.search(rx, p) for rx in TOOL_FORBIDDEN_RX)]
    assert hits == [], f'затронут инструмент: {hits}'
    manifests = _manifests()
    assert len(manifests) == MANIFEST_SLUGS, [p.as_posix() for p, _ in manifests]
    assert tool_sha_problems(manifests, build) == []


def test_inv_vis64_detector_tool_paths_and_bad_tool_sha_caught():
    """VIS-64, детектор: путь TOOL_FILES/build.py/course_viz — forbidden; подменённый tool_sha256 — проблема."""
    for path in ('figures/runner.py', 'figures/interact.json', 'figures/build.py', 'figures/restyle_gif.py',
                 'figures/fix_dark_svg.py', 'figures/viz/build_preview.py', 'course_viz/archetypes.py'):
        assert in_forbidden([path]), path
        assert outside_allowed([path]), path
    build = _load_build()
    manifests = _manifests()
    assert tool_sha_problems(manifests, build) == []
    bad = [(path, dict(m, tool_sha256='0' * 64)) for path, m in manifests]
    problems = tool_sha_problems(bad, build)
    assert len(problems) == len(manifests)


# ---------------------------------------------------------------- VIS-65: свежесть пилотных манифестов

def manifest_freshness_problems(slug, manifest, build, req_path):
    """VIS-65: свежесть одного пилотного манифеста (пустой список = норма)."""
    problems = []
    lesson = build._find_lesson(slug)
    nb_sha, req_sha, tool_sha = build._env_hashes(lesson)
    nb_path = build._nb_path(lesson)
    if manifest.get('slug') != slug:
        problems.append(f'{slug}: slug в манифесте {manifest.get("slug")!r}')
    if manifest.get('tool_sha256') != tool_sha:
        problems.append(f'{slug}: tool_sha256 != _env_hashes(занятие)[2]')
    if manifest.get('notebook_sha256') != nb_sha:
        problems.append(f'{slug}: notebook_sha256 != _env_hashes(занятие)[0]')
    if manifest.get('notebook_sha256') != _sha256_path(nb_path):
        problems.append(f'{slug}: notebook_sha256 != sha256(ноутбука) (ENV-1)')
    if manifest.get('requirements_sha256') != req_sha:
        problems.append(f'{slug}: requirements_sha256 != sha256(requirements-tests.txt)')
    if manifest.get('requirements_sha256') != _sha256_path(req_path):
        problems.append(f'{slug}: requirements_sha256 != sha256(requirements-tests.txt)')
    docker_id = manifest.get('docker_image_id') or ''
    if manifest.get('cache_key') != build._cache_key(nb_sha, req_sha, tool_sha, docker_id):
        problems.append(f'{slug}: cache_key не сходится с хешами манифеста')
    if not build._manifest_ok(FIG / slug / 'manifest.json', manifest.get('cache_key')):
        problems.append(f'{slug}: _manifest_ok — файлы фигур/кадров манифеста не на месте')
    return problems


def test_inv_vis65_pilot_manifests_are_fresh():
    """VIS-65: 3 пилотных манифеста свежие; 24 манифеста, 24 ноутбука, 23 слага — как прежде."""
    build = _load_build()
    req_path = TESTS / 'requirements-tests.txt'
    manifests = _manifests()
    assert len(manifests) == MANIFEST_SLUGS
    notebooks = [p for p in COURSE.iterdir() if p.is_dir()
                 and ((p / 'lecture.ipynb').is_file() or (p / 'practice.ipynb').is_file())]
    assert len(notebooks) == 24, len(notebooks)
    problems = []
    for slug in PILOT_SLUGS:
        path = FIG / slug / 'manifest.json'
        assert path.is_file(), f'нет {path}'
        problems += manifest_freshness_problems(slug, _load_json(path), build, req_path)
    assert problems == [], problems
    report = _load_json(REPORT_PATH)
    assert report['totals']['lessons_with_figures'] == 23
    assert report['totals']['interact_sets'] == sum(len(m.get('interact') or []) for _, m in manifests)
    assert report['totals']['static_figures'] == sum(len(m.get('figures') or []) for _, m in manifests)


def test_inv_vis65_detector_stale_manifest_caught():
    """VIS-65, детектор: подмена tool/notebook/requirements sha256 или cache_key — проблема."""
    build = _load_build()
    req_path = TESTS / 'requirements-tests.txt'
    base = _load_json(FIG / 'l06' / 'manifest.json')
    assert manifest_freshness_problems('l06', base, build, req_path) == []
    for key in ('tool_sha256', 'notebook_sha256', 'requirements_sha256'):
        bad = dict(base, **{key: '0' * 64})
        assert manifest_freshness_problems('l06', bad, build, req_path), key
    assert manifest_freshness_problems('l06', dict(base, cache_key='0' * 64), build, req_path)


@pytest.mark.parametrize('key', PILOT_KEYS)
def test_inv_vis65_verify_manifest_ok(key):
    """VIS-65 (исполняемость): `figures/build.py --verify --lesson 6/7/9` OK (без docker — skip)."""
    if not shutil.which('docker'):
        pytest.skip('build.py --verify сверяет id docker-образа (нужен docker)')
    r = subprocess.run([sys.executable, str(FIG / 'build.py'), '--lesson', key, '--verify'],
                       cwd=str(ROOT), capture_output=True, timeout=300)
    out = (r.stdout + r.stderr).decode('utf-8', errors='replace')
    assert r.returncode == 0, f'{key}: {out}'


# ---------------------------------------------------------------- VIS-66: ядро 06/07 и сторожа

def test_inv_vis66_core_layer_and_sources_anchor():
    """VIS-66: критерий 1 по 06/07 зелёный; PINNED_EDITS_VIS07 регистрирует ровно новые ячейки 06/07; «## Источники»
    последняя и на якоре ENV-67; test_ENV67 для 06/07 зелёный."""
    ai = _load_test_module('test_AI_core_untouched')
    assert ai.VIS07_TASK == 'VIS-07' and ai.VIS07_KEYS == ['06', '07']
    for key in ('06', '07'):
        new = ai._pinned_vis07_new_cells(key)
        assert list(new) == NEW_CELLS[key], (key, list(new))
        nb = _load_nb(_nb_path(key))
        assert ai._pinned_vis07_new_cell_errors(f'{key}: lecture.ipynb', key, nb, new) == []
        ids = [_cell_id(c) for c in nb['cells']]
        assert ids[-1] == f'l{key}-sources'
        assert ai._at_anchor(ids, f'l{key}-sources', 'gen056' if key == '06' else '57f7a9f9f0ed')
    assert ai._pinned_vis07_new_cells('09') == {}
    assert ai._pinned_vis07_layer_errors(ai.BASE, keys=['06', '07']) == []
    assert ai.core_files_errors(ai.BASE, ROOT, keys=['06', '07']) == []
    env67 = _load_test_module('test_ENV67')
    for key in ('06', '07'):
        folder = next(COURSE.glob(key + '*/'))
        assert env67.sources_errors(folder, _load_nb(folder / 'lecture.ipynb'),
                                    (folder / 'README.md').read_text(encoding='utf-8')) == [], key


def test_inv_vis66_detector_shifted_or_deleted_new_cell_caught(tmp_path):
    """VIS-66, детектор: сдвинутая новая ячейка — красная критерию 1 (слой); удалённая — защите записи."""
    ai = _load_test_module('test_AI_core_untouched')
    for key in ('06', '07'):
        nb = _load_nb(_nb_path(key))
        new = ai._pinned_vis07_new_cells(key)
        ids = [_cell_id(c) for c in nb['cells']]
        cid = NEW_CELLS[key][0]
        rec = new[cid]
        bad = copy.deepcopy(nb)
        bad['cells'].insert(ids.index(rec['after']), bad['cells'].pop(ids.index(cid)))
        errs = ai._pinned_vis07_new_cell_errors(f'{key}: lecture.ipynb', key, bad, new)
        assert any(cid in e and 'не после' in e for e in errs), (key, errs)
        # удалённая новая ячейка: критерий 1 её не видит, защита слоя — видит
        folder = next(COURSE.glob(key + '*/'))
        root = tmp_path / f'repo-{key}'
        dest = root / ai._folder(ai.BASE, key)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(folder, dest)
        nb_path = dest / 'lecture.ipynb'
        gone = _load_nb(nb_path)
        gone['cells'] = [c for c in gone['cells'] if _cell_id(c) != cid]
        nb_path.write_text(json.dumps(gone, ensure_ascii=False), encoding='utf-8')
        layer = ai._pinned_vis07_layer_errors(ai.BASE, head=root, keys=[key])
        assert f'запись {cid}: новой ячейки нет на дереве' in layer, (key, layer)


# ---------------------------------------------------------------- VIS-67: отчёт, базы, превью

def vis67_counter_problems(report, pilot_baseline):
    """VIS-67: счётчики пилотной базы == разделам отчёта (все 11 ключей)."""
    problems = []
    for slug in PILOT_SLUGS:
        cur = (report.get('lessons') or {}).get(slug) or {}
        base = (pilot_baseline.get('lessons') or {}).get(slug) or {}
        if not base:
            problems.append(f'{slug}: нет раздела в пилотной базе')
            continue
        for key, value in base.items():
            if cur.get(key) != value:
                problems.append(f'{slug}.{key}: отчёт {cur.get(key)!r} != базе {value!r}')
    return problems


VIOLATION_LIMITS = {
    'l06': {'foreign_color_figures': 2, 'foreign_color_interact': 0, 'aspect_non_d3': 5,
            'aspect_non_d3_interact': 21, 'kegel_violations': 0, 'duplicate_static_interact': 0,
            'missing_paragraph': 0},
    'l07': {'foreign_color_figures': 1, 'foreign_color_interact': 0, 'aspect_non_d3': 4,
            'aspect_non_d3_interact': 21, 'kegel_violations': 0, 'duplicate_static_interact': 0,
            'missing_paragraph': 0},
    'l09': {'foreign_color_figures': 1, 'foreign_color_interact': 0, 'aspect_non_d3': 6,
            'aspect_non_d3_interact': 6, 'kegel_violations': 0, 'duplicate_static_interact': 0,
            'missing_paragraph': 0},
}


def vis67_report_problems(report, pilot_baseline, preview_text, preview_dir, manifests_dict):
    """VIS-67: отчёт пересобран (fingerprint/суммы), пилотная база == отчёту и нарушения ≤ прежних, preview.html
    содержит пары всех фигур пилота."""
    problems = []
    import test_VIZ_figures as viz
    manifests = viz.load_manifests()
    if report.get('fingerprint') != viz.fingerprint_of(manifests):
        problems.append('reports/viz-figures.json: fingerprint != пересчёту по 24 манифестам')
    problems += [f'отчёт: {p}' for p in viz.report_problems(report, manifests)]
    problems += vis67_counter_problems(report, pilot_baseline)
    for slug in PILOT_SLUGS:
        cur = (report.get('lessons') or {}).get(slug) or {}
        for key, limit in VIOLATION_LIMITS[slug].items():
            if cur.get(key, limit + 1) > limit:
                problems.append(f'{slug}.{key}: {cur.get(key)} > предела {limit}')
    pilot = {s: manifests_dict.get(s) for s in PILOT_SLUGS}
    import test_VIS06 as vis06
    problems += [f'превью: {p}' for p in vis06.preview_problems(preview_text, preview_dir, pilot)]
    for slug in PILOT_SLUGS:
        manifest = manifests_dict.get(slug) or {}
        for fig in manifest.get('figures') or []:
            if Path(fig['light']).suffix.lower() == '.svg':
                for side in ('light', 'dark'):
                    if fig[side] not in preview_text:
                        problems.append(f'превью: нет {slug}/{fig[side]}')
    return problems


def test_inv_vis67_report_baselines_preview_consistent():
    """VIS-67: отчёт пересобран, viz-figures-baseline.json байт-равен базе, пилотная база == отчёту, превью — пары
    всех фигур пилота, test_VIS06 логически зелёный."""
    report = _load_json(REPORT_PATH)
    pilot_baseline = _load_json(PILOT_BASELINE_PATH)
    assert _show(BASE, 'tests/fixtures/viz-figures-baseline.json') == VIZ_BASELINE_PATH.read_bytes(), \
        'viz-figures-baseline.json изменён (VIS-16: нарушения не растут, база байт-равна)'
    assert pilot_baseline['pilot_slugs'] == list(PILOT_SLUGS)
    assert len(pilot_baseline['foreign_color_exceptions']) == 4
    manifests_dict = {p.parent.name: _load_json(p) for p in FIG.glob('*/manifest.json')
                      if re.fullmatch(r'(l\d{2}|p\d)', p.parent.name)}
    preview_text = PREVIEW_HTML.read_text(encoding='utf-8')
    problems = vis67_report_problems(report, pilot_baseline, preview_text, PREVIEW_HTML.parent, manifests_dict)
    assert problems == [], problems
    import test_VIS06 as vis06
    assert vis06.pilot_ratchet_problems(report, pilot_baseline) == []
    assert vis06.foreign_color_problems(report, pilot_baseline) == []
    svg_pairs = sum(1 for s in PILOT_SLUGS for f in (manifests_dict[s].get('figures') or [])
                    if Path(f['light']).suffix.lower() == '.svg')
    assert svg_pairs == 19, svg_pairs


def test_inv_vis67_detector_stale_report_baseline_preview_caught():
    """VIS-67, детектор: подмена fingerprint/счётчика отчёта, счётчика базы, пропавшая пара превью — красные."""
    report = _load_json(REPORT_PATH)
    pilot_baseline = _load_json(PILOT_BASELINE_PATH)
    manifests_dict = {p.parent.name: _load_json(p) for p in FIG.glob('*/manifest.json')
                      if re.fullmatch(r'(l\d{2}|p\d)', p.parent.name)}
    preview_text = PREVIEW_HTML.read_text(encoding='utf-8')
    assert vis67_report_problems(report, pilot_baseline, preview_text, PREVIEW_HTML.parent, manifests_dict) == []
    bad = copy.deepcopy(report)
    bad['lessons']['l06']['static_figures'] += 1
    assert vis67_counter_problems(bad, pilot_baseline)
    assert vis67_report_problems(bad, pilot_baseline, preview_text, PREVIEW_HTML.parent, manifests_dict)
    bad = copy.deepcopy(report)
    bad['lessons']['l06']['foreign_color_figures'] = 3
    assert vis67_report_problems(bad, pilot_baseline, preview_text, PREVIEW_HTML.parent, manifests_dict)
    bad = copy.deepcopy(report)
    bad['fingerprint'] = '0' * 64
    assert vis67_report_problems(bad, pilot_baseline, preview_text, PREVIEW_HTML.parent, manifests_dict)
    bad_base = copy.deepcopy(pilot_baseline)
    bad_base['lessons']['l07']['interact_sets'] += 1
    assert vis67_counter_problems(report, bad_base)
    dark = next(f['dark'] for f in manifests_dict['l06']['figures'] if Path(f['dark']).suffix == '.svg')
    broken = '\n'.join(ln for ln in preview_text.splitlines() if f'src="../l06/{dark}"' not in ln)
    assert vis67_report_problems(report, pilot_baseline, broken, PREVIEW_HTML.parent, manifests_dict)


# ---------------------------------------------------------------- VIS-68: границы диффа

def test_inv_vis68_boundary_task_diff_within_allowed():
    """VIS-68: дифф START..<закрывающий VIS-07> ⊆ «Разрешённые пути»; путей из «Не входит» нет."""
    start = _start_commit()
    if start is None:
        pytest.skip('нет коммита спеки VIS-07')
    task = _task_paths(start=start)
    if task is None:
        pytest.skip('нет git-объектов для диффа VIS-07')
    assert task, 'дифф VIS-07 пуст — граничный тест не проверил бы ничего'
    outside = outside_allowed(task)
    assert outside == [], f'вне разрешённых путей: {outside}'
    forbidden = in_forbidden(task)
    assert forbidden == [], f'пути из «Не входит»: {forbidden}'


def test_inv_vis68_detector_lists():
    """VIS-68, детектор списков: разрешённые пути проходят; TOOL_FILES, build.py/course_viz, env/design/site,
    docs/decisions, чужие ноутбуки, baseline/test_VIZ/VIS01-03, backlog/PROGRESS — forbidden."""
    allowed = [
        'specs/VIS-07.md', 'tests/test_VIS07.py', 'tests/test_AI_core_untouched.py', 'tests/test_VIS06.py',
        'tests/test_ENV01.py', 'tests/README.md',
        '1. Дизайн и анализ экспериментов/06. X/lecture.ipynb',
        '1. Дизайн и анализ экспериментов/07. X/lecture.ipynb',
        '1. Дизайн и анализ экспериментов/09. X/lecture.ipynb',
        'figures/l06/manifest.json', 'figures/l07/interact/l07-s-cloud__n__0-light.png',
        'figures/l09/manifest.json', 'figures/viz/preview.html', 'reports/viz-figures.json',
        'tests/fixtures/viz-figures-pilot-baseline.json', 'reports/coder-VIS-07.md',
        'reports/tester-VIS-07.md', 'reports/reviewer-VIS-07.md', 'reports/cycles/VIS-07-round-1.json',
    ]
    assert outside_allowed(allowed) == []
    assert in_forbidden(allowed) == []
    banned = [
        'figures/runner.py', 'figures/restyle.py', 'figures/palette.py', 'figures/rc/matplotlibrc',
        'figures/style/dark.mplstyle', 'figures/heavy.json', 'figures/interact.json',
        'figures/timeouts.json', 'figures/build.py', 'figures/restyle_gif.py', 'figures/fix_dark_svg.py',
        'figures/viz/build_preview.py', 'course_viz/archetypes.py', 'tests/exec_helpers.py',
        'tests/test_VIZ_figures.py', 'tests/viz-figures-config.json',
        'tests/fixtures/viz-figures-baseline.json', 'tests/test_VIS01.py', 'tests/test_VIS02b.py',
        'tests/test_VIS03.py', 'env/css/app.css', 'design/tokens.json', 'site/build_site.py',
        'docs/decisions/0047-visual-language.md', 'IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md',
        '1. Дизайн и анализ экспериментов/03. X/lecture.ipynb',
        '1. Дизайн и анализ экспериментов/12. X/lecture.ipynb',
        '1. Дизайн и анализ экспериментов/15. X/lecture.ipynb',
        '1. Дизайн и анализ экспериментов/П1. X/practice.ipynb',
        '1. Дизайн и анализ экспериментов/П2. X/practice.ipynb',
        'README.md',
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
        ok = ok and _git('-c', 'user.name=vis07', '-c', 'user.email=vis07@example.com',
                         'commit', '-q', '-m', msg, cwd=repo) is not None
        head = _git('rev-parse', 'HEAD', cwd=repo) if ok else None
        sha = head.decode('ascii').strip() if head else None
        assert sha and sha not in shas, f'синтетический коммит «{msg}» не создан'
        shas.append(sha)
    return repo, shas


def test_inv_vis68_detector_synthetic_history(tmp_path):
    """VIS-68, детектор на синтетической истории: правка после закрывающего коммита не входит в дифф задачи;
    запрещённый путь внутри задачи ловится; путь вне списка — outside_allowed; закрывающий коммит заморожен."""
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / 'later', [
        ('base', ['README.md']), ('spec', ['specs/VIS-07.md']),
        ('task', ['tests/test_VIS07.py', 'figures/l06/manifest.json']),
        ('later', ['figures/palette.py'])])
    paths = _paths(start, task, cwd=repo)
    assert paths == ['figures/l06/manifest.json', 'tests/test_VIS07.py'], paths
    assert outside_allowed(paths) == [] and in_forbidden(paths) == []
    assert 'figures/palette.py' in _paths(start, 'HEAD', cwd=repo)
    assert in_forbidden(_paths(start, 'HEAD', cwd=repo)) == ['figures/palette.py']
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / 'mutant', [
        ('base', ['README.md']), ('spec', ['specs/VIS-07.md']),
        ('task', ['tests/test_VIS07.py', 'figures/runner.py']),
        ('later', ['tests/test_B05.py'])])
    mutant = _paths(start, task, cwd=repo)
    assert in_forbidden(mutant) == ['figures/runner.py']
    assert outside_allowed(mutant) == ['figures/runner.py']
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / 'frozen', [
        ('base', ['README.md']), ('spec', ['specs/VIS-07.md']),
        ('task', ['tests/test_VIS07.py', 'tests/README.md']),
        ('later', ['tests/test_VIS07.py', 'figures/palette.py'])])
    assert _start_commit(cwd=repo, after=base) == start
    assert _closing_commit(cwd=repo, start=start) == task
    assert _task_paths(cwd=repo, start=start) == ['tests/README.md', 'tests/test_VIS07.py']
    assert outside_allowed(_task_paths(cwd=repo, start=start)) == []
    assert in_forbidden(_task_paths(cwd=repo, start=start)) == []
