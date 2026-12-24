"""VIS-08a — раскатка дизайн-системы: пакет 01/02/04/05 (specs/VIS-08.md, Т.1–Т.11).

Инварианты:
  VIS-89  структурный + детекторы   пять interact-ячеек (02 c34/c40, 04 c16/c37/c75) переписаны на архетипы
                                    course_viz (two_bells, power_curve, aa_barometer); `interact(` и ось сохранены;
                                    l01 c46 и l05 ×4 байт-в-байт; прочие ячейки пакета — как до VIS-08a.
  VIS-90  контентный (fast) + детектор  числа в markdown-абзацах «что показывает вывод» == выводу названной
                                    code-ячейки (numcheck/Q11); подмена числа — красный.
  VIS-91  контентный + детектор     сняты 4 статичных дубля (02 #41, 04 wpgH-4J28ndK, 04 #35, 04 TUvTnG90daBO);
                                    E2tV7JY0ibGs остаётся (VIS-09c); duplicate_static_interact l02/l04 = 0, корпус 9.
  VIS-92  структурный + контентный  GIF-01 (откат Т.4): 4 ячейки снова ссылаются на `assets/<stem>.gif` с
                                    оригинальным alt/width; PNG-ссылок на месте анимаций нет; gif-пары light/dark
                                    на месте (sha = ENV-46); числа старых alt (0.316/93.5%/0.786; 14/21.4%) — из вывода.
  VIS-93  структурный               base64 пакета вынесены в assets/ (6 файлов), markdown ссылается на файлы;
                                    вес JSON ноутбуков упал на вес вынесенных base64.
  VIS-94  контентный + детектор     foreign_color_figures пакета = 0 (было 36); в изменённых ячейках нет хроматических
                                    hex-литералов; цвета — роли cv.color(role), второй канал (штрих/маркер/подпись).
  VIS-95  структурный + исполняемость  манифесты 01/02/04/05 свежие: notebook_sha256 = sha256 ноутбука, tool_sha256
                                    24 манифестов = _env_hashes; --verify OK (без docker — skip).
  VIS-96  структурный (fast)        reports/viz-figures.json пересобран (fingerprint == пересчёту); базовые фикстуры
                                    не изменены; preview.html содержит пары 01–05 + пилота и равен выводу генератора.
  VIS-97  контентный + детекторы    слой PINNED_EDITS_VIS08A: критерий 1 зелёный; ровно 5 interact-ячеек, 4 удаления,
                                    6+4 assets; существующие ячейки вне списка байт-в-байт; «## Источники» последняя.
  VIS-98  структурный + детекторы   дифф VIS-08a ⊆ разрешённых путей; запрещённых (TOOL_FILES, course_viz, design,
                                    env, site, ADR, другие занятия) нет; списки и синтетическая история.
  VIS-99  структурный               metadata.slideshow во всех 24 ноутбуках байт-равен базе (ccd0c6f).
"""
import ast
import copy
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from exec_helpers import ROOT

import numcheck  # noqa: E402

COURSE = ROOT / '1. Дизайн и анализ экспериментов'
FIG = ROOT / 'figures'
TESTS = ROOT / 'tests'
REPORT_PATH = ROOT / 'reports' / 'viz-figures.json'
PREVIEW_HTML = FIG / 'viz' / 'preview.html'
PRE = 'ccd0c6f'                      # последний коммит до VIS-08a (спека: решение формана по 02)
VIS08A_CLOSING = '9cd68b7'           # закрывающий коммит VIS-08a; учётные коммиты после него (9114b3f) в дифф задачи не входят
TOOL_SHA = __import__('_facts').tool_sha()   # VIS-18: figures/build.py::TOOL_FILES + sha файлов
KEYS = ('01', '02', '04', '05')
SLUGS = {'01': 'l01', '02': 'l02', '04': 'l04', '05': 'l05'}
TOOL_FILES = [
    'figures/runner.py', 'figures/restyle.py', 'figures/palette.py', 'figures/rc/matplotlibrc',
    'figures/style/dark.mplstyle', 'figures/heavy.json', 'figures/interact.json', 'figures/timeouts.json',
    'tests/exec_helpers.py',
]
ALLOWED_RX = [
    r'^specs/VIS-08\.md$',
    r'^tests/test_VIS08a\.py$',
    r'^tests/test_AI_core_untouched\.py$',
    r'^tests/test_ENV01\.py$',
    r'^tests/test_V1\.py$',
    r'^tests/test_VIZ_figures\.py$',
    r'^tests/test_VIS06\.py$',
    r'^tests/test_ENV21\.py$',
    r'^tests/README\.md$',
    r'^1\. Дизайн и анализ экспериментов/(01|02|04|05)[^/]*/lecture\.ipynb$',
    r'^1\. Дизайн и анализ экспериментов/(01|02|04|05)[^/]*/assets/[^/]*\.(?:png|jpe?g|webp)$',
    r'^figures/(l01|l02|l04|l05)/',
    r'^figures/viz/build_preview\.py$',
    r'^figures/viz/preview\.html$',
    r'^reports/viz-figures\.json$',
    r'^reports/(coder|tester|reviewer)-VIS-08a\.md$',
    r'^reports/cycles/VIS-08a-.*\.json$',
]
FORBIDDEN_RX = [
    r'^figures/(runner|restyle|palette|build|restyle_gif|fix_dark_svg)\.py$',
    r'^figures/rc/', r'^figures/style/', r'^figures/(heavy|interact|timeouts)\.json$',
    r'^course_viz/', r'^design/', r'^env/', r'^site/',
    r'^docs/decisions/', r'^specs/(?!VIS-08\.md$)',
    r'^tests/exec_helpers\.py$',
    r'^tests/fixtures/viz-figures-(?:pilot-)?baseline\.json$',
    r'^tests/(test_VIS01|test_VIS02b|test_VIS03|test_VIS04|test_VIS07|test_VIS09b|test_VIS09c|test_ENV67|'
    r'test_ENV09|test_ENV68|test_ENV58|test_ENV29c|test_B13h)\.py$',
    r'^1\. Дизайн и анализ экспериментов/(?!0[1245]\.)[^/]*/(lecture|practice)\.ipynb$',
]

INTERACT_CELLS = {
    # ключ: (занятие, маркер interact-вызова, архетип)
    'l02-two_bells': ('02', 'interact(explore_power', 'two_bells'),
    'l02-power_curve': ('02', 'interact(sample_size_calculator', 'power_curve'),
    'l04-aa_barometer-fwer': ('04', 'interact(fwer_fdr_demo', 'aa_barometer'),
    'l04-aa_barometer-thresholds': ('04', 'interact(plot_thresholds', 'aa_barometer'),
    'l04-power_curve-alloc': ('04', 'interact(allocation_demo', 'power_curve'),
}
INTERACT_FUNCS = {
    'interact(explore_power': 'explore_power',
    'interact(sample_size_calculator': 'sample_size_calculator',
    'interact(fwer_fdr_demo': 'fwer_fdr_demo',
    'interact(plot_thresholds': 'plot_thresholds',
    'interact(allocation_demo': 'allocation_demo',
}
INTERACT_AXES = {
    'interact(explore_power': 'delta',
    'interact(sample_size_calculator': 'base_rate',
    'interact(fwer_fdr_demo': 'alpha',
    'interact(plot_thresholds': 'm',
    'interact(allocation_demo': 'N',
}
UNTOUCHED_INTERACT = {
    '01': [r'^interact\(bootstrap_demo'],
    '05': [r'^interact\(duration_demo', r'^interact\(strat_variance_demo', r'^interact\(bucket_demo',
           r'^interact\(cuped_demo'],
}
# VIS-90: markdown-абзацы «что показывает вывод» / подписи к кадру → code-ячейка-источник (по уникальному маркеру)
RESULT_MD = [
    ('02', 'При конверсии 10% и относительном MDE 5%', 'def sample_size_calculator'),
    ('02', 'Анимация: с ростом выборки', 'def explore_power'),
    ('02', 'Анимация: в A/A-тестах доля ложных прокрасов', 'false_positive_rate = []'),
    ('04', 'Столбики выше пунктира номинала', 'def fwer_fdr_demo'),
    ('04', 'Теперь сравним методы на реалистичном примере', 'def plot_thresholds'),
    ('04', 'Столбики — доля ложных открытий среди отвергнутых', 'def plot_thresholds'),
    ('04', 'Без поправки семейная ошибка FWER 84.2%', 'def fwer_fdr_demo'),
    ('04', 'При m = 50 и 10 реальных эффектах', 'def plot_thresholds'),
    ('04', 'При N = 10000 и k = 4 правило корня', 'def allocation_demo'),
]
BLACK = 'black'


# ---------------------------------------------------------------- общие помощники

def _git(*args, cwd=ROOT):
    try:
        r = subprocess.run(['git', '-c', 'core.quotepath=off', *args], cwd=cwd, capture_output=True)
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


def _show(rev, rel):
    return _git('show', f'{rev}:{rel}')


def _nb_path(key):
    return next(COURSE.glob(key + '*/lecture.ipynb'))


def _nb_rel(key):
    return _nb_path(key).relative_to(ROOT).as_posix()


def _load_nb(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def _pre_nb(key):
    return json.loads(_show(PRE, _nb_rel(key)).decode('utf-8'))


def _sha(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def _sha_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _cid(cell):
    return cell.get('id') or (cell.get('metadata') or {}).get('id')


def _src(cell):
    s = cell.get('source', '')
    return ''.join(s) if isinstance(s, list) else (s or '')


def _code_cells(nb):
    return [c for c in nb['cells'] if c.get('cell_type') == 'code']


def _cell_by_marker(nb, marker):
    hits = [c for c in nb['cells'] if marker in _src(c)]
    assert len(hits) == 1, f'маркер {marker!r}: ячеек {len(hits)}'
    return hits[0]


def _load_ai():
    spec = importlib.util.spec_from_file_location('ai_core_for_vis08a', str(TESTS / 'test_AI_core_untouched.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_build():
    spec = importlib.util.spec_from_file_location('figures_build_vis08a', str(FIG / 'build.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_vis06():
    spec = importlib.util.spec_from_file_location('test_vis06_for_vis08a', str(TESTS / 'test_VIS06.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_vizfig():
    spec = importlib.util.spec_from_file_location('test_vizfig_for_vis08a', str(TESTS / 'test_VIZ_figures.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_v1():
    spec = importlib.util.spec_from_file_location('test_v1_for_vis08a', str(TESTS / 'test_V1.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _func_src(source, name):
    """Исходник функции name из текста модуля (для проверки «страж не изменён»)."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return None
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return ast.get_source_segment(source, node)
    return None


# ---------------------------------------------------------------- VIS-89

def vis89_problems(cur_nb, key):
    """VIS-89: ровно пять interact-ячеек пакета переписаны на архетипы; interact( и ось сохранены; без
    save_pair(save=)/setup('dark'); l01 c46 и l05 ×4 не тронуты; прочие ячейки — как до VIS-08a."""
    problems = []
    for name, (lesson, marker, archetype) in INTERACT_CELLS.items():
        if lesson != key:
            continue
        try:
            cell = _cell_by_marker(cur_nb, marker)
        except AssertionError as e:
            problems.append(f'{key}: {name}: {e}')
            continue
        src = _src(cell)
        if f'cv.archetypes.{archetype}(' not in src:
            problems.append(f'{key}: {name}: нет вызова архетипа {archetype}')
        if 'import course_viz' not in src:
            problems.append(f'{key}: {name}: нет импорта course_viz')
        if src.count('interact(') != 1:
            problems.append(f'{key}: {name}: вызовов interact( {src.count("interact(")} (ожидался 1)')
        if 'save_pair(save=' in src or "setup('dark')" in src or 'setup("dark")' in src:
            problems.append(f'{key}: {name}: запрещённый save_pair(save=)/setup(\'dark\') в ячейке занятия')
        if 'title_takeaway(' in src or 'stamp_assumption(' in src:
            problems.append(f'{key}: {name}: title_takeaway/stamp_assumption вызваны напрямую (должны прийти из архетипа)')
        func = INTERACT_FUNCS[marker]
        if f'def {func}(' not in src:
            problems.append(f'{key}: {name}: расчёт функции {func} не остался в ноутбуке')
        if not any(tok in src for tok in ('stats.', 'np.', 'rng =', 'simulate_pvalues(')):
            problems.append(f'{key}: {name}: в ячейке нет расчёта (библиотека только рисует, VIS-11)')
        axis = INTERACT_AXES[marker]
        if f'{axis}=' not in src:
            problems.append(f'{key}: {name}: ось {axis} не сохранена')
    pre = _pre_nb(key)
    for pattern in UNTOUCHED_INTERACT.get(key, []):
        old = [c for c in pre['cells'] if re.search(pattern, _src(c), re.M)]
        new = [c for c in cur_nb['cells'] if re.search(pattern, _src(c), re.M)]
        if len(old) != 1 or len(new) != 1 or old[0] != new[0]:
            problems.append(f'{key}: неконвертируемая interact-ячейка {pattern} изменена')
    # неконвертируемая l01 c46 — как до VIS-08a; VIS-26 (пакет 1) вставил 12 ячеек перед ней (позиционный id c58) —
    # сверяем по source: содержимое/метаданные должны остаться байт-в-байт (любая правка — красная)
    if key == '01':
        old = pre['cells'][46]
        new = next((c for c in cur_nb['cells'] if _src(c) == _src(old)), None)
        if new is None or new != old:
            problems.append('01: interact-ячейка c46 изменена (мотив вне 12 — байт-в-байт)')
    return problems


def test_inv_vis89_interact_to_archetypes():
    """VIS-89: пять interact-ячеек 02/04 на архетипах course_viz; interact( и ось сохранены; l01 c46 и l05 ×4 байт-в-байт."""
    for key in KEYS:
        assert vis89_problems(_load_nb(_nb_path(key)), key) == [], key


def test_inv_vis89_detector_unconverted_or_touched_cell_caught():
    """VIS-89, детектор: архетип убран, добавлен save_pair/setup('dark'), изменена ось или l01 c46 — красные."""
    nb = _load_nb(_nb_path('02'))
    cell = _cell_by_marker(nb, 'interact(explore_power')
    bad = copy.deepcopy(nb)
    _cell_by_marker(bad, 'interact(explore_power')['source'] = _src(cell).replace('cv.archetypes.two_bells(', 'plt.plot(')
    assert vis89_problems(bad, '02')
    bad = copy.deepcopy(nb)
    _cell_by_marker(bad, 'interact(explore_power')['source'] = _src(cell).replace('interact(explore_power', 'interact(explore_power, save_pair(save="x")')
    assert vis89_problems(bad, '02')
    bad = copy.deepcopy(nb)
    cell2 = _cell_by_marker(nb, 'interact(sample_size_calculator')
    _cell_by_marker(bad, 'interact(sample_size_calculator')['source'] = _src(cell2).replace('base_rate=', 'bad_axis=')
    assert vis89_problems(bad, '02')
    bad = copy.deepcopy(nb)
    _cell_by_marker(bad, 'interact(explore_power')['source'] = _src(cell) + "\ntitle_takeaway('x')\n"
    assert vis89_problems(bad, '02')
    bad = copy.deepcopy(nb)
    _cell_by_marker(bad, 'interact(explore_power')['source'] = _src(cell).replace('def explore_power(', 'def other_name(')
    assert vis89_problems(bad, '02')
    nb01 = _load_nb(_nb_path('01'))
    bad = copy.deepcopy(nb01)
    old_src = _src(_pre_nb('01')['cells'][46])
    k = next(i for i, c in enumerate(bad['cells']) if _src(c) == old_src)
    bad['cells'][k]['source'] = _src(bad['cells'][k]) + '\n# правка\n'
    assert vis89_problems(bad, '01')
    nb05 = _load_nb(_nb_path('05'))
    bad = copy.deepcopy(nb05)
    c = next(c for c in bad['cells'] if 'interact(cuped_demo' in _src(c))
    c['source'] = _src(c) + '\n# правка\n'
    assert vis89_problems(bad, '05')


# ---------------------------------------------------------------- VIS-90

def vis90_problems(md_text, code_cell):
    tokens = [m.group(0) for m in numcheck.NUM_RE.finditer(md_text)]
    return numcheck.unconfirmed(tokens, [code_cell], ('id',))


def _outputs(cell):
    return {'cell_type': 'code', 'outputs': cell.get('outputs') or []}


def _md_number_text(md_cell, marker):
    """Числа markdown-абзаца: для абзаца с анимацией — текст без тега <img> (width="100%" — не утверждение
    о выводе; alt GIF-01 чисел не содержит, числа живут в выводе code-ячейки — проверяет VIS-92)."""
    text = _src(md_cell)
    if marker.startswith(('Анимация:', 'Кадр анимации')):
        return re.sub(r'<img\b[^>]*>', '', text)
    return text


def test_inv_vis90_markdown_numbers_confirmed_by_code_output():
    """VIS-90: каждое число в переписанных markdown-абзацах/подписях подтверждено выводом названной code-ячейки."""
    for key, md_marker, code_marker in RESULT_MD:
        nb = _load_nb(_nb_path(key))
        md = _cell_by_marker(nb, md_marker)
        code = _cell_by_marker(nb, code_marker)
        assert md.get('cell_type') == 'markdown' and code.get('cell_type') == 'code'
        md_text = _md_number_text(md, md_marker)
        assert md_text
        assert vis90_problems(md_text, _outputs(code)) == [], (key, md_marker)


def test_inv_vis90_detector_substituted_number_caught():
    """VIS-90, детектор: подмена числа в абзаце на число вне вывода — красная."""
    nb = _load_nb(_nb_path('02'))
    md = _cell_by_marker(nb, 'При конверсии 10% и относительном MDE 5%')
    code = _cell_by_marker(nb, 'def sample_size_calculator')
    assert vis90_problems(_src(md), _outputs(code)) == []
    mutated = re.sub(r'\d+', '999', _src(md), count=1)
    assert mutated != _src(md)
    assert vis90_problems(mutated, _outputs(code))


def _run_outputs(key):
    """run-outputs.json занятия (в .gitignore; в чистом клоне может отсутствовать) → {cell_index: outputs}."""
    path = FIG / SLUGS[key] / 'run-outputs.json'
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding='utf-8'))
    return {str(e.get('cell_index')): e.get('outputs') or [] for e in data}


def test_inv_vis90_run_outputs_agree_with_notebook_outputs():
    """VIS-90: если run-outputs.json есть — числа тех же абзацев подтверждены и его выводом (а не только
    сохранённым выводом ячейки); отсутствие файла (чистый клон) проверку не отменяет — основной тест выше."""
    seen = 0
    for key, md_marker, code_marker in RESULT_MD:
        runs = _run_outputs(key)
        if runs is None:
            continue
        nb = _load_nb(_nb_path(key))
        md = _cell_by_marker(nb, md_marker)
        code = _cell_by_marker(nb, code_marker)
        idx = str(nb['cells'].index(code))
        assert idx in runs, (key, idx, code_marker)
        assert vis90_problems(_md_number_text(md, md_marker), {'cell_type': 'code', 'outputs': runs[idx]}) == [], \
            (key, md_marker, idx)
        seen += 1
    if seen == 0:
        pytest.skip('run-outputs.json нет (чистый клон) — проверена только сохранёнными выводами')


# ---------------------------------------------------------------- VIS-91

DELETED = {
    '02': ['sample_size_calculator(base_rate=0.10, mde_relative=0.05)'],
    '04': ['def plot_fwer_fdr', 'Показывает отсортированные p-value', 'Показывает разбиение трафика'],
}


def _report():
    return json.loads(REPORT_PATH.read_text(encoding='utf-8'))


def vis91_problems(nbs, manifests, report):
    problems = []
    for key in ('02', '04'):
        text = '\n'.join(_src(c) for c in nbs[key]['cells'])
        for needle in DELETED[key]:
            if needle in text:
                problems.append(f'{key}: снятый статичный дубль на месте ({needle!r})')
        manifest = manifests[SLUGS[key]]
        # позиционный id c35 в l04 переиспользован переписанной interact-ячейкой (бывшая c37) — проверяем id-дубли
        gone = {'02': {'c41'}, '04': {'wpgH-4J28ndK', 'TUvTnG90daBO'}}[key]
        cells = {f['cell'] for f in manifest.get('figures') or []} | {e['cell'] for e in manifest.get('interact') or []}
        if cells & gone:
            problems.append(f'{key}: фигуры снятых ячеек остались в манифесте: {sorted(cells & gone)}')
        lesson = report['lessons'][SLUGS[key]]
        if lesson.get('duplicate_static_interact') != 0:
            problems.append(f'{key}: duplicate_static_interact = {lesson.get("duplicate_static_interact")} (ожидалось 0)')
    if report['violations'].get('duplicate_static_interact') != 9:
        problems.append(f'корпус: duplicate_static_interact = {report["violations"].get("duplicate_static_interact")} (ожидалось 9)')
    return problems


def test_inv_vis91_duplicates_removed_four_and_b2_kept():
    """VIS-91: сняты 4 статичных дубля; фигур нет в манифестах; duplicate_static_interact l02/l04 = 0, корпус 9;
    E2tV7JY0ibGs (02, VIS-09c) остаётся."""
    nbs = {key: _load_nb(_nb_path(key)) for key in ('02', '04')}
    manifests = {SLUGS[k]: json.loads((FIG / SLUGS[k] / 'manifest.json').read_text(encoding='utf-8')) for k in ('02', '04')}
    assert vis91_problems(nbs, manifests, _report()) == []
    nb02 = nbs['02']
    assert any(_cid(c) == 'E2tV7JY0ibGs' for c in nb02['cells'])
    assert any(f['cell'] == 'E2tV7JY0ibGs' for f in manifests['l02']['figures'])
    assert not any('sample_size_calculator(base_rate=0.10, mde_relative=0.05)' in _src(c) for c in nb02['cells'])
    nb04_ids = {_cid(c) for c in nbs['04']['cells']}
    assert not (nb04_ids & {'wpgH-4J28ndK', 'TUvTnG90daBO'}), nb04_ids & {'wpgH-4J28ndK', 'TUvTnG90daBO'}
    report = _report()
    # B2-пары — только diagnostics (не violations); l02 c34→two_bells и E2tV7JY0ibGs остаётся в ноутбуке
    l02_b2 = next(e for e in report['diagnostics']['duplicate_b2'] if e.get('slug') == 'l02')
    assert l02_b2['cell'] == 'c34' and l02_b2['best_static_cell'] == 'E2tV7JY0ibGs', l02_b2
    assert l02_b2['duplicate'] is False and 0 < l02_b2['jaccard'] < 0.5, l02_b2
    b2 = (report.get('diagnostics') or {}).get('duplicate_b2')
    assert isinstance(b2, list) and b2


def test_inv_vis91_detector_returned_duplicate_caught():
    """VIS-91, детектор: возврат снятого статичного дубля — красный."""
    nbs = {'02': _load_nb(_nb_path('02')), '04': _load_nb(_nb_path('04'))}
    manifests = {SLUGS[k]: json.loads((FIG / SLUGS[k] / 'manifest.json').read_text(encoding='utf-8')) for k in ('02', '04')}
    pre02 = _pre_nb('02')
    bad = copy.deepcopy(nbs)
    bad['02']['cells'].insert(41, copy.deepcopy(pre02['cells'][41]))
    assert vis91_problems(bad, manifests, _report())
    pre04 = _pre_nb('04')
    bad = copy.deepcopy(nbs)
    bad['04']['cells'].append(copy.deepcopy(pre04['cells'][35]))
    assert vis91_problems(bad, manifests, _report())
    badrep = _report()
    badrep['violations']['duplicate_static_interact'] = 10
    assert vis91_problems(nbs, manifests, badrep)


# ---------------------------------------------------------------- VIS-92

# GIF-01: (занятие, stem, оригинальный alt, width) — ровно та разметка, что была до VIS-08a (9cd68b78^)
GIF_STEMS = [
    ('01', 'l01_bootstrap', 'Анимация: бутстреп-выборки и накопление распределения среднего', '100%'),
    ('02', 'l02_power_n', 'Анимация: с ростом выборки распределения статистики сужаются, а мощность растёт', '100%'),
    ('02', 'l02_peeking', 'Анимация: в A/A-тестах доля ложных прокрасов растёт с каждым днём подглядывания', '100%'),
    ('04', 'l04_bh', 'Анимация: Холм останавливается на третьем p-value и отвергает две гипотезы, BH идёт справа и отвергает шесть', '760'),
]
# числа, которые VIS-08a вписал в alt кадра; в GIF-01 их alt больше не содержит — числа подтверждаются выводом
GIF_OUTPUT_NUMBERS = [
    ('02', 'def explore_power', ('Стандартная ошибка: 0.316', 'мощность: 93.5%', 'MDE при мощности 80%: 0.786')),
    ('02', 'false_positive_rate = []', ('взглядов  14 за время теста: доля тестов с ложным прокрасом 21.4%',)),
]


def vis92_gif_ref_problems(nbs):
    """GIF-01.1: у каждой из 4 анимаций в markdown ровно одна <img src="assets/<stem>.gif"> с оригинальным
    alt/width и нет PNG-ссылки (assets/<stem>.png, -light.png, -dark.png) на месте анимации."""
    problems = []
    for key, stem, alt, width in GIF_STEMS:
        nb = nbs.get(key)
        if nb is None:
            problems.append(f'{key}: {stem}: ноутбука нет')
            continue
        refs, png = [], []
        for c in nb['cells']:
            if c.get('cell_type') != 'markdown':
                continue
            src = _src(c)
            refs += re.findall(r'<img\b[^>]*\bsrc="assets/' + re.escape(stem) + r'\.gif"[^>]*>', src)
            png += re.findall(r'src="assets/' + re.escape(stem) + r'(?:-(?:light|dark))?\.png"', src)
        if len(refs) != 1:
            problems.append(f'{key}: {stem}: ожидалась ровно одна <img src="assets/{stem}.gif">, найдено {len(refs)}')
        else:
            if f'alt="{alt}"' not in refs[0]:
                problems.append(f'{key}: {stem}: alt не совпадает с оригиналом GIF-разметки')
            if f'width="{width}"' not in refs[0]:
                problems.append(f'{key}: {stem}: width не совпадает с оригиналом GIF-разметки')
        if png:
            problems.append(f'{key}: {stem}: PNG-кадр на месте анимации ({len(png)})')
    return problems


def test_inv_vis92_gifs_replaced_by_theme_frame_pairs():
    """GIF-01.1 (VIS-92, откат Т.4): 4 ячейки снова ссылаются на assets/<stem>.gif с оригинальным alt/width;
    PNG-ссылок на месте анимаций нет; gif-пары light/dark существуют и совпадают с ENV-46 sha256; PNG-кадры не удалены."""
    nbs = {key: _load_nb(_nb_path(key)) for key in KEYS}
    assert vis92_gif_ref_problems(nbs) == []
    ai = _load_ai()
    for key, stem, _alt, _width in GIF_STEMS:
        folder = _nb_path(key).parent / 'assets'
        for suffix in ('.gif', '-light.gif', '-dark.gif'):
            name = f'{stem}{suffix}'
            path = folder / name
            assert path.is_file(), f'{key}: нет {name}'
            rec = ai.PINNED_EDITS_46['files'].get((key, f'assets/{name}'))
            assert rec is not None, (key, name)
            assert _sha_file(path) == rec['sha256'], (key, name)
        for suffix in ('.png', '-light.png', '-dark.png'):
            assert (folder / f'{stem}{suffix}').is_file(), (key, stem, suffix)
    # ни одной markdown-ссылки на PNG-кадры этих 4 анимаций в пакете нет
    for key, nb in nbs.items():
        for c in nb['cells']:
            if c.get('cell_type') != 'markdown':
                continue
            for _k, stem, _a, _w in GIF_STEMS:
                if _k == key:
                    assert f'assets/{stem}.png' not in _src(c), (key, stem, _cid(c))
                    assert f'assets/{stem}-light.png' not in _src(c), (key, stem, _cid(c))
                    assert f'assets/{stem}-dark.png' not in _src(c), (key, stem, _cid(c))


GIF_MEDIA = [('01', 'l01', 'l01_bootstrap'), ('02', 'l02', 'l02_power_n'),
             ('02', 'l02', 'l02_peeking'), ('04', 'l04', 'l04_bh')]


def gif_media_pairs_problems(data_by_slug):
    """GIF-01.2: в собранных данных занятия у ячейки-анимации media-пара {light: …-light.gif, dark: …-dark.gif},
    а не PNG-кадр."""
    problems = []
    for key, slug, stem in GIF_MEDIA:
        data = data_by_slug.get(slug)
        if data is None:
            problems.append(f'{slug}: данных занятия нет')
            continue
        want = {'light': f'notebooks/{slug}/assets/{stem}-light.gif',
                'dark': f'notebooks/{slug}/assets/{stem}-dark.gif'}
        got = []
        for c in data['cells']:
            for ref, pair in (c.get('media') or {}).items():
                if ref.startswith(f'assets/{stem}.'):
                    got.append((ref, pair))
        if got != [(f'assets/{stem}.gif', want)]:
            problems.append(f'{key}: {stem}: media {got!r} != gif-пары {want!r}')
    return problems


def test_inv_gif012_media_pairs_in_built_env_data(built_site):
    """GIF-01.2: собранные env-data l01/l02/l04 (env/build.py через build_site) отдают для 4 анимаций gif-пары
    light/dark; детектор: подмена media на PNG-кадр — красный."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    env_data = built_site.out / 'env' / 'data'
    data = {slug: json.loads((env_data / f'{slug}.json').read_text(encoding='utf-8'))
            for slug in ('l01', 'l02', 'l04')}
    assert gif_media_pairs_problems(data) == []
    # детектор: PNG-пара на месте gif-пары — красный
    bad = copy.deepcopy(data)
    for c in bad['l01']['cells']:
        for ref, pair in list((c.get('media') or {}).items()):
            if ref == 'assets/l01_bootstrap.gif':
                c['media'][ref] = {k: v.replace('.gif', '.png') for k, v in pair.items()}
    assert gif_media_pairs_problems(bad), 'подмена gif-пары на PNG не поймана'
    # gif-файлы light/dark скопированы в бандл и существуют
    for _key, slug, stem in GIF_MEDIA:
        for theme in ('light', 'dark'):
            p = built_site.out / 'env' / 'notebooks' / slug / 'assets' / f'{stem}-{theme}.gif'
            assert p.is_file() and p.stat().st_size > 0, p


def test_inv_vis92_output_numbers_from_old_alt_confirmed():
    """GIF-01.3(б): числа, которые VIS-08a вписал в alt кадра (0.316/93.5%/0.786; 14/21.4%), подтверждены
    выводом названной code-ячейки; markdown-абзацы с анимацией (без тега <img>) — VIS-90."""
    nb02 = _load_nb(_nb_path('02'))
    for _key, code_marker, needles in GIF_OUTPUT_NUMBERS:
        code = _cell_by_marker(nb02, code_marker)
        out = '\n'.join(''.join(o.get('text') or []) + ''.join((o.get('data') or {}).get('text/plain') or [])
                        for o in code.get('outputs') or [])
        assert out, code_marker
        for needle in needles:
            assert needle in out, (code_marker, needle)
    for marker, code_marker in (('Анимация: с ростом выборки', 'def explore_power'),
                                ('Анимация: в A/A-тестах', 'false_positive_rate = []')):
        md = _cell_by_marker(nb02, marker)
        code = _cell_by_marker(nb02, code_marker)
        text = re.sub(r'<img\b[^>]*>', '', _src(md))
        assert vis90_problems(text, _outputs(code)) == [], marker
    # детектор числа: подмена в выводе-оракуле меняет ответ числовой проверки (инвариант не пустой)
    code = _cell_by_marker(nb02, 'def explore_power')
    fake = copy.deepcopy(code)
    for o in fake.get('outputs') or []:
        if o.get('text'):
            o['text'] = [''.join(o['text']).replace('0.316', '0.999')]
    assert vis90_problems('0.316', _outputs(fake)) != []


def test_inv_vis92_detector_left_gif_img_caught():
    """GIF-01.1, детектор: возврат PNG-кадра (или -light.png/-dark.png) вместо GIF-разметки, снятие gif-ссылки
    и подмена alt — красные."""
    nb = _load_nb(_nb_path('01'))
    for old, new in (('src="assets/l01_bootstrap.gif"', 'src="assets/l01_bootstrap.png"'),
                     ('src="assets/l01_bootstrap.gif"', 'src="assets/l01_bootstrap-light.png"'),
                     ('src="assets/l01_bootstrap.gif"', 'src="assets/l01_bootstrap-dark.png"'),
                     ('alt="Анимация:', 'alt="Кадр анимации:')):
        bad = copy.deepcopy(nb)
        c = _cell_by_marker(bad, 'Анимация: бутстреп-выборки')
        mutated = _src(c).replace(old, new)
        assert mutated != _src(c), (old, new)
        c['source'] = mutated
        assert vis92_gif_ref_problems({'01': bad}), (old, new)
    # gif-ссылка снята целиком (ячейка осталась с PNG-кадром) — красный
    bad = copy.deepcopy(nb)
    c = _cell_by_marker(bad, 'Анимация: бутстреп-выборки')
    lines = [ln.replace('src="assets/l01_bootstrap.gif"', 'src="assets/l01_bootstrap.png"')
             for ln in _src(c).split('\n')]
    c['source'] = lines if isinstance(c['source'], list) else '\n'.join(lines)
    assert vis92_gif_ref_problems({'01': bad})


# ---------------------------------------------------------------- VIS-93

BASE64_FILES = [('02', 'assets/l02_evidence_pyramid.png'), ('02', 'assets/l02_pregnancy_test.jpeg'),
                ('05', 'assets/l05_stratified.webp'), ('05', 'assets/l05_poststrat.webp'),
                ('05', 'assets/l05_cupac.webp'), ('05', 'assets/l05_mlrate.png')]


def vis93_base64_problems(nbs):
    """VIS-93: в markdown пакета нет инлайн-base64 (data:image/…;base64)."""
    problems = []
    for key, nb in nbs.items():
        for c in nb['cells']:
            if c.get('cell_type') != 'markdown':
                continue
            src = _src(c)
            if 'base64,' in src or 'data:image/' in src:
                problems.append(f'{key}: {_cid(c)}: остался инлайн-base64')
    return problems


def test_inv_vis93_base64_moved_to_assets():
    """VIS-93: в markdown пакета нет data:image/…;base64; 6 файлов assets/ существуют и упомянуты; вес JSON упал."""
    nbs = {key: _load_nb(_nb_path(key)) for key in KEYS}
    assert vis93_base64_problems(nbs) == []
    for key, rel in BASE64_FILES:
        folder = _nb_path(key).parent
        assert (folder / rel).is_file(), rel
        assert any(rel in _src(c) for c in nbs[key]['cells'] if c.get('cell_type') == 'markdown'), rel
        pre_folder = _nb_path(key).parent.relative_to(ROOT).as_posix()
        pre_tree = (_git('ls-tree', '-r', '--name-only', PRE, pre_folder) or b'').decode('utf-8')
        assert f'{pre_folder}/{rel}' not in pre_tree, rel   # на базе такого файла не было
    size_now = {k: _nb_path(k).stat().st_size for k in KEYS}
    size_pre = {k: len(_show(PRE, _nb_rel(k))) for k in ('02', '05')}
    extracted = sum((_nb_path(k).parent / rel).stat().st_size for k, rel in BASE64_FILES)
    # VIS-22: outputs фигурных ячеек 02 перевыполнены (легенды наружу → выше холст PNG), вес JSON 02 вырос;
    # эффект извлечения base64 («вес JSON упал») — исторический факт закрывающего коммита VIS-08a; на текущем
    # дереве — отсутствие inline-base64 (vis93_base64_problems), наличие assets/ и ссылок в markdown (выше).
    size_closing = {k: len(_show(VIS08A_CLOSING, _nb_rel(k))) for k in ('02', '05')}
    assert size_pre['02'] - size_closing['02'] + size_pre['05'] - size_closing['05'] >= int(0.8 * extracted), \
        (size_pre, size_closing, extracted)


def test_inv_vis93_detector_left_base64_caught():
    """VIS-93, детектор: оставшийся инлайн-base64 в markdown — красный."""
    nb = _load_nb(_nb_path('02'))
    bad = copy.deepcopy(nb)
    c = _cell_by_marker(bad, 'Пирамида иерархии доказательности')
    mutated = _src(c).replace('assets/l02_evidence_pyramid.png', 'data:image/png;base64,iVBORw0KGgo=')
    assert 'data:image/png;base64,' in mutated
    c['source'] = mutated
    assert vis93_base64_problems({'02': bad})


# ---------------------------------------------------------------- VIS-94

def _foreign_hexes(src):
    return sorted({h.lower() for h in re.findall(r'#[0-9a-fA-F]{6}\b', src)
                   if not (h[1:3].lower() == h[3:5].lower() == h[5:7].lower())})


def vis94_problems(report, manifests, nbs, ai):
    problems = []
    for key in KEYS:
        lesson = report['lessons'][SLUGS[key]]
        if lesson.get('foreign_color_figures', 0) != 0:
            problems.append(f'{key}: foreign_color_figures = {lesson.get("foreign_color_figures")} (ожидалось 0)')
        if lesson.get('foreign_color_interact', 0) != 0:
            problems.append(f'{key}: foreign_color_interact = {lesson.get("foreign_color_interact")} (ожидалось 0)')
        if lesson.get('foreign_colors'):
            problems.append(f'{key}: чужие цвета в отчёте: {lesson.get("foreign_colors")}')
    for key in KEYS:
        for rid, rec in ai._pinned_vis08a_cells(key).items():
            cell = ai._pinned_cell(nbs[key], rid, key)
            if cell is None or cell.get('cell_type') != 'code':
                continue
            src = _src(cell)
            bad = _foreign_hexes(src)
            if bad:
                problems.append(f'{key}/{rid}: хроматические hex-литералы в изменённой ячейке: {bad}')
            if 'cv.color(' in src and not _has_second_channel(src):
                problems.append(f'{key}/{rid}: перекрашено ролью без второго канала (штрих/маркер/подпись)')
    return problems


def _has_second_channel(src):
    """Второй канал различения серий: штрих/маркер/подпись/текст/прозрачность (D4)."""
    if any(tok in src for tok in ('linestyle', 'ls=', 'marker', 'hatch', 'label=',
                                  'ax.text(', 'plt.text(', '.annotate(')):
        return True
    # палитра (цвет-роль, маркер) кортежем: METHOD_STYLE = {'Бонферрони': (cv.color('h0'), 's'), ...}
    return bool(re.search(r"cv\.color\([^)]*\)\s*,\s*['\"][^'\"]+['\"]", src))


def _svg_foreign_problems(viz):
    """VIS-94: ни один SVG-файл пакета (статика и ref интерактива) не содержит чужих цветов."""
    cfg, tokens = viz.load_config(), viz.token_colors()
    problems = []
    for slug in SLUGS.values():
        manifest = json.loads((FIG / slug / 'manifest.json').read_text(encoding='utf-8'))
        files = []
        for fig in manifest.get('figures') or []:
            files += [fig.get('light'), fig.get('dark')]
        for entry in manifest.get('interact') or []:
            ref = entry.get('ref') or {}
            files += [ref.get('light'), ref.get('dark')]
        for rel in files:
            if not rel or not str(rel).lower().endswith('.svg'):
                continue
            text = (FIG / slug / rel).read_text(encoding='utf-8')
            found = viz.foreign_colors_in_text(text, cfg, tokens)
            if found:
                problems.append(f'{slug}/{rel}: {found}')
    return problems


def test_inv_vis94_recolor_d4_no_foreign_colors():
    """VIS-94: foreign_color_figures пакета = 0 (было 36), foreign_color_interact = 0; в изменённых ячейках нет
    хроматических hex-литералов (цвет — ролью cv.color(role)) и есть второй канал; SVG пакета чистые."""
    ai = _load_ai()
    report = _report()
    pre_report = json.loads(_show(PRE, 'reports/viz-figures.json').decode('utf-8'))
    before = {k: pre_report['lessons'][SLUGS[k]]['foreign_color_figures'] for k in KEYS}
    assert sum(before.values()) == 36, before
    manifests = {SLUGS[k]: json.loads((FIG / SLUGS[k] / 'manifest.json').read_text(encoding='utf-8')) for k in KEYS}
    nbs = {k: _load_nb(_nb_path(k)) for k in KEYS}
    assert vis94_problems(report, manifests, nbs, ai) == []
    viz = _load_vizfig()
    assert _svg_foreign_problems(viz) == []


def test_inv_vis94_detector_foreign_hex_caught():
    """VIS-94, детектор: чужой hex в перекрашенной фигуре (SVG) — красный; хроматический hex в ячейке — красный;
    роль без второго канала — красная."""
    viz = _load_vizfig()
    cfg, tokens = viz.load_config(), viz.token_colors()
    text = (FIG / 'l01' / 'sMhHp7OSHyG4-light.svg').read_text(encoding='utf-8')
    assert viz.foreign_colors_in_text(text, cfg, tokens) == []
    bad = text.replace('</svg>', '<rect fill="#ff0000"/></svg>')
    assert viz.foreign_colors_in_text(bad, cfg, tokens) == ['#ff0000']
    assert _foreign_hexes("color='#ff0000'") == ['#ff0000']
    assert _foreign_hexes("color='#808080'") == []   # ахроматика — не «чужой цвет»
    ai = _load_ai()
    nbs = {k: _load_nb(_nb_path(k)) for k in KEYS}
    bad_nbs = copy.deepcopy(nbs)
    cell = ai._pinned_cell(bad_nbs['01'], 'sMhHp7OSHyG4', '01')
    cell['source'] = "x = cv.color('h0'); c = '#ff0000'\n"
    assert any('хроматические hex' in p for p in vis94_problems(_report(), {}, bad_nbs, ai))
    bad_nbs = copy.deepcopy(nbs)
    cell = ai._pinned_cell(bad_nbs['01'], 'sMhHp7OSHyG4', '01')
    cell['source'] = "x = cv.color('h0')\n"
    assert any('без второго канала' in p for p in vis94_problems(_report(), {}, bad_nbs, ai))


# ---------------------------------------------------------------- VIS-95

def test_inv_vis95_manifests_fresh_and_tool_sha():
    """VIS-95 (VIS-16): манифесты 01/02/04/05 свежие (notebook/requirements/tool sha, cache_key, _manifest_ok);
    tool_sha256 всех 24 манифестов = 732dc7b6…1458 и _env_hashes; interact-наборы пакета — ok/20;
    interact.json и 8 прочих TOOL_FILES байт-равны PRE; figures/runner.py изменён VIS-16 (min-порог 13,0)."""
    build = _load_build()
    req_path = TESTS / 'requirements-tests.txt'
    manifests = [json.loads(p.read_text(encoding='utf-8')) for p in sorted(FIG.glob('*/manifest.json'))
                 if re.fullmatch(r'(l\d{2}|p\d)', p.parent.name)]
    assert len(manifests) == 24
    assert {m['tool_sha256'] for m in manifests} == {TOOL_SHA}
    for m in manifests:
        lesson = build._find_lesson(m['slug'])
        assert m['tool_sha256'] == build._env_hashes(lesson)[2], m['slug']
    problems = []
    for slug in SLUGS.values():
        path = FIG / slug / 'manifest.json'
        manifest = json.loads(path.read_text(encoding='utf-8'))
        lesson = build._find_lesson(slug)
        nb_sha, req_sha, tool_sha = build._env_hashes(lesson)
        if manifest.get('slug') != slug:
            problems.append(f'{slug}: slug {manifest.get("slug")!r}')
        if manifest.get('notebook_sha256') != nb_sha or manifest.get('notebook_sha256') != _sha_file(_nb_path(slug[1:])):
            problems.append(f'{slug}: notebook_sha256 != _env_hashes/sha256(ноутбука)')
        if manifest.get('requirements_sha256') != req_sha or manifest.get('requirements_sha256') != _sha_file(req_path):
            problems.append(f'{slug}: requirements_sha256 != sha256(requirements-tests.txt)')
        if manifest.get('tool_sha256') != tool_sha or tool_sha != TOOL_SHA:
            problems.append(f'{slug}: tool_sha256 != _env_hashes (732dc7b6…1458)')
        if manifest.get('cache_key') != build._cache_key(nb_sha, req_sha, tool_sha, manifest.get('docker_image_id') or ''):
            problems.append(f'{slug}: cache_key не сходится с хешами')
        if not build._manifest_ok(path, manifest.get('cache_key')):
            problems.append(f'{slug}: _manifest_ok — файлы фигур/кадров не на месте')
    assert problems == [], problems
    expected_interact = {
        'l01': ['c58'], 'l02': ['c34', 'c40'], 'l04': ['c18', 'c42', 'c88'],   # VIS-26: l01 c46→c58; пакет 4: l04 c15/c35/c72→c18/c42/c88
        'l05': ['7306ba9b0e17', '894333b71090', '658a38773c2c', '885ff11f31ac'],
    }
    for slug, cells in expected_interact.items():
        manifest = json.loads((FIG / slug / 'manifest.json').read_text(encoding='utf-8'))
        got = [e['cell'] for e in manifest.get('interact') or []]
        assert got == cells, (slug, got)
        for entry in manifest['interact']:
            assert entry['status'] == 'ok' and len(entry['grid']) == 20, (slug, entry['cell'])
    assert (FIG / 'interact.json').read_bytes() == _show(PRE, 'figures/interact.json')
    for rel in TOOL_FILES:
        if rel == 'figures/runner.py':
            cur = (ROOT / rel).read_text(encoding='utf-8')
            assert '_svg_min_font21' in cur and '_MIN_FONT_PX21 = 13.0' in cur, rel
            assert (ROOT / rel).read_bytes() != _show(PRE, rel), rel
        else:
            assert (ROOT / rel).read_bytes() == _show(PRE, rel), rel


@pytest.mark.skipif(not __import__('shutil').which('docker'), reason='build.py --verify требует docker-образа')
def test_inv_vis95_build_verify():
    """VIS-95: build.py --verify --lesson 1/2/4/5 OK (без docker — skip)."""
    for lesson in ('1', '2', '4', '5'):
        r = subprocess.run([sys.executable, str(FIG / 'build.py'), '--lesson', lesson, '--verify'],
                           cwd=ROOT, capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr


# ---------------------------------------------------------------- VIS-96

def test_inv_vis96_report_baselines_preview():
    """VIS-96 (VIS-16): reports/viz-figures.json пересобран (fingerprint == пересчёту по 24 манифестам;
    violations — фактические после перевыгонки); базы — схемы и храповик (отчёт ≤ базы), пилотная база ==
    отчёту по l06/l07/l09; preview.html содержит пары 01–05 + пилота и равен выводу генератора."""
    viz = _load_vizfig()
    manifests = viz.load_manifests()
    report = _report()
    assert viz.fingerprint_of(manifests) == report['fingerprint']
    assert viz.manifest_totals(manifests) == report['totals']
    # VIS-18: итоги — из _facts (пересчёт по 24 манифестам); значения нарушений — не литералом:
    # ключи отчёта + храповик против базы (viz.ratchet_problems ниже)
    assert report['totals'] == __import__('_facts').report_totals()
    assert set(report['violations']) == {'kegel', 'foreign_color', 'aspect_non_d3',
                                         'duplicate_static_interact', 'missing_paragraph'}
    baseline = viz.load_baseline()
    assert baseline.get('schema') == 1 and baseline.get('after') in {'VIS-02b', 'VIS-16', 'VIS-17', 'VIS-22', 'VIS-25', 'VIS-26', 'VIS-23', 'VIS-24', 'VIS-21'}, baseline.get('after')
    assert viz.ratchet_problems(report['violations'], baseline['violations']) == [], \
        'нарушения выросли против tests/fixtures/viz-figures-baseline.json (VIS-17)'
    pilot_baseline = json.loads((ROOT / 'tests' / 'fixtures' / 'viz-figures-pilot-baseline.json').read_text(
        encoding='utf-8'))
    assert pilot_baseline.get('schema') == 1 and pilot_baseline.get('after') in {'VIS-07', 'VIS-16', 'VIS-17'}
    for slug in ('l06', 'l07', 'l09'):
        cur = report['lessons'][slug]
        for key, want in pilot_baseline['lessons'][slug].items():
            assert cur.get(key) == want, (slug, key, cur.get(key), want)
    html_text = PREVIEW_HTML.read_text(encoding='utf-8')
    # VIS-26 пакет 4, круг 2 (уточнение №2): preview пересобран штатно — строгие проверки без нормализации имён
    for slug in ('l01', 'l02', 'l04', 'l05', 'l06', 'l07', 'l09'):
        manifest = json.loads((FIG / slug / 'manifest.json').read_text(encoding='utf-8'))
        for fig in manifest.get('figures') or []:
            for side in ('light', 'dark'):
                assert f'../{slug}/{fig[side]}' in html_text, (slug, fig['cell'], side)
    vis06 = _load_vis06()
    spec = importlib.util.spec_from_file_location('build_preview_vis08a', str(FIG / 'viz' / 'build_preview.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert html_text == mod.render()
    assert vis06.preview_problems(html_text, PREVIEW_HTML.parent, vis06.preview_manifests()) == []


def test_inv_vis96_detector_stale_report_or_preview_caught():
    """VIS-96, детектор: подменённый fingerprint отчёта и чужой <img> в превью — красные."""
    viz = _load_vizfig()
    report = _report()
    bad = copy.deepcopy(report)
    bad['fingerprint'] = '0' * 64
    assert viz.fingerprint_of(viz.load_manifests()) != bad['fingerprint']
    vis06 = _load_vis06()
    html_text = PREVIEW_HTML.read_text(encoding='utf-8')
    problems = vis06.preview_problems(html_text, PREVIEW_HTML.parent, vis06.preview_manifests())
    assert problems == []
    # пропавшая пара превью — красный (детектор VIS-51 сохранён)
    broken = html_text.replace('../l01/', '../missing/')
    assert broken != html_text and vis06.preview_problems(broken, PREVIEW_HTML.parent, vis06.preview_manifests())


def test_inv_vis96_rebaselines_exact_not_weakened():
    """VIS-96: превью 68 пар (65 SVG) — ре-бейзлайн VIS-51 точный, VIS-52 не изменён; test_V1 — 192/202,
    VIS08A_REMOVED = 4 (по одному растровому выводу снятых ячеек), base64→assets счёт не меняют."""
    vis06 = _load_vis06()
    manifests = vis06.preview_manifests()
    assert list(manifests) == ['l01', 'l02', 'l04', 'l05', 'l06', 'l07', 'l09'], list(manifests)
    figures = sum(len(m.get('figures') or []) for m in manifests.values())
    svg_figures = sum(1 for m in manifests.values() for f in (m.get('figures') or [])
                      if Path(f['light']).suffix.lower() == '.svg')
    assert figures == 77, figures   # VIS-26 (пакет 1): l01 +3 схемы
    assert svg_figures == 74, svg_figures
    src06 = (TESTS / 'test_VIS06.py').read_text(encoding='utf-8')
    assert 'assert figures == 77' in src06 and 'assert svg_figures == 74' in src06
    pre06 = _show(PRE, 'tests/test_VIS06.py').decode('utf-8')
    for fn in ('test_inv_vis52_viz_dir_does_not_break_manifest_glob',
               'test_inv_vis52_detector_viz_manifest_or_interact_caught'):
        assert _func_src(src06, fn) == _func_src(pre06, fn), fn
    assert 'assert figures == 68' not in pre06 and 'assert figures == 20' in pre06
    v1 = _load_v1()
    assert v1.AUDIT_TOTAL == 192 and v1.EXPECTED_TOTAL == 202
    assert set(v1.VIS08A_REMOVED) == {('l02.ipynb', 'c41'), ('l04.ipynb', 'wpgH-4J28ndK'),
                                      ('l04.ipynb', 'c35'), ('l04.ipynb', 'TUvTnG90daBO')}
    assert sum(v1.VIS08A_REMOVED.values()) == 4
    assert v1.EXPECTED_TOTAL == v1.AUDIT_TOTAL + sum(v1.ENV58_RASTERS.values())
    # снятые ячейки на базе давали ровно по одному растровому выводу (измерено кодом, не руками)
    pre02 = _pre_nb('02')
    assert v1.raster_count(pre02['cells'][41]) == 1
    pre04 = _pre_nb('04')
    for cid in ('wpgH-4J28ndK', 'TUvTnG90daBO'):
        cell = next(c for c in pre04['cells'] if _cid(c) == cid)
        assert v1.raster_count(cell) == 1, cid


# ---------------------------------------------------------------- VIS-97

def test_inv_vis97_core_layer_and_sources():
    """VIS-97: критерий 1 с слоем PINNED_EDITS_VIS08A зелёный; слой регистрирует ровно 5 interact-ячеек, 4 удаления,
    6 base64 + 4×3 кадра; существующие ячейки вне списка байт-в-байт; «## Источники» последняя."""
    ai = _load_ai()
    assert ai.VIS08A_TASK == 'VIS-08a' and ai.VIS08A_KEYS == ['01', '02', '04', '05']
    assert ai._pinned_vis08a_layer_errors(ai.resolve_base()) == []
    assert ai.core_files_errors(ai.resolve_base(), ROOT, keys=ai.VIS08A_KEYS) == []
    assert len(ai.PINNED_EDITS_VIS08A['cells']) == 46
    assert len(ai.PINNED_EDITS_VIS08A['deleted']) == 4
    assert len(ai.PINNED_EDITS_VIS08A['files']) == 18
    # исторические слои-стражи сцеплены (не удалены и не переименованы)
    ai_src = (TESTS / 'test_AI_core_untouched.py').read_text(encoding='utf-8')
    for fn in ('test_neg_env43_pinned_detectors', 'test_neg_env46_pinned_detectors',
               'test_env42a_shared_layer_guards', 'test_env42a_pinned_layer_guards',
               'test_env58a_pinned_layer_guards', 'test_vis09c_pinned_layer_guards',
               'test_vis08a_pinned_layer_guards', 'test_neg_vis08a_pinned_detectors'):
        assert f'def {fn}(' in ai_src, fn
    for key in KEYS:
        nb = _load_nb(_nb_path(key))
        pre = _pre_nb(key)
        assert _src(nb['cells'][-1]).lstrip().startswith('## Источники'), key
        b_ai_proj = None
        if key == '02':
            ai_base = ai.resolve_base()
            b_ai_proj = ai._base_pos_cells(
                ai._base_nb(ai_base, ai._env42b_rel(ai_base, key)), key)
        # существующие ячейки вне записи — байт-в-байт (по JSON-ключам)
        cur_proj = ai._base_pos_cells(nb, key)
        pre_proj = ai._base_pos_cells(pre, key)
        assert len(cur_proj) == len(pre_proj), key
        for i, (p, c) in enumerate(zip(pre_proj, cur_proj)):
            rid = ai._cell_id(p) if p else None
            rid = rid if rid else f'#{i}'
            if c is None or (key, rid) in ai.PINNED_EDITS_VIS08A['deleted']:
                continue
            if ai._pinned_vis25_cell_rec(key, i, ai._cell_id(p)) is not None:
                continue   # VIS-25: состояние/метку проверяет слой VIS-25 (tests/test_VIS25.py)
            v30rec = ai._pinned_vis30_cell_rec(key, i, ai._cell_id(p))
            if v30rec is not None and v30rec.get('sha256'):
                # VIS-30: 24 оригинала 02 восстановлены к базе — состояние проверяет правило VIS-30
                errs = ai._vis30_state_errors(f'{key}: {rid}', key, rid, p, c, v30rec)
                assert errs == [], (key, rid, errs)
                continue
            vis26 = ai._pinned_vis26_cell_rec(key, i, ai._cell_id(p))
            if vis26 is not None:
                # VIS-26 (пакет 1): 24 метки metadata.slideshow l01; source/прочее — правило слоя VIS-26
                errs = ai._vis26_state_errors(f'{key}: {rid}', key, rid, p, c, vis26)
                assert errs == [], (key, rid, errs)
                continue
            vis09f = ai.PINNED_EDITS_VIS09F['cells'].get((key, rid)) if key == '02' else None
            if vis09f is not None:
                # VIS-09f f2: ячейка с записью слоя сверяется по правилу VIS09F (база AI-04 → дерево)
                rec9c = ai.PINNED_EDITS_VIS09C.get((key, rid))
                role = rec9c['slideshow']['slide_type'] if rec9c is not None else vis09f.get('slideshow')
                errs = ai._vis09f_state_errors(f'{key}: {rid}', key, rid, b_ai_proj[i], c, vis09f, role)
                assert errs == [], (key, rid, errs)
                continue
            v20sha = ai._vis20_cell_sha(key, rid)
            if v20sha is not None and _sha(_src(c)) == v20sha:
                continue   # VIS-20: ячейка не из записи VIS-08a, состояние проверяет слой VIS-20
            v22sha = ai._vis22_cell_sha(key, rid)
            if v22sha is not None and _sha(_src(c)) == v22sha:
                out22 = {k for k in set(p) | set(c) if k not in ('outputs', 'source', 'execution_count')
                         and p.get(k) != c.get(k)}
                assert not out22, (key, rid, out22)   # VIS-22: состояние ячейки проверяет слой VIS-22
                continue
            v24sha = ai._vis24_cell_sha(key, rid)
            if v24sha is not None and _sha(_src(c)) == v24sha:
                out24 = {k for k in set(p) | set(c) if k not in ('outputs', 'source', 'execution_count')
                         and p.get(k) != c.get(k)}
                assert not out24, (key, rid, out24)   # VIS-24: состояние проверяет tests/test_VIS24.py
                continue
            v21sha = ai._vis21_cell_sha(key, rid)
            if v21sha is not None and _sha(_src(c)) == v21sha:
                out21 = {k for k in set(p) | set(c) if k not in ('outputs', 'source', 'execution_count')
                         and p.get(k) != c.get(k)}
                assert not out21, (key, rid, out21)   # VIS-21: состояние проверяет tests/test_VIS21.py
                continue
            rec = ai._pinned_vis08a_cells(key).get(rid)
            if rec is not None and _sha(_src(c)) in (rec['sha256'], ai._vis20_cell_sha(key, rid),
                                                      ai._vis22_cell_sha(key, rid)):
                out = {k for k in set(p) | set(c) if k not in ('outputs', 'source') and p.get(k) != c.get(k)}
                assert not out, (key, rid, out)
                if p.get('cell_type') != 'code':
                    assert p.get('outputs') == c.get('outputs') or 'outputs' not in p, (key, rid)
                continue
            if {k for k in set(p) | set(c) if p.get(k) != c.get(k)} <= {'outputs', 'execution_count'}:
                continue   # VIS-22: outputs фигурных ячеек перевыполнены (source не менялся)
            assert p == c, (key, i, rid)
    # ровно 5 interact-ячеек слоя (Т.2)
    interact_ids = {('02', '#34'), ('02', '#40'), ('04', '#16'), ('04', '#37'), ('04', '#75')}
    assert interact_ids <= set(ai.PINNED_EDITS_VIS08A['cells'])


def test_inv_vis97_detector_unregistered_cell_change_caught():
    """VIS-97, детектор: правка существующей ячейки вне записи / возврат удалённой — красные критерию 1."""
    ai = _load_ai()
    base = ai.resolve_base()
    import tempfile, shutil
    tmp = Path(tempfile.mkdtemp(prefix='vis08a-'))
    try:
        ai._lec_copy(tmp, base, 'HEAD', '01')
        p = ai._lec_nb(tmp, base, '01')
        nb = ai._load(p)
        nb['cells'][3]['source'] = _src(nb['cells'][3]) + '\n# правка\n'
        nb['cells'][3].pop('metadata', None)
        p.write_text(json.dumps(nb, ensure_ascii=False), encoding='utf-8')
        ai.core_files_errors.cache_clear() if hasattr(ai.core_files_errors, 'cache_clear') else None
        errs = ai.core_files_errors(base, tmp, keys=['01'])
        assert errs, 'правка ячейки вне записи не поймана'
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------- VIS-98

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


def _closing_commit(cwd=ROOT, start=None):
    """Закрывающий коммит VIS-08a. Для рабочего репозитория — замороженный VIS08A_CLOSING (реализация 9cd68b7):
    учётные коммиты формана после него (9114b3f — бэклог/PROGRESS) в дифф задачи не входят. Для синтетической
    истории — первый коммит после start, добавивший tests/test_VIS08a.py; до коммита — None."""
    if Path(cwd).resolve() == ROOT.resolve():
        return VIS08A_CLOSING
    if start is None:
        return None
    out = _git('log', '--format=%H', '--reverse', f'{start}..HEAD', '--', 'tests/test_VIS08a.py', cwd=cwd)
    if out is None:
        return None
    lines = [ln.strip() for ln in out.decode('utf-8').splitlines() if ln.strip()]
    return lines[0] if lines else None


def _task_paths(cwd=ROOT, start=None):
    if Path(cwd).resolve() == ROOT.resolve():
        if (_git('rev-parse', PRE) is None) or (_git('rev-parse', VIS08A_CLOSING) is None):
            return None
        return _paths_between(PRE, VIS08A_CLOSING, cwd=cwd)
    start = start or _first_commit_adding('specs/VIS-08.md', cwd=cwd)
    if start is None:
        return None
    closing = _closing_commit(cwd=cwd, start=start)
    return _paths_between(start, closing, cwd=cwd) if closing else None


def outside_allowed(paths):
    return [p for p in paths if not any(re.match(rx, p) for rx in ALLOWED_RX)]


def in_forbidden(paths):
    return [p for p in paths if any(re.search(rx, p) for rx in FORBIDDEN_RX)]


def test_inv_vis98_boundary_task_diff():
    """VIS-98: дифф PRE..9cd68b7 (закрывающий VIS-08a, 485 файлов) ⊆ разрешённых путей; путей из «Не входит»
    нет; тест VIS-08a входит; учётные коммиты формана после закрытия в дифф не входят."""
    if _git('rev-parse', VIS08A_CLOSING) is None:
        pytest.skip('нет коммита VIS-08a')
    assert _closing_commit() == VIS08A_CLOSING
    subject = _git('log', '-1', '--format=%s', VIS08A_CLOSING)
    assert subject and subject.decode('utf-8').startswith('VIS-08a:'), subject
    paths = _task_paths()
    assert paths is not None
    assert len(paths) == 485, len(paths)
    assert 'tests/test_VIS08a.py' in paths
    assert outside_allowed(paths) == [], outside_allowed(paths)
    assert in_forbidden(paths) == [], in_forbidden(paths)
    # учётные коммиты формана не входят в дифф задачи
    assert 'IMPROVEMENT-BACKLOG.md' not in paths and 'docs/PROGRESS.md' not in paths


def test_inv_vis98_boundary_detectors_lists():
    """VIS-98, детекторы списков: TOOL_FILES, course_viz, ADR, другие занятия, фикстуры — вне разрешённого/запрещены."""
    for p in TOOL_FILES + ['figures/build.py', 'course_viz/core.py',
                           'docs/decisions/0047-visual-language.md', 'env/build.py', 'site/build_site.py',
                           'tests/fixtures/viz-figures-baseline.json', 'tests/test_VIS09c.py',
                           '1. Дизайн и анализ экспериментов/03. Метрики и доверие к тесту/lecture.ipynb',
                           '1. Дизайн и анализ экспериментов/06. Подбор уровня значимости и размера выборки теста/lecture.ipynb']:
        assert in_forbidden([p]) or outside_allowed([p]), p
    for p in TOOL_FILES:
        assert in_forbidden([p]) and outside_allowed([p]), p
    # build_preview.py разрешён спекой (Т.8) — не запрещённый, но и не вне списка
    assert outside_allowed(['figures/viz/build_preview.py']) == [] and in_forbidden(['figures/viz/build_preview.py']) == []
    for p in ('1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb',
              '1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/assets/l02_l02.png',
              'figures/l02/manifest.json', 'tests/test_VIS08a.py', 'reports/coder-VIS-08a.md',
              'reports/cycles/VIS-08a-round-1.json', 'reports/viz-figures.json', 'figures/viz/preview.html',
              'tests/test_V1.py', 'tests/test_VIS06.py', 'tests/test_AI_core_untouched.py', 'tests/README.md',
              'specs/VIS-08.md'):
        assert outside_allowed([p]) == [] and in_forbidden([p]) == [], p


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
        ok = ok and _git('-c', 'user.name=vis08a', '-c', 'user.email=vis08a@example.com',
                         'commit', '-q', '-m', msg, cwd=repo) is not None
        head = _git('rev-parse', 'HEAD', cwd=repo) if ok else None
        sha = head.decode('ascii').strip() if head else None
        assert sha and sha not in shas, f'синтетический коммит «{msg}» не создан'
        shas.append(sha)
    return repo, shas


def test_inv_vis98_boundary_detector_synthetic_history(tmp_path):
    """VIS-98, детектор синтетической истории: правка после закрывающего коммита в дифф задачи не входит;
    запрещённый путь внутри задачи ловится; список запрещённых/разрешённых работает на синтетике."""
    repo, (_base, _spec, task, _later) = _synthetic_repo(tmp_path / 'frozen', [
        ('base', ['README.md']), ('spec', ['specs/VIS-08.md']),
        ('task', ['tests/test_VIS08a.py', 'figures/l02/manifest.json']),
        ('later', ['figures/palette.py', 'IMPROVEMENT-BACKLOG.md'])])
    start = _first_commit_adding('specs/VIS-08.md', cwd=repo)
    assert start == _spec
    assert _closing_commit(cwd=repo, start=start) == task
    paths = _task_paths(cwd=repo, start=start)
    assert paths == ['figures/l02/manifest.json', 'tests/test_VIS08a.py'], paths
    assert outside_allowed(paths) == [] and in_forbidden(paths) == []
    head_paths = _paths_between(start, 'HEAD', cwd=repo)
    assert 'figures/palette.py' in head_paths and in_forbidden(head_paths) == ['figures/palette.py']
    repo, (_base, _spec, task, _later) = _synthetic_repo(tmp_path / 'mutant', [
        ('base', ['README.md']), ('spec', ['specs/VIS-08.md']),
        ('task', ['tests/test_VIS08a.py', 'figures/runner.py']),
        ('later', ['tests/test_B05.py'])])
    start = _first_commit_adding('specs/VIS-08.md', cwd=repo)
    mutant = _task_paths(cwd=repo, start=start)
    assert in_forbidden(mutant) == ['figures/runner.py'] and outside_allowed(mutant) == ['figures/runner.py']


def test_inv_98_boundary_detector_synthetic_history_lists():
    """VIS-98, детектор списков: добавление TOOL_FILES/course_viz/чужого занятия/ADR — красное."""
    assert outside_allowed(['figures/runner.py']) and in_forbidden(['figures/runner.py'])
    assert in_forbidden(['course_viz/archetypes.py'])
    assert in_forbidden(['1. Дизайн и анализ экспериментов/03. Метрики и доверие к тесту/lecture.ipynb'])
    assert in_forbidden(['docs/decisions/0047-visual-language.md'])
    assert not outside_allowed(['figures/l04/manifest.json', '1. Дизайн и анализ экспериментов/04. Множественное тестирование гипотез/assets/l04_bh.png'])


# ---------------------------------------------------------------- VIS-99

def _slide_map(nb, key, ai):
    proj = ai._base_pos_cells(nb, key)
    out = {}
    for i, c in enumerate(proj):
        if c is None:
            continue
        rid = _cid(c) or f'#{i}'
        sl = (c.get('metadata') or {}).get('slideshow')
        if sl is not None:
            out[rid] = sl
    return out


def _all_notebooks():
    return sorted(p for p in COURSE.glob('*/lecture.ipynb')) + sorted(p for p in COURSE.glob('*/practice.ipynb'))


def _vis99_slideshow_problems(cur, pre, key, ai):
    """VIS-99 (VIS-20): metadata.slideshow не-пилотов равен PRE; 02/16 — PRE + роли VIS09F + роли VIS-20
    (02: 3 fragment + 2 slide VIS09F + 9 fragment VIS-20 = 53; 16: ObB5JDRHXL_Z fragment, 13 VIS-20 fragment,
    b10d-estimate-res-md-2 — fragment, +2 slide VIS-26 = 38); VIS-26: 01 — PRE + 24 метки слоя VIS-26 (52 всего),
    03 (пакет 3, ядро) — PRE + 21 метка слоя VIS-26 (46 всего: 40 slide + 6 fragment; 25 новых md — slide),
    04 (пакет 4) — PRE + 13 меток слоя VIS-26 + 22 новых md (35 всего: 23 slide + 12 fragment); 05 (пакет 5) —
    PRE + 19 меток слоя + 21 новый md (40 всего: 26 slide + 14 fragment); 06 (пакет 6) — PRE + 18 меток слоя (все slide) +
    25 новых md (9 slide + 16 fragment; 43 всего: 27 slide + 16 fragment)."""
    # VIS-20: помеченных ячеек — 02: 53, 16: 36 (контроль счётчиков VIS-99); VIS-26: 16 — 38
    import importlib.util as _ilu
    _sp = _ilu.spec_from_file_location('vis09f_for_vis08a', str(TESTS / 'test_VIS09f.py'))
    _mod = _ilu.module_from_spec(_sp)
    _sp.loader.exec_module(_mod)
    new16 = list(_mod.VIS20_NEW_16)
    problems = []
    if key in ('02', '16'):
        if key == '16':
            # VIS-20: 13 новых ячеек 16 вне ядра (не в INSERTED_CELL_IDS) — из проекции их исключаем отдельно
            skip16 = set(new16)
            cur_cells = [c for c in cur['cells'] if ai._cell_id(c) not in skip16]
            cur_proj = ai._base_pos_cells({**cur, 'cells': cur_cells}, key)
        else:
            cur_proj = ai._base_pos_cells(cur, key)
        pre_proj = ai._base_pos_cells(pre, key)
        if len(cur_proj) != len(pre_proj):
            return [f'{key}: проекции {len(cur_proj)} != {len(pre_proj)}']
        exp = [((c or {}).get('metadata') or {}).get('slideshow') for c in pre_proj]
        pos = {ai._cell_id(c): i for i, c in enumerate(pre_proj) if c and ai._cell_id(c)}
        marks = (('ux2SehMCKRT6', 'fragment'), ('ZM2mdk8vdkwn', 'fragment'), ('0TbNDT6sd4LV', 'fragment')) \
            if key == '02' else (('ObB5JDRHXL_Z', 'fragment'),)
        for cid, role in marks:
            if cid not in pos:
                problems.append(f'{key}: нет ячейки {cid} в PRE')
            else:
                exp[pos[cid]] = {'slide_type': role}
        if key == '02':
            new25_ids = (set(ai._pinned_vis09f_new_cells(key)) | set(ai._pinned_vis20_new_cells(key))
                         | set(ai._pinned_vis25_new_cells(key)))
            for (k, rid), rec in ai.PINNED_EDITS_VIS25['marks'].items():
                if rid in new25_ids:
                    continue   # новая ячейка — проверяется отдельно ниже
                if rid not in pos:
                    problems.append(f'{key}: нет ячейки {rid} в PRE')
                else:
                    exp[pos[rid]] = rec.get('slideshow')   # VIS-25: 2 slide, 4 fragment, 15 снятых
            # VIS-30: slideshow снят с 24 восстановленных оригиналов (их метки переехали в клоны vis30-02-t-*)
            v30rids = {rid for (k, rid) in ai.PINNED_EDITS_VIS30['cells'] if k == key}
            for i, p in enumerate(pre_proj):
                rid_i = ai._cell_id(p) if p and ai._cell_id(p) else None
                if rid_i is None:
                    # ячейка без id в PRE: ключи VIS-30 — c102/c110 (VIS-09F дал metadata.id) или #i
                    for cand in (f'c{i}', f'#{i}'):
                        if cand in v30rids:
                            rid_i = cand
                            break
                if rid_i in v30rids:
                    exp[i] = None
        got = [((c or {}).get('metadata') or {}).get('slideshow') for c in cur_proj]
        if got != exp:
            problems.append(f'{key}: карта slideshow не равна PRE + VIS-09F + VIS-20 + VIS-25')
        if key == '02':
            new = dict(ai._pinned_vis09f_new_cells(key))
            new.update({cid: rec for cid, rec in ai._pinned_vis20_new_cells(key).items()})
            for cid, rec in ai._pinned_vis25_new_cells(key).items():
                new[cid] = {'metadata': rec['metadata']}
            for cid in list(new):
                mrec = ai.PINNED_EDITS_VIS25['marks'].get((key, cid))
                if mrec is not None:
                    new[cid] = {'metadata': {'slideshow': mrec.get('slideshow')}}
        else:
            new = {'b10d-estimate-res-md-2': {'metadata': {'slideshow': {'slide_type': 'fragment'}}}}
            new.update({cid: {'metadata': {'slideshow': {'slide_type': 'fragment'}}}
                        for cid in new16})
            for cid, rec in ai._pinned_vis26_new_cells(key).items():
                new[cid] = {'metadata': {'slideshow': rec['metadata']['slideshow']}}
        for cid, rec in new.items():
            hits = [c for c in cur['cells'] if ai._cell_id(c) == cid]
            if len(hits) != 1:
                problems.append(f'{key}: новой ячейки {cid} нет/дубль')
            elif (hits[0].get('metadata') or {}).get('slideshow') != rec['metadata']['slideshow']:
                cl = [c for c in cur['cells'] if ai._cell_id(c) == 'vis30-02-t-' + cid] if key == '02' else []
                want_cl = (ai.PINNED_EDITS_VIS30['new'].get((key, 'vis30-02-t-' + cid)) or {}).get('metadata', {}) \
                    .get('slideshow') or {**rec['metadata']['slideshow'], 'only': True}
                if cl and (hits[0].get('metadata') or {}).get('slideshow') is None \
                        and (cl[0].get('metadata') or {}).get('slideshow') == want_cl:
                    continue   # VIS-30: тезис переехал в клон (роль + only), оригинал восстановлен к базе
                problems.append(f'{key}: slideshow новой ячейки {cid} не совпадает с записью')
        marked = sum(1 for c in cur['cells'] if (c.get('metadata') or {}).get('slideshow'))
        want = 64 if key == '02' else 38
        if marked != want:
            problems.append(f'{key}: помеченных ячеек {marked}, ожидалось {want}')
        return problems
    if key in ('01', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'):
        # VIS-26 (пакет 1 — 01; пакет 3 — 03, ядро; пакет 4 — 04; пакет 5 — 05; пакет 6 — 06): метки metadata.slideshow существующих ячеек
        # (см. PINNED_EDITS_VIS26['marks']); новые ячейки — сверяются с записью new ниже.
        cur_proj = ai._base_pos_cells(cur, key)
        pre_proj = ai._base_pos_cells(pre, key)
        if len(cur_proj) != len(pre_proj):
            return [f'{key}: проекции {len(cur_proj)} != {len(pre_proj)}']
        exp = [((c or {}).get('metadata') or {}).get('slideshow') for c in pre_proj]
        for i, p in enumerate(pre_proj):
            rid = ai._cell_id(p) if p and ai._cell_id(p) else f'#{i}'
            rec = ai.PINNED_EDITS_VIS26['marks'].get((key, rid))
            if rec is not None:
                exp[i] = rec.get('slideshow')
        got = [((c or {}).get('metadata') or {}).get('slideshow') for c in cur_proj]
        if got != exp:
            problems.append(f'{key}: карта slideshow не равна PRE + VIS-26')
        for cid, rec in ai._pinned_vis26_new_cells(key).items():
            hits = [c for c in cur['cells'] if ai._cell_id(c) == cid]
            if len(hits) != 1:
                problems.append(f'{key}: новой ячейки {cid} нет/дубль')
            elif (hits[0].get('metadata') or {}).get('slideshow') != rec['metadata']['slideshow']:
                problems.append(f'{key}: slideshow новой ячейки {cid} не совпадает с записью')
        # ячейки вне проекции (записанные в INSERTED_CELL_IDS слоёв, но не VIS-26: ENV-67, VIS-07 и т.п.) не должны
        # менять slideshow относительно PRE (обычно его нет); новые VIS-26 проверены выше
        proj_ids = {ai._cell_id(c) for c in cur_proj if c and ai._cell_id(c)}
        pre_by_id = {ai._cell_id(c): c for c in pre['cells'] if ai._cell_id(c)}
        vis26_new = set(ai._pinned_vis26_new_cells(key))
        for c in cur['cells']:
            cid = ai._cell_id(c)
            if not cid or cid in proj_ids or cid in vis26_new:
                continue
            pcell = pre_by_id.get(cid)
            want = ((pcell or {}).get('metadata') or {}).get('slideshow')
            if (c.get('metadata') or {}).get('slideshow') != want:
                problems.append(f'{key}: лишняя метка slideshow у ячейки {cid} вне базы и слоя VIS-26')
        return problems
    if key in KEYS:
        cur_proj = ai._base_pos_cells(cur, key)
        pre_proj = ai._base_pos_cells(pre, key)
        if len(cur_proj) != len(pre_proj):
            problems.append(f'{key}: проекции не равны')
        elif [((c or {}).get('metadata') or {}).get('slideshow') for c in cur_proj] != \
                [((c or {}).get('metadata') or {}).get('slideshow') for c in pre_proj]:
            problems.append(f'{key}: slideshow изменён')
    elif [(c.get('metadata') or {}).get('slideshow') for c in cur['cells']] != \
            [(c.get('metadata') or {}).get('slideshow') for c in pre['cells']]:
        problems.append(f'{key}: slideshow изменён')
    return problems


def test_inv_vis99_slideshow_unchanged():
    """VIS-99 (f2): metadata.slideshow не-пилотов байт-равен PRE; 02 — PRE + роли VIS09F (3 fragment + 2 slide = 44),
    16 — PRE + ObB5JDRHXL_Z fragment + b10d-estimate-res-md-2 slide = 23; VIS-26: 01 — PRE + 24 метки слоя (52 всего),
    03 — PRE + 21 метка слоя + 25 новых md (46 всего: 40 slide + 6 fragment); 04 — PRE + 13 меток слоя + 22 новых
    md (35 всего: 23 slide + 12 fragment); 05 — PRE + 19 меток слоя + 21 новый md (40 всего: 26 slide + 14 fragment);
    06 — PRE + 18 меток слоя + 25 новых md (43 всего: 27 slide + 16 fragment)."""
    ai = _load_ai()
    notebooks = _all_notebooks()
    assert len(notebooks) == 24, len(notebooks)
    for path in notebooks:
        rel = path.relative_to(ROOT).as_posix()
        cur = _load_nb(path)
        pre_raw = _show(PRE, rel)
        assert pre_raw is not None, rel
        pre = json.loads(pre_raw.decode('utf-8'))
        key = path.parent.name.split('.', 1)[0]
        assert _vis99_slideshow_problems(cur, pre, key, ai) == [], (key, _vis99_slideshow_problems(cur, pre, key, ai))
    nb01 = _load_nb(_nb_path('01'))
    assert _vis99_slideshow_problems(nb01, _pre_nb('01'), '01', ai) == []
    assert sum(1 for c in nb01['cells'] if (c.get('metadata') or {}).get('slideshow')) == 52   # VIS-26: 24 старых + 28 новых
    nb02 = _load_nb(_nb_path('02'))
    assert sum(1 for c in nb02['cells'] if (c.get('metadata') or {}).get('slideshow')) == 64
    nb16, pre16 = _load_nb(_nb_path('16')), _pre_nb('16')
    assert _vis99_slideshow_problems(nb16, pre16, '16', ai) == []
    assert sum(1 for c in nb16['cells'] if (c.get('metadata') or {}).get('slideshow')) == 38
    assert any(ai._cell_id(c) == 'uXne4pn7mQgA-2' for c in nb02['cells'])
    assert any(ai._cell_id(c) == 'b10d-estimate-res-md-2' for c in nb16['cells'])
    # VIS-26 (пакет 3, лекция 03, ядро): 46 меток = 21 существующая (15 slide + 6 fragment) + 25 новых md (slide)
    nb03, pre03 = _load_nb(_nb_path('03')), _pre_nb('03')
    assert _vis99_slideshow_problems(nb03, pre03, '03', ai) == []
    assert sum(1 for c in nb03['cells'] if (c.get('metadata') or {}).get('slideshow')) == 46
    assert sum(1 for c in nb03['cells']
               if ((c.get('metadata') or {}).get('slideshow') or {}).get('slide_type') == 'slide') == 40
    assert any(ai._cell_id(c) == 'vis26-03-roles' for c in nb03['cells'])
    # VIS-26 (пакет 4, лекция 04): 35 меток = 13 существующих (все slide) + 22 новых md (10 slide + 12 fragment)
    nb04, pre04 = _load_nb(_nb_path('04')), _pre_nb('04')
    assert _vis99_slideshow_problems(nb04, pre04, '04', ai) == []
    assert sum(1 for c in nb04['cells'] if (c.get('metadata') or {}).get('slideshow')) == 35
    assert sum(1 for c in nb04['cells']
               if ((c.get('metadata') or {}).get('slideshow') or {}).get('slide_type') == 'slide') == 23
    assert sum(1 for c in nb04['cells']
               if ((c.get('metadata') or {}).get('slideshow') or {}).get('slide_type') == 'fragment') == 12
    assert any(ai._cell_id(c) == 'vis26-04-task' for c in nb04['cells'])
    # VIS-26 (пакет 5, лекция 05): 40 меток = 19 существующих (17 slide + 2 fragment) + 21 новых md (9 slide + 12 fragment)
    nb05, pre05 = _load_nb(_nb_path('05')), _pre_nb('05')
    assert _vis99_slideshow_problems(nb05, pre05, '05', ai) == []
    assert sum(1 for c in nb05['cells'] if (c.get('metadata') or {}).get('slideshow')) == 40
    assert sum(1 for c in nb05['cells']
               if ((c.get('metadata') or {}).get('slideshow') or {}).get('slide_type') == 'slide') == 26
    assert sum(1 for c in nb05['cells']
               if ((c.get('metadata') or {}).get('slideshow') or {}).get('slide_type') == 'fragment') == 14
    assert any(ai._cell_id(c) == 'vis26-05-why' for c in nb05['cells'])
    # VIS-26 (пакет 6, лекция 06): 43 метки = 18 существующих (все slide) + 25 новых md (9 slide + 16 fragment)
    nb06, pre06 = _load_nb(_nb_path('06')), _pre_nb('06')
    assert _vis99_slideshow_problems(nb06, pre06, '06', ai) == []
    assert sum(1 for c in nb06['cells'] if (c.get('metadata') or {}).get('slideshow')) == 43
    assert sum(1 for c in nb06['cells']
               if ((c.get('metadata') or {}).get('slideshow') or {}).get('slide_type') == 'slide') == 27
    assert sum(1 for c in nb06['cells']
               if ((c.get('metadata') or {}).get('slideshow') or {}).get('slide_type') == 'fragment') == 16
    assert any(ai._cell_id(c) == 'vis26-06-part1' for c in nb06['cells'])
    # VIS-26 (пакет 7, лекция 07 — ядро ADR_CORE): 33 метки = 14 существующих (все slide) + 19 новых md (7 slide + 12 fragment)
    nb07, pre07 = _load_nb(_nb_path('07')), _pre_nb('07')
    assert _vis99_slideshow_problems(nb07, pre07, '07', ai) == []
    assert sum(1 for c in nb07['cells'] if (c.get('metadata') or {}).get('slideshow')) == 33
    assert sum(1 for c in nb07['cells']
               if ((c.get('metadata') or {}).get('slideshow') or {}).get('slide_type') == 'slide') == 21
    assert sum(1 for c in nb07['cells']
               if ((c.get('metadata') or {}).get('slideshow') or {}).get('slide_type') == 'fragment') == 12
    assert sum(1 for c in nb07['cells']
               if ((c.get('metadata') or {}).get('slideshow') or {}).get('only') is True) == 19
    assert any(ai._cell_id(c) == 'vis26-07-classic' for c in nb07['cells'])
    # VIS-26 (пакет 9, лекция 09 — не ядро): 18 меток = 9 существующих (все slide) + 9 новых md (2 slide + 7 fragment)
    nb09, pre09 = _load_nb(_nb_path('09')), _pre_nb('09')
    assert _vis99_slideshow_problems(nb09, pre09, '09', ai) == []
    assert sum(1 for c in nb09['cells'] if (c.get('metadata') or {}).get('slideshow')) == 18
    assert sum(1 for c in nb09['cells']
               if ((c.get('metadata') or {}).get('slideshow') or {}).get('slide_type') == 'slide') == 11
    assert sum(1 for c in nb09['cells']
               if ((c.get('metadata') or {}).get('slideshow') or {}).get('slide_type') == 'fragment') == 7
    assert sum(1 for c in nb09['cells']
               if ((c.get('metadata') or {}).get('slideshow') or {}).get('only') is True) == 9
    assert any(ai._cell_id(c) == 'vis26-09-compare' for c in nb09['cells'])
    # VIS-26 (пакет 10, лекция 10 — не ядро): 25 меток = 11 существующих (все slide) + 14 новых md (5 slide + 9 fragment)
    nb10, pre10 = _load_nb(_nb_path('10')), _pre_nb('10')
    assert _vis99_slideshow_problems(nb10, pre10, '10', ai) == []
    assert sum(1 for c in nb10['cells'] if (c.get('metadata') or {}).get('slideshow')) == 25
    assert sum(1 for c in nb10['cells']
               if ((c.get('metadata') or {}).get('slideshow') or {}).get('slide_type') == 'slide') == 16
    assert sum(1 for c in nb10['cells']
               if ((c.get('metadata') or {}).get('slideshow') or {}).get('slide_type') == 'fragment') == 9
    assert sum(1 for c in nb10['cells']
               if ((c.get('metadata') or {}).get('slideshow') or {}).get('only') is True) == 14
    assert any(ai._cell_id(c) == 'vis26-10-cp' for c in nb10['cells'])
    # VIS-26 (пакет 12, лекция 12 — ядро): 17 меток = 8 существующих (все slide) + 9 новых md (6 slide + 3 fragment)
    nb12, pre12 = _load_nb(_nb_path('12')), _pre_nb('12')
    assert _vis99_slideshow_problems(nb12, pre12, '12', ai) == []
    assert sum(1 for c in nb12['cells'] if (c.get('metadata') or {}).get('slideshow')) == 17
    assert sum(1 for c in nb12['cells']
               if ((c.get('metadata') or {}).get('slideshow') or {}).get('slide_type') == 'slide') == 14
    assert sum(1 for c in nb12['cells']
               if ((c.get('metadata') or {}).get('slideshow') or {}).get('slide_type') == 'fragment') == 3
    assert sum(1 for c in nb12['cells']
               if ((c.get('metadata') or {}).get('slideshow') or {}).get('only') is True) == 9
    assert any(ai._cell_id(c) == 'vis26-12-analyze' for c in nb12['cells'])
    # VIS-26 (пакет 13, лекция 13 — не ядро): 27 меток = 10 существующих (все slide) + 17 новых md (9 slide + 8 fragment)
    nb13, pre13 = _load_nb(_nb_path('13')), _pre_nb('13')
    assert _vis99_slideshow_problems(nb13, pre13, '13', ai) == []
    assert sum(1 for c in nb13['cells'] if (c.get('metadata') or {}).get('slideshow')) == 27
    assert sum(1 for c in nb13['cells']
               if ((c.get('metadata') or {}).get('slideshow') or {}).get('slide_type') == 'slide') == 19
    assert sum(1 for c in nb13['cells']
               if ((c.get('metadata') or {}).get('slideshow') or {}).get('slide_type') == 'fragment') == 8
    assert sum(1 for c in nb13['cells']
               if ((c.get('metadata') or {}).get('slideshow') or {}).get('only') is True) == 17
    assert any(ai._cell_id(c) == 'vis26-13-conclusion' for c in nb13['cells'])
    # VIS-26 (пакет 14, лекция 14 — не ядро): 29 меток = 11 существующих (все slide) + 18 новых md (8 slide + 10 fragment)
    nb14, pre14 = _load_nb(_nb_path('14')), _pre_nb('14')
    assert _vis99_slideshow_problems(nb14, pre14, '14', ai) == []
    assert sum(1 for c in nb14['cells'] if (c.get('metadata') or {}).get('slideshow')) == 29
    assert sum(1 for c in nb14['cells']
               if ((c.get('metadata') or {}).get('slideshow') or {}).get('slide_type') == 'slide') == 19
    assert sum(1 for c in nb14['cells']
               if ((c.get('metadata') or {}).get('slideshow') or {}).get('slide_type') == 'fragment') == 10
    assert sum(1 for c in nb14['cells']
               if ((c.get('metadata') or {}).get('slideshow') or {}).get('only') is True) == 18
    assert any(ai._cell_id(c) == 'vis26-14-conclusion' for c in nb14['cells'])


def test_inv_vis99_detector_changed_slideshow_caught():
    """VIS-99, детектор: изменённая роль slideshow (E2tV7JY0ibGs) и лишняя/подменённая метка новой ячейки — красные."""
    ai = _load_ai()
    nb = _load_nb(_nb_path('02'))
    pre = _pre_nb('02')
    assert _vis99_slideshow_problems(nb, pre, '02', ai) == []
    bad = copy.deepcopy(nb)
    cell = next(c for c in bad['cells'] if _cid(c) == 'E2tV7JY0ibGs')
    cell['metadata']['slideshow'] = {'slide_type': 'slide'}
    assert _vis99_slideshow_problems(bad, pre, '02', ai)
    bad = copy.deepcopy(nb)
    cell = next(c for c in bad['cells'] if _cid(c) == 'uXne4pn7mQgA-2')
    cell['metadata']['slideshow'] = {'slide_type': 'slide'}   # VIS-25: роль fragment — текущая
    assert _vis99_slideshow_problems(bad, pre, '02', ai)
    nb16, pre16 = _load_nb(_nb_path('16')), _pre_nb('16')
    assert _vis99_slideshow_problems(nb16, pre16, '16', ai) == []
    bad16 = copy.deepcopy(nb16)
    cell = next(c for c in bad16['cells'] if _cid(c) == 'b10d-estimate-res-md-2')
    cell['metadata']['slideshow'] = {'slide_type': 'slide'}
    assert _vis99_slideshow_problems(bad16, pre16, '16', ai)
    # VIS-26 (пакет 3): 03 — изменённая роль существующей метки и лишняя метка нового тезиса → красные
    nb03, pre03 = _load_nb(_nb_path('03')), _pre_nb('03')
    assert _vis99_slideshow_problems(nb03, pre03, '03', ai) == []
    bad03 = copy.deepcopy(nb03)
    cell = next(c for c in bad03['cells'] if _cid(c) == 'gen012')
    cell['metadata']['slideshow'] = {'slide_type': 'slide'}
    assert _vis99_slideshow_problems(bad03, pre03, '03', ai), 'VIS-99: роль gen012 03 не поймана'
    bad03 = copy.deepcopy(nb03)
    cell = next(c for c in bad03['cells'] if _cid(c) == 'vis26-03-roles')
    cell['metadata']['slideshow'] = {'slide_type': 'fragment'}
    assert _vis99_slideshow_problems(bad03, pre03, '03', ai), 'VIS-99: роль нового тезиса 03 не поймана'
    bad03 = copy.deepcopy(nb03)
    cell = next(c for c in bad03['cells'] if _cid(c) == 'gen065')
    cell['metadata']['slideshow'] = {'slide_type': 'slide'}
    assert _vis99_slideshow_problems(bad03, pre03, '03', ai), 'VIS-99: лишняя метка gen065 03 не поймана'
    # VIS-26 (пакет 4): 04 — изменённая роль существующей метки (zBbI-EN60bQ-), роль нового тезиса, лишняя метка
    # (c39/c76 — id-less, проверяем по позиции новой нумерации через дефолтную метку) → красные
    nb04, pre04 = _load_nb(_nb_path('04')), _pre_nb('04')
    assert _vis99_slideshow_problems(nb04, pre04, '04', ai) == []
    bad04 = copy.deepcopy(nb04)
    cell = next(c for c in bad04['cells'] if _cid(c) == 'zBbI-EN60bQ-')
    cell['metadata']['slideshow'] = {'slide_type': 'fragment'}
    assert _vis99_slideshow_problems(bad04, pre04, '04', ai), 'VIS-99: роль zBbI-EN60bQ- 04 не поймана'
    bad04 = copy.deepcopy(nb04)
    cell = next(c for c in bad04['cells'] if _cid(c) == 'vis26-04-task')
    cell['metadata']['slideshow'] = {'slide_type': 'slide'}
    assert _vis99_slideshow_problems(bad04, pre04, '04', ai), 'VIS-99: роль нового тезиса 04 не поймана'
    bad04 = copy.deepcopy(nb04)
    bad04['cells'][48]['metadata']['slideshow'] = {'slide_type': 'slide'}   # c39 — id-less, в колоду не входит
    assert _vis99_slideshow_problems(bad04, pre04, '04', ai), 'VIS-99: лишняя метка c39 04 не поймана'
    bad04 = copy.deepcopy(nb04)
    bad04['cells'][98]['metadata']['slideshow'] = {'slide_type': 'slide'}   # c76 — id-less, в колоду не входит
    assert _vis99_slideshow_problems(bad04, pre04, '04', ai), 'VIS-99: лишняя метка c76 04 не поймана'
    # VIS-26 (пакет 5): 05 — изменённая роль существующей метки (31764c596b11), роль нового тезиса (vis26-05-why),
    # лишняя метка служебной (v6-05-plot-rates-key) → красные
    nb05, pre05 = _load_nb(_nb_path('05')), _pre_nb('05')
    assert _vis99_slideshow_problems(nb05, pre05, '05', ai) == []
    bad05 = copy.deepcopy(nb05)
    cell = next(c for c in bad05['cells'] if _cid(c) == '31764c596b11')
    cell['metadata']['slideshow'] = {'slide_type': 'fragment'}
    assert _vis99_slideshow_problems(bad05, pre05, '05', ai), 'VIS-99: роль 31764c596b11 05 не поймана'
    bad05 = copy.deepcopy(nb05)
    cell = next(c for c in bad05['cells'] if _cid(c) == 'vis26-05-why')
    cell['metadata']['slideshow'] = {'slide_type': 'slide'}
    assert _vis99_slideshow_problems(bad05, pre05, '05', ai), 'VIS-99: роль нового тезиса 05 не поймана'
    bad05 = copy.deepcopy(nb05)
    cell = next(c for c in bad05['cells'] if _cid(c) == 'v6-05-plot-rates-key')
    cell['metadata']['slideshow'] = {'slide_type': 'slide'}
    assert _vis99_slideshow_problems(bad05, pre05, '05', ai), 'VIS-99: лишняя метка v6-05-plot-rates-key 05 не поймана'
    # VIS-26 (пакет 6): 06 — изменённая роль существующей метки (KcBAScD7_CiB), роль нового тезиса (vis26-06-part1),
    # лишняя метка служебной setup/l06-sources → красные
    nb06, pre06 = _load_nb(_nb_path('06')), _pre_nb('06')
    assert _vis99_slideshow_problems(nb06, pre06, '06', ai) == []
    bad06 = copy.deepcopy(nb06)
    cell = next(c for c in bad06['cells'] if _cid(c) == 'KcBAScD7_CiB')
    cell['metadata']['slideshow'] = {'slide_type': 'fragment'}
    assert _vis99_slideshow_problems(bad06, pre06, '06', ai), 'VIS-99: роль KcBAScD7_CiB 06 не поймана'
    bad06 = copy.deepcopy(nb06)
    cell = next(c for c in bad06['cells'] if _cid(c) == 'vis26-06-part1')
    cell['metadata']['slideshow'] = {'slide_type': 'fragment'}
    assert _vis99_slideshow_problems(bad06, pre06, '06', ai), 'VIS-99: роль нового тезиса 06 не поймана'
    bad06 = copy.deepcopy(nb06)
    cell = next(c for c in bad06['cells'] if _cid(c) == 'setup')
    cell['metadata']['slideshow'] = {'slide_type': 'slide'}
    assert _vis99_slideshow_problems(bad06, pre06, '06', ai), 'VIS-99: лишняя метка setup 06 не поймана'
    bad06 = copy.deepcopy(nb06)
    cell = next(c for c in bad06['cells'] if _cid(c) == 'l06-sources')
    cell['metadata']['slideshow'] = {'slide_type': 'slide'}
    assert _vis99_slideshow_problems(bad06, pre06, '06', ai), 'VIS-99: лишняя метка l06-sources 06 не поймана'
    # VIS-26 (пакет 9): 09 — изменённая роль существующей метки (p1), роль нового тезиса (vis26-09-compare),
    # лишняя метка служебной (2KrY1cUtOPUB) → красные
    nb09, pre09 = _load_nb(_nb_path('09')), _pre_nb('09')
    assert _vis99_slideshow_problems(nb09, pre09, '09', ai) == []
    bad09 = copy.deepcopy(nb09)
    cell = next(c for c in bad09['cells'] if _cid(c) == 'p1')
    cell['metadata']['slideshow'] = {'slide_type': 'fragment'}
    assert _vis99_slideshow_problems(bad09, pre09, '09', ai), 'VIS-99: роль p1 09 не поймана'
    bad09 = copy.deepcopy(nb09)
    cell = next(c for c in bad09['cells'] if _cid(c) == 'vis26-09-compare')
    cell['metadata']['slideshow'] = {'slide_type': 'slide', 'only': True}
    assert _vis99_slideshow_problems(bad09, pre09, '09', ai), 'VIS-99: роль нового тезиса 09 не поймана'
    bad09 = copy.deepcopy(nb09)
    cell = next(c for c in bad09['cells'] if _cid(c) == '2KrY1cUtOPUB')
    cell['metadata']['slideshow'] = {'slide_type': 'slide'}
    assert _vis99_slideshow_problems(bad09, pre09, '09', ai), 'VIS-99: лишняя метка 2KrY1cUtOPUB 09 не поймана'
    # VIS-26 (пакет 10): 10 — изменённая роль существующей метки (md-000), роль нового тезиса (vis26-10-cp),
    # лишняя метка служебной (Ta74aL4VNdpM) → красные
    nb10d, pre10d = _load_nb(_nb_path('10')), _pre_nb('10')
    assert _vis99_slideshow_problems(nb10d, pre10d, '10', ai) == []
    bad10 = copy.deepcopy(nb10d)
    cell = next(c for c in bad10['cells'] if _cid(c) == 'md-000')
    cell['metadata']['slideshow'] = {'slide_type': 'fragment'}
    assert _vis99_slideshow_problems(bad10, pre10d, '10', ai), 'VIS-99: роль md-000 10 не поймана'
    bad10 = copy.deepcopy(nb10d)
    cell = next(c for c in bad10['cells'] if _cid(c) == 'vis26-10-cp')
    cell['metadata']['slideshow'] = {'slide_type': 'fragment', 'only': True}
    assert _vis99_slideshow_problems(bad10, pre10d, '10', ai), 'VIS-99: роль нового тезиса 10 не поймана'
    bad10 = copy.deepcopy(nb10d)
    cell = next(c for c in bad10['cells'] if _cid(c) == 'Ta74aL4VNdpM')
    cell['metadata']['slideshow'] = {'slide_type': 'slide'}
    assert _vis99_slideshow_problems(bad10, pre10d, '10', ai), 'VIS-99: лишняя метка Ta74aL4VNdpM 10 не поймана'
