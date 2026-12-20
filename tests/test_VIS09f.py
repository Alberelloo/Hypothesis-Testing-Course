"""VIS-09f — причёсывание слайдов пилота 02/16, часть 2, круг 1 (f1): stream/execute_result text/plain на слайдах
не показываются (`env/js/deck.js::staticOutputs`), hero по фактическому слоту
`slot_w = min(1728, 0,65·790,4·aspect)` + «ровно одно изображение» (`env/build.py`), ADR 0047 ревизия 10 (D8:
hero/stream/KaTeX-пол), ADR 0034 D3.1 — пометка о историческом факте; спека `specs/VIS-09f.md`.

Инварианты (f1):
  VIS-130 (структурный + контентный + браузерный + детекторы)  `staticOutputs` отбрасывает `stream` и
        `execute_result` только с `text/plain` (data ⊆ {text/plain}), оставляет `display_data`, `error`,
        `execute_result` с `text/html`/изображением/plotly; widget-view — как прежде; `render.js`/`read.js`
        байт-равны `8ebcf37` (чтение не тронуто); в данных 02/16 outputs сохранены; реплика фильтра по 24 колодам:
        184 stream-слайда, 77 слайдов с execute_result text/plain (5 только text/plain), 0 слайдов без
        markdown/вывода; 02 stream-слайды {9,11,12,14,15,16,18}, 16 — {7,13,15}; браузер (Chrome): на слайдах
        02/16 нет `pre.stream`/`pre.output`, over(02) = {1}, over(16) = ∅, 02-9 без сырого числа и с «115 520»,
        16-13 с forest, в чтении `#cell-37` есть `pre.output` с сырым числом и `pre.stream`; HTML-таблицы
        `execute_result` с `text/html` остаются на слайдах — 114 выводов на 73 слайдах (118 по всем data.cells —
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
PILOT_DECK = {'l02': 20, 'l16': 16}
READING_SLIDES = 513
DECK_SLIDES_TOTAL = 500
SCHEMA_VERSION = 2
FIG_MIMES = ('image/png', 'image/svg', 'image/svg+xml', 'application/vnd.plotly.v1+json')
WIDGET_MIME = 'application/vnd.jupyter.widget-view+json'

# VIS-134: разрешённые пути f1 (specs/VIS-09f.md «Разрешённые пути f1»).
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
]
FORBIDDEN_RX = [
    r'^1\. Дизайн и анализ экспериментов/.+\.ipynb$',
    r'^figures/', r'^course_viz/', r'^design/', r'^site/',
    r'^env/(?!build\.py$|js/deck\.js$|README\.md$)',
    r'^docs/decisions/(?!0047-visual-language\.md$|0034-lecture-environment\.md$)',
    r'^IMPROVEMENT-BACKLOG\.md$', r'^docs/PROGRESS\.md$', r'^README\.md$',
    r'^specs/(?!VIS-09f\.md$)',
    r'^tests/(?!test_VIS09f\.py$|test_VIS09b\.py$|test_VIS09c\.py$|test_VIS09d\.py$|test_VIS09e\.py$'
    r'|test_VIS11\.py$|test_VIS01\.py$|test_VIS09a\.py$|test_VIS13\.py$|test_ENV01\.py$|README\.md$)',
    r'^reports/(?!(coder|tester|reviewer)-VIS-09f\.md$|cycles/VIS-09f-.*\.json$)',
]
TASK_TOPIC_RX = re.compile(r'^VIS-09f:')
ACCOUNTING_PATHS = {'IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md', 'specs/VIS-09f.md'}
REQUIRED_PATHS = (
    'env/js/deck.js', 'env/build.py', 'env/README.md',
    'docs/decisions/0047-visual-language.md', 'docs/decisions/0034-lecture-environment.md',
    'tests/test_VIS09f.py', 'tests/test_VIS09b.py', 'tests/test_VIS09c.py', 'tests/test_VIS09e.py',
    'tests/test_VIS11.py', 'tests/test_VIS01.py', 'tests/test_VIS09a.py', 'tests/test_VIS13.py',
    'tests/test_ENV01.py', 'tests/README.md', 'reports/coder-VIS-09f.md',
)
FROZEN_PREFIXES = (
    '1. Дизайн и анализ экспериментов/', 'figures/', 'design/', 'course_viz/', 'site/',
)
FROZEN_EXACT = {
    'reports/viz-figures.json', 'tests/exec_helpers.py',
}

# VIS-134: точные allowlist-множества стражей после ре-бейзлайна VIS-09f (не расширять).
VIS09B_ALLOWED_FNS = {
    'fn:test_vis28_29_browser_font_scale_and_overflow_indicator',
    'fn:_cell_image_count', 'fn:_hero_slot_w', 'fn:_hero_data_problems', 'fn:_hero_svg_checks',
    'fn:_hero_svg_font_problems', 'fn:_svg_output_font',
    'fn:test_vis30_hero_conditions_on_built_data', 'fn:test_vis30_synthetic_layout_rules',
    'fn:test_vis30_detector_mutant_hero_caught', 'fn:test_vis30_detector_hero_svg_font_below_n_is_caught',
    'fn:_vis73_static_problems', 'fn:_vis11_rebase_line', 'fn:_open_slide',
}
VIS09C_ALLOWED_FNS = {
    'fn:_vis78_problems', 'fn:_vis82_problems',
    'fn:_cell_image_count', 'fn:_hero_slot_w', 'fn:_deck_of_svg',
    'fn:test_inv_vis82_hero_requires_svg_font_at_least_n',
    'fn:test_inv_82_detector_hero_low_svg_font_caught',
}
VIS13_VIS09F_FNS = {
    '_cell_image_count', '_deck_of_svg', '_hero_slot_w', '_vis82_problems',
    'test_inv_vis82_hero_requires_svg_font_at_least_n',
    'test_inv_82_detector_hero_low_svg_font_caught',
}
VIS13_REBASELINE_FNS = {
    '_figure_identity_problems', 'test_inv_vis79_figures_rebuilt_bytes_unchanged',
    'test_inv_79_detector_changed_svg_or_tool_sha_caught',
    'test_inv_vis82_hero_requires_svg_font_at_least_n',
}
VIS13_VIS09D_FNS = {'_expected_title', '_vis78_problems'}
PROTECTED_VIS09C_FNS = (
    '_figure_identity_problems',
    'test_inv_vis79_figures_rebuilt_bytes_unchanged',
    'test_inv_79_detector_changed_svg_or_tool_sha_caught',
    'test_inv_vis80_ai_core_layer',
    '_vis83_reading_problems',
    'test_inv_vis83_reading_marked_equals_auto',
    'test_inv_vis83_corpus_reading_independent_of_labels',
    'test_inv_80_detector_ai_core_layer_non_additive_red',
    'test_inv_83_detector_label_dependent_reading_caught',
)
PROTECTED_VIS09C_VARS = ('C100_LIGHT', 'C100_DARK', 'TOOL_SHA', 'REPORT_TOTALS')
PROTECTED_VIS08A_FNS = (
    'test_inv_vis99_slideshow_unchanged',
    'test_inv_99_detector_changed_slideshow_caught',
)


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


def _git(*args, cwd=ROOT):
    try:
        r = subprocess.run(['git', '-c', 'core.quotepath=off', *args], cwd=cwd,
                           capture_output=True, stdin=subprocess.DEVNULL)
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


def _git_text(spec, cwd=ROOT):
    out = _git('show', spec, cwd=cwd)
    return out.decode('utf-8') if out is not None else None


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
    """VIS-130: данные 02/16 сохраняют outputs; реплика фильтра по 24 колодам: 184 stream-слайда, 77 слайдов с
    execute_result text/plain, 5 только text/plain, 0 слайдов без markdown/вывода; 02/16 — наборы слайдов."""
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
    if len(stream_slides) != 184:
        problems.append(f'stream-слайдов по корпусу {len(stream_slides)}, ожидалось 184')
    if len(er_any_tp_slides) != 77:
        problems.append(f'слайдов с execute_result text/plain {len(er_any_tp_slides)}, ожидалось 77')
    if len(er_only_tp) != 5:
        problems.append(f'execute_result только text/plain: {len(er_only_tp)}, ожидалось 5')
    # не ослаблено: HTML-таблицы execute_result (text/html) остаются на слайдах — 114 выводов на 73 слайдах
    # (118 по всем data.cells — включая ячейки вне слайдов; расхождение спеки, не дефект)
    if html_on_slides != 114:
        problems.append(f'HTML-выводов execute_result на слайдах {html_on_slides}, ожидалось 114')
    if len(html_slides) != 73:
        problems.append(f'слайдов с HTML-выводами {len(html_slides)}, ожидалось 73')
    expected_only = {('l02', 9, 37), ('l10', 2, 7), ('l10', 8, 20), ('l10', 11, 30), ('l10', 17, 56)}
    if set(er_only_tp) != expected_only:
        problems.append(f'execute_result только text/plain не там: {sorted(er_only_tp)}')
    if empty_after:
        problems.append(f'слайды без markdown/вывода после фильтра: {empty_after[:5]}')
    got02 = sorted(n for s, n in stream_slides if s == 'l02')
    got16 = sorted(n for s, n in stream_slides if s == 'l16')
    if got02 != [9, 11, 12, 14, 15, 16, 18]:
        problems.append(f'02 stream-слайды {got02} != [9,11,12,14,15,16,18]')
    if got16 != [7, 13, 15]:
        problems.append(f'16 stream-слайды {got16} != [7,13,15]')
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
        'stream_l02': got02, 'stream_l16': got16,
    }


def test_inv_vis130_static_js_and_reading_unchanged():
    """VIS-130: staticOutputs — stream и execute_result только с text/plain отбрасываются, display_data/error/
    execute_result с text/html/изображением остаются; render.js/read.js байт-равны 8ebcf37; ADR D8 описывает
    политику; детекторы мутантов — красные."""
    js = DECK_JS.read_text(encoding='utf-8')
    render_js = RENDER_JS.read_text(encoding='utf-8')
    read_js = READ_JS.read_text(encoding='utf-8')
    base_render = _git_text(f'{BASE}:env/js/render.js')
    base_read = _git_text(f'{BASE}:env/js/read.js')
    assert base_render and base_read, 'не читается база 8ebcf37: render.js/read.js'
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
    """VIS-130 (данные): в 24 колодах 184 stream-слайда, 77 слайдов с execute_result text/plain, 5 только
    text/plain (l02[9], l10[2/8/11/17]), 0 слайдов без markdown/вывода после фильтра; 02/16 stream-слайды;
    outputs в data.cells 02/16 сохранены (чтение не тронуто)."""
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    problems, facts = _vis130_data_problems(datas)
    _save_fact('stream-data-facts.json', facts)
    assert problems == [], problems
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
        if (Number.isFinite(size)) min = Math.min(min, size);
      }
      return min === Infinity ? null : min;
    })(),
  };
})()"""


def test_inv_vis130_browser_slides_and_reading(built_site, tmp_path):
    """VIS-130 (браузер, 02/16 все 36 слайдов, 1280×900): нет pre.stream/pre.output на слайдах; over(02) = {1},
    over(16) = ∅; 02-9 без 0.16679780437430508 и с «115 520»; 16-13 с forest; в чтении #cell-37 есть
    pre.output с 0.16679780437430508 и pre.stream; детектор: бандл с identity staticOutputs (stream/
    execute_result возвращены на слайды) — 02-9 снова показывает сырое число, 02-15/16/18 переполнены."""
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
            if over02 != [1]:
                problems.append(f'over(l02) = {over02}, ожидалось [1]')
            if over16 != []:
                problems.append(f'over(l16) = {over16}, ожидалось []')
            s029 = facts['l02[9]']
            if s029['rawNum']:
                problems.append('l02[9]: на слайде осталось сырое 0.16679780437430508')
            if not s029['has115520']:
                problems.append('l02[9]: на слайде нет «115 520»')
            s1613 = facts['l16[13]']
            if not any('b10d-estimate' in (im.get('src') or '') and im.get('w', 0) > 0
                       for im in s1613['imgs']):
                problems.append(f'l16[13]: forest-фигура не видна: {s1613["imgs"]}')
            # чтение: outputs остаются в DOM
            cdp.call('Page.navigate', {'url': f'{origin}/read.html#l02'})
            assert env26._wait(cdp, "document.querySelector('#cell-37') !== null", timeout=40), 'чтение l02 не открылось'
            env26._wait(cdp, "document.fonts.status === 'loaded'", timeout=20)
            read_facts = env26._evaluate(cdp, r"""(() => {
              const cell = document.querySelector('#cell-37');
              if (!cell) return null;
              const outs = Array.from(cell.querySelectorAll('pre.output')).map((p) => p.textContent);
              return {
                outputs: outs,
                hasRaw: outs.some((t) => (t || '').includes('0.16679780437430508')),
                streams: cell.querySelectorAll('pre.stream').length,
              };
            })()""")
            if not read_facts or not read_facts['hasRaw']:
                problems.append(f'чтение l02 #cell-37: нет pre.output с 0.16679780437430508: {read_facts}')
            if not read_facts or read_facts['streams'] < 1:
                problems.append(f'чтение l02 #cell-37: нет pre.stream: {read_facts}')
    # детектор VIS-130: бандл с identity staticOutputs (stream/execute_result возвращены на слайды) —
    # 02-9 снова показывает сырое число, 02-15/16/18 снова переполнены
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
            for k in (9, 15, 16, 18):
                _open_slide(env26, mcdp, morigin, 'l02', k)
                f = env26._evaluate(mcdp, _SLIDE_FACTS_JS)
                mut_facts[f'l02[{k}]'] = {key: f[key] for key in ('stream', 'output', 'rawNum', 'indicator')}
    if not mut_facts['l02[9]']['rawNum']:
        problems.append('детектор VIS-130: identity staticOutputs не вернул сырое число на 02-9')
    for k in (15, 16, 18):
        if not mut_facts[f'l02[{k}]']['indicator']:
            problems.append(f'детектор VIS-130: identity staticOutputs не дал переполнения 02-{k}')
    summary = {
        'over_l02': over02, 'over_l16': over16,
        'l02_9': {k: facts['l02[9]'][k] for k in ('rawNum', 'has115520', 'stream', 'output')},
        'l16_13_imgs': facts['l16[13]']['imgs'],
        'reading_cell37': read_facts,
        'detector_identity_static_outputs': mut_facts,
    }
    _save_fact('browser-stream-facts.json', summary)
    print('VIS-130 browser facts:', summary)
    assert problems == [], problems[:10]


# ---------------------------------------------------------------- VIS-132: KaTeX-пол

FLOOR_EXPR = "name === '--slide-font-title' && hasKatex ? min * 2 : min"
KATEX_RULE = '.deck-canvas .katex { font-size: var(--slide-font-title); }'


def _vis132_static_problems(js, css, adr47, tokens, base_b_src, cur_b_src):
    """VIS-132: floor title 2N только при .katex; .katex в CSS = кегль заголовка; .mtight-правила/токена нет;
    VIS-28 (_FONT_FACTS_JS + браузерная функция) байт-равен базе; ADR D8 фиксирует .mtight 0.5em и пол 2N
    только при .katex."""
    problems = []
    if FLOOR_EXPR not in js:
        problems.append('deck.js: нет условия floor «title 2N только при .katex»')
    if "const hasKatex = !!canvas.querySelector('.katex');" not in js:
        problems.append('deck.js: hasKatex не привязан к .katex на слайде')
    if KATEX_RULE not in css:
        problems.append('app.css: нет .deck-canvas .katex с font-size: var(--slide-font-title)')
    if '.mtight' in css:
        problems.append('app.css: появилось правило для .mtight')
    slide = tokens.get('slide') or {}
    font = slide.get('font') or {}
    if set(font) != {'title', 'lead', 'body', 'caption', 'min'}:
        problems.append(f'design/tokens.json: slide.font изменён (новый токен?): {sorted(font)}')
    d8 = adr47.split('### D8', 1)[1].split('## Альтернативы', 1)[0] if '### D8' in adr47 else ''
    if '### D8' not in adr47:
        problems.append('в ADR 0047 нет D8')
    else:
        for token in ('.katex', '.mtight', '0.5em', '2N', 'VIS-28'):
            if token not in d8:
                problems.append(f'ADR 0047 D8 не фиксирует KaTeX-пол: нет «{token}»')
        if 'пол `title ≥ 2N` — только на слайдах с `.katex`' not in d8:
            problems.append('ADR 0047 D8: пол title ≥ 2N не привязан только к .katex')
    # VIS-28 не изменён относительно базы 8ebcf37
    b, c = _top_sources(base_b_src), _top_sources(cur_b_src)
    for name in ('var:_FONT_FACTS_JS', 'fn:test_vis28_29_browser_font_scale_and_overflow_indicator'):
        if b.get(name) != c.get(name):
            problems.append(f'test_VIS09b.py: {name} изменён (VIS-28 не должен меняться)')
    return problems


def test_inv_vis132_katex_floor_static_and_detectors():
    """VIS-132: floor title ≥ 2N только при .katex, .katex = var(--slide-font-title), .mtight-исключения нет,
    VIS-28 байт-равен базе, ADR D8 фиксирует решение; детекторы: снятый floor / .mtight-исключение / правка
    VIS-28 / ADR без .mtight — красные."""
    js = DECK_JS.read_text(encoding='utf-8')
    css = CSS.read_text(encoding='utf-8')
    adr47 = ADR47.read_text(encoding='utf-8')
    tokens = _tokens()
    base_b = _git_text(f'{BASE}:tests/test_VIS09b.py')
    cur_b = (TESTS / 'test_VIS09b.py').read_text(encoding='utf-8')
    assert base_b, 'не читается база 8ebcf37'
    assert _vis132_static_problems(js, css, adr47, tokens, base_b, cur_b) == []
    # детектор: floor снят
    no_floor = js.replace("name === '--slide-font-title' && hasKatex ? min * 2 : min", 'min')
    assert no_floor != js and _vis132_static_problems(no_floor, css, adr47, tokens, base_b, cur_b)
    # детектор: пол 2N для всех слайдов
    all_floor = js.replace("const hasKatex = !!canvas.querySelector('.katex');", 'const hasKatex = true;')
    assert all_floor != js and _vis132_static_problems(all_floor, css, adr47, tokens, base_b, cur_b)
    # детектор: .mtight-исключение в CSS
    with_mtight = css.replace(KATEX_RULE, KATEX_RULE + '\n.deck-canvas .mtight { font-size: 1em; }', 1)
    assert with_mtight != css and _vis132_static_problems(js, with_mtight, adr47, tokens, base_b, cur_b)
    # детектор: правка VIS-28
    mut_b = cur_b.replace('_FONT_FACTS_JS = r"""', '_FONT_FACTS_JS = r"""/* mutant */', 1)
    assert mut_b != cur_b and _vis132_static_problems(js, css, adr47, tokens, base_b, mut_b)
    # детектор: ADR без .mtight (потерян .mtight 0.5em в D8)
    mut_adr = adr47.replace('.mtight', 'mtight')
    assert mut_adr != adr47 and _vis132_static_problems(js, css, mut_adr, tokens, base_b, cur_b)
    # детектор: пол 2N в ADR распространён на все слайды
    mut_adr = adr47.replace('пол `title ≥ 2N` — только на слайдах с `.katex`',
                            'пол `title ≥ 2N` — на всех слайдах', 1)
    assert mut_adr != adr47 and _vis132_static_problems(js, css, mut_adr, tokens, base_b, cur_b)


def test_inv_vis132_browser_katex_floor_and_detector(built_site, tmp_path):
    """VIS-132 (браузер): 16-14 — title 48 = 2N, body 24 = N, .katex > 0, без переполнения, видимый текст ≥ N×k;
    02-19 — title 60, body 32, .katex > 0, без переполнения; детектор: в копии бандла floor снят → видимый
    кегль (скрипты .mtight) падает ниже N×k."""
    env26 = _browser()
    env_dir = _built_env(built_site)
    n = _min_font()
    facts = {}
    problems = []
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            for slug, k in (('l16', 14), ('l02', 19)):
                _open_slide(env26, cdp, origin, slug, k)
                f = env26._evaluate(cdp, _SLIDE_FACTS_JS)
                facts[f'{slug}[{k}]'] = {key: f[key] for key in
                                         ('title', 'body', 'katex', 'minSize', 'k', 'indicator')}
                if f['katex'] < 1:
                    problems.append(f'{slug}[{k}]: нет .katex')
                if f['indicator']:
                    problems.append(f'{slug}[{k}]: переполнение (ожидалось без переполнения)')
                if f['minSize'] is None or f['minSize'] < n * f['k'] - 0.5:
                    problems.append(f'{slug}[{k}]: видимый кегль {f["minSize"]} < N×k {n * f["k"]}')
            if facts['l16[14]']['title'] != f'{2 * n}px' or facts['l16[14]']['body'] != f'{n}px':
                problems.append(f'l16[14]: ожидалось title {2 * n}px/body {n}px, факт {facts["l16[14]"]}')
            if facts['l02[19]']['title'] != '60px' or facts['l02[19]']['body'] != '32px':
                problems.append(f'l02[19]: ожидалось title 60px/body 32px, факт {facts["l02[19]"]}')
    _save_fact('browser-katex-facts.json', facts)
    print('VIS-132 browser facts:', facts)
    assert problems == [], problems
    # детектор: пол 2N снят в копии бандла → на самом длинном слайде с формулой (l11[5], пол связывает)
    # скрипты .mtight (0.5em) уходят ниже N×k
    datas = _lesson_data(env_dir, _manifest(env_dir))
    pick = vis09b._formula_text_slide(datas)
    assert pick, 'нет текстового слайда с формулой для детектора KaTeX-пола'
    slug, n_slide, _tc = pick
    mutant = _mutant_env(env_dir, tmp_path, 'js/deck.js',
                         "name === '--slide-font-title' && hasKatex ? min * 2 : min", 'min')
    with env26._static_server(mutant) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            _open_slide(env26, cdp, origin, slug, n_slide)
            f = env26._evaluate(cdp, _SLIDE_FACTS_JS)
    assert f['katex'] > 0, f
    assert f['minSize'] is not None and f['minSize'] < n * f['k'] - 0.5, \
        f'снятый KaTeX-пол не пойман: {f}, N×k={n * f["k"]}'


# ---------------------------------------------------------------- VIS-133: hero по фактическому слоту

def _vis133_static_problems(build_src, build_mod, tokens):
    """VIS-133: константы и формула hero в env/build.py, _cell_figure_count, «одно изображение»,
    body_h = формула токенов."""
    problems = []
    slide = tokens.get('slide') or tokens
    canvas = slide['canvas']
    font = slide['font']
    body_h = canvas['h'] - 2 * canvas['pad'] - font['title'] * 1.15 - canvas['pad'] / 4
    if abs(body_h - 790.4) > 1e-9:
        problems.append(f'body_h по токенам {body_h} != 790,4')
    if abs(canvas['w'] - 2 * canvas['pad'] - 1728) > 1e-9:
        problems.append(f'canvas.w − 2·pad != 1728: {canvas["w"] - 2 * canvas["pad"]}')
    if getattr(build_mod, 'SLIDE_HERO_HEIGHT_FRAC', None) != 0.65:
        problems.append('env/build.py: SLIDE_HERO_HEIGHT_FRAC != 0.65')
    if getattr(build_mod, 'SLIDE_HERO_BODY_H', None) != 790.4:
        problems.append('env/build.py: SLIDE_HERO_BODY_H != 790.4')
    if getattr(build_mod, 'SLIDE_FIG_VB', None) != 900.0:
        problems.append('env/build.py: SLIDE_FIG_VB != 900.0')
    if not hasattr(build_mod, '_cell_figure_count'):
        problems.append('env/build.py: нет _cell_figure_count')
    if not re.search(r'SLIDE_HERO_HEIGHT_FRAC\s*=\s*0\.65\b', build_src):
        problems.append('env/build.py: нет SLIDE_HERO_HEIGHT_FRAC = 0.65')
    if not re.search(r'SLIDE_HERO_BODY_H\s*=\s*790\.4\b', build_src):
        problems.append('env/build.py: нет SLIDE_HERO_BODY_H = 790.4')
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
    body_h = canvas['h'] - 2 * pad - slide['font']['title'] * 1.15 - pad / 4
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
    """Старое правило hero (VIS-09c): слот 1728, без «ровно одно изображение»."""
    slide = tokens.get('slide') or tokens
    n = slide['font']['min']
    limit = slide['hero']['max_text_chars']
    min_aspect = slide['hero']['min_aspect']
    old_slot = slide['canvas']['w'] - 2 * slide['canvas']['pad']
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
            aspect = _cell_aspect_built(cell)
            font = _cell_svg_min_font(cell)
            ok = (s.get('text_chars', 0) <= limit and aspect is not None and aspect > min_aspect
                  and (font is None or font * old_slot / 900 >= n))
            if ok:
                old.append((slug, s['n']))
    return old


def test_inv_vis133_hero_formula_and_corpus(built_site):
    """VIS-133: константы/формула в build.py; в корпусе f1 hero = [], l08[18] — text (12.854947·913.5/900 =
    13.05 < 24), layouts 206/38/256/0, переезд только l08[18]; 02-12/15/16 и c100 — text; синтетика (порог,
    2 изображения, узкий/широкий aspect, min_font None, cap 1728); детекторы мутантов build — красные."""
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
    assert heroes == [], f'hero в корпусе f1 должен быть [], а получено {heroes}'
    assert layouts == {'title': 206, 'columns': 38, 'text': 256}, layouts
    # единственный переезд относительно старого правила — l08[18] hero → text
    old_heroes = sorted(_old_rule_heroes(datas, tokens))
    assert old_heroes == [('l08', 18)], f'по старому правилу hero ровно l08[18], факт {old_heroes}'
    moved = [h for h in old_heroes if h not in heroes]
    assert moved == [('l08', 18)], moved
    l08 = datas['l08']
    cells08 = {c['i']: c for c in l08['cells']}
    slide18 = l08['deck']['slides'][18]
    assert slide18['layout'] == 'text', slide18
    fig18 = next(cells08[i] for i in slide18['cells'] if _is_figure_cell(cells08[i]))
    aspect18 = _cell_aspect_built(fig18)
    font18 = _cell_svg_min_font(fig18)
    slot18 = _hero_slot_w(aspect18, tokens)
    assert abs(aspect18 - 1.778) < 0.001, aspect18
    assert abs(slot18 - 913.5) < 1.0, slot18
    assert font18 is not None and font18 * slot18 / 900 < tokens['font']['min'], (font18, slot18)
    assert abs(font18 * 1728 / 900 - 24.67) < 0.1, font18  # по старому слоту 1728 прошло бы
    # 02-12/15/16 (2 изображения) и c100 — text
    l02 = datas['l02']
    cells02 = {c['i']: c for c in l02['cells']}
    for n in (12, 15, 16, 18):
        s = l02['deck']['slides'][n]
        assert s['layout'] == 'text', (n, s)
    c100 = next(c for c in l02['cells'] if c.get('id') == 'c100')
    s_c100 = next(s for s in l02['deck']['slides'] if c100['i'] in s['cells'])
    assert s_c100['layout'] == 'text', s_c100
    for n in (12, 15, 16):
        s = l02['deck']['slides'][n]
        fig_i = next(i for i in s['cells'] if _is_figure_cell(cells02[i]))
        assert slide_fig_images_gt1(cells02[fig_i]), (n, 'ожидалось 2 изображения')
    # синтетика
    n = tokens['font']['min']
    border = n * 900 / _hero_slot_w(2.0, tokens)
    assert abs(border - 21.02) < 0.05
    low = _deck_of([_md_cell('# Слайд\n\nТезис'), _code_cell(_svg_output(200, 100, round(border - 0.1, 3)))])
    high = _deck_of([_md_cell('# Слайд\n\nТезис'), _code_cell(_svg_output(200, 100, round(border + 0.1, 3)))])
    assert low['slides'][0]['layout'] == 'text', low['slides'][0]
    assert high['slides'][0]['layout'] == 'hero', high['slides'][0]
    # узкий aspect 1.778: font 13 → text; широкий aspect 3.9: font 12.6 → hero
    narrow = _deck_of([_md_cell('# Слайд\n\nТезис'), _code_cell(_svg_output(320, 180, 13))])
    assert narrow['slides'][0]['layout'] == 'text', narrow['slides'][0]
    wide = _deck_of([_md_cell('# Слайд\n\nТезис'), _code_cell(_svg_output(390, 100, 12.6))])
    assert wide['slides'][0]['layout'] == 'hero', wide['slides'][0]
    # cap 1728: aspect 3.9, font 12.4 → text (без min было бы 27,6)
    capped = _deck_of([_md_cell('# Слайд\n\nТезис'), _code_cell(_svg_output(390, 100, 12.4))])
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
        'l08_18': {'layout': slide18['layout'], 'aspect': aspect18, 'min_font': font18,
                   'slot_w': slot18, 'font_in_slot': font18 * slot18 / 900},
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
    # 3) без min(1728, …): aspect 3.9, font 12.4 → hero (без cap слот 2003,6 → 27,6 ≥ 24)
    no_cap = _mutant_build((
        "slot_w = min(limits['canvas_w'] - 2 * limits['canvas_pad'],\n"
        "                         SLIDE_HERO_HEIGHT_FRAC * SLIDE_HERO_BODY_H * aspect)",
        "slot_w = SLIDE_HERO_HEIGHT_FRAC * SLIDE_HERO_BODY_H * aspect",
    ))
    cells = [_md_cell('# Слайд\n\nТезис'), _code_cell(_svg_output(390, 100, 12.4))]
    assert _deck_of(cells, no_cap)['slides'][0]['layout'] == 'hero', 'мутант без min(1728, …) не дал hero'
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
    """VIS-133 (браузер): l08[18] — data-layout=text; фактическая ширина картинки w в координатах холста;
    12.854947·w/900 < 24 (и по консервативному слоту 913.5, и по факту)."""
    env26 = _browser()
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    n = _min_font()
    l08 = datas['l08']
    cell18 = next(c for c in l08['cells'] if c.get('id') == 'IVjyDivJnJeg')
    font = _cell_svg_min_font(cell18)
    assert font is not None and abs(font - 12.854947) < 0.001, font
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            _open_slide(env26, cdp, origin, 'l08', 18)
            f = env26._evaluate(cdp, _SLIDE_FACTS_JS)
    assert f['layout'] == 'text', f
    assert f['imgs'], f
    img = next((im for im in f['imgs'] if im.get('w', 0) > 0), None)
    assert img is not None, f['imgs']
    fact = {'layout': f['layout'], 'k': f['k'], 'w': img['w'], 'h': img['h'],
            'min_font': font, 'font_in_slot': font * img['w'] / 900}
    _save_fact('browser-hero-l08-18-facts.json', fact)
    print('VIS-133 browser l08[18]:', fact)
    assert font * img['w'] / 900 < n, fact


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
    if getattr(mod_13, 'VIS09C_VIS09F_FNS', None) != VIS13_VIS09F_FNS:
        problems.append(f'VIS09C_VIS09F_FNS != ожидаемому: {sorted(getattr(mod_13, "VIS09C_VIS09F_FNS", []))}')
    if getattr(mod_13, 'VIS09C_REBASELINE_FNS', None) != VIS13_REBASELINE_FNS:
        problems.append('VIS09C_REBASELINE_FNS расширен/изменён')
    if getattr(mod_13, 'VIS09C_VIS09D_FNS', None) != VIS13_VIS09D_FNS:
        problems.append('VIS09C_VIS09D_FNS расширен/изменён')
    # VIS-127 guard ловит изменение запрещённой функции VIS-80 в test_VIS09c
    mut80 = vis09c_src.replace('def test_inv_vis80_ai_core_layer():',
                               'def test_inv_vis80_ai_core_layer():  # mutant', 1)
    if mut80 == vis09c_src or not mod_e._vis09c_guard_problems(mut80, vis09c_src):
        problems.append('VIS-127: _vis09c_guard_problems не ловит правку VIS-80')
    mut35 = vis09b_src.replace('def test_vis35_button_key_switch_and_static_reading():',
                               'def test_vis35_button_key_switch_and_static_reading():  # mutant', 1)
    if mut35 == vis09b_src or not mod_e._vis09b_guard_problems(mut35, vis09b_src):
        problems.append('VIS-127: _vis09b_guard_problems не ловит правку VIS-35')
    mut_vis28 = vis09b_src.replace('_FONT_FACTS_JS = r"""', '_FONT_FACTS_JS = r"""/* mutant */', 1)
    if mut_vis28 == vis09b_src or not mod_e._vis09b_guard_problems(mut_vis28, vis09b_src):
        problems.append('VIS-127: _vis09b_guard_problems не ловит правку VIS-28 (_FONT_FACTS_JS)')
    if not mod_e._vis09c_guard_problems(vis09c_src + '\n\ndef _unexpected_helper():\n    return 1\n', vis09c_src):
        problems.append('VIS-127: _vis09c_guard_problems разрешает новую функцию вне allowlist')
    if not mod_e._vis09b_guard_problems(vis09b_src + '\n\ndef _unexpected_helper():\n    return 1\n', vis09b_src):
        problems.append('VIS-127: _vis09b_guard_problems разрешает новую функцию вне allowlist')
    # VIS-106 guard ловит правку VIS-80
    if mut80 == vis09c_src or not mod_13.vis106_unchanged_problems(vis09c_src, mut80):
        problems.append('VIS-106: vis106_unchanged_problems не ловит правку VIS-80')
    if not mod_13.vis106_unchanged_problems(vis09c_src, vis09c_src + '\n\ndef _unexpected_helper():\n    return 1\n'):
        problems.append('VIS-106: vis106_unchanged_problems разрешает новую функцию вне allowlist')
    # VIS-127 guard _vis13_guard_problems (test_VIS09e) не ослаблен: правка test_VIS09c без allowlist
    # VIS09C_VIS09F_FNS и правка test_VIS13 без правки test_VIS09c — красные
    mut_13_noallow = vis13_src.replace('VIS09C_VIS09F_FNS', 'VIS09C_OTHER_FNS')
    if mut_13_noallow == vis13_src or not mod_e._vis13_guard_problems(
            mut_13_noallow, vis13_src, vis09c_src + '\n# mutant', vis09c_src):
        problems.append('VIS-127: _vis13_guard_problems не требует VIS09C_VIS09F_FNS при правке test_VIS09c')
    if not mod_e._vis13_guard_problems(vis13_src + '\n# mutant', vis13_src, vis09c_src, vis09c_src):
        problems.append('VIS-127: _vis13_guard_problems разрешает правку test_VIS13 без test_VIS09c')
    # test_ENV01 guard: текущее дерево чисто; мутанты — красные
    if mod_e._env01_guard_problems(env01_src, base_env01_src):
        problems.append(f'test_ENV01: {mod_e._env01_guard_problems(env01_src, base_env01_src)[:3]}')
    mut_no_e = env01_src.replace('    r"^tests/test_VIS09e\\.py$",\n', '', 1)
    if mut_no_e == env01_src or not mod_e._env01_guard_problems(mut_no_e, base_env01_src):
        problems.append('VIS-127: удаление строки VIS-09e из test_ENV01 не поймано')
    mut_no_f = env01_src.replace('    r"^tests/test_VIS09f\\.py$",\n', '', 1)
    if mut_no_f == env01_src or not mod_e._env01_guard_problems(mut_no_f, base_env01_src):
        problems.append('VIS-127: удаление строки VIS-09f из test_ENV01 не поймано')
    mut_extra = env01_src.replace('    r"^tests/test_VIS09f\\.py$",\n',
                                  '    r"^tests/test_VIS09f\\.py$",\n    r"^tests/test_OTHER\\.py$",\n', 1)
    if mut_extra == env01_src or not mod_e._env01_guard_problems(mut_extra, base_env01_src):
        problems.append('VIS-127: лишняя строка белого списка не поймана')
    return problems


def test_inv_vis134_boundary_task_diff_and_frozen_corpus(built_site):
    """VIS-134: дифф коммитов VIS-09f (8ebcf37..закрывающий) ⊆ разрешённых путей f1; обязательные пути в диффе;
    запрещённых путей нет; ноутбуки/figures/design/TOOL_FILES/отчёт/бэклог/PROGRESS байт-равны 8ebcf37;
    счётчики 513/500, 20/16, 39/21, schema 2; c100 sha и TOOL_SHA прежние."""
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
    # замороженные области байт-равны 8ebcf37
    diff = _git('diff', '--name-only', BASE, 'HEAD')
    assert diff is not None
    changed = [ln for ln in diff.decode('utf-8').splitlines() if ln]
    frozen = [p for p in changed if p.startswith(FROZEN_PREFIXES) or p in FROZEN_EXACT]
    assert frozen == [], f'изменены замороженные пути: {frozen}'
    for rel in ('reports/viz-figures.json',):
        base_b = _git_bytes(f'{BASE}:{rel}')
        assert base_b is not None
        assert hashlib.sha256(base_b).hexdigest() == \
            hashlib.sha256((ROOT / rel).read_bytes()).hexdigest(), f'{rel} изменён'
    for side in ('light', 'dark'):
        rel = f'figures/l02/c100-{side}.svg'
        base_b = _git_bytes(f'{BASE}:{rel}')
        assert base_b is not None
        assert hashlib.sha256(base_b).hexdigest() == \
            hashlib.sha256((ROOT / rel).read_bytes()).hexdigest(), f'{rel} изменён'
    base_man = json.loads(_git_text(f'{BASE}:figures/l02/manifest.json'))
    cur_man = json.loads((FIG / 'l02' / 'manifest.json').read_text(encoding='utf-8'))
    assert base_man.get('tool_sha256') == cur_man.get('tool_sha256')
    assert cur_man.get('tool_sha256') == '25a05e1ee5961279a49880c1b3e598978f7e0bab10c3c70657375ed8de571cfa'
    base_09c = _git_text(f'{BASE}:tests/test_VIS09c.py')
    assert base_09c
    assert "TOOL_SHA = '25a05e1ee5961279a49880c1b3e598978f7e0bab10c3c70657375ed8de571cfa'" in base_09c
    # счётчики корпуса
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    assert manifest.get('schema_version') == SCHEMA_VERSION
    assert len(manifest['lessons']) == 24
    assert sum(l['slides'] for l in manifest['lessons']) == READING_SLIDES
    assert sum(l['deck_slides'] for l in manifest['lessons']) == DECK_SLIDES_TOTAL
    by_slug = {l['slug']: l for l in manifest['lessons']}
    assert by_slug['l02']['deck_slides'] == 20 and by_slug['l16']['deck_slides'] == 16
    for num, want in (('02', 39), ('16', 21)):
        nb = json.loads(_pilot_nb_path(num).read_text(encoding='utf-8'))
        assert len(_marked_cells(nb)) == want, (num, len(_marked_cells(nb)))
    # test_ENV01: блок VIS-09f ровно 4 строки; +19/-0 от 8ebcf37 (VIS-09f 3 + спека VIS-135 3 + VIS-135 4 + VIS-136 4 + VIS-15 5)
    cur_env01 = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    base_env01 = _git_text(f'{BASE}:tests/test_ENV01.py')
    assert base_env01
    rx = _allowed_rx_list(cur_env01)
    assert rx is not None
    block = [r'^specs/VIS-09f\.md$', r'^tests/test_VIS09f\.py$',
             r'^reports/(coder|tester|reviewer)-VIS-09f\.md$', r'^reports/cycles/VIS-09f-.*\.json$']
    for item in block:
        assert rx.count(item) == 1, (item, rx.count(item))
    assert _line_diff_counts(base_env01, cur_env01) == (19, 0), _line_diff_counts(base_env01, cur_env01)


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
    ]
    assert outside_allowed(allowed) == []
    assert in_forbidden(allowed) == []
    banned = [
        '1. Дизайн и анализ экспериментов/02. X/lecture.ipynb',
        '1. Дизайн и анализ экспериментов/16. X/lecture.ipynb',
        'figures/runner.py', 'figures/l16/manifest.json', 'course_viz/archetypes.py',
        'design/tokens.json', 'design/build_tokens.py', 'site/build_site.py',
        'env/css/app.css', 'env/js/render.js', 'env/js/read.js', 'env/manifest.json',
        'tests/test_AI_core_untouched.py', 'tests/test_ENV58.py', 'tests/test_ENV68.py',
        'tests/test_VIS08a.py', 'tests/test_OTHER.py',
        'specs/VIS-09d.md', 'specs/VIS-08b.md',
        'docs/decisions/0046-something.md',
        'IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md', 'README.md',
        'reports/viz-figures.json', 'reports/coder-VIS-09b.md', 'reports/cycles/VIS-09b-round-1.json',
    ]
    for path in banned:
        assert in_forbidden([path]), path
        assert outside_allowed([path]), path


def test_inv_vis134_guards_not_weakened_and_detectors():
    """VIS-134: allowlist-множества VIS-127/VIS-106 точны; VIS-28-токены, VIS-82-кортеж ('c15','c18','c100') и
    VIS-79/80/83/99 не тронуты; детекторы: расширение allowlist, снятие проверки guard/VIS-106, правка VIS-28,
    правка protected-функций — красные."""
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
    assert vis13.VIS09C_VIS09F_FNS == VIS13_VIS09F_FNS
    # VIS-28-токены байт-равны базе
    base_b = _git_text(f'{BASE}:tests/test_VIS09b.py')
    assert base_b
    b, c = _top_sources(base_b), _top_sources(cur_b)
    for name in ('var:_FONT_FACTS_JS', 'fn:test_vis28_29_browser_font_scale_and_overflow_indicator'):
        assert b.get(name) == c.get(name), f'{name} изменён'
    # VIS-82-кортеж ('c15','c18','c100') и нет c101
    src82 = _func_sources(cur_c)['test_inv_vis82_hero_requires_svg_font_at_least_n']
    assert vis13.vis82_cell_problems(src82) == [], vis13.vis82_cell_problems(src82)
    # VIS-79/80/83/99 не тронуты относительно 8ebcf37
    base_c = _git_text(f'{BASE}:tests/test_VIS09c.py')
    assert base_c
    bc, cc = _func_sources(base_c), _func_sources(cur_c)
    for name in PROTECTED_VIS09C_FNS:
        assert bc.get(name) == cc.get(name), f'test_VIS09c.py: {name} изменён (VIS-79/80/83)'
    bt, ct = _top_sources(base_c), _top_sources(cur_c)
    for name in PROTECTED_VIS09C_VARS:
        assert bt.get('var:' + name) == ct.get('var:' + name), f'test_VIS09c.py: {name} изменён'
    base_08a = _git_text(f'{BASE}:tests/test_VIS08a.py')
    assert base_08a
    b8, c8 = _func_sources(base_08a), _func_sources(cur_08a)
    for name in PROTECTED_VIS08A_FNS:
        assert b8.get(name) == c8.get(name), f'test_VIS08a.py: {name} изменён (VIS-99)'
    # детекторы ослабления
    # 1) расширение _VIS09C_ALLOWED_FNS
    mut_e = cur_e.replace("_VIS09C_ALLOWED_FNS = {", "_VIS09C_ALLOWED_FNS = {'fn:test_inv_vis80_ai_core_layer', ", 1)
    assert mut_e != cur_e
    assert _guard_problems(mut_e, cur_13, cur_b, cur_c, cur_env01, base_env01)
    # 2) расширение VIS09C_VIS09F_FNS
    mut_13 = cur_13.replace("VIS09C_VIS09F_FNS = {", "VIS09C_VIS09F_FNS = {'test_inv_vis80_ai_core_layer', ", 1)
    assert mut_13 != cur_13
    assert _guard_problems(cur_e, mut_13, cur_b, cur_c, cur_env01, base_env01)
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
    # 5) правка VIS-28 (_FONT_FACTS_JS)
    mut_b = cur_b.replace('_FONT_FACTS_JS = r"""', '_FONT_FACTS_JS = r"""/* mutant */', 1)
    assert mut_b != cur_b
    assert vis09e._vis09b_guard_problems(mut_b, cur_b), 'правка VIS-28-токенов не поймана'
    # 6) правка protected-функции VIS-80
    mut_c = cur_c.replace('def test_inv_vis80_ai_core_layer():',
                          'def test_inv_vis80_ai_core_layer():  # mutant', 1)
    assert mut_c != cur_c
    assert vis13.vis106_unchanged_problems(base_c, mut_c)
    assert vis09e._vis09c_guard_problems(mut_c, cur_c)
