# -*- coding: utf-8 -*-
"""L01-04 — инварианты INV-L0104-01…07 (specs/L01-04.md v1.1).

Ячейки адресуются по metadata.id; индексы — только там, где они закреплены спекой.
Демо-часть (от metadata.id == "l01-01-demo") в проверки запрета «бутстрепа остатков» не входит (§5.11).
"""
from __future__ import annotations

import base64
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from exec_helpers import ROOT, build_site, execute_notebook
import numcheck

TESTS = Path(__file__).resolve().parent
NB_PATH = ROOT / '1. Дизайн и анализ экспериментов' / '01. Статистика в Python. Бутстрап' / 'lecture.ipynb'
FRAMES = ROOT / 'env' / 'frames' / 'l01'
GRID = [10, 30, 110, 170, 220, 270, 320, 370, 430, 480,
        530, 580, 640, 690, 740, 790, 840, 900, 950, 1000]
OLD_IDS = [
    '0dofwq8UmFaN', '1sHUYctqGG6B', '5Zc-DEqr0dMS', '9xN7wWKL8LO5', 'C6rd9g1HTV8a', 'JTHQL7SAxONi',
    'Lo5Kh9_9Gbhb', 'M39Ha70c7zkY', 'NGPHA_yo05aD', 'OlknELZ7HkzC', 'TP8g1455mBgE', 'TeBAkf6xxXpY',
    'd2IvLSrQkmOM', 'dL1uS1m6lRPu', 'ds0xVrHNmdZI', 'gbDI_C77vCrr', 'iu3BvJosDBxp', 'jxH5cMfF7wrh',
    'l01-01-block', 'l01-01-block-code', 'l01-01-block-text', 'l01-01-block-verdict', 'l01-01-cluster',
    'l01-01-cluster-code', 'l01-01-cluster-text', 'l01-01-cluster-verdict', 'l01-01-demo', 'l01-01-demo-data',
    'l01-01-demo-goals', 'l01-01-demo-load', 'l01-01-demo-q1', 'l01-01-demo-q2', 'l01-01-demo-q3',
    'l01-01-demo-q4', 'l01-01-demo-q5', 'l01-01-demo-story', 'l01-01-imports', 'l01-01-why', 'l01-sources',
    'lExc3hfhfP7J', 'rWVQEMQKDMKY', 'sMhHp7OSHyG4', 'uPv5zbq-DLwI', 'v3-01-double', 'v3-01-poisson',
    'v3-01-regboot', 'v3-01-tboot', 'v5-01-se-loglog', 'vDePzPnL7zdS', 'weAzxvhS7ymZ', 'x8GkdlvqKZbI',
    'xj6SoUaCNjh7', 'z5V72edZ78ei',
]
NEW_IDS = ['l01-04-demo', 'l01-04-naive-limits', 'l01-04-plots-intro', 'l01-04-wild-verdict',
           'l01-04-wild-coverage', 'l01-04-wild-coverage-verdict', 'l01-04-ab-text', 'l01-04-ab-calc',
           'l01-04-ab-verdict', 'l01-04-ab-aa', 'l01-04-when']


def _load_env_build():
    spec = importlib.util.spec_from_file_location('env_build', str(ROOT / 'env' / 'build.py'))
    env = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(env)
    return env


def _nb() -> dict:
    return json.loads(NB_PATH.read_text(encoding='utf-8'))


def _src(cell: dict) -> str:
    s = cell.get('source', '')
    return ''.join(s) if isinstance(s, list) else s


def _cid(cell: dict):
    return (cell.get('metadata') or {}).get('id') or cell.get('id')


def _by_id(cells: list, ident: str) -> dict:
    found = [c for c in cells if _cid(c) == ident]
    assert len(found) == 1, (ident, len(found))
    return found[0]


def _text(cell: dict) -> str:
    return _src(cell)


def _outputs_text(cell: dict, name: str = 'stdout') -> str:
    parts = []
    for o in cell.get('outputs') or []:
        if o.get('output_type') == 'stream' and o.get('name', 'stdout') == name:
            t = o.get('text', '')
            parts.append(''.join(t) if isinstance(t, list) else t)
    return ''.join(parts)


def _pngs(cell: dict) -> list:
    out = []
    for o in cell.get('outputs') or []:
        d = o.get('data') or {}
        if 'image/png' in d:
            out.append(d['image/png'])
    return out


def _decimal_tokens(text: str) -> list:
    return re.findall(r'[-+−]?\d+\.\d+', text)


def _didactic(nb: dict) -> list:
    boundary = next(i for i, c in enumerate(nb['cells']) if _cid(c) == 'l01-01-demo')
    return nb['cells'][:boundary]


# ---------------------------------------------------------------- INV-01

def test_l0104_01_structure_and_anchors():
    nb = _nb()
    cells = nb['cells']
    assert len(cells) == 71
    assert _cid(cells[13]) == 'l01-04-demo'
    demo_src = _src(cells[13])
    assert 'interact(bootstrap_demo' in demo_src
    assert 'IntSlider(value=30, min=10, max=1000, step=10' in demo_src
    assert 'IntSlider(value=200, min=20, max=5000, step=20' in demo_src
    assert _cid(cells[28]) == 'iu3BvJosDBxp' and '### Бутстреп в бутстрепе' in _src(cells[28])
    assert _cid(cells[44]) == 'M39Ha70c7zkY'
    assert _cid(cells[45]) == 'v3-01-poisson'
    assert _cid(cells[46]) == 'l01-01-cluster'
    assert _cid(cells[53]) == 'l01-01-block-verdict'
    assert _src(cells[54]).lstrip().startswith('### Бутстреп в A/B-тесте')
    assert _cid(cells[24]) == 'dL1uS1m6lRPu'
    assert _cid(cells[60]) == 'l01-01-demo'

    ids = [_cid(c) for c in cells]
    for nid in NEW_IDS:
        assert ids.count(nid) == 1, nid
    assert set(OLD_IDS) <= set(ids)
    assert set(i for i in ids if i and not i.startswith('l01-04-')) == set(OLD_IDS)
    assert _by_id(cells, 'l01-04-ab-calc')['metadata']['lecture']['code'] == 'hide'
    assert _by_id(cells, 'l01-04-ab-aa')['metadata']['lecture']['code'] == 'hide'

    all_text = '\n'.join(_src(c) for c in cells)
    assert not any('bootstrap_maxima' in _src(c) or 'max* = max' in _src(c)
                   for c in cells if c['cell_type'] == 'code')
    assert 'Проверим первый пункт' not in all_text

    for heading in ('# 01. Бутстреп', '## Бутстреп (Bootstrap)', '### Наивный Бутстреп',
                    '### Бутстреп t-статистики', '### Бутстреп в бутстрепе',
                    '### Парный Бутстреп (Paired Bootstrap)', '### Дикий Бутстреп (Wild Bootstrap)',
                    '### Пуассоновский Бутстреп (Poisson Bootstrap)', '### Кластерный бутстреп (Cluster Bootstrap)',
                    '### Блочный бутстреп (Moving Block Bootstrap)', '### Бутстреп в A/B-тесте',
                    '### Заключение', '## Мини-демо: «Новогодний экспресс»', '### Данные',
                    '### Запрос 1. Проверка данных и контрфактического прогноза',
                    '### Запрос 5. Итоговый вывод', '## Источники', '### Какой бутстреп когда применять'):
        assert heading in all_text, heading


# ---------------------------------------------------------------- INV-02

def test_l0104_02_naive_t_double_content_and_numbers():
    nb = _nb()
    cells = nb['cells']
    all_text = '\n'.join(_src(c) for c in cells)

    s = _src(_by_id(cells, 'l01-01-imports'))
    assert 'SEED = 2026' in s and '# сид занятия' in s
    assert 'ADR' not in s and 'константа курса' not in s

    s = _src(_by_id(cells, 'gbDI_C77vCrr'))
    for w in ('Ошибка Монте-Карло', 'конечн', 'итерац', '1/\\sqrt{B}', 'ЭФР', 'n'):
        assert w in s, w
    assert 'не добавляет новых данных' in s and 'не улучшит' in s

    s = _src(_by_id(cells, 'l01-04-plots-intro'))
    for w in ('отдельно', '$B$', '$n$'):
        assert w in s, w

    s = _src(_by_id(cells, 'v5-01-se-loglog'))
    assert s.startswith('**Как читать графики.**')
    for w in ('1/\\sqrt{n}', 'сходятся', 'стабилизируется', 'не устремляется'):
        assert w in s, w
    for bad in ('логарифмическ', 'каждое деление', 'наклон −1/2'):
        assert bad not in s, bad

    s = _src(_by_id(cells, 'l01-04-naive-limits'))
    for w in ('Экстремальные статистики', 'Тяжёлые хвосты', 'Зависимые данные'):
        assert w in s, w
    for bad in ('(см. код ниже)', 'Проверим первый пункт', '0.632', '63%'):
        assert bad not in s, bad

    assert 'Если доступна аналитическая формула' not in all_text
    s = _src(_by_id(cells, 'ds0xVrHNmdZI'))
    assert '\\frac{\\hat{S}^* - \\hat{S}}{\\text{se}^*(\\hat{S}^*)}' in s
    assert 'бутстреп-выборк' in s and 's^*/\\sqrt{n}' in s

    s = _src(_by_id(cells, 'JTHQL7SAxONi'))
    block = s[s.index('stats_text = ('):s.index('plt.annotate(stats_text')]
    for fld in ('sample_mean', 'std_error_analytical', 'ci_lower', 'ci_upper'):
        assert f'{fld}:.2f' in block, fld
    assert ':.1f' not in block
    for w in ('$t^*$', '$N(0,1)$', 'Квантили $t^*$'):
        assert w in s, w
    assert 'np.random.seed(42)' in s and 'B = 10000' in s

    tb = _by_id(cells, 'v3-01-tboot')
    s = _src(tb)
    assert s.startswith('**Что показывает вывод.**')
    for w in ('90.39', '89.15, 91.58'):
        assert w in s, w
    for tok in ('90.39', '89.15', '91.58'):
        assert numcheck.confirm(tok, [_by_id(cells, 'JTHQL7SAxONi')], ('id', 'neg')), tok
    for bad in ('несимметричн', '1.24', '1.19'):
        assert bad not in s, bad

    dbl = _by_id(cells, 'rWVQEMQKDMKY')
    s = _src(dbl)
    for w in ('$n(t^*)$', '$t^*$', '$N(0,1)$'):
        assert w in s, w
    assert 'n(t_stats) =' not in s and 'f"n(t_stats)' not in s
    assert 'plt.subplot(1, 2, 1)' not in s
    assert s.count('plt.figure(') == 2
    assert len(_pngs(dbl)) == 2
    out = _outputs_text(dbl)
    for line in ('Истинное среднее: 90.00',
                 'Двойной ДИ накрывает истинное среднее: да',
                 'Обычный ДИ накрывает истинное среднее: да'):
        assert line in out, line

    dv = _by_id(cells, 'v3-01-double')
    s = _src(dv)
    assert s.startswith('**Что показывает вывод.**')
    for w in ('не точнее обычного перцентильного', '2.91', '2.83', '89.14', '92.05', '89.09', '91.92', '90.00'):
        assert w in s, w
    for tok in _decimal_tokens(s):
        assert numcheck.confirm(tok, [dbl], ('id', 'neg')), tok
    for bad in ('вверх 1.54', 'вниз 1.37', 'несимметричен'):
        assert bad not in s, bad

    s = _src(_by_id(cells, 'lExc3hfhfP7J'))
    for bad in ('в следующем разделе', 'бутстреп остатков', 'перемешивает', 'Некоторые исходные пары'):
        assert bad not in s, bad
    s = _src(_by_id(cells, 'v3-01-regboot'))
    assert s.startswith('**Что показывает вывод.**')
    for w in ('1.97', '1.93', '2.00', 'накрывает истинное значение'):
        assert w in s, w
    for bad in ('Ошибки здесь одинаковы', 'Ниже ошибки станут'):
        assert bad not in s, bad
    for tok in _decimal_tokens(s):
        assert numcheck.confirm(tok, [_by_id(cells, '1sHUYctqGG6B')], ('id', 'pct')), tok

    wv = _by_id(cells, 'l01-04-wild-verdict')
    s = _src(wv)
    assert s.startswith('**Что показывает вывод.**')
    assert 'аналитический интервал заметно уже' in s
    assert 'покрытие' in s and 'парный и дикий бутстреп' in s
    assert 'бутстреп остатков' not in s.lower()

    wc = _by_id(cells, 'l01-04-wild-coverage')
    s = _src(wc)
    assert 'Бутстреп остатков' not in s and 'residual' not in s
    for w in ("'OLS, аналитический'", "'Парный бутстреп'", "'Дикий бутстреп'", 'Дикий минус парный'):
        assert w in s, w

    wcv = _by_id(cells, 'l01-04-wild-coverage-verdict')
    s = _src(wcv)
    for tok in _decimal_tokens(s):
        assert numcheck.confirm(tok, [wc], ('id', 'neg', 'abs')), tok
    assert 'бутстреп остатков' not in s.lower() and 'residual' not in s
    out = _outputs_text(wc)
    m = re.search(r'то есть ([0-9.]+) SE', out)
    if 'в пределах шума' in s:
        assert m and float(m.group(1)) < 2.0, out


# ---------------------------------------------------------------- INV-03

def test_l0104_03_paired_wild_poisson_cluster_block():
    nb = _nb()
    cells = nb['cells']
    didactic = '\n'.join(_src(c) for c in _didactic(nb))
    assert not re.search(r'бутстреп[а-яё]*\s+остатк', didactic, re.I)
    assert not re.search(r'перемешива[а-яё]*\s+остатк', didactic, re.I)

    cluster = '\n'.join(_src(c) for c in cells if str(_cid(c) or '').startswith('l01-01-cluster'))
    for bad in ('A/B', 'G_C', 'G_T', 'природой кластера'):
        assert bad not in cluster, bad
    block = '\n'.join(_src(c) for c in cells if str(_cid(c) or '').startswith('l01-01-block'))
    for bad in ('остатк', 'circular', 'stationary', 'краевые', 'После подгонки модели'):
        assert bad not in block, bad

    s = _src(_by_id(cells, 'vDePzPnL7zdS'))
    for w in ('T_b', 'W_b', 'O(B)', 'поток', 'не нужно хранить', 'медиан', 'веса всех наблюдений',
              'данные хранятся', 'накаплива'):
        assert w in s, w

    s = _src(_by_id(cells, 'l01-01-cluster-text'))
    for w in ('**Алгоритм.**', '$G$', 'g^*', '\\hat{S}^*', 'с возвращением'):
        assert w in s, w

    s = _src(_by_id(cells, 'l01-01-block-text'))
    for w in ('**Алгоритм', '$K', '$T', '$l', 's_{b', '\\hat{S}^*', 'с возвращением', 'обрезать',
              'стационарн', 'i.i.d.', 'автокоррел', 'сезонн'):
        assert w in s, w

    poisson = _by_id(cells, 'v3-01-poisson')
    assert _src(poisson).startswith('**Что показывает вывод.**')
    code45 = _by_id(cells, 'M39Ha70c7zkY')
    assert _outputs_text(code45).strip() and _pngs(code45)
    verdicts = [_cid(c) for c in cells[50:54] if '**Что показывает вывод.**' in _src(c)]
    assert verdicts == ['l01-01-block-verdict'], verdicts
    assert _src(cells[54]).lstrip().startswith('### Бутстреп в A/B-тесте')

    # v1.1 §5.11: мини-демо (исходные 61–71 / новые 60–70) побайтно равно HEAD 9f314725.
    base_txt = subprocess.check_output(['git', 'show', '9f314725:' + NB_PATH.relative_to(ROOT).as_posix()],
                                       cwd=ROOT).decode('utf-8')
    base = json.loads(base_txt)
    assert len(base['cells']) == 72
    for j in range(11):
        old_c, new_c = base['cells'][61 + j], cells[60 + j]
        assert _cid(old_c) == _cid(new_c), j
        assert _src(old_c) == _src(new_c), j
        assert old_c['cell_type'] == new_c['cell_type'], j


# ---------------------------------------------------------------- INV-04

def test_l0104_04_ab_case_and_table():
    nb = _nb()
    cells = nb['cells']
    all_text = '\n'.join(_src(c) for c in cells)
    for bad in ('ADR', 'константа курса', 'см. практику П1', 'позже в курсе', 'см. П1', 'платящ',
                'generate_revenue', 'true_median_diff', 'true_mean_diff', 'Что учесть', 'Ситуация | Метод'):
        assert bad not in all_text, bad

    ab_text = _by_id(cells, 'l01-04-ab-text')
    s = _src(ab_text)
    assert '**Алгоритм.**' in s and 'P-value при верной $H_0$' in s
    for n in range(1, 5):
        assert f'\n{n}. ' in s, n
    for w in ('\\hat{\\Delta}', '\\hat{\\Delta}^*', 'перцентильн', 'с возвращением'):
        assert w in s, w
    assert 'П1' not in s

    ab_calc = _by_id(cells, 'l01-04-ab-calc')
    ab_aa = _by_id(cells, 'l01-04-ab-aa')
    for tok in _decimal_tokens(s):
        assert numcheck.confirm(tok, [ab_calc], ('id', 'neg', 'abs')), tok

    cs = _src(ab_calc)
    for w in ('20000', '40.0', '36.0', '0.8', 'np.median', 'lognormal', 'get_percentile_ci', 'B = 5000'):
        assert w in cs, w
    assert 'tqdm' not in cs
    assert ab_calc['metadata']['lecture']['code'] == 'hide'
    out = _outputs_text(ab_calc)
    assert 'n = 20000 на группу; B = 5000' in out
    assert 'истинные медианы 40.00 и 36.00 мин; sigma = 0.80' in out
    m_c = float(re.search(r'Выборочная медиана контроля: (-?\d+\.\d+)', out).group(1))
    m_t = float(re.search(r'Выборочная медиана теста: (-?\d+\.\d+)', out).group(1))
    d = float(re.search(r'Разность медиан \(тест − контроль\): (-?\d+\.\d+)', out).group(1))
    lo, hi = map(float, re.search(r'95% ДИ: \((-?\d+\.\d+), (-?\d+\.\d+)\)', out).groups())
    p = float(re.search(r'p-value \(бутстреп, сдвиг к H0\): (\d+\.\d+)', out).group(1))
    true_d = float(re.search(r'Истинная разность (-?\d+\.\d+) мин', out).group(1))
    cov = re.search(r'95% ДИ накрывает истину: (да|нет)', out).group(1)
    assert abs(d - (m_t - m_c)) < 0.011 and d < 0
    assert abs(true_d + 4.0) < 1e-9
    assert lo < hi and (lo > 0 or hi < 0)
    assert lo <= true_d <= hi and cov == 'да'
    assert p < 0.05
    assert len(_pngs(ab_calc)) == 1
    assert not [o for o in ab_calc.get('outputs') or [] if o.get('output_type') == 'error']

    av = _src(_by_id(cells, 'l01-04-ab-verdict'))
    assert av.startswith('**Что показывает вывод.**')
    assert 'слева' in av and 'справа' in av and 'один прогон' in av
    for bad in ('115.5', '40.3', '60.9', '184.4', '-14.3', '39.7', '16.6'):
        assert bad not in av, bad
    for tok in _decimal_tokens(av):
        assert numcheck.confirm(tok, [ab_calc, ab_aa], ('id', 'neg', 'abs')), tok

    aas = _src(ab_aa)
    for w in ('R = 300', '2000', '400', 'np.median', 'lognormal'):
        assert w in aas, w
    assert 'tqdm' not in aas
    out_aa = _outputs_text(ab_aa)
    assert 'A/A-тесты: R = 300, n = 2000 на группу, B = 400' in out_aa
    shares = re.findall(r'Доля [^:]+: (\d+\.\d{3})', out_aa)
    assert len(shares) == 2, out_aa
    assert all(0.02 <= float(x) <= 0.09 for x in shares), shares

    when = _src(_by_id(cells, 'l01-04-when'))
    assert '### Какой бутстреп когда применять' in when
    assert '| Метод | Предпосылки | Случаи применения |' in when
    assert '300' in when and all(x in when for x in shares)
    lines = when.split('\n')
    start = lines.index('| Метод | Предпосылки | Случаи применения |')
    assert re.fullmatch(r'\|(?:\s*:?-{3,}:?\s*\|){3}', lines[start + 1].strip()), lines[start + 1]
    rows = []
    for ln in lines[start + 2:]:
        if not ln.startswith('|'):
            break
        rows.append(ln)
    assert len(rows) >= 9
    for r in rows:
        cells_row = [x.strip() for x in r.strip().strip('|').split('|')]
        assert len(cells_row) == 3 and all(cells_row), r
    first = '\n'.join(r.strip().strip('|').split('|')[0] for r in rows)
    for name in ('Наивный', 't-статистики', 'Двойной', 'Парный', 'Дикий', 'Пуассоновский',
                 'Кластерный', 'Блочный', 'Двухвыборочный'):
        assert name in first, name
    for w in ('i.i.d.', 'аналитическ', 'независимы', 'стационар', 'Bin', 'Pois', 'A/A'):
        assert w in when, w
    assert 'Ситуация' not in when and 'Что учесть' not in when


# ---------------------------------------------------------------- INV-05

def test_l0104_05_manifest_generator_and_build(built_site, tmp_path):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    manifest = json.loads((FRAMES / 'manifest.json').read_text(encoding='utf-8'))
    assert manifest['schema'] == 'frames/1'
    assert manifest['lesson'] == 'l01' and manifest['cell_id'] == 'l01-04-demo'
    assert manifest['param'] == 'n' and manifest['label'] == 'Размер выборки n'
    assert manifest['default'] == 30
    assert manifest['fixed'] == [{'name': 'B', 'value': 200}]
    assert manifest['values'] == GRID
    assert len(manifest['frames']) == 20
    for i, fr in enumerate(manifest['frames']):
        assert fr['value'] == GRID[i]
        assert fr['file'] == f'frame-{i:02d}.png'
        blob = (FRAMES / fr['file']).read_bytes()
        assert blob.startswith(b'\x89PNG\r\n\x1a\n') and len(blob) > 1000
        assert hashlib.sha256(blob).hexdigest() == fr['sha256']
    assert manifest['frames'][1]['value'] == manifest['default']

    gen = (ROOT / 'env' / 'frames_l01.py').read_text(encoding='utf-8')
    assert 'lecture.ipynb' in gen and 'bootstrap_demo' in gen and 'def bootstrap_demo' not in gen

    data_dir = built_site.out / 'env' / 'data'
    raw = (data_dir / 'l01.json').read_text(encoding='utf-8')
    assert 'env/frames' not in raw and 'frame-00.png' not in raw
    d = json.loads(raw)
    with_frames = [c for c in d['cells'] if 'frames' in c]
    assert len(with_frames) == 1 and with_frames[0]['id'] == 'l01-04-demo'
    f = with_frames[0]['frames']
    assert f['param'] == 'n' and f['label'] == 'Размер выборки n' and f['default'] == 30
    assert f['fixed'] == [{'name': 'B', 'value': 200}] and f['values'] == GRID
    assert len(f['images']) == 20
    for i, img in enumerate(f['images']):
        assert img.startswith('data:image/png;base64,')
        blob = base64.b64decode(img.split(',', 1)[1])
        assert blob.startswith(b'\x89PNG\r\n\x1a\n')
        assert hashlib.sha256(blob).hexdigest() == manifest['frames'][i]['sha256']
    for p in data_dir.glob('*.json'):
        if p.name != 'l01.json':
            other = json.loads(p.read_text(encoding='utf-8'))
            assert not any('frames' in c for c in other['cells']), p.name

    chk = subprocess.run([sys.executable, str(ROOT / 'env' / 'build.py'), '--check', '--root', str(ROOT),
                          '--out', str(built_site.out)], capture_output=True, text=True, encoding='utf-8')
    assert chk.returncode == 0, chk.stdout + chk.stderr
    assert '24 из 24 ok' in chk.stdout

    second = build_site(ROOT, dest=tmp_path / 'site2')
    assert second.proc.returncode == 0, second.proc.stderr[-2000:]
    assert hashlib.sha256((data_dir / 'l01.json').read_bytes()).hexdigest() == \
        hashlib.sha256((second.out / 'env' / 'data' / 'l01.json').read_bytes()).hexdigest()

    build_py = (ROOT / 'env' / 'build.py').read_text(encoding='utf-8')
    assert re.search(r'slideshow|slide_type|only|deck|presenter|audience|interact|_load_figures|_themed_pair',
                     build_py) is None
    readme = (ROOT / 'env' / 'README.md').read_text(encoding='utf-8')
    assert re.search(r'presenter|audience|deck\.js|slideshow|figures/', readme) is None
    assert 'Предрасчитанные кадры демо (L01-04)' in readme


def test_l0104_05_broken_manifest_is_build_error(tmp_path, monkeypatch):
    """§10A: нет манифеста — no-op; битый манифест — BuildError с уроком/ячейкой, не молчаливый пропуск."""
    env = _load_env_build()
    frames_root = tmp_path / 'frames'
    shutil.copytree(FRAMES, frames_root / 'l01')
    monkeypatch.setattr(env, 'FRAMES_DIR', frames_root)
    manifest_path = frames_root / 'l01' / 'manifest.json'
    good = json.loads(manifest_path.read_text(encoding='utf-8'))

    data = {'cells': [{'id': 'l01-04-demo'}]}
    env._attach_frames(data, 'l01')
    assert len(data['cells'][0]['frames']['images']) == 20

    # Манифеста нет — no-op, даже если ячейки нет в данных.
    empty = {'cells': []}
    monkeypatch.setattr(env, 'FRAMES_DIR', tmp_path / 'frames-absent')
    env._attach_frames(empty, 'l01')
    assert empty == {'cells': []}
    monkeypatch.setattr(env, 'FRAMES_DIR', frames_root)

    # Несовпадение sha256.
    bad = json.loads(json.dumps(good))
    bad['frames'][0]['sha256'] = '0' * 64
    manifest_path.write_text(json.dumps(bad, ensure_ascii=False), encoding='utf-8')
    with pytest.raises(env.BuildError) as exc:
        env._attach_frames({'cells': [{'id': 'l01-04-demo'}]}, 'l01')
    assert 'l01' in str(exc.value) and 'frame-00.png' in str(exc.value)

    # Валидный манифест, но нет ровно одной ячейки cell_id.
    manifest_path.write_text(json.dumps(good, ensure_ascii=False), encoding='utf-8')
    with pytest.raises(env.BuildError) as exc:
        env._attach_frames({'cells': [{'id': 'l01-04-demo'}, {'id': 'l01-04-demo'}]}, 'l01')
    assert 'l01-04-demo' in str(exc.value)


@pytest.mark.parametrize(('case', 'expected'), [
    ('png_missing', 'нет файла frame-00.png'),
    ('frames_short', 'frames: длина не совпадает с values'),
    ('frame_file_wrong', 'frames[0].file должен быть frame-00.png'),
    ('frame_value_wrong', 'frames[0].value не совпадает с values[0]'),
    ('png_bad_signature', 'frame-00.png: нет сигнатуры PNG'),
    ('png_too_small', 'frame-00.png: слишком маленький PNG'),
    ('manifest_cell_id_missing', 'нет cell_id'),
    ('cell_missing_in_data', 'найдена 0 раз'),
    ('values_not_list', 'values: нужен непустой список уникальных значений'),
    ('values_empty', 'values: нужен непустой список уникальных значений'),
    ('values_duplicate', 'values: нужен непустой список уникальных значений'),
    ('default_missing_in_values', 'default отсутствует в values'),
    ('fixed_without_B', 'fixed: нужен непустой список с фиксированным B'),
])
def test_l0104_05_broken_manifest_variants(tmp_path, monkeypatch, case, expected):
    """§10A/§3.3 приёмки: каждая непокрытая ветка _attach_frames даёт BuildError с уроком l01."""
    env = _load_env_build()
    frames_root = tmp_path / 'frames'
    shutil.copytree(FRAMES, frames_root / 'l01')
    monkeypatch.setattr(env, 'FRAMES_DIR', frames_root)
    case_dir = frames_root / 'l01'
    manifest_path = case_dir / 'manifest.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    data = {'cells': [{'id': 'l01-04-demo'}]}

    if case == 'png_missing':
        (case_dir / 'frame-00.png').unlink()
    elif case == 'frames_short':
        manifest['frames'] = manifest['frames'][:-1]
    elif case == 'frame_file_wrong':
        manifest['frames'][0]['file'] = 'frame-99.png'
    elif case == 'frame_value_wrong':
        manifest['frames'][0]['value'] = manifest['values'][0] + 1
    elif case == 'png_bad_signature':
        (case_dir / 'frame-00.png').write_bytes(b'not a PNG file')
    elif case == 'png_too_small':
        (case_dir / 'frame-00.png').write_bytes(b'\x89PNG\r\n\x1a\n' + b'\x00' * 8)
    elif case == 'manifest_cell_id_missing':
        manifest.pop('cell_id', None)
    elif case == 'cell_missing_in_data':
        data = {'cells': [{'id': 'l01-04-not-demo'}]}
    elif case == 'values_not_list':
        manifest['values'] = '10, 30, 110'
    elif case == 'values_empty':
        manifest['values'] = []
    elif case == 'values_duplicate':
        manifest['values'][1] = manifest['values'][0]
    elif case == 'default_missing_in_values':
        manifest['default'] = max(manifest['values']) + 1
    elif case == 'fixed_without_B':
        manifest['fixed'] = [{'name': 'C', 'value': 1}]
    else:
        raise AssertionError(f'неизвестный случай: {case}')

    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False), encoding='utf-8')
    with pytest.raises(env.BuildError) as exc:
        env._attach_frames(data, 'l01')
    message = str(exc.value)
    assert 'l01' in message and expected in message, message


# ---------------------------------------------------------------- INV-06

def test_l0104_06_reading_static_structure(built_site):
    js = (ROOT / 'env' / 'js' / 'render.js').read_text(encoding='utf-8')
    css = (ROOT / 'env' / 'css' / 'app.css').read_text(encoding='utf-8')
    html = (ROOT / 'env' / 'read.html').read_text(encoding='utf-8')
    read_js = (ROOT / 'env' / 'js' / 'read.js').read_text(encoding='utf-8')
    assert 'frames-panel' in js and 'cell.frames' in js
    assert '.frames-panel' in css
    assert 'kernel.js' not in html and 'widgets.js' not in html
    assert not re.search(r'kernel\.js|widgets\.js|server\.json|/api/', read_js)
    d = json.loads((built_site.out / 'env' / 'data' / 'l01.json').read_text(encoding='utf-8'))
    assert any(c['id'] == 'l01-04-demo' and 'frames' in c for c in d['cells'])


def test_l0104_06_reading_slider_headless(built_site):
    from test_ENV26 import _headless, _evaluate, _wait, _static_server

    with _headless() as cdp, _static_server(built_site.out / 'env') as base:
        cdp.call('Page.navigate', {'url': base + '/read.html#l01'})
        assert _wait(cdp, "document.querySelectorAll('.cell').length > 10", 90), 'страница l01 не загрузилась'
        got = _evaluate(cdp, r"""(() => {
          const panels = document.querySelectorAll('.frames-panel');
          const panel = panels[0];
          const input = panel && panel.querySelector('input[type=range]');
          const img = panel && panel.querySelector('img');
          const cell = panel && panel.closest('.cell');
          return {
            panels: panels.length,
            min: input && input.getAttribute('min'), max: input && input.getAttribute('max'),
            value: input && input.value, aria: input && input.getAttribute('aria-label'),
            srcOk: !!(img && img.src.startsWith('data:image/png;base64,')), naturalWidth: img && img.naturalWidth,
            valueText: panel && panel.querySelector('.frames-value').textContent,
            panelText: panel && panel.innerText,
            cellText: cell && cell.innerText,
            marks: cell ? Array.from(cell.querySelectorAll('.interactive-mark')).map((m) => m.textContent) : [],
          };
        })()""")
        assert got['panels'] == 1, got
        assert got['min'] == '0' and got['max'] == '19' and got['value'] == '1', got
        assert got['aria'] and got['srcOk']
        assert got['valueText'] == '30'
        assert _wait(cdp, "document.querySelector('.frames-panel img').naturalWidth > 0", 30)
        assert got['panelText'].count('B = 200 — зафиксировано при сборке') == 1
        assert 'Интерактив доступен в ноутбуке занятия' not in got['cellText']
        assert any(('ползунок' in m or 'кадр' in m) for m in got['marks']), got['marks']
        after = _evaluate(cdp, r"""(() => {
          const panel = document.querySelector('.frames-panel');
          const input = panel.querySelector('input[type=range]');
          const img = panel.querySelector('img');
          const before = img.src;
          input.value = '0';
          input.dispatchEvent(new Event('input', { bubbles: true }));
          return { changed: img.src !== before, valueText: panel.querySelector('.frames-value').textContent,
                   srcOk: img.src.startsWith('data:image/png;base64,') };
        })()""")
        assert after['changed'] and after['valueText'] == '10' and after['srcOk']
        urls = cdp.urls()
        assert not [u for u in urls if '/api/' in u or u.startswith('ws://') or u.startswith('wss://')
                    or 'server.json' in u], urls
        assert all(u.startswith(base) or u.startswith('data:') for u in urls), urls
        assert not [f for f in cdp.http_failures() if not f[1].endswith('/favicon.ico')], cdp.http_failures()

        # смена только hash не перерисовывает лекцию в read.js — грузим другой документ с чистого листа
        cdp.call('Page.navigate', {'url': 'about:blank'})
        assert _wait(cdp, "location.href === 'about:blank'", 30)
        cdp.call('Page.navigate', {'url': base + '/read.html#l06'})
        assert _wait(cdp, "location.hash === '#l06' && document.querySelectorAll('.frames-panel').length === 0 "
                          "&& document.querySelectorAll('.cell').length > 10", 90), 'страница l06 не загрузилась'
        assert _evaluate(cdp, "document.querySelectorAll('.frames-panel').length") == 0


# ---------------------------------------------------------------- INV-07

def _stdout_clean(cell: dict, env) -> str:
    outs, _ = env._clean_streams(cell.get('outputs') or [])
    parts = []
    for o in outs:
        if o.get('output_type') == 'stream' and o.get('name', 'stdout') == 'stdout':
            t = o.get('text', '')
            parts.append(''.join(t) if isinstance(t, list) else t)
    return ''.join(parts)


@pytest.mark.slow
def test_l0104_07_execution_and_rebased_guards(tmp_path):
    env = _load_env_build()
    nb = _nb()
    saved = {c['metadata']['id']: c for c in nb['cells']
             if (c.get('metadata') or {}).get('id') in ('l01-04-ab-calc', 'l01-04-ab-aa', 'l01-04-demo')}
    run = json.loads(json.dumps(nb))
    for c in run['cells']:
        c['source'] = ''.join(c['source'])
    # L01-04 v1.2: inline-бэкенд ядра (backend=None), иначе plt.show() не создаёт image/png (Agg).
    done = execute_notebook(run, cwd=NB_PATH.parent, backend=None, cell_timeout=1800,
                            total_timeout=7200, lesson='01')
    assert len(done['cells']) == 71
    fresh = {_cid(c): c for c in done['cells']}
    # §9 INV-07: ни одной error-выдачи во всём свежем прогоне, не только в A/B-ячейках.
    errors = [(i, _cid(c)) for i, c in enumerate(done['cells']) for o in (c.get('outputs') or [])
              if o.get('output_type') == 'error']
    assert not errors, errors
    # §4.1.4/§8.2: сохранённый stdout каждого code-вывода — от того же финального прогона.
    for i, c in enumerate(nb['cells']):
        if c['cell_type'] == 'code':
            assert _stdout_clean(done['cells'][i], env) == _stdout_clean(c, env), (i, _cid(c))
    for ident in ('l01-04-ab-calc', 'l01-04-ab-aa'):
        assert not [o for o in fresh[ident].get('outputs') or [] if o.get('output_type') == 'error'], ident
        assert _stdout_clean(fresh[ident], env) == _stdout_clean(saved[ident], env), ident
    assert len(_pngs(fresh['l01-04-ab-calc'])) == len(_pngs(saved['l01-04-ab-calc'])) == 1
    demo_outs = saved['l01-04-demo'].get('outputs') or []
    assert any('application/vnd.jupyter.widget-view+json' in (o.get('data') or {}) for o in demo_outs)

    REG = json.loads((TESTS / 'p106_registry.json').read_text(encoding='utf-8'))
    assert REG['lectures']['01']['after_cells'] == 71
    assert REG['lectures']['01']['only_removed'] == 24
    p106_src = (TESTS / 'test_P1_06.py').read_text(encoding='utf-8')
    assert '== 344' in p106_src and '== 1281' in p106_src

    reg = json.loads((TESTS / 'l0104_registry.json').read_text(encoding='utf-8'))
    assert reg['lesson'] == '01' and len(reg['cells']) == 71
    # L01-04 v1.3 §6.E.2b: новый эталон выводов ported-ячейки 30 (старая 31).
    import test_P1_06 as p106
    po = reg['ported_outputs']
    assert set(po) == {'rWVQEMQKDMKY'}
    ref = po['rWVQEMQKDMKY']
    cell30 = nb['cells'][30]
    assert _cid(cell30) == 'rWVQEMQKDMKY'
    assert ref['lecture'] == '01' and ref['i'] == 30 and ref['base_i'] == 31
    assert ref['kinds'] == p106._kinds(cell30)
    assert ref['image_png'] == p106._has_png(cell30) is True
    assert ref['stream_sha256'] == p106._sha(p106._stream_text(cell30))
    assert ref['text_sha256'] == p106._sha(p106._plain_text(cell30))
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
    assert '^specs/L01-04.*\\.md$' in env01 and '^tests/l0104_registry\\.json$' in env01
    assert not list(ROOT.glob('1. */*/figures')) and not list(ROOT.glob('1. */*/course_viz'))
