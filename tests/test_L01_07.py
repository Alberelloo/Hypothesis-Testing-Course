# -*- coding: utf-8 -*-
"""L01-07 — инварианты INV-L0107-01…07 (specs/L01-07.md v1.0)."""
from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from exec_helpers import ROOT, execute_notebook
import numcheck

TESTS = Path(__file__).resolve().parent
NB_PATH = ROOT / '1. Дизайн и анализ экспериментов' / '01. Статистика в Python. Бутстрап' / 'lecture.ipynb'
BASE_REV = 'ec22849e'
VERDICTS = {8: 'x8GkdlvqKZbI', 16: 'v5-01-se-loglog', 30: 'v3-01-double', 34: 'v3-01-regboot',
            38: 'l01-04-wild-verdict', 40: 'l01-04-wild-coverage-verdict', 44: 'v3-01-poisson',
            48: 'l01-01-cluster-verdict', 52: 'l01-01-block-verdict', 55: 'l01-04-ab-verdict'}

TABLE = [
    ('Наивный бутстреп',
     ['• i.i.d.-наблюдения', '• выборка достаточно велика', '• статистика не экстремальная'],
     ['• нет готовой формулы стандартной ошибки']),
    ('Бутстреп t-статистики',
     ['• i.i.d.-наблюдения', '• есть аналитическая формула SE'],
     ['• распределение статистики скошено', '• малая или умеренная выборка']),
    ('Двойной бутстреп',
     ['• i.i.d.-наблюдения', '• статистику можно вычислить многократно'],
     ['• нужен t-интервал, когда SE нельзя получить формулой']),
    ('Парный бутстреп',
     ['• пары независимы между собой', '• внутри пары связь X–Y сохраняется'],
     ['• регрессия и модели, где строку нельзя разрывать', '• гетероскедастичность ошибок']),
    ('Дикий бутстреп',
     ['• ошибки независимы', '• модель среднего задана верно', '• предикторы фиксированы'],
     ['• гетероскедастичность ошибок в регрессии']),
    ('Пуассоновский бутстреп',
     ['• i.i.d.-наблюдения', '• достаточно большое n'],
     ['• большие или потоковые данные']),
    ('Кластерный бутстреп',
     ['• кластеры независимы', '• кластеров достаточно много'],
     ['• несколько наблюдений на пользователя, магазин или школу']),
    ('Блочный бутстреп',
     ['• после удаления тренда и сезонности ряд стационарен', '• длина блока покрывает зависимость'],
     ['• временные ряды с автокорреляцией и сезонностью']),
    ('Двухвыборочный бутстреп для A/B',
     ['• две независимые группы', '• наблюдения внутри группы независимы'],
     ['• сравнение двух групп по метрике без готового критерия']),
]
TABLE_BANNED = ('B_1', 'B_2', 'B1', 'B2', 'цена', 'стоимость', 'вычислений', 'квантили, отношения',
                'сложные статистики', 'Bin', 'Pois', 'приближ', 'аддитивные', 'для p-value — сдвиг',
                'строки внутри кластера', 'зависимость соседних значений',
                'разность медиан, квантилей, отношений', '(перцентильный, нормальный или центральный ДИ)',
                'базовый выбор', 'ресэмплируем', 'Ситуация', 'Что учесть')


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


def _plain_cell(c):
    s = _src(c)
    return '\n'.join(ln[2:] if ln.startswith('> ') else (ln[1:] if ln.startswith('>') else ln)
                     for ln in s.split('\n'))


def _base_nb():
    raw = subprocess.check_output(['git', 'show', BASE_REV + ':' + NB_PATH.relative_to(ROOT).as_posix()], cwd=ROOT)
    return json.loads(raw.decode('utf-8'))


# ---------------------------------------------------------------- INV-01

def test_l0107_01_structure_and_anchors():
    nb = _nb()
    cells = nb['cells']
    assert len(cells) == 70
    ids = [_cid(c) for c in cells]
    base = _base_nb()
    assert set(i for i in ids if i) == set(_cid(c) for c in base['cells'] if _cid(c))
    assert _cid(cells[13]) == 'l01-04-demo'
    s = _src(cells[13])
    assert 'interact(bootstrap_demo' in s and 'IntSlider(value=30, min=10, max=1000, step=10' in s
    assert 'IntSlider(value=200, min=20, max=5000, step=20' in s
    for idx, ident in ((16, 'v5-01-se-loglog'), (29, 'rWVQEMQKDMKY'), (30, 'v3-01-double'),
                       (44, 'v3-01-poisson'), (55, 'l01-04-ab-verdict'), (56, 'l01-04-ab-aa'),
                       (57, 'l01-04-when'), (59, 'l01-01-demo')):
        assert _cid(cells[idx]) == ident, (idx, _cid(cells[idx]))
    base_by_id = {_cid(c): c for c in base['cells'] if _cid(c)}
    for c in cells[59:]:
        old = base_by_id[_cid(c)]
        assert _src(c) == _src(old) and c['cell_type'] == old['cell_type'], _cid(c)
    assert not (ROOT / 'env' / 'frames' / 'l01').exists()
    assert not (ROOT / 'env' / 'frames_l01.py').exists()
    for rel in ('env/build.py', 'env/js/render.js', 'env/css/app.css', 'env/README.md',
                'docs/decisions/0065-l01-predframes.md', 'docs/decisions/0066-l01-06-no-reading-demo.md'):
        head = subprocess.check_output(['git', 'show', f'{BASE_REV}:{rel}'], cwd=ROOT)
        assert (ROOT / rel).read_bytes() == head, rel


# ---------------------------------------------------------------- INV-02

def test_l0107_02_blockquote_phrases_and_t_regression():
    cells = _nb()['cells']
    s = _src(cells[16])
    assert all(ln.startswith('>') for ln in s.split('\n') if ln.strip())
    paras = _paras(_plain_cell(cells[16]))
    assert len(paras) == 3
    for w in ('**Что показывает вывод.** ', 'На левом графике', 'каждая линия', 'B', 'сходятся',
              'стабилизируется', 'не уменьшается', 'не устремляется к нулю'):
        assert w in paras[0], w
    for w in ('На правом графике', 'n', '1/\\sqrt{n}'):
        assert w in paras[1], w
    for w in ('Таким образом', 'B', 'n', 'точность оценки разброса', 'сам разброс статистики'):
        assert w in paras[2], w
    for bad in ('по горизонтали', 'по вертикали', 'пунктир', 'c/\\sqrt{n}', 'Как читать'):
        assert bad not in s, bad

    exact20 = ('Один пример ничего не доказывает, поэтому сравним методы по покрытию: как часто 95% ДИ накрывает '
               'истинное значение на множестве новых выборок.')
    exact22 = ('Ни один из методов не даёт ровно 95%, поэтому на малых выборках с тяжёлым хвостом покрытие стоит '
               'проверять, а не предполагать.')
    assert _src(cells[20]).strip() == exact20
    assert _src(cells[22]).strip() == exact22
    for idx in (20, 22):
        assert not _src(cells[idx]).lstrip().startswith('**Что показывает вывод')
    assert 'зеркальное отражение' not in _src(cells[20]) and 'Столбики идут группами' not in _src(cells[20])
    assert 'накрывает истину заметно реже' not in _src(cells[22])

    all_text = '\n'.join(_src(c) for c in cells)
    assert '(как в нормальном ДИ)' not in all_text
    s25 = _src(_by_id(cells, 'ds0xVrHNmdZI'))
    for w in ('квантилей стандартного нормального распределения', 'эмпирические квантили распределения $t^*$',
              '3. Построить доверительный интервал', '\\text{ДИ} = \\left['):
        assert w in s25, w
    # [28] не изменён относительно ec22849e
    base_by_id = {_cid(c): c for c in _base_nb()['cells'] if _cid(c)}
    assert _src(_by_id(cells, 'uPv5zbq-DLwI')) == _src(base_by_id['uPv5zbq-DLwI'])


# ---------------------------------------------------------------- INV-03

def test_l0107_03_double_bootstrap():
    cells = _nb()['cells']
    code = _by_id(cells, 'rWVQEMQKDMKY')
    cs = _src(code)
    for w in ('n = 500', 'sigma = 0.5', 'lognormal(mean=0.0, sigma=0.5, size=n)', 'np.random.default_rng(42)',
              'B_se = 5000', 'B1 = 1000', 'B2 = 200', 'np.median', 'boot_stats',
              'se_hat = boot_stats.std(ddof=1)', 'ci_pct_lower, ci_pct_upper = np.quantile(boot_stats'):
        assert w in cs, w
    for bad in ('n = 30', 'sigma=1.5', 'sigma = 1.5', 'np.random.normal(90, 20)', 'np.random.seed(42)'):
        assert bad not in cs, bad
    out = _outputs_text(code)
    for w in ('n = 500', 'sigma = 0.50', 'S_hat = 1.00', 'Истинная медиана: 1.00', 'se_hat = 0.03',
              'Количество t-статистик: 1000', 'Двойной 95% ДИ: (0.93, 1.09)', 'Ширина: 0.16',
              'Двойной ДИ накрывает истинную медиану: да', 'Перцентильный 95% ДИ: (0.94, 1.07)',
              'Ширина перцентильного: 0.13', 'Перцентильный ДИ накрывает истинную медиану: да',
              'Отношение ширин (двойной / перцентильный): 1.22'):
        assert w in out, w
    assert len(_pngs(code)) == 2
    assert not [o for o in code.get('outputs') or [] if o.get('output_type') == 'error']

    s = _src(_by_id(cells, 'v3-01-double'))
    paras = _paras(s)
    assert len(paras) == 2
    for w in ('**Что показывает вывод.** ', '0.93, 1.09', '0.16', '0.94, 1.07', '0.13', '1.22', '1.00',
              'n=500', '\\sigma=0.5'):
        assert w in paras[0], w
    assert paras[1].startswith('Мы видим разницу')
    for w in ('студентизует', 'se}^*', 't^*'):
        assert w in paras[1], w
    for bad in ('Почему разница есть', 'Зачем это нужно', 'Честная оговорка', 'один прогон', 'покрытие',
                'не доказывает', 'B_1', 'B_2', 'B1', 'B2', 'цена', 'вычислений', '1.16', '0.36',
                '0.25, 2.05', '1.81', '0.69, 1.88', '1.19', '1.52', 'n = 30', 'sigma = 1.5'):
        assert bad not in s, bad
    for tok in _decimal_tokens(s):
        assert numcheck.confirm(tok, [code], ('id', 'neg', 'abs')), tok


# ---------------------------------------------------------------- INV-04

def test_l0107_04_ab_validity_power():
    cells = _nb()['cells']
    abv = _by_id(cells, 'l01-04-ab-verdict')
    s = _src(abv)
    for bad in ('Почему бутстреп', 'Оговорка:', 'один прогон не доказывает покрытие', 'ширина ДИ показывает',
                'Проверка на A/A-тестах'):
        assert bad not in s, bad
    assert s.startswith('**Что показывает вывод.** ') and 'На рисунке слева' in s
    assert '**Проверка валидности критерия.**' in s
    for w in ('Ошибка I рода (A/A)', 'Мощность (A/B с эффектом)', '5%', '80%', '$H_0$', '\\alpha=0.05',
              '$R$', 'p<0.05', '0 вне ДИ'):
        assert w in s, w
    all_text = '\n'.join(_src(c) for c in cells)
    assert 'Проверка на A/A-тестах' not in all_text

    aa = _by_id(cells, 'l01-04-ab-aa')
    aas = _src(aa)
    for w in ('np.random.default_rng(42)', 'R = 300', 'n_aa = 2000', 'B_aa = 400', 'rng_pow = np.random.default_rng(43)',
              'R_pow = 300', 'n_pow = 2000', 'B_pow = 400', 'median_c_pow, median_t_pow = 40.0, 36.0',
              'bootstrap_effect', 'reject_p', 'reject_ci'):
        assert w in aas, w
    assert 'n_pow = 1000' not in aas
    out = _outputs_text(aa)
    for w in ('A/A-тесты: R = 300, n = 2000 на группу, B = 400', 'Доля p-value < 0.05: 0.057',
              'Доля 95% ДИ, не накрывших 0: 0.063',
              'Мощность (альтернатива): R = 300, n = 2000 на группу, B = 400; медианы 40.00 и 36.00',
              'Доля p-value < 0.05: 0.900', 'Доля 95% ДИ, не накрывших 0: 0.917'):
        assert w in out, w
    shares = re.findall(r'Доля (?:p-value < 0\.05|95% ДИ, не накрывших 0): (\d+\.\d{3})', out)
    assert shares == ['0.057', '0.063', '0.900', '0.917']
    assert 0.02 <= float(shares[0]) <= 0.09 and 0.02 <= float(shares[1]) <= 0.09
    assert float(shares[2]) >= 0.80 and float(shares[3]) >= 0.80

    when = _src(_by_id(cells, 'l01-04-when'))
    before_table = when.split('### Какой бутстреп когда применять')[0]
    paras = _paras(before_table)
    assert len(paras) == 2
    for w in ('Ошибка I рода (A/A)', '0.057', '0.063', 'R=300', '2000', 'B=400', 'около 5%'):
        assert w in paras[0], w
    for w in ('Мощность (A/B с эффектом)', '0.900', '0.917', '40.00', '36.00', '−4.00', '80%',
              'увеличивают $n$ или эффект'):
        assert w in paras[1], w
    for bad in ('0.583', '0.617', 'n = 1000', 'n_pow = 1000', 'конкретно для этого генератора', 'один генератор',
                'одном генераторе', 'один прогон', 'Проверка на A/A-тестах'):
        assert bad not in when, bad
    for tok in _decimal_tokens(when):
        # 0.05 из «p < 0.05» подтверждается stdout [56]; −4.00 — истинная разность из stdout [54].
        assert numcheck.confirm(tok, [aa, _by_id(cells, 'l01-04-ab-calc')], ('id', 'neg', 'abs')) or \
            numcheck.confirm(tok, [aa], ('id', 'neg', 'abs')), tok


# ---------------------------------------------------------------- INV-05

def test_l0107_05_verdict_boxes_structural():
    nb = _nb()
    cells = nb['cells']
    # ровно 10 verdict: [16] — blockquote, остальные — plain
    for idx, ident in VERDICTS.items():
        c = cells[idx]
        assert _cid(c) == ident, (idx, _cid(c), ident)
        if idx == 16:
            assert all(ln.startswith('>') for ln in _src(c).split('\n') if ln.strip())
            paras = _paras(_plain_cell(c))
        else:
            assert not all(ln.startswith('>') for ln in _src(c).split('\n') if ln.strip())
            paras = _paras(_src(c))
        assert paras[0].startswith('**Что показывает вывод.** '), idx
        assert sum(1 for p in paras if p.startswith('**Что показывает вывод')) == 1, idx
    assert len(_paras(_plain_cell(cells[16]))) == 3
    for idx in (20, 22):
        assert '**Что показывает вывод' not in _src(cells[idx])
    all_md = '\n'.join(_src(c) for c in cells if c['cell_type'] == 'markdown')
    for bad in ('class="box"', 'data-box', '<aside', '<div', '<style', 'style='):
        assert bad not in all_md, bad
    for rel in ('env/js/render.js', 'env/css/app.css', 'env/build.py'):
        head = subprocess.check_output(['git', 'show', f'{BASE_REV}:{rel}'], cwd=ROOT)
        assert (ROOT / rel).read_bytes() == head, rel


def test_l0107_05_rendered_boxes_and_overflow(built_site):
    from test_ENV26 import _headless, _evaluate, _wait, _static_server
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    nb = _nb()
    outside_expected = {}
    for i in VERDICTS:
        outside_expected[i] = 0 if i == 16 else max(0, len(_paras(_src(nb['cells'][i]))) - 1)
    with _headless() as cdp, _static_server(built_site.out / 'env') as base:
        cdp.call('Page.navigate', {'url': base + '/read.html#l01'})
        assert _wait(cdp, "document.querySelectorAll('.cell').length > 10", 90)
        assert _wait(cdp, "document.querySelectorAll('.box[data-box=\"walkthrough\"]').length === 10 "
                          "&& document.querySelectorAll('#cell-57 table tr').length === 10", 60)
        got = _evaluate(cdp, r"""(() => {
          const verdicts = %s;
          const info = verdicts.map(i => {
            const cell = document.getElementById('cell-' + i);
            const boxes = cell ? cell.querySelectorAll('.box[data-box="walkthrough"]') : [];
            const box = boxes[0];
            return {i, boxes: boxes.length,
                    label: box && box.querySelector('.box-label') ? box.querySelector('.box-label').textContent.trim() : null,
                    boxParas: box ? box.querySelectorAll('p:not(.box-label)').length : -1,
                    outside: cell ? Array.from(cell.querySelectorAll('p')).filter(p => !p.closest('.box')).length : -1};
          });
          const table = document.querySelector('#cell-57 table');
          const rows = table ? Array.from(table.querySelectorAll('tr')).map(tr =>
            Array.from(tr.querySelectorAll('th,td')).map(td => ({text: td.innerText.trim(), html: td.innerHTML}))) : [];
          return {info, rows, tdCount: table ? table.querySelectorAll('td').length : 0,
                  boxes: document.querySelectorAll('.box[data-box="walkthrough"]').length,
                  box20: document.querySelectorAll('#cell-20 .box').length,
                  box22: document.querySelectorAll('#cell-22 .box').length,
                  overflow: Array.from(document.querySelectorAll('.katex-display')).filter(e => e.scrollWidth > e.clientWidth + 1).length,
                  bodyHasKak: document.body.innerText.includes('Как читать графики')};
        })()""" % json.dumps(list(VERDICTS)))
        assert got['boxes'] == 10
        assert got['box20'] == 0 and got['box22'] == 0
        assert got['overflow'] == 0, got['overflow']
        assert got['bodyHasKak'] is False
        for v in got['info']:
            assert v['boxes'] == 1, v
            assert v['label'] == 'Что показывает вывод', v
            assert v['boxParas'] == (3 if v['i'] == 16 else 1), v
            if v['i'] == 16:
                assert v['outside'] == 0, v  # все три абзаца blockquote внутри одного бокса
            elif outside_expected[v['i']] > 0:
                assert v['outside'] >= 1, v  # менее важные абзацы вне бокса
            else:
                assert v['outside'] == 0, v
        assert len(got['rows']) == 10 and got['tdCount'] == 27  # 9 строк × 3 td; содержательных bullet-ячеек 18
        assert sum(len(row[1:]) for row in got['rows'][1:]) == 18
        for row in got['rows'][1:]:
            assert len(row) == 3
            for td in row[1:]:
                assert td['text'].startswith('• '), td
                assert '<br>' not in td['text'], td
                if td['text'].count('• ') > 1:
                    assert '<br>' in td['html'], td
        # l06 по-прежнему без панелей кадров
        cdp.call('Page.navigate', {'url': 'about:blank'})
        assert _wait(cdp, "location.href === 'about:blank'", 30)
        cdp.call('Page.navigate', {'url': base + '/read.html#l06'})
        assert _wait(cdp, "location.hash === '#l06' && document.querySelectorAll('.cell').length > 10", 90)
        assert _evaluate(cdp, "document.querySelectorAll('.frames-panel').length") == 0
        assert not [f for f in cdp.http_failures() if not f[1].endswith('/favicon.ico')], cdp.http_failures()


# ---------------------------------------------------------------- INV-06

def _table_rows(when):
    lines = when.split('\n')
    start = lines.index('| Метод | Предпосылки | Случаи применения |')
    assert re.fullmatch(r'\|(?:\s*:?-{3,}:?\s*\|){3}', lines[start + 1].strip())
    rows = []
    for ln in lines[start + 2:]:
        if not ln.startswith('|'):
            break
        rows.append([x.strip() for x in ln.strip().strip('|').split('|')])
    return rows


def test_l0107_06_table_exact_and_banned():
    when = _src(_by_id(_nb()['cells'], 'l01-04-when'))
    rows = _table_rows(when)
    assert len(rows) == 9 and all(len(r) == 3 for r in rows)
    for row, (name, pre, cases) in zip(rows, TABLE):
        assert row[0] == name, (row[0], name)
        assert row[1].split('<br>') == pre, (name, row[1])
        assert row[2].split('<br>') == cases, (name, row[2])
        for cellv in row[1:]:
            assert cellv.startswith('• ')
            assert '<ul' not in cellv and '<li' not in cellv and '\n' not in cellv
    table_text = '\n'.join('|'.join(r) for r in rows)
    for bad in TABLE_BANNED:
        assert bad not in table_text, bad
    # точечные аудиты
    assert rows[0][2] == '• нет готовой формулы стандартной ошибки'
    assert rows[2][2] == '• нужен t-интервал, когда SE нельзя получить формулой'
    assert rows[5][1] == '• i.i.d.-наблюдения<br>• достаточно большое n'
    assert rows[5][2] == '• большие или потоковые данные'


# ---------------------------------------------------------------- INV-07

def test_l0107_07_code_cells_only_double_and_aa_changed():
    """INV-07: среди code-ячеек source изменён только у [29] double и [56] A/A+power."""
    cur = _nb()['cells']
    base = _base_nb()['cells']
    assert len(cur) == len(base) == 70
    changed = [i for i, (old, new) in enumerate(zip(base, cur))
               if new['cell_type'] == 'code' and _src(old) != _src(new)]
    assert changed == [29, 56], changed


def _stdout_clean(cell, env):
    outs, _ = env._clean_streams(cell.get('outputs') or [])
    parts = []
    for o in outs:
        if o.get('output_type') == 'stream' and o.get('name', 'stdout') == 'stdout':
            t = o.get('text', '')
            parts.append(''.join(t) if isinstance(t, list) else t)
    return ''.join(parts)


@pytest.mark.slow
def test_l0107_07_execution_numbers_registries():
    env = _load_env_build()
    nb = _nb()
    run = json.loads(json.dumps(nb))
    for c in run['cells']:
        c['source'] = ''.join(c['source'])
    done = execute_notebook(run, cwd=NB_PATH.parent, backend=None, cell_timeout=1800,
                            total_timeout=7200, lesson='01')
    assert len(done['cells']) == 70
    assert not [i for i, c in enumerate(done['cells']) for o in c.get('outputs') or []
                if o.get('output_type') == 'error']
    for i, (fresh, saved) in enumerate(zip(done['cells'], nb['cells'])):
        if saved['cell_type'] == 'code':
            assert _stdout_clean(fresh, env) == _stdout_clean(saved, env), i
    fresh_by = {_cid(c): c for c in done['cells']}
    assert len(_pngs(fresh_by['rWVQEMQKDMKY'])) == 2
    assert len(_pngs(fresh_by['l01-04-ab-calc'])) == 1
    demo = _by_id(nb['cells'], 'l01-04-demo')
    assert any('application/vnd.jupyter.widget-view+json' in (o.get('data') or {}) for o in demo.get('outputs') or [])
    out = _stdout_clean(fresh_by['l01-04-ab-aa'], env)
    assert 'Доля p-value < 0.05: 0.900' in out and 'Доля 95% ДИ, не накрывших 0: 0.917' in out

    REG = json.loads((TESTS / 'p106_registry.json').read_text(encoding='utf-8'))
    assert REG['lectures']['01']['after_cells'] == 70 and REG['lectures']['01']['only_removed'] == 25
    assert sum(r['after_cells'] for r in REG['lectures'].values()) == 1280
    assert sum(r['only_removed'] for r in REG['lectures'].values()) == 345
    lreg = json.loads((TESTS / 'l0104_registry.json').read_text(encoding='utf-8'))
    assert len(lreg['cells']) == 70 and lreg['ported_outputs']['rWVQEMQKDMKY']['i'] == 29
    assert lreg['ported_outputs']['rWVQEMQKDMKY']['base_i'] == 31
    sys.path.insert(0, str(TESTS))
    import test_AI_core_untouched as ai
    assert '01' in ai.CORE_KEYS and ai.l0104_problems(nb) == []
    mut = json.loads(json.dumps(nb))
    mut['cells'][5]['source'] = ''.join(mut['cells'][5]['source']) + '!'
    assert ai.l0104_problems(mut) != []
    env01 = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    assert '^specs/L01-07.*\\.md$' in env01 and '^tests/test_L01_07.*\\.py$' in env01
    assert not list(ROOT.glob('1. */*/figures')) and not list(ROOT.glob('1. */*/course_viz'))
