"""VIS-26 пакет 12 — лекция 12 «Кластерные A/B-тесты»: колода 14 слайдов (5 title + 9 text + 0 columns +
0 hero), 9 новых slides-only markdown-тезисов (vis26-12-*: 6 slide + 3 fragment), 8 меток существующих ячеек (все
slide), 81 ячейка, 17 меток (14 slide + 3 fragment), 0 новых фигур. Лекция 12 — ядро ADR_CORE: только метки и новые md.

Инварианты VIS-193.12…VIS-196.12 (specs/VIS-26-12.md §9). Тест не содержит литерала «slides N» (ENV-181). Чтение 12 не
меняется (VIS-30: текст чтения = базовый ноутбук; тезисы — slides-only слой): 12 слайдов чтения, TOC 18 пунктов
(17 блоков H2/H3 = 13 требуемых + 4 служебных: «Библиотеки», «Функция: …», «Конец первой пары», «Источники»), digest
чтения 12 = 52ef5db463cda6374381f636b4c71f0c0a7140117aa4bde96a8f5d53c8669a05. Chrome-замер 12 (VIS-194.12, 1280×900):
14 слайдов, over = ∅, SHRUNK_OK_12 = {2: '20px', 6: '28px', 8: '28px', 9: '24px', 11: '20px'}, FILL_DEBT_12 = {4, 5, 13},
minNonScript = 20, bodyClientWidth = 1824, dots 14, «N / 14», blockText == section. Манифест l12 перевыгнан штатно
(`figures/build.py --lesson 12`): изменились только notebook_sha256, cache_key и тайминги interact; фигуры/кадры/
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
NB12 = next(COURSE.glob('12*/lecture.ipynb'))
SPEC = ROOT / 'specs' / 'VIS-26-12.md'
PKG_BASE = 'd6ad7512'      # HEAD на момент спеки пакета 12 (specs/VIS-26-12.md)

NEW_MD = ['vis26-12-why', 'vis26-12-naive', 'vis26-12-power', 'vis26-12-estimand',
          'vis26-12-analyze', 'vis26-12-schools', 'vis26-12-residual', 'vis26-12-placebo', 'vis26-12-avito']
AFTER = {'vis26-12-why': 'gen003', 'vis26-12-naive': 'gen012', 'vis26-12-power': 'gen014',
         'vis26-12-estimand': 'gen018', 'vis26-12-analyze': 'gen025', 'vis26-12-schools': 'gen032',
         'vis26-12-residual': 'gen045', 'vis26-12-placebo': 'gen055', 'vis26-12-avito': 'gen057'}
NEW_KINDS = {'vis26-12-why': 'fragment', 'vis26-12-naive': 'fragment', 'vis26-12-power': 'slide',
             'vis26-12-estimand': 'slide', 'vis26-12-analyze': 'slide', 'vis26-12-schools': 'fragment',
             'vis26-12-residual': 'slide', 'vis26-12-placebo': 'slide', 'vis26-12-avito': 'slide'}
LEADS = {'vis26-12-power': 'Мощность: число кластеров важнее их размера',
         'vis26-12-estimand': 'Единица рандомизации и единица анализа',
         'vis26-12-analyze': 'Как анализировать',
         'vis26-12-residual': 'Проверка остаточной интерференции',
         'vis26-12-placebo': 'Проверка: плацебо по датам',
         'vis26-12-avito': 'Кейс Avito'}
OLD_MARKS = {'gen000': 'slide', 'gen003': 'slide', 'gen006': 'slide', 'gen012': 'slide',
             'gen021': 'slide', 'gen032': 'slide', 'gen037': 'slide', 'gen049': 'slide'}
NUM_SOURCES = {'0.002': 14, '0.01': 14, '0.033': 19, '0.040': 19, '0.05': 14, '0.076': 46, '0.078': 46,
               '0.088': 46, '0.1': 59, '0.10': 59, '0.101': 59, '0.104': 19, '0.107': 19, '0.133': 59,
               '0.2': 46, '0.20': 21, '0.234': 59, '0.325': 59, '0.40': 59, '0.5': 59, '0.8': 70,
               '10': 70, '10 000': 19, '10 391': 46, '100': 31, '1000': 14, '11%': 59, '13%': 31,
               '19.3': 46, '2.4%': 70, '2.5%': 70, '20': 59, '26%': 14, '28%': 31, '30': 19,
               '30 000': 19, '30%': 68, '300': 19, '36%': 70, '4%': 70, '4.1%': 68, '4.2%': 67,
               '4.7%': 68, '5%': 68, '540': 46, '55': 31, '55%': 31, '6.0%': 68, '6.6': 31,
               '6.7%': 70, '60': 33, '63%': 46, '65%': 33, '67%': 46, '68%': 31, '76': 41,
               '8%': 59, '8.5%': 70, '8.8%': 31, '80': 70, '80%': 14, '85.1%': 33, '88%': 70,
               '92%': 59, '95%': 70, '98%': 46}
TITLES = ['12. Кластерные A/B-тесты', 'Зачем назначать воздействие группам',
          'Цена кластеризации: ICC и эффект дизайна', 'Что будет, если не заметить кластеры',
          'Мощность: число кластеров важнее их размера', 'Единица рандомизации и единица анализа',
          'Как рандомизировать', 'Как анализировать', 'Сценарий: готовые группы',
          'Сценарий: интерференция и кластеры на графе', 'Проверка остаточной интерференции',
          'Сценарий: геоэксперименты', 'Проверка: плацебо по датам', 'Кейс Avito']
LAYOUTS = ['title', 'text', 'title', 'text', 'text', 'text', 'title', 'text', 'text', 'title', 'text', 'title',
           'text', 'text']
SECTIONS = ['12. Кластерные A/B-тесты', 'Зачем назначать воздействие группам',
            'Цена кластеризации: ICC и эффект дизайна', 'Цена кластеризации: ICC и эффект дизайна',
            'Цена кластеризации: ICC и эффект дизайна', 'Цена кластеризации: ICC и эффект дизайна',
            'Как рандомизировать', 'Как рандомизировать', 'Сценарий: готовые группы',
            'Сценарий: интерференция и кластеры на графе', 'Сценарий: интерференция и кластеры на графе',
            'Сценарий: геоэксперименты', 'Сценарий: геоэксперименты', 'Сценарий: геоэксперименты']
TC = [555, 975, 1337, 645, 397, 607, 1314, 753, 946, 1574, 649, 1954, 683, 499]
FRAGMENTS = [0, 1, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0]
FIGS = [0] * 14
CARDS = {0: ['gen000'], 1: ['gen003', 'vis26-12-why'], 2: ['gen006'], 3: ['gen012', 'vis26-12-naive'],
         4: ['vis26-12-power'], 5: ['vis26-12-estimand'], 6: ['gen021'], 7: ['vis26-12-analyze'],
         8: ['gen032', 'vis26-12-schools'], 9: ['gen037'], 10: ['vis26-12-residual'], 11: ['gen049'],
         12: ['vis26-12-placebo'], 13: ['vis26-12-avito']}
COVER_SLIDES = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13]
# Chrome-замер 12 (1280×900, site_out/vis26-12-shots/tester-browser-facts.json): 3 не-title слайда с fill < 0,5;
# минимум 0.324 на слайде 4; авто-ужатие 4 title-слайдов (2, 6, 9, 11). Пилотные реестры 02/16 НЕ расширяются.
FILL_DEBT_12 = frozenset({4, 5, 13})
FILL_MIN_12 = 0.324
FILL_MIN_SLIDES_12 = frozenset({4})
SHRUNK_OK_12 = {2: '20px', 6: '28px', 8: '28px', 9: '24px', 11: '20px'}
SHRUNK_TITLE_12 = {2: '36px', 6: '44px', 8: '44px', 9: '40px', 11: '36px'}
SPEC_SHA = {
    'vis26-12-why': '17e33dd7d944f435dd6aff68de717bb1abd0f6d0ffd5e16f3abb680a38ae567d',
    'vis26-12-naive': '7466b5106293aa90c2a6069fe1bcd11becb3db765b34ed6cc8e70e21397a4a9f',
    'vis26-12-power': 'fd7d369b8c93cc3761f3335f1243073bb1c1c58cd343b2afca394cbde377784f',
    'vis26-12-estimand': '8d6c5654a60340a9e2f1ff3bcc42d8e43a3bff6f3f63f9d58abc659ee69f4fb2',
    'vis26-12-analyze': '151fc3e13b76b7a4aad6354e847f77ceea3682c3fee53095d8a13158c6844a7d',
    'vis26-12-schools': 'aa649bf311db24faf1242bed0d5dc1b397da2322af66bf2e08ec3f666b6cfb3f',
    'vis26-12-residual': '2187f38eaedd0fdf533b5ab890f740499b74ae4e15263f59cda73c432ea05db9',
    'vis26-12-placebo': '72967e285a8a89ecbbb38ceb79662b75636c4d31ca111cf9287c7a02ab0545f8',
    'vis26-12-avito': '64cb4c2eb756712cc767ebab90db92a3395b1ff2fcc53d045d1b529ea6813816',
}
NEW_MD_TC = {'vis26-12-why': 613, 'vis26-12-naive': 385, 'vis26-12-power': 397, 'vis26-12-estimand': 607,
             'vis26-12-analyze': 753, 'vis26-12-schools': 488, 'vis26-12-residual': 649,
             'vis26-12-placebo': 683, 'vis26-12-avito': 499}
NEW_TC = NEW_MD_TC
OLD_SHA12 = 'e49049b1dcf8af623d9482367197ce54cc2191d3cfe316813031d44080490988'
OLD_CACHE12 = '704770ac57f2a17dce1abe3c350e90cfed99e45f4b121f7ca6e1010bf566340a'
NEW_SHA12 = 'baf0cb9377d837f84aa2c4515385ceb6b2137c48a6e87578a4ac4e11d9e42494'
NEW_CACHE12 = 'eb1f9735f7241a97e28693a238511613f62cb5eeb3980a9e8303a3d5cb3ed378'
TOOL_SHA = '732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458'
EXCLUDED_TOKENS = {'0', '1', '2', '3', '4', '5', '6'}
TOKEN_RX = re.compile(r'(?<![\w.,])[−+-]?\d+(?:[ \u00a0]\d{3})*(?:[.,]\d+)?%?')
BASE_READING = 12
BASE_TOC = 18
BASE_BLOCKS = 17
READ_DIGEST_12 = '52ef5db463cda6374381f636b4c71f0c0a7140117aa4bde96a8f5d53c8669a05'
REPORT_SHA = '2e74d42657238f8b9ccac02fd93370f7ef4564370ca83b363f948d66cbd6e9f7'
PREVIEW_SHA = 'c1191e8bb83960e192fd40ff61d58c1391b1f973494b89bfeec9b8fc560d4a51'
REPORT_FP = 'e65132cd7c1277b73207080f0adebe4aaa624534897d397e02cb6851e3b7dc6e'
BASELINE_SHA = 'b4bd6b8c638b79b4baf894ef0d85021537e1bd4997c899a3f71461a76460f07f'

SERVICE_IDS = ('gen001', 'b14-func-md', 'b15-session-break', 'l12-sources')
HEAVY_IDS = ('gen014', 'gen018', 'gen025', 'gen045', 'gen055', 'gen057')
HEADER_IDS = {'gen003', 'gen006', 'gen012', 'gen021', 'gen032', 'gen037', 'gen049'}
TITLE_NEW_SLIDES = {4: 'vis26-12-power', 5: 'vis26-12-estimand', 7: 'vis26-12-analyze',
                    10: 'vis26-12-residual', 12: 'vis26-12-placebo', 13: 'vis26-12-avito'}
CODE_IDS = ('gen002', 'gen004', 'gen007', 'gen009', 'gen011', 'gen013', 'gen015', 'gen017', 'gen019',
            'gen022', 'gen024', 'gen026', 'gen028', 'gen030', 'b14-func', 'b14-demo', 'b14-check', 'b14-plot',
            'gen033', 'gen035', 'gen038', 'gen040', 'gen042', 'gen044', 'gen046', 'gen047', 'gen050',
            'gen052', 'gen054', 'gen056')


def _src(c):
    s = c.get('source', '')
    return ''.join(s) if isinstance(s, list) else (s or '')


def _cell_id(c):
    return (c.get('metadata') or {}).get('id') or c.get('id')


def _by_id(cells, cid):
    return next((c for c in cells if _cell_id(c) == cid), None)


def _nb():
    return json.loads(NB12.read_text(encoding='utf-8'))


def _git_bytes(rev, rel):
    r = subprocess.run(['git', 'show', f'{rev}:{rel}'], cwd=ROOT, capture_output=True)
    return r.stdout if r.returncode == 0 else None


def _git_text(rev, rel):
    raw = _git_bytes(rev, rel)
    return raw.decode('utf-8') if raw is not None else None


def _base_nb():
    raw = _git_bytes(PKG_BASE, NB12.relative_to(ROOT).as_posix())
    assert raw, 'нет снимка ноутбука 12 на PKG_BASE'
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
    return _mod('vis26_master_for_12', TESTS / 'test_VIS26.py')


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
    pat = re.compile(r"^`(vis26-12-[a-z0-9-]+)` \((?:fragment|slide); after `([^`]+)`\):\n```markdown\n(.*?)\n```",
                     re.M | re.S)
    return {m.group(1): (m.group(3), m.group(2)) for m in pat.finditer(sec)}


def _build_data(nb):
    build = _mod('env_build_vis26_12_src', ROOT / 'env' / 'build.py')
    return build.build_lesson_data(nb, type('L', (), {'id': 'x', 'slug': 'x'})())


def _build_data_full(nb, tmp_path):
    """In-memory модель сборки l12 с фигурами и interact из манифеста (как `_build_lesson`): layout/фигуры/hero те же,
    что в собранном сайте. Используется в детекторах VIS-193.12: на неизменённом ноутбуке `_vis193_12_problems` == []."""
    build = _mod('env_build_vis26_12_src2', ROOT / 'env' / 'build.py')
    lesson = SimpleNamespace(id='x', slug='l12', number='12', notebook=NB12)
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


def _man_files_12(m):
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


# ---------------------------------------------------------------- VIS-193.12: покрытие 12

def _vis193_12_problems(datas, manifest, m26):
    """Пакетная проверка колоды 12: мастер `_vis26_problems` + состав §3 + запрет служебных/тяжёлых заголовков и
    посторонних фигур/code в колоде."""
    d = datas['l12']
    problems = list(m26._vis26_problems(datas, manifest))
    if len(m26._blocks(d)) != 17:
        problems.append(f'TOC 12: блоков {len(m26._blocks(d))} != 17')
    if len(m26._required(d, 'l12')) != 13:
        problems.append(f'требуемых блоков 12: {len(m26._required(d, "l12"))} != 13')
    slides = (d.get('deck') or {}).get('slides') or []
    if len(slides) != 14:
        problems.append(f'слайдов 12: {len(slides)} != 14')
    if [s['title'] for s in slides] != TITLES:
        problems.append('титулы слайдов != §3')
    if [s['layout'] for s in slides] != LAYOUTS:
        problems.append('layouts слайдов != §3')
    if [s['section'] for s in slides] != SECTIONS:
        problems.append('sections слайдов != §3')
    if len({s['section'] for s in slides}) != 7:
        problems.append('уникальных секций != 7')
    if any(s.get('layout_error') for s in slides):
        problems.append('есть layout_error')
    by_i = {c['i']: c for c in d['cells']}
    deck_ids = {by_i[i].get('id') for s in slides for i in (s.get('cells') or []) if i in by_i}
    for cid in SERVICE_IDS:
        if cid in deck_ids:
            problems.append(f'служебная {cid} не должна входить в колоду 12')
    for cid in HEAVY_IDS:
        if cid in deck_ids:
            problems.append(f'тяжёлый/особый заголовок {cid} не должен входить в колоду 12')
    fig_ids = sorted(by_i[i].get('id') for s in slides for i in (s.get('cells') or [])
                     if (by_i.get(i, {}).get('figures') or by_i.get(i, {}).get('interact')))
    if fig_ids != []:
        problems.append(f'фигурные/interact-ячейки в колоде 12 != []: {fig_ids}')
    code_ids = sorted(by_i[i].get('id') for s in slides for i in (s.get('cells') or [])
                      if by_i.get(i, {}).get('type') == 'code')
    if code_ids != []:
        problems.append(f'code-ячейки в колоде 12 != []: {code_ids}')
    for n, want in CARDS.items():
        if n >= len(slides):
            continue
        got = [by_i[i].get('id') for i in slides[n]['cells'] if i in by_i]
        if got != want:
            problems.append(f'слайд {n}: cells {got} != {want}')
    cov = m26._covered_map(d, 'l12')
    if [cov[t] for _, t in m26._required(d, 'l12')] != COVER_SLIDES:
        problems.append(f'покрытие 12 не совпадает с §2: {[cov[t] for _, t in m26._required(d, "l12")]}')
    if len(slides) == 14:
        if slides[0]['title'] != '12. Кластерные A/B-тесты':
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


def test_vis193_12_coverage_and_deck(built_site, tmp_path):
    """VIS-193.12: 12 — ядро, колода marked/draft=false, 14 слайдов §3 (5 title + 9 text + 0 columns + 0 hero),
    7 секций, титул 0 == H1; TOC 18 пунктов (17 блоков H2/H3 = 13 требуемых + 4 служ.: i=1, 34, 40, 71;
    H1 1 + H2 11 + H3 6), покрытие 13/13; служебные и «тяжёлые»/особые заголовки не в колоде; фигур/code в колоде нет;
    `_vis26_problems` и `_vis193_12_problems` пусты. Детекторы (in-memory пересборка с фигурами/кадрами манифеста —
    на неизменённом ноутбуке `_vis193_12_problems` == []): пропажа слайдов 2/4/8/10/12, переименование title/секции,
    ATX в видимой md (TOC 19), метка служебной gen001 / тяжёлой gen018 (15 слайдов), снятие метки gen003/gen032,
    перестановка vis26-12-residual — красные."""
    m26 = _m26()
    _, manifest, datas = m26._env(built_site)
    d = datas['l12']
    assert d['deck']['split'] == 'marked' and d['deck']['draft'] is False
    slides = d['deck']['slides']
    assert len(slides) == 14
    assert [s['n'] for s in slides] == list(range(14))
    assert [s['title'] for s in slides] == TITLES
    assert [s['layout'] for s in slides] == LAYOUTS
    assert [s['section'] for s in slides] == SECTIONS
    assert Counter(s['layout'] for s in slides) == {'title': 5, 'text': 9}
    assert len({s['section'] for s in slides}) == 7
    assert slides[0]['title'] == '12. Кластерные A/B-тесты'
    assert not any(s.get('layout_error') for s in slides)
    blocks = m26._blocks(d)
    assert len(blocks) == 17
    env40 = _mod('env40_for_vis26_12', TESTS / 'test_ENV40.py')
    toc = env40.toc_entries(d, False)
    assert len(toc) == 18 and Counter(e['level'] for e in toc) == {1: 1, 2: 11, 3: 6}, \
        (len(toc), dict(Counter(e['level'] for e in toc)))
    req = m26._required(d, 'l12')
    assert len(req) == 13
    service = sorted(b['text'] for b in blocks if m26._is_service(b['text'], 'l12'))
    assert service == sorted(['Библиотеки', 'Функция: кластерный анализ по своему логу',
                              'Конец первой пары', 'Источники'])
    bi = {b['i']: b['text'] for b in blocks}
    # индексы — живые (после вставок 9 slides-only ячеек)
    assert bi[1] == 'Библиотеки'
    assert bi[3] == 'Зачем назначать воздействие группам'
    assert bi[7] == 'Цена кластеризации: ICC и эффект дизайна'
    assert bi[13] == 'Что будет, если не заметить кластеры'
    assert bi[16] == 'Мощность: число кластеров важнее их размера'
    assert bi[22] == 'Единица рандомизации и единица анализа'
    assert bi[26] == 'Как рандомизировать'
    assert bi[30] == 'Как анализировать'
    assert bi[39].startswith('Функция:')
    assert bi[45] == 'Конец первой пары'
    assert bi[46] == 'Сценарий: готовые группы'
    assert bi[53] == 'Сценарий: интерференция и кластеры на графе'
    assert bi[62] == 'Проверка остаточной интерференции'
    assert bi[67] == 'Сценарий: геоэксперименты'
    assert bi[75] == 'Проверка: плацебо по датам'
    assert bi[78] == 'Кейс Avito'
    assert bi[80] == 'Источники'
    cov = m26._covered_map(d, 'l12')
    assert [cov[t] for _, t in req] == COVER_SLIDES
    assert all(v is not None for v in cov.values())
    assert m26._vis26_problems(datas, manifest) == []
    assert _vis193_12_problems(datas, manifest, m26) == []
    for n, name in [(0, '12. Кластерные A/B-тесты'), (1, 'Зачем назначать воздействие группам'),
                    (2, 'Цена кластеризации: ICC и эффект дизайна'), (3, 'Цена кластеризации: ICC и эффект дизайна'),
                    (4, 'Цена кластеризации: ICC и эффект дизайна'), (5, 'Цена кластеризации: ICC и эффект дизайна'),
                    (6, 'Как рандомизировать'), (7, 'Как рандомизировать'), (8, 'Сценарий: готовые группы'),
                    (9, 'Сценарий: интерференция и кластеры на графе'),
                    (10, 'Сценарий: интерференция и кластеры на графе'), (11, 'Сценарий: геоэксперименты'),
                    (12, 'Сценарий: геоэксперименты'), (13, 'Сценарий: геоэксперименты')]:
        assert slides[n]['section'] == name, n
    by_i = {c['i']: c for c in d['cells']}
    assert [by_i[i].get('id') for i in slides[0]['cells']] == ['gen000']
    assert [by_i[i].get('id') for i in slides[2]['cells']] == ['gen006']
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
    mut0['l12'] = base_full
    assert _vis193_12_problems(mut0, manifest, m26) == [], \
        'in-memory модель с фигурами/кадрами не совпадает с собранной колодой 12 — детекторы ниже были бы вакуумными'
    assert [s['layout'] for s in base_full['deck']['slides']] == LAYOUTS
    for n in (2, 4, 8, 10, 12):
        mut = copy.deepcopy(datas)
        mut['l12']['deck']['slides'].pop(n)
        if n != 2:   # слайд 2: блок «Цена …» остаётся покрыт section слайда 3 → ловит пакетная проверка
            assert m26._vis26_problems(mut, manifest), f'пропажа слайда {n} 12 не поймана мастером'
        assert _vis193_12_problems(mut, manifest, m26), f'пропажа слайда {n} 12 не поймана пакетной проверкой'
    mut = copy.deepcopy(datas)
    mut['l12']['deck']['slides'][2]['title'] = 'чужой титул'
    assert _vis193_12_problems(mut, manifest, m26), 'переименование title не поймано'
    mut = copy.deepcopy(datas)
    mut['l12']['deck']['slides'][2]['section'] = 'чужая секция'
    assert _vis193_12_problems(mut, manifest, m26), 'переименование section не поймано'
    # ATX в видимой markdown-ячейке вне колоды → TOC 19 (only-ячейки чтению не видны)
    nbm = copy.deepcopy(_nb())
    c = next(x for x in nbm['cells'] if x.get('cell_type') == 'markdown'
             and not (x.get('metadata') or {}).get('slideshow')
             and not ''.join(x.get('source', [])).lstrip().startswith('#'))
    c['source'] = ['### Лишний блок\n', '\n'] + list(c['source'])
    data_m = _build_data_full(nbm, tmp_path)
    assert len(m26._blocks(data_m)) == 18, 'новый ATX не увеличил TOC 12 до 18 блоков'
    mut = copy.deepcopy(datas)
    mut['l12'] = data_m
    assert 'TOC 12: блоков 18 != 17' in _vis193_12_problems(mut, manifest, m26), \
        'новый H3 (TOC 18 блоков) у DONE 12 не пойман'
    # пометить служебную gen001 / тяжёлую gen018 → в колоде лишний слайд → красный
    for cid in ('gen001', 'gen018'):
        nbm = copy.deepcopy(_nb())
        cc = _by_id(nbm['cells'], cid)
        cc.setdefault('metadata', {})['slideshow'] = {'slide_type': 'slide'}
        data_m = _build_data_full(nbm, tmp_path)
        assert len(data_m['deck']['slides']) == 15, (cid, len(data_m['deck']['slides']))
        mut = copy.deepcopy(datas)
        mut['l12'] = data_m
        assert _vis193_12_problems(mut, manifest, m26), f'метка {cid} 12 не поймана'
    # снять slide с gen003 / gen032 → покрытие потеряно / композиция красная
    for cid in ('gen003', 'gen032'):
        nbm = copy.deepcopy(_nb())
        _by_id(nbm['cells'], cid)['metadata'].pop('slideshow', None)
        data_m = _build_data_full(nbm, tmp_path)
        assert len(data_m['deck']['slides']) == 13, (cid, len(data_m['deck']['slides']))
        mut = copy.deepcopy(datas)
        mut['l12'] = data_m
        assert _vis193_12_problems(mut, manifest, m26), f'снятие slide с {cid} не поймано'
        assert m26._vis26_problems(mut, manifest), f'снятие slide с {cid} 12 не поймано мастером'
    # переставить новый md-слайд 10 (vis26-12-residual) в другую позицию → красный
    nbm = copy.deepcopy(_nb())
    cs = nbm['cells']
    i = next(k for k, c in enumerate(cs) if _cell_id(c) == 'vis26-12-residual')
    cell = cs.pop(i)
    j = next(k for k, c in enumerate(cs) if _cell_id(c) == 'l12-sources')
    cs.insert(j, cell)
    data_m = _build_data_full(nbm, tmp_path)
    mut = copy.deepcopy(datas)
    mut['l12'] = data_m
    assert _vis193_12_problems(mut, manifest, m26), 'перестановка vis26-12-residual не поймана'


# ---------------------------------------------------------------- VIS-194.12: тексты, численность, фигуры

def _vis194_12_problems(nb, build):
    problems = []
    cells = nb['cells']
    if len(cells) != 81:
        problems.append(f'ячеек {len(cells)} != 81')
    ids = [_cell_id(c) for c in cells if _cell_id(c)]
    if len(ids) != 81 or len(set(ids)) != 81:
        problems.append(f'id {len(ids)}/{len(set(ids))} != 81 уникальных')
    base = _base_cells(nb)
    if len(base) != 72:
        problems.append(f'базовых ячеек {len(base)} != 72')
    marked = [c for c in cells if (c.get('metadata') or {}).get('slideshow')]
    if len(marked) != 17:
        problems.append(f'меток {len(marked)} != 17')
    kinds = Counter((c.get('metadata') or {})['slideshow'].get('slide_type') for c in marked)
    if dict(kinds) != {'slide': 14, 'fragment': 3}:
        problems.append(f'метки {dict(kinds)} != 14 slide + 3 fragment')
    new_cells = [c for c in cells if _cell_id(c) in NEW_MD]
    if len(new_cells) != 9:
        problems.append(f'новых md-ячеек {len(new_cells)} != 9')
    marked_base = [c for c in marked if _cell_id(c) not in NEW_MD]
    if len(marked_base) != 8:
        problems.append(f'помеченных существующих {len(marked_base)} != 8')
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
    if len(NUM_SOURCES) != 66:
        problems.append(f'NUM_SOURCES: токенов {len(NUM_SOURCES)} != 66')
    for tok, idx in NUM_SOURCES.items():
        if _num_norm(tok) not in _base_text(idx, nb):
            problems.append(f'число {tok!r} не подтверждено источником c{idx}')
        if tok not in toks:
            problems.append(f'токен {tok!r} из NUM_SOURCES не встречается в тезисах')
    extra = sorted(toks - set(NUM_SOURCES) - EXCLUDED_TOKENS)
    if extra:
        problems.append(f'числовые токены без источника: {extra}')
    return problems


def _manifest_12_problems(cur, old):
    """Манифест l12 после перевыгонки: только sha/cache + тайминги interact; содержимое (figures, имена, sha,
    plotly-кадры, tool/requirements/docker) == PKG_BASE; переименований нет."""
    problems = []
    if len(cur['figures']) != 14 or len(cur['interact']) != 5:
        problems.append(f'l12: figures/interact {len(cur.get("figures", []))}/{len(cur.get("interact", []))} != 14/5')
        return problems
    if cur['tool_sha256'] != old['tool_sha256'] or cur['tool_sha256'] != TOOL_SHA:
        problems.append('l12: tool_sha256 изменился')
    for k in ('requirements_sha256', 'docker_image_id'):
        if cur[k] != old[k]:
            problems.append(f'l12: {k} изменился')
    if cur['figures'] != old['figures']:
        problems.append('l12: figures изменились (переименований/новых фигур быть не должно)')
    if _strip_t(cur['interact']) != _strip_t(old['interact']):
        problems.append('l12: interact изменились сверх таймингов')
    if sorted(_man_files_12(cur)) != sorted(_man_files_12(old)):
        problems.append('l12: набор имён файлов изменился')
    return problems


def test_194_12_texts_composition_figures(built_site):
    """VIS-194.12: 14 слайдов §3 (title/layout/tc/frag/cells/figs/section; hero == []); 81 ячейка, 81 id, 17 меток
    (14 slide + 3 fragment; 8 существующих + 9 новых md), 72 + 9; 9 тезисов == §4 (sha/tc/bold-лид у slide,
    пункты 3–5, без ATX, якорь after); NUM_SOURCES 66 токенов подтверждены source+outputs базовых ячеек, лишних нет;
    новых фигур нет (манифест l12: 14 figures / 5 interact, содержимое == PKG_BASE, переименований нет); static-файлы +
    plotly-кадры + numbers.md + report + baseline + preview байт-в-байт PKG_BASE. Детекторы: подмена числа/тезиса,
    удаление пункта, 6 пунктов, ATX, лишняя/снятая метка, сдвинутый якорь, чужая sha — красные."""
    m26 = _m26()
    viz = _mod('viz_vis26_12_194', TESTS / 'test_VIZ_figures.py')
    _, _manifest, datas = m26._env(built_site)
    d = datas['l12']
    slides = d['deck']['slides']
    by_i = {c['i']: c for c in d['cells']}
    assert len(slides) == 14
    assert [s['text_chars'] for s in slides] == TC
    assert [s['fragments'] for s in slides] == FRAGMENTS
    assert [s['figures'] for s in slides] == FIGS
    assert [s['title'] for s in slides] == TITLES
    assert [s['layout'] for s in slides] == LAYOUTS
    assert [s['section'] for s in slides] == SECTIONS
    assert len(d['cells']) == 81
    for n, ids_ in CARDS.items():
        got = [by_i[i].get('id') for i in slides[n]['cells']]
        assert got == ids_, (n, got)
    heroes = [(s['n'], next(by_i[i]['id'] for i in s['cells'] if by_i[i].get('figures')))
              for s in slides if s['layout'] == 'hero']
    assert heroes == []
    build = _mod('env_build_vis26_12_194', ROOT / 'env' / 'build.py')
    for s in slides:
        md = [by_i[i].get('source') or '' for i in s['cells'] if by_i[i].get('type') == 'markdown']
        assert sum(build._text_chars(x) for x in md) == s['text_chars'], s['n']
    nb = _nb()
    got = _vis194_12_problems(nb, build)
    assert got == [], got[:12]
    man = json.loads((FIG / 'l12' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l12/manifest.json').decode('utf-8'))
    assert _manifest_12_problems(man, base_man) == [], _manifest_12_problems(man, base_man)[:5]
    assert sorted(f['cell'] for f in man['figures']) == sorted(f['cell'] for f in base_man['figures'])
    for f in man['figures']:
        assert f['cell'] not in NEW_MD
        for side_key in ('light', 'dark'):
            rel = f'figures/l12/{f[side_key]}'
            cur_b = (ROOT / rel).read_bytes()
            assert hashlib.sha256(cur_b).hexdigest() == f[f'{side_key}_sha256'], rel
            assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    for name in sorted(set(_man_files_12(base_man))):
        rel = f'figures/l12/{name}'
        cur_b = (ROOT / rel).read_bytes()
        assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    assert (ROOT / 'figures/l12/numbers.md').read_bytes() == \
        _git_bytes(PKG_BASE, 'figures/l12/numbers.md'), 'figures/l12/numbers.md: не байт-в-байт PKG_BASE'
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
    c = _by_id(mut['cells'], 'vis26-12-naive')
    c['source'] = [x.replace('26%', '27%') for x in c['source']]
    assert c['source'] != _by_id(nb['cells'], 'vis26-12-naive')['source']
    assert _vis194_12_problems(mut, build), 'подмена числа тезиса не поймана'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-12-why')
    c['source'] = c['source'][:2] + c['source'][3:]
    assert _vis194_12_problems(mut, build), 'удаление пункта не поймано'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-12-why')
    c['source'] = c['source'][:-1] + ['- шестой пункт\n', c['source'][-1]]
    assert _vis194_12_problems(mut, build), '6 пунктов (>5) не поймано'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-12-power')
    c['source'] = ['### Зачем\n', '\n'] + list(c['source'])
    assert _vis194_12_problems(mut, build), 'ATX-заголовок в новой md не пойман'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'gen001').setdefault('metadata', {})['slideshow'] = {'slide_type': 'slide'}
    assert _vis194_12_problems(mut, build), 'лишняя метка (gen001) не поймана'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'gen000')['metadata'].pop('slideshow', None)
    assert _vis194_12_problems(mut, build), 'снятая метка (gen000) не поймана'
    mut = copy.deepcopy(nb)
    cs = mut['cells']
    i = next(k for k, c in enumerate(cs) if _cell_id(c) == 'vis26-12-why')
    cs[i], cs[i - 1] = cs[i - 1], cs[i]
    assert _vis194_12_problems(mut, build), 'сдвиг якоря vis26-12-why не пойман'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'vis26-12-analyze')['metadata']['id'] = 'vis26-12-a'
    assert _vis194_12_problems(mut, build), 'подмена id не поймана'


# ---------------------------------------------------------------- VIS-194.12 (Chrome): замер 12

@pytest.fixture(scope='module')
def facts26_12(built_site):
    """Chrome-замер 12 (14 слайдов, 1280×900): факты страницы `_PAGE_JS` test_VIS19 (как facts26_10)."""
    v19 = _mod('vis19_for_vis26_12', TESTS / 'test_VIS19.py')
    env26 = pytest.importorskip('test_ENV26')
    if not env26._find_browser():
        pytest.skip('нет headless-браузера')
    env_dir, _manifest, _datas = _m26()._env(built_site)
    facts = {}
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            for n in range(14):
                v19._open_slide(env26, cdp, origin, 'l12', n)
                facts[str(n)] = env26._evaluate(cdp, v19._PAGE_JS)
    out = ROOT / 'site_out' / 'vis26-12-shots'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'tester-browser-facts.json').write_text(json.dumps(facts, ensure_ascii=False), encoding='utf-8')
    return facts


def test_vis194_12_browser_fill_overflow(built_site, facts26_12):
    """VIS-194.12 (Chrome 14 слайдов, 1280×900): порог fill.min_ratio = 0,5 не понижен; fill < 0,5 у не-title —
    ровно FILL_DEBT_12 (по факту замера, минимум FILL_MIN_12); авто-ужатия нет кроме SHRUNK_OK_12 (2, 6, 8, 9, 11);
    переполнений/горизонтального скролла нет (`_page_contract_problems` == []); minNonScript = 20;
    bodyClientWidth = 1824; точки 14, «N / 14», block-label == section; hero нет; пилотные реестры 02/16 не расширены."""
    tokens = json.loads((ROOT / 'design' / 'tokens.json').read_text(encoding='utf-8'))
    assert tokens['slide']['fill']['min_ratio'] == 0.5, 'порог fill.min_ratio понижен'
    v19 = _mod('vis19_for_vis26_12_det', TESTS / 'test_VIS19.py')
    facts = facts26_12
    assert len(facts) == 14, len(facts)
    assert Counter(f['layout'] for f in facts.values()) == {'title': 5, 'text': 9}
    assert v19._page_contract_problems({'l12': facts}, tokens, tokens['slide']['font']['min']) == []
    got_fill = {int(k) for k, f in facts.items()
                if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
    assert got_fill == set(FILL_DEBT_12), sorted(got_fill)
    fills = {int(k): f['fill'] for k, f in facts.items() if f['layout'] != 'title'}
    assert round(min(fills.values()), 3) == FILL_MIN_12, min(fills.values())
    assert {k for k, v in fills.items() if round(v, 3) == FILL_MIN_12} == set(FILL_MIN_SLIDES_12)
    shrunk = {int(k): f['bodyVar'] for k, f in facts.items() if f['bodyVar'] != '32px'}
    assert shrunk == SHRUNK_OK_12, shrunk
    for k in SHRUNK_OK_12:
        assert facts[str(k)]['titleVar'] == SHRUNK_TITLE_12[k], k
    assert {f['bodyVar'] for k, f in facts.items() if int(k) not in SHRUNK_OK_12} == {'32px'}
    assert {f['titleVar'] for k, f in facts.items() if int(k) not in SHRUNK_OK_12} == {'48px'}
    assert min(f['minNonScript'] for f in facts.values()) == 20
    assert {f['bodyClientWidth'] for f in facts.values()} == {1824}
    _env_dir, _manifest, datas = _m26()._env(built_site)
    for n in range(14):
        f = facts[str(n)]
        assert f['dots'] == 14 and f['numText'] == f'{n + 1} / 14', (n, f.get('dots'), f.get('numText'))
        assert f['blockText'] == datas['l12']['deck']['slides'][n]['section'], n
    assert sum(1 for f in facts.values() if f['layout'] == 'hero') == 0
    # пилотные реестры 02/16 не расширены
    assert set(v19.FILL_BASELINE) == {'l02', 'l16'} and set(v19.SHRUNK_OK) == {'l02', 'l16'}
    assert set(v19.FIGURE_TEXT_DEBT) == {'l02', 'l16'}
    # детекторы: рост долга, новое сжатие, переполнение — красные
    mut = copy.deepcopy(facts)
    mut['1']['fill'] = 0.49       # слайд 1 (text) вне FILL_DEBT_12 — рост долга
    grown = {int(k) for k, f in mut.items()
             if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
    assert grown != set(FILL_DEBT_12), 'рост fill-долга вне FILL_DEBT_12 не пойман'
    mut = copy.deepcopy(facts)
    mut['1']['bodyVar'] = '28px'
    assert {int(k): f['bodyVar'] for k, f in mut.items() if f['bodyVar'] != '32px'} != SHRUNK_OK_12, \
        'новое сжатие не поймано'
    mut = copy.deepcopy(facts)
    mut['1']['indicator'] = True
    assert v19._page_contract_problems({'l12': mut}, tokens, tokens['slide']['font']['min']), \
        'переполнение слайда не поймано'


# ---------------------------------------------------------------- VIS-195.12: производство 12

def _vis195_12_problems(nb, ai):
    problems = []
    cells = nb['cells']
    ids = [_cell_id(c) for c in cells if _cell_id(c)]
    if len(cells) != 81 or len(ids) != 81 or len(set(ids)) != 81:
        problems.append(f'ячеек/id {len(cells)}/{len(ids)}/{len(set(ids))} != 81/81/81')
    base = _base_cells(nb)
    if len(base) != 72:
        problems.append(f'базовых ячеек {len(base)} != 72')
    marked = [c for c in cells if (c.get('metadata') or {}).get('slideshow')]
    if len(marked) != 17:
        problems.append(f'меток {len(marked)} != 17')
    if Counter((c.get('metadata') or {})['slideshow'].get('slide_type') for c in marked) != {'slide': 14, 'fragment': 3}:
        problems.append('метки не 14 slide + 3 fragment')
    for cid, kind in OLD_MARKS.items():
        c = _by_id(cells, cid)
        if c is None or (c.get('metadata') or {}).get('slideshow') != {'slide_type': kind}:
            problems.append(f'{cid}: метка != {kind}')
    ins = {cid for _, cid in ai.PINNED_EDITS_VIS26['new']}
    if not set(NEW_MD) <= ins or not ins <= set(ai.INSERTED_CELL_IDS):
        problems.append('новые id VIS-26 (12) не в INSERTED_CELL_IDS')
    if ai.VIS26_KEYS != ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17']:
        problems.append(f'VIS26_KEYS {ai.VIS26_KEYS} != [01, 16, 03, 04, 05, 06, 07, 09, 10, 12]')
    if len(ai.PINNED_EDITS_VIS26['marks']) != 191 or len(ai.PINNED_EDITS_VIS26['new']) != 303 \
            or ai.PINNED_EDITS_VIS26['cells'] != {}:
        problems.append('слой VIS-26 не 0 cells / 137 marks / 174 new')
    if {k for k, _ in ai.PINNED_EDITS_VIS26['marks']} != {'01', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'}:
        problems.append('marks VIS-26 должны быть у 01, 03, 04, 05, 06, 07, 09, 10 и 12')
    if {k for k, _ in ai.PINNED_EDITS_VIS26['new']} != {'01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'}:
        problems.append('new VIS-26 должны быть у 01, 16, 03, 04, 05, 06, 07, 09, 10 и 12')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['marks'].items() if k == '12') != 8:
        problems.append('меток 12 в слое != 8')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['new'].items() if k == '12') != 9:
        problems.append('новых 12 в слое != 9')
    marks_by = Counter(k for k, _ in ai.PINNED_EDITS_VIS26['marks'])
    if dict(marks_by) != {'01': 24, '03': 21, '04': 13, '05': 19, '06': 18, '07': 14, '08': 9, '09': 9, '10': 11, '11': 5, '12': 8, '13': 10, '14': 11, '15': 8, '17': 11}:
        problems.append(f'слой VIS-26: marks по занятиям {dict(marks_by)} != 24+21+13+19+18+14+9+11+8')
    new_by = Counter(k for k, _ in ai.PINNED_EDITS_VIS26['new'])
    if dict(new_by) != {'01': 28, '16': 2, '03': 25, '04': 22, '05': 21, '06': 25, '07': 19, '08': 30, '09': 9,
                        '10': 14, '11': 15, '12': 9, '13': 17, '14': 18, '15': 17, '17': 32}:
        problems.append(f'слой VIS-26: new по занятиям {dict(new_by)} != 28/2/25/22/21/25/19/9/14/9')
    types_by = Counter(r['cell_type'] for r in ai.PINNED_EDITS_VIS26['new'].values())
    if dict(types_by) != {'markdown': 300, 'code': 3}:
        problems.append(f'слой VIS-26: new по типам {dict(types_by)} != 188 markdown + 3 code')
    if ai._pinned_vis26_layer_errors(ai.resolve_base()) != []:
        problems.append(f'слой VIS-26 красный: {ai._pinned_vis26_layer_errors(ai.resolve_base())[:3]}')
    if ai._pinned_vis26_new_cell_errors('t', '12', nb, ai._pinned_vis26_new_cells('12')) != []:
        problems.append('новые ячейки 12 не проходят _pinned_vis26_new_cell_errors')
    for cid in NEW_MD:
        rec = ai.PINNED_EDITS_VIS26['new'].get(('12', cid))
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
        want_after = (anc.get('id') if anc else None) or AFTER[cid]   # слой AI-ядра: top-level id якоря
        if rec.get('after') != want_after:
            problems.append(f'{cid}: якорь слоя {rec.get("after")!r} != {want_after!r}')
    for rid, kind in OLD_MARKS.items():
        c = _by_id(cells, rid)
        ai_rid = (c.get('id') if c else None) or rid   # слой AI-ядра адресует существующие ячейки по top-level id
        rec = ai.PINNED_EDITS_VIS26['marks'].get(('12', ai_rid))
        if rec is None or rec.get('slideshow') != {'slide_type': kind}:
            problems.append(f'{rid}: метка слоя VIS-26 не {kind}')
    return problems


def test_vis195_12_production(built_site):
    """VIS-195.12: 81 ячейка, 81 id, 17 меток (14 slide + 3 fragment; 8 существующих + 9 новых md); слой VIS-26:
    keys ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'], cells {}, marks 137 (…+8 у 12), new 174 (…+9 md у 12),
    `_pinned_vis26_layer_errors` == [], `core_files_errors(12)` не применяется; манифест l12: 14 figures / 5 interact,
    `_verify_lesson` == [], notebook_sha256 == sha ноутбука (новый), cache_key сходится (новый), tool/requirements/
    docker прежние; static-файлы + plotly-кадры + numbers.md + report + baseline + preview байт-в-байт PKG_BASE;
    ADR 0047 рев. 28, 0034 рев. 21, 0048 + VIS-26 пакет 12; отчёт 212/206/6/35/400/25/1262, aspect 140/375;
    allowlist 509; tests/README обновлён. Детекторы: подмена sha тезиса/манифеста/ревизии — красные."""
    import _facts
    import allowlist_registry as reg
    ai = _mod('ai_vis26_12', TESTS / 'test_AI_core_untouched.py')
    figbuild = _mod('fig_build_vis26_12', FIG / 'build.py')
    viz = _mod('viz_vis26_12', TESTS / 'test_VIZ_figures.py')
    nb = _nb()
    base = _base_nb()
    got = _vis195_12_problems(nb, ai)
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
    man = json.loads((FIG / 'l12' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l12/manifest.json').decode('utf-8'))
    assert _manifest_12_problems(man, base_man) == [], _manifest_12_problems(man, base_man)[:5]
    assert man['tool_sha256'] == TOOL_SHA and man['tool_sha256'] == _facts.tool_sha()
    nb_sha = hashlib.sha256(NB12.read_bytes()).hexdigest()
    assert nb_sha == NEW_SHA12 and nb_sha != OLD_SHA12 and man['notebook_sha256'] == nb_sha
    assert man['requirements_sha256'] == base_man['requirements_sha256']
    assert man['docker_image_id'] == base_man['docker_image_id']
    key = figbuild._cache_key(man['notebook_sha256'], man['requirements_sha256'], man['tool_sha256'],
                              man['docker_image_id'])
    assert man['cache_key'] == key and man['cache_key'] == NEW_CACHE12 and man['cache_key'] != OLD_CACHE12 \
        == base_man['cache_key']
    assert figbuild._manifest_ok(FIG / 'l12' / 'manifest.json', key)
    assert figbuild._verify_lesson('l12', figbuild._find_lesson('l12'), FIG / 'l12') == []
    diff = sorted(k for k in set(man) | set(base_man) if man.get(k) != base_man.get(k))
    assert {'cache_key', 'notebook_sha256'} <= set(diff) <= {'cache_key', 'notebook_sha256', 'interact'}, diff
    for name in sorted(set(_man_files_12(man))):
        rel = f'figures/l12/{name}'
        cur_b = (ROOT / rel).read_bytes()
        assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    assert (ROOT / 'figures/l12/numbers.md').read_bytes() == \
        _git_bytes(PKG_BASE, 'figures/l12/numbers.md'), 'figures/l12/numbers.md: не байт-в-байт PKG_BASE'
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
    for tok in ('VIS-26, пакет 12', '14 слайдов', '81 ячейка', '17 меток', '9 новых md', '495', '143/312/21/19',
                'героев 19', 'VIS-26 marks 191 / new 303'):
        assert tok in d8, f'ADR 0047 D8: нет «{tok}»'
    d31 = adr34.split('### D3.1', 1)[1].split('### D4', 1)[0]
    for tok in ('VIS-26, пакет 12', '14 слайдов', '81 ячейка', '17 меток', '9 новых md', '495', '143/312/21/19',
                '7 секций', 'ядро'):
        assert tok in d31, f'ADR 0034 D3.1: нет «{tok}»'
    for tok in ('VIS-26, пакет 12', 'VIS-193.12', 'VIS-196.12', 'FILL_DEBT_12', '14 слайдов', '81 ячейка',
                'SHRUNK_OK_12', '143/312/21/19', 'slides-only'):
        assert tok in adr48, f'ADR 0048: нет «{tok}»'
    env01 = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    assert reg.registry_problems(env01) == [] and reg.block_problems(env01, 'VIS-26') == []
    assert len(reg.flatten(reg.BLOCKS)) == 509   # VIS-21: +4 rx (блок VIS-21 перед VIS-18)
    readme = (TESTS / 'README.md').read_text(encoding='utf-8')
    assert 'test_VIS26_12.py' in readme and 'VIS-26, пакет 12' in readme
    # --- детекторы
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-12-power')
    c['source'] = [x.replace('0.107', '0.108') for x in c['source']]
    assert _vis195_12_problems(mut, ai), 'подмена sha нового тезиса (12) не поймана'
    ai2 = _mod('ai_vis26_12_b', TESTS / 'test_AI_core_untouched.py')
    ai2.PINNED_EDITS_VIS26['new'][('12', 'vis26-12-analyze')]['sha256'] = '0' * 64
    assert ai2._pinned_vis26_layer_errors(ai2.resolve_base()), 'подмена sha записи VIS-26 (12) не поймана'
    ai3 = _mod('ai_vis26_12_c', TESTS / 'test_AI_core_untouched.py')
    ai3.INSERTED_CELL_IDS = frozenset(x for x in ai3.INSERTED_CELL_IDS if x != 'vis26-12-power')
    assert ai3._pinned_vis26_layer_errors(ai3.resolve_base()), 'удаление id 12 из INSERTED_CELL_IDS не поймано'
    bad = copy.deepcopy(man)
    bad['notebook_sha256'] = '0' * 64
    assert bad['cache_key'] != figbuild._cache_key(bad['notebook_sha256'], bad['requirements_sha256'],
                                                   bad['tool_sha256'], bad['docker_image_id']), \
        'подмена notebook_sha256 манифеста l12 не поймана'
    tmp = ROOT / 'site_out' / 'vis26-12-shots' / 'tmp'
    tmp.mkdir(parents=True, exist_ok=True)
    p = tmp / 'manifest-bad.json'
    p.write_text(json.dumps(bad), encoding='utf-8')
    assert not figbuild._manifest_ok(p, bad.get('cache_key') or ''), 'подмена notebook_sha256 манифеста не поймана'
    bad = copy.deepcopy(man)
    bad['cache_key'] = '0' * 64
    assert not figbuild._manifest_ok(FIG / 'l12' / 'manifest.json', bad['cache_key']), 'STALE cache_key не пойман'
    assert _facts.adr_revision_of(adr47.replace('ревизия 34', 'ревизия 28', 1)) == 28
    assert _facts.adr_revision_of(adr34.replace('ревизия 27', 'ревизия 21', 1)) == 21


# ---------------------------------------------------------------- VIS-196.12: границы 12

REBASE_NODES_12 = [
    'tests/test_VIS26_08.py', 'tests/test_VIS26_11.py', 'tests/test_VIS136.py',
    'tests/test_AI_core_untouched.py', 'tests/test_VIS26.py', 'tests/test_VIS26_01.py', 'tests/test_VIS26_16.py',
    'tests/test_VIS26_03.py', 'tests/test_VIS26_04.py', 'tests/test_VIS26_05.py', 'tests/test_VIS26_06.py',
    'tests/test_VIS26_07.py', 'tests/test_VIS26_09.py', 'tests/test_VIS26_10.py', 'tests/test_VIS26_12.py', 'tests/test_VIS26_13.py',
    'tests/test_VIS26_14.py', 'tests/test_VIS26_15.py',
    'tests/test_VIS30.py', 'tests/test_VIS09b.py', 'tests/test_VIS09c.py', 'tests/test_VIS09d.py',
    'tests/test_VIS09e.py', 'tests/test_VIS09f.py', 'tests/test_VIS11.py', 'tests/test_VIS13.py',
    'tests/test_VIS16.py', 'tests/test_VIS17.py', 'tests/test_VIS18.py', 'tests/test_VIS19.py',
    'tests/test_VIS20.py', 'tests/test_VIS22.py', 'tests/test_VIS25.py', 'tests/test_VIS27.py',
    'tests/test_VIS28.py', 'tests/test_VIS08a.py', 'tests/README.md', 'tests/test_VIS21.py',
    'tests/test_VIS23.py', 'tests/test_VIS24.py', 'tests/test_VIS29.py', 'tests/test_VIS07.py',
    'tests/test_ENV06.py', 'tests/test_ENV40.py', 'tests/test_ENV67.py', 'tests/test_ENV31.py',
    'tests/test_ENV33.py', 'tests/test_ENV57c.py', 'tests/site_build_helper.py', 'tests/_facts.py',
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
    r'^1\. Дизайн и анализ экспериментов/12\.[^/]+/lecture\.ipynb$',
    r'^figures/l12/manifest\.json$',
    r'^specs/VIS-26-12\.md$',
    r'^tests/test_VIS26_12\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-12\.md$',
    r'^reports/cycles/VIS-26-12-round-\d+\.json$',
    r'^tests/README\.md$',
    r'^docs/decisions/(0034-lecture-environment|0047-visual-language|0048-slide-rules|0049-slides-only-layer)\.md$',
    r'^1\. Дизайн и анализ экспериментов/15\.[^/]+/lecture\.ipynb$',
    r'^figures/l15/manifest\.json$',
    r'^specs/VIS-26-15\.md$', r'^tests/test_VIS26_15\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-15\.md$', r'^reports/cycles/VIS-26-15-round-\d+\.json$',
    r'^tests/(test_VIS26(_01|_16|_03|_04|_05|_06|_07|_09|_10|_12)?|test_AI_core_untouched|test_VIS30|test_VIS17|test_VIS16|'
    r'test_VIS09b|test_VIS09c|test_VIS09d|test_VIS09e|test_VIS09f|test_VIS11|test_VIS13|test_VIS18|test_VIS19|test_VIS20|'
    r'test_VIS22|test_VIS25|test_VIS27|test_VIS28|test_VIS08a|test_VIS21|test_VIS23|test_VIS24|test_VIS29|test_VIS07|'
    r'test_ENV06|test_ENV40|test_ENV67|test_ENV31|test_ENV33|test_ENV57c|_facts)\.py$',
    # принятые слои вне VIS-26, попавшие в diff от PKG_BASE при сборке пакета (исторические треки)
    r'^(IMPROVEMENT-BACKLOG\.md|docs/PROGRESS\.md)$',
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


def test_vis196_12_boundaries(built_site):
    """VIS-196.12: дифф от PKG_BASE ('d6ad7512') ⊆ разрешённых путей §8; ноутбуки других занятий и практики равны
    PKG_BASE; существующие 72 ячейки 12 (cell_type/source/outputs/execution_count/id) байт-в-байт, metadata байт-в-байт
    кроме slideshow у 8 (все slide), прочих меток нет; 9 новых md — ровно {cell_type, metadata{id, slideshow}, source}
    без top-level id; l12-sources последняя и vis26-12-avito предпоследняя; TOC 18 пунктов (17 блоков), чтение 12,
    групп ENV-06 12 — 2; figures/l12 изменён только manifest.json; замороженные области не тронуты; assert'ы
    ре-бейзлайн-узлов не уменьшены; слой и мастер не ослаблены; служебные/тяжёлые/code/фигурные без лишних меток."""
    FOREIGN = ('docs/design/course-presentation.docx', 'docs/design/course-presentation.md', 'docs/design/course-presentation.pdf')
    VOICE_FOREIGN = ('docs/design/README.md', 'docs/design/voice-defense-service.md')

    def _voice_foreign(p):
        return p.startswith('docs/design/voice-defense/') or p.startswith('research/voice-agent/') or p in VOICE_FOREIGN

    changed = [x for x in _git('diff', '--name-only', PKG_BASE).decode('utf-8').splitlines()
               if x and x not in FOREIGN and not _voice_foreign(x)]
    outside = sorted(x for x in changed if not any(re.match(rx, x) for rx in ALLOWED_DIFF_RX))
    assert outside == [], f'дифф пакета 12 вне разрешённых путей §8: {outside}'
    nb12_rel = NB12.relative_to(ROOT).as_posix()
    nb13_rel = next(COURSE.glob('13*/lecture.ipynb')).relative_to(ROOT).as_posix()
    nb14_rel = next(COURSE.glob('14*/lecture.ipynb')).relative_to(ROOT).as_posix()
    nb15_rel = next(COURSE.glob('15*/lecture.ipynb')).relative_to(ROOT).as_posix()
    nb11_rel = next(COURSE.glob('11*/lecture.ipynb')).relative_to(ROOT).as_posix()  # VIS-26, пакет 11
    changed_lec = [x for x in _git('diff', '--name-only', PKG_BASE, '--', '1. Дизайн и анализ экспериментов')
                   .decode('utf-8').splitlines() if x]
    nb08_rel = next(COURSE.glob('08*/lecture.ipynb')).relative_to(ROOT).as_posix()
    assert changed_lec == sorted([nb08_rel, nb12_rel, nb13_rel, nb14_rel, nb15_rel, nb11_rel, next(COURSE.glob('17*/lecture.ipynb')).relative_to(ROOT).as_posix(), next(COURSE.glob('01*/lecture.ipynb')).relative_to(ROOT).as_posix(), next(COURSE.glob('02*/lecture.ipynb')).relative_to(ROOT).as_posix(), next(COURSE.glob('04*/lecture.ipynb')).relative_to(ROOT).as_posix()]), f'тронуты другие занятия: {changed_lec}'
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
    assert ids[-1] == 'l12-sources' and ids[-2] == 'vis26-12-avito'
    # TOC 18 пунктов (17 блоков), чтение 12, групп ENV-06 12 — 2
    build = _mod('env_build_vis26_12_196', ROOT / 'env' / 'build.py')
    data = build.build_lesson_data(copy.deepcopy(nb), type('L', (), {'id': 'x', 'slug': 'x'})())
    assert len(data['slides']) == BASE_READING
    m26 = _m26()
    assert len(m26._blocks(data)) == BASE_BLOCKS and len(m26._required(data, 'l12')) == 13
    assert [s['title'] for s in data['deck']['slides']] == TITLES
    assert len(data['deck']['slides']) == 14
    assert len(data['cells']) == 81
    assert len(data.get('groups') or []) == 2, data.get('groups')
    # figures/l12: только manifest.json
    actual_changed = {x for x in _git('diff', '--name-only', PKG_BASE, '--', 'figures/l12')
                      .decode('utf-8').splitlines() if x}
    assert actual_changed == {'figures/l12/manifest.json'}, sorted(actual_changed)
    cur_man = json.loads((FIG / 'l12' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l12/manifest.json').decode('utf-8'))
    assert _manifest_12_problems(cur_man, base_man) == []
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
    assert set(tests_changed) <= set(REBASE_NODES_12), sorted(set(tests_changed) - set(REBASE_NODES_12))
    # assert'ы ре-бейзлайн-узлов не уменьшены
    for rel in REBASE_NODES_12:
        cur_txt = (ROOT / rel).read_text(encoding='utf-8', errors='replace') if (ROOT / rel).is_file() else ''
        base_txt = _git('show', f'{PKG_BASE}:{rel}').decode('utf-8', 'replace')
        if base_txt:
            assert len(re.findall(r'\bassert\b', cur_txt)) >= len(re.findall(r'\bassert\b', base_txt)), rel
    # слой и мастер не ослаблены
    ai = _mod('ai_vis26_12_196', TESTS / 'test_AI_core_untouched.py')
    assert ai._pinned_vis26_layer_errors(ai.resolve_base()) == []
    assert ai._pinned_vis07_layer_errors(ai.resolve_base()) == []
    assert ai._pinned_vis20_layer_errors(ai.resolve_base()) == []
    assert ai.VIS26_KEYS == ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'] \
        and len(ai.PINNED_EDITS_VIS26['new']) == 303 and len(ai.PINNED_EDITS_VIS26['marks']) == 191
    assert m26.VIS26_DONE.get('12') == 'VIS-26' and '12' not in m26.VIS26_DEBT
    assert sum(len(v) for v in m26.VIS26_DEBT.values()) == 0
    assert len(m26.VIS26_DONE) == 17
    mut = copy.deepcopy(data)
    mut['deck']['slides'][4]['title'] = 'чужой титул'
    mut['deck']['slides'][4]['section'] = 'чужой блок'
    assert m26._covered_map(mut, 'l12')['Мощность: число кластеров важнее их размера'] is None, \
        'мастер не ловит пропажу покрытия 12'
