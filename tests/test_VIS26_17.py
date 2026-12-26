"""VIS-26, пакет 17 — лекция 17 «A/B-тесты в компаниях»: колода 39 слайдов (7 title + 32 text + 0 columns +
0 hero), 32 новых slides-only markdown-тезиса (vis26-17-*: 28 slide + 4 fragment), 11 меток существующих ячеек (все
slide), 108 ячеек, 43 метки (39 slide + 4 fragment), 0 новых фигур.

Инварианты VIS-193.17…VIS-196.17 (specs/VIS-26-17.md §8). Тест не содержит литерала «slides N» (ENV-181). Чтение 17 не
меняется (VIS-30: текст чтения = базовый ноутбук; тезисы — slides-only слой): 23 слайда чтения, TOC 28 пунктов
(27 блоков H2/H3 = 24 требуемых + 3 служебных: «Библиотеки», «Конец первой пары», «Источники»), digest чтения 17 =
bb8a46fb149398eca3df2465d6b7a1f848b1dfdd28d61a338e59cac75dc4f068. Chrome-замер 17 (VIS-194.17, 1280×900):
39 слайдов, over = ∅, SHRUNK_OK_17 = {1:'28px',21:'28px',32:'24px'}, FILL_DEBT_17 — 29 слайдов,
min 0.245 (слайд 31), minNonScript = 20, bodyClientWidth = 1824, dots 39, «N / 39», blockText == section. Манифест l17
перевыгнан штатно (`figures/build.py --lesson 17`): изменились только notebook_sha256 и cache_key; фигуры/numbers.md/
report/baseline/preview — байт-в-байт PKG_BASE."""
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
NB17 = next(COURSE.glob('17*/lecture.ipynb'))
SPEC = ROOT / 'specs' / 'VIS-26-17.md'
PKG_BASE = '4349ab1d'      # HEAD на момент спеки пакета 17 (specs/VIS-26-17.md)
NEW_MD = ["vis26-17-platform", "vis26-17-platform-parts", "vis26-17-hash", "vis26-17-salt", "vis26-17-hash-quality", "vis26-17-hash-aa", "vis26-17-power-cost", "vis26-17-residual", "vis26-17-matrix", "vis26-17-orthogonality", "vis26-17-additivity", "vis26-17-additivity-power", "vis26-17-pairs", "vis26-17-pairs-reality", "vis26-17-decision", "vis26-17-isolate", "vis26-17-srm-signal", "vis26-17-culture", "vis26-17-cases", "vis26-17-conclusion", "vis26-17-checklist", "vis26-17-review", "vis26-17-review-doc", "vis26-17-review-errors-1", "vis26-17-review-errors-2", "vis26-17-review-summary", "vis26-17-roles", "vis26-17-small", "vis26-17-task", "vis26-17-after", "vis26-17-srm-runbook", "vis26-17-gray"]
AFTER = {"vis26-17-platform": "cell-005", "vis26-17-platform-parts": "vis26-17-platform", "vis26-17-hash": "cell-008", "vis26-17-salt": "vis26-17-hash", "vis26-17-hash-quality": "cell-020", "vis26-17-hash-aa": "vis26-17-hash-quality", "vis26-17-power-cost": "cell-025", "vis26-17-residual": "vis26-17-power-cost", "vis26-17-matrix": "cell-031", "vis26-17-orthogonality": "vis26-17-matrix", "vis26-17-additivity": "vis26-17-orthogonality", "vis26-17-additivity-power": "vis26-17-additivity", "vis26-17-pairs": "vis26-17-additivity-power", "vis26-17-pairs-reality": "vis26-17-pairs", "vis26-17-decision": "vis26-17-pairs-reality", "vis26-17-isolate": "vis26-17-decision", "vis26-17-srm-signal": "cell-055", "vis26-17-culture": "cell-059", "vis26-17-cases": "cell-060", "vis26-17-conclusion": "cell-061", "vis26-17-checklist": "vis26-17-conclusion", "vis26-17-review": "cell-062", "vis26-17-review-doc": "vis26-17-review", "vis26-17-review-errors-1": "vis26-17-review-doc", "vis26-17-review-errors-2": "vis26-17-review-errors-1", "vis26-17-review-summary": "vis26-17-review-errors-2", "vis26-17-roles": "b17-process", "vis26-17-small": "vis26-17-roles", "vis26-17-task": "vis26-17-small", "vis26-17-after": "b17b-intro", "vis26-17-srm-runbook": "vis26-17-after", "vis26-17-gray": "vis26-17-srm-runbook"}
NEW_KINDS = {"vis26-17-platform": "fragment", "vis26-17-platform-parts": "slide", "vis26-17-hash": "slide", "vis26-17-salt": "slide", "vis26-17-hash-quality": "fragment", "vis26-17-hash-aa": "slide", "vis26-17-power-cost": "slide", "vis26-17-residual": "slide", "vis26-17-matrix": "slide", "vis26-17-orthogonality": "slide", "vis26-17-additivity": "slide", "vis26-17-additivity-power": "slide", "vis26-17-pairs": "slide", "vis26-17-pairs-reality": "slide", "vis26-17-decision": "slide", "vis26-17-isolate": "slide", "vis26-17-srm-signal": "slide", "vis26-17-culture": "slide", "vis26-17-cases": "slide", "vis26-17-conclusion": "slide", "vis26-17-checklist": "slide", "vis26-17-review": "fragment", "vis26-17-review-doc": "slide", "vis26-17-review-errors-1": "slide", "vis26-17-review-errors-2": "slide", "vis26-17-review-summary": "slide", "vis26-17-roles": "slide", "vis26-17-small": "slide", "vis26-17-task": "slide", "vis26-17-after": "fragment", "vis26-17-srm-runbook": "slide", "vis26-17-gray": "slide"}
LEADS = {"vis26-17-platform-parts": "Три решения, которые влияют на анализ", "vis26-17-hash": "Хеш: детерминированность, перемешивание, равномерность", "vis26-17-salt": "Зачем тесту своя соль", "vis26-17-hash-aa": "Хеш проверяют вместе с правилом", "vis26-17-power-cost": "Цена изоляции: MDE растёт как корень из числа тестов", "vis26-17-residual": "Остаточный эффект прошлого теста", "vis26-17-matrix": "Матрица пересечения 2×2: φ и ловушка бакетов", "vis26-17-orthogonality": "Неортогональность загрязняет главный эффект", "vis26-17-additivity": "Аддитивность", "vis26-17-additivity-power": "Взаимодействие требует в 4 раза больше данных", "vis26-17-pairs": "Проверять все пары?", "vis26-17-pairs-reality": "Что показали реальные данные", "vis26-17-decision": "Что значит взаимодействие для решения", "vis26-17-isolate": "Изолировать или пересекать", "vis26-17-srm-signal": "SRM слеп к малым потерям", "vis26-17-culture": "Культура и процесс", "vis26-17-cases": "Кейсы компаний", "vis26-17-conclusion": "Заключение", "vis26-17-checklist": "Чек-лист платформы", "vis26-17-review-doc": "Дизайн-документ: новая выдача в каталоге", "vis26-17-review-errors-1": "Шесть ошибок: рандомизация, вред и ковариата", "vis26-17-review-errors-2": "Шесть ошибок: мощность, подглядывание, SRM", "vis26-17-review-summary": "Итог ревью", "vis26-17-roles": "Роли", "vis26-17-small": "Если тестов 5–10 в квартал", "vis26-17-task": "Задание после занятия", "vis26-17-srm-runbook": "Если сработал SRM", "vis26-17-gray": "Если результат «серый»"}
OLD_MARKS = {"cell-000": "slide", "cell-003": "slide", "cell-005": "slide", "cell-008": "slide", "cell-020": "slide", "cell-025": "slide", "cell-031": "slide", "cell-055": "slide", "cell-062": "slide", "b17-process": "slide", "b17b-intro": "slide"}
NUM_SOURCES = {'+0.04': 6, '+0.05': 2, '+0.10': 9, '+0.20': 4, '+1.5%': 2, '+10%': 2, '+2%': 0, '-0.0922': 40, '-0.1': 45, '-0.5': 50, '-2.4': 47, '-7.17': 40, '-7.8': 47, '0': 2, '0.0005': 57, '0.001': 23, '0.00198': 23, '0.002%': 24, '0.006674': 17, '0.007071': 23, '0.0129': 40, '0.03': 12, '0.05': 2, '0.052': 29, '0.055': 4, '0.06064': 17, '0.07': 21, '0.1': 6, '0.12': 28, '0.13': 6, '0.15': 12, '0.2': 4, '0.21': 21, '0.3%': 2, '0.3059': 17, '0.48': 32, '0.4985': 19, '0.5': 2, '0.5002': 19, '0.6': 4, '0.65': 57, '0.72': 39, '0.8%': 6, '0.901': 29, '0.92': 27, '0.98': 38, '00': 2, '01': 4, '1': 0, '1.4': 37, '1.6': 42, '1.96': 47, '10': 2, '10%': 2, '100': 3, '1000': 3, '11': 4, '13': 4, '14': 12, '15': 12, '15.6%': 24, '17': 0, '1740': 48, '2': 0, '2.1': 47, '2.9': 21, '20': 2, '20%': 2, '200': 21, '2019': 60, '2020': 12, '2021': 30, '25': 4, '25%': 4, '3.3%': 52, '3.7%': 58, '30': 4, '30%': 4, '4': 0, '4.5': 54, '4.7': 47, '49': 9, '5': 0, '5%': 0, '5.8%': 6, '50': 3, '50 000': 21, '50%': 3, '50.1%': 12, '56%': 12, '6.4': 42, '60': 3, '60%': 3, '74': 9, '8': 0, '80%': 6, '86.2': 48, '99%': 4, '−0.05': 4, '−0.08': 39, '−0.0928': 37, '−0.1': 45, '−0.10': 45, '−0.3': 9, '−3.3%': 57}
TITLES = ["17. A/B-тесты в компаниях", "Зачем компании нужна платформа", "Устройство платформы", "Три решения, которые влияют на анализ", "Деление пользователей на группы", "Хеш: детерминированность, перемешивание, равномерность", "Зачем тесту своя соль", "Качество хеша", "Хеш проверяют вместе с правилом", "Параллельность тестов", "Цена изоляции: MDE растёт как корень из числа тестов", "Остаточный эффект прошлого теста", "Пересечения тестов", "Матрица пересечения 2×2: φ и ловушка бакетов", "Неортогональность загрязняет главный эффект", "Аддитивность", "Взаимодействие требует в 4 раза больше данных", "Проверять все пары", "Что показали реальные данные", "Что значит взаимодействие для решения", "Изолировать или пересекать", "Надёжность платформы", "SRM слеп к малым потерям", "Культура и процесс", "Кейсы компаний", "Заключение", "Чек-лист платформы", "Эксперимент-ревью: найдите шесть ошибок", "Дизайн-документ: новая выдача в каталоге", "Шесть ошибок: рандомизация, вред и ковариата", "Шесть ошибок: мощность, подглядывание, SRM", "Итог ревью", "Процесс эксперимента: от гипотезы до решения", "Роли", "Если тестов 5–10 в квартал", "Задание после занятия", "Когда тест пошёл не так: SRM и «серый» результат", "Если сработал SRM", "Если результат «серый»"]
LAYOUTS = ["title", "title", "text", "text", "title", "text", "text", "text", "text", "title", "text", "text", "title", "text", "text", "text", "text", "text", "text", "text", "text", "title", "text", "text", "text", "text", "text", "text", "text", "text", "text", "text", "title", "text", "text", "text", "text", "text", "text"]
SECTIONS = ["17. A/B-тесты в компаниях", "Зачем компании нужна платформа", "Устройство платформы", "Устройство платформы", "Деление пользователей на группы", "Деление пользователей на группы", "Деление пользователей на группы", "Качество хеша", "Качество хеша", "Параллельность тестов", "Параллельность тестов", "Параллельность тестов", "Пересечения тестов", "Пересечения тестов", "Пересечения тестов", "Пересечения тестов", "Пересечения тестов", "Пересечения тестов", "Пересечения тестов", "Пересечения тестов", "Пересечения тестов", "Надёжность платформы", "Надёжность платформы", "Надёжность платформы", "Надёжность платформы", "Надёжность платформы", "Надёжность платформы", "Эксперимент-ревью: найдите шесть ошибок", "Эксперимент-ревью: найдите шесть ошибок", "Эксперимент-ревью: найдите шесть ошибок", "Эксперимент-ревью: найдите шесть ошибок", "Эксперимент-ревью: найдите шесть ошибок", "Процесс эксперимента: от гипотезы до решения", "Процесс эксперимента: от гипотезы до решения", "Процесс эксперимента: от гипотезы до решения", "Процесс эксперимента: от гипотезы до решения", "Когда тест пошёл не так: SRM и «серый» результат", "Когда тест пошёл не так: SRM и «серый» результат", "Когда тест пошёл не так: SRM и «серый» результат"]
TC = [479, 1308, 748, 525, 1134, 515, 487, 709, 413, 1186, 432, 519, 778, 372, 582, 388, 536, 516, 656, 450, 659, 1143, 557, 549, 507, 609, 563, 976, 581, 566, 603, 275, 1112, 449, 455, 293, 561, 452, 536]
FRAGMENTS = [0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0]
FIGS = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
CARDS = {0: ['cell-000'], 1: ['cell-003'], 2: ['cell-005', 'vis26-17-platform'], 3: ['vis26-17-platform-parts'], 4: ['cell-008'], 5: ['vis26-17-hash'], 6: ['vis26-17-salt'], 7: ['cell-020', 'vis26-17-hash-quality'], 8: ['vis26-17-hash-aa'], 9: ['cell-025'], 10: ['vis26-17-power-cost'], 11: ['vis26-17-residual'], 12: ['cell-031'], 13: ['vis26-17-matrix'], 14: ['vis26-17-orthogonality'], 15: ['vis26-17-additivity'], 16: ['vis26-17-additivity-power'], 17: ['vis26-17-pairs'], 18: ['vis26-17-pairs-reality'], 19: ['vis26-17-decision'], 20: ['vis26-17-isolate'], 21: ['cell-055'], 22: ['vis26-17-srm-signal'], 23: ['vis26-17-culture'], 24: ['vis26-17-cases'], 25: ['vis26-17-conclusion'], 26: ['vis26-17-checklist'], 27: ['cell-062', 'vis26-17-review'], 28: ['vis26-17-review-doc'], 29: ['vis26-17-review-errors-1'], 30: ['vis26-17-review-errors-2'], 31: ['vis26-17-review-summary'], 32: ['b17-process'], 33: ['vis26-17-roles'], 34: ['vis26-17-small'], 35: ['vis26-17-task'], 36: ['b17b-intro', 'vis26-17-after'], 37: ['vis26-17-srm-runbook'], 38: ['vis26-17-gray']}
COVER_SLIDES = [1, 2, 4, 7, 9, 12, 15, 17, 19, 20, 21, 23, 24, 25, 27, 28, 31, 32, 33, 34, 35, 36, 37, 38]
SPEC_SHA = {"vis26-17-platform": "b155b09d6ae8e439e531eb276b620fda9b9aaa303aa877bc6dff2f691d9a6955", "vis26-17-platform-parts": "2428b8e2253f90306f7bceee80fd648ce3d9e83ee4d080b8d5368a462ebd9880", "vis26-17-hash": "c12506578aedf7cec611026cdabf3de9aa83a50aaa0ce7a00c7dac96c5b77948", "vis26-17-salt": "864402cc9576ab6093e3477136363db0f917c5340869e1ff8fe83d2a356c22c6", "vis26-17-hash-quality": "652581191760f911892a0967d854b8bdfaee5b5348283e6f2f423d4f46ab8c53", "vis26-17-hash-aa": "a76a18f418684de3097aac6e53a8742bf253fe302969a12a6dfecd2a83a99af7", "vis26-17-power-cost": "830bfca029a9c4bfdbe035bbfbfc70df31af2ec8d23809e82c3c873ec31234d7", "vis26-17-residual": "839786b1e68c10817b621050996afa86360e092b7dc8d5e1e37c1289e5674185", "vis26-17-matrix": "210e1a7f72f37dd0ee7b5ddfcb2a11ae311715c9bfb95fb83966112088550794", "vis26-17-orthogonality": "465eddbf13d182a3d5742bae27e1fa0a9045908b86ca7f4ed111213794d03605", "vis26-17-additivity": "2ce44a052f187360320cb444795802ef7954fd469178a5e636ccc37070e527ff", "vis26-17-additivity-power": "66c2d1f5f669106efefb1f16f79824b1bed6d5b1e88bd7b7dad5b382c2f5ad6f", "vis26-17-pairs": "9025bcf936cac54a1578021e1b555973955124f8be5d90a9a861156e4ca16da3", "vis26-17-pairs-reality": "c05e2de5a7d0ac35dfb0d88cc2630b57e8884305ed2b94d3a337723b0d604495", "vis26-17-decision": "45cb91be12452810c8f3c3de51a5eabf9463f2991f1ad8e1897d7797f0dcd0c1", "vis26-17-isolate": "8aa1834c5c1bc6b8624ea2a463a177b057c5e34707a21d88bf74a3c2d3dc2d24", "vis26-17-srm-signal": "469aaf7f1befb55895cf8b2f76f495813aac24511344f161854dbdbd2d4dac91", "vis26-17-culture": "5004c451033cda848a1407996e0ce7256dcda2456d5fb82c8bc9c98b22962419", "vis26-17-cases": "8361487cb68872b30c1cad2e5a4eb037568057f76f85d4bb761d735ae41b28f5", "vis26-17-conclusion": "1febf7ce0543134d17c664ac585729acff0af08bc8110d705cfcf5feadda787a", "vis26-17-checklist": "d016b99427792f805e3f46b43e09b7fe58045904319e4cd7fbd95bdfb04c530f", "vis26-17-review": "f15e409536e9884d5748cc72b7eb677d0a7fc7d7cf2463bbcfb9d5bc3f4d80a3", "vis26-17-review-doc": "ab49f07add54407ba8c70ca252179e7ace26c6dd9f9e78241cd7fe6dc1467af2", "vis26-17-review-errors-1": "a40d890a4e121b0d91147de57db653df4dad44964957e99aa9b6995d2b5d8d61", "vis26-17-review-errors-2": "efdee80ac72aa6a0c9cf1edc6cc8cf203b2f761709c434713cc6b6cc77fe597d", "vis26-17-review-summary": "dbe00c99b189699ee5c0e72ba31346500698cca8235f8cb45c45b9fd855094d9", "vis26-17-roles": "08136cec513d3486f8be34845efe0102dcc056469f11ad450d65ab9b4425cdc4", "vis26-17-small": "c55ed3d13f2e05752f07094d1996fd49be025de8e599739f2121beb4ca44d5a5", "vis26-17-task": "c512482fc3f0e60ce5eb84fd5b861b1e93a4a74b92cd50f603d13eee07e1f022", "vis26-17-after": "aaa62b4567ed9dfd0926944b30db5f2fceffae24f8d94f76c274d42d416b2396", "vis26-17-srm-runbook": "91f3a9456ab5bdf9ffd2e3b2ee1f8ffd85108b2fe0afbe4819bb64c56ed16c21", "vis26-17-gray": "51c07b97dc97e3d79b8fcba97f06c37f9d148c70fa563e66bf3ec6ceb2367928"}
NEW_MD_TC = {"vis26-17-platform": 426, "vis26-17-platform-parts": 525, "vis26-17-hash": 515, "vis26-17-salt": 487, "vis26-17-hash-quality": 415, "vis26-17-hash-aa": 413, "vis26-17-power-cost": 432, "vis26-17-residual": 519, "vis26-17-matrix": 372, "vis26-17-orthogonality": 582, "vis26-17-additivity": 388, "vis26-17-additivity-power": 536, "vis26-17-pairs": 516, "vis26-17-pairs-reality": 656, "vis26-17-decision": 450, "vis26-17-isolate": 659, "vis26-17-srm-signal": 557, "vis26-17-culture": 549, "vis26-17-cases": 507, "vis26-17-conclusion": 609, "vis26-17-checklist": 563, "vis26-17-review": 342, "vis26-17-review-doc": 581, "vis26-17-review-errors-1": 566, "vis26-17-review-errors-2": 603, "vis26-17-review-summary": 275, "vis26-17-roles": 449, "vis26-17-small": 455, "vis26-17-task": 293, "vis26-17-after": 256, "vis26-17-srm-runbook": 452, "vis26-17-gray": 536}
NEW_TC = NEW_MD_TC
OLD_SHA17 = '8ae7976a10e9d4e53d8c0c3a51e6085f4c6f2cb3367df3b20f41e78270434ca3'
OLD_CACHE17 = 'f83ef0620edce2614a31653f5b93e45d33c7907033f97a452028e29788a08c37'
NEW_SHA17 = 'ef9125bb300951c2642ade431726916c8bad8d4ce6ff8ecf8496623514459490'
NEW_CACHE17 = '9727e6064eeeb4f8fd2be0291029045fd1ba462c3e9f33a9c833f50af8d0692c'
TOOL_SHA = '732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458'
EXCLUDED_TOKENS = set()
TOKEN_RX = re.compile(r'(?<![\w.,])[−+-]?\d+(?:[ \u00a0]\d{3})*(?:[.,]\d+)?%?')
BASE_READING = 23
BASE_TOC = 28
BASE_BLOCKS = 27
BASE_REQ = 24
READ_DIGEST_17 = 'bb8a46fb149398eca3df2465d6b7a1f848b1dfdd28d61a338e59cac75dc4f068'
REPORT_SHA = '2e74d42657238f8b9ccac02fd93370f7ef4564370ca83b363f948d66cbd6e9f7'
PREVIEW_SHA = 'c1191e8bb83960e192fd40ff61d58c1391b1f973494b89bfeec9b8fc560d4a51'
REPORT_FP = 'e65132cd7c1277b73207080f0adebe4aaa624534897d397e02cb6851e3b7dc6e'
BASELINE_SHA = 'b4bd6b8c638b79b4baf894ef0d85021537e1bd4997c899a3f71461a76460f07f'
SERVICE_IDS = ('cell-001', 'b15-session-break', 'l17-sources')
HEAVY_IDS = ('cell-059', 'cell-060', 'cell-061')
HEADER_IDS = set(OLD_MARKS)
TITLE_NEW_SLIDES = {3: 'vis26-17-platform-parts', 5: 'vis26-17-hash', 6: 'vis26-17-salt', 8: 'vis26-17-hash-aa', 10: 'vis26-17-power-cost', 11: 'vis26-17-residual', 13: 'vis26-17-matrix', 14: 'vis26-17-orthogonality', 15: 'vis26-17-additivity', 16: 'vis26-17-additivity-power', 17: 'vis26-17-pairs', 18: 'vis26-17-pairs-reality', 19: 'vis26-17-decision', 20: 'vis26-17-isolate', 22: 'vis26-17-srm-signal', 23: 'vis26-17-culture', 24: 'vis26-17-cases', 25: 'vis26-17-conclusion', 26: 'vis26-17-checklist', 28: 'vis26-17-review-doc', 29: 'vis26-17-review-errors-1', 30: 'vis26-17-review-errors-2', 31: 'vis26-17-review-summary', 33: 'vis26-17-roles', 34: 'vis26-17-small', 35: 'vis26-17-task', 37: 'vis26-17-srm-runbook', 38: 'vis26-17-gray'}
FILL_DEBT_17 = frozenset({3, 5, 6, 8, 10, 11, 13, 14, 15, 16, 17, 18, 19, 20, 22, 23, 24, 25, 26, 28, 29, 30, 31, 33, 34, 35, 36, 37, 38})
FILL_MIN_17 = 0.245
FILL_MIN_SLIDES_17 = frozenset({31})
SHRUNK_OK_17 = {1: '28px', 21: '28px', 32: '24px'}
SHRUNK_TITLE_17 = {1: '44px', 21: '44px', 32: '40px'}
NUM_TOKENS = 105


def _src(c):
    s = c.get('source', '')
    return ''.join(s) if isinstance(s, list) else (s or '')


def _cell_id(c):
    return (c.get('metadata') or {}).get('id') or c.get('id')


def _by_id(cells, cid):
    return next((c for c in cells if _cell_id(c) == cid), None)


def _nb():
    return json.loads(NB17.read_text(encoding='utf-8'))


def _git_bytes(rev, rel):
    r = subprocess.run(['git', 'show', f'{rev}:{rel}'], cwd=ROOT, capture_output=True)
    return r.stdout if r.returncode == 0 else None


def _base_nb():
    raw = _git_bytes(PKG_BASE, NB17.relative_to(ROOT).as_posix())
    assert raw, 'нет снимка ноутбука 17 на PKG_BASE'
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
    return _mod('vis26_master_for_17', TESTS / 'test_VIS26.py')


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
    new = set(NEW_MD)
    return [c for c in nb['cells'] if _cell_id(c) not in new]


def _base_text(i, nb=None):
    nb = nb or _nb()
    c = _base_cells(nb)[i]
    txt = _src(c) + '\n' + (_out_text(c) if c.get('cell_type') == 'code' else '')
    return _num_norm(txt)


def _spec_md():
    spec = SPEC.read_text(encoding='utf-8')
    sec = spec.split('### 4.2 Тексты', 1)[1].split('### 4.3', 1)[0]
    pat = re.compile(r"^`(vis26-17-[a-z0-9-]+)` \((?:fragment|slide); after `([^`]+)`\):\n```markdown\n(.*?)\n```",
                     re.M | re.S)
    return {mm.group(1): (mm.group(3), mm.group(2)) for mm in pat.finditer(sec)}


def _build_data(nb):
    build = _mod('env_build_vis26_17_src', ROOT / 'env' / 'build.py')
    return build.build_lesson_data(nb, type('L', (), {'id': 'x', 'slug': 'x'})())


def _build_data_full(nb, tmp_path):
    """In-memory модель сборки l17 с фигурами из манифеста (как `_build_lesson`): layout/фигуры/hero те же,
    что в собранном сайте. Используется в детекторах VIS-193.17: на неизменённом ноутбуке `_vis193_17_problems` == []."""
    build = _mod('env_build_vis26_17_src2', ROOT / 'env' / 'build.py')
    lesson = SimpleNamespace(id='x', slug='l17', number='17', notebook=NB17)
    env_dst = tmp_path / 'figs'
    figs = build._load_figures(lesson, nb, env_dst)
    inter = build._load_interact(lesson, env_dst) or {}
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


def _man_files_17(m):
    out = []
    for f in m['figures']:
        out += [f['light'], f['dark']]
    for e in m.get('interact') or []:
        for fr in e['frames']:
            out += [fr['files']['light'], fr['files']['dark']]
        if e.get('ref'):
            out += [e['ref']['light'], e['ref']['dark']]
    return out


# ---------------------------------------------------------------- VIS-193.17: покрытие

def _vis193_17_problems(datas, manifest, m26):
    """Пакетная проверка колоды 17: мастер `_vis26_problems` + состав §2 + запрет служебных/длинных/посторонних фигур
    и code в колоде."""
    d = datas['l17']
    problems = list(m26._vis26_problems(datas, manifest))
    if len(m26._blocks(d)) != 27:
        problems.append(f'TOC 17: блоков {len(m26._blocks(d))} != 27')
    if len(m26._required(d, 'l17')) != 24:
        problems.append(f'требуемых блоков 17: {len(m26._required(d, "l17"))} != 24')
    slides = (d.get('deck') or {}).get('slides') or []
    if len(slides) != 39:
        problems.append(f'слайдов 17: {len(slides)} != 39')
    if [s['title'] for s in slides] != TITLES:
        problems.append('титулы слайдов != §2')
    if [s['layout'] for s in slides] != LAYOUTS:
        problems.append('layouts слайдов != §2')
    if [s['section'] for s in slides] != SECTIONS:
        problems.append('sections слайдов != §2')
    if len({s['section'] for s in slides}) != 11:
        problems.append('уникальных секций != 11')
    if any(s.get('layout_error') for s in slides):
        problems.append('есть layout_error')
    by_i = {c['i']: c for c in d['cells']}
    deck_ids = {by_i[i].get('id') for s in slides for i in (s.get('cells') or []) if i in by_i}
    for cid in SERVICE_IDS:
        if cid in deck_ids:
            problems.append(f'служебная {cid} не должна входить в колоду 17')
    for cid in HEAVY_IDS:
        if cid in deck_ids:
            problems.append(f'длинный H2 {cid} не должен входить в колоду 17')
    fig_ids = sorted(by_i[i].get('id') or f'#{i}' for s in slides for i in (s.get('cells') or [])
                     if (by_i.get(i, {}).get('figures') or by_i.get(i, {}).get('interact')))
    if fig_ids != []:
        problems.append(f'фигурные/interact-ячейки в колоде 17 != []: {fig_ids}')
    code_ids = sorted(str(by_i[i].get('id')) for s in slides for i in (s.get('cells') or [])
                      if by_i.get(i, {}).get('type') == 'code')
    if code_ids != []:
        problems.append(f'code-ячейки в колоде 17 != []: {code_ids}')
    for n, want in CARDS.items():
        if n >= len(slides):
            continue
        got = [by_i[i].get('id') for i in slides[n]['cells'] if i in by_i]
        if got != want:
            problems.append(f'слайд {n}: cells {got} != {want}')
    cov = m26._covered_map(d, 'l17', m26.VIS26_ALIASES)
    if [cov[t] for _, t in m26._required(d, 'l17')] != COVER_SLIDES:
        problems.append(f'покрытие 17 не совпадает с §1: {[cov[t] for _, t in m26._required(d, "l17")]}')
    if len(slides) == 39:
        if slides[0]['title'] != '17. A/B-тесты в компаниях':
            problems.append('титул 0 != H1')
        for n, cid in TITLE_NEW_SLIDES.items():
            want_i = next((c['i'] for c in d['cells'] if c.get('id') == cid), -1)
            if slides[n]['cells'] != [want_i]:
                problems.append(f'слайд {n} не ровно {cid}')
            want_title = LEADS[cid]
            if want_title[-1] in '.:;!?':
                want_title = want_title[:-1].rstrip()
            if slides[n]['title'] != want_title:
                problems.append(f'слайд {n}: title != bold-лид {cid}')
            if slides[n]['layout'] != 'text':
                problems.append(f'слайд {n}: layout != text')
    return problems


def test_vis193_17_coverage_and_deck(built_site, tmp_path):
    """VIS-193.17: 17 — не ядро, колода marked/draft=false, 39 слайдов §2 (7 title + 32 text + 0 columns + 0 hero),
    11 секций, титул 0 == H1; TOC 28 пунктов (27 блоков H2/H3 = 24 требуемых + 3 служ.: i=1, 71, 107;
    H1 1 + H2 15 + H3 12), покрытие 24/24; служебные и длинные H2 не в колоде; фигур/code в колоде нет;
    `_vis26_problems` и `_vis193_17_problems` пусты. Детекторы: пропажа слайдов, переименование title/секции,
    ATX в видимой md (TOC 28 блоков), метка служебной cell-001 / длинной cell-059 / кодовой cell-004, снятие метки,
    перестановка vis26-17-gray — красные."""
    m26 = _m26()
    _, manifest, datas = m26._env(built_site)
    d = datas['l17']
    assert d['deck']['split'] == 'marked' and d['deck']['draft'] is False
    slides = d['deck']['slides']
    assert len(slides) == 39
    assert [s['n'] for s in slides] == list(range(39))
    assert [s['title'] for s in slides] == TITLES
    assert [s['layout'] for s in slides] == LAYOUTS
    assert [s['section'] for s in slides] == SECTIONS
    assert Counter(s['layout'] for s in slides) == {'title': 7, 'text': 32}
    assert len({s['section'] for s in slides}) == 11
    assert slides[0]['title'] == '17. A/B-тесты в компаниях'
    assert not any(s.get('layout_error') for s in slides)
    blocks = m26._blocks(d)
    assert len(blocks) == 27
    env40 = _mod('env40_for_vis26_17', TESTS / 'test_ENV40.py')
    toc = env40.toc_entries(d, False)
    assert len(toc) == 28 and Counter(e['level'] for e in toc) == {1: 1, 2: 15, 3: 12}, \
        (len(toc), dict(Counter(e['level'] for e in toc)))
    req = m26._required(d, 'l17')
    assert len(req) == 24
    service = sorted(b['text'] for b in blocks if m26._is_service(b['text'], 'l17'))
    assert service == sorted(['Библиотеки', 'Конец первой пары', 'Источники'])
    bi = {b['i']: b['text'] for b in blocks}
    # индексы — живые (после вставок 39 slides-only ячеек)
    assert bi[1] == 'Библиотеки'
    assert bi[3] == 'Зачем компании нужна платформа'
    assert bi[5] == 'Устройство платформы'
    assert bi[10] == 'Деление пользователей на группы'
    assert bi[24] == 'Качество хеша'
    assert bi[31] == 'Параллельность тестов'
    assert bi[39] == 'Пересечения тестов'
    assert bi[55] == 'Аддитивность'
    assert bi[61] == 'Проверять все пары?'
    assert bi[65] == 'Что значит взаимодействие для решения'
    assert bi[67] == 'Изолировать или пересекать'
    assert bi[71] == 'Конец первой пары'
    assert bi[72] == 'Надёжность платформы'
    assert bi[77] == 'Культура и процесс'
    assert bi[79] == 'Кейсы компаний'
    assert bi[81] == 'Заключение'
    assert bi[84] == 'Эксперимент-ревью: найдите шесть ошибок'
    assert bi[90] == 'Дизайн-документ: новая выдача в каталоге'
    assert bi[92] == 'Итог ревью'
    assert bi[93] == 'Процесс эксперимента: от гипотезы до решения'
    assert bi[97] == 'Роли'
    assert bi[98] == 'Если тестов 5–10 в квартал'
    assert bi[99] == 'Задание после занятия'
    assert bi[100] == 'Когда тест пошёл не так: SRM и «серый» результат'
    assert bi[104] == 'Если сработал SRM'
    assert bi[105] == 'Если результат «серый»'
    assert bi[107] == 'Источники'
    cov = m26._covered_map(d, 'l17', m26.VIS26_ALIASES)
    assert [cov[t] for _, t in req] == COVER_SLIDES
    assert all(v is not None for v in cov.values())
    assert m26._vis26_problems(datas, manifest) == []
    assert _vis193_17_problems(datas, manifest, m26) == []
    for n, name in enumerate(SECTIONS):
        assert slides[n]['section'] == name, n
    by_i = {c['i']: c for c in d['cells']}
    assert [by_i[i].get('id') for i in slides[0]['cells']] == ['cell-000']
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
    # --- детекторы (in-memory пересборка с фигурами; базовый прогон обязан быть зелёным)
    base_full = _build_data_full(_nb(), tmp_path)
    mut0 = copy.deepcopy(datas)
    mut0['l17'] = base_full
    assert _vis193_17_problems(mut0, manifest, m26) == [], \
        'in-memory модель с фигурами не совпадает с собранной колодой 17 — детекторы ниже были бы вакуумными'
    assert [s['layout'] for s in base_full['deck']['slides']] == LAYOUTS
    for n in (9, 38):
        mut = copy.deepcopy(datas)
        mut['l17']['deck']['slides'].pop(n)
        assert m26._vis26_problems(mut, manifest), f'пропажа слайда {n} 17 не поймана мастером'
        assert _vis193_17_problems(mut, manifest, m26), f'пропажа слайда {n} 17 не поймана пакетной проверкой'
    for n in range(39):
        if n in (9, 38):
            continue
        mut = copy.deepcopy(datas)
        mut['l17']['deck']['slides'].pop(n)
        assert _vis193_17_problems(mut, manifest, m26), f'пропажа слайда {n} 17 не поймана пакетной проверкой'
    mut = copy.deepcopy(datas)
    mut['l17']['deck']['slides'][2]['title'] = 'чужой титул'
    assert _vis193_17_problems(mut, manifest, m26), 'переименование title не поймано'
    mut = copy.deepcopy(datas)
    mut['l17']['deck']['slides'][2]['section'] = 'чужая секция'
    assert _vis193_17_problems(mut, manifest, m26), 'переименование section не поймано'
    # ATX в видимой markdown-ячейке вне колоды → TOC 28 блоков (only-ячейки чтению не видны)
    nbm = copy.deepcopy(_nb())
    c = next(x for x in nbm['cells'] if x.get('cell_type') == 'markdown'
             and not (x.get('metadata') or {}).get('slideshow')
             and not ''.join(x.get('source', [])).lstrip().startswith('#'))
    c['source'] = ['### Лишний блок\n', '\n'] + list(c['source'])
    data_m = _build_data_full(nbm, tmp_path)
    assert len(m26._blocks(data_m)) == 28, 'новый ATX не увеличил TOC 17 до 28 блоков'
    mut = copy.deepcopy(datas)
    mut['l17'] = data_m
    assert 'TOC 17: блоков 28 != 27' in _vis193_17_problems(mut, manifest, m26), \
        'новый H3 (TOC 28 блоков) у DONE 17 не пойман'
    # пометить служебную cell-001 / длинную cell-059 → в колоде лишний слайд → красный
    for cid in ('cell-001', 'cell-059'):
        nbm = copy.deepcopy(_nb())
        cc = _by_id(nbm['cells'], cid)
        cc.setdefault('metadata', {})['slideshow'] = {'slide_type': 'slide'}
        data_m = _build_data_full(nbm, tmp_path)
        assert len(data_m['deck']['slides']) == 40, (cid, len(data_m['deck']['slides']))
        mut = copy.deepcopy(datas)
        mut['l17'] = data_m
        assert _vis193_17_problems(mut, manifest, m26), f'метка {cid} 17 не поймана'
    # пометить code-ячейку с фигурой cell-004 → лишний слайд → красный
    nbm = copy.deepcopy(_nb())
    _by_id(nbm['cells'], 'cell-004').setdefault('metadata', {})['slideshow'] = {'slide_type': 'slide'}
    data_m = _build_data_full(nbm, tmp_path)
    assert len(data_m['deck']['slides']) == 40
    mut = copy.deepcopy(datas)
    mut['l17'] = data_m
    assert _vis193_17_problems(mut, manifest, m26), 'метка фигурной cell-004 не поймана'
    # снять slide с cell-000 / cell-055 → композиция красная
    for cid in ('cell-000', 'cell-055'):
        nbm = copy.deepcopy(_nb())
        _by_id(nbm['cells'], cid)['metadata'].pop('slideshow', None)
        data_m = _build_data_full(nbm, tmp_path)
        assert len(data_m['deck']['slides']) == 38, (cid, len(data_m['deck']['slides']))
        mut = copy.deepcopy(datas)
        mut['l17'] = data_m
        assert _vis193_17_problems(mut, manifest, m26), f'снятие slide с {cid} не поймано'
    # переставить новый md-слайд vis26-17-gray в другую позицию → красный
    nbm = copy.deepcopy(_nb())
    cs = nbm['cells']
    i = next(k for k, c in enumerate(cs) if _cell_id(c) == 'vis26-17-gray')
    cell = cs.pop(i)
    j = next(k for k, c in enumerate(cs) if _cell_id(c) == 'b17b-intro')
    cs.insert(j, cell)
    data_m = _build_data_full(nbm, tmp_path)
    mut = copy.deepcopy(datas)
    mut['l17'] = data_m
    assert _vis193_17_problems(mut, manifest, m26), 'перестановка vis26-17-gray не поймана'


# ---------------------------------------------------------------- VIS-194.17: тексты, численность, фигуры

def _vis194_17_problems(nb, build):
    problems = []
    cells = nb['cells']
    if len(cells) != 108:
        problems.append(f'ячеек {len(cells)} != 108')
    ids = [_cell_id(c) for c in cells if _cell_id(c)]
    if len(ids) != 108 or len(set(ids)) != 108:
        problems.append(f'id {len(ids)}/{len(set(ids))} != 108 уникальных')
    base = _base_cells(nb)
    if len(base) != 76:
        problems.append(f'базовых ячеек {len(base)} != 76')
    marked = [c for c in cells if (c.get('metadata') or {}).get('slideshow')]
    if len(marked) != 43:
        problems.append(f'меток {len(marked)} != 43')
    kinds = Counter((c.get('metadata') or {})['slideshow'].get('slide_type') for c in marked)
    if dict(kinds) != {'slide': 39, 'fragment': 4}:
        problems.append(f'метки {dict(kinds)} != 39 slide + 4 fragment')
    new_cells = [c for c in cells if _cell_id(c) in NEW_MD]
    if len(new_cells) != 32:
        problems.append(f'новых md-ячеек {len(new_cells)} != 32')
    marked_base = [c for c in marked if _cell_id(c) not in NEW_MD]
    if len(marked_base) != 11:
        problems.append(f'помеченных существующих {len(marked_base)} != 11')
    if sum(1 for c in new_cells if (c.get('metadata') or {}).get('slideshow', {}).get('only') is True) != 32:
        problems.append('не у всех новых md-ячеек slideshow.only == True')
    for cid, kind in OLD_MARKS.items():
        c = _by_id(cells, cid)
        if c is None or (c.get('metadata') or {}).get('slideshow') != {'slide_type': kind}:
            problems.append(f'{cid}: метка существующей ячейки != {kind}')
    spec_md = _spec_md()
    if set(spec_md) != set(NEW_MD):
        problems.append(f'эталон §4 распознан не полностью: {sorted(set(spec_md) ^ set(NEW_MD))}')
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
        if NEW_KINDS[cid] == 'slide':
            if not lines or lines[0] != f'**{LEADS[cid]}**':
                problems.append(f'{cid}: первая строка не bold-лид **{LEADS[cid]}**')
            if len(lines) < 3 or lines[1] != '':
                problems.append(f'{cid}: после лида не пустая строка')
            if any(not ln.startswith('- ') for ln in lines[2:] if ln.strip()):
                problems.append(f'{cid}: не все строки после лида — пункты списка')
            bullets = sum(1 for ln in lines if ln.startswith('- '))
        else:
            if any(not ln.startswith('- ') for ln in lines if ln.strip()):
                problems.append(f'{cid}: фрагмент не целиком из пунктов списка')
            bullets = sum(1 for ln in lines if ln.startswith('- '))
        if re.search(r'^\s{0,3}#{1,6}\s', text or '', re.M):
            problems.append(f'{cid}: ATX-заголовок в новой md-ячейке')
        if not (3 <= bullets <= 5):
            problems.append(f'{cid}: пунктов {bullets} вне 3–5')
        if build._text_chars(text) != NEW_TC[cid]:
            problems.append(f'{cid}: text_chars != {NEW_TC[cid]}')
        pos = cells.index(c)
        prev = _cell_id(cells[pos - 1]) if pos > 0 else None
        if prev != AFTER[cid] or after != AFTER[cid]:
            problems.append(f'{cid}: стоит не сразу после {AFTER[cid]} (после {prev})')
    all_text = '\n'.join(_src(_by_id(cells, cid) or {}) for cid in NEW_MD)
    toks = set(TOKEN_RX.findall(all_text))
    if len(NUM_SOURCES) != NUM_TOKENS:
        problems.append(f'NUM_SOURCES: токенов {len(NUM_SOURCES)} != {NUM_TOKENS}')
    for tok, idx in NUM_SOURCES.items():
        if _num_norm(tok) not in _base_text(idx, nb):
            problems.append(f'число {tok!r} не подтверждено источником c{idx}')
        if tok not in toks:
            problems.append(f'токен {tok!r} из NUM_SOURCES не встречается в тезисах')
    extra = sorted(toks - set(NUM_SOURCES) - EXCLUDED_TOKENS)
    if extra:
        problems.append(f'числовые токены без источника: {extra}')
    return problems


def _manifest_17_problems(cur, old):
    """Манифест l17 после перевыгонки: только sha/cache; содержимое (figures, имена, sha, tool/requirements/docker)
    == PKG_BASE; переименований нет."""
    problems = []
    if len(cur['figures']) != 19 or len(cur.get('interact') or []) != 0:
        problems.append(f'l17: figures/interact {len(cur.get("figures", []))}/{len(cur.get("interact") or [])} != 19/0')
        return problems
    if cur['tool_sha256'] != old['tool_sha256'] or cur['tool_sha256'] != TOOL_SHA:
        problems.append('l17: tool_sha256 изменился')
    for k in ('requirements_sha256', 'docker_image_id'):
        if cur[k] != old[k]:
            problems.append(f'l17: {k} изменился')
    if cur['figures'] != old['figures']:
        problems.append('l17: figures изменились (переименований/новых фигур быть не должно)')
    if cur.get('interact') != old.get('interact'):
        problems.append('l17: interact изменились')
    if sorted(_man_files_17(cur)) != sorted(_man_files_17(old)):
        problems.append('l17: набор имён файлов изменился')
    return problems


def test_194_17_texts_composition_figures(built_site):
    """VIS-194.17: 39 слайдов §2 (title/layout/tc/frag/cells/figs/section; hero == []); 108 ячеек, 108 id, 43 метки
    (39 slide + 4 fragment; 11 существующих + 32 новых md), 76 + 32; 32 тезиса == §4 (sha/tc/bold-лид у slide,
    пункты 3–5, без ATX, якорь after); NUM_SOURCES 110 токенов подтверждены source+outputs базовых ячеек, лишних нет;
    новых фигур нет (манифест l17: 19 figures / 0 interact, содержимое == PKG_BASE, переименований нет); static-файлы +
    numbers.md + report + baseline + preview байт-в-байт PKG_BASE. Детекторы: подмена числа/тезиса, удаление пункта,
    6 пунктов, ATX, лишняя/снятая метка, сдвинутый якорь, чужая sha — красные."""
    m26 = _m26()
    viz = _mod('viz_vis26_17_194', TESTS / 'test_VIZ_figures.py')
    _, _manifest, datas = m26._env(built_site)
    d = datas['l17']
    slides = d['deck']['slides']
    by_i = {c['i']: c for c in d['cells']}
    assert len(slides) == 39
    assert [s['text_chars'] for s in slides] == TC
    assert [s['fragments'] for s in slides] == FRAGMENTS
    assert [s['figures'] for s in slides] == FIGS
    assert [s['title'] for s in slides] == TITLES
    assert [s['layout'] for s in slides] == LAYOUTS
    assert [s['section'] for s in slides] == SECTIONS
    assert len(d['cells']) == 108
    for n, ids_ in CARDS.items():
        got = [by_i[i].get('id') for i in slides[n]['cells']]
        assert got == ids_, (n, got)
    heroes = [(s['n'], next(by_i[i]['id'] for i in s['cells'] if by_i[i].get('figures')))
              for s in slides if s['layout'] == 'hero']
    assert heroes == []
    build = _mod('env_build_vis26_17_194', ROOT / 'env' / 'build.py')
    for s in slides:
        md = [by_i[i].get('source') or '' for i in s['cells'] if by_i[i].get('type') == 'markdown']
        assert sum(build._text_chars(x) for x in md) == s['text_chars'], s['n']
    nb = _nb()
    got = _vis194_17_problems(nb, build)
    assert got == [], got[:12]
    man = json.loads((FIG / 'l17' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l17/manifest.json').decode('utf-8'))
    assert _manifest_17_problems(man, base_man) == [], _manifest_17_problems(man, base_man)[:5]
    assert sorted(f['cell'] for f in man['figures']) == sorted(f['cell'] for f in base_man['figures'])
    for f in man['figures']:
        assert f['cell'] not in NEW_MD
        for side_key in ('light', 'dark'):
            rel = f'figures/l17/{f[side_key]}'
            cur_b = (ROOT / rel).read_bytes()
            assert hashlib.sha256(cur_b).hexdigest() == f[f'{side_key}_sha256'], rel
            assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    for name in sorted(set(_man_files_17(base_man))):
        rel = f'figures/l17/{name}'
        cur_b = (ROOT / rel).read_bytes()
        assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    assert (ROOT / 'figures/l17/numbers.md').read_bytes() == \
        _git_bytes(PKG_BASE, 'figures/l17/numbers.md'), 'figures/l17/numbers.md: не байт-в-байт PKG_BASE'
    assert hashlib.sha256((ROOT / 'tests/fixtures/viz-figures-baseline.json').read_bytes()).hexdigest() == BASELINE_SHA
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
    c = _by_id(mut['cells'], 'vis26-17-platform-parts')
    c['source'] = [x.replace('30', '31') for x in c['source']]
    assert c['source'] != _by_id(nb['cells'], 'vis26-17-platform-parts')['source']
    assert _vis194_17_problems(mut, build), 'подмена числа тезиса не поймана'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-17-platform')
    c['source'] = c['source'][:2] + c['source'][3:]
    assert _vis194_17_problems(mut, build), 'удаление пункта не поймано'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-17-platform')
    c['source'] = c['source'][:-1] + ['- шестой пункт\n', c['source'][-1]]
    assert _vis194_17_problems(mut, build), '6 пунктов (>5) не поймано'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-17-platform-parts')
    c['source'] = ['### Зачем\n', '\n'] + list(c['source'])
    assert _vis194_17_problems(mut, build), 'ATX-заголовок в новой md не пойман'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'cell-001').setdefault('metadata', {})['slideshow'] = {'slide_type': 'slide'}
    assert _vis194_17_problems(mut, build), 'лишняя метка (cell-001) не поймана'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'cell-000')['metadata'].pop('slideshow', None)
    assert _vis194_17_problems(mut, build), 'снятая метка (cell-000) не поймана'
    mut = copy.deepcopy(nb)
    cs = mut['cells']
    i = next(k for k, c in enumerate(cs) if _cell_id(c) == 'vis26-17-platform')
    cs[i], cs[i - 1] = cs[i - 1], cs[i]
    assert _vis194_17_problems(mut, build), 'сдвиг якоря vis26-17-platform не пойман'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'vis26-17-platform-parts')['metadata']['id'] = 'vis26-17-xx'
    assert _vis194_17_problems(mut, build), 'подмена id не поймана'


# ---------------------------------------------------------------- VIS-194.17 (Chrome): замер 17

@pytest.fixture(scope='module')
def facts26_17(built_site):
    """Chrome-замер 17 (40 слайдов, 1280×900): факты страницы `_PAGE_JS` test_VIS19 (как facts26_11)."""
    v19 = _mod('vis19_for_vis26_17', TESTS / 'test_VIS19.py')
    env26 = pytest.importorskip('test_ENV26')
    if not env26._find_browser():
        pytest.skip('нет headless-браузера')
    env_dir, _manifest, _datas = _m26()._env(built_site)
    facts = {}
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            for n in range(39):
                v19._open_slide(env26, cdp, origin, 'l17', n)
                facts[str(n)] = env26._evaluate(cdp, v19._PAGE_JS)
    out = ROOT / 'site_out' / 'vis26-17-shots'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'tester-browser-facts.json').write_text(json.dumps(facts, ensure_ascii=False), encoding='utf-8')
    return facts


def test_vis194_17_browser_fill_overflow(built_site, facts26_17):
    """VIS-194.17 (Chrome 39 слайдов, 1280×900): порог fill.min_ratio = 0,5 не понижен; fill < 0,5 у не-title —
    ровно FILL_DEBT_17 (по факту замера, минимум FILL_MIN_17); авто-ужатия у SHRUNK_OK_17 / SHRUNK_TITLE_17;
    переполнений/горизонтального скролла нет (`_page_contract_problems` == []); minNonScript = 20;
    bodyClientWidth = 1824; точки 40, «N / 40», block-label == section; hero нет; пилотные реестры 02/16 не расширены."""
    tokens = json.loads((ROOT / 'design' / 'tokens.json').read_text(encoding='utf-8'))
    assert tokens['slide']['fill']['min_ratio'] == 0.5, 'порог fill.min_ratio понижен'
    v19 = _mod('vis19_for_vis26_17_det', TESTS / 'test_VIS19.py')
    facts = facts26_17
    assert len(facts) == 39, len(facts)
    assert Counter(f['layout'] for f in facts.values()) == {'title': 7, 'text': 32}
    assert v19._page_contract_problems({'l17': facts}, tokens, tokens['slide']['font']['min']) == []
    got_fill = {int(k) for k, f in facts.items()
                if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
    assert got_fill == set(FILL_DEBT_17), sorted(got_fill)
    fills = {int(k): f['fill'] for k, f in facts.items() if f['layout'] != 'title'}
    assert round(min(fills.values()), 3) == FILL_MIN_17, min(fills.values())
    assert {k for k, v in fills.items() if round(v, 3) == FILL_MIN_17} == set(FILL_MIN_SLIDES_17)
    shrunk = {int(k): f['bodyVar'] for k, f in facts.items() if f['bodyVar'] != '32px'}
    assert shrunk == SHRUNK_OK_17, shrunk
    shrunk_title = {int(k): f['titleVar'] for k, f in facts.items() if f['titleVar'] != '48px'}
    assert shrunk_title == SHRUNK_TITLE_17, shrunk_title
    for k, f in facts.items():
        if int(k) not in SHRUNK_OK_17:
            assert f['bodyVar'] == '32px', k
        if int(k) not in SHRUNK_TITLE_17:
            assert f['titleVar'] == '48px', k
    assert min(f['minNonScript'] for f in facts.values()) == 20
    assert {f['bodyClientWidth'] for f in facts.values()} == {1824}
    _env_dir, _manifest, datas = _m26()._env(built_site)
    for n in range(39):
        f = facts[str(n)]
        assert f['dots'] == 39 and f['numText'] == f'{n + 1} / 39', (n, f.get('dots'), f.get('numText'))
        assert f['blockText'] == datas['l17']['deck']['slides'][n]['section'], n
    assert sum(1 for f in facts.values() if f['layout'] == 'hero') == 0
    # пилотные реестры 02/16 не расширены
    assert set(v19.FILL_BASELINE) == {'l02', 'l16'} and set(v19.SHRUNK_OK) == {'l02', 'l16'}
    assert set(v19.FIGURE_TEXT_DEBT) == {'l02', 'l16'}
    # детекторы: рост долга, новое сжатие, переполнение — красные
    mut = copy.deepcopy(facts)
    mut['3']['fill'] = 0.51      # слайд 3 — сокращение fill-долга
    grown = {int(k) for k, f in mut.items()
             if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
    assert grown != set(FILL_DEBT_17), 'рост fill-долга вне FILL_DEBT_17 не пойман'
    mut = copy.deepcopy(facts)
    mut['3']['bodyVar'] = '28px'
    assert {int(k): f['bodyVar'] for k, f in mut.items() if f['bodyVar'] != '32px'} != SHRUNK_OK_17, \
        'новое сжатие не поймано'
    mut = copy.deepcopy(facts)
    mut['3']['indicator'] = True
    assert v19._page_contract_problems({'l17': mut}, tokens, tokens['slide']['font']['min']), \
        'переполнение слайда не поймано'


# ---------------------------------------------------------------- VIS-195.17: производство

def _vis195_17_problems(nb, ai):
    problems = []
    cells = nb['cells']
    ids = [_cell_id(c) for c in cells if _cell_id(c)]
    if len(cells) != 108 or len(ids) != 108 or len(set(ids)) != 108:
        problems.append(f'ячеек/id {len(cells)}/{len(ids)}/{len(set(ids))} != 108/108/108')
    base = _base_cells(nb)
    if len(base) != 76:
        problems.append(f'базовых ячеек {len(base)} != 76')
    marked = [c for c in cells if (c.get('metadata') or {}).get('slideshow')]
    if len(marked) != 43:
        problems.append(f'меток {len(marked)} != 43')
    if Counter((c.get('metadata') or {})['slideshow'].get('slide_type') for c in marked) != {'slide': 39, 'fragment': 4}:
        problems.append('метки не 39 slide + 4 fragment')
    for cid, kind in OLD_MARKS.items():
        c = _by_id(cells, cid)
        if c is None or (c.get('metadata') or {}).get('slideshow') != {'slide_type': kind}:
            problems.append(f'{cid}: метка != {kind}')
    ins = {cid for _, cid in ai.PINNED_EDITS_VIS26['new']}
    if not set(NEW_MD) <= ins or not ins <= set(ai.INSERTED_CELL_IDS):
        problems.append('новые id VIS-26 (32) не в INSERTED_CELL_IDS')
    if ai.VIS26_KEYS != ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17']:
        problems.append(f'VIS26_KEYS {ai.VIS26_KEYS} != [01, 16, 03…15, 17]')
    if len(ai.PINNED_EDITS_VIS26['marks']) != 191 or len(ai.PINNED_EDITS_VIS26['new']) != 303 \
            or ai.PINNED_EDITS_VIS26['cells'] != {}:
        problems.append('слой VIS-26 не 0 cells / 191 marks / 303 new')
    if {k for k, _ in ai.PINNED_EDITS_VIS26['marks']} != {'01', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'}:
        problems.append('marks VIS-26 должны быть у 01, 03, 04, 05, 06, 07, 08, 09, 10, 11, 12, 13, 14, 15 и 17')
    if {k for k, _ in ai.PINNED_EDITS_VIS26['new']} != {'01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'}:
        problems.append('new VIS-26 должны быть у 01, 16, 03, 04, 05, 06, 07, 08, 09, 10, 11, 12, 13, 14, 15 и 17')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['marks'].items() if k == '17') != 11:
        problems.append('меток 17 в слое != 11')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['new'].items() if k == '17') != 32:
        problems.append('новых 17 в слое != 32')
    marks_by = Counter(k for k, _ in ai.PINNED_EDITS_VIS26['marks'])
    if dict(marks_by) != {'01': 24, '03': 21, '04': 13, '05': 19, '06': 18, '07': 14, '08': 9, '09': 9, '10': 11, '11': 5, '12': 8, '13': 10, '14': 11, '15': 8, '17': 11}:
        problems.append(f'слой VIS-26: marks по занятиям {dict(marks_by)} != 24+21+13+19+18+14+9+9+11+5+8+10+11+8+11')
    new_by = Counter(k for k, _ in ai.PINNED_EDITS_VIS26['new'])
    if dict(new_by) != {'01': 28, '16': 2, '03': 25, '04': 22, '05': 21, '06': 25, '07': 19, '08': 30, '09': 9,
                        '10': 14, '11': 15, '12': 9, '13': 17, '14': 18, '15': 17, '17': 32}:
        problems.append(f'слой VIS-26: new по занятиям {dict(new_by)} != 28/2/25/22/21/25/19/30/9/14/15/9/17/18/17/32')
    types_by = Counter(r['cell_type'] for r in ai.PINNED_EDITS_VIS26['new'].values())
    if dict(types_by) != {'markdown': 300, 'code': 3}:
        problems.append(f'слой VIS-26: new по типам {dict(types_by)} != 300 markdown + 3 code')
    if ai._pinned_vis26_layer_errors(ai.resolve_base()) != []:
        problems.append(f'слой VIS-26 красный: {ai._pinned_vis26_layer_errors(ai.resolve_base())[:3]}')
    if ai._pinned_vis26_new_cell_errors('t', '17', nb, ai._pinned_vis26_new_cells('17')) != []:
        problems.append('новые ячейки 17 не проходят _pinned_vis26_new_cell_errors')
    for cid in NEW_MD:
        rec = ai.PINNED_EDITS_VIS26['new'].get(('17', cid))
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
        anc = _by_id(cells, AFTER[cid])
        want_after = (anc.get('id') if anc else None) or AFTER[cid]
        if rec.get('after') != want_after:
            problems.append(f'{cid}: якорь слоя {rec.get("after")!r} != {want_after!r}')
    for rid, kind in OLD_MARKS.items():
        c = _by_id(cells, rid)
        ai_rid = (c.get('id') if c else None) or rid
        rec = ai.PINNED_EDITS_VIS26['marks'].get(('17', ai_rid))
        if rec is None or rec.get('slideshow') != {'slide_type': kind}:
            problems.append(f'{rid}: метка слоя VIS-26 не {kind}')
    return problems


def test_vis195_17_production(built_site):
    """VIS-195.17: 108 ячеек, 108 id, 43 метки (39 slide + 4 fragment; 11 существующих + 32 новых md); слой VIS-26:
    keys [01,16,03…15,17], cells {}, marks 191 (…+11 у 17), new 303 (…+32 md у 17),
    `_pinned_vis26_layer_errors` == [], `core_files_errors(17)` не применяется; манифест l17: 19 figures / 0 interact,
    `_verify_lesson` == [], notebook_sha256 == sha ноутбука (новый), cache_key сходится (новый), tool/requirements/docker
    прежние; static-файлы + numbers.md + report + baseline + preview байт-в-байт PKG_BASE; ADR 0047 рев. 34, 0034 рев. 27,
    0048 + VIS-26 пакет 17; отчёт 212/206/6/35/400/25/1262, aspect 140/375; allowlist 509; tests/README обновлён.
    Детекторы: подмена sha тезиса/манифеста/ревизии — красные."""
    import _facts
    import allowlist_registry as reg
    ai = _mod('ai_vis26_17', TESTS / 'test_AI_core_untouched.py')
    figbuild = _mod('fig_build_vis26_17', FIG / 'build.py')
    viz = _mod('viz_vis26_17', TESTS / 'test_VIZ_figures.py')
    nb = _nb()
    base = _base_nb()
    got = _vis195_17_problems(nb, ai)
    assert got == [], got[:12]
    cur_old = _base_cells(nb)
    assert len(cur_old) == 76 and len(base['cells']) == 76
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
    assert len(ai.PINNED_EDITS_VIS09C) == 39 and len(ai.PINNED_EDITS_VIS09F['cells']) == 19 \
        and len(ai.PINNED_EDITS_VIS09F['new']) == 2 and len(ai.PINNED_EDITS_VIS08A['cells']) == 46 \
        and len(ai.PINNED_EDITS_VIS08A['deleted']) == 4 and len(ai.PINNED_EDITS_VIS08A['files']) == 18 \
        and len(ai.PINNED_EDITS_VIS20['cells']) == 14 and len(ai.PINNED_EDITS_VIS20['new']) == 9 \
        and len(ai.PINNED_EDITS_VIS22['cells']) == 12 and len(ai.PINNED_EDITS_VIS17) == 1 \
        and ai.PINNED_EDITS_VIS25['cells'] == {} and len(ai.PINNED_EDITS_VIS25['marks']) == 16 \
        and len(ai.PINNED_EDITS_VIS25['new']) == 22 and len(ai.PINNED_EDITS_VIS07) == 8
    assert len(ai.PINNED_EDITS_VIS30['cells']) == 24 and len(ai.PINNED_EDITS_VIS30['marks']) == 24 \
        and len(ai.PINNED_EDITS_VIS30['new']) == 23
    man = json.loads((FIG / 'l17' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l17/manifest.json').decode('utf-8'))
    assert _manifest_17_problems(man, base_man) == [], _manifest_17_problems(man, base_man)[:5]
    assert man['tool_sha256'] == TOOL_SHA and man['tool_sha256'] == _facts.tool_sha()
    nb_sha = hashlib.sha256(NB17.read_bytes()).hexdigest()
    assert nb_sha == NEW_SHA17 and nb_sha != OLD_SHA17 and man['notebook_sha256'] == nb_sha
    assert man['requirements_sha256'] == base_man['requirements_sha256']
    assert man['docker_image_id'] == base_man['docker_image_id']
    key = figbuild._cache_key(man['notebook_sha256'], man['requirements_sha256'], man['tool_sha256'],
                              man['docker_image_id'])
    assert man['cache_key'] == key and man['cache_key'] == NEW_CACHE17 and man['cache_key'] != OLD_CACHE17 \
        == base_man['cache_key']
    assert figbuild._manifest_ok(FIG / 'l17' / 'manifest.json', key)
    assert figbuild._verify_lesson('l17', figbuild._find_lesson('l17'), FIG / 'l17') == []
    diff = sorted(k for k in set(man) | set(base_man) if man.get(k) != base_man.get(k))
    assert set(diff) == {'cache_key', 'notebook_sha256'}, diff
    for name in sorted(set(_man_files_17(man))):
        rel = f'figures/l17/{name}'
        cur_b = (ROOT / rel).read_bytes()
        assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    assert (ROOT / 'figures/l17/numbers.md').read_bytes() == \
        _git_bytes(PKG_BASE, 'figures/l17/numbers.md'), 'figures/l17/numbers.md: не байт-в-байт PKG_BASE'
    assert hashlib.sha256((ROOT / 'tests/fixtures/viz-figures-baseline.json').read_bytes()).hexdigest() == BASELINE_SHA
    assert hashlib.sha256((ROOT / 'reports' / 'viz-figures.json').read_bytes()).hexdigest() == REPORT_SHA
    assert hashlib.sha256((ROOT / 'figures' / 'viz' / 'preview.html').read_bytes()).hexdigest() == PREVIEW_SHA
    report = json.loads((ROOT / 'reports' / 'viz-figures.json').read_text(encoding='utf-8'))
    assert report['totals'] == {'lessons_with_figures': 23, 'static_figures': 212, 'static_svg': 206,
                                'static_png_heavy': 6, 'interact_sets': 35, 'interact_frames_svg': 400,
                                'interact_ref_svg': 25, 'svg_files': 1262}, report['totals']
    assert (report.get('violations') or {}).get('aspect_non_d3') == {'static': 140, 'interact': 375}
    assert report['fingerprint'] == REPORT_FP == _viz_fp(viz)
    # ADR
    assert _facts.adr_revision(47) == 34 and _facts.adr_revision(34) == 27
    adr47 = (DEC / '0047-visual-language.md').read_text(encoding='utf-8')
    adr34 = (DEC / '0034-lecture-environment.md').read_text(encoding='utf-8')
    adr48 = (DEC / '0048-slide-rules.md').read_text(encoding='utf-8')
    assert 'ревизия 34' in '\n'.join(adr47.splitlines()[:5])
    assert 'ревизия 27' in '\n'.join(adr34.splitlines()[:5])
    d8 = adr47.split('### D8', 1)[1].split('## Альтернативы', 1)[0]
    for tok in ('VIS-26, пакет 17', '39 слайдов', '108 ячеек', '43 метки', '32 новых md', '515', '112/382/2/19',
                'героев 19', 'VIS-26 marks 191 / new 303'):
        assert tok in d8, f'ADR 0047 D8: нет «{tok}»'
    d31 = adr34.split('### D3.1', 1)[1].split('### D4', 1)[0]
    for tok in ('VIS-26, пакет 17', '39 слайдов', '108 ячеек', '43 метки', '32 новых md', '515', '112/382/2/19',
                '11 секций'):
        assert tok in d31, f'ADR 0034 D3.1: нет «{tok}»'
    for tok in ('VIS-26, пакет 17', 'VIS-193.17', 'VIS-196.17', 'FILL_DEBT_17', '39 слайдов', '108 ячеек',
                'SHRUNK_OK_17', '112/382/2/19', 'slides-only'):
        assert tok in adr48, f'ADR 0048: нет «{tok}»'
    env01 = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    assert reg.registry_problems(env01) == [] and reg.block_problems(env01, 'VIS-26') == []
    assert len(reg.flatten(reg.BLOCKS)) == 509   # VIS-21: +4 rx (блок VIS-21 перед VIS-18)
    readme = (TESTS / 'README.md').read_text(encoding='utf-8')
    assert 'test_VIS26_17.py' in readme and 'VIS-26, пакет 17' in readme
    # --- детекторы
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-17-platform-parts')
    c['source'] = [x.replace('30', '31') for x in c['source']]
    assert _vis195_17_problems(mut, ai), 'подмена sha нового тезиса (17) не поймана'
    ai2 = _mod('ai_vis26_17_b', TESTS / 'test_AI_core_untouched.py')
    ai2.PINNED_EDITS_VIS26['new'][('17', 'vis26-17-platform-parts')]['sha256'] = '0' * 64
    assert ai2._pinned_vis26_layer_errors(ai2.resolve_base()), 'подмена sha записи VIS-26 (17) не поймана'
    ai3 = _mod('ai_vis26_17_c', TESTS / 'test_AI_core_untouched.py')
    ai3.INSERTED_CELL_IDS = frozenset(x for x in ai3.INSERTED_CELL_IDS if x != 'vis26-17-platform-parts')
    assert ai3._pinned_vis26_layer_errors(ai3.resolve_base()), 'удаление id 17 из INSERTED_CELL_IDS не поймано'
    bad = copy.deepcopy(man)
    bad['notebook_sha256'] = '0' * 64
    assert bad['cache_key'] != figbuild._cache_key(bad['notebook_sha256'], bad['requirements_sha256'],
                                                   bad['tool_sha256'], bad['docker_image_id']), \
        'подмена notebook_sha256 манифеста l17 не поймана'
    tmp = ROOT / 'site_out' / 'vis26-17-shots' / 'tmp'
    tmp.mkdir(parents=True, exist_ok=True)
    p = tmp / 'manifest-bad.json'
    p.write_text(json.dumps(bad), encoding='utf-8')
    assert not figbuild._manifest_ok(p, bad.get('cache_key') or ''), 'подмена notebook_sha256 манифеста не поймана'
    bad = copy.deepcopy(man)
    bad['cache_key'] = '0' * 64
    assert not figbuild._manifest_ok(FIG / 'l17' / 'manifest.json', bad['cache_key']), 'STALE cache_key не пойман'
    assert _facts.adr_revision_of(adr47.replace('ревизия 34', 'ревизия 33', 1)) == 33
    assert _facts.adr_revision_of(adr34.replace('ревизия 27', 'ревизия 26', 1)) == 26


# ---------------------------------------------------------------- VIS-196.17: границы

REBASE_NODES_17 = [
    'tests/test_VIS26_08.py', 'tests/test_VIS26_11.py', 'tests/test_VIS26_17.py',
    'tests/test_AI_core_untouched.py', 'tests/test_VIS26.py', 'tests/test_VIS26_01.py', 'tests/test_VIS26_16.py',
    'tests/test_VIS26_03.py', 'tests/test_VIS26_04.py', 'tests/test_VIS26_05.py', 'tests/test_VIS26_06.py',
    'tests/test_VIS26_07.py', 'tests/test_VIS26_09.py', 'tests/test_VIS26_10.py', 'tests/test_VIS26_12.py',
    'tests/test_VIS26_13.py', 'tests/test_VIS26_14.py', 'tests/test_VIS26_15.py', 'tests/test_VIS30.py',
    'tests/test_VIS09b.py', 'tests/test_VIS09c.py', 'tests/test_VIS09d.py', 'tests/test_VIS09e.py', 'tests/test_VIS09f.py',
    'tests/test_VIS11.py', 'tests/test_VIS13.py', 'tests/test_VIS16.py', 'tests/test_VIS17.py',
    'tests/test_VIS18.py', 'tests/test_VIS19.py', 'tests/test_VIS20.py', 'tests/test_VIS22.py',
    'tests/test_VIS25.py', 'tests/test_VIS27.py', 'tests/test_VIS28.py', 'tests/test_VIS08a.py',
    'tests/README.md', 'tests/test_VIS21.py', 'tests/test_VIS23.py', 'tests/test_VIS24.py',
    'tests/test_VIS29.py', 'tests/test_VIS07.py', 'tests/test_ENV06.py', 'tests/test_ENV40.py',
    'tests/test_ENV67.py', 'tests/test_ENV31.py', 'tests/test_ENV33.py', 'tests/test_ENV57c.py',
    'tests/test_VIS136.py', 'tests/_facts.py',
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
    r'^1\. Дизайн и анализ экспериментов/17\.[^/]+/lecture\.ipynb$',
    r'^figures/l17/manifest\.json$',
    r'^specs/VIS-26-17\.md$',
    r'^tests/test_VIS26_17\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-17\.md$',
    r'^reports/cycles/VIS-26-17-round-\d+\.json$',
    r'^tests/README\.md$',
    r'^(IMPROVEMENT-BACKLOG\.md|docs/PROGRESS\.md)$',
    r'^docs/decisions/(0034-lecture-environment|0047-visual-language|0048-slide-rules|0049-slides-only-layer)\.md$',
    r'^tests/(test_VIS26(_01|_16|_03|_04|_05|_06|_07|_08|_09|_10|_11|_12|_13|_14|_15|_17)?|test_AI_core_untouched|'
    r'test_VIS30|test_VIS17|test_VIS16|test_VIS09b|test_VIS09c|test_VIS09d|test_VIS09e|test_VIS09f|test_VIS11|'
    r'test_VIS13|test_VIS18|test_VIS19|test_VIS20|test_VIS22|test_VIS25|test_VIS27|test_VIS28|test_VIS08a|'
    r'test_VIS21|test_VIS23|test_VIS24|test_VIS29|test_VIS07|test_ENV06|test_ENV40|test_ENV67|test_ENV31|'
    r'test_ENV33|test_ENV57c|test_VIS136|_facts)\.py$',
]


def _git(*args):
    r = subprocess.run(['git', *args], cwd=ROOT, capture_output=True)
    return r.stdout


def test_vis196_17_boundaries(built_site):
    """VIS-196.17: дифф от PKG_BASE ('4349ab1d') ⊆ разрешённых путей §7; ноутбуки других занятий и практики равны
    PKG_BASE; существующие 76 ячеек 17 (cell_type/source/outputs/execution_count/id) байт-в-байт, metadata байт-в-байт
    кроме slideshow у 11 (все slide), прочих меток нет; 32 новых md — ровно {cell_type, metadata{id, slideshow}, source}
    без top-level id; l17-sources последняя; TOC 28 пунктов (27 блоков), чтение 23; figures/l17 изменён только
    manifest.json; замороженные области не тронуты; assert'ы ре-бейзлайн-узлов не уменьшены; слой и мастер не ослаблены."""
    FOREIGN = ('docs/design/course-presentation.docx', 'docs/design/course-presentation.md', 'docs/design/course-presentation.pdf')
    VOICE_FOREIGN = ('docs/design/README.md', 'docs/design/voice-defense-service.md')

    def _voice_foreign(p):
        return p.startswith('docs/design/voice-defense/') or p.startswith('research/voice-agent/') or p in VOICE_FOREIGN

    changed = [x for x in _git('diff', '--name-only', PKG_BASE).decode('utf-8').splitlines()
               if x and x not in FOREIGN and not _voice_foreign(x)]
    outside = sorted(x for x in changed if not any(re.match(rx, x) for rx in ALLOWED_DIFF_RX))
    assert outside == [], f'дифф пакета 17 вне разрешённых путей §7: {outside}'
    nb17_rel = NB17.relative_to(ROOT).as_posix()
    changed_lec = [x for x in _git('diff', '--name-only', PKG_BASE, '--', '1. Дизайн и анализ экспериментов')
                   .decode('utf-8').splitlines() if x]
    assert changed_lec == sorted([nb17_rel, next(COURSE.glob('01*/lecture.ipynb')).relative_to(ROOT).as_posix(), next(COURSE.glob('02*/lecture.ipynb')).relative_to(ROOT).as_posix(), next(COURSE.glob('04*/lecture.ipynb')).relative_to(ROOT).as_posix()]), f'тронуты другие занятия: {changed_lec}'
    assert [x for x in changed_lec if 'practice.ipynb' in x] == []
    assert [x for x in _git('diff', '--name-only', PKG_BASE, '--', 'research').decode('utf-8').splitlines()
            if x and not x.startswith('research/voice-agent/')] == []
    assert [x for x in _git('diff', '--name-only', PKG_BASE, '--', 'docs/design').decode('utf-8').splitlines()
            if x and not x.startswith('docs/design/course-presentation.') and not _voice_foreign(x)] == []
    assert _git('diff', '--name-only', PKG_BASE, '--', 'tests/test_B13h.py').decode('utf-8').strip() == ''
    nb = _nb()
    base = _base_nb()
    cur = _base_cells(nb)
    assert len(cur) == 76 and len(base['cells']) == 76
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
    assert len(new_cells) == 32
    for c in new_cells:
        cid = _cell_id(c)
        assert set(c) == {'cell_type', 'metadata', 'source'}, sorted(set(c))
        assert c['cell_type'] == 'markdown'
        assert set(c['metadata']) == {'id', 'slideshow'} and c['metadata']['slideshow'] == \
            {'slide_type': NEW_KINDS[cid], 'only': True}
        assert 'id' not in c
        assert not re.search(r'^\s{0,3}#{1,6}\s', _src(c), re.M)
    for cid in tuple(SERVICE_IDS) + tuple(HEAVY_IDS):
        by = _by_id(nb['cells'], cid)
        assert by is not None and (by.get('metadata') or {}).get('slideshow') is None, cid
    for c in nb['cells']:
        if c.get('cell_type') == 'code':
            assert (c.get('metadata') or {}).get('slideshow') is None, _cell_id(c)
    ids = [_cell_id(c) for c in nb['cells']]
    assert ids[-1] == 'l17-sources' and ids[-2] == 'b17c-infra'
    # TOC 28 пунктов (27 блоков), чтение 23, групп ENV-06 17 — 0
    build = _mod('env_build_vis26_17_196', ROOT / 'env' / 'build.py')
    data = build.build_lesson_data(copy.deepcopy(nb), type('L', (), {'id': 'x', 'slug': 'x'})())
    assert len(data['slides']) == BASE_READING
    m26 = _m26()
    assert len(m26._blocks(data)) == BASE_BLOCKS and len(m26._required(data, 'l17')) == 24
    assert [s['title'] for s in data['deck']['slides']] == TITLES
    assert len(data['deck']['slides']) == 39
    assert len(data['cells']) == 108
    assert len(data.get('groups') or []) == 7, data.get('groups')
    # figures/l17: только manifest.json
    actual_changed = {x for x in _git('diff', '--name-only', PKG_BASE, '--', 'figures/l17')
                      .decode('utf-8').splitlines() if x}
    assert actual_changed == {'figures/l17/manifest.json'}, sorted(actual_changed)
    cur_man = json.loads((FIG / 'l17' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l17/manifest.json').decode('utf-8'))
    assert _manifest_17_problems(cur_man, base_man) == []
    # замороженные области
    frozen = [x for x in _git('diff', '--name-only', PKG_BASE, '--', 'course_viz', 'env', 'design', 'site', 'data',
                              'figures/runner.py', 'figures/build.py', 'figures/restyle.py', 'figures/restyle_gif.py',
                              'figures/palette.py', 'specs/VIS-19.md', 'specs/VIS-20.md', 'specs/VIS-22.md',
                              'specs/VIS-25.md', 'specs/VIS-27.md', 'specs/VIS-28.md', 'specs/VIS-26.md',
                              'tests/test_B13h.py', 'research', 'docs/design')
              .decode('utf-8').splitlines() if x]
    frozen = [x for x in frozen if x not in FOREIGN and not _voice_foreign(x)]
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
    assert frozen == [], f'замороженные пути тронуты: {frozen[:10]}'
    tests_changed = sorted(x for x in _git('diff', '--name-only', PKG_BASE, '--', 'tests').decode('utf-8').splitlines() if x)
    assert set(tests_changed) <= set(REBASE_NODES_17), sorted(set(tests_changed) - set(REBASE_NODES_17))
    # assert'ы ре-бейзлайн-узлов не уменьшены
    for rel in REBASE_NODES_17:
        cur_txt = (ROOT / rel).read_text(encoding='utf-8', errors='replace') if (ROOT / rel).is_file() else ''
        base_txt = _git('show', f'{PKG_BASE}:{rel}').decode('utf-8', 'replace')
        if base_txt:
            assert len(re.findall(r'\bassert\b', cur_txt)) >= len(re.findall(r'\bassert\b', base_txt)), rel
    # слой и мастер не ослаблены
    ai = _mod('ai_vis26_17_196', TESTS / 'test_AI_core_untouched.py')
    assert ai._pinned_vis26_layer_errors(ai.resolve_base()) == []
    assert ai._pinned_vis07_layer_errors(ai.resolve_base()) == []
    assert ai._pinned_vis20_layer_errors(ai.resolve_base()) == []
    assert ai.VIS26_KEYS == ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'] \
        and len(ai.PINNED_EDITS_VIS26['new']) == 303 and len(ai.PINNED_EDITS_VIS26['marks']) == 191
    assert m26.VIS26_DONE.get('17') == 'VIS-26' and '17' not in m26.VIS26_DEBT
    assert m26.VIS26_DEBT == {}
    assert len(m26.VIS26_DONE) == 17
    assert m26.VIS26_ALIASES['17'] == {'Проверять все пары?': (17, ('Проверять все пары', 'порог'))}
    mut = copy.deepcopy(data)
    mut['deck']['slides'][38]['title'] = 'чужой титул'
    mut['deck']['slides'][38]['section'] = 'чужой блок'
    assert m26._covered_map(mut, 'l17')['Если результат «серый»'] is None, \
        'мастер не ловит пропажу покрытия 17'


def test_vis196_17_reading_digest():
    """VIS-195.17 (чтение = база): digest чтения 17 (76 видимых ячеек) == bb8a46fb… (VIS-30)."""
    v30 = _mod('vis30_for_vis26_17', TESTS / 'test_VIS30.py')
    data = _build_data(_nb())
    dg, nvis = v30._reading_digest(data)
    assert (dg, nvis) == (READ_DIGEST_17, 76)
    assert len(data['slides']) == BASE_READING
