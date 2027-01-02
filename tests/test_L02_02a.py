# -*- coding: utf-8 -*-
"""L02-02a TECH8 → cumulatively after L02-02c (127 cells, base c ced33029)."""
from __future__ import annotations
import hashlib, json, re, subprocess, sys
from pathlib import Path
from exec_helpers import ROOT
TESTS = Path(__file__).resolve().parent
REL = '1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb'
NB = ROOT / REL
BASE_C = 'ced33029'
TECH = [1, 35, 66, 75, 83, 91, 111, 124]


def _nb(): return json.loads(NB.read_text(encoding='utf-8'))
def _base(): return json.loads(subprocess.check_output(['git', 'show', f'{BASE_C}:{REL}'], cwd=ROOT).decode('utf-8'))
def _src(c):
    s = c.get('source', ''); return ''.join(s) if isinstance(s, list) else s
def _cid(c): return c.get('id') or (c.get('metadata') or {}).get('id')
def _sha(t): return hashlib.sha256(t.encode('utf-8')).hexdigest()
def _canon(o): return json.dumps(o, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def test_l02_02a_01_tech_sources_unchanged_since_b():
    nb, base = _nb(), _base()
    for i in TECH:
        c, b = nb['cells'][i], base['cells'][i]
        assert c['cell_type'] == 'code' and _src(c) == _src(b), i
        assert c.get('outputs') == b.get('outputs') and c.get('execution_count') == b.get('execution_count'), i
        assert (c.get('metadata') or {}) == (b.get('metadata') or {}), i
        for bad in ('ADR', 'ENV-43', 'VIS-24', 'VIS-22', 'SEED_B12A_02', '@title'):
            assert bad not in _src(c), (i, bad)
    assert _src(nb['cells'][1]).split('\n')[0] == 'SEED = 2026'
    assert 'SEED_TASK = 1202' in _src(nb['cells'][124]) and 'np.random.default_rng(SEED_TASK)' in _src(nb['cells'][124])
    assert 'при верной H0 доля отвержений = α' in _src(nb['cells'][35])
    assert '# z-статистика A/A-теста' in _src(nb['cells'][111])
    for i in TECH:
        compile(_src(nb['cells'][i]), f'cell-{i}', 'exec')


def test_l02_02a_02_structure_still_127():
    nb, base = _nb(), _base()
    cells = nb['cells']
    assert len(cells) == 127 and len(base['cells']) == 127
    assert [_cid(c) for c in cells] == [_cid(c) for c in base['cells']]
    assert len([c for c in cells if c['cell_type'] == 'code']) == 23
    assert [i for i, c in enumerate(cells) if c['cell_type'] == 'code' and 'interact(' in _src(c)] == [42, 48]
    assert (cells[97].get('metadata') or {}).get('tags') == ['hide-input']
    assert not any(_cid(c) == 'b15-session-break' for c in cells)
    for i in (42, 48):
        assert _src(cells[i]) == _src(base['cells'][i]) and cells[i].get('outputs') == base['cells'][i].get('outputs')


def test_l02_02a_03_registries_127():
    nb = _nb()
    reg = json.loads((TESTS / 'l0201_registry.json').read_text(encoding='utf-8'))
    assert reg['lesson'] == '02' and len(reg['cells']) == 127
    for i, (c, rec) in enumerate(zip(nb['cells'], reg['cells'])):
        assert rec['id'] == _cid(c) and rec['type'] == c['cell_type'], i
        assert rec['source_sha256'] == _sha(_src(c)), i
        assert rec['metadata_sha256'] == _sha(_canon(c.get('metadata') or {})), i
    sys.path.insert(0, str(TESTS))
    import test_AI_core_untouched as ai
    assert ai.l0201_problems(nb) == []
    pr = json.loads((TESTS / 'p106_registry.json').read_text(encoding='utf-8'))
    l02 = pr['lectures']['02']
    assert l02['after_cells'] == 127 and l02['only_removed'] == 46 and len(l02['changed']) == 54
    assert pr['reading']['total_visible'] == 1752 and pr['reading']['total_slides'] == 502
    assert pr['reading']['lectures']['l02']['visible'] == 127 and pr['reading']['lectures']['l02']['slides'] == 29


def test_l02_02a_04_build_and_headless(built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    assert 'slides 502' in built_site.proc.stdout
    d = json.loads((built_site.out / 'env' / 'data' / 'l02.json').read_text(encoding='utf-8'))
    assert len(d['cells']) == 127 and len(d['slides']) == 29
    pr = json.loads((TESTS / 'p106_registry.json').read_text(encoding='utf-8'))
    assert pr['reading']['lectures']['l02']['slides_sha256'] == _sha(_canon(d['slides']))
    subprocess.run([sys.executable, str(ROOT / 'env' / 'build.py'), '--check', '--root', str(ROOT), '--out', str(built_site.out)], check=True, capture_output=True, text=True, encoding='utf-8')
    from test_ENV26 import _headless, _evaluate, _wait, _static_server
    with _headless() as cdp, _static_server(built_site.out / 'env') as base:
        cdp.call('Page.navigate', {'url': base + '/read.html#l02'})
        assert _wait(cdp, "document.querySelectorAll('.cell').length > 100", 90)
        assert _wait(cdp, "document.querySelectorAll('.box[data-box=\"walkthrough\"]').length === 14", 60)
        got = _evaluate(cdp, r"""(() => ({cells: document.querySelectorAll('.cell').length,
            boxes: document.querySelectorAll('.box[data-box="walkthrough"]').length,
            codeBlocks: document.querySelectorAll('details.code-block').length,
            katex: document.querySelectorAll('.katex-display').length,
            overflow: Array.from(document.querySelectorAll('.katex-display')).map(e => ({id: e.closest('.cell') ? e.closest('.cell').id : '', sw: e.scrollWidth, cw: e.clientWidth, over: e.scrollWidth > e.clientWidth + 1})).filter(x => x.over),
            tables: document.querySelectorAll('.cell table').length,
            interactive: document.querySelectorAll('.cell-interactive').length,
            pan: document.querySelectorAll('.frames-panel').length,
            ranges: document.querySelectorAll('input[type=range]').length}))()""")
    assert got['cells'] == 124 and got['boxes'] == 14 and got['codeBlocks'] == 21 and got['katex'] == 34
    assert got['tables'] == 5 and got['interactive'] == 2 and got['pan'] == 0 and got['ranges'] == 0
    assert [(x['id'], x['sw'], x['cw']) for x in got['overflow']] == [('cell-32', 955, 874), ('cell-46', 994, 906)], got['overflow']

def test_l02_02a_05_boundaries_and_q17_alias():
    sys.path.insert(0, str(TESTS))
    import test_Q17 as q17
    assert set(q17.HEAD_ALIASES) == {(q17.LEC02, q17.TASK)}
    nb = _nb()
    task = next(c for c in nb['cells'] if _cid(c) == q17.TASK)
    assert 'SEED_B12A_02' not in _src(task) and 'SEED_TASK = 1202' in _src(task)
    assert q17._alias_source(task, q17.LEC02, q17.TASK) != task
    assert q17._alias_source(task, q17.LEC02, 'c34') is task
    assert q17._alias_source(task, 'other/path', q17.TASK) is task
    assert q17._q17_cells_differ_on_head() == []
