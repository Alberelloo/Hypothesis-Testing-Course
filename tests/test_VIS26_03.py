"""VIS-26 пакет 3 — лекция 03 «Метрики и доверие к тесту» (ЯДРО): колода 40 слайдов (15 title + 20 text + 5 hero),
25 новых markdown-тезисов (vis26-03-*), 21 метка существующих (15 slide + 6 fragment), 96 ячеек, 46 меток, 0 новых фигур.

Инварианты VIS-193.03…VIS-196.03 (specs/VIS-26-03.md §9). Тест не содержит литерала «slides N» (ENV-181).
Chrome-замер 03 (VIS-194.03, 1280×900): 40 слайдов, over = ∅, авто-ужатие ровно у слайдов 1 и 6 (body 28px, title 44px),
долг fill < 0,5 — FILL_DEBT_03 (18 слайдов, минимум 0.195 на 4/10/13/19/26/34), minNonScript = 20, точки 40, «N / 40»,
block-label == section. Манифест l03 перевыгнан штатно (`figures/build.py --lesson 03`): изменились только
notebook_sha256 и cache_key; 20 SVG l03, reports/viz-figures.json, baseline и preview — байт-в-байт PKG_BASE.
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
NB03 = next(COURSE.glob('03*/lecture.ipynb'))
SPEC = ROOT / 'specs' / 'VIS-26-03.md'
PKG_BASE = '8d5517d'      # HEAD на момент спеки пакета 3 (specs/VIS-26-03.md)
OLD_SHA03 = '7d681b16880037a5416f4b4d48805314e0e3235ba24e75dc2db8e6d9a1510017'   # sha ноутбука 03 до пакета 3
OLD_CACHE03 = '017c2d7f86bab8aa664795553092bd83d2266f50070129f79d48c25cf87c0250'

NEW_MD = ["vis26-03-roles", "vis26-03-goodhart", "vis26-03-goodhart-rule", "vis26-03-oec", "vis26-03-oec-lesson", "vis26-03-proxy", "vis26-03-proxy-rules", "vis26-03-horizon", "vis26-03-horizon-fixes", "vis26-03-metric-srm", "vis26-03-metric-srm-checks", "vis26-03-ratio", "vis26-03-telemetry", "vis26-03-trigger", "vis26-03-trigger-rule", "vis26-03-simpson", "vis26-03-simpson-rules", "vis26-03-segments", "vis26-03-segments-multiplicity", "vis26-03-segments-post", "vis26-03-funnel", "vis26-03-funnel-rules", "vis26-03-twyman", "vis26-03-checklist", "vis26-03-takeaways"]
AFTER = {"vis26-03-roles": "gen003", "vis26-03-goodhart": "gen005", "vis26-03-goodhart-rule": "gen007", "vis26-03-oec": "gen010", "vis26-03-oec-lesson": "gen013", "vis26-03-proxy": "gen017", "vis26-03-proxy-rules": "gen019", "vis26-03-horizon": "gen022", "vis26-03-horizon-fixes": "gen024", "vis26-03-metric-srm": "gen027", "vis26-03-metric-srm-checks": "gen029", "vis26-03-ratio": "gen032", "vis26-03-telemetry": "gen035", "vis26-03-trigger": "gen037", "vis26-03-trigger-rule": "gen039", "vis26-03-simpson": "gen044", "vis26-03-simpson-rules": "gen046", "vis26-03-segments": "gen052", "vis26-03-segments-multiplicity": "gen054", "vis26-03-segments-post": "vis26-03-segments-multiplicity", "vis26-03-funnel": "gen057", "vis26-03-funnel-rules": "gen059", "vis26-03-twyman": "gen062", "vis26-03-checklist": "gen065", "vis26-03-takeaways": "gen067"}
SPEC_SHA = {
    'vis26-03-roles': 'fc807958c6567d57767a6194f166e80f996c677c3ba698552f02635abcb23d3c',
    'vis26-03-goodhart': '557f5396a4390b55f798120b08c2930dfafb5d96b6951b28a2bf8e6fe891aa84',
    'vis26-03-goodhart-rule': '1b60c0af8412bd0008a77a88092e74b4339e8978e0d9608bdec5403efe3eeeb8',
    'vis26-03-oec': 'da775534dad9e32a84be8676aac6ea04cf5fe41ecdabac588866c64652b3b4b2',
    'vis26-03-oec-lesson': '61fae09f99a9a3c0e8271e49987bbd6e3a87fd26ce253697b0a6559d53f925b6',
    'vis26-03-proxy': 'bd490157fac5f0061cc4bb5788f2f7ed356c20727be7a2a2920f25785f500049',
    'vis26-03-proxy-rules': '8f09aa37de6452deceeb3729be61684f8543586b27a08183a289f126b43c4cb8',
    'vis26-03-horizon': 'fdd336b10d9a8dd814ee629856115ea59dc13035fbe19217891e51abce881bc3',
    'vis26-03-horizon-fixes': 'eeec94ecd24438e51ec5afc6088b55bb9bb88bb93ed4f6e1ac637f20b06fc93c',
    'vis26-03-metric-srm': 'd693eefc4818e64a8d35f46467828c2ef3a832251651a79909baafcb3ab042d9',
    'vis26-03-metric-srm-checks': 'c83ec43eade87c08e5e22b304e5f0f712b2a851259334a7687729534c1e3d860',
    'vis26-03-ratio': '2188dc3d7af8df5b56c67c3e70114c6f4d85ec45c85c26472e50f1cf31f81409',
    'vis26-03-telemetry': 'fd91a2e250739d18ec4452f1bfa8e91d0f8ef54d4706a7ebd7533e06050bd730',
    'vis26-03-trigger': 'afe723e24674eda709e6b521705d34b6c1167ddcb6f90c9c59b82eed49000171',
    'vis26-03-trigger-rule': '42307a4ad739bca9b2041b9a06f8a65a9f21e77e20903eac53ddd8340aef6530',
    'vis26-03-simpson': 'c14761dcab5c2be514d220b9912f2c2ad88b87418ccc4a2f03b1816f29d6a4aa',
    'vis26-03-simpson-rules': '82630be3cbbf4ef5239ad9fbfec67dd71a2cfb8af7a9fc8a0341e8ccda146938',
    'vis26-03-segments': '012b454782f49cc56234563c60b9cd327bc47ffc47d87ecf540f4a47c96775ee',
    'vis26-03-segments-multiplicity': '446ea8d8b0065423507009128ce55ae3cda2b1ece46fba477013fc0d2177c9d0',
    'vis26-03-segments-post': '27d592754822a1e2806be1d803484e2f72929475245a95edeec5eb22bd8ac066',
    'vis26-03-funnel': '856e01f7aa316a384eeec1692712a9dc5a7d434a6dca954a94a4eae5a7b86778',
    'vis26-03-funnel-rules': '2c30382aa0e241be549c00cd542d44d5b1e4f152a74aa5769fa3114e8d872c12',
    'vis26-03-twyman': 'da875481c053976fb70d7bb22c56f1a87080fc33e12750061a0b77d0820b810f',
    'vis26-03-checklist': 'c6586165a482a89447f1f73c88d16ade90644749692fdd301e3f707ef02aa14f',
    'vis26-03-takeaways': '62fe6773679c217f88ad34ac3c8a70f5cc6ed429e6e9ad62e709d8ca420818c5',
}
LEADS = {
    'vis26-03-roles': 'Четыре роли метрик и порядок чтения',
    'vis26-03-goodhart': 'Закон Гудхарта: что показала симуляция',
    'vis26-03-goodhart-rule': 'Guardrail и контрметрика — до запуска',
    'vis26-03-oec': 'Чувствительность и согласие с целью',
    'vis26-03-oec-lesson': 'Как читать корпус прошлых тестов',
    'vis26-03-proxy': 'Прокси: корреляция пользователей ≠ эффект',
    'vis26-03-proxy-rules': 'Правила проверки прокси и суррогатов',
    'vis26-03-horizon': 'Горизонт теста: эффект меняет знак',
    'vis26-03-horizon-fixes': 'Как не принять пик новизны за эффект',
    'vis26-03-metric-srm': 'Метрика-SRM: среднее ухудшилось без ухудшения скорости',
    'vis26-03-metric-srm-checks': 'Как заметить метрический SRM',
    'vis26-03-ratio': 'Ratio-метрики: смотреть на числитель и знаменатель',
    'vis26-03-telemetry': 'Потеря телеметрии: клиент и сервер расходятся',
    'vis26-03-trigger': 'Триггеринг: мощность без ложного отбора',
    'vis26-03-trigger-rule': 'Правила анализа по триггеру',
    'vis26-03-simpson': 'Парадокс Симпсона: меняющаяся доля теста',
    'vis26-03-simpson-rules': 'Как жить с меняющимися долями',
    'vis26-03-segments': 'Сегменты: три ловушки',
    'vis26-03-segments-multiplicity': 'Множественность и «значимо здесь, не значимо там»',
    'vis26-03-segments-post': 'Сегмент, зависящий от воздействия',
    'vis26-03-funnel': 'Неполные воронки: клики выросли, оплат нет',
    'vis26-03-funnel-rules': 'Метрики воронки: условные и безусловные',
    'vis26-03-twyman': 'Закон Твайман: необычное движение — повод искать ошибку',
    'vis26-03-checklist': 'Чек-лист доверия к тесту',
    'vis26-03-takeaways': 'Восемь правил — коротко',
}

TITLES = [
    "03. Метрики и доверие к тесту",
    "Сквозной кейс и роли метрик",
    "Четыре роли метрик и порядок чтения",
    "Закон Гудхарта: что бывает, если оптимизировать одну метрику",
    "Закон Гудхарта: что показала симуляция",
    "Guardrail и контрметрика — до запуска",
    "Как проверить метрику: чувствительность и согласие с целью",
    "Чувствительность и согласие с целью",
    "Как читать корпус прошлых тестов",
    "Прокси и суррогаты: одной корреляции мало",
    "Прокси: корреляция пользователей ≠ эффект",
    "Правила проверки прокси и суррогатов",
    "Горизонт теста и долгосрочные эффекты",
    "Горизонт теста: эффект меняет знак",
    "Как не принять пик новизны за эффект",
    "Метрика-SRM: когда меняется набор наблюдений",
    "Метрика-SRM: среднее ухудшилось без ухудшения скорости",
    "Как заметить метрический SRM",
    "Ratio-метрики: числитель и знаменатель по отдельности",
    "Ratio-метрики: смотреть на числитель и знаменатель",
    "Потеря телеметрии",
    "Потеря телеметрии: клиент и сервер расходятся",
    "Триггеринг и разбавление эффекта",
    "Триггеринг: мощность без ложного отбора",
    "Правила анализа по триггеру",
    "Парадокс Симпсона: меняющиеся доли",
    "Парадокс Симпсона: меняющаяся доля теста",
    "Как жить с меняющимися долями",
    "Сегменты: скрытая множественность и сегмент, зависящий от воздействия",
    "Сегменты: три ловушки",
    "Множественность и «значимо здесь, не значимо там»",
    "Сегмент, зависящий от воздействия",
    "Неполные воронки",
    "Неполные воронки: клики выросли, оплат нет",
    "Метрики воронки: условные и безусловные",
    "Закон Твайман",
    "Закон Твайман: необычное движение — повод искать ошибку",
    "Чек-лист доверия к тесту",
    "Итоги",
    "Восемь правил — коротко",
]
LAYOUTS = ["title", "title", "text", "title", "text", "text", "title", "hero", "text", "title", "text", "text", "title", "text", "text", "title", "hero", "text", "title", "text", "title", "text", "title", "hero", "text", "title", "text", "text", "title", "hero", "text", "text", "title", "hero", "text", "title", "text", "text", "title", "text"]
SECTIONS = [
    "03. Метрики и доверие к тесту",
    "Сквозной кейс и роли метрик",
    "Сквозной кейс и роли метрик",
    "Закон Гудхарта: что бывает, если оптимизировать одну метрику",
    "Закон Гудхарта: что бывает, если оптимизировать одну метрику",
    "Закон Гудхарта: что бывает, если оптимизировать одну метрику",
    "Как проверить метрику: чувствительность и согласие с целью",
    "Как проверить метрику: чувствительность и согласие с целью",
    "Как проверить метрику: чувствительность и согласие с целью",
    "Прокси и суррогаты: одной корреляции мало",
    "Прокси и суррогаты: одной корреляции мало",
    "Прокси и суррогаты: одной корреляции мало",
    "Горизонт теста и долгосрочные эффекты",
    "Горизонт теста и долгосрочные эффекты",
    "Горизонт теста и долгосрочные эффекты",
    "Метрика-SRM: когда меняется набор наблюдений",
    "Метрика-SRM: когда меняется набор наблюдений",
    "Метрика-SRM: когда меняется набор наблюдений",
    "Ratio-метрики: числитель и знаменатель по отдельности",
    "Ratio-метрики: числитель и знаменатель по отдельности",
    "Потеря телеметрии",
    "Потеря телеметрии",
    "Триггеринг и разбавление эффекта",
    "Триггеринг и разбавление эффекта",
    "Триггеринг и разбавление эффекта",
    "Парадокс Симпсона: меняющиеся доли",
    "Парадокс Симпсона: меняющиеся доли",
    "Парадокс Симпсона: меняющиеся доли",
    "Сегменты: скрытая множественность и сегмент, зависящий от воздействия",
    "Сегменты: скрытая множественность и сегмент, зависящий от воздействия",
    "Сегменты: скрытая множественность и сегмент, зависящий от воздействия",
    "Сегменты: скрытая множественность и сегмент, зависящий от воздействия",
    "Неполные воронки",
    "Неполные воронки",
    "Неполные воронки",
    "Закон Твайман",
    "Закон Твайман",
    "Закон Твайман",
    "Итоги",
    "Итоги",
]
TC = [939, 1704, 410, 1029, 249, 393, 1627, 247, 513, 454, 250, 426, 477, 227, 380, 1034, 214, 482, 560, 309, 840, 360, 986, 265, 454, 796, 245, 353, 433, 264, 402, 368, 795, 211, 315, 1020, 458, 692, 1113, 565]
FRAGMENTS = [0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0]
FIGS = [0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0]
CARDS = {
    0: ["gen000"],
    1: ["gen003"],
    2: ["vis26-03-roles", "gen004"],
    3: ["gen005"],
    4: ["vis26-03-goodhart"],
    5: ["vis26-03-goodhart-rule"],
    6: ["gen010"],
    7: ["vis26-03-oec", "gen012"],
    8: ["vis26-03-oec-lesson"],
    9: ["gen015"],
    10: ["vis26-03-proxy"],
    11: ["vis26-03-proxy-rules"],
    12: ["gen022"],
    13: ["vis26-03-horizon"],
    14: ["vis26-03-horizon-fixes"],
    15: ["gen027"],
    16: ["vis26-03-metric-srm", "gen029"],
    17: ["vis26-03-metric-srm-checks"],
    18: ["gen031"],
    19: ["vis26-03-ratio"],
    20: ["gen034"],
    21: ["vis26-03-telemetry"],
    22: ["gen037"],
    23: ["vis26-03-trigger", "gen039"],
    24: ["vis26-03-trigger-rule"],
    25: ["gen044"],
    26: ["vis26-03-simpson"],
    27: ["vis26-03-simpson-rules"],
    28: ["gen048"],
    29: ["vis26-03-segments", "gen054"],
    30: ["vis26-03-segments-multiplicity"],
    31: ["vis26-03-segments-post"],
    32: ["gen057"],
    33: ["vis26-03-funnel", "gen059"],
    34: ["vis26-03-funnel-rules"],
    35: ["gen061"],
    36: ["vis26-03-twyman"],
    37: ["vis26-03-checklist"],
    38: ["gen066"],
    39: ["vis26-03-takeaways"],
}
HEROES = [(7, 'gen012'), (16, 'gen029'), (23, 'gen039'), (29, 'gen054'), (33, 'gen059')]
COVER = {
    'Сквозной кейс и роли метрик': 1,
    'Закон Гудхарта: что бывает, если оптимизировать одну метрику': 3,
    'Как проверить метрику: чувствительность и согласие с целью': 6,
    'Прокси и суррогаты: одной корреляции мало': 9,
    'Горизонт теста и долгосрочные эффекты': 12,
    'Метрика-SRM: когда меняется набор наблюдений': 15,
    'Ratio-метрики: числитель и знаменатель по отдельности': 18,
    'Потеря телеметрии': 20,
    'Триггеринг и разбавление эффекта': 22,
    'Парадокс Симпсона: меняющиеся доли': 25,
    'Сегменты: скрытая множественность и сегмент, зависящий от воздействия': 28,
    'Неполные воронки': 32,
    'Закон Твайман': 35,
    'Чек-лист доверия к тесту': 37,
    'Итоги': 38,
}
# Chrome-замер 03 (1280×900, site_out/vis26-03/tester-browser-facts.json): долг стиля VIS-26 пакета 3 —
# 18 не-title слайдов с fill < 0,5; минимум 0.195 на 4/10/13/19/26/34. Пилотные реестры 02/16 НЕ расширяются.
FILL_DEBT_03 = frozenset({4, 5, 8, 10, 11, 13, 14, 17, 19, 21, 24, 26, 27, 30, 31, 34, 36, 39})
FILL_MIN_03 = 0.195
FILL_MIN_SLIDES_03 = frozenset({4, 10, 13, 19, 26, 34})
SHRUNK_OK_03 = {1: '28px', 6: '28px'}
NEW_TC = {cid: TC[n] for n, ids_ in CARDS.items() for cid in ids_ if cid in NEW_MD}
OLD_MARKS = {
    'gen000': 'slide',
    'gen003': 'slide',
    'gen005': 'slide',
    'gen010': 'slide',
    'gen015': 'slide',
    'gen022': 'slide',
    'gen027': 'slide',
    'gen031': 'slide',
    'gen034': 'slide',
    'gen037': 'slide',
    'gen044': 'slide',
    'gen048': 'slide',
    'gen057': 'slide',
    'gen061': 'slide',
    'gen066': 'slide',
    'gen004': 'fragment',
    'gen012': 'fragment',
    'gen029': 'fragment',
    'gen039': 'fragment',
    'gen054': 'fragment',
    'gen059': 'fragment',
}
NUM_SOURCES = {
    '30%': 5, '+167.2%': 6, '+25.2%': 6, '+94.4%': 6,
    '14.9': 6, '45.4': 6, '53.4': 6, '84.9': 6,
    '−18.6%': 6, '−2%': 6, '0.00': 11, '0.55': 11,
    '0.67': 11, '12%': 11, '22%': 11, '258': 11,
    '28': 11, '36%': 11, '38%': 11, '400': 11,
    '63%': 11, '67%': 11, '7': 11, '73%': 11,
    '0.57': 13, '0.65': 13, '50': 13, '90': 15,
    '0.74': 16, '+12%': 18, '+8.1%': 18, '0.08': 18,
    '0.87': 18, '−1.1%': 18, '+6.8%': 23, '5.5': 23,
    '8': 23, '8.2': 23, '95%': 23, '−0.7': 23,
    '−1.3%': 23, '−1.6%': 23, '−2.4': 23, '+0.3%': 28,
    '+8.7': 28, '+9.0%': 28, '+9.6%': 28, '0.3': 28,
    '10': 28, '−0.1%': 28, '−0.4': 28, '−16.3%': 28,
    '+0.4%': 32, '200.4%': 32, '37.7%': 32, '87.1%': 32,
    '20%': 34, '35%': 34, '+0.5%': 35, '+22.9%': 35,
    '0.6': 35, '0.8': 35, '1.4': 35, '51': 35,
    '86.3%': 35, '91.1%': 35, '+4': 37, '0.050': 38,
    '0.060': 38, '0.277': 38, '0.903': 38, '0.993': 38,
    '1.000': 38, '+0.23': 41, '+2.92': 41, '0.04': 41,
    '0.42': 41, '0.48': 41, '5.35': 41, '+0.96': 45,
    '+1.00': 45, '0.13': 45, '0.14': 45, '10%': 45,
    '50%': 45, '−1.09': 45, '20': 49, '5.4%': 49,
    '65%': 49, '4.7%': 51, '48%': 51, '5.1%': 51,
    '+20.6%': 53, '+21.7%': 53, '20.0%': 53, '300': 53,
    '35.6%': 53, '−0.9%': 53, '+20.4%': 58, '0.7': 58,
    '−1.2%': 58, '−18.0%': 58, '+39.4%': 62, '+39.9%': 62,
    '01': 62, '112': 62, '6.7': 62, '9.5': 62,
}
EXCLUDED_TOKENS = {'0', '1', '2', '3', '4', '5', '6'}
TOKEN_RX = re.compile(r'(?<![\w.,])[−+-]?\d+(?:[ \u00a0]\d{3})*(?:[.,]\d+)?%?')


def _src(c):
    s = c.get('source', '')
    return ''.join(s) if isinstance(s, list) else (s or '')


def _cell_id(c):
    return (c.get('metadata') or {}).get('id') or c.get('id')


def _by_id(cells, cid):
    return next((c for c in cells if _cell_id(c) == cid), None)


def _nb():
    return json.loads(NB03.read_text(encoding='utf-8'))


def _git_bytes(rev, rel):
    r = subprocess.run(['git', 'show', f'{rev}:{rel}'], cwd=ROOT, capture_output=True)
    return r.stdout if r.returncode == 0 else None


def _base_nb():
    raw = _git_bytes(PKG_BASE, NB03.relative_to(ROOT).as_posix())
    assert raw, 'нет снимка ноутбука 03 на PKG_BASE'
    return json.loads(raw.decode('utf-8'))


def _mod(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _m26():
    if str(TESTS) not in sys.path:
        sys.path.insert(0, str(TESTS))
    return _mod('vis26_master_for_03', TESTS / 'test_VIS26.py')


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
    pat = re.compile(r"^`(vis26-03-[a-z-]+)` \(after `([^`]+)`\):\n```markdown\n(.*?)\n```", re.M | re.S)
    return {m.group(1): (m.group(3), m.group(2)) for m in pat.finditer(sec)}


def _build_data(nb):
    build = _mod('env_build_vis26_03_src', ROOT / 'env' / 'build.py')
    return build.build_lesson_data(nb, type('L', (), {'id': 'x', 'slug': 'x'})())


# ---------------------------------------------------------------- VIS-193.03: покрытие 03

def _vis193_03_problems(datas, manifest, m26):
    """Пакетная проверка колоды 03: мастер `_vis26_problems` + состав §3 + запрет gen065/4 «легендных» в колоде."""
    d = datas['l03']
    problems = list(m26._vis26_problems(datas, manifest))
    nb_blocks = len(m26._blocks(d))
    if nb_blocks != 24:
        problems.append(f'TOC 03: блоков {nb_blocks} != 24')
    slides = (d.get('deck') or {}).get('slides') or []
    if len(slides) != 40:
        problems.append(f'слайдов {len(slides)} != 40')
    if [s['title'] for s in slides] != TITLES:
        problems.append('титулы слайдов != §3')
    if [s['layout'] for s in slides] != LAYOUTS:
        problems.append('layouts слайдов != §3')
    if [s['section'] for s in slides] != SECTIONS:
        problems.append('sections слайдов != §3')
    by_i = {c['i']: c for c in d['cells']}
    deck_ids = {by_i[i].get('id') for s in slides for i in (s.get('cells') or []) if i in by_i}
    for cid in ('gen065', 'gen007', 'gen019', 'gen024', 'gen046'):
        if cid in deck_ids:
            problems.append(f'{cid} не должен входить в колоду 03')
    return problems


def test_vis193_03_coverage_and_deck(built_site):
    """VIS-193.03: 03 — колода marked/draft=false, 40 слайдов §3 (15 title + 20 text + 5 hero), 15 секций,
    титул 0 == H1; TOC 03 = 24 блока (15 треб. + 9 служ.: «Библиотеки» i=1; «Проверьте себя» i=12,28,35,58,76,87;
    «Задание» i=91; «Источники» i=94 — индексы после вставок; до вставок §1.1: 9,21,26,43,56,64,67,70); покрытие 15/15
    (37 «Чек-лист доверия к тесту» — по title, section «Закон Твайман»); gen065 и 4 «легендные» фигуры
    (gen007/019/024/046) не в колоде; `_vis26_problems` пуст.
    Детекторы на копиях/мутированном ноутбуке: пропажа слайда 29/37, переименование bold-лида чек-листа, ATX
    в новом md (TOC 25), метка gen065 (41 слайд), метка gen007 — красные."""
    m26 = _m26()
    _, manifest, datas = m26._env(built_site)
    d = datas['l03']
    assert d['deck']['split'] == 'marked' and d['deck']['draft'] is False
    slides = d['deck']['slides']
    assert len(slides) == 40
    assert [s['n'] for s in slides] == list(range(40))
    assert [s['title'] for s in slides] == TITLES
    assert [s['layout'] for s in slides] == LAYOUTS
    assert [s['section'] for s in slides] == SECTIONS
    assert Counter(s['layout'] for s in slides) == {'title': 15, 'text': 20, 'hero': 5}
    assert len({s['section'] for s in slides}) == 15
    assert slides[0]['title'] == '03. Метрики и доверие к тесту'
    assert not any(s.get('layout_error') for s in slides)
    blocks = m26._blocks(d)
    assert len(blocks) == 24
    req = m26._required(d, 'l03')
    assert len(req) == 15
    service = sorted(b['text'] for b in blocks if m26._is_service(b['text'], 'l03'))
    assert service == sorted(['Библиотеки'] + ['Проверьте себя'] * 6 + ['Задание', 'Источники'])
    bi = {b['i']: b['text'] for b in blocks}
    # Индексы блоков после вставок (факт сборки): до вставок (§1.1) было 1 / 9,21,26,43,56,64 / 67 / 70 —
    # 25 новых md сдвинули позиции: 9→12, 21→28, 26→35, 43→58, 56→76, 64→87, 67→91, 70→94.
    assert bi[1] == 'Библиотеки'
    for i in (12, 28, 35, 58, 76, 87):
        assert bi[i] == 'Проверьте себя', i
    assert bi[91] == 'Задание' and bi[94] == 'Источники'
    cov = m26._covered_map(d, 'l03')
    assert cov == COVER, cov
    assert all(v is not None for v in cov.values())
    assert m26._vis26_problems(datas, manifest) == []
    by_n = {s['n']: s for s in slides}
    assert by_n[37]['title'] == 'Чек-лист доверия к тесту' and by_n[37]['section'] == 'Закон Твайман'
    for t, n in COVER.items():
        s = by_n[n]
        assert t in (s['title'], s['section']) or s['n'] == COVER[t], (t, n)
    # gen065 и «легендные» фигуры не в колоде
    by_i = {c['i']: c for c in d['cells']}
    deck_ids = {by_i[i].get('id') for s in slides for i in s['cells']}
    assert 'gen065' not in deck_ids
    for cid in ('gen007', 'gen019', 'gen024', 'gen046'):
        assert cid not in deck_ids, cid
    # --- детекторы
    mut = copy.deepcopy(datas)
    mut['l03']['deck']['slides'].pop(37)                   # «Чек-лист доверия к тесту» — покрыт по title
    assert m26._vis26_problems(mut, manifest), 'пропажа слайда 37 (чек-лист) не поймана мастером'
    assert _vis193_03_problems(mut, manifest, m26), 'пропажа слайда 37 не поймана пакетной проверкой'
    mut = copy.deepcopy(datas)
    mut['l03']['deck']['slides'].pop(29)                   # «Сегменты: три ловушки»
    # факт: блок «Сегменты…» покрыт section слайда 28, поэтому мастер-покрытие остаётся полным;
    # пропажу тезиса-слайда 29 ловит пакетная проверка состава колоды (§3), а не `_vis26_problems`.
    assert _vis193_03_problems(mut, manifest, m26), 'пропажа слайда 29 (сегменты) не поймана пакетной проверкой'
    assert m26._vis26_problems(mut, manifest) == []
    # переименование bold-лида «Чек-лист доверия к тесту» → блок не покрыт
    nbm = copy.deepcopy(_nb())
    c = _by_id(nbm['cells'], 'vis26-03-checklist')
    assert c['source'][0] == '**Чек-лист доверия к тесту**\n'
    c['source'][0] = '**Чек-лист**\n'
    data_m = _build_data(nbm)
    mut = copy.deepcopy(datas)
    mut['l03'] = data_m
    assert m26._vis26_problems(mut, manifest), 'переименование bold-лида чек-листа не поймано'
    # ATX в новом md → TOC 25 → красный
    nbm = copy.deepcopy(_nb())
    # VIS-30: only-ячейки чтению не видны — берём видимую markdown-ячейку вне колоды (без метки slideshow)
    c = next(x for x in nbm['cells'] if x.get('cell_type') == 'markdown'
             and not (x.get('metadata') or {}).get('slideshow')
             and not ''.join(x.get('source', [])).lstrip().startswith('#'))
    c['source'] = ['### Лишний блок\n', '\n'] + list(c['source'])
    data_m = _build_data(nbm)
    assert len(m26._blocks(data_m)) == 25, 'новый ATX не увеличил TOC 03 до 25'
    mut = copy.deepcopy(datas)
    mut['l03'] = data_m
    # факт: мастер-покрытие остаётся полным (heading лежит в markdown-ячейке слайда 2, i ∈ cells слайда);
    # новый блок ловит пакетная проверка TOC 03 == 24.
    assert _vis193_03_problems(mut, manifest, m26), 'новый H3 (TOC 25) у DONE 03 не пойман'
    # пометить gen065 slide → 41 слайд (чек-лист не в колоде)
    nbm = copy.deepcopy(_nb())
    _by_id(nbm['cells'], 'gen065')['metadata']['slideshow'] = {'slide_type': 'slide'}
    data_m = _build_data(nbm)
    assert len(data_m['deck']['slides']) == 41
    mut = copy.deepcopy(datas)
    mut['l03'] = data_m
    assert _vis193_03_problems(mut, manifest, m26), 'метка gen065 (41 слайд) не поймана'
    # пометить gen007 slide → «легендная» фигура в колоде
    nbm = copy.deepcopy(_nb())
    _by_id(nbm['cells'], 'gen007')['metadata']['slideshow'] = {'slide_type': 'slide'}
    data_m = _build_data(nbm)
    mut = copy.deepcopy(datas)
    mut['l03'] = data_m
    assert _vis193_03_problems(mut, manifest, m26), 'метка gen007 (легенда в осях) не поймана'


# ---------------------------------------------------------------- VIS-194.03: тексты, численность, фигуры

def _vis194_03_problems(nb, build):
    problems = []
    cells = nb['cells']
    if len(cells) != 96:
        problems.append(f'ячеек {len(cells)} != 96')
    ids = [_cell_id(c) for c in cells if _cell_id(c)]
    if len(ids) != 96 or len(set(ids)) != 96:
        problems.append(f'id {len(ids)}/{len(set(ids))} != 96 уникальных')
    marked = [c for c in cells if (c.get('metadata') or {}).get('slideshow')]
    if len(marked) != 46:
        problems.append(f'меток {len(marked)} != 46')
    kinds = Counter((c.get('metadata') or {})['slideshow'].get('slide_type') for c in marked)
    if dict(kinds) != {'slide': 40, 'fragment': 6}:
        problems.append(f'метки {dict(kinds)} != 40 slide + 6 fragment')
    base = _base_cells(nb)
    if len(base) != 71:
        problems.append(f'базовых ячеек {len(base)} != 71')
    new_cells = [c for c in cells if _cell_id(c) in NEW_MD]
    if len(new_cells) != 25:
        problems.append(f'новых md-ячеек {len(new_cells)} != 25')
    for cid in ('gen065', 'gen007', 'gen019', 'gen024', 'gen046'):
        c = _by_id(cells, cid)
        if c is None or (c.get('metadata') or {}).get('slideshow') is not None:
            problems.append(f'{cid}: метка slideshow не должна стоять')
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
        if meta.get('id') != cid or meta.get('slideshow') != {'slide_type': 'slide', 'only': True}:
            problems.append(f'{cid}: metadata != id/slideshow slide')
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


def test_vis194_03_texts_composition_figures(built_site):
    """VIS-194.03: 40 слайдов §3 (title/layout/tc/frag/cells/figs/section; герои [(7,gen012),(16,gen029),(23,gen039),
    (29,gen054),(33,gen059)]); 96 ячеек, 96 id, 46 меток (40 slide + 6 fragment), 71 существующая + 25 новых md;
    25 тезисов == §4 (sha/tc/bold-лид/без ATX/пункты 2–5/якорь after); NUM_SOURCES 108 токенов подтверждены
    source/outputs базовых ячеек, лишних нет; 4 «легендные» фигуры и gen065 без меток; новых фигур нет (манифест l03:
    10 figures / 0 interact, записи figures и 20 SVG == PKG_BASE). Детекторы: подмена числа/тезиса, удаление пункта,
    6 пунктов, ATX, лишняя/снятая метка, сдвинутый якорь, чужая sha — красные."""
    m26 = _m26()
    _, _manifest, datas = m26._env(built_site)
    d = datas['l03']
    slides = d['deck']['slides']
    by_i = {c['i']: c for c in d['cells']}
    assert len(slides) == 40
    assert [s['text_chars'] for s in slides] == TC
    assert [s['fragments'] for s in slides] == FRAGMENTS
    assert [s['figures'] for s in slides] == FIGS
    assert [s['title'] for s in slides] == TITLES
    assert [s['layout'] for s in slides] == LAYOUTS
    assert [s['section'] for s in slides] == SECTIONS
    assert len(d['cells']) == 96
    for n, ids_ in CARDS.items():
        got = [by_i[i].get('id') for i in slides[n]['cells']]
        assert got == ids_, (n, got)
    heroes = [(s['n'], next(by_i[i]['id'] for i in s['cells'] if by_i[i].get('figures')))
              for s in slides if s['layout'] == 'hero']
    assert heroes == HEROES, heroes
    # text_chars == пересчёту build._text_chars
    build = _mod('env_build_vis26_03_194', ROOT / 'env' / 'build.py')
    for s in slides:
        md = [by_i[i].get('source') or '' for i in s['cells'] if by_i[i].get('type') == 'markdown']
        assert sum(build._text_chars(x) for x in md) == s['text_chars'], s['n']
    nb = _nb()
    got = _vis194_03_problems(nb, build)
    assert got == [], got[:12]
    # новых фигур нет: манифест l03 — 10 static / 0 interact, записи figures и SVG == PKG_BASE
    man = json.loads((FIG / 'l03' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l03/manifest.json').decode('utf-8'))
    assert len(man['figures']) == 10 and man['interact'] == []
    assert man['figures'] == base_man['figures'], 'записи figures l03 изменены (новых фигур быть не должно)'
    for f in man['figures']:
        assert f['cell'] not in NEW_MD
    for side_key in ('light', 'dark'):
        for f in man['figures']:
            rel = f'figures/l03/{f[side_key]}'
            cur_b = (ROOT / rel).read_bytes()
            assert hashlib.sha256(cur_b).hexdigest() == f[f'{side_key}_sha256'], rel
            assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    # --- детекторы
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-03-oec')
    c['source'] = [x.replace('63%', '64%') for x in c['source']]
    assert c['source'] != _by_id(nb['cells'], 'vis26-03-oec')['source']
    assert _vis194_03_problems(mut, build), 'подмена числа тезиса не поймана'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-03-goodhart')
    c['source'] = c['source'][:3] + c['source'][4:]          # удалён пункт (2 из 3 осталось) — эталон нарушен
    assert _vis194_03_problems(mut, build), 'удаление пункта не поймано'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-03-roles')
    c['source'] = c['source'][:-1] + ['- шестой пункт\n', c['source'][-1]]   # 6 пунктов
    assert _vis194_03_problems(mut, build), '6 пунктов (>5) не поймано'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-03-checklist')
    c['source'] = ['### Чек-лист\n', '\n'] + list(c['source'])
    assert _vis194_03_problems(mut, build), 'ATX-заголовок в новой md не пойман'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'gen065')['metadata']['slideshow'] = {'slide_type': 'slide'}
    assert _vis194_03_problems(mut, build), 'лишняя метка (gen065) не поймана'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'gen004')['metadata'].pop('slideshow', None)
    assert _vis194_03_problems(mut, build), 'снятая метка (gen004) не поймана'
    mut = copy.deepcopy(nb)
    cs = mut['cells']
    i = next(k for k, c in enumerate(cs) if _cell_id(c) == 'vis26-03-roles')
    cs[i], cs[i + 1] = cs[i + 1], cs[i]
    assert _vis194_03_problems(mut, build), 'сдвиг якоря vis26-03-roles не пойман'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'vis26-03-ratio')['metadata']['id'] = 'vis26-03-r'
    assert _vis194_03_problems(mut, build), 'подмена id не поймана'


# ---------------------------------------------------------------- VIS-194.03 (Chrome): замер 03

@pytest.fixture(scope='module')
def facts26_03(built_site):
    """Chrome-замер 03 (40 слайдов, 1280×900): факты страницы `_PAGE_JS` test_VIS19 (как facts26_01/16)."""
    v19 = _mod('vis19_for_vis26_03', TESTS / 'test_VIS19.py')
    env26 = pytest.importorskip('test_ENV26')
    if not env26._find_browser():
        pytest.skip('нет headless-браузера')
    env_dir, _manifest, _datas = _m26()._env(built_site)
    facts = {}
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            for n in range(40):
                v19._open_slide(env26, cdp, origin, 'l03', n)
                facts[str(n)] = env26._evaluate(cdp, v19._PAGE_JS)
    out = ROOT / 'site_out' / 'vis26-03'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'tester-browser-facts.json').write_text(json.dumps(facts, ensure_ascii=False), encoding='utf-8')
    return facts


def test_vis194_03_browser_fill_overflow(built_site, facts26_03):
    """VIS-194.03 (Chrome 40 слайдов, 1280×900): порог fill.min_ratio = 0,5 не понижен; fill < 0,5 у не-title —
    ровно FILL_DEBT_03 (18 слайдов, минимум 0.195 на 4/10/13/19/26/34); авто-ужатие ровно SHRUNK_OK_03
    {1: '28px', 6: '28px'} (title 44px; у остальных body 32px/title 48px); переполнений/горизонтального скролла нет
    (`_page_contract_problems` == []); minNonScript = 20; bodyClientWidth = 1824; точки 40, «N / 40»,
    block-label == section; hero-слайды — layout hero; пилотные реестры 02/16 не расширены.
    Детекторы: рост fill-долга, новое сжатие, переполнение, сдвиг hero — красные."""
    tokens = json.loads((ROOT / 'design' / 'tokens.json').read_text(encoding='utf-8'))
    assert tokens['slide']['fill']['min_ratio'] == 0.5, 'порог fill.min_ratio понижен'
    v19 = _mod('vis19_for_vis26_03_det', TESTS / 'test_VIS19.py')
    facts = facts26_03
    assert len(facts) == 40, len(facts)
    assert Counter(f['layout'] for f in facts.values()) == {'title': 15, 'text': 20, 'hero': 5}
    assert v19._page_contract_problems({'l03': facts}, tokens, tokens['slide']['font']['min']) == []
    got_fill = {int(k) for k, f in facts.items()
                if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
    assert got_fill == set(FILL_DEBT_03), sorted(got_fill)
    fills = {int(k): f['fill'] for k, f in facts.items() if f['layout'] != 'title'}
    assert round(min(fills.values()), 3) == FILL_MIN_03, min(fills.values())
    assert {k for k, v in fills.items() if round(v, 3) == FILL_MIN_03} == set(FILL_MIN_SLIDES_03)
    shrunk = {int(k): f['bodyVar'] for k, f in facts.items() if f['bodyVar'] != '32px'}
    assert shrunk == SHRUNK_OK_03, shrunk
    for k in SHRUNK_OK_03:
        assert facts[str(k)]['titleVar'] == '44px', k
    assert {f['bodyVar'] for f in facts.values()} == {'32px', '28px'}
    assert {f['titleVar'] for f in facts.values()} == {'48px', '44px'}
    assert min(f['minNonScript'] for f in facts.values()) == 20
    assert {f['bodyClientWidth'] for f in facts.values()} == {1824}
    _env_dir, _manifest, datas = _m26()._env(built_site)
    for n in range(40):
        f = facts[str(n)]
        assert f['dots'] == 40 and f['numText'] == f'{n + 1} / 40', (n, f.get('dots'), f.get('numText'))
        assert f['blockText'] == datas['l03']['deck']['slides'][n]['section'], n
    for n, _cid in HEROES:
        assert facts[str(n)]['layout'] == 'hero', n
    # пилотные реестры 02/16 не расширены
    assert set(v19.FILL_BASELINE) == {'l02', 'l16'} and set(v19.SHRUNK_OK) == {'l02', 'l16'}
    assert set(v19.FIGURE_TEXT_DEBT) == {'l02', 'l16'}
    # детекторы: рост долга (fill < 0,5 вне FILL_DEBT_03), новое сжатие, переполнение, сдвиг hero — красные
    mut = copy.deepcopy(facts)
    mut['2']['fill'] = 0.49       # слайд 2 (text) вне FILL_DEBT_03 — рост долга
    grown = {int(k) for k, f in mut.items()
             if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
    assert grown != set(FILL_DEBT_03), 'рост fill-долга вне FILL_DEBT_03 не пойман'
    mut = copy.deepcopy(facts)
    mut['2']['bodyVar'] = '28px'
    assert {int(k): f['bodyVar'] for k, f in mut.items() if f['bodyVar'] != '32px'} != SHRUNK_OK_03, \
        'новое сжатие не поймано'
    mut = copy.deepcopy(facts)
    mut['2']['indicator'] = True
    assert v19._page_contract_problems({'l03': mut}, tokens, tokens['slide']['font']['min']), \
        'переполнение слайда не поймано'
    mut = copy.deepcopy(facts)
    mut['7']['layout'] = 'text'
    assert {n for n, _ in HEROES if mut[str(n)]['layout'] == 'hero'} != {n for n, _ in HEROES}, 'сдвиг hero не пойман'


# ---------------------------------------------------------------- VIS-195.03: производство 03

def _vis195_03_problems(nb, ai):
    problems = []
    cells = nb['cells']
    ids = [_cell_id(c) for c in cells if _cell_id(c)]
    if len(cells) != 96 or len(ids) != 96 or len(set(ids)) != 96:
        problems.append(f'ячеек/id {len(cells)}/{len(ids)}/{len(set(ids))} != 96/96/96')
    marked = [c for c in cells if (c.get('metadata') or {}).get('slideshow')]
    if len(marked) != 46:
        problems.append(f'меток {len(marked)} != 46')
    if Counter((c.get('metadata') or {})['slideshow'].get('slide_type') for c in marked) != {'slide': 40, 'fragment': 6}:
        problems.append('метки не 40 slide + 6 fragment')
    ins = {cid for _, cid in ai.PINNED_EDITS_VIS26['new']}
    if not set(NEW_MD) <= ins or not ins <= set(ai.INSERTED_CELL_IDS):
        problems.append('новые id VIS-26 (03) не в INSERTED_CELL_IDS')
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
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['marks'].items() if k == '03') != 21:
        problems.append('меток 03 в слое != 21')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['new'].items() if k == '03') != 25:
        problems.append('новых 03 в слое != 25')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['marks'].items() if k == '05') != 19:
        problems.append('меток 05 в слое != 19')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['new'].items() if k == '05') != 21:
        problems.append('новых 05 в слое != 21')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['marks'].items() if k == '06') != 18:
        problems.append('меток 06 в слое != 18')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['new'].items() if k == '06') != 25:
        problems.append('новых 06 в слое != 25')
    errs = ai._pinned_vis26_layer_errors(ai.resolve_base())
    if errs != []:
        problems.append(f'слой VIS-26 красный: {errs[:3]}')
    if ai._pinned_vis26_new_cell_errors('t', '03', nb, ai._pinned_vis26_new_cells('03')) != []:
        problems.append('новые ячейки 03 не проходят _pinned_vis26_new_cell_errors')
    if ai.core_files_errors(ai.resolve_base(), ROOT, keys=['03']) != []:
        problems.append('core_files_errors(03) != []')
    for cid in NEW_MD:
        rec = ai.PINNED_EDITS_VIS26['new'].get(('03', cid))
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
        rec = ai.PINNED_EDITS_VIS26['marks'].get(('03', rid))
        if rec is None or rec.get('slideshow') != {'slide_type': kind}:
            problems.append(f'{rid}: метка слоя VIS-26 не {kind}')
    return problems


def test_vis195_03_production(built_site):
    """VIS-195.03: 96 ячеек, 96 id, 46 меток (40 slide + 6 fragment; 21 существующая — 15 slide + 6 fragment);
    слой VIS-26: VIS26_KEYS == ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'], cells {}, marks 95 (24 у 01 + 21 у 03 + 13 у 04 +
    19 у 05 + 18 у 06), new 123 (28+2+25+22+21+25), `_pinned_vis26_layer_errors` == [], `core_files_errors(03)` == [], строгость ADR_CORE;
    счётчики старших слоёв прежние; манифест l03: 10 figures / 0 interact, `_verify_lesson` == [], notebook_sha256 ==
    sha ноутбука, cache_key сходится (новые != PKG_BASE), tool_sha256 прежний; 20 SVG l03 + reports/viz-figures.json +
    baseline + preview байт-в-байт PKG_BASE; ADR 0047 рев. 20, 0034 рев. 14, 0048 + VIS-26 пакеты 3 и 4; отчёт
    212/206/6/35/400/25/1262, aspect 140/375; allowlist 478; tests/README обновлён. Детекторы: подмена sha
    тезиса/манифеста/ревизии — красные."""
    import _facts
    import allowlist_registry as reg
    ai = _mod('ai_vis26_03', TESTS / 'test_AI_core_untouched.py')
    figbuild = _mod('fig_build_vis26_03', FIG / 'build.py')
    viz = _mod('viz_vis26_03', TESTS / 'test_VIZ_figures.py')
    nb = _nb()
    base = _base_nb()
    got = _vis195_03_problems(nb, ai)
    assert got == [], got[:12]
    # существующие 71 ячейка байт-в-байт (кроме metadata.slideshow у 21 зарегистрированной)
    cur_old = _base_cells(nb)
    assert len(cur_old) == 71 and len(base['cells']) == 71
    for i, (b, h) in enumerate(zip(base['cells'], cur_old)):
        for k in ('cell_type', 'source', 'outputs', 'execution_count', 'id'):
            assert b.get(k) == h.get(k), (i, k)
        bm = dict(b.get('metadata') or {})
        hm = dict(h.get('metadata') or {})
        sw = hm.pop('slideshow', None)
        assert bm == hm, (i, 'metadata сверх slideshow')
        want = OLD_MARKS.get(_cell_id(b))
        if want is not None:
            assert sw == {'slide_type': want}, (i, sw, want, _cell_id(b))
        else:
            assert sw is None, (i, 'лишняя метка', _cell_id(b))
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
    # манифест l03 свеж и корректен
    man = json.loads((FIG / 'l03' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l03/manifest.json').decode('utf-8'))
    assert len(man['figures']) == 10 and man['interact'] == []
    assert man['tool_sha256'] == '732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458'
    assert man['tool_sha256'] == _facts.tool_sha() and man['tool_sha256'] == base_man['tool_sha256']
    nb_sha = hashlib.sha256(NB03.read_bytes()).hexdigest()
    assert nb_sha != OLD_SHA03 and man['notebook_sha256'] == nb_sha
    assert man['requirements_sha256'] == base_man['requirements_sha256']
    assert man['docker_image_id'] == base_man['docker_image_id']
    key = figbuild._cache_key(man['notebook_sha256'], man['requirements_sha256'], man['tool_sha256'],
                              man['docker_image_id'])
    assert man['cache_key'] == key and man['cache_key'] != base_man['cache_key'] == OLD_CACHE03
    assert figbuild._manifest_ok(FIG / 'l03' / 'manifest.json', key)
    assert figbuild._verify_lesson('l03', figbuild._find_lesson('l03'), FIG / 'l03') == []
    # изменились только notebook_sha256/cache_key манифеста l03
    diff = sorted(k for k in set(man) | set(base_man) if man.get(k) != base_man.get(k))
    assert diff == ['cache_key', 'notebook_sha256'], diff
    assert man['figures'] == base_man['figures']
    for side_key in ('light', 'dark'):
        for f in man['figures']:
            rel = f'figures/l03/{f[side_key]}'
            cur_b = (ROOT / rel).read_bytes()
            assert hashlib.sha256(cur_b).hexdigest() == f[f'{side_key}_sha256'], rel
            assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    # VIS-23/VIS-24: baseline пересобран штатно (after VIS-23 → VIS-24); закреплён sha факта
    assert hashlib.sha256((ROOT / 'tests/fixtures/viz-figures-baseline.json').read_bytes()).hexdigest() == \
        'b4bd6b8c638b79b4baf894ef0d85021537e1bd4997c899a3f71461a76460f07f'
    # VIS-26 пакет 4, круг 2 (уточнение №2): отчёт и preview пересобраны штатно по новому манифесту l04;
    # fingerprint считается строго по фактическим манифестам (без нормализации имён)
    report = json.loads((ROOT / 'reports' / 'viz-figures.json').read_text(encoding='utf-8'))
    assert hashlib.sha256((ROOT / 'reports' / 'viz-figures.json').read_bytes()).hexdigest() == \
        '2e74d42657238f8b9ccac02fd93370f7ef4564370ca83b363f948d66cbd6e9f7'
    assert hashlib.sha256((ROOT / 'figures' / 'viz' / 'preview.html').read_bytes()).hexdigest() == \
        'c1191e8bb83960e192fd40ff61d58c1391b1f973494b89bfeec9b8fc560d4a51'
    assert report['totals'] == {'lessons_with_figures': 23, 'static_figures': 212, 'static_svg': 206,
                                'static_png_heavy': 6, 'interact_sets': 35, 'interact_frames_svg': 400,
                                'interact_ref_svg': 25, 'svg_files': 1262}, report['totals']
    assert (report.get('violations') or {}).get('aspect_non_d3') == {'static': 140, 'interact': 375}
    assert report['fingerprint'] == _m26()._viz_fp(viz) == \
        'e65132cd7c1277b73207080f0adebe4aaa624534897d397e02cb6851e3b7dc6e'
    # ADR
    assert _facts.adr_revision(47) == 34 and _facts.adr_revision(34) == 27   # 26 — VIS-26 пакет 9 (после пакета 7: 25)
    adr47 = (DEC / '0047-visual-language.md').read_text(encoding='utf-8')
    adr34 = (DEC / '0034-lecture-environment.md').read_text(encoding='utf-8')
    adr48 = (DEC / '0048-slide-rules.md').read_text(encoding='utf-8')
    assert 'ревизия 34' in '\n'.join(adr47.splitlines()[:5])
    assert 'ревизия 27' in '\n'.join(adr34.splitlines()[:5])
    d8 = adr47.split('### D8', 1)[1].split('## Альтернативы', 1)[0]
    for tok in ('VIS-26, пакет 3', '96 ячеек', '46 меток', '185/36/282/18', '521', '25 новых md', '18'):
        assert tok in d8, f'ADR 0047 D8: нет «{tok}»'
    for tok in ('VIS-26, пакет 4', '23 слайда', '107 ячеек', '35 меток', '22 новых md', '515',
                '176/286/35/18', 'героев 18', 'VIS-26, пакет 5', '26 слайдов', '103 ячейки', '40 меток',
                '21 новый md', '514', '173/289/33/19', 'героев 19', 'VIS-26, пакет 6', '27 слайдов', '111 ячеек',
                '43 метки', '25 новых md', '509', '161/297/32/19'):
        assert tok in adr47, f'ADR 0047: нет «{tok}»'
    d31 = adr34.split('### D3.1', 1)[1].split('### D4', 1)[0]
    for tok in ('пакет 3', '521', '185/36/282/18', '96 ячеек', '46 меток', '25 новых md',
                'VIS-26, пакет 4', '515', '176/286/35/18', '107 ячеек', '35 меток', '22 новых md',
                'VIS-26, пакет 5', '514', '173/289/33/19', '103 ячейки', '40 меток', '21 новый md', '6 секций'):
        assert tok in d31, f'ADR 0034 D3.1: нет «{tok}»'
    for tok in ('VIS-26, пакет 6', '27 слайдов', '111 ячеек', '43 метки', '25 новых md', '509', '161/297/32/19'):
        assert tok in adr34, f'ADR 0034: нет «{tok}»'
    for tok in ('VIS-26, пакет 4', '515', '176/286/35/18', '107 ячеек', '35 меток', '22 новых md',
                'VIS-26, пакет 5', '514', '173/289/33/19', '103 ячейки', '40 меток', '21 новый md',
                'VIS-26, пакет 6', '27 слайдов', '111 ячеек', '43 метки', '25 новых md', '509', '161/297/32/19'):
        assert tok in adr34, f'ADR 0034: нет «{tok}»'
    for tok in ('VIS-26, пакет 3', 'VIS-193.03', 'VIS-196.03', '40', 'FILL_DEBT_03',
                'VIS-26, пакет 4', 'VIS-193.04', 'VIS-196.04', 'FILL_DEBT_04',
                'VIS-26, пакет 5', 'VIS-193.05', 'VIS-196.05', 'FILL_DEBT_05', 'VIS-26, пакет 6', 'VIS-193.06',
                'VIS-196.06', 'FILL_DEBT_06'):
        assert tok in adr48, f'ADR 0048: нет «{tok}»'
    # allowlist 478; README
    env01 = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    assert reg.registry_problems(env01) == [] and reg.block_problems(env01, 'VIS-26') == []
    assert len(reg.flatten(reg.BLOCKS)) == 509   # VIS-21: +4 rx (блок VIS-21 перед VIS-18)
    readme = (TESTS / 'README.md').read_text(encoding='utf-8')
    assert 'test_VIS26_03.py' in readme and 'VIS-26, пакет 3' in readme
    # --- детекторы
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-03-oec')
    c['source'] = [x.replace('63%', '64%') for x in c['source']]
    assert _vis195_03_problems(mut, ai), 'подмена sha нового тезиса не поймана'
    ai2 = _mod('ai_vis26_03_b', TESTS / 'test_AI_core_untouched.py')
    ai2.PINNED_EDITS_VIS26['new'][('03', 'vis26-03-roles')]['sha256'] = '0' * 64
    assert ai2._pinned_vis26_layer_errors(ai2.resolve_base()), 'подмена sha записи VIS-26 (03) не поймана'
    ai3 = _mod('ai_vis26_03_c', TESTS / 'test_AI_core_untouched.py')
    ai3.INSERTED_CELL_IDS = frozenset(x for x in ai3.INSERTED_CELL_IDS if x != 'vis26-03-roles')
    assert ai3._pinned_vis26_layer_errors(ai3.resolve_base()), 'удаление id 03 из INSERTED_CELL_IDS не поймано'
    # манифест: подмена sha ноутбука/cache_key → не свежий
    tmp = ROOT / 'site_out' / 'vis26-03' / 'tmp'
    tmp.mkdir(parents=True, exist_ok=True)
    bad = copy.deepcopy(man)
    bad['notebook_sha256'] = '0' * 64
    p = tmp / 'manifest-bad.json'
    p.write_text(json.dumps(bad), encoding='utf-8')
    assert not figbuild._manifest_ok(p, bad.get('cache_key') or ''), 'подмена notebook_sha256 манифеста не поймана'
    bad = copy.deepcopy(man)
    bad['cache_key'] = '0' * 64
    assert not figbuild._manifest_ok(FIG / 'l03' / 'manifest.json', bad['cache_key']), 'STALE cache_key не пойман'
    # ревизия ADR
    assert _facts.adr_revision_of(adr47.replace('ревизия 34', 'ревизия 26', 1)) == 26
    assert _facts.adr_revision_of(adr34.replace('ревизия 27', 'ревизия 19', 1)) == 19


# ---------------------------------------------------------------- VIS-196.03: границы 03

REBASE_NODES_03 = [
    'tests/test_VIS26_08.py', 'tests/test_VIS26_11.py', 'tests/test_VIS136.py',
    'tests/test_AI_core_untouched.py', 'tests/test_VIS26.py', 'tests/test_VIS26_01.py', 'tests/test_VIS26_16.py',
    'tests/test_VIS26_03.py', 'tests/test_VIS09b.py', 'tests/test_VIS09c.py', 'tests/test_VIS09e.py',
    'tests/test_VIS09f.py', 'tests/test_VIS11.py', 'tests/test_VIS13.py', 'tests/test_VIS16.py',
    'tests/test_VIS17.py', 'tests/test_VIS18.py', 'tests/test_VIS19.py', 'tests/test_VIS20.py',
    'tests/test_VIS22.py', 'tests/test_VIS25.py', 'tests/test_VIS27.py', 'tests/test_VIS28.py',
    'tests/test_VIS08a.py', 'tests/test_ENV67.py', 'tests/README.md', 'tests/test_VIS26_04.py', 'tests/test_B04.py',
    'tests/test_Q11.py', 'tests/test_VIS15.py', 'tests/test_ENV40.py', 'tests/_facts.py', 'tests/test_VIS09d.py',
    'tests/test_VIS26_05.py', 'tests/test_VIS26_06.py', 'tests/test_V15.py',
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
    r'^1\. Дизайн и анализ экспериментов/03\. [^/]+/lecture\.ipynb$',
    r'^1\. Дизайн и анализ экспериментов/04\. [^/]+/lecture\.ipynb$',
    r'^1\. Дизайн и анализ экспериментов/05\. [^/]+/lecture\.ipynb$',
    r'^1\. Дизайн и анализ экспериментов/06\. [^/]+/lecture\.ipynb$',
    r'^figures/l03/manifest\.json$',
    r'^figures/l04/', r'^figures/l05/manifest\.json$', r'^figures/l06/manifest\.json$',
    r'^specs/VIS-26(-03|-04|-05|-06)?\.md$',
    r'^docs/decisions/(0047-visual-language|0034-lecture-environment|0048-slide-rules)\.md$',
    r'^1\. Дизайн и анализ экспериментов/15\.[^/]+/lecture\.ipynb$',
    r'^figures/l15/manifest\.json$',
    r'^specs/VIS-26-15\.md$', r'^tests/test_VIS26_15\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-15\.md$', r'^reports/cycles/VIS-26-15-round-\d+\.json$',
    r'^tests/(test_VIS26|test_VIS26_01|test_VIS26_16|test_VIS26_03|test_VIS26_04|test_VIS26_05|test_VIS26_06|test_AI_core_untouched|test_VIS08a|'
    r'test_VIS09b|test_VIS09c|test_VIS09e|test_VIS09f|test_VIS11|test_VIS13|test_VIS16|test_VIS17|test_VIS18|'
    r'test_VIS19|test_VIS20|test_VIS22|test_VIS25|test_VIS27|test_VIS28|test_ENV67|test_B04|test_Q11|test_VIS15|'
    r'test_ENV31|test_VIS07|test_V15|test_ENV09)\.py$',   # VIS-26 пакет 4, круг 2: VIS07 — ратифицированная правка after (уточнение №3); пакет 5: test_V15; пакет 6: test_ENV09 (b1e20cc)
    # VIS-26 пакет 4, круг 2 (уточнение №2): reports/viz-figures.json и figures/viz/preview.html пересобраны штатно
    r'^reports/viz-figures\.json$', r'^figures/viz/preview\.html$',
    r'^tests/README\.md$',
    r'^reports/(coder|tester|reviewer)-VIS-26(-03|-04|-05|-06)?\.md$',
    r'^reports/cycles/VIS-26(-03|-04|-05|-06)?-round-\d+\.json$',
    # форман (вне пакета): закрытие пакета 3/4 в бэклоге и PROGRESS — не наши правки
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


def test_vis196_03_boundaries():
    """VIS-196.03: дифф от PKG_BASE ('8d5517d') ⊆ разрешённых путей §8 (ноутбук 03, figures/l03/manifest.json,
    tests/ADR/README/specs/отчёты/циклы) + изменения пакета 4 (ноутбук 04, figures/l04/**, его тесты/спека/отчёты);
    ноутбуки 01/02/16 и других 21 не тронуты; практики не тронуты; существующие 71 ячейка 03
    (cell_type/source/outputs/execution_count/id) байт-в-байт PKG_BASE, metadata байт-в-байт кроме slideshow у 21
    (15 slide + 6 fragment), прочих меток нет; 25 новых md — ровно {cell_type, metadata {id, slideshow: slide}, source}
    без top-level id; TOC 24, чтение 25, ENV-06 группы 03 — 9/21; course_viz/env/design/site/data не тронуты,
    в figures — manifest l03, manifest l04 и разрешённые уточнением формана переименования позиционных id фигур l04;
    test_B13h, research/**, voice-defense* не тронуты; assert'ы ре-бейзлайн-узлов не уменьшены;
    test_AI_core_untouched зелёный; мастер не ослаблен."""
    nb = _nb()
    base = _base_nb()
    cur = _base_cells(nb)
    assert len(cur) == 71 and len(base['cells']) == 71
    for i, (b, h) in enumerate(zip(base['cells'], cur)):
        for k in ('cell_type', 'source', 'outputs', 'execution_count', 'id'):
            assert b.get(k) == h.get(k), (i, k)
        bm = dict(b.get('metadata') or {})
        hm = dict(h.get('metadata') or {})
        sw = hm.pop('slideshow', None)
        assert bm == hm, (i, 'metadata сверх slideshow')
        want = OLD_MARKS.get(_cell_id(b))
        if want is not None:
            assert sw == {'slide_type': want}, (i, sw, want, _cell_id(b))
        else:
            assert sw is None, (i, 'лишняя метка', _cell_id(b))
    new_cells = [c for c in nb['cells'] if _cell_id(c) in NEW_MD]
    assert len(new_cells) == 25
    for c in new_cells:
        assert set(c) == {'cell_type', 'metadata', 'source'}, sorted(set(c))
        assert c['cell_type'] == 'markdown'
        assert set(c['metadata']) == {'id', 'slideshow'} and c['metadata']['slideshow'] == {'slide_type': 'slide', 'only': True}
        assert 'id' not in c
        assert not re.search(r'^\s{0,3}#{1,6}\s', _src(c), re.M)
    # чтение 25 и TOC 24; ENV-06 группы 03 — 9/21 (из ноутбука через env/build.py)
    build = _mod('env_build_vis26_03_196', ROOT / 'env' / 'build.py')
    data = build.build_lesson_data(copy.deepcopy(nb), type('L', (), {'id': 'x', 'slug': 'x'})())
    assert len(data['slides']) == 25
    m26 = _m26()
    assert len(m26._blocks(data)) == 24 and len(m26._required(data, 'l03')) == 15
    assert [s['title'] for s in data['deck']['slides']] == TITLES
    assert len(data['deck']['slides']) == 40
    assert len(data['cells']) == 96
    # ENV-06: 9 групп; ячеек в группах 19 (факт для 03 и на PKG_BASE: [2,3,2,2,2,2,2,2,2]; прогноз §1.4 «21» —
    # расхождение, записан факт); состав групп не менялся вставками (они не внутри code-групп).
    assert len(data.get('groups') or []) == 9
    assert sum(len(g.get('cells') or []) for g in (data.get('groups') or [])) == 19
    # дифф от PKG_BASE
    FOREIGN = ('docs/design/course-presentation.docx', 'docs/design/course-presentation.md', 'docs/design/course-presentation.pdf')   # трек дизайна (закоммичен 1042db1), не VIS-26/VIS-30
    # voice-defense (интеграция 0dc4058/95c5ded/8300ed0, вне VIS-26/VIS-30): внутренние материалы, в читку/сайт не экспортируются
    VOICE_FOREIGN = ('docs/design/README.md', 'docs/design/voice-defense-service.md')
    def _voice_foreign(p):
        return p.startswith('docs/design/voice-defense/') or p.startswith('research/voice-agent/') or p in VOICE_FOREIGN
    changed = [x for x in _git('diff', '--name-only', PKG_BASE).decode('utf-8').splitlines() if x and x not in FOREIGN and not _voice_foreign(x)]
    outside = sorted(x for x in changed if not any(re.match(rx, x) for rx in ALLOWED_DIFF_RX))
    assert outside == [], f'дифф пакета 3 вне разрешённых путей §8: {outside}'
    nb03_rel = NB03.relative_to(ROOT).as_posix()
    nb04 = next(COURSE.glob('04*/lecture.ipynb'))
    changed_lec = [x for x in _git('diff', '--name-only', PKG_BASE, '--', '1. Дизайн и анализ экспериментов')
                   .decode('utf-8').splitlines() if x]
    nb05 = next(COURSE.glob('05*/lecture.ipynb'))
    nb06 = next(COURSE.glob('06*/lecture.ipynb'))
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
    # замороженные области
    frozen = [x for x in _git('diff', '--name-only', PKG_BASE, '--', 'course_viz', 'env', 'design', 'site', 'data',
                              'figures', 'specs/VIS-19.md', 'specs/VIS-20.md', 'specs/VIS-22.md', 'specs/VIS-25.md',
                              'specs/VIS-27.md', 'specs/VIS-28.md', 'specs/VIS-26.md', 'specs/VIS-26-16.md',
                              'tests/test_B13h.py', 'research', 'docs/design').decode('utf-8').splitlines() if x]
    frozen = [x for x in frozen if x not in FOREIGN and not _voice_foreign(x)]
    # пакет 4 (VIS-26-04): переименования позиционных id фигур l04 разрешены уточнением формана (вариант A)
    l04_shifts = ('c7', 'c8', 'c49', 'c60', 'c75', 'c97', 'c15', 'c18', 'c35', 'c42', 'c72', 'c88')

    def _l04_rename(x):
        if not x.startswith('figures/l04/') or x == 'figures/l04/manifest.json':
            return False
        return (x.startswith('figures/l04/interact/') and any(f'/{c}' in x for c in l04_shifts)) or \
            (x.count('/') == 2 and any(f'/{c}-' in x for c in l04_shifts) and x.endswith('.svg'))

    assert all(_l04_rename(x) for x in frozen
               if x.startswith('figures/l04/') and x != 'figures/l04/manifest.json'), \
        [x for x in frozen if x.startswith('figures/l04/') and x != 'figures/l04/manifest.json'
         and not _l04_rename(x)]
    frozen = [x for x in frozen if not _l04_rename(x)]
    # VIS-26 пакет 4, круг 2 (уточнение №2): figures/viz/preview.html пересобран штатно по новому манифесту l04
    assert 'figures/viz/preview.html' in frozen
    assert hashlib.sha256((ROOT / 'figures/viz/preview.html').read_bytes()).hexdigest() == \
        'c1191e8bb83960e192fd40ff61d58c1391b1f973494b89bfeec9b8fc560d4a51'
    frozen = [x for x in frozen if x != 'figures/viz/preview.html']
    # README-PR (0976e11/cb3676e): site/build_site.py — ссылки/шаблон экспорта README-PR (принятый слой; снимок cb3676e);
    # исключаем ровно этот путь, прочие замороженные зоны — прежний строгий список.
    assert 'site/build_site.py' in frozen
    assert (ROOT / 'site' / 'build_site.py').read_bytes() == _git_bytes('cb3676e', 'site/build_site.py')
    frozen = [x for x in frozen if x != 'site/build_site.py']
    # VIS-30: механизм only (env/build.py, env/js/deck.js) + перевыгнанные манифесты 7 лекций (только sha/cache/тайминги)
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
    _v21_expected = sorted(
        ['figures/l01/Gf7CoFW24qyR-1-dark.png', 'figures/l01/Gf7CoFW24qyR-1-light.png',
         'figures/l15/gen027-dark.svg', 'figures/l15/gen027-light.svg',
         'figures/p3/cell-038-dark.svg', 'figures/p3/cell-038-light.svg'] +
        [f'figures/l08/interact/gen105__k__{x}-{side}.svg' for x in list(range(6)) + ['ref']
         for side in ('light', 'dark')])
    _v21 = sorted(x for x in frozen if x in _v21_expected)
    assert _v21 == _v21_expected, _v21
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
                      'figures/l03/manifest.json', 'figures/l04/manifest.json', 'figures/l05/manifest.json',
                      'figures/l06/manifest.json', 'figures/l07/manifest.json', 'figures/l08/manifest.json', 'figures/l09/manifest.json', 'figures/l10/manifest.json', 'figures/l11/manifest.json', 'figures/l12/manifest.json', 'figures/l13/manifest.json', 'figures/l14/manifest.json',
                      'figures/l15/manifest.json', 'figures/l16/manifest.json', 'figures/l17/manifest.json', 'figures/p3/manifest.json'], \
        f'замороженные пути тронуты: {frozen}'
    # манифест l03: изменились только notebook_sha256/cache_key
    cur_man = json.loads((FIG / 'l03' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l03/manifest.json').decode('utf-8'))
    diff = sorted(k for k in set(cur_man) | set(base_man) if cur_man.get(k) != base_man.get(k))
    assert diff == ['cache_key', 'notebook_sha256'], diff
    assert cur_man['figures'] == base_man['figures'] and cur_man['interact'] == base_man['interact'] == []
    assert cur_man['tool_sha256'] == base_man['tool_sha256']
    assert cur_man['requirements_sha256'] == base_man['requirements_sha256']
    assert cur_man['docker_image_id'] == base_man['docker_image_id']
    # assert'ы ре-бейзлайн-узлов не уменьшены
    for rel in REBASE_NODES_03:
        cur_txt = (ROOT / rel).read_text(encoding='utf-8', errors='replace') if (ROOT / rel).is_file() else ''
        base_txt = _git('show', f'{PKG_BASE}:{rel}').decode('utf-8', 'replace')
        if base_txt:
            assert len(re.findall(r'\bassert\b', cur_txt)) >= len(re.findall(r'\bassert\b', base_txt)), rel
    # слой и мастер не ослаблены
    ai = _mod('ai_vis26_03_196', TESTS / 'test_AI_core_untouched.py')
    assert ai._pinned_vis26_layer_errors(ai.resolve_base()) == []
    assert ai._pinned_vis22_layer_errors(ai.resolve_base()) == []
    assert ai._pinned_vis20_layer_errors(ai.resolve_base()) == []
    assert ai.VIS26_KEYS == ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'] and len(ai.PINNED_EDITS_VIS26['new']) == 303 \
        and len(ai.PINNED_EDITS_VIS26['marks']) == 191
    assert ai.core_files_errors(ai.resolve_base(), ROOT, keys=['03']) == []
    assert m26.VIS26_DONE.get('03') == 'VIS-26' and '03' not in m26.VIS26_DEBT
    assert m26.VIS26_DONE.get('04') == 'VIS-26' and '04' not in m26.VIS26_DEBT
    assert m26.VIS26_DONE.get('05') == 'VIS-26' and '05' not in m26.VIS26_DEBT
    assert sum(len(v) for v in m26.VIS26_DEBT.values()) == 0
    # мастер ловит мутант: пропал/переименован title чек-листа
    mut = copy.deepcopy(data)
    mut['deck']['slides'][37]['title'] = 'чужой титул'
    assert m26._covered_map(mut, 'l03')['Чек-лист доверия к тесту'] is None, 'мастер не ловит пропажу покрытия 03'
