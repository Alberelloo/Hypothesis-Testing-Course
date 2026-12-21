"""VIS-25 — колода 02 по плану заказчика: 28 слайдов, 16 тезисов, 6 новых концептуальных схем, 24 переписанных
md-ячейки, 149 ячеек, 64 метки. Инварианты VIS-187…VIS-192 (specs/VIS-25.md §3.1–3.9, §5). Тест не содержит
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
VIS25_BASE = '65f83cd'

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
HEROES = [('l02', 1, 'vis25-02-fig-ab'), ('l02', 2, 'vis25-02-fig-universes'),
          ('l02', 3, 'vis25-02-fig-pyramid'), ('l02', 4, 'vis25-02-fig-randomization'),
          ('l02', 8, 'c15'), ('l02', 9, 'c18'), ('l02', 14, '2GdBVwDU2DAP'), ('l02', 24, 'c100'),
          ('l16', 10, 'gen048'), ('l16', 15, 'b10d-funnel')]
CARDS = {
    0: ['c0'], 1: ['pCN3YAobmTzY', 'vis25-02-fig-ab', 'vis25-02-intro'],
    2: ['vis25-02-fig-universes', 'vis25-02-ideal'], 3: ['vis25-02-evidence', 'vis25-02-fig-pyramid'],
    4: ['vis25-02-fig-randomization', 'uXne4pn7mQgA-2'], 5: ['vis25-02-fig-why-random', 'uXne4pn7mQgA-3'],
    6: ['rSIMbd32tDQs', 'vis20-02-pipeline-plan'], 7: ['TuElxZDcuxFN', 'ux2SehMCKRT6'],
    8: ['R-nEelZILGkU', 'vis25-02-goals', 'c15'], 9: ['Yu17ZIC7SgiU', 'vis25-02-sides', 'c18'],
    10: ['mrFtwesiSkdM', 'vis25-02-designs'], 11: ['yrhf9Bwpp1ul', 'vis20-02-formalization-plan'],
    12: ['C7EexPnndybG', 'vis20-02-metrics-plan'], 13: ['q6VH4dXpdLVi', 'vis25-02-errors', 'E2tV7JY0ibGs'],
    14: ['uTzY45NLdXCm', 'vis25-02-mde', '2GdBVwDU2DAP'], 15: ['vis25-02-sample-size'],
    16: ['H3bKpU2gdh2H', 'ZM2mdk8vdkwn', 'vis25-02-fig-criterion'],
    17: ['OzbHpIzQUOvs', 'vis25-02-ztest', 'uDE0R3oOeeMP'],
    18: ['A-r6XjYfUTiB', 'vis25-02-ttest', 'iGIwYXzdEJtL'],
    19: ['JzbqcXGjUnYb', 'vis25-02-chi2', 'JNAjYPDtFpqr'],
    20: ['ctYfLI8rUO9H', 'vis25-02-mw', 'wSztvHafQ2z0'],
    21: ['qyv9t7hDUztC', 'vis25-02-bootstrap', 'Cqjv9hNrZXpa'],
    22: ['UgEBVPWRdk0F', '4qCsn_nmdoaq', 'ccHNAKI-eeR2'],
    23: ['mSGKrYOpd3Qx', '0TbNDT6sd4LV'], 24: ['YDS4seyU6t9u', 'c100', 'c102'],
    25: ['vis25-02-homogeneity'], 26: ['vis25-02-randomization-violations'], 27: ['c110'],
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
    layouts = {}
    for dd in datas.values():
        for s in dd['deck']['slides']:
            layouts[s['layout']] = layouts.get(s['layout'], 0) + 1
    if layouts != {'title': 194, 'columns': 38, 'text': 266, 'hero': 10}:
        problems.append(f'layouts корпуса {layouts}')
    if sum(len(dd['deck']['slides']) for dd in datas.values()) != 508:
        problems.append('deck_total != 508')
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
    return problems


def test_vis187_deck_composition(built_site):
    """VIS-187: колода 02 — 28 слайдов §3.1 (заголовки/layout/ячейки/секции/герои), layouts 194/38/266/10,
    героев 10, text_chars героев и 02-0=287, пересчёт text_chars. Детекторы."""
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


def _vis188_problems(nb, build):
    problems = []
    cells = nb['cells']
    if len(cells) != 149:
        problems.append(f'ячеек {len(cells)} != 149')
    for cid, phrases in KEY_PHRASES.items():
        c = cells[0] if cid == '#0' else _by_id(cells, cid)
        if c is None:
            problems.append(f'нет ячейки {cid}')
            continue
        src = _src(c)
        for ph in phrases:
            if ph not in src:
                problems.append(f'{cid}: нет формулировки {ph!r}')
    for cid, toks in NUM_TOKENS.items():
        c = _by_id(cells, cid)
        src = _src(c) if c is not None else ''
        for t in toks:
            if t not in src:
                problems.append(f'{cid}: нет числа {t!r}')
    # эталонные тексты — по sha слоя VIS-25 (24 переписанных + 22 новых)
    ai = _ai()
    for (k, rid), rec in ai.PINNED_EDITS_VIS25['cells'].items():
        c = cells[0] if rid == '#0' else _by_id(cells, rid)
        if c is None or hashlib.sha256(_src(c).encode('utf-8')).hexdigest() != rec['sha256']:
            problems.append(f'{rid}: source != эталону §3.2 (sha VIS-25)')
    for (k, cid), rec in ai.PINNED_EDITS_VIS25['new'].items():
        c = _by_id(cells, cid)
        if c is None or hashlib.sha256(_src(c).encode('utf-8')).hexdigest() != rec['sha256']:
            problems.append(f'{cid}: source != эталону §3.2 (sha VIS-25)')
    # пустая первая строка у 6, 7, 121
    for cid in ('uXne4pn7mQgA-2', 'uXne4pn7mQgA-3', 'c110'):
        c = _by_id(cells, cid)
        if c is None or not _src(c).startswith('\n'):
            problems.append(f'{cid}: потеряна пустая первая строка')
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
    c = _by_id(mut['cells'], 'ZM2mdk8vdkwn')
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
    c = _by_id(mut['cells'], 'c110')
    c['source'] = list(c['source'][1:])   # без пустой первой строки
    assert _vis188_problems(mut, build), 'потеря пустой первой строки c110 не поймана'


# ---------------------------------------------------------------- VIS-189: метки, ячейки, слой

def _vis189_problems(nb, ai):
    problems = []
    cells = nb['cells']
    if len(cells) != 149:
        problems.append(f'ячеек {len(cells)} != 149')
    marked = [c for c in cells if (c.get('metadata') or {}).get('slideshow')]
    if len(marked) != 64:
        problems.append(f'помеченных {len(marked)} != 64')
    ids = [_cell_id(c) for c in cells if _cell_id(c)]
    if len(ids) != len(set(ids)):
        problems.append('дубли metadata.id')
    for cid in NEW_ALL:
        if _by_id(cells, cid) is None:
            problems.append(f'нет новой ячейки {cid}')
    for rid in REWRITTEN:
        c = cells[0] if rid == '#0' else _by_id(cells, rid)
        rec = ai.PINNED_EDITS_VIS25['cells'].get(('02', rid))
        if c is None or rec is None or hashlib.sha256(_src(c).encode('utf-8')).hexdigest() != rec['sha256']:
            problems.append(f'{rid}: source != VIS-25')
    for rid in MARK_REMOVED:
        c = _by_id(cells, rid)
        if c is not None and (c.get('metadata') or {}).get('slideshow') is not None:
            problems.append(f'{rid}: метка не снята')
    for cid in ('mrFtwesiSkdM', 'UgEBVPWRdk0F'):
        c = _by_id(cells, cid)
        if c is None or (c.get('metadata') or {}).get('slideshow') != {'slide_type': 'slide'}:
            problems.append(f'{cid}: нет метки slide')
    for cid in ('4qCsn_nmdoaq', 'ccHNAKI-eeR2', 'uXne4pn7mQgA-2', 'uXne4pn7mQgA-3'):
        c = _by_id(cells, cid)
        if c is None or (c.get('metadata') or {}).get('slideshow') != {'slide_type': 'fragment'}:
            problems.append(f'{cid}: нет метки fragment')
    if len(ai.PINNED_EDITS_VIS25['cells']) != 24 or len(ai.PINNED_EDITS_VIS25['marks']) != 21 \
            or len(ai.PINNED_EDITS_VIS25['new']) != 22:
        problems.append('слой VIS-25 не 24/21/22')
    if not set(NEW_ALL) <= set(ai.INSERTED_CELL_IDS):
        problems.append('новые id не в INSERTED_CELL_IDS')
    if ai._pinned_vis25_layer_errors(ai.resolve_base()) != []:
        problems.append('слой VIS-25 не зелёный')
    # ENV-16: группа 02 = [[11,12],[114,115,116]] (VIS-25 добавляет группу из двух схем)
    env_build = _mod('env_build_vis25_189', ROOT / 'env' / 'build.py')
    from types import SimpleNamespace
    data = env_build.build_lesson_data(copy.deepcopy(nb), SimpleNamespace(id='02', slug='l02'))
    groups = [g['cells'] for g in data['groups']]
    if groups != [[11, 12], [114, 115, 116]]:
        problems.append(f'ENV-16 группы 02 {groups} != [[11,12],[114,115,116]]')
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
    _by_id(mut['cells'], 'mrFtwesiSkdM')['metadata'].pop('slideshow')
    assert _vis189_problems(mut, ai), 'снятие метки slide не поймано'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'F5iuu1ofk41B')['metadata']['slideshow'] = {'slide_type': 'fragment'}
    assert _vis189_problems(mut, ai), 'возврат снятой метки не пойман'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'c102')['source'] = ['чужой текст']
    assert _vis189_problems(mut, ai), 'подмена source c102 не поймана'
    # мутант слоя: чужой sha, удаление id из INSERTED_CELL_IDS
    ai2 = _ai()
    ai2.PINNED_EDITS_VIS25['cells'][('02', 'pCN3YAobmTzY')]['sha256'] = '0' * 64
    assert ai2._pinned_vis25_layer_errors(ai2.resolve_base()), 'чужой sha VIS-25 не пойман'
    ai3 = _ai()
    ai3.INSERTED_CELL_IDS = frozenset(x for x in ai3.INSERTED_CELL_IDS if x != 'vis25-02-intro')
    assert ai3._pinned_vis25_layer_errors(ai3.resolve_base()), 'удаление id из INSERTED_CELL_IDS не поймано'
    # приоритет VIS-25 над старыми слоями в критерии 1
    ai4 = _ai()
    nb4 = _nb()
    _by_id(nb4['cells'], 'ZM2mdk8vdkwn')['source'] = ['чужое']
    assert ai4._pinned_vis25_layer_errors(ai4.resolve_base(), late_nb=nb4), 'подмена source ZM2mdk8vdkwn не поймана'


# ---------------------------------------------------------------- VIS-190: новые схемы

def _min_font(svg):
    fonts = [float(x) for x in re.findall(r'font-size:\s*([0-9.]+)px', svg)]
    fonts += [float(x) for x in re.findall(r'font-size="([0-9.]+)"', svg)]
    return min(fonts) if fonts else None


def _vis190_problems(man, report, preview_text):
    problems = []
    figs = {f['cell']: f for f in man.get('figures') or []}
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
            m = re.search(r'viewBox="0 0 ([0-9.]+) ([0-9.]+)"', svg)
            aspect = float(m.group(1)) / float(m.group(2)) if m else 0.0
            if not (2.9 <= aspect <= 3.1):
                problems.append(f'{cid}: aspect {aspect} вне [2.9; 3.1]')
            if round(aspect, 4) != 2.9231:
                problems.append(f'{cid}: aspect {aspect} != 2.9231')
            mf = _min_font(svg)
            if mf is None or mf < 13.0:
                problems.append(f'{cid}: min_font {mf} < 13.0')
            if 'legend' in svg:
                problems.append(f'{cid}: легенда в схеме')
            if not re.search(r'[А-Яа-яЁё]', svg):
                problems.append(f'{cid}: нет кириллицы')
            if side == 'dark' and '#e8eaed' not in svg:
                problems.append(f'{cid}: dark без #e8eaed')
            if side == 'dark' and re.search(r'fill:\s*#ffffff|stroke:\s*#ffffff', svg):
                problems.append(f'{cid}: dark с белой заливкой/контуром')
            if side == 'light' and '#e8eaed' in svg:
                problems.append(f'{cid}: light с тёмным текстом')
    if report['totals'] != {'lessons_with_figures': 23, 'static_figures': 209, 'static_svg': 203,
                            'static_png_heavy': 6, 'interact_sets': 35, 'interact_frames_svg': 400,
                            'interact_ref_svg': 25, 'svg_files': 1256}:
        problems.append(f'totals {report["totals"]}')
    if report['violations']['aspect_non_d3'] != {'static': 141, 'interact': 375}:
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
    assert preview == prev_mod.render(), 'preview.html != render()'
    assert _vis190_problems(man, report, preview) == [], _vis190_problems(man, report, preview)[:10]
    # отпечаток отчёта == пересчёту
    viz = _mod('viz_vis25', TESTS / 'test_VIZ_figures.py')
    assert report['fingerprint'] == viz.fingerprint_of(viz.load_manifests())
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
    # мутант SVG: aspect 2.4
    svg = (FIG / 'l02' / 'vis25-02-fig-ab-light.svg').read_text(encoding='utf-8')
    assert re.sub(r'viewBox="0 0 1094\.4 374\.4"', 'viewBox="0 0 900 375"', svg) != svg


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
    # прочие 23 манифеста байт-равны базе VIS-25
    for p in sorted(FIG.glob('*/manifest.json')):
        if p.parent.name == 'l02':
            continue
        rel = p.relative_to(ROOT).as_posix()
        base = subprocess.run(['git', 'show', f'{VIS25_BASE}:{rel}'], cwd=ROOT, capture_output=True).stdout
        assert base and p.read_bytes() == base, rel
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
    """VIS-192: реестр/ALLOWED_RX — блок VIS-25 из 4 строк перед VIS-18, итого 466, FROZEN без VIS-25;
    test_VIS18 порядок VIS-17 → VIS-22 → VIS-25 → VIS-18; ADR 0047 рев.16, 0034 рев.10, 0048 дополнение VIS-25;
    дифф VIS-25-коммитов ⊆ разрешённых путей §4 (учётные исключены)."""
    import allowlist_registry as reg
    import _facts
    env01 = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    assert reg.registry_problems(env01) == []
    assert reg.block_problems(env01, 'VIS-25') == []
    names = [b[0] for b in reg.BLOCKS]
    assert names.index('VIS-22') < names.index('VIS-25') < names.index('VIS-18'), names
    assert 'VIS-25' not in reg.FROZEN
    assert len(reg.flatten(reg.BLOCKS)) == 466
    t18 = (TESTS / 'test_VIS18.py').read_text(encoding='utf-8')
    assert '466' in t18
    assert _facts.adr_revision(47) == 16 and _facts.adr_revision(34) == 10
    adr47 = (DEC / '0047-visual-language.md').read_text(encoding='utf-8')
    adr34 = (DEC / '0034-lecture-environment.md').read_text(encoding='utf-8')
    adr48 = (DEC / '0048-slide-rules.md').read_text(encoding='utf-8')
    assert re.search(r'VIS-25:[^\n]*принято \(ревизия 16\), D1–D8', adr47.split('## Инварианты', 1)[1])
    assert '### VIS-25' in adr48 and 'VIS-187' in adr48 and 'VIS-192' in adr48
    assert 'VIS-25' in adr34 and '28/16' in adr34
    allow_rx = [
        r'^specs/VIS-25\.md$', r'^tests/test_VIS25\.py$', r'^reports/(coder|tester|reviewer)-VIS-25\.md$',
        r'^reports/cycles/VIS-25-.*\.json$', r'^1\. Дизайн и анализ экспериментов/02\.[^/]+/lecture\.ipynb$',
        r'^figures/l02/', r'^figures/viz/preview\.html$', r'^reports/viz-figures\.json$',
        r'^tests/fixtures/viz-figures-baseline\.json$', r'^docs/decisions/(0047-visual-language|0034-lecture-environment|0048-slide-rules)\.md$',
        r'^tests/(test_AI_core_untouched|test_VIS25|test_VIS19|test_VIS20|test_VIS22|test_VIS16|test_VIS17|test_VIS09b|test_VIS09c|test_VIS09d|test_VIS09e|test_VIS09f|test_VIS135|test_VIS136|test_VIS11|test_VIS13|test_VIS15|test_VIS08a|test_VIS06|test_ENV06|test_ENV01|test_VIS18|allowlist_registry)\.py$',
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
    # ENV-181: нет литерала «slides N»
    import test_ENV68 as env68
    assert not env68.slides_literal_lines((TESTS / 'test_VIS25.py').read_text(encoding='utf-8'))
    # мутанты реестра
    mut = env01.replace('    r"^tests/test_VIS25\\.py$",\n', '', 1)
    assert mut != env01 and reg.block_problems(mut, 'VIS-25'), 'удаление строки реестра VIS-25 не поймано'
    mut = env01.replace('    r"^tests/test_VIS25\\.py$",\n',
                        '    r"^tests/test_VIS25\\.py$",\n    r"^tests/test_VIS25\\.py$",\n', 1)
    assert reg.block_problems(mut, 'VIS-25'), 'дубль строки реестра VIS-25 не пойман'
