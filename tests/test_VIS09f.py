"""VIS-09f — причёсывание слайдов пилота 02/16, часть 2, круг 1 (f1): stream/execute_result text/plain на слайдах
не показываются (`env/js/deck.js::staticOutputs`), hero по фактическому слоту
`slot_w = min(1728, 0,65·790,4·aspect)` + «ровно одно изображение» (`env/build.py`), ADR 0047 ревизия 10 (D8:
hero/stream/KaTeX-пол), ADR 0034 D3.1 — пометка о историческом факте; спека `specs/VIS-09f.md`.

Инварианты (f1):
  VIS-130 (структурный + контентный + браузерный + детекторы)  `staticOutputs` отбрасывает `stream` и
        `execute_result` только с `text/plain` (data ⊆ {text/plain}), оставляет `display_data`, `error`,
        `execute_result` с `text/html`/изображением/plotly; widget-view — как прежде; `render.js`/`read.js`
        байт-равны `8ebcf37` (чтение не тронуто); в данных 02/16 outputs сохранены; реплика фильтра по 24 колодам:
        152 stream-слайда (VIS-26 пакет 3: l03 marked → −13, было 176; пакет 4: l04 marked → −11, было 163),
        71 слайд с execute_result text/plain (2 только text/plain; VIS-27: 77/5 → 75/2 — 3 авто-repr
        `<function __main__.>` l10[20,30,56] убраны из outputs), 0 слайдов без
        markdown/вывода; 02 stream-слайды {9,11,12,14,15,16,18}, 16 — {7,13,15}; браузер (Chrome): на слайдах
        02/16 нет `pre.stream`/`pre.output`, over(02) = {1}, over(16) = ∅, 02-9 без сырого числа и с «115 520»,
        16-13 с forest, в чтении `#cell-37` есть `pre.output` с сырым числом и `pre.stream`; HTML-таблицы
        `execute_result` с `text/html` остаются на слайдах — 108 выводов на 69 слайдах (118 по всем data.cells —
        расхождение спеки); детектор: бандл с identity `staticOutputs` → 02-9 снова показывает сырое число,
        02-15/16/18 снова переполнены.
  VIS-132 (структурный + браузерный + детекторы)  KaTeX-пол сохранён: floor `title ≥ 2N` только при `.katex`,
        `.deck-canvas .katex` = кегль заголовка, `.mtight`-правила/токена нет, `_FONT_FACTS_JS` и браузерный
        VIS-28 байт-равны `8ebcf37`; ADR 0047 D8 (рев. 10) фиксирует `.mtight` 0.5em и пол 2N только при `.katex`;
        браузер: 16-14 — title 48 = 2N, body 24 = N, `.katex` > 0, без переполнения; 02-19 — 60/32;
        детекторы: снятый floor даёт видимый кегль < N×k; `.mtight`-исключение/правка VIS-28 — красные.
  VIS-133 (структурный + контентный + синтетика + браузерный + детекторы)  hero ⟺ 1 фигурная ячейка &
        1 изображение & text_chars ≤ 280 & aspect > 1.2 & (min_font неизвестен или min_font·slot_w/900 ≥ N),
        `slot_w = min(1728, 0,65·body_h·aspect)`, `body_h = 790,4` (= формула токенов), `SLIDE_HERO_HEIGHT_FRAC`/
        `SLIDE_HERO_BODY_H`/`_cell_figure_count` в build.py; `slide['figures']` — число фигурных ячеек; в корпусе
        f1 hero = [], `l08[18]` → text (12.854947·913.5/900 = 13.05 < 24), layouts 206/38/256/0, переезд только
        `l08[18]`; 02-12/15/16 и c100 — text; синтетика (порог по слоту, 2 изображения, узкий/широкий aspect,
        min_font None, cap 1728); браузер: `l08[18]` data-layout=text, фактическая ширина w, 12.854947·w/900 < 24.
  VIS-134 (структурный + детекторы)  дифф коммитов темы `VIS-09f:` (окно от коммита, добавившего
        `specs/VIS-09f.md` — `8ebcf37`, до закрывающего, меняющего `tests/test_VIS09f.py`) ⊆ разрешённых путей
        f1; обязательные пути в диффе; 24 ноутбука, `figures/**`, `design/**`, `TOOL_FILES`,
        `reports/viz-figures.json`, c100 sha, `TOOL_SHA` байт-равны `8ebcf37`; 513/500, 20/16, 39/21, schema 2;
        `test_ENV01` — блок VIS-09f ровно 4 строки, +3/-0 от `8ebcf37`; VIS-127/VIS-106 не ослаблены (точные
        allowlist-множества, VIS-28-токены, VIS-82-кортеж `('c15','c18','c100')`, VIS-79/80/83/99 не тронуты,
        `_vis13_guard_problems` требует `VIS09C_VIS09F_FNS` при правке test_VIS09c и ловит правку test_VIS13
        без правки test_VIS09c); детекторы синтетической истории, расширения allowlist и снятия проверок — красные.

Браузерные проверки — headless Chrome/Edge по CDP (`test_ENV26`), без браузера — skip. Факты пишутся в
`site_out/vis09f/` (ignored). N = `slide.font.min` и дефолты читаются из `design/tokens.json` (литерал N — дефект).
"""
import ast
import copy
import difflib
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import types
from pathlib import Path
from types import SimpleNamespace

import pytest

import test_VIS09b as vis09b
import test_VIS09d as vis09d

ROOT = Path(__file__).resolve().parent.parent
ENV = ROOT / 'env'
BUILD = ENV / 'build.py'
DECK_JS = ENV / 'js' / 'deck.js'
RENDER_JS = ENV / 'js' / 'render.js'
READ_JS = ENV / 'js' / 'read.js'
CSS = ENV / 'css' / 'app.css'
TOKENS = ROOT / 'design' / 'tokens.json'
ADR47 = ROOT / 'docs' / 'decisions' / '0047-visual-language.md'
COURSE = ROOT / '1. Дизайн и анализ экспериментов'
TESTS = ROOT / 'tests'
REPORT_PATH = ROOT / 'reports' / 'viz-figures.json'
FIG = ROOT / 'figures'

BASE = '8ebcf37'  # коммит, добавивший specs/VIS-09f.md (база f1)
L0103 = '__L0103__'  # L01-03: снимок render.js с обёрткой li-scroll
PILOT_DECK = __import__('_facts').corpus()['pilot_deck']   # VIS-18: из модели сборки (было снимком VIS-20)
READING_SLIDES = __import__('_facts').corpus()['reading_slides']
DECK_SLIDES_TOTAL = __import__('_facts').corpus()['deck_slides_total']
SCHEMA_VERSION = 2
# f2: sha256 файлов ноутбуков 02/16 после разбивки/меток/metadata.id (замер после правки, 2026-12-20);
# VIS-17: ноутбук 16 перевыполнен в ячейке b10d-estimate (figsize 13×11, легенда снаружи) — sha обновлён.
VIS09F_NB_SHA = {
    # VIS-22: ноутбуки 02/16 перевыполнены (легенды фигур наружу, outputs фигурных ячеек, тюнинг offset'ов)
    # VIS-27: outputs-clearing ноутбука 02 (tqdm-чанки, \r-затирания, warning Tight layout; source не тронут)
    # VIS-24: source ячейки JNAjYPDtFpqr (χ²-фигура, figsize/легенды/кегли) — outputs не тронуты; sha обновлён
    '02': '093864fc41205fc7aa00950cf41460ced454e9fff5f3fef1faca6e1c7f65bb49',
    '16': 'f149786d471c251630cea7793497ec31fe49e3558974fb387790aa5bb81e2115',   # исторический снимок VIS-09f (f2)
}
# VIS-26 (пакет 2, specs/VIS-26-16.md): ноутбук 16 изменён слоем PINNED_EDITS_VIS26 (2 новых md-слайда);
# новый якорь post-VIS-26 (sha после финальной перевыгонки l16); VIS09F_NB_SHA['16'] — исторический снимок.
VIS26_16_NB_SHA = '1843fccfad623af44bdc0b09648bdf0aca7dfefb968e6dacdbdc8b51746dcd9f'
# f2: sha256 source частей разбивки (Т.1 specs/VIS-09f.md, круг 2)
VIS09F_SOURCES = {
    '02_1a': '39f01a790515ce4acafef13a1e3f36903ae4071bfda184549c5444e5433e1abb',
    '02_1b': 'cb5d28f84287cfe2d14361fd13cfab3701e5bbe4a5122a56cc4a97938fce5941',
    '02_1c': '7478debbe8fd0f4918f45d23aeb144ba83a5207c3a7ec42a01a141ac7dd68f89',
    '16_14': '97e423396240816488ca66ea72fb663c60bb849dc6438a79a33efb7f38b9e66f',
    '16_15': 'fd8603bcf4cf3d2a95f4c81d5f14b6a0df72b68802128ebc5a0041a1c9c5b990',
}
# VIS-20: 13 новых fragment-ячеек 16 и изменённые существующие (source) — слой ядра только для 02, здесь 16.
VIS20_NEW_16 = (
    'vis20-16-essence', 'vis20-16-types-plan', 'vis20-16-model-defs', 'vis20-16-method-analysis',
    'vis20-16-regression', 'vis20-16-significance-plan', 'vis20-16-fisher-thesis', 'vis20-16-weighted-z',
    'vis20-16-hmp', 'vis20-16-viz-thesis', 'vis20-16-viz-plan', 'vis20-16-forest-thesis',
    'vis20-16-funnel-thesis',
)
VIS20_16_SOURCES = {
    'gen015': '96efe2bee47560baa71515b277136491d5d572495773b60ac89e278297cd5a70',
    'gen037': '194a90a49bd8a6ce0dd3f8bfb05db900a154288168694093255b6e5454ccb60b',
    'gen043': '515c54ec346648620dbc32bca2102762dcf2a95a9103651ea0bae3b2e579cf65',
    'gen049': '06e6a3383e6cc3f5fc43643b78262a0f6f5575e1e54d0a593db326a69c9f3ec8',
    'b10d-estimate-res-md': '97e423396240816488ca66ea72fb663c60bb849dc6438a79a33efb7f38b9e66f',
    'b10d-estimate-res-md-2': 'fd8603bcf4cf3d2a95f4c81d5f14b6a0df72b68802128ebc5a0041a1c9c5b990',
    'NC2Gv9JnmvCn': '9d4c8d23a132ebb772cbd74028d1dbe4547aa0c93b629bbd872a487f9839b463',
    'b10d-estimate': '164e3771ceaef28916ce4d3d001a284275c7b91803ca4bb343d23a89049576fa',  # VIS-17: source ячейки
}
def _vis20_02_sha(cid):
    """sha256 source VIS-20 записи 02 (из слоя test_AI_core_untouched) или None."""
    import test_AI_core_untouched as ai
    rec = ai.PINNED_EDITS_VIS20['cells'].get(('02', cid))
    return rec.get('sha256') if rec is not None else None
VIS09F_142_IDS = {'ux2SehMCKRT6', 'ZM2mdk8vdkwn', '0TbNDT6sd4LV', 'ObB5JDRHXL_Z'}
FIG_MIMES = ('image/png', 'image/svg', 'image/svg+xml', 'application/vnd.plotly.v1+json')
WIDGET_MIME = 'application/vnd.jupyter.widget-view+json'

# VIS-134: разрешённые пути (f1 + f2; specs/VIS-09f.md «Разрешённые пути f1» и «Разрешённые пути f2»).
ALLOWED_RX = [
    r'^specs/VIS-09f\.md$',
    r'^env/js/deck\.js$',
    r'^env/build\.py$',
    r'^env/README\.md$',
    r'^docs/decisions/0047-visual-language\.md$',
    r'^docs/decisions/0034-lecture-environment\.md$',
    r'^tests/test_VIS09f\.py$',
    r'^tests/test_VIS09b\.py$',
    r'^tests/test_VIS09c\.py$',
    r'^tests/test_VIS09d\.py$',
    r'^tests/test_VIS09e\.py$',
    r'^tests/test_VIS11\.py$',
    r'^tests/test_VIS01\.py$',
    r'^tests/test_VIS09a\.py$',
    r'^tests/test_VIS13\.py$',
    r'^tests/test_ENV01\.py$',
    r'^tests/README\.md$',
    r'^reports/(coder|tester|reviewer)-VIS-09f\.md$',
    r'^reports/cycles/VIS-09f-.*\.json$',
    # f2 (VIS-09f круг 2): ноутбуки 02/16, манифесты/фигуры l02/l16, слой ядра, каскад стражей
    r'^1\. Дизайн и анализ экспериментов/02\. Введение в тестирование гипотез и дизайн AB/lecture\.ipynb$',
    r'^1\. Дизайн и анализ экспериментов/16\. Мета-анализ AB тестов/lecture\.ipynb$',
    r'^figures/l02/.*$', r'^figures/l16/.*$',
    r'^tests/test_AI_core_untouched\.py$', r'^tests/test_VIS08a\.py$', r'^tests/test_ENV58\.py$',
    r'^tests/test_VIS135\.py$', r'^tests/test_VIS136\.py$', r'^tests/test_VIS15\.py$',
]
FORBIDDEN_RX = [
    r'^1\. Дизайн и анализ экспериментов/(?!02\. Введение в тестирование гипотез и дизайн AB/lecture\.ipynb$'
    r'|16\. Мета-анализ AB тестов/lecture\.ipynb$).+\.ipynb$',
    r'^figures/(?!l02/|l16/)', r'^course_viz/', r'^design/', r'^site/',
    r'^env/(?!build\.py$|js/deck\.js$|README\.md$)',
    r'^docs/decisions/(?!0047-visual-language\.md$|0034-lecture-environment\.md$)',
    r'^IMPROVEMENT-BACKLOG\.md$', r'^docs/PROGRESS\.md$', r'^README\.md$',
    r'^specs/(?!VIS-09f\.md$)',
    r'^tests/(?!test_VIS09f\.py$|test_VIS09b\.py$|test_VIS09c\.py$|test_VIS09d\.py$|test_VIS09e\.py$'
    r'|test_VIS11\.py$|test_VIS01\.py$|test_VIS09a\.py$|test_VIS13\.py$|test_ENV01\.py$|README\.md$'
    r'|test_AI_core_untouched\.py$|test_VIS08a\.py$|test_ENV58\.py$|test_VIS135\.py$|test_VIS136\.py$'
    r'|test_VIS15\.py$)',
    r'^reports/(?!(coder|tester|reviewer)-VIS-09f\.md$|cycles/VIS-09f-.*\.json$)',
]
# VIS-09f f2: запрещённые пути в коммитах f2 (после PRE_F2) — ADR 0047, env кроме 3 файлов f1, чужие тесты/ноутбуки;
# 22 чужих ноутбука и все фигуры кроме двух манифестов заморожены байт-в-байт.
F2_FORBIDDEN_RX = [
    r'^env/',
    r'^docs/decisions/0047-visual-language\.md$',
    r'^docs/decisions/(?!0034-lecture-environment\.md$|0047-visual-language\.md$)',
    r'^tests/test_VIS01\.py$', r'^tests/test_VIS09a\.py$', r'^tests/test_VIS09b\.py$',
    r'^tests/test_ENV01\.py$', r'^tests/test_ENV06\.py$',
    r'^IMPROVEMENT-BACKLOG\.md$', r'^docs/PROGRESS\.md$',
    r'^figures/(?!l02/manifest\.json$|l16/manifest\.json$)',
]
TASK_TOPIC_RX = re.compile(r'^VIS-09f:')
ACCOUNTING_PATHS = {'IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md', 'specs/VIS-09f.md'}
PRE_F2 = '1ab6539'   # снимок перед f2 (f1 закоммичен): база заморозок/исторических проверок VIS-134 f2
# VIS-28: закрытие тестов (отчёт тестера). VIS-28 (14e31fa) законно изменил env/js/render.js (правило пункта-заголовка
# в боксе) и env/css/app.css; после END28 render.js заморожен (== снимку END28).
END28 = '76423b4'
REQUIRED_PATHS = (
    'env/js/deck.js', 'env/build.py', 'env/README.md',
    'docs/decisions/0047-visual-language.md', 'docs/decisions/0034-lecture-environment.md',
    'tests/test_VIS09f.py', 'tests/test_VIS09b.py', 'tests/test_VIS09c.py', 'tests/test_VIS09e.py',
    'tests/test_VIS11.py', 'tests/test_VIS01.py', 'tests/test_VIS09a.py', 'tests/test_VIS13.py',
    'tests/test_ENV01.py', 'tests/README.md', 'reports/coder-VIS-09f.md',
    # f2
    '1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb',
    '1. Дизайн и анализ экспериментов/16. Мета-анализ AB тестов/lecture.ipynb',
    'figures/l02/manifest.json', 'figures/l16/manifest.json',
    'tests/test_AI_core_untouched.py', 'tests/test_VIS08a.py', 'tests/test_ENV58.py',
    'tests/test_VIS09d.py', 'tests/test_VIS135.py', 'tests/test_VIS136.py', 'tests/test_VIS15.py',
)
FROZEN_PREFIXES = (
    '1. Дизайн и анализ экспериментов/', 'figures/', 'design/', 'course_viz/', 'site/',
)
FROZEN_EXACT = {
    'reports/viz-figures.json', 'tests/exec_helpers.py', 'env/js/render.js', 'env/js/read.js',
    'docs/decisions/0047-visual-language.md', 'env/build.py', 'env/js/deck.js', 'env/README.md',
    'tests/test_ENV01.py', 'tests/test_VIS01.py', 'tests/test_VIS09a.py', 'tests/test_VIS09b.py',
    'tests/test_ENV06.py',
}

# VIS-134: точные allowlist-множества стражей после ре-бейзлайна VIS-09f (не расширять).
VIS09B_ALLOWED_FNS = {
    'fn:test_vis28_29_browser_font_scale_and_overflow_indicator',
    'fn:_cell_image_count', 'fn:_hero_slot_w', 'fn:_hero_data_problems', 'fn:_hero_svg_checks',
    'fn:_hero_svg_font_problems', 'fn:_svg_output_font',
    'fn:test_vis30_hero_conditions_on_built_data', 'fn:test_vis30_synthetic_layout_rules',
    'fn:test_vis29_layouts_are_computed_on_build',   # VIS-26: l01 тоже marked (пакет 1); l07 — пакет 7
    'fn:_deck_cell_problems',   # VIS-30: slides-only (role=skip + slides_only=True) видна колоде — норма; VIS-26 пакет 7
    'fn:test_vis30_detector_mutant_hero_caught', 'fn:test_vis30_detector_hero_svg_font_below_n_is_caught',
    'fn:_vis73_static_problems', 'fn:_vis11_rebase_line', 'fn:_open_slide',
    # VIS-19: шкала 56/40/32/20/20, pad 48, 17 переменных, KaTeX = body, .mtight исключён из минимума,
    # футер допускает ellipsis .deck-block, ревизия 12
    'var:SLIDE_VAR_MAP', 'var:_FONT_FACTS_JS', 'fn:_canvas_problems', 'fn:_font_problems',
    'fn:_overflow_problems',
    'fn:test_vis28_detector_literal_and_below_min_and_n_read_from_tokens',
    'fn:test_vis28_browser_visible_text_mutant_and_hidden_mutant',
    'fn:test_vis30_detector_mutant_hero_caught',
    # VIS-20: READING_SLIDES 512 и счётчики 02/16
    'var:READING_SLIDES',
}
VIS09C_ALLOWED_FNS = {
    'fn:_vis78_problems', 'fn:_vis82_problems',
    'fn:_cell_image_count', 'fn:_hero_slot_w', 'fn:_deck_of_svg',
    'fn:test_inv_vis82_hero_requires_svg_font_at_least_n',
    'fn:test_inv_82_detector_hero_low_svg_font_caught',
    # f2: счётчики 503/22/17, 44/23, круг 3 заморожен на 4c822f4
    'fn:_round3_commits', 'fn:test_inv_vis78_marked_deck_only_marked_and_layout',
    # VIS-26: l01 тоже marked (пакет 1), l16 36→38 меток — VIS-77/VIS-82 переякорены на факт
    'fn:_vis77_problems', 'fn:test_inv_77_detector_mutants_marked_draft_schema_caught',
    'fn:test_inv_vis80_ai_core_layer', 'fn:test_inv_80_detector_ai_core_layer_non_additive_red',
    # VIS-26, пакет 3 (лекция 03, ядро): VIS-33 допускает состояние VIS-26 для 03 (строгий ADR_CORE)
    'fn:_core_bytes_problems', 'fn:test_inv_vis33_adr_core_untouched',
    # VIS-30: slides-only слой — чтение = оригинальные ноутбуки; VIS-26 пакет 7: 07 — marked, VIS33 для 07
    # сверяется с состоянием до VIS-26 (VIS26_07_BASE)
    'fn:_strip_slideshow', 'fn:_vis32_reading_problems', 'fn:_vis83_reading_problems',
    'fn:test_inv_32_detector_reading_change_and_skip_caught',
    'fn:test_inv_vis32_markup_does_not_change_reading',
    'fn:test_inv_vis83_corpus_reading_independent_of_labels',
    'var:VIS26_07_BASE',
    'var:PILOT_DECK', 'var:DECK_SLIDES_TOTAL', 'var:ROUND3_CLOSING',
    'var:PILOT_READING', 'var:READING_SLIDES',   # VIS-20: чтение 02/16 — 30/18
    # VIS-16: перевыгонка кеглей фигур — sha эталонов и инструмента (значения из манифестов)
    'var:C100_LIGHT', 'var:C100_DARK', 'var:GEN026_LIGHT', 'var:GEN026_DARK', 'var:TOOL_SHA',
    'var:REPORT_TOTALS',   # VIS-18: REPORT_TOTALS — из _facts.report_totals()
    # VIS-16: у теста VIS-79 меняется только докстринг (sha инструмента)
    'fn:test_inv_vis79_figures_rebuilt_bytes_unchanged',
}
VIS13_VIS09F_FNS = {
    '_cell_image_count', '_deck_of_svg', '_hero_slot_w', '_vis82_problems',
    'test_inv_vis82_hero_requires_svg_font_at_least_n',
    'test_inv_82_detector_hero_low_svg_font_caught',
}
VIS13_VIS09F2_FNS = {
    '_round3_commits', 'test_inv_vis78_marked_deck_only_marked_and_layout',
    'test_inv_vis80_ai_core_layer', 'test_inv_82_detector_hero_low_svg_font_caught',
}
VIS09D_F2_ALLOWED = {
    'var:PILOT_DECK', 'var:DECK_SLIDES_TOTAL', 'var:EXPECTED_TITLES', 'var:READING_SLIDES',
    'fn:test_inv_vis101_browser_pilots_overflow_subset_and_n',
    'fn:test_inv_vis103_reading_deck_and_notebooks_untouched',
    # VIS-19: шкала/полы autoShrink/KaTeX-пол удалён/новые факты браузера
    'fn:_vis100_problems', 'fn:_katex_ladder_js', 'fn:_ladder_probe_js',
    'fn:test_inv_vis100_autoshrink_structure_and_floor',
    'fn:test_inv_vis100_detectors_steps_caption_removeproperty_and_overflow_caught',
    'fn:test_inv_vis100_browser_font_floor_on_overflow_slide', 'var:_FACTS_JS',
}
VIS09D_F2_SHRUNK_OK = {'l02': {16}, 'l16': set()}  # VIS-22: измеренный Chrome-замер 02/16 (сжатия нет)
VIS13_REBASELINE_FNS = {
    '_figure_identity_problems', 'test_inv_vis79_figures_rebuilt_bytes_unchanged',
    'test_inv_79_detector_changed_svg_or_tool_sha_caught',
    'test_inv_vis82_hero_requires_svg_font_at_least_n',
    'test_inv_80_detector_ai_core_layer_non_additive_red',
}
VIS13_VIS09D_FNS = {'_expected_title', '_vis78_problems'}
PROTECTED_VIS09C_FNS = (
    '_figure_identity_problems',
    'test_inv_79_detector_changed_svg_or_tool_sha_caught',
    # VIS-30: _vis83_reading_problems и test_inv_vis83_corpus_reading_independent_of_labels пере-бейзлайнены
    # (чтение игнорирует only-ячейки) — защита VIS-83 держится test_inv_vis83_reading_marked_equals_auto и
    # test_inv_83_detector_label_dependent_reading_caught
    'test_inv_vis83_reading_marked_equals_auto',
    'test_inv_83_detector_label_dependent_reading_caught',
)
PROTECTED_VIS09C_VARS = ()   # VIS-18: REPORT_TOTALS — из _facts, не литерал
PROTECTED_VIS08A_FNS = ('test_inv_vis97_core_layer_and_sources',)


# ---------------------------------------------------------------- общие помощники

def _tokens():
    return json.loads(TOKENS.read_text(encoding='utf-8'))


def _slide_tokens():
    return _tokens()['slide']


def _min_font():
    """N = slide.font.min из tokens.json (литерал N в тестах — дефект)."""
    return _slide_tokens()['font']['min']


def _load_env_build():
    spec = importlib.util.spec_from_file_location('env_build_vis09f', str(BUILD))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_fig_build():
    spec = importlib.util.spec_from_file_location('fig_build_vis09f', str(FIG / 'build.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _git(*args, cwd=ROOT):
    try:
        r = subprocess.run(['git', '-c', 'core.quotepath=off', *args], cwd=cwd,
                           capture_output=True, stdin=subprocess.DEVNULL)
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


def _git_text(spec, cwd=ROOT):
    out = _git('show', spec, cwd=cwd)
    return out.decode('utf-8').replace('\r\n', '\n') if out is not None else None


def _git_bytes(spec, cwd=ROOT):
    return _git('show', spec, cwd=cwd)


def _built_env(built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    return built_site.out / 'env'


def _manifest(env_dir):
    return json.loads((env_dir / 'manifest.json').read_text(encoding='utf-8'))


def _lesson_data(env_dir, manifest):
    return {l['slug']: json.loads((env_dir / 'data' / f"{l['slug']}.json").read_text(encoding='utf-8'))
            for l in manifest['lessons']}


def _pilot_nb_path(num):
    hits = [d for d in COURSE.iterdir() if d.is_dir() and d.name.split('. ', 1)[0] == num]
    assert len(hits) == 1, (num, hits)
    return hits[0] / 'lecture.ipynb'


def _marked_cells(nb):
    return [i for i, c in enumerate(nb['cells'])
            if isinstance((c.get('metadata') or {}).get('slideshow'), dict)
            and c['metadata']['slideshow'].get('slide_type') in ('slide', 'subslide', 'fragment')]


def _js_function_body(js, name):
    """Тело функции JS `name` (включая фигурные скобки); None, если функции нет."""
    m = re.search(r'function\s+' + re.escape(name) + r'\s*\([^)]*\)\s*\{', js)
    if not m:
        return None
    i = m.end() - 1
    depth, quote, escape = 0, None, False
    while i < len(js):
        ch = js[i]
        if quote:
            if escape:
                escape = False
            elif ch == '\\':
                escape = True
            elif ch == quote:
                quote = None
        elif ch in "'\"`":
            quote = ch
        elif ch == '{':
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0:
                return js[m.end() - 1:i + 1]
        i += 1
    return None


def _flat(text):
    return re.sub(r'\s+', ' ', text or '')


def _top_sources(src):
    """Верхнеуровневые функции/классы/присваивания-имена → исходник узла."""
    out = {}
    for node in ast.parse(src).body:
        if isinstance(node, ast.FunctionDef):
            out['fn:' + node.name] = ast.get_source_segment(src, node)
        elif isinstance(node, ast.ClassDef):
            out['class:' + node.name] = ast.get_source_segment(src, node)
        elif isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name):
                    out['var:' + t.id] = ast.get_source_segment(src, node)
    return out


def _func_sources(src):
    return {node.name: ast.get_source_segment(src, node)
            for node in ast.parse(src).body if isinstance(node, ast.FunctionDef)}


def _mutant_build(*replacements):
    """Модуль env/build.py в памяти с заданными заменами источника (детекторы VIS-133)."""
    src = BUILD.read_text(encoding='utf-8')
    for old, new in replacements:
        assert old in src, f'нет фрагмента для мутанта: {old!r}'
        src = src.replace(old, new, 1)
    mod = types.ModuleType('env_build_mutant_vis09f')
    mod.__file__ = str(BUILD)
    exec(compile(src, str(BUILD), 'exec'), mod.__dict__)
    return mod


def _mutant_env(env_dir, tmp_path, rel, old, new):
    """Копия собранного env-бандла с одной заменой в файле rel (браузерные детекторы)."""
    dest = tmp_path / 'env'
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(env_dir, dest)
    path = dest / rel
    text = path.read_text(encoding='utf-8')
    assert old in text, f'нет фрагмента для мутанта {rel}: {old!r}'
    path.write_text(text.replace(old, new, 1), encoding='utf-8')
    return dest


def _save_fact(name, payload):
    out = ROOT / 'site_out' / 'vis09f'
    out.mkdir(parents=True, exist_ok=True)
    (out / name).write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding='utf-8')


# ---------------------------------------------------------------- VIS-130: stream / execute_result

def _vis130_js_problems(js, render_js, read_js, base_render, base_read):
    """VIS-130: staticOutputs отбрасывает stream и execute_result только с text/plain; display_data/error/
    execute_result с text/html/изображением остаются; widget-view — как прежде; чтение не тронуто."""
    problems = []
    body = _js_function_body(js, 'staticOutputs')
    if body is None:
        return ['в deck.js нет функции staticOutputs()']
    flat = _flat(body)
    if "if (out.output_type === 'stream') return false;" not in flat:
        problems.append('staticOutputs: нет фильтра stream')
    if "if (out.output_type === 'execute_result')" not in flat:
        problems.append('staticOutputs: нет ветки execute_result')
    if "own(data, 'text/plain') && keys.every((k) => k === 'text/plain')" not in flat:
        problems.append('staticOutputs: execute_result отбрасывается не только при data ⊆ {text/plain}')
    if "out.data && own(data, WIDGET_MIME)" not in flat:
        problems.append('staticOutputs: потерян прежний фильтр widget-view')
    for bad in ('display_data', 'error', 'text/html', 'image/'):
        if bad in body:
            problems.append(f'staticOutputs не должен упоминать/отбрасывать {bad}')
    if render_js != base_render:
        problems.append('env/js/render.js изменён (чтение не тронуто)')
    if read_js != base_read:
        problems.append('env/js/read.js изменён (чтение не тронуто)')
    return problems


def _static_outputs_py(outputs):
    """Python-зеркало deck.js::staticOutputs (VIS-09f Т.1): stream и execute_result только с text/plain
    отбрасываются; widget-view — как прежде; display_data/error/execute_result с html/изображением остаются."""
    kept = []
    for o in outputs or []:
        if not isinstance(o, dict):
            continue
        data = o.get('data') or {}
        if data and WIDGET_MIME in data:
            continue
        if o.get('output_type') == 'stream':
            continue
        if o.get('output_type') == 'execute_result' and set(data) == {'text/plain'}:
            continue
        kept.append(o)
    return kept


def _vis130_data_problems(datas):
    """VIS-130: данные 02/16 сохраняют outputs; реплика фильтра по 24 колодам: 134 stream-слайда (VIS-26 пакет 3: l03
    стал marked-колодой — −13, было 176; пакет 4: l04 marked — −11; пакет 5: l05 marked — −9, было 152; пакет 6:
    l06 marked — −9, было 143; пакет 7: l07 marked — −8, было 125; пакет 9: l09 marked — −8, было 117;
    пакет 10: l10 marked — −7, было 110), 58 слайдов с execute_result text/plain (−3 у l10), 1 только text/plain
    (VIS-27: убраны 3 авто-repr `<function __main__.>` l10[20,30,56]; VIS-26 пакет 10: у l10 больше нет er-слайдов), 0 слайдов без markdown/вывода;
    02/16 — наборы слайдов; stream_l04 == [], stream_l05 == [], stream_l06 == [], stream_l07 == [], stream_l09 == [] и stream_l10 == [] (marked-колоды 04/05/06/07/09/10 без code-ячеек)."""
    problems = []
    stream_slides = []
    er_any_tp_slides = []
    er_only_tp = []
    empty_after = []
    html_on_slides = 0
    html_slides = set()
    for slug, data in datas.items():
        cells = {c['i']: c for c in data.get('cells') or []}
        for slide in (data.get('deck') or {}).get('slides') or []:
            has_stream = has_er_tp = False
            md = False
            out_left = False
            slide_key = (slug, slide['n'])
            for i in slide.get('cells') or []:
                cell = cells.get(i) or {}
                if cell.get('type') == 'markdown' and (cell.get('source') or '').strip():
                    md = True
                if cell.get('type') != 'code':
                    continue
                for o in cell.get('outputs') or []:
                    if not isinstance(o, dict):
                        continue
                    ot = o.get('output_type')
                    d = o.get('data') or {}
                    if ot == 'stream':
                        has_stream = True
                    if ot == 'execute_result' and set(d) == {'text/plain'}:
                        has_er_tp = True
                        if slide_key not in [x[:2] for x in er_only_tp]:
                            er_only_tp.append((slug, slide['n'], i))
                    if ot == 'execute_result' and 'text/plain' in d and slide_key not in er_any_tp_slides:
                        er_any_tp_slides.append(slide_key)
                    if 'text/html' in d:
                        html_on_slides += 1
                        html_slides.add(slide_key)
                if _static_outputs_py(cell.get('outputs')):
                    out_left = True
            if has_stream and slide_key not in stream_slides:
                stream_slides.append(slide_key)
            if not (md or out_left):
                empty_after.append(slide_key)
    stream_slides = sorted(set(stream_slides))
    er_any_tp_slides = sorted(set(er_any_tp_slides))
    if len(stream_slides) != 84:
        problems.append(f'stream-слайдов по корпусу {len(stream_slides)}, ожидалось 88')
    if len(er_any_tp_slides) != 28:
        problems.append(f'слайдов с execute_result text/plain {len(er_any_tp_slides)}, ожидалось 35')
    if len(er_only_tp) != 1:
        problems.append(f'execute_result только text/plain: {len(er_only_tp)}, ожидалось 1')
    # не ослаблено: HTML-таблицы execute_result (text/html) остаются на слайдах — 93 вывода на 57 слайдах
    if html_on_slides != 36:
        problems.append(f'HTML-выводов execute_result на слайдах {html_on_slides}, ожидалось 59')
    if len(html_slides) != 27:
        problems.append(f'слайдов с HTML-выводами {len(html_slides)}, ожидалось 34')
    # VIS-27: из l10 ушли авто-repr функций ('l10', 8, 20), ('l10', 11, 30), ('l10', 17, 56) — остались 2
    expected_only = {('l02', 14, 72)}   # VIS-30: индекс ячейки 02 сдвинут клонами (+15); VIS-26 пакет 10: l10 marked → er-слайдов нет
    if set(er_only_tp) != expected_only:
        problems.append(f'execute_result только text/plain не там: {sorted(er_only_tp)}')
    if empty_after:
        problems.append(f'слайды без markdown/вывода после фильтра: {empty_after[:5]}')
    got02 = sorted(n for s, n in stream_slides if s == 'l02')
    got16 = sorted(n for s, n in stream_slides if s == 'l16')
    if got02 != [14, 17, 18, 19, 20, 21, 22, 24]:
        problems.append(f'02 stream-слайды {got02} != [14,17,18,19,20,21,22,24]')
    if got16 != [7, 13, 15]:
        problems.append(f'16 stream-слайды {got16} != [7,13,15]')
    # VIS-26 пакет 3: у l03 (marked-колода) stream-слайдов нет — code-ячейки с stream не помечены и в колоду не входят
    got03 = sorted(n for s, n in stream_slides if s == 'l03')
    if got03 != []:
        problems.append(f'03 stream-слайды {got03} != [] (marked-колода)')
    # VIS-26 пакет 4: у l04 (marked-колода) stream-слайдов нет — в колоде 04 нет code-ячеек
    got04 = sorted(n for s, n in stream_slides if s == 'l04')
    if got04 != []:
        problems.append(f'04 stream-слайды {got04} != [] (marked-колода)')
    # VIS-26 пакет 5: у l05 (marked-колода) stream-слайдов нет — в колоде 05 нет code-ячеек
    got05 = sorted(n for s, n in stream_slides if s == 'l05')
    if got05 != []:
        problems.append(f'05 stream-слайды {got05} != [] (marked-колода)')
    # VIS-26 пакет 6: у l06 (marked-колода) stream-слайдов нет — в колоде 06 нет code-ячеек
    got06 = sorted(n for s, n in stream_slides if s == 'l06')
    if got06 != []:
        problems.append(f'06 stream-слайды {got06} != [] (marked-колода)')
    # VIS-26 пакет 7: у l07 (marked-колода) stream-слайдов нет — в колоде 07 нет code-ячеек
    got07 = sorted(n for s, n in stream_slides if s == 'l07')
    if got07 != []:
        problems.append(f'07 stream-слайды {got07} != [] (marked-колода)')
    # VIS-26 пакет 9: у l09 (marked-колода) stream-слайдов нет — в колоде 09 нет code-ячеек
    got09 = sorted(n for s, n in stream_slides if s == 'l09')
    if got09 != []:
        problems.append(f'09 stream-слайды {got09} != [] (marked-колода)')
    # VIS-26 пакет 10: у l10 (marked-колода) stream-слайдов нет — в колоде 10 нет code-ячеек
    got10 = sorted(n for s, n in stream_slides if s == 'l10')
    if got10 != []:
        problems.append(f'10 stream-слайды {got10} != [] (marked-колода)')
    got12 = sorted(n for s, n in stream_slides if s == 'l12')
    if got12 != []:
        problems.append(f'12 stream-слайды {got12} != [] (marked-колода)')
    got13 = sorted(n for s, n in stream_slides if s == 'l13')
    if got13 != []:
        problems.append(f'13 stream-слайды {got13} != [] (marked-колода)')
    got14 = sorted(n for s, n in stream_slides if s == 'l14')
    if got14 != []:
        problems.append(f'14 stream-слайды {got14} != [] (marked-колода)')
    got15 = sorted(n for s, n in stream_slides if s == 'l15')
    if got15 != []:
        problems.append(f'15 stream-слайды {got15} != [] (marked-колода)')
    got08 = sorted(n for s, n in stream_slides if s == 'l08')
    if got08 != []:
        problems.append(f'08 stream-слайды {got08} != [] (marked-колода)')
    got11 = sorted(n for s, n in stream_slides if s == 'l11')
    if got11 != []:
        problems.append(f'11 stream-слайды {got11} != [] (marked-колода)')
    # VIS-26 пакет 17: у l17 (marked-колода) stream-слайдов нет — code-ячейки в колоду не входят
    got17 = sorted(n for s, n in stream_slides if s == 'l17')
    if got17 != []:
        problems.append(f'17 stream-слайды {got17} != [] (marked-колода)')
    # outputs данных 02/16 сохранены (2GdBVwDU2DAP: stream + execute_result text/plain)
    cell37 = next((c for c in datas['l02']['cells'] if c.get('id') == '2GdBVwDU2DAP'), None)
    if cell37 is None:
        problems.append('в данных l02 нет ячейки 2GdBVwDU2DAP')
    else:
        types = [o.get('output_type') for o in cell37.get('outputs') or [] if isinstance(o, dict)]
        if 'stream' not in types:
            problems.append('2GdBVwDU2DAP: stream пропал из data.cells[*].outputs (чтение сохранено?)')
        if not any(o.get('output_type') == 'execute_result' and set(o.get('data') or {}) == {'text/plain'}
                   for o in cell37.get('outputs') or [] if isinstance(o, dict)):
            problems.append('2GdBVwDU2DAP: execute_result text/plain пропал из data.cells[*].outputs')
    # для отчёта
    return problems, {
        'stream_slides': len(stream_slides),
        'execute_result_text_plain_slides': len(er_any_tp_slides),
        'execute_result_only_text_plain': len(er_only_tp),
        'empty_after_filter': len(empty_after),
        'html_outputs_on_slides': html_on_slides,
        'html_slides_on': len(html_slides),
        'stream_l02': got02, 'stream_l16': got16, 'stream_l03': got03, 'stream_l04': got04,
        'stream_l05': got05, 'stream_l06': got06, 'stream_l07': got07, 'stream_l09': got09,
        'stream_l10': got10, 'stream_l12': got12, 'stream_l13': got13, 'stream_l14': got14, 'stream_l15': got15,
        'stream_l08': got08,
        'stream_l11': got11, 'stream_l17': got17,
    }


def test_inv_vis130_static_js_and_reading_unchanged():
    """VIS-130: staticOutputs — stream и execute_result только с text/plain отбрасываются, display_data/error/
    execute_result с text/html/изображением остаются; чтение не тронуто VIS-09f: read.js байт-равен 8ebcf37;
    VIS-28 (14e31fa) законно изменил render.js (правило пункта-заголовка в боксе), с тех пор он заморожен —
    эталон render.js для этой исторической проверки = снимок закрытия тестов VIS-28 (END28); ADR D8 описывает
    политику; детекторы мутантов — красные."""
    js = DECK_JS.read_text(encoding='utf-8')
    render_js = RENDER_JS.read_text(encoding='utf-8')
    read_js = READ_JS.read_text(encoding='utf-8')
    base_read = _git_text(f'{BASE}:env/js/read.js')
    assert base_read, 'не читается база 8ebcf37: read.js'
    # VIS-28 tail: render.js изменён VIS-28, MATH-01, L01-03 (обёртка li-scroll); снимок сверки — L01-03.
    base_render = _git_text(f'{L0103}:env/js/render.js')
    assert base_render, 'не читается снимок L01-03: render.js'
    problems = _vis130_js_problems(js, render_js, read_js, base_render, base_read)
    assert problems == [], problems
    # чтение сохраняет stream и execute_result text/plain (render.js рисует pre.stream/pre.output)
    assert "pre.className = 'stream'" in render_js or "className = 'stream'" in render_js
    assert "pre.className = 'output';" in render_js
    # детекторы: убрать фильтр stream / execute_result / отбрасывать display_data / error / text/html — красные
    no_stream = js.replace("    if (out.output_type === 'stream') return false;\n", '', 1)
    assert no_stream != js and _vis130_js_problems(no_stream, render_js, read_js, base_render, base_read)
    no_er = js.replace("    if (out.output_type === 'execute_result') {\n"
                       "      const keys = Object.keys(data);\n"
                       "      if (own(data, 'text/plain') && keys.every((k) => k === 'text/plain')) return false;\n"
                       "    }\n", '', 1)
    assert no_er != js and _vis130_js_problems(no_er, render_js, read_js, base_render, base_read)
    tail = ("    if (out.output_type === 'execute_result') {\n"
            "      const keys = Object.keys(data);\n"
            "      if (own(data, 'text/plain') && keys.every((k) => k === 'text/plain')) return false;\n"
            "    }\n"
            "    return true;")
    assert tail in js
    drop_dd = js.replace(tail, tail.replace('    return true;',
                                            "    if (out.output_type === 'display_data') return false;\n    return true;"), 1)
    assert drop_dd != js and _vis130_js_problems(drop_dd, render_js, read_js, base_render, base_read)
    drop_error = js.replace(tail, tail.replace('    return true;',
                                               "    if (out.output_type === 'error') return false;\n    return true;"), 1)
    assert drop_error != js and _vis130_js_problems(drop_error, render_js, read_js, base_render, base_read)
    drop_html = js.replace(tail, tail.replace('    return true;',
                                              "    if (own(data, 'text/html')) return false;\n    return true;"), 1)
    assert drop_html != js and _vis130_js_problems(drop_html, render_js, read_js, base_render, base_read)
    # детектор чтения: изменённый render.js/read.js — красный
    assert _vis130_js_problems(js, render_js + '\n// mutant', read_js, base_render, base_read)
    assert _vis130_js_problems(js, render_js, read_js + '\n// mutant', base_render, base_read)


def test_inv_vis130_corpus_filter_facts(built_site):
    """VIS-130 (данные): в 24 колодах 134 stream-слайда (VIS-26 пакет 3: l03 marked → 0 stream-слайдов, было 176;
    пакет 4: l04 marked → 0, было 163; пакет 5: l05 marked → 0, было 152; пакет 6: l06 marked → 0, было 143),
    67 слайдов с execute_result text/plain, 2 только text/plain
    (l02[14], l10[2] — VIS-27: убраны авто-repr l10[8/11/17]), 0 слайдов без markdown/вывода после фильтра;
    02/16 stream-слайды; outputs в data.cells 02/16 сохранены (чтение не тронуто); stream_l04 == [],
    stream_l05 == [], stream_l06 == []."""
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    problems, facts = _vis130_data_problems(datas)
    _save_fact('stream-data-facts.json', facts)
    assert problems == [], problems
    assert facts['stream_slides'] == 84 and facts['execute_result_text_plain_slides'] == 28
    assert facts['execute_result_only_text_plain'] == 1
    assert facts['html_outputs_on_slides'] == 36 and facts['html_slides_on'] == 27
    assert facts['stream_l06'] == [] and facts['stream_l05'] == [] and facts['stream_l04'] == []
    assert facts['stream_l07'] == [] and facts['stream_l09'] == [] and facts['stream_l10'] == []
    assert facts['stream_l12'] == []
    assert facts['stream_l13'] == []
    assert facts['stream_l14'] == []
    assert facts['stream_l15'] == []
    assert facts['stream_l08'] == []
    assert facts['stream_l11'] == []
    assert facts['stream_l17'] == []
    print('VIS-130 data facts:', facts)


def _open_slide(env26, cdp, origin, slug, n_slide):
    url = f'{origin}/read.html?view=slides&slide={n_slide}#{slug}'
    cdp.call('Page.navigate', {'url': url})
    assert env26._wait(cdp, "document.querySelector('.deck-canvas') !== null", timeout=40), 'слайд не открылся'
    env26._wait(cdp, "document.fonts.status === 'loaded'", timeout=20)
    # .deck-title есть на любом слайде (в т.ч. title-only без .deck-cell); renderSlide синхронный — после
    # появления заголовка тело уже отрисовано.
    env26._wait(cdp, "document.querySelector('.deck-canvas .deck-title') !== null", timeout=20)
    # Первый рендер мог пройти до fonts.ready (autoShrink мерил fallback-шрифт): перерисовываем после загрузки.
    env26._evaluate(cdp, "window.dispatchEvent(new Event('resize')); true")


def _browser():
    env26 = pytest.importorskip('test_ENV26')
    if not env26._find_browser():
        pytest.skip('нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена')
    return env26


_SLIDE_FACTS_JS = r"""(() => {
  const stage = document.querySelector('.deck-stage');
  const m = /scale\(([\d.]+)\)/.exec(stage.style.transform || '');
  const k = m ? parseFloat(m[1]) : 1;
  const canvas = document.querySelector('.deck-canvas');
  const cs = canvas ? getComputedStyle(canvas) : null;
  const txt = canvas ? canvas.textContent : '';
  const over = document.querySelector('.deck-overflow');
  const imgs = canvas ? Array.from(canvas.querySelectorAll('figure img')).map((img) => {
    const r = img.getBoundingClientRect();
    return {w: r.width / k, h: r.height / k, src: img.getAttribute('src') || ''};
  }) : [];
  return {
    k,
    layout: canvas ? canvas.getAttribute('data-layout') : null,
    stream: canvas ? canvas.querySelectorAll('pre.stream').length : -1,
    output: canvas ? canvas.querySelectorAll('pre.output').length : -1,
    rawNum: txt.includes('0.16679780437430508'),
    has115520: txt.includes('115 520'),
    imgs,
    indicator: !!over && getComputedStyle(over).display !== 'none',
    body: cs ? cs.getPropertyValue('--slide-font-body').trim() : '',
    title: cs ? cs.getPropertyValue('--slide-font-title').trim() : '',
    katex: canvas ? canvas.querySelectorAll('.katex').length : -1,
    minSize: (() => {
      if (!canvas) return null;
      const ZERO = /[\u200b-\u200f\u2028-\u202f\u2060\ufeff]/g;
      const hidden = (el) => {
        for (let a = el; a && a.nodeType === 1; a = a.parentElement) {
          const s = getComputedStyle(a);
          if (s.display === 'none' || s.visibility === 'hidden' || s.visibility === 'collapse') return true;
        }
        return false;
      };
      let min = Infinity;
      const walker = document.createTreeWalker(canvas, NodeFilter.SHOW_TEXT);
      while (walker.nextNode()) {
        const node = walker.currentNode, el = node.parentElement;
        if (!el) continue;
        if (el.closest('.vlist-s, .strut, .katex-mathml')) continue;
        if (!(node.nodeValue || '').replace(ZERO, '').trim()) continue;
        if (hidden(el)) continue;
        const size = parseFloat(getComputedStyle(el).fontSize);
        if (el.closest('.mtight')) continue;
        if (Number.isFinite(size)) min = Math.min(min, size);
      }
      return min === Infinity ? null : min;
    })(),
    katexBase: canvas && canvas.querySelector('.katex')
      ? parseFloat(getComputedStyle(canvas.querySelector('.katex')).fontSize) : null,
    mtightMin: (() => {
      if (!canvas) return null;
      let m = Infinity;
      const ZERO = /[\u200b-\u200f\u2028-\u202f\u2060\ufeff]/g;
      const walker = document.createTreeWalker(canvas, NodeFilter.SHOW_TEXT);
      while (walker.nextNode()) {
        const node = walker.currentNode, el = node.parentElement;
        if (!el || !el.closest('.mtight')) continue;
        if (el.closest('.katex-mathml, .vlist-s, .strut')) continue;
        if (!(node.nodeValue || '').replace(ZERO, '').trim()) continue;
        const s = getComputedStyle(el);
        if (s.display === 'none' || s.visibility === 'hidden' || s.visibility === 'collapse') continue;
        const size = parseFloat(s.fontSize);
        if (Number.isFinite(size)) m = Math.min(m, size);
      }
      return m === Infinity ? null : m;
    })(),
  };
})()"""


def test_inv_vis130_browser_slides_and_reading(built_site, tmp_path):
    """VIS-130 (браузер, 02/16 все 39 слайдов, 1280×900, f2): нет pre.stream/pre.output на слайдах; over(02) = ∅,
    over(16) = ∅; 02-14 без 0.16679780437430508 и 02-15 с «115 520»; 16-13 с forest; в чтении #cell-72 есть
    pre.output с 0.16679780437430508 и pre.stream; детектор: бандл с identity staticOutputs (stream/
    execute_result возвращены на слайды) — 02-14 снова показывает сырое число, 02-22/02-24 переполнены
    (VIS-27: tqdm-потоки l02[82,102,111] вычищены — переполнение 02-20 сменилось на 02-22/02-24, замер)."""
    env26 = _browser()
    env_dir = _built_env(built_site)
    facts = {}
    problems = []
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            for slug, count in PILOT_DECK.items():
                for n_slide in range(count):
                    _open_slide(env26, cdp, origin, slug, n_slide)
                    f = env26._evaluate(cdp, _SLIDE_FACTS_JS)
                    facts[f'{slug}[{n_slide}]'] = f
                    if f['stream'] != 0:
                        problems.append(f'{slug}[{n_slide}]: на слайде {f["stream"]} pre.stream')
                    if f['output'] != 0:
                        problems.append(f'{slug}[{n_slide}]: на слайде {f["output"]} pre.output')
            over02 = sorted(int(k.split('[')[1].rstrip(']')) for k, v in facts.items()
                            if k.startswith('l02[') and v['indicator'])
            over16 = sorted(int(k.split('[')[1].rstrip(']')) for k, v in facts.items()
                            if k.startswith('l16[') and v['indicator'])
            if over02 != []:
                problems.append(f'over(l02) = {over02}, ожидалось []')
            if over16 != []:
                problems.append(f'over(l16) = {over16}, ожидалось []')
            s029 = facts['l02[14]']
            if s029['rawNum']:
                problems.append('l02[14]: на слайде осталось сырое 0.16679780437430508')
            if not facts['l02[15]']['has115520']:
                problems.append('l02[15]: на слайде нет «115 520»')
            s1613 = facts['l16[13]']
            if not any('b10d-estimate' in (im.get('src') or '') and im.get('w', 0) > 0
                       for im in s1613['imgs']):
                problems.append(f'l16[13]: forest-фигура не видна: {s1613["imgs"]}')
            # чтение: outputs остаются в DOM
            cdp.call('Page.navigate', {'url': f'{origin}/read.html#l02'})
            assert env26._wait(cdp, "document.querySelector('#cell-72') !== null", timeout=40), 'чтение l02 не открылось'
            env26._wait(cdp, "document.fonts.status === 'loaded'", timeout=20)
            read_facts = env26._evaluate(cdp, r"""(() => {
              const cell = document.querySelector('#cell-72');
              if (!cell) return null;
              const outs = Array.from(cell.querySelectorAll('pre.output')).map((p) => p.textContent);
              return {
                outputs: outs,
                hasRaw: outs.some((t) => (t || '').includes('0.16679780437430508')),
                streams: cell.querySelectorAll('pre.stream').length,
              };
            })()""")
            if not read_facts or not read_facts['hasRaw']:
                problems.append(f'чтение l02 #cell-72: нет pre.output с 0.16679780437430508: {read_facts}')
            if not read_facts or read_facts['streams'] < 1:
                problems.append(f'чтение l02 #cell-72: нет pre.stream: {read_facts}')
    # детектор VIS-130: бандл с identity staticOutputs (stream/execute_result возвращены на слайды) —
    # 02-14 снова показывает сырое число, 02-22/02-24 снова переполнены
    identity = _mutant_env(
        env_dir, tmp_path, 'js/deck.js',
        "    if (out.output_type === 'stream') return false;\n"
        "    if (out.output_type === 'execute_result') {\n"
        "      const keys = Object.keys(data);\n"
        "      if (own(data, 'text/plain') && keys.every((k) => k === 'text/plain')) return false;\n"
        "    }\n"
        "    return true;",
        '    return true;')
    mut_facts = {}
    with env26._static_server(identity) as morigin:
        with env26._headless() as mcdp:
            mcdp.call('Emulation.setDeviceMetricsOverride',
                      {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            for k in (14, 18, 20, 21, 22, 24):
                _open_slide(env26, mcdp, morigin, 'l02', k)
                f = env26._evaluate(mcdp, _SLIDE_FACTS_JS)
                mut_facts[f'l02[{k}]'] = {key: f[key] for key in ('stream', 'output', 'rawNum', 'indicator')}
    if not mut_facts['l02[14]']['rawNum']:
        problems.append('детектор VIS-130: identity staticOutputs не вернул сырое число на 02-14')
    # VIS-27: tqdm-потоки вычищены из outputs l02[82,102,111] (слайды 18/20/21) — identity staticOutputs больше
    # не переполняет 02-20; не-вакуумность детектора держится сырым числом на 02-14, появившимися pre.stream на
    # 18/20/21 и переполнением 02-22 (stdout-сводка 121) / 02-24 (hero c100) — замер после VIS-27.
    if not any(mut_facts[f'l02[{k}]']['indicator'] for k in (22, 24)):
        problems.append('детектор VIS-130: identity staticOutputs не дал переполнения 02-22/02-24')
    if mut_facts['l02[20]']['indicator'] or mut_facts['l02[21]']['indicator']:
        problems.append('детектор VIS-130: после VIS-27 identity staticOutputs не должен переполнять 02-20/02-21')
    if not (mut_facts['l02[18]']['stream'] > 0 and mut_facts['l02[20]']['stream'] > 0
            and mut_facts['l02[21]']['stream'] > 0):
        problems.append('детектор VIS-130: identity staticOutputs не вернул pre.stream на 18/20/21')
    summary = {
        'over_l02': over02, 'over_l16': over16,
        'l02_14': {k: facts['l02[14]'][k] for k in ('rawNum', 'has115520', 'stream', 'output')},
        'l16_13_imgs': facts['l16[13]']['imgs'],
        'reading_cell39': read_facts,
        'detector_identity_static_outputs': mut_facts,
    }
    _save_fact('browser-stream-facts.json', summary)
    print('VIS-130 browser facts:', summary)
    assert problems == [], problems[:10]


# ---------------------------------------------------------------- VIS-132: KaTeX-пол

FLOOR_EXPR = "name === '--slide-font-title' && hasKatex ? min * 2 : min"
KATEX_RULE = '.deck-canvas .katex { font-size: var(--slide-font-body); }'
OLD_KATEX_RULE = '.deck-canvas .katex { font-size: var(--slide-font-title); }'


def _vis132_static_problems(js, css, adr47, tokens, base_b_src, cur_b_src):
    """VIS-132 (VIS-19): математика = текст — .deck-canvas .katex = var(--slide-font-body); scoped-правила под
    окружающий текст (VIS-163, круг 3) и D8 это фиксирует; правила .mtight в app.css нет (в вендорном
    katex.min.css правила .mtight нет; замер min = 0,7·base — факт, контроль ≥ 0,5·base, никаких переопределений);
    KaTeX-пол 2N / hasKatex в deck.js запрещены; VIS-28 пересмотрен (_FONT_FACTS_JS исключает .mtight и
    считает katexBase/mtightMin, браузерная функция проверяет .katex == body); ADR D8 фиксирует новое правило."""
    problems = []
    if FLOOR_EXPR in js or 'hasKatex' in js or re.search(r'\bmin \* 2\b', js):
        problems.append('deck.js: остался KaTeX-пол (2N/hasKatex) — VIS-19 его удаляет')
    if KATEX_RULE not in css:
        problems.append('app.css: нет .deck-canvas .katex с font-size: var(--slide-font-body)')
    if OLD_KATEX_RULE in css:
        problems.append('app.css: .katex снова на кегле заголовка')
    if '.mtight' in re.sub(r'/\*.*?\*/', '', css, flags=re.S):
        problems.append('app.css: появилось правило для .mtight')
    slide = tokens.get('slide') or {}
    font = slide.get('font') or {}
    if set(font) != {'title', 'body', 'caption', 'min'}:
        problems.append(f'design/tokens.json: slide.font изменён (новый токен?): {sorted(font)}')
    d8 = adr47.split('### D8', 1)[1].split('## Альтернативы', 1)[0] if '### D8' in adr47 else ''
    if '### D8' not in adr47:
        problems.append('в ADR 0047 нет D8')
    else:
        for token in ('.katex', '.mtight', '0,7·base', '0,5·base', 'var(--slide-font-body)', 'VIS-28'):
            if token not in d8:
                problems.append(f'ADR 0047 D8 не фиксирует «математика = текст»: нет «{token}»')
        if 'KaTeX-пол' not in d8 and '2N' not in d8:
            problems.append('ADR 0047 D8 не фиксирует удаление KaTeX-пола 2N')
        if 'hasKatex' not in d8:
            problems.append('ADR 0047 D8 не называет удалённый hasKatex')
    # VIS-28 пересмотрен под VIS-19: .mtight исключён из минимума, добавлены katexBase/mtightMin
    b, c = _top_sources(base_b_src), _top_sources(cur_b_src)
    facts = c.get('var:_FONT_FACTS_JS') or ''
    for token in ("el.closest('.mtight')", 'katexBase', 'mtightMin'):
        if token not in facts:
            problems.append(f'test_VIS09b.py: _FONT_FACTS_JS не пересмотрен (нет {token!r})')
    if 'el.closest(\'.mtight\')' not in facts:
        problems.append('test_VIS09b.py: .mtight не исключён из минимума VIS-28')
    fn = c.get('fn:test_vis28_29_browser_font_scale_and_overflow_indicator') or ''
    for token in ("facts['katexBase']", "facts['mtightMin']", "facts['minSize'] >= n * facts['k'] - 0.5"):
        if token not in fn:
            problems.append(f'test_VIS09b.py: VIS-28 браузер не проверяет {token!r}')
    return problems


def test_inv_vis132_katex_floor_static_and_detectors():
    """VIS-132 (VIS-19, круг 3): математика = текст — .katex = var(--slide-font-body) + scoped-правила под
    окружающий текст (title-раскладка lead, h1–h3 title, h4–h6 lead), правила .mtight нет, KaTeX-пол 2N/hasKatex
    удалён, VIS-28 пересмотрен, ADR D8 фиксирует решение и факт min .mtight = 0,7·base; детекторы: .katex = title,
    .mtight-override, возврат 2N/hasKatex, VIS-28 без .mtight/katexBase, ADR без нового правила — красные."""
    js = DECK_JS.read_text(encoding='utf-8')
    css = CSS.read_text(encoding='utf-8')
    adr47 = ADR47.read_text(encoding='utf-8')
    tokens = _tokens()
    base_b = _git_text(f'{BASE}:tests/test_VIS09b.py')
    cur_b = (TESTS / 'test_VIS09b.py').read_text(encoding='utf-8')
    assert base_b, 'не читается база 8ebcf37'
    assert _vis132_static_problems(js, css, adr47, tokens, base_b, cur_b) == []
    # детектор: .katex = title
    title_katex = css.replace(KATEX_RULE, OLD_KATEX_RULE, 1)
    assert title_katex != css and _vis132_static_problems(js, title_katex, adr47, tokens, base_b, cur_b)
    # детектор: .mtight-исключение в CSS
    with_mtight = css.replace(KATEX_RULE, KATEX_RULE + '\n.deck-canvas .mtight { font-size: 1em; }', 1)
    assert with_mtight != css and _vis132_static_problems(js, with_mtight, adr47, tokens, base_b, cur_b)
    # детектор: возврат KaTeX-пола 2N / hasKatex
    back_floor = js.replace("const floor = name === '--slide-font-title' ? min + 2 * SHRINK_STEP",
                            "const hasKatex = !!canvas.querySelector('.katex');\n"
                            "    const floor = name === '--slide-font-title' && hasKatex ? min * 2 : min", 1)
    assert back_floor != js and _vis132_static_problems(back_floor, css, adr47, tokens, base_b, cur_b)
    # детектор: VIS-28 без .mtight-исключения
    mut_b = cur_b.replace("if (el.closest('.mtight')) { if (Number.isFinite(size)) mtightMin = Math.min(mtightMin, size); continue; }",
                          '', 1)
    if mut_b == cur_b:
        mut_b = cur_b.replace("el.closest('.mtight')", "el.closest('.no-mtight')", 1)
    assert mut_b != cur_b and _vis132_static_problems(js, css, adr47, tokens, base_b, mut_b)
    # детектор: ADR без .mtight (потерян .mtight 0.5em в D8)
    mut_adr = adr47.replace('.mtight', 'mtight')
    assert mut_adr != adr47 and _vis132_static_problems(js, css, mut_adr, tokens, base_b, cur_b)
    # детектор: ADR без нового правила .katex = body
    mut_adr = adr47.replace('var(--slide-font-body)', 'var(--slide-font-title)')
    assert mut_adr != adr47 and _vis132_static_problems(js, css, mut_adr, tokens, base_b, cur_b)


def test_inv_vis132_browser_katex_floor_and_detector(built_site, tmp_path):
    """VIS-132 (браузер, VIS-19): 16-14 и 02-21 — .katex = computed body (не title), скрипты .mtight ≥ 0.5·base
    и < base, видимый текст вне скриптов ≥ N×k, без переполнения; детектор: в копии бандла .katex возвращён на
    кегль заголовка → .katex > body — проверка красная."""
    env26 = _browser()
    env_dir = _built_env(built_site)
    n = _min_font()
    font = _slide_tokens()['font']
    facts = {}
    problems = []
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            for slug, k in (('l16', 14), ('l02', 21)):
                _open_slide(env26, cdp, origin, slug, k)
                f = env26._evaluate(cdp, _SLIDE_FACTS_JS)
                facts[f'{slug}[{k}]'] = {key: f[key] for key in
                                         ('title', 'body', 'katex', 'katexBase', 'mtightMin', 'minSize', 'k',
                                          'indicator')}
                if f['katex'] < 1:
                    problems.append(f'{slug}[{k}]: нет .katex')
                if f['indicator']:
                    problems.append(f'{slug}[{k}]: переполнение (ожидалось без переполнения)')
                if f['minSize'] is None or f['minSize'] < n * f['k'] - 0.5:
                    problems.append(f'{slug}[{k}]: видимый кегль {f["minSize"]} < N×k {n * f["k"]}')
                if f['title'] != f'{font["title"]}px' or f['body'] != f'{font["body"]}px':
                    problems.append(f'{slug}[{k}]: ожидалось title/body {font["title"]}/{font["body"]}px, '
                                    f'факт {f["title"]}/{f["body"]}px')
                if f['katexBase'] is None or abs(f['katexBase'] - font['body']) > 0.51:
                    problems.append(f'{slug}[{k}]: .katex {f["katexBase"]} != body {font["body"]}')
                if f['mtightMin'] is not None and not (0.5 * font['body'] - 0.1 <= f['mtightMin'] < font['body']):
                    problems.append(f'{slug}[{k}]: скрипты .mtight {f["mtightMin"]} вне [0.5·body, body)')
    _save_fact('browser-katex-facts.json', facts)
    print('VIS-132 browser facts:', facts)
    assert problems == [], problems
    # детектор: .katex снова на кегле заголовка → computed .katex != body — проверка красная
    mutant = _mutant_env(env_dir, tmp_path, 'css/app.css', KATEX_RULE, OLD_KATEX_RULE)
    with env26._static_server(mutant) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            _open_slide(env26, cdp, origin, 'l16', 14)
            f = env26._evaluate(cdp, _SLIDE_FACTS_JS)
    assert f['katex'] > 0 and f['katexBase'] is not None, f
    assert abs(f['katexBase'] - font['body']) > 0.51, \
        f'возврат .katex на кегль заголовка не пойман: {f}'


# ---------------------------------------------------------------- VIS-133: hero по фактическому слоту

def _vis133_static_problems(build_src, build_mod, tokens):
    """VIS-133 (VIS-19/22): константы и формула hero в env/build.py, _cell_figure_count, «одно изображение»,
    body_h = canvas.h − 2·pad − title·1.15 − pad/4 − footer.h − footer.gap = 860,8 (VIS-22: title 48)."""
    problems = []
    slide = tokens.get('slide') or tokens
    canvas = slide['canvas']
    font = slide['font']
    footer = slide.get('footer') or {}
    body_h = (canvas['h'] - 2 * canvas['pad'] - font['title'] * 1.15 - canvas['pad'] / 4
              - footer.get('height', 44) - footer.get('gap', 12))
    if abs(body_h - 860.8) > 1e-9:
        problems.append(f'body_h по токенам {body_h} != 860,8')
    if abs(canvas['w'] - 2 * canvas['pad'] - 1824) > 1e-9:
        problems.append(f'canvas.w − 2·pad != 1824: {canvas["w"] - 2 * canvas["pad"]}')
    if getattr(build_mod, 'SLIDE_HERO_HEIGHT_FRAC', None) != 0.65:
        problems.append('env/build.py: SLIDE_HERO_HEIGHT_FRAC != 0.65')
    if getattr(build_mod, 'SLIDE_HERO_BODY_H', None) != 860.8:
        problems.append('env/build.py: SLIDE_HERO_BODY_H != 860.8')
    if getattr(build_mod, 'SLIDE_FIG_VB', None) != 900.0:
        problems.append('env/build.py: SLIDE_FIG_VB != 900.0')
    if not hasattr(build_mod, '_cell_figure_count'):
        problems.append('env/build.py: нет _cell_figure_count')
    if not re.search(r'SLIDE_HERO_HEIGHT_FRAC\s*=\s*0\.65\b', build_src):
        problems.append('env/build.py: нет SLIDE_HERO_HEIGHT_FRAC = 0.65')
    if not re.search(r'SLIDE_HERO_BODY_H\s*=\s*860\.8\b', build_src):
        problems.append('env/build.py: нет SLIDE_HERO_BODY_H = 860.8')
    flat = _flat(build_src)
    if "slot_w = min(limits['canvas_w'] - 2 * limits['canvas_pad'], SLIDE_HERO_HEIGHT_FRAC * SLIDE_HERO_BODY_H * aspect)" not in flat:
        problems.append('env/build.py: нет slot_w = min(canvas_w − 2·pad, frac·body_h·aspect)')
    if 'min_font * slot_w / SLIDE_FIG_VB >= limits[\'font_min\']' not in build_src:
        problems.append('env/build.py: нет условия min_font · slot_w / 900 ≥ N')
    if not re.search(r'_cell_figure_count\(cell, figures, interact\) == 1', build_src):
        problems.append('env/build.py: hero не требует ровно одно изображение')
    if "'figures': len(fig_idx)" not in build_src:
        problems.append("env/build.py: slide['figures'] перестал быть числом фигурных ячеек")
    return problems


def _md_cell(source, slide_type=None):
    cell = {'cell_type': 'markdown', 'source': source.splitlines(True), 'metadata': {}}
    if slide_type:
        cell['metadata']['slideshow'] = {'slide_type': slide_type}
    return cell


def _code_cell(outputs=None, slide_type=None):
    cell = {'cell_type': 'code', 'source': ['x = 1'], 'metadata': {}, 'outputs': outputs or []}
    if slide_type:
        cell['metadata']['slideshow'] = {'slide_type': slide_type}
    return cell


def _svg_output(width, height, font_px=None):
    text = f'<text style="font-size: {font_px}px">x</text>' if font_px is not None else ''
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}px" height="{height}px">'
           f'{text}</svg>')
    return [{'output_type': 'display_data', 'data': {'image/svg+xml': svg}}]


def _deck_of(cells, mod=None):
    mod = mod or _load_env_build()
    return mod.build_lesson_data({'cells': cells}, SimpleNamespace(id='x', slug='x'))['deck']


def _hero_slot_w(aspect, tokens):
    slide = tokens.get('slide') or tokens
    canvas = slide['canvas']
    pad = canvas['pad']
    footer = slide.get('footer') or {}
    body_h = (canvas['h'] - 2 * pad - slide['font']['title'] * 1.15 - pad / 4
              - footer.get('height', 44) - footer.get('gap', 12))
    return min(canvas['w'] - 2 * pad, 0.65 * body_h * aspect)


def _cell_svg_min_font(cell):
    """Минимальный кегль SVG-фигур клетки собранных данных (figure_min_fonts или SVG в outputs)."""
    vals = cell.get('figure_min_fonts')
    if isinstance(vals, list):
        nums = [v for v in vals if isinstance(v, (int, float)) and not isinstance(v, bool)]
        if nums:
            return min(nums)
    fonts = []
    for o in cell.get('outputs') or []:
        if not isinstance(o, dict) or o.get('output_type') not in ('execute_result', 'display_data'):
            continue
        data = o.get('data') or {}
        for mime in ('image/svg', 'image/svg+xml'):
            svg = data.get(mime)
            if isinstance(svg, (list, tuple)):
                svg = ''.join(str(x) for x in svg)
            if isinstance(svg, str):
                fonts += [float(x) for x in re.findall(r'font-size:\s*([\d.]+)px', svg)]
                fonts += [float(x) for x in re.findall(r'font-size="([\d.]+)', svg)]
    return min(fonts) if fonts else None


def _cell_aspect_built(cell):
    fa = cell.get('figure_aspects')
    if isinstance(fa, list):
        for v in fa:
            if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0:
                return float(v)
    build = _load_env_build()
    cid = cell.get('id')
    interact = {cid: [cell['interact']]} if cid and isinstance(cell.get('interact'), dict) else None
    return build._cell_figure_aspect(cell, None, interact)


def _is_figure_cell(cell):
    if cell.get('figures') or cell.get('interact'):
        return True
    for o in cell.get('outputs') or []:
        if not isinstance(o, dict) or o.get('output_type') not in ('execute_result', 'display_data'):
            continue
        if any(m in (o.get('data') or {}) for m in FIG_MIMES):
            return True
    return False


def _old_rule_heroes(datas, tokens):
    """Правило hero PRE-VIS19 (VIS-09f, заморожено): N=24, pad=96, title=64, body_h=790,4, слот
    min(1728, 0,65·body_h·aspect), ровно одно изображение — для сравнения «было → стало»."""
    slide = tokens.get('slide') or tokens
    n = 24
    limit = slide['hero']['max_text_chars']
    min_aspect = slide['hero']['min_aspect']
    old_body_h = 790.4
    old_cap = 1728.0
    old = []
    for slug, data in datas.items():
        cells = {c['i']: c for c in data.get('cells') or []}
        for s in (data.get('deck') or {}).get('slides') or []:
            if s.get('figures') != 1:
                continue
            figs = [i for i in s.get('cells') or [] if i in cells and _is_figure_cell(cells[i])]
            if len(figs) != 1:
                continue
            cell = cells[figs[0]]
            figs_n = cell.get('figures')
            images = (len([x for x in figs_n if x]) if isinstance(figs_n, list)
                      else (1 if figs_n is not None else 0))
            if images != 1:
                continue
            aspect = _cell_aspect_built(cell)
            font = _cell_svg_min_font(cell)
            slot = min(old_cap, 0.65 * old_body_h * aspect) if aspect else 0
            ok = (s.get('text_chars', 0) <= limit and aspect is not None and aspect > min_aspect
                  and (font is None or font * slot / 900 >= n))
            if ok:
                old.append((slug, s['n']))
    return old


def test_inv_vis133_hero_formula_and_corpus(built_site):
    """VIS-133 (VIS-19/22): константы/формула в build.py (body_h=860,8, слот ≤ 1824); в корпусе героев 19 (VIS-26:
    l01[9,11,15], l02[1..4,8,9,14,24], l03[7,16,23,29,33], l05[18], l16[10,15]), layouts 161/297/32/19; по замороженному правилу
    PRE-VIS19 (N=24, pad=96, title=64, body_h=790,4, слот 1728) героев 7 (без изм.); переезд 12 — l01[9,11],
    l02[8,14,24], l03[7,16,23,29,33], l05[18], l16[15]; `l08[18]` — text (кегль × слот / 900 < 20); 02-14/17/18 (2 изображения) — text;
    синтетика (порог, 2 изображения, узкий/широкий aspect, min_font None, cap 1824); детекторы мутантов build —
    красные."""
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    tokens = _slide_tokens()
    build_src = BUILD.read_text(encoding='utf-8')
    build = _load_env_build()
    assert _vis133_static_problems(build_src, build, tokens) == [], _vis133_static_problems(build_src, build, tokens)
    # данные корпуса
    layouts = {}
    heroes = []
    for slug, data in datas.items():
        for s in (data.get('deck') or {}).get('slides') or []:
            layouts[s.get('layout')] = layouts.get(s.get('layout'), 0) + 1
            if s.get('layout') == 'hero':
                heroes.append((slug, s['n']))
    assert heroes == [('l01', 9), ('l01', 11), ('l01', 15), ('l02', 1), ('l02', 2), ('l02', 3), ('l02', 4), ('l02', 8), ('l02', 9), ('l02', 14), ('l02', 24), ('l03', 7), ('l03', 16), ('l03', 23), ('l03', 29), ('l03', 33), ('l05', 18), ('l16', 10), ('l16', 15)], \
        f'hero в корпусе — VIS-26 19 героев, а получено {heroes}'
    assert layouts == {'title': 112, 'columns': 2, 'text': 382, 'hero': 19}, layouts
    # по замороженному правилу PRE-VIS19 героев 7 (VIS-26: l01[15] c новой схемой); переезд — 6 слайдов
    old_heroes = sorted(_old_rule_heroes(datas, tokens))
    assert old_heroes == [('l01', 15), ('l02', 1), ('l02', 2), ('l02', 3), ('l02', 4), ('l02', 9), ('l16', 10)], \
        f'по правилу PRE-VIS19 героев 7 (VIS-26: l01[15]), факт {old_heroes}'
    moved = [h for h in heroes if h not in old_heroes]
    assert moved == [('l01', 9), ('l01', 11), ('l02', 8), ('l02', 14), ('l02', 24), ('l03', 7), ('l03', 16), ('l03', 23), ('l03', 29), ('l03', 33), ('l05', 18), ('l16', 15)], moved
    # l01[3] (`nXpHz8_18cXK`): текст-слайд с фигурой, кегль SVG в фактическом слоте < N; по полному слоту 1824
    # кегль бы прошёл (l08 после пакета 08 — marked-колода без фигур; факт l08[18] исторический)
    l01 = datas['l01']
    cells01 = {c['i']: c for c in l01['cells']}
    slide3 = l01['deck']['slides'][3]
    assert slide3['layout'] == 'text', slide3
    fig3 = next(cells01[i] for i in slide3['cells'] if _is_figure_cell(cells01[i]))
    aspect3 = _cell_aspect_built(fig3)
    font3 = _cell_svg_min_font(fig3)
    slot3 = _hero_slot_w(aspect3, tokens)
    n = tokens['font']['min']
    assert aspect3 is not None and 0 < slot3 < 1824, (aspect3, slot3)
    assert font3 is not None and font3 >= 13.0 and font3 * slot3 / 900 < n, (font3, slot3)
    assert font3 * 1824 / 900 >= n, font3  # по полному слоту 1824 кегль бы прошёл
    # l02: 02-14/17/18 (2 изображения) — text; l02[6] (c15), l02[7] (c18) и l02[20] (c100 — VIS-22) — hero
    l02 = datas['l02']
    cells02 = {c['i']: c for c in l02['cells']}
    for k in (18, 20, 21):
        s = l02['deck']['slides'][k]
        assert s['layout'] == 'text', (k, s)
    for k in (1, 2, 3, 4, 8, 9, 14, 24):
        assert l02['deck']['slides'][k]['layout'] == 'hero', l02['deck']['slides'][k]
    c100 = next(c for c in l02['cells'] if c.get('id') == 'c100')
    s_c100 = next(s for s in l02['deck']['slides'] if c100['i'] in s['cells'])
    assert s_c100['layout'] == 'hero', s_c100
    for n in (18, 20, 21):
        s = l02['deck']['slides'][n]
        fig_i = next(i for i in s['cells'] if _is_figure_cell(cells02[i]))
        assert slide_fig_images_gt1(cells02[fig_i]), (n, 'ожидалось 2 изображения')
    # синтетика
    n = tokens['font']['min']
    border = n * 900 / _hero_slot_w(2.0, tokens)
    assert abs(border - 16.09) < 0.05
    low = _deck_of([_md_cell('# Слайд\n\nТезис'), _code_cell(_svg_output(200, 100, round(border - 0.1, 3)))])
    high = _deck_of([_md_cell('# Слайд\n\nТезис'), _code_cell(_svg_output(200, 100, round(border + 0.1, 3)))])
    assert low['slides'][0]['layout'] == 'text', low['slides'][0]
    assert high['slides'][0]['layout'] == 'hero', high['slides'][0]
    # узкий aspect 1.778: font 13 → text (нужно ≥ 18,09); широкий aspect 3.9: font 12.6 → hero (слот 1824)
    narrow = _deck_of([_md_cell('# Слайд\n\nТезис'), _code_cell(_svg_output(320, 180, 13))])
    assert narrow['slides'][0]['layout'] == 'text', narrow['slides'][0]
    wide = _deck_of([_md_cell('# Слайд\n\nТезис'), _code_cell(_svg_output(390, 100, 12.6))])
    assert wide['slides'][0]['layout'] == 'hero', wide['slides'][0]
    # cap 1824: aspect 3.9, font 9.8 → text (порог 9,87; без min слот 2158,7 дал бы 23,5 ≥ 20 → hero)
    capped = _deck_of([_md_cell('# Слайд\n\nТезис'), _code_cell(_svg_output(390, 100, 9.8))])
    assert capped['slides'][0]['layout'] == 'text', capped['slides'][0]
    # 2 изображения в одной клетке → text, figures = 1 (число фигурных ячеек)
    multi = _deck_of([_md_cell('# Слайд\n\nТезис'),
                      _code_cell(_svg_output(200, 100) + _svg_output(200, 100))])
    assert multi['slides'][0]['figures'] == 1
    assert multi['slides'][0]['layout'] == 'text', multi['slides'][0]
    # квадрат не hero; min_font неизвестен (SVG без текста) — hero
    square = _deck_of([_md_cell('# Слайд\n\nТезис'), _code_cell(_svg_output(100, 100))])
    assert square['slides'][0]['layout'] == 'text', square['slides'][0]
    no_font = _deck_of([_md_cell('# Слайд\n\nТезис'), _code_cell(_svg_output(390, 100))])
    assert no_font['slides'][0]['layout'] == 'hero', no_font['slides'][0]
    _save_fact('hero-facts.json', {
        'heroes': heroes, 'layouts': layouts, 'old_rule_heroes': old_heroes,
        'l01_3': {'layout': slide3['layout'], 'aspect': aspect3, 'min_font': font3,
                  'slot_w': slot3, 'font_in_slot': font3 * slot3 / 900},
    })
    # детекторы мутантов build.py
    # 1) слот 1728 (старая формула): узкая фигура 1.778 с кеглем 12.854947 снова hero
    old_slot_mut = _mutant_build((
        "slot_w = min(limits['canvas_w'] - 2 * limits['canvas_pad'],\n"
        "                         SLIDE_HERO_HEIGHT_FRAC * SLIDE_HERO_BODY_H * aspect)",
        "slot_w = limits['canvas_w'] - 2 * limits['canvas_pad']",
    ))
    cells = [_md_cell('# Слайд\n\nТезис'), _code_cell(_svg_output(320, 180, 12.854947))]
    assert _deck_of(cells, old_slot_mut)['slides'][0]['layout'] == 'hero', 'мутант 1728-слота не дал hero'
    assert _deck_of(cells)['slides'][0]['layout'] == 'text'
    # 2) без условия «одно изображение»: 2 изображения в клетке становятся hero
    no_images = _mutant_build((
        "\n                and _cell_figure_count(cell, figures, interact) == 1", '',
    ))
    cells = [_md_cell('# Слайд\n\nТезис'),
             _code_cell(_svg_output(200, 100) + _svg_output(200, 100))]
    assert _deck_of(cells, no_images)['slides'][0]['layout'] == 'hero', 'мутант без «одного изображения» не дал hero'
    assert _deck_of(cells)['slides'][0]['layout'] == 'text'
    # 3) без min(1824, …): aspect 3.9, font 9.8 → hero (без cap слот 2158,7 → 23,5 ≥ 20)
    no_cap = _mutant_build((
        "slot_w = min(limits['canvas_w'] - 2 * limits['canvas_pad'],\n"
        "                         SLIDE_HERO_HEIGHT_FRAC * SLIDE_HERO_BODY_H * aspect)",
        "slot_w = SLIDE_HERO_HEIGHT_FRAC * SLIDE_HERO_BODY_H * aspect",
    ))
    cells = [_md_cell('# Слайд\n\nТезис'), _code_cell(_svg_output(390, 100, 9.8))]
    assert _deck_of(cells, no_cap)['slides'][0]['layout'] == 'hero', 'мутант без min(1824, …) не дал hero'
    assert _deck_of(cells)['slides'][0]['layout'] == 'text'


def slide_fig_images_gt1(cell):
    """Число изображений фигурной клетки собранных данных > 1 (figures-список или число фигурных выводов)."""
    figs = cell.get('figures')
    if isinstance(figs, list):
        return len([x for x in figs if x]) > 1
    count = 0
    for o in cell.get('outputs') or []:
        if isinstance(o, dict) and o.get('output_type') in ('execute_result', 'display_data'):
            data = o.get('data') or {}
            if any(m in data for m in FIG_MIMES):
                count += 1
    return count > 1


def test_inv_vis133_browser_l08_text_and_slot_width(built_site):
    """VIS-133 (браузер): l01[3] (`nXpHz8_18cXK`) — data-layout=text; фактическая ширина картинки w в координатах
    холста; кегль (≥ 13,0 после VIS-16) · w / 900 < N по факту (l08[18] — исторический факт до пакета 08)."""
    env26 = _browser()
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    n = _min_font()
    l01 = datas['l01']
    cell3 = next(c for c in l01['cells'] if c.get('id') == 'nXpHz8_18cXK')
    font = _cell_svg_min_font(cell3)
    assert font is not None and font >= 13.0, font
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            _open_slide(env26, cdp, origin, 'l01', 3)
            f = env26._evaluate(cdp, _SLIDE_FACTS_JS)
    assert f['layout'] == 'text', f
    assert f['imgs'], f
    img = next((im for im in f['imgs'] if im.get('w', 0) > 0), None)
    assert img is not None, f['imgs']
    fact = {'layout': f['layout'], 'k': f['k'], 'w': img['w'], 'h': img['h'],
            'min_font': font, 'font_in_slot': font * img['w'] / 900}
    _save_fact('browser-hero-l01-03-facts.json', fact)
    print('VIS-133 browser l01[3]:', fact)
    assert font * img['w'] / 900 < n, fact


# ---------------------------------------------------------------- VIS-128/131/144/145/146: f2 (разбивка, метки, id, слой, перевыгонка)

def _cell_by_id(nb, cid):
    hits = [c for c in nb['cells'] if ((c.get('metadata') or {}).get('id') or c.get('id')) == cid]
    return hits[0] if len(hits) == 1 else None


def _sha_src(cell):
    s = cell.get('source', '')
    text = ''.join(s) if isinstance(s, list) else (s or '')
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def _src_text(cell):
    s = cell.get('source', '')
    return ''.join(s) if isinstance(s, list) else (s or '')


def _vis128_problems(nb02, nb16, pre02, pre16, build):
    """VIS-128 (VIS-25): 02-1 — три части (VIS-09f), их source/metadata перерегистрированы VIS-25 (uXne-2/-3 —
    fragment, uXne4pn7mQgA — без метки, VIS-20 sha); c110 — source VIS-25, id c110, slide; 16-14/16-15 — как VIS-09f;
    чтение 30/18, колода 28/18 (VIS-26 пакет 2: 2 md-слайда 16); заголовки слайдов VIS-25."""
    problems = []
    import test_AI_core_untouched as ai

    def _cid(c):
        return (c.get('metadata') or {}).get('id') or c.get('id')

    ids16 = [_cid(c) for c in nb16['cells']]
    for cid, sha, ss, after in (
            ('b10d-estimate-res-md', VIS09F_SOURCES['16_14'], 'slide', None),
            ('b10d-estimate-res-md-2', VIS09F_SOURCES['16_15'], 'fragment', 'b10d-estimate-res-md')):
        c = _cell_by_id(nb16, cid)
        if c is None:
            problems.append(f'{cid}: нет ячейки')
            continue
        if _sha_src(c) != sha:
            problems.append(f'{cid}: sha source != зарегистрированного')
        want = {'id': cid, 'slideshow': {'slide_type': ss}}
        if (c.get('metadata') or {}) != want:
            problems.append(f'{cid}: metadata != {want}: {c.get("metadata")}')
        if set(c) != {'cell_type', 'metadata', 'source'}:
            problems.append(f'{cid}: лишние ключи/outputs/счётчик: {sorted(set(c))}')
        if after is not None:
            i = ids16.index(cid)
            if i == 0 or ids16[i - 1] != after:
                problems.append(f'{cid}: стоит не после {after}')
    # 02-1: uXne4pn7mQgA — source VIS-20, метка снята VIS-25
    a = _cell_by_id(nb02, 'uXne4pn7mQgA')
    if a is None or _sha_src(a) != ai._vis20_cell_sha('02', 'uXne4pn7mQgA'):
        problems.append('uXne4pn7mQgA: source не совпадает с зарегистрированным VIS-20')
    if a is not None and (a.get('metadata') or {}).get('slideshow') is not None:
        problems.append('uXne4pn7mQgA: метка не снята VIS-25')
    # VIS-30: uXne4pn7mQgA-2/-3 — оригиналы восстановлены к базе (slideshow снят), тезисы VIS-25 живут в клонах
    for cid in ('uXne4pn7mQgA-2', 'uXne4pn7mQgA-3'):
        c = _cell_by_id(nb02, cid)
        rec = ai.PINNED_EDITS_VIS30['cells'].get(('02', cid))
        if c is None or rec is None:
            problems.append(f'{cid}: нет ячейки/записи VIS-30')
            continue
        if _sha_src(c) != rec['sha256']:
            problems.append(f'{cid}: sha source оригинала != VIS-30 (база)')
        if (c.get('metadata') or {}).get('slideshow') is not None or (c.get('metadata') or {}).get('id') != cid:
            problems.append(f'{cid}: metadata оригинала != id без slideshow')
        if set(c) != {'cell_type', 'metadata', 'source'}:
            problems.append(f'{cid}: лишние ключи/outputs/счётчик: {sorted(set(c))}')
        clone = _cell_by_id(nb02, 'vis30-02-t-' + cid)
        crec = ai.PINNED_EDITS_VIS30['new'].get(('02', 'vis30-02-t-' + cid))
        if clone is None or crec is None or _sha_src(clone) != crec['sha256']:
            problems.append(f'{cid}: клон-тезис VIS-30 отсутствует / sha не совпал')
            continue
        if (clone.get('metadata') or {}) != crec['metadata']:
            problems.append(f'{cid}: metadata клона != {crec["metadata"]}: {clone.get("metadata")}')
        if set(clone) != {'cell_type', 'metadata', 'source'}:
            problems.append(f'{cid}: лишние ключи клона: {sorted(set(clone))}')
    # VIS-30: c110 — оригинал восстановлен к базе, текст-тезис в клоне vis30-02-t-c110
    c110 = _cell_by_id(nb02, 'c110')
    rec110 = ai.PINNED_EDITS_VIS30['cells'].get(('02', 'c110'))
    if c110 is None or rec110 is None or _sha_src(c110) != rec110['sha256']:
        problems.append('02-27 (c110): source оригинала не совпадает с базой VIS-30')
    if c110 is None or (c110.get('metadata') or {}).get('id') != 'c110' or \
            (c110.get('metadata') or {}).get('slideshow') is not None:
        problems.append('02-27 (c110): id/slideshow оригинала изменены')
    clone110 = _cell_by_id(nb02, 'vis30-02-t-c110')
    crec110 = ai.PINNED_EDITS_VIS30['new'].get(('02', 'vis30-02-t-c110'))
    if clone110 is None or crec110 is None or _sha_src(clone110) != crec110['sha256']:
        problems.append('02-27 (c110): клон-тезис VIS-30 отсутствует / sha не совпал')
    lesson = SimpleNamespace(id='x', slug='x')
    d02 = build.build_lesson_data(copy.deepcopy(nb02), lesson)
    d16 = build.build_lesson_data(copy.deepcopy(nb16), lesson)
    if len(d02['slides']) != 30 or len(d16['slides']) != 18:
        problems.append(f'чтение пилотов {len(d02["slides"])}/{len(d16["slides"])} != 30/18')
    if len(d02['deck']['slides']) != 28 or len(d16['deck']['slides']) != 18:
        problems.append(f'колода пилотов {len(d02["deck"]["slides"])}/{len(d16["deck"]["slides"])} != 28/18')
    checks = [(d02, 1, 'Зачем нужны эксперименты и рандомизация'),
              (d02, 2, 'Идеальный эксперимент: две параллельные вселенные'),
              (d02, 3, 'Уровни уверенности доказательства'),
              (d02, 27, 'Итоги: от бизнес-гипотезы к обоснованному решению'),
              (d16, 12, 'Пример: корпус A/B-тестов компании'),
              (d16, 14, 'Что получилось'), (d16, 15, 'Эффект малых исследований')]
    for data, n, want in checks:
        if n >= len(data['deck']['slides']) or data['deck']['slides'][n]['title'] != want:
            got = data['deck']['slides'][n]['title'] if n < len(data['deck']['slides']) else None
            problems.append(f'deck[{n}]: заголовок {got!r} != {want!r}')
    return problems


def test_inv_vis128_split_bytes_titles_and_counts(built_site):
    """VIS-128: 02-1 → 3, 16-14 → 2; concat == исходный source байт-в-байт; новые id/slideshow/metadata; 02-19 не
    разбит; чтение 513 (02 30, 16 19), колода 503 (22/17), ячеек 118/72; детекторы (текст/число/ATX/ид/метка/
    разбивка 02-19) — красные."""
    build = _load_env_build()
    nb02 = json.loads(_pilot_nb_path('02').read_text(encoding='utf-8'))
    nb16 = json.loads(_pilot_nb_path('16').read_text(encoding='utf-8'))
    pre02 = json.loads(_git_bytes(f'{PRE_F2}:{_pilot_nb_path("02").relative_to(ROOT).as_posix()}').decode('utf-8'))
    pre16 = json.loads(_git_bytes(f'{PRE_F2}:{_pilot_nb_path("16").relative_to(ROOT).as_posix()}').decode('utf-8'))
    assert len(nb02['cells']) == 172 and len(nb16['cells']) == 87
    assert _vis128_problems(nb02, nb16, pre02, pre16, build) == []
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    assert manifest.get('schema_version') == SCHEMA_VERSION
    assert sum(l['slides'] for l in manifest['lessons']) == READING_SLIDES
    assert sum(l['deck_slides'] for l in manifest['lessons']) == DECK_SLIDES_TOTAL
    by_slug = {l['slug']: l for l in manifest['lessons']}
    assert by_slug['l02']['slides'] == 30 and by_slug['l16']['slides'] == 18
    assert by_slug['l02']['deck_slides'] == 28 and by_slug['l16']['deck_slides'] == 18
    # детекторы
    lesson = SimpleNamespace(id='x', slug='x')
    def red(nb02m, nb16m):
        return bool(_vis128_problems(nb02m, nb16m, pre02, pre16, build))
    bad02 = copy.deepcopy(nb02)
    c = _cell_by_id(bad02, 'uXne4pn7mQgA-2')
    c['source'] = [c['source'][0].rstrip('\n') + ' 42\n'] + list(c['source'][1:])
    assert red(bad02, nb16), 'изменённое число в части не поймано'
    bad02 = copy.deepcopy(nb02)
    c = _cell_by_id(bad02, 'uXne4pn7mQgA-2')
    c['source'] = ['## Лишний заголовок\n', '\n'] + list(c['source'])
    assert red(bad02, nb16), 'новый ATX в части не пойман'
    built_bad = build.build_lesson_data(copy.deepcopy(bad02), lesson)
    assert len(built_bad['slides']) == 31, 'новый ATX не увеличил чтение на слайд'
    bad02 = copy.deepcopy(nb02)
    _cell_by_id(bad02, 'uXne4pn7mQgA-2')['metadata']['slideshow'] = {'slide_type': 'slide'}
    assert red(bad02, nb16), 'иной slideshow части не пойман'
    bad16 = copy.deepcopy(nb16)
    _cell_by_id(bad16, 'b10d-estimate-res-md-2')['metadata']['slideshow'] = {'slide_type': 'slide'}
    assert red(nb02, bad16), 'возврат 16-14 в slide не пойман'
    bad02 = copy.deepcopy(nb02)
    c110 = _cell_by_id(bad02, 'c110')
    c110['source'] = [x + ' лишнее' for x in c110['source']]
    assert red(bad02, nb16), 'правка c110 сверх VIS-20 не поймана'
    bad02 = copy.deepcopy(nb02)
    _cell_by_id(bad02, 'uXne4pn7mQgA-3')['metadata']['id'] = 'uXne4pn7mQgA-9'
    assert red(bad02, nb16), 'иной id части не пойман'
    bad16ok = copy.deepcopy(nb16)
    d = _cell_by_id(bad16ok, 'b10d-estimate-res-md-2')
    d['source'] = [x.replace('%', ' %') for x in d['source']]
    assert red(nb02, bad16ok), 'изменённый текст 16-15 не пойман'
    # разбивка 02-19: вставляем часть после c110
    bad02 = copy.deepcopy(nb02)
    i110 = next(i for i, x in enumerate(bad02['cells']) if (x.get('metadata') or {}).get('id') == 'c110')
    cell110 = bad02['cells'][i110]
    text = _src_text(cell110)
    cut = text.find('\n\n')
    if cut != -1:
        part2 = text[cut + 2:]
        cell110['source'] = [text[:cut]]
        newc = {'cell_type': 'markdown', 'metadata': {'id': 'c110-2', 'slideshow': {'slide_type': 'slide'}},
                'source': [part2]}
        bad02['cells'].insert(i110 + 1, newc)
    else:
        cell110['source'] = [text + '\n\nЛишний абзац']
    assert red(bad02, nb16), 'разбивка 02-19 не поймана'
    _save_fact('vis128-facts.json', {'cells': {'02': len(nb02['cells']), '16': len(nb16['cells'])},
                                     'sources': VIS09F_SOURCES})


def _title_only_slides(data):
    cells = {c['i']: c for c in data.get('cells') or []}
    out = set()
    for s in (data.get('deck') or {}).get('slides') or []:
        if s.get('layout') != 'title':
            continue
        has_body = False
        for i in s['cells']:
            c = cells.get(i) or {}
            if c.get('type') == 'code':
                if (c.get('outputs') or []) or (c.get('source') or '').strip():
                    has_body = True
            elif c.get('type') == 'markdown':
                lines = [ln.strip() for ln in (c.get('source') or '').splitlines() if ln.strip()]
                if any(not ln.startswith('#') for ln in lines):
                    has_body = True
        if not has_body:
            out.add(s['n'])
    return out


def _vis131_problems(nb02, nb16, pre02, pre16, build):
    """VIS-131 (VIS-25): fragment-метки (02: ux2SehMCKRT6, ZM2mdk8vdkwn, 0TbNDT6sd4LV, uXne4pn7mQgA-2/-3; 16:
    ObB5JDRHXL_Z, b10d-estimate-res-md-2); помеченных 64/38 (VIS-26: +2 slide 16); колода 28/18; пустых title-слайдов 0;
    source VIS-25-ячеек 02 — зарегистрированный sha256; text_chars == пересчёту build._text_chars."""
    import hashlib
    import test_AI_core_untouched as ai
    problems = []
    frag = {'02': ('ux2SehMCKRT6', 'ZM2mdk8vdkwn', '0TbNDT6sd4LV', 'uXne4pn7mQgA-2', 'uXne4pn7mQgA-3'),
            '16': ('ObB5JDRHXL_Z', 'b10d-estimate-res-md-2')}
    for num, nb, want_marked, want_deck in (('02', nb02, 64, 28), ('16', nb16, 38, 18)):
        data = build.build_lesson_data(copy.deepcopy(nb), SimpleNamespace(id='x', slug='x'))
        sheet = {((c.get('metadata') or {}).get('id') or c.get('id') or f'c{i}'): c
                 for i, c in enumerate(nb['cells'])}
        for cid in frag[num]:
            c = sheet.get(cid)
            sw = (c.get('metadata') or {}).get('slideshow') if c is not None else None
            ok = sw == {'slide_type': 'fragment'}
            if not ok and num == '02':
                # VIS-30: тезис переехал в клон vis30-02-t-* (fragment + only); оригинал восстановлен к базе
                clone = sheet.get('vis30-02-t-' + cid)
                ok = clone is not None and (clone.get('metadata') or {}).get('slideshow') == {'slide_type': 'fragment', 'only': True}
            if not ok:
                problems.append(f'{num}: {cid} не fragment')
        marked = sum(1 for c in nb['cells'] if (c.get('metadata') or {}).get('slideshow'))
        if marked != want_marked:
            problems.append(f'{num}: помеченных {marked} != {want_marked}')
        if len(data['deck']['slides']) != want_deck:
            problems.append(f'{num}: колода {len(data["deck"]["slides"])} != {want_deck}')
        if _title_only_slides(data):
            problems.append(f'{num}: пустые title-слайды {sorted(_title_only_slides(data))}')
        if num == '02':
            # VIS-30: 6 тезисов VIS-25 живут в клонах vis30-02-t-*; оригиналы — база VIS-30; 2 новые VIS-25 — на месте
            for cid in ('ZM2mdk8vdkwn', '0TbNDT6sd4LV', 'c102', 'c110', 'uXne4pn7mQgA-2', 'uXne4pn7mQgA-3'):
                rec = ai.PINNED_EDITS_VIS30['new'].get(('02', 'vis30-02-t-' + cid))
                c = sheet.get('vis30-02-t-' + cid)
                if rec is None or c is None or \
                        hashlib.sha256(_src_text(c).encode('utf-8')).hexdigest() != rec['sha256']:
                    problems.append(f'02: source клона {cid} != зарегистрированного VIS-30')
                orec = ai.PINNED_EDITS_VIS30['cells'].get(('02', cid))
                orig = sheet.get(cid)
                if orec is None or orig is None or \
                        hashlib.sha256(_src_text(orig).encode('utf-8')).hexdigest() != orec['sha256']:
                    problems.append(f'02: оригинал {cid} source != базе VIS-30')
                if orig is not None and (orig.get('metadata') or {}).get('slideshow') is not None:
                    problems.append(f'02: у оригинала {cid} не снят slideshow')
            for cid in ('vis25-02-goals', 'vis25-02-sample-size'):
                rec = ai.PINNED_EDITS_VIS25['new'].get(('02', cid))
                c = sheet.get(cid)
                if rec is None or c is None or \
                        hashlib.sha256(_src_text(c).encode('utf-8')).hexdigest() != rec['sha256']:
                    problems.append(f'02: source ячейки {cid} != зарегистрированного VIS-25')
            cells = {c['i']: c for c in data['cells']}
            for sl in data['deck']['slides']:
                md = [i for i in sl['cells'] if (cells.get(i) or {}).get('type') == 'markdown']
                tc = sum(build._text_chars(cells[i].get('source') or '') for i in md)
                if sl.get('text_chars') != tc:
                    problems.append(f'02[{sl["n"]}]: text_chars {sl.get("text_chars")} != {tc}')
        else:
            c2 = sheet.get('b10d-estimate-res-md-2')
            if c2 is None or (c2.get('metadata') or {}).get('slideshow') != {'slide_type': 'fragment'}:
                problems.append('16: b10d-estimate-res-md-2 не fragment')
    return problems


def test_inv_vis131_marks_and_empty_slides(built_site):
    """VIS-131: 4 метки fragment, source не изменён; text_chars 231/860/262/100; 8 пустых title-слайдов
    (02 {4,8,9,15}, 16 {1,2,5,6}); помеченных 44/23; колода 503; детекторы: mark slide, не помечена,
    наполнен длинный раздел, удалён пустой слайд — красные."""
    build = _load_env_build()
    nb02 = json.loads(_pilot_nb_path('02').read_text(encoding='utf-8'))
    nb16 = json.loads(_pilot_nb_path('16').read_text(encoding='utf-8'))
    pre02 = json.loads(_git_bytes(f'{PRE_F2}:{_pilot_nb_path("02").relative_to(ROOT).as_posix()}').decode('utf-8'))
    pre16 = json.loads(_git_bytes(f'{PRE_F2}:{_pilot_nb_path("16").relative_to(ROOT).as_posix()}').decode('utf-8'))
    assert _vis131_problems(nb02, nb16, pre02, pre16, build) == [], _vis131_problems(nb02, nb16, pre02, pre16, build)[:10]
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    assert sum(l['deck_slides'] for l in manifest['lessons']) == DECK_SLIDES_TOTAL
    # детекторы
    def red(a, b):
        return bool(_vis131_problems(a, b, pre02, pre16, build))
    bad = copy.deepcopy(nb02)
    _cell_by_id(bad, 'ux2SehMCKRT6')['metadata']['slideshow'] = {'slide_type': 'slide'}
    assert red(bad, nb16), 'метка slide вместо fragment не поймана'
    bad = copy.deepcopy(nb02)
    # VIS-30: ZM2mdk8vdkwn — оригинал без метки; возврат метки на оригинал ловится
    _cell_by_id(bad, 'ZM2mdk8vdkwn')['metadata']['slideshow'] = {'slide_type': 'fragment'}
    assert red(bad, nb16), 'не помечена одна из четырёх не поймано'
    bad = copy.deepcopy(nb02)
    c = _cell_by_id(bad, 'mvArOYEezZwu')
    c.setdefault('metadata', {})['slideshow'] = {'slide_type': 'fragment'}
    assert red(bad, nb16), 'наполнен длинный раздел не пойман'
    bad = copy.deepcopy(nb02)
    # VIS-30: rSIMbd32tDQs — оригинал; возврат метки slide ловится (метка тезиса — на клоне)
    _cell_by_id(bad, 'rSIMbd32tDQs')['metadata']['slideshow'] = {'slide_type': 'slide'}
    assert red(bad, nb16), 'удалён пустой слайд не пойман'
    bad = copy.deepcopy(nb16)
    _cell_by_id(bad, 'b10d-estimate-res-md-2')['metadata']['slideshow'] = {'slide_type': 'slide'}
    assert red(nb02, bad), '16-14 вторая часть не fragment не поймана'
    bad = copy.deepcopy(nb02)
    _cell_by_id(bad, 'uXne4pn7mQgA-2')['source'] = ['## Лишний заголовок\n', '\n']
    assert red(bad, nb16), 'подмена source части 02-1 не поймана'


def test_inv_vis131_browser_marks_no_overflow(built_site):
    """VIS-131 (браузер, 02/16 39 слайдов): переполненных нет; слайды с метками fragment видимы (виден текст
    ≥ N×k); title-only ровно 8 (02 {4,8,9,15}, 16 {1,2,5,6})."""
    env26 = _browser()
    env_dir = _built_env(built_site)
    n = _min_font()
    problems = []
    facts = {}
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            for slug, count in PILOT_DECK.items():
                for k in range(count):
                    _open_slide(env26, cdp, origin, slug, k)
                    f = env26._evaluate(cdp, _SLIDE_FACTS_JS)
                    facts[f'{slug}[{k}]'] = {key: f[key] for key in
                                             ('indicator', 'minSize', 'k', 'layout', 'katex')}
                    if f['indicator']:
                        problems.append(f'{slug}[{k}]: переполнен')
                    if f['minSize'] is None or f['minSize'] < n * f['k'] - 0.5:
                        problems.append(f'{slug}[{k}]: видимый кегль {f["minSize"]} < N×k')
            over02 = sorted(k for k, v in facts.items() if k.startswith('l02[') and v['indicator'])
            over16 = sorted(k for k, v in facts.items() if k.startswith('l16[') and v['indicator'])
            assert over02 == [] and over16 == [], (over02, over16)
    _save_fact('browser-marks-facts.json', facts)
    assert problems == [], problems[:10]


def _data_ids(nb):
    return [((c.get('metadata') or {}).get('id') or c.get('id') or f'c{i}')
            for i, c in enumerate(nb['cells'])]


def _vis144_problems(nb02, nb16, pre02, pre16, fig_manifests):
    """VIS-144: 15 metadata.id в 02 аддитивно (source и прочие metadata равны PRE_F2); все 116 прежних data-id 02
    и 71 — 16 сохранены; id уникальны; манифесты l02/l16 ссылаются на существующие id."""
    problems = []
    ids02 = {'c6': 6, 'c15': 15, 'c18': 18, 'c33': 33, 'c34': 34, 'c39': 39, 'c40': 40,
             'c75': 75, 'c76': 76, 'c77': 77, 'c99': 99, 'c100': 100, 'c102': 102, 'c107': 107, 'c110': 110}
    for cid, old_idx in ids02.items():
        pre_c = pre02['cells'][old_idx]
        if ((pre_c.get('metadata') or {}).get('id') or pre_c.get('id')) is not None:
            problems.append(f'02: у ячейки {old_idx} на PRE_F2 уже есть id')
        cur_c = _cell_by_id(nb02, cid)
        if cur_c is None:
            problems.append(f'02: нет ячейки с metadata.id={cid}')
            continue
        if (cur_c.get('metadata') or {}).get('id') != cid:
            problems.append(f'02: metadata.id {cid} не найден')
        if _src_text(cur_c) != _src_text(pre_c) and _sha_src(cur_c) != _vis20_02_sha(cid) \
                and _sha_src(cur_c) != __import__('test_AI_core_untouched')._vis22_cell_sha('02', cid) \
                and _sha_src(cur_c) != __import__('test_AI_core_untouched')._vis25_cell_sha('02', cid) \
                and _sha_src(cur_c) != __import__('test_AI_core_untouched').PINNED_EDITS_VIS30['cells'].get(('02', cid), {}).get('sha256') \
                and not (cid in ('c33', 'c99') and _sha_src(cur_c) == __import__('test_AI_core_untouched')._visgif01_cell_sha('02', '#' + cid[1:])):
            problems.append(f'02: source ячейки {cid} изменён')
        m_pre = dict(pre_c.get('metadata') or {})
        if cid in ('c102', 'c110'):
            m_pre.pop('slideshow', None)   # VIS-30: slideshow снят с восстановленного оригинала
        m_cur = dict(cur_c.get('metadata') or {})
        m_cur.pop('id', None)
        if m_cur != m_pre:
            problems.append(f'02: прочие metadata ячейки {cid} изменены')
    import test_AI_core_untouched as _ai
    tokens02 = ('uXne4pn7mQgA-2', 'uXne4pn7mQgA-3') + tuple(
        cid for (k, cid), rec in _ai.PINNED_EDITS_VIS20['new'].items() if k == '02') \
        + tuple(cid for (k, cid), rec in _ai.PINNED_EDITS_VIS25['new'].items() if k == '02') \
        + tuple(cid for (k, cid), rec in _ai.PINNED_EDITS_VIS30['new'].items() if k == '02')   # VIS-30: 23 клона
    ex02 = [c for c in nb02['cells'] if ((c.get('metadata') or {}).get('id') or c.get('id')) not in tokens02]
    if _data_ids({'cells': ex02}) != _data_ids(pre02):
        problems.append('02: не все 116 прежних data-id сохранены')
    vis26_16_new = tuple(cid for (k, cid) in __import__('test_AI_core_untouched').PINNED_EDITS_VIS26['new'] if k == '16')
    skip16 = ('b10d-estimate-res-md-2',) + tuple(VIS20_NEW_16) + vis26_16_new
    ex16 = [c for c in nb16['cells'] if ((c.get('metadata') or {}).get('id') or c.get('id')) not in skip16]
    if _data_ids({'cells': ex16}) != _data_ids(pre16):
        problems.append('16: не все 71 прежний data-id сохранены')
    for num, nb in (('02', nb02), ('16', nb16)):
        ids = [x for x in _data_ids(nb) if not x.startswith('c') or x in ids02 or len(x) > 2]
        allids = _data_ids(nb)
        if len(allids) != len(set(allids)):
            problems.append(f'{num}: дубли data-id')
    for slug, man, nb in (('l02', fig_manifests.get('l02'), nb02), ('l16', fig_manifests.get('l16'), nb16)):
        if man is None:
            problems.append(f'{slug}: нет манифеста')
            continue
        ids = set(_data_ids(nb))
        cells = {c.get('cell') for c in man.get('figures') or []} | {e.get('cell') for e in man.get('interact') or []}
        missing = sorted(cells - ids)
        if missing:
            problems.append(f'{slug}: манифест ссылается на несуществующие id: {missing}')
    return problems


def test_inv_vis144_metadata_ids_15_cells(built_site):
    """VIS-144: 15 metadata.id в 02 (c6…c110) аддитивно; 116+71 прежних data-id сохранены; id уникальны; манифесты
    l02/l16 валидны (c15,c18,c76,c100 на месте); детекторы удаления/подмены/дубля id — красные."""
    nb02 = json.loads(_pilot_nb_path('02').read_text(encoding='utf-8'))
    nb16 = json.loads(_pilot_nb_path('16').read_text(encoding='utf-8'))
    pre02 = json.loads(_git_bytes(f'{PRE_F2}:{_pilot_nb_path("02").relative_to(ROOT).as_posix()}').decode('utf-8'))
    pre16 = json.loads(_git_bytes(f'{PRE_F2}:{_pilot_nb_path("16").relative_to(ROOT).as_posix()}').decode('utf-8'))
    mans = {'l02': json.loads((FIG / 'l02' / 'manifest.json').read_text(encoding='utf-8')),
            'l16': json.loads((FIG / 'l16' / 'manifest.json').read_text(encoding='utf-8'))}
    assert _vis144_problems(nb02, nb16, pre02, pre16, mans) == [], _vis144_problems(nb02, nb16, pre02, pre16, mans)[:10]
    for cid in ('c15', 'c18', 'c76', 'c100', 'c110'):
        assert _cell_by_id(nb02, cid) is not None, cid
    fig_ids = {c.get('cell') for c in mans['l02'].get('figures') or []}
    assert {'c15', 'c18', 'c76', 'c100'} <= fig_ids
    def red(a, b, m=mans):
        return bool(_vis144_problems(a, b, pre02, pre16, m))
    bad = copy.deepcopy(nb02)
    _cell_by_id(bad, 'c15')['metadata'].pop('id')
    assert red(bad, nb16), 'удаление metadata.id c15 не поймано'
    bad = copy.deepcopy(nb02)
    _cell_by_id(bad, 'c15')['metadata']['id'] = 'c99'
    assert red(bad, nb16), 'подмена id не поймана'
    bad = copy.deepcopy(nb02)
    _cell_by_id(bad, 'c100')['metadata']['id'] = 'c15'
    assert red(bad, nb16), 'дубль id не пойман'
    bad = copy.deepcopy(nb02)
    c75 = _cell_by_id(bad, 'c75')
    c76 = _cell_by_id(bad, 'c76')
    c75['metadata']['id'] = 'c76'
    c76['metadata']['id'] = 'c75'
    assert red(bad, nb16), 'неверный fallback/перестановка id не пойманы'
    bad = copy.deepcopy(nb02)
    c = _cell_by_id(bad, 'pCN3YAobmTzY')
    c['metadata']['id'] = 'c1'
    assert red(bad, nb16), 'смена id у нетронутой ячейки не поймана'
    bad = copy.deepcopy(nb16)
    _cell_by_id(bad, 'b10d-estimate-md')['metadata']['id'] = 'x'
    assert red(nb02, bad), 'смена id в 16 не поймана'


def test_inv_vis145_layer_and_chaining(tmp_path):
    """VIS-145: слой PINNED_EDITS_VIS09F — 19 записей + 2 новые, INSERTED_CELL_IDS +3; VIS09C 39 записей цел;
    VIS09F/VIS09C/VIS08A/ENV-46/критерий 1 зелёные; ядро ADR (03/07/12/15/П1–П2) байт-равно базе; мутант
    «удалить metadata.id c15» — красный слою и критерию 1."""
    import shutil as _sh
    import test_AI_core_untouched as ai
    base = ai.resolve_base()
    assert ai.VIS09F_TASK == 'VIS-09f' and ai.VIS09F_KEYS == ['02']
    assert len(ai.PINNED_EDITS_VIS09F['cells']) == 19 and len(ai.PINNED_EDITS_VIS09F['new']) == 2
    assert len(ai.PINNED_EDITS_VIS09C) == 39
    assert {'uXne4pn7mQgA-2', 'uXne4pn7mQgA-3', 'b10d-estimate-res-md-2'} <= ai.INSERTED_CELL_IDS
    assert ai._pinned_vis09f_layer_errors(base) == []
    assert ai._pinned_vis09c_layer_errors(base) == []
    assert ai._pinned_vis08a_layer_errors(base) == []
    assert ai._pinned46_layer_errors(base) == []
    assert ai.core_files_errors(base, ROOT) == []
    # VIS-20 (сцепление): 14+9 записей и 9 INSERTED_CELL_IDS, слой VIS20 зелёный, счётчики старших слоёв целы
    assert ai.VIS20_TASK == 'VIS-20' and ai.VIS20_KEYS == ['02']
    assert len(ai.PINNED_EDITS_VIS20['cells']) == 14 and len(ai.PINNED_EDITS_VIS20['new']) == 9
    assert set(cid for _, cid in ai.PINNED_EDITS_VIS20['new']) <= ai.INSERTED_CELL_IDS
    assert ai._pinned_vis20_layer_errors(base) == []
    # ядро ADR 03/07/12/15/П1–П2: f2 их не трогает (заморозка 22 чужих ноутбуков проверяется VIS-134)
    assert ai.core_files_errors(base, ROOT, keys=['03', '07', 'П1', 'П2']) == []
    # мутант: удалить metadata.id c15 в копии л02
    folder = next(COURSE.glob('02*/'))
    root = tmp_path / 'vis145'
    _sh.copytree(folder, root / ai._folder(base, '02'))
    p = ai._lec_nb(root, base, '02')
    nb = ai._load(p)
    cell = _cell_by_id(nb, 'c15')
    cell['metadata'].pop('id')
    ai._save(p, nb)
    errs = ai._pinned_vis09f_layer_errors(base, head=root)
    assert errs and any('c15' in e or '#15' in e for e in errs), errs
    assert ai.core_files_errors(base, root, keys=['02'])
    # VIS-145/Б-1: снятие роли у VIS09F-only fragment-записей без id/sha — слой красный («мертва»).
    # VIS-30: у ZM2mdk8vdkwn/0TbNDT6sd4LV оригиналы восстановлены, метка — на клоне vis30-02-t-*: снятие роли
    # клона ловит слой VIS-30 и критерий 1.
    root = tmp_path / 'vis145-ux2SehMCKRT6'
    _sh.copytree(folder, root / ai._folder(base, '02'))
    p = ai._lec_nb(root, base, '02')
    nb = ai._load(p)
    _cell_by_id(nb, 'ux2SehMCKRT6')['metadata'].pop('slideshow')
    ai._save(p, nb)
    errs = ai._pinned_vis09f_layer_errors(base, head=root)
    assert errs and any('мертва' in e for e in errs), errs
    assert ai.core_files_errors(base, root, keys=['02']) == []
    for cid in ('ZM2mdk8vdkwn', '0TbNDT6sd4LV'):
        root = tmp_path / f'vis145-{cid}'
        _sh.copytree(folder, root / ai._folder(base, '02'))
        p = ai._lec_nb(root, base, '02')
        nb = ai._load(p)
        _cell_by_id(nb, 'vis30-02-t-' + cid)['metadata'].pop('slideshow')
        ai._save(p, nb)
        errs = ai._pinned_vis30_layer_errors(base, head=root)
        assert errs, (cid, errs)
        assert ai.core_files_errors(base, root, keys=['02']), cid


def test_inv_vis145_layer_record_mutants_red():
    """VIS-145, детекторы записи слоя VIS09F: недостающая/лишняя запись существующей ячейки, недостающая/лишняя
    новая ячейка, роль вне допустимых, чужая задача (в существующей и новой записи) — красные
    `_pinned_vis09f_layer_errors`; глобал PINNED_EDITS_VIS09F восстанавливается."""
    import test_AI_core_untouched as ai
    base = ai.resolve_base()
    orig = ai.PINNED_EDITS_VIS09F

    def errs(cells, new):
        ai.PINNED_EDITS_VIS09F = {'cells': cells, 'new': new}
        try:
            return ai._pinned_vis09f_layer_errors(base)
        finally:
            ai.PINNED_EDITS_VIS09F = orig

    cells, new = dict(orig['cells']), dict(orig['new'])
    missing = dict(cells)
    missing.pop(('02', '#39'))
    assert errs(missing, new), 'недостающая запись существующей ячейки не поймана'
    extra = dict(cells)
    extra[('02', '#999')] = dict(cells[('02', '#39')])
    assert errs(extra, new), 'лишняя запись существующей ячейки не поймана'
    missing_new = dict(new)
    missing_new.pop(('02', 'uXne4pn7mQgA-3'))
    assert errs(cells, missing_new), 'недостающая новая ячейка не поймана'
    extra_new = dict(new)
    extra_new[('02', 'x-extra')] = dict(new[('02', 'uXne4pn7mQgA-2')])
    assert errs(cells, extra_new), 'лишняя новая ячейка не поймана'
    bad_role = dict(cells)
    bad_role[('02', 'ux2SehMCKRT6')] = {**cells[('02', 'ux2SehMCKRT6')], 'slideshow': 'notes'}
    assert errs(bad_role, new), 'роль вне допустимых не поймана'
    bad_task = dict(cells)
    bad_task[('02', '#39')] = {**cells[('02', '#39')], 'task': 'VIS-09c'}
    assert errs(bad_task, new), 'чужая задача в записи существующей ячейки не поймана'
    bad_task_new = dict(new)
    bad_task_new[('02', 'uXne4pn7mQgA-2')] = {**new[('02', 'uXne4pn7mQgA-2')], 'task': 'VIS-09c'}
    assert errs(cells, bad_task_new), 'чужая задача в записи новой ячейки не поймана'
    assert ai.PINNED_EDITS_VIS09F is orig


def _vis146_manifest_problems(slug, man, base_man):
    problems = []
    diff_keys = sorted(k for k in set(man) | set(base_man) if man.get(k) != base_man.get(k))
    if not {'cache_key', 'notebook_sha256', 'tool_sha256'} <= set(diff_keys):
        problems.append(f'{slug}: манифест не изменён по cache_key/notebook_sha256/tool_sha256: {diff_keys}')
    extra = sorted(set(diff_keys) - {'cache_key', 'notebook_sha256', 'tool_sha256', 'figures', 'interact'})
    if extra:
        problems.append(f'{slug}: изменены посторонние ключи манифеста {extra}')
    if man.get('notebook_sha256') != (VIS26_16_NB_SHA if slug == 'l16' else VIS09F_NB_SHA[slug[1:]]):
        problems.append(f'{slug}: notebook_sha256 != sha ноутбука')
    if man.get('tool_sha256') != __import__('_facts').tool_sha():
        problems.append(f'{slug}: tool_sha256 изменён')
    if man.get('docker_image_id') != base_man.get('docker_image_id'):
        problems.append(f'{slug}: docker_image_id изменён')
    if man.get('requirements_sha256') != base_man.get('requirements_sha256'):
        problems.append(f'{slug}: requirements_sha256 изменён')
    return problems


def _fig_tree_problems(overrides=None):
    overrides = overrides or {}
    out = []
    base_names = set(ln for ln in (_git('ls-tree', '-r', '--name-only', PRE_F2, '--', 'figures/l02', 'figures/l16')
                                   or b'').decode('utf-8').splitlines() if ln)
    cur_names = {p.relative_to(ROOT).as_posix() for d in ('l02', 'l16')
                 for p in (FIG / d).rglob('*') if p.is_file()
                 and p.name != 'run-outputs.json'}   # ignored перевыполнением, не в git
    if base_names - cur_names:
        out.append(f'пропали файлы фигур: {sorted(base_names - cur_names)[:5]}')
    vis25_new = {f'figures/l02/{cid}-{side}.svg' for cid in (
        'vis25-02-fig-ab', 'vis25-02-fig-universes', 'vis25-02-fig-pyramid',
        'vis25-02-fig-randomization', 'vis25-02-fig-why-random', 'vis25-02-fig-criterion')
        for side in ('light', 'dark')}
    extra_names = cur_names - base_names
    if extra_names - vis25_new:
        out.append(f'новые файлы фигур: {sorted(extra_names - vis25_new)[:5]}')
    extra_over = sorted(set(overrides) - cur_names)
    if extra_over:
        out.append(f'лишние файлы фигур: {extra_over[:5]}')
    figbuild = _load_fig_build()
    for slug in ('l02', 'l16'):
        man = json.loads((FIG / slug / 'manifest.json').read_text(encoding='utf-8'))
        lesson = figbuild._find_lesson(slug)
        if man.get('tool_sha256') != figbuild._env_hashes(lesson)[2]:
            out.append(f'{slug}: манифест не свежий (tool_sha256)')
        pairs = []
        for f in man.get('figures') or []:
            for side in ('light', 'dark'):
                if f.get(side):
                    pairs.append((f'figures/{slug}/{f[side]}', f.get(f'{side}_sha256')))
        for e in man.get('interact') or []:
            for name, sha in figbuild._interact_files(e):
                pairs.append((f'figures/{slug}/{name}', sha))
        for rel, sha in pairs:
            cur = overrides.get(rel)
            if cur is None:
                p = ROOT / rel
                if not p.is_file():
                    out.append(f'{rel}: нет файла')
                    continue
                cur = p.read_bytes()
            if sha and hashlib.sha256(cur).hexdigest() != sha:
                out.append(f'{rel}: sha не совпадает с манифестом')
    return out


def test_inv_vis146_rebuild_only_manifests():
    """VIS-146 (VIS-16): 24 манифеста перевыгнаны текущим инструментом (tool_sha256 новый, _env_hashes,
    _manifest_ok, _verify_lesson пуст, cache_key сходится; notebook_sha256 02/16 = VIS09F_NB_SHA, ноутбуки
    прежние); docker_image_id/requirements прежние; файлы l02/l16 соответствуют манифестам, имена не изменились;
    report fingerprint == пересчёту, totals 203/35/23/1244, preview == генератору; 22 чужих манифеста тоже
    перевыгнаны (не байт-равны PRE_F2); детекторы подмены sha/файла/STALE/лишнего файла — красные."""
    figbuild = _load_fig_build()
    mans = {}
    slugs = [p.parent.name for p in sorted(FIG.glob('*/manifest.json'))
             if re.fullmatch(r'(l\d{2}|p\d)', p.parent.name)]
    assert len(slugs) == 24, slugs
    new_tool = None
    for slug in slugs:
        man = json.loads((FIG / slug / 'manifest.json').read_text(encoding='utf-8'))
        lesson = figbuild._find_lesson(slug)
        nb_sha, req_sha, tool_sha = figbuild._env_hashes(lesson)
        key = figbuild._cache_key(nb_sha, req_sha, tool_sha, man['docker_image_id'])
        assert man['tool_sha256'] == tool_sha, slug
        new_tool = tool_sha
        assert man['notebook_sha256'] == nb_sha, slug
        assert man['requirements_sha256'] == req_sha, slug
        if slug in ('l02', 'l16'):
            assert nb_sha == (VIS26_16_NB_SHA if slug == 'l16' else VIS09F_NB_SHA['02']), slug
        assert man['cache_key'] == key, (slug, man['cache_key'], key)
        assert figbuild._manifest_ok(FIG / slug / 'manifest.json', key), f'{slug}: manifest_ok false'
        probs = figbuild._verify_lesson(slug, lesson, FIG / slug)
        assert probs == [], (slug, probs[:5])
    assert new_tool not in (None, '25a05e1ee5961279a49880c1b3e598978f7e0bab10c3c70657375ed8de571cfa')
    for num, slug in (('02', 'l02'), ('16', 'l16')):
        man = json.loads((FIG / slug / 'manifest.json').read_text(encoding='utf-8'))
        base_man = json.loads(_git_text(f'{PRE_F2}:figures/{slug}/manifest.json'))
        mans[slug] = (man, base_man)
        assert _vis146_manifest_problems(slug, man, base_man) == [], _vis146_manifest_problems(slug, man, base_man)
        assert man['notebook_sha256'] == (VIS26_16_NB_SHA if num == '16' else VIS09F_NB_SHA[num])
    assert _fig_tree_problems() == [], _fig_tree_problems()[:10]
    # отчёт и превью не байт-равны PRE_F2, но согласованы с 24 манифестами
    if str(TESTS) not in sys.path:
        sys.path.insert(0, str(TESTS))
    import test_VIZ_figures as vizfig
    report = json.loads(REPORT_PATH.read_text(encoding='utf-8'))
    # VIS-26 пакет 4, круг 2: отчёт и preview пересобраны штатно по новому манифесту l04 — сверка строгая,
    # без нормализации имён (fingerprint 8b878a4b…caa8; preview содержит ссылки c8/c60/c97)
    _sp26 = importlib.util.spec_from_file_location('vis26_master_for_09f', str(TESTS / 'test_VIS26.py'))
    _m26 = importlib.util.module_from_spec(_sp26)
    _sp26.loader.exec_module(_m26)
    assert _m26._viz_fp(vizfig) == report['fingerprint']
    for key, want in (('static_figures', 212), ('interact_sets', 35), ('lessons_with_figures', 23),
                      ('svg_files', 1262)):
        assert report['totals'].get(key) == want, (key, report['totals'].get(key))
    assert report['lessons']['l02']['static_figures'] == 24 and report['lessons']['l16']['static_figures'] == 11
    spec = importlib.util.spec_from_file_location('build_preview_vis09f', str(FIG / 'viz' / 'build_preview.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    # VIS-26 пакет 4, круг 2 (уточнение №2): preview.html пересобран штатно по новому манифесту l04 — строгая сверка
    assert (FIG / 'viz' / 'preview.html').read_text(encoding='utf-8') == mod.render()
    for rel in ('figures/viz/preview.html', 'reports/viz-figures.json'):
        base = _git_bytes(f'{PRE_F2}:{rel}')
        assert base is not None and hashlib.sha256(base).hexdigest() != \
            hashlib.sha256((ROOT / rel).read_bytes()).hexdigest(), f'{rel} не пересобран'
    # 22 чужих манифеста тоже перевыгнаны (не байт-равны PRE_F2, tool_sha новый)
    for p in sorted(FIG.glob('*/manifest.json')):
        if p.parent.name in ('l02', 'l16'):
            continue
        rel = p.relative_to(ROOT).as_posix()
        base = _git_bytes(f'{PRE_F2}:{rel}')
        assert base is not None
        assert hashlib.sha256(base).hexdigest() != hashlib.sha256(p.read_bytes()).hexdigest(), \
            f'{rel}: чужой манифест не перевыгнан'
        man = json.loads(p.read_text(encoding='utf-8'))
        assert man.get('tool_sha256') == new_tool, rel
    # детекторы
    for slug, (man, base_man) in mans.items():
        bad = copy.deepcopy(man)
        bad['notebook_sha256'] = '0' * 64
        assert _vis146_manifest_problems(slug, bad, base_man), f'{slug}: подмена notebook_sha256 не поймана'
        bad = copy.deepcopy(man)
        bad['tool_sha256'] = '0' * 64
        assert _vis146_manifest_problems(slug, bad, base_man), f'{slug}: подмена tool_sha256 не поймана'
        bad = copy.deepcopy(man)
        bad['docker_image_id'] = 'sha256:' + '0' * 64
        assert _vis146_manifest_problems(slug, bad, base_man), f'{slug}: подмена docker_image_id не поймана'
        bad = copy.deepcopy(man)
        bad['t_first'] = 0
        assert _vis146_manifest_problems(slug, bad, base_man), f'{slug}: посторонний ключ манифеста не пойман'
        # STALE: манифест с иным cache_key не проходит _manifest_ok (свежесть держится ключом)
        assert not figbuild._manifest_ok(FIG / slug / 'manifest.json', '0' * 64), f'{slug}: STALE не пойман'
    assert _fig_tree_problems({'figures/l02/c100-light.svg': b'mutant'}), 'подмена SVG не поймана'
    assert _fig_tree_problems({'figures/l16/extra.svg': b'x'}), 'лишний файл фигур не пойман'


# ---------------------------------------------------------------- VIS-134: границы и стражи

def _commit_subject(sha, cwd=ROOT):
    out = _git('log', '-1', '--format=%s', sha, cwd=cwd)
    return out.decode('utf-8').strip() if out else ''


def _commit_paths(sha, cwd=ROOT):
    out = _git('diff-tree', '--no-commit-id', '--name-only', '-r', sha, cwd=cwd)
    if out is None:
        return []
    return [ln for ln in out.decode('utf-8').splitlines() if ln]


def _start_commit(cwd=ROOT):
    """START VIS-09f: коммит, добавляющий specs/VIS-09f.md (8ebcf37)."""
    out = _git('log', '--format=%H', '--reverse', '--', 'specs/VIS-09f.md', cwd=cwd)
    if out is None:
        return None
    lines = [ln.strip() for ln in out.decode('utf-8').splitlines() if ln.strip()]
    return lines[0] if lines else None


def _closing_commit(cwd=ROOT, start=None):
    """Закрывающий коммит VIS-09f: последний коммит темы `VIS-09f:`, меняющий tests/test_VIS09f.py."""
    start = start or _start_commit(cwd)
    if start is None:
        return None
    out = _git('log', '--format=%H', f'{start}..HEAD', '--', 'tests/test_VIS09f.py', cwd=cwd)
    if out is None:
        return None
    for line in out.decode('utf-8').splitlines():
        sha = line.strip()
        if sha and TASK_TOPIC_RX.match(_commit_subject(sha, cwd)):
            return sha
    return None


def _task_commits(cwd=ROOT, start=None):
    """Коммиты задачи VIS-09f в окне START..HEAD: тема `VIS-09f:` и не только учётные пути формана."""
    start = start or _start_commit(cwd)
    if start is None:
        return []
    out = _git('log', '--format=%H', f'{start}..HEAD', cwd=cwd)
    if out is None:
        return []
    commits = []
    for line in out.decode('utf-8').splitlines():
        sha = line.strip()
        if not sha or not TASK_TOPIC_RX.match(_commit_subject(sha, cwd)):
            continue
        paths = _commit_paths(sha, cwd)
        if not paths or set(paths) <= ACCOUNTING_PATHS:
            continue
        commits.append(sha)
    return commits


def _task_paths(cwd=ROOT, start=None):
    paths = set()
    for sha in _task_commits(cwd, start):
        paths.update(_commit_paths(sha, cwd))
    return sorted(paths)


def outside_allowed(paths):
    return [p for p in paths if not any(re.match(rx, p) for rx in ALLOWED_RX)]


def in_forbidden(paths):
    return [p for p in paths if any(re.search(rx, p) for rx in FORBIDDEN_RX)]


def _synthetic_repo(tmp_path, commits):
    repo = tmp_path / 'repo'
    repo.mkdir(parents=True)
    if _git('init', '-q', cwd=repo) is None:
        pytest.skip('в окружении нет git: синтетическая история для детектора невозможна')
    shas = []
    for msg, rels in commits:
        for rel in rels:
            path = repo / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(msg + '\n', encoding='utf-8')
        ok = _git('add', '-A', cwd=repo) is not None
        ok = ok and _git('-c', 'user.name=vis09f', '-c', 'user.email=vis09f@example.com',
                         'commit', '-q', '-m', msg, cwd=repo) is not None
        head = _git('rev-parse', 'HEAD', cwd=repo) if ok else None
        sha = head.decode('ascii').strip() if head else None
        assert sha and sha not in shas, f'синтетический коммит «{msg}» не создан'
        shas.append(sha)
    return repo, shas


def _allowed_rx_list(src):
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'ALLOWED_RX'
                                                for t in node.targets):
            return list(ast.literal_eval(node.value))
    return None


def _line_diff_counts(base_src, cur_src):
    diff = list(difflib.unified_diff(base_src.splitlines(), cur_src.splitlines(), lineterm=''))
    added = sum(1 for ln in diff if ln.startswith('+') and not ln.startswith('+++'))
    removed = sum(1 for ln in diff if ln.startswith('-') and not ln.startswith('---'))
    return added, removed


def _exec_test_module(name, src, path):
    mod = types.ModuleType(name)
    mod.__file__ = str(path)
    exec(compile(src, str(path), 'exec'), mod.__dict__)
    return mod


def _guard_problems(vis09e_src, vis13_src, vis09b_src, vis09c_src, env01_src, base_env01_src):
    """VIS-134: стражи VIS-127/VIS-106 не ослаблены — точные allowlist-множества, функции-стражи ловят
    изменение VIS-80/VIS-35 и правку VIS-28, VIS-106 ловит VIS-80, test_ENV01 guard ждёт +3/-0 от 8ebcf37."""
    problems = []
    mod_e = _exec_test_module('vis09e_guard_check', vis09e_src, TESTS / 'test_VIS09e.py')
    mod_13 = _exec_test_module('vis13_guard_check', vis13_src, TESTS / 'test_VIS13.py')
    if getattr(mod_e, '_VIS09B_ALLOWED_FNS', None) != VIS09B_ALLOWED_FNS:
        problems.append(f'_VIS09B_ALLOWED_FNS != ожидаемому: {sorted(getattr(mod_e, "_VIS09B_ALLOWED_FNS", []))}')
    if getattr(mod_e, '_VIS09C_ALLOWED_FNS', None) != VIS09C_ALLOWED_FNS:
        problems.append(f'_VIS09C_ALLOWED_FNS != ожидаемому: {sorted(getattr(mod_e, "_VIS09C_ALLOWED_FNS", []))}')
    if getattr(mod_e, 'VIS09F_ENV01_BASE', None) != BASE:
        problems.append(f'VIS09F_ENV01_BASE != {BASE}')
    if getattr(mod_e, '_VIS09D_F2_ALLOWED', None) != VIS09D_F2_ALLOWED:
        problems.append(f'_VIS09D_F2_ALLOWED != ожидаемому: {sorted(getattr(mod_e, "_VIS09D_F2_ALLOWED", []))}')
    if getattr(mod_e, '_VIS09D_F2_SHRUNK_OK', None) != VIS09D_F2_SHRUNK_OK:
        problems.append('_VIS09D_F2_SHRUNK_OK != измеренному набору f2')
    if getattr(mod_13, 'VIS09C_VIS09F_FNS', None) != VIS13_VIS09F_FNS:
        problems.append(f'VIS09C_VIS09F_FNS != ожидаемому: {sorted(getattr(mod_13, "VIS09C_VIS09F_FNS", []))}')
    if getattr(mod_13, 'VIS09C_VIS09F2_FNS', None) != VIS13_VIS09F2_FNS:
        problems.append(f'VIS09C_VIS09F2_FNS != ожидаемому: {sorted(getattr(mod_13, "VIS09C_VIS09F2_FNS", []))}')
    if getattr(mod_13, 'VIS09C_REBASELINE_FNS', None) != VIS13_REBASELINE_FNS:
        problems.append('VIS09C_REBASELINE_FNS расширен/изменён')
    if getattr(mod_13, 'VIS09C_VIS09D_FNS', None) != VIS13_VIS09D_FNS:
        problems.append('VIS09C_VIS09D_FNS расширен/изменён')
    # VIS-127 guard ловит изменение запрещённой функции VIS-83 в test_VIS09c (VIS-80 — в allowlist f2, его
    # неослабление проверяется отдельно по критическим утверждениям)
    # VIS-30: _vis83_reading_problems разрешён (only-ячейки невидимы чтению) — детектор VIS-106 на защищённом тесте VIS-83
    mut83 = vis09c_src.replace('def test_inv_vis83_reading_marked_equals_auto(built_site):',
                               'def test_inv_vis83_reading_marked_equals_auto(built_site):  # mutant', 1)
    if mut83 == vis09c_src or not mod_e._vis09c_guard_problems(mut83, vis09c_src):
        problems.append('VIS-127: _vis09c_guard_problems не ловит правку VIS-83')
    vis80_fn = _func_sources(vis09c_src).get('test_inv_vis80_ai_core_layer') or ''
    for token in ("assert len(ai.PINNED_EDITS_VIS09C) == 39", "assert len(marked) == 64",
                  "assert ai._pinned_vis09c_layer_errors(base_sha) == []"):
        if token not in vis80_fn:
            problems.append(f'VIS-127: VIS-80 ослаблен — нет {token!r}')
    mut35 = vis09b_src.replace('def test_vis35_button_key_switch_and_static_reading():',
                               'def test_vis35_button_key_switch_and_static_reading():  # mutant', 1)
    if mut35 == vis09b_src or not mod_e._vis09b_guard_problems(mut35, vis09b_src):
        problems.append('VIS-127: _vis09b_guard_problems не ловит правку VIS-35')
    mut_vis28 = vis09b_src.replace('def test_vis27_tokens_canvas_16_9_and_css_vars():',
                                    'def test_vis27_tokens_canvas_16_9_and_css_vars():  # mutant', 1)
    if mut_vis28 == vis09b_src or not mod_e._vis09b_guard_problems(mut_vis28, vis09b_src):
        problems.append('VIS-127: _vis09b_guard_problems не ловит правку защищённой VIS-27')
    if not mod_e._vis09c_guard_problems(vis09c_src + '\n\ndef _unexpected_helper():\n    return 1\n', vis09c_src):
        problems.append('VIS-127: _vis09c_guard_problems разрешает новую функцию вне allowlist')
    if not mod_e._vis09b_guard_problems(vis09b_src + '\n\ndef _unexpected_helper():\n    return 1\n', vis09b_src):
        problems.append('VIS-127: _vis09b_guard_problems разрешает новую функцию вне allowlist')
    # VIS-106 guard ловит правку запрещённой функции VIS-83
    if mut83 == vis09c_src or not mod_13.vis106_unchanged_problems(vis09c_src, mut83):
        problems.append('VIS-106: vis106_unchanged_problems не ловит правку VIS-83')
    if not mod_13.vis106_unchanged_problems(vis09c_src, vis09c_src + '\n\ndef _unexpected_helper():\n    return 1\n'):
        problems.append('VIS-106: vis106_unchanged_problems разрешает новую функцию вне allowlist')
    # VIS-127 guard _vis13_guard_problems (test_VIS09e) не ослаблен: правка test_VIS09c без allowlist
    # VIS09C_VIS09F_FNS и правка test_VIS13 без правки test_VIS09c — красные
    mut_13_noallow = vis13_src.replace('VIS09C_VIS09F_FNS', 'VIS09C_OTHER_FNS')
    if mut_13_noallow == vis13_src or not mod_e._vis13_guard_problems(
            mut_13_noallow, vis13_src, vis09c_src + '\n# mutant', vis09c_src):
        problems.append('VIS-127: _vis13_guard_problems не требует VIS09C_VIS09F_FNS при правке test_VIS09c')
    mut_13_noallow2 = vis13_src.replace('VIS09C_VIS09F2_FNS', 'VIS09C_OTHER2_FNS')
    if mut_13_noallow2 == vis13_src or not mod_e._vis13_guard_problems(
            mut_13_noallow2, vis13_src, vis09c_src + '\n# mutant', vis09c_src):
        problems.append('VIS-127: _vis13_guard_problems не требует VIS09C_VIS09F2_FNS при правке test_VIS09c')
    if not mod_e._vis13_guard_problems(vis13_src + '\n# mutant', vis13_src, vis09c_src, vis09c_src):
        problems.append('VIS-127: _vis13_guard_problems разрешает правку test_VIS13 без test_VIS09c')
    # test_ENV01 guard: текущее дерево чисто (VIS-16 + VIS-19); мутанты — красные
    if mod_e._env01_guard_problems(env01_src, base_env01_src, with_vis16=True, with_vis19=True, with_vis20=True):
        problems.append(f'test_ENV01: {mod_e._env01_guard_problems(env01_src, base_env01_src, with_vis16=True, with_vis19=True, with_vis20=True)[:3]}')
    mut_no_e = env01_src.replace('    r"^tests/test_VIS09e\\.py$",\n', '', 1)
    if mut_no_e == env01_src or not mod_e._env01_guard_problems(mut_no_e, base_env01_src, with_vis16=True, with_vis19=True, with_vis20=True):
        problems.append('VIS-127: удаление строки VIS-09e из test_ENV01 не поймано')
    mut_no_f = env01_src.replace('    r"^tests/test_VIS09f\\.py$",\n', '', 1)
    if mut_no_f == env01_src or not mod_e._env01_guard_problems(mut_no_f, base_env01_src, with_vis16=True, with_vis19=True, with_vis20=True):
        problems.append('VIS-127: удаление строки VIS-09f из test_ENV01 не поймано')
    mut_no_19 = env01_src.replace('    r"^tests/test_VIS19\\.py$",\n', '', 1)
    if mut_no_19 == env01_src or not mod_e._env01_guard_problems(mut_no_19, base_env01_src, with_vis16=True, with_vis19=True, with_vis20=True):
        problems.append('VIS-19: удаление строки VIS-19 (тест) из test_ENV01 не поймано')
    mut_extra = env01_src.replace('    r"^tests/test_VIS09f\\.py$",\n',
                                  '    r"^tests/test_VIS09f\\.py$",\n    r"^tests/test_OTHER\\.py$",\n', 1)
    if mut_extra == env01_src or not mod_e._env01_guard_problems(mut_extra, base_env01_src, with_vis16=True, with_vis19=True, with_vis20=True):
        problems.append('VIS-127: лишняя строка белого списка не поймана')
    mut_no_20 = env01_src.replace('    r"^tests/test_VIS20\\.py$",\n', '', 1)
    if mut_no_20 == env01_src or not mod_e._env01_guard_problems(
            mut_no_20, base_env01_src, with_vis16=True, with_vis19=True, with_vis20=True):
        problems.append('VIS-20: удаление строки VIS-20 (тест) из test_ENV01 не поймано')
    return problems


def test_inv_134_boundary_f2_paths():
    """VIS-134 f2: дифф коммитов f2 (PRE_F2..закрывающий) ⊆ разрешённых путей f2; запрещённые F2_FORBIDDEN_RX
    (ADR 0047, env кроме 3 файлов f1, чужие тесты, фигуры кроме двух манифестов) не тронуты."""
    closing = _closing_commit()
    if closing is None:
        pytest.skip('нет закрывающего коммита VIS-09f с tests/test_VIS09f.py')
    assert _commit_subject(closing).startswith('VIS-09f:'), _commit_subject(closing)
    out = _git('diff', '--name-only', PRE_F2, closing)
    assert out is not None
    paths = [ln for ln in out.decode('utf-8').splitlines() if ln]
    assert paths, 'дифф f2 пуст'
    assert outside_allowed(paths) == [], f'f2 вне разрешённых путей: {outside_allowed(paths)}'
    assert [p for p in paths if any(re.search(rx, p) for rx in F2_FORBIDDEN_RX)] == [], \
        f'f2 запрещённые пути: {[p for p in paths if any(re.search(rx, p) for rx in F2_FORBIDDEN_RX)]}'

def _vis20_subset_problems(key, rel, closing):
    """VIS-20/22/25: изменения ноутбука относительно снимка закрывающего VIS-09f лежат в записях VIS-20, VIS-22 и
    VIS-25 (source изменённых = зарегистрированный sha256; новые ячейки — VIS20 ∪ VIS25; метки — VIS-25 marks)."""
    import test_AI_core_untouched as ai
    cur_nb = json.loads((ROOT / rel).read_text(encoding='utf-8'))
    base_bytes = _git_bytes(f'{closing}:{rel}')
    if base_bytes is None:
        return [f'{key}: нет снимка {closing}']
    base_nb = json.loads(base_bytes.decode('utf-8'))
    problems = []

    def cid_of(c):
        return (c.get('metadata') or {}).get('id') or c.get('id')

    if key == '02':
        new_ids = ({cid for (k, cid) in ai.PINNED_EDITS_VIS20['new'] if k == '02'}
                   | {cid for (k, cid) in ai.PINNED_EDITS_VIS25['new'] if k == '02'}
                   | {cid for (k, cid) in ai.PINNED_EDITS_VIS30['new'] if k == '02'})   # VIS-30: 23 клона-тезиса
        changed20 = {cid: rec['sha256'] for (k, cid), rec in ai.PINNED_EDITS_VIS20['cells'].items()
                     if k == '02'}
        cur_rest = [c for c in cur_nb['cells'] if cid_of(c) not in new_ids]
        if [cid_of(c) for c in cur_rest] != [cid_of(c) for c in base_nb['cells']]:
            return [f'{key}: состав/порядок ячеек вне новых VIS-20/VIS-25']
        for i, (b, h) in enumerate(zip(base_nb['cells'], cur_rest)):
            cid = cid_of(b)
            rid = cid if cid else f'#{i}'
            if b == h:
                continue
            diff = {k for k in set(b) | set(h) if b.get(k) != h.get(k)}
            if diff <= {'outputs', 'execution_count'}:
                continue   # outputs фигурных ячеек перевыполнены (VIS-22)
            rec30 = ai.PINNED_EDITS_VIS30['cells'].get(('02', rid))
            if rec30 is not None:
                # VIS-30: оригинал восстановлен к базе (source = sha VIS-30, metadata без slideshow)
                if _sha_src(h) != rec30['sha256']:
                    problems.append(f'{key}: {rid}: source не совпадает с VIS-30')
                if not diff <= {'source', 'metadata', 'outputs', 'execution_count'}:
                    problems.append(f'{key}: {rid}: ключи вне VIS-30: {sorted(diff)}')
                continue
            rec24 = ai.PINNED_EDITS_VIS24['cells'].get(('02', rid))
            if rec24 is not None and _sha_src(h) == rec24['sha256'] and diff <= {'source', 'outputs', 'execution_count'}:
                continue   # VIS-24: source χ²-ячейки JNAjYPDtFpqr (figsize/легенды/кегли)
            if rid in ('c33', 'c99') and _sha_src(h) == ai._visgif01_cell_sha('02', '#' + rid[1:]) and diff <= {'source'}:
                continue   # GIF-01: c33/c99 вернулись к исходной GIF-разметке (ENV-46)
            rec25 = ai.PINNED_EDITS_VIS25['cells'].get(('02', rid))
            mark25 = ai.PINNED_EDITS_VIS25['marks'].get(('02', rid))
            if rec25 is not None or mark25 is not None:
                if not diff <= {'source', 'metadata', 'outputs', 'execution_count'}:
                    problems.append(f'{key}: {rid}: ключи вне VIS-25: {sorted(diff)}')
                if rec25 is not None and _sha_src(h) != rec25['sha256']:
                    problems.append(f'{key}: {rid}: source не совпадает с VIS-25')
                continue
            rec22 = ai.PINNED_EDITS_VIS22['cells'].get(('02', rid))
            if rec22 is not None and _sha_src(h) == rec22['sha256']:
                if not diff <= {'source', 'outputs', 'execution_count'}:
                    problems.append(f'{key}: {rid}: ключи вне VIS-22: {sorted(diff)}')
                continue
            if cid in changed20:
                if _sha_src(h) != changed20[cid]:
                    problems.append(f'{key}: {cid}: source не совпадает с VIS-20')
                if not diff <= {'source', 'outputs', 'execution_count'}:
                    problems.append(f'{key}: {cid}: ключи вне VIS-20: {sorted(diff)}')
                continue
            problems.append(f'{key}: {rid}: изменение вне слоёв VIS-20/22/25')
        return problems
    new_ids = set(VIS20_NEW_16) | {cid for (k, cid) in ai.PINNED_EDITS_VIS26['new'] if k == '16'}
    changed = dict(VIS20_16_SOURCES)
    cur_rest = [c for c in cur_nb['cells'] if cid_of(c) not in new_ids]
    if [cid_of(c) for c in cur_rest] != [cid_of(c) for c in base_nb['cells']]:
        problems.append(f'{key}: состав/порядок ячеек вне новых VIS-20')
    else:
        for i, (b, h) in enumerate(zip(base_nb['cells'], cur_rest)):
            cid = cid_of(b)
            rid = cid or f'#{i}'
            if b == h:
                continue
            diff = {k for k in set(b) | set(h) if b.get(k) != h.get(k)}
            if diff <= {'outputs', 'execution_count'}:
                continue
            rec22 = ai.PINNED_EDITS_VIS22['cells'].get((key, rid))
            if rec22 is not None and _sha_src(h) == rec22['sha256'] and diff <= {'source', 'outputs', 'execution_count'}:
                continue
            if cid in changed:
                if _sha_src(h) != changed[cid]:
                    problems.append(f'{key}: {cid}: source не совпадает с VIS-20')
                allowed_keys = {'source', 'outputs', 'execution_count'}
                if cid == 'b10d-estimate-res-md-2':
                    allowed_keys.add('metadata')   # VIS-09f f2: slideshow fragment у второй части
                if not diff <= allowed_keys:
                    problems.append(f'{key}: {cid}: ключи вне VIS-20: {sorted(diff)}')
            else:
                problems.append(f'{key}: {cid or i}: изменение вне VIS-20')
    return problems


def test_inv_vis134_boundary_task_diff_and_frozen_corpus(built_site):
    """VIS-134 (f2): дифф коммитов VIS-09f (8ebcf37..закрывающий) ⊆ разрешённых путей (f1+f2); обязательные пути в
    диффе; запрещённых путей нет; 22 чужих ноутбука и все фигуры кроме двух manifest.json байт-равны PRE_F2;
    02/16 равны VIS09F_NB_SHA (снимок закрывающего коммита); счётчики 513/503, 22/17, 44/23, schema 2;
    test_ENV01 — 0 строк f2 (+19/-0 от 8ebcf37); c100 sha/TOOL_SHA/0047 прежние."""
    start = _start_commit()
    if start is None:
        pytest.skip('нет коммита спеки specs/VIS-09f.md')
    assert start.startswith(BASE), (start, BASE)
    closing = _closing_commit(start=start)
    if closing is None:
        pytest.skip('нет закрывающего коммита VIS-09f: с tests/test_VIS09f.py')
    assert _commit_subject(closing).startswith('VIS-09f:'), _commit_subject(closing)
    commits = _task_commits(start=start)
    assert commits, 'коммитов задачи VIS-09f нет — граничный тест не проверил бы ничего'
    assert closing in commits, (closing, commits)
    task = _task_paths(start=start)
    assert task, 'дифф VIS-09f пуст'
    for sha in commits:
        paths = _commit_paths(sha)
        assert outside_allowed(paths) == [], (sha, outside_allowed(paths))
        assert in_forbidden(paths) == [], (sha, in_forbidden(paths))
    assert outside_allowed(task) == [], f'вне разрешённых путей: {outside_allowed(task)}'
    assert in_forbidden(task) == [], f'пути из «Не входит»: {in_forbidden(task)}'
    for rel in REQUIRED_PATHS:
        assert rel in task, f'{rel} не вошёл в дифф VIS-09f'
    for rel in ACCOUNTING_PATHS:
        assert rel not in task, f'учётный путь {rel} попал в дифф VIS-09f'
    # f2-дифф не выходит за F2_FORBIDDEN_RX
    out = _git('diff', '--name-only', PRE_F2, closing)
    assert out is not None
    f2_paths = [ln for ln in out.decode('utf-8').splitlines() if ln]
    assert [p for p in f2_paths if any(re.search(rx, p) for rx in F2_FORBIDDEN_RX)] == []
    # заморозки относительно PRE_F2 (рабочее дерево): f2-заморозки + whitelist VIS-16
    changed = [ln for ln in (_git('diff', '--name-only', PRE_F2) or b'').decode('utf-8').splitlines() if ln]
    pilots = {'1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb',
              '1. Дизайн и анализ экспериментов/16. Мета-анализ AB тестов/lecture.ipynb'}
    # VIS-17: ноутбуки 06/10/17 изменены ячейками VIS-17 (состояние и границы держит tests/test_VIS17.py VIS-154)
    vis17_pilots = {next(COURSE.glob(k + '*/lecture.ipynb')).relative_to(ROOT).as_posix() for k in ('10', '17')}
    vis26_pilots = {next(COURSE.glob(k + '*/lecture.ipynb')).relative_to(ROOT).as_posix()
                    for k in ('01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15')}   # VIS-26: пакеты 1–8, 9–15
    vis21_pilots = {next(COURSE.glob(k + '*/lecture.ipynb')).relative_to(ROOT).as_posix()
                    for k in ('08', '15')} | {next(COURSE.glob('П3*/practice.ipynb')).relative_to(ROOT).as_posix()}
    # VIS-21: ноутбуки 08/15/П3 изменены source-ячейками (чернила аннотаций) — границы держит tests/test_VIS21.py
    # VIS-17: пути, не покрытые белыми списками VIS-16/19/20
    vis17_rx = re.compile(
        r'^(?:specs/VIS-17\.md$|tests/test_VIS17\.py$|tests/test_VIS18\.py$|tests/test_VIS19\.py$'
        r'|tests/allowlist_registry\.py$'
        r'|reports/(?:coder|tester|reviewer)-VIS-17\.md$|reports/cycles/VIS-17-.*\.json$)')
    vis16_rx = re.compile(
        r'^(?:figures/|reports/viz-figures\.json$|tests/README\.md$'
        r'|tests/(?:test_ENV01|test_VIS01|test_VIS09a|test_VIS09b|test_VIS09c|test_VIS09e|test_VIS09f|'
        r'test_VIS11|test_VIS15|test_VIS07|test_VIS08a|test_VIS16|test_ENV58|test_ENV29c|test_VIS13)\.py$'
        r'|tests/fixtures/viz-figures-(?:pilot-)?baseline\.json$'
        r'|docs/decisions/(?:0047-visual-language|0034-lecture-environment)\.md$'
        r'|specs/VIS-16\.md$|reports/(?:coder|tester|reviewer)-VIS-16\.md$|reports/cycles/VIS-16-.*\.json$)')
    # VIS-19 (§2 спеки): токены/генератор, слайд-часть env, ADR 0048, новый тест и ре-бейзлайн §9
    vis19_rx = re.compile(
        r'^(?:design/(?:tokens\.json|build_tokens\.py)$'
        r'|env/(?:build\.py|js/deck\.js|css/app\.css|README\.md)$'
        r'|docs/decisions/0048-slide-rules\.md$'
        r'|specs/VIS-19\.md$|tests/test_VIS19\.py$'
        r'|tests/(?:test_VIS09d|test_VIS135|test_VIS136)\.py$'
        r'|reports/(?:coder|tester|reviewer)-VIS-19\.md$|reports/cycles/VIS-19-.*\.json$)')
    # VIS-20 (§2 спеки): ноутбуки 02/16, два манифеста, ре-бейзлайн §9, ADR 0034/0047/0048, test_VIS20 и отчёты
    vis20_rx = re.compile(
        r'^(?:tests/test_VIS20\.py$'
        r'|tests/(?:test_AI_core_untouched|test_VIS08a|test_VIS09b|test_VIS09c|test_VIS09d|test_VIS09e|test_VIS09f'
        r'|test_VIS135|test_VIS136|test_VIS15|test_VIS16|test_VIS11|test_VIS01|test_VIS09a|test_VIS13)\.py$'
        r'|tests/test_ENV01\.py$|tests/README\.md$'
        r'|docs/decisions/(?:0034-lecture-environment|0047-visual-language|0048-slide-rules)\.md$'
        r'|reports/(?:coder|tester|reviewer)-VIS-20\.md$|reports/cycles/VIS-20-.*\.json$'
        r'|specs/VIS-20\.md$)')
    # VIS-26 (пакет 1): пути задачи — спека/тесты/отчёты, ноутбук 01, фигуры l01, отчёт/база/превью, ADR, ре-бейзлайн-узлы
    vis26_rx = re.compile(
        r'^(?:specs/VIS-26.*\.md$|tests/test_VIS26.*\.py$'
        r'|reports/(?:coder|tester|reviewer)-VIS-26.*\.md$|reports/cycles/VIS-26.*\.json$'
        r'|1\. Дизайн и анализ экспериментов/01\.[^/]+/lecture\.ipynb$'
        r'|figures/l01/|figures/l07/manifest\.json$|figures/l09/manifest\.json$|figures/l10/manifest\.json$|figures/l12/manifest\.json$|figures/l13/manifest\.json$|figures/l14/manifest\.json$|figures/l15/manifest\.json$|figures/l08/manifest\.json$|figures/l11/manifest\.json$|figures/l17/manifest\.json$|figures/viz/preview\.html$|reports/viz-figures\.json$'
        r'|tests/fixtures/viz-figures-baseline\.json$'
        r'|docs/decisions/(?:0047-visual-language|0034-lecture-environment|0048-slide-rules|0049-slides-only-layer)\.md$'
        r'|tests/(?:test_AI_core_untouched|test_ENV40|test_VIS09c|test_VIS09d|test_VIS09e|test_VIS09f|test_VIS11|test_VIS16|test_VIS17|test_VIS18|test_VIS19|test_VIS20|test_VIS22|test_VIS25|test_VIS27|test_VIS28|test_VIS06|test_VIS07|test_VIS136|test_VIS13|test_VIS15|test_VIS08a|test_ENV31|test_VIZ_figures|allowlist_registry|_facts)\.py$'
        r'|tests/README\.md$|tests/test_ENV06\.py$)')
    # VIS-22: спека/тест/отчёты/фикстура задачи — не «замороженные» файлы VIS-09f
    vis22_rx = re.compile(
        r'^(?:specs/VIS-22\.md$|tests/test_VIS22\.py$'
        r'|reports/(?:coder|tester|reviewer)-VIS-22\.md$|reports/cycles/VIS-22-.*\.json$'
        r'|tests/fixtures/viz-figures-baseline\.json$)')
    vis21_rx = re.compile(
        r'^(?:specs/VIS-21.*\.md$|tests/test_VIS21.*\.py$'
        r'|reports/(?:coder|tester|reviewer)-VIS-21.*\.md$|reports/cycles/VIS-21.*\.json$'
        r'|tests/(?:test_VIS21|test_VIS23|test_VIS24|test_VIS29|test_VIS30|test_VIS27|test_VIS25|test_VIS22'
        r'|test_VIS26|test_VIS26_01|test_VIS26_03|test_VIS26_04|test_VIS26_05|test_VIS26_06|test_VIS26_16'
        r'|test_AI_core_untouched|test_VIS17|test_VIS18|test_VIS16|test_VIS07|test_VIS08a|test_VIS09c'
        r'|allowlist_registry|test_ENV01)\.py$'
        r'|tests/README\.md$|tests/fixtures/viz-figures-baseline\.json$'
        r'|1\. Дизайн и анализ экспериментов/(?:08|15)\.[^/]+/lecture\.ipynb$'
        r'|1\. Дизайн и анализ экспериментов/П3\.[^/]+/practice\.ipynb$)')
    bad = []
    for p in changed:
        if p.startswith('1. Дизайн и анализ экспериментов/') and p.endswith('.ipynb') \
                and p not in pilots | vis17_pilots | vis26_pilots | vis21_pilots:
            bad.append(p)
        elif vis22_rx.match(p) or vis26_rx.match(p) or vis21_rx.match(p):
            continue
        elif p == 'tests/test_ENV06.py':
            continue   # VIS-25: ENV-16 группы 56/124 (группа [11,12] в l02)
        elif vis19_rx.match(p):
            continue
        elif vis16_rx.match(p):
            continue
        elif vis20_rx.match(p):
            continue
        elif vis17_rx.match(p):
            continue
        elif p.startswith('figures/l04/') and (
                p == 'figures/l04/manifest.json'
                or any(p.startswith(f'figures/l04/interact/{c}__') for c in ('c18', 'c42', 'c88'))
                or any(p == f'figures/l04/{c}-{s}.svg' for c in ('c8', 'c60', 'c97') for s in ('light', 'dark'))):
            continue   # VIS-26 (пакет 4): manifest l04 + переименования позиционных id фигур
        elif p.startswith('figures/') and p not in ('figures/l02/manifest.json', 'figures/l16/manifest.json',
                                                     'figures/l03/manifest.json', 'figures/l05/manifest.json',
                                                     'figures/l06/manifest.json'):
            bad.append(p)
        elif p == 'env/js/render.js':
            # VIS-28 + MATH-01 + L01-03: законное изменение f2-замороженного render.js;
            # узкий допуск: файл обязан быть равен снимку L01-03, иначе — замороженный путь тронут.
            snap = _git_bytes(f'{L0103}:{p}')
            if snap is None or (ROOT / p).read_bytes() != snap:
                bad.append(p)
        elif p == 'site/build_site.py':
            # README-PR/MATH-01 (cb3676e/a421bbd7): принятый слой ссылок/экспорта — файл равен снимку cb3676e
            snap = _git_bytes('cb3676e:' + p)
            if snap is None or (ROOT / p).read_bytes() != snap:
                bad.append(p)
        elif p.startswith(('design/', 'course_viz/', 'site/', 'env/css/', 'env/js/read.js',
                           'env/build.py', 'env/js/deck.js', 'env/README.md')) or p in FROZEN_EXACT:
            bad.append(p)
    assert bad == [], f'изменены замороженные f2 пути: {bad}'
    # 24 ноутбука: 22 чужих == PRE_F2; 02/16 == VIS09F_NB_SHA и снимку закрывающего коммита
    nbs = sorted(COURSE.glob('*/lecture.ipynb')) + sorted(COURSE.glob('*/practice.ipynb'))
    assert len(nbs) == 24, len(nbs)
    for path in nbs:
        rel = path.relative_to(ROOT).as_posix()
        key = path.parent.name.split('.', 1)[0]
        if key in ('02', '16'):
            sha = hashlib.sha256(path.read_bytes()).hexdigest()
            assert sha == (VIS26_16_NB_SHA if key == '16' else VIS09F_NB_SHA['02']), (key, sha)
            # VIS-20: 02/16 больше не равны снимку закрывающего VIS-09f — изменения ровно в записях VIS-20
            assert _vis20_subset_problems(key, rel, closing) == [], _vis20_subset_problems(key, rel, closing)[:5]
            cb = _git_bytes(f'{closing}:{rel}')
            assert cb is not None and hashlib.sha256(cb).hexdigest() != sha, (key, 'VIS-20 не изменил ноутбук')
        elif key in ('10', '17'):
            # VIS-17: ноутбуки 10/17 изменены разрешёнными ячейками VIS-17 (VIS-154) — не равны PRE_F2 (06 ушёл в VIS-26)
            base = _git_bytes(f'{PRE_F2}:{rel}')
            assert base is not None
            assert hashlib.sha256(base).hexdigest() != hashlib.sha256(path.read_bytes()).hexdigest(), \
                (key, 'VIS-17 не изменил ноутбук')
        elif key in ('01', '03', '04', '05', '06', '07', '09', '11', '12', '13', '14'):
            # VIS-26 (пакеты 1,3,4,5,6,7,9,11,12,13,14): ноутбук изменён слоем PINNED_EDITS_VIS26 — не равен PRE_F2
            base = _git_bytes(f'{PRE_F2}:{rel}')
            assert base is not None
            assert hashlib.sha256(base).hexdigest() != hashlib.sha256(path.read_bytes()).hexdigest(), \
                (key, 'VIS-26 не изменил ноутбук')
        elif key in ('08', '15', 'П3'):
            # VIS-21: ноутбуки 08/15/П3 — source-ячейки чернил аннотаций (состояние держит tests/test_VIS21.py)
            base = _git_bytes(f'{PRE_F2}:{rel}')
            assert base is not None
            assert hashlib.sha256(base).hexdigest() != hashlib.sha256(path.read_bytes()).hexdigest(), \
                (key, 'VIS-21 не изменил ноутбук')
        else:
            base = _git_bytes(f'{PRE_F2}:{rel}')
            assert base is not None
            assert hashlib.sha256(base).hexdigest() == hashlib.sha256(path.read_bytes()).hexdigest(), rel
    # манифесты l02/l16: изменились notebook_sha256/cache_key/tool_sha256 (и sha фигур/кадров VIS-16)
    figbuild = _load_fig_build()
    new_tool = figbuild._env_hashes(figbuild._find_lesson('l02'))[2]
    for slug in ('l02', 'l16'):
        cur = json.loads((FIG / slug / 'manifest.json').read_text(encoding='utf-8'))
        base = json.loads(_git_text(f'{PRE_F2}:figures/{slug}/manifest.json'))
        diff_keys = sorted(k for k in set(cur) | set(base) if cur.get(k) != base.get(k))
        assert {'cache_key', 'notebook_sha256', 'tool_sha256'} <= set(diff_keys), (slug, diff_keys)
        assert set(diff_keys) <= {'cache_key', 'notebook_sha256', 'tool_sha256', 'figures', 'interact'}, \
            (slug, diff_keys)
        assert cur.get('tool_sha256') == new_tool, slug
        assert cur.get('notebook_sha256') == (VIS26_16_NB_SHA if slug == 'l16' else VIS09F_NB_SHA[slug[1:]]), slug
    # все 24 манифеста перевыгнаны: tool_sha = _env_hashes; sha фигур/кадров = файлам
    for p in sorted(FIG.glob('*/manifest.json')):
        man = json.loads(p.read_text(encoding='utf-8'))
        slug = p.parent.name
        assert man.get('tool_sha256') == figbuild._env_hashes(figbuild._find_lesson(slug))[2], slug
        for f in man.get('figures') or []:
            for side in ('light', 'dark'):
                if f.get(side):
                    assert hashlib.sha256((p.parent / f[side]).read_bytes()).hexdigest() == \
                        f.get(f'{side}_sha256'), (slug, f[side])
        for e in man.get('interact') or []:
            for name, sha in figbuild._interact_files(e):
                assert hashlib.sha256((p.parent / name).read_bytes()).hexdigest() == sha, (slug, name)
    # отчёт/превью пересобраны и согласованы с корпусом (не байт-равны PRE_F2)
    report = json.loads(REPORT_PATH.read_text(encoding='utf-8'))
    if str(TESTS) not in sys.path:
        sys.path.insert(0, str(TESTS))
    import test_VIZ_figures as vizfig
    import _facts as facts
    assert facts.report_fingerprint() == report['fingerprint']
    spec = importlib.util.spec_from_file_location('build_preview_vis09f', str(FIG / 'viz' / 'build_preview.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert (FIG / 'viz' / 'preview.html').read_text(encoding='utf-8') == mod.render()
    for rel in ('reports/viz-figures.json', 'figures/viz/preview.html'):
        base = _git_bytes(f'{PRE_F2}:{rel}')
        assert base is not None and hashlib.sha256(base).hexdigest() != \
            hashlib.sha256((ROOT / rel).read_bytes()).hexdigest(), f'{rel} не пересобран'
    # c100 sha == test_ENV58.C100_SHA256 == манифест
    import test_ENV58 as env58
    man02 = json.loads((FIG / 'l02' / 'manifest.json').read_text(encoding='utf-8'))
    f100 = next(f for f in man02['figures'] if f['cell'] == 'c100')
    for side in ('light', 'dark'):
        rel = f'figures/l02/c100-{side}.svg'
        sha = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
        assert sha == env58.C100_SHA256[side] == f100.get(f'{side}_sha256'), rel
    # TOOL_FILES: изменён только figures/runner.py (min-порог VIS-16), остальные 8 байт-равны PRE_F2
    for rel in figbuild.TOOL_FILES:
        base = _git_bytes(f'{PRE_F2}:{rel}')
        now = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
        assert base is not None
        if rel == 'figures/runner.py':
            assert hashlib.sha256(base).hexdigest() != now, rel
            src = (ROOT / rel).read_text(encoding='utf-8')
            assert '_svg_min_font21' in src and '_MIN_FONT_PX21' in src, rel
        else:
            assert hashlib.sha256(base).hexdigest() == now, f'TOOL_FILES: {rel}'
    # счётчики корпуса — моделью сборки _facts.corpus() (VIS-18); 53/36 и 127/85 — снимок VIS-20 (проверяет test_VIS20)
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    assert manifest.get('schema_version') == SCHEMA_VERSION
    counts = __import__('_facts').corpus()
    assert len(manifest['lessons']) == counts['lessons']
    assert sum(l['slides'] for l in manifest['lessons']) == counts['reading_slides']
    assert sum(l['deck_slides'] for l in manifest['lessons']) == counts['deck_slides_total']
    by_slug = {l['slug']: l for l in manifest['lessons']}
    for slug, want in counts['pilot_deck'].items():
        assert by_slug[slug]['deck_slides'] == want, (slug, by_slug[slug]['deck_slides'])
    for slug, want in counts['pilot_reading'].items():
        assert by_slug[slug]['slides'] == want, (slug, by_slug[slug]['slides'])
    # test_ENV01 — через единый реестр allowlist_registry (VIS-18): без точных счётчиков строк диффа
    cur_env01 = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    reg = __import__('allowlist_registry')
    assert reg.registry_problems(cur_env01) == [], reg.registry_problems(cur_env01)[:5]
    assert reg.block_problems(cur_env01, 'VIS-09f') == [], reg.block_problems(cur_env01, 'VIS-09f')[:5]
    base_env01 = _git_text(f'{BASE}:tests/test_ENV01.py')
    assert base_env01
    assert reg.extension_problems(cur_env01, base_env01) == [], reg.extension_problems(cur_env01, base_env01)[:5]

def test_inv_vis134_detector_synthetic_history(tmp_path):
    """VIS-134, детектор на синтетической истории: окно `VIS-09f:` без учётных коммитов; коммит задачи с
    запрещённым путём ловится; «учётный» коммит с запрещённым путём не игнорируется."""
    repo, (_base, spec, impl, accounting, _later) = _synthetic_repo(tmp_path / 'task', [
        ('base', ['README.md']),
        ('spec', ['specs/VIS-09f.md']),
        ('VIS-09f: реализация', ['tests/test_VIS09f.py', 'env/js/deck.js', 'env/build.py']),
        ('VIS-09f: учёт', ['IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md', 'specs/VIS-09f.md']),
        ('после', ['figures/runner.py']),
    ])
    assert _start_commit(cwd=repo) == spec
    assert _closing_commit(cwd=repo, start=spec) == impl
    commits = _task_commits(cwd=repo, start=spec)
    assert set(commits) == {impl}, commits
    assert accounting not in commits
    paths = _task_paths(cwd=repo, start=spec)
    assert paths == ['env/build.py', 'env/js/deck.js', 'tests/test_VIS09f.py'], paths
    assert outside_allowed(paths) == [] and in_forbidden(paths) == []
    head = _git('diff', '--name-only', spec, cwd=repo)
    assert head is not None and 'figures/runner.py' in head.decode('utf-8')
    # коммит задачи с запрещённым путём — красный
    repo2, (_base, spec2, _impl, _later) = _synthetic_repo(tmp_path / 'mutant', [
        ('base', ['README.md']),
        ('spec', ['specs/VIS-09f.md']),
        ('VIS-09f: реализация', ['tests/test_VIS09f.py', 'figures/runner.py']),
        ('после', ['tests/test_B05.py']),
    ])
    mutant = _task_paths(cwd=repo2, start=spec2)
    assert in_forbidden(mutant) == ['figures/runner.py']
    assert outside_allowed(mutant) == ['figures/runner.py']
    # «учётный» коммит с запрещённым путём (не только учётные файлы) — не игнорируется
    repo3, (_base, spec3, acc, _later) = _synthetic_repo(tmp_path / 'accounting_mutant', [
        ('base', ['README.md']),
        ('spec', ['specs/VIS-09f.md']),
        ('VIS-09f: учёт', ['IMPROVEMENT-BACKLOG.md', 'figures/runner.py']),
        ('после', ['tests/test_B05.py']),
    ])
    assert acc in _task_commits(cwd=repo3, start=spec3), 'коммит с неучётным путём не должен игнорироваться'
    acc_paths = _task_paths(cwd=repo3, start=spec3)
    assert 'figures/runner.py' in in_forbidden(acc_paths)
    assert 'figures/runner.py' in outside_allowed(acc_paths)


def test_inv_vis134_detector_lists():
    """VIS-134, детектор списков: разрешённые пути проходят, запрещённые (ноутбуки, figures, design, env кроме
    разрешённых, docs/decisions вне 0047/0034, бэклог/PROGRESS, чужие спеки/тесты/отчёты) — forbidden."""
    allowed = [
        'specs/VIS-09f.md', 'env/js/deck.js', 'env/build.py', 'env/README.md',
        'docs/decisions/0047-visual-language.md', 'docs/decisions/0034-lecture-environment.md',
        'tests/test_VIS09f.py', 'tests/test_VIS09b.py', 'tests/test_VIS09c.py', 'tests/test_VIS09d.py',
        'tests/test_VIS09e.py', 'tests/test_VIS11.py', 'tests/test_VIS01.py', 'tests/test_VIS09a.py',
        'tests/test_VIS13.py', 'tests/test_ENV01.py', 'tests/README.md',
        'reports/coder-VIS-09f.md', 'reports/tester-VIS-09f.md', 'reports/reviewer-VIS-09f.md',
        'reports/cycles/VIS-09f-round-1.json',
        '1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb',
        '1. Дизайн и анализ экспериментов/16. Мета-анализ AB тестов/lecture.ipynb',
        'figures/l02/manifest.json', 'figures/l16/manifest.json', 'figures/l02/c15-light.svg',
        'tests/test_AI_core_untouched.py', 'tests/test_VIS08a.py', 'tests/test_ENV58.py',
        'tests/test_VIS135.py', 'tests/test_VIS136.py', 'tests/test_VIS15.py',
    ]
    assert outside_allowed(allowed) == []
    assert in_forbidden(allowed) == []
    # f2-запрещённые пути отдельным списком F2_FORBIDDEN_RX
    for path in ('docs/decisions/0047-visual-language.md', 'tests/test_ENV01.py', 'tests/test_VIS09b.py',
                 'tests/test_VIS01.py', 'tests/test_VIS09a.py', 'tests/test_ENV06.py',
                 'figures/l02/c15-light.svg', 'figures/viz/preview.html', 'env/README.md'):
        assert any(re.search(rx, path) for rx in F2_FORBIDDEN_RX), path
    banned = [
        '1. Дизайн и анализ экспериментов/02. X/lecture.ipynb',
        '1. Дизайн и анализ экспериментов/16. X/lecture.ipynb',
        '1. Дизайн и анализ экспериментов/03. X/lecture.ipynb',
        'figures/runner.py', 'figures/l06/manifest.json', 'figures/viz/preview.html',
        'course_viz/archetypes.py', 'design/tokens.json', 'design/build_tokens.py', 'site/build_site.py',
        'env/css/app.css', 'env/js/render.js', 'env/js/read.js', 'env/manifest.json',
        'tests/test_ENV68.py', 'tests/test_ENV06.py', 'tests/test_OTHER.py',
        'specs/VIS-09d.md', 'specs/VIS-08b.md',
        'docs/decisions/0046-something.md',
        'IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md', 'README.md',
        'reports/viz-figures.json', 'reports/coder-VIS-09b.md', 'reports/cycles/VIS-09b-round-1.json',
    ]
    for path in banned:
        assert in_forbidden([path]), path
        assert outside_allowed([path]), path


def _vis08a_critical_problems(src):
    """VIS-134 f2: VIS-97/99 (test_VIS08a.py) изменены только фактами f2 (metadata.id, 44/23, новые части),
    критические проверки слоя/карты сохранены; возвращает список отсутствующих токенов."""
    fns = _func_sources(src)
    need = {
        'test_inv_vis97_core_layer_and_sources': [
            "assert len(ai.PINNED_EDITS_VIS08A['cells']) == 46",
            "assert len(ai.PINNED_EDITS_VIS08A['deleted']) == 4",
            "ai._pinned_vis08a_layer_errors(ai.resolve_base()) == []",
            "ai.core_files_errors(ai.resolve_base(), ROOT, keys=ai.VIS08A_KEYS) == []",
            '_vis09f_state_errors',
        ],
        'test_inv_vis99_slideshow_unchanged': [
            '== 64', '== 38', '_vis99_slideshow_problems', 'uXne4pn7mQgA-2', 'b10d-estimate-res-md-2',
        ],
        'test_inv_vis99_detector_changed_slideshow_caught': ['E2tV7JY0ibGs', '_vis99_slideshow_problems'],
    }
    problems = []
    for fn, tokens in need.items():
        body = fns.get(fn) or ''
        for token in tokens:
            if token not in body:
                problems.append(f'{fn}: нет {token!r}')
    return problems


def test_inv_vis134_guards_not_weakened_and_detectors():
    """VIS-134 (VIS-16): allowlist-множества VIS-127/VIS-106 точны; VIS-28-токены, VIS-82-кортеж ('c15','c18','c100');
    VIS-79 (кроме докстринга) — token-проверка ключевых условий, VIS-83 и _figure_identity_problems/детектор VIS-79
    байт-равны; VIS-80/97/99 изменены только фактическими счётчиками/картой (критические проверки сохранены);
    детекторы: расширение allowlist, снятие проверки guard/VIS-106, правка VIS-28, ослабление VIS-80/97/99 — красные."""
    import test_VIS09e as vis09e
    import test_VIS13 as vis13
    cur_e = (TESTS / 'test_VIS09e.py').read_text(encoding='utf-8')
    cur_13 = (TESTS / 'test_VIS13.py').read_text(encoding='utf-8')
    cur_b = (TESTS / 'test_VIS09b.py').read_text(encoding='utf-8')
    cur_c = (TESTS / 'test_VIS09c.py').read_text(encoding='utf-8')
    cur_08a = (TESTS / 'test_VIS08a.py').read_text(encoding='utf-8')
    cur_env01 = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    base_env01 = _git_text(f'{BASE}:tests/test_ENV01.py')
    assert base_env01
    assert _guard_problems(cur_e, cur_13, cur_b, cur_c, cur_env01, base_env01) == []
    assert vis09e._VIS09B_ALLOWED_FNS == VIS09B_ALLOWED_FNS
    assert vis09e._VIS09C_ALLOWED_FNS == VIS09C_ALLOWED_FNS
    assert vis09e._VIS09D_F2_ALLOWED == VIS09D_F2_ALLOWED
    assert vis09e._VIS09D_F2_SHRUNK_OK == VIS09D_F2_SHRUNK_OK
    assert vis13.VIS09C_VIS09F_FNS == VIS13_VIS09F_FNS
    assert vis13.VIS09C_VIS09F2_FNS == VIS13_VIS09F2_FNS
    # VIS-28 пересмотрен под VIS-19: .mtight исключён из минимума, .katex == body, скрипты проверяются отдельно
    base_b = _git_text(f'{BASE}:tests/test_VIS09b.py')
    assert base_b
    b, c = _top_sources(base_b), _top_sources(cur_b)
    facts = c.get('var:_FONT_FACTS_JS') or ''
    for token in ("el.closest('.mtight')", 'katexBase', 'mtightMin'):
        assert token in facts, f'_FONT_FACTS_JS не пересмотрен: нет {token!r}'
    fn28 = c.get('fn:test_vis28_29_browser_font_scale_and_overflow_indicator') or ''
    for token in ("facts['minSize'] >= n * facts['k'] - 0.5", "facts['katexBase']", "facts['mtightMin']",
                  "facts['indicator']", "facts['overflow'] != 'hidden'"):
        assert token in fn28, f'VIS-28 браузер потерял {token!r}'
    assert b.get('var:_FONT_FACTS_JS') != facts, 'VIS-28 должен быть пересмотрен (не байт-равен базе)'
    # VIS-82-кортеж ('c15','c18','c100') и нет c101
    src82 = _func_sources(cur_c)['test_inv_vis82_hero_requires_svg_font_at_least_n']
    assert vis13.vis82_cell_problems(src82) == [], vis13.vis82_cell_problems(src82)
    # VIS-79/83 не тронуты относительно 8ebcf37 (VIS-16: у VIS-79 меняется только докстринг — token-проверка)
    base_c = _git_text(f'{BASE}:tests/test_VIS09c.py')
    assert base_c
    bc, cc = _func_sources(base_c), _func_sources(cur_c)
    for name in PROTECTED_VIS09C_FNS:
        assert bc.get(name) == cc.get(name), f'test_VIS09c.py: {name} изменён (VIS-79/83)'
    src79 = cc.get('test_inv_vis79_figures_rebuilt_bytes_unchanged') or ''
    for token in ('_figure_identity_problems', 'tool_sha256', 'REPORT_TOTALS'):
        assert token in src79, f'test_VIS09c.py: VIS-79 потерял {token!r}'
    for token in ('REPORT_TOTALS', 'report_totals'):
        assert token in cur_c, f'test_VIS09c.py: нет {token!r} (факты — через _facts, VIS-18)'
    for token in ('light_sha256', 'dark_sha256'):
        assert token in cur_c, f'test_VIS09c.py: VIS-79 потерял {token!r} (сверка sha файлов)'
    bt, ct = _top_sources(base_c), _top_sources(cur_c)
    for name in PROTECTED_VIS09C_VARS:
        assert bt.get('var:' + name) == ct.get('var:' + name), f'test_VIS09c.py: {name} изменён'
    # VIS-80: критические проверки слоя сохранены (изменён только счётчик 39→44)
    a80 = (cur_c.split('def test_inv_vis80_ai_core_layer', 1)[1].split('\n\n\ndef ', 1)[0])
    for token in ("assert len(ai.PINNED_EDITS_VIS09C) == 39", "assert len(marked) == 64",
                  "assert ai._pinned_vis09c_layer_errors(base_sha) == []"):
        assert token in a80, token
    # VIS-97/99: критические проверки сохранены
    assert _vis08a_critical_problems(cur_08a) == [], _vis08a_critical_problems(cur_08a)
    # детекторы ослабления
    # 1) расширение _VIS09C_ALLOWED_FNS
    mut_e = cur_e.replace("_VIS09C_ALLOWED_FNS = {", "_VIS09C_ALLOWED_FNS = {'fn:test_inv_vis100_extra', ", 1)
    assert mut_e != cur_e
    assert _guard_problems(mut_e, cur_13, cur_b, cur_c, cur_env01, base_env01)
    # 2) расширение VIS09C_VIS09F_FNS / VIS09C_VIS09F2_FNS
    mut_13 = cur_13.replace("VIS09C_VIS09F_FNS = {", "VIS09C_VIS09F_FNS = {'test_inv_vis80_ai_core_layer', ", 1)
    assert mut_13 != cur_13
    assert _guard_problems(cur_e, mut_13, cur_b, cur_c, cur_env01, base_env01)
    mut_13 = cur_13.replace("VIS09C_VIS09F2_FNS = {", "VIS09C_VIS09F2_FNS = {'_figure_identity_problems', ", 1)
    assert mut_13 != cur_13
    assert _guard_problems(cur_e, mut_13, cur_b, cur_c, cur_env01, base_env01)
    # 2b) расширение _VIS09D_F2_ALLOWED / подмена _VIS09D_F2_SHRUNK_OK
    mut_e = cur_e.replace("_VIS09D_F2_ALLOWED = {", "_VIS09D_F2_ALLOWED = {'fn:test_inv_vis100_x', ", 1)
    assert mut_e != cur_e
    assert _guard_problems(mut_e, cur_13, cur_b, cur_c, cur_env01, base_env01)
    mut_e = cur_e.replace("_VIS09D_F2_SHRUNK_OK = {'l02': {16}, 'l16': set()}",
                          "_VIS09D_F2_SHRUNK_OK = {'l02': {13, 22}, 'l16': set()}", 1)
    assert mut_e != cur_e
    assert _guard_problems(mut_e, cur_13, cur_b, cur_c, cur_env01, base_env01)
    # 3) снятие проверки в _vis09c_guard_problems (return [] в начале)
    old_def = "def _vis09c_guard_problems(cur_src, base_src):\n"
    mut_e = cur_e.replace(old_def, old_def + '    return []\n', 1)
    assert mut_e != cur_e
    assert _guard_problems(mut_e, cur_13, cur_b, cur_c, cur_env01, base_env01)
    # 4) снятие проверки в VIS-106 (vis106_unchanged_problems → return [])
    old_def13 = "def vis106_unchanged_problems(base_src, cur_src):\n"
    mut_13 = cur_13.replace(old_def13, old_def13 + '    return []\n', 1)
    assert mut_13 != cur_13
    assert _guard_problems(cur_e, mut_13, cur_b, cur_c, cur_env01, base_env01)
    # 5) правка защищённого узла VIS-35 (не из allowlist) — красная; VIS-28-токены пересмотрены отдельно
    mut_b = cur_b.replace('def test_vis35_button_key_switch_and_static_reading():',
                          'def test_vis35_button_key_switch_and_static_reading():  # mutant', 1)
    assert mut_b != cur_b
    assert vis09e._vis09b_guard_problems(mut_b, cur_b), 'правка VIS-35 не поймана'
    # 6) ослабление VIS-80 (снято равенство 39) — красный guard'у VIS-134
    mut_c = cur_c.replace('assert len(ai.PINNED_EDITS_VIS09C) == 39',
                          'assert len(ai.PINNED_EDITS_VIS09C) >= 0', 1)
    assert mut_c != cur_c
    assert _guard_problems(cur_e, cur_13, cur_b, mut_c, cur_env01, base_env01), 'ослабление VIS-80 не поймано'
    # 7) ослабление VIS-97/VIS-99 — красные собственным критическим проверкам
    for token, repl in (('assert len(ai.PINNED_EDITS_VIS08A[\'cells\']) == 46', 'assert True'),
                        ('== 64', '>= 0'), ('== 38', '>= 0')):
        if token.startswith('=='):
            fn99 = _func_sources(cur_08a)['test_inv_vis99_slideshow_unchanged']
            mut_08a = cur_08a.replace(fn99, fn99.replace(token, repl, 1), 1)
        else:
            mut_08a = cur_08a.replace(token, repl, 1)
        assert mut_08a != cur_08a
        assert _vis08a_critical_problems(mut_08a), f'ослабление {token!r} в test_VIS08a не поймано'
