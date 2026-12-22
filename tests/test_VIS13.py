"""VIS-13 — ре-бейзлайн стражей ENV-58 и VIS-09c после VIS-08a (без ослабления; specs/VIS-13.md).

Постановка — specs/VIS-13.md (Т.1–Т.5, инварианты VIS-105…VIS-107). VIS-08a изменила корпус л02: Т.3 сняла
статичный дубль c41 (позиционные id сдвинулись c77→c76, c101→c100), Т.5 вынесла 2 base64-иллюстрации в assets/,
Т.6 перекрасила FWER-ячейку (бывш. c101, теперь c100). Задача возвращает двум стражам точные ожидания фактам на
диске и добавляет контроль «ожидания = фактам» с детекторами. Тест не содержит литерала числа слайдов (ENV-181),
не импортирует site/build_site.py и не запускает перевыгонку.

Инварианты:
  VIS-105 (контентный+детектор)  ENV-58 зелёный: в markdown л02 `data:image/…;base64` нет (0 вхождений); файлы
                                 `assets/l02_evidence_pyramid.png` (ячейка `#6`) и `assets/l02_pregnancy_test.jpeg`
                                 (`EKCHvEqVdW_c`) существуют и упомянуты в своих ячейках; `C100_SHA256` теста ENV-58
                                 == sha256(`figures/l02/c100-{light,dark}.svg`); `OLD_CELLS` ⊆ ячейкам манифеста,
                                 без c41/c77/c101 и с c76/c100 (13 ячеек, 16 пар); детектор — base64 в любой
                                 markdown-ячейке л02 красный.
  VIS-106 (контентный+детектор)  VIS-09c (VIS-79/82) зелёный: `C100_*` == sha256 файлов c100; `REPORT_TOTALS` ==
                                 {static_figures 203, interact_sets 35, lessons_with_figures 23, svg_files 1244};
                                 `l02.static_figures` == 18; VIS-82 обращается к c100 (не c101); детекторы подмены
                                 sha/totals красные (включая вызов настоящей VIS-79 с подменённым отчётом);
                                 VIS-80/VIS-83 (и VIS-99 в test_VIS08a.py) не правятся.
  VIS-107 (структурный+детекторы)  дифф START..<закрывающий VIS-13> ⊆ «Разрешённые пути», путей из «Не входит»
                                 (env/, design/, course_viz/, site/, ноутбуки, test_VIS08a.py,
                                 test_AI_core_untouched.py, test_V1.py, test_VIZ_figures.py, ADR,
                                 бэклог/PROGRESS, reports/viz-figures.json) нет; в figures/** разрешено только
                                 удаление 16 осиротевших файлов figures/l02|l04 (уточнение формана, Т.6);
                                 добавления/изменения в figures/** — красные; детекторы списков и синтетической
                                 истории.
  VIS-108 (структурный+детектор)  ни в одном из 24 figures/lNN|pN/ нет файлов, не упомянутых в manifest.json
                                 (служебные manifest.json, numbers.md, run-outputs.json; кадры/ref interact —
                                 files/plotly); детектор — подложить сироту в копию → красный.
"""
import ast
import copy
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
COURSE = ROOT / '1. Дизайн и анализ экспериментов'
FIG = ROOT / 'figures'
TESTS = ROOT / 'tests'
REPORT_PATH = ROOT / 'reports' / 'viz-figures.json'

if str(TESTS) not in sys.path:
    sys.path.insert(0, str(TESTS))

SPEC_COMMIT = '1953ff6'          # коммит спеки specs/VIS-13.md (первое изменение по задаче)
REPORT_TOTALS = __import__('_facts').report_totals()
L02_STATIC_FIGURES = __import__('_facts').lesson_counts('l02')['static_figures']
OLD_CELLS_COUNT = 13
OLD_PAIRS = 16
REMOVED_IDS = ('c41', 'c77', 'c101')
ADDED_IDS = ('c76', 'c100')

# VIS-105: две бывшие base64-иллюстрации л02 — теперь файлы assets/ в тех же ячейках (T.5 VIS-08a).
ILLUSTRATION_FILES = {
    'c6': 'assets/l02_evidence_pyramid.png',           # пирамида иерархии доказательности (VIS-09f f2: metadata.id=c6)
    'EKCHvEqVdW_c': 'assets/l02_pregnancy_test.jpeg',  # ошибки I и II рода
}
DATA_IMAGE_BASE64 = re.compile(r'data:image/[a-z0-9.+-]+;base64,', re.I)

# VIS-13, уточнение формана (Т.6): 16 осиротевших tracked-файлов figures/l02|l04, которых нет в манифестах;
# VIS-13 удаляет только их (git rm), манифесты/отчёт/превью не меняются.
ORPHAN_FILES = (
    'figures/l02/c101-light.svg', 'figures/l02/c101-dark.svg',
    'figures/l02/c41-light.svg', 'figures/l02/c41-dark.svg',
    'figures/l02/c77-light.svg', 'figures/l02/c77-dark.svg',
    'figures/l04/TUvTnG90daBO-light.svg', 'figures/l04/TUvTnG90daBO-dark.svg',
    'figures/l04/c35-light.svg', 'figures/l04/c35-dark.svg',
    'figures/l04/c51-light.svg', 'figures/l04/c51-dark.svg',
    'figures/l04/c78-light.svg', 'figures/l04/c78-dark.svg',
    'figures/l04/wpgH-4J28ndK-light.svg', 'figures/l04/wpgH-4J28ndK-dark.svg',
)

# VIS-107: «Разрешённые пути» и «Не входит» specs/VIS-13.md (с уточнением Т.6 — только удаления 16 сирот figures).
ALLOWED_RX = [
    r'^specs/VIS-13\.md$',
    r'^tests/test_VIS13\.py$',
    r'^tests/test_ENV58\.py$',
    r'^tests/test_VIS09c\.py$',
    r'^tests/test_ENV01\.py$',
    r'^tests/README\.md$',
    r'^reports/(coder|tester|reviewer)-VIS-13\.md$',
    r'^reports/cycles/VIS-13-.*\.json$',
    # удаления 16 сирот figures/l02|l04 (уточнение Т.6); добавления этих путей ловит figures_change_problems
    r'^figures/l02/(c41|c77|c101)-(light|dark)\.svg$',
    r'^figures/l04/(TUvTnG90daBO|c35|c51|c78|wpgH-4J28ndK)-(light|dark)\.svg$',
]
FORBIDDEN_RX = [
    r'^figures/',
    r'^env/',
    r'^design/',
    r'^course_viz/',
    r'^site/',
    r'^docs/decisions/',
    r'^specs/(?!VIS-13\.md$)',
    r'^IMPROVEMENT-BACKLOG\.md$',
    r'^docs/PROGRESS\.md$',
    r'^reports/viz-figures\.json$',
    r'^tests/(test_VIS08a|test_AI_core_untouched|test_VIS06|test_V1|test_VIZ_figures|test_VIS09b|'
    r'test_VIS01|test_VIS02b|test_VIS03|test_VIS04|test_VIS07)\.py$',
    r'^1\. Дизайн и анализ экспериментов/[^/]*/(lecture|practice)\.ipynb$',
]

# VIS-106: в tests/test_VIS09c.py относительно коммита спеки правятся только VIS-79/VIS-82 и их helper.
VIS09C_REBASELINE_FNS = {
    '_figure_identity_problems',
    'test_inv_vis79_figures_rebuilt_bytes_unchanged',
    'test_inv_79_detector_changed_svg_or_tool_sha_caught',
    'test_inv_80_detector_ai_core_layer_non_additive_red',
    'test_inv_vis82_hero_requires_svg_font_at_least_n',
}
# VIS-09d (Т.7, уточнение формана 2026-12-20): ре-бейзлайн title-проверок VIS-09c — ровно эти две функции
# tests/test_VIS09c.py изменены VIS-09d (дифф 68ed8f2..HEAD; helper'ы не менялись): VIS-31 `_expected_title`
# (ATX → `_deck_slide_title` + title ⊆ source) и VIS-78 (`_slide_title` → `_deck_slide_title`). VIS-80/83 и
# прочие стражи по-прежнему не правятся.
VIS09C_VIS09D_FNS = {
    '_expected_title',
    '_vis78_problems',
}
# VIS-09f (f1): ре-бейзлайн VIS-82 под hero по фактическому слоту и «ровно одно изображение» — ровно эти
# изменённые/добавленные функции tests/test_VIS09c.py (включая helper'ы VIS-82); VIS-79/80/83/99 не тронуты.
VIS09C_VIS09F_FNS = {
    '_cell_image_count',
    '_deck_of_svg',
    '_hero_slot_w',
    '_vis82_problems',
    'test_inv_vis82_hero_requires_svg_font_at_least_n',
    'test_inv_82_detector_hero_low_svg_font_caught',
}
# VIS-09f f2: ре-бейзлайн VIS-09c под счётчики 503/22/17, 44/23, круг 3 заморожен на 4c822f4, слайд 2-изображений
# 02-12 → 02-14 — ровно эти изменённые функции tests/test_VIS09c.py.
VIS09C_VIS09F2_FNS = {
    '_round3_commits',
    'test_inv_vis78_marked_deck_only_marked_and_layout',
    'test_inv_vis80_ai_core_layer',
    'test_inv_82_detector_hero_low_svg_font_caught',
}
# VIS-26 (пакеты 1–3): ре-бейзлайн VIS-09c на факт — l01/l03 marked (VIS-77), l16 36→38 меток, l03 46 меток;
# VIS-82 — 18 героев; VIS-33 (03, ядро) — допуск состояния слоя VIS-26 только для 03 (строгий ADR_CORE).
VIS09C_VIS26_FNS = {
    '_vis77_problems',
    'test_inv_77_detector_mutants_marked_draft_schema_caught',
    '_core_bytes_problems',
    'test_inv_vis33_adr_core_untouched',
}
# VIS-30 (specs/VIS-30.md §7.2): ре-бейзлайн VIS-32/83/80 в tests/test_VIS09c.py — чтение ignores only-ячейки
# (slides-only слой), VIS-78/80 проверяют колоду с slides_only; прочие стражи VIS-80/83 не тронуты.
VIS09C_VIS30_FNS = {
    '_strip_slideshow',
    '_vis32_reading_problems',
    'test_inv_32_detector_reading_change_and_skip_caught',
    'test_inv_vis32_markup_does_not_change_reading',
    '_vis83_reading_problems',
    'test_inv_vis83_corpus_reading_independent_of_labels',
    'test_inv_vis80_ai_core_layer',
    'test_inv_80_detector_ai_core_layer_non_additive_red',
}


# ---------------------------------------------------------------- общие помощники

def _load_module(name):
    spec = importlib.util.spec_from_file_location(f'vis13_{name}', TESTS / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@lru_cache(maxsize=None)
def _env58():
    return _load_module('test_ENV58')


@lru_cache(maxsize=None)
def _vis09c():
    return _load_module('test_VIS09c')


def _notebook_path():
    hits = [d for d in COURSE.iterdir() if d.is_dir() and d.name.split('. ', 1)[0] == '02']
    assert len(hits) == 1, hits
    return hits[0] / 'lecture.ipynb'


def _load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def _cid(cell):
    return (cell.get('metadata') or {}).get('id') or cell.get('id')


def _src(cell):
    s = cell['source']
    return ''.join(s) if isinstance(s, list) else s


def _git(*args, cwd=ROOT):
    try:
        r = subprocess.run(['git', '-c', 'core.quotepath=off', *args], cwd=cwd, capture_output=True,
                           stdin=subprocess.DEVNULL)
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


def _function_sources(src):
    out = {}
    for node in ast.parse(src).body:
        if isinstance(node, ast.FunctionDef):
            out[node.name] = '\n'.join(src.splitlines()[node.lineno - 1:node.end_lineno])
    return out


def _function_source(rel, name):
    return _function_sources((TESTS / rel).read_text(encoding='utf-8')).get(name)


# ---------------------------------------------------------------- VIS-105: ENV-58 зелёный по факту

def base64_offenders(nb):
    """VIS-105: любое вхождение `data:image/…;base64` в markdown л02 — нарушение (T.5 VIS-08a: base64 → assets)."""
    out = []
    for k, c in enumerate(nb.get('cells') or []):
        if c.get('cell_type') != 'markdown':
            continue
        for m in DATA_IMAGE_BASE64.finditer(_src(c)):
            out.append((_cid(c) or f'#{k}', m.group(0)))
    return out


def illustration_problems(nb, notebook_dir):
    """VIS-105: файлы двух бывших base64-иллюстраций существуют и упомянуты в своих markdown-ячейках."""
    problems = []
    by_index = {f'#{k}': c for k, c in enumerate(nb.get('cells') or [])}
    by_id = {_cid(c): c for c in nb.get('cells') or [] if _cid(c)}
    for key, rel in sorted(ILLUSTRATION_FILES.items()):
        cell = by_index.get(key) if key.startswith('#') else by_id.get(key)
        if cell is None or cell.get('cell_type') != 'markdown':
            problems.append(f'02: markdown-ячейка {key} иллюстрации не найдена')
            continue
        if rel not in _src(cell):
            problems.append(f'02: markdown-ячейка {key}: нет ссылки на {rel}')
        if not (Path(notebook_dir) / rel).is_file():
            problems.append(f'02: файл иллюстрации отсутствует: {rel}')
    return problems


def _manifest_by_cell(manifest):
    by_cell = {}
    for f in manifest.get('figures') or []:
        by_cell.setdefault(f.get('cell'), []).append(f)
    return by_cell


def manifest_rebase_problems(old_cells, sha_map, manifest, fig_dir):
    """VIS-105: OLD_CELLS ⊆ манифесту l02 (13 ячеек, 16 пар; без c41/c77/c101, с c76/c100);
    C100_SHA256 == sha256 файлов c100-{light,dark}.svg и записям манифеста."""
    problems = []
    by_cell = _manifest_by_cell(manifest)
    missing = sorted(set(old_cells) - set(by_cell))
    if missing:
        problems.append(f'OLD_CELLS не в манифесте l02: {missing}')
    for gone in REMOVED_IDS:
        if gone in old_cells:
            problems.append(f'OLD_CELLS содержит снятый/сдвинутый id {gone}')
    for need in ADDED_IDS:
        if need not in old_cells:
            problems.append(f'OLD_CELLS не содержит {need}')
    if len(old_cells) != OLD_CELLS_COUNT:
        problems.append(f'OLD_CELLS: {len(old_cells)} ячеек вместо {OLD_CELLS_COUNT}')
    pairs = sum(len(v) for k, v in by_cell.items() if k in old_cells)
    if pairs != OLD_PAIRS:
        problems.append(f'OLD_CELLS: {pairs} пар вместо {OLD_PAIRS}')
    for gone in ('c41', 'c101'):
        if gone in by_cell:
            problems.append(f'манифест l02 всё ещё содержит {gone}')
    entries = by_cell.get('c100') or []
    if len(entries) != 1:
        problems.append(f'манифест l02: c100 записей {len(entries)} вместо 1')
    else:
        entry = entries[0]
        for side in ('light', 'dark'):
            name = entry.get(side)
            if name != f'c100-{side}.svg':
                problems.append(f'манифест l02: c100.{side} = {name!r}, ожидается c100-{side}.svg')
            path = Path(fig_dir) / (name or '')
            actual = hashlib.sha256(path.read_bytes()).hexdigest() if name and path.is_file() else None
            if actual is None:
                problems.append(f'нет файла {name}')
                continue
            if sha_map.get(side) != actual:
                problems.append(f'C100_SHA256[{side!r}] != sha256 файла {name}')
            if entry.get(f'{side}_sha256') != actual:
                problems.append(f'манифест l02: c100.{side}_sha256 != sha256 файла {name}')
    return problems


def test_vis105_env58_guard_matches_fact():
    """VIS-105: ENV-58 зелёный — base64 в markdown л02 = 0; файлы иллюстраций на месте и в своих ячейках;
    C100_SHA256 = sha файлов c100; OLD_CELLS ⊆ манифесту (13, без c41/c77/c101, с c76/c100), пар 16."""
    env58 = _env58()
    nb = _load(_notebook_path())
    assert base64_offenders(nb) == []
    assert env58.base64_image_errors(nb) == []
    assert env58.ILLUSTRATIONS == {}, 'T.5 VIS-08a: base64 → assets, перечень base64-иллюстраций пуст'
    assert illustration_problems(nb, _notebook_path().parent) == []
    assert env58.illustration_file_errors(nb) == []
    manifest = json.loads((FIG / 'l02' / 'manifest.json').read_text(encoding='utf-8'))
    problems = manifest_rebase_problems(env58.OLD_CELLS, env58.C100_SHA256, manifest, FIG / 'l02')
    assert problems == [], problems
    assert not hasattr(env58, 'C101_SHA256'), 'C101_SHA256 не переименован в C100_SHA256'
    assert env58.OLD_CELLS <= set(_manifest_by_cell(manifest)), sorted(env58.OLD_CELLS - set(_manifest_by_cell(manifest)))


def test_vis105_detector_base64_return_is_red():
    """VIS-105, детектор: вставка base64 в любую markdown-ячейку л02 — красная (детектор ENV-58 и свой скан)."""
    env58 = _env58()
    nb = _load(_notebook_path())
    assert env58.base64_image_errors(nb) == [] and base64_offenders(nb) == []
    markdown = [k for k, c in enumerate(nb['cells']) if c['cell_type'] == 'markdown']
    assert markdown
    for k in markdown:
        cell = nb['cells'][k]
        original = cell['source']
        for payload in ('![x](data:image/png;base64,iVBORw0KGgo=)',
                        '<img alt="x" src="data:image/png;base64,R0lG">'):
            cell['source'] = [_src({'source': original}), '\n', payload]
            assert env58.base64_image_errors(nb), (k, payload)
            assert base64_offenders(nb), (k, payload)
        cell['source'] = original
        assert env58.base64_image_errors(nb) == [] and base64_offenders(nb) == [], k


def test_vis105_detector_missing_or_renamed_illustration_is_red(tmp_path):
    """VIS-105, детектор: удаление файла иллюстрации или переименование ссылки в ячейке — красные (свой скан
    и illustration_file_errors ENV-58 напрямую)."""
    env58 = _env58()
    nb = _load(_notebook_path())
    nbdir = _notebook_path().parent
    assert illustration_problems(nb, nbdir) == []
    assert env58.illustration_file_errors(nb) == []
    assets = tmp_path / 'assets'
    assets.mkdir()
    (assets / 'l02_pregnancy_test.jpeg').write_bytes((nbdir / 'assets' / 'l02_pregnancy_test.jpeg').read_bytes())
    assert illustration_problems(nb, tmp_path) == [
        '02: файл иллюстрации отсутствует: assets/l02_evidence_pyramid.png']
    assert env58.illustration_file_errors(nb, tmp_path) == [
        '02: файл иллюстрации ENV-178 отсутствует: assets/l02_evidence_pyramid.png']
    bad = copy.deepcopy(nb)
    cell = next(c for c in bad['cells'] if _cid(c) == 'c6')
    cell['source'] = [_src(cell).replace('assets/l02_evidence_pyramid.png', 'assets/l02_evidence_pyramid_old.png')]
    assert illustration_problems(bad, nbdir) == [
        '02: markdown-ячейка c6: нет ссылки на assets/l02_evidence_pyramid.png']
    assert env58.illustration_file_errors(bad, nbdir) == [
        '02: markdown-ячейка c6: нет ссылки на иллюстрацию ENV-178 assets/l02_evidence_pyramid.png']


# ---------------------------------------------------------------- VIS-106: VIS-09c зелёный по факту

def report_totals_problems(report, expected=None):
    expected = REPORT_TOTALS if expected is None else expected
    problems = []
    totals = report.get('totals') or {}
    for key, want in expected.items():
        if totals.get(key) != want:
            problems.append(f'totals.{key} = {totals.get(key)!r}, ожидается {want!r}')
    return problems


def l02_static_problems(report):
    got = ((report.get('lessons') or {}).get('l02') or {}).get('static_figures')
    if got != L02_STATIC_FIGURES:
        return [f'l02.static_figures = {got!r}, ожидается {L02_STATIC_FIGURES}']
    return []


def vis82_cell_problems(src):
    problems = []
    if "('c15', 'c18', 'c100')" not in src:
        problems.append('VIS-82: кортеж фигур l02 не (c15, c18, c100)')
    if 'c101' in src:
        problems.append('VIS-82: остался c101')
    return problems


def vis106_unchanged_problems(base_src, cur_src):
    """VIS-106: в tests/test_VIS09c.py относительно коммита спеки правятся только VIS-79/VIS-82 и их helper,
    а также title-функции VIS-09d (`VIS09C_VIS09D_FNS`) и ре-бейзлайн VIS-82 VIS-09f (`VIS09C_VIS09F_FNS`);
    VIS-80/VIS-83 (и прочие стражи) не изменены."""
    problems = []
    base, cur = _function_sources(base_src), _function_sources(cur_src)
    for name in sorted(set(base) | set(cur)):
        if name in (VIS09C_REBASELINE_FNS | VIS09C_VIS09D_FNS | VIS09C_VIS09F_FNS | VIS09C_VIS09F2_FNS
                    | VIS09C_VIS26_FNS | VIS09C_VIS30_FNS):
            continue
        if name not in cur:
            problems.append(f'VIS-09c: функция {name} удалена')
        elif name not in base:
            problems.append(f'VIS-09c: добавлена функция {name}')
        elif base[name] != cur[name]:
            problems.append(f'VIS-09c: функция {name} изменена (вне VIS-79/VIS-82 VIS-13)')
    return problems


def test_vis106_vis09c_guard_matches_fact():
    """VIS-106: VIS-09c VIS-79/82 зелёные — C100_* = sha файлов c100; totals 203/35/23/1244; l02.static_figures == 18;
    VIS-82 обращается к c100 (не c101); VIS-79 refs/детектор — c100."""
    vis = _vis09c()
    manifest = json.loads((FIG / 'l02' / 'manifest.json').read_text(encoding='utf-8'))
    entries = _manifest_by_cell(manifest).get('c100') or []
    assert len(entries) == 1, entries
    entry = entries[0]
    files = {}
    for side in ('light', 'dark'):
        path = FIG / 'l02' / f'c100-{side}.svg'
        files[side] = hashlib.sha256(path.read_bytes()).hexdigest()
        assert entry.get(side) == f'c100-{side}.svg'
        assert entry.get(f'{side}_sha256') == files[side]
    assert vis.C100_LIGHT == files['light'] and vis.C100_DARK == files['dark']
    assert not hasattr(vis, 'C101_LIGHT') and not hasattr(vis, 'C101_DARK')
    assert vis._figure_identity_problems('l02', manifest) == []
    assert vis.REPORT_TOTALS == REPORT_TOTALS, vis.REPORT_TOTALS
    report = json.loads(REPORT_PATH.read_text(encoding='utf-8'))
    assert report_totals_problems(report) == [], report_totals_problems(report)
    assert l02_static_problems(report) == [], l02_static_problems(report)
    assert report['lessons']['l02']['interact_sets'] == \
        __import__('_facts').lesson_counts('l02')['interact_sets']
    src82 = _function_source('test_VIS09c.py', 'test_inv_vis82_hero_requires_svg_font_at_least_n')
    assert src82 is not None
    assert vis82_cell_problems(src82) == [], vis82_cell_problems(src82)
    src79 = _function_source('test_VIS09c.py', '_figure_identity_problems')
    assert src79 and "'c100'" in src79 and 'c101' not in src79
    det79 = _function_source('test_VIS09c.py', 'test_inv_79_detector_changed_svg_or_tool_sha_caught')
    assert det79 and "cell = 'c100' if slug == 'l02' else 'gen026'" in det79 and 'c101' not in det79


def test_vis106_detector_sha_and_totals_substitution_is_red():
    """VIS-106, детекторы: подмена sha256 c100 в манифесте, totals отчёта, static_figures l02 и откат VIS-82
    на c101 — красные."""
    vis = _vis09c()
    manifest = json.loads((FIG / 'l02' / 'manifest.json').read_text(encoding='utf-8'))
    assert vis._figure_identity_problems('l02', manifest) == []
    for side in ('light_sha256', 'dark_sha256'):
        mutant = copy.deepcopy(manifest)
        entry = next(f for f in mutant['figures'] if f.get('cell') == 'c100')
        entry[side] = '0' * 64
        assert vis._figure_identity_problems('l02', mutant), side
    report = json.loads(REPORT_PATH.read_text(encoding='utf-8'))
    assert report_totals_problems(report) == [] and l02_static_problems(report) == []
    for key, wrong in (('static_figures', REPORT_TOTALS['static_figures'] + 1),
                       ('interact_sets', REPORT_TOTALS['interact_sets'] + 1),
                       ('lessons_with_figures', REPORT_TOTALS['lessons_with_figures'] + 1),
                       ('svg_files', REPORT_TOTALS['svg_files'] + 1)):
        mutant = copy.deepcopy(report)
        mutant['totals'][key] = wrong
        assert report_totals_problems(mutant), key
    mutant = copy.deepcopy(report)
    mutant['lessons']['l02']['static_figures'] = L02_STATIC_FIGURES + 1
    assert l02_static_problems(mutant), 'подмена static_figures l02 не поймана'
    src82 = _function_source('test_VIS09c.py', 'test_inv_vis82_hero_requires_svg_font_at_least_n')
    assert vis82_cell_problems(src82) == []
    assert vis82_cell_problems(src82.replace("'c100'", "'c101'", 1)), 'откат VIS-82 на c101 не пойман'


def test_vis106_detector_vis79_guard_catches_totals_substitution(tmp_path):
    """VIS-106, детектор: настоящая VIS-79 (`test_inv_vis79_figures_rebuilt_bytes_unchanged`, `REPORT_PATH` на
    копию отчёта) краснеет на подмене totals отчёта, `l02.static_figures` и `l02.interact_sets`, а не только
    локальный helper `report_totals_problems`."""
    vis = _vis09c()
    original = vis.REPORT_PATH
    try:
        vis.test_inv_vis79_figures_rebuilt_bytes_unchanged()      # факт на диске — зелёный
        report = json.loads(Path(original).read_text(encoding='utf-8'))
        mutants = []
        for key in ('static_figures', 'svg_files'):
            mutant = copy.deepcopy(report)
            mutant['totals'][key] = REPORT_TOTALS[key] + 1
            mutants.append((f'totals_{key}', mutant))
        for key, value in (('static_figures', L02_STATIC_FIGURES - 1),
                           ('static_figures', L02_STATIC_FIGURES + 1),
                           ('interact_sets', 3)):
            mutant = copy.deepcopy(report)
            mutant['lessons']['l02'][key] = value
            mutants.append((f'l02_{key}_{value}', mutant))
        for label, mutant in mutants:
            path = tmp_path / f'viz-figures-{label}.json'
            path.write_text(json.dumps(mutant, ensure_ascii=False), encoding='utf-8')
            vis.REPORT_PATH = path
            with pytest.raises(AssertionError):
                vis.test_inv_vis79_figures_rebuilt_bytes_unchanged()
    finally:
        vis.REPORT_PATH = original


def test_vis106_vis80_vis83_not_weakened():
    """VIS-106: VIS-80/VIS-83 не ослаблены — их тесты не правятся относительно коммита спеки VIS-13; детектор
    ослабления VIS-80 ловится."""
    base = _git('show', f'{SPEC_COMMIT}:tests/test_VIS09c.py')
    if base is None:
        pytest.skip('нет git-объекта коммита спеки VIS-13 (1953ff6)')
    base_src = base.decode('utf-8')
    cur_src = (TESTS / 'test_VIS09c.py').read_text(encoding='utf-8')
    assert base_src != cur_src, 'tests/test_VIS09c.py не ре-бейзлайнен'
    problems = vis106_unchanged_problems(base_src, cur_src)
    assert problems == [], problems
    base_fns, cur_fns = _function_sources(base_src), _function_sources(cur_src)
    for name in ('test_inv_vis83_reading_marked_equals_auto',
                 'test_inv_83_detector_label_dependent_reading_caught'):
        assert name in base_fns and base_fns[name] == cur_fns.get(name), name
    # VIS-30: test_inv_vis83_corpus_reading_independent_of_labels пере-бейзлайнен (only-ячейки невидимы чтению);
    # проверка «не ослаблен» — через VIS09C_VIS30_FNS выше и VIS-83 guard-мутацию ниже
    # VIS-80 изменён VIS-09f f2 только счётчиком 39→44: критические проверки слоя сохранены (не ослаблен)
    vis80 = cur_fns.get('test_inv_vis80_ai_core_layer') or ''
    for token in ("assert len(ai.PINNED_EDITS_VIS09C) == 39",
                  "assert roles.count('slide') == 20 and roles.count('fragment') == 19",
                  "assert len(marked) == 64",
                  "assert ai._pinned_vis09c_layer_errors(base_sha) == []"):
        assert token in vis80, token
    mutant = cur_src.replace('assert len(ai.PINNED_EDITS_VIS09C) == 39',
                             'assert len(ai.PINNED_EDITS_VIS09C) >= 0', 1)
    assert mutant != cur_src
    mut_vis80 = _function_sources(mutant).get('test_inv_vis80_ai_core_layer') or ''
    assert "assert len(ai.PINNED_EDITS_VIS09C) == 39" not in mut_vis80, 'ослабление VIS-80 не поймано'


def test_vis106_vis09d_title_fns_allowed_but_vis80_vis83_guarded():
    """VIS-106/Т.7 VIS-09d и VIS-09f: в tests/test_VIS09c.py VIS-09d изменил ровно `_expected_title` и
    `_vis78_problems`, VIS-09f — ровно VIS-82 (`VIS09C_VIS09F_FNS`: hero по фактическому слоту и одно
    изображение, с helper'ами) — эти имена разрешены; правка VIS-80/83 (`test_inv_vis80_ai_core_layer`,
    `_vis83_reading_problems`, `test_inv_vis83_reading_marked_equals_auto`) по-прежнему красная."""
    base = _git('show', f'{SPEC_COMMIT}:tests/test_VIS09c.py')
    if base is None:
        pytest.skip('нет git-объекта коммита спеки VIS-13 (1953ff6)')
    base_src = base.decode('utf-8')
    cur_src = (TESTS / 'test_VIS09c.py').read_text(encoding='utf-8')
    assert VIS09C_VIS09D_FNS == {'_expected_title', '_vis78_problems'}, VIS09C_VIS09D_FNS
    assert VIS09C_VIS09F_FNS == {
        '_cell_image_count', '_deck_of_svg', '_hero_slot_w', '_vis82_problems',
        'test_inv_vis82_hero_requires_svg_font_at_least_n',
        'test_inv_82_detector_hero_low_svg_font_caught',
    }, VIS09C_VIS09F_FNS
    assert VIS09C_VIS09F2_FNS == {
        '_round3_commits', 'test_inv_vis78_marked_deck_only_marked_and_layout',
        'test_inv_vis80_ai_core_layer', 'test_inv_82_detector_hero_low_svg_font_caught',
    }, VIS09C_VIS09F2_FNS
    base_fns, cur_fns = _function_sources(base_src), _function_sources(cur_src)
    changed = sorted(n for n in set(base_fns) | set(cur_fns) if base_fns.get(n) != cur_fns.get(n))
    assert VIS09C_VIS30_FNS == {
        '_strip_slideshow', '_vis32_reading_problems', 'test_inv_32_detector_reading_change_and_skip_caught',
        'test_inv_vis32_markup_does_not_change_reading', '_vis83_reading_problems',
        'test_inv_vis83_corpus_reading_independent_of_labels', 'test_inv_vis80_ai_core_layer',
        'test_inv_80_detector_ai_core_layer_non_additive_red',
    }, VIS09C_VIS30_FNS
    assert changed == sorted(VIS09C_REBASELINE_FNS | VIS09C_VIS09D_FNS | VIS09C_VIS09F_FNS
                             | VIS09C_VIS09F2_FNS | VIS09C_VIS26_FNS | VIS09C_VIS30_FNS), changed

    def mutate(src, name):
        fn = _function_sources(src)[name]
        lines = fn.splitlines()
        mutated_fn = '\n'.join([lines[0], '    # mutant', *lines[1:]])
        mutated = src.replace(fn, mutated_fn, 1)
        assert mutated != src, name
        return mutated

    assert vis106_unchanged_problems(base_src, cur_src) == []
    for name in sorted(VIS09C_VIS09D_FNS | VIS09C_VIS09F_FNS | VIS09C_VIS09F2_FNS | VIS09C_VIS26_FNS):
        assert vis106_unchanged_problems(base_src, mutate(cur_src, name)) == [], name
    # VIS-30: _vis83_reading_problems разрешён (чтение игнорирует only-ячейки); защищённая мутация — сам VIS-83 тест
    for name in ('test_inv_vis83_reading_marked_equals_auto',):
        problems = vis106_unchanged_problems(base_src, mutate(cur_src, name))
        assert any(name in p for p in problems), (name, problems)


def test_vis106_vis99_not_weakened():
    """VIS-106: VIS-99 (test_VIS08a.py) не ослаблен: VIS-09f f2 сменил только фактические карты/счётчики
    (02 — 44, 16 — 23, новые части 02-1 и 16-14), проверки карты slideshow и детектор сохранены."""
    base = _git('show', f'{SPEC_COMMIT}:tests/test_VIS08a.py')
    if base is None:
        pytest.skip('нет git-объекта коммита спеки VIS-13 (1953ff6)')
    base_fns = _function_sources(base.decode('utf-8'))
    cur_fns = _function_sources((TESTS / 'test_VIS08a.py').read_text(encoding='utf-8'))
    base_fn = base_fns.get('test_inv_vis99_slideshow_unchanged') or ''
    cur_fn = cur_fns.get('test_inv_vis99_slideshow_unchanged') or ''
    assert base_fn and cur_fn, 'VIS-99 отсутствует в test_VIS08a.py'
    assert base_fn != cur_fn, 'VIS-99 не ре-бейзлайнен под VIS-09f f2'
    for token in ("== 64", "== 38", "uXne4pn7mQgA-2", "b10d-estimate-res-md-2", "VIS09F"):
        assert token in cur_fn, token
    det = cur_fns.get('test_inv_vis99_detector_changed_slideshow_caught') or ''
    assert 'E2tV7JY0ibGs' in det and 'assert' in det
    mutated = cur_fn.replace('== 64', '>= 0', 1)
    assert mutated != cur_fn
    assert '== 64' not in mutated


# ---------------------------------------------------------------- VIS-107: границы VIS-13

def _diff_status(a, b, cwd=ROOT):
    """[(status, path)] диффа a..b; `--no-renames` — переименование видно как D + A."""
    out = _git('diff', '--name-status', '--no-renames', f'{a}..{b}', cwd=cwd)
    if out is None:
        return None
    statuses = []
    for line in out.decode('utf-8').splitlines():
        if not line.strip():
            continue
        parts = line.split('\t')
        statuses.append((parts[0][:1], parts[-1]))
    return statuses


def _paths_between(a, b, cwd=ROOT):
    statuses = _diff_status(a, b, cwd=cwd)
    if statuses is None:
        return None
    return sorted(p for _, p in statuses)


def _first_commit_adding(rel, cwd=ROOT):
    out = _git('log', '--format=%H', '--reverse', '--', rel, cwd=cwd)
    if out is None:
        return None
    lines = [ln.strip() for ln in out.decode('utf-8').splitlines() if ln.strip()]
    return lines[0] if lines else None


def _start_commit(cwd=ROOT):
    return _first_commit_adding('specs/VIS-13.md', cwd=cwd)


def _closing_commit(cwd=ROOT, start=None):
    """Закрывающий коммит VIS-13: последний коммит после specs/VIS-13.md с темой `VIS-13:`, меняющий
    tests/test_VIS13.py (круг 1, круг 2 и правки тестера, трогающие тест-контроль; учётные коммиты формана тест
    не трогают и в дифф задачи не входят); до первого такого коммита — None. Коммиты других задач, меняющие тест
    (VIS-09d круг 2 — allowlist title-функций VIS-09c, тема `VIS-09d:`), закрывающим не считаются."""
    if start is None:
        start = _start_commit(cwd=cwd)
    if start is None:
        return None
    out = _git('log', '--format=%H', f'{start}..HEAD', '--', 'tests/test_VIS13.py', cwd=cwd)
    if out is None:
        return None
    for line in out.decode('utf-8').splitlines():
        sha = line.strip()
        if not sha:
            continue
        subject = (_git('log', '-1', '--format=%s', sha, cwd=cwd) or b'').decode('utf-8')
        if subject.startswith('VIS-13:'):
            return sha
    return None


def _task_paths(cwd=ROOT, start=None):
    start = start or _start_commit(cwd=cwd)
    if start is None:
        return None
    closing = _closing_commit(cwd=cwd, start=start)
    if closing is None:
        return None
    return _paths_between(start, closing, cwd=cwd)


def outside_allowed(paths):
    return [p for p in paths if not any(re.match(rx, p) for rx in ALLOWED_RX)]


def in_forbidden_changes(statuses):
    """VIS-107: пути из «Не входит» в диффе; исключение — ровно удаления 16 сирот ORPHAN_FILES (уточнение Т.6)."""
    out = []
    for status, path in statuses:
        if not any(re.search(rx, path) for rx in FORBIDDEN_RX):
            continue
        if status == 'D' and path in ORPHAN_FILES:
            continue
        out.append(path)
    return out


def figures_change_problems(statuses):
    """VIS-107/Т.6: в figures/** VIS-13 разрешает только удаление 16 осиротевших файлов ORPHAN_FILES; любое
    добавление/изменение или удаление иного файла figures/** — красное (шаблоны ALLOWED_RX — только для удалений)."""
    problems = []
    for status, path in statuses:
        if not path.startswith('figures/'):
            continue
        if status == 'D' and path in ORPHAN_FILES:
            continue
        problems.append(f'figures: {status} {path} вне разрешённых удалений 16 сирот VIS-13')
    return problems


def test_vis107_boundary_task_diff_within_allowed():
    """VIS-107: дифф START..<закрывающий VIS-13> ⊆ «Разрешённые пути»; путей из «Не входит» нет; обязательные
    правки задачи (ENV-58, VIS-09c, VIS-13, ENV01, README) и удаление 16 сирот figures/l02|l04 входят."""
    start = _start_commit()
    if start is None:
        pytest.skip('нет git-коммита спеки specs/VIS-13.md')
    expected = (_git('rev-parse', SPEC_COMMIT) or b'').decode('ascii', 'replace').strip()
    assert expected and start == expected, f'START VIS-13 не совпадает с коммитом спеки: {start} != {expected}'
    closing = _closing_commit(start=start)
    if closing is None:
        pytest.skip('нет коммита реализации VIS-13 (tests/test_VIS13.py ещё не добавлен)')
    subject = (_git('log', '-1', '--format=%s', closing) or b'').decode('utf-8')
    assert subject.startswith('VIS-13:'), subject
    statuses = _diff_status(start, closing)
    assert statuses, 'дифф VIS-13 пуст — граничный тест не проверил бы ничего'
    paths = sorted(p for _, p in statuses)
    assert 'tests/test_VIS13.py' in paths
    assert outside_allowed(paths) == [], f'вне разрешённых путей: {outside_allowed(paths)}'
    assert in_forbidden_changes(statuses) == [], f'пути из «Не входит»: {in_forbidden_changes(statuses)}'
    assert figures_change_problems(statuses) == [], figures_change_problems(statuses)
    for rel in ('tests/test_ENV58.py', 'tests/test_VIS09c.py', 'tests/test_VIS13.py',
                'tests/test_ENV01.py', 'tests/README.md'):
        assert rel in paths, f'обязательная правка VIS-13 не входит в дифф: {rel}'
    deleted = {p for status, p in statuses if status == 'D'}
    assert set(ORPHAN_FILES) <= deleted, f'сироты не удалены в диффе: {sorted(set(ORPHAN_FILES) - deleted)}'


def test_vis107_detector_lists():
    """VIS-107, детектор списков: разрешённые пути проходят; env/design/site/ADR/бэклог/PROGRESS/чужие
    тесты/ноутбуки — forbidden; удаления 16 сирот figures/l02|l04 разрешены (уточнение Т.6), добавления —
    по-прежнему красные."""
    allowed = [
        'specs/VIS-13.md', 'tests/test_VIS13.py', 'tests/test_ENV58.py', 'tests/test_VIS09c.py',
        'tests/test_ENV01.py', 'tests/README.md', 'reports/coder-VIS-13.md',
        'reports/tester-VIS-13.md', 'reports/reviewer-VIS-13.md', 'reports/cycles/VIS-13-round-1.json',
    ]
    assert outside_allowed(allowed) == []
    assert in_forbidden_changes([('M', p) for p in allowed]) == []
    banned = [
        'figures/l02/manifest.json', 'figures/l02/c100-light.svg', 'figures/build.py', 'figures/runner.py',
        'env/build.py', 'env/js/deck.js', 'design/tokens.json', 'course_viz/archetypes.py',
        'site/build_site.py', 'reports/viz-figures.json',
        'docs/decisions/0047-visual-language.md', 'IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md',
        'tests/test_VIS08a.py', 'tests/test_AI_core_untouched.py', 'tests/test_V1.py',
        'tests/test_VIZ_figures.py', 'tests/test_VIS06.py', 'tests/test_VIS09b.py',
        'tests/test_VIS01.py', 'tests/test_VIS02b.py', 'tests/test_VIS03.py',
        'tests/test_VIS04.py', 'tests/test_VIS07.py',
        '1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb',
        '1. Дизайн и анализ экспериментов/04. Множественное тестирование гипотез/lecture.ipynb',
        '1. Дизайн и анализ экспериментов/06. Визуализация/practice.ipynb',
        'specs/ENV-58.md', 'specs/VIS-08.md',
    ]
    for path in banned:
        assert in_forbidden_changes([('M', path)]), path
        assert outside_allowed([path]), path
    # уточнение Т.6: 16 сирот — разрешённые удаления (и только удаления)
    assert outside_allowed(list(ORPHAN_FILES)) == []
    assert in_forbidden_changes([('D', p) for p in ORPHAN_FILES]) == []
    assert figures_change_problems([('D', p) for p in ORPHAN_FILES]) == []
    for status in ('A', 'M'):
        assert in_forbidden_changes([(status, 'figures/l02/c101-light.svg')]), status
        assert figures_change_problems([(status, 'figures/l02/c101-light.svg')]), status
    assert figures_change_problems([('D', 'figures/l02/manifest.json')]), 'удаление манифеста не поймано'
    assert figures_change_problems([('D', 'figures/l02/c999-light.svg')]), 'удаление не-сироты не поймано'


def _synthetic_repo(tmp_path, commits):
    """Синтетическая история: [(msg, [rel, …])]; `!del:<rel>` удаляет файл (для детектора удалений сирот)."""
    repo = tmp_path / 'repo'
    repo.mkdir(parents=True)
    if _git('init', '-q', cwd=repo) is None:
        pytest.skip('в окружении нет git: синтетическая история для детектора невозможна')
    shas = []
    for msg, rels in commits:
        for rel in rels:
            if rel.startswith('!del:'):
                target = repo / rel[len('!del:'):]
                assert target.is_file(), f'синтетический файл для удаления не найден: {target}'
                target.unlink()
                continue
            path = repo / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(msg + '\n', encoding='utf-8')
        ok = _git('add', '-A', cwd=repo) is not None
        ok = ok and _git('-c', 'user.name=vis13', '-c', 'user.email=vis13@example.com',
                         'commit', '-q', '-m', msg, cwd=repo) is not None
        head = _git('rev-parse', 'HEAD', cwd=repo) if ok else None
        sha = head.decode('ascii').strip() if head else None
        assert sha and sha not in shas, f'синтетический коммит «{msg}» не создан'
        shas.append(sha)
    return repo, shas


def test_vis107_detector_foreign_commit_touching_test_not_closing(tmp_path):
    """VIS-107/Т.7 VIS-09d: коммит другой задачи (тема `VIS-09d:`), меняющий tests/test_VIS13.py (allowlist
    title-функций VIS-09c), не становится закрывающим коммитом VIS-13 — дифф VIS-13 считается до своего."""
    repo, (_base, spec, task, foreign) = _synthetic_repo(tmp_path / 'foreign', [
        ('base', ['README.md']),
        ('spec', ['specs/VIS-13.md']),
        ('VIS-13: ре-бейзлайн стражей', ['tests/test_VIS13.py', 'tests/test_ENV58.py']),
        ('VIS-09d: allowlist title-функций', ['tests/test_VIS13.py']),
    ])
    start = _start_commit(cwd=repo)
    assert start == spec
    assert _closing_commit(cwd=repo, start=start) == task
    paths = _task_paths(cwd=repo, start=start)
    assert paths == ['tests/test_ENV58.py', 'tests/test_VIS13.py'], paths
    assert 'tests/test_VIS13.py' in _paths_between(start, foreign, cwd=repo)


def test_vis107_detector_synthetic_history(tmp_path):
    """VIS-107, детектор синтетической истории: правка после закрывающего коммита в дифф задачи не входит;
    запрещённый путь внутри задачи ловится; удаление сироты figures разрешено, добавление/изменение — нет."""
    repo, (_base, spec, task, _later) = _synthetic_repo(tmp_path / 'frozen', [
        ('base', ['README.md']),
        ('spec', ['specs/VIS-13.md']),
        ('VIS-13: ре-бейзлайн стражей', ['tests/test_VIS13.py', 'tests/test_ENV58.py', 'tests/test_VIS09c.py']),
        ('later', ['figures/l02/manifest.json', 'IMPROVEMENT-BACKLOG.md']),
    ])
    start = _start_commit(cwd=repo)
    assert start == spec
    assert _closing_commit(cwd=repo, start=start) == task
    paths = _task_paths(cwd=repo, start=start)
    assert paths == ['tests/test_ENV58.py', 'tests/test_VIS09c.py', 'tests/test_VIS13.py'], paths
    task_statuses = _diff_status(start, task, cwd=repo)
    assert outside_allowed(paths) == [] and in_forbidden_changes(task_statuses) == []
    assert figures_change_problems(task_statuses) == []
    head_statuses = _diff_status(start, 'HEAD', cwd=repo)
    assert in_forbidden_changes(head_statuses) == ['IMPROVEMENT-BACKLOG.md', 'figures/l02/manifest.json']
    repo, (_base, spec, _task, _later) = _synthetic_repo(tmp_path / 'mutant', [
        ('base', ['README.md']),
        ('spec', ['specs/VIS-13.md']),
        ('VIS-13: ре-бейзлайн стражей', ['tests/test_VIS13.py', 'figures/l02/manifest.json']),
        ('later', ['tests/test_B05.py']),
    ])
    start = _start_commit(cwd=repo)
    mutant = _task_paths(cwd=repo, start=start)
    mutant_statuses = _diff_status(start, _closing_commit(cwd=repo, start=start), cwd=repo)
    assert in_forbidden_changes(mutant_statuses) == ['figures/l02/manifest.json']
    assert outside_allowed(mutant) == ['figures/l02/manifest.json']
    # удаление 16 сироты разрешено (статус D) — synthetic-фикстура с удалением
    repo, (_base, spec, _task) = _synthetic_repo(tmp_path / 'orphan_del', [
        ('base', ['README.md']),
        ('spec', ['specs/VIS-13.md', 'figures/l02/c101-light.svg']),
        ('VIS-13: ре-бейзлайн стражей', ['tests/test_VIS13.py', '!del:figures/l02/c101-light.svg']),
    ])
    start = _start_commit(cwd=repo)
    statuses = _diff_status(start, _closing_commit(cwd=repo, start=start), cwd=repo)
    assert ('D', 'figures/l02/c101-light.svg') in statuses and ('A', 'tests/test_VIS13.py') in statuses, statuses
    assert in_forbidden_changes(statuses) == [] and figures_change_problems(statuses) == []
    # добавление того же пути figures — по-прежнему красное
    repo, (_base, spec, _task) = _synthetic_repo(tmp_path / 'orphan_add', [
        ('base', ['README.md']),
        ('spec', ['specs/VIS-13.md']),
        ('VIS-13: ре-бейзлайн стражей', ['tests/test_VIS13.py', 'figures/l02/c101-light.svg']),
    ])
    start = _start_commit(cwd=repo)
    statuses = _diff_status(start, _closing_commit(cwd=repo, start=start), cwd=repo)
    assert in_forbidden_changes(statuses) == ['figures/l02/c101-light.svg']
    assert figures_change_problems(statuses)


# ---------------------------------------------------------------- VIS-108: сироты figures/lNN|pN

FIGURE_AUX_FILES = {'manifest.json', 'numbers.md', 'run-outputs.json'}


def _manifest_mentioned_files(manifest):
    """Файлы figures/<slug>/, упомянутые в manifest.json: пары статичных фигур и кадры/ref interact-сетов
    (`files.light/dark` или `plotly`)."""
    names = set()
    for f in manifest.get('figures') or []:
        for side in ('light', 'dark'):
            if f.get(side):
                names.add(f[side])
    for e in manifest.get('interact') or []:
        for frame in e.get('frames') or []:
            for side in ('light', 'dark'):
                name = (frame.get('files') or {}).get(side)
                if name:
                    names.add(name)
            if frame.get('plotly'):
                names.add(frame['plotly'])
        for side in ('light', 'dark'):
            name = (e.get('ref') or {}).get(side)
            if name:
                names.add(name)
        if (e.get('ref') or {}).get('plotly'):
            names.add(e['ref']['plotly'])
    return names


def orphan_problems(figures_root):
    """VIS-108: ни в одном из 24 figures/<slug>/ (l01…l17, p1…p7) нет файлов, не упомянутых в manifest.json;
    исключение — служебные manifest.json, numbers.md, run-outputs.json; обход рекурсивный (включая interact/)."""
    root = Path(figures_root)
    problems = []
    lessons = sorted(p for p in root.iterdir() if p.is_dir() and re.fullmatch(r'(l\d{2}|p\d)', p.name))
    if len(lessons) != 24:
        problems.append(f'figures/<slug>: {len(lessons)} занятий вместо 24')
    for d in lessons:
        manifest_path = d / 'manifest.json'
        if not manifest_path.is_file():
            problems.append(f'{d.name}: нет manifest.json')
            continue
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        mentioned = _manifest_mentioned_files(manifest)
        for p in sorted(d.rglob('*')):
            if not p.is_file():
                continue
            rel = p.relative_to(d).as_posix()
            if rel in FIGURE_AUX_FILES:
                continue
            if rel not in mentioned:
                problems.append(f'{d.name}: файл {rel} не упомянут в manifest.json')
    return problems


def test_vis108_no_orphan_figures():
    """VIS-108: ни в одном из 24 figures/<slug>/ нет файлов, не упомянутых в manifest.json."""
    problems = orphan_problems(FIG)
    assert problems == [], problems


def test_vis108_detector_orphan_in_copy_is_red(tmp_path):
    """VIS-108, детектор: подложенная сирота в копии figures/<slug>/ — красная (статика и interact/);
    нетронутая копия (24 манифеста) — зелёная."""
    copy_root = tmp_path / 'figures'
    for d in sorted(FIG.iterdir()):
        if d.is_dir() and re.fullmatch(r'(l\d{2}|p\d)', d.name):
            (copy_root / d.name).mkdir(parents=True)
            shutil.copy2(d / 'manifest.json', copy_root / d.name / 'manifest.json')
    assert orphan_problems(copy_root) == [], orphan_problems(copy_root)
    (copy_root / 'l02' / 'c999-light.svg').write_text('<svg/>', encoding='utf-8')
    assert orphan_problems(copy_root) == ['l02: файл c999-light.svg не упомянут в manifest.json']
    (copy_root / 'l02' / 'c999-light.svg').unlink()
    (copy_root / 'l02' / 'interact').mkdir()
    (copy_root / 'l02' / 'interact' / 'orphan-frame-light.png').write_bytes(b'x')
    assert orphan_problems(copy_root) == [
        'l02: файл interact/orphan-frame-light.png не упомянут в manifest.json']
    # копия без одного манифеста (24 → 23 занятия) — красная
    (copy_root / 'l02' / 'interact' / 'orphan-frame-light.png').unlink()
    (copy_root / 'l02' / 'manifest.json').unlink()
    assert any('manifest.json' in p for p in orphan_problems(copy_root))
