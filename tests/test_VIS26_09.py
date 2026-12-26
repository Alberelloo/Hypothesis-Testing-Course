"""VIS-26 пакет 9 — лекция 09 «Последовательное тестирование»: колода 11 слайдов (2 title + 9 text + 0 columns +
0 hero), 9 новых slides-only markdown-тезисов (vis26-09-*: 2 slide + 7 fragment), 9 меток существующих ячеек (все
slide), 63 ячейки, 18 меток (11 slide + 7 fragment), 0 новых фигур.

Инварианты VIS-193.09…VIS-196.09 (specs/VIS-26-09.md §9). Тест не содержит литерала «slides N» (ENV-181). Чтение 09 не
меняется (VIS-30: текст чтения = базовый ноутбук; тезисы — slides-only слой): 17 слайдов чтения, TOC 17 пунктов
(12 блоков H2/H3 = 10 требуемых + 2 служебных: «Библиотеки», «Источники»), H4 «Реализация» ×4 — подпункты. Chrome-замер
09 (VIS-194.09, 1280×900): 11 слайдов, over = ∅, SHRUNK_OK_09 = {}, FILL_DEBT_09 = {1, 2, 3, 4, 5}, min fill 0.405
(слайд 1), minNonScript = 20, bodyClientWidth = 1824, dots 11, «N / 11», blockText == section. Манифест l09 перевыгнан
штатно (`figures/build.py --lesson 09`): изменились только notebook_sha256, cache_key и тайминги interact; фигуры/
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
NB09 = next(COURSE.glob('09*/lecture.ipynb'))
SPEC = ROOT / 'specs' / 'VIS-26-09.md'
PKG_BASE = '402dcfd7'      # HEAD на момент спеки пакета 9 (specs/VIS-26-09.md)

NEW_MD = ['vis26-09-peeking', 'vis26-09-sprt', 'vis26-09-msprt', 'vis26-09-avi', 'vis26-09-gst',
          'vis26-09-compare', 'vis26-09-reserve', 'vis26-09-after-stop', 'vis26-09-boundary']
AFTER = {'vis26-09-peeking': 'p1', 'vis26-09-sprt': 'jTiXZj9S-GOe', 'vis26-09-msprt': 'xnWs3F8PDugw',
         'vis26-09-avi': 'VWN78B9nD0Gx', 'vis26-09-gst': 'ox8OoxVXD34A', 'vis26-09-compare': '8MWTeIhdD7yw',
         'vis26-09-reserve': 'b16-reserve-md', 'vis26-09-after-stop': 'b16-after-stop-md',
         'vis26-09-boundary': 'l09-boundary-intro'}
NEW_KINDS = {'vis26-09-peeking': 'fragment', 'vis26-09-sprt': 'fragment', 'vis26-09-msprt': 'fragment',
             'vis26-09-avi': 'fragment', 'vis26-09-gst': 'fragment', 'vis26-09-compare': 'fragment',
             'vis26-09-reserve': 'slide', 'vis26-09-after-stop': 'slide', 'vis26-09-boundary': 'fragment'}
LEADS = {'vis26-09-reserve': 'Запас выборки и отчёт после остановки',
         'vis26-09-after-stop': 'Что отчитывать после остановки'}
OLD_MARKS = {'OlgXEQP1rjhC': 'slide', 'p1': 'slide', 'jTiXZj9S-GOe': 'slide', 'xnWs3F8PDugw': 'slide',
             'VWN78B9nD0Gx': 'slide', 'ox8OoxVXD34A': 'slide', '8MWTeIhdD7yw': 'slide',
             'l09-boundary-intro': 'slide', 'b16-conclusion': 'slide'}
NUM_SOURCES = {'0.000': 50, '0.001': 41, '0.008': 41, '0.025': 41, '0.049': 41, '0.05': 25, '0.050': 41,
               '0.151': 25, '0.194': 50, '0.195': 5, '0.211': 25, '0.38': 5, '0.473': 41, '0.5': 50,
               '0.531': 5, '0.698': 41, '0.7': 50, '0.700': 44, '0.777': 41, '0.780': 44, '0.799': 41,
               '0.8': 50, '0.801': 44, '0.802': 44, '0.867': 41, '07': 46, '1.056': 44, '1.126': 47,
               '1.254': 44, '1.297': 47, '1.824': 47, '10': 40, '10%': 40, '100': 5, '100 000': 25,
               '100.0%': 50, '1000': 5, '12%': 16, '1471': 16, '17%': 37, '20 000': 5, '20%': 16,
               '20.0%': 50, '20.8%': 48, '2015': 19, '30.0%': 50, '3532': 44, '37': 17, '3731': 44,
               '4.7%': 17, '4431': 44, '5 000': 25, '5%': 16, '50.0%': 50, '50.1%': 50, '54%': 17,
               '61': 36, '680': 16, '69.199%': 41, '75.487%': 41, '75.5%': 50, '8': 37, '80%': 40,
               '82.4%': 48, '83.9%': 50, '929': 16, '93.8%': 48, '95%': 48, '98.3%': 48, '99.9%': 48}
TITLES = ['09. Последовательное тестирование', 'Проблема подглядывания', 'Sequential Probability Ratio Test',
          'Mixture Sequential Probability Ratio Test', 'Always Valid Inference', 'Group Sequential Testing',
          'Сравнение подходов', 'Запас выборки и отчёт после остановки', 'Что отчитывать после остановки',
          'Траектория статистики и граница остановки: одна выборка, разные правила', 'Заключение']
LAYOUTS = ['title'] + ['text'] * 9 + ['title']
SECTIONS = ['09. Последовательное тестирование', 'Проблема подглядывания', 'Sequential Probability Ratio Test',
            'Mixture Sequential Probability Ratio Test', 'Always Valid Inference', 'Group Sequential Testing',
            'Сравнение подходов', 'Сравнение подходов', 'Сравнение подходов', 'Сравнение подходов', 'Заключение']
TC = [503, 598, 577, 507, 538, 618, 793, 658, 864, 1282, 747]
FRAGMENTS = [0, 1, 1, 1, 1, 1, 1, 0, 0, 1, 0]
FIGS = [0] * 11
CARDS = {0: ['OlgXEQP1rjhC'], 1: ['p1', 'vis26-09-peeking'], 2: ['jTiXZj9S-GOe', 'vis26-09-sprt'],
         3: ['xnWs3F8PDugw', 'vis26-09-msprt'], 4: ['VWN78B9nD0Gx', 'vis26-09-avi'],
         5: ['ox8OoxVXD34A', 'vis26-09-gst'], 6: ['8MWTeIhdD7yw', 'vis26-09-compare'], 7: ['vis26-09-reserve'],
         8: ['vis26-09-after-stop'], 9: ['l09-boundary-intro', 'vis26-09-boundary'], 10: ['b16-conclusion']}
COVER_SLIDES = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
# Chrome-замер 09 (1280×900, site_out/vis26-09-shots/tester-browser-facts.json): долг стиля VIS-26 пакета 9 —
# 5 не-title слайдов с fill < 0,5; минимум 0.405 на слайде 1; авто-ужатия нет. Пилотные реестры 02/16 НЕ расширяются.
FILL_DEBT_09 = frozenset({1, 2, 3, 4, 5})
FILL_MIN_09 = 0.405
FILL_MIN_SLIDES_09 = frozenset({1})
SHRUNK_OK_09 = {}
SHRUNK_TITLE_09 = {}
SPEC_SHA = {
    'vis26-09-peeking': '301716da15bc2a1ab9bf4d06653126a090fd84d48125ac0f54c76049becf05e7',
    'vis26-09-sprt': 'edee2df56e2a8599c195d533c6bd9f8a73c5081b41966a033398d9dd949011fa',
    'vis26-09-msprt': '40a9f570c22d30e25e7343a5c1d163a803c9a8c563279d1ebbe994de69103fd4',
    'vis26-09-avi': 'b8c185f8c5df77ac4d2c68aa5ededc9548e4bcfda34a5afea06fc36dd2941cfe',
    'vis26-09-gst': '99249fc043bc47d1d904aad1e898c66276a3bf7599e6376f1dc1a55457db11ec',
    'vis26-09-compare': 'c60221a2dc0adf154d6a1ab3f331d10de48aaa5d4cfb053b33ef788d46b1de93',
    'vis26-09-reserve': '2b8217c29bdd7d127ce1eb47557be8ccac59ee1ccf45c3da26a3fb2ff2a2d115',
    'vis26-09-after-stop': '6a49a7a17a174af99118a258ca90d9423884078c6abf7ac3959217586494229c',
    'vis26-09-boundary': '8a0533b7ee262708b87bc9cafa6047789cf308f05891cffb78af2c42b356bf4a',
}
NEW_MD_TC = {'vis26-09-peeking': 576, 'vis26-09-sprt': 544, 'vis26-09-msprt': 466, 'vis26-09-avi': 516,
             'vis26-09-gst': 594, 'vis26-09-compare': 775, 'vis26-09-reserve': 658,
             'vis26-09-after-stop': 864, 'vis26-09-boundary': 642}
NEW_TC = NEW_MD_TC
OLD_SHA09 = '0cd7233b17196ae17c74a0dc9586e513650daa4307ecca222c135f2720d02726'
OLD_CACHE09 = '076f3496800b9698427e9ec3f3de50abc6de7eed68825710172d274a6c53f0f8'
NEW_SHA09 = 'e57473eb4972b97b2a441574f0a3105d4aa7b6bc9873503c423cc01d1644611d'
NEW_CACHE09 = '08d670332f8ee1b8329cc28b800c4fbe6bae472b589919972b1db9e35add347f'
TOOL_SHA = '732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458'
EXCLUDED_TOKENS = {'0', '1', '2', '3', '4', '5', '6'}
TOKEN_RX = re.compile(r'(?<![\w.,])[−+-]?\d+(?:[ \u00a0]\d{3})*(?:[.,]\d+)?%?')
BASE_READING = 17
BASE_TOC = 17
BASE_BLOCKS = 12
REPORT_SHA = '2e74d42657238f8b9ccac02fd93370f7ef4564370ca83b363f948d66cbd6e9f7'
PREVIEW_SHA = 'c1191e8bb83960e192fd40ff61d58c1391b1f973494b89bfeec9b8fc560d4a51'
REPORT_FP = 'e65132cd7c1277b73207080f0adebe4aaa624534897d397e02cb6851e3b7dc6e'
BASELINE_SHA = 'b4bd6b8c638b79b4baf894ef0d85021537e1bd4997c899a3f71461a76460f07f'

SERVICE_IDS = ('2KrY1cUtOPUB', 'l09-sources')
# «тяжёлые»/особые заголовки, не входящие в колоду: покрыты новыми md-слайдами (заголовок = bold-лид)
HEAVY_IDS = ('b16-reserve-md', 'b16-after-stop-md')
HEADER_IDS = {'p1', 'jTiXZj9S-GOe', 'xnWs3F8PDugw', 'VWN78B9nD0Gx', 'ox8OoxVXD34A', '8MWTeIhdD7yw',
              'l09-boundary-intro', 'b16-conclusion'}
TITLE_NEW_SLIDES = {7: 'vis26-09-reserve', 8: 'vis26-09-after-stop'}
CODE_IDS = ('FHq11_UjOQJi', 'gen005', 'gen007', 'SY-4Cth72bUE', 'gen015', '-wL1R8qQluQs', '4xAzz9_sozIG',
            'TwqqpRb125sI', 'T2ArvFTq1WZA', 'gen034', 'gen036', 'gen039', 'b16-reserve-code', 'b16-after-stop-code',
            'l09-boundary')


def _src(c):
    s = c.get('source', '')
    return ''.join(s) if isinstance(s, list) else (s or '')


def _cell_id(c):
    return (c.get('metadata') or {}).get('id') or c.get('id')


def _by_id(cells, cid):
    return next((c for c in cells if _cell_id(c) == cid), None)


def _nb():
    return json.loads(NB09.read_text(encoding='utf-8'))


def _git_bytes(rev, rel):
    r = subprocess.run(['git', 'show', f'{rev}:{rel}'], cwd=ROOT, capture_output=True)
    return r.stdout if r.returncode == 0 else None


def _git_text(rev, rel):
    raw = _git_bytes(rev, rel)
    return raw.decode('utf-8') if raw is not None else None


def _base_nb():
    raw = _git_bytes(PKG_BASE, NB09.relative_to(ROOT).as_posix())
    assert raw, 'нет снимка ноутбука 09 на PKG_BASE'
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
    return _mod('vis26_master_for_09', TESTS / 'test_VIS26.py')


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
    pat = re.compile(r"^`(vis26-09-[a-z0-9-]+)` \((?:fragment|slide); after `([^`]+)`\):\n```markdown\n(.*?)\n```",
                     re.M | re.S)
    return {m.group(1): (m.group(3), m.group(2)) for m in pat.finditer(sec)}


def _build_data(nb):
    build = _mod('env_build_vis26_09_src', ROOT / 'env' / 'build.py')
    return build.build_lesson_data(nb, type('L', (), {'id': 'x', 'slug': 'x'})())


def _build_data_full(nb, tmp_path):
    """In-memory модель сборки l09 с фигурами и interact из манифеста (как `_build_lesson`): layout/фигуры/hero те же,
    что в собранном сайте. Используется в детекторах VIS-193.09: на неизменённом ноутбуке `_vis193_09_problems` == []."""
    build = _mod('env_build_vis26_09_src2', ROOT / 'env' / 'build.py')
    lesson = SimpleNamespace(id='x', slug='l09', number='09', notebook=NB09)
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


# ---------------------------------------------------------------- VIS-193.09: покрытие 09

def _vis193_09_problems(datas, manifest, m26):
    """Пакетная проверка колоды 09: мастер `_vis26_problems` + состав §3 + запрет служебных/тяжёлых заголовков и
    посторонних фигур/code в колоде."""
    d = datas['l09']
    problems = list(m26._vis26_problems(datas, manifest))
    if len(m26._blocks(d)) != 12:
        problems.append(f'TOC 09: блоков {len(m26._blocks(d))} != 12')
    if len(m26._required(d, 'l09')) != 10:
        problems.append(f'требуемых блоков 09: {len(m26._required(d, "l09"))} != 10')
    slides = (d.get('deck') or {}).get('slides') or []
    if len(slides) != 11:
        problems.append(f'слайдов 09: {len(slides)} != 11')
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
            problems.append(f'служебная {cid} не должна входить в колоду 09')
    for cid in HEAVY_IDS:
        if cid in deck_ids:
            problems.append(f'тяжёлый/особый заголовок {cid} не должен входить в колоду 09')
    fig_ids = sorted(by_i[i].get('id') for s in slides for i in (s.get('cells') or [])
                     if (by_i.get(i, {}).get('figures') or by_i.get(i, {}).get('interact')))
    if fig_ids != []:
        problems.append(f'фигурные/interact-ячейки в колоде 09 != []: {fig_ids}')
    code_ids = sorted(by_i[i].get('id') for s in slides for i in (s.get('cells') or [])
                      if by_i.get(i, {}).get('type') == 'code')
    if code_ids != []:
        problems.append(f'code-ячейки в колоде 09 != []: {code_ids}')
    for n, want in CARDS.items():
        if n >= len(slides):
            continue
        got = [by_i[i].get('id') for i in slides[n]['cells'] if i in by_i]
        if got != want:
            problems.append(f'слайд {n}: cells {got} != {want}')
    cov = m26._covered_map(d, 'l09')
    if [cov[t] for _, t in m26._required(d, 'l09')] != COVER_SLIDES:
        problems.append(f'покрытие 09 не совпадает с §2: {[cov[t] for _, t in m26._required(d, "l09")]}')
    if len(slides) == 11:
        if slides[0]['title'] != '09. Последовательное тестирование':
            problems.append('титул 0 != H1')
        for n, cid in TITLE_NEW_SLIDES.items():
            want_i = next((c['i'] for c in d['cells'] if c.get('id') == cid), -1)
            if slides[n]['cells'] != [want_i]:
                problems.append(f'слайд {n} не ровно {cid}')
            if slides[n]['title'] != LEADS[cid]:
                problems.append(f'слайд {n}: title != bold-лид {cid}')
            if slides[n]['layout'] != 'text':
                problems.append(f'слайд {n}: layout != text')
        if slides[10]['cells'] != [next((c['i'] for c in d['cells'] if c.get('id') == 'b16-conclusion'), -1)]:
            problems.append('слайд 10 не ровно b16-conclusion')
        if slides[10]['layout'] != 'title':
            problems.append('слайд 10 не layout title')
    return problems


def test_vis193_09_coverage_and_deck(built_site, tmp_path):
    """VIS-193.09: 09 — колода marked/draft=false, 11 слайдов §3 (2 title + 9 text + 0 columns + 0 hero), 8 секций,
    титул 0 == H1; TOC 17 пунктов (12 блоков H2/H3 = 10 требуемых + 2 служ.: i=1 и 53; H1 1 + H2 9 + H3 3 + H4 4),
    покрытие 10/10; служебные и «тяжёлые»/особые заголовки не в колоде; фигур/code в колоде нет; `_vis26_problems` и
    `_vis193_09_problems` пусты. Детекторы (in-memory пересборка с фигурами/кадрами манифеста — на неизменённом
    ноутбуке `_vis193_09_problems` == []): пропажа слайдов 1/7/8/10, переименование title/секции, ATX в видимой md
    (TOC 13), метка служебной 2KrY1cUtOPUB / тяжёлой b16-reserve-md, снятие метки p1/b16-conclusion, перестановка
    нового md-слайда — красные."""
    m26 = _m26()
    _, manifest, datas = m26._env(built_site)
    d = datas['l09']
    assert d['deck']['split'] == 'marked' and d['deck']['draft'] is False
    slides = d['deck']['slides']
    assert len(slides) == 11
    assert [s['n'] for s in slides] == list(range(11))
    assert [s['title'] for s in slides] == TITLES
    assert [s['layout'] for s in slides] == LAYOUTS
    assert [s['section'] for s in slides] == SECTIONS
    assert Counter(s['layout'] for s in slides) == {'title': 2, 'text': 9}
    assert len({s['section'] for s in slides}) == 8
    assert slides[0]['title'] == '09. Последовательное тестирование'
    assert not any(s.get('layout_error') for s in slides)
    blocks = m26._blocks(d)
    assert len(blocks) == 12
    env40 = _mod('env40_for_vis26_09', TESTS / 'test_ENV40.py')
    toc = env40.toc_entries(d, None)
    assert len(toc) == 17 and Counter(e['level'] for e in toc) == {1: 1, 2: 9, 3: 3, 4: 4}, \
        (len(toc), dict(Counter(e['level'] for e in toc)))
    req = m26._required(d, 'l09')
    assert len(req) == 10
    service = sorted(b['text'] for b in blocks if m26._is_service(b['text'], 'l09'))
    assert service == sorted(['Библиотеки', 'Источники'])
    bi = {b['i']: b['text'] for b in blocks}
    assert bi[1] == 'Библиотеки'
    assert bi[3] == 'Проблема подглядывания'
    assert bi[11] == 'Sequential Probability Ratio Test'
    assert bi[20] == 'Mixture Sequential Probability Ratio Test'
    assert bi[26] == 'Always Valid Inference'
    assert bi[35] == 'Group Sequential Testing'
    assert bi[44] == 'Сравнение подходов'
    assert bi[49] == 'Запас выборки и отчёт после остановки'
    assert bi[53] == 'Что отчитывать после остановки'
    assert bi[57] == 'Траектория статистики и граница остановки: одна выборка, разные правила'
    assert bi[61] == 'Заключение' and bi[62] == 'Источники'
    cov = m26._covered_map(d, 'l09')
    assert [cov[t] for _, t in req] == COVER_SLIDES
    assert all(v is not None for v in cov.values())
    assert m26._vis26_problems(datas, manifest) == []
    assert _vis193_09_problems(datas, manifest, m26) == []
    # наследование section: 0 — H1; 1–6 — свои H2; 7–9 — «Сравнение подходов» (H2 b16-reserve-md не в колоде); 10 — H2
    assert slides[0]['section'] == '09. Последовательное тестирование'
    for n, name in [(1, 'Проблема подглядывания'), (2, 'Sequential Probability Ratio Test'),
                    (3, 'Mixture Sequential Probability Ratio Test'), (4, 'Always Valid Inference'),
                    (5, 'Group Sequential Testing'), (6, 'Сравнение подходов'), (7, 'Сравнение подходов'),
                    (8, 'Сравнение подходов'), (9, 'Сравнение подходов'), (10, 'Заключение')]:
        assert slides[n]['section'] == name, n
    by_i = {c['i']: c for c in d['cells']}
    assert [by_i[i].get('id') for i in slides[0]['cells']] == ['OlgXEQP1rjhC']
    assert [by_i[i].get('id') for i in slides[10]['cells']] == ['b16-conclusion']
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
    mut0['l09'] = base_full
    assert _vis193_09_problems(mut0, manifest, m26) == [], \
        'in-memory модель с фигурами/кадрами не совпадает с собранной колодой 09 — детекторы ниже были бы вакуумными'
    assert [s['layout'] for s in base_full['deck']['slides']] == LAYOUTS
    for n in (1, 7, 8, 10):
        mut = copy.deepcopy(datas)
        mut['l09']['deck']['slides'].pop(n)
        assert m26._vis26_problems(mut, manifest), f'пропажа слайда {n} 09 не поймана мастером'
        assert _vis193_09_problems(mut, manifest, m26), f'пропажа слайда {n} 09 не поймана пакетной проверкой'
    mut = copy.deepcopy(datas)
    mut['l09']['deck']['slides'][1]['title'] = 'чужой титул'
    assert _vis193_09_problems(mut, manifest, m26), 'переименование title не поймано'
    mut = copy.deepcopy(datas)
    mut['l09']['deck']['slides'][1]['section'] = 'чужая секция'
    assert _vis193_09_problems(mut, manifest, m26), 'переименование section не поймано'
    # ATX в видимой markdown-ячейке вне колоды → TOC 13 (only-ячейки чтению не видны)
    nbm = copy.deepcopy(_nb())
    c = next(x for x in nbm['cells'] if x.get('cell_type') == 'markdown'
             and not (x.get('metadata') or {}).get('slideshow')
             and not ''.join(x.get('source', [])).lstrip().startswith('#'))
    c['source'] = ['### Лишний блок\n', '\n'] + list(c['source'])
    data_m = _build_data_full(nbm, tmp_path)
    assert len(m26._blocks(data_m)) == 13, 'новый ATX не увеличил TOC 09 до 13'
    mut = copy.deepcopy(datas)
    mut['l09'] = data_m
    assert 'TOC 09: блоков 13 != 12' in _vis193_09_problems(mut, manifest, m26), \
        'новый H3 (TOC 13) у DONE 09 не пойман'
    # пометить служебную 2KrY1cUtOPUB / тяжёлую b16-reserve-md → в колоде лишний слайд → красный
    for cid in ('2KrY1cUtOPUB', 'b16-reserve-md'):
        nbm = copy.deepcopy(_nb())
        cc = _by_id(nbm['cells'], cid)
        cc.setdefault('metadata', {})['slideshow'] = {'slide_type': 'slide'}
        data_m = _build_data_full(nbm, tmp_path)
        assert len(data_m['deck']['slides']) == 12, (cid, len(data_m['deck']['slides']))
        mut = copy.deepcopy(datas)
        mut['l09'] = data_m
        assert _vis193_09_problems(mut, manifest, m26), f'метка {cid} 09 не поймана'
    # снять slide с p1 / b16-conclusion → покрытие потеряно / композиция красная
    for cid in ('p1', 'b16-conclusion'):
        nbm = copy.deepcopy(_nb())
        _by_id(nbm['cells'], cid)['metadata'].pop('slideshow', None)
        data_m = _build_data_full(nbm, tmp_path)
        assert len(data_m['deck']['slides']) == 10, (cid, len(data_m['deck']['slides']))
        mut = copy.deepcopy(datas)
        mut['l09'] = data_m
        assert _vis193_09_problems(mut, manifest, m26), f'снятие slide с {cid} не поймано'
    # переставить новый md-слайд 7 (vis26-09-reserve) в другую позицию → красный
    nbm = copy.deepcopy(_nb())
    cs = nbm['cells']
    i = next(k for k, c in enumerate(cs) if _cell_id(c) == 'vis26-09-reserve')
    cell = cs.pop(i)
    j = next(k for k, c in enumerate(cs) if _cell_id(c) == 'b16-conclusion')
    cs.insert(j + 1, cell)
    data_m = _build_data_full(nbm, tmp_path)
    mut = copy.deepcopy(datas)
    mut['l09'] = data_m
    assert _vis193_09_problems(mut, manifest, m26), 'перестановка vis26-09-reserve не поймана'


# ---------------------------------------------------------------- VIS-194.09: тексты, численность, фигуры

def _vis194_09_problems(nb, build):
    problems = []
    cells = nb['cells']
    if len(cells) != 63:
        problems.append(f'ячеек {len(cells)} != 63')
    ids = [_cell_id(c) for c in cells if _cell_id(c)]
    if len(ids) != 63 or len(set(ids)) != 63:
        problems.append(f'id {len(ids)}/{len(set(ids))} != 63 уникальных')
    base = _base_cells(nb)
    if len(base) != 54:
        problems.append(f'базовых ячеек {len(base)} != 54')
    marked = [c for c in cells if (c.get('metadata') or {}).get('slideshow')]
    if len(marked) != 18:
        problems.append(f'меток {len(marked)} != 18')
    kinds = Counter((c.get('metadata') or {})['slideshow'].get('slide_type') for c in marked)
    if dict(kinds) != {'slide': 11, 'fragment': 7}:
        problems.append(f'метки {dict(kinds)} != 11 slide + 7 fragment')
    new_cells = [c for c in cells if _cell_id(c) in NEW_MD]
    if len(new_cells) != 9:
        problems.append(f'новых md-ячеек {len(new_cells)} != 9')
    marked_base = [c for c in marked if _cell_id(c) not in NEW_MD]
    if len(marked_base) != 9:
        problems.append(f'помеченных существующих {len(marked_base)} != 9')
    if sum(1 for c in new_cells if (c.get('metadata') or {}).get('slideshow', {}).get('only') is True) != 9:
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
    if len(NUM_SOURCES) != 70:
        problems.append(f'NUM_SOURCES: токенов {len(NUM_SOURCES)} != 70')
    for tok, idx in NUM_SOURCES.items():
        if _num_norm(tok) not in _base_text(idx, nb):
            problems.append(f'число {tok!r} не подтверждено источником c{idx}')
        if tok not in toks:
            problems.append(f'токен {tok!r} из NUM_SOURCES не встречается в тезисах')
    extra = sorted(toks - set(NUM_SOURCES) - EXCLUDED_TOKENS)
    if extra:
        problems.append(f'числовые токены без источника: {extra}')
    return problems


def _manifest_09_problems(cur, old):
    """Манифест l09 после перевыгонки: только sha/cache + тайминги interact; содержимое (figures, имена, sha,
    tool/requirements/docker) == PKG_BASE; переименований нет."""
    problems = []
    if len(cur['figures']) != 7 or len(cur['interact']) != 3:
        problems.append(f'l09: figures/interact {len(cur.get("figures", []))}/{len(cur.get("interact", []))} != 7/3')
        return problems
    if cur['tool_sha256'] != old['tool_sha256'] or cur['tool_sha256'] != TOOL_SHA:
        problems.append('l09: tool_sha256 изменился')
    for k in ('requirements_sha256', 'docker_image_id'):
        if cur[k] != old[k]:
            problems.append(f'l09: {k} изменился')
    if cur['figures'] != old['figures']:
        problems.append('l09: figures изменились (переименований/новых фигур быть не должно)')
    if _strip_t(cur['interact']) != _strip_t(old['interact']):
        problems.append('l09: interact изменились сверх таймингов')
    if sorted(_man_files(cur)) != sorted(_man_files(old)):
        problems.append('l09: набор имён файлов изменился')
    return problems


def test_194_09_texts_composition_figures(built_site):
    """VIS-194.09: 11 слайдов §3 (title/layout/tc/frag/cells/figs/section; hero == []); 63 ячейки, 63 id, 18 меток
    (11 slide + 7 fragment; 9 существующих + 9 новых md), 54 + 9; 9 тезисов == §4 (sha/tc/bold-лид у slide,
    пункты 2–5, без ATX, якорь after); NUM_SOURCES 70 токенов подтверждены source+outputs базовых ячеек, лишних нет;
    новых фигур нет (манифест l09: 7 figures / 3 interact, содержимое == PKG_BASE, переименований нет); static-файлы +
    interact l09 + numbers.md + report + baseline + preview байт-в-байт PKG_BASE. Детекторы: подмена числа/тезиса,
    удаление пункта, 6 пунктов, ATX, лишняя/снятая метка, сдвинутый якорь, чужая sha — красные."""
    m26 = _m26()
    viz = _mod('viz_vis26_09_194', TESTS / 'test_VIZ_figures.py')
    _, _manifest, datas = m26._env(built_site)
    d = datas['l09']
    slides = d['deck']['slides']
    by_i = {c['i']: c for c in d['cells']}
    assert len(slides) == 11
    assert [s['text_chars'] for s in slides] == TC
    assert [s['fragments'] for s in slides] == FRAGMENTS
    assert [s['figures'] for s in slides] == FIGS
    assert [s['title'] for s in slides] == TITLES
    assert [s['layout'] for s in slides] == LAYOUTS
    assert [s['section'] for s in slides] == SECTIONS
    assert len(d['cells']) == 63
    for n, ids_ in CARDS.items():
        got = [by_i[i].get('id') for i in slides[n]['cells']]
        assert got == ids_, (n, got)
    heroes = [(s['n'], next(by_i[i]['id'] for i in s['cells'] if by_i[i].get('figures')))
              for s in slides if s['layout'] == 'hero']
    assert heroes == []
    build = _mod('env_build_vis26_09_194', ROOT / 'env' / 'build.py')
    for s in slides:
        md = [by_i[i].get('source') or '' for i in s['cells'] if by_i[i].get('type') == 'markdown']
        assert sum(build._text_chars(x) for x in md) == s['text_chars'], s['n']
    nb = _nb()
    got = _vis194_09_problems(nb, build)
    assert got == [], got[:12]
    man = json.loads((FIG / 'l09' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l09/manifest.json').decode('utf-8'))
    assert _manifest_09_problems(man, base_man) == [], _manifest_09_problems(man, base_man)[:5]
    assert sorted(f['cell'] for f in man['figures']) == sorted(f['cell'] for f in base_man['figures'])
    for f in man['figures']:
        assert f['cell'] not in NEW_MD
        for side_key in ('light', 'dark'):
            rel = f'figures/l09/{f[side_key]}'
            cur_b = (ROOT / rel).read_bytes()
            assert hashlib.sha256(cur_b).hexdigest() == f[f'{side_key}_sha256'], rel
            assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    for e in man['interact']:
        for name, sha in build._interact_files(e):
            rel = f'figures/l09/{name}'
            cur_b = (ROOT / rel).read_bytes()
            assert hashlib.sha256(cur_b).hexdigest() == sha, rel
            assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    assert (ROOT / 'figures/l09/numbers.md').read_bytes() == \
        _git_bytes(PKG_BASE, 'figures/l09/numbers.md'), 'figures/l09/numbers.md: не байт-в-байт PKG_BASE'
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
    c = _by_id(mut['cells'], 'vis26-09-compare')
    c['source'] = [x.replace('3532', '3533') for x in c['source']]
    assert c['source'] != _by_id(nb['cells'], 'vis26-09-compare')['source']
    assert _vis194_09_problems(mut, build), 'подмена числа тезиса не поймана'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-09-peeking')
    c['source'] = c['source'][:2] + c['source'][3:]
    assert _vis194_09_problems(mut, build), 'удаление пункта не поймано'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-09-peeking')
    c['source'] = c['source'][:-1] + ['- шестой пункт\n', c['source'][-1]]
    assert _vis194_09_problems(mut, build), '6 пунктов (>5) не поймано'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-09-reserve')
    c['source'] = ['### Зачем\n', '\n'] + list(c['source'])
    assert _vis194_09_problems(mut, build), 'ATX-заголовок в новой md не пойман'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], '2KrY1cUtOPUB').setdefault('metadata', {})['slideshow'] = {'slide_type': 'slide'}
    assert _vis194_09_problems(mut, build), 'лишняя метка (2KrY1cUtOPUB) не поймана'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'p1')['metadata'].pop('slideshow', None)
    assert _vis194_09_problems(mut, build), 'снятая метка (p1) не поймана'
    mut = copy.deepcopy(nb)
    cs = mut['cells']
    i = next(k for k, c in enumerate(cs) if _cell_id(c) == 'vis26-09-peeking')
    cs[i], cs[i - 1] = cs[i - 1], cs[i]
    assert _vis194_09_problems(mut, build), 'сдвиг якоря vis26-09-peeking не пойман'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'vis26-09-compare')['metadata']['id'] = 'vis26-09-c'
    assert _vis194_09_problems(mut, build), 'подмена id не поймана'


# ---------------------------------------------------------------- VIS-194.09 (Chrome): замер 09

@pytest.fixture(scope='module')
def facts26_09(built_site):
    """Chrome-замер 09 (11 слайдов, 1280×900): факты страницы `_PAGE_JS` test_VIS19 (как facts26_07)."""
    v19 = _mod('vis19_for_vis26_09', TESTS / 'test_VIS19.py')
    env26 = pytest.importorskip('test_ENV26')
    if not env26._find_browser():
        pytest.skip('нет headless-браузера')
    env_dir, _manifest, _datas = _m26()._env(built_site)
    facts = {}
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            for n in range(11):
                v19._open_slide(env26, cdp, origin, 'l09', n)
                facts[str(n)] = env26._evaluate(cdp, v19._PAGE_JS)
    out = ROOT / 'site_out' / 'vis26-09-shots'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'tester-browser-facts.json').write_text(json.dumps(facts, ensure_ascii=False), encoding='utf-8')
    return facts


def test_vis194_09_browser_fill_overflow(built_site, facts26_09):
    """VIS-194.09 (Chrome 11 слайдов, 1280×900): порог fill.min_ratio = 0,5 не понижен; fill < 0,5 у не-title —
    ровно FILL_DEBT_09 (5 слайдов, минимум 0.405 на слайде 1); авто-ужатия нет (SHRUNK_OK_09 == {}, body 32px,
    title 48px); переполнений/горизонтального скролла нет (`_page_contract_problems` == []); minNonScript = 20;
    bodyClientWidth = 1824; точки 11, «N / 11», block-label == section; hero нет; пилотные реестры 02/16 не расширены."""
    tokens = json.loads((ROOT / 'design' / 'tokens.json').read_text(encoding='utf-8'))
    assert tokens['slide']['fill']['min_ratio'] == 0.5, 'порог fill.min_ratio понижен'
    v19 = _mod('vis19_for_vis26_09_det', TESTS / 'test_VIS19.py')
    facts = facts26_09
    assert len(facts) == 11, len(facts)
    assert Counter(f['layout'] for f in facts.values()) == {'title': 2, 'text': 9}
    assert v19._page_contract_problems({'l09': facts}, tokens, tokens['slide']['font']['min']) == []
    got_fill = {int(k) for k, f in facts.items()
                if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
    assert got_fill == set(FILL_DEBT_09), sorted(got_fill)
    fills = {int(k): f['fill'] for k, f in facts.items() if f['layout'] != 'title'}
    assert round(min(fills.values()), 3) == FILL_MIN_09, min(fills.values())
    assert {k for k, v in fills.items() if round(v, 3) == FILL_MIN_09} == set(FILL_MIN_SLIDES_09)
    shrunk = {int(k): f['bodyVar'] for k, f in facts.items() if f['bodyVar'] != '32px'}
    assert shrunk == SHRUNK_OK_09, shrunk
    for k in SHRUNK_OK_09:
        assert facts[str(k)]['titleVar'] == SHRUNK_TITLE_09[k], k
    assert {f['bodyVar'] for f in facts.values()} == {'32px'}
    assert {f['titleVar'] for f in facts.values()} == {'48px'}
    assert min(f['minNonScript'] for f in facts.values()) == 20
    assert {f['bodyClientWidth'] for f in facts.values()} == {1824}
    _env_dir, _manifest, datas = _m26()._env(built_site)
    for n in range(11):
        f = facts[str(n)]
        assert f['dots'] == 11 and f['numText'] == f'{n + 1} / 11', (n, f.get('dots'), f.get('numText'))
        assert f['blockText'] == datas['l09']['deck']['slides'][n]['section'], n
    assert sum(1 for f in facts.values() if f['layout'] == 'hero') == 0
    # пилотные реестры 02/16 не расширены
    assert set(v19.FILL_BASELINE) == {'l02', 'l16'} and set(v19.SHRUNK_OK) == {'l02', 'l16'}
    assert set(v19.FIGURE_TEXT_DEBT) == {'l02', 'l16'}
    # детекторы: рост долга, новое сжатие, переполнение — красные
    mut = copy.deepcopy(facts)
    mut['6']['fill'] = 0.49       # слайд 6 (text) вне FILL_DEBT_09 — рост долга
    grown = {int(k) for k, f in mut.items()
             if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
    assert grown != set(FILL_DEBT_09), 'рост fill-долга вне FILL_DEBT_09 не пойман'
    mut = copy.deepcopy(facts)
    mut['6']['bodyVar'] = '28px'
    assert {int(k): f['bodyVar'] for k, f in mut.items() if f['bodyVar'] != '32px'} != SHRUNK_OK_09, \
        'новое сжатие не поймано'
    mut = copy.deepcopy(facts)
    mut['6']['indicator'] = True
    assert v19._page_contract_problems({'l09': mut}, tokens, tokens['slide']['font']['min']), \
        'переполнение слайда не поймано'


# ---------------------------------------------------------------- VIS-195.09: производство 09

def _vis195_09_problems(nb, ai):
    problems = []
    cells = nb['cells']
    ids = [_cell_id(c) for c in cells if _cell_id(c)]
    if len(cells) != 63 or len(ids) != 63 or len(set(ids)) != 63:
        problems.append(f'ячеек/id {len(cells)}/{len(ids)}/{len(set(ids))} != 63/63/63')
    base = _base_cells(nb)
    if len(base) != 54:
        problems.append(f'базовых ячеек {len(base)} != 54')
    marked = [c for c in cells if (c.get('metadata') or {}).get('slideshow')]
    if len(marked) != 18:
        problems.append(f'меток {len(marked)} != 18')
    if Counter((c.get('metadata') or {})['slideshow'].get('slide_type') for c in marked) != {'slide': 11, 'fragment': 7}:
        problems.append('метки не 11 slide + 7 fragment')
    for cid, kind in OLD_MARKS.items():
        c = _by_id(cells, cid)
        if c is None or (c.get('metadata') or {}).get('slideshow') != {'slide_type': kind}:
            problems.append(f'{cid}: метка != {kind}')
    ins = {cid for _, cid in ai.PINNED_EDITS_VIS26['new']}
    if not set(NEW_MD) <= ins or not ins <= set(ai.INSERTED_CELL_IDS):
        problems.append('новые id VIS-26 (09) не в INSERTED_CELL_IDS')
    if ai.VIS26_KEYS != ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17']:
        problems.append(f'VIS26_KEYS {ai.VIS26_KEYS} != [01, 16, 03, 04, 05, 06, 07, 09, 10]')
    if len(ai.PINNED_EDITS_VIS26['marks']) != 191 or len(ai.PINNED_EDITS_VIS26['new']) != 303 \
            or ai.PINNED_EDITS_VIS26['cells'] != {}:
        problems.append('слой VIS-26 не 0 cells / 118 marks / 151 new')
    if {k for k, _ in ai.PINNED_EDITS_VIS26['marks']} != {'01', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'}:
        problems.append('marks VIS-26 должны быть у 01, 03, 04, 05, 06, 07 и 09')
    if {k for k, _ in ai.PINNED_EDITS_VIS26['new']} != {'01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'}:
        problems.append('new VIS-26 должны быть у 01, 16, 03, 04, 05, 06, 07 и 09')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['marks'].items() if k == '09') != 9:
        problems.append('меток 09 в слое != 9')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['new'].items() if k == '09') != 9:
        problems.append('новых 09 в слое != 9')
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
    if ai._pinned_vis26_new_cell_errors('t', '09', nb, ai._pinned_vis26_new_cells('09')) != []:
        problems.append('новые ячейки 09 не проходят _pinned_vis26_new_cell_errors')
    for cid in NEW_MD:
        rec = ai.PINNED_EDITS_VIS26['new'].get(('09', cid))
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
        rec = ai.PINNED_EDITS_VIS26['marks'].get(('09', rid))
        if rec is None or rec.get('slideshow') != {'slide_type': kind}:
            problems.append(f'{rid}: метка слоя VIS-26 не {kind}')
    return problems


def test_vis195_09_production(built_site):
    """VIS-195.09: 63 ячейки, 63 id, 18 меток (11 slide + 7 fragment; 9 существующих + 9 новых md); слой VIS-26:
    keys ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'], cells {}, marks 118 (…+9 у 09), new 151 (…+9 md у 09),
    `_pinned_vis26_layer_errors` == [], `core_files_errors(09)` == []; манифест l09: 7 figures / 3 interact,
    `_verify_lesson` == [], notebook_sha256 == sha ноутбука (новый), cache_key сходится (новый), tool/requirements/
    docker прежние; static-файлы + interact + numbers.md + report + baseline + preview байт-в-байт PKG_BASE; ADR 0047
    рев. 26, 0034 рев. 19, 0048 + VIS-26 пакет 9; отчёт 212/206/6/35/400/25/1262, aspect 140/375; allowlist 509;
    tests/README обновлён. Детекторы: подмена sha тезиса/манифеста/ревизии — красные."""
    import _facts
    import allowlist_registry as reg
    ai = _mod('ai_vis26_09', TESTS / 'test_AI_core_untouched.py')
    figbuild = _mod('fig_build_vis26_09', FIG / 'build.py')
    viz = _mod('viz_vis26_09', TESTS / 'test_VIZ_figures.py')
    nb = _nb()
    base = _base_nb()
    got = _vis195_09_problems(nb, ai)
    assert got == [], got[:12]
    cur_old = _base_cells(nb)
    assert len(cur_old) == 54 and len(base['cells']) == 54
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
    man = json.loads((FIG / 'l09' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l09/manifest.json').decode('utf-8'))
    assert _manifest_09_problems(man, base_man) == [], _manifest_09_problems(man, base_man)[:5]
    assert man['tool_sha256'] == TOOL_SHA and man['tool_sha256'] == _facts.tool_sha()
    nb_sha = hashlib.sha256(NB09.read_bytes()).hexdigest()
    assert nb_sha == NEW_SHA09 and nb_sha != OLD_SHA09 and man['notebook_sha256'] == nb_sha
    assert man['requirements_sha256'] == base_man['requirements_sha256']
    assert man['docker_image_id'] == base_man['docker_image_id']
    key = figbuild._cache_key(man['notebook_sha256'], man['requirements_sha256'], man['tool_sha256'],
                              man['docker_image_id'])
    assert man['cache_key'] == key and man['cache_key'] == NEW_CACHE09 and man['cache_key'] != OLD_CACHE09 \
        == base_man['cache_key']
    assert figbuild._manifest_ok(FIG / 'l09' / 'manifest.json', key)
    assert figbuild._verify_lesson('l09', figbuild._find_lesson('l09'), FIG / 'l09') == []
    diff = sorted(k for k in set(man) | set(base_man) if man.get(k) != base_man.get(k))
    assert {'cache_key', 'notebook_sha256'} <= set(diff) <= {'cache_key', 'notebook_sha256', 'interact'}, diff
    for side_key in ('light', 'dark'):
        for f in man['figures']:
            rel = f'figures/l09/{f[side_key]}'
            cur_b = (ROOT / rel).read_bytes()
            assert hashlib.sha256(cur_b).hexdigest() == f[f'{side_key}_sha256'], rel
            assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    for e in man['interact']:
        for name, sha in figbuild._interact_files(e):
            rel = f'figures/l09/{name}'
            cur_b = (ROOT / rel).read_bytes()
            assert hashlib.sha256(cur_b).hexdigest() == sha, rel
            assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    assert (ROOT / 'figures/l09/numbers.md').read_bytes() == \
        _git_bytes(PKG_BASE, 'figures/l09/numbers.md'), 'figures/l09/numbers.md: не байт-в-байт PKG_BASE'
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
    for tok in ('VIS-26, пакет 9', '11 слайдов', '63 ячейки', '18 меток', '9 новых md', '502', '149/306/28/19',
                'героев 19', 'VIS-26 marks 118 / new 151'):
        assert tok in d8, f'ADR 0047 D8: нет «{tok}»'
    d31 = adr34.split('### D3.1', 1)[1].split('### D4', 1)[0]
    for tok in ('VIS-26, пакет 9', '11 слайдов', '63 ячейки', '18 меток', '9 новых md', '502', '149/306/28/19',
                '8 секций', 'не ядро'):
        assert tok in d31, f'ADR 0034 D3.1: нет «{tok}»'
    for tok in ('VIS-26, пакет 9', 'VIS-193.09', 'VIS-196.09', 'FILL_DEBT_09', '11 слайдов', '63 ячейки',
                'SHRUNK_OK_09', '149/306/28/19', 'slides-only'):
        assert tok in adr48, f'ADR 0048: нет «{tok}»'
    env01 = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    assert reg.registry_problems(env01) == [] and reg.block_problems(env01, 'VIS-26') == []
    assert len(reg.flatten(reg.BLOCKS)) == 509   # VIS-21: +4 rx (блок VIS-21 перед VIS-18)
    readme = (TESTS / 'README.md').read_text(encoding='utf-8')
    assert 'test_VIS26_09.py' in readme and 'VIS-26, пакет 9' in readme
    # --- детекторы
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-09-after-stop')
    c['source'] = [x.replace('1.126', '1.127') for x in c['source']]
    assert _vis195_09_problems(mut, ai), 'подмена sha нового тезиса (09) не поймана'
    ai2 = _mod('ai_vis26_09_b', TESTS / 'test_AI_core_untouched.py')
    ai2.PINNED_EDITS_VIS26['new'][('09', 'vis26-09-compare')]['sha256'] = '0' * 64
    assert ai2._pinned_vis26_layer_errors(ai2.resolve_base()), 'подмена sha записи VIS-26 (09) не поймана'
    ai3 = _mod('ai_vis26_09_c', TESTS / 'test_AI_core_untouched.py')
    ai3.INSERTED_CELL_IDS = frozenset(x for x in ai3.INSERTED_CELL_IDS if x != 'vis26-09-reserve')
    assert ai3._pinned_vis26_layer_errors(ai3.resolve_base()), 'удаление id 09 из INSERTED_CELL_IDS не поймано'
    bad = copy.deepcopy(man)
    bad['notebook_sha256'] = '0' * 64
    assert bad['cache_key'] != figbuild._cache_key(bad['notebook_sha256'], bad['requirements_sha256'],
                                                   bad['tool_sha256'], bad['docker_image_id']), \
        'подмена notebook_sha256 манифеста l09 не поймана'
    tmp = ROOT / 'site_out' / 'vis26-09-shots' / 'tmp'
    tmp.mkdir(parents=True, exist_ok=True)
    p = tmp / 'manifest-bad.json'
    p.write_text(json.dumps(bad), encoding='utf-8')
    assert not figbuild._manifest_ok(p, bad.get('cache_key') or ''), 'подмена notebook_sha256 манифеста не поймана'
    bad = copy.deepcopy(man)
    bad['cache_key'] = '0' * 64
    assert not figbuild._manifest_ok(FIG / 'l09' / 'manifest.json', bad['cache_key']), 'STALE cache_key не пойман'
    assert _facts.adr_revision_of(adr47.replace('ревизия 34', 'ревизия 26', 1)) == 26
    assert _facts.adr_revision_of(adr34.replace('ревизия 27', 'ревизия 19', 1)) == 19


# ---------------------------------------------------------------- VIS-196.09: границы 09

REBASE_NODES_09 = [
    'tests/test_VIS26_08.py', 'tests/test_VIS26_11.py', 'tests/test_VIS136.py',
    'tests/test_AI_core_untouched.py', 'tests/test_VIS26.py', 'tests/test_VIS26_01.py', 'tests/test_VIS26_16.py',
    'tests/test_VIS26_03.py', 'tests/test_VIS26_04.py', 'tests/test_VIS26_05.py', 'tests/test_VIS26_06.py',
    'tests/test_VIS26_07.py', 'tests/test_VIS26_09.py', 'tests/test_VIS30.py', 'tests/test_VIS09b.py',
    'tests/test_VIS09c.py', 'tests/test_VIS09d.py', 'tests/test_VIS09e.py', 'tests/test_VIS09f.py',
    'tests/test_VIS11.py', 'tests/test_VIS13.py', 'tests/test_VIS16.py', 'tests/test_VIS17.py',
    'tests/test_VIS18.py', 'tests/test_VIS19.py', 'tests/test_VIS20.py', 'tests/test_VIS22.py',
    'tests/test_VIS25.py', 'tests/test_VIS27.py', 'tests/test_VIS28.py', 'tests/test_VIS08a.py',
    'tests/README.md', 'tests/test_VIS21.py', 'tests/test_VIS23.py', 'tests/test_VIS24.py',
    'tests/test_VIS29.py', 'tests/test_VIS07.py', 'tests/test_ENV06.py', 'tests/test_ENV40.py', 'tests/test_ENV67.py',
    'tests/test_ENV31.py', 'tests/test_ENV33.py', 'tests/test_ENV57c.py', 'tests/site_build_helper.py',
    'tests/_facts.py',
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
    r'^1\. Дизайн и анализ экспериментов/09\.[^/]+/lecture\.ipynb$',
    r'^figures/l09/manifest\.json$',
    r'^specs/VIS-26-09\.md$',
    r'^tests/test_VIS26_09\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-09\.md$',
    r'^reports/cycles/VIS-26-09-round-\d+\.json$',
    r'^tests/README\.md$',
    r'^docs/decisions/(0034-lecture-environment|0047-visual-language|0048-slide-rules|0049-slides-only-layer)\.md$',
    r'^1\. Дизайн и анализ экспериментов/15\.[^/]+/lecture\.ipynb$',
    r'^figures/l15/manifest\.json$',
    r'^specs/VIS-26-15\.md$', r'^tests/test_VIS26_15\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-15\.md$', r'^reports/cycles/VIS-26-15-round-\d+\.json$',
    r'^tests/(test_VIS26(_01|_16|_03|_04|_05|_06|_07|_09)?|test_AI_core_untouched|test_VIS30|test_VIS17|test_VIS16|'
    r'test_VIS09b|test_VIS09c|test_VIS09d|test_VIS09e|test_VIS09f|test_VIS11|test_VIS13|test_VIS18|test_VIS19|test_VIS20|'
    r'test_VIS22|test_VIS25|test_VIS27|test_VIS28|test_VIS08a|test_VIS21|test_VIS23|test_VIS24|test_VIS29|test_VIS07|'
    r'test_ENV06|test_ENV40|test_ENV67|test_ENV31|test_ENV33|test_ENV57c|_facts)\.py$',
    # принятые слои вне VIS-26, попавшие в diff от PKG_BASE при сборке пакета (исторические треки)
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


def test_vis196_09_boundaries(built_site):
    """VIS-196.09: дифф от PKG_BASE ('402dcfd7') ⊆ разрешённых путей §8; ноутбуки других занятий и практики равны
    PKG_BASE; существующие 54 ячейки 09 (cell_type/source/outputs/execution_count/id) байт-в-байт, metadata байт-в-байт
    кроме slideshow у 9 (все slide), прочих меток нет; 9 новых md — ровно {cell_type, metadata{id, slideshow}, source}
    без top-level id; l09-sources последняя и b16-conclusion предпоследняя; TOC 17 пунктов (12 блоков), чтение 17,
    групп ENV-06 09 нет; figures/l09 изменён только manifest.json; замороженные области не тронуты; assert'ы
    ре-бейзлайн-узлов не уменьшены; слой и мастер не ослаблены; служебные/тяжёлые/code/фигурные без лишних меток."""
    FOREIGN = ('docs/design/course-presentation.docx', 'docs/design/course-presentation.md', 'docs/design/course-presentation.pdf')
    VOICE_FOREIGN = ('docs/design/README.md', 'docs/design/voice-defense-service.md')

    def _voice_foreign(p):
        return p.startswith('docs/design/voice-defense/') or p.startswith('research/voice-agent/') or p in VOICE_FOREIGN

    changed = [x for x in _git('diff', '--name-only', PKG_BASE).decode('utf-8').splitlines()
               if x and x not in FOREIGN and not _voice_foreign(x)]
    outside = sorted(x for x in changed if not any(re.match(rx, x) for rx in ALLOWED_DIFF_RX))
    assert outside == [], f'дифф пакета 9 вне разрешённых путей §8: {outside}'
    nb09_rel = NB09.relative_to(ROOT).as_posix()
    changed_lec = [x for x in _git('diff', '--name-only', PKG_BASE, '--', '1. Дизайн и анализ экспериментов')
                   .decode('utf-8').splitlines() if x]
    nb10_rel = next(COURSE.glob('10*/lecture.ipynb')).relative_to(ROOT).as_posix()
    nb12_rel = next(COURSE.glob('12*/lecture.ipynb')).relative_to(ROOT).as_posix()
    nb13_rel = next(COURSE.glob('13*/lecture.ipynb')).relative_to(ROOT).as_posix()
    nb14_rel = next(COURSE.glob('14*/lecture.ipynb')).relative_to(ROOT).as_posix()
    nb15_rel = next(COURSE.glob('15*/lecture.ipynb')).relative_to(ROOT).as_posix()
    nb11_rel = next(COURSE.glob('11*/lecture.ipynb')).relative_to(ROOT).as_posix()  # VIS-26, пакет 11
    nb08_rel = next(COURSE.glob('08*/lecture.ipynb')).relative_to(ROOT).as_posix()
    assert changed_lec == sorted([nb08_rel, nb09_rel, nb10_rel, nb12_rel, nb13_rel, nb14_rel, nb15_rel, nb11_rel, next(COURSE.glob('17*/lecture.ipynb')).relative_to(ROOT).as_posix(), next(COURSE.glob('01*/lecture.ipynb')).relative_to(ROOT).as_posix(), next(COURSE.glob('02*/lecture.ipynb')).relative_to(ROOT).as_posix(), next(COURSE.glob('04*/lecture.ipynb')).relative_to(ROOT).as_posix()]), f'тронуты другие занятия: {changed_lec}'
    assert [x for x in changed_lec if 'practice.ipynb' in x] == []
    assert [x for x in _git('diff', '--name-only', PKG_BASE, '--', 'research').decode('utf-8').splitlines()
            if x and not x.startswith('research/voice-agent/')] == []
    assert [x for x in _git('diff', '--name-only', PKG_BASE, '--', 'docs/design').decode('utf-8').splitlines()
            if x and not x.startswith('docs/design/course-presentation.') and not _voice_foreign(x)] == []
    assert _git('diff', '--name-only', PKG_BASE, '--', 'tests/test_B13h.py').decode('utf-8').strip() == ''
    nb = _nb()
    base = _base_nb()
    cur = _base_cells(nb)
    assert len(cur) == 54 and len(base['cells']) == 54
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
    assert len(new_cells) == 9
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
    assert ids[-1] == 'l09-sources' and ids[-2] == 'b16-conclusion'
    # TOC 17 пунктов (12 блоков), чтение 17, групп ENV-06 09 нет
    build = _mod('env_build_vis26_09_196', ROOT / 'env' / 'build.py')
    data = build.build_lesson_data(copy.deepcopy(nb), type('L', (), {'id': 'x', 'slug': 'x'})())
    assert len(data['slides']) == BASE_READING
    m26 = _m26()
    assert len(m26._blocks(data)) == BASE_BLOCKS and len(m26._required(data, 'l09')) == 10
    assert [s['title'] for s in data['deck']['slides']] == TITLES
    assert len(data['deck']['slides']) == 11
    assert len(data['cells']) == 63
    assert data.get('groups') == [], data.get('groups')
    # figures/l09: только manifest.json
    actual_changed = {x for x in _git('diff', '--name-only', PKG_BASE, '--', 'figures/l09')
                      .decode('utf-8').splitlines() if x}
    assert actual_changed == {'figures/l09/manifest.json'}, sorted(actual_changed)
    cur_man = json.loads((FIG / 'l09' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l09/manifest.json').decode('utf-8'))
    assert _manifest_09_problems(cur_man, base_man) == []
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
    assert set(tests_changed) <= set(REBASE_NODES_09), sorted(set(tests_changed) - set(REBASE_NODES_09))
    # assert'ы ре-бейзлайн-узлов не уменьшены
    for rel in REBASE_NODES_09:
        cur_txt = (ROOT / rel).read_text(encoding='utf-8', errors='replace') if (ROOT / rel).is_file() else ''
        base_txt = _git('show', f'{PKG_BASE}:{rel}').decode('utf-8', 'replace')
        if base_txt:
            assert len(re.findall(r'\bassert\b', cur_txt)) >= len(re.findall(r'\bassert\b', base_txt)), rel
    # слой и мастер не ослаблены
    ai = _mod('ai_vis26_09_196', TESTS / 'test_AI_core_untouched.py')
    assert ai._pinned_vis26_layer_errors(ai.resolve_base()) == []
    assert ai._pinned_vis07_layer_errors(ai.resolve_base()) == []
    assert ai._pinned_vis20_layer_errors(ai.resolve_base()) == []
    assert ai.VIS26_KEYS == ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'] \
        and len(ai.PINNED_EDITS_VIS26['new']) == 303 and len(ai.PINNED_EDITS_VIS26['marks']) == 191
    assert m26.VIS26_DONE.get('09') == 'VIS-26' and '09' not in m26.VIS26_DEBT
    assert sum(len(v) for v in m26.VIS26_DEBT.values()) == 0
    assert len(m26.VIS26_DONE) == 17
    mut = copy.deepcopy(data)
    mut['deck']['slides'][7]['title'] = 'чужой титул'
    mut['deck']['slides'][7]['section'] = 'чужой блок'
    assert m26._covered_map(mut, 'l09')['Запас выборки и отчёт после остановки'] is None, \
        'мастер не ловит пропажу покрытия 09'
