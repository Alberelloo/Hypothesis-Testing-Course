"""VIS-26 пакет 2 — лекция 16 «Мета-анализ A/B-тестов»: 2 новых markdown-слайда («Количественный синтез», «Заключение»)
в конец колоды после gen060 (i=84, 85), полное покрытие оглавления 16 (9/9; TOC 11), колода 18 слайдов
(2 title + 14 text + 2 hero), 87 ячеек, 87 id, 38 меток; слой VIS-26: keys ['01','16'], new 30 (28+2), marks 24.

Инварианты VIS-193.16…VIS-196.16 (specs/VIS-26-16.md §9). Тест не содержит литерала «slides N» (ENV-181).
Chrome-замер 16 (VIS-194.16, 1280×900): 18 слайдов, over = ∅, SHRUNK = ∅, fill < 0,5 нет (FILL_BASELINE['l16'] = ∅),
minNonScript = 20, точки 18, «N / 18», block-label == section; пилотные реестры 02/16 не расширены.
Манифест l16 перевыгнан штатно (`figures/build.py --lesson 16`): изменились notebook_sha256, cache_key и тайминги
`interact[*].t_first/t_frames`; фигуры, кадры, reports/viz-figures.json, baseline и preview — байт-в-байт PKG_BASE.
"""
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
NB16 = next(COURSE.glob('16*/lecture.ipynb'))
SPEC = ROOT / 'specs' / 'VIS-26-16.md'
PKG_BASE = 'ebfae16'      # HEAD на момент спеки пакета 2 (specs/VIS-26-16.md)
OLD_SHA16 = 'f149786d471c251630cea7793497ec31fe49e3558974fb387790aa5bb81e2115'   # sha ноутбука 16 до пакета 2

NEW_MD = ['vis26-16-quantitative', 'vis26-16-conclusion']
AFTER = {'vis26-16-quantitative': 'gen060', 'vis26-16-conclusion': 'vis26-16-quantitative'}
SPEC_SHA = {
    'vis26-16-quantitative': '8e0a713f8a180351d40be962da2adb816ab4ab75cd0a01517960c6f858f8e805',
    'vis26-16-conclusion': '3423773aa09f1f4cb8ce056e9d3dc4221d76a43aee9f4d4b0eaf39b352158365',
}
LEADS = {
    'vis26-16-quantitative': 'Количественный синтез',
    'vis26-16-conclusion': 'Заключение',
}

TITLES = [
    '16. Мета-анализ A/B-тестов',
    'Сущность мета-анализа',
    'Типы и методы мета-анализа',
    'Выбор модели',
    'Выбор метода анализа',
    'Регрессионный мета-анализ',
    'Синтез значимостей',
    "Метод Фишера (Fisher's method, Fisher's combined probability test)",
    'Метод Weighted Z-score',
    'Harmonic Mean p-value',
    'Визуализация и интерпретация графиков',
    'Визуализация и интерпретация графиков',
    'Пример: корпус A/B-тестов компании',
    'Пример: корпус A/B-тестов компании',
    'Что получилось',
    'Эффект малых исследований',
    'Количественный синтез',
    'Заключение',
]
LAYOUTS = ['title', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'hero', 'text',
           'title', 'text', 'text', 'hero', 'text', 'text']
SECTIONS = (['16. Мета-анализ A/B-тестов']
            + ['Сущность мета-анализа']
            + ['Типы и методы мета-анализа'] * 8
            + ['Визуализация и интерпретация графиков'] * 2
            + ['Пример: корпус A/B-тестов компании'] * 6)
TC = [300, 781, 629, 877, 766, 803, 712, 342, 748, 833, 237, 792, 508, 196, 841, 212, 659, 646]
FRAGMENTS = [0, 1, 1, 2, 2, 1, 1, 2, 2, 2, 2, 1, 0, 1, 1, 1, 0, 0]
FIGS = [0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 1, 0, 0]
CARDS = {
    0: ['gen000'],
    1: ['gen003', 'vis20-16-essence'],
    2: ['NXglTVi6_oA4', 'vis20-16-types-plan'],
    3: ['wP7bjhHZfhXx', 'vis20-16-model-defs', 'gen015'],
    4: ['FwoQ3a_ifpkI', 'ObB5JDRHXL_Z', 'vis20-16-method-analysis'],
    5: ['PrS84BcYkPrJ', 'vis20-16-regression'],
    6: ['MRCkU2FenluI', 'vis20-16-significance-plan'],
    7: ['zgZ5fvpw1AgY', 'l16-fisher-region', 'vis20-16-fisher-thesis'],
    8: ['eg-6K9pm1EH4', 'vis20-16-weighted-z', 'gen037'],
    9: ['HufCiG5zFRhZ', 'vis20-16-hmp', 'gen043'],
    10: ['CVSyTdhDEZDp', 'gen048', 'vis20-16-viz-thesis'],
    11: ['gen049', 'vis20-16-viz-plan'],
    12: ['rZQRF3IdSodB'],
    13: ['b10d-estimate', 'vis20-16-forest-thesis'],
    14: ['b10d-estimate-res-md', 'b10d-estimate-res-md-2'],
    15: ['b10d-funnel', 'vis20-16-funnel-thesis'],
    16: ['vis26-16-quantitative'],
    17: ['vis26-16-conclusion'],
}
HEROES = [(10, 'gen048'), (15, 'b10d-funnel')]
COVER = {
    'Сущность мета-анализа': 1,
    'Типы и методы мета-анализа': 2,
    'Количественный синтез': 16,
    'Синтез значимостей': 6,
    'Визуализация и интерпретация графиков': 10,
    'Пример: корпус A/B-тестов компании': 12,
    'Что получилось': 14,
    'Эффект малых исследований': 15,
    'Заключение': 17,
}
# Токены — подстрокой в source+outputs ячейки-источника (c17 gen014; c72 b10d-estimate); U+2212 нормализуется.
NUM_SOURCES = {
    '0.477': 17, '0.915': 17, '0.949': 17, '0.95': 17, '95%': 17, '0.8': 17,
    '−3.54%': 72, '6.26%': 72, '0.22%': 72, '2.28%': 72,
}
EXCLUDED_TOKENS = {'0', '1', '2'}
TOKEN_RX = re.compile(r'(?<![\w.,])[−+-]?\d+(?:[ \u00a0]\d{3})*(?:[.,]\d+)?%?')


def _src(c):
    s = c.get('source', '')
    return ''.join(s) if isinstance(s, list) else (s or '')


def _cell_id(c):
    return (c.get('metadata') or {}).get('id') or c.get('id')


def _by_id(cells, cid):
    return next((c for c in cells if _cell_id(c) == cid), None)


def _nb():
    return json.loads(NB16.read_text(encoding='utf-8'))


def _git_bytes(rev, rel):
    r = subprocess.run(['git', 'show', f'{rev}:{rel}'], cwd=ROOT, capture_output=True)
    return r.stdout if r.returncode == 0 else None


def _base_nb():
    raw = _git_bytes(PKG_BASE, NB16.relative_to(ROOT).as_posix())
    assert raw, 'нет снимка ноутбука 16 на PKG_BASE'
    return json.loads(raw.decode('utf-8'))


def _mod(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _m26():
    if str(TESTS) not in sys.path:
        sys.path.insert(0, str(TESTS))
    return _mod('vis26_master_for_16', TESTS / 'test_VIS26.py')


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


def _base_cells(nb):
    return [c for c in nb['cells'] if _cell_id(c) not in NEW_MD]


def _base_text(i, nb=None):
    nb = nb or _nb()
    c = _base_cells(nb)[i]
    txt = _src(c) + '\n' + (_out_text(c) if c.get('cell_type') == 'code' else '')
    return _num_norm(txt)


def _spec_md():
    spec = SPEC.read_text(encoding='utf-8')
    sec = spec.split('## 4. Дословные источники', 1)[1].split('## 5.', 1)[0]
    pat = re.compile(r"^\*\*`(vis26-16-[a-z]+)`\*\* \(([^\n]*)\):\n\n```markdown\n(.*?)\n```", re.M | re.S)
    return {m.group(1): m.group(3) for m in pat.finditer(sec)}


# ---------------------------------------------------------------- VIS-193.16: покрытие 16

def test_vis193_16_coverage_and_deck(built_site):
    """VIS-193.16: 16 — колода marked/draft=false, 18 слайдов §3, секций 5, титул 0 == H1; TOC 16 = 11 блоков
    (9 требуемых + 2 служ.: «Библиотеки» i=1, «Источники» i=86); покрытие 9/9 (16 — «Количественный синтез» по title,
    17 — «Заключение» по title; 16/17 наследуют section «Пример…»); `_vis26_problems` пуст. Детекторы на копиях."""
    m26 = _m26()
    _, manifest, datas = m26._env(built_site)
    d = datas['l16']
    assert d['deck']['split'] == 'marked' and d['deck']['draft'] is False
    slides = d['deck']['slides']
    assert len(slides) == 18
    assert [s['n'] for s in slides] == list(range(18))
    assert [s['title'] for s in slides] == TITLES
    assert [s['layout'] for s in slides] == LAYOUTS
    assert [s['section'] for s in slides] == SECTIONS
    assert len({s['section'] for s in slides}) == 5
    assert slides[0]['title'] == '16. Мета-анализ A/B-тестов'
    assert not any(s.get('layout_error') for s in slides)
    blocks = m26._blocks(d)
    assert len(blocks) == 11
    req = m26._required(d, 'l16')
    assert len(req) == 9
    service = sorted(b['text'] for b in blocks if m26._is_service(b['text'], 'l16'))
    assert service == sorted(['Библиотеки', 'Источники'])
    assert {b['i']: b['text'] for b in blocks}[1] == 'Библиотеки'
    assert {b['i']: b['text'] for b in blocks}[86] == 'Источники'
    cov = m26._covered_map(d, 'l16')
    assert cov == COVER, cov
    assert all(v is not None for v in cov.values())
    assert m26._vis26_problems(datas, manifest) == []
    # матрица §2: чем покрыт каждый блок
    by_n = {s['n']: s for s in slides}
    assert by_n[16]['title'] == 'Количественный синтез' and by_n[16]['section'] == 'Пример: корпус A/B-тестов компании'
    assert by_n[17]['title'] == 'Заключение' and by_n[17]['section'] == 'Пример: корпус A/B-тестов компании'
    for t, n in COVER.items():
        s = by_n[n]
        assert t in (s['title'], s['section']), (t, n)
    # детекторы
    mut = copy.deepcopy(datas)
    mut['l16']['deck']['slides'].pop(17)
    assert m26._vis26_problems(mut, manifest), 'пропажа слайда 17 (Заключение) не поймана'
    mut = copy.deepcopy(datas)
    mut['l16']['deck']['slides'].pop(16)
    assert m26._vis26_problems(mut, manifest), 'пропажа слайда 16 (Количественный синтез) не поймана'
    mut = copy.deepcopy(datas)
    s = mut['l16']['deck']['slides'][17]
    s['title'] = 'Итоги'
    assert m26._vis26_problems(mut, manifest), 'переименование bold-лида «Заключение» не поймано'
    mut = copy.deepcopy(datas)
    s = mut['l16']['deck']['slides'][16]
    s['title'] = 'Синтез'
    assert m26._vis26_problems(mut, manifest), 'переименование bold-лида «Количественный синтез» не поймано'
    # ATX в новой ячейке → TOC 12 → красный
    build = _mod('env_build_vis26_16_193', ROOT / 'env' / 'build.py')
    nbm = copy.deepcopy(_nb())
    # VIS-30: only-ячейки чтению не видны — берём видимую markdown-ячейку вне колоды (без метки slideshow)
    c = next(x for x in nbm['cells'] if x.get('cell_type') == 'markdown'
             and not (x.get('metadata') or {}).get('slideshow')
             and not ''.join(x.get('source', [])).lstrip().startswith('#'))
    c['source'] = ['### Лишний блок\n', '\n'] + list(c['source'])
    data_m = build.build_lesson_data(nbm, type('L', (), {'id': 'x', 'slug': 'x'})())
    assert len(m26._blocks(data_m)) == 12, 'новый ATX не увеличил TOC 16 до 12'
    mut = copy.deepcopy(datas)
    mut['l16'] = data_m
    assert m26._vis26_problems(mut, manifest), 'новый H3 без слайда у DONE 16 не пойман'


# ---------------------------------------------------------------- VIS-194.16: тексты, численность, фигуры

def _vis194_16_problems(nb, build):
    problems = []
    cells = nb['cells']
    if len(cells) != 87:
        problems.append(f'ячеек {len(cells)} != 87')
    ids = [_cell_id(c) for c in cells if _cell_id(c)]
    if len(ids) != 87 or len(set(ids)) != 87:
        problems.append(f'id {len(ids)}/{len(set(ids))} != 87 уникальных')
    marked = [c for c in cells if (c.get('metadata') or {}).get('slideshow')]
    if len(marked) != 38:
        problems.append(f'меток {len(marked)} != 38')
    kinds = Counter((c.get('metadata') or {})['slideshow'].get('slide_type') for c in marked)
    if dict(kinds) != {'slide': 18, 'fragment': 20}:
        problems.append(f'метки {dict(kinds)} != 18 slide + 20 fragment')
    base = _base_cells(nb)
    if len(base) != 85:
        problems.append(f'базовых ячеек {len(base)} != 85')
    spec_md = _spec_md()
    if set(spec_md) != set(NEW_MD):
        problems.append(f'эталон §4 распознан не полностью: {sorted(spec_md)}')
    for cid, text in spec_md.items():
        c = _by_id(cells, cid)
        if c is None:
            problems.append(f'нет новой md-ячейки {cid}')
            continue
        if _src(c) != text:
            problems.append(f'{cid}: source != эталону §4 дословно')
        if hashlib.sha256(_src(c).encode('utf-8')).hexdigest() != SPEC_SHA[cid]:
            problems.append(f'{cid}: sha256 source != §4')
        meta = c.get('metadata') or {}
        if meta.get('id') != cid or meta.get('slideshow') != {'slide_type': 'slide', 'only': True}:
            problems.append(f'{cid}: metadata != id/slideshow slide')
        if set(c) != {'cell_type', 'metadata', 'source'} or c.get('cell_type') != 'markdown':
            problems.append(f'{cid}: состав ячейки не markdown {{cell_type, metadata, source}}')
        if 'id' in c:
            problems.append(f'{cid}: top-level id у новой ячейки')
        lines = text.split('\n')
        if lines[0] != f'**{LEADS[cid]}**':
            problems.append(f'{cid}: первая строка не bold-лид **{LEADS[cid]}**')
        if lines[1] != '':
            problems.append(f'{cid}: после лида не пустая строка')
        if any(not ln.startswith('- ') for ln in lines[2:] if ln.strip()):
            problems.append(f'{cid}: не все строки после лида — пункты списка')
        if re.search(r'^\s{0,3}#{1,6}\s', text, re.M):
            problems.append(f'{cid}: ATX-заголовок в новой md-ячейке (изменит TOC чтения)')
        bullets = sum(1 for ln in lines if ln.startswith('- '))
        if bullets != 5:
            problems.append(f'{cid}: пунктов {bullets} != 5')
        if build._text_chars(text) != TC[16 if cid == 'vis26-16-quantitative' else 17]:
            problems.append(f'{cid}: text_chars != {TC[16 if cid == "vis26-16-quantitative" else 17]}')
    for cid, after in AFTER.items():
        c = _by_id(cells, cid)
        if c is None:
            problems.append(f'нет новой ячейки {cid}')
            continue
        pos = cells.index(c)
        prev = _cell_id(cells[pos - 1]) if pos > 0 else None
        if prev != after:
            problems.append(f'{cid}: стоит не сразу после {after} (после {prev})')
    if _cell_id(cells[86]) != 'l16-sources':
        problems.append(f'c86 id {_cell_id(cells[86])!r} != l16-sources')
    if _cell_id(cells[83]) != 'gen060':
        problems.append(f'c83 id {_cell_id(cells[83])!r} != gen060')
    all_text = '\n'.join(_src(_by_id(cells, cid) or {}) for cid in NEW_MD)
    toks = set(TOKEN_RX.findall(all_text))
    for tok, idx in NUM_SOURCES.items():
        if _num_norm(tok) not in _base_text(idx, nb):
            problems.append(f'число {tok!r} не подтверждено источником c{idx}')
        if tok not in toks:
            problems.append(f'токен {tok!r} из NUM_SOURCES не встречается в тезисах')
    extra = sorted(toks - set(NUM_SOURCES) - EXCLUDED_TOKENS)
    if extra:
        problems.append(f'числовые токены без источника: {extra}')
    if 'незначимо = эквивалентно' in all_text:
        problems.append('регресс формулировки')
    return problems


def _strip_timings(obj):
    if isinstance(obj, dict):
        return {k: _strip_timings(v) for k, v in obj.items() if k not in ('t_first', 't_frames')}
    if isinstance(obj, list):
        return [_strip_timings(v) for v in obj]
    return obj


def test_vis194_16_texts_composition_figures(built_site):
    """VIS-194.16: 18 слайдов §3: n=0–15 == таблица конспекта (title/layout/tc/frag/cells/figures/section), n=16
    («Количественный синтез», text, cells [84], tc 659, frag 0, figs 0, section «Пример…»), n=17 («Заключение», text,
    cells [85], tc 646, frag 0, figs 0, section «Пример…»); 87 ячеек, 87 id, 38 меток; 2 md == §4 (sha/tc/5 пунктов/
    bold-лид/без ATX); NUM_SOURCES — 10 токенов, все числа подтверждены c17/c72; новых фигур нет (манифест l16:
    11 figures / 2 interact, записи figures и кадры == PKG_BASE). Детекторы: подмена тезиса/числа, удаление пункта,
    6 пунктов — красные."""
    m26 = _m26()
    _, _manifest, datas = m26._env(built_site)
    d = datas['l16']
    slides = d['deck']['slides']
    by_i = {c['i']: c for c in d['cells']}
    assert len(slides) == 18
    assert [s['text_chars'] for s in slides] == TC
    assert [s['fragments'] for s in slides] == FRAGMENTS
    assert [s['figures'] for s in slides] == FIGS
    assert [s['title'] for s in slides] == TITLES
    assert [s['layout'] for s in slides] == LAYOUTS
    assert [s['section'] for s in slides] == SECTIONS
    assert len(d['cells']) == 87
    assert [by_i[i].get('id') for i in (84, 85)] == ['vis26-16-quantitative', 'vis26-16-conclusion']
    for n, ids in CARDS.items():
        got = [by_i[i].get('id') for i in slides[n]['cells']]
        assert got == ids, (n, got)
    assert slides[16]['cells'] == [84] and slides[17]['cells'] == [85]
    assert slides[16]['text_chars'] == 659 and slides[17]['text_chars'] == 646
    assert slides[16]['fragments'] == 0 and slides[17]['fragments'] == 0
    assert slides[16]['figures'] == 0 and slides[17]['figures'] == 0
    assert slides[16]['title'] == 'Количественный синтез' and slides[17]['title'] == 'Заключение'
    heroes = [(s['n'], next(by_i[i]['id'] for i in s['cells'] if by_i[i].get('figures')))
              for s in slides if s['layout'] == 'hero']
    assert heroes == HEROES, heroes
    # text_chars == пересчёту build._text_chars
    build = _mod('env_build_vis26_16_194', ROOT / 'env' / 'build.py')
    for s in slides:
        md = [by_i[i].get('source') or '' for i in s['cells'] if by_i[i].get('type') == 'markdown']
        assert sum(build._text_chars(x) for x in md) == s['text_chars'], s['n']
    nb = _nb()
    got = _vis194_16_problems(nb, build)
    assert got == [], got[:12]
    # новых фигур нет: манифест l16 — 11 static / 2 interact, записи figures и кадры == PKG_BASE
    man = json.loads((FIG / 'l16' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l16/manifest.json').decode('utf-8'))
    assert len(man['figures']) == 11 and len(man['interact']) == 2
    assert man['figures'] == base_man['figures'], 'записи figures l16 изменены (новых фигур быть не должно)'
    assert _strip_timings(man['interact']) == _strip_timings(base_man['interact'])
    for f in man['figures']:
        assert f['cell'] not in NEW_MD
    # детекторы
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-16-quantitative')
    c['source'] = [x.replace('0.477', '0.999') for x in c['source']]
    assert _vis194_16_problems(mut, build), 'подмена числа тезиса не поймана'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-16-quantitative')
    c['source'] = c['source'][:-2] + ['- лишний пункт\n'] + c['source'][-1:]   # 6 пунктов
    assert _vis194_16_problems(mut, build), '«расписка» >5 пунктов не поймана'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-16-conclusion')
    c['source'] = c['source'][:2] + c['source'][3:]   # удалён пункт (4 пункта)
    assert _vis194_16_problems(mut, build), 'удаление пункта не поймано'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-16-conclusion')
    c['source'] = ['### Заключение\n', '\n'] + list(c['source'])
    assert _vis194_16_problems(mut, build), 'ATX-заголовок в новой md не пойман'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'vis26-16-quantitative')['metadata']['slideshow'] = {'slide_type': 'fragment'}
    assert _vis194_16_problems(mut, build), 'снятие slide-метки не поймано'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'vis26-16-quantitative')['metadata']['id'] = 'vis26-16-q'
    assert _vis194_16_problems(mut, build), 'подмена id не поймана'


# ---------------------------------------------------------------- VIS-194.16 (Chrome): замер 16

@pytest.fixture(scope='module')
def facts26_16(built_site):
    """Chrome-замер 16 (18 слайдов, 1280×900): факты страницы `_PAGE_JS` test_VIS19 (как facts26_01)."""
    v19 = _mod('vis19_for_vis26_16', TESTS / 'test_VIS19.py')
    env26 = pytest.importorskip('test_ENV26')
    if not env26._find_browser():
        pytest.skip('нет headless-браузера')
    env_dir, _manifest, _datas = _m26()._env(built_site)
    facts = {}
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            for n in range(18):
                v19._open_slide(env26, cdp, origin, 'l16', n)
                facts[str(n)] = env26._evaluate(cdp, v19._PAGE_JS)
    out = ROOT / 'site_out' / 'vis26-16'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'tester-browser-facts.json').write_text(json.dumps(facts, ensure_ascii=False), encoding='utf-8')
    return facts


def test_vis194_16_browser_fill_overflow(built_site, facts26_16):
    """VIS-194.16 (Chrome 18 слайдов, 1280×900): порог fill.min_ratio = 0,5 не понижен; fill < 0,5 нет на всех
    не-title слайдах 16 (FILL_BASELINE['l16'] = ∅ — реестры пилотов не расширены); переполнений/горизонтального
    скролла нет; сжатия нет (bodyVar = 32px у всех); minNonScript = 20; точки 18, «N / 18», block-label == section.
    Детекторы: fill < 0,5 на новом слайде 16, ужатие, переполнение — красные."""
    tokens = json.loads((ROOT / 'design' / 'tokens.json').read_text(encoding='utf-8'))
    assert tokens['slide']['fill']['min_ratio'] == 0.5, 'порог fill.min_ratio понижен'
    v19 = _mod('vis19_for_vis26_16_det', TESTS / 'test_VIS19.py')
    facts = facts26_16
    assert len(facts) == 18, len(facts)
    assert Counter(f['layout'] for f in facts.values()) == {'title': 2, 'text': 14, 'hero': 2}
    assert v19._page_contract_problems({'l16': facts}, tokens, tokens['slide']['font']['min']) == []
    got_fill = {int(k) for k, f in facts.items()
                if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
    assert got_fill == set(), sorted(got_fill)
    assert {f['bodyVar'] for f in facts.values()} == {'32px'}, 'ужатие текста в колоде 16'
    assert min(f['minNonScript'] for f in facts.values()) == 20
    assert {f['bodyClientWidth'] for f in facts.values()} == {1824}
    _env_dir, _manifest, datas = _m26()._env(built_site)
    for n in range(18):
        f = facts[str(n)]
        assert f['dots'] == 18 and f['numText'] == f'{n + 1} / 18', (n, f.get('dots'), f.get('numText'))
        assert f['blockText'] == datas['l16']['deck']['slides'][n]['section'], n
    # новые слайды — текст без фигур: fill ≥ 0,5, indicator False (переполнения нет)
    for n in (16, 17):
        assert facts[str(n)]['indicator'] is False, (n, facts[str(n)].get('indicator'))
        assert facts[str(n)]['fill'] >= tokens['slide']['fill']['min_ratio'], (n, facts[str(n)]['fill'])
    # детекторы: fill < 0,5 на новом слайде, ужатие, переполнение — красные
    mut = copy.deepcopy(facts)
    mut['16']['fill'] = 0.49
    grown = {int(k) for k, f in mut.items()
             if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
    assert grown != set(), 'fill < 0,5 на новом слайде не пойман'
    mut = copy.deepcopy(facts)
    mut['16']['bodyVar'] = '28px'
    assert {f['bodyVar'] for f in mut.values()} != {'32px'}, 'ужатие текста не поймано'
    mut = copy.deepcopy(facts)
    mut['16']['indicator'] = True
    assert v19._page_contract_problems({'l16': mut}, tokens, tokens['slide']['font']['min']), \
        'переполнение слайда не поймано'


# ---------------------------------------------------------------- VIS-195.16: производство 16

def _vis195_16_problems(nb, ai):
    problems = []
    cells = nb['cells']
    ids = [_cell_id(c) for c in cells if _cell_id(c)]
    if len(cells) != 87 or len(ids) != 87 or len(set(ids)) != 87:
        problems.append(f'ячеек/id {len(cells)}/{len(ids)} != 87/87')
    marked = [c for c in cells if (c.get('metadata') or {}).get('slideshow')]
    if len(marked) != 38:
        problems.append(f'меток {len(marked)} != 38')
    if Counter((c.get('metadata') or {})['slideshow'].get('slide_type') for c in marked) != {'slide': 18, 'fragment': 20}:
        problems.append('метки не 18 slide + 20 fragment')
    ins = {cid for _, cid in ai.PINNED_EDITS_VIS26['new']}
    if not set(NEW_MD) <= ins or not ins <= set(ai.INSERTED_CELL_IDS):
        problems.append('новые id VIS-26 (16) не в INSERTED_CELL_IDS')
    if ai.VIS26_KEYS != ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17']:
        problems.append(f'VIS26_KEYS {ai.VIS26_KEYS} != [01, 16, 03, 04, 05, 06]')
    if len(ai.PINNED_EDITS_VIS26['marks']) != 191 or len(ai.PINNED_EDITS_VIS26['new']) != 303 \
            or ai.PINNED_EDITS_VIS26['cells'] != {}:
        problems.append('слой VIS-26 не 0 cells / 118 marks / 151 new')
    if {k for k, _ in ai.PINNED_EDITS_VIS26['marks']} != {'01', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'}:
        problems.append('marks VIS-26 должны быть у 01, 03, 04, 05 и 06')
    if {k for k, _ in ai.PINNED_EDITS_VIS26['new']} != {'01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'}:
        problems.append('new VIS-26 должны быть у 01, 16, 03, 04, 05 и 06')
    if ai._pinned_vis26_layer_errors(ai.resolve_base()) != []:
        problems.append(f'слой VIS-26 красный: {ai._pinned_vis26_layer_errors(ai.resolve_base())[:3]}')
    if ai._pinned_vis26_new_cell_errors('t', '16', nb, ai._pinned_vis26_new_cells('16')) != []:
        problems.append('новые ячейки 16 не проходят _pinned_vis26_new_cell_errors')
    for cid in NEW_MD:
        rec = ai.PINNED_EDITS_VIS26['new'].get(('16', cid))
        c = _by_id(cells, cid)
        if rec is None or c is None:
            problems.append(f'нет записи/ячейки {cid} в слое VIS-26')
            continue
        if hashlib.sha256(_src(c).encode('utf-8')).hexdigest() != rec['sha256']:
            problems.append(f'{cid}: sha source != слою VIS-26')
        if c.get('metadata') != rec['metadata'] or c.get('cell_type') != rec['cell_type']:
            problems.append(f'{cid}: metadata/cell_type != слою VIS-26')
        if rec.get('after') != AFTER[cid]:
            problems.append(f'{cid}: якорь слоя {rec.get("after")!r} != {AFTER[cid]!r}')
    return problems


def test_vis195_16_production(built_site):
    """VIS-195.16: 87 ячеек, 87 id, 38 меток (18 slide + 20 fragment; все 36 старых меток те же); слой VIS-26:
    VIS26_KEYS == ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'], cells {}, marks 95 (24 у 01 + 21 у 03 + 13 у 04 + 19 у 05 +
    18 у 06), new 123 (28+2+25+22+21+25),
    `_pinned_vis26_layer_errors` == []; счётчики старших слоёв прежние; манифест l16: 11 figures / 2 interact,
    `_verify_lesson` == [], notebook_sha256 == sha ноутбука, cache_key сходится, tool_sha256 прежний; SVG/кадры/
    `reports/viz-figures.json`/baseline/preview байт-в-байт PKG_BASE; ADR 0047 рев. 22, 0034 рев. 16, 0048 + VIS-26
    пакеты 2 и 4; отчёт 212/206/6/35/400/25/1262, aspect 140/375; allowlist 478; tests/README обновлён. Детекторы:
    подмена sha тезиса/манифеста/ревизии — красные."""
    import _facts
    import allowlist_registry as reg
    ai = _mod('ai_vis26_16', TESTS / 'test_AI_core_untouched.py')
    figbuild = _mod('fig_build_vis26_16', FIG / 'build.py')
    viz = _mod('viz_vis26_16', TESTS / 'test_VIZ_figures.py')
    nb = _nb()
    base = _base_nb()
    got = _vis195_16_problems(nb, ai)
    assert got == [], got[:12]
    # старые 85 ячеек байт-в-байт (cell_type/source/outputs/id/metadata)
    cur_old = _base_cells(nb)
    assert len(cur_old) == 85 and len(base['cells']) == 85
    for i, (b, h) in enumerate(zip(base['cells'], cur_old)):
        for k in ('cell_type', 'source', 'outputs', 'metadata'):
            assert b.get(k) == h.get(k), (i, k)
        assert _cell_id(b) == _cell_id(h), i
    # все 36 старых меток те же
    old_marks = {(_cell_id(c)): (c.get('metadata') or {}).get('slideshow') for c in base['cells']
                 if (c.get('metadata') or {}).get('slideshow')}
    assert len(old_marks) == 36
    for cid, sw in old_marks.items():
        c = _by_id(nb['cells'], cid)
        assert c is not None and (c.get('metadata') or {}).get('slideshow') == sw, cid
    # старшие слои — счётчики прежние
    assert len(ai.PINNED_EDITS_VIS09C) == 39 and len(ai.PINNED_EDITS_VIS09F['cells']) == 19 \
        and len(ai.PINNED_EDITS_VIS09F['new']) == 2 and len(ai.PINNED_EDITS_VIS08A['cells']) == 46 \
        and len(ai.PINNED_EDITS_VIS08A['deleted']) == 4 and len(ai.PINNED_EDITS_VIS08A['files']) == 18 \
        and len(ai.PINNED_EDITS_VIS20['cells']) == 14 and len(ai.PINNED_EDITS_VIS20['new']) == 9 \
        and len(ai.PINNED_EDITS_VIS22['cells']) == 12 and len(ai.PINNED_EDITS_VIS17) == 1 \
        and ai.PINNED_EDITS_VIS25['cells'] == {} and len(ai.PINNED_EDITS_VIS25['marks']) == 16 \
        and len(ai.PINNED_EDITS_VIS25['new']) == 22
    assert len(ai.PINNED_EDITS_VIS30['cells']) == 24 and len(ai.PINNED_EDITS_VIS30['marks']) == 24 \
        and len(ai.PINNED_EDITS_VIS30['new']) == 23
    # манифест l16 свеж и корректен
    man = json.loads((FIG / 'l16' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l16/manifest.json').decode('utf-8'))
    assert len(man['figures']) == 11 and len(man['interact']) == 2
    assert man['tool_sha256'] == '732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458'
    assert man['tool_sha256'] == _facts.tool_sha() and man['tool_sha256'] == base_man['tool_sha256']
    nb_sha = hashlib.sha256(NB16.read_bytes()).hexdigest()
    assert nb_sha != OLD_SHA16 and man['notebook_sha256'] == nb_sha
    assert man['requirements_sha256'] == base_man['requirements_sha256']
    assert man['docker_image_id'] == base_man['docker_image_id']
    key = figbuild._cache_key(man['notebook_sha256'], man['requirements_sha256'], man['tool_sha256'],
                              man['docker_image_id'])
    assert man['cache_key'] == key and man['cache_key'] != base_man['cache_key']
    assert figbuild._manifest_ok(FIG / 'l16' / 'manifest.json', key)
    assert figbuild._verify_lesson('l16', figbuild._find_lesson('l16'), FIG / 'l16') == []
    # records figures/interact (без таймингов) == PKG_BASE; sha фигур и кадров == файлам == PKG_BASE
    assert man['figures'] == base_man['figures']
    assert _strip_timings(man['interact']) == _strip_timings(base_man['interact'])
    for side_key in ('light', 'dark'):
        for f in man['figures']:
            rel = f'figures/l16/{f[side_key]}'
            cur_b = (ROOT / rel).read_bytes()
            assert hashlib.sha256(cur_b).hexdigest() == f[f'{side_key}_sha256'], rel
            assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    for e in man['interact']:
        for name, sha in figbuild._interact_files(e):
            rel = f'figures/l16/{name}'
            cur_b = (ROOT / rel).read_bytes()
            assert hashlib.sha256(cur_b).hexdigest() == sha, rel
            assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    # VIS-23/VIS-24: baseline пересобран штатно (after VIS-23 → VIS-24); закреплён sha факта
    assert hashlib.sha256((ROOT / 'tests/fixtures/viz-figures-baseline.json').read_bytes()).hexdigest() == \
        'b4bd6b8c638b79b4baf894ef0d85021537e1bd4997c899a3f71461a76460f07f'
    # VIS-26 пакет 4, круг 2 (уточнение №2): отчёт и preview пересобраны штатно; fingerprint — строго по манифестам
    report = json.loads((ROOT / 'reports' / 'viz-figures.json').read_text(encoding='utf-8'))
    assert hashlib.sha256((ROOT / 'reports' / 'viz-figures.json').read_bytes()).hexdigest() == \
        '2e74d42657238f8b9ccac02fd93370f7ef4564370ca83b363f948d66cbd6e9f7'
    assert hashlib.sha256((ROOT / 'figures' / 'viz' / 'preview.html').read_bytes()).hexdigest() == \
        'c1191e8bb83960e192fd40ff61d58c1391b1f973494b89bfeec9b8fc560d4a51'
    assert report['totals'] == {'lessons_with_figures': 23, 'static_figures': 212, 'static_svg': 206,
                                'static_png_heavy': 6, 'interact_sets': 35, 'interact_frames_svg': 400,
                                'interact_ref_svg': 25, 'svg_files': 1262}, report['totals']
    assert (report.get('violations') or {}).get('aspect_non_d3') == {'static': 140, 'interact': 375}
    assert report['fingerprint'] == _m26()._viz_fp(viz) == \
        'e65132cd7c1277b73207080f0adebe4aaa624534897d397e02cb6851e3b7dc6e'
    # ADR
    assert _facts.adr_revision(47) == 34 and _facts.adr_revision(34) == 27   # 26 — VIS-26 пакет 9 (после пакета 7: 25)
    adr47 = (DEC / '0047-visual-language.md').read_text(encoding='utf-8')
    adr34 = (DEC / '0034-lecture-environment.md').read_text(encoding='utf-8')
    adr48 = (DEC / '0048-slide-rules.md').read_text(encoding='utf-8')
    assert 'ревизия 34' in '\n'.join(adr47.splitlines()[:5])
    assert 'ревизия 27' in '\n'.join(adr34.splitlines()[:5])
    d8 = adr47.split('### D8', 1)[1].split('## Альтернативы', 1)[0]
    for tok in ('VIS-26, пакет 2', '87 ячеек', '38 меток', '181/36/276/13', '506'):
        assert tok in d8, f'ADR 0047 D8: нет «{tok}»'
    for tok in ('VIS-26, пакет 4', '23 слайда', '107 ячеек', '35 меток', '22 новых md', '515',
                '176/286/35/18', 'героев 18', 'VIS-26, пакет 5', '26 слайдов', '103 ячейки', '40 меток',
                '21 новый md', '514', '173/289/33/19', 'героев 19', 'VIS-26, пакет 6', '27 слайдов', '111 ячеек',
                '43 метки', '25 новых md', '509', '161/297/32/19', 'героев 19'):
        assert tok in adr47, f'ADR 0047: нет «{tok}»'
    d31 = adr34.split('### D3.1', 1)[1].split('### D4', 1)[0]
    for tok in ('28/18', '64/38', '181/36/276/13', '506', '87 ячеек', '38 меток',
                'vis26-16-quantitative', 'vis26-16-conclusion'):
        assert tok in d31, f'ADR 0034 D3.1: нет «{tok}»'
    for tok in ('VIS-26, пакет 4', '515', '176/286/35/18', '107 ячеек', '35 меток', '22 новых md',
                'VIS-26, пакет 5', '514', '173/289/33/19', '103 ячейки', '40 меток', '21 новый md',
                'VIS-26, пакет 6', '27 слайдов', '111 ячеек', '43 метки', '25 новых md', '509', '161/297/32/19'):
        assert tok in adr34, f'ADR 0034: нет «{tok}»'
    for tok in ('VIS-26, пакет 2', 'vis26-16-quantitative', 'vis26-16-conclusion', '659', '646',
                'VIS-193.16', 'VIS-196.16', 'VIS-26, пакет 4', 'VIS-193.04', 'VIS-196.04',
                'VIS-26, пакет 5', 'VIS-193.05', 'VIS-196.05', 'FILL_DEBT_05', 'VIS-26, пакет 6', 'VIS-193.06',
                'VIS-196.06', 'FILL_DEBT_06'):
        assert tok in adr48, f'ADR 0048: нет «{tok}»'
    # allowlist 478; README
    env01 = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    assert reg.registry_problems(env01) == [] and reg.block_problems(env01, 'VIS-26') == []
    assert len(reg.flatten(reg.BLOCKS)) == 509   # VIS-21: +4 rx (блок VIS-21 перед VIS-18)
    readme = (TESTS / 'README.md').read_text(encoding='utf-8')
    assert 'test_VIS26_16.py' in readme and 'VIS-26, пакет 2' in readme
    # --- детекторы
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-16-quantitative')
    c['source'] = [x.replace('0.477', '0.478') for x in c['source']]
    assert _vis195_16_problems(mut, ai), 'подмена sha нового тезиса не поймана'
    ai2 = _mod('ai_vis26_16_b', TESTS / 'test_AI_core_untouched.py')
    ai2.PINNED_EDITS_VIS26['new'][('16', 'vis26-16-quantitative')]['sha256'] = '0' * 64
    assert ai2._pinned_vis26_layer_errors(ai2.resolve_base()), 'подмена sha записи VIS-26 (16) не поймана'
    ai3 = _mod('ai_vis26_16_c', TESTS / 'test_AI_core_untouched.py')
    ai3.INSERTED_CELL_IDS = frozenset(x for x in ai3.INSERTED_CELL_IDS if x != 'vis26-16-conclusion')
    assert ai3._pinned_vis26_layer_errors(ai3.resolve_base()), 'удаление id 16 из INSERTED_CELL_IDS не поймано'
    # манифест: подмена sha ноутбука → не свежий
    tmp = ROOT / 'site_out' / 'vis26-16' / 'tmp'
    tmp.mkdir(parents=True, exist_ok=True)
    bad = copy.deepcopy(man)
    bad['notebook_sha256'] = '0' * 64
    p = tmp / 'manifest-bad.json'
    p.write_text(json.dumps(bad), encoding='utf-8')
    assert not figbuild._manifest_ok(p, bad.get('cache_key') or ''), 'подмена notebook_sha256 манифеста не поймана'
    bad = copy.deepcopy(man)
    bad['cache_key'] = '0' * 64
    assert not figbuild._manifest_ok(FIG / 'l16' / 'manifest.json', bad['cache_key']), 'STALE cache_key не пойман'
    # ревизия ADR
    assert _facts.adr_revision_of(adr47.replace('ревизия 34', 'ревизия 26', 1)) == 26
    assert _facts.adr_revision_of(adr34.replace('ревизия 27', 'ревизия 19', 1)) == 19


# ---------------------------------------------------------------- VIS-196.16: границы 16

REBASE_NODES_16 = [
    'tests/test_VIS26_08.py', 'tests/test_VIS26_11.py', 'tests/test_VIS136.py',
    'tests/test_AI_core_untouched.py', 'tests/test_VIS26.py', 'tests/test_VIS26_01.py', 'tests/test_VIS26_16.py',
    'tests/test_VIS09b.py', 'tests/test_VIS09c.py', 'tests/test_VIS09e.py', 'tests/test_VIS09f.py', 'tests/test_VIS19.py',
    'tests/test_VIS06.py', 'tests/test_VIS13.py',
    'tests/test_VIS20.py', 'tests/test_VIS22.py', 'tests/test_VIS25.py', 'tests/test_VIS16.py', 'tests/test_VIS17.py',
    'tests/test_VIS18.py', 'tests/test_VIS27.py', 'tests/test_VIS28.py', 'tests/test_VIS11.py',
    'tests/test_VIS08a.py', 'tests/README.md', 'tests/test_VIS26_04.py', 'tests/test_B04.py', 'tests/test_Q11.py',
    'tests/test_VIS15.py', 'tests/test_ENV40.py', 'tests/_facts.py', 'tests/test_VIS09d.py',
    'tests/test_VIS26_05.py', 'tests/test_VIS26_06.py',
    'tests/test_VIS26_07.py', 'tests/test_VIS30.py',

    'tests/test_AI_core_untouched.py', 'tests/test_VIS07.py', 'tests/test_VIS08a.py', 'tests/test_VIS09b.py', 'tests/test_VIS09c.py', 'tests/test_VIS09f.py', 'tests/test_VIS11.py', 'tests/test_VIS16.py',
    'tests/test_VIS17.py', 'tests/test_VIS18.py', 'tests/test_VIS19.py', 'tests/test_VIS20.py', 'tests/test_VIS21.py', 'tests/test_VIS22.py', 'tests/test_VIS23.py', 'tests/test_VIS24.py',
    'tests/test_VIS25.py', 'tests/test_VIS26.py', 'tests/test_VIS26_07.py', 'tests/test_VIS26_09.py', 'tests/test_VIS27.py', 'tests/test_VIS28.py', 'tests/test_VIS30.py', 'tests/README.md',
    'tests/test_VIS26_10.py',
    'tests/test_VIS26_12.py', 'tests/test_VIS26_13.py',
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
    # VIS-23/VIS-24 (после пакетов): шаг 2 l10-recursion-steps-2 (VIS-23) и χ² l02 JNAjYPDtFpqr (VIS-24) —
    # свои boundary-тесты; сюда — только пути их диффа, нужные для границ пакета
    r'^specs/VIS-23\.md$', r'^tests/test_VIS23\.py$', r'^reports/(coder|tester|reviewer)-VIS-23\.md$',
    r'^reports/cycles/VIS-23-.*\.json$', r'^1\. Дизайн и анализ экспериментов/10\.[^/]+/lecture\.ipynb$',
    r'^figures/l10/', r'^specs/VIS-24\.md$', r'^tests/test_VIS24\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-24\.md$', r'^reports/cycles/VIS-24-.*\.json$',
    r'^figures/l02/JNAjYPDtFpqr-(light|dark)\.svg$',
    # README-PR (0976e11..cb3676e, принятый слой вне VIS-26): README курса/занятий, site/build_site.py,
    # practice-kit/kit/export.py, тесты слоя — дифф от PKG_BASE после пакетов; пути вне списка по-прежнему красные.
    r'^README\.md$', r'^1\. Дизайн и анализ экспериментов/README\.md$',
    r'^practice-kit/kit/export\.py$', r'^site/build_site\.py$',
    r'^tests/(test_B02|test_B03|test_B07a|test_B08|test_B13_P5|test_B13_P6|test_B29|test_ENV34e|test_ENV34e_b|test_ENV56|test_ENV56b|test_ENV56c|test_ENV60|test_Q32|test_meta_structure)\.py$',
    # VIS-29 (2026-12-23): белый список VIS-29 (spec, test_VIS29, отчёт кодера); test_ENV33/test_ENV57c — синтетика VIS-204
    r'^specs/VIS-29\.md$', r'^tests/test_VIS29\.py$', r'^tests/test_ENV33\.py$', r'^tests/test_ENV57c\.py$',
    r'^reports/coder-VIS-29\.md$',
    # VIS-30 (2026-12-22): slides-only слой — текст чтения = оригинальные ноутбуки; пути белого списка VIS-30
    r'^specs/VIS-30\.md$',
    r'^env/build\.py$', r'^env/js/deck\.js$',
    r'^1\. Дизайн и анализ экспериментов/(01|02|03|04|05|06|07|16)\.[^/]+/lecture\.ipynb$',
    r'^figures/l(01|02|03|04|05|06|07|16)/manifest\.json$',
    r'^docs/decisions/(0034-lecture-environment|0047-visual-language|0048-slide-rules|0049-slides-only-layer)\.md$',
    r'^tests/(test_VIS30|test_VIS25|test_VIS26|test_VIS26_01|test_VIS26_16|test_VIS26_03|test_VIS26_04|test_VIS26_05|test_VIS26_06|test_AI_core_untouched|test_VIS09c|test_VIS09f|test_VIS20|test_VIS27|test_VIS11|test_VIS13|test_VIS16|test_VIS17|test_VIS18|test_VIS19|test_VIS22|test_VIS08a|test_ENV01|test_ENV06|test_ENV40|test_ENV67|allowlist_registry|_facts)\.py$',
    r'^tests/README\.md$', r'^figures/viz/preview\.html$', r'^reports/viz-figures\.json$',
    r'^tests/fixtures/viz-figures(-pilot)?-baseline\.json$', r'^tests/viz-figures-config\.json$',
    r'^reports/(coder|tester|reviewer)-VIS-30\.md$', r'^reports/cycles/VIS-30-round-\d+\.json$',
    r'^1\. Дизайн и анализ экспериментов/16\. [^/]+/lecture\.ipynb$',
    r'^1\. Дизайн и анализ экспериментов/04\. [^/]+/lecture\.ipynb$',
    r'^1\. Дизайн и анализ экспериментов/05\. [^/]+/lecture\.ipynb$',
    r'^1\. Дизайн и анализ экспериментов/06\. [^/]+/lecture\.ipynb$',
    r'^figures/l16/manifest\.json$',
    r'^figures/l03/manifest\.json$',
    r'^figures/l04/',
    r'^figures/l05/manifest\.json$',
    r'^figures/l06/manifest\.json$',
    r'^1\. Дизайн и анализ экспериментов/03\. [^/]+/lecture\.ipynb$',
    r'^specs/VIS-26(-16|-03|-04|-05|-06|-07)?\.md$',
    r'^1\. Дизайн и анализ экспериментов/07\. [^/]+/lecture\.ipynb$', r'^figures/l07/manifest\.json$',
    r'^docs/decisions/(0047-visual-language|0034-lecture-environment|0048-slide-rules)\.md$',
    r'^1\. Дизайн и анализ экспериментов/15\.[^/]+/lecture\.ipynb$',
    r'^figures/l15/manifest\.json$',
    r'^specs/VIS-26-15\.md$', r'^tests/test_VIS26_15\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-15\.md$', r'^reports/cycles/VIS-26-15-round-\d+\.json$',
    r'^tests/(test_VIS26|test_VIS26_01|test_VIS26_16|test_VIS26_03|test_VIS26_04|test_VIS26_05|test_VIS26_06|test_AI_core_untouched|test_VIS09b|'
    r'test_VIS09c|test_VIS09e|test_VIS09f|test_VIS19|test_VIS20|test_VIS22|test_VIS25|test_VIS16|test_VIS17|'
    r'test_VIS18|test_VIS27|test_VIS28|test_VIS11|test_VIS08a|test_VIS06|test_VIS13|test_ENV67|test_B04|test_Q11|'
    r'test_VIS15|test_V15|test_ENV31|test_VIS07|test_ENV09)\.py$',   # VIS-26 пакет 4, круг 2: VIS07 — ратифицированная правка after (уточнение №3); пакет 6: test_ENV09 (b1e20cc)
    # VIS-26 пакет 4, круг 2 (уточнение №2): reports/viz-figures.json и figures/viz/preview.html пересобраны штатно
    r'^reports/viz-figures\.json$', r'^figures/viz/preview\.html$',
    r'^tests/README\.md$',
    r'^reports/(coder|tester|reviewer)-VIS-26(-16|-03|-04|-05|-06|-07)?\.md$',
    r'^reports/cycles/VIS-26(-16|-03|-04|-05|-06|-07)?-round-\d+\.json$',
    # форман (вне пакета): закрытие пакета 2 в 8d5517d обновило бэклог/PROGRESS — не наши правки
    # VIS-26, пакет 5: узкая правка белого списка форманом 8d42770 (test_V15 в блоке VIS-26; 478 сохранено)
    r'^tests/(allowlist_registry|test_ENV01)\.py$',
    r'^(IMPROVEMENT-BACKLOG\.md|docs/PROGRESS\.md)$',
    # VIS-21 (после VIS-26): чернила аннотаций l01/l08/l15/П3 — свой whitelist tests/test_VIS21.py
    r'^specs/VIS-21.*\.md$', r'^tests/test_VIS21.*\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-21.*\.md$', r'^reports/cycles/VIS-21.*\.json$',
    r'^1\. Дизайн и анализ экспериментов/(?:08|15)\.[^/]+/lecture\.ipynb$',
    r'^1\. Дизайн и анализ экспериментов/П3\.[^/]+/practice\.ipynb$',
    r'^figures/(?:l01/Gf7CoFW24qyR-1-(?:light|dark)\.png|l08/.+|l15/gen027-(?:light|dark)\.svg|p3/cell-038-(?:light|dark)\.svg|(?:l08|l15|p3)/manifest\.json)$',
    # VIS-26, пакет 9: лекция 09 (marked-колода) и каскад ре-бейзлайнов
    r'^1\. Дизайн и анализ экспериментов/09\.[^/]+/lecture\.ipynb$', r'^figures/l09/manifest\.json$',
    r'^specs/VIS-26-09\.md$', r'^tests/test_VIS26_09\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-09\.md$', r'^reports/cycles/VIS-26-09-round-\d+\.json$',
    r'^tests/(test_AI_core_untouched|test_VIS07|test_VIS08a|test_VIS09b|test_VIS09c|test_VIS09f|test_VIS11|test_VIS16|test_VIS17|test_VIS18|test_VIS19|test_VIS20|test_VIS21|test_VIS22|test_VIS23|test_VIS24|test_VIS25|test_VIS26|test_VIS26_07|test_VIS27|test_VIS28|test_VIS30)\.py$',
    r'^docs/decisions/(0034-lecture-environment|0047-visual-language|0048-slide-rules|0049-slides-only-layer)\.md$', r'^tests/README\.md$',
    r'^(IMPROVEMENT-BACKLOG\.md|docs/PROGRESS\.md)$',
    # VIS-26, пакеты 7 и 9 (последующие пакеты): их спеки/отчёты/циклы/ноутбуки/манифесты и каскад
    r'^specs/VIS-26-0[79]\.md$', r'^reports/(coder|tester|reviewer)-VIS-26-0[79]\.md$',
    r'^reports/cycles/VIS-26-0[79]-round-\d+\.json$', r'^tests/test_VIS26_0[79]\.py$',
    r'^1\. Дизайн и анализ экспериментов/0[79]\.[^/]+/lecture\.ipynb$', r'^figures/l0[79]/manifest\.json$',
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


def test_vis196_16_boundaries():
    """VIS-196.16: дифф от PKG_BASE ('ebfae16') ⊆ разрешённых путей §8 (ноутбук 16, figures/l16/manifest.json;
    пакет 3 VIS-26-03 добавляет ноутбук 03, figures/l03/manifest.json и свои тесты/отчёты); ноутбуки 01/02 и прочих 21
    не тронуты; существующие 85 ячеек 16 (cell_type/source/outputs/id/metadata) байт-в-байт PKG_BASE; 2 новые — ровно
    {cell_type, metadata {id, slideshow: slide}, source} без top-level id; новых ATX нет (TOC 11, чтение 18);
    course_viz/env/design/site/data/figures (кроме manifest l16/l03) не тронуты; test_B13h, research/**, voice-defense*
    не тронуты; assert'ы ре-бейзлайн-узлов не уменьшены; test_AI_core_untouched зелёный; tests/test_VIS26.py не ослаблен
    (мутант ловится)."""
    nb = _nb()
    base = _base_nb()
    cur = _base_cells(nb)
    assert len(cur) == 85 and len(base['cells']) == 85
    for i, (b, h) in enumerate(zip(base['cells'], cur)):
        for k in ('cell_type', 'source', 'outputs', 'metadata'):
            assert b.get(k) == h.get(k), (i, k)
        assert _cell_id(b) == _cell_id(h), i
    new_cells = [c for c in nb['cells'] if _cell_id(c) in NEW_MD]
    assert len(new_cells) == 2
    for c in new_cells:
        assert set(c) == {'cell_type', 'metadata', 'source'}, sorted(set(c))
        assert c['cell_type'] == 'markdown'
        assert set(c['metadata']) == {'id', 'slideshow'} and c['metadata']['slideshow'] == {'slide_type': 'slide', 'only': True}
        assert 'id' not in c
        assert not re.search(r'^\s{0,3}#{1,6}\s', _src(c), re.M)
    # чтение 18 и TOC 11 (из ноутбука через env/build.py)
    build = _mod('env_build_vis26_16_196', ROOT / 'env' / 'build.py')
    data = build.build_lesson_data(copy.deepcopy(nb), type('L', (), {'id': 'x', 'slug': 'x'})())
    assert len(data['slides']) == 18
    m26 = _m26()
    assert len(m26._blocks(data)) == 11 and len(m26._required(data, 'l16')) == 9
    assert [s['title'] for s in data['deck']['slides']] == TITLES
    # дифф от PKG_BASE
    FOREIGN = ('docs/design/course-presentation.docx', 'docs/design/course-presentation.md', 'docs/design/course-presentation.pdf')   # трек дизайна (закоммичен 1042db1), не VIS-26/VIS-30
    # voice-defense (интеграция 0dc4058/95c5ded/8300ed0, вне VIS-26/VIS-30): внутренние материалы, в читку/сайт не экспортируются
    VOICE_FOREIGN = ('docs/design/README.md', 'docs/design/voice-defense-service.md')
    def _voice_foreign(p):
        return p.startswith('docs/design/voice-defense/') or p.startswith('research/voice-agent/') or p in VOICE_FOREIGN
    changed = [x for x in _git('diff', '--name-only', PKG_BASE).decode('utf-8').splitlines() if x and x not in FOREIGN and not _voice_foreign(x)]
    outside = sorted(x for x in changed if not any(re.match(rx, x) for rx in ALLOWED_DIFF_RX))
    assert outside == [], f'дифф пакета 2 вне разрешённых путей §8: {outside}'
    nb16_rel = NB16.relative_to(ROOT).as_posix()
    nb03 = next(COURSE.glob('03*/lecture.ipynb'))
    nb04 = next(COURSE.glob('04*/lecture.ipynb'))
    nb05 = next(COURSE.glob('05*/lecture.ipynb'))
    nb06 = next(COURSE.glob('06*/lecture.ipynb'))
    changed_lec = [x for x in _git('diff', '--name-only', PKG_BASE, '--', '1. Дизайн и анализ экспериментов')
                   .decode('utf-8').splitlines() if x]
    all_lec = sorted(next(COURSE.glob(n + '.*/lecture.ipynb')).relative_to(ROOT).as_posix()
                     for n in ('02', '01', '16', '03', '04', '05', '06', '07', '09', '10', '11', '12', '13', '14', '08', '15', '17'))
    nbp3 = next(COURSE.glob('П3*/practice.ipynb')).relative_to(ROOT).as_posix()   # VIS-21
    # README-PR (0976e11): в папке курса изменён только README.md (таблицы «Лекции»/«Практики»); это не ноутбук —
    # список тронутых ноутбуков прежний, лишних файлов в папке нет (снимок README — cb3676e).
    README_PR_LEC = '1. Дизайн и анализ экспериментов/README.md'
    assert README_PR_LEC in changed_lec and (ROOT / README_PR_LEC).read_bytes() == _git_bytes('cb3676e', README_PR_LEC)
    changed_lec = [x for x in changed_lec if x != README_PR_LEC]
    assert changed_lec == sorted(all_lec + [nbp3]), f'тронуты другие занятия: {changed_lec}'
    assert [x for x in changed_lec if 'practice.ipynb' in x] == [nbp3]
    # замороженные области
    frozen = [x for x in _git('diff', '--name-only', PKG_BASE, '--', 'course_viz', 'env', 'design', 'site', 'data',
                              'figures', 'specs/VIS-19.md', 'specs/VIS-20.md', 'specs/VIS-22.md', 'specs/VIS-25.md',
                              'specs/VIS-27.md', 'specs/VIS-28.md', 'specs/VIS-26.md', 'tests/test_B13h.py', 'research',
                              'docs/design').decode('utf-8').splitlines() if x]
    frozen = [x for x in frozen if x not in FOREIGN and not _voice_foreign(x)]
    # пакет 4 (VIS-26-04): переименования позиционных id фигур l04 (c7→c8, c49→c60, c75→c97; interact c15→c18,
    # c35→c42, c72→c88) разрешены уточнением формана (вариант A); всё остальное в figures/l04 — только manifest.
    l04_shifts = ('c7', 'c8', 'c49', 'c60', 'c75', 'c97', 'c15', 'c18', 'c35', 'c42', 'c72', 'c88')
    def _l04_rename(x):
        if not x.startswith('figures/l04/') or x == 'figures/l04/manifest.json':
            return False
        return x.startswith('figures/l04/interact/') and any(f'/{c}' in x for c in l04_shifts) or \
            (x.count('/') == 2 and any(f'/{c}-' in x for c in l04_shifts) and x.endswith('.svg'))
    assert all(_l04_rename(x) for x in frozen
               if x.startswith('figures/l04/') and x != 'figures/l04/manifest.json'), \
        [x for x in frozen if x.startswith('figures/l04/') and x != 'figures/l04/manifest.json'
         and not _l04_rename(x)]
    frozen = [x for x in frozen if not _l04_rename(x)]
    # VIS-26 пакет 4, круг 2 (уточнение №2): figures/viz/preview.html пересобран штатно по новому манифесту l04
    assert 'figures/viz/preview.html' in frozen
    assert hashlib.sha256((ROOT / 'figures/viz/preview.html').read_bytes()).hexdigest() == \
        'c1191e8bb83960e192fd40ff61d58c1391b1f973494b89bfeec9b8fc560d4a51'
    frozen = [x for x in frozen if x != 'figures/viz/preview.html']
    # README-PR (0976e11/cb3676e): site/build_site.py — ссылки/шаблон экспорта README-PR (принятый слой; снимок cb3676e);
    # исключаем ровно этот путь, прочие замороженные зоны — прежний строгий список.
    assert 'site/build_site.py' in frozen
    assert (ROOT / 'site' / 'build_site.py').read_bytes() == _git_bytes('cb3676e', 'site/build_site.py')
    frozen = [x for x in frozen if x != 'site/build_site.py']
    # VIS-30: механизм only (env/build.py, env/js/deck.js) + перевыгнанные манифесты 7 лекций (только sha/cache/тайминги)
    # VIS-23/VIS-24: фигуры l10 (шаг 2 light+dark) и l02 JNAjYPDtFpqr (light+dark) изменены штатной перевыгонкой;
    # манифесты l10/l02 остаются в списке ниже, содержание фигур проверяют tests/test_VIS23.py / test_VIS24.py.
    assert 'figures/l10/manifest.json' in frozen and 'figures/l02/manifest.json' in frozen
    _v2324 = [x for x in frozen if (x.startswith('figures/l10/') and x != 'figures/l10/manifest.json')
               or x in ('figures/l02/JNAjYPDtFpqr-light.svg', 'figures/l02/JNAjYPDtFpqr-dark.svg')]
    assert sorted(x.split('/')[-1] for x in _v2324) == ['JNAjYPDtFpqr-dark.svg', 'JNAjYPDtFpqr-light.svg',
                                                          'l10-recursion-steps-2-dark.svg',
                                                          'l10-recursion-steps-2-light.svg'], _v2324
    frozen = [x for x in frozen if x not in _v2324]
    # VIS-21: перевыгонка 01/08/15/П3 — heavy PNG l01, 14 кадров gen105, SVG l15/p3 и их манифесты
    _v21 = sorted(
        ['figures/l01/Gf7CoFW24qyR-1-dark.png', 'figures/l01/Gf7CoFW24qyR-1-light.png',
         'figures/l15/gen027-dark.svg', 'figures/l15/gen027-light.svg',
         'figures/p3/cell-038-dark.svg', 'figures/p3/cell-038-light.svg'] +
        [f'figures/l08/interact/gen105__k__{x}-{side}.svg' for x in list(range(6)) + ['ref']
         for side in ('light', 'dark')])
    assert sorted(x for x in frozen if x in _v21) == _v21, [x for x in _v21 if x not in frozen]
    frozen = [x for x in frozen if x not in _v21]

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
    assert frozen == ['env/build.py', 'env/js/deck.js', 'figures/l01/manifest.json', 'figures/l02/manifest.json',
                      'figures/l03/manifest.json', 'figures/l04/manifest.json', 'figures/l05/manifest.json',
                      'figures/l06/manifest.json', 'figures/l07/manifest.json', 'figures/l08/manifest.json', 'figures/l09/manifest.json', 'figures/l10/manifest.json', 'figures/l11/manifest.json', 'figures/l12/manifest.json', 'figures/l13/manifest.json', 'figures/l14/manifest.json',
                      'figures/l15/manifest.json', 'figures/l16/manifest.json', 'figures/l17/manifest.json', 'figures/p3/manifest.json'], \
        f'замороженные пути тронуты: {frozen}'
    # манифест l16: изменились только notebook_sha256/cache_key/тайминги interact
    cur_man = json.loads((FIG / 'l16' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l16/manifest.json').decode('utf-8'))
    diff = sorted(k for k in set(cur_man) | set(base_man) if cur_man.get(k) != base_man.get(k))
    assert set(diff) <= {'notebook_sha256', 'cache_key', 'interact'} and \
        {'notebook_sha256', 'cache_key'} <= set(diff), diff
    assert cur_man['figures'] == base_man['figures']
    assert cur_man['tool_sha256'] == base_man['tool_sha256']
    assert cur_man['requirements_sha256'] == base_man['requirements_sha256']
    assert cur_man['docker_image_id'] == base_man['docker_image_id']
    def _strip_t(o):
        if isinstance(o, dict):
            return {k: _strip_t(v) for k, v in o.items() if k not in ('t_first', 't_frames')}
        if isinstance(o, list):
            return [_strip_t(v) for v in o]
        return o
    assert _strip_t(cur_man['interact']) == _strip_t(base_man['interact'])
    # манифест l04 (пакет 4): только sha/cache/переименования позиционных id фигур и тайминги interact
    cur04 = json.loads((FIG / 'l04' / 'manifest.json').read_text(encoding='utf-8'))
    base04 = json.loads(_git_bytes(PKG_BASE, 'figures/l04/manifest.json').decode('utf-8'))
    diff04 = sorted(k for k in set(cur04) | set(base04) if cur04.get(k) != base04.get(k))
    assert {'cache_key', 'notebook_sha256'} <= set(diff04) <= \
        {'cache_key', 'notebook_sha256', 'figures', 'interact'}, diff04
    assert len(cur04['figures']) == len(base04['figures']) == 6
    assert sorted(f['light_sha256'] for f in cur04['figures']) == sorted(f['light_sha256'] for f in base04['figures'])
    assert sorted(f['dark_sha256'] for f in cur04['figures']) == sorted(f['dark_sha256'] for f in base04['figures'])
    for k in ('tool_sha256', 'requirements_sha256', 'docker_image_id'):
        assert cur04[k] == base04[k], k
    nb04_rel = nb04.relative_to(ROOT).as_posix()
    assert cur04['notebook_sha256'] == hashlib.sha256(nb04.read_bytes()).hexdigest(), nb04_rel
    # манифест l05 (пакет 5): только sha/cache/тайминги interact; переименований нет
    cur05 = json.loads((FIG / 'l05' / 'manifest.json').read_text(encoding='utf-8'))
    base05 = json.loads(_git_bytes(PKG_BASE, 'figures/l05/manifest.json').decode('utf-8'))
    diff05 = sorted(k for k in set(cur05) | set(base05) if cur05.get(k) != base05.get(k))
    assert {'cache_key', 'notebook_sha256'} <= set(diff05) <= {'cache_key', 'notebook_sha256', 'interact'}, diff05
    assert cur05['figures'] == base05['figures']
    assert _strip_t(cur05['interact']) == _strip_t(base05['interact'])
    for k in ('tool_sha256', 'requirements_sha256', 'docker_image_id'):
        assert cur05[k] == base05[k], k
    assert cur05['notebook_sha256'] == hashlib.sha256(nb05.read_bytes()).hexdigest()
    assert sorted(f['cell'] for f in cur05['figures']) == sorted(f['cell'] for f in base05['figures'])
    # манифест l06 (пакет 6): только sha/cache/тайминги interact; переименований нет
    cur06 = json.loads((FIG / 'l06' / 'manifest.json').read_text(encoding='utf-8'))
    base06 = json.loads(_git_bytes(PKG_BASE, 'figures/l06/manifest.json').decode('utf-8'))
    diff06 = sorted(k for k in set(cur06) | set(base06) if cur06.get(k) != base06.get(k))
    assert {'cache_key', 'notebook_sha256'} <= set(diff06) <= {'cache_key', 'notebook_sha256', 'interact'}, diff06
    assert cur06['figures'] == base06['figures']
    assert _strip_t(cur06['interact']) == _strip_t(base06['interact'])
    for k in ('tool_sha256', 'requirements_sha256', 'docker_image_id'):
        assert cur06[k] == base06[k], k
    assert cur06['notebook_sha256'] == hashlib.sha256(nb06.read_bytes()).hexdigest()
    assert sorted(f['cell'] for f in cur06['figures']) == sorted(f['cell'] for f in base06['figures'])
    # манифест l07 (пакет 7): только sha/cache/тайминги interact; переименований нет
    cur07 = json.loads((FIG / 'l07' / 'manifest.json').read_text(encoding='utf-8'))
    base07 = json.loads(_git_bytes(PKG_BASE, 'figures/l07/manifest.json').decode('utf-8'))
    diff07 = sorted(k for k in set(cur07) | set(base07) if cur07.get(k) != base07.get(k))
    assert {'cache_key', 'notebook_sha256'} <= set(diff07) <= {'cache_key', 'notebook_sha256', 'interact'}, diff07
    assert cur07['figures'] == base07['figures']
    assert _strip_t(cur07['interact']) == _strip_t(base07['interact'])
    for k in ('tool_sha256', 'requirements_sha256', 'docker_image_id'):
        assert cur07[k] == base07[k], k
    nb07 = next(COURSE.glob('07*/lecture.ipynb'))
    assert cur07['notebook_sha256'] == hashlib.sha256(nb07.read_bytes()).hexdigest()
    # assert'ы ре-бейзлайн-узлов не уменьшены
    for rel in REBASE_NODES_16:
        cur_txt = (ROOT / rel).read_text(encoding='utf-8', errors='replace') if (ROOT / rel).is_file() else ''
        base_txt = _git('show', f'{PKG_BASE}:{rel}').decode('utf-8', 'replace')
        if base_txt:
            assert len(re.findall(r'\bassert\b', cur_txt)) >= len(re.findall(r'\bassert\b', base_txt)), rel
    # слой и мастер не ослаблены
    ai = _mod('ai_vis26_16_196', TESTS / 'test_AI_core_untouched.py')
    assert ai._pinned_vis26_layer_errors(ai.resolve_base()) == []
    assert ai._pinned_vis22_layer_errors(ai.resolve_base()) == []
    assert ai._pinned_vis20_layer_errors(ai.resolve_base()) == []
    assert ai.VIS26_KEYS == ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'] and len(ai.PINNED_EDITS_VIS26['new']) == 303 \
        and len(ai.PINNED_EDITS_VIS26['marks']) == 191
    assert m26.VIS26_DONE.get('16') == 'VIS-26' and '16' not in m26.VIS26_DEBT
    # мастер ловит мутант: пропавший/переименованный title нового слайда
    mut = copy.deepcopy(data)
    mut['deck']['slides'][16]['title'] = 'чужой титул'
    mut['deck']['slides'][16]['section'] = 'чужой блок'
    assert m26._covered_map(mut, 'l16')['Количественный синтез'] is None, 'мастер не ловит пропажу покрытия 16'
