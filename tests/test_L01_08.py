# -*- coding: utf-8 -*-
"""L01-08 — инварианты INV-L0108-01…08 (specs/L01-08.md v1.0)."""
from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from exec_helpers import ROOT
import numcheck

TESTS = Path(__file__).resolve().parent
NB_PATH = ROOT / '1. Дизайн и анализ экспериментов' / '01. Статистика в Python. Бутстрап' / 'lecture.ipynb'
BASE_REV = '55ff5c79'
VERDICTS = [8, 16, 30, 34, 38, 40, 44, 48, 52, 55]
TABLE8 = [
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
]
TABLE_BANNED = ('Двухвыборочный бутстреп для A/B', 'две независимые группы',
                'сравнение двух групп по метрике без готового критерия', 'B_1', 'B_2', 'B1', 'B2', 'цена',
                'стоимость', 'вычислений', 'квантили, отношения', 'сложные статистики', 'Bin', 'Pois',
                'приближ', 'аддитивные', 'для p-value — сдвиг', 'строки внутри кластера',
                'зависимость соседних значений', 'разность медиан, квантилей, отношений',
                '(перцентильный, нормальный или центральный ДИ)', 'базовый выбор', 'ресэмплируем',
                'Ситуация', 'Что учесть')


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

def test_l0108_01_structure_shift_ids_code_visibility():
    nb = _nb()
    cells = nb['cells']
    assert len(cells) == 72
    ids = [_cid(c) for c in cells]
    assert 'l01-04-ab-aa' not in ids
    assert _cid(cells[54]) == 'l01-04-ab-calc'
    assert _cid(cells[55]) == 'l01-04-ab-verdict'
    assert _cid(cells[56]) == 'l01-08-ab-aa' and cells[56]['cell_type'] == 'code'
    assert _cid(cells[57]) == 'l01-08-aa-result' and cells[57]['cell_type'] == 'markdown'
    assert _cid(cells[58]) == 'l01-08-ab-power' and cells[58]['cell_type'] == 'code'
    assert _cid(cells[59]) == 'l01-04-when'
    assert _cid(cells[60]) == 'C6rd9g1HTV8a'
    for idx in (54, 56, 58):
        assert cells[idx]['metadata']['lecture']['code'] == 'show', idx
    for idx, c in enumerate(cells):
        if c['cell_type'] == 'code' and idx >= 54:
            assert (c.get('metadata') or {}).get('lecture', {}).get('code') != 'hide', idx
    # demo [61]–[71] побайтно 55ff5c79 (старые [59]–[69])
    base = _base_nb()
    for new_i, old_i in zip(range(61, 72), range(59, 70)):
        assert _cid(cells[new_i]) == _cid(base['cells'][old_i])
        assert _src(cells[new_i]) == _src(base['cells'][old_i])
        assert cells[new_i]['cell_type'] == base['cells'][old_i]['cell_type']
    assert _cid(cells[13]) == 'l01-04-demo'
    s13 = _src(cells[13])
    assert 'interact(bootstrap_demo' in s13 and 'IntSlider(value=30, min=10, max=1000, step=10' in s13
    assert 'IntSlider(value=200, min=20, max=5000, step=20' in s13
    for rel in ('env/build.py', 'env/js/render.js', 'env/css/app.css', 'env/README.md',
                'docs/decisions/0065-l01-predframes.md', 'docs/decisions/0066-l01-06-no-reading-demo.md'):
        head = subprocess.check_output(['git', 'show', f'{BASE_REV}:{rel}'], cwd=ROOT)
        assert (ROOT / rel).read_bytes() == head, rel
    assert not (ROOT / 'env' / 'frames' / 'l01').exists() and not (ROOT / 'env' / 'frames_l01.py').exists()


# ---------------------------------------------------------------- INV-02

def test_l0108_02_texts_wild_poisson_cluster_block():
    cells = _nb()['cells']
    all_text = '\n'.join(_src(c) for c in cells)

    # 1.1
    assert 'для параметра $S$' not in all_text
    s25 = _src(_by_id(cells, 'ds0xVrHNmdZI'))
    for w in ('100 \\times (1-\\alpha)\\%', 'ДИ:', 'эмпирические квантили распределения $t^*$', '\\text{ДИ} = \\left['):
        assert w in s25, w

    # 2.1
    s38 = _src(_by_id(cells, 'l01-04-wild-verdict'))
    p38 = _paras(s38)
    assert len(p38) == 2
    assert p38[0] == ('**Что показывает вывод.** Здесь аналитический интервал заметно уже бутстрепного: формула OLS '
                      'предполагает одинаковую дисперсию ошибок и недооценивает разброс наклона.')
    assert p38[1] == ('Один пример ничего не доказывает, поэтому проверим покрытие: повторим эксперимент на многих '
                      'выборках и посчитаем, как часто каждый 95% ДИ накрывает истинный наклон. Сравним аналитический '
                      'интервал OLS, парный и дикий бутстреп.')
    for bad in ('Один пример', 'Сравним'):
        assert bad not in p38[0], bad

    # 2.2
    s40 = _src(_by_id(cells, 'l01-04-wild-coverage-verdict'))
    assert len(_paras(s40)) == 1
    for bad in ('Разница дикого и парного', '+0.001', '0.004', '0.24 SE', 'Точность проверок гипотез',
                'одном генераторе', 'одном наборе предпосылок'):
        assert bad not in s40, bad

    # 3.1–3.2
    s44 = _src(_by_id(cells, 'v3-01-poisson'))
    p44 = _paras(s44)
    assert len(p44) == 3
    assert ', известную из синтетического генератора' not in s44
    assert 'истинную медиану 25.42 мин.' in p44[0]
    for bad in ('один прогон', 'на одном генераторе', 'без хранения', 'только к аддитивным статистикам'):
        assert bad not in s44, bad
    for w in ('25.44', '25.38, 25.50', '25.42', '25.59', '5 000', '505 000'):
        assert w in s44, w

    # 4.1–4.3
    s46 = _src(_by_id(cells, 'l01-01-cluster-text'))
    assert '**Алгоритм:**' in s46 and '**Алгоритм.**' not in s46
    s48 = _src(_by_id(cells, 'l01-01-cluster-verdict'))
    p48 = _paras(s48)
    assert len(p48) == 1 and p48[0].startswith('**Что показывает вывод.** ')
    assert 'Оба интервала накрывают истинное среднее 50.00.' in p48[0]
    for bad in ('Один пример', 'не доказывает', 'покрытие проверяют симуляцией'):
        assert bad not in s48, bad
    code47 = _by_id(cells, 'l01-01-cluster-code')
    assert 'истинное значение 50.00' in _outputs_text(code47)

    # 5.1–5.3
    s50 = _src(_by_id(cells, 'l01-01-block-text'))
    assert '**Алгоритм:**' in s50 and '**Алгоритм (moving block bootstrap).**' not in s50
    s52 = _src(_by_id(cells, 'l01-01-block-verdict'))
    p52 = _paras(s52)
    assert len(p52) == 1 and p52[0].startswith('**Что показывает вывод.** ')
    assert 'Оба интервала накрывают истинное среднее 40.00.' in p52[0]
    for bad in ('Один пример', 'не точное покрытие', 'на одном генераторе'):
        assert bad not in s52, bad
    code51 = _by_id(cells, 'l01-01-block-code')
    assert 'истинное значение 40.00' in _outputs_text(code51)


# ---------------------------------------------------------------- INV-03

def test_l0108_03_ab_text_lists_generator_pvalue():
    cells = _nb()['cells']
    s = _src(_by_id(cells, 'l01-04-ab-text'))
    for bad in ('**Алгоритм.**', '**Как считаем.**', 'P-value при верной', 'доврительный', 'Рандомизируем',
                'ресэмплируйте кластеры'):
        assert bad not in s, bad
    assert '**Как считаем:**' in s
    lines = s.split('\n')
    tops = [ln for ln in lines if ln.startswith('- **')]
    assert tops == ['- **Эффект и доверительный интервал**', '- **p-value**'], tops
    # генератор — отдельный блок перед «Как считаем:»
    gen_block = s.split('Генератор:')[1].split('**Как считаем:**')[0].strip()
    gen_bullets = [ln for ln in gen_block.split('\n') if ln.startswith('- ')]
    assert len(gen_bullets) == 2, gen_bullets
    assert 'Группы по 20 000 пользователей в каждой;' in gen_bullets[0]
    assert 'Логнормальная генерация с истинными медианами 40 мин (контроль) и 36 мин (тест)' in gen_bullets[1]
    assert '\\sigma = 0.8' in gen_bullets[1]
    for bad in ('Истинные медианы — 40.00 и 36.00', 'знает только симуляция', '−4.00'):
        assert bad not in s, bad
    first_para = s.split('\n\n')[1].strip()
    assert first_para.endswith('Мы восстановим разность по выборке, построим 95% ДИ перцентильным бутстрепом и посчитаем p-value; проверим, накрывает ли интервал истину.')
    for bad in ('Генератор', '20 000', 'логнормальн'):
        assert bad not in first_para, bad
    assert 'Для p-value нужно распределение эффекта **при верной $H_0$**' in s
    # эффект: 3 шага; p-value: 4 шага, вложенные пункты
    effect_part = s.split('- **Эффект и доверительный интервал**')[1].split('- **p-value**')[0]
    pval_part = s.split('- **p-value**')[1]
    assert len([ln for ln in effect_part.split('\n') if re.match(r'^\s+\d+\. ', ln)]) == 3
    assert len([ln for ln in pval_part.split('\n') if re.match(r'^\s+\d+\. ', ln)]) == 4
    assert len([ln for ln in effect_part.split('\n') if re.match(r'^\s+- ', ln)]) >= 2
    assert len([ln for ln in pval_part.split('\n') if re.match(r'^\s+- ', ln)]) >= 2
    for w in ('X_C^0', 'X_T^0', '\\hat{\\Delta}^{0*}_b', '\\frac{\\#\\{|\\hat{\\Delta}^{0*}_b|', 'Прибавить 1 к числителю и знаменателю'):
        assert w in pval_part, w


# ---------------------------------------------------------------- INV-04

def test_l0108_04_ab_verdict_validity_structure():
    cells = _nb()['cells']
    s = _src(_by_id(cells, 'l01-04-ab-verdict'))
    for bad in ('На рисунке', 'пунктиры', 'сплошная линия', 'левее нуля', 'сравним с целями',
                'долю отвержений (p<0.05', 'Проверка на A/A-тестах', 'Почему бутстреп', 'Оговорка:',
                'Истинная разность', 'известная из генератора', 'интервал её накрывает', '−4.00'):
        assert bad not in s, bad
    paras = _paras(s)
    assert paras[0].startswith('**Что показывает вывод.** ')
    assert paras[0].endswith('равно 0.0002.')
    assert paras[1] == '**Проверка валидности критерия.**'
    assert paras[2].startswith('Проверим два свойства бутстреп-критерия:')
    assert '- **Ошибка I рода (A/A):**' in paras[2] and '- **Мощность (A/B с эффектом):**' in paras[2]
    for w in ('5%', '\\alpha=0.05', '80%', '$H_0$'):
        assert w in paras[2], w
    assert paras[3].startswith('Для каждого сценария повторим эксперимент $R$ раз')
    assert paras[3].endswith('по сдвинутым к $H_0$ группам.')


# ---------------------------------------------------------------- INV-05

def test_l0108_05_split_aa_power_r1000_stdout():
    cells = _nb()['cells']
    aa = _by_id(cells, 'l01-08-ab-aa')
    power = _by_id(cells, 'l01-08-ab-power')
    result_aa = _by_id(cells, 'l01-08-aa-result')
    when = _by_id(cells, 'l01-04-when')
    aas, ps = _src(aa), _src(power)
    for w in ('rng = np.random.default_rng(42)', 'R = 1000', 'n_aa = 2000', 'B_aa = 400', 'alpha = 0.05',
              'fp_p', 'fp_ci', 'get_percentile_ci'):
        assert w in aas, w
    assert 'R = 300' not in aas
    for bad in ('rng_pow', 'R_pow', 'reject_p', 'reject_ci', 'bootstrap_effect'):
        assert bad not in aas, bad
    for w in ('rng_pow = np.random.default_rng(43)', 'R_pow = 1000', 'n_pow = 2000', 'B_pow = 400',
              'median_c_pow, median_t_pow = 40.0, 36.0', 'bootstrap_effect', 'reject_p', 'reject_ci', 'alpha'):
        assert w in ps, w
    for bad in ('rng = np.random.default_rng(42)', 'n_aa', 'B_aa', 'fp_p', 'fp_ci'):
        assert bad not in ps, bad
    assert 'R_pow = 300' not in ps

    out_aa = _outputs_text(aa)
    out_pow = _outputs_text(power)
    for w in ('A/A-тесты: R = 1000, n = 2000 на группу, B = 400', 'Доля p-value < 0.05: 0.045',
              'Доля 95% ДИ, не накрывших 0: 0.046'):
        assert w in out_aa, w
    for w in ('Мощность (альтернатива): R = 1000, n = 2000 на группу, B = 400; медианы 40.00 и 36.00',
              'Доля p-value < 0.05: 0.891', 'Доля 95% ДИ, не накрывших 0: 0.912'):
        assert w in out_pow, w
    assert 'Мощность (альтернатива)' not in out_aa and 'A/A-тесты' not in out_pow
    fpr = [0.045, 0.046]
    pw = [0.891, 0.912]
    assert all(0.02 <= x <= 0.09 for x in fpr) and all(x >= 0.80 for x in pw)

    p57 = _paras(_src(result_aa))
    assert len(p57) == 1
    assert p57[0].startswith('**Ошибка I рода (A/A).**') and 'R=1000' in p57[0]
    for w in ('0.045', '0.046', 'около 5%'):
        assert w in p57[0], w
    for bad in ('0.057', '0.063'):
        assert bad not in p57[0]
    assert not any('Ошибка I рода' in _src(c) for c in cells if _cid(c) == 'l01-04-when')

    s59 = _src(when)
    before_table = s59.split('### Какой бутстреп когда применять')[0]
    p59 = _paras(before_table)
    assert len(p59) == 1
    assert p59[0].startswith('**Мощность (A/B с эффектом).**') and 'R=1000' in p59[0]
    for w in ('0.891', '0.912', '80%', '40.00', '36.00', '−4.00', 'увеличивают $n$ или эффект'):
        assert w in p59[0], w
    for bad in ('0.057', '0.063', '0.900', '0.917', 'R=300', '0.583', '0.617'):
        assert bad not in s59, bad
    for tok in _decimal_tokens(s59):
        assert numcheck.confirm(tok, [power, _by_id(cells, 'l01-04-ab-calc')], ('id', 'neg', 'abs')), tok


# ---------------------------------------------------------------- INV-06/07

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


def test_l0108_06_07_table8_exact_and_banned():
    when = _src(_by_id(_nb()['cells'], 'l01-04-when'))
    rows = _table_rows(when)
    assert len(rows) == 8 and all(len(r) == 3 for r in rows)
    for row, (name, pre, cases) in zip(rows, TABLE8):
        assert row[0] == name, (row[0], name)
        assert row[1].split('<br>') == pre, (name, row[1])
        assert row[2].split('<br>') == cases, (name, row[2])
        for cellv in row[1:]:
            assert cellv.startswith('• ') and '<ul' not in cellv and '<li' not in cellv and '\n' not in cellv
    table_text = '\n'.join('|'.join(r) for r in rows)
    for bad in TABLE_BANNED:
        assert bad not in table_text, bad


def test_l0108_06_rendered_boxes_code_lists_table(built_site):
    from test_ENV26 import _headless, _evaluate, _wait, _static_server
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    nb = _nb()
    expected_outside = {}
    for i in VERDICTS:
        if i == 16:
            expected_outside[i] = 0
        else:
            expected_outside[i] = len(_paras(_src(nb['cells'][i]))) - 1
    with _headless() as cdp, _static_server(built_site.out / 'env') as base:
        cdp.call('Page.navigate', {'url': base + '/read.html#l01'})
        assert _wait(cdp, "document.querySelectorAll('.cell').length > 10", 90)
        assert _wait(cdp, "document.querySelectorAll('.box[data-box=\"walkthrough\"]').length === 10 "
                          "&& document.querySelectorAll('#cell-59 table tr').length === 9", 60)
        got = _evaluate(cdp, r"""(() => {
          const verdicts = %s;
          const boxes = verdicts.map(i => { const cell = document.getElementById('cell-' + i);
            const b = cell ? cell.querySelector('.box[data-box="walkthrough"]') : null;
            return {i, n: cell ? cell.querySelectorAll('.box[data-box="walkthrough"]').length : -1,
                    paras: b ? b.querySelectorAll('p:not(.box-label)').length : -1,
                    outside: cell ? Array.from(cell.querySelectorAll('p')).filter(p => !p.closest('.box')).length : -1}; });
          const c54 = document.getElementById('cell-54'), c56 = document.getElementById('cell-56'), c58 = document.getElementById('cell-58');
          for (const c of [c54, c56, c58]) { const d = c && c.querySelector('details.code-block'); if (d) d.open = true; }
          const table = document.querySelector('#cell-59 table');
          const rows = table ? Array.from(table.querySelectorAll('tr')).map(tr => Array.from(tr.querySelectorAll('th,td')).map(td => ({text: td.innerText.trim(), html: td.innerHTML}))) : [];
          const c53 = document.getElementById('cell-53');
          const topUl = c53 ? Array.from(c53.querySelectorAll('.markdown > ul')).find(u => u.textContent.includes('Эффект и доверительный интервал')) : null;
          const c55 = document.getElementById('cell-55');
          const ul55 = c55 ? Array.from(c55.querySelectorAll('ul')).map(u => u.querySelectorAll(':scope > li').length) : [];
          return {boxes, tableRows: rows.length, tdCount: table ? table.querySelectorAll('td').length : 0, rows,
                  codeBlocks: [54, 56, 58].map(i => { const c = document.getElementById('cell-' + i); return !!(c && c.querySelector('details.code-block')); }),
                  code54: (c54 && c54.innerText.includes('def bootstrap_effect')),
                  code56: (c56 && c56.innerText.includes('default_rng(42)') && c56.innerText.includes('R = 1000') && c56.innerText.includes('fp_p') && !c56.innerText.includes('rng_pow')),
                  code58: (c58 && c58.innerText.includes('default_rng(43)') && c58.innerText.includes('R_pow = 1000') && c58.innerText.includes('reject_p') && !c58.innerText.includes('n_aa')),
                  topItems: topUl ? Array.from(topUl.querySelectorAll(':scope > li')).map(li => li.querySelector('strong') ? li.querySelector('strong').textContent.trim() : '') : [],
                  topOls: topUl ? Array.from(topUl.querySelectorAll(':scope > li')).map(li => li.querySelectorAll('ol > li').length) : [],
                  genUl: c53 ? Array.from(c53.querySelectorAll('ul')).map(u => u.querySelectorAll(':scope > li').length) : [],
                  ul55, boxes55: c55 ? c55.querySelectorAll('.box[data-box="walkthrough"]').length : -1,
                  heading55: c55 ? c55.innerText.includes('Проверка валидности критерия.') : false,
                  box20: document.querySelectorAll('#cell-20 .box').length, box22: document.querySelectorAll('#cell-22 .box').length,
                  overflow: Array.from(document.querySelectorAll('.katex-display')).filter(e => e.scrollWidth > e.clientWidth + 1).length,
                  katex: document.querySelectorAll('.katex-display').length,
                  pan: document.querySelectorAll('.frames-panel').length, range: document.querySelectorAll('input[type=range]').length};
        })()""" % json.dumps(VERDICTS))
        assert all(b['n'] == 1 for b in got['boxes'])
        for b in got['boxes']:
            assert b['paras'] == (3 if b['i'] == 16 else 1), b
            if b['i'] == 16:
                assert b['outside'] == 0, b
            elif expected_outside[b['i']] > 0:
                assert b['outside'] >= 1, b
            else:
                assert b['outside'] == 0, b
        assert got['box20'] == 0 and got['box22'] == 0 and got['boxes55'] == 1
        assert got['codeBlocks'] == [True, True, True]
        assert got['code54'] and got['code56'] and got['code58']
        assert got['topItems'] == ['Эффект и доверительный интервал', 'p-value'], got['topItems']
        assert got['topOls'] == [3, 4], got['topOls']
        assert got['genUl'].count(3) >= 1, got['genUl']
        assert 2 in got['ul55'], got['ul55']
        assert got['heading55']
        assert got['tableRows'] == 9 and got['tdCount'] == 24 and sum(len(r[1:]) for r in got['rows'][1:]) == 16
        for row in got['rows'][1:]:
            for td in row[1:]:
                assert td['text'].startswith('• '), td
                assert '<br>' not in td['text'], td
                if td['text'].count('• ') > 1:
                    assert '<br>' in td['html'], td
        assert got['overflow'] == 0 and got['katex'] == 13, (got['overflow'], got['katex'])
        assert got['pan'] == 0 and got['range'] == 0
        assert not [f for f in cdp.http_failures() if not f[1].endswith('/favicon.ico')], cdp.http_failures()
        # l06 без панелей
        cdp.call('Page.navigate', {'url': 'about:blank'})
        assert _wait(cdp, "location.href === 'about:blank'", 30)
        cdp.call('Page.navigate', {'url': base + '/read.html#l06'})
        assert _wait(cdp, "location.hash === '#l06' && document.querySelectorAll('.cell').length > 10", 90)
        assert _evaluate(cdp, "document.querySelectorAll('.frames-panel').length") == 0


# ---------------------------------------------------------------- INV-08

def test_l0108_06_rendered_nested_lists_and_kernel_free(built_site):
    """INV-03/06: вложенные ul/ol [53], отдельный ul [55], отсутствие сырой разметки и запросов к ядру."""
    from test_ENV26 import _headless, _evaluate, _wait, _static_server
    with _headless() as cdp, _static_server(built_site.out / 'env') as base:
        cdp.call('Page.navigate', {'url': base + '/read.html#l01'})
        assert _wait(cdp, "document.querySelectorAll('.cell').length > 10", 90)
        assert _wait(cdp, "document.querySelectorAll('.box[data-box=\"walkthrough\"]').length === 10 "
                          "&& document.querySelectorAll('#cell-59 table tr').length === 9", 60)
        got = _evaluate(cdp, r"""(() => {
          const c53 = document.getElementById('cell-53');
          const top = Array.from(c53.querySelectorAll('ul')).find(u =>
            u.querySelectorAll(':scope > li').length === 2 && u.textContent.includes('Эффект и доверительный интервал'));
          const topItems = top ? Array.from(top.querySelectorAll(':scope > li')).map(li => ({
            strong: li.querySelector('strong') ? li.querySelector('strong').textContent.trim() : null,
            steps: li.querySelectorAll('ol > li').length,
            nested: li.querySelectorAll('li ul > li').length})) : [];
          const gen = Array.from(c53.querySelectorAll('ul')).find(u => u.textContent.includes('Группы по 20 000'));
          const c55 = document.getElementById('cell-55');
          const ul55 = Array.from(c55.querySelectorAll('ul'));
          const ps55 = Array.from(c55.querySelectorAll('p')).map(p => p.innerText.trim());
          const code = [54, 56, 58].map(i => {
            const d = document.querySelector('#cell-' + i + ' details.code-block');
            return {i, summary: d && d.querySelector('summary') ? d.querySelector('summary').innerText.trim() : null,
                    open: d ? d.open : null};
          });
          return {topItems, genLi: gen ? gen.querySelectorAll(':scope > li').length : -1,
                  ul55Count: ul55.length,
                  ul55Direct: ul55.map(u => u.querySelectorAll(':scope > li').length),
                  ul55Strong: ul55.length ? Array.from(ul55[0].querySelectorAll(':scope > li strong')).map(s => s.textContent.trim()) : [],
                  ps55, code, text53: c53.innerText,
                  pan: document.querySelectorAll('.frames-panel').length,
                  ranges: document.querySelectorAll('input[type=range]').length};
        })()""")
        urls = cdp.urls()
        bad_urls = [u for u in urls if '/api/' in u or u.startswith('ws://') or u.startswith('wss://') or 'server.json' in u]
    assert [x['strong'] for x in got['topItems']] == ['Эффект и доверительный интервал', 'p-value']
    assert [x['steps'] for x in got['topItems']] == [3, 4], got['topItems']
    assert all(x['nested'] >= 2 for x in got['topItems']), got['topItems']
    assert got['genLi'] == 2, got['genLi']
    assert 'Истинные медианы' not in got['text53'] and '−4.00' not in got['text53']
    for raw in ('**', '$', '\\sigma', '\\frac'):
        assert raw not in got['text53'], raw
    assert got['ul55Count'] == 1 and got['ul55Direct'] == [2], got
    assert got['ul55Strong'] == ['Ошибка I рода (A/A):', 'Мощность (A/B с эффектом):'], got['ul55Strong']
    heading_i = got['ps55'].index('Проверка валидности критерия.')
    assert got['ps55'][heading_i + 1].startswith('Проверим два свойства бутстреп-критерия:'), got['ps55']
    assert [c['i'] for c in got['code']] == [54, 56, 58]
    assert all(c['summary'] and re.match(r'^Код · \d+ строк', c['summary']) for c in got['code']), got['code']
    assert got['pan'] == 0 and got['ranges'] == 0
    assert bad_urls == [], bad_urls


def _stdout_clean(cell, env):
    outs, _ = env._clean_streams(cell.get('outputs') or [])
    parts = []
    for o in outs:
        if o.get('output_type') == 'stream' and o.get('name', 'stdout') == 'stdout':
            t = o.get('text', '')
            parts.append(''.join(t) if isinstance(t, list) else t)
    return ''.join(parts)


def test_l0108_08_registries_static():
    REG = json.loads((TESTS / 'p106_registry.json').read_text(encoding='utf-8'))
    assert REG['lectures']['01']['after_cells'] == 72
    assert REG['lectures']['01']['only_removed'] == 23
    assert sum(r['after_cells'] for r in REG['lectures'].values()) == 1273
    assert sum(r['only_removed'] for r in REG['lectures'].values()) == 353
    p106_src = (TESTS / 'test_P1_06.py').read_text(encoding='utf-8')
    assert '== 1273' in p106_src and '== 353' in p106_src
    lreg = json.loads((TESTS / 'l0104_registry.json').read_text(encoding='utf-8'))
    assert len(lreg['cells']) == 72
    assert lreg['ported_outputs']['rWVQEMQKDMKY']['i'] == 29
    assert lreg['ported_outputs']['rWVQEMQKDMKY']['base_i'] == 31
    sys.path.insert(0, str(TESTS))
    import test_AI_core_untouched as ai
    nb = _nb()
    assert '01' in ai.CORE_KEYS and ai.l0104_problems(nb) == []
    mut = json.loads(json.dumps(nb))
    mut['cells'][5]['source'] = ''.join(mut['cells'][5]['source']) + '!'
    assert ai.l0104_problems(mut) != []
    env01 = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    assert '^specs/L01-08.*\\.md$' in env01 and '^tests/test_L01_08.*\\.py$' in env01


@pytest.mark.slow
def test_l0108_08_execution_via_session_fixture(l01_executed):
    env = _load_env_build()
    nb = _nb()
    done = l01_executed
    assert len(done['cells']) == 72
    assert not [i for i, c in enumerate(done['cells']) for o in c.get('outputs') or [] if o.get('output_type') == 'error']
    for i, (fresh, saved) in enumerate(zip(done['cells'], nb['cells'])):
        if saved['cell_type'] == 'code':
            assert _stdout_clean(fresh, env) == _stdout_clean(saved, env), i
    fresh_by = {_cid(c): c for c in done['cells']}
    out_aa = _stdout_clean(fresh_by['l01-08-ab-aa'], env)
    out_pw = _stdout_clean(fresh_by['l01-08-ab-power'], env)
    assert 'Доля p-value < 0.05: 0.045' in out_aa and 'Доля 95% ДИ, не накрывших 0: 0.046' in out_aa
    assert 'Доля p-value < 0.05: 0.891' in out_pw and 'Доля 95% ДИ, не накрывших 0: 0.912' in out_pw
    assert len(_pngs(fresh_by['rWVQEMQKDMKY'])) == 2
    assert len(_pngs(fresh_by['l01-04-ab-calc'])) == 1
    assert any('application/vnd.jupyter.widget-view+json' in (o.get('data') or {})
               for o in fresh_by['l01-04-demo'].get('outputs') or [])
    base = _base_nb()['cells']
    cur = nb['cells']
    code_changed = []
    for idx, c in enumerate(cur):
        if c['cell_type'] != 'code' or idx >= 56:
            continue
        old = base[idx] if idx < len(base) else None
        if old is not None and _src(old) != _src(c):
            code_changed.append(idx)
    assert code_changed == [29], code_changed  # [54] source не меняется, только metadata
