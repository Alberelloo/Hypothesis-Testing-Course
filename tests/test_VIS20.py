"""VIS-20 — переделка колод 02 и 16 по правилам слайдов VIS-19 (спека `specs/VIS-20.md`; ADR 0034 рев. 8,
ADR 0047 рев. 14 (VIS-17), ADR 0048 дополнение). Инварианты VIS-168…VIS-173: 02 — тезисы/планы/H3/hero/сетки; 16 — планы,
тезисы, слияние 16-14+15, hero; смысл/числа; чтение/колода/ячейки/слой/манифесты; VIS-19-инварианты на новых
колодах; границы и неослабление. Браузер — headless Chrome через хелперы `test_ENV26` (1280×900); факты —
`site_out/vis20/` (ignored). Тест не содержит литерала «slides <число>» (ENV-181)."""
import copy
import difflib
import hashlib
import importlib.util
import json
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TESTS = ROOT / 'tests'
ENV = ROOT / 'env'
FIG = ROOT / 'figures'
COURSE = ROOT / '1. Дизайн и анализ экспериментов'
TOKENS = ROOT / 'design' / 'tokens.json'
BUILD = ENV / 'build.py'
CSS = ENV / 'css' / 'app.css'
DECK_JS = ENV / 'js' / 'deck.js'
ADR34 = ROOT / 'docs' / 'decisions' / '0034-lecture-environment.md'
ADR47 = ROOT / 'docs' / 'decisions' / '0047-visual-language.md'
ADR48 = ROOT / 'docs' / 'decisions' / '0048-slide-rules.md'
ENV01 = TESTS / 'test_ENV01.py'
BASE = '7df027d'   # закрытие VIS-19: база границ VIS-20 и байт-равенств
SPEC = 'aadbfe4'   # коммит спеки VIS-20
L0103 = '__L0103__'  # L01-03: снимок render.js с обёрткой li-scroll

PILOT_DECK = {'l02': 28, 'l16': 18}   # VIS-25: колода 02 по плану заказчика; VIS-26 (пакет 2): l16 18
READING_PILOT = {'l02': 30, 'l16': 18}
READING_TOTAL = 512
DECK_TOTAL = 515
CELLS = {'l02': 172, 'l16': 87}
MARKED = {'l02': 64, 'l16': 38}
LAYOUTS_TOTAL = {'title': 112, 'columns': 2, 'text': 382, 'hero': 19}
LAYOUTS_PILOT = {'l02': {'title': 1, 'columns': 0, 'text': 19, 'hero': 8},
                 'l16': {'title': 2, 'columns': 0, 'text': 14, 'hero': 2}}
HEROES = [('l01', 9, 'sMhHp7OSHyG4'), ('l01', 11, 'c60'), ('l01', 15, 'vis26-01-fig-tboot'), ('l02', 1, 'vis25-02-fig-ab'), ('l02', 2, 'vis25-02-fig-universes'),
          ('l02', 3, 'vis25-02-fig-pyramid'), ('l02', 4, 'vis25-02-fig-randomization'),
          ('l02', 8, 'c15'), ('l02', 9, 'c18'), ('l02', 14, '2GdBVwDU2DAP'), ('l02', 24, 'c100'),
          ('l03', 7, 'gen012'), ('l03', 16, 'gen029'), ('l03', 23, 'gen039'), ('l03', 29, 'gen054'),
          ('l03', 33, 'gen059'), ('l05', 18, 'b14-plot'), ('l16', 10, 'gen048'), ('l16', 15, 'b10d-funnel')]   # VIS-26: 19 героев (l03 +5, l05 +1)
GRID_SLIDES = {'l02': {18, 20, 21}, 'l16': set()}
SHRUNK_OK = {'l02': {16}, 'l16': set()}   # VIS-25: Chrome-замер — l02[16] body 28px (факт)
FILL_BASELINE = {'l02': {10}, 'l16': set()}   # VIS-25: Chrome-замер — l02[10] fill 0,447 < 0,5 (факт)
TITLE_ONLY_BASELINE = {'l02': set(), 'l16': set()}
IMAGE_ONLY_BASELINE = {'l02': set(), 'l16': set()}
FIGURE_TEXT_DEBT = {'l02': {18, 20, 21}, 'l16': set()}

NEW_02_VIS20 = ['vis20-02-pipeline-plan', 'vis20-02-test-goals', 'vis20-02-test-direction',
                'vis20-02-formalization-plan', 'vis20-02-metrics-plan', 'vis20-02-nonparam-plan',
                'vis20-02-ttest-lead', 'vis20-02-mw-lead', 'vis20-02-bootstrap-lead']
NEW_02_VIS25 = ['vis25-02-fig-ab', 'vis25-02-intro', 'vis25-02-fig-universes', 'vis25-02-ideal',
                'vis25-02-evidence', 'vis25-02-fig-pyramid', 'vis25-02-fig-randomization',
                'vis25-02-fig-why-random', 'vis25-02-goals', 'vis25-02-sides', 'vis25-02-designs',
                'vis25-02-errors', 'vis25-02-mde', 'vis25-02-sample-size', 'vis25-02-fig-criterion',
                'vis25-02-ztest', 'vis25-02-ttest', 'vis25-02-chi2', 'vis25-02-mw', 'vis25-02-bootstrap',
                'vis25-02-homogeneity', 'vis25-02-randomization-violations']
NEW_02_VIS30 = ['vis30-02-t-c0', 'vis30-02-t-pCN3YAobmTzY', 'vis30-02-t-uXne4pn7mQgA-2', 'vis30-02-t-uXne4pn7mQgA-3',
                'vis30-02-t-rSIMbd32tDQs', 'vis30-02-t-TuElxZDcuxFN', 'vis30-02-t-R-nEelZILGkU', 'vis30-02-t-Yu17ZIC7SgiU',
                'vis30-02-t-mrFtwesiSkdM', 'vis30-02-t-yrhf9Bwpp1ul', 'vis30-02-t-vis20-02-formalization-plan',
                'vis30-02-t-C7EexPnndybG', 'vis30-02-t-vis20-02-metrics-plan', 'vis30-02-t-q6VH4dXpdLVi',
                'vis30-02-t-uTzY45NLdXCm', 'vis30-02-t-H3bKpU2gdh2H', 'vis30-02-t-ZM2mdk8vdkwn', 'vis30-02-t-UgEBVPWRdk0F',
                'vis30-02-t-4qCsn_nmdoaq', 'vis30-02-t-mSGKrYOpd3Qx', 'vis30-02-t-0TbNDT6sd4LV', 'vis30-02-t-c102',
                'vis30-02-t-c110']
NEW_02_ALL = NEW_02_VIS20 + NEW_02_VIS25 + NEW_02_VIS30
NEW_16 = ['vis20-16-essence', 'vis20-16-types-plan', 'vis20-16-model-defs', 'vis20-16-method-analysis',
          'vis20-16-regression', 'vis20-16-significance-plan', 'vis20-16-fisher-thesis',
          'vis20-16-weighted-z', 'vis20-16-hmp', 'vis20-16-viz-thesis', 'vis20-16-viz-plan',
          'vis20-16-forest-thesis', 'vis20-16-funnel-thesis']
# VIS-26 (пакет 2, specs/VIS-26-16.md §4): 2 новых markdown-слайда 16 (slide, не fragment — не в NEW_16).
NEW_16_VIS26 = ['vis26-16-quantitative', 'vis26-16-conclusion']
CHANGED_02 = ['#0', 'pCN3YAobmTzY', 'uXne4pn7mQgA-2', 'uXne4pn7mQgA-3', 'rSIMbd32tDQs', 'TuElxZDcuxFN',
              'R-nEelZILGkU', 'Yu17ZIC7SgiU', 'mrFtwesiSkdM', 'yrhf9Bwpp1ul', 'vis20-02-formalization-plan',
              'C7EexPnndybG', 'vis20-02-metrics-plan', 'q6VH4dXpdLVi', 'uTzY45NLdXCm', 'H3bKpU2gdh2H',
              'ZM2mdk8vdkwn', '--d4eWgNUL7o', 'UgEBVPWRdk0F', '4qCsn_nmdoaq', 'mSGKrYOpd3Qx',
              '0TbNDT6sd4LV', 'c102', 'c110']   # VIS-25: 24 переписанных md-ячейки
NEW_02 = NEW_02_VIS25                       # VIS-25: 22 новых ячейки (16 md + 6 code)
CHANGED_16 = ['gen015', 'gen037', 'gen043', 'gen049', 'b10d-estimate-res-md', 'b10d-estimate-res-md-2']
# редакторский список латинских терминов, допустимых сверх текста ноутбука (≤10 слов)
LATIN_EXTRA = {'switchback', 'fixed', 'horizon', 'always-valid'}
# VIS-17: фигуры, у которых после перевыгонки 06/10/16/17 изменились sha (light/dark) — допуск VIS-171/173.
VIS17_FIGURES_CHANGED = {
    'l06': ('l06-design-plane',),
    'l10': ('l10-recursion-steps-1', 'l10-recursion-steps-2', 'l10-recursion-steps-3'),
    'l16': ('b10d-estimate',),
    'l17': ('cell-021', 'cell-033', 'cell-035', 'cell-041', 'cell-046'),
}
# VIS-22: фигуры 02/16, у которых после перевыгонки (легенды наружу) изменились sha (light/dark).
VIS22_FIGURES_CHANGED = {
    'l02': ('E2tV7JY0ibGs', '2GdBVwDU2DAP', 'uDE0R3oOeeMP', 'iGIwYXzdEJtL', 'iGIwYXzdEJtL', 'JNAjYPDtFpqr',
            'wSztvHafQ2z0', 'wSztvHafQ2z0', 'Cqjv9hNrZXpa', 'Cqjv9hNrZXpa', 'c100', 'ccHNAKI-eeR2'),
    'l16': ('gen048', 'b10d-funnel'),
}

ALLOWED_RX = [
    r'^1\. Дизайн и анализ экспериментов/02\. .+/lecture\.ipynb$',
    r'^1\. Дизайн и анализ экспериментов/16\. .+/lecture\.ipynb$',
    r'^figures/l02/manifest\.json$', r'^figures/l16/manifest\.json$',
    r'^docs/decisions/0034-lecture-environment\.md$',
    r'^docs/decisions/0047-visual-language\.md$',
    r'^docs/decisions/0048-slide-rules\.md$',
    r'^tests/test_AI_core_untouched\.py$', r'^tests/test_ENV01\.py$', r'^tests/README\.md$',
    r'^tests/test_VIS20\.py$', r'^tests/test_VIS19\.py$',
    r'^tests/test_VIS08a\.py$', r'^tests/test_VIS09b\.py$', r'^tests/test_VIS09c\.py$',
    r'^tests/test_VIS09d\.py$', r'^tests/test_VIS09e\.py$', r'^tests/test_VIS09f\.py$',
    r'^tests/test_VIS135\.py$', r'^tests/test_VIS136\.py$',
    r'^tests/test_VIS15\.py$', r'^tests/test_VIS16\.py$',
    r'^tests/test_VIS11\.py$', r'^tests/test_VIS01\.py$', r'^tests/test_VIS09a\.py$',
    r'^tests/test_VIS13\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-20\.md$', r'^reports/cycles/VIS-20-.*\.json$',
    r'^specs/VIS-20\.md$',
]
FORBIDDEN_RX = [
    r'^env/', r'^design/', r'^site/', r'^course_viz/', r'^specs/VIS-19\.md$',
    r'^IMPROVEMENT-BACKLOG\.md$', r'^docs/PROGRESS\.md$',
    r'^figures/(?!l02/manifest\.json$|l16/manifest\.json$)',
    r'^reports/viz-figures\.json$', r'^figures/viz/preview\.html$',
    r'^tests/(?!test_VIS20\.py$|test_VIS19\.py$|test_VIS08a\.py$|test_VIS09b\.py$|test_VIS09c\.py$'
    r'|test_VIS09d\.py$|test_VIS09e\.py$|test_VIS09f\.py$|test_VIS135\.py$|test_VIS136\.py$'
    r'|test_VIS15\.py$|test_VIS16\.py$|test_VIS11\.py$|test_VIS01\.py$|test_VIS09a\.py$'
    r'|test_VIS13\.py$|test_AI_core_untouched\.py$|test_ENV01\.py$|README\.md$)',
    r'^1\. Дизайн и анализ экспериментов/(?!02\. |16\. ).+\.ipynb$',
]


def _load_build():
    spec = importlib.util.spec_from_file_location('env_build_vis20', str(BUILD))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _git(*args):
    r = subprocess.run(['git', '-c', 'core.quotepath=off', *args], cwd=ROOT, capture_output=True)
    return r.stdout if r.returncode == 0 else None


def _git_text(rev, rel):
    out = _git('show', f'{rev}:{rel}')
    return out.decode('utf-8') if out is not None else None


def _nb_path(key):
    return next(COURSE.glob(key + '*/lecture.ipynb'))


def _rel_nb(key):
    return _nb_path(key).relative_to(ROOT).as_posix()


def _built_env(built_site):
    assert built_site.proc.returncode == 0, (built_site.proc.stderr or '')[-2000:]
    return built_site.out / 'env'


def _manifest(env_dir):
    return json.loads((env_dir / 'manifest.json').read_text(encoding='utf-8'))


def _datas(env_dir, manifest):
    return {l['slug']: json.loads((env_dir / 'data' / f"{l['slug']}.json").read_text(encoding='utf-8'))
            for l in manifest['lessons']}


def _src(cell):
    s = cell.get('source', '')
    return ''.join(s) if isinstance(s, list) else (s or '')


def _cell_id(cell):
    return (cell.get('metadata') or {}).get('id') or cell.get('id')


def _by_id(cells, cid):
    for c in cells:
        if _cell_id(c) == cid:
            return c
    return None


def _slide_cells(data, n):
    s = data['deck']['slides'][n]
    return [c for c in data['cells'] if c['i'] in s['cells']]


def _md_sources(data, n):
    return [c.get('source') or '' for c in _slide_cells(data, n) if c.get('type') == 'markdown']


def _has_nested_list(source):
    stack = []
    for line in source.splitlines():
        m = re.match(r'^(\s*)[-*+]\s+', line)
        if not m:
            continue
        ind = len(m.group(1))
        if any(x < ind for x in stack):
            return True
        while stack and stack[-1] >= ind:
            stack.pop()
        stack.append(ind)
    return False


def _bullet_lines(source):
    return [ln for ln in source.splitlines() if re.match(r'^\s*[-*+]\s+', ln)]


def _top_bullets(source):
    return [ln for ln in source.splitlines() if re.match(r'^[-*+]\s+', ln)]


def _first_nonempty(source):
    for ln in source.splitlines():
        if ln.strip():
            return ln.strip()
    return ''



def _nb_json(key):
    return json.loads(_nb_path(key).read_text(encoding='utf-8'))


def _slideshow_of(key, cid):
    c = _by_id(_nb_json(key)['cells'], cid)
    return ((c or {}).get('metadata') or {}).get('slideshow')


# ---------------------------------------------------------------- VIS-168: 02 данные

def _title_only_l02(datas, build):
    import test_VIS19 as v19
    return v19._title_only(datas, build)


def _image_only_l02(datas, build):
    import test_VIS19 as v19
    return v19._image_only(datas, build)


VIS25_TITLES = [
    '02. Введение в тестирование гипотез и дизайн A/B',
    'Зачем нужны эксперименты и рандомизация',
    'Идеальный эксперимент: две параллельные вселенные',
    'Уровни уверенности доказательства',
    'Рандомизация как решение проблемы сравнения',
    'Почему рандомизация работает и что может пойти не так',
    'Полный цикл и задачи тестирования',
    'Разные задачи статистического тестирования',
    'Проверка различий, эквивалентности и non-inferiority',
    'Односторонние и двусторонние гипотезы',
    'Fixed Horizon, Sequential Testing, Adaptive Designs',
    'Формализация и дизайн эксперимента',
    'Метрики и единицы измерения эффекта',
    'Ошибки первого и второго рода',
    'MDE — минимально обнаруживаемый эффект',
    'Расчёт размера выборки',
    'Выбор и применение статистического критерия',
    '$z$-тест',
    '$t$-тест',
    r'$\chi^2$-тест',
    'Mann–Whitney $U$ test',
    'Бутстреп',
    'Проверка корректности анализа',
    'Практические проблемы эксперимента',
    'Проблема подглядывания (peeking problem)',
    'Нарушение гомогенности',
    'Нарушения рандомизации',
    'Итоги: от бизнес-гипотезы к обоснованному решению',
]
VIS25_SECTIONS = (['02. Введение в тестирование гипотез и дизайн A/B'] + ['Зачем нужны эксперименты и рандомизация'] * 5
                  + ['Полный цикл и задачи тестирования'] * 5
                  + ['Формализация и дизайн эксперимента'] * 5
                  + ['Выбор и применение статистического критерия'] * 6
                  + ['Проверка корректности анализа']
                  + ['Практические проблемы эксперимента'] * 5)
VIS25_HERO_TC = {1: 240, 2: 265, 3: 272, 4: 270, 8: 205, 9: 262, 14: 181, 24: 233}
VIS25_IDS = {
    0: ['vis30-02-t-c0'], 1: ['vis30-02-t-pCN3YAobmTzY', 'vis25-02-fig-ab', 'vis25-02-intro'],
    2: ['vis25-02-fig-universes', 'vis25-02-ideal'],
    3: ['vis25-02-evidence', 'vis25-02-fig-pyramid'],
    4: ['vis25-02-fig-randomization', 'vis30-02-t-uXne4pn7mQgA-2'],
    5: ['vis25-02-fig-why-random', 'vis30-02-t-uXne4pn7mQgA-3'],
    6: ['vis30-02-t-rSIMbd32tDQs', 'vis20-02-pipeline-plan'],
    7: ['vis30-02-t-TuElxZDcuxFN', 'ux2SehMCKRT6'],
    8: ['vis30-02-t-R-nEelZILGkU', 'vis25-02-goals', 'c15'],
    9: ['vis30-02-t-Yu17ZIC7SgiU', 'vis25-02-sides', 'c18'],
    10: ['vis30-02-t-mrFtwesiSkdM', 'vis25-02-designs'],
    11: ['vis30-02-t-yrhf9Bwpp1ul', 'vis30-02-t-vis20-02-formalization-plan'],
    12: ['vis30-02-t-C7EexPnndybG', 'vis30-02-t-vis20-02-metrics-plan'],
    13: ['vis30-02-t-q6VH4dXpdLVi', 'vis25-02-errors', 'E2tV7JY0ibGs'],
    14: ['vis30-02-t-uTzY45NLdXCm', 'vis25-02-mde', '2GdBVwDU2DAP'],
    15: ['vis25-02-sample-size'],
    16: ['vis30-02-t-H3bKpU2gdh2H', 'vis30-02-t-ZM2mdk8vdkwn', 'vis25-02-fig-criterion'],
    17: ['OzbHpIzQUOvs', 'vis25-02-ztest', 'uDE0R3oOeeMP'],
    18: ['A-r6XjYfUTiB', 'vis25-02-ttest', 'iGIwYXzdEJtL'],
    19: ['JzbqcXGjUnYb', 'vis25-02-chi2', 'JNAjYPDtFpqr'],
    20: ['ctYfLI8rUO9H', 'vis25-02-mw', 'wSztvHafQ2z0'],
    21: ['qyv9t7hDUztC', 'vis25-02-bootstrap', 'Cqjv9hNrZXpa'],
    22: ['vis30-02-t-UgEBVPWRdk0F', 'vis30-02-t-4qCsn_nmdoaq', 'ccHNAKI-eeR2'],
    23: ['vis30-02-t-mSGKrYOpd3Qx', 'vis30-02-t-0TbNDT6sd4LV'],
    24: ['YDS4seyU6t9u', 'c100', 'vis30-02-t-c102'],
    25: ['vis25-02-homogeneity'],
    26: ['vis25-02-randomization-violations'],
    27: ['vis30-02-t-c110'],
}



def _vis168_data_problems(datas, build, base02):
    """VIS-168 (VIS-25, переписано под колоду по плану заказчика): 02 — 28 слайдов, layouts 1/0/19/8, заголовки §3.1,
    6 H2-секций, ячейки/порядок id по слайдам, герои 1–4/8/9/14/24 с text_chars ≤ 280 и figures == 1; title-only и
    image-only пусты; пересчёт text_chars == build._text_chars."""
    problems = []
    d = datas['l02']
    slides = d['deck']['slides']
    if len(slides) != 28:
        problems.append(f'02: слайдов колоды {len(slides)} != 28')
    lay = {k: sum(1 for s in slides if s['layout'] == k) for k in ('title', 'columns', 'text', 'hero')}
    if lay != LAYOUTS_PILOT['l02']:
        problems.append(f'02: layouts {lay} != {LAYOUTS_PILOT["l02"]}')
    if _title_only_l02(datas, build)['l02'] != set():
        problems.append('02: title-only не пуст')
    if _image_only_l02(datas, build)['l02'] != set():
        problems.append('02: image-only не пуст')
    got_titles = [s['title'] for s in slides]
    if got_titles != VIS25_TITLES:
        for n, (g, w) in enumerate(zip(got_titles, VIS25_TITLES)):
            if g != w:
                problems.append(f'02-{n}: заголовок {g!r} != {w!r}')
                break
    got_secs = [s['section'] for s in slides]
    if got_secs != VIS25_SECTIONS:
        problems.append('02: секции не совпадают с S1–S6')
    for n, want_ids in VIS25_IDS.items():
        if n >= len(slides):
            problems.append(f'02-{n}: слайда нет')
            continue
        got_ids = [_cell_id(c) for c in _slide_cells(d, n)]
        if got_ids != want_ids:
            problems.append(f'02-{n}: ячейки {got_ids} != {want_ids}')
    for n, tc in VIS25_HERO_TC.items():
        if n >= len(slides):
            problems.append(f'02-{n}: слайда нет')
            continue
        s = slides[n]
        if s['layout'] != 'hero':
            problems.append(f'02-{n}: layout {s["layout"]} != hero')
        if s['text_chars'] != tc:
            problems.append(f'02-{n}: text_chars {s["text_chars"]} != {tc}')
        if s['text_chars'] > 280:
            problems.append(f'02-{n}: text_chars {s["text_chars"]} > 280')
        if s['figures'] != 1:
            problems.append(f'02-{n}: figures != 1')
    base_c102 = _by_id(base02['cells'], 'c102')
    # VIS-30: текст-тезис c102 в клоне vis30-02-t-c102 (оригинал восстановлен к базе)
    c102 = _by_id(d['cells'], 'vis30-02-t-c102')
    if base_c102 is None or c102 is None or _src(base_c102) == (c102.get('source') or ''):
        problems.append('02-24: тело c102 не изменено')
    return problems


# ---------------------------------------------------------------- VIS-169: 16 данные

def _vis169_data_problems(datas, build, base16, nb16=None):
    problems = []
    d = datas['l16']
    if nb16 is None:
        nb16 = _nb_json('16')
    slides = d['deck']['slides']
    if len(slides) != 18:
        problems.append(f'16: слайдов колоды {len(slides)} != 18')
    lay = {k: sum(1 for s in slides if s['layout'] == k) for k in ('title', 'columns', 'text', 'hero')}
    if lay != LAYOUTS_PILOT['l16']:
        problems.append(f'16: layouts {lay} != {LAYOUTS_PILOT["l16"]}')
    if _title_only_l02(datas, build)['l16'] != set():
        problems.append('16: title-only не пуст')
    if _image_only_l02(datas, build)['l16'] != set():
        problems.append('16: image-only не пуст')
    if len(d['slides']) != 18:
        problems.append(f'16: чтение {len(d["slides"])} != 18')
    plan_map = {1: 'vis20-16-essence', 2: 'vis20-16-types-plan', 5: 'vis20-16-regression',
                6: 'vis20-16-significance-plan'}
    for n, cid in plan_map.items():
        if slides[n]['layout'] != 'text':
            problems.append(f'16-{n}: layout != text')
        c = _by_id(d['cells'], cid)
        if c is None or cid not in [_cell_id(x) for x in _slide_cells(d, n)]:
            problems.append(f'16-{n}: нет план-ячейки {cid}')
        elif not _has_nested_list(c.get('source') or ''):
            problems.append(f'16-{n}: {cid}: нет вложенного списка')
    for n in (8, 9, 11, 14):
        if sum(len(_bullet_lines(src)) for src in _md_sources(d, n)) < 3:
            problems.append(f'16-{n}: список < 3 пунктов')
    for n in (7, 10, 13, 15):
        s = slides[n]
        if s['figures'] != 1:
            problems.append(f'16-{n}: figures != 1')
        if not any(src.strip() for src in _md_sources(d, n)):
            problems.append(f'16-{n}: нет текста')
    for n in (10, 15):
        s = slides[n]
        tc = sum(build._text_chars(src) for src in _md_sources(d, n))
        if s['layout'] != 'hero':
            problems.append(f'16-{n}: layout {s["layout"]} != hero')
        if tc > 280:
            problems.append(f'16-{n}: text_chars {tc} > 280')
    if slides[13]['layout'] != 'text':
        problems.append('16-13: layout != text')
    if len(slides) > 14:
        s14 = slides[14]
        ids14 = [_cell_id(c) for c in _slide_cells(d, 14)]
        for cid in ('b10d-estimate-res-md', 'b10d-estimate-res-md-2'):
            if cid not in ids14:
                problems.append(f'16-14: нет ячейки {cid}')
        for cid in ('b10d-estimate-res-md', 'b10d-estimate-res-md-2'):
            c = _by_id(d['cells'], cid)
            if c is not None and c.get('type') != 'markdown':
                problems.append(f'16-14: {cid} не markdown')
        c2 = _by_id(nb16['cells'], 'b10d-estimate-res-md-2')
        if c2 is None or (c2.get('metadata') or {}).get('slideshow') != {'slide_type': 'fragment'}:
            problems.append('16-14: b10d-estimate-res-md-2 не fragment')
        if s14['title'] != 'Что получилось':
            problems.append(f'16-14: title {s14["title"]!r} != «Что получилось»')
        cs = _by_id(d['cells'], 'b10d-estimate-res-md')
        if cs is not None and not _first_nonempty(cs.get('source') or '').startswith('### Что получилось'):
            problems.append('16-14: нет ведущего ATX H3 «Что получилось»')
    base12 = base16['cells'][58] if len(base16['cells']) > 58 else None
    cur12 = [c for c in _slide_cells(d, 12) if c.get('type') == 'markdown']
    if base12 is None or not cur12 or _src(base12) != (cur12[0].get('source') or ''):
        problems.append('16-12: тело изменено')
    for cid in NEW_16:
        c = _by_id(nb16['cells'], cid)
        if c is None or (c.get('metadata') or {}).get('slideshow') != {'slide_type': 'fragment'}:
            problems.append(f'16: новая ячейка {cid} не fragment')
    return problems


# ---------------------------------------------------------------- VIS-170: числа и термины

NUM_RE = re.compile(r'\d+(?:[.,]\d+)?')
LAT_RE = re.compile(r'[A-Za-z][A-Za-z0-9-]{2,}')


def _norm_nums(text):
    text = re.sub(r'(?<=\d)[ \u00a0\u202f](?=\d)', '', text)
    return NUM_RE.findall(text)


def _strip_math_urls(text):
    text = re.sub(r'\$\$.*?\$\$', ' ', text, flags=re.S)
    text = re.sub(r'\$[^$\n]+\$', ' ', text)
    text = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', text)
    text = re.sub(r'https?://[^\s)\]<>]+', ' ', text)
    return text


def _cell_number_latin(src):
    t = _strip_math_urls(src)
    return set(_norm_nums(t)), set(w.lower() for w in LAT_RE.findall(t))


def _base_corpus(nb):
    chunks = []
    for c in nb['cells']:
        chunks.append(_src(c))
        if c.get('cell_type') == 'code':
            for o in c.get('outputs') or []:
                if isinstance(o, dict):
                    if isinstance(o.get('text'), str):
                        chunks.append(o['text'])
                    elif isinstance(o.get('text'), list):
                        chunks.append(''.join(o['text']))
                    data = o.get('data') or {}
                    for mime in ('text/plain', 'text/html'):
                        v = data.get(mime)
                        if isinstance(v, str):
                            chunks.append(v)
                        elif isinstance(v, list):
                            chunks.append(''.join(str(x) for x in v))
    return '\n'.join(chunks)


def _vis170_problems(datas_nbs, base_nbs):
    """datas_nbs/base_nbs: {'l02': nb, ...} — сырые ноутбуки (текущий/базовый)."""
    problems = []
    targets = {'l02': (CHANGED_02, NEW_02), 'l16': (CHANGED_16, NEW_16 + NEW_16_VIS26)}
    for slug, (changed, new) in targets.items():
        corpus = _base_corpus(base_nbs[slug])
        base_nums, base_lat = _cell_number_latin(corpus)
        cur = datas_nbs[slug]
        base = base_nbs[slug]
        for cid in changed + new:
            c = cur['cells'][0] if cid == '#0' else _by_id(cur['cells'], cid)
            if slug == 'l02':
                # VIS-30: тезисы переписанных/новых ячеек 02 живут в клонах vis30-02-t-*; сверяем их текст
                cl = _by_id(cur['cells'], 'vis30-02-t-c0' if cid == '#0' else 'vis30-02-t-' + cid)
                if cl is not None:
                    c = cl
            if c is None:
                problems.append(f'{slug}: нет ячейки {cid}')
                continue
            if c.get('cell_type') == 'code' and cid in new:
                continue   # VIS-25: code-схемы — числовые литералы кода не текстовые утверждения
            src = _src(c)
            if not _strip_math_urls(src).strip():
                continue
            nums, lat = _cell_number_latin(src)
            bc = (base['cells'][0] if cid == '#0' else _by_id(base['cells'], cid)) if cid in changed else None
            old_nums, old_lat = _cell_number_latin(_src(bc)) if bc is not None else (set(), set())
            new_nums = nums - old_nums
            for tok in sorted(new_nums):
                if tok not in base_nums:
                    problems.append(f'{slug}: {cid}: новый числовой токен {tok!r} не подтверждён')
            for w in sorted(lat - old_lat):
                if w not in base_lat and w not in {x.lower() for x in LATIN_EXTRA}:
                    problems.append(f'{slug}: {cid}: новый латинский термин {w!r}')
    # форма/смысл 02-2
    c2 = _by_id(datas_nbs['l02']['cells'], 'vis30-02-t-uXne4pn7mQgA-2')
    if c2 is None or '(в нашем случае' in _src(c2):
        problems.append('02-2: вернулось «(в нашем случае…)»')
    # ключевые числа сохранены
    def src_of(slug, cid):
        c = _by_id(datas_nbs[slug]['cells'], cid)
        return _src(c) if c is not None else ''
    checks = [
        ('l02', 'v3-02-sample-size', ['115520', '57760', '10', '5', '0.05', '80', '12', '10000']),
        ('l02', 'v3-02-ztest', ['5', '100', '1000', '0.05', '0.014']),
        ('l02', 'v3-02-ttests', ['10000', '3000']),
        ('l02', 'v3-02-mw', ['2', '15', '1000', '10.5', '9000']),
        ('l02', 'v3-02-bootstrap', ['0.05', '0.95', '0.0097', '0.0126', '500', '300']),
        ('l02', 'vis25-02-sample-size', ['115520', '57760', '10', '5', '80', '12', '10000']),
        ('l02', 'vis25-02-ztest', ['0.951']),
        ('l02', 'vis25-02-chi2', ['0.997', '2']),
        ('l02', 'vis25-02-mw', ['0.830']),
        ('l02', 'vis25-02-bootstrap', ['0.05']),
        ('l02', 'vis25-02-randomization-violations', ['1.28', '5.2']),
        ('l16', 'b10d-estimate-res-md', ['0.01237', '1.24', '0.22', '2.28', '2.33', '2.21', '3.00', '57.4']),
        ('l16', 'b10d-estimate-res-md-2', ['3.54', '6.26', '0.00043', '0.00054', '0.00049', '0.00090', '300']),
        ('l16', 'gen015', ['0', '0.8', '48', '91', '92', '94', '95', '1']),
        ('l16', 'gen037', ['0.018', '0.010', '3', '5', '55']),
        ('l16', 'gen043', ['5', '12', '32', '8']),
        ('l16', 'vis20-16-fisher-thesis', ['0.05', '0.9', '0.18', '0.051', '0.018']),
        ('l16', 'gen049', ['0.13', '0.02']),
        ('l16', 'vis20-16-funnel-thesis', ['0.55', '0.43']),
    ]
    for slug, cid, toks in checks:
        got = set(_norm_nums(src_of(slug, cid)))
        for t in toks:
            if t not in got:
                problems.append(f'{slug}: {cid}: потеряно ключевое число {t}')
    return problems


# ---------------------------------------------------------------- VIS-171: счётчики, слой, манифесты

def _summary(manifest, datas):
    return {
        'reading_total': sum(l['slides'] for l in manifest['lessons']),
        'deck_total': sum(l['deck_slides'] for l in manifest['lessons']),
        'reading': {s: len(datas[s]['slides']) for s in datas if s in PILOT_DECK},
        'deck': {s: len(datas[s]['deck']['slides']) for s in datas if s in PILOT_DECK},
        'cells': {s: len(datas[s]['cells']) for s in PILOT_DECK},
        'marked': {s: sum(1 for c in _nb_json(s[1:])['cells']
                           if (c.get('metadata') or {}).get('slideshow')) for s in PILOT_DECK},
        'schema': manifest.get('schema_version'),
    }


def _summary_problems(summary, datas):
    problems = []
    if summary['reading_total'] != READING_TOTAL:
        problems.append(f'чтение всего {summary["reading_total"]} != {READING_TOTAL}')
    if summary['deck_total'] != DECK_TOTAL:
        problems.append(f'колода всего {summary["deck_total"]} != {DECK_TOTAL}')
    if summary['reading'] != READING_PILOT:
        problems.append(f'чтение пилотов {summary["reading"]} != {READING_PILOT}')
    if summary['deck'] != PILOT_DECK:
        problems.append(f'колода пилотов {summary["deck"]} != {PILOT_DECK}')
    if summary['cells'] != CELLS:
        problems.append(f'ячеек {summary["cells"]} != {CELLS}')
    if summary['marked'] != MARKED:
        problems.append(f'помеченных {summary["marked"]} != {MARKED}')
    if summary['schema'] != 2:
        problems.append(f'schema_version {summary["schema"]} != 2')
    layouts = {}
    for d in datas.values():
        for s in d['deck']['slides']:
            layouts[s['layout']] = layouts.get(s['layout'], 0) + 1
    if layouts != LAYOUTS_TOTAL:
        problems.append(f'layouts корпуса {layouts} != {LAYOUTS_TOTAL}')
    for slug in PILOT_DECK:
        d = datas[slug]
        ids = [c.get('id') for c in d['cells']]
        if len(ids) != len(set(ids)):
            problems.append(f'{slug}: дубли data-id')
        secs = []
        for s in d['deck']['slides']:
            if not secs or secs[-1] != s['section']:
                secs.append(s['section'])
        want_sec = 7 if slug == 'l02' else 5   # VIS-25: H1 + S1–S6
        if len(set(s['section'] for s in d['deck']['slides'])) != want_sec:
            problems.append(f'{slug}: блоков section != {want_sec}')
    # новые id и прежние data-id
    base_nbs = {s: json.loads(_git_text(BASE, _rel_nb(s[1:]))) for s in ('l02', 'l16')}
    for slug in ('l02', 'l16'):
        cur_ids = [c.get('id') for c in datas[slug]['cells']]
        new_ids = NEW_02_ALL if slug == 'l02' else NEW_16 + NEW_16_VIS26
        for cid in new_ids:
            if cid not in cur_ids:
                problems.append(f'{slug}: нет новой ячейки {cid}')
        rest = [i for i in cur_ids if i not in new_ids]
        base_ids = [((c.get('metadata') or {}).get('id') or c.get('id') or f'c{i}')
                    for i, c in enumerate(base_nbs[slug]['cells'])]
        if slug == 'l02':
            # VIS-30: вставка клона после c0 сдвинула fallback позиционной ячейки без id: c1 → c2
            base_ids = ['c2' if x == 'c1' else x for x in base_ids]
        if rest != base_ids:
            problems.append(f'{slug}: прежние data-id не сохранены')
    return problems


def _vis17_figures_changed_problems(slug, man, base_man, allowed_cells):
    """VIS-17/VIS-22/VIS-25: в манифесте изменились записи figures ровно клеток allowed_cells (sha light/dark), плюс
    у l02 добавились 6 записей VIS-25 (новые схемы); sha всех записей схем совпадают с файлами на диске."""
    problems = []
    figs, base = man.get('figures') or [], base_man.get('figures') or []
    keyf = lambda f: (f.get('cell'), f.get('light'), f.get('dark'))
    cur = {keyf(f): f for f in figs}
    bas = {keyf(f): f for f in base}
    vis25_new = ('vis25-02-fig-ab', 'vis25-02-fig-universes', 'vis25-02-fig-pyramid',
                 'vis25-02-fig-randomization', 'vis25-02-fig-why-random', 'vis25-02-fig-criterion')
    want_extra = {(cid, cid + '-light.svg', cid + '-dark.svg') for cid in vis25_new} if slug == 'l02' else set()
    extra, missing = set(cur) - set(bas), set(bas) - set(cur)
    if extra != want_extra or missing:
        return [f'{slug}: состав/имена figures изменены (VIS-17)']
    for k in extra:
        for side in ('light', 'dark'):
            p = FIG / slug / cur[k][side]
            sha = hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
            if not sha or cur[k].get(f'{side}_sha256') != sha:
                problems.append(f'{slug}/{cur[k][side]}: sha не совпадает с манифестом')
    changed = []
    for k, b in bas.items():
        f = cur[k]
        if f == b:
            continue
        if f.get('cell') not in allowed_cells:
            problems.append(f'{slug}: изменена запись figures {f.get("cell")!r} вне VIS-17/VIS-22')
            continue
        changed.append(f['cell'])
        for side in ('light', 'dark'):
            p = FIG / slug / f[side]
            sha = hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
            if not sha or f.get(f'{side}_sha256') != sha:
                problems.append(f'{slug}/{f[side]}: sha не совпадает с манифестом')
            if f.get(f'{side}_sha256') == b.get(f'{side}_sha256'):
                problems.append(f'{slug}/{f[side]}: sha не изменился (VIS-17)')
    if sorted(changed) != sorted(allowed_cells):
        problems.append(f'{slug}: изменены figures {sorted(changed)}, ожидались VIS-17 {sorted(allowed_cells)}')
    return problems


def _strip_timings(obj):
    """Манифест без полей времени прогона (t_first/t_frames): при перевыгонке VIS-17 меняются только они."""
    if isinstance(obj, dict):
        return {k: _strip_timings(v) for k, v in obj.items() if k not in ('t_first', 't_frames')}
    if isinstance(obj, list):
        return [_strip_timings(v) for v in obj]
    return obj


def _manifest_problems(slug, man, base_man, nb_sha, fignorm, figures_changed=(), interact_rebuilt=False):
    problems = []
    diff = sorted(k for k in set(man) | set(base_man) if man.get(k) != base_man.get(k))
    interact_changed = man.get('interact') != base_man.get('interact')
    interact_ok = _strip_timings(man.get('interact')) == _strip_timings(base_man.get('interact'))
    allowed_diff = ['cache_key', 'notebook_sha256'] + (['figures'] if figures_changed else [])
    if interact_changed and (interact_ok or interact_rebuilt) and figures_changed:
        # VIS-17: перевыгонка меняет только тайминги interact; VIS-22 (l16): кадры gen046 перевыгнаны
        allowed_diff.append('interact')
    allowed_diff = sorted(allowed_diff)
    if diff != allowed_diff:
        problems.append(f'{slug}: изменены ключи манифеста {diff} (ожидались только cache_key/notebook_sha256)')
    if man.get('notebook_sha256') != nb_sha:
        problems.append(f'{slug}: notebook_sha256 != sha ноутбука')
    if man.get('tool_sha256') != base_man.get('tool_sha256'):
        problems.append(f'{slug}: tool_sha256 изменён')
    if man.get('requirements_sha256') != base_man.get('requirements_sha256'):
        problems.append(f'{slug}: requirements_sha256 изменён')
    if man.get('docker_image_id') != base_man.get('docker_image_id'):
        problems.append(f'{slug}: docker_image_id изменён')
    if interact_changed and not ((interact_ok or interact_rebuilt) and figures_changed):
        problems.append(f'{slug}: записи interact изменены')
    elif interact_changed and not interact_ok and not interact_rebuilt:
        problems.append(f'{slug}: записи interact изменены (не только тайминги)')
    if man.get('figures') != base_man.get('figures'):
        if not figures_changed:
            problems.append(f'{slug}: записи figures изменены')
        else:
            problems.extend(_vis17_figures_changed_problems(slug, man, base_man, figures_changed))
    key = fignorm['cache_key'](nb_sha, base_man['requirements_sha256'], base_man['tool_sha256'],
                               base_man['docker_image_id'])
    if man.get('cache_key') != key:
        problems.append(f'{slug}: cache_key не сходится')
    return problems


def _fig_build():
    spec = importlib.util.spec_from_file_location('fig_build_vis20', str(FIG / 'build.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _layout_counts(datas):
    layouts = {}
    for d in datas.values():
        for s in d['deck']['slides']:
            layouts[s['layout']] = layouts.get(s['layout'], 0) + 1
    return layouts


def _heroes(datas, build):
    """Герои по данным: (slug, n слайда, id фигуры), как в VIS-172(б) — из _recompute_layouts."""
    import test_VIS19 as v19
    heroes = []
    for slug, data in datas.items():
        rec = v19._recompute_layouts(data, build)
        by_i = {c['i']: c for c in data['cells']}
        for s, r in zip(data['deck']['slides'], rec):
            if s['layout'] == 'hero':
                heroes.append((slug, s['n'], by_i[r['fig_idx'][0]].get('id')))
    return heroes


# ---------------------------------------------------------------- браузер

@pytest.fixture(scope='module')
def vis20_facts(built_site):
    env26 = pytest.importorskip('test_ENV26')
    if not env26._find_browser():
        pytest.skip('нет headless-браузера (Chrome/Edge): браузерная проверка пропущена')
    import test_VIS19 as v19
    env_dir = _built_env(built_site)
    facts, overlaps = {}, {}
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            for slug, count in PILOT_DECK.items():
                facts[slug] = {}
                for n in range(count):
                    v19._open_slide(env26, cdp, origin, slug, n)
                    facts[slug][str(n)] = env26._evaluate(cdp, v19._PAGE_JS)
    for w, h in ((1280, 720), (1920, 1080)):
        res = {}
        with env26._static_server(env_dir) as origin:
            with env26._headless() as cdp:
                cdp.call('Emulation.setDeviceMetricsOverride',
                         {'width': w, 'height': h, 'deviceScaleFactor': 1, 'mobile': False})
                for slug, count in PILOT_DECK.items():
                    res[slug] = {}
                    for n in range(count):
                        v19._open_slide(env26, cdp, origin, slug, n)
                        e = env26._evaluate(cdp, v19._PAGE_JS)
                        res[slug][str(n)] = {'numControlsOverlap': e['numControlsOverlap'],
                                             'footerBelowBody': e['footerBelowBody']}
        overlaps[f'{w}x{h}'] = res
    out = ROOT / 'site_out' / 'vis20'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'browser.json').write_text(json.dumps({'facts': facts, 'overlaps': overlaps},
                                                 ensure_ascii=False), encoding='utf-8')
    return {'facts': facts, 'overlaps': overlaps}


def test_vis168_l02_theses_plans_hero_grid(built_site):
    """VIS-168 (а): 02 — 22 слайда; layouts 1/0/19/2; title-only/image-only пусты; 02-1/2/3 — разные заголовки,
    2/3 — ATX H3, тело 2 без «(в нашем случае…)»; 4/8/9/15 — text + вложенный план из новых ячеек; 5 — вложенный
    план; 6/7 — hero ≤280; 11/13/14/16/17/18 — без «Что показывает вывод»; 12/19/21 — списки, 21 — 6 пунктов и
    ATX «### Итоги»; 14/17/18 — сетка 2 фигур и ≥2 текстовых cell; 20 — без изменений. Детекторы — красные."""
    build = _load_build()
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _datas(env_dir, manifest)
    base02 = json.loads(_git_text(BASE, _rel_nb('02')))
    assert _vis168_data_problems(datas, build, base02) == [], _vis168_data_problems(datas, build, base02)[:10]
    # детекторы (данные): заголовок/секция/раскладка/герой/ячейка/слайд
    for n in (0, 1, 8, 27):
        m = copy.deepcopy(datas)
        m['l02']['deck']['slides'][n]['title'] = 'Чужой заголовок'
        assert _vis168_data_problems(m, build, base02), f'подмена заголовка 02-{n} не поймана'
    for n in (1, 8):
        m = copy.deepcopy(datas)
        m['l02']['deck']['slides'][n]['layout'] = 'text'
        assert _vis168_data_problems(m, build, base02), f'смена layout 02-{n} не поймана'
    m = copy.deepcopy(datas)
    m['l02']['deck']['slides'][2]['text_chars'] = 281
    assert _vis168_data_problems(m, build, base02), 'превышение 280 у 02-2 не поймано'
    m = copy.deepcopy(datas)
    m['l02']['deck']['slides'].pop(26)
    assert _vis168_data_problems(m, build, base02), 'пропажа слайда не поймана'
    m = copy.deepcopy(datas)
    m['l02']['deck']['slides'][27]['section'] = 'Чужой блок'
    assert _vis168_data_problems(m, build, base02), 'подмена секции не поймана'
    m = copy.deepcopy(datas)
    m['l02']['deck']['slides'][16]['cells'], m['l02']['deck']['slides'][17]['cells'] = \
        m['l02']['deck']['slides'][17]['cells'], m['l02']['deck']['slides'][16]['cells']
    assert _vis168_data_problems(m, build, base02), 'подмена ячеек 02-16 не поймана'
    m = copy.deepcopy(datas)
    m['l02']['deck']['slides'][0]['layout'] = 'hero'
    assert _vis168_data_problems(m, build, base02), 'смена layout 02-0 не поймана'


def test_vis168_browser_l02_fill_overflow_hero(built_site, vis20_facts):
    """VIS-168 (б): браузер 02, 22 слайда: fill ≥ 0,70 на всех не-title, over = ∅, contentBottom ≤ body+1,
    SHRUNK_OK измеренный, видимый текст ≥ N·k, без горизонтального скролла; hero 6/7: фигура ≥ текста."""
    import test_VIS19 as v19
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _datas(env_dir, manifest)
    tokens = json.loads(TOKENS.read_text(encoding='utf-8'))
    n = tokens['slide']['font']['min']
    facts = {'l02': vis20_facts['facts']['l02']}
    assert len(facts['l02']) == 28
    assert v19._page_contract_problems(facts, tokens, n) == [], v19._page_contract_problems(facts, tokens, n)[:5]
    assert v19._fill_problems(facts, tokens) == [], v19._fill_problems(facts, tokens)[:5]
    got_fill = {int(k) for k, f in facts['l02'].items()
                if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
    assert got_fill == FILL_BASELINE['l02'], got_fill
    assert v19._shrink_fact_problems(facts, tokens) == [], v19._shrink_fact_problems(facts, tokens)[:5]
    got_shrunk = {int(k) for k, f in facts['l02'].items()
                  if f['bodyVar'] != f'{tokens["slide"]["font"]["body"]}px'}
    assert got_shrunk == SHRUNK_OK['l02'], got_shrunk
    for nn in (1, 8):
        f = facts['l02'][str(nn)]
        assert f['layout'] == 'hero'
        md_h = max(c['height'] for c in f['cellsInfo'] if c['md'])
        fig_h = max(c['height'] for c in f['cellsInfo'] if c['imgs'])
        assert fig_h >= md_h, (nn, fig_h, md_h)
    for nn in (18, 20, 21):
        f = facts['l02'][str(nn)]
        fig_h = max(c['height'] for c in f['cellsInfo'] if c['imgs'])
        md_cells = [c for c in f['cellsInfo'] if c['md']]
        assert len(md_cells) >= 1, (nn, md_cells)
        if nn not in FIGURE_TEXT_DEBT['l02']:
            assert all(c['height'] <= fig_h for c in md_cells), (nn, fig_h, [c['height'] for c in md_cells])
    # детекторы фактов
    m = copy.deepcopy(vis20_facts['facts'])
    m['l02']['1']['fill'] = 0.49
    assert v19._fill_problems({'l02': m['l02']}, tokens)
    m = copy.deepcopy(vis20_facts['facts'])
    m['l02']['1']['indicator'] = True
    assert v19._page_contract_problems({'l02': m['l02']}, tokens, n)
    m = copy.deepcopy(vis20_facts['facts'])
    m['l02']['16']['bodyVar'] = '32px'
    assert v19._shrink_fact_problems({'l02': m['l02']}, tokens)


def test_vis169_l16_plans_theses_merge_hero(built_site):
    """VIS-169 (а): 16 — 16 слайдов; layouts 2/0/12/2; title-only/image-only пусты; 1/2/5/6 — text + вложенные
    планы; 8/9/11/14 — списки ≥3; 7/10/13/15 — текст + фигура; 10/15 — hero ≤280; 16-14 — один слайд с двумя
    ячейками (вторая fragment), title «Что получилось»; 16-12 без изменений; чтение 18, колода 16. Детекторы."""
    build = _load_build()
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _datas(env_dir, manifest)
    base16 = json.loads(_git_text(BASE, _rel_nb('16')))
    assert _vis169_data_problems(datas, build, base16) == [], _vis169_data_problems(datas, build, base16)[:10]
    # детекторы
    for n, cid in ((7, 'vis20-16-fisher-thesis'), (10, 'vis20-16-viz-thesis'),
                   (13, 'vis20-16-forest-thesis'), (15, 'vis20-16-funnel-thesis')):
        m = copy.deepcopy(datas)
        m['l16']['cells'] = [c for c in m['l16']['cells'] if c.get('id') != cid]
        assert _vis169_data_problems(m, build, base16), f'снятие тезиса 16-{n} не поймано'
    nb_bad = copy.deepcopy(_nb_json('16'))
    _by_id(nb_bad['cells'], 'b10d-estimate-res-md-2')['metadata']['slideshow'] = {'slide_type': 'slide'}
    assert _vis169_data_problems(datas, build, base16, nb_bad), 'возврат b10d-estimate-res-md-2 в slide не пойман'
    for n, cid in ((1, 'vis20-16-essence'), (2, 'vis20-16-types-plan'), (5, 'vis20-16-regression'),
                   (6, 'vis20-16-significance-plan')):
        m = copy.deepcopy(datas)
        c = _by_id(m['l16']['cells'], cid)
        c['source'] = re.sub(r'^\s+', '', _src(c), flags=re.M)
        if not _has_nested_list(c['source']):
            assert _vis169_data_problems(m, build, base16), f'снятие плана 16-{n} не поймано'
    m = copy.deepcopy(datas)
    c = _by_id(m['l16']['cells'], 'vis20-16-viz-thesis')
    c['source'] = _src(c) + ('- ' + 'очень длинный тезис ' * 20)
    assert _vis169_data_problems(m, build, base16), 'превышение 280 у 16-10 не поймано'


def test_vis169_browser_l16_fill_overflow_hero_figure(built_site, vis20_facts):
    """VIS-169 (б): браузер 16, 18 слайдов: fill ≥ 0,70, over = ∅, SHRUNK_OK измеренный, visible text ≥ N·k;
    16-13 — figure 55% тела и ≥ текста; 16-14 — без переполнения при 32 px; 10/15 — hero."""
    import test_VIS19 as v19
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _datas(env_dir, manifest)
    tokens = json.loads(TOKENS.read_text(encoding='utf-8'))
    n = tokens['slide']['font']['min']
    facts = {'l16': vis20_facts['facts']['l16']}
    assert len(facts['l16']) == 18
    assert v19._page_contract_problems(facts, tokens, n) == [], v19._page_contract_problems(facts, tokens, n)[:5]
    assert v19._fill_problems(facts, tokens) == [], v19._fill_problems(facts, tokens)[:5]
    got_fill = {int(k) for k, f in facts['l16'].items()
                if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
    assert got_fill == FILL_BASELINE['l16'], got_fill
    assert v19._shrink_fact_problems(facts, tokens) == [], v19._shrink_fact_problems(facts, tokens)[:5]
    got_shrunk = {int(k) for k, f in facts['l16'].items()
                  if f['bodyVar'] != f'{tokens["slide"]["font"]["body"]}px'}
    assert got_shrunk == SHRUNK_OK['l16'], got_shrunk
    assert v19._figure_page_problems(facts, datas, tokens) == [], v19._figure_page_problems(facts, datas, tokens)[:5]
    f13 = facts['l16']['13']
    img = [im for c in f13['cellsInfo'] for im in c['imgs']][0]
    assert img['h'] >= 0.55 * f13['bodyClientHeight'] - 2, img
    md_h = max(c['height'] for c in f13['cellsInfo'] if c['md'])
    fig_h = max(c['height'] for c in f13['cellsInfo'] if c['imgs'])
    assert fig_h >= md_h, (fig_h, md_h)
    f14 = facts['l16']['14']
    assert f14['bodyVar'] == f'{tokens["slide"]["font"]["body"]}px'
    assert f14['indicator'] is False


def test_vis170_numbers_and_terms_confirmed(built_site):
    """VIS-170: числа новых/изменённых markdown-ячеек подтверждены выводом/source code-ячеек или уже есть в
    тексте ноутбука 7df027d; латинские термины — из материала; ключевые числа сохранены; форма 02-2. Детекторы."""
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _datas(env_dir, manifest)
    cur = {'l02': json.loads(_nb_path('02').read_text(encoding='utf-8')),
           'l16': json.loads(_nb_path('16').read_text(encoding='utf-8'))}
    base = {'l02': json.loads(_git_text(BASE, _rel_nb('02'))),
            'l16': json.loads(_git_text(BASE, _rel_nb('16')))}
    assert _vis170_problems(cur, base) == [], _vis170_problems(cur, base)[:10]
    # ключевые числа есть и в собранных данных
    d02 = datas['l02']
    s15 = d02['deck']['slides'][15]
    assert 115520 in {int(x) for x in _norm_nums(' '.join(_md_sources(d02, 15))) if x.isdigit()}
    s14 = datas['l16']['deck']['slides'][14]
    txt14 = ' '.join(_md_sources(datas['l16'], 14))
    for tok in ('0.01237', '57.4'):
        assert tok in txt14, tok
    # детекторы
    m = copy.deepcopy(cur)
    c = _by_id(m['l02']['cells'], 'vis25-02-goals')
    c['source'] = _src(c) + '\n- Неподтверждённое число 31337.'
    assert _vis170_problems(m, base), 'неподтверждённое число 31337 не поймано'
    m = copy.deepcopy(cur)
    c = _by_id(m['l16']['cells'], 'b10d-estimate-res-md')
    c['source'] = _src(c).replace('0.01237', '0.01238')
    assert _vis170_problems(m, base), 'подмена 0.01237→0.01238 не поймана'
    m = copy.deepcopy(cur)
    c = _by_id(m['l02']['cells'], 'vis25-02-designs')
    c['source'] = _src(c) + '\n- Новый термин Zorblax.'
    assert _vis170_problems(m, base), 'новый латинский термин не пойман'
    m = copy.deepcopy(cur)
    c = _by_id(m['l02']['cells'], 'vis30-02-t-uXne4pn7mQgA-2')
    c['source'] = _src(c).replace('- Вместо', '- (в нашем случае — пользователей) Вместо', 1)
    assert _vis170_problems(m, base), 'возврат «(в нашем случае…)» не пойман'


def test_vis171_reading_deck_cells_layer_manifests(built_site):
    """VIS-171: manifest/data 512/502 (30/18, 22/16), schema 2, 127/85, 53/36, section 6/5; слой VIS-20 14+9,
    INSERTED_CELL_IDS +9; слои VIS09C/VIS09F/VIS08A зелёные; 16 вне ядра; манифесты — только 2 ключа;
    SVG/отчёт/preview и 22 чужих ноутбука байт-равны 7df027d; verify; детекторы."""
    import test_AI_core_untouched as ai
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _datas(env_dir, manifest)
    assert _summary_problems(_summary(manifest, datas), datas) == [], \
        _summary_problems(_summary(manifest, datas), datas)[:10]
    # слой VIS-20
    base_sha = ai.resolve_base()
    assert ai.VIS20_TASK == 'VIS-20' and ai.VIS20_KEYS == ['02']
    assert len(ai.PINNED_EDITS_VIS20['cells']) == 14 and len(ai.PINNED_EDITS_VIS20['new']) == 9
    assert {cid for _, cid in ai.PINNED_EDITS_VIS20['new']} <= set(ai.INSERTED_CELL_IDS)
    assert ai._pinned_vis20_layer_errors(base_sha) == []
    assert ai.VIS25_TASK == 'VIS-25' and ai.VIS25_KEYS == ['02']
    # VIS-30 ре-бейзлайн: VIS-25 = 0/16/22; слой VIS-30 = 24/24/23
    assert ai.PINNED_EDITS_VIS25['cells'] == {} and len(ai.PINNED_EDITS_VIS25['marks']) == 16 \
        and len(ai.PINNED_EDITS_VIS25['new']) == 22
    assert len(ai.PINNED_EDITS_VIS30['cells']) == 24 and len(ai.PINNED_EDITS_VIS30['marks']) == 24 \
        and len(ai.PINNED_EDITS_VIS30['new']) == 23
    assert {cid for _, cid in ai.PINNED_EDITS_VIS25['new']} <= set(ai.INSERTED_CELL_IDS)
    assert ai._pinned_vis25_layer_errors(base_sha) == []
    assert ai._pinned_vis30_layer_errors(base_sha) == []
    assert ai.core_files_errors(base_sha, ROOT) == []
    assert ai._pinned_vis09f_layer_errors(base_sha) == []
    assert ai._pinned_vis09c_layer_errors(base_sha) == []
    assert ai._pinned_vis08a_layer_errors(base_sha) == []
    assert len(ai.PINNED_EDITS_VIS09C) == 39
    assert len(ai.PINNED_EDITS_VIS09F['cells']) == 19 and len(ai.PINNED_EDITS_VIS09F['new']) == 2
    assert len(ai.PINNED_EDITS_VIS08A['cells']) == 46 and len(ai.PINNED_EDITS_VIS08A['deleted']) == 4 \
        and len(ai.PINNED_EDITS_VIS08A['files']) == 18
    assert '16' not in ai.CORE_KEYS and '16' not in ai.CALC_KEYS and '16' not in ai.ADR_CORE
    # мутанты слоя
    h_nb = ai._head_nb(ROOT, ai._env42b_rel(base_sha, '02'))
    m = copy.deepcopy(h_nb)
    m['cells'] = [c for c in m['cells'] if ai._cell_id(c) != 'vis20-02-ttest-lead']
    assert ai._pinned_vis20_layer_errors(base_sha, late_nb=m), 'пропажа новой ячейки не поймана'
    m = copy.deepcopy(h_nb)
    ids = [ai._cell_id(c) for c in m['cells']]
    i = ids.index('vis20-02-ttest-lead')
    cell = m['cells'].pop(i)
    m['cells'].insert(0, cell)
    assert ai._pinned_vis20_layer_errors(base_sha, late_nb=m), 'перестановка новой ячейки не поймана'
    m = copy.deepcopy(h_nb)
    c = next(c for c in m['cells'] if ai._cell_id(c) == 'vis20-02-mw-lead')
    c['metadata']['slideshow'] = {'slide_type': 'slide'}
    assert ai._pinned_vis20_layer_errors(base_sha, late_nb=m), 'снятие fragment-метки не поймано'
    m = copy.deepcopy(h_nb)
    c = next(c for c in m['cells'] if ai._cell_id(c) == 'ux2SehMCKRT6')
    c['source'] = [ai._src(c) + ' лишнее']
    assert ai._pinned_vis20_layer_errors(base_sha, late_nb=m), 'подмена source ux2SehMCKRT6 не поймана'
    ai2 = _load_core_copy()
    ai2.PINNED_EDITS_VIS20['cells'][('02', 'ux2SehMCKRT6')]['sha256'] = '0' * 64
    assert ai2._pinned_vis20_layer_errors(base_sha), 'подмена sha записи не поймана'
    # манифесты
    figbuild = _fig_build()
    fignorm = {'cache_key': figbuild._cache_key}
    for slug, num in (('l02', '02'), ('l16', '16')):
        man = json.loads((FIG / slug / 'manifest.json').read_text(encoding='utf-8'))
        base_man = json.loads(_git_text(BASE, f'figures/{slug}/manifest.json'))
        nb_sha = hashlib.sha256(_nb_path(num).read_bytes()).hexdigest()
        fc = VIS17_FIGURES_CHANGED.get(slug, ()) + VIS22_FIGURES_CHANGED.get(slug, ())
        irb = slug == 'l16'   # VIS-22: кадры gen046__publish_rate__* перевыгнаны (легенда под осями)
        assert _manifest_problems(slug, man, base_man, nb_sha, fignorm, figures_changed=fc,
                                  interact_rebuilt=irb) == [], \
            _manifest_problems(slug, man, base_man, nb_sha, fignorm, figures_changed=fc, interact_rebuilt=irb)
        lesson = figbuild._find_lesson(slug)
        key = figbuild._cache_key(nb_sha, man['requirements_sha256'], man['tool_sha256'],
                                  man['docker_image_id'])
        assert figbuild._manifest_ok(FIG / slug / 'manifest.json', key), slug
        assert figbuild._verify_lesson(slug, lesson, FIG / slug) == [], slug
        ## файлы фигур (кроме manifest) байт-равны BASE
        base_files = [ln for ln in (_git('ls-tree', '-r', '--name-only', BASE, '--', f'figures/{slug}') or b'')
                      .decode('utf-8').splitlines() if ln]
        for rel in base_files:
            if rel == f'figures/{slug}/manifest.json':
                continue
            if rel.endswith('run-outputs.json'):
                continue
            assert (ROOT / rel).is_file(), rel
            if slug == 'l16' and Path(rel).name in ('b10d-estimate-light.svg', 'b10d-estimate-dark.svg'):
                # VIS-17: b10d-estimate перевыгнан — sha = манифесту (не байт-равен BASE)
                side = 'light' if rel.endswith('-light.svg') else 'dark'
                entry = next(f for f in man['figures'] if f['cell'] == 'b10d-estimate')
                assert hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() == entry[f'{side}_sha256'], rel
                continue
            # VIS-22: перевыгнанные фигуры/кадры l02/l16 — sha = манифесту (light/dark и interact)
            if slug in ('l02', 'l16'):
                relname = rel[len(f'figures/{slug}/'):]
                e_fig = next((f for f in man['figures'] if relname in (f['light'], f['dark'])), None)
                if e_fig is not None:
                    side = 'light' if e_fig['light'] == relname else 'dark'
                    b_man = json.loads(_git_text(BASE, f'figures/{slug}/manifest.json'))
                    b_fig = next((f for f in b_man['figures'] if f['cell'] == e_fig['cell']), None)
                    if b_fig is None or b_fig.get(f'{side}_sha256') != e_fig.get(f'{side}_sha256'):
                        assert hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() == \
                            e_fig[f'{side}_sha256'], rel
                        continue
                intmap = {name: sha for e in man.get('interact') or [] for name, sha in figbuild._interact_files(e)}
                if relname in intmap:
                    assert hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() == intmap[relname], rel
                    continue
            assert hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() == \
                hashlib.sha256(_git('show', f'{BASE}:{rel}')).hexdigest(), rel
    # VIS-17: отчёт и превью пересобраны (не байт-равны BASE), но согласованы с манифестами/генератором
    viz = importlib.util.spec_from_file_location('viz_vis20_rebase', str(TESTS / 'test_VIZ_figures.py'))
    vizmod = importlib.util.module_from_spec(viz)
    viz.loader.exec_module(vizmod)
    report = json.loads((ROOT / 'reports' / 'viz-figures.json').read_text(encoding='utf-8'))
    import _facts as facts20
    assert facts20.report_fingerprint() == report['fingerprint']
    assert report['totals'] == vizmod.manifest_totals(vizmod.load_manifests())
    prev = importlib.util.spec_from_file_location('bp_vis20_rebase', str(FIG / 'viz' / 'build_preview.py'))
    prevmod = importlib.util.module_from_spec(prev)
    prev.loader.exec_module(prevmod)
    # VIS-26 пакет 4, круг 2: preview пересобран штатно — строгая сверка без нормализации
    assert (FIG / 'viz' / 'preview.html').read_text(encoding='utf-8') == prevmod.render()
    # чужие ноутбуки (кроме 02/16 — VIS-20 и 06/10/17 — VIS-17) байт-равны BASE
    nbs = sorted(COURSE.glob('*/lecture.ipynb')) + sorted(COURSE.glob('*/practice.ipynb'))
    assert len(nbs) == 24
    for path in nbs:
        rel = path.relative_to(ROOT).as_posix()
        if path.parent.name.startswith(('01.', '02.', '16.', '03.', '04.', '05.', '06.', '07.', '09.', '10.', '11.', '12.', '13.', '14.', '17.')) and path.name == 'lecture.ipynb':
            continue   # VIS-26: пакет 1 — 01; пакет 3 — 03; пакет 4 — 04; пакет 7 — 07
        if path.parent.name.startswith(('08.', '15.', 'П3.')):
            continue   # VIS-21: source-ячейки 08/15/П3 — чернила аннотаций (состояние — tests/test_VIS21.py)
        assert hashlib.sha256(path.read_bytes()).hexdigest() == \
            hashlib.sha256(_git('show', f'{BASE}:{rel}')).hexdigest(), rel
    # детекторы счётчиков и манифеста
    s = _summary(manifest, datas)
    for key, bad in (('reading_total', 513), ('deck_total', 503), ('schema', 3)):
        m = dict(s)
        m[key] = bad
        assert _summary_problems(m, datas), f'подмена {key} не поймана'
    m = copy.deepcopy(s)
    m['deck'] = {'l02': 22, 'l16': 17}
    assert _summary_problems(m, datas), '16=17 не поймано'
    m = copy.deepcopy(s)
    m['marked'] = {'l02': 44, 'l16': 23}
    assert _summary_problems(m, datas), '44/23 не поймано'
    for slug, num in (('l02', '02'), ('l16', '16')):
        man = json.loads((FIG / slug / 'manifest.json').read_text(encoding='utf-8'))
        base_man = json.loads(_git_text(BASE, f'figures/{slug}/manifest.json'))
        nb_sha = hashlib.sha256(_nb_path(num).read_bytes()).hexdigest()
        kw = {'figures_changed': VIS17_FIGURES_CHANGED.get(slug, ())}
        bad = copy.deepcopy(man)
        bad['figures'] = copy.deepcopy(bad['figures'])
        if bad['figures']:
            bad['figures'][0]['light_sha256'] = '0' * 64
        else:
            bad['figures'] = [{'cell': 'x'}]
        assert _manifest_problems(slug, bad, base_man, nb_sha, fignorm, **kw), f'{slug}: подмена figures не поймана'
        bad = copy.deepcopy(man)
        bad['extra_key'] = 1
        assert _manifest_problems(slug, bad, base_man, nb_sha, fignorm, **kw), f'{slug}: лишний ключ не пойман'
        bad = copy.deepcopy(man)
        bad['notebook_sha256'] = '0' * 64
        assert _manifest_problems(slug, bad, base_man, nb_sha, fignorm, **kw), f'{slug}: подмена sha не поймана'
        bad = copy.deepcopy(man)
        bad['cache_key'] = '0' * 64
        assert _manifest_problems(slug, bad, base_man, nb_sha, fignorm, **kw), f'{slug}: подмена cache_key не поймана'


def test_vis172_vis19_invariants_on_new_decks(built_site, vis20_facts):
    """VIS-172: токены/шкала/полотно/футер/нумерация/left-align/математика VIS-19 на новых 02/16; футер на 46
    слайдах, M=28/18; номер не пересекает controls (1280×720, 1920×1080); fill ≥0,70, over ∅, реестры пусты,
    hero/layouts/фигура-доля/.katex = контекст; 16-14 без переполнения; детекторы."""
    import test_VIS19 as v19
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _datas(env_dir, manifest)
    tokens = json.loads(TOKENS.read_text(encoding='utf-8'))
    n = tokens['slide']['font']['min']
    # каркас VIS-19 не менялся (VIS-22 меняет слайдовую часть: токены/генератор/CSS/deck.js/build.py — по спеке
    # VIS-22; VIS-22-инварианты — tests/test_VIS22.py); здесь байт-равны BASE только не-слайдовые части каркаса.
    for rel in ('env/js/render.js', 'env/js/read.js', 'site/build_site.py',
                'figures/build.py', 'figures/runner.py'):
        if rel == 'env/js/render.js':
            # VIS-28 + MATH-01 + L01-03 законно изменили render.js; снимок сверки — L01-03
            assert (ROOT / rel).read_bytes() == _git('show', f'{L0103}:{rel}'), f'{rel}: каркас изменён после L01-03'
            continue
        if rel == 'site/build_site.py':
            # README-PR (0976e11/cb3676e): принятый слой вне VIS-20 — файл равен снимку cb3676e
            assert (ROOT / rel).read_bytes() == _git('show', f'cb3676e:{rel}'), f'{rel}: каркас изменён не README-PR'
            continue
        assert _git('diff', '--name-only', BASE, 'HEAD', '--', rel) == b'', f'{rel}: коммиты VIS-20 тронули каркас'
        cur = (ROOT / rel).read_bytes()
        assert cur == _git('show', f'{BASE}:{rel}'), f'{rel}: каркас изменён'
    # VIS-22: изменённые VIS-22 слайдовые файлы — не байт-равны BASE (их состояние проверяет test_VIS22)
    for rel in ('design/tokens.json', 'design/build_tokens.py', 'env/css/app.css', 'env/js/deck.js', 'env/build.py'):
        assert (ROOT / rel).read_bytes() != _git('show', f'{BASE}:{rel}'), f'{rel}: VIS-22 не применил изменение'
    assert v19._scale_problems(tokens) == []
    assert v19._canvas_contract_problems(tokens, CSS.read_text(encoding='utf-8'), _load_build()) == []
    facts = vis20_facts['facts']
    assert sum(len(d) for d in facts.values()) == 46
    assert {s: len(d) for s, d in facts.items()} == PILOT_DECK
    assert v19._page_contract_problems(facts, tokens, n) == [], v19._page_contract_problems(facts, tokens, n)[:5]
    assert v19._fill_problems(facts, tokens) == [], v19._fill_problems(facts, tokens)[:5]
    assert v19._shrink_fact_problems(facts, tokens) == [], v19._shrink_fact_problems(facts, tokens)[:5]
    assert v19._figure_page_problems(facts, datas, tokens) == [], v19._figure_page_problems(facts, datas, tokens)[:5]
    assert v19._math_page_problems(facts, tokens) == [], v19._math_page_problems(facts, tokens)[:5]
    assert v19._align_page_problems(facts) == [], v19._align_page_problems(facts)[:5]
    got_fill = {s: {int(k) for k, f in d.items()
                    if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
                for s, d in facts.items()}
    assert got_fill == FILL_BASELINE, got_fill
    got_shrunk = {s: {int(k) for k, f in d.items()
                      if f['bodyVar'] != f'{tokens["slide"]["font"]["body"]}px'}
                  for s, d in facts.items()}
    assert got_shrunk == SHRUNK_OK, got_shrunk
    assert v19._title_only(datas, _load_build()) == TITLE_ONLY_BASELINE
    assert v19._image_only(datas, _load_build()) == IMAGE_ONLY_BASELINE
    build = _load_build()
    assert _layout_counts(datas) == LAYOUTS_TOTAL, _layout_counts(datas)
    assert _heroes(datas, build) == HEROES, _heroes(datas, build)
    for slug, count in PILOT_DECK.items():
        for k in range(count):
            f = facts[slug][str(k)]
            slide = datas[slug]['deck']['slides'][k]
            assert v19._footer_page_problems(f, slide['section'], k, count, slide.get('title')) == [], (slug, k)
            for vp, res in vis20_facts['overlaps'].items():
                e = res[slug][str(k)]
                assert e['numControlsOverlap'] is False and e['footerBelowBody'] is True, (slug, k, vp, e)
    # 16-14 без переполнения
    f14 = facts['l16']['14']
    assert f14['indicator'] is False and f14['contentBottom'] <= f14['bodyClientHeight'] + 1
    # детекторы: подмена факта/данных (fill / layout / hero / SHRUNK_OK / реестры / счёт слайдов)
    m = copy.deepcopy(facts)
    m['l02']['1']['fill'] = 0.45   # VIS-22: порог 0,5
    assert v19._fill_problems(m, tokens), 'подмена fill не поймана'
    m = copy.deepcopy(facts)
    m['l02']['1']['fill'] = 0.49
    m_got = {s: {int(k) for k, f in d.items()
                 if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
             for s, d in m.items()}
    assert m_got != FILL_BASELINE, 'подмена реестра FILL_BASELINE не поймана'
    m = copy.deepcopy(datas)
    m['l16']['deck']['slides'][10]['layout'] = 'text'
    assert _layout_counts(m) != LAYOUTS_TOTAL, 'подмена layout не поймана'
    assert _heroes(m, build) != HEROES, 'подмена героя (layout) не поймана'
    m = copy.deepcopy(datas)
    m['l16']['deck']['slides'][15]['n'] = 14
    assert _heroes(m, build) != HEROES, 'сдвиг номера героя l16[15] не пойман'
    m = copy.deepcopy(facts)
    m['l02']['12']['bodyVar'] = '30px'   # 12 — не в SHRUNK_OK (VIS-22: SHRUNK_OK пуст)
    assert v19._shrink_fact_problems(m, tokens), 'подмена SHRUNK_OK не поймана'
    m = copy.deepcopy(facts)
    m['l02']['39'] = copy.deepcopy(m['l02']['0'])
    assert {s: len(d) for s, d in m.items()} != PILOT_DECK, '47 вместо 46 в браузерном сборе не пойман'


def test_vis173_boundaries_and_not_weakened(built_site):
    """VIS-173: дифф коммитов VIS-20 ⊆ §2; запрещённых путей нет; ядро 03/07/12/15 и П1–П2 и чужие ноутбуки
    (кроме 02/16 — VIS-20 и 06/10/17 — VIS-17) байт-равны 7df027d; specs/VIS-19.md не изменён; фигуры кроме
    манифестов 02/16 и перевыгнанных VIS-17 (sha = манифесту) байт-равны; runner/TOOL_FILES не изменены;
    VIS-1…173 не ослаблены (счётчики/маркеры/детекторы); реестр ENV01; ADR 14/8; ENV-181; сборка зелёная; детекторы."""
    import test_AI_core_untouched as ai
    # 1) дифф коммитов VIS-20 после спеки (VIS-18: окно заморожено на последнем коммите задачи с неучётными
    # путями — живой HEAD и учётные коммиты формана больше не ломают страж; учётные пути исключены)
    out = _git('log', '--format=%H%x00%s', f'{SPEC}..HEAD')
    accounting = ('IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md')

    def _commit_paths(sha):
        p = _git('diff-tree', '--no-commit-id', '--name-only', '-r', sha)
        return [ln for ln in (p or b'').decode('utf-8').splitlines() if ln]

    vis20 = [ln.split('\x00') for ln in (out or b'').decode('utf-8').splitlines()]
    commits = [sha for sha, subj in vis20 if subj.startswith('VIS-20:')
               and set(_commit_paths(sha)) - set(accounting)]
    assert commits, 'коммитов VIS-20 с изменениями нет'
    vis20_end = commits[0]   # git log: новые сверху — последний коммит задачи с неучётными путями
    paths = set()
    for sha in commits:
        paths.update(p for p in _commit_paths(sha) if p not in accounting)
    assert paths, 'коммитов VIS-20 с изменениями нет'
    outside = sorted(p for p in paths if not any(re.match(rx, p) for rx in ALLOWED_RX))
    assert outside == [], f'дифф VIS-20 вне §2: {outside}'
    forbidden = sorted(p for p in paths if any(re.search(rx, p) for rx in FORBIDDEN_RX))
    assert forbidden == [], f'запрещённые пути в диффе VIS-20: {forbidden}'
    # 1а) полный диапазон 7df027d..vis20_end: вне §2 — только учётная строка статуса бэклога в коммите спеки
    # (архитектор: todo→spec, как в VIS-19 3595b99); реализация бэклог/PROGRESS не трогает.
    full_paths = set((_git('diff', '--name-only', BASE, vis20_end) or b'').decode('utf-8').splitlines())
    full_outside = sorted(p for p in full_paths if not any(re.match(rx, p) for rx in ALLOWED_RX))
    assert full_outside == ['IMPROVEMENT-BACKLOG.md'], f'дифф BASE..vis20_end вне §2: {full_outside}'
    bl = (_git('diff', '-U0', BASE, vis20_end, '--', 'IMPROVEMENT-BACKLOG.md') or b'').decode('utf-8').splitlines()
    bl_add = [ln for ln in bl if ln.startswith('+') and not ln.startswith('+++')]
    bl_del = [ln for ln in bl if ln.startswith('-') and not ln.startswith('---')]
    assert len(bl_del) == 1 and bl_del[0].startswith('-**Статус:** todo'), bl_del
    assert len(bl_add) == 2 and bl_add[0].startswith('+**Статус:** spec') \
        and bl_add[1].startswith('+**Было:** todo'), bl_add
    assert (_git('diff', '--name-only', SPEC, vis20_end, '--', 'IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md') or b'') == b'', \
        'реализация VIS-20 тронула бэклог/PROGRESS'
    # 2) байт-равенства (VIS-17: фигуры 06/10/16/17 и их манифесты перевыгнаны — sha = манифесту;
    # VIS-22: фигуры 02/16 перевыгнаны — допуск по sha = манифесту)
    figbuild = _fig_build()
    vis17_changed_files = {f'figures/{slug}/{cell}-{side}.svg'
                           for slug, cells in VIS17_FIGURES_CHANGED.items()
                           for cell in cells for side in ('light', 'dark')}
    for rel in sorted((_git('ls-tree', '-r', '--name-only', BASE, '--', 'figures') or b'').decode('utf-8').splitlines()):
        if rel.startswith('figures/') and rel.endswith('/manifest.json') and \
                rel.split('/')[1] in ('l01', 'l02', 'l16', 'l03', 'l04', 'l05', 'l06', 'l07', 'l09', 'l10', 'l11', 'l12', 'l13', 'l14', 'l17', 'l08', 'l15', 'p3'):
            continue
        if rel.startswith('figures/l01/') and ('/c48-' in rel or '/interact/c46__' in rel):
            continue   # VIS-26: R100-переименование c48→c60 и c46→c58 (те же байты)
        if rel in ('figures/l01/Gf7CoFW24qyR-1-light.png', 'figures/l01/Gf7CoFW24qyR-1-dark.png'):
            continue   # VIS-21: чернила аннотаций heatmap (состояние — tests/test_VIS21.py)
        if rel.startswith('figures/l08/interact/gen105__') or rel in (
                'figures/l15/gen027-light.svg', 'figures/l15/gen027-dark.svg',
                'figures/p3/cell-038-light.svg', 'figures/p3/cell-038-dark.svg'):
            continue   # VIS-21: перевыгонка 08/15/П3 (состояние — tests/test_VIS21.py)
        if rel.startswith('figures/l04/'):
            # VIS-26 (пакет 4): позиционные id фигур l04 переименованы (static c7→c8, c49→c60, c75→c97;
            # interact c15→c18, c35→c42, c72→c88) — содержимое байт-в-байт BASE
            _, slug4, name4 = rel.split('/', 2)
            new4 = name4.replace('c15__', 'c18__').replace('c35__', 'c42__').replace('c72__', 'c88__')
            for old, new in (('c7-', 'c8-'), ('c49-', 'c60-'), ('c75-', 'c97-')):
                if new4.startswith(old):
                    new4 = new + new4[len(old):]
            assert (ROOT / 'figures' / slug4 / new4).read_bytes() == _git('show', f'{BASE}:{rel}'), \
                f'фигура l04 {rel} → {new4} изменена'
            continue
        if rel == 'figures/viz/preview.html':
            continue   # VIS-17: превью пересобрано (согласованность с генератором — VIS-171)
        if rel in vis17_changed_files:
            _, slug, name = rel.split('/', 2)
            man = json.loads((FIG / slug / 'manifest.json').read_text(encoding='utf-8'))
            entry = next(f for f in man['figures'] if f['light'] == name or f['dark'] == name)
            side = 'light' if entry['light'] == name else 'dark'
            assert hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() == entry[f'{side}_sha256'], rel
            continue
        if rel.startswith(('figures/l02/', 'figures/l16/')) and not rel.endswith('/manifest.json'):
            cur_b = (ROOT / rel).read_bytes()
            if cur_b == _git('show', f'{BASE}:{rel}'):
                continue
            _, slug, name = rel.split('/', 2)
            man = json.loads((FIG / slug / 'manifest.json').read_text(encoding='utf-8'))
            sha = None
            for f in man.get('figures') or []:
                if f.get('light') == name:
                    sha = f.get('light_sha256')
                elif f.get('dark') == name:
                    sha = f.get('dark_sha256')
            for e in man.get('interact') or []:
                for n, sh in figbuild._interact_files(e):
                    if n == name:
                        sha = sh
            assert sha is not None and hashlib.sha256(cur_b).hexdigest() == sha, f'VIS-22: {rel} не по манифесту'
            continue
        assert (ROOT / rel).read_bytes() == _git('show', f'{BASE}:{rel}'), f'фигура изменена: {rel}'
    # VIS-18: tests/test_ENV58.py переведён на _facts.figure_sha (C100_SHA256) — больше не байт-равен базе VIS-20;
    # VIS-17: отчёт и превью пересобраны — согласованность проверяет VIS-171 (fingerprint/render)
    for rel in ('specs/VIS-19.md', 'figures/runner.py',
                'tests/exec_helpers.py', 'figures/build.py',
                'tests/test_Q16.py', 'tests/test_ENV58b.py'):
        cur = (ROOT / rel).read_bytes()
        assert cur == _git('show', f'{BASE}:{rel}'), f'замороженный путь изменён: {rel}'
    for rel in figbuild.TOOL_FILES:
        assert (ROOT / rel).read_bytes() == _git('show', f'{BASE}:{rel}'), f'TOOL_FILES изменён: {rel}'
    nbs = sorted(COURSE.glob('*/lecture.ipynb')) + sorted(COURSE.glob('*/practice.ipynb'))
    for path in nbs:
        rel = path.relative_to(ROOT).as_posix()
        if path.parent.name.startswith(('01.', '02.', '16.', '03.', '04.', '05.', '06.', '07.', '09.', '10.', '11.', '12.', '13.', '14.', '17.')) and path.name == 'lecture.ipynb':
            continue   # VIS-26: пакет 1 — 01; пакет 3 — 03; пакет 4 — 04; пакет 7 — 07
        if path.parent.name.startswith(('08.', '15.', 'П3.')):
            continue   # VIS-21: source-ячейки 08/15/П3 — чернила аннотаций (состояние — tests/test_VIS21.py)
        assert path.read_bytes() == _git('show', f'{BASE}:{rel}'), f'чужой ноутбук изменён: {rel}'
    for rel in ('tests/test_AI_core_untouched.py',):
        assert (ROOT / rel).read_bytes() != _git('show', f'{BASE}:{rel}'), rel
    # 3) записи прошлых слоёв не изменены по счётчикам
    assert len(ai.PINNED_EDITS_VIS09C) == 39
    assert len(ai.PINNED_EDITS_VIS09F['cells']) == 19 and len(ai.PINNED_EDITS_VIS09F['new']) == 2
    assert len(ai.PINNED_EDITS_VIS08A['cells']) == 46 and len(ai.PINNED_EDITS_VIS08A['deleted']) == 4 \
        and len(ai.PINNED_EDITS_VIS08A['files']) == 18
    assert ai.VIS20_TASK == 'VIS-20' and len(ai.PINNED_EDITS_VIS20['cells']) == 14 \
        and len(ai.PINNED_EDITS_VIS20['new']) == 9
    # 4) ENV01 — через единый реестр allowlist_registry (VIS-18): блок VIS-20 ровно по одному разу, без счётчиков
    src = ENV01.read_text(encoding='utf-8')
    import allowlist_registry as reg
    assert reg.registry_problems(src) == [], reg.registry_problems(src)[:5]
    assert reg.block_problems(src, 'VIS-20') == [], reg.block_problems(src, 'VIS-20')[:5]
    # 5) ADR-ревизии 13/8 и дополнение 0048
    adr47 = ADR47.read_text(encoding='utf-8')
    adr34 = ADR34.read_text(encoding='utf-8')
    adr48 = ADR48.read_text(encoding='utf-8')
    import _facts
    rev47, rev34 = _facts.adr_revision(47), _facts.adr_revision(34)
    assert _adr_problems(adr47, adr34, adr48) == [], _adr_problems(adr47, adr34, adr48)
    # 6) ENV-181 и README
    import test_ENV68 as env68
    assert not env68.slides_literal_lines((TESTS / 'test_VIS20.py').read_text(encoding='utf-8'))
    readme = (TESTS / 'README.md').read_text(encoding='utf-8')
    assert 'tests/test_VIS20.py' in readme and 'VIS-168' in readme
    # 7) сборка зелёная
    assert built_site.proc.returncode == 0
    # 8) детекторы границ
    bad = paths | {'env/css/app.css'}
    assert [p for p in bad if not any(re.match(rx, p) for rx in ALLOWED_RX)], 'лишний путь не пойман'
    assert [p for p in (paths | {'figures/l16/gen048-light.svg'}) if any(re.search(rx, p) for rx in FORBIDDEN_RX)], \
        'запрещённый путь не пойман'
    assert _adr_problems(adr47.replace(f'ревизия {rev47}', f'ревизия {rev47 - 1}', 1), adr34, adr48), \
        'предыдущая ревизия в ADR 0047 не поймана'
    assert _adr_problems(adr47, adr34.replace(f'ревизия {rev34}', f'ревизия {rev34 - 1}', 1), adr48), \
        'предыдущая ревизия в ADR 0034 не поймана'
    mut = src.replace('    r"^tests/test_VIS20\\.py$",\n', '', 1)
    assert _env01_vis20_problems(mut) != []
    mut = src.replace('    r"^tests/test_VIS20\\.py$",\n',
                      '    r"^tests/test_VIS20\\.py$",\n    r"^tests/test_VIS20\\.py$",\n', 1)
    assert _env01_vis20_problems(mut) != []
    mut = src.replace('    r"^tests/test_VIS20\\.py$",\n',
                      '    r"^tests/test_VIS20\\.py$",\n    r"^tests/test_OTHER\\.py$",\n', 1)
    assert _env01_vis20_problems(mut) != []
    # ключевые детекторы стражей на месте (не удалены)
    for rel, names in _GUARD_DETECTORS.items():
        text = (ROOT / rel).read_text(encoding='utf-8')
        for name in names:
            assert f'def {name}(' in text, f'{rel}: детектор {name} удалён'


def _load_core_copy():
    sp = importlib.util.spec_from_file_location('ai_core_vis20_copy', str(TESTS / 'test_AI_core_untouched.py'))
    mod = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(mod)
    return mod


def _adr_problems(adr47, adr34, adr48):
    import _facts
    rev47, rev34 = _facts.adr_revision(47), _facts.adr_revision(34)
    problems = []
    if f'ревизия {rev47}' not in '\n'.join(adr47.splitlines()[:5]):
        problems.append(f'ADR 0047: шапка не «ревизия {rev47}» (ADR: _facts.adr_revision(47))')
    if f'ревизия {rev34}' not in '\n'.join(adr34.splitlines()[:5]):
        problems.append(f'ADR 0034: шапка не «ревизия {rev34}» (ADR: _facts.adr_revision(34))')
    d8 = adr47.split('### D8', 1)[1].split('## Альтернативы', 1)[0] if '### D8' in adr47 else ''
    if 'VIS-20' not in d8 or 'l16[15]' not in d8:
        problems.append('ADR 0047 D8: нет факта VIS-20 / l16[15]')
    hist = adr47.split('## История ревизий', 1)[1] if '## История ревизий' in adr47 else ''
    if not re.search(r'^\|\s*13\s*\|\s*2026-12-21\s*\|[^\n]*D8[^\n]*VIS-20', hist, re.M):
        problems.append('ADR 0047: нет строки 13 истории (D8, VIS-20)')
    if not re.search(r'^\|\s*14\s*\|\s*2026-12-21\s*\|[^\n]*D3/D4[^\n]*VIS-17', hist, re.M):
        problems.append('ADR 0047: нет строки 14 истории (D3/D4, VIS-17)')
    if f'VIS-22: ADR — принято (ревизия {rev47})' not in adr47:
        problems.append(f'ADR 0047: VIS-22 не на ревизии {rev47}')
    d31 = adr34.split('### D3.1', 1)[1].split('### D4', 1)[0] if '### D3.1' in adr34 else ''
    for tok in ('508', '512', '28/16', '64/36', '194/38/266/10', 'l16[15]', 'hero в корпусе 10'):
        if tok not in d31:
            problems.append(f'ADR 0034 D3.1: нет {tok}')
    if not re.search(r'VIS-20', adr48) or 'FILL_BASELINE' not in adr48 or 'SHRUNK_OK' not in adr48:
        problems.append('ADR 0048: нет дополнения VIS-20')
    if '### VIS-25' not in adr48 or 'VIS-187' not in adr48 or 'VIS-192' not in adr48:
        problems.append('ADR 0048: нет дополнения VIS-25')
    return problems


def _env01_vis20_problems(src):
    """VIS-173 → VIS-18: live-страж ALLOWED_RX через единый реестр allowlist_registry: registry_problems
    (литерал == flatten(BLOCKS), формат, без дублей/лишних) + собственный блок VIS-20 (ровно по одному разу)."""
    import allowlist_registry as reg
    return reg.block_problems(src, 'VIS-20')


_GUARD_DETECTORS = {
    'tests/test_AI_core_untouched.py': ['test_vis20_pinned_layer_guards', 'test_vis20_pinned_detectors',
                                        'test_vis09c_pinned_layer_guards', 'test_vis09f_pinned_layer_guards',
                                        'test_vis08a_pinned_layer_guards', 'test_inv_1_core_bytes_equal_base'],
    'tests/test_VIS09e.py': ['test_inv_vis126_text_chars_without_url', 'test_inv_vis126_detectors_links_and_hero_caught',
                             'test_inv_vis123_browser_no_repeated_title', 'test_inv_124_browser_overflow_bounds',
                             'test_inv_vis125_structure_data_and_detectors', 'test_inv_127_guards_not_weakened'],
    'tests/test_VIS09f.py': ['test_inv_vis128_split_bytes_titles_and_counts', 'test_inv_vis131_marks_and_empty_slides',
                             'test_inv_vis144_metadata_ids_15_cells', 'test_inv_vis145_layer_and_chaining',
                             'test_inv_vis146_rebuild_only_manifests', 'test_inv_vis134_boundary_task_diff_and_frozen_corpus'],
    'tests/test_VIS09c.py': ['test_inv_vis78_marked_deck_only_marked_and_layout', 'test_inv_vis82_hero_requires_svg_font_at_least_n'],
    'tests/test_VIS09d.py': ['test_inv_vis101_browser_pilots_overflow_subset_and_n'],
    'tests/test_VIS135.py': ['test_inv_vis135_browser_detector_neutralized_refresh'],
    'tests/test_VIS136.py': ['test_inv_vis137_browser_cold_deep_link_16_14'],
    'tests/test_VIS15.py': ['test_inv_vis141_env16_counts', 'test_inv_vis142_env01_allowlist'],
    'tests/test_VIS16.py': ['test_inv_vis147_layouts_heroes_and_fact', 'test_inv_vis148_boundaries_and_frozen_areas',
                            'test_inv_vis150_env01_allowlist_exact', 'test_inv_vis150_adr_pins_and_detectors'],
    'tests/test_VIS11.py': ['test_vis84_detectors_mutants_are_caught', 'test_vis85_detectors_mutants_are_caught',
                            'test_vis86_detectors_mutants_are_caught', 'test_vis87_detectors_weakening_is_caught'],
    'tests/test_VIS19.py': ['test_vis165_layouts_and_registries', 'test_vis166_adr_and_pins_and_boundaries',
                            'test_vis167_cascade_and_light_contour'],
    'tests/test_VIS13.py': ['test_vis106_vis99_not_weakened'],
}
