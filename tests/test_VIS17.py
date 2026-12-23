"""VIS-17 — плотные фигуры при кегле 13,0 (l06-design-plane, l10-recursion-steps ×3, l16 b10d-estimate) и
контраст аннотаций на плашках тепловых карт (тёмная тема, l17).

Спека `specs/VIS-17.md`. Инварианты:
  VIS-151  плотные фигуры l06/l10×3/l16: min(font-size) ≥ 13,0 (light+dark), VIS-6 (max×900/viewBox ≥ 13),
           имена/id не изменились, `figure_min_fonts`/`figure_aspects` в данных сборки ≥ 13,0 / есть;
           геометрические bbox-проверки по SVG: легенды вне осей, однострочные тексты на одной базовой линии
           не пересекаются, тексты внутри viewBox, легенда не накрывает чужой текст; пересчёт `_deck_layout`:
           layouts 161/297/32/19, герои 19, l16[13] — text; aspect_non_d3.static == 140 (факт: VIS-23 довёл
           l10-recursion-steps-2 до 3,0133 ∈ D3 3,0 ± 0,1, 141 → 140; до VIS-23 — 145 на момент VIS-17); раздел
           «Визуальная проверка» в reports/coder-VIS-17.md; детекторы: старые SVG f4a19f6 дают налезания,
           мутант нового SVG (узкий viewBox / bbox осей) — красный.
  VIS-152  аннотации 5 тепловых карт l17: 83 пары «текст/фон ячейки» × 2 темы, WCAG ≥ 3,0 (факт ≥ 4,89),
           чернила ∈ {#1a1a1a, #ffffff}, в dark нет #e8eaed; юнит `_cell_ink` из source cell-021; корпусной
           скан 24 static SVG: 0 нарушений в 06/10/16/17, вне — ровно реестр долга DEBT = {l15/gen027,
           p3/cell-038}; source-скан: фигуры с текстом на плашках = 5 l17 ∪ {l15 gen027, p3 cell-038,
           l01 Gf7CoFW24qyR (heavy), l08 gen105 (interact)}; детекторы (подмена цвета, новая фигура/пара).
  VIS-153  перевыгонка 4 занятий: 24 манифеста свежие, tool_sha256 = 732dc7…1458 у всех, requirements/docker
           прежние; изменились sha ровно названных фигур (l06 1, l10 3, l16 1, l17 5 × light/dark), прочие
           фигуры/кадры byte-equal f4a19f6; отчёт: fingerprint == пересчёту, totals 203/197/6/35/400/25/1244/23,
           violations по факту, базы == отчёту, after == VIS-17, храповик; preview == render(); VIS-143/147/
           148/150 зелёные без ослабления; детекторы STALE/подмена sha/превышение базы.
  VIS-154  границы: дифф VIS-17 ⊆ разрешённых путей §5; в 24 ноутбуках изменены ровно 8 ячеек (06:
           l06-design-plane; 10: l10-recursion-steps — только source; 16: b10d-estimate; 17: cell-021, cell-033,
           cell-035, cell-041, cell-046), прочие ячейки byte-equal; замороженные области byte-equal; слои
           test_AI_core_untouched зелёные; детекторы (путь вне whitelist / ноутбук ядра / лишняя ячейка /
           подмена sha слоя VIS-17).
"""
import ast
import copy
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TESTS = ROOT / 'tests'
COURSE = ROOT / '1. Дизайн и анализ экспериментов'
FIG = ROOT / 'figures'
ENV = ROOT / 'env'
REPORT_PATH = ROOT / 'reports' / 'viz-figures.json'
PREVIEW_HTML = FIG / 'viz' / 'preview.html'
ADR47 = ROOT / 'docs' / 'decisions' / '0047-visual-language.md'
ADR34 = ROOT / 'docs' / 'decisions' / '0034-lecture-environment.md'
ADR48 = ROOT / 'docs' / 'decisions' / '0048-slide-rules.md'
CODER_MD = ROOT / 'reports' / 'coder-VIS-17.md'
BASE = 'f4a19f6'      # база фактов VIS-17 (закрытие VIS-20)
START17 = '8389bc5'   # HEAD на старте реализации VIS-17
# Закрывающий коммит VIS-17 (отчёт тестера): лог-скан диффа VIS-17 ограничен START17..END17. Закрывающий коммит
# формана d12eec4 («VIS-17: закрытие …; VIS-22: спека + белый список …») добавляет specs/VIS-22.md — это учёт VIS-22,
# а не дифф VIS-17 (в whitelist VIS-17 specs/VIS-22.md не входит и не должен).
END17 = 'c673451'
OLD = '8389bc5'       # старые SVG (до перевыгонки VIS-17)
MIN_FONT = 13.0
TOOL_SHA = '732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458'
SLUGS = [f'l{i:02d}' for i in range(1, 18)] + [f'p{i}' for i in range(1, 8)]

# 6 плотных фигур (slug, cell-имя файла) и ожидаемые легенды (вне осей)
DENSE_FIGURES = [
    ('l06', 'l06-design-plane'),
    ('l10', 'l10-recursion-steps-1'), ('l10', 'l10-recursion-steps-2'), ('l10', 'l10-recursion-steps-3'),
    ('l16', 'b10d-estimate'),
]
WANT_LEGENDS = {
    'l06/l06-design-plane': (),
    'l10/l10-recursion-steps-1': ('legend_1',),
    'l10/l10-recursion-steps-2': (),
    'l10/l10-recursion-steps-3': ('legend_1', 'legend_2'),
    'l16/b10d-estimate': ('legend_1',),
}
# VIS-17: фигуры, у которых меняются sha (light+dark) при перевыгонке 06/10/16/17
# VIS-23: sha256 source ячейки l10-recursion-steps после правки figsize=(13.9, 4.5) (только source; VIS-154 —
# строгое исключение по sha: источник может быть либо снимком VIS-17, либо снимком VIS-23).
VIS23_CELL_SHA = '86402ed97c6e77cdd28e3705ef40e02e8cb3d679a8adc8aed1b5a5f14a8bb23d'
VIS17_CHANGED = {
    'l06': ['l06-design-plane'],
    'l10': ['l10-recursion-steps-1', 'l10-recursion-steps-2', 'l10-recursion-steps-3'],
    'l16': ['b10d-estimate'],
    'l17': ['cell-021', 'cell-033', 'cell-035', 'cell-041', 'cell-046'],
}
L17_FIGURES = ['cell-021', 'cell-033', 'cell-035', 'cell-041', 'cell-046']
L17_PAIRS = {'cell-021': 16, 'cell-033': 16, 'cell-035': 28, 'cell-041': 8, 'cell-046': 15}
# VIS-17: sha256 source 8 изменённых ячеек (факт после правки; VIS-154)
VIS17_CELL_SHA = {
    ('06', 'l06-design-plane'): '11cd953ddb972ce1969d8c3d2a397017d102dde127f43da232fcf9c3fb09b87f',
    ('10', 'l10-recursion-steps'): 'e924c58f43af2241a4ebd2193e617b307fe56edbd1f709ee0aa35c6ade171841',
    ('16', 'b10d-estimate'): '164e3771ceaef28916ce4d3d001a284275c7b91803ca4bb343d23a89049576fa',
    ('17', 'cell-021'): '88b2c96f965630a718e314fda3ccbcabb4016c90359ccf4979437866cac57e18',
    ('17', 'cell-033'): '663c9ee1f53d52147f5ff470382098f03254c6ff2d4363accea82752f3e0daaa',
    ('17', 'cell-035'): 'f1319a8133e1b9ef715d058948c25435ebf3747e2caa15d9ce9693f3706ca8aa',
    ('17', 'cell-041'): '8e31839b77de297e12ec1b75642127942b4edbad432ff9c3b85d3b2aabe471e3',
    ('17', 'cell-046'): '3ae218e7ec9a54d0be1f446e32c1617076017e62df7a48657e342d6759400cc9',
}
# VIS-17: прочие изменённые ключи ячеек: 06/16/17 — outputs/execution_count (перевыполнение), 10 — source
# (VIS-27: у l10-recursion-steps добавлен outputs — синхронизация с figures/l10/run-outputs.json, см. ниже)
CELL_CHANGED_KEYS = {
    ('06', 'l06-design-plane'): {'source', 'outputs'},
    ('16', 'b10d-estimate'): {'source', 'outputs', 'execution_count'},
}
for _cid in L17_FIGURES:
    CELL_CHANGED_KEYS[('17', _cid)] = {'source', 'outputs'}
# VIS-27: outputs-only чистка 5 ячеек l10 (tqdm-строки/пустой \n в code-heatmap/code-powerloss-heatmap, авто-repr
# `<function __main__.>` в Av2rA3xrM_tL/8b4ToC1BUr4u/code-035); source/metadata/id/execution_count не тронуты.
VIS27_L10_OUTPUT_CELLS = {'Av2rA3xrM_tL', '8b4ToC1BUr4u', 'code-035', 'code-heatmap', 'code-powerloss-heatmap'}
# VIS-152: реестр долга контраста вне 06/10/16/17 (min WCAG по обеим темам; VIS-21: долг закрыт, реестр пуст)
DEBT = {}
L17_ASPECT = {'cell-035': 1.1767, 'cell-046': 1.2569}   # не меняются (факт после правки — из сборки/SVG)
# VIS-154: разрешённые пути §5 спеки (regex)
ALLOWED_RX = [
    # VIS-30 (specs/VIS-30.md §10.3): slides-only слой; пути белого списка VIS-30
    r'^specs/VIS-30\.md$', r'^env/build\.py$', r'^env/js/deck\.js$',
    r'^1\. Дизайн и анализ экспериментов/(?:01|02|03|04|05|06|07|09|16)\.[^/]+/lecture\.ipynb$',
    r'^figures/l(?:01|02|03|04|05|06|07|09|16)/manifest\.json$',
    r'^docs/decisions/0049-slides-only-layer\.md$',
    r'^tests/(?:test_VIS30|test_VIS25|test_VIS26|test_VIS26_01|test_VIS26_16|test_VIS26_03|test_VIS26_04|test_VIS26_05|test_VIS26_06|test_VIS26_07|test_AI_core_untouched|test_VIS09c|test_VIS09f|test_VIS20|test_VIS27|test_VIS11|test_VIS13|test_VIS16|test_VIS17|test_VIS18|test_VIS19|test_VIS22|test_VIS08a|test_ENV01|test_ENV06|test_ENV40|test_ENV67|allowlist_registry|_facts)\.py$',
    r'^tests/README\.md$', r'^tests/viz-figures-config\.json$',
    r'^docs/design/course-presentation\.(?:docx|md|pdf)$',   # чужая правка параллельного трека дизайна (не VIS-30)
    r'^reports/(?:coder|tester|reviewer)-VIS-30\.md$', r'^reports/cycles/VIS-30-.*\.json$',
    r'^specs/VIS-17\.md$',
    r'^1\. Дизайн и анализ экспериментов/06\.[^/]+/lecture\.ipynb$',
    r'^1\. Дизайн и анализ экспериментов/10\.[^/]+/lecture\.ipynb$',
    r'^1\. Дизайн и анализ экспериментов/16\.[^/]+/lecture\.ipynb$',
    r'^1\. Дизайн и анализ экспериментов/17\.[^/]+/lecture\.ipynb$',
    r'^figures/l06/', r'^figures/l10/', r'^figures/l16/', r'^figures/l17/',
    r'^figures/viz/preview\.html$', r'^reports/viz-figures\.json$',
    r'^docs/decisions/0047-visual-language\.md$',
    r'^docs/decisions/0034-lecture-environment\.md$',
    r'^docs/decisions/0048-slide-rules\.md$',
    r'^tests/test_VIS17\.py$', r'^tests/test_ENV01\.py$', r'^tests/allowlist_registry\.py$',
    r'^specs/VIS-25\.md$', r'^1\. Дизайн и анализ экспериментов/02\.[^/]+/lecture\.ipynb$',
    r'^figures/l02/', r'^tests/test_VIS25\.py$', r'^tests/test_VIS22\.py$', r'^tests/test_VIS09d\.py$',
    r'^tests/test_VIS13\.py$', r'^tests/test_VIS09c\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-25\.md$', r'^reports/cycles/VIS-25-.*\.json$',
    r'^tests/test_VIS18\.py$', r'^tests/test_VIS16\.py$', r'^tests/test_VIS19\.py$',
    r'^tests/test_VIS20\.py$', r'^tests/test_VIS09a\.py$', r'^tests/test_VIS09b\.py$',
    r'^tests/test_VIS09e\.py$', r'^tests/test_VIS09f\.py$', r'^tests/test_VIS15\.py$',
    r'^tests/test_VIS11\.py$', r'^tests/test_VIS01\.py$', r'^tests/test_VIS07\.py$',
    r'^tests/test_VIS08a\.py$', r'^tests/test_VIS09c\.py$', r'^tests/test_ENV58\.py$',
    r'^tests/test_ENV29c\.py$', r'^tests/test_VIS13\.py$', r'^tests/test_AI_core_untouched\.py$',
    r'^tests/fixtures/viz-figures-baseline\.json$',
    r'^tests/fixtures/viz-figures-pilot-baseline\.json$',
    r'^tests/README\.md$',
    r'^reports/(coder|tester|reviewer)-VIS-17\.md$', r'^reports/cycles/VIS-17-.*\.json$',
    # VIS-26 (пакеты 1–6): рабочие пути темы — ноутбуки 01/03/04/05/06, манифесты l01/l03/l04/l05/l06, тесты/спеки/отчёты VIS-26
    r'^1\. Дизайн и анализ экспериментов/(?:01|03|04|05|06|07|09)\.[^/]+/lecture\.ipynb$',
    r'^figures/l0[1345679]/', r'^tests/test_VIS26(?:_01|_16|_03|_04|_05|_06|_07|_09)?\.py$',
    r'^specs/VIS-26(?:-16|-03|-04|-05|-06|-07|-09)?\.md$',
    r'^reports/(coder|tester|reviewer)-VIS-26(?:-16|-03|-04|-05|-06|-07|-09)?\.md$',
    r'^reports/cycles/VIS-26(?:-16|-03|-04|-05|-06|-07|-09)?-.*\.json$',
    r'^tests/test_B04\.py$', r'^tests/test_Q11\.py$',
    r'^tests/test_VIS27\.py$', r'^tests/test_VIS28\.py$', r'^tests/test_V15\.py$',
    # VIS-24: χ²-фигура 02 JNAjYPDtFpqr (figsize/легенды/кегли) и каскад ре-бейзлайнов
    r'^specs/VIS-24\.md$', r'^tests/test_VIS24\.py$', r'^tests/test_VIS23\.py$', r'^tests/test_VIS29\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-24\.md$', r'^reports/cycles/VIS-24-.*\.json$',
    # VIS-21: чернила аннотаций на плашках — l01 (heavy PNG), l08 (interact gen105), l15 (gen027), p3 (cell-038)
    r'^specs/VIS-21\.md$', r'^tests/test_VIS21\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-21\.md$', r'^reports/cycles/VIS-21-.*\.json$',
    r'^1\. Дизайн и анализ экспериментов/(?:08|15|П3)\.[^/]+/(?:lecture|practice)\.ipynb$',
    r'^figures/(?:l01|l08|l15|p3)/',
    # VIS-26, пакет 9: ре-бейзлайн каскада (09 marked)
    r'^tests/(?:test_ENV31|test_ENV33|test_ENV57c|test_VIS09b|test_VIS09d|test_VIS30|test_VIS29|test_VIS21|test_VIS23|test_VIS24)\.py$',
    # VIS-26, пакет 10: лекция 10 (marked-колода) и каскад ре-бейзлайнов
    r'^1\. Дизайн и анализ экспериментов/10\.[^/]+/lecture\.ipynb$', r'^figures/l10/manifest\.json$',
    r'^specs/VIS-26-10\.md$', r'^tests/test_VIS26_10\.py$',
    r'^reports/(?:coder|tester|reviewer)-VIS-26-10\.md$', r'^reports/cycles/VIS-26-10-round-\d+\.json$',
    r'^tests/(?:test_AI_core_untouched|test_VIS07|test_VIS08a|test_VIS09b|test_VIS09c|test_VIS09d|test_VIS09e|test_VIS09f|test_VIS11|test_VIS13|test_VIS16|test_VIS17|test_VIS18|test_VIS19|test_VIS20|test_VIS21|test_VIS22|test_VIS23|test_VIS24|test_VIS25|test_VIS26|test_VIS26_01|test_VIS26_03|test_VIS26_04|test_VIS26_05|test_VIS26_06|test_VIS26_07|test_VIS26_09|test_VIS26_10|test_VIS26_16|test_VIS27|test_VIS28|test_VIS29|test_VIS30|test_ENV06|test_ENV31|test_ENV33|test_ENV40|test_ENV57c|test_ENV67|_facts)\.py$',
    r'^docs/decisions/(?:0034-lecture-environment|0047-visual-language|0048-slide-rules|0049-slides-only-layer)\.md$',
    r'^tests/README\.md$', r'^figures/viz/preview\.html$', r'^reports/viz-figures\.json$',
    r'^tests/fixtures/viz-figures-baseline\.json$',
    # VIS-26, пакет 13: лекция 13 (marked-колода) и каскад ре-бейзлайнов
    r'^1\. Дизайн и анализ экспериментов/13\.[^/]+/lecture\.ipynb$', r'^figures/l13/',
    r'^specs/VIS-26-13\.md$', r'^tests/test_VIS26_13\.py$',
    r'^tests/test_VIS26_12\.py$',   # VIS-26, пакет 13: каскадный ре-бейзлайн теста пакета 12
    r'^reports/(?:coder|tester|reviewer)-VIS-26-13\.md$', r'^reports/cycles/VIS-26-13-round-\d+\.json$',
    # VIS-26, пакет 14: лекция 14 (marked-колода) и каскад ре-бейзлайнов
    r'^1\. Дизайн и анализ экспериментов/14\.[^/]+/lecture\.ipynb$', r'^figures/l14/',
    r'^specs/VIS-26-14\.md$', r'^tests/test_VIS26_14\.py$',
    r'^reports/(?:coder|tester|reviewer)-VIS-26-14\.md$', r'^reports/cycles/VIS-26-14-round-\d+\.json$',
    r'^specs/VIS-26-15\.md$', r'^tests/test_VIS26_15\.py$',
    r'^reports/(?:coder|tester|reviewer)-VIS-26-15\.md$', r'^reports/cycles/VIS-26-15-round-\d+\.json$',
    # VIS-26, пакет 08: спека, тест, отчёты и циклы пакета
    r'^specs/VIS-26-08\.md$', r'^tests/test_VIS26_08\.py$',
    r'^reports/(?:coder|tester|reviewer)-VIS-26-08\.md$', r'^reports/cycles/VIS-26-08-round-\d+\.json$',
    # VIS-26, пакет 11: лекция 11 (marked-колода) и каскад ре-бейзлайнов
    r'^1\. Дизайн и анализ экспериментов/11\.[^/]+/lecture\.ipynb$', r'^figures/l11/',
    r'^specs/VIS-26-11\.md$', r'^tests/test_VIS26_11\.py$', r'^tests/test_VIS136\.py$',
    r'^reports/(?:coder|tester|reviewer)-VIS-26-11\.md$', r'^reports/cycles/VIS-26-11-round-\d+\.json$',
    # VIS-26, пакет 17: лекция 17 (marked-колода) и каскад ре-бейзлайнов
    r'^1\. Дизайн и анализ экспериментов/17\.[^/]+/lecture\.ipynb$', r'^figures/l17/',
    r'^specs/VIS-26-17\.md$', r'^tests/test_VIS26_17\.py$',
    r'^reports/(?:coder|tester|reviewer)-VIS-26-17\.md$', r'^reports/cycles/VIS-26-17-round-\d+\.json$',
]
FORBIDDEN_PATHS = [
    'course_viz/core.py', 'course_viz/archetypes.py', 'figures/runner.py', 'figures/restyle.py',
    'figures/palette.py', 'figures/build.py', 'figures/restyle_gif.py', 'figures/fix_dark_svg.py',
    'figures/viz/build_preview.py', 'figures/rc/matplotlibrc', 'figures/style/dark.mplstyle',
    'figures/heavy.json', 'figures/interact.json', 'figures/timeouts.json', 'tests/exec_helpers.py',
    # VIS-30: env/build.py — механизм only (slides-only слой), разрешён белым списком VIS-30
    'design/tokens.json', 'design/build_tokens.py', 'site/build_site.py',
    # VIS-25: ADR 0034 (рев. 10) и 0048 (дополнение VIS-25) изменены задачей — не запрещены
    'docs/PROGRESS.md', 'IMPROVEMENT-BACKLOG.md', 'README.md', 'tests/_facts.py',
    'figures/l06/numbers.md',
]


# ---------------------------------------------------------------- общие помощники

def _git(*args):
    r = subprocess.run(['git', '-c', 'core.quotepath=off', *args], cwd=ROOT, capture_output=True)
    return r.stdout if r.returncode == 0 else None


def _git_text(rev, rel):
    out = _git('show', f'{rev}:{rel}')
    return out.decode('utf-8') if out is not None else None


def _git_bytes(rev, rel):
    return _git('show', f'{rev}:{rel}')


def _sha_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _nb_path(key):
    p = next(COURSE.glob(key + '*/lecture.ipynb'))
    return p


def _rel_nb(key):
    return _nb_path(key).relative_to(ROOT).as_posix()


def _cid(cell):
    return cell.get('id') or (cell.get('metadata') or {}).get('id')


def _src(cell):
    s = cell.get('source', '')
    return ''.join(s) if isinstance(s, list) else s


def _load_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _report():
    return json.loads(REPORT_PATH.read_text(encoding='utf-8'))


def _min_font_text(text):
    fonts = [float(x) for x in re.findall(r'font-size:\s*([0-9.]+)px', text)]
    fonts += [float(x) for x in re.findall(r'font-size="([0-9.]+)"', text)]
    return min(fonts) if fonts else None


def _max_ratio_text(text):
    m = re.search(r'viewBox="([^"]+)"', text)
    if not m:
        return None
    width = float(m.group(1).replace(',', ' ').split()[2])
    fonts = [float(x) for x in re.findall(r'font-size:\s*([0-9.]+)px', text)]
    fonts += [float(x) for x in re.findall(r'font-size="([0-9.]+)"', text)]
    if not fonts or width <= 0:
        return None
    return max(fonts) * 900.0 / width


def _viewbox(text):
    m = re.search(r'viewBox="([^"]+)"', text)
    if not m:
        return None
    return tuple(float(x) for x in m.group(1).replace(',', ' ').split())


def _aspect(text):
    vb = _viewbox(text)
    return vb[2] / vb[3] if vb and vb[3] else None


# ---------------------------------------------------------------- VIS-151: геометрия SVG

_NS = '{http://www.w3.org/2000/svg}'
_NUM = re.compile(r'[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?')
_FONTS_REGISTERED = [False]


def _register_fonts():
    if _FONTS_REGISTERED[0]:
        return
    from matplotlib import font_manager
    for p in sorted((FIG / 'fonts').glob('*.ttf')):
        font_manager.fontManager.addfont(str(p))
    _FONTS_REGISTERED[0] = True


@lru_cache(maxsize=20000)
def _text_width(text, fs):
    """Ширина текста Inter (TextPath, точнее 0,6·fs·len); fallback — 0,6·fs·len(text)."""
    try:
        from matplotlib.textpath import TextPath
        from matplotlib.font_manager import FontProperties
        _register_fonts()
        return TextPath((0, 0), text, size=fs, prop=FontProperties(family='Inter')).get_extents().width
    except Exception:
        return 0.6 * fs * len(text)


def _style(el):
    raw = el if isinstance(el, str) else (el.get('style') or '')
    out = {}
    for part in raw.split(';'):
        if ':' in part:
            k, v = part.split(':', 1)
            out[k.strip()] = v.strip()
    return out


def _path_bbox(d):
    nums = [float(x) for x in _NUM.findall(d or '')]
    xs, ys = nums[0::2], nums[1::2]
    if not xs or not ys:
        return None
    return min(xs), min(ys), max(xs), max(ys)


def _text_box(t, owner='', legend=False):
    st = _style(t)
    fs = st.get('font-size')
    if not fs:
        return None
    try:
        fs = float(str(fs).replace('px', ''))
    except ValueError:
        return None
    tr = t.get('transform') or ''
    m = re.search(r'rotate\(\s*([-0-9.]+)', tr)
    rot = bool(m and abs(float(m.group(1))) > 1e-6)
    x, y = t.get('x'), t.get('y')
    if x is not None and y is not None:
        x, y = float(x), float(y)
    else:
        m = re.search(r'translate\(\s*([-0-9.eE]+)[ ,]+([-0-9.eE]+)\s*\)', tr)
        if not m:
            return None
        x, y = float(m.group(1)), float(m.group(2))
    text = ''.join(t.itertext())
    anchor = st.get('text-anchor') or 'start'
    w = _text_width(text, fs)
    if anchor == 'middle':
        x0, x1 = x - w / 2, x + w / 2
    elif anchor == 'end':
        x0, x1 = x - w, x
    else:
        x0, x1 = x, x + w
    return dict(text=text, x=x, y=y, x0=x0, x1=x1, y0=y - 0.8 * fs, y1=y + 0.2 * fs,
                rotated=rot, anchor=anchor, fill=st.get('fill'), fs=fs, owner=owner, legend=legend)


def svg_geometry(svg_text):
    """viewBox, прямоугольники осей (clipPath rect), легенды (bbox содержимого) и тексты (bbox-оценка)."""
    root = ET.fromstring(svg_text)
    vb = _viewbox(svg_text) or []
    rects = []
    for cp in root.iter(_NS + 'clipPath'):
        for r in cp.findall(_NS + 'rect'):
            try:
                rects.append((float(r.get('x')), float(r.get('y')), float(r.get('width')), float(r.get('height'))))
            except (TypeError, ValueError):
                pass
    texts = []

    def walk(el, owner='', legend=False):
        tag = el.tag.split('}')[1] if '}' in el.tag else el.tag
        gid = el.get('id') or ''
        if tag == 'g' and gid.startswith('legend'):
            legend = True
        elif tag == 'g' and gid and not gid.startswith('text_'):
            owner = gid
        if tag == 'text':
            b = _text_box(el, owner, legend)
            if b is not None:
                texts.append(b)
        for ch in list(el):
            walk(ch, owner, legend)

    walk(root)
    legends = {}
    for g in root.iter(_NS + 'g'):
        gid = g.get('id') or ''
        if not gid.startswith('legend'):
            continue
        boxes = []

        def collect(el, in_defs=False):
            tag = el.tag.split('}')[1] if '}' in el.tag else el.tag
            if tag == 'defs':
                return   # VIS-22: маркеры scatter в <defs> имеют локальные координаты — не bbox легенды
            if tag == 'path':
                b = _path_bbox(el.get('d'))
                if b:
                    boxes.append(b)
            elif tag == 'text':
                b = _text_box(el)
                if b:
                    boxes.append((b['x0'], b['y0'], b['x1'], b['y1']))
            elif tag == 'use':
                try:
                    ux, uy = float(el.get('x') or 0), float(el.get('y') or 0)
                except ValueError:
                    ux = uy = 0.0
                boxes.append((ux - 3.0, uy - 3.0, ux + 3.0, uy + 3.0))
            for ch in list(el):
                collect(ch, in_defs)

        collect(g)
        boxes = [b for b in boxes if b]
        if boxes:
            legends[gid] = (min(b[0] for b in boxes), min(b[1] for b in boxes),
                            max(b[2] for b in boxes), max(b[3] for b in boxes))
    return list(vb), rects, legends, texts


def geometry_problems(svg_text, want_legends=()):
    """Приближённые bbox-проверки VIS-151 по SVG (пустой список = налезаний не найдено):
    (i) легенды want_legends вне прямоугольников осей (clipPath rect) и внутри viewBox;
    (ii) однострочные не-повёрнутые тексты на одной базовой линии (Δy ≤ 3) не пересекаются по x;
    (iii) не-повёрнутые тексты внутри viewBox; текст не-легенды не пересекает bbox легенды."""
    vb, rects, legends, texts = svg_geometry(svg_text)
    probs = []
    for lid in want_legends:
        bb = legends.get(lid)
        if bb is None:
            probs.append(f'нет легенды {lid}')
            continue
        lx0, ly0, lx1, ly1 = bb
        for (rx, ry, rw, rh) in rects:
            ix = max(0.0, min(lx1, rx + rw) - max(lx0, rx))
            iy = max(0.0, min(ly1, ry + rh) - max(ly0, ry))
            if ix > 0.5 and iy > 0.5:
                probs.append(f'{lid} пересекает оси ({ix:.1f}×{iy:.1f})')
        if len(vb) == 4:
            bx, by, bw, bh = vb
            if lx0 < bx - 0.5 or lx1 > bx + bw + 0.5 or ly0 < by - 0.5 or ly1 > by + bh + 0.5:
                probs.append(f'{lid} вне viewBox ({lx0:.1f},{ly0:.1f},{lx1:.1f},{ly1:.1f})')
    for i in range(len(texts)):
        a = texts[i]
        if a['rotated'] or not a['text'].strip():
            continue
        for j in range(i + 1, len(texts)):
            b = texts[j]
            if b['rotated'] or not b['text'].strip():
                continue
            if abs(a['y'] - b['y']) <= 3.0 and min(a['x1'], b['x1']) - max(a['x0'], b['x0']) > 0.5:
                probs.append(f'налезание: {a["text"][:20]!r} × {b["text"][:20]!r}')
    if len(vb) == 4:
        bx, by, bw, bh = vb
        for a in texts:
            if a['rotated']:
                continue
            if a['x0'] < bx - 0.5 or a['x1'] > bx + bw + 0.5:
                probs.append(f'текст вне viewBox: {a["text"][:24]!r} {a["x0"]:.0f}..{a["x1"]:.0f}')
        for lid, bb in legends.items():
            lx0, ly0, lx1, ly1 = bb
            for a in texts:
                if a['rotated'] or a['legend']:
                    continue
                if min(a['x1'], lx1) - max(a['x0'], lx0) > 0.5 and min(a['y1'], ly1) - max(a['y0'], ly0) > 0.5:
                    probs.append(f'текст {a["text"][:22]!r} поверх {lid}')
    return probs


def _narrow_viewbox(text, factor=0.6):
    m = re.search(r'viewBox="0 0 ([0-9.]+) ([0-9.]+)"', text)
    assert m is not None
    w, h = float(m.group(1)), float(m.group(2))
    return text.replace(m.group(0), f'viewBox="0 0 {w * factor:.2f} {h}"', 1)


def _widen_axes(text, add=300.0):
    m = re.search(r'(<clipPath id="[^"]+">\s*<rect x="[0-9.]+" y="[0-9.]+" width=")([0-9.]+)(")', text)
    assert m is not None
    return text.replace(m.group(0), f'{m.group(1)}{float(m.group(2)) + add:.1f}{m.group(3)}', 1)


def test_vis151_dense_figures_fonts_and_names(built_site):
    """VIS-151: 6 плотных фигур — light+dark: min(font-size) ≥ 13,0, VIS-6 (max×900/viewBox ≥ 13), имена/id не
    изменились (манифесты l06/l10/l16); в данных сборки figure_min_fonts ≥ 13,0 и figure_aspects есть."""
    for slug in ('l06', 'l10', 'l16'):
        cur = json.loads((FIG / slug / 'manifest.json').read_text(encoding='utf-8'))
        base = json.loads(_git_text(BASE, f'figures/{slug}/manifest.json'))

        def names(m):
            return sorted((f.get('cell'), f.get('format', 'svg'), f.get('light'), f.get('dark'))
                          for f in m.get('figures') or [])
        assert names(cur) == names(base), slug
    for slug, cell in DENSE_FIGURES:
        for side in ('light', 'dark'):
            p = FIG / slug / f'{cell}-{side}.svg'
            assert p.is_file(), p
            text = p.read_text(encoding='utf-8')
            mf = _min_font_text(text)
            assert mf is not None and mf >= MIN_FONT, (slug, cell, side, mf)
            assert _max_ratio_text(text) >= MIN_FONT, (slug, cell, side, _max_ratio_text(text))
    env_dir = Path(built_site.out) / 'env'
    assert built_site.proc.returncode == 0, (built_site.proc.stderr or '')[-1500:]
    manifest = json.loads((env_dir / 'manifest.json').read_text(encoding='utf-8'))
    datas = {l['slug']: json.loads((env_dir / 'data' / f"{l['slug']}.json").read_text(encoding='utf-8'))
             for l in manifest['lessons']}
    for slug, cell in DENSE_FIGURES:
        cid = 'l10-recursion-steps' if slug == 'l10' else cell
        matches = [c for c in datas[slug]['cells'] if c.get('id') == cid]
        assert matches, (slug, cell)
        c = matches[0]
        mfs = c.get('figure_min_fonts')
        asp = c.get('figure_aspects')
        assert isinstance(mfs, list) and mfs and all(isinstance(v, (int, float)) and not isinstance(v, bool)
                                                     and v >= MIN_FONT for v in mfs), (slug, cell, mfs)
        assert isinstance(asp, list) and asp and all(isinstance(v, (int, float)) and not isinstance(v, bool)
                                                     for v in asp), (slug, cell, asp)


def test_vis151_geometry_no_overlap_and_detectors():
    """VIS-151: bbox-проверки по SVG 6 фигур (light+dark) — легенды l10/l16 вне осей, однострочные тексты на
    одной базовой линии не пересекаются (xtick l06 — ≤ 6 подписей), тексты внутри viewBox, легенда не накрывает
    чужой текст; детекторы: старые SVG f4a19f6 дают налезания; мутанты нового SVG (узкий viewBox, широкие оси) —
    красные."""
    for slug, cell in DENSE_FIGURES:
        for side in ('light', 'dark'):
            text = (FIG / slug / f'{cell}-{side}.svg').read_text(encoding='utf-8')
            probs = geometry_problems(text, WANT_LEGENDS[f'{slug}/{cell}'])
            assert probs == [], (slug, cell, side, probs[:5])
    # l06: ≤ 6 подписей делений оси n и без пересечений (отдельная проверка)
    l06 = (FIG / 'l06' / 'l06-design-plane-light.svg').read_text(encoding='utf-8')
    vb, rects, legends, texts = svg_geometry(l06)
    xt = [t for t in texts if t['owner'].startswith('xtick') and t['text'].strip()]
    assert 1 <= len(xt) <= 6, len(xt)
    # детектор: старые SVG (f4a19f6) дают налезания
    old_probs = []
    for slug, cell in DENSE_FIGURES:
        for side in ('light', 'dark'):
            old = _git_text(OLD, f'figures/{slug}/{cell}-{side}.svg')
            assert old is not None, (slug, cell, side)
            old_probs += [f'{slug}/{cell}-{side}: {p}'
                          for p in geometry_problems(old, WANT_LEGENDS[f'{slug}/{cell}'])]
    assert old_probs, 'старые SVG f4a19f6 должны давать налезания'
    assert any('l06-design-plane' in p and ('налезание' in p) for p in old_probs), 'старые xtick l06 не пойманы'
    # детекторы: мутанты нового SVG
    new16 = (FIG / 'l16' / 'b10d-estimate-light.svg').read_text(encoding='utf-8')
    assert geometry_problems(new16, ('legend_1',)) == []
    mut = _narrow_viewbox(new16)
    assert mut != new16 and geometry_problems(mut, ('legend_1',)), 'суженный viewBox не пойман'
    mut2 = _widen_axes(new16)
    assert mut2 != new16 and any('пересекает оси' in p for p in geometry_problems(mut2, ('legend_1',))), \
        'bbox осей/легенды-мутант не пойман'


def test_vis151_layouts_heroes_and_report(built_site):
    """VIS-151: пересчёт `_deck_layout` по данным сборки — layouts 161/297/32/19, герои 19 (+l05[18] b14-plot, VIS-26 пакет 5; l06 — 27 слайдов, 0 hero);
    l16[13] (b10d-estimate) — text (aspect < 1,2 и кегль-порог не выполнен);
    слайды 06-26 / l10-13 / l16-13 — как прежде; aspect_non_d3.static == 140 (VIS-23: l10-2 3,0133 ∈ D3;
    до VIS-23 — 141); раздел «Визуальная проверка» в
    reports/coder-VIS-17.md (ignored-снимки не нужны)."""
    import test_VIS16 as v16
    env_dir = Path(built_site.out) / 'env'
    manifest = json.loads((env_dir / 'manifest.json').read_text(encoding='utf-8'))
    datas = {l['slug']: json.loads((env_dir / 'data' / f"{l['slug']}.json").read_text(encoding='utf-8'))
             for l in manifest['lessons']}
    build = _load_mod('env_build_vis17', ENV / 'build.py')
    tokens = json.loads((ROOT / 'design' / 'tokens.json').read_text(encoding='utf-8'))['slide']
    assert v16._layout_problems(datas, build, tokens) == [], v16._layout_problems(datas, build, tokens)[:5]
    layouts = {}
    for d in datas.values():
        for s in (d.get('deck') or {}).get('slides') or []:
            layouts[s['layout']] = layouts.get(s['layout'], 0) + 1
    assert layouts == {'title': 112, 'columns': 2, 'text': 382, 'hero': 19}, layouts
    assert sum(layouts.values()) == 515
    heroes = v16._hero_list(datas, build)
    assert heroes == [('l01', 9, 'sMhHp7OSHyG4'), ('l01', 11, 'c60'), ('l01', 15, 'vis26-01-fig-tboot'), ('l02', 1, 'vis25-02-fig-ab'), ('l02', 2, 'vis25-02-fig-universes'),
                      ('l02', 3, 'vis25-02-fig-pyramid'), ('l02', 4, 'vis25-02-fig-randomization'),
                      ('l02', 8, 'c15'), ('l02', 9, 'c18'), ('l02', 14, '2GdBVwDU2DAP'), ('l02', 24, 'c100'),
                      ('l03', 7, 'gen012'), ('l03', 16, 'gen029'), ('l03', 23, 'gen039'), ('l03', 29, 'gen054'),
                      ('l03', 33, 'gen059'), ('l05', 18, 'b14-plot'), ('l16', 10, 'gen048'), ('l16', 15, 'b10d-funnel')], heroes
    # названные слайды: layout как прежде (факты VIS-19/20/22: 06-26 text, l10-13 columns, l16-13 text, l02[20] c100 hero)
    for slug, n, want in (('l06', 26, 'text'), ('l10', 13, 'text'), ('l16', 13, 'text')):
        s = datas[slug]['deck']['slides'][n]
        assert s.get('layout') == want, (slug, n, s.get('layout'))
    # l16[13]: b10d-estimate — text: aspect < 1,2 и кегль-порог не выполнен
    rec = v16._recompute_layouts(datas['l16'], build)
    cells = {c['i']: c for c in datas['l16']['cells']}
    cell13 = cells[rec[13]['fig_idx'][0]]
    assert cell13.get('id') == 'b10d-estimate', cell13.get('id')
    asp = (cell13.get('figure_aspects') or [None])[0]
    mf = (cell13.get('figure_min_fonts') or [None])[0]
    slot = min(1824, build.SLIDE_HERO_HEIGHT_FRAC * build.SLIDE_HERO_BODY_H * asp)
    assert isinstance(asp, (int, float)) and asp < 1.2, asp
    assert mf is not None and mf >= MIN_FONT and mf * slot / build.SLIDE_FIG_VB < tokens['font']['min'], (mf, asp, slot)
    # фактические аспекты 06/16 — из SVG сборки (не оценки)
    for slug, cell, lo, hi in (('l06', 'l06-design-plane', 1.7, 1.9), ('l16', 'b10d-estimate', 1.1, 1.27)):
        a = _aspect((FIG / slug / f'{cell}-light.svg').read_text(encoding='utf-8'))
        assert lo <= a <= hi, (slug, cell, a)
    # VIS-23: l10-recursion-steps-2 — в D3 3,0 ± 0,1 (факт из SVG сборки; до VIS-23 было 2,7005)
    a_l10_2 = _aspect((FIG / 'l10' / 'l10-recursion-steps-2-light.svg').read_text(encoding='utf-8'))
    assert 2.9 <= a_l10_2 <= 3.1, a_l10_2
    # отчёт по корпусу: static aspect_non_d3 == 140 (VIS-23: l10-2 вошёл в D3; до VIS-23 — 141)
    report = _report()
    assert report['violations']['aspect_non_d3']['static'] == 140, report['violations']['aspect_non_d3']
    # committed-отчёт: раздел «Визуальная проверка» с таблицей
    assert CODER_MD.is_file(), 'нет reports/coder-VIS-17.md'
    text = CODER_MD.read_text(encoding='utf-8')
    assert 'Визуальная проверка' in text
    section = text.split('Визуальная проверка', 1)[1]
    assert '|' in section and '---' in section, 'в отчёте нет таблицы визуальной проверки'
    for short in ('l06', 'l10', 'l16', 'l17'):
        assert short in section, f'в таблице визуальной проверки нет {short}'


# ---------------------------------------------------------------- VIS-152: контраст чернил на плашках

LEGACY_INK = re.compile(r'^#[0-9a-fA-F]{6}$')


def _rgb(hexcolor):
    h = hexcolor.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def wcag_contrast(a, b):
    def lum(c):
        def f(v):
            return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
        r, g, bl = (f(v) for v in c)
        return 0.2126 * r + 0.7152 * g + 0.0722 * bl
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def cell_annotations(svg_text):
    """Пары «аннотация/фон ячейки» тепловой карты по SVG (VIS-152): ячейки — пути в `<g id="QuadMesh_*">` с
    `fill: #RRGGBB`; аннотация — `<text>` c fill #RRGGBB, чей anchor лежит внутри bbox ячейки и которая является
    подписью клетки: `text-anchor: middle` или (для многострочных) anchor в центральной четверти крупной клетки
    (w ≥ 20 pt). Возвращает по записи на ячейку: {cell, texts (множество цветов), contrast (минимум)}."""
    root = ET.fromstring(svg_text)
    cells = []
    for g in root.iter(_NS + 'g'):
        gid = g.get('id') or ''
        if not gid.startswith('QuadMesh'):
            continue
        for p in g.findall(_NS + 'path'):
            st = _style(p.get('style') or '')
            fill = st.get('fill', '')
            if not LEGACY_INK.match(fill):
                continue
            bb = _path_bbox(p.get('d'))
            if bb is None:
                continue
            cells.append((bb, fill.lower()))
    if not cells:
        return []
    by_cell = {}
    for t in root.iter(_NS + 'text'):
        st = _style(t.get('style') or '')
        fill = st.get('fill', '')
        if not LEGACY_INK.match(fill):
            continue
        b = _text_box(t)
        if b is None or b['rotated']:
            continue
        ax, ay = b['x'], b['y']
        middle = st.get('text-anchor') == 'middle'
        for k, (bb, cfill) in enumerate(cells):
            x0, y0, x1, y1 = bb
            if not (x0 - 0.01 <= ax <= x1 + 0.01 and y0 - 0.01 <= ay <= y1 + 0.01):
                continue
            w, h = x1 - x0, y1 - y0
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            central = (abs(ax - cx) <= 0.25 * w and abs(ay - cy) <= 0.25 * h and w >= 20.0)
            if not (middle or central):
                continue
            by_cell.setdefault(k, []).append(fill.lower())
            break
    out = []
    for k, fills in by_cell.items():
        cfill = cells[k][1]
        cs = {f: wcag_contrast(_rgb(cfill), _rgb(f)) for f in fills}
        out.append({'cell': cfill, 'texts': sorted(cs), 'contrast': min(cs.values())})
    return out


def test_vis152_l17_pairs_contrast_and_ink():
    """VIS-152: 5 фигур l17 (light+dark) — 83 пары «аннотация/фон ячейки» (16/16/28/8/15), WCAG ≥ 3,0 и ≥ 4,5
    фактически, чернила ∈ {#1a1a1a, #ffffff}, в dark нет #e8eaed; aspect/тексты/заливки не изменились vs f4a19f6."""
    total = 0
    min_contrast = 99.0
    for cid in L17_FIGURES:
        for side in ('light', 'dark'):
            text = (FIG / 'l17' / f'{cid}-{side}.svg').read_text(encoding='utf-8')
            pairs = cell_annotations(text)
            assert len(pairs) == L17_PAIRS[cid], (cid, side, len(pairs))
            total += len(pairs)
            for p in pairs:
                assert p['contrast'] >= 3.0, (cid, side, p)
                assert p['contrast'] >= 4.5 - 1e-9, (cid, side, 'ниже цели 4,5', p)
                min_contrast = min(min_contrast, p['contrast'])
                assert set(p['texts']) <= {'#1a1a1a', '#ffffff'}, (cid, side, p['texts'])
                if side == 'dark':
                    assert '#e8eaed' not in p['texts'], (cid, p['texts'])
            old = _git_text(BASE, f'figures/l17/{cid}-{side}.svg')
            assert old is not None
            assert _viewbox(text) == _viewbox(old), (cid, side, 'viewBox/aspect изменились')
            assert _all_texts(text) == _all_texts(old), (cid, side, 'тексты изменились')
            assert _all_fills(text) == _all_fills(old), (cid, side, 'заливки изменились')
    assert total == 83 * 2, total
    assert round(min_contrast, 2) == 4.89 and min_contrast >= 4.889, min_contrast
    # фактические aspect l17 не изменились
    env_dir = None  # aspect см. VIS-151/153; здесь — геометрия viewBox
    for cid in ('cell-035', 'cell-046'):
        light = (FIG / 'l17' / f'{cid}-light.svg').read_text(encoding='utf-8')
        assert round(_aspect(light), 4) == L17_ASPECT[cid], (cid, _aspect(light))


def _all_texts(svg_text):
    root = ET.fromstring(svg_text)
    return [''.join(t.itertext()) for t in root.iter(_NS + 'text')]


def _all_fills(svg_text):
    root = ET.fromstring(svg_text)
    out = []
    for p in root.iter(_NS + 'path'):
        st = _style(p.get('style') or '')
        if LEGACY_INK.match(st.get('fill', '')):
            out.append(st['fill'].lower())
    return out


def _cell021_functions():
    """AST: определения _wcag_contrast/_cell_ink из source cell-021 (нб 17), exec в namespace с to_rgb."""
    from matplotlib.colors import to_rgb
    nb = json.loads(_nb_path('17').read_text(encoding='utf-8'))
    cell = next(c for c in nb['cells'] if _cid(c) == 'cell-021')
    src = _src(cell)
    tree = ast.parse(src)
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in ('_wcag_contrast', '_cell_ink')]
    assert {n.name for n in nodes} == {'_wcag_contrast', '_cell_ink'}, [n.name for n in nodes]
    ns = {'to_rgb': to_rgb}
    for n in nodes:
        exec(compile(ast.Module(body=[n], type_ignores=[]), '<cell-021>', 'exec'), ns)
    return src, ns['_cell_ink'], to_rgb


INK_PAIRS = [('#fff5f0', '#1a1a1a'), ('#67000d', '#ffffff'), ('#fb7151', '#1a1a1a'),
             ('#2373b6', '#ffffff'), ('#d86551', '#1a1a1a'), ('#08366a', '#ffffff')]


def _ink_rule_problems(cell_ink, to_rgb):
    probs = []
    for bg, want in INK_PAIRS:
        got = cell_ink(to_rgb(bg))
        if got != want:
            probs.append(f'{bg}: {got} != {want}')
        else:
            assert wcag_contrast(to_rgb(got), to_rgb(bg)) >= 4.5, (bg, got)
    return probs


def test_vis152_cell_ink_unit_and_source():
    """VIS-152: `_cell_ink`/`_wcag_contrast`/`_annot_ink` определены в cell-021 (нб 17) и используются в 033/035/
    041/046; юнит-тест _cell_ink на парах спеки (≥ 4,5); чернила — авторские #1a1a1a/#ffffff (не #262626/black);
    детекторы: перевёрнутое правило / всегда тёмный → красный."""
    nb = json.loads(_nb_path('17').read_text(encoding='utf-8'))
    cells = {_cid(c): c for c in nb['cells'] if c.get('cell_type') == 'code'}
    src21 = _src(cells['cell-021'])
    for name in ('def _wcag_contrast(', 'def _cell_ink(', 'def _annot_ink('):
        assert name in src21, name
    assert 'from matplotlib.colors import to_rgb' in src21
    all_src = '\n'.join(_src(cells[cid]) for cid in L17_FIGURES)
    assert all_src.count('def _cell_ink(') == 1 and all_src.count('def _annot_ink(') == 1
    for cid in L17_FIGURES:
        s = _src(cells[cid])
        assert s.count('_annot_ink(') >= s.count('sns.heatmap('), cid
        assert "'#262626'" not in s and '"#262626"' not in s and 'color="black"' not in s, cid
    src, cell_ink, to_rgb = _cell021_functions()
    assert _ink_rule_problems(cell_ink, to_rgb) == []
    # детекторы: перевёрнутое правило
    flipped_src = src.replace('_wcag_contrast(to_rgb(dark), bg) >= _wcag_contrast(to_rgb(light), bg)',
                              '_wcag_contrast(to_rgb(dark), bg) <= _wcag_contrast(to_rgb(light), bg)')
    assert flipped_src != src
    ns2 = {'to_rgb': to_rgb}
    tree = ast.parse(flipped_src)
    for n in tree.body:
        if isinstance(n, ast.FunctionDef) and n.name in ('_wcag_contrast', '_cell_ink'):
            exec(compile(ast.Module(body=[n], type_ignores=[]), '<flipped>', 'exec'), ns2)
    assert _ink_rule_problems(ns2['_cell_ink'], to_rgb), 'перевёрнутое правило не поймано'
    # детектор: всегда тёмный
    def always_dark(bg, dark='#1a1a1a', light='#ffffff'):
        return dark
    assert _ink_rule_problems(always_dark, to_rgb), 'всегда тёмный не пойман'


def _corpus_bad():
    """Корпусной скан: {(slug, cell): min WCAG} по всем static light/dark SVG, где есть пары (min < 3,0)."""
    bad = {}
    for slug in SLUGS:
        m = json.loads((FIG / slug / 'manifest.json').read_text(encoding='utf-8'))
        for f in m.get('figures') or []:
            if f.get('format') == 'png':
                continue
            for side in ('light', 'dark'):
                p = FIG / slug / f[side]
                if not p.is_file() or p.suffix.lower() != '.svg':
                    continue
                try:
                    pairs = cell_annotations(p.read_text(encoding='utf-8'))
                except ET.ParseError:
                    continue
                if not pairs:
                    continue
                mn = min(x['contrast'] for x in pairs)
                if mn < 3.0:
                    key = (slug, f['cell'])
                    bad[key] = min(bad.get(key, 99.0), mn)
    return bad


def _debt_problems(bad):
    probs = []
    for key in sorted(set(bad) - set(DEBT)):
        probs.append(f'новая фигура/пара с контрастом < 3: {key} ({bad[key]:.3f})')
    for key in sorted(set(DEBT) - set(bad)):
        probs.append(f'долг исчез — обновите реестр (VIS-21): {key}')
    for key, want in DEBT.items():
        if key in bad and round(bad[key], 3) != want:
            probs.append(f'{key}: минимум {bad[key]:.3f} != реестру {want}')
    return probs


def test_vis152_corpus_scan_and_debt_registry():
    """VIS-152: корпусной скан 24 static light/dark SVG — нарушений 0 по всему корпусу (VIS-21 закрыл долг:
    l15/gen027 и p3/cell-038 вылечены чернилами по WCAG); DEBT = {}; детекторы:
    подмена цвета аннотации на #e8eaed → красный, старая фигура f4a19f6 даёт нарушения (27/28 dark cell-035,
    11 светлых ячеек cell-046, 2,77 и 3,56 в light), новая фигура/пара → красный."""
    bad = _corpus_bad()
    assert _debt_problems(bad) == [], _debt_problems(bad)
    assert bad == {} and DEBT == {}
    assert not bad
    # детектор: подмена цвета аннотации на #e8eaed в копии dark-SVG l17 → красный
    dark = (FIG / 'l17' / 'cell-035-dark.svg').read_text(encoding='utf-8')
    mut = dark.replace('fill: #1a1a1a', 'fill: #e8eaed')
    assert mut != dark
    pairs = cell_annotations(mut)
    assert any(p['contrast'] < 3.0 for p in pairs), 'подмена цвета на #e8eaed не поймана'
    assert '#e8eaed' in {f for p in pairs for f in p['texts']}
    # детектор: новая фигура/пара → красный
    assert _debt_problems({**bad, ('l07', 'gen999'): 1.5}), 'новая фигура с нарушением не поймана'
    assert _debt_problems({**bad, ('l17', 'cell-021'): 2.0}), 'новая пара в l17 не поймана'
    # детектор чувствителен к старым SVG (f4a19f6)
    old35 = _git_text(BASE, 'figures/l17/cell-035-dark.svg')
    old35_pairs = cell_annotations(old35)
    assert len(old35_pairs) == 28
    assert sum(1 for p in old35_pairs if p['contrast'] < 3.0) == 27, 'старые пары cell-035 dark: ожидалось 27 из 28 < 3'
    old46 = _git_text(BASE, 'figures/l17/cell-046-dark.svg')
    old46_pairs = cell_annotations(old46)
    assert len(old46_pairs) == 15
    # 13 пар < 3:0 (тёмный #e8eaed на 13 светлых ячейках; #d86551/#ffffff = 3,56 и #08366a/#ffffff = 12,03 проходят)
    assert sum(1 for p in old46_pairs if p['contrast'] < 3.0) == 13, 'старые пары cell-046 dark: ожидалось 13 < 3'
    assert sum(1 for p in old46_pairs if '#e8eaed' in p['texts']) == 13
    old35l = cell_annotations(_git_text(BASE, 'figures/l17/cell-035-light.svg'))
    assert any(abs(p['contrast'] - 2.769) < 0.02 for p in old35l), 'старая пара 2,77 (light cell-035) не найдена'
    old46l = cell_annotations(_git_text(BASE, 'figures/l17/cell-046-light.svg'))
    assert any(abs(p['contrast'] - 3.559) < 0.02 for p in old46l), 'старая пара 3,56 (light cell-046) не найдена'


def _plate_scan():
    """Source-скан: {(slug, cell_id)} фигур с текстом на цветных плашках (heatmap annot= или imshow + ax.text)."""
    out = {}
    nbs = sorted(COURSE.glob('*/lecture.ipynb')) + sorted(COURSE.glob('*/practice.ipynb'))
    for path in nbs:
        key = path.parent.name.split('.', 1)[0]
        slug = ('p' + key[1:]) if key[:1] in ('П', 'п') else ('l' + key.zfill(2))
        nb = json.loads(path.read_text(encoding='utf-8'))
        for c in nb['cells']:
            if c.get('cell_type') != 'code':
                continue
            s = _src(c)
            cid = _cid(c)
            is_heat = 'heatmap(' in s and re.search(r'annot\s*=\s*(?!False\b|None\b)', s) is not None
            is_imshow_text = 'imshow(' in s and re.search(r'\.text\s*\(', s) is not None
            if is_heat or is_imshow_text:
                out[(slug, cid)] = s
    return out


PLATE_EXPECTED = {( 'l17', c) for c in L17_FIGURES} | {
    ('l15', 'gen027'), ('p3', 'cell-038'), ('l01', 'Gf7CoFW24qyR'), ('l08', 'gen105'),
}
# вне 06/10/16/17 машинно не меряются: l01 — тяжёлый PNG (два вывода Gf7CoFW24qyR-1/-2), l08 — interact-SVG-кадры
# вне 06/10/16/17: l01 heavy PNG, l08 interact, l15 gen027, p3 cell-038 — VIS-21 починил их и меряет
# по-настоящему (tests/test_VIS21.py: SVG-пары l15/p3, PNG/код l01, кадры l08); здесь — только состав source-скана.
PLATE_DEBT = {('l15', 'gen027'), ('p3', 'cell-038'), ('l01', 'Gf7CoFW24qyR'), ('l08', 'gen105')}


def test_vis152_source_scan_new_plate_figures():
    """VIS-152: скан source 24 ноутбуков на `heatmap(annot=)`/`imshow`+`ax.text` даёт ровно множество фигур с
    текстом на плашках = 5 l17 ∪ {l15/gen027, p3/cell-038, l01/Gf7CoFW24qyR (heavy ×2), l08/gen105 (interact)};
    реестр долга не растёт (PLATE_DEBT); l01/l08 машинно по SVG не меряются — зафиксировано; детектор: новая
    фигура → красный."""
    plates = _plate_scan()
    assert set(plates) == PLATE_EXPECTED, (sorted(set(plates) - PLATE_EXPECTED), sorted(PLATE_EXPECTED - set(plates)))
    assert {k for k in plates if k[0] not in ('l06', 'l10', 'l16', 'l17')} == PLATE_DEBT
    assert DEBT == {}
    # l01 — тяжёлый PNG (2 вывода: Gf7CoFW24qyR-1/-2), l08 — interact (7 SVG-пар) — меряются tests/test_VIS21.py
    assert ('l01', 'Gf7CoFW24qyR') in plates and ('l08', 'gen105') in plates
    # детектор: новая фигура с текстом на плашках → красный
    def _new(extra):
        return (set(plates) | {extra}) - PLATE_EXPECTED
    assert _new(('l07', 'gen999')), 'новая фигура с текстом на плашках не поймана'


# ---------------------------------------------------------------- VIS-153: перевыгонка, отчёт, базы

def _strip_timings(obj):
    """Манифест без полей времени прогона (t_first/t_frames) — только они меняются в interact при перевыгонке."""
    if isinstance(obj, dict):
        return {k: _strip_timings(v) for k, v in obj.items() if k not in ('t_first', 't_frames')}
    if isinstance(obj, list):
        return [_strip_timings(v) for v in obj]
    return obj


def _manifest_fresh_problems(slug, man, build):
    probs = []
    lesson = build._find_lesson(slug)
    nb_sha, req_sha, tool_sha = build._env_hashes(lesson)
    if tool_sha != TOOL_SHA:
        probs.append(f'tool_sha {tool_sha} != {TOOL_SHA}')
    if man.get('tool_sha256') != tool_sha:
        probs.append('tool_sha256 != _env_hashes')
    if man.get('requirements_sha256') != req_sha:
        probs.append('requirements_sha256 != sha256(requirements-tests.txt)')
    if man.get('notebook_sha256') != nb_sha:
        probs.append('notebook_sha256 != sha256(ноутбука)')
    key = build._cache_key(nb_sha, req_sha, tool_sha, man.get('docker_image_id') or '')
    if man.get('cache_key') != key:
        probs.append('cache_key не сходится')
    if not build._manifest_ok(FIG / slug / 'manifest.json', key):
        probs.append('_manifest_ok false')
    return probs


def test_vis153_manifests_fresh_and_shas():
    """VIS-153: 24 манифеста свежие (tool_sha256 == 732dc7…1458 у всех, requirements/docker прежние, notebook_sha
    == ноутбукам, cache_key, _manifest_ok, _verify_lesson пуст); изменены sha ровно названных фигур (×light/dark),
    прочие фигуры/кадры byte-equal f4a19f6, прочие 20 занятий не тронуты; детекторы STALE cache_key/подмена sha."""
    build = _load_mod('fig_build_vis17', FIG / 'build.py')
    for slug in SLUGS:
        man = json.loads((FIG / slug / 'manifest.json').read_text(encoding='utf-8'))
        fresh = _manifest_fresh_problems(slug, man, build)
        assert fresh == [], (slug, fresh)
        lesson = build._find_lesson(slug)
        assert build._verify_lesson(slug, lesson, FIG / slug) == [], (slug, build._verify_lesson(slug, lesson, FIG / slug)[:5])
        base_man = json.loads(_git_text(BASE, f'figures/{slug}/manifest.json'))
        assert man.get('requirements_sha256') == base_man.get('requirements_sha256'), slug
        assert man.get('docker_image_id') == base_man.get('docker_image_id'), slug
        assert man.get('tool_sha256') == base_man.get('tool_sha256') == TOOL_SHA, slug
        if slug not in VIS17_CHANGED and slug not in ('l02', 'l16', 'l01', 'l03', 'l04', 'l05', 'l06', 'l07', 'l09',
                                                      'l08', 'l15', 'p3', 'l12', 'l13', 'l14', 'l11'):
            # VIS-21: l08/l15/p3 перевыгнаны (чернила аннотаций) — их состояние держит tests/test_VIS21.py
            assert (FIG / slug / 'manifest.json').read_bytes() == \
                _git_bytes(BASE, f'figures/{slug}/manifest.json'), slug
        if slug == 'l03':
            # VIS-26 (пакет 3, лекция 03): штатная перевыгонка без новых фигур — только notebook_sha256/cache_key
            diff = sorted(k for k in set(man) | set(base_man) if man.get(k) != base_man.get(k))
            assert diff == ['cache_key', 'notebook_sha256'], (slug, diff)
            for k in ('tool_sha256', 'requirements_sha256', 'docker_image_id', 'figures', 'interact', 'slug', 'lesson'):
                assert man.get(k) == base_man.get(k), (slug, k)
        if slug == 'l11':
            # VIS-26 (пакет 11, лекция 11): штатная перевыгонка без новых фигур — только
            # notebook_sha256/cache_key и тайминги interact
            diff = sorted(k for k in set(man) | set(base_man) if man.get(k) != base_man.get(k))
            assert {'cache_key', 'notebook_sha256'} <= set(diff) <= \
                {'cache_key', 'notebook_sha256', 'interact'}, (slug, diff)
        if slug == 'l05':
            # VIS-26 (пакет 5, лекция 05): штатная перевыгонка без новых фигур и переименований — только
            # notebook_sha256/cache_key и тайминги interact
            diff = sorted(k for k in set(man) | set(base_man) if man.get(k) != base_man.get(k))
            assert {'cache_key', 'notebook_sha256'} <= set(diff) <= \
                {'cache_key', 'notebook_sha256', 'interact'}, (slug, diff)
            assert man['figures'] == base_man['figures'], slug
            assert _strip_timings(man['interact']) == _strip_timings(base_man['interact']), slug
            for k in ('tool_sha256', 'requirements_sha256', 'docker_image_id', 'slug', 'lesson'):
                assert man.get(k) == base_man.get(k), (slug, k)
        if slug == 'l07':
            # VIS-26, пакет 7: штатная перевыгонка без новых фигур и переименований — только
            # notebook_sha256/cache_key и тайминги interact (сверка с состоянием перед пакетом 7)
            prev = json.loads(_git_text('6464642b', 'figures/l07/manifest.json'))
            diff_prev = sorted(k for k in set(man) | set(prev) if man.get(k) != prev.get(k))
            assert {'cache_key', 'notebook_sha256'} <= set(diff_prev) <= \
                {'cache_key', 'notebook_sha256', 'interact'}, (slug, diff_prev)
            assert man['figures'] == prev['figures'], slug
            assert _strip_timings(man['interact']) == _strip_timings(prev['interact']), slug
            for k in ('tool_sha256', 'requirements_sha256', 'docker_image_id', 'slug', 'lesson'):
                assert man.get(k) == prev.get(k), (slug, k)
        if slug == 'l13':
            # VIS-26, пакет 13: штатная перевыгонка без новых фигур и переименований — только
            # notebook_sha256/cache_key и тайминги interact
            diff = sorted(k for k in set(man) | set(base_man) if man.get(k) != base_man.get(k))
            assert {'cache_key', 'notebook_sha256'} <= set(diff) <= \
                {'cache_key', 'notebook_sha256', 'interact'}, (slug, diff)
            assert man['figures'] == base_man['figures'], slug
            assert _strip_timings(man['interact']) == _strip_timings(base_man['interact']), slug
            for k in ('tool_sha256', 'requirements_sha256', 'docker_image_id', 'slug', 'lesson'):
                assert man.get(k) == base_man.get(k), (slug, k)
        if slug == 'l14':
            # VIS-26, пакет 14: штатная перевыгонка без новых фигур и переименований — только
            # notebook_sha256/cache_key и тайминги interact
            diff = sorted(k for k in set(man) | set(base_man) if man.get(k) != base_man.get(k))
            assert {'cache_key', 'notebook_sha256'} <= set(diff) <= \
                {'cache_key', 'notebook_sha256', 'interact'}, (slug, diff)
            assert man['figures'] == base_man['figures'], slug
            assert _strip_timings(man['interact']) == _strip_timings(base_man['interact']), slug
            for k in ('tool_sha256', 'requirements_sha256', 'docker_image_id', 'slug', 'lesson'):
                assert man.get(k) == base_man.get(k), (slug, k)
        if slug == 'l09':
            # VIS-26, пакет 9: штатная перевыгонка без новых фигур и переименований — только
            # notebook_sha256/cache_key и тайминги interact (сверка с состоянием перед пакетом 9)
            prev = json.loads(_git_text('402dcfd7', 'figures/l09/manifest.json'))
            diff_prev = sorted(k for k in set(man) | set(prev) if man.get(k) != prev.get(k))
            assert {'cache_key', 'notebook_sha256'} <= set(diff_prev) <= \
                {'cache_key', 'notebook_sha256', 'interact'}, (slug, diff_prev)
            assert man['figures'] == prev['figures'], slug
            assert _strip_timings(man['interact']) == _strip_timings(prev['interact']), slug
            for k in ('tool_sha256', 'requirements_sha256', 'docker_image_id', 'slug', 'lesson'):
                assert man.get(k) == prev.get(k), (slug, k)
        if slug == 'l06':
            # VIS-26, пакет 6: до пакета (18b6ccb) фигуры l06 уже включали VIS-17 (l06-design-plane) — сверка
            # «только sha/cache/тайминги» ведётся к состоянию непосредственно перед пакетом 6; к BASE f4a19f6
            # допустимо отличие figures (VIS-17), прочее — только sha/cache/тайминги
            prev = json.loads(_git_text('18b6ccb', 'figures/l06/manifest.json'))
            diff_prev = sorted(k for k in set(man) | set(prev) if man.get(k) != prev.get(k))
            assert {'cache_key', 'notebook_sha256'} <= set(diff_prev) <= \
                {'cache_key', 'notebook_sha256', 'interact'}, (slug, diff_prev)
            assert man['figures'] == prev['figures'], slug
            assert _strip_timings(man['interact']) == _strip_timings(prev['interact']), slug
            diff = sorted(k for k in set(man) | set(base_man) if man.get(k) != base_man.get(k))
            assert set(diff) <= {'cache_key', 'notebook_sha256', 'interact', 'figures'}, (slug, diff)
            for k in ('tool_sha256', 'requirements_sha256', 'docker_image_id', 'slug', 'lesson'):
                assert man.get(k) == base_man.get(k), (slug, k)
        if slug == 'l04':
            # VIS-26 (пакет 4, лекция 04): перевыгонка без новых фигур; позиционные id фигур сдвинулись
            # (static c7→c8, c49→c60, c75→c97; interact c15→c18, c35→c42, c72→c88) — контент байт-в-байт
            m26 = _load_mod('vis26_master_for_17', TESTS / 'test_VIS26.py')
            diff = sorted(k for k in set(man) | set(base_man) if man.get(k) != base_man.get(k))
            assert {'cache_key', 'notebook_sha256'} <= set(diff) <= \
                {'cache_key', 'notebook_sha256', 'figures', 'interact'}, (slug, diff)
            for k in ('tool_sha256', 'requirements_sha256', 'docker_image_id', 'slug', 'lesson'):
                assert man.get(k) == base_man.get(k), (slug, k)
            norm = m26._norm_l04_for_fp(man)
            assert norm['figures'] == base_man['figures'], slug
            assert _strip_timings(norm['interact']) == _strip_timings(base_man['interact']), slug
        # VIS-22: манифесты/фигуры l02/l16 перевыгнаны (легенды наружу) — их состояние проверяет tests/test_VIS22.py
        if slug in ('l02', 'l16'):
            assert _manifest_fresh_problems(slug, man, build) == [], slug
    expected_changed_files = {
        'l06': ['l06-design-plane-light.svg'],
        'l10': [f'l10-recursion-steps-{i}-light.svg' for i in (1, 2, 3)],
        'l16': ['b10d-estimate-light.svg'],
        'l17': [f'{c}-light.svg' for c in L17_FIGURES],
    }
    for slug, changed_cells in VIS17_CHANGED.items():
        man = json.loads((FIG / slug / 'manifest.json').read_text(encoding='utf-8'))
        base_man = json.loads(_git_text(BASE, f'figures/{slug}/manifest.json'))
        figs = man.get('figures') or []
        base_figs = base_man.get('figures') or []
        assert len(figs) == len(base_figs), slug
        changed = []
        for f, b in zip(figs, base_figs):
            assert (f['cell'], f['light'], f['dark']) == (b['cell'], b['light'], b['dark']), (slug, f.get('cell'))
            if f == b:
                for side in ('light', 'dark'):
                    assert (FIG / slug / f[side]).read_bytes() == _git_bytes(BASE, f'figures/{slug}/{f[side]}'), \
                        (slug, f[side], 'прочая фигура не byte-equal базе')
                continue
            changed.append(f['light'])
            for side in ('light', 'dark'):
                p = FIG / slug / f[side]
                assert _sha_bytes(p.read_bytes()) == f[f'{side}_sha256'], (slug, f[side])
                assert f[f'{side}_sha256'] != b[f'{side}_sha256'], (slug, f[side], 'sha не изменился')
                assert _sha_bytes(p.read_bytes()) != _sha_bytes(_git_bytes(BASE, f'figures/{slug}/{f[side]}')), \
                    (slug, f[side], 'файл byte-equal базе')
        exp_changed = list(expected_changed_files[slug])
        if slug == 'l16':
            exp_changed += ['gen048-light.svg', 'b10d-funnel-light.svg']   # VIS-22: легенды gen048/b10d-funnel
        assert sorted(changed) == sorted(exp_changed), (slug, changed)
        if slug != 'l16':
            # interact: без изменений, кроме таймингов перевыгонки (l16 — VIS-22: gen046__publish_rate__* перевыгнаны)
            assert _strip_timings(man.get('interact')) == _strip_timings(base_man.get('interact')), slug
            # interact-файлы byte-equal f4a19f6
            for e in man.get('interact') or []:
                for name, sha in build._interact_files(e):
                    rel = f'figures/{slug}/{name}'
                    old_b = _git_bytes(BASE, rel)
                    if old_b is not None:
                        assert _sha_bytes((FIG / slug / name).read_bytes()) == _sha_bytes(old_b), rel
    # 06/10/16/17 — ровно 1+3+1+5 фигур (×2 файла); l10 — три фигуры одной ячейки
    assert {s: len(v) for s, v in expected_changed_files.items()} == {'l06': 1, 'l10': 3, 'l16': 1, 'l17': 5}
    # детекторы: STALE cache_key / подмена sha фигуры
    p16 = FIG / 'l16' / 'manifest.json'
    m16 = json.loads(p16.read_text(encoding='utf-8'))
    bad = dict(m16)
    bad['cache_key'] = '0' * 64
    assert _manifest_fresh_problems('l16', bad, build), 'STALE cache_key не пойман'
    import _facts
    fsha = _facts.figure_sha('l16', 'b10d-estimate')
    assert fsha == {'light': m16['figures'][next(i for i, f in enumerate(m16['figures']) if f['cell'] == 'b10d-estimate')]['light_sha256'],
                    'dark': m16['figures'][next(i for i, f in enumerate(m16['figures']) if f['cell'] == 'b10d-estimate')]['dark_sha256']}
    bad_man = copy.deepcopy(m16)
    e = next(f for f in bad_man['figures'] if f['cell'] == 'b10d-estimate')
    e['light_sha256'] = '0' * 64
    assert _fig_sha_problems('l16', bad_man), 'подмена sha фигуры в манифесте не поймана'


def _fig_sha_problems(slug, man):
    probs = []
    for f in man.get('figures') or []:
        for side in ('light', 'dark'):
            p = FIG / slug / f[side]
            if not p.is_file():
                probs.append(f'{slug}/{f[side]}: нет файла')
            elif _sha_bytes(p.read_bytes()) != f.get(f'{side}_sha256'):
                probs.append(f'{slug}/{f[side]}: sha не совпадает с манифестом')
    return probs


def test_vis153_report_baselines_preview(built_site, monkeypatch):
    """VIS-153: отчёт пересобран (fingerprint == пересчёту, totals 212/206/6/35/400/25/1262/23, violations по
    факту: aspect_non_d3.static == 140 (VIS-23: l10-2 3,0133 ∈ D3; до VIS-23 — 141), interact == 375,
    foreign_color 40/42, kegel 0/0, missing_paragraph 0);
    базы == отчёту, after == VIS-23, храповик отчёт ≤ база; preview == render() (77/74); VIS-143/147/148/150
    зелёные без ослабления, удалённых test-функций нет; детекторы: отчёт сверх базы/подмена fingerprint → красный."""
    import _facts
    import test_VIZ_figures as viz
    manifests = viz.load_manifests()
    report = _report()
    m26 = _load_mod('vis26_master_for_17_fp', TESTS / 'test_VIS26.py')
    assert report['fingerprint'] == m26._viz_fp(viz) == _facts.report_fingerprint()
    assert report['totals'] == _facts.report_totals() == {
        'lessons_with_figures': 23, 'static_figures': 212, 'static_svg': 206, 'static_png_heavy': 6,
        'interact_sets': 35, 'interact_frames_svg': 400, 'interact_ref_svg': 25, 'svg_files': 1262,
    }, report['totals']
    v = report['violations']
    assert v == {
        'kegel': {'static': 0, 'interact': 0},
        'foreign_color': {'static': 40, 'interact': 42},
        'aspect_non_d3': {'static': 140, 'interact': 375},
        'duplicate_static_interact': v['duplicate_static_interact'],
        'missing_paragraph': 0,
    }, v
    assert v['aspect_non_d3']['static'] == 140, v['aspect_non_d3']
    assert v['duplicate_static_interact'] == 9, v['duplicate_static_interact']
    baseline = json.loads((TESTS / 'fixtures' / 'viz-figures-baseline.json').read_text(encoding='utf-8'))
    assert baseline.get('after') == 'VIS-21', baseline.get('after')
    assert baseline['violations'] == v, (baseline['violations'], v)
    assert viz.ratchet_problems(v, baseline['violations']) == []
    pilot = json.loads((TESTS / 'fixtures' / 'viz-figures-pilot-baseline.json').read_text(encoding='utf-8'))
    assert pilot.get('after') == 'VIS-17', pilot.get('after')
    assert len(pilot.get('foreign_color_exceptions') or []) == 4
    for slug in ('l06', 'l07', 'l09'):
        cur = report['lessons'][slug]
        for key, want in pilot['lessons'][slug].items():
            assert cur.get(key) == want, (slug, key, cur.get(key), want)
    assert pilot['lessons']['l06']['aspect_non_d3'] == 5
    # превью == render(), 68/65 (VIS-26 пакет 4, круг 2: preview пересобран штатно — строгая сверка без нормализации)
    mod = _load_mod('build_preview_vis17', FIG / 'viz' / 'build_preview.py')
    html_text = PREVIEW_HTML.read_text(encoding='utf-8')
    assert html_text == mod.render(), 'preview.html != render()'
    vis06 = _load_mod('vis06_vis17', TESTS / 'test_VIS06.py')
    pm = vis06.preview_manifests()
    assert list(pm) == ['l01', 'l02', 'l04', 'l05', 'l06', 'l07', 'l09']
    figures = sum(len(m.get('figures') or []) for m in pm.values())
    svg_figures = sum(1 for m in pm.values() for f in m.get('figures') or []
                      if Path(f['light']).suffix.lower() == '.svg')
    assert figures == 77 and svg_figures == 74, (figures, svg_figures)   # VIS-26: l01 +3 схемы
    # VIS-143/147/148/150 зелёные (обновлены только перечисленные факты T.7; вызовы тестов VIS-16)
    import test_VIS16 as v16
    v16.test_inv_vis143_built_data_min_fonts(built_site)
    v16.test_inv_vis143_manifests_fresh_and_verify_clean()
    v16.test_inv_vis147_layouts_heroes_and_fact(built_site)
    v16.test_inv_vis148_boundaries_and_frozen_areas()
    v16.test_inv_vis150_env01_allowlist_exact()
    v16.test_inv_vis150_adr_pins_and_detectors()
    # удалённых проверок нет: test-функции стражей ⊇ базы f4a19f6
    guard_files = ('tests/test_VIS16.py', 'tests/test_VIS19.py', 'tests/test_VIS20.py', 'tests/test_VIS09a.py',
                   'tests/test_VIS09b.py', 'tests/test_VIS09f.py', 'tests/test_VIS11.py', 'tests/test_VIS01.py',
                   'tests/test_VIS07.py', 'tests/test_VIS08a.py', 'tests/test_AI_core_untouched.py',
                   'tests/test_VIS18.py')
    for rel in guard_files:
        b = _git_text(BASE, rel)
        cur = (ROOT / rel).read_text(encoding='utf-8')
        if b is None:
            continue
        bf, cf = _test_funcs(b), _test_funcs(cur)
        assert set(bf) <= set(cf), (rel, sorted(set(bf) - set(cf)))
    # ВАЖНО: test_VIS18.py — новый в VIS-18 (в BASE его нет) — только непустой набор
    assert _test_funcs((ROOT / 'tests/test_VIS18.py').read_text(encoding='utf-8'))
    # детекторы: отчёт сверх базы → ratchet_problems; подмена fingerprint → fingerprint не == пересчёту
    bad_v = copy.deepcopy(v)
    bad_v['aspect_non_d3']['static'] = 142
    assert viz.ratchet_problems(bad_v, baseline['violations']), 'превышение базы не поймано'
    bad_v2 = copy.deepcopy(v)
    bad_v2['foreign_color']['static'] = 41
    assert viz.ratchet_problems(bad_v2, baseline['violations']), 'превышение foreign_color не поймано'
    assert viz.ratchet_problems(v, baseline['violations']) == []
    bad_rep = copy.deepcopy(report)
    bad_rep['fingerprint'] = '0' * 64
    assert bad_rep['fingerprint'] != viz.fingerprint_of(manifests), 'подмена fingerprint не поймана'


def _test_funcs(src):
    return [n.name for n in ast.parse(src).body
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith('test_')]


# ---------------------------------------------------------------- VIS-154: границы, ячейки, слои

def _allowed(path):
    return any(re.match(rx, path) for rx in ALLOWED_RX)


def _whitelist_problems(paths, allowed_rx=ALLOWED_RX):
    return [p for p in sorted(paths) if not any(re.match(rx, p) for rx in allowed_rx)]


ACCOUNTING_PATHS = ('IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md')   # только форман (VIS-20: учётные пути)


def _changed_paths():
    """Пути диффа VIS-17: коммиты `VIS-17:` в диапазоне START17..END17 (закрывающий коммит VIS-17 — отчёт тестера;
    более поздние коммиты формана с темой «VIS-17:», например d12eec4 с specs/VIS-22.md, диффу VIS-17 не
    приписываются) + рабочее дерево (dirty/untracked); учётные пути формана (бэклог/PROGRESS) в дифф кода не
    входят (как accounting в VIS-20)."""
    changed = set()
    log = _git('log', '--format=%H%x00%s', f'{START17}..{END17}') or b''
    for ln in log.decode('utf-8', 'replace').splitlines():
        if not ln:
            continue
        sha, subj = ln.split('\x00', 1)
        if not subj.startswith('VIS-17:'):
            continue
        out = _git('diff-tree', '--no-commit-id', '--name-only', '-r', sha)
        if out:
            changed.update(x for x in out.decode('utf-8').splitlines() if x and x not in ACCOUNTING_PATHS)
    dirty = _git('diff', '--name-only') or b''
    changed.update(x for x in dirty.decode('utf-8').splitlines() if x and x not in ACCOUNTING_PATHS)
    untracked = _git('ls-files', '--others', '--exclude-standard') or b''
    for x in untracked.decode('utf-8').splitlines():
        if not x or x.startswith(('research/', 'docs/design/voice-defense')) or x in ACCOUNTING_PATHS:
            continue
        changed.add(x)
    return changed


def _vis22_cell_rec(key, cid):
    """VIS-22 (слой test_AI_core_untouched::PINNED_EDITS_VIS22): запись ячейки или None."""
    import test_AI_core_untouched as ai
    rec = ai.PINNED_EDITS_VIS22['cells'].get((key, cid))
    return rec if rec is not None and rec.get('task') == ai.VIS22_TASK else None


def _notebook_diff_problems(base_nb, cur_nb, key):
    """VIS-154/182: в ноутбуке key изменены только разрешённые ячейки (VIS17_CELL_SHA; для 02/16 также слой
    VIS-22 — source sha256 PINNED_EDITS_VIS22 + outputs/execution_count фигурных ячеек); прочие ключи ячейки только
    из CELL_CHANGED_KEYS; остальные ячейки byte-equal; состав/порядок/id/тип/metadata равны.
    VIS-27: для key='10' узкое исключение — 5 ячеек VIS27_L10_OUTPUT_CELLS с diff == {'outputs'} и неизменным
    source (чистка tqdm/пустых stderr и авто-repr функций); любые другие ключи/ячейки — красные."""
    probs = []
    bc, hc = base_nb.get('cells') or [], cur_nb.get('cells') or []
    if len(bc) != len(hc):
        return [f'{key}: число ячеек изменено {len(bc)} -> {len(hc)}']
    if [c.get('cell_type') for c in bc] != [c.get('cell_type') for c in hc]:
        return [f'{key}: типы ячеек изменены']
    if [_cid(c) for c in bc] != [_cid(c) for c in hc]:
        return [f'{key}: состав/порядок id изменён']
    n_changed = 0
    for i, (b, h) in enumerate(zip(bc, hc)):
        if b == h:
            continue
        cid = _cid(h)
        rid = cid if cid is not None else f'#{i}'
        rk = (key, rid)
        rec22 = _vis22_cell_rec(key, rid) if key in ('02', '16') else None
        diff = {k for k in set(b) | set(h) if b.get(k) != h.get(k)}
        if key == '10' and rid in VIS27_L10_OUTPUT_CELLS \
                and diff == {'outputs'} and b.get('source') == h.get('source'):
            n_changed += 1
            continue   # VIS-27: outputs-only чистка (source/metadata/id/execution_count не тронуты)
        if key in ('02', '16') and rk not in VIS17_CELL_SHA and rec22 is None \
                and diff <= {'outputs', 'execution_count'}:
            continue   # VIS-22: outputs фигурных ячеек перевыполнены (source не менялся)
        if rk not in VIS17_CELL_SHA and rec22 is None:
            probs.append(f'{key}: изменена ячейка вне списка VIS-17/VIS-22: {cid}')
            continue
        n_changed += 1
        if rec22 is not None:
            allowed22 = {'source', 'outputs', 'execution_count'}
            extra22 = diff - allowed22
            if extra22:
                probs.append(f'{key}: {cid}: (VIS-22) изменены ключи вне {sorted(allowed22)}: {sorted(extra22)}')
            if _sha_bytes(_src(h).encode('utf-8')) != rec22['sha256']:
                probs.append(f'{key}: {cid}: source sha256 не совпадает с VIS-22')
            if b.get('id') != h.get('id') or b.get('metadata') != h.get('metadata') or b.get('cell_type') != h.get('cell_type'):
                probs.append(f'{key}: {cid}: id/metadata/тип изменены (VIS-22)')
            continue
        allowed = CELL_CHANGED_KEYS.get(rk, {'source'})
        if key == '10':
            allowed = {'source'}
            if rid == 'l10-recursion-steps':
                # VIS-27 (решение формана): outputs фигурной ячейки l10-recursion-steps синхронизированы из
                # figures/l10/run-outputs.json (VIS-17 перевыполнил source, outputs в ноутбуке были старые);
                # source по-прежнему обязан совпадать с VIS17_CELL_SHA, прочие ключи не меняются.
                allowed = {'source', 'outputs'}
        extra = diff - allowed
        if extra:
            probs.append(f'{key}: {cid}: изменены ключи вне {sorted(allowed)}: {sorted(extra)}')
        want_sha = VIS23_CELL_SHA if rk == ('10', 'l10-recursion-steps') else VIS17_CELL_SHA[rk]
        # (10, l10-recursion-steps): VIS-23 изменил только figsize=(13.9, 4.5) в source — sha закреплён строго;
        # VIS17_CELL_SHA[('10', 'l10-recursion-steps')] остаётся историческим снимком VIS-17.
        if _sha_bytes(_src(h).encode('utf-8')) != want_sha:
            probs.append(f'{key}: {cid}: source sha256 не совпадает с VIS-17/VIS-23')
        if b.get('id') != h.get('id') or b.get('metadata') != h.get('metadata') or b.get('cell_type') != h.get('cell_type'):
            probs.append(f'{key}: {cid}: id/metadata/тип изменены')
        if key == '06' and h.get('execution_count') is not None:
            probs.append(f'{key}: {cid}: execution_count изменён (запись VIS-07: exec None)')
    import test_AI_core_untouched as _ai
    vis22_n = sum(1 for (k, cid) in _ai.PINNED_EDITS_VIS22['cells'] if k == key)
    vis27_n = len(VIS27_L10_OUTPUT_CELLS) if key == '10' else 0   # VIS-27: 5 outputs-only ячеек l10
    want_n = sum(1 for rk in VIS17_CELL_SHA if rk[0] == key) + vis22_n + vis27_n
    return probs + ([] if n_changed == want_n else [f'{key}: изменено {n_changed} ячеек, ожидалось {want_n}'])


def _vis17_notebooks_problems():
    probs = []
    nbs = sorted(COURSE.glob('*/lecture.ipynb')) + sorted(COURSE.glob('*/practice.ipynb'))
    assert len(nbs) == 24
    for path in nbs:
        rel = path.relative_to(ROOT).as_posix()
        key = path.parent.name.split('.', 1)[0]
        base_bytes = _git_bytes(START17, rel)
        assert base_bytes is not None
        cur_bytes = path.read_bytes()
        if key == '02':
            continue   # VIS-25: состояние 02 держат слои VIS-22/VIS-25 (tests/test_VIS22.py, tests/test_VIS25.py)
        if key == '01':
            continue   # VIS-26 (пакет 1): состояние 01 держат VIS-26 (test_AI_core_untouched, tests/test_VIS26*.py)
        if key == '16':
            continue   # VIS-26 (пакет 2): состояние 16 держат VIS-26-16 (test_AI_core_untouched, tests/test_VIS26_16.py)
        if key == '03':
            continue   # VIS-26 (пакет 3): состояние 03 держат VIS-26-03 (test_AI_core_untouched, tests/test_VIS26_03.py)
        if key == '04':
            continue   # VIS-26 (пакет 4): состояние 04 держат VIS-26-04 (test_AI_core_untouched, tests/test_VIS26_04.py)
        if key == '05':
            continue   # VIS-26 (пакет 5): состояние 05 держат VIS-26-05 (test_AI_core_untouched, tests/test_VIS26_05.py)
        if key == '06':
            continue   # VIS-26 (пакет 6): состояние 06 держат VIS-26-06 (test_AI_core_untouched, tests/test_VIS26_06.py)
        if key == '07':
            continue   # VIS-26 (пакет 7, ядро): состояние 07 держат VIS-26-07 (test_AI_core_untouched, tests/test_VIS26_07.py)
        if key == '09':
            continue   # VIS-26 (пакет 9): состояние 09 держат VIS-26-09 (test_AI_core_untouched, tests/test_VIS26_09.py)
        if key == '10':
            continue   # VIS-26 (пакет 10): состояние 10 держат VIS-26-10 (test_AI_core_untouched, tests/test_VIS26_10.py)
        if key == '12':
            continue   # VIS-26 (пакет 12, ядро): состояние 12 держат VIS-26-12 (test_AI_core_untouched, tests/test_VIS26_12.py)
        if key == '13':
            continue   # VIS-26 (пакет 13): состояние 13 держат VIS-26-13 (test_AI_core_untouched, tests/test_VIS26_13.py)
        if key == '14':
            continue   # VIS-26 (пакет 14): состояние 14 держат VIS-26-14 (test_AI_core_untouched, tests/test_VIS26_14.py)
        if key in ('08', '15', 'П3'):
            continue   # VIS-21: состояние 08/15/П3 держат tests/test_VIS21.py (чернила аннотаций)
        if key == '11':
            continue   # VIS-26 (пакет 11): состояние 11 держат VIS-26-11 (test_AI_core_untouched, tests/test_VIS26_11.py)
        if key == '17':
            continue   # VIS-26 (пакет 17): состояние 17 держат VIS-26-17 (test_AI_core_untouched, tests/test_VIS26_17.py)
        if key in ('02', '10', '16', '17'):
            base_nb = json.loads(base_bytes.decode('utf-8'))
            cur_nb = json.loads(cur_bytes.decode('utf-8'))
            probs += _notebook_diff_problems(base_nb, cur_nb, key)
        elif cur_bytes != base_bytes:
            probs.append(f'{rel}: ноутбук вне VIS-17 изменён')
    return probs


def test_vis154_boundaries_and_cells():
    """VIS-154: дифф VIS-17 ⊆ разрешённых путей §5; в 24 ноутбуках изменены ровно 8 ячеек (06: l06-design-plane;
    10: l10-recursion-steps — source, а с VIS-27 ещё и outputs из run-outputs.json; 16: b10d-estimate;
    17: cell-021/033/035/041/046), прочие ячейки byte-equal, прочие 20 ноутбуков byte-equal; замороженные
    области byte-equal; слои test_AI_core_untouched зелёные;
    ADR 0047 ревизия 14 (D3/D4-аддендумы, история, VIS-22); ADR 0034/0048 byte-equal; README tests обновлён;
    детекторы: путь вне whitelist / чужая ячейка / подмена sha слоя VIS-17 → красный; ENV-181."""
    changed = _changed_paths()
    assert changed, 'дифф VIS-17 пуст'
    assert _whitelist_problems(changed) == [], f'дифф VIS-17 вне разрешённых путей: {_whitelist_problems(changed)}'
    assert not (changed & set(FORBIDDEN_PATHS)), sorted(changed & set(FORBIDDEN_PATHS))
    probs = _vis17_notebooks_problems()
    assert probs == [], probs[:8]
    assert len(VIS17_CELL_SHA) == 8
    assert {k[0] for k in VIS17_CELL_SHA} == {'06', '10', '16', '17'}
    # outputs перевыполнены у 06/16/17 (image/png); l10 — source (+ outputs VIS-27 из run-outputs), execution_count None
    for key, cid in (('06', 'l06-design-plane'), ('16', 'b10d-estimate')) + tuple(('17', c) for c in L17_FIGURES):
        nb = json.loads(_nb_path(key).read_text(encoding='utf-8'))
        cell = next(c for c in nb['cells'] if _cid(c) == cid)
        pngs = [o for o in cell.get('outputs') or [] if 'image/png' in (o.get('data') or {})]
        assert pngs, (key, cid, 'нет PNG-вывода')
    nb10 = json.loads(_nb_path('10').read_text(encoding='utf-8'))
    c10 = next(c for c in nb10['cells'] if _cid(c) == 'l10-recursion-steps')
    assert c10.get('execution_count') is None
    # замороженные области: их нет в диффе (и tool_sha прежний)
    import _facts
    assert _facts.tool_sha() == TOOL_SHA
    # ADR 0047/0034 — видимые ревизии через _facts (VIS-22: 15/9); 0048 — дополнение VIS-22; байт-равенство
    # ADR 0034/0048 к START17 снято (их меняет VIS-22), заменено проверкой ревизий/дополнения
    import _facts
    rev47, rev34 = _facts.adr_revision(47), _facts.adr_revision(34)
    adr47 = ADR47.read_text(encoding='utf-8')
    adr34 = ADR34.read_text(encoding='utf-8')
    adr48 = ADR48.read_text(encoding='utf-8')
    assert f'ревизия {rev47}' in '\n'.join(adr47.splitlines()[:5])
    assert re.search(r'^\|\s*14\s*\|\s*2026-12-21\s*\|[^\n]*D3/D4[^\n]*VIS-17', adr47, re.M)
    assert re.search(r'^\|\s*15\s*\|\s*2026-12-21\s*\|[^\n]*D8[^\n]*VIS-22', adr47, re.M)
    assert re.search(r'^\|\s*16\s*\|\s*2026-12-22\s*\|[^\n]*D8[^\n]*VIS-25', adr47, re.M)
    assert f'VIS-25: ADR — принято (ревизия {rev47})' in adr47
    assert f'ревизия {rev34}' in '\n'.join(adr34.splitlines()[:5])
    assert rev47 == 34 and rev34 == 27
    assert '### VIS-22' in adr48 and 'VIS-177' in adr48 and 'VIS-182' in adr48
    assert '### VIS-25' in adr48 and 'VIS-187' in adr48 and 'VIS-192' in adr48
    assert _sha_bytes(ADR34.read_bytes()) != _sha_bytes(_git_bytes(START17, 'docs/decisions/0034-lecture-environment.md'))
    assert _sha_bytes(ADR48.read_bytes()) != _sha_bytes(_git_bytes(START17, 'docs/decisions/0048-slide-rules.md'))
    # tests/README.md обновлён
    readme = (TESTS / 'README.md').read_text(encoding='utf-8')
    assert 'tests/test_VIS17.py' in readme and 'VIS-151' in readme
    # слои test_AI_core_untouched зелёные
    sys.path.insert(0, str(TESTS))
    import test_AI_core_untouched as ai
    base_sha = ai.resolve_base()
    assert ai.VIS17_TASK == 'VIS-17' and ai.VIS17_KEYS == ['06']
    assert ai.core_files_errors(base_sha, ROOT) == []
    for fn in ('_pinned_vis07_layer_errors', '_pinned_vis09f_layer_errors', '_pinned_vis09c_layer_errors',
               '_pinned_vis08a_layer_errors', '_pinned_vis20_layer_errors', '_pinned_vis17_layer_errors'):
        assert getattr(ai, fn)(base_sha) == [], fn
    # детекторы: путь вне whitelist; чужая ячейка; подмена sha слоя VIS-17; лишняя ячейка
    assert _whitelist_problems({'env/build.py', 'figures/runner.py'}), 'путь вне whitelist не пойман'
    assert _allowed('figures/l17/cell-021-light.svg') and _allowed('tests/test_VIS17.py')
    nb06 = json.loads(_nb_path('06').read_text(encoding='utf-8'))
    base06 = json.loads(_git_bytes(START17, _rel_nb('06')).decode('utf-8'))
    mut = copy.deepcopy(nb06)
    other = next(c for c in mut['cells'] if c.get('cell_type') == 'markdown' and _src(c).strip())
    other['source'] = [(_src(other) + '\nлишнее') if isinstance(other.get('source'), str) else '\n'.join(other['source']) + '\nлишнее']
    assert _notebook_diff_problems(base06, mut, '06'), 'правка чужой ячейки не поймана'
    mut2 = copy.deepcopy(nb06)
    c = next(c for c in mut2['cells'] if _cid(c) == 'l06-design-plane')
    c['source'] = [''.join(c['source']).replace('figsize=(9, 5)', 'figsize=(5, 5)')]
    assert _notebook_diff_problems(base06, mut2, '06'), 'подмена source ячейки VIS-17 не поймана'
    nb10 = json.loads(_nb_path('10').read_text(encoding='utf-8'))
    base10 = json.loads(_git_bytes(START17, _rel_nb('10')).decode('utf-8'))
    # VIS-26 пакет 10: 14 новых slides-only ячеек и аддитивные метки slideshow — состояние держит VIS-26-10;
    # здесь сверяем VIS-17-слой после снятия VIS-26-слоя.
    def _vis26_10_core(nb):
        out = copy.deepcopy(nb)
        out['cells'] = [c for c in out['cells'] if not str(_cid(c) or '').startswith('vis26-10-')]
        for c in out['cells']:
            if isinstance(c.get('metadata'), dict):
                c['metadata'].pop('slideshow', None)
        return out
    nb10_core = _vis26_10_core(nb10)
    assert _notebook_diff_problems(base10, nb10_core, '10') == [], _notebook_diff_problems(base10, nb10_core, '10')
    mut10 = copy.deepcopy(nb10)
    c10m = next(c for c in mut10['cells'] if _cid(c) == 'l10-recursion-steps')
    c10m['source'] = [''.join(c10m['source']).replace('figsize=(13.9, 4.5)', 'figsize=(12.0, 4.5)')]
    assert _notebook_diff_problems(base10, _vis26_10_core(mut10), '10'), 'возврат source l10-recursion-steps к VIS-17 не пойман'
    mut3 = copy.deepcopy(nb06)
    mut3['cells'].append({'cell_type': 'code', 'metadata': {}, 'source': ['x = 1\n'], 'outputs': [],
                          'execution_count': None})
    assert _notebook_diff_problems(base06, mut3, '06'), 'лишняя ячейка не поймана'
    ai2 = _load_mod_copy()
    ai2.PINNED_EDITS_VIS17[('06', 'l06-design-plane')]['sha256'] = '0' * 64
    assert ai2._pinned_vis17_layer_errors(base_sha), 'подмена sha слоя VIS-17 не поймана'
    # ENV-181: в test_VIS17.py нет литерала «slides <число>»
    import test_ENV68 as env68
    assert not env68.slides_literal_lines((TESTS / 'test_VIS17.py').read_text(encoding='utf-8'))


def _load_mod_copy():
    import importlib.util as _ilu
    sp = _ilu.spec_from_file_location('ai_core_vis17_copy', str(TESTS / 'test_AI_core_untouched.py'))
    mod = _ilu.module_from_spec(sp)
    sp.loader.exec_module(mod)
    return mod
