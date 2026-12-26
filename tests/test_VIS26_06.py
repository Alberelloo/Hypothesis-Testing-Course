"""VIS-26 пакет 6 — лекция 06 «Подбор уровня значимости и размера выборки теста» (не ядро): колода 27 слайдов
(2 title + 25 text + 0 columns + 0 hero), 25 новых markdown-тезисов (vis26-06-*: 9 slide + 16 fragment), 18 меток
существующих (все slide), 111 ячеек, 43 метки, 0 новых фигур.

Инварианты VIS-193.06…VIS-196.06 (specs/VIS-26-06.md §9). Тест не содержит литерала «slides N» (ENV-181). Chrome-замер 06
(VIS-194.06, 1280×900): 27 слайдов, over = ∅, авто-ужатие SHRUNK_OK_06 = {0: '24px'} (title 40px), долг fill < 0,5 —
FILL_DEBT_06 (13 слайдов, минимум 0.302 на слайде 3), minNonScript = 20, bodyClientWidth = 1824, точки 27, «N / 27»,
block-label == section. Манифест l06 перевыгнан штатно (`figures/build.py --lesson 06`): изменились notebook_sha256,
cache_key и тайминги interact; переименований нет, содержимое всех 16 static SVG/78 файлов interact/numbers.md/
report/baseline/preview — байт-в-байт PKG_BASE.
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
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
TESTS = ROOT / 'tests'
FIG = ROOT / 'figures'
COURSE = ROOT / '1. Дизайн и анализ экспериментов'
DEC = ROOT / 'docs' / 'decisions'
NB06 = next(COURSE.glob('06*/lecture.ipynb'))
SPEC = ROOT / 'specs' / 'VIS-26-06.md'
PKG_BASE = '18b6ccb'      # HEAD на момент спеки пакета 6 (specs/VIS-26-06.md)

NEW_MD = ['vis26-06-part1', 'vis26-06-weeks', 'vis26-06-users', 'vis26-06-ratio', 'vis26-06-cuped', 'vis26-06-duration', 'vis26-06-part2', 'vis26-06-success', 'vis26-06-costs', 'vis26-06-params', 'vis26-06-prior', 'vis26-06-prior-scenarios', 'vis26-06-risk', 'vis26-06-breakeven', 'vis26-06-risk-adjusted', 'vis26-06-rr-results', 'vis26-06-search', 'vis26-06-limits', 'vis26-06-limits-short', 'vis26-06-limits-long', 'vis26-06-conclusion', 'vis26-06-design-plane', 'vis26-06-alpha-half', 'vis26-06-provocation', 'vis26-06-asymmetry']

AFTER = {'vis26-06-part1': 'b11-intro', 'vis26-06-weeks': 'b11-weekly-md', 'vis26-06-users': 'b11-returning-md', 'vis26-06-ratio': 'b11-ratio-md', 'vis26-06-cuped': 'b11-cuped-md', 'vis26-06-duration': 'b11-summary', 'vis26-06-part2': 'b11-part2', 'vis26-06-success': '6NxS5E8WOF5F', 'vis26-06-costs': 'vPy_J0wCQcUm', 'vis26-06-params': 'Uj9g5QWK-ogW', 'vis26-06-prior': 'H415x6tE-xNY', 'vis26-06-prior-scenarios': '9n27pq9XJC62', 'vis26-06-risk': 'nFyzNAZn--_V', 'vis26-06-breakeven': 'biwGvLYrjENE', 'vis26-06-risk-adjusted': 'BpBv0b7WXOgX', 'vis26-06-rr-results': 'risk_reward_core', 'vis26-06-search': 'KcBAScD7_CiB', 'vis26-06-limits': 'TkKnehtx_S_R', 'vis26-06-limits-short': 'UWBNCTN5SHLu', 'vis26-06-limits-long': 'b1J0m-X2SKeh', 'vis26-06-conclusion': 'l06-roi-result', 'vis26-06-design-plane': 'vis26-06-conclusion', 'vis26-06-alpha-half': 'alpha_half', 'vis26-06-provocation': '9H4avXL1IlTQ', 'vis26-06-asymmetry': 'sZkaUkXFI9HZ'}

SPEC_SHA = {'vis26-06-part1': 'fc7bcbf9d62d66ad0d1b69c1ee5168f07610dacad1b9869502ac00b98d13a7c0', 'vis26-06-weeks': '7b8a768227ed9af4852af16bf1f50c2e9d25ab8de970262ac91873a38d6e4539', 'vis26-06-users': '19616b9040a3cf637fc1dc965c86bf2e412b96551ada9555e835dc5cd04bcf3d', 'vis26-06-ratio': '5fc50b4febe1bc41beaf3a3fe383d4d6feff81e672a47f425fbf97f3065f4f06', 'vis26-06-cuped': '188ee18400663ec6a341c71e6eba11a8a670ee97535235ff24ca9a1ee6d43aa6', 'vis26-06-duration': 'd7a1bdc770f46281aea1237534e8e7a9564dafca19bfc5c9c4cf5ca1f48c6d17', 'vis26-06-part2': '8667b0217e23c2558308d9700bd7e422818a4f4bae10449732b903571b130ae2', 'vis26-06-success': '3b626f1ad8f0e85014ccd7284d7f33da249121016c81464c6ec26fb02acbc463', 'vis26-06-costs': 'cdbd916c9f58407eb6bf23b3a1c9bf2c9128d5a5fbdfa4958dac9e0ed1e9948d', 'vis26-06-params': '0e9ffb8e9e95fa1cc237f9a0a8eba1a63beb7a515ac313c16b1642d46b910d1a', 'vis26-06-prior': '1e8381e50744a326ba32aebcd67d39869448bb490bc30db975356828db58332f', 'vis26-06-prior-scenarios': '73707d7d506138b61ccf6962c1a63c40786288be3f463cab3cd210112cc8d191', 'vis26-06-risk': '621a8fef889a028e5349edcf642e2db2009799216cdeefcf3140924013ae6c68', 'vis26-06-breakeven': '461480867b0bf3da6d95f1f047efe565027bfa166a6b37f04fc5d66816a5963c', 'vis26-06-risk-adjusted': '9d218ae1429147626b05585ad722b5f95adea954beee64a76ec09ad2ebd06208', 'vis26-06-rr-results': '3e66db3b2525978dd905bf45f3d6ff20398f57fbf7e031d92e2d07037f6c8bb3', 'vis26-06-search': '892a4aa5fa007009b0db4cf8f386bde20eff7230b70c98518da3ac25414d0715', 'vis26-06-limits': '69f30393e27a30b672af7b9f26d050ec38a79d992eb007c1dc1ff1e12dd00730', 'vis26-06-limits-short': '143e2e32a252232fa9020dab4d07219b8733699a19f09a2e362d26ac3f51b8d5', 'vis26-06-limits-long': '980fbf0904e493afe8c99c71da11d38bb7a155d4f05d3b45cb73b3a33467c891', 'vis26-06-conclusion': '469066a1bc25fd0fae98aa13c86fcece9152d10bcdc6860b208fe5f2988080cd', 'vis26-06-design-plane': 'eb39d618e343380c0cd2e48bd1f77f80e7b61582d5e855aae4a41db7075b5d7b', 'vis26-06-alpha-half': '1c16cd9794466e085bf537300e45db5277ea0722356808838e5eaa45c317bb3c', 'vis26-06-provocation': 'd99e74f739531df692b24d2b609d93405c055f230af84686dc94bce7fbe3d069', 'vis26-06-asymmetry': '68e2e8209fe95cbfa32ef1a56d0f7e98401bc51d750c097c658feb438f12fea7'}

LEADS = {'vis26-06-part1': 'Часть 1. MDE и длительность на своих данных (≈40 мин)', 'vis26-06-weeks': 'Почему только полные недели', 'vis26-06-users': 'Пользователи возвращаются: $U(T)$ растёт медленнее $T$', 'vis26-06-ratio': 'Три метрики на пользователя; средний чек — ratio и дельта-метод', 'vis26-06-cuped': 'CUPED в плане: дисперсия умножается на $1-\\rho^2$', 'vis26-06-duration': 'Что получилось на этом логе и что делать, если трафика не хватает', 'vis26-06-part2': 'Часть 2: α и n под деньги', 'vis26-06-success': 'Успех эксперимента — экономический, а не только статистический', 'vis26-06-costs': 'Затраты бывают фиксированные и связанные с риском', 'vis26-06-params': 'Параметры теста и их связь с затратами и выгодами', 'vis26-06-prior': 'Распределение ожидаемых эффектов π(θ)', 'vis26-06-prior-scenarios': 'Три сценария ожиданий: P(θ > 0)', 'vis26-06-risk': 'Отношение выгоды к риску и точка безубыточности', 'vis26-06-breakeven': 'Точка безубыточности: что считать успехом', 'vis26-06-risk-adjusted': 'Затраты и выгоды с поправкой на риск', 'vis26-06-rr-results': 'Отношение выгоды к риску: формула и симуляция', 'vis26-06-search': 'Поиск оптимальных α и n: два критерия — разные дизайны', 'vis26-06-limits': 'Ограничения модели: что она упрощает', 'vis26-06-limits-short': 'Кратко: семь ограничений', 'vis26-06-limits-long': 'Развёрнуто: где расчёт расходится с реальностью', 'vis26-06-conclusion': 'Заключение', 'vis26-06-design-plane': 'Дизайн-плоскость n × MDE: где живёт ваш дизайн', 'vis26-06-alpha-half': 'А что, если α = 0.5?', 'vis26-06-provocation': 'α = 0.5: не монетка, но и не бесплатно', 'vis26-06-asymmetry': 'Асимметрия вероятности внедрения: всё решает выборка'}

NEW_KINDS = {'vis26-06-part1': 'slide', 'vis26-06-weeks': 'slide', 'vis26-06-users': 'slide', 'vis26-06-ratio': 'slide', 'vis26-06-cuped': 'slide', 'vis26-06-duration': 'slide', 'vis26-06-part2': 'fragment', 'vis26-06-success': 'fragment', 'vis26-06-costs': 'fragment', 'vis26-06-params': 'fragment', 'vis26-06-prior': 'fragment', 'vis26-06-prior-scenarios': 'slide', 'vis26-06-risk': 'fragment', 'vis26-06-breakeven': 'fragment', 'vis26-06-risk-adjusted': 'fragment', 'vis26-06-rr-results': 'fragment', 'vis26-06-search': 'fragment', 'vis26-06-limits': 'fragment', 'vis26-06-limits-short': 'fragment', 'vis26-06-limits-long': 'fragment', 'vis26-06-conclusion': 'slide', 'vis26-06-design-plane': 'slide', 'vis26-06-alpha-half': 'fragment', 'vis26-06-provocation': 'fragment', 'vis26-06-asymmetry': 'fragment'}

OLD_MARKS = {'0': 'slide', 'b11-part2': 'slide', '6NxS5E8WOF5F': 'slide', 'Uj9g5QWK-ogW': 'slide', 'H415x6tE-xNY': 'slide', 'nFyzNAZn--_V': 'slide', 'biwGvLYrjENE': 'slide', 'BpBv0b7WXOgX': 'slide', 'risk_reward_core': 'slide', 'KcBAScD7_CiB': 'slide', 'TkKnehtx_S_R': 'slide', 'UWBNCTN5SHLu': 'slide', 'b1J0m-X2SKeh': 'slide', 'b11-appendix': 'slide', 'alpha_half': 'slide', '9H4avXL1IlTQ': 'slide', 'sZkaUkXFI9HZ': 'slide', 'vPy_J0wCQcUm': 'slide'}

NUM_SOURCES = {'40': 3, '10': 5, '1.45': 5, '0.478': 8, '66 585': 8, '190 813': 8, '0.893': 10, '0.207': 12, '0.957': 12, '0.974': 12, '84.4%': 12, '80%': 15, '5%': 15, '71 158': 14, '68 858': 14, '67 498': 14, '3%': 15, '3.9%': 15, '50 000': 17, '3 000 000': 18, '12': 18, '180 000': 18, '120 000': 18, '250 000': 18, '20 000': 18, '0.01243': 28, '0.02265': 28, '0%': 30, '4%': 30, '50.0%': 30, '2%': 30, '6%': 30, '63.1%': 30, '37%': 30, '3.3%': 30, '1.5%': 30, '98.6%': 30, '1.4%': 30, '540 000': 35, '0.346%': 35, '5000': 48, '37': 47, '0.85': 47, '50000': 48, '408': 47, '2.54': 47, '−37 405': 48, '−37 930': 48, '3 737': 48, '408 039': 48, '407 050': 48, '6 305': 48, '0.01': 53, '0.8': 53, '1000': 53, '600 000': 53, '0.2': 53, '105900': 53, '3.443': 53, '947 755.53': 57, '0.5': 53, '146600': 53, '3.003': 53, '1 081 315.68': 57, '331398': 70, '13.26': 57, '707 965.48': 57, '2.42': 57, '5.86': 57, '4.24': 57, '0.05': 68, '4.5%': 70, '0.800': 70, '50%': 77, '10000': 80, '0.312': 80, '100000': 80, '0.061': 80, '0.356': 82, '0.183': 82, '0.500': 82, '0.520%': 82, '1.000%': 82, '0.180': 82, '0.028': 82, '0.171%': 82, '0.662%': 82}

TITLES = ['06. Подбор уровня значимости и размера выборки теста', 'Часть 1. MDE и длительность на своих данных (≈40 мин)', 'Почему только полные недели', 'Пользователи возвращаются: $U(T)$ растёт медленнее $T$', 'Три метрики на пользователя; средний чек — ratio и дельта-метод', 'CUPED в плане: дисперсия умножается на $1-\\rho^2$', 'Что получилось на этом логе и что делать, если трафика не хватает', 'Часть 2. ROI-оптимальный дизайн (≈50 мин)', 'Определение «успеха» для бизнес-эксперимента', 'Затраты, выгоды, риски и вознаграждения', 'Параметры теста и их связь с затратами и выгодами', 'Распределение ожидаемых эффектов', 'Три сценария ожиданий: P(θ > 0)', 'Расчёт отношения выгоды к риску', 'Точка безубыточности', 'Затраты и выгоды с поправкой на риск', 'Отношение выгоды к риску', 'Поиск оптимальных $\\alpha$ и $n$', 'Ограничения модели', 'Кратко', 'Развёрнуто', 'Заключение', 'Дизайн-плоскость n × MDE: где живёт ваш дизайн', 'Приложение (факультатив): а что, если α = 0.5?', 'Проведение тестирования при $\\alpha = 0.5$?', 'Провокационный вопрос', 'Асимметрия вероятности внедрения']
LAYOUTS = ['title', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'title', 'text', 'text', 'text']
SECTIONS = ['06. Подбор уровня значимости и размера выборки теста', '06. Подбор уровня значимости и размера выборки теста', '06. Подбор уровня значимости и размера выборки теста', '06. Подбор уровня значимости и размера выборки теста', '06. Подбор уровня значимости и размера выборки теста', '06. Подбор уровня значимости и размера выборки теста', '06. Подбор уровня значимости и размера выборки теста', 'Часть 2. ROI-оптимальный дизайн (≈50 мин)', 'Определение «успеха» для бизнес-эксперимента', 'Затраты, выгоды, риски и вознаграждения', 'Параметры теста и их связь с затратами и выгодами', 'Распределение ожидаемых эффектов', 'Распределение ожидаемых эффектов', 'Расчёт отношения выгоды к риску', 'Расчёт отношения выгоды к риску', 'Расчёт отношения выгоды к риску', 'Расчёт отношения выгоды к риску', 'Поиск оптимальных $\\alpha$ и $n$', 'Ограничения модели', 'Ограничения модели', 'Ограничения модели', 'Ограничения модели', 'Ограничения модели', 'Приложение (факультатив): а что, если α = 0.5?', 'Проведение тестирования при $\\alpha = 0.5$?', 'Проведение тестирования при $\\alpha = 0.5$?', 'Проведение тестирования при $\\alpha = 0.5$?']
TC = [1087, 571, 546, 424, 592, 427, 671, 855, 597, 641, 545, 485, 487, 406, 515, 400, 495, 514, 579, 356, 643, 571, 450, 124, 341, 416, 610]
FRAGMENTS = [0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 1, 1, 1]
FIGS = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
CARDS = {0: ['0'], 1: ['vis26-06-part1'], 2: ['vis26-06-weeks'], 3: ['vis26-06-users'], 4: ['vis26-06-ratio'], 5: ['vis26-06-cuped'], 6: ['vis26-06-duration'], 7: ['b11-part2', 'vis26-06-part2'], 8: ['6NxS5E8WOF5F', 'vis26-06-success'], 9: ['vPy_J0wCQcUm', 'vis26-06-costs'], 10: ['Uj9g5QWK-ogW', 'vis26-06-params'], 11: ['H415x6tE-xNY', 'vis26-06-prior'], 12: ['vis26-06-prior-scenarios'], 13: ['nFyzNAZn--_V', 'vis26-06-risk'], 14: ['biwGvLYrjENE', 'vis26-06-breakeven'], 15: ['BpBv0b7WXOgX', 'vis26-06-risk-adjusted'], 16: ['risk_reward_core', 'vis26-06-rr-results'], 17: ['KcBAScD7_CiB', 'vis26-06-search'], 18: ['TkKnehtx_S_R', 'vis26-06-limits'], 19: ['UWBNCTN5SHLu', 'vis26-06-limits-short'], 20: ['b1J0m-X2SKeh', 'vis26-06-limits-long'], 21: ['vis26-06-conclusion'], 22: ['vis26-06-design-plane'], 23: ['b11-appendix'], 24: ['alpha_half', 'vis26-06-alpha-half'], 25: ['9H4avXL1IlTQ', 'vis26-06-provocation'], 26: ['sZkaUkXFI9HZ', 'vis26-06-asymmetry']}
COVER_SLIDES = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26]
# Chrome-замер 06 (1280×900, site_out/vis26-06-shots/coder-browser-facts.json): долг стиля VIS-26 пакета 6 —
# 13 не-title слайдов с fill < 0,5; минимум 0.302 на слайде 3. Пилотные реестры 02/16 НЕ расширяются.
FILL_DEBT_06 = frozenset({1, 2, 3, 4, 5, 10, 12, 15, 19, 21, 22, 24, 25})
FILL_MIN_06 = 0.302
FILL_MIN_SLIDES_06 = frozenset({3})
SHRUNK_OK_06 = {0: '24px'}
SHRUNK_TITLE_06 = {0: '40px'}
NEW_MD_TC = {'vis26-06-part1': 571, 'vis26-06-weeks': 546, 'vis26-06-users': 424, 'vis26-06-ratio': 592, 'vis26-06-cuped': 427, 'vis26-06-duration': 671, 'vis26-06-part2': 505, 'vis26-06-success': 553, 'vis26-06-costs': 602, 'vis26-06-params': 496, 'vis26-06-prior': 453, 'vis26-06-prior-scenarios': 487, 'vis26-06-risk': 375, 'vis26-06-breakeven': 495, 'vis26-06-risk-adjusted': 364, 'vis26-06-rr-results': 471, 'vis26-06-search': 495, 'vis26-06-limits': 561, 'vis26-06-limits-short': 350, 'vis26-06-limits-long': 633, 'vis26-06-conclusion': 571, 'vis26-06-design-plane': 450, 'vis26-06-alpha-half': 312, 'vis26-06-provocation': 395, 'vis26-06-asymmetry': 578}
NEW_TC = NEW_MD_TC
OLD_SHA06 = '497310e74dd1de49a6d7865436bae08b7f67d27ce1e6ae5da271247c7ea1fd82'
OLD_CACHE06 = '81c01ba5370fa5c64f279552daded66edaa67ce1c9dc1a45d73b4ac4e04382c3'
TOOL_SHA = '732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458'
EXCLUDED_TOKENS = {'0', '1', '2', '3', '4', '5', '6'}
TOKEN_RX = re.compile(r'(?<![\w.,])[−+-]?\d+(?:[ \u00a0]\d{3})*(?:[.,]\d+)?%?')
BASE_READING = 32
BASE_TOC = 29
REPORT_SHA = '2e74d42657238f8b9ccac02fd93370f7ef4564370ca83b363f948d66cbd6e9f7'
PREVIEW_SHA = 'c1191e8bb83960e192fd40ff61d58c1391b1f973494b89bfeec9b8fc560d4a51'
REPORT_FP = 'e65132cd7c1277b73207080f0adebe4aaa624534897d397e02cb6851e3b7dc6e'

SERVICE_IDS = ('setup', 'b11-func-md', 'b11-check', 'l06-sources')
HEAVY_IDS = ('b11-intro', 'b11-weekly-md', 'b11-returning-md', 'b11-ratio-md', 'b11-cuped-md', 'b11-summary',
             'Mm4jFhn1RXHT', 'l06-design-plane-intro')
HEADER_IDS = {'b11-part2', '6NxS5E8WOF5F', 'vPy_J0wCQcUm', 'Uj9g5QWK-ogW', 'H415x6tE-xNY', 'nFyzNAZn--_V',
              'biwGvLYrjENE', 'BpBv0b7WXOgX', 'risk_reward_core', 'KcBAScD7_CiB', 'TkKnehtx_S_R', 'UWBNCTN5SHLu',
              'b1J0m-X2SKeh', 'b11-appendix', 'alpha_half', '9H4avXL1IlTQ', 'sZkaUkXFI9HZ'}
TITLE_NEW_SLIDES = {1: 'vis26-06-part1', 2: 'vis26-06-weeks', 3: 'vis26-06-users', 4: 'vis26-06-ratio',
                    5: 'vis26-06-cuped', 6: 'vis26-06-duration', 12: 'vis26-06-prior-scenarios',
                    21: 'vis26-06-conclusion', 22: 'vis26-06-design-plane'}
VIS07_CHAIN = ['Mm4jFhn1RXHT', 'l06-design-plane-intro', 'l06-design-plane', 'l06-design-plane-result',
               'l06-roi', 'l06-roi-result']
VIS07_NEW = ['l06-design-plane-intro', 'l06-design-plane', 'l06-design-plane-result', 'l06-roi', 'l06-roi-result']


def _src(c):
    s = c.get('source', '')
    return ''.join(s) if isinstance(s, list) else (s or '')


def _cell_id(c):
    return (c.get('metadata') or {}).get('id') or c.get('id')


def _by_id(cells, cid):
    return next((c for c in cells if _cell_id(c) == cid), None)


def _nb():
    return json.loads(NB06.read_text(encoding='utf-8'))


def _git_bytes(rev, rel):
    r = subprocess.run(['git', 'show', f'{rev}:{rel}'], cwd=ROOT, capture_output=True)
    return r.stdout if r.returncode == 0 else None


def _git_text(rev, rel):
    raw = _git_bytes(rev, rel)
    return raw.decode('utf-8') if raw is not None else None


def _base_nb():
    raw = _git_bytes(PKG_BASE, NB06.relative_to(ROOT).as_posix())
    assert raw, 'нет снимка ноутбука 06 на PKG_BASE'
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
    return _mod('vis26_master_for_06', TESTS / 'test_VIS26.py')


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
    sec = spec.split('### 4.2 Тексты', 1)[1].split('### 4.3', 1)[0]
    pat = re.compile(r"^`(vis26-06-[a-z0-9-]+)` \((?:fragment|slide); after `([^`]+)`\):\n```markdown\n(.*?)\n```",
                     re.M | re.S)
    return {m.group(1): (m.group(3), m.group(2)) for m in pat.finditer(sec)}


def _build_data(nb):
    build = _mod('env_build_vis26_06_src', ROOT / 'env' / 'build.py')
    return build.build_lesson_data(nb, type('L', (), {'id': 'x', 'slug': 'x'})())


def _build_data_full(nb, tmp_path):
    """In-memory модель сборки l06 с фигурами и interact из манифеста (как `_build_lesson`): layout/фигуры/hero те же,
    что в собранном сайте. Используется в детекторах VIS-193.06: на неизменённом ноутбуке `_vis193_06_problems` == []."""
    build = _mod('env_build_vis26_06_src', ROOT / 'env' / 'build.py')
    lesson = SimpleNamespace(id='x', slug='l06', number='06', notebook=NB06)
    env_dst = tmp_path / 'figs'
    figs = build._load_figures(lesson, nb, env_dst)
    inter = build._load_interact(lesson, env_dst)
    data = build.build_lesson_data(copy.deepcopy(nb), lesson, figures=figs, interact=inter)
    for c in data['cells']:
        cid = c.get('id')
        if cid in figs:
            recs = figs[cid]
            recs = recs if isinstance(recs, list) else [recs]
            c['figure_aspects'] = [r.pop('aspect', None) for r in recs]
            c['figure_min_fonts'] = [r.pop('min_font', None) for r in recs]
            c['figures'] = figs[cid]
        if cid in inter and c.get('type') == 'code':
            c['interact'] = inter[cid][0]
    return data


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


# ---------------------------------------------------------------- VIS-193.06: покрытие 06

def _vis193_06_problems(datas, manifest, m26):
    """Пакетная проверка колоды 06: мастер `_vis26_problems` + состав §3 + запрет служебных/тяжёлых заголовков и
    посторонних фигур/code в колоде."""
    d = datas['l06']
    problems = list(m26._vis26_problems(datas, manifest))
    if len(m26._blocks(d)) != 29:
        problems.append(f'TOC 06: блоков {len(m26._blocks(d))} != 29')
    if len(m26._required(d, 'l06')) != 25:
        problems.append(f'требуемых блоков 06: {len(m26._required(d, "l06"))} != 25')
    slides = (d.get('deck') or {}).get('slides') or []
    if len(slides) != 27:
        problems.append(f'слайдов 06: {len(slides)} != 27')
    if [s['title'] for s in slides] != TITLES:
        problems.append('титулы слайдов != §3')
    if [s['layout'] for s in slides] != LAYOUTS:
        problems.append('layouts слайдов != §3')
    if [s['section'] for s in slides] != SECTIONS:
        problems.append('sections слайдов != §3')
    if len({s['section'] for s in slides}) != 11:
        problems.append('уникальных секций != 11')
    if any(s.get('layout_error') for s in slides):
        problems.append('есть layout_error')
    by_i = {c['i']: c for c in d['cells']}
    deck_ids = {by_i[i].get('id') for s in slides for i in (s.get('cells') or []) if i in by_i}
    for cid in SERVICE_IDS:
        if cid in deck_ids:
            problems.append(f'служебная {cid} не должна входить в колоду 06')
    for cid in HEAVY_IDS:
        if cid in deck_ids:
            problems.append(f'тяжёлый заголовок {cid} не должен входить в колоду 06')
    fig_ids = sorted(by_i[i].get('id') for s in slides for i in (s.get('cells') or [])
                     if (by_i.get(i, {}).get('figures') or by_i.get(i, {}).get('interact')))
    if fig_ids != []:
        problems.append(f'фигурные/interact-ячейки в колоде 06 != []: {fig_ids}')
    code_ids = sorted(by_i[i].get('id') for s in slides for i in (s.get('cells') or [])
                      if by_i.get(i, {}).get('type') == 'code')
    if code_ids != []:
        problems.append(f'code-ячейки в колоде 06 != []: {code_ids}')
    for n, want in CARDS.items():
        if n >= len(slides):
            continue
        got = [by_i[i].get('id') for i in slides[n]['cells'] if i in by_i]
        if got != want:
            problems.append(f'слайд {n}: cells {got} != {want}')
    cov = m26._covered_map(d, 'l06')
    if [cov[t] for _, t in m26._required(d, 'l06')] != COVER_SLIDES:
        problems.append(f'покрытие 06 не совпадает с §2: {[cov[t] for _, t in m26._required(d, "l06")]}')
    if len(slides) == 27:
        if slides[0]['title'] != '06. Подбор уровня значимости и размера выборки теста':
            problems.append('титул 0 != H1')
        if slides[12]['cells'] != [next((c['i'] for c in d['cells'] if c.get('id') == 'vis26-06-prior-scenarios'), -1)]:
            problems.append('слайд 12 не ровно vis26-06-prior-scenarios')
        if slides[23]['cells'] != [next((c['i'] for c in d['cells'] if c.get('id') == 'b11-appendix'), -1)]:
            problems.append('слайд 23 не ровно b11-appendix')
        if slides[23]['layout'] != 'title':
            problems.append('слайд 23 не layout title')
        for n, cid in TITLE_NEW_SLIDES.items():
            want_i = next((c['i'] for c in d['cells'] if c.get('id') == cid), -1)
            if slides[n]['cells'] != [want_i]:
                problems.append(f'слайд {n} не ровно {cid}')
            if slides[n]['title'] != LEADS[cid]:
                problems.append(f'слайд {n}: title != bold-лид {cid}')
    return problems


def test_vis193_06_coverage_and_deck(built_site, tmp_path):
    """VIS-193.06: 06 — колода marked/draft=false, 27 слайдов §3 (2 title + 25 text + 0 columns + 0 hero), 11 секций,
    титул 0 == H1; TOC 29 блоков (25 требуемых + 4 служ.: i=1, 18, 22, 110), всего пунктов TOC 33 (H1 1 + H2 13 +
    H3 16 + H4 3), покрытие 25/25; слайд 12 = vis26-06-prior-scenarios,
    слайд 23 = b11-appendix (layout title); служебные и «тяжёлые» заголовки не в колоде; фигур/code в колоде нет;
    `_vis26_problems` и `_vis193_06_problems` пусты. Детекторы (in-memory пересборка с фигурами/кадрами манифеста —
    на неизменённом ноутбуке `_vis193_06_problems` == []): пропажа слайдов 1/11/17/21 ловится пакетной проверкой
    (мастер красный на 1/17/21; слайд 11 мастер не ловит — у слайда 12 тот же section, факт), переименование title/секции,
    ATX в новом md (TOC 30), метка служебной setup/тяжёлой l06-design-plane/c23, снятие метки KcBAScD7_CiB/alpha_half,
    перестановка нового md-слайда 12 — красные; перенос conclusion/design-plane в середину VIS-07-цепочки ловит
    VIS-07-слой (колода при этом не меняется — между ними только непомеченные ячейки, факт)."""
    m26 = _m26()
    _, manifest, datas = m26._env(built_site)
    d = datas['l06']
    assert d['deck']['split'] == 'marked' and d['deck']['draft'] is False
    slides = d['deck']['slides']
    assert len(slides) == 27
    assert [s['n'] for s in slides] == list(range(27))
    assert [s['title'] for s in slides] == TITLES
    assert [s['layout'] for s in slides] == LAYOUTS
    assert [s['section'] for s in slides] == SECTIONS
    assert Counter(s['layout'] for s in slides) == {'title': 2, 'text': 25}
    assert len({s['section'] for s in slides}) == 11
    assert slides[0]['title'] == '06. Подбор уровня значимости и размера выборки теста'
    assert not any(s.get('layout_error') for s in slides)
    blocks = m26._blocks(d)
    assert len(blocks) == 29
    # всего пунктов оглавления чтения 06 — 33 (H1 1 + H2 13 + H3 16 + H4 3): зеркало read.js из test_ENV40
    env40 = _mod('env40_for_vis26_06', TESTS / 'test_ENV40.py')
    toc = env40.toc_entries(d, None)
    assert len(toc) == 33 and Counter(e['level'] for e in toc) == {1: 1, 2: 13, 3: 16, 4: 3}, \
        (len(toc), dict(Counter(e['level'] for e in toc)))
    req = m26._required(d, 'l06')
    assert len(req) == 25
    service = sorted(b['text'] for b in blocks if m26._is_service(b['text'], 'l06'))
    assert service == sorted(['Библиотеки и общие параметры', 'Функция: длительность в полных неделях по своему логу',
                              'Проверьте себя', 'Источники'])
    bi = {b['i']: b['text'] for b in blocks}
    assert bi[1] == 'Библиотеки и общие параметры'
    assert bi[3] == 'Часть 1. MDE и длительность на своих данных (≈40 мин)'
    assert bi[18] == 'Функция: длительность в полных неделях по своему логу'
    assert bi[22] == 'Проверьте себя'
    assert bi[23] == 'Часть 2. ROI-оптимальный дизайн (≈50 мин)'
    assert bi[88] == 'Заключение' and bi[89] == 'Дизайн-плоскость n × MDE: где живёт ваш дизайн'
    assert bi[110] == 'Источники'
    cov = m26._covered_map(d, 'l06')
    assert [cov[t] for _, t in req] == COVER_SLIDES
    assert all(v is not None for v in cov.values())
    assert m26._vis26_problems(datas, manifest) == []
    assert _vis193_06_problems(datas, manifest, m26) == []
    for n in (1, 2, 3, 4, 5, 6):
        assert slides[n]['section'] == '06. Подбор уровня значимости и размера выборки теста', n
    assert slides[12]['section'] == 'Распределение ожидаемых эффектов'
    for n in (21, 22):
        assert slides[n]['section'] == 'Ограничения модели', n
    assert slides[23]['section'] == 'Приложение (факультатив): а что, если α = 0.5?'
    by_i = {c['i']: c for c in d['cells']}
    assert [by_i[i].get('id') for i in slides[0]['cells']] == ['0']
    assert [by_i[i].get('id') for i in slides[12]['cells']] == ['vis26-06-prior-scenarios']
    assert [by_i[i].get('id') for i in slides[23]['cells']] == ['b11-appendix']
    deck_ids = {by_i[i].get('id') for s in slides for i in s['cells']}
    for cid in SERVICE_IDS:
        assert cid not in deck_ids, cid
    for cid in HEAVY_IDS:
        assert cid not in deck_ids, cid
    for cid in HEADER_IDS:
        assert cid in deck_ids, cid
    for n, cid in TITLE_NEW_SLIDES.items():
        assert slides[n]['cells'] == [next(c['i'] for c in d['cells'] if c.get('id') == cid)], (n, cid)
        assert slides[n]['figures'] == 0 and slides[n]['layout'] == 'text', n
    for s in slides:
        assert s['figures'] == 0, s['n']
    # --- детекторы (in-memory пересборка с фигурами/кадрами; базовый прогон обязан быть зелёным)
    base_full = _build_data_full(_nb(), tmp_path)
    mut0 = copy.deepcopy(datas)
    mut0['l06'] = base_full
    assert _vis193_06_problems(mut0, manifest, m26) == [], \
        'in-memory модель с фигурами/кадрами не совпадает с собранной колодой 06 — детекторы ниже были бы вакуумными'
    assert [s['layout'] for s in base_full['deck']['slides']] == LAYOUTS
    for n in (1, 11, 17, 21):
        mut = copy.deepcopy(datas)
        mut['l06']['deck']['slides'].pop(n)
        # факт: у слайда 12 section «Распределение ожидаемых эффектов», поэтому мастер (покрытие по section/title)
        # считает блок покрытым и без слайда 11; композицию ловит пакетная проверка
        if n != 11:
            assert m26._vis26_problems(mut, manifest), f'пропажа слайда {n} 06 не поймана мастером'
        else:
            assert m26._vis26_problems(mut, manifest) == []
        assert _vis193_06_problems(mut, manifest, m26), f'пропажа слайда {n} 06 не поймана пакетной проверкой'
    mut = copy.deepcopy(datas)
    mut['l06']['deck']['slides'][1]['title'] = 'чужой титул'
    assert _vis193_06_problems(mut, manifest, m26), 'переименование title не поймано'
    mut = copy.deepcopy(datas)
    mut['l06']['deck']['slides'][1]['section'] = 'чужая секция'
    assert _vis193_06_problems(mut, manifest, m26), 'переименование section не поймано'
    # ATX в новом md → TOC 30 → красный
    nbm = copy.deepcopy(_nb())
    # VIS-30: only-ячейки чтению не видны — берём видимую markdown-ячейку вне колоды (без метки slideshow)
    c = next(x for x in nbm['cells'] if x.get('cell_type') == 'markdown'
             and not (x.get('metadata') or {}).get('slideshow')
             and not ''.join(x.get('source', [])).lstrip().startswith('#'))
    c['source'] = ['### Лишний блок\n', '\n'] + list(c['source'])
    data_m = _build_data_full(nbm, tmp_path)
    assert len(m26._blocks(data_m)) == 30, 'новый ATX не увеличил TOC 06 до 30'
    mut = copy.deepcopy(datas)
    mut['l06'] = data_m
    assert 'TOC 06: блоков 30 != 29' in _vis193_06_problems(mut, manifest, m26), \
        'новый H3 (TOC 30) у DONE 06 не пойман'
    # пометить служебную setup / тяжёлую l06-design-plane / c23 → красный
    for cid in ('setup', 'l06-design-plane', 'PLDkBUOUP0_y'):
        nbm = copy.deepcopy(_nb())
        _by_id(nbm['cells'], cid).setdefault('metadata', {})['slideshow'] = {'slide_type': 'slide'}
        data_m = _build_data_full(nbm, tmp_path)
        assert len(data_m['deck']['slides']) == 28, len(data_m['deck']['slides'])
        mut = copy.deepcopy(datas)
        mut['l06'] = data_m
        assert _vis193_06_problems(mut, manifest, m26), f'метка {cid} 06 не поймана'
    # снять slide с KcBAScD7_CiB / alpha_half → покрытие потеряно
    for cid in ('KcBAScD7_CiB', 'alpha_half'):
        nbm = copy.deepcopy(_nb())
        _by_id(nbm['cells'], cid)['metadata'].pop('slideshow', None)
        data_m = _build_data_full(nbm, tmp_path)
        assert len(data_m['deck']['slides']) == 26, len(data_m['deck']['slides'])
        mut = copy.deepcopy(datas)
        mut['l06'] = data_m
        assert _vis193_06_problems(mut, manifest, m26), f'снятие slide с {cid} не поймано'
    # переставить новый md-слайд 12 в другую позицию → красный
    nbm = copy.deepcopy(_nb())
    cs = nbm['cells']
    i = next(k for k, c in enumerate(cs) if _cell_id(c) == 'vis26-06-prior-scenarios')
    cell = cs.pop(i)
    j = next(k for k, c in enumerate(cs) if _cell_id(c) == 'alpha_half')
    cs.insert(j + 1, cell)
    data_m = _build_data_full(nbm, tmp_path)
    mut = copy.deepcopy(datas)
    mut['l06'] = data_m
    assert _vis193_06_problems(mut, manifest, m26), 'перестановка vis26-06-prior-scenarios не поймана'
    # заменить якоря conclusion/design-plane на середину VIS-07-цепочки → VIS-07-цепочка разорвана, проверка красная
    nbm = copy.deepcopy(_nb())
    cs = nbm['cells']
    ids = [c.get('metadata', {}).get('id') or c.get('id') for c in cs]
    conc = cs.pop(ids.index('vis26-06-conclusion'))
    cs.insert(ids.index('Mm4jFhn1RXHT') + 1, conc)
    ids2 = [c.get('metadata', {}).get('id') or c.get('id') for c in cs]
    dp = cs.pop(ids2.index('vis26-06-design-plane'))
    cs.insert(ids2.index('l06-design-plane-intro') + 1, dp)
    ids3 = [c.get('metadata', {}).get('id') or c.get('id') for c in cs]
    assert ids3[ids3.index('Mm4jFhn1RXHT') + 1] != 'l06-design-plane-intro', 'VIS-07-цепочка не разорвана мутантом'
    data_m = _build_data_full(nbm, tmp_path)
    mut = copy.deepcopy(datas)
    mut['l06'] = data_m
    # факт: conclusion и design-plane — единственные slide-метки в этом отрезке, их относительный порядок в колоде не
    # изменился (между ними только непомеченные ячейки VIS-07), поэтому колода та же; цепочку ловит VIS-07-слой
    assert _vis193_06_problems(mut, manifest, m26) == []
    ai_chain = _mod('ai_vis26_06_chain', TESTS / 'test_AI_core_untouched.py')
    assert ai_chain._pinned_vis07_new_cell_errors('t', '06', nbm, ai_chain._pinned_vis07_new_cells('06')), \
        'перенос conclusion/design-plane в VIS-07-цепочку не пойман слоем VIS-07'


# ---------------------------------------------------------------- VIS-194.06: тексты, численность, фигуры

def _vis194_06_problems(nb, build):
    problems = []
    cells = nb['cells']
    if len(cells) != 111:
        problems.append(f'ячеек {len(cells)} != 111')
    ids = [_cell_id(c) for c in cells if _cell_id(c)]
    if len(ids) != 111 or len(set(ids)) != 111:
        problems.append(f'id {len(ids)}/{len(set(ids))} != 111 уникальных')
    base = _base_cells(nb)
    if len(base) != 86:
        problems.append(f'базовых ячеек {len(base)} != 86')
    marked = [c for c in cells if (c.get('metadata') or {}).get('slideshow')]
    if len(marked) != 43:
        problems.append(f'меток {len(marked)} != 43')
    kinds = Counter((c.get('metadata') or {})['slideshow'].get('slide_type') for c in marked)
    if dict(kinds) != {'slide': 27, 'fragment': 16}:
        problems.append(f'метки {dict(kinds)} != 27 slide + 16 fragment')
    new_cells = [c for c in cells if _cell_id(c) in NEW_MD]
    if len(new_cells) != 25:
        problems.append(f'новых md-ячеек {len(new_cells)} != 25')
    marked_base = [c for c in marked if _cell_id(c) not in NEW_MD]
    if len(marked_base) != 18:
        problems.append(f'помеченных существующих {len(marked_base)} != 18')
    for cid, kind in OLD_MARKS.items():
        c = _by_id(cells, cid)
        if c is None or (c.get('metadata') or {}).get('slideshow') != {'slide_type': kind}:
            problems.append(f'{cid}: метка существующей ячейки != {kind}')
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
    if len(NUM_SOURCES) != 87:
        problems.append(f'NUM_SOURCES: токенов {len(NUM_SOURCES)} != 87')
    for tok, idx in NUM_SOURCES.items():
        if _num_norm(tok) not in _base_text(idx, nb):
            problems.append(f'число {tok!r} не подтверждено источником c{idx}')
        if tok not in toks:
            problems.append(f'токен {tok!r} из NUM_SOURCES не встречается в тезисах')
    extra = sorted(toks - set(NUM_SOURCES) - EXCLUDED_TOKENS)
    if extra:
        problems.append(f'числовые токены без источника: {extra}')
    asym = _src(_by_id(cells, 'vis26-06-asymmetry'))
    for w in ('0.356', '0.183', '0.180', '0.028'):
        if w not in asym:
            problems.append(f'vis26-06-asymmetry: нет «{w}»')
    if set(NUM_SOURCES.values()) != {3, 5, 8, 10, 12, 14, 15, 17, 18, 28, 30, 35, 47, 48, 53, 57, 68, 70, 77, 80, 82}:
        problems.append(f'набор источников NUM_SOURCES изменён: {sorted(set(NUM_SOURCES.values()))}')
    return problems


def _manifest_06_problems(cur, old):
    """Манифест l06 после перевыгонки: только sha/cache + тайминги interact; содержимое (figures, имена, sha,
    tool/requirements/docker) == PKG_BASE; переименований нет."""
    problems = []
    if len(cur['figures']) != 8 or len(cur['interact']) != 2:
        problems.append(f'l06: figures/interact {len(cur.get("figures", []))}/{len(cur.get("interact", []))} != 8/2')
        return problems
    if cur['tool_sha256'] != old['tool_sha256'] or cur['tool_sha256'] != TOOL_SHA:
        problems.append('l06: tool_sha256 изменился')
    for k in ('requirements_sha256', 'docker_image_id'):
        if cur[k] != old[k]:
            problems.append(f'l06: {k} изменился')
    if cur['figures'] != old['figures']:
        problems.append('l06: figures изменились (переименований/новых фигур быть не должно)')
    if _strip_t(cur['interact']) != _strip_t(old['interact']):
        problems.append('l06: interact изменились сверх таймингов')
    if sorted(_man_files(cur)) != sorted(_man_files(old)):
        problems.append('l06: набор имён файлов изменился')
    return problems


def test_194_06_texts_composition_figures(built_site):
    """VIS-194.06: 27 слайдов §3 (title/layout/tc/frag/cells/figs/section; hero == []); 111 ячеек, 111 id, 43 метки
    (27 slide + 16 fragment; 18 существующих + 25 новых md), 86 + 25; 25 тезисов == §4 (sha/tc/bold-лид/без ATX/
    пункты 2–5/якорь after); NUM_SOURCES 87 токенов подтверждены source+outputs базовых ячеек, лишних нет; новых фигур
    нет (манифест l06: 8 figures / 2 interact, содержимое == PKG_BASE, переименований нет); 16 static SVG + 78 файлов
    interact + numbers.md + report + baseline + preview байт-в-байт PKG_BASE. Детекторы: подмена числа/тезиса, удаление
    пункта, 6 пунктов, ATX, лишняя/снятая метка, сдвинутый якорь, чужая sha — красные."""
    m26 = _m26()
    viz = _mod('viz_vis26_06_194', TESTS / 'test_VIZ_figures.py')
    _, _manifest, datas = m26._env(built_site)
    d = datas['l06']
    slides = d['deck']['slides']
    by_i = {c['i']: c for c in d['cells']}
    assert len(slides) == 27
    assert [s['text_chars'] for s in slides] == TC
    assert [s['fragments'] for s in slides] == FRAGMENTS
    assert [s['figures'] for s in slides] == FIGS
    assert [s['title'] for s in slides] == TITLES
    assert [s['layout'] for s in slides] == LAYOUTS
    assert [s['section'] for s in slides] == SECTIONS
    assert len(d['cells']) == 111
    for n, ids_ in CARDS.items():
        got = [by_i[i].get('id') for i in slides[n]['cells']]
        assert got == ids_, (n, got)
    heroes = [(s['n'], next(by_i[i]['id'] for i in s['cells'] if by_i[i].get('figures')))
              for s in slides if s['layout'] == 'hero']
    assert heroes == []
    build = _mod('env_build_vis26_06_194', ROOT / 'env' / 'build.py')
    for s in slides:
        md = [by_i[i].get('source') or '' for i in s['cells'] if by_i[i].get('type') == 'markdown']
        assert sum(build._text_chars(x) for x in md) == s['text_chars'], s['n']
    nb = _nb()
    got = _vis194_06_problems(nb, build)
    assert got == [], got[:12]
    man = json.loads((FIG / 'l06' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l06/manifest.json').decode('utf-8'))
    assert _manifest_06_problems(man, base_man) == [], _manifest_06_problems(man, base_man)[:5]
    assert sorted(f['cell'] for f in man['figures']) == sorted(f['cell'] for f in base_man['figures'])
    for f in man['figures']:
        assert f['cell'] not in NEW_MD
        for side_key in ('light', 'dark'):
            rel = f'figures/l06/{f[side_key]}'
            cur_b = (ROOT / rel).read_bytes()
            assert hashlib.sha256(cur_b).hexdigest() == f[f'{side_key}_sha256'], rel
            assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    for e in man['interact']:
        for name, sha in build._interact_files(e):
            rel = f'figures/l06/{name}'
            cur_b = (ROOT / rel).read_bytes()
            assert hashlib.sha256(cur_b).hexdigest() == sha, rel
            assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    assert (ROOT / 'figures/l06/numbers.md').read_bytes() == \
        _git_bytes(PKG_BASE, 'figures/l06/numbers.md'), 'figures/l06/numbers.md: не байт-в-байт PKG_BASE'
    # VIS-23/VIS-24: baseline пересобран штатно (after VIS-23 → VIS-24); закреплён sha факта
    assert hashlib.sha256((ROOT / 'tests/fixtures/viz-figures-baseline.json').read_bytes()).hexdigest() == \
        'b4bd6b8c638b79b4baf894ef0d85021537e1bd4997c899a3f71461a76460f07f'
    assert hashlib.sha256((ROOT / 'reports' / 'viz-figures.json').read_bytes()).hexdigest() == REPORT_SHA
    assert hashlib.sha256((ROOT / 'figures' / 'viz' / 'preview.html').read_bytes()).hexdigest() == PREVIEW_SHA
    report = json.loads((ROOT / 'reports' / 'viz-figures.json').read_text(encoding='utf-8'))
    assert report['fingerprint'] == REPORT_FP == _viz_fp(viz)
    assert report['totals'] == {'lessons_with_figures': 23, 'static_figures': 212, 'static_svg': 206,
                                'static_png_heavy': 6, 'interact_sets': 35, 'interact_frames_svg': 400,
                                'interact_ref_svg': 25, 'svg_files': 1262}, report['totals']
    assert (report.get('violations') or {}).get('aspect_non_d3') == {'static': 140, 'interact': 375}
    # --- детекторы
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-06-duration')
    c['source'] = [x.replace('71 158', '71 159') for x in c['source']]
    assert c['source'] != _by_id(nb['cells'], 'vis26-06-duration')['source']
    assert _vis194_06_problems(mut, build), 'подмена числа тезиса не поймана'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-06-users')
    c['source'] = c['source'][:3] + c['source'][4:]
    assert _vis194_06_problems(mut, build), 'удаление пункта не поймано'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-06-weeks')
    c['source'] = c['source'][:-1] + ['- шестой пункт\n', c['source'][-1]]
    assert _vis194_06_problems(mut, build), '6 пунктов (>5) не поймано'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-06-part1')
    c['source'] = ['### Зачем\n', '\n'] + list(c['source'])
    assert _vis194_06_problems(mut, build), 'ATX-заголовок в новой md не пойман'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'setup').setdefault('metadata', {})['slideshow'] = {'slide_type': 'slide'}
    assert _vis194_06_problems(mut, build), 'лишняя метка (setup) не поймана'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'KcBAScD7_CiB')['metadata'].pop('slideshow', None)
    assert _vis194_06_problems(mut, build), 'снятая метка (KcBAScD7_CiB) не поймана'
    mut = copy.deepcopy(nb)
    cs = mut['cells']
    i = next(k for k, c in enumerate(cs) if _cell_id(c) == 'vis26-06-part1')
    cs[i], cs[i + 1] = cs[i + 1], cs[i]
    assert _vis194_06_problems(mut, build), 'сдвиг якоря vis26-06-part1 не пойман'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'vis26-06-part1')['metadata']['id'] = 'vis26-06-p'
    assert _vis194_06_problems(mut, build), 'подмена id не поймана'


# ---------------------------------------------------------------- VIS-194.06 (Chrome): замер 06

@pytest.fixture(scope='module')
def facts26_06(built_site):
    """Chrome-замер 06 (27 слайдов, 1280×900): факты страницы `_PAGE_JS` test_VIS19 (как facts26_05)."""
    v19 = _mod('vis19_for_vis26_06', TESTS / 'test_VIS19.py')
    env26 = pytest.importorskip('test_ENV26')
    if not env26._find_browser():
        pytest.skip('нет headless-браузера')
    env_dir, _manifest, _datas = _m26()._env(built_site)
    facts = {}
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            for n in range(27):
                v19._open_slide(env26, cdp, origin, 'l06', n)
                facts[str(n)] = env26._evaluate(cdp, v19._PAGE_JS)
    out = ROOT / 'site_out' / 'vis26-06-shots'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'tester-browser-facts.json').write_text(json.dumps(facts, ensure_ascii=False), encoding='utf-8')
    return facts


def test_vis194_06_browser_fill_overflow(built_site, facts26_06):
    """VIS-194.06 (Chrome 27 слайдов, 1280×900): порог fill.min_ratio = 0,5 не понижен; fill < 0,5 у не-title —
    ровно FILL_DEBT_06 (13 слайдов, минимум 0.302 на слайде 3); авто-ужатие ровно SHRUNK_OK_06 {0: '24px'}
    (title 40px); переполнений/горизонтального скролла нет (`_page_contract_problems` == []); minNonScript = 20;
    bodyClientWidth = 1824; точки 27, «N / 27», block-label == section; hero нет; пилотные реестры 02/16 не расширены."""
    tokens = json.loads((ROOT / 'design' / 'tokens.json').read_text(encoding='utf-8'))
    assert tokens['slide']['fill']['min_ratio'] == 0.5, 'порог fill.min_ratio понижен'
    v19 = _mod('vis19_for_vis26_06_det', TESTS / 'test_VIS19.py')
    facts = facts26_06
    assert len(facts) == 27, len(facts)
    assert Counter(f['layout'] for f in facts.values()) == {'title': 2, 'text': 25}
    assert v19._page_contract_problems({'l06': facts}, tokens, tokens['slide']['font']['min']) == []
    got_fill = {int(k) for k, f in facts.items()
                if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
    assert got_fill == set(FILL_DEBT_06), sorted(got_fill)
    fills = {int(k): f['fill'] for k, f in facts.items() if f['layout'] != 'title'}
    assert round(min(fills.values()), 3) == FILL_MIN_06, min(fills.values())
    assert {k for k, v in fills.items() if round(v, 3) == FILL_MIN_06} == set(FILL_MIN_SLIDES_06)
    shrunk = {int(k): f['bodyVar'] for k, f in facts.items() if f['bodyVar'] != '32px'}
    assert shrunk == SHRUNK_OK_06, shrunk
    for k in SHRUNK_OK_06:
        assert facts[str(k)]['titleVar'] == SHRUNK_TITLE_06[k], k
    assert {f['bodyVar'] for f in facts.values()} == {'32px', '24px'}
    assert {f['titleVar'] for f in facts.values()} == {'48px', '40px'}
    assert min(f['minNonScript'] for f in facts.values()) == 20
    assert {f['bodyClientWidth'] for f in facts.values()} == {1824}
    _env_dir, _manifest, datas = _m26()._env(built_site)
    for n in range(27):
        f = facts[str(n)]
        assert f['dots'] == 27 and f['numText'] == f'{n + 1} / 27', (n, f.get('dots'), f.get('numText'))
        assert f['blockText'] == datas['l06']['deck']['slides'][n]['section'], n
    assert sum(1 for f in facts.values() if f['layout'] == 'hero') == 0
    # пилотные реестры 02/16 не расширены
    assert set(v19.FILL_BASELINE) == {'l02', 'l16'} and set(v19.SHRUNK_OK) == {'l02', 'l16'}
    assert set(v19.FIGURE_TEXT_DEBT) == {'l02', 'l16'}
    # детекторы: рост долга, новое сжатие, переполнение — красные
    mut = copy.deepcopy(facts)
    mut['6']['fill'] = 0.49       # слайд 6 (text) вне FILL_DEBT_06 — рост долга
    grown = {int(k) for k, f in mut.items()
             if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
    assert grown != set(FILL_DEBT_06), 'рост fill-долга вне FILL_DEBT_06 не пойман'
    mut = copy.deepcopy(facts)
    mut['6']['bodyVar'] = '28px'
    assert {int(k): f['bodyVar'] for k, f in mut.items() if f['bodyVar'] != '32px'} != SHRUNK_OK_06, \
        'новое сжатие не поймано'
    mut = copy.deepcopy(facts)
    mut['6']['indicator'] = True
    assert v19._page_contract_problems({'l06': mut}, tokens, tokens['slide']['font']['min']), \
        'переполнение слайда не поймано'


# ---------------------------------------------------------------- VIS-195.06: производство 06

def _vis195_06_problems(nb, ai):
    problems = []
    cells = nb['cells']
    ids = [_cell_id(c) for c in cells if _cell_id(c)]
    if len(cells) != 111 or len(ids) != 111 or len(set(ids)) != 111:
        problems.append(f'ячеек/id {len(cells)}/{len(ids)}/{len(set(ids))} != 111/111/111')
    base = _base_cells(nb)
    if len(base) != 86:
        problems.append(f'базовых ячеек {len(base)} != 86')
    marked = [c for c in cells if (c.get('metadata') or {}).get('slideshow')]
    if len(marked) != 43:
        problems.append(f'меток {len(marked)} != 43')
    if Counter((c.get('metadata') or {})['slideshow'].get('slide_type') for c in marked) != {'slide': 27, 'fragment': 16}:
        problems.append('метки не 27 slide + 16 fragment')
    for cid, kind in OLD_MARKS.items():
        c = _by_id(cells, cid)
        if c is None or (c.get('metadata') or {}).get('slideshow') != {'slide_type': kind}:
            problems.append(f'{cid}: метка != {kind}')
    ins = {cid for _, cid in ai.PINNED_EDITS_VIS26['new']}
    if not set(NEW_MD) <= ins or not ins <= set(ai.INSERTED_CELL_IDS):
        problems.append('новые id VIS-26 (06) не в INSERTED_CELL_IDS')
    if ai.VIS26_KEYS != ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17']:
        problems.append(f'VIS26_KEYS {ai.VIS26_KEYS} != [01, 16, 03, 04, 05, 06]')
    if len(ai.PINNED_EDITS_VIS26['marks']) != 191 or len(ai.PINNED_EDITS_VIS26['new']) != 303 \
            or ai.PINNED_EDITS_VIS26['cells'] != {}:
        problems.append('слой VIS-26 не 0 cells / 118 marks / 151 new')
    if {k for k, _ in ai.PINNED_EDITS_VIS26['marks']} != {'01', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'}:
        problems.append('marks VIS-26 должны быть у 01, 03, 04, 05 и 06')
    if {k for k, _ in ai.PINNED_EDITS_VIS26['new']} != {'01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'}:
        problems.append('new VIS-26 должны быть у 01, 16, 03, 04, 05 и 06')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['marks'].items() if k == '06') != 18:
        problems.append('меток 06 в слое != 18')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['new'].items() if k == '06') != 25:
        problems.append('новых 06 в слое != 25')
    marks_by = Counter(k for k, _ in ai.PINNED_EDITS_VIS26['marks'])
    if dict(marks_by) != {'01': 24, '03': 21, '04': 13, '05': 19, '06': 18, '07': 14, '08': 9, '09': 9, '10': 11, '11': 5, '12': 8, '13': 10, '14': 11, '15': 8, '17': 11}:
        problems.append(f'слой VIS-26: marks по занятиям {dict(marks_by)} != 24+21+13+19+18+14+9')
    new_by = Counter(k for k, _ in ai.PINNED_EDITS_VIS26['new'])
    if dict(new_by) != {'01': 28, '16': 2, '03': 25, '04': 22, '05': 21, '06': 25, '07': 19, '08': 30, '09': 9, '10': 14, '11': 15, '12': 9, '13': 17, '14': 18, '15': 17, '17': 32}:
        problems.append(f'слой VIS-26: new по занятиям {dict(new_by)} != 28/2/25/22/21/25/19/9')
    types_by = Counter(r['cell_type'] for r in ai.PINNED_EDITS_VIS26['new'].values())
    if dict(types_by) != {'markdown': 300, 'code': 3}:
        problems.append(f'слой VIS-26: new по типам {dict(types_by)} != 148 markdown + 3 code')
    if ai._pinned_vis26_layer_errors(ai.resolve_base()) != []:
        problems.append(f'слой VIS-26 красный: {ai._pinned_vis26_layer_errors(ai.resolve_base())[:3]}')
    if ai._pinned_vis26_new_cell_errors('t', '06', nb, ai._pinned_vis26_new_cells('06')) != []:
        problems.append('новые ячейки 06 не проходят _pinned_vis26_new_cell_errors')
    if ai.core_files_errors(ai.resolve_base(), ROOT, keys=['06']) != []:
        problems.append('core_files_errors(06) != []')
    for cid in NEW_MD:
        rec = ai.PINNED_EDITS_VIS26['new'].get(('06', cid))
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
        rec = ai.PINNED_EDITS_VIS26['marks'].get(('06', rid))
        if rec is None or rec.get('slideshow') != {'slide_type': kind}:
            problems.append(f'{rid}: метка слоя VIS-26 не {kind}')
    return problems


def test_vis195_06_production(built_site):
    """VIS-195.06: 111 ячеек, 111 id, 43 метки (27 slide + 16 fragment; 18 существующих + 25 новых md); слой
    VIS-26: keys ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'], cells {}, marks 95 (24 у 01 + 21 у 03 + 13 у 04 + 19 у 05 +
    18 у 06), new 123 (120 md + 3 code), `_pinned_vis26_layer_errors` == [], `core_files_errors(06)` == []; манифест l06:
    8 figures / 2 interact, `_verify_lesson` == [], notebook_sha256 == sha ноутбука (новый != PKG_BASE), cache_key
    сходится (новый), tool/requirements/docker прежние; 16 static SVG + 78 файлов interact + numbers.md + report +
    baseline + preview байт-в-байт PKG_BASE; ADR 0047 рев. 22, 0034 рев. 16, 0048 + VIS-26 пакет 6; отчёт
    212/206/6/35/400/25/1262, aspect 140/375; allowlist 478; tests/README обновлён. Детекторы: подмена sha
    тезиса/манифеста/ревизии — красные."""
    import _facts
    import allowlist_registry as reg
    ai = _mod('ai_vis26_06', TESTS / 'test_AI_core_untouched.py')
    figbuild = _mod('fig_build_vis26_06', FIG / 'build.py')
    viz = _mod('viz_vis26_06', TESTS / 'test_VIZ_figures.py')
    nb = _nb()
    base = _base_nb()
    got = _vis195_06_problems(nb, ai)
    assert got == [], got[:12]
    cur_old = _base_cells(nb)
    assert len(cur_old) == 86 and len(base['cells']) == 86
    for i, (b, h) in enumerate(zip(base['cells'], cur_old)):
        for k in ('cell_type', 'source', 'outputs', 'execution_count', 'id'):
            assert b.get(k) == h.get(k), (i, k)
        assert _cell_id(b) == _cell_id(h), i
        bm = dict(b.get('metadata') or {})
        hm = dict(h.get('metadata') or {})
        sw = hm.pop('slideshow', None)
        assert bm == hm, (i, 'metadata сверх slideshow')
        want = OLD_MARKS.get(_cell_id(b))
        if want is not None:
            assert sw == {'slide_type': want}, (i, _cell_id(b), sw, want)
        else:
            assert sw is None, (i, 'лишняя метка', _cell_id(b))
    assert ai.core_files_errors(ai.resolve_base(), ROOT, keys=['01', '03', '04', '05', '06']) == []
    assert len(ai.PINNED_EDITS_VIS09C) == 39 and len(ai.PINNED_EDITS_VIS09F['cells']) == 19 \
        and len(ai.PINNED_EDITS_VIS09F['new']) == 2 and len(ai.PINNED_EDITS_VIS08A['cells']) == 46 \
        and len(ai.PINNED_EDITS_VIS08A['deleted']) == 4 and len(ai.PINNED_EDITS_VIS08A['files']) == 18 \
        and len(ai.PINNED_EDITS_VIS20['cells']) == 14 and len(ai.PINNED_EDITS_VIS20['new']) == 9 \
        and len(ai.PINNED_EDITS_VIS22['cells']) == 12 and len(ai.PINNED_EDITS_VIS17) == 1 \
        and ai.PINNED_EDITS_VIS25['cells'] == {} and len(ai.PINNED_EDITS_VIS25['marks']) == 16 \
        and len(ai.PINNED_EDITS_VIS25['new']) == 22 and len(ai.PINNED_EDITS_VIS07) == 8
    assert len(ai.PINNED_EDITS_VIS30['cells']) == 24 and len(ai.PINNED_EDITS_VIS30['marks']) == 24 \
        and len(ai.PINNED_EDITS_VIS30['new']) == 23
    man = json.loads((FIG / 'l06' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l06/manifest.json').decode('utf-8'))
    assert _manifest_06_problems(man, base_man) == [], _manifest_06_problems(man, base_man)[:5]
    assert man['tool_sha256'] == TOOL_SHA and man['tool_sha256'] == _facts.tool_sha()
    nb_sha = hashlib.sha256(NB06.read_bytes()).hexdigest()
    assert nb_sha != OLD_SHA06 and man['notebook_sha256'] == nb_sha
    assert man['requirements_sha256'] == base_man['requirements_sha256']
    assert man['docker_image_id'] == base_man['docker_image_id']
    key = figbuild._cache_key(man['notebook_sha256'], man['requirements_sha256'], man['tool_sha256'],
                              man['docker_image_id'])
    assert man['cache_key'] == key and man['cache_key'] != base_man['cache_key'] == OLD_CACHE06
    assert figbuild._manifest_ok(FIG / 'l06' / 'manifest.json', key)
    assert figbuild._verify_lesson('l06', figbuild._find_lesson('l06'), FIG / 'l06') == []
    diff = sorted(k for k in set(man) | set(base_man) if man.get(k) != base_man.get(k))
    assert {'cache_key', 'notebook_sha256'} <= set(diff) <= {'cache_key', 'notebook_sha256', 'interact'}, diff
    for side_key in ('light', 'dark'):
        for f in man['figures']:
            rel = f'figures/l06/{f[side_key]}'
            cur_b = (ROOT / rel).read_bytes()
            assert hashlib.sha256(cur_b).hexdigest() == f[f'{side_key}_sha256'], rel
            assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    for e in man['interact']:
        for name, sha in figbuild._interact_files(e):
            rel = f'figures/l06/{name}'
            cur_b = (ROOT / rel).read_bytes()
            assert hashlib.sha256(cur_b).hexdigest() == sha, rel
            assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    assert (ROOT / 'figures/l06/numbers.md').read_bytes() == \
        _git_bytes(PKG_BASE, 'figures/l06/numbers.md'), 'figures/l06/numbers.md: не байт-в-байт PKG_BASE'
    # VIS-23/VIS-24: baseline пересобран штатно (after VIS-23 → VIS-24); закреплён sha факта
    assert hashlib.sha256((ROOT / 'tests/fixtures/viz-figures-baseline.json').read_bytes()).hexdigest() == \
        'b4bd6b8c638b79b4baf894ef0d85021537e1bd4997c899a3f71461a76460f07f'
    assert hashlib.sha256((ROOT / 'reports' / 'viz-figures.json').read_bytes()).hexdigest() == REPORT_SHA
    assert hashlib.sha256((ROOT / 'figures' / 'viz' / 'preview.html').read_bytes()).hexdigest() == PREVIEW_SHA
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
    for tok in ('VIS-26, пакет 5', '26 слайдов', '103 ячейки', '40 меток', '21 новый md', '514',
                '173/289/33/19', 'героев 19', 'VIS-26, пакет 6', '27 слайдов', '111 ячеек', '43 метки',
                '25 новых md', '509', '161/297/32/19', 'VIS-26 marks 95 / new 123'):
        assert tok in d8, f'ADR 0047 D8: нет «{tok}»'
    d31 = adr34.split('### D3.1', 1)[1].split('### D4', 1)[0]
    for tok in ('VIS-26, пакет 5', '514', '173/289/33/19', '103 ячейки', '40 меток', '21 новый md',
                'VIS-26, пакет 6', '27 слайдов', '111 ячеек', '43 метки', '25 новых md', '509', '161/297/32/19',
                '11 секций', 'H1 + 10 H2'):
        assert tok in d31, f'ADR 0034 D3.1: нет «{tok}»'
    for tok in ('VIS-26, пакет 6', 'VIS-193.06', 'VIS-196.06', 'FILL_DEBT_06', '27 слайдов', '111 ячеек',
                'SHRUNK_OK_06', '161/297/32/19'):
        assert tok in adr48, f'ADR 0048: нет «{tok}»'
    env01 = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    assert reg.registry_problems(env01) == [] and reg.block_problems(env01, 'VIS-26') == []
    assert len(reg.flatten(reg.BLOCKS)) == 509   # VIS-21: +4 rx (блок VIS-21 перед VIS-18)
    readme = (TESTS / 'README.md').read_text(encoding='utf-8')
    assert 'test_VIS26_06.py' in readme and 'VIS-26, пакет 6' in readme
    # --- детекторы
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-06-weeks')
    c['source'] = [x.replace('1.45', '1.46') for x in c['source']]
    assert _vis195_06_problems(mut, ai), 'подмена sha нового тезиса (06) не поймана'
    ai2 = _mod('ai_vis26_06_b', TESTS / 'test_AI_core_untouched.py')
    ai2.PINNED_EDITS_VIS26['new'][('06', 'vis26-06-part1')]['sha256'] = '0' * 64
    assert ai2._pinned_vis26_layer_errors(ai2.resolve_base()), 'подмена sha записи VIS-26 (06) не поймана'
    ai3 = _mod('ai_vis26_06_c', TESTS / 'test_AI_core_untouched.py')
    ai3.INSERTED_CELL_IDS = frozenset(x for x in ai3.INSERTED_CELL_IDS if x != 'vis26-06-part1')
    assert ai3._pinned_vis26_layer_errors(ai3.resolve_base()), 'удаление id 06 из INSERTED_CELL_IDS не поймано'
    bad = copy.deepcopy(man)
    bad['notebook_sha256'] = '0' * 64
    assert bad['cache_key'] != figbuild._cache_key(bad['notebook_sha256'], bad['requirements_sha256'],
                                                   bad['tool_sha256'], bad['docker_image_id']), \
        'подмена notebook_sha256 манифеста l06 не поймана'
    tmp = ROOT / 'site_out' / 'vis26-06-shots' / 'tmp'
    tmp.mkdir(parents=True, exist_ok=True)
    p = tmp / 'manifest-bad.json'
    p.write_text(json.dumps(bad), encoding='utf-8')
    assert not figbuild._manifest_ok(p, bad.get('cache_key') or ''), 'подмена notebook_sha256 манифеста не поймана'
    bad = copy.deepcopy(man)
    bad['cache_key'] = '0' * 64
    assert not figbuild._manifest_ok(FIG / 'l06' / 'manifest.json', bad['cache_key']), 'STALE cache_key не пойман'
    assert _facts.adr_revision_of(adr47.replace('ревизия 34', 'ревизия 26', 1)) == 26
    assert _facts.adr_revision_of(adr34.replace('ревизия 27', 'ревизия 19', 1)) == 19


# ---------------------------------------------------------------- VIS-196.06: границы 06

REBASE_NODES_06 = [
    'tests/test_VIS26_08.py', 'tests/test_VIS26_11.py', 'tests/test_VIS136.py',
    'tests/test_AI_core_untouched.py', 'tests/test_VIS26.py', 'tests/test_VIS26_01.py', 'tests/test_VIS26_16.py',
    'tests/test_VIS26_03.py', 'tests/test_VIS26_04.py', 'tests/test_VIS26_05.py', 'tests/test_VIS26_06.py',
    'tests/test_VIS09b.py', 'tests/test_VIS09c.py', 'tests/test_VIS09e.py', 'tests/test_VIS09f.py',
    'tests/test_VIS11.py', 'tests/test_VIS16.py', 'tests/test_VIS17.py', 'tests/test_VIS18.py',
    'tests/test_VIS19.py', 'tests/test_VIS20.py', 'tests/test_VIS22.py', 'tests/test_VIS25.py',
    'tests/test_VIS27.py', 'tests/test_VIS28.py', 'tests/test_VIS08a.py', 'tests/test_VIS07.py',
    'tests/README.md',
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
    r'^1\. Дизайн и анализ экспериментов/06\. [^/]+/lecture\.ipynb$',
    r'^figures/l06/manifest\.json$',
    r'^specs/VIS-26-06\.md$',
    r'^docs/decisions/(0047-visual-language|0034-lecture-environment|0048-slide-rules)\.md$',
    r'^1\. Дизайн и анализ экспериментов/15\.[^/]+/lecture\.ipynb$',
    r'^figures/l15/manifest\.json$',
    r'^specs/VIS-26-15\.md$', r'^tests/test_VIS26_15\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-15\.md$', r'^reports/cycles/VIS-26-15-round-\d+\.json$',
    r'^tests/(test_VIS26(_01|_16|_03|_04|_05|_06)?|test_AI_core_untouched|test_VIS07|test_VIS17|test_VIS16|'
    r'test_VIS09b|test_VIS09c|test_VIS09e|test_VIS09f|test_VIS11|test_VIS13|test_VIS18|test_VIS19|test_VIS20|'
    r'test_VIS22|test_VIS25|test_VIS27|test_VIS28|test_VIS08a)\.py$',
    # VIS-26, пакет 6, уточнение формана b1e20cc: узкая ратификация ALLOWED_06 += 6 токенов (пробельные тысячи)
    r'^tests/test_ENV09\.py$',
    r'^tests/README\.md$',
    r'^reports/(coder|tester|reviewer)-VIS-26-06\.md$',
    r'^reports/cycles/VIS-26-06-round-\d+\.json$',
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


def test_vis196_06_boundaries(built_site):
    """VIS-196.06: дифф от PKG_BASE ('18b6ccb') ⊆ разрешённых путей §8; ноутбуки других занятий и практики равны
    PKG_BASE; существующие 86 ячеек 06 (cell_type/source/outputs/execution_count/id) байт-в-байт, metadata байт-в-байт
    кроме slideshow у 18 (все slide), прочих меток нет; 25 новых md — ровно {cell_type, metadata{id, slideshow}, source}
    без top-level id; 5 VIS-07 ячеек 06 байт-в-байт и строго цепочкой; TOC 29, чтение 32, ENV-06 группа 06 — 1/2
    ([70,71] = O4avEBYmF7et, Gc_niXtqCy2M); ENV-67 l06-sources последняя и сразу после gen056; figures/l06 изменён
    только manifest.json; замороженные области не тронуты; assert'ы ре-бейзлайн-узлов не уменьшены; слой и мастер
    не ослаблены; test_VIS07.py::vis19_problems для 06 зелёный; служебные/тяжёлые/code/фигурные/VIS-07 без меток."""
    FOREIGN = ('docs/design/course-presentation.docx', 'docs/design/course-presentation.md', 'docs/design/course-presentation.pdf')   # трек дизайна (закоммичен 1042db1), не VIS-26/VIS-30
    # voice-defense (интеграция 0dc4058/95c5ded/8300ed0, вне VIS-26/VIS-30): внутренние материалы, в читку/сайт не экспортируются
    VOICE_FOREIGN = ('docs/design/README.md', 'docs/design/voice-defense-service.md')
    def _voice_foreign(p):
        return p.startswith('docs/design/voice-defense/') or p.startswith('research/voice-agent/') or p in VOICE_FOREIGN
    changed = [x for x in _git('diff', '--name-only', PKG_BASE).decode('utf-8').splitlines() if x and x not in FOREIGN and not _voice_foreign(x)]
    outside = sorted(x for x in changed if not any(re.match(rx, x) for rx in ALLOWED_DIFF_RX))
    assert outside == [], f'дифф пакета 6 вне разрешённых путей §8: {outside}'
    nb06_rel = NB06.relative_to(ROOT).as_posix()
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
    nb = _nb()
    base = _base_nb()
    cur = _base_cells(nb)
    assert len(cur) == 86 and len(base['cells']) == 86
    for i, (b, h) in enumerate(zip(base['cells'], cur)):
        for k in ('cell_type', 'source', 'outputs', 'execution_count', 'id'):
            assert b.get(k) == h.get(k), (i, k)
        bm = dict(b.get('metadata') or {})
        hm = dict(h.get('metadata') or {})
        sw = hm.pop('slideshow', None)
        assert bm == hm, (i, 'metadata сверх slideshow')
        assert _cell_id(b) == _cell_id(h), (i, 'id')
        rid = _cell_id(b)
        want = OLD_MARKS.get(rid)
        if want is not None:
            assert sw == {'slide_type': want}, (i, rid, sw, want)
        else:
            assert sw is None, (i, 'лишняя метка', rid)
    new_cells = [c for c in nb['cells'] if _cell_id(c) in NEW_MD]
    assert len(new_cells) == 25
    for c in new_cells:
        cid = _cell_id(c)
        assert set(c) == {'cell_type', 'metadata', 'source'}, sorted(set(c))
        assert c['cell_type'] == 'markdown'
        assert set(c['metadata']) == {'id', 'slideshow'} and c['metadata']['slideshow'] == \
            {'slide_type': NEW_KINDS[cid], 'only': True}
        assert 'id' not in c
        assert not re.search(r'^\s{0,3}#{1,6}\s', _src(c), re.M)
    # VIS-07: 5 ячеек строго цепочкой, metadata == {id}, top-level id, source байт-в-байт базе PKG_BASE
    ids = [_cell_id(c) for c in nb['cells']]
    i0 = ids.index('Mm4jFhn1RXHT')
    assert ids[i0:i0 + 6] == VIS07_CHAIN, ids[i0:i0 + 6]
    for cid in VIS07_NEW:
        h = _by_id(nb['cells'], cid)
        assert h is not None and h.get('metadata') == {'id': cid} and h.get('id') == cid, cid
        b = _by_id(base['cells'], cid)
        assert b is not None and h == b, cid
    for cid in tuple(SERVICE_IDS) + tuple(HEAVY_IDS) + tuple(VIS07_NEW):
        assert (by := _by_id(nb['cells'], cid)) is not None and \
            (by.get('metadata') or {}).get('slideshow') is None, cid
    for c in nb['cells']:
        if c.get('cell_type') == 'code':
            assert (c.get('metadata') or {}).get('slideshow') is None, _cell_id(c)
    # TOC 29, чтение 32, ENV-06 группа 06 — 1/2 ([70,71])
    build = _mod('env_build_vis26_06_196', ROOT / 'env' / 'build.py')
    data = build.build_lesson_data(copy.deepcopy(nb), type('L', (), {'id': 'x', 'slug': 'x'})())
    assert len(data['slides']) == BASE_READING
    m26 = _m26()
    assert len(m26._blocks(data)) == BASE_TOC and len(m26._required(data, 'l06')) == 25
    assert [s['title'] for s in data['deck']['slides']] == TITLES
    assert len(data['deck']['slides']) == 27
    assert len(data['cells']) == 111
    grp = data.get('groups') or []
    assert len(grp) == 1 and grp[0].get('id') == 'g1' and grp[0].get('cells') == [70, 71], grp
    by_i = {c['i']: c for c in data['cells']}
    assert by_i[70]['id'] == 'O4avEBYmF7et' and by_i[71]['id'] == 'Gc_niXtqCy2M'
    assert data['cells'][-1]['id'] == 'l06-sources' and data['cells'][-2]['id'] == 'gen056'
    # figures/l06: только manifest.json
    actual_changed = {x for x in _git('diff', '--name-only', PKG_BASE, '--', 'figures/l06')
                      .decode('utf-8').splitlines() if x}
    assert actual_changed == {'figures/l06/manifest.json'}, sorted(actual_changed)
    cur_man = json.loads((FIG / 'l06' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l06/manifest.json').decode('utf-8'))
    assert _manifest_06_problems(cur_man, base_man) == []
    # замороженные области
    frozen = [x for x in _git('diff', '--name-only', PKG_BASE, '--', 'course_viz', 'env', 'design', 'site', 'data',
                              'figures/runner.py', 'figures/build.py', 'figures/restyle.py', 'figures/restyle_gif.py',
                              'figures/palette.py', 'specs/VIS-19.md', 'specs/VIS-20.md', 'specs/VIS-22.md',
                              'specs/VIS-25.md', 'specs/VIS-27.md', 'specs/VIS-28.md', 'specs/VIS-26.md',
                              'tests/test_B13h.py', 'research', 'docs/design')
              .decode('utf-8').splitlines() if x]
    frozen = [x for x in frozen if x not in FOREIGN and not _voice_foreign(x)]
    frozen = [x for x in frozen if x not in ('figures/l06/manifest.json', 'figures/l07/manifest.json')
              and x not in ('IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md')]
    # README-PR (0976e11/cb3676e): site/build_site.py — ссылки/шаблон экспорта README-PR (принятый слой; снимок cb3676e);
    # исключаем ровно этот путь, прочие замороженные зоны — прежний строгий список.
    assert 'site/build_site.py' in frozen
    assert (ROOT / 'site' / 'build_site.py').read_bytes() == _git_bytes('cb3676e', 'site/build_site.py')
    frozen = [x for x in frozen if x != 'site/build_site.py']
    # VIS-30: механизм only (env/build.py, env/js/deck.js); манифесты l06+ ожидаемы выше
    # VIS-23/VIS-24: фигуры l10 (шаг 2 light+dark) и l02 JNAjYPDtFpqr (light+dark) и их манифесты изменены
    # штатной перевыгонкой (содержание проверяют tests/test_VIS23.py / test_VIS24.py).
    _fig_l = {x for x in _git('diff', '--name-only', PKG_BASE, '--', 'figures').decode('utf-8').splitlines()
              if x.startswith('figures/l')}
    _v2324 = {'figures/l10/manifest.json', 'figures/l10/l10-recursion-steps-2-light.svg',
              'figures/l10/l10-recursion-steps-2-dark.svg', 'figures/l02/manifest.json',
              'figures/l02/JNAjYPDtFpqr-light.svg', 'figures/l02/JNAjYPDtFpqr-dark.svg'}
    # прочие манифесты 7 лекций (пакеты 1–5 + этот пакет) — ожидаемый каскад VIS-26/VIS-30
    _pkg_manifests = {'figures/l01/manifest.json', 'figures/l03/manifest.json', 'figures/l04/manifest.json',
                      'figures/l05/manifest.json', 'figures/l06/manifest.json', 'figures/l07/manifest.json', 'figures/l09/manifest.json',
                      'figures/l11/manifest.json', 'figures/l12/manifest.json', 'figures/l13/manifest.json', 'figures/l14/manifest.json', 'figures/l16/manifest.json', 'figures/l17/manifest.json'}
    _v21 = {'figures/l01/Gf7CoFW24qyR-1-light.png', 'figures/l01/Gf7CoFW24qyR-1-dark.png',
            'figures/l08/manifest.json', 'figures/l15/gen027-light.svg', 'figures/l15/gen027-dark.svg',
            'figures/l15/manifest.json', 'figures/p3/cell-038-light.svg', 'figures/p3/cell-038-dark.svg',
            'figures/p3/manifest.json'} | {
        f'figures/l08/interact/gen105__k__{x}-{side}.svg' for x in list(range(6)) + ['ref']
        for side in ('light', 'dark')}
    _v21_l = {x for x in _v21 if x.startswith('figures/l')}   # _fig_l — только figures/l*; p3 проверяется по frozen/манифесту
    assert _v21_l <= _fig_l, sorted(_v21_l - _fig_l)
    assert (_fig_l - _pkg_manifests - _v21_l) == _v2324, sorted(_fig_l)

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
    # assert'ы ре-бейзлайн-узлов не уменьшены
    for rel in REBASE_NODES_06:
        cur_txt = (ROOT / rel).read_text(encoding='utf-8', errors='replace') if (ROOT / rel).is_file() else ''
        base_txt = _git('show', f'{PKG_BASE}:{rel}').decode('utf-8', 'replace')
        if base_txt:
            assert len(re.findall(r'\bassert\b', cur_txt)) >= len(re.findall(r'\bassert\b', base_txt)), rel
    # test_VIS07.py::vis19_problems для 06 зелёный (узкая правка §7.6)
    v07 = _mod('vis07_for_vis26_06', TESTS / 'test_VIS07.py')
    rel07 = NB06.relative_to(ROOT).as_posix()
    base07 = json.loads(v07._show(v07.BASE, rel07).decode('utf-8'))
    assert v07.vis19_problems(nb, base07, '06') == [], v07.vis19_problems(nb, base07, '06')[:5]
    # слой и мастер не ослаблены
    ai = _mod('ai_vis26_06_196', TESTS / 'test_AI_core_untouched.py')
    assert ai._pinned_vis26_layer_errors(ai.resolve_base()) == []
    assert ai._pinned_vis22_layer_errors(ai.resolve_base()) == []
    assert ai._pinned_vis20_layer_errors(ai.resolve_base()) == []
    assert ai.VIS26_KEYS == ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'] and len(ai.PINNED_EDITS_VIS26['new']) == 303 \
        and len(ai.PINNED_EDITS_VIS26['marks']) == 191
    assert ai.core_files_errors(ai.resolve_base(), ROOT, keys=['06']) == []
    assert m26.VIS26_DONE.get('06') == 'VIS-26' and '06' not in m26.VIS26_DEBT
    assert sum(len(v) for v in m26.VIS26_DEBT.values()) == 0
    assert len(m26.VIS26_DONE) == 17
    assert dict(m26.VIS26_DONE)['06'] == 'VIS-26'
    mut = copy.deepcopy(data)
    mut['deck']['slides'][1]['title'] = 'чужой титул'
    mut['deck']['slides'][1]['section'] = 'чужой блок'
    assert m26._covered_map(mut, 'l06')['Часть 1. MDE и длительность на своих данных (≈40 мин)'] is None, \
        'мастер не ловит пропажу покрытия 06'
