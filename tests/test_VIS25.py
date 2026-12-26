"""VIS-25 — колода 02 по плану заказчика: 28 слайдов, 16 тезисов, 6 новых концептуальных схем, 24 переписанных
md-ячейки (VIS-30: их тексты живут в 23 клонах slides-only слоя, оригиналы восстановлены к базе), 172 ячейки,
64 метки. Инварианты VIS-187…VIS-192 (specs/VIS-25.md §3.1–3.9, §5). Тест не содержит
литерала «slides N» (ENV-181)."""
import copy
import hashlib
import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TESTS = ROOT / 'tests'
FIG = ROOT / 'figures'
COURSE = ROOT / '1. Дизайн и анализ экспериментов'
DEC = ROOT / 'docs' / 'decisions'
TOKENS = json.loads((ROOT / 'design' / 'tokens.json').read_text(encoding='utf-8'))

NB02 = COURSE / '02. Введение в тестирование гипотез и дизайн AB' / 'lecture.ipynb'
SPEC = ROOT / 'specs' / 'VIS-25.md'
VIS25_BASE = '65f83cd'
END28 = '76423b4'      # VIS-28: закрытие тестов (отчёт тестера); env/js/render.js и env/css/app.css изменены VIS-28
MATH01 = 'a421bbd7'    # MATH-01: css/render/presenter/read изменены после VIS-28; снимок сверки — a421bbd7
L0103 = '__L0103__'    # L01-03: css/render — скролл в обёртке li-scroll; отдельный снимок сверки
VIS26_POST = 'd40d527cea8cb8498cc117157b2e09879031c2b7'   # VIS-26 пакет 1: перевыгонка l01, отчёт/baseline
# VIS-28 (14e31fa) законно изменил эти замороженные для VIS-25 файлы; после END28 они заморожены (== снимок END28).
VIS28_ENV_CHANGED = ('env/css/app.css', 'env/js/render.js')

NEW_MD = ['vis25-02-intro', 'vis25-02-ideal', 'vis25-02-evidence', 'vis25-02-goals', 'vis25-02-sides',
          'vis25-02-designs', 'vis25-02-errors', 'vis25-02-mde', 'vis25-02-sample-size', 'vis25-02-ztest',
          'vis25-02-ttest', 'vis25-02-chi2', 'vis25-02-mw', 'vis25-02-bootstrap', 'vis25-02-homogeneity',
          'vis25-02-randomization-violations']
NEW_CODE = ['vis25-02-fig-ab', 'vis25-02-fig-universes', 'vis25-02-fig-pyramid', 'vis25-02-fig-randomization',
            'vis25-02-fig-why-random', 'vis25-02-fig-criterion']
NEW_ALL = NEW_MD + NEW_CODE
REWRITTEN = ['#0', 'pCN3YAobmTzY', 'uXne4pn7mQgA-2', 'uXne4pn7mQgA-3', 'rSIMbd32tDQs', 'TuElxZDcuxFN',
             'R-nEelZILGkU', 'Yu17ZIC7SgiU', 'mrFtwesiSkdM', 'yrhf9Bwpp1ul', 'vis20-02-formalization-plan',
             'C7EexPnndybG', 'vis20-02-metrics-plan', 'q6VH4dXpdLVi', 'uTzY45NLdXCm', 'H3bKpU2gdh2H',
             'ZM2mdk8vdkwn', '--d4eWgNUL7o', 'UgEBVPWRdk0F', '4qCsn_nmdoaq', 'mSGKrYOpd3Qx', '0TbNDT6sd4LV',
             'c102', 'c110']
TITLES = [
    '02. Введение в тестирование гипотез и дизайн A/B', 'Зачем нужны эксперименты и рандомизация',
    'Идеальный эксперимент: две параллельные вселенные', 'Уровни уверенности доказательства',
    'Рандомизация как решение проблемы сравнения', 'Почему рандомизация работает и что может пойти не так',
    'Полный цикл и задачи тестирования', 'Разные задачи статистического тестирования',
    'Проверка различий, эквивалентности и non-inferiority', 'Односторонние и двусторонние гипотезы',
    'Fixed Horizon, Sequential Testing, Adaptive Designs', 'Формализация и дизайн эксперимента',
    'Метрики и единицы измерения эффекта', 'Ошибки первого и второго рода', 'MDE — минимально обнаруживаемый эффект',
    'Расчёт размера выборки', 'Выбор и применение статистического критерия', '$z$-тест', '$t$-тест',
    r'$\chi^2$-тест', 'Mann–Whitney $U$ test', 'Бутстреп', 'Проверка корректности анализа',
    'Практические проблемы эксперимента', 'Проблема подглядывания (peeking problem)', 'Нарушение гомогенности',
    'Нарушения рандомизации', 'Итоги: от бизнес-гипотезы к обоснованному решению']
LAYOUTS = ['title'] + ['hero'] * 4 + ['text'] * 3 + ['hero'] * 2 + ['text'] * 4 + ['hero'] + ['text'] * 9 + ['hero'] + ['text'] * 3
SECTIONS = (['02. Введение в тестирование гипотез и дизайн A/B'] + ['Зачем нужны эксперименты и рандомизация'] * 5
            + ['Полный цикл и задачи тестирования'] * 5 + ['Формализация и дизайн эксперимента'] * 5
            + ['Выбор и применение статистического критерия'] * 6 + ['Проверка корректности анализа']
            + ['Практические проблемы эксперимента'] * 5)
HERO_TC = {1: 240, 2: 265, 3: 272, 4: 270, 8: 205, 9: 262, 14: 181, 24: 233}
# Замер VIS-25 (site_build/env/data/l02.json): видимый текст каждого слайда и число fragment-ячеек.
EXPECTED_TC = {0: 287, 1: 240, 2: 265, 3: 272, 4: 270, 5: 472, 6: 791, 7: 733, 8: 205, 9: 262, 10: 764,
               11: 825, 12: 1021, 13: 328, 14: 181, 15: 787, 16: 583, 17: 354, 18: 431, 19: 432, 20: 491,
               21: 604, 22: 517, 23: 893, 24: 233, 25: 716, 26: 1030, 27: 744}
FRAGMENTS = {0: 0, 1: 2, 2: 1, 3: 1, 4: 1, 5: 1, 6: 1, 7: 1, 8: 2, 9: 2, 10: 1, 11: 1, 12: 1, 13: 2, 14: 2,
             15: 0, 16: 2, 17: 2, 18: 2, 19: 2, 20: 2, 21: 2, 22: 2, 23: 1, 24: 2, 25: 0, 26: 0, 27: 0}
HEROES = [('l01', 9, 'sMhHp7OSHyG4'), ('l01', 11, 'c60'), ('l01', 15, 'vis26-01-fig-tboot'), ('l02', 1, 'vis25-02-fig-ab'), ('l02', 2, 'vis25-02-fig-universes'),
          ('l02', 3, 'vis25-02-fig-pyramid'), ('l02', 4, 'vis25-02-fig-randomization'),
          ('l02', 8, 'c15'), ('l02', 9, 'c18'), ('l02', 14, '2GdBVwDU2DAP'), ('l02', 24, 'c100'),
          ('l03', 7, 'gen012'), ('l03', 16, 'gen029'), ('l03', 23, 'gen039'), ('l03', 29, 'gen054'),
          ('l03', 33, 'gen059'), ('l05', 18, 'b14-plot'), ('l16', 10, 'gen048'), ('l16', 15, 'b10d-funnel')]
CARDS = {
    0: ['vis30-02-t-c0'], 1: ['vis30-02-t-pCN3YAobmTzY', 'vis25-02-fig-ab', 'vis25-02-intro'],
    2: ['vis25-02-fig-universes', 'vis25-02-ideal'], 3: ['vis25-02-evidence', 'vis25-02-fig-pyramid'],
    4: ['vis25-02-fig-randomization', 'vis30-02-t-uXne4pn7mQgA-2'], 5: ['vis25-02-fig-why-random', 'vis30-02-t-uXne4pn7mQgA-3'],
    6: ['vis30-02-t-rSIMbd32tDQs', 'vis20-02-pipeline-plan'], 7: ['vis30-02-t-TuElxZDcuxFN', 'ux2SehMCKRT6'],
    8: ['vis30-02-t-R-nEelZILGkU', 'vis25-02-goals', 'c15'], 9: ['vis30-02-t-Yu17ZIC7SgiU', 'vis25-02-sides', 'c18'],
    10: ['vis30-02-t-mrFtwesiSkdM', 'vis25-02-designs'], 11: ['vis30-02-t-yrhf9Bwpp1ul', 'vis30-02-t-vis20-02-formalization-plan'],
    12: ['vis30-02-t-C7EexPnndybG', 'vis30-02-t-vis20-02-metrics-plan'], 13: ['vis30-02-t-q6VH4dXpdLVi', 'vis25-02-errors', 'E2tV7JY0ibGs'],
    14: ['vis30-02-t-uTzY45NLdXCm', 'vis25-02-mde', '2GdBVwDU2DAP'], 15: ['vis25-02-sample-size'],
    16: ['vis30-02-t-H3bKpU2gdh2H', 'vis30-02-t-ZM2mdk8vdkwn', 'vis25-02-fig-criterion'],
    17: ['OzbHpIzQUOvs', 'vis25-02-ztest', 'uDE0R3oOeeMP'],
    18: ['A-r6XjYfUTiB', 'vis25-02-ttest', 'iGIwYXzdEJtL'],
    19: ['JzbqcXGjUnYb', 'vis25-02-chi2', 'JNAjYPDtFpqr'],
    20: ['ctYfLI8rUO9H', 'vis25-02-mw', 'wSztvHafQ2z0'],
    21: ['qyv9t7hDUztC', 'vis25-02-bootstrap', 'Cqjv9hNrZXpa'],
    22: ['vis30-02-t-UgEBVPWRdk0F', 'vis30-02-t-4qCsn_nmdoaq', 'ccHNAKI-eeR2'],
    23: ['vis30-02-t-mSGKrYOpd3Qx', 'vis30-02-t-0TbNDT6sd4LV'], 24: ['YDS4seyU6t9u', 'c100', 'vis30-02-t-c102'],
    25: ['vis25-02-homogeneity'], 26: ['vis25-02-randomization-violations'], 27: ['vis30-02-t-c110'],
}

FIG_IDS = NEW_CODE + ['c15', 'c18', 'E2tV7JY0ibGs', '2GdBVwDU2DAP', 'uDE0R3oOeeMP', 'iGIwYXzdEJtL',
                      'JNAjYPDtFpqr', 'wSztvHafQ2z0', 'Cqjv9hNrZXpa', 'ccHNAKI-eeR2', 'c100']
FILL_DEBT = {'l02': {10}, 'l16': set()}
SHRUNK = {'l02': {16}, 'l16': set()}
MARK_REMOVED = ['uXne4pn7mQgA', 'vis20-02-test-goals', 'vis20-02-test-direction', 'F5iuu1ofk41B',
                'v3-02-sample-size', 'v3-02-ztest', 'vis20-02-ttest-lead', 'v3-02-ttests', '--ELfN5-UO55',
                'vis20-02-nonparam-plan', 'v3-02-chi2', 'vis20-02-mw-lead', 'v3-02-mw',
                'vis20-02-bootstrap-lead', 'v3-02-bootstrap']


def _src(c):
    s = c.get('source', '')
    return ''.join(s) if isinstance(s, list) else (s or '')


def _cell_id(c):
    return (c.get('metadata') or {}).get('id') or c.get('id')


def _by_id(cells, cid):
    return next((c for c in cells if _cell_id(c) == cid), None)


def _nb():
    return json.loads(NB02.read_text(encoding='utf-8'))


def _mod(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _env(built_site):
    assert built_site.proc.returncode == 0, (built_site.proc.stderr or '')[-1500:]
    env_dir = built_site.out / 'env'
    manifest = json.loads((env_dir / 'manifest.json').read_text(encoding='utf-8'))
    datas = {l['slug']: json.loads((env_dir / 'data' / f"{l['slug']}.json").read_text(encoding='utf-8'))
             for l in manifest['lessons']}
    return env_dir, manifest, datas


def _ai():
    return _mod('ai_vis25_copy', TESTS / 'test_AI_core_untouched.py')


_V19 = {}


def _v19():
    if 'm' not in _V19:
        _V19['m'] = _mod('vis19_for_vis25', TESTS / 'test_VIS19.py')
    return _V19['m']


def _out_text(c):
    """Весь видимый текст выводов code-ячейки: stream/text + text/plain из data."""
    parts = []
    for o in c.get('outputs') or []:
        if not isinstance(o, dict):
            continue
        t = o.get('text')
        if isinstance(t, list):
            parts.append(''.join(str(x) for x in t))
        elif isinstance(t, str):
            parts.append(t)
        for mime, v in (o.get('data') or {}).items():
            if str(mime).startswith('text/'):
                parts.append(''.join(v) if isinstance(v, list) else str(v))
    return '\n'.join(parts)


# ---------------------------------------------------------------- VIS-187: состав колоды

def _vis187_problems(datas, manifest, build):
    problems = []
    d = datas['l02']
    slides = d['deck']['slides']
    if len(slides) != 28:
        problems.append(f'02: {len(slides)} слайдов != 28')
    if [s['title'] for s in slides] != TITLES:
        problems.append('02: заголовки != §3.1')
    if [s['layout'] for s in slides] != LAYOUTS:
        problems.append(f'02: layouts {[s["layout"] for s in slides]} != §3.1')
    if [s['section'] for s in slides] != SECTIONS:
        problems.append('02: секции != S1–S6')
    if len({s['section'] for s in slides[1:]}) != 6:
        problems.append('02: H2-секций не 6')
    for n, ids in CARDS.items():
        if n >= len(slides):
            problems.append(f'02-{n}: слайда нет')
            continue
        got = [_cell_id(c) for c in d['cells'] if c['i'] in slides[n]['cells']]
        if got != ids:
            problems.append(f'02-{n}: ячейки {got} != {ids}')
    for n, tc in HERO_TC.items():
        if n >= len(slides):
            problems.append(f'02-{n}: слайда нет')
            continue
        s = slides[n]
        if s['layout'] != 'hero' or s['figures'] != 1 or s['text_chars'] != tc or tc > 280:
            problems.append(f'02-{n}: hero {s["layout"]}/{s["figures"]}/{s["text_chars"]} != hero/1/{tc}')
    lay02 = {k: sum(1 for s in slides if s['layout'] == k) for k in ('title', 'columns', 'text', 'hero')}
    if lay02 != {'title': 1, 'columns': 0, 'text': 19, 'hero': 8}:
        problems.append(f'02: layouts {lay02} != 1/0/19/8')
    if [s['fragments'] for s in slides] != [FRAGMENTS[n] for n in range(28)]:
        problems.append(f'02: fragments {[s["fragments"] for s in slides]} != §3.1')
    if [s['text_chars'] for s in slides] != [EXPECTED_TC[n] for n in range(28)]:
        problems.append('02: text_chars != замеру (287; герои 240…233; 11/12/23 = 825/1021/893)')
    layouts = {}
    for dd in datas.values():
        for s in dd['deck']['slides']:
            layouts[s['layout']] = layouts.get(s['layout'], 0) + 1
    if layouts != {'title': 112, 'columns': 2, 'text': 382, 'hero': 19}:
        problems.append(f'layouts корпуса {layouts}')
    if sum(len(dd['deck']['slides']) for dd in datas.values()) != 515:
        problems.append('deck_total != 515')
    heroes = []
    for slug, dd in datas.items():
        by_i = {c['i']: c for c in dd['cells']}
        for s in dd['deck']['slides']:
            if s['layout'] == 'hero':
                fids = [by_i[i].get('id') for i in s['cells'] if by_i[i].get('figures')]
                heroes.append((slug, s['n'], fids[0] if len(fids) == 1 else None))
    if heroes != HEROES:
        problems.append(f'герои {heroes} != §3.1')
    for dd in datas.values():
        for s in dd['deck']['slides']:
            md = [c.get('source') or '' for c in dd['cells'] if c['i'] in s['cells'] and c.get('type') == 'markdown']
            tc = sum(build._text_chars(x) for x in md)
            if tc != s['text_chars']:
                problems.append(f'text_chars слайда {s["n"]} != пересчёту')
    if d['deck']['slides'][0]['text_chars'] != 287:
        problems.append('02-0 text_chars != 287')
    # hero-условия §2.5 по данным сборки: 1 фигурная ячейка/1 изображение, aspect > 1.2, кегль в слоте >= N
    limits = build._slide_limits()
    for slug, dd in datas.items():
        by_i = {c['i']: c for c in dd['cells']}
        for s in dd['deck']['slides']:
            if s['layout'] != 'hero':
                continue
            figcells = [by_i[i] for i in s['cells'] if by_i[i].get('figures')]
            if len(figcells) != 1:
                problems.append(f'{slug}[{s["n"]}]: hero-фигурных ячеек {len(figcells)} != 1')
                continue
            cell = figcells[0]
            aspect = (cell.get('figure_aspects') or [None])[0]
            min_font = build._cell_figure_min_font(cell, None, None)
            count = build._cell_figure_count(cell, None, None)
            slot_w = (min(limits['canvas_w'] - 2 * limits['canvas_pad'],
                          build.SLIDE_HERO_HEIGHT_FRAC * build.SLIDE_HERO_BODY_H * aspect)
                      if aspect else None)
            font_ok = min_font is None or (slot_w is not None
                                           and min_font * slot_w / build.SLIDE_FIG_VB >= limits['font_min'])
            if (s['text_chars'] > limits['hero_max_text_chars'] or aspect is None
                    or aspect <= limits['hero_min_aspect'] or count != 1 or not font_ok):
                problems.append(f'{slug}[{s["n"]}]: hero-условия не выполнены '
                                f'(tc={s["text_chars"]}, aspect={aspect}, count={count}, min_font={min_font})')
    # _recompute_layouts по 24 колодам == данным сборки
    v19 = _v19()
    for slug, dd in datas.items():
        recalc = v19._recompute_layouts(dd, build)
        got = [(a['n'], a['layout'], a['figures'], a['text_chars']) for a in recalc]
        want = [(b['n'], b['layout'], b['figures'], b['text_chars']) for b in dd['deck']['slides']]
        if got != want:
            problems.append(f'{slug}: _recompute_layouts != данных сборки')
    return problems


def test_vis187_deck_composition(built_site):
    """VIS-187: колода 02 — 28 слайдов §3.1 (заголовки/layout/ячейки/секции/герои), layouts корпуса 181/36/276/13
    (VIS-26), героев 13, колода 506; text_chars героев и 02-0=287, пересчёт text_chars. Детекторы."""
    build = _mod('env_build_vis25', ROOT / 'env' / 'build.py')
    _, manifest, datas = _env(built_site)
    assert _vis187_problems(datas, manifest, build) == [], _vis187_problems(datas, manifest, build)[:8]
    mut = copy.deepcopy(datas)
    mut['l02']['deck']['slides'].pop(26)
    assert _vis187_problems(mut, manifest, build), 'пропажа слайда не поймана'
    mut = copy.deepcopy(datas)
    mut['l02']['deck']['slides'][8]['layout'] = 'text'
    assert _vis187_problems(mut, manifest, build), 'смена layout не поймана'
    mut = copy.deepcopy(datas)
    mut['l02']['deck']['slides'][1]['title'] = 'чужой'
    assert _vis187_problems(mut, manifest, build), 'подмена title не поймана'
    mut = copy.deepcopy(datas)
    mut['l02']['deck']['slides'][16]['cells'] = mut['l02']['deck']['slides'][17]['cells']
    assert _vis187_problems(mut, manifest, build), 'подмена ячеек не поймана'
    mut = copy.deepcopy(datas)
    mut['l02']['deck']['slides'][27]['section'] = 'чужой блок'
    assert _vis187_problems(mut, manifest, build), 'подмена секции не поймана'
    mut = copy.deepcopy(datas)
    mut['l02']['deck']['slides'][2]['text_chars'] = 281
    assert _vis187_problems(mut, manifest, build), 'text_chars > 280 не пойман'


# ---------------------------------------------------------------- VIS-188: тексты, formulation

KEY_PHRASES = {
    'vis25-02-goals': ['Superiority', 'Non-inferiority', 'Equivalence (TOST)', 'незначимый тест на различие не доказывает эквивалентность'],
    'vis25-02-sides': ['Двусторонний тест', 'Левосторонний тест', 'Правосторонний тест', 'Направление выбирают до теста'],
    'vis25-02-designs': ['Fixed Horizon', 'Sequential Testing', 'Adaptive Designs', 'always-valid inference', 'multi-armed bandit'],
    'vis25-02-errors': [r'P(\text{отвергнуть } H_0 \mid H_0 \text{ верна})', r'P(\text{не отвергнуть } H_0 \mid H_1 \text{ верна})', '1-\\beta'],
    'vis25-02-mde': [r'\mathrm{MDE} = \left(z_{1-\alpha} + z_{1-\beta}\right)\sigma\sqrt{2/n}'],
    'vis25-02-ztest': [r'\sigma', 'ЦПТ', '0.040', '0.951'],
    'vis25-02-ttest': ['Уэлч', 'ttest_ind(equal_var=False)', 'ttest_rel', 'Парный тест'],
    'vis25-02-chi2': ['E_i \\ge 5', 'Поправка Йейтса', '2×2', '0.050', '0.997'],
    'vis25-02-mw': ['Не про средние', 'реагирует на форму', '0.050', '0.830', 'P(T>C)'],
    'vis25-02-bootstrap': ['с возвращением', 'общему среднему', 'объединять группы нельзя', 'максимум'],
    'vis25-02-randomization-violations': ['SRM — Sample Ratio Mismatch', r'\chi^2$-тестом согласия', 'кумулятивно каждый день', 'Порог строже', '1.28', '5.2e-05', 'объединяют в одну', 'Размер выборки'],
    'vis25-02-homogeneity': ['Гомогенность', 'Ручная гомогенность', 'после эксперимента', 'без правила нельзя', 'смещение отбора'],
    'ZM2mdk8vdkwn': ['не вероятность того, что $H_0$ верна', 'Параметрические', 'Непараметрические'],
    '#0': ['1. Зачем нужны эксперименты и рандомизация.', '6. Практические проблемы эксперимента.'],
    'c110': ['незначимый результат — не доказательство отсутствия эффекта'],
    'c102': ['21.4% вместо 5%', 'последовательные методы'],
}
NUM_TOKENS = {'vis25-02-sample-size': ['115 520', '57 760', '12 дней', '10%', '5%', '80%'],
              'vis25-02-randomization-violations': ['1.28%', '5.2e-05'],
              'vis25-02-errors': ['2.5', '0.05', '0.20'],
              'vis25-02-ztest': ['0.040', '0.951'],
              'vis25-02-chi2': ['0.050', '0.997'],
              'vis25-02-mw': ['0.050', '0.830'],
              'c102': ['14', '21.4%', '5%']}
# Числа, которые обязаны быть подтверждены выводом конкретной code-ячейки (source/вывод корпуса — недостаточно).
NEED_OUT = {'c40': ['115 520', '57 760', '10 000'],
            'c100': ['21.4%'],
            'ccHNAKI-eeR2': ['0.045', '0.05', '0.792'],
            'uDE0R3oOeeMP': ['0.040', '0.951'],
            'JNAjYPDtFpqr': ['0.050', '0.997'],
            'wSztvHafQ2z0': ['0.050', '0.830'],
            'c107': ['1.28%', '5.2e-05']}
_SPEC_SRC = {}


def _spec_sources():
    """Эталоны §3.2 из specs/VIS-25.md: id → дословный source (24 переписанных + 16 новых markdown-ячеек)."""
    if 's' not in _SPEC_SRC:
        lines = SPEC.read_text(encoding='utf-8').splitlines()
        i0 = next(i for i, l in enumerate(lines) if l.startswith('#### Существующие ячейки'))
        i1 = next(i for i, l in enumerate(lines) if l.startswith('Метки новых markdown-ячеек'))
        out = {}
        i = i0 + 1
        while i < i1:
            m = re.match(r'^\*\*`([^`]+)`[^*]*\*\*:?\s*(.*)$', lines[i])
            if m:
                cid0, rest = m.group(1), m.group(2).strip()
                m2 = re.match(r'^`(.+)`$', rest)
                if m2:
                    out[cid0] = m2.group(1)
                elif rest == '':
                    j = i + 1
                    while j < i1 and not lines[j].startswith('```'):
                        j += 1
                    k = j + 1
                    while k < i1 and not lines[k].startswith('```'):
                        k += 1
                    out[cid0] = '\n'.join(lines[j + 1:k])
                    i = k
            i += 1
        _SPEC_SRC['s'] = out
    return _SPEC_SRC['s']


def _verbatim_cell(cells, cid):
    """Ячейка-носитель тезиса VIS-25: после VIS-30 текст переписанных md живёт в клоне vis30-02-t-<id>,
    оригиналы восстановлены к базе; у `--d4eWgNUL7o` клона нет (тезис удалён из чтения)."""
    if cid == '--d4eWgNUL7o':
        return None
    clone = _by_id(cells, 'vis30-02-t-c0' if cid == '#0' else 'vis30-02-t-' + cid)
    if clone is not None:
        return clone
    return cells[0] if cid == '#0' else _by_id(cells, cid)


def _vis188_problems(nb, build):
    problems = []
    cells = nb['cells']
    if len(cells) != 172:
        problems.append(f'ячеек {len(cells)} != 172')
    # source 40 md-ячеек == эталонам §3.2 дословно (не по sha слоя — независимая сверка со спекой);
    # после VIS-30 23 переписанных тезиса живут в клонах, тезис `--d4eWgNUL7o` удалён из чтения.
    spec_src = _spec_sources()
    if len(spec_src) != 40:
        problems.append(f'эталон §3.2 распознан не полностью: {len(spec_src)} != 40')
    for cid, want in spec_src.items():
        if cid == '--d4eWgNUL7o':
            continue   # VIS-30: клона нет, тезис не нужен ни чтению, ни слайдам
        c = _verbatim_cell(cells, cid)
        got = _src(c) if c is not None else None
        if got != want:
            problems.append(f'{cid}: source != эталону §3.2 (дословно)')
    for cid, phrases in KEY_PHRASES.items():
        c = _verbatim_cell(cells, cid)
        if c is None:
            problems.append(f'нет ячейки {cid}')
            continue
        src = _src(c)
        for ph in phrases:
            if ph not in src:
                problems.append(f'{cid}: нет формулировки {ph!r}')
    for cid, toks in NUM_TOKENS.items():
        c = _verbatim_cell(cells, cid)
        src = _src(c) if c is not None else ''
        for t in toks:
            if t not in src:
                problems.append(f'{cid}: нет числа {t!r}')
    # эталонные тексты — по sha слоёв VIS-25 (22 новых) и VIS-30 (23 клона-тезиса)
    ai = _ai()
    for (k, cid), rec in ai.PINNED_EDITS_VIS25['new'].items():
        c = _by_id(cells, cid)
        if c is None or hashlib.sha256(_src(c).encode('utf-8')).hexdigest() != rec['sha256']:
            problems.append(f'{cid}: source != эталону §3.2 (sha VIS-25)')
    for (k, cid), rec in ai.PINNED_EDITS_VIS30['new'].items():
        c = _by_id(cells, cid)
        if c is None or hashlib.sha256(_src(c).encode('utf-8')).hexdigest() != rec['sha256']:
            problems.append(f'{cid}: source != эталону §3.2 (sha VIS-30 клона)')
    # пустая первая строка у 6, 7, 121 — в клонах VIS-30
    for cid in ('uXne4pn7mQgA-2', 'uXne4pn7mQgA-3', 'c110'):
        c = _by_id(cells, 'vis30-02-t-' + cid)
        if c is None or not _src(c).startswith('\n'):
            problems.append(f'vis30-02-t-{cid}: потеряна пустая первая строка')
    # числа на слайдах подтверждены выводами ячеек ноутбука (текст выводов)
    out_text = []
    for c in cells:
        if c.get('cell_type') == 'code':
            for o in c.get('outputs') or []:
                if isinstance(o, dict):
                    t = o.get('text')
                    out_text.append(''.join(t) if isinstance(t, list) else (t or ''))
                    for v in (o.get('data') or {}).values():
                        out_text.append(''.join(v) if isinstance(v, list) else str(v))
    corpus = '\n'.join(out_text) + '\n' + '\n'.join(_src(c) for c in cells if c.get('cell_type') == 'code')
    for tok in ('115520', '57760', '10000', '21.4', '0.045', '0.792', '0.040', '0.951', '0.997', '0.830', '1.28', '5.2'):
        if tok not in corpus.replace(' ', '').replace('\u00a0', ''):
            problems.append(f'число {tok} не подтверждено выводом/source code-ячеек')
    # адресное подтверждение: число — из вывода своей ячейки-источника
    for cid, toks in NEED_OUT.items():
        c = _by_id(cells, cid)
        txt = _out_text(c) if c is not None else ''
        for tok in toks:
            if tok not in txt:
                problems.append(f'{cid}: число {tok!r} не подтверждено выводом этой ячейки')
    e2t = _by_id(cells, 'E2tV7JY0ibGs')
    if e2t is None or 'plot_error_distributions(delta=2.5, se=1.0, alpha=0.05)' not in _src(e2t):
        problems.append('E2t: вызов не plot_error_distributions(delta=2.5, se=1.0, alpha=0.05)')
    return problems


def test_vis188_texts_and_numbers():
    """VIS-188: source 24 переписанных + 22 новых == эталонам §3.2 (sha VIS-25); ключевые формулировки и числа;
    пустая первая строка у 6/7/121; числа подтверждены выводами. Детекторы."""
    build = _mod('env_build_vis25_188', ROOT / 'env' / 'build.py')
    nb = _nb()
    assert _vis188_problems(nb, build) == [], _vis188_problems(nb, build)[:10]
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis25-02-goals')
    c['source'] = [x.replace('незначимый тест на различие не доказывает эквивалентность',
                             'незначимо = эквивалентно') for x in c['source']]
    assert _vis188_problems(mut, build), 'возврат «незначимо = эквивалентно» не пойман'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis30-02-t-ZM2mdk8vdkwn')
    c['source'] = [x.replace('это не вероятность того, что $H_0$ верна', 'это вероятность $H_0$') for x in c['source']]
    assert _vis188_problems(mut, build), 'возврат «p-value — вероятность H0» не пойман'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis25-02-mw')
    c['source'] = [x.replace('**Не про средние:**', '**Про средние:**') for x in c['source']]
    assert _vis188_problems(mut, build), 'возврат «MW сравнивает средние» не пойман'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis25-02-chi2')
    c['source'] = [x.replace('$E_i \\ge 5$', '$E_i \\ge 1$') for x in c['source']]
    assert _vis188_problems(mut, build), 'снятие E_i >= 5 не поймано'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis30-02-t-c110')
    c['source'] = list(c['source'][1:])   # без пустой первой строки
    assert _vis188_problems(mut, build), 'потеря пустой первой строки c110 не поймана'


# ---------------------------------------------------------------- VIS-189: метки, ячейки, слой

def _vis189_problems(nb, ai):
    problems = []
    cells = nb['cells']
    if len(cells) != 172:
        problems.append(f'ячеек {len(cells)} != 172')
    marked = [c for c in cells if (c.get('metadata') or {}).get('slideshow')]
    if len(marked) != 64:
        problems.append(f'помеченных {len(marked)} != 64')
    ids = [_cell_id(c) for c in cells if _cell_id(c)]
    if len(ids) != len(set(ids)):
        problems.append('дубли metadata.id')
    for cid in NEW_ALL:
        if _by_id(cells, cid) is None:
            problems.append(f'нет новой ячейки {cid}')
    # VIS-30: 24 оригинала восстановлены к базе (sha VIS-30), slideshow снят; 23 клона несут тезисы VIS-25
    for rid in REWRITTEN:
        c = cells[0] if rid == '#0' else _by_id(cells, rid)
        rec = ai.PINNED_EDITS_VIS30['cells'].get(('02', rid))
        if c is None or rec is None or hashlib.sha256(_src(c).encode('utf-8')).hexdigest() != rec['sha256']:
            problems.append(f'{rid}: оригинал source != базе VIS-30')
        if c is not None and (c.get('metadata') or {}).get('slideshow') is not None:
            problems.append(f'{rid}: slideshow оригинала не снят')
        if rid == '--d4eWgNUL7o':
            continue
        clone = _by_id(cells, 'vis30-02-t-c0' if rid == '#0' else 'vis30-02-t-' + rid)
        crec = ai.PINNED_EDITS_VIS30['new'].get(('02', 'vis30-02-t-c0' if rid == '#0' else 'vis30-02-t-' + rid))
        if clone is None or crec is None \
                or hashlib.sha256(_src(clone).encode('utf-8')).hexdigest() != crec['sha256']:
            problems.append(f'{rid}: нет клона-тезиса VIS-30 / source не совпал')
        elif clone.get('metadata') != crec['metadata']:
            problems.append(f'{rid}: metadata клона VIS-30 не совпал')
    for rid in MARK_REMOVED:
        c = _by_id(cells, rid)
        if c is not None and (c.get('metadata') or {}).get('slideshow') is not None:
            problems.append(f'{rid}: метка не снята')
    for cid in ('vis30-02-t-mrFtwesiSkdM', 'vis30-02-t-UgEBVPWRdk0F'):
        c = _by_id(cells, cid)
        if c is None or (c.get('metadata') or {}).get('slideshow') != {'slide_type': 'slide', 'only': True}:
            problems.append(f'{cid}: нет метки slide + only')
    for cid in ('vis30-02-t-4qCsn_nmdoaq', 'ccHNAKI-eeR2', 'vis30-02-t-uXne4pn7mQgA-2',
                'vis30-02-t-uXne4pn7mQgA-3'):
        c = _by_id(cells, cid)
        want = {'slide_type': 'fragment'} if cid == 'ccHNAKI-eeR2' else {'slide_type': 'fragment', 'only': True}
        if c is None or (c.get('metadata') or {}).get('slideshow') != want:
            problems.append(f'{cid}: нет метки fragment')
    for cid in NEW_ALL:
        c = _by_id(cells, cid)
        if c is None or ((c.get('metadata') or {}).get('slideshow') or {}).get('only') is not True:
            problems.append(f'{cid}: нет only: true')
    if ai.PINNED_EDITS_VIS25['cells'] != {} or len(ai.PINNED_EDITS_VIS25['marks']) != 16 \
            or len(ai.PINNED_EDITS_VIS25['new']) != 22:
        problems.append('слой VIS-25 не 0/16/22')
    if len(ai.PINNED_EDITS_VIS30['cells']) != 24 or len(ai.PINNED_EDITS_VIS30['marks']) != 24 \
            or len(ai.PINNED_EDITS_VIS30['new']) != 23:
        problems.append('слой VIS-30 не 24/24/23')
    if not set(NEW_ALL) <= set(ai.INSERTED_CELL_IDS):
        problems.append('новые id не в INSERTED_CELL_IDS')
    if not {cid for _, cid in ai.PINNED_EDITS_VIS30['new']} <= set(ai.INSERTED_CELL_IDS):
        problems.append('id клонов VIS-30 не в INSERTED_CELL_IDS')
    if ai._pinned_vis25_layer_errors(ai.resolve_base()) != []:
        problems.append('слой VIS-25 не зелёный')
    if ai._pinned_vis30_layer_errors(ai.resolve_base()) != []:
        problems.append('слой VIS-30 не зелёный')
    # ENV-16: после VIS-30 группы 02 = [{'id':'g1','kind':'code','cells':[131,132,133]}]
    # (группа из двух code-схем [11,12] ушла из чтения, бывшая g2 сдвинулась на +17 клонов)
    env_build = _mod('env_build_vis25_189', ROOT / 'env' / 'build.py')
    from types import SimpleNamespace
    data = env_build.build_lesson_data(copy.deepcopy(nb), SimpleNamespace(id='02', slug='l02'))
    groups = data['groups']
    if groups != [{'id': 'g1', 'kind': 'code', 'cells': [131, 132, 133]}]:
        problems.append(f'ENV-16 группы 02 {groups} != [g1 [131,132,133]]')
    # ENV-58: соседство l02-peeking-pvalue между BkqrvZre9LbJ и W_q-Fxdq-JWW
    id_list = [_cell_id(c) for c in cells]
    i = id_list.index('l02-peeking-pvalue')
    if id_list[i - 1] != 'BkqrvZre9LbJ' or id_list[i + 1] != 'W_q-Fxdq-JWW':
        problems.append('ENV-58 соседство l02-peeking-pvalue нарушено')
    return problems


def test_vis189_cells_marks_layer():
    """VIS-189: 149 ячеек, 64 метки, точная карта меток, слой VIS-25 24/21/22, INSERTED_CELL_IDS, приоритет слоя,
    ENV-16 группа 02, ENV-58 соседство. Детекторы."""
    ai = _ai()
    nb = _nb()
    assert _vis189_problems(nb, ai) == [], _vis189_problems(nb, ai)[:10]
    assert ai.core_files_errors(ai.resolve_base(), ROOT, keys=['02']) == []
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'vis30-02-t-mrFtwesiSkdM')['metadata'].pop('slideshow')
    assert _vis189_problems(mut, ai), 'снятие метки slide у клона не поймано'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'F5iuu1ofk41B')['metadata']['slideshow'] = {'slide_type': 'fragment'}
    assert _vis189_problems(mut, ai), 'возврат снятой метки не пойман'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'c102')['source'] = ['чужой текст']
    assert _vis189_problems(mut, ai), 'подмена source оригинала c102 не поймана'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'vis30-02-t-c102')['source'] = ['чужой текст']
    assert _vis189_problems(mut, ai), 'подмена source клона c102 не поймана'
    # мутант слоя: чужой sha, удаление id из INSERTED_CELL_IDS
    ai2 = _ai()
    ai2.PINNED_EDITS_VIS25['new'][('02', 'vis25-02-intro')]['sha256'] = '0' * 64
    assert ai2._pinned_vis25_layer_errors(ai2.resolve_base()), 'чужой sha VIS-25 не пойман'
    ai3 = _ai()
    ai3.INSERTED_CELL_IDS = frozenset(x for x in ai3.INSERTED_CELL_IDS if x != 'vis25-02-intro')
    assert ai3._pinned_vis25_layer_errors(ai3.resolve_base()), 'удаление id из INSERTED_CELL_IDS не поймано'
    # приоритет VIS-25 над старыми слоями: подмена source новой ячейки VIS-25 ловится слоем
    ai4 = _ai()
    nb4 = _nb()
    _by_id(nb4['cells'], 'vis25-02-ztest')['source'] = ['чужое']
    assert ai4._pinned_vis25_layer_errors(ai4.resolve_base(), late_nb=nb4), 'подмена source vis25-02-ztest не поймана'


# ---------------------------------------------------------------- VIS-190: новые схемы

LABELS = {
    'vis25-02-fig-ab': ['Сравниваем две версии продукта', 'A · контроль', 'B · изменение', 'Цена', 'Купить',
                        'как сейчас', 'скидка', 'новое', 'Что измеряем: есть ли эффект и как он велик'],
    'vis25-02-fig-universes': ['Пользователь', 'Мир без изменения', 'Y(0)', 'Мир с изменением', 'изменение',
                               'Y(1)', 'эффект'],
    'vis25-02-fig-pyramid': ['Мнение эксперта', 'Серии случаев', 'Наблюдательные исследования',
                             'Когортные исследования', 'Рандомизированные контролируемые испытания (РКИ)',
                             'Систематические обзоры и мета-анализы РКИ', 'уверенность в причинном выводе',
                             'A/B-тест — это РКИ'],
    'vis25-02-fig-randomization': ['Популяция', 'пользователей', 'случайное', 'деление', 'Контроль (A)',
                                   'Тест (B)', 'Исходы Y(0)', 'Исходы Y(1)', 'Сравниваем исходы → эффект'],
    'vis25-02-fig-why-random': ['Случайность', 'группы собираются', 'жребием', 'Баланс факторов',
                                'известные и неизвестные', 'факторы делятся поровну', 'SRM и сплиттер',
                                'поломка видна', 'по размерам групп', 'Связи пользователей', 'сетевые эффекты',
                                'нарушают независимость'],
    'vis25-02-fig-criterion': ['Что за метрика', 'и данные?', 'Параметрические',
                               'z-тест — σ известна или n велико', 't-тест — σ неизвестна; средние',
                               'при неравных дисперсиях — Уэлч', 'Непараметрические', 'χ² — категориальные доли',
                               'Манн–Уитни — ранги, две выборки', 'бутстреп — метрика без готовой формулы',
                               'Проверка на', 'A/A- и A/B-', 'симуляциях'],
}


def _min_font(svg):
    fonts = [float(x) for x in re.findall(r'font-size:\s*([0-9.]+)px', svg)]
    fonts += [float(x) for x in re.findall(r'font-size="([0-9.]+)"', svg)]
    return min(fonts) if fonts else None


def _svg_texts(svg):
    """Видимые подписи <text> (без tspans-разметки), схлопнутые пробелы."""
    import html
    out = []
    for m in re.finditer(r'<text\b[^>]*>(.*?)</text>', svg, re.S):
        t = re.sub(r'<[^>]+>', '', m.group(1))
        out.append(re.sub(r'\s+', ' ', html.unescape(t)).strip())
    return out


def _allowed_hexes():
    """Токены цвета фигур/тем (design/tokens.json) + black/white как роли restyle."""
    t = TOKENS
    allowed = {str(v).lower() for v in t['palette']['data'].values()}
    for side in ('light', 'dark'):
        for key in ('bg', 'text', 'muted'):
            v = str(t['themes'][side].get(key, '')).lower()
            if v.startswith('#'):
                allowed.add(v)
    allowed |= {'#000000', '#ffffff'}
    return allowed


def _svg190_problems(cid, side, svg):
    """Требования §3.3/§3.8 к одному SVG новой схемы (аспект/кегль/темы/токены/без осей/подписи)."""
    problems = []
    m = re.search(r'viewBox="0 0 ([0-9.]+) ([0-9.]+)"', svg)
    aspect = float(m.group(1)) / float(m.group(2)) if m else 0.0
    if not (2.9 <= aspect <= 3.1) or round(aspect, 4) != 2.9231:
        problems.append(f'aspect {aspect} вне D3 / != 2.9231')
    mf = _min_font(svg)
    if mf is None or mf < 13.0:
        problems.append(f'min_font {mf} < 13.0')
    if 'legend' in svg.lower():
        problems.append('легенда в схеме')
    if not re.search(r'[А-Яа-яЁё]', svg):
        problems.append('нет кириллицы')
    if side == 'dark':
        if '#e8eaed' not in svg:
            problems.append('dark без #e8eaed')
        if re.search(r'(?:fill|stroke)(?::\s*|=")\s*#ffffff', svg, re.I) or re.search(r'\bwhite\b', svg):
            problems.append('dark с белой заливкой/контуром')
    if side == 'light' and '#e8eaed' in svg:
        problems.append('light с тёмным текстом')
    foreign = sorted({h.lower() for h in re.findall(r'#[0-9a-fA-F]{3,8}\b', svg)} - _allowed_hexes())
    if foreign:
        problems.append(f'цвета вне токенов: {foreign}')
    if 'matplotlib.axis' in svg:
        problems.append('оси/тики в схеме')
    texts = _svg_texts(svg)
    for t in texts:
        if t.strip().lower() in ('x', 'y', 'value'):
            problems.append(f'заглушка оси {t!r}')
    joined = '\n'.join(texts)
    for lab in LABELS[cid]:
        if lab not in joined:
            problems.append(f'нет подписи {lab!r}')
    return problems


def _vis190_problems(man, report, preview_text):
    problems = []
    figs = {f['cell']: f for f in man.get('figures') or []}
    texts = {}
    for cid in NEW_CODE:
        f = figs.get(cid)
        if f is None:
            problems.append(f'{cid}: нет записи в манифесте')
            continue
        for side in ('light', 'dark'):
            path = FIG / 'l02' / f[side]
            if not path.is_file():
                problems.append(f'{cid}: нет файла {side}')
                continue
            data = path.read_bytes()
            if hashlib.sha256(data).hexdigest() != f.get(f'{side}_sha256'):
                problems.append(f'{cid}: sha {side} != манифесту')
            svg = data.decode('utf-8')
            problems += [f'{cid}/{side}: {p}' for p in _svg190_problems(cid, side, svg)]
            texts[(cid, side)] = sorted(set(_svg_texts(svg)))
    for cid in NEW_CODE:
        if (cid, 'light') in texts and (cid, 'dark') in texts \
                and texts[(cid, 'light')] != texts[(cid, 'dark')]:
            problems.append(f'{cid}: light/dark — разные подписи/геометрия')
    if report['totals'] != {'lessons_with_figures': 23, 'static_figures': 212, 'static_svg': 206,
                            'static_png_heavy': 6, 'interact_sets': 35, 'interact_frames_svg': 400,
                            'interact_ref_svg': 25, 'svg_files': 1262}:
        problems.append(f'totals {report["totals"]}')
    if report['violations']['aspect_non_d3'] != {'static': 140, 'interact': 375}:
        problems.append(f'aspect_non_d3 {report["violations"]["aspect_non_d3"]}')
    if report['violations']['missing_paragraph'] != 0:
        problems.append('missing_paragraph != 0')
    if report['lessons']['l02'].get('foreign_color_figures', 0) != 0:
        problems.append('foreign_color l02 != 0')
    if '_vis25' not in preview_text and 'vis25-02-fig-ab-light.svg' not in preview_text:
        problems.append('preview.html не содержит новых схем')
    return problems


def test_vis190_new_figures(built_site):
    """VIS-190: 6 новых схем — manifest/sha, aspect 2.9231, min_font ≥ 13.0, обе темы, без легенд/осей/hex;
    отчёт totals 209/203/6/35/400/25/1256, violations 141/375/40/42/9/0/0, missing_paragraph 0; preview == render.;
    missing_paragraph 0; 6 фигур на слайдах 1–5, 16; runner/course_viz не менялись."""
    _, manifest, datas = _env(built_site)
    man = json.loads((FIG / 'l02' / 'manifest.json').read_text(encoding='utf-8'))
    report = json.loads((ROOT / 'reports' / 'viz-figures.json').read_text(encoding='utf-8'))
    preview = (FIG / 'viz' / 'preview.html').read_text(encoding='utf-8')
    prev_mod = _mod('bp_vis25', FIG / 'viz' / 'build_preview.py')
    # VIS-26 пакет 4, круг 2: preview пересобран штатно — строгая сверка без нормализации
    assert preview == prev_mod.render(), 'preview.html != render()'
    assert _vis190_problems(man, report, preview) == [], _vis190_problems(man, report, preview)[:10]
    # отпечаток отчёта == пересчёту
    viz = _mod('viz_vis25', TESTS / 'test_VIZ_figures.py')
    # отчёт/fingerprint байт-в-байт базе; манифест l04 переименован пакетом 4 (позиционные id фигур)
    assert report['fingerprint'] == _mod('vis26_master_for_25_fp', TESTS / 'test_VIS26.py')._viz_fp(viz)
    # 6 фигур на слайдах 1–5, 16
    for n in (1, 2, 3, 4, 5, 16):
        s = datas['l02']['deck']['slides'][n]
        assert s['figures'] == 1, (n, s['figures'])
        cells = [c for c in datas['l02']['cells'] if c['i'] in s['cells'] and c.get('figures')]
        assert len(cells) == 1 and cells[0]['id'] in NEW_CODE, n
    # missing_paragraph 0
    mm = {slug: m for slug, _path, m in viz.load_manifests()}
    mpc = viz.missing_paragraph_cells('l02', mm['l02'], _nb(), viz.load_config())
    assert mpc == [], mpc[:5]
    # детекторы
    bad = copy.deepcopy(man)
    next(f for f in bad['figures'] if f['cell'] == 'vis25-02-fig-ab')['light_sha256'] = '0' * 64
    assert _vis190_problems(bad, report, preview), 'подмена sha не поймана'
    bad = copy.deepcopy(report)
    bad['totals']['static_figures'] = 208
    assert _vis190_problems(man, bad, preview), 'подмена totals не поймана'
    # мутанты SVG (реальные детекторы _svg190_problems): подпись, aspect, чужой hex, white в dark,
    # легенда, заглушка оси, кегль < 13
    svg = (FIG / 'l02' / 'vis25-02-fig-ab-light.svg').read_text(encoding='utf-8')
    dark = (FIG / 'l02' / 'vis25-02-fig-ab-dark.svg').read_text(encoding='utf-8')
    assert _svg190_problems('vis25-02-fig-ab', 'light', svg) == []
    assert _svg190_problems('vis25-02-fig-ab', 'dark', dark) == []
    bad = svg.replace('A · контроль', '', 1)
    assert bad != svg and _svg190_problems('vis25-02-fig-ab', 'light', bad), 'пропажа подписи не поймана'
    bad = re.sub(r'viewBox="0 0 1094\.4 374\.4"', 'viewBox="0 0 900 375"', svg, count=1)
    assert bad != svg and _svg190_problems('vis25-02-fig-ab', 'light', bad), 'aspect 2,4 не пойман'
    bad = svg.replace('</svg>', '<rect fill="#123456"/></svg>', 1)
    assert bad != svg and _svg190_problems('vis25-02-fig-ab', 'light', bad), 'чужой hex не пойман'
    bad = dark.replace('</svg>', '<rect fill="#ffffff"/></svg>', 1)
    assert bad != dark and _svg190_problems('vis25-02-fig-ab', 'dark', bad), 'белая заливка dark не поймана'
    bad = svg.replace('</svg>', '<g id="legend_1"/></svg>', 1)
    assert bad != svg and _svg190_problems('vis25-02-fig-ab', 'light', bad), 'легенда не поймана'
    bad = svg.replace('</svg>', '<text>x</text></svg>', 1)
    assert bad != svg and _svg190_problems('vis25-02-fig-ab', 'light', bad), 'заглушка оси x не поймана'
    bad = re.sub(r'font-size:\s*[0-9.]+px', 'font-size: 12px', svg, count=1)
    assert bad != svg and _svg190_problems('vis25-02-fig-ab', 'light', bad), 'кегль < 13 не пойман'
    bad = svg.replace('</svg>', '<g id="matplotlib.axis_1"/></svg>', 1)
    assert bad != svg and _svg190_problems('vis25-02-fig-ab', 'light', bad), 'оси/тики не пойманы'


# ---------------------------------------------------------------- VIS-191: Chrome и свежесть

@pytest.fixture(scope='module')
def facts25(built_site):
    """Chrome-замер 02 (28 слайдов, 1280×900): факты страницы `_PAGE_JS` test_VIS19."""
    v19 = _mod('vis19_for_vis25', TESTS / 'test_VIS19.py')
    env26 = pytest.importorskip('test_ENV26')
    if not env26._find_browser():
        pytest.skip('нет headless-браузера')
    env_dir, manifest, _ = _env(built_site)
    facts = {}
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            for n in range(28):
                v19._open_slide(env26, cdp, origin, 'l02', n)
                facts[str(n)] = env26._evaluate(cdp, v19._PAGE_JS)
    out = ROOT / 'site_out' / 'vis25'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'browser-facts.json').write_text(json.dumps(facts, ensure_ascii=False), encoding='utf-8')
    return facts


def test_vis191_freshness_and_browser(built_site, facts25):
    """VIS-191: tool_sha256 прежний, манифест l02 свежий (_verify_lesson пуст), notebook_sha256 == sha ноутбука,
    прочие манифесты/SVG байт-равны 65f83cd; Chrome 02: 28 слайдов, fill {10}, SHRUNK {16}, over ∅, точки 28,
    «N / 28», block-label = section, футер-строка; сборка зелёная."""
    import subprocess
    assert TOKENS['slide']['fill']['min_ratio'] == 0.5, 'порог fill.min_ratio понижен (VIS-22: 0,5)'
    figbuild = _mod('fig_build_vis25', FIG / 'build.py')
    man = json.loads((FIG / 'l02' / 'manifest.json').read_text(encoding='utf-8'))
    import _facts
    assert _facts.tool_sha() == '732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458'
    assert man['tool_sha256'] == _facts.tool_sha()
    assert man['notebook_sha256'] == hashlib.sha256(NB02.read_bytes()).hexdigest()
    assert len(man['figures']) == 24 and len(man['interact']) == 2
    lesson = figbuild._find_lesson('l02')
    key = figbuild._cache_key(man['notebook_sha256'], man['requirements_sha256'], man['tool_sha256'],
                              man['docker_image_id'])
    assert man['cache_key'] == key
    assert figbuild._manifest_ok(FIG / 'l02' / 'manifest.json', key)
    assert figbuild._verify_lesson('l02', lesson, FIG / 'l02') == []
    # VIS-30 (2026-12-22): манифесты 7 лекций (02/01/16/03/04/05/06) перевыгнаны штатно после правки ноутбуков.
    # Каждый из шести (01/16/03/04/05/06) равен dd16765 по всему, кроме notebook_sha256/cache_key (+ тайминги interact);
    # VIS-27 (outputs-only чистка l10) меняет в figures/l10/manifest.json только notebook_sha256/cache_key.
    prev = subprocess.run(['git', 'show', 'dd16765:figures/l02/manifest.json'], cwd=ROOT, capture_output=True).stdout
    assert prev, 'dd16765 недоступен'
    l10_nb = next(COURSE.glob('10*/lecture.ipynb'))
    for p in sorted(FIG.glob('*/manifest.json')):
        if p.parent.name == 'l02':
            continue
        rel = p.relative_to(ROOT).as_posix()
        base = subprocess.run(['git', 'show', f'{VIS25_BASE}:{rel}'], cwd=ROOT, capture_output=True).stdout
        assert base, rel
        if p.parent.name in ('l01', 'l16', 'l03', 'l04', 'l05', 'l06', 'l07', 'l09', 'l12', 'l13', 'l14', 'l17'):
            cur = json.loads(p.read_text(encoding='utf-8'))
            old = json.loads(subprocess.run(['git', 'show', f'dd16765:{rel}'], cwd=ROOT, capture_output=True).stdout)
            diff = sorted(k for k in set(cur) | set(old) if cur.get(k) != old.get(k))
            max_diff = {'cache_key', 'notebook_sha256', 'interact', 'figures'} if p.parent.name == 'l01' else \
                {'cache_key', 'notebook_sha256', 'interact'}
            assert {'cache_key', 'notebook_sha256'} <= set(diff) <= max_diff, (rel, diff)
            nb_cur = {'l01': next(COURSE.glob('01*/lecture.ipynb')), 'l16': next(COURSE.glob('16*/lecture.ipynb')),
                      'l03': next(COURSE.glob('03*/lecture.ipynb')), 'l04': next(COURSE.glob('04*/lecture.ipynb')),
                      'l05': next(COURSE.glob('05*/lecture.ipynb')), 'l06': next(COURSE.glob('06*/lecture.ipynb')),
                      'l07': next(COURSE.glob('07*/lecture.ipynb')), 'l09': next(COURSE.glob('09*/lecture.ipynb')),
                      'l12': next(COURSE.glob('12*/lecture.ipynb')), 'l13': next(COURSE.glob('13*/lecture.ipynb')),
                      'l14': next(COURSE.glob('14*/lecture.ipynb')),
                      'l17': next(COURSE.glob('17*/lecture.ipynb'))}[p.parent.name]
            nb_sha = hashlib.sha256(nb_cur.read_bytes()).hexdigest()
            assert cur['notebook_sha256'] == nb_sha, rel
            assert cur['cache_key'] == figbuild._cache_key(nb_sha, cur['requirements_sha256'], cur['tool_sha256'],
                                                          cur['docker_image_id']), rel
            for k in ('tool_sha256', 'requirements_sha256', 'docker_image_id'):
                assert cur[k] == old[k], (rel, k)
            if p.parent.name == 'l01':
                # VIS-21: изменена ровно запись Gf7CoFW24qyR-1 (heavy PNG light/dark: чернила аннотаций)
                changed_f = [f['light'] for f, o in zip(cur['figures'], old['figures']) if f != o]
                assert changed_f == ['Gf7CoFW24qyR-1-light.png'], changed_f
            else:
                assert cur.get('figures') == old.get('figures'), rel
            def _strip_t(o):
                if isinstance(o, dict):
                    return {k: _strip_t(v) for k, v in o.items() if k not in ('t_first', 't_frames')}
                if isinstance(o, list):
                    return [_strip_t(v) for v in o]
                return o
            assert _strip_t(cur.get('interact')) == _strip_t(old.get('interact')), rel
            continue
        if p.parent.name in ('l08', 'l15', 'p3', 'l11'):
            continue   # VIS-21: l08/l15/p3 перевыгнаны (чернила аннотаций) — состояние держит tests/test_VIS21.py
        if p.parent.name == 'l10':
            cur = json.loads(p.read_text(encoding='utf-8'))
            old = json.loads(base.decode('utf-8'))
            diff = sorted(k for k in set(cur) | set(old) if cur.get(k) != old.get(k))
            # VIS-23 (факт, не был отражён здесь): l10 перевыгнан — изменились шаг 2 (light+dark: figsize 13.9×4.5,
            # aspect 3,0133) и тайминги interact; VIS-24 l10 не трогает.
            assert {'cache_key', 'notebook_sha256', 'figures'} <= set(diff) <= \
                {'cache_key', 'notebook_sha256', 'figures', 'interact'}, (rel, diff)
            changed_step2 = [f['cell'] for f, o in zip(cur['figures'], old['figures']) if f != o]
            assert changed_step2 == ['l10-recursion-steps'], changed_step2
            nb_sha = hashlib.sha256(l10_nb.read_bytes()).hexdigest()
            assert cur['notebook_sha256'] == nb_sha, rel
            assert cur['cache_key'] == figbuild._cache_key(nb_sha, cur['requirements_sha256'], cur['tool_sha256'],
                                                          cur['docker_image_id']), rel
            for k in ('tool_sha256', 'requirements_sha256', 'docker_image_id'):
                assert cur[k] == old[k] == (old[k] if k != 'tool_sha256' else _facts.tool_sha()), (rel, k)
            def _strip_t(o):
                if isinstance(o, dict):
                    return {k: _strip_t(v) for k, v in o.items() if k not in ('t_first', 't_frames')}
                if isinstance(o, list):
                    return [_strip_t(v) for v in o]
                return o
            assert _strip_t(cur['interact']) == _strip_t(old['interact']), rel
            continue
        assert p.read_bytes() == base, rel
    # VIS-30: точечные проверки шести перевыгнанных манифестов против dd16765 (смысл веток сохранён)
    for slug6 in ('l01', 'l16', 'l03', 'l04', 'l05', 'l06', 'l07', 'l09'):
        cur6 = json.loads((FIG / slug6 / 'manifest.json').read_text(encoding='utf-8'))
        old6 = json.loads(subprocess.run(['git', 'show', f'dd16765:figures/{slug6}/manifest.json'], cwd=ROOT, capture_output=True).stdout)
        nb6 = next(COURSE.glob(slug6[1:] + '*/lecture.ipynb'))
        assert cur6['notebook_sha256'] == hashlib.sha256(nb6.read_bytes()).hexdigest(), slug6
        assert cur6['cache_key'] == figbuild._cache_key(cur6['notebook_sha256'], cur6['requirements_sha256'], cur6['tool_sha256'], cur6['docker_image_id']), slug6
        assert cur6['tool_sha256'] == old6['tool_sha256'], slug6
        assert cur6['requirements_sha256'] == old6['requirements_sha256'], slug6
        assert cur6['docker_image_id'] == old6['docker_image_id'], slug6
        if slug6 == 'l01':
            # VIS-21: пара Gf7CoFW24qyR-1 PNG перерисована (чернила аннотаций heatmap); прочие фигуры байт-в-байт
            ch6 = [f['light'] for f, o in zip(cur6['figures'], old6['figures']) if f != o]
            assert ch6 == ['Gf7CoFW24qyR-1-light.png'], ch6
        else:
            assert cur6['figures'] == old6['figures'], slug6
        assert [f['cell'] for f in cur6['figures']] == [f['cell'] for f in old6['figures']], slug6
        assert [e['cell'] for e in cur6.get('interact') or []] == [e['cell'] for e in old6.get('interact') or []], slug6
        assert figbuild._verify_lesson(slug6, figbuild._find_lesson(slug6), FIG / slug6) == [], slug6
    _, manifest, datas = _env(built_site)
    # VIS-30: 7 целевых лекций — чтение/колода/only/layouts/итоги корпуса (числа — факт VIS-30)
    _D30 = {'02': (30, 28), '01': (30, 26), '16': (18, 18), '03': (25, 40), '04': (29, 23), '05': (27, 26), '06': (32, 27),
            '07': (22, 21), '09': (17, 11)}
    for num6, (rs, ds) in _D30.items():
        assert len(datas['l' + num6]['slides']) == rs, num6
        assert len(datas['l' + num6]['deck']['slides']) == ds, num6
        assert datas['l' + num6]['deck']['split'] == 'marked', num6
        assert datas['l' + num6]['deck']['draft'] is False, num6
        assert sum(1 for c in datas['l' + num6]['cells'] if c.get('slides_only')) == {'02': 45, '01': 28, '16': 2, '03': 25, '04': 22, '05': 21, '06': 25, '07': 19, '09': 9}[num6], num6
        assert sum(1 for c in datas['l' + num6]['cells'] if c.get('slides_only') and c['role'] != 'skip') == 0, num6
    assert {k: sum(1 for s in datas['l02']['deck']['slides'] if s['layout'] == k) for k in ('title', 'text', 'columns', 'hero')} == {'title': 1, 'text': 19, 'columns': 0, 'hero': 8}
    assert {k: sum(1 for s in datas['l01']['deck']['slides'] if s['layout'] == k) for k in ('title', 'text', 'columns', 'hero')} == {'title': 1, 'text': 22, 'columns': 0, 'hero': 3}
    assert {k: sum(1 for s in datas['l16']['deck']['slides'] if s['layout'] == k) for k in ('title', 'text', 'columns', 'hero')} == {'title': 2, 'text': 14, 'columns': 0, 'hero': 2}
    assert {k: sum(1 for s in datas['l03']['deck']['slides'] if s['layout'] == k) for k in ('title', 'text', 'columns', 'hero')} == {'title': 15, 'text': 20, 'columns': 0, 'hero': 5}
    assert {k: sum(1 for s in datas['l04']['deck']['slides'] if s['layout'] == k) for k in ('title', 'text', 'columns', 'hero')} == {'title': 1, 'text': 22, 'columns': 0, 'hero': 0}
    assert {k: sum(1 for s in datas['l05']['deck']['slides'] if s['layout'] == k) for k in ('title', 'text', 'columns', 'hero')} == {'title': 4, 'text': 21, 'columns': 0, 'hero': 1}
    assert {k: sum(1 for s in datas['l06']['deck']['slides'] if s['layout'] == k) for k in ('title', 'text', 'columns', 'hero')} == {'title': 2, 'text': 25, 'columns': 0, 'hero': 0}
    assert len(datas['l02']['cells']) == 172
    assert sum(len(d['cells']) for d in datas.values()) == 2119
    assert sum(1 for d in datas.values() for c in d['cells'] if c.get('slides_only')) == 348   # факт VIS-30 CORPUS['only']
    assert sum(len(d['deck']['slides']) for d in datas.values()) == 515
    assert {k: sum(1 for s in datas['l07']['deck']['slides'] if s['layout'] == k) for k in ('title', 'text', 'columns', 'hero')} == {'title': 2, 'text': 19, 'columns': 0, 'hero': 0}
    assert {k: sum(1 for s in datas['l09']['deck']['slides'] if s['layout'] == k) for k in ('title', 'text', 'columns', 'hero')} == {'title': 2, 'text': 9, 'columns': 0, 'hero': 0}
    # Chrome факты
    v19 = _mod('vis19_for_vis25_191', TESTS / 'test_VIS19.py')
    tokens = TOKENS
    facts = {'l02': facts25}
    assert len(facts25) == 28
    assert v19._page_contract_problems(facts, tokens, tokens['slide']['font']['min']) == []
    assert v19._fill_problems(facts, tokens) == []
    got_fill = {int(k) for k, f in facts25.items()
                if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
    assert got_fill == FILL_DEBT['l02'], got_fill
    assert v19._shrink_fact_problems(facts, tokens) == []
    got_shrunk = {int(k) for k, f in facts25.items() if f['bodyVar'] != '32px'}
    assert got_shrunk == SHRUNK['l02'], got_shrunk
    fills = {k: f['fill'] for k, f in facts25.items() if f['layout'] != 'title'}
    min_k = min(fills, key=fills.get)
    assert (min_k, round(fills[min_k], 3)) == ('10', 0.447), (min_k, fills[min_k])
    assert {f['bodyClientWidth'] for f in facts25.values()} == {1824}
    assert min(f['minNonScript'] for f in facts25.values()) == 20
    assert v19._figure_page_problems(facts, _env(built_site)[2], tokens) == []
    over = sorted(int(k) for k, f in facts25.items() if f.get('indicator'))
    assert over == [], over
    _, manifest, datas = _env(built_site)
    for n in range(28):
        f = facts25[str(n)]
        assert f['blockText'] == datas['l02']['deck']['slides'][n]['section'], n
        assert f['dots'] == 28 and f['numText'] == f'{n + 1} / 28', (n, f.get('dots'), f.get('numText'))
        assert f['numText'] == f'{n + 1} / 28'
    # скриншоты
    shots = ROOT / 'site_out' / 'vis25-shots'
    for name in ('l02-00',):
        assert (shots / f'{name}-light.png').is_file(), name
    for n in (1, 2, 3, 4, 5, 8, 9, 14, 16, 24):
        for side in ('light', 'dark'):
            assert (shots / f'l02-{n:02d}-{side}.png').is_file(), (n, side)
    assert built_site.proc.returncode == 0


# ---------------------------------------------------------------- VIS-192: границы, реестр, ADR

def test_vis192_boundaries_registry_adr():
    """VIS-192: реестр/ALLOWED_RX — блок VIS-25 из 4 строк, итого 478 (VIS-26 добавил свой блок перед VIS-18:
    VIS-28 → VIS-27 → VIS-26 → VIS-18), FROZEN без VIS-25/VIS-27/VIS-26; ADR 0047 рев.17, 0034 рев.11,
    0048 дополнение VIS-25; дифф VIS-25-коммитов ⊆ разрешённых путей §4 с
    §4-уточнением формана (effe364: tests/test_ENV06.py — ENV-16 56/124; tests/test_VIS06.py — превью 74/71;
    лишние пути вне списка и замороженные зоны по-прежнему красные). VIS-27: в диффе «1. Дизайн…» — l02 и l10
    (outputs-only); env/js/render.js и env/css/app.css изменены VIS-28 (14e31fa) и равны снимку END28."""
    import allowlist_registry as reg
    import _facts
    env01 = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    assert reg.registry_problems(env01) == []
    assert reg.block_problems(env01, 'VIS-25') == []
    names = [b[0] for b in reg.BLOCKS]
    assert names.index('VIS-22') < names.index('VIS-25') < names.index('VIS-28') \
        < names.index('VIS-27') < names.index('VIS-26') < names.index('VIS-30') \
        < names.index('VIS-18'), names
    assert 'VIS-25' not in reg.FROZEN and 'VIS-27' not in reg.FROZEN and 'VIS-28' not in reg.FROZEN
    assert 'VIS-26' not in reg.FROZEN and 'VIS-30' not in reg.FROZEN
    assert len(reg.flatten(reg.BLOCKS)) == 509   # VIS-21: +4 rx (блок VIS-21 перед VIS-18)
    t18 = (TESTS / 'test_VIS18.py').read_text(encoding='utf-8')
    assert '509' in t18
    assert _facts.adr_revision(47) == 34 and _facts.adr_revision(34) == 27   # 30/23 — VIS-26 пакет 14 (после пакета 13: 29/22)
    adr47 = (DEC / '0047-visual-language.md').read_text(encoding='utf-8')
    adr34 = (DEC / '0034-lecture-environment.md').read_text(encoding='utf-8')
    adr48 = (DEC / '0048-slide-rules.md').read_text(encoding='utf-8')
    assert re.search(rf'VIS-25:[^\n]*принято \(ревизия {_facts.adr_revision(47)}\), D1–D8',
                     adr47.split('## Инварианты', 1)[1])
    assert '### VIS-25' in adr48 and 'VIS-187' in adr48 and 'VIS-192' in adr48
    assert 'VIS-25' in adr34 and '28/16' in adr34
    allow_rx = [
        r'^specs/VIS-25\.md$', r'^tests/test_VIS25\.py$', r'^reports/(coder|tester|reviewer)-VIS-25\.md$',
        r'^reports/cycles/VIS-25-.*\.json$', r'^1\. Дизайн и анализ экспериментов/02\.[^/]+/lecture\.ipynb$',
        r'^figures/l02/', r'^figures/viz/preview\.html$', r'^reports/viz-figures\.json$',
        r'^tests/fixtures/viz-figures-baseline\.json$', r'^docs/decisions/(0047-visual-language|0034-lecture-environment|0048-slide-rules)\.md$',
        # §4-уточнение формана (effe364): вынужденные счётчиковые ре-бейзлайны — test_ENV06.py
        # (ENV-16 56/124) и test_VIS06.py (превью 74/71); лишние пути вне списка — красные.
        r'^tests/(test_AI_core_untouched|test_VIS25|test_VIS19|test_VIS20|test_VIS22|test_VIS16|test_VIS17|test_VIS09b|test_VIS09c|test_VIS09d|test_VIS09e|test_VIS09f|test_VIS135|test_VIS136|test_VIS11|test_VIS13|test_VIS15|test_VIS08a|test_ENV06|test_VIS06|test_ENV01|test_VIS18|allowlist_registry)\.py$',
        r'^tests/README\.md$', r'^tests/_facts\.py$', r'^tests/test_VIZ_figures\.py$',
    ]
    import subprocess
    out = subprocess.run(['git', 'log', '--format=%H%x00%s', f'{VIS25_BASE}..HEAD'], cwd=ROOT, capture_output=True)
    paths = set()
    for ln in out.stdout.decode('utf-8', 'replace').splitlines():
        if '\x00' not in ln:
            continue
        sha, subj = ln.split('\x00', 1)
        if not subj.startswith('VIS-25:'):
            continue
        p = subprocess.run(['git', 'diff-tree', '--no-commit-id', '--name-only', '-r', sha],
                           cwd=ROOT, capture_output=True).stdout.decode('utf-8').splitlines()
        paths.update(x for x in p if x and x not in ('IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md'))
    outside = sorted(x for x in paths if not any(re.match(rx, x) for rx in allow_rx))
    assert outside == [], f'дифф VIS-25 вне §4: {outside}'

    def _changed(pathspec):
        r = subprocess.run(['git', 'diff', '--name-only', f'{VIS25_BASE}..HEAD', '--'] + pathspec,
                           cwd=ROOT, capture_output=True)
        return sorted(x for x in r.stdout.decode('utf-8').splitlines() if x)

    nb_rel = '1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb'
    nb_rel10 = next(COURSE.glob('10*/lecture.ipynb')).relative_to(ROOT).as_posix()
    # VIS-27: outputs-only чистка коснулась ещё и l10 (5 ячеек: tqdm/пустой \n и авто-repr функций); других
    # ноутбуков по-прежнему нет — список ровно {l02, l10}.
    nb_rel01 = next(COURSE.glob('01*/lecture.ipynb')).relative_to(ROOT).as_posix()
    nb_rel16 = next(COURSE.glob('16*/lecture.ipynb')).relative_to(ROOT).as_posix()
    nb_rel03 = next(COURSE.glob('03*/lecture.ipynb')).relative_to(ROOT).as_posix()
    nb_rel04 = next(COURSE.glob('04*/lecture.ipynb')).relative_to(ROOT).as_posix()
    nb_rel05 = next(COURSE.glob('05*/lecture.ipynb')).relative_to(ROOT).as_posix()
    nb_rel06 = next(COURSE.glob('06*/lecture.ipynb')).relative_to(ROOT).as_posix()
    # VIS-26 (пакет 1) добавил l01; пакет 2 — l16; пакет 3 (ядро) — l03; пакет 4 — l04; пакет 5 — l05; пакет 6 — l06; VIS-27 — l10.
    # README-PR (0976e11): в папке курса изменён только README.md (таблицы «Лекции»/«Практики»); это не ноутбук —
    # список тронутых .ipynb прежний (снимок README — cb3676e, лишних файлов в папке нет).
    README_PR_LEC = '1. Дизайн и анализ экспериментов/README.md'
    changed_lec = _changed(['1. Дизайн и анализ экспериментов'])
    assert README_PR_LEC in changed_lec and \
        (ROOT / README_PR_LEC).read_bytes() == subprocess.run(
            ['git', 'show', 'cb3676e:' + README_PR_LEC], cwd=ROOT, capture_output=True).stdout
    nb_rel08 = next(COURSE.glob('08*/lecture.ipynb')).relative_to(ROOT).as_posix()
    nb_rel15 = next(COURSE.glob('15*/lecture.ipynb')).relative_to(ROOT).as_posix()
    nb_relp3 = next(COURSE.glob('П3*/practice.ipynb')).relative_to(ROOT).as_posix()
    nb_rel07 = next(COURSE.glob('07*/lecture.ipynb')).relative_to(ROOT).as_posix()
    nb_rel09 = next(COURSE.glob('09*/lecture.ipynb')).relative_to(ROOT).as_posix()
    nb_rel12 = next(COURSE.glob('12*/lecture.ipynb')).relative_to(ROOT).as_posix()   # VIS-26 пакет 12 (ядро)
    nb_rel13 = next(COURSE.glob('13*/lecture.ipynb')).relative_to(ROOT).as_posix()   # VIS-26 пакет 13
    nb_rel14 = next(COURSE.glob('14*/lecture.ipynb')).relative_to(ROOT).as_posix()   # VIS-26 пакет 14
    nb_rel11 = next(COURSE.glob('11*/lecture.ipynb')).relative_to(ROOT).as_posix()   # VIS-26 пакет 11
    assert sorted(x for x in changed_lec if x.endswith('.ipynb')) == sorted(
        [nb_rel, nb_rel10, nb_rel01, nb_rel16, nb_rel03, nb_rel04, nb_rel05, nb_rel06, nb_rel07, nb_rel09,
         nb_rel12, nb_rel13, nb_rel14, nb_rel11, nb_rel08, nb_rel15, nb_relp3,
         next(COURSE.glob('17*/lecture.ipynb')).relative_to(ROOT).as_posix()]), \
        'тронут ноутбук кроме 02/l10/l01/l16/l03/l04/l05/l06/l07/08/15/17/П3 (VIS-27, VIS-26 пакеты 1–7/17, VIS-21)'
    assert set(changed_lec) - {x for x in changed_lec if x.endswith('.ipynb')} == {README_PR_LEC}, \
        f'в папке курса тронуто вне README-PR/ноутбуков: {changed_lec}'
    frozen = _changed(['course_viz', 'env', 'design', 'site', 'data', 'figures/runner.py', 'figures/build.py',
                       'figures/restyle.py', 'figures/restyle_gif.py', 'figures/palette.py', 'specs/VIS-19.md',
                       'specs/VIS-20.md', 'specs/VIS-22.md'])
    # VIS-28 (14e31fa) законно изменил env/css/app.css и env/js/render.js; VIS-30 — механизм only в env/build.py и
    # env/js/deck.js (одно условие :318); прочие замороженные пути — пусты.
    # README-PR (0976e11/cb3676e): site/build_site.py — ссылки/шаблон экспорта README-PR (принятый слой, снимок cb3676e);
    # это единственный разрешённый не-env файл в замороженных зонах, остальное site/** — по-прежнему красное.
    README_PR_SITE = ['site/build_site.py']
    assert _changed(['site']) == README_PR_SITE, f'site/** тронут вне README-PR: {_changed(["site"])}'
    assert (ROOT / 'site' / 'build_site.py').read_bytes() == subprocess.run(
        ['git', 'show', 'cb3676e:site/build_site.py'], cwd=ROOT, capture_output=True).stdout
    frozen = [x for x in frozen if x not in README_PR_SITE]
    # Узкий допуск: изменённые VIS-28 файлы обязаны быть равны снимку закрытия тестов VIS-28 (END28), иначе — тронуты.
    VIS30_ENV_CHANGED = ['env/build.py', 'env/js/deck.js']
    MATH01_ENV_CHANGED = ['env/presenter.html', 'env/read.html']
    assert frozen == sorted(list(VIS28_ENV_CHANGED) + VIS30_ENV_CHANGED + MATH01_ENV_CHANGED), \
        f'замороженные пути §4 тронуты: {frozen}'
    # L01-03: css/render равны снимку L01-03; read/presenter — прежнему снимку MATH-01 (узкий допуск).
    for rel in VIS28_ENV_CHANGED:
        snap = subprocess.run(['git', 'show', f'{L0103}:{rel}'], cwd=ROOT, capture_output=True).stdout
        assert snap and (ROOT / rel).read_bytes() == snap, f'замороженный путь изменён после L01-03: {rel}'
    for rel in MATH01_ENV_CHANGED:
        snap = subprocess.run(['git', 'show', f'{MATH01}:{rel}'], cwd=ROOT, capture_output=True).stdout
        assert snap and (ROOT / rel).read_bytes() == snap, f'замороженный путь изменён после MATH-01: {rel}'
    # ENV-181: нет литерала «slides N»
    import test_ENV68 as env68
    assert not env68.slides_literal_lines((TESTS / 'test_VIS25.py').read_text(encoding='utf-8'))
    # мутанты реестра
    mut = env01.replace('    r"^tests/test_VIS25\\.py$",\n', '', 1)
    assert mut != env01 and reg.block_problems(mut, 'VIS-25'), 'удаление строки реестра VIS-25 не поймано'
    mut = env01.replace('    r"^tests/test_VIS25\\.py$",\n',
                        '    r"^tests/test_VIS25\\.py$",\n    r"^tests/test_VIS25\\.py$",\n', 1)
    assert reg.block_problems(mut, 'VIS-25'), 'дубль строки реестра VIS-25 не пойман'
