"""VIS-26 пакет 7 — лекция 07 «Опасность малой мощности. Ошибки S и M типов» (ядро ADR_CORE): колода 21 слайд
(2 title + 19 text + 0 columns + 0 hero), 19 новых slides-only markdown-тезисов (vis26-07-*: 7 slide + 12 fragment),
14 меток существующих ячеек (все slide), 72 ячейки, 33 метки (21 slide + 12 fragment), 0 новых фигур.

Инварианты VIS-193.07…VIS-196.07 (specs/VIS-26-07.md §9). Тест не содержит литерала «slides N» (ENV-181). Чтение 07 не
меняется (VIS-30: текст чтения = базовый ноутбук; тезисы — slides-only слой): 22 слайда чтения, TOC 22 блока (20
требуемых + 2 служебных), H1+H4 — 24 пункта. Chrome-замер 07 (VIS-194.07, 1280×900): 21 слайд, over = ∅,
SHRUNK_OK_07 = {5: 28px, 6: 28px, 7: 24px, 9: 28px, 10: 24px, 16: 24px}, FILL_DEBT_07 = {2, 3, 8, 14, 15, 19},
min fill 0.360 (слайд 2), minNonScript = 20, bodyClientWidth = 1824, dots 21, «N / 21», blockText == section.
Манифест l07 перевыгнан штатно (`figures/build.py --lesson 07`): изменились только notebook_sha256, cache_key и
тайминги interact; фигуры/кадры/numbers.md/report/baseline/preview — байт-в-байт PKG_BASE."""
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
NB07 = next(COURSE.glob('07*/lecture.ipynb'))
SPEC = ROOT / 'specs' / 'VIS-26-07.md'
PKG_BASE = '6464642b'      # HEAD на момент спеки пакета 7 (specs/VIS-26-07.md)

NEW_MD = ['vis26-07-why-power', 'vis26-07-classic', 'vis26-07-errors', 'vis26-07-type-s', 'vis26-07-type-m',
          'vis26-07-why-ab', 'vis26-07-how-calc', 'vis26-07-design-analysis', 'vis26-07-plausible',
          'vis26-07-simulations', 'vis26-07-sim2', 'vis26-07-sim3', 'vis26-07-real-ab', 'vis26-07-paper',
          'vis26-07-both-cases', 'vis26-07-practice', 'vis26-07-shrink', 'vis26-07-dont', 'vis26-07-cloud']

AFTER = {'vis26-07-why-power': '5fcab2a8dfaa', 'vis26-07-classic': 'da48edfd4f63', 'vis26-07-errors': 'ac9645a44c1c',
         'vis26-07-type-s': '2a467f8c3b97', 'vis26-07-type-m': '59bf4ae97719', 'vis26-07-why-ab': '2000cb67a132',
         'vis26-07-how-calc': 'd382fe3ad7eb', 'vis26-07-design-analysis': '1378ef49a9ef',
         'vis26-07-plausible': 'e2cc3cb7bad5', 'vis26-07-simulations': '6f53d3b5981a',
         'vis26-07-sim2': 'e7b7763f3bc9', 'vis26-07-sim3': '6a5116c2ae00', 'vis26-07-real-ab': '1d7b81267fcb',
         'vis26-07-paper': '3276a8967741', 'vis26-07-both-cases': 'a852beac30b7', 'vis26-07-practice': 'd6b04f58a94e',
         'vis26-07-shrink': '5933142bb896', 'vis26-07-dont': 'l07-s-cloud-result', 'vis26-07-cloud': 'vis26-07-dont'}
NEW_KINDS = {'vis26-07-why-power': 'slide', 'vis26-07-classic': 'slide', 'vis26-07-errors': 'fragment',
             'vis26-07-type-s': 'fragment', 'vis26-07-type-m': 'fragment', 'vis26-07-why-ab': 'fragment',
             'vis26-07-how-calc': 'fragment', 'vis26-07-design-analysis': 'slide', 'vis26-07-plausible': 'fragment',
             'vis26-07-simulations': 'fragment', 'vis26-07-sim2': 'fragment', 'vis26-07-sim3': 'fragment',
             'vis26-07-real-ab': 'fragment', 'vis26-07-paper': 'slide', 'vis26-07-both-cases': 'slide',
             'vis26-07-practice': 'fragment', 'vis26-07-shrink': 'slide', 'vis26-07-dont': 'fragment',
             'vis26-07-cloud': 'slide'}
LEADS = {'vis26-07-why-power': 'Почему одной мощности недостаточно',
         'vis26-07-classic': '1. Классическая постановка A/B-теста',
         'vis26-07-design-analysis': '3. Почему одного Power Analysis недостаточно. Design Analysis',
         'vis26-07-paper': '6. Примеры из статьи Gelman & Carlin',
         'vis26-07-both-cases': 'Что показывают оба кейса',
         'vis26-07-shrink': '7.2. Не верить значимой оценке как есть: сжатие и репликация',
         'vis26-07-cloud': 'Облако оценок и ошибка знака (S): что отбирает значимость'}
OLD_MARKS = {'a0d1d3cc1a38': 'slide', 'ac9645a44c1c': 'slide', '2a467f8c3b97': 'slide', '59bf4ae97719': 'slide',
             '2000cb67a132': 'slide', 'd382fe3ad7eb': 'slide', 'e2cc3cb7bad5': 'slide', '6f53d3b5981a': 'slide',
             'e7b7763f3bc9': 'slide', '6a5116c2ae00': 'slide', '1d7b81267fcb': 'slide', 'd6b04f58a94e': 'slide',
             'c8628ac1d141': 'slide', '57f7a9f9f0ed': 'slide'}
NUM_SOURCES = {'+0.2': 6, '-0.4': 6, '0.000': 18, '0.0000': 23, '0.0005': 23, '0.001': 15, '0.00199': 29, '0.002': 29, '0.01': 23, '0.0114': 29, '0.015': 36, '0.035': 36, '0.036': 32, '0.05': 15, '0.0522': 23, '0.054': 18, '0.055': 18, '0.06': 37, '0.06114': 29, '0.095': 43, '0.1': 27, '0.10': 17, '0.102': 17, '0.108': 32, '0.163': 43, '0.165': 43, '0.17599': 29, '0.2': 6, '0.25': 32, '0.272': 43, '0.273': 18, '0.285': 18, '0.288': 32, '0.3': 36, '0.301': 43, '0.3643': 23, '0.5': 27, '0.50': 40, '0.500': 15, '0.555': 37, '0.581': 43, '0.6': 7, '0.6446': 23, '0.726': 43, '0.80': 40, '0.800': 32, '0.908': 15, '0.996': 18, '1 000 000': 17, '1.0': 36, '1.003': 18, '1.12': 40, '1.125': 34, '1.18': 49, '1.2544': 23, '1.339': 37, '1.41': 40, '1.81': 40, '1.833': 34, '1.85': 32, '10%': 9, '100': 3, '11.198': 18, '11.252': 18, '17': 36, '19.8991': 23, '2 000': 17, '2 972': 36, '20.8%': 49, '2007': 36, '2013': 36, '2026': 49, '24 441': 43, '24%': 37, '3 000': 34, '3 057': 29, '3.3': 36, '3.47': 32, '356 332': 34, '400 000': 43, '46%': 37, '5.0%': 37, '50 000': 2, '500': 10, '6%': 37, '6.5%': 49, '7.127': 29, '7.2': 42, '7.796': 37, '77': 37, '8': 36, '8.1': 36, '80%': 31, '9': 3, '9.5': 37, '9.7': 37}
TITLES = ['07. Опасность малой мощности. Ошибки S и M типов', 'Почему одной мощности недостаточно',
          '1. Классическая постановка A/B-теста', '2. Ошибки Type S и Type M', '2.1. Type S error (Sign)',
          '2.2. Type M error (Magnitude)', '2.3. Почему эти ошибки особенно важны в A/B-тестах',
          '2.4. Как посчитать', '3. Почему одного Power Analysis недостаточно. Design Analysis',
          '3.2. Почему нужен правдоподобный эффект, а не наблюдённый', '4. Симуляции',
          'Симуляция №2: как величина истинного эффекта влияет на качество вывода',
          'Симуляция №3: фильтр значимости и проклятие победителя', '5. Как это использовать в реальном A/B-тесте',
          '6. Примеры из статьи Gelman & Carlin', 'Что показывают оба кейса', '7. Что делать на практике',
          '7.2. Не верить значимой оценке как есть: сжатие и репликация', '7.3. Чего делать не стоит',
          'Облако оценок и ошибка знака (S): что отбирает значимость', '8. Выводы']
LAYOUTS = ['title', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text',
           'text', 'text', 'text', 'text', 'text', 'text', 'text', 'title']
SECTIONS = ['07. Опасность малой мощности. Ошибки S и M типов'] * 3 + ['2. Ошибки Type S и Type M'] * 7 + \
           ['4. Симуляции'] * 3 + ['5. Как это использовать в реальном A/B-тесте'] * 3 + \
           ['7. Что делать на практике'] * 4 + ['8. Выводы']
TC = [587, 654, 364, 358, 695, 999, 1058, 1057, 548, 1306, 1145, 788, 1195, 905, 559, 519, 1275, 675, 781, 625, 1044]
FRAGMENTS = [0, 0, 0, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 0, 0, 1, 0, 1, 0, 0]
FIGS = [0] * 21
CARDS = {0: ['a0d1d3cc1a38'], 1: ['vis26-07-why-power'], 2: ['vis26-07-classic'], 3: ['ac9645a44c1c', 'vis26-07-errors'],
         4: ['2a467f8c3b97', 'vis26-07-type-s'], 5: ['59bf4ae97719', 'vis26-07-type-m'],
         6: ['2000cb67a132', 'vis26-07-why-ab'], 7: ['d382fe3ad7eb', 'vis26-07-how-calc'],
         8: ['vis26-07-design-analysis'], 9: ['e2cc3cb7bad5', 'vis26-07-plausible'],
         10: ['6f53d3b5981a', 'vis26-07-simulations'], 11: ['e7b7763f3bc9', 'vis26-07-sim2'],
         12: ['6a5116c2ae00', 'vis26-07-sim3'], 13: ['1d7b81267fcb', 'vis26-07-real-ab'], 14: ['vis26-07-paper'],
         15: ['vis26-07-both-cases'], 16: ['d6b04f58a94e', 'vis26-07-practice'], 17: ['vis26-07-shrink'],
         18: ['c8628ac1d141', 'vis26-07-dont'], 19: ['vis26-07-cloud'], 20: ['57f7a9f9f0ed']}
COVER_SLIDES = list(range(1, 20)) + [20]
# Chrome-замер 07 (1280×900, site_out/vis26-07-shots/tester-browser-facts.json): долг стиля VIS-26 пакета 7 —
# 6 не-title слайдов с fill < 0,5; минимум 0.360 на слайде 2. Пилотные реестры 02/16 НЕ расширяются.
FILL_DEBT_07 = frozenset({2, 3, 8, 14, 15, 19})
FILL_MIN_07 = 0.360
FILL_MIN_SLIDES_07 = frozenset({2})
SHRUNK_OK_07 = {5: '28px', 6: '28px', 7: '24px', 9: '28px', 10: '24px', 16: '24px'}
SHRUNK_TITLE_07 = {5: '44px', 6: '44px', 7: '40px', 9: '44px', 10: '40px', 16: '40px'}
SPEC_SHA = {
    'vis26-07-why-power': 'a7fc4a67fe18b8d02dafd668f94c08a26e2672209309036b2acb07f30b2fadfc',
    'vis26-07-classic': 'df956ce42c215d11bd86105dd566531f455e1a418be4296050eb7da9c6c43c14',
    'vis26-07-errors': 'dd946d03611c131ff18dac897da50b2fcef8bbae6150dcca4b755a6447edf08e',
    'vis26-07-type-s': 'fb48ccd489dd878b69f08990f85804aba6cee661de5fda7ebbffda6c1d24b9bd',
    'vis26-07-type-m': 'cc20e6538c6616da25628147abe0deb65ed566609d8befe019672bf4776a73b7',
    'vis26-07-why-ab': '9873bce30919816903eefd9341e041a79d8340babfde87d9705d4b0a104f1458',
    'vis26-07-how-calc': 'c3181082bc460e9d6649fbc5dbdacb6d307b9279e5f53215c2b83e54decbc0f2',
    'vis26-07-design-analysis': 'a5051fcc4b3c02f882d8d6660db1cb44fac77a59251647aef083e86d870d4186',
    'vis26-07-plausible': '68b6e7540f01f1df5d6262b4b1649d80d403838d9947418d746c9b339c2e7659',
    'vis26-07-simulations': '4420aef666c6c7a1476e73d04aad400158b229d16b7d9242117a546c1dda93e6',
    'vis26-07-sim2': '731ef8da42ea5c3c520ad3f2708b841340fcd42e28d5fae67a8926ab1430852f',
    'vis26-07-sim3': 'df5b3e44a879c6a36ed976809e833538e7637c7fc2e4dc4437336207d0e99908',
    'vis26-07-real-ab': '4c6f43e6d37a4c970c4b0b5a6c4543b64b9c5220cc96b16fdd1eafaed3ef7ad7',
    'vis26-07-paper': '59df6f3179bf540437834b67e5c9daaa2fd67333b5d7a62642db456f5d5efe2f',
    'vis26-07-both-cases': '4cb16f7d96bb4639c2c9399695b7c52d7e8da52b964f79f2528cd12a62947d59',
    'vis26-07-practice': 'a12947a15d948168cd7a2ca305150b6d5a5572be0c6a435b3fe329876d2a4a8a',
    'vis26-07-shrink': 'e571cfc8bd962bb4bd29e65aaf14ff139e251d2301a458e8dc48e67e8ec37ea6',
    'vis26-07-dont': 'cccc796d0bad01000b0b7f0317e79b72883cf1e6285394af2f3231d93d42b81b',
    'vis26-07-cloud': '0012add2ac575777ed62df44b203b46c3ae6f16304df36b1d8925f7c5edc8cb4',
}
NEW_MD_TC = {'vis26-07-why-power': 654, 'vis26-07-classic': 364, 'vis26-07-errors': 238, 'vis26-07-type-s': 269,
             'vis26-07-type-m': 386, 'vis26-07-why-ab': 378, 'vis26-07-how-calc': 246,
             'vis26-07-design-analysis': 548, 'vis26-07-plausible': 473, 'vis26-07-simulations': 415,
             'vis26-07-sim2': 368, 'vis26-07-sim3': 411, 'vis26-07-real-ab': 394, 'vis26-07-paper': 559,
             'vis26-07-both-cases': 519, 'vis26-07-practice': 441, 'vis26-07-shrink': 675, 'vis26-07-dont': 394,
             'vis26-07-cloud': 625}
NEW_TC = NEW_MD_TC
OLD_SHA07 = '17558292f1eab99578100166f2731dd17eb602139eb943f00c0f65e6cbb5bebc'
OLD_CACHE07 = 'fc1ced5e30c1b9001f4e77f0ffc2e9808827d00e98b64f183a5fb0bf03fee698'
NEW_SHA07 = '9f57026b77234ad56c7fd4943e4a48deb6221f9e2ebdab1bd922d65a40d4871e'
NEW_CACHE07 = '466cddc0fa193a2cfbe03c56d7417e380ccdd4952b99547d98eb40dd4716f38c'
TOOL_SHA = '732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458'
EXCLUDED_TOKENS = {'0', '1', '2', '3', '4', '5', '6'}
TOKEN_RX = re.compile(r'(?<![\w.,])[−+-]?\d+(?:[ \u00a0]\d{3})*(?:[.,]\d+)?%?')
BASE_READING = 22
BASE_TOC = 22
REPORT_SHA = '2e74d42657238f8b9ccac02fd93370f7ef4564370ca83b363f948d66cbd6e9f7'
PREVIEW_SHA = 'c1191e8bb83960e192fd40ff61d58c1391b1f973494b89bfeec9b8fc560d4a51'
REPORT_FP = 'e65132cd7c1277b73207080f0adebe4aaa624534897d397e02cb6851e3b7dc6e'
BASELINE_SHA = 'b4bd6b8c638b79b4baf894ef0d85021537e1bd4997c899a3f71461a76460f07f'

SERVICE_IDS = ('4ce8efcce99b', 'l07-sources')
# «тяжёлые»/особые заголовки, не входящие в колоду: покрыты новыми md-слайдами (заголовок = bold-лид)
HEAVY_IDS = ('5fcab2a8dfaa', 'da48edfd4f63', '1378ef49a9ef', '3276a8967741', 'a852beac30b7', '5933142bb896',
             'l07-s-cloud-intro')
HEADER_IDS = {'ac9645a44c1c', '2a467f8c3b97', '59bf4ae97719', '2000cb67a132', 'd382fe3ad7eb', 'e2cc3cb7bad5',
              '6f53d3b5981a', 'e7b7763f3bc9', '6a5116c2ae00', '1d7b81267fcb', 'd6b04f58a94e', 'c8628ac1d141',
              '57f7a9f9f0ed'}
TITLE_NEW_SLIDES = {1: 'vis26-07-why-power', 2: 'vis26-07-classic', 8: 'vis26-07-design-analysis',
                    14: 'vis26-07-paper', 15: 'vis26-07-both-cases', 17: 'vis26-07-shrink', 19: 'vis26-07-cloud'}
VIS07_CHAIN = ['l07-s-cloud-intro', 'l07-s-cloud', 'l07-s-cloud-result']
VIS07_ANCHOR = 'c8628ac1d141'
CODE_IDS = ('71d329ac7fd8', '3b8f08722a79', '89a828b83d0e', 'acf4e2dc6bd9', 'aad4cda11bc5', '588eb637ee34',
            '2c5615e5c48b', '17614bc78f00', '34777e7daf50', 'e8a0c4155cda', 'be5e5a2e1014', '41e0eb1457d9',
            '162f67ea079e', '23fc5d3de598', '6c1296ff7351', 'l07-s-cloud')


def _src(c):
    s = c.get('source', '')
    return ''.join(s) if isinstance(s, list) else (s or '')


def _cell_id(c):
    return (c.get('metadata') or {}).get('id') or c.get('id')


def _by_id(cells, cid):
    return next((c for c in cells if _cell_id(c) == cid), None)


def _nb():
    return json.loads(NB07.read_text(encoding='utf-8'))


def _git_bytes(rev, rel):
    r = subprocess.run(['git', 'show', f'{rev}:{rel}'], cwd=ROOT, capture_output=True)
    return r.stdout if r.returncode == 0 else None


def _git_text(rev, rel):
    raw = _git_bytes(rev, rel)
    return raw.decode('utf-8') if raw is not None else None


def _base_nb():
    raw = _git_bytes(PKG_BASE, NB07.relative_to(ROOT).as_posix())
    assert raw, 'нет снимка ноутбука 07 на PKG_BASE'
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
    return _mod('vis26_master_for_07', TESTS / 'test_VIS26.py')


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
    return [c for c in nb['cells'] if _cell_id(c) not in NEW_MD]


def _base_text(i, nb=None):
    nb = nb or _nb()
    c = _base_cells(nb)[i]
    txt = _src(c) + '\n' + (_out_text(c) if c.get('cell_type') == 'code' else '')
    return _num_norm(txt)


def _spec_md():
    spec = SPEC.read_text(encoding='utf-8')
    sec = spec.split('### 4.2 Тексты', 1)[1].split('### 4.3', 1)[0]
    pat = re.compile(r"^`(vis26-07-[a-z0-9-]+)` \((?:fragment|slide); after `([^`]+)`\):\n```markdown\n(.*?)\n```",
                     re.M | re.S)
    return {m.group(1): (m.group(3), m.group(2)) for m in pat.finditer(sec)}


def _build_data(nb):
    build = _mod('env_build_vis26_07_src', ROOT / 'env' / 'build.py')
    return build.build_lesson_data(nb, type('L', (), {'id': 'x', 'slug': 'x'})())


def _build_data_full(nb, tmp_path):
    """In-memory модель сборки l07 с фигурами и interact из манифеста (как `_build_lesson`): layout/фигуры/hero те же,
    что в собранном сайте. Используется в детекторах VIS-193.07: на неизменённом ноутбуке `_vis193_07_problems` == []."""
    build = _mod('env_build_vis26_07_src2', ROOT / 'env' / 'build.py')
    lesson = SimpleNamespace(id='x', slug='l07', number='07', notebook=NB07)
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


def _man_files(m):
    out = []
    for f in m['figures']:
        out += [f['light'], f['dark']]
    for e in m['interact']:
        for fr in e['frames']:
            out += [fr['files']['light'], fr['files']['dark']]
        out += [e['ref']['light'], e['ref']['dark']]
    return out


# ---------------------------------------------------------------- VIS-193.07: покрытие 07

def _vis193_07_problems(datas, manifest, m26):
    """Пакетная проверка колоды 07: мастер `_vis26_problems` + состав §3 + запрет служебных/тяжёлых заголовков и
    посторонних фигур/code в колоде."""
    d = datas['l07']
    problems = list(m26._vis26_problems(datas, manifest))
    if len(m26._blocks(d)) != 22:
        problems.append(f'TOC 07: блоков {len(m26._blocks(d))} != 22')
    if len(m26._required(d, 'l07')) != 20:
        problems.append(f'требуемых блоков 07: {len(m26._required(d, "l07"))} != 20')
    slides = (d.get('deck') or {}).get('slides') or []
    if len(slides) != 21:
        problems.append(f'слайдов 07: {len(slides)} != 21')
    if [s['title'] for s in slides] != TITLES:
        problems.append('титулы слайдов != §3')
    if [s['layout'] for s in slides] != LAYOUTS:
        problems.append('layouts слайдов != §3')
    if [s['section'] for s in slides] != SECTIONS:
        problems.append('sections слайдов != §3')
    if len({s['section'] for s in slides}) != 6:
        problems.append('уникальных секций != 6')
    if any(s.get('layout_error') for s in slides):
        problems.append('есть layout_error')
    by_i = {c['i']: c for c in d['cells']}
    deck_ids = {by_i[i].get('id') for s in slides for i in (s.get('cells') or []) if i in by_i}
    for cid in SERVICE_IDS:
        if cid in deck_ids:
            problems.append(f'служебная {cid} не должна входить в колоду 07')
    for cid in HEAVY_IDS:
        if cid in deck_ids:
            problems.append(f'тяжёлый/особый заголовок {cid} не должен входить в колоду 07')
    fig_ids = sorted(by_i[i].get('id') for s in slides for i in (s.get('cells') or [])
                     if (by_i.get(i, {}).get('figures') or by_i.get(i, {}).get('interact')))
    if fig_ids != []:
        problems.append(f'фигурные/interact-ячейки в колоде 07 != []: {fig_ids}')
    code_ids = sorted(by_i[i].get('id') for s in slides for i in (s.get('cells') or [])
                      if by_i.get(i, {}).get('type') == 'code')
    if code_ids != []:
        problems.append(f'code-ячейки в колоде 07 != []: {code_ids}')
    for n, want in CARDS.items():
        if n >= len(slides):
            continue
        got = [by_i[i].get('id') for i in slides[n]['cells'] if i in by_i]
        if got != want:
            problems.append(f'слайд {n}: cells {got} != {want}')
    cov = m26._covered_map(d, 'l07')
    if [cov[t] for _, t in m26._required(d, 'l07')] != COVER_SLIDES:
        problems.append(f'покрытие 07 не совпадает с §2: {[cov[t] for _, t in m26._required(d, "l07")]}')
    if len(slides) == 21:
        if slides[0]['title'] != '07. Опасность малой мощности. Ошибки S и M типов':
            problems.append('титул 0 != H1')
        for n, cid in TITLE_NEW_SLIDES.items():
            want_i = next((c['i'] for c in d['cells'] if c.get('id') == cid), -1)
            if slides[n]['cells'] != [want_i]:
                problems.append(f'слайд {n} не ровно {cid}')
            if slides[n]['title'] != LEADS[cid]:
                problems.append(f'слайд {n}: title != bold-лид {cid}')
            if slides[n]['layout'] != 'text':
                problems.append(f'слайд {n}: layout != text')
        if slides[20]['cells'] != [next((c['i'] for c in d['cells'] if c.get('id') == '57f7a9f9f0ed'), -1)]:
            problems.append('слайд 20 не ровно 57f7a9f9f0ed')
        if slides[20]['layout'] != 'title':
            problems.append('слайд 20 не layout title')
    return problems


def test_vis193_07_coverage_and_deck(built_site, tmp_path):
    """VIS-193.07: 07 — колода marked/draft=false, 21 слайд §3 (2 title + 19 text + 0 columns + 0 hero), 6 секций,
    титул 0 == H1; TOC 22 блока (20 требуемых + 2 служ.: i=1 и 71), всего пунктов TOC 24 (H1 1 + H2 11 + H3 11 + H4 1),
    покрытие 20/20; служебные и «тяжёлые»/особые заголовки не в колоде; фигур/code в колоде нет; `_vis26_problems` и
    `_vis193_07_problems` пусты. Детекторы (in-memory пересборка с фигурами/кадрами манифеста — на неизменённом
    ноутбуке `_vis193_07_problems` == []): пропажа слайдов 1/8/17/20, переименование title/секции, ATX в видимой md
    (TOC 23), метка служебной 4ce8efcce99b / тяжёлой 5fcab2a8dfaa / VIS-07-ячейки l07-s-cloud-intro, снятие метки
    ac9645a44c1c/57f7a9f9f0ed, перестановка нового md-слайда 19, разрыв VIS-07-цепочки — красные."""
    m26 = _m26()
    _, manifest, datas = m26._env(built_site)
    d = datas['l07']
    assert d['deck']['split'] == 'marked' and d['deck']['draft'] is False
    slides = d['deck']['slides']
    assert len(slides) == 21
    assert [s['n'] for s in slides] == list(range(21))
    assert [s['title'] for s in slides] == TITLES
    assert [s['layout'] for s in slides] == LAYOUTS
    assert [s['section'] for s in slides] == SECTIONS
    assert Counter(s['layout'] for s in slides) == {'title': 2, 'text': 19}
    assert len({s['section'] for s in slides}) == 6
    assert slides[0]['title'] == '07. Опасность малой мощности. Ошибки S и M типов'
    assert not any(s.get('layout_error') for s in slides)
    blocks = m26._blocks(d)
    assert len(blocks) == 22
    env40 = _mod('env40_for_vis26_07', TESTS / 'test_ENV40.py')
    toc = env40.toc_entries(d, None)
    assert len(toc) == 24 and Counter(e['level'] for e in toc) == {1: 1, 2: 11, 3: 11, 4: 1}, \
        (len(toc), dict(Counter(e['level'] for e in toc)))
    req = m26._required(d, 'l07')
    assert len(req) == 20
    service = sorted(b['text'] for b in blocks if m26._is_service(b['text'], 'l07'))
    assert service == sorted(['Библиотеки и общие функции', 'Источники'])
    bi = {b['i']: b['text'] for b in blocks}
    assert bi[1] == 'Библиотеки и общие функции'
    assert bi[3] == 'Почему одной мощности недостаточно'
    assert bi[5] == '1. Классическая постановка A/B-теста'
    assert bi[7] == '2. Ошибки Type S и Type M'
    assert bi[9] == '2.1. Type S error (Sign)'
    assert bi[11] == '2.2. Type M error (Magnitude)'
    assert bi[13] == '2.3. Почему эти ошибки особенно важны в A/B-тестах'
    assert bi[15] == '2.4. Как посчитать'
    assert bi[20] == '3. Почему одного Power Analysis недостаточно. Design Analysis'
    assert bi[22] == '3.2. Почему нужен правдоподобный эффект, а не наблюдённый'
    assert bi[26] == '4. Симуляции'
    assert bi[32] == 'Симуляция №2: как величина истинного эффекта влияет на качество вывода'
    assert bi[39] == 'Симуляция №3: фильтр значимости и проклятие победителя'
    assert bi[43] == '5. Как это использовать в реальном A/B-тесте'
    assert bi[49] == '6. Примеры из статьи Gelman & Carlin'
    assert bi[52] == 'Что показывают оба кейса'
    assert bi[54] == '7. Что делать на практике'
    assert bi[58] == '7.2. Не верить значимой оценке как есть: сжатие и репликация'
    assert bi[64] == '7.3. Чего делать не стоит'
    assert bi[65] == 'Облако оценок и ошибка знака (S): что отбирает значимость'
    assert bi[70] == '8. Выводы' and bi[71] == 'Источники'
    cov = m26._covered_map(d, 'l07')
    assert [cov[t] for _, t in req] == COVER_SLIDES
    assert all(v is not None for v in cov.values())
    assert m26._vis26_problems(datas, manifest) == []
    assert _vis193_07_problems(datas, manifest, m26) == []
    # наследование section: слайды 1–2 — H1 (H2 5fcab2a8dfaa/da48edfd4f63 не в колоде); 3–9 — «2. Ошибки…» (c13 не в
    # колоде); 10–12 — «4. Симуляции»; 13–15 — «5. Как это использовать…» (c36/c38 не в колоде); 16–19 — «7. Что
    # делать на практике» (c42 не в колоде); 20 — сама c51 (H2 «8. Выводы»)
    for n in (1, 2):
        assert slides[n]['section'] == '07. Опасность малой мощности. Ошибки S и M типов', n
    for n in (3, 4, 5, 6, 7, 8, 9):
        assert slides[n]['section'] == '2. Ошибки Type S и Type M', n
    for n in (10, 11, 12):
        assert slides[n]['section'] == '4. Симуляции', n
    for n in (13, 14, 15):
        assert slides[n]['section'] == '5. Как это использовать в реальном A/B-тесте', n
    for n in (16, 17, 18, 19):
        assert slides[n]['section'] == '7. Что делать на практике', n
    assert slides[20]['section'] == '8. Выводы'
    by_i = {c['i']: c for c in d['cells']}
    assert [by_i[i].get('id') for i in slides[0]['cells']] == ['a0d1d3cc1a38']
    assert [by_i[i].get('id') for i in slides[20]['cells']] == ['57f7a9f9f0ed']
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
    mut0['l07'] = base_full
    assert _vis193_07_problems(mut0, manifest, m26) == [], \
        'in-memory модель с фигурами/кадрами не совпадает с собранной колодой 07 — детекторы ниже были бы вакуумными'
    assert [s['layout'] for s in base_full['deck']['slides']] == LAYOUTS
    for n in (1, 8, 17, 20):
        mut = copy.deepcopy(datas)
        mut['l07']['deck']['slides'].pop(n)
        assert m26._vis26_problems(mut, manifest), f'пропажа слайда {n} 07 не поймана мастером'
        assert _vis193_07_problems(mut, manifest, m26), f'пропажа слайда {n} 07 не поймана пакетной проверкой'
    mut = copy.deepcopy(datas)
    mut['l07']['deck']['slides'][1]['title'] = 'чужой титул'
    assert _vis193_07_problems(mut, manifest, m26), 'переименование title не поймано'
    mut = copy.deepcopy(datas)
    mut['l07']['deck']['slides'][1]['section'] = 'чужая секция'
    assert _vis193_07_problems(mut, manifest, m26), 'переименование section не поймано'
    # ATX в видимой markdown-ячейке вне колоды → TOC 23 (only-ячейки чтению не видны)
    nbm = copy.deepcopy(_nb())
    c = next(x for x in nbm['cells'] if x.get('cell_type') == 'markdown'
             and not (x.get('metadata') or {}).get('slideshow')
             and not ''.join(x.get('source', [])).lstrip().startswith('#'))
    c['source'] = ['### Лишний блок\n', '\n'] + list(c['source'])
    data_m = _build_data_full(nbm, tmp_path)
    assert len(m26._blocks(data_m)) == 23, 'новый ATX не увеличил TOC 07 до 23'
    mut = copy.deepcopy(datas)
    mut['l07'] = data_m
    assert 'TOC 07: блоков 23 != 22' in _vis193_07_problems(mut, manifest, m26), \
        'новый H3 (TOC 23) у DONE 07 не пойман'
    # пометить служебную 4ce8efcce99b / тяжёлую 5fcab2a8dfaa / VIS-07-ячейку l07-s-cloud-intro → красный
    for cid in ('4ce8efcce99b', '5fcab2a8dfaa', 'l07-s-cloud-intro'):
        nbm = copy.deepcopy(_nb())
        cc = _by_id(nbm['cells'], cid)
        if cid == 'l07-s-cloud-intro':
            # VIS-07-ячейка: метадата обязана быть ровно {id} — добавка ломает слой VIS-07
            ai_chk = _mod('ai_vis26_07_vis07mark', TESTS / 'test_AI_core_untouched.py')
            cc['metadata']['slideshow'] = {'slide_type': 'slide'}
            assert ai_chk._pinned_vis07_new_cell_errors('t', '07', nbm, ai_chk._pinned_vis07_new_cells('07')), \
                'метка VIS-07-ячейки 07 не поймана слоем VIS-07'
            continue
        cc.setdefault('metadata', {})['slideshow'] = {'slide_type': 'slide'}
        data_m = _build_data_full(nbm, tmp_path)
        assert len(data_m['deck']['slides']) == 22, len(data_m['deck']['slides'])
        mut = copy.deepcopy(datas)
        mut['l07'] = data_m
        assert _vis193_07_problems(mut, manifest, m26), f'метка {cid} 07 не поймана'
    # снять slide с ac9645a44c1c / 57f7a9f9f0ed → покрытие потеряно
    for cid in ('ac9645a44c1c', '57f7a9f9f0ed'):
        nbm = copy.deepcopy(_nb())
        _by_id(nbm['cells'], cid)['metadata'].pop('slideshow', None)
        data_m = _build_data_full(nbm, tmp_path)
        assert len(data_m['deck']['slides']) == 20, len(data_m['deck']['slides'])
        mut = copy.deepcopy(datas)
        mut['l07'] = data_m
        assert _vis193_07_problems(mut, manifest, m26), f'снятие slide с {cid} не поймано'
    # переставить новый md-слайд 19 (vis26-07-cloud) в другую позицию → красный
    nbm = copy.deepcopy(_nb())
    cs = nbm['cells']
    i = next(k for k, c in enumerate(cs) if _cell_id(c) == 'vis26-07-cloud')
    cell = cs.pop(i)
    j = next(k for k, c in enumerate(cs) if _cell_id(c) == '57f7a9f9f0ed')
    cs.insert(j + 1, cell)
    data_m = _build_data_full(nbm, tmp_path)
    mut = copy.deepcopy(datas)
    mut['l07'] = data_m
    assert _vis193_07_problems(mut, manifest, m26), 'перестановка vis26-07-cloud не поймана'
    # разорвать VIS-07-цепочку (вставить vis26-07-dont между l07-s-cloud-intro и l07-s-cloud) → слой VIS-07 красный
    nbm = copy.deepcopy(_nb())
    cs = nbm['cells']
    ids = [_cell_id(c) for c in cs]
    cell = cs.pop(ids.index('vis26-07-dont'))
    ids2 = [_cell_id(c) for c in cs]
    cs.insert(ids2.index('l07-s-cloud-intro') + 1, cell)
    ids3 = [_cell_id(c) for c in cs]
    assert ids3[ids3.index(VIS07_ANCHOR) + 1] == 'l07-s-cloud-intro'
    assert ids3[ids3.index('l07-s-cloud-intro') + 1] != 'l07-s-cloud', 'VIS-07-цепочка не разорвана мутантом'
    ai_chain = _mod('ai_vis26_07_chain', TESTS / 'test_AI_core_untouched.py')
    assert ai_chain._pinned_vis07_new_cell_errors('t', '07', nbm, ai_chain._pinned_vis07_new_cells('07')), \
        'разрыв VIS-07-цепочки 07 не пойман слоем VIS-07'


# ---------------------------------------------------------------- VIS-194.07: тексты, численность, фигуры

def _vis194_07_problems(nb, build):
    problems = []
    cells = nb['cells']
    if len(cells) != 72:
        problems.append(f'ячеек {len(cells)} != 72')
    ids = [_cell_id(c) for c in cells if _cell_id(c)]
    if len(ids) != 72 or len(set(ids)) != 72:
        problems.append(f'id {len(ids)}/{len(set(ids))} != 72 уникальных')
    base = _base_cells(nb)
    if len(base) != 53:
        problems.append(f'базовых ячеек {len(base)} != 53')
    marked = [c for c in cells if (c.get('metadata') or {}).get('slideshow')]
    if len(marked) != 33:
        problems.append(f'меток {len(marked)} != 33')
    kinds = Counter((c.get('metadata') or {})['slideshow'].get('slide_type') for c in marked)
    if dict(kinds) != {'slide': 21, 'fragment': 12}:
        problems.append(f'метки {dict(kinds)} != 21 slide + 12 fragment')
    new_cells = [c for c in cells if _cell_id(c) in NEW_MD]
    if len(new_cells) != 19:
        problems.append(f'новых md-ячеек {len(new_cells)} != 19')
    marked_base = [c for c in marked if _cell_id(c) not in NEW_MD]
    if len(marked_base) != 14:
        problems.append(f'помеченных существующих {len(marked_base)} != 14')
    if sum(1 for c in new_cells if (c.get('metadata') or {}).get('slideshow', {}).get('only') is True) != 19:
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
        if not (2 <= bullets <= 5):
            problems.append(f'{cid}: пунктов {bullets} вне 2–5')
        if build._text_chars(text) != NEW_TC[cid]:
            problems.append(f'{cid}: text_chars != {NEW_TC[cid]}')
        pos = cells.index(c)
        prev = _cell_id(cells[pos - 1]) if pos > 0 else None
        if prev != AFTER[cid] or after != AFTER[cid]:
            problems.append(f'{cid}: стоит не сразу после {AFTER[cid]} (после {prev})')
    all_text = '\n'.join(_src(_by_id(cells, cid) or {}) for cid in NEW_MD)
    toks = set(TOKEN_RX.findall(all_text))
    if len(NUM_SOURCES) != 96:
        problems.append(f'NUM_SOURCES: токенов {len(NUM_SOURCES)} != 96')
    for tok, idx in NUM_SOURCES.items():
        if _num_norm(tok) not in _base_text(idx, nb):
            problems.append(f'число {tok!r} не подтверждено источником c{idx}')
        if tok not in toks:
            problems.append(f'токен {tok!r} из NUM_SOURCES не встречается в тезисах')
    extra = sorted(toks - set(NUM_SOURCES) - EXCLUDED_TOKENS)
    if extra:
        problems.append(f'числовые токены без источника: {extra}')
    return problems


def _manifest_07_problems(cur, old):
    """Манифест l07 после перевыгонки: только sha/cache + тайминги interact; содержимое (figures, имена, sha,
    tool/requirements/docker) == PKG_BASE; переименований нет."""
    problems = []
    if len(cur['figures']) != 5 or len(cur['interact']) != 3:
        problems.append(f'l07: figures/interact {len(cur.get("figures", []))}/{len(cur.get("interact", []))} != 5/3')
        return problems
    if cur['tool_sha256'] != old['tool_sha256'] or cur['tool_sha256'] != TOOL_SHA:
        problems.append('l07: tool_sha256 изменился')
    for k in ('requirements_sha256', 'docker_image_id'):
        if cur[k] != old[k]:
            problems.append(f'l07: {k} изменился')
    if cur['figures'] != old['figures']:
        problems.append('l07: figures изменились (переименований/новых фигур быть не должно)')
    if _strip_t(cur['interact']) != _strip_t(old['interact']):
        problems.append('l07: interact изменились сверх таймингов')
    if sorted(_man_files(cur)) != sorted(_man_files(old)):
        problems.append('l07: набор имён файлов изменился')
    return problems


def test_194_07_texts_composition_figures(built_site):
    """VIS-194.07: 21 слайд §3 (title/layout/tc/frag/cells/figs/section; hero == []); 72 ячейки, 72 id, 33 метки
    (21 slide + 12 fragment; 14 существующих + 19 новых md), 53 + 19; 19 тезисов == §4 (sha/tc/bold-лид у slide,
    пункты 2–5, без ATX, якорь after); NUM_SOURCES 96 токенов подтверждены source+outputs базовых ячеек, лишних нет;
    новых фигур нет (манифест l07: 5 figures / 3 interact, содержимое == PKG_BASE, переименований нет); 5 static SVG +
    interact l07 + numbers.md + report + baseline + preview байт-в-байт PKG_BASE. Детекторы: подмена числа/тезиса,
    удаление пункта, 6 пунктов, ATX, лишняя/снятая метка, сдвинутый якорь, чужая sha — красные."""
    m26 = _m26()
    viz = _mod('viz_vis26_07_194', TESTS / 'test_VIZ_figures.py')
    _, _manifest, datas = m26._env(built_site)
    d = datas['l07']
    slides = d['deck']['slides']
    by_i = {c['i']: c for c in d['cells']}
    assert len(slides) == 21
    assert [s['text_chars'] for s in slides] == TC
    assert [s['fragments'] for s in slides] == FRAGMENTS
    assert [s['figures'] for s in slides] == FIGS
    assert [s['title'] for s in slides] == TITLES
    assert [s['layout'] for s in slides] == LAYOUTS
    assert [s['section'] for s in slides] == SECTIONS
    assert len(d['cells']) == 72
    for n, ids_ in CARDS.items():
        got = [by_i[i].get('id') for i in slides[n]['cells']]
        assert got == ids_, (n, got)
    heroes = [(s['n'], next(by_i[i]['id'] for i in s['cells'] if by_i[i].get('figures')))
              for s in slides if s['layout'] == 'hero']
    assert heroes == []
    build = _mod('env_build_vis26_07_194', ROOT / 'env' / 'build.py')
    for s in slides:
        md = [by_i[i].get('source') or '' for i in s['cells'] if by_i[i].get('type') == 'markdown']
        assert sum(build._text_chars(x) for x in md) == s['text_chars'], s['n']
    nb = _nb()
    got = _vis194_07_problems(nb, build)
    assert got == [], got[:12]
    man = json.loads((FIG / 'l07' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l07/manifest.json').decode('utf-8'))
    assert _manifest_07_problems(man, base_man) == [], _manifest_07_problems(man, base_man)[:5]
    assert sorted(f['cell'] for f in man['figures']) == sorted(f['cell'] for f in base_man['figures'])
    for f in man['figures']:
        assert f['cell'] not in NEW_MD
        for side_key in ('light', 'dark'):
            rel = f'figures/l07/{f[side_key]}'
            cur_b = (ROOT / rel).read_bytes()
            assert hashlib.sha256(cur_b).hexdigest() == f[f'{side_key}_sha256'], rel
            assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    for e in man['interact']:
        for name, sha in build._interact_files(e):
            rel = f'figures/l07/{name}'
            cur_b = (ROOT / rel).read_bytes()
            assert hashlib.sha256(cur_b).hexdigest() == sha, rel
            assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    assert (ROOT / 'figures/l07/numbers.md').read_bytes() == \
        _git_bytes(PKG_BASE, 'figures/l07/numbers.md'), 'figures/l07/numbers.md: не байт-в-байт PKG_BASE'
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
    c = _by_id(mut['cells'], 'vis26-07-simulations')
    c['source'] = [x.replace('356 332', '356 333') for x in c['source']]
    assert c['source'] != _by_id(nb['cells'], 'vis26-07-simulations')['source']
    assert _vis194_07_problems(mut, build), 'подмена числа тезиса не поймана'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-07-why-ab')
    c['source'] = c['source'][:2] + c['source'][3:]
    assert _vis194_07_problems(mut, build), 'удаление пункта не поймано'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-07-why-ab')
    c['source'] = c['source'][:-1] + ['- шестой пункт\n', c['source'][-1]]
    assert _vis194_07_problems(mut, build), '6 пунктов (>5) не поймано'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-07-why-power')
    c['source'] = ['### Зачем\n', '\n'] + list(c['source'])
    assert _vis194_07_problems(mut, build), 'ATX-заголовок в новой md не пойман'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], '4ce8efcce99b').setdefault('metadata', {})['slideshow'] = {'slide_type': 'slide'}
    assert _vis194_07_problems(mut, build), 'лишняя метка (4ce8efcce99b) не поймана'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'ac9645a44c1c')['metadata'].pop('slideshow', None)
    assert _vis194_07_problems(mut, build), 'снятая метка (ac9645a44c1c) не поймана'
    mut = copy.deepcopy(nb)
    cs = mut['cells']
    i = next(k for k, c in enumerate(cs) if _cell_id(c) == 'vis26-07-why-power')
    cs[i], cs[i - 1] = cs[i - 1], cs[i]
    assert _vis194_07_problems(mut, build), 'сдвиг якоря vis26-07-why-power не пойман'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'vis26-07-why-power')['metadata']['id'] = 'vis26-07-p'
    assert _vis194_07_problems(mut, build), 'подмена id не поймана'


# ---------------------------------------------------------------- VIS-194.07 (Chrome): замер 07

@pytest.fixture(scope='module')
def facts26_07(built_site):
    """Chrome-замер 07 (21 слайд, 1280×900): факты страницы `_PAGE_JS` test_VIS19 (как facts26_06)."""
    v19 = _mod('vis19_for_vis26_07', TESTS / 'test_VIS19.py')
    env26 = pytest.importorskip('test_ENV26')
    if not env26._find_browser():
        pytest.skip('нет headless-браузера')
    env_dir, _manifest, _datas = _m26()._env(built_site)
    facts = {}
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            for n in range(21):
                v19._open_slide(env26, cdp, origin, 'l07', n)
                facts[str(n)] = env26._evaluate(cdp, v19._PAGE_JS)
    out = ROOT / 'site_out' / 'vis26-07-shots'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'tester-browser-facts.json').write_text(json.dumps(facts, ensure_ascii=False), encoding='utf-8')
    return facts


def test_vis194_07_browser_fill_overflow(built_site, facts26_07):
    """VIS-194.07 (Chrome 21 слайд, 1280×900): порог fill.min_ratio = 0,5 не понижен; fill < 0,5 у не-title —
    ровно FILL_DEBT_07 (6 слайдов, минимум 0.360 на слайде 2); авто-ужатие ровно SHRUNK_OK_07 (body 28/24px,
    title 44/40px); переполнений/горизонтального скролла нет (`_page_contract_problems` == []); minNonScript = 20;
    bodyClientWidth = 1824; точки 21, «N / 21», block-label == section; hero нет; пилотные реестры 02/16 не расширены."""
    tokens = json.loads((ROOT / 'design' / 'tokens.json').read_text(encoding='utf-8'))
    assert tokens['slide']['fill']['min_ratio'] == 0.5, 'порог fill.min_ratio понижен'
    v19 = _mod('vis19_for_vis26_07_det', TESTS / 'test_VIS19.py')
    facts = facts26_07
    assert len(facts) == 21, len(facts)
    assert Counter(f['layout'] for f in facts.values()) == {'title': 2, 'text': 19}
    assert v19._page_contract_problems({'l07': facts}, tokens, tokens['slide']['font']['min']) == []
    got_fill = {int(k) for k, f in facts.items()
                if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
    assert got_fill == set(FILL_DEBT_07), sorted(got_fill)
    fills = {int(k): f['fill'] for k, f in facts.items() if f['layout'] != 'title'}
    assert round(min(fills.values()), 3) == FILL_MIN_07, min(fills.values())
    assert {k for k, v in fills.items() if round(v, 3) == FILL_MIN_07} == set(FILL_MIN_SLIDES_07)
    shrunk = {int(k): f['bodyVar'] for k, f in facts.items() if f['bodyVar'] != '32px'}
    assert shrunk == SHRUNK_OK_07, shrunk
    for k in SHRUNK_OK_07:
        assert facts[str(k)]['titleVar'] == SHRUNK_TITLE_07[k], k
    assert {f['bodyVar'] for f in facts.values()} == {'32px', '28px', '24px'}
    assert {f['titleVar'] for f in facts.values()} == {'48px', '44px', '40px'}
    assert min(f['minNonScript'] for f in facts.values()) == 20
    assert {f['bodyClientWidth'] for f in facts.values()} == {1824}
    _env_dir, _manifest, datas = _m26()._env(built_site)
    for n in range(21):
        f = facts[str(n)]
        assert f['dots'] == 21 and f['numText'] == f'{n + 1} / 21', (n, f.get('dots'), f.get('numText'))
        assert f['blockText'] == datas['l07']['deck']['slides'][n]['section'], n
    assert sum(1 for f in facts.values() if f['layout'] == 'hero') == 0
    # пилотные реестры 02/16 не расширены
    assert set(v19.FILL_BASELINE) == {'l02', 'l16'} and set(v19.SHRUNK_OK) == {'l02', 'l16'}
    assert set(v19.FIGURE_TEXT_DEBT) == {'l02', 'l16'}
    # детекторы: рост долга, новое сжатие, переполнение — красные
    mut = copy.deepcopy(facts)
    mut['5']['fill'] = 0.49       # слайд 5 (text) вне FILL_DEBT_07 — рост долга
    grown = {int(k) for k, f in mut.items()
             if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
    assert grown != set(FILL_DEBT_07), 'рост fill-долга вне FILL_DEBT_07 не пойман'
    mut = copy.deepcopy(facts)
    mut['5']['bodyVar'] = '20px'
    assert {int(k): f['bodyVar'] for k, f in mut.items() if f['bodyVar'] != '32px'} != SHRUNK_OK_07, \
        'новое сжатие не поймано'
    mut = copy.deepcopy(facts)
    mut['5']['indicator'] = True
    assert v19._page_contract_problems({'l07': mut}, tokens, tokens['slide']['font']['min']), \
        'переполнение слайда не поймано'


# ---------------------------------------------------------------- VIS-195.07: производство 07

def _vis195_07_problems(nb, ai):
    problems = []
    cells = nb['cells']
    ids = [_cell_id(c) for c in cells if _cell_id(c)]
    if len(cells) != 72 or len(ids) != 72 or len(set(ids)) != 72:
        problems.append(f'ячеек/id {len(cells)}/{len(ids)}/{len(set(ids))} != 72/72/72')
    base = _base_cells(nb)
    if len(base) != 53:
        problems.append(f'базовых ячеек {len(base)} != 53')
    marked = [c for c in cells if (c.get('metadata') or {}).get('slideshow')]
    if len(marked) != 33:
        problems.append(f'меток {len(marked)} != 33')
    if Counter((c.get('metadata') or {})['slideshow'].get('slide_type') for c in marked) != {'slide': 21, 'fragment': 12}:
        problems.append('метки не 21 slide + 12 fragment')
    for cid, kind in OLD_MARKS.items():
        c = _by_id(cells, cid)
        if c is None or (c.get('metadata') or {}).get('slideshow') != {'slide_type': kind}:
            problems.append(f'{cid}: метка != {kind}')
    ins = {cid for _, cid in ai.PINNED_EDITS_VIS26['new']}
    if not set(NEW_MD) <= ins or not ins <= set(ai.INSERTED_CELL_IDS):
        problems.append('новые id VIS-26 (07) не в INSERTED_CELL_IDS')
    if ai.VIS26_KEYS != ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17']:
        problems.append(f'VIS26_KEYS {ai.VIS26_KEYS} != [01, 16, 03, 04, 05, 06, 07]')
    if len(ai.PINNED_EDITS_VIS26['marks']) != 191 or len(ai.PINNED_EDITS_VIS26['new']) != 303 \
            or ai.PINNED_EDITS_VIS26['cells'] != {}:
        problems.append('слой VIS-26 не 0 cells / 118 marks / 151 new')
    if {k for k, _ in ai.PINNED_EDITS_VIS26['marks']} != {'01', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'}:
        problems.append('marks VIS-26 должны быть у 01, 03, 04, 05, 06 и 07')
    if {k for k, _ in ai.PINNED_EDITS_VIS26['new']} != {'01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'}:
        problems.append('new VIS-26 должны быть у 01, 16, 03, 04, 05, 06 и 07')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['marks'].items() if k == '07') != 14:
        problems.append('меток 07 в слое != 14')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['new'].items() if k == '07') != 19:
        problems.append('новых 07 в слое != 19')
    marks_by = Counter(k for k, _ in ai.PINNED_EDITS_VIS26['marks'])
    if dict(marks_by) != {'01': 24, '03': 21, '04': 13, '05': 19, '06': 18, '07': 14, '08': 9, '09': 9, '10': 11, '11': 5, '12': 8, '13': 10, '14': 11, '15': 8, '17': 11}:
        problems.append(f'слой VIS-26: marks по занятиям {dict(marks_by)} != 24+21+13+19+18+14+9')
    new_by = Counter(k for k, _ in ai.PINNED_EDITS_VIS26['new'])
    if dict(new_by) != {'01': 28, '16': 2, '03': 25, '04': 22, '05': 21, '06': 25, '07': 19, '08': 30, '09': 9, '10': 14, '11': 15, '12': 9, '13': 17, '14': 18, '15': 17, '17': 32}:
        problems.append(f'слой VIS-26: new по занятиям {dict(new_by)} != 28/2/25/22/21/25/19/9')
    types_by = Counter(r['cell_type'] for r in ai.PINNED_EDITS_VIS26['new'].values())
    if dict(types_by) != {'markdown': 300, 'code': 3}:
        problems.append(f'слой VIS-26: new по типам {dict(types_by)} != 148 markdown + 3 code')
    if ai._pinned_vis26_layer_errors(ai.resolve_base()) != []:
        problems.append(f'слой VIS-26 красный: {ai._pinned_vis26_layer_errors(ai.resolve_base())[:3]}')
    if ai._pinned_vis26_new_cell_errors('t', '07', nb, ai._pinned_vis26_new_cells('07')) != []:
        problems.append('новые ячейки 07 не проходят _pinned_vis26_new_cell_errors')
    if ai.core_files_errors(ai.resolve_base(), ROOT, keys=['07']) != []:
        problems.append('core_files_errors(07) != []')
    for cid in NEW_MD:
        rec = ai.PINNED_EDITS_VIS26['new'].get(('07', cid))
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
        if rec.get('after') != AFTER[cid]:
            problems.append(f'{cid}: якорь слоя {rec.get("after")!r} != {AFTER[cid]!r}')
    for rid, kind in OLD_MARKS.items():
        rec = ai.PINNED_EDITS_VIS26['marks'].get(('07', rid))
        if rec is None or rec.get('slideshow') != {'slide_type': kind}:
            problems.append(f'{rid}: метка слоя VIS-26 не {kind}')
    return problems


def test_vis195_07_production(built_site):
    """VIS-195.07: 72 ячейки, 72 id, 33 метки (21 slide + 12 fragment; 14 существующих + 19 новых md); слой
    VIS-26: keys ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'], cells {}, marks 109 (…+14 у 07), new 142 (…+19 md у 07),
    `_pinned_vis26_layer_errors` == [], `core_files_errors(07)` == []; манифест l07: 5 figures / 3 interact,
    `_verify_lesson` == [], notebook_sha256 == sha ноутбука (новый), cache_key сходится (новый), tool/requirements/
    docker прежние; 10 static SVG + 120 файлов interact + numbers.md + report + baseline + preview байт-в-байт
    PKG_BASE; ADR 0047 рев. 25, 0034 рев. 18, 0048 + VIS-26 пакет 7; отчёт 212/206/6/35/400/25/1262, aspect 140/375;
    allowlist 509; tests/README обновлён. Детекторы: подмена sha тезиса/манифеста/ревизии — красные."""
    import _facts
    import allowlist_registry as reg
    ai = _mod('ai_vis26_07', TESTS / 'test_AI_core_untouched.py')
    figbuild = _mod('fig_build_vis26_07', FIG / 'build.py')
    viz = _mod('viz_vis26_07', TESTS / 'test_VIZ_figures.py')
    nb = _nb()
    base = _base_nb()
    got = _vis195_07_problems(nb, ai)
    assert got == [], got[:12]
    cur_old = _base_cells(nb)
    assert len(cur_old) == 53 and len(base['cells']) == 53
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
    assert ai.core_files_errors(ai.resolve_base(), ROOT, keys=['01', '03', '04', '05', '06', '07']) == []
    assert len(ai.PINNED_EDITS_VIS09C) == 39 and len(ai.PINNED_EDITS_VIS09F['cells']) == 19 \
        and len(ai.PINNED_EDITS_VIS09F['new']) == 2 and len(ai.PINNED_EDITS_VIS08A['cells']) == 46 \
        and len(ai.PINNED_EDITS_VIS08A['deleted']) == 4 and len(ai.PINNED_EDITS_VIS08A['files']) == 18 \
        and len(ai.PINNED_EDITS_VIS20['cells']) == 14 and len(ai.PINNED_EDITS_VIS20['new']) == 9 \
        and len(ai.PINNED_EDITS_VIS22['cells']) == 12 and len(ai.PINNED_EDITS_VIS17) == 1 \
        and ai.PINNED_EDITS_VIS25['cells'] == {} and len(ai.PINNED_EDITS_VIS25['marks']) == 16 \
        and len(ai.PINNED_EDITS_VIS25['new']) == 22 and len(ai.PINNED_EDITS_VIS07) == 8
    assert len(ai.PINNED_EDITS_VIS30['cells']) == 24 and len(ai.PINNED_EDITS_VIS30['marks']) == 24 \
        and len(ai.PINNED_EDITS_VIS30['new']) == 23
    man = json.loads((FIG / 'l07' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l07/manifest.json').decode('utf-8'))
    assert _manifest_07_problems(man, base_man) == [], _manifest_07_problems(man, base_man)[:5]
    assert man['tool_sha256'] == TOOL_SHA and man['tool_sha256'] == _facts.tool_sha()
    nb_sha = hashlib.sha256(NB07.read_bytes()).hexdigest()
    assert nb_sha == NEW_SHA07 and nb_sha != OLD_SHA07 and man['notebook_sha256'] == nb_sha
    assert man['requirements_sha256'] == base_man['requirements_sha256']
    assert man['docker_image_id'] == base_man['docker_image_id']
    key = figbuild._cache_key(man['notebook_sha256'], man['requirements_sha256'], man['tool_sha256'],
                              man['docker_image_id'])
    assert man['cache_key'] == key and man['cache_key'] == NEW_CACHE07 and man['cache_key'] != OLD_CACHE07 \
        == base_man['cache_key']
    assert figbuild._manifest_ok(FIG / 'l07' / 'manifest.json', key)
    assert figbuild._verify_lesson('l07', figbuild._find_lesson('l07'), FIG / 'l07') == []
    diff = sorted(k for k in set(man) | set(base_man) if man.get(k) != base_man.get(k))
    assert {'cache_key', 'notebook_sha256'} <= set(diff) <= {'cache_key', 'notebook_sha256', 'interact'}, diff
    for side_key in ('light', 'dark'):
        for f in man['figures']:
            rel = f'figures/l07/{f[side_key]}'
            cur_b = (ROOT / rel).read_bytes()
            assert hashlib.sha256(cur_b).hexdigest() == f[f'{side_key}_sha256'], rel
            assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    for e in man['interact']:
        for name, sha in figbuild._interact_files(e):
            rel = f'figures/l07/{name}'
            cur_b = (ROOT / rel).read_bytes()
            assert hashlib.sha256(cur_b).hexdigest() == sha, rel
            assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    assert (ROOT / 'figures/l07/numbers.md').read_bytes() == \
        _git_bytes(PKG_BASE, 'figures/l07/numbers.md'), 'figures/l07/numbers.md: не байт-в-байт PKG_BASE'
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
    for tok in ('VIS-26, пакет 7', '21 слайд', '72 ячейки', '33 метки', '19 новых md', '508', '151/308/30/19',
                'героев 19', 'VIS-26 marks 109 / new 142',
                'VIS-26, пакет 9', '11 слайдов', '63 ячейки', '18 меток', '9 новых md-тезисов', '149/306/28/19',
                '502', 'VIS-26 marks 118 / new 151'):
        assert tok in d8, f'ADR 0047 D8: нет «{tok}»'
    d31 = adr34.split('### D3.1', 1)[1].split('### D4', 1)[0]
    for tok in ('VIS-26, пакет 7', '21 слайд', '72 ячейки', '33 метки', '19 новых md', '508', '151/308/30/19',
                '6 секций', 'ядро'):
        assert tok in d31, f'ADR 0034 D3.1: нет «{tok}»'
    for tok in ('VIS-26, пакет 7', 'VIS-193.07', 'VIS-196.07', 'FILL_DEBT_07', '21 слайд', '72 ячейки',
                'SHRUNK_OK_07', '151/308/30/19', 'slides-only'):
        assert tok in adr48, f'ADR 0048: нет «{tok}»'
    env01 = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    assert reg.registry_problems(env01) == [] and reg.block_problems(env01, 'VIS-26') == []
    assert len(reg.flatten(reg.BLOCKS)) == 509   # VIS-21: +4 rx (блок VIS-21 перед VIS-18)
    readme = (TESTS / 'README.md').read_text(encoding='utf-8')
    assert 'test_VIS26_07.py' in readme and 'VIS-26, пакет 7' in readme
    # --- детекторы
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-07-shrink')
    c['source'] = [x.replace('24 441', '24 442') for x in c['source']]
    assert _vis195_07_problems(mut, ai), 'подмена sha нового тезиса (07) не поймана'
    ai2 = _mod('ai_vis26_07_b', TESTS / 'test_AI_core_untouched.py')
    ai2.PINNED_EDITS_VIS26['new'][('07', 'vis26-07-classic')]['sha256'] = '0' * 64
    assert ai2._pinned_vis26_layer_errors(ai2.resolve_base()), 'подмена sha записи VIS-26 (07) не поймана'
    ai3 = _mod('ai_vis26_07_c', TESTS / 'test_AI_core_untouched.py')
    ai3.INSERTED_CELL_IDS = frozenset(x for x in ai3.INSERTED_CELL_IDS if x != 'vis26-07-why-power')
    assert ai3._pinned_vis26_layer_errors(ai3.resolve_base()), 'удаление id 07 из INSERTED_CELL_IDS не поймано'
    bad = copy.deepcopy(man)
    bad['notebook_sha256'] = '0' * 64
    assert bad['cache_key'] != figbuild._cache_key(bad['notebook_sha256'], bad['requirements_sha256'],
                                                   bad['tool_sha256'], bad['docker_image_id']), \
        'подмена notebook_sha256 манифеста l07 не поймана'
    tmp = ROOT / 'site_out' / 'vis26-07-shots' / 'tmp'
    tmp.mkdir(parents=True, exist_ok=True)
    p = tmp / 'manifest-bad.json'
    p.write_text(json.dumps(bad), encoding='utf-8')
    assert not figbuild._manifest_ok(p, bad.get('cache_key') or ''), 'подмена notebook_sha256 манифеста не поймана'
    bad = copy.deepcopy(man)
    bad['cache_key'] = '0' * 64
    assert not figbuild._manifest_ok(FIG / 'l07' / 'manifest.json', bad['cache_key']), 'STALE cache_key не пойман'
    assert _facts.adr_revision_of(adr47.replace('ревизия 34', 'ревизия 26', 1)) == 26
    assert _facts.adr_revision_of(adr34.replace('ревизия 27', 'ревизия 19', 1)) == 19


# ---------------------------------------------------------------- VIS-196.07: границы 07

REBASE_NODES_07 = [
    'tests/test_VIS26_08.py', 'tests/test_VIS26_11.py', 'tests/test_VIS136.py',
    'tests/test_AI_core_untouched.py', 'tests/test_VIS26.py', 'tests/test_VIS26_01.py', 'tests/test_VIS26_16.py',
    'tests/test_VIS26_03.py', 'tests/test_VIS26_04.py', 'tests/test_VIS26_05.py', 'tests/test_VIS26_06.py',
    'tests/test_VIS26_07.py', 'tests/test_VIS30.py', 'tests/test_VIS07.py', 'tests/test_VIS09b.py',
    'tests/test_VIS09c.py', 'tests/test_VIS09e.py', 'tests/test_VIS09f.py', 'tests/test_VIS11.py',
    'tests/test_VIS16.py', 'tests/test_VIS17.py', 'tests/test_VIS18.py', 'tests/test_VIS19.py',
    'tests/test_VIS20.py', 'tests/test_VIS22.py', 'tests/test_VIS25.py', 'tests/test_VIS27.py',
    'tests/test_VIS28.py', 'tests/test_VIS08a.py', 'tests/README.md', 'tests/test_VIS21.py',
    'tests/test_VIS23.py', 'tests/test_VIS24.py',
    'tests/test_AI_core_untouched.py', 'tests/test_VIS07.py', 'tests/test_VIS08a.py', 'tests/test_VIS09b.py', 'tests/test_VIS09c.py', 'tests/test_VIS09f.py', 'tests/test_VIS11.py', 'tests/test_VIS16.py',
    'tests/test_VIS17.py', 'tests/test_VIS18.py', 'tests/test_VIS19.py', 'tests/test_VIS20.py', 'tests/test_VIS21.py', 'tests/test_VIS22.py', 'tests/test_VIS23.py', 'tests/test_VIS24.py',
    'tests/test_VIS25.py', 'tests/test_VIS26.py', 'tests/test_VIS26_09.py', 'tests/test_VIS27.py', 'tests/test_VIS28.py', 'tests/test_VIS30.py', 'tests/README.md',
    'tests/test_VIS26_10.py',
    'tests/test_VIS26_12.py', 'tests/test_VIS26_13.py',
    'tests/test_VIS26_14.py', 'tests/test_VIS26_15.py',
    'tests/test_ENV06.py', 'tests/test_ENV40.py', 'tests/test_ENV67.py', 'tests/test_ENV31.py', 'tests/test_ENV33.py', 'tests/test_ENV57c.py',
    'tests/test_VIS29.py', 'tests/test_VIS21.py', 'tests/test_VIS23.py', 'tests/test_VIS24.py', 'tests/test_VIS13.py', 'tests/test_VIS09d.py', 'tests/site_build_helper.py',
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
    r'^1\. Дизайн и анализ экспериментов/07\.[^/]+/lecture\.ipynb$',
    r'^figures/l07/manifest\.json$',
    r'^specs/VIS-26-07\.md$',
    r'^tests/test_VIS26_07\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-07\.md$',
    r'^reports/cycles/VIS-26-07-round-\d+\.json$',
    r'^tests/README\.md$',
    r'^docs/decisions/(0034-lecture-environment|0047-visual-language|0048-slide-rules|0049-slides-only-layer)\.md$',
    r'^1\. Дизайн и анализ экспериментов/15\.[^/]+/lecture\.ipynb$',
    r'^figures/l15/manifest\.json$',
    r'^specs/VIS-26-15\.md$', r'^tests/test_VIS26_15\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-15\.md$', r'^reports/cycles/VIS-26-15-round-\d+\.json$',
    r'^tests/(test_VIS26(_01|_16|_03|_04|_05|_06|_07)?|test_AI_core_untouched|test_VIS30|test_VIS07|test_VIS17|test_VIS16|'
    r'test_VIS09b|test_VIS09c|test_VIS09e|test_VIS09f|test_VIS11|test_VIS13|test_VIS18|test_VIS19|test_VIS20|'
    r'test_VIS22|test_VIS25|test_VIS27|test_VIS28|test_VIS08a|test_VIS21|test_VIS23|test_VIS24)\.py$',
    # принятые слои вне VIS-26, попавшие в diff от PKG_BASE при сборке пакета (исторические треки)
    r'^(IMPROVEMENT-BACKLOG\.md|docs/PROGRESS\.md)$',
    # VIS-26, пакет 9: лекция 09 (marked-колода) и каскад ре-бейзлайнов
    r'^1\. Дизайн и анализ экспериментов/09\.[^/]+/lecture\.ipynb$', r'^figures/l09/manifest\.json$',
    r'^specs/VIS-26-09\.md$', r'^tests/test_VIS26_09\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-09\.md$', r'^reports/cycles/VIS-26-09-round-\d+\.json$',
    r'^tests/(test_AI_core_untouched|test_VIS07|test_VIS08a|test_VIS09b|test_VIS09c|test_VIS09f|test_VIS11|test_VIS16|test_VIS17|test_VIS18|test_VIS19|test_VIS20|test_VIS21|test_VIS22|test_VIS23|test_VIS24|test_VIS25|test_VIS26|test_VIS27|test_VIS28|test_VIS30)\.py$',
    r'^docs/decisions/(0034-lecture-environment|0047-visual-language|0048-slide-rules|0049-slides-only-layer)\.md$', r'^tests/README\.md$',
    r'^(IMPROVEMENT-BACKLOG\.md|docs/PROGRESS\.md)$',
    # VIS-26, пакет 10: лекция 10 (marked-колода) и каскад ре-бейзлайнов
    r'^specs/VIS-26-10\.md$', r'^tests/test_VIS26_10\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-10\.md$', r'^reports/cycles/VIS-26-10-round-\d+\.json$',
    r'^1\. Дизайн и анализ экспериментов/10\.[^/]+/lecture\.ipynb$', r'^figures/l10/manifest\.json$',
    r'^tests/(test_AI_core_untouched|test_VIS07|test_VIS08a|test_VIS09b|test_VIS09c|test_VIS09f|test_VIS11|test_VIS13|test_VIS16|test_VIS17|test_VIS18|test_VIS19|test_VIS20|test_VIS21|test_VIS22|test_VIS23|test_VIS24|test_VIS25|test_VIS26|test_VIS26_01|test_VIS26_03|test_VIS26_04|test_VIS26_05|test_VIS26_06|test_VIS26_07|test_VIS26_09|test_VIS26_10|test_VIS26_16|test_VIS27|test_VIS28|test_VIS29|test_VIS30|test_ENV06|test_ENV31|test_ENV33|test_ENV40|test_ENV57c|test_ENV67|_facts)\.py$',
    r'^docs/decisions/(0034-lecture-environment|0047-visual-language|0048-slide-rules|0049-slides-only-layer)\.md$', r'^tests/README\.md$',
    r'^(IMPROVEMENT-BACKLOG\.md|docs/PROGRESS\.md)$',

    # VIS-26, пакет 12: лекция 12 (marked-колода, ядро) и каскад ре-бейзлайнов
    r'^specs/VIS-26-12\.md$', r'^tests/test_VIS26_12\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-12\.md$', r'^reports/cycles/VIS-26-12-round-\d+\.json$',
    r'^1\. Дизайн и анализ экспериментов/12\.[^/]+/lecture\.ipynb$', r'^figures/l12/manifest\.json$',
    r'^tests/(test_AI_core_untouched|test_VIS07|test_VIS08a|test_VIS09b|test_VIS09c|test_VIS09f|test_VIS11|test_VIS13|test_VIS16|test_VIS17|test_VIS18|test_VIS19|test_VIS20|test_VIS21|test_VIS22|test_VIS23|test_VIS24|test_VIS25|test_VIS26|test_VIS26_01|test_VIS26_03|test_VIS26_04|test_VIS26_05|test_VIS26_06|test_VIS26_07|test_VIS26_09|test_VIS26_10|test_VIS26_12|test_VIS27|test_VIS28|test_VIS29|test_VIS30|test_ENV06|test_ENV40|test_ENV67|test_ENV31|test_ENV33|test_ENV57c|_facts)\.py$',
    r'^docs/decisions/(0034-lecture-environment|0047-visual-language|0048-slide-rules|0049-slides-only-layer)\.md$', r'^tests/README\.md$',
    # VIS-26, пакет 13: лекция 13 (marked-колода) и каскад ре-бейзлайнов
    r'^specs/VIS-26-13\.md$', r'^tests/test_VIS26_13\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-13\.md$', r'^reports/cycles/VIS-26-13-round-\d+\.json$',
    r'^1\. Дизайн и анализ экспериментов/13\.[^/]+/lecture\.ipynb$', r'^figures/l13/manifest\.json$',
    r'^specs/VIS-26-14\.md$', r'^tests/test_VIS26_14\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-14\.md$', r'^reports/cycles/VIS-26-14-round-\d+\.json$',
    r'^1\. Дизайн и анализ экспериментов/14\.[^/]+/lecture\.ipynb$', r'^figures/l14/manifest\.json$',
    r'^tests/(test_AI_core_untouched|test_VIS07|test_VIS08a|test_VIS09b|test_VIS09c|test_VIS09f|test_VIS11|test_VIS13|test_VIS16|test_VIS17|test_VIS18|test_VIS19|test_VIS20|test_VIS21|test_VIS22|test_VIS23|test_VIS24|test_VIS25|test_VIS26|test_VIS26_01|test_VIS26_03|test_VIS26_04|test_VIS26_05|test_VIS26_06|test_VIS26_07|test_VIS26_09|test_VIS26_10|test_VIS26_12|test_VIS26_13|test_VIS26_14|test_VIS27|test_VIS28|test_VIS29|test_VIS30|test_ENV06|test_ENV40|test_ENV67|test_ENV31|test_ENV33|test_ENV57c|_facts)\.py$',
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


def test_vis196_07_boundaries(built_site):
    """VIS-196.07: дифф от PKG_BASE ('6464642b') ⊆ разрешённых путей §8; ноутбуки других занятий и практики равны
    PKG_BASE; существующие 53 ячейки 07 (cell_type/source/outputs/execution_count/id) байт-в-байт, metadata байт-в-байт
    кроме slideshow у 14 (все slide), прочих меток нет; 19 новых md — ровно {cell_type, metadata{id, slideshow}, source}
    без top-level id; 3 VIS-07-ячейки 07 байт-в-байт и строго цепочкой, metadata == {id}; ENV-67 l07-sources последняя
    и сразу после 57f7a9f9f0ed; TOC 22, чтение 22, ENV-06 группа 07 — 1/2 ([28,29] = aad4cda11bc5, 588eb637ee34);
    figures/l07 изменён только manifest.json; замороженные области не тронуты; assert'ы ре-бейзлайн-узлов не
    уменьшены; слой и мастер не ослаблены; test_VIS07.py::vis19_problems для 07 зелёный; служебные/тяжёлые/code/
    фигурные/VIS-07 без лишних меток."""
    FOREIGN = ('docs/design/course-presentation.docx', 'docs/design/course-presentation.md', 'docs/design/course-presentation.pdf')
    VOICE_FOREIGN = ('docs/design/README.md', 'docs/design/voice-defense-service.md')

    def _voice_foreign(p):
        return p.startswith('docs/design/voice-defense/') or p.startswith('research/voice-agent/') or p in VOICE_FOREIGN

    changed = [x for x in _git('diff', '--name-only', PKG_BASE).decode('utf-8').splitlines()
               if x and x not in FOREIGN and not _voice_foreign(x)]
    outside = sorted(x for x in changed if not any(re.match(rx, x) for rx in ALLOWED_DIFF_RX))
    assert outside == [], f'дифф пакета 7 вне разрешённых путей §8: {outside}'
    nb07_rel = NB07.relative_to(ROOT).as_posix()
    changed_lec = [x for x in _git('diff', '--name-only', PKG_BASE, '--', '1. Дизайн и анализ экспериментов')
                   .decode('utf-8').splitlines() if x]
    nb09_rel = next(COURSE.glob('09*/lecture.ipynb')).relative_to(ROOT).as_posix()
    nb12_rel = next(COURSE.glob('12*/lecture.ipynb')).relative_to(ROOT).as_posix()
    nb13_rel = next(COURSE.glob('13*/lecture.ipynb')).relative_to(ROOT).as_posix()
    nb14_rel = next(COURSE.glob('14*/lecture.ipynb')).relative_to(ROOT).as_posix()
    nb15_rel = next(COURSE.glob('15*/lecture.ipynb')).relative_to(ROOT).as_posix()
    nb11_rel = next(COURSE.glob('11*/lecture.ipynb')).relative_to(ROOT).as_posix()  # VIS-26, пакет 11
    nb10_rel = next(COURSE.glob('10*/lecture.ipynb')).relative_to(ROOT).as_posix()
    nb08_rel = next(COURSE.glob('08*/lecture.ipynb')).relative_to(ROOT).as_posix()
    assert changed_lec == sorted([nb08_rel, nb07_rel, nb09_rel, nb10_rel, nb12_rel, nb13_rel, nb14_rel, nb15_rel, nb11_rel, next(COURSE.glob('17*/lecture.ipynb')).relative_to(ROOT).as_posix(), next(COURSE.glob('01*/lecture.ipynb')).relative_to(ROOT).as_posix(), next(COURSE.glob('02*/lecture.ipynb')).relative_to(ROOT).as_posix(), next(COURSE.glob('04*/lecture.ipynb')).relative_to(ROOT).as_posix()]), f'тронуты другие занятия: {changed_lec}'
    assert [x for x in changed_lec if 'practice.ipynb' in x] == []
    assert [x for x in _git('diff', '--name-only', PKG_BASE, '--', 'research').decode('utf-8').splitlines()
            if x and not x.startswith('research/voice-agent/')] == []
    assert [x for x in _git('diff', '--name-only', PKG_BASE, '--', 'docs/design').decode('utf-8').splitlines()
            if x and not x.startswith('docs/design/course-presentation.') and not _voice_foreign(x)] == []
    assert _git('diff', '--name-only', PKG_BASE, '--', 'tests/test_B13h.py').decode('utf-8').strip() == ''
    nb = _nb()
    base = _base_nb()
    cur = _base_cells(nb)
    assert len(cur) == 53 and len(base['cells']) == 53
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
    assert len(new_cells) == 19
    for c in new_cells:
        cid = _cell_id(c)
        assert set(c) == {'cell_type', 'metadata', 'source'}, sorted(set(c))
        assert c['cell_type'] == 'markdown'
        assert set(c['metadata']) == {'id', 'slideshow'} and c['metadata']['slideshow'] == \
            {'slide_type': NEW_KINDS[cid], 'only': True}
        assert 'id' not in c
        assert not re.search(r'^\s{0,3}#{1,6}\s', _src(c), re.M)
    # VIS-07: 3 ячейки строго цепочкой после c8628ac1d141, metadata == {id}, без top-level id, source байт-в-байт базе
    ids = [_cell_id(c) for c in nb['cells']]
    i0 = ids.index(VIS07_ANCHOR)
    assert ids[i0 + 1:i0 + 4] == VIS07_CHAIN, ids[i0:i0 + 5]
    for cid in VIS07_CHAIN:
        h = _by_id(nb['cells'], cid)
        assert h is not None and h.get('metadata') == {'id': cid} and 'id' not in h, cid
        b = _by_id(base['cells'], cid)
        assert b is not None and h == b, cid
    for cid in tuple(SERVICE_IDS) + tuple(HEAVY_IDS) + tuple(VIS07_CHAIN) + CODE_IDS:
        by = _by_id(nb['cells'], cid)
        assert by is not None and (by.get('metadata') or {}).get('slideshow') is None, cid
    for c in nb['cells']:
        if c.get('cell_type') == 'code':
            assert (c.get('metadata') or {}).get('slideshow') is None, _cell_id(c)
    assert ids[-1] == 'l07-sources' and ids[-2] == '57f7a9f9f0ed'
    # TOC 22, чтение 22, ENV-06 группа 07 — 1/2 ([28,29])
    build = _mod('env_build_vis26_07_196', ROOT / 'env' / 'build.py')
    data = build.build_lesson_data(copy.deepcopy(nb), type('L', (), {'id': 'x', 'slug': 'x'})())
    assert len(data['slides']) == BASE_READING
    m26 = _m26()
    assert len(m26._blocks(data)) == BASE_TOC and len(m26._required(data, 'l07')) == 20
    assert [s['title'] for s in data['deck']['slides']] == TITLES
    assert len(data['deck']['slides']) == 21
    assert len(data['cells']) == 72
    grp = data.get('groups') or []
    assert len(grp) == 1 and grp[0].get('id') == 'g1' and grp[0].get('cells') == [28, 29], grp
    by_i = {c['i']: c for c in data['cells']}
    assert by_i[28]['id'] == 'aad4cda11bc5' and by_i[29]['id'] == '588eb637ee34'
    # figures/l07: только manifest.json
    actual_changed = {x for x in _git('diff', '--name-only', PKG_BASE, '--', 'figures/l07')
                      .decode('utf-8').splitlines() if x}
    assert actual_changed == {'figures/l07/manifest.json'}, sorted(actual_changed)
    cur_man = json.loads((FIG / 'l07' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l07/manifest.json').decode('utf-8'))
    assert _manifest_07_problems(cur_man, base_man) == []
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
    assert set(tests_changed) <= set(REBASE_NODES_07), sorted(set(tests_changed) - set(REBASE_NODES_07))
    # assert'ы ре-бейзлайн-узлов не уменьшены
    for rel in REBASE_NODES_07:
        cur_txt = (ROOT / rel).read_text(encoding='utf-8', errors='replace') if (ROOT / rel).is_file() else ''
        base_txt = _git('show', f'{PKG_BASE}:{rel}').decode('utf-8', 'replace')
        if base_txt:
            assert len(re.findall(r'\bassert\b', cur_txt)) >= len(re.findall(r'\bassert\b', base_txt)), rel
    # test_VIS07.py::vis19_problems для 07 зелёный (узкая правка §7.6)
    v07 = _mod('vis07_for_vis26_07', TESTS / 'test_VIS07.py')
    rel07 = NB07.relative_to(ROOT).as_posix()
    base07 = json.loads(v07._show(v07.BASE, rel07).decode('utf-8'))
    assert v07.vis19_problems(nb, base07, '07') == [], v07.vis19_problems(nb, base07, '07')[:5]
    # слой и мастер не ослаблены
    ai = _mod('ai_vis26_07_196', TESTS / 'test_AI_core_untouched.py')
    assert ai._pinned_vis26_layer_errors(ai.resolve_base()) == []
    assert ai._pinned_vis07_layer_errors(ai.resolve_base()) == []
    assert ai._pinned_vis20_layer_errors(ai.resolve_base()) == []
    assert ai.VIS26_KEYS == ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'] and len(ai.PINNED_EDITS_VIS26['new']) == 303 \
        and len(ai.PINNED_EDITS_VIS26['marks']) == 191
    assert ai.core_files_errors(ai.resolve_base(), ROOT, keys=['07']) == []
    assert m26.VIS26_DONE.get('07') == 'VIS-26' and '07' not in m26.VIS26_DEBT
    assert sum(len(v) for v in m26.VIS26_DEBT.values()) == 0
    assert len(m26.VIS26_DONE) == 17
    mut = copy.deepcopy(data)
    mut['deck']['slides'][19]['title'] = 'чужой титул'
    mut['deck']['slides'][19]['section'] = 'чужой блок'
    assert m26._covered_map(mut, 'l07')['Облако оценок и ошибка знака (S): что отбирает значимость'] is None, \
        'мастер не ловит пропажу покрытия 07'
