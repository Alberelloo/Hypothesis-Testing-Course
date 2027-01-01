# -*- coding: utf-8 -*-
"""L02-01a — слой STYLE-01 для лекции 02: вступление и ключевая идея РКИ (specs/L02-01a.md v1.0)."""
from __future__ import annotations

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
BASE_REV = '06d750a3'
CHANGED = [2, 4, 5, 6, 7]
PROTECTED = (17, 31, 32)

T2 = ('Сегодня разберём A/B-тестирование — рандомизированный контролируемый эксперимент (РКИ). '
      'Он позволяет отделить эффект изменения от различий между пользователями и понять, что именно '
      'вызвало изменение продукта.')
T4 = '''Когда мы проверяем гипотезу, идеальным исходом было бы сравнить две точные копии мира:
1. В одной вселенной вводим изменение и собираем результаты.
2. В другой ничего не меняем и собираем результаты так же.
3. Разница между результатами — точная оценка эффекта изменения.

Точных копий у нас нет, поэтому сравниваем группы, случайно собранные из одной популяции.'''
T5 = '''**Рандомизированный эксперимент и почему ему можно верить**

- Точных копий мира нет, поэтому группы случайно собирают из одной популяции.
- Рандомизированное контролируемое испытание (РКИ) — форма эксперимента, в которой участников случайно распределяют по группам; A/B-тест — его частный случай.
- Примеры изменений: две версии страницы, два алгоритма выдачи товаров, разные подходы к ценообразованию.
- Без рандомизации эффект изменения не отделить от различий между пользователями.'''
T6 = '''### Ключевая идея РКИ

- Участников случайно распределяют по группам, получающим разные воздействия.
- Рандомизация даёт статистический контроль над известными и неизвестными факторами, которые могут влиять на результат.
- Пользователи различаются по покупательской способности, предпочтениям и активности; без рандомизации эффект нового дизайна кнопки нельзя отделить от состава групп.
- В наблюдательном исследовании результат искажают смешивающие факторы: видна корреляция, а не причинно-следственная связь.
- Благодаря рандомизации единственное систематическое различие групп — наличие или отсутствие воздействия; она распределяет и известные, и неизвестные различия случайно.'''
T7 = '''### Почему РКИ — золотой стандарт

- Рандомизация снижает смещение выбора (selection bias) и распределения (allocation bias), балансируя известные и неизвестные прогностические факторы.
- РКИ устанавливает причинно-следственную связь, а не только корреляцию: в наблюдательном исследовании результат искажают смешивающие факторы.
- Пользователи обычно не знают об участии; аналитики не ослеплены, поэтому метрики, гипотезу и правило остановки фиксируют до запуска.
- Ограничения:
  - время и затраты: тест длится недели, редкие события требуют больших выборок;
  - конфликт интересов и публикационное смещение;
  - внешняя валидность: результаты сегмента могут не переноситься на другую аудиторию;
  - сетевые эффекты и «загрязнение» контрольной группы.
- Откуда взялась идея «золотого стандарта» — в справке ниже.'''
TARGETS = {2: T2, 4: T4, 5: T5, 6: T6, 7: T7}


def _nb():
    return json.loads(NB.read_text(encoding='utf-8'))


def _base_nb():
    raw = subprocess.check_output(['git', 'show', BASE_REV + ':' + REL], cwd=ROOT)
    return json.loads(raw.decode('utf-8'))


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
    return [m.group(1) for m in re.finditer(r'^#{1,6} (.+)$', text, re.M)]


# ---------------------------------------------------------------- INV-01

def test_l02_01a_01_structure_protected_anchors():
    nb, base = _nb(), _base_nb()
    cells, bcells = nb['cells'], base['cells']
    assert len(cells) == len(bcells) == 128
    assert {k: v for k, v in nb.items() if k != 'cells'} == {k: v for k, v in base.items() if k != 'cells'}
    changed = [i for i, (b, c) in enumerate(zip(bcells, cells)) if _src(b) != _src(c)]
    assert set(CHANGED) <= set(changed), changed
    for i, (b, c) in enumerate(zip(bcells, cells)):
        assert _cid(b) == _cid(c), i
        assert b['cell_type'] == c['cell_type'], i
        assert (b.get('metadata') or {}) == (c.get('metadata') or {}), i
        assert c.get('outputs') == b.get('outputs'), ('outputs changed', i)
        assert c.get('execution_count') == b.get('execution_count'), ('execution_count changed', i)
    assert all(cells[i]['cell_type'] == 'markdown' for i in CHANGED)

    sys.path.insert(0, str(TESTS))
    import test_AI_core_untouched as ai
    for i in (17, 32):
        ident = _cid(cells[i])
        assert ai.P107_CELLS[('02', ident)] == _sha(_src(cells[i])), ident
    for i in PROTECTED:
        for k in set(cells[i]) | set(bcells[i]):
            if k != 'source':
                assert cells[i].get(k) == bcells[i].get(k), (i, k)
    assert _sha(_src(cells[31])) == '3ef0b6bfd76b93280b421e89c537431b5375fc48b592a05e69530a77423c0ba7'
    assert _sha(_src(cells[32])) == '9553a1f731b135db85469ff9e729da68ca163b2d1b9454a51e0b95488dd284ae'
    assert _cid(cells[17]) == 'PsZii5EdGQID'
    assert _cid(cells[31]) == 'gM_Ap0KwRdda'
    assert _cid(cells[32]) == 'l02-delta-method'

    refs = tomllib.loads((ROOT / 'practice-kit/kit/refs.toml').read_text(encoding='utf-8'))['refs']
    texts = [_src(c) for c in cells]
    refs02 = [ref for ref in refs.values() if ref['lecture'] == '02']
    assert len(refs02) == 6, [r['heading'] for r in refs02]
    for ref in refs02:
        heading = ref['heading']
        occurrences = sum(1 for t in texts for ln in _atx(t) if ln == heading)
        assert occurrences == 1, (heading, occurrences)
    for i in PROTECTED:
        assert _src(cells[i]) == _src(bcells[i]) or i in (17, 32)


# ---------------------------------------------------------------- INV-02

def test_l02_01a_02_exact_texts_bullets_and_negatives():
    cells, base = _nb()['cells'], _base_nb()['cells']
    for i in CHANGED:
        got = _src(cells[i]).replace('\r\n', '\n').strip('\n')
        assert got == TARGETS[i], (i, got)
    assert '**Что показывает вывод.**' not in '\n'.join(_src(cells[i]) for i in CHANGED)
    assert len(_src(cells[2])) <= 260
    for bad in ('золотым ключом', 'маркетинговых', 'нашего домена', 'фундаменте'):
        assert bad not in _src(cells[2]), bad

    def top_bullets(text, indent=''):
        return [ln for ln in text.split('\n') if re.match(r'^' + indent + r'- ', ln)]
    assert len(top_bullets(_src(cells[5]))) == 4
    assert len(top_bullets(_src(cells[6]))) == 5
    assert len(top_bullets(_src(cells[7]))) == 5
    assert len([ln for ln in _src(cells[7]).split('\n') if re.match(r'^  - ', ln)]) == 4
    assert _src(cells[5]).startswith('**Рандомизированный эксперимент и почему ему можно верить**\n\n')
    assert '### Ключевая идея РКИ' in _src(cells[6]) and '### Почему РКИ — золотой стандарт' in _src(cells[7])
    for i in (6, 7):
        assert _atx(_src(cells[i])) == [ln[4:] for ln in _src(cells[i]).split('\n') if ln.startswith('### ')][0:1]
    assert 'Без рандомизации эффект нового дизайна кнопки не отделить от того, что пользователи' not in _src(cells[5])
    assert 'Рандомизация распределяет' not in _src(cells[6])
    assert 'Без рандомизации эффект нового дизайна кнопки не отделить от того, что пользователи' not in _src(cells[6])
    for i in CHANGED:
        assert '$' not in _src(cells[i]), i
    # L02-01b: владение остальными ячейками переходит к тестам слоёв и l0201_registry (цикл равенства base удалён).


# ---------------------------------------------------------------- INV-03

def test_l02_01a_03_registries_and_guards():
    nb = _nb()
    reg = json.loads((TESTS / 'l0201_registry.json').read_text(encoding='utf-8'))
    assert reg['lesson'] == '02' and len(reg['cells']) == 128 and reg['ported_outputs'] == {}
    assert reg['notebook_meta_sha256'] == _sha(_canon({k: v for k, v in nb.items() if k != 'cells'}))
    for i, (c, rec) in enumerate(zip(nb['cells'], reg['cells'])):
        assert rec['id'] == _cid(c), i
        assert rec['type'] == c['cell_type'], i
        assert rec['source_sha256'] == _sha(_src(c)), i
        assert rec['metadata_sha256'] == _sha(_canon(c.get('metadata') or {})), i

    sys.path.insert(0, str(TESTS))
    import test_AI_core_untouched as ai
    assert ai.l0201_problems(nb) == []
    import copy
    for idx in (2, 4, 17, 31, 32, 54):
        mut = copy.deepcopy(nb)
        mut['cells'][idx]['source'] = _src(mut['cells'][idx]) + ('x' if mut['cells'][idx]['cell_type'] == 'markdown' else '\n# x\n')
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
    l02 = pr['lectures']['02']
    assert l02['after_cells'] == 128 and l02['only_removed'] == 45 and l02['before_cells'] == 173
    assert set([2, 4, 5, 6, 7, 17, 18, 22, 32, 35, 42, 48, 58, 66, 76, 84, 87, 92, 98, 102, 108, 112]) <= set(l02['changed'])
    base_pr = json.loads(subprocess.check_output(['git', 'show', f'{BASE_REV}:tests/p106_registry.json'], cwd=ROOT).decode('utf-8'))
    base_l02 = base_pr['lectures']['02']
    for i in CHANGED:
        assert l02['cells'][i]['sha256'] == _sha(_src(nb['cells'][i])), i
        assert l02['cells'][i]['changed'] is True, i
        assert l02['cells'][i]['before_sha256'] == base_l02['cells'][i]['before_sha256'], i
        assert l02['cells'][i]['id'] == base_l02['cells'][i]['id'], i
        assert l02['cells'][i]['type'] == base_l02['cells'][i]['type'] == 'markdown', i
    for i in (17, 18, 22, 32, 35, 42, 48, 58, 66, 76, 84, 87, 92, 98, 102, 108, 112):
        assert l02['cells'][i]['changed'] is True, i
    assert pr['reading']['total_visible'] == base_pr['reading']['total_visible'] == 1753
    assert pr['reading']['total_slides'] == base_pr['reading']['total_slides'] == 503
    assert pr['reading']['lectures']['l02']['visible'] == 128 and pr['reading']['lectures']['l02']['slides'] == 30
    assert pr['reading']['all']['l02'] == pr['reading']['lectures']['l02'] or \
        {k: pr['reading']['all']['l02'][k] for k in ('visible', 'slides', 'visible_sha256', 'slides_sha256')} == \
        {k: pr['reading']['lectures']['l02'][k] for k in ('visible', 'slides', 'visible_sha256', 'slides_sha256')}
    assert pr['reading']['lectures']['l02']['visible_sha256'] != base_pr['reading']['lectures']['l02']['visible_sha256']
    expected_nc = {k: v for k, v in base_pr['numcheck_before']['02'].items()
                   if k not in ('PPGmHecq2ujp', 'OUs12ravYdAN', 'vis30-02-t-0TbNDT6sd4LV', 'vis30-02-t-c102', 'vis30-02-t-c110', '0TbNDT6sd4LV', 'c102', 'iLnluVA0693_', 'c110')}
    assert pr['numcheck_before']['02'] == expected_nc
    env01 = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    for rx in (r'^specs/L02-01.*\.md$', r'^tests/test_L02_01.*\.py$', r'^reports/.*L02-01.*\.md$',
               r'^reports/cycles/L02-01.*\.json$', r'^tests/l0201_registry\.json$'):
        assert rx in env01, rx


# ---------------------------------------------------------------- INV-04

def test_l02_01a_04_build_and_headless(built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    assert 'slides 503' in built_site.proc.stdout
    data_dir = built_site.out / 'env' / 'data'
    d = json.loads((data_dir / 'l02.json').read_text(encoding='utf-8'))
    assert len(d['cells']) == 128 and len(d['slides']) == 30
    assert not any('frames' in c for c in d['cells'])
    # L02-01a: чтение зарегистрировано по фактическому l02.json — visible sha по source+'\0',
    # slides sha по канонизированному списку слайдов; оба значения сверяются с p106_registry.
    pr = json.loads((TESTS / 'p106_registry.json').read_text(encoding='utf-8'))
    expected = pr['reading']['lectures']['l02']
    vh = hashlib.sha256()
    for c in d['cells']:
        vh.update(c['source'].encode('utf-8') + b'\x00')
    assert vh.hexdigest() == expected['visible_sha256'] == pr['reading']['all']['l02']['visible_sha256']
    assert hashlib.sha256(_canon(d['slides']).encode('utf-8')).hexdigest() == expected['slides_sha256']
    assert pr['reading']['all']['l02']['slides_sha256'] == expected['slides_sha256']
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
          return {
            cells: document.querySelectorAll('.cell').length,
            codeCells: document.querySelectorAll('.cell-code').length,
            interactiveCells: document.querySelectorAll('.cell-interactive').length,
            codeBlocks: document.querySelectorAll('details.code-block').length,
            katex: document.querySelectorAll('.katex-display').length,
            overflow: Array.from(document.querySelectorAll('.katex-display')).map(e => ({id: e.closest('.cell') ? e.closest('.cell').id : '', over: e.scrollWidth > e.clientWidth + 1, sw: e.scrollWidth, cw: e.clientWidth})).filter(x => x.over),
            tables: document.querySelectorAll('.cell table').length,
            boxes: document.querySelectorAll('.box[data-box="walkthrough"]').length,
            boxIds: Array.from(document.querySelectorAll('.box[data-box="walkthrough"]')).map(b => b.closest('.cell').id),
            pan: document.querySelectorAll('.frames-panel').length,
            ranges: document.querySelectorAll('input[type=range]').length,
            text: t,
          };
        })()""")
        urls = cdp.urls()
        bad_urls = [u for u in urls if '/api/' in u or u.startswith('ws://') or u.startswith('wss://') or 'server.json' in u]
        assert not [f for f in cdp.http_failures() if not f[1].endswith('/favicon.ico')], cdp.http_failures()
    assert 100 <= got['cells'] <= 128  # чтение опускает пустые md-ячейки; структурно в l02.json 128
    # В l02.json 23 code-ячейки; в чтении b14-функции сгруппированы, а 42/48 — интерактивные (cell-code + cell-interactive).
    assert sum(1 for c in d['cells'] if c['type'] == 'code') == 23
    assert got['codeCells'] == 20 and got['interactiveCells'] == 2 and got['codeBlocks'] == 21, got
    assert got['katex'] == 35, got['katex']
    assert {x['id'] for x in got['overflow']} == {'cell-32'}, got['overflow']
    assert got['tables'] == 5, got['tables']
    assert got['boxes'] >= 1 and 'cell-99' in got['boxIds'], got['boxIds']
    assert got['pan'] == 0 and got['ranges'] == 0
    for w in ('Он позволяет отделить эффект изменения от различий между пользователями',
              'Когда мы проверяем гипотезу, идеальным исходом было бы сравнить две точные копии мира',
              'Точных копий мира нет, поэтому группы случайно собирают из одной популяции',
              'Участников случайно распределяют по группам, получающим разные воздействия',
              'Рандомизация снижает смещение выбора (selection bias)'):
        assert w in got['text'], w
    for bad in ('золотым ключом к успеху', 'фундаменте любого серьезного продуктового развития',
                'маркетинговых экспериментов', 'как мы чаще называем его в нашем домене'):
        assert bad not in got['text'], bad
    assert bad_urls == [], bad_urls


# ---------------------------------------------------------------- INV-05

def test_l02_01a_05_boundaries():
    out = subprocess.check_output(['git', 'diff', '--name-only', MAIN_HTC, '--', 'env', 'practice-kit', 'figures',
                                   'assets', 'tests/test_L01_04.py', 'tests/test_L01_09.py', 'tests/l0104_registry.json',
                                   'tests/test_P1_06.py'], cwd=ROOT).decode('utf-8').splitlines()
    # PLAN-REG-2/3 в main после интеграции L02-01z законно изменил эти два не-L02 файла;
    # иных изменений в защищаемых зонах быть не должно (L02-01z, приёмка 2027-01-02).
    assert set(out) <= {'env/schema_convert.py', 'practice-kit/kit/export.py'}, out
    touched = subprocess.check_output(['git', 'diff', '--name-only', MAIN_HTC, '--',
                                       '1. Дизайн и анализ экспериментов'], cwd=ROOT).decode('utf-8').splitlines()
    # PLAN-REG-2/3 в main также законно изменил bank-документы; лекция 02 — единственная
    # изменённая лекция, иных файлов в доменной папке нет (L02-01z, приёмка 2027-01-02).
    assert set(touched) == {REL, '1. Дизайн и анализ экспериментов/bank/05a-p5-clusters.md',
                            '1. Дизайн и анализ экспериментов/bank/05b-p6-bayes.md',
                            '1. Дизайн и анализ экспериментов/bank/index.md'}, touched
    assert (ROOT / 'reports' / 'coder-L02-01a.md').exists()
