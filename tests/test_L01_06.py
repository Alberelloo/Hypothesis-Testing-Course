# -*- coding: utf-8 -*-
"""L01-06 — инварианты INV-L0106-01…07 (specs/L01-06.md v1.0)."""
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
BASE_REV = '7761de99'
# L01-07: [20]/[22] больше не verdict; [16] — blockquote из 3 абзацев в одном боксе.
VERDICTS = {8: 'x8GkdlvqKZbI', 16: 'v5-01-se-loglog', 30: 'v3-01-double',
            34: 'v3-01-regboot', 38: 'l01-04-wild-verdict', 40: 'l01-04-wild-coverage-verdict',
            44: 'v3-01-poisson', 48: 'l01-01-cluster-verdict', 52: 'l01-01-block-verdict',
            55: 'l01-04-ab-verdict'}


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


def _paras(text):
    return [p.strip() for p in re.split(r'\n\s*\n', text.strip()) if p.strip()]


def _base_nb():
    raw = subprocess.check_output(['git', 'show', BASE_REV + ':' + NB_PATH.relative_to(ROOT).as_posix()], cwd=ROOT)
    return json.loads(raw.decode('utf-8'))


# ---------------------------------------------------------------- INV-01

def test_l0106_01_structure_and_anchors():
    nb = _nb()
    cells = nb['cells']
    assert len(cells) == 70
    ids = [_cid(c) for c in cells]
    assert 'v3-01-tboot' not in ids
    base_ids = {_cid(c) for c in _base_nb()['cells'] if _cid(c) and _cid(c) != 'v3-01-tboot'}
    assert set(i for i in ids if i) == base_ids
    assert _cid(cells[13]) == 'l01-04-demo'
    s = _src(cells[13])
    assert 'interact(bootstrap_demo' in s
    assert 'IntSlider(value=30, min=10, max=1000, step=10' in s
    assert 'IntSlider(value=200, min=20, max=5000, step=20' in s
    assert _cid(cells[27]) == 'iu3BvJosDBxp' and '### Бутстреп в бутстрепе' in _src(cells[27])
    assert _cid(cells[44]) == 'v3-01-poisson'
    assert _cid(cells[45]) == 'l01-01-cluster'
    assert _cid(cells[46]) == 'l01-01-cluster-text'
    assert _cid(cells[48]) == 'l01-01-cluster-verdict'
    assert _cid(cells[52]) == 'l01-01-block-verdict'
    assert _cid(cells[53]) == 'l01-04-ab-text'
    assert _src(cells[53]).lstrip().startswith('### Бутстреп в A/B-тесте')
    assert _cid(cells[55]) == 'l01-04-ab-verdict'
    assert _cid(cells[59]) == 'l01-01-demo'
    # мини-демо [59]–[69] побайтно равно 7761de99 по source/id/type
    base = _base_nb()
    base_by_id = {_cid(c): c for c in base['cells'] if _cid(c)}
    for c in cells[59:]:
        old = base_by_id[_cid(c)]
        assert _src(c) == _src(old), _cid(c)
        assert c['cell_type'] == old['cell_type'], _cid(c)
    # реестры: 70 записей
    p106 = json.loads((TESTS / 'p106_registry.json').read_text(encoding='utf-8'))
    l104 = json.loads((TESTS / 'l0104_registry.json').read_text(encoding='utf-8'))
    assert p106['lectures']['01']['after_cells'] == 70
    assert len(p106['lectures']['01']['cells']) == 70
    assert p106['lectures']['01']['only_removed'] == 25
    assert len(l104['cells']) == 70


# ---------------------------------------------------------------- INV-02

def test_l0106_02_naive_plots_and_efr():
    cells = _nb()['cells']
    s = _src(cells[10])
    old2 = s[s.index('2. Число бутстреп-итераций'):s.index('\n3. Бутстреп-статистика')]
    assert len(old2) <= 460, len(old2)
    for w in ('ошибк', 'Монте-Карло', 'разброс', '$B$', 'стандартной ошибки', 'границ',
              'ЭФР', '$n$', 'влияет размер исходной выборки $n$, а не $B$'):
        assert w in old2, w
    for bad in ('вызванный конечным числом итераций', 'Близость ЭФР к истинной функции распределения определяется размером выборки $n$'):
        assert bad not in old2, bad
    assert '1. Сэмплинг должен быть обязательно с повторениями;' in s
    assert '3. Бутстреп-статистика должна считаться именно на $n$ элементах выборки' in s

    # L01-07 §2.1: [16] — blockquote из 3 абзацев, все три в одном боксе; без описания осей.
    s = _src(cells[16])
    lines16 = [ln for ln in s.split('\n') if ln.strip()]
    assert lines16 and all(ln.startswith('>') for ln in lines16)
    plain16 = '\n'.join(ln[2:] if ln.startswith('> ') else ln[1:] for ln in s.split('\n'))
    paras = _paras(plain16)
    assert len(paras) == 3
    assert paras[0].startswith('**Что показывает вывод.** ')
    for w in ('На левом графике', 'каждая линия', 'B', 'сходятся', 'стабилизируется', 'не уменьшается',
              'не устремляется к нулю'):
        assert w in paras[0], w
    for w in ('На правом графике', 'n', '1/\\sqrt{n}'):
        assert w in paras[1], w
    for w in ('Таким образом', 'B', 'n', 'точность оценки разброса', 'сам разброс статистики'):
        assert w in paras[2], w
    for bad in ('по горизонтали', 'по вертикали', 'пунктир', 'c/\\sqrt{n}', 'Как читать'):
        assert bad not in s, bad
    all_text = '\n'.join(_src(c) for c in cells)
    for bad in ('Как читать графики', 'логарифмическ', 'каждое деление', 'наклон −1/2'):
        assert bad not in all_text, bad

    s = _src(cells[8])
    p = _paras(s)
    assert p[0].startswith('**Что показывает вывод.** ') and 'ЭФР' in p[0] and 'n' in p[0]
    # L01-07 §2.2: [20]/[22] — точные обычные фразы без box-вводной.
    assert _src(cells[20]).strip() == ('Один пример ничего не доказывает, поэтому сравним методы по покрытию: '
                                       'как часто 95% ДИ накрывает истинное значение на множестве новых выборок.')
    assert _src(cells[22]).strip() == ('Ни один из методов не даёт ровно 95%, поэтому на малых выборках с тяжёлым '
                                       'хвостом покрытие стоит проверять, а не предполагать.')
    for idx in (20, 22):
        assert not _src(cells[idx]).lstrip().startswith('**Что показывает вывод')
    assert 'зеркальное отражение' not in _src(cells[20]) and 'Столбики идут группами' not in _src(cells[20])
    assert 'накрывает истину заметно реже' not in _src(cells[22])


def test_l0106_02_legacy_l0104_guards():
    """L01-04 §8.5: сохраняющиеся проверки наивного блока/ввода к графикам не удалены."""
    cells = _nb()['cells']
    all_text = '\n'.join(_src(c) for c in cells)
    s = _src(_by_id(cells, 'l01-04-plots-intro'))
    for w in ('отдельно', '$B$', '$n$'):
        assert w in s, w
    s = _src(_by_id(cells, 'l01-04-naive-limits'))
    for w in ('Экстремальные статистики', 'Тяжёлые хвосты', 'Зависимые данные'):
        assert w in s, w
    for bad in ('(см. код ниже)', 'Проверим первый пункт', '0.632', '63%'):
        assert bad not in s, bad
    assert 'Если доступна аналитическая формула' not in all_text
    assert not any('bootstrap_maxima' in _src(c) or 'max* = max' in _src(c)
                   for c in cells if c['cell_type'] == 'code')


# ---------------------------------------------------------------- INV-03

def test_l0106_03_bootstrap_t_and_double():
    nb = _nb()
    cells = nb['cells']
    md = '\n'.join(_src(c) for c in cells if c['cell_type'] == 'markdown')
    for bad in ('90.39', '89.15', '91.58'):
        assert bad not in md, bad
    assert 'v3-01-tboot' not in [_cid(c) for c in cells]

    for ident, phrase in (('ds0xVrHNmdZI', 'стандартная ошибка, посчитанная на бутстреп-выборке $X^*$'),
                          ('uPv5zbq-DLwI', 'стандартная ошибка, посчитанная на бутстреп-выборке $X^*$ по внутренним бутстреп-выборкам $X^{**}$')):
        s = _src(_by_id(cells, ident))
        assert phrase in s, ident
        for block in re.findall(r'\$\$(.+?)\$\$', s, re.S):
            if '\\dfrac{\\hat{S}^*' in block:
                assert '\\text{ где }' not in block, ident
                assert '\\dfrac{\\hat{S}^* - \\hat{S}}{\\text{se}^*(\\hat{S}^*)}' in block, ident
                assert 'X^*' not in block, ident

    code = _by_id(cells, 'rWVQEMQKDMKY')
    cs = _src(code)
    assert 'np.random.default_rng(42)' in cs
    assert 'np.random.seed' not in cs and 'np.random.choice' not in cs and 'np.random.normal' not in cs
    for w in ('n = 500', 'B_se = 5000', 'B1 = 1000', 'B2 = 200', 'lognormal(mean=0.0, sigma=0.5, size=n)',
              'np.median', 'se_hat = boot_stats.std(ddof=1)', 'np.quantile(boot_stats', 'B_se'):
        assert w in cs, w
    assert 'n = 30' not in cs and 'sigma=1.5' not in cs and 'sigma = 1.5' not in cs
    out = _outputs_text(code)
    for w in ('n = 500', 'S_hat = 1.00', 'Истинная медиана: 1.00', 'se_hat = 0.03', 'Количество t-статистик: 1000',
              'Двойной 95% ДИ: (0.93, 1.09)', 'Ширина: 0.16', 'Двойной ДИ накрывает истинную медиану: да',
              'Перцентильный 95% ДИ: (0.94, 1.07)', 'Ширина перцентильного: 0.13',
              'Перцентильный ДИ накрывает истинную медиану: да', 'Отношение ширин (двойной / перцентильный): 1.22'):
        assert w in out, w
    assert len(_pngs(code)) == 2
    assert not [o for o in code.get('outputs') or [] if o.get('output_type') == 'error']

    # L01-07 §4.2: [30] — ровно два абзаца: box + «Мы видим разницу, т.к. …».
    dbl = _by_id(cells, 'v3-01-double')
    s = _src(dbl)
    paras = _paras(s)
    assert len(paras) == 2, len(paras)
    assert paras[0].startswith('**Что показывает вывод.** ')
    for w in ('0.93, 1.09', '0.16', '0.94, 1.07', '0.13', '1.22', '1.00', 'n=500', '\\sigma=0.5'):
        assert w in paras[0], w
    assert paras[1].startswith('Мы видим разницу')
    for w in ('студентизует', 'se}^*', 't^*'):
        assert w in paras[1], w
    for bad in ('Почему разница есть', 'Зачем это нужно', 'Честная оговорка', 'один прогон', 'покрытие',
                'не доказывает', 'B_1', 'B_2', 'B1', 'B2', 'цена', 'вычислений', '1.16', '0.36', '0.25, 2.05',
                '1.81', '0.69, 1.88', '1.19', '1.52', '89.14', '92.05', '2.91', '89.09', '91.92', '2.83',
                '90.51', '90.00', '90.39', 'не точнее обычного перцентильного'):
        assert bad not in s, bad
    for tok in _decimal_tokens(s):
        assert numcheck.confirm(tok, [code], ('id', 'neg', 'abs')), tok


def test_l0106_03_legacy_l0104_t_paired_wild_guards():
    """L01-04 §8.5: t-код [26], парный/регрессия и дикое покрытие сохраняют старые проверки."""
    cells = _nb()['cells']
    tcode = _by_id(cells, 'JTHQL7SAxONi')
    s = _src(tcode)
    block = s[s.index('stats_text = ('):s.index('plt.annotate(stats_text')]
    for fld in ('sample_mean', 'std_error_analytical', 'ci_lower', 'ci_upper'):
        assert f'{fld}:.2f' in block, fld
    assert ':.1f' not in block
    for w in ('$t^*$', '$N(0,1)$', 'Квантили $t^*$'):
        assert w in s, w
    assert 'np.random.seed(42)' in s and 'B = 10000' in s
    out_t = _outputs_text(tcode)
    for w in ('90.39', '89.15', '91.58'):
        assert w in out_t, w

    s = _src(_by_id(cells, 'lExc3hfhfP7J'))
    for bad in ('в следующем разделе', 'бутстреп остатков', 'перемешивает', 'Некоторые исходные пары'):
        assert bad not in s, bad
    reg = _by_id(cells, 'v3-01-regboot')
    s = _src(reg)
    assert s.startswith('**Что показывает вывод.** ')
    for w in ('1.97', '1.93', '2.00', 'накрывает истинное значение'):
        assert w in s, w
    for bad in ('Ошибки здесь одинаковы', 'Ниже ошибки станут'):
        assert bad not in s, bad
    for tok in _decimal_tokens(s):
        assert numcheck.confirm(tok, [_by_id(cells, '1sHUYctqGG6B')], ('id', 'pct')), tok

    wv = _src(_by_id(cells, 'l01-04-wild-verdict'))
    assert wv.startswith('**Что показывает вывод.** ')
    assert 'аналитический интервал заметно уже' in wv
    assert 'покрытие' in wv and 'парный и дикий бутстреп' in wv
    assert 'бутстреп остатков' not in wv.lower()
    wc = _by_id(cells, 'l01-04-wild-coverage')
    s = _src(wc)
    assert 'Бутстреп остатков' not in s and 'residual' not in s
    for w in ("'OLS, аналитический'", "'Парный бутстреп'", "'Дикий бутстреп'", 'Дикий минус парный'):
        assert w in s, w
    wcv = _src(_by_id(cells, 'l01-04-wild-coverage-verdict'))
    for tok in _decimal_tokens(wcv):
        assert numcheck.confirm(tok, [wc], ('id', 'neg', 'abs')), tok
    assert 'бутстреп остатков' not in wcv.lower() and 'residual' not in wcv
    out = _outputs_text(wc)
    m = re.search(r'то есть ([0-9.]+) SE', out)
    if 'в пределах шума' in wcv:
        assert m and float(m.group(1)) < 2.0, out


# ---------------------------------------------------------------- INV-04

def _nested_alg_ok(src, needles):
    lines = src.split('\n')
    steps = [ln for ln in lines if re.match(r'^\d+\. ', ln)]
    nested = [ln for ln in lines if re.match(r'^\s{3,}[-*] ', ln)]
    assert len(steps) >= 3, steps
    assert len(nested) >= 2, nested
    for w in needles:
        assert w in src, w


def test_l0106_04_poisson_algorithms_ab_power_table():
    nb = _nb()
    cells = nb['cells']
    poisson = _by_id(cells, 'v3-01-poisson')
    s = _src(poisson)
    assert s.startswith('**Что показывает вывод.** ')
    assert len(_paras(s)) >= 2
    for w in ('25.44', '25.38, 25.50', '25.42', '25.59', 'слева', 'справа', 'скошен', 'поток', 'накрывает'):
        assert w in s, w
    code43 = _by_id(cells, 'M39Ha70c7zkY')
    for tok in ('25.44', '25.38', '25.50', '25.42', '25.59'):
        assert numcheck.confirm(tok, [code43], ('id', 'neg', 'abs')), tok
    # [43] Poisson-текст не изменён относительно 7761de99
    base_by_id = {_cid(c): c for c in _base_nb()['cells'] if _cid(c)}
    assert _src(_by_id(cells, 'vDePzPnL7zdS')) == _src(base_by_id['vDePzPnL7zdS'])

    _nested_alg_ok(_src(_by_id(cells, 'l01-01-cluster-text')),
                   ('G', 'g^*', 'm_g', '\\hat{S}^*_b', 'возвращением'))
    _nested_alg_ok(_src(_by_id(cells, 'l01-01-block-text')),
                   ('T', 'l', 'K', 's_{b', 'возвращением', 'обрезать', '\\hat{S}^*'))
    ab_text = _src(_by_id(cells, 'l01-04-ab-text'))
    _nested_alg_ok(ab_text, ('X^C', 'X^T', 'n_C', 'n_T', '\\hat{\\Delta}^*_b', 'перцентильн', 'независимо'))
    assert '**P-value при верной $H_0$.**' in ab_text and 'X_C^0' in ab_text

    abv = _src(_by_id(cells, 'l01-04-ab-verdict'))
    assert abv.startswith('**Что показывает вывод.** ')
    assert 'Как читать графики' not in abv
    assert _paras(abv)[1].startswith('На рисунке слева')

    aa = _by_id(cells, 'l01-04-ab-aa')
    aas = _src(aa)
    for w in ('np.random.default_rng(43)', 'R_pow = 300', 'n_pow = 2000', 'B_pow = 400', 'lognormal',
              'bootstrap_effect', 'reject_p', 'reject_ci'):
        assert w in aas, w
    assert 'n_pow = 1000' not in aas
    out = _outputs_text(aa)
    for w in ('A/A-тесты: R = 300, n = 2000 на группу, B = 400', 'Доля p-value < 0.05: 0.057',
              'Доля 95% ДИ, не накрывших 0: 0.063', 'Мощность (альтернатива): R = 300, n = 2000 на группу, B = 400; медианы 40.00 и 36.00'):
        assert w in out, w
    shares = re.findall(r'Доля (?:p-value < 0\.05|95% ДИ, не накрывших 0): (\d+\.\d{3})', out)
    assert shares == ['0.057', '0.063', '0.900', '0.917'], shares

    # L01-07 §10.2: [55] удалил «Почему бутстреп»/«Оговорка» и получил блок валидности.
    for bad in ('Почему бутстреп', 'Оговорка:', 'Проверка на A/A-тестах'):
        assert bad not in _src(_by_id(cells, 'l01-04-ab-verdict')), bad
    assert 'Проверка валидности критерия.' in _src(_by_id(cells, 'l01-04-ab-verdict'))

    when = _src(_by_id(cells, 'l01-04-when'))
    assert when.startswith('**Ошибка I рода (A/A).**')
    for w in ('0.057', '0.063', '0.900', '0.917', 'R=300', '2000', 'B=400', '40.00', '36.00', '−4.00',
              '80%', 'около 5%', 'увеличивают $n$ или эффект'):
        assert w in when, w
    for bad in ('0.583', '0.617', 'n = 1000', 'n_pow = 1000', 'конкретно для этого генератора', 'один генератор',
                'одном генераторе', 'один прогон'):
        assert bad not in when, bad
    assert when.index('### Какой бутстреп когда применять') > when.index('Мощность (A/B с эффектом)')
    # таблица
    lines = when.split('\n')
    assert '| Метод | Предпосылки | Случаи применения |' in lines
    start = lines.index('| Метод | Предпосылки | Случаи применения |')
    assert re.fullmatch(r'\|(?:\s*:?-{3,}:?\s*\|){3}', lines[start + 1].strip())
    rows = []
    for ln in lines[start + 2:]:
        if not ln.startswith('|'):
            break
        rows.append([x.strip() for x in ln.strip().strip('|').split('|')])
    assert len(rows) == 9
    assert all(len(r) == 3 for r in rows)
    assert rows[0][0] == 'Наивный бутстреп'
    assert '(перцентильный' not in when
    names = ['Наивный бутстреп', 'Бутстреп t-статистики', 'Двойной бутстреп', 'Парный бутстреп', 'Дикий бутстреп',
             'Пуассоновский бутстреп', 'Кластерный бутстреп', 'Блочный бутстреп', 'Двухвыборочный бутстреп для A/B']
    for r, name in zip(rows, names):
        assert r[0] == name, (r[0], name)
        for cellv in r[1:]:
            assert cellv.startswith('• '), cellv
            if '<br>' in cellv:
                parts = cellv.split('<br>')
                assert all(p.startswith('• ') for p in parts), cellv
            assert len(cellv) <= 220, (name, len(cellv))
    for bad in ('Ситуация', 'Что учесть', 'Перцентильный ДИ — базовый выбор', 'ресэмплируем блоки длины'):
        assert bad not in when, bad


def test_l0106_04_legacy_l0104_ab_text_guards():
    """L01-04 §8.5: десятичные токены A/B-текста и запрещённые имена остаются под проверкой."""
    nb = _nb()
    cells = nb['cells']
    all_text = '\n'.join(_src(c) for c in cells)
    for bad in ('Что учесть', 'Ситуация | Метод'):
        assert bad not in all_text, bad
    s = _src(_by_id(cells, 'l01-04-ab-text'))
    assert '**Алгоритм.**' in s and 'P-value при верной $H_0$' in s
    for n in range(1, 5):
        assert f'\n{n}. ' in s, n
    ab_calc = _by_id(cells, 'l01-04-ab-calc')
    for tok in _decimal_tokens(s):
        assert numcheck.confirm(tok, [ab_calc], ('id', 'neg', 'abs')), tok
    aas = _src(_by_id(cells, 'l01-04-ab-aa'))
    assert 'tqdm' not in aas


# ---------------------------------------------------------------- INV-05

def test_l0106_05_verdict_boxes_structural():
    nb = _nb()
    cells = nb['cells']
    for idx, ident in VERDICTS.items():
        c = cells[idx]
        if ident is not None:
            assert _cid(c) == ident, (idx, _cid(c), ident)
        s = _src(c)
        if idx == 16:
            assert all(ln.startswith('>') for ln in s.split('\n') if ln.strip()), 'blockquote'
            plain = '\n'.join(ln[2:] if ln.startswith('> ') else ln[1:] for ln in s.split('\n'))
            paras = _paras(plain)
            assert len(paras) == 3
        else:
            paras = _paras(s)
        assert paras, idx
        assert paras[0].startswith('**Что показывает вывод.** '), (idx, paras[0][:80])
        assert sum(1 for p in paras if p.startswith('**Что показывает вывод')) == 1, idx
        for p in paras[1:]:
            assert not p.startswith('**Что показывает вывод'), (idx, p[:60])
        if idx in (30, 40, 44, 48, 52, 55):
            assert len(paras) >= 2, idx
    all_text = '\n'.join(_src(c) for c in cells if c['cell_type'] == 'markdown')
    for bad in ('class="box"', 'data-box', '<div', '<aside', '<style', 'style='):
        assert bad not in all_text, bad

    for rel in ('env/js/render.js', 'env/css/app.css', 'env/build.py'):
        head = subprocess.check_output(['git', 'show', f'{BASE_REV}:{rel}'], cwd=ROOT)
        assert (ROOT / rel).read_bytes() == head, rel


def test_l0106_05_rendered_boxes_and_table(built_site):
    """INV-05/INV-04: в чтении бокс содержит только первый абзац verdict; таблица рендерит bullet-<br>."""
    from test_ENV26 import _headless, _evaluate, _wait, _static_server
    nb = _nb()
    expected_extra = {}
    for i in VERDICTS:
        s = _src(nb['cells'][i])
        if i == 16:
            plain = '\n'.join(ln[2:] if ln.startswith('> ') else ln[1:] for ln in s.split('\n'))
            expected_extra[i] = 0  # [16]: все 3 абзаца внутри одного бокса
        else:
            expected_extra[i] = len(_paras(s)) - 1
    with _headless() as cdp, _static_server(built_site.out / 'env') as base:
        cdp.call('Page.navigate', {'url': base + '/read.html#l01'})
        assert _wait(cdp, "document.querySelectorAll('.cell').length > 10", 90)
        assert _wait(cdp, "document.querySelectorAll('.box[data-box=\"walkthrough\"]').length === 10 "
                          "&& document.querySelectorAll('#cell-57 table tr').length === 10", 60)
        got = _evaluate(cdp, r"""(() => {
          const verdicts = %s;
          const verdictInfo = verdicts.map(i => {
            const cell = document.getElementById('cell-' + i);
            const boxes = cell ? cell.querySelectorAll('.box[data-box="walkthrough"]') : [];
            const box = boxes[0];
            const boxParas = box ? Array.from(box.querySelectorAll('p:not(.box-label)')).length : -1;
            const outside = cell ? Array.from(cell.querySelectorAll('p')).filter(p => !p.closest('.box')).length : -1;
            return {i, boxes: boxes.length,
                    label: box && box.querySelector('.box-label') ? box.querySelector('.box-label').textContent.trim() : null,
                    boxParas, outside};
          });
          const table = document.querySelector('#cell-57 table');
          const rows = table ? Array.from(table.querySelectorAll('tr')).map(tr =>
            Array.from(tr.querySelectorAll('th,td')).map(td => ({text: td.innerText.trim(), html: td.innerHTML}))) : [];
          return {verdicts: verdictInfo, rows,
                  boxes: document.querySelectorAll('.box[data-box="walkthrough"]').length,
                  overflow: Array.from(document.querySelectorAll('.katex-display'))
                    .filter(e => e.scrollWidth > e.clientWidth + 1).length};
        })()""" % json.dumps(list(VERDICTS)))
    assert got['boxes'] == len(VERDICTS)
    assert got['overflow'] == 0
    for v in got['verdicts']:
        assert not v.get('missing') and v['boxes'] == 1, v
        assert v['label'] == 'Что показывает вывод', v
        assert v['boxParas'] == (3 if v['i'] == 16 else 1), v
        if expected_extra[v['i']] > 0:
            assert v['outside'] >= 1, v  # менее важные абзацы остаются вне бокса
        else:
            assert v['outside'] == 0, v
    assert len(got['rows']) == 10
    for row in got['rows'][1:]:
        assert len(row) == 3, row
        for td in row[1:]:
            assert td['text'].startswith('• '), td
            assert '<br>' not in td['text'], td
            if td['text'].count('• ') > 1:
                assert '<br>' in td['html'], td


# ---------------------------------------------------------------- INV-06

def _png_bytes(tmp_path):
    import os
    from PIL import Image
    # случайный шум не сжимается PNG, поэтому файл заведомо больше 1000 байт
    img = Image.frombytes('RGB', (48, 48), os.urandom(48 * 48 * 3))
    p = tmp_path / 'frame-00.png'
    img.save(p)
    assert p.stat().st_size > 1000
    return p


def _manifest_for(png, **over):
    m = {
        'schema': 'frames/1', 'lesson': 'xx', 'cell_id': 'xx-demo', 'param': 'n', 'label': 'Размер выборки n',
        'default': 1, 'fixed': [{'name': 'B', 'value': 200}], 'values': [1],
        'frames': [{'value': 1, 'file': 'frame-00.png', 'sha256': hashlib.sha256(png.read_bytes()).hexdigest()}],
    }
    m.update(over)
    return m


def test_l0106_06_frames_off_and_general_mechanism(tmp_path):
    assert not (ROOT / 'env' / 'frames' / 'l01').exists()
    assert not (ROOT / 'env' / 'frames_l01.py').exists()
    for rel in ('env/build.py', 'env/js/render.js', 'env/css/app.css'):
        head = subprocess.check_output(['git', 'show', f'{BASE_REV}:{rel}'], cwd=ROOT)
        assert (ROOT / rel).read_bytes() == head, rel
    cells = _nb()['cells']
    base_by_id = {_cid(c): c for c in _base_nb()['cells'] if _cid(c)}
    assert _src(cells[13]) == _src(base_by_id['l01-04-demo'])
    t12 = _src(cells[12])
    assert 'Лекторий' not in t12 and 'кадр' not in t12
    for w in ('Jupyter', 'Colab', 'ползунки'):
        assert w in t12, w

    env = _load_env_build()
    frames_dir = tmp_path / 'frames'
    (frames_dir / 'xx').mkdir(parents=True)
    png = _png_bytes(frames_dir / 'xx')
    (frames_dir / 'xx' / 'manifest.json').write_text(
        json.dumps(_manifest_for(png), ensure_ascii=False), encoding='utf-8')
    env.FRAMES_DIR = frames_dir
    data = {'cells': [{'id': 'xx-demo'}]}
    env._attach_frames(data, 'xx')
    f = data['cells'][0]['frames']
    assert len(f['images']) == 1 and f['images'][0].startswith('data:image/png;base64,')
    assert f['param'] == 'n' and f['label'] == 'Размер выборки n' and f['values'] == [1]

    # Битые манифесты — BuildError с указанием занятия.
    def broken(mutator, put_file=True):
        d = tmp_path / ('bad-' + str(abs(hash(str(mutator)))))
        (d / 'xx').mkdir(parents=True)
        p = d / 'xx' / 'frame-00.png'
        if put_file:
            p.write_bytes(png.read_bytes())
        m = _manifest_for(p if put_file else png)
        mutator(m, p)
        (d / 'xx' / 'manifest.json').write_text(json.dumps(m, ensure_ascii=False), encoding='utf-8')
        env.FRAMES_DIR = d
        dd = {'cells': [{'id': 'xx-demo'}]}
        with pytest.raises(env.BuildError) as ei:
            env._attach_frames(dd, 'xx')
        assert 'xx' in str(ei.value)
        return d

    broken(lambda m, p: m['frames'][0].__setitem__('file', 'other.png'))
    broken(lambda m, p: m['frames'][0].__setitem__('value', 2))
    broken(lambda m, p: m['frames'].clear())
    broken(lambda m, p: m['frames'][0].__setitem__('sha256', '0' * 64))
    broken(lambda m, p: None, put_file=False)
    d = broken(lambda m, p: m.update(values=[], default=None))
    # нет PNG-сигнатуры
    def non_png(m, p):
        p.write_bytes(b'not a png' * 200)
        m['frames'][0]['sha256'] = hashlib.sha256(p.read_bytes()).hexdigest()
    env.FRAMES_DIR = broken(non_png)
    # слишком маленький PNG
    def tiny(m, p):
        p.write_bytes(b'\x89PNG\r\n\x1a\n' + b'0' * 50)
        m['frames'][0]['sha256'] = hashlib.sha256(p.read_bytes()).hexdigest()
    env.FRAMES_DIR = broken(tiny)
    # нет ячейки cell_id
    env.FRAMES_DIR = frames_dir
    with pytest.raises(env.BuildError):
        env._attach_frames({'cells': [{'id': 'other'}]}, 'xx')
    # неверные values/default/fixed
    for over in ({'values': [1, 2], 'frames': []}, {'default': 2}, {'fixed': []}, {'fixed': [{'name': 'C', 'value': 1}]}):
        m = _manifest_for(png, **over)
        (frames_dir / 'xx' / 'manifest.json').write_text(json.dumps(m, ensure_ascii=False), encoding='utf-8')
        with pytest.raises(env.BuildError):
            env._attach_frames({'cells': [{'id': 'xx-demo'}]}, 'xx')


@pytest.mark.parametrize('case', [
    'manifest_absent_noop', 'duplicate_cell', 'manifest_cell_id_missing',
    'values_not_list', 'values_duplicate',
])
def test_l0106_06_attach_frames_extra_variants(tmp_path, monkeypatch, case):
    """INV-06: недостающие кейсы прежнего L01-04 (no-op, дубликат, cell_id/values) на синтетике."""
    env = _load_env_build()
    frames_root = tmp_path / 'frames'
    case_dir = frames_root / 'xx'
    case_dir.mkdir(parents=True)
    png = _png_bytes(case_dir)
    manifest = _manifest_for(png)
    data = {'cells': [{'id': 'xx-demo'}]}

    if case == 'manifest_absent_noop':
        monkeypatch.setattr(env, 'FRAMES_DIR', frames_root)
        env._attach_frames(data, 'xx')
        assert data == {'cells': [{'id': 'xx-demo'}]}
        return
    if case == 'duplicate_cell':
        data = {'cells': [{'id': 'xx-demo'}, {'id': 'xx-demo'}]}
    elif case == 'manifest_cell_id_missing':
        manifest.pop('cell_id', None)
    elif case == 'values_not_list':
        manifest['values'] = '1'
    elif case == 'values_duplicate':
        manifest['values'] = [1, 1]
    (case_dir / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False), encoding='utf-8')
    monkeypatch.setattr(env, 'FRAMES_DIR', frames_root)
    with pytest.raises(env.BuildError) as exc:
        env._attach_frames(data, 'xx')
    assert 'xx' in str(exc.value)


def test_l0106_06_built_site_and_headless(built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    assert 'slides 503' in built_site.proc.stdout
    data_dir = built_site.out / 'env' / 'data'
    d = json.loads((data_dir / 'l01.json').read_text(encoding='utf-8'))
    assert len(d['cells']) == 70 and len(d['slides']) == 21
    assert not any('frames' in c for c in d['cells'])
    demo = next(c for c in d['cells'] if c['id'] == 'l01-04-demo')
    assert any('application/vnd.jupyter.widget-view+json' in (o.get('data') or {}) for o in demo['outputs'])
    for p in data_dir.glob('*.json'):
        other = json.loads(p.read_text(encoding='utf-8'))
        assert not any('frames' in c for c in other['cells']), p.name
    chk = subprocess.run([sys.executable, str(ROOT / 'env' / 'build.py'), '--check', '--root', str(ROOT),
                          '--out', str(built_site.out)], capture_output=True, text=True, encoding='utf-8')
    assert chk.returncode == 0, chk.stdout + chk.stderr
    assert '24 из 24 ok' in chk.stdout

    from test_ENV26 import _headless, _evaluate, _wait, _static_server
    with _headless() as cdp, _static_server(built_site.out / 'env') as base:
        cdp.call('Page.navigate', {'url': base + '/read.html#l01'})
        assert _wait(cdp, "document.querySelectorAll('.cell').length > 10", 90)
        got = _evaluate(cdp, r"""(() => {
          const demo = document.getElementById('cell-13');
          return {
            panels: document.querySelectorAll('.frames-panel').length,
            ranges: demo ? demo.querySelectorAll('input[type=range]').length : -1,
            frame: !!document.querySelector('.frames-panel img'),
            boxes: document.querySelectorAll('.box[data-box="walkthrough"]').length,
            bodyHasKak: document.body.innerText.includes('Как читать графики'),
            katexOverflow: Array.from(document.querySelectorAll('.katex-display')).filter(e => e.scrollWidth > e.clientWidth + 1).length,
            tables: Array.from(document.querySelectorAll('#cell-57 table')).map(t => ({rows: t.querySelectorAll('tr').length,
                     htmlHasBr: Array.from(t.querySelectorAll('td')).some(td => td.innerHTML.includes('<br>')),
                     rawBr: Array.from(t.querySelectorAll('td')).some(td => td.innerText.includes('<br>')),
                     text: t.innerText})),
          };
        })()""")
        assert got['panels'] == 0 and got['ranges'] == 0 and got['frame'] is False, got
        assert got['boxes'] == 10, got
        assert got['bodyHasKak'] is False
        assert got['katexOverflow'] == 0, got
        assert len(got['tables']) == 1
        tb = got['tables'][0]
        assert tb['rows'] == 10 and tb['htmlHasBr'] and not tb['rawBr']
        assert 'Наивный бутстреп' in tb['text'] and '(перцентильный' not in tb['text']
        urls = cdp.urls()
        assert not [u for u in urls if '/api/' in u or u.startswith('ws://') or u.startswith('wss://')
                    or 'server.json' in u], urls
        assert not [f for f in cdp.http_failures() if not f[1].endswith('/favicon.ico')], cdp.http_failures()
        cdp.call('Page.navigate', {'url': 'about:blank'})
        assert _wait(cdp, "location.href === 'about:blank'", 30)
        cdp.call('Page.navigate', {'url': base + '/read.html#l06'})
        assert _wait(cdp, "location.hash === '#l06' && document.querySelectorAll('.frames-panel').length === 0 "
                          "&& document.querySelectorAll('.cell').length > 10", 90)
        assert _evaluate(cdp, "document.querySelectorAll('.frames-panel').length") == 0


# ---------------------------------------------------------------- INV-07

def _stdout_clean(cell, env):
    outs, _ = env._clean_streams(cell.get('outputs') or [])
    parts = []
    for o in outs:
        if o.get('output_type') == 'stream' and o.get('name', 'stdout') == 'stdout':
            t = o.get('text', '')
            parts.append(''.join(t) if isinstance(t, list) else t)
    return ''.join(parts)


@pytest.mark.slow
def test_l0106_07_execution_numbers_registries_guards():
    env = _load_env_build()
    nb = _nb()
    run = json.loads(json.dumps(nb))
    for c in run['cells']:
        c['source'] = ''.join(c['source'])
    done = execute_notebook(run, cwd=NB_PATH.parent, backend=None, cell_timeout=1800,
                            total_timeout=7200, lesson='01')
    assert len(done['cells']) == 70
    errors = [i for i, c in enumerate(done['cells']) for o in c.get('outputs') or [] if o.get('output_type') == 'error']
    assert errors == [], errors
    for i, (fresh, saved) in enumerate(zip(done['cells'], nb['cells'])):
        if saved['cell_type'] != 'code':
            continue
        assert _stdout_clean(fresh, env) == _stdout_clean(saved, env), i
    fresh_by = {_cid(c): c for c in done['cells']}
    assert len(_pngs(fresh_by['rWVQEMQKDMKY'])) == 2
    assert len(_pngs(fresh_by['l01-04-ab-calc'])) == 1
    assert len(_pngs(fresh_by['rWVQEMQKDMKY'] if False else _by_id(nb['cells'], 'rWVQEMQKDMKY'))) == 2
    demo = _by_id(nb['cells'], 'l01-04-demo')
    assert any('application/vnd.jupyter.widget-view+json' in (o.get('data') or {}) for o in demo.get('outputs') or [])

    REG = json.loads((TESTS / 'p106_registry.json').read_text(encoding='utf-8'))
    assert REG['lectures']['01']['after_cells'] == 70 and REG['lectures']['01']['only_removed'] == 25
    lreg = json.loads((TESTS / 'l0104_registry.json').read_text(encoding='utf-8'))
    assert len(lreg['cells']) == 70
    import test_AI_core_untouched as ai
    assert '01' in ai.CORE_KEYS
    assert ai.l0104_problems(nb) == []
    mutated = json.loads(json.dumps(nb))
    mutated['cells'][5]['source'] = ''.join(mutated['cells'][5]['source']) + '!'
    assert ai.l0104_problems(mutated) != []
    assert sum(r['after_cells'] for r in REG['lectures'].values()) == 1280
    assert sum(r['only_removed'] for r in REG['lectures'].values()) == 345
    assert not list(ROOT.glob('1. */*/figures')) and not list(ROOT.glob('1. */*/course_viz'))
