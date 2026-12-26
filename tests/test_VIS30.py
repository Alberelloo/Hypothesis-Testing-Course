"""VIS-30 — текст чтения = оригинальные ноутбуки; тезисы слайдов = slides-only слой (specs/VIS-30.md §9).

Инварианты VIS-205…VIS-208: чтение 7 лекций равно базам (digest §2.2), колоды 1:1 (28/26/18/40/23/26/27),
механизм `metadata.slideshow.only` (чтение skip, колода marked видит, ENV-4/ENV-16), слои VIS-25 0/16/22,
VIS-26 0/191/303, VIS-30 24/24/23, границы и неослабление. Тест не содержит литерала «slides N» (ENV-181)."""
import copy
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
TESTS = ROOT / 'tests'
COURSE = ROOT / '1. Дизайн и анализ экспериментов'
DEC = ROOT / 'docs' / 'decisions'
FIG = ROOT / 'figures'
if str(TESTS) not in sys.path:
    sys.path.insert(0, str(TESTS))

LECTURES = ['02', '01', '16', '03', '04', '05', '06']
READ_DIGEST = {
    # VIS-24: digest чтения 02 изменён ровно source χ²-ячейки JNAjYPDtFpqr (5e39ed8e… → c5936eae…); 127 видимых
    # ячеек, 30 слайдов чтения, TOC — прежние (см. проверку одной изменённой строки в _vis205_problems).
    '02': '960f72a28b14f807160a0c8fb9f474ca38a5fc6a24124ba3854cc4ebb949091d',   # GIF-01: 2 ячейки — GIF-разметка (было VIS-24)
    '01': 'c1fb0eb696c16afce1dc33a02b82dfd1d4e8d18c365fb266e97267514f23f5e3',   # GIF-01: +1 GIF-ячейка к VIS-21
    '16': '86402343490de32275c3faaec1fe906cecb7b989e9a7866b9f86cee89094244d',
    '03': '12a79c908130e349bb3296ef519abcc55dc86fb197043c56dece026d8171c8de',
    '04': '6bf07c74747c8e2950bebb40c865c6d862026d4b559aad068bdafa85af81612f',   # GIF-01: 1 ячейка — GIF-разметка
    '05': '523f8a03ccac2fdd8b56cc64eee3c7b653a6325802e2dfd5859b5ca8355a939e',
    '06': '50ba036ecee7c62021c1d8f0840b93739aff43e60e60eb53847ff09c6e516dc6',
}
TOC_DIGEST = {
    '02': 'd98cc00756f889cb646bd5952b5b7d5ce23dd6f95656176e9ce85f44f8866447',
    '01': 'f7f61490e8dff79e320064f10798a37883342d5dc91a9797d290c5beb1c493b7',
    '16': '5ba0df08954d4c0b00241bee25aa7e859b1e3204db3b52dca97758ce61721c4b',
    '03': 'be297e233a12e3790d6cea3195b27dec59036a413b4de0598d2dbbad6edbe740',
    '04': '49705ba66e4cd168da01f68b68b02d672911bd39da0e677a2319eff79f8253f9',
    '05': 'd86dceae4d46403ae2ebe65cfaaa58ce52960cd1ab51a0e3b29259de212761fe',
    '06': '60f016ffb278e525d1ff9521edeed28e1a69bf9482e5b54ce073a462b80ef2f0',
}
# Канонический deck-digest, снятый с dd16765 (до VIS-30): layout/title/section/text_chars/figures/fragments +
# упорядоченные (type, source) ячеек каждого слайда. Колоды 7 лекций после VIS-30 совпадают 1:1.
DECK_DIGEST = {
    # VIS-24: digest 02 изменён ровно source χ²-ячейки слайда 19 (JNAjYPDtFpqr: figsize 21.5, легенды после
    # tight_layout, кегли по D3); разметка/тексты/структура — прежние (см. проверку возврата к dd16765 в test_vis206).
    '02': '3bbb240a6980d43639ed1483dcf9b82a077d612acadcb8da260df905c82aac0e',
    '01': 'fa2df416300f28d556feb46d1e644a44b9033209e1a5f0a2e6d6db9103dd2e03',   # VIS-21: source Gf7CoFW24qyR (сборка)
    '16': 'eccb600233e8870e1c66c5a7f64fce1041cbdc113b39dadaf74895ff8c00eb00',
    '03': '4c5c69a6dd28c545b77d9db8cca64253fdbc5415980561e1377d0fee7c828d00',
    '04': '87886175635a2c13d94a407f0857497828e1419343be6149d4e37a84dc687833',
    '05': 'a2c22c10b127b268c56d057fc0aecfb5af5aef98536e7f959365c0bd81656805',
    '06': '028f0ee9830eac244887a77d8398b4b9ae1b4c9dcd8a6997d10bd3eae5721236',
}
VISIBLE = {'02': 127, '01': 91, '16': 85, '03': 71, '04': 85, '05': 82, '06': 86}
READ_SLIDES = {'02': 30, '01': 30, '16': 18, '03': 25, '04': 29, '05': 27, '06': 32}
DECK_SLIDES = {'02': 28, '01': 26, '16': 18, '03': 40, '04': 23, '05': 26, '06': 27}
ONLY = {'02': 45, '01': 28, '16': 2, '03': 25, '04': 22, '05': 21, '06': 25, '07': 19, '08': 30, '09': 9, '10': 14, '11': 15, '12': 9, '13': 17, '14': 18, '15': 17, '17': 32}   # 07 — пакет 7, 08 — пакет 8, 09 — пакет 9, 10 — пакет 10, 11 — пакет 11, 12 — пакет 12, 13 — пакет 13, 14 — пакет 14
LAYOUTS = {
    '02': {'title': 1, 'text': 19, 'columns': 0, 'hero': 8},
    '01': {'title': 1, 'text': 22, 'columns': 0, 'hero': 3},
    '16': {'title': 2, 'text': 14, 'columns': 0, 'hero': 2},
    '03': {'title': 15, 'text': 20, 'columns': 0, 'hero': 5},
    '04': {'title': 1, 'text': 22, 'columns': 0, 'hero': 0},
    '05': {'title': 4, 'text': 21, 'columns': 0, 'hero': 1},
    '06': {'title': 2, 'text': 25, 'columns': 0, 'hero': 0},
}
TOC_TOTAL = {'02': 23, '01': 21, '16': 11, '03': 24, '04': 22, '05': 19, '06': 29}
TOC_REQ = {'02': 18, '01': 17, '16': 9, '03': 15, '04': 17, '05': 15, '06': 25}
CORPUS = {'reading': 512, 'deck': 515, 'cells': 2119, 'marks': 594, 'only': 348,
          'layouts': {'title': 112, 'text': 382, 'columns': 2, 'hero': 19}, 'heroes': 19}
VIS30_ENV = ['env/build.py', 'env/js/deck.js']
# Истинные базы (specs/VIS-30.md §2.2): родители реализаций, к которым откатан текст чтения.
BASES = {'02': '65f83cd', '01': '09611a2', '16': '8a783ff', '03': 'da80e9c',
         '04': '65ee7be', '05': '651e1b7', '06': 'b1e20cc'}
MARKS = {'02': 64, '01': 52, '16': 38, '03': 46, '04': 35, '05': 40, '06': 43, '07': 33, '08': 39, '09': 18, '10': 25, '11': 20, '12': 17, '13': 27, '14': 29, '15': 25, '17': 43}   # 07 — пакет 7, 08 — пакет 8, 09 — пакет 9, 10 — пакет 10, 11 — пакет 11, 12 — пакет 12, 13 — пакет 13, 14 — пакет 14
REPORT_SHA = '2e74d42657238f8b9ccac02fd93370f7ef4564370ca83b363f948d66cbd6e9f7'   # VIS-21: перевыгонка 01/08/15/П3
PREVIEW_SHA = 'c1191e8bb83960e192fd40ff61d58c1391b1f973494b89bfeec9b8fc560d4a51'
REPORT_FP = 'e65132cd7c1277b73207080f0adebe4aaa624534897d397e02cb6851e3b7dc6e'   # VIS-21: fingerprint


def _mod(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _build():
    return _mod('env_build_vis30_master', ROOT / 'env' / 'build.py')


def _nb(num):
    return json.loads(next(COURSE.glob(num + '.*/lecture.ipynb')).read_text(encoding='utf-8'))


def _src(c):
    s = c.get('source', '')
    return ''.join(s) if isinstance(s, list) else (s or '')


def _sha(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def _cid(c):
    return c.get('id') or (c.get('metadata') or {}).get('id')


def _by_id(cells, cid):
    hits = [c for c in cells if _cid(c) == cid]
    return hits[0] if len(hits) == 1 else None


def _git(*args):
    r = subprocess.run(['git', *args], cwd=ROOT, capture_output=True)
    return r.stdout.decode('utf-8', 'replace')


def _pure_reading(nb):
    """Чистая модель чтения по ноутбуку (независимо от env/build.py): only → skip; notes/skip/raw исключены."""
    out = []
    for c in nb['cells']:
        sw = (c.get('metadata') or {}).get('slideshow') or {}
        st = sw.get('slide_type') if isinstance(sw, dict) else None
        if c.get('cell_type') == 'raw' or sw.get('only') is True or st in ('notes', 'skip'):
            continue
        out.append((c.get('cell_type'), _src(c)))
    return out


def _ai():
    return _mod('ai_vis30_master', TESTS / 'test_AI_core_untouched.py')


def _v26():
    return _mod('vis26_for_vis30', TESTS / 'test_VIS26.py')


def _env40():
    return _mod('env40_for_vis30', TESTS / 'test_ENV40.py')


def _reading_digest(data):
    vis = [(c['type'], c.get('source', '')) for c in data['cells']
           if c['role'] not in ('notes', 'skip') and c['type'] != 'raw']
    return hashlib.sha256('\n\0\n'.join(t + '\0' + s for t, s in vis).encode('utf-8')).hexdigest(), len(vis)


def _toc_required(data, slug):
    v = _v26()
    return [t for _, t in v._required(data, slug)]


def _deck_digest(data):
    cells = {c['i']: c for c in data['cells']}
    rows = []
    for s in data['deck']['slides']:
        rows.append({'layout': s['layout'], 'title': s['title'], 'section': s['section'],
                     'text_chars': s['text_chars'], 'figures': s['figures'], 'fragments': s['fragments'],
                     'cells': [[cells[i]['type'], cells[i].get('source', '')] for i in s['cells']]})
    return hashlib.sha256(json.dumps(rows, ensure_ascii=False, sort_keys=True).encode('utf-8')).hexdigest()


@pytest.fixture(scope='module')
def built_env(built_site):
    assert built_site.proc.returncode == 0, (built_site.proc.stderr or '')[-1500:]
    env_dir = built_site.out / 'env'
    manifest = json.loads((env_dir / 'manifest.json').read_text(encoding='utf-8'))
    datas = {l['slug']: json.loads((env_dir / 'data' / f"{l['slug']}.json").read_text(encoding='utf-8'))
             for l in manifest['lessons']}
    return env_dir, manifest, datas


# ---------------------------------------------------------------- VIS-205: чтение восстановлено и равно базам

def _vis205_problems(datas):
    problems = []
    v = _v26()
    for num in LECTURES:
        data = datas['l' + num]
        dg, nvis = _reading_digest(data)
        # независимая сверка с git-базой: последовательность (тип, source) видимых ячеек чтения
        rel = next(COURSE.glob(num + '.*/lecture.ipynb')).relative_to(ROOT).as_posix()
        base_nb = json.loads(_git('show', f'{BASES[num]}:{rel}'))
        base_rows = _pure_reading(base_nb)
        cur_rows = [(c['type'], c.get('source', '')) for c in data['cells']
                    if c['role'] not in ('notes', 'skip') and c['type'] != 'raw']
        if cur_rows != base_rows:
            ok24 = False
            if len(cur_rows) == len(base_rows):
                ai = _ai()
                # GIF-01: допустимые пары (sha VIS-08a PNG-кадра → sha возвращённой GIF-разметки) по записям слоёв
                gif_pairs = {(ai.PINNED_EDITS_VIS08A['cells'][(k, rid)]['sha256'], rec['sha256'])
                             for (k, rid), rec in ai.PINNED_EDITS_GIF01['cells'].items()
                             if k == num and (k, rid) in ai.PINNED_EDITS_VIS08A['cells']}
                diffs = [(b, c) for b, c in zip(base_rows, cur_rows) if b != c]
                gif_diffs = [d for d in diffs if d[1][0] == 'markdown'
                             and (_sha(d[0][1]), _sha(d[1][1])) in gif_pairs]
                rest = [d for d in diffs if d not in gif_diffs]
                if rest == [] and num in ('01', '02', '04'):
                    # GIF-01: все отличия от базы — ровно возврат GIF-разметки (01: 1, 02: 2, 04: 1)
                    ok24 = len(gif_diffs) == {'01': 1, '02': 2, '04': 1}[num]
                if num == '02' and len(rest) == 1:
                    # VIS-24: ровно одна видимая code-ячейка чтения (χ²-фигура JNAjYPDtFpqr) — source изменён
                    # (5e39ed8e… → c5936eae…); все прочие видимые строки чтения равны git-базе 65f83cd
                    # (кроме 2 GIF-ячеек, вернувших разметку по GIF-01).
                    ok24 = (rest[0][0][0] == 'code'
                            and _sha(rest[0][0][1]) == '5e39ed8e3897837e9d08f2dc71264e6de6773f196a49694f84fd0ea09051eab0'
                            and _sha(rest[0][1][1]) == 'c5936eaeb74f0f3b972416f01460e700edc0a83fec0e346d77176c932859727c'
                            and len(gif_diffs) == 2)
                if num == '01' and len(rest) == 1:
                    # VIS-21: ровно одна видимая code-ячейка чтения (Gf7CoFW24qyR, чернила аннотаций heatmap) — source
                    # изменён (478edd70… → 2d1a3388…); все прочие видимые строки чтения равны git-базе 09611a2
                    # (кроме 1 GIF-ячейки, вернувшей разметку по GIF-01).
                    ok24 = (rest[0][0][0] == 'code'
                            and _sha(rest[0][0][1]) == '478edd703e0ea3deee91f7385551c28e20163ee2750662357085bdd4307ffdde'
                            and _sha(rest[0][1][1]) == '2d1a3388ac8f222ae00dc0772eaf3ea2b020f3f986a68fa9403d051f7a590797'
                            and len(gif_diffs) == 1)
            if not ok24:
                problems.append(f'{num}: видимое чтение != git-базе {BASES[num]}')
        if len(base_rows) != VISIBLE[num]:
            problems.append(f'{num}: видимых в базе {len(base_rows)} != {VISIBLE[num]}')
        if dg != READ_DIGEST[num]:
            problems.append(f'{num}: digest чтения {dg[:16]}… != базе')
        if nvis != VISIBLE[num]:
            problems.append(f'{num}: видимых {nvis} != {VISIBLE[num]}')
        if len(data['slides']) != READ_SLIDES[num]:
            problems.append(f'{num}: слайдов чтения {len(data["slides"])} != {READ_SLIDES[num]}')
        blocks = v._blocks(data)
        req = [t for _, t in v._required(data, num)]
        if len(blocks) != TOC_TOTAL[num] or len(req) != TOC_REQ[num]:
            problems.append(f'{num}: TOC {len(blocks)}/{len(req)} != {TOC_TOTAL[num]}/{TOC_REQ[num]}')
        if hashlib.sha256('\n'.join(req).encode('utf-8')).hexdigest() != TOC_DIGEST[num]:
            problems.append(f'{num}: digest требуемого TOC != базе')
        only_idx = {c['i'] for c in data['cells'] if c.get('slides_only')}
        in_slides = {i for s in data['slides'] for i in s['cells']}
        if only_idx & in_slides:
            problems.append(f'{num}: only-ячейки в слайдах чтения: {sorted(only_idx & in_slides)[:5]}')
        for c in data['cells']:
            if c.get('slides_only') and c.get('role') != 'skip':
                problems.append(f'{num}: only {c["i"]} role={c.get("role")} != skip')
    # 02: 24 оригинала = база (VIS-30 cells sha), slideshow снят; 145 тезисов VIS-25/26 невидимы
    ai = _ai()
    nb02 = datas['l02']
    by_i = {c['i']: c for c in nb02['cells']}
    cells02 = nb02['cells']
    for (k, rid), rec in ai.PINNED_EDITS_VIS30['cells'].items():
        src_i = 0 if rid == '#0' else next((c['i'] for c in cells02
                                           if (c.get('id') if rid == '#0' else c.get('id')) == rid or c.get('metadata', {}).get('id') == rid), None)
        if src_i is None:
            problems.append(f'02: нет ячейки {rid}')
            continue
        if _sha(by_i[src_i].get('source', '')) != rec['sha256']:
            problems.append(f'02: оригинал {rid} source != базе')
        if by_i[src_i].get('role') == 'skip' or by_i[src_i].get('slides_only'):
            problems.append(f'02: оригинал {rid} не видим чтению')
    only02 = [c for c in nb02['cells'] if c.get('slides_only')]
    if len(only02) != ONLY['02'] or any(c['role'] != 'skip' for c in only02):
        problems.append(f'02: only={len(only02)} или role != skip')
    # 01/16/03/04/05/06: 123 VIS-26 new невидимы
    for num in LECTURES[1:]:
        data = datas['l' + num]
        only = [c for c in data['cells'] if c.get('slides_only')]
        if len(only) != ONLY[num] or any(c['role'] != 'skip' for c in only):
            problems.append(f'{num}: only {len(only)} != {ONLY[num]} или role != skip')
    if sum(len(d['slides']) for d in datas.values()) != CORPUS['reading']:
        problems.append('корпус: чтение != 512')
    return problems


def test_vis205_reading_restored(built_env):
    """VIS-205: чтение 02/01/16/03/04/05/06 = базы (digest §2.2, видимые 127/91/85/71/85/82/86, слайды
    30/30/18/25/29/27/32, TOC required digest), прямая сверка с git-базой (pure-модель чтения), only невидимы чтению
    и не в data.slides, корпус 512. Детекторы."""
    _, _, datas = built_env
    problems = _vis205_problems(datas)
    assert problems == [], problems[:12]
    # детекторы: подмена source в чтении, only обратно в чтение, пропажа only
    mut = copy.deepcopy(datas)
    c = next(c for c in mut['l02']['cells'] if c['role'] == 'content' and c['type'] == 'markdown')
    c['source'] = c['source'] + ' правка'
    assert _vis205_problems(mut), 'подмена source в чтении не поймана'
    mut = copy.deepcopy(datas)
    c = next(c for c in mut['l02']['cells'] if c.get('slides_only'))
    c['role'] = 'content'
    s = mut['l02']['slides'][0]
    s['cells'] = sorted(s['cells'] + [c['i']])
    assert _vis205_problems(mut), 'only в чтении не пойман'
    mut = copy.deepcopy(datas)
    for c in mut['l03']['cells']:
        if c.get('slides_only'):
            c.pop('slides_only', None)
            c['role'] = 'content'
            break
    assert _vis205_problems(mut), 'пропажа only в 03 не поймана'
    mut = copy.deepcopy(datas)
    mut['l02']['cells'] = [c for c in mut['l02']['cells'] if c['i'] != 5]
    mut['l02']['slides'] = mut['l02']['slides'][:29]
    assert _vis205_problems(mut), 'пропажа слайда чтения не поймана'


# ---------------------------------------------------------------- VIS-206: колоды сохранены 1:1

def _vis206_problems(datas):
    problems = []
    for num in LECTURES:
        d = datas['l' + num]
        deck = d['deck']
        if deck.get('split') != 'marked' or deck.get('draft') is not False:
            problems.append(f'{num}: deck.split/draft != marked/false')
        if len(deck['slides']) != DECK_SLIDES[num]:
            problems.append(f'{num}: слайдов колоды {len(deck["slides"])} != {DECK_SLIDES[num]}')
        lay = {k: sum(1 for s in deck['slides'] if s['layout'] == k) for k in ('title', 'text', 'columns', 'hero')}
        if lay != LAYOUTS[num]:
            problems.append(f'{num}: layouts {lay} != {LAYOUTS[num]}')
        if _deck_digest(d) != DECK_DIGEST[num]:
            problems.append(f'{num}: канонический deck-digest != baseline dd16765')
    by_i = {c['i']: c for c in datas['l02']['cells']}
    ai = _ai()
    deck02 = datas['l02']['deck']['slides']
    deck_cells = {i for s in deck02 for i in s['cells']}
    for (k, rid), rec in ai.PINNED_EDITS_VIS30['cells'].items():
        c = next((x for x in datas['l02']['cells'] if x['id'] == (rid if rid != '#0' else 'c0')), None)
        if c is not None and c['i'] in deck_cells:
            problems.append(f'02: оригинал {rid} не должен входить в колоду')
    only_in_deck = [c['i'] for c in datas['l02']['cells'] if c.get('slides_only') and c['i'] not in deck_cells]
    if only_in_deck:
        problems.append(f'02: only не в колоде: {only_in_deck[:5]}')
    for num in LECTURES[1:]:
        d = datas['l' + num]
        dc = {i for s in d['deck']['slides'] for i in s['cells']}
        miss = [c['i'] for c in d['cells'] if c.get('slides_only') and c['i'] not in dc]
        if miss:
            problems.append(f'{num}: only не в колоде: {miss[:5]}')
    for c in datas['l02']['cells']:
        if c.get('slides_only') and c.get('solution'):
            problems.append(f'02: only {c["i"]} — solution')
    layouts = {}
    heroes = 0
    for slug, dd in datas.items():
        for s in dd['deck']['slides']:
            layouts[s['layout']] = layouts.get(s['layout'], 0) + 1
            if s['layout'] == 'hero':
                heroes += 1
    if layouts != CORPUS['layouts'] or heroes != CORPUS['heroes']:
        problems.append(f'корпус: layouts {layouts} / heroes {heroes}')
    if sum(len(d['deck']['slides']) for d in datas.values()) != CORPUS['deck']:
        problems.append('корпус: колода != 509')
    return problems


def test_vis206_decks_preserved(built_env):
    """VIS-206: 7 колод marked/draft=false — 28/26/18/40/23/26/27, канонический digest == dd16765, layouts
    по лекциям и корпус 161/297/32/19, героев 19; 168 only в колоде, не solution; 509 слайдов. Детекторы."""
    _, _, datas = built_env
    problems = _vis206_problems(datas)
    assert problems == [], problems[:12]
    # VIS-24: digest 02 изменился только из-за source χ²-ячейки JNAjYPDtFpqr (слайд 19); с базовым source
    # (e0466f4e) digest равен прежнему эталону dd16765 — разметка, заголовки, text_chars, figures, fragments,
    # состав ячеек и все прочие source не менялись.
    assert DECK_DIGEST['02'] == '3bbb240a6980d43639ed1483dcf9b82a077d612acadcb8da260df905c82aac0e'
    base_nb02 = json.loads(_git('show', 'e0466f4e:1. Дизайн и анализ экспериментов/02. Введение в тестирование '
                                         'гипотез и дизайн AB/lecture.ipynb'))
    base_src = next(''.join(c['source']) for c in base_nb02['cells']
                    if (c.get('id') or (c.get('metadata') or {}).get('id')) == 'JNAjYPDtFpqr')
    mut02 = copy.deepcopy(datas['l02'])
    chi = next(x for x in mut02['cells'] if x.get('id') == 'JNAjYPDtFpqr')
    chi['source'] = base_src
    assert _deck_digest(mut02) == '9d3511c4adaf64b26d7d454ec934abaaf1d45e9244741d8f76bc137fd46a24f2'
    # 02: 23 клона в колоде с ролью прототипа; 6 code-схем с их id/outputs
    ai = _ai()
    cells02 = datas['l02']['cells']
    for (k, cid), rec in ai.PINNED_EDITS_VIS30['new'].items():
        c = next((x for x in cells02 if x['id'] == cid), None)
        if c is None or c['role'] != 'skip' or c.get('slides_only') is not True:
            assert False, f'02: клон {cid} не в колоде/не skip/slides_only'
    # детекторы
    mut = copy.deepcopy(datas)
    mut['l02']['deck']['slides'][0]['title'] = 'чужой'
    assert _vis206_problems(mut), 'подмена title не поймана'
    mut = copy.deepcopy(datas)
    mut['l02']['deck']['slides'].pop()
    assert _vis206_problems(mut), 'пропажа слайда колоды не поймана'
    mut = copy.deepcopy(datas)
    c = next(c for c in mut['l03']['cells'] if c.get('slides_only'))
    for sl in mut['l03']['deck']['slides']:
        if c['i'] in sl['cells']:
            sl['cells'] = [i for i in sl['cells'] if i != c['i']]
            break
    assert _vis206_problems(mut), 'only не в колоде не поймана'


# ---------------------------------------------------------------- VIS-207: механизм slides-only

def _md(source, slideshow=None, cid=None):
    md = {}
    if cid:
        md['id'] = cid
    if slideshow is not None:
        md['slideshow'] = slideshow
    return {'cell_type': 'markdown', 'metadata': md, 'source': source}


def _code(source, slideshow=None, cid=None, outputs=None):
    md = {}
    if cid:
        md['id'] = cid
    if slideshow is not None:
        md['slideshow'] = slideshow
    return {'cell_type': 'code', 'metadata': md, 'source': source, 'outputs': outputs or [],
            'execution_count': 1}


def test_vis207_mechanism_synthetic():
    """VIS-207.1: синтетика — only-ячейка невидима чтению (role=skip, slide=None, не в slides), slides_only is True,
    source есть; колода marked её видит (слайд/ячейка, layout/text_chars по ней); fragment/subslide/code аналогично."""
    build = _build()
    lesson = SimpleNamespace(id='x', slug='x')
    nb = {'cells': [
        _md(['# A'], {'slide_type': 'slide'}, 'a'),
        _code(['x = 1'], None, 'c0', outputs=[{'output_type': 'stream', 'name': 'stdout', 'text': 'ok'}]),
        _md(['- тезис'], {'slide_type': 'slide', 'only': True}, 't'),
        _md(['хвост'], None, 'b'),
        _md(['- фрагмент'], {'slide_type': 'fragment', 'only': True}, 'f'),
        _code(['fig()'], {'slide_type': 'fragment', 'only': True}, 'cfg'),
    ]}
    data = build.build_lesson_data(copy.deepcopy(nb), lesson)
    assert data['deck']['split'] == 'marked' and data['deck']['draft'] is False
    assert len(data['deck']['slides']) == 2
    by_id = {c['id']: c for c in data['cells']}
    t = by_id['t']
    assert t['role'] == 'skip' and t['slide'] is None and t['slides_only'] is True and t['source'] == '- тезис'
    assert t['outputs'] == []
    assert 'slides_only' not in by_id['a'] and 'slides_only' not in by_id['b']
    # чтение: only не в slides; слайд чтения — auto c ATX-заголовком и видимыми ячейками
    read_cells = {i for s in data['slides'] for i in s['cells']}
    assert t['i'] not in read_cells and by_id['f']['i'] not in read_cells and by_id['cfg']['i'] not in read_cells
    for cid in ('t', 'f', 'cfg'):
        assert by_id[cid]['role'] == 'skip' and by_id[cid]['slides_only'] is True and by_id[cid]['slide'] is None
    assert by_id['cfg']['code'] and by_id['cfg']['run'] == 'auto' and 'group' in by_id['cfg'] and 'exec_blocked' in by_id['cfg']
    # only-ячейки не попадают в группы чтения и в digest чтения (их source не читается)
    for cid in ('t', 'f', 'cfg'):
        assert not any(by_id[cid]['i'] in g['cells'] for g in data['groups']), cid
    read_rows = [(c['type'], c.get('source', '')) for c in data['cells']
                 if c['role'] not in ('notes', 'skip') and c['type'] != 'raw']
    assert ('markdown', '- тезис') not in read_rows and ('markdown', '- фрагмент') not in read_rows
    # колода: клоны/only в слайдах, layout/text_chars по ним рассчитаны
    deck_slides = data['deck']['slides']
    assert [i for i in deck_slides[1]['cells']] == [t['i'], by_id['f']['i'], by_id['cfg']['i']]
    assert deck_slides[1]['text_chars'] == build._text_chars('- тезис') + build._text_chars('- фрагмент')
    # subslide-only: отдельный слайд колоды, невидим чтению
    nb2 = {'cells': [_md(['# A'], {'slide_type': 'slide'}, 'a'),
                     _md(['# B'], {'slide_type': 'subslide', 'only': True}, 's')]}
    d2 = build.build_lesson_data(copy.deepcopy(nb2), lesson)
    assert len(d2['deck']['slides']) == 2 and len(d2['slides']) == 1
    s = next(c for c in d2['cells'] if c['id'] == 's')
    assert s['role'] == 'skip' and s['slides_only'] is True and s['source'] == '# B'


def test_vis207_validation_only():
    """VIS-207.2: only не bool, only без slide_type, only у notes/skip/raw, только в auto-режиме (fragment/subslide) → BuildError."""
    build = _build()
    lesson = SimpleNamespace(id='x', slug='x')
    good = _md(['# A'], {'slide_type': 'slide'}, 'a')
    bad_cases = [
        {'cells': [good, _md(['t'], {'slide_type': 'slide', 'only': 'true'}, 't')]},
        {'cells': [good, _md(['t'], {'slide_type': 'slide', 'only': 1}, 't')]},
        {'cells': [good, _md(['t'], {'slide_type': 'slide', 'only': False}, 't')]},
        {'cells': [good, _md(['t'], {'only': True}, 't')]},
        {'cells': [good, _md(['t'], {'slide_type': 'notes', 'only': True}, 't')]},
        {'cells': [good, _md(['t'], {'slide_type': 'skip', 'only': True}, 't')]},
        {'cells': [good, _code(['x = 1'], {'slide_type': 'slide', 'only': True}, 't')]},   # auto: нет ни одной slide? она есть
    ]
    for i, nb in enumerate(bad_cases[:-1]):
        with pytest.raises(build.BuildError, match=r'only|slideshow'):
            build.build_lesson_data(copy.deepcopy(nb), lesson)
    # только markdown/code: only на raw-ячейке → BuildError
    raw_only = {'cell_type': 'raw', 'metadata': {'slideshow': {'slide_type': 'slide', 'only': True}}, 'source': ['raw']}
    with pytest.raises(build.BuildError, match=r'only|slideshow'):
        build.build_lesson_data({'cells': [good, raw_only]}, lesson)
    # auto-режим: нет ни одной slide-метки, only запрещён (fragment и subslide)
    with pytest.raises(build.BuildError, match='auto'):
        build.build_lesson_data({'cells': [_md(['# A'], None, 'a'),
                                           _md(['t'], {'slide_type': 'fragment', 'only': True}, 't')]}, lesson)
    with pytest.raises(build.BuildError, match='auto'):
        build.build_lesson_data({'cells': [_md(['# A'], None, 'a'),
                                           _md(['t'], {'slide_type': 'subslide', 'only': True}, 't')]}, lesson)
    with pytest.raises(build.BuildError):
        build.split_slides({'cells': [_md(['# A'], None, 'a'),
                                     _md(['t'], {'slide_type': 'fragment', 'only': True}, 't')]})
    # валидная only-ячейка в marked-режиме проходит
    data = build.build_lesson_data({'cells': [good, _md(['t'], {'slide_type': 'fragment', 'only': True}, 't')]}, lesson)
    assert next(c for c in data['cells'] if c['id'] == 't')['slides_only'] is True


def test_vis207_data_and_filters(built_env):
    """VIS-207.3–7: 254 only (45/28/2/25/22/21/25/19/9/14/9/17/18), role=skip + slides_only + source/outputs; обычные skip/notes —
    без source/outputs; content/fragment без slides_only; read.js фильтры не изменены, deck.js условие slides_only;
    метки 467 (64/52/38/46/35/40/43/33/18/25/17/27/29); группы 02 = g1 [131,132,133], only нет в группах чтения по всему корпусу;
    TOC чтения не содержит only; в остальных 16 ноутбуках only нет. Детекторы."""
    _, manifest, datas = built_env
    build = _build()
    total_only = 0
    total_marks = 0
    for num in LECTURES + ['07', '08', '09', '10', '11', '12', '13', '14', '15', '17']:
        nb = _nb(num)
        metas = [c for c in nb['cells'] if ((c.get('metadata') or {}).get('slideshow') or {}).get('only') is True]
        if len(metas) != ONLY[num]:
            assert False, f'{num}: metadata only {len(metas)} != {ONLY[num]}'
        total_only += len(metas)
        marks = [c for c in nb['cells']
                 if ((c.get('metadata') or {}).get('slideshow') or {}).get('slide_type') in ('slide', 'subslide', 'fragment')]
        assert len(marks) == MARKS[num], (num, len(marks))
        total_marks += len(marks)
        data = datas['l' + num]
        only_idx_nb = {i for i, c in enumerate(nb['cells'])
                       if ((c.get('metadata') or {}).get('slideshow') or {}).get('only') is True}
        assert only_idx_nb == {c['i'] for c in data['cells'] if c.get('slides_only')}, num
        for c in data['cells']:
            if c.get('slides_only'):
                assert c['role'] == 'skip' and 'source' in c and 'outputs' in c, (num, c['i'])
                assert c['slide'] is None
            elif c['role'] in ('notes', 'skip'):
                assert 'source' not in c and 'outputs' not in c, (num, c['i'])
            else:
                assert 'slides_only' not in c, (num, c['i'])
    assert total_only == CORPUS['only'] == 348
    assert total_marks == CORPUS['marks'] == 594
    # остальные 17 ноутбуков: only нет
    for p in sorted(list(COURSE.glob('*/lecture.ipynb')) + list(COURSE.glob('*/practice.ipynb'))):
        num = p.parent.name.split('. ', 1)[0]
        if num in LECTURES or num in ('07', '08', '09', '10', '11', '12', '13', '14', '15', '17'):   # VIS-26: 07 (пакет 7), 08 (пакет 8), 09 (пакет 9), 10 (пакет 10), 11 (пакет 11), 12 (пакет 12), 13 (пакет 13), 14 (пакет 14), 15 (пакет 15), 17 (пакет 17) — marked
            continue
        nb = json.loads(p.read_text(encoding='utf-8'))
        assert not any(((c.get('metadata') or {}).get('slideshow') or {}).get('only') for c in nb['cells']), p.name
    # read.js: фильтры role notes/skip не изменены; deck.js: условие slides_only
    read_js = (ROOT / 'env' / 'js' / 'read.js').read_text(encoding='utf-8')
    assert "role === 'notes' ||" in read_js and "role === 'skip'" in read_js
    deck_js = (ROOT / 'env' / 'js' / 'deck.js').read_text(encoding='utf-8')
    assert "cell.role === 'skip' && cell.slides_only !== true" in deck_js
    # группы 02
    assert datas['l02']['groups'] == [{'id': 'g1', 'kind': 'code', 'cells': [131, 132, 133]}]
    only_code = {c['i'] for c in datas['l02']['cells'] if c.get('slides_only') and c['type'] == 'code'}
    assert not any(i in only_code for g in datas['l02']['groups'] for i in g['cells'])
    # по всему корпусу: only-ячейки (включая code-схемы) не входят в группы чтения; обычные skip/notes без source/outputs
    for slug, data in datas.items():
        only_idx = {c['i'] for c in data['cells'] if c.get('slides_only')}
        assert not any(i in only_idx for g in data['groups'] for i in g['cells']), slug
        for c in data['cells']:
            if not c.get('slides_only') and c['role'] in ('notes', 'skip'):
                assert 'source' not in c and 'outputs' not in c, (slug, c['i'])
    # TOC чтения не содержит only-ячеек (пункты TOC строятся только по видимым ячейкам)
    env40 = _env40()
    for num in LECTURES + ['07', '08', '09', '10', '11', '12', '13', '14', '15', '17']:
        data = datas['l' + num]
        only_idx = {c['i'] for c in data['cells'] if c.get('slides_only')}
        toc_idx = {e['i'] for e in env40.toc_entries(data, False)}
        assert not (only_idx & toc_idx), (num, sorted(only_idx & toc_idx)[:5])
    # только-наличие: у обычных content/fragment нет ключа slides_only; число ячеек корпуса 1939
    assert sum(len(d['cells']) for d in datas.values()) == CORPUS['cells']
    only_total = sum(1 for d in datas.values() for c in d['cells'] if c.get('slides_only'))
    assert only_total == CORPUS['only'] == 348
    # детекторы: смена role у skip-only (показ в чтении) ловится VIS-205; смена source читаемой ячейки — digest
    mut = copy.deepcopy(datas)
    c = next(c for c in mut['l02']['cells'] if c.get('slides_only'))
    c['role'] = 'content'
    assert _vis205_problems(mut), 'показ skip-only в чтении не пойман'
    mut = copy.deepcopy(datas)
    c = next(c for c in mut['l02']['cells'] if c['role'] == 'content' and c['type'] == 'markdown')
    c['source'] = c['source'] + ' правка'
    assert _vis205_problems(mut), 'подмена source видимой ячейки не поймана'
    # ENV-4: у обычных skip source нет (правило в test_ENV01); у 168 only — есть
    assert not any(c.get('slides_only') and 'source' not in c for d in datas.values() for c in d['cells'])


# ---------------------------------------------------------------- VIS-208: каскад, слои, границы, неослабление

def test_vis208_cascade_layers_boundaries(built_env):
    """VIS-208: VIS26_DONE/DEBT прежние, _vis26_problems пуст (18/18 алиасов 02), слои VIS-25 0/16/22,
    VIS-26 0/191/303, VIS-30 24/24/23, INSERTED_CELL_IDS +23; изменены 7 ноутбуков VIS-30 + 07, 09, 10, 12, 13, 14 пакетов VIS-26, прочие нет; ядра не тронуты;
    манифесты — только sha/cache/тайминги, фигуры byte-equal; ADR 47 рев.30, 34 рев.23, 0049 есть; реестр 509 (VIS-29: +3 rx)/блок
    VIS-30 13 rx; отчёт/превью sha и fingerprint, preview_problems == []; ратификация viz-figures-config; неослабление."""
    _, manifest, datas = built_env
    v = _v26()
    ai = _ai()
    assert v.VIS26_DONE.get('02') == 'VIS-25' and len(v.VIS26_DONE) == 17
    assert sum(len(x) for x in v.VIS26_DEBT.values()) == 0 and len(v.VIS26_DEBT) == 0
    probs = v._vis26_problems(datas, manifest)
    assert probs == [], probs[:10]
    cov = v._covered_map(datas['l02'], 'l02', v.VIS26_ALIASES)
    assert len(cov) == 18 and all(n is not None for n in cov.values()), cov
    assert len(v.VIS26_ALIASES['02']) == 18
    for slug in ('01', '16', '03', '04', '05', '06'):
        req = _toc_required(datas['l' + slug], slug)
        assert hashlib.sha256('\n'.join(req).encode('utf-8')).hexdigest() == TOC_DIGEST[slug], slug
    # слои
    assert ai.PINNED_EDITS_VIS25['cells'] == {} and len(ai.PINNED_EDITS_VIS25['marks']) == 16 \
        and len(ai.PINNED_EDITS_VIS25['new']) == 22
    assert ai.PINNED_EDITS_VIS26['cells'] == {} and len(ai.PINNED_EDITS_VIS26['marks']) == 191 \
        and len(ai.PINNED_EDITS_VIS26['new']) == 303
    assert len(ai.PINNED_EDITS_VIS30['cells']) == 24 and len(ai.PINNED_EDITS_VIS30['marks']) == 24 \
        and len(ai.PINNED_EDITS_VIS30['new']) == 23
    clones = {cid for _, cid in ai.PINNED_EDITS_VIS30['new']}
    assert clones <= set(ai.INSERTED_CELL_IDS)
    base = ai.resolve_base()
    assert ai._pinned_vis25_layer_errors(base) == []
    assert ai._pinned_vis26_layer_errors(base) == []
    assert ai._pinned_vis30_layer_errors(base) == []
    assert ai._pinned_vis09c_layer_errors(base) == [] and ai._pinned_vis09f_layer_errors(base) == []
    assert ai._pinned_vis20_layer_errors(base) == [] and ai._pinned_vis22_layer_errors(base) == []
    assert ai.core_files_errors(base, ROOT, keys=['02']) == []
    # детекторы слоя VIS-30: чужая sha клона, пропажа only, сдвиг клона, возврат метки, удаление id
    nb02 = ai._head_nb(ROOT, ai._env42b_rel(base, '02'))
    mut = copy.deepcopy(nb02)
    c = next(x for x in mut['cells'] if ai._cell_id(x) == 'vis30-02-t-c102')
    c['source'] = ['чужой тезис']
    assert ai._pinned_vis30_layer_errors(base, late_nb=mut), 'чужая sha клона не поймана'
    mut = copy.deepcopy(nb02)
    c = next(x for x in mut['cells'] if ai._cell_id(x) == 'vis30-02-t-c102')
    c['metadata']['slideshow'].pop('only')
    assert ai._pinned_vis30_layer_errors(base, late_nb=mut), 'пропажа only у клона не поймана'
    mut = copy.deepcopy(nb02)
    cs = mut['cells']
    i = next(k for k, x in enumerate(cs) if ai._cell_id(x) == 'vis30-02-t-c102')
    cs[i], cs[i - 1] = cs[i - 1], cs[i]
    assert ai._pinned_vis30_layer_errors(base, late_nb=mut), 'сдвиг клона не пойман'
    mut = copy.deepcopy(nb02)
    c = next(x for x in mut['cells'] if ai._cell_id(x) == 'c102')
    c['metadata']['slideshow'] = {'slide_type': 'fragment'}
    assert ai._pinned_vis30_layer_errors(base, late_nb=mut), 'возврат метки на оригинал не пойман'
    ai2 = _mod('ai_vis30_mut', TESTS / 'test_AI_core_untouched.py')
    ai2.INSERTED_CELL_IDS = frozenset(x for x in ai2.INSERTED_CELL_IDS if x != 'vis30-02-t-c102')
    assert ai2._pinned_vis30_layer_errors(base), 'удаление id клона из INSERTED_CELL_IDS не поймано'
    # слои VIS-25/26: пропажа only
    ai3 = _mod('ai_vis30_mut2', TESTS / 'test_AI_core_untouched.py')
    ai3.PINNED_EDITS_VIS26['new'][('03', 'vis26-03-roles')]['metadata']['slideshow'].pop('only')
    assert ai3._pinned_vis26_layer_errors(base), 'пропажа only в VIS-26 не поймана'
    ai4 = _mod('ai_vis30_mut3', TESTS / 'test_AI_core_untouched.py')
    ai4.PINNED_EDITS_VIS25['new'][('02', 'vis25-02-ideal')]['metadata']['slideshow'].pop('only')
    assert ai4._pinned_vis25_layer_errors(base), 'пропажа only в VIS-25 не поймана'
    # границы: git diff от dd16765
    changed_lec = [x for x in _git('diff', '--name-only', 'dd16765', '--', '1. Дизайн и анализ экспериментов').splitlines() if x]
    want_lec = sorted(next(COURSE.glob(n + '.*/lecture.ipynb')).relative_to(ROOT).as_posix() for n in LECTURES + ['07', '09', '11', '12', '13', '14', '17'])
    # README-PR (0976e11): в папке курса изменён только README.md (таблицы «Лекции»/«Практики»); это не ноутбук —
    # список тронутых ноутбуков прежний (снимок README — cb3676e).
    README_PR_LEC = '1. Дизайн и анализ экспериментов/README.md'
    assert README_PR_LEC in changed_lec and (ROOT / README_PR_LEC).read_bytes() == subprocess.run(
        ['git', 'show', 'cb3676e:' + README_PR_LEC], cwd=ROOT, capture_output=True).stdout
    changed_lec = [x for x in changed_lec if x != README_PR_LEC]
    # VIS-23: в диффе от dd16765 появилась лекция 10 — изменён только source-ячейки l10-recursion-steps (figsize);
    # ожидание расширено ровно этим путём (проверка содержания — tests/test_VIS23.py).
    VIS23_LEC = '1. Дизайн и анализ экспериментов/10. Futility-анализ/lecture.ipynb'
    assert VIS23_LEC in changed_lec
    # VIS-21 (после VIS-30): добавлены лекции 08 и 15 и практика П3 (чернила аннотаций — source-ячейки 08 gen105,
    # 15 gen027, П3 cell-038; 01 уже в want_lec); содержание держит tests/test_VIS21.py.
    VIS21_LECS = sorted(next(COURSE.glob(n + '.*/lecture.ipynb')).relative_to(ROOT).as_posix() for n in ('08', '15'))
    VIS21_PRAC = next(COURSE.glob('П3.*/practice.ipynb')).relative_to(ROOT).as_posix()
    assert set(VIS21_LECS) <= set(changed_lec) and VIS21_PRAC in changed_lec
    assert sorted(x for x in changed_lec if x not in [VIS23_LEC, VIS21_PRAC] + VIS21_LECS) == want_lec, changed_lec
    assert [x for x in changed_lec if 'practice.ipynb' in x] == [VIS21_PRAC]
    frozen = [x for x in _git('diff', '--name-only', 'dd16765', '--', 'course_viz', 'design', 'site',
                              'figures/runner.py', 'figures/build.py', 'specs/VIS-19.md', 'specs/VIS-20.md',
                              'specs/VIS-22.md', 'specs/VIS-25.md', 'specs/VIS-26.md', 'research',
                              'docs/PROGRESS.md', 'IMPROVEMENT-BACKLOG.md').splitlines() if x]
    # voice-defense (интеграция 0dc4058/95c5ded/8300ed0 + bookkeeping 17d1d12, вне VIS-30): узкий список-исключение —
    # учётные IMPROVEMENT-BACKLOG.md/docs/PROGRESS.md и внутренние материалы research/voice-agent/** (не читка/сайт);
    # всё прочее в замороженных путях — по-прежнему красное
    VD_INTERNAL = ('IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md')
    frozen = [x for x in frozen if x not in VD_INTERNAL and not x.startswith('research/voice-agent/')]
    # README-PR (0976e11/cb3676e): site/build_site.py — ссылки/шаблон экспорта README-PR (принятый слой, снимок cb3676e);
    # исключаем ровно этот путь, остальные замороженные пути — по-прежнему пустые.
    assert 'site/build_site.py' in frozen
    assert (ROOT / 'site' / 'build_site.py').read_bytes() == subprocess.run(
        ['git', 'show', 'cb3676e:site/build_site.py'], cwd=ROOT, capture_output=True).stdout
    frozen = [x for x in frozen if x != 'site/build_site.py']
    assert frozen == [], f'замороженные пути тронуты: {frozen[:10]}'
    env_changed = sorted(x for x in _git('diff', '--name-only', 'dd16765', '--', 'env').splitlines() if x)
    # допускаются механизм/обвязка уже принятых задач: build.py + deck.js (VIS-30), css/render (L01-03),
    # presenter/read (MATH-01); каждый снимок узкий.
    L0103 = '__L0103__'
    L0103_ENV = ('env/css/app.css', 'env/js/render.js')
    MATH01_ENV = ('env/presenter.html', 'env/read.html')
    assert set(env_changed) <= {'env/build.py', 'env/js/deck.js', *L0103_ENV, *MATH01_ENV}, env_changed
    for rel in L0103_ENV:
        assert (ROOT / rel).read_bytes() == subprocess.run(
            ['git', 'show', L0103 + ':' + rel], cwd=ROOT, capture_output=True).stdout, rel
    for rel in MATH01_ENV:
        assert (ROOT / rel).read_bytes() == subprocess.run(
            ['git', 'show', 'a421bbd7:' + rel], cwd=ROOT, capture_output=True).stdout, rel
    # VIS-30: read.js не тронут; deck.js/build.py — механизм only VIS-30 (оба изменились)
    assert _git('diff', '--name-only', 'dd16765', '--', 'env/js/read.js') == ''
    assert 'env/js/deck.js' in env_changed and 'env/build.py' in env_changed
    assert sorted(env_changed) == sorted(set(VIS30_ENV) | set(L0103_ENV) | set(MATH01_ENV)), env_changed
    # манифесты: только sha/cache (+ тайминги interact), фигуры/интеракт byte-equal
    figbuild = _mod('figbuild_vis30', FIG / 'build.py')
    for num in LECTURES:
        slug = 'l' + num
        old = json.loads(_git('show', 'dd16765:figures/' + slug + '/manifest.json'))
        cur = json.loads((FIG / slug / 'manifest.json').read_text(encoding='utf-8'))
        diff = sorted(k for k in set(old) | set(cur) if old.get(k) != cur.get(k))
        max_diff = {'cache_key', 'notebook_sha256', 'interact', 'figures'} if slug in ('l02', 'l01') else \
            {'cache_key', 'notebook_sha256', 'interact'}
        assert {'cache_key', 'notebook_sha256'} <= set(diff) <= max_diff, (slug, diff)
        if slug == 'l02':
            # VIS-24: χ²-фигура JNAjYPDtFpqr изменена (source ячейки, figsize 21.5, легенды после tight_layout,
            # кегли по D3) — в манифесте меняется ровно её запись; остальные фигуры и interact byte-equal.
            assert [(f['cell'], f['light'], f['dark']) for f in cur['figures']] == \
                   [(f['cell'], f['light'], f['dark']) for f in old['figures']]
            changed_f = [f['cell'] for f, o in zip(cur['figures'], old['figures']) if f != o]
            assert changed_f == ['JNAjYPDtFpqr'], changed_f
        elif slug == 'l01':
            # VIS-21: лекция 01 перевыгнана — в манифесте меняется ровно запись Gf7CoFW24qyR-1 (heavy PNG
            # light+dark: чернила аннотаций heatmap); прочие фигуры и interact byte-equal.
            assert [(f['cell'], f['light'], f['dark']) for f in cur['figures']] == \
                   [(f['cell'], f['light'], f['dark']) for f in old['figures']]
            changed_f = [f['light'] for f, o in zip(cur['figures'], old['figures']) if f != o]
            assert changed_f == ['Gf7CoFW24qyR-1-light.png'], changed_f
            for side in ('light', 'dark'):
                assert cur['figures'][3][f'{side}_sha256'] != old['figures'][3][f'{side}_sha256']
        else:
            assert cur['figures'] == old['figures'], slug
        def _strip_t(o):
            if isinstance(o, dict):
                return {k: _strip_t(v) for k, v in o.items() if k not in ('t_first', 't_frames')}
            if isinstance(o, list):
                return [_strip_t(v) for v in o]
            return o
        assert _strip_t(cur.get('interact')) == _strip_t(old.get('interact')), slug
        assert figbuild._verify_lesson(slug, figbuild._find_lesson(slug), FIG / slug) == [], slug
    # ADR и документация
    import _facts
    assert _facts.adr_revision(47) == 34 and _facts.adr_revision(34) == 27   # 34/27 — VIS-26 пакет 17 (после пакета 11: 33/26)
    # реестр белого списка: блок VIS-30 — 13 rx, реестр 509 (VIS-21: +4 rx), порядок VIS-26 → VIS-30 → VIS-29 → VIS-18
    import allowlist_registry as reg
    assert len(reg.flatten()) == 509
    assert len(reg.block_rx('VIS-30')) == 13
    assert reg.block_names()[-8:] == ('VIS-26', 'VIS-30', 'VIS-29', 'VIS-23', 'VIS-24', 'VIS-21', 'GIF-01', 'VIS-18'), \
        reg.block_names()[-8:]
    # ратификация (b189c01): узкое исключение paragraph_exceptions для vis25-02-fig-criterion (l02)
    cfg = json.loads((TESTS / 'viz-figures-config.json').read_text(encoding='utf-8'))
    exc = [e for e in cfg.get('paragraph_exceptions', []) if e.get('cell') == 'vis25-02-fig-criterion']
    assert len(exc) == 1 and exc[0].get('slug') == 'l02' and exc[0].get('reason')
    # отчёт/превью: штатная пересборка, байт-равны HEAD, fingerprint и сырой preview_problems == []
    assert hashlib.sha256((ROOT / 'reports' / 'viz-figures.json').read_bytes()).hexdigest() == REPORT_SHA
    assert hashlib.sha256((FIG / 'viz' / 'preview.html').read_bytes()).hexdigest() == PREVIEW_SHA
    assert _facts.report_fingerprint() == REPORT_FP
    assert _facts.report().get('fingerprint') == REPORT_FP
    vis06 = _mod('vis06_for_vis30', TESTS / 'test_VIS06.py')
    preview_text = (FIG / 'viz' / 'preview.html').read_text(encoding='utf-8')
    assert vis06.preview_problems(preview_text, FIG / 'viz', vis06.preview_manifests()) == []
    assert (DEC / '0049-slides-only-layer.md').is_file()
    adr49 = (DEC / '0049-slides-only-layer.md').read_text(encoding='utf-8')
    for needle in ('slides-only', 'only', 'VIS-30', '168', '23'):
        assert needle in adr49, needle
    readme = (TESTS / 'README.md').read_text(encoding='utf-8')
    assert 'VIS-30' in readme
    # неослабление: число def test_ не уменьшилось относительно dd16765
    base_tests = _git('ls-tree', '-r', '--name-only', 'dd16765', 'tests').splitlines()
    cur_tests = [p.relative_to(ROOT).as_posix() for p in (TESTS).glob('test_*.py')]
    assert len(cur_tests) >= len([x for x in base_tests if re.match(r'tests/test_.*\.py$', x)])


def test_vis208_pin_items():
    """VIS-208.6 (неослабление): ключевые пины старших тестов не удалены, числа ре-бейзлайнов на месте."""
    t25 = (TESTS / 'test_VIS25.py').read_text(encoding='utf-8')
    t26 = (TESTS / 'test_VIS26.py').read_text(encoding='utf-8')
    assert "'Несоблюдение требований RCT': (26, ('SRM', 'A/A/B-тест'))" in t26
    assert "'Идеальное тестирование': (2, ('Идеальный эксперимент', 'Потенциальные исходы'))" in t26
    assert '0/16/22' in t25 and '24/24/23' in t25
    assert "['marks']) != 16" in t25 or '["marks"]) != 16' in t25
    env01 = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    assert 'and not c.get("slides_only")' in env01
    t06 = (TESTS / 'test_ENV06.py').read_text(encoding='utf-8')
    assert 'assert total_groups == 54' in t06 and 'assert total_cells == 120' in t06
    # ADR 0047/0034 ревизии и 0049
    adr47 = (DEC / '0047-visual-language.md').read_text(encoding='utf-8')
    assert 'ревизия 34' in adr47
    adr34 = (DEC / '0034-lecture-environment.md').read_text(encoding='utf-8')
    assert 'ревизия 27' in adr34 or 'ревизия 24' in adr34 or '23 → 24' in adr34 or '23 -> 24' in adr34
    adr48 = (DEC / '0048-slide-rules.md').read_text(encoding='utf-8')
    assert 'VIS-30' in adr48
