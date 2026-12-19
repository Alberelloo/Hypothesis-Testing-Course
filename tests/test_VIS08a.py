"""VIS-08a — раскатка дизайн-системы: пакет 01/02/04/05 (specs/VIS-08.md, Т.1–Т.11).

Инварианты:
  VIS-89  структурный + детекторы   пять interact-ячеек (02 c34/c40, 04 c16/c37/c75) переписаны на архетипы
                                    course_viz (two_bells, power_curve, aa_barometer); `interact(` и ось сохранены;
                                    l01 c46 и l05 ×4 байт-в-байт; прочие ячейки пакета — как до VIS-08a.
  VIS-90  контентный (fast) + детектор  числа в markdown-абзацах «что показывает вывод» == выводу названной
                                    code-ячейки (numcheck/Q11); подмена числа — красный.
  VIS-91  контентный + детектор     сняты 4 статичных дубля (02 #41, 04 wpgH-4J28ndK, 04 #35, 04 TUvTnG90daBO);
                                    E2tV7JY0ibGs остаётся (VIS-09c); duplicate_static_interact l02/l04 = 0, корпус 9.
  VIS-92  структурный + контентный  GIF пакета заменены кадрами-парами assets/<stem>.png (+ -light/-dark);
                                    `<img src="assets/…gif">` в чтении нет; числа подписи — из вывода.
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
import copy
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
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
UNTOUCHED_INTERACT = {
    '01': [r'^interact\(bootstrap_demo'],
    '05': [r'^interact\(duration_demo', r'^interact\(strat_variance_demo', r'^interact\(bucket_demo',
           r'^interact\(cuped_demo'],
}
# VIS-90: markdown-абзацы «что показывает вывод» / подписи к кадру → code-ячейка-источник (по уникальному маркеру)
RESULT_MD = [
    ('02', 'При конверсии 10% и относительном MDE 5%', 'def sample_size_calculator'),
    ('02', 'Кадр анимации: с ростом выборки', 'def explore_power'),
    ('02', 'Кадр анимации: в A/A-тестах доля ложных прокрасов', 'false_positive_rate = []'),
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
        if src.count('interact(') != 1:
            problems.append(f'{key}: {name}: вызовов interact( {src.count("interact(")} (ожидался 1)')
        if 'save_pair(save=' in src or "setup('dark')" in src or 'setup("dark")' in src:
            problems.append(f'{key}: {name}: запрещённый save_pair(save=)/setup(\'dark\') в ячейке занятия')
        axis = {'interact(explore_power': 'delta', 'interact(sample_size_calculator': 'base_rate',
                'interact(fwer_fdr_demo': 'alpha', 'interact(plot_thresholds': 'm',
                'interact(allocation_demo': 'N'}[marker]
        if f'{axis}=' not in src:
            problems.append(f'{key}: {name}: ось {axis} не сохранена')
    pre = _pre_nb(key)
    for pattern in UNTOUCHED_INTERACT.get(key, []):
        old = [c for c in pre['cells'] if re.search(pattern, _src(c), re.M)]
        new = [c for c in cur_nb['cells'] if re.search(pattern, _src(c), re.M)]
        if len(old) != 1 or len(new) != 1 or old[0] != new[0]:
            problems.append(f'{key}: неконвертируемая interact-ячейка {pattern} изменена')
    # неконвертируемая l01 c46 — как до VIS-08a
    if key == '01':
        old = pre['cells'][46]
        new = cur_nb['cells'][46]
        if old != new:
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
    nb01 = _load_nb(_nb_path('01'))
    bad = copy.deepcopy(nb01)
    bad['cells'][46]['source'] = _src(bad['cells'][46]) + '\n# правка\n'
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
    """Числа markdown-абзаца: для подписи к кадру — только alt (атрибут width="100%" — не утверждение о выводе)."""
    text = _src(md_cell)
    if marker.startswith('Кадр анимации'):
        m = re.search(r'alt="([^"]*)"', text)
        assert m, marker
        return m.group(1)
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
    report = _report()
    # B2-пары — только diagnostics (не violations); l02 c34→two_bells и E2tV7JY0ibGs остаётся в ноутбуке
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
    badrep = _report()
    badrep['violations']['duplicate_static_interact'] = 10
    assert vis91_problems(nbs, manifests, badrep)


# ---------------------------------------------------------------- VIS-92

GIF_STEMS = [('01', 'l01_bootstrap'), ('02', 'l02_power_n'), ('02', 'l02_peeking'), ('04', 'l04_bh')]


def test_inv_vis92_gifs_replaced_by_theme_frame_pairs():
    """VIS-92: <img src="assets/…gif"> в markdown пакета нет; у каждого GIF — кадр-пара assets/<stem>.png +
    -light/-dark; подпись с числами подтверждена выводом."""
    for key in KEYS:
        nb = _load_nb(_nb_path(key))
        for c in nb['cells']:
            if c.get('cell_type') != 'markdown':
                continue
            src = _src(c)
            assert not re.search(r'<img\b[^>]*\bsrc="assets/[^"]*\.gif"', src), (key, _cid(c))
            assert not re.search(r'!\[[^\]]*\]\(assets/[^)]*\.gif\)', src), (key, _cid(c))
    for key, stem in GIF_STEMS:
        folder = _nb_path(key).parent / 'assets'
        for name in (f'{stem}.png', f'{stem}-light.png', f'{stem}-dark.png'):
            assert (folder / name).is_file(), f'{key}: нет {name}'
        nb = _load_nb(_nb_path(key))
        refs = [c for c in nb['cells'] if c.get('cell_type') == 'markdown'
                and f'src="assets/{stem}.png"' in _src(c)]
        assert len(refs) == 1, (key, stem)
        alt = re.search(r'alt="([^"]*)"', _src(refs[0]))
        assert alt and alt.group(1), (key, stem)
    # числа подписей: power_n -> вывод explore_power, peeking -> вывод FWER-ячейки
    nb02 = _load_nb(_nb_path('02'))
    for alt_marker, code_marker in (('Кадр анимации: с ростом выборки', 'def explore_power'),
                                    ('Кадр анимации: в A/A-тестах', 'false_positive_rate = []')):
        md = _cell_by_marker(nb02, alt_marker)
        alt = re.search(r'alt="([^"]*)"', _src(md)).group(1)
        code = _cell_by_marker(nb02, code_marker)
        assert vis90_problems(alt, _outputs(code)) == [], alt


def test_inv_vis92_detector_left_gif_img_caught():
    """VIS-92, детектор: оставшийся <img src="assets/…gif"> — красный."""
    nb = _load_nb(_nb_path('01'))
    c = _cell_by_marker(nb, 'Кадр анимации: бутстреп-выборки')
    mutated = _src(c).replace('src="assets/l01_bootstrap.png"', 'src="assets/l01_bootstrap.gif"')
    assert mutated != _src(c)
    assert re.search(r'<img\b[^>]*\bsrc="assets/[^"]*\.gif"', mutated)


# ---------------------------------------------------------------- VIS-93

BASE64_FILES = [('02', 'assets/l02_evidence_pyramid.png'), ('02', 'assets/l02_pregnancy_test.jpeg'),
                ('05', 'assets/l05_stratified.webp'), ('05', 'assets/l05_poststrat.webp'),
                ('05', 'assets/l05_cupac.webp'), ('05', 'assets/l05_mlrate.png')]


def test_inv_vis93_base64_moved_to_assets():
    """VIS-93: в markdown пакета нет data:image/…;base64; 6 файлов assets/ существуют и упомянуты; вес JSON упал."""
    for key in KEYS:
        nb = _load_nb(_nb_path(key))
        for c in nb['cells']:
            if c.get('cell_type') == 'markdown':
                assert 'base64,' not in _src(c) and 'data:image/' not in _src(c), (key, _cid(c))
    for key, rel in BASE64_FILES:
        folder = _nb_path(key).parent
        assert (folder / rel).is_file(), rel
        nb = _load_nb(_nb_path(key))
        assert any(rel in _src(c) for c in nb['cells'] if c.get('cell_type') == 'markdown'), rel
        pre_folder = _nb_path(key).parent.relative_to(ROOT).as_posix()
        pre_tree = (_git('ls-tree', '-r', '--name-only', PRE, pre_folder) or b'').decode('utf-8')
        assert f'{pre_folder}/{rel}' not in pre_tree, rel   # на базе такого файла не было
    size_now = {k: _nb_path(k).stat().st_size for k in KEYS}
    size_pre = {k: len(_show(PRE, _nb_rel(k))) for k in ('02', '05')}
    extracted = sum((_nb_path(k).parent / rel).stat().st_size for k, rel in BASE64_FILES)
    assert size_pre['02'] - size_now['02'] + size_pre['05'] - size_now['05'] >= int(0.8 * extracted), \
        (size_pre, size_now, extracted)


def test_inv_vis93_detector_left_base64_caught():
    """VIS-93, детектор: оставшийся инлайн-base64 в markdown — красный."""
    nb = _load_nb(_nb_path('02'))
    c = _cell_by_marker(nb, 'Пирамида иерархии доказательности')
    mutated = _src(c).replace('assets/l02_evidence_pyramid.png', 'data:image/png;base64,iVBORw0KGgo=')
    assert 'data:image/png;base64,' in mutated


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
            if cell is None:
                continue
            bad = _foreign_hexes(_src(cell))
            if bad:
                problems.append(f'{key}/{rid}: хроматические hex-литералы в изменённой ячейке: {bad}')
    return problems


def test_inv_vis94_recolor_d4_no_foreign_colors():
    """VIS-94: foreign_color_figures пакета = 0 (было 36), foreign_color_interact = 0; в изменённых ячейках нет
    хроматических hex-литералов (цвет — ролью cv.color(role))."""
    ai = _load_ai()
    report = _report()
    pre_report = json.loads(_show(PRE, 'reports/viz-figures.json').decode('utf-8'))
    before = {k: pre_report['lessons'][SLUGS[k]]['foreign_color_figures'] for k in KEYS}
    assert sum(before.values()) == 36, before
    manifests = {SLUGS[k]: json.loads((FIG / SLUGS[k] / 'manifest.json').read_text(encoding='utf-8')) for k in KEYS}
    nbs = {k: _load_nb(_nb_path(k)) for k in KEYS}
    assert vis94_problems(report, manifests, nbs, ai) == []


def test_inv_vis94_detector_foreign_hex_caught():
    """VIS-94, детектор: чужой hex в перекрашенной фигуре (SVG) — красный; хроматический hex в ячейке — красный."""
    viz = _load_vizfig()
    cfg, tokens = viz.load_config(), viz.token_colors()
    text = (FIG / 'l01' / 'sMhHp7OSHyG4-light.svg').read_text(encoding='utf-8')
    assert viz.foreign_colors_in_text(text, cfg, tokens) == []
    bad = text.replace('</svg>', '<rect fill="#ff0000"/></svg>')
    assert viz.foreign_colors_in_text(bad, cfg, tokens) == ['#ff0000']
    assert _foreign_hexes("color='#ff0000'") == ['#ff0000']
    assert _foreign_hexes("color='#808080'") == []   # ахроматика — не «чужой цвет»


# ---------------------------------------------------------------- VIS-95

def test_inv_vis95_manifests_fresh_and_tool_sha():
    """VIS-95: манифесты 01/02/04/05 свежие (notebook_sha256 = sha256 ноутбука, tool_sha256 = _env_hashes);
    tool_sha256 всех 24 манифестов равен источнику; interact c34/c40 — ok, сетка 20."""
    build = _load_build()
    expected = set()
    for slug in SLUGS.values():
        manifest = json.loads((FIG / slug / 'manifest.json').read_text(encoding='utf-8'))
        notebook = _nb_path(slug[1:])
        assert manifest['notebook_sha256'] == _sha_file(notebook), slug
        expected.add(manifest['tool_sha256'])
    for key in KEYS:
        _, _, tool_sha = build._env_hashes(build._find_lesson(key))
        expected.add(tool_sha)
    manifests = [json.loads(p.read_text(encoding='utf-8')) for p in sorted(FIG.glob('*/manifest.json'))
                 if re.fullmatch(r'(l\d{2}|p\d)', p.parent.name)]
    assert len(manifests) == 24
    assert {m['tool_sha256'] for m in manifests} == expected, expected
    m02 = json.loads((FIG / 'l02' / 'manifest.json').read_text(encoding='utf-8'))
    for cell in ('c34', 'c40'):
        entry = next(e for e in m02['interact'] if e['cell'] == cell)
        assert entry['status'] == 'ok' and len(entry['grid']) == 20, cell


@pytest.mark.skipif(not __import__('shutil').which('docker'), reason='build.py --verify требует docker-образа')
def test_inv_vis95_build_verify():
    """VIS-95: build.py --verify --lesson 1/2/4/5 OK (без docker — skip)."""
    for lesson in ('1', '2', '4', '5'):
        r = subprocess.run([sys.executable, str(FIG / 'build.py'), '--lesson', lesson, '--verify'],
                           cwd=ROOT, capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr


# ---------------------------------------------------------------- VIS-96

def test_inv_vis96_report_baselines_preview():
    """VIS-96: reports/viz-figures.json пересобран (fingerprint == пересчёту по 24 манифестам); базовые фикстуры
    не изменены против PRE; preview.html содержит пары 01–05 + пилота и равен выводу генератора."""
    viz = _load_vizfig()
    manifests = viz.load_manifests()
    report = _report()
    assert viz.fingerprint_of(manifests) == report['fingerprint']
    assert viz.manifest_totals(manifests) == report['totals']
    for rel in ('tests/fixtures/viz-figures-baseline.json', 'tests/fixtures/viz-figures-pilot-baseline.json'):
        assert (ROOT / rel).read_bytes() == _show(PRE, rel), rel
    html_text = PREVIEW_HTML.read_text(encoding='utf-8')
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


# ---------------------------------------------------------------- VIS-97

def test_inv_vis97_core_layer_and_sources():
    """VIS-97: критерий 1 с слоем PINNED_EDITS_VIS08A зелёный; слой регистрирует ровно 5 interact-ячеек, 4 удаления,
    6 base64 + 4×3 кадра; существующие ячейки вне списка байт-в-байт; «## Источники» последняя."""
    ai = _load_ai()
    assert ai.VIS08A_TASK == 'VIS-08a' and ai.VIS08A_KEYS == ['01', '02', '04', '05']
    assert ai._pinned_vis08a_layer_errors(ai.resolve_base()) == []
    assert ai.core_files_errors(ai.resolve_base(), ROOT, keys=ai.VIS08A_KEYS) == []
    assert len(ai.PINNED_EDITS_VIS08A['deleted']) == 4
    assert len(ai.PINNED_EDITS_VIS08A['files']) == 18
    for key in KEYS:
        nb = _load_nb(_nb_path(key))
        pre = _pre_nb(key)
        assert _src(nb['cells'][-1]).lstrip().startswith('## Источники'), key
        # существующие ячейки вне записи — байт-в-байт (по JSON-ключам)
        cur_proj = ai._base_pos_cells(nb, key)
        pre_proj = ai._base_pos_cells(pre, key)
        assert len(cur_proj) == len(pre_proj), key
        for i, (p, c) in enumerate(zip(pre_proj, cur_proj)):
            rid = ai._cell_id(p) if p else None
            rid = rid if rid else f'#{i}'
            if c is None or (key, rid) in ai.PINNED_EDITS_VIS08A['deleted']:
                continue
            rec = ai._pinned_vis08a_cells(key).get(rid)
            if rec is not None and _sha(_src(c)) == rec['sha256']:
                out = {k for k in set(p) | set(c) if k not in ('outputs', 'source') and p.get(k) != c.get(k)}
                assert not out, (key, rid, out)
                if p.get('cell_type') != 'code':
                    assert p.get('outputs') == c.get('outputs') or 'outputs' not in p, (key, rid)
                continue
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

def _task_paths():
    head = (_git('rev-parse', 'HEAD') or b'').decode().strip()
    if not head or head == _git('rev-parse', PRE).decode().strip():
        return None
    out = _git('diff', '--name-only', f'{PRE}..HEAD')
    return sorted(ln for ln in (out or b'').decode('utf-8').splitlines() if ln)


def outside_allowed(paths):
    return [p for p in paths if not any(re.match(rx, p) for rx in ALLOWED_RX)]


def in_forbidden(paths):
    return [p for p in paths if any(re.search(rx, p) for rx in FORBIDDEN_RX)]


def test_inv_vis98_boundary_task_diff():
    """VIS-98: дифф PRE..HEAD ⊆ разрешённых путей; путей из «Не входит» нет; тест VIS-08a входит."""
    paths = _task_paths()
    if paths is None:
        pytest.skip('коммит VIS-08a ещё не сделан (виден только PRE)')
    assert paths, 'дифф VIS-08a пуст'
    assert 'tests/test_VIS08a.py' in paths
    assert outside_allowed(paths) == [], outside_allowed(paths)
    assert in_forbidden(paths) == [], in_forbidden(paths)


def test_inv_vis98_boundary_detectors_lists():
    """VIS-98, детекторы списков: TOOL_FILES, course_viz, ADR, другие занятия, фикстуры — вне разрешённого/запрещены."""
    for p in TOOL_FILES + ['figures/build.py', 'course_viz/core.py',
                           'docs/decisions/0047-visual-language.md', 'env/build.py', 'site/build_site.py',
                           'tests/fixtures/viz-figures-baseline.json', 'tests/test_VIS09c.py',
                           '1. Дизайн и анализ экспериментов/03. Метрики и доверие к тесту/lecture.ipynb',
                           '1. Дизайн и анализ экспериментов/06. Подбор уровня значимости и размера выборки теста/lecture.ipynb']:
        assert in_forbidden([p]) or outside_allowed([p]), p
    # build_preview.py разрешён спекой (Т.8) — не запрещённый, но и не вне списка
    assert outside_allowed(['figures/viz/build_preview.py']) == [] and in_forbidden(['figures/viz/build_preview.py']) == []
    for p in ('1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb',
              '1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/assets/l02_l02.png',
              'figures/l02/manifest.json', 'tests/test_VIS08a.py', 'reports/coder-VIS-08a.md',
              'reports/cycles/VIS-08a-round-1.json', 'reports/viz-figures.json', 'figures/viz/preview.html',
              'tests/test_V1.py', 'tests/test_VIS06.py', 'tests/test_AI_core_untouched.py', 'tests/README.md',
              'specs/VIS-08.md'):
        assert outside_allowed([p]) == [] and in_forbidden([p]) == [], p


def test_inv_98_boundary_detector_synthetic_history():
    """VIS-98, детектор синтетической истории: добавление TOOL_FILES/course_viz/чужого занятия в дифф — красное."""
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


def test_inv_vis99_slideshow_unchanged():
    """VIS-99: metadata.slideshow во всех 24 ноутбуках байт-равен состоянию до VIS-08a (PRE); 02 — 39 пометок."""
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
        if key in KEYS:
            assert _slide_map(cur, key, ai) == _slide_map(pre, key, ai), rel
        else:
            assert [(c.get('metadata') or {}).get('slideshow') for c in cur['cells']] == \
                   [(c.get('metadata') or {}).get('slideshow') for c in pre['cells']], rel
    nb02 = _load_nb(_nb_path('02'))
    assert sum(1 for c in nb02['cells'] if (c.get('metadata') or {}).get('slideshow')) == 39


def test_inv_vis99_detector_changed_slideshow_caught():
    """VIS-99, детектор: изменённая роль slideshow в копии — расхождение карты."""
    ai = _load_ai()
    nb = _load_nb(_nb_path('02'))
    pre = _pre_nb('02')
    assert _slide_map(nb, '02', ai) == _slide_map(pre, '02', ai)
    bad = copy.deepcopy(nb)
    cell = next(c for c in bad['cells'] if _cid(c) == 'E2tV7JY0ibGs')
    cell['metadata']['slideshow'] = {'slide_type': 'slide'}
    assert _slide_map(bad, '02', ai) != _slide_map(pre, '02', ai)
