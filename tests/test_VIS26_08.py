"""VIS-26 пакет 08 — лекция 08 «Графическое тестирование»: колода 32 слайда (2 title + 30 text + 0 columns +
0 hero), 30 новых slides-only markdown-тезисов (vis26-08-*: 23 slide + 7 fragment), 9 меток существующих ячеек (все
slide), 164 ячейки, 39 меток (32 slide + 7 fragment), 0 новых фигур.

Инварианты VIS-193.08…VIS-196.08 (specs/VIS-26-08.md §9). Тест не содержит литерала «slides N» (ENV-181). Чтение 08 не
меняется (VIS-30: текст чтения = базовый ноутбук; тезисы — slides-only слой): 45 слайдов чтения, TOC 45 пунктов
(30 блоков H2/H3 = 28 требуемых + 2 служебных: «Библиотеки и реализация алгоритма», «Источники»), digest чтения 08 =
5940244432bb6eb259d70f2d18f55a9293282cb208113a26247ba3debdd5ec4b. Chrome-замер 08 (VIS-194.08, 1280×900):
32 слайда, over = ∅, SHRUNK_OK_08 = {}, FILL_DEBT_08 = {7,9,11,15,16,17,21,23,24,31}, min 0.420 (слайд 9),
minNonScript = 20, bodyClientWidth = 1824, dots 32, «N / 32», blockText == section. Манифест l08 перевыгнан штатно
(`figures/build.py --lesson 08`): изменились только notebook_sha256, cache_key и тайминги interact; фигуры/кадры/
numbers.md/report/baseline/preview — байт-в-байт PKG_BASE."""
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
NB08 = next(COURSE.glob('08*/lecture.ipynb'))
SPEC = ROOT / 'specs' / 'VIS-26-08.md'
PKG_BASE = 'e4bb582a'      # HEAD на момент спеки пакета 08 (specs/VIS-26-08.md)
NEW_MD = ['vis26-08-intro', 'vis26-08-refresh', 'vis26-08-motivation', 'vis26-08-formal', 'vis26-08-graph', 'vis26-08-algorithm', 'vis26-08-closed', 'vis26-08-examples', 'vis26-08-bonferroni', 'vis26-08-holm', 'vis26-08-fixed', 'vis26-08-gate', 'vis26-08-gate-eps', 'vis26-08-sim', 'vis26-08-ab-results', 'vis26-08-practice', 'vis26-08-when', 'vis26-08-pitfalls', 'vis26-08-conclusion', 'vis26-08-appendix-a', 'vis26-08-kfwer', 'vis26-08-fdp', 'vis26-08-appendix-b', 'vis26-08-entangled', 'vis26-08-groupseq', 'vis26-08-parametric', 'vis26-08-appendix-c', 'vis26-08-pd', 'vis26-08-relax', 'vis26-08-atmosphere']
AFTER = {'vis26-08-intro': '5ddP80s32Xom', 'vis26-08-refresh': 'CAmrEq2b2Xoo', 'vis26-08-motivation': '97XFBSPs2Xoo', 'vis26-08-formal': 'dPJBcq5U2Xop', 'vis26-08-graph': 'XbPC6dmR2Xoq', 'vis26-08-algorithm': 'S7WqjGAE2Xos', 'vis26-08-closed': 'tKUciD6E2Xot', 'vis26-08-examples': 'a-jWfhuE2Xou', 'vis26-08-bonferroni': 'mTAP7D9G2Xou', 'vis26-08-holm': 'yc1rlXOt2Xou', 'vis26-08-fixed': 'gen057', 'vis26-08-gate': '4Np9iJ5B2Xov', 'vis26-08-gate-eps': 'vis26-08-gate', 'vis26-08-sim': 'gen118', 'vis26-08-ab-results': 'vis26-08-sim', 'vis26-08-practice': 'zS-fWkCx2Xox', 'vis26-08-when': 'XcSsViLW2Xox', 'vis26-08-pitfalls': 'HipaWKKV2Xox', 'vis26-08-conclusion': 'vis26-08-pitfalls', 'vis26-08-appendix-a': 'F5ldzXtc2Xov', 'vis26-08-kfwer': '5ef2qdIH2Xow', 'vis26-08-fdp': 'OtZp3rKpxzGZ', 'vis26-08-appendix-b': 'Ani7xOFMyaTs', 'vis26-08-entangled': 'VtAADwj5ybMQ', 'vis26-08-groupseq': 'MdO_nWN3ygMC', 'vis26-08-parametric': '4grJqBiFykvD', 'vis26-08-appendix-c': 'yB7LYHH92Xow', 'vis26-08-pd': 'V4UG9NoQxnYm', 'vis26-08-relax': '3d6WQOavxqqs', 'vis26-08-atmosphere': 'icmt8VtqxpB-'}
NEW_KINDS = {'vis26-08-intro': 'fragment', 'vis26-08-refresh': 'slide', 'vis26-08-motivation': 'slide', 'vis26-08-formal': 'fragment', 'vis26-08-graph': 'slide', 'vis26-08-algorithm': 'slide', 'vis26-08-closed': 'slide', 'vis26-08-examples': 'fragment', 'vis26-08-bonferroni': 'slide', 'vis26-08-holm': 'slide', 'vis26-08-fixed': 'slide', 'vis26-08-gate': 'slide', 'vis26-08-gate-eps': 'slide', 'vis26-08-sim': 'slide', 'vis26-08-ab-results': 'slide', 'vis26-08-practice': 'fragment', 'vis26-08-when': 'slide', 'vis26-08-pitfalls': 'slide', 'vis26-08-conclusion': 'slide', 'vis26-08-appendix-a': 'fragment', 'vis26-08-kfwer': 'slide', 'vis26-08-fdp': 'slide', 'vis26-08-appendix-b': 'fragment', 'vis26-08-entangled': 'slide', 'vis26-08-groupseq': 'slide', 'vis26-08-parametric': 'slide', 'vis26-08-appendix-c': 'fragment', 'vis26-08-pd': 'slide', 'vis26-08-relax': 'slide', 'vis26-08-atmosphere': 'slide'}
LEADS = {'vis26-08-refresh': 'Краткое напоминание: FWER, FDR и классические поправки', 'vis26-08-motivation': 'Мотивация: от одного теста к сложному A/B-эксперименту', 'vis26-08-graph': 'Граф как математическая модель семейства гипотез', 'vis26-08-algorithm': 'Алгоритм последовательного тестирования', 'vis26-08-closed': 'Связь с замкнутой процедурой тестирования', 'vis26-08-bonferroni': 'Поправка Бонферрони как вырожденный граф', 'vis26-08-holm': 'Процедура Холма как граф', 'vis26-08-fixed': 'Фиксированная последовательность', 'vis26-08-gate': 'Гейткипинг для двух семейств', 'vis26-08-gate-eps': 'Гейткипинг с ε-рёбрами', 'vis26-08-sim': 'Симуляция для A/B-теста', 'vis26-08-ab-results': 'Что показала симуляция A/B-теста', 'vis26-08-when': 'Когда выбирать графический подход', 'vis26-08-pitfalls': 'Подводные камни и направления развития', 'vis26-08-conclusion': 'Заключение: как устроен графический подход', 'vis26-08-kfwer': 'Контроль k-FWER', 'vis26-08-fdp': 'Контроль FDP и асимптотический контроль FDR', 'vis26-08-entangled': 'Запутанные графы (entangled graphs)', 'vis26-08-groupseq': 'Групповые последовательные дизайны', 'vis26-08-parametric': 'Взвешенные параметрические тесты', 'vis26-08-pd': 'Фармакодинамическое исследование', 'vis26-08-relax': 'Исследование Pre-RELAX-AHF', 'vis26-08-atmosphere': 'Исследование ATMOSPHERE'}
OLD_MARKS = {'I-eB2nBw2Xok': 'slide', '5ddP80s32Xom': 'slide', 'dPJBcq5U2Xop': 'slide', 'a-jWfhuE2Xou': 'slide', 'zS-fWkCx2Xox': 'slide', 'b10b-app0': 'slide', 'F5ldzXtc2Xov': 'slide', 'Ani7xOFMyaTs': 'slide', 'yB7LYHH92Xow': 'slide'}
NUM_SOURCES = {'0.0001': 59, '0.012': 50, '0.01667': 50, '0.02': 50, '0.025': 67, '0.03': 59, '0.04': 67, '0.05': 5, '0.055': 55, '0.06': 59, '0.1': 125, '0.25': 113, '0.3': 130, '0.40': 5, '0.5': 113, '0.64': 5, '10': 5, '10 000': 125, '11': 118, '12': 19, '14': 10, '15': 113, '17': 75, '2.5': 73, '20': 5, '20 000': 74, '21': 19, '3': 130, '30': 123, '49': 75, '51': 130, '52': 130, '6': 124, '60': 75, '61': 75, '62%': 126, '63': 75, '65%': 126, '7': 10, '71': 75, '76': 75, '8': 126, '80': 73, '84': 124, '87%': 126, '9': 123, '95%': 126}
TITLES = ['08. Графическое тестирование', 'Введение и напоминание базовых концепций', 'Краткое напоминание: FWER, FDR и классические поправки', 'Мотивация: от одного теста к сложному A/B-эксперименту', 'Формальный аппарат графического подхода', 'Граф как математическая модель семейства гипотез', 'Алгоритм последовательного тестирования', 'Связь с замкнутой процедурой тестирования', 'Детальный разбор ключевых примеров', 'Поправка Бонферрони как вырожденный граф', 'Процедура Холма как граф', 'Фиксированная последовательность', 'Гейткипинг для двух семейств', 'Гейткипинг с ε-рёбрами', 'Симуляция для A/B-теста', 'Что показала симуляция A/B-теста', 'Сравнительный анализ и практические рекомендации', 'Когда выбирать графический подход', 'Подводные камни и направления развития', 'Заключение: как устроен графический подход', 'Приложение', 'Приложение А. Расширения для обобщённых метрик ошибок', 'Контроль k-FWER', 'Контроль FDP и асимптотический контроль FDR', 'Приложение Б. Методологические расширения графического подхода', 'Запутанные графы (entangled graphs)', 'Групповые последовательные дизайны', 'Взвешенные параметрические тесты', 'Приложение В. Примеры применения графических процедур в клинических исследованиях', 'Фармакодинамическое исследование', 'Исследование Pre-RELAX-AHF', 'Исследование ATMOSPHERE']
LAYOUTS = ['title'] + ['text'] * 19 + ['title'] + ['text'] * 11
SECTIONS = ['08. Графическое тестирование'] + ['Введение и напоминание базовых концепций'] * 3 + ['Формальный аппарат графического подхода'] * 4 + ['Детальный разбор ключевых примеров'] * 8 + ['Сравнительный анализ и практические рекомендации'] * 4 + ['Приложение'] + ['Приложение А. Расширения для обобщённых метрик ошибок'] * 3 + ['Приложение Б. Методологические расширения графического подхода'] * 4 + ['Приложение В. Примеры применения графических процедур в клинических исследованиях'] * 4
TC = [585, 672, 584, 825, 577, 593, 575, 585, 616, 521, 522, 478, 600, 584, 650, 585, 610, 596, 689, 713, 729, 616, 592, 504, 570, 696, 693, 637, 722, 680, 652, 580]
FRAGMENTS = [0, 1, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0]
FIGS = [0] * 32
CARDS = {0: ['I-eB2nBw2Xok'], 1: ['5ddP80s32Xom', 'vis26-08-intro'], 2: ['vis26-08-refresh'], 3: ['vis26-08-motivation'], 4: ['dPJBcq5U2Xop', 'vis26-08-formal'], 5: ['vis26-08-graph'], 6: ['vis26-08-algorithm'], 7: ['vis26-08-closed'], 8: ['a-jWfhuE2Xou', 'vis26-08-examples'], 9: ['vis26-08-bonferroni'], 10: ['vis26-08-holm'], 11: ['vis26-08-fixed'], 12: ['vis26-08-gate'], 13: ['vis26-08-gate-eps'], 14: ['vis26-08-sim'], 15: ['vis26-08-ab-results'], 16: ['zS-fWkCx2Xox', 'vis26-08-practice'], 17: ['vis26-08-when'], 18: ['vis26-08-pitfalls'], 19: ['vis26-08-conclusion'], 20: ['b10b-app0'], 21: ['F5ldzXtc2Xov', 'vis26-08-appendix-a'], 22: ['vis26-08-kfwer'], 23: ['vis26-08-fdp'], 24: ['Ani7xOFMyaTs', 'vis26-08-appendix-b'], 25: ['vis26-08-entangled'], 26: ['vis26-08-groupseq'], 27: ['vis26-08-parametric'], 28: ['yB7LYHH92Xow', 'vis26-08-appendix-c'], 29: ['vis26-08-pd'], 30: ['vis26-08-relax'], 31: ['vis26-08-atmosphere']}
COVER_SLIDES = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 16, 17, 18, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31]
SPEC_SHA = {'vis26-08-intro': '122b33e91d469a008414ae5025542446076818bcb1377e5894d1da0bb3e695de', 'vis26-08-refresh': 'f41534c18c7eefe647532537cf5aba4cd6a4ea7c91db28e18279110286472086', 'vis26-08-motivation': '24368e7aaffcf1c9af7103ec272c2bcd2c5d3be9c985db8fe248c8bcb6635d4d', 'vis26-08-formal': 'ddaec2f7b7d6c97ae45e308cc1ada0af3e6c2d9e83054e09ac7fa96b127706d7', 'vis26-08-graph': '773e78557b81805933428bd24cb2357d26be83883a67a27864f06ffbc6477a37', 'vis26-08-algorithm': '8e6666bdabfa13d944dbfbdae92b9a875ea3d0ff15a3b49f67098402bbcc3653', 'vis26-08-closed': 'b71027dab9eb8f838f9275d44196dc8f898e95782ad98957d7ca4b6c756da111', 'vis26-08-examples': '5655d9afca0d7d5aa3d258316dfc70bfe2b02aec8361b6ec227c9966c1add6ee', 'vis26-08-bonferroni': 'd80a7057170dcc78b24031762c25fc200408aaa86a9301d94f87f6eff8785e01', 'vis26-08-holm': 'b34a0462fcc9c766da28bad5b146e9cc1910ea12a6484d74741b36e344582142', 'vis26-08-fixed': 'e9ee17ff3c328eddee01b498f7336a0ba224e2342ec051bd4909841f106821ab', 'vis26-08-gate': '8c454338d8901eeb7b3454b48104d7868ec7abc09508dbd3562d621cb697d8ae', 'vis26-08-gate-eps': 'd0e315f0a4f0e49f9e787c680407d6156c4219a92da62b1376d5e91d96c35ba5', 'vis26-08-sim': '06b6604e5663da825a5a117759b72cdbf12ccbc8bb415ac6e55ea433a9be49dd', 'vis26-08-ab-results': '435eeb014b0030e0960929c4df36ad48a03d3ec0d3c27cadbeafb6af8938a8bf', 'vis26-08-practice': '945971b0d5510cc6a41fff763355d05ff0427f15d5f9292b17ddbb517894b86b', 'vis26-08-when': '83a7cd1ec88ca86d781d02d4f94a1b3b70cff73d2184a6af6c0373b9795d223f', 'vis26-08-pitfalls': '7f36537b61a1e54c017bbe88eddb173766bdc70d5f3ce9c8da01b781d7b75240', 'vis26-08-conclusion': 'd4fde882f2c24028d08d7e601062f0955106ad693236743c9db03f73889ba19a', 'vis26-08-appendix-a': 'eb8ac13ceed233802c87801b0e1e734cfc299cf926640247e8a4b7e40f0e5fa7', 'vis26-08-kfwer': 'd7ace02cc92c68a44e8a494f64e66f245ed73c45ebcd7f17fdf0430a2d7132a5', 'vis26-08-fdp': '83522ae9098b1d29b8aefb992dea3b3d2bc4918bcb0795557db5a8c8790c5149', 'vis26-08-appendix-b': '60444e0cf7ab3cc3bb85f34508beb4b6e21a9e8257fa683aa47f12e9bb9e2aaf', 'vis26-08-entangled': '77ff0ca98237b6945d827d64763b628a3c51e37b7988e7dd0a720928859026cc', 'vis26-08-groupseq': '86c0a8aaf677714dbfc6d060c7ff55511021a89a92d616c41b6c785b21c0de49', 'vis26-08-parametric': '4115cff17fab14b933fb052e6e5a1914e930dd81b0293ce369a5281d9435840d', 'vis26-08-appendix-c': '624d24492d12cd6161ea28720b093d9480eed9153dff0b6dd4f81e58bbdf2ee0', 'vis26-08-pd': 'd794c8638f35dc5b99469e9b3f56a51cc2d1502fe998369cb4d8aa5220ea8b15', 'vis26-08-relax': '4101979b499c8b24c75f871c713d9c5673c4acc3bea95c6dd8d59fed17ecc128', 'vis26-08-atmosphere': 'b58ef65c3b0c2d665abcac94fd79892b6c2e55a70b6be11d12ee75f5250e07cf'}
NEW_MD_TC = {'vis26-08-intro': 632, 'vis26-08-refresh': 584, 'vis26-08-motivation': 825, 'vis26-08-formal': 538, 'vis26-08-graph': 593, 'vis26-08-algorithm': 575, 'vis26-08-closed': 585, 'vis26-08-examples': 582, 'vis26-08-bonferroni': 521, 'vis26-08-holm': 522, 'vis26-08-fixed': 478, 'vis26-08-gate': 600, 'vis26-08-gate-eps': 584, 'vis26-08-sim': 650, 'vis26-08-ab-results': 585, 'vis26-08-practice': 562, 'vis26-08-when': 596, 'vis26-08-pitfalls': 689, 'vis26-08-conclusion': 713, 'vis26-08-appendix-a': 563, 'vis26-08-kfwer': 592, 'vis26-08-fdp': 504, 'vis26-08-appendix-b': 508, 'vis26-08-entangled': 696, 'vis26-08-groupseq': 693, 'vis26-08-parametric': 637, 'vis26-08-appendix-c': 641, 'vis26-08-pd': 680, 'vis26-08-relax': 652, 'vis26-08-atmosphere': 580}
NEW_TC = NEW_MD_TC
OLD_SHA08 = '3cc918452dbc355d767d22d5bbdbf2a553de9c18967819a26640d00052a1d52e'
OLD_CACHE08 = '284d0c0fbd54b8c43419d9559c44c176b6ee0f9bff435d11270890dbc5211e67'
NEW_SHA08 = 'c31b2dd0f6c5efd20310bf448f65624d3e55d7834827d01ec91bca152b25c93b'
NEW_CACHE08 = 'b290f0d33e257b4705b7da04f260660298f34d33c707d892dfba7d312862de36'
TOOL_SHA = '732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458'
EXCLUDED_TOKENS = {'0', '1', '2', '5'}
TOKEN_RX = re.compile(r'(?<![\w.,])[−+-]?\d+(?:[ \u00a0]\d{3})*(?:[.,]\d+)?%?')
BASE_READING = 45
BASE_TOC = 45
BASE_BLOCKS = 30
READ_DIGEST_08 = '5940244432bb6eb259d70f2d18f55a9293282cb208113a26247ba3debdd5ec4b'
REPORT_SHA = '2e74d42657238f8b9ccac02fd93370f7ef4564370ca83b363f948d66cbd6e9f7'
PREVIEW_SHA = 'c1191e8bb83960e192fd40ff61d58c1391b1f973494b89bfeec9b8fc560d4a51'
REPORT_FP = 'e65132cd7c1277b73207080f0adebe4aaa624534897d397e02cb6851e3b7dc6e'
BASELINE_SHA = 'b4bd6b8c638b79b4baf894ef0d85021537e1bd4997c899a3f71461a76460f07f'
SERVICE_IDS = ('DDhG-0l9WcGc', 'l08-sources')
HEAVY_IDS = ('CAmrEq2b2Xoo', '97XFBSPs2Xoo', 'XbPC6dmR2Xoq', 'S7WqjGAE2Xos', 'tKUciD6E2Xot', 'mTAP7D9G2Xou', 'yc1rlXOt2Xou', 'gen057', '4Np9iJ5B2Xov', 'gen118', 'XcSsViLW2Xox', 'HipaWKKV2Xox', '5ef2qdIH2Xow', 'OtZp3rKpxzGZ', 'VtAADwj5ybMQ', 'MdO_nWN3ygMC', '4grJqBiFykvD', 'V4UG9NoQxnYm', '3d6WQOavxqqs', 'icmt8VtqxpB-')
HEADER_IDS = {'5ddP80s32Xom', 'dPJBcq5U2Xop', 'a-jWfhuE2Xou', 'zS-fWkCx2Xox', 'b10b-app0', 'F5ldzXtc2Xov', 'Ani7xOFMyaTs', 'yB7LYHH92Xow'}
TITLE_NEW_SLIDES = {2: 'vis26-08-refresh', 3: 'vis26-08-motivation', 5: 'vis26-08-graph', 6: 'vis26-08-algorithm', 7: 'vis26-08-closed', 9: 'vis26-08-bonferroni', 10: 'vis26-08-holm', 11: 'vis26-08-fixed', 12: 'vis26-08-gate', 13: 'vis26-08-gate-eps', 14: 'vis26-08-sim', 15: 'vis26-08-ab-results', 17: 'vis26-08-when', 18: 'vis26-08-pitfalls', 19: 'vis26-08-conclusion', 22: 'vis26-08-kfwer', 23: 'vis26-08-fdp', 25: 'vis26-08-entangled', 26: 'vis26-08-groupseq', 27: 'vis26-08-parametric', 29: 'vis26-08-pd', 30: 'vis26-08-relax', 31: 'vis26-08-atmosphere'}
FILL_DEBT_08 = frozenset({7, 9, 11, 15, 16, 17, 21, 23, 24, 31})
FILL_MIN_08 = 0.42
FILL_MIN_SLIDES_08 = frozenset({9})
SHRUNK_OK_08 = {}
SHRUNK_TITLE_08 = {}
NUM_TOKENS = 47


def _src(c):
    s = c.get('source', '')
    return ''.join(s) if isinstance(s, list) else (s or '')


def _cell_id(c):
    return (c.get('metadata') or {}).get('id') or c.get('id')


def _by_id(cells, cid):
    return next((c for c in cells if _cell_id(c) == cid), None)


def _nb():
    return json.loads(NB08.read_text(encoding='utf-8'))


def _git_bytes(rev, rel):
    r = subprocess.run(['git', 'show', f'{rev}:{rel}'], cwd=ROOT, capture_output=True)
    return r.stdout if r.returncode == 0 else None


def _base_nb():
    raw = _git_bytes(PKG_BASE, NB08.relative_to(ROOT).as_posix())
    assert raw, 'нет снимка ноутбука 08 на PKG_BASE'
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
    return _mod('vis26_master_for_08', TESTS / 'test_VIS26.py')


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
    pat = re.compile(r"^`(vis26-08-[a-z0-9-]+)` \((?:fragment|slide); after `([^`]+)`\):\n```markdown\n(.*?)\n```",
                     re.M | re.S)
    return {mm.group(1): (mm.group(3), mm.group(2)) for mm in pat.finditer(sec)}


def _build_data(nb):
    build = _mod('env_build_vis26_08_src', ROOT / 'env' / 'build.py')
    return build.build_lesson_data(nb, type('L', (), {'id': 'x', 'slug': 'x'})())


def _build_data_full(nb, tmp_path):
    """In-memory модель сборки l08 с фигурами и interact из манифеста (как `_build_lesson`): layout/фигуры/hero те же,
    что в собранном сайте. Используется в детекторах VIS-193.08: на неизменённом ноутбуке `_vis193_08_problems` == []."""
    build = _mod('env_build_vis26_08_src2', ROOT / 'env' / 'build.py')
    lesson = SimpleNamespace(id='x', slug='l08', number='08', notebook=NB08)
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


def _man_files_08(m):
    out = []
    for f in m['figures']:
        out += [f['light'], f['dark']]
    for e in m['interact']:
        for fr in e['frames']:
            out += [fr['files']['light'], fr['files']['dark']]
        if e.get('ref'):
            out += [e['ref']['light'], e['ref']['dark']]
    return out


# ---------------------------------------------------------------- VIS-193.08: покрытие

def _vis193_08_problems(datas, manifest, m26):
    """Пакетная проверка колоды 08: мастер `_vis26_problems` + состав §3 + запрет служебных/H3-шапок и
    посторонних фигур/code в колоде."""
    d = datas['l08']
    problems = list(m26._vis26_problems(datas, manifest))
    if len(m26._blocks(d)) != BASE_BLOCKS:
        problems.append(f'TOC 08: блоков {len(m26._blocks(d))} != {BASE_BLOCKS}')
    if len(m26._required(d, 'l08')) != 28:
        problems.append(f'требуемых блоков 08: {len(m26._required(d, "l08"))} != 28')
    slides = (d.get('deck') or {}).get('slides') or []
    if len(slides) != 32:
        problems.append(f'слайдов 08: {len(slides)} != 32')
    if [s['title'] for s in slides] != TITLES:
        problems.append('титулы слайдов != §3')
    if [s['layout'] for s in slides] != LAYOUTS:
        problems.append('layouts слайдов != §3')
    if [s['section'] for s in slides] != SECTIONS:
        problems.append('sections слайдов != §3')
    if len({s['section'] for s in slides}) != 9:
        problems.append('уникальных секций != 9')
    if any(s.get('layout_error') for s in slides):
        problems.append('есть layout_error')
    by_i = {c['i']: c for c in d['cells']}
    deck_ids = {by_i[i].get('id') for s in slides for i in (s.get('cells') or []) if i in by_i}
    for cid in SERVICE_IDS:
        if cid in deck_ids:
            problems.append(f'служебная {cid} не должна входить в колоду 08')
    for cid in HEAVY_IDS:
        if cid in deck_ids:
            problems.append(f'H3-шапка {cid} не должна входить в колоду 08')
    for cid in HEADER_IDS:
        if cid not in deck_ids:
            problems.append(f'H2-ячейка {cid} должна входить в колоду 08')
    fig_ids = sorted(by_i[i].get('id') or f'#{i}' for s in slides for i in (s.get('cells') or [])
                     if (by_i.get(i, {}).get('figures') or by_i.get(i, {}).get('interact')))
    if fig_ids != []:
        problems.append(f'фигурные/interact-ячейки в колоде 08 != []: {fig_ids}')
    code_ids = sorted(str(by_i[i].get('id')) for s in slides for i in (s.get('cells') or [])
                      if by_i.get(i, {}).get('type') == 'code')
    if code_ids != []:
        problems.append(f'code-ячейки в колоде 08 != []: {code_ids}')
    for n, want in CARDS.items():
        if n >= len(slides):
            continue
        got = [by_i[i].get('id') for i in slides[n]['cells'] if i in by_i]
        if got != want:
            problems.append(f'слайд {n}: cards {got} != {want}')
    cov = m26._covered_map(d, 'l08')
    if [cov[t] for _, t in m26._required(d, 'l08')] != COVER_SLIDES:
        problems.append(f'покрытие 08 не совпадает с §2: {[cov[t] for _, t in m26._required(d, "l08")]}')
    if len(slides) == 32:
        if slides[0]['title'] != '08. Графическое тестирование':
            problems.append('титул 0 != H1')
        for n, cid in TITLE_NEW_SLIDES.items():
            want_i = next((c['i'] for c in d['cells'] if c.get('id') == cid), -1)
            if slides[n]['cells'] != [want_i]:
                problems.append(f'слайд {n} не ровно {cid}')
            if slides[n]['title'] != LEADS[cid]:
                problems.append(f'слайд {n}: title != bold-лид {cid}')
            if slides[n]['layout'] != 'text':
                problems.append(f'слайд {n}: layout != text')
    return problems


def test_vis193_08_coverage_and_deck(built_site, tmp_path):
    """VIS-193.08: 08 — не ADR_CORE, но CORE_KEY; колода marked/draft=false, 32 слайда §3
    (2 title + 30 text + 0 columns + 0 hero), 9 уникальных секций (H1 + 8 H2), титул 0 == H1; TOC 45 пунктов (30 блоков H2/H3 = 28
    требуемых + 2 служ.: i=1, i=163; H1 1 + H2 9 + H3 21 + H4 14), покрытие 28/28; служебные/H3-шапки не в колоде;
    фигур/code в колоде нет; `_vis26_problems` и `_vis193_08_problems` пусты. Детекторы (in-memory пересборка с
    фигурами/кадрами манифеста): пропажа слайдов, переименование title/секции, ATX в видимой md (TOC 31), метка
    служебной/шапки (33 слайда), снятие метки, перестановка vis26-08-conclusion — красные."""
    m26 = _m26()
    _, manifest, datas = m26._env(built_site)
    d = datas['l08']
    assert d['deck']['split'] == 'marked' and d['deck']['draft'] is False
    slides = d['deck']['slides']
    assert len(slides) == 32
    assert [s['n'] for s in slides] == list(range(32))
    assert [s['title'] for s in slides] == TITLES
    assert [s['layout'] for s in slides] == LAYOUTS
    assert [s['section'] for s in slides] == SECTIONS
    assert Counter(s['layout'] for s in slides) == {'title': 2, 'text': 30}
    assert len({s['section'] for s in slides}) == 9
    assert slides[0]['title'] == '08. Графическое тестирование'
    assert not any(s.get('layout_error') for s in slides)
    blocks = m26._blocks(d)
    assert len(blocks) == BASE_BLOCKS
    env40 = _mod('env40_for_vis26_08', TESTS / 'test_ENV40.py')
    toc = env40.toc_entries(d, False)
    assert len(toc) == BASE_TOC and Counter(e['level'] for e in toc) == {1: 1, 2: 9, 3: 21, 4: 14}, \
        (len(toc), dict(Counter(e['level'] for e in toc)))
    req = m26._required(d, 'l08')
    assert len(req) == 28
    service = sorted(b['text'] for b in blocks if m26._is_service(b['text'], 'l08'))
    assert service == sorted(['Библиотеки и реализация алгоритма', 'Источники'])
    bi = {b['i']: b['text'] for b in blocks}
    assert bi[1] == 'Библиотеки и реализация алгоритма'
    assert bi[3] == 'Введение и напоминание базовых концепций'
    assert bi[15] == 'Формальный аппарат графического подхода'
    assert bi[51] == 'Детальный разбор ключевых примеров'
    assert bi[91] == 'Сравнительный анализ и практические рекомендации'
    assert bi[101] == 'Приложение'
    assert bi[102] == 'Приложение А. Расширения для обобщённых метрик ошибок'
    assert bi[123] == 'Приложение Б. Методологические расширения графического подхода'
    assert bi[136] == 'Приложение В. Примеры применения графических процедур в клинических исследованиях'
    assert bi[163] == 'Источники'
    cov = m26._covered_map(d, 'l08')
    assert [cov[t] for _, t in req] == COVER_SLIDES
    assert all(v is not None for v in cov.values())
    assert m26._vis26_problems(datas, manifest) == []
    assert _vis193_08_problems(datas, manifest, m26) == []
    by_i = {c['i']: c for c in d['cells']}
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
    # --- детекторы
    base_full = _build_data_full(_nb(), tmp_path)
    mut0 = copy.deepcopy(datas)
    mut0['l08'] = base_full
    assert _vis193_08_problems(mut0, manifest, m26) == [], \
        'in-memory модель с фигурами/кадрами не совпадает с собранной колодой 08 — детекторы были бы вакуумными'
    assert [s['layout'] for s in base_full['deck']['slides']] == LAYOUTS
    for n in (12, 20, 31):
        mut = copy.deepcopy(datas)
        mut['l08']['deck']['slides'].pop(n)
        assert m26._vis26_problems(mut, manifest), f'пропажа слайда {n} 08 не поймана мастером'
        assert _vis193_08_problems(mut, manifest, m26), f'пропажа слайда {n} 08 не поймана пакетной проверкой'
    for n in (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 14, 15, 16, 17, 18, 19, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30):
        mut = copy.deepcopy(datas)
        mut['l08']['deck']['slides'].pop(n)
        assert _vis193_08_problems(mut, manifest, m26), f'пропажа слайда {n} 08 не поймана пакетной проверкой'
    mut = copy.deepcopy(datas)
    mut['l08']['deck']['slides'][2]['title'] = 'чужой титул'
    assert _vis193_08_problems(mut, manifest, m26), 'переименование title не поймано'
    mut = copy.deepcopy(datas)
    mut['l08']['deck']['slides'][2]['section'] = 'чужая секция'
    assert _vis193_08_problems(mut, manifest, m26), 'переименование section не поймано'
    nbm = copy.deepcopy(_nb())
    c = next(x for x in nbm['cells'] if x.get('cell_type') == 'markdown'
             and not (x.get('metadata') or {}).get('slideshow')
             and not ''.join(x.get('source', [])).lstrip().startswith('#'))
    c['source'] = ['### Лишний блок\n', '\n'] + list(c['source'])
    data_m = _build_data_full(nbm, tmp_path)
    assert len(m26._blocks(data_m)) == BASE_BLOCKS + 1, 'новый ATX не увеличил TOC 08 на один блок'
    mut = copy.deepcopy(datas)
    mut['l08'] = data_m
    assert any('TOC 08: блоков 31 != 30' in p for p in _vis193_08_problems(mut, manifest, m26)), \
        'новый H3 (TOC 31 блок) у DONE 08 не пойман'
    for cid in ('DDhG-0l9WcGc', 'CAmrEq2b2Xoo'):
        nbm = copy.deepcopy(_nb())
        cc = _by_id(nbm['cells'], cid)
        cc.setdefault('metadata', {})['slideshow'] = {'slide_type': 'slide'}
        data_m = _build_data_full(nbm, tmp_path)
        assert len(data_m['deck']['slides']) == 33, (cid, len(data_m['deck']['slides']))
        mut = copy.deepcopy(datas)
        mut['l08'] = data_m
        assert _vis193_08_problems(mut, manifest, m26), f'метка {cid} 08 не поймана'
    for cid in ('I-eB2nBw2Xok', '5ddP80s32Xom'):
        nbm = copy.deepcopy(_nb())
        _by_id(nbm['cells'], cid)['metadata'].pop('slideshow', None)
        data_m = _build_data_full(nbm, tmp_path)
        assert len(data_m['deck']['slides']) == 31, (cid, len(data_m['deck']['slides']))
        mut = copy.deepcopy(datas)
        mut['l08'] = data_m
        assert _vis193_08_problems(mut, manifest, m26), f'снятие slide с {cid} не поймано'
    nbm = copy.deepcopy(_nb())
    cs = nbm['cells']
    i = next(k for k, c in enumerate(cs) if _cell_id(c) == 'vis26-08-conclusion')
    cell = cs.pop(i)
    j = next(k for k, c in enumerate(cs) if _cell_id(c) == 'icmt8VtqxpB-')
    cs.insert(j, cell)
    data_m = _build_data_full(nbm, tmp_path)
    mut = copy.deepcopy(datas)
    mut['l08'] = data_m
    assert _vis193_08_problems(mut, manifest, m26), 'перестановка vis26-08-conclusion не поймана'


# ---------------------------------------------------------------- VIS-194.08: тексты, численность, фигуры

def _vis194_08_problems(nb, build):
    problems = []
    cells = nb['cells']
    if len(cells) != 164:
        problems.append(f'ячеек {len(cells)} != 164')
    ids = [_cell_id(c) for c in cells if _cell_id(c)]
    if len(ids) != 164 or len(set(ids)) != 164:
        problems.append(f'id {len(ids)}/{len(set(ids))} != 164 уникальных')
    base = _base_cells(nb)
    if len(base) != 134:
        problems.append(f'базовых ячеек {len(base)} != 134')
    marked = [c for c in cells if (c.get('metadata') or {}).get('slideshow')]
    if len(marked) != 39:
        problems.append(f'меток {len(marked)} != 39')
    kinds = Counter((c.get('metadata') or {})['slideshow'].get('slide_type') for c in marked)
    if dict(kinds) != {'slide': 32, 'fragment': 7}:
        problems.append(f'метки {dict(kinds)} != 32 slide + 7 fragment')
    new_cells = [c for c in cells if _cell_id(c) in NEW_MD]
    if len(new_cells) != 30:
        problems.append(f'новых md-ячеек {len(new_cells)} != 30')
    marked_base = [c for c in marked if _cell_id(c) not in NEW_MD]
    if len(marked_base) != 9:
        problems.append(f'помеченных существующих {len(marked_base)} != 9')
    if sum(1 for c in new_cells if (c.get('metadata') or {}).get('slideshow', {}).get('only') is True) != 30:
        problems.append('не у всех новых md-ячеек slideshow.only == True')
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


def _manifest_08_problems(cur, old):
    """Манифест l08 после перевыгонки: только sha/cache + тайминги interact; содержимое (figures, имена, sha,
    SVG-кадры, tool/requirements/docker) == PKG_BASE; переименований нет."""
    problems = []
    if len(cur['figures']) != 17 or len(cur['interact']) != 2:
        problems.append(f'l08: figures/interact {len(cur.get("figures", []))}/{len(cur.get("interact", []))} != 17/2')
        return problems
    if cur['tool_sha256'] != old['tool_sha256'] or cur['tool_sha256'] != TOOL_SHA:
        problems.append('l08: tool_sha256 изменился')
    for k in ('requirements_sha256', 'docker_image_id'):
        if cur[k] != old[k]:
            problems.append(f'l08: {k} изменился')
    if cur['figures'] != old['figures']:
        problems.append('l08: figures изменились (переименований/новых фигур быть не должно)')
    if _strip_t(cur['interact']) != _strip_t(old['interact']):
        problems.append('l08: interact изменились сверх таймингов')
    if sorted(_man_files_08(cur)) != sorted(_man_files_08(old)):
        problems.append('l08: набор имён файлов изменился')
    return problems


def test_194_08_texts_composition_figures(built_site):
    """VIS-194.08: 32 слайда §3 (title/layout/tc/frag/cards/figs/section; hero == []); 164 ячейки, 164 id, 39 меток
    (32 slide + 7 fragment; 9 существующих + 30 новых md); 30 тезисов == §4 (sha/tc/bold-лид у slide, пункты 4–5,
    без ATX, якорь after); NUM_SOURCES 47 токенов подтверждены source+outputs базовых ячеек, лишних нет; новых фигур
    нет (манифест l08: 17 figures / 2 interact, содержимое == PKG_BASE, переименований нет); static-файлы + кадры/ref
    interact + numbers.md + report + baseline + preview байт-в-байт PKG_BASE. Детекторы: подмена числа/тезиса,
    удаление пункта, 6 пунктов, ATX, лишняя/снятая метка, сдвинутый якорь, чужая sha — красные."""
    m26 = _m26()
    viz = _mod('viz_vis26_08_194', TESTS / 'test_VIZ_figures.py')
    _, _manifest, datas = m26._env(built_site)
    d = datas['l08']
    slides = d['deck']['slides']
    by_i = {c['i']: c for c in d['cells']}
    assert len(slides) == 32
    assert [s['text_chars'] for s in slides] == TC
    assert [s['fragments'] for s in slides] == FRAGMENTS
    assert [s['figures'] for s in slides] == FIGS
    assert [s['title'] for s in slides] == TITLES
    assert [s['layout'] for s in slides] == LAYOUTS
    assert [s['section'] for s in slides] == SECTIONS
    assert len(d['cells']) == 164
    for n, ids_ in CARDS.items():
        got = [by_i[i].get('id') for i in slides[n]['cells']]
        assert got == ids_, (n, got)
    heroes = [(s['n'], next(by_i[i]['id'] for i in s['cells'] if by_i[i].get('figures')))
              for s in slides if s['layout'] == 'hero']
    assert heroes == []
    build = _mod('env_build_vis26_08_194', ROOT / 'env' / 'build.py')
    for s in slides:
        md = [by_i[i].get('source') or '' for i in s['cells'] if by_i[i].get('type') == 'markdown']
        assert sum(build._text_chars(x) for x in md) == s['text_chars'], s['n']
    nb = _nb()
    got = _vis194_08_problems(nb, build)
    assert got == [], got[:12]
    man = json.loads((FIG / 'l08' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l08/manifest.json').decode('utf-8'))
    assert _manifest_08_problems(man, base_man) == [], _manifest_08_problems(man, base_man)[:5]
    assert sorted(f['cell'] for f in man['figures']) == sorted(f['cell'] for f in base_man['figures'])
    for f in man['figures']:
        assert f['cell'] not in NEW_MD
        for side_key in ('light', 'dark'):
            rel = f'figures/l08/{f[side_key]}'
            cur_b = (ROOT / rel).read_bytes()
            assert hashlib.sha256(cur_b).hexdigest() == f[f'{side_key}_sha256'], rel
            assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    for name in sorted(set(_man_files_08(base_man))):
        rel = f'figures/l08/{name}'
        cur_b = (ROOT / rel).read_bytes()
        assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    assert (ROOT / 'figures/l08/numbers.md').read_bytes() == \
        _git_bytes(PKG_BASE, 'figures/l08/numbers.md'), 'figures/l08/numbers.md: не байт-в-байт PKG_BASE'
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
    c = _by_id(mut['cells'], 'vis26-08-bonferroni')
    c['source'] = [x.replace('0.05', '0.06') for x in c['source']]
    assert c['source'] != _by_id(nb['cells'], 'vis26-08-bonferroni')['source']
    assert _vis194_08_problems(mut, build), 'подмена числа тезиса не поймана'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-08-intro')
    c['source'] = c['source'][:2] + c['source'][3:]
    assert _vis194_08_problems(mut, build), 'удаление пункта не поймано'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-08-intro')
    c['source'] = c['source'][:-1] + ['- шестой пункт\n', c['source'][-1]]
    assert _vis194_08_problems(mut, build), '6 пунктов (>5) не поймано'
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-08-refresh')
    c['source'] = ['### Зачем\n', '\n'] + list(c['source'])
    assert _vis194_08_problems(mut, build), 'ATX-заголовок в новой md не пойман'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'DDhG-0l9WcGc').setdefault('metadata', {})['slideshow'] = {'slide_type': 'slide'}
    assert _vis194_08_problems(mut, build), 'лишняя метка (DDhG-0l9WcGc) не поймана'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'I-eB2nBw2Xok')['metadata'].pop('slideshow', None)
    assert _vis194_08_problems(mut, build), 'снятая метка (I-eB2nBw2Xok) не поймана'
    mut = copy.deepcopy(nb)
    cs = mut['cells']
    i = next(k for k, c in enumerate(cs) if _cell_id(c) == 'vis26-08-intro')
    cs[i], cs[i - 1] = cs[i - 1], cs[i]
    assert _vis194_08_problems(mut, build), 'сдвиг якоря vis26-08-intro не пойман'
    mut = copy.deepcopy(nb)
    _by_id(mut['cells'], 'vis26-08-refresh')['metadata']['id'] = 'vis26-08-xx'
    assert _vis194_08_problems(mut, build), 'подмена id не поймана'


# ---------------------------------------------------------------- VIS-194.08 (Chrome): замер 08

@pytest.fixture(scope='module')
def facts26_08(built_site):
    """Chrome-замер 08 (32 слайда, 1280×900): факты страницы `_PAGE_JS` test_VIS19 (как facts26_15)."""
    v19 = _mod('vis19_for_vis26_08', TESTS / 'test_VIS19.py')
    env26 = pytest.importorskip('test_ENV26')
    if not env26._find_browser():
        pytest.skip('нет headless-браузера')
    env_dir, _manifest, _datas = _m26()._env(built_site)
    facts = {}
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            for n in range(32):
                v19._open_slide(env26, cdp, origin, 'l08', n)
                facts[str(n)] = env26._evaluate(cdp, v19._PAGE_JS)
    out = ROOT / 'site_out' / 'vis26-08-shots'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'tester-browser-facts.json').write_text(json.dumps(facts, ensure_ascii=False), encoding='utf-8')
    return facts


def test_vis194_08_browser_fill_overflow(built_site, facts26_08):
    """VIS-194.08 (Chrome 32 слайда, 1280×900): порог fill.min_ratio = 0,5 не понижен; fill < 0,5 у не-title —
    ровно FILL_DEBT_08 (минимум FILL_MIN_08); авто-ужатия нет (SHRUNK_OK_08 = {}); переполнений/горизонтального
    скролла нет (`_page_contract_problems` == []); minNonScript = 20; bodyClientWidth = 1824; точки 32, «N / 32»,
    block-label == section; hero нет; пилотные реестры 02/16 не расширены."""
    tokens = json.loads((ROOT / 'design' / 'tokens.json').read_text(encoding='utf-8'))
    assert tokens['slide']['fill']['min_ratio'] == 0.5, 'порог fill.min_ratio понижен'
    v19 = _mod('vis19_for_vis26_08_det', TESTS / 'test_VIS19.py')
    facts = facts26_08
    assert len(facts) == 32, len(facts)
    assert Counter(f['layout'] for f in facts.values()) == {'title': 2, 'text': 30}
    assert v19._page_contract_problems({'l08': facts}, tokens, tokens['slide']['font']['min']) == []
    got_fill = {int(k) for k, f in facts.items()
                if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
    assert got_fill == set(FILL_DEBT_08), sorted(got_fill)
    fills = {int(k): f['fill'] for k, f in facts.items() if f['layout'] != 'title'}
    assert round(min(fills.values()), 3) == FILL_MIN_08, min(fills.values())
    assert {k for k, v in fills.items() if round(v, 3) == FILL_MIN_08} == set(FILL_MIN_SLIDES_08)
    shrunk = {int(k): f['bodyVar'] for k, f in facts.items() if f['bodyVar'] != '32px'}
    assert shrunk == SHRUNK_OK_08, shrunk
    shrunk_title = {int(k): f['titleVar'] for k, f in facts.items() if f['titleVar'] != '48px'}
    assert shrunk_title == SHRUNK_TITLE_08, shrunk_title
    assert {f['bodyVar'] for f in facts.values()} == {'32px'}
    assert {f['titleVar'] for f in facts.values()} == {'48px'}
    assert min(f['minNonScript'] for f in facts.values()) == 20
    assert {f['bodyClientWidth'] for f in facts.values()} == {1824}
    _env_dir, _manifest, datas = _m26()._env(built_site)
    for n in range(32):
        f = facts[str(n)]
        assert f['dots'] == 32 and f['numText'] == f'{n + 1} / 32', (n, f.get('dots'), f.get('numText'))
        assert f['blockText'] == datas['l08']['deck']['slides'][n]['section'], n
    assert sum(1 for f in facts.values() if f['layout'] == 'hero') == 0
    # пилотные реестры 02/16 не расширены
    assert set(v19.FILL_BASELINE) == {'l02', 'l16'} and set(v19.SHRUNK_OK) == {'l02', 'l16'}
    assert set(v19.FIGURE_TEXT_DEBT) == {'l02', 'l16'}
    # детекторы: рост долга, новое сжатие, переполнение — красные
    mut = copy.deepcopy(facts)
    mut['2']['fill'] = 0.49      # слайд 2 (text) вне FILL_DEBT_08 — рост долга
    grown = {int(k) for k, f in mut.items()
             if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
    assert grown != set(FILL_DEBT_08), 'рост fill-долга вне FILL_DEBT_08 не пойман'
    mut = copy.deepcopy(facts)
    mut['1']['bodyVar'] = '28px'
    assert {int(k): f['bodyVar'] for k, f in mut.items() if f['bodyVar'] != '32px'} != SHRUNK_OK_08, \
        'новое сжатие не поймано'
    mut = copy.deepcopy(facts)
    mut['1']['indicator'] = True
    assert v19._page_contract_problems({'l08': mut}, tokens, tokens['slide']['font']['min']), \
        'переполнение слайда не поймано'


# ---------------------------------------------------------------- VIS-195.08: производство

def _vis195_08_problems(nb, ai):
    problems = []
    cells = nb['cells']
    ids = [_cell_id(c) for c in cells if _cell_id(c)]
    if len(cells) != 164 or len(ids) != 164 or len(set(ids)) != 164:
        problems.append(f'ячеек/id {len(cells)}/{len(ids)}/{len(set(ids))} != 164/164/164')
    base = _base_cells(nb)
    if len(base) != 134:
        problems.append(f'базовых ячеек {len(base)} != 134')
    marked = [c for c in cells if (c.get('metadata') or {}).get('slideshow')]
    if len(marked) != 39:
        problems.append(f'меток {len(marked)} != 39')
    if Counter((c.get('metadata') or {})['slideshow'].get('slide_type') for c in marked) != {'slide': 32, 'fragment': 7}:
        problems.append('метки не 32 slide + 7 fragment')
    for cid, kind in OLD_MARKS.items():
        c = _by_id(cells, cid)
        if c is None or (c.get('metadata') or {}).get('slideshow') != {'slide_type': kind}:
            problems.append(f'{cid}: метка != {kind}')
    ins = {cid for _, cid in ai.PINNED_EDITS_VIS26['new']}
    if not set(NEW_MD) <= ins or not ins <= set(ai.INSERTED_CELL_IDS):
        problems.append('новые id VIS-26 (08) не в INSERTED_CELL_IDS')
    keys = ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17']
    if ai.VIS26_KEYS != keys:
        problems.append(f'VIS26_KEYS {ai.VIS26_KEYS} != {keys}')
    if len(ai.PINNED_EDITS_VIS26['marks']) != 191 or len(ai.PINNED_EDITS_VIS26['new']) != 303 \
            or ai.PINNED_EDITS_VIS26['cells'] != {}:
        problems.append('слой VIS-26 не 0 cells / 191 marks / 303 new')
    if {k for k, _ in ai.PINNED_EDITS_VIS26['marks']} != set(keys) - {'16'}:
        problems.append('marks VIS-26 не у всех лекций слоя (кроме 16 — у него нет старых меток)')
    if {k for k, _ in ai.PINNED_EDITS_VIS26['new']} != set(keys):
        problems.append('new VIS-26 не у всех ключей')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['marks'].items() if k == '08') != 9:
        problems.append('меток 08 в слое != 9')
    if sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['new'].items() if k == '08') != 30:
        problems.append('новых 08 в слое != 30')
    marks_by = Counter(k for k, _ in ai.PINNED_EDITS_VIS26['marks'])
    if dict(marks_by) != {'01': 24, '03': 21, '04': 13, '05': 19, '06': 18, '07': 14, '08': 9, '09': 9,
                          '10': 11, '11': 5, '12': 8, '13': 10, '14': 11, '15': 8, '17': 11}:
        problems.append(f'слой VIS-26: marks по занятиям {dict(marks_by)} != 24+21+13+19+18+14+9+9+11+8+10+11+8')
    new_by = Counter(k for k, _ in ai.PINNED_EDITS_VIS26['new'])
    if dict(new_by) != {'01': 28, '16': 2, '03': 25, '04': 22, '05': 21, '06': 25, '07': 19, '08': 30, '09': 9,
                        '10': 14, '11': 15, '12': 9, '13': 17, '14': 18, '15': 17, '17': 32}:
        problems.append(f'слой VIS-26: new по занятиям {dict(new_by)} != 28/2/25/22/21/25/19/30/9/14/9/17/18/17')
    types_by = Counter(r['cell_type'] for r in ai.PINNED_EDITS_VIS26['new'].values())
    if dict(types_by) != {'markdown': 300, 'code': 3}:
        problems.append(f'слой VIS-26: new по типам {dict(types_by)} != 253 markdown + 3 code')
    if ai._pinned_vis26_layer_errors(ai.resolve_base()) != []:
        problems.append(f'слой VIS-26 красный: {ai._pinned_vis26_layer_errors(ai.resolve_base())[:3]}')
    if ai._pinned_vis26_new_cell_errors('t', '08', nb, ai._pinned_vis26_new_cells('08')) != []:
        problems.append('новые ячейки 08 не проходят _pinned_vis26_new_cell_errors')
    for cid in NEW_MD:
        rec = ai.PINNED_EDITS_VIS26['new'].get(('08', cid))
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
        rec = ai.PINNED_EDITS_VIS26['marks'].get(('08', ai_rid))
        if rec is None or rec.get('slideshow') != {'slide_type': kind}:
            problems.append(f'{rid}: метка слоя VIS-26 не {kind}')
    return problems


def test_vis195_08_production(built_site):
    """VIS-195.08: 164 ячейки, 164 id, 39 меток (32 slide + 7 fragment; 9 существующих + 30 новых md); слой VIS-26:
    keys ['01','16','03','04','05','06','07','08','09','10','12','13','14','15'], cells {}, marks 175, new 256,
    `_pinned_vis26_layer_errors` == [], `core_files_errors(08)` == []; манифест l08: 17 figures / 2 interact,
    `_verify_lesson` == [], notebook_sha256 == sha(nb) (новый), cache_key сходится (новый), tool/requirements/docker
    прежние; static-файлы + кадры/ref interact + numbers.md + report + baseline + preview байт-в-байт PKG_BASE; ADR
    0047 рев. 32, 0034 рев. 25, 0048 + VIS-26 пакет 08; отчёт 212/206/6/35/400/25/1262, aspect 140/375; allowlist 509;
    tests/README обновлён. Детекторы: подмена sha тезиса/манифеста/ревизии — красные."""
    import _facts
    import allowlist_registry as reg
    ai = _mod('ai_vis26_08', TESTS / 'test_AI_core_untouched.py')
    figbuild = _mod('fig_build_vis26_08', FIG / 'build.py')
    viz = _mod('viz_vis26_08', TESTS / 'test_VIZ_figures.py')
    nb = _nb()
    base = _base_nb()
    got = _vis195_08_problems(nb, ai)
    assert got == [], got[:12]
    cur_old = _base_cells(nb)
    assert len(cur_old) == 134 and len(base['cells']) == 134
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
    man = json.loads((FIG / 'l08' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l08/manifest.json').decode('utf-8'))
    assert _manifest_08_problems(man, base_man) == [], _manifest_08_problems(man, base_man)[:5]
    assert man['tool_sha256'] == TOOL_SHA and man['tool_sha256'] == _facts.tool_sha()
    nb_sha = hashlib.sha256(NB08.read_bytes()).hexdigest()
    assert nb_sha == NEW_SHA08 and nb_sha != OLD_SHA08 and man['notebook_sha256'] == nb_sha
    assert man['requirements_sha256'] == base_man['requirements_sha256']
    assert man['docker_image_id'] == base_man['docker_image_id']
    key = figbuild._cache_key(man['notebook_sha256'], man['requirements_sha256'], man['tool_sha256'],
                              man['docker_image_id'])
    assert man['cache_key'] == key and man['cache_key'] == NEW_CACHE08 and man['cache_key'] != OLD_CACHE08 \
        == base_man['cache_key']
    assert figbuild._manifest_ok(FIG / 'l08' / 'manifest.json', key)
    assert figbuild._verify_lesson('l08', figbuild._find_lesson('l08'), FIG / 'l08') == []
    diff = sorted(k for k in set(man) | set(base_man) if man.get(k) != base_man.get(k))
    assert {'cache_key', 'notebook_sha256'} <= set(diff) <= {'cache_key', 'notebook_sha256', 'interact'}, diff
    for name in sorted(set(_man_files_08(man))):
        rel = f'figures/l08/{name}'
        cur_b = (ROOT / rel).read_bytes()
        assert cur_b == _git_bytes(PKG_BASE, rel), f'{rel}: не байт-в-байт PKG_BASE'
    assert (ROOT / 'figures/l08/numbers.md').read_bytes() == \
        _git_bytes(PKG_BASE, 'figures/l08/numbers.md'), 'figures/l08/numbers.md: не байт-в-байт PKG_BASE'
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
    for tok in ('VIS-26, пакет 08', '32 слайда', '164 ячеек', '39 меток', '30 новых md', '499', '119/355/6/19',
                'героев 19', 'VIS-26 marks 191 / new 303'):
        assert tok in d8, f'ADR 0047 D8: нет «{tok}»'
    d31 = adr34.split('### D3.1', 1)[1].split('### D4', 1)[0]
    for tok in ('VIS-26, пакет 08', '32 слайда', '164 ячеек', '39 меток', '30 новых md', '499', '119/355/6/19',
                '9 секций'):
        assert tok in d31, f'ADR 0034 D3.1: нет «{tok}»'
    for tok in ('VIS-26, пакет 08', 'VIS-193.08', 'VIS-196.08', 'FILL_DEBT_08', '32 слайда', '164 ячеек',
                'SHRUNK_OK_08', '119/355/6/19', 'slides-only'):
        assert tok in adr48, f'ADR 0048: нет «{tok}»'
    env01 = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    assert reg.registry_problems(env01) == [] and reg.block_problems(env01, 'VIS-26') == []
    assert len(reg.flatten(reg.BLOCKS)) == 509
    readme = (TESTS / 'README.md').read_text(encoding='utf-8')
    assert 'test_VIS26_08.py' in readme and 'VIS-26, пакет 08' in readme
    # --- детекторы
    mut = copy.deepcopy(nb)
    c = _by_id(mut['cells'], 'vis26-08-bonferroni')
    c['source'] = [x.replace('0.05', '0.06') for x in c['source']]
    assert _vis195_08_problems(mut, ai), 'подмена sha нового тезиса (08) не поймана'
    ai2 = _mod('ai_vis26_08_b', TESTS / 'test_AI_core_untouched.py')
    ai2.PINNED_EDITS_VIS26['new'][('08', 'vis26-08-refresh')]['sha256'] = '0' * 64
    assert ai2._pinned_vis26_layer_errors(ai2.resolve_base()), 'подмена sha записи VIS-26 (08) не поймана'
    ai3 = _mod('ai_vis26_08_c', TESTS / 'test_AI_core_untouched.py')
    ai3.INSERTED_CELL_IDS = frozenset(x for x in ai3.INSERTED_CELL_IDS if x != 'vis26-08-refresh')
    assert ai3._pinned_vis26_layer_errors(ai3.resolve_base()), 'удаление id 08 из INSERTED_CELL_IDS не поймано'
    bad = copy.deepcopy(man)
    bad['notebook_sha256'] = '0' * 64
    assert bad['cache_key'] != figbuild._cache_key(bad['notebook_sha256'], bad['requirements_sha256'],
                                                   bad['tool_sha256'], bad['docker_image_id']), \
        'подмена notebook_sha256 манифеста l08 не поймана'
    tmp = ROOT / 'site_out' / 'vis26-08-shots' / 'tmp'
    tmp.mkdir(parents=True, exist_ok=True)
    p = tmp / 'manifest-bad.json'
    p.write_text(json.dumps(bad), encoding='utf-8')
    assert not figbuild._manifest_ok(p, bad.get('cache_key') or ''), 'подмена notebook_sha256 манифеста не поймана'
    bad = copy.deepcopy(man)
    bad['cache_key'] = '0' * 64
    assert not figbuild._manifest_ok(FIG / 'l08' / 'manifest.json', bad['cache_key']), 'STALE cache_key не пойман'
    assert _facts.adr_revision_of(adr47.replace('ревизия 34', 'ревизия 31', 1)) == 31
    assert _facts.adr_revision_of(adr34.replace('ревизия 27', 'ревизия 24', 1)) == 24


# ---------------------------------------------------------------- VIS-196.08: границы

REBASE_NODES_08 = [
    'tests/test_AI_core_untouched.py', 'tests/test_VIS26.py', 'tests/test_VIS26_08.py', 'tests/test_VIS26_11.py', 'tests/test_VIS136.py', 'tests/test_VIS26_15.py',
    'tests/test_VIS26_01.py', 'tests/test_VIS26_16.py', 'tests/test_VIS26_03.py', 'tests/test_VIS26_04.py',
    'tests/test_VIS26_05.py', 'tests/test_VIS26_06.py', 'tests/test_VIS26_07.py', 'tests/test_VIS26_09.py',
    'tests/test_VIS26_10.py', 'tests/test_VIS26_12.py', 'tests/test_VIS26_13.py', 'tests/test_VIS26_14.py',
    'tests/test_VIS30.py', 'tests/test_VIS09b.py', 'tests/test_VIS09c.py', 'tests/test_VIS09d.py',
    'tests/test_VIS09e.py', 'tests/test_VIS09f.py', 'tests/test_VIS11.py', 'tests/test_VIS13.py',
    'tests/test_VIS16.py', 'tests/test_VIS17.py', 'tests/test_VIS18.py', 'tests/test_VIS19.py',
    'tests/test_VIS20.py', 'tests/test_VIS22.py', 'tests/test_VIS25.py', 'tests/test_VIS27.py',
    'tests/test_VIS28.py', 'tests/test_VIS08a.py', 'tests/README.md', 'tests/test_VIS21.py',
    'tests/test_VIS23.py', 'tests/test_VIS24.py', 'tests/test_VIS29.py', 'tests/test_VIS07.py',
    'tests/test_ENV06.py', 'tests/test_ENV40.py', 'tests/test_ENV67.py', 'tests/test_ENV31.py',
    'tests/test_ENV33.py', 'tests/test_ENV57c.py', 'tests/_facts.py',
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
    r'^1\. Дизайн и анализ экспериментов/08\.[^/]+/lecture\.ipynb$',
    r'^figures/l08/manifest\.json$',
    r'^specs/VIS-26-08\.md$',
    r'^tests/test_VIS26_08\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-08\.md$',
    r'^reports/cycles/VIS-26-08-round-\d+\.json$',
    r'^tests/README\.md$',
    r'^docs/decisions/(0034-lecture-environment|0047-visual-language|0048-slide-rules|0049-slides-only-layer)\.md$',
    r'^tests/(test_VIS26(_01|_16|_03|_04|_05|_06|_07|_08|_09|_10|_12|_13|_14|_15)?|test_AI_core_untouched|test_VIS30|'
    r'test_VIS17|test_VIS16|test_VIS09b|test_VIS09c|test_VIS09d|test_VIS09e|test_VIS09f|test_VIS11|test_VIS13|test_VIS18|'
    r'test_VIS19|test_VIS20|test_VIS22|test_VIS25|test_VIS27|test_VIS28|test_VIS08a|test_VIS21|test_VIS23|'
    r'test_VIS24|test_VIS29|test_VIS07|test_ENV06|test_ENV40|test_ENV67|test_ENV31|test_ENV33|test_ENV57c|_facts)\.py$',
    # VIS-26, пакет 11: лекция 11 (marked-колода) и каскад ре-бейзлайнов
    r'^specs/VIS-26-11\.md$', r'^tests/test_VIS26_11\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-11\.md$', r'^reports/cycles/VIS-26-11-round-\d+\.json$',
    r'^1\. Дизайн и анализ экспериментов/11\.[^/]+/lecture\.ipynb$', r'^figures/l11/manifest\.json$',
    r'^tests/(test_AI_core_untouched|test_VIS07|test_VIS08a|test_VIS09b|test_VIS09c|test_VIS09d|test_VIS09e|test_VIS09f|test_VIS11|test_VIS13|test_VIS16|test_VIS17|test_VIS18|test_VIS19|test_VIS20|test_VIS21|test_VIS22|test_VIS23|test_VIS24|test_VIS25|test_VIS27|test_VIS28|test_VIS29|test_VIS30|test_VIS26_01|test_VIS26_03|test_VIS26_04|test_VIS26_05|test_VIS26_06|test_VIS26_07|test_VIS26_08|test_VIS26_09|test_VIS26_10|test_VIS26_11|test_VIS26_12|test_VIS26_13|test_VIS26_14|test_VIS26_15|test_VIS136|test_ENV06|test_ENV31|test_ENV33|test_ENV40|test_ENV57c|test_ENV67|_facts)\.py$',
    r'^tests/README\.md$',
    r'^docs/decisions/(0034-lecture-environment|0047-visual-language|0048-slide-rules|0049-slides-only-layer)\.md$',
    r'^(IMPROVEMENT-BACKLOG\.md|docs/PROGRESS\.md)$',
    # VIS-26, пакет 17: лекция 17 (marked-колода) и каскад ре-бейзлайнов
    r'^1\. Дизайн и анализ экспериментов/17\.[^/]+/lecture\.ipynb$', r'^figures/l17/manifest\.json$',
    r'^specs/VIS-26-17\.md$', r'^tests/test_VIS26_17\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26-17\.md$', r'^reports/cycles/VIS-26-17-round-\d+\.json$',
]


def _git(*args):
    r = subprocess.run(['git', *args], cwd=ROOT, capture_output=True)
    return r.stdout


def test_vis196_08_boundaries(built_site):
    """VIS-196.08: дифф от PKG_BASE ('e4bb582a') ⊆ разрешённых путей; ноутбуки других занятий и практики равны
    PKG_BASE; существующие 134 ячейки 08 (cell_type/source/outputs/execution_count/id) байт-в-байт, metadata
    байт-в-байт кроме slideshow у 9 (все slide), прочих меток нет; 30 новых md — ровно {cell_type, metadata{id,
    slideshow}, source} без top-level id; l08-sources последняя; TOC 45 пунктов (30 блоков), чтение 45;
    figures/l08 изменён только manifest.json; замороженные области не тронуты; assert'ы ре-бейзлайн-узлов не
    уменьшены; слой и мастер не ослаблены; служебные/H3-шапки/code/фигурные без лишних меток."""
    FOREIGN = ('docs/design/course-presentation.docx', 'docs/design/course-presentation.md', 'docs/design/course-presentation.pdf')
    VOICE_FOREIGN = ('docs/design/README.md', 'docs/design/voice-defense-service.md')

    def _voice_foreign(p):
        return p.startswith('docs/design/voice-defense/') or p.startswith('research/voice-agent/') or p in VOICE_FOREIGN

    changed = [x for x in _git('diff', '--name-only', PKG_BASE).decode('utf-8').splitlines()
               if x and x not in FOREIGN and not _voice_foreign(x)]
    outside = sorted(x for x in changed if not any(re.match(rx, x) for rx in ALLOWED_DIFF_RX))
    assert outside == [], f'дифф пакета 08 вне разрешённых путей §8: {outside}'
    nb08_rel = NB08.relative_to(ROOT).as_posix()
    nb11_rel = next(COURSE.glob('11*/lecture.ipynb')).relative_to(ROOT).as_posix()  # VIS-26, пакет 11
    changed_lec = [x for x in _git('diff', '--name-only', PKG_BASE, '--', '1. Дизайн и анализ экспериментов')
                   .decode('utf-8').splitlines() if x]
    assert changed_lec == sorted([nb08_rel, nb11_rel, next(COURSE.glob('17*/lecture.ipynb')).relative_to(ROOT).as_posix(), next(COURSE.glob('01*/lecture.ipynb')).relative_to(ROOT).as_posix(), next(COURSE.glob('02*/lecture.ipynb')).relative_to(ROOT).as_posix(), next(COURSE.glob('04*/lecture.ipynb')).relative_to(ROOT).as_posix()]), f'тронуты другие занятия: {changed_lec}'
    assert [x for x in changed_lec if 'practice.ipynb' in x] == []
    assert [x for x in _git('diff', '--name-only', PKG_BASE, '--', 'research').decode('utf-8').splitlines()
            if x and not x.startswith('research/voice-agent/')] == []
    assert [x for x in _git('diff', '--name-only', PKG_BASE, '--', 'docs/design').decode('utf-8').splitlines()
            if x and not x.startswith('docs/design/course-presentation.') and not _voice_foreign(x)] == []
    assert _git('diff', '--name-only', PKG_BASE, '--', 'tests/test_B13h.py').decode('utf-8').strip() == ''
    nb = _nb()
    base = _base_nb()
    cur = _base_cells(nb)
    assert len(cur) == 134 and len(base['cells']) == 134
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
    assert len(new_cells) == 30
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
    assert ids[-1] == 'l08-sources' and ids[-2] == '24eLvp_KIFE5'
    # TOC 45 пунктов (30 блоков), чтение 45, групп ENV-06 08 — 0
    build = _mod('env_build_vis26_08_196', ROOT / 'env' / 'build.py')
    data = build.build_lesson_data(copy.deepcopy(nb), type('L', (), {'id': 'x', 'slug': 'x'})())
    assert len(data['slides']) == BASE_READING
    m26 = _m26()
    assert len(m26._blocks(data)) == BASE_BLOCKS and len(m26._required(data, 'l08')) == 28
    assert [s['title'] for s in data['deck']['slides']] == TITLES
    assert len(data['deck']['slides']) == 32
    assert len(data['cells']) == 164
    assert data.get('groups') == [], data.get('groups')
    # figures/l08: только manifest.json
    actual_changed = {x for x in _git('diff', '--name-only', PKG_BASE, '--', 'figures/l08')
                      .decode('utf-8').splitlines() if x}
    assert actual_changed == {'figures/l08/manifest.json'}, sorted(actual_changed)
    cur_man = json.loads((FIG / 'l08' / 'manifest.json').read_text(encoding='utf-8'))
    base_man = json.loads(_git_bytes(PKG_BASE, 'figures/l08/manifest.json').decode('utf-8'))
    assert _manifest_08_problems(cur_man, base_man) == []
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
    assert set(tests_changed) <= set(REBASE_NODES_08), sorted(set(tests_changed) - set(REBASE_NODES_08))
    for rel in REBASE_NODES_08:
        cur_txt = (ROOT / rel).read_text(encoding='utf-8', errors='replace') if (ROOT / rel).is_file() else ''
        base_txt = _git('show', f'{PKG_BASE}:{rel}').decode('utf-8', 'replace')
        if base_txt:
            assert len(re.findall(r'\bassert\b', cur_txt)) >= len(re.findall(r'\bassert\b', base_txt)), rel
    # слой и мастер не ослаблены
    ai = _mod('ai_vis26_08_196', TESTS / 'test_AI_core_untouched.py')
    assert ai._pinned_vis26_layer_errors(ai.resolve_base()) == []
    assert ai._pinned_vis07_layer_errors(ai.resolve_base()) == []
    assert ai._pinned_vis20_layer_errors(ai.resolve_base()) == []
    assert ai.VIS26_KEYS == ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17'] \
        and len(ai.PINNED_EDITS_VIS26['new']) == 303 and len(ai.PINNED_EDITS_VIS26['marks']) == 191
    assert m26.VIS26_DONE.get('08') == 'VIS-26' and '08' not in m26.VIS26_DEBT
    assert sum(len(v) for v in m26.VIS26_DEBT.values()) == 0
    assert len(m26.VIS26_DONE) == 17
    mut = copy.deepcopy(data)
    mut['deck']['slides'][31]['title'] = 'чужой титул'
    mut['deck']['slides'][31]['section'] = 'чужой блок'
    assert m26._covered_map(mut, 'l08')['Исследование ATMOSPHERE'] is None, \
        'мастер не ловит пропажу покрытия 08'
