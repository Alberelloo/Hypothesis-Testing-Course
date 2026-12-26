"""VIS-26 пакет 13 — лекция 13 «Байесовские A/B тесты»: колода 19 слайдов (2 title + 17 text + 0 columns +
0 hero), 17 новых slides-only markdown-тезисов (vis26-13-*: 9 slide + 8 fragment), 10 меток существующих ячеек (все
slide), 97 ячеек, 27 меток (19 slide + 8 fragment), 0 новых фигур.

Инварианты VIS-193.13…VIS-196.13 (specs/VIS-26-13.md §9). Тест не содержит литерала «slides N» (ENV-181). Чтение 13 не
меняется (VIS-30: текст чтения = базовый ноутбук; тезисы — slides-only слой): 22 слайда чтения, TOC 23 пункта
(12 блоков H2/H3 = 10 требуемых + 2 служебных: «Библиотеки», «Источники»), digest чтения 13 =
1e592f7348fc96a1483f82ed88c49f6bcd5ebff9ddcf07c6adcc4dd62fb8e10b. Chrome-замер 13 (VIS-194.13, 1280×900):
19 слайдов, over = ∅, SHRUNK_OK_13 = {1: '28px'}, FILL_DEBT_13 = {3, 7, 8, 9, 10, 11, 13, 14, 16},
minNonScript = 20, bodyClientWidth = 1824, dots 19, «N / 19», blockText == section. Манифест l13 перевыгнан штатно
(`figures/build.py --lesson 13`): изменились только notebook_sha256, cache_key и тайминги interact; фигуры/кадры/
numbers.md/report/baseline/preview — байт-в-байт PKG_BASE."""
import copy
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
TESTS = ROOT / 'tests'
FIG = ROOT / 'figures'
COURSE = ROOT / '1. Дизайн и анализ экспериментов'
DEC = ROOT / 'docs' / 'decisions'
NB13 = next(COURSE.glob('13*/lecture.ipynb'))
SPEC = ROOT / 'specs' / 'VIS-26-13.md'
PKG_BASE = '548e5108'      # HEAD на момент спеки пакета 13 (specs/VIS-26-13.md)

NEW_MD = ['vis26-13-two-questions',
 'vis26-13-bayes',
 'vis26-13-case',
 'vis26-13-pymc',
 'vis26-13-pymc-results',
 'vis26-13-decision',
 'vis26-13-conv',
 'vis26-13-priors',
 'vis26-13-aa-real',
 'vis26-13-exact-pvalue',
 'vis26-13-peeking',
 'vis26-13-loss',
 'vis26-13-revenue-model',
 'vis26-13-revenue',
 'vis26-13-abc',
 'vis26-13-compare',
 'vis26-13-conclusion']
AFTER = {'vis26-13-two-questions': 'b10c-intro',
 'vis26-13-bayes': 'C95Wjq5hq-v5',
 'vis26-13-case': 'yTEzGJGDNM1n',
 'vis26-13-pymc': 'm5Z0QuMaq6Tv',
 'vis26-13-pymc-results': 'b10c-wf-summary-md',
 'vis26-13-decision': 'UdoGVeIiqTCy',
 'vis26-13-conv': '3b1HGJo8sUrg',
 'vis26-13-priors': 'T_Z-2N9axnY-',
 'vis26-13-aa-real': 'Ixue5sjxzGpZ',
 'vis26-13-exact-pvalue': 'gen079',
 'vis26-13-peeking': 'gen082',
 'vis26-13-loss': 'gen085',
 'vis26-13-revenue-model': 'OyRWZ8KUskGw',
 'vis26-13-revenue': 'vy4jSgLoDtKC',
 'vis26-13-abc': 'r9WE-DCHsZyO',
 'vis26-13-compare': 'KWbIeyEDKbE0',
 'vis26-13-conclusion': 'ee2jHH8MKbfc'}
NEW_KINDS = {'vis26-13-two-questions': 'fragment',
 'vis26-13-bayes': 'fragment',
 'vis26-13-case': 'slide',
 'vis26-13-pymc': 'fragment',
 'vis26-13-pymc-results': 'slide',
 'vis26-13-decision': 'fragment',
 'vis26-13-conv': 'fragment',
 'vis26-13-priors': 'slide',
 'vis26-13-aa-real': 'slide',
 'vis26-13-exact-pvalue': 'slide',
 'vis26-13-peeking': 'slide',
 'vis26-13-loss': 'slide',
 'vis26-13-revenue-model': 'fragment',
 'vis26-13-revenue': 'slide',
 'vis26-13-abc': 'fragment',
 'vis26-13-compare': 'fragment',
 'vis26-13-conclusion': 'slide'}
LEADS = {'vis26-13-case': 'Кейс: байесовская калибровка весов',
 'vis26-13-pymc-results': 'Что показал прогон в PyMC',
 'vis26-13-priors': 'Слабый и сильный приор',
 'vis26-13-aa-real': 'A/A и истинный эффект',
 'vis26-13-exact-pvalue': 'Проверка MCMC и связь с p-value',
 'vis26-13-peeking': 'Подглядывание: два разных вопроса',
 'vis26-13-loss': 'Ожидаемые потери',
 'vis26-13-revenue': 'Выручка: три сценария',
 'vis26-13-conclusion': 'Заключение'}
OLD_MARKS = {'gen000': 'slide',
 'b10c-intro': 'slide',
 'Hr6eDSs3qLdI': 'slide',
 'C95Wjq5hq-v5': 'slide',
 'm5Z0QuMaq6Tv': 'slide',
 'UdoGVeIiqTCy': 'slide',
 '3b1HGJo8sUrg': 'slide',
 'OyRWZ8KUskGw': 'slide',
 'r9WE-DCHsZyO': 'slide',
 'KWbIeyEDKbE0': 'slide'}
NUM_SOURCES = {'7': 74,
 '0%': 44,
 '10': 53,
 '23': 40,
 '23%': 20,
 '5%': 54,
 '77': 40,
 '8%': 74,
 '95': 53,
 '+5%': 41,
 '1.0': 62,
 '10%': 38,
 '100': 20,
 '110': 55,
 '125': 55,
 '16%': 70,
 '17%': 53,
 '200': 53,
 '34%': 53,
 '400': 22,
 '450': 10,
 '470': 12,
 '50%': 38,
 '500': 10,
 '77%': 53,
 '900': 59,
 '94%': 41,
 '95%': 7,
 '97%': 53,
 '99%': 53,
 '−5%': 41,
 '+25%': 67,
 '+54%': 41,
 '0.01': 56,
 '0.08': 67,
 '0.10': 67,
 '0.11': 69,
 '0.84': 56,
 '0.95': 49,
 '0.96': 56,
 '0.98': 65,
 '1.01': 22,
 '10.5': 69,
 '1000': 55,
 '12.5': 67,
 '2021': 22,
 '2300': 40,
 '4.4%': 65,
 '5.1%': 53,
 '5000': 38,
 '7700': 40,
 '8.5%': 46,
 '8.7%': 46,
 '9.3%': 46,
 '−20%': 67,
 '−48%': 41,
 '+2.1%': 44,
 '+2.3%': 44,
 '0.000': 30,
 '0.01%': 56,
 '0.11%': 56,
 '0.111': 30,
 '0.225': 48,
 '0.934': 48,
 '0.956': 30,
 '−0.9%': 44,
 '0.002%': 56,
 '0.2276': 30,
 '0.2395': 30,
 '0.9908': 30,
 '11 000': 55,
 '11 250': 55,
 '0.01243': 42,
 '0.02265': 42,
 '100 000': 55}
TITLES = ['13. Байесовские A/B тесты',
 'Байесовский и частотный подходы',
 'Байесовская статистика',
 'Теоретическая справка',
 'Кейс: байесовская калибровка весов',
 'Байесовская статистика в PyMC',
 'Что показал прогон в PyMC',
 'Байесовский A/B-тест',
 'Байесовский A/B на конверсиях',
 'Слабый и сильный приор',
 'A/A и истинный эффект',
 'Проверка MCMC и связь с p-value',
 'Подглядывание: два разных вопроса',
 'Ожидаемые потери',
 'Байесовский A/B на выручке',
 'Выручка: три сценария',
 'Байесовский A/B/C на конверсиях',
 'Сравнение байесовского и частотного A/B-тестирования',
 'Заключение']
LAYOUTS = ['title',
 'text',
 'title',
 'text',
 'text',
 'text',
 'text',
 'text',
 'text',
 'text',
 'text',
 'text',
 'text',
 'text',
 'text',
 'text',
 'text',
 'text',
 'text']
SECTIONS = ['13. Байесовские A/B тесты',
 'Байесовский и частотный подходы',
 'Байесовская статистика',
 'Байесовская статистика',
 'Байесовская статистика',
 'Байесовская статистика',
 'Байесовская статистика',
 'Байесовский A/B-тест',
 'Байесовский A/B-тест',
 'Байесовский A/B-тест',
 'Байесовский A/B-тест',
 'Байесовский A/B-тест',
 'Байесовский A/B-тест',
 'Байесовский A/B-тест',
 'Байесовский A/B-тест',
 'Байесовский A/B-тест',
 'Байесовский A/B-тест',
 'Сравнение байесовского и частотного A/B-тестирования',
 'Сравнение байесовского и частотного A/B-тестирования']
TC = [481, 1588, 22, 591, 668, 716, 768, 593, 517, 534, 512, 454, 807, 534, 382, 684, 667, 880, 661]
FRAGMENTS = [0, 1, 0, 1, 0, 1, 0, 1, 1, 0, 0, 0, 0, 0, 1, 0, 1, 1, 0]
FIGS = [0] * 19
CARDS = {0: ['gen000'],
 1: ['b10c-intro', 'vis26-13-two-questions'],
 2: ['Hr6eDSs3qLdI'],
 3: ['C95Wjq5hq-v5', 'vis26-13-bayes'],
 4: ['vis26-13-case'],
 5: ['m5Z0QuMaq6Tv', 'vis26-13-pymc'],
 6: ['vis26-13-pymc-results'],
 7: ['UdoGVeIiqTCy', 'vis26-13-decision'],
 8: ['3b1HGJo8sUrg', 'vis26-13-conv'],
 9: ['vis26-13-priors'],
 10: ['vis26-13-aa-real'],
 11: ['vis26-13-exact-pvalue'],
 12: ['vis26-13-peeking'],
 13: ['vis26-13-loss'],
 14: ['OyRWZ8KUskGw', 'vis26-13-revenue-model'],
 15: ['vis26-13-revenue'],
 16: ['r9WE-DCHsZyO', 'vis26-13-abc'],
 17: ['KWbIeyEDKbE0', 'vis26-13-compare'],
 18: ['vis26-13-conclusion']}
COVER_SLIDES = [1, 2, 3, 5, 7, 8, 14, 16, 17, 18]
# Chrome-замер 13 (1280×900, site_out/vis26-13-shots/tester-browser-facts.json): 9 не-title слайдов с fill < 0,5;
# минимум 0.36 на слайде 14; авто-ужатие 1 title-слайда (1). Пилотные реестры 02/16 НЕ расширяются.
FILL_DEBT_13 = frozenset({3, 7, 8, 9, 10, 11, 13, 14, 16})
FILL_MIN_13 = 0.36
FILL_MIN_SLIDES_13 = frozenset({14})
SHRUNK_OK_13 = {1: '28px'}
SHRUNK_TITLE_13 = {1: '44px'}
SPEC_SHA = {'vis26-13-two-questions': 'b1c05793c9fcd6f34255603e2b75395541b09cce90153d7e7c94d5042f24e9a1',
 'vis26-13-bayes': '9e7f905d8aaae22e6a671385dd9e6de08d1646922fcbcd85db0d4a4f5b5855fe',
 'vis26-13-case': 'ece420412809a3d83f2b98f4240161b577aaad46711da07bc33a817244c293f5',
 'vis26-13-pymc': 'abc73a8ca6b835e88e09d16aaa74a8196fa4efb79eee5bfbe26c7fa21e1c9ee3',
 'vis26-13-pymc-results': 'f20aba1b8f2be4bf62ddbb19f7d18b3cc7f9fb305de1f80110ca03559a1b4e6c',
 'vis26-13-decision': '13577c24164cc1c4e7dbc7f51e87a8729adc87de8287f07e8e85592f97ff793b',
 'vis26-13-conv': 'bfe4673184bbf02ede1946e73bd7ef6538c110081580d06fd7865613637b07b6',
 'vis26-13-priors': '5ff841ad577f733787223d179b4c3ce407d7a8552bfdacc1261414f4ab56fb7d',
 'vis26-13-aa-real': '4db86a56c8fd2936ef8bf0eb3f8801e6f4311653638a200b038e3fa8730010aa',
 'vis26-13-exact-pvalue': '6c6d2c0d5eed3f0c016a4237d608642f0c77c8379f1a85164521661c5bc5b859',
 'vis26-13-peeking': 'ee7c282d4c2a230b6d8223abf25a589e50f98c5a94ae3a8de9f4173f066129bf',
 'vis26-13-loss': '69f9913d16cc53b570b1fffddcb6458b70e899889a88a1e49ec193bb3a9a7b38',
 'vis26-13-revenue-model': '222067ea88f9101eaf2feb7817cfcefe3fa975749fe1181775f738c2905f93ae',
 'vis26-13-revenue': '7e1a5bcd2d49be87fd946eca3be01f55ea612d12592df5616ccb97286ba24622',
 'vis26-13-abc': 'd6c8ccbc3d419b604064cbbd088961db1b233a90c40b7238363320213b15dba5',
 'vis26-13-compare': '4fca8b30017f46e0a67befd7d32aeb618253a652d5934b48f63138e9312aee46',
 'vis26-13-conclusion': '24c7f3b454796b85bde22d625fd7eb42a19b477ac17d9c62a8b61a7a105d0715'}
NEW_MD_TC = {'vis26-13-two-questions': 692,
 'vis26-13-bayes': 570,
 'vis26-13-case': 668,
 'vis26-13-pymc': 687,
 'vis26-13-pymc-results': 768,
 'vis26-13-decision': 573,
 'vis26-13-conv': 488,
 'vis26-13-priors': 534,
 'vis26-13-aa-real': 512,
 'vis26-13-exact-pvalue': 454,
 'vis26-13-peeking': 807,
 'vis26-13-loss': 534,
 'vis26-13-revenue-model': 356,
 'vis26-13-revenue': 684,
 'vis26-13-abc': 636,
 'vis26-13-compare': 828,
 'vis26-13-conclusion': 661}
NEW_TC = NEW_MD_TC
OLD_SHA13 = 'd3811c13dd0673dadd25a6eba6a5d973b0b01c5f65d35ed7c9bd90ee29a21802'
OLD_CACHE13 = '842d9c7eb3bca1123a86dd81c33c6bd8f01633c7da5a4c5858e3709091ca2077'
NEW_SHA13 = 'eb8c08e79355da9972fb93181afd7090d8f2b1569a9d8f663d3f5f92bb69b30c'
NEW_CACHE13 = '4fa6cd639864dacc2de4eb7e94f3a7ec6f034dbf6dfa69f45820a17a2ba5e29f'
TOOL_SHA = '732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458'
EXCLUDED_TOKENS = {'0', '1', '2', '5'}
TOKEN_RX = re.compile(r'(?<![\w.,])[−+-]?\d+(?:[ \u00a0]\d{3})*(?:[.,]\d+)?%?')
BASE_READING = 22
BASE_TOC = 23
BASE_BLOCKS = 12
READ_DIGEST_13 = '1e592f7348fc96a1483f82ed88c49f6bcd5ebff9ddcf07c6adcc4dd62fb8e10b'
REPORT_SHA = '2e74d42657238f8b9ccac02fd93370f7ef4564370ca83b363f948d66cbd6e9f7'
PREVIEW_SHA = 'c1191e8bb83960e192fd40ff61d58c1391b1f973494b89bfeec9b8fc560d4a51'
REPORT_FP = 'e65132cd7c1277b73207080f0adebe4aaa624534897d397e02cb6851e3b7dc6e'
BASELINE_SHA = 'b4bd6b8c638b79b4baf894ef0d85021537e1bd4997c899a3f71461a76460f07f'
SERVICE_IDS = ('gen001', 'l13-sources')
HEAVY_IDS = ('ee2jHH8MKbfc',)
HEADER_IDS = {'b10c-intro', 'Hr6eDSs3qLdI', 'C95Wjq5hq-v5', 'm5Z0QuMaq6Tv', 'UdoGVeIiqTCy', '3b1HGJo8sUrg', 'OyRWZ8KUskGw', 'r9WE-DCHsZyO', 'KWbIeyEDKbE0'}
TITLE_NEW_SLIDES = {4: 'vis26-13-case',
 6: 'vis26-13-pymc-results',
 9: 'vis26-13-priors',
 10: 'vis26-13-aa-real',
 11: 'vis26-13-exact-pvalue',
 12: 'vis26-13-peeking',
 13: 'vis26-13-loss',
 15: 'vis26-13-revenue',
 18: 'vis26-13-conclusion'}
CODE_IDS = ()   # у code-ячеек 13 нет id: колода не содержит ни одной code-ячейки (проверка по типу)


def _src(c):
    s = c.get('source', '')
    return ''.join(s) if isinstance(s, list) else (s or '')


def _cell_id(c):
    return (c.get('metadata') or {}).get('id') or c.get('id')


def _by_id(cells, cid):
    return next((c for c in cells if _cell_id(c) == cid), None)


def _nb():
    return json.loads(NB13.read_text(encoding='utf-8'))


def _git_bytes(rev, rel):
    r = subprocess.run(['git', 'show', f'{rev}:{rel}'], cwd=ROOT, capture_output=True)
    return r.stdout if r.returncode == 0 else None


def _base_nb():
    raw = _git_bytes(PKG_BASE, NB13.relative_to(ROOT).as_posix())
    assert raw, 'нет снимка ноутбука 13 на PKG_BASE'
    return json.loads(raw.decode('utf-8'))


def _mod(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


def _m26():
    if str(TESTS) not in sys.path:
        sys.path.insert(0, str(TESTS))
    return _mod('vis26_master_for_13', TESTS / 'test_VIS26.py')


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
    return (s or '').replace('−', '-').replace('\u00a0', ' ').replace(' ', '').replace('_', '').replace(',', '') \
        .replace('%', '').replace('+', '')


def _base_cells(nb):
    new = set(NEW_MD)
    return [c for c in nb['cells'] if _cell_id(c) not in new]


def _base_text(i, nb=None):
    nb = nb or _nb()
    c = _base_cells(nb)[i]
    txt = _src(c) + '\n' + (_out_text(c) if c.get('cell_type') == 'code' else '')
    return _num_norm(txt)


def _spec_md():
    spec = SPEC.read_text(encoding='utf-8')
    sec = spec.split('### 4.2 Тексты', 1)[1].split('### 4.3', 1)[0]
    pat = re.compile(r"^`(vis26-13-[a-z0-9-]+)` \((?:fragment|slide); after `([^`]+)`\):\n```markdown\n(.*?)\n```",
                     re.M | re.S)
    return {mm.group(1): (mm.group(3), mm.group(2)) for mm in pat.finditer(sec)}


def _build_data(nb):
    build = _mod('env_build_vis26_13_src', ROOT / 'env' / 'build.py')
    return build.build_lesson_data(nb, type('L', (), {'id': 'x', 'slug': 'x'})())


def _build_data_full(nb, tmp_path):
    """In-memory модель сборки l13 с фигурами и interact из манифеста (как `_build_lesson`): layout/фигуры/hero те же,
    что в собранном сайте. Используется в детекторах VIS-193.13: на неизменённом ноутбуке `_vis193_13_problems` == []."""
    build = _mod('env_build_vis26_13_src2', ROOT / 'env' / 'build.py')
    lesson = SimpleNamespace(id='x', slug='l13', number='13', notebook=NB13)
    env_dst = tmp_path / 'figs'
    figs = build._load_figures(lesson, nb, env_dst)
    inter = build._load_interact(lesson, env_dst)
    data = build.build_lesson_data(copy.deepcopy(nb), lesson, figures=figs, interact=inter)
    for c in data['cells']:
        cid = c.get('id')
        if cid in figs:
            recs = figs[cid]
            recs = recs if isinstance(recs, list) else [recs]
            c['figure_aspects'] = [r.pop('aspect', None) for r in recs]
            c['figure_min_fonts'] = [r.pop('min_font', None) for r in recs]
            c['figures'] = figs[cid]
        if cid in inter and c.get('type') == 'code':
            c['interact'] = inter[cid][0]
    return data


def _viz_fp(viz):
    return viz.fingerprint_of(viz.load_manifests())


def _strip_t(o):
    if isinstance(o, dict):
        return {k: _strip_t(v) for k, v in o.items() if k not in ('t_first', 't_frames')}
    if isinstance(o, list):
        return [_strip_t(v) for v in o]
    return o


def _man_files_13(m):
    out = []
    for f in m['figures']:
        out += [f['light'], f['dark']]
    for e in m['interact']:
        for fr in e['frames']:
            if fr.get('plotly'):
                out.append(fr['plotly'])
        if (e.get('ref') or {}).get('plotly'):
            out.append(e['ref']['plotly'])
    return out


# ---------------------------------------------------------------- VIS-193.13: покрытие 13

def _vis193_13_problems(datas, manifest, m26):
    """Пакетная проверка колоды 13: мастер `_vis26_problems` + состав §3 + запрет служебных/особых заголовков и
    посторонних фигур/code в колоде."""
    d = datas['l13']
    problems = list(m26._vis26_problems(datas, manifest))
    if len(m26._blocks(d)) != 12:
        problems.append(f'TOC 13: блоков {len(m26._blocks(d))} != 12')
    if len(m26._required(d, 'l13')) != 10:
        problems.append(f'требуемых блоков 13: {len(m26._required(d, "l13"))} != 10')
    slides = (d.get('deck') or {}).get('slides') or []
    if len(slides) != 19:
        problems.append(f'слайдов 13: {len(slides)} != 19')
    if [s['title'] for s in slides] != TITLES:
        problems.append('титулы слайдов != §3')
    if [s['layout'] for s in slides] != LAYOUTS:
        problems.append('layouts слайдов != §3')
    if [s['section'] for s in slides] != SECTIONS:
        problems.append('sections слайдов != §3')
    if len({s['section'] for s in slides}) != 5:
        problems.append('уникальных секций != 5')
    if any(s.get('layout_error') for s in slides):
        problems.append('есть layout_error')
    by_i = {c['i']: c for c in d['cells']}
    deck_ids = {by_i[i].get('id') for s in slides for i in (s.get('cells') or []) if i in by_i}
    for cid in SERVICE_IDS:
        if cid in deck_ids:
            problems.append(f'служебная {cid} не должна входить в колоду 13')
    for cid in HEAVY_IDS:
        if cid in deck_ids:
            problems.append(f'особый заголовок {cid} не должен входить в колоду 13')
    fig_ids = sorted(by_i[i].get('id') or f'#{i}' for s in slides for i in (s.get('cells') or [])
                     if (by_i.get(i, {}).get('figures') or by_i.get(i, {}).get('interact')))
    if fig_ids != []:
        problems.append(f'фигурные/interact-ячейки в колоде 13 != []: {fig_ids}')
    code_ids = sorted(str(by_i[i].get('id')) for s in slides for i in (s.get('cells') or [])
                      if by_i.get(i, {}).get('type') == 'code')
    if code_ids != []:
        problems.append(f'code-ячейки в колоде 13 != []: {code_ids}')
    for n, want in CARDS.items():
        if n >= len(slides):
            continue
        got = [by_i[i].get('id') for i in slides[n]['cells'] if i in by_i]
        if got != want:
            problems.append(f'слайд {n}: cells {got} != {want}')
    cov = m26._covered_map(d, 'l13')
    if [cov[t] for _, t in m26._required(d, 'l13')] != COVER_SLIDES:
        problems.append(f'покрытие 13 не совпадает с §2: {[cov[t] for _, t in m26._required(d, "l13")]}')
    if len(slides) == 19:
        if slides[0]['title'] != '13. Байесовские A/B тесты':
            problems.append('титул 0 != H1')
        for n, cid in TITLE_NEW_SLIDES.items():
            want_i = next((c['i'] for c in d['cells'] if c.get('id') == cid), -1)
            if slides[n]['cells'] != [want_i]:
                problems.append(f'слайд {n} не ровно {cid}')
            if slides[n]['title'] != LEADS[cid]:
                problems.append(f'слайд {n}: title != bold-лид {cid}')
            if slides[n]['layout'] != 'text':
                problems.append(f'слайд {n}: layout != text')
    return problems


def test_vis193_13_coverage_and_deck(built_site, tmp_path):
    """VIS-193.13: 13 — не ядро, колода marked/draft=false, 19 слайдов §3 (2 title + 17 text + 0 columns + 0 hero),
    5 секций, титул 0 == H1; TOC 23 пункта (12 блоков H2/H3 = 10 требуемых + 2 служ.: i=1, 96;
    H1 1 + H2 6 + H3 6 + H4 10), покрытие 10/10; служебные и особые заголовки не в колоде; фигур/code в колоде нет;
    `_vis26_problems` и `_vis193_13_problems` пусты. Детекторы (in-memory пересборка с фигурами/кадрами манифеста —
    на неизменённом ноутбуке `_vis193_13_problems` == []): пропажа слайдов, переименование title/секции,
    ATX в видимой md (TOC 13 блоков), метка служебной gen001 / особой ee2jHH8MKbfc (20 слайдов), снятие метки,
    перестановка vis26-13-conclusion — красные."""
    m26 = _m26()
    _, manifest, datas = m26._env(built_site)
    d = datas['l13']
    assert d['deck']['split'] == 'marked' and d['deck']['draft'] is False
    slides = d['deck']['slides']
    assert len(slides) == 19
    assert [s['n'] for s in slides] == list(range(19))
    assert [s['title'] for s in slides] == TITLES
    assert [s['layout'] for s in slides] == LAYOUTS
    assert [s['section'] for s in slides] == SECTIONS
    assert Counter(s['layout'] for s in slides) == {'title': 2, 'text': 17}
    assert len({s['section'] for s in slides}) == 5
    assert slides[0]['title'] == '13. Байесовские A/B тесты'
    assert not any(s.get('layout_error') for s in slides)
    blocks = m26._blocks(d)
    assert len(blocks) == 12
    env40 = _mod('env40_for_vis26_13', TESTS / 'test_ENV40.py')
    toc = env40.toc_entries(d, False)
    assert len(toc) == 23 and Counter(e['level'] for e in toc) == {1: 1, 2: 6, 3: 6, 4: 10}, \
        (len(toc), dict(Counter(e['level'] for e in toc)))
    req = m26._required(d, 'l13')
    assert len(req) == 10
    service = sorted(b['text'] for b in blocks if m26._is_service(b['text'], 'l13'))
    assert service == sorted(['Библиотеки', 'Источники'])
    bi = {b['i']: b['text'] for b in blocks}
    # индексы — живые (после вставок 17 slides-only ячеек)
    assert bi[1] == 'Библиотеки'
    assert bi[3] == 'Байесовский и частотный подходы'
    assert bi[5] == 'Байесовская статистика'
    assert bi[6] == 'Теоретическая справка'
    assert bi[18] == 'Байесовская статистика в PyMC'
    assert bi[36] == 'Байесовский A/B-тест'
    assert bi[40] == 'Байесовский A/B на конверсиях'
    assert bi[69] == 'Байесовский A/B на выручке'
    assert bi[85] == 'Байесовский A/B/C на конверсиях'
    assert bi[92] == 'Сравнение байесовского и частотного A/B-тестирования'
    assert bi[94] == 'Заключение'
    assert bi[96] == 'Источники'
    cov = m26._covered_map(d, 'l13')
    assert [cov[t] for _, t in req] == COVER_SLIDES
    assert all(v is not None for v in cov.values())
    assert m26._vis26_problems(datas, manifest) == []
    assert _vis193_13_problems(datas, manifest, m26) == []
    for n, name in enumerate(SECTIONS):
        assert slides[n]['section'] == name, n
    by_i = {c['i']: c for c in d['cells']}
    assert [by_i[i].get('id') for i in slides[0]['cells']] == ['gen000']
    assert [by_i[i].get('id') for i in slides[2]['cells']] == ['Hr6eDSs3qLdI']
    deck_ids = {by_i[i].get('id') for s in slides for i in s['cells']}
    for cid in SERVICE_IDS:
        assert cid not in deck_ids, cid
    for cid in HEAVY_IDS:
        assert cid not in deck_ids, cid
    for cid in HEADER_IDS:
        assert cid in deck_ids, cid
    for n, cid in TITLE_NEW_SLIDES.items():
        assert slides[n]['cells'] == [next(c['i'] for c in d['cells'] if c.get('id') == cid)], (n, cid)
        assert slides[n]['figures'] == 0 and slides[n]['layout'] == 'text', n
    for s in slides:
        assert s['figures'] == 0, s['n']
    # --- детекторы (in-memory пересборка с фигурами/кадрами; базовый прогон обязан быть зелёным)
    base_full = _build_data_full(_nb(), tmp_path)
    mut0 = copy.deepcopy(datas)
    mut0['l13'] = base_full
    assert _vis193_13_problems(mut0, manifest, m26) == [], \
        'in-memory модель с фигурами/кадрами не совпадает с собранной колодой 13 — детекторы ниже были бы вакуумными'
    assert [s['layout'] for s in base_full['deck']['slides']] == LAYOUTS
    for n in (3, 5, 8, 14, 18):
        mut = copy.deepcopy(datas)
        mut['l13']['deck']['slides'].pop(n)
        assert m26._vis26_problems(mut, manifest), f'пропажа слайда {n} 13 не поймана мастером'
        assert _vis193_13_problems(mut, manifest, m26), f'пропажа слайда {n} 13 не поймана пакетной проверкой'
    # слайд 2 (H2 «Байесовская статистика») — solo title; после его пропажи section слайда 3 в данных сборки
    # сохраняется, поэтому мастер блок ещё видит (section слайда 3) — ловит только пакетная проверка (состав §3)
    for n in (2, 4, 6, 10, 13, 16):
        mut = copy.deepcopy(datas)
        mut['l13']['deck']['slides'].pop(n)
        assert _vis193_13_problems(mut, manifest, m26), f'пропажа слайда {n} 13 не поймана пакетной проверкой'
    mut = copy.deepcopy(datas)
    mut['l13']['deck']['slides'][2]['title'] = 'чужой титул'
    assert _vis193_13_problems(mut, manifest, m26), 'переименование title не поймано'
    mut = copy.deepcopy(datas)
    mut['l13']['deck']['slides'][2]['section'] = 'чужая секция'
    assert _vis193_13_problems(mut, manifest, m26), 'переименование section не поймано'
    # ATX в видимой markdown-ячейке вне колоды → TOC 13 блоков (only-ячейки чтению не видны)
    nbm = copy.deepcopy(_nb())
    c = next(x for x in nbm['cells'] if x.get('cell_type') == 'markdown'
             and not (x.get('metadata') or {}).get('slideshow')
             and not ''.join(x.get('source', [])).lstrip().startswith('#'))
    c['source'] = ['### Лишний блок\n', '\n'] + list(c['source'])
    data_m = _build_data_full(nbm, tmp_path)
    assert len(m26._blocks(data_m)) == 13, 'новый ATX не увеличил TOC 13 до 13 блоков'
    mut = copy.deepcopy(datas)
    mut['l13'] = data_m
    assert 'TOC 13: блоков 13 != 12' in _vis193_13_problems(mut, manifest, m26), \
        'новый H3 (TOC 13 блоков) у DONE 13 не пойман'
    # пометить служебную gen001 / особую ee2jHH8MKbfc → в колоде лишний слайд → красный
    for cid in ('gen001', 'ee2jHH8MKbfc'):
        nbm = copy.deepcopy(_nb())
        cc = _by_id(nbm['cells'], cid)
        cc.setdefault('metadata', {})['slideshow'] = {'slide_type': 'slide'}
        data_m = _build_data_full(nbm, tmp_path)
        assert len(data_m['deck']['slides']) == 20, (cid, len(data_m['deck']['slides']))
        mut = copy.deepcopy(datas)
        mut['l13'] = data_m
        assert _vis193_13_problems(mut, manifest, m26), f'метка {cid} 13 не поймана'
    # снять slide с b10c-intro / r9WE-DCHsZyO → композиция красная (титул-фолбэк покрытие сохраняет)
    for cid in ('b10c-intro', 'r9WE-DCHsZyO'):
        nbm = copy.deepcopy(_nb())
        _by_id(nbm['cells'], cid)['metadata'].pop('slideshow', None)
        data_m = _build_data_full(nbm, tmp_path)
        assert len(data_m['deck']['slides']) == 18, (cid, len(data_m['deck']['slides']))
        mut = copy.deepcopy(datas)
        mut['l13'] = data_m
        assert _vis193_13_problems(mut, manifest, m26), f'снятие slide с {cid} не поймано'
    # переставить новый md-слайд 18 (vis26-13-conclusion) в другую позицию → красный
    nbm = copy.deepcopy(_nb())
    cs = nbm['cells']
    i = next(k for k, c in enumerate(cs) if _cell_id(c) == 'vis26-13-conclusion')
    cell = cs.pop(i)
    j = next(k for k, c in enumerate(cs) if _cell_id(c) == 'gen079')
    cs.insert(j, cell)
    data_m = _build_data_full(nbm, tmp_path)
    mut = copy.deepcopy(datas)
    mut['l13'] = data_m
    assert _vis193_13_problems(mut, manifest, m26), 'перестановка vis26-13-conclusion не поймана'


# ---------------------------------------------------------------- VIS-194.13: тексты, численность, фигуры

def _vis194_13_problems(nb, build):
    problems = []
    cells = nb['cells']
    if len(cells) != 97:
        problems.append(f'ячеек {len(cells)} != 97')
    ids = [_cell_id(c) for c in cells if _cell_id(c)]
    if len(ids) != 97 or len(set(ids)) != 97:
        problems.append(f'id {len(ids)}/{len(set(ids))} != 97 уникальных')
    base = _base_cells(nb)
    if len(base) != 80:
        problems.append(f'базовых ячеек {len(base)} != 80')
    marked = [c for c in cells if (c.get('metadata') or {}).get('slideshow')]
    if len(marked) != 27:
        problems.append(f'меток {len(marked)} != 27')
    kinds = Counter((c.get('metadata') or {})['slideshow'].get('slide_type') for c in marked)
    if dict(kinds) != {'slide': 19, 'fragment': 8}:
        problems.append(f'метки {dict(kinds)} != 19 slide + 8 fragment')
    new_cells = [c for c in cells if _cell_id(c) in NEW_MD]
    if len(new_cells) != 17:
        problems.append(f'новых md-ячеек {len(new_cells)} != 17')
    marked_base = [c for c in marked if _cell_id(c) not in NEW_MD]
    if len(marked_base) != 10:
        problems.append(f'помеченных существующих {len(marked_base)} != 10')
    if sum(1 for c in new_cells if (c.get('metadata') or {}).get('slideshow', {}).get('only') is True) != 17:
        problems.append('не у всех новых md-ячеек slideshow.only == True')
    for cid, kind in OLD_MARKS.items():
        c = _by_id(cells, cid)
        if c is None or (c.get('metadata') or {}).get('slideshow') != {'slide_type': kind}:
            problems.append(f'{cid}: метка существующей ячейки != {kind}')
    spec_md = _spec_md()
    if set(spec_md) != set(NEW_MD):
        problems.append(f'эталон §4 распознан не полностью: {sorted(spec_md)}')
    for cid in NEW_MD:
        text, after = spec_md.get(cid, (None, None))
        c = _by_id(cells, cid)
        if c is None:
            problems.append(f'нет новой md-ячейки {cid}')
            continue
        if _src(c) != text:
            problems.append(f'{cid}: source != эталону §4 дословно')
        if hashlib.sha256(_src(c).encode('utf-8')).hexdigest() != SPEC_SHA[cid]:
            problems.append(f'{cid}: sha256 source != §4')
        meta = c.get('metadata') or {}
        if meta.get('id') != cid or meta.get('slideshow') != {'slide_type': NEW_KINDS[cid], 'only': True}:
            problems.append(f'{cid}: metadata != id/slideshow {NEW_KINDS[cid]}')
        if set(c) != {'cell_type', 'metadata', 'source'} or c.get('cell_type') != 'markdown':
            problems.append(f'{cid}: состав ячейки не markdown {{cell_type, metadata, source}}')
        if 'id' in c:
            problems.append(f'{cid}: top-level id у новой ячейки')
        lines = (text or '').split('\n')
        if NEW_KINDS[cid] == 'slide':
            if not lines or lines[0] != f'**{LEADS[cid]}**':
                problems.append(f'{cid}: первая строка не bold-лид **{LEADS[cid]}**')
            if len(lines) < 3 or lines[1] != '':
                problems.append(f'{cid}: после лида не пустая строка')
            if any(not ln.startswith('- ') for ln in lines[2:] if ln.strip()):
                problems.append(f'{cid}: не все строки после лида — пункты списка')
            bullets = sum(1 for ln in lines if ln.startswith('- '))
        else:
            if any(not ln.startswith('- ') for ln in lines if ln.strip()):
                problems.append(f'{cid}: фрагмент не целиком из пунктов списка')
            bullets = sum(1 for ln in lines if ln.startswith('- '))
        if re.search(r'^\s{0,3}#{1,6}\s', text or '', re.M):
            problems.append(f'{cid}: ATX-заголовок в новой md-ячейке')
        if not (3 <= bullets <= 5):
            problems.append(f'{cid}: пунктов {bullets} вне 3–5')
        if build._text_chars(text) != NEW_TC[cid]:
            problems.append(f'{cid}: text_chars != {NEW_TC[cid]}')
        pos = cells.index(c)
        prev = _cell_id(cells[pos - 1]) if pos > 0 else None
        if prev != AFTER[cid] or after != AFTER[cid]:
            problems.append(f'{cid}: стоит не сразу после {AFTER[cid]} (после {prev})')
    all_text = '\n'.join(_src(_by_id(cells, cid) or {}) for cid in NEW_MD)
    toks = set(TOKEN_RX.findall(all_text))
    if len(NUM_SOURCES) != 75:
        problems.append(f'NUM_SOURCES: токенов {len(NUM_SOURCES)} != 75')
    for tok, idx in NUM_SOURCES.items():
        if _num_norm(tok) not in _base_text(idx, nb):
            problems.append(f'число {tok!r} не подтверждено источником c{idx}')
        if tok not in toks:
            problems.append(f'токен {tok!r} из NUM_SOURCES не встречается в тезисах')
    extra = sorted(toks - set(NUM_SOURCES) - EXCLUDED_TOKENS)
    if extra:
        problems.append(f'числовые токены без источника: {extra}')
    return problems


def _manifest_13_problems(cur, old):
    """Манифест l13 после перевыгонки: только sha/cache + тайминги interact; содержимое (figures, имена, sha,
    plotly-кадры, tool/requirements/docker) == PKG_BASE; переименований нет."""
    problems = []
    if len(cur['figures']) != 17 or len(cur['interact']) != 1:
        problems.append(f'l13: figures/interact {len(cur.get("figures", []))}/{len(cur.get("interact", []))} != 17/1')
        return problems
    if cur['tool_sha256'] != old['tool_sha256'] or cur['tool_sha256'] != TOOL_SHA:
        problems.append('l13: tool_sha256 изменился')
    for k in ('requirements_sha256', 'docker_image_id'):
        if cur[k] != old[k]:
            problems.append(f'l13: {k} изменился')
    if cur['figures'] != old['figures']:
        problems.append('l13: figures изменились (переименований/новых фигур быть не должно)')
    if _strip_t(cur['interact']) != _strip_t(old['interact']):
        problems.append('l13: interact изменились сверх таймингов')
    if sorted(_man_files_13(cur)) != sorted(_man_files_13(old)):
        problems.append('l13: набор имён файлов изменился')
    return problems


def test_194_13_texts_composition_figures(built_site):
    """VIS-194.13: 19 слайдов §3 (title/layout/tc/frag/cells/figs/section; hero == []); 97 ячеек, 97 id, 27 меток
    (19 slide + 8 fragment; 10 существующих + 17 новых md), 80 + 17; 17 тезисов == §4 (sha/tc/bold-лид у slide,
    пункты 3–5, без ATX, якорь after); NUM_SOURCES 75 токенов подтверждены source+outputs базовых ячеек, лишних нет;
    новых фигур нет (манифест l13: 17 figures / 1 interact, содержимое == PKG_BASE, переименований нет); static-файлы +
    plotly-кадры + numbers.md + report + baseline + preview байт-в-байт PKG_BASE. Детекторы: подмена числа/тезиса,
    удаление пункта, 6 пунктов, ATX, лишняя/снятая метка, сдвинутый якорь, чужая sha — красные."""
    m26 = _m26()
    viz = _mod('viz_vis26_13_194', TESTS / 'test_VIZ_figures.py')
    _, _manifest, datas = m26._env(built_site)
    d = datas['l13']
    slides = d['deck']['slides']
    by_i = {c['i']: c for c in d['cells']}
    assert len(slides) == 19
    assert [s['text_chars'] for s in slides] == TC
    assert [s['fragments'] for s in slides] == FRAGMENTS
    assert [s['figures'] for s in slides] == FIGS
    assert [s['title'] for s in slides] == TITLES
    assert [s['layout'] for s in slides] == LAYOUTS
    assert [s['section'] for s in slides] == SECTIONS
    assert len(d['cells']) == 97
    for n, ids_ in CARDS.items():
        got = [by_i[i].get('id') for i in slides[n]['cells']]
        assert got == ids_, (n, got)
    heroes = [(s['n'], next(by_i[i]['id'] for i in s['cells'] if by_i[i].get('figures')))
              for s in slides if s['layout'] == 'hero']
    assert heroes == []
    build = _mod('env_build_vis26_13_194', ROOT / 'env' / 'build.py')
    for s in slides:
        md = [by_i[i].get('source') or '' for i in s['cells'] if by_i[i].get('type') == 'markdown']
        assert sum(build._text_chars(x) for x in md) == s['text_chars'], s['n']
    nb = _nb()
    got = _vis194_13_problems(nb, build)
    assert got == [], got[:12]
    man = json.loads((FIG / 'l13' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l13/manifest.json').decode('utf-8'))
    assert _manifest_13_problems(man, base_man) == [], _manifest_13_problems(man, base_man)[:5]
    assert sorted(f['cell'] for f in man['figures']) == sorted(f['cell'] for f in base_man['figures'])
    for f in man['figures']:
        assert f['cell'] not in NEW_MD
        for side_key in ('light', 'dark'):
            rel = f'figures/l13/{f[side_key]}'
            cur_b = (ROOT / rel).read_bytes()
            assert hashlib.sha256(cur_b).hexdigest() == f[f'{side_key}_sha256'], rel
            assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    for name in sorted(set(_man_files_13(base_man))):
        rel = f'figures/l13/{name}'
        cur_b = (ROOT / rel).read_bytes()
        assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    assert (ROOT / 'figures/l13/numbers.md').read_bytes() == \
        _git_bytes(PKG_BASE, 'figures/l13/numbers.md'), 'figures/l13/numbers.md: не байт-в-байт PKG_BASE'
    assert hashlib.sha256((ROOT / 'tests/fixtures/viz-figures-baseline.json').read_bytes()).hexdigest() == BASELINE_SHA
    assert hashlib.sha256((ROOT / 'reports' / 'viz-figures.json').read_bytes()).hexdigest() == REPORT_SHA
    assert hashlib.sha256((ROOT / 'figures' / 'viz' / 'preview.html').read_bytes()).hexdigest() == PREVIEW_SHA
    report = json.loads((ROOT / 'reports' / 'viz-figures.json').read_text(encoding='utf-8'))
    assert report['fingerprint'] == REPORT_FP == _viz_fp(viz)
    assert report['totals'] == {'lessons_with_figures': 23, 'static_figures': 212, 'static_svg': 206,
                                'static_png_heavy': 6, 'interact_sets': 35, 'interact_frames_svg': 400,
                                'interact_ref_svg': 25, 'svg_files': 1262}, report['totals']
    assert (report.get('violations') or {}).get('aspect_non_d3') == {'static': 140, 'interact': 375}
    # --- детекторы
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-13-pymc-results')
    c['source'] = [x.replace('0.2276', '0.2277') for x in c['source']]
    assert c['source'] != _by_id(nb['cells'], 'vis26-13-pymc-results')['source']
    assert _vis194_13_problems(mut, build), 'подмена числа тезиса не поймана'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-13-two-questions')
    c['source'] = c['source'][:2] + c['source'][3:]
    assert _vis194_13_problems(mut, build), 'удаление пункта не поймано'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-13-two-questions')
    c['source'] = c['source'][:-1] + ['- шестой пункт\n', c['source'][-1]]
    assert _vis194_13_problems(mut, build), '6 пунктов (>5) не поймано'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-13-priors')
    c['source'] = ['### Зачем\n', '\n'] + list(c['source'])
    assert _vis194_13_problems(mut, build), 'ATX-заголовок в новой md не пойман'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'gen001').setdefault('metadata', {})['slideshow'] = {'slide_type': 'slide'}
    assert _vis194_13_problems(mut, build), 'лишняя метка (gen001) не поймана'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'gen000')['metadata'].pop('slideshow', None)
    assert _vis194_13_problems(mut, build), 'снятая метка (gen000) не поймана'
    mut = copy.deepcopy(nb)
    cs = mut['cells']
    i = next(k for k, c in enumerate(cs) if _cell_id(c) == 'vis26-13-two-questions')
    cs[i], cs[i - 1] = cs[i - 1], cs[i]
    assert _vis194_13_problems(mut, build), 'сдвиг якоря vis26-13-two-questions не пойман'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'vis26-13-priors')['metadata']['id'] = 'vis26-13-p'
    assert _vis194_13_problems(mut, build), 'подмена id не поймана'


# ---------------------------------------------------------------- VIS-194.13 (Chrome): замер 13

@pytest.fixture(scope='module')
def facts26_13(built_site):
    """Chrome-замер 13 (19 слайдов, 1280×900): факты страницы `_PAGE_JS` test_VIS19 (как facts26_12)."""
    v19 = _mod('vis19_for_vis26_13', TESTS / 'test_VIS19.py')
    env26 = pytest.importorskip('test_ENV26')
    if not env26._find_browser():
        pytest.skip('нет headless-браузера')
    env_dir, _manifest, _datas = _m26()._env(built_site)
    facts = {}
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            for n in range(19):
                v19._open_slide(env26, cdp, origin, 'l13', n)
                facts[str(n)] = env26._evaluate(cdp, v19._PAGE_JS)
    out = ROOT / 'site_out' / 'vis26-13-shots'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'tester-browser-facts.json').write_text(json.dumps(facts, ensure_ascii=False), encoding='utf-8')
    return facts


def test_vis194_13_browser_fill_overflow(built_site, facts26_13):
    """VIS-194.13 (Chrome 19 слайдов, 1280×900): порог fill.min_ratio = 0,5 не понижен; fill < 0,5 у не-title —
    ровно FILL_DEBT_13 (по факту замера, минимум FILL_MIN_13); авто-ужатия нет кроме SHRUNK_OK_13 (1);
    переполнений/горизонтального скролла нет (`_page_contract_problems` == []); minNonScript = 20;
    bodyClientWidth = 1824; точки 19, «N / 19», block-label == section; hero нет; пилотные реестры 02/16 не расширены."""
    tokens = json.loads((ROOT / 'design' / 'tokens.json').read_text(encoding='utf-8'))
    assert tokens['slide']['fill']['min_ratio'] == 0.5, 'порог fill.min_ratio понижен'
    v19 = _mod('vis19_for_vis26_13_det', TESTS / 'test_VIS19.py')
    facts = facts26_13
    assert len(facts) == 19, len(facts)
    assert Counter(f['layout'] for f in facts.values()) == {'title': 2, 'text': 17}
    assert v19._page_contract_problems({'l13': facts}, tokens, tokens['slide']['font']['min']) == []
    got_fill = {int(k) for k, f in facts.items()
                if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
    assert got_fill == set(FILL_DEBT_13), sorted(got_fill)
    fills = {int(k): f['fill'] for k, f in facts.items() if f['layout'] != 'title'}
    assert round(min(fills.values()), 3) == FILL_MIN_13, min(fills.values())
    assert {k for k, v in fills.items() if round(v, 3) == FILL_MIN_13} == set(FILL_MIN_SLIDES_13)
    shrunk = {int(k): f['bodyVar'] for k, f in facts.items() if f['bodyVar'] != '32px'}
    assert shrunk == SHRUNK_OK_13, shrunk
    for k in SHRUNK_OK_13:
        assert facts[str(k)]['titleVar'] == SHRUNK_TITLE_13[k], k
    assert {f['bodyVar'] for k, f in facts.items() if int(k) not in SHRUNK_OK_13} == {'32px'}
    assert {f['titleVar'] for k, f in facts.items() if int(k) not in SHRUNK_OK_13} == {'48px'}
    assert min(f['minNonScript'] for f in facts.values()) == 20
    assert {f['bodyClientWidth'] for f in facts.values()} == {1824}
    _env_dir, _manifest, datas = _m26()._env(built_site)
    for n in range(19):
        f = facts[str(n)]
        assert f['dots'] == 19 and f['numText'] == f'{n + 1} / 19', (n, f.get('dots'), f.get('numText'))
        assert f['blockText'] == datas['l13']['deck']['slides'][n]['section'], n
    assert sum(1 for f in facts.values() if f['layout'] == 'hero') == 0
    # пилотные реестры 02/16 не расширены
    assert set(v19.FILL_BASELINE) == {'l02', 'l16'} and set(v19.SHRUNK_OK) == {'l02', 'l16'}
    assert set(v19.FIGURE_TEXT_DEBT) == {'l02', 'l16'}
    # детекторы: рост долга, новое сжатие, переполнение — красные
    mut = copy.deepcopy(facts)
    mut['1']['fill'] = 0.49       # слайд 1 (text) вне FILL_DEBT_13 — рост долга
    grown = {int(k) for k, f in mut.items()
             if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
    assert grown != set(FILL_DEBT_13), 'рост fill-долга вне FILL_DEBT_13 не пойман'
    mut = copy.deepcopy(facts)
    mut['3']['bodyVar'] = '28px'
    assert {int(k): f['bodyVar'] for k, f in mut.items() if f['bodyVar'] != '32px'} != SHRUNK_OK_13, \
        'новое сжатие не поймано'
    mut = copy.deepcopy(facts)
    mut['3']['indicator'] = True
    assert v19._page_contract_problems({'l13': mut}, tokens, tokens['slide']['font']['min']), \
        'переполнение слайда не поймано'


# ---------------------------------------------------------------- VIS-195.13: производство 13

def _vis195_13_problems(nb, ai):
    problems = []
    cells = nb['cells']
    ids = [_cell_id(c) for c in cells if _cell_id(c)]
    if len(cells) != 97 or len(ids) != 97 or len(set(ids)) != 97:
        problems.append(f'ячеек/id {len(cells)}/{len(ids)}/{len(set(ids))} != 97/97/97')
    base = _base_cells(nb)
    if len(base) != 80:
        problems.append(f'базовых ячеек {len(base)} != 80')
    marked = [c for c in cells if (c.get('metadata') or {}).get('slideshow')]
    if len(marked) != 27:
        problems.append(f'меток {len(marked)} != 27')
    if Counter((c.get('metadata') or {})['slideshow'].get('slide_type') for c in marked) != {'slide': 19, 'fragment': 8}:
        problems.append('метки не 19 slide + 8 fragment')
    for cid, kind in OLD_MARKS.items():
        c = _by_id(cells, cid)
        if c is None or (c.get('metadata') or {}).get('slideshow') != {'slide_type': kind}:
            problems.append(f'{cid}: метка != {kind}')
    ins = {cid for _, cid in ai.PINNED_EDITS_VIS26['new']}
    if not set(NEW_MD) <= ins or not ins <= set(ai.INSERTED_CELL_IDS):
        problems.append('новые id VIS-26 (13) не в INSERTED_CELL_IDS')
    if ai.VIS26_KEYS != ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17']:
        problems.append(f'VIS26_KEYS {ai.VIS26_KEYS} != [01, 16, 03, 04, 05, 06, 07, 09, 10, 12, 13, 14, 15]')
    if len(ai.PINNED_EDITS_VIS26['marks']) != 191 or len(ai.PINNED_EDITS_VIS26['new']) != 303 \
            or ai.PINNED_EDITS_VIS26['cells'] != {}:
        problems.append('слой VIS-26 не 0 cells / 191 marks / 303 new')
    if {k for k, _ in ai.PINNED_EDITS_VIS26['marks']} != {'01', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'}:
        problems.append('marks VIS-26 должны быть у 01, 03, 04, 05, 06, 07, 09, 10, 12 и 13')
    if {k for k, _ in ai.PINNED_EDITS_VIS26['new']} != {'01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'}:
        problems.append('new VIS-26 должны быть у 01, 16, 03, 04, 05, 06, 07, 09, 10, 12 и 13')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['marks'].items() if k == '13') != 10:
        problems.append('меток 13 в слое != 10')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['new'].items() if k == '13') != 17:
        problems.append('новых 13 в слое != 17')
    marks_by = Counter(k for k, _ in ai.PINNED_EDITS_VIS26['marks'])
    if dict(marks_by) != {'01': 24, '03': 21, '04': 13, '05': 19, '06': 18, '07': 14, '08': 9, '09': 9, '10': 11, '11': 5, '12': 8, '13': 10, '14': 11, '15': 8, '17': 11}:
        problems.append(f'слой VIS-26: marks по занятиям {dict(marks_by)} != 24+21+13+19+18+14+9+11+8+10')
    new_by = Counter(k for k, _ in ai.PINNED_EDITS_VIS26['new'])
    if dict(new_by) != {'01': 28, '16': 2, '03': 25, '04': 22, '05': 21, '06': 25, '07': 19, '08': 30, '09': 9,
                        '10': 14, '11': 15, '12': 9, '13': 17, '14': 18, '15': 17, '17': 32}:
        problems.append(f'слой VIS-26: new по занятиям {dict(new_by)} != 28/2/25/22/21/25/19/9/14/9/17')
    types_by = Counter(r['cell_type'] for r in ai.PINNED_EDITS_VIS26['new'].values())
    if dict(types_by) != {'markdown': 300, 'code': 3}:
        problems.append(f'слой VIS-26: new по типам {dict(types_by)} != 206 markdown + 3 code')
    if ai._pinned_vis26_layer_errors(ai.resolve_base()) != []:
        problems.append(f'слой VIS-26 красный: {ai._pinned_vis26_layer_errors(ai.resolve_base())[:3]}')
    if ai._pinned_vis26_new_cell_errors('t', '13', nb, ai._pinned_vis26_new_cells('13')) != []:
        problems.append('новые ячейки 13 не проходят _pinned_vis26_new_cell_errors')
    for cid in NEW_MD:
        rec = ai.PINNED_EDITS_VIS26['new'].get(('13', cid))
        c = _by_id(cells, cid)
        if rec is None or c is None:
            problems.append(f'нет записи/ячейки {cid} в слое VIS-26')
            continue
        if hashlib.sha256(_src(c).encode('utf-8')).hexdigest() != rec['sha256']:
            problems.append(f'{cid}: sha source != слою VIS-26')
        if rec['sha256'] != SPEC_SHA[cid]:
            problems.append(f'{cid}: sha слоя != §4')
        if c.get('metadata') != rec['metadata'] or c.get('cell_type') != rec['cell_type']:
            problems.append(f'{cid}: metadata/cell_type != слою VIS-26')
        anc = _by_id(cells, AFTER[cid])
        want_after = (anc.get('id') if anc else None) or AFTER[cid]
        if rec.get('after') != want_after:
            problems.append(f'{cid}: якорь слоя {rec.get("after")!r} != {want_after!r}')
    for rid, kind in OLD_MARKS.items():
        c = _by_id(cells, rid)
        ai_rid = (c.get('id') if c else None) or rid
        rec = ai.PINNED_EDITS_VIS26['marks'].get(('13', ai_rid))
        if rec is None or rec.get('slideshow') != {'slide_type': kind}:
            problems.append(f'{rid}: метка слоя VIS-26 не {kind}')
    return problems


def test_vis195_13_production(built_site):
    """VIS-195.13: 97 ячеек, 97 id, 27 меток (19 slide + 8 fragment; 10 существующих + 17 новых md); слой VIS-26:
    keys ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'], cells {}, marks 175 (…+11 у 14), new 256
    (…+18 md у 14), `_pinned_vis26_layer_errors` == [], `core_files_errors(13)` не применяется; манифест l13:
    17 figures / 1 interact, `_verify_lesson` == [], notebook_sha256 == sha ноутбука (новый), cache_key сходится
    (новый), tool/requirements/docker прежние; static-файлы + plotly-кадры + numbers.md + report + baseline + preview
    байт-в-байт PKG_BASE; ADR 0047 рев. 29, 0034 рев. 22, 0048 + VIS-26 пакет 13; отчёт 212/206/6/35/400/25/1262,
    aspect 140/375; allowlist 509; tests/README обновлён. Детекторы: подмена sha тезиса/манифеста/ревизии — красные."""
    import _facts
    import allowlist_registry as reg
    ai = _mod('ai_vis26_13', TESTS / 'test_AI_core_untouched.py')
    figbuild = _mod('fig_build_vis26_13', FIG / 'build.py')
    viz = _mod('viz_vis26_13', TESTS / 'test_VIZ_figures.py')
    nb = _nb()
    base = _base_nb()
    got = _vis195_13_problems(nb, ai)
    assert got == [], got[:12]
    cur_old = _base_cells(nb)
    assert len(cur_old) == 80 and len(base['cells']) == 80
    for i, (b, h) in enumerate(zip(base['cells'], cur_old)):
        for k in ('cell_type', 'source', 'outputs', 'execution_count', 'id'):
            assert b.get(k) == h.get(k), (i, k)
        assert _cell_id(b) == _cell_id(h), i
        bm = dict(b.get('metadata') or {})
        hm = dict(h.get('metadata') or {})
        sw = hm.pop('slideshow', None)
        assert bm == hm, (i, 'metadata сверх slideshow')
        want = OLD_MARKS.get(_cell_id(b))
        if want is not None:
            assert sw == {'slide_type': want}, (i, _cell_id(b), sw, want)
        else:
            assert sw is None, (i, 'лишняя метка', _cell_id(b))
    assert len(ai.PINNED_EDITS_VIS09C) == 39 and len(ai.PINNED_EDITS_VIS09F['cells']) == 19 \
        and len(ai.PINNED_EDITS_VIS09F['new']) == 2 and len(ai.PINNED_EDITS_VIS08A['cells']) == 46 \
        and len(ai.PINNED_EDITS_VIS08A['deleted']) == 4 and len(ai.PINNED_EDITS_VIS08A['files']) == 18 \
        and len(ai.PINNED_EDITS_VIS20['cells']) == 14 and len(ai.PINNED_EDITS_VIS20['new']) == 9 \
        and len(ai.PINNED_EDITS_VIS22['cells']) == 12 and len(ai.PINNED_EDITS_VIS17) == 1 \
        and ai.PINNED_EDITS_VIS25['cells'] == {} and len(ai.PINNED_EDITS_VIS25['marks']) == 16 \
        and len(ai.PINNED_EDITS_VIS25['new']) == 22 and len(ai.PINNED_EDITS_VIS07) == 8
    assert len(ai.PINNED_EDITS_VIS30['cells']) == 24 and len(ai.PINNED_EDITS_VIS30['marks']) == 24 \
        and len(ai.PINNED_EDITS_VIS30['new']) == 23
    man = json.loads((FIG / 'l13' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l13/manifest.json').decode('utf-8'))
    assert _manifest_13_problems(man, base_man) == [], _manifest_13_problems(man, base_man)[:5]
    assert man['tool_sha256'] == TOOL_SHA and man['tool_sha256'] == _facts.tool_sha()
    nb_sha = hashlib.sha256(NB13.read_bytes()).hexdigest()
    assert nb_sha == NEW_SHA13 and nb_sha != OLD_SHA13 and man['notebook_sha256'] == nb_sha
    assert man['requirements_sha256'] == base_man['requirements_sha256']
    assert man['docker_image_id'] == base_man['docker_image_id']
    key = figbuild._cache_key(man['notebook_sha256'], man['requirements_sha256'], man['tool_sha256'],
                              man['docker_image_id'])
    assert man['cache_key'] == key and man['cache_key'] == NEW_CACHE13 and man['cache_key'] != OLD_CACHE13 \
        == base_man['cache_key']
    assert figbuild._manifest_ok(FIG / 'l13' / 'manifest.json', key)
    assert figbuild._verify_lesson('l13', figbuild._find_lesson('l13'), FIG / 'l13') == []
    diff = sorted(k for k in set(man) | set(base_man) if man.get(k) != base_man.get(k))
    assert {'cache_key', 'notebook_sha256'} <= set(diff) <= {'cache_key', 'notebook_sha256', 'interact'}, diff
    for name in sorted(set(_man_files_13(man))):
        rel = f'figures/l13/{name}'
        cur_b = (ROOT / rel).read_bytes()
        assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    assert (ROOT / 'figures/l13/numbers.md').read_bytes() == \
        _git_bytes(PKG_BASE, 'figures/l13/numbers.md'), 'figures/l13/numbers.md: не байт-в-байт PKG_BASE'
    assert hashlib.sha256((ROOT / 'tests/fixtures/viz-figures-baseline.json').read_bytes()).hexdigest() == BASELINE_SHA
    assert hashlib.sha256((ROOT / 'reports' / 'viz-figures.json').read_bytes()).hexdigest() == REPORT_SHA
    assert hashlib.sha256((ROOT / 'figures' / 'viz' / 'preview.html').read_bytes()).hexdigest() == PREVIEW_SHA
    report = json.loads((ROOT / 'reports' / 'viz-figures.json').read_text(encoding='utf-8'))
    assert report['totals'] == {'lessons_with_figures': 23, 'static_figures': 212, 'static_svg': 206,
                                'static_png_heavy': 6, 'interact_sets': 35, 'interact_frames_svg': 400,
                                'interact_ref_svg': 25, 'svg_files': 1262}, report['totals']
    assert (report.get('violations') or {}).get('aspect_non_d3') == {'static': 140, 'interact': 375}
    assert report['fingerprint'] == REPORT_FP == _viz_fp(viz)
    # ADR
    assert _facts.adr_revision(47) == 34 and _facts.adr_revision(34) == 27
    adr47 = (DEC / '0047-visual-language.md').read_text(encoding='utf-8')
    adr34 = (DEC / '0034-lecture-environment.md').read_text(encoding='utf-8')
    adr48 = (DEC / '0048-slide-rules.md').read_text(encoding='utf-8')
    assert 'ревизия 34' in '\n'.join(adr47.splitlines()[:5])
    assert 'ревизия 27' in '\n'.join(adr34.splitlines()[:5])
    d8 = adr47.split('### D8', 1)[1].split('## Альтернативы', 1)[0]
    for tok in ('VIS-26, пакет 13', '19 слайдов', '97 ячеек', '27 меток', '17 новых md', '492', '135/321/17/19',
                'героев 19', 'VIS-26 marks 191 / new 303'):
        assert tok in d8, f'ADR 0047 D8: нет «{tok}»'
    d31 = adr34.split('### D3.1', 1)[1].split('### D4', 1)[0]
    for tok in ('VIS-26, пакет 13', '19 слайдов', '97 ячеек', '27 меток', '17 новых md', '492', '135/321/17/19',
                '5 секций'):
        assert tok in d31, f'ADR 0034 D3.1: нет «{tok}»'
    for tok in ('VIS-26, пакет 13', 'VIS-193.13', 'VIS-196.13', 'FILL_DEBT_13', '19 слайдов', '97 ячеек',
                'SHRUNK_OK_13', '135/321/17/19', 'slides-only'):
        assert tok in adr48, f'ADR 0048: нет «{tok}»'
    env01 = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    assert reg.registry_problems(env01) == [] and reg.block_problems(env01, 'VIS-26') == []
    assert len(reg.flatten(reg.BLOCKS)) == 509   # VIS-21: +4 rx (блок VIS-21 перед VIS-18)
    readme = (TESTS / 'README.md').read_text(encoding='utf-8')
    assert 'test_VIS26_13.py' in readme and 'VIS-26, пакет 13' in readme
    # --- детекторы
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-13-priors')
    c['source'] = [x.replace('2300', '2301') for x in c['source']]
    assert _vis195_13_problems(mut, ai), 'подмена sha нового тезиса (13) не поймана'
    ai2 = _mod('ai_vis26_13_b', TESTS / 'test_AI_core_untouched.py')
    ai2.PINNED_EDITS_VIS26['new'][('13', 'vis26-13-priors')]['sha256'] = '0' * 64
    assert ai2._pinned_vis26_layer_errors(ai2.resolve_base()), 'подмена sha записи VIS-26 (13) не поймана'
    ai3 = _mod('ai_vis26_13_c', TESTS / 'test_AI_core_untouched.py')
    ai3.INSERTED_CELL_IDS = frozenset(x for x in ai3.INSERTED_CELL_IDS if x != 'vis26-13-priors')
    assert ai3._pinned_vis26_layer_errors(ai3.resolve_base()), 'удаление id 13 из INSERTED_CELL_IDS не поймано'
    bad = copy.deepcopy(man)
    bad['notebook_sha256'] = '0' * 64
    assert bad['cache_key'] != figbuild._cache_key(bad['notebook_sha256'], bad['requirements_sha256'],
                                                   bad['tool_sha256'], bad['docker_image_id']), \
        'подмена notebook_sha256 манифеста l13 не поймана'
    tmp = ROOT / 'site_out' / 'vis26-13-shots' / 'tmp'
    tmp.mkdir(parents=True, exist_ok=True)
    p = tmp / 'manifest-bad.json'
    p.write_text(json.dumps(bad), encoding='utf-8')
    assert not figbuild._manifest_ok(p, bad.get('cache_key') or ''), 'подмена notebook_sha256 манифеста не поймана'
    bad = copy.deepcopy(man)
    bad['cache_key'] = '0' * 64
    assert not figbuild._manifest_ok(FIG / 'l13' / 'manifest.json', bad['cache_key']), 'STALE cache_key не пойман'
    assert _facts.adr_revision_of(adr47.replace('ревизия 34', 'ревизия 29', 1)) == 29
    assert _facts.adr_revision_of(adr34.replace('ревизия 27', 'ревизия 22', 1)) == 22


# ---------------------------------------------------------------- VIS-196.13: границы 13

REBASE_NODES_13 = [
    'tests/test_VIS26_08.py', 'tests/test_VIS26_11.py', 'tests/test_VIS136.py',
    'tests/test_AI_core_untouched.py', 'tests/test_VIS26.py', 'tests/test_VIS26_01.py', 'tests/test_VIS26_16.py',
    'tests/test_VIS26_03.py', 'tests/test_VIS26_04.py', 'tests/test_VIS26_05.py', 'tests/test_VIS26_06.py',
    'tests/test_VIS26_07.py', 'tests/test_VIS26_09.py', 'tests/test_VIS26_10.py', 'tests/test_VIS26_12.py',
    'tests/test_VIS26_13.py', 'tests/test_VIS26_14.py', 'tests/test_VIS26_15.py', 'tests/test_VIS30.py', 'tests/test_VIS09b.py', 'tests/test_VIS09c.py',
    'tests/test_VIS09d.py', 'tests/test_VIS09e.py', 'tests/test_VIS09f.py', 'tests/test_VIS11.py',
    'tests/test_VIS13.py', 'tests/test_VIS16.py', 'tests/test_VIS17.py', 'tests/test_VIS18.py',
    'tests/test_VIS19.py', 'tests/test_VIS20.py', 'tests/test_VIS22.py', 'tests/test_VIS25.py',
    'tests/test_VIS27.py', 'tests/test_VIS28.py', 'tests/test_VIS08a.py', 'tests/README.md',
    'tests/test_VIS21.py', 'tests/test_VIS23.py', 'tests/test_VIS24.py', 'tests/test_VIS29.py',
    'tests/test_VIS07.py', 'tests/test_ENV06.py', 'tests/test_ENV40.py', 'tests/test_ENV67.py',
    'tests/test_ENV31.py', 'tests/test_ENV33.py', 'tests/test_ENV57c.py', 'tests/_facts.py',
    'tests/test_VIS26_17.py',
    'tests/allowlist_registry.py', 'tests/test_ENV01.py',
]
ALLOWED_DIFF_RX = [
    # MATH-01 (a421bbd7) и GIF-01 (ff02ca82): легитимные пути задач после базы пакета
    r'^README\.md$', r'^docs/HANDOFF\.md$', r'^practice-kit/kit/export\.py$',
    r'^env/css/app\.css$', r'^env/js/render\.js$', r'^env/presenter\.html$', r'^env/read\.html$',
    r'^specs/GIF-01\.md$', r'^reports/(coder|tester|reviewer)-GIF-01\.md$',
    r'^reports/cycles/GIF-01-.*\.json$',
    r'^1\. Дизайн и анализ экспериментов/(?:01|02|04)\.[^/]+/lecture\.ipynb$',
    r'^figures/l0[124]/manifest\.json$',
    r'^tests/(?:allowlist_registry|test_ENV01|test_VIS08a|test_AI_core_untouched)\.py$',
    r'^1\. Дизайн и анализ экспериментов/13\.[^/]+/lecture\.ipynb$',
    r'^figures/l13/manifest\.json$',
    r'^specs/VIS-26-13\.md$',
    r'^tests/test_VIS26_13\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-13\.md$',
    r'^reports/cycles/VIS-26-13-round-\d+\.json$',
    r'^(IMPROVEMENT-BACKLOG\.md|docs/PROGRESS\.md)$',
    # VIS-26, пакет 14: лекция 14 (marked-колода) и каскад ре-бейзлайнов
    r'^1\. Дизайн и анализ экспериментов/14\.[^/]+/lecture\.ipynb$',
    r'^figures/l14/manifest\.json$',
    r'^specs/VIS-26-14\.md$', r'^tests/test_VIS26_14\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-14\.md$', r'^reports/cycles/VIS-26-14-round-\d+\.json$',
    r'^tests/README\.md$',
    r'^docs/decisions/(0034-lecture-environment|0047-visual-language|0048-slide-rules|0049-slides-only-layer)\.md$',
    r'^1\. Дизайн и анализ экспериментов/15\.[^/]+/lecture\.ipynb$',
    r'^figures/l15/manifest\.json$',
    r'^specs/VIS-26-15\.md$', r'^tests/test_VIS26_15\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-15\.md$', r'^reports/cycles/VIS-26-15-round-\d+\.json$',
    r'^tests/(test_VIS26(_01|_16|_03|_04|_05|_06|_07|_09|_10|_12|_13|_14|_15)?|test_AI_core_untouched|test_VIS30|test_VIS17|'
    r'test_VIS16|test_VIS09b|test_VIS09c|test_VIS09d|test_VIS09e|test_VIS09f|test_VIS11|test_VIS13|test_VIS18|'
    r'test_VIS19|test_VIS20|test_VIS22|test_VIS25|test_VIS27|test_VIS28|test_VIS08a|test_VIS21|test_VIS23|'
    r'test_VIS24|test_VIS29|test_VIS07|test_ENV06|test_ENV40|test_ENV67|test_ENV31|test_ENV33|test_ENV57c|_facts)\.py$',
    # VIS-26, пакет 08: лекция 08 (marked-колода) и каскад ре-бейзлайнов
    r'^specs/VIS-26-08\.md$', r'^tests/test_VIS26_08\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-08\.md$', r'^reports/cycles/VIS-26-08-round-\d+\.json$',
    r'^1\. Дизайн и анализ экспериментов/08\.[^/]+/lecture\.ipynb$', r'^figures/l08/manifest\.json$',
    r'^tests/(test_AI_core_untouched|test_VIS07|test_VIS08a|test_VIS09b|test_VIS09c|test_VIS09d|test_VIS09e|test_VIS09f|test_VIS11|test_VIS13|test_VIS16|test_VIS17|test_VIS18|test_VIS19|test_VIS20|test_VIS21|test_VIS22|test_VIS23|test_VIS24|test_VIS25|test_VIS27|test_VIS28|test_VIS29|test_VIS30|test_VIS26_01|test_VIS26_03|test_VIS26_04|test_VIS26_05|test_VIS26_06|test_VIS26_07|test_VIS26_09|test_VIS26_10|test_VIS26_12|test_VIS26_13|test_VIS26_14|test_VIS26_15|test_VIS136|test_ENV06|test_ENV31|test_ENV33|test_ENV40|test_ENV57c|test_ENV67|_facts)\.py$',
    r'^tests/README\.md$',
    r'^docs/decisions/(0034-lecture-environment|0047-visual-language|0048-slide-rules|0049-slides-only-layer)\.md$',
    # VIS-26, пакет 11: лекция 11 (marked-колода) и каскад ре-бейзлайнов
    r'^specs/VIS-26-11\.md$', r'^tests/test_VIS26_11\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-11\.md$', r'^reports/cycles/VIS-26-11-round-\d+\.json$',
    r'^1\. Дизайн и анализ экспериментов/11\.[^/]+/lecture\.ipynb$', r'^figures/l11/manifest\.json$',
    r'^tests/(test_AI_core_untouched|test_VIS07|test_VIS08a|test_VIS09b|test_VIS09c|test_VIS09d|test_VIS09e|test_VIS09f|test_VIS11|test_VIS13|test_VIS16|test_VIS17|test_VIS18|test_VIS19|test_VIS20|test_VIS21|test_VIS22|test_VIS23|test_VIS24|test_VIS25|test_VIS27|test_VIS28|test_VIS29|test_VIS30|test_VIS26_01|test_VIS26_03|test_VIS26_04|test_VIS26_05|test_VIS26_06|test_VIS26_07|test_VIS26_08|test_VIS26_09|test_VIS26_10|test_VIS26_11|test_VIS26_12|test_VIS26_13|test_VIS26_14|test_VIS26_15|test_VIS136|test_ENV06|test_ENV31|test_ENV33|test_ENV40|test_ENV57c|test_ENV67|_facts)\.py$',
    r'^tests/README\.md$',
    r'^docs/decisions/(0034-lecture-environment|0047-visual-language|0048-slide-rules|0049-slides-only-layer)\.md$',
    # VIS-26, пакет 17: лекция 17 (marked-колода) и каскад ре-бейзлайнов
    r'^1\. Дизайн и анализ экспериментов/17\.[^/]+/lecture\.ipynb$', r'^figures/l17/manifest\.json$',
    r'^specs/VIS-26-17\.md$', r'^tests/test_VIS26_17\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-17\.md$', r'^reports/cycles/VIS-26-17-round-\d+\.json$',
]


def _git(*args):
    r = subprocess.run(['git', *args], cwd=ROOT, capture_output=True)
    return r.stdout


def test_vis196_13_boundaries(built_site):
    """VIS-196.13: дифф от PKG_BASE ('548e5108') ⊆ разрешённых путей §8; ноутбуки других занятий и практики равны
    PKG_BASE; существующие 80 ячеек 13 (cell_type/source/outputs/execution_count/id) байт-в-байт, metadata байт-в-байт
    кроме slideshow у 10 (все slide), прочих меток нет; 17 новых md — ровно {cell_type, metadata{id, slideshow}, source}
    без top-level id; l13-sources последняя и vis26-13-conclusion предпоследняя; TOC 23 пункта (12 блоков), чтение 22;
    figures/l13 изменён только manifest.json; замороженные области не тронуты; assert'ы ре-бейзлайн-узлов не
    уменьшены; слой и мастер не ослаблены; служебные/особые/code/фигурные без лишних меток."""
    FOREIGN = ('docs/design/course-presentation.docx', 'docs/design/course-presentation.md', 'docs/design/course-presentation.pdf')
    VOICE_FOREIGN = ('docs/design/README.md', 'docs/design/voice-defense-service.md')

    def _voice_foreign(p):
        return p.startswith('docs/design/voice-defense/') or p.startswith('research/voice-agent/') or p in VOICE_FOREIGN

    changed = [x for x in _git('diff', '--name-only', PKG_BASE).decode('utf-8').splitlines()
               if x and x not in FOREIGN and not _voice_foreign(x)]
    outside = sorted(x for x in changed if not any(re.match(rx, x) for rx in ALLOWED_DIFF_RX))
    assert outside == [], f'дифф пакета 13 вне разрешённых путей §8: {outside}'
    nb13_rel = NB13.relative_to(ROOT).as_posix()
    nb14_rel = next(COURSE.glob('14*/lecture.ipynb')).relative_to(ROOT).as_posix()
    nb15_rel = next(COURSE.glob('15*/lecture.ipynb')).relative_to(ROOT).as_posix()
    nb11_rel = next(COURSE.glob('11*/lecture.ipynb')).relative_to(ROOT).as_posix()  # VIS-26, пакет 11
    changed_lec = [x for x in _git('diff', '--name-only', PKG_BASE, '--', '1. Дизайн и анализ экспериментов')
                   .decode('utf-8').splitlines() if x]
    nb08_rel = next(COURSE.glob('08*/lecture.ipynb')).relative_to(ROOT).as_posix()
    assert changed_lec == sorted([nb08_rel, nb13_rel, nb14_rel, nb15_rel, nb11_rel, next(COURSE.glob('17*/lecture.ipynb')).relative_to(ROOT).as_posix(), next(COURSE.glob('01*/lecture.ipynb')).relative_to(ROOT).as_posix(), next(COURSE.glob('02*/lecture.ipynb')).relative_to(ROOT).as_posix(), next(COURSE.glob('04*/lecture.ipynb')).relative_to(ROOT).as_posix()]), f'тронуты другие занятия: {changed_lec}'
    assert [x for x in changed_lec if 'practice.ipynb' in x] == []
    assert [x for x in _git('diff', '--name-only', PKG_BASE, '--', 'research').decode('utf-8').splitlines()
            if x and not x.startswith('research/voice-agent/')] == []
    assert [x for x in _git('diff', '--name-only', PKG_BASE, '--', 'docs/design').decode('utf-8').splitlines()
            if x and not x.startswith('docs/design/course-presentation.') and not _voice_foreign(x)] == []
    assert _git('diff', '--name-only', PKG_BASE, '--', 'tests/test_B13h.py').decode('utf-8').strip() == ''
    nb = _nb()
    base = _base_nb()
    cur = _base_cells(nb)
    assert len(cur) == 80 and len(base['cells']) == 80
    for i, (b, h) in enumerate(zip(base['cells'], cur)):
        for k in ('cell_type', 'source', 'outputs', 'execution_count', 'id'):
            assert b.get(k) == h.get(k), (i, k)
        bm = dict(b.get('metadata') or {})
        hm = dict(h.get('metadata') or {})
        sw = hm.pop('slideshow', None)
        assert bm == hm, (i, 'metadata сверх slideshow')
        assert _cell_id(b) == _cell_id(h), (i, 'id')
        rid = _cell_id(b)
        want = OLD_MARKS.get(rid)
        if want is not None:
            assert sw == {'slide_type': want}, (i, rid, sw, want)
        else:
            assert sw is None, (i, 'лишняя метка', rid)
    new_cells = [c for c in nb['cells'] if _cell_id(c) in NEW_MD]
    assert len(new_cells) == 17
    for c in new_cells:
        cid = _cell_id(c)
        assert set(c) == {'cell_type', 'metadata', 'source'}, sorted(set(c))
        assert c['cell_type'] == 'markdown'
        assert set(c['metadata']) == {'id', 'slideshow'} and c['metadata']['slideshow'] == \
            {'slide_type': NEW_KINDS[cid], 'only': True}
        assert 'id' not in c
        assert not re.search(r'^\s{0,3}#{1,6}\s', _src(c), re.M)
    for cid in tuple(SERVICE_IDS) + tuple(HEAVY_IDS):
        by = _by_id(nb['cells'], cid)
        assert by is not None and (by.get('metadata') or {}).get('slideshow') is None, cid
    for c in nb['cells']:
        if c.get('cell_type') == 'code':
            assert (c.get('metadata') or {}).get('slideshow') is None, _cell_id(c)
    ids = [_cell_id(c) for c in nb['cells']]
    assert ids[-1] == 'l13-sources' and ids[-2] == 'vis26-13-conclusion'
    # TOC 23 пункта (12 блоков), чтение 22, групп ENV-06 13 — 0
    build = _mod('env_build_vis26_13_196', ROOT / 'env' / 'build.py')
    data = build.build_lesson_data(copy.deepcopy(nb), type('L', (), {'id': 'x', 'slug': 'x'})())
    assert len(data['slides']) == BASE_READING
    m26 = _m26()
    assert len(m26._blocks(data)) == BASE_BLOCKS and len(m26._required(data, 'l13')) == 10
    assert [s['title'] for s in data['deck']['slides']] == TITLES
    assert len(data['deck']['slides']) == 19
    assert len(data['cells']) == 97
    assert len(data.get('groups') or []) == 0, data.get('groups')
    # figures/l13: только manifest.json
    actual_changed = {x for x in _git('diff', '--name-only', PKG_BASE, '--', 'figures/l13')
                      .decode('utf-8').splitlines() if x}
    assert actual_changed == {'figures/l13/manifest.json'}, sorted(actual_changed)
    cur_man = json.loads((FIG / 'l13' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l13/manifest.json').decode('utf-8'))
    assert _manifest_13_problems(cur_man, base_man) == []
    # замороженные области
    frozen = [x for x in _git('diff', '--name-only', PKG_BASE, '--', 'course_viz', 'env', 'design', 'site', 'data',
                              'figures/runner.py', 'figures/build.py', 'figures/restyle.py', 'figures/restyle_gif.py',
                              'figures/palette.py', 'specs/VIS-19.md', 'specs/VIS-20.md', 'specs/VIS-22.md',
                              'specs/VIS-25.md', 'specs/VIS-27.md', 'specs/VIS-28.md', 'specs/VIS-26.md',
                              'tests/test_B13h.py', 'research', 'docs/design')
              .decode('utf-8').splitlines() if x]
    frozen = [x for x in frozen if x not in FOREIGN and not _voice_foreign(x)]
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
    assert frozen == [], f'замороженные пути тронуты: {frozen[:10]}'
    tests_changed = sorted(x for x in _git('diff', '--name-only', PKG_BASE, '--', 'tests').decode('utf-8').splitlines() if x)
    assert set(tests_changed) <= set(REBASE_NODES_13), sorted(set(tests_changed) - set(REBASE_NODES_13))
    # assert'ы ре-бейзлайн-узлов не уменьшены
    for rel in REBASE_NODES_13:
        cur_txt = (ROOT / rel).read_text(encoding='utf-8', errors='replace') if (ROOT / rel).is_file() else ''
        base_txt = _git('show', f'{PKG_BASE}:{rel}').decode('utf-8', 'replace')
        if base_txt:
            assert len(re.findall(r'\bassert\b', cur_txt)) >= len(re.findall(r'\bassert\b', base_txt)), rel
    # слой и мастер не ослаблены
    ai = _mod('ai_vis26_13_196', TESTS / 'test_AI_core_untouched.py')
    assert ai._pinned_vis26_layer_errors(ai.resolve_base()) == []
    assert ai._pinned_vis07_layer_errors(ai.resolve_base()) == []
    assert ai._pinned_vis20_layer_errors(ai.resolve_base()) == []
    assert ai.VIS26_KEYS == ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'] \
        and len(ai.PINNED_EDITS_VIS26['new']) == 303 and len(ai.PINNED_EDITS_VIS26['marks']) == 191
    assert m26.VIS26_DONE.get('13') == 'VIS-26' and '13' not in m26.VIS26_DEBT
    assert sum(len(v) for v in m26.VIS26_DEBT.values()) == 0
    assert len(m26.VIS26_DONE) == 17
    mut = copy.deepcopy(data)
    mut['deck']['slides'][18]['title'] = 'чужой титул'
    mut['deck']['slides'][18]['section'] = 'чужой блок'
    assert m26._covered_map(mut, 'l13')['Заключение'] is None, \
        'мастер не ловит пропажу покрытия 13'
