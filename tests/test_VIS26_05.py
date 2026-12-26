"""VIS-26 пакет 5 — лекция 05 «Методы ускорения A/B-тестов» (не ядро): колода 26 слайдов (4 title + 21 text +
0 columns + 1 hero), 21 новый markdown-тезис (vis26-05-*: 12 fragment + 9 slide), 19 меток существующих (17 slide +
2 fragment), 103 ячейки, 40 меток, 0 новых фигур.

Инварианты VIS-193.05…VIS-196.05 (specs/VIS-26-05.md §9). Тест не содержит литерала «slides N» (ENV-181). Chrome-замер 05
(VIS-194.05, 1280×900): 26 слайдов, over = ∅, авто-ужатие SHRUNK_OK_05 = {2: '24px', 4: '28px', 17: '28px', 24: '24px'}
(title 40/44px), долг fill < 0,5 — FILL_DEBT_05 (12 слайдов, минимум 0.246 на слайде 3), minNonScript = 20,
bodyClientWidth = 1824, точки 26, «N / 26», block-label == section. Манифест l05 перевыгнан штатно
(`figures/build.py --lesson 05`): изменились notebook_sha256, cache_key и тайминги interact; переименований нет,
содержимое всех 20 static SVG/168 файлов interact/numbers.md/report/baseline/preview — байт-в-байт PKG_BASE.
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
NB05 = next(COURSE.glob('05*/lecture.ipynb'))
SPEC = ROOT / 'specs' / 'VIS-26-05.md'
PKG_BASE = 'd22a4ea'      # HEAD на момент спеки пакета 5 (specs/VIS-26-05.md)

NEW_MD = ['vis26-05-why', 'vis26-05-design', 'vis26-05-outliers', 'vis26-05-outliers-results', 'vis26-05-strat', 'vis26-05-strat-results', 'vis26-05-buckets', 'vis26-05-lin', 'vis26-05-lin-results', 'vis26-05-vwe', 'vis26-05-vwe-results', 'vis26-05-cuped', 'vis26-05-cuped-rho2', 'vis26-05-cuped-covariate', 'vis26-05-cuped-log', 'vis26-05-pcuped', 'vis26-05-cupac', 'vis26-05-mlrate', 'vis26-05-ml-compare', 'vis26-05-ml-results', 'vis26-05-conclusion']

AFTER = {'vis26-05-why': '0d2a3c77e025', 'vis26-05-design': '4c9a0b31ac46', 'vis26-05-outliers': 'dfcb2ab176a9', 'vis26-05-outliers-results': 'vis26-05-outliers', 'vis26-05-strat': '383ea063dc7a', 'vis26-05-strat-results': 'vis26-05-strat', 'vis26-05-buckets': '90f565b64836', 'vis26-05-lin': '4df681b15d45', 'vis26-05-lin-results': 'vis26-05-lin', 'vis26-05-vwe': '20d75d102b0a', 'vis26-05-vwe-results': 'vis26-05-vwe', 'vis26-05-cuped': '68f358a26479', 'vis26-05-cuped-rho2': '85d7949fdeea', 'vis26-05-cuped-covariate': '2a8fee136f48', 'vis26-05-cuped-log': 'b14-check', 'vis26-05-pcuped': '94e3733e1e0c', 'vis26-05-cupac': '1731be20e923', 'vis26-05-mlrate': '815046af395d', 'vis26-05-ml-compare': '1181d641ff9b', 'vis26-05-ml-results': 'vis26-05-ml-compare', 'vis26-05-conclusion': 'd1270c895a6c'}

SPEC_SHA = {'vis26-05-why': '1829842283330c19bad8ab062271b2abd38dfe962f0f775b05a9df834323c4c6', 'vis26-05-design': 'd0cb35af6b49d417a11691ab6fa625462da88a20b699c8fe0284ec0582921f7c', 'vis26-05-outliers': 'a2641e825f05bd3afe6c2916cabfccc90c43e524c059385df8a6cda75f090f88', 'vis26-05-outliers-results': 'c83e7b3249210553f74ada4a64d8e3ec2863febff6c3da9dbbd8175185ea83bf', 'vis26-05-strat': '2b444cee80dcbafa1c21775d9fcfeb83fa3d65b683b2c8cd352a738232c475e1', 'vis26-05-strat-results': '5a5d472906b3a06ef17b1996ac6eb14f9f378a4ce825abb38ff3895a27b1557a', 'vis26-05-buckets': '2bb724743000f7029401443b5d6593efd6e4c88797f4e9a9fae4279daa06e1ec', 'vis26-05-lin': '3f3dbe5dfa16d428c5ebf1bd492029bbc38fd4983d684b5bf61e1c1a5481ef58', 'vis26-05-lin-results': 'c9f4a3c4e284e1fdecd562df9967af322b9355f4d1cd554daab6ab926a029c02', 'vis26-05-vwe': 'b74ca8ecb92413c38836f6acb2f46438aeb30de58ad444050cb65287e2dab9f0', 'vis26-05-vwe-results': 'b1f6f358968bf7475c1e05ec0a9e021623ca36ba7a6074f068f093ee9ca2a3de', 'vis26-05-cuped': '60b005d253578e120cfd7ea6039261c7053329b8598028a0d3d1b33ba2bc0755', 'vis26-05-cuped-rho2': '7ac739351da6a8edc908e3037f17d25f1e9f8bc057896ed38de5fc43acbf560f', 'vis26-05-cuped-covariate': '786e839b33df79f6bc85088bd9952b38052d69f08c503abeb3950a120d4445e0', 'vis26-05-cuped-log': 'e04d72a32b4651b8fdfaf2ac0c345f07283b412ab23248547957c4ce1f2bfd1a', 'vis26-05-pcuped': 'bc73cdca302c26491dad2f0be4eb5e4a2c2ecba5f0d96aea23cfeb948d57ee01', 'vis26-05-cupac': '5eff5110c9b3f24b261deb07e4c436528e026b624ab1acfa05f6f83dce91cd7c', 'vis26-05-mlrate': 'd8c822acbcc88c888601790946db0df80c68a1c11a26799da7bffc71522e3204', 'vis26-05-ml-compare': 'ad80122574b5e4f66da9433cf7ec71d946dbe5831b5fda546926abc321460a41', 'vis26-05-ml-results': 'e62f11f9487c47d02740a6f998f8591ec66812584edb009890416f61bfbc8652', 'vis26-05-conclusion': 'b4a7b5f2337c07fe557fd9920e7bdbf05bf843a759b6c7d93a6951714df2a4bf'}

LEADS = {'vis26-05-why': 'Чувствительность: тот же α и β — меньший эффект или меньше данных', 'vis26-05-design': 'Когда дизайн согласован: снижаем дисперсию', 'vis26-05-outliers': 'Очистка выбросов: порог нельзя выбирать по данным теста', 'vis26-05-outliers-results': 'Очистка выбросов: что показала симуляция', 'vis26-05-strat': 'Стратификация: убрать дисперсию между сегментами', 'vis26-05-strat-results': 'Стратификация: что показала симуляция', 'vis26-05-buckets': 'Бакетизация ускоряет вычисления, но не снижает дисперсию', 'vis26-05-lin': 'Линеаризация превращает метрику отношения в пользовательскую', 'vis26-05-lin-results': 'Линеаризация и дельта-метод: что показала симуляция', 'vis26-05-vwe': 'Variance-Weighted Estimator: вес обратно пропорционален дисперсии', 'vis26-05-vwe-results': 'VWE: что показала симуляция', 'vis26-05-cuped': 'CUPED вычитает объяснимую ковариатой часть метрики', 'vis26-05-cuped-rho2': 'Выигрыш CUPED растёт как ρ²', 'vis26-05-cuped-covariate': 'CUPED на практике: ковариата и κ', 'vis26-05-cuped-log': 'CUPED на своём логе: интервал уже', 'vis26-05-pcuped': 'Predictive CUPED: коэффициенты подбираются на контроле', 'vis26-05-cupac': 'CUPAC: прогноз модели как ковариата', 'vis26-05-mlrate': 'MLRATE: прогноз модели входит в регрессию вместе с группой', 'vis26-05-ml-compare': 'Сравнение методов с ML: одна модель для всех', 'vis26-05-ml-results': 'Сравнение методов с ML: что показала симуляция', 'vis26-05-conclusion': 'Заключение: убрать шум, не задеть эффект'}

NEW_KINDS = {'vis26-05-why': 'fragment', 'vis26-05-design': 'slide', 'vis26-05-outliers': 'fragment', 'vis26-05-outliers-results': 'slide', 'vis26-05-strat': 'fragment', 'vis26-05-strat-results': 'slide', 'vis26-05-buckets': 'fragment', 'vis26-05-lin': 'fragment', 'vis26-05-lin-results': 'slide', 'vis26-05-vwe': 'fragment', 'vis26-05-vwe-results': 'slide', 'vis26-05-cuped': 'fragment', 'vis26-05-cuped-rho2': 'slide', 'vis26-05-cuped-covariate': 'slide', 'vis26-05-cuped-log': 'slide', 'vis26-05-pcuped': 'fragment', 'vis26-05-cupac': 'fragment', 'vis26-05-mlrate': 'fragment', 'vis26-05-ml-compare': 'fragment', 'vis26-05-ml-results': 'slide', 'vis26-05-conclusion': 'fragment'}

OLD_MARKS = {'31764c596b11': 'slide', '0d2a3c77e025': 'slide', 'f4abfde3cf1b': 'slide', 'f2365e5e6843': 'slide', 'dfcb2ab176a9': 'slide', '383ea063dc7a': 'slide', '90f565b64836': 'slide', '4df681b15d45': 'slide', '20d75d102b0a': 'slide', '68f358a26479': 'slide', 'c312a7f75562': 'slide', '94e3733e1e0c': 'slide', '1731be20e923': 'slide', '815046af395d': 'slide', '1181d641ff9b': 'slide', 'c82d5e19276f': 'slide', 'd1270c895a6c': 'slide', '4a3212496143': 'fragment', 'b14-plot': 'fragment'}

NUM_SOURCES = {'1000': 11, '15%': 11, '1%': 11, '150': 12, '0.050': 12, '0.051': 12, '0.083': 12, '54.037': 12, '61.150': 12, '137.360': 12, '−8.427%': 12, '110.578': 12, '−26.281%': 12, '0.623': 12, '0.603': 12, '132.991': 12, '−11.339%': 12, '99': 14, '640,625': 21, '390,625': 21, '250,000': 21, '1006': 21, '0.048': 21, '0.791': 21, '0.012': 21, '0.854': 21, '35.685': 21, '27.518': 21, '0.054': 21, '0.952': 21, '0.052': 21, '0.946': 21, '0.382': 28, '0.380': 28, '5000': 28, '1 000 000': 31, '0.0082': 31, '0.0098': 31, '0.0090': 31, '2237': 31, '0.191': 37, '0.260': 37, '0.340': 37, '0.346': 37, '0.046': 37, '0.384': 37, '0.462': 37, '0.00466': 39, '0.06045': 39, '0.043': 42, '0.998': 42, '0.0302': 42, '0.698': 42, '0.0300': 42, '0.728': 42, '0.0167': 42, '0.03': 42, '0.695': 42, '50': 43, '0.7': 48, '0.510': 48, '0.3': 52, '0.5': 52, '0.9': 52, '36.876': 54, '36.912': 54, '20.0': 56, '19.6': 56, '5.6': 56, '0.053': 58, '0.776': 58, '95%': 61, '50.27': 62, '36.88': 62, '18.17': 62, '55.58': 62, '37.41': 62, '53.00': 62, '0.713': 62, '0.501': 62, '0.706': 62, '48': 72, '70%': 72, '19%': 72, '0.4': 74, '0.047': 74, '0.773': 74, '0.139': 74, '0.013': 74, '0.893': 74, '0.111': 74, '0.020': 74, '0.987': 74, '0.092': 74, '0.040': 74, '1.000': 74, '0.068': 74, '0.078': 74, '0.107': 74, '0.199': 74, '0.066': 75, '0.075': 75, '0.025': 75, '2.2': 75, '17': 80}

TITLES = ['05. Методы ускорения A/B-тестов', 'Зачем ускорять A/B-тесты', 'Что можно изменить в дизайне теста', 'Когда дизайн согласован: снижаем дисперсию', 'Методы уменьшения дисперсии', '[Очистка данных от выбросов](https://habr.com/ru/companies/avito/articles/571094/#:~:text=%D0%9C%D0%B5%D1%82%D0%BE%D0%B4%D1%8B%20%D0%B1%D0%BE%D1%80%D1%8C%D0%B1%D1%8B%20%D1%81%20%D0%B2%D1%8B%D0%B1%D1%80%D0%BE%D1%81%D0%B0%D0%BC%D0%B8%20%D0%B2%20%D0%B4%D0%B0%D0%BD%D0%BD%D1%8B%D1%85)', 'Очистка выбросов: что показала симуляция', '[Стратификация](https://habr.com/ru/companies/X5Tech/articles/596279/)', 'Стратификация: что показала симуляция', '[Бакетизация](https://habr.com/ru/articles/815331/)', '[Линеаризация](https://www.researchgate.net/publication/322969314_Consistent_Transformation_of_Ratio_Metrics_for_Efficient_Online_Controlled_Experiments)', 'Линеаризация и дельта-метод: что показала симуляция', '[Variance-Weighted Estimator](https://www.youtube.com/watch?v=jZNXthVqbrc)', 'VWE: что показала симуляция', '[CUPED](https://habr.com/ru/companies/X5Tech/articles/780270/)', 'Выигрыш CUPED растёт как ρ²', 'CUPED на практике: ковариата и κ', 'Какую ковариату выбрать', 'CUPED на своём логе: интервал уже', '[Predictive CUPED](https://www.youtube.com/watch?v=2ZhSNahXCl8)', '[CUPAC](https://careersatdoordash.com/blog/improving-experimental-power-through-control-using-predictions-as-covariate-cupac/)', '[MLRATE](https://arxiv.org/pdf/2106.07263)', 'Сравнение методов с ML', 'Сравнение методов с ML: что показала симуляция', 'Какой метод выбрать', 'Заключение']
LAYOUTS = ['title', 'text', 'title', 'text', 'title', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'text', 'hero', 'text', 'text', 'text', 'text', 'text', 'title', 'text']
SECTIONS = ['05. Методы ускорения A/B-тестов', 'Зачем ускорять A/B-тесты', 'Что можно изменить в дизайне теста', 'Что можно изменить в дизайне теста', 'Методы уменьшения дисперсии', 'Методы уменьшения дисперсии', 'Методы уменьшения дисперсии', 'Методы уменьшения дисперсии', 'Методы уменьшения дисперсии', 'Методы уменьшения дисперсии', 'Методы уменьшения дисперсии', 'Методы уменьшения дисперсии', 'Методы уменьшения дисперсии', 'Методы уменьшения дисперсии', 'Методы уменьшения дисперсии', 'Методы уменьшения дисперсии', 'Методы уменьшения дисперсии', 'Методы уменьшения дисперсии', 'Методы уменьшения дисперсии', 'Методы уменьшения дисперсии', 'Методы уменьшения дисперсии', 'Методы уменьшения дисперсии', 'Методы уменьшения дисперсии', 'Методы уменьшения дисперсии', 'Какой метод выбрать', 'Заключение']
TC = [306, 435, 1284, 379, 785, 433, 768, 432, 448, 601, 574, 535, 617, 433, 437, 210, 329, 944, 215, 432, 311, 437, 658, 640, 976, 819]
FRAGMENTS = [0, 1, 0, 0, 0, 1, 0, 1, 0, 1, 1, 0, 1, 0, 1, 1, 0, 0, 1, 1, 1, 1, 1, 0, 0, 1]
FIGS = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0]
CARDS = {0: ['31764c596b11'], 1: ['0d2a3c77e025', 'vis26-05-why'], 2: ['f4abfde3cf1b'], 3: ['vis26-05-design'], 4: ['f2365e5e6843'], 5: ['dfcb2ab176a9', 'vis26-05-outliers'], 6: ['vis26-05-outliers-results'], 7: ['383ea063dc7a', 'vis26-05-strat'], 8: ['vis26-05-strat-results'], 9: ['90f565b64836', 'vis26-05-buckets'], 10: ['4df681b15d45', 'vis26-05-lin'], 11: ['vis26-05-lin-results'], 12: ['20d75d102b0a', 'vis26-05-vwe'], 13: ['vis26-05-vwe-results'], 14: ['68f358a26479', 'vis26-05-cuped'], 15: ['vis26-05-cuped-rho2', '4a3212496143'], 16: ['vis26-05-cuped-covariate'], 17: ['c312a7f75562'], 18: ['vis26-05-cuped-log', 'b14-plot'], 19: ['94e3733e1e0c', 'vis26-05-pcuped'], 20: ['1731be20e923', 'vis26-05-cupac'], 21: ['815046af395d', 'vis26-05-mlrate'], 22: ['1181d641ff9b', 'vis26-05-ml-compare'], 23: ['vis26-05-ml-results'], 24: ['c82d5e19276f'], 25: ['d1270c895a6c', 'vis26-05-conclusion']}
COVER_SLIDES = [1, 2, 4, 5, 7, 9, 10, 12, 14, 19, 20, 21, 22, 24, 25]
# Chrome-замер 05 (1280×900, site_out/vis26-05-shots/tester-browser-facts.json): долг стиля VIS-26 пакета 5 —
# 12 не-title слайдов с fill < 0,5; минимум 0.246 на слайде 3. Пилотные реестры 02/16 НЕ расширяются.
FILL_DEBT_05 = frozenset({1, 3, 5, 7, 8, 11, 13, 14, 16, 19, 20, 21})
FILL_MIN_05 = 0.246
FILL_MIN_SLIDES_05 = frozenset({3})
SHRUNK_OK_05 = {2: '24px', 4: '28px', 17: '28px', 24: '24px'}
SHRUNK_TITLE_05 = {2: '40px', 4: '44px', 17: '44px', 24: '40px'}
NEW_MD_TC = {'vis26-05-why': 411, 'vis26-05-design': 379, 'vis26-05-outliers': 407, 'vis26-05-outliers-results': 768, 'vis26-05-strat': 419, 'vis26-05-strat-results': 448, 'vis26-05-buckets': 590, 'vis26-05-lin': 562, 'vis26-05-lin-results': 535, 'vis26-05-vwe': 590, 'vis26-05-vwe-results': 433, 'vis26-05-cuped': 432, 'vis26-05-cuped-rho2': 210, 'vis26-05-cuped-covariate': 329, 'vis26-05-cuped-log': 215, 'vis26-05-pcuped': 416, 'vis26-05-cupac': 306, 'vis26-05-mlrate': 431, 'vis26-05-ml-compare': 339, 'vis26-05-ml-results': 640, 'vis26-05-conclusion': 503}
NEW_TC = NEW_MD_TC
OLD_SHA05 = '53c0d0a3e07e7efef26b4c6a875addda6b7059ac423b602e08ac3612eec1dbfc'
OLD_CACHE05 = 'd6cb1c4bf9769fefafd6d85ab28d343c8384ecde04e8f0bfca3206a2470009ef'
TOOL_SHA = '732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458'
EXCLUDED_TOKENS = {'0', '1', '2', '3', '4', '5', '6'}
TOKEN_RX = re.compile(r'(?<![\w.,])[−+-]?\d+(?:[ \u00a0]\d{3})*(?:[.,]\d+)?%?')
BASE_READING = 27
BASE_TOC = 19
REPORT_SHA = '2e74d42657238f8b9ccac02fd93370f7ef4564370ca83b363f948d66cbd6e9f7'
PREVIEW_SHA = 'c1191e8bb83960e192fd40ff61d58c1391b1f973494b89bfeec9b8fc560d4a51'
REPORT_FP = 'e65132cd7c1277b73207080f0adebe4aaa624534897d397e02cb6851e3b7dc6e'


def _src(c):
    s = c.get('source', '')
    return ''.join(s) if isinstance(s, list) else (s or '')


def _cell_id(c):
    return (c.get('metadata') or {}).get('id') or c.get('id')


def _by_id(cells, cid):
    return next((c for c in cells if _cell_id(c) == cid), None)


def _nb():
    return json.loads(NB05.read_text(encoding='utf-8'))


def _git_bytes(rev, rel):
    r = subprocess.run(['git', 'show', f'{rev}:{rel}'], cwd=ROOT, capture_output=True)
    return r.stdout if r.returncode == 0 else None


def _base_nb():
    raw = _git_bytes(PKG_BASE, NB05.relative_to(ROOT).as_posix())
    assert raw, 'нет снимка ноутбука 05 на PKG_BASE'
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
    return _mod('vis26_master_for_05', TESTS / 'test_VIS26.py')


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
    pat = re.compile(r"^`(vis26-05-[a-z0-9-]+)` \((?:fragment|slide); after `([^`]+)`\):\n```markdown\n(.*?)\n```",
                     re.M | re.S)
    return {m.group(1): (m.group(3), m.group(2)) for m in pat.finditer(sec)}


def _build_data(nb):
    build = _mod('env_build_vis26_05_src', ROOT / 'env' / 'build.py')
    return build.build_lesson_data(nb, type('L', (), {'id': 'x', 'slug': 'x'})())


def _build_data_full(nb, tmp_path):
    """In-memory модель сборки l05 с фигурами и interact из манифеста (как `_build_lesson`): hero-раскладка и
    фигурные ячейки те же, что в собранном сайте. Без этого `_build_data` без манифеста даёт 2 hero и пустой
    список фигур — пакетная проверка красная на неизменённом ноутбуке, и детекторы были бы вакуумными.
    Используется только в детекторах VIS-193.05: на неизменённом ноутбуке `_vis193_05_problems` обязан быть []."""
    build = _mod('env_build_vis26_05_src', ROOT / 'env' / 'build.py')
    lesson = SimpleNamespace(id='x', slug='l05', number='05', notebook=NB05)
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


# ---------------------------------------------------------------- VIS-193.05: покрытие 05

SERVICE_IDS = ('eeddb32ed3ae', 'b15-session-break', 'b14-func-md', 'l05-sources')
SUBTITLE_IDS = ('87180cf6e401', '0c974ae783fb', '62478f1c6eb4', '395534058e95', 'f8e0eeceee74', 'ed472069ee99',
                'd0944f677ba7')


def _vis193_05_problems(datas, manifest, m26):
    """Пакетная проверка колоды 05: мастер `_vis26_problems` + состав §3 + запрет служебных c1/c44/c60/c81,
    c55 (87180cf6e401) и посторонних фигур в колоде."""
    d = datas['l05']
    problems = list(m26._vis26_problems(datas, manifest))
    if len(m26._blocks(d)) != 19:
        problems.append(f'TOC 05: блоков {len(m26._blocks(d))} != 19')
    if len(m26._required(d, 'l05')) != 15:
        problems.append(f'требуемых блоков 05: {len(m26._required(d, "l05"))} != 15')
    slides = (d.get('deck') or {}).get('slides') or []
    if len(slides) != 26:
        problems.append(f'слайдов 05: {len(slides)} != 26')
    if [s['title'] for s in slides] != TITLES:
        problems.append('титулы слайдов != §3')
    if [s['layout'] for s in slides] != LAYOUTS:
        problems.append('layouts слайдов != §3')
    if [s['section'] for s in slides] != SECTIONS:
        problems.append('sections слайдов != §3')
    if len({s['section'] for s in slides}) != 6:
        problems.append('уникальных секций != 6')
    if any(s.get('layout_error') for s in slides):
        problems.append('есть layout_error')
    by_i = {c['i']: c for c in d['cells']}
    deck_ids = {by_i[i].get('id') for s in slides for i in (s.get('cells') or []) if i in by_i}
    for cid in SERVICE_IDS:
        if cid in deck_ids:
            problems.append(f'служебная {cid} не должна входить в колоду 05')
    for cid in SUBTITLE_IDS:
        if cid in deck_ids:
            problems.append(f'подпункт {cid} не должен входить в колоду 05')
    fig_ids = sorted(by_i[i].get('id') for s in slides for i in (s.get('cells') or [])
                     if (by_i.get(i, {}).get('figures') or by_i.get(i, {}).get('interact')))
    if fig_ids != ['4a3212496143', 'b14-plot']:
        problems.append(f'фигурные ячейки в колоде 05 != [4a3212496143, b14-plot]: {fig_ids}')
    # матрица покрытия: слайд по требуемым блокам
    cov = m26._covered_map(d, 'l05')
    if [cov[t] for _, t in m26._required(d, 'l05')] != COVER_SLIDES:
        problems.append(f'покрытие 05 не совпадает с §2: {[cov[t] for _, t in m26._required(d, "l05")]}')
    return problems


def test_vis193_05_coverage_and_deck(built_site, tmp_path):
    """VIS-193.05: 05 — колода marked/draft=false, 26 слайдов §3 (4 title + 21 text + 0 columns + 1 hero), 6 секций,
    титул 0 == H1; TOC 19 (15 требуемых + 4 служ.: i=1, 44, 60, 81), покрытие 15/15; слайд 17 = ['c312a7f75562'],
    title «Какую ковариату выбрать»; служебные c1/c44/c60/c81 и подпункты c55 и др. не в колоде; фигурные ячейки в
    колоде ровно 4a3212496143 (слайд 15) и b14-plot (слайд 18); `_vis26_problems` пуст. Детекторы (in-memory
    пересборка с фигурами/кадрами манифеста — на неизменённом ноутбуке `_vis193_05_problems` == []): пропажа слайдов
    5/18/24, переименование title/секции, ATX в новом md (TOC 20), метка служебной c44/c81 или c55, снятие метки c57
    → красные."""
    m26 = _m26()
    _, manifest, datas = m26._env(built_site)
    d = datas['l05']
    assert d['deck']['split'] == 'marked' and d['deck']['draft'] is False
    slides = d['deck']['slides']
    assert len(slides) == 26
    assert [s['n'] for s in slides] == list(range(26))
    assert [s['title'] for s in slides] == TITLES
    assert [s['layout'] for s in slides] == LAYOUTS
    assert [s['section'] for s in slides] == SECTIONS
    assert Counter(s['layout'] for s in slides) == {'title': 4, 'text': 21, 'hero': 1}
    assert len({s['section'] for s in slides}) == 6
    assert slides[0]['title'] == '05. Методы ускорения A/B-тестов'
    assert not any(s.get('layout_error') for s in slides)
    blocks = m26._blocks(d)
    assert len(blocks) == 19
    req = m26._required(d, 'l05')
    assert len(req) == 15
    service = sorted(b['text'] for b in blocks if m26._is_service(b['text'], 'l05'))
    assert service == sorted(['Библиотеки и общие функции', 'Конец первой пары',
                              'Функция: CUPED на своём логе', 'Источники'])
    bi = {b['i']: b['text'] for b in blocks}
    # индексы — после вставок (в сборке i — позиция в ноутбуке 103 ячейки)
    assert bi[1] == 'Библиотеки и общие функции'
    assert bi[4] == 'Зачем ускорять A/B-тесты' and bi[7] == 'Что можно изменить в дизайне теста'
    assert bi[11] == 'Методы уменьшения дисперсии' and bi[55] == 'Конец первой пары'
    assert bi[74] == 'Функция: CUPED на своём логе'
    assert bi[81] == '[Predictive CUPED](https://www.youtube.com/watch?v=2ZhSNahXCl8)'
    assert bi[84].startswith('[CUPAC](') and bi[87] == '[MLRATE](https://arxiv.org/pdf/2106.07263)'
    assert bi[91] == 'Сравнение методов с ML' and bi[98] == 'Какой метод выбрать' and bi[99] == 'Заключение'
    assert bi[102] == 'Источники'
    cov = m26._covered_map(d, 'l05')
    assert [cov[t] for _, t in req] == COVER_SLIDES
    assert all(v is not None for v in cov.values())
    assert m26._vis26_problems(datas, manifest) == []
    assert _vis193_05_problems(datas, manifest, m26) == []
    for n in range(5, 24):
        assert slides[n]['section'] == 'Методы уменьшения дисперсии', n
    by_i = {c['i']: c for c in d['cells']}
    slide17 = slides[17]
    assert [by_i[i].get('id') for i in slide17['cells']] == ['c312a7f75562']
    assert slide17['title'] == 'Какую ковариату выбрать' and slide17['layout'] == 'text'
    deck_ids = {by_i[i].get('id') for s in slides for i in s['cells']}
    for cid in SERVICE_IDS:
        assert cid not in deck_ids, cid
    assert '87180cf6e401' not in deck_ids
    for n, cid in ((15, '4a3212496143'), (18, 'b14-plot')):
        ids = [by_i[i].get('id') for i in slides[n]['cells'] if by_i[i].get('figures')]
        assert ids == [cid], (n, ids)
    assert slides[15]['layout'] == 'text' and slides[18]['layout'] == 'hero'
    # --- детекторы (in-memory пересборка с фигурами/кадрами; базовый прогон обязан быть зелёным)
    base_full = _build_data_full(_nb(), tmp_path)
    mut0 = copy.deepcopy(datas)
    mut0['l05'] = base_full
    assert _vis193_05_problems(mut0, manifest, m26) == [], \
        'in-memory модель с фигурами/кадрами не совпадает с собранной колодой 05 — детекторы ниже были бы вакуумными'
    assert [s['layout'] for s in base_full['deck']['slides']] == LAYOUTS
    for n in (5, 24):
        mut = copy.deepcopy(datas)
        mut['l05']['deck']['slides'].pop(n)
        assert m26._vis26_problems(mut, manifest), f'пропажа слайда {n} 05 не поймана мастером'
        assert _vis193_05_problems(mut, manifest, m26), f'пропажа слайда {n} 05 не поймана пакетной проверкой'
    mut = copy.deepcopy(datas)
    mut['l05']['deck']['slides'].pop(18)
    assert _vis193_05_problems(mut, manifest, m26), 'пропажа слайда 18 (hero) 05 не поймана пакетной проверкой'
    for cid, newlead in (('vis26-05-cuped-log', '**CUPED на своём логе**'),):
        nbm = copy.deepcopy(_nb())
        c = _by_id(nbm['cells'], cid)
        assert c['source'][0].startswith('**') and c['source'][0] != newlead + '\n'
        c['source'][0] = newlead + '\n'
        data_m = _build_data_full(nbm, tmp_path)
        assert [s['layout'] for s in data_m['deck']['slides']] == LAYOUTS
        assert [s['title'] for s in data_m['deck']['slides']] != TITLES
        mut = copy.deepcopy(datas)
        mut['l05'] = data_m
        assert 'титулы слайдов != §3' in _vis193_05_problems(mut, manifest, m26), \
            f'переименование bold-лида {cid} не поймано'
    # ATX в новом md → TOC 20 → красный
    nbm = copy.deepcopy(_nb())
    # VIS-30: only-ячейки чтению не видны — берём видимую markdown-ячейку вне колоды (без метки slideshow)
    c = next(x for x in nbm['cells'] if x.get('cell_type') == 'markdown'
             and not (x.get('metadata') or {}).get('slideshow')
             and not ''.join(x.get('source', [])).lstrip().startswith('#'))
    c['source'] = ['### Лишний блок\n', '\n'] + list(c['source'])
    data_m = _build_data_full(nbm, tmp_path)
    assert [s['layout'] for s in data_m['deck']['slides']] == LAYOUTS
    assert len(m26._blocks(data_m)) == 20, 'новый ATX не увеличил TOC 05 до 20'
    mut = copy.deepcopy(datas)
    mut['l05'] = data_m
    assert 'TOC 05: блоков 20 != 19' in _vis193_05_problems(mut, manifest, m26), \
        'новый H3 (TOC 20) у DONE 05 не пойман'
    # пометить служебную c44/c81 → лишний слайд
    for cid in ('b15-session-break', 'l05-sources'):
        nbm = copy.deepcopy(_nb())
        _by_id(nbm['cells'], cid).setdefault('metadata', {})['slideshow'] = {'slide_type': 'slide'}
        data_m = _build_data_full(nbm, tmp_path)
        assert len(data_m['deck']['slides']) == 27, len(data_m['deck']['slides'])
        mut = copy.deepcopy(datas)
        mut['l05'] = data_m
        assert any(f'служебная {cid}' in p for p in _vis193_05_problems(mut, manifest, m26)), \
            f'метка служебной {cid} не поймана'
    # пометить c55 → красный
    nbm = copy.deepcopy(_nb())
    _by_id(nbm['cells'], '87180cf6e401').setdefault('metadata', {})['slideshow'] = {'slide_type': 'slide'}
    data_m = _build_data_full(nbm, tmp_path)
    assert len(data_m['deck']['slides']) == 27, len(data_m['deck']['slides'])
    mut = copy.deepcopy(datas)
    mut['l05'] = data_m
    assert any('подпункт 87180cf6e401' in p for p in _vis193_05_problems(mut, manifest, m26)), \
        'метка c55 не поймана'
    # снять slide с c57 → пропадает слайд 17
    nbm = copy.deepcopy(_nb())
    _by_id(nbm['cells'], 'c312a7f75562')['metadata'].pop('slideshow', None)
    data_m = _build_data_full(nbm, tmp_path)
    assert len(data_m['deck']['slides']) == 25, len(data_m['deck']['slides'])
    mut = copy.deepcopy(datas)
    mut['l05'] = data_m
    assert 'слайдов 05: 25 != 26' in _vis193_05_problems(mut, manifest, m26), \
        'снятие slide с c57 (слайд 17) не поймано'


# ---------------------------------------------------------------- VIS-194.05: тексты, численность, фигуры

def _vis194_05_problems(nb, build):
    problems = []
    cells = nb['cells']
    if len(cells) != 103:
        problems.append(f'ячеек {len(cells)} != 103')
    ids = [_cell_id(c) for c in cells if _cell_id(c)]
    if len(ids) != 103 or len(set(ids)) != 103:
        problems.append(f'id {len(ids)}/{len(set(ids))} != 103 уникальных')
    base = _base_cells(nb)
    if len(base) != 82:
        problems.append(f'базовых ячеек {len(base)} != 82')
    marked = [c for c in cells if (c.get('metadata') or {}).get('slideshow')]
    if len(marked) != 40:
        problems.append(f'меток {len(marked)} != 40')
    kinds = Counter((c.get('metadata') or {})['slideshow'].get('slide_type') for c in marked)
    if dict(kinds) != {'slide': 26, 'fragment': 14}:
        problems.append(f'метки {dict(kinds)} != 26 slide + 14 fragment')
    new_cells = [c for c in cells if _cell_id(c) in NEW_MD]
    if len(new_cells) != 21:
        problems.append(f'новых md-ячеек {len(new_cells)} != 21')
    marked_base = [c for c in marked if _cell_id(c) not in NEW_MD]
    if len(marked_base) != 19:
        problems.append(f'помеченных существующих {len(marked_base)} != 19')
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
    if len(NUM_SOURCES) != 105:
        problems.append(f'NUM_SOURCES: токенов {len(NUM_SOURCES)} != 105')
    for tok, idx in NUM_SOURCES.items():
        if _num_norm(tok) not in _base_text(idx, nb):
            problems.append(f'число {tok!r} не подтверждено источником c{idx}')
        if tok not in toks:
            problems.append(f'токен {tok!r} из NUM_SOURCES не встречается в тезисах')
    extra = sorted(toks - set(NUM_SOURCES) - EXCLUDED_TOKENS)
    if extra:
        problems.append(f'числовые токены без источника: {extra}')
    vwe = _src(_by_id(cells, 'vis26-05-vwe'))
    for w in ('взвешенн', 'однородн', 'знак'):
        if w not in vwe:
            problems.append(f'vis26-05-vwe: нет «{w}» (B06a)')
    if set(NUM_SOURCES.values()) != {11, 12, 14, 21, 28, 31, 37, 39, 42, 43, 48, 52, 54, 56, 58, 61, 62, 72, 74, 75, 80}:
        problems.append(f'набор источников NUM_SOURCES изменён: {sorted(set(NUM_SOURCES.values()))}')
    return problems


def _manifest_05_problems(cur, old):
    """Манифест l05 после перевыгонки: только sha/cache + тайминги interact; содержимое (figures, имена, sha,
    tool/requirements/docker) == PKG_BASE; переименований нет."""
    problems = []
    if len(cur['figures']) != 10 or len(cur['interact']) != 4:
        problems.append(f'l05: figures/interact {len(cur.get("figures", []))}/{len(cur.get("interact", []))} != 10/4')
        return problems
    if cur['tool_sha256'] != old['tool_sha256'] or cur['tool_sha256'] != TOOL_SHA:
        problems.append('l05: tool_sha256 изменился')
    for k in ('requirements_sha256', 'docker_image_id'):
        if cur[k] != old[k]:
            problems.append(f'l05: {k} изменился')
    if cur['figures'] != old['figures']:
        problems.append('l05: figures изменились (переименований/новых фигур быть не должно)')
    if _strip_t(cur['interact']) != _strip_t(old['interact']):
        problems.append('l05: interact изменились сверх таймингов')
    if sorted(_man_files(cur)) != sorted(_man_files(old)):
        problems.append('l05: набор имён файлов изменился')
    return problems


def test_194_05_texts_composition_figures(built_site):
    """VIS-194.05: 26 слайдов §3 (title/layout/tc/frag/cells/figs/section; hero — [(18, 'b14-plot')]); 103 ячейки,
    103 id, 40 меток (26 slide + 14 fragment; 19 существующих + 21 новых md), 82 + 21; 21 тезис == §4
    (sha/tc/bold-лид/без ATX/пункты 2–5/якорь after); NUM_SOURCES 105 токенов подтверждены source+outputs базовых
    ячеек, лишних нет; новых фигур нет (манифест l05: 10 figures / 4 interact, содержимое == PKG_BASE, переименований
    нет); 20 static SVG + 168 файлов interact + numbers.md + report + baseline + preview байт-в-байт PKG_BASE.
    Детекторы: подмена числа/тезиса, удаление пункта, 6 пунктов, ATX, лишняя/снятая метка, сдвинутый якорь, чужая
    sha — красные."""
    m26 = _m26()
    viz = _mod('viz_vis26_05_194', TESTS / 'test_VIZ_figures.py')
    _, _manifest, datas = m26._env(built_site)
    d = datas['l05']
    slides = d['deck']['slides']
    by_i = {c['i']: c for c in d['cells']}
    assert len(slides) == 26
    assert [s['text_chars'] for s in slides] == TC
    assert [s['fragments'] for s in slides] == FRAGMENTS
    assert [s['figures'] for s in slides] == FIGS
    assert [s['title'] for s in slides] == TITLES
    assert [s['layout'] for s in slides] == LAYOUTS
    assert [s['section'] for s in slides] == SECTIONS
    assert len(d['cells']) == 103
    for n, ids_ in CARDS.items():
        got = [by_i[i].get('id') for i in slides[n]['cells']]
        assert got == ids_, (n, got)
    heroes = [(s['n'], next(by_i[i]['id'] for i in s['cells'] if by_i[i].get('figures')))
              for s in slides if s['layout'] == 'hero']
    assert heroes == [(18, 'b14-plot')]
    build = _mod('env_build_vis26_05_194', ROOT / 'env' / 'build.py')
    for s in slides:
        md = [by_i[i].get('source') or '' for i in s['cells'] if by_i[i].get('type') == 'markdown']
        assert sum(build._text_chars(x) for x in md) == s['text_chars'], s['n']
    nb = _nb()
    got = _vis194_05_problems(nb, build)
    assert got == [], got[:12]
    man = json.loads((FIG / 'l05' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l05/manifest.json').decode('utf-8'))
    assert _manifest_05_problems(man, base_man) == [], _manifest_05_problems(man, base_man)[:5]
    assert sorted(f['cell'] for f in man['figures']) == sorted(f['cell'] for f in base_man['figures'])
    for f in man['figures']:
        assert f['cell'] not in NEW_MD
        for side_key in ('light', 'dark'):
            rel = f'figures/l05/{f[side_key]}'
            cur_b = (ROOT / rel).read_bytes()
            assert hashlib.sha256(cur_b).hexdigest() == f[f'{side_key}_sha256'], rel
            assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    for e in man['interact']:
        for name, sha in build._interact_files(e):
            rel = f'figures/l05/{name}'
            cur_b = (ROOT / rel).read_bytes()
            assert hashlib.sha256(cur_b).hexdigest() == sha, rel
            assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    assert (ROOT / 'figures/l05/numbers.md').read_bytes() == \
        _git_bytes(PKG_BASE, 'figures/l05/numbers.md'), 'figures/l05/numbers.md: не байт-в-байт PKG_BASE'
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
    c = _by_id(mut['cells'], 'vis26-05-outliers-results')
    c['source'] = [x.replace('0.083', '0.084') for x in c['source']]
    assert c['source'] != _by_id(nb['cells'], 'vis26-05-outliers-results')['source']
    assert _vis194_05_problems(mut, build), 'подмена числа тезиса не поймана'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-05-strat')
    c['source'] = c['source'][:3] + c['source'][4:]
    assert _vis194_05_problems(mut, build), 'удаление пункта не поймано'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-05-cuped')
    c['source'] = c['source'][:-1] + ['- шестой пункт\n', c['source'][-1]]
    assert _vis194_05_problems(mut, build), '6 пунктов (>5) не поймано'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-05-why')
    c['source'] = ['### Зачем\n', '\n'] + list(c['source'])
    assert _vis194_05_problems(mut, build), 'ATX-заголовок в новой md не пойман'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'eeddb32ed3ae').setdefault('metadata', {})['slideshow'] = {'slide_type': 'slide'}
    assert _vis194_05_problems(mut, build), 'лишняя метка (eeddb32ed3ae) не поймана'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'c312a7f75562')['metadata'].pop('slideshow', None)
    assert _vis194_05_problems(mut, build), 'снятая метка (c312a7f75562) не поймана'
    mut = copy.deepcopy(nb)
    cs = mut['cells']
    i = next(k for k, c in enumerate(cs) if _cell_id(c) == 'vis26-05-why')
    cs[i], cs[i + 1] = cs[i + 1], cs[i]
    assert _vis194_05_problems(mut, build), 'сдвиг якоря vis26-05-why не пойман'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'vis26-05-why')['metadata']['id'] = 'vis26-05-w'
    assert _vis194_05_problems(mut, build), 'подмена id не поймана'


# ---------------------------------------------------------------- VIS-194.05 (Chrome): замер 05

@pytest.fixture(scope='module')
def facts26_05(built_site):
    """Chrome-замер 05 (26 слайдов, 1280×900): факты страницы `_PAGE_JS` test_VIS19 (как facts26_04)."""
    v19 = _mod('vis19_for_vis26_05', TESTS / 'test_VIS19.py')
    env26 = pytest.importorskip('test_ENV26')
    if not env26._find_browser():
        pytest.skip('нет headless-браузера')
    env_dir, _manifest, _datas = _m26()._env(built_site)
    facts = {}
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            for n in range(26):
                v19._open_slide(env26, cdp, origin, 'l05', n)
                facts[str(n)] = env26._evaluate(cdp, v19._PAGE_JS)
    out = ROOT / 'site_out' / 'vis26-05-shots'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'tester-browser-facts.json').write_text(json.dumps(facts, ensure_ascii=False), encoding='utf-8')
    return facts


def test_vis194_05_browser_fill_overflow(built_site, facts26_05):
    """VIS-194.05 (Chrome 26 слайдов, 1280×900): порог fill.min_ratio = 0,5 не понижен; fill < 0,5 у не-title —
    ровно FILL_DEBT_05 (12 слайдов, минимум 0.246 на слайде 3); авто-ужатие ровно SHRUNK_OK_05
    {2: '24px', 4: '28px', 17: '28px', 24: '24px'} (title 40/44px); переполнений/горизонтального скролла нет
    (`_page_contract_problems` == []); minNonScript = 20; bodyClientWidth = 1824; точки 26, «N / 26»,
    block-label == section; hero — слайд 18; пилотные реестры 02/16 не расширены."""
    tokens = json.loads((ROOT / 'design' / 'tokens.json').read_text(encoding='utf-8'))
    assert tokens['slide']['fill']['min_ratio'] == 0.5, 'порог fill.min_ratio понижен'
    v19 = _mod('vis19_for_vis26_05_det', TESTS / 'test_VIS19.py')
    facts = facts26_05
    assert len(facts) == 26, len(facts)
    assert Counter(f['layout'] for f in facts.values()) == {'title': 4, 'text': 21, 'hero': 1}
    assert v19._page_contract_problems({'l05': facts}, tokens, tokens['slide']['font']['min']) == []
    got_fill = {int(k) for k, f in facts.items()
                if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
    assert got_fill == set(FILL_DEBT_05), sorted(got_fill)
    fills = {int(k): f['fill'] for k, f in facts.items() if f['layout'] != 'title'}
    assert round(min(fills.values()), 3) == FILL_MIN_05, min(fills.values())
    assert {k for k, v in fills.items() if round(v, 3) == FILL_MIN_05} == set(FILL_MIN_SLIDES_05)
    shrunk = {int(k): f['bodyVar'] for k, f in facts.items() if f['bodyVar'] != '32px'}
    assert shrunk == SHRUNK_OK_05, shrunk
    for k in SHRUNK_OK_05:
        assert facts[str(k)]['titleVar'] == SHRUNK_TITLE_05[k], k
    assert {f['bodyVar'] for f in facts.values()} == {'32px', '28px', '24px'}
    assert {f['titleVar'] for f in facts.values()} == {'48px', '44px', '40px'}
    assert min(f['minNonScript'] for f in facts.values()) == 20
    assert {f['bodyClientWidth'] for f in facts.values()} == {1824}
    _env_dir, _manifest, datas = _m26()._env(built_site)
    for n in range(26):
        f = facts[str(n)]
        assert f['dots'] == 26 and f['numText'] == f'{n + 1} / 26', (n, f.get('dots'), f.get('numText'))
        assert f['blockText'] == datas['l05']['deck']['slides'][n]['section'], n
    assert facts['18']['layout'] == 'hero'
    assert sum(1 for f in facts.values() if f['layout'] == 'hero') == 1
    # пилотные реестры 02/16 не расширены
    assert set(v19.FILL_BASELINE) == {'l02', 'l16'} and set(v19.SHRUNK_OK) == {'l02', 'l16'}
    assert set(v19.FIGURE_TEXT_DEBT) == {'l02', 'l16'}
    # детекторы: рост долга, новое сжатие, переполнение, сдвиг hero — красные
    mut = copy.deepcopy(facts)
    mut['6']['fill'] = 0.49       # слайд 6 (text) вне FILL_DEBT_05 — рост долга
    grown = {int(k) for k, f in mut.items()
             if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
    assert grown != set(FILL_DEBT_05), 'рост fill-долга вне FILL_DEBT_05 не пойман'
    mut = copy.deepcopy(facts)
    mut['6']['bodyVar'] = '28px'
    assert {int(k): f['bodyVar'] for k, f in mut.items() if f['bodyVar'] != '32px'} != SHRUNK_OK_05, \
        'новое сжатие не поймано'
    mut = copy.deepcopy(facts)
    mut['6']['indicator'] = True
    assert v19._page_contract_problems({'l05': mut}, tokens, tokens['slide']['font']['min']), \
        'переполнение слайда не поймано'
    mut = copy.deepcopy(facts)
    mut['18']['layout'] = 'text'
    assert sum(1 for f in mut.values() if f['layout'] == 'hero') != 1, 'сдвиг hero не пойман'
    mut = copy.deepcopy(facts)
    mut['6']['layout'] = 'hero'
    assert Counter(f['layout'] for f in mut.values()) != {'title': 4, 'text': 21, 'hero': 1}, 'сдвиг layout не пойман'


# ---------------------------------------------------------------- VIS-195.05: производство 05

def _vis195_05_problems(nb, ai):
    problems = []
    cells = nb['cells']
    ids = [_cell_id(c) for c in cells if _cell_id(c)]
    if len(cells) != 103 or len(ids) != 103 or len(set(ids)) != 103:
        problems.append(f'ячеек/id {len(cells)}/{len(ids)}/{len(set(ids))} != 103/103/103')
    marked = [c for c in cells if (c.get('metadata') or {}).get('slideshow')]
    if len(marked) != 40:
        problems.append(f'меток {len(marked)} != 40')
    if Counter((c.get('metadata') or {})['slideshow'].get('slide_type') for c in marked) != {'slide': 26, 'fragment': 14}:
        problems.append('метки не 26 slide + 14 fragment')
    for cid, kind in OLD_MARKS.items():
        c = _by_id(cells, cid)
        if c is None or (c.get('metadata') or {}).get('slideshow') != {'slide_type': kind}:
            problems.append(f'{cid}: метка != {kind}')
    ins = {cid for _, cid in ai.PINNED_EDITS_VIS26['new']}
    if not set(NEW_MD) <= ins or not ins <= set(ai.INSERTED_CELL_IDS):
        problems.append('новые id VIS-26 (05) не в INSERTED_CELL_IDS')
    if ai.VIS26_KEYS != ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17']:
        problems.append(f'VIS26_KEYS {ai.VIS26_KEYS} != [01, 16, 03, 04, 05, 06]')
    if len(ai.PINNED_EDITS_VIS26['marks']) != 191 or len(ai.PINNED_EDITS_VIS26['new']) != 303 \
            or ai.PINNED_EDITS_VIS26['cells'] != {}:
        problems.append('слой VIS-26 не 0 cells / 118 marks / 151 new')
    if {k for k, _ in ai.PINNED_EDITS_VIS26['marks']} != {'01', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'}:
        problems.append('marks VIS-26 должны быть у 01, 03, 04, 05 и 06')
    if {k for k, _ in ai.PINNED_EDITS_VIS26['new']} != {'01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'}:
        problems.append('new VIS-26 должны быть у 01, 16, 03, 04, 05 и 06')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['marks'].items() if k == '05') != 19:
        problems.append('меток 05 в слое != 19')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['new'].items() if k == '05') != 21:
        problems.append('новых 05 в слое != 21')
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
    if ai._pinned_vis26_new_cell_errors('t', '05', nb, ai._pinned_vis26_new_cells('05')) != []:
        problems.append('новые ячейки 05 не проходят _pinned_vis26_new_cell_errors')
    if ai.core_files_errors(ai.resolve_base(), ROOT, keys=['05']) != []:
        problems.append('core_files_errors(05) != []')
    for cid in NEW_MD:
        rec = ai.PINNED_EDITS_VIS26['new'].get(('05', cid))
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
        rec = ai.PINNED_EDITS_VIS26['marks'].get(('05', rid))
        if rec is None or rec.get('slideshow') != {'slide_type': kind}:
            problems.append(f'{rid}: метка слоя VIS-26 не {kind}')
    return problems


def test_vis195_05_production(built_site):
    """VIS-195.05: 103 ячейки, 103 id, 40 меток (26 slide + 14 fragment; 19 существующих + 21 новых md); слой
    VIS-26: keys ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'], cells {}, marks 95 (24 у 01 + 21 у 03 + 13 у 04 + 19 у 05 +
    18 у 06), new 123 (120 md + 3 code), `_pinned_vis26_layer_errors` == [], `core_files_errors(05)` == []; манифест l05:
    10 figures / 4 interact, `_verify_lesson` == [], notebook_sha256 == sha ноутбука (новый != PKG_BASE), cache_key
    сходится (новый), tool/requirements/docker прежние; 20 static SVG + 168 файлов interact + numbers.md + report +
    baseline + preview байт-в-байт PKG_BASE; ADR 0047 рев. 22, 0034 рев. 16, 0048 + VIS-26 пакет 5; отчёт
    212/206/6/35/400/25/1262, aspect 140/375; allowlist 478; tests/README обновлён. Детекторы: подмена sha
    тезиса/манифеста/ревизии — красные."""
    import _facts
    import allowlist_registry as reg
    ai = _mod('ai_vis26_05', TESTS / 'test_AI_core_untouched.py')
    figbuild = _mod('fig_build_vis26_05', FIG / 'build.py')
    viz = _mod('viz_vis26_05', TESTS / 'test_VIZ_figures.py')
    nb = _nb()
    base = _base_nb()
    got = _vis195_05_problems(nb, ai)
    assert got == [], got[:12]
    cur_old = _base_cells(nb)
    assert len(cur_old) == 82 and len(base['cells']) == 82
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
    man = json.loads((FIG / 'l05' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l05/manifest.json').decode('utf-8'))
    assert _manifest_05_problems(man, base_man) == [], _manifest_05_problems(man, base_man)[:5]
    assert man['tool_sha256'] == TOOL_SHA and man['tool_sha256'] == _facts.tool_sha()
    nb_sha = hashlib.sha256(NB05.read_bytes()).hexdigest()
    assert nb_sha != OLD_SHA05 and man['notebook_sha256'] == nb_sha
    assert man['requirements_sha256'] == base_man['requirements_sha256']
    assert man['docker_image_id'] == base_man['docker_image_id']
    key = figbuild._cache_key(man['notebook_sha256'], man['requirements_sha256'], man['tool_sha256'],
                              man['docker_image_id'])
    assert man['cache_key'] == key and man['cache_key'] != base_man['cache_key'] == OLD_CACHE05
    assert figbuild._manifest_ok(FIG / 'l05' / 'manifest.json', key)
    assert figbuild._verify_lesson('l05', figbuild._find_lesson('l05'), FIG / 'l05') == []
    diff = sorted(k for k in set(man) | set(base_man) if man.get(k) != base_man.get(k))
    assert {'cache_key', 'notebook_sha256'} <= set(diff) <= {'cache_key', 'notebook_sha256', 'interact'}, diff
    for side_key in ('light', 'dark'):
        for f in man['figures']:
            rel = f'figures/l05/{f[side_key]}'
            cur_b = (ROOT / rel).read_bytes()
            assert hashlib.sha256(cur_b).hexdigest() == f[f'{side_key}_sha256'], rel
            assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    for e in man['interact']:
        for name, sha in figbuild._interact_files(e):
            rel = f'figures/l05/{name}'
            cur_b = (ROOT / rel).read_bytes()
            assert hashlib.sha256(cur_b).hexdigest() == sha, rel
            assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    assert (ROOT / 'figures/l05/numbers.md').read_bytes() == \
        _git_bytes(PKG_BASE, 'figures/l05/numbers.md'), 'figures/l05/numbers.md: не байт-в-байт PKG_BASE'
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
                '173/289/33/19', 'героев 19', 'VIS-26 marks 95 / new 123', 'VIS-26, пакет 6', '27 слайдов',
                '111 ячеек', '43 метки', '25 новых md', '509', '161/297/32/19'):
        assert tok in d8, f'ADR 0047 D8: нет «{tok}»'
    d31 = adr34.split('### D3.1', 1)[1].split('### D4', 1)[0]
    for tok in ('VIS-26, пакет 5', '514', '173/289/33/19', '103 ячейки', '40 меток', '21 новый md', '6 блоков',
                'VIS-26, пакет 6', '27 слайдов', '111 ячеек', '43 метки', '25 новых md', '509', '161/297/32/19',
                '11 секций'):
        assert tok in d31, f'ADR 0034 D3.1: нет «{tok}»'
    for tok in ('VIS-26, пакет 5', 'VIS-193.05', 'VIS-196.05', 'FILL_DEBT_05', '26 слайдов', '103 ячейки',
                'SHRUNK_OK_05', '173/289/33/19', 'VIS-26, пакет 6', 'VIS-193.06', 'VIS-196.06', 'FILL_DEBT_06'):
        assert tok in adr48, f'ADR 0048: нет «{tok}»'
    env01 = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    assert reg.registry_problems(env01) == [] and reg.block_problems(env01, 'VIS-26') == []
    assert len(reg.flatten(reg.BLOCKS)) == 509   # VIS-21: +4 rx (блок VIS-21 перед VIS-18)
    readme = (TESTS / 'README.md').read_text(encoding='utf-8')
    assert 'test_VIS26_05.py' in readme and 'VIS-26, пакет 5' in readme
    # --- детекторы
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-05-why')
    c['source'] = [x.replace('меньший эффект', 'больший эффект') for x in c['source']]
    assert _vis195_05_problems(mut, ai), 'подмена sha нового тезиса (05) не поймана'
    ai2 = _mod('ai_vis26_05_b', TESTS / 'test_AI_core_untouched.py')
    ai2.PINNED_EDITS_VIS26['new'][('05', 'vis26-05-why')]['sha256'] = '0' * 64
    assert ai2._pinned_vis26_layer_errors(ai2.resolve_base()), 'подмена sha записи VIS-26 (05) не поймана'
    ai3 = _mod('ai_vis26_05_c', TESTS / 'test_AI_core_untouched.py')
    ai3.INSERTED_CELL_IDS = frozenset(x for x in ai3.INSERTED_CELL_IDS if x != 'vis26-05-why')
    assert ai3._pinned_vis26_layer_errors(ai3.resolve_base()), 'удаление id 05 из INSERTED_CELL_IDS не поймано'
    bad = copy.deepcopy(man)
    bad['notebook_sha256'] = '0' * 64
    assert bad['cache_key'] != figbuild._cache_key(bad['notebook_sha256'], bad['requirements_sha256'],
                                                   bad['tool_sha256'], bad['docker_image_id']), \
        'подмена notebook_sha256 манифеста l05 не поймана'
    tmp = ROOT / 'site_out' / 'vis26-05-shots' / 'tmp'
    tmp.mkdir(parents=True, exist_ok=True)
    p = tmp / 'manifest-bad.json'
    p.write_text(json.dumps(bad), encoding='utf-8')
    assert not figbuild._manifest_ok(p, bad.get('cache_key') or ''), 'подмена notebook_sha256 манифеста не поймана'
    bad = copy.deepcopy(man)
    bad['cache_key'] = '0' * 64
    assert not figbuild._manifest_ok(FIG / 'l05' / 'manifest.json', bad['cache_key']), 'STALE cache_key не пойман'
    assert _facts.adr_revision_of(adr47.replace('ревизия 34', 'ревизия 26', 1)) == 26
    assert _facts.adr_revision_of(adr34.replace('ревизия 27', 'ревизия 19', 1)) == 19


# ---------------------------------------------------------------- VIS-196.05: границы 05

REBASE_NODES_05 = [
    'tests/test_VIS26_08.py', 'tests/test_VIS26_11.py', 'tests/test_VIS136.py',
    'tests/test_AI_core_untouched.py', 'tests/test_VIS26.py', 'tests/test_VIS26_01.py', 'tests/test_VIS26_16.py',
    'tests/test_VIS26_03.py', 'tests/test_VIS26_04.py', 'tests/test_VIS09b.py', 'tests/test_VIS09c.py',
    'tests/test_VIS09e.py', 'tests/test_VIS09f.py', 'tests/test_VIS11.py', 'tests/test_VIS16.py',
    'tests/test_VIS17.py', 'tests/test_VIS18.py', 'tests/test_VIS19.py', 'tests/test_VIS20.py',
    'tests/test_VIS22.py', 'tests/test_VIS25.py', 'tests/test_VIS27.py', 'tests/test_VIS28.py',
    'tests/test_VIS08a.py', 'tests/README.md', 'tests/test_VIS15.py', 'tests/test_VIS26_06.py', 'tests/test_VIS17.py',
    'tests/test_VIS07.py',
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
    r'^1\. Дизайн и анализ экспериментов/05\. [^/]+/lecture\.ipynb$',
    r'^1\. Дизайн и анализ экспериментов/06\. [^/]+/lecture\.ipynb$',
    r'^figures/l05/manifest\.json$', r'^figures/l06/manifest\.json$',
    r'^specs/VIS-26-05\.md$', r'^specs/VIS-26-06\.md$',
    r'^docs/decisions/(0047-visual-language|0034-lecture-environment|0048-slide-rules)\.md$',
    r'^1\. Дизайн и анализ экспериментов/15\.[^/]+/lecture\.ipynb$',
    r'^figures/l15/manifest\.json$',
    r'^specs/VIS-26-15\.md$', r'^tests/test_VIS26_15\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-15\.md$', r'^reports/cycles/VIS-26-15-round-\d+\.json$',
    r'^tests/(test_VIS26(_01|_16|_03|_04|_05|_06)?|test_AI_core_untouched|test_VIS09b|test_VIS09c|test_VIS09e|'
    r'test_VIS09f|test_VIS11|test_VIS16|test_VIS17|test_VIS18|test_VIS19|test_VIS20|test_VIS22|'
    r'test_VIS25|test_VIS27|test_VIS28|test_VIS08a|test_VIS15|test_V15|test_VIS07|test_ENV09)\.py$',   # пакет 6: test_ENV09 (b1e20cc)
    r'^tests/README\.md$',
    # VIS-26, пакет 5: узкая правка белого списка форманом 8d42770 (test_V15 в блоке VIS-26; 478 сохранено)
    r'^tests/(allowlist_registry|test_ENV01)\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-05\.md$',
    r'^reports/(coder|tester|reviewer)-VIS-26-06\.md$',
    r'^reports/cycles/VIS-26-05-round-\d+\.json$',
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


def test_vis196_05_boundaries():
    """VIS-196.05: дифф от PKG_BASE ('d22a4ea') ⊆ разрешённых путей §8 (ноутбук 05, figures/l05/manifest.json,
    specs/VIS-26-05.md, tests/ADR/README/отчёты); ноутбуки 01/02/03/04/16 и прочих 18 равны PKG_BASE; практики
    не тронуты; существующие 82 ячейки 05 (cell_type/source/outputs/execution_count/id) байт-в-байт, metadata
    байт-в-байт кроме slideshow у 19 (17 slide + 2 fragment), прочих меток нет; 21 новый md — ровно
    {cell_type, metadata{id, slideshow}, source} без top-level id; TOC 19, чтение 27, ENV-06 группы 05 — 2/5
    ([75,76,77], [94,95]); figures/l05 изменён только manifest.json (переименований нет, остальное байт-в-байт);
    course_viz/env/design/site/data и figures (кроме manifest l05) не тронуты; test_B13h, research/**, voice-defense*
    не тронуты; assert'ы ре-бейзлайн-узлов не уменьшены; test_AI_core_untouched зелёный; мастер test_VIS26.py не
    ослаблен; c55/c14/c17/c20/c23/c24/c47 и прочие фигурные/интерактивные ячейки без меток."""
    nb = _nb()
    base = _base_nb()
    cur = _base_cells(nb)
    assert len(cur) == 82 and len(base['cells']) == 82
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
    assert len(new_cells) == 21
    for c in new_cells:
        cid = _cell_id(c)
        assert set(c) == {'cell_type', 'metadata', 'source'}, sorted(set(c))
        assert c['cell_type'] == 'markdown'
        assert set(c['metadata']) == {'id', 'slideshow'} and c['metadata']['slideshow'] == \
            {'slide_type': NEW_KINDS[cid], 'only': True}
        assert 'id' not in c
        assert not re.search(r'^\s{0,3}#{1,6}\s', _src(c), re.M)
    build = _mod('env_build_vis26_05_196', ROOT / 'env' / 'build.py')
    data = build.build_lesson_data(copy.deepcopy(nb), type('L', (), {'id': 'x', 'slug': 'x'})())
    assert len(data['slides']) == BASE_READING
    m26 = _m26()
    assert len(m26._blocks(data)) == BASE_TOC and len(m26._required(data, 'l05')) == 15
    assert [s['title'] for s in data['deck']['slides']] == TITLES
    assert len(data['deck']['slides']) == 26
    assert len(data['cells']) == 103
    grp = data.get('groups') or []
    assert len(grp) == 2 and grp[0].get('cells') == [75, 76, 77] and grp[1].get('cells') == [94, 95], grp
    by_i = {c['i']: c for c in data['cells']}
    assert by_i[75]['id'] == 'b14-func' and by_i[76]['id'] == 'b14-demo' and by_i[77]['id'] == 'b14-check'
    assert by_i[94]['id'] == '9aaf00dc248c' and by_i[95]['id'] == 'q02-ml-mcse'
    for cid in ('87180cf6e401', '0c974ae783fb', '62478f1c6eb4', '395534058e95', 'f8e0eeceee74',
                'ed472069ee99', 'd0944f677ba7'):
        assert (next(c for c in nb['cells'] if _cell_id(c) == cid).get('metadata') or {}).get('slideshow') is None, cid
    FOREIGN = ('docs/design/course-presentation.docx', 'docs/design/course-presentation.md', 'docs/design/course-presentation.pdf')   # трек дизайна (закоммичен 1042db1), не VIS-26/VIS-30
    # voice-defense (интеграция 0dc4058/95c5ded/8300ed0, вне VIS-26/VIS-30): внутренние материалы, в читку/сайт не экспортируются
    VOICE_FOREIGN = ('docs/design/README.md', 'docs/design/voice-defense-service.md')
    def _voice_foreign(p):
        return p.startswith('docs/design/voice-defense/') or p.startswith('research/voice-agent/') or p in VOICE_FOREIGN
    changed = [x for x in _git('diff', '--name-only', PKG_BASE).decode('utf-8').splitlines() if x and x not in FOREIGN and not _voice_foreign(x)]
    outside = sorted(x for x in changed if not any(re.match(rx, x) for rx in ALLOWED_DIFF_RX))
    assert outside == [], f'дифф пакета 5 вне разрешённых путей §8: {outside}'
    nb05_rel = NB05.relative_to(ROOT).as_posix()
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
    frozen = [x for x in _git('diff', '--name-only', PKG_BASE, '--', 'course_viz', 'env', 'design', 'site', 'data',
                              'figures', 'specs/VIS-19.md', 'specs/VIS-20.md', 'specs/VIS-22.md', 'specs/VIS-25.md',
                              'specs/VIS-27.md', 'specs/VIS-28.md', 'specs/VIS-26.md', 'specs/VIS-26-01.md',
                              'specs/VIS-26-16.md', 'specs/VIS-26-03.md', 'specs/VIS-26-04.md',
                              'tests/test_B13h.py', 'research', 'docs/design')
              .decode('utf-8').splitlines() if x]
    frozen = [x for x in frozen if x not in FOREIGN and not _voice_foreign(x)]
    # README-PR (0976e11/cb3676e): site/build_site.py — ссылки/шаблон экспорта README-PR (принятый слой; снимок cb3676e);
    # исключаем ровно этот путь, прочие замороженные зоны — прежний строгий список.
    assert 'site/build_site.py' in frozen
    assert (ROOT / 'site' / 'build_site.py').read_bytes() == _git_bytes('cb3676e', 'site/build_site.py')
    frozen = [x for x in frozen if x != 'site/build_site.py']
    # VIS-23/VIS-24: preview пересобран штатно (отчёт/база), sha — факт VIS-24
    assert 'figures/viz/preview.html' in frozen
    assert hashlib.sha256((ROOT / 'figures/viz/preview.html').read_bytes()).hexdigest() == \
        PREVIEW_SHA
    frozen = [x for x in frozen if x != 'figures/viz/preview.html']
    # VIS-30: механизм only + перевыгнанные манифесты 7 лекций (l05/l06 — ожидаемые выше)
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
                      'figures/l03/manifest.json', 'figures/l04/manifest.json', 'figures/l05/manifest.json',
                      'figures/l06/manifest.json', 'figures/l07/manifest.json', 'figures/l08/manifest.json', 'figures/l09/manifest.json', 'figures/l10/manifest.json', 'figures/l11/manifest.json', 'figures/l12/manifest.json', 'figures/l13/manifest.json', 'figures/l14/manifest.json',
                      'figures/l15/manifest.json', 'figures/l16/manifest.json', 'figures/l17/manifest.json', 'figures/p3/manifest.json'], \
        f'замороженные пути тронуты: {frozen}'
    cur_man = json.loads((FIG / 'l05' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l05/manifest.json').decode('utf-8'))
    assert _manifest_05_problems(cur_man, base_man) == []
    actual_changed = {x for x in _git('diff', '--name-only', PKG_BASE, '--', 'figures/l05')
                      .decode('utf-8').splitlines() if x}
    assert actual_changed == {'figures/l05/manifest.json'}, sorted(actual_changed)
    actual_changed06 = {x for x in _git('diff', '--name-only', PKG_BASE, '--', 'figures/l06')
                        .decode('utf-8').splitlines() if x}
    assert actual_changed06 == {'figures/l06/manifest.json'}, sorted(actual_changed06)
    for rel in REBASE_NODES_05:
        cur_txt = (ROOT / rel).read_text(encoding='utf-8', errors='replace') if (ROOT / rel).is_file() else ''
        base_txt = _git('show', f'{PKG_BASE}:{rel}').decode('utf-8', 'replace')
        if base_txt:
            assert len(re.findall(r'\bassert\b', cur_txt)) >= len(re.findall(r'\bassert\b', base_txt)), rel
    ai = _mod('ai_vis26_05_196', TESTS / 'test_AI_core_untouched.py')
    assert ai._pinned_vis26_layer_errors(ai.resolve_base()) == []
    assert ai._pinned_vis22_layer_errors(ai.resolve_base()) == []
    assert ai._pinned_vis20_layer_errors(ai.resolve_base()) == []
    assert ai.VIS26_KEYS == ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'] and len(ai.PINNED_EDITS_VIS26['new']) == 303 \
        and len(ai.PINNED_EDITS_VIS26['marks']) == 191
    assert ai.core_files_errors(ai.resolve_base(), ROOT, keys=['05']) == []
    assert m26.VIS26_DONE.get('05') == 'VIS-26' and '05' not in m26.VIS26_DEBT
    assert sum(len(v) for v in m26.VIS26_DEBT.values()) == 0
    mut = copy.deepcopy(data)
    mut['deck']['slides'][24]['title'] = 'чужой титул'
    mut['deck']['slides'][24]['section'] = 'чужой блок'
    mut['deck']['slides'][24]['cells'] = [i for i in mut['deck']['slides'][24]['cells']
                                          if next(c for c in mut['cells'] if c['i'] == i).get('id') != 'c82d5e19276f']
    assert m26._covered_map(mut, 'l05')['Какой метод выбрать'] is None, \
        'мастер не ловит пропажу покрытия 05'
