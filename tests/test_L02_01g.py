# -*- coding: utf-8 -*-
"""L02-01g — слой STYLE-01 для лекции 02: compare_groups, демо, проверка корректности, p-value (specs/L02-01g.md v1.1)."""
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
MAIN_HTC = 'a67de6f4'  # main HTC до интеграции L02-01z: baseline для проверки границ
BASE_G = '7f2f034f'
CHANGED = [94, 99, 101, 103]
PROTECTED = (17, 31, 32)
TARGETS = {94: "### Функция: сравнение двух групп по своему логу\n\n`compare_groups(df, group_col, value_col, control, treatment, method=...)` принимает `pd.DataFrame`, имена колонки группы и колонки метрики, метки контрольной и тестовой групп. Возвращает `EffectResult`:\n\n- `estimate` — абсолютный эффект `treatment − control` в единицах метрики; относительный эффект функция не считает (для отношения нужна своя стандартная ошибка, например дельта-метод);\n- `ci_low`, `ci_high` — двусторонний интервал уровня `conf_level`;\n- `p_value` — двусторонний, $H_0$: средние в группах равны;\n- `se` — стандартная ошибка (у бутстрепа `None`), `n_control`, `n_treatment`, `details` — данные, специфичные для метода.\n\n**Методы:**\n\n- `'welch'` — $t$-тест Уэлча: $SE=\\sqrt{s_T^2/n_T+s_C^2/n_C}$, степени свободы Уэлча–Саттертуэйта, интервал $\\hat\\delta\\pm t_{1-a/2,\\nu}\\cdot SE$, где $a=1-$ `conf_level`. Это приближение; при тяжёлых хвостах и малых группах фактическое покрытие ниже заявленного.\n- `'z'` — та же $SE$, но квантиль нормального распределения; на больших группах совпадает с Уэлчем, на малых даёт более узкий интервал и сильнее недопокрывает.\n- `'bootstrap'` — перцентильный интервал по ресэмплам внутри групп и p-value по группам, сдвинутым к общему среднему; на малых скошенных выборках перцентильный интервал тоже недопокрывает.\n\n**Что функция не проверяет:**\n\n- **Одна строка — одна единица рандомизации.** Если в логе строка на заказ или сессию, сначала агрегируйте метрику до пользователя; иначе наблюдения зависимы и интервал слишком узок.\n- **Сплит.** Функция не ищет SRM; проверьте его отдельно.\n\nСтроки других групп не используются, `df` не меняется. Пропуски в колонках группы и метрики, неизвестный `method`, отсутствие колонки или метки группы и группа меньше чем из двух строк дают `ValueError` с объяснением — ничего не выбрасывается молча. Ковариаты до теста функция не учитывает.", 99: '**Что показывает вывод.** В одном эксперименте оценка эффекта у всех трёх методов одна — 217.08, а истинная разница средних генератора — 92.70; она лежит внутри всех трёх интервалов. Оценка сильно отличается от истины из-за случайной ошибки, поэтому решение принимают по интервалу, а не по точечной оценке. Это один прогон — иллюстрация, а не проверка покрытия.\n\n- **Данные.** Лог — по 2000 пользователей в группе, выручка логнормальная (скошена вправо).\n- **Уэлч и $z$.** Интервалы 72.17–362.00 и 72.21–361.96, p-value 0.0033 у обоих. При двух тысячах наблюдений в группе квантили $t$-распределения и нормального распределения практически равны; на малых группах $z$ дал бы интервал уже.\n- **Бутстреп.** Интервал 68.74–357.11 близок к ним, но устроен иначе: это квантили ресэмплированных разностей, а не $\\hat\\delta\\pm$ квантиль $\\cdot SE$, поэтому он не обязан быть симметричным вокруг оценки; `se` у него нет (`NaN` в таблице). Границы и p-value 0.0045 зависят от `seed` и `n_resamples`.\n- **Сверка с функциями лекции.** Оценка и p-value сошлись с `two_sample_t_test` и `two_sample_z_test`, интервал и p-value — с `bootstrap_compare_means` при том же `seed` (строка `B14 сверка с лекцией: OK`). Функция считает то же, что разобрано выше, только принимает таблицу.\n\nГрафик оценок с интервалами строится в свёрнутой ячейке выше: код отрисовки отделён от расчёта, `plot_effects` можно применить к любому списку результатов.', 101: 'У каждого критерия есть предпосылки; если их нарушить, ошибки I и II рода могут перестать удерживаться на номинальном уровне. Поэтому перед A/B-тестом важно не только выбрать критерий, но и проверить корректность его применения.\n\nНе все предпосылки можно проверить, поэтому на практике проверяют сам критерий на исторических данных — проводят серию A/A- и A/B-тестов.\n\n- **A/A-тест:** эффекта нет, верна $H_0$. Много раз: берут исторические данные на сопоставимый период, случайно делят на контроль и тест, применяют критерий. Доля случаев, в которых критерий отверг $H_0$, оценивает ошибку I рода (FPR).\n- **A/B-тест:** тестовой группе назначают эффект, равный MDE; верна $H_1$. Много раз: берут те же исторические данные, случайно делят на группы, добавляют тестовой группе эффект MDE, применяют критерий. Доля отвержений $H_0$ оценивает мощность; ошибка II рода равна $1-\\text{мощность}$.\n\nПроверка предполагает, что условия исторических данных совпадают с будущим тестом. Это не всегда так: исторических данных может не быть (например, у молодого продукта), либо они отличаются из-за data-drift (праздники, волна спроса). В первом случае опираются на экспертные предположения и проверяют их постфактум; во втором выбирают наиболее похожий исторический период.', 103: '**Что показывает вывод.** Если критерий контролирует ошибку I рода при любом уровне значимости $\\alpha$, то при верной $H_0$ p-value распределено равномерно на $[0,1]$. При верной альтернативе $H_1$ график функции распределения p-value проходит через точку $(\\alpha,1-\\beta)$: доля отвержений $H_0$ при уровне $\\alpha$ равна мощности $1-\\beta$.\n\nФормально контроль ошибки I рода означает:\n$$\n\\mathbb{P}(p\\text{-value} < \\alpha \\mid H_0) = \\alpha \\quad \\forall \\alpha \\in [0,1].\n$$\nЛевая часть — функция распределения p-value в точке $\\alpha$. Если она равна $\\alpha$ для всех $\\alpha\\in[0,1]$, это функция распределения равномерного распределения на $[0,1]$. Поэтому критерий с непрерывной статистикой контролирует ошибку I рода на любом уровне значимости тогда и только тогда, когда при верной $H_0$ p-value равномерно на $[0,1]$.\n\nПри верной альтернативе из $\\mathbb{P}(p\\text{-value}\\ge\\alpha\\mid H_1)=\\beta$ следует $\\mathbb{P}(p\\text{-value}<\\alpha\\mid H_1)=1-\\beta$. Значит, график функции распределения p-value при $H_1$ проходит через точку $(\\alpha,1-\\beta)$, где $\\alpha$ и $\\beta$ — допустимые вероятности ошибок конкретного эксперимента.'}


def _nb():
    return json.loads(NB.read_text(encoding='utf-8'))


def _base_nb():
    return json.loads(subprocess.check_output(['git', 'show', f'{BASE_G}:{REL}'], cwd=ROOT).decode('utf-8'))


def _src(c):
    s = c.get('source', '')
    return ''.join(s) if isinstance(s, list) else s


def _cid(c):
    return c.get('id') or (c.get('metadata') or {}).get('id')


def _sha(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def _canon(o):
    return json.dumps(o, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def _paras(text):
    return [p.strip() for p in re.split(r'\n\s*\n', text.strip()) if p.strip()]


def _atx(text):
    return [m.group(1) for m in re.finditer(r'^#{1,6} (.+?)\s*$', text, re.M)]


# ---------------------------------------------------------------- INV-01

def test_l02_01g_01_structure_and_protected():
    nb, base = _nb(), _base_nb()
    cells, bcells = nb['cells'], base['cells']
    assert len(cells) == len(bcells) == 128
    assert {k: v for k, v in nb.items() if k != 'cells'} == {k: v for k, v in base.items() if k != 'cells'}
    changed = [i for i, (a, b) in enumerate(zip(bcells, cells)) if _src(a) != _src(b)]
    assert set(CHANGED) <= set(changed), changed
    for i, (a, b) in enumerate(zip(bcells, cells)):
        assert _cid(a) == _cid(b), i
        assert a['cell_type'] == b['cell_type'], i
        assert (a.get('metadata') or {}) == (b.get('metadata') or {}), i
        assert a.get('outputs') == b.get('outputs'), ('outputs changed', i)
        assert a.get('execution_count') == b.get('execution_count'), ('execution_count changed', i)
    assert all(cells[i]['cell_type'] == 'markdown' for i in CHANGED)
    assert len([c for c in cells if c['cell_type'] == 'code']) == 23
    assert [i for i, c in enumerate(cells) if c['cell_type'] == 'code' and 'interact(' in _src(c)] == [42, 48]
    for i in (95, 96, 97, 98, 102, 100, 42, 48, 17, 31, 32, 18, 22):
        assert _src(cells[i]) == _src(bcells[i]), i
        assert (cells[i].get('metadata') or {}) == (bcells[i].get('metadata') or {}), i
    md98 = cells[98].get('metadata') or {}
    assert 'hide-input' in md98.get('tags', []) and md98.get('jupyter', {}).get('source_hidden') is True
    assert md98 == (bcells[98].get('metadata') or {})
    assert _atx(_src(cells[100])) == ['Проверка корректности критерия']
    assert _atx(_src(cells[101])) == []
    sys.path.insert(0, str(TESTS))
    import test_AI_core_untouched as ai
    for i in (17, 32):
        assert ai.P107_CELLS[('02', _cid(cells[i]))] == _sha(_src(cells[i])), i
    assert _sha(_src(cells[31])) == '3ef0b6bfd76b93280b421e89c537431b5375fc48b592a05e69530a77423c0ba7'
    assert _sha(_src(cells[32])) == '9553a1f731b135db85469ff9e729da68ca163b2d1b9454a51e0b95488dd284ae'
    refs = tomllib.loads((ROOT / 'practice-kit/kit/refs.toml').read_text(encoding='utf-8'))['refs']
    texts = [_src(c) for c in cells]
    for ref in refs.values():
        if ref['lecture'] == '02':
            assert sum(1 for t in texts for ln in _atx(t) if ln == ref['heading']) == 1, ref['heading']


# ---------------------------------------------------------------- INV-02

def test_l02_01g_02_texts_boxes_formula_and_function():
    cells = _nb()['cells']
    for i, target in TARGETS.items():
        assert _src(cells[i]) == target, i
    s94 = _src(cells[94])
    assert s94.startswith('### Функция: сравнение двух групп по своему логу\n\n')
    for w in ('compare_groups', 'EffectResult', 'estimate', 'ci_low', 'ci_high', 'p_value', 'se', 'details',
              "'welch'", "'z'", "'bootstrap'", 'ValueError', 'SRM', 'заказ или сессию', 'df` не меняется'):
        assert w in s94, w
    for bad in ('занятие 01', 'занятие 05', 'позже в курсе', 'раздел «Несоблюдение'):
        assert bad not in s94, bad
    # [99]: box first paragraph, bullets/last paragraph plain
    s99 = _src(cells[99])
    assert s99.startswith('**Что показывает вывод.** ')
    p99 = _paras(s99)
    assert len(p99) == 3, len(p99)
    assert p99[0].endswith('иллюстрация, а не проверка покрытия.')
    for w in ('217.08', '92.70', 'внутри всех трёх интервалов', 'один прогон'):
        assert w in p99[0], w
    for w in ('2000', '72.17', '362.00', '72.21', '361.96', '0.0033', '68.74', '357.11', '0.0045', 'NaN', 'seed', 'n_resamples', 'B14 сверка с лекцией: OK'):
        assert w in s99, w
    bullets99 = [ln for ln in p99[1].split('\n') if ln.startswith('- **')]
    assert len(bullets99) == 4, bullets99
    assert p99[2].startswith('График оценок с интервалами строится')
    # [101]: без ATX/дубля заголовка, A/A vs A/B, MDE, data-drift, два выхода
    s101 = _src(cells[101])
    assert _atx(s101) == [] and 'Проверка корректности критерия' not in s101
    for w in ('A/A-тест', 'FPR', 'A/B-тест', 'мощность', 'MDE', 'data-drift', 'В первом случае', 'во втором'):
        assert w in s101, w
    # [103]: новый бокс + одна display-формула с \mid
    s103 = _src(cells[103])
    assert s103.startswith('**Что показывает вывод.** ')
    p103 = _paras(s103)
    assert len(p103) >= 3, len(p103)
    blocks = re.findall(r'\$\$(.*?)\$\$', s103, re.S)
    assert len(blocks) == 1 and '\\mid' in blocks[0] and '\\mathbb{P}' in blocks[0]
    for w in ('равномерно на $[0,1]$', '(\\alpha,1-\\beta)', '1-\\beta', 'равномерного распределения'):
        assert w in s103, w
    for i, lim in ((94, 2300), (99, 1700), (101, 1800), (103, 1700)):
        assert len(_src(cells[i])) <= lim, (i, len(_src(cells[i])))
    for i in CHANGED:
        assert 'http://' not in _src(cells[i]) and 'https://' not in _src(cells[i]), i
        assert _atx(_src(cells[i])) == (['Функция: сравнение двух групп по своему логу'] if i == 94 else []), i


# ---------------------------------------------------------------- INV-03

def test_l02_01g_03_registries_and_numcheck():
    nb = _nb()
    reg = json.loads((TESTS / 'l0201_registry.json').read_text(encoding='utf-8'))
    old_reg = json.loads(subprocess.check_output(['git', 'show', f'{BASE_G}:tests/l0201_registry.json'], cwd=ROOT).decode('utf-8'))
    assert reg['lesson'] == '02' and len(reg['cells']) == 128 and reg['ported_outputs'] == {}
    assert reg['notebook_meta_sha256'] == old_reg['notebook_meta_sha256'] == _sha(_canon({k: v for k, v in nb.items() if k != 'cells'}))
    for i, (c, rec, old) in enumerate(zip(nb['cells'], reg['cells'], old_reg['cells'])):
        assert rec['id'] == old['id'] == _cid(c), i
        assert rec['type'] == old['type'] == c['cell_type'], i
        assert rec['metadata_sha256'] == old['metadata_sha256'] == _sha(_canon(c.get('metadata') or {})), i
        assert rec['source_sha256'] == _sha(_src(c)), i
        if i in CHANGED:
            assert rec['source_sha256'] != old['source_sha256'], i

    sys.path.insert(0, str(TESTS))
    import test_AI_core_untouched as ai
    assert ai.l0201_problems(nb) == []
    for idx in CHANGED + [17, 31, 32]:
        mut = copy.deepcopy(nb)
        c = mut['cells'][idx]
        c['source'].append('\n# x\n' if c['cell_type'] == 'code' else 'x')
        assert ai.l0201_problems(mut), ('source mutation not detected', idx)
    mut = copy.deepcopy(nb)
    mut['cells'][94].setdefault('metadata', {})['x'] = 1
    assert ai.l0201_problems(mut)
    mut = copy.deepcopy(nb)
    mut['metadata']['x'] = 1
    assert ai.l0201_problems(mut)
    mut = copy.deepcopy(nb)
    mut['cells'].pop()
    assert ai.l0201_problems(mut)

    pr = json.loads((TESTS / 'p106_registry.json').read_text(encoding='utf-8'))
    old_pr = json.loads(subprocess.check_output(['git', 'show', f'{BASE_G}:tests/p106_registry.json'], cwd=ROOT).decode('utf-8'))
    base06 = json.loads(subprocess.check_output(['git', 'show', '06d750a3:tests/p106_registry.json'], cwd=ROOT).decode('utf-8'))
    l02, old_l02, base_l02 = pr['lectures']['02'], old_pr['lectures']['02'], base06['lectures']['02']
    expected_changed = [2, 4, 5, 6, 7, 8, 9, 10, 12, 13, 16, 17, 18, 19, 21, 22, 23, 25, 28, 30, 32, 35, 37, 38, 40, 42, 44, 46, 47, 48, 49, 51, 54, 55, 56, 57, 58, 59, 62, 63, 64, 65, 66, 67, 73, 74, 75, 76, 77, 81, 82, 83, 84, 85, 87, 88, 91, 92, 93, 94, 98, 99, 101, 102, 103, 108, 112]
    assert set(expected_changed) <= set(l02['changed'])
    assert l02['after_cells'] == 128 and l02['only_removed'] == 45 and l02['before_cells'] == 173
    for i in range(128):
        assert l02['cells'][i]['sha256'] == _sha(_src(nb['cells'][i])), i
    for i in CHANGED:
        assert l02['cells'][i]['changed'] is True, i
        assert l02['cells'][i]['before_sha256'] == base_l02['cells'][i]['before_sha256'], i
        assert l02['cells'][i]['before_sha256'] == old_l02['cells'][i]['before_sha256'], i
        assert l02['cells'][i]['id'] == base_l02['cells'][i]['id'], i
        assert l02['cells'][i]['type'] == base_l02['cells'][i]['type'] == 'markdown', i
    for i in range(128):
        assert l02['cells'][i]['sha256'] == _sha(_src(nb['cells'][i])), i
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
    assert pr['reading']['all']['l02']['slides_sha256'] == pr['reading']['lectures']['l02']['slides_sha256']
    expected_nc = {k: v for k, v in old_pr['numcheck_before']['02'].items()
                   if k not in ('PPGmHecq2ujp', 'OUs12ravYdAN', 'vis30-02-t-0TbNDT6sd4LV', 'vis30-02-t-c102', 'vis30-02-t-c110', '0TbNDT6sd4LV', 'c102', 'iLnluVA0693_', 'c110')}
    assert len(expected_nc) == 12
    assert pr['numcheck_before']['02'] == expected_nc
    for k in ('PPGmHecq2ujp', 'OUs12ravYdAN', 'vis30-02-t-0TbNDT6sd4LV', 'vis30-02-t-c102', 'vis30-02-t-c110', '0TbNDT6sd4LV', 'c102', 'iLnluVA0693_', 'c110'):
        assert k not in pr['numcheck_before']['02'], k


# ---------------------------------------------------------------- INV-04

def test_l02_01g_04_build_and_headless(built_site):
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
        assert _wait(cdp, "document.querySelectorAll('.box[data-box=\"walkthrough\"]').length >= 13", 60)
        got = _evaluate(cdp, r"""(() => {
          const boxEls = Array.from(document.querySelectorAll('.box[data-box="walkthrough"]'));
          const boxes = boxEls.map(b => ({id: b.closest('.cell').id,
            label: b.querySelector('.box-label') ? b.querySelector('.box-label').textContent.trim() : null,
            paras: b.querySelectorAll('p:not(.box-label)').length}));
          const c98 = document.getElementById('cell-98');
          const d98 = c98 ? c98.querySelector('details.code-block') : null;
          if (d98) d98.open = true;
          const cellText = id => { const c = document.getElementById(id); return c ? c.innerText : ''; };
          return {boxes, codeBlocks: document.querySelectorAll('details.code-block').length,
            katex: document.querySelectorAll('.katex-display').length,
            overflow: Array.from(document.querySelectorAll('.katex-display')).map(e => ({id: e.closest('.cell') ? e.closest('.cell').id : '', over: e.scrollWidth > e.clientWidth + 1})).filter(x => x.over),
            tables: document.querySelectorAll('.cell table').length,
            pan: document.querySelectorAll('.frames-panel').length,
            ranges: document.querySelectorAll('input[type=range]').length,
            interactive: document.querySelectorAll('.cell-interactive').length,
            d98: !!d98, t98: c98 ? c98.innerText : '', summary98: d98 && d98.querySelector('summary') ? d98.querySelector('summary').innerText.trim() : null,
            text: document.body.innerText,
            t94: cellText('cell-94'), t99: cellText('cell-99'), t101: cellText('cell-101'), t103: cellText('cell-103')};
        })()""")
        urls = cdp.urls()
        bad_urls = [u for u in urls if '/api/' in u or u.startswith('ws://') or u.startswith('wss://') or 'server.json' in u]
        assert not [f for f in cdp.http_failures() if not f[1].endswith('/favicon.ico')], cdp.http_failures()
    ids = [b['id'] for b in got['boxes']]
    assert {'cell-19', 'cell-23', 'cell-40', 'cell-44', 'cell-49', 'cell-59', 'cell-67', 'cell-77', 'cell-85', 'cell-88', 'cell-93', 'cell-99', 'cell-103'} <= set(ids) and len(got['boxes']) >= 13, got['boxes']
    assert all(b['label'] == 'Что показывает вывод' for b in got['boxes'])
    by_id = {b['id']: b for b in got['boxes']}
    for b in got['boxes']:
        assert b['paras'] == 1, b
    assert got['codeBlocks'] == 21 and got['katex'] == 35
    assert {x['id'] for x in got['overflow']} == {'cell-32'}, got['overflow']
    assert got['tables'] == 5 and got['pan'] == 0 and got['ranges'] == 0 and got['interactive'] == 2
    assert got['d98'] and got['summary98'] and 'def plot_effects' in got['t98']
    assert 'Проверка корректности критерия' in got['text']
    for w in ('compare_groups', 'EffectResult', '217.08', 'истинная разница средних генератора — 92.70',
              'B14 сверка с лекцией: OK', 'data-drift', 'равномерно на', 'точку'):
        assert w in got['text'], w
    for key, bad in (('t94', 'занятие 01'), ('t94', 'занятие 05'), ('t94', 'позже в курсе'),
                     ('t94', 'раздел «Несоблюдение'), ('t101', 'Проверка корректности критерия')):
        assert bad not in got[key], (key, bad)
    assert bad_urls == [], bad_urls


# ---------------------------------------------------------------- INV-05

def test_l02_01g_05_boundaries_and_reports():
    out = subprocess.check_output(['git', 'diff', '--name-only', MAIN_HTC, '--', 'env', 'practice-kit', 'figures',
                                   'assets', 'tests/test_L01_04.py', 'tests/test_L01_09.py', 'tests/l0104_registry.json',
                                   'tests/test_P1_06.py', 'tests/test_P1_04_lecture.py',
                                                                      'README.md'], cwd=ROOT).decode().splitlines()
    # PLAN-REG-2/3 в main после интеграции L02-01z законно изменил эти два не-L02 файла;
    # иных изменений в защищаемых зонах быть не должно (L02-01z, приёмка 2027-01-02).
    assert set(out) <= {'env/schema_convert.py', 'practice-kit/kit/export.py'}, out
    touched = subprocess.check_output(['git', 'diff', '--name-only', MAIN_HTC, '--',
                                       '1. Дизайн и анализ экспериментов'], cwd=ROOT).decode().splitlines()
    # PLAN-REG-2/3 в main также законно изменил bank-документы; лекция 02 — единственная
    # изменённая лекция, иных файлов в доменной папке нет (L02-01z, приёмка 2027-01-02).
    assert set(touched) == {REL, '1. Дизайн и анализ экспериментов/bank/05a-p5-clusters.md',
                            '1. Дизайн и анализ экспериментов/bank/05b-p6-bayes.md',
                            '1. Дизайн и анализ экспериментов/bank/index.md'}, touched
    assert (ROOT / 'reports' / 'coder-L02-01g.md').exists()
