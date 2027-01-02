# -*- coding: utf-8 -*-
"""L02-02a → L02-02b: TECH8-чистка code-ячеек лекции 02 после удаления [68] (specs/L02-02a.md, specs/L02-02b.md v1.1)."""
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
BASE = 'b74d5489'  # принятый a (128 cells); b удаляет b15-session-break и меняет [17]
TECH_OLD = [1, 35, 66, 76, 84, 92, 112, 125]
TECH = [1, 35, 66, 75, 83, 91, 111, 124]  # новые индексы после удаления [68]


def _nb():
    return json.loads(NB.read_text(encoding='utf-8'))


def _base_nb():
    return json.loads(subprocess.check_output(['git', 'show', f'{BASE}:{REL}'], cwd=ROOT).decode('utf-8'))


def _src(c):
    s = c.get('source', '')
    return ''.join(s) if isinstance(s, list) else s


def _cid(c):
    return c.get('id') or (c.get('metadata') or {}).get('id')


def _sha(t):
    return hashlib.sha256(t.encode('utf-8')).hexdigest()


def _canon(o):
    return json.dumps(o, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


# ---------------------------------------------------------------- INV-01

def test_l02_02a_01_exact_sources_of_tech_cells():
    nb, base = _nb(), _base_nb()
    assert len(nb['cells']) == 127 and len(base['cells']) == 128
    for old_i, i in zip(TECH_OLD, TECH):
        c, b = nb['cells'][i], base['cells'][old_i]
        assert c['cell_type'] == 'code', i
        assert _src(c) == _src(b), i
        assert _src(c) != _src(base['cells'][old_i]) or old_i is not None
        assert c.get('outputs') == b.get('outputs'), i
        assert c.get('execution_count') == b.get('execution_count'), i
        assert (c.get('metadata') or {}) == (b.get('metadata') or {}), i
        for bad in ('ADR', 'ENV-43', 'VIS-24', 'VIS-22', 'SEED_B12A_02', '@title'):
            assert bad not in _src(c), (i, bad)
    s1 = _src(nb['cells'][1])
    assert s1.split('\n')[0] == 'SEED = 2026'
    s124 = _src(nb['cells'][124])
    assert 'SEED_TASK = 1202' in s124 and 'np.random.default_rng(SEED_TASK)' in s124 and 'SEED_B12A_02' not in s124
    assert 'при верной H0 доля отвержений = α' in _src(nb['cells'][35])
    assert '# z-статистика A/A-теста' in _src(nb['cells'][111])
    for i in TECH:
        compile(_src(nb['cells'][i]), f'cell-{i}', 'exec')


# ---------------------------------------------------------------- INV-02

def test_l02_02a_02_structure_unchanged():
    nb, base = _nb(), _base_nb()
    cells, bcells = nb['cells'], base['cells']
    assert len(cells) == 127 and len(bcells) == 128
    assert {k: v for k, v in nb.items() if k != 'cells'} == {k: v for k, v in base.items() if k != 'cells'}
    old_surv = [c for c in bcells if _cid(c) != 'b15-session-break']
    assert [_cid(c) for c in cells] == [_cid(c) for c in old_surv]
    changed = [i for i, (b, c) in enumerate(zip(old_surv, cells)) if _src(b) != _src(c)]
    assert changed == [17], changed
    for i, (b, c) in enumerate(zip(old_surv, cells)):
        assert _cid(b) == _cid(c), i
        assert b['cell_type'] == c['cell_type'], i
        assert (b.get('metadata') or {}) == (c.get('metadata') or {}), i
        assert c.get('outputs') == b.get('outputs'), ('outputs changed', i)
        assert c.get('execution_count') == b.get('execution_count'), ('execution_count changed', i)
    assert not any(_cid(c) == 'b15-session-break' for c in cells)
    assert len([c for c in cells if c['cell_type'] == 'code']) == 23
    assert [i for i, c in enumerate(cells) if c['cell_type'] == 'code' and 'interact(' in _src(c)] == [42, 48]
    for i in (18, 22, 31, 32, 42, 48, 97, 33, 34, 36, 41, 43, 47, 49, 93, 94, 95, 96, 98):
        b = old_surv[i]
        assert _src(cells[i]) == _src(b), i
    for i in (42, 48):
        assert any('application/vnd.jupyter.widget-view+json' in (o.get('data') or {}) for o in cells[i].get('outputs') or []), i
    md97 = cells[97].get('metadata') or {}
    assert md97.get('tags') == ['hide-input'] and md97 == (old_surv[97].get('metadata') or {})
    refs = tomllib.loads((ROOT / 'practice-kit/kit/refs.toml').read_text(encoding='utf-8'))['refs']
    texts = [_src(c) for c in cells]
    for ref in refs.values():
        if ref['lecture'] == '02':
            assert sum(1 for t in texts for ln in re.findall(r'^#{1,6} (.+?)\s*$', t, re.M) if ln == ref['heading']) == 1, ref['heading']
    assert any(ln == 'Матрица ошибок (Confusion matrix), ошибки 1 и 2 рода' for ln in re.findall(r'^#{1,6} (.+?)\s*$', _src(cells[33]), re.M))


# ---------------------------------------------------------------- INV-03

def test_l02_02a_03_registries_and_numcheck():
    nb, base = _nb(), _base_nb()
    reg = json.loads((TESTS / 'l0201_registry.json').read_text(encoding='utf-8'))
    old_reg = json.loads(subprocess.check_output(['git', 'show', f'{BASE}:tests/l0201_registry.json'], cwd=ROOT).decode('utf-8'))
    assert reg['lesson'] == '02' and len(reg['cells']) == 127 and reg['ported_outputs'] == {}
    assert reg['notebook_meta_sha256'] == old_reg['notebook_meta_sha256'] == _sha(_canon({k: v for k, v in nb.items() if k != 'cells'}))
    for i, (c, rec) in enumerate(zip(nb['cells'], reg['cells'])):
        assert rec['id'] == _cid(c), i
        assert rec['type'] == c['cell_type'], i
        assert rec['source_sha256'] == _sha(_src(c)), i
        assert rec['metadata_sha256'] == _sha(_canon(c.get('metadata') or {})), i
    sys.path.insert(0, str(TESTS))
    import test_AI_core_untouched as ai
    import numcheck
    assert ai.l0201_problems(nb) == []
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

    code = [c for c in nb['cells'] if c['cell_type'] == 'code']
    actual = {}
    for c in nb['cells']:
        if c['cell_type'] != 'markdown':
            continue
        toks = [m.group(0) for m in numcheck.NUM_RE.finditer(_src(c))]
        u = numcheck.unconfirmed(toks, code, ('id', 'pct'))
        if u:
            actual[_cid(c) or '#'] = sorted(set(u))

    pr = json.loads((TESTS / 'p106_registry.json').read_text(encoding='utf-8'))
    old_pr = json.loads(subprocess.check_output(['git', 'show', f'{BASE}:tests/p106_registry.json'], cwd=ROOT).decode('utf-8'))
    l02, old_l02 = pr['lectures']['02'], old_pr['lectures']['02']
    assert l02['changed'] == sorted((i if i < 68 else i - 1) for i in old_l02['changed'])
    assert len(l02['changed']) == 75
    assert l02['after_cells'] == 127 and l02['only_removed'] == 46 and l02['before_cells'] == 173
    assert len(l02['cells']) == len(l02['ids_after']) == 127 and 'b15-session-break' not in l02['ids_after']
    for i, rec in enumerate(l02['cells']):
        old_i = i if i < 68 else i + 1
        assert rec['i'] == i and rec['id'] == _cid(nb['cells'][i]), i
        assert rec['sha256'] == _sha(_src(nb['cells'][i])), i
        assert rec['before_sha256'] == old_l02['cells'][old_i]['before_sha256'], i
        assert rec['changed'] == (i in set(l02['changed'])), i
    assert pr['reading']['total_visible'] == 1752 and pr['reading']['total_slides'] == 502
    assert pr['reading']['lectures']['l02']['visible'] == 127 and pr['reading']['lectures']['l02']['slides'] == 29
    assert pr['reading']['all']['l02'] == pr['reading']['lectures']['l02']
    h = hashlib.sha256()
    for c in nb['cells']:
        h.update(_src(c).encode('utf-8') + b'\x00')
    assert pr['reading']['lectures']['l02']['visible_sha256'] == h.hexdigest()
    expected_nc = {k: v for k, v in old_pr['numcheck_before']['02'].items() if k != 'PsZii5EdGQID'}
    assert len(actual) == 11 and 'PsZii5EdGQID' not in actual
    assert actual == pr['numcheck_before']['02'] == expected_nc


# ---------------------------------------------------------------- INV-04

def test_l02_02a_04_build_and_headless(built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    assert 'slides 502' in built_site.proc.stdout
    d = json.loads((built_site.out / 'env' / 'data' / 'l02.json').read_text(encoding='utf-8'))
    assert len(d['cells']) == 127 and len(d['slides']) == 29
    assert not any('frames' in c for c in d['cells'])
    pr = json.loads((TESTS / 'p106_registry.json').read_text(encoding='utf-8'))
    slides_sha = _sha(_canon(d['slides']))
    assert pr['reading']['lectures']['l02']['slides_sha256'] == slides_sha == pr['reading']['all']['l02']['slides_sha256']
    chk = subprocess.run([sys.executable, str(ROOT / 'env' / 'build.py'), '--check', '--root', str(ROOT),
                          '--out', str(built_site.out)], capture_output=True, text=True, encoding='utf-8')
    assert chk.returncode == 0 and '24 из 24 ok' in chk.stdout, chk.stdout + chk.stderr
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
            overflow: Array.from(document.querySelectorAll('.katex-display')).map(e => ({id: e.closest('.cell') ? e.closest('.cell').id : '', over: e.scrollWidth > e.clientWidth + 1})).filter(x => x.over),
            tables: document.querySelectorAll('.cell table').length,
            pan: document.querySelectorAll('.frames-panel').length,
            ranges: document.querySelectorAll('input[type=range]').length,
            interactive: document.querySelectorAll('.cell-interactive').length,
            widgetViews: [42, 48].map(i => document.querySelectorAll('#cell-' + i + ' .widget-view').length),
            img111: document.querySelectorAll('#cell-110 img').length,
            text: document.body.innerText,
            techText: [1, 35, 66, 75, 83, 91, 111, 124].map(i => cellText('cell-' + i)).join('\n'),
            t17: cellText('cell-17')};
        })()""")
        urls = cdp.urls()
        bad_urls = [u for u in urls if '/api/' in u or u.startswith('ws://') or u.startswith('wss://') or 'server.json' in u]
        assert not [f for f in cdp.http_failures() if not f[1].endswith('/favicon.ico')], cdp.http_failures()
    assert got['cells'] == 124
    assert [b['id'] for b in got['boxes']] == ['cell-19', 'cell-23', 'cell-40', 'cell-44', 'cell-49', 'cell-59', 'cell-67', 'cell-76', 'cell-84', 'cell-87', 'cell-92', 'cell-98', 'cell-102', 'cell-113']
    assert all(b['label'] == 'Что показывает вывод' and b['paras'] == 1 for b in got['boxes'])
    assert got['codeBlocks'] == 21 and got['katex'] == 34
    assert {x['id'] for x in got['overflow']} == {'cell-32'}, got['overflow']
    assert got['tables'] == 5 and got['pan'] == 0 and got['ranges'] == 0 and got['interactive'] == 2
    assert all(x >= 1 for x in got['widgetViews']) and got['img111'] >= 1
    assert 'Три типа тестов по цели' in got['t17'] and 'Futility' not in got['t17'] and 'SEED_B12A_02' not in got['text']
    for bad in ('ADR 0036', 'ADR 0041', 'ENV-43', 'VIS-24', 'VIS-22', 'SEED_B12A_02', 'Конец первой пары', 'Вторая пара начинается', 'Run before', 'Run All Above'):
        assert bad not in got['techText'], bad
    assert bad_urls == [], bad_urls


# ---------------------------------------------------------------- INV-05

def test_l02_02a_05_boundaries_and_q17_alias():
    out = subprocess.check_output(['git', 'diff', '--name-only', 'b9eccc08', '--', 'env', 'practice-kit', 'figures',
                                   'assets', 'README.md', 'docs'], cwd=ROOT).decode().splitlines()
    assert out == [], out

    sys.path.insert(0, str(TESTS))
    import test_Q17 as q17
    assert set(q17.HEAD_ALIASES) == {(q17.LEC02, q17.TASK)}
    assert q17.HEAD_ALIASES[(q17.LEC02, q17.TASK)] == (('SEED_B12A_02', 'SEED_TASK'),)
    nb = _nb()
    task = next(c for c in nb['cells'] if _cid(c) == q17.TASK)
    assert 'SEED_B12A_02' not in _src(task) and 'SEED_TASK = 1202' in _src(task)
    assert q17._alias_source(task, q17.LEC02, q17.TASK) != task
    assert q17._alias_source(task, q17.LEC02, 'c34') is task
    assert q17._alias_source(task, 'other/path', q17.TASK) is task
    assert q17._q17_cells_differ_on_head() == []
