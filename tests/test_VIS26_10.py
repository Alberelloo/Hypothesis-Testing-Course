"""VIS-26 пакет 10 — лекция 10 «Futility-анализ»: колода 16 слайдов (2 title + 14 text + 0 columns +
0 hero), 14 новых slides-only markdown-тезисов (vis26-10-*: 5 slide + 9 fragment), 11 меток существующих ячеек (все
slide), 86 ячеек, 25 меток (16 slide + 9 fragment), 0 новых фигур.

Инварианты VIS-193.10…VIS-196.10 (specs/VIS-26-10.md §9). Тест не содержит литерала «slides N» (ENV-181). Чтение 10 не
меняется (VIS-30: текст чтения = базовый ноутбук; тезисы — slides-only слой): 25 слайдов чтения, TOC 26 пунктов
(18 блоков H2/H3 = 15 требуемых + 3 служебных: «Библиотеки», «Функция: …», «Источники»), H4 ×7 — подпункты. Chrome-замер
10 (VIS-194.10, 1280×900): 16 слайдов, over = ∅, SHRUNK_OK_10 = {}, FILL_DEBT_10 = {…}, minNonScript = 20,
bodyClientWidth = 1824, dots 16, «N / 16», blockText == section. Манифест l10 перевыгнан штатно
(`figures/build.py --lesson 10`): изменились только notebook_sha256, cache_key и тайминги interact; фигуры/
кадры/numbers.md/report/baseline/preview — байт-в-байт PKG_BASE."""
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
NB10 = next(COURSE.glob('10*/lecture.ipynb'))
SPEC = ROOT / 'specs' / 'VIS-26-10.md'
PKG_BASE = 'aed606c3'      # HEAD на момент спеки пакета 10 (specs/VIS-26-10.md)

NEW_MD = ['vis26-10-task', 'vis26-10-framework', 'vis26-10-zb', 'vis26-10-cp', 'vis26-10-ppos',
          'vis26-10-beta', 'vis26-10-errors', 'vis26-10-methods', 'vis26-10-asn', 'vis26-10-powerloss',
          'vis26-10-practice', 'vis26-10-summary', 'vis26-10-when', 'vis26-10-passed']
AFTER = {'vis26-10-task': 'md-004', 'vis26-10-framework': 'KxeDEYOiFFG0', 'vis26-10-zb': 'md-005',
         'vis26-10-cp': 'md-008', 'vis26-10-ppos': 'md-016', 'vis26-10-beta': 'md-018',
         'vis26-10-errors': 'md-026', 'vis26-10-methods': 'md-032', 'vis26-10-asn': 'md-heatmap-intro',
         'vis26-10-powerloss': 'md-powerloss-intro', 'vis26-10-practice': 'md-031',
         'vis26-10-summary': '2b4affdb', 'vis26-10-when': 'vis26-10-practice', 'vis26-10-passed': 'md-037'}
NEW_KINDS = {'vis26-10-task': 'fragment', 'vis26-10-framework': 'fragment', 'vis26-10-zb': 'slide',
             'vis26-10-cp': 'slide', 'vis26-10-ppos': 'slide', 'vis26-10-beta': 'fragment',
             'vis26-10-errors': 'fragment', 'vis26-10-methods': 'fragment', 'vis26-10-asn': 'fragment',
             'vis26-10-powerloss': 'fragment', 'vis26-10-practice': 'fragment', 'vis26-10-summary': 'fragment',
             'vis26-10-when': 'slide', 'vis26-10-passed': 'slide'}
LEADS = {'vis26-10-zb': '1.1. $Z$ и $B$ значения', 'vis26-10-cp': '1.2. Conditional Power (CP)',
         'vis26-10-ppos': '1.3. Predictive Power (PPoS)', 'vis26-10-when': '4.1 Когда смотреть',
         'vis26-10-passed': 'Что мы прошли'}
OLD_MARKS = {'md-000': 'slide', 'md-001': 'slide', 'md-004': 'slide', 'KxeDEYOiFFG0': 'slide', 'md-018': 'slide',
             'md-026': 'slide', 'md-032': 'slide', 'md-heatmap-intro': 'slide', 'md-powerloss-intro': 'slide',
             'ddce9e4c': 'slide', '2b4affdb': 'slide'}
NUM_SOURCES = {'0.10': 14, '1.1': 11, '1.2': 14, '1.3': 29, '1.9': 53, '100%': 52, '15': 68, '19': 47,
               '2.3%': 61, '24.5': 64, '30': 68, '30%': 68, '4.1': 68, '40.8%': 52, '5%': 52, '5.0%': 61,
               '50%': 68, '58.5%': 52, '58.9%': 47, '74.3%': 52, '94.1%': 47}
TITLES = ['10. Futility-анализ', 'План занятия', '0. Постановка задачи', '1. Математическая разработка подхода',
          '1.1. $Z$ и $B$ значения', '1.2. Conditional Power (CP)', '1.3. Predictive Power (PPoS)',
          '1.4. $\\beta$-spending', '2. Влияние futility на ошибки I и II рода', '3. Сравнение всех методов',
          '3.2. Насколько страшно ошибиться с $\\theta$: карта экономии ASN', '3.3. Цена ошибки: падение мощности',
          '4. Практические рекомендации', '4.1 Когда смотреть', '5. Итоги', 'Что мы прошли']
LAYOUTS = ['title', 'title'] + ['text'] * 14
SECTIONS = ['10. Futility-анализ', 'План занятия', '0. Постановка задачи', '1. Математическая разработка подхода',
            '1. Математическая разработка подхода', '1. Математическая разработка подхода',
            '1. Математическая разработка подхода', '1. Математическая разработка подхода',
            '2. Влияние futility на ошибки I и II рода', '3. Сравнение всех методов', '3. Сравнение всех методов',
            '3. Сравнение всех методов', '4. Практические рекомендации', '4. Практические рекомендации',
            '5. Итоги', '5. Итоги']
TC = [19, 358, 397, 426, 293, 369, 338, 536, 1174, 564, 424, 378, 739, 557, 549, 511]
FRAGMENTS = [0, 0, 1, 1, 0, 0, 0, 1, 1, 1, 1, 1, 1, 0, 1, 0]
FIGS = [0] * 16
CARDS = {0: ['md-000'], 1: ['md-001'], 2: ['md-004', 'vis26-10-task'], 3: ['KxeDEYOiFFG0', 'vis26-10-framework'],
         4: ['vis26-10-zb'], 5: ['vis26-10-cp'], 6: ['vis26-10-ppos'], 7: ['md-018', 'vis26-10-beta'],
         8: ['md-026', 'vis26-10-errors'], 9: ['md-032', 'vis26-10-methods'],
         10: ['md-heatmap-intro', 'vis26-10-asn'], 11: ['md-powerloss-intro', 'vis26-10-powerloss'],
         12: ['ddce9e4c', 'vis26-10-practice'], 13: ['vis26-10-when'], 14: ['2b4affdb', 'vis26-10-summary'],
         15: ['vis26-10-passed']}
COVER_SLIDES = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15]
# Chrome-замер 10 (1280×900, site_out/vis26-10-shots/tester-browser-facts.json): 12 не-title слайдов с fill < 0,5;
# минимум 0.297 на слайде 2; авто-ужатия нет. Пилотные реестры 02/16 НЕ расширяются.
FILL_DEBT_10 = frozenset({2, 3, 4, 5, 6, 7, 9, 10, 11, 13, 14, 15})
FILL_MIN_10 = 0.297
FILL_MIN_SLIDES_10 = frozenset({2})
SHRUNK_OK_10 = {}
SHRUNK_TITLE_10 = {}
SPEC_SHA = {
    'vis26-10-task': '81f76913506b846f95c47fc81d025eddb32ad6ebb62c772592ddb529425a3b5a',
    'vis26-10-framework': '572f314f844f35439ccb2e55657883d063d8b94b269e302dda99ce3af8d6a81e',
    'vis26-10-zb': '9f9c06396bd97fa3e915d87cdd058db0ecf755ccf85947bb9a74ff85e788017b',
    'vis26-10-cp': 'ff59c0d7061d4084690814ec89dcc72cf7d4876dbf8387bcec6653c22cdb8591',
    'vis26-10-ppos': 'e54f554cda73437c09166323b7306fc8339b944d30ecab2ce8f984567b5d3125',
    'vis26-10-beta': '71b881aa7bf622b68782ed923cb238ff08cabb31f01ec71e1d37e9b1a1685ab5',
    'vis26-10-errors': '7cdd70aff1735cf5024eab59f0cf63546c90eb541cbee3f3eae4c6c56d31caab',
    'vis26-10-methods': '7409589ffff8da12a3487bbeb08fbecbe9673fd2743eb1b90a836e9f4474b34c',
    'vis26-10-asn': '693dd7264edf84ceb19da2977bf87d9b8f6f81b057ce06acc16c976886121a12',
    'vis26-10-powerloss': '02a1afc86fd0b442b81bd44aaa24f6ec24dc3b2c68756d6f6cb22343db58b640',
    'vis26-10-practice': 'c1ba5cedf4f7c54d805ebc7a3ab8c6e31e7119636d9277e0df3e91636c2d0853',
    'vis26-10-summary': '8348b08e43f83da924138aece8a9c8a3e7436e631df48bb80693bff4c57d60a1',
    'vis26-10-when': '2b98f7a4f5f86af4701a3e095091b211f8a913a329bc98bbc96197c2d1474f07',
    'vis26-10-passed': '3b9dd5101fd806c0ef19e45e2cbad7a63b49f0c8b7f5acf3900ccc0a7057e3ae',
}
NEW_MD_TC = {'vis26-10-task': 377, 'vis26-10-framework': 390, 'vis26-10-zb': 293, 'vis26-10-cp': 369,
             'vis26-10-ppos': 338, 'vis26-10-beta': 522, 'vis26-10-errors': 489, 'vis26-10-methods': 539,
             'vis26-10-asn': 369, 'vis26-10-powerloss': 344, 'vis26-10-practice': 711,
             'vis26-10-summary': 541, 'vis26-10-when': 557, 'vis26-10-passed': 511}
NEW_TC = NEW_MD_TC
OLD_SHA10 = '2a1a24bdd9269c1b56ea66790a2273af40b92481c5651fc9da3fd0da0b416d24'
OLD_CACHE10 = '440f213561994a0f5480a9eb7bf29788d4fee95e93c67cdfe2e501e36ea64e73'
NEW_SHA10 = '18f29d346d707599f268f9cbcd0e2f8a35f957b07cc36c0e0120504639cee939'
NEW_CACHE10 = 'bf1b3d2d1a0e16f647375a956b5a484d1d1d19f2c2c4d5c5a174fd712a9a7fb7'
TOOL_SHA = '732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458'
EXCLUDED_TOKENS = {'0', '1', '2', '3', '4', '5', '6'}
TOKEN_RX = re.compile(r'(?<![\w.,])[−+-]?\d+(?:[ \u00a0]\d{3})*(?:[.,]\d+)?%?')
BASE_READING = 25
BASE_TOC = 26
BASE_BLOCKS = 18
REPORT_SHA = '2e74d42657238f8b9ccac02fd93370f7ef4564370ca83b363f948d66cbd6e9f7'
PREVIEW_SHA = 'c1191e8bb83960e192fd40ff61d58c1391b1f973494b89bfeec9b8fc560d4a51'
REPORT_FP = 'e65132cd7c1277b73207080f0adebe4aaa624534897d397e02cb6851e3b7dc6e'
BASELINE_SHA = 'b4bd6b8c638b79b4baf894ef0d85021537e1bd4997c899a3f71461a76460f07f'

SERVICE_IDS = ('Ta74aL4VNdpM', 'b14-func-md', 'l10-sources')
HEAVY_IDS = ('md-005', 'md-008', 'md-016', 'md-031', 'md-037')
HEADER_IDS = {'md-001', 'md-004', 'KxeDEYOiFFG0', 'md-018', 'md-026', 'md-032', 'md-heatmap-intro',
              'md-powerloss-intro', 'ddce9e4c', '2b4affdb'}
TITLE_NEW_SLIDES = {4: 'vis26-10-zb', 5: 'vis26-10-cp', 6: 'vis26-10-ppos', 13: 'vis26-10-when',
                    15: 'vis26-10-passed'}
CODE_IDS = ('code-002', 'b15-fast', 'code-002-plot', 'code-003', 'code-006', 'DmA-O1l-PSmw', 'code-009',
            'code-010', 'Av2rA3xrM_tL', 'b14-func', 'b14-demo', 'b14-check', 'b14-plot', '8b4ToC1BUr4u',
            'l10-recursion-steps', 'code-019', 'code-021', 'code-inflation', 'code-027', 'code-inflation-check',
            'code-023', 'code-025-def', 'code-025', 'code-028', 'code-029', 'code-033', 'code-033-derived',
            'code-034', 'code-035', 'code-sweep-plot', 'code-heatmap', 'code-powerloss-heatmap')


def _src(c):
    s = c.get('source', '')
    return ''.join(s) if isinstance(s, list) else (s or '')


def _cell_id(c):
    return (c.get('metadata') or {}).get('id') or c.get('id')


def _by_id(cells, cid):
    return next((c for c in cells if _cell_id(c) == cid), None)


def _nb():
    return json.loads(NB10.read_text(encoding='utf-8'))


def _git_bytes(rev, rel):
    r = subprocess.run(['git', 'show', f'{rev}:{rel}'], cwd=ROOT, capture_output=True)
    return r.stdout if r.returncode == 0 else None


def _git_text(rev, rel):
    raw = _git_bytes(rev, rel)
    return raw.decode('utf-8') if raw is not None else None


def _base_nb():
    raw = _git_bytes(PKG_BASE, NB10.relative_to(ROOT).as_posix())
    assert raw, 'нет снимка ноутбука 10 на PKG_BASE'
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
    return _mod('vis26_master_for_10', TESTS / 'test_VIS26.py')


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
    pat = re.compile(r"^`(vis26-10-[a-z0-9-]+)` \((?:fragment|slide); after `([^`]+)`\):\n```markdown\n(.*?)\n```",
                     re.M | re.S)
    return {m.group(1): (m.group(3), m.group(2)) for m in pat.finditer(sec)}


def _build_data(nb):
    build = _mod('env_build_vis26_10_src', ROOT / 'env' / 'build.py')
    return build.build_lesson_data(nb, type('L', (), {'id': 'x', 'slug': 'x'})())


def _build_data_full(nb, tmp_path):
    """In-memory модель сборки l10 с фигурами и interact из манифеста (как `_build_lesson`): layout/фигуры/hero те же,
    что в собранном сайте. Используется в детекторах VIS-193.10: на неизменённом ноутбуке `_vis193_10_problems` == []."""
    build = _mod('env_build_vis26_10_src2', ROOT / 'env' / 'build.py')
    lesson = SimpleNamespace(id='x', slug='l10', number='10', notebook=NB10)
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


def _man_files_10(m):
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


# ---------------------------------------------------------------- VIS-193.10: покрытие 10

def _vis193_10_problems(datas, manifest, m26):
    """Пакетная проверка колоды 10: мастер `_vis26_problems` + состав §3 + запрет служебных/тяжёлых заголовков и
    посторонних фигур/code в колоде."""
    d = datas['l10']
    problems = list(m26._vis26_problems(datas, manifest))
    if len(m26._blocks(d)) != 18:
        problems.append(f'TOC 10: блоков {len(m26._blocks(d))} != 18')
    if len(m26._required(d, 'l10')) != 15:
        problems.append(f'требуемых блоков 10: {len(m26._required(d, "l10"))} != 15')
    slides = (d.get('deck') or {}).get('slides') or []
    if len(slides) != 16:
        problems.append(f'слайдов 10: {len(slides)} != 16')
    if [s['title'] for s in slides] != TITLES:
        problems.append('титулы слайдов != §3')
    if [s['layout'] for s in slides] != LAYOUTS:
        problems.append('layouts слайдов != §3')
    if [s['section'] for s in slides] != SECTIONS:
        problems.append('sections слайдов != §3')
    if len({s['section'] for s in slides}) != 8:
        problems.append('уникальных секций != 8')
    if any(s.get('layout_error') for s in slides):
        problems.append('есть layout_error')
    by_i = {c['i']: c for c in d['cells']}
    deck_ids = {by_i[i].get('id') for s in slides for i in (s.get('cells') or []) if i in by_i}
    for cid in SERVICE_IDS:
        if cid in deck_ids:
            problems.append(f'служебная {cid} не должна входить в колоду 10')
    for cid in HEAVY_IDS:
        if cid in deck_ids:
            problems.append(f'тяжёлый/особый заголовок {cid} не должен входить в колоду 10')
    fig_ids = sorted(by_i[i].get('id') for s in slides for i in (s.get('cells') or [])
                     if (by_i.get(i, {}).get('figures') or by_i.get(i, {}).get('interact')))
    if fig_ids != []:
        problems.append(f'фигурные/interact-ячейки в колоде 10 != []: {fig_ids}')
    code_ids = sorted(by_i[i].get('id') for s in slides for i in (s.get('cells') or [])
                      if by_i.get(i, {}).get('type') == 'code')
    if code_ids != []:
        problems.append(f'code-ячейки в колоде 10 != []: {code_ids}')
    for n, want in CARDS.items():
        if n >= len(slides):
            continue
        got = [by_i[i].get('id') for i in slides[n]['cells'] if i in by_i]
        if got != want:
            problems.append(f'слайд {n}: cells {got} != {want}')
    cov = m26._covered_map(d, 'l10')
    if [cov[t] for _, t in m26._required(d, 'l10')] != COVER_SLIDES:
        problems.append(f'покрытие 10 не совпадает с §2: {[cov[t] for _, t in m26._required(d, "l10")]}')
    if len(slides) == 16:
        if slides[0]['title'] != '10. Futility-анализ':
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


def test_vis193_10_coverage_and_deck(built_site, tmp_path):
    """VIS-193.10: 10 — колода marked/draft=false, 16 слайдов §3 (2 title + 14 text + 0 columns + 0 hero), 8 секций,
    титул 0 == H1; TOC 26 пунктов (18 блоков H2/H3 = 15 требуемых + 3 служ.: i=2, 23, 71; H1 1 + H2 9 + H3 9 + H4 7),
    покрытие 15/15; служебные и «тяжёлые»/особые заголовки не в колоде; фигур/code в колоде нет; `_vis26_problems` и
    `_vis193_10_problems` пусты. Детекторы (in-memory пересборка с фигурами/кадрами манифеста — на неизменённом
    ноутбуке `_vis193_10_problems` == []): пропажа слайдов 1/4/10/12/15, переименование title/секции, ATX в видимой md
    (TOC 19), метка служебной Ta74aL4VNdpM / тяжёлой md-005, снятие метки md-001/2b4affdb, перестановка vis26-10-when —
    красные."""
    m26 = _m26()
    _, manifest, datas = m26._env(built_site)
    d = datas['l10']
    assert d['deck']['split'] == 'marked' and d['deck']['draft'] is False
    slides = d['deck']['slides']
    assert len(slides) == 16
    assert [s['n'] for s in slides] == list(range(16))
    assert [s['title'] for s in slides] == TITLES
    assert [s['layout'] for s in slides] == LAYOUTS
    assert [s['section'] for s in slides] == SECTIONS
    assert Counter(s['layout'] for s in slides) == {'title': 2, 'text': 14}
    assert len({s['section'] for s in slides}) == 8
    assert slides[0]['title'] == '10. Futility-анализ'
    assert not any(s.get('layout_error') for s in slides)
    blocks = m26._blocks(d)
    assert len(blocks) == 18
    env40 = _mod('env40_for_vis26_10', TESTS / 'test_ENV40.py')
    toc = env40.toc_entries(d, None)
    assert len(toc) == 26 and Counter(e['level'] for e in toc) == {1: 1, 2: 9, 3: 9, 4: 7}, \
        (len(toc), dict(Counter(e['level'] for e in toc)))
    req = m26._required(d, 'l10')
    assert len(req) == 15
    service = sorted(b['text'] for b in blocks if m26._is_service(b['text'], 'l10'))
    assert service == sorted(['Библиотеки', 'Функция: решение о futility по своему логу', 'Источники'])
    bi = {b['i']: b['text'] for b in blocks}
    # индексы — живые (после вставок 14 slides-only ячеек)
    assert bi[1] == 'План занятия'
    assert bi[8] == '0. Постановка задачи'
    assert bi[11] == '1. Математическая разработка подхода'
    assert bi[13] == '1.1. $Z$ и $B$ значения'
    assert bi[17] == '1.2. Conditional Power (CP)'
    assert bi[33] == '1.3. Predictive Power (PPoS)'
    assert bi[36] == '1.4. $\\beta$-spending'
    assert bi[52] == '2. Влияние futility на ошибки I и II рода'
    assert bi[56] == '3. Сравнение всех методов'
    assert bi[67] == '3.2. Насколько страшно ошибиться с $\\theta$: карта экономии ASN'
    assert bi[71] == '3.3. Цена ошибки: падение мощности'
    assert bi[77] == '4. Практические рекомендации'
    assert bi[78] == '4.1 Когда смотреть'
    assert bi[81] == '5. Итоги'
    assert bi[83] == 'Что мы прошли'
    assert bi[2] == 'Библиотеки' and bi[27].startswith('Функция:') and bi[85] == 'Источники'
    cov = m26._covered_map(d, 'l10')
    assert [cov[t] for _, t in req] == COVER_SLIDES
    assert all(v is not None for v in cov.values())
    assert m26._vis26_problems(datas, manifest) == []
    assert _vis193_10_problems(datas, manifest, m26) == []
    for n, name in [(0, '10. Futility-анализ'), (1, 'План занятия'), (2, '0. Постановка задачи'),
                    (3, '1. Математическая разработка подхода'), (4, '1. Математическая разработка подхода'),
                    (5, '1. Математическая разработка подхода'), (6, '1. Математическая разработка подхода'),
                    (7, '1. Математическая разработка подхода'), (8, '2. Влияние futility на ошибки I и II рода'),
                    (9, '3. Сравнение всех методов'), (10, '3. Сравнение всех методов'),
                    (11, '3. Сравнение всех методов'), (12, '4. Практические рекомендации'),
                    (13, '4. Практические рекомендации'), (14, '5. Итоги'), (15, '5. Итоги')]:
        assert slides[n]['section'] == name, n
    by_i = {c['i']: c for c in d['cells']}
    assert [by_i[i].get('id') for i in slides[0]['cells']] == ['md-000']
    assert [by_i[i].get('id') for i in slides[1]['cells']] == ['md-001']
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
    mut0['l10'] = base_full
    assert _vis193_10_problems(mut0, manifest, m26) == [], \
        'in-memory модель с фигурами/кадрами не совпадает с собранной колодой 10 — детекторы ниже были бы вакуумными'
    assert [s['layout'] for s in base_full['deck']['slides']] == LAYOUTS
    for n in (1, 4, 10, 12, 15):
        mut = copy.deepcopy(datas)
        mut['l10']['deck']['slides'].pop(n)
        if n != 12:   # слайд 12: блок «4. …» остаётся покрыт section слайда 13 → ловит пакетная проверка
            assert m26._vis26_problems(mut, manifest), f'пропажа слайда {n} 10 не поймана мастером'
        assert _vis193_10_problems(mut, manifest, m26), f'пропажа слайда {n} 10 не поймана пакетной проверкой'
    mut = copy.deepcopy(datas)
    mut['l10']['deck']['slides'][3]['title'] = 'чужой титул'
    assert _vis193_10_problems(mut, manifest, m26), 'переименование title не поймано'
    mut = copy.deepcopy(datas)
    mut['l10']['deck']['slides'][3]['section'] = 'чужая секция'
    assert _vis193_10_problems(mut, manifest, m26), 'переименование section не поймано'
    # ATX в видимой markdown-ячейке вне колоды → TOC 19 (only-ячейки чтению не видны)
    nbm = copy.deepcopy(_nb())
    c = next(x for x in nbm['cells'] if x.get('cell_type') == 'markdown'
             and not (x.get('metadata') or {}).get('slideshow')
             and not ''.join(x.get('source', [])).lstrip().startswith('#'))
    c['source'] = ['### Лишний блок\n', '\n'] + list(c['source'])
    data_m = _build_data_full(nbm, tmp_path)
    assert len(m26._blocks(data_m)) == 19, 'новый ATX не увеличил TOC 10 до 19'
    mut = copy.deepcopy(datas)
    mut['l10'] = data_m
    assert 'TOC 10: блоков 19 != 18' in _vis193_10_problems(mut, manifest, m26), \
        'новый H3 (TOC 19) у DONE 10 не пойман'
    # пометить служебную Ta74aL4VNdpM / тяжёлую md-005 → в колоде лишний слайд → красный
    for cid in ('Ta74aL4VNdpM', 'md-005'):
        nbm = copy.deepcopy(_nb())
        cc = _by_id(nbm['cells'], cid)
        cc.setdefault('metadata', {})['slideshow'] = {'slide_type': 'slide'}
        data_m = _build_data_full(nbm, tmp_path)
        assert len(data_m['deck']['slides']) == 17, (cid, len(data_m['deck']['slides']))
        mut = copy.deepcopy(datas)
        mut['l10'] = data_m
        assert _vis193_10_problems(mut, manifest, m26), f'метка {cid} 10 не поймана'
    # снять slide с md-001 / 2b4affdb → покрытие потеряно / композиция красная
    for cid in ('md-001', '2b4affdb'):
        nbm = copy.deepcopy(_nb())
        _by_id(nbm['cells'], cid)['metadata'].pop('slideshow', None)
        data_m = _build_data_full(nbm, tmp_path)
        assert len(data_m['deck']['slides']) == 15, (cid, len(data_m['deck']['slides']))
        mut = copy.deepcopy(datas)
        mut['l10'] = data_m
        assert _vis193_10_problems(mut, manifest, m26), f'снятие slide с {cid} не поймано'
    # переставить новый md-слайд 13 (vis26-10-when) в другую позицию → красный
    nbm = copy.deepcopy(_nb())
    cs = nbm['cells']
    i = next(k for k, c in enumerate(cs) if _cell_id(c) == 'vis26-10-when')
    cell = cs.pop(i)
    j = next(k for k, c in enumerate(cs) if _cell_id(c) == 'l10-sources')
    cs.insert(j, cell)
    data_m = _build_data_full(nbm, tmp_path)
    mut = copy.deepcopy(datas)
    mut['l10'] = data_m
    assert _vis193_10_problems(mut, manifest, m26), 'перестановка vis26-10-when не поймана'


# ---------------------------------------------------------------- VIS-194.10: тексты, численность, фигуры

def _vis194_10_problems(nb, build):
    problems = []
    cells = nb['cells']
    if len(cells) != 86:
        problems.append(f'ячеек {len(cells)} != 86')
    ids = [_cell_id(c) for c in cells if _cell_id(c)]
    if len(ids) != 86 or len(set(ids)) != 86:
        problems.append(f'id {len(ids)}/{len(set(ids))} != 86 уникальных')
    base = _base_cells(nb)
    if len(base) != 72:
        problems.append(f'базовых ячеек {len(base)} != 72')
    marked = [c for c in cells if (c.get('metadata') or {}).get('slideshow')]
    if len(marked) != 25:
        problems.append(f'меток {len(marked)} != 25')
    kinds = Counter((c.get('metadata') or {})['slideshow'].get('slide_type') for c in marked)
    if dict(kinds) != {'slide': 16, 'fragment': 9}:
        problems.append(f'метки {dict(kinds)} != 16 slide + 9 fragment')
    new_cells = [c for c in cells if _cell_id(c) in NEW_MD]
    if len(new_cells) != 14:
        problems.append(f'новых md-ячеек {len(new_cells)} != 14')
    marked_base = [c for c in marked if _cell_id(c) not in NEW_MD]
    if len(marked_base) != 11:
        problems.append(f'помеченных существующих {len(marked_base)} != 11')
    if sum(1 for c in new_cells if (c.get('metadata') or {}).get('slideshow', {}).get('only') is True) != 14:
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
    if len(NUM_SOURCES) != 21:
        problems.append(f'NUM_SOURCES: токенов {len(NUM_SOURCES)} != 21')
    for tok, idx in NUM_SOURCES.items():
        if _num_norm(tok) not in _base_text(idx, nb):
            problems.append(f'число {tok!r} не подтверждено источником c{idx}')
        if tok not in toks:
            problems.append(f'токен {tok!r} из NUM_SOURCES не встречается в тезисах')
    extra = sorted(toks - set(NUM_SOURCES) - EXCLUDED_TOKENS)
    if extra:
        problems.append(f'числовые токены без источника: {extra}')
    return problems


def _manifest_10_problems(cur, old):
    """Манифест l10 после перевыгонки: только sha/cache + тайминги interact; содержимое (figures, имена, sha,
    plotly-кадры, tool/requirements/docker) == PKG_BASE; переименований нет."""
    problems = []
    if len(cur['figures']) != 3 or len(cur['interact']) != 3:
        problems.append(f'l10: figures/interact {len(cur.get("figures", []))}/{len(cur.get("interact", []))} != 3/3')
        return problems
    if cur['tool_sha256'] != old['tool_sha256'] or cur['tool_sha256'] != TOOL_SHA:
        problems.append('l10: tool_sha256 изменился')
    for k in ('requirements_sha256', 'docker_image_id'):
        if cur[k] != old[k]:
            problems.append(f'l10: {k} изменился')
    if cur['figures'] != old['figures']:
        problems.append('l10: figures изменились (переименований/новых фигур быть не должно)')
    if _strip_t(cur['interact']) != _strip_t(old['interact']):
        problems.append('l10: interact изменились сверх таймингов')
    if sorted(_man_files_10(cur)) != sorted(_man_files_10(old)):
        problems.append('l10: набор имён файлов изменился')
    return problems


def test_194_10_texts_composition_figures(built_site):
    """VIS-194.10: 16 слайдов §3 (title/layout/tc/frag/cells/figs/section; hero == []); 86 ячеек, 86 id, 25 меток
    (16 slide + 9 fragment; 11 существующих + 14 новых md), 72 + 14; 14 тезисов == §4 (sha/tc/bold-лид у slide,
    пункты 3–5, без ATX, якорь after); NUM_SOURCES 21 токен подтверждён source+outputs базовых ячеек, лишних нет;
    новых фигур нет (манифест l10: 3 figures / 3 interact, содержимое == PKG_BASE, переименований нет); static-файлы +
    plotly-кадры + numbers.md + report + baseline + preview байт-в-байт PKG_BASE. Детекторы: подмена числа/тезиса,
    удаление пункта, 6 пунктов, ATX, лишняя/снятая метка, сдвинутый якорь, чужая sha — красные."""
    m26 = _m26()
    viz = _mod('viz_vis26_10_194', TESTS / 'test_VIZ_figures.py')
    _, _manifest, datas = m26._env(built_site)
    d = datas['l10']
    slides = d['deck']['slides']
    by_i = {c['i']: c for c in d['cells']}
    assert len(slides) == 16
    assert [s['text_chars'] for s in slides] == TC
    assert [s['fragments'] for s in slides] == FRAGMENTS
    assert [s['figures'] for s in slides] == FIGS
    assert [s['title'] for s in slides] == TITLES
    assert [s['layout'] for s in slides] == LAYOUTS
    assert [s['section'] for s in slides] == SECTIONS
    assert len(d['cells']) == 86
    for n, ids_ in CARDS.items():
        got = [by_i[i].get('id') for i in slides[n]['cells']]
        assert got == ids_, (n, got)
    heroes = [(s['n'], next(by_i[i]['id'] for i in s['cells'] if by_i[i].get('figures')))
              for s in slides if s['layout'] == 'hero']
    assert heroes == []
    build = _mod('env_build_vis26_10_194', ROOT / 'env' / 'build.py')
    for s in slides:
        md = [by_i[i].get('source') or '' for i in s['cells'] if by_i[i].get('type') == 'markdown']
        assert sum(build._text_chars(x) for x in md) == s['text_chars'], s['n']
    nb = _nb()
    got = _vis194_10_problems(nb, build)
    assert got == [], got[:12]
    man = json.loads((FIG / 'l10' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l10/manifest.json').decode('utf-8'))
    assert _manifest_10_problems(man, base_man) == [], _manifest_10_problems(man, base_man)[:5]
    assert sorted(f['cell'] for f in man['figures']) == sorted(f['cell'] for f in base_man['figures'])
    for f in man['figures']:
        assert f['cell'] not in NEW_MD
        for side_key in ('light', 'dark'):
            rel = f'figures/l10/{f[side_key]}'
            cur_b = (ROOT / rel).read_bytes()
            assert hashlib.sha256(cur_b).hexdigest() == f[f'{side_key}_sha256'], rel
            assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    for name in sorted(set(_man_files_10(base_man))):
        rel = f'figures/l10/{name}'
        cur_b = (ROOT / rel).read_bytes()
        assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    assert (ROOT / 'figures/l10/numbers.md').read_bytes() == \
        _git_bytes(PKG_BASE, 'figures/l10/numbers.md'), 'figures/l10/numbers.md: не байт-в-байт PKG_BASE'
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
    c = _by_id(mut['cells'], 'vis26-10-methods')
    c['source'] = [x.replace('74.3%', '74.4%') for x in c['source']]
    assert c['source'] != _by_id(nb['cells'], 'vis26-10-methods')['source']
    assert _vis194_10_problems(mut, build), 'подмена числа тезиса не поймана'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-10-task')
    c['source'] = c['source'][:2] + c['source'][3:]
    assert _vis194_10_problems(mut, build), 'удаление пункта не поймано'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-10-task')
    c['source'] = c['source'][:-1] + ['- шестой пункт\n', c['source'][-1]]
    assert _vis194_10_problems(mut, build), '6 пунктов (>5) не поймано'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-10-zb')
    c['source'] = ['### Зачем\n', '\n'] + list(c['source'])
    assert _vis194_10_problems(mut, build), 'ATX-заголовок в новой md не пойман'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'Ta74aL4VNdpM').setdefault('metadata', {})['slideshow'] = {'slide_type': 'slide'}
    assert _vis194_10_problems(mut, build), 'лишняя метка (Ta74aL4VNdpM) не поймана'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'md-001')['metadata'].pop('slideshow', None)
    assert _vis194_10_problems(mut, build), 'снятая метка (md-001) не поймана'
    mut = copy.deepcopy(nb)
    cs = mut['cells']
    i = next(k for k, c in enumerate(cs) if _cell_id(c) == 'vis26-10-task')
    cs[i], cs[i - 1] = cs[i - 1], cs[i]
    assert _vis194_10_problems(mut, build), 'сдвиг якоря vis26-10-task не пойман'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'vis26-10-methods')['metadata']['id'] = 'vis26-10-m'
    assert _vis194_10_problems(mut, build), 'подмена id не поймана'


# ---------------------------------------------------------------- VIS-194.10 (Chrome): замер 10

@pytest.fixture(scope='module')
def facts26_10(built_site):
    """Chrome-замер 10 (16 слайдов, 1280×900): факты страницы `_PAGE_JS` test_VIS19 (как facts26_09)."""
    v19 = _mod('vis19_for_vis26_10', TESTS / 'test_VIS19.py')
    env26 = pytest.importorskip('test_ENV26')
    if not env26._find_browser():
        pytest.skip('нет headless-браузера')
    env_dir, _manifest, _datas = _m26()._env(built_site)
    facts = {}
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            for n in range(16):
                v19._open_slide(env26, cdp, origin, 'l10', n)
                facts[str(n)] = env26._evaluate(cdp, v19._PAGE_JS)
    out = ROOT / 'site_out' / 'vis26-10-shots'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'tester-browser-facts.json').write_text(json.dumps(facts, ensure_ascii=False), encoding='utf-8')
    return facts


def test_vis194_10_browser_fill_overflow(built_site, facts26_10):
    """VIS-194.10 (Chrome 16 слайдов, 1280×900): порог fill.min_ratio = 0,5 не понижен; fill < 0,5 у не-title —
    ровно FILL_DEBT_10 (по факту замера, минимум FILL_MIN_10); авто-ужатия нет (SHRUNK_OK_10 == {}, body 32px,
    title 48px); переполнений/горизонтального скролла нет (`_page_contract_problems` == []); minNonScript = 20;
    bodyClientWidth = 1824; точки 16, «N / 16», block-label == section; hero нет; пилотные реестры 02/16 не расширены."""
    tokens = json.loads((ROOT / 'design' / 'tokens.json').read_text(encoding='utf-8'))
    assert tokens['slide']['fill']['min_ratio'] == 0.5, 'порог fill.min_ratio понижен'
    v19 = _mod('vis19_for_vis26_10_det', TESTS / 'test_VIS19.py')
    facts = facts26_10
    assert len(facts) == 16, len(facts)
    assert Counter(f['layout'] for f in facts.values()) == {'title': 2, 'text': 14}
    assert v19._page_contract_problems({'l10': facts}, tokens, tokens['slide']['font']['min']) == []
    got_fill = {int(k) for k, f in facts.items()
                if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
    assert got_fill == set(FILL_DEBT_10), sorted(got_fill)
    fills = {int(k): f['fill'] for k, f in facts.items() if f['layout'] != 'title'}
    assert round(min(fills.values()), 3) == FILL_MIN_10, min(fills.values())
    assert {k for k, v in fills.items() if round(v, 3) == FILL_MIN_10} == set(FILL_MIN_SLIDES_10)
    shrunk = {int(k): f['bodyVar'] for k, f in facts.items() if f['bodyVar'] != '32px'}
    assert shrunk == SHRUNK_OK_10, shrunk
    for k in SHRUNK_OK_10:
        assert facts[str(k)]['titleVar'] == SHRUNK_TITLE_10[k], k
    assert {f['bodyVar'] for f in facts.values()} == {'32px'}
    assert {f['titleVar'] for f in facts.values()} == {'48px'}
    assert min(f['minNonScript'] for f in facts.values()) == 20
    assert {f['bodyClientWidth'] for f in facts.values()} == {1824}
    _env_dir, _manifest, datas = _m26()._env(built_site)
    for n in range(16):
        f = facts[str(n)]
        assert f['dots'] == 16 and f['numText'] == f'{n + 1} / 16', (n, f.get('dots'), f.get('numText'))
        assert f['blockText'] == datas['l10']['deck']['slides'][n]['section'], n
    assert sum(1 for f in facts.values() if f['layout'] == 'hero') == 0
    # пилотные реестры 02/16 не расширены
    assert set(v19.FILL_BASELINE) == {'l02', 'l16'} and set(v19.SHRUNK_OK) == {'l02', 'l16'}
    assert set(v19.FIGURE_TEXT_DEBT) == {'l02', 'l16'}
    # детекторы: рост долга, новое сжатие, переполнение — красные
    mut = copy.deepcopy(facts)
    mut['8']['fill'] = 0.49       # слайд 8 (text) вне FILL_DEBT_10 — рост долга
    grown = {int(k) for k, f in mut.items()
             if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
    assert grown != set(FILL_DEBT_10), 'рост fill-долга вне FILL_DEBT_10 не пойман'
    mut = copy.deepcopy(facts)
    mut['6']['bodyVar'] = '28px'
    assert {int(k): f['bodyVar'] for k, f in mut.items() if f['bodyVar'] != '32px'} != SHRUNK_OK_10, \
        'новое сжатие не поймано'
    mut = copy.deepcopy(facts)
    mut['6']['indicator'] = True
    assert v19._page_contract_problems({'l10': mut}, tokens, tokens['slide']['font']['min']), \
        'переполнение слайда не поймано'


# ---------------------------------------------------------------- VIS-195.10: производство 10

def _vis195_10_problems(nb, ai):
    problems = []
    cells = nb['cells']
    ids = [_cell_id(c) for c in cells if _cell_id(c)]
    if len(cells) != 86 or len(ids) != 86 or len(set(ids)) != 86:
        problems.append(f'ячеек/id {len(cells)}/{len(ids)}/{len(set(ids))} != 86/86/86')
    base = _base_cells(nb)
    if len(base) != 72:
        problems.append(f'базовых ячеек {len(base)} != 72')
    marked = [c for c in cells if (c.get('metadata') or {}).get('slideshow')]
    if len(marked) != 25:
        problems.append(f'меток {len(marked)} != 25')
    if Counter((c.get('metadata') or {})['slideshow'].get('slide_type') for c in marked) != {'slide': 16, 'fragment': 9}:
        problems.append('метки не 16 slide + 9 fragment')
    for cid, kind in OLD_MARKS.items():
        c = _by_id(cells, cid)
        if c is None or (c.get('metadata') or {}).get('slideshow') != {'slide_type': kind}:
            problems.append(f'{cid}: метка != {kind}')
    ins = {cid for _, cid in ai.PINNED_EDITS_VIS26['new']}
    if not set(NEW_MD) <= ins or not ins <= set(ai.INSERTED_CELL_IDS):
        problems.append('новые id VIS-26 (10) не в INSERTED_CELL_IDS')
    if ai.VIS26_KEYS != ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17']:
        problems.append(f'VIS26_KEYS {ai.VIS26_KEYS} != [01, 16, 03, 04, 05, 06, 07, 09, 10]')
    if len(ai.PINNED_EDITS_VIS26['marks']) != 191 or len(ai.PINNED_EDITS_VIS26['new']) != 303 \
            or ai.PINNED_EDITS_VIS26['cells'] != {}:
        problems.append('слой VIS-26 не 0 cells / 129 marks / 165 new')
    if {k for k, _ in ai.PINNED_EDITS_VIS26['marks']} != {'01', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'}:
        problems.append('marks VIS-26 должны быть у 01, 03, 04, 05, 06, 07, 09 и 10')
    if {k for k, _ in ai.PINNED_EDITS_VIS26['new']} != {'01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'}:
        problems.append('new VIS-26 должны быть у 01, 16, 03, 04, 05, 06, 07, 09 и 10')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['marks'].items() if k == '10') != 11:
        problems.append('меток 10 в слое != 11')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['new'].items() if k == '10') != 14:
        problems.append('новых 10 в слое != 14')
    marks_by = Counter(k for k, _ in ai.PINNED_EDITS_VIS26['marks'])
    if dict(marks_by) != {'01': 24, '03': 21, '04': 13, '05': 19, '06': 18, '07': 14, '08': 9, '09': 9, '10': 11, '11': 5, '12': 8, '13': 10, '14': 11, '15': 8, '17': 11}:
        problems.append(f'слой VIS-26: marks по занятиям {dict(marks_by)} != 24+21+13+19+18+14+9+11')
    new_by = Counter(k for k, _ in ai.PINNED_EDITS_VIS26['new'])
    if dict(new_by) != {'01': 28, '16': 2, '03': 25, '04': 22, '05': 21, '06': 25, '07': 19, '08': 30, '09': 9, '10': 14, '11': 15, '12': 9, '13': 17, '14': 18, '15': 17, '17': 32}:
        problems.append(f'слой VIS-26: new по занятиям {dict(new_by)} != 28/2/25/22/21/25/19/9/14')
    types_by = Counter(r['cell_type'] for r in ai.PINNED_EDITS_VIS26['new'].values())
    if dict(types_by) != {'markdown': 300, 'code': 3}:
        problems.append(f'слой VIS-26: new по типам {dict(types_by)} != 162 markdown + 3 code')
    if ai._pinned_vis26_layer_errors(ai.resolve_base()) != []:
        problems.append(f'слой VIS-26 красный: {ai._pinned_vis26_layer_errors(ai.resolve_base())[:3]}')
    if ai._pinned_vis26_new_cell_errors('t', '10', nb, ai._pinned_vis26_new_cells('10')) != []:
        problems.append('новые ячейки 10 не проходят _pinned_vis26_new_cell_errors')
    for cid in NEW_MD:
        rec = ai.PINNED_EDITS_VIS26['new'].get(('10', cid))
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
        rec = ai.PINNED_EDITS_VIS26['marks'].get(('10', rid))
        if rec is None or rec.get('slideshow') != {'slide_type': kind}:
            problems.append(f'{rid}: метка слоя VIS-26 не {kind}')
    return problems


def test_vis195_10_production(built_site):
    """VIS-195.10: 86 ячеек, 86 id, 25 меток (16 slide + 9 fragment; 11 существующих + 14 новых md); слой VIS-26:
    keys ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'], cells {}, marks 137 (…+11 у 10), new 174 (…+14 md у 10),
    `_pinned_vis26_layer_errors` == [], `core_files_errors(10)` == []; манифест l10: 3 figures / 3 interact,
    `_verify_lesson` == [], notebook_sha256 == sha ноутбука (новый), cache_key сходится (новый), tool/requirements/
    docker прежние; static-файлы + plotly-кадры + numbers.md + report + baseline + preview байт-в-байт PKG_BASE;
    ADR 0047 рев. 27, 0034 рев. 20, 0048 + VIS-26 пакет 10; отчёт 212/206/6/35/400/25/1262, aspect 140/375;
    allowlist 509; tests/README обновлён. Детекторы: подмена sha тезиса/манифеста/ревизии — красные."""
    import _facts
    import allowlist_registry as reg
    ai = _mod('ai_vis26_10', TESTS / 'test_AI_core_untouched.py')
    figbuild = _mod('fig_build_vis26_10', FIG / 'build.py')
    viz = _mod('viz_vis26_10', TESTS / 'test_VIZ_figures.py')
    nb = _nb()
    base = _base_nb()
    got = _vis195_10_problems(nb, ai)
    assert got == [], got[:12]
    cur_old = _base_cells(nb)
    assert len(cur_old) == 72 and len(base['cells']) == 72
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
    man = json.loads((FIG / 'l10' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l10/manifest.json').decode('utf-8'))
    assert _manifest_10_problems(man, base_man) == [], _manifest_10_problems(man, base_man)[:5]
    assert man['tool_sha256'] == TOOL_SHA and man['tool_sha256'] == _facts.tool_sha()
    nb_sha = hashlib.sha256(NB10.read_bytes()).hexdigest()
    assert nb_sha == NEW_SHA10 and nb_sha != OLD_SHA10 and man['notebook_sha256'] == nb_sha
    assert man['requirements_sha256'] == base_man['requirements_sha256']
    assert man['docker_image_id'] == base_man['docker_image_id']
    key = figbuild._cache_key(man['notebook_sha256'], man['requirements_sha256'], man['tool_sha256'],
                              man['docker_image_id'])
    assert man['cache_key'] == key and man['cache_key'] == NEW_CACHE10 and man['cache_key'] != OLD_CACHE10 \
        == base_man['cache_key']
    assert figbuild._manifest_ok(FIG / 'l10' / 'manifest.json', key)
    assert figbuild._verify_lesson('l10', figbuild._find_lesson('l10'), FIG / 'l10') == []
    diff = sorted(k for k in set(man) | set(base_man) if man.get(k) != base_man.get(k))
    assert {'cache_key', 'notebook_sha256'} <= set(diff) <= {'cache_key', 'notebook_sha256', 'interact'}, diff
    for name in sorted(set(_man_files_10(man))):
        rel = f'figures/l10/{name}'
        cur_b = (ROOT / rel).read_bytes()
        assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    assert (ROOT / 'figures/l10/numbers.md').read_bytes() == \
        _git_bytes(PKG_BASE, 'figures/l10/numbers.md'), 'figures/l10/numbers.md: не байт-в-байт PKG_BASE'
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
    for tok in ('VIS-26, пакет 10', '16 слайдов', '86 ячеек', '25 меток', '14 новых md', '493', '142/306/26/19',
                'героев 19', 'VIS-26 marks 191 / new 303'):
        assert tok in d8, f'ADR 0047 D8: нет «{tok}»'
    d31 = adr34.split('### D3.1', 1)[1].split('### D4', 1)[0]
    for tok in ('VIS-26, пакет 10', '16 слайдов', '86 ячеек', '25 меток', '14 новых md', '493', '142/306/26/19',
                '8 секций', 'не ядро'):
        assert tok in d31, f'ADR 0034 D3.1: нет «{tok}»'
    for tok in ('VIS-26, пакет 10', 'VIS-193.10', 'VIS-196.10', 'FILL_DEBT_10', '16 слайдов', '86 ячеек',
                'SHRUNK_OK_10', '142/306/26/19', 'slides-only'):
        assert tok in adr48, f'ADR 0048: нет «{tok}»'
    env01 = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    assert reg.registry_problems(env01) == [] and reg.block_problems(env01, 'VIS-26') == []
    assert len(reg.flatten(reg.BLOCKS)) == 509   # VIS-21: +4 rx (блок VIS-21 перед VIS-18)
    readme = (TESTS / 'README.md').read_text(encoding='utf-8')
    assert 'test_VIS26_10.py' in readme and 'VIS-26, пакет 10' in readme
    # --- детекторы
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-10-cp')
    c['source'] = [x.replace('0.10', '0.11') for x in c['source']]
    assert _vis195_10_problems(mut, ai), 'подмена sha нового тезиса (10) не поймана'
    ai2 = _mod('ai_vis26_10_b', TESTS / 'test_AI_core_untouched.py')
    ai2.PINNED_EDITS_VIS26['new'][('10', 'vis26-10-methods')]['sha256'] = '0' * 64
    assert ai2._pinned_vis26_layer_errors(ai2.resolve_base()), 'подмена sha записи VIS-26 (10) не поймана'
    ai3 = _mod('ai_vis26_10_c', TESTS / 'test_AI_core_untouched.py')
    ai3.INSERTED_CELL_IDS = frozenset(x for x in ai3.INSERTED_CELL_IDS if x != 'vis26-10-zb')
    assert ai3._pinned_vis26_layer_errors(ai3.resolve_base()), 'удаление id 10 из INSERTED_CELL_IDS не поймано'
    bad = copy.deepcopy(man)
    bad['notebook_sha256'] = '0' * 64
    assert bad['cache_key'] != figbuild._cache_key(bad['notebook_sha256'], bad['requirements_sha256'],
                                                   bad['tool_sha256'], bad['docker_image_id']), \
        'подмена notebook_sha256 манифеста l10 не поймана'
    tmp = ROOT / 'site_out' / 'vis26-10-shots' / 'tmp'
    tmp.mkdir(parents=True, exist_ok=True)
    p = tmp / 'manifest-bad.json'
    p.write_text(json.dumps(bad), encoding='utf-8')
    assert not figbuild._manifest_ok(p, bad.get('cache_key') or ''), 'подмена notebook_sha256 манифеста не поймана'
    bad = copy.deepcopy(man)
    bad['cache_key'] = '0' * 64
    assert not figbuild._manifest_ok(FIG / 'l10' / 'manifest.json', bad['cache_key']), 'STALE cache_key не пойман'
    assert _facts.adr_revision_of(adr47.replace('ревизия 34', 'ревизия 28', 1)) == 28
    assert _facts.adr_revision_of(adr34.replace('ревизия 27', 'ревизия 21', 1)) == 21


# ---------------------------------------------------------------- VIS-196.10: границы 10

REBASE_NODES_10 = [
    'tests/test_VIS26_08.py', 'tests/test_VIS26_11.py', 'tests/test_VIS136.py',
    'tests/test_AI_core_untouched.py', 'tests/test_VIS26.py', 'tests/test_VIS26_01.py', 'tests/test_VIS26_16.py',
    'tests/test_VIS26_03.py', 'tests/test_VIS26_04.py', 'tests/test_VIS26_05.py', 'tests/test_VIS26_06.py',
    'tests/test_VIS26_07.py', 'tests/test_VIS26_09.py', 'tests/test_VIS26_10.py', 'tests/test_VIS30.py',
    'tests/test_VIS09b.py', 'tests/test_VIS09c.py', 'tests/test_VIS09d.py', 'tests/test_VIS09e.py',
    'tests/test_VIS09f.py', 'tests/test_VIS11.py', 'tests/test_VIS13.py', 'tests/test_VIS16.py',
    'tests/test_VIS17.py', 'tests/test_VIS18.py', 'tests/test_VIS19.py', 'tests/test_VIS20.py',
    'tests/test_VIS22.py', 'tests/test_VIS25.py', 'tests/test_VIS27.py', 'tests/test_VIS28.py',
    'tests/test_VIS08a.py', 'tests/README.md', 'tests/test_VIS21.py', 'tests/test_VIS23.py',
    'tests/test_VIS24.py', 'tests/test_VIS29.py', 'tests/test_VIS07.py', 'tests/test_ENV06.py',
    'tests/test_ENV40.py', 'tests/test_ENV67.py', 'tests/test_ENV31.py', 'tests/test_ENV33.py',
    'tests/test_ENV57c.py', 'tests/site_build_helper.py', 'tests/_facts.py',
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
    r'^1\. Дизайн и анализ экспериментов/10\.[^/]+/lecture\.ipynb$',
    r'^figures/l10/manifest\.json$',
    r'^specs/VIS-26-10\.md$',
    r'^tests/test_VIS26_10\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-10\.md$',
    r'^reports/cycles/VIS-26-10-round-\d+\.json$',
    r'^tests/README\.md$',
    r'^docs/decisions/(0034-lecture-environment|0047-visual-language|0048-slide-rules|0049-slides-only-layer)\.md$',
    r'^1\. Дизайн и анализ экспериментов/15\.[^/]+/lecture\.ipynb$',
    r'^figures/l15/manifest\.json$',
    r'^specs/VIS-26-15\.md$', r'^tests/test_VIS26_15\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-15\.md$', r'^reports/cycles/VIS-26-15-round-\d+\.json$',
    r'^tests/(test_VIS26(_01|_16|_03|_04|_05|_06|_07|_09|_10)?|test_AI_core_untouched|test_VIS30|test_VIS17|test_VIS16|'
    r'test_VIS09b|test_VIS09c|test_VIS09d|test_VIS09e|test_VIS09f|test_VIS11|test_VIS13|test_VIS18|test_VIS19|test_VIS20|'
    r'test_VIS22|test_VIS25|test_VIS27|test_VIS28|test_VIS08a|test_VIS21|test_VIS23|test_VIS24|test_VIS29|test_VIS07|'
    r'test_ENV06|test_ENV40|test_ENV67|test_ENV31|test_ENV33|test_ENV57c|_facts)\.py$',
    # принятые слои вне VIS-26, попавшие в diff от PKG_BASE при сборке пакета (исторические треки)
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


def test_vis196_10_boundaries(built_site):
    """VIS-196.10: дифф от PKG_BASE ('aed606c3') ⊆ разрешённых путей §8; ноутбуки других занятий и практики равны
    PKG_BASE; существующие 72 ячейки 10 (cell_type/source/outputs/execution_count/id) байт-в-байт, metadata байт-в-байт
    кроме slideshow у 11 (все slide), прочих меток нет; 14 новых md — ровно {cell_type, metadata{id, slideshow}, source}
    без top-level id; l10-sources последняя и md-037 предпоследняя; TOC 26 пунктов (18 блоков), чтение 25,
    групп ENV-06 10 — 8; figures/l10 изменён только manifest.json; замороженные области не тронуты; assert'ы
    ре-бейзлайн-узлов не уменьшены; слой и мастер не ослаблены; служебные/тяжёлые/code/фигурные без лишних меток."""
    FOREIGN = ('docs/design/course-presentation.docx', 'docs/design/course-presentation.md', 'docs/design/course-presentation.pdf')
    VOICE_FOREIGN = ('docs/design/README.md', 'docs/design/voice-defense-service.md')

    def _voice_foreign(p):
        return p.startswith('docs/design/voice-defense/') or p.startswith('research/voice-agent/') or p in VOICE_FOREIGN

    changed = [x for x in _git('diff', '--name-only', PKG_BASE).decode('utf-8').splitlines()
               if x and x not in FOREIGN and not _voice_foreign(x)]
    outside = sorted(x for x in changed if not any(re.match(rx, x) for rx in ALLOWED_DIFF_RX))
    assert outside == [], f'дифф пакета 10 вне разрешённых путей §8: {outside}'
    nb10_rel = NB10.relative_to(ROOT).as_posix()
    nb12_rel = next(COURSE.glob('12*/lecture.ipynb')).relative_to(ROOT).as_posix()
    nb13_rel = next(COURSE.glob('13*/lecture.ipynb')).relative_to(ROOT).as_posix()
    nb14_rel = next(COURSE.glob('14*/lecture.ipynb')).relative_to(ROOT).as_posix()
    nb15_rel = next(COURSE.glob('15*/lecture.ipynb')).relative_to(ROOT).as_posix()
    nb11_rel = next(COURSE.glob('11*/lecture.ipynb')).relative_to(ROOT).as_posix()  # VIS-26, пакет 11
    changed_lec = [x for x in _git('diff', '--name-only', PKG_BASE, '--', '1. Дизайн и анализ экспериментов')
                   .decode('utf-8').splitlines() if x]
    nb08_rel = next(COURSE.glob('08*/lecture.ipynb')).relative_to(ROOT).as_posix()
    assert changed_lec == sorted([nb08_rel, nb10_rel, nb12_rel, nb13_rel, nb14_rel, nb15_rel, nb11_rel, next(COURSE.glob('17*/lecture.ipynb')).relative_to(ROOT).as_posix(), next(COURSE.glob('01*/lecture.ipynb')).relative_to(ROOT).as_posix(), next(COURSE.glob('02*/lecture.ipynb')).relative_to(ROOT).as_posix(), next(COURSE.glob('04*/lecture.ipynb')).relative_to(ROOT).as_posix()]), f'тронуты другие занятия: {changed_lec}'
    assert [x for x in changed_lec if 'practice.ipynb' in x] == []
    assert [x for x in _git('diff', '--name-only', PKG_BASE, '--', 'research').decode('utf-8').splitlines()
            if x and not x.startswith('research/voice-agent/')] == []
    assert [x for x in _git('diff', '--name-only', PKG_BASE, '--', 'docs/design').decode('utf-8').splitlines()
            if x and not x.startswith('docs/design/course-presentation.') and not _voice_foreign(x)] == []
    assert _git('diff', '--name-only', PKG_BASE, '--', 'tests/test_B13h.py').decode('utf-8').strip() == ''
    nb = _nb()
    base = _base_nb()
    cur = _base_cells(nb)
    assert len(cur) == 72 and len(base['cells']) == 72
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
    assert len(new_cells) == 14
    for c in new_cells:
        cid = _cell_id(c)
        assert set(c) == {'cell_type', 'metadata', 'source'}, sorted(set(c))
        assert c['cell_type'] == 'markdown'
        assert set(c['metadata']) == {'id', 'slideshow'} and c['metadata']['slideshow'] == \
            {'slide_type': NEW_KINDS[cid], 'only': True}
        assert 'id' not in c
        assert not re.search(r'^\s{0,3}#{1,6}\s', _src(c), re.M)
    for cid in tuple(SERVICE_IDS) + tuple(HEAVY_IDS) + CODE_IDS:
        by = _by_id(nb['cells'], cid)
        assert by is not None and (by.get('metadata') or {}).get('slideshow') is None, cid
    for c in nb['cells']:
        if c.get('cell_type') == 'code':
            assert (c.get('metadata') or {}).get('slideshow') is None, _cell_id(c)
    ids = [_cell_id(c) for c in nb['cells']]
    assert ids[-1] == 'l10-sources' and ids[-2] == 'vis26-10-passed'
    # TOC 26 пунктов (18 блоков), чтение 25, групп ENV-06 10 — 8
    build = _mod('env_build_vis26_10_196', ROOT / 'env' / 'build.py')
    data = build.build_lesson_data(copy.deepcopy(nb), type('L', (), {'id': 'x', 'slug': 'x'})())
    assert len(data['slides']) == BASE_READING
    m26 = _m26()
    assert len(m26._blocks(data)) == BASE_BLOCKS and len(m26._required(data, 'l10')) == 15
    assert [s['title'] for s in data['deck']['slides']] == TITLES
    assert len(data['deck']['slides']) == 16
    assert len(data['cells']) == 86
    assert len(data.get('groups') or []) == 8, data.get('groups')
    # figures/l10: только manifest.json
    actual_changed = {x for x in _git('diff', '--name-only', PKG_BASE, '--', 'figures/l10')
                      .decode('utf-8').splitlines() if x}
    assert actual_changed == {'figures/l10/manifest.json'}, sorted(actual_changed)
    cur_man = json.loads((FIG / 'l10' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l10/manifest.json').decode('utf-8'))
    assert _manifest_10_problems(cur_man, base_man) == []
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
    assert set(tests_changed) <= set(REBASE_NODES_10), sorted(set(tests_changed) - set(REBASE_NODES_10))
    # assert'ы ре-бейзлайн-узлов не уменьшены
    for rel in REBASE_NODES_10:
        cur_txt = (ROOT / rel).read_text(encoding='utf-8', errors='replace') if (ROOT / rel).is_file() else ''
        base_txt = _git('show', f'{PKG_BASE}:{rel}').decode('utf-8', 'replace')
        if base_txt:
            assert len(re.findall(r'\bassert\b', cur_txt)) >= len(re.findall(r'\bassert\b', base_txt)), rel
    # слой и мастер не ослаблены
    ai = _mod('ai_vis26_10_196', TESTS / 'test_AI_core_untouched.py')
    assert ai._pinned_vis26_layer_errors(ai.resolve_base()) == []
    assert ai._pinned_vis07_layer_errors(ai.resolve_base()) == []
    assert ai._pinned_vis20_layer_errors(ai.resolve_base()) == []
    assert ai.VIS26_KEYS == ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'] \
        and len(ai.PINNED_EDITS_VIS26['new']) == 303 and len(ai.PINNED_EDITS_VIS26['marks']) == 191
    assert m26.VIS26_DONE.get('10') == 'VIS-26' and '10' not in m26.VIS26_DEBT
    assert sum(len(v) for v in m26.VIS26_DEBT.values()) == 0
    assert len(m26.VIS26_DONE) == 17
    mut = copy.deepcopy(data)
    mut['deck']['slides'][4]['title'] = 'чужой титул'
    mut['deck']['slides'][4]['section'] = 'чужой блок'
    assert m26._covered_map(mut, 'l10')['1.1. $Z$ и $B$ значения'] is None, \
        'мастер не ловит пропажу покрытия 10'
