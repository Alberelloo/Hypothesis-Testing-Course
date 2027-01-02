# -*- coding: utf-8 -*-
"""L02-02c — возврат 23 markdown-ячеек (old 06d750a3; curated [10]/[46]) после b (specs/L02-02c.md v1.1)."""
from __future__ import annotations
import copy, hashlib, json, re, subprocess, sys, tomllib
from pathlib import Path
from exec_helpers import ROOT

TESTS = Path(__file__).resolve().parent
REL = '1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb'
NB = ROOT / REL
BASE_C = 'a2a05c66'
OLD = '06d750a3'
TARGET = {
 'j6qO7TW6mdP_':'f4961e4d0acfa573f4237f3c664319d070c9d68fb38207a1ba04c3e7d9f40885',
 'L1I-ZjVVpJYB':'873525ef599346263fffe183e65f163eee26eec1c2faa92326f83e15ccdb515a',
 'uXne4pn7mQgA':'39f01a790515ce4acafef13a1e3f36903ae4071bfda184549c5444e5433e1abb',
 'uXne4pn7mQgA-2':'cb5d28f84287cfe2d14361fd13cfab3701e5bbe4a5122a56cc4a97938fce5941',
 'uXne4pn7mQgA-3':'7478debbe8fd0f4918f45d23aeb144ba83a5207c3a7ec42a01a141ac7dd68f89',
 'c6':'334dc16db9c966c8dfd52a1992970ae5ea11baf824f1834bad67abf1ff52f6df',
 '5RScBctTpGLQ':'a177ac765d8aa1a8bfc23639845b7b24ee473370e85f0f76df26b15f6ea922ba',
 '7F9zZYycm_wV':'c46519630230f5c509a3c5b44a635d779614116605b5a73da4ebb1a1ffda48e3',
 'OUs12ravYdAN':'b5a88cddcef6892c0f0f4c7aa501780ab00fe3ff1b171b5d2bca5898bd5b7096',
 'noTrRxbrvB5m':'6c143b4fa82c44e31ed4c5f88d710a79a038aca0df8ee37b211b0747cc040567',
 'PPGmHecq2ujp':'24e30f5e4cc8154336ba4aaffe3c60db0a1e622d75968422115322273a42eba0',
 'ZM2mdk8vdkwn':'8f5f31967cecc86aa61c51150984d72093f48d4c612474d5c4bcad4fd23566bf',
 'pirTWcjvYxbI':'468b2337e5efd98e748767e3ef4f4f33b66ff1658271d050e475ae86c6695665',
 '8Q3UXQ3dYxbI':'5d1273f597408fc324829d1c7c567059130e966f345977247a47a0027e5972b4',
 'zwKFHQQhYxbI':'8e9cb2a44f728ee7b96d5efa6c8eaf7f79c69eee08bb02ee7112e4c1aeed6082',
 'eVpXBJeJUTah':'0991e0d9cd3e20723a2dbb51946dcac11fd6b22d0d5dc6ab3ce487639b77c103',
 'ufMjpO1KZzcX':'c180f9ae0fc1e4545bda2f977a79d648e3f15f1be81816d35337f64303b976bc',
 'h9HGaM6VZ9IX':'b7a2ae73d4f012478414f644d734342ca6e4999888397a4f535d7fa121332226',
 'owmHK_duKiwG':'ab6be6ebdb345c452bf92b79bdae8229d1f3cbb0b68f9d7b1b4022baf02300ca',
 '64r9LoXmaoBf':'35e9528362570b1887a9635707a6ca08bf9522b1b87d91551e42845196f21ada',
 'FvaAS43xez2e':'afca4f062ea81147e3d9f97325050568ca041e0b3a13d521d02f67adb1ae9c14',
 'o9S61L8YUv5X':'3d11fbbc92a5f5c94d526a99753b7078a3ceba1621205209c2ab038e5c9d3c06',
 'oCHWuHYIUzqg':'a10f22738e582a6cf28a44f49701be1ea5a74adaaca911b424022d1f58c0b35b',
}
KEPT = ['v3-02-ztest', 'v3-02-ttests', '77q5NTfHezr2', 'v3-02-chi2', 'o4XW0S6Kf58G', '9ts1c0vxgEpu', 'v3-02-mw', 'c77', 'HXdp-KImUzvw', 'v3-02-bootstrap']


def _nb(): return json.loads(NB.read_text(encoding='utf-8'))
def _git_nb(rev): return json.loads(subprocess.check_output(['git', 'show', f'{rev}:{REL}'], cwd=ROOT).decode('utf-8'))
def _src(c):
    s = c.get('source', ''); return ''.join(s) if isinstance(s, list) else s
def _cid(c): return c.get('id') or (c.get('metadata') or {}).get('id')
def _sha(t): return hashlib.sha256(t.encode('utf-8')).hexdigest()
def _canon(o): return json.dumps(o, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
def _atx(t): return [m.group(1) for m in re.finditer(r'^#{1,6} (.+?)\s*$', t, re.M)]


def _cur_map(nb): return {_cid(c): c for c in nb['cells']}


def test_l02_02c_01_exact_23_targets_and_kept_current():
    nb = _nb(); base = _git_nb(BASE_C); old = _git_nb(OLD)
    cur, bmap = _cur_map(nb), _cur_map(base)
    assert len(nb['cells']) == 127
    for ident, h in TARGET.items():
        c = cur[ident]
        assert c['cell_type'] == 'markdown'
        assert (c.get('metadata') or {}) == (bmap[ident].get('metadata') or {})
        assert c.get('outputs', []) == [] and c.get('outputs') == bmap[ident].get('outputs')
        assert _sha(_src(c)) == h, ident
    # 21 old-verbatim сверяем с old по id
    old_by_id = {_cid(c): c for c in old['cells']}
    for ident in TARGET:
        if ident in ('7F9zZYycm_wV', 'PPGmHecq2ujp'):
            continue
        assert _src(cur[ident]) == _src(old_by_id[ident]), ident
    # curated [10]
    s10 = _src(cur['7F9zZYycm_wV'])
    assert s10 == _src(old_by_id['7F9zZYycm_wV']).replace('"среднем эффекте" лечения', '"среднем эффекте" воздействия', 1)
    assert 'воздействия' in s10
    for bad in ('лечения', 'холестерин', 'пациент', 'лекарств', 'болезн'):
        assert bad not in s10, bad
    # curated [46]
    s46 = _src(cur['PPGmHecq2ujp'])
    assert s46 == _src(old_by_id['PPGmHecq2ujp']).replace('ориентир (см. практику П1, позже в курсе). Насколько', 'ориентир. Насколько', 1)
    assert s46.startswith('Для дизайна теста MDE и размер выборок являются такими же важными параметрами, как и ошибки 1 и 2 рода.')
    assert '[тут](https://habr.com/ru/companies/lamoda/articles/707816/)' in s46 and '707816' in s46
    for bad in ('П1', 'позже в курсе', 'занятие', 'практику'):
        assert bad not in s46, bad
    # 10 оставлены текущими (равны принятому b)
    for ident in KEPT:
        assert _src(cur[ident]) == _src(bmap[ident]), ident
    # остальные не менялись относительно b
    restored = set(TARGET)
    for i, (c, b) in enumerate(zip(nb['cells'], base['cells'])):
        if _cid(c) not in restored and _cid(c) != 'l02-delta-method':
            assert _src(c) == _src(b), i
    assert _sha(_src(cur['l02-delta-method'])) == 'ea2d66d39af9bd3e2c1189b9459975ed4cdc973e33f7c27955b3ca960c9fbdf7'
    # характерные old-фразы
    assert 'золотым ключом к успеху' in _src(cur['j6qO7TW6mdP_'])
    assert 'Несмотря на то, что некоторые исследования 2000-х' in _src(cur['5RScBctTpGLQ']) and 'Wildberries' in _src(cur['5RScBctTpGLQ'])
    assert '+10±5М рублей' in _src(cur['noTrRxbrvB5m']) and 'Процесс формализации' in _src(cur['noTrRxbrvB5m'])
    assert 'Критериев огромное множество' in _src(cur['ZM2mdk8vdkwn'])
    assert '50 на 50' in _src(cur['h9HGaM6VZ9IX'])
    assert '**Формулировки χ² критериев**' in _src(cur['FvaAS43xez2e'])
    assert '**Критерий принятия решения**' in _src(cur['o9S61L8YUv5X']) and '**Критерий принятия решения**' in _src(cur['oCHWuHYIUzqg'])


def test_l02_02c_02_structure_equal_base_c():
    nb, base = _nb(), _git_nb(BASE_C)
    assert len(nb['cells']) == len(base['cells']) == 127
    assert [_cid(c) for c in nb['cells']] == [_cid(c) for c in base['cells']]
    assert {k: v for k, v in nb.items() if k != 'cells'} == {k: v for k, v in base.items() if k != 'cells'}
    changed = []
    for i, (c, b) in enumerate(zip(nb['cells'], base['cells'])):
        assert c['cell_type'] == b['cell_type'], i
        bm, cm = dict(b.get('metadata') or {}), dict(c.get('metadata') or {})
        if _cid(c) in {'l02-delta-method','pfZpt4kjjeJj','rfatG62ejbxw','OzbHpIzQUOvs','A-r6XjYfUTiB','JzbqcXGjUnYb','ctYfLI8rUO9H','qyv9t7hDUztC','b14-func-md'}:
            assert cm.get('toc') is False and {k: v for k, v in cm.items() if k != 'toc'} == bm, i
        else:
            assert cm == bm, i
        assert c.get('outputs') == b.get('outputs'), i
        assert c.get('execution_count') == b.get('execution_count'), i
        if _src(c) != _src(b):
            changed.append(i)
    expected = sorted(i for i, c in enumerate(nb['cells']) if _cid(c) in TARGET)
    assert changed == [32]
    assert not any(_cid(c) == 'b15-session-break' for c in nb['cells'])
    assert len([c for c in nb['cells'] if c['cell_type'] == 'code']) == 23
    assert [i for i, c in enumerate(nb['cells']) if c['cell_type'] == 'code' and 'interact(' in _src(c)] == [42, 48]
    assert (nb['cells'][97].get('metadata') or {}).get('tags') == ['hide-input']
    for i in (17, 18, 22, 31, 33, 42, 48, 97):
        assert _src(nb['cells'][i]) == _src(base['cells'][i]), i
    assert _sha(_src(nb['cells'][32])) == 'ea2d66d39af9bd3e2c1189b9459975ed4cdc973e33f7c27955b3ca960c9fbdf7'
    assert _sha(_src(nb['cells'][17])) == 'e1b8f21fbbd566886eec74eff9edc35dd0c06f32943a7bd67ac0af41371a1de3'
    for i in (42, 48):
        assert nb['cells'][i].get('outputs') == base['cells'][i].get('outputs')
        assert any('application/vnd.jupyter.widget-view+json' in (o.get('data') or {}) for o in nb['cells'][i].get('outputs') or [])
    refs = tomllib.loads((ROOT / 'practice-kit/kit/refs.toml').read_text(encoding='utf-8'))['refs']
    for ref in refs.values():
        if ref['lecture'] == '02':
            assert sum(1 for c in nb['cells'] for ln in _atx(_src(c)) if ln == ref['heading']) == 1, ref['heading']


def test_l02_02c_03_registries_and_numcheck():
    nb = _nb()
    reg = json.loads((TESTS / 'l0201_registry.json').read_text(encoding='utf-8'))
    old_reg = json.loads(subprocess.check_output(['git', 'show', f'{BASE_C}:tests/l0201_registry.json'], cwd=ROOT).decode('utf-8'))
    assert reg['lesson'] == '02' and len(reg['cells']) == 127 and reg['ported_outputs'] == {}
    assert reg['notebook_meta_sha256'] == old_reg['notebook_meta_sha256'] == _sha(_canon({k: v for k, v in nb.items() if k != 'cells'}))
    changed_ids = []
    for i, (c, rec, old) in enumerate(zip(nb['cells'], reg['cells'], old_reg['cells'])):
        assert rec['id'] == old['id'] == _cid(c) and rec['type'] == old['type'] == c['cell_type'], i
        assert rec['source_sha256'] == _sha(_src(c)), i
        assert rec['metadata_sha256'] == _sha(_canon(c.get('metadata') or {})), i
        if rec['source_sha256'] != old['source_sha256']:
            changed_ids.append(rec['id'])
    assert changed_ids == ['l02-delta-method']
    for ident, h in TARGET.items():
        assert next(r for r in reg['cells'] if r['id'] == ident)['source_sha256'] == h, ident
    sys.path.insert(0, str(TESTS))
    import test_AI_core_untouched as ai
    import numcheck
    assert ai.l0201_problems(nb) == []
    for idx in sorted(i for i, c in enumerate(nb['cells']) if _cid(c) in TARGET):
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
    old_pr = json.loads(subprocess.check_output(['git', 'show', f'{BASE_C}:tests/p106_registry.json'], cwd=ROOT).decode('utf-8'))
    l02, old_l02 = pr['lectures']['02'], old_pr['lectures']['02']
    expected = [1, 10, 12, 13, 16, 17, 18, 19, 21, 22, 23, 30, 32, 35, 37, 38, 40, 42, 44, 46, 47, 48, 49, 58, 59, 66, 67, 72, 75, 76, 80, 81, 83, 84, 86, 87, 90, 91, 92, 93, 97, 98, 100, 101, 102, 104, 107, 109, 111, 113, 115, 120, 121, 124]
    assert l02['changed'] == expected and len(l02['changed']) == 54
    assert l02['after_cells'] == 127 and l02['only_removed'] == 46 and l02['before_cells'] == 173
    assert l02['slideshow_before'] == 64 and l02['slideshow_after'] == 0 and l02['slideshow_nononly'] == 19
    assert l02['vis_ids'] == old_l02['vis_ids'] and l02['ids_after'] == old_l02['ids_after']
    assert len(l02['cells']) == len(l02['ids_after']) == 127
    for i, rec in enumerate(l02['cells']):
        assert rec['i'] == i and rec['id'] == _cid(nb['cells'][i]) and rec['type'] == nb['cells'][i]['cell_type'], i
        assert rec['before_sha256'] == old_l02['cells'][i]['before_sha256'] == old_pr['lectures']['02']['cells'][i]['before_sha256'], i
        assert rec['sha256'] == _sha(_src(nb['cells'][i])), i
        assert rec['changed'] == (i in expected) == (rec['sha256'] != rec['before_sha256']), i
    for ident in TARGET:
        if ident in ('7F9zZYycm_wV', 'PPGmHecq2ujp'):
            assert next(r for r in l02['cells'] if r['id'] == ident)['changed'] is True
        else:
            r = next(r for r in l02['cells'] if r['id'] == ident)
            assert r['changed'] is False and r['sha256'] == r['before_sha256'] == TARGET[ident], ident
    assert pr['reading']['total_visible'] == 1752 and pr['reading']['total_slides'] == 502
    assert pr['reading']['lectures']['l02']['visible'] == 127 and pr['reading']['lectures']['l02']['slides'] == 29
    assert pr['reading']['all']['l02'] == pr['reading']['lectures']['l02']
    h = hashlib.sha256()
    for c in nb['cells']:
        h.update(_src(c).encode('utf-8') + b'\x00')
    assert pr['reading']['lectures']['l02']['visible_sha256'] == h.hexdigest()
    assert pr['reading']['lectures']['l02']['slides_sha256'] == old_pr['reading']['lectures']['l02']['slides_sha256']
    code = [c for c in nb['cells'] if c['cell_type'] == 'code']
    actual_nc = {}
    for c in nb['cells']:
        if c['cell_type'] != 'markdown':
            continue
        toks = [m.group(0) for m in numcheck.NUM_RE.finditer(_src(c))]
        u = numcheck.unconfirmed(toks, code, ('id', 'pct'))
        if u:
            actual_nc[_cid(c) or '#'] = sorted(set(u))
    expected_nc = dict(old_pr['numcheck_before']['02'])
    expected_nc['OUs12ravYdAN'] = ['90']
    expected_nc['PPGmHecq2ujp'] = ['2.2', '707816']
    assert len(actual_nc) == 13 and 'PsZii5EdGQID' not in actual_nc
    assert actual_nc == pr['numcheck_before']['02'] == expected_nc
    assert ai.P107_CELLS[('02', 'PsZii5EdGQID')] == 'e1b8f21fbbd566886eec74eff9edc35dd0c06f32943a7bd67ac0af41371a1de3'


def test_l02_02c_04_build_and_headless(built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    assert 'slides 502' in built_site.proc.stdout
    d = json.loads((built_site.out / 'env' / 'data' / 'l02.json').read_text(encoding='utf-8'))
    assert len(d['cells']) == 127 and len(d['slides']) == 29
    pr = json.loads((TESTS / 'p106_registry.json').read_text(encoding='utf-8'))
    assert pr['reading']['lectures']['l02']['slides_sha256'] == _sha(_canon(d['slides']))
    chk = subprocess.run([sys.executable, str(ROOT / 'env' / 'build.py'), '--check', '--root', str(ROOT),
                          '--out', str(built_site.out)], capture_output=True, text=True, encoding='utf-8')
    assert chk.returncode == 0 and '24 из 24 ok' in chk.stdout, chk.stdout + chk.stderr
    import importlib.util
    spec = importlib.util.spec_from_file_location('t_env40', TESTS / 'test_ENV40.py')
    env40 = importlib.util.module_from_spec(spec); spec.loader.exec_module(env40)
    toc = env40.toc_entries(d, None)
    assert len(toc) == 25 and all('Конец первой пары' not in e['text'] for e in toc)
    assert any(e['text'] == 'Superiority Tests (тест на превосходство)' for e in toc)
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
            text: document.body.innerText,
            links46: Array.from(document.querySelectorAll('#cell-46 a')).map(a => a.getAttribute('href') || ''),
            t: [2,4,9,10,25,28,46,51,54,62,63,64,73,74,81,82,59,67,76,84,87,92].map(i => cellText('cell-' + i))};
        })()""")
        urls = cdp.urls()
        bad_urls = [u for u in urls if '/api/' in u or u.startswith('ws://') or u.startswith('wss://') or 'server.json' in u]
        assert not [f for f in cdp.http_failures() if not f[1].endswith('/favicon.ico')], cdp.http_failures()
    assert got['cells'] == 124
    assert [b['id'] for b in got['boxes']] == ['cell-19', 'cell-23', 'cell-40', 'cell-44', 'cell-49', 'cell-59', 'cell-67', 'cell-76', 'cell-84', 'cell-87', 'cell-92', 'cell-98', 'cell-102', 'cell-113']
    assert all(b['label'] == 'Что показывает вывод' and b['paras'] == 1 for b in got['boxes'])
    assert got['codeBlocks'] == 21 and got['katex'] == 34
    assert [(x['id'], x['sw'], x['cw']) for x in got['overflow']] == [('cell-32', 955, 874), ('cell-46', 994, 906)], got['overflow']
    assert got['tables'] == 5 and got['pan'] == 0 and got['ranges'] == 0 and got['interactive'] == 2
    assert all(x >= 1 for x in got['widgetViews'])
    t = got['t']
    def at(k): return got['text'] if k == 'all' else t[k]
    assert 'Сегодня мы поговорим о фундаменте любого серьезного продуктового развития и маркетинговых экспериментов' in t[0] and 'золотым ключом к успеху' in t[0]
    assert 'Когда мы проводим тестирование какой-либо гипотезы' in t[1]
    assert 'Несмотря на то, что некоторые исследования 2000-х' in t[2] and 'Wildberries' in t[2]
    assert 'воздействия' in t[3] and 'лечения' not in t[3] and 'холестерин' not in t[3]
    assert 'Сводная Таблица для Сравнения' in t[4] and '• ' not in t[4] and '<br>' not in t[4]
    assert 'Процесс формализации' in t[5] and '+10±5М рублей' in t[5]
    assert 'Для дизайна теста MDE' in t[6] and any('habr.com/ru/companies/lamoda/articles/707816' in u for u in got['links46']), got['links46']
    for bad in ('П1', 'позже в курсе'):
        assert bad not in t[6], bad
    assert 'Критериев огромное множество' in t[7]
    assert '50 на 50' in t[10]
    assert '**' not in t[12] and 'Формулировки χ² критериев' in t[12]
    assert 'Критерий принятия решения' in t[13] and 'Критерий принятия решения' in t[15]
    # kept-current: боксы текущие, не старые короткие bullet-версии
    for idx in (16,17,18,19,20,21):
        assert 'Что показывает вывод' in t[idx], idx
    for bad in ('Конец первой пары', 'Вторая пара начинается', 'Run before', 'Run All Above', 'Futility', 'бесперспективность', 'SEED_B12A_02'):
        assert bad not in got['text'], bad
    assert bad_urls == [], bad_urls


def test_l02_02c_05_boundaries_and_reports():
    out = subprocess.check_output(['git', 'diff', '--name-only', BASE_C, '--', 'env', 'practice-kit', 'figures', 'assets', 'README.md', 'docs', 'practice-kit/kit/refs.toml'], cwd=ROOT).decode().splitlines()
    assert set(out) <= {'env/build.py', 'env/js/read.js'}, out
    names = subprocess.check_output(['git', 'diff', '--name-only', BASE_C], cwd=ROOT).decode('utf-8').splitlines()
    allowed = {REL, 'IMPROVEMENT-BACKLOG.md', 'tests/l0201_registry.json', 'tests/p106_registry.json',
               'tests/test_L02_02a.py', 'tests/test_L02_02b.py', 'tests/test_L02_02c.py', 'tests/test_ENV01.py',
               'reports/coder-L02-02c.md', 'reports/tester-L02-02c.md', 'env/build.py', 'env/js/read.js', 'tests/test_ENV40.py', 'tests/test_P1_05_lecture.py', 'tests/test_P1_07_lecture.py', 'tests/test_AI_core_untouched.py', 'tests/test_P1_04_lecture.py', 'tests/test_L02_02d.py', 'reports/coder-L02-02d.md', 'reports/tester-L02-02d.md'}
    allowed |= {f'tests/test_L02_01{s}.py' for s in 'abcdefgh'}
    extra = [f for f in names if f not in allowed and not f.startswith('specs/L02-02')]
    assert extra == [], extra
    assert (ROOT / 'reports' / 'coder-L02-02c.md').exists()
