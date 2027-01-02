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
MAIN_HTC = 'b9eccc08'  # main HTC до интеграции L02-01z: baseline для проверки границ
TARGET_C = {'j6qO7TW6mdP_': 'f4961e4d0acfa573f4237f3c664319d070c9d68fb38207a1ba04c3e7d9f40885', 'L1I-ZjVVpJYB': '873525ef599346263fffe183e65f163eee26eec1c2faa92326f83e15ccdb515a', 'uXne4pn7mQgA': '39f01a790515ce4acafef13a1e3f36903ae4071bfda184549c5444e5433e1abb', 'uXne4pn7mQgA-2': 'cb5d28f84287cfe2d14361fd13cfab3701e5bbe4a5122a56cc4a97938fce5941', 'uXne4pn7mQgA-3': '7478debbe8fd0f4918f45d23aeb144ba83a5207c3a7ec42a01a141ac7dd68f89', 'c6': '334dc16db9c966c8dfd52a1992970ae5ea11baf824f1834bad67abf1ff52f6df', '5RScBctTpGLQ': 'a177ac765d8aa1a8bfc23639845b7b24ee473370e85f0f76df26b15f6ea922ba', '7F9zZYycm_wV': 'c46519630230f5c509a3c5b44a635d779614116605b5a73da4ebb1a1ffda48e3', 'OUs12ravYdAN': 'b5a88cddcef6892c0f0f4c7aa501780ab00fe3ff1b171b5d2bca5898bd5b7096', 'noTrRxbrvB5m': '6c143b4fa82c44e31ed4c5f88d710a79a038aca0df8ee37b211b0747cc040567', 'PPGmHecq2ujp': '24e30f5e4cc8154336ba4aaffe3c60db0a1e622d75968422115322273a42eba0', 'ZM2mdk8vdkwn': '8f5f31967cecc86aa61c51150984d72093f48d4c612474d5c4bcad4fd23566bf', 'pirTWcjvYxbI': '468b2337e5efd98e748767e3ef4f4f33b66ff1658271d050e475ae86c6695665', '8Q3UXQ3dYxbI': '5d1273f597408fc324829d1c7c567059130e966f345977247a47a0027e5972b4', 'zwKFHQQhYxbI': '8e9cb2a44f728ee7b96d5efa6c8eaf7f79c69eee08bb02ee7112e4c1aeed6082', 'eVpXBJeJUTah': '0991e0d9cd3e20723a2dbb51946dcac11fd6b22d0d5dc6ab3ce487639b77c103', 'ufMjpO1KZzcX': 'c180f9ae0fc1e4545bda2f977a79d648e3f15f1be81816d35337f64303b976bc', 'h9HGaM6VZ9IX': 'b7a2ae73d4f012478414f644d734342ca6e4999888397a4f535d7fa121332226', 'owmHK_duKiwG': 'ab6be6ebdb345c452bf92b79bdae8229d1f3cbb0b68f9d7b1b4022baf02300ca', '64r9LoXmaoBf': '35e9528362570b1887a9635707a6ca08bf9522b1b87d91551e42845196f21ada', 'FvaAS43xez2e': 'afca4f062ea81147e3d9f97325050568ca041e0b3a13d521d02f67adb1ae9c14', 'o9S61L8YUv5X': '3d11fbbc92a5f5c94d526a99753b7078a3ceba1621205209c2ab038e5c9d3c06', 'oCHWuHYIUzqg': 'a10f22738e582a6cf28a44f49701be1ea5a74adaaca911b424022d1f58c0b35b'}
KEPT_C = ['v3-02-ztest', 'v3-02-ttests', '77q5NTfHezr2', 'v3-02-chi2', 'o4XW0S6Kf58G', '9ts1c0vxgEpu', 'v3-02-mw', 'c77', 'HXdp-KImUzvw', 'v3-02-bootstrap']
CHANGED_C = [1, 10, 12, 13, 16, 17, 18, 19, 21, 22, 23, 30, 32, 35, 37, 38, 40, 42, 44, 46, 47, 48, 49, 58, 59, 66, 67, 72, 75, 76, 80, 81, 83, 84, 86, 87, 90, 91, 92, 93, 97, 98, 100, 101, 102, 104, 107, 109, 111, 113, 115, 120, 121, 124]
TARGET_C_INDICES = [2, 4, 5, 6, 7, 8, 9, 10, 25, 28, 46, 51, 54, 55, 56, 57, 62, 63, 64, 65, 73, 74, 82]
TECH_CELLS = {1, 35, 66, 76, 84, 92, 112, 125}  # L02-02a: code-ячейки, source изменён (только комментарии/SEED_TASK)
BASE_F = 'fe6d4a1d'
CHANGED = [73, 74, 75, 77, 81, 82, 83, 85, 88, 91, 93]
PROTECTED = (31, 32)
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
    nb = _nb()
    base = json.loads(subprocess.check_output(['git', 'show', 'a2a05c66:' + REL], cwd=ROOT).decode('utf-8'))
    actual, old = nb['cells'], base['cells']
    assert len(actual) == len(old) == 127
    assert [_cid(c) for c in actual] == [_cid(c) for c in old]
    assert {k: v for k, v in nb.items() if k != 'cells'} == {k: v for k, v in base.items() if k != 'cells'}
    changed = []
    TOC_FALSE = {'l02-delta-method','pfZpt4kjjeJj','rfatG62ejbxw','OzbHpIzQUOvs','A-r6XjYfUTiB','JzbqcXGjUnYb','ctYfLI8rUO9H','qyv9t7hDUztC','b14-func-md'}
    for i, (b, c) in enumerate(zip(old, actual)):
        assert b['cell_type'] == c['cell_type'], i
        bm, cm = dict(b.get('metadata') or {}), dict(c.get('metadata') or {})
        if _cid(c) in TOC_FALSE:
            assert cm.get('toc') is False and {k: v for k, v in cm.items() if k != 'toc'} == bm, i
        else:
            assert cm == bm, i
        assert c.get('outputs') == b.get('outputs'), ('outputs changed', i)
        assert c.get('execution_count') == b.get('execution_count'), ('execution_count changed', i)
        if _src(b) != _src(c):
            changed.append(i)
    assert changed == [32] and _sha(_src(actual[32])) == 'ea2d66d39af9bd3e2c1189b9459975ed4cdc973e33f7c27955b3ca960c9fbdf7', changed
    assert _sha(_src(actual[17])) == 'e1b8f21fbbd566886eec74eff9edc35dd0c06f32943a7bd67ac0af41371a1de3'
    assert not any(_cid(c) == 'b15-session-break' for c in actual)
    assert len([c for c in actual if c['cell_type'] == 'code']) == 23
    assert [i for i, c in enumerate(actual) if c['cell_type'] == 'code' and 'interact(' in _src(c)] == [42, 48]
    assert (actual[97].get('metadata') or {}).get('tags') == ['hide-input']
    for i in (18, 22, 31):
        assert _src(actual[i]) == _src(old[i]), i
    for i in (42, 48):
        assert _src(actual[i]) == _src(old[i]) and actual[i].get('outputs') == old[i].get('outputs')
        assert any('application/vnd.jupyter.widget-view+json' in (o.get('data') or {}) for o in actual[i].get('outputs') or [])
    assert _sha(_src(actual[31])) == '3ef0b6bfd76b93280b421e89c537431b5375fc48b592a05e69530a77423c0ba7'
    assert _sha(_src(actual[32])) == 'ea2d66d39af9bd3e2c1189b9459975ed4cdc973e33f7c27955b3ca960c9fbdf7'
    assert _atx(_src(actual[33])) == ['Матрица ошибок (Confusion matrix), ошибки 1 и 2 рода']
    import tomllib
    refs = tomllib.loads((ROOT / 'practice-kit/kit/refs.toml').read_text(encoding='utf-8'))['refs']
    texts = [_src(c) for c in actual]
    for ref in refs.values():
        if ref['lecture'] == '02':
            assert sum(1 for t in texts for ln in _atx(t) if ln == ref['heading']) == 1, ref['heading']
    assert _src(actual[9]).find('Wildberries') >= 0
    assert _src(actual[25]).find('Сводная Таблица для Сравнения') >= 0 or 'Сводная таблица' in _src(actual[25])
    assert '707816' in _src(actual[46]) and 'П1' not in _src(actual[46]) and 'позже в курсе' not in _src(actual[46])

def test_l02_01f_02_texts_restored_c():
    nb = _nb()
    base = json.loads(subprocess.check_output(['git', 'show', 'ced33029:' + REL], cwd=ROOT).decode('utf-8'))
    cur, oldbase = {_cid(c): c for c in nb['cells']}, {_cid(c): c for c in base['cells']}
    for ident, h in TARGET_C.items():
        assert ident in cur, ident
        assert _sha(_src(cur[ident])) == h, ident
    for ident in KEPT_C:
        assert ident in cur and _src(cur[ident]) == _src(oldbase[ident]), ident
    # все остальные (не 23 восстановленных) равны принятому b
    restored_ids = set(TARGET_C)
    for i, (c, b) in enumerate(zip(nb['cells'], base['cells'])):
        ident = _cid(c)
        if ident not in restored_ids and ident != 'l02-delta-method':
            assert _src(c) == _src(b), i
    assert _sha(_src(cur['l02-delta-method'])) == 'ea2d66d39af9bd3e2c1189b9459975ed4cdc973e33f7c27955b3ca960c9fbdf7'
    s10 = _src(cur['7F9zZYycm_wV'])
    assert 'воздействия' in s10 and 'лечения' not in s10
    for bad in ('лечения', 'холестерин', 'пациент', 'лекарств', 'болезн'):
        assert bad not in s10, bad
    s46 = _src(cur['PPGmHecq2ujp'])
    assert s46.startswith('Для дизайна теста MDE и размер выборок являются такими же важными параметрами, как и ошибки 1 и 2 рода.')
    assert 'https://habr.com/ru/companies/lamoda/articles/707816/' in s46 and '707816' in s46
    for bad in ('П1', 'позже в курсе', 'занятие', 'практику'):
        assert bad not in s46, bad
    s2 = _src(cur['j6qO7TW6mdP_'])
    assert s2.startswith('Сегодня мы поговорим о фундаменте любого серьезного продуктового развития и маркетинговых экспериментов') and 'золотым ключом к успеху' in s2
    assert '" +10±5М рублей"' in _src(cur['noTrRxbrvB5m']) or '+10±5М рублей' in _src(cur['noTrRxbrvB5m'])

def test_l02_01f_03_registries_and_numcheck():
    nb = _nb()
    base = json.loads(subprocess.check_output(['git', 'show', 'ced33029:' + REL], cwd=ROOT).decode('utf-8'))
    reg = json.loads((TESTS / 'l0201_registry.json').read_text(encoding='utf-8'))
    assert reg['lesson'] == '02' and len(reg['cells']) == 127 and reg['ported_outputs'] == {}
    old_reg = json.loads(subprocess.check_output(['git', 'show', 'ced33029:tests/l0201_registry.json'], cwd=ROOT).decode('utf-8'))
    assert reg['notebook_meta_sha256'] == old_reg['notebook_meta_sha256'] == _sha(_canon({k: v for k, v in nb.items() if k != 'cells'}))
    for i, (c, rec) in enumerate(zip(nb['cells'], reg['cells'])):
        assert rec['id'] == _cid(c) and rec['type'] == c['cell_type'], i
        assert rec['source_sha256'] == _sha(_src(c)), i
        assert rec['metadata_sha256'] == _sha(_canon(c.get('metadata') or {})), i
    sys.path.insert(0, str(TESTS))
    import test_AI_core_untouched as ai
    import numcheck
    import copy
    assert ai.l0201_problems(nb) == []
    for idx in TARGET_C_INDICES + [17, 31, 32]:
        mut = copy.deepcopy(nb)
        c = mut['cells'][idx]
        c['source'] = _src(c) + ('x' if c['cell_type'] == 'markdown' else '\n# x\n')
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
    old_pr = json.loads(subprocess.check_output(['git', 'show', 'ced33029:tests/p106_registry.json'], cwd=ROOT).decode('utf-8'))
    l02, old_l02 = pr['lectures']['02'], old_pr['lectures']['02']
    assert l02['changed'] == CHANGED_C and len(l02['changed']) == 54
    assert l02['after_cells'] == 127 and l02['only_removed'] == 46 and l02['before_cells'] == 173
    assert len(l02['cells']) == len(l02['ids_after']) == 127 and l02['ids_after'] == old_l02['ids_after']
    assert l02['vis_ids'] == old_l02['vis_ids']
    for i, rec in enumerate(l02['cells']):
        assert rec['i'] == i and rec['id'] == _cid(nb['cells'][i]), i
        assert rec['sha256'] == _sha(_src(nb['cells'][i])), i
        assert rec['before_sha256'] == old_l02['cells'][i]['before_sha256'], i
        assert rec['changed'] == (rec['sha256'] != rec['before_sha256']) == (i in set(CHANGED_C)), i
    assert pr['reading']['total_visible'] == 1752 and pr['reading']['total_slides'] == 502
    assert pr['reading']['lectures']['l02']['visible'] == 127 and pr['reading']['lectures']['l02']['slides'] == 29
    assert pr['reading']['all']['l02'] == pr['reading']['lectures']['l02']
    h = hashlib.sha256()
    for c in nb['cells']:
        h.update(_src(c).encode('utf-8') + b'\x00')
    assert pr['reading']['lectures']['l02']['visible_sha256'] == h.hexdigest()
    assert pr['reading']['lectures']['l02']['slides_sha256'] == old_pr['reading']['lectures']['l02']['slides_sha256']
    code = [c for c in nb['cells'] if c['cell_type'] == 'code']
    actual_nc = {}
    for c in nb['cells']:
        if c['cell_type'] != 'markdown':
            continue
        toks = [m.group(0) for m in numcheck.NUM_RE.finditer(_src(c))]
        u = numcheck.unconfirmed(toks, code, ('id', 'pct'))
        if u:
            actual_nc[_cid(c) or '#'] = sorted(set(u))
    expected_nc = dict(old_pr['numcheck_before']['02'])
    expected_nc['OUs12ravYdAN'] = ['90']
    expected_nc['PPGmHecq2ujp'] = ['2.2', '707816']
    assert len(actual_nc) == 13 and 'PsZii5EdGQID' not in actual_nc
    assert actual_nc == pr['numcheck_before']['02'] == expected_nc

def test_l02_01f_04_build_and_headless(built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    assert 'slides 502' in built_site.proc.stdout
    d = json.loads((built_site.out / 'env' / 'data' / 'l02.json').read_text(encoding='utf-8'))
    assert len(d['cells']) == 127 and len(d['slides']) == 29
    assert not any('frames' in c for c in d['cells'])
    pr = json.loads((TESTS / 'p106_registry.json').read_text(encoding='utf-8'))
    slides_sha = _sha(_canon(d['slides']))
    assert pr['reading']['lectures']['l02']['slides_sha256'] == slides_sha
    assert pr['reading']['all']['l02']['slides_sha256'] == slides_sha
    chk = subprocess.run([sys.executable, str(ROOT / 'env' / 'build.py'), '--check', '--root', str(ROOT),
                          '--out', str(built_site.out)], capture_output=True, text=True, encoding='utf-8')
    assert chk.returncode == 0, chk.stdout + chk.stderr
    assert '24 из 24 ok' in chk.stdout
    import importlib.util
    spec = importlib.util.spec_from_file_location('t_env40', TESTS / 'test_ENV40.py')
    env40 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(env40)
    toc = env40.toc_entries(d, None)
    assert len(toc) == 25, len(toc)
    assert all('Конец первой пары' not in e['text'] for e in toc)
    assert any(e['text'] == 'Superiority Tests (тест на превосходство)' for e in toc)
    assert not any(e['text'] == 'Non-inferiority Tests (тест не меньшей эффективности)' for e in toc)

    from test_ENV26 import _headless, _evaluate, _wait, _static_server
    with _headless() as cdp, _static_server(built_site.out / 'env') as base:
        cdp.call('Page.navigate', {'url': base + '/read.html#l02'})
        assert _wait(cdp, "document.querySelectorAll('.cell').length > 100", 90)
        assert _wait(cdp, "document.querySelectorAll('.box[data-box=\"walkthrough\"]').length === 14", 60)
        got = _evaluate(cdp, r"""(() => {
          document.querySelectorAll('details.code-block').forEach(d => d.open = true);
          const boxEls = Array.from(document.querySelectorAll('.box[data-box="walkthrough"]'));
          const boxes = boxEls.map(b => ({id: b.closest('.cell').id,
            label: b.querySelector('.box-label') ? b.querySelector('.box-label').textContent.trim() : null,
            paras: b.querySelectorAll('p:not(.box-label)').length}));
          const cellText = id => { const c = document.getElementById(id); return c ? c.innerText : ''; };
          return {cells: document.querySelectorAll('.cell').length, boxes,
            codeBlocks: document.querySelectorAll('details.code-block').length,
            katex: document.querySelectorAll('.katex-display').length,
            overflow: Array.from(document.querySelectorAll('.katex-display')).map(e => ({id: e.closest('.cell') ? e.closest('.cell').id : '', sw: e.scrollWidth, cw: e.clientWidth, over: e.scrollWidth > e.clientWidth + 1})).filter(x => x.over),
            tables: document.querySelectorAll('.cell table').length,
            pan: document.querySelectorAll('.frames-panel').length,
            ranges: document.querySelectorAll('input[type=range]').length,
            interactive: document.querySelectorAll('.cell-interactive').length,
            widgetViews: [42, 48].map(i => document.querySelectorAll('#cell-' + i + ' .widget-view').length),
            img107: document.querySelectorAll('#cell-107 img').length,
            img111: document.querySelectorAll('#cell-110 img').length,
            imgCell111: (() => { const e = document.querySelector('#cell-110 img'); return e ? {src: e.getAttribute('src'), alt: e.getAttribute('alt'), width: e.getAttribute('width')} : null; })(),
            d97: document.querySelectorAll('#cell-97 details.code-block').length,
            d122: document.querySelectorAll('#cell-122 details').length,
            d125: document.querySelectorAll('#cell-125 details').length,
            sum125: document.querySelector('#cell-125 details summary') ? document.querySelector('#cell-125 details summary').textContent.trim() : null,
            text: document.body.innerText,
            t17: cellText('cell-17'), t104: cellText('cell-104'), t109: cellText('cell-109'), t113: cellText('cell-113'),
            t115: cellText('cell-115'), t120: cellText('cell-120'), t121: cellText('cell-121'), t124: cellText('cell-124')};
        })()""")
        urls = cdp.urls()
        bad_urls = [u for u in urls if '/api/' in u or u.startswith('ws://') or u.startswith('wss://') or 'server.json' in u]
        assert not [f for f in cdp.http_failures() if not f[1].endswith('/favicon.ico')], cdp.http_failures()
    assert got['cells'] == 124, got['cells']
    assert [b['id'] for b in got['boxes']] == ['cell-19', 'cell-23', 'cell-40', 'cell-44', 'cell-49', 'cell-59', 'cell-67', 'cell-76', 'cell-84', 'cell-87', 'cell-92', 'cell-98', 'cell-102', 'cell-113'], got['boxes']
    assert all(b['label'] == 'Что показывает вывод' and b['paras'] == 1 for b in got['boxes'])
    assert got['codeBlocks'] == 21 and got['katex'] == 34
    assert [(x['id'], x['sw'], x['cw']) for x in got['overflow']] == [('cell-32', 955, 874), ('cell-46', 994, 906)], got['overflow']
    assert got['tables'] == 5 and got['pan'] == 0 and got['ranges'] == 0 and got['interactive'] == 2
    assert all(x >= 1 for x in got['widgetViews']), got['widgetViews']
    assert got['img107'] >= 1 and got['img111'] >= 1
    assert got['imgCell111'] and got['imgCell111']['src'].endswith('assets/l02_peeking.gif')
    assert got['imgCell111']['width'] == '100%'
    assert got['d97'] >= 1 and got['d122'] >= 1 and got['d125'] >= 1 and got['sum125'] == 'Разбор'
    assert got['t17'].startswith('Три типа тестов по цели') and 'Superiority Tests (тест на превосходство)' in got['t17']
    assert 'Non-inferiority Tests (тест не меньшей эффективности)' in got['t17'] and 'Equivalence Tests (тест на эквивалентность)' in got['t17']
    for bad in ('Futility', 'бесперспективность', '2. **Non-inferiority', 'Конец первой пары', 'Вторая пара начинается', 'Run before', 'Run All Above', 'SEED_B12A_02'):
        assert bad not in got['text'], bad
    assert got['text'].count('Non-inferiority Tests (тест не меньшей эффективности)') >= 1
    for w in ('Подглядывание (peeking)', 'Peeking (подглядывание)', '21.4%', 'Итоги', 'SEED_TASK'):
        assert w in got['text'], w
    assert bad_urls == [], bad_urls

def test_l02_01f_05_boundaries_and_reports():
    out = subprocess.check_output(['git', 'diff', '--name-only', MAIN_HTC, '--', 'env', 'practice-kit', 'figures',
                                   'assets', 'tests/test_L01_04.py', 'tests/test_L01_09.py', 'tests/l0104_registry.json',
                                   'tests/test_P1_06.py', 'tests/test_P1_04_lecture.py',
                                                                      'README.md'], cwd=ROOT).decode().splitlines()
    # PLAN-REG-2/3 в main после интеграции L02-01z законно изменил эти два не-L02 файла;
    # иных изменений в защищаемых зонах быть не должно (L02-01z, приёмка 2027-01-02).
    assert set(out) <= {'env/schema_convert.py', 'practice-kit/kit/export.py', 'env/build.py', 'env/js/read.js', 'tests/test_P1_04_lecture.py'}, out
    touched = subprocess.check_output(['git', 'diff', '--name-only', MAIN_HTC, '--',
                                       '1. Дизайн и анализ экспериментов'], cwd=ROOT).decode().splitlines()
    # PLAN-REG-2/3 в main также законно изменил bank-документы; лекция 02 — единственная
    # изменённая лекция, иных файлов в доменной папке нет (L02-01z, приёмка 2027-01-02).
    assert set(touched) == {REL}, touched
    assert (ROOT / 'reports' / 'coder-L02-01f.md').exists()


# ---------------------------------------------------------------- L02-02b helpers

def _remap_old(i):
    """Старый индекс (принятый a, 128 cells) → новый индекс после удаления [68]."""
    return i if i < 68 else i - 1


def _align_to_base(actual_cells, base_cells):
    """Новый список (127) → индексно-выровненный по base (128): [68] b15-session-break берётся из базы."""
    out = []
    it = iter(actual_cells)
    for b in base_cells:
        if _cid(b) == 'b15-session-break':
            out.append(b)
        else:
            out.append(next(it))
    return out
