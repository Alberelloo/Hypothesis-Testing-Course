# -*- coding: utf-8 -*-
"""L02-02b — [17] три типа тестов без дубля/Futility, удаление [68] «Конец первой пары» (specs/L02-02b.md v1.1)."""
from __future__ import annotations

import copy
import hashlib
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

from exec_helpers import ROOT

TESTS = Path(__file__).resolve().parent
REL = '1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb'
NB = ROOT / REL
BASE_B = 'b74d5489'
TECH_OLD = {1, 35, 66, 76, 84, 92, 112, 125}
TECH_NEW = {1, 35, 66, 75, 83, 91, 111, 124}
TARGET_SHA = 'e1b8f21fbbd566886eec74eff9edc35dd0c06f32943a7bd67ac0af41371a1de3'
TARGET_NI = 'Non-inferiority Tests (тест не меньшей эффективности)'
TARGET_HASHES = {'7F9zZYycm_wV', 'FvaAS43xez2e', 'eVpXBJeJUTah', 'j6qO7TW6mdP_', 'pirTWcjvYxbI', 'uXne4pn7mQgA', '8Q3UXQ3dYxbI', 'owmHK_duKiwG', 'noTrRxbrvB5m', '64r9LoXmaoBf', 'c6', 'oCHWuHYIUzqg', 'zwKFHQQhYxbI', 'o9S61L8YUv5X', 'ZM2mdk8vdkwn', 'ufMjpO1KZzcX', '5RScBctTpGLQ', 'uXne4pn7mQgA-2', 'uXne4pn7mQgA-3', 'PPGmHecq2ujp', 'L1I-ZjVVpJYB', 'OUs12ravYdAN', 'h9HGaM6VZ9IX'}


def _nb():
    return json.loads(NB.read_text(encoding='utf-8'))


def _base_nb():
    return json.loads(subprocess.check_output(['git', 'show', f'{BASE_B}:{REL}'], cwd=ROOT).decode('utf-8'))


def _src(c):
    s = c.get('source', '')
    return ''.join(s) if isinstance(s, list) else s


def _cid(c):
    return c.get('id') or (c.get('metadata') or {}).get('id')


def _sha(t):
    return hashlib.sha256(t.encode('utf-8')).hexdigest()


def _canon(o):
    return json.dumps(o, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def _atx(text, level=None):
    pat = r'^(#{1,6}) (.+?)\s*$' if level is None else r'^#{' + str(level) + r'} (.+?)\s*$'
    return [m.group(m.lastindex) for m in re.finditer(pat, text, re.M)]


def _h4(text):
    return [m.group(1) for m in re.finditer(r'^#### (.+?)\s*$', text, re.M)]


# ---------------------------------------------------------------- INV-01

def test_l02_02b_01_cell17_target():
    nb = _nb()
    c = nb['cells'][17]
    s = _src(c)
    assert _cid(c) == 'PsZii5EdGQID' and c['cell_type'] == 'markdown'
    assert (c.get('metadata') or {}) == {'id': 'PsZii5EdGQID'} and c.get('outputs', []) == []
    assert _sha(s) == TARGET_SHA
    assert s.split('\n')[0] == '**Три типа тестов по цели:**'
    assert not s.split('\n')[0].startswith('#')
    assert _h4(s) == ['Superiority Tests (тест на превосходство)', TARGET_NI, 'Equivalence Tests (тест на эквивалентность)']
    assert s.count('#### ' + TARGET_NI) == 1
    for bad in ('Futility', 'бесперспективность', '\\Delta_{min}', '2. **Non-inferiority', '1. **Superiority', '3. **Equivalence'):
        assert bad not in s, bad
    for good in ('**Формулировка:**', 'H_0: \\mu_{new} - \\mu_{ref} \\le \\delta', 'H_0: \\mu_{new} - \\mu_{ref} \\le -\\delta',
                 'H_0: \\left(\\mu_{new} - \\mu_{ref} \\le -\\delta \\right)', 'Вот визуализация, показывающая разницу между первыми тремя видами тестов:'):
        assert good in s, good
    assert s.rstrip().endswith('Вот визуализация, показывающая разницу между первыми тремя видами тестов:')
    # ровно один ATX с NI в ноутбуке
    assert sum(1 for x in nb['cells'] for ln in _atx(_src(x)) if ln == TARGET_NI) == 1


# ---------------------------------------------------------------- INV-02

def test_l02_02b_02_structure_and_protected():
    nb, base = _nb(), _base_nb()
    actual, old = nb['cells'], base['cells']
    assert len(actual) == 127 and len(old) == 128
    old_surv = [c for c in old if _cid(c) != 'b15-session-break']
    assert len(old_surv) == 127
    assert [_cid(c) for c in actual] == [_cid(c) for c in old_surv]
    assert not any(_cid(c) == 'b15-session-break' for c in actual)
    assert 'b15-session-break' not in json.dumps(nb, ensure_ascii=False)
    changed = []
    for i, (b, c) in enumerate(zip(old_surv, actual)):
        assert b['cell_type'] == c['cell_type'], i
        bm, cm = dict(b.get('metadata') or {}), dict(c.get('metadata') or {})
        if _cid(c) in {'l02-delta-method','pfZpt4kjjeJj','rfatG62ejbxw','OzbHpIzQUOvs','A-r6XjYfUTiB','JzbqcXGjUnYb','ctYfLI8rUO9H','qyv9t7hDUztC','b14-func-md'}:
            assert cm.get('toc') is False and {k: v for k, v in cm.items() if k != 'toc'} == bm, i
        else:
            assert cm == bm, i
        assert c.get('outputs') == b.get('outputs'), ('outputs changed', i)
        assert c.get('execution_count') == b.get('execution_count'), ('execution_count changed', i)
        if _src(b) != _src(c):
            changed.append(i)
    RESTORED_C = {i for i, c in enumerate(actual) if _cid(c) in set(TARGET_HASHES)}
    assert changed == sorted(RESTORED_C | {17, 32}), changed
    assert {k: v for k, v in nb.items() if k != 'cells'} == {k: v for k, v in base.items() if k != 'cells'}
    assert len([c for c in actual if c['cell_type'] == 'code']) == 23
    assert [i for i, c in enumerate(actual) if c['cell_type'] == 'code' and 'interact(' in _src(c)] == [42, 48]
    for i in [i for i in range(127) if i != 17 and i not in RESTORED_C and i != 32]:
        if _src(actual[i]) != _src(old_surv[i]):
            raise AssertionError(('source changed unexpectedly', i))
    for i in (31, 18, 22):
        assert _src(actual[i]) == _src(old_surv[i]) and actual[i].get('outputs') == old_surv[i].get('outputs')
    assert _sha(_src(actual[31])) == '3ef0b6bfd76b93280b421e89c537431b5375fc48b592a05e69530a77423c0ba7'
    assert _sha(_src(actual[32])) == 'ea2d66d39af9bd3e2c1189b9459975ed4cdc973e33f7c27955b3ca960c9fbdf7'
    for i in (42, 48):
        assert any('application/vnd.jupyter.widget-view+json' in (o.get('data') or {}) for o in actual[i].get('outputs') or [])
    assert (actual[97].get('metadata') or {}).get('tags') == ['hide-input']
    assert len([c for c in actual if c['cell_type'] == 'markdown']) == 104
    # 6 refs-якорей (7 refs в актуальном main PF-00) и [33] ATX
    refs = tomllib.loads((ROOT / 'practice-kit/kit/refs.toml').read_text(encoding='utf-8'))['refs']
    texts = [_src(c) for c in actual]
    for ref in refs.values():
        if ref['lecture'] == '02':
            assert sum(1 for t in texts for ln in _atx(t) if ln == ref['heading']) == 1, ref['heading']
    assert _atx(_src(actual[33])) == ['Матрица ошибок (Confusion matrix), ошибки 1 и 2 рода']
    # новый [17] остаётся в слайде 4 вместе с [16],[18],[19]
    built = json.loads((ROOT / 'site_build' / 'env' / 'data' / 'l02.json').read_text(encoding='utf-8'))
    assert len(built['slides']) == 29 and 17 in built['slides'][4]['cells'] or any(17 in s['cells'] for s in built['slides'] if s['n'] == 3)
    assert not any('Конец первой пары' in json.dumps(s, ensure_ascii=False) for s in built['slides'])


# ---------------------------------------------------------------- INV-03

def test_l02_02b_03_registries_and_numcheck():
    nb = _nb()
    base_pr = json.loads(subprocess.check_output(['git', 'show', f'{BASE_B}:tests/p106_registry.json'], cwd=ROOT).decode('utf-8'))
    old_l02 = base_pr['lectures']['02']
    old_changed = set(old_l02['changed'])
    expected_changed = [1, 10, 12, 13, 16, 17, 18, 19, 21, 22, 23, 30, 32, 35, 37, 38, 40, 42, 44, 46, 47, 48, 49, 58, 59, 66, 67, 72, 75, 76, 80, 81, 83, 84, 86, 87, 90, 91, 92, 93, 97, 98, 100, 101, 102, 104, 107, 109, 111, 113, 115, 120, 121, 124]
    assert len(expected_changed) == 54
    reg = json.loads((TESTS / 'l0201_registry.json').read_text(encoding='utf-8'))
    old_reg = json.loads(subprocess.check_output(['git', 'show', f'{BASE_B}:tests/l0201_registry.json'], cwd=ROOT).decode('utf-8'))
    assert reg['lesson'] == '02' and len(reg['cells']) == 127 and reg['ported_outputs'] == {}
    assert reg['notebook_meta_sha256'] == old_reg['notebook_meta_sha256'] == _sha(_canon({k: v for k, v in nb.items() if k != 'cells'}))
    for i, (c, rec) in enumerate(zip(nb['cells'], reg['cells'])):
        assert rec['id'] == _cid(c) and rec['type'] == c['cell_type'], i
        assert rec['source_sha256'] == _sha(_src(c)), i
        assert rec['metadata_sha256'] == _sha(_canon(c.get('metadata') or {})), i
    assert reg['cells'][17]['source_sha256'] == TARGET_SHA
    sys.path.insert(0, str(TESTS))
    import test_AI_core_untouched as ai
    import numcheck
    assert ai.l0201_problems(nb) == []
    assert ai.P107_CELLS[('02', 'PsZii5EdGQID')] == TARGET_SHA
    for idx in (1, 17, 31, 32, 35, 66, 75, 83, 91, 111, 124):
        mut = copy.deepcopy(nb)
        c = mut['cells'][idx]
        c['source'] = _src(c) + ('x' if c['cell_type'] == 'markdown' else '\n# x\n')
        assert ai.l0201_problems(mut), ('source mutation not detected', idx)
    mut = copy.deepcopy(nb)
    mut['cells'][5].setdefault('metadata', {})['x'] = 1
    assert ai.l0201_problems(mut)
    mut = copy.deepcopy(nb)
    mut['metadata']['x'] = 1
    assert ai.l0201_problems(mut)
    mut = copy.deepcopy(nb)
    mut['cells'].pop()
    assert ai.l0201_problems(mut)

    pr = json.loads((TESTS / 'p106_registry.json').read_text(encoding='utf-8'))
    l02 = pr['lectures']['02']
    assert l02['changed'] == expected_changed and len(l02['changed']) == 54
    assert l02['after_cells'] == 127 and l02['only_removed'] == 46 and l02['before_cells'] == 173
    assert l02['slideshow_before'] == old_l02['slideshow_before'] == 64
    assert l02['slideshow_after'] == old_l02['slideshow_after'] == 0
    assert l02['slideshow_nononly'] == old_l02['slideshow_nononly'] == 19
    assert l02['vis_ids'] == old_l02['vis_ids']
    assert len(l02['cells']) == len(l02['ids_after']) == 127 and 'b15-session-break' not in l02['ids_after']
    for i, rec in enumerate(l02['cells']):
        old_i = i if i < 68 else i + 1
        assert rec == {'i': i, 'id': _cid(nb['cells'][i]), 'type': nb['cells'][i]['cell_type'], 'sha256': _sha(_src(nb['cells'][i])),
                       'before_sha256': old_l02['cells'][old_i]['before_sha256'], 'changed': i in set(expected_changed)}, i
    assert pr['reading']['total_visible'] == 1752 and pr['reading']['total_slides'] == 502
    assert pr['reading']['lectures']['l02']['visible'] == 127 and pr['reading']['lectures']['l02']['slides'] == 29
    assert pr['reading']['all']['l02'] == pr['reading']['lectures']['l02']
    h = hashlib.sha256()
    for c in nb['cells']:
        h.update(_src(c).encode('utf-8') + b'\x00')
    assert pr['reading']['lectures']['l02']['visible_sha256'] == h.hexdigest()
    built = json.loads((ROOT / 'site_build' / 'env' / 'data' / 'l02.json').read_text(encoding='utf-8'))
    assert _sha(_canon(built['slides'])) == pr['reading']['lectures']['l02']['slides_sha256']
    code = [c for c in nb['cells'] if c['cell_type'] == 'code']
    actual_nc = {}
    for c in nb['cells']:
        if c['cell_type'] != 'markdown':
            continue
        toks = [m.group(0) for m in numcheck.NUM_RE.finditer(_src(c))]
        u = numcheck.unconfirmed(toks, code, ('id', 'pct'))
        if u:
            actual_nc[_cid(c) or '#'] = sorted(set(u))
    expected_nc = {k: v for k, v in base_pr['numcheck_before']['02'].items() if k != 'PsZii5EdGQID'}
    expected_nc['OUs12ravYdAN'] = ['90']
    expected_nc['PPGmHecq2ujp'] = ['2.2', '707816']
    assert len(actual_nc) == 13 and 'PsZii5EdGQID' not in actual_nc
    assert actual_nc == pr['numcheck_before']['02'] == expected_nc


# ---------------------------------------------------------------- INV-04

def test_l02_02b_04_build_and_headless(built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    assert 'slides 502' in built_site.proc.stdout
    d = json.loads((built_site.out / 'env' / 'data' / 'l02.json').read_text(encoding='utf-8'))
    assert len(d['cells']) == 127 and len(d['slides']) == 29
    assert not any('frames' in c for c in d['cells'])
    pr = json.loads((TESTS / 'p106_registry.json').read_text(encoding='utf-8'))
    assert pr['reading']['lectures']['l02']['slides_sha256'] == _sha(_canon(d['slides']))
    chk = subprocess.run([sys.executable, str(ROOT / 'env' / 'build.py'), '--check', '--root', str(ROOT),
                          '--out', str(built_site.out)], capture_output=True, text=True, encoding='utf-8')
    assert chk.returncode == 0 and '24 из 24 ok' in chk.stdout, chk.stdout + chk.stderr
    import importlib.util
    spec = importlib.util.spec_from_file_location('t_env40', TESTS / 'test_ENV40.py')
    env40 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(env40)
    toc = env40.toc_entries(d, None)
    assert len(toc) == 25, len(toc)
    assert all('Конец первой пары' not in e['text'] for e in toc)
    assert any(e['text'] == 'Superiority Tests (тест на превосходство)' for e in toc)
    assert not any(e['text'] == 'Non-inferiority Tests (тест не меньшей эффективности)' for e in toc)
    from test_ENV26 import _headless, _evaluate, _wait, _static_server
    with _headless() as cdp, _static_server(built_site.out / 'env') as base:
        cdp.call('Page.navigate', {'url': base + '/read.html#l02'})
        assert _wait(cdp, "document.querySelectorAll('.cell').length > 100", 90)
        assert _wait(cdp, "document.querySelectorAll('.box[data-box=\"walkthrough\"]').length === 14", 60)
        got = _evaluate(cdp, r"""(() => {
          document.querySelectorAll('details.code-block').forEach(d => d.open = true);
          const boxEls = Array.from(document.querySelectorAll('.box[data-box="walkthrough"]'));
          const boxes = boxEls.map(b => ({id: b.closest('.cell').id,
            label: b.querySelector('.box-label') ? b.querySelector('.box-label').textContent.trim() : null,
            paras: b.querySelectorAll('p:not(.box-label)').length}));
          const cellText = id => { const c = document.getElementById(id); return c ? c.innerText : ''; };
          return {cells: document.querySelectorAll('.cell').length, boxes,
            codeBlocks: document.querySelectorAll('details.code-block').length,
            katex: document.querySelectorAll('.katex-display').length,
            overflow: Array.from(document.querySelectorAll('.katex-display')).map(e => ({id: e.closest('.cell') ? e.closest('.cell').id : '', sw: e.scrollWidth, cw: e.clientWidth, over: e.scrollWidth > e.clientWidth + 1})).filter(x => x.over),
            tables: document.querySelectorAll('.cell table').length,
            pan: document.querySelectorAll('.frames-panel').length,
            ranges: document.querySelectorAll('input[type=range]').length,
            interactive: document.querySelectorAll('.cell-interactive').length,
            widgetViews: [42, 48].map(i => document.querySelectorAll('#cell-' + i + ' .widget-view').length),
            img107: document.querySelectorAll('#cell-107 img').length,
            img111: document.querySelectorAll('#cell-110 img').length,
            imgCell111: (() => { const e = document.querySelector('#cell-110 img'); return e ? {src: e.getAttribute('src'), alt: e.getAttribute('alt'), width: e.getAttribute('width')} : null; })(),
            d97: document.querySelectorAll('#cell-97 details.code-block').length,
            d122: document.querySelectorAll('#cell-122 details').length,
            d125: document.querySelectorAll('#cell-125 details').length,
            sum125: document.querySelector('#cell-125 details summary') ? document.querySelector('#cell-125 details summary').textContent.trim() : null,
            text: document.body.innerText, tocText: (document.querySelector('.toc, nav.md-nav--secondary, #toc') || document.body).innerText,
            t17: cellText('cell-17')};
        })()""")
        urls = cdp.urls()
        bad_urls = [u for u in urls if '/api/' in u or u.startswith('ws://') or u.startswith('wss://') or 'server.json' in u]
        assert not [f for f in cdp.http_failures() if not f[1].endswith('/favicon.ico')], cdp.http_failures()
    assert got['cells'] == 124, got['cells']
    assert [b['id'] for b in got['boxes']] == ['cell-19', 'cell-23', 'cell-40', 'cell-44', 'cell-49', 'cell-59', 'cell-67', 'cell-76', 'cell-84', 'cell-87', 'cell-92', 'cell-98', 'cell-102', 'cell-113'], got['boxes']
    assert all(b['label'] == 'Что показывает вывод' and b['paras'] == 1 for b in got['boxes'])
    assert got['codeBlocks'] == 21 and got['katex'] == 34
    assert [(x['id'], x['sw'], x['cw']) for x in got['overflow']] == [('cell-32', 955, 874), ('cell-46', 994, 906)], got['overflow']
    assert got['tables'] == 5 and got['pan'] == 0 and got['ranges'] == 0 and got['interactive'] == 2
    assert all(x >= 1 for x in got['widgetViews']) and got['img107'] >= 1 and got['img111'] >= 1
    assert got['imgCell111'] and got['imgCell111']['src'].endswith('assets/l02_peeking.gif') and got['imgCell111']['width'] == '100%'
    assert got['d97'] >= 1 and got['d122'] >= 1 and got['d125'] >= 1 and got['sum125'] == 'Разбор'
    assert got['t17'].startswith('Три типа тестов по цели')
    for w in ('Superiority Tests (тест на превосходство)', 'Non-inferiority Tests (тест не меньшей эффективности)', 'Equivalence Tests (тест на эквивалентность)'):
        assert w in got['t17'], w
    for bad in ('Futility', 'бесперспективность', '2. **Non-inferiority', 'Конец первой пары', 'Вторая пара начинается', 'Run before', 'Run All Above', 'SEED_B12A_02'):
        assert bad not in got['text'], bad
    assert 'Superiority Tests (тест на превосходство)' in got['tocText']
    assert 'Конец первой пары' not in got['tocText']
    for w in ('Подглядывание (peeking)', 'Peeking (подглядывание)', '21.4%', 'Итоги', 'SEED_TASK'):
        assert w in got['text'], w
    assert bad_urls == [], bad_urls


# ---------------------------------------------------------------- INV-05

def test_l02_02b_05_boundaries_and_reports():
    out = subprocess.check_output(['git', 'diff', '--name-only', BASE_B, '--', 'env', 'practice-kit', 'figures',
                                   'assets', 'README.md', 'docs', 'practice-kit/kit/refs.toml'], cwd=ROOT).decode().splitlines()
    assert set(out) <= {'env/build.py', 'env/js/read.js'}, out
    names = subprocess.check_output(['git', 'diff', '--name-only', BASE_B], cwd=ROOT).decode('utf-8').splitlines()
    allowed = {REL, 'IMPROVEMENT-BACKLOG.md', 'tests/l0201_registry.json', 'tests/p106_registry.json', 'tests/test_P1_05_lecture.py',
               'tests/test_P1_07_lecture.py', 'tests/test_AI_core_untouched.py', 'tests/test_ENV01.py',
               'tests/test_L02_02a.py', 'tests/test_L02_02b.py', 'tests/test_L02_02c.py', 'reports/coder-L02-02b.md', 'reports/tester-L02-02b.md', 'reports/coder-L02-02c.md', 'reports/tester-L02-02c.md', 'env/build.py', 'env/js/read.js', 'tests/test_ENV40.py', 'tests/test_P1_05_lecture.py', 'tests/test_P1_07_lecture.py', 'tests/test_AI_core_untouched.py', 'tests/test_P1_04_lecture.py', 'tests/test_L02_02d.py', 'reports/coder-L02-02d.md', 'reports/tester-L02-02d.md'}
    allowed |= {f'tests/test_L02_01{s}.py' for s in 'abcdefgh'}
    extra = [f for f in names if f not in allowed and not f.startswith('specs/L02-02')]
    assert extra == [], extra
    assert (ROOT / 'reports' / 'coder-L02-02b.md').exists()
