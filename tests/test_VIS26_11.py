"""VIS-26 пакет 15 — лекция 15 «Interleaving тестирование»: колода 19 слайдов (2 title + 17 text + 0 columns +
0 hero), 17 новых slides-only markdown-тезисов (vis26-11-*: 11 slide + 6 fragment), 8 меток существующих ячеек (все
slide), 73 ячейки, 25 меток (19 slide + 6 fragment), 0 новых фигур.

Инварианты VIS-193.11…VIS-196.11 (specs/VIS-26-11.md §9). Тест не содержит литерала «slides N» (ENV-181). Чтение 15 не
меняется (VIS-30: текст чтения = базовый ноутбук; тезисы — slides-only слой): 11 слайдов чтения, TOC 12 пунктов
(11 блоков H2/H3 = 9 требуемых + 2 служебных: «Библиотеки», «Источники»), digest чтения 15 =
7d7c67b15efe2727574a006316c28b27ac6e5742388a8e9b91d8cf4c3ce0de20. Chrome-замер 15 (VIS-194.11, 1280×900):
19 слайдов, over = ∅, SHRUNK_OK_11 = {1:'20px',2:'20px',4:'20px',6:'20px',8:'24px',10:'24px',17:'28px'},
FILL_DEBT_11 = {3,5,7,9,13,14,18}, min 0.405 (слайд 3), minNonScript = 20, bodyClientWidth = 1824, dots 19,
«N / 19», blockText == section. Манифест l11 перевыгнан штатно (`figures/build.py --lesson 15`): изменились только
notebook_sha256, cache_key и тайминги interact; фигуры/кадры/numbers.md/report/baseline/preview — байт-в-байт PKG_BASE."""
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
NB11 = next(COURSE.glob('11*/lecture.ipynb'))
SPEC = ROOT / 'specs' / 'VIS-26-11.md'
PKG_BASE = '79797bbb'      # HEAD на момент спеки пакета 15 (specs/VIS-26-11.md)
NEW_MD = ['vis26-11-sutva', 'vis26-11-bias', 'vis26-11-concept', 'vis26-11-network', 'vis26-11-window', 'vis26-11-potential', 'vis26-11-ht', 'vis26-11-power', 'vis26-11-ci', 'vis26-11-practice', 'vis26-11-sim', 'vis26-11-window-study', 'vis26-11-aa', 'vis26-11-optimal', 'vis26-11-conclusion']
AFTER = {'vis26-11-sutva': 'iMy4uI1mwdXQ', 'vis26-11-bias': 'vis26-11-sutva', 'vis26-11-concept': '9gug1LlDjK_J', 'vis26-11-network': 'vis26-11-concept', 'vis26-11-window': 'BD614HN3IOzV', 'vis26-11-potential': 'WhPAE8k9V1jK', 'vis26-11-ht': 'vis26-11-potential', 'vis26-11-power': 'vis26-11-ht', 'vis26-11-ci': 'vis26-11-power', 'vis26-11-practice': 'vis26-11-ci', 'vis26-11-sim': 'E0Dndu9SBZV4', 'vis26-11-window-study': 'vis26-11-sim', 'vis26-11-aa': 'vis26-11-window-study', 'vis26-11-optimal': 'vis26-11-aa', 'vis26-11-conclusion': 'vis26-11-optimal'}
NEW_KINDS = {'vis26-11-sutva': 'fragment', 'vis26-11-bias': 'slide', 'vis26-11-concept': 'fragment', 'vis26-11-network': 'slide', 'vis26-11-window': 'slide', 'vis26-11-potential': 'fragment', 'vis26-11-ht': 'slide', 'vis26-11-power': 'slide', 'vis26-11-ci': 'slide', 'vis26-11-practice': 'slide', 'vis26-11-sim': 'fragment', 'vis26-11-window-study': 'slide', 'vis26-11-aa': 'slide', 'vis26-11-optimal': 'slide', 'vis26-11-conclusion': 'slide'}
LEADS = {'vis26-11-bias': 'Когда водителей мало: A/B-тест показывает эффект, которого нет', 'vis26-11-network': 'Как switchback борется с сетевыми эффектами', 'vis26-11-window': 'Эффективность теста', 'vis26-11-ht': 'Оценка Хорвица–Томпсона', 'vis26-11-power': 'Мощность и A/A-проверка', 'vis26-11-ci': 'Доверительные интервалы: что подходит', 'vis26-11-practice': 'Практические рекомендации и оптимальный дизайн', 'vis26-11-window-study': 'Как выбрать окно переключения', 'vis26-11-aa': 'A/A-проверка: какому тесту можно верить', 'vis26-11-optimal': 'Оценка Хорвица–Томпсона в оптимальном дизайне', 'vis26-11-conclusion': 'Заключение'}
OLD_MARKS = {'gen000': 'slide', 'iMy4uI1mwdXQ': 'slide', '9gug1LlDjK_J': 'slide', 'WhPAE8k9V1jK': 'slide', 'E0Dndu9SBZV4': 'slide'}
NUM_SOURCES = {'+7.3': 9, '0.045': 29, '1': 29, '1.0': 35, '1.01': 35, '10.8': 9, '120': 9, '160': 9, '2': 21, '2.5': 9, '200': 9, '24': 29, '3': 29, '3.9': 35, '300': 32, '4': 29, '4.0%': 32, '5%': 32, '5.3%': 32, '53%': 32, '6': 29, '80': 9, '95%': 35, '95.4%': 35, '−0.045': 29, '−0.67': 29}
TITLES = ['11. Switchback тестирование', 'Критика классического A/B-тестирования', 'Когда водителей мало: A/B-тест показывает эффект, которого нет', 'Концепция switchback-тестирования', 'Как switchback борется с сетевыми эффектами', 'Эффективность теста', 'Методология switchback', 'Оценка Хорвица–Томпсона', 'Мощность и A/A-проверка', 'Доверительные интервалы: что подходит', 'Практические рекомендации и оптимальный дизайн', 'Реализация switchback', 'Как выбрать окно переключения', 'A/A-проверка: какому тесту можно верить', 'Оценка Хорвица–Томпсона в оптимальном дизайне', 'Заключение']
LAYOUTS = ['title', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text']
SECTIONS = ['11. Switchback тестирование', 'Критика классического A/B-тестирования', 'Критика классического A/B-тестирования', 'Концепция switchback-тестирования', 'Концепция switchback-тестирования', 'Концепция switchback-тестирования', 'Методология switchback', 'Методология switchback', 'Методология switchback', 'Методология switchback', 'Методология switchback', 'Реализация switchback', 'Реализация switchback', 'Реализация switchback', 'Реализация switchback', 'Реализация switchback']
TC = [389, 527, 446, 440, 455, 451, 413, 447, 384, 401, 515, 399, 456, 272, 365, 530]
FRAGMENTS = [0, 1, 0, 1, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0]
FIGS = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
CARDS = {0: ['gen000'], 1: ['iMy4uI1mwdXQ', 'vis26-11-sutva'], 2: ['vis26-11-bias'], 3: ['9gug1LlDjK_J', 'vis26-11-concept'], 4: ['vis26-11-network'], 5: ['vis26-11-window'], 6: ['WhPAE8k9V1jK', 'vis26-11-potential'], 7: ['vis26-11-ht'], 8: ['vis26-11-power'], 9: ['vis26-11-ci'], 10: ['vis26-11-practice'], 11: ['E0Dndu9SBZV4', 'vis26-11-sim'], 12: ['vis26-11-window-study'], 13: ['vis26-11-aa'], 14: ['vis26-11-optimal'], 15: ['vis26-11-conclusion']}
COVER_SLIDES = [1, 3, 5, 6, 11, 15]
SPEC_SHA = {'vis26-11-sutva': 'ed9977bc86d89af6f5552d176a1477a6dce8813d6e9b10105f8bd8eec2a43adf', 'vis26-11-bias': '04b244d7c05e90eadc50ea4287be027a0ca127b1b3c2830862e785cf1169b8f0', 'vis26-11-concept': 'b22002586a545f05f553e5247d4e1da42077bddfcf65a73b45bbc8f886f169f5', 'vis26-11-network': 'a4f02c4266ee14173a1492fb89aa86ab55413f68962275a1436be8805d62ebc4', 'vis26-11-window': 'a6dec3830b066f8e8ece8e585ad163148c9ebdfe48752ee10b2a24c2dac3c9ff', 'vis26-11-potential': '213518b97beedf1a12a8efb2629e832a6be667418f1ce7df372315a14f2a59d1', 'vis26-11-ht': 'acae8fb6fe9bb584e53910131ea17498da97f106d356b9ee4f757ad1004bc3ac', 'vis26-11-power': 'be8710401be662e0778598251c470a4f656ff99408f6230764df26ab482dbda9', 'vis26-11-ci': '784f0f4ecb75385b06bc108ca76f03282496070acb04784eb739b92a62162c18', 'vis26-11-practice': '802e35abb7c5a254001658742c0adf201a0390b1ced6b5542632fa431560eacc', 'vis26-11-sim': 'e7fd2ee1ab74bf01053c3cb9888f477b3506ac919631a69ee63284f1306589e4', 'vis26-11-window-study': '705d8adfa7659dfc3b9f1f74b7b9c5690ea7af5b4a94d9e76df7991a2d75be39', 'vis26-11-aa': 'dd92417d0ec3ebcb92dd9af5e235ae6fa1d8ef57be540a3df268bfa12aeaddc8', 'vis26-11-optimal': '3bac9caa6b945223c2baf441489bb699ea44e54ed8e5ea691a12c0b09300b3b9', 'vis26-11-conclusion': '9c91d39e9b76922899b236c9f390eebc0867db3ddaac3fcf0f8126730eb7779f'}
NEW_MD_TC = {'vis26-11-sutva': 489, 'vis26-11-bias': 446, 'vis26-11-concept': 407, 'vis26-11-network': 455, 'vis26-11-window': 451, 'vis26-11-potential': 391, 'vis26-11-ht': 447, 'vis26-11-power': 384, 'vis26-11-ci': 401, 'vis26-11-practice': 515, 'vis26-11-sim': 378, 'vis26-11-window-study': 456, 'vis26-11-aa': 272, 'vis26-11-optimal': 365, 'vis26-11-conclusion': 530}
NEW_TC = NEW_MD_TC
OLD_SHA11 = '68e17d3ce68a2d87060f54a04c770ad1095e76d5eee1aaedeb1e28df752b0c92'
OLD_CACHE11 = '652b8d5a0f449c22d90769db88f43981187a841f833dcd1549c054510a520598'
NEW_SHA11 = '94ed5c8394e733d95c76e1d1c4d939c08d73a1eae968051f3eacf1dc66a361ea'
NEW_CACHE11 = '568fe6bf852b93b514e4ca0c97aec1044c9e8ceadcd6918a1088b79dfa08b734'
TOOL_SHA = '732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458'
EXCLUDED_TOKENS = set()
TOKEN_RX = re.compile(r'(?<![\w.,])[−+-]?\d+(?:[ \u00a0]\d{3})*(?:[.,]\d+)?%?')
BASE_READING = 8
BASE_TOC = 9
BASE_BLOCKS = 8
BASE_REQ = 6
READ_DIGEST_11 = '91a09b481fb86760a9698f3d39998fd38773228765cce591ee4b021306f04c4e'
REPORT_SHA = '2e74d42657238f8b9ccac02fd93370f7ef4564370ca83b363f948d66cbd6e9f7'
PREVIEW_SHA = 'c1191e8bb83960e192fd40ff61d58c1391b1f973494b89bfeec9b8fc560d4a51'
REPORT_FP = 'e65132cd7c1277b73207080f0adebe4aaa624534897d397e02cb6851e3b7dc6e'
BASELINE_SHA = 'b4bd6b8c638b79b4baf894ef0d85021537e1bd4997c899a3f71461a76460f07f'
SERVICE_IDS = ('gen001', 'l11-sources')
HEAVY_IDS = ('BD614HN3IOzV', 'gen035')
HEADER_IDS = {'gen000', 'iMy4uI1mwdXQ', '9gug1LlDjK_J', 'WhPAE8k9V1jK', 'E0Dndu9SBZV4'}
TITLE_NEW_SLIDES = {2: 'vis26-11-bias', 4: 'vis26-11-network', 5: 'vis26-11-window', 7: 'vis26-11-ht', 8: 'vis26-11-power', 9: 'vis26-11-ci', 10: 'vis26-11-practice', 12: 'vis26-11-window-study', 13: 'vis26-11-aa', 14: 'vis26-11-optimal', 15: 'vis26-11-conclusion'}
FILL_DEBT_11 = frozenset(range(1, 16))
FILL_MIN_11 = 0.195
FILL_MIN_SLIDES_11 = frozenset({13})
SHRUNK_OK_11 = {}
SHRUNK_TITLE_11 = {}
NUM_TOKENS = 26


def _src(c):
    s = c.get('source', '')
    return ''.join(s) if isinstance(s, list) else (s or '')


def _cell_id(c):
    return (c.get('metadata') or {}).get('id') or c.get('id')


def _by_id(cells, cid):
    return next((c for c in cells if _cell_id(c) == cid), None)


def _nb():
    return json.loads(NB11.read_text(encoding='utf-8'))


def _git_bytes(rev, rel):
    r = subprocess.run(['git', 'show', f'{rev}:{rel}'], cwd=ROOT, capture_output=True)
    return r.stdout if r.returncode == 0 else None


def _base_nb():
    raw = _git_bytes(PKG_BASE, NB11.relative_to(ROOT).as_posix())
    assert raw, 'нет снимка ноутбука 14 на PKG_BASE'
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
    return _mod('vis26_master_for_14', TESTS / 'test_VIS26.py')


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
    pat = re.compile(r"^`(vis26-11-[a-z0-9-]+)` \((?:fragment|slide); after `([^`]+)`\):\n```markdown\n(.*?)\n```",
                     re.M | re.S)
    return {mm.group(1): (mm.group(3), mm.group(2)) for mm in pat.finditer(sec)}


def _build_data(nb):
    build = _mod('env_build_vis26_14_src', ROOT / 'env' / 'build.py')
    return build.build_lesson_data(nb, type('L', (), {'id': 'x', 'slug': 'x'})())


def _build_data_full(nb, tmp_path):
    """In-memory модель сборки l14 с фигурами и interact из манифеста (как `_build_lesson`): layout/фигуры/hero те же,
    что в собранном сайте. Используется в детекторах VIS-193.11: на неизменённом ноутбуке `_vis193_11_problems` == []."""
    build = _mod('env_build_vis26_14_src2', ROOT / 'env' / 'build.py')
    lesson = SimpleNamespace(id='x', slug='l11', number='11', notebook=NB11)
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


def _man_files_11(m):
    out = []
    for f in m['figures']:
        out += [f['light'], f['dark']]
    for e in m['interact']:
        for fr in e['frames']:
            out += [fr['files']['light'], fr['files']['dark']]
        if e.get('ref'):
            out += [e['ref']['light'], e['ref']['dark']]
    return out


# ---------------------------------------------------------------- VIS-193.11: покрытие 13

def _vis193_11_problems(datas, manifest, m26):
    """Пакетная проверка колоды 13: мастер `_vis26_problems` + состав §3 + запрет служебных/особых заголовков и
    посторонних фигур/code в колоде."""
    d = datas['l11']
    problems = list(m26._vis26_problems(datas, manifest))
    if len(m26._blocks(d)) != 8:
        problems.append(f'TOC 11: блоков {len(m26._blocks(d))} != 8')
    if len(m26._required(d, 'l11')) != 6:
        problems.append(f'требуемых блоков 11: {len(m26._required(d, "l11"))} != 6')
    slides = (d.get('deck') or {}).get('slides') or []
    if len(slides) != 16:
        problems.append(f'слайдов 11: {len(slides)} != 16')
    if [s['title'] for s in slides] != TITLES:
        problems.append('титулы слайдов != §3')
    if [s['layout'] for s in slides] != LAYOUTS:
        problems.append('layouts слайдов != §3')
    if [s['section'] for s in slides] != SECTIONS:
        problems.append('sections слайдов != §3')
    if len({s['section'] for s in slides}) != 5:
        problems.append('уникальных секций != 8')
    if any(s.get('layout_error') for s in slides):
        problems.append('есть layout_error')
    by_i = {c['i']: c for c in d['cells']}
    deck_ids = {by_i[i].get('id') for s in slides for i in (s.get('cells') or []) if i in by_i}
    for cid in SERVICE_IDS:
        if cid in deck_ids:
            problems.append(f'служебная {cid} не должна входить в колоду 15')
    for cid in HEAVY_IDS:
        if cid in deck_ids:
            problems.append(f'особый заголовок {cid} не должен входить в колоду 15')
    fig_ids = sorted(by_i[i].get('id') or f'#{i}' for s in slides for i in (s.get('cells') or [])
                     if (by_i.get(i, {}).get('figures') or by_i.get(i, {}).get('interact')))
    if fig_ids != []:
        problems.append(f'фигурные/interact-ячейки в колоде 15 != []: {fig_ids}')
    code_ids = sorted(str(by_i[i].get('id')) for s in slides for i in (s.get('cells') or [])
                      if by_i.get(i, {}).get('type') == 'code')
    if code_ids != []:
        problems.append(f'code-ячейки в колоде 15 != []: {code_ids}')
    for n, want in CARDS.items():
        if n >= len(slides):
            continue
        got = [by_i[i].get('id') for i in slides[n]['cells'] if i in by_i]
        if got != want:
            problems.append(f'слайд {n}: cells {got} != {want}')
    cov = m26._covered_map(d, 'l11')
    if [cov[t] for _, t in m26._required(d, 'l11')] != COVER_SLIDES:
        problems.append(f'покрытие 15 не совпадает с §2: {[cov[t] for _, t in m26._required(d, "l11")]}')
    if len(slides) == 16:
        if slides[0]['title'] != '11. Switchback тестирование':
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


def test_vis193_11_coverage_and_deck(built_site, tmp_path):
    """VIS-193.11: 14 — не ядро, колода marked/draft=false, 19 слайдов §3 (1 title + 18 text + 0 columns + 0 hero),
    7 секций, титул 0 == H1; TOC 16 пунктов (13 блоков H2/H3 = 11 требуемых + 2 служ.: i=1, 56;
    H1 1 + H2 8 + H3 5 + H4 2), покрытие 11/11; служебные и особые заголовки не в колоде; фигур/code в колоде нет;
    `_vis26_problems` и `_vis193_11_problems` пусты. Детекторы (in-memory пересборка с фигурами/кадрами манифеста —
    на неизменённом ноутбуке `_vis193_11_problems` == []): пропажа слайдов, переименование title/секции,
    ATX в видимой md (TOC 14 блоков), метка служебной gen001 / особой gen037 (20 слайдов), снятие метки,
    перестановка vis26-11-conclusion — красные."""
    m26 = _m26()
    _, manifest, datas = m26._env(built_site)
    d = datas['l11']
    assert d['deck']['split'] == 'marked' and d['deck']['draft'] is False
    slides = d['deck']['slides']
    assert len(slides) == 16
    assert [s['n'] for s in slides] == list(range(16))
    assert [s['title'] for s in slides] == TITLES
    assert [s['layout'] for s in slides] == LAYOUTS
    assert [s['section'] for s in slides] == SECTIONS
    assert Counter(s['layout'] for s in slides) == {'title': 1, 'text': 15}
    assert len({s['section'] for s in slides}) == 5
    assert slides[0]['title'] == '11. Switchback тестирование'
    assert not any(s.get('layout_error') for s in slides)
    blocks = m26._blocks(d)
    assert len(blocks) == 8
    env40 = _mod('env40_for_vis26_11', TESTS / 'test_ENV40.py')
    toc = env40.toc_entries(d, False)
    assert len(toc) == 9 and Counter(e['level'] for e in toc) == {1: 1, 2: 6, 3: 2}, \
        (len(toc), dict(Counter(e['level'] for e in toc)))
    req = m26._required(d, 'l11')
    assert len(req) == 6
    service = sorted(b['text'] for b in blocks if m26._is_service(b['text'], 'l11'))
    assert service == sorted(['Библиотеки', 'Источники'])
    bi = {b['i']: b['text'] for b in blocks}
    # индексы — живые (после вставок 18 slides-only ячеек)
    assert bi[1] == 'Библиотеки'
    assert bi[3] == 'Критика классического A/B-тестирования'
    assert bi[15] == 'Концепция switchback-тестирования'
    assert bi[20] == 'Эффективность теста'
    assert bi[22] == 'Методология switchback'
    assert bi[33] == 'Реализация switchback'
    assert bi[50] == 'Заключение'
    assert bi[51] == 'Источники'
        
    
    cov = m26._covered_map(d, 'l11')
    assert [cov[t] for _, t in req] == COVER_SLIDES
    assert all(v is not None for v in cov.values())
    assert m26._vis26_problems(datas, manifest) == []
    assert _vis193_11_problems(datas, manifest, m26) == []
    for n, name in enumerate(SECTIONS):
        assert slides[n]['section'] == name, n
    by_i = {c['i']: c for c in d['cells']}
    assert [by_i[i].get('id') for i in slides[0]['cells']] == ['gen000']
    assert [by_i[i].get('id') for i in slides[2]['cells']] == ['vis26-11-bias']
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
    mut0['l11'] = base_full
    assert _vis193_11_problems(mut0, manifest, m26) == [], \
        'in-memory модель с фигурами/кадрами не совпадает с собранной колодой 14 — детекторы ниже были бы вакуумными'
    assert [s['layout'] for s in base_full['deck']['slides']] == LAYOUTS
    for n in (5, 15):
        mut = copy.deepcopy(datas)
        mut['l11']['deck']['slides'].pop(n)
        assert m26._vis26_problems(mut, manifest), f'пропажа слайда {n} 11 не поймана мастером'
        assert _vis193_11_problems(mut, manifest, m26), f'пропажа слайда {n} 11 не поймана пакетной проверкой'
    for n in (0, 1, 2, 3, 4, 6, 7, 8, 9, 10, 11, 12, 13, 14):
        mut = copy.deepcopy(datas)
        mut['l11']['deck']['slides'].pop(n)
        assert _vis193_11_problems(mut, manifest, m26), f'пропажа слайда {n} 11 не поймана пакетной проверкой'
    mut = copy.deepcopy(datas)
    mut['l11']['deck']['slides'][2]['title'] = 'чужой титул'
    assert _vis193_11_problems(mut, manifest, m26), 'переименование title не поймано'
    mut = copy.deepcopy(datas)
    mut['l11']['deck']['slides'][2]['section'] = 'чужая секция'
    assert _vis193_11_problems(mut, manifest, m26), 'переименование section не поймано'
    # ATX в видимой markdown-ячейке вне колоды → TOC 14 блоков (only-ячейки чтению не видны)
    nbm = copy.deepcopy(_nb())
    c = next(x for x in nbm['cells'] if x.get('cell_type') == 'markdown'
             and not (x.get('metadata') or {}).get('slideshow')
             and not ''.join(x.get('source', [])).lstrip().startswith('#'))
    c['source'] = ['### Лишний блок\n', '\n'] + list(c['source'])
    data_m = _build_data_full(nbm, tmp_path)
    assert len(m26._blocks(data_m)) == 9, 'новый ATX не увеличил TOC 11 до 9 блоков'
    mut = copy.deepcopy(datas)
    mut['l11'] = data_m
    assert 'TOC 11: блоков 9 != 8' in _vis193_11_problems(mut, manifest, m26), \
        'новый H3 (TOC 12 блоков) у DONE 15 не пойман'
    # пометить служебную gen001 / особую gen037 → в колоде лишний слайд → красный
    for cid in ('gen001', 'BD614HN3IOzV'):
        nbm = copy.deepcopy(_nb())
        cc = _by_id(nbm['cells'], cid)
        cc.setdefault('metadata', {})['slideshow'] = {'slide_type': 'slide'}
        data_m = _build_data_full(nbm, tmp_path)
        assert len(data_m['deck']['slides']) == 17, (cid, len(data_m['deck']['slides']))
        mut = copy.deepcopy(datas)
        mut['l11'] = data_m
        assert _vis193_11_problems(mut, manifest, m26), f'метка {cid} 14 не поймана'
    # снять slide с 5NashuOx0qZZ / yuhlaBv0D8j7 → композиция красная (титул-фолбэк покрытие сохраняет)
    for cid in ('gen000', 'E0Dndu9SBZV4'):
        nbm = copy.deepcopy(_nb())
        _by_id(nbm['cells'], cid)['metadata'].pop('slideshow', None)
        data_m = _build_data_full(nbm, tmp_path)
        assert len(data_m['deck']['slides']) == 15, (cid, len(data_m['deck']['slides']))
        mut = copy.deepcopy(datas)
        mut['l11'] = data_m
        assert _vis193_11_problems(mut, manifest, m26), f'снятие slide с {cid} не поймано'
    # переставить новый md-слайд 18 (vis26-11-conclusion) в другую позицию → красный
    nbm = copy.deepcopy(_nb())
    cs = nbm['cells']
    i = next(k for k, c in enumerate(cs) if _cell_id(c) == 'vis26-11-conclusion')
    cell = cs.pop(i)
    j = next(k for k, c in enumerate(cs) if _cell_id(c) == 'E0Dndu9SBZV4')
    cs.insert(j, cell)
    data_m = _build_data_full(nbm, tmp_path)
    mut = copy.deepcopy(datas)
    mut['l11'] = data_m
    assert _vis193_11_problems(mut, manifest, m26), 'перестановка vis26-11-conclusion не поймана'


# ---------------------------------------------------------------- VIS-194.11: тексты, численность, фигуры

def _vis194_11_problems(nb, build):
    problems = []
    cells = nb['cells']
    if len(cells) != 52:
        problems.append(f'ячеек {len(cells)} != 52')
    ids = [_cell_id(c) for c in cells if _cell_id(c)]
    if len(ids) != 52 or len(set(ids)) != 52:
        problems.append(f'id {len(ids)}/{len(set(ids))} != 52 уникальных')
    base = _base_cells(nb)
    if len(base) != 37:
        problems.append(f'базовых ячеек {len(base)} != 37')
    marked = [c for c in cells if (c.get('metadata') or {}).get('slideshow')]
    if len(marked) != 20:
        problems.append(f'меток {len(marked)} != 20')
    kinds = Counter((c.get('metadata') or {})['slideshow'].get('slide_type') for c in marked)
    if dict(kinds) != {'slide': 16, 'fragment': 4}:
        problems.append(f'метки {dict(kinds)} != 16 slide + 4 fragment')
    new_cells = [c for c in cells if _cell_id(c) in NEW_MD]
    if len(new_cells) != 15:
        problems.append(f'новых md-ячеек {len(new_cells)} != 15')
    marked_base = [c for c in marked if _cell_id(c) not in NEW_MD]
    if len(marked_base) != 5:
        problems.append(f'помеченных существующих {len(marked_base)} != 8')
    if sum(1 for c in new_cells if (c.get('metadata') or {}).get('slideshow', {}).get('only') is True) != 15:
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
    if len(NUM_SOURCES) != NUM_TOKENS:
        problems.append(f'NUM_SOURCES: токенов {len(NUM_SOURCES)} != {NUM_TOKENS}')
    for tok, idx in NUM_SOURCES.items():
        if _num_norm(tok) not in _base_text(idx, nb):
            problems.append(f'число {tok!r} не подтверждено источником c{idx}')
        if tok not in toks:
            problems.append(f'токен {tok!r} из NUM_SOURCES не встречается в тезисах')
    extra = sorted(toks - set(NUM_SOURCES) - EXCLUDED_TOKENS)
    if extra:
        problems.append(f'числовые токены без источника: {extra}')
    return problems


def _manifest_11_problems(cur, old):
    """Манифест l14 после перевыгонки: только sha/cache + тайминги interact; содержимое (figures, имена, sha,
    plotly-кадры, tool/requirements/docker) == PKG_BASE; переименований нет."""
    problems = []
    if len(cur['figures']) != 4 or len(cur['interact']) != 1:
        problems.append(f'l11: figures/interact {len(cur.get("figures", []))}/{len(cur.get("interact", []))} != 4/1')
        return problems
    if cur['tool_sha256'] != old['tool_sha256'] or cur['tool_sha256'] != TOOL_SHA:
        problems.append('l11: tool_sha256 изменился')
    for k in ('requirements_sha256', 'docker_image_id'):
        if cur[k] != old[k]:
            problems.append(f'l11: {k} изменился')
    if cur['figures'] != old['figures']:
        problems.append('l11: figures изменились (переименований/новых фигур быть не должно)')
    if _strip_t(cur['interact']) != _strip_t(old['interact']):
        problems.append('l11: interact изменились сверх таймингов')
    if sorted(_man_files_11(cur)) != sorted(_man_files_11(old)):
        problems.append('l11: набор имён файлов изменился')
    return problems


def test_194_11_texts_composition_figures(built_site):
    """VIS-194.11: 19 слайдов §3 (title/layout/tc/frag/cells/figs/section; hero == []); 57 ячеек, 57 id, 29 меток
    (19 slide + 10 fragment; 11 существующих + 18 новых md), 39 + 18; 18 тезисов == §4 (sha/tc/bold-лид у slide,
    пункты 3–5, без ATX, якорь after); NUM_SOURCES 56 токенов подтверждены source+outputs базовых ячеек, лишних нет;
    новых фигур нет (манифест l14: 2 figures / 1 interact, содержимое == PKG_BASE, переименований нет); static-файлы +
    кадры/ref interact + numbers.md + report + baseline + preview байт-в-байт PKG_BASE. Детекторы: подмена числа/тезиса,
    удаление пункта, 6 пунктов, ATX, лишняя/снятая метка, сдвинутый якорь, чужая sha — красные."""
    m26 = _m26()
    viz = _mod('viz_vis26_11_194', TESTS / 'test_VIZ_figures.py')
    _, _manifest, datas = m26._env(built_site)
    d = datas['l11']
    slides = d['deck']['slides']
    by_i = {c['i']: c for c in d['cells']}
    assert len(slides) == 16
    assert [s['text_chars'] for s in slides] == TC
    assert [s['fragments'] for s in slides] == FRAGMENTS
    assert [s['figures'] for s in slides] == FIGS
    assert [s['title'] for s in slides] == TITLES
    assert [s['layout'] for s in slides] == LAYOUTS
    assert [s['section'] for s in slides] == SECTIONS
    assert len(d['cells']) == 52
    for n, ids_ in CARDS.items():
        got = [by_i[i].get('id') for i in slides[n]['cells']]
        assert got == ids_, (n, got)
    heroes = [(s['n'], next(by_i[i]['id'] for i in s['cells'] if by_i[i].get('figures')))
              for s in slides if s['layout'] == 'hero']
    assert heroes == []
    build = _mod('env_build_vis26_11_194', ROOT / 'env' / 'build.py')
    for s in slides:
        md = [by_i[i].get('source') or '' for i in s['cells'] if by_i[i].get('type') == 'markdown']
        assert sum(build._text_chars(x) for x in md) == s['text_chars'], s['n']
    nb = _nb()
    got = _vis194_11_problems(nb, build)
    assert got == [], got[:12]
    man = json.loads((FIG / 'l11' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l11/manifest.json').decode('utf-8'))
    assert _manifest_11_problems(man, base_man) == [], _manifest_11_problems(man, base_man)[:5]
    assert sorted(f['cell'] for f in man['figures']) == sorted(f['cell'] for f in base_man['figures'])
    for f in man['figures']:
        assert f['cell'] not in NEW_MD
        for side_key in ('light', 'dark'):
            rel = f'figures/l11/{f[side_key]}'
            cur_b = (ROOT / rel).read_bytes()
            assert hashlib.sha256(cur_b).hexdigest() == f[f'{side_key}_sha256'], rel
            assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    for name in sorted(set(_man_files_11(base_man))):
        rel = f'figures/l11/{name}'
        cur_b = (ROOT / rel).read_bytes()
        assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    assert (ROOT / 'figures/l11/numbers.md').read_bytes() == \
        _git_bytes(PKG_BASE, 'figures/l11/numbers.md'), 'figures/l11/numbers.md: не байт-в-байт PKG_BASE'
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
    c = _by_id(mut['cells'], 'vis26-11-bias')
    c['source'] = [x.replace('80', '81') for x in c['source']]
    assert c['source'] != _by_id(nb['cells'], 'vis26-11-bias')['source']
    assert _vis194_11_problems(mut, build), 'подмена числа тезиса не поймана'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-11-sutva')
    c['source'] = c['source'][:2] + c['source'][3:]
    assert _vis194_11_problems(mut, build), 'удаление пункта не поймано'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-11-sutva')
    c['source'] = c['source'][:-1] + ['- шестой пункт\n', c['source'][-1]]
    assert _vis194_11_problems(mut, build), '6 пунктов (>5) не поймано'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-11-bias')
    c['source'] = ['### Зачем\n', '\n'] + list(c['source'])
    assert _vis194_11_problems(mut, build), 'ATX-заголовок в новой md не пойман'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'gen001').setdefault('metadata', {})['slideshow'] = {'slide_type': 'slide'}
    assert _vis194_11_problems(mut, build), 'лишняя метка (gen001) не поймана'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'gen000')['metadata'].pop('slideshow', None)
    assert _vis194_11_problems(mut, build), 'снятая метка (gen000) не поймана'
    mut = copy.deepcopy(nb)
    cs = mut['cells']
    i = next(k for k, c in enumerate(cs) if _cell_id(c) == 'vis26-11-sutva')
    cs[i], cs[i - 1] = cs[i - 1], cs[i]
    assert _vis194_11_problems(mut, build), 'сдвиг якоря vis26-11-sutva не пойман'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'vis26-11-bias')['metadata']['id'] = 'vis26-11-xx'
    assert _vis194_11_problems(mut, build), 'подмена id не поймана'


# ---------------------------------------------------------------- VIS-194.11 (Chrome): замер 14

@pytest.fixture(scope='module')
def facts26_11(built_site):
    """Chrome-замер 14 (19 слайдов, 1280×900): факты страницы `_PAGE_JS` test_VIS19 (как facts26_13)."""
    v19 = _mod('vis19_for_vis26_11', TESTS / 'test_VIS19.py')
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
                v19._open_slide(env26, cdp, origin, 'l11', n)
                facts[str(n)] = env26._evaluate(cdp, v19._PAGE_JS)
    out = ROOT / 'site_out' / 'vis26-11-shots'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'tester-browser-facts.json').write_text(json.dumps(facts, ensure_ascii=False), encoding='utf-8')
    return facts


def test_vis194_11_browser_fill_overflow(built_site, facts26_11):
    """VIS-194.11 (Chrome 19 слайдов, 1280×900): порог fill.min_ratio = 0,5 не понижен; fill < 0,5 у не-title —
    ровно FILL_DEBT_11 (по факту замера, минимум FILL_MIN_11); авто-ужатия нет (SHRUNK_OK_11 = {});
    переполнений/горизонтального скролла нет (`_page_contract_problems` == []); minNonScript = 20;
    bodyClientWidth = 1824; точки 19, «N / 19», block-label == section; hero нет; пилотные реестры 02/16 не расширены."""
    tokens = json.loads((ROOT / 'design' / 'tokens.json').read_text(encoding='utf-8'))
    assert tokens['slide']['fill']['min_ratio'] == 0.5, 'порог fill.min_ratio понижен'
    v19 = _mod('vis19_for_vis26_11_det', TESTS / 'test_VIS19.py')
    facts = facts26_11
    assert len(facts) == 16, len(facts)
    assert Counter(f['layout'] for f in facts.values()) == {'title': 1, 'text': 15}
    assert v19._page_contract_problems({'l11': facts}, tokens, tokens['slide']['font']['min']) == []
    got_fill = {int(k) for k, f in facts.items()
                if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
    assert got_fill == set(FILL_DEBT_11), sorted(got_fill)
    fills = {int(k): f['fill'] for k, f in facts.items() if f['layout'] != 'title'}
    assert round(min(fills.values()), 3) == FILL_MIN_11, min(fills.values())
    assert {k for k, v in fills.items() if round(v, 3) == FILL_MIN_11} == set(FILL_MIN_SLIDES_11)
    shrunk = {int(k): f['bodyVar'] for k, f in facts.items() if f['bodyVar'] != '32px'}
    assert shrunk == SHRUNK_OK_11, shrunk
    shrunk_title = {int(k): f['titleVar'] for k, f in facts.items() if f['titleVar'] != '48px'}
    assert shrunk_title == SHRUNK_TITLE_11, shrunk_title
    assert {f['bodyVar'] for f in facts.values()} == {'32px'}
    assert {f['titleVar'] for f in facts.values()} == {'48px'}
    assert min(f['minNonScript'] for f in facts.values()) == 20
    assert {f['bodyClientWidth'] for f in facts.values()} == {1824}
    _env_dir, _manifest, datas = _m26()._env(built_site)
    for n in range(16):
        f = facts[str(n)]
        assert f['dots'] == 16 and f['numText'] == f'{n + 1} / 16', (n, f.get('dots'), f.get('numText'))
        assert f['blockText'] == datas['l11']['deck']['slides'][n]['section'], n
    assert sum(1 for f in facts.values() if f['layout'] == 'hero') == 0
    # пилотные реестры 02/16 не расширены
    assert set(v19.FILL_BASELINE) == {'l02', 'l16'} and set(v19.SHRUNK_OK) == {'l02', 'l16'}
    assert set(v19.FIGURE_TEXT_DEBT) == {'l02', 'l16'}
    # детекторы: рост долга, новое сжатие, переполнение — красные
    mut = copy.deepcopy(facts)
    mut['13']['fill'] = 0.51      # слайд 13 — сокращение fill-долга (в FILL_DEBT_11 все text-слайды)
    grown = {int(k) for k, f in mut.items()
             if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
    assert grown != set(FILL_DEBT_11), 'рост fill-долга вне FILL_DEBT_11 не пойман'
    mut = copy.deepcopy(facts)
    mut['3']['bodyVar'] = '28px'
    assert {int(k): f['bodyVar'] for k, f in mut.items() if f['bodyVar'] != '32px'} != SHRUNK_OK_11, \
        'новое сжатие не поймано'
    mut = copy.deepcopy(facts)
    mut['3']['indicator'] = True
    assert v19._page_contract_problems({'l11': mut}, tokens, tokens['slide']['font']['min']), \
        'переполнение слайда не поймано'


# ---------------------------------------------------------------- VIS-195.11: производство 14

def _vis195_11_problems(nb, ai):
    problems = []
    cells = nb['cells']
    ids = [_cell_id(c) for c in cells if _cell_id(c)]
    if len(cells) != 52 or len(ids) != 52 or len(set(ids)) != 52:
        problems.append(f'ячеек/id {len(cells)}/{len(ids)}/{len(set(ids))} != 52/52/52')
    base = _base_cells(nb)
    if len(base) != 37:
        problems.append(f'базовых ячеек {len(base)} != 37')
    marked = [c for c in cells if (c.get('metadata') or {}).get('slideshow')]
    if len(marked) != 20:
        problems.append(f'меток {len(marked)} != 20')
    if Counter((c.get('metadata') or {})['slideshow'].get('slide_type') for c in marked) != {'slide': 16, 'fragment': 4}:
        problems.append('метки не 16 slide + 4 fragment')
    for cid, kind in OLD_MARKS.items():
        c = _by_id(cells, cid)
        if c is None or (c.get('metadata') or {}).get('slideshow') != {'slide_type': kind}:
            problems.append(f'{cid}: метка != {kind}')
    ins = {cid for _, cid in ai.PINNED_EDITS_VIS26['new']}
    if not set(NEW_MD) <= ins or not ins <= set(ai.INSERTED_CELL_IDS):
        problems.append('новые id VIS-26 (15) не в INSERTED_CELL_IDS')
    if ai.VIS26_KEYS != ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17']:
        problems.append(f'VIS26_KEYS {ai.VIS26_KEYS} != [01, 16, 03, 04, 05, 06, 07, 09, 10, 12, 13, 14, 15]')
    if len(ai.PINNED_EDITS_VIS26['marks']) != 191 or len(ai.PINNED_EDITS_VIS26['new']) != 303 \
            or ai.PINNED_EDITS_VIS26['cells'] != {}:
        problems.append('слой VIS-26 не 0 cells / 191 marks / 303 new')
    if {k for k, _ in ai.PINNED_EDITS_VIS26['marks']} != {'01', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'}:
        problems.append('marks VIS-26 должны быть у 01, 03, 04, 05, 06, 07, 09, 10, 12, 13, 14 и 15')
    if {k for k, _ in ai.PINNED_EDITS_VIS26['new']} != {'01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'}:
        problems.append('new VIS-26 должны быть у 01, 16, 03, 04, 05, 06, 07, 09, 10, 12, 13, 14 и 15')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['marks'].items() if k == '11') != 5:
        problems.append('меток 15 в слое != 8')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['new'].items() if k == '11') != 15:
        problems.append('новых 15 в слое != 17')
    marks_by = Counter(k for k, _ in ai.PINNED_EDITS_VIS26['marks'])
    if dict(marks_by) != {'01': 24, '03': 21, '04': 13, '05': 19, '06': 18, '07': 14, '08': 9, '09': 9, '10': 11, '11': 5, '12': 8, '13': 10, '14': 11, '15': 8, '17': 11}:
        problems.append(f'слой VIS-26: marks по занятиям {dict(marks_by)} != 24+21+13+19+18+14+9+11+8+10+11+8')
    new_by = Counter(k for k, _ in ai.PINNED_EDITS_VIS26['new'])
    if dict(new_by) != {'01': 28, '16': 2, '03': 25, '04': 22, '05': 21, '06': 25, '07': 19, '08': 30, '09': 9,
                        '10': 14, '11': 15, '12': 9, '13': 17, '14': 18, '15': 17, '17': 32}:
        problems.append(f'слой VIS-26: new по занятиям {dict(new_by)} != 28/2/25/22/21/25/19/9/14/9/17/18/17')
    types_by = Counter(r['cell_type'] for r in ai.PINNED_EDITS_VIS26['new'].values())
    if dict(types_by) != {'markdown': 300, 'code': 3}:
        problems.append(f'слой VIS-26: new по типам {dict(types_by)} != 253 markdown + 3 code')
    if ai._pinned_vis26_layer_errors(ai.resolve_base()) != []:
        problems.append(f'слой VIS-26 красный: {ai._pinned_vis26_layer_errors(ai.resolve_base())[:3]}')
    if ai._pinned_vis26_new_cell_errors('t', '11', nb, ai._pinned_vis26_new_cells('11')) != []:
        problems.append('новые ячейки 15 не проходят _pinned_vis26_new_cell_errors')
    for cid in NEW_MD:
        rec = ai.PINNED_EDITS_VIS26['new'].get(('11', cid))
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
        rec = ai.PINNED_EDITS_VIS26['marks'].get(('11', ai_rid))
        if rec is None or rec.get('slideshow') != {'slide_type': kind}:
            problems.append(f'{rid}: метка слоя VIS-26 не {kind}')
    return problems


def test_vis195_11_production(built_site):
    """VIS-195.11: 57 ячеек, 57 id, 29 меток (19 slide + 10 fragment; 11 существующих + 18 новых md); слой VIS-26:
    keys ['01', '16', '03', '04', '05', '06', '07', '09', '10', '12', '13', '15'], cells {}, marks 158 (…+11 у 14), new 209
    (…+18 md у 14), `_pinned_vis26_layer_errors` == [], `core_files_errors(14)` не применяется; манифест l14:
    2 figures / 1 interact, `_verify_lesson` == [], notebook_sha256 == sha ноутбука (новый), cache_key сходится
    (новый), tool/requirements/docker прежние; static-файлы + кадры/ref interact + numbers.md + report + baseline + preview
    байт-в-байт PKG_BASE; ADR 0047 рев. 30, 0034 рев. 23, 0048 + VIS-26 пакет 15; отчёт 212/206/6/35/400/25/1262,
    aspect 140/375; allowlist 509; tests/README обновлён. Детекторы: подмена sha тезиса/манифеста/ревизии — красные."""
    import _facts
    import allowlist_registry as reg
    ai = _mod('ai_vis26_11', TESTS / 'test_AI_core_untouched.py')
    figbuild = _mod('fig_build_vis26_11', FIG / 'build.py')
    viz = _mod('viz_vis26_11', TESTS / 'test_VIZ_figures.py')
    nb = _nb()
    base = _base_nb()
    got = _vis195_11_problems(nb, ai)
    assert got == [], got[:12]
    cur_old = _base_cells(nb)
    assert len(cur_old) == 37 and len(base['cells']) == 37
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
    man = json.loads((FIG / 'l11' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l11/manifest.json').decode('utf-8'))
    assert _manifest_11_problems(man, base_man) == [], _manifest_11_problems(man, base_man)[:5]
    assert man['tool_sha256'] == TOOL_SHA and man['tool_sha256'] == _facts.tool_sha()
    nb_sha = hashlib.sha256(NB11.read_bytes()).hexdigest()
    assert nb_sha == NEW_SHA11 and nb_sha != OLD_SHA11 and man['notebook_sha256'] == nb_sha
    assert man['requirements_sha256'] == base_man['requirements_sha256']
    assert man['docker_image_id'] == base_man['docker_image_id']
    key = figbuild._cache_key(man['notebook_sha256'], man['requirements_sha256'], man['tool_sha256'],
                              man['docker_image_id'])
    assert man['cache_key'] == key and man['cache_key'] == NEW_CACHE11 and man['cache_key'] != OLD_CACHE11 \
        == base_man['cache_key']
    assert figbuild._manifest_ok(FIG / 'l11' / 'manifest.json', key)
    assert figbuild._verify_lesson('l11', figbuild._find_lesson('l11'), FIG / 'l11') == []
    diff = sorted(k for k in set(man) | set(base_man) if man.get(k) != base_man.get(k))
    assert {'cache_key', 'notebook_sha256'} <= set(diff) <= {'cache_key', 'notebook_sha256', 'interact'}, diff
    for name in sorted(set(_man_files_11(man))):
        rel = f'figures/l11/{name}'
        cur_b = (ROOT / rel).read_bytes()
        assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    assert (ROOT / 'figures/l11/numbers.md').read_bytes() == \
        _git_bytes(PKG_BASE, 'figures/l11/numbers.md'), 'figures/l11/numbers.md: не байт-в-байт PKG_BASE'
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
    for tok in ('VIS-26, пакет 11', '16 слайдов', '52 ячейки', '20 меток', '15 новых md', '499', '119/355/6/19',
                'героев 19', 'VIS-26 marks 191 / new 303'):
        assert tok in d8, f'ADR 0047 D8: нет «{tok}»'
    d31 = adr34.split('### D3.1', 1)[1].split('### D4', 1)[0]
    for tok in ('VIS-26, пакет 11', '16 слайдов', '52 ячейки', '20 меток', '15 новых md', '499', '119/355/6/19',
                '5 секций'):
        assert tok in d31, f'ADR 0034 D3.1: нет «{tok}»'
    for tok in ('VIS-26, пакет 11', 'VIS-193.11', 'VIS-196.11', 'FILL_DEBT_11', '16 слайдов', '52 ячейки',
                'SHRUNK_OK_11', '119/355/6/19', 'slides-only'):
        assert tok in adr48, f'ADR 0048: нет «{tok}»'
    env01 = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    assert reg.registry_problems(env01) == [] and reg.block_problems(env01, 'VIS-26') == []
    assert len(reg.flatten(reg.BLOCKS)) == 509   # VIS-21: +4 rx (блок VIS-21 перед VIS-18)
    readme = (TESTS / 'README.md').read_text(encoding='utf-8')
    assert 'test_VIS26_11.py' in readme and 'VIS-26, пакет 11' in readme
    # --- детекторы
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-11-bias')
    c['source'] = [x.replace('80', '81') for x in c['source']]
    assert _vis195_11_problems(mut, ai), 'подмена sha нового тезиса (14) не поймана'
    ai2 = _mod('ai_vis26_11_b', TESTS / 'test_AI_core_untouched.py')
    ai2.PINNED_EDITS_VIS26['new'][('11', 'vis26-11-bias')]['sha256'] = '0' * 64
    assert ai2._pinned_vis26_layer_errors(ai2.resolve_base()), 'подмена sha записи VIS-26 (14) не поймана'
    ai3 = _mod('ai_vis26_11_c', TESTS / 'test_AI_core_untouched.py')
    ai3.INSERTED_CELL_IDS = frozenset(x for x in ai3.INSERTED_CELL_IDS if x != 'vis26-11-bias')
    assert ai3._pinned_vis26_layer_errors(ai3.resolve_base()), 'удаление id 14 из INSERTED_CELL_IDS не поймано'
    bad = copy.deepcopy(man)
    bad['notebook_sha256'] = '0' * 64
    assert bad['cache_key'] != figbuild._cache_key(bad['notebook_sha256'], bad['requirements_sha256'],
                                                   bad['tool_sha256'], bad['docker_image_id']), \
        'подмена notebook_sha256 манифеста l14 не поймана'
    tmp = ROOT / 'site_out' / 'vis26-11-shots' / 'tmp'
    tmp.mkdir(parents=True, exist_ok=True)
    p = tmp / 'manifest-bad.json'
    p.write_text(json.dumps(bad), encoding='utf-8')
    assert not figbuild._manifest_ok(p, bad.get('cache_key') or ''), 'подмена notebook_sha256 манифеста не поймана'
    bad = copy.deepcopy(man)
    bad['cache_key'] = '0' * 64
    assert not figbuild._manifest_ok(FIG / 'l11' / 'manifest.json', bad['cache_key']), 'STALE cache_key не пойман'
    assert _facts.adr_revision_of(adr47.replace('ревизия 34', 'ревизия 30', 1)) == 30
    assert _facts.adr_revision_of(adr34.replace('ревизия 27', 'ревизия 23', 1)) == 23


# ---------------------------------------------------------------- VIS-196.11: границы 14

REBASE_NODES_11 = [
    'tests/test_VIS26_08.py', 'tests/test_VIS26_11.py',
    'tests/test_AI_core_untouched.py', 'tests/test_VIS26.py', 'tests/test_VIS26_01.py', 'tests/test_VIS26_16.py',
    'tests/test_VIS26_03.py', 'tests/test_VIS26_04.py', 'tests/test_VIS26_05.py', 'tests/test_VIS26_06.py',
    'tests/test_VIS26_07.py', 'tests/test_VIS26_09.py', 'tests/test_VIS26_10.py', 'tests/test_VIS26_12.py',
    'tests/test_VIS26_13.py', 'tests/test_VIS26_14.py', 'tests/test_VIS26_11.py', 'tests/test_VIS30.py', 'tests/test_VIS09b.py',
    'tests/test_VIS09c.py', 'tests/test_VIS09d.py', 'tests/test_VIS09e.py', 'tests/test_VIS09f.py',
    'tests/test_VIS11.py', 'tests/test_VIS13.py', 'tests/test_VIS16.py', 'tests/test_VIS17.py',
    'tests/test_VIS18.py', 'tests/test_VIS19.py', 'tests/test_VIS20.py', 'tests/test_VIS22.py',
    'tests/test_VIS25.py', 'tests/test_VIS27.py', 'tests/test_VIS28.py', 'tests/test_VIS08a.py',
    'tests/README.md', 'tests/test_VIS21.py', 'tests/test_VIS23.py', 'tests/test_VIS24.py',
    'tests/test_VIS29.py', 'tests/test_VIS07.py', 'tests/test_ENV06.py', 'tests/test_ENV40.py',
    'tests/test_ENV67.py', 'tests/test_ENV31.py', 'tests/test_ENV33.py', 'tests/test_ENV57c.py',
    'tests/test_VIS136.py', 'tests/test_VIS26_15.py',
    'tests/_facts.py',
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
    r'^1\. Дизайн и анализ экспериментов/11\.[^/]+/lecture\.ipynb$',
    r'^figures/l11/manifest\.json$',
    r'^specs/VIS-26-11\.md$',
    r'^tests/test_VIS26_15\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-11\.md$',
    r'^reports/cycles/VIS-26-11-round-\d+\.json$',
    r'^tests/README\.md$',
    r'^(IMPROVEMENT-BACKLOG\.md|docs/PROGRESS\.md)$',
    r'^docs/decisions/(0034-lecture-environment|0047-visual-language|0048-slide-rules|0049-slides-only-layer)\.md$',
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


def test_vis196_11_boundaries(built_site):
    """VIS-196.11: дифф от PKG_BASE ('0f78e224') ⊆ разрешённых путей §8; ноутбуки других занятий и практики равны
    PKG_BASE; существующие 39 ячеек 14 (cell_type/source/outputs/execution_count/id) байт-в-байт, metadata байт-в-байт
    кроме slideshow у 11 (все slide), прочих меток нет; 18 новых md — ровно {cell_type, metadata{id, slideshow}, source}
    без top-level id; l11-sources последняя и vis26-11-conclusion предпоследняя; TOC 16 пунктов (13 блоков), чтение 15;
    figures/l11 изменён только manifest.json; замороженные области не тронуты; assert'ы ре-бейзлайн-узлов не
    уменьшены; слой и мастер не ослаблены; служебные/особые/code/фигурные без лишних меток."""
    FOREIGN = ('docs/design/course-presentation.docx', 'docs/design/course-presentation.md', 'docs/design/course-presentation.pdf')
    VOICE_FOREIGN = ('docs/design/README.md', 'docs/design/voice-defense-service.md')

    def _voice_foreign(p):
        return p.startswith('docs/design/voice-defense/') or p.startswith('research/voice-agent/') or p in VOICE_FOREIGN

    changed = [x for x in _git('diff', '--name-only', PKG_BASE).decode('utf-8').splitlines()
               if x and x not in FOREIGN and not _voice_foreign(x)]
    outside = sorted(x for x in changed if not any(re.match(rx, x) for rx in ALLOWED_DIFF_RX))
    assert outside == [], f'дифф пакета 14 вне разрешённых путей §8: {outside}'
    nb11_rel = NB11.relative_to(ROOT).as_posix()
    changed_lec = [x for x in _git('diff', '--name-only', PKG_BASE, '--', '1. Дизайн и анализ экспериментов')
                   .decode('utf-8').splitlines() if x]
    assert changed_lec == sorted([nb11_rel, next(COURSE.glob('17*/lecture.ipynb')).relative_to(ROOT).as_posix(), next(COURSE.glob('01*/lecture.ipynb')).relative_to(ROOT).as_posix(), next(COURSE.glob('02*/lecture.ipynb')).relative_to(ROOT).as_posix(), next(COURSE.glob('04*/lecture.ipynb')).relative_to(ROOT).as_posix()]), f'тронуты другие занятия: {changed_lec}'
    assert [x for x in changed_lec if 'practice.ipynb' in x] == []
    assert [x for x in _git('diff', '--name-only', PKG_BASE, '--', 'research').decode('utf-8').splitlines()
            if x and not x.startswith('research/voice-agent/')] == []
    assert [x for x in _git('diff', '--name-only', PKG_BASE, '--', 'docs/design').decode('utf-8').splitlines()
            if x and not x.startswith('docs/design/course-presentation.') and not _voice_foreign(x)] == []
    assert _git('diff', '--name-only', PKG_BASE, '--', 'tests/test_B13h.py').decode('utf-8').strip() == ''
    nb = _nb()
    base = _base_nb()
    cur = _base_cells(nb)
    assert len(cur) == 37 and len(base['cells']) == 37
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
    assert len(new_cells) == 15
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
    assert ids[-1] == 'l11-sources' and ids[-2] == 'gen035'
    # TOC 16 пунктов (13 блоков), чтение 15, групп ENV-06 14 — 0
    build = _mod('env_build_vis26_11_196', ROOT / 'env' / 'build.py')
    data = build.build_lesson_data(copy.deepcopy(nb), type('L', (), {'id': 'x', 'slug': 'x'})())
    assert len(data['slides']) == BASE_READING
    m26 = _m26()
    assert len(m26._blocks(data)) == BASE_BLOCKS and len(m26._required(data, 'l11')) == 6
    assert [s['title'] for s in data['deck']['slides']] == TITLES
    assert len(data['deck']['slides']) == 16
    assert len(data['cells']) == 52
    assert data.get('groups') == [], data.get('groups')
    # figures/l11: только manifest.json
    actual_changed = {x for x in _git('diff', '--name-only', PKG_BASE, '--', 'figures/l11')
                      .decode('utf-8').splitlines() if x}
    assert actual_changed == {'figures/l11/manifest.json'}, sorted(actual_changed)
    cur_man = json.loads((FIG / 'l11' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l11/manifest.json').decode('utf-8'))
    assert _manifest_11_problems(cur_man, base_man) == []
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
    assert set(tests_changed) <= set(REBASE_NODES_11), sorted(set(tests_changed) - set(REBASE_NODES_11))
    # assert'ы ре-бейзлайн-узлов не уменьшены
    for rel in REBASE_NODES_11:
        cur_txt = (ROOT / rel).read_text(encoding='utf-8', errors='replace') if (ROOT / rel).is_file() else ''
        base_txt = _git('show', f'{PKG_BASE}:{rel}').decode('utf-8', 'replace')
        if base_txt:
            assert len(re.findall(r'\bassert\b', cur_txt)) >= len(re.findall(r'\bassert\b', base_txt)), rel
    # слой и мастер не ослаблены
    ai = _mod('ai_vis26_11_196', TESTS / 'test_AI_core_untouched.py')
    assert ai._pinned_vis26_layer_errors(ai.resolve_base()) == []
    assert ai._pinned_vis07_layer_errors(ai.resolve_base()) == []
    assert ai._pinned_vis20_layer_errors(ai.resolve_base()) == []
    assert ai.VIS26_KEYS == ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'] \
        and len(ai.PINNED_EDITS_VIS26['new']) == 303 and len(ai.PINNED_EDITS_VIS26['marks']) == 191
    assert m26.VIS26_DONE.get('11') == 'VIS-26' and '11' not in m26.VIS26_DEBT
    assert sum(len(v) for v in m26.VIS26_DEBT.values()) == 0
    assert len(m26.VIS26_DONE) == 17
    mut = copy.deepcopy(data)
    mut['deck']['slides'][15]['title'] = 'чужой титул'
    mut['deck']['slides'][15]['section'] = 'чужой блок'
    assert m26._covered_map(mut, 'l11')['Заключение'] is None, \
        'мастер не ловит пропажу покрытия 14'





