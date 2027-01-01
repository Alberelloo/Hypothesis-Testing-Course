# -*- coding: utf-8 -*-
"""L02-01b — слой STYLE-01 для лекции 02: ограничения, справка, пайплайн, виды тестов (specs/L02-01b.md v1.0)."""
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
BASE_REV = '9c7b7b1e'
CHANGED = [8, 9, 10, 12, 13, 16]
PROTECTED = (17, 31, 32)

T9 = '''**Почему РКИ превосходит наблюдательные исследования**

В наблюдательном исследовании мы не вмешиваемся в происходящее и видим корреляцию. Результат могут искажать смешивающие факторы (confounding variables): например, пользователи с «трендовыми» товарами чаще покупают просто потому, что они активнее.

В A/B-тесте мы сами создаём различие:
1. Случайно делим пользователей на контрольную (А) и экспериментальную (Б) группы.
2. Группа А видит стандартный интерфейс, группа Б — новый баннер.
3. Сравниваем ключевую метрику, например конверсию в покупку.

Рандомизация распределяет известные и неизвестные различия между группами случайно. Поэтому единственное систематическое различие — наличие баннера, и статистически значимое изменение конверсии можно связать с ним. Это и есть «золотой стандарт» причинного вывода.'''
T10 = '''**Ограничения на практике**

- **Время и затраты.** A/B-тест обычно длится недели; редкие события требуют больших выборок. Долгий тест означает упущенные возможности и устаревание гипотезы.
- **Конфликт интересов.** Спонсор или команда, сделавшая фичу, заинтересованы в положительном результате. Это ведёт к публикационному смещению, подгонке теста или ранней остановке; поэтому план анализа фиксируют заранее.
- **Этические дилеммы.** Пользователи могут не знать об эксперименте. Если новая функция рискует ухудшить опыт или привести к финансовым потерям, часть аудитории подвергается риску; явно вредный тест приходится остановить досрочно.
- **Внешняя валидность.** Объяснительные РКИ проверяют эффективность в идеальных условиях, прагматические — в повседневной практике, но это усложняет дизайн. Результат на одном сегменте может не перенестись на другой.
- **Методологические ограничения.** Не все вопросы можно решить РКИ; средний эффект не показывает внутригрупповую изменчивость — одни пользователи реагируют иначе, чем другие.
- **Сетевые эффекты и загрязнение.** Изменение для одной группы может косвенно повлиять на контроль: например, новый алгоритм ранжирования меняет поведение продавцов и цены. Чистое разделение нарушается, интерпретация усложняется.

РКИ остаются надёжным инструментом причинного вывода, если учитывать эти ограничения при дизайне и интерпретации.'''
T12 = '''- **Гипотеза:** контекст, вносимое изменение, целевая аудитория, ожидаемый эффект.
- **Дизайн:** метод тестирования, метрики, статистический критерий, ошибка I рода, ошибка II рода, MDE, размер выборки и длительность.
- **Сбор данных:** рандомизация и сокрытие распределения; единообразие воздействия (treatment fidelity); контроль пропусков, отсева и мешающих переменных.
- **Анализ:** предобработка данных и расчёт метрик.
- **Решение:** проверить результат с учётом заложенных ошибок, отвергнуть или не отвергнуть гипотезу, внедрить изменение или отказаться.
- **Роли:** продуктовая команда формулирует гипотезы, аналитическая — дизайн и расчёт выборки, разработка — сплиттер и интеграцию.
- **Итерация:** результаты анализа возвращаются продуктовой команде, цикл повторяется.'''
T13 = '''Тестирование гипотезы проходит семь этапов. Пример гипотезы: показ чистой цены продавца в динамике уменьшит неоправданное завышение цены и повысит конверсию в заказ.

1. **Гипотеза.** Сформулировать проверяемое предположение: контекст, вносимое изменение, целевая аудитория, ожидаемый эффект.
2. **Дизайн.** Выбрать метод тестирования, метрики, статистический критерий, ошибки I и II рода, MDE, размер выборки и длительность.
3. **Сбор данных.** Провести рандомизацию и сокрытие распределения, обеспечить единообразие воздействия (treatment fidelity), контролировать пропуски, отсев и мешающие переменные.
4. **Анализ.** Предобработать данные и рассчитать метрики.
5. **Итоги.** Проверить результат с учётом заложенных ошибок и подготовить отчёт с метриками групп и выводом критерия.
6. **Решение по гипотезе.** Отвергнуть или не отвергнуть нулевую гипотезу на заданном уровне значимости.
7. **Внедрение.** Внедрить изменение или отказаться от него и пересмотреть подход.

**Роли и цикл.** Продуктовая команда формулирует гипотезы; аналитическая — переводит их в измеримые параметры, проектирует дизайн, считает выборку и анализирует; разработка — реализует сплиттер, сбор данных и интеграцию. Результаты анализа возвращаются продуктовой команде, цикл повторяется.'''
T16 = '### Цель тестирования'
T8_LINE = '*   Внешние классификации приведены по источникам из README; в курсе не проверяются.\n'


def _nb():
    return json.loads(NB.read_text(encoding='utf-8'))


def _base_nb():
    return json.loads(subprocess.check_output(['git', 'show', f'{BASE_REV}:{REL}'], cwd=ROOT).decode('utf-8'))


def _src(c):
    s = c.get('source', '')
    return ''.join(s) if isinstance(s, list) else s


def _cid(c):
    return c.get('id') or (c.get('metadata') or {}).get('id')


def _sha(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def _canon(o):
    return json.dumps(o, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def _atx(text):
    return [m.group(1) for m in re.finditer(r'^#{1,6} (.+?)\s*$', text, re.M)]


# ---------------------------------------------------------------- INV-01

def test_l02_01b_01_structure_and_protected():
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
    code = [c for c in cells if c['cell_type'] == 'code']
    assert len(code) == 23
    assert [i for i, c in enumerate(cells) if c['cell_type'] == 'code' and 'interact(' in _src(c)] == [42, 48]
    for i in PROTECTED:
        assert _src(cells[i]) == _src(bcells[i]), i
    sys.path.insert(0, str(TESTS))
    import test_AI_core_untouched as ai
    for i in (17, 32):
        assert ai.P107_CELLS[('02', _cid(cells[i]))] == _sha(_src(cells[i])), i
    assert _sha(_src(cells[31])) == '3ef0b6bfd76b93280b421e89c537431b5375fc48b592a05e69530a77423c0ba7'
    assert _sha(_src(cells[32])) == '9553a1f731b135db85469ff9e729da68ca163b2d1b9454a51e0b95488dd284ae'
    assert _cid(cells[17]) == 'PsZii5EdGQID' and _cid(cells[31]) == 'gM_Ap0KwRdda' and _cid(cells[32]) == 'l02-delta-method'
    refs = tomllib.loads((ROOT / 'practice-kit/kit/refs.toml').read_text(encoding='utf-8'))['refs']
    texts = [_src(c) for c in cells]
    for ref in refs.values():
        if ref['lecture'] == '02':
            assert sum(1 for t in texts for ln in _atx(t) if ln == ref['heading']) == 1, ref['heading']


# ---------------------------------------------------------------- INV-02

def test_l02_01b_02_texts_asset_negatives_and_lengths():
    nb, base = _nb(), _base_nb()
    cells, bcells = nb['cells'], base['cells']
    # [8] = base c6 минус ровно одна строка мета-хвоста
    b8 = _src(bcells[8])
    assert T8_LINE in b8
    assert _src(cells[8]) == b8.replace(T8_LINE, '', 1)
    s8 = _src(cells[8])
    assert s8.count('<details>') == 1 and s8.count('</details>') == 1
    assert s8.count('<summary>') == 1 and s8.count('</summary>') == 1
    assert 'README' not in s8 and 'в курсе не проверяются' not in s8
    img = '![Пирамида иерархии доказательности: от описаний отдельных случаев внизу к метаанализам и систематическим обзорам наверху](assets/l02_evidence_pyramid.png)'
    assert img in s8
    assert len([ln for ln in s8.split('\n') if ln.startswith('*   ')]) == 3
    for w in ('1995', '2009', '2011', 'Guyatt и Sackett', 'Оксфордский центр', 'GRADE'):
        assert w in s8, w

    for i, target in ((9, T9), (10, T10), (12, T12), (13, T13)):
        assert _src(cells[i]).strip('\n') == target, i
    assert _src(cells[16]) == T16
    for i in (11, 14, 15):
        assert _src(cells[i]) == _src(bcells[i]), i
    assert _src(cells[9]).startswith('**Почему РКИ превосходит наблюдательные исследования**\n\n')
    assert _src(cells[10]).startswith('**Ограничения на практике**\n\n')
    assert len([ln for ln in _src(cells[10]).split('\n') if ln.startswith('- **')]) == 6
    assert len([ln for ln in _src(cells[9]).split('\n') if re.match(r'^\d+\. ', ln)]) == 3
    assert len([ln for ln in _src(cells[13]).split('\n') if re.match(r'^\d+\. \*\*', ln)]) == 7
    assert len([ln for ln in _src(cells[12]).split('\n') if ln.startswith('- **')]) == 7

    for bad in ('Несмотря на то, что некоторые исследования 2000-х', 'убедительные доказательства того, что изучаемое воздействие вызывает эффект', 'observational studies'):
        assert bad not in _src(cells[9]), bad
    for bad in ('Проведение РКИ может быть дорогим и трудоёмким', 'В A/B-тестах пользователи обычно вообще не знают об эксперименте, поэтому ответственность целиком лежит на команде', 'В сложных экосистемах'):
        assert bad not in _src(cells[10]), bad
    s13 = _src(cells[13])
    for bad in ('```', 'СПП', 'кошелька', '5%', '20%', '+1%', 'После формулировки гипотезы разрабатывается дизайн исследования'):
        assert bad not in s13, bad
    for i in (9, 10, 12, 13, 16):
        assert '$' not in _src(cells[i]), i
        assert not re.search(r'\d+[.,]\d+|\d+\s*%', _src(cells[i])), i
    assert len(_src(cells[9])) <= 1100 and len(_src(cells[10])) <= 2300
    assert len(_src(cells[13])) <= 2300 and len(_src(cells[12])) <= 900


# ---------------------------------------------------------------- INV-03

def test_l02_01b_03_registries_and_guards():
    nb = _nb()
    base = _base_nb()
    reg = json.loads((TESTS / 'l0201_registry.json').read_text(encoding='utf-8'))
    old_reg = json.loads(subprocess.check_output(['git', 'show', f'{BASE_REV}:tests/l0201_registry.json'], cwd=ROOT).decode('utf-8'))
    assert reg['lesson'] == '02' and len(reg['cells']) == 128 and reg['ported_outputs'] == {}
    assert reg['notebook_meta_sha256'] == old_reg['notebook_meta_sha256']
    assert reg['notebook_meta_sha256'] == _sha(_canon({k: v for k, v in nb.items() if k != 'cells'}))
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
    for idx in (8, 9, 10, 12, 13, 16, 17, 31, 32):
        mut = copy.deepcopy(nb)
        c = mut['cells'][idx]
        if c['cell_type'] == 'code':
            c['source'].append('\n# x\n')
        else:
            c['source'].append('x')
        assert ai.l0201_problems(mut), ('source mutation not detected', idx)
    mut = copy.deepcopy(nb)
    mut['cells'][9].setdefault('metadata', {})['x'] = 1
    assert ai.l0201_problems(mut)
    mut = copy.deepcopy(nb)
    mut['metadata']['x'] = 1
    assert ai.l0201_problems(mut)
    mut = copy.deepcopy(nb)
    mut['cells'].pop()
    assert ai.l0201_problems(mut)

    pr = json.loads((TESTS / 'p106_registry.json').read_text(encoding='utf-8'))
    old_pr = json.loads(subprocess.check_output(['git', 'show', f'{BASE_REV}:tests/p106_registry.json'], cwd=ROOT).decode('utf-8'))
    base06 = json.loads(subprocess.check_output(['git', 'show', '06d750a3:tests/p106_registry.json'], cwd=ROOT).decode('utf-8'))
    l02, old_l02, base_l02 = pr['lectures']['02'], old_pr['lectures']['02'], base06['lectures']['02']
    expected_changed = [2, 4, 5, 6, 7, 8, 9, 10, 12, 13, 16, 17, 18, 22, 32, 35, 42, 48, 58, 66, 76, 84, 87, 92, 98, 102, 108, 112]
    assert set(expected_changed) <= set(l02['changed'])
    assert l02['after_cells'] == 128 and l02['only_removed'] == 45 and l02['before_cells'] == 173
    for i in CHANGED:
        assert l02['cells'][i]['sha256'] == _sha(_src(nb['cells'][i])), i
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
    assert vis != old_pr['reading']['lectures']['l02']['visible_sha256']
    for a, b in zip((pr['reading']['lectures']['l02'], pr['reading']['all']['l02']),
                    (pr['reading']['lectures']['l02'], pr['reading']['all']['l02'])):
        assert a['visible'] == 128 and a['slides'] == 30
        assert a['visible_sha256'] == vis
        assert a['slides_sha256'] == pr['reading']['lectures']['l02']['slides_sha256']
    expected_nc = {k: v for k, v in old_pr['numcheck_before']['02'].items()
                   if k not in ('PPGmHecq2ujp', 'OUs12ravYdAN', 'vis30-02-t-0TbNDT6sd4LV', 'vis30-02-t-c102', 'vis30-02-t-c110', '0TbNDT6sd4LV', 'c102', 'iLnluVA0693_', 'c110')}
    assert pr['numcheck_before']['02'] == expected_nc
    env01 = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    assert r'^tests/l0201_registry\.json$' in env01 and r'^tests/test_L02_01.*\.py$' in env01
    # стражи, защищающие protected 17/31/32, не менялись в этом слое
    diff_guards = subprocess.check_output(['git', 'diff', '--name-only', BASE_REV, '--', 'tests/test_AI_core_untouched.py',
                                           'tests/test_P1_04_lecture.py', 'tests/test_P1_05_lecture.py', 'tests/test_P1_07_lecture.py'], cwd=ROOT).decode().splitlines()
    assert diff_guards == [], diff_guards


# ---------------------------------------------------------------- INV-04

def test_l02_01b_04_build_and_headless(built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    assert 'slides 503' in built_site.proc.stdout
    data_dir = built_site.out / 'env' / 'data'
    d = json.loads((data_dir / 'l02.json').read_text(encoding='utf-8'))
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
        got = _evaluate(cdp, r"""(() => {
          const t = document.body.innerText;
          const c8 = document.getElementById('cell-8');
          const det = c8 ? c8.querySelector('details') : null;
          const img = c8 ? c8.querySelector('img') : null;
          return {
            codeBlocks: document.querySelectorAll('details.code-block').length,
            katex: document.querySelectorAll('.katex-display').length,
            overflow: Array.from(document.querySelectorAll('.katex-display')).map(e => ({id: e.closest('.cell') ? e.closest('.cell').id : '', over: e.scrollWidth > e.clientWidth + 1})).filter(x => x.over),
            tables: document.querySelectorAll('.cell table').length,
            boxes: document.querySelectorAll('.box[data-box="walkthrough"]').length,
            boxIds: Array.from(document.querySelectorAll('.box[data-box="walkthrough"]')).map(b => b.closest('.cell').id),
            pan: document.querySelectorAll('.frames-panel').length,
            ranges: document.querySelectorAll('input[type=range]').length,
            text: t,
            c8_details: !!det,
            c8_summary: det && det.querySelector('summary') ? det.querySelector('summary').textContent.trim() : null,
            c8_img_alt: img ? img.getAttribute('alt') : null,
            c8_img_src: img ? img.getAttribute('src') : null,
            c8_text: c8 ? c8.textContent : '',
            c23_text: document.getElementById('cell-23') ? '' : '',
          };
        })()""")
        urls = cdp.urls()
        bad_urls = [u for u in urls if '/api/' in u or u.startswith('ws://') or u.startswith('wss://') or 'server.json' in u]
        assert not [f for f in cdp.http_failures() if not f[1].endswith('/favicon.ico')], cdp.http_failures()
    assert got['codeBlocks'] == 21 and got['katex'] == 35
    assert {x['id'] for x in got['overflow']} == {'cell-32'}, got['overflow']
    assert got['tables'] == 5 and got['boxes'] >= 1 and 'cell-99' in got['boxIds']
    assert got['pan'] == 0 and got['ranges'] == 0
    for w in ('В A/B-тесте мы сами создаём различие', 'РКИ остаются надёжным инструментом причинного вывода',
              'результаты анализа возвращаются продуктовой команде, цикл повторяется',
              'Тестирование гипотезы проходит семь этапов', 'Рандомизация снижает смещение выбора'):
        assert w in got['text'], w
    for bad in ('Несмотря на то, что некоторые исследования 2000-х', 'Проведение РКИ может быть дорогим и трудоёмким',
                'В сложных экосистемах', 'После формулировки гипотезы разрабатывается дизайн исследования',
                'СПП', 'кошелька', 'Внешние классификации приведены по источникам из README'):
        assert bad not in got['text'], bad
    assert got['c8_details'] and got['c8_summary'] == 'Справка: иерархия доказательности (из доказательной медицины)'
    assert got['c8_img_alt'] == 'Пирамида иерархии доказательности: от описаний отдельных случаев внизу к метаанализам и систематическим обзорам наверху'
    assert got['c8_img_src'] and got['c8_img_src'].endswith('assets/l02_evidence_pyramid.png'), got['c8_img_src']
    assert 'README' not in got['c8_text'] and 'Guyatt и Sackett (1995)' in got['c8_text']
    assert bad_urls == [], bad_urls


# ---------------------------------------------------------------- INV-05

def test_l02_01b_05_boundaries_and_reports():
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
    assert (ROOT / 'reports' / 'coder-L02-01b.md').exists()
