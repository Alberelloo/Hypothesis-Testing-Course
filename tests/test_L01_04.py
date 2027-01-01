# -*- coding: utf-8 -*-
"""L01-04 + L01-06: актуализированные проверки после удаления v3-01-tboot и l01-кадров.

Существующие требования L01-04 сохранены там, где их не изменила L01-06; новые требования
(формат verdict-боксов, новые тексты, таблица, power, механизм кадров) — в tests/test_L01_06.py.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from exec_helpers import ROOT, execute_notebook
import numcheck

TESTS = Path(__file__).resolve().parent
NB_PATH = ROOT / '1. Дизайн и анализ экспериментов' / '01. Статистика в Python. Бутстрап' / 'lecture.ipynb'
BASE_NB_REV = '7761de99'

# id из 7761de99 без удалённой в L01-06 ячейки v3-01-tboot.
OLD_IDS = [
    '0dofwq8UmFaN', '1sHUYctqGG6B', '5Zc-DEqr0dMS', '9xN7wWKL8LO5', 'C6rd9g1HTV8a', 'JTHQL7SAxONi',
    'Lo5Kh9_9Gbhb', 'M39Ha70c7zkY', 'NGPHA_yo05aD', 'OlknELZ7HkzC', 'TP8g1455mBgE', 'TeBAkf6xxXpY',
    'd2IvLSrQkmOM', 'dL1uS1m6lRPu', 'ds0xVrHNmdZI', 'gbDI_C77vCrr', 'iu3BvJosDBxp', 'jxH5cMfF7wrh',
    'l01-01-block', 'l01-01-block-code', 'l01-01-block-text', 'l01-01-block-verdict', 'l01-01-cluster',
    'l01-01-cluster-code', 'l01-01-cluster-text', 'l01-01-cluster-verdict', 'l01-01-demo', 'l01-01-demo-data',
    'l01-01-demo-goals', 'l01-01-demo-load', 'l01-01-demo-q1', 'l01-01-demo-q2', 'l01-01-demo-q3',
    'l01-01-demo-q4', 'l01-01-demo-q5', 'l01-01-demo-story', 'l01-01-imports', 'l01-01-why',
    'l01-08-ab-aa', 'l01-08-aa-result', 'l01-08-ab-power', 'l01-04-ab-calc', 'l01-04-ab-text', 'l01-04-ab-verdict', 'l01-04-demo',
    'l01-04-naive-limits', 'l01-04-plots-intro', 'l01-04-when', 'l01-04-wild-coverage',
    'l01-04-wild-coverage-verdict', 'l01-04-wild-verdict', 'l01-sources', 'lExc3hfhfP7J', 'rWVQEMQKDMKY',
    'sMhHp7OSHyG4', 'uPv5zbq-DLwI', 'v3-01-double', 'v3-01-poisson', 'v3-01-regboot', 'v5-01-se-loglog',
    'vDePzPnL7zdS', 'weAzxvhS7ymZ', 'x8GkdlvqKZbI', 'xj6SoUaCNjh7', 'z5V72edZ78ei',
]


def _load_env_build():
    spec = importlib.util.spec_from_file_location('env_build', str(ROOT / 'env' / 'build.py'))
    env = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(env)
    return env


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


def _outputs_text(cell, name='stdout'):
    parts = []
    for o in cell.get('outputs') or []:
        if o.get('output_type') == 'stream' and o.get('name', 'stdout') == name:
            t = o.get('text', '')
            parts.append(''.join(t) if isinstance(t, list) else t)
    return ''.join(parts)


def _pngs(cell):
    return [d['image/png'] for o in cell.get('outputs') or [] for d in [o.get('data') or {}] if 'image/png' in d]


def _decimal_tokens(text):
    return re.findall(r'[-+−]?\d+\.\d+', text)


# ---------------------------------------------------------------- INV-01 (структура)

def test_l0104_01_structure_and_anchors():
    nb = _nb()
    cells = nb['cells']
    assert len(cells) == 72
    assert _cid(cells[13]) == 'l01-04-demo'
    demo_src = _src(cells[13])
    assert 'interact(bootstrap_demo' in demo_src
    assert 'IntSlider(value=30, min=10, max=1000, step=10' in demo_src
    assert 'IntSlider(value=200, min=20, max=5000, step=20' in demo_src
    assert _cid(cells[27]) == 'iu3BvJosDBxp' and '### Бутстреп в бутстрепе' in _src(cells[27])
    assert _cid(cells[43]) == 'M39Ha70c7zkY'
    assert _cid(cells[44]) == 'v3-01-poisson'
    assert _cid(cells[45]) == 'l01-01-cluster'
    assert _cid(cells[48]) == 'l01-01-cluster-verdict'
    assert _cid(cells[52]) == 'l01-01-block-verdict'
    assert _src(cells[53]).lstrip().startswith('### Бутстреп в A/B-тесте')
    assert _cid(cells[55]) == 'l01-04-ab-verdict'
    assert _cid(cells[56]) == 'l01-08-ab-aa'
    assert _cid(cells[57]) == 'l01-08-aa-result'
    assert _cid(cells[58]) == 'l01-08-ab-power'
    assert _cid(cells[59]) == 'l01-04-when'
    assert _cid(cells[61]) == 'l01-01-demo'
    assert 'v3-01-tboot' not in [_cid(c) for c in cells]
    ids = [_cid(c) for c in cells]
    assert set(i for i in ids if i) == set(OLD_IDS)
    for ident in ('l01-04-ab-calc', 'l01-08-ab-aa', 'l01-08-ab-power'):
        assert _by_id(cells, ident)['metadata']['lecture']['code'] == 'show'
    all_text = '\n'.join(_src(c) for c in cells)
    assert 'Как читать графики' not in all_text
    assert 'Проверим первый пункт' not in all_text


# ---------------------------------------------------------------- INV-02/04 (сохраняющиеся проверки L01-04)

def test_l0104_02_imports_and_ab_case_numbers():
    nb = _nb()
    cells = nb['cells']
    s = _src(_by_id(cells, 'l01-01-imports'))
    assert 'SEED = 2026' in s and '# сид занятия' in s
    assert 'ADR' not in s and 'константа курса' not in s
    all_text = '\n'.join(_src(c) for c in cells)
    for bad in ('ADR', 'константа курса', 'см. практику П1', 'позже в курсе', 'см. П1', 'платящ',
                'generate_revenue', 'true_median_diff', 'true_mean_diff'):
        assert bad not in all_text, bad

    ab_calc = _by_id(cells, 'l01-04-ab-calc')
    ab_aa = _by_id(cells, 'l01-08-ab-aa')
    cs = _src(ab_calc)
    for w in ('20000', '40.0', '36.0', '0.8', 'np.median', 'lognormal', 'get_percentile_ci', 'B = 5000'):
        assert w in cs, w
    assert 'tqdm' not in cs
    out = _outputs_text(ab_calc)
    m_c = float(re.search(r'Выборочная медиана контроля: (-?\d+\.\d+)', out).group(1))
    m_t = float(re.search(r'Выборочная медиана теста: (-?\d+\.\d+)', out).group(1))
    d = float(re.search(r'Разность медиан \(тест − контроль\): (-?\d+\.\d+)', out).group(1))
    lo, hi = map(float, re.search(r'95% ДИ: \((-?\d+\.\d+), (-?\d+\.\d+)\)', out).groups())
    p = float(re.search(r'p-value \(бутстреп, сдвиг к H0\): (\d+\.\d+)', out).group(1))
    true_d = float(re.search(r'Истинная разность (-?\d+\.\d+) мин', out).group(1))
    assert abs(d - (m_t - m_c)) < 0.011 and d < 0
    assert lo < hi and (lo > 0 or hi < 0)
    assert lo <= true_d <= hi and 'накрывает истину: да' in out
    assert p < 0.05
    assert len(_pngs(ab_calc)) == 1
    assert not [o for o in ab_calc.get('outputs') or [] if o.get('output_type') == 'error']

    av = _src(_by_id(cells, 'l01-04-ab-verdict'))
    assert av.startswith('**Что показывает вывод.** ')
    # L01-08: «На рисунке…», «Почему бутстреп», «Оговорка» удалены; остаются box и валидность.
    assert 'На рисунке' not in av
    assert 'Проверка валидности критерия.' in av
    for bad in ('115.5', '40.3', '60.9', '184.4', '-14.3', '39.7', '16.6'):
        assert bad not in av, bad
    for tok in _decimal_tokens(av):
        assert numcheck.confirm(tok, [ab_calc, ab_aa], ('id', 'neg', 'abs')), tok

    out_aa = _outputs_text(ab_aa)
    assert 'A/A-тесты: R = 1000, n = 2000 на группу, B = 400' in out_aa
    assert 'Доля p-value < 0.05: 0.045' in out_aa and 'Доля 95% ДИ, не накрывших 0: 0.046' in out_aa


def test_l0104_03_didactic_residual_ban_and_demo_bytes():
    nb = _nb()
    cells = nb['cells']
    boundary = next(i for i, c in enumerate(cells) if _cid(c) == 'l01-01-demo')
    didactic = '\n'.join(_src(c) for c in cells[:boundary])
    assert not re.search(r'бутстреп[а-яё]*\s+остатк', didactic, re.I)
    assert not re.search(r'перемешива[а-яё]*\s+остатк', didactic, re.I)
    cluster = '\n'.join(_src(c) for c in cells if str(_cid(c) or '').startswith('l01-01-cluster'))
    for bad in ('A/B', 'G_C', 'G_T', 'природой кластера'):
        assert bad not in cluster, bad
    block = '\n'.join(_src(c) for c in cells if str(_cid(c) or '').startswith('l01-01-block'))
    for bad in ('остатк', 'circular', 'stationary', 'краевые', 'После подгонки модели'):
        assert bad not in block, bad

    base_txt = subprocess.check_output(['git', 'show', BASE_NB_REV + ':' + NB_PATH.relative_to(ROOT).as_posix()],
                                       cwd=ROOT).decode('utf-8')
    base = json.loads(base_txt)
    base_by_id = {_cid(c): c for c in base['cells'] if _cid(c)}
    demo = [c for c in cells[boundary:] if _cid(c)]
    assert len(demo) == 11
    for c in demo:
        old = base_by_id[_cid(c)]
        assert _src(c) == _src(old), _cid(c)
        assert c['cell_type'] == old['cell_type'], _cid(c)


def test_l0104_04_no_frames_left_but_general_mechanism_works():
    assert not (ROOT / 'env' / 'frames' / 'l01').exists()
    assert not (ROOT / 'env' / 'frames_l01.py').exists()
    for rel in ('env/build.py', 'env/js/render.js', 'env/css/app.css'):
        head = subprocess.check_output(['git', 'show', f'{BASE_NB_REV}:{rel}'], cwd=ROOT)
        assert (ROOT / rel).read_bytes() == head, rel


# ---------------------------------------------------------------- INV-07 (медленный прогон и реестры)

def _stdout_clean(cell, env):
    outs, _ = env._clean_streams(cell.get('outputs') or [])
    parts = []
    for o in outs:
        if o.get('output_type') == 'stream' and o.get('name', 'stdout') == 'stdout':
            t = o.get('text', '')
            parts.append(''.join(t) if isinstance(t, list) else t)
    return ''.join(parts)


@pytest.mark.slow
def test_l0104_07_execution_and_rebased_guards(l01_executed):
    env = _load_env_build()
    nb = _nb()
    done = l01_executed
    assert len(done['cells']) == 72
    fresh = {_cid(c): c for c in done['cells']}
    for ident in ('l01-04-ab-calc', 'l01-08-ab-aa', 'l01-08-ab-power'):
        assert not [o for o in fresh[ident].get('outputs') or [] if o.get('output_type') == 'error'], ident
        assert _stdout_clean(fresh[ident], env) == _stdout_clean(_by_id(nb['cells'], ident), env), ident
    for ident in ('rWVQEMQKDMKY',):
        assert len(_pngs(fresh[ident])) == len(_pngs(_by_id(nb['cells'], ident))) == 2
    assert len(_pngs(fresh['l01-04-ab-calc'])) == 1
    demo = _by_id(nb['cells'], 'l01-04-demo')
    assert any('application/vnd.jupyter.widget-view+json' in (o.get('data') or {})
               for o in demo.get('outputs') or [])

    REG = json.loads((TESTS / 'p106_registry.json').read_text(encoding='utf-8'))
    assert REG['lectures']['01']['after_cells'] == 72
    assert REG['lectures']['01']['only_removed'] == 23
    assert sum(r['after_cells'] for r in REG['lectures'].values()) == 1282
    assert sum(r['only_removed'] for r in REG['lectures'].values()) == 343
    p106_src = (TESTS / 'test_P1_06.py').read_text(encoding='utf-8')
    assert '== 343' in p106_src and '== 1282' in p106_src

    reg = json.loads((TESTS / 'l0104_registry.json').read_text(encoding='utf-8'))
    assert reg['lesson'] == '01' and len(reg['cells']) == 72
    import test_P1_06 as p106
    po = reg['ported_outputs']
    assert set(po) == {'rWVQEMQKDMKY'}
    ref = po['rWVQEMQKDMKY']
    cell29 = nb['cells'][29]
    assert _cid(cell29) == 'rWVQEMQKDMKY'
    assert ref['lecture'] == '01' and ref['i'] == 29 and ref['base_i'] == 31
    assert ref['kinds'] == p106._kinds(cell29)
    assert ref['image_png'] == p106._has_png(cell29) is True
    assert ref['stream_sha256'] == p106._sha(p106._stream_text(cell29))
    assert ref['text_sha256'] == p106._sha(p106._plain_text(cell29))
    old = p106.BASE_OUT['lectures']['01']['cells'][31]
    assert ref['kinds'] != old['kinds'] and ref['stream_sha256'] != old['stream_sha256']

    sys.path.insert(0, str(TESTS))
    import test_AI_core_untouched as ai
    assert '01' in ai.CORE_KEYS
    assert ai.l0104_problems(nb) == []
    mutated = json.loads(json.dumps(nb))
    mutated['cells'][5]['source'] = ''.join(mutated['cells'][5]['source']) + '!'
    assert ai.l0104_problems(mutated) != []
    env01 = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    assert '^specs/L01-06.*\\.md$' in env01 and '^tests/test_L01_06.*\\.py$' in env01
    assert not list(ROOT.glob('1. */*/figures')) and not list(ROOT.glob('1. */*/course_viz'))
