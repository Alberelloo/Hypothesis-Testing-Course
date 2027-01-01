# -*- coding: utf-8 -*-
"""L02-01f — слой STYLE-01 для лекции 02: непараметрические критерии и бутстреп (specs/L02-01f.md v1.1)."""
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
BASE_F = 'fe6d4a1d'
CHANGED = [73, 74, 75, 77, 81, 82, 83, 85, 88, 91, 93]
PROTECTED = (17, 31, 32)
TARGETS = {73: '**Предпосылки $\\chi^2$-теста:**\n\n- **Независимость наблюдений:** каждая единица выборки входит в таблицу только один раз.\n- **Достаточный объём выборки:** ожидаемые частоты в ячейках не должны быть слишком малы (обычно ориентир $E_i \\ge 5$).\n- **Взаимоисключающие и исчерпывающие категории:** каждая наблюдаемая единица попадает ровно в одну категорию.', 74: '**Формулировки $\\chi^2$-критериев:**\n\n1. **Тест согласия (Goodness-of-Fit)**\n   - **Нулевая гипотеза ($H_0$):** наблюдаемое распределение совпадает с теоретическим (или с заданным распределением).\n   - **Альтернативная гипотеза ($H_1$):** наблюдаемое распределение отличается от теоретического.\n   - **Статистика:**\n$$\n\\chi^2 = \\sum_{i=1}^k \\frac{(O_i - E_i)^2}{E_i}\n$$\n   - $O_i$ — наблюдаемая частота в $i$-й категории;\n   - $E_i$ — ожидаемая теоретическая частота в $i$-й категории;\n   - $k$ — число категорий.\n   Степени свободы: $df=k-1-m$, где $m$ — число оценённых по данным параметров (если они не фиксированы заранее).\n\n2. **Тест независимости**\n   Рассматриваем таблицу $r \\times c$: строки — категории одного фактора, столбцы — другого.\n   - **Нулевая гипотеза ($H_0$):** признаки независимы: $P(\\text{row}_i, \\text{col}_j) = P(\\text{row}_i) \\times P(\\text{col}_j)$.\n   - **Альтернативная гипотеза ($H_1$):** признаки зависимы: $P(\\text{row}_i, \\text{col}_j) \\neq P(\\text{row}_i) \\times P(\\text{col}_j)$.\n   - **Статистика:**\n$$\n\\chi^2 =\n\\displaystyle \\sum_{i=1}^r \\sum_{j=1}^c \\frac{(O_{ij} - E_{ij})^2}{E_{ij}}\n$$\n   Степени свободы: $df=(r-1)(c-1)$.', 75: '**Критерий принятия решения:**\n\nРешение, отвергать ли $H_0$, основывается на сравнении $\\chi^2$-статистики с критическими значениями распределения $\\chi^2$ или на сравнении **p-value** с уровнем значимости $\\alpha$.\n\nМетод p-value:\n- **p-value** — вероятность получить наблюдаемые или более экстремальные результаты при верной $H_0$.\n- Если **p-value < $\\alpha$**, $H_0$ отвергается: различия статистически значимы на уровне $\\alpha$. Это не гарантия эффекта: при верной $H_0$ значимый результат появится с вероятностью $\\alpha$.\n- Если **p-value $\\ge \\alpha$**, $H_0$ не отвергается: статистически значимых различий нет, утверждать наличие эффекта нельзя.', 77: '**Что показывает вывод.** При сдвиге распределения по категориям $\\chi^2$-тест уверенно обнаруживает различие: справа кривая A/B почти сразу доходит до единицы. В A/A-сценарии линия идёт по диагонали — ошибка I рода контролируется.\n\nСлева — наблюдаемые частоты по категориям и ожидаемые при верной $H_0$ частоты (точки); в центре — те же данные в долях, где сдвиг распределения заметен. Справа — накопленные доли p-value для A/A и A/B. Пунктир между точками — только ориентир: категории дискретны, промежуточных значений нет.', 81: '**Предпосылки $U$-теста:**\n\n- **Независимость наблюдений** внутри и между группами.\n- **Сравнивать медианы** можно только при дополнительном предположении, что распределения отличаются лишь сдвигом и имеют одинаковую форму.\n- **Минимум порядкового уровня:** достаточно уметь упорядочить (ранжировать) все наблюдения.', 82: '**Формулировка $U$-теста:**\n\n- **Нулевая гипотеза ($H_0$):** значения групп стохастически не различаются: $P(T > C) + \\frac{1}{2}P(T = C) = \\frac{1}{2}$. Часто её записывают более сильно: распределения совпадают, $F_T = F_C$.\n- **Альтернативная гипотеза ($H_1$):** значения одной из групп склонны быть больше: $P(T > C) + \\frac{1}{2}P(T = C) \\neq \\frac{1}{2}$.\n- **$U$-статистика** считает, сколько пар «тест — контроль» упорядочены в пользу теста (совпадения считаются с весом $1/2$):\n$$\nU = \\sum_{i=1}^{N_T} \\sum_{j=1}^{N_C} \\left( \\mathbf{1}\\left[ T_i > C_j \\right] + \\tfrac{1}{2}\\mathbf{1}\\left[ T_i = C_j \\right] \\right)\n$$', 83: '**Критерий принятия решения:**\n\nРешение, отвергать ли $H_0$, основывается на сравнении $U$-статистики с критическими значениями её распределения при верной $H_0$ (при больших выборках она приближается нормальным распределением) или на сравнении **p-value** с уровнем значимости $\\alpha$.\n\nМетод p-value:\n- **p-value** — вероятность получить наблюдаемые или более экстремальные результаты при верной $H_0$.\n- Если **p-value < $\\alpha$**, $H_0$ отвергается: различия статистически значимы на уровне $\\alpha$. Это не гарантия эффекта: при верной $H_0$ значимый результат появится с вероятностью $\\alpha$.\n- Если **p-value $\\ge \\alpha$**, $H_0$ не отвергается: статистически значимых различий нет, утверждать наличие эффекта нельзя.', 85: '**Что показывает вывод.** В обоих сценариях A/A идёт по диагонали: $U$-тест удерживает ошибку I рода $\\alpha$. Мощность показана для двух условий: нормальные данные — сдвиг 2, $\\sigma=15$, 1 000 наблюдений в группе; экспоненциальные — сдвиг среднего с 10 до 10.5, 9 000 наблюдений. Хвост плотности левее нуля — артефакт сглаживания KDE.', 88: '**Что показывает вывод.** $U$-тест почти всегда находит различие: значения теста чаще оказываются больше значений контроля, хотя средние равны. Он реагирует на изменение формы распределения, а не среднего. Это не ошибка критерия: он проверяет другую гипотезу, но отчитываться таким тестом о росте среднего чека нельзя.', 91: 'Для метрик без готового критерия подходит бутстреп. Он почти универсален, но не всемогущ: плохо работает для экстремальных статистик и при очень тяжёлых хвостах.\n\n**Пайплайн бутстрепа:**\n\n1. **Ресэмплировать.** Много раз сделать подвыборки с возвращением из исходных данных.\n2. **Посчитать метрику.** В каждой подвыборке вычислить метрику, например разность средних.\n3. **Сделать вывод.** По полученным статистикам:\n   - построить доверительный интервал;\n   - вычислить p-value по группам, сдвинутым к $H_0$;\n   - решить, отвергать ли $H_0$.\n\nМетодологию и виды бутстрепа подробно рассматривали в [лекции 01](https://github.com/Alberelloo/Hypothesis-Testing-Course/tree/main/1.%20%D0%94%D0%B8%D0%B7%D0%B0%D0%B9%D0%BD%20%D0%B8%20%D0%B0%D0%BD%D0%B0%D0%BB%D0%B8%D0%B7%20%D1%8D%D0%BA%D1%81%D0%BF%D0%B5%D1%80%D0%B8%D0%BC%D0%B5%D0%BD%D1%82%D0%BE%D0%B2/01.%20%D0%A1%D1%82%D0%B0%D1%82%D0%B8%D1%81%D1%82%D0%B8%D0%BA%D0%B0%20%D0%B2%20Python.%20%D0%91%D1%83%D1%82%D1%81%D1%82%D1%80%D0%B0%D0%BF). Там же описан способ получить p-value: перед ресэмплированием группы сдвигаются к общему среднему, чтобы выполнялась $H_0$. Просто объединять группы нельзя: так проверяется равенство всего распределения, а не средних, и при разных дисперсиях ошибка первого рода сильно растёт.', 93: '**Что показывает вывод.** При $R=500$ и $R=300$ эмпирическая ошибка I рода $\\alpha$ отличается от 0.05, но оба значения лежат в полосе $0.05 \\pm 2\\cdot\\text{MCSE}$: $\\text{MCSE}=\\sqrt{0.05\\cdot0.95/R}\\approx0.0097$ при $R=500$ и $\\approx0.0126$ при $R=300$. По одной симуляции нельзя сказать, шум это или свойство бутстрепа; хвост плотности левее нуля — артефакт сглаживания KDE.'}


def _nb():
    return json.loads(NB.read_text(encoding='utf-8'))


def _base_nb():
    return json.loads(subprocess.check_output(['git', 'show', f'{BASE_F}:{REL}'], cwd=ROOT).decode('utf-8'))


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

def test_l02_01f_01_structure_and_protected():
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
    for i in (69, 70, 71, 72, 76, 78, 79, 80, 84, 86, 87, 89, 90, 92, 17, 31, 32, 18, 22):
        assert _src(cells[i]) == _src(bcells[i]), i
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
    assert '$\\chi^2$-тест' in _atx(_src(cells[71]))


# ---------------------------------------------------------------- INV-02

def test_l02_01f_02_texts_labels_formulas_boxes_pipeline():
    cells = _nb()['cells']
    for i, target in TARGETS.items():
        assert _src(cells[i]) == target, i
    heads = {73: '**Предпосылки $\\chi^2$-теста:**', 74: '**Формулировки $\\chi^2$-критериев:**',
             75: '**Критерий принятия решения:**', 81: '**Предпосылки $U$-теста:**',
             82: '**Формулировка $U$-теста:**', 83: '**Критерий принятия решения:**'}
    for i, h in heads.items():
        s = _src(cells[i])
        assert s.startswith(h + '\n\n'), (i, s[:70])
    for i in CHANGED:
        assert _atx(_src(cells[i])) == [], (i, _atx(_src(cells[i])))
    # display-счётчики [74]/[82]
    b74 = re.findall(r'\$\$(.*?)\$\$', _src(cells[74]), re.S)
    assert len(b74) == 2 and '\\chi^2 = \\sum_{i=1}^k' in b74[0] and '\\sum_{i=1}^r \\sum_{j=1}^c' in b74[1]
    b82 = re.findall(r'\$\$(.*?)\$\$', _src(cells[82]), re.S)
    assert len(b82) == 1 and 'U = \\sum_{i=1}^{N_T} \\sum_{j=1}^{N_C}' in b82[0]
    assert 'P(T > C)' in _src(cells[82]) and 'F_T = F_C' in _src(cells[82])
    # verdict-боксы [77]/[85]/[88]/[93] — по одному абзацу
    for i in (77, 85, 88, 93):
        s = _src(cells[i])
        assert s.startswith('**Что показывает вывод.** '), i
    assert len(_paras(_src(cells[77]))) == 2  # бокс + обычный абзац вне бокса (как в §2.4)
    for i in (85, 88, 93):
        assert len(_paras(_src(cells[i]))) == 1, (i, len(_paras(_src(cells[i]))))
    s77 = _src(cells[77])
    for w in ('A/A', 'ошибка I рода', 'сдвиге распределения по категориям', 'Пунктир'):
        assert w in s77, w
    s85 = _src(cells[85])
    for w in ('A/A', '\\alpha', 'нормальные данные', 'экспоненциальные', '2', '15', '1 000', '10.5', '9 000', 'KDE'):
        assert w in s85, w
    s88 = _src(cells[88])
    for w in ('формы распределения', 'среднего', 'среднего чека', 'не ошибка критерия'):
        assert w in s88, w
    s93 = _src(cells[93])
    for w in ('R=500', 'R=300', '0.05', '0.0097', '0.0126', 'MCSE', 'KDE'):
        assert w in s93, w
    # [91]: пайплайн 3 шага с подписями + 3 вложенных пункта
    s91 = _src(cells[91])
    assert '**Пайплайн бутстрепа:**' in s91
    steps = [ln for ln in s91.split('\n') if re.match(r'^\d+\. \*\*', ln)]
    assert len(steps) == 3
    for label in ('**Ресэмплировать.**', '**Посчитать метрику.**', '**Сделать вывод.**'):
        assert any(label in st for st in steps), label
    nested = [ln for ln in s91.split('\n') if re.match(r'^\s{3,}- ', ln)]
    assert len(nested) == 3, nested
    assert 'https://github.com/Alberelloo/Hypothesis-Testing-Course/tree/main/' in s91
    assert 'сдвигаются к общему среднему' in s91 and 'объединять группы нельзя' in s91
    for i, lim in ((73, 650), (74, 1800), (75, 950), (77, 850), (81, 550), (82, 1000), (83, 1100),
                   (85, 650), (88, 500), (91, 2600), (93, 650)):
        assert len(_src(cells[i])) <= lim, (i, len(_src(cells[i])))


# ---------------------------------------------------------------- INV-03

def test_l02_01f_03_registries_and_numcheck():
    nb = _nb()
    reg = json.loads((TESTS / 'l0201_registry.json').read_text(encoding='utf-8'))
    old_reg = json.loads(subprocess.check_output(['git', 'show', f'{BASE_F}:tests/l0201_registry.json'], cwd=ROOT).decode('utf-8'))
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
    mut['cells'][73].setdefault('metadata', {})['x'] = 1
    assert ai.l0201_problems(mut)
    mut = copy.deepcopy(nb)
    mut['metadata']['x'] = 1
    assert ai.l0201_problems(mut)
    mut = copy.deepcopy(nb)
    mut['cells'].pop()
    assert ai.l0201_problems(mut)

    pr = json.loads((TESTS / 'p106_registry.json').read_text(encoding='utf-8'))
    old_pr = json.loads(subprocess.check_output(['git', 'show', f'{BASE_F}:tests/p106_registry.json'], cwd=ROOT).decode('utf-8'))
    base06 = json.loads(subprocess.check_output(['git', 'show', '06d750a3:tests/p106_registry.json'], cwd=ROOT).decode('utf-8'))
    l02, old_l02, base_l02 = pr['lectures']['02'], old_pr['lectures']['02'], base06['lectures']['02']
    expected_changed = [2, 4, 5, 6, 7, 8, 9, 10, 12, 13, 16, 17, 18, 19, 21, 22, 23, 25, 28, 30, 32, 35, 37, 38, 40, 42, 44, 46, 47, 48, 49, 51, 54, 55, 56, 57, 58, 59, 62, 63, 64, 65, 66, 67, 73, 74, 75, 76, 77, 81, 82, 83, 84, 85, 87, 88, 91, 92, 93, 98, 102, 108, 112]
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

def test_l02_01f_04_build_and_headless(built_site):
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
        assert _wait(cdp, "document.querySelectorAll('.box[data-box=\"walkthrough\"]').length >= 12", 60)
        got = _evaluate(cdp, r"""(() => {
          const boxEls = Array.from(document.querySelectorAll('.box[data-box="walkthrough"]'));
          const boxes = boxEls.map(b => ({id: b.closest('.cell').id,
            label: b.querySelector('.box-label') ? b.querySelector('.box-label').textContent.trim() : null,
            paras: b.querySelectorAll('p:not(.box-label)').length}));
          const cellText = id => { const c = document.getElementById(id); return c ? c.innerText : ''; };
          return {boxes, codeBlocks: document.querySelectorAll('details.code-block').length,
            katex: document.querySelectorAll('.katex-display').length,
            overflow: Array.from(document.querySelectorAll('.katex-display')).map(e => ({id: e.closest('.cell') ? e.closest('.cell').id : '', over: e.scrollWidth > e.clientWidth + 1})).filter(x => x.over),
            tables: document.querySelectorAll('.cell table').length,
            pan: document.querySelectorAll('.frames-panel').length,
            ranges: document.querySelectorAll('input[type=range]').length,
            interactive: document.querySelectorAll('.cell-interactive').length,
            text: document.body.innerText,
            t73: cellText('cell-73'), t74: cellText('cell-74'), t75: cellText('cell-75'),
            t77: cellText('cell-77'), t81: cellText('cell-81'), t82: cellText('cell-82'), t83: cellText('cell-83'),
            t85: cellText('cell-85'), t88: cellText('cell-88'), t91: cellText('cell-91'), t93: cellText('cell-93')};
        })()""")
        urls = cdp.urls()
        bad_urls = [u for u in urls if '/api/' in u or u.startswith('ws://') or u.startswith('wss://') or 'server.json' in u]
        assert not [f for f in cdp.http_failures() if not f[1].endswith('/favicon.ico')], cdp.http_failures()
    ids = [b['id'] for b in got['boxes']]
    assert {'cell-19', 'cell-23', 'cell-40', 'cell-44', 'cell-49', 'cell-59', 'cell-67', 'cell-77', 'cell-85', 'cell-88', 'cell-93', 'cell-99'} <= set(ids) and len(got['boxes']) >= 12, got['boxes']
    assert all(b['label'] == 'Что показывает вывод' for b in got['boxes'])
    by_id = {b['id']: b for b in got['boxes']}
    for bid in ('cell-19', 'cell-23', 'cell-40', 'cell-44', 'cell-49', 'cell-59', 'cell-67', 'cell-77', 'cell-85', 'cell-88', 'cell-93'):
        assert by_id[bid]['paras'] == 1, by_id[bid]
    assert by_id['cell-99']['paras'] >= 1
    assert got['codeBlocks'] == 21 and got['katex'] == 35
    assert {x['id'] for x in got['overflow']} == {'cell-32'}, got['overflow']
    assert got['tables'] == 5 and got['pan'] == 0 and got['ranges'] == 0 and got['interactive'] == 2
    for w in ('Предпосылки', 'Тест согласия', 'Тест независимости',
              'U-статистика', 'Пайплайн бутстрепа', 'MCSE', 'KDE', 'A/A идёт по диагонали', 'левом графике'):
        assert w in got['text'], w
    neg = {'t73': 'Адекватный объём выборки', 't74': 'Формулировки χ² критериев', 't75': 'отвергать ли нулевую гипотезу',
           't77': 'Пунктир между точками — только ориентир для глаза', 't81': 'Предпосылки $U$-теста**',
           't82': 'Формулировки U-теста', 't83': 'критериями распределения статистики', 't85': 'U-тест держит',
           't88': 'честно проверяет', 't91': 'Общий пайплайн:', 't93': 'Эмпирическое α отличается'}
    for key, bad in neg.items():
        assert bad not in got[key], (key, bad)
    assert bad_urls == [], bad_urls


# ---------------------------------------------------------------- INV-05

def test_l02_01f_05_boundaries_and_reports():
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
    assert (ROOT / 'reports' / 'coder-L02-01f.md').exists()
