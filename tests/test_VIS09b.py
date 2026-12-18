"""VIS-09b — режим «Слайды» в «Лектории»: колода, холст 16:9, типографика, раскладка на сборке, вид и переходы.

Постановка — specs/VIS-09b.md (Т.1–Т.8, критерии приёмки и инварианты VIS-27…VIS-30, VIS-35…VIS-37, VIS-70…VIS-72;
VIS-31…VIS-34 — 09c, здесь не проверяются). Тесты структурные (быстрые, без браузера) и браузерные: headless
Chrome/Edge по CDP, без браузера — skip с причиной (как ENV-26/45).

Покрытие:
- VIS-27 — холст 16:9 из tokens.json, --slide-* в app.css до `:root,`, масштаб k = min(vw/w, vh/h) в deck.js,
  литерала размера слайда вне tokens.json нет;
- VIS-28 — N = slide.font.min читается из tokens.json; каждое font-size слайдового блока — var(--slide-*)
  со значением ≥ N (px холста); в браузере getComputedStyle текста слайда ≥ N × k;
- VIS-29 — layout ∈ {title, hero, columns, text} вычислен в env/build.py и лежит в data/<slug>.json::deck,
  deck.js не выбирает layout, переполнение > 1080 даёт видимый индикатор (не обрезано, не масштабировано ниже N);
- VIS-30 — hero только при ровно одной фигурной ячейке, text_chars ≤ slide.hero.max_text_chars, aspect >
  slide.hero.min_aspect; кегль SVG-героя в слоте ≥ N; синтетика на все правила раскладки;
- VIS-35 — кнопка «Слайды ↔ Чтение» + клавиша P (не в полях ввода/элементах управления), без location.reload,
  состояние (слайд, scrollY чтения) сохраняется, read.js остаётся статикой (ENV-98/103/104), «Вести» нет (ENV-84);
- VIS-36 — переходы слайд ↔ чтение по data-cell/data-slide и deck.slides[*].cells; со слайда — к ячейке
  интерактива/первой ячейке; интерактив/ядро/▶ — только в чтении;
- VIS-37 — нет таймера/заметок ведущего/синхронизации/печати (@media print, @page), новые BroadcastChannel/
  localStorage в deck.js не появляются, presenter/audience и их тесты не тронуты;
- VIS-70 — дифф START..<закрывающий> ⊆ «Разрешённые пути», путей из «Не входит» нет (списки + синтетическая история);
- VIS-71 — данные чтения не изменились: schema_version 2 (manifest/data), число слайдов чтения, deck_slides ==
  len(deck.slides), фигурные манифесты не в диффе, строка сборки `env: lessons 24, slides 513` (факт HEAD;
  в спеке 09a указано 510 — корпус с тех пор вырос, чтение не менялось); тесты-стражи ENV-* зелёные без правок;
- VIS-72 — колода только из ячеек: cells ⊆ индексов data.cells, title/текст из source существующих ячеек,
  в env/ нет файлов «текста для слайда» (второго текста нет).
"""
import base64
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
ENV = ROOT / 'env'
CSS = ENV / 'css' / 'app.css'
TOKENS = ROOT / 'design' / 'tokens.json'
BUILD = ENV / 'build.py'
DECK_JS = ENV / 'js' / 'deck.js'
READ_HTML = ENV / 'read.html'
READ_JS = ENV / 'js' / 'read.js'
INDEX_JS = ENV / 'js' / 'index.js'

SLIDE_BEGIN = '/* @slide:begin */'
SLIDE_END = '/* @slide:end */'
TOKENS_BEGIN = '/* @tokens:slide:begin */'
TOKENS_END = '/* @tokens:slide:end */'

# Фактическое число слайдов модели чтения на HEAD задачи (в спеке 09a — 510; VIS-71 требует, чтобы оно не менялось).
READING_SLIDES = 513
LAYOUTS = ('title', 'hero', 'columns', 'text')
FIG_MIMES = ('image/png', 'image/svg', 'image/svg+xml', 'application/vnd.plotly.v1+json')

# Токены slide.* → CSS-переменные --slide-* (имена — specs/VIS-09b.md Т.3).
SLIDE_VAR_MAP = {
    'canvas-w': (('canvas', 'w'), 'px'),
    'canvas-h': (('canvas', 'h'), 'px'),
    'canvas-pad': (('canvas', 'pad'), 'px'),
    'canvas-min-width': (('canvas', 'min_width'), 'px'),
    'font-title': (('font', 'title'), 'px'),
    'font-lead': (('font', 'lead'), 'px'),
    'font-body': (('font', 'body'), 'px'),
    'font-caption': (('font', 'caption'), 'px'),
    'font-min': (('font', 'min'), 'px'),
    'hero-max-text-chars': (('hero', 'max_text_chars'), ''),
    'hero-min-aspect': (('hero', 'min_aspect'), ''),
    'layout-columns-max': (('layout', 'columns_max'), ''),
    'layout-measure-chars': (('layout', 'measure_chars'), ''),
}
ALLOWED_VARS = {'--bg', '--text', '--border', '--muted', '--font', '--figure-aspect'}


def _tokens():
    return json.loads(TOKENS.read_text(encoding='utf-8'))


def _slide_tokens():
    return _tokens()['slide']


def _min_font():
    """N = slide.font.min из tokens.json (литерал N в тестах — дефект)."""
    return _slide_tokens()['font']['min']


def _load_env_build():
    spec = importlib.util.spec_from_file_location('env_build_vis09b', str(BUILD))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------- разбор app.css / tokens

def _region(text, begin, end):
    a, b = text.find(begin), text.find(end)
    assert a != -1 and b != -1 and b > a, (begin, end)
    return text[a + len(begin):b]


def _strip_comments(css):
    return re.sub(r'/\*.*?\*/', '', css, flags=re.S)


def _css_rules(text):
    out = []
    for m in re.finditer(r'([^{}]+)\{([^{}]*)\}', _strip_comments(text)):
        decls = []
        for part in m.group(2).split(';'):
            if ':' in part:
                prop, value = part.split(':', 1)
                decls.append((prop.strip().lower(), value.strip()))
        out.append((m.group(1).strip(), decls))
    return out


def _css_slide_vars(css):
    region = _region(css, TOKENS_BEGIN, TOKENS_END)
    return {m.group(1): m.group(2).strip()
            for m in re.finditer(r'--slide-([\w-]+)\s*:\s*([^;]+);', region)}


def _px(value):
    m = re.fullmatch(r'([\d.]+)px', (value or '').strip())
    return float(m.group(1)) if m else None


def _canvas_problems(tokens, css):
    """VIS-27: холст 16:9, кегли, --slide-* из токенов до `:root,`, в слайдовом блоке — только разрешённые var()."""
    slide = tokens.get('slide') or {}
    canvas, font = slide.get('canvas') or {}, slide.get('font') or {}
    problems = []
    for key in ('w', 'h', 'pad', 'min_width'):
        if not isinstance(canvas.get(key), (int, float)) or isinstance(canvas.get(key), bool):
            problems.append(f'slide.canvas.{key} нет/не число')
    for key in ('title', 'lead', 'body', 'caption', 'min'):
        if not isinstance(font.get(key), (int, float)) or isinstance(font.get(key), bool):
            problems.append(f'slide.font.{key} нет/не число')
    if problems:
        return problems
    if abs(canvas['w'] / canvas['h'] - 16 / 9) > 1e-9:
        problems.append(f'холст не 16:9: {canvas["w"]}/{canvas["h"]}')
    if font['min'] > min(font[k] for k in ('title', 'lead', 'body', 'caption', 'min')):
        problems.append('slide.font.min больше другого кегля шкалы')
    if font['min'] <= 0 or canvas['pad'] < 0:
        problems.append('кегль/поле не положительны')
    got = _css_slide_vars(css)
    for name, (path, unit) in SLIDE_VAR_MAP.items():
        value = tokens['slide']
        for part in path:
            value = value[part]
        want = f'{value}{unit}'
        if got.get(name) != want:
            problems.append(f'--slide-{name}: {got.get(name)!r}, ожидается {want!r}')
    pos_tokens, pos_slide = css.find(TOKENS_BEGIN), css.find(SLIDE_BEGIN)
    root_pos = css.find('\n:root,\n')
    if pos_tokens == -1 or pos_slide == -1 or root_pos == -1:
        problems.append('нет блока --slide-*/слайдового блока/строки :root,')
    elif pos_tokens > root_pos or pos_slide > root_pos:
        problems.append('слайдовый блок/--slide-* не до `:root,` (VIS-3: байт-равенство от :root,)')
    block = _strip_comments(_region(css, SLIDE_BEGIN, SLIDE_END))
    for m in re.finditer(r'var\(\s*(--[\w-]+)', block):
        name = m.group(1)
        if not name.startswith('--slide-') and name not in ALLOWED_VARS:
            problems.append(f'слайдовый блок использует {name}')
    if '--slide-' not in block:
        problems.append('слайдовый блок не использует var(--slide-*)')
    return problems


def _scale_problems(js):
    """VIS-27: k = min(vw/w, vh/h), transform: scale(k), размеры из --slide-*, литерала 1920/1080 нет."""
    problems = []
    if not re.search(r'Math\.min\s*\(\s*\w+\s*/\s*\w+\s*,\s*\w+\s*/\s*\w+\s*\)', js):
        problems.append('нет k = Math.min(vw / w, vh / h)')
    if '--slide-canvas-w' not in js or '--slide-canvas-h' not in js:
        problems.append('ширина/высота холста не из --slide-canvas-*')
    if 'scale(' not in js or '.transform' not in js:
        problems.append('нет transform: scale(k)')
    if 'transformOrigin' not in js and 'transform-origin' not in js:
        problems.append('нет transform-origin')
    if re.search(r'(?<!\d)(?:1920|1080)(?!\d)', js):
        problems.append('литерал размера холста в deck.js')
    return problems


def _font_problems(css, tokens):
    """VIS-28: каждое font-size слайдового блока — var(--slide-*) со значением ≥ N (N из tokens.json)."""
    n = tokens['slide']['font']['min']
    values = _css_slide_vars(css)
    problems = []
    seen = 0
    for selector, decls in _css_rules(_region(css, SLIDE_BEGIN, SLIDE_END)):
        for prop, value in decls:
            if prop != 'font-size':
                continue
            seen += 1
            m = re.fullmatch(r'var\(\s*--slide-([\w-]+)\s*\)', value)
            if not m:
                problems.append(f'{selector}: font-size {value!r} не var(--slide-*)')
                continue
            px = _px(values.get(m.group(1)))
            if px is None:
                problems.append(f'{selector}: --slide-{m.group(1)} не в px')
            elif px < n:
                problems.append(f'{selector}: кегль {px} < N={n}')
    if not seen:
        problems.append('в слайдовом блоке нет font-size')
    return problems


def _js_layout_problems(js):
    """VIS-29: deck.js читает slide.layout и не выбирает раскладку сам."""
    problems = []
    if 'slide.layout' not in js:
        problems.append('deck.js не читает slide.layout')
    for name in LAYOUTS:
        if re.search(r"['\"]%s['\"]" % re.escape(name), js):
            problems.append(f'литерал раскладки {name!r} в deck.js')
    if re.search(r'layout\s*(?:===?|!==?)\s*[\'"]', js) or re.search(r'layout\s*=\s*[\'"][a-z]', js):
        problems.append('deck.js сравнивает/выбирает layout литералом')
    return problems


def _overflow_problems(css, js):
    """VIS-29: переполнение не обрезается (нет overflow: hidden/clip) и есть видимый индикатор."""
    problems = []
    block = _strip_comments(_region(css, SLIDE_BEGIN, SLIDE_END))
    if re.search(r'overflow(?:-[xy])?\s*:\s*(?:hidden|clip)\b', block):
        problems.append('слайдовый CSS обрезает переполнение (overflow: hidden/clip)')
    for token in ('scrollHeight', 'deck-overflow', 'Переполнение'):
        if token not in js:
            problems.append(f'в deck.js нет индикатора переполнения ({token})')
    if 'overflow' not in js and 'scrollHeight' not in js:
        problems.append('deck.js не измеряет переполнение')
    return problems


def _switch_problems(html, js):
    """VIS-35: кнопка, клавиша P с защитой фокуса, без перезагрузки, DOM чтения не разрушается, scroll сохраняется."""
    problems = []
    if not re.search(r'<button[^>]*\bid="btn-slides"[^>]*>', html):
        problems.append('в read.html нет кнопки #btn-slides')
    if 'Слайды ↔ Чтение' not in html:
        problems.append('на кнопке нет текста «Слайды ↔ Чтение»')
    if not re.search(r'<script[^>]*type="module"[^>]*src="js/deck\.js"', html):
        problems.append('read.html не подключает js/deck.js модулем')
    if 'location.reload' in js or 'location.href' in js:
        problems.append('deck.js перезагружает страницу')
    if re.search(r"\.key\s*===\s*'P'", js) is None and "KeyP" not in js:
        problems.append('нет клавиши P')
    for token in ('textarea', 'input', 'select', 'button', 'a', 'summary', '[contenteditable]', '[role="slider"]'):
        if token not in js:
            problems.append(f'обработчик P не игнорирует {token}')
    if 'scrollY' not in js or 'window.scrollTo' not in js:
        problems.append('не сохраняется/не восстанавливается scrollY чтения')
    if re.search(r"getElementById\('app'\)\s*\.\s*(?:textContent|innerHTML)|app\.remove\(", js):
        problems.append('deck.js разрушает DOM чтения (#app)')
    return problems


def _read_static_problems(js):
    """VIS-35: read.js остаётся статикой — импорты/fetch/readStatic/без ядра и ▶."""
    problems = []
    imports = sorted(re.findall(r"from '([^']+)'", js))
    if imports != ['./render.js', './theme.js']:
        problems.append(f'импорты read.js: {imports}')
    fetches = sorted(re.findall(r'fetch\(([^)]*)\)', js))
    if fetches != sorted(["'manifest.json'", "'data/' + s + '.json'"]):
        problems.append(f'fetch read.js: {fetches}')
    if 'readStatic: true' not in js:
        problems.append('нет readStatic: true')
    for token in ('kernel', 'server.json', '\u25b6', 'runControls', 'WebSocket', 'autorun'):
        if token in js:
            problems.append(f'read.js содержит {token!r}')
    if './deck.js' in js:
        problems.append('read.js импортирует deck.js')
    return problems


def _transition_problems(js):
    """VIS-36: переходы по data-cell/data-slide/#cell-N, цель — ячейка интерактива или первая ячейка слайда."""
    problems = []
    for token in ('data-cell', 'data-slide', "'cell-'", 'slide.cells', 'cell.interactive'):
        if token not in js:
            problems.append(f'в deck.js нет перехода по {token}')
    if re.search(r'cells\s*\[\s*0\s*\]', js) is None:
        problems.append('нет перехода к первой ячейке слайда')
    for token in ('kernel.js', 'widgets.js', 'server.json', '\u25b6', 'runControls', 'precomputedInteract'):
        if token in js:
            problems.append(f'на слайдах интерактив/ядро: {token!r}')
    return problems


def _extra_product_problems(text, name=''):
    """VIS-37: нет печати/синхронизации/таймера/заметок ведущего и новых хранилищ."""
    problems = []
    for rx, what in ((r'@media\s+print', '@media print'), (r'@page\b', '@page'),
                     (r'\bBroadcastChannel\b', 'BroadcastChannel'), (r'\blocalStorage\b', 'localStorage'),
                     (r'\bsessionStorage\b', 'sessionStorage'), (r'\bWebSocket\b', 'WebSocket'),
                     (r'\bIndexedDB\b', 'IndexedDB')):
        if re.search(rx, text):
            problems.append(f'{name}: есть {what}')
    return problems


def _git(*args, cwd=ROOT):
    try:
        r = subprocess.run(['git', '-c', 'core.quotepath=off', *args], cwd=cwd, capture_output=True,
                           stdin=subprocess.DEVNULL)
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


def _first_added(path, cwd=ROOT):
    out = _git('log', '--format=%H', '--diff-filter=A', '--reverse', '--', path, cwd=cwd)
    if out is None:
        return None
    lines = [ln.strip() for ln in out.decode('ascii', 'replace').splitlines() if ln.strip()]
    return lines[0] if lines else None


def _closing_commit(cwd=ROOT):
    """Закрывающий коммит VIS-09b: первый коммит, добавивший tests/test_VIS09b.py; None до коммита."""
    return _first_added('tests/test_VIS09b.py', cwd=cwd)


def _start_commit(cwd=ROOT):
    """База границ диффа VIS-70: коммит, предшествующий первому изменению по задаче, — родитель закрывающего
    коммита (реализации). Так чужие коммиты, случившиеся между спеку-коммитом и реализацией, в дифф задачи не
    попадают (в этой истории START = `closing^` = 54b4ff4, чужой коммит VIS-09a)."""
    closing = _closing_commit(cwd=cwd)
    if closing is None:
        return None
    out = _git('rev-parse', f'{closing}^', cwd=cwd)
    if out is None:
        return None
    sha = out.decode('ascii', 'replace').strip()
    return sha or None


ALLOWED_RX = [
    r'^specs/VIS-09b\.md$',
    r'^design/tokens\.json$',
    r'^design/build_tokens\.py$',
    r'^env/css/app\.css$',
    r'^env/js/deck\.js$',
    r'^env/read\.html$',
    r'^env/build\.py$',
    r'^env/README\.md$',
    r'^tests/test_VIS09b\.py$',
    r'^tests/test_ENV01\.py$',
    r'^tests/README\.md$',
    r'^reports/(coder|tester|reviewer)-VIS-09b\.md$',
    r'^reports/cycles/VIS-09b-.*\.json$',
]
FORBIDDEN_RX = [
    r'\.ipynb$',
    r'^1\. Дизайн и анализ экспериментов/',
    r'^figures/',
    r'^env/js/(?:read|render|index|presenter|audience|kernel|widgets|store|notes)\.js$',
    r'^env/(?:index|presenter|audience)\.html$',
    r'^env/serve\.py$',
    r'^env/jupyter_config\.py$',
    r'^site/',
    r'^course_viz/',
    r'^docs/decisions/',
    r'^docs/PROGRESS\.md$',
    r'^IMPROVEMENT-BACKLOG\.md$',
    r'^tests/(?!test_VIS09b\.py$|test_ENV01\.py$|README\.md$)',
]


def outside_allowed(paths):
    return [p for p in paths if not any(re.match(rx, p) for rx in ALLOWED_RX)]


def in_forbidden(paths):
    return [p for p in paths if any(re.search(rx, p) for rx in FORBIDDEN_RX)]


def _paths(start, end=None, cwd=ROOT):
    if start is None:
        return None
    if end is not None:
        out = _git('diff', '--name-only', start, end, cwd=cwd)
        return [ln for ln in out.decode('utf-8').splitlines() if ln] if out is not None else None
    diff = _git('diff', '--name-only', start, cwd=cwd)
    untracked = _git('ls-files', '--others', '--exclude-standard', cwd=cwd)
    if diff is None or untracked is None:
        return None
    return sorted({ln for ln in diff.decode('utf-8').splitlines() + untracked.decode('utf-8').splitlines() if ln})


def _task_paths(cwd=ROOT):
    end = _closing_commit(cwd=cwd)
    if end is None:
        # до коммита: база — последний коммит с темой VIS-09b (спека), дифф включает рабочее дерево
        out = _git('log', '--format=%H', '-1', '--extended-regexp', '--grep=^VIS-09b:', cwd=cwd)
        if out is None:
            return None
        lines = [ln.strip() for ln in out.decode('ascii', 'replace').splitlines() if ln.strip()]
        return _paths(lines[0], None, cwd=cwd) if lines else None
    start = _start_commit(cwd=cwd)
    return _paths(start, end, cwd=cwd) if start else None


# ---------------------------------------------------------------- VIS-27

def test_vis27_tokens_canvas_16_9_and_css_vars():
    """VIS-27: холст 16:9 и кегли в tokens.json, --slide-* в app.css до `:root,`, только разрешённые переменные."""
    problems = _canvas_problems(_tokens(), CSS.read_text(encoding='utf-8'))
    assert problems == [], problems


def test_vis27_generator_check_rc0():
    """VIS-27/Т.3: design/build_tokens.py --check подтверждает app.css = вывод генератора."""
    proc = subprocess.run([sys.executable, str(ROOT / 'design' / 'build_tokens.py'), '--check'], cwd=ROOT,
                          capture_output=True, text=True, encoding='utf-8', timeout=120)
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_vis27_deck_js_scales_by_min_axis_from_tokens():
    """VIS-27: deck.js вычисляет k = min(vw/w, vh/h) из --slide-canvas-*, transform: scale(k), без литералов."""
    js = DECK_JS.read_text(encoding='utf-8')
    assert _scale_problems(js) == [], _scale_problems(js)


def test_vis27_detectors_single_axis_literal_and_var_missing_are_caught():
    """VIS-27, детекторы: масштаб по одной оси, литерал 1920/1080, размеры не из токенов — красные."""
    js = DECK_JS.read_text(encoding='utf-8')
    assert _scale_problems(js) == []
    assert _scale_problems(js.replace('Math.min(vw / width, vh / height)', 'vw / width'))
    assert _scale_problems(js.replace("cssPx('--slide-canvas-w')", '1920'))
    no_min = re.sub(r'Math\.min\([^)]*\)', 'vw / width', js)
    assert 'нет k = Math.min' in ' '.join(_scale_problems(no_min))


# ---------------------------------------------------------------- VIS-28

def test_vis28_every_slide_font_size_is_token_at_least_n():
    """VIS-28: каждое font-size слайдового блока — var(--slide-*) со значением ≥ N = slide.font.min."""
    tokens = _tokens()
    assert _font_problems(CSS.read_text(encoding='utf-8'), tokens) == [], _font_problems(
        CSS.read_text(encoding='utf-8'), tokens)


def test_vis28_detector_literal_and_below_min_and_n_read_from_tokens():
    """VIS-28, детекторы: литерал кегля и кегль < N ловятся; N читается из tokens.json (не литерал)."""
    css = CSS.read_text(encoding='utf-8')
    tokens = _tokens()
    assert _font_problems(css, tokens) == []
    mutant = css.replace('font-size: var(--slide-font-body);', 'font-size: 18px;', 1)
    assert mutant != css
    assert any('не var(--slide-*)' in p for p in _font_problems(mutant, tokens))
    raised = json.loads(json.dumps(tokens))
    raised['slide']['font']['min'] = raised['slide']['font']['title'] + 1
    assert _font_problems(css, raised), 'N не читается из tokens.json'
    low = css.replace('--slide-font-body: 36px;', '--slide-font-body: 10px;', 1)
    assert low != css
    assert any('< N=' in p for p in _font_problems(low, tokens))


# ---------------------------------------------------------------- данные сборки

def _built_env(built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    return built_site.out / 'env'


def _manifest(env_dir):
    return json.loads((env_dir / 'manifest.json').read_text(encoding='utf-8'))


def _lesson_data(env_dir, manifest):
    out = {}
    for lesson in manifest['lessons']:
        out[lesson['slug']] = json.loads(
            (env_dir / 'data' / f"{lesson['slug']}.json").read_text(encoding='utf-8'))
    return out


# ---------------------------------------------------------------- VIS-29

def _layout_data_problems(datas):
    problems = []
    for slug, data in datas.items():
        deck = data.get('deck')
        if not isinstance(deck, dict) or not isinstance(deck.get('slides'), list):
            problems.append(f'{slug}: нет deck.slides')
            continue
        if deck.get('split') not in ('auto', 'marked'):
            problems.append(f'{slug}: split={deck.get("split")!r}')
        if deck.get('draft') != (deck.get('split') == 'auto'):
            problems.append(f'{slug}: draft != (split == auto)')
        for k, slide in enumerate(deck['slides']):
            if slide.get('n') != k:
                problems.append(f'{slug}: deck[{k}].n={slide.get("n")!r}')
            if slide.get('layout') not in LAYOUTS:
                problems.append(f'{slug}: layout={slide.get("layout")!r}')
            for key in ('n', 'layout', 'cells', 'title', 'figures', 'text_chars', 'fragments'):
                if key not in slide:
                    problems.append(f'{slug}: deck[{k}] без {key}')
            if not isinstance(slide.get('cells'), list) or not all(isinstance(i, int) for i in slide['cells']):
                problems.append(f'{slug}: deck[{k}].cells не список индексов')
        if deck.get('split') == 'auto':
            if len(deck['slides']) != len(data.get('slides') or []):
                problems.append(f'{slug}: auto-колода не 1:1 со slides чтения')
            else:
                for deck_slide, read_slide in zip(deck['slides'], data['slides']):
                    if deck_slide['cells'] != read_slide['cells'] or deck_slide['title'] != read_slide['title']:
                        problems.append(f'{slug}: auto-слайд {deck_slide["n"]} расходится со слайдом чтения')
    return problems


def test_vis29_layouts_are_computed_on_build(built_site):
    """VIS-29: layout ∈ {title, hero, columns, text} в данных всех 24 занятий; auto-колода — 1:1 чтению."""
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    assert len(datas) == 24, len(datas)
    assert _layout_data_problems(datas) == [], _layout_data_problems(datas)[:10]


def test_vis29_js_does_not_choose_layout_and_overflow_is_visible():
    """VIS-29: deck.js не выбирает layout (только читает slide.layout); CSS не обрезает, индикатор есть."""
    js = DECK_JS.read_text(encoding='utf-8')
    css = CSS.read_text(encoding='utf-8')
    assert _js_layout_problems(js) == [], _js_layout_problems(js)
    assert _overflow_problems(css, js) == [], _overflow_problems(css, js)


def test_vis29_detectors_layout_in_js_and_hidden_overflow_are_caught():
    """VIS-29, детекторы: выбор layout в JS и overflow: hidden/без индикатора ловятся."""
    js = DECK_JS.read_text(encoding='utf-8')
    css = CSS.read_text(encoding='utf-8')
    assert _js_layout_problems(js) == []
    mutant = js.replace('canvas.dataset.layout = slide.layout;',
                        "canvas.dataset.layout = slide.figures > 1 ? 'columns' : 'text';", 1)
    assert mutant != js
    assert _js_layout_problems(mutant)
    hidden = css.replace('.deck-canvas {\n  position: relative;',
                         '.deck-canvas {\n  position: relative;\n  overflow: hidden;', 1)
    assert hidden != css
    assert _overflow_problems(hidden, js)
    assert _overflow_problems(css, js.replace('deck-overflow', 'deck-silent'))


# ---------------------------------------------------------------- VIS-30

def _cell_is_figure(cell):
    if cell.get('figures') or cell.get('interact'):
        return True
    for out in cell.get('outputs') or []:
        if out.get('output_type') in ('execute_result', 'display_data') and any(
                mime in (out.get('data') or {}) for mime in FIG_MIMES):
            return True
    return False


def _png_aspect(b64):
    if not isinstance(b64, str):
        return None
    head = b64[:256]
    try:
        raw = base64.b64decode(head + '=' * ((4 - len(head) % 4) % 4))
    except (ValueError, TypeError):
        return None
    if raw[:8] != b'\x89PNG\r\n\x1a\n' or len(raw) < 24:
        return None
    w, h = int.from_bytes(raw[16:20], 'big'), int.from_bytes(raw[20:24], 'big')
    return w / h if w and h else None


def _svg_aspect(text):
    m = re.search(r'<svg\b([^>]*)>', text, re.S)
    if not m:
        return None
    attrs = dict(re.findall(r'\s([\w:-]+)\s*=\s*"([^"]*)"', m.group(1)))
    def num(v):
        mm = re.fullmatch(r'([\d.]+)(?:px)?', (v or '').strip())
        return float(mm.group(1)) if mm else None
    w, h = num(attrs.get('width')), num(attrs.get('height'))
    if w and h:
        return w / h
    box = [float(x) for x in re.findall(r'-?[\d.]+', attrs.get('viewBox') or '')]
    if len(box) == 4 and box[2] > 0 and box[3] > 0:
        return box[2] / box[3]
    return None


def _cell_aspect(cell):
    for item in (cell.get('figure_aspects') or []):
        if isinstance(item, (int, float)) and item > 0:
            return float(item)
    items = ([cell.get('interact')] if cell.get('interact') else []) + list(cell.get('interact_more') or [])
    for it in items:
        for frame in (it or {}).get('frames') or []:
            asp = frame.get('aspect')
            for a in (asp if isinstance(asp, list) else [asp]):
                if isinstance(a, (int, float)) and a > 0:
                    return float(a)
    for out in cell.get('outputs') or []:
        if out.get('output_type') not in ('execute_result', 'display_data'):
            continue
        data = out.get('data') or {}
        if 'image/png' in data:
            a = _png_aspect(data['image/png'])
            if a:
                return a
        for mime in ('image/svg', 'image/svg+xml'):
            if mime in data:
                svg = data[mime]
                if isinstance(svg, list):
                    svg = ''.join(str(x) for x in svg)
                if isinstance(svg, str):
                    a = _svg_aspect(svg)
                    if a:
                        return a
        if 'application/vnd.plotly.v1+json' in data:
            spec = data['application/vnd.plotly.v1+json']
            if isinstance(spec, str):
                try:
                    spec = json.loads(spec)
                except ValueError:
                    spec = None
            layout = (spec or {}).get('layout') or {}
            w, h = layout.get('width'), layout.get('height')
            if isinstance(w, (int, float)) and isinstance(h, (int, float)) and w > 0 and h > 0:
                return float(w) / float(h)
    return None


def _hero_data_problems(datas, slide_tokens):
    problems = []
    limit = slide_tokens['hero']['max_text_chars']
    min_aspect = slide_tokens['hero']['min_aspect']
    for slug, data in datas.items():
        cells = data.get('cells') or []
        for slide in (data.get('deck') or {}).get('slides') or []:
            if slide.get('layout') != 'hero':
                continue
            figs = [i for i in slide['cells'] if 0 <= i < len(cells) and _cell_is_figure(cells[i])]
            if len(figs) != 1:
                problems.append(f'{slug}:{slide["n"]}: hero с {len(figs)} фигурными ячейками')
                continue
            if slide.get('figures') != 1:
                problems.append(f'{slug}:{slide["n"]}: figures={slide.get("figures")}')
            if slide.get('text_chars', 0) > limit:
                problems.append(f'{slug}:{slide["n"]}: text_chars {slide.get("text_chars")} > {limit}')
            aspect = _cell_aspect(cells[figs[0]])
            if aspect is None or aspect <= min_aspect:
                problems.append(f'{slug}:{slide["n"]}: aspect {aspect} ≤ {min_aspect}')
    return problems


def _svg_min_font(path):
    text = path.read_text(encoding='utf-8', errors='ignore')
    fonts = [float(x) for x in re.findall(r'font-size:\s*([\d.]+)px', text)]
    fonts += [float(x) for x in re.findall(r'font-size="([\d.]+)', text)]
    return min(fonts) if fonts else None


def _hero_svg_font_problems(datas, env_dir, slide_tokens):
    """VIS-30: кегль текста SVG-героя ≥ N в слоте (svg_font_px × slot_w / 900 ≥ N)."""
    n = slide_tokens['font']['min']
    slot_w = slide_tokens['canvas']['w'] - 2 * slide_tokens['canvas']['pad']
    problems = []
    for slug, data in datas.items():
        cells = data.get('cells') or []
        for slide in (data.get('deck') or {}).get('slides') or []:
            if slide.get('layout') != 'hero':
                continue
            for i in slide['cells']:
                if not (0 <= i < len(cells)) or not _cell_is_figure(cells[i]):
                    continue
                cell = cells[i]
                figs = cell.get('figures')
                entries = figs if isinstance(figs, list) else ([figs] if figs else [])
                for entry in entries:
                    light = (entry or {}).get('light') or ''
                    if not light.lower().endswith('.svg'):
                        continue
                    path = env_dir / light
                    font = _svg_min_font(path) if path.is_file() else None
                    if font is not None and font * slot_w / 900 < n:
                        problems.append(f'{slug}:{slide["n"]}: кегль SVG {font} × {slot_w} / 900 < {n}')
    return problems


def test_vis30_hero_conditions_on_built_data(built_site):
    """VIS-30: hero — ровно 1 фигурная ячейка, text_chars ≤ лимита, aspect > порога; SVG-герой читаем (≥ N)."""
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    tokens = _slide_tokens()
    assert _hero_data_problems(datas, tokens) == [], _hero_data_problems(datas, tokens)[:10]
    assert _hero_svg_font_problems(datas, env_dir, tokens) == [], _hero_svg_font_problems(datas, env_dir, tokens)


# ---- синтетика раскладки (без браузера)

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


def _svg_output(width, height):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}px" height="{height}px"></svg>'
    return [{'output_type': 'display_data', 'data': {'image/svg+xml': svg}}]


def _deck_of(cells):
    mod = _load_env_build()
    lesson = SimpleNamespace(id='9.99', slug='x99')
    return mod.build_lesson_data({'cells': cells}, lesson)['deck']


def _deck_nb(md_text, figures, width=200, height=100):
    cells = [_md_cell('# Слайд\n\n' + md_text)]
    cells += [_code_cell(_svg_output(width, height)) for _ in range(figures)]
    return _deck_of(cells)


def test_vis30_synthetic_layout_rules():
    """VIS-30/Т.4: title/hero/columns/text по правилам; квадрат и длинный текст не hero; > columns_max — ошибка."""
    tokens = _slide_tokens()
    max_chars = tokens['hero']['max_text_chars']
    min_aspect = tokens['hero']['min_aspect']
    columns_max = tokens['layout']['columns_max']
    # title: одна markdown-ячейка с ATX-заголовком, 0 фигур
    deck = _deck_of([_md_cell('# Титул\n\nПодзаголовок')])
    assert deck['slides'][0]['layout'] == 'title', deck['slides'][0]
    assert deck['draft'] is True and deck['split'] == 'auto'
    # hero: одна широкая фигура и короткий текст
    deck = _deck_nb('Короткий тезис', 1, width=200, height=100)
    slide = deck['slides'][0]
    assert slide['layout'] == 'hero', slide
    assert slide['figures'] == 1 and slide['text_chars'] <= max_chars
    # квадрат не hero (aspect ≤ min_aspect)
    square = _deck_nb('Короткий тезис', 1, width=100, height=100)
    assert square['slides'][0]['layout'] != 'hero', square['slides'][0]
    assert (100 / 100) <= min_aspect
    # текст сверх лимита не hero
    long_text = _deck_nb('а' * (max_chars + 20), 1, width=200, height=100)
    assert long_text['slides'][0]['layout'] != 'hero', long_text['slides'][0]
    assert long_text['slides'][0]['text_chars'] > max_chars
    # две фигуры — columns без ошибки; больше columns_max — columns + видимая ошибка разметки
    two = _deck_nb('Текст', columns_max, width=200, height=100)
    assert two['slides'][0]['layout'] == 'columns', two['slides'][0]
    assert 'layout_error' not in two['slides'][0]
    many = _deck_nb('Текст', columns_max + 1, width=200, height=100)
    assert many['slides'][0]['layout'] == 'columns', many['slides'][0]
    assert many['slides'][0].get('layout_error') == 'columns_max'
    # plotly-вывод: пропорция из layout.width/height
    spec = json.dumps({'data': [], 'layout': {'width': 200, 'height': 100}})
    plotly = _deck_of([_md_cell('# Слайд\n\nТезис'),
                       _code_cell([{'output_type': 'display_data',
                                    'data': {'application/vnd.plotly.v1+json': spec}}])])
    assert plotly['slides'][0]['figures'] == 1
    assert plotly['slides'][0]['layout'] == 'hero', plotly['slides'][0]
    # marked: в колоду идут только помеченные ячейки, непомеченные остаются чтению
    marked = _deck_of([
        _md_cell('# A', 'slide'),
        _md_cell('не помечена'),
        _md_cell('шаг', 'fragment'),
        _code_cell(_svg_output(200, 100), 'slide'),
    ])
    assert marked['split'] == 'marked' and marked['draft'] is False
    assert marked['slides'][0]['cells'] == [0, 2], marked['slides'][0]
    assert marked['slides'][0]['fragments'] == 1
    assert marked['slides'][1]['cells'] == [3], marked['slides'][1]


def test_vis30_detector_mutant_hero_caught():
    """VIS-30, детектор: hero с двумя фигурами / квадратом / текстом сверх лимита ловится."""
    tokens = _slide_tokens()
    good = {'x': {'cells': [{'i': 0, 'type': 'code', 'outputs': _svg_output(200, 100)}],
                  'deck': {'slides': [{'n': 0, 'layout': 'hero', 'cells': [0], 'figures': 1,
                                       'text_chars': 0}]}}}
    assert _hero_data_problems(good, tokens) == []  # одна широкая фигура, короткий текст — чисто
    # две фигурные ячейки — hero недопустим
    two = {'x': {'cells': [{'i': 0, 'type': 'code', 'outputs': _svg_output(200, 100)},
                           {'i': 1, 'type': 'code', 'outputs': _svg_output(200, 100)}],
                 'deck': {'slides': [{'n': 0, 'layout': 'hero', 'cells': [0, 1], 'figures': 2,
                                      'text_chars': 0}]}}}
    assert _hero_data_problems(two, tokens)
    square = {'x': {'cells': [{'i': 0, 'type': 'code', 'outputs': _svg_output(100, 100)}],
                    'deck': {'slides': [{'n': 0, 'layout': 'hero', 'cells': [0], 'figures': 1,
                                         'text_chars': 0}]}}}
    assert _hero_data_problems(square, tokens)
    limit = tokens['hero']['max_text_chars']
    long_text = {'x': {'cells': [{'i': 0, 'type': 'code', 'outputs': _svg_output(200, 100)}],
                       'deck': {'slides': [{'n': 0, 'layout': 'hero', 'cells': [0], 'figures': 1,
                                            'text_chars': limit + 1}]}}}
    assert _hero_data_problems(long_text, tokens)
    # кегль SVG-героя: порог слота = N × 900 / slot_w
    slot_w = tokens['canvas']['w'] - 2 * tokens['canvas']['pad']
    n = tokens['font']['min']
    border = n * 900 / slot_w
    assert border * slot_w / 900 >= n
    assert (border - 0.01) * slot_w / 900 < n


# ---------------------------------------------------------------- VIS-35

def test_vis35_button_key_switch_and_static_reading():
    """VIS-35: кнопка/клавиша P, переключение без перезагрузки и без потери состояния; read.js — статика."""
    html = READ_HTML.read_text(encoding='utf-8')
    js = DECK_JS.read_text(encoding='utf-8')
    rjs = READ_JS.read_text(encoding='utf-8')
    assert _switch_problems(html, js) == [], _switch_problems(html, js)
    assert _read_static_problems(rjs) == [], _read_static_problems(rjs)
    # deck.js — отдельный модуль: импортирует render/theme, не входит в граф read.js, не тянет ядро/виджеты.
    imports = sorted(re.findall(r"from '([^']+)'", js))
    assert imports == ['./render.js', './theme.js'], imports
    for token in ('kernel.js', 'widgets.js', 'server.json', '\u25b6', 'runControls', 'WebSocket'):
        assert token not in js, token
    fetches = sorted(re.findall(r'fetch\(([^)]*)\)', js))
    assert fetches == sorted(["'manifest.json'", "'data/' + s + '.json'"]), fetches
    assert './deck.js' not in rjs
    assert sorted(re.findall(r"from '([^']+)'", rjs)) == ['./render.js', './theme.js']
    # «Вести» не появляются: index.js без presenter/audience/«Вести».
    index = INDEX_JS.read_text(encoding='utf-8')
    for token in ('presenter.html', 'audience.html', 'Вести', '.lesson-action'):
        assert token not in index, token


def test_vis35_detectors_reload_app_destruction_and_read_static_are_caught():
    """VIS-35, детекторы: перезагрузка, разрушение #app, новый импорт/fetch/ядро в read.js — красные."""
    html = READ_HTML.read_text(encoding='utf-8')
    js = DECK_JS.read_text(encoding='utf-8')
    rjs = READ_JS.read_text(encoding='utf-8')
    assert _switch_problems(html, js) == []
    assert _switch_problems(html, js + '\nlocation.reload();\n')
    assert _switch_problems(html, js + "\ndocument.getElementById('app').textContent = '';\n")
    assert _switch_problems(html, js.replace("ev.key === 'p' || ev.key === 'P' || ev.code === 'KeyP'", 'false'))
    assert _read_static_problems(rjs) == []
    assert _read_static_problems("import { x } from './deck.js';\n" + rjs)
    assert _read_static_problems("import { kernel } from './kernel.js';\n" + rjs)
    assert _read_static_problems(rjs.replace("'manifest.json'", "'server.json'", 1))


# ---------------------------------------------------------------- VIS-36

def test_vis36_transitions_structural():
    """VIS-36: переходы по data-cell/data-slide/#cell-N; цель — интерактив или первая ячейка; на слайдах нет ▶/ядра."""
    js = DECK_JS.read_text(encoding='utf-8')
    assert _transition_problems(js) == [], _transition_problems(js)


def test_vis36_target_cells_are_in_slide_and_exist(built_site):
    """VIS-36: цель «слайд → чтение» (интерактив иначе первая ячейка) есть среди ячеек слайда и данных."""
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    problems = []
    for slug, data in datas.items():
        cells = {c['i']: c for c in data.get('cells') or []}
        for slide in (data.get('deck') or {}).get('slides') or []:
            indices = [i for i in slide.get('cells') or [] if i in cells]
            if not indices:
                problems.append(f'{slug}:{slide["n"]}: пустой слайд колоды')
                continue
            interactive = [i for i in indices if cells[i].get('interactive')]
            target = interactive[0] if interactive else indices[0]
            if target not in slide['cells'] or target not in cells:
                problems.append(f'{slug}:{slide["n"]}: цель {target} вне слайда/данных')
    assert problems == [], problems[:10]


def test_vis36_detector_mutant_non_interactive_or_no_hook_is_caught():
    """VIS-36, детектор: без cell.interactive / data-cell / первой ячейки / с ▶ — красный."""
    js = DECK_JS.read_text(encoding='utf-8')
    assert _transition_problems(js) == []
    assert _transition_problems(js.replace('cell.interactive', 'cell.active'))
    assert _transition_problems(js.replace('data-cell', 'data-x'))
    assert _transition_problems(js + '\nconst runControls = true;\n')


# ---------------------------------------------------------------- VIS-37

def test_vis37_no_print_sync_timer_and_protected_files():
    """VIS-37: нет печати/таймера/синхронизации/новых хранилищ; presenter/audience и их тесты не тронуты."""
    css = CSS.read_text(encoding='utf-8')
    js = DECK_JS.read_text(encoding='utf-8')
    html = READ_HTML.read_text(encoding='utf-8')
    rjs = READ_JS.read_text(encoding='utf-8')
    problems = (_extra_product_problems(css, 'app.css') + _extra_product_problems(js, 'deck.js')
                + _extra_product_problems(html, 'read.html'))
    assert problems == [], problems
    assert '@media print' not in css and '@page' not in css
    # read.js/read.html — существующие ключи/каналы чтения не наши и не меняются (VIS-37 про новые хранилища deck.js).
    assert 'BroadcastChannel' not in js and 'localStorage' not in js and 'setInterval' not in js
    assert 'localStorage' in rjs  # раскрытия/оглавление чтения как были
    task = _task_paths()
    if task is not None:
        protected = ('env/presenter.html', 'env/audience.html', 'env/js/presenter.js', 'env/js/audience.js',
                     'env/js/read.js', 'env/js/render.js', 'env/js/index.js', 'env/index.html',
                     'env/serve.py', 'tests/test_ENV07.py', 'tests/test_ENV20.py', 'tests/test_ENV26.py',
                     'tests/test_ENV45.py', 'tests/test_ENV27.py', 'tests/test_ENV10.py', 'tests/test_ENV23.py',
                     'tests/test_ENV51.py', 'tests/test_VIS01.py', 'tests/test_VIS09a.py')
        assert [p for p in task if p in protected] == []


def test_vis37_detectors_print_broadcast_new_storage_are_caught():
    """VIS-37, детекторы: @media print/@page/BroadcastChannel/localStorage ловятся."""
    assert _extra_product_problems('@media print { .x { display: none; } }', 'css')
    assert _extra_product_problems('@page { margin: 0; }', 'css')
    assert _extra_product_problems("new BroadcastChannel('x');", 'js')
    assert _extra_product_problems("localStorage.setItem('x', '1');", 'js')


# ---------------------------------------------------------------- VIS-70

def test_vis70_task_diff_within_allowed_paths():
    """VIS-70: дифф START..<закрывающий> ⊆ «Разрешённые пути»; путей из «Не входит» нет."""
    start = _start_commit()
    if start is None:
        pytest.skip('нет коммита спеки VIS-09b и git-объектов для диффа')
    task = _task_paths()
    if task is None:
        pytest.skip('нет git-объектов для диффа VIS-09b')
    assert task, 'дифф VIS-09b пуст — граничный тест не проверил бы ничего'
    outside, forbidden = outside_allowed(task), in_forbidden(task)
    assert outside == [], f'вне разрешённых путей: {outside}'
    assert forbidden == [], f'пути из «Не входит»: {forbidden}'


def test_vis70_detector_lists_and_synthetic_history(tmp_path):
    """VIS-70, детекторы: списки путей; синтетическая история — путь после закрывающего не входит, запрет в задаче ловится."""
    allowed = ['specs/VIS-09b.md', 'design/tokens.json', 'design/build_tokens.py', 'env/css/app.css',
               'env/js/deck.js', 'env/read.html', 'env/build.py', 'env/README.md', 'tests/test_VIS09b.py',
               'tests/test_ENV01.py', 'tests/README.md', 'reports/coder-VIS-09b.md',
               'reports/tester-VIS-09b.md', 'reports/reviewer-VIS-09b.md',
               'reports/cycles/VIS-09b-round-1.json']
    assert outside_allowed(allowed) == [] and in_forbidden(allowed) == []
    banned = ['1. Дизайн и анализ экспериментов/02. X/lecture.ipynb', 'figures/l02/manifest.json',
              'figures/build.py', 'env/js/read.js', 'env/js/render.js', 'env/js/index.js', 'env/js/presenter.js',
              'env/js/audience.js', 'env/index.html', 'env/presenter.html', 'env/audience.html', 'env/serve.py',
              'site/build_site.py', 'course_viz/charts.py', 'docs/decisions/0047-visual-language.md',
              'docs/PROGRESS.md', 'IMPROVEMENT-BACKLOG.md', 'tests/test_VIS09a.py', 'tests/test_VIS01.py']
    for path in banned:
        assert outside_allowed([path]) == [path] or in_forbidden([path]) == [path], path
        assert in_forbidden([path]), path
    repo = tmp_path / 'repo'
    repo.mkdir()
    if _git('init', '-q', cwd=repo) is None:
        pytest.skip('в окружении нет git: синтетическая история невозможна')
    shas = []
    for msg, rels in (('base', ['README.md']),
                      ('VIS-09b: спека', ['specs/VIS-09b.md']),
                      ('VIS-09b: реализация', ['env/js/deck.js', 'tests/test_VIS09b.py']),
                      ('later', ['figures/l02/manifest.json'])):
        for rel in rels:
            p = repo / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(msg + '\n', encoding='utf-8')
        assert _git('add', '-A', cwd=repo) is not None
        assert _git('-c', 'user.name=vis09b', '-c', 'user.email=vis09b@example.com', 'commit', '-q', '-m', msg,
                    cwd=repo) is not None
        sha = _git('rev-parse', 'HEAD', cwd=repo)
        assert sha is not None
        shas.append(sha.decode('ascii').strip())
    start, closing = shas[1], shas[2]
    assert _start_commit(cwd=repo) == start
    assert _closing_commit(cwd=repo) == closing
    paths = _paths(start, closing, cwd=repo)
    assert paths == ['env/js/deck.js', 'tests/test_VIS09b.py'], paths
    assert outside_allowed(paths) == [] and in_forbidden(paths) == []
    later = _paths(start, 'HEAD', cwd=repo)
    assert 'figures/l02/manifest.json' in later and in_forbidden(later) == ['figures/l02/manifest.json']
    mutant = tmp_path / 'mutant'
    mutant.mkdir()
    assert _git('init', '-q', cwd=mutant) is not None
    (mutant / 'specs').mkdir()
    (mutant / 'specs' / 'VIS-09b.md').write_text('spec\n', encoding='utf-8')
    assert _git('add', '-A', cwd=mutant) is not None
    assert _git('-c', 'user.name=vis09b', '-c', 'user.email=vis09b@example.com', 'commit', '-q', '-m', 'spec',
                cwd=mutant) is not None
    (mutant / 'env' / 'js').mkdir(parents=True)
    (mutant / 'env' / 'js' / 'deck.js').write_text('x\n', encoding='utf-8')
    (mutant / 'env' / 'js' / 'read.js').write_text('y\n', encoding='utf-8')
    (mutant / 'tests').mkdir()
    (mutant / 'tests' / 'test_VIS09b.py').write_text('z\n', encoding='utf-8')
    assert _git('add', '-A', cwd=mutant) is not None
    assert _git('-c', 'user.name=vis09b', '-c', 'user.email=vis09b@example.com', 'commit', '-q', '-m',
                'VIS-09b: mutant', cwd=mutant) is not None
    mstart = _start_commit(cwd=mutant)
    mpaths = _paths(mstart, 'HEAD', cwd=mutant)
    assert 'env/js/read.js' in mpaths and in_forbidden(mpaths) == ['env/js/read.js']


# ---------------------------------------------------------------- VIS-71

def _reading_data_problems(manifest, datas, expected_lessons=24):
    problems = []
    if manifest.get('schema_version') != 2:
        problems.append(f'manifest.schema_version={manifest.get("schema_version")!r}')
    lessons = manifest.get('lessons') or []
    if len(lessons) != expected_lessons:
        problems.append(f'занятий {len(lessons)}, а не {expected_lessons}')
    total = sum(l.get('slides', 0) for l in lessons)
    if total != READING_SLIDES:
        problems.append(f'слайдов чтения {total}, а не {READING_SLIDES}')
    for lesson in lessons:
        slug = lesson.get('slug')
        data = datas.get(slug)
        if data is None:
            problems.append(f'{slug}: нет данных')
            continue
        if data.get('schema_version') != 2:
            problems.append(f'{slug}: data.schema_version={data.get("schema_version")!r}')
        deck = data.get('deck')
        if not isinstance(deck, dict) or not isinstance(deck.get('slides'), list):
            problems.append(f'{slug}: нет deck')
            continue
        if lesson.get('deck_slides') != len(deck['slides']):
            problems.append(f'{slug}: deck_slides {lesson.get("deck_slides")} != {len(deck["slides"])}')
    return problems


def test_vis71_reading_data_and_manifest_unchanged(built_site):
    """VIS-71: чтение не изменилось (schema 2, число слайдов, строка сборки), deck_slides == len(deck.slides)."""
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    problems = _reading_data_problems(manifest, datas)
    assert problems == [], problems
    assert f'env: lessons 24, slides {READING_SLIDES}' in built_site.proc.stdout, built_site.proc.stdout[-1000:]
    assert len(datas) == 24
    task = _task_paths()
    if task is not None:
        assert [p for p in task if re.match(r'^figures/', p)] == [], 'фигурные манифесты/файлы не трогаются'
        assert not [p for p in task if re.search(r'figures/.*/manifest\.json$', p)]


def test_vis71_detector_mutants_schema_slides_deck_slides_are_caught():
    """VIS-71, детекторы: schema_version 3, изменение числа слайдов, расхождение deck_slides ловятся."""
    manifest = {'schema_version': 2, 'lessons': [
        {'slug': 'l01', 'slides': READING_SLIDES, 'deck_slides': 1}]}
    datas = {'l01': {'schema_version': 2, 'deck': {'slides': [{'n': 0}]}}}
    assert _reading_data_problems(manifest, datas, expected_lessons=1) == []
    bad_schema = json.loads(json.dumps(manifest))
    bad_schema['schema_version'] = 3
    assert _reading_data_problems(bad_schema, datas, expected_lessons=1)
    bad_slides = json.loads(json.dumps(manifest))
    bad_slides['lessons'][0]['slides'] = READING_SLIDES + 1
    assert _reading_data_problems(bad_slides, datas, expected_lessons=1)
    bad_deck = json.loads(json.dumps(manifest))
    bad_deck['lessons'][0]['deck_slides'] = 2
    assert _reading_data_problems(bad_deck, datas, expected_lessons=1)
    bad_data = {'l01': {'schema_version': 3, 'deck': {'slides': [{'n': 0}]}}}
    assert _reading_data_problems(manifest, bad_data, expected_lessons=1)


# ---------------------------------------------------------------- VIS-72

def _deck_cell_problems(manifest, datas):
    problems = []
    for lesson in manifest['lessons']:
        slug = lesson['slug']
        data = datas.get(slug) or {}
        cells = {c['i']: c for c in data.get('cells') or []}
        for slide in (data.get('deck') or {}).get('slides') or []:
            for i in slide.get('cells') or []:
                if i not in cells:
                    problems.append(f'{slug}:{slide["n"]}: ячейки {i} нет в data.cells')
                elif cells[i].get('role') in ('notes', 'skip'):
                    problems.append(f'{slug}:{slide["n"]}: ячейка {i} роли {cells[i].get("role")}')
    return problems


def test_vis72_deck_only_from_cells(built_site):
    """VIS-72: cells колоды ⊆ индексов data.cells; заголовок/текст — из существующих ячеек; второго текста нет."""
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    assert _deck_cell_problems(manifest, datas) == [], _deck_cell_problems(manifest, datas)[:10]
    # В env/ нет файлов «текста для слайда»: единственный новый файл с «deck/slide» в имени — env/js/deck.js.
    named = sorted(p.relative_to(ROOT).as_posix() for p in ENV.rglob('*')
                   if p.is_file() and re.search(r'(?i)(slide|deck)', p.name))
    assert named == ['env/js/deck.js'], named
    problems = []
    for lesson in manifest['lessons']:
        slug = lesson['slug']
        data = datas[slug]
        nb_path = ROOT / lesson['folder'] / lesson.get('notebook', {}).get('name', 'lecture.ipynb')
        if not nb_path.is_file():
            nb_path = next((ROOT / lesson['folder']).glob('*.ipynb'), None)
        if nb_path is None:
            problems.append(f'{slug}: ноутбук не найден')
            continue
        nb = json.loads(nb_path.read_text(encoding='utf-8'))
        for slide in (data.get('deck') or {}).get('slides') or []:
            expected_title = None
            for i in slide.get('cells') or []:
                cell = nb['cells'][i]
                source = ''.join(cell.get('source', []))
                if cell.get('cell_type') == 'markdown':
                    first = source.split('\n', 1)[0]
                    m = re.match(r'^ {0,3}#{1,6}\s+(.+?)\s*$', first)
                    if m:
                        expected_title = m.group(1).rstrip('#').strip()
                        break
            if expected_title is None:
                expected_title = f'Слайд {slide["n"] + 1}'
            if slide.get('title') != expected_title:
                problems.append(f'{slug}:{slide["n"]}: title {slide.get("title")!r} != {expected_title!r}')
            for i in slide.get('cells') or []:
                nb_source = ''.join(nb['cells'][i].get('source', []))
                if data['cells'][i].get('source') != nb_source:
                    problems.append(f'{slug}:{slide["n"]}: source ячейки {i} не из ноутбука')
    assert problems == [], problems[:10]


def test_vis72_detector_cell_outside_and_second_text_are_caught():
    """VIS-72, детектор: индекс вне data.cells и ячейка notes в колоде ловятся."""
    manifest = {'schema_version': 2, 'lessons': [{'slug': 'l01', 'slides': READING_SLIDES, 'deck_slides': 1}]}
    good = {'l01': {'schema_version': 2, 'cells': [{'i': 0, 'role': 'content'}],
                    'deck': {'slides': [{'n': 0, 'cells': [0]}]}}}
    assert _deck_cell_problems(manifest, good) == []
    bad = {'l01': {'schema_version': 2, 'cells': [{'i': 0, 'role': 'content'}],
                   'deck': {'slides': [{'n': 0, 'cells': [0, 7]}]}}}
    assert _deck_cell_problems(manifest, bad)
    notes = {'l01': {'schema_version': 2, 'cells': [{'i': 0, 'role': 'notes'}],
                     'deck': {'slides': [{'n': 0, 'cells': [0]}]}}}
    assert _deck_cell_problems(manifest, notes)


# ---------------------------------------------------------------- браузерные проверки (headless; без браузера — skip)

def _browser():
    env26 = pytest.importorskip('test_ENV26')
    if not env26._find_browser():
        pytest.skip('нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена')
    return env26


def _nav(env26, cdp, url, expression, timeout=40):
    cdp.call('Page.navigate', {'url': url})
    assert env26._wait(cdp, expression, timeout=timeout), f'страница не дождалась: {expression}'


def test_vis35_browser_switch_scroll_theme_and_key(built_site):
    """VIS-35 (браузер): кнопка/клавиша P, без перезагрузки, scrollY и слайд сохраняются, тема не сбрасывает слайд."""
    env26 = _browser()
    origin = None
    with env26._static_server(built_site.out / 'env') as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            _nav(env26, cdp, origin + '/read.html#l06', "document.querySelectorAll('#app .cell').length > 0")
            y0 = env26._evaluate(cdp, "(() => { window.scrollTo(0, 2500); window.__vis09b = 42; return window.scrollY; })()")
            env26._evaluate(cdp, "document.getElementById('btn-slides').click()")
            assert env26._wait(cdp, "document.querySelector('#deck-layer.deck-open .deck-canvas') !== null")
            facts = env26._evaluate(cdp, """(() => ({
              marker: window.__vis09b,
              app: getComputedStyle(document.getElementById('app')).display,
              deck: getComputedStyle(document.getElementById('deck-layer')).display,
              search: location.search,
              pressed: document.getElementById('btn-slides').getAttribute('aria-pressed')
            }))()""")
            assert facts['marker'] == 42, 'переключение перезагрузило страницу'
            assert facts['app'] == 'none' and facts['deck'] != 'none', facts
            assert 'view=slides' in facts['search'] and 'slide=' in facts['search'], facts
            assert facts['pressed'] == 'true'
            slide0 = re.search(r'slide=(\d+)', facts['search']).group(1)
            # Смена темы перерисовывает слайд, но не сбрасывает его номер и не закрывает вид.
            env26._evaluate(cdp, "document.getElementById('btn-theme').click()")
            env26._wait(cdp, "document.querySelector('.deck-canvas') !== null")
            after_theme = env26._evaluate(cdp, """(() => ({
              open: !!document.querySelector('#deck-layer.deck-open'),
              slide: (new URLSearchParams(location.search)).get('slide')
            }))()""")
            assert after_theme['open'] and after_theme['slide'] == slide0, after_theme
            # В поле ввода P не перехватывается.
            env26._evaluate(cdp, """(() => {
              const i = document.createElement('input'); i.id = 'vis09b-input'; document.body.appendChild(i);
              i.focus(); i.dispatchEvent(new KeyboardEvent('keydown', { key: 'p', code: 'KeyP', bubbles: true }));
              i.remove();
            })()""")
            still_open = env26._evaluate(cdp, "!!document.querySelector('#deck-layer.deck-open')")
            assert still_open, 'P сработал в поле ввода'
            # P из тела страницы возвращает чтение; scrollY восстановлен; возврат в слайды — тот же слайд.
            env26._evaluate(cdp, "document.body.dispatchEvent(new KeyboardEvent('keydown', { key: 'p', code: 'KeyP', bubbles: true }))")
            assert env26._wait(cdp, "!document.querySelector('#deck-layer.deck-open')")
            back = env26._evaluate(cdp, "({ y: window.scrollY, app: getComputedStyle(document.getElementById('app')).display })")
            assert back['app'] != 'none', back
            assert abs(back['y'] - y0) <= 2, (back['y'], y0)
            env26._evaluate(cdp, "document.body.dispatchEvent(new KeyboardEvent('keydown', { key: 'p', code: 'KeyP', bubbles: true }))")
            assert env26._wait(cdp, "!!document.querySelector('#deck-layer.deck-open')")
            slide1 = env26._evaluate(cdp, "(new URLSearchParams(location.search)).get('slide')")
            assert slide1 == slide0, (slide1, slide0)


def test_vis36_browser_slide_to_reading_cell_and_back(built_site):
    """VIS-36 (браузер): «К ячейке в чтении» открывает чтение на ячейке интерактива/первой ячейке слайда."""
    env26 = _browser()
    env_dir = built_site.out / 'env'
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    pick = None
    for slug, data in datas.items():
        cells = {c['i']: c for c in data.get('cells') or []}
        for slide in (data.get('deck') or {}).get('slides') or []:
            indices = [i for i in slide.get('cells') or [] if i in cells]
            interactive = [i for i in indices if cells[i].get('interactive')]
            target = interactive[0] if interactive else (indices[0] if indices else None)
            if target is not None and target > 0:
                pick = (slug, slide['n'], target)
                break
        if pick:
            break
    assert pick, 'нет слайда с ячейкой-целью'
    slug, n, target = pick
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            _nav(env26, cdp, f'{origin}/read.html?view=slides&slide={n}#{slug}',
                 "document.querySelector('.deck-canvas') !== null")
            env26._evaluate(cdp, "document.getElementById('deck-to-read').click()")
            assert env26._wait(cdp, "!document.querySelector('#deck-layer.deck-open')")
            found = env26._wait(cdp, f"document.getElementById('cell-{target}') !== null")
            assert found, f'нет ячейки #cell-{target}'
            rect = env26._evaluate(cdp, f"""(() => {{
              const el = document.getElementById('cell-{target}');
              const r = el.getBoundingClientRect();
              return {{ top: r.top, bottom: r.bottom, vh: window.innerHeight }};
            }})()""")
            assert rect['bottom'] > 0 and rect['top'] < rect['vh'], rect


def test_vis28_29_browser_font_scale_and_overflow_indicator(built_site):
    """VIS-28/29 (браузер): computed кегль текста слайда ≥ N × k; переполнение даёт видимый индикатор."""
    env26 = _browser()
    env_dir = built_site.out / 'env'
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    n = _min_font()
    best = None
    for slug, data in datas.items():
        for slide in (data.get('deck') or {}).get('slides') or []:
            if slide.get('layout') in ('text', 'columns') and (slide.get('text_chars') or 0) > 0:
                if best is None or slide['text_chars'] > best[2]:
                    best = (slug, slide['n'], slide['text_chars'])
    assert best, 'нет текстового слайда для проверки переполнения'
    slug, n_slide, _ = best
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            _nav(env26, cdp, f'{origin}/read.html?view=slides&slide={n_slide}#{slug}',
                 "document.querySelector('.deck-canvas') !== null")
            env26._wait(cdp, "document.querySelectorAll('.deck-canvas .deck-cell').length > 0")
            facts = env26._evaluate(cdp, r"""(() => {
              const stage = document.querySelector('.deck-stage');
              const m = /scale\(([\d.]+)\)/.exec(stage.style.transform || '');
              const k = m ? parseFloat(m[1]) : 1;
              const canvas = document.querySelector('.deck-canvas');
              let minSize = Infinity;
              const walker = document.createTreeWalker(canvas, NodeFilter.SHOW_TEXT);
              while (walker.nextNode()) {
                const node = walker.currentNode;
                if (!node.nodeValue || !node.nodeValue.trim()) continue;
                const el = node.parentElement;
                if (!el) continue;
                const size = parseFloat(getComputedStyle(el).fontSize);
                if (Number.isFinite(size)) minSize = Math.min(minSize, size);
              }
              const over = document.querySelector('.deck-overflow');
              return { k, minSize, overflow: getComputedStyle(canvas).overflow,
                       indicator: !!over && getComputedStyle(over).display !== 'none' };
            })()""")
            assert facts['k'] > 0
            assert facts['minSize'] >= n * facts['k'] - 0.5, (facts, n)
            assert facts['overflow'] != 'hidden', facts
            assert facts['indicator'], 'переполнение не показано индикатором'
