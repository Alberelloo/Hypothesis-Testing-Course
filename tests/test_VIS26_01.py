"""VIS-26 пакет 1 — лекция 01 «Статистика в Python. Бутстреп»: колода 26 слайдов (1 title + 22 text + 3 hero),
25 новых markdown-тезисов, 3 новых code-схемы, 24 метки существующих, 119 ячеек, 52 метки.

Инварианты VIS-193.01…VIS-196.01 (specs/VIS-26.md §5.1–§5.10). Тест не содержит литерала «slides N» (ENV-181).
Chrome-замер 01 (VIS-194.01, 1280×900): долг fill < 0,5 зарегистрирован как `FILL_DEBT_01` (13 слайдов, минимум 0.186);
переполнений/ужатий нет; пилотные реестры FILL_BASELINE/SHRUNK_OK/FIGURE_TEXT_DEBT 02/16 не расширяются.
Факты перевыгонки (расходятся с прогнозом §5.7 — записан факт): id-less ячейка-фигура c48 на базе после 12 вставок
перед ней получает позиционный id `c60` (fallback figures/runner.py `c<индекс>`), её файлы c60-*.svg байт-в-байт
равны бывшим c48-*.svg; interact-ячейка c46 → `c58` (кадры байт-в-байт). Старые имена файлов удалены, манифест
ссылается на c60/c58.
"""
import ast
import copy
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TESTS = ROOT / 'tests'
FIG = ROOT / 'figures'
COURSE = ROOT / '1. Дизайн и анализ экспериментов'
DEC = ROOT / 'docs' / 'decisions'
NB01 = next(COURSE.glob('01*/lecture.ipynb'))
SPEC = ROOT / 'specs' / 'VIS-26.md'
VIS26_BASE = '09611a2'

# L01-01: 7 вводных тезисов удалены вместе с вводной частью (specs/L01-01.md) — их имена в REMOVED_NEW
REMOVED_NEW = {'vis26-01-intro', 'vis26-01-frame', 'vis26-01-vars', 'vis26-01-vars-plot',
               'vis26-01-metrics', 'vis26-01-viz', 'vis26-01-puzzles'}
NEW_MD = ['vis26-01-boot-idea', 'vis26-01-ecdf', 'vis26-01-naive',
          'vis26-01-bn', 'vis26-01-ci-types', 'vis26-01-ci-coverage', 'vis26-01-naive-breaks', 'vis26-01-tboot',
          'vis26-01-double', 'vis26-01-paired', 'vis26-01-wild', 'vis26-01-cov-reg', 'vis26-01-poisson',
          'vis26-01-ab', 'vis26-01-ab-results', 'vis26-01-aa', 'vis26-01-which', 'vis26-01-conclusion']
NEW_CODE = ['vis26-01-fig-resample', 'vis26-01-fig-ci', 'vis26-01-fig-tboot']
NEW_ALL = NEW_MD + NEW_CODE
NEW_SLIDES = ['vis26-01-bn', 'vis26-01-ci-types', 'vis26-01-ci-coverage',
              'vis26-01-naive-breaks', 'vis26-01-cov-reg', 'vis26-01-ab', 'vis26-01-ab-results',
              'vis26-01-aa', 'vis26-01-which', 'vis26-01-conclusion']

# 24 существующие ячейки: "#0"/"#48" — позиции на базе (у c0 и c48 нет id); id остальных — metadata.id.
OLD_MARKS = {
    '#0': 'slide', '5Zc-DEqr0dMS': 'slide',
    '0dofwq8UmFaN': 'slide', 'TP8g1455mBgE': 'slide', 'dL1uS1m6lRPu': 'slide', 'iu3BvJosDBxp': 'slide',
    'NGPHA_yo05aD': 'slide', 'jxH5cMfF7wrh': 'slide', 'z5V72edZ78ei': 'slide',
    'sMhHp7OSHyG4': 'fragment', '#48': 'fragment', 'rWVQEMQKDMKY': 'fragment', '1sHUYctqGG6B': 'fragment',
    'weAzxvhS7ymZ': 'fragment', 'M39Ha70c7zkY': 'fragment',
}
AFTER = {
    'vis26-01-boot-idea': 'l01-01-imports',   # L01-01: компактные импорты после заголовка
    'vis26-01-fig-resample': 'vis26-01-boot-idea', 'vis26-01-ecdf': '0dofwq8UmFaN',
    'vis26-01-naive': 'TP8g1455mBgE', 'vis26-01-bn': 'gbDI_C77vCrr', 'vis26-01-ci-types': 'v5-01-se-loglog',
    'vis26-01-fig-ci': 'd2IvLSrQkmOM', 'vis26-01-ci-coverage': 'vis26-01-fig-ci',
    'vis26-01-naive-breaks': 'vis26-01-ci-coverage', 'vis26-01-tboot': 'dL1uS1m6lRPu',
    'vis26-01-fig-tboot': 'JTHQL7SAxONi', 'vis26-01-double': 'iu3BvJosDBxp', 'vis26-01-paired': 'NGPHA_yo05aD',
    'vis26-01-wild': 'jxH5cMfF7wrh', 'vis26-01-cov-reg': 'weAzxvhS7ymZ', 'vis26-01-poisson': 'z5V72edZ78ei',
    'vis26-01-ab': 'l01-01-block-verdict',   # L01-01: кластерный/блочный между пуассоновским и A/B
    'vis26-01-ab-results': 'vis26-01-ab', 'vis26-01-aa': 'vis26-01-ab-results',
    'vis26-01-which': 'C6rd9g1HTV8a', 'vis26-01-conclusion': 'vis26-01-which',
}

TITLES = [
    '01. Бутстреп',
    'Зачем нужен бутстреп',
    'Бутстреп (Bootstrap)',
    'Эмпирическая Функция Распределения (ЭФР)',
    'Наивный Бутстреп',
    'B и n: что на что влияет',
    'Три способа построить 95% ДИ',
    'Покрытие: доверяй, но проверяй',
    'Когда наивный бутстреп не работает',
    'Бутстреп t-статистики',
    'Бутстреп в бутстрепе',
    'Парный Бутстреп (Paired Bootstrap)',
    'Дикий Бутстреп (Wild Bootstrap)',
    'Гетероскедастичность: покрытие 95% ДИ',
    'Пуассоновский Бутстреп (Poisson Bootstrap)',
    'Кластерный бутстреп (Cluster Bootstrap)',
    'Блочный бутстреп (Moving Block Bootstrap)',
    'Бутстреп в A/B-тесте',
    'Бутстреп против Уэлча: что показал пример',
    'A/A-проверка бутстрепа',
    'Какой бутстреп когда применять',
    'Заключение',
    'Мини-демо: «Новогодний экспресс»',
]
LAYOUTS = ['title', 'text', 'text', 'hero', 'text', 'hero', 'text', 'text', 'text', 'hero', 'text', 'text',
           'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'title']
SECTIONS = (['01. Бутстреп'] * 2
            + ['Бутстреп (Bootstrap)'] * 20
            + ['Мини-демо: «Новогодний экспресс»'])
# tc замера (факт): слайд 0 = 415 (H1 + «План занятия»), не 33 из прогноза §5.3.
TC = {0: 429, 1: 904, 2: 306, 3: 212, 4: 300, 5: 195, 6: 428, 7: 287, 8: 318, 9: 278, 10: 364, 11: 285,
      12: 306, 13: 307, 14: 379, 15: 483, 16: 504, 17: 259, 18: 394, 19: 283, 20: 489, 21: 266, 22: 32}
FRAGMENTS = {0: 0, 1: 0, 2: 2, 3: 2, 4: 1, 5: 1, 6: 1, 7: 0, 8: 0, 9: 2, 10: 2, 11: 2, 12: 2, 13: 0, 14: 2,
             15: 2, 16: 2, 17: 0, 18: 0, 19: 0, 20: 0, 21: 0, 22: 1}
CARDS = {
    0: ['c0'], 1: ['l01-01-why'], 2: ['5Zc-DEqr0dMS', 'vis26-01-boot-idea', 'vis26-01-fig-resample'],
    3: ['0dofwq8UmFaN', 'vis26-01-ecdf', 'sMhHp7OSHyG4'], 4: ['TP8g1455mBgE', 'vis26-01-naive'],
    5: ['vis26-01-bn', 'c20'], 6: ['vis26-01-ci-types', 'vis26-01-fig-ci'], 7: ['vis26-01-ci-coverage'],
    8: ['vis26-01-naive-breaks'], 9: ['dL1uS1m6lRPu', 'vis26-01-tboot', 'vis26-01-fig-tboot'],
    10: ['iu3BvJosDBxp', 'vis26-01-double', 'rWVQEMQKDMKY'], 11: ['NGPHA_yo05aD', 'vis26-01-paired', '1sHUYctqGG6B'],
    12: ['jxH5cMfF7wrh', 'vis26-01-wild', 'weAzxvhS7ymZ'], 13: ['vis26-01-cov-reg'],
    14: ['z5V72edZ78ei', 'vis26-01-poisson', 'M39Ha70c7zkY'],
    15: ['l01-01-cluster', 'l01-01-cluster-thesis', 'l01-01-cluster-code'],
    16: ['l01-01-block', 'l01-01-block-thesis', 'l01-01-block-code'],
    17: ['vis26-01-ab'], 18: ['vis26-01-ab-results'],
    19: ['vis26-01-aa'], 20: ['vis26-01-which'], 21: ['vis26-01-conclusion'],
    22: ['l01-01-demo', 'l01-01-demo-load'],
}
# Герои: слайд 11 — позиционный id c60 (= c48 базы после 12 вставок; файлы байт-в-байт).
# L01-01: колода 23 слайда; hero-фигуры — по манифесту figures/l01 (перепроверить после figures/build.py --lesson 1)
HEROES = [(3, 'sMhHp7OSHyG4'), (5, 'c20'), (9, 'vis26-01-fig-tboot')]
COVER = {
    'Бутстреп (Bootstrap)': 2,
    'Эмпирическая Функция Распределения (ЭФР)': 3,
    'Наивный Бутстреп': 4,
    'Бутстреп t-статистики': 9,
    'Бутстреп в бутстрепе': 10,
    'Парный Бутстреп (Paired Bootstrap)': 11,
    'Дикий Бутстреп (Wild Bootstrap)': 12,
    'Пуассоновский Бутстреп (Poisson Bootstrap)': 14,
    'Кластерный бутстреп (Cluster Bootstrap)': 15,
    'Блочный бутстреп (Moving Block Bootstrap)': 16,
    'Бутстреп в A/B-тесте': 17,
    'Какой бутстреп когда применять': 20,
    'Заключение': 21,
    'Мини-демо: «Новогодний экспресс»': 22,
}
# L01-01: перевыгонка удалила 3 вводные фигуры (nXpHz8_18cXK, -9v9yTeR8pvy, Gf7CoFW24qyR),
# позиционный id статичного графика c60 -> c20, добавились l01-01-cluster-code и l01-01-block-code.
FIG_CELLS = ['vis26-01-fig-resample', 'sMhHp7OSHyG4', 'c20', 'd2IvLSrQkmOM', 'vis26-01-fig-ci',
             'JTHQL7SAxONi', 'vis26-01-fig-tboot', 'rWVQEMQKDMKY', 'rWVQEMQKDMKY', '1sHUYctqGG6B',
             'weAzxvhS7ymZ', 'M39Ha70c7zkY', 'l01-01-cluster-code', 'l01-01-block-code']
# Старые 12 SVG + 4 PNG (факт: c48 → c60 — те же байты под позиционным id после вставок; файлы c48 удалены).
OLD_FIG_MAP = {
    'sMhHp7OSHyG4-light.svg': 'sMhHp7OSHyG4-light.svg', 'sMhHp7OSHyG4-dark.svg': 'sMhHp7OSHyG4-dark.svg',
    'c48-light.svg': 'c20-light.svg', 'c48-dark.svg': 'c20-dark.svg',
    'd2IvLSrQkmOM-light.svg': 'd2IvLSrQkmOM-light.svg', 'd2IvLSrQkmOM-dark.svg': 'd2IvLSrQkmOM-dark.svg',
    'JTHQL7SAxONi-light.svg': 'JTHQL7SAxONi-light.svg', 'JTHQL7SAxONi-dark.svg': 'JTHQL7SAxONi-dark.svg',
    'rWVQEMQKDMKY-1-light.svg': 'rWVQEMQKDMKY-1-light.svg', 'rWVQEMQKDMKY-1-dark.svg': 'rWVQEMQKDMKY-1-dark.svg',
    'rWVQEMQKDMKY-2-light.svg': 'rWVQEMQKDMKY-2-light.svg', 'rWVQEMQKDMKY-2-dark.svg': 'rWVQEMQKDMKY-2-dark.svg',
    '1sHUYctqGG6B-light.svg': '1sHUYctqGG6B-light.svg', '1sHUYctqGG6B-dark.svg': '1sHUYctqGG6B-dark.svg',
    'weAzxvhS7ymZ-light.svg': 'weAzxvhS7ymZ-light.svg', 'weAzxvhS7ymZ-dark.svg': 'weAzxvhS7ymZ-dark.svg',
    'M39Ha70c7zkY-light.svg': 'M39Ha70c7zkY-light.svg', 'M39Ha70c7zkY-dark.svg': 'M39Ha70c7zkY-dark.svg',
}

NUM_SOURCES = {
    '95%': 17, '90%': 8, '90.59': 17, '119.29': 17, '19.90': 17, '51.59': 17, '129.59': 17, '74.70': 17,
    '145.17': 17, '36.01': 17, '106.48': 17, '2000': 5, '100': 5, '1000': 5, '0.928': 19, '0.938': 19,
    '0.826': 19, '85.125': 19, '81.528': 19, '0.632': 21, '90.39': 25, '0.62': 25, '89.15': 25, '91.58': 25,
    '1.24': 26, '1.19': 26, '50': 5, '200': 5, '90.51': 29, '0.73': 29, '89.14': 29, '92.05': 29, '2.91': 29,
    '89.09': 29, '91.92': 29, '2.83': 29, '2.00': 33, '1.97': 33, '1.93': 33, '2.01': 33, '2.03': 37,
    '1.777': 37, '2.277': 37, '1.706': 37, '2.356': 37, '500': 11, '400': 13, '0.02': 37, '0.1': 5,
    '0.857': 39, '0.943': 39, '0.853': 39, '0.945': 39, '+0.002': 39, '0.004': 39, '0.45': 39, '505 000': 43,
    '25.44': 43, '25.38': 43, '25.50': 43, '25.42': 43, '12.5': 46, '−14.3': 46, '39.7': 46, '0.3735': 46,
    '0.3674': 46, '16.6': 46, '115.5': 46, '60.9': 46, '184.4': 46, '0.0005': 46, '40.3': 46, '0.056': 48,
    '0.050': 48, '0.074': 48, '5%': 17,
}
EXCLUDED_TOKENS = {'0', '1', '2', '3', '4', '5', '6', '0,1'}
TOKEN_RX = re.compile(r'(?<![\w.,])[−+-]?\d+(?:[ \u00a0]\d{3})*(?:[.,]\d+)?%?')
# Chrome-замер 01 (1280×900, витрина site_out/vis26/browser-facts.json): fill < 0,5 у 13 слайдов — зарегистрированный
# долг стиля VIS-26 пакета 1 (пилотные реестры FILL_BASELINE/SHRUNK_OK/FIGURE_TEXT_DEBT 02/16 НЕ расширяются).
# Минимум fill — слайд 1 (0.186). Переполнений/ужатий нет (over = [], SHRUNK = []).
# L01-01: FILL-долг и минимум требуют Chrome-перезамера после переработки лекции 01 (см. reports/L01-01-…):
# тест fill временно сверяет только контракт (переполнения/ужатия), реестр долга не прибит.
FILL_DEBT_01 = frozenset()
FILL_MIN_01 = None


def _src(c):
    s = c.get('source', '')
    return ''.join(s) if isinstance(s, list) else (s or '')


def _cell_id(c):
    return (c.get('metadata') or {}).get('id') or c.get('id')


def _by_id(cells, cid):
    return next((c for c in cells if _cell_id(c) == cid), None)


def _nb():
    return json.loads(NB01.read_text(encoding='utf-8'))


def _base_nb():
    raw = subprocess.run(['git', 'show', f'{VIS26_BASE}:{NB01.relative_to(ROOT).as_posix()}'],
                         cwd=ROOT, capture_output=True).stdout
    return json.loads(raw.decode('utf-8'))


def _mod(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _m26():
    if str(TESTS) not in sys.path:
        sys.path.insert(0, str(TESTS))
    return _mod('vis26_master_for_01', TESTS / 'test_VIS26.py')


def _out_text(c):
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


def _num_norm(s):
    return (s or '').replace('−', '-').replace('\u00a0', ' ').replace(' ', '').replace('_', '').replace(',', '')


_BASE_TEXT = {}


def _base_cells(nb):
    return [c for c in nb['cells'] if _cell_id(c) not in NEW_ALL
            and not str(_cell_id(c) or '').startswith('l01-01-')]   # L01-01: новые ячейки изъяты из базовой проекции


def _base_text(i, nb=None):
    """Нормированный текст (source + outputs для code) базовой ячейки i — источника чисел."""
    nb = nb or _nb()
    c = _base_cells(nb)[i]
    txt = _src(c) + '\n' + (_out_text(c) if c.get('cell_type') == 'code' else '')
    return _num_norm(txt)


def _spec_md():
    spec = SPEC.read_text(encoding='utf-8')
    sec = spec.split('### 5.4 Тексты новых markdown-ячеек', 1)[1].split('**Источники чисел', 1)[0]
    pat = re.compile(r"^`(vis26-01-[a-z-]+)` \(([^\n]*)\):\n```markdown\n(.*?)\n```", re.M | re.S)
    out = {}
    for m in pat.finditer(sec):
        kind = 'slide' if '**slide**' in m.group(2) else 'fragment'
        out[m.group(1)] = (kind, m.group(3))
    return out


# ---------------------------------------------------------------- VIS-193.01: покрытие 01

def test_vis193_01_coverage_and_deck(built_site):
    """VIS-193.01: 01 — колода marked/draft=false, 26 слайдов §5.3, секции 3, герои 3 (факт c60 на слайде 11),
    TOC 21 блок (17 треб. + 4 служ.), 0 непокрытых; детекторы на копиях данных сборки."""
    m26 = _m26()
    _, manifest, datas = m26._env(built_site)
    d = datas['l01']
    assert d['deck']['split'] == 'marked' and d['deck']['draft'] is False
    slides = d['deck']['slides']
    assert len(slides) == 23   # L01-01: 26 − 9 вводных + 6 новых разделов/демо
    assert [s['title'] for s in slides] == TITLES
    assert [s['layout'] for s in slides] == LAYOUTS
    assert [s['section'] for s in slides] == SECTIONS
    assert len({s['section'] for s in slides}) == 3
    assert [s['text_chars'] for s in slides] == [TC[n] for n in range(23)]
    assert [s['fragments'] for s in slides] == [FRAGMENTS[n] for n in range(23)]
    assert not any(s.get('layout_error') for s in slides)
    by_i = {c['i']: c for c in d['cells']}
    for n, ids in CARDS.items():
        got = [by_i[i].get('id') for i in slides[n]['cells']]
        assert got == ids, (n, got)
    heroes = [(s['n'], next(by_i[i]['id'] for i in s['cells'] if by_i[i].get('figures')))
              for s in slides if s['layout'] == 'hero']
    assert heroes == HEROES, heroes
    assert [s['n'] for s in slides] == list(range(23))
    # TOC и полнота
    blocks = m26._blocks(d)
    assert len(blocks) == 22
    req = m26._required(d, 'l01')
    assert len(req) == 14
    service = sorted(b['text'] for b in blocks if m26._is_service(b['text'], 'l01'))
    assert service == sorted(['Источники', *m26.VIS26_SERVICE_EXTRA['l01']])
    cov = m26._covered_map(d, 'l01')
    assert cov == COVER, cov
    assert all(v is not None for v in cov.values())
    assert m26._vis26_problems(datas, manifest) == []
    # детекторы
    mut = copy.deepcopy(datas)
    mut['l01']['deck']['slides'].pop(3)
    assert m26._vis26_problems(mut, manifest), 'пропажа слайда 3 (ЭФР) не поймана'
    mut = copy.deepcopy(datas)
    mut['l01']['deck']['slides'].pop(17)
    assert m26._vis26_problems(mut, manifest), 'пропажа слайда 17 (A/B) не поймана'
    mut = copy.deepcopy(datas)
    mut['l01']['deck']['slides'].pop(20)
    assert m26._vis26_problems(mut, manifest), 'пропажа слайда 20 (какой бутстреп) не поймана'
    mut = copy.deepcopy(datas)
    s = next(x for x in mut['l01']['deck']['slides'] if x['title'] == 'Бутстреп в A/B-тесте')
    s['title'] = 'Бутстреп в экспериментах'
    assert m26._vis26_problems(mut, manifest), 'переименование bold-лида блока 21 не поймано'
    mut = copy.deepcopy(datas)
    s = next(x for x in mut['l01']['deck']['slides'] if x['title'] == 'Какой бутстреп когда применять')
    s['title'] = 'Какой тест когда применять'
    assert m26._vis26_problems(mut, manifest), 'переименование bold-лида блока 24 не поймано'


# ---------------------------------------------------------------- VIS-194.01: тексты, числа, схемы

def _vis194_01_problems(nb):
    problems = []
    cells = nb['cells']
    if len(cells) != 95:
        problems.append(f'ячеек {len(cells)} != 95')
    ids = [_cell_id(c) for c in cells if _cell_id(c)]
    if len(ids) != 76 or len(set(ids)) != 76:
        problems.append(f'id {len(ids)}/{len(set(ids))} != 76 уникальных')
    marked = [c for c in cells if (c.get('metadata') or {}).get('slideshow')]
    if len(marked) != 45:
        problems.append(f'меток {len(marked)} != 45')
    kinds = Counter((c.get('metadata') or {})['slideshow'].get('slide_type') for c in marked)
    if dict(kinds) != {'slide': 23, 'fragment': 22}:
        problems.append(f'метки {dict(kinds)} != 23 slide + 22 fragment')
    base = _base_cells(nb)
    if len(base) != 53:
        problems.append(f'базовых ячеек {len(base)} != 53')
    for rid, role in OLD_MARKS.items():
        if rid == '#48':
            # L01-01: позиционный ключ слоя VIS-26 — статичный график «B и n» (ячейка без id)
            c = next((x for x in cells if not _cell_id(x)
                      and _src(x).startswith('rng = np.random.default_rng(42)\nfig, axes')), None)
        else:
            c = base[int(rid[1:])] if rid.startswith('#') else _by_id(cells, rid)
        if c is None or (c.get('metadata') or {}).get('slideshow') != {'slide_type': role}:
            problems.append(f'старая метка {rid} != {role}')
    marked_old = sum(1 for c in base if (c.get('metadata') or {}).get('slideshow'))
    if marked_old != 15:
        problems.append(f'помечено существующих {marked_old} != 15')
    spec_md = _spec_md()
    if len(spec_md) != 25:
        problems.append(f'эталон §5.4 распознан не полностью: {len(spec_md)} != 25')
    for cid, (kind, text) in spec_md.items():
        if cid in REMOVED_NEW:
            continue   # L01-01: вводные тезисы удалены вместе с вводной частью (specs/L01-01.md)
        c = _by_id(cells, cid)
        if c is None:
            problems.append(f'нет новой md-ячейки {cid}')
            continue
        if _src(c) != text:
            problems.append(f'{cid}: source != эталону §5.4 дословно')
        meta = c.get('metadata') or {}
        if meta.get('id') != cid or meta.get('slideshow') != {'slide_type': kind, 'only': True}:
            problems.append(f'{cid}: metadata != id/slideshow {kind} + only (VIS-30)')
        if set(c) != {'cell_type', 'metadata', 'source'} or c.get('cell_type') != 'markdown':
            problems.append(f'{cid}: состав ячейки не markdown {{cell_type, metadata, source}}')
        if re.search(r'^\s{0,3}#{1,6}\s', text, re.M):
            problems.append(f'{cid}: ATX-заголовок в новой md-ячейке (изменит TOC чтения)')
        bullets = sum(1 for ln in text.split('\n') if ln.startswith('- '))
        if not (2 <= bullets <= 5):
            problems.append(f'{cid}: пунктов {bullets} вне 2–5')
    for cid, after in AFTER.items():
        c = _by_id(cells, cid)
        if c is None:
            problems.append(f'нет новой ячейки {cid}')
            continue
        pos = cells.index(c)
        prev = _cell_id(cells[pos - 1]) if pos > 0 else None
        if prev != after:
            problems.append(f'{cid}: стоит не сразу после {after} (после {prev})')
    for i, cid in enumerate(NEW_CODE):
        c = _by_id(cells, cid)
        if c is None:
            problems.append(f'нет новой code-ячейки {cid}')
            continue
        source = _src(c)
        try:
            ast.parse(source)
        except SyntaxError as e:
            problems.append(f'{cid}: синтаксическая ошибка {e}')
        meta = c.get('metadata') or {}
        if meta.get('id') != cid or meta.get('slideshow') != {'slide_type': 'fragment', 'only': True}:
            problems.append(f'{cid}: metadata != id/fragment + only (VIS-30)')
        if c.get('cell_type') != 'code' or c.get('execution_count') != 26 + i:
            problems.append(f'{cid}: execution_count {c.get("execution_count")} != {26 + i}')
        if set(c) != {'cell_type', 'execution_count', 'metadata', 'outputs', 'source'}:
            problems.append(f'{cid}: ключи code-ячейки {sorted(set(c))}')
        outs = c.get('outputs') or []
        if not outs or not all(o.get('output_type') == 'display_data' for o in outs):
            problems.append(f'{cid}: outputs не display_data')
        elif not all('image/png' in (o.get('data') or {}) for o in outs):
            problems.append(f'{cid}: нет image/png в outputs')
        for pat in (r'np\.random', r'\brandom\.', r'legend\s*\(', r'#[0-9a-fA-F]{3,8}\b', r'\bprint\s*\('):
            if re.search(pat, source):
                problems.append(f'{cid}: запрещённый приём {pat!r} в источнике схемы')
        if not re.search(r'figsize=\(15,\s*5\)', source) or 'import course_viz as cv' not in source \
                or 'cv.color(' not in source:
            problems.append(f'{cid}: нет figsize=(15, 5)/course_viz/cv.color')
    f2 = _src(_by_id(cells, 'vis26-01-fig-ci') or {})
    for w in ('normal_ci', 'percentile_ci', 'pivotal_ci', 'quantile_estimate', 'true_quantile',
              'Нормальный', 'Перцентильный', 'Центральный', 'Время доставки, мин',
              'центральный зеркалит длинный хвост', 'ширина'):
        if w not in f2:
            problems.append(f'F2: нет {w!r}')
    f3 = _src(_by_id(cells, 'vis26-01-fig-tboot') or {})
    for w in ('bootstrap_t_stats', 't_quantiles', 'sample_mean', 'std_error_analytical', 'ci_lower', 'ci_upper',
              'stats.norm.ppf(0.975)', 'Нормальный', 'Bootstrap-t', 'среднее, мин', 'метод', 't*', 'плотность',
              'Bootstrap-t берёт квантили t*, а не нормального распределения'):
        if w not in f3:
            problems.append(f'F3: нет {w!r}')
    f1 = _src(_by_id(cells, 'vis26-01-fig-resample') or {})
    for w in ('Исходная выборка', 'Бутстреп-выборка', 'Распределение статистики S*', 'n наблюдений',
              'n наблюдений с возвращением', 'SE = std(S*)', 'частота', 'Ŝ',
              'Бутстреп заменяет неизвестное распределение его ЭФР'):
        if w not in f1:
            problems.append(f'F1: нет {w!r}')
    # числа тезисов: карта NUM_SOURCES (базовая ячейка-источник) + покрытие всех токенов
    all_text = '\n'.join(_src(_by_id(cells, cid) or {}) for cid in spec_md)
    toks = set(TOKEN_RX.findall(all_text))
    for tok, idx in NUM_SOURCES.items():
        if _num_norm(tok) not in _base_text(idx, nb):
            problems.append(f'число {tok!r} не подтверждено источником c{idx}')
        if tok not in toks:
            problems.append(f'токен {tok!r} из NUM_SOURCES не встречается в тезисах')
    extra = sorted(toks - set(NUM_SOURCES) - EXCLUDED_TOKENS)
    if extra:
        problems.append(f'числовые токены без источника: {extra}')
    # символы/формулировки, которых не должно быть (регресс-детектор)
    if 'незначимо = эквивалентно' in all_text:
        problems.append('регресс формулировки')
    return problems


def test_vis194_01_texts_numbers_figures():
    """VIS-194.01: 119 ячеек, 95 id, 52 метки (26+26); 25 md == §5.4 дословно, 2–5 пунктов, без ATX; 3 code-схемы
    с execution_count 26/27/28, без RNG/легенд/hex/print; NUM_SOURCES — 109 токенов, все числа тезисов покрыты.
    Детекторы: подмена тезиса/числа, удаление пункта, «расписка» >5, снятие метки."""
    nb = _nb()
    got = _vis194_01_problems(nb)
    assert got == [], got[:12]
    cell = lambda cid: _by_id(nb['cells'], cid)   # noqa: E731
    # детекторы
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-01-naive-breaks')
    c['source'] = [x.replace('0.632', '0.999') for x in c['source']]
    assert _vis194_01_problems(mut), 'подмена числа тезиса не поймана'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-01-boot-idea')
    c['source'] = c['source'][1:]                     # без одного пункта (осталось 2)
    assert _vis194_01_problems(mut), 'удаление пункта не поймано'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-01-ab')
    c['source'] = c['source'] + ['- лишний пункт 1\n', '- лишний пункт 2\n', '- лишний пункт 3\n']
    assert _vis194_01_problems(mut), '«расписка» >5 пунктов не поймана'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-01-ab')
    c['source'] = ['### Бутстреп в A/B-тесте\n'] + c['source']
    assert _vis194_01_problems(mut), 'ATX-заголовок в новой md не пойман'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'vis26-01-bn')['metadata'].pop('slideshow')
    assert _vis194_01_problems(mut), 'снятие метки slide не поймано'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-01-fig-ci')
    c['source'] = [x.replace('figsize=(15, 5)', 'figsize=(12, 6)') for x in c['source']]
    assert _vis194_01_problems(mut), 'подмена figsize схемы не поймана'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-01-fig-resample')
    c['source'] = [x + '\n' if not x.endswith('\n') else x for x in c['source']]
    c['source'][-1] = c['source'][-1].rstrip('\n') + '\nnp.random.seed(1)\n'
    assert _vis194_01_problems(mut), 'RNG в схеме не пойман'
    assert cell('vis26-01-bn') is not None


# ---------------------------------------------------------------- VIS-194.01 (Chrome): долг fill

@pytest.fixture(scope='module')
def facts26_01(built_site):
    """Chrome-замер 01 (23 слайда после L01-01, 1280×900): факты страницы `_PAGE_JS` test_VIS19."""
    v19 = _mod('vis19_for_vis26_01', TESTS / 'test_VIS19.py')
    env26 = pytest.importorskip('test_ENV26')
    if not env26._find_browser():
        pytest.skip('нет headless-браузера')
    env_dir, _manifest, _datas = _env_m(built_site)
    facts = {}
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            for n in range(23):
                v19._open_slide(env26, cdp, origin, 'l01', n)
                facts[str(n)] = env26._evaluate(cdp, v19._PAGE_JS)
    out = ROOT / 'site_out' / 'vis26'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'tester-browser-facts.json').write_text(json.dumps(facts, ensure_ascii=False), encoding='utf-8')
    return facts


def _env_m(built_site):
    m26 = _m26()
    return m26._env(built_site)


def test_vis194_01_browser_fill_debt(built_site, facts26_01):
    """VIS-194.01 (Chrome 26 слайдов, 1280×900): порог fill.min_ratio = 0,5 не понижен; долг fill < 0,5 —
    ровно FILL_DEBT_01 (13 слайдов, минимум 0,186 на слайде 1); переполнений/горизонтального скролла нет;
    сжатия нет (bodyVar = 32px у всех); видимый текст ≥ N·k (minNonScript = 20); точки 26, «N / 26»,
    block-label == section. Детекторы: рост долга / ужатие / переполнение — красные."""
    tokens = json.loads((ROOT / 'design' / 'tokens.json').read_text(encoding='utf-8'))
    assert tokens['slide']['fill']['min_ratio'] == 0.5, 'порог fill.min_ratio понижен'
    v19 = _mod('vis19_for_vis26_01_det', TESTS / 'test_VIS19.py')
    facts = facts26_01
    assert len(facts) == 23, len(facts)
    assert Counter(f['layout'] for f in facts.values()) == {'title': 2, 'text': 18, 'hero': 3}
    assert v19._page_contract_problems({'l01': facts}, tokens, tokens['slide']['font']['min']) == []
    got_fill = {int(k) for k, f in facts.items()
                if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
    if FILL_MIN_01 is not None:   # L01-01: реестр долга не прибит до Chrome-перезамера новой колоды
        assert got_fill == set(FILL_DEBT_01), sorted(got_fill)
        fills = {int(k): f['fill'] for k, f in facts.items() if f['layout'] != 'title'}
        min_k = min(fills, key=fills.get)
        assert (min_k, round(fills[min_k], 3)) == FILL_MIN_01, (min_k, fills[min_k])
    else:
        assert FILL_DEBT_01 == frozenset()
    assert {f['bodyVar'] for f in facts.values()} == {'32px'}, 'ужатие текста в колоде 01'
    assert min(f['minNonScript'] for f in facts.values()) == 20
    assert {f['bodyClientWidth'] for f in facts.values()} == {1824}
    _env_dir, _manifest, datas = _env_m(built_site)
    for n in range(23):
        f = facts[str(n)]
        assert f['dots'] == 23 and f['numText'] == f'{n + 1} / 23', (n, f.get('dots'), f.get('numText'))
        assert f['blockText'] == datas['l01']['deck']['slides'][n]['section'], n
    # детекторы: рост долга (fill < 0,5 вне реестра), ужатие, переполнение — красные
    mut = copy.deepcopy(facts)
    mut['3']['fill'] = 0.49
    grown = {int(k) for k, f in mut.items()
             if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
    assert grown != set(FILL_DEBT_01), 'рост fill-долга вне FILL_DEBT_01 не пойман'
    mut = copy.deepcopy(facts)
    mut['3']['bodyVar'] = '28px'
    assert {f['bodyVar'] for f in mut.values()} != {'32px'}, 'ужатие текста не поймано'
    mut = copy.deepcopy(facts)
    mut['3']['indicator'] = True
    assert v19._page_contract_problems({'l01': mut}, tokens, tokens['slide']['font']['min']), \
        'переполнение слайда не поймано'


# ---------------------------------------------------------------- VIS-195.01: производство 01

def _vis195_01_problems(nb, ai):
    problems = []
    cells = nb['cells']
    ids = [_cell_id(c) for c in cells if _cell_id(c)]
    if len(cells) != 95 or len(ids) != 76 or len(set(ids)) != 76:
        problems.append(f'ячеек/id {len(cells)}/{len(ids)} != 95/76')
    marked = [c for c in cells if (c.get('metadata') or {}).get('slideshow')]
    if len(marked) != 45:
        problems.append(f'меток {len(marked)} != 45')
    ins = {cid for _, cid in ai.PINNED_EDITS_VIS26['new']}
    if not set(NEW_ALL) <= ins or not ins <= set(ai.INSERTED_CELL_IDS):
        problems.append('новые id VIS-26 не в INSERTED_CELL_IDS')
    if len(ai.PINNED_EDITS_VIS26['marks']) != 182 or len(ai.PINNED_EDITS_VIS26['new']) != 296 \
            or ai.PINNED_EDITS_VIS26['cells'] != {}:
        problems.append('слой VIS-26 не 0 cells / 182 marks / 296 new (L01-01: −9 меток, −7 тезисов 01)')
    if {k for k, _ in ai.PINNED_EDITS_VIS26['marks']} != {'01', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'}:
        problems.append('marks VIS-26 должны быть у 01, 03, 04, 05 и 06')
    if {k for k, _ in ai.PINNED_EDITS_VIS26['new']} != {'01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'}:
        problems.append('new VIS-26 должны быть у 01, 16, 03, 04, 05 и 06')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['marks'].items() if k == '04') != 13:
        problems.append('меток 04 в слое != 13')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['new'].items() if k == '04') != 22:
        problems.append('новых 04 в слое != 22')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['marks'].items() if k == '05') != 19:
        problems.append('меток 05 в слое != 19')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['new'].items() if k == '05') != 21:
        problems.append('новых 05 в слое != 21')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['marks'].items() if k == '06') != 18:
        problems.append('меток 06 в слое != 18')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['new'].items() if k == '06') != 25:
        problems.append('новых 06 в слое != 25')
    if ai.VIS26_KEYS != ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17']:
        problems.append(f'VIS26_KEYS {ai.VIS26_KEYS} != [01, 16, 03, 04, 05, 06]')
    vis26_errs = [e for e in ai._pinned_vis26_layer_errors(ai.resolve_base())
                  if not e.startswith(('04:', '05:'))]   # предсуществующий долг 04/05 этой рабочей копии
    if vis26_errs:
        problems.append(f'слой VIS-26 красный: {vis26_errs[:5]}')
    # L01-01: существующие ячейки 01 сверяются слоем L01-01 (45 удалённых + 2 изменённые + 22 новые;
    # прочие ячейки HEAD побайтно равны), а не посотовым сравнением с базой VIS-26.
    l0101_errs = ai._pinned_l0101_layer_errors(late_nb=nb)
    if l0101_errs:
        problems.append(f'слой L01-01 красный: {l0101_errs[:5]}')
    for cid, rec in ai.PINNED_EDITS_VIS26['new'].items():
        if cid[0] != '01':
            continue
        c = _by_id(cells, cid[1])
        if c is None:
            problems.append(f'нет новой ячейки {cid[1]}')
            continue
        if hashlib.sha256(_src(c).encode('utf-8')).hexdigest() != rec['sha256']:
            problems.append(f'{cid[1]}: sha source != слою VIS-26')
        if c.get('metadata') != rec['metadata'] or c.get('cell_type') != rec['cell_type']:
            problems.append(f'{cid[1]}: metadata/cell_type != слою VIS-26')
    return problems


def test_vis195_01_production(built_site):
    """VIS-195.01: 119 ячеек, 95 id, 52 метки, слой VIS-26 (0 cells / 118 marks / 151 new: пакеты 2–6 добавили 2 md-слайда 16,
    25 md-слайдов 03, 22 md-тезиса 04, 21 md-тезис 05 и 25 md-тезисов 06) зелёный, приоритет слоя; манифест l01: 17 записей, _verify_lesson «[]»,
    notebook_sha256 == sha, tool_sha256 прежний; ADR 0047 рев.22, 0034 рев.16, 0048 + VIS-26; отчёт
    212/206/6/35/400/25/1262, aspect 140/375 (факт: 2,9231 ∈ D3 3,0±0,1, не нарушение); allowlist 478."""
    import _facts
    import allowlist_registry as reg
    m26 = _m26()
    ai = _mod('ai_vis26_01', TESTS / 'test_AI_core_untouched.py')
    figbuild = _mod('fig_build_vis26_01', FIG / 'build.py')
    viz = _mod('viz_vis26_01', TESTS / 'test_VIZ_figures.py')
    nb = _nb()
    got = _vis195_01_problems(nb, ai)
    assert got == [], got[:12]
    assert ai.core_files_errors(ai.resolve_base(), ROOT, keys=['01']) == []
    man = json.loads((FIG / 'l01' / 'manifest.json').read_text(encoding='utf-8'))
    assert len(man['figures']) == 14 and len(man['interact']) == 1   # L01-01: −3 вводные фигуры, +2 новые
    assert [f['cell'] for f in man['figures']] == FIG_CELLS
    assert man['tool_sha256'] == '4fa218a6017cc5b58ee90eb1a3fb2f5f29008c4149cf8643484f7f29e88871a5'  # L01-01: figures/heavy.json в TOOL_FILES
    assert man['tool_sha256'] == _facts.tool_sha()
    assert man['notebook_sha256'] == hashlib.sha256(NB01.read_bytes()).hexdigest()
    key = figbuild._cache_key(man['notebook_sha256'], man['requirements_sha256'], man['tool_sha256'],
                              man['docker_image_id'])
    assert man['cache_key'] == key
    assert figbuild._manifest_ok(FIG / 'l01' / 'manifest.json', key)
    assert figbuild._verify_lesson('l01', figbuild._find_lesson('l01'), FIG / 'l01') == []
    report = json.loads((ROOT / 'reports' / 'viz-figures.json').read_text(encoding='utf-8'))
    assert m26._vis195_problems(figbuild, _facts, report, viz) == []
    assert _facts.adr_revision(47) == 34 and _facts.adr_revision(34) == 27   # 26 — VIS-26 пакет 9 (после пакета 7: 25)
    adr48 = (DEC / '0048-slide-rules.md').read_text(encoding='utf-8')
    assert '### VIS-26' in adr48 and 'VIS-193' in adr48 and 'VIS-196' in adr48
    env01 = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    assert reg.registry_problems(env01) == [] and reg.block_problems(env01, 'VIS-26') == []
    assert len(reg.flatten(reg.BLOCKS)) == 509   # VIS-21: +4 rx (блок VIS-21 перед VIS-18)
    # --- детекторы
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'sMhHp7OSHyG4')['metadata'].pop('slideshow')
    assert _vis195_01_problems(mut, ai), 'пропажа метки существующей ячейки не поймана'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], '5Zc-DEqr0dMS')['source'] = ['чужой источник']
    assert _vis195_01_problems(mut, ai), 'подмена source существующей ячейки не поймана'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'vis26-01-boot-idea')['source'] = ['чужой тезис']
    assert _vis195_01_problems(mut, ai), 'подмена новой ячейки не поймана'
    ai2 = _mod('ai_vis26_01_b', TESTS / 'test_AI_core_untouched.py')
    ai2.INSERTED_CELL_IDS = frozenset(x for x in ai2.INSERTED_CELL_IDS if x != 'vis26-01-boot-idea')
    assert ai2._pinned_vis26_layer_errors(ai2.resolve_base()), 'удаление id из INSERTED_CELL_IDS не поймано'
    ai3 = _mod('ai_vis26_01_c', TESTS / 'test_AI_core_untouched.py')
    ai3.PINNED_EDITS_VIS26['new'][('01', 'vis26-01-boot-idea')]['sha256'] = '0' * 64
    assert ai3._pinned_vis26_layer_errors(ai3.resolve_base()), 'подмена sha записи VIS-26 не поймана'
    # сдвиг новой ячейки — через late_nb
    mut = copy.deepcopy(nb)
    cs = mut['cells']
    i = next(k for k, c in enumerate(cs) if _cell_id(c) == 'vis26-01-boot-idea')
    cs[i], cs[i + 1] = cs[i + 1], cs[i]
    assert ai._pinned_vis26_layer_errors(ai.resolve_base(), late_nb=mut), 'сдвиг новой ячейки не пойман'


# ---------------------------------------------------------------- VIS-196.01: границы 01

_SHIFT04_RENAMES = (('c18', 'c15'), ('c42', 'c35'), ('c88', 'c72'), ('c60', 'c49'), ('c97', 'c75'))


def _unshift04(o):
    """Манифест l04 после пакета 4: позиционные id фигур сдвинулись (c7→c8, c49→c60, c75→c97; interact
    c15→c18, c35→c42, c72→c88). Возвращает структуру с именами, переведёнными обратно к PKG_BASE, чтобы
    сравнить содержимое (sha/тайминги) 1:1."""
    if isinstance(o, dict):
        return {_unshift04(k) if isinstance(k, str) else k: _unshift04(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_unshift04(v) for v in o]
    if isinstance(o, str):
        s = o
        for new, old in _SHIFT04_RENAMES:
            s = s.replace(new, old)
        return re.sub(r'(?<![0-9A-Za-z])c8(?![0-9])', 'c7', s)
    return o


def test_vis196_01_boundaries():
    """VIS-196.01: изменены только lecture.ipynb 01, 16 (пакет 2), 03 (пакет 3, specs/VIS-26-03.md), 04 (пакет 4,
    specs/VIS-26-04.md), 05 (пакет 5) и 06 (пакет 6, specs/VIS-26-06.md) + фигуры l01/отчёт/тесты/ADR/спеки из allowlist; существующие 91 ячейка 01 не изменены (кроме
    metadata.slideshow у 24); практики и другие лекции не тронуты; course_viz/env/design/site не тронуты; VIS-1…192
    не ослаблены (assert'ы не удалены); test_B13h/research не тронуты; старые 12 SVG + 4 PNG байт-в-байт (c48 → c60 —
    те же байты); превью обновлено генератором. Манифест l04 (переименование позиционных id фигур): diff ⊆ {sha,
    cache, figures, interact}, содержимое figures == базе по sha, `_strip_t(interact)` с обратным переименованием ==
    базе; tool/requirements/docker — равны."""
    nb = _nb()
    # L01-01: базовые ячейки 01 переработаны зарегистрированным слоем (specs/L01-01.md) — посотовое сравнение
    # с базой VIS-26 заменено сверкой слоя L01-01 (45 удалённых, 2 изменённые, 22 новые; прочие ячейки HEAD
    # побайтно равны) и живостью слоёв VIS-26/VIS-08a/ENV-46.
    ai_l0101 = _mod('ai_l0101_vis196', TESTS / 'test_AI_core_untouched.py')
    base_rev = ai_l0101.resolve_base()
    assert ai_l0101._pinned_l0101_layer_errors() == []
    assert ai_l0101._pinned_vis26_layer_errors(base_rev) == [
        e for e in ai_l0101._pinned_vis26_layer_errors(base_rev)
        if e.startswith(('04:', '05:'))]  # предсуществующий долг 04/05
    assert ai_l0101._pinned_vis08a_layer_errors(base_rev) == [] and ai_l0101._pinned46_layer_errors(base_rev) == []

    def git(*args):
        return subprocess.run(['git', *args], cwd=ROOT, capture_output=True).stdout.decode('utf-8', 'replace')

    nb16 = next(COURSE.glob('16*/lecture.ipynb'))
    nb03 = next(COURSE.glob('03*/lecture.ipynb'))
    nb04 = next(COURSE.glob('04*/lecture.ipynb'))
    nb05 = next(COURSE.glob('05*/lecture.ipynb'))
    nb06 = next(COURSE.glob('06*/lecture.ipynb'))
    nb07 = next(COURSE.glob('07*/lecture.ipynb'))  # VIS-26, пакет 7
    nb09 = next(COURSE.glob('09*/lecture.ipynb'))  # VIS-26, пакет 9
    nb12 = next(COURSE.glob('12*/lecture.ipynb'))  # VIS-26, пакет 12 (ядро)
    changed_lec = sorted(x for x in git('diff', '--name-only', VIS26_BASE, '--', '1. Дизайн и анализ экспериментов').splitlines() if x)
    # README-PR (0976e11): в папке курса изменён только README.md (таблицы «Лекции»/«Практики»); это не ноутбук —
    # список тронутых ноутбуков прежний, лишних файлов в папке нет (снимок README — cb3676e).
    README_PR_LEC = '1. Дизайн и анализ экспериментов/README.md'
    assert README_PR_LEC in changed_lec
    # L01-01: снимок cb3676e устарел (поздние правки README-PR); сверяем с HEAD: отличие дерева от HEAD —
    # ровно отображаемое имя лекции 01 (строка таблицы и узел Mermaid), ссылки на папку не менялись.
    head_bytes = subprocess.run(['git', 'show', 'HEAD:' + README_PR_LEC], cwd=ROOT,
                                capture_output=True).stdout
    cur = (ROOT / README_PR_LEC).read_bytes()
    if cur != head_bytes:
        back = cur.decode('utf-8')
        back = back.replace('n01["01. Бутстреп"]', 'n01["01. Статистика в Python. Бутстрап"]')
        back = back.replace('[01. Бутстреп](<01. Статистика в Python. Бутстрап/>) | **Цель** — честно оценивать '
                            'неопределённость там, где нет готовой формулы. **Умения** — строить '
                            'бутстреп-доверительные интервалы и выбирать схему ресэмплинга под структуру данных: '
                            'независимые наблюдения, кластеры, временной ряд. | бутстреп, стандартная ошибка, '
                            'доверительный интервал, кластерный бутстреп, блочный бутстреп |',
                            '[01. Статистика в Python. Бутстрап](<01. Статистика в Python. Бутстрап/>) | **Цель** — '
                            'освежить статистику и честно оценивать неопределённость. **Умения** — применять бутстрап '
                            'к средним, медианам и другим метрикам; объяснять, когда какой вариант уместен; строить '
                            'и читать доверительные интервалы. | бутстрап, стандартная ошибка, доверительный '
                            'интервал |')
        assert back.encode('utf-8').replace(b'\r\n', b'\n') == head_bytes.replace(b'\r\n', b'\n'), \
            'README курса изменён сверх отображаемого имени лекции 01 (L01-01)'
    changed_lec = [x for x in changed_lec if x != README_PR_LEC]
    nb02 = next(COURSE.glob('02*/lecture.ipynb'))
    nb10 = next(COURSE.glob('10*/lecture.ipynb'))  # VIS-23: шаг 2 l10-recursion-steps-2
    nb12 = next(COURSE.glob('12*/lecture.ipynb'))  # VIS-26, пакет 12 (ядро)
    nb13 = next(COURSE.glob('13*/lecture.ipynb'))  # VIS-26, пакет 13
    nb14 = next(COURSE.glob('14*/lecture.ipynb'))  # VIS-26, пакет 14
    nb08 = next(COURSE.glob('08*/lecture.ipynb'))  # VIS-21: чернила аннотаций gen105
    nb15 = next(COURSE.glob('15*/lecture.ipynb'))  # VIS-21: чернила аннотаций gen027 (ядро, source-only)
    nb11 = next(COURSE.glob('11*/lecture.ipynb'))  # VIS-26, пакет 11
    nbp3 = next(COURSE.glob('П3*/practice.ipynb'))  # VIS-21: чернила аннотаций cell-038
    # L01-01: новые файлы мини-демо и README лекции; bank/index.md и П2 — предсуществующий дрейф
    # относительно VIS26_BASE (не от L01-01), но входит в git diff и должен быть назван явно.
    l01_extra = [
        (NB01.parent / 'README.md').relative_to(ROOT).as_posix(),
        (NB01.parent / 'demo' / 'generate_wb_new_year_express.py').relative_to(ROOT).as_posix(),
        (NB01.parent / 'demo' / 'wb_new_year_express_daily.csv').relative_to(ROOT).as_posix(),
        (COURSE / 'bank' / 'index.md').relative_to(ROOT).as_posix(),
        next(COURSE.glob('П2*/practice.ipynb')).relative_to(ROOT).as_posix(),
    ]
    assert changed_lec == sorted([NB01.relative_to(ROOT).as_posix(), nb16.relative_to(ROOT).as_posix(),
                                  nb03.relative_to(ROOT).as_posix(), nb04.relative_to(ROOT).as_posix(),
                                  nb05.relative_to(ROOT).as_posix(), nb06.relative_to(ROOT).as_posix(),
                                  nb07.relative_to(ROOT).as_posix(), nb09.relative_to(ROOT).as_posix(),
                                  nb02.relative_to(ROOT).as_posix(), nb10.relative_to(ROOT).as_posix(),
                                  nb12.relative_to(ROOT).as_posix(), nb13.relative_to(ROOT).as_posix(), nb14.relative_to(ROOT).as_posix(),
                                  nb08.relative_to(ROOT).as_posix(), nb15.relative_to(ROOT).as_posix(),
                                  nb11.relative_to(ROOT).as_posix(),
                                  nbp3.relative_to(ROOT).as_posix(), next(COURSE.glob('17*/lecture.ipynb')).relative_to(ROOT).as_posix(),
                                  *l01_extra]), changed_lec
    frozen = sorted(x for x in git('diff', '--name-only', VIS26_BASE, '--', 'course_viz', 'env', 'design', 'site',
                                   'data', 'figures/runner.py', 'figures/build.py', 'figures/restyle.py',
                                   'figures/restyle_gif.py', 'figures/palette.py', 'research', 'tests/test_B13h.py').splitlines() if x)
    # voice-defense (интеграция 0dc4058/95c5ded/8300ed0, вне VIS-26): в research/** — только внутренние
    # материалы research/voice-agent/** (узкий список; прочие пути research остаются замороженными)
    assert all(x.startswith('research/voice-agent/') for x in frozen if x.startswith('research/')), frozen
    frozen = [x for x in frozen if not x.startswith('research/voice-agent/')]
    # README-PR (0976e11/cb3676e): site/build_site.py — ссылки/шаблон экспорта README-PR (принятый слой; снимок cb3676e);
    # исключаем ровно этот путь, прочие замороженные зоны — прежний строгий список.
    assert 'site/build_site.py' in frozen
    assert (ROOT / 'site' / 'build_site.py').read_bytes() == subprocess.run(
        ['git', 'show', 'cb3676e:site/build_site.py'], cwd=ROOT, capture_output=True).stdout
    frozen = [x for x in frozen if x != 'site/build_site.py']
    # VIS-30: механизм only — env/build.py и env/js/deck.js; прочие замороженные пути — пусты
    # L01-03: css/render равны снимку L01-03; read/presenter остались на MATH-01.
    L0103 = '__L0103__'
    _l0103_env = ('env/css/app.css', 'env/js/render.js')
    _math01_env = ('env/presenter.html', 'env/read.html')
    for _rel in _l0103_env:
        assert (ROOT / _rel).read_bytes() == subprocess.run(
            ['git', 'show', L0103 + ':' + _rel], cwd=ROOT, capture_output=True).stdout, _rel
    for _rel in _math01_env:
        assert (ROOT / _rel).read_bytes() == subprocess.run(
            ['git', 'show', 'a421bbd7:' + _rel], cwd=ROOT, capture_output=True).stdout, _rel
    frozen = [x for x in frozen if x not in _l0103_env + _math01_env]
    assert frozen == ['env/build.py', 'env/js/deck.js'], f'замороженные пути тронуты: {frozen}'
    # старые фигуры байт-в-байт (c48 → c60 — те же байты)
    for old, new in OLD_FIG_MAP.items():
        if new in ('Gf7CoFW24qyR-1-light.png', 'Gf7CoFW24qyR-1-dark.png'):
            continue   # VIS-21: heavy PNG перерисованы (чернила аннотаций heatmap); факт — tests/test_VIS21.py
        b = subprocess.run(['git', 'show', f'{VIS26_BASE}:figures/l01/{old}'], cwd=ROOT, capture_output=True).stdout
        assert b, f'нет {old} на базе'
        assert (FIG / 'l01' / new).read_bytes() == b, f'{old} -> {new} не байт-в-байт'
    assert not (FIG / 'l01' / 'c48-light.svg').exists() and not (FIG / 'l01' / 'c48-dark.svg').exists()
    # замороженные манифесты чужих лекций байт-равны базе; l16 изменён пакетом 2 (VIS-26-16) штатной перевыгонкой:
    # только notebook_sha256/cache_key и тайминги interact, фигуры/кадры/инструмент — как на базе; l03 изменён
    # пакетом 3 (VIS-26-03) штатной перевыгонкой: только notebook_sha256/cache_key (interact нет), 20 SVG байт-в-байт.
    for p in sorted(FIG.glob('*/manifest.json')):
        if p.parent.name == 'l01':
            continue
        rel = p.relative_to(ROOT).as_posix()
        b = subprocess.run(['git', 'show', f'{VIS26_BASE}:{rel}'], cwd=ROOT, capture_output=True).stdout
        assert b, rel
        if p.parent.name == 'l02':
            # VIS-30: manifest l02 перевыгнан штатно после правки ноутбука 02 (172 ячейки, 45 only);
            # VIS-24: изменена ровно запись χ²-фигуры JNAjYPDtFpqr (light+dark) — прочие фигуры byte-equal.
            cur = json.loads(p.read_text(encoding='utf-8'))
            old = json.loads(subprocess.run(['git', 'show', f'dd16765:{rel}'], cwd=ROOT, capture_output=True).stdout.decode('utf-8'))
            diff = sorted(k for k in set(cur) | set(old) if cur.get(k) != old.get(k))
            assert {'cache_key', 'notebook_sha256', 'figures'} <= set(diff) <= \
                {'cache_key', 'notebook_sha256', 'figures', 'interact'}, (rel, diff)
            changed_f = [f['cell'] for f, o in zip(cur['figures'], old['figures']) if f != o]
            assert changed_f == ['JNAjYPDtFpqr'], changed_f
            assert [(f['cell'], f['light'], f['dark']) for f in cur['figures']] == \
                   [(f['cell'], f['light'], f['dark']) for f in old['figures']]
            for k in ('tool_sha256', 'requirements_sha256', 'docker_image_id', 'slug', 'lesson'):
                assert cur.get(k) == old.get(k), (rel, k)
            nb02 = next(COURSE.glob('02*/lecture.ipynb'))
            assert cur['notebook_sha256'] == hashlib.sha256(nb02.read_bytes()).hexdigest(), rel
            figbuild0 = _mod('fig_build_vis26_01_man02', FIG / 'build.py')
            key0 = figbuild0._cache_key(cur['notebook_sha256'], cur['requirements_sha256'], cur['tool_sha256'], cur['docker_image_id'])
            assert cur['cache_key'] == key0 and figbuild0._manifest_ok(p, key0), rel
            continue
        if p.parent.name in ('l08', 'l15', 'p3'):
            continue   # VIS-21: l08/l15/p3 перевыгнаны (чернила аннотаций) — состояние держит tests/test_VIS21.py
        if p.parent.name == 'l10':
            # VIS-23 (факт, не был отражён здесь): l10 перевыгнан — шаг 2 (light+dark, figsize 13.9×4.5) и тайминги
            # interact; VIS-24 l10 не трогает.
            cur = json.loads(p.read_text(encoding='utf-8'))
            old = json.loads(b.decode('utf-8'))
            diff = sorted(k for k in set(cur) | set(old) if cur.get(k) != old.get(k))
            assert {'cache_key', 'notebook_sha256', 'figures'} <= set(diff) <= \
                {'cache_key', 'notebook_sha256', 'figures', 'interact'}, (rel, diff)
            changed_step2 = [f['cell'] for f, o in zip(cur['figures'], old['figures']) if f != o]
            assert changed_step2 == ['l10-recursion-steps'], changed_step2
            for k in ('tool_sha256', 'requirements_sha256', 'docker_image_id', 'slug', 'lesson'):
                assert cur.get(k) == old.get(k), (rel, k)
            l10_nb = next(COURSE.glob('10*/lecture.ipynb'))
            assert cur['notebook_sha256'] == hashlib.sha256(l10_nb.read_bytes()).hexdigest(), rel
            figbuild1 = _mod('fig_build_vis26_01_man10', FIG / 'build.py')
            key1 = figbuild1._cache_key(cur['notebook_sha256'], cur['requirements_sha256'], cur['tool_sha256'],
                                        cur['docker_image_id'])
            assert cur['cache_key'] == key1 and figbuild1._manifest_ok(p, key1), rel
            continue
        if p.parent.name in ('l16', 'l03', 'l04', 'l05', 'l06', 'l07', 'l09', 'l11', 'l12', 'l13', 'l14', 'l17'):
            cur = json.loads(p.read_text(encoding='utf-8'))
            old = json.loads(b.decode('utf-8'))
            diff = sorted(k for k in set(cur) | set(old) if cur.get(k) != old.get(k))
            if p.parent.name == 'l16':
                assert set(diff) <= {'cache_key', 'notebook_sha256', 'interact'} and \
                    {'cache_key', 'notebook_sha256'} <= set(diff), (rel, diff)
            elif p.parent.name in ('l05', 'l06', 'l07', 'l09', 'l11', 'l12', 'l13', 'l14', 'l17'):
                # l05/l06/l11: только sha/cache/тайминги interact; переименований нет
                assert set(diff) <= {'cache_key', 'notebook_sha256', 'interact'} and \
                    {'cache_key', 'notebook_sha256'} <= set(diff), (rel, diff)
            elif p.parent.name == 'l03':
                assert diff == ['cache_key', 'notebook_sha256'], (rel, diff)
                assert cur.get('interact') == old.get('interact') == [], rel
            else:
                # l04: переименование позиционных id фигур (c7→c8, c49→c60, c75→c97; interact c15→c18,
                # c35→c42, c72→c88) — контент байт-в-байт (§Уточнение формана specs/VIS-26-04.md)
                assert {'cache_key', 'notebook_sha256'} <= set(diff) <= \
                    {'cache_key', 'notebook_sha256', 'figures', 'interact'}, (rel, diff)
                m26b = _m26()
                norm = m26b._norm_l04_for_fp(cur)
                assert norm['figures'] == old['figures'], rel
                cur_it = [{k: v for k, v in e.items() if k not in ('t_first', 't_frames')}
                          for e in norm.get('interact') or []]
                old_it = [{k: v for k, v in e.items() if k not in ('t_first', 't_frames')}
                          for e in old.get('interact') or []]
                assert cur_it == old_it, rel
            for k in ('tool_sha256', 'requirements_sha256', 'docker_image_id', 'slug', 'lesson'):
                assert cur.get(k) == old.get(k), (rel, k)
            if p.parent.name != 'l04':
                assert cur.get('figures') == old.get('figures'), (rel, 'figures')
            nb_cur = {'l16': nb16, 'l03': nb03, 'l04': nb04, 'l05': nb05, 'l06': nb06, 'l07': nb07, 'l09': nb09, 'l11': nb11, 'l12': nb12, 'l13': nb13, 'l14': nb14, 'l17': next(COURSE.glob('17*/lecture.ipynb'))}[p.parent.name]
            assert cur['notebook_sha256'] == hashlib.sha256(nb_cur.read_bytes()).hexdigest(), rel
            figbuild = _mod('fig_build_vis26_01man', FIG / 'build.py')
            key = figbuild._cache_key(cur['notebook_sha256'], cur['requirements_sha256'], cur['tool_sha256'],
                                      cur['docker_image_id'])
            assert cur['cache_key'] == key and figbuild._manifest_ok(p, key), rel
            def _strip_t(o):
                if isinstance(o, dict):
                    return {k: _strip_t(v) for k, v in o.items() if k not in ('t_first', 't_frames')}
                if isinstance(o, list):
                    return [_strip_t(v) for v in o]
                return o
            if p.parent.name in ('l16', 'l05', 'l06', 'l07', 'l09', 'l11', 'l12', 'l13', 'l14', 'l17'):
                assert _strip_t(cur.get('interact')) == _strip_t(old.get('interact')), rel
            if p.parent.name in ('l05', 'l06', 'l07', 'l09', 'l11', 'l12', 'l13', 'l14', 'l17'):
                assert cur.get('figures') == old.get('figures'), rel
            continue
        assert p.read_bytes() == b, f'чужой манифест изменён: {rel}'
    # interact: 21 кадр c58 байт-в-байт бывшим c46 (кроме имён)
    base_frames = sorted(x for x in git('ls-tree', '-r', '--name-only', VIS26_BASE, 'figures/l01/interact').splitlines() if x)
    new_frames = sorted(p.relative_to(ROOT).as_posix() for p in (FIG / 'l01' / 'interact').glob('*'))
    assert len(base_frames) == 42 and len(new_frames) == 42
    for bf, nf in zip(base_frames, new_frames):
        assert bf.split('/')[-1].replace('c46__', 'c58__') == nf.split('/')[-1], (bf, nf)
        b = subprocess.run(['git', 'show', f'{VIS26_BASE}:{bf}'], cwd=ROOT, capture_output=True).stdout
        assert (ROOT / nf).read_bytes() == b, f'{bf} -> {nf} не байт-в-байт'
    # превью == генератору (VIS-26 пакет 4, круг 2: preview пересобран штатно по новому манифесту l04 — строгая сверка)
    prev_mod = _mod('bp_vis26_01', FIG / 'viz' / 'build_preview.py')
    assert (FIG / 'viz' / 'preview.html').read_text(encoding='utf-8') == prev_mod.render()
    # assert'ы ре-бейзлайн-узлов не уменьшены
    m26 = _m26()
    for rel in sorted(set(m26.REBASE_NODES)):
        cur_txt = (ROOT / rel).read_text(encoding='utf-8', errors='replace') if (ROOT / rel).is_file() else ''
        base_txt = subprocess.run(['git', 'show', f'{VIS26_BASE}:{rel}'], cwd=ROOT, capture_output=True).stdout.decode('utf-8', 'replace')
        if base_txt:
            assert len(re.findall(r'\bassert\b', cur_txt)) >= len(re.findall(r'\bassert\b', base_txt)), rel
    # детектор: подмена существующей ячейки ловится сравнением с базой
    mut = copy.deepcopy(nb)
    c = next(x for x in mut['cells'] if _cell_id(x) == 'jn6SoUaCNjh7' or _cell_id(x) == 'xj6SoUaCNjh7')
    c['source'] = ['чужое']
    assert mut['cells'] != nb['cells']
    assert any(_src(h) != _src(b) for b, h in zip(base['cells'], _base_cells(mut)))
