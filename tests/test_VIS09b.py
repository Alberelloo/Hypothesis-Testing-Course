"""VIS-09b — режим «Слайды» в «Лектории»: колода, холст 16:9, типографика, раскладка на сборке, вид и переходы.

Постановка — specs/VIS-09b.md (Т.1–Т.8, критерии приёмки и инварианты VIS-27…VIS-30, VIS-35…VIS-37, VIS-70…VIS-73;
VIS-31…VIS-34 — 09c, здесь не проверяются; VIS-73 — круг 2: ре-бейзлайн VIS-3 под секцию `slide`). Тесты
структурные (быстрые, без браузера) и браузерные: headless Chrome/Edge по CDP, без браузера — skip с причиной
(как ENV-26/45).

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
  браузерно (круг 3): после ухода в чтение прокрутка меняется на 0, возврат открывает СОХРАНЁННЫЙ слайд A, а не
  пересчитанный scroll-spy; детектор — копия бандла со старым `openSlides(readingSlideIndex(), true)` даёт другой слайд;
- VIS-36 — переходы слайд ↔ чтение по data-cell/data-slide и deck.slides[*].cells; со слайда — к ячейке
  интерактива/первой ячейке; интерактив/ядро/▶ — только в чтении;
- VIS-37 — нет таймера/заметок ведущего/синхронизации/печати (@media print, @page), новые BroadcastChannel/
  localStorage в deck.js не появляются, presenter/audience и их тесты не тронуты;
- VIS-70 — дифф START..<закрывающий> ⊆ «Разрешённые пути», путей из «Не входит» нет (списки + синтетическая
  история); закрывающий коммит заморожен на круге 2 (ee2d221), дифф — объединение путей коммитов темы VIS-09b:
  (чужие коммиты VIS-09a внутри диапазона не входят), круг 2 (tests/test_VIS01.py) виден;
- VIS-71 — данные чтения не изменились: schema_version 2 (manifest/data), число слайдов чтения, deck_slides ==
  len(deck.slides), фигурные манифесты не в диффе (24 манифеста, единый tool_sha256), site/build_site.py не тронут,
  строка сборки `env: lessons 24, slides N` (N — сумма слайдов чтения из манифеста, ENV-68; в спеке 09a указано
  510 — корпус вырос, чтение не менялось); тесты-стражи ENV-* зелёные без правок;
- VIS-72 — колода только из ячеек: cells ⊆ индексов data.cells, title/текст из source существующих ячеек,
  в env/ нет файлов «текста для слайда» (второго текста нет);
- VIS-73 (круг 2) — верхние ключи tokens.json = 8 (7 + slide) в порядке SCHEMA_KEYS; VIS-3 в tests/test_VIS01.py
  ожидает 8 ключей и не ослаблен (палитра/шрифты/`:root,` на месте); детекторы: убран `slide` из ожиданий,
  9-й ключ в tokens.json, удалена проверка палитры.
"""
import ast
import base64
import difflib
import importlib.util
import json
import re
import shutil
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
GEN = ROOT / 'design' / 'build_tokens.py'
VIS01 = ROOT / 'tests' / 'test_VIS01.py'

# VIS-70: база границ и замороженный конец VIS-09b. START — родитель первого реализационного коммита 3bb9ad1
# (54b4ff4, перед ним уже лежат коммит спеки 5d3b817 с бэклогом/PROGRESS и чужие задачи). Конец заморожен на
# круге 2 (ee2d221, ре-бейзлайн VIS-3): между 3bb9ad1 и ee2d221 лежат коммиты самой задачи (4d855ab, ee2d221) и
# чужие коммиты VIS-09a (5f31ce7), поэтому пути считаются объединением коммитов темы «VIS-09b:».
TASK_START = '54b4ff4'
ROUND2_CLOSING = 'ee2d221'
TASK_TOPIC_RX = re.compile(r'^VIS-09b:')
# VIS-73: база ре-бейзлайна VIS-3 — HEAD круга 1 до правки ожидаемого списка ключей (4d855ab).
VIS3_REBASE_BASE = '4d855ab'

SLIDE_BEGIN = '/* @slide:begin */'
SLIDE_END = '/* @slide:end */'
TOKENS_BEGIN = '/* @tokens:slide:begin */'
TOKENS_END = '/* @tokens:slide:end */'

# Фактическое число слайдов модели чтения на HEAD задачи (в спеке 09a — 510; VIS-71 требует, чтобы оно не менялось).
READING_SLIDES = __import__('_facts').corpus()['reading_slides']
# VIS-09c: размеченные лекции (specs/VIS-09c.md Т.4/Т.6); занятия 02/16 — слаги l02/l16 в manifest/data.
PILOTS = {'02', '16'}
LAYOUTS = ('title', 'hero', 'columns', 'text')
FIG_MIMES = ('image/png', 'image/svg', 'image/svg+xml', 'application/vnd.plotly.v1+json')

# Токены slide.* → CSS-переменные --slide-* (имена — specs/VIS-09b.md Т.3).
SLIDE_VAR_MAP = {
    'canvas-w': (('canvas', 'w'), 'px'),
    'canvas-h': (('canvas', 'h'), 'px'),
    'canvas-pad': (('canvas', 'pad'), 'px'),
    'canvas-min-width': (('canvas', 'min_width'), 'px'),
    'font-title': (('font', 'title'), 'px'),
    'font-body': (('font', 'body'), 'px'),
    'font-caption': (('font', 'caption'), 'px'),
    'font-min': (('font', 'min'), 'px'),
    'hero-max-text-chars': (('hero', 'max_text_chars'), ''),
    'hero-min-aspect': (('hero', 'min_aspect'), ''),
    'layout-columns-max': (('layout', 'columns_max'), ''),
    # VIS-19/22: футер (44/12), фигура с текстом 55% тела, порог заполненности 0.50; lead и measure_chars удалены (VIS-22)
    'footer-height': (('footer', 'height'), 'px'),
    'footer-gap': (('footer', 'gap'), 'px'),
    'figure-text-height': (('figure', 'text_height'), ''),
    'fill-min-ratio': (('fill', 'min_ratio'), ''),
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
    for key in ('title', 'body', 'caption', 'min'):
        if not isinstance(font.get(key), (int, float)) or isinstance(font.get(key), bool):
            problems.append(f'slide.font.{key} нет/не число')
    if 'lead' in font:
        problems.append('slide.font.lead не удалён (VIS-22: отдельного токена lead нет)')
    for section, keys in (('hero', ('max_text_chars', 'min_aspect')),
                          ('layout', ('columns_max',))):
        for key in keys:
            value = (slide.get(section) or {}).get(key)
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                problems.append(f'slide.{section}.{key} нет/не число')
    if 'measure_chars' in (slide.get('layout') or {}):
        problems.append('slide.layout.measure_chars не удалён (VIS-22: полная ширина строк)')
    if problems:
        return problems
    if abs(canvas['w'] / canvas['h'] - 16 / 9) > 1e-9:
        problems.append(f'холст не 16:9: {canvas["w"]}/{canvas["h"]}')
    if canvas['w'] != 1920 or canvas['h'] != 1080:
        problems.append(f'канонический холст 1920×1080 изменён: {canvas["w"]}×{canvas["h"]}')
    if (font['title'], font['body']) != (48, 32):
        problems.append(f'шкала кеглей не 48/32: {font["title"]}/{font["body"]}')
    if (font['caption'], font['min']) != (20, 20):
        problems.append(f'N/caption не 20/20: {font["min"]}/{font["caption"]} (VIS-19/22)')
    if font['min'] > min(font[k] for k in ('title', 'body', 'caption', 'min')):
        problems.append('slide.font.min больше другого кегля шкалы')
    if font['min'] != font['caption']:
        problems.append(f'N = slide.font.min ({font["min"]}) != caption ({font["caption"]})')
    if canvas['pad'] != 48:
        problems.append(f'поле холста не 48: {canvas["pad"]} (VIS-19)')
    if font['min'] <= 0 or canvas['pad'] < 0:
        problems.append('кегль/поле не положительны')
    got = _css_slide_vars(css)
    for name, (path, unit) in SLIDE_VAR_MAP.items():
        value = tokens['slide']
        try:
            for part in path:
                value = value[part]
        except (KeyError, TypeError):
            problems.append(f'--slide-{name}: нет токена slide.{".".join(path)}')
            continue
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
    if re.search(r'(?<!\d)(?:1920|1080)(?!\d)', block):
        problems.append('литерал размера холста в слайдовом блоке CSS (размеры — только из --slide-*)')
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
    if re.search(r'\bscale[XY]\s*\(', js):
        problems.append('масштаб по одной оси (scaleX/scaleY)')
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
    for name in ('font-title', 'font-body', 'font-caption', 'font-min'):
        px = _px(values.get(name))
        if px is None:
            problems.append(f'--slide-{name} не в px')
        elif px < n:
            problems.append(f'--slide-{name}: кегль {px} < N={n}')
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
    """VIS-29: переполнение не обрезается (нет overflow: hidden/clip) и есть видимый индикатор.
    VIS-19: overflow: hidden допускается только у .deck-block (ellipsis футера)."""
    problems = []
    block = _strip_comments(_region(css, SLIDE_BEGIN, SLIDE_END))
    without_block = re.sub(r'[^{}]*\.deck-block[^{}]*\{[^{}]*\}', '', block)
    if re.search(r'overflow(?:-[xy])?\s*:\s*(?:hidden|clip)\b', without_block):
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
    if not re.search(r'<button[^>]*type="button"[^>]*\bid="btn-slides"[^>]*>', html):
        problems.append('в read.html нет кнопки #btn-slides с type="button"')
    if 'Слайды ↔ Чтение' not in html:
        problems.append('на кнопке нет текста «Слайды ↔ Чтение»')
    if not re.search(r'<script[^>]*type="module"[^>]*src="js/deck\.js"', html):
        problems.append('read.html не подключает js/deck.js модулем')
    scripts = re.findall(r'<script[^>]*\bsrc="([^"]+)"', html)
    if not scripts or scripts[-1] != 'js/read.js':
        problems.append(f'js/read.js не последний script (ENV-104): {scripts[-1:]!r}')
    if 'js/deck.js' not in scripts or 'js/read.js' not in scripts \
            or scripts.index('js/deck.js') > scripts.index('js/read.js'):
        problems.append('js/deck.js не подключён до js/read.js')
    if re.search(r'<script(?![^>]*\bsrc=)[^>]*>', html):
        problems.append('inline <script> в read.html (CSP)')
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


def _history_problems(js):
    """VIS-36/Т.5 п.7: URL слайдового вида `?view=slides&slide=<n>#<slug>`, история pushState/replaceState/popstate."""
    problems = []
    if not re.search(r"\?view=slides&slide=", js):
        problems.append('нет URL ?view=slides&slide=<n>#<slug>')
    for token in ('pushState', 'replaceState', 'popstate'):
        if token not in js:
            problems.append(f'нет history.{token}/popstate')
    if 'location.hash' not in js:
        problems.append('хеш слага не используется в URL')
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
    for token in ('data-cell', "'cell-'", 'slide.cells', 'cell.interactive'):
        if token not in js:
            problems.append(f'в deck.js нет перехода по {token}')
    if "getAttribute('data-slide')" not in js and 'dataset.slide' not in js:
        problems.append('в deck.js нет чтения data-slide (scroll-spy чтение → слайд)')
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
                     (r'\bIndexedDB\b', 'IndexedDB'), (r'\bsetInterval\b', 'setInterval'),
                     (r'\bsetTimeout\b', 'setTimeout'), (r'\bSharedWorker\b', 'SharedWorker'),
                     (r'\bEventSource\b', 'EventSource'), (r'\bsendBeacon\b', 'sendBeacon')):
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


def _topical_commits(end, cwd=ROOT):
    """[(sha, subject)] — коммиты темы «VIS-09b:», достижимые из end (не из HEAD)."""
    out = _git('log', '--format=%H%x1f%s', end, cwd=cwd)
    if out is None:
        return None
    items = []
    for line in out.decode('utf-8', 'replace').splitlines():
        if '\x1f' not in line:
            continue
        sha, subject = line.split('\x1f', 1)
        if TASK_TOPIC_RX.match(subject):
            items.append((sha, subject))
    return items


def _closing_commit(cwd=ROOT):
    """Закрывающий коммит VIS-09b. В рабочем репозитории заморожен на круге 2 (ROUND2_CLOSING = ee2d221,
    ре-бейзлайн VIS-3), чтобы дифф включал круг 2/ee2d221 и не зависел от HEAD. Для синтетических историй —
    последний коммит темы «VIS-09b:»; None — коммитов задачи нет."""
    if cwd == ROOT:
        return ROUND2_CLOSING
    commits = _topical_commits('HEAD', cwd=cwd)
    if not commits:
        return None
    return commits[0][0]


def _start_commit(cwd=ROOT):
    """База границ диффа VIS-70: родитель первого коммита, добавившего tests/test_VIS09b.py (3bb9ad1), — 54b4ff4.
    Так чужие коммиты до реализации (спека 5d3b817 с бэклогом/PROGRESS, VIS-09a) в дифф задачи не попадают."""
    first = _first_added('tests/test_VIS09b.py', cwd=cwd)
    if first is None:
        return None
    out = _git('rev-parse', f'{first}^', cwd=cwd)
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
    r'^tests/test_VIS01\.py$',              # круг 2: ре-бейзлайн VIS-3 (одна строка + докстринг, VIS-73)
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
    r'^tests/(?!test_VIS09b\.py$|test_ENV01\.py$|test_VIS01\.py$|README\.md$)',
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


def _commit_paths(sha, cwd=ROOT):
    out = _git('diff', '--name-only', f'{sha}^', sha, cwd=cwd)
    if out is None:
        return None
    return [ln for ln in out.decode('utf-8').splitlines() if ln]


def _task_commits(cwd=ROOT):
    """Коммиты задачи в диапазоне START..<закрывающий>: тема «VIS-09b:», чужие коммиты (VIS-09a) и коммиты вне
    диапазона отбрасываются; None — нет git-объектов."""
    start, closing = _start_commit(cwd=cwd), _closing_commit(cwd=cwd)
    if start is None or closing is None:
        return None
    commits = _topical_commits(closing, cwd=cwd)
    out = _git('rev-list', f'{start}..{closing}', cwd=cwd)
    if commits is None or out is None:
        return None
    in_range = set(out.decode('ascii', 'replace').split())
    return [(sha, subject) for sha, subject in commits if sha in in_range]


def _task_paths(cwd=ROOT):
    commits = _task_commits(cwd=cwd)
    if commits is None:
        return None
    paths = []
    for sha, _subject in commits:
        changed = _commit_paths(sha, cwd=cwd)
        if changed is None:
            return None
        paths += changed
    return sorted(set(paths))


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
    low = css.replace('--slide-font-body: 32px;', '--slide-font-body: 10px;', 1)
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

def _layout_data_problems(datas, slide_tokens=None):
    columns_max = (slide_tokens or _slide_tokens())['layout']['columns_max']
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
            layout, figures = slide.get('layout'), slide.get('figures')
            error = slide.get('layout_error')
            if layout == 'title' and figures != 0:
                problems.append(f'{slug}:{k}: title с figures={figures}')
            if layout == 'hero' and figures != 1:
                problems.append(f'{slug}:{k}: hero с figures={figures}')
            if isinstance(figures, int):
                if figures >= 2 and layout != 'columns':
                    problems.append(f'{slug}:{k}: {figures} фигур при layout={layout!r}')
                if layout == 'columns' and figures < 2:
                    problems.append(f'{slug}:{k}: columns с figures={figures}')
                if figures > columns_max:
                    if error != 'columns_max':
                        problems.append(f'{slug}:{k}: figures={figures} > columns_max без layout_error')
                elif error is not None:
                    problems.append(f'{slug}:{k}: layout_error={error!r} без превышения columns_max')
            if error not in (None, 'columns_max'):
                problems.append(f'{slug}:{k}: неизвестный layout_error={error!r}')
        if deck.get('split') == 'auto':
            if len(deck['slides']) != len(data.get('slides') or []):
                problems.append(f'{slug}: auto-колода не 1:1 со slides чтения')
            else:
                for deck_slide, read_slide in zip(deck['slides'], data['slides']):
                    if deck_slide['cells'] != read_slide['cells'] or deck_slide['title'] != read_slide['title']:
                        problems.append(f'{slug}: auto-слайд {deck_slide["n"]} расходится со слайдом чтения')
    return problems


def test_vis29_layouts_are_computed_on_build(built_site):
    """VIS-29 (ре-бейзлайн VIS-09c Т.6; VIS-26): layout ∈ {title, hero, columns, text} в данных всех 24 занятий; пилоты
    PILOTS (`l02`, `l16`), l01 (VIS-26, пакет 1), l03 (VIS-26, пакет 3), l04 (VIS-26, пакет 4), l05 (VIS-26, пакет 5)
    l06 (VIS-26, пакет 6), l07 (VIS-26, пакет 7) и l09 (VIS-26, пакет 9) — marked-колода (draft=false), остальные 15 — auto (draft=true);
    deck_slides == len(deck.slides) для всех 24, сумма deck_slides == сумме длин deck.slides (marked-колоды короче
    чтения, поэтому общая сумма уже не 513; чтение проверяет VIS-71)."""
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    assert len(datas) == 24, len(datas)
    assert _layout_data_problems(datas, _slide_tokens()) == [], _layout_data_problems(datas)[:10]
    pilot_slugs = {f'l{s}' for s in PILOTS} | {'l01', 'l03', 'l04', 'l05', 'l06', 'l07', 'l09'}   # VIS-26: l01, l03–l07, l09 — marked-колоды
    for slug, d in datas.items():
        if slug in pilot_slugs:
            assert d['deck']['split'] == 'marked' and d['deck']['draft'] is False, \
                (slug, d['deck']['split'], d['deck']['draft'])
        else:
            assert d['deck']['split'] == 'auto' and d['deck']['draft'] is True, \
                (slug, d['deck']['split'], d['deck']['draft'])
    assert sum(l.get('deck_slides', 0) for l in manifest['lessons']) == \
        sum(len(d['deck']['slides']) for d in datas.values())
    for lesson in manifest['lessons']:
        data = datas[lesson['slug']]
        assert lesson.get('deck_slides') == len(data['deck']['slides'])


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


def _cell_image_count(cell):
    """VIS-09f (У.2): число изображений клетки — figures (dict → 1, list → len), interact-кадр → 1,
    иначе число фигурных выводов execute_result/display_data (FIG_MIMES)."""
    figs = cell.get('figures')
    if figs is not None:
        if isinstance(figs, list):
            return len([it for it in figs if it])
        return 1
    if cell.get('interact') or cell.get('interact_more'):
        return 1
    count = 0
    for out in cell.get('outputs') or []:
        if out.get('output_type') in ('execute_result', 'display_data') and any(
                mime in (out.get('data') or {}) for mime in FIG_MIMES):
            count += 1
    return count


def _hero_slot_w(aspect, slide_tokens):
    """VIS-19/22: фактическая ширина hero-слота min(canvas.w − 2·pad, 0,65·body_h·aspect);
    body_h = canvas.h − 2·pad − font.title·1.15 − pad/4 − footer.height − footer.gap (860,8 по токенам VIS-22)."""
    canvas = slide_tokens['canvas']
    pad = canvas['pad']
    footer = slide_tokens.get('footer') or {}
    body_h = (canvas['h'] - 2 * pad - slide_tokens['font']['title'] * 1.15 - pad / 4
              - footer.get('height', 44) - footer.get('gap', 12))
    return min(canvas['w'] - 2 * pad, 0.65 * body_h * aspect)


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
            images = _cell_image_count(cells[figs[0]])
            if images != 1:
                problems.append(f'{slug}:{slide["n"]}: hero с {images} изображениями')
    return problems


def _svg_min_font(path):
    text = path.read_text(encoding='utf-8', errors='ignore')
    fonts = [float(x) for x in re.findall(r'font-size:\s*([\d.]+)px', text)]
    fonts += [float(x) for x in re.findall(r'font-size="([\d.]+)', text)]
    return min(fonts) if fonts else None


def _hero_svg_checks(datas, env_dir):
    """[(slug, n, path, font_px|None, aspect|None)] — SVG-фигуры hero-слайдов, найденные в собранном бандле."""
    checks = []
    for slug, data in datas.items():
        cells = data.get('cells') or []
        for slide in (data.get('deck') or {}).get('slides') or []:
            if slide.get('layout') != 'hero':
                continue
            for i in slide['cells']:
                if not (0 <= i < len(cells)) or not _cell_is_figure(cells[i]):
                    continue
                cell = cells[i]
                aspect = _cell_aspect(cell)
                figs = cell.get('figures')
                entries = figs if isinstance(figs, list) else ([figs] if figs else [])
                for entry in entries:
                    light = (entry or {}).get('light') or ''
                    if not light.lower().endswith('.svg'):
                        continue
                    path = env_dir / light
                    if path.is_file():
                        checks.append((slug, slide['n'], path, _svg_min_font(path), aspect))
    return checks


def _hero_svg_font_problems(datas, env_dir, slide_tokens):
    """VIS-30: кегль текста SVG-героя ≥ N в фактическом слоте (svg_font_px × slot_w / 900 ≥ N),
    slot_w = min(canvas.w − 2·pad, 0,65·body_h·aspect) (VIS-09f)."""
    n = slide_tokens['font']['min']
    problems = []
    for slug, n_slide, _path, font, aspect in _hero_svg_checks(datas, env_dir):
        if aspect is None:
            problems.append(f'{slug}:{n_slide}: у SVG-героя не найдена пропорция (aspect)')
            continue
        slot_w = _hero_slot_w(aspect, slide_tokens)
        if font is not None and font * slot_w / 900 < n:
            problems.append(f'{slug}:{n_slide}: кегль SVG {font} × {slot_w} / 900 < {n}')
    return problems


def test_vis30_hero_conditions_on_built_data(built_site):
    """VIS-30 (VIS-19/22): hero — 1 фигурная ячейка, 1 изображение, text_chars ≤ лимита, aspect > порога, кегль
    SVG в фактическом слоте ≥ N; факт VIS-22 (N=20): героев 5 — `l02[6]` (`c15`), `l02[7]` (`c18`), `l02[20]`
    (`c100`; aspect 2,7015 после выноса легенды, tc 277 ≤ 280), `l16[10]` (`gen048`), `l16[15]` (`b10d-funnel`);
    `l08[18]` — text (кегль × slot_w / 900 < 20)."""
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    tokens = _slide_tokens()
    heroes = [(slug, s['n']) for slug, data in datas.items()
              for s in (data.get('deck') or {}).get('slides') or [] if s.get('layout') == 'hero']
    assert heroes == [('l01', 9), ('l01', 11), ('l01', 15), ('l02', 1), ('l02', 2), ('l02', 3), ('l02', 4), ('l02', 8), ('l02', 9), ('l02', 14), ('l02', 24), ('l03', 7), ('l03', 16), ('l03', 23), ('l03', 29), ('l03', 33), ('l05', 18), ('l16', 10), ('l16', 15)], \
        f'hero в корпусе 19 (VIS-26: l01[9,11,15], l02[1..4,8,9,14,24], l03[7,16,23,29,33], l05[18], l16[10,15]), а получено: {heroes}'
    assert _hero_data_problems(datas, tokens) == [], _hero_data_problems(datas, tokens)[:10]
    assert _hero_svg_font_problems(datas, env_dir, tokens) == [], _hero_svg_font_problems(datas, env_dir, tokens)
    # l08[18]: фигура остаётся на слайде, layout text; кегль ниже N в фактическом слоте
    l08 = datas['l08']
    slide = l08['deck']['slides'][18]
    assert slide['layout'] == 'text', slide
    cells08 = {c['i']: c for c in l08['cells']}
    fig_i = next(i for i in slide['cells'] if _cell_is_figure(cells08[i]))
    fig_cell = cells08[fig_i]
    aspect = _cell_aspect(fig_cell)
    slot_w = _hero_slot_w(aspect, tokens)
    figs = fig_cell.get('figures')
    entry = figs[0] if isinstance(figs, list) else figs
    font = _svg_min_font(env_dir / entry['light'])
    n = tokens['font']['min']
    assert font is not None and font * slot_w / 900 < n, (font, slot_w, n)
    assert _cell_image_count(fig_cell) == 1
    # SVG-кегль hero-слайдов проверяется, только когда hero-список непуст (f2)
    if heroes:
        assert _hero_svg_font_problems(datas, env_dir, tokens) == []
        checks = _hero_svg_checks(datas, env_dir)
        assert checks, 'нет SVG-героя в бандле — проверка кегля SVG не выполнялась'
        assert any(font is not None for *_head, font, _aspect in checks), 'у SVG-героя не найден font-size'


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


def _svg_output_font(width, height, font_px):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}px" height="{height}px">'
           f'<text style="font-size: {font_px}px">x</text></svg>')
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
    # неизвестная пропорция (PNG без размеров в выводах/манифесте) — НЕ hero, fallback на text
    unknown = _deck_of([_md_cell('# Слайд\n\nТезис'),
                        _code_cell([{'output_type': 'display_data',
                                     'data': {'image/png': 'iVBORw0KGgo='}}])])
    assert unknown['slides'][0]['figures'] == 1
    assert unknown['slides'][0]['layout'] != 'hero', unknown['slides'][0]
    assert unknown['slides'][0]['layout'] == 'text', unknown['slides'][0]
    # VIS-19/22: порог кегля — по фактическому слоту min(1824, 0,65·860,8·aspect), N = 20
    n = tokens['font']['min']
    border2 = n * 900 / _hero_slot_w(2.0, tokens)  # aspect 2 → 16,09
    low = _deck_of([_md_cell('# Слайд\n\nТезис'),
                    _code_cell(_svg_output_font(200, 100, round(border2 - 0.1, 3)))])
    assert low['slides'][0]['layout'] == 'text', low['slides'][0]
    high = _deck_of([_md_cell('# Слайд\n\nТезис'),
                     _code_cell(_svg_output_font(200, 100, round(border2 + 0.1, 3)))])
    assert high['slides'][0]['layout'] == 'hero', high['slides'][0]
    # aspect 1.778: font 13 → text (нужно ≥ 18,09); aspect 3.9: font 12.6 → hero (слот 1824)
    narrow = _deck_of([_md_cell('# Слайд\n\nТезис'),
                       _code_cell(_svg_output_font(320, 180, 13))])
    assert abs(320 / 180 - 1.778) < 0.001
    assert narrow['slides'][0]['layout'] == 'text', narrow['slides'][0]
    wide = _deck_of([_md_cell('# Слайд\n\nТезис'),
                     _code_cell(_svg_output_font(390, 100, 12.6))])  # aspect 3.9
    assert abs(390 / 100 - 3.9) < 1e-9
    assert wide['slides'][0]['layout'] == 'hero', wide['slides'][0]
    # cap 1824: aspect 3.9, font 9.8 → text (порог 9,87; без min слот 2158,7 дал бы 23,5 ≥ 20 → hero)
    capped = _deck_of([_md_cell('# Слайд\n\nТезис'),
                       _code_cell(_svg_output_font(390, 100, 9.8))])
    assert capped['slides'][0]['layout'] == 'text', capped['slides'][0]
    # 2 изображения в одной клетке → text (фигурная ячейка одна)
    multi = _deck_of([_md_cell('# Слайд\n\nТезис'),
                      _code_cell(_svg_output(200, 100) + _svg_output(200, 100))])
    assert multi['slides'][0]['figures'] == 1
    assert multi['slides'][0]['layout'] == 'text', multi['slides'][0]
    # кегль неизвестен (SVG без текста) — hero не отвергается
    no_font = _deck_of([_md_cell('# Слайд\n\nТезис'),
                        _code_cell(_svg_output(390, 100))])
    assert no_font['slides'][0]['layout'] == 'hero', no_font['slides'][0]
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
    """VIS-30, детектор: hero с двумя фигурами / двумя изображениями одной клетки / квадратом / текстом
    сверх лимита ловится; порог кегля — по фактическому слоту."""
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
    # VIS-09f: два изображения в одной фигурной клетке — hero недопустим
    two_images = {'x': {'cells': [{'i': 0, 'type': 'code',
                                   'outputs': _svg_output(200, 100) + _svg_output(200, 100)}],
                        'deck': {'slides': [{'n': 0, 'layout': 'hero', 'cells': [0], 'figures': 1,
                                             'text_chars': 0}]}}}
    assert any('изображени' in p for p in _hero_data_problems(two_images, tokens)), \
        _hero_data_problems(two_images, tokens)
    square = {'x': {'cells': [{'i': 0, 'type': 'code', 'outputs': _svg_output(100, 100)}],
                    'deck': {'slides': [{'n': 0, 'layout': 'hero', 'cells': [0], 'figures': 1,
                                         'text_chars': 0}]}}}
    assert _hero_data_problems(square, tokens)
    limit = tokens['hero']['max_text_chars']
    long_text = {'x': {'cells': [{'i': 0, 'type': 'code', 'outputs': _svg_output(200, 100)}],
                       'deck': {'slides': [{'n': 0, 'layout': 'hero', 'cells': [0], 'figures': 1,
                                            'text_chars': limit + 1}]}}}
    assert _hero_data_problems(long_text, tokens)
    # кегль SVG-героя: порог слота = N × 900 / slot_w(aspect 2), а не по полной ширине 1824
    slot_w = _hero_slot_w(2.0, tokens)
    old_slot = tokens['canvas']['w'] - 2 * tokens['canvas']['pad']
    n = tokens['font']['min']
    border = n * 900 / slot_w
    assert slot_w < old_slot
    assert border * slot_w / 900 >= n
    assert (border - 0.01) * slot_w / 900 < n
    assert (border - 0.01) * old_slot / 900 >= n  # по полному слоту 1824 кегль бы прошёл


def test_vis30_detector_hero_svg_font_below_n_is_caught(tmp_path):
    """VIS-30, детектор: SVG-герой с кеглем в фактическом слоте < N — красный; чуть выше порога — чисто.
    VIS-19/22: N=20, body_h=860,8, слот ≤ 1824: aspect 4 — 9,87; aspect 1.778 — 18,09."""
    tokens = _slide_tokens()
    env_dir = tmp_path / 'env'
    svg_dir = env_dir / 'figures' / 'x'
    svg_dir.mkdir(parents=True)
    n = tokens['font']['min']

    def data_for(name, aspect):
        return {'x': {'cells': [{'i': 0, 'type': 'code', 'outputs': [],
                                 'figures': [{'light': f'figures/x/{name}'}],
                                 'figure_aspects': [aspect]}],
                      'deck': {'slides': [{'n': 0, 'layout': 'hero', 'cells': [0], 'figures': 1,
                                           'text_chars': 0}]}}}

    for aspect, tag in ((4.0, 'slot1824'), (1.778, 'slot984')):
        slot_w = _hero_slot_w(aspect, tokens)
        border = n * 900 / slot_w
        low_px, ok_px = border - 0.5, border + 0.5
        (svg_dir / f'low-{tag}.svg').write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg"><text font-size="{low_px:.4f}px">x</text></svg>',
            encoding='utf-8')
        (svg_dir / f'ok-{tag}.svg').write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg"><text font-size="{ok_px:.4f}px">x</text></svg>',
            encoding='utf-8')
        assert _hero_svg_font_problems(data_for(f'low-{tag}.svg', aspect), env_dir, tokens)
        assert _hero_svg_font_problems(data_for(f'ok-{tag}.svg', aspect), env_dir, tokens) == []
    # фактические пороги VIS-19/22: 1824 → 9,87; 1.778 → 18,09 (не 9,87)
    assert abs(n * 900 / _hero_slot_w(4.0, tokens) - 9.8684210526) < 1e-6
    assert abs(n * 900 / _hero_slot_w(1.778, tokens) - 18.0936) < 0.01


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
    deck_tag = '<script type="module" src="js/deck.js"></script>\n'
    read_tag = '<script type="module" src="js/read.js"></script>'
    assert deck_tag in html and read_tag in html
    swapped = html.replace(deck_tag + read_tag, read_tag + '\n' + deck_tag)
    assert swapped != html
    assert any('последний script' in p or 'до js/read.js' in p for p in _switch_problems(swapped, js))
    assert _switch_problems(html + '<script>1</script>', js)
    assert _read_static_problems(rjs) == []
    assert _read_static_problems("import { x } from './deck.js';\n" + rjs)
    assert _read_static_problems("import { kernel } from './kernel.js';\n" + rjs)
    assert _read_static_problems(rjs.replace("'manifest.json'", "'server.json'", 1))


# ---------------------------------------------------------------- VIS-36

def test_vis36_transitions_structural():
    """VIS-36: переходы по data-cell/data-slide/#cell-N; цель — интерактив или первая ячейка; URL/история
    `?view=slides&slide=<n>#<slug>` с pushState/replaceState/popstate; на слайдах нет ▶/ядра."""
    js = DECK_JS.read_text(encoding='utf-8')
    assert _transition_problems(js) == [], _transition_problems(js)
    assert _history_problems(js) == [], _history_problems(js)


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
    assert _transition_problems(js.replace("node.getAttribute('data-slide')", "node.getAttribute('data-x')"))
    assert _transition_problems(js + '\nconst runControls = true;\n')
    assert _history_problems(js) == []
    assert _history_problems(js.replace('popstate', 'nostate'))
    assert _history_problems(js.replace('?view=slides&slide=', '?view=deck&slide='))
    assert _history_problems(js.replace('pushState', 'replaceAll'))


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
        # tests/test_VIS01.py в круг 2 разрешён (одна строка ре-бейзлайна VIS-3; границы правки — VIS-73),
        # поэтому в protected его нет; прочие стражи VIS-09a и чтения не тронуты.
        protected = ('env/presenter.html', 'env/audience.html', 'env/js/presenter.js', 'env/js/audience.js',
                     'env/js/read.js', 'env/js/render.js', 'env/js/index.js', 'env/index.html',
                     'env/serve.py', 'tests/test_ENV07.py', 'tests/test_ENV20.py', 'tests/test_ENV26.py',
                     'tests/test_ENV45.py', 'tests/test_ENV27.py', 'tests/test_ENV10.py', 'tests/test_ENV23.py',
                     'tests/test_ENV51.py', 'tests/test_VIS09a.py')
        assert [p for p in task if p in protected] == []


def test_vis37_detectors_print_broadcast_new_storage_are_caught():
    """VIS-37, детекторы: @media print/@page/BroadcastChannel/localStorage/таймеры ловятся."""
    assert _extra_product_problems('@media print { .x { display: none; } }', 'css')
    assert _extra_product_problems('@page { margin: 0; }', 'css')
    assert _extra_product_problems("new BroadcastChannel('x');", 'js')
    assert _extra_product_problems("localStorage.setItem('x', '1');", 'js')
    assert _extra_product_problems("setInterval(f, 1000);", 'js')
    assert _extra_product_problems("setTimeout(f, 10);", 'js')


# ---------------------------------------------------------------- VIS-70

def test_vis70_task_diff_within_allowed_paths():
    """VIS-70: дифф START..<закрывающий> ⊆ «Разрешённые пути»; путей из «Не входит» нет. Конец заморожен на
    круге 2 (ee2d221), поэтому круг 2 (tests/test_VIS01.py) виден; чужие коммиты VIS-09a (5f31ce7) не входят."""
    start, closing = _start_commit(), _closing_commit()
    if start is None or closing is None:
        pytest.skip('нет коммитов VIS-09b и git-объектов для диффа')
    assert closing == ROUND2_CLOSING, f'закрывающий коммит не заморожен: {closing}'
    assert start.startswith(TASK_START), f'START не заморожен: {start}'
    commits = _task_commits()
    assert commits is not None
    shas = {sha[:7] for sha, _ in commits}
    assert {'3bb9ad1', '4d855ab', 'ee2d221'} <= shas, f'VIS-70 не видит коммиты задачи/круг 2: {sorted(shas)}'
    assert all(TASK_TOPIC_RX.match(subject) for _, subject in commits)
    task = _task_paths()
    if task is None:
        pytest.skip('нет git-объектов для диффа VIS-09b')
    assert task, 'дифф VIS-09b пуст — граничный тест не проверил бы ничего'
    assert 'tests/test_VIS01.py' in task, 'круг 2 (ре-бейзлайн VIS-3) не попал в дифф VIS-70'
    assert 'tests/test_VIS09a.py' not in task and 'reports/tester-VIS-09a.md' not in task, \
        'чужой коммит VIS-09a попал в дифф VIS-09b'
    outside, forbidden = outside_allowed(task), in_forbidden(task)
    assert outside == [], f'вне разрешённых путей: {outside}'
    assert forbidden == [], f'пути из «Не входит»: {forbidden}'


def _synth_repo(base_dir, history):
    """Синтетическая история: [(сообщение, [пути])] → (repo, [sha]); без git — skip."""
    repo = base_dir
    repo.mkdir(parents=True, exist_ok=True)
    if _git('init', '-q', cwd=repo) is None:
        pytest.skip('в окружении нет git: синтетическая история невозможна')
    shas = []
    for msg, rels in history:
        for rel in rels:
            p = repo / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(msg + '\n', encoding='utf-8')
        assert _git('add', '-A', cwd=repo) is not None
        assert _git('-c', 'user.name=vis09b', '-c', 'user.email=vis09b@example.com', 'commit', '-q', '-m', msg,
                    cwd=repo) is not None, msg
        sha = _git('rev-parse', 'HEAD', cwd=repo)
        assert sha is not None
        shas.append(sha.decode('ascii').strip())
    return repo, shas


def test_vis70_detector_lists_and_synthetic_history(tmp_path):
    """VIS-70, детекторы: списки путей; синтетическая история — круг 2 (tests/test_VIS01.py) внутри задачи виден,
    чужие коммиты VIS-09a внутри диапазона не входят, путь после закрывающего не входит, запрет в задаче ловится."""
    allowed = ['specs/VIS-09b.md', 'design/tokens.json', 'design/build_tokens.py', 'env/css/app.css',
               'env/js/deck.js', 'env/read.html', 'env/build.py', 'env/README.md', 'tests/test_VIS09b.py',
               'tests/test_ENV01.py', 'tests/README.md', 'tests/test_VIS01.py', 'reports/coder-VIS-09b.md',
               'reports/tester-VIS-09b.md', 'reports/reviewer-VIS-09b.md',
               'reports/cycles/VIS-09b-round-1.json']
    assert outside_allowed(allowed) == [] and in_forbidden(allowed) == []
    banned = ['1. Дизайн и анализ экспериментов/02. X/lecture.ipynb', 'figures/l02/manifest.json',
              'figures/build.py', 'env/js/read.js', 'env/js/render.js', 'env/js/index.js', 'env/js/presenter.js',
              'env/js/audience.js', 'env/index.html', 'env/presenter.html', 'env/audience.html', 'env/serve.py',
              'site/build_site.py', 'course_viz/charts.py', 'docs/decisions/0047-visual-language.md',
              'docs/PROGRESS.md', 'IMPROVEMENT-BACKLOG.md', 'tests/test_VIS09a.py']
    for path in banned:
        assert outside_allowed([path]) == [path] or in_forbidden([path]) == [path], path
        assert in_forbidden([path]), path
    repo, shas = _synth_repo(tmp_path / 'repo', [
        ('base', ['README.md']),
        ('VIS-09b: спека', ['specs/VIS-09b.md']),
        ('VIS-09a: чужая задача', ['tests/test_VIS09a.py', 'reports/tester-VIS-09a.md']),
        ('VIS-09b: реализация', ['env/js/deck.js', 'tests/test_VIS09b.py', 'tests/test_ENV01.py']),
        ('VIS-09a: чужая правка', ['reports/tester-VIS-09a.md']),
        ('VIS-09b: круг 2', ['tests/test_VIS01.py', 'reports/coder-VIS-09b.md']),
        ('later', ['figures/l02/manifest.json']),
    ])
    start, closing = shas[2], shas[5]       # реализация^ (чужая VIS-09a) и последний коммит темы VIS-09b
    assert _start_commit(cwd=repo) == start
    assert _closing_commit(cwd=repo) == closing
    commits = _task_commits(cwd=repo)
    assert {sha for sha, _ in commits} == {shas[3], shas[5]}, commits
    paths = _task_paths(cwd=repo)
    assert set(paths) == {'env/js/deck.js', 'tests/test_VIS09b.py', 'tests/test_ENV01.py',
                          'tests/test_VIS01.py', 'reports/coder-VIS-09b.md'}, paths
    assert 'tests/test_VIS09a.py' not in paths and 'reports/tester-VIS-09a.md' not in paths
    assert 'figures/l02/manifest.json' not in paths          # после закрывающего — не входит
    assert outside_allowed(paths) == [] and in_forbidden(paths) == []
    later = _paths(start, 'HEAD', cwd=repo)
    assert 'figures/l02/manifest.json' in later and in_forbidden(later)
    assert 'reports/tester-VIS-09a.md' in later and in_forbidden(later)
    mutant, mshas = _synth_repo(tmp_path / 'mutant', [
        ('base', ['README.md']),
        ('VIS-09b: реализация', ['env/js/deck.js', 'env/js/read.js', 'tests/test_VIS09b.py']),
        ('VIS-09b: круг 2', ['figures/l02/manifest.json', 'env/css/app.css']),
        ('later', ['tests/test_VIS09a.py']),
    ])
    mpaths = _task_paths(cwd=mutant)
    assert 'env/js/read.js' in mpaths and 'figures/l02/manifest.json' in mpaths
    assert 'tests/test_VIS09a.py' not in mpaths
    assert 'env/js/read.js' in in_forbidden(mpaths) and 'figures/l02/manifest.json' in in_forbidden(mpaths)
    assert 'tests/test_VIS09b.py' in mpaths and 'tests/test_VIS09b.py' not in in_forbidden(mpaths)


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
    manifests = sorted(ROOT.glob('figures/*/manifest.json'))
    assert len(manifests) == 24, f'фигурных манифестов {len(manifests)}, а не 24'
    tool_shas = {json.loads(p.read_text(encoding='utf-8')).get('tool_sha256') for p in manifests}
    assert len(tool_shas) == 1 and None not in tool_shas, f'tool_sha256 манифестов не единый: {tool_shas}'
    task = _task_paths()
    if task is not None:
        assert [p for p in task if re.match(r'^figures/', p)] == [], 'фигурные манифесты/файлы не трогаются'
        assert not [p for p in task if re.search(r'figures/.*/manifest\.json$', p)]
        assert 'site/build_site.py' not in task, 'site/build_site.py не меняется (VIS-71/Т.6)'
        assert 'env/js/read.js' not in task and 'env/js/render.js' not in task, 'чтение не меняется'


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
                elif cells[i].get('role') in ('notes', 'skip') and not (cells[i].get('role') == 'skip' and cells[i].get('slides_only') is True):
                    # VIS-30: slides-only ячейка (role=skip + slides_only=True) видна колоде — норма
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
    build = _load_env_build()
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
        md_sources = [''.join(c.get('source', [])) for c in nb['cells'] if c.get('cell_type') == 'markdown']
        for slide in (data.get('deck') or {}).get('slides') or []:
            # VIS-09d Т.4: заголовок — правило сборки `_deck_slide_title` и подстрока markdown-stripped
            # source какой-то markdown-ячейки ноутбука (кроме fallback «Слайд N+1»).
            expected_title = build._deck_slide_title(
                {'cells': slide.get('cells') or [], 'n': slide['n']}, nb['cells'])
            if slide.get('title') != expected_title:
                problems.append(f'{slug}:{slide["n"]}: title {slide.get("title")!r} != {expected_title!r}')
            title = slide.get('title') or ''
            if title and title != f'Слайд {slide["n"] + 1}' and not any(
                    title in source for source in md_sources):
                problems.append(f'{slug}:{slide["n"]}: title {title!r} не подстрока source ячейки')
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


# ---------------------------------------------------------------- VIS-73 / круг 2 (ре-бейзлайн VIS-3)

TOKENS_KEYS = ('version', 'themes', 'color-scheme', 'system', 'figure', 'palette', 'roles', 'slide')
VIS3_FN = 'test_inv_3_vis3_tokens_equal_fixture'
VIS01_KEEP_FNS = ('test_inv_1_vis1_generated_parts_equal_generator_output',
                  'test_inv_2_vis2_files_with_literals_are_empty_after_restyle_to_palette',
                  'test_inv_3_vis3_app_css_palette_unchanged',
                  'test_inv_3_vis3_transfer_is_byte_exact_vs_base',
                  'test_inv_4_vis22_adr_is_accepted_with_decisions',
                  'test_inv_5_vis23a_manifests_fresh_hashes',
                  'test_inv_6_vis24_diff_within_allowed_paths')


def _schema_keys(gen_src):
    """SCHEMA_KEYS из исходника design/build_tokens.py (порядок ключей — часть инварианта VIS-73)."""
    m = re.search(r'SCHEMA_KEYS\s*=\s*\(([^)]*)\)', gen_src, re.S)
    if not m:
        return None
    try:
        return tuple(ast.literal_eval('(' + m.group(1).replace('\n', ' ') + ')'))
    except (ValueError, SyntaxError):
        return None


def _vis73_static_problems(tokens, gen_src, vis01_src):
    """VIS-73: tokens.json — 8 верхних ключей = SCHEMA_KEYS (порядок, slide на месте); VIS-3 в test_VIS01.py
    ожидает те же 8 и не ослаблен (палитра/шрифты/version/`:root,` и стражи VIS-1/VIS-2/VIS-22/VIS-23/VIS-24).
    VIS-18: VIS-22 читает ревизию через _facts.adr_revision(47); шапка ADR 0047 и строка VIS-22
    сверяются с текущим номером ревизии."""
    problems = []
    schema = _schema_keys(gen_src)
    if schema is None:
        problems.append('SCHEMA_KEYS в design/build_tokens.py не читается')
    elif schema != TOKENS_KEYS:
        problems.append(f'SCHEMA_KEYS={schema}, ожидается {TOKENS_KEYS}')
    if tuple(tokens) != TOKENS_KEYS:
        problems.append(f'верхние ключи tokens.json={tuple(tokens)}, ожидается {TOKENS_KEYS}')
    if schema is not None and list(tokens) != list(schema):
        problems.append('ключи tokens.json != SCHEMA_KEYS')
    if not isinstance(tokens.get('slide'), dict):
        problems.append('в tokens.json нет секции slide')
    m = re.search(r'assert\s+list\(tokens\)\s*==\s*(\[[^\]]*\])', vis01_src)
    if not m:
        problems.append('VIS-3 не сверяет список верхних ключей tokens.json')
    else:
        try:
            expected = ast.literal_eval(m.group(1))
        except (ValueError, SyntaxError):
            expected = None
        if expected != list(TOKENS_KEYS):
            problems.append(f'VIS-3 ожидает ключи {expected}, а не {list(TOKENS_KEYS)}')
        if expected != list(tokens):
            problems.append('ожидаемые ключи VIS-3 != фактическим ключам tokens.json')
    required = [
        ("assert [list(kv) for kv in tokens['themes']['light'].items()] == fx['light']",
         'VIS-3 не сверяет палитру светлой темы с фикстурой'),
        ("assert [list(kv) for kv in tokens['themes']['dark'].items()] == fx['dark']",
         'VIS-3 не сверяет палитру тёмной темы с фикстурой'),
        ("assert [list(kv) for kv in tokens['themes']['dark'].items()] == fx['system']",
         'VIS-3 не сверяет дубль system'),
        ("for theme in ('light', 'dark'):", 'VIS-3 не сверяет шрифтовые пары'),
        ("assert tokens['system'] == 'dark' and tokens['version'] == 1",
         'VIS-3 не сверяет system/version'),
        ("cur_css.index(':root,')", 'VIS-3 не сверяет app.css от `:root,`'),
        ("old_css.index(':root,')", 'VIS-3 не сверяет app.css от `:root,` (база)'),
        ('adr_revision(47)', 'VIS-22 не читает ревизию через _facts.adr_revision(47)'),
    ]
    for needle, msg in required:
        if needle not in vis01_src:
            problems.append(msg)
    import _facts
    rev47 = _facts.adr_revision(47)
    adr_text = (ROOT / 'docs' / 'decisions' / '0047-visual-language.md').read_text(encoding='utf-8')
    head_adr = '\n'.join(adr_text.splitlines()[:5])
    if f'ревизия {rev47}' not in head_adr:
        problems.append('ADR 0047: шапка не совпадает с _facts.adr_revision(47)')
    inv = adr_text.split('## Инварианты', 1)[1] if '## Инварианты' in adr_text else ''
    if not re.search(rf'VIS-22:[^\n]*принято \(ревизия {rev47}\), D1–D8', inv):
        problems.append(f'ADR 0047: строка VIS-22 не «принято (ревизия {rev47}), D1–D8»')
    for fn_name in VIS01_KEEP_FNS:
        if f'def {fn_name}(' not in vis01_src:
            problems.append(f'в tests/test_VIS01.py нет {fn_name}')
    return problems


def _function_span(src, name):
    tree = ast.parse(src)
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
            return node.lineno, node.end_lineno
    return None


def _allowed_vis3_line(line):
    s = line.strip()
    if s.startswith('assert list(tokens) =='):
        return True
    if 'VIS-02' in s and 'новые значения' in s:
        return True
    if 'VIS-09b круг 2' in s:
        return True
    return False


def _vis11_rebase_line(old_line, new_line):
    """VIS-11 (VIS-22): разрешённая правка tests/test_VIS01.py вне VIS3_FN — только замена номера ревизии и D8
    («ревизия 8» → «ревизия 9» → «ревизия 10» (VIS-09f) → «ревизия 11» (VIS-16), D1–D7 → D1–D8,
    range(1, 8) → range(1, 9)); иная правка вне VIS3_FN — нарушение."""
    expected = old_line
    for a, b in (('ревизия 8', 'ревизия 9'), ('ревизия 9', 'ревизия 10'), ('ревизия 10', 'ревизия 11'),
                 ('ревизия 11', 'ревизия 12'), ('ревизия 12', 'ревизия 13'), ('ревизия 13', 'ревизия 14'),
                 ('ревизия 14', 'ревизия 15'),
                 ('D1–D7', 'D1–D8'), ('range(1, 8)', 'range(1, 9)')):
        expected = expected.replace(a, b)
    if expected == new_line:
        return True
    # VIS-18/22: пин ревизии ADR 0047 в VIS-22 читается из _facts.adr_revision(47); историческая цепочка выше
    # (включая финальные пары «ревизия 12»→…→«ревизия 15») сохранена, но литерал в проверке не пинится
    for n in (14, 15):
        expected = expected.replace(f"'ревизия {n}' in head.lower()",
                                    "f'ревизия {__import__(\"_facts\").adr_revision(47)}' in head.lower()")
        expected = expected.replace(f'2026-12-18, ревизия {n})', '2026-12-18, ревизия ADR: _facts.adr_revision(47))')
    return expected == new_line


def _vis01_rebase_problems(old_src, new_src):
    """VIS-73: правка tests/test_VIS01.py круга 2 — только внутри test_inv_3_vis3_tokens_equal_fixture и только
    докстринг + строка `assert list(tokens) == [...]` (ни одна проверка палитры/шрифтов/VIS-22 не снята и не
    изменена, VIS-1/VIS-2/VIS-23/VIS-24 на месте). VIS-11: вне VIS3_FN допускается ровно ре-бейзлайн VIS-22
    («ревизия 8» → «ревизия 9», D1–D7 → D1–D8, range(1, 8) → range(1, 9); проверки VIS-22 не ослаблены)."""
    span_old = _function_span(old_src, VIS3_FN)
    span_new = _function_span(new_src, VIS3_FN)
    if span_old is None or span_new is None:
        return [f'в tests/test_VIS01.py нет {VIS3_FN}']
    problems = []
    old, new = old_src.splitlines(), new_src.splitlines()
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, old, new).get_opcodes():
        if tag == 'equal':
            continue
        paired = tag == 'replace' and (i2 - i1) == (j2 - j1)
        for k, idx in enumerate(range(i1, i2)):
            line = old[idx]
            if not (span_old[0] <= idx + 1 <= span_old[1]):
                if paired and _vis11_rebase_line(line, new[j1 + k]):
                    continue
                problems.append(f'ре-бейзлайн VIS-3 изменил строку вне {VIS3_FN}: {line.strip()[:70]}')
            elif not _allowed_vis3_line(line):
                problems.append(f'ре-бейзлайн VIS-3 изменил проверку VIS-3: {line.strip()[:70]}')
        for k, idx in enumerate(range(j1, j2)):
            line = new[idx]
            if not (span_new[0] <= idx + 1 <= span_new[1]):
                if paired and _vis11_rebase_line(old[i1 + k], line):
                    continue
                problems.append(f'ре-бейзлайн VIS-3 добавил строку вне {VIS3_FN}: {line.strip()[:70]}')
            elif not _allowed_vis3_line(line):
                problems.append(f'ре-бейзлайн VIS-3 добавил проверку VIS-3: {line.strip()[:70]}')
    for fn_name in VIS01_KEEP_FNS:
        if f'def {fn_name}(' not in new_src:
            problems.append(f'в tests/test_VIS01.py нет {fn_name}')
    return problems


def _load_vis01():
    spec = importlib.util.spec_from_file_location('vis01_vis73', str(VIS01))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_vis73_tokens_keys_and_vis3_rebase():
    """VIS-73: tokens.json — 8 верхних ключей = SCHEMA_KEYS; VIS-3 ожидает 8 ключей; правка круга 2 — только
    одна строка ре-бейзлайна + докстринг, проверки палитры/шрифтов/`:root,` и VIS-1/2/22/23/24 не ослаблены."""
    tokens = _tokens()
    gen_src = GEN.read_text(encoding='utf-8')
    vis01_src = VIS01.read_text(encoding='utf-8')
    problems = _vis73_static_problems(tokens, gen_src, vis01_src)
    assert problems == [], problems
    base = _git('show', f'{VIS3_REBASE_BASE}:tests/test_VIS01.py')
    if base is not None:
        problems = _vis01_rebase_problems(base.decode('utf-8'), vis01_src)
        assert problems == [], problems
    assert len(tokens) == 8 and 'slide' in tokens


def test_vis73_vis3_test_is_red_on_extra_top_key_and_missing_slide(monkeypatch, tmp_path):
    """VIS-73, поведенческий детектор: сам VIS-3 (tests/test_VIS01.py) на исходных токенах зелёный, а на
    tokens.json с 9-м ключом и без `slide` — красный (тест не пустой и реально пинит 8 ключей)."""
    mod = _load_vis01()
    mod.test_inv_3_vis3_tokens_equal_fixture()
    tokens = _tokens()
    extra = json.loads(json.dumps(tokens))
    extra['extra'] = {}
    p9 = tmp_path / 'tokens9.json'
    p9.write_text(json.dumps(extra, ensure_ascii=False), encoding='utf-8')
    monkeypatch.setattr(mod, 'TOKENS', p9)
    with pytest.raises(AssertionError):
        mod.test_inv_3_vis3_tokens_equal_fixture()
    missing = {k: v for k, v in tokens.items() if k != 'slide'}
    p7 = tmp_path / 'tokens7.json'
    p7.write_text(json.dumps(missing, ensure_ascii=False), encoding='utf-8')
    monkeypatch.setattr(mod, 'TOKENS', p7)
    with pytest.raises(AssertionError):
        mod.test_inv_3_vis3_tokens_equal_fixture()


def test_vis73_detectors_removed_slide_and_weakened_palette_are_caught():
    """VIS-73, детекторы (мутанты): убран `slide` из ожиданий VIS-3; 9-й ключ в tokens.json; SCHEMA_KEYS без
    `slide`; удалена проверка палитры light в VIS-3 (ослабление) — всё красное; исходники чисты."""
    tokens = _tokens()
    gen_src = GEN.read_text(encoding='utf-8')
    vis01_src = VIS01.read_text(encoding='utf-8')
    assert _vis73_static_problems(tokens, gen_src, vis01_src) == []
    base = _git('show', f'{VIS3_REBASE_BASE}:tests/test_VIS01.py')
    if base is None:
        pytest.skip('нет объектов git для базы ре-бейзлайна VIS-3')
    base_src = base.decode('utf-8')
    assert _vis01_rebase_problems(base_src, vis01_src) == []
    # 1) убрать 'slide' из списка ожиданий VIS-3
    mutant = vis01_src.replace("'roles', 'slide']", "'roles']")
    assert mutant != vis01_src
    problems = _vis73_static_problems(tokens, gen_src, mutant)
    assert any('VIS-3 ожидает ключи' in p for p in problems), problems
    # 2) добавить 9-й верхний ключ в tokens.json
    extra = json.loads(json.dumps(tokens))
    extra['extra'] = {}
    problems = _vis73_static_problems(extra, gen_src, vis01_src)
    assert any('верхние ключи tokens.json' in p for p in problems), problems
    # 3) SCHEMA_KEYS без slide
    gen_mut = gen_src.replace(', "slide")', ')')
    assert gen_mut != gen_src
    assert any('SCHEMA_KEYS' in p for p in _vis73_static_problems(tokens, gen_mut, vis01_src))
    # 4) ослабить VIS-3 — удалить проверку палитры светлой темы
    palette_line = "    assert [list(kv) for kv in tokens['themes']['light'].items()] == fx['light']\n"
    assert palette_line in vis01_src
    weakened = vis01_src.replace(palette_line, '', 1)
    assert weakened != vis01_src
    assert any('палитр' in p for p in _vis73_static_problems(tokens, gen_src, weakened))
    assert _vis01_rebase_problems(base_src, weakened)


# ---------------------------------------------------------------- браузерные проверки (headless; без браузера — skip)

def _browser():
    env26 = pytest.importorskip('test_ENV26')
    if not env26._find_browser():
        pytest.skip('нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена')
    return env26


def _nav(env26, cdp, url, expression, timeout=40):
    cdp.call('Page.navigate', {'url': url})
    assert env26._wait(cdp, expression, timeout=timeout), f'страница не дождалась: {expression}'


def _vis35_return_probe(env26, cdp, origin, slug='l06', y=2500):
    """Сценарий VIS-35 (детерминированный детектор сохранения слайда): открыть «Слайды» из чтения на позиции
    прокрутки y (scroll-spy даёт слайд A), уйти в чтение клавишей P, СМЕНИТЬ позицию прокрутки чтения на 0
    (scroll-spy дал бы слайд 0), вернуться в «Слайды» клавишей P. Возвращает факты для проверок:
    first (вход — слайд A и признак отсутствия перезагрузки), left (чтение и восстановленный scrollY),
    changed_y (прокрутка после смены), returned (возврат: открыт ли вид, URL, номер слайда)."""
    _nav(env26, cdp, origin + f'/read.html#{slug}',
         "document.querySelectorAll('#app .cell').length > 0 && !document.getElementById('btn-slides').disabled")
    env26._wait(cdp, "document.fonts.status === 'loaded' && "
                     "Array.from(document.images).every((img) => img.complete)")
    y0 = env26._evaluate(cdp, f"(() => {{ window.scrollTo(0, {y}); window.__vis09b = 42; "
                              f"return window.scrollY; }})()")
    env26._wait(cdp, f"window.scrollY === {y}")
    env26._evaluate(cdp, "document.getElementById('btn-slides').click()")
    assert env26._wait(cdp, "document.querySelector('#deck-layer.deck-open .deck-canvas') !== null")
    first = env26._evaluate(cdp, """(() => ({
      marker: window.__vis09b,
      open: !!document.querySelector('#deck-layer.deck-open'),
      app: getComputedStyle(document.getElementById('app')).display,
      deck: getComputedStyle(document.getElementById('deck-layer')).display,
      search: location.search,
      slide: (new URLSearchParams(location.search)).get('slide')
    }))()""")
    # Уход в чтение клавишей P: scrollY чтения восстановлен.
    env26._evaluate(cdp, "document.body.dispatchEvent(new KeyboardEvent('keydown', "
                         "{ key: 'p', code: 'KeyP', bubbles: true }))")
    assert env26._wait(cdp, "!document.querySelector('#deck-layer.deck-open')")
    left = env26._evaluate(cdp, """(() => ({
      y: window.scrollY,
      app: getComputedStyle(document.getElementById('app')).display,
      open: !!document.querySelector('#deck-layer.deck-open')
    }))()""")
    # Смена позиции прокрутки чтения: на верху scroll-spy дал бы слайд 0, а не сохранённый A.
    changed_y = env26._evaluate(cdp, "(() => { window.scrollTo(0, 0); return window.scrollY; })()")
    env26._wait(cdp, "window.scrollY === 0")
    # Возврат в «Слайды» клавишей P: должен открыться сохранённый слайд A, а не пересчитанный scroll-spy.
    env26._evaluate(cdp, "document.body.dispatchEvent(new KeyboardEvent('keydown', "
                         "{ key: 'p', code: 'KeyP', bubbles: true }))")
    assert env26._wait(cdp, "!!document.querySelector('#deck-layer.deck-open')")
    returned = env26._evaluate(cdp, """(() => ({
      open: !!document.querySelector('#deck-layer.deck-open'),
      app: getComputedStyle(document.getElementById('app')).display,
      deck: getComputedStyle(document.getElementById('deck-layer')).display,
      search: location.search,
      slide: (new URLSearchParams(location.search)).get('slide')
    }))()""")
    return {'y0': y0, 'first': first, 'left': left, 'changed_y': changed_y, 'returned': returned}


def _vis35_buggy_env_copy(env_dir, dest):
    """Копия бандла для детектора VIS-35: нужные чтению l06 файлы; в копии deck.js — старое поведение
    toggleSlides (`openSlides(readingSlideIndex(), true)`, баг 82a43e1). Исходный бандл/`env/js/deck.js` не меняются."""
    dest.mkdir(parents=True, exist_ok=True)
    for name in ('read.html', 'manifest.json'):
        shutil.copy2(env_dir / name, dest / name)
    for sub in ('js', 'css', 'vendor'):
        shutil.copytree(env_dir / sub, dest / sub)
    (dest / 'data').mkdir()
    shutil.copy2(env_dir / 'data' / 'l06.json', dest / 'data' / 'l06.json')
    fig = env_dir / 'figures' / 'l06'
    if fig.is_dir():
        shutil.copytree(fig, dest / 'figures' / 'l06')
    path = dest / 'js' / 'deck.js'
    js = path.read_text(encoding='utf-8')
    current = 'openSlides(hasSaved ? savedSlide : readingSlideIndex(), true);'
    assert current in js, 'в deck.js нет возврата сохранённого слайда (VIS-35)'
    buggy = js.replace(current, 'openSlides(readingSlideIndex(), true);', 1)
    assert buggy != js
    path.write_text(buggy, encoding='utf-8')
    return dest


def test_vis35_browser_return_keeps_slide_after_scroll_change(built_site):
    """VIS-35 (браузер, детерминированный детектор сохранения слайда): вход в «Слайды» из чтения на 2500 px
    (scroll-spy → слайд A), уход в чтение, СМЕНА прокрутки чтения на 0 (scroll-spy дал бы слайд 0), возврат —
    открывается сохранённый слайд A (URL/номер), вид открыт, перезагрузки нет, scrollY чтения восстановлен."""
    env26 = _browser()
    env_dir = built_site.out / 'env'
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            facts = _vis35_return_probe(env26, cdp, origin)
            first, left, returned = facts['first'], facts['left'], facts['returned']
            assert facts['y0'] == 2500, facts['y0']
            assert first['marker'] == 42, 'переключение перезагрузило страницу'
            assert first['open'] and first['app'] == 'none' and first['deck'] != 'none', first
            assert 'view=slides' in first['search'] and first['slide'] is not None, first
            # Не вакуумно: на 2500 px scroll-spy даёт не слайд 0 — на верху прокрутки он дал бы 0.
            assert first['slide'] != '0', facts
            assert left['app'] != 'none' and not left['open'], left
            assert abs(left['y'] - facts['y0']) <= 2, (left['y'], facts['y0'])
            assert facts['changed_y'] == 0
            # Возврат после смены прокрутки: сохранённый слайд A, а не scroll-spy на верху (слайд 0).
            assert returned['open'] and returned['app'] == 'none' and returned['deck'] != 'none', returned
            assert returned['slide'] == first['slide'], (returned, first)
            assert 'view=slides' in returned['search'], returned
            assert f"slide={first['slide']}" in returned['search'], returned


def test_vis35_browser_return_slide_detector_catches_bug(built_site, tmp_path):
    """VIS-35 (браузер, детектор): на копии бандла со старым toggleSlides (`openSlides(readingSlideIndex(), true)`,
    баг 82a43e1) тот же сценарий со сменой прокрутки даёт ДРУГОЙ слайд — проверка «возврат == сохранённый слайд»
    красная. На текущем бандле сценарий зелёный (см. тест выше). Исходные файлы не меняются."""
    env26 = _browser()
    env_dir = built_site.out / 'env'
    buggy = _vis35_buggy_env_copy(env_dir, tmp_path / 'buggy-env')
    with env26._static_server(buggy) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            bad = _vis35_return_probe(env26, cdp, origin)
            first, returned = bad['first'], bad['returned']
            assert first['open'] and first['slide'] is not None, first
            assert first['slide'] != '0', bad     # сценарий различает A и верх прокрутки
            assert bad['changed_y'] == 0
            assert returned['open'], returned
            assert returned['slide'] != first['slide'], (
                'детектор не поймал баг: возврат после смены прокрутки дал сохранённый слайд', bad)
            assert returned['slide'] == '0', bad  # на баге возврат пересчитывает scroll-spy на верху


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


# VIS-28/29 (браузер, круг 2): замер минимального computed font-size ВИДИМОГО текста слайда.
# Не считаются внутренние распорки KaTeX (`.vlist-s`/`.strut`: нулевой пробел \u200b, font-size 1px) и скрытая
# MathML-копия формулы `.katex-mathml` (clip: rect(1px,1px,1px,1px)). `aria-hidden` НЕ признак невидимости:
# у KaTeX именно видимая HTML-копия формулы (`.katex-html`) помечена aria-hidden="true" для скринридеров, и её
# текст обязан проверяться. Не считаются и узлы, скрытые display:none / visibility:hidden|collapse.
_FONT_FACTS_JS = r"""(() => {
  const stage = document.querySelector('.deck-stage');
  const m = /scale\(([\d.]+)\)/.exec(stage.style.transform || '');
  const k = m ? parseFloat(m[1]) : 1;
  const canvas = document.querySelector('.deck-canvas');
  const ZERO = /[\u200b-\u200f\u2028-\u202f\u2060\ufeff]/g;
  const hidden = (el) => {
    for (let a = el; a && a.nodeType === 1; a = a.parentElement) {
      const cs = getComputedStyle(a);
      if (cs.display === 'none' || cs.visibility === 'hidden' || cs.visibility === 'collapse') return true;
    }
    return false;
  };
  let minSize = Infinity;
  let mtightMin = Infinity;
  let visibleCount = 0;
  let struts = 0;
  const walker = document.createTreeWalker(canvas, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const node = walker.currentNode;
    const el = node.parentElement;
    if (!el) continue;
    if (el.closest('.vlist-s, .strut')) { struts += 1; continue; }
    if (el.closest('.katex-mathml')) continue;
    if (!(node.nodeValue || '').replace(ZERO, '').trim()) continue;
    if (hidden(el)) continue;
    const size = parseFloat(getComputedStyle(el).fontSize);
    // VIS-19: скрипты KaTeX (.mtight) — исключение по природе: в минимум видимого текста не входят,
    // а проверяются отдельно (>= 0.5 × .katex и < .katex).
    if (el.closest('.mtight')) { if (Number.isFinite(size)) mtightMin = Math.min(mtightMin, size); continue; }
    if (Number.isFinite(size)) { minSize = Math.min(minSize, size); visibleCount += 1; }
  }
  const over = document.querySelector('.deck-overflow');
  const katexEl = canvas.querySelector('.katex');
  return { k, minSize, visibleCount, struts, katex: canvas.querySelectorAll('.katex').length,
           katexBase: katexEl ? parseFloat(getComputedStyle(katexEl).fontSize) : null,
           mtightMin: Number.isFinite(mtightMin) ? mtightMin : null,
           bodyVar: getComputedStyle(canvas).getPropertyValue('--slide-font-body').trim(),
           overflow: getComputedStyle(canvas).overflow,
           indicator: !!over && getComputedStyle(over).display !== 'none' };
})()"""

FORMULA_RX = re.compile(r'\$[^$\n]+\$|\$\$|\\\(|\\\[|\\begin\{')


def _formula_text_slide(datas):
    """Самый длинный текстовый слайд с формулой (KaTeX) — для браузерной проверки кегля VIS-28."""
    best = None
    for slug, data in datas.items():
        cells = {c['i']: c for c in data.get('cells') or []}
        for slide in (data.get('deck') or {}).get('slides') or []:
            if slide.get('layout') not in ('text', 'columns') or not (slide.get('text_chars') or 0):
                continue
            source = ''.join((cells.get(i) or {}).get('source') or ''
                             for i in slide.get('cells') or []
                             if (cells.get(i) or {}).get('type') == 'markdown')
            if not FORMULA_RX.search(source):
                continue
            if best is None or slide['text_chars'] > best[2]:
                best = (slug, slide['n'], slide['text_chars'])
    return best


def _open_slide(env26, cdp, origin, slug, n_slide):
    _nav(env26, cdp, f'{origin}/read.html?view=slides&slide={n_slide}#{slug}',
         "document.querySelector('.deck-canvas') !== null")
    env26._wait(cdp, "document.fonts.status === 'loaded'", timeout=20)
    env26._wait(cdp, "document.querySelectorAll('.deck-canvas .deck-cell').length > 0")


def test_vis28_29_browser_font_scale_and_overflow_indicator(built_site):
    """VIS-28/29 (браузер): computed кегль ВИДИМОГО текста слайда с формулой ≥ N × k; распорки KaTeX
    (`.vlist-s` с \u200b и font-size 1px) не дают ложного минимума; переполнение даёт видимый индикатор."""
    env26 = _browser()
    env_dir = built_site.out / 'env'
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    n = _min_font()
    pick = _formula_text_slide(datas)
    assert pick, 'нет текстового слайда с формулой (KaTeX) для браузерной проверки кегля'
    slug, n_slide, _ = pick
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            _open_slide(env26, cdp, origin, slug, n_slide)
            facts = env26._evaluate(cdp, _FONT_FACTS_JS)
            assert facts['k'] > 0
            assert facts['katex'] > 0 and facts['struts'] > 0, facts  # слайд действительно с формулой и распорками
            assert facts['visibleCount'] > 0, facts
            assert facts['minSize'] >= n * facts['k'] - 0.5, (facts, n)
            # VIS-19: .katex = computed body (в т.ч. после autoShrink); скрипты .mtight >= 0.5·base и < base
            assert facts['katexBase'] is not None and facts['bodyVar'], facts
            assert abs(facts['katexBase'] - float(facts['bodyVar'].replace('px', ''))) < 0.51, facts
            if facts['mtightMin'] is not None:
                assert 0.5 * facts['katexBase'] - 0.1 <= facts['mtightMin'] < facts['katexBase'], facts
            assert facts['overflow'] != 'hidden', facts
            assert facts['indicator'], 'переполнение не показано индикатором'


def test_vis28_browser_visible_text_mutant_and_hidden_mutant(built_site):
    """VIS-28 (браузер, детекторы): видимый мелкий текст 10 px ловит (минимум падает ниже N × k); тот же текст
    с display:none и видимый узел из нулевого пробела (\\u200b) не считаются. VIS-19: .katex == body,
    видимый мелкий текст вне .mtight ловится; .mtight в минимум не входит."""
    env26 = _browser()
    env_dir = built_site.out / 'env'
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    n = _min_font()
    pick = _formula_text_slide(datas)
    assert pick, 'нет текстового слайда с формулой (KaTeX) для браузерной проверки кегля'
    slug, n_slide, _ = pick
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            _open_slide(env26, cdp, origin, slug, n_slide)
            base = env26._evaluate(cdp, _FONT_FACTS_JS)
            assert base['k'] > 0 and base['visibleCount'] > 0 and base['struts'] > 0, base
            assert base['minSize'] >= n * base['k'] - 0.5, (base, n)
            threshold = n * base['k'] - 0.5
            # Мутант 1: реальный видимый мелкий текст 10 px — минимум падает, порог нарушен (детектор красный).
            env26._evaluate(cdp, """(() => {
              const span = document.createElement('span');
              span.id = 'vis28-small';
              span.style.fontSize = '10px';
              span.textContent = 'мелкий текст';
              document.querySelector('.deck-body').appendChild(span);
            })()""")
            visible = env26._evaluate(cdp, _FONT_FACTS_JS)
            assert visible['minSize'] <= 10.01 and visible['minSize'] < threshold, (visible, threshold)
            assert not (visible['minSize'] >= threshold)
            # Мутант 2: тот же мелкий текст скрыт display:none — не считается, минимум возвращается к исходному.
            env26._evaluate(cdp, "document.getElementById('vis28-small').style.display = 'none'")
            hidden = env26._evaluate(cdp, _FONT_FACTS_JS)
            assert hidden['minSize'] == base['minSize'], (hidden, base)
            assert hidden['visibleCount'] == base['visibleCount'], (hidden, base)
            assert hidden['minSize'] >= threshold, (hidden, threshold)
            # Мутант 3: видимый узел из нулевого пробела (не .vlist-s) — тоже не считается.
            env26._evaluate(cdp, """(() => {
              const span = document.createElement('span');
              span.id = 'vis28-zero';
              span.style.fontSize = '1px';
              span.textContent = '\\u200b';
              document.querySelector('.deck-body').appendChild(span);
            })()""")
            zero = env26._evaluate(cdp, _FONT_FACTS_JS)
            assert zero['minSize'] == base['minSize'], (zero, base)
            assert zero['visibleCount'] == base['visibleCount'], (zero, base)
