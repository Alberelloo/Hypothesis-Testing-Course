# -*- coding: utf-8 -*-
"""L02-01d — слой STYLE-01 для лекции 02: ошибки I/II рода, мощность, MDE, размер выборки (specs/L02-01d.md v1.1)."""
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
BASE_REV = 'b12e5fb7'
CHANGED = [37, 38, 40, 44, 46, 47, 49]
PROTECTED = (17, 31, 32)
REMOVED_NC = ('PPGmHecq2ujp', 'OUs12ravYdAN', 'vis30-02-t-0TbNDT6sd4LV', 'vis30-02-t-c102', 'vis30-02-t-c110', '0TbNDT6sd4LV', 'c102', 'iLnluVA0693_', 'c110')
TARGETS = {37: 'При тестировании гипотез возможны два типа ошибок:\n\n- **Ошибка I рода ($\\alpha$, FPR)** — отвергнуть верную $H_0$, то есть увидеть эффект там, где его нет. Формально $\\alpha=P(\\text{отвергли } H_0\\mid H_0\\text{ верна})$. В A/B-тестах это уровень значимости; стандартное значение — 5% ($\\alpha=0.05$).\n- **Ошибка II рода ($\\beta$)** — не отвергнуть верную $H_1$, то есть пропустить существующий эффект. Формально $\\beta=P(\\text{не отвергли } H_0\\mid H_1\\text{ верна})$. **Мощность** теста — вероятность обнаружить эффект, когда он есть: $1-\\beta$.\n\nМатрица ошибок (confusion matrix):\n\n| Реальный факт / Решение теста | Эффекта нет | Эффект есть |\n| --- | --- | --- |\n| Эффекта нет | Верно | Ошибка I рода ($\\alpha$, FPR) |\n| Эффект есть | Ошибка II рода ($\\beta$) | Верно (мощность $1-\\beta$) |\n\nВ обозначениях гипотез:\n\n| Верная / Подтверждённая | $H_0$ | $H_1$ |\n| --- | --- | --- |\n| $H_0$ | Верно | Ошибка I рода |\n| $H_1$ | Ошибка II рода | Верно |\n\nОшибка I рода — это False Positive в терминах ML, ошибка II рода — False Negative. В A/B-тестировании ошибку I рода называют уровнем значимости $\\alpha$, а способность обнаружить реальный эффект — мощностью $1-\\beta$.\n\n![Популярная иллюстрация ошибок I и II рода на примере теста на беременность](assets/l02_pregnancy_test.jpeg)', 38: 'Полезно понимать, что такое уровень значимости и мощность, глядя на распределения статистики, а не самой метрики. По ЦПТ статистика (например, разность средних) примерно нормальна, её разброс задаёт стандартная ошибка. Условия ЦПТ: наблюдения независимы, дисперсия метрики конечна; при очень тяжёлых хвостах обычная форма ЦПТ с нормировкой на $\\sqrt{n}$ неприменима. При верной $H_0$ статистика распределена вокруг нуля, при верной $H_1$ — вокруг эффекта $\\delta$ (если в тестовой группе метрика выросла на $+\\delta$).\n\nРассмотрим односторонний тест: отвергаем $H_0$, если статистика превысила критическое значение.', 40: '**Что показывает вывод.** Ошибка I рода ($\\alpha$, FPR) — вероятность отвергнуть верную $H_0$: площадь под распределением статистики при $H_0$ правее критического значения. Ошибка II рода ($\\beta$) — вероятность не отвергнуть верную $H_1$: площадь под распределением при $H_1$ левее того же порога. Мощность теста — $1-\\beta$, вероятность обнаружить существующий эффект; в A/A-тесте с отсутствием эффекта доля отвержений $H_0$ — это FPR, а в A/B-тесте с заданным эффектом — мощность.\n\nКритическое значение — квантиль уровня $1-\\alpha$ распределения статистики при $H_0$ (для двустороннего критерия — квантиль $1-\\alpha/2$, а площадь $\\alpha$ делится поровну между двумя хвостами).', 44: '**Что показывает вывод.** Чем больше эффект $\\delta$, тем дальше распределения статистики друг от друга и тем меньше ошибка II рода $\\beta$: явную разницу легче обнаружить. Если эффект уменьшается, мощность падает.\n\n**MDE (Minimum Detectable Effect)** — наименьший эффект $\\delta$, который тест с заданной мощностью $1-\\beta$ и уровнем значимости $\\alpha$ обнаружит с вероятностью не ниже $1-\\beta$. Эффекты меньше MDE тоже иногда обнаруживаются, но с вероятностью ниже $1-\\beta$.\n\nПри фиксированных $\\alpha$ и $\\beta$ MDE уменьшают, снижая стандартную ошибку. Для разности средних в двух группах по $n$ наблюдений она равна $\\sigma\\sqrt{2/n}$, поэтому\n$$\n\\text{MDE} = \\left(z_{1-\\alpha} + z_{1-\\beta}\\right)\\sigma\\sqrt{\\frac{2}{n}}.\n$$\nЧем больше выборка, тем меньше MDE, но не пропорционально: **MDE убывает как $1/\\sqrt{n}$**. Чтобы уменьшить MDE вдвое, выборку нужно увеличить вчетверо. Второй рычаг — уменьшить дисперсию $\\sigma^2$ метрики (об этом — в лекции о снижении дисперсии).', 46: 'MDE и размер выборки связаны: по доступному размеру выборки можно посчитать MDE, а по выбранному MDE — необходимый размер выборки.\n\n- **От доступной выборки к MDE.** Если бизнес ограничивает долю аудитории в тесте, считают MDE для доступного объёма и сравнивают его с ожидаемым эффектом. Если ожидаемый эффект меньше MDE, нужно увеличить выборку или не проводить тест: надёжно обнаружить такой эффект не получится.\n- **От MDE к размеру выборки.** Если известен минимально важный эффект (например, из опыта или экономической выгоды), его принимают за MDE и считают необходимый размер выборки.\n\nДля «приятных» метрик (средние, доли) есть готовая формула, если выполняются условия асимптотической нормальности: наблюдения независимы и одинаково распределены, дисперсия оценивается по историческим данным, а объёма данных достаточно для нормального приближения. Универсального порога здесь нет: при тяжёлых хвостах нужного объёма может не хватить, а для доли важно, чтобы ожидаемые числа успехов и неудач не были малы. При сомнении нормальное приближение проверяют симуляцией или бутстрепом.\n\n$$\nN = \\left(\\frac{\\sigma_A^2}{w_A} + \\frac{\\sigma_B^2}{w_B}\\right)\\frac{\\left(z_{1-\\alpha}+z_{1-\\beta}\\right)^2}{\\text{MDE}^2}\n$$\n\nгде $N$ — общий размер выборки, $w_i=n_i/N$ — доля пользователей в группе $i$, $z_{1-\\alpha}$ — квантиль для одностороннего теста, $z_{1-\\alpha/2}$ — для двустороннего.\n\nДля двух равных групп с одинаковой дисперсией: $N = \\dfrac{4\\sigma^2 (z_{1-\\alpha}+z_{1-\\beta})^2}{\\text{MDE}^2}$, то есть $n = \\dfrac{2\\sigma^2 (z_{1-\\alpha}+z_{1-\\beta})^2}{\\text{MDE}^2}$ в каждой группе. Для конверсий вместо $\\sigma^2$ подставляют $p(1-p)$.\n\nДля «неприятных» метрик (медианы и квантили, тяжёлые хвосты вроде LTV/ARPU, ratio-метрики, сложные пользовательские метрики) готовой формулы может не быть. Тогда:\n1. Пробуют привести метрику к «приятному» виду (например, логарифмировать тяжёлые хвосты) и посчитать по формуле.\n2. Оценивают параметры по историческим данным: если распределение не слишком далеко от нормального, берут выборочную дисперсию и используют формулу; если сильно отличается — оценивают мощность симуляцией.\n3. Для симуляции задают сетку кандидатов $n$. Для каждого $n$ и каждой итерации $j=1,\\dots,J$: сэмплируют с возвращением из истории **две независимые** выборки размера $n$ — $C_j$ и $T_j$ (одну и ту же выборку сдвигать нельзя: разность средних станет постоянной); добавляют эффект к тестовой группе $T_j=\\{t_{j,1}+\\delta,\\dots,t_{j,n}+\\delta\\}$; применяют критерий и фиксируют, отвергли ли $H_0$ при p-value < $\\alpha$. По доле отвержений в $J$ повторах получают эмпирическую мощность при данном $n$ и находят минимальное $n$ с нужной мощностью.', 47: '**Калькулятор для конверсии.** Формула выше — для доли $p$ в обеих группах. В Jupyter или Colab подберите параметры ползунками: ячейка ниже считает общий размер выборки и показывает цену маленького эффекта и неравного сплита.', 49: '**Что показывает вывод.** При конверсии 10%, относительном MDE 5%, $\\alpha=0.05$ и мощности 80% двустороннему тесту нужно 115 520 пользователей: по 57 760 в группе, или 12 дней при 10 000 пользователей в день. Кривая на графике пересекает цель 80% в отмеченной точке достижения: чем меньше эффект, тем больше пользователей нужно, чтобы удержать ту же мощность.'}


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


def _paras(text):
    return [p.strip() for p in re.split(r'\n\s*\n', text.strip()) if p.strip()]


def _atx(text):
    return [m.group(1) for m in re.finditer(r'^#{1,6} (.+?)\s*$', text, re.M)]


# ---------------------------------------------------------------- INV-01

def test_l02_01d_01_structure_and_protected():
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
    for i in (33, 34, 36, 41, 43, 17, 31, 32, 18, 22):
        assert _src(cells[i]) == _src(bcells[i]), i
    assert any(ln == 'Матрица ошибок (Confusion matrix), ошибки 1 и 2 рода' for ln in _atx(_src(cells[33])))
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

def test_l02_01d_02_texts_boxes_fpr_tables_asset():
    cells = _nb()['cells']
    for i, target in TARGETS.items():
        assert _src(cells[i]) == target, i
    # [37]: обе матрицы 2×2, актив побайтно, без длинных примеров/старых чисел
    s37 = _src(cells[37])
    h1 = '| Реальный факт / Решение теста | Эффекта нет | Эффект есть |'
    h2 = '| Верная / Подтверждённая | $H_0$ | $H_1$ |'
    assert h1 in s37 and h2 in s37
    for hdr in (h1, h2):
        lines = s37.split('\n')
        k = lines.index(hdr)
        assert re.fullmatch(r'\|(?:\s*:?-{3,}:?\s*\|){3}', lines[k + 1].strip())
        assert lines[k + 2].startswith('|') and lines[k + 3].startswith('|') and not lines[k + 4].startswith('|')
    assert len([ln for ln in s37.split('\n') if ln.startswith('|')]) == 8
    img37 = '![Популярная иллюстрация ошибок I и II рода на примере теста на беременность](assets/l02_pregnancy_test.jpeg)'
    assert img37 in s37
    for bad in ('Компьютерная безопасность', 'Фильтрация спама', 'Тесты на беременность', '0.01', '0.005', '0.001', 'http'):
        assert bad not in s37, bad
    for w in ('5%', '0.05', 'False Positive', 'False Negative', '1-\\beta', '\\alpha', '\\beta'):
        assert w in s37, w
    # [38]: без бокса
    s38 = _src(cells[38])
    assert not s38.startswith('**Что показывает вывод.**') and '**Что показывает вывод.**' not in s38
    assert 'ЦПТ' in s38 and '\\sqrt{n}' in s38 and '\\delta' in s38
    # [40], [44], [49]: verdict-боксы
    for i in (40, 44, 49):
        s = _src(cells[i])
        assert s.startswith('**Что показывает вывод.** '), i
        assert len(_paras(s)[0]) > 0
    s40 = _src(cells[40])
    p40 = _paras(s40)
    assert len(p40) == 2
    for w in ('FPR', 'A/A', 'A/B', 'мощност', '1-\\beta', '\\alpha', '\\beta'):
        assert w in s40, w
    assert p40[1].startswith('Критическое значение — квантиль уровня $1-\\alpha$')
    s44 = _src(cells[44])
    p44 = _paras(s44)
    assert len(p44) == 3
    assert 'MDE (Minimum Detectable Effect)' in s44 and '1/\\sqrt{n}' in s44
    assert len(re.findall(r'\$\$(.*?)\$\$', s44, re.S)) == 1
    d44 = re.search(r'\$\$(.*?)\$\$', s44, re.S).group(1)
    assert '\\text{MDE}' in d44 and 'z_{1-\\alpha}' in d44
    assert 'занятие 05' not in s44 and 'позже в курсе' not in s44
    s49 = _src(cells[49])
    assert len(_paras(s49)) == 1
    for w in ('115 520', '57 760', '12 дней', '10 000', '80%'):
        assert w in s49, w
    # [46]: одна display-формула N; «где…» вне display; без URL/старых чисел/порога n>30
    s46 = _src(cells[46])
    blocks = re.findall(r'\$\$(.*?)\$\$', s46, re.S)
    assert len(blocks) == 1
    disp = blocks[0]
    assert '\\text{где}' not in disp and 'w_i' not in disp and 'квантиль' not in disp
    assert 'N = ' in disp and '\\text{MDE}^2' in disp
    for bad in ('707816', '2.2', 'habr.com', 'n > 30', 'практику П1', 'позже в курсе', '2.1'):
        assert bad not in s46, bad
    after_disp = s46.split('$$', 2)[2]
    assert after_disp.lstrip().startswith('где $N$ — общий размер выборки')
    for w in ('От доступной выборки к MDE', 'От MDE к размеру выборки', 'неприятных', 'симуляц'):
        assert w in s46, w
    s47 = _src(cells[47])
    assert len(_paras(s47)) == 1 and '**Калькулятор для конверсии.**' in s47 and 'В Jupyter или Colab' in s47
    # длины/новые ATX/ссылки
    for i, lim in ((37, 2200), (38, 850), (40, 1000), (44, 1500), (46, 3800), (47, 300), (49, 500)):
        assert len(_src(cells[i])) <= lim, (i, len(_src(cells[i])))
        assert _atx(_src(cells[i])) == [], i
        assert 'http://' not in _src(cells[i]) and 'https://' not in _src(cells[i]), i


# ---------------------------------------------------------------- INV-03

def test_l02_01d_03_registries_and_numcheck():
    nb = _nb()
    reg = json.loads((TESTS / 'l0201_registry.json').read_text(encoding='utf-8'))
    old_reg = json.loads(subprocess.check_output(['git', 'show', f'{BASE_REV}:tests/l0201_registry.json'], cwd=ROOT).decode('utf-8'))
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
    mut['cells'][37].setdefault('metadata', {})['x'] = 1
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
    expected_changed = [2, 4, 5, 6, 7, 8, 9, 10, 12, 13, 16, 17, 18, 19, 21, 22, 23, 25, 28, 30, 32, 35, 37, 38, 40, 42, 44, 46, 47, 48, 49, 58, 66, 76, 84, 87, 92, 98, 102, 108, 112]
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
    # фактический numcheck: ушёл PPGmHecq2ujp, а также 4 устаревших ключа слоя c
    expected_nc = {k: v for k, v in old_pr['numcheck_before']['02'].items() if k not in REMOVED_NC}
    assert 'PPGmHecq2ujp' not in pr['numcheck_before']['02']
    assert pr['numcheck_before']['02'] == expected_nc
    assert not {'OUs12ravYdAN', 'vis30-02-t-0TbNDT6sd4LV', 'vis30-02-t-c102', 'vis30-02-t-c110'} & set(pr['numcheck_before']['02'])


def test_l02_01d_03_numcheck_before_equals_actual():
    """L02-01d: numcheck_before["02"] — фактический пересчёт, а не только diff со старым реестром.

    Удалённые ключи (PPGmHecq2ujp, OUs12ravYdAN и три vis30-02-t-*) не должны находиться в текущем
    ноутбуке; все оставшиеся unconfirmed-токены обязаны совпадать с реестром ровно.
    """
    sys.path.insert(0, str(TESTS))
    import numcheck
    cells = _nb()['cells']
    code = [c for c in cells if c.get('cell_type') == 'code']
    actual = {}
    for c in cells:
        if c.get('cell_type') != 'markdown':
            continue
        tokens = [m.group(0) for m in numcheck.NUM_RE.finditer(_src(c))]
        u = numcheck.unconfirmed(tokens, code, ('id', 'pct'))
        if u:
            actual[_cid(c) or '#'] = sorted(set(u))
    pr = json.loads((TESTS / 'p106_registry.json').read_text(encoding='utf-8'))
    expected = pr['numcheck_before']['02']
    assert actual == expected, (sorted(set(actual) ^ set(expected)), actual, expected)
    for key in REMOVED_NC:
        assert key not in actual, key


# ---------------------------------------------------------------- INV-04

def test_l02_01d_04_build_and_headless(built_site):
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
    base41 = _src(_base_nb()['cells'][41])
    m_alt = re.search(r'alt="([^"]*)"', base41)
    assert m_alt
    expected_alt41 = m_alt.group(1)

    from test_ENV26 import _headless, _evaluate, _wait, _static_server
    with _headless() as cdp, _static_server(built_site.out / 'env') as base:
        cdp.call('Page.navigate', {'url': base + '/read.html#l02'})
        assert _wait(cdp, "document.querySelectorAll('.cell').length > 100", 90)
        assert _wait(cdp, "document.querySelectorAll('.box[data-box=\"walkthrough\"]').length >= 6", 60)
        got = _evaluate(cdp, r"""(() => {
          const boxEls = Array.from(document.querySelectorAll('.box[data-box="walkthrough"]'));
          const boxes = boxEls.map(b => ({id: b.closest('.cell').id,
            label: b.querySelector('.box-label') ? b.querySelector('.box-label').textContent.trim() : null,
            paras: b.querySelectorAll('p:not(.box-label)').length}));
          const c37 = document.getElementById('cell-37');
          const t37 = c37 ? Array.from(c37.querySelectorAll('table')) : [];
          const img37 = c37 ? c37.querySelector('img') : null;
          const c41 = document.getElementById('cell-41');
          const img41 = c41 ? c41.querySelector('img') : null;
          const cellText = id => { const c = document.getElementById(id); return c ? c.innerText : ''; };
          const rowInfo = t37.map(t => ({rows: t.querySelectorAll('tr').length,
            cols: Array.from(t.querySelectorAll('tr')).map(tr => tr.querySelectorAll('th,td').length),
            ulLi: t.querySelectorAll('ul, li').length}));
          return {boxes, codeBlocks: document.querySelectorAll('details.code-block').length,
            katex: document.querySelectorAll('.katex-display').length,
            overflow: Array.from(document.querySelectorAll('.katex-display')).map(e => ({id: e.closest('.cell') ? e.closest('.cell').id : '', over: e.scrollWidth > e.clientWidth + 1})).filter(x => x.over),
            tables: document.querySelectorAll('.cell table').length,
            pan: document.querySelectorAll('.frames-panel').length,
            ranges: document.querySelectorAll('input[type=range]').length,
            interactive: document.querySelectorAll('.cell-interactive').length,
            t37count: t37.length, t37rows: rowInfo,
            img37alt: img37 ? img37.getAttribute('alt') : null,
            img37src: img37 ? img37.getAttribute('src') : null,
            img41alt: img41 ? img41.getAttribute('alt') : null,
            img41src: img41 ? img41.getAttribute('src') : null,
            text: document.body.innerText,
            t37: cellText('cell-37'), t44: cellText('cell-44'), t46: cellText('cell-46'), t47: cellText('cell-47'), t49: cellText('cell-49')};
        })()""")
        urls = cdp.urls()
        bad_urls = [u for u in urls if '/api/' in u or u.startswith('ws://') or u.startswith('wss://') or 'server.json' in u]
        assert not [f for f in cdp.http_failures() if not f[1].endswith('/favicon.ico')], cdp.http_failures()
    ids = [b['id'] for b in got['boxes']]
    assert {'cell-19', 'cell-23', 'cell-40', 'cell-44', 'cell-49', 'cell-99'} <= set(ids) and got['boxes'] and len(got['boxes']) >= 6, got['boxes']
    assert all(b['label'] == 'Что показывает вывод' for b in got['boxes'])
    by_id = {b['id']: b for b in got['boxes']}
    for bid in ('cell-19', 'cell-23', 'cell-40', 'cell-44', 'cell-49'):
        assert by_id[bid]['paras'] == 1, by_id[bid]
    assert by_id['cell-99']['paras'] >= 1
    assert got['codeBlocks'] == 21 and got['katex'] == 35
    assert {x['id'] for x in got['overflow']} == {'cell-32'}, got['overflow']
    assert got['tables'] == 5 and got['pan'] == 0 and got['ranges'] == 0 and got['interactive'] == 2
    assert got['t37count'] == 2
    assert all(r['rows'] == 3 and r['cols'] == [3, 3, 3] and r['ulLi'] == 0 for r in got['t37rows']), got['t37rows']
    assert got['img37alt'] == 'Популярная иллюстрация ошибок I и II рода на примере теста на беременность'
    assert got['img37src'] and got['img37src'].endswith('assets/l02_pregnancy_test.jpeg'), got['img37src']
    assert got['img41alt'] == expected_alt41, (got['img41alt'], expected_alt41)
    assert got['img41src'] and got['img41src'].endswith('assets/l02_power_n.gif'), got['img41src']
    for w in ('При тестировании гипотез возможны два типа ошибок', 'Ошибка I рода', 'Ошибка II рода',
              'Полезно понимать, что такое уровень значимости и мощность', 'MDE (Minimum Detectable Effect)',
              'MDE и размер выборки связаны', 'Калькулятор для конверсии.', 'Кривая на графике пересекает цель 80%'):
        assert w in got['text'], w
    for bad in ('Компьютерная безопасность', 'Фильтрация спама', '0.01', '0.005', '0.001'):
        assert bad not in got['t37'], bad
    for bad in ('707816', 'habr.com', 'n > 30', 'практику П1', 'позже в курсе', '2.2'):
        assert bad not in got['t46'], bad
    assert 'занятие 05' not in got['t44'] and 'позже в курсе' not in got['t44']
    assert bad_urls == [], bad_urls


# ---------------------------------------------------------------- INV-05

def test_l02_01d_05_boundaries_and_reports():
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
    assert (ROOT / 'reports' / 'coder-L02-01d.md').exists()
