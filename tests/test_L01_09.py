# -*- coding: utf-8 -*-
"""L01-09 — точечное удаление двух фраз про истинную разность (specs/L01-09.md v1.0)."""
from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from exec_helpers import ROOT

TESTS = Path(__file__).resolve().parent
NB_PATH = ROOT / '1. Дизайн и анализ экспериментов' / '01. Статистика в Python. Бутстрап' / 'lecture.ipynb'
BASE_REV = '23534a82'
REMOVED_53 = ('Истинные медианы — 40.00 и 36.00', 'знает только симуляция', '−4.00',
              'Истинные медианы')
REMOVED_55 = ('Истинная разность', 'известная из генератора', 'интервал её накрывает', '−4.00')


def _nb():
    return json.loads(NB_PATH.read_text(encoding='utf-8'))


def _src(c):
    s = c.get('source', '')
    return ''.join(s) if isinstance(s, list) else s


def _cid(c):
    return (c.get('metadata') or {}).get('id') or c.get('id')


def _by_id(cells, ident):
    found = [c for c in cells if _cid(c) == ident]
    assert len(found) == 1, (ident, len(found))
    return found[0]


def _base_nb():
    raw = subprocess.check_output(['git', 'show', BASE_REV + ':' + NB_PATH.relative_to(ROOT).as_posix()], cwd=ROOT)
    return json.loads(raw.decode('utf-8'))


def _paras(text):
    return [p.strip() for p in re.split(r'\n\s*\n', text.strip()) if p.strip()]


def _load_env_build():
    spec = importlib.util.spec_from_file_location('env_build', str(ROOT / 'env' / 'build.py'))
    env = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(env)
    return env


# ---------------------------------------------------------------- INV-01

def test_l0109_01_exactly_two_changes_no_shift():
    nb = _nb()
    base = _base_nb()
    cells, bcells = nb['cells'], base['cells']
    assert len(cells) == 72 and len(bcells) == 72
    changed = [i for i, (b, c) in enumerate(zip(bcells, cells)) if _src(b) != _src(c)]
    assert changed == [53, 55], changed
    for i, (b, c) in enumerate(zip(bcells, cells)):
        assert _cid(b) == _cid(c), i
        assert b['cell_type'] == c['cell_type'], i
        assert (b.get('metadata') or {}) == (c.get('metadata') or {}), i
        if i not in (53, 55):
            assert c.get('outputs') == b.get('outputs'), ('outputs changed', i)
        else:
            assert c.get('outputs') in (None, b.get('outputs')), i
    assert _cid(cells[54]) == 'l01-04-ab-calc' and cells[54]['metadata']['lecture']['code'] == 'show'
    assert _cid(cells[55]) == 'l01-04-ab-verdict'
    assert _cid(cells[56]) == 'l01-08-ab-aa' and cells[56]['metadata']['lecture']['code'] == 'show'
    assert _cid(cells[57]) == 'l01-08-aa-result'
    assert _cid(cells[58]) == 'l01-08-ab-power' and cells[58]['metadata']['lecture']['code'] == 'show'
    assert _cid(cells[59]) == 'l01-04-when'
    assert _cid(cells[60]) == 'C6rd9g1HTV8a'
    assert _cid(cells[61]) == 'l01-01-demo'
    assert 'l01-04-ab-aa' not in [_cid(c) for c in cells]
    assert not (ROOT / 'env' / 'frames' / 'l01').exists()
    for rel in ('env/build.py', 'env/js/render.js', 'env/css/app.css', 'env/README.md',
                'docs/decisions/0065-l01-predframes.md', 'docs/decisions/0066-l01-06-no-reading-demo.md'):
        head = subprocess.check_output(['git', 'show', f'{BASE_REV}:{rel}'], cwd=ROOT)
        assert (ROOT / rel).read_bytes() == head, rel

    s53 = _src(_by_id(cells, 'l01-04-ab-text'))
    gen = s53.split('Генератор:')[1].split('**Как считаем:**')[0].strip()
    bullets = [ln for ln in gen.split('\n') if ln.startswith('- ')]
    assert bullets == [
        '- Группы по 20 000 пользователей в каждой;',
        '- Логнормальная генерация с истинными медианами 40 мин (контроль) и 36 мин (тест), $\\sigma = 0.8$;',
    ], bullets
    assert s53.split('\n\n')[1].strip().endswith('проверим, накрывает ли интервал истину.')
    assert '**Как считаем:**' in s53
    assert [ln for ln in s53.split('\n') if ln.startswith('- **')] == [
        '- **Эффект и доверительный интервал**', '- **p-value**']

    s55 = _src(_by_id(cells, 'l01-04-ab-verdict'))
    p55 = _paras(s55)
    assert p55[0].startswith('**Что показывает вывод.** ') and p55[0].endswith('равно 0.0002.')
    assert p55[1] == '**Проверка валидности критерия.**'
    assert '- **Ошибка I рода (A/A):**' in p55[2] and '- **Мощность (A/B с эффектом):**' in p55[2]
    assert p55[3].startswith('Для каждого сценария повторим эксперимент $R$ раз')


# ---------------------------------------------------------------- INV-02

def test_l0109_02_removed_and_preserved_phrases():
    cells = _nb()['cells']
    all_text = '\n'.join(_src(c) for c in cells)
    for bad in ('Истинная разность, известная из генератора', 'интервал её накрывает'):
        assert bad not in all_text, bad
    s53 = _src(_by_id(cells, 'l01-04-ab-text'))
    s55 = _src(_by_id(cells, 'l01-04-ab-verdict'))
    for bad in REMOVED_53:
        assert bad not in s53, bad
    for bad in REMOVED_55:
        assert bad not in s55, bad
    for w in ('проверим, накрывает ли интервал истину.', '40 мин', '36 мин', '\\sigma = 0.8',
              'Группы по 20 000 пользователей в каждой;'):
        assert w in s53, w
    # сохранность упоминаний в других местах
    s59 = _src(_by_id(cells, 'l01-04-when'))
    for w in ('40.00', '36.00', '−4.00'):
        assert w in s59, w
    code54 = _by_id(cells, 'l01-04-ab-calc')
    out54 = ''.join(''.join(o.get('text', [])) for o in code54.get('outputs') or []
                    if o.get('output_type') == 'stream' and o.get('name') == 'stdout')
    for w in ('Истинная разность -4.00 мин; 95% ДИ накрывает истину: да', '40.00', '36.00'):
        assert w in out54, w
    assert 'def bootstrap_effect' in _src(code54)
    s57 = _src(_by_id(cells, 'l01-08-aa-result'))
    s58 = _src(_by_id(cells, 'l01-08-ab-power'))
    assert 'R=1000' in s57 and 'R_pow = 1000' in s58 and 'n_pow = 2000' in s58


# ---------------------------------------------------------------- INV-03

def test_l0109_03_registries_and_env01():
    nb = _nb()
    cells = nb['cells']
    REG = json.loads((TESTS / 'p106_registry.json').read_text(encoding='utf-8'))
    l01 = REG['lectures']['01']
    assert l01['after_cells'] == 72 and l01['only_removed'] == 23
    assert sum(r['after_cells'] for r in REG['lectures'].values()) == 1273
    assert sum(r['only_removed'] for r in REG['lectures'].values()) == 353
    assert 53 in l01['changed'] and 55 in l01['changed']
    import hashlib
    for i in (53, 55):
        assert l01['cells'][i]['sha256'] == hashlib.sha256(_src(cells[i]).encode('utf-8')).hexdigest(), i
    assert REG['reading']['lectures']['l01']['visible'] == 72
    assert REG['reading']['all']['l01']['visible'] == 72
    assert REG['reading']['total_visible'] == 1744 and REG['reading']['total_slides'] == 501
    assert REG['reading']['lectures']['l01']['slides'] == 21
    lreg = json.loads((TESTS / 'l0104_registry.json').read_text(encoding='utf-8'))
    assert len(lreg['cells']) == 72
    for i in (53, 55):
        assert lreg['cells'][i]['source_sha256'] == hashlib.sha256(_src(cells[i]).encode('utf-8')).hexdigest(), i
    assert lreg['ported_outputs']['rWVQEMQKDMKY']['i'] == 29
    assert lreg['ported_outputs']['rWVQEMQKDMKY']['base_i'] == 31
    p106 = (TESTS / 'test_P1_06.py').read_text(encoding='utf-8')
    assert '== 1273' in p106 and '== 353' in p106
    env01 = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    assert '^specs/L01-09.*\\.md$' in env01 and '^tests/test_L01_09.*\\.py$' in env01
    sys.path.insert(0, str(TESTS))
    import test_AI_core_untouched as ai
    assert '01' in ai.CORE_KEYS and ai.l0104_problems(nb) == []
    mut = json.loads(json.dumps(nb))
    mut['cells'][5]['source'] = ''.join(mut['cells'][5]['source']) + '!'
    assert ai.l0104_problems(mut) != []


# ---------------------------------------------------------------- INV-04

def test_l0109_04_built_json_and_headless(built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    d = json.loads((built_site.out / 'env' / 'data' / 'l01.json').read_text(encoding='utf-8'))
    assert len(d['cells']) == 72 and len(d['slides']) == 21
    assert not any('frames' in c for c in d['cells'])
    demo = next(c for c in d['cells'] if c['id'] == 'l01-04-demo')
    assert any('application/vnd.jupyter.widget-view+json' in (o.get('data') or {}) for o in demo['outputs'])
    s53 = next(c['source'] for c in d['cells'] if c['id'] == 'l01-04-ab-text')
    s55 = next(c['source'] for c in d['cells'] if c['id'] == 'l01-04-ab-verdict')
    for bad in REMOVED_53:
        assert bad not in s53, bad
    for bad in REMOVED_55:
        assert bad not in s55, bad

    from test_ENV26 import _headless, _evaluate, _wait, _static_server
    with _headless() as cdp, _static_server(built_site.out / 'env') as base:
        cdp.call('Page.navigate', {'url': base + '/read.html#l01'})
        assert _wait(cdp, "document.querySelectorAll('.cell').length > 10", 90)
        assert _wait(cdp, "document.querySelectorAll('.box[data-box=\"walkthrough\"]').length === 10 "
                          "&& document.querySelectorAll('#cell-59 table tr').length === 9", 60)
        got = _evaluate(cdp, r"""(() => {
          const c53 = document.getElementById('cell-53');
          const c55 = document.getElementById('cell-55');
          const gen = Array.from(c53.querySelectorAll('ul')).find(u => u.textContent.includes('Группы по 20 000'));
          const top = Array.from(c53.querySelectorAll('ul')).find(u => u.textContent.includes('Эффект и доверительный интервал'));
          const c16 = document.getElementById('cell-16');
          const box16 = c16.querySelector('.box[data-box="walkthrough"]');
          const table = document.querySelector('#cell-59 table');
          const code = [54, 56, 58].map(i => {
            const cell = document.getElementById('cell-' + i);
            const det = cell && cell.querySelector('details.code-block');
            if (det) det.open = true;
            return {i, has: !!det, summary: det && det.querySelector('summary') ? det.querySelector('summary').innerText.trim() : null,
                    text: cell ? cell.innerText : ''};
          });
          return {
            boxes: document.querySelectorAll('.box[data-box="walkthrough"]').length,
            box16p: box16 ? box16.querySelectorAll('p:not(.box-label)').length : -1,
            genLi: gen ? gen.querySelectorAll(':scope > li').length : -1,
            topLi: top ? top.querySelectorAll(':scope > li').length : -1,
            topOls: top ? Array.from(top.querySelectorAll(':scope > li')).map(li => li.querySelectorAll('ol > li').length) : [],
            topNested: top ? Array.from(top.querySelectorAll(':scope > li')).map(li => li.querySelectorAll('li ul > li').length) : [],
            ul55: Array.from(c55.querySelectorAll('ul')).map(u => u.querySelectorAll(':scope > li').length),
            ps55: Array.from(c55.querySelectorAll('p')).map(p => p.innerText.trim()),
            tableRows: table ? table.querySelectorAll('tr').length : -1,
            tds: table ? table.querySelectorAll('td').length : -1,
            bullets: table ? Array.from(table.querySelectorAll('td')).filter(td => td.innerText.trim().startsWith('• ')).length : -1,
            katex: document.querySelectorAll('.katex-display').length,
            overflow: Array.from(document.querySelectorAll('.katex-display')).filter(e => e.scrollWidth > e.clientWidth + 1).length,
            code, text53: c53.innerText, text55: c55.innerText, body: document.body.innerText,
            pan: document.querySelectorAll('.frames-panel').length, ranges: document.querySelectorAll('input[type=range]').length,
          };
        })()""")
        assert got['boxes'] == 10 and got['box16p'] == 3
        assert got['genLi'] == 2
        assert got['topLi'] == 2 and got['topOls'] == [3, 4] and all(x >= 2 for x in got['topNested'])
        assert got['ul55'] == [2]
        box_body = [p for p in got['ps55'] if p.startswith('В этом A/B-тесте')]
        assert len(box_body) == 1 and box_body[0].endswith('равно 0.0002.'), got['ps55']
        assert 'Проверка валидности критерия.' in got['ps55']
        assert got['tableRows'] == 9 and got['tds'] == 24 and got['bullets'] == 16
        assert got['katex'] == 13 and got['overflow'] == 0
        assert all(c['has'] and c['summary'] and c['summary'].startswith('Код · ') for c in got['code'])
        code_text = {c['i']: c['text'] for c in got['code']}
        assert 'def bootstrap_effect' in code_text[54]
        assert 'default_rng(42)' in code_text[56] and 'R = 1000' in code_text[56]
        assert 'default_rng(43)' in code_text[58] and 'R_pow = 1000' in code_text[58]
        for bad in ('Истинная разность, известная из генератора', 'интервал её накрывает',
                    'Истинные медианы — 40.00 и 36.00', 'знает только симуляция'):
            assert bad not in got['body'], bad
        assert got['pan'] == 0 and got['ranges'] == 0
        urls = cdp.urls()
        assert not [u for u in urls if '/api/' in u or u.startswith('ws://') or u.startswith('wss://')
                    or 'server.json' in u], urls
        assert not [f for f in cdp.http_failures() if not f[1].endswith('/favicon.ico')], cdp.http_failures()
        cdp.call('Page.navigate', {'url': 'about:blank'})
        assert _wait(cdp, "location.href === 'about:blank'", 30)
        cdp.call('Page.navigate', {'url': base + '/read.html#l06'})
        assert _wait(cdp, "location.hash === '#l06' && document.querySelectorAll('.cell').length > 10", 90)
        assert _evaluate(cdp, "document.querySelectorAll('.frames-panel').length") == 0


def _stdout_clean(cell, env):
    outs, _ = env._clean_streams(cell.get('outputs') or [])
    parts = []
    for o in outs:
        if o.get('output_type') == 'stream' and o.get('name', 'stdout') == 'stdout':
            t = o.get('text', '')
            parts.append(''.join(t) if isinstance(t, list) else t)
    return ''.join(parts)


@pytest.mark.slow
def test_l0109_04_fresh_equals_saved(l01_executed):
    env = _load_env_build()
    nb = _nb()
    done = l01_executed
    assert len(done['cells']) == 72
    assert not [i for i, c in enumerate(done['cells']) for o in c.get('outputs') or []
                if o.get('output_type') == 'error']
    for i, (fresh, saved) in enumerate(zip(done['cells'], nb['cells'])):
        if saved['cell_type'] == 'code':
            assert _stdout_clean(fresh, env) == _stdout_clean(saved, env), i
    fresh_by = {_cid(c): c for c in done['cells']}
    def npng(cell):
        return sum(1 for o in cell.get('outputs') or [] if 'image/png' in (o.get('data') or {}))
    assert npng(fresh_by['rWVQEMQKDMKY']) == 2
    assert npng(fresh_by['l01-04-ab-calc']) == 1
    assert any('application/vnd.jupyter.widget-view+json' in (o.get('data') or {})
               for o in fresh_by['l01-04-demo'].get('outputs') or [])
