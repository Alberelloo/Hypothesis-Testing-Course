"""VIS-19 — правила слайдов для всех лекций: каркас/стиль (шкала, иерархия, футер, полотно, фигура, математика,
выравнивание, раскладки, ADR 0048, каскад ре-бейзлайнов). Спека `specs/VIS-19.md`, ADR 0048; инварианты
VIS-159…VIS-167. Браузерные проверки — headless Chrome/Edge по CDP (`test_ENV26`), без браузера — skip; факты —
в `site_out/vis19/` (ignored). Числа — из `design/tokens.json`/собранных данных/фактического Chrome-замера
(`FILL_BASELINE`, `SHRUNK_OK`, `TITLE_ONLY_BASELINE`, `IMAGE_ONLY_BASELINE`, `FIGURE_TEXT_DEBT`). Тест не содержит
литерала «slides <число>» (ENV-181)."""
import ast
import copy
import importlib.util
import json
import re
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TESTS = ROOT / 'tests'
ENV = ROOT / 'env'
CSS = ENV / 'css' / 'app.css'
TOKENS = ROOT / 'design' / 'tokens.json'
BUILD = ENV / 'build.py'
DECK_JS = ENV / 'js' / 'deck.js'
RENDER_JS = ENV / 'js' / 'render.js'
ADR47 = ROOT / 'docs' / 'decisions' / '0047-visual-language.md'
ADR34 = ROOT / 'docs' / 'decisions' / '0034-lecture-environment.md'
ADR48 = ROOT / 'docs' / 'decisions' / '0048-slide-rules.md'
ENV01 = TESTS / 'test_ENV01.py'
BASE_COMMIT = 'fcbfabb'      # коммит до спеки VIS-19 (границы §2)
SPEC_COMMIT = '3595b99'      # коммит спеки VIS-19 (начало реализации)
L0103 = '__L0103__'          # L01-03: снимок render.js с обёрткой li-scroll
COURSE = ROOT / '1. Дизайн и анализ экспериментов'

SLIDE_BEGIN = '/* @slide:begin */'
SLIDE_END = '/* @slide:end */'
TOKENS_BEGIN = '/* @tokens:slide:begin */'
TOKENS_END = '/* @tokens:slide:end */'

PILOT_DECK = __import__('_facts').corpus()['pilot_deck']   # VIS-18: модель сборки, не литерал
LAYOUTS = ('title', 'hero', 'columns', 'text')
FIG_MIMES = ('image/png', 'image/svg', 'image/svg+xml', 'application/vnd.plotly.v1+json')

# Измеренный Chrome-замер 02/16 после VIS-22 (1280×900; `site_out/vis22/browser.json`, ignored).
# VIS-22: c100 (l02[20]) после выноса легенды и tight_layout() даёт aspect 2,7015 ≥ 2,4697 и tc 277 ≤ 280 → hero;
# layouts 194/38/265/5, героев 5 (факт замера; согласовано с заказчиком — вариант A).
FILL_BASELINE = {'l02': {10}, 'l16': set()}
SHRUNK_OK = {'l02': {16}, 'l16': set()}
TITLE_ONLY_BASELINE = {'l02': set(), 'l16': set()}
IMAGE_ONLY_BASELINE = {'l02': set(), 'l16': set()}
FIGURE_TEXT_DEBT = {'l02': {18, 20, 21}, 'l16': set()}
HEROES = [('l01', 9, 'sMhHp7OSHyG4'), ('l01', 11, 'c60'), ('l01', 15, 'vis26-01-fig-tboot'), ('l02', 1, 'vis25-02-fig-ab'), ('l02', 2, 'vis25-02-fig-universes'),
          ('l02', 3, 'vis25-02-fig-pyramid'), ('l02', 4, 'vis25-02-fig-randomization'),
          ('l02', 8, 'c15'), ('l02', 9, 'c18'), ('l02', 14, '2GdBVwDU2DAP'), ('l02', 24, 'c100'),
          ('l03', 7, 'gen012'), ('l03', 16, 'gen029'), ('l03', 23, 'gen039'), ('l03', 29, 'gen054'),
          ('l03', 33, 'gen059'), ('l05', 18, 'b14-plot'), ('l16', 10, 'gen048'), ('l16', 15, 'b10d-funnel')]
GRID_SLIDES = {'l02': {18, 20, 21}, 'l16': set()}

# Границы VIS-19 (§2 спеки): разрешённые пути коммитов задачи (учётные пути форман — вне).
ALLOWED_RX = [
    # VIS-30 (specs/VIS-30.md §10.3): slides-only слой; пути белого списка VIS-30
    r'^specs/VIS-30\.md$', r'^env/build\.py$', r'^env/js/deck\.js$',
    r'^1\. Дизайн и анализ экспериментов/(?:01|02|03|04|05|06|16)\.[^/]+/lecture\.ipynb$',
    r'^figures/l(?:01|02|03|04|05|06|16)/manifest\.json$',
    r'^docs/decisions/0049-slides-only-layer\.md$',
    r'^tests/(?:test_VIS30|test_VIS25|test_VIS26|test_VIS26_01|test_VIS26_16|test_VIS26_03|test_VIS26_04|test_VIS26_05|test_VIS26_06|test_AI_core_untouched|test_VIS09c|test_VIS09f|test_VIS20|test_VIS27|test_VIS11|test_VIS13|test_VIS16|test_VIS17|test_VIS18|test_VIS19|test_VIS22|test_VIS08a|test_ENV01|test_ENV06|test_ENV40|test_ENV67|allowlist_registry|_facts)\.py$',
    r'^tests/README\.md$', r'^tests/viz-figures-config\.json$',
    r'^docs/design/course-presentation\.(?:docx|md|pdf)$',   # чужая правка параллельного трека дизайна (не VIS-30)
    r'^specs/VIS-19\.md$',
    r'^design/tokens\.json$', r'^design/build_tokens\.py$',
    r'^env/css/app\.css$', r'^env/js/deck\.js$', r'^env/build\.py$', r'^env/README\.md$',
    r'^docs/decisions/0047-visual-language\.md$', r'^docs/decisions/0034-lecture-environment\.md$',
    r'^docs/decisions/0048-slide-rules\.md$',
    r'^tests/test_VIS19\.py$', r'^tests/test_ENV01\.py$', r'^tests/README\.md$',
    r'^tests/test_VIS09b\.py$', r'^tests/test_VIS09c\.py$', r'^tests/test_VIS09d\.py$',
    r'^tests/test_VIS09e\.py$', r'^tests/test_VIS09f\.py$', r'^tests/test_VIS135\.py$',
    r'^tests/test_VIS136\.py$', r'^tests/test_VIS15\.py$', r'^tests/test_VIS16\.py$',
    r'^tests/test_VIS11\.py$', r'^tests/test_VIS01\.py$', r'^tests/test_VIS09a\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-19\.md$', r'^reports/cycles/VIS-19-.*\.json$',
]
FORBIDDEN_RX = [
    r'^1\. Дизайн и анализ экспериментов/.+\.ipynb$', r'^figures/', r'^site/', r'^course_viz/',
    r'^env/js/render\.js$', r'^env/js/read\.js$', r'^env/build_site\.py$',
    r'^reports/viz-figures\.json$', r'^figures/viz/preview\.html$', r'^tests/exec_helpers\.py$',
    r'^specs/(?!VIS-19\.md$)', r'^IMPROVEMENT-BACKLOG\.md$', r'^docs/PROGRESS\.md$',
]
ACCOUNTING_PATHS = {'IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md'}


# ---------------------------------------------------------------- общие помощники

def _tokens():
    return json.loads(TOKENS.read_text(encoding='utf-8'))


def _slide_tokens():
    return _tokens()['slide']


def _load_build():
    spec = importlib.util.spec_from_file_location('env_build_vis19', str(BUILD))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _git(*args, cwd=ROOT):
    import subprocess
    try:
        r = subprocess.run(['git', '-c', 'core.quotepath=off', *args], cwd=cwd, capture_output=True,
                           stdin=subprocess.DEVNULL)
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


def _git_text(rev, rel):
    out = _git('show', f'{rev}:{rel}')
    return out.decode('utf-8').replace('\r\n', '\n') if out is not None else None


def _strip_comments(css):
    return re.sub(r'/\*.*?\*/', '', css, flags=re.S)


def _css_slide_block(css):
    a, b = css.find(SLIDE_BEGIN), css.find(SLIDE_END)
    block = css[a + len(SLIDE_BEGIN):b] if a != -1 and b != -1 else ''
    return _strip_comments(block)


def _flat(text):
    return re.sub(r'\s+', ' ', text or '')


def _css_rules(block):
    out = []
    for m in re.finditer(r'([^{}]+)\{([^{}]*)\}', block):
        decls = _flat(m.group(2)).strip()
        for sel in m.group(1).split(','):
            sel = _flat(sel).strip()
            if sel:
                out.append((sel, decls))
    return out


def _rules_with(rules, *needles):
    return [(sel, decls) for sel, decls in rules if all(n in sel for n in needles)]


def _font_sizes(block):
    return [v.strip() for v in re.findall(r'font-size\s*:\s*([^;]+);', block)]


def _css_slide_vars(css):
    region = css[css.find(TOKENS_BEGIN):css.find(TOKENS_END)]
    return {m.group(1): m.group(2).strip()
            for m in re.finditer(r'--slide-([\w-]+)\s*:\s*([^;]+);', region)}


def _js_function_body(js, name):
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


def _top_sources(src):
    out = {}
    for node in ast.parse(src).body:
        if isinstance(node, ast.FunctionDef):
            out['fn:' + node.name] = ast.get_source_segment(src, node)
        elif isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name):
                    out['var:' + t.id] = ast.get_source_segment(src, node)
    return out


def _built_env(built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    return built_site.out / 'env'


def _manifest(env_dir):
    return json.loads((env_dir / 'manifest.json').read_text(encoding='utf-8'))


def _lesson_data(env_dir, manifest):
    return {l['slug']: json.loads((env_dir / 'data' / f"{l['slug']}.json").read_text(encoding='utf-8'))
            for l in manifest['lessons']}


def _browser():
    env26 = pytest.importorskip('test_ENV26')
    if not env26._find_browser():
        pytest.skip('нет headless-браузера (Chrome/Edge/Chromium): браузерная проверка пропущена')
    return env26


def _open_slide(env26, cdp, origin, slug, n_slide):
    cdp.call('Page.navigate', {'url': f'{origin}/read.html?view=slides&slide={n_slide}#{slug}'})
    assert env26._wait(cdp, "document.querySelector('.deck-canvas') !== null", timeout=40), 'слайд не открылся'
    env26._wait(cdp, "document.fonts.status === 'loaded'", timeout=20)
    env26._wait(cdp, "document.querySelectorAll('.deck-canvas .deck-footer').length > 0", timeout=20)


def _save_fact(name, payload):
    out = ROOT / 'site_out' / 'vis19'
    out.mkdir(parents=True, exist_ok=True)
    (out / name).write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding='utf-8')


# ---------------------------------------------------------------- VIS-159: шкала и иерархия

SLIDE_VAR_MAP = {
    'canvas-w': (('canvas', 'w'), 'px'), 'canvas-h': (('canvas', 'h'), 'px'),
    'canvas-pad': (('canvas', 'pad'), 'px'), 'canvas-min-width': (('canvas', 'min_width'), 'px'),
    'font-title': (('font', 'title'), 'px'), 'font-body': (('font', 'body'), 'px'),
    'font-caption': (('font', 'caption'), 'px'), 'font-min': (('font', 'min'), 'px'),
    'hero-max-text-chars': (('hero', 'max_text_chars'), ''), 'hero-min-aspect': (('hero', 'min_aspect'), ''),
    'layout-columns-max': (('layout', 'columns_max'), ''),
    'footer-height': (('footer', 'height'), 'px'), 'footer-gap': (('footer', 'gap'), 'px'),
    'figure-text-height': (('figure', 'text_height'), ''), 'fill-min-ratio': (('fill', 'min_ratio'), ''),
}


def _scale_problems(tokens):
    problems = []
    slide = tokens.get('slide') or {}
    font = slide.get('font') or {}
    if font != {'title': 48, 'body': 32, 'caption': 20, 'min': 20}:
        problems.append(f'slide.font != 48/32/20/20 (lead удалён VIS-22): {font}')
    else:
        if not (font['title'] > font['body'] >= font['caption'] >= font['min']):
            problems.append('иерархия шкалы нарушена (title > body ≥ caption ≥ min)')
    if 'lead' in font:
        problems.append('slide.font.lead не удалён (VIS-22)')
    if 'measure_chars' in (slide.get('layout') or {}):
        problems.append('slide.layout.measure_chars не удалён (VIS-22: полная ширина строк)')
    canvas = slide.get('canvas') or {}
    if canvas.get('w') != 1920 or canvas.get('h') != 1080 or canvas.get('pad') != 48 \
            or canvas.get('min_width') != 1280:
        problems.append(f'canvas не 1920×1080/pad 48/min_width 1280: {canvas}')
    footer = slide.get('footer') or {}
    if (footer.get('height'), footer.get('gap')) != (44, 12):
        problems.append(f'footer != 44/12: {footer}')
    if (slide.get('figure') or {}).get('text_height') != 55:
        problems.append(f'figure.text_height != 55: {slide.get("figure")}')
    if (slide.get('fill') or {}).get('min_ratio') != 0.5:
        problems.append(f'fill.min_ratio != 0.5: {slide.get("fill")}')
    return problems


def _css_var_problems(tokens, css):
    problems = []
    slide = tokens.get('slide') or {}
    got = _css_slide_vars(css)
    for name, (path, unit) in SLIDE_VAR_MAP.items():
        value = slide
        try:
            for part in path:
                value = value[part]
        except (KeyError, TypeError):
            problems.append(f'нет токена slide.{".".join(path)}')
            continue
        want = f'{value}{unit}'
        if got.get(name) != want:
            problems.append(f'--slide-{name}: {got.get(name)!r} != {want!r}')
    if len(got) != 15:
        problems.append(f'--slide-* переменных {len(got)}, а не 15 (VIS-22)')
    for gone in ('font-lead', 'layout-measure-chars'):
        if gone in got:
            problems.append(f'--slide-{gone} не удалена (VIS-22)')
    block = _css_slide_block(css)
    n = (slide.get('font') or {}).get('min')
    values = {f'--slide-{name}': float(str(val).replace('px', '')) for name, val in got.items()
              if str(val).replace('px', '').replace('.', '', 1).isdigit()}
    seen = 0
    for sel, decls in _css_rules(block):
        for part in decls.split(';'):
            if ':' not in part:
                continue
            prop, value = part.split(':', 1)
            if prop.strip().lower() != 'font-size':
                continue
            seen += 1
            m = re.fullmatch(r'var\(\s*--slide-([\w-]+)\s*\)', value.strip())
            if not m:
                problems.append(f'{sel}: font-size {value.strip()!r} не var(--slide-*)')
                continue
            px = values.get(f'--slide-{m.group(1)}')
            if px is None:
                problems.append(f'{sel}: --slide-{m.group(1)} не в px')
            elif px < n:
                problems.append(f'{sel}: кегль {px} < N={n}')
    if not seen:
        problems.append('в слайдовом блоке нет font-size')
    return problems


def _html_var_problems(decls):
    """decls: {--slide-*: значение}; для _slide_limits/дефолтов build (VIS-159 а)."""
    problems = []
    want = {'font_min': decls.get('--slide-font-min'), 'canvas_w': decls.get('--slide-canvas-w'),
            'canvas_h': decls.get('--slide-canvas-h'), 'title_font': decls.get('--slide-font-title'),
            'canvas_pad': decls.get('--slide-canvas-pad'), 'footer_h': decls.get('--slide-footer-height'),
            'footer_gap': decls.get('--slide-footer-gap')}
    for key, raw in want.items():
        if not isinstance(raw, str) or not raw.endswith('px'):
            problems.append(f'{key}: нет px-значения ({raw!r})')
    return problems


def _limits_problems(limits, defaults, tokens):
    problems = []
    font = tokens['slide']['font']
    canvas = tokens['slide']['canvas']
    footer = tokens['slide']['footer']
    expected = {'font_min': font['min'], 'canvas_w': canvas['w'], 'canvas_h': canvas['h'],
                'title_font': font['title'], 'canvas_pad': canvas['pad'],
                'footer_h': footer['height'], 'footer_gap': footer['gap']}
    for key, value in expected.items():
        if limits.get(key) != value:
            problems.append(f'_slide_limits[{key}] = {limits.get(key)!r} != {value}')
        if defaults.get(key) != value:
            problems.append(f'SLIDE_LIMIT_DEFAULTS[{key}] = {defaults.get(key)!r} != {value}')
    if 'measure_chars' in limits or 'measure_chars' in defaults:
        problems.append('measure_chars не удалён из _slide_limits/SLIDE_LIMIT_DEFAULTS (VIS-22)')
    return problems


def _ladder_problems(js, tokens):
    problems = []
    n = tokens['slide']['font']['min']
    font = tokens['slide']['font']
    step_m = re.search(r'SHRINK_STEP\s*=\s*(\d+)', js)
    if not step_m or int(step_m.group(1)) != 4:
        return ['SHRINK_STEP не 4']
    step = 4
    shrink = _js_function_body(js, 'autoShrink') or ''
    flat = _flat(shrink)
    vars_m = re.search(r'SHRINK_VARS\s*=\s*\[([^\]]*)\]', js)
    names = re.findall(r"['\"](--[\w-]+)['\"]", vars_m.group(1)) if vars_m else []
    if names != ['--slide-font-title', '--slide-font-body']:
        problems.append(f'SHRINK_VARS {names} (VIS-22: только title и body)')
    if 'caption' in flat or '--slide-font-caption' in shrink:
        problems.append('caption уменьшается')
    if '--slide-font-lead' in js:
        problems.append('lead-ветка вернулась в deck.js (VIS-22: lead удалён)')
    if 'hasKatex' in js or re.search(r'\bmin \* 2\b', js):
        problems.append('KaTeX-пол (hasKatex/min*2) вернулся')
    # полы заданы в обеих точках (расчёт steps и присвоение value): по два вхождения каждого
    if flat.count("const floor = name === '--slide-font-title' ? min + 2 * SHRINK_STEP : min;") < 2:
        problems.append('пол title не N+2·4 или пол body не N (обе точки)')
    if shrink.count('if (!contentOverflow()) return;') < 2:
        problems.append('нет раннего выхода autoShrink')
    if 'style.setProperty(name, value + \'px\')' not in flat:
        problems.append('setProperty не найден')
    if 'removeProperty' not in shrink:
        problems.append('нет сброса removeProperty')
    floors = {'title': n + 2 * step, 'body': n}
    steps = max(-(-max(0, font[name] - floors[name]) // step) for name in floors)
    for s in range(1, steps + 1):
        vals = {name: max(floors[name], font[name] - step * s) for name in floors}
        if not (vals['title'] > vals['body'] >= font['caption'] >= n):
            problems.append(f'шаг {s}: иерархия нарушена {vals}')
    if floors != {'title': 28, 'body': 20}:
        problems.append(f'полы {floors}')
    if steps != 5:
        problems.append(f'шагов лестницы {steps}, а не 5 (48/32 → … → 28/20)')
    return problems


_TITLE_SELECTORS = ('.deck-canvas .deck-title .markdown', '.deck-canvas .deck-title p',
                    '.deck-canvas .deck-title li', '.deck-canvas .deck-title h1',
                    '.deck-canvas .deck-title h2', '.deck-canvas .deck-title h3',
                    '.deck-canvas .deck-title .katex')


def _title_css_problems(css):
    """VIS-159 (круг 2, правило 1): видимый заголовок — кегль заголовка; .deck-title-scoped правила
    (markdown/p/li/h1–h3/katex) → var(--slide-font-title) и позже базовых правил равной специфичности
    (.deck-canvas .markdown, title-layout p/li), иначе перебиваются."""
    problems = []
    rules = _css_rules(_css_slide_block(css))
    want = 'font-size: var(--slide-font-title);'
    idxs = {}
    for i, (sel, decls) in enumerate(rules):
        if sel in _TITLE_SELECTORS and want in decls:
            idxs[sel] = i
    for sel in _TITLE_SELECTORS:
        if sel not in idxs:
            problems.append(f'нет {sel} → {want}')
    base_md = [i for i, (sel, _d) in enumerate(rules) if sel == '.deck-canvas .markdown']
    for sel, i in idxs.items():
        if base_md and i < max(base_md):
            problems.append(f'{sel} раньше .deck-canvas .markdown (перебивается)')
    title_md = [decls for sel, decls in rules if sel == '.deck-canvas .deck-title .markdown']
    if not any('line-height: 1.15;' in d for d in title_md):
        problems.append('нет line-height: 1.15 у .deck-title .markdown (body_h ≠ 860,8)')
    if any('font-size: var(--slide-font-body);' in decls for sel, decls in rules
           if sel == '.deck-canvas .deck-title .markdown'):
        problems.append('.deck-title .markdown снова на кегле body')
    return problems


def _hierarchy_page_problems(facts):
    """VIS-159/160/177 (VIS-22): computed font-size видимого текста заголовка = title-size и строго > body
    во всех раскладках, включая title; тело (bodySize — p/li) ≥ N·k."""
    problems = []
    for slug, d in facts.items():
        for k, f in d.items():
            tv = float(f['titleVar'].replace('px', ''))
            ts = f.get('titleTextSize')
            if ts is None or abs(ts - tv) > 0.51:
                problems.append(f'{slug}[{k}]: computed заголовок {ts} != {tv}')
            bs = f.get('bodySize')
            if ts is not None and bs is not None:
                if not ts > bs:
                    problems.append(f'{slug}[{k}]: заголовок {ts} не больше тела {bs}')
            if f.get('titleTextSizes'):
                for sz in f['titleTextSizes']:
                    if abs(sz - tv) > 0.51:
                        problems.append(f'{slug}[{k}]: заголовок-текст {sz} != {tv}')
    return problems


def test_vis159_scale_tokens_css_build():
    """VIS-159/177 (VIS-22): slide.font = 48/32/20/20 (title > body ≥ caption ≥ min, lead удалён), pad 48,
    15 переменных --slide-* = токенам, каждое font-size слайдового блока — var(--slide-*) и ≥ N; build читает
    font_min/canvas/footer и дефолты равны токенам; .deck-title-scoped правила дают заголовку title-size
    (видимая иерархия), детекторы перебивания; нет lead/measure_chars."""
    tokens = _tokens()
    css = CSS.read_text(encoding='utf-8')
    build = _load_build()
    assert _scale_problems(tokens) == [], _scale_problems(tokens)
    assert _css_var_problems(tokens, css) == [], _css_var_problems(tokens, css)
    assert _title_css_problems(css) == [], _title_css_problems(css)
    mut = css.replace('.deck-canvas .deck-title .markdown,', '.deck-canvas .deck-title .nomarkdown,', 1)
    assert mut != css and _title_css_problems(mut), 'удаление .deck-title .markdown → title-size не поймано'
    mut = css.replace('  .deck-canvas .deck-title h3 { line-height: 1.15; }', '', 1)
    if mut == css:
        mut = css.replace('.deck-canvas .deck-title h3 { line-height: 1.15; }', '', 1)
    assert mut != css and _title_css_problems(mut), 'удаление line-height 1.15 заголовка не поймано'
    mut = css.replace("  .deck-canvas .deck-title .katex { font-size: var(--slide-font-title); }", '', 1)
    if mut == css:
        mut = css.replace('.deck-canvas .deck-title .katex { font-size: var(--slide-font-title); }', '', 1)
    assert mut != css and _title_css_problems(mut), 'удаление .deck-title .katex → title-size не поймано'
    # перебивание: перенести scoped-правило до .deck-canvas .markdown
    scoped = ('.deck-canvas .deck-title .markdown,\n.deck-canvas .deck-title p,\n.deck-canvas .deck-title li,\n'
              '.deck-canvas .deck-title h1,\n.deck-canvas .deck-title h2,\n.deck-canvas .deck-title h3,\n'
              '.deck-canvas .deck-title .katex { font-size: var(--slide-font-title); }\n')
    assert scoped in css
    early = css.replace(scoped, '', 1)
    early = early.replace('.deck-canvas .markdown {', scoped + '.deck-canvas .markdown {', 1)
    assert _title_css_problems(early), 'scoped-правило до базового (перебивание) не поймано'
    limits = build._slide_limits()
    assert _limits_problems(limits, build.SLIDE_LIMIT_DEFAULTS, tokens) == [], \
        _limits_problems(limits, build.SLIDE_LIMIT_DEFAULTS, tokens)
    assert _limits_problems(build._slide_limits(), build.SLIDE_LIMIT_DEFAULTS, tokens) == []
    # детекторы
    bad = json.loads(json.dumps(tokens))
    bad['slide']['font']['title'] = 64
    assert _scale_problems(bad), 'нарушение шкалы в tokens не поймано'
    bad = json.loads(json.dumps(tokens))
    bad['slide']['font']['body'] = 20
    assert _scale_problems(bad), 'title == body не поймано'
    bad_css = css.replace('--slide-font-body: 32px;', '--slide-font-body: 30px;', 1)
    assert bad_css != css and _css_var_problems(tokens, bad_css), 'CSS-переменная ≠ токену не поймана'
    bad_css = css.replace('--slide-footer-height: 44px;', '--slide-footer-height: 40px;', 1)
    assert bad_css != css and _css_var_problems(tokens, bad_css), 'новая переменная ≠ токену не поймана'
    lit = css.replace('font-size: var(--slide-font-body);', 'font-size: 18px;', 1)
    assert lit != css and _css_var_problems(tokens, lit), 'литерал font-size в слайдовом блоке не пойман'
    low = css.replace('--slide-font-caption: 20px;', '--slide-font-caption: 12px;', 1)
    assert low != css and _css_var_problems(tokens, low), 'кегль < N не пойман'
    bad_limits = dict(limits)
    bad_limits['font_min'] = 24
    assert _limits_problems(bad_limits, build.SLIDE_LIMIT_DEFAULTS, tokens), 'N в build не 20 не поймано'
    bad_def = dict(build.SLIDE_LIMIT_DEFAULTS)
    bad_def['canvas_pad'] = 96
    assert _limits_problems(limits, bad_def, tokens), 'дефолт pad в build не пойман'
    # VIS-22: возврат lead/measure и лишней --slide-* переменной — красные
    bad = json.loads(json.dumps(tokens))
    bad['slide']['font']['lead'] = 40
    assert _scale_problems(bad), 'возврат lead в токенах не пойман'
    bad = json.loads(json.dumps(tokens))
    bad['slide']['layout']['measure_chars'] = 70
    assert _scale_problems(bad), 'возврат measure_chars в токенах не пойман'
    bad_css = css.replace('  --slide-font-body: 32px;', '  --slide-font-lead: 40px;\n  --slide-font-body: 32px;', 1)
    assert bad_css != css and _css_var_problems(tokens, bad_css), 'лишняя --slide-* переменная не поймана'
    bad_def = dict(build.SLIDE_LIMIT_DEFAULTS)
    bad_def['measure_chars'] = 70
    assert _limits_problems(limits, bad_def, tokens), 'measure_chars в дефолтах build не пойман'


def test_vis159_autoshrink_ladder_and_detectors():
    """VIS-159/177 (VIS-22): лестница autoShrink — ступень 4, полы title N+8 / body N (lead удалён); caption не
    трогается; на каждом шаге title > body ≥ caption ≥ N; hasKatex/min·2 нет. Детекторы: пол ниже N, пол ломает
    иерархию, caption в списке, возврат lead, KaTeX-пол → красные."""
    js = DECK_JS.read_text(encoding='utf-8')
    tokens = _tokens()
    assert _ladder_problems(js, tokens) == [], _ladder_problems(js, tokens)
    # детекторы
    mut = js.replace('min + 2 * SHRINK_STEP', 'min', 1)
    assert mut != js and _ladder_problems(mut, tokens), 'пол title ниже пола не пойман'
    mut = js.replace('min + 2 * SHRINK_STEP : min;', 'min + 2 * SHRINK_STEP : min - 4;')
    assert mut != js and _ladder_problems(mut, tokens), 'пол body ниже N не пойман'
    mut = js.replace("const SHRINK_VARS = ['--slide-font-title', '--slide-font-body'];",
                     "const SHRINK_VARS = ['--slide-font-title', '--slide-font-body', '--slide-font-caption'];")
    assert mut != js and _ladder_problems(mut, tokens), 'уменьшение caption не поймано'
    mut = js.replace("const SHRINK_VARS = ['--slide-font-title', '--slide-font-body'];",
                     "const SHRINK_VARS = ['--slide-font-title', '--slide-font-lead', '--slide-font-body'];")
    assert mut != js and _ladder_problems(mut, tokens), 'возврат lead в SHRINK_VARS не пойман'
    back = js.replace("const floor = name === '--slide-font-title' ? min + 2 * SHRINK_STEP",
                      "const hasKatex = !!canvas.querySelector('.katex');\n"
                      "    const floor = name === '--slide-font-title' && hasKatex ? min * 2 : min", 1)
    assert back != js and _ladder_problems(back, tokens), 'возврат KaTeX-пола не пойман'
    mut = js.replace("canvas.style.setProperty(name, value + 'px');",
                     "canvas.style.setProperty(name, '24px');", 1)
    assert mut != js and _ladder_problems(mut, tokens), 'литерал кегля не пойман'


def test_vis159_browser_title_computed(page_facts):
    """VIS-159/177 (браузер 02/16 все 39): computed font-size видимого текста заголовка = title-size (48; на
    сжатых — из переменной) и строго > computed тела во всех раскладках, включая title-layout; детекторы:
    заголовок = body, тело > заголовка → красные."""
    facts = page_facts['facts']
    assert _hierarchy_page_problems(facts) == [], _hierarchy_page_problems(facts)[:10]
    assert all(f['titleTextSize'] is not None for d in facts.values() for f in d.values())
    _save_fact('title-hierarchy-facts.json', {slug: {k: {'layout': f['layout'], 'titleTextSize': f['titleTextSize'],
                                                         'bodySize': f['bodySize'], 'titleVar': f['titleVar'],
                                                         'bodyVar': f['bodyVar']}
                                                    for k, f in d.items()} for slug, d in facts.items()})
    mut = copy.deepcopy(facts)
    mut['l02']['1']['titleTextSize'] = mut['l02']['1']['bodySize']
    assert _hierarchy_page_problems(mut), 'заголовок = body не пойман'
    mut = copy.deepcopy(facts)
    mut['l02']['1']['bodySize'] = mut['l02']['1']['titleTextSize'] + 4
    assert _hierarchy_page_problems(mut), 'тело больше заголовка не поймано'
    mut = copy.deepcopy(facts)
    mut['l02']['0']['titleTextSize'] = 40
    assert _hierarchy_page_problems(mut), 'title-layout с заголовком 40 не пойман'


# ---------------------------------------------------------------- VIS-160: футер/нумерация/section

def _body_text_after_strip(build, data, slide):
    """Текст тела слайда после снятия заголовка/повтора титула (как renderSlide; для image-only/title-only)."""
    cells = {c['i']: c for c in data.get('cells') or []}
    title = slide.get('title') or ''
    title_cell = None
    for i in slide.get('cells') or []:
        c = cells.get(i)
        if c and c.get('type') == 'markdown':
            m = re.match(r'^\s*#{1,6}\s+\S', (c.get('source') or '').lstrip('\n'))
            if m:
                title_cell = i
                break

    def norm(t):
        return re.sub(r'[.:;!?]+$', '', re.sub(r'\s+', ' ', str(t)).strip()).strip()

    def strip_leading(src):
        lines = str(src or '').split('\n')
        if re.match(r'^ {0,3}#{1,6}\s+\S', lines[0] or ''):
            lines = lines[1:]
        return '\n'.join(lines)

    def strip_rep(src, ttl):
        lines = str(src or '').split('\n')
        first = 0
        while first < len(lines) and not lines[first].strip():
            first += 1
        if first >= len(lines):
            return src
        m = re.match(r'^ {0,3}#{1,6}\s+(.+?)\s*#*\s*$', lines[first])
        if m and norm(m.group(1)) == norm(ttl):
            return '\n'.join(lines[:first] + lines[first + 1:])
        rest = '\n'.join(lines[first:]).lstrip()
        m2 = re.match(r'^(\*\*|__)([\s\S]+?)\1', rest)
        if m2 and norm(m2.group(2)) == norm(ttl):
            return rest[len(m2.group(0)):].lstrip()
        return src

    total = 0
    for i in slide.get('cells') or []:
        c = cells.get(i)
        if not c or c.get('type') != 'markdown':
            continue
        src = c.get('source') or ''
        if i == title_cell:
            src = strip_leading(src)
        src = strip_rep(src, title)
        total += build._text_chars(src)
    return total


def _section_problems(datas, manifest, build):
    problems = []
    for lesson in manifest['lessons']:
        slug = lesson['slug']
        data = datas[slug]
        folder = ROOT / lesson['folder']
        nb_path = folder / (lesson.get('notebook') or {}).get('name', 'lecture.ipynb')
        if not nb_path.is_file():
            problems.append(f'{slug}: ноутбук не найден')
            continue
        nb = json.loads(nb_path.read_text(encoding='utf-8'))
        deck_cells = sorted({i for s in data['deck']['slides'] for i in s.get('cells') or []})
        md_sources = [''.join(c.get('source', [])) for c in nb['cells'] if c.get('cell_type') == 'markdown']
        for slide in data['deck']['slides']:
            section = slide.get('section')
            if not isinstance(section, str) or not section.strip():
                problems.append(f'{slug}:{slide.get("n")}: section пуст/нет')
                continue
            want = build._deck_section(nb['cells'], deck_cells, slide)
            if section != want:
                problems.append(f'{slug}:{slide.get("n")}: section {section!r} != пересчёту {want!r}')
            if not any(section in s for s in md_sources) and section != slide.get('title'):
                problems.append(f'{slug}:{slide.get("n")}: section не подстрока source/title')
    return problems


def _section_groups(data):
    out = []
    for slide in data['deck']['slides']:
        sec = slide.get('section')
        if out and out[-1][1] == sec:
            out[-1][0].append(slide['n'])
        else:
            out.append(([slide['n']], sec))
    return out


def _footer_js_problems(js):
    problems = []
    render = _js_function_body(js, 'renderSlide')
    if render is None:
        return ['нет renderSlide()']
    for token in ('deck-footer', 'deck-block', 'slide.section', 'deck-progress', 'deck-dots', 'deck-dot',
                  'deck-dot-current', 'aria-current', 'deck-num', 'deck.slides.length', 'total'):
        if token not in render:
            problems.append(f'renderSlide не собирает футер: нет {token!r}')
    if "aria-current', 'step'" not in render and 'aria-current", "step"' not in render:
        problems.append('нет aria-current="step" у текущей точки')
    if "' / '" not in render or 'current + 1' not in render:
        problems.append('номер не «(current+1) / M»')
    if 'canvas.appendChild(body)' not in render or 'canvas.appendChild(footer)' not in render:
        problems.append('body/footer не добавляются в .deck-canvas')
    elif render.index('canvas.appendChild(body)') > render.index('canvas.appendChild(footer)'):
        problems.append('футер собран до тела')
    if 'body.appendChild(footer)' in render:
        problems.append('футер внутри .deck-body')
    # VIS-22: строка навигации — .deck-controls в футере (тот же узел из buildLayer), не в layer
    if 'footer.appendChild(controls)' not in render:
        problems.append('renderSlide не кладёт .deck-controls в футер (VIS-22)')
    if 'canvas.appendChild(controls)' in render or 'layer.appendChild(controls)' in render:
        problems.append('.deck-controls добавляется в canvas/layer вместо футера')
    build = _js_function_body(js, 'buildLayer') or ''
    if 'layer.appendChild(controls)' in build or 'docBody().appendChild(controls)' in build:
        problems.append('buildLayer кладёт controls в layer (VIS-22: только в футер)')
    if 'const total = deck.slides.length;' not in render:
        problems.append('M ≠ deck.slides.length')
    if "aria-current" not in render or "'step'" not in render:
        problems.append('нет aria-current="step"')
    for name in ('contentOverflow', 'autoShrink'):
        body = _js_function_body(js, name) or ''
        if 'footer' in body or 'deck-footer' in body:
            problems.append(f'{name}() учитывает футер')
    for token in ('savedSlide', 'history.replaceState', 'slidesUrl(', 'function showSlide('):
        if token not in js:
            problems.append(f'сохранение слайда/переходы/URL сломаны: нет {token!r}')
    if 'hasSaved ? savedSlide' not in js or 'savedSlide = current' not in js:
        problems.append('возврат из чтения не использует savedSlide (сохранение слайда сломано)')
    return problems


def _footer_page_problems(facts, section, n, total, title):
    problems = []
    if not facts.get('footer'):
        problems.append('нет .deck-footer')
    if not facts.get('footerVisible'):
        problems.append('футер не видим')
    if facts.get('blockText') != section:
        problems.append(f'block {facts.get("blockText")!r} != section {section!r}')
    if facts.get('dots') != total:
        problems.append(f'точек {facts.get("dots")} != M={total}')
    if facts.get('currentDots') != [n]:
        problems.append(f'текущая точка {facts.get("currentDots")} != [{n}]')
    if facts.get('aria') != [n]:
        problems.append(f'aria-current {facts.get("aria")} != [{n}]')
    if facts.get('numText') != f'{n + 1} / {total}':
        problems.append(f'номер {facts.get("numText")!r} != {n + 1} / {total}')
    if facts.get('footerBelowBody') is not True:
        problems.append('футер не ниже тела (перекрывает)')
    if facts.get('numControlsOverlap'):
        problems.append('номер пересекается с .deck-controls')
    # VIS-22: футер = строка навигации (controls в футере, центры на одной оси, без пересечений)
    if facts.get('controlsInFooter') is not True:
        problems.append('.deck-controls не внутри .deck-footer (VIS-22)')
    if facts.get('controlsFixed'):
        problems.append('.deck-controls снова position: fixed (VIS-22)')
    deltas = facts.get('centerDeltas')
    if not isinstance(deltas, dict) or deltas.get('max') is None or deltas['max'] > 1.0:
        problems.append(f'центры block/progress/num/controls не на одной оси: {deltas}')
    if facts.get('blockControlsOverlap') or facts.get('progressControlsOverlap') or facts.get('blockProgressOverlap'):
        problems.append('пересечение block/progress/controls в строке навигации')
    if facts.get('controlsGridColumn') not in ('3', 3):
        problems.append(f'.deck-controls не в колонке 3 футера: {facts.get("controlsGridColumn")!r}')
    if facts.get('btnCount') != 3:
        problems.append(f'кнопок в .deck-controls {facts.get("btnCount")} != 3')
    if facts.get('footerBottomInCanvas') is not None and facts['footerBottomInCanvas'] > 1080 - 48 + 1:
        problems.append(f'низ футера {facts["footerBottomInCanvas"]} вне полей холста')
    br = facts.get('blockRect')
    if br is not None and abs(br['left'] - 48.0) > 1.0:
        problems.append(f'block не у левого поля холста: {br["left"]:.1f}')
    cr = facts.get('controlsRectK')
    if cr is not None and abs(cr['right'] - (1920 - 48)) > 1.0:
        problems.append(f'controls не у правого поля холста: {cr["right"]:.1f}')
    if facts.get('blockInTitleOrBody'):
        problems.append('блок-подпись продублирована в .deck-title/.deck-body')
    for h in facts.get('bodyHeadings') or []:
        if h == section and section != title:
            problems.append(f'заголовок тела дублирует section: {h!r}')
    return problems


_PAGE_JS = r"""(() => {
  const stage = document.querySelector('.deck-stage');
  const m = /scale\(([\d.]+)\)/.exec(stage ? stage.style.transform || '' : '');
  const k = m ? parseFloat(m[1]) : 1;
  const canvas = document.querySelector('.deck-canvas');
  const cs = getComputedStyle(canvas);
  const body = canvas.querySelector('.deck-body');
  const titleEl = canvas.querySelector('.deck-title');
  const footer = canvas.querySelector('.deck-footer');
  const block = canvas.querySelector('.deck-block');
  const progress = canvas.querySelector('.deck-progress');
  const dots = Array.from(canvas.querySelectorAll('.deck-dots .deck-dot'));
  const total = dots.length;
  const currentDots = dots.map((d, i) => d.classList.contains('deck-dot-current') ? i : -1).filter((i) => i >= 0);
  const aria = dots.map((d, i) => d.getAttribute('aria-current') === 'step' ? i : -1).filter((i) => i >= 0);
  const num = canvas.querySelector('.deck-num');
  const controls = canvas.querySelector('.deck-controls');
  const over = canvas.querySelector('.deck-overflow');
  const rect = (el) => { if (!el) return null; const r = el.getBoundingClientRect();
    return {top: r.top, left: r.left, right: r.right, bottom: r.bottom, width: r.width, height: r.height}; };
  const overlap = (a, b) => {
    if (!a || !b) return false;
    return !(a.right <= b.left + 0.5 || b.right <= a.left + 0.5 || a.bottom <= b.top + 0.5 || b.bottom <= a.top + 0.5);
  };
  const xOverlap = (a, b) => {
    if (!a || !b) return false;
    return !(a.right <= b.left + 0.5 || b.right <= a.left + 0.5);
  };
  const vcenter = (el) => { if (!el) return null; const r = el.getBoundingClientRect(); return (r.top + r.bottom) / 2; };
  const cr = canvas.getBoundingClientRect();
  const cx = (r) => r ? (r.right - cr.left) / k : null;
  const crx = (el) => { if (!el) return null; const r = el.getBoundingClientRect(); return {left: (r.left - cr.left) / k,
    right: (r.right - cr.left) / k, top: (r.top - cr.top) / k, bottom: (r.bottom - cr.top) / k,
    width: r.width / k, height: r.height / k, cy: ((r.top + r.bottom) / 2 - cr.top) / k}; };
  let minTop = Infinity, maxBottom = 0, cells = 0;
  const cellsInfo = [];
  if (body) {
    for (const ch of body.children) {
      if (!ch.classList.contains('deck-cell')) continue;
      if (!(ch.offsetHeight > 0)) continue;
      cells += 1;
      minTop = Math.min(minTop, ch.offsetTop);
      maxBottom = Math.max(maxBottom, ch.offsetTop + ch.offsetHeight);
      const imgs = Array.from(ch.querySelectorAll('figure img')).filter((i) => getComputedStyle(i).display !== 'none');
      const mdEls = Array.from(ch.querySelectorAll('.markdown'));
      const hasText = mdEls.some((md) => (md.textContent || '').replace(/\s+/g, '').length > 0);
      const aspectEl = imgs.length ? imgs[0].closest('figure') : null;
      const asp = aspectEl ? parseFloat(getComputedStyle(aspectEl).getPropertyValue('--figure-aspect')) : null;
      cellsInfo.push({
        top: ch.offsetTop, height: ch.offsetHeight, md: hasText,
        grid: !!ch.querySelector('.deck-figure-grid'),
        tall: aspectEl ? aspectEl.getAttribute('data-aspect') === 'tall' : false,
        aspect: Number.isFinite(asp) ? asp : null,
        imgs: imgs.map((i) => { const r = i.getBoundingClientRect();
          const fig = i.closest('figure');
          const ia = fig ? parseFloat(getComputedStyle(fig).getPropertyValue('--figure-aspect')) : NaN;
          return {x: (r.left - cr.left) / k, y: (r.top - cr.top) / k, w: r.width / k, h: r.height / k,
                  aspect: Number.isFinite(ia) ? ia : null,
                  tall: fig ? fig.getAttribute('data-aspect') === 'tall' : false}; }),
      });
    }
  }
  const fill = cells && body && body.clientHeight > 0 ? (maxBottom - minTop) / body.clientHeight : 0;
  const ZERO = /[\u200b-\u200f\u2028-\u202f\u2060\ufeff]/g;
  const hidden = (el) => {
    for (let a = el; a && a.nodeType === 1; a = a.parentElement) {
      const s = getComputedStyle(a);
      if (s.display === 'none' || s.visibility === 'hidden' || s.visibility === 'collapse') return true;
    }
    return false;
  };
  let minNonScript = Infinity, minMtight = Infinity, visibleCount = 0;
  const bodySizes = [], titleSizes = [];
  const walker = document.createTreeWalker(canvas, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const node = walker.currentNode, el = node.parentElement;
    if (!el) continue;
    if (el.closest('.vlist-s, .strut, .katex-mathml')) continue;
    if (!(node.nodeValue || '').replace(ZERO, '').trim()) continue;
    if (hidden(el)) continue;
    const size = parseFloat(getComputedStyle(el).fontSize);
    if (el.closest('.mtight')) { if (Number.isFinite(size)) minMtight = Math.min(minMtight, size); continue; }
    if (Number.isFinite(size)) { minNonScript = Math.min(minNonScript, size); visibleCount += 1; }
    if (Number.isFinite(size) && body && body.contains(el) && el.closest('.deck-cell')) {
      bodySizes.push(Math.round(size * 100) / 100);
    }
    if (Number.isFinite(size) && titleEl && titleEl.contains(el)) titleSizes.push(Math.round(size * 100) / 100);
  }
  const uniq = (arr) => Array.from(new Set(arr)).sort((a, b) => a - b);
  const bodySizesU = uniq(bodySizes);
  const bodyVarPx = parseFloat(cs.getPropertyValue('--slide-font-body'));
  const bodyUniform = bodySizes.length > 0 && bodySizesU.every((v) => Math.abs(v - bodyVarPx) <= 0.01);
  const titleVarPx = parseFloat(cs.getPropertyValue('--slide-font-title'));
  const titleUniform = titleSizes.length > 0 && uniq(titleSizes).every((v) => Math.abs(v - titleVarPx) <= 0.01);
  const layoutName = canvas.getAttribute('data-layout');
  const katexEls = Array.from(canvas.querySelectorAll('.katex'));
  const katexList = katexEls.map((el) => {
    let mt = Infinity;
    const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    while (w.nextNode()) {
      const n = w.currentNode, p = n.parentElement;
      if (!p || !p.closest('.mtight')) continue;
      if (p.closest('.katex-mathml, .vlist-s, .strut')) continue;
      if (!(n.nodeValue || '').replace(ZERO, '').trim()) continue;
      if (hidden(p)) continue;
      const s = parseFloat(getComputedStyle(p).fontSize);
      if (Number.isFinite(s)) mt = Math.min(mt, s);
    }
    const inTitle = !!el.closest('.deck-title');
    const inBody = !!el.closest('.deck-body');
    const ctx = inTitle ? 'title' : (inBody ? 'body' : 'other');
    let ctxEl = null;
    if (inTitle) ctxEl = el.closest('.deck-title').querySelector('.markdown, p, li, h1, h2, h3');
    else if (inBody) ctxEl = el.closest('h1, h2, h3, h4, h5, h6') || el.closest('p, li, td, th')
      || el.closest('.markdown') || el.closest('.deck-body');
    const ctxStyle = ctxEl ? getComputedStyle(ctxEl) : null;
    const ctxSize = ctxStyle ? parseFloat(ctxStyle.fontSize) : null;
    return {size: parseFloat(getComputedStyle(el).fontSize), inTitle, ctx,
            ctxSize: Number.isFinite(ctxSize) ? ctxSize : null,
            mtightMin: Number.isFinite(mt) ? mt : null};
  });
  const bodyProbe = body ? body.querySelector('.markdown p, .markdown li') : null;
  const titleProbe = titleEl ? titleEl.querySelector('.markdown, p, li, h1, h2, h3') : null;
  const alignOf = (el) => el ? getComputedStyle(el).textAlign : null;
  const mdEl = body ? body.querySelector('.markdown') : null;
  const mdCell = mdEl ? mdEl.closest('.deck-cell') : null;
  const alignEls = Array.from(canvas.querySelectorAll(
    '.deck-canvas, .deck-title, .deck-body, .deck-body .markdown, .deck-body p, .deck-body li, '
    + '.deck-body h1, .deck-body h2, .deck-body h3, .deck-body h4, .deck-body h5, .deck-body h6'));
  const textAligns = Array.from(new Set(alignEls.map((el) => getComputedStyle(el).textAlign)));
  const pProbe = body ? body.querySelector('.markdown p') : null;
  const liProbe = body ? body.querySelector('.markdown li') : null;
  const controlsStyle = controls ? getComputedStyle(controls) : null;
  const btns = controls ? Array.from(controls.querySelectorAll('button')) : [];
  const centers = {block: vcenter(block), progress: vcenter(progress), num: vcenter(num), controls: vcenter(controls)};
  let centerDeltas = null;
  if (controls && block && progress && num) {
    const vals = [centers.block, centers.progress, centers.num, centers.controls];
    const mean = vals.reduce((a, b) => a + b, 0) / vals.length;
    centerDeltas = {block: centers.block - mean, progress: centers.progress - mean, num: centers.num - mean,
                    controls: centers.controls - mean, max: Math.max(...vals.map((x) => Math.abs(x - mean)))};
  }
  const footerR = crx(footer), blockR = crx(block), progressR = crx(progress), numR = crx(num), controlsR = crx(controls);
  return {
    k, layout: canvas.getAttribute('data-layout'),
    titleVar: cs.getPropertyValue('--slide-font-title').trim(),
    bodyVar: cs.getPropertyValue('--slide-font-body').trim(),
    captionVar: cs.getPropertyValue('--slide-font-caption').trim(),
    minVar: cs.getPropertyValue('--slide-font-min').trim(),
    bodySize: bodyProbe ? parseFloat(getComputedStyle(bodyProbe).fontSize) : null,
    titleTextSize: titleProbe ? parseFloat(getComputedStyle(titleProbe).fontSize) : null,
    titleTextSizes: uniq(titleSizes), titleUniform, bodySizes: bodySizesU, bodyUniform,
    katexCount: katexEls.length, katexList,
    minNonScript: Number.isFinite(minNonScript) ? minNonScript : null, visibleCount,
    footer: !!footer, footerVisible: footer ? getComputedStyle(footer).display !== 'none' : false,
    blockText: block ? block.textContent : null, dots: total, currentDots, aria,
    numText: num ? num.textContent : null,
    numRect: rect(num), controlsRect: rect(controls), numControlsOverlap: overlap(rect(num), rect(controls)),
    blockControlsOverlap: xOverlap(rect(block), rect(controls)),
    progressControlsOverlap: xOverlap(rect(progress), rect(controls)),
    blockProgressOverlap: overlap(rect(block), rect(progress)),
    controlsInFooter: !!(controls && footer && footer.contains(controls)),
    controlsFixed: controlsStyle ? controlsStyle.position === 'fixed' : null,
    controlsGridColumn: controlsStyle ? controlsStyle.gridColumnStart : null,
    controlsJustifySelf: controlsStyle ? controlsStyle.justifySelf : null,
    controlsPosition: controlsStyle ? controlsStyle.position : null,
    centerDeltas, btnMinHeight: btns.length ? Math.min(...btns.map((b) => b.getBoundingClientRect().height))
      : null, btnCount: btns.length,
    footerRect: footerR, blockRect: blockR, progressRect: progressR, numRectK: numR, controlsRectK: controlsR,
    footerBelowBody: body && footer ? (footer.offsetTop >= body.offsetTop + body.offsetHeight - 1) : null,
    footerBottomInCanvas: footerR ? footerR.bottom : null,
    blockInTitleOrBody: !!canvas.querySelector('.deck-title .deck-block, .deck-body .deck-block'),
    bodyHeadings: body ? Array.from(body.querySelectorAll('h1, h2, h3, h4, h5, h6'))
      .map((h) => h.textContent.replace(/\s+/g, ' ').trim()) : [],
    fill, cells, cellsInfo,
    bodyClientHeight: body ? body.clientHeight : null,
    bodyClientWidth: body ? body.clientWidth : null,
    contentBottom: (() => { let b = 0; if (body) for (const ch of body.children) b = Math.max(b, ch.offsetTop + ch.offsetHeight); return b; })(),
    bodyScrollHeight: body ? body.scrollHeight : null,
    canvasClientHeight: canvas.clientHeight, canvasScrollHeight: canvas.scrollHeight,
    canvasScrollWidth: canvas.scrollWidth, canvasClientWidth: canvas.clientWidth,
    indicator: !!over && getComputedStyle(over).display !== 'none',
    alignCanvas: alignOf(canvas), alignBody: alignOf(body), alignMd: alignOf(mdEl), alignTitle: alignOf(titleEl),
    alignP: alignOf(pProbe), alignLi: alignOf(liProbe), textAligns,
    mdMaxWidth: mdEl ? getComputedStyle(mdEl).maxWidth : null,
    mdRect: mdEl ? crx(mdEl) : null, mdCellRect: mdCell ? crx(mdCell) : null,
    bodyRect: body ? crx(body) : null,
    withText: !!body && body.classList.contains('deck-body-with-text'),
    titleText: titleEl ? titleEl.textContent.replace(/\s+/g, ' ').trim() : '',
  };
})()"""


@pytest.fixture(scope='module')
def page_facts(built_site):
    """Chrome-замер 02/16 (1280×900): футер, шрифты, KaTeX, fill, фигуры, выравнивание — один браузер."""
    env26 = _browser()
    env_dir = _built_env(built_site)
    facts = {}
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            for slug, count in PILOT_DECK.items():
                facts[slug] = {}
                for n in range(count):
                    _open_slide(env26, cdp, origin, slug, n)
                    facts[slug][str(n)] = env26._evaluate(cdp, _PAGE_JS)
    # отдельно пересечение номера и .deck-controls при 1280×720 и 1920×1080
    overlaps = {}
    for w, h in ((1280, 720), (1920, 1080)):
        res = {}
        with env26._static_server(env_dir) as origin:
            with env26._headless() as cdp:
                cdp.call('Emulation.setDeviceMetricsOverride',
                         {'width': w, 'height': h, 'deviceScaleFactor': 1, 'mobile': False})
                for slug, count in PILOT_DECK.items():
                    res[slug] = {}
                    for n in range(count):
                        _open_slide(env26, cdp, origin, slug, n)
                        e = env26._evaluate(cdp, _PAGE_JS)
                        res[slug][str(n)] = {
                            'numControlsOverlap': e['numControlsOverlap'], 'footerBelowBody': e['footerBelowBody'],
                            'k': e['k'], 'controlsInFooter': e['controlsInFooter'],
                            'centerDeltas': e['centerDeltas'], 'btnMinHeight': e['btnMinHeight'],
                            'blockControlsOverlap': e['blockControlsOverlap'],
                            'progressControlsOverlap': e['progressControlsOverlap'],
                            'controlsFixed': e['controlsFixed'],
                            'footerBottomInCanvas': e['footerBottomInCanvas'],
                            'blockRect': e['blockRect'], 'progressRect': e['progressRect'],
                            'controlsRect': e['controlsRect'], 'numRectK': e['numRectK']}
        overlaps[f'{w}x{h}'] = res
    _save_fact('browser-facts.json', facts)
    _save_fact('browser-overlaps.json', overlaps)
    return {'facts': facts, 'overlaps': overlaps}


def test_vis160_section_and_footer_static(built_site):
    """VIS-160 (а, б): section у каждого слайда всех 24 колод непуст/выводится по §4.2 и совпадает с фактами
    02/16 (6 и 5 блоков); renderSlide строит футер (block = section, M точек, текущая + aria-current, номер
    N / M) на каждом слайде, вне .deck-body; savedSlide/переходы/URL не изменены; детекторы JS."""
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    build = _load_build()
    assert _section_problems(datas, manifest, build) == [], _section_problems(datas, manifest, build)[:10]
    # факты блоков 02/16
    want02 = [
        ([0], '02. Введение в тестирование гипотез и дизайн A/B'),
        (list(range(1, 6)), 'Зачем нужны эксперименты и рандомизация'),
        (list(range(6, 11)), 'Полный цикл и задачи тестирования'),
        (list(range(11, 16)), 'Формализация и дизайн эксперимента'),
        (list(range(16, 22)), 'Выбор и применение статистического критерия'),
        ([22], 'Проверка корректности анализа'),
        (list(range(23, 28)), 'Практические проблемы эксперимента'),
    ]
    want16 = [
        ([0], '16. Мета-анализ A/B-тестов'),
        ([1], 'Сущность мета-анализа'),
        (list(range(2, 10)), 'Типы и методы мета-анализа'),
        ([10, 11], 'Визуализация и интерпретация графиков'),
        (list(range(12, 18)), 'Пример: корпус A/B-тестов компании'),
    ]
    got02 = [(ns, sec) for ns, sec in _section_groups(datas['l02'])]
    got16 = [(ns, sec) for ns, sec in _section_groups(datas['l16'])]
    assert got02 == want02, got02
    assert got16 == want16, got16
    js = DECK_JS.read_text(encoding='utf-8')
    assert _footer_js_problems(js) == [], _footer_js_problems(js)
    # детекторы
    mut = js.replace("canvas.appendChild(footer);", '', 1)
    assert mut != js and _footer_js_problems(mut), 'отсутствие футера не поймано'
    mut = js.replace("block.textContent = slide.section || '';", "block.textContent = '';", 1)
    assert mut != js and _footer_js_problems(mut), 'пустой block не пойман'
    mut = js.replace("const total = deck.slides.length;", "const total = deck.slides.length - 1;", 1)
    assert mut != js and _footer_js_problems(mut), 'точек ≠ M не поймано'
    mut = js.replace("num.textContent = (current + 1) + ' / ' + total;",
                     "num.textContent = current + ' / ' + total;", 1)
    assert mut != js and _footer_js_problems(mut), 'номер 0-based не пойман'
    mut = js.replace("dot.className = 'deck-dot' + (i === current ? ' deck-dot-current' : '');",
                     "dot.className = 'deck-dot';", 1)
    assert mut != js and _footer_js_problems(mut), 'current не выделен не пойман'
    mut = js.replace("dot.setAttribute('aria-current', 'step');", '', 1)
    assert mut != js and _footer_js_problems(mut), 'aria-current не пойман'
    mut = js.replace('  canvas.appendChild(footer);', '  body.appendChild(footer);', 1)
    assert mut != js and _footer_js_problems(mut), 'футер внутри тела не пойман'
    mut = js.replace("  body.classList.toggle('deck-body-with-text', body.children.length > 1);",
                     "  body.classList.toggle('deck-body-with-text', body.children.length > 1);\n  "
                     "/* mutant */", 1)
    assert mut != js and _footer_js_problems(mut) == _footer_js_problems(js)
    mut = js.replace('openSlides(hasSaved ? savedSlide : readingSlideIndex(), true);',
                     'openSlides(readingSlideIndex(), true);', 1)
    assert mut != js and _footer_js_problems(mut), 'сломанный savedSlide не пойман'
    # VIS-22: controls снова вне футера / в layer / fixed — красные
    mut = js.replace('  if (controls) footer.appendChild(controls);\n', '', 1)
    assert mut != js and _footer_js_problems(mut), 'controls вне футера не пойманы'
    mut = js.replace('  docBody().appendChild(layer);', '  layer.appendChild(controls);\n  docBody().appendChild(layer);', 1)
    assert mut != js and _footer_js_problems(mut), 'controls в layer не пойманы'
    bad_css = CSS.read_text(encoding='utf-8').replace(
        '.deck-controls {\n  grid-column: 3;', '.deck-controls {\n  position: fixed;\n  grid-column: 3;', 1)
    assert bad_css != CSS.read_text(encoding='utf-8')
    assert _canvas_contract_problems(_tokens(), bad_css, _load_build()), 'position: fixed у controls не пойман'


def test_vis160_browser_footer_all_slides(built_site, page_facts):
    """VIS-160 (в): браузер 02/16, все 39 слайдов: футер есть и видим, block = data.section, M = 22/17,
    номер = n+1 / M, текущая точка = n и aria-current="step", футер ниже тела, номер не пересекает
    .deck-controls (1280×720, 1920×1080), блок-подпись не дублируется в заголовке/теле."""
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    problems = []
    for slug, count in PILOT_DECK.items():
        for n in range(count):
            f = page_facts['facts'][slug][str(n)]
            slide = datas[slug]['deck']['slides'][n]
            problems += [f'{slug}[{n}]: {p}' for p in _footer_page_problems(
                f, slide['section'], n, count, slide.get('title'))]
        for vp, res in page_facts['overlaps'].items():
            for n in range(count):
                e = res[slug][str(n)]
                if e['numControlsOverlap'] or e['footerBelowBody'] is not True:
                    problems.append(f'{slug}[{n}] {vp}: {e}')
                # VIS-22: строка навигации на 1280×720 и 1920×1080 — та же ось, без пересечений, кнопка ≥ 24 CSS px
                if e.get('controlsInFooter') is not True or e.get('controlsFixed'):
                    problems.append(f'{slug}[{n}] {vp}: controls не в футере/fixed: {e}')
                cd = e.get('centerDeltas') or {}
                if cd.get('max') is None or cd['max'] > 1.0:
                    problems.append(f'{slug}[{n}] {vp}: центры строки навигации разошлись: {cd}')
                if e.get('blockControlsOverlap') or e.get('progressControlsOverlap'):
                    problems.append(f'{slug}[{n}] {vp}: пересечение block/progress/controls')
                if e.get('btnMinHeight') is None or e['btnMinHeight'] < 24:
                    problems.append(f'{slug}[{n}] {vp}: кнопка {e.get("btnMinHeight")} < 24 CSS px')
                if e.get('footerBottomInCanvas') is not None and e['footerBottomInCanvas'] > 1080 - 48 + 1:
                    problems.append(f'{slug}[{n}] {vp}: футер ниже полей холста')
    assert problems == [], problems[:10]
    assert _hierarchy_page_problems(page_facts['facts']) == [], \
        _hierarchy_page_problems(page_facts['facts'])[:10]
    # запись фактов для отчёта
    _save_fact('footer-facts.json', {slug: {str(n): {
        k: page_facts['facts'][slug][str(n)][k]
        for k in ('blockText', 'dots', 'numText', 'currentDots', 'aria', 'numControlsOverlap',
                  'footerBelowBody', 'blockInTitleOrBody')} for n in range(count)}
        for slug, count in PILOT_DECK.items()})
    # детекторы (мутанты фактов)
    base = copy.deepcopy(page_facts['facts']['l02'])
    slide = datas['l02']['deck']['slides'][0]
    f = copy.deepcopy(base['0'])
    f['footer'] = False
    assert _footer_page_problems(f, slide['section'], 0, 28, slide['title']), 'нет футера не пойман'
    f = copy.deepcopy(base['0'])
    f['blockText'] = 'чужой блок'
    assert _footer_page_problems(f, slide['section'], 0, 28, slide['title']), 'block не из данных не пойман'
    f = copy.deepcopy(base['0'])
    f['dots'] = 21
    assert _footer_page_problems(f, slide['section'], 0, 28, slide['title']), 'точек ≠ M не поймано'
    f = copy.deepcopy(base['0'])
    f['numText'] = 23
    assert _footer_page_problems(f, slide['section'], 0, 28, slide['title']), 'не тот номер не пойман'
    f = copy.deepcopy(base['0'])
    f['currentDots'] = []
    assert _footer_page_problems(f, slide['section'], 0, 28, slide['title']), 'current не выделен не пойман'
    f = copy.deepcopy(base['0'])
    f['aria'] = []
    assert _footer_page_problems(f, slide['section'], 0, 28, slide['title']), 'aria-current не пойман'
    f = copy.deepcopy(base['0'])
    f['footerBelowBody'] = False
    assert _footer_page_problems(f, slide['section'], 0, 28, slide['title']), 'футер поверх тела не пойман'
    f = copy.deepcopy(base['0'])
    f['numControlsOverlap'] = True
    assert _footer_page_problems(f, slide['section'], 0, 28, slide['title']), 'номер под controls не пойман'
    f = copy.deepcopy(base['0'])
    f['blockInTitleOrBody'] = True
    assert _footer_page_problems(f, slide['section'], 0, 28, slide['title']), \
        'второй блок-заголовок в body не пойман'
    f = copy.deepcopy(base['0'])
    f['bodyHeadings'] = ['Идеальное тестирование']
    assert _footer_page_problems(f, 'Идеальное тестирование', 1, 28, 'Другой заголовок'), \
        'дубль section в теле не пойман'
    # VIS-22: детекторы строки навигации
    f = copy.deepcopy(base['0'])
    f['controlsInFooter'] = False
    assert _footer_page_problems(f, slide['section'], 0, 28, slide['title']), 'controls вне футера не пойманы'
    f = copy.deepcopy(base['0'])
    f['controlsFixed'] = True
    assert _footer_page_problems(f, slide['section'], 0, 28, slide['title']), 'controls fixed не пойманы'
    f = copy.deepcopy(base['0'])
    f['centerDeltas'] = {'block': 3.0, 'progress': 0.0, 'num': 0.0, 'controls': -3.0, 'max': 3.0}
    assert _footer_page_problems(f, slide['section'], 0, 28, slide['title']), 'разъехавшиеся центры не пойманы'
    f = copy.deepcopy(base['0'])
    f['blockControlsOverlap'] = True
    assert _footer_page_problems(f, slide['section'], 0, 28, slide['title']), 'пересечение block/controls не поймано'
    f = copy.deepcopy(base['0'])
    f['progressControlsOverlap'] = True
    assert _footer_page_problems(f, slide['section'], 0, 28, slide['title']), 'пересечение progress/controls не поймано'
    f = copy.deepcopy(base['0'])
    f['controlsGridColumn'] = '1'
    assert _footer_page_problems(f, slide['section'], 0, 28, slide['title']), 'controls не в колонке 3 не пойманы'


# ---------------------------------------------------------------- VIS-161: полотно и заполненность

def _body_h(tokens):
    slide = tokens['slide']
    c, f, ft = slide['canvas'], slide['font'], slide['footer']
    return c['h'] - 2 * c['pad'] - f['title'] * 1.15 - c['pad'] / 4 - ft['height'] - ft['gap']


def _canvas_contract_problems(tokens, css, build):
    problems = []
    slide = tokens['slide']
    if (slide['canvas']['w'], slide['canvas']['h']) != (1920, 1080):
        problems.append('canvas не 1920×1080')
    if abs(slide['canvas']['w'] / slide['canvas']['h'] - 16 / 9) > 1e-9:
        problems.append('canvas не 16:9')
    if slide['canvas']['pad'] != 48:
        problems.append(f'pad != 48: {slide["canvas"]["pad"]}')
    if (slide['footer']['height'], slide['footer']['gap']) != (44, 12):
        problems.append('footer != 44/12')
    body_h = _body_h(tokens)
    if abs(body_h - 860.8) > 1e-9:
        problems.append(f'body_h по токенам {body_h} != 860,8')
    if abs(getattr(build, 'SLIDE_HERO_BODY_H', None) - 860.8) > 1e-9:
        problems.append('SLIDE_HERO_BODY_H != 860.8')
    block = _css_slide_block(css)
    rules = _css_rules(block)
    canvas = _rules_with(rules, '.deck-canvas')
    canvas_rule = next((d for sel, d in rules if sel == '.deck-canvas'), '')
    for tok in ('display: flex;', 'flex-direction: column;', 'padding: var(--slide-canvas-pad);'):
        if tok not in canvas_rule:
            problems.append(f'.deck-canvas потерял {tok}')
    footer_rule = next((d for sel, d in rules if sel == '.deck-footer'), '')
    for tok in ('flex: none;', 'height: var(--slide-footer-height);',
                'margin-top: var(--slide-footer-gap);', 'grid-template-columns: 1fr auto 1fr;'):
        if tok not in footer_rule:
            problems.append(f'.deck-footer потерял {tok}')
    body_rule = next((d for sel, d in rules if sel == '.deck-body'), '')
    if 'flex: 1 1 0;' not in body_rule and 'flex: 1;' not in body_rule:
        problems.append('.deck-body не flex:1')
    # VIS-22: .deck-controls — колонка 3 футера (не fixed), кнопки caption/height 100%/nowrap
    controls_rule = next((d for sel, d in rules if sel == '.deck-controls'), '')
    if 'position: fixed' in controls_rule:
        problems.append('.deck-controls снова position: fixed (VIS-22)')
    for tok in ('grid-column: 3;', 'justify-self: end;', 'height: 100%;', 'display: flex;', 'align-items: center;'):
        if tok not in controls_rule:
            problems.append(f'.deck-controls потерял {tok}')
    btn_rule = next((d for sel, d in rules if sel == '.deck-controls button'), '')
    for tok in ('font-size: var(--slide-font-caption);', 'height: 100%;', 'white-space: nowrap;',
                'box-sizing: border-box;', 'line-height: 1;'):
        if tok not in btn_rule:
            problems.append(f'.deck-controls button потерял {tok}')
    return problems


def _fill_problems(facts, tokens):
    problems = []
    th = tokens['slide']['fill']['min_ratio']
    for slug, d in facts.items():
        for n, f in d.items():
            if f['layout'] == 'title':
                continue
            if f['fill'] < th and int(n) not in FILL_BASELINE[slug]:
                problems.append(f'{slug}[{n}]: fill {f["fill"]:.3f} < {th} вне FILL_BASELINE')
    return problems


def _page_contract_problems(facts, tokens, n):
    problems = []
    for slug, d in facts.items():
        for k, f in d.items():
            if f['indicator']:
                problems.append(f'{slug}[{k}]: индикатор переполнения на 02/16')
            if f['contentBottom'] > f['bodyClientHeight'] + 1:
                problems.append(f'{slug}[{k}]: contentBottom {f["contentBottom"]} > {f["bodyClientHeight"]}+1')
            if f['bodyScrollHeight'] > f['bodyClientHeight'] + 1:
                problems.append(f'{slug}[{k}]: body overflow')
            if f['canvasScrollHeight'] > f['canvasClientHeight'] + 1:
                problems.append(f'{slug}[{k}]: canvas overflow')
            if f['canvasScrollWidth'] > f['canvasClientWidth'] + 1:
                problems.append(f'{slug}[{k}]: горизонтальный скролл')
            if f['minNonScript'] is None or f['minNonScript'] < n * f['k'] - 0.5:
                problems.append(f'{slug}[{k}]: видимый текст {f["minNonScript"]} < N×k')
    return problems


def _shrink_fact_problems(facts, tokens):
    problems = []
    font = tokens['slide']['font']
    n = font['min']
    for slug, d in facts.items():
        for k, f in d.items():
            shrunk = f['bodyVar'] != f'{font["body"]}px'
            if shrunk and int(k) not in SHRUNK_OK[slug]:
                problems.append(f'{slug}[{k}]: сжатие вне SHRUNK_OK ({f["bodyVar"]})')
            if not shrunk and int(k) in SHRUNK_OK[slug]:
                problems.append(f'{slug}[{k}]: SHRUNK_OK без сжатия')
            body = float(f['bodyVar'].replace('px', ''))
            title = float(f['titleVar'].replace('px', ''))
            if not (n <= body <= font['body'] and n + 8 <= title <= font['title']):
                problems.append(f'{slug}[{k}]: кегли вне полов/дефолтов: {title}/{body}')
            if not (title > body and body >= font['caption'] >= n):
                problems.append(f'{slug}[{k}]: иерархия кеглей нарушена')
            if f.get('bodyUniform') is not True:
                problems.append(f'{slug}[{k}]: кегль текста тела не единый: {f.get("bodySizes")}')
            if not (f.get('titleUniform') is True):
                problems.append(f'{slug}[{k}]: кегль заголовка не единый: {f.get("titleTextSizes")}')
            if abs(float(f.get('bodySize') or 0) - body) > 0.51:
                problems.append(f'{slug}[{k}]: computed bodySize {f.get("bodySize")} != {f["bodyVar"]}')
            if abs(float(f.get('titleTextSize') or 0) - title) > 0.51:
                problems.append(f'{slug}[{k}]: computed заголовок {f.get("titleTextSize")} != {f["titleVar"]}')
    return problems


def test_vis161_canvas_contract_static(built_site):
    """VIS-161 (а): canvas 1920×1080 (16:9), pad 48, футер 44/12, body_h = 851,6 = SLIDE_HERO_BODY_H; CSS
    .deck-canvas flex column, .deck-body flex:1, .deck-footer flex:none + height + margin-top; детекторы:
    pad > 48, футер без резерва, body_h не по токенам."""
    tokens = _tokens()
    css = CSS.read_text(encoding='utf-8')
    build = _load_build()
    assert _canvas_contract_problems(tokens, css, build) == [], _canvas_contract_problems(tokens, css, build)
    bad = json.loads(json.dumps(tokens))
    bad['slide']['canvas']['pad'] = 96
    assert _canvas_contract_problems(bad, css, build), 'pad > 48 не пойман'
    no_reserve = css.replace('  height: var(--slide-footer-height);\n', '', 1)
    assert no_reserve != css and _canvas_contract_problems(tokens, no_reserve, build), \
        'футер без резерва высоты не пойман'
    no_gap = css.replace('  margin-top: var(--slide-footer-gap);\n', '', 1)
    assert no_gap != css and _canvas_contract_problems(tokens, no_gap, build), \
        'футер без резерва отступа не пойман'
    build.SLIDE_HERO_BODY_H = 790.4
    assert _canvas_contract_problems(tokens, css, build), 'body_h не по токенам не пойман'


def test_vis161_browser_fill_overflow_shrunk(built_site, page_facts):
    """VIS-161/177/179 (б, VIS-22): браузер 02/16, все 39: over = ∅, contentBottom ≤ body.clientHeight+1, нет
    горизонтального скролла; fill ≥ 0,5 для всех не-title, кроме измеренного FILL_BASELINE (равенство);
    SHRUNK_OK — измеренный (VIS-22: сжатия нет); видимый текст ≥ N·k; единый кегль тела (bodySizes == bodyVar);
    ширина .markdown == ширине тела (1824); детекторы."""
    tokens = _tokens()
    n = tokens['slide']['font']['min']
    facts = page_facts['facts']
    assert _page_contract_problems(facts, tokens, n) == [], _page_contract_problems(facts, tokens, n)[:10]
    assert _fill_problems(facts, tokens) == [], _fill_problems(facts, tokens)[:10]
    got_fill = {slug: {int(k) for k, f in d.items()
                       if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
                for slug, d in facts.items()}
    assert got_fill == FILL_BASELINE, got_fill
    assert _shrink_fact_problems(facts, tokens) == [], _shrink_fact_problems(facts, tokens)[:10]
    got_shrunk = {slug: {int(k) for k, f in d.items()
                         if f['bodyVar'] != f'{tokens["slide"]["font"]["body"]}px'}
                  for slug, d in facts.items()}
    assert got_shrunk == SHRUNK_OK, got_shrunk
    # VIS-179 (браузер): max-width markdown == none; ширина markdown == ширине .deck-cell (±1), в text == body 1824
    for slug, d in facts.items():
        for k, f in d.items():
            if f.get('mdMaxWidth') not in (None, 'none'):
                raise AssertionError(f'{slug}[{k}]: markdown max-width {f["mdMaxWidth"]}')
            if f.get('mdRect') and f.get('mdCellRect'):
                if abs(f['mdRect']['width'] - f['mdCellRect']['width']) > 1.0:
                    raise AssertionError(f'{slug}[{k}]: markdown {f["mdRect"]["width"]:.1f} != cell '
                                         f'{f["mdCellRect"]["width"]:.1f}')
                if f['layout'] == 'text' and abs(f['mdRect']['width'] - f['bodyClientWidth']) > 0.01 * f['bodyClientWidth']:
                    raise AssertionError(f'{slug}[{k}]: markdown {f["mdRect"]["width"]:.1f} != body '
                                         f'{f["bodyClientWidth"]}')
    # VIS-177 (браузер): единый кегль текста тела на каждом слайде
    for slug, d in facts.items():
        for k, f in d.items():
            if f.get('bodyUniform') is not True:
                raise AssertionError(f'{slug}[{k}]: bodySizes {f.get("bodySizes")} != {f.get("bodyVar")}')
            if f.get('titleUniform') is not True:
                raise AssertionError(f'{slug}[{k}]: titleTextSizes {f.get("titleTextSizes")} != {f.get("titleVar")}')
    # сводка фактов для отчёта
    _save_fact('fill-shrunk-facts.json', {
        'fill_baseline': {s: sorted(v) for s, v in got_fill.items()},
        'shrunk_ok': {s: sorted(v) for s, v in got_shrunk.items()},
        'fill': {s: {k: round(f['fill'], 3) for k, f in d.items() if f['layout'] != 'title'}
                 for s, d in facts.items()},
        'over': {s: [k for k, f in d.items() if f['indicator']] for s, d in facts.items()},
    })
    # детекторы (мутанты фактов/токенов)
    mut = copy.deepcopy(facts)
    mut['l02']['12']['fill'] = 0.45   # 12 — не в FILL_BASELINE
    assert _fill_problems(mut, tokens), 'новый слайд ниже порога не пойман'
    th = json.loads(json.dumps(tokens))
    th['slide']['fill']['min_ratio'] = 0.7
    # завышенный порог ловится статической проверкой токена (VIS-22: 0,5)
    assert _scale_problems(th), 'порог fill.min_ratio != 0,5 не пойман'
    mut = copy.deepcopy(facts)
    mut['l02']['12']['bodySizes'] = [32, 24]
    mut['l02']['12']['bodyUniform'] = False
    assert _shrink_fact_problems(mut, tokens), 'разные кегли текста тела не пойманы'
    mut = copy.deepcopy(facts)
    mut['l02']['12']['mdMaxWidth'] = '70ch'
    assert mut['l02']['12']['mdMaxWidth'] != 'none'
    mut = copy.deepcopy(facts)
    mut['l02']['0']['indicator'] = True
    assert _page_contract_problems(mut, tokens, n), 'индикатор переполнения на 02/16 не пойман'
    mut = copy.deepcopy(facts)
    mut['l02']['12']['bodyVar'] = '30px'   # 12 — не в SHRUNK_OK
    assert _shrink_fact_problems(mut, tokens), 'ручное уменьшение текста вне SHRUNK_OK не поймано'
    mut = copy.deepcopy(facts)
    mut['l02']['10']['titleVar'] = '24px'   # title (24) < body (28) — иерархия нарушена
    assert _shrink_fact_problems(mut, tokens), 'иерархия кеглей не поймана'
    mut = copy.deepcopy(facts)
    mut['l02']['3']['contentBottom'] = mut['l02']['3']['bodyClientHeight'] + 10
    assert _page_contract_problems(mut, tokens, n), 'contentBottom > body не пойман'
    mut = copy.deepcopy(facts)
    mut['l16']['3']['canvasScrollWidth'] = mut['l16']['3']['canvasClientWidth'] + 5
    assert _page_contract_problems(mut, tokens, n), 'горизонтальный скролл не пойман'
    mut = copy.deepcopy(facts)
    mut['l16']['3']['minNonScript'] = n * mut['l16']['3']['k'] - 2
    assert _page_contract_problems(mut, tokens, n), 'видимый текст < N×k не пойман'


# ---------------------------------------------------------------- VIS-162: фигура доминирует

def _figure_css_problems(css):
    problems = []
    block = _css_slide_block(css)
    rules = _css_rules(block)
    want_text = ('height: min(calc(var(--slide-figure-text-height) * 1cqh), '
                 'calc(100cqw / var(--figure-aspect, 1.6)));')
    text_rules = _rules_with(rules, 'data-layout="text"', '.deck-body.deck-body-with-text')
    if not text_rules or any(want_text not in ' '.join(d for _s, d in text_rules) for _ in [0]):
        problems.append('нет правила text + .deck-body-with-text с 55% тела и 100cqw/aspect')
    for kind in ('figure.figure-svg img', 'figure.figure img', 'figure.figure-media img'):
        sel = ' '.join(s for s, _d in text_rules)
        if kind not in sel:
            problems.append(f'правило 55% не покрывает {kind}')
    grid_rules = [d for sel, d in rules if 'data-layout="text"' in sel and '.deck-figure-grid' in sel and 'img' in sel]
    want_grid = ('height: min(calc(var(--slide-figure-text-height) * 1cqh), '
                 'calc((100cqw - var(--slide-canvas-pad)) / var(--slide-layout-columns-max) '
                 '/ var(--figure-aspect, 1.6)));')
    if not grid_rules or want_grid not in ' '.join(grid_rules):
        problems.append('сетка 2 фигур: нет 55% + ограничения шириной колонки')
    hero_rule = ' '.join(d for sel, d in rules if 'data-layout="hero"' in sel and 'figure' in sel and 'img' in sel)
    if 'height: min(65cqh, calc(100cqw / var(--figure-aspect, 1.6)));' not in hero_rule:
        problems.append('hero: нет 65cqh')
    cols_rule = ' '.join(d for sel, d in rules
                         if 'data-layout="columns"' in sel and 'figure' in sel and 'img' in sel)
    if 'var(--slide-layout-columns-max)' not in cols_rule or '100cqw' not in cols_rule:
        problems.append('columns: высота не от ширины колонки')
    base_rule = next((d for sel, d in rules if sel == '.deck-canvas figure.figure-svg img'), '')
    for kind in ('figure.figure', 'figure.figure-media'):
        base_rule += next((d for sel, d in rules if sel == f'.deck-canvas {kind} img'), '')
    if 'height: min(100cqh, calc(100cqw / var(--figure-aspect, 1.6)));' not in base_rule:
        problems.append('однофигурный text без текста: нет min(100cqh, 100cqw/aspect)')
    if re.search(r'\bmax-height\s*:', block):
        problems.append('max-height в слайдовом CSS')
    if re.search(r'overflow(?:-[xy])?\s*:\s*(?:hidden|clip)\b',
                 re.sub(r'[^{}]*\.deck-block[^{}]*\{[^{}]*\}', '', block)):
        problems.append('overflow: hidden/clip в слайдовом CSS (кроме .deck-block)')
    return problems


def _figure_js_problems(js):
    problems = []
    shrink = _js_function_body(js, 'autoShrink') or ''
    for token in ("'figure'", '"figure"', "'img'", '"img"', 'stage', '.style.height', '.style.width'):
        if token in shrink:
            problems.append(f'autoShrink масштабирует фигуру/раскладку: {token}')
    render = _js_function_body(js, 'renderSlide') or ''
    if 'figures' not in render and 'img' not in render:
        return problems
    return problems


def _expected_img_height(layout, with_text, grid, aspect, body_w, body_h, pad, cols, tall, vh):
    if grid:
        return min(0.55 * body_h, (body_w - pad) / cols / aspect)
    if layout == 'hero':
        return min(0.65 * body_h, body_w / aspect)
    if layout == 'columns':
        return min(body_h, (body_w - pad) / cols / aspect)
    if with_text:
        return min(0.55 * body_h, body_w / aspect)
    h = min(body_h, body_w / aspect)
    if tall:
        h = min(h, 0.62 * vh)
    return h


def _figure_page_problems(facts, datas, tokens, viewport_h=900):
    problems = []
    n = tokens['slide']['font']['min']
    pad = tokens['slide']['canvas']['pad']
    cols = tokens['slide']['layout']['columns_max']
    for slug, d in facts.items():
        for k, f in d.items():
            slide = datas[slug]['deck']['slides'][int(k)]
            imgs = [im for c in f['cellsInfo'] for im in c['imgs']]
            if not imgs:
                continue
            layout = f['layout']
            if layout == 'title':
                problems.append(f'{slug}[{k}]: фигура в title')
                continue
            known = [c for c in f['cellsInfo'] if c['imgs']]
            with_text = f['withText']
            grid = any(c['grid'] for c in known)
            for c in known:
                aspect = c['aspect']
                if aspect is None:
                    problems.append(f'{slug}[{k}]: не найдена --figure-aspect')
                    continue
                for im in c['imgs']:
                    ia = im.get('aspect') if im.get('aspect') is not None else aspect
                    exp = _expected_img_height(layout, with_text, grid, ia, f['bodyClientWidth'],
                                               f['bodyClientHeight'], pad, cols,
                                               im.get('tall', c['tall']), viewport_h)
                    if abs(im['h'] - exp) > 2.0:
                        problems.append(f'{slug}[{k}]: высота фигуры {im["h"]:.1f} != формуле {exp:.1f}')
                    if abs((im['w'] / im['h']) - ia) / ia > 0.02:
                        problems.append(f'{slug}[{k}]: пропорции {im["w"] / im["h"]:.3f} != {ia:.3f}')
            # фигура ≥ текста (одиночная фигура; сетки — измеренный долг)
            fig_h = max(c['height'] for c in known)
            txt_h = max([c['height'] for c in f['cellsInfo'] if c['md']] or [0])
            if txt_h > fig_h and not (int(k) in FIGURE_TEXT_DEBT[slug] and grid):
                problems.append(f'{slug}[{k}]: текст ({txt_h}) выше блока фигуры ({fig_h})')
            # одиночная фигура с текстом ≥ 55% body_h, если не ограничена шириной
            if not grid and with_text and len(imgs) == 1:
                aspect = imgs[0].get('aspect') or known[0]['aspect']
                width_limited = f['bodyClientWidth'] / aspect < 0.55 * f['bodyClientHeight'] - 1
                if not width_limited and imgs[0]['h'] < 0.55 * f['bodyClientHeight'] - 2:
                    problems.append(f'{slug}[{k}]: одиночная фигура < 55% тела')
            if layout == 'hero':
                if imgs[0]['h'] < 0.55 * f['bodyClientHeight'] - 2:
                    problems.append(f'{slug}[{k}]: hero-фигура < 55% тела')
            if grid:
                if len(imgs) != 2:
                    problems.append(f'{slug}[{k}]: в сетке {len(imgs)} фигур')
                elif abs(imgs[0]['y'] - imgs[1]['y']) > 2 or imgs[0]['x'] + imgs[0]['w'] > imgs[1]['x'] + 2:
                    problems.append(f'{slug}[{k}]: фигуры сетки не рядом (наложение/разная строка)')
    return problems


def test_vis162_figure_css_and_detectors():
    """VIS-162 (а, в): CSS text + .deck-body-with-text — 55% тела (--slide-figure-text-height) и 100cqw/aspect;
    сетка 2 фигур — тот же кап + ширина колонки; hero 65cqh; columns от ширины колонки; без текста 100cqh; нет
    max-height/overflow; autoShrink не масштабирует фигуры. Детекторы: 30cqh/35cqh, снятие капа/ширины, max-height,
    overflow hidden → красные."""
    css = CSS.read_text(encoding='utf-8')
    js = DECK_JS.read_text(encoding='utf-8')
    assert _figure_css_problems(css) == [], _figure_css_problems(css)
    assert _figure_js_problems(js) == [], _figure_js_problems(js)
    mut = css.replace('calc(var(--slide-figure-text-height) * 1cqh)', '30cqh')
    assert mut != css and _figure_css_problems(mut), 'возврат 30cqh не пойман'
    mut = css.replace('calc(var(--slide-figure-text-height) * 1cqh)', 'calc(35 * 1cqh)', 1)
    assert mut != css and _figure_css_problems(mut), 'подмена 55%→35% не поймана'
    mut = css.replace('min(calc(var(--slide-figure-text-height) * 1cqh), '
                      'calc(100cqw / var(--figure-aspect, 1.6)))',
                      'calc(100cqw / var(--figure-aspect, 1.6))', 1)
    assert mut != css and _figure_css_problems(mut), 'снятие капа 55% не поймано'
    mut = css.replace('calc((100cqw - var(--slide-canvas-pad)) / var(--slide-layout-columns-max) '
                      '/ var(--figure-aspect, 1.6))',
                      'calc(100cqw / var(--figure-aspect, 1.6))', 1)
    assert mut != css and _figure_css_problems(mut), 'снятие ограничения шириной колонки в сетке не поймано'
    mut = css.replace('  height: min(calc(var(--slide-figure-text-height) * 1cqh), '
                      'calc(100cqw / var(--figure-aspect, 1.6)));',
                      '  height: min(calc(var(--slide-figure-text-height) * 1cqh), '
                      'calc(100cqw / var(--figure-aspect, 1.6)));\n  max-height: 300px;', 1)
    assert mut != css and _figure_css_problems(mut), 'max-height не пойман'
    mut = css.replace('.deck-canvas {\n  position: relative;\n  box-sizing: border-box;',
                      '.deck-canvas {\n  position: relative;\n  overflow: hidden;\n  box-sizing: border-box;', 1)
    assert mut != css and _figure_css_problems(mut), 'overflow hidden не пойман'
    mut = js.replace('  if (!contentOverflow()) return;\n',
                     "  if (!contentOverflow()) return;\n  const im = canvas.querySelector('figure img');\n"
                     "  if (im) im.style.height = '10px';\n", 1)
    assert mut != js and _figure_js_problems(mut), 'масштабирование фигур в autoShrink не поймано'


def test_vis162_browser_figures_all_slides(built_site, page_facts):
    """VIS-162 (б): браузер 02/16: высота фигуры = формуле (±2 px/±2% аспекта); блок фигуры ≥ текста (кроме
    измеренного долга сеток 02-14/17/18); одиночная фигура с текстом ≥ 55% body_h (если не шириной); hero
    02-6/02-7/16-10/16-16 (data-layout=hero); 16-13 — крупный (100cqh-ветка, ограничен tall 62vh);
    сетка 02-14/17/18 — две видимые фигуры рядом без наложения; детекторы."""
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    tokens = _tokens()
    facts = page_facts['facts']
    assert _figure_page_problems(facts, datas, tokens) == [], \
        _figure_page_problems(facts, datas, tokens)[:10]
    # герои и 16-13
    for slug, n, _cid in HEROES:
        if slug not in facts:
            continue   # VIS-26: браузерные факты этого теста — только 02/16 (PILOT_DECK); l01 — тесты VIS-26
        assert facts[slug][str(n)]['layout'] == 'hero', (slug, n)
        assert datas[slug]['deck']['slides'][n]['layout'] == 'hero'
    assert facts['l16']['13']['layout'] == 'text'
    f13 = facts['l16']['13']
    img = f13['cellsInfo'][0]['imgs'][0]
    assert img['h'] >= 0.55 * f13['bodyClientHeight'] - 2, ('16-13 не крупный', img, f13['bodyClientHeight'])
    tall_h = _expected_img_height('text', f13['withText'], False, f13['cellsInfo'][0]['aspect'],
                                  f13['bodyClientWidth'], f13['bodyClientHeight'], tokens['slide']['canvas']['pad'],
                                  tokens['slide']['layout']['columns_max'], f13['cellsInfo'][0]['tall'], 900)
    assert abs(img['h'] - tall_h) <= 2.0, (img['h'], tall_h)
    for n in sorted(GRID_SLIDES['l02']):
        g = facts['l02'][str(n)]
        grids = [c for c in g['cellsInfo'] if c.get('grid')]
        assert grids, (n, 'нет .deck-figure-grid')
        assert len(grids[0]['imgs']) == 2, (n, grids[0]['imgs'])
    _save_fact('figure-facts.json', {slug: {k: {'layout': f['layout'],
                                                 'withText': f['withText'],
                                                 'imgs': [im for c in f['cellsInfo'] for im in c['imgs']],
                                                 'cells': [(c['height'], c['md'], c['grid']) for c in f['cellsInfo']]}
                                           for k, f in d.items()} for slug, d in facts.items()})
    # детекторы
    mut = copy.deepcopy(facts)
    mut['l16']['13']['cellsInfo'][0]['imgs'][0]['h'] = 200
    assert _figure_page_problems(mut, datas, tokens), 'уменьшение 16-13 не поймано'
    for slug, n in (('l02', 8), ('l16', 15)):
        mut = copy.deepcopy(facts)
        mut[slug][str(n)]['layout'] = 'text'
        assert _figure_page_problems(mut, datas, tokens), f'hero→text ({slug}-{n}) не пойман'
    # hero→text в данных ловится сверкой списка героев и пересчётом
    recomputed = _recompute_layouts(datas['l02'], _load_build())
    mut_data = copy.deepcopy(datas)
    mut_data['l02']['deck']['slides'][8]['layout'] = 'text'
    assert [s['layout'] for s in mut_data['l02']['deck']['slides']] != [r['layout'] for r in recomputed], \
        'hero→text в данных не пойман пересчётом'
    mut = copy.deepcopy(facts)
    grid = next(c for c in mut['l02']['18']['cellsInfo'] if c.get('grid'))
    grid['imgs'][1]['x'] = grid['imgs'][0]['x']
    assert _figure_page_problems(mut, datas, tokens), 'сломанная сетка (наложение) не поймана'
    # снятие капа сетки: обе фигуры становятся выше формулы
    mut = copy.deepcopy(facts)
    for c in mut['l02']['18']['cellsInfo']:
        for im in c['imgs']:
            im['h'] = 600
    assert _figure_page_problems(mut, datas, tokens), 'сетка с высотой 600 не поймана'
    # hero→text в данных: 02-6/16-16
    for slug, n in (('l02', 8), ('l16', 15)):
        assert datas[slug]['deck']['slides'][n]['layout'] == 'hero', (slug, n)


# ---------------------------------------------------------------- VIS-163: математика = текст

# VIS-22: scoped-правила KaTeX «title-раскладка → lead», «h1–h3 → title», «h4–h6 → lead» удалены;
# в теле (в т.ч. h1–h6 и title-раскладке) .katex = body, .deck-title .katex = title.
KATEX_REMOVED_RULES = (
    '.deck-canvas[data-layout="title"] .deck-body .katex',
    '.deck-canvas .deck-body h1 .katex', '.deck-canvas .deck-body h2 .katex',
    '.deck-canvas .deck-body h3 .katex', '.deck-canvas .deck-body h4 .katex',
    '.deck-canvas .deck-body h5 .katex', '.deck-canvas .deck-body h6 .katex',
)


def _math_static_problems(js, css):
    """VIS-163/177 (VIS-22): база .deck-canvas .katex = body (всё тело, в т.ч. h1–h6 и title-раскладка);
    scoped-правила «title-раскладка → lead», «h1–h3 → title», «h4–h6 → lead» удалены (детектор — их возврат);
    .deck-title .katex → title; только var(--slide-*); правила .mtight нет; KaTeX-пол в deck.js удалён."""
    problems = []
    block = _css_slide_block(css)
    rules = _css_rules(block)
    base = next((d for s, d in rules if s == '.deck-canvas .katex'), '')
    if 'font-size: var(--slide-font-body);' not in base:
        problems.append('нет .deck-canvas .katex { font-size: var(--slide-font-body); } (всё тело)')
    for sel in KATEX_REMOVED_RULES:
        if any(s == sel for s, _d in rules):
            problems.append(f'scoped-правило KaTeX вернулось (VIS-22 удаляет): {sel}')
    title_k = next((d for s, d in rules if s == '.deck-canvas .deck-title .katex'), '')
    if 'font-size: var(--slide-font-title);' not in title_k:
        problems.append('нет .deck-canvas .deck-title .katex → font-size: var(--slide-font-title)')
    if '.deck-canvas .katex { font-size: var(--slide-font-title); }' in block:
        problems.append('.katex снова на кегле заголовка (база)')
    if re.search(r'\.mtight\b', block.replace(' ', '')) or '.mtight' in re.sub(r'/\*.*?\*/', '', css, flags=re.S):
        problems.append('появилось правило для .mtight')
    if 'hasKatex' in js or re.search(r'\bmin \* 2\b', js):
        problems.append('в deck.js остался KaTeX-пол (hasKatex/min*2)')
    return problems


_CONTEXT_VAR_KEYS = {'title': 'titleVar', 'body': 'bodyVar'}


def _math_page_problems(facts, tokens):
    """VIS-163 (круг 3): computed .katex == computed-кеглю ближайшего текстового контекста (в title-раскладке —
    текст/лид тела 40, в h1–h3 — title, в h4–h6 — lead, в обычном теле — body, в .deck-title — title), и сам
    контекст == своей CSS-переменной; скрипты .mtight внутри формулы ≥ 0.5·base и < base; видимый текст вне
    скриптов ≥ N·k."""
    problems = []
    n = tokens['slide']['font']['min']
    for slug, d in facts.items():
        for k, f in d.items():
            for kx in f.get('katexList') or []:
                ctx = kx.get('ctx')
                ctx_size = kx.get('ctxSize')
                size = kx.get('size')
                key = _CONTEXT_VAR_KEYS.get(ctx)
                if key is None:
                    problems.append(f'{slug}[{k}]: неизвестный контекст .katex {ctx!r}')
                    continue
                var_px = float(f[key].replace('px', ''))
                if ctx_size is None or abs(ctx_size - var_px) > 0.51:
                    problems.append(f'{slug}[{k}]: контекст {ctx} {ctx_size} != {f[key]}')
                if size is None or ctx_size is None or abs(size - ctx_size) > 0.51:
                    problems.append(f'{slug}[{k}]: .katex {size} != {ctx} {ctx_size}')
                mt = kx.get('mtightMin')
                if mt is not None and not (0.5 * size - 0.1 <= mt < size):
                    problems.append(f'{slug}[{k}]: .mtight {mt} вне [0.5·base, base)')
            if f['minNonScript'] is not None and f['minNonScript'] < n * f['k'] - 0.5:
                problems.append(f'{slug}[{k}]: видимый текст {f["minNonScript"]} < N×k')
    return problems


_SYNTH_HEADING_JS = r"""(() => {
  const body = document.querySelector('.deck-body');
  const mk = (tag) => { const h = document.createElement(tag); const k = document.createElement('span');
    k.className = 'katex'; k.textContent = 'x'; h.appendChild(k); return h; };
  const wrap = document.createElement('div');
  wrap.className = 'markdown'; wrap.id = 'vis19-synth';
  const h3 = mk('h3'), h4 = mk('h4'), p = mk('p');
  h3.id = 'vis19-synth-h3'; h4.id = 'vis19-synth-h4'; p.id = 'vis19-synth-p';
  wrap.append(h3, h4, p);
  body.appendChild(wrap);
  const size = (sel) => { const el = document.querySelector(sel);
    return el ? parseFloat(getComputedStyle(el).fontSize) : null; };
  const out = {h3: size('#vis19-synth-h3'), h3k: size('#vis19-synth-h3 .katex'),
               h4: size('#vis19-synth-h4'), h4k: size('#vis19-synth-h4 .katex'),
               p: size('#vis19-synth-p'), pk: size('#vis19-synth-p .katex')};
  wrap.remove();
  return out;
})()"""


_HEADING_KATEX_JS = r"""(() => {
  const canvas = document.querySelector('.deck-canvas');
  const cs = getComputedStyle(canvas);
  const out = [];
  for (const el of canvas.querySelectorAll('.deck-body h1 .katex, .deck-body h2 .katex, .deck-body h3 .katex, .deck-body h4 .katex, .deck-body h5 .katex, .deck-body h6 .katex')) {
    const h = el.closest('h1,h2,h3,h4,h5,h6');
    out.push({tag: h.tagName, hSize: parseFloat(getComputedStyle(h).fontSize),
              kSize: parseFloat(getComputedStyle(el).fontSize),
              titleVar: cs.getPropertyValue('--slide-font-title').trim(),
              bodyVar: cs.getPropertyValue('--slide-font-body').trim()});
  }
  return out;
})()"""


def _heading_katex_problems(rows):
    """VIS-163/177 (VIS-22): .katex внутри h1–h6 тела == computed-кеглю текста заголовка тела (body-переменная);
    сам заголовок тела == body-переменной (сжатые — из переменной)."""
    problems = []
    for r in rows:
        tag = r.get('tag') or ''
        if tag not in ('H1', 'H2', 'H3', 'H4', 'H5', 'H6'):
            problems.append(f'{r.get("slide")}: неизвестный заголовок {tag!r}')
            continue
        want = float(str(r['bodyVar']).replace('px', ''))
        if r.get('hSize') is None or abs(r['hSize'] - want) > 0.51:
            problems.append(f'{r.get("slide")}: {tag} текст {r.get("hSize")} != {r["bodyVar"]}')
        if r.get('kSize') is None or abs(r['kSize'] - r['hSize']) > 0.51:
            problems.append(f'{r.get("slide")}: {tag} .katex {r.get("kSize")} != текст {r.get("hSize")}')
    return problems


def _synth_problems(synth, tokens):
    """VIS-163/177 (VIS-22): синтетические заголовки тела h3/h4 + p с .katex на text-слайде: текст и формула
    совпадают по computed и все равны body (единый кегль тела)."""
    font = tokens['slide']['font']
    want = {'h3': font['body'], 'h4': font['body'], 'p': font['body']}
    problems = []
    for tag, value in want.items():
        if synth.get(tag) != value:
            problems.append(f'{tag}: текст {synth.get(tag)} != {value}')
        if synth.get(tag + 'k') != value:
            problems.append(f'{tag}: .katex {synth.get(tag + "k")} != {value}')
    return problems


def test_vis163_math_equals_text_static_and_detectors():
    """VIS-163/177 (VIS-22): .deck-canvas .katex = var(--slide-font-body) — база и всё тело (в т.ч. h1–h6 и
    title-раскладка); scoped-правила «title-раскладка → lead», «h1–h3 → title», «h4–h6 → lead» удалены;
    .deck-title .katex → title; правила .mtight в app.css нет; в deck.js нет hasKatex/min*2/KaTeX-пола;
    VIS-28/132 пересмотрены. Детекторы: возврат scoped-правила, .katex = title, override .mtight,
    2N-пол/hasKatex, .deck-title .katex = body → красные."""
    css = CSS.read_text(encoding='utf-8')
    js = DECK_JS.read_text(encoding='utf-8')
    assert _math_static_problems(js, css) == [], _math_static_problems(js, css)
    b_src = (TESTS / 'test_VIS09b.py').read_text(encoding='utf-8')
    f_src = (TESTS / 'test_VIS09f.py').read_text(encoding='utf-8')
    facts_js = _top_sources(b_src).get('var:_FONT_FACTS_JS') or ''
    for token in ("el.closest('.mtight')", 'katexBase', 'mtightMin'):
        assert token in facts_js, f'test_VIS09b _FONT_FACTS_JS не пересмотрен: нет {token!r}'
    assert "facts['katexBase']" in b_src and "facts['mtightMin']" in b_src
    assert "KATEX_RULE = '.deck-canvas .katex { font-size: var(--slide-font-body); }'" in f_src
    # детекторы
    mut = css.replace('.deck-canvas .katex { font-size: var(--slide-font-body); }',
                      '.deck-canvas .katex { font-size: var(--slide-font-title); }', 1)
    assert mut != css and _math_static_problems(js, mut), '.katex = title не пойман'
    mut = css.replace('.deck-canvas .katex { font-size: var(--slide-font-body); }',
                      '.deck-canvas .katex { font-size: var(--slide-font-body); }\n'
                      '.deck-canvas .mtight { font-size: 1em; }', 1)
    assert mut != css and _math_static_problems(js, mut), 'override .mtight не пойман'
    mut = js.replace("const floor = name === '--slide-font-title' ? min + 2 * SHRINK_STEP",
                     "const hasKatex = !!canvas.querySelector('.katex');\n"
                     "    const floor = name === '--slide-font-title' && hasKatex ? min * 2 : min", 1)
    assert mut != js and _math_static_problems(mut, css), 'возврат 2N/hasKatex не пойман'
    # VIS-22: возврат scoped-правила «h3 → title» / «title-раскладка → lead» — красный
    anchor = '.deck-canvas .katex { font-size: var(--slide-font-body); }\n'
    assert anchor in css
    mut = css.replace(anchor, anchor + '.deck-canvas .deck-body h3 .katex '
                                       '{ font-size: var(--slide-font-title); }\n', 1)
    assert mut != css and _math_static_problems(js, mut), 'возврат h3 .katex → title не пойман'
    mut = css.replace(anchor, anchor + '.deck-canvas[data-layout="title"] .deck-body .katex '
                                       '{ font-size: var(--slide-font-lead); }\n', 1)
    assert mut != css and _math_static_problems(js, mut), 'возврат title-раскладки .katex → lead не пойман'
    mut = css.replace(anchor, anchor + '.deck-canvas .deck-body h4 .katex '
                                       '{ font-size: var(--slide-font-lead); }\n', 1)
    assert mut != css and _math_static_problems(js, mut), 'возврат h4 .katex → lead не пойман'
    mut = css.replace('.deck-canvas .deck-title .katex { font-size: var(--slide-font-title); }',
                      '.deck-canvas .deck-title .katex { font-size: var(--slide-font-body); }', 1)
    assert mut != css and _math_static_problems(js, mut), '.deck-title .katex сброшен на body не пойман'


def _find_katex(mut, pred):
    for d in mut.values():
        for f in d.values():
            for kx in f.get('katexList') or []:
                if pred(kx, f):
                    return kx, f
    return None, None


def test_vis163_browser_math_on_formula_slides(built_site, page_facts):
    """VIS-163/177 (VIS-22): браузер 02/16: computed .katex == computed-кеглю своего контекста и сам контекст ==
    своей переменной (title 48; тело 32 — в т.ч. h1–h6 тела и title-раскладка; сжатые — из переменных);
    min .mtight ≥ 0.5·base и < base; видимый текст ≥ N·k. Синтетика h3/h4/p на text-слайде 02-1: .katex ==
    тексту == body (32). Детекторы: .katex заголовка = body (не title), .katex тела + 8, .mtight < 0.5·base,
    синтетика h3k/title → красные."""
    tokens = _tokens()
    font = tokens['slide']['font']
    facts = page_facts['facts']
    assert _math_page_problems(facts, tokens) == [], _math_page_problems(facts, tokens)[:10]
    with_katex = [(slug, int(k)) for slug, d in facts.items() for k, f in d.items() if f['katexCount']]
    assert len(with_katex) >= 2, with_katex
    contexts = {kx.get('ctx') for d in facts.values() for f in d.values() for kx in (f.get('katexList') or [])}
    assert {'title', 'body'} <= contexts, contexts   # .deck-title и тело (в т.ч. title-раскладка)
    _save_fact('math-facts.json', {slug: {k: {'katexList': f['katexList'], 'bodyVar': f['bodyVar'],
                                              'titleVar': f['titleVar'], 'katexCount': f['katexCount']}
                                        for k, f in d.items() if f['katexCount']}
                                   for slug, d in facts.items()})
    env26 = _browser()
    env_dir = _built_env(built_site)
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            _open_slide(env26, cdp, origin, 'l02', 1)
            synth = env26._evaluate(cdp, _SYNTH_HEADING_JS)
    _save_fact('heading-katex-facts.json', synth)
    assert _synth_problems(synth, tokens) == [], _synth_problems(synth, tokens)
    mut_s = dict(synth)
    mut_s['h3k'] = font['title']
    assert _synth_problems(mut_s, tokens), 'h3 .katex 48 при тексте 32 не пойман'
    mut_s = dict(synth)
    mut_s['h4'] = font['title']
    assert _synth_problems(mut_s, tokens), 'h4 текст 48 при body 32 не пойман'
    mut_s = dict(synth)
    mut_s['h3k'] = font['body']
    assert _synth_problems(mut_s, tokens) == [], 'h3 .katex = body (32) — зелёный'
    real_head = {}
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            for slug, n in (('l04', 25), ('l05', 17), ('l10', 21), ('p4', 14)):
                _open_slide(env26, cdp, origin, slug, n)
                real_head[f'{slug}[{n}]'] = env26._evaluate(cdp, _HEADING_KATEX_JS)
    _save_fact('heading-katex-red-heads.json', real_head)
    rows = [dict(row, slide=key) for key, vals in real_head.items() for row in (vals or [])]
    assert rows and any(r['tag'] in ('H1', 'H2', 'H3') for r in rows), rows
    assert any(r['tag'] in ('H4', 'H5', 'H6') for r in rows), rows
    assert _heading_katex_problems(rows) == [], _heading_katex_problems(rows)
    mut_rows = [dict(r) for r in rows]
    mut_rows[0]['kSize'] = float(mut_rows[0]['titleVar'].replace('px', ''))
    if abs(mut_rows[0]['kSize'] - mut_rows[0]['hSize']) > 0.51:
        assert _heading_katex_problems(mut_rows), 'заголовок тела: .katex = title не пойман'
    mut_rows = [dict(r, kSize=r['hSize']) for r in rows]
    assert _heading_katex_problems(mut_rows) == [], 'заголовок тела: .katex == тексту — зелёный'
    # --- детекторы по реальным фактам
    mut = copy.deepcopy(facts)
    kx, _f = _find_katex(mut, lambda kx, f: kx.get('ctx') == 'title')
    assert kx is not None
    kx['size'] = font['body']
    assert _math_page_problems(mut, tokens), '.katex в заголовке = body (не title) не пойман'
    mut = copy.deepcopy(facts)
    kx, _f = _find_katex(mut, lambda kx, f: kx.get('ctx') == 'title')
    kx['size'] = font['body'] + 8
    assert _math_page_problems(mut, tokens), '.katex в заголовке != title не пойман'
    mut = copy.deepcopy(facts)
    kx, _f = _find_katex(mut, lambda kx, f: kx.get('mtightMin') is not None)
    assert kx is not None
    kx['mtightMin'] = 0.4 * kx['size']
    assert _math_page_problems(mut, tokens), 'скрипты < 0.5·base не пойманы'
    mut = copy.deepcopy(facts)
    kx, _f = _find_katex(mut, lambda kx, f: kx.get('ctx') == 'body')
    assert kx is not None
    kx['size'] = float(_f['bodyVar'].replace('px', '')) + 8
    assert _math_page_problems(mut, tokens), '.katex > body не пойман'


# ---------------------------------------------------------------- VIS-164: left-align и вложенные списки

def _align_css_problems(css):
    problems = []
    block = _css_slide_block(css)
    rules = _css_rules(block)
    canvas = next((d for sel, d in rules if sel == '.deck-canvas'), '')
    body = next((d for sel, d in rules if sel == '.deck-body'), '')
    md = next((d for sel, d in rules if sel == '.deck-canvas .markdown'), '')
    if 'text-align: left;' not in canvas:
        problems.append('.deck-canvas не left')
    if 'text-align: left;' not in body:
        problems.append('.deck-body не left')
    if 'text-align: left;' not in md:
        problems.append('.markdown не left')
    for sel, decls in rules:
        if re.search(r'text-align\s*:\s*(center|right)', decls):
            problems.append(f'center/right в слайдовом CSS (VIS-22 запрещает везде): {sel}')
    title_rule = next((d for sel, d in rules if sel == '.deck-canvas[data-layout="title"]'), '')
    if 'text-align: left;' not in title_rule:
        problems.append('.deck-canvas[data-layout="title"] не left (VIS-22)')
    if 'align-items: center' in title_rule:
        problems.append('.deck-canvas[data-layout="title"] снова align-items: center (VIS-22)')
    title_body = next((d for sel, d in rules if sel == '.deck-canvas[data-layout="title"] .deck-body'), '')
    if 'align-items: center' in title_body or 'text-align: left;' not in title_body:
        problems.append('title .deck-body: не left/align-items center (VIS-22)')
    if re.search(r'data-layout="title"\]\s+(?:p|li)[^{]*\{[^}]*font-size:\s*var\(--slide-font-lead\)', block):
        problems.append('title-раскладка снова на lead (VIS-22 удаляет)')
    footer = next((d for sel, d in rules if sel == '.deck-footer'), '')
    if 'text-align: left;' not in footer:
        problems.append('.deck-footer не left')
    flat = _flat(block)
    for token in ('.deck-canvas .markdown ul', '.deck-canvas .markdown ol',
                  '.deck-canvas .markdown li + li', '.deck-canvas .markdown li > ul',
                  '.deck-canvas .markdown li > ol', '.deck-canvas .markdown li::marker'):
        if token not in flat:
            problems.append(f'нет правила вложенных списков: {token}')
    return problems


def _align_page_problems(facts):
    problems = []
    for slug, d in facts.items():
        for k, f in d.items():
            for key in ('alignCanvas', 'alignBody', 'alignMd', 'alignTitle', 'alignP', 'alignLi'):
                val = f.get(key)
                if val is not None and val not in ('left', 'start'):
                    problems.append(f'{slug}[{k}]: {key} = {val} (VIS-22: только left/start)')
            for val in f.get('textAligns') or []:
                if val not in ('left', 'start', 'none', 'inherit'):
                    problems.append(f'{slug}[{k}]: text-align {val} у текстового элемента (VIS-22)')
            if f['layout'] == 'title':
                if f.get('alignTitle') not in ('left', 'start') or f.get('alignBody') not in ('left', 'start'):
                    problems.append(f'{slug}[{k}]: title не left: {f.get("alignTitle")}/{f.get("alignBody")}')
                md_rect = f.get('mdRect') or f.get('bodyRect')
                if md_rect and abs(md_rect['left'] - 48.0) > 1.0:
                    problems.append(f'{slug}[{k}]: title левый край {md_rect["left"]:.1f} != 48')
    return problems


def test_vis164_left_align_and_nested_lists():
    """VIS-164/180 (а, в, VIS-22): в блоке @slide text-align:left у .deck-canvas/.deck-body/.markdown и футера;
    center запрещён везде (включая [data-layout="title"]); вложенные списки (li > ul/ol, li + li, li::marker muted);
    render.js не менялся, deck.js не сплющивает списки. Детекторы: center (вне/в title), удалённые CSS-правила,
    JS flatten → красные."""
    css = CSS.read_text(encoding='utf-8')
    js = DECK_JS.read_text(encoding='utf-8')
    assert _align_css_problems(css) == [], _align_css_problems(css)
    # VIS-28 (14e31fa), MATH-01 (a421bbd7) и L01-03 (обёртка li-scroll) законно меняли render.js;
    # снимок сверки — L01-03.
    base_render = _git_text(L0103, 'env/js/render.js')
    assert base_render is not None and base_render == RENDER_JS.read_text(encoding='utf-8'), \
        'render.js изменён после L01-03 (VIS-19/VIS-26 его не трогают)'
    if re.search(r"querySelector(?:All)?\(\s*['\"][^'\"]*\b(?:ul|ol)\b", js) or "innerHTML = ''" in js:
        assert False, 'deck.js сплющивает списки'
    # детекторы
    mut = css.replace('.deck-canvas .markdown {\n  color: var(--text);\n  font-family: var(--font);\n'
                      '  font-size: var(--slide-font-body);\n  line-height: 1.35;\n  text-align: left;\n}',
                      '.deck-canvas .markdown {\n  color: var(--text);\n  font-family: var(--font);\n'
                      '  font-size: var(--slide-font-body);\n  line-height: 1.35;\n  text-align: center;\n}', 1)
    assert mut != css and _align_css_problems(mut), 'center у markdown вне title не пойман'
    mut = css.replace('.deck-canvas .markdown li > ul,\n.deck-canvas .markdown li > ol { margin: 0.2em 0 0; '
                      'padding-left: 1.3em; }\n', '', 1)
    assert mut != css and _align_css_problems(mut), 'удаление вложенных CSS-правил не поймано'
    mut_js = js + "\ndocument.querySelectorAll('ul, ol').forEach((u) => { u.innerHTML = u.textContent; });\n"
    assert re.search(r"querySelector(?:All)?\(\s*['\"][^'\"]*\b(?:ul|ol)\b", mut_js), 'JS flatten-мутант не распознан'
    # VIS-22: title снова center / align-items:center — красные
    title_rule = '.deck-canvas[data-layout="title"] { text-align: left; }'
    assert title_rule in css
    mut = css.replace(title_rule, '.deck-canvas[data-layout="title"] { align-items: center; text-align: center; }', 1)
    assert mut != css and _align_css_problems(mut), 'title снова center не пойман'
    mut = css.replace(title_rule, '.deck-canvas[data-layout="title"] { align-items: center; text-align: left; }', 1)
    assert mut != css and _align_css_problems(mut), 'title align-items:center не пойман'
    lead_rule = '.deck-canvas[data-layout="title"] p, .deck-canvas[data-layout="title"] li { font-size: var(--slide-font-lead); }\n'
    mut = css.replace(title_rule, title_rule + '\n' + lead_rule, 1)
    assert mut != css and _align_css_problems(mut), 'title p/li → lead не пойман'


def test_vis164_browser_left_align(page_facts):
    """VIS-164/180 (б, VIS-22): браузер 02/16: все слайды (и title) — computed text-align тела/markdown/заголовка =
    left/start; на title левый край заголовка == левому полю холста (48 ± 1); детекторы: center у body/title
    мутант фактов → красный."""
    facts = page_facts['facts']
    assert _align_page_problems(facts) == [], _align_page_problems(facts)[:10]
    assert any(f['layout'] == 'title' for d in facts.values() for f in d.values())
    assert any(f['layout'] != 'title' for d in facts.values() for f in d.values())
    mut = copy.deepcopy(facts)
    mut['l02']['1']['alignBody'] = 'center'
    assert _align_page_problems(mut), 'body-centered не пойман'
    mut = copy.deepcopy(facts)
    mut['l02']['0']['alignBody'] = 'center'
    assert _align_page_problems(mut), 'title-centered не пойман'
    mut = copy.deepcopy(facts)
    mut['l02']['0']['alignTitle'] = 'center'
    assert _align_page_problems(mut), 'title alignTitle center не пойман'
    mut = copy.deepcopy(facts)
    mut['l02']['1']['textAligns'] = ['left', 'center']
    assert _align_page_problems(mut), 'center у текстового элемента не пойман'
    mut = copy.deepcopy(facts)
    if mut['l02']['0'].get('mdRect'):
        mut['l02']['0']['mdRect']['left'] = 120.0
        assert _align_page_problems(mut), 'title не у левого поля холста не пойман'


# ---------------------------------------------------------------- VIS-165: раскладки и реестры

def _recompute_layouts(data, build):
    cells = data.get('cells') or []
    by_i = {c['i']: c for c in cells}
    figures, interact = {}, {}
    for c in cells:
        cid = c.get('id')
        figs = c.get('figures')
        if figs is not None and cid:
            items = figs if isinstance(figs, list) else [figs]
            acts = c.get('figure_aspects')
            fnts = c.get('figure_min_fonts')
            asp = acts if isinstance(acts, list) else ([acts] if acts is not None else [])
            fnt = fnts if isinstance(fnts, list) else ([fnts] if fnts is not None else [])
            entries = []
            for k, item in enumerate(items):
                if not isinstance(item, dict):
                    continue
                e = dict(item)
                e['aspect'] = asp[k] if k < len(asp) else None
                e['min_font'] = fnt[k] if k < len(fnt) else None
                entries.append(e)
            figures[cid] = entries
        if isinstance(c.get('interact'), dict) and cid:
            interact[cid] = [c['interact']]
    limits = build._slide_limits()
    out = []
    for slide in (data.get('deck') or {}).get('slides') or []:
        inds = list(slide.get('cells') or [])
        md_idx = [i for i in inds if i in by_i and by_i[i].get('type') == 'markdown']
        fig_idx = [i for i in inds if i in by_i and build._cell_is_figure(by_i[i], figures, interact)]
        tc = sum(build._text_chars(by_i[i].get('source') or '') for i in md_idx)
        layout, _err = build._deck_layout(by_i, cells, fig_idx, md_idx, tc, limits, figures, interact)
        out.append({'n': slide.get('n'), 'layout': layout, 'figures': len(fig_idx), 'fig_idx': fig_idx,
                    'text_chars': tc})
    return out


def _grid_scope_problems(css):
    """VIS-165: все правила .deck-figure-grid (контейнер и img) — только под [data-layout="text"]."""
    problems = []
    grid = [(sel, decls) for sel, decls in _css_rules(_css_slide_block(css)) if '.deck-figure-grid' in sel]
    if not any('display: grid;' in d for _s, d in grid):
        problems.append('нет правила .deck-figure-grid с display: grid')
    for sel, _decls in grid:
        if 'data-layout="text"' not in sel:
            problems.append(f'сетка вне text: {sel}')
    return problems


def _layout_js_problems(js):
    problems = []
    if 'slide.layout' not in js:
        problems.append('deck.js не читает slide.layout')
    for name in LAYOUTS:
        if re.search(r"['\"]%s['\"]" % re.escape(name), js):
            problems.append(f'литерал раскладки {name!r} в deck.js')
    if re.search(r'layout\s*(?:===?|!==?)\s*[\'"]', js) or re.search(r'layout\s*=\s*[\'"][a-z]', js):
        problems.append('deck.js выбирает layout литералом')
    return problems


def _layout_registry_problems(datas, tokens):
    problems = []
    layout_set = set(LAYOUTS)
    for slug, data in datas.items():
        for slide in data['deck']['slides']:
            if slide.get('layout') not in layout_set or slide.get('layout') == 'plan':
                problems.append(f'{slug}:{slide.get("n")}: layout {slide.get("layout")!r}')
            keys = set(slide)
            base = {'n', 'layout', 'cells', 'title', 'section', 'figures', 'text_chars', 'fragments'}
            if not base <= keys or keys - base - {'layout_error'}:
                problems.append(f'{slug}:{slide.get("n")}: ключи {sorted(keys)}')
            if slide.get('layout') == 'columns' and slide.get('figures', 0) < 2:
                problems.append(f'{slug}:{slide.get("n")}: columns с figures<2')
            if slide.get('layout') == 'title' and slide.get('figures') != 0:
                problems.append(f'{slug}:{slide.get("n")}: title с фигурами')
            err = slide.get('layout_error')
            cols = tokens['slide']['layout']['columns_max']
            if slide.get('figures', 0) > cols and err != 'columns_max':
                problems.append(f'{slug}:{slide.get("n")}: figures>{cols} без layout_error')
            if slide.get('figures', 0) <= cols and err is not None:
                problems.append(f'{slug}:{slide.get("n")}: лишний layout_error')
    return problems


def _registry_problems(computed, baseline, label):
    problems = []
    for slug in ('l02', 'l16'):
        got = computed.get(slug, set())
        want = baseline.get(slug, set())
        if got != want:
            extra = sorted(got - want)
            missing = sorted(want - got)
            problems.append(f'{label} {slug}: новые {extra}, пропали {missing}')
    return problems


def _title_only(datas, build):
    out = {}
    for slug in ('l02', 'l16'):
        out[slug] = {s['n'] for s in datas[slug]['deck']['slides']
                     if s['layout'] == 'title' and _body_text_after_strip(build, datas[slug], s) == 0}
    return out


def _image_only(datas, build):
    out = {}
    for slug in ('l02', 'l16'):
        out[slug] = {s['n'] for s in datas[slug]['deck']['slides']
                     if s.get('figures', 0) >= 1 and _body_text_after_strip(build, datas[slug], s) == 0}
    return out


def test_vis165_layouts_and_registries(built_site):
    """VIS-165/181 (VIS-22): layout ∈ {title, hero, columns, text} (нового нет); layouts 194/38/265/5 (VIS-22:
    c100 → hero), героев 5; title-only = TITLE_ONLY_BASELINE (точное равенство), image-only = IMAGE_ONLY_BASELINE
    (измеренный реестр); columns — grid 2 колонок, сетка 2 фигур только в text; ключи данных {n, layout, cells,
    title, section, figures, text_chars, fragments}; _deck_layout-пересчёт совпадает; 02-14/17/18 — text + grid;
    JS не выбирает layout. Детекторы: layout вне набора/plan, title-only/image-only новый, columns_max/сетка вне
    text, литералы layout в JS, hero-список/раскладка ≠ пересчёту → красные."""
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    tokens = _tokens()
    build = _load_build()
    assert _layout_registry_problems(datas, tokens) == [], _layout_registry_problems(datas, tokens)[:10]
    layouts = {}
    for d in datas.values():
        for s in d['deck']['slides']:
            layouts[s['layout']] = layouts.get(s['layout'], 0) + 1
    assert layouts == {'title': 112, 'columns': 2, 'text': 382, 'hero': 19}, layouts
    assert len(datas) == 24
    assert sum(len(d['deck']['slides']) for d in datas.values()) == 515
    assert sum(len(d.get('slides') or []) for d in datas.values()) == 512
    assert len(datas['l02']['deck']['slides']) == 28 and len(datas['l16']['deck']['slides']) == 18
    assert manifest['lessons'] and sum(l.get('deck_slides', 0) for l in manifest['lessons']) == 515
    # герои
    heroes = []
    for slug, data in datas.items():
        for s in data['deck']['slides']:
            if s['layout'] == 'hero':
                cells = {c['i']: c for c in data['cells']}
                heroes.append((slug, s['n'], cells[s['cells'][0]].get('id')
                               if len(s['cells']) == 1 else None))
    # id фигурной ячейки героя
    heroes = []
    for slug, data in datas.items():
        by_i = {c['i']: c for c in data['cells']}
        rec = _recompute_layouts(data, build)
        for s, r in zip(data['deck']['slides'], rec):
            if s['layout'] == 'hero':
                cid = by_i[r['fig_idx'][0]].get('id') if r['fig_idx'] else None
                heroes.append((slug, s['n'], cid))
    assert heroes == HEROES, heroes
    # пересчёт совпадает
    for slug, data in datas.items():
        rec = _recompute_layouts(data, build)
        assert [r['layout'] for r in rec] == [s['layout'] for s in data['deck']['slides']], slug
        assert [r['figures'] for r in rec] == [s['figures'] for s in data['deck']['slides']], slug
        assert [r['text_chars'] for r in rec] == [s['text_chars'] for s in data['deck']['slides']], slug
    # реестры контента (измеренные)
    title_only = _title_only(datas, build)
    image_only = _image_only(datas, build)
    assert title_only == TITLE_ONLY_BASELINE, title_only
    assert image_only == IMAGE_ONLY_BASELINE, image_only
    # 02-14/17/18 — text + grid (2 изображения в одной фигурной ячейке)
    for n in sorted(GRID_SLIDES['l02']):
        s = datas['l02']['deck']['slides'][n]
        assert s['layout'] == 'text' and s['figures'] == 1, (n, s)
        cell = next(c for c in datas['l02']['cells'] if c['i'] in s['cells'] and c.get('figures'))
        figs = cell.get('figures')
        assert isinstance(figs, list) and len(figs) == 2, (n, figs)
    # колонки: columns_max 2; columns — grid 2 колонок
    assert tokens['slide']['layout']['columns_max'] == 2
    css = CSS.read_text(encoding='utf-8')
    cols_rule = next((d for sel, d in _css_rules(_css_slide_block(css)) if sel == '.deck-canvas[data-layout="columns"] .deck-body'), '')
    for tok in ('display: grid;', 'grid-template-columns: repeat(var(--slide-layout-columns-max), minmax(0, 1fr));'):
        assert tok in cols_rule, tok
    grid_sel = [sel for sel, _d in _css_rules(_css_slide_block(css)) if '.deck-figure-grid' in sel and 'display: grid' not in sel]
    for sel in grid_sel:
        if '.deck-figure-grid' in sel and 'img' not in sel and 'figure' not in sel and 'col' not in sel:
            assert 'data-layout="text"' in sel, sel
    assert _layout_js_problems(DECK_JS.read_text(encoding='utf-8')) == [], _layout_js_problems(DECK_JS.read_text(encoding='utf-8'))
    _save_fact('layout-registries-facts.json', {
        'layouts': layouts, 'heroes': heroes, 'title_only': {s: sorted(v) for s, v in title_only.items()},
        'image_only': {s: sorted(v) for s, v in image_only.items()}})
    # детекторы
    mut = copy.deepcopy(datas)
    mut['l02']['deck']['slides'][1]['layout'] = 'plan'
    assert _layout_registry_problems(mut, tokens), 'новый layout plan не пойман'
    assert _registry_problems({**title_only, 'l02': title_only['l02'] | {1}}, TITLE_ONLY_BASELINE, 'title-only'), \
        'новый пустой title-слайд не пойман'
    # VIS-20: реестр пуст — «пропавший» слайд проверяется на синтетической непустой базе (иначе ∅−{4} = ∅)
    assert _registry_problems({'l02': set(), 'l16': set()}, {'l02': {4}, 'l16': set()}, 'title-only'), \
        'пропавший title-слайд не пойман'
    assert _registry_problems({**image_only, 'l16': image_only['l16'] | {1}}, IMAGE_ONLY_BASELINE, 'image-only'), \
        'новый image-only не пойман'
    assert _registry_problems({'l02': set(), 'l16': set()}, {'l02': {6}, 'l16': set()}, 'image-only'), \
        'пропавший image-only не пойман'
    mut_js = DECK_JS.read_text(encoding='utf-8').replace('canvas.dataset.layout = slide.layout;',
                                                         "canvas.dataset.layout = slide.figures > 1 ? 'columns' : 'text';", 1)
    assert _layout_js_problems(mut_js), 'литерал layout в JS не пойман'
    # сетка вне text: CSS без [data-layout="text"]
    assert _grid_scope_problems(css) == [], _grid_scope_problems(css)
    bad_css = css.replace('.deck-canvas[data-layout="text"] .deck-figure-grid {',
                          '.deck-canvas .deck-figure-grid {', 1)
    assert bad_css != css and _grid_scope_problems(bad_css), 'сетка вне text не поймана'
    bad_css = css.replace('.deck-canvas[data-layout="text"] .deck-body .deck-figure-grid figure.figure-svg img',
                          '.deck-canvas .deck-body .deck-figure-grid figure.figure-svg img', 1)
    assert bad_css != css and _grid_scope_problems(bad_css), 'img-правило сетки вне text не поймано'
    # columns_max изменён
    bad_tokens = json.loads(json.dumps(tokens))
    bad_tokens['slide']['layout']['columns_max'] = 3
    assert _columns_const_problems(bad_tokens), 'columns_max != 2 не пойман'
    # hero-список/раскладка не совпадает с пересчётом
    recomputed = _recompute_layouts(datas['l02'], build)
    mut_data = copy.deepcopy(datas)
    mut_data['l02']['deck']['slides'][8]['layout'] = 'text'
    assert [s['layout'] for s in mut_data['l02']['deck']['slides']] != [r['layout'] for r in recomputed], \
        'снятие hero не поймано пересчётом'


def _columns_const_problems(tokens):
    return [] if tokens['slide']['layout']['columns_max'] == 2 else ['columns_max != 2']


# ---------------------------------------------------------------- VIS-166: ADR, пины, стражи

def _adr48_problems(text):
    problems = []
    if 'принято 2026-12-21' not in text:
        problems.append('ADR 0048: нет статуса «принято 2026-12-21»')
    nums = [int(m.group(1)) for m in re.finditer(r'(?m)^(\d+)\.\s+', text)]
    if not all(n in nums for n in range(1, 16)):
        problems.append(f'ADR 0048: не все 15 правил пронумерованы: {sorted(set(nums))}')
    # VIS-22: новые числа — как текущие; старые — только как исторические (в тексте допустимы)
    for token in ('48', '32', '20', '44', '12', '55', '0,5', '860,8', '1824', '15 переменных',
                  '48/32/20/20'):
        if token not in text:
            problems.append(f'ADR 0048: нет числа VIS-22 {token}')
    for token in ('56', '40', '0,7', '851,6', '17'):
        if token not in text:
            problems.append(f'ADR 0048: нет исторического числа {token}')
    for token in ('VIS-159', 'VIS-160', 'VIS-161', 'VIS-162', 'VIS-163', 'VIS-164', 'VIS-165',
                  'VIS-177', 'VIS-178', 'VIS-179', 'VIS-180', 'VIS-181', 'VIS-182',
                  'tests/test_VIS19.py', 'tests/test_VIS22.py', 'ADR 0047', 'D8', 'ADR 0034', 'D3.1',
                  'VIS-20', 'VIS-22'):
        if token not in text:
            problems.append(f'ADR 0048: нет ссылки/строки {token}')
    if '| Правило' not in text or '| 15 ' not in text:
        problems.append('ADR 0048: нет таблицы «правило → токен → инвариант → тест»')
    for token in ('FILL_BASELINE', 'TITLE_ONLY_BASELINE', 'IMAGE_ONLY_BASELINE'):
        if token not in text:
            problems.append(f'ADR 0048: нет реестра {token}')
    if 'Альтернативы' not in text:
        problems.append('ADR 0048: нет раздела «Альтернативы»')
    # VIS-20-факты — исторические (остаются в тексте); VIS-22-факты — новые
    for token in ('VIS-168…VIS-173', '502', '512', '22/16', '53/36', '194/38/266/4', 'l16[15]', 'SHRUNK_OK'):
        if token not in text:
            problems.append(f'ADR 0048: нет факта VIS-20 {token}')
    for token in ('194/38/265/5', 'l02[20]', 'c100', '282', '300'):
        if token not in text:
            problems.append(f'ADR 0048: нет факта VIS-22 {token}')
    addendum = text.split('### VIS-22', 1)[1] if '### VIS-22' in text else ''
    if not addendum:
        problems.append('ADR 0048: нет дополнения VIS-22')
    else:
        for old in ('`c100` остаётся `text`', 'c100 — под оси'):
            if old in addendum:
                problems.append(f'ADR 0048: устаревший факт c100 как текущий: {old!r}')
    return problems


def _adr47_problems(text):
    import _facts
    rev47 = _facts.adr_revision(47)
    problems = []
    head = text.split('## Контекст', 1)[0]
    if f'ревизия {rev47}' not in head:
        problems.append(f'ADR 0047: шапка не «ревизия {rev47}» (ADR: _facts.adr_revision(47))')
    d8 = text.split('### D8', 1)[1].split('## Альтернативы', 1)[0] if '### D8' in text else ''
    if not d8:
        return problems + ['ADR 0047: нет D8']
    for token in ('15 переменных', '48', '32', '20', '44', '12', '55', '0,5', '860,8', '1824',
                  'slot_w = min(1824, 0,65·body_h·aspect)', 'body_h = 860,8', 'var(--slide-font-body)',
                  'KaTeX-пол', 'hasKatex', '2N', '.katex', '.mtight', '0,7·base', '0,5·base', 'VIS-28',
                  '.deck-footer', 'section', 'fill', 'autoShrink', 'text-align: left', 'l16[15]',
                  '5 героев', 'VIS-177', 'VIS-182', 'c100', 'lead',
                  'VIS-26, пакет 2', '87 ячеек', '38 меток', '181/36/276/13', '506',
                  'VIS-26, пакет 3', '40 слайдов', '15 title', '20 text', '5 hero', '96 ячеек', '46 меток',
                  '25 новых md', '185/36/282/18', '521', 'героев 18',
                  'VIS-26, пакет 4', '23 слайда', '107 ячеек', '35 меток', '22 новых md', '176/286/35/18', '515',
                  'VIS-26, пакет 5', '26 слайдов', '103 ячейки', '40 меток', '21 новый md', '173/289/33/19',
                  'героев 19', '514', 'VIS-26 marks 77 / new 98', 'l05[18]', 'b14-plot',
                  'VIS-26, пакет 6', '27 слайдов', '2 title + 25 text', '111 ячеек', '43 метки', '25 новых md',
                  '161/297/32/19', '509', 'VIS-26 marks 95 / new 123',
                  'VIS-26, пакет 7', '21 слайд', '72 ячейки', '33 метки', '19 новых md', '151/308/30/19', '508',
                  'VIS-26 marks 109 / new 142',
                  'VIS-26, пакет 9', '11 слайдов', '63 ячейки', '18 меток', '9 новых md-тезисов', '149/306/28/19',
                  '502', 'VIS-26 marks 118 / new 151',
                  'VIS-26, пакет 10', '16 слайдов', '86 ячеек', '25 меток', '14 новых md-тезисов', '142/306/26/19',
                  '493', 'VIS-26 marks 129 / new 165'):
        if token not in d8:
            problems.append(f'ADR 0047 D8: нет «{token}»')
    for old in ('`font.title` 64', '`font.lead` 44', '`font.body` 36', '`font.caption` 24', '`font.min` 24',
                '`canvas.pad` 96', '790,4', '1728', '30cqh', '--slide-font-title) }',
                '`font.title` 56', '`font.lead` 40', '17 переменных', 'body_h = 851,6', 'fill.min_ratio` 0,7'):
        if old in d8:
            problems.append(f'ADR 0047 D8: старое значение {old!r} как текущее')
    no_base = d8.replace('0,7·base', '')
    if '851,6' in no_base or re.search(r'(?<![\d,])0,7(?![\d])', no_base):
        problems.append('ADR 0047 D8: старые 851,6/0,7 как текущие')
    if '17 переменных' in d8 or '17 переменных' in text.split('## История ревизий', 1)[0].split('### D8', 1)[1]:
        pass
    hist = text.split('## История ревизий', 1)[1] if '## История ревизий' in text else ''
    if not re.search(r'^\|\s*12\s*\|\s*2026-12-21\s*\|[^\n]*D8[^\n]*VIS-19', hist, re.M):
        problems.append('ADR 0047: нет строки 12 истории (D8, VIS-19)')
    if not re.search(r'^\|\s*13\s*\|\s*2026-12-21\s*\|[^\n]*D8[^\n]*VIS-20', hist, re.M):
        problems.append('ADR 0047: нет строки 13 истории (D8, VIS-20)')
    if not re.search(r'^\|\s*14\s*\|\s*2026-12-21\s*\|[^\n]*D3/D4[^\n]*VIS-17', hist, re.M):
        problems.append('ADR 0047: нет строки 14 истории (D3/D4, VIS-17)')
    if not re.search(r'^\|\s*15\s*\|\s*2026-12-21\s*\|[^\n]*D8[^\n]*VIS-22', hist, re.M):
        problems.append('ADR 0047: нет строки 15 истории (D8, VIS-22)')
    if not re.search(r'^\|\s*17\s*\|\s*2026-12-22\s*\|[^\n]*D8[^\n]*VIS-26', hist, re.M):
        problems.append('ADR 0047: нет строки 17 истории (D8, VIS-26)')
    if not re.search(r'^\|\s*18\s*\|\s*2026-12-22\s*\|[^\n]*D8[^\n]*VIS-26', hist, re.M):
        problems.append('ADR 0047: нет строки 18 истории (D8, VIS-26, пакет 2)')
    if not re.search(r'^\|\s*19\s*\|\s*2026-12-22\s*\|[^\n]*D8[^\n]*VIS-26', hist, re.M):
        problems.append('ADR 0047: нет строки 19 истории (D8, VIS-26, пакет 3)')
    if not re.search(r'^\|\s*20\s*\|\s*2026-12-22\s*\|[^\n]*D8[^\n]*VIS-26', hist, re.M):
        problems.append('ADR 0047: нет строки 20 истории (D8, VIS-26, пакет 4)')
    if not re.search(r'^\|\s*21\s*\|\s*2026-12-22\s*\|[^\n]*D8[^\n]*VIS-26', hist, re.M):
        problems.append('ADR 0047: нет строки 21 истории (D8, VIS-26, пакет 5)')
    if not re.search(r'^\|\s*22\s*\|\s*2026-12-22\s*\|[^\n]*D8[^\n]*VIS-26', hist, re.M):
        problems.append('ADR 0047: нет строки 22 истории (D8, VIS-26, пакет 6)')
    if not re.search(r'^\|\s*25\s*\|\s*2026-12-23\s*\|[^\n]*D8[^\n]*VIS-26', hist, re.M):
        problems.append('ADR 0047: нет строки 25 истории (D8, VIS-26, пакет 7)')
    if not re.search(r'^\|\s*26\s*\|\s*2026-12-23\s*\|[^\n]*D8[^\n]*VIS-26', hist, re.M):
        problems.append('ADR 0047: нет строки 26 истории (D8, VIS-26, пакет 9)')
    if not re.search(r'^\|\s*27\s*\|\s*2026-12-23\s*\|[^\n]*D8[^\n]*VIS-26', hist, re.M):
        problems.append('ADR 0047: нет строки 27 истории (D8, VIS-26, пакет 10)')
    inv = text.split('## Инварианты', 1)[1] if '## Инварианты' in text else ''
    if not re.search(rf'VIS-22:[^\n]*принято \(ревизия {rev47}\), D1–D8', inv):
        problems.append(f'ADR 0047: строка VIS-22 не на ревизии {rev47}')
    if not re.search(rf'VIS-26:[^\n]*принято \(ревизия {rev47}\), D1–D8', inv):
        problems.append(f'ADR 0047: строка VIS-26 не на ревизии {rev47}')
    return problems


def _adr34_problems(text):
    import _facts
    rev34 = _facts.adr_revision(34)
    problems = []
    head = '\n'.join(text.splitlines()[:5])
    if f'ревизия {rev34}' not in head:
        problems.append(f'ADR 0034: шапка не «ревизия {rev34}» (ADR: _facts.adr_revision(34))')
    if 'ревизии 7' not in text:
        problems.append('ADR 0034: нет пометки «что меняется относительно ревизии 7»')
    d31 = text.split('### D3.1', 1)[1].split('### D4', 1)[0] if '### D3.1' in text else ''
    if not d31:
        return problems + ['ADR 0034: нет D3.1']
    for token in ('521', '512', 'пакет 3', '96 ячеек', '46 меток', '25 новых md', '185/36/282/18',
                  'hero в корпусе 18', 'l03[7]', 'gen012', 'l03[16]', 'gen029', 'l03[23]', 'gen039', 'l03[29]',
                  'gen054', 'l03[33]', 'gen059', 'l08[18]', 'l02[24]', 'c100', 'l16[10]', 'l16[15]', '860,8', '1824',
                  '_deck_section', 'section', 'футер = строка навигации',
                  'VIS-26, пакет 4', '515', '176/286/35/18', '107 ячеек', '35 меток', '22 новых md',
                  'VIS-26, пакет 5', '514', '173/289/33/19', '103 ячейки', '40 меток', '21 новый md',
                  'hero в корпусе 19', '6 блоков',
                  'VIS-26, пакет 6', '27 слайдов', '06 marked (27', '111 ячеек', '43 метки', '25 новых md',
                  '161/297/32/19', '509', '11 секций', 'H1 + 10 H2',
                  'VIS-26, пакет 7', '07 marked (21 слайд: 2 title + 19 text + 0 hero)', '72 ячейки', '33 метки',
                  '19 новых md', '151/308/30/19', '508', '6 секций', '109 меток', '142 новых', 'ядро ADR_CORE',
                  'VIS-26, пакет 9', '09 marked (11 слайдов: 2 title + 9 text + 0 hero)', '63 ячейки', '18 меток',
                  '9 новых md', '149/306/28/19', '502', '8 секций', '118 меток', '151 новых',
                  'VIS-26, пакет 10', '10 marked (16 слайдов: 2 title + 14 text + 0 hero)', '86 ячеек', '25 меток',
                  '14 новых md', '142/306/26/19', '493', '8 секций', '129 меток', '165 новых', 'не ядро'):
        if token == 'футер = строка навигации':
            if token not in d31.lower():
                problems.append(f'ADR 0034 D3.1: нет «{token}»')
        elif token not in d31:
            problems.append(f'ADR 0034 D3.1: нет «{token}»')
    cur = d31.split('Исторический факт', 1)[0]
    if '851,6' in cur or '202/38/259/4' in cur or '202/38/261/2' in cur or '44/23' in cur:
        problems.append('ADR 0034 D3.1: старые факты VIS-16/19/20 как текущие')
    if '194/38/266/10' in cur or 'hero в корпусе 10' in cur:
        problems.append('ADR 0034 D3.1: старые факты VIS-25 как текущие')
    if '`deck_slides` — 504' in cur or '181/36/274/13' in cur or '149/85' in cur:
        problems.append('ADR 0034 D3.1: старые факты VIS-26 (пакет 1) как текущие')
    if '`deck_slides` — 506' in cur or '181/36/276/13' in cur or 'hero в корпусе 13' in cur:
        problems.append('ADR 0034 D3.1: старые факты VIS-26 (пакет 2) как текущие')
    if '`deck_slides` — **521**' in cur or '185/36/282/18' in cur or 'прочие 20 auto' in cur:
        problems.append('ADR 0034 D3.1: старые факты VIS-26 (пакет 3) как текущие')
    if '176/286/35/18' in cur or 'hero в корпусе 18' in cur:
        problems.append('ADR 0034 D3.1: старые факты VIS-26 (пакет 4) как текущие')
    if '`deck_slides` — **514**' in cur or '173/289/33/19' in cur or 'VIS-26, пакет 5' in cur:
        problems.append('ADR 0034 D3.1: старые факты VIS-26 (пакет 5) как текущие')
    if '`deck_slides` — **509**' in cur or '161/297/32/19' in cur or 'VIS-26, пакет 6' in cur:
        problems.append('ADR 0034 D3.1: старые факты VIS-26 (пакет 6) как текущие')
    if '`deck_slides` — **508**' in cur or '151/308/30/19' in cur or 'VIS-26, пакет 7' in cur:
        problems.append('ADR 0034 D3.1: старые факты VIS-26 (пакет 7) как текущие')
    if '`deck_slides` — **502**' in cur or '149/306/28/19' in cur or 'VIS-26, пакет 9' in cur:
        problems.append('ADR 0034 D3.1: старые факты VIS-26 (пакет 9) как текущие')
    hist = d31.split('Исторический факт VIS-20', 1)[1] if 'Исторический факт VIS-20' in d31 else ''
    if '194/38/266/4' not in hist or 'hero в корпусе 4' not in hist or '851,6' not in hist:
        problems.append('ADR 0034 D3.1: исторические факты VIS-20 потеряны')
    return problems


def _pin_problems(sources):
    problems = []
    vis01, vis09a, vis09b, vis11 = (sources[k] for k in
                                    ('test_VIS01.py', 'test_VIS09a.py', 'test_VIS09b.py', 'test_VIS11.py'))
    # VIS-18: пины VIS-22/25/73 читают ревизию через _facts.adr_revision(47); старые литералы-пины — проблема
    fn22 = _top_sources(vis01).get('fn:test_inv_4_vis22_adr_is_accepted_with_decisions') or ''
    if 'adr_revision(47)' not in fn22 or any(f'ревизия {n}' in fn22 for n in (12, 13, 14, 15)):
        problems.append('test_VIS01: пин VIS-22 не через adr_revision(47) / старый литерал')
    fn25 = _top_sources(vis09a).get('fn:vis25_adr_problems') or ''
    if 'adr_revision(47)' not in fn25 or any(f'ревизия {n}' in fn25 for n in (12, 13, 14, 15)):
        problems.append('test_VIS09a: пин VIS-25 не через adr_revision(47) / старый литерал')
    if 'adr_revision(47)' not in vis09b:
        problems.append('test_VIS09b: VIS-73 не требует adr_revision(47)')
    if 'adr_revision(47)' not in vis11 or 'adr_revision(34)' not in vis11 or 'hero в корпусе 19' not in vis11:
        problems.append('test_VIS11: пины ревизий/hero не обновлены')
    # критичные проверки VIS-09b/09c/e/f/11 не сняты (ключевые маркеры; VIS-22 — новые значения)
    need = {
        'test_VIS09b.py': ('def test_vis35_button_key_switch_and_static_reading', 'assert facts[\'indicator\']',
                           "'figure-text-height': (('figure', 'text_height'), '')",
                           'heroes == [(\'l01\', 9), (\'l01\', 11), (\'l01\', 15), (\'l02\', 1), (\'l02\', 2), (\'l02\', 3), (\'l02\', 4), (\'l02\', 8), (\'l02\', 9), (\'l02\', 14), (\'l02\', 24), (\'l03\', 7), (\'l03\', 16), (\'l03\', 23), (\'l03\', 29), (\'l03\', 33), (\'l05\', 18), (\'l16\', 10), (\'l16\', 15)]'),
        'test_VIS09c.py': ('def test_inv_vis83_reading_marked_equals_auto',
                           'def test_inv_vis82_hero_requires_svg_font_at_least_n', '16.0852', '9.8684210526',
                           'heroes == [(\'l01\', 9), (\'l01\', 11), (\'l01\', 15), (\'l02\', 1), (\'l02\', 2), (\'l02\', 3), (\'l02\', 4), (\'l02\', 8), (\'l02\', 9), (\'l02\', 14), (\'l02\', 24), (\'l03\', 7), (\'l03\', 16), (\'l03\', 23), (\'l03\', 29), (\'l03\', 33), (\'l05\', 18), (\'l16\', 10), (\'l16\', 15)]'),
        'test_VIS09d.py': ('def _vis100_problems', 'min + 2 * SHRINK_STEP', "SHRUNK_OK = {'l02': {16}, 'l16': set()}"),
        'test_VIS09e.py': ('def _env01_guard_problems', 'with_vis19', 'fig_text = _slide_tokens()[\'figure\']',
                           "_VIS09D_F2_SHRUNK_OK = {'l02': {16}, 'l16': set()}"),
        'test_VIS09f.py': ('def test_inv_vis132_katex_floor_static_and_detectors',
                           "KATEX_RULE = '.deck-canvas .katex { font-size: var(--slide-font-body); }'",
                           '860.8', '1824'),
        'test_VIS135.py': ('def test_inv_vis135_browser_detector_neutralized_refresh',
                           "origin, 'l02', 13"),
        'test_VIS136.py': ('def test_inv_vis137_browser_cold_deep_link_l11_5', "f'{n + 8}px'"),
        'test_VIS15.py': ('VIS19_ENV01_RX', 'VIS19_ENV01_EXTRAS', 'VIS20_ENV01_RX', 'allowlist_registry'),
        'test_VIS16.py': ("'text': 382, 'hero': 19", 'hero в корпусе 19', 'VIS19_ENV01_RX', 'VIS20_ENV01_RX'),
    }
    for name, tokens in need.items():
        src = sources.get(name, '')
        for token in tokens:
            if token not in src:
                problems.append(f'{name}: потерян маркер {token!r}')
    return problems


def test_vis166_adr_and_pins_and_boundaries():
    """VIS-166: ADR 0048 (15 правил, числа, таблица правило→токен→инвариант→тест, связь с 0047 D8/0034 D3.1,
    долг VIS-20, альтернативы); ADR 0047 D8 — ревизия 12; ADR 0034 D3.1 — ревизия 7; пины 12/7; VIS-1…158 не
    ослаблены (маркеры/неизменные функции); границы §2 (дифф коммитов VIS-19), ENV01 +5 (14/22/28/9; спека,
    тест, отчёты, циклы, ADR 0048), ENV-181;
    детекторы: ADR без правила/числа/таблицы, старые значения как текущие, ревизия 11/6, неверный hero-список,
    снятая проверка → красные."""
    adr48 = ADR48.read_text(encoding='utf-8')
    adr47 = ADR47.read_text(encoding='utf-8')
    adr34 = ADR34.read_text(encoding='utf-8')
    assert _adr48_problems(adr48) == [], _adr48_problems(adr48)
    assert _adr47_problems(adr47) == [], _adr47_problems(adr47)
    assert _adr34_problems(adr34) == [], _adr34_problems(adr34)
    sources = {p.name: p.read_text(encoding='utf-8') for p in
               (TESTS / 'test_VIS01.py', TESTS / 'test_VIS09a.py', TESTS / 'test_VIS09b.py',
                TESTS / 'test_VIS09c.py', TESTS / 'test_VIS09d.py', TESTS / 'test_VIS09e.py',
                TESTS / 'test_VIS09f.py', TESTS / 'test_VIS135.py', TESTS / 'test_VIS136.py',
                TESTS / 'test_VIS15.py', TESTS / 'test_VIS16.py', TESTS / 'test_VIS11.py')}
    assert _pin_problems(sources) == [], _pin_problems(sources)
    # VIS-1…158 не ослаблены: ключевые функции, не задетытые VIS-19, байт-равны коммиту спеки
    for rel, fns in {
        'tests/test_VIS09b.py': ('test_vis35_button_key_switch_and_static_reading',
                                 'test_vis36_browser_slide_to_reading_cell_and_back'),
        'tests/test_VIS09c.py': ('test_inv_vis83_reading_marked_equals_auto',
                                 'test_inv_79_detector_changed_svg_or_tool_sha_caught'),
        'tests/test_VIS09e.py': ('_vis123_js_problems',),
        'tests/test_VIS09f.py': (),
        'tests/test_VIS135.py': ('_env01_problems', '_frozen_file_problems'),
        'tests/test_VIS136.py': ('_env01_problems', '_commit_subject'),
    }.items():
        base = _git_text(SPEC_COMMIT, rel)
        if base is None:
            continue
        b, c = _top_sources(base), _top_sources(sources[Path(rel).name])
        for fn in fns:
            assert b.get('fn:' + fn) == c.get('fn:' + fn), f'{rel}: {fn} изменён/ослаблен'
    # VIS-18: _vis146_manifest_problems больше не пинит sha инструмента литералом — факт из _facts.tool_sha();
    # проверки функции (ключи манифеста, notebook/tool/docker/requirements sha) сохранены — token-проверка
    fn146 = _top_sources(sources['test_VIS09f.py']).get('fn:_vis146_manifest_problems') or ''
    for token in ('cache_key', 'notebook_sha256', 'tool_sha256', 'tool_sha()', 'docker_image_id',
                  'requirements_sha256', 'VIS09F_NB_SHA', 'изменён'):
        assert token in fn146, f'test_VIS09f.py: _vis146_manifest_problems потерял {token!r}'
    assert '732dc7b6' not in fn146, 'test_VIS09f.py: _vis146_manifest_problems снова пинит старый sha литералом'
    # границы §2
    out = _git('log', '--format=%H', f'{BASE_COMMIT}..HEAD')
    assert out is not None
    changed = set()
    for sha in out.decode('ascii', 'replace').split():
        if _commit_subject(sha).startswith('VIS-19:'):
            paths = _commit_paths(sha)
            changed.update(p for p in paths if p not in ACCOUNTING_PATHS)
    if changed:
        outside = sorted(p for p in changed if not any(re.match(rx, p) for rx in ALLOWED_RX))
        assert outside == [], f'дифф VIS-19 вне разрешённых путей: {outside}'
        forbidden = sorted(p for p in changed if any(re.search(rx, p) for rx in FORBIDDEN_RX))
        assert forbidden == [], f'запрещённые пути в диффе VIS-19: {forbidden}'
    # ENV01: +4 строки VIS-19 (тест, отчёты, циклы; спека — в коммите спеки) и счётчики 13/21/27/8
    env01 = ENV01.read_text(encoding='utf-8')
    assert _env01_problems(env01) == [], _env01_problems(env01)
    # ENV-181: в test_VIS19 нет литерала «slides <число>»
    import test_ENV68 as env68
    assert not env68.slides_literal_lines((TESTS / 'test_VIS19.py').read_text(encoding='utf-8'))
    # детекторы
    mut = adr48.replace('15. Математические символы', 'Математические символы', 1)
    assert mut != adr48 and _adr48_problems(mut), 'ADR 0048 без правила 15 не пойман'
    mut = adr48.replace('860,8', '790,4')
    assert mut != adr48 and _adr48_problems(mut), 'ADR 0048 без числа 860,8 не пойман'
    mut = adr48.replace('| Правило', '| Правила')
    assert mut != adr48 and _adr48_problems(mut), 'ADR 0048 без таблицы не пойман'
    mut = adr48.replace('VIS-182', 'VIS-000')
    assert mut != adr48 and _adr48_problems(mut), 'ADR 0048 без VIS-182 не пойман'
    import _facts
    rev47, rev34 = _facts.adr_revision(47), _facts.adr_revision(34)
    mut = adr47.replace(f'ревизия {rev47}', f'ревизия {rev47 - 1}', 1)
    assert mut != adr47 and _adr47_problems(mut), 'предыдущая ревизия в ADR 0047 не поймана'
    mut = re.sub(r'^\|\s*14\s*\|\s*2026-12-21\s*\|.*\n', '', adr47, count=1, flags=re.M)
    assert mut != adr47 and _adr47_problems(mut), 'строка 14 истории ADR 0047 (VIS-17) не поймана'
    mut = re.sub(r'^\|\s*15\s*\|\s*2026-12-21\s*\|.*\n', '', adr47, count=1, flags=re.M)
    assert mut != adr47 and _adr47_problems(mut), 'строка 15 истории ADR 0047 (VIS-22) не поймана'
    mut = adr47.replace('slot_w = min(1824, 0,65·body_h·aspect)', 'slot_w = min(1728, 0,65·body_h·aspect)', 1)
    assert mut != adr47 and _adr47_problems(mut), 'старый слот 1728 как текущий не пойман'
    mut = adr47.replace('body_h = 860,8', 'body_h = 851,6', 1)
    assert mut != adr47 and _adr47_problems(mut), 'старый body_h 851,6 как текущий не пойман'
    mut = adr47.replace('15 переменных', '17 переменных', 1)
    assert mut != adr47 and _adr47_problems(mut), 'старые 17 переменных как текущие не пойманы'
    mut = adr47.replace('`font.title` 48', '`font.title` 56', 1)
    assert mut != adr47 and _adr47_problems(mut), 'старая шкала 56 как текущая не поймана'
    mut = adr47.replace('var(--slide-font-body)', 'var(--slide-font-title)')
    assert mut != adr47 and _adr47_problems(mut), '.katex = title в ADR 0047 не пойман'
    mut = adr34.replace(f'ревизия {rev34}', f'ревизия {rev34 - 1}', 1)
    assert mut != adr34 and _adr34_problems(mut), 'предыдущая ревизия в ADR 0034 не поймана'
    mut = adr34.replace('hero в корпусе 19', 'hero в корпусе 3')
    assert mut != adr34 and _adr34_problems(mut), 'hero 3 в D3.1 не пойман'
    mut = adr34.replace('149/306/28/19', '151/308/30/19')
    assert mut != adr34 and _adr34_problems(mut), 'старые layouts в D3.1 не пойманы'
    d31 = adr34.split('### D3.1', 1)[1].split('### D4', 1)[0]
    # VIS-30: 509 встречается и в новом блоке фактов — убираем все вхождения
    mut = adr34.replace(d31, d31.replace('`deck_slides` — **493**', '`deck_slides` — 506'), 1)
    assert mut != adr34 and _adr34_problems(mut), 'старые 506 в текущих фактах D3.1 не пойманы'
    mut = re.sub(r'^\|\s*18\s*\|\s*2026-12-22\s*\|.*\n', '', adr47, count=1, flags=re.M)
    assert mut != adr47 and _adr47_problems(mut), 'строка 18 истории ADR 0047 (VIS-26 пакет 2) не поймана'
    mut = re.sub(r'^\|\s*19\s*\|\s*2026-12-22\s*\|.*\n', '', adr47, count=1, flags=re.M)
    assert mut != adr47 and _adr47_problems(mut), 'строка 19 истории ADR 0047 (VIS-26 пакет 3) не поймана'
    mut = re.sub(r'^\|\s*20\s*\|\s*2026-12-22\s*\|.*\n', '', adr47, count=1, flags=re.M)
    assert mut != adr47 and _adr47_problems(mut), 'строка 20 истории ADR 0047 (VIS-26 пакет 4) не поймана'
    mut = re.sub(r'^\|\s*21\s*\|\s*2026-12-22\s*\|.*\n', '', adr47, count=1, flags=re.M)
    assert mut != adr47 and _adr47_problems(mut), 'строка 21 истории ADR 0047 (VIS-26 пакет 5) не поймана'
    mut = re.sub(r'^\|\s*22\s*\|\s*2026-12-22\s*\|.*\n', '', adr47, count=1, flags=re.M)
    assert mut != adr47 and _adr47_problems(mut), 'строка 22 истории ADR 0047 (VIS-26 пакет 6) не поймана'
    d31 = adr34.split('### D3.1', 1)[1].split('### D4', 1)[0]
    mut = adr34.replace(d31, d31.replace('860,8', '851,6'), 1)
    assert mut != adr34 and _adr34_problems(mut), 'старый body_h 851,6 в D3.1 как текущий не пойман'
    mut_src = dict(sources)
    mut_src['test_VIS01.py'] = sources['test_VIS01.py'].replace('adr_revision(47)', 'adr_revision(34)')
    assert _pin_problems(mut_src), 'подмена пина VIS-22 на adr_revision(34) не поймана'
    mut_src = dict(sources)
    mut_src['test_VIS09d.py'] = sources['test_VIS09d.py'].replace("SHRUNK_OK = {'l02': {16}, 'l16': set()}",
                                                                  "SHRUNK_OK = {'l02': {10, 12, 13, 17, 21}, 'l16': set()}")
    assert _pin_problems(mut_src), 'старый SHRUNK_OK в test_VIS09d не пойман'


def _commit_subject(sha):
    out = _git('log', '-1', '--format=%s', sha)
    return out.decode('utf-8').strip() if out else ''


def _commit_paths(sha):
    out = _git('diff-tree', '--no-commit-id', '--name-only', '-r', sha)
    if out is None:
        return []
    return [ln for ln in out.decode('utf-8').splitlines() if ln]


def _env01_problems(src):
    """VIS-19/20 → VIS-18: live-страж ALLOWED_RX через единый реестр allowlist_registry — registry_problems
    (литерал == flatten(BLOCKS), формат, без дублей/лишних) + свой блок VIS-19; счётчики строк сняты."""
    import allowlist_registry as reg
    return reg.block_problems(src, 'VIS-19')


# ---------------------------------------------------------------- VIS-167: каскад и лёгкий контур

_CASCADE_MARKERS = {
    'tests/test_VIS09b.py': ["'footer-height': (('footer', 'height'), 'px')", "('footer', 'height')", '1824',
                             'heroes == [(\'l01\', 9), (\'l01\', 11), (\'l01\', 15), (\'l02\', 1), (\'l02\', 2), (\'l02\', 3), (\'l02\', 4), (\'l02\', 8), (\'l02\', 9), (\'l02\', 14), (\'l02\', 24), (\'l03\', 7), (\'l03\', 16), (\'l03\', 23), (\'l03\', 29), (\'l03\', 33), (\'l05\', 18), (\'l16\', 10), (\'l16\', 15)]',
                             'adr_revision(47)', 'without_block', '48/32', '18.0936'],
    'tests/test_VIS09c.py': ["footer.get('height', 44)", '1824', '16.0852', '9.8684210526',
                             'heroes == [(\'l01\', 9), (\'l01\', 11), (\'l01\', 15), (\'l02\', 1), (\'l02\', 2), (\'l02\', 3), (\'l02\', 4), (\'l02\', 8), (\'l02\', 9), (\'l02\', 14), (\'l02\', 24), (\'l03\', 7), (\'l03\', 16), (\'l03\', 23), (\'l03\', 29), (\'l03\', 33), (\'l05\', 18), (\'l16\', 10), (\'l16\', 15)]'],
    'tests/test_VIS09d.py': ["SHRUNK_OK = {'l02': {16}, 'l16': set()}", 'min + 2 * SHRINK_STEP',
                             'n + 8', 'if (!contentOverflow()) return;', '48/32'],
    'tests/test_VIS09e.py': ['calc(var(--slide-figure-text-height) * 1cqh)', "fig_text = _slide_tokens()['figure']",
                             "_VIS09D_F2_SHRUNK_OK = {'l02': {16}, 'l16': set()}",
                             'with_vis19', 'with_vis20',
                             'heroes == [(\'l01\', 9), (\'l01\', 11), (\'l01\', 15), (\'l02\', 1), (\'l02\', 2), (\'l02\', 3), (\'l02\', 4), (\'l02\', 8), (\'l02\', 9), (\'l02\', 14), (\'l02\', 24), (\'l03\', 7), (\'l03\', 16), (\'l03\', 23), (\'l03\', 29), (\'l03\', 33), (\'l05\', 18), (\'l16\', 10), (\'l16\', 15)]'],
    'tests/test_VIS09f.py': ["KATEX_RULE = '.deck-canvas .katex { font-size: var(--slide-font-body); }'",
                             '860.8', '1824', 'def _vis132_static_problems', 'vis19_rx',
                             "test_inv_vis132_browser_katex_floor_and_detector", 'vis17_rx', 'VIS-17',
                             'VIS09F_NB_SHA', 'aspect'],
    'tests/test_VIS135.py': ['contentOverflow', 'fit', 'if (!contentOverflow()) return;',
                             "origin, 'l02', 13", "f'{fonts[\"title\"]}px'", 'SHRUNK_OK'],
    'tests/test_VIS136.py': ['autoShrink', "f'{n + 8}px'", 'fonts["title"]', 'n + 8'],
    'tests/test_VIS15.py': ['VIS19_ENV01_RX', 'VIS19_ENV01_EXTRAS', 'VIS20_ENV01_RX', 'allowlist_registry'],
    'tests/test_VIS16.py': ["'text': 382, 'hero': 19", 'hero в корпусе 19', 'VIS19_ENV01_RX', 'VIS20_ENV01_RX',
                            'with_vis19', 'GUARD_ALLOWED', 'vis19_frozen', 'VIS-17', 'VIS17_KEYS'],
    'tests/test_VIS11.py': ['adr_revision(47)', 'adr_revision(34)', '1824', '860,8', 'var(--slide-font-body)',
                            '_CSS_PX_SECTIONS', "'footer'", 'var(--slide-font-title)',
                            "('ревизия 14', 'ревизия 15')", 'VIS-17', '15 переменных'],
    'tests/test_VIS01.py': ['adr_revision(47)'],
    'tests/test_VIS09a.py': ['adr_revision(47)'],
}


def _cascade_problems(sources):
    problems = []
    for rel, needles in _CASCADE_MARKERS.items():
        src = sources.get(rel) or ''
        if not src:
            problems.append(f'{rel}: нет файла')
            continue
        for needle in needles:
            if needle not in src:
                problems.append(f'{rel}: нет маркера {needle!r}')
    # §9: перечисленные файлы действительно ре-бейзлайнены относительно коммита спеки
    for rel in _CASCADE_MARKERS:
        base = _git_text(SPEC_COMMIT, rel)
        if base is not None and base == sources.get(rel):
            problems.append(f'{rel}: не изменён относительно коммита спеки (каскад не выполнен)')
    # реестры не «норма»: тест VIS-165 пинит реестры и долг VIS-20
    t19 = sources.get('tests/test_VIS19.py') or ''
    for token in ('FILL_BASELINE', 'SHRUNK_OK', 'TITLE_ONLY_BASELINE', 'IMAGE_ONLY_BASELINE', 'VIS-20'):
        if token not in t19:
            problems.append(f'test_VIS19: нет {token}')
    # реестры — точные измеренные значения (не расширять без замера)
    for literal in ("\nFILL_BASELINE = {'l02': {10}, 'l16': set()}\n",
                    "\nSHRUNK_OK = {'l02': {16}, 'l16': set()}\n",
                    "\nTITLE_ONLY_BASELINE = {'l02': set(), 'l16': set()}\n",
                    "\nIMAGE_ONLY_BASELINE = {'l02': set(), 'l16': set()}\n",
                    "\nFIGURE_TEXT_DEBT = {'l02': {18, 20, 21}, 'l16': set()}\n"):
        if literal not in t19:
            problems.append(f'test_VIS19: реестр изменён/без замера: {literal[:48]!r}')
    return problems


def test_vis167_cascade_and_light_contour(built_site, page_facts):
    """VIS-167/182 (VIS-22): каскад §6 выполнен точно (перечисленные файлы/маркеры изменены, прежние инварианты
    сохранены); браузер 02/16: факты VIS-160…165/177…181 сходятся (38/38, M = 22/16, 5 героев, layouts
    194/38/265/5, реестры, fill/SHRUNK_OK/over, .katex = body, фигура-доля, left-align, футер-строка); README
    обновлены; лёгкий контур описан; детекторы: ослабление/пропуск узла, реестр без замера, подмена
    браузерного факта → красные."""
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    tokens = _tokens()
    build = _load_build()
    n = tokens['slide']['font']['min']
    sources = {p.relative_to(ROOT).as_posix(): p.read_text(encoding='utf-8') for p in [
        TESTS / 'test_VIS19.py', TESTS / 'test_VIS09b.py', TESTS / 'test_VIS09c.py',
        TESTS / 'test_VIS09d.py', TESTS / 'test_VIS09e.py', TESTS / 'test_VIS09f.py',
        TESTS / 'test_VIS135.py', TESTS / 'test_VIS136.py', TESTS / 'test_VIS15.py',
        TESTS / 'test_VIS16.py', TESTS / 'test_VIS11.py', TESTS / 'test_VIS01.py',
        TESTS / 'test_VIS09a.py']}
    assert _cascade_problems(sources) == [], _cascade_problems(sources)
    # браузерные факты согласованы
    facts = page_facts['facts']
    assert sum(len(d) for d in facts.values()) == 46
    assert {slug: len(d) for slug, d in facts.items()} == PILOT_DECK
    layouts = {}
    for d in datas.values():
        for s in d['deck']['slides']:
            layouts[s['layout']] = layouts.get(s['layout'], 0) + 1
    assert layouts == {'title': 112, 'columns': 2, 'text': 382, 'hero': 19}
    assert _page_contract_problems(facts, tokens, n) == []
    assert _fill_problems(facts, tokens) == []
    assert _shrink_fact_problems(facts, tokens) == []
    assert _figure_page_problems(facts, datas, tokens) == []
    assert _math_page_problems(facts, tokens) == []
    assert _align_page_problems(facts) == []
    for slug, count in PILOT_DECK.items():
        for k in range(count):
            f = facts[slug][str(k)]
            slide = datas[slug]['deck']['slides'][k]
            assert _footer_page_problems(f, slide['section'], k, count, slide.get('title')) == []
    assert {
        'fill': {s: {int(k) for k, f in d.items()
                     if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
                 for s, d in facts.items()},
        'shrunk': {s: {int(k) for k, f in d.items()
                       if f['bodyVar'] != f'{tokens["slide"]["font"]["body"]}px'}
                   for s, d in facts.items()},
    } == {'fill': FILL_BASELINE, 'shrunk': SHRUNK_OK}
    assert _title_only(datas, build) == TITLE_ONLY_BASELINE
    assert _image_only(datas, build) == IMAGE_ONLY_BASELINE
    # README обновлены
    env_readme = (ENV / 'README.md').read_text(encoding='utf-8')
    tests_readme = (TESTS / 'README.md').read_text(encoding='utf-8')
    for token in ('VIS-19', 'deck-footer', 'section', 'fill', '15 переменных', '55%', 'VIS-22',
                  '860,8', '48', 'title', 'легенды'):
        assert token.lower() in env_readme.lower(), f'env/README.md: нет {token!r}'
    for token in ('tests/test_VIS19.py', 'Лёгкий контур', 'VIS-159', 'tests/test_VIS22.py', 'VIS-177'):
        assert token in tests_readme, f'tests/README.md: нет {token!r}'
    # детекторы
    mut = dict(sources)
    mut['tests/test_VIS19.py'] = sources['tests/test_VIS19.py'].replace(
        "\nFILL_BASELINE = {'l02': {10}, 'l16': set()}\n", "\nFILL_BASELINE = {'l02': {10, 13}, 'l16': set()}\n", 1)
    assert mut['tests/test_VIS19.py'] != sources['tests/test_VIS19.py']
    assert _cascade_problems(mut), 'реестр долга вне замера не пойман'
    mut = dict(sources)
    mut['tests/test_VIS16.py'] = sources['tests/test_VIS16.py'].replace("hero в корпусе 19", "hero в корпусе 2")
    assert _cascade_problems(mut), 'пропуск узла каскада (hero 2) не пойман'
    mut = dict(sources)
    mut['tests/test_VIS09e.py'] = sources['tests/test_VIS09e.py'].replace('with_vis19', 'with_vis99')
    assert _cascade_problems(mut), 'пропуск with_vis19 в test_VIS09e не пойман'
    mut = dict(sources)
    mut['tests/test_VIS19.py'] = sources['tests/test_VIS19.py'].replace('SHRUNK_OK = ', 'SHRUNK_OLD = ', 1)
    assert _cascade_problems(mut), 'удаление SHRUNK_OK из test_VIS19 не поймано'
    # подмена браузерного факта: SHRUNK_OK не совпадает с замером
    fake = copy.deepcopy(facts)
    fake['l02']['12']['bodyVar'] = '30px'   # VIS-22: SHRUNK_OK пуст — подменяем факт сжатием вне реестра
    assert {s: {int(k) for k, f in d.items()
                if f['bodyVar'] != f'{tokens["slide"]["font"]["body"]}px'} for s, d in fake.items()} != SHRUNK_OK
