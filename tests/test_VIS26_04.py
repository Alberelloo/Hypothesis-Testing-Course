"""VIS-26 пакет 4 — лекция 04 «Множественное тестирование гипотез» (не ядро): колода 23 слайда (1 title + 22 text +
0 hero), 22 новых markdown-тезиса (vis26-04-*: 12 fragment + 10 slide), 13 меток существующих (все slide), 107 ячеек,
35 меток, 0 новых фигур.

Инварианты VIS-193.04…VIS-196.04 (specs/VIS-26-04.md §9; уточнение формана 65ee7be). Тест не содержит литерала
«slides N» (ENV-181). Chrome-замер 04 (VIS-194.04, 1280×900): 23 слайда, over = ∅, авто-ужатие SHRUNK_OK_04 = {},
долг fill < 0,5 — FILL_DEBT_04 (19 слайдов, минимум 0.186 на слайде 14), minNonScript = 20, bodyClientWidth = 1824,
точки 23, «N / 23», block-label == section. Манифест l04 перевыгнан штатно (`figures/build.py --lesson 04`):
изменились notebook_sha256, cache_key, переименование позиционных id фигур (c7→c8, c49→c60, c75→c97; interact
c15→c18, c35→c42, c72→c88) и тайминги interact; содержимое всех SVG/кадров/numbers.md/report/baseline/preview —
байт-в-байт PKG_BASE.
"""
import copy
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TESTS = ROOT / 'tests'
FIG = ROOT / 'figures'
COURSE = ROOT / '1. Дизайн и анализ экспериментов'
DEC = ROOT / 'docs' / 'decisions'
NB04 = next(COURSE.glob('04*/lecture.ipynb'))
SPEC = ROOT / 'specs' / 'VIS-26-04.md'
PKG_BASE = '92979cb'      # HEAD на момент спеки пакета 4 (specs/VIS-26-04.md)

NEW_MD = ["vis26-04-task", "vis26-04-multiple", "vis26-04-formal", "vis26-04-consequences", "vis26-04-methods", "vis26-04-fwer", "vis26-04-fdr", "vis26-04-check", "vis26-04-adjusted", "vis26-04-choose", "vis26-04-sim", "vis26-04-design", "vis26-04-setup", "vis26-04-setup-errors", "vis26-04-sample-size", "vis26-04-allocation", "vis26-04-metrics", "vis26-04-guardrail", "vis26-04-guardrail-power", "vis26-04-iut", "vis26-04-spotify-full", "vis26-04-conclusion"]

AFTER = {"vis26-04-task": "zBbI-EN60bQ-", "vis26-04-multiple": "LDNN4C1Hz-RS", "vis26-04-formal": "O03f0OHK8YEL", "vis26-04-consequences": "BuNlSBnTetoD", "vis26-04-methods": "GMV63YfHe5m7", "vis26-04-fwer": "H1a9UtpDiI9w", "vis26-04-fdr": "4lg1gJCxiMNW", "vis26-04-check": "IkxoemTltwgi", "vis26-04-adjusted": "vis26-04-check", "vis26-04-choose": "iQLkPXCoa9bS", "vis26-04-sim": "tCBhB1nPX9_u", "vis26-04-design": "AInscqj1cv5r", "vis26-04-setup": "1TPgCEcma3jn", "vis26-04-setup-errors": "vis26-04-setup", "vis26-04-sample-size": "vis26-04-setup-errors", "vis26-04-allocation": "vis26-04-sample-size", "vis26-04-metrics": "oQd4CR9i3TiX", "vis26-04-guardrail": "vis26-04-metrics", "vis26-04-guardrail-power": "vis26-04-guardrail", "vis26-04-iut": "vis26-04-guardrail-power", "vis26-04-spotify-full": "vis26-04-iut", "vis26-04-conclusion": "vis26-04-spotify-full"}

SPEC_SHA = {
    "vis26-04-task": "f23a4faff9ee61e144d8f9d32ff99acbad14ced9b3e425c8fb5fc33d94684163",
    "vis26-04-multiple": "38bab83a09ce50ed963e1535ac419e85d0c278fca1c15a2ddf0d8f55ed38dbb1",
    "vis26-04-formal": "ad3b9adada0b3bcc64fb997b43e9d84e08d78023dcbfe9b5bc1bc8dc92b81094",
    "vis26-04-consequences": "a7d067df1a5e37c04d9247e3076d67ebba8b9935cb7dde5f63734737145b72b0",
    "vis26-04-methods": "676a66507a1a203d8a616e1aec17a0d2cabd66a97ab1b76d1d36ed5f544b3d2c",
    "vis26-04-fwer": "7837b8c2b7588849c419a6bd901bd4ecd8fd24b6a114c326e9f61942772d7f5b",
    "vis26-04-fdr": "29d10833cd578692db9173a345556379a96eafc6ea06698a7a53347460cf7f6b",
    "vis26-04-check": "262c8bbcea534a805946c998225d65e7fdba0c616ec293ba7417379bea985e35",
    "vis26-04-adjusted": "77aced75dc0ccffc9253c26faf1154bbf556a5a720daf591777a5cd9bc90a99b",
    "vis26-04-choose": "56e60ec2d7f91603e0d24d7a7f94617e949581c77419777d36dc221bcfc10c8b",
    "vis26-04-sim": "05d015a62eb540145af3e562fefa776ac19acb0020aaf56f2154591aa9003a6e",
    "vis26-04-design": "fd6a38befe29d90407c87cd89a81426f1f72c404d9ed41887eb1e4b9740ad056",
    "vis26-04-setup": "77474a3ce379f453858591927612d0ad01c2409331276899e224d0eaeff13ed5",
    "vis26-04-setup-errors": "0d55cfb4c9feebc3796596fca699893d507e0d57d5e7109f47d3a3d104063d14",
    "vis26-04-sample-size": "d6f22c38eb973dbd53d4271a863f91efd28d5ebffb83120fa29c785fef3571a4",
    "vis26-04-allocation": "69e74e805500144e6477f3f67ffd9525901923e304b8ec91ead38a33d2416a45",
    "vis26-04-metrics": "45ffb8f7958f01b741676b075862291ebd8c236c597ed2e59610f9cdc18a2f91",
    "vis26-04-guardrail": "821651969bdece8f16d5846c1bbdb5b36d31a861a1293e5fb53ef1b04a433815",
    "vis26-04-guardrail-power": "a16589adc3d6ec70fe9e068ba581742c8e989e1e8bda04bd1e7c054f26b83195",
    "vis26-04-iut": "d4d75af64b0968ac1184e683b0ea5b564682a072304c1b816f4f527dcfb724b3",
    "vis26-04-spotify-full": "132d9c4d7648144526c6ee4396fd607d6375803f40626cd46ee784d59d69d312",
    "vis26-04-conclusion": "ddad98647ec16f042af9e49ab2650091a19f7cfed86a383d82e4ab514a6edb62"
}

LEADS = {
    "vis26-04-task": "Парадокс Райна: 14 «экстрасенсов» из тысячи — не чудо",
    "vis26-04-multiple": "Множественное тестирование раздувает ошибку первого рода",
    "vis26-04-formal": "FWER и FDR: что именно контролируем",
    "vis26-04-consequences": "Цена множественности: медицина, e-commerce и p-hacking",
    "vis26-04-methods": "Методы контроля ошибок: FWER и FDR",
    "vis26-04-fwer": "FWER: Бонферрони, Холм, Шидак",
    "vis26-04-fdr": "FDR: Бенджамини–Хохберг и Бенджамини–Йекутиели",
    "vis26-04-check": "Проверка ручных реализаций",
    "vis26-04-adjusted": "Скорректированные p-value",
    "vis26-04-choose": "Как выбрать метод",
    "vis26-04-sim": "Симуляция: зависимые и независимые тесты",
    "vis26-04-design": "Поправки закладывают в дизайн эксперимента",
    "vis26-04-setup": "Сетап: 5 групп, эффект 0.5% и 10 сравнений",
    "vis26-04-setup-errors": "Поправки в сетапе: FWER и потеря мощности",
    "vis26-04-sample-size": "Сколько стоит поправка: сценарии размера выборки",
    "vis26-04-allocation": "Правило квадратного корня: контрольная группа больше в √k раз",
    "vis26-04-metrics": "Правило запуска задаёт, что поправлять",
    "vis26-04-guardrail": "Позиция курса по guardrail-метрикам",
    "vis26-04-guardrail-power": "Мощность guardrail и цена нехватки",
    "vis26-04-iut": "6. Множественность и гейткипинг",
    "vis26-04-spotify-full": "Полная версия правила Spotify",
    "vis26-04-conclusion": "Заключение"
}

NEW_KINDS = {"vis26-04-task": "fragment", "vis26-04-multiple": "fragment", "vis26-04-formal": "fragment", "vis26-04-consequences": "fragment", "vis26-04-methods": "fragment", "vis26-04-fwer": "fragment", "vis26-04-fdr": "fragment", "vis26-04-check": "slide", "vis26-04-adjusted": "slide", "vis26-04-choose": "fragment", "vis26-04-sim": "fragment", "vis26-04-design": "fragment", "vis26-04-setup": "fragment", "vis26-04-setup-errors": "slide", "vis26-04-sample-size": "slide", "vis26-04-allocation": "slide", "vis26-04-metrics": "fragment", "vis26-04-guardrail": "slide", "vis26-04-guardrail-power": "slide", "vis26-04-iut": "slide", "vis26-04-spotify-full": "slide", "vis26-04-conclusion": "slide"}

OLD_MARKS = {"#0": "slide", "zBbI-EN60bQ-": "slide", "LDNN4C1Hz-RS": "slide", "O03f0OHK8YEL": "slide", "BuNlSBnTetoD": "slide", "GMV63YfHe5m7": "slide", "H1a9UtpDiI9w": "slide", "4lg1gJCxiMNW": "slide", "iQLkPXCoa9bS": "slide", "tCBhB1nPX9_u": "slide", "AInscqj1cv5r": "slide", "1TPgCEcma3jn": "slide", "oQd4CR9i3TiX": "slide"}

NUM_SOURCES = {
    '9': 4, '14': 4, '10': 4, '11': 6,
    '1024': 6, '1.07%': 6, '1000': 7, '10.7': 7,
    '0.194': 7, '0.15': 7, '100': 10, '99.4%': 10,
    '50': 10, '0.05': 10, '10 000': 10, '0.9241': 11,
    '0.9231': 11, '30%': 14, '84.2%': 14, '12.4%': 14,
    '36%': 17, '0.00512': 27, '0.005': 27, '20%': 33,
    '0.7%': 35, '0.8%': 35, '3.1%': 35, '6.3': 35,
    '3.8': 35, '3.9': 35, '4.5': 37, '300': 40,
    '40': 40, '0.01': 40, '0.1': 40, '0.001': 42,
    '0.006': 42, '0.015': 42, '0.041': 42, '0.246': 42,
    '0.123': 42, '0.062': 42, '0.151': 42, '0.285': 47,
    '0.401': 47, '20': 48, '0.526': 49, '0.040': 49,
    '0.141': 49, '0.559': 49, '0.421': 49, '0.409': 49,
    '0.800': 49, '25%': 50, '0.5%': 54, '1 000 000': 58,
    '6281': 60, '0.208': 62, '0.026': 62, '0.03': 62,
    '0.033': 62, '0.089': 62, '0.213': 62, '0.387': 62,
    '0.497': 62, '0.519': 62, '9155': 64, '+45.8%': 64,
    '9345': 64, '+48.8%': 64, '10653': 64, '+69.6%': 64,
    '15858': 64, '+152.5%': 64, '0.26': 67, '0.2': 67,
    '5.1%': 72, '0.1002': 72, '0.1056': 72, '11.3%': 72,
    '8.6%': 75, '2.26': 75, '5%': 77, '90%': 77,
    '95%': 77, '2.5%': 77, '80%': 77, '1,237': 77,
    '−0.25': 77, '2,199': 77, '1.8': 77, '−0.50': 77,
    '4,947': 77, '4.0': 77, '−0.75': 77, '19,785': 77,
    '16.0': 77, '08': 78,
}


TITLES = ["04. Множественное тестирование гипотез", "Задачка", "Фундаментальная проблема множественного тестирования",
          "Формальное обоснование", "Критические последствия", "Методы контроля ошибок", "FWER", "FDR",
          "Проверка ручных реализаций", "Скорректированные p-value", "Что в итоге использовать?", "Симуляция",
          "Учёт поправок при дизайне эксперимента", "Сетап эксперимента",
          "Поправки в сетапе: FWER и потеря мощности", "Сколько стоит поправка: сценарии размера выборки",
          "Правило квадратного корня: контрольная группа больше в √k раз", "На какую метрику смотреть?",
          "Позиция курса по guardrail-метрикам", "Мощность guardrail и цена нехватки",
          "6. Множественность и гейткипинг", "Полная версия правила Spotify", "Заключение"]
LAYOUTS = ["title"] + ["text"] * 22
SECTIONS = ["04. Множественное тестирование гипотез", "Задачка",
            "Фундаментальная проблема множественного тестирования", "Формальное обоснование",
            "Критические последствия"] + ["Методы контроля ошибок"] * 7 + \
           ["Учёт поправок при дизайне эксперимента"] * 5 + ["На какую метрику смотреть?"] * 6
TC = [479, 323, 414, 384, 571, 285, 402, 395, 216, 256, 397, 379, 391, 275, 256, 436, 353, 507, 447, 399, 453, 392, 576]
FRAGMENTS = [0, 1, 1, 1, 1, 1, 1, 1, 0, 0, 1, 1, 1, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0]
FIGS = [0] * 23
CARDS = {
    0: ["c0"],
    1: ["zBbI-EN60bQ-", "vis26-04-task"],
    2: ["LDNN4C1Hz-RS", "vis26-04-multiple"],
    3: ["O03f0OHK8YEL", "vis26-04-formal"],
    4: ["BuNlSBnTetoD", "vis26-04-consequences"],
    5: ["GMV63YfHe5m7", "vis26-04-methods"],
    6: ["H1a9UtpDiI9w", "vis26-04-fwer"],
    7: ["4lg1gJCxiMNW", "vis26-04-fdr"],
    8: ["vis26-04-check"],
    9: ["vis26-04-adjusted"],
    10: ["iQLkPXCoa9bS", "vis26-04-choose"],
    11: ["tCBhB1nPX9_u", "vis26-04-sim"],
    12: ["AInscqj1cv5r", "vis26-04-design"],
    13: ["1TPgCEcma3jn", "vis26-04-setup"],
    14: ["vis26-04-setup-errors"],
    15: ["vis26-04-sample-size"],
    16: ["vis26-04-allocation"],
    17: ["oQd4CR9i3TiX", "vis26-04-metrics"],
    18: ["vis26-04-guardrail"],
    19: ["vis26-04-guardrail-power"],
    20: ["vis26-04-iut"],
    21: ["vis26-04-spotify-full"],
    22: ["vis26-04-conclusion"],
}
COVER = {
    'Задачка': 1,
    'Фундаментальная проблема множественного тестирования': 2,
    'Формальное обоснование': 3,
    'Критические последствия': 4,
    'Методы контроля ошибок': 5,
    'FWER': 6,
    'FDR': 7,
    'Проверка ручных реализаций': 8,
    'Скорректированные p-value': 9,
    'Что в итоге использовать?': 10,
    'Симуляция': 11,
    'Учёт поправок при дизайне эксперимента': 12,
    'Сетап эксперимента': 13,
    'На какую метрику смотреть?': 17,
    'Позиция курса по guardrail-метрикам': 18,
    '6. Множественность и гейткипинг': 20,
    'Заключение': 22,
}
# Chrome-замер 04 (1280×900, site_out/vis26-04-shots/tester-browser-facts.json): долг стиля VIS-26 пакета 4 —
# 19 не-title слайдов с fill < 0,5; минимум 0.186 на слайде 14. Пилотные реестры 02/16 НЕ расширяются.
FILL_DEBT_04 = frozenset({1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 18, 19, 20, 21})
FILL_MIN_04 = 0.186
FILL_MIN_SLIDES_04 = frozenset({14})
SHRUNK_OK_04 = {}
NEW_MD_TC = {
    'vis26-04-task': 316, 'vis26-04-multiple': 362, 'vis26-04-formal': 362, 'vis26-04-consequences': 359,
    'vis26-04-methods': 263, 'vis26-04-fwer': 398, 'vis26-04-fdr': 392, 'vis26-04-check': 216,
    'vis26-04-adjusted': 256, 'vis26-04-choose': 372, 'vis26-04-sim': 370, 'vis26-04-design': 353,
    'vis26-04-setup': 257, 'vis26-04-setup-errors': 256, 'vis26-04-sample-size': 436, 'vis26-04-allocation': 353,
    'vis26-04-metrics': 296, 'vis26-04-guardrail': 447, 'vis26-04-guardrail-power': 399, 'vis26-04-iut': 453,
    'vis26-04-spotify-full': 392, 'vis26-04-conclusion': 576,
}
NEW_TC = NEW_MD_TC
OLD_SHA04 = 'b2f5498968b9ac00a14df9f35233f62ba8f5259d38e4b9a7e7039ebab28f8ab1'
OLD_CACHE04 = 'ec12cbffc1041de329fb910b610046741c616226512ba78c8dad8649d7424100'
TOOL_SHA = '732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458'
EXCLUDED_TOKENS = {'0', '1', '2', '3', '4', '5', '6'}
TOKEN_RX = re.compile(r'(?<![\w.,])[−+-]?\d+(?:[ \u00a0]\d{3})*(?:[.,]\d+)?%?')
BASE_READING = 29
BASE_TOC = 22


def _src(c):
    s = c.get('source', '')
    return ''.join(s) if isinstance(s, list) else (s or '')


def _cell_id(c):
    return (c.get('metadata') or {}).get('id') or c.get('id')


def _by_id(cells, cid):
    return next((c for c in cells if _cell_id(c) == cid), None)


def _nb():
    return json.loads(NB04.read_text(encoding='utf-8'))


def _git_bytes(rev, rel):
    r = subprocess.run(['git', 'show', f'{rev}:{rel}'], cwd=ROOT, capture_output=True)
    return r.stdout if r.returncode == 0 else None


def _base_nb():
    raw = _git_bytes(PKG_BASE, NB04.relative_to(ROOT).as_posix())
    assert raw, 'нет снимка ноутбука 04 на PKG_BASE'
    return json.loads(raw.decode('utf-8'))


def _mod(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


def _m26():
    if str(TESTS) not in sys.path:
        sys.path.insert(0, str(TESTS))
    return _mod('vis26_master_for_04', TESTS / 'test_VIS26.py')


def _out_text(c):
    parts = []
    for o in c.get('outputs') or []:
        if not isinstance(o, dict):
            continue
        t = o.get('text')
        if isinstance(t, list):
            parts.append(''.join(str(x) for x in t))
        elif isinstance(t, str):
            parts.append(t)
        for mime, v in (o.get('data') or {}).items():
            if str(mime).startswith('text/'):
                parts.append(''.join(v) if isinstance(v, list) else str(v))
    return '\n'.join(parts)


def _num_norm(s):
    return (s or '').replace('−', '-').replace('\u00a0', ' ').replace(' ', '').replace('_', '').replace(',', '') \
        .replace('%', '').replace('+', '')


def _base_cells(nb):
    return [c for c in nb['cells'] if _cell_id(c) not in NEW_MD]


def _base_text(i, nb=None):
    nb = nb or _nb()
    c = _base_cells(nb)[i]
    txt = _src(c) + '\n' + (_out_text(c) if c.get('cell_type') == 'code' else '')
    return _num_norm(txt)


def _spec_md():
    spec = SPEC.read_text(encoding='utf-8')
    sec = spec.split('## 4. Дословные источники', 1)[1].split('## 5.', 1)[0]
    pat = re.compile(r"^`(vis26-04-[a-z-]+)` \((?:fragment|slide); after `([^`]+)`\):\n```markdown\n(.*?)\n```",
                     re.M | re.S)
    return {m.group(1): (m.group(3), m.group(2)) for m in pat.finditer(sec)}


def _build_data(nb):
    build = _mod('env_build_vis26_04_src', ROOT / 'env' / 'build.py')
    return build.build_lesson_data(nb, type('L', (), {'id': 'x', 'slug': 'x'})())


# Позиционные id фигурных ячеек 04 (metadata.id у них нет) сдвинулись после вставки 22 md-ячеек:
# static c7→c8, c49→c60, c75→c97; interact c15→c18, c35→c42, c72→c88 (уточнение формана, specs/VIS-26-04.md).
_SHIFT04_INTERACT = (('c15', 'c18'), ('c35', 'c42'), ('c72', 'c88'))
_SHIFT04_STATIC = (('c7', 'c8'), ('c49', 'c60'), ('c75', 'c97'))


def _shift_name(name):
    """Имя файла l04 на дереве после пакета 4 по имени из манифеста PKG_BASE (только переименование)."""
    for old, new in _SHIFT04_INTERACT:
        name = name.replace(old + '__', new + '__')
    for old, new in _SHIFT04_STATIC:
        if name.startswith(old + '-'):
            name = new + name[len(old):]
    return name


_UNSHIFT_CELL = {'c8': 'c7', 'c60': 'c49', 'c97': 'c75', 'c18': 'c15', 'c42': 'c35', 'c88': 'c72'}
_SHIFT_CELL = {v: k for k, v in _UNSHIFT_CELL.items()}


def _unshift_str(s):
    """Имя файла l04: обратное переименование (только имена файлов/ячейки, не sha-строки)."""
    for new, old in (('c18', 'c15'), ('c42', 'c35'), ('c88', 'c72'), ('c60', 'c49'), ('c97', 'c75')):
        s = s.replace(new, old)
    return re.sub(r'(?<![0-9A-Za-z])c8(?![0-9])', 'c7', s)


# Круг 2 (уточнение формана №2): отчёт и preview пересобраны штатно по новому манифесту l04
# (fingerprint 8b878a4b…caa8; ссылки preview — на фактические c8/c60/c97). Проверки строгие, без нормализации имён.
REPORT_SHA = '2e74d42657238f8b9ccac02fd93370f7ef4564370ca83b363f948d66cbd6e9f7'
PREVIEW_SHA = 'c1191e8bb83960e192fd40ff61d58c1391b1f973494b89bfeec9b8fc560d4a51'
REPORT_FP = 'e65132cd7c1277b73207080f0adebe4aaa624534897d397e02cb6851e3b7dc6e'


def _viz_fp(viz):
    return viz.fingerprint_of(viz.load_manifests())


def _strip_t(o):
    if isinstance(o, dict):
        return {k: _strip_t(v) for k, v in o.items() if k not in ('t_first', 't_frames')}
    if isinstance(o, list):
        return [_strip_t(v) for v in o]
    return o


def _man_files(m):
    out = []
    for f in m['figures']:
        out += [f['light'], f['dark']]
    for e in m['interact']:
        for fr in e['frames']:
            out += [fr['files']['light'], fr['files']['dark']]
        out += [e['ref']['light'], e['ref']['dark']]
    return out


# ---------------------------------------------------------------- VIS-193.04: покрытие 04

def _vis193_04_problems(datas, manifest, m26):
    """Пакетная проверка колоды 04: мастер `_vis26_problems` + состав §3 + запрет c39/c41/c76/c78/c79 и фигур в колоде."""
    d = datas['l04']
    problems = list(m26._vis26_problems(datas, manifest))
    if len(m26._blocks(d)) != 22:
        problems.append(f'TOC 04: блоков {len(m26._blocks(d))} != 22')
    if len(m26._required(d, 'l04')) != 17:
        problems.append(f'требуемых блоков 04: {len(m26._required(d, "l04"))} != 17')
    slides = (d.get('deck') or {}).get('slides') or []
    if len(slides) != 23:
        problems.append(f'слайдов 04: {len(slides)} != 23')
    if [s['title'] for s in slides] != TITLES:
        problems.append('титулы слайдов != §3')
    if [s['layout'] for s in slides] != LAYOUTS:
        problems.append('layouts слайдов != §3')
    if [s['section'] for s in slides] != SECTIONS:
        problems.append('sections слайдов != §3')
    by_i = {c['i']: c for c in d['cells']}
    deck_ids = {by_i[i].get('id') for s in slides for i in (s.get('cells') or []) if i in by_i}
    for cid in ('c48', 'c50', 'c98', 'c100', 'c101'):
        if cid in deck_ids:
            problems.append(f'{cid} (бывш. c39/c41/c76/c78/c79) не должен входить в колоду 04')
    for s in slides:
        for i in s.get('cells') or []:
            if (by_i.get(i, {}).get('figures') or by_i.get(i, {}).get('interact')):
                problems.append(f'слайд {s["n"]}: фигурная ячейка {by_i[i].get("id")} в колоде 04')
    return problems


def test_vis193_04_coverage_and_deck(built_site):
    """VIS-193.04: 04 — колода marked/draft=false, 23 слайда §3 (1 title + 22 text + 0 hero), 8 секций,
    титул 0 == H1; TOC 04 = 22 блока (17 треб. + 5 служ.: «Библиотеки» i=1; «Ответы» i=6; «Проверьте себя» i=102;
    «Задание» i=103; «Источники» i=106 — индексы после вставок; до вставок §1.1: 1,5,80,81,84); покрытие 17/17 (три
    блока 18/20/22 покрыты по title, section наследует «На какую метрику смотреть?»); c39/c41/c76/c78/c79 (id-less,
    в сборке c48/c50/c98/c100/c101) и ни одной фигурной ячейки в колоде; `_vis26_problems` пуст.
    Детекторы на копиях/мутированном ноутбуке: пропажа слайдов 6/18/20/22, переименование bold-лида, ATX
    в новом md (TOC 23), метка c76/c78 (24/25 слайдов), метка фигурной c7 — красные."""
    m26 = _m26()
    _, manifest, datas = m26._env(built_site)
    d = datas['l04']
    assert d['deck']['split'] == 'marked' and d['deck']['draft'] is False
    slides = d['deck']['slides']
    assert len(slides) == 23
    assert [s['n'] for s in slides] == list(range(23))
    assert [s['title'] for s in slides] == TITLES
    assert [s['layout'] for s in slides] == LAYOUTS
    assert [s['section'] for s in slides] == SECTIONS
    assert Counter(s['layout'] for s in slides) == {'title': 1, 'text': 22}
    assert len({s['section'] for s in slides}) == 8
    assert slides[0]['title'] == '04. Множественное тестирование гипотез'
    assert not any(s.get('layout_error') for s in slides)
    blocks = m26._blocks(d)
    assert len(blocks) == 22
    req = m26._required(d, 'l04')
    assert len(req) == 17
    service = sorted(b['text'] for b in blocks if m26._is_service(b['text'], 'l04'))
    assert service == sorted(['Библиотеки', 'Ответы', 'Проверьте себя', 'Задание', 'Источники'])
    bi = {b['i']: b['text'] for b in blocks}
    assert bi[1] == 'Библиотеки' and bi[3] == 'Задачка' and bi[6] == 'Ответы'
    assert bi[10] == 'Фундаментальная проблема множественного тестирования'
    assert bi[14] == 'Формальное обоснование' and bi[19] == 'Критические последствия'
    assert bi[22] == 'Методы контроля ошибок' and bi[24] == 'FWER' and bi[35] == 'FDR'
    assert bi[48] == 'Проверка ручных реализаций' and bi[50] == 'Скорректированные p-value'
    assert bi[52] == 'Что в итоге использовать?' and bi[55] == 'Симуляция'
    assert bi[62] == 'Учёт поправок при дизайне эксперимента' and bi[65] == 'Сетап эксперимента'
    assert bi[89] == 'На какую метрику смотреть?' and bi[98] == 'Позиция курса по guardrail-метрикам'
    assert bi[100] == '6. Множественность и гейткипинг' and bi[101] == 'Заключение'
    assert bi[102] == 'Проверьте себя' and bi[103] == 'Задание' and bi[106] == 'Источники'
    cov = m26._covered_map(d, 'l04')
    assert cov == COVER, cov
    assert all(v is not None for v in cov.values())
    assert m26._vis26_problems(datas, manifest) == []
    assert _vis193_04_problems(datas, manifest, m26) == []
    for n in (18, 20, 22):
        assert slides[n]['section'] == 'На какую метрику смотреть?', n
    # c39/c41/c76/c78/c79 и фигурные ячейки не в колоде
    by_i = {c['i']: c for c in d['cells']}
    deck_ids = {by_i[i].get('id') for s in slides for i in s['cells']}
    for cid in ('c48', 'c50', 'c98', 'c100', 'c101'):
        assert cid not in deck_ids, cid
    for i in (8, 18, 42, 60, 88, 97):
        assert by_i[i].get('id') not in deck_ids, by_i[i].get('id')
        assert by_i[i].get('figures') or by_i[i].get('interact'), i
    # --- детекторы
    for n in (6, 18, 20, 22):
        mut = copy.deepcopy(datas)
        mut['l04']['deck']['slides'].pop(n)
        assert m26._vis26_problems(mut, manifest), f'пропажа слайда {n} 04 не поймана мастером'
        assert _vis193_04_problems(mut, manifest, m26), f'пропажа слайда {n} 04 не поймана пакетной проверкой'
    for cid, newlead in (('vis26-04-guardrail', '**Позиция курса**'),
                         ('vis26-04-iut', '**6. Множественность**'),
                         ('vis26-04-conclusion', '**Итоги**')):
        nbm = copy.deepcopy(_nb())
        c = _by_id(nbm['cells'], cid)
        assert c['source'][0].startswith('**')
        c['source'][0] = newlead + '\n'
        data_m = _build_data(nbm)
        mut = copy.deepcopy(datas)
        mut['l04'] = data_m
        assert m26._vis26_problems(mut, manifest), f'переименование bold-лида {cid} не поймано'
        assert _vis193_04_problems(mut, manifest, m26)
    # ATX в новом md → TOC 23 → красный
    nbm = copy.deepcopy(_nb())
    # VIS-30: only-ячейки чтению не видны — берём видимую markdown-ячейку вне колоды (без метки slideshow)
    c = next(x for x in nbm['cells'] if x.get('cell_type') == 'markdown'
             and not (x.get('metadata') or {}).get('slideshow')
             and not ''.join(x.get('source', [])).lstrip().startswith('#'))
    c['source'] = ['### Лишний блок\n', '\n'] + list(c['source'])
    data_m = _build_data(nbm)
    assert len(m26._blocks(data_m)) == 23, 'новый ATX не увеличил TOC 04 до 23'
    mut = copy.deepcopy(datas)
    mut['l04'] = data_m
    assert _vis193_04_problems(mut, manifest, m26), 'новый H3 (TOC 23) у DONE 04 не пойман'
    # пометить c76 (новый индекс 98) slide → 24 слайда
    nbm = copy.deepcopy(_nb())
    nbm['cells'][98].setdefault('metadata', {})['slideshow'] = {'slide_type': 'slide'}
    data_m = _build_data(nbm)
    assert len(data_m['deck']['slides']) == 24, len(data_m['deck']['slides'])
    mut = copy.deepcopy(datas)
    mut['l04'] = data_m
    assert _vis193_04_problems(mut, manifest, m26), 'метка c76 (24 слайда) не поймана'
    # пометить c78 (новый индекс 100) slide → 24 слайда
    nbm = copy.deepcopy(_nb())
    nbm['cells'][100].setdefault('metadata', {})['slideshow'] = {'slide_type': 'slide'}
    data_m = _build_data(nbm)
    assert len(data_m['deck']['slides']) == 24, len(data_m['deck']['slides'])
    mut = copy.deepcopy(datas)
    mut['l04'] = data_m
    assert _vis193_04_problems(mut, manifest, m26), 'метка c78 (24 слайда) не поймана'
    # пометить фигурную c7 (новый индекс 8) slide → фигура в колоде
    nbm = copy.deepcopy(_nb())
    nbm['cells'][8].setdefault('metadata', {})['slideshow'] = {'slide_type': 'slide'}
    data_m = _build_data(nbm)
    mut = copy.deepcopy(datas)
    mut['l04'] = data_m
    assert _vis193_04_problems(mut, manifest, m26), 'метка фигурной c7 не поймана'


# ---------------------------------------------------------------- VIS-194.04: тексты, численность, фигуры

def _vis194_04_problems(nb, build):
    problems = []
    cells = nb['cells']
    if len(cells) != 107:
        problems.append(f'ячеек {len(cells)} != 107')
    ids = [_cell_id(c) for c in cells if _cell_id(c)]
    if len(ids) != 82 or len(set(ids)) != 82:
        problems.append(f'id {len(ids)}/{len(set(ids))} != 82 уникальных')
    base = _base_cells(nb)
    if len(base) != 85:
        problems.append(f'базовых ячеек {len(base)} != 85')
    if sum(1 for c in base if not _cell_id(c)) != 25:
        problems.append('существующих ячеек без id != 25')
    marked = [c for c in cells if (c.get('metadata') or {}).get('slideshow')]
    if len(marked) != 35:
        problems.append(f'меток {len(marked)} != 35')
    kinds = Counter((c.get('metadata') or {})['slideshow'].get('slide_type') for c in marked)
    if dict(kinds) != {'slide': 23, 'fragment': 12}:
        problems.append(f'метки {dict(kinds)} != 23 slide + 12 fragment')
    new_cells = [c for c in cells if _cell_id(c) in NEW_MD]
    if len(new_cells) != 22:
        problems.append(f'новых md-ячеек {len(new_cells)} != 22')
    # id-less с39/c41/c76/c78/c79 и фигурные ячейки без меток
    for idx in (8, 18, 42, 48, 50, 60, 88, 97, 98, 100, 101):
        if (cells[idx].get('metadata') or {}).get('slideshow') is not None:
            problems.append(f'ячейка индекса {idx}: лишняя метка slideshow')
    spec_md = _spec_md()
    if set(spec_md) != set(NEW_MD):
        problems.append(f'эталон §4 распознан не полностью: {sorted(spec_md)}')
    for cid in NEW_MD:
        text, after = spec_md.get(cid, (None, None))
        c = _by_id(cells, cid)
        if c is None:
            problems.append(f'нет новой md-ячейки {cid}')
            continue
        if _src(c) != text:
            problems.append(f'{cid}: source != эталону §4 дословно')
        if hashlib.sha256(_src(c).encode('utf-8')).hexdigest() != SPEC_SHA[cid]:
            problems.append(f'{cid}: sha256 source != §4')
        meta = c.get('metadata') or {}
        if meta.get('id') != cid or meta.get('slideshow') != {'slide_type': NEW_KINDS[cid], 'only': True}:
            problems.append(f'{cid}: metadata != id/slideshow {NEW_KINDS[cid]}')
        if set(c) != {'cell_type', 'metadata', 'source'} or c.get('cell_type') != 'markdown':
            problems.append(f'{cid}: состав ячейки не markdown {{cell_type, metadata, source}}')
        if 'id' in c:
            problems.append(f'{cid}: top-level id у новой ячейки')
        lines = (text or '').split('\n')
        if not lines or lines[0] != f'**{LEADS[cid]}**':
            problems.append(f'{cid}: первая строка не bold-лид **{LEADS[cid]}**')
        if len(lines) < 3 or lines[1] != '':
            problems.append(f'{cid}: после лида не пустая строка')
        if any(not ln.startswith('- ') for ln in lines[2:] if ln.strip()):
            problems.append(f'{cid}: не все строки после лида — пункты списка')
        if re.search(r'^\s{0,3}#{1,6}\s', text or '', re.M):
            problems.append(f'{cid}: ATX-заголовок в новой md-ячейке (изменит TOC чтения)')
        bullets = sum(1 for ln in lines if ln.startswith('- '))
        if not (2 <= bullets <= 5):
            problems.append(f'{cid}: пунктов {bullets} вне 2–5')
        if build._text_chars(text) != NEW_TC[cid]:
            problems.append(f'{cid}: text_chars != {NEW_TC[cid]}')
        pos = cells.index(c)
        prev = _cell_id(cells[pos - 1]) if pos > 0 else None
        if prev != AFTER[cid] or after != AFTER[cid]:
            problems.append(f'{cid}: стоит не сразу после {AFTER[cid]} (после {prev})')
    all_text = '\n'.join(_src(_by_id(cells, cid) or {}) for cid in NEW_MD)
    toks = set(TOKEN_RX.findall(all_text))
    for tok, idx in NUM_SOURCES.items():
        if _num_norm(tok) not in _base_text(idx, nb):
            problems.append(f'число {tok!r} не подтверждено источником c{idx}')
        if tok not in toks:
            problems.append(f'токен {tok!r} из NUM_SOURCES не встречается в тезисах')
    extra = sorted(toks - set(NUM_SOURCES) - EXCLUDED_TOKENS)
    if extra:
        problems.append(f'числовые токены без источника: {extra}')
    return problems


def _manifest_04_problems(cur, old):
    """Манифест l04 после перевыгонки: только sha/cache + переименование позиционных id фигур + тайминги;
    содержимое (sha фигур/кадров/ref, tool/requirements/docker) == PKG_BASE. Сверка по полям (sha-строки не
    переименовываются)."""
    problems = []
    if len(cur['figures']) != 6 or len(cur['interact']) != 3:
        problems.append(f'l04: figures/interact {len(cur.get("figures", []))}/{len(cur.get("interact", []))} != 6/3')
        return problems
    if cur['tool_sha256'] != old['tool_sha256'] or cur['tool_sha256'] != TOOL_SHA:
        problems.append('l04: tool_sha256 изменился')
    for k in ('requirements_sha256', 'docker_image_id'):
        if cur[k] != old[k]:
            problems.append(f'l04: {k} изменился')
    for fc, fo in zip(cur['figures'], old['figures']):
        if fc['cell'] != _SHIFT_CELL.get(fo['cell'], fo['cell']):
            problems.append(f'l04: figure.cell {fc["cell"]} != {fo["cell"]} (сдвиг)')
        if fc['light'] != _shift_name(fo['light']) or fc['dark'] != _shift_name(fo['dark']):
            problems.append(f'l04: figure {fc["cell"]}: имена файлов != переименованию')
        if fc['light_sha256'] != fo['light_sha256'] or fc['dark_sha256'] != fo['dark_sha256']:
            problems.append(f'l04: figure {fc["cell"]}: sha изменились')
    for ec, eo in zip(cur['interact'], old['interact']):
        if ec['cell'] != _SHIFT_CELL.get(eo['cell'], eo['cell']):
            problems.append(f'l04: interact.cell {ec["cell"]} != {eo["cell"]} (сдвиг)')
        if len(ec['frames']) != len(eo['frames']):
            problems.append(f'l04: interact {ec["cell"]}: кадров {len(ec["frames"])} != {len(eo["frames"])}')
            continue
        for k in sorted((set(ec) | set(eo)) - {'cell', 'frames', 'ref', 't_first', 't_frames'}):
            if ec.get(k) != eo.get(k):
                problems.append(f'l04: interact {ec["cell"]}: поле {k} изменилось')
        rc, ro = ec.get('ref') or {}, eo.get('ref') or {}
        if rc.get('sha256') != ro.get('sha256'):
            problems.append(f'l04: interact {ec["cell"]}: sha ref изменились')
        if rc.get('light') != _shift_name(ro.get('light', '')) or rc.get('dark') != _shift_name(ro.get('dark', '')):
            problems.append(f'l04: interact {ec["cell"]}: имена ref != переименованию')
        for ic, io in zip(ec['frames'], eo['frames']):
            for k in sorted((set(ic) | set(io)) - {'files'}):
                if ic.get(k) != io.get(k):
                    problems.append(f'l04: interact {ec["cell"]} кадр {ic.get("index")}: поле {k} изменилось')
            for side in ('light', 'dark'):
                if (ic.get('files') or {}).get(side) != _shift_name((io.get('files') or {}).get(side, '')):
                    problems.append(f'l04: interact {ec["cell"]} кадр {ic.get("index")}: {side} имя файла != сдвигу')
    if sorted(_shift_name(x) for x in _man_files(old)) != sorted(_man_files(cur)):
        problems.append('l04: набор имён файлов != переименованию базы')
    return problems


def test_vis194_04_texts_composition_figures(built_site):
    """VIS-194.04: 23 слайда §3 (title/layout/tc/frag/cells/figs/section; героев []); 107 ячеек, 82 id
    (у 25 существующих id нет), 35 меток (23 slide + 12 fragment), 85 существующих + 22 новых md; 22 тезиса == §4
    (sha/tc/bold-лид/без ATX/пункты 2–5/якорь after); NUM_SOURCES 98 токенов подтверждены source/outputs базовых
    ячеек, лишних нет; новых фигур нет (манифест l04: 6 figures / 3 interact, содержимое figures/interact == PKG_BASE
    после обратного переименования позиционных id c7→c8, c49→c60, c75→c97, c15→c18, c35→c42, c72→c88; sha те же);
    числа/отчёты/baseline/preview — байт-в-байт. Круг 2: reports/viz-figures.json и preview.html пересобраны штатно
    (REPORT_SHA/PREVIEW_SHA, fingerprint 8b878a4b…caa8, ссылки preview на c8/c60/c97; numbers.md и baseline байт-в-байт
    PKG_BASE). Детекторы: подмена числа/тезиса, удаление пункта, 6 пунктов, ATX, лишняя/снятая метка, сдвинутый
    якорь, чужая sha — красные."""
    m26 = _m26()
    viz = _mod('viz_vis26_04_194', TESTS / 'test_VIZ_figures.py')
    _, _manifest, datas = m26._env(built_site)
    d = datas['l04']
    slides = d['deck']['slides']
    by_i = {c['i']: c for c in d['cells']}
    assert len(slides) == 23
    assert [s['text_chars'] for s in slides] == TC
    assert [s['fragments'] for s in slides] == FRAGMENTS
    assert [s['figures'] for s in slides] == FIGS
    assert [s['title'] for s in slides] == TITLES
    assert [s['layout'] for s in slides] == LAYOUTS
    assert [s['section'] for s in slides] == SECTIONS
    assert len(d['cells']) == 107
    for n, ids_ in CARDS.items():
        got = [by_i[i].get('id') for i in slides[n]['cells']]
        assert got == ids_, (n, got)
    heroes = [(s['n'], next(by_i[i]['id'] for i in s['cells'] if by_i[i].get('figures')))
              for s in slides if s['layout'] == 'hero']
    assert heroes == []
    # text_chars == пересчёту build._text_chars
    build = _mod('env_build_vis26_04_194', ROOT / 'env' / 'build.py')
    for s in slides:
        md = [by_i[i].get('source') or '' for i in s['cells'] if by_i[i].get('type') == 'markdown']
        assert sum(build._text_chars(x) for x in md) == s['text_chars'], s['n']
    nb = _nb()
    got = _vis194_04_problems(nb, build)
    assert got == [], got[:12]
    # манифест l04: 6 static / 3 interact; содержимое == PKG_BASE, имена — по факту переименования
    man = json.loads((FIG / 'l04' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l04/manifest.json').decode('utf-8'))
    assert _manifest_04_problems(man, base_man) == [], _manifest_04_problems(man, base_man)[:5]
    for f in man['figures']:
        assert f['cell'] not in NEW_MD
        for side_key in ('light', 'dark'):
            rel = f'figures/l04/{f[side_key]}'
            cur_b = (ROOT / rel).read_bytes()
            assert hashlib.sha256(cur_b).hexdigest() == f[f'{side_key}_sha256'], rel
            old_rel = f'figures/l04/{_unshift_str(f[side_key])}'
            assert cur_b == _git_bytes(PKG_BASE, old_rel), f'{rel}: не байт-в-байт {old_rel}'
    for e in man['interact']:
        for name, sha in build._interact_files(e):
            rel = f'figures/l04/{name}'
            cur_b = (ROOT / rel).read_bytes()
            assert hashlib.sha256(cur_b).hexdigest() == sha, rel
            old_rel = f'figures/l04/{_unshift_str(name)}'
            assert cur_b == _git_bytes(PKG_BASE, old_rel), f'{rel}: не байт-в-байт {old_rel}'
    assert (ROOT / 'figures/l04/numbers.md').read_bytes() == \
        _git_bytes(PKG_BASE, 'figures/l04/numbers.md'), 'figures/l04/numbers.md: не байт-в-байт PKG_BASE'
    # VIS-23/VIS-24: baseline пересобран штатно (after VIS-23 → VIS-24); закреплён sha факта
    assert hashlib.sha256((ROOT / 'tests/fixtures/viz-figures-baseline.json').read_bytes()).hexdigest() == \
        'b4bd6b8c638b79b4baf894ef0d85021537e1bd4997c899a3f71461a76460f07f'
    # отчёт и preview пересобраны штатно (круг 2): новые sha; сырой preview_problems == [] (ссылки на c8/c60/c97)
    assert hashlib.sha256((ROOT / 'reports' / 'viz-figures.json').read_bytes()).hexdigest() == REPORT_SHA
    assert hashlib.sha256((ROOT / 'figures' / 'viz' / 'preview.html').read_bytes()).hexdigest() == PREVIEW_SHA
    prev_text = (ROOT / 'figures' / 'viz' / 'preview.html').read_text(encoding='utf-8')
    assert '../l04/c8-light.svg' in prev_text and '../l04/c8-dark.svg' in prev_text
    assert '../l04/c7-light.svg' not in prev_text and '../l04/c7-dark.svg' not in prev_text
    assert '../l04/c60-light.svg' in prev_text and '../l04/c97-light.svg' in prev_text
    vis06 = _mod('vis06_vis26_04_194', TESTS / 'test_VIS06.py')
    assert vis06.preview_problems(prev_text, FIG / 'viz', vis06.preview_manifests()) == [], \
        'сырой preview_problems != [] (ссылки preview на фактические файлы l04)'
    report = json.loads((ROOT / 'reports' / 'viz-figures.json').read_text(encoding='utf-8'))
    assert report['fingerprint'] == REPORT_FP == _viz_fp(viz)
    assert report['totals'] == {'lessons_with_figures': 23, 'static_figures': 212, 'static_svg': 206,
                                'static_png_heavy': 6, 'interact_sets': 35, 'interact_frames_svg': 400,
                                'interact_ref_svg': 25, 'svg_files': 1262}, report['totals']
    assert (report.get('violations') or {}).get('aspect_non_d3') == {'static': 140, 'interact': 375}
    # --- детекторы
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-04-task')
    c['source'] = [x.replace('14', '15') for x in c['source']]
    assert c['source'] != _by_id(nb['cells'], 'vis26-04-task')['source']
    assert _vis194_04_problems(mut, build), 'подмена числа тезиса не поймана'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-04-formal')
    c['source'] = c['source'][:3] + c['source'][4:]
    assert _vis194_04_problems(mut, build), 'удаление пункта не поймано'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-04-check')
    c['source'] = c['source'][:-1] + ['- шестой пункт\n', c['source'][-1]]
    assert _vis194_04_problems(mut, build), '6 пунктов (>5) не поймано'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-04-task')
    c['source'] = ['### Задачка\n', '\n'] + list(c['source'])
    assert _vis194_04_problems(mut, build), 'ATX-заголовок в новой md не пойман'
    mut = copy.deepcopy(nb)
    mut['cells'][98].setdefault('metadata', {})['slideshow'] = {'slide_type': 'slide'}
    assert _vis194_04_problems(mut, build), 'лишняя метка (c76) не поймана'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'zBbI-EN60bQ-')['metadata'].pop('slideshow', None)
    assert _vis194_04_problems(mut, build), 'снятая метка (zBbI-EN60bQ-) не поймана'
    mut = copy.deepcopy(nb)
    cs = mut['cells']
    i = next(k for k, c in enumerate(cs) if _cell_id(c) == 'vis26-04-task')
    cs[i], cs[i + 1] = cs[i + 1], cs[i]
    assert _vis194_04_problems(mut, build), 'сдвиг якоря vis26-04-task не пойман'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'vis26-04-task')['metadata']['id'] = 'vis26-04-t'
    assert _vis194_04_problems(mut, build), 'подмена id не поймана'


# ---------------------------------------------------------------- VIS-194.04 (Chrome): замер 04

@pytest.fixture(scope='module')
def facts26_04(built_site):
    """Chrome-замер 04 (23 слайда, 1280×900): факты страницы `_PAGE_JS` test_VIS19 (как facts26_03)."""
    v19 = _mod('vis19_for_vis26_04', TESTS / 'test_VIS19.py')
    env26 = pytest.importorskip('test_ENV26')
    if not env26._find_browser():
        pytest.skip('нет headless-браузера')
    env_dir, _manifest, _datas = _m26()._env(built_site)
    facts = {}
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            for n in range(23):
                v19._open_slide(env26, cdp, origin, 'l04', n)
                facts[str(n)] = env26._evaluate(cdp, v19._PAGE_JS)
    out = ROOT / 'site_out' / 'vis26-04-shots'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'tester-browser-facts.json').write_text(json.dumps(facts, ensure_ascii=False), encoding='utf-8')
    return facts


def test_vis194_04_browser_fill_overflow(built_site, facts26_04):
    """VIS-194.04 (Chrome 23 слайда, 1280×900): порог fill.min_ratio = 0,5 не понижен; fill < 0,5 у не-title —
    ровно FILL_DEBT_04 (19 слайдов, минимум 0.186 на слайде 14); авто-ужатие ровно SHRUNK_OK_04 = {} (все body 32px /
    title 48px); переполнений/горизонтального скролла нет (`_page_contract_problems` == []); minNonScript = 20;
    bodyClientWidth = 1824; точки 23, «N / 23», block-label == section; hero-слайдов нет; пилотные реестры 02/16
    не расширены. Детекторы: рост fill-долга, новое сжатие, переполнение, сдвиг layout — красные."""
    tokens = json.loads((ROOT / 'design' / 'tokens.json').read_text(encoding='utf-8'))
    assert tokens['slide']['fill']['min_ratio'] == 0.5, 'порог fill.min_ratio понижен'
    v19 = _mod('vis19_for_vis26_04_det', TESTS / 'test_VIS19.py')
    facts = facts26_04
    assert len(facts) == 23, len(facts)
    assert Counter(f['layout'] for f in facts.values()) == {'title': 1, 'text': 22}
    assert v19._page_contract_problems({'l04': facts}, tokens, tokens['slide']['font']['min']) == []
    got_fill = {int(k) for k, f in facts.items()
                if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
    assert got_fill == set(FILL_DEBT_04), sorted(got_fill)
    fills = {int(k): f['fill'] for k, f in facts.items() if f['layout'] != 'title'}
    assert round(min(fills.values()), 3) == FILL_MIN_04, min(fills.values())
    assert {k for k, v in fills.items() if round(v, 3) == FILL_MIN_04} == set(FILL_MIN_SLIDES_04)
    shrunk = {int(k): f['bodyVar'] for k, f in facts.items() if f['bodyVar'] != '32px'}
    assert shrunk == SHRUNK_OK_04, shrunk
    assert {f['bodyVar'] for f in facts.values()} == {'32px'}
    assert {f['titleVar'] for f in facts.values()} == {'48px'}
    assert min(f['minNonScript'] for f in facts.values()) == 20
    assert {f['bodyClientWidth'] for f in facts.values()} == {1824}
    _env_dir, _manifest, datas = _m26()._env(built_site)
    for n in range(23):
        f = facts[str(n)]
        assert f['dots'] == 23 and f['numText'] == f'{n + 1} / 23', (n, f.get('dots'), f.get('numText'))
        assert f['blockText'] == datas['l04']['deck']['slides'][n]['section'], n
    # пилотные реестры 02/16 не расширены
    assert set(v19.FILL_BASELINE) == {'l02', 'l16'} and set(v19.SHRUNK_OK) == {'l02', 'l16'}
    assert set(v19.FIGURE_TEXT_DEBT) == {'l02', 'l16'}
    # детекторы: рост долга, новое сжатие, переполнение, сдвиг layout — красные
    mut = copy.deepcopy(facts)
    mut['4']['fill'] = 0.49       # слайд 4 (text) вне FILL_DEBT_04 — рост долга
    grown = {int(k) for k, f in mut.items()
             if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
    assert grown != set(FILL_DEBT_04), 'рост fill-долга вне FILL_DEBT_04 не пойман'
    mut = copy.deepcopy(facts)
    mut['4']['bodyVar'] = '28px'
    assert {int(k): f['bodyVar'] for k, f in mut.items() if f['bodyVar'] != '32px'} != SHRUNK_OK_04, \
        'новое сжатие не поймано'
    mut = copy.deepcopy(facts)
    mut['4']['indicator'] = True
    assert v19._page_contract_problems({'l04': mut}, tokens, tokens['slide']['font']['min']), \
        'переполнение слайда не поймано'
    mut = copy.deepcopy(facts)
    mut['0']['layout'] = 'text'
    assert Counter(f['layout'] for f in mut.values()) != {'title': 1, 'text': 22}, 'сдвиг layout не пойман'


# ---------------------------------------------------------------- VIS-195.04: производство 04

def _vis195_04_problems(nb, ai):
    problems = []
    cells = nb['cells']
    ids = [_cell_id(c) for c in cells if _cell_id(c)]
    if len(cells) != 107 or len(ids) != 82 or len(set(ids)) != 82:
        problems.append(f'ячеек/id {len(cells)}/{len(ids)}/{len(set(ids))} != 107/82/82')
    marked = [c for c in cells if (c.get('metadata') or {}).get('slideshow')]
    if len(marked) != 35:
        problems.append(f'меток {len(marked)} != 35')
    if Counter((c.get('metadata') or {})['slideshow'].get('slide_type') for c in marked) != {'slide': 23, 'fragment': 12}:
        problems.append('метки не 23 slide + 12 fragment')
    ins = {cid for _, cid in ai.PINNED_EDITS_VIS26['new']}
    if not set(NEW_MD) <= ins or not ins <= set(ai.INSERTED_CELL_IDS):
        problems.append('новые id VIS-26 (04) не в INSERTED_CELL_IDS')
    if ai.VIS26_KEYS != ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17']:
        problems.append(f'VIS26_KEYS {ai.VIS26_KEYS} != [01, 16, 03, 04, 05, 06]')
    if len(ai.PINNED_EDITS_VIS26['marks']) != 191 or len(ai.PINNED_EDITS_VIS26['new']) != 303 \
            or ai.PINNED_EDITS_VIS26['cells'] != {}:
        problems.append('слой VIS-26 не 0 cells / 118 marks / 151 new')
    if {k for k, _ in ai.PINNED_EDITS_VIS26['marks']} != {'01', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'}:
        problems.append('marks VIS-26 должны быть у 01, 03, 04, 05 и 06')
    if {k for k, _ in ai.PINNED_EDITS_VIS26['new']} != {'01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'}:
        problems.append('new VIS-26 должны быть у 01, 16, 03, 04, 05 и 06')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['marks'].items() if k == '04') != 13:
        problems.append('меток 04 в слое != 13')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['new'].items() if k == '04') != 22:
        problems.append('новых 04 в слое != 22')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['marks'].items() if k == '05') != 19:
        problems.append('меток 05 в слое != 19')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['new'].items() if k == '05') != 21:
        problems.append('новых 05 в слое != 21')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['marks'].items() if k == '06') != 18:
        problems.append('меток 06 в слое != 18')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['new'].items() if k == '06') != 25:
        problems.append('новых 06 в слое != 25')
    if ai._pinned_vis26_layer_errors(ai.resolve_base()) != []:
        problems.append(f'слой VIS-26 красный: {ai._pinned_vis26_layer_errors(ai.resolve_base())[:3]}')
    if ai._pinned_vis26_new_cell_errors('t', '04', nb, ai._pinned_vis26_new_cells('04')) != []:
        problems.append('новые ячейки 04 не проходят _pinned_vis26_new_cell_errors')
    if ai.core_files_errors(ai.resolve_base(), ROOT, keys=['04']) != []:
        problems.append('core_files_errors(04) != []')
    for cid in NEW_MD:
        rec = ai.PINNED_EDITS_VIS26['new'].get(('04', cid))
        c = _by_id(cells, cid)
        if rec is None or c is None:
            problems.append(f'нет записи/ячейки {cid} в слое VIS-26')
            continue
        if hashlib.sha256(_src(c).encode('utf-8')).hexdigest() != rec['sha256']:
            problems.append(f'{cid}: sha source != слою VIS-26')
        if rec['sha256'] != SPEC_SHA[cid]:
            problems.append(f'{cid}: sha слоя != §4')
        if c.get('metadata') != rec['metadata'] or c.get('cell_type') != rec['cell_type']:
            problems.append(f'{cid}: metadata/cell_type != слою VIS-26')
        if rec.get('after') != AFTER[cid]:
            problems.append(f'{cid}: якорь слоя {rec.get("after")!r} != {AFTER[cid]!r}')
    for rid, kind in OLD_MARKS.items():
        rec = ai.PINNED_EDITS_VIS26['marks'].get(('04', rid))
        if rec is None or rec.get('slideshow') != {'slide_type': kind}:
            problems.append(f'{rid}: метка слоя VIS-26 не {kind}')
    return problems


def test_vis195_04_production(built_site):
    """VIS-195.04: 107 ячеек, 82 id (25 существующих без id не получают id), 35 меток (23 slide + 12 fragment;
    13 существующих — все slide); слой VIS-26: keys ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'], cells {}, marks 95 (24 у 01 + 21 у 03 +
    13 у 04 + 19 у 05 + 18 у 06), new 123 (28+2+25+22+21+25), `_pinned_vis26_layer_errors` == [], `core_files_errors(04)` == [],
    `core_files_errors(05)` == [], `core_files_errors(06)` == [];
    счётчики старших слоёв прежние; манифест l04: 6 figures / 3 interact, `_verify_lesson` == [], notebook_sha256 ==
    sha ноутбука (новый != PKG_BASE), cache_key сходится (новый), tool/requirements/docker прежние; содержимое 12
    static SVG + 126 cadres interact + numbers.md + reports/viz-figures.json + baseline + preview байт-в-байт PKG_BASE
    (имена фигур сдвинуты c7→c8, c49→c60, c75→c97, c15→c18, c35→c42, c72→c88); ADR 0047 рев. 21, 0034 рев. 15,
    0048 + VIS-26 пакет 4; отчёт 212/206/6/35/400/25/1262, aspect 140/375; allowlist 478; tests/README обновлён.
    Детекторы: подмена sha тезиса/манифеста/ревизии — красные."""
    import _facts
    import allowlist_registry as reg
    ai = _mod('ai_vis26_04', TESTS / 'test_AI_core_untouched.py')
    figbuild = _mod('fig_build_vis26_04', FIG / 'build.py')
    viz = _mod('viz_vis26_04', TESTS / 'test_VIZ_figures.py')
    nb = _nb()
    base = _base_nb()
    got = _vis195_04_problems(nb, ai)
    assert got == [], got[:12]
    # существующие 85 ячеек байт-в-байт (кроме metadata.slideshow у 13 зарегистрированных)
    cur_old = _base_cells(nb)
    assert len(cur_old) == 85 and len(base['cells']) == 85
    for i, (b, h) in enumerate(zip(base['cells'], cur_old)):
        for k in ('cell_type', 'source', 'outputs', 'execution_count', 'id'):
            if k == 'source' and hashlib.sha256(''.join(h.get('source') or []).encode('utf-8')).hexdigest() \
                    == ai._visgif01_cell_sha('04', _cell_id(b) or f'#{i}'):
                continue   # GIF-01: k4vNwSIhtva4 вернулась к исходной GIF-разметке (ENV-46); прочие ключи — база
            assert b.get(k) == h.get(k), (i, k)
        bm = dict(b.get('metadata') or {})
        hm = dict(h.get('metadata') or {})
        sw = hm.pop('slideshow', None)
        assert bm == hm, (i, 'metadata сверх slideshow')
        want = OLD_MARKS.get(_cell_id(b) or f'#{i}')
        if want is not None:
            assert sw == {'slide_type': want}, (i, sw, want, _cell_id(b))
        else:
            assert sw is None, (i, 'лишняя метка', _cell_id(b))
    assert ai.core_files_errors(ai.resolve_base(), ROOT, keys=['01', '03', '04', '05', '06']) == []
    # старшие слои — счётчики прежние
    assert len(ai.PINNED_EDITS_VIS09C) == 39 and len(ai.PINNED_EDITS_VIS09F['cells']) == 19 \
        and len(ai.PINNED_EDITS_VIS09F['new']) == 2 and len(ai.PINNED_EDITS_VIS08A['cells']) == 46 \
        and len(ai.PINNED_EDITS_VIS08A['deleted']) == 4 and len(ai.PINNED_EDITS_VIS08A['files']) == 18 \
        and len(ai.PINNED_EDITS_VIS20['cells']) == 14 and len(ai.PINNED_EDITS_VIS20['new']) == 9 \
        and len(ai.PINNED_EDITS_VIS22['cells']) == 12 and len(ai.PINNED_EDITS_VIS17) == 1 \
        and ai.PINNED_EDITS_VIS25['cells'] == {} and len(ai.PINNED_EDITS_VIS25['marks']) == 16 \
        and len(ai.PINNED_EDITS_VIS25['new']) == 22 and len(ai.PINNED_EDITS_VIS07) == 8
    assert len(ai.PINNED_EDITS_VIS30['cells']) == 24 and len(ai.PINNED_EDITS_VIS30['marks']) == 24 \
        and len(ai.PINNED_EDITS_VIS30['new']) == 23
    # манифест l04 свеж и корректен
    man = json.loads((FIG / 'l04' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l04/manifest.json').decode('utf-8'))
    assert _manifest_04_problems(man, base_man) == [], _manifest_04_problems(man, base_man)[:5]
    assert man['tool_sha256'] == TOOL_SHA and man['tool_sha256'] == _facts.tool_sha()
    nb_sha = hashlib.sha256(NB04.read_bytes()).hexdigest()
    assert nb_sha != OLD_SHA04 and man['notebook_sha256'] == nb_sha
    assert man['requirements_sha256'] == base_man['requirements_sha256']
    assert man['docker_image_id'] == base_man['docker_image_id']
    key = figbuild._cache_key(man['notebook_sha256'], man['requirements_sha256'], man['tool_sha256'],
                              man['docker_image_id'])
    assert man['cache_key'] == key and man['cache_key'] != base_man['cache_key'] == OLD_CACHE04
    assert figbuild._manifest_ok(FIG / 'l04' / 'manifest.json', key)
    assert figbuild._verify_lesson('l04', figbuild._find_lesson('l04'), FIG / 'l04') == []
    # diff манифеста: только sha/cache + переименование позиционных id фигур + interact
    diff = sorted(k for k in set(man) | set(base_man) if man.get(k) != base_man.get(k))
    assert {'cache_key', 'notebook_sha256'} <= set(diff) <= \
        {'cache_key', 'notebook_sha256', 'figures', 'interact'}, diff
    for side_key in ('light', 'dark'):
        for f in man['figures']:
            rel = f'figures/l04/{f[side_key]}'
            cur_b = (ROOT / rel).read_bytes()
            assert hashlib.sha256(cur_b).hexdigest() == f[f'{side_key}_sha256'], rel
            old_rel = f'figures/l04/{_unshift_str(f[side_key])}'
            assert cur_b == _git_bytes(PKG_BASE, old_rel), f'{rel}: не байт-в-байт {old_rel}'
    for e in man['interact']:
        for name, sha in figbuild._interact_files(e):
            rel = f'figures/l04/{name}'
            cur_b = (ROOT / rel).read_bytes()
            assert hashlib.sha256(cur_b).hexdigest() == sha, rel
            old_rel = f'figures/l04/{_unshift_str(name)}'
            assert cur_b == _git_bytes(PKG_BASE, old_rel), f'{rel}: не байт-в-байт {old_rel}'
    assert (ROOT / 'figures/l04/numbers.md').read_bytes() == \
        _git_bytes(PKG_BASE, 'figures/l04/numbers.md'), 'figures/l04/numbers.md: не байт-в-байт PKG_BASE'
    # VIS-23/VIS-24: baseline пересобран штатно (after VIS-23 → VIS-24); закреплён sha факта
    assert hashlib.sha256((ROOT / 'tests/fixtures/viz-figures-baseline.json').read_bytes()).hexdigest() == \
        'b4bd6b8c638b79b4baf894ef0d85021537e1bd4997c899a3f71461a76460f07f'
    # отчёт и preview пересобраны штатно (круг 2, уточнение №2): новые sha/fingerprint, ссылки l04 — на c8/c60/c97
    assert hashlib.sha256((ROOT / 'reports' / 'viz-figures.json').read_bytes()).hexdigest() == REPORT_SHA
    assert hashlib.sha256((ROOT / 'figures' / 'viz' / 'preview.html').read_bytes()).hexdigest() == PREVIEW_SHA
    prev_text = (ROOT / 'figures' / 'viz' / 'preview.html').read_text(encoding='utf-8')
    assert '../l04/c8-light.svg' in prev_text and '../l04/c8-dark.svg' in prev_text
    assert '../l04/c7-light.svg' not in prev_text and '../l04/c7-dark.svg' not in prev_text
    assert '../l04/c60-light.svg' in prev_text and '../l04/c97-light.svg' in prev_text
    report = json.loads((ROOT / 'reports' / 'viz-figures.json').read_text(encoding='utf-8'))
    assert report['totals'] == {'lessons_with_figures': 23, 'static_figures': 212, 'static_svg': 206,
                                'static_png_heavy': 6, 'interact_sets': 35, 'interact_frames_svg': 400,
                                'interact_ref_svg': 25, 'svg_files': 1262}, report['totals']
    assert (report.get('violations') or {}).get('aspect_non_d3') == {'static': 140, 'interact': 375}
    assert report['fingerprint'] == REPORT_FP == _viz_fp(viz)
    # ADR
    assert _facts.adr_revision(47) == 34 and _facts.adr_revision(34) == 27   # 26 — VIS-26 пакет 9 (после пакета 7: 25)
    adr47 = (DEC / '0047-visual-language.md').read_text(encoding='utf-8')
    adr34 = (DEC / '0034-lecture-environment.md').read_text(encoding='utf-8')
    adr48 = (DEC / '0048-slide-rules.md').read_text(encoding='utf-8')
    assert 'ревизия 34' in '\n'.join(adr47.splitlines()[:5])
    assert 'ревизия 27' in '\n'.join(adr34.splitlines()[:5])
    d8 = adr47.split('### D8', 1)[1].split('## Альтернативы', 1)[0]
    for tok in ('VIS-26, пакет 4', '23 слайда', '107 ячеек', '35 меток', '22 новых md', '515',
                '176/286/35/18', 'героев 18', 'VIS-26, пакет 5', '26 слайдов', '103 ячейки', '40 меток',
                '21 новый md', '514', '173/289/33/19', 'героев 19', 'VIS-26, пакет 6', '27 слайдов', '111 ячеек',
                '43 метки', '25 новых md', '509', '161/297/32/19'):
        assert tok in d8, f'ADR 0047 D8: нет «{tok}»'
    d31 = adr34.split('### D3.1', 1)[1].split('### D4', 1)[0]
    for tok in ('VIS-26, пакет 4', '515', '176/286/35/18', '107 ячеек', '35 меток', '22 новых md', '8 блоков',
                'VIS-26, пакет 5', '514', '173/289/33/19', '103 ячейки', '40 меток', '21 новый md', '6 секций',
                'VIS-26, пакет 6', '27 слайдов', '111 ячеек', '43 метки', '25 новых md', '509', '161/297/32/19',
                '11 секций'):
        assert tok in d31, f'ADR 0034 D3.1: нет «{tok}»'
    for tok in ('VIS-26, пакет 4', 'VIS-193.04', 'VIS-196.04', 'FILL_DEBT_04', '23 слайда', '107 ячеек',
                'VIS-26, пакет 5', 'VIS-193.05', 'VIS-196.05', 'FILL_DEBT_05', '26 слайдов', 'VIS-26, пакет 6',
                'VIS-193.06', 'VIS-196.06', 'FILL_DEBT_06'):
        assert tok in adr48, f'ADR 0048: нет «{tok}»'
    # allowlist 478; README
    env01 = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    assert reg.registry_problems(env01) == [] and reg.block_problems(env01, 'VIS-26') == []
    assert len(reg.flatten(reg.BLOCKS)) == 509   # VIS-21: +4 rx (блок VIS-21 перед VIS-18)
    readme = (TESTS / 'README.md').read_text(encoding='utf-8')
    assert 'test_VIS26_04.py' in readme and 'VIS-26, пакет 4' in readme
    # --- детекторы
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-04-task')
    c['source'] = [x.replace('14', '15') for x in c['source']]
    assert _vis195_04_problems(mut, ai), 'подмена sha нового тезиса (04) не поймана'
    ai2 = _mod('ai_vis26_04_b', TESTS / 'test_AI_core_untouched.py')
    ai2.PINNED_EDITS_VIS26['new'][('04', 'vis26-04-task')]['sha256'] = '0' * 64
    assert ai2._pinned_vis26_layer_errors(ai2.resolve_base()), 'подмена sha записи VIS-26 (04) не поймана'
    ai3 = _mod('ai_vis26_04_c', TESTS / 'test_AI_core_untouched.py')
    ai3.INSERTED_CELL_IDS = frozenset(x for x in ai3.INSERTED_CELL_IDS if x != 'vis26-04-task')
    assert ai3._pinned_vis26_layer_errors(ai3.resolve_base()), 'удаление id 04 из INSERTED_CELL_IDS не поймано'
    bad = copy.deepcopy(man)
    bad['notebook_sha256'] = '0' * 64
    assert bad['cache_key'] != figbuild._cache_key(bad['notebook_sha256'], bad['requirements_sha256'],
                                                   bad['tool_sha256'], bad['docker_image_id']), \
        'подмена notebook_sha256 манифеста l04 не поймана'
    tmp = ROOT / 'site_out' / 'vis26-04-shots' / 'tmp'
    tmp.mkdir(parents=True, exist_ok=True)
    p = tmp / 'manifest-bad.json'
    p.write_text(json.dumps(bad), encoding='utf-8')
    assert not figbuild._manifest_ok(p, bad.get('cache_key') or ''), 'подмена notebook_sha256 манифеста не поймана'
    bad = copy.deepcopy(man)
    bad['cache_key'] = '0' * 64
    assert not figbuild._manifest_ok(FIG / 'l04' / 'manifest.json', bad['cache_key']), 'STALE cache_key не пойман'
    # ревизия ADR
    assert _facts.adr_revision_of(adr47.replace('ревизия 34', 'ревизия 26', 1)) == 26
    assert _facts.adr_revision_of(adr34.replace('ревизия 27', 'ревизия 19', 1)) == 19


# ---------------------------------------------------------------- VIS-196.04: границы 04

REBASE_NODES_04 = [
    'tests/test_VIS26_08.py', 'tests/test_VIS26_11.py', 'tests/test_VIS136.py',
    'tests/test_AI_core_untouched.py', 'tests/test_VIS26.py', 'tests/test_VIS26_01.py', 'tests/test_VIS26_16.py',
    'tests/test_VIS26_03.py', 'tests/test_VIS09b.py', 'tests/test_VIS09c.py', 'tests/test_VIS09e.py',
    'tests/test_VIS09f.py', 'tests/test_VIS11.py', 'tests/test_VIS13.py', 'tests/test_VIS16.py',
    'tests/test_VIS17.py', 'tests/test_VIS18.py', 'tests/test_VIS19.py', 'tests/test_VIS20.py',
    'tests/test_VIS22.py', 'tests/test_VIS25.py', 'tests/test_VIS27.py', 'tests/test_VIS28.py',
    'tests/test_VIS08a.py', 'tests/test_ENV67.py', 'tests/README.md', 'tests/test_B04.py', 'tests/test_Q11.py',
    'tests/test_VIS15.py', 'tests/test_VIS26_05.py', 'tests/test_VIS26_06.py', 'tests/test_V15.py',
    'tests/test_VIS26_07.py', 'tests/test_VIS30.py',

    'tests/test_AI_core_untouched.py', 'tests/test_VIS07.py', 'tests/test_VIS08a.py', 'tests/test_VIS09b.py', 'tests/test_VIS09c.py', 'tests/test_VIS09f.py', 'tests/test_VIS11.py', 'tests/test_VIS16.py',
    'tests/test_VIS17.py', 'tests/test_VIS18.py', 'tests/test_VIS19.py', 'tests/test_VIS20.py', 'tests/test_VIS21.py', 'tests/test_VIS22.py', 'tests/test_VIS23.py', 'tests/test_VIS24.py',
    'tests/test_VIS25.py', 'tests/test_VIS26.py', 'tests/test_VIS26_07.py', 'tests/test_VIS26_09.py', 'tests/test_VIS27.py', 'tests/test_VIS28.py', 'tests/test_VIS30.py', 'tests/README.md',
    'tests/test_VIS26_10.py',
    'tests/test_VIS26_12.py', 'tests/test_VIS26_13.py',
    'tests/test_ENV06.py', 'tests/test_ENV40.py', 'tests/test_ENV67.py', 'tests/test_ENV31.py', 'tests/test_ENV33.py', 'tests/test_ENV57c.py',
    'tests/test_VIS29.py', 'tests/test_VIS21.py', 'tests/test_VIS23.py', 'tests/test_VIS24.py', 'tests/test_VIS13.py', 'tests/test_VIS09d.py', 'tests/site_build_helper.py',
    'tests/test_VIS26_17.py',
    'tests/allowlist_registry.py', 'tests/test_ENV01.py',
]
ALLOWED_DIFF_RX = [
    # MATH-01 (a421bbd7) и GIF-01 (ff02ca82): легитимные пути задач после базы пакета
    r'^README\.md$', r'^docs/HANDOFF\.md$', r'^practice-kit/kit/export\.py$',
    r'^env/css/app\.css$', r'^env/js/render\.js$', r'^env/presenter\.html$', r'^env/read\.html$',
    r'^specs/GIF-01\.md$', r'^reports/(coder|tester|reviewer)-GIF-01\.md$',
    r'^reports/cycles/GIF-01-.*\.json$',
    r'^1\. Дизайн и анализ экспериментов/(?:01|02|04)\.[^/]+/lecture\.ipynb$',
    r'^figures/l0[124]/manifest\.json$',
    r'^tests/(?:allowlist_registry|test_ENV01|test_VIS08a|test_AI_core_untouched)\.py$',
    # VIS-23/VIS-24 (после пакетов): шаг 2 l10-recursion-steps-2 (VIS-23) и χ² l02 JNAjYPDtFpqr (VIS-24) —
    # свои boundary-тесты; сюда — только пути их диффа, нужные для границ пакета
    r'^specs/VIS-23\.md$', r'^tests/test_VIS23\.py$', r'^reports/(coder|tester|reviewer)-VIS-23\.md$',
    r'^reports/cycles/VIS-23-.*\.json$', r'^1\. Дизайн и анализ экспериментов/10\.[^/]+/lecture\.ipynb$',
    r'^figures/l10/', r'^specs/VIS-24\.md$', r'^tests/test_VIS24\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-24\.md$', r'^reports/cycles/VIS-24-.*\.json$',
    r'^figures/l02/JNAjYPDtFpqr-(light|dark)\.svg$',
    # README-PR (0976e11..cb3676e, принятый слой вне VIS-26): README курса/занятий, site/build_site.py,
    # practice-kit/kit/export.py, тесты слоя — дифф от PKG_BASE после пакетов; пути вне списка по-прежнему красные.
    r'^README\.md$', r'^1\. Дизайн и анализ экспериментов/README\.md$',
    r'^practice-kit/kit/export\.py$', r'^site/build_site\.py$',
    r'^tests/(test_B02|test_B03|test_B07a|test_B08|test_B13_P5|test_B13_P6|test_B29|test_ENV34e|test_ENV34e_b|test_ENV56|test_ENV56b|test_ENV56c|test_ENV60|test_Q32|test_meta_structure)\.py$',
    # VIS-29 (2026-12-23): белый список VIS-29 (spec, test_VIS29, отчёт кодера); test_ENV33/test_ENV57c — синтетика VIS-204
    r'^specs/VIS-29\.md$', r'^tests/test_VIS29\.py$', r'^tests/test_ENV33\.py$', r'^tests/test_ENV57c\.py$',
    r'^reports/coder-VIS-29\.md$',
    # VIS-30 (2026-12-22): slides-only слой — текст чтения = оригинальные ноутбуки; пути белого списка VIS-30
    r'^specs/VIS-30\.md$',
    r'^env/build\.py$', r'^env/js/deck\.js$',
    r'^1\. Дизайн и анализ экспериментов/(01|02|03|04|05|06|07|16)\.[^/]+/lecture\.ipynb$',
    r'^figures/l(01|02|03|04|05|06|07|16)/manifest\.json$',
    r'^docs/decisions/(0034-lecture-environment|0047-visual-language|0048-slide-rules|0049-slides-only-layer)\.md$',
    r'^tests/(test_VIS30|test_VIS25|test_VIS26|test_VIS26_01|test_VIS26_16|test_VIS26_03|test_VIS26_04|test_VIS26_05|test_VIS26_06|test_AI_core_untouched|test_VIS09c|test_VIS09f|test_VIS20|test_VIS27|test_VIS11|test_VIS13|test_VIS16|test_VIS17|test_VIS18|test_VIS19|test_VIS22|test_VIS08a|test_ENV01|test_ENV06|test_ENV40|test_ENV67|allowlist_registry|_facts)\.py$',
    r'^tests/README\.md$', r'^figures/viz/preview\.html$', r'^reports/viz-figures\.json$',
    r'^tests/fixtures/viz-figures(-pilot)?-baseline\.json$', r'^tests/viz-figures-config\.json$',
    r'^reports/(coder|tester|reviewer)-VIS-30\.md$', r'^reports/cycles/VIS-30-round-\d+\.json$',
    r'^1\. Дизайн и анализ экспериментов/04\. [^/]+/lecture\.ipynb$',
    r'^1\. Дизайн и анализ экспериментов/05\. [^/]+/lecture\.ipynb$',
    r'^1\. Дизайн и анализ экспериментов/06\. [^/]+/lecture\.ipynb$',
    r'^figures/l04/', r'^figures/l05/manifest\.json$', r'^figures/l06/manifest\.json$',
    r'^specs/VIS-26-04\.md$', r'^specs/VIS-26-05\.md$', r'^specs/VIS-26-06\.md$',
    r'^docs/decisions/(0047-visual-language|0034-lecture-environment|0048-slide-rules)\.md$',
    r'^1\. Дизайн и анализ экспериментов/15\.[^/]+/lecture\.ipynb$',
    r'^figures/l15/manifest\.json$',
    r'^specs/VIS-26-15\.md$', r'^tests/test_VIS26_15\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-15\.md$', r'^reports/cycles/VIS-26-15-round-\d+\.json$',
    r'^tests/(test_VIS26(_01|_16|_03|_04|_05|_06)?|test_AI_core_untouched|test_VIS09b|test_VIS09c|test_VIS09d|test_VIS09e|'
    r'test_VIS09f|test_VIS11|test_VIS13|test_VIS16|test_VIS17|test_VIS18|test_VIS19|test_VIS20|test_VIS22|'
    r'test_VIS25|test_VIS27|test_VIS28|test_VIS08a|test_B04|test_Q11|test_VIS15|test_V15|test_ENV31|test_ENV09)\.py$',   # пакет 6: test_ENV09 (b1e20cc)
    # VIS-26, пакет 4, круг 2 (уточнение формана №3): tests/test_VIS07.py — ратифицированная узкая фактическая правка
    # after-набора (VIS-25/VIS-26); второе и последнее расширение §8
    r'^tests/test_VIS07\.py$',
    # VIS-26 пакет 4, круг 2: reports/viz-figures.json и figures/viz/preview.html пересобраны штатно (уточнение №2)
    r'^reports/viz-figures\.json$', r'^figures/viz/preview\.html$',
    r'^tests/README\.md$',
    r'^reports/(coder|tester|reviewer)-VIS-26-04\.md$',
    r'^reports/(coder|tester|reviewer)-VIS-26-05\.md$',
    r'^reports/(coder|tester|reviewer)-VIS-26-06\.md$',
    r'^reports/cycles/VIS-26-04-round-\d+\.json$',
    r'^reports/cycles/VIS-26-05-round-\d+\.json$',
    r'^reports/cycles/VIS-26-06-round-\d+\.json$',
    # форман (вне пакета): закрытие пакета 4/бэклог/PROGRESS — не наши правки
    # VIS-26, пакет 5: узкая правка белого списка форманом 8d42770 (test_V15 в блоке VIS-26; 478 сохранено)
    r'^tests/(allowlist_registry|test_ENV01)\.py$',
    r'^(IMPROVEMENT-BACKLOG\.md|docs/PROGRESS\.md)$',
    # VIS-21 (после VIS-26): чернила аннотаций l01/l08/l15/П3 — свой whitelist tests/test_VIS21.py
    r'^specs/VIS-21.*\.md$', r'^tests/test_VIS21.*\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-21.*\.md$', r'^reports/cycles/VIS-21.*\.json$',
    r'^1\. Дизайн и анализ экспериментов/(?:08|15)\.[^/]+/lecture\.ipynb$',
    r'^1\. Дизайн и анализ экспериментов/П3\.[^/]+/practice\.ipynb$',
    r'^figures/(?:l01/Gf7CoFW24qyR-1-(?:light|dark)\.png|l08/.+|l15/gen027-(?:light|dark)\.svg|p3/cell-038-(?:light|dark)\.svg|(?:l08|l15|p3)/manifest\.json)$',
    # VIS-26, пакет 9: лекция 09 (marked-колода) и каскад ре-бейзлайнов
    r'^1\. Дизайн и анализ экспериментов/09\.[^/]+/lecture\.ipynb$', r'^figures/l09/manifest\.json$',
    r'^specs/VIS-26-09\.md$', r'^tests/test_VIS26_09\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-09\.md$', r'^reports/cycles/VIS-26-09-round-\d+\.json$',
    r'^tests/(test_AI_core_untouched|test_VIS07|test_VIS08a|test_VIS09b|test_VIS09c|test_VIS09f|test_VIS11|test_VIS16|test_VIS17|test_VIS18|test_VIS19|test_VIS20|test_VIS21|test_VIS22|test_VIS23|test_VIS24|test_VIS25|test_VIS26|test_VIS26_07|test_VIS27|test_VIS28|test_VIS30)\.py$',
    r'^docs/decisions/(0034-lecture-environment|0047-visual-language|0048-slide-rules|0049-slides-only-layer)\.md$', r'^tests/README\.md$',
    r'^(IMPROVEMENT-BACKLOG\.md|docs/PROGRESS\.md)$',
    # VIS-26, пакеты 7 и 9 (последующие пакеты): их спеки/отчёты/циклы/ноутбуки/манифесты и каскад
    r'^specs/VIS-26-0[79]\.md$', r'^reports/(coder|tester|reviewer)-VIS-26-0[79]\.md$',
    r'^reports/cycles/VIS-26-0[79]-round-\d+\.json$', r'^tests/test_VIS26_0[79]\.py$',
    r'^1\. Дизайн и анализ экспериментов/0[79]\.[^/]+/lecture\.ipynb$', r'^figures/l0[79]/manifest\.json$',
    # VIS-26, пакет 10: лекция 10 (marked-колода) и каскад ре-бейзлайнов
    r'^specs/VIS-26-10\.md$', r'^tests/test_VIS26_10\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-10\.md$', r'^reports/cycles/VIS-26-10-round-\d+\.json$',
    r'^1\. Дизайн и анализ экспериментов/10\.[^/]+/lecture\.ipynb$', r'^figures/l10/manifest\.json$',
    r'^tests/(test_AI_core_untouched|test_VIS07|test_VIS08a|test_VIS09b|test_VIS09c|test_VIS09f|test_VIS11|test_VIS13|test_VIS16|test_VIS17|test_VIS18|test_VIS19|test_VIS20|test_VIS21|test_VIS22|test_VIS23|test_VIS24|test_VIS25|test_VIS26|test_VIS26_01|test_VIS26_03|test_VIS26_04|test_VIS26_05|test_VIS26_06|test_VIS26_07|test_VIS26_09|test_VIS26_10|test_VIS26_16|test_VIS27|test_VIS28|test_VIS29|test_VIS30|test_ENV06|test_ENV31|test_ENV33|test_ENV40|test_ENV57c|test_ENV67|_facts)\.py$',
    r'^docs/decisions/(0034-lecture-environment|0047-visual-language|0048-slide-rules|0049-slides-only-layer)\.md$', r'^tests/README\.md$',
    r'^(IMPROVEMENT-BACKLOG\.md|docs/PROGRESS\.md)$',

    # VIS-26, пакет 12: лекция 12 (marked-колода, ядро) и каскад ре-бейзлайнов
    r'^specs/VIS-26-12\.md$', r'^tests/test_VIS26_12\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-12\.md$', r'^reports/cycles/VIS-26-12-round-\d+\.json$',
    r'^1\. Дизайн и анализ экспериментов/12\.[^/]+/lecture\.ipynb$', r'^figures/l12/manifest\.json$',
    r'^tests/(test_AI_core_untouched|test_VIS07|test_VIS08a|test_VIS09b|test_VIS09c|test_VIS09f|test_VIS11|test_VIS13|test_VIS16|test_VIS17|test_VIS18|test_VIS19|test_VIS20|test_VIS21|test_VIS22|test_VIS23|test_VIS24|test_VIS25|test_VIS26|test_VIS26_01|test_VIS26_03|test_VIS26_04|test_VIS26_05|test_VIS26_06|test_VIS26_07|test_VIS26_09|test_VIS26_10|test_VIS26_12|test_VIS27|test_VIS28|test_VIS29|test_VIS30|test_ENV06|test_ENV40|test_ENV67|test_ENV31|test_ENV33|test_ENV57c|_facts)\.py$',
    r'^docs/decisions/(0034-lecture-environment|0047-visual-language|0048-slide-rules|0049-slides-only-layer)\.md$', r'^tests/README\.md$',
    # VIS-26, пакет 13: лекция 13 (marked-колода) и каскад ре-бейзлайнов
    r'^specs/VIS-26-13\.md$', r'^tests/test_VIS26_13\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-13\.md$', r'^reports/cycles/VIS-26-13-round-\d+\.json$',
    r'^1\. Дизайн и анализ экспериментов/13\.[^/]+/lecture\.ipynb$', r'^figures/l13/manifest\.json$',
    r'^specs/VIS-26-14\.md$', r'^tests/test_VIS26_14\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-14\.md$', r'^reports/cycles/VIS-26-14-round-\d+\.json$',
    r'^1\. Дизайн и анализ экспериментов/14\.[^/]+/lecture\.ipynb$', r'^figures/l14/manifest\.json$',
    r'^tests/(test_AI_core_untouched|test_VIS07|test_VIS08a|test_VIS09b|test_VIS09c|test_VIS09f|test_VIS11|test_VIS13|test_VIS16|test_VIS17|test_VIS18|test_VIS19|test_VIS20|test_VIS21|test_VIS22|test_VIS23|test_VIS24|test_VIS25|test_VIS26|test_VIS26_01|test_VIS26_03|test_VIS26_04|test_VIS26_05|test_VIS26_06|test_VIS26_07|test_VIS26_09|test_VIS26_10|test_VIS26_12|test_VIS26_13|test_VIS26_14|test_VIS27|test_VIS28|test_VIS29|test_VIS30|test_ENV06|test_ENV40|test_ENV67|test_ENV31|test_ENV33|test_ENV57c|_facts)\.py$',
    # VIS-26, пакет 08: лекция 08 (marked-колода) и каскад ре-бейзлайнов
    r'^specs/VIS-26-08\.md$', r'^tests/test_VIS26_08\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-08\.md$', r'^reports/cycles/VIS-26-08-round-\d+\.json$',
    r'^1\. Дизайн и анализ экспериментов/08\.[^/]+/lecture\.ipynb$', r'^figures/l08/manifest\.json$',
    r'^tests/(test_AI_core_untouched|test_VIS07|test_VIS08a|test_VIS09b|test_VIS09c|test_VIS09d|test_VIS09e|test_VIS09f|test_VIS11|test_VIS13|test_VIS16|test_VIS17|test_VIS18|test_VIS19|test_VIS20|test_VIS21|test_VIS22|test_VIS23|test_VIS24|test_VIS25|test_VIS27|test_VIS28|test_VIS29|test_VIS30|test_VIS26_01|test_VIS26_03|test_VIS26_04|test_VIS26_05|test_VIS26_06|test_VIS26_07|test_VIS26_09|test_VIS26_10|test_VIS26_12|test_VIS26_13|test_VIS26_14|test_VIS26_15|test_VIS136|test_ENV06|test_ENV31|test_ENV33|test_ENV40|test_ENV57c|test_ENV67|_facts)\.py$',
    r'^tests/README\.md$',
    r'^docs/decisions/(0034-lecture-environment|0047-visual-language|0048-slide-rules|0049-slides-only-layer)\.md$',
    # VIS-26, пакет 11: лекция 11 (marked-колода) и каскад ре-бейзлайнов
    r'^specs/VIS-26-11\.md$', r'^tests/test_VIS26_11\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-11\.md$', r'^reports/cycles/VIS-26-11-round-\d+\.json$',
    r'^1\. Дизайн и анализ экспериментов/11\.[^/]+/lecture\.ipynb$', r'^figures/l11/manifest\.json$',
    r'^tests/(test_AI_core_untouched|test_VIS07|test_VIS08a|test_VIS09b|test_VIS09c|test_VIS09d|test_VIS09e|test_VIS09f|test_VIS11|test_VIS13|test_VIS16|test_VIS17|test_VIS18|test_VIS19|test_VIS20|test_VIS21|test_VIS22|test_VIS23|test_VIS24|test_VIS25|test_VIS27|test_VIS28|test_VIS29|test_VIS30|test_VIS26_01|test_VIS26_03|test_VIS26_04|test_VIS26_05|test_VIS26_06|test_VIS26_07|test_VIS26_08|test_VIS26_09|test_VIS26_10|test_VIS26_11|test_VIS26_12|test_VIS26_13|test_VIS26_14|test_VIS26_15|test_VIS136|test_ENV06|test_ENV31|test_ENV33|test_ENV40|test_ENV57c|test_ENV67|_facts)\.py$',
    r'^tests/README\.md$',
    r'^docs/decisions/(0034-lecture-environment|0047-visual-language|0048-slide-rules|0049-slides-only-layer)\.md$',
    # VIS-26, пакет 17: лекция 17 (marked-колода) и каскад ре-бейзлайнов
    r'^1\. Дизайн и анализ экспериментов/17\.[^/]+/lecture\.ipynb$', r'^figures/l17/manifest\.json$',
    r'^specs/VIS-26-17\.md$', r'^tests/test_VIS26_17\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-17\.md$', r'^reports/cycles/VIS-26-17-round-\d+\.json$',
]


def _git(*args):
    r = subprocess.run(['git', *args], cwd=ROOT, capture_output=True)
    return r.stdout


def test_vis196_04_boundaries():
    """VIS-196.04: дифф от PKG_BASE ('92979cb') ⊆ разрешённых путей §8 + уточнение формана (ноутбук 04,
    figures/l04/** — manifest + переименования позиционных id фигур, specs/VIS-26-04.md, tests/ADR/README/отчёты);
    ноутбуки 01/02/03/16 и прочих 18 равны PKG_BASE; практики не тронуты; существующие 85 ячеек 04
    (cell_type/source/outputs/execution_count/id) байт-в-байт, metadata байт-в-байт кроме slideshow у 13 (все slide);
    22 новых md — ровно {cell_type, metadata{id, slideshow}, source} без top-level id; TOC 22, чтение 29,
    ENV-06 группы 04 — 1/2 ([80,81], состав g1 тот же); в figures/l04 — только переименования + manifest;
    course_viz/env/design/site/data не тронуты; test_B13h, research/**, voice-defense* не тронуты; assert'ы
    ре-бейзлайн-узлов не уменьшены; test_AI_core_untouched зелёный; мастер test_VIS26.py не ослаблен;
    c39/c41/c76/c78/c79 и фигурные ячейки без меток."""
    nb = _nb()
    base = _base_nb()
    cur = _base_cells(nb)
    assert len(cur) == 85 and len(base['cells']) == 85
    import test_AI_core_untouched as _ai_gif
    for i, (b, h) in enumerate(zip(base['cells'], cur)):
        for k in ('cell_type', 'source', 'outputs', 'execution_count', 'id'):
            if k == 'source' and hashlib.sha256(_src(h).encode('utf-8')).hexdigest() == _ai_gif._visgif01_cell_sha('04', _cell_id(b) or f'#{i}'):
                continue   # GIF-01: k4vNwSIhtva4 вернулась к исходной GIF-разметке (ENV-46); прочие ключи — база
            assert b.get(k) == h.get(k), (i, k)
        bm = dict(b.get('metadata') or {})
        hm = dict(h.get('metadata') or {})
        sw = hm.pop('slideshow', None)
        assert bm == hm, (i, 'metadata сверх slideshow')
        rid = _cell_id(b) or f'#{i}'
        assert _cell_id(b) == _cell_id(h), (i, 'id')
        want = OLD_MARKS.get(rid)
        if want is not None:
            assert sw == {'slide_type': want}, (i, rid, sw, want)
        else:
            assert sw is None, (i, 'лишняя метка', rid)
    new_cells = [c for c in nb['cells'] if _cell_id(c) in NEW_MD]
    assert len(new_cells) == 22
    for c in new_cells:
        cid = _cell_id(c)
        assert set(c) == {'cell_type', 'metadata', 'source'}, sorted(set(c))
        assert c['cell_type'] == 'markdown'
        assert set(c['metadata']) == {'id', 'slideshow'} and c['metadata']['slideshow'] == \
            {'slide_type': NEW_KINDS[cid], 'only': True}
        assert 'id' not in c
        assert not re.search(r'^\s{0,3}#{1,6}\s', _src(c), re.M)
    # чтение 29 и TOC 22; ENV-06 группы 04 — 1/2 ([80,81])
    build = _mod('env_build_vis26_04_196', ROOT / 'env' / 'build.py')
    data = build.build_lesson_data(copy.deepcopy(nb), type('L', (), {'id': 'x', 'slug': 'x'})())
    assert len(data['slides']) == BASE_READING
    m26 = _m26()
    assert len(m26._blocks(data)) == BASE_TOC and len(m26._required(data, 'l04')) == 17
    assert [s['title'] for s in data['deck']['slides']] == TITLES
    assert len(data['deck']['slides']) == 23
    assert len(data['cells']) == 107
    grp = data.get('groups') or []
    assert len(grp) == 1 and grp[0].get('id') == 'g1' and grp[0].get('cells') == [80, 81], grp
    by_i = {c['i']: c for c in data['cells']}
    assert by_i[80]['id'] == 'dpvfjc5Q5r4u' and by_i[81]['id'] == 'fkMuB3p9uGz-'
    # c39/c41/c76/c78/c79 и фигурные ячейки без меток
    for idx in (8, 18, 42, 48, 50, 60, 88, 97, 98, 100, 101):
        assert (nb['cells'][idx].get('metadata') or {}).get('slideshow') is None, idx
    # дифф от PKG_BASE
    FOREIGN = ('docs/design/course-presentation.docx', 'docs/design/course-presentation.md', 'docs/design/course-presentation.pdf')   # трек дизайна (закоммичен 1042db1), не VIS-26/VIS-30
    # voice-defense (интеграция 0dc4058/95c5ded/8300ed0, вне VIS-26/VIS-30): внутренние материалы, в читку/сайт не экспортируются
    VOICE_FOREIGN = ('docs/design/README.md', 'docs/design/voice-defense-service.md')
    def _voice_foreign(p):
        return p.startswith('docs/design/voice-defense/') or p.startswith('research/voice-agent/') or p in VOICE_FOREIGN
    changed = [x for x in _git('diff', '--name-only', PKG_BASE).decode('utf-8').splitlines() if x and x not in FOREIGN and not _voice_foreign(x)]
    outside = sorted(x for x in changed if not any(re.match(rx, x) for rx in ALLOWED_DIFF_RX))
    assert outside == [], f'дифф пакета 4 вне разрешённых путей §8: {outside}'
    nb04_rel = NB04.relative_to(ROOT).as_posix()
    nb05_rel = next(COURSE.glob('05*/lecture.ipynb')).relative_to(ROOT).as_posix()
    nb06_rel = next(COURSE.glob('06*/lecture.ipynb')).relative_to(ROOT).as_posix()
    changed_lec = [x for x in _git('diff', '--name-only', PKG_BASE, '--', '1. Дизайн и анализ экспериментов')
                   .decode('utf-8').splitlines() if x]
    all_lec = sorted(next(COURSE.glob(n + '.*/lecture.ipynb')).relative_to(ROOT).as_posix()
                     for n in ('02', '01', '16', '03', '04', '05', '06', '07', '09', '10', '11', '12', '13', '14', '08', '15', '17'))
    nbp3 = next(COURSE.glob('П3*/practice.ipynb')).relative_to(ROOT).as_posix()   # VIS-21
    # README-PR (0976e11): в папке курса изменён только README.md (таблицы «Лекции»/«Практики»); это не ноутбук —
    # список тронутых ноутбуков прежний, лишних файлов в папке нет (снимок README — cb3676e).
    README_PR_LEC = '1. Дизайн и анализ экспериментов/README.md'
    assert README_PR_LEC in changed_lec and (ROOT / README_PR_LEC).read_bytes() == _git_bytes('cb3676e', README_PR_LEC)
    changed_lec = [x for x in changed_lec if x != README_PR_LEC]
    assert changed_lec == sorted(all_lec + [nbp3]), f'тронуты другие занятия: {changed_lec}'
    assert [x for x in changed_lec if 'practice.ipynb' in x] == [nbp3]
    # voice-defense (интеграция, вне VIS-26/VIS-30): в research/** — только внутренние research/voice-agent/**
    assert [x for x in _git('diff', '--name-only', PKG_BASE, '--', 'research').decode('utf-8').splitlines()
            if x and not x.startswith('research/voice-agent/')] == []
    # docs/design: course-presentation.* (трек дизайна) + внутренние voice-defense (каталог, service.md, README.md)
    assert [x for x in _git('diff', '--name-only', PKG_BASE, '--', 'docs/design').decode('utf-8').splitlines()
            if x and not x.startswith('docs/design/course-presentation.')
            and not _voice_foreign(x)] == []
    assert _git('diff', '--name-only', PKG_BASE, '--', 'tests/test_B13h.py').decode('utf-8').strip() == ''
    # замороженные области (кроме переименований figures/l04 и manifest l04)
    frozen = [x for x in _git('diff', '--name-only', PKG_BASE, '--', 'course_viz', 'env', 'design', 'site', 'data',
                              'figures', 'specs/VIS-19.md', 'specs/VIS-20.md', 'specs/VIS-22.md', 'specs/VIS-25.md',
                              'specs/VIS-27.md', 'specs/VIS-28.md', 'specs/VIS-26.md', 'specs/VIS-26-16.md',
                              'specs/VIS-26-03.md', 'tests/test_B13h.py', 'research', 'docs/design')
              .decode('utf-8').splitlines() if x]
    frozen = [x for x in frozen if x not in FOREIGN and not _voice_foreign(x)]
    # figures/l04: только переименования позиционных id фигур + manifest, лишних изменений нет
    cur_man = json.loads((FIG / 'l04' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l04/manifest.json').decode('utf-8'))
    assert _manifest_04_problems(cur_man, base_man) == []
    old_files = _man_files(base_man)
    renamed = {x for x in old_files if _shift_name(x) != x}
    expected_changed = {'figures/l04/manifest.json'} | {f'figures/l04/{_shift_name(x)}' for x in renamed}
    actual_changed = {x for x in _git('diff', '--name-only', PKG_BASE, '--', 'figures/l04')
                      .decode('utf-8').splitlines() if x}
    assert actual_changed == expected_changed, sorted(actual_changed ^ expected_changed)[:20]
    assert len(expected_changed) == 1 + 3 * 2 + 3 * 21 * 2
    l04_changed = [x for x in frozen if x.startswith('figures/l04/')]
    assert 'figures/l04/manifest.json' in l04_changed
    assert all(x in expected_changed for x in l04_changed), \
        [x for x in l04_changed if x not in expected_changed][:10]
    frozen = [x for x in frozen if x not in expected_changed]
    # пакет 5: у l05 перевыгонка меняет только manifest.json (переименований нет)
    assert 'figures/l05/manifest.json' in frozen, frozen[:10]
    assert not [x for x in frozen if x.startswith('figures/l05/') and x != 'figures/l05/manifest.json']
    frozen = [x for x in frozen if x != 'figures/l05/manifest.json']
    # пакет 6: у l06 перевыгонка меняет только manifest.json (переименований нет)
    assert 'figures/l06/manifest.json' in frozen, frozen[:10]
    assert not [x for x in frozen if x.startswith('figures/l06/') and x != 'figures/l06/manifest.json']
    frozen = [x for x in frozen if x != 'figures/l06/manifest.json']
    # пакет 7: у l07 перевыгонка меняет только manifest.json (переименований нет)
    assert 'figures/l07/manifest.json' in frozen, frozen[:10]
    assert not [x for x in frozen if x.startswith('figures/l07/') and x != 'figures/l07/manifest.json']
    frozen = [x for x in frozen if x != 'figures/l07/manifest.json']
    # пакет 9: у l09 перевыгонка меняет только manifest.json (переименований нет)
    assert 'figures/l09/manifest.json' in frozen, frozen[:10]
    assert not [x for x in frozen if x.startswith('figures/l09/') and x != 'figures/l09/manifest.json']
    frozen = [x for x in frozen if x != 'figures/l09/manifest.json']
    # круг 2 (уточнение №2): preview.html пересобран штатно по новому манифесту l04 — разрешён факт со sha
    assert 'figures/viz/preview.html' in frozen
    assert hashlib.sha256((ROOT / 'figures/viz/preview.html').read_bytes()).hexdigest() == PREVIEW_SHA
    frozen = [x for x in frozen if x != 'figures/viz/preview.html']
    # README-PR (0976e11/cb3676e): site/build_site.py — ссылки/шаблон экспорта README-PR (принятый слой; снимок cb3676e);
    # исключаем ровно этот путь, прочие замороженные зоны — прежний строгий список.
    assert 'site/build_site.py' in frozen
    assert (ROOT / 'site' / 'build_site.py').read_bytes() == _git_bytes('cb3676e', 'site/build_site.py')
    frozen = [x for x in frozen if x != 'site/build_site.py']
    # VIS-30: механизм only + перевыгнанные манифесты (l04/l05/l06 — ожидаемые выше)
    # VIS-23/VIS-24: фигуры l10 (шаг 2 light+dark) и l02 JNAjYPDtFpqr (light+dark) изменены штатной перевыгонкой;
    # манифесты l10/l02 остаются в списке ниже, содержание фигур проверяют tests/test_VIS23.py / test_VIS24.py.
    assert 'figures/l10/manifest.json' in frozen and 'figures/l02/manifest.json' in frozen
    _v2324 = [x for x in frozen if (x.startswith('figures/l10/') and x != 'figures/l10/manifest.json')
               or x in ('figures/l02/JNAjYPDtFpqr-light.svg', 'figures/l02/JNAjYPDtFpqr-dark.svg')]
    assert sorted(x.split('/')[-1] for x in _v2324) == ['JNAjYPDtFpqr-dark.svg', 'JNAjYPDtFpqr-light.svg',
                                                          'l10-recursion-steps-2-dark.svg',
                                                          'l10-recursion-steps-2-light.svg'], _v2324
    frozen = [x for x in frozen if x not in _v2324]
    # VIS-21: перевыгонка 01/08/15/П3 — heavy PNG l01, 14 кадров gen105, SVG l15/p3 и их манифесты
    _v21 = sorted(
        ['figures/l01/Gf7CoFW24qyR-1-dark.png', 'figures/l01/Gf7CoFW24qyR-1-light.png',
         'figures/l15/gen027-dark.svg', 'figures/l15/gen027-light.svg',
         'figures/p3/cell-038-dark.svg', 'figures/p3/cell-038-light.svg'] +
        [f'figures/l08/interact/gen105__k__{x}-{side}.svg' for x in list(range(6)) + ['ref']
         for side in ('light', 'dark')])
    assert sorted(x for x in frozen if x in _v21) == _v21, [x for x in _v21 if x not in frozen]
    frozen = [x for x in frozen if x not in _v21]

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
    assert frozen == ['env/build.py', 'env/js/deck.js', 'figures/l01/manifest.json', 'figures/l02/manifest.json',
                      'figures/l03/manifest.json', 'figures/l08/manifest.json', 'figures/l10/manifest.json', 'figures/l11/manifest.json', 'figures/l12/manifest.json', 'figures/l13/manifest.json', 'figures/l14/manifest.json',
                      'figures/l15/manifest.json', 'figures/l16/manifest.json', 'figures/l17/manifest.json', 'figures/p3/manifest.json'], \
        f'замороженные пути тронуты: {frozen}'
    # assert'ы ре-бейзлайн-узлов не уменьшены
    for rel in REBASE_NODES_04:
        cur_txt = (ROOT / rel).read_text(encoding='utf-8', errors='replace') if (ROOT / rel).is_file() else ''
        base_txt = _git('show', f'{PKG_BASE}:{rel}').decode('utf-8', 'replace')
        if base_txt:
            assert len(re.findall(r'\bassert\b', cur_txt)) >= len(re.findall(r'\bassert\b', base_txt)), rel
    # слой и мастер не ослаблены
    ai = _mod('ai_vis26_04_196', TESTS / 'test_AI_core_untouched.py')
    assert ai._pinned_vis26_layer_errors(ai.resolve_base()) == []
    assert ai._pinned_vis22_layer_errors(ai.resolve_base()) == []
    assert ai._pinned_vis20_layer_errors(ai.resolve_base()) == []
    assert ai.VIS26_KEYS == ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'] and len(ai.PINNED_EDITS_VIS26['new']) == 303 \
        and len(ai.PINNED_EDITS_VIS26['marks']) == 191
    assert ai.core_files_errors(ai.resolve_base(), ROOT, keys=['04']) == []
    assert m26.VIS26_DONE.get('04') == 'VIS-26' and '04' not in m26.VIS26_DEBT
    assert sum(len(v) for v in m26.VIS26_DEBT.values()) == 0
    # мастер ловит мутант: пропал/переименован title нового слайда
    mut = copy.deepcopy(data)
    mut['deck']['slides'][18]['title'] = 'чужой титул'
    mut['deck']['slides'][18]['section'] = 'чужой блок'
    assert m26._covered_map(mut, 'l04')['Позиция курса по guardrail-метрикам'] is None, \
        'мастер не ловит пропажу покрытия 04'
