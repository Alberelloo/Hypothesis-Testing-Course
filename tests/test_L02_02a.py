# -*- coding: utf-8 -*-
"""L02-02a — удаление технических записей курса/спек из 8 code-ячеек лекции 02 (specs/L02-02a.md v1.1)."""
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
BASE = 'b9eccc08'
TECH = [1, 35, 66, 76, 84, 92, 112, 125]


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


def _atx(text):
    return [m.group(1) for m in re.finditer(r'^#{1,6} (.+?)\s*$', text, re.M)]


def _lines(i, src_nb):
    return _src(src_nb['cells'][i]).split('\n')


def _expected_tech_sources():
    base = _base_nb()
    out = {}
    l = _lines(1, base)
    l[0] = 'SEED = 2026'
    out[1] = l
    l = _lines(35, base)
    assert l[75].startswith('    # ENV-43:')
    del l[75]
    out[35] = l
    l = _lines(66, base)
    assert l[111].startswith('    print(subtitle)  # ENV-43:')
    l[111] = '    print(subtitle)'
    out[66] = l
    l = _lines(76, base)
    assert l[102].startswith('    # VIS-24:')
    assert l[103].startswith('    # легенды создаются')
    del l[102:104]
    out[76] = l
    l = _lines(84, base)
    assert l[104].startswith('    print(subtitle)  # ENV-43:')
    l[104] = '    print(subtitle)'
    out[84] = l
    l = _lines(92, base)
    assert l[141].startswith('    print(subtitle)  # ENV-43:')
    assert l[143].startswith('    # VIS-22:')
    l[141] = '    print(subtitle)'
    del l[143]
    out[92] = l
    l = _lines(112, base)
    assert l[13].startswith('# ENV-43:')
    del l[13]
    out[112] = l
    l = _lines(125, base)
    assert l[23] == 'SEED_B12A_02 = 1202' and l[24] == 'rng = np.random.default_rng(SEED_B12A_02)'
    l[23] = 'SEED_TASK = 1202'
    l[24] = 'rng = np.random.default_rng(SEED_TASK)'
    out[125] = l
    return {i: '\n'.join(v) for i, v in out.items()}


# ---------------------------------------------------------------- INV-01

def test_l02_02a_01_exact_sources_of_tech_cells():
    nb, base = _nb(), _base_nb()
    expected = _expected_tech_sources()
    for i in TECH:
        c = nb['cells'][i]
        assert c['cell_type'] == 'code', i
        assert _src(c) == expected[i], i
        assert _src(c) != _src(base['cells'][i]), i
        assert c.get('outputs') == base['cells'][i].get('outputs'), i
        assert c.get('execution_count') == base['cells'][i].get('execution_count'), i
        assert (c.get('metadata') or {}) == (base['cells'][i].get('metadata') or {}), i
        for bad in ('ADR', 'ENV-43', 'VIS-24', 'VIS-22', 'SEED_B12A_02', '@title'):
            assert bad not in _src(c), (i, bad)
    assert _src(nb['cells'][1]).split('\n')[0] == 'SEED = 2026'
    s125 = _src(nb['cells'][125])
    assert 'SEED_TASK = 1202' in s125 and 'np.random.default_rng(SEED_TASK)' in s125
    assert 'SEED_B12A_02' not in s125
    # оставшиеся смысловые комментарии сохранены
    assert 'при верной H0 доля отвержений = α' in _src(nb['cells'][35])
    assert '# z-статистика A/A-теста' in _src(nb['cells'][112])
    # syntax проверяем без исполнения/сети
    for i in TECH:
        compile(_src(nb['cells'][i]), f'cell-{i}', 'exec')


# ---------------------------------------------------------------- INV-02

def test_l02_02a_02_structure_unchanged():
    nb, base = _nb(), _base_nb()
    cells, bcells = nb['cells'], base['cells']
    assert len(cells) == len(bcells) == 128
    assert {k: v for k, v in nb.items() if k != 'cells'} == {k: v for k, v in base.items() if k != 'cells'}
    changed = [i for i, (a, b) in enumerate(zip(bcells, cells)) if _src(a) != _src(b)]
    assert changed == TECH, changed
    for i, (a, b) in enumerate(zip(bcells, cells)):
        assert _cid(a) == _cid(b), i
        assert a['cell_type'] == b['cell_type'], i
        assert (a.get('metadata') or {}) == (b.get('metadata') or {}), i
        assert a.get('outputs') == b.get('outputs'), ('outputs changed', i)
        assert a.get('execution_count') == b.get('execution_count'), ('execution_count changed', i)
    assert len([c for c in cells if c['cell_type'] == 'code']) == 23
    assert [i for i, c in enumerate(cells) if c['cell_type'] == 'code' and 'interact(' in _src(c)] == [42, 48]
    for i in (17, 31, 32, 18, 22, 42, 48, 98, 33, 34, 36, 41, 43, 68, 47, 49, 94, 95, 96, 97, 99):
        assert _src(cells[i]) == _src(bcells[i]), i
    for i in (42, 48):
        assert any('application/vnd.jupyter.widget-view+json' in (o.get('data') or {}) for o in cells[i].get('outputs') or []), i
    md98 = cells[98].get('metadata') or {}
    assert md98.get('tags') == ['hide-input'] and md98 == (bcells[98].get('metadata') or {})
    refs = tomllib.loads((ROOT / 'practice-kit/kit/refs.toml').read_text(encoding='utf-8'))['refs']
    texts = [_src(c) for c in cells]
    for ref in refs.values():
        if ref['lecture'] == '02':
            assert sum(1 for t in texts for ln in _atx(t) if ln == ref['heading']) == 1, ref['heading']
    assert any(ln == 'Матрица ошибок (Confusion matrix), ошибки 1 и 2 рода' for ln in _atx(_src(cells[33])))
    # балансы/визуальные инварианты
    assert len([c for c in cells if c['cell_type'] == 'markdown']) == 105
    assert not (ROOT / 'env' / 'frames' / 'l02').exists()


# ---------------------------------------------------------------- INV-03

def test_l02_02a_03_registries_and_numcheck():
    nb = _nb()
    base = _base_nb()
    reg = json.loads((TESTS / 'l0201_registry.json').read_text(encoding='utf-8'))
    old_reg = json.loads(subprocess.check_output(['git', 'show', f'{BASE}:tests/l0201_registry.json'], cwd=ROOT).decode('utf-8'))
    assert reg['lesson'] == '02' and len(reg['cells']) == 128 and reg['ported_outputs'] == {}
    assert reg['notebook_meta_sha256'] == old_reg['notebook_meta_sha256'] == _sha(_canon({k: v for k, v in nb.items() if k != 'cells'}))
    for i, (c, rec, old) in enumerate(zip(nb['cells'], reg['cells'], old_reg['cells'])):
        assert rec['id'] == old['id'] == _cid(c), i
        assert rec['type'] == old['type'] == c['cell_type'], i
        assert rec['metadata_sha256'] == old['metadata_sha256'] == _sha(_canon(c.get('metadata') or {})), i
        assert rec['source_sha256'] == _sha(_src(c)), i
        assert (rec['source_sha256'] != old['source_sha256']) == (i in TECH), i

    sys.path.insert(0, str(TESTS))
    import test_AI_core_untouched as ai
    import numcheck
    assert ai.l0201_problems(nb) == []
    for idx in TECH + [17, 31, 32]:
        mut = copy.deepcopy(nb)
        c = mut['cells'][idx]
        c['source'].append('\n# x\n' if c['cell_type'] == 'code' else 'x')
        assert ai.l0201_problems(mut), ('source mutation not detected', idx)
    mut = copy.deepcopy(nb)
    mut['cells'][1].setdefault('metadata', {})['x'] = 1
    assert ai.l0201_problems(mut)
    mut = copy.deepcopy(nb)
    mut['metadata']['x'] = 1
    assert ai.l0201_problems(mut)
    mut = copy.deepcopy(nb)
    mut['cells'].pop()
    assert ai.l0201_problems(mut)

    # фактический numcheck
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
    base06 = json.loads(subprocess.check_output(['git', 'show', '06d750a3:tests/p106_registry.json'], cwd=ROOT).decode('utf-8'))
    l02, old_l02, base_l02 = pr['lectures']['02'], old_pr['lectures']['02'], base06['lectures']['02']
    assert l02['changed'] == sorted(set(old_l02['changed']) | set(TECH))
    assert len(l02['changed']) == 75
    assert l02['after_cells'] == 128 and l02['only_removed'] == 45 and l02['before_cells'] == 173
    for i in range(128):
        assert l02['cells'][i]['sha256'] == _sha(_src(nb['cells'][i])), i
    for i in TECH:
        assert l02['cells'][i]['changed'] is True, i
        assert l02['cells'][i]['before_sha256'] == base_l02['cells'][i]['before_sha256'] == old_l02['cells'][i]['before_sha256'], i
        assert l02['cells'][i]['id'] == base_l02['cells'][i]['id'] == _cid(nb['cells'][i]), i
        assert l02['cells'][i]['type'] == base_l02['cells'][i]['type'] == 'code', i
    for i in range(128):
        if i not in TECH:
            assert l02['cells'][i]['changed'] == old_l02['cells'][i]['changed'], i
    assert pr['reading']['total_visible'] == old_pr['reading']['total_visible'] == 1753
    assert pr['reading']['total_slides'] == old_pr['reading']['total_slides'] == 503
    assert pr['reading']['lectures']['l02']['visible'] == 128 and pr['reading']['lectures']['l02']['slides'] == 30
    h = hashlib.sha256()
    for c in nb['cells']:
        h.update(_src(c).encode('utf-8') + b'\x00')
    vis = h.hexdigest()
    assert pr['reading']['lectures']['l02']['visible_sha256'] == vis
    assert pr['reading']['all']['l02']['visible_sha256'] == vis
    assert vis != old_pr['reading']['lectures']['l02']['visible_sha256']
    assert pr['reading']['all']['l02']['slides_sha256'] == pr['reading']['lectures']['l02']['slides_sha256'] == old_pr['reading']['lectures']['l02']['slides_sha256']
    assert actual == pr['numcheck_before']['02'] == old_pr['numcheck_before']['02']
    assert len(actual) == 12


# ---------------------------------------------------------------- INV-04

def test_l02_02a_04_build_and_headless(built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    assert 'slides 503' in built_site.proc.stdout
    d = json.loads((built_site.out / 'env' / 'data' / 'l02.json').read_text(encoding='utf-8'))
    assert len(d['cells']) == 128 and len(d['slides']) == 30
    assert not any('frames' in c for c in d['cells'])
    pr = json.loads((TESTS / 'p106_registry.json').read_text(encoding='utf-8'))
    slides_sha = _sha(_canon(d['slides']))
    assert pr['reading']['lectures']['l02']['slides_sha256'] == slides_sha
    assert pr['reading']['all']['l02']['slides_sha256'] == slides_sha
    chk = subprocess.run([sys.executable, str(ROOT / 'env' / 'build.py'), '--check', '--root', str(ROOT),
                          '--out', str(built_site.out)], capture_output=True, text=True, encoding='utf-8')
    assert chk.returncode == 0, chk.stdout + chk.stderr
    assert '24 из 24 ok' in chk.stdout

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
          return {boxes, codeBlocks: document.querySelectorAll('details.code-block').length,
            katex: document.querySelectorAll('.katex-display').length,
            overflow: Array.from(document.querySelectorAll('.katex-display')).map(e => ({id: e.closest('.cell') ? e.closest('.cell').id : '', over: e.scrollWidth > e.clientWidth + 1})).filter(x => x.over),
            tables: document.querySelectorAll('.cell table').length,
            pan: document.querySelectorAll('.frames-panel').length,
            ranges: document.querySelectorAll('input[type=range]').length,
            interactive: document.querySelectorAll('.cell-interactive').length,
            widgetViews: [42, 48].map(i => document.querySelectorAll('#cell-' + i + ' .widget-view').length),
            img112: document.querySelectorAll('#cell-112 img').length,
            img108: document.querySelectorAll('#cell-108 img').length,
            img111: document.querySelectorAll('#cell-111 img').length,
            text: document.body.innerText,
            techText: [1, 35, 66, 76, 84, 92, 112, 125].map(i => cellText('cell-' + i)).join('\n')};
        })()""")
        urls = cdp.urls()
        bad_urls = [u for u in urls if '/api/' in u or u.startswith('ws://') or u.startswith('wss://') or 'server.json' in u]
        assert not [f for f in cdp.http_failures() if not f[1].endswith('/favicon.ico')], cdp.http_failures()
    assert got['boxes'] and [b['id'] for b in got['boxes']] == ['cell-19', 'cell-23', 'cell-40', 'cell-44', 'cell-49', 'cell-59', 'cell-67', 'cell-77', 'cell-85', 'cell-88', 'cell-93', 'cell-99', 'cell-103', 'cell-114']
    assert all(b['label'] == 'Что показывает вывод' and b['paras'] == 1 for b in got['boxes'])
    assert got['codeBlocks'] == 21 and got['katex'] == 35
    assert {x['id'] for x in got['overflow']} == {'cell-32'}, got['overflow']
    assert got['tables'] == 5 and got['pan'] == 0 and got['ranges'] == 0 and got['interactive'] == 2
    assert all(x >= 1 for x in got['widgetViews']), got['widgetViews']
    assert got['img112'] >= 1 and got['img108'] >= 1 and got['img111'] >= 1
    for bad in ('ADR 0036', 'ADR 0041', 'ENV-43', 'VIS-24', 'VIS-22', 'SEED_B12A_02'):
        assert bad not in got['techText'], bad
    assert 'SEED_TASK' in got['text'] and 'SEED_TASK' not in ''  # токен присутствует в раскрытом коде [125]
    assert bad_urls == [], bad_urls


# ---------------------------------------------------------------- INV-05

def test_l02_02a_05_boundaries_and_q17_alias():
    out = subprocess.check_output(['git', 'diff', '--name-only', BASE, '--', 'env', 'practice-kit', 'figures',
                                   'assets', 'tests/test_P1_05_lecture.py', 'tests/test_P1_07_lecture.py',
                                   'tests/test_AI_core_untouched.py', 'README.md', 'docs'], cwd=ROOT).decode().splitlines()
    assert out == [], out
    # все изменённые в слое файлы — только разрешённые
    changed = subprocess.check_output(['git', 'diff', '--name-only', BASE], cwd=ROOT).decode('utf-8').splitlines()
    untracked = subprocess.check_output(['git', 'ls-files', '--others', '--exclude-standard'], cwd=ROOT).decode('utf-8').splitlines()
    allowed = {REL, 'tests/l0201_registry.json', 'tests/p106_registry.json', 'tests/test_Q17.py', 'tests/test_ENV01.py',
               'tests/test_L02_02a.py', 'reports/coder-L02-02a.md', 'reports/tester-L02-02a.md'}
    allowed |= {f'tests/test_L02_01{s}.py' for s in 'abcdefgh'}
    extra = [f for f in changed + untracked if f not in allowed and not f.startswith('specs/L02-02') and not f.startswith('reports/orchestrator-') and f != 'IMPROVEMENT-BACKLOG.md']
    assert extra == [], extra

    sys.path.insert(0, str(TESTS))
    import test_Q17 as q17
    assert set(q17.HEAD_ALIASES) == {(q17.LEC02, q17.TASK)}
    assert q17.HEAD_ALIASES[(q17.LEC02, q17.TASK)] == (('SEED_B12A_02', 'SEED_TASK'),)
    nb = _nb()
    task = next(c for c in nb['cells'] if _cid(c) == q17.TASK)
    assert 'SEED_B12A_02' not in _src(task) and 'SEED_TASK = 1202' in _src(task)
    # alias срабатывает только для TASK; прочие ячейки возвращаются без изменений
    assert q17._alias_source(task, q17.LEC02, q17.TASK) != task
    assert q17._alias_source(task, q17.LEC02, 'c34') is task
    assert q17._alias_source(task, 'other/path', q17.TASK) is task
    assert q17._q17_cells_differ_on_head() == []
