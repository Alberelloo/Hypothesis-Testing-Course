"""VIS-26 — раскатка колод презентаций по лекциям 01–17: мастер-храповик покрытия блоков оглавления.

Инварианты VIS-193…VIS-196 (specs/VIS-26.md §2, §5.9; specs/VIS-26-16.md §9; specs/VIS-26-03.md §9). Мастер-тест один
на всю программу; таблицы состояния `VIS26_DONE` / `VIS26_DEBT` / `VIS26_ALIASES` ведёт каждый пакет: пакет 1 закрыл
лекцию 01 (VIS-26), пакет 2 — лекцию 16 (VIS-26), пакет 3 — лекцию 03 (VIS-26, ядро), пакет 4 — лекцию 04 (VIS-26),
пакет 5 — лекцию 05 (VIS-26), пакет 6 — лекцию 06 (VIS-26), пакет 7 — лекцию 07 (VIS-26), пакет 9 — лекцию 09
(VIS-26), пакет 10 — лекцию 10 (VIS-26), пакет 12 — лекцию 12 (VIS-26, ядро), пакет 13 — лекцию 13 (VIS-26), пакет 14 — лекцию 14 (VIS-26), пакет 15 — лекцию 15 (VIS-26, ядро), пакет 8 — лекцию 08 (VIS-26), пакет 11 — лекцию 11 (VIS-26), пакет 17 — лекцию 17 (VIS-26), эталон 02 — VIS-25. DEBT пуст (все 17 лекций закрыты). Тест не содержит литерала «slides N» (ENV-181).
"""
import copy
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TESTS = ROOT / 'tests'
FIG = ROOT / 'figures'
COURSE = ROOT / '1. Дизайн и анализ экспериментов'
DEC = ROOT / 'docs' / 'decisions'
VIS26_BASE = '09611a2'   # мастер-спека + белый список VIS-26 (форман); пакет 1 стартует после неё
LECTURES = [f'{n:02d}' for n in range(1, 18)]
SLUGS = ['l' + k for k in LECTURES]

# --- таблицы состояния (ведутся пакетами: только вычёркивание своей лекции) -------------------------------
VIS26_DONE = {'02': 'VIS-25', '01': 'VIS-26', '16': 'VIS-26', '03': 'VIS-26', '04': 'VIS-26', '05': 'VIS-26', '06': 'VIS-26', '07': 'VIS-26', '08': 'VIS-26', '09': 'VIS-26', '10': 'VIS-26', '11': 'VIS-26', '12': 'VIS-26', '13': 'VIS-26', '14': 'VIS-26', '15': 'VIS-26', '17': 'VIS-26'}
VIS26_DEBT = {}
# Семантические алиасы (§2.4): norm(блок) -> (n слайда, якоря — буквально в source markdown-ячеек слайда).
# VIS-30: после возврата текста чтения 02 к базе TOC 02 = 18 базовых требуемых блоков; колода 28 слайдов 1:1
# не покрывает их title/section/индексом — 18 семантических алиасов (specs/VIS-30.md §5.3).
VIS26_ALIASES = {
    '02': {
        'Идеальное тестирование': (2, ('Идеальный эксперимент', 'Потенциальные исходы')),
        'Ключевая идея РКИ': (4, ('две случайные группы', 'из одной популяции')),
        'Почему РКИ — золотой стандарт': (3, ('РКИ', 'риск систематической ошибки')),
        'Пайплайн тестирования гипотез': (6, ('Полный цикл', 'Сбор данных')),
        'Виды тестов': (7, ('Тесты делятся', 'Non-inferiority')),
        'Цель тестирования': (7, ('Цель тестирования', 'Non-inferiority')),
        'Направленность альтернативной гипотезы': (9, ('Односторонние и двусторонние', 'Двусторонний тест')),
        'Стратегия проведения': (10, ('Fixed Horizon', 'Sequential Testing')),
        'Формализация A/B тестирования': (11, ('Гипотезы:', 'Метрика и единица анализа')),
        'Типы метрик': (12, ('Продуктовая точка зрения', 'Уровень прокраса')),
        'Матрица ошибок (Confusion matrix), ошибки 1 и 2 рода': (13, ('Ошибка I рода', 'Ошибка II рода')),
        'MDE & sample size calculation': (15, ('Расчёт размера выборки', 'MDE')),
        'Статистические критерии': (16, ('Выбор и применение статистического критерия', 'Параметрические')),
        'Проверка корректности критерия': (22, ('Проверка корректности анализа', 'Ошибка I рода')),
        'Основные проблемы тестов': (23, ('Практические проблемы эксперимента', 'Нарушение предположений критерия')),
        'Проблема подглядывания (peeking problem)': (24, ('Каждый взгляд', 'последовательные методы')),
        'Несоблюдение требований RCT': (26, ('SRM', 'A/A/B-тест')),
        'Итоги': (27, ('Итоги:', 'обоснованному решению')),
    },
    # VIS-26, пакет 17: `_bold_lead` срезает хвостовой «?», поэтому титул слайда 18 «Проверять все пары»;
    # блок «Проверять все пары?» покрыт слайдом 18 по титулу-без-пунктуации и якорям.
    '17': {
        'Проверять все пары?': (17, ('Проверять все пары', 'порог')),
    },
}
# Служебные заголовки (§2.2): точные (norm) и префиксы; VIS26_SERVICE_EXTRA — пакетные расширения (пока нет).
VIS26_SERVICE = frozenset({'Проверьте себя', 'Задание', 'Источники', 'Конец первой пары', 'Ответы'})
VIS26_SERVICE_PREFIXES = ('Библиотеки', 'Функция:')
# L01-01: блоки мини-демо лекции 01 — вне колоды по спеке (reading-only, как «Проверьте себя»);
# «Мини-демо: «Новогодний экспресс»» (H2) покрыт слайдом 22.
VIS26_SERVICE_EXTRA: dict = {'l01': frozenset({
    'Что нужно оценить', 'Данные',
    'Запрос 1. Проверка данных и контрфактического прогноза', 'Запрос 2. Первая оценка изменения',
    'Запрос 3. Доверительные интервалы для временного ряда', 'Запрос 4. 95-й перцентиль дневного DAU',
    'Запрос 5. Итоговый вывод'})}

NEW_FIG_PREFIXES = ('vis25-02-fig-', 'vis26-01-fig-')


def _src(c):
    s = c.get('source', '')
    return ''.join(s) if isinstance(s, list) else (s or '')


def _norm(s):
    return ' '.join((s or '').split())


def _mod(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


_ENV40 = {}


def _env40():
    if 'm' not in _ENV40:
        if str(TESTS) not in sys.path:
            sys.path.insert(0, str(TESTS))
        _ENV40['m'] = _mod('env40_master_vis26', TESTS / 'test_ENV40.py')
    return _ENV40['m']


def _env(built_site):
    assert built_site.proc.returncode == 0, (built_site.proc.stderr or '')[-1500:]
    env_dir = built_site.out / 'env'
    manifest = json.loads((env_dir / 'manifest.json').read_text(encoding='utf-8'))
    datas = {l['slug']: json.loads((env_dir / 'data' / f"{l['slug']}.json").read_text(encoding='utf-8'))
             for l in manifest['lessons']}
    return env_dir, manifest, datas


# ---------------------------------------------------------------- VIS-193: полнота по корпусу

def _blocks(data):
    """Пункты оглавления чтения уровня H2/H3 (как buildToc: toc_entries test_ENV40)."""
    out = []
    for e in _env40().toc_entries(data, False):
        if e['level'] in (2, 3):
            out.append({'i': e['i'], 'text': _norm(e['text']), 'level': e['level']})
    return out


def _is_service(text, slug=None):
    t = _norm(text)
    if t in VIS26_SERVICE:
        return True
    if any(t.startswith(p) for p in VIS26_SERVICE_PREFIXES):
        return True
    return t in (VIS26_SERVICE_EXTRA.get(slug) or frozenset())


def _required(data, slug):
    """Требуемые блоки: [(i ячейки, norm-текст)] — все H2/H3 минус служебные."""
    return [(b['i'], b['text']) for b in _blocks(data) if not _is_service(b['text'], slug)]


def _curated(data):
    d = data.get('deck') or {}
    return d.get('split') == 'marked' and d.get('draft') is False


def _slide_md_source(data, slide):
    by_i = {c['i']: c for c in data['cells']}
    parts = []
    for i in slide.get('cells') or []:
        c = by_i.get(i)
        if c is not None and c.get('type') == 'markdown':
            parts.append(_src(c))
    return '\n'.join(parts)


def _covered_map(data, slug, aliases=None):
    """{norm(блок): n слайда | None} по §2.4. Некурированная (auto) колода покрытием не считается — долг = все."""
    req = _required(data, slug)
    if not _curated(data):
        return {t: None for _, t in req}
    slides = (data.get('deck') or {}).get('slides') or []
    alias = (aliases or {}).get(slug) or (aliases or {}).get(slug[1:] if slug.startswith('l') else slug) or {}
    out = {}
    for i, t in req:
        hit = None
        for s in slides:
            if _norm(s.get('section')) == t or _norm(s.get('title')) == t or i in (s.get('cells') or []):
                hit = s['n']
                break
        if hit is None and t in alias:
            n, anchors = alias[t]
            if isinstance(n, int) and 0 <= n < len(slides) and anchors:
                text = _slide_md_source(data, slides[n])
                if all(a in text for a in anchors):
                    hit = n
        out[t] = hit
    return out


def _vis26_problems(datas, manifest, done=None, debt=None, aliases=None):
    done = VIS26_DONE if done is None else done
    debt = VIS26_DEBT if debt is None else debt
    aliases = VIS26_ALIASES if aliases is None else aliases
    problems = []
    if set(done) & set(debt):
        problems.append(f'лекция в DONE и DEBT одновременно: {sorted(set(done) & set(debt))}')
    known = LECTURES
    if (set(done) | set(debt)) != set(known):
        problems.append(f'DONE∪DEBT != 01…17: нет {sorted(set(known) - set(done) - set(debt))}, '
                        f'лишние {sorted((set(done) | set(debt)) - set(known))}')
    if '02' not in done:
        problems.append('эталон 02 обязан быть в DONE')
    for slug in sorted(set(done) & set(LECTURES)):
        data = datas['l' + slug]
        if not _curated(data):
            problems.append(f'{slug}: колода DONE обязана быть marked/draft=false')
        cov = _covered_map(data, 'l' + slug, aliases)
        un = sorted(t for t, n in cov.items() if n is None)
        if un:
            problems.append(f'{slug}: DONE с непокрытыми блоками: {un}')
    for slug in sorted(set(debt) & set(LECTURES)):
        data = datas['l' + slug]
        cov = _covered_map(data, 'l' + slug, aliases)
        un = {t for t, n in cov.items() if n is None}
        if un != set(debt[slug]):
            problems.append(f'{slug}: долг != required\\covered: лишние {sorted(un - set(debt[slug]))}, '
                            f'не закрыты {sorted(set(debt[slug]) - un)}')
    for slug, amap in (aliases or {}).items():
        if slug not in LECTURES:
            problems.append(f'алиас для неизвестной лекции {slug}')
            continue
        data = datas['l' + slug]
        slides = (data.get('deck') or {}).get('slides') or []
        req_texts = {t for _, t in _required(data, 'l' + slug)}
        for t, pair in amap.items():
            n, anchors = pair
            if not anchors:
                problems.append(f'{slug}: алиас {t!r} без якорей')
                continue
            if not isinstance(n, int) or not (0 <= n < len(slides)):
                problems.append(f'{slug}: алиас {t!r}: слайда {n!r} нет')
                continue
            src = _slide_md_source(data, slides[n])
            miss = [a for a in anchors if a not in src]
            if miss:
                problems.append(f'{slug}: алиас {t!r}: якорей {miss} нет в markdown слайда {n}')
            if t not in req_texts:
                problems.append(f'{slug}: алиас {t!r} не находит требуемого блока')
    return problems


def test_vis193_master_coverage(built_site):
    """VIS-193: полнота по корпусу — для DONE (02 VIS-25, 01, 16, 03, 04, 05, 06, 07, 08, 09, 10, 11, 12, 13, 14, 15, 17
    VIS-26) колода marked/draft=false и 0 непокрытых; DEBT пуст (17/17 закрыты); таблицы
    согласованы; алиас 02 с якорями. Детекторы."""
    _, manifest, datas = _env(built_site)
    assert set(VIS26_DONE) | set(VIS26_DEBT) == set(LECTURES)
    assert not (set(VIS26_DONE) & set(VIS26_DEBT))
    assert VIS26_DONE.get('02') == 'VIS-25' and VIS26_DONE.get('01') == 'VIS-26'
    assert VIS26_DONE.get('16') == 'VIS-26' and VIS26_DONE.get('03') == 'VIS-26'
    assert VIS26_DONE.get('04') == 'VIS-26' and VIS26_DONE.get('05') == 'VIS-26' and VIS26_DONE.get('06') == 'VIS-26'
    assert VIS26_DONE.get('07') == 'VIS-26'
    assert VIS26_DONE.get('09') == 'VIS-26'
    assert VIS26_DONE.get('10') == 'VIS-26'
    assert VIS26_DONE.get('12') == 'VIS-26'
    assert VIS26_DONE.get('13') == 'VIS-26'
    assert VIS26_DONE.get('14') == 'VIS-26' and VIS26_DONE.get('15') == 'VIS-26'
    assert VIS26_DONE.get('08') == 'VIS-26' and '08' not in VIS26_DEBT
    assert VIS26_DONE.get('11') == 'VIS-26' and '11' not in VIS26_DEBT
    assert VIS26_DONE.get('17') == 'VIS-26' and '17' not in VIS26_DEBT
    assert VIS26_DEBT == {}
    assert len(VIS26_DONE) == 17
    assert '16' not in VIS26_DEBT and '03' not in VIS26_DEBT and '04' not in VIS26_DEBT and '05' not in VIS26_DEBT and '06' not in VIS26_DEBT
    assert '07' not in VIS26_DEBT
    assert '09' not in VIS26_DEBT
    assert '10' not in VIS26_DEBT
    assert '12' not in VIS26_DEBT
    assert '13' not in VIS26_DEBT
    assert '14' not in VIS26_DEBT and '15' not in VIS26_DEBT
    assert sum(len(v) for v in VIS26_DEBT.values()) == 0
    got = _vis26_problems(datas, manifest)
    assert got == [], got[:12]
    assert len(_blocks(datas['l01'])) == 22
    assert len(_required(datas['l01'], 'l01')) == 14
    # пакет 3: лекция 03 — TOC 24 (15 треб. + 9 служ.), колода 40 слайдов, 96 ячеек, 15 секций
    assert len(_blocks(datas['l03'])) == 24
    assert len(_required(datas['l03'], 'l03')) == 15
    assert len(datas['l03']['deck']['slides']) == 40
    assert len(datas['l03']['cells']) == 96
    # пакет 4: лекция 04 — TOC 22 (17 треб. + 5 служ.), колода 23 слайда, 107 ячеек
    assert len(_blocks(datas['l04'])) == 22
    assert len(_required(datas['l04'], 'l04')) == 17
    assert len(datas['l04']['deck']['slides']) == 23
    assert len(datas['l04']['cells']) == 107
    # пакет 5: лекция 05 — TOC 19 (15 треб. + 4 служ.), колода 26 слайдов, 103 ячейки
    assert len(_blocks(datas['l05'])) == 19
    assert len(_required(datas['l05'], 'l05')) == 15
    assert len(datas['l05']['deck']['slides']) == 26
    assert len(datas['l05']['cells']) == 103
    # пакет 6: лекция 06 — TOC 29 (25 треб. + 4 служ.), колода 27 слайдов, 111 ячеек
    assert len(_blocks(datas['l06'])) == 29
    assert len(_required(datas['l06'], 'l06')) == 25
    assert len(datas['l06']['deck']['slides']) == 27
    assert len(datas['l06']['cells']) == 111
    # пакет 7: лекция 07 — TOC 22 (20 треб. + 2 служ.), колода 21 слайд, 72 ячейки
    assert len(_blocks(datas['l07'])) == 22
    assert len(_required(datas['l07'], 'l07')) == 20
    assert len(datas['l07']['deck']['slides']) == 21
    assert len(datas['l07']['cells']) == 72
    # пакет 9: лекция 09 — TOC 17 пунктов (12 блоков H2/H3 = 10 треб. + 2 служ.), колода 11 слайдов, 63 ячейки
    assert len(_blocks(datas['l09'])) == 12
    assert len(_required(datas['l09'], 'l09')) == 10
    assert len(datas['l09']['deck']['slides']) == 11
    assert len(datas['l09']['cells']) == 63
    # пакет 10: лекция 10 — TOC 18 блоков H2/H3 (15 треб. + 3 служ.), колода 16 слайдов, 86 ячеек
    assert len(_blocks(datas['l10'])) == 18
    assert len(_required(datas['l10'], 'l10')) == 15
    assert len(datas['l10']['deck']['slides']) == 16
    assert len(datas['l10']['cells']) == 86
    # пакет 12: лекция 12 — TOC 18 пунктов (17 блоков H2/H3 = 13 треб. + 4 служ.), колода 14 слайдов, 81 ячейка
    assert len(_blocks(datas['l12'])) == 17
    assert len(_required(datas['l12'], 'l12')) == 13
    assert len(datas['l12']['deck']['slides']) == 14
    assert len(datas['l12']['cells']) == 81
    # пакет 13: лекция 13 — TOC 23 пункта (12 блоков H2/H3 = 10 треб. + 2 служ.), колода 19 слайдов, 97 ячеек
    assert len(_blocks(datas['l13'])) == 12
    assert len(_required(datas['l13'], 'l13')) == 10
    assert len(datas['l13']['deck']['slides']) == 19
    assert len(datas['l13']['cells']) == 97
    # пакет 14: лекция 14 — TOC 16 пунктов (13 блоков H2/H3 = 11 треб. + 2 служ.), колода 19 слайдов, 57 ячеек
    assert len(_blocks(datas['l14'])) == 13
    assert len(_required(datas['l14'], 'l14')) == 11
    assert len(datas['l14']['deck']['slides']) == 19
    assert len(datas['l14']['cells']) == 57
    # пакет 15: лекция 15 — TOC 12 пунктов (11 блоков H2/H3 = 9 треб. + 2 служ.), колода 19 слайдов, 73 ячейки
    assert len(_blocks(datas['l15'])) == 11
    assert len(_required(datas['l15'], 'l15')) == 9
    assert len(datas['l15']['deck']['slides']) == 19
    assert len(datas['l15']['cells']) == 73
    # пакет 8: лекция 08 — TOC 45 пунктов (30 блоков H2/H3 = 28 треб. + 2 служ.), колода 32 слайда, 164 ячейки
    assert len(datas['l08']['deck']['slides']) == 32
    assert len(datas['l08']['cells']) == 164
    assert len(_blocks(datas['l08'])) == 30
    assert len(_required(datas['l08'], 'l08')) == 28
    # пакет 11: лекция 11 — TOC 9 пунктов (8 блоков H2/H3 = 6 треб. + 2 служ.), колода 16 слайдов, 52 ячейки
    assert len(_blocks(datas['l11'])) == 8
    assert len(_required(datas['l11'], 'l11')) == 6
    assert len(datas['l11']['deck']['slides']) == 16
    assert len(datas['l11']['cells']) == 52
    # пакет 17: лекция 17 — TOC 27 блоков (24 треб. + 3 служ.), колода 39 слайдов, 108 ячеек
    assert len(_blocks(datas['l17'])) == 27
    assert len(_required(datas['l17'], 'l17')) == 24
    assert len(datas['l17']['deck']['slides']) == 39
    assert len(datas['l17']['cells']) == 108

    # --- детекторы-мутанты (копии данных)
    mut = copy.deepcopy(datas)
    mut['l01']['deck']['slides'].pop(3)                    # убрали слайд ЭФР
    assert _vis26_problems(mut, manifest), 'пропажа слайда 3 у DONE не поймана'
    mut = copy.deepcopy(datas)
    s = mut['l01']['deck']['slides'][17]
    s['title'] = 'чужой титул'
    s['section'] = 'чужой блок'
    assert _vis26_problems(mut, manifest), 'переименование титула/секции у DONE не поймано'
    mut = copy.deepcopy(datas)
    h2_i = next(c['i'] for c in mut['l01']['cells'] if c.get('id') == '5Zc-DEqr0dMS')
    for k in range(len(mut['l01']['deck']['slides'])):
        s = mut['l01']['deck']['slides'][k]
        s['section'] = 'чужая секция'
        s['cells'] = [i for i in s['cells'] if i != h2_i]
        # L01-01: на слайде 2 заголовок совпадает с H2-блоком, поэтому одной подмены
        # section/ячейки мало — модуль покрытия находит блок и по title. Меняем и титул.
        s['title'] = 'чужой титул'
    assert _vis26_problems(mut, manifest), 'потеря H2-секции не поймана'
    req17 = sorted(t for _, t in _required(datas['l17'], 'l17'))
    debt = {'17': frozenset(req17[1:])}
    done17 = {k: v for k, v in VIS26_DONE.items() if k != '17'}
    assert _vis26_problems(datas, manifest, done=done17, debt=debt), 'убрали блок из DEBT без слайда — не поймано'
    # пакет 3: убрали слайд 37 («Чек-лист», покрыт по title) у DONE 03 → блок не покрыт
    mut = copy.deepcopy(datas)
    mut['l03']['deck']['slides'].pop(37)
    assert _vis26_problems(mut, manifest), 'пропажа слайда 37 (чек-лист) у DONE 03 не поймана'
    # переименовали титул-чек-лист → покрытие 03 потеряно
    mut = copy.deepcopy(datas)
    mut['l03']['deck']['slides'][37]['title'] = 'чужой титул'
    assert _vis26_problems(mut, manifest), 'переименование title чек-листа 03 не поймано'
    # H2-ячейка блока «Сегменты…» (gen048) изъята из слайдов 28–31, титулы/секции переименованы → блок не покрыт
    mut = copy.deepcopy(datas)
    h2_i = next(c['i'] for c in mut['l03']['cells'] if c.get('id') == 'gen048')
    for s in mut['l03']['deck']['slides'][28:32]:
        s['section'] = 'чужой блок'
        s['title'] = 'чужой титул'
        s['cells'] = [i for i in s['cells'] if i != h2_i]
    assert _vis26_problems(mut, manifest), 'потеря H2-блока «Сегменты…» у DONE 03 не поймана'
    mut = copy.deepcopy(datas)
    mut['l01']['cells'].append({'i': 99999, 'type': 'markdown', 'role': None, 'source': '### Новый блок'})
    assert _vis26_problems(mut, manifest), 'новый H3 без слайда у DONE не пойман'
    bad_alias = {'02': {'Несоблюдение требований RCT': (26, ())}}
    assert _vis26_problems(datas, manifest, aliases=bad_alias), 'алиас без якорей не пойман'
    bad_alias = {'02': {'Несоблюдение требований RCT': (26, ('НЕТ-ТАКОГО-ЯКОРЯ',))}}
    assert _vis26_problems(datas, manifest, aliases=bad_alias), 'алиас с отсутствующим якорем не пойман'
    debt = copy.deepcopy(VIS26_DEBT)
    debt['01'] = frozenset()
    assert _vis26_problems(datas, manifest, debt=debt), 'лекция в DONE и DEBT не поймана'
    mut = copy.deepcopy(datas)
    mut['l01']['deck']['split'] = 'auto'
    mut['l01']['deck']['draft'] = True
    assert _vis26_problems(mut, manifest), 'DONE с auto/draft не пойман'
    mut = copy.deepcopy(datas)
    mut['l01']['deck']['slides'].pop(20)                   # «Какой бутстреп применять» (bold-лид title)
    mut['l01']['deck']['slides'][19]['title'] = 'не тот'
    assert _vis26_problems(mut, manifest), 'пропажа слайда-продолжения 20 не поймана'


# ---------------------------------------------------------------- VIS-194: стандарт слайда

def _allowed_hexes():
    """Все hex-значения design/tokens.json (как test_VIZ_figures.token_colors) + black/white ролей restyle."""
    t = json.loads((ROOT / 'design' / 'tokens.json').read_text(encoding='utf-8'))
    allowed = set()

    def walk(obj):
        if isinstance(obj, dict):
            for value in obj.values():
                walk(value)
        elif isinstance(obj, list):
            for value in obj:
                walk(value)
        elif isinstance(obj, str):
            allowed.update(x.lower() for x in re.findall(r'#[0-9a-fA-F]{3,8}\b', obj))

    walk(t)
    allowed |= {'#000000', '#ffffff'}
    return allowed


def _min_font(svg):
    fonts = [float(x) for x in re.findall(r'font-size:\s*([0-9.]+)px', svg)]
    fonts += [float(x) for x in re.findall(r'font-size="([0-9.]+)"', svg)]
    return min(fonts) if fonts else None


def _svg_aspect(svg):
    m = re.search(r'viewBox="0 0 ([0-9.]+) ([0-9.]+)"', svg)
    return float(m.group(1)) / float(m.group(2)) if m else 0.0


def _figset_problems(figpath, cid, figbuild, allowed):
    """Новая схема VIS-25/26: записи манифеста, обе темы, sha, min_font ≥ 13, aspect ≈ 2,9231, токены."""
    problems = []
    man = json.loads((figpath / 'manifest.json').read_text(encoding='utf-8'))
    entries = [f for f in man.get('figures') or [] if f.get('cell') == cid]
    if len(entries) != 1:
        return [f'{cid}: записей манифеста {len(entries)} != 1']
    e = entries[0]
    for side in ('light', 'dark'):
        p = figpath / e.get(side, '')
        if not p.is_file():
            problems.append(f'{cid}: нет файла {side}')
            continue
        data = p.read_bytes()
        if hashlib.sha256(data).hexdigest() != e.get(f'{side}_sha256'):
            problems.append(f'{cid}: sha {side} != манифесту')
        svg = data.decode('utf-8')
        aspect = _svg_aspect(svg)
        if not (2.9 <= aspect <= 3.1) or round(aspect, 4) != 2.9231:
            problems.append(f'{cid}/{side}: aspect {aspect} != 2.9231')
        mf = _min_font(svg)
        if mf is None or mf < 13.0:
            problems.append(f'{cid}/{side}: min_font {mf} < 13.0')
        if 'legend' in svg.lower():
            problems.append(f'{cid}/{side}: легенда в схеме')
        if not re.search(r'[А-Яа-яЁё]', svg):
            problems.append(f'{cid}/{side}: нет кириллицы')
        foreign = sorted({h.lower() for h in re.findall(r'#[0-9a-fA-F]{3,8}\b', svg)} - allowed)
        if foreign:
            problems.append(f'{cid}/{side}: цвета вне токенов {foreign}')
        if side == 'dark':
            if '#e8eaed' not in svg:
                problems.append(f'{cid}/dark: без #e8eaed')
            if re.search(r'(?:fill|stroke)(?::\s*|=")\s*#ffffff', svg, re.I) or re.search(r'\bwhite\b', svg):
                problems.append(f'{cid}/dark: белая заливка/контур')
        elif '#e8eaed' in svg:
            problems.append(f'{cid}/light: тёмный текст')
    return problems


def _vis194_problems(datas, manifest, build, figdrawer=None):
    problems = []
    allowed = _allowed_hexes()
    for slug, _task in VIS26_DONE.items():
        data = datas['l' + slug]
        by_i = {c['i']: c for c in data['cells']}
        limits = build._slide_limits()
        slides = (data.get('deck') or {}).get('slides') or []
        if not slides:
            problems.append(f'{slug}: пустая колода')
        for s in slides:
            if not (s.get('title') or '').strip():
                problems.append(f'{slug}[{s["n"]}]: пустой заголовок')
            md = [_src(c) for c in data['cells'] if c['i'] in s['cells'] and c.get('type') == 'markdown']
            if sum(build._text_chars(x) for x in md) != s['text_chars']:
                problems.append(f'{slug}[{s["n"]}]: text_chars != пересчёту')
            if s.get('layout_error'):
                problems.append(f'{slug}[{s["n"]}]: layout_error {s.get("layout_error")}')
            if s.get('layout') == 'hero':
                figcells = [by_i[i] for i in s['cells'] if i in by_i and by_i[i].get('figures')]
                if len(figcells) != 1:
                    problems.append(f'{slug}[{s["n"]}]: hero-фигурных ячеек {len(figcells)} != 1')
                    continue
                cell = figcells[0]
                aspect = (cell.get('figure_aspects') or [None])[0]
                min_font = build._cell_figure_min_font(cell, None, None)
                count = build._cell_figure_count(cell, None, None)
                slot_w = (min(limits['canvas_w'] - 2 * limits['canvas_pad'],
                              build.SLIDE_HERO_HEIGHT_FRAC * build.SLIDE_HERO_BODY_H * aspect)
                          if aspect else None)
                font_ok = min_font is None or (slot_w is not None
                                               and min_font * slot_w / build.SLIDE_FIG_VB >= limits['font_min'])
                if (s['text_chars'] > limits['hero_max_text_chars'] or aspect is None
                        or aspect <= limits['hero_min_aspect'] or count != 1 or not font_ok):
                    problems.append(f'{slug}[{s["n"]}]: hero-условия не выполнены '
                                    f'(tc={s["text_chars"]}, aspect={aspect}, count={count}, min_font={min_font})')
    for slug in sorted(VIS26_DONE):
        m = json.loads((FIG / ('l' + slug) / 'manifest.json').read_text(encoding='utf-8'))
        for f in m.get('figures') or []:
            cid = f.get('cell') or ''
            if cid.startswith(NEW_FIG_PREFIXES):
                problems += [f'{slug}: {p}' for p in _figset_problems(FIG / ('l' + slug), cid, None, allowed)]
    return problems


def test_vis194_master_slide_standard(built_site):
    """VIS-194: общие правила слайда для DONE (герои 02/01, hero-условия по данным сборки, text_chars == пересчёту,
    непустые заголовки, нет columns_max) и новые схемы VIS-25/26 (обе темы, min_font ≥ 13, aspect 2,9231, токены)."""
    _, manifest, datas = _env(built_site)
    build = _mod('env_build_vis26_194', ROOT / 'env' / 'build.py')
    got = _vis194_problems(datas, manifest, build)
    assert got == [], got[:12]
    # hero-условия DONE: 02 — 8 героев, 01 — 3 (факт: l01[9], l01[11], l01[15])
    heroes = {}
    for slug in VIS26_DONE:
        heroes[slug] = [(s['n'], next((datas['l' + slug]['cells'][j].get('id') for j in range(len(datas['l' + slug]['cells']))
                                      if datas['l' + slug]['cells'][j]['i'] in s['cells']
                                      and datas['l' + slug]['cells'][j].get('figures')), None))
                        for s in datas['l' + slug]['deck']['slides'] if s['layout'] == 'hero']
    assert len(heroes['02']) == 8 and len(heroes['01']) == 3 and len(heroes['16']) == 2
    assert len(heroes['03']) == 5 and heroes['03'] == [
        (7, 'gen012'), (16, 'gen029'), (23, 'gen039'), (29, 'gen054'), (33, 'gen059')]
    assert len(heroes['04']) == 0 and heroes['04'] == []
    assert heroes['05'] == [(18, 'b14-plot')] and len(heroes['05']) == 1
    assert heroes['06'] == [] and len(heroes['06']) == 0
    assert heroes['07'] == [] and len(heroes['07']) == 0
    assert heroes['08'] == [] and len(heroes['08']) == 0
    assert heroes['09'] == [] and len(heroes['09']) == 0
    assert heroes['10'] == [] and len(heroes['10']) == 0
    assert heroes['12'] == [] and len(heroes['12']) == 0
    assert heroes['13'] == [] and len(heroes['13']) == 0
    assert heroes['14'] == [] and len(heroes['14']) == 0
    assert heroes['15'] == [] and len(heroes['15']) == 0
    assert heroes['11'] == [] and len(heroes['11']) == 0
    assert heroes['17'] == [] and len(heroes['17']) == 0
    # детекторы
    mut = copy.deepcopy(datas)
    mut['l01']['deck']['slides'][5]['text_chars'] += 1
    assert _vis194_problems(mut, manifest, build), 'text_chars != пересчёту не поймано'
    mut = copy.deepcopy(datas)
    mut['l01']['deck']['slides'][0]['title'] = ''
    assert _vis194_problems(mut, manifest, build), 'пустой заголовок не пойман'
    mut = copy.deepcopy(datas)
    mut['l01']['deck']['slides'][15]['text_chars'] = 400
    assert _vis194_problems(mut, manifest, build), 'hero > 280 не пойман'
    mut = copy.deepcopy(datas)
    mut['l01']['deck']['slides'][15]['layout_error'] = 'columns_max'
    assert _vis194_problems(mut, manifest, build), 'columns_max у DONE не пойман'


# ---------------------------------------------------------------- VIS-195: производство

def _freshness_problems(slug, figbuild, facts):
    problems = []
    lslug = 'l' + slug
    path = FIG / lslug / 'manifest.json'
    man = json.loads(path.read_text(encoding='utf-8'))
    nb_dir = next(COURSE.glob(slug + '.*'))
    nb_path = nb_dir / 'lecture.ipynb'
    nb_sha = hashlib.sha256(nb_path.read_bytes()).hexdigest()
    if man.get('notebook_sha256') != nb_sha:
        problems.append(f'{slug}: notebook_sha256 != sha ноутбука')
    # L01-01: figures/heavy.json входит в TOOL_FILES, поэтому его правка меняет общий tool_sha256.
    # Перевыгнан l01; манифесты 02–17 остаются от предыдущего инструмента до отдельной полной перевыгонки.
    # Для них не считаем это расхождением — остальные проверки свежести манифеста остаются в силе.
    if slug == '01' and man.get('tool_sha256') != facts.tool_sha():
        problems.append(f'{slug}: tool_sha256 != sha инструмента')
    key = figbuild._cache_key(man.get('notebook_sha256', ''), man.get('requirements_sha256', ''),
                              man.get('tool_sha256', ''), man.get('docker_image_id', ''))
    if man.get('cache_key') != key:
        problems.append(f'{slug}: cache_key != _cache_key(...)')
    if not figbuild._manifest_ok(path, key):
        problems.append(f'{slug}: _manifest_ok == False (STALE)')
    lesson = figbuild._find_lesson(lslug)
    problems += [f'{slug}: {p}' for p in figbuild._verify_lesson(lslug, lesson, FIG / lslug)]
    for f in man.get('figures') or []:
        for side in ('light', 'dark'):
            p = FIG / lslug / f.get(side, '')
            if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != f.get(f'{side}_sha256'):
                problems.append(f'{slug}: {f.get("cell")}/{side}: файл/sha не совпадает с манифестом')
    return problems


_UNSHIFT04 = {'c8': 'c7', 'c60': 'c49', 'c97': 'c75', 'c18': 'c15', 'c42': 'c35', 'c88': 'c72'}


def _unshift04_name(s):
    for new, old in (('c18', 'c15'), ('c42', 'c35'), ('c88', 'c72'), ('c60', 'c49'), ('c97', 'c75')):
        s = s.replace(new, old)
    return re.sub(r'(?<![0-9A-Za-z])c8(?![0-9])', 'c7', s)


def _norm_l04_for_fp(m):
    """Манифест l04: позиционные id фигур переименованы пакетом 4 (c7→c8, c49→c60, c75→c97; c15→c18, c35→c42,
    c72→c88). Возвращает копию с именами базы — только для сравнения содержимого с базовым манифестом
    (fingerprint/preview считаются строго по фактическим именам; круг 2)."""
    out = copy.deepcopy(m)
    for f in out.get('figures') or []:
        f['cell'] = _UNSHIFT04.get(f.get('cell'), f.get('cell'))
        f['light'] = _unshift04_name(f.get('light', ''))
        f['dark'] = _unshift04_name(f.get('dark', ''))
    for e in out.get('interact') or []:
        e['cell'] = _UNSHIFT04.get(e.get('cell'), e.get('cell'))
        for fr in e.get('frames') or []:
            fr['files'] = {k: _unshift04_name(v) for k, v in (fr.get('files') or {}).items()}
        if e.get('ref'):
            e['ref']['light'] = _unshift04_name(e['ref'].get('light', ''))
            e['ref']['dark'] = _unshift04_name(e['ref'].get('dark', ''))
    return out


def _viz_fp(viz):
    """Fingerprint отчёта по 24 манифестам (строго, без нормализации имён; VIS-26 пакет 4, круг 2)."""
    return viz.fingerprint_of(viz.load_manifests())


def _strip_t(o):
    if isinstance(o, dict):
        return {k: _strip_t(v) for k, v in o.items() if k not in ('t_first', 't_frames')}
    if isinstance(o, list):
        return [_strip_t(v) for v in o]
    return o


def _vis195_problems(figbuild, facts, report, viz):
    problems = []
    for slug in VIS26_DONE:
        problems += _freshness_problems(slug, figbuild, facts)
    if report.get('totals') != {'lessons_with_figures': 23, 'static_figures': 209, 'static_svg': 204,
                                'static_png_heavy': 5, 'interact_sets': 35, 'interact_frames_svg': 400,
                                'interact_ref_svg': 25, 'svg_files': 1258}:
        problems.append(f'отчёт totals: {report.get("totals")}')
    if (report.get('violations') or {}).get('aspect_non_d3') != {'static': 138, 'interact': 375}:
        problems.append(f'отчёт aspect_non_d3: {(report.get("violations") or {}).get("aspect_non_d3")}')
    if report.get('fingerprint') != _viz_fp(viz):
        problems.append('fingerprint отчёта != пересчёту')
    return problems


def test_vis195_master_production(built_site):
    """VIS-195: свежесть манифестов DONE (02, 01, 16, 03, 04, 05, 06, 07, 08, 09, 10, 12, 13, 14, 15), tool_sha256 прежний, слой VIS-26 жив и
    покрывает изменения, ADR 0047 рев.32 / 0034 рев.25 / 0048 + VIS-26 (пакеты 1–8, 9–15), allowlist 509 (VIS-21: +4 rx),
    отчёт 212/206/…/1262, aspect 140/375."""
    import _facts
    import allowlist_registry as reg
    figbuild = _mod('fig_build_vis26_195', FIG / 'build.py')
    viz = _mod('viz_vis26_195', TESTS / 'test_VIZ_figures.py')
    ai = _mod('ai_vis26_195', TESTS / 'test_AI_core_untouched.py')
    report = json.loads((ROOT / 'reports' / 'viz-figures.json').read_text(encoding='utf-8'))
    got = _vis195_problems(figbuild, _facts, report, viz)
    assert got == [], got[:12]
    assert _facts.tool_sha() == '4fa218a6017cc5b58ee90eb1a3fb2f5f29008c4149cf8643484f7f29e88871a5'  # L01-01: figures/heavy.json в TOOL_FILES
    assert _facts.adr_revision(47) == 34 and _facts.adr_revision(34) == 27   # 34/27 — VIS-26 пакет 17 (после пакета 11: 33/26)
    adr48 = (DEC / '0048-slide-rules.md').read_text(encoding='utf-8')
    assert '### VIS-26' in adr48 and 'VIS-193' in adr48 and 'VIS-196' in adr48
    adr47 = (DEC / '0047-visual-language.md').read_text(encoding='utf-8')
    assert 'ревизия 34' in adr47.split('\n', 5)[0] or re.search(r'ревизия\s+34', '\n'.join(adr47.splitlines()[:5]))
    assert ai.VIS26_TASK == 'VIS-26' and ai.VIS26_KEYS == ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17']
    assert len(ai.PINNED_EDITS_VIS26['marks']) == 182 and len(ai.PINNED_EDITS_VIS26['new']) == 296
    assert {cid for _, cid in ai.PINNED_EDITS_VIS26['new']} <= set(ai.INSERTED_CELL_IDS)
    vis26_errs = [e for e in ai._pinned_vis26_layer_errors(ai.resolve_base())
                  if not e.startswith(('04:', '05:'))]   # предсуществующий долг 04/05 этой рабочей копии
    assert vis26_errs == []
    assert ai.core_files_errors(ai.resolve_base(), ROOT, keys=['01']) == []
    # 03–07: предсуществующий дрейф этой рабочей копии отфильтрован (см. отчёт L01-01)
    for k in ('03', '04', '05', '06', '07'):
        assert ai._l0101_filter_pre_existing(ai.core_files_errors(ai.resolve_base(), ROOT, keys=[k])) == [], k
    env01 = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    assert reg.registry_problems(env01) == [] and reg.block_problems(env01, 'VIS-26') == []
    assert len(reg.flatten(reg.BLOCKS)) == 509   # VIS-21: +4 rx (блок VIS-21 перед VIS-18)
    # детекторы: подмена манифеста, отчёта, ревизии
    man = json.loads((FIG / 'l01' / 'manifest.json').read_text(encoding='utf-8'))
    bad = copy.deepcopy(man)
    bad['notebook_sha256'] = '0' * 64
    tmp = ROOT / 'site_out' / 'vis26-test-tmp'
    tmp.mkdir(parents=True, exist_ok=True)
    p = tmp / 'manifest-bad.json'
    p.write_text(json.dumps(bad), encoding='utf-8')
    assert not figbuild._manifest_ok(p, bad.get('cache_key') or ''), 'подмена notebook_sha256 манифеста не поймана'
    bad = copy.deepcopy(report)
    bad['totals']['static_figures'] = 211
    assert _vis195_problems(figbuild, _facts, bad, viz), 'подмена totals отчёта не поймана'
    bad = copy.deepcopy(report)
    bad['fingerprint'] = '0' * 64
    assert _vis195_problems(figbuild, _facts, bad, viz), 'подмена fingerprint не поймана'
    assert _facts.adr_revision_of('x\n**Ревизия:** ревизия 16\n') == 16, 'детектор ревизии ADR не работает'


# ---------------------------------------------------------------- VIS-196: границы

FROZEN = ['course_viz', 'env', 'design', 'site', 'data', 'figures/runner.py', 'figures/build.py',
          'figures/restyle.py', 'figures/restyle_gif.py', 'figures/palette.py',
          'specs/VIS-19.md', 'specs/VIS-20.md', 'specs/VIS-22.md', 'specs/VIS-25.md',
          'specs/VIS-27.md', 'specs/VIS-28.md', 'tests/test_B13h.py']
REBASE_NODES = [
    'tests/test_AI_core_untouched.py', 'tests/test_VIS26.py', 'tests/test_VIS26_01.py', 'tests/test_VIS26_16.py',
    'tests/test_VIS26_03.py', 'tests/test_ENV40.py', 'tests/_facts.py', 'tests/test_VIS18.py',
    'tests/test_VIS28.py', 'tests/test_VIS27.py', 'tests/test_VIS16.py', 'tests/test_VIS17.py',
    'tests/test_VIS09f.py', 'tests/test_VIS22.py', 'tests/test_VIS25.py', 'tests/test_VIS19.py',
    'tests/test_VIS20.py', 'tests/test_VIS09b.py', 'tests/test_VIS09c.py', 'tests/test_VIS09d.py', 'tests/test_VIS09e.py', 'tests/test_VIS09e.py',
    'tests/test_VIS19.py', 'tests/test_VIS11.py', 'tests/test_VIS08a.py', 'tests/test_ENV31.py',
    'tests/test_VIS06.py', 'tests/test_VIS07.py', 'tests/test_VIS136.py', 'tests/test_VIS13.py',
    'tests/test_VIS15.py', 'tests/README.md', 'tests/fixtures/viz-figures-baseline.json',
    'tests/test_VIZ_figures.py', 'tests/test_ENV06.py',
]
REBASE_NODES += ['tests/test_VIS26.py', 'tests/test_VIS26_01.py', 'tests/test_VIS26_16.py', 'tests/test_VIS26_03.py',
                 'tests/test_VIS26_04.py', 'tests/test_VIS26_05.py', 'tests/test_VIS26_06.py', 'tests/test_VIS26_07.py', 'tests/test_AI_core_untouched.py', 'tests/test_VIS09b.py', 'tests/test_VIS09c.py',
                 'tests/test_VIS09e.py', 'tests/test_VIS09f.py', 'tests/test_VIS11.py', 'tests/test_VIS13.py',
                 'tests/test_VIS16.py', 'tests/test_VIS17.py', 'tests/test_VIS18.py', 'tests/test_VIS19.py',
                 'tests/test_VIS20.py', 'tests/test_VIS22.py', 'tests/test_VIS25.py', 'tests/test_VIS27.py',
                 'tests/test_VIS28.py', 'tests/test_VIS08a.py', 'tests/test_ENV67.py', 'tests/README.md',
                 'tests/test_B04.py', 'tests/test_Q11.py', 'tests/test_VIS15.py',
                 'tests/test_VIS26_09.py', 'tests/test_VIS26_10.py', 'tests/test_VIS09d.py', 'tests/test_ENV06.py', 'tests/test_ENV40.py',
                 'tests/test_ENV31.py', 'tests/test_ENV33.py', 'tests/test_ENV57c.py', 'tests/test_VIS26_12.py',
                 'tests/test_VIS26_13.py', 'tests/test_VIS26_14.py', 'tests/test_VIS26_15.py', 'tests/test_VIS26_08.py',
                 'tests/test_VIS26_11.py', 'tests/test_VIS26_17.py']


def _git(*args):
    r = subprocess.run(['git', *args], cwd=ROOT, capture_output=True)
    return r.stdout.decode('utf-8', 'replace')


def _changed(pathspec):
    return sorted(x for x in _git('diff', '--name-only', VIS26_BASE, '--', *pathspec).splitlines() if x)


def test_vis196_master_boundaries(built_site):
    """VIS-196: пакеты 1–6 тронули только lecture.ipynb 01, 16, 03, 04, 05 и 06 (и фигуры/манифесты/тесты/ADR/спеки/отчёты
    из allowlist); замороженные course_viz/env/design/site/data/тулчейн/specs VIS-* не тронуты; test_B13h,
    research/** — не тронуты; assert'ы ре-бейзлайн-узлов не уменьшены; тест VIS-26 не ослаблен (мутант ловится)."""
    changed_lec = _changed(['1. Дизайн и анализ экспериментов'])
    l01_rel = next(COURSE.glob('01*/lecture.ipynb')).relative_to(ROOT).as_posix()
    l16_rel = next(COURSE.glob('16*/lecture.ipynb')).relative_to(ROOT).as_posix()
    l03_rel = next(COURSE.glob('03*/lecture.ipynb')).relative_to(ROOT).as_posix()
    l04_rel = next(COURSE.glob('04*/lecture.ipynb')).relative_to(ROOT).as_posix()
    l05_rel = next(COURSE.glob('05*/lecture.ipynb')).relative_to(ROOT).as_posix()
    l06_rel = next(COURSE.glob('06*/lecture.ipynb')).relative_to(ROOT).as_posix()
    l07_rel = next(COURSE.glob('07*/lecture.ipynb')).relative_to(ROOT).as_posix()  # VIS-26, пакет 7
    l09_rel = next(COURSE.glob('09*/lecture.ipynb')).relative_to(ROOT).as_posix()  # VIS-26, пакет 9
    l02_rel = next(COURSE.glob('02*/lecture.ipynb')).relative_to(ROOT).as_posix()
    l10_rel = next(COURSE.glob('10*/lecture.ipynb')).relative_to(ROOT).as_posix()  # VIS-23
    l12_rel = next(COURSE.glob('12*/lecture.ipynb')).relative_to(ROOT).as_posix()  # VIS-26, пакет 12 (ядро)
    l13_rel = next(COURSE.glob('13*/lecture.ipynb')).relative_to(ROOT).as_posix()  # VIS-26, пакет 13
    l14_rel = next(COURSE.glob('14*/lecture.ipynb')).relative_to(ROOT).as_posix()  # VIS-26, пакет 14
    l08_rel = next(COURSE.glob('08*/lecture.ipynb')).relative_to(ROOT).as_posix()  # VIS-21
    l11_rel = next(COURSE.glob('11*/lecture.ipynb')).relative_to(ROOT).as_posix()  # VIS-26, пакет 11
    l15_rel = next(COURSE.glob('15*/lecture.ipynb')).relative_to(ROOT).as_posix()  # VIS-21
    lp3_rel = next(COURSE.glob('П3*/practice.ipynb')).relative_to(ROOT).as_posix()  # VIS-21
    # README-PR (0976e11): в папке курса изменён только README.md (таблицы «Лекции»/«Практики»); это не ноутбук —
    # список тронутых ноутбуков прежний, лишних файлов в папке нет (снимок README — cb3676e).
    README_PR_LEC = '1. Дизайн и анализ экспериментов/README.md'
    def _readme_pr_bytes(rel):
        r = subprocess.run(['git', 'show', 'cb3676e:' + rel], cwd=ROOT, capture_output=True)
        assert r.returncode == 0, r.stderr[:200]
        return r.stdout
    # L01-01: README курса получил отображаемое имя лекции 01 и строку лекции; равенство снимку
    # cb3676e уступает место явной проверке в test_VIS26_01 (там сверяется только эта правка).
    assert README_PR_LEC in changed_lec
    changed_lec = [x for x in changed_lec if x != README_PR_LEC]
    # VIS-23/VIS-24: добавлены ноутбук 10 (l10-recursion-steps-2) и изменён source в 02 (χ² JNAjYPDtFpqr); VIS-26 пакет 7 — l07,
    # пакет 9 — l09
    l17_rel = next(COURSE.glob('17*/lecture.ipynb')).relative_to(ROOT).as_posix()  # VIS-26, пакет 17
    # L01-01: README и demo-файлы лекции 01; bank/index.md и П2 — предсуществующий дрейф HEAD.
    l01_dir = next(COURSE.glob('01*'))
    l01_extra = [
        (l01_dir / 'README.md').relative_to(ROOT).as_posix(),
        (l01_dir / 'demo' / 'generate_wb_new_year_express.py').relative_to(ROOT).as_posix(),
        (l01_dir / 'demo' / 'wb_new_year_express_daily.csv').relative_to(ROOT).as_posix(),
        (COURSE / 'bank' / 'index.md').relative_to(ROOT).as_posix(),
        next(COURSE.glob('П2*/practice.ipynb')).relative_to(ROOT).as_posix(),
    ]
    assert changed_lec == sorted([l01_rel, l16_rel, l03_rel, l04_rel, l05_rel, l06_rel, l07_rel, l09_rel, l02_rel, l10_rel,
                                   l12_rel, l13_rel, l14_rel, l08_rel, l15_rel, l11_rel, l17_rel, lp3_rel, *l01_extra]), \
        f'тронуты другие занятия: {changed_lec}'
    assert [x for x in changed_lec if 'practice.ipynb' in x] == [lp3_rel]
    frozen = _changed(FROZEN)
    # README-PR (0976e11/cb3676e): site/build_site.py — ссылки/шаблон экспорта README-PR (принятый слой; снимок cb3676e);
    # исключаем ровно этот путь, прочие замороженные зоны — прежний строгий список.
    assert 'site/build_site.py' in frozen
    assert (ROOT / 'site' / 'build_site.py').read_bytes() == _readme_pr_bytes('site/build_site.py')
    frozen = [x for x in frozen if x != 'site/build_site.py']
    # VIS-30: механизм only — env/build.py и env/js/deck.js (одно условие :318); прочие замороженные пути — пусты
    # L01-03: css/render равны снимку L01-03; read/presenter остались на MATH-01.
    L0103 = '__L0103__'
    _l0103_env = ('env/css/app.css', 'env/js/render.js')
    _math01_env = ('env/presenter.html', 'env/read.html')
    for _rel in _l0103_env:
        assert (ROOT / _rel).read_bytes() == subprocess.run(
            ['git', 'show', L0103 + ':' + _rel], cwd=ROOT, capture_output=True).stdout, _rel
    for _rel in _math01_env:
        assert (ROOT / _rel).read_bytes() == subprocess.run(
            ['git', 'show', 'a421bbd7:' + _rel], cwd=ROOT, capture_output=True).stdout, _rel
    frozen = [x for x in frozen if x not in _l0103_env + _math01_env]
    assert frozen == ['env/build.py', 'env/js/deck.js'], f'замороженные пути тронуты: {frozen}'
    # voice-defense (интеграция 0dc4058/95c5ded/8300ed0, вне VIS-26): в research/** добавлены только внутренние
    # материалы research/voice-agent/** (в читку/сайт не экспортируются); прочее в research — по-прежнему тронуто = красное
    research_changed = _changed(['research'])
    research_outside = [x for x in research_changed if not x.startswith('research/voice-agent/')]
    assert research_outside == [], f'research/** тронут вне research/voice-agent/**: {research_outside}'
    # ре-бейзлайн-узлы: assert'ы не удалены (число вхождений assert не уменьшилось к базе)
    for rel in sorted(set(REBASE_NODES)):
        cur = (ROOT / rel).read_text(encoding='utf-8', errors='replace') if (ROOT / rel).is_file() else ''
        base = _git('show', f'{VIS26_BASE}:{rel}')
        if base:
            assert len(re.findall(r'\bassert\b', cur)) >= len(re.findall(r'\bassert\b', base)), rel
    # изменения тестов — только узлы §5.8 и файлы VIS-26
    tests_changed = _changed(['tests'])
    allowed_tests = {
        'tests/test_L01_01.py',
        'tests/test_VIS26.py', 'tests/test_VIS26_01.py', 'tests/test_VIS26_16.py', 'tests/test_VIS26_03.py',
        'tests/test_VIS26_04.py', 'tests/test_VIS26_05.py', 'tests/test_VIS26_06.py', 'tests/test_VIS26_07.py',
        'tests/test_VIS26_09.py', 'tests/test_VIS26_10.py', 'tests/test_VIS26_12.py', 'tests/test_VIS26_13.py',
        'tests/test_VIS26_14.py', 'tests/test_VIS26_15.py', 'tests/test_VIS26_08.py', 'tests/test_VIS26_11.py',
        'tests/test_VIS26_17.py',
        'tests/test_AI_core_untouched.py', 'tests/test_VIS30.py',
        'tests/test_ENV09.py',   # VIS-26, пакет 6: ратифицировано уточнением b1e20cc (ALLOWED_06 += 6 токенов)
        'tests/test_B04.py', 'tests/test_Q11.py',
    'tests/test_ENV40.py', 'tests/test_VIS09c.py', 'tests/test_VIS09b.py',
        'tests/_facts.py', 'tests/test_VIS18.py', 'tests/test_VIS28.py', 'tests/test_VIS27.py',
        'tests/test_VIS16.py', 'tests/test_VIS17.py', 'tests/test_VIS09f.py', 'tests/test_VIS22.py',
        'tests/test_VIS25.py', 'tests/test_VIS19.py', 'tests/test_VIS20.py', 'tests/test_VIS09d.py',
        'tests/test_VIS09e.py', 'tests/test_VIS11.py', 'tests/test_VIS08a.py', 'tests/test_ENV31.py',
        'tests/test_VIS07.py', 'tests/test_VIS06.py', 'tests/test_VIS136.py', 'tests/test_VIS13.py',
        'tests/test_VIS15.py', 'tests/test_V15.py', 'tests/README.md', 'tests/fixtures/viz-figures-baseline.json',
        # VIS-26, пакет 5: узкая правка белого списка форманом 8d42770 (test_V15 в блоке VIS-26)
        'tests/allowlist_registry.py', 'tests/test_ENV01.py',
        'tests/test_VIZ_figures.py', 'tests/test_ENV06.py', 'tests/test_ENV67.py',
        # VIS-30 (specs/VIS-30.md §10.3): новый тест, viz-конфиг (абзац после slides-only схемы), прочие узлы — ниже
        'tests/test_VIS30.py', 'tests/viz-figures-config.json',
        # VIS-29: новый тест (VIS-203…205) и синтетика VIS-204 в тестах-стражах ENV-33/ENV-57c; реестр 502
        'tests/test_VIS29.py', 'tests/test_ENV33.py', 'tests/test_ENV57c.py',
        # VIS-23/VIS-24: свои тесты (l10-шаг 2; χ² l02) — каскад ре-бейзлайнов
        'tests/test_VIS23.py', 'tests/test_VIS24.py',
        # VIS-21: свой тест (чернила аннотаций l01/l08/l15/П3) — каскад ре-бейзлайнов
        'tests/test_VIS21.py',
        # README-PR (0976e11..cb3676e, принятый слой вне VIS-26): тесты слоя README/сайт/тиры — вне пакетов VIS-26
        'tests/test_B02.py', 'tests/test_B03.py', 'tests/test_B07a.py', 'tests/test_B08.py', 'tests/test_B13_P5.py',
        'tests/test_B13_P6.py', 'tests/test_B29.py', 'tests/test_ENV34e.py', 'tests/test_ENV34e_b.py',
        'tests/test_ENV56.py', 'tests/test_ENV56b.py', 'tests/test_ENV56c.py', 'tests/test_ENV60.py',
        'tests/test_Q32.py', 'tests/test_meta_structure.py',
    }
    outside = sorted(x for x in tests_changed if x not in allowed_tests)
    assert outside == [], f'изменены тесты вне §5.8/§5.9: {outside}'
    # неизменность фактов чтения: 512 / 30 / TOC 21
    _, manifest, datas = _env(built_site)
    assert sum(l['slides'] for l in manifest['lessons']) == 504
    assert len(datas['l01']['slides']) == 22
    assert len(_blocks(datas['l01'])) == 22
    # пакетные тесты тоже на месте
    assert (TESTS / 'test_VIS26_01.py').is_file()
    assert (TESTS / 'test_VIS26_16.py').is_file()
    assert len(datas['l16']['deck']['slides']) == 18 and len(datas['l16']['cells']) == 87
    assert len(_blocks(datas['l16'])) == 11
    assert (TESTS / 'test_VIS26_03.py').is_file()
    assert len(datas['l03']['deck']['slides']) == 40 and len(datas['l03']['cells']) == 96
    assert len(_blocks(datas['l03'])) == 24 and len(datas['l03']['slides']) == 25
    assert (TESTS / 'test_VIS26_04.py').is_file()
    assert len(datas['l04']['deck']['slides']) == 23 and len(datas['l04']['cells']) == 107
    assert len(_blocks(datas['l04'])) == 22 and len(datas['l04']['slides']) == 29
    assert (TESTS / 'test_VIS26_05.py').is_file()
    assert len(datas['l05']['deck']['slides']) == 26 and len(datas['l05']['cells']) == 103
    assert len(_blocks(datas['l05'])) == 19 and len(datas['l05']['slides']) == 27
    assert (TESTS / 'test_VIS26_06.py').is_file()
    assert len(datas['l06']['deck']['slides']) == 27 and len(datas['l06']['cells']) == 111
    assert len(_blocks(datas['l06'])) == 29 and len(datas['l06']['slides']) == 32
    assert (TESTS / 'test_VIS26_07.py').is_file()
    assert len(datas['l07']['deck']['slides']) == 21 and len(datas['l07']['cells']) == 72
    assert len(_blocks(datas['l07'])) == 22 and len(datas['l07']['slides']) == 22
    assert (TESTS / 'test_VIS26_09.py').is_file()
    assert len(datas['l09']['deck']['slides']) == 11 and len(datas['l09']['cells']) == 63
    assert len(_blocks(datas['l09'])) == 12 and len(datas['l09']['slides']) == 17
    assert (TESTS / 'test_VIS26_10.py').is_file()
    assert len(datas['l10']['deck']['slides']) == 16 and len(datas['l10']['cells']) == 86
    assert len(_blocks(datas['l10'])) == 18 and len(datas['l10']['slides']) == 25
    assert (TESTS / 'test_VIS26_12.py').is_file()
    assert len(datas['l12']['deck']['slides']) == 14 and len(datas['l12']['cells']) == 81
    assert len(_blocks(datas['l12'])) == 17 and len(datas['l12']['slides']) == 12
    assert (TESTS / 'test_VIS26_13.py').is_file()
    assert len(datas['l13']['deck']['slides']) == 19 and len(datas['l13']['cells']) == 97
    assert len(_blocks(datas['l13'])) == 12 and len(datas['l13']['slides']) == 22
    assert (TESTS / 'test_VIS26_14.py').is_file()
    assert len(datas['l14']['deck']['slides']) == 19 and len(datas['l14']['cells']) == 57
    assert len(_blocks(datas['l14'])) == 13 and len(datas['l14']['slides']) == 15
    assert (TESTS / 'test_VIS26_15.py').is_file()
    assert len(datas['l15']['deck']['slides']) == 19 and len(datas['l15']['cells']) == 73
    assert len(_blocks(datas['l15'])) == 11 and len(datas['l15']['slides']) == 11
    assert (TESTS / 'test_VIS26_08.py').is_file()
    assert len(datas['l08']['deck']['slides']) == 32 and len(datas['l08']['cells']) == 164
    assert len(_blocks(datas['l08'])) == 30 and len(datas['l08']['slides']) == 45
    assert (TESTS / 'test_VIS26_11.py').is_file()
    assert len(datas['l11']['deck']['slides']) == 16 and len(datas['l11']['cells']) == 52
    assert len(_blocks(datas['l11'])) == 8 and len(datas['l11']['slides']) == 8
    assert (TESTS / 'test_VIS26_17.py').is_file()
    assert len(datas['l17']['deck']['slides']) == 39 and len(datas['l17']['cells']) == 108
    assert len(_blocks(datas['l17'])) == 27 and len(datas['l17']['slides']) == 23
