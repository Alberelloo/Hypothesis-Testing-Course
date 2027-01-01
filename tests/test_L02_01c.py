# -*- coding: utf-8 -*-
"""L02-01c — слой STYLE-01 для лекции 02: виды тестов, формализация A/B, метрики, графики 18–30."""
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
BASE_REV = '5189cfc2'
CHANGED = [19, 21, 23, 25, 28, 30]
PROTECTED = (17, 31, 32)
TARGETS = {19: '**Что показывает вывод.** Один и тот же график успешного исхода читается по-разному в зависимости от цели: для superiority интервал должен быть правее $+\\delta$, для non-inferiority — правее $-\\delta$, а для equivalence — целиком внутри $(-\\delta, +\\delta)$. Поэтому до теста выбирают цель и границу $\\delta$.\n\n- **Superiority:** $H_0: \\mu_{new}-\\mu_{ref} \\le \\delta$, $H_1: \\mu_{new}-\\mu_{ref} > \\delta$ — превосходство над эталоном.\n- **Non-inferiority:** $H_0: \\mu_{new}-\\mu_{ref} \\le -\\delta$, $H_1: \\mu_{new}-\\mu_{ref} > -\\delta$ — не хуже эталона на границу $\\delta$.\n- **Equivalence:** $H_0$ — разница вне $(-\\delta, +\\delta)$, $H_1$ — внутри интервала эквивалентности.', 21: '**Односторонние тесты (One-sided).** Альтернативная гипотеза предполагает, что параметр больше или меньше заданного значения (знаки «>» или «<»). В зависимости от направления эффекта тест бывает левосторонним (left-tailed) или правосторонним (right-tailed).\n\nПрименяют, когда:\n- интересует только одна сторона отклонения — например, только рост или только падение;\n- решение не изменится, если эффект окажется в другую сторону.\n\nНаправление выбирают до теста. После просмотра данных выбирать его нельзя: фактическая ошибка I рода удвоится.\n\nПримеры:\n\n1. Новая версия выдачи повышает среднюю выручку на пользователя по сравнению со стандартной:\n$$\n\\begin{cases}\nH_0: \\mu_{new} \\le \\mu_{stand} \\\\\nH_1: \\mu_{new} > \\mu_{stand}\n\\end{cases}\n$$\n\n2. Новое устройство работает быстрее старого:\n$$\n\\begin{cases}\nH_0: \\text{time}_{new} \\ge \\text{time}_{stand} \\\\\nH_1: \\text{time}_{new} < \\text{time}_{stand}\n\\end{cases}\n$$\n\n3. Уровень удовлетворённости клиентов повысился:\n$$\n\\begin{cases}\nH_0: \\text{satisfaction}_{new} \\le \\text{satisfaction}_{stand} \\\\\nH_1: \\text{satisfaction}_{new} > \\text{satisfaction}_{stand}\n\\end{cases}\n$$\n\n**Двусторонние тесты (Two-sided).** Альтернативная гипотеза утверждает, что параметр не равен заданному значению (знак «≠»). Применяют, когда важно заметить различие в любую сторону — рост или падение.\n\nПримеры:\n\n1. Среднее значение отличается от заданного уровня:\n$$\n\\begin{cases}\nH_0: \\mu = \\mu_0 \\\\\nH_1: \\mu \\neq \\mu_0\n\\end{cases}\n$$\n\n2. Две версии продукта дают разный средний результат:\n$$\n\\begin{cases}\nH_0: \\mu_1 = \\mu_2 \\\\\nH_1: \\mu_1 \\neq \\mu_2\n\\end{cases}\n$$\n\n3. Уровень удержания после изменения отличается от исходного:\n$$\n\\begin{cases}\nH_0: \\text{retention}_{new} = \\text{retention}_{stand} \\\\\nH_1: \\text{retention}_{new} \\neq \\text{retention}_{stand}\n\\end{cases}\n$$', 23: '**Что показывает вывод.** При двустороннем тесте ошибка I рода делится между двумя хвостами (по $\\alpha/2$), а при одностороннем весь уровень $\\alpha$ приходится на один хвост. Поэтому направление альтернативы выбирают до теста: выбирать его после просмотра данных нельзя — фактическая ошибка I рода удвоится.', 25: '**Фиксированный план (Fixed-Horizon Design).** Параметры теста — размер выборки, момент анализа, основная метрика — заданы до старта и не меняются. Анализ один, после набора запланированной выборки.\n- **Когда применять:** когда можно сразу набрать нужную выборку, риски изучены и не нужна досрочная остановка; важны простота и прозрачность.\n- **Методы:** t-тест, z-тест, χ²-тест, точный тест Фишера.\n- **Пример:** тест новой кнопки на странице товара; анализ после набора запланированной выборки.\n\n**Последовательные тесты (Sequential Designs).** Данные анализируют несколько раз по мере поступления — после заранее заданных объёмов данных или через промежутки времени. Можно досрочно остановить тест при явной пользе, неэффективности или вреде.\n- **Когда применять:** когда метрика ценная и долгосрочная, тест долгий или дорогой, нужна ранняя остановка.\n- **Методы:** SPRT/mSPRT, Always Valid Inference, Group Sequential Testing.\n- **Пример:** тест новой программы лояльности с промежуточными анализами на заранее заданных промежутках времени; при значимом падении удержания тест останавливают досрочно.\n\n**Адаптивные дизайны (Adaptive Designs).** Параметры исследования меняют по заранее заданным правилам на основе промежуточных данных, обычно «слепых» по воздействию; нужен строгий статистический контроль.\n- **Когда применять:** при высокой неопределённости в эффекте или дисперсии, необходимости оптимизировать вариант или сегмент, ограниченных ресурсах.\n- **Методы:** адаптация размера выборки (SSR), adaptive seamless designs, переключение основной метрики, обогащение популяции, байесовские адаптивные дизайны.\n- **Пример:** адаптивное перераспределение трафика между несколькими баннерами (multi-armed bandit); SSR для редкой метрики; фокус на сегменте с высокой исторической частотой покупок.\n\n**Сравнение стратегий**\n\n| Характеристика | Фиксированный план | Последовательный дизайн | Адаптивный дизайн |\n|---|---|---|---|\n| Основная черта | • параметры заданы заранее<br>• один анализ в конце | • несколько запланированных анализов<br>• возможна досрочная остановка | • параметры меняют по правилам<br>• несколько этапов |\n| Главная цель | • простота и прозрачность | • ранняя остановка при вреде или пользе<br>• экономия времени и ресурсов | • гибкость и эффективность<br>• ускорение |\n| Сложность | • низкая | • умеренная | • высокая |\n| Статистический контроль | • простой | • границы ошибок I и II рода | • комбинированные методы и байесовские подходы |', 28: 'Формализация A/B-теста начинается с пары гипотез. Нулевая гипотеза $H_0$ — утверждение об отсутствии эффекта: например, средние в тестовой и контрольной группах равны, $\\mu_t=\\mu_c$, или разница $\\mu_t-\\mu_c=0$. Её мы стремимся опровергнуть. Альтернативная $H_1$ — утверждение о наличии эффекта: $\\mu_t \\neq \\mu_c$ для двустороннего теста, $\\mu_t > \\mu_c$ для одностороннего или относительный эффект $(\\mu_t-\\mu_c)/\\mu_c \\neq 0$.\n\nДалее фиксируют:\n\n1. **Ошибки I и II рода.** $\\alpha$ — риск отвергнуть верную $H_0$, $\\beta$ — не отвергнуть верную $H_1$; это баланс между внедрением неэффективного изменения и пропуском полезного.\n2. **Статистический критерий.** Он должен подходить к распределению данных (предпосылки не нарушены), удерживать ошибки в номинальных границах и по возможности быть самым мощным.\n3. **Размер выборки.** Он определяется минимальным эффектом, который хотим надёжно обнаружить.\n4. **Статистики на данных.** Считают точечные оценки метрик, разницу или отношение метрик, тестовую статистику, p-value и доверительный интервал.\n5. **Решение.** Если p-value меньше $\\alpha$, $H_0$ отвергается. Если ноль не попадает в доверительный интервал разницы, это также означает статистически значимый эффект.\n\nДоверительный интервал полезнее p-value для интерпретации: он показывает не только факт значимости, но и величину эффекта с точностью. Незначимый результат не означает «эффекта нет»: корректная формулировка — «если эффект и есть, он находится в определённых границах».', 30: '- **По цели:** success — метрики, которые хотим улучшить; guardrail — не должны упасть более чем на заданный уровень; deterioration — не должны упасть вообще; quality — метрики здоровья тестирования.\n- **По гранулярности:** user-level — считаются на пользователя и усредняются по единицам; ratio — отношение событий; события одного пользователя зависимы.\n- **Для ratio:** дисперсия считается на уровне единицы рандомизации — дельта-метод или бутстреп по пользователям.\n- **Чувствительность:** чем она выше, тем меньшая выборка нужна; её проверяют на прошедших A/B-тестах и через прокси-метрики.\n- **Связь с гипотезой:** success — superiority, guardrail — non-inferiority, deterioration — inferiority. Подробнее о границах — в лекции о guardrail-метриках.'}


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

def test_l02_01c_01_structure_and_protected():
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

def test_l02_01c_02_texts_boxes_table_formalization():
    cells = _nb()['cells']
    for i, target in TARGETS.items():
        assert _src(cells[i]) == target, i
    # [19]: box-абзац + 3 bullet с формулами
    s19 = _src(cells[19])
    assert s19.startswith('**Что показывает вывод.** ')
    blocks = _paras(s19)
    assert len(blocks) == 2
    for w in ('- **Superiority:**', '- **Non-inferiority:**', '- **Equivalence:**', 'H_0:', 'H_1:', '\\delta'):
        assert w in blocks[1], w
    assert len([ln for ln in blocks[1].split('\n') if ln.startswith('- **')]) == 3
    # [23]: ровно один абзац-бокс
    s23 = _src(cells[23])
    assert s23.startswith('**Что показывает вывод.** ') and len(_paras(s23)) == 1 and '\n' not in s23
    assert '\\alpha/2' in s23 and 'удвоится' in s23
    # [21]: 6 display-формул, без медицинских примеров/старого хвоста
    s21 = _src(cells[21])
    assert len(re.findall(r'\$\$(.*?)\$\$', s21, re.S)) == 6
    assert '**Односторонние тесты (One-sided).**' in s21 and '**Двусторонние тесты (Two-sided).**' in s21
    assert '###' not in s21
    for bad in ('лечения', 'холестерин', 'Визуально разница между этими тестами выражается'):
        assert bad not in s21, bad
    assert 'устройство' in s21
    # [25]: 3 блока + таблица 4×5 с bullet-ячейками
    s25 = _src(cells[25])
    for h in ('**Фиксированный план (Fixed-Horizon Design).**', '**Последовательные тесты (Sequential Designs).**',
              '**Адаптивные дизайны (Adaptive Designs).**', '**Сравнение стратегий**'):
        assert h in s25, h
    for w in ('- **Когда применять:**', '- **Методы:**', '- **Пример:**'):
        assert s25.count(w) == 3, (w, s25.count(w))
    lines = s25.split('\n')
    hdr = '| Характеристика | Фиксированный план | Последовательный дизайн | Адаптивный дизайн |'
    assert hdr in lines
    start = lines.index(hdr)
    assert re.fullmatch(r'\|(?:\s*:?-{3,}:?\s*\|){4}', lines[start + 1].strip())
    rows = []
    for ln in lines[start + 2:]:
        if not ln.startswith('|'):
            break
        rows.append([x.strip() for x in ln.strip().strip('|').split('|')])
    assert len(rows) == 4 and all(len(r) == 4 for r in rows), rows
    assert [r[0] for r in rows] == ['Основная черта', 'Главная цель', 'Сложность', 'Статистический контроль']
    for r in rows:
        for v in r[1:]:
            assert v.startswith('• '), v
            for part in v.split('<br>'):
                assert part.startswith('• '), part
        for bad in ('<ul', '<li'):
            assert bad not in '\n'.join(r), bad
    for bad in ('Кол-во анализов', 'Лучше всего для', '2 недели', '1/2/3', '5 баннеров', '1000 заявок', 'месяца'):
        assert bad not in s25, bad
    # [28]: без display, 5 шагов
    s28 = _src(cells[28])
    assert '$$' not in s28 and '$H_0$' in s28 and '$H_1$' in s28
    assert len([ln for ln in s28.split('\n') if re.match(r'^\d+\. \*\*', ln)]) == 5
    for bad in ('+10±5М', 'Подробнее об этом будет рассказано далее', '###'):
        assert bad not in s28, bad
    assert 'Доверительный интервал полезнее p-value' in s28
    # [30]: 5 bullet без временных отсылок и линеаризации
    s30 = _src(cells[30])
    assert len([ln for ln in s30.split('\n') if ln.startswith('- **')]) == 5
    for bad in ('позже в курсе', 'занятие 04', 'линеаризация', '2026'):
        assert bad not in s30, bad
    assert 'дельта-метод' in s30
    # длины и отсутствие новых чисел/ссылок
    for i, lim in ((19, 800), (21, 2600), (23, 450), (25, 3800), (28, 2300), (30, 850)):
        assert len(_src(cells[i])) <= lim, (i, len(_src(cells[i])))
        assert 'http://' not in _src(cells[i]) and 'https://' not in _src(cells[i]), i
    for i in (19, 21, 23, 25, 28, 30):
        assert not re.search(r'\d+[.,]\d+|\d+\s*%', _src(cells[i])), i


# ---------------------------------------------------------------- INV-03

def test_l02_01c_03_registries_and_guards():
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
    mut['cells'][19].setdefault('metadata', {})['x'] = 1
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
    expected_changed = [2, 4, 5, 6, 7, 8, 9, 10, 12, 13, 16, 17, 18, 19, 21, 22, 23, 25, 28, 30, 32, 35, 42, 48, 58, 66, 76, 84, 87, 92, 98, 102, 108, 112]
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
    assert pr['numcheck_before']['02'] == expected_nc


# ---------------------------------------------------------------- INV-04

def test_l02_01c_04_build_and_headless(built_site):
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
        assert _wait(cdp, "document.querySelectorAll('.box[data-box=\"walkthrough\"]').length >= 3", 60)
        got = _evaluate(cdp, r"""(() => {
          const boxEls = Array.from(document.querySelectorAll('.box[data-box="walkthrough"]'));
          const boxes = boxEls.map(b => ({id: b.closest('.cell').id,
            label: b.querySelector('.box-label') ? b.querySelector('.box-label').textContent.trim() : null,
            paras: b.querySelectorAll('p:not(.box-label)').length}));
          const table = document.querySelector('#cell-25 table');
          const trs = table ? Array.from(table.querySelectorAll('tr')) : [];
          const rows = trs.map(tr => Array.from(tr.querySelectorAll('th,td')).map(td => ({text: td.innerText.trim(), html: td.innerHTML})));
          const cellText = id => { const c = document.getElementById(id); return c ? c.innerText : ''; };
          return {boxes, codeBlocks: document.querySelectorAll('details.code-block').length,
            katex: document.querySelectorAll('.katex-display').length,
            overflow: Array.from(document.querySelectorAll('.katex-display')).map(e => ({id: e.closest('.cell') ? e.closest('.cell').id : '', over: e.scrollWidth > e.clientWidth + 1})).filter(x => x.over),
            tables: document.querySelectorAll('.cell table').length,
            pan: document.querySelectorAll('.frames-panel').length,
            ranges: document.querySelectorAll('input[type=range]').length,
            tableRows: trs.length, rows,
            tableUlLi: table ? table.querySelectorAll('ul, li').length : -1,
            rawBr: table ? Array.from(table.querySelectorAll('td')).some(td => td.innerText.includes('<br>')) : null,
            text: document.body.innerText,
            t21: cellText('cell-21'), t25: cellText('cell-25'), t28: cellText('cell-28'), t30: cellText('cell-30')};
        })()""")
        urls = cdp.urls()
        bad_urls = [u for u in urls if '/api/' in u or u.startswith('ws://') or u.startswith('wss://') or 'server.json' in u]
        assert not [f for f in cdp.http_failures() if not f[1].endswith('/favicon.ico')], cdp.http_failures()
    by_box = {b['id']: b for b in got['boxes']}
    assert {'cell-19', 'cell-23', 'cell-99'} <= set(by_box), got['boxes']
    for bid in ('cell-19', 'cell-23'):
        assert by_box[bid]['label'] == 'Что показывает вывод' and by_box[bid]['paras'] == 1, by_box[bid]
    assert by_box['cell-99']['label'] == 'Что показывает вывод' and by_box['cell-99']['paras'] >= 1
    assert all(b['label'] == 'Что показывает вывод' for b in got['boxes'])
    assert got['codeBlocks'] == 21 and got['katex'] == 35
    assert {x['id'] for x in got['overflow']} == {'cell-32'}, got['overflow']
    assert got['tables'] == 5 and got['pan'] == 0 and got['ranges'] == 0
    assert got['tableRows'] == 5 and all(len(r) == 4 for r in got['rows']), got['rows']
    for r in got['rows'][1:]:
        for td in r[1:]:
            assert td['text'].startswith('• '), td
            assert '<br>' not in td['text'], td
    assert got['tableUlLi'] == 0 and got['rawBr'] is False
    for w in ('Один и тот же график успешного исхода читается по-разному',
              'При двустороннем тесте ошибка I рода делится между двумя хвостами',
              'Фиксированный план (Fixed-Horizon Design)', 'Формализация A/B-теста начинается с пары гипотез',
              'По гранулярности: user-level', 'Направленность альтернативной гипотезы'):
        assert w in got['text'], w
    for cell_key, bad in (('t21', 'Визуально разница между этими тестами выражается'), ('t21', 'холестерин'),
                          ('t25', 'Кол-во анализов'), ('t25', 'Лучше всего для'), ('t28', 'Подробнее об этом будет рассказано далее'),
                          ('t28', '+10±5М'), ('t30', 'занятие 04'), ('t30', 'линеаризация'), ('t30', 'позже в курсе')):
        assert bad not in got[cell_key], (cell_key, bad)
    assert bad_urls == [], bad_urls


# ---------------------------------------------------------------- INV-05

def test_l02_01c_05_boundaries_and_reports():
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
    assert (ROOT / 'reports' / 'coder-L02-01c.md').exists()
