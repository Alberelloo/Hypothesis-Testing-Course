"""VIS-136 — слайды: индикатор `.deck-overflow` не показывается до `document.fonts.status === 'loaded'`.

Спека `specs/VIS-136.md`. Причина дефекта: `renderSlide()` создаёт пометку `.deck-overflow` по замеру на
fallback-шрифте до загрузки шрифтов (`font-display: swap`), поэтому на холодном deep-link индикатор
мигает. Исправление (Т.1): условие пометки — `contentOverflow() && (!document.fonts ||
document.fonts.status === 'loaded')`; после `fonts.ready`/`loadingdone` существующий
`refreshSlideAfterFonts()` вызывает `renderSlide()`, и пометка создаётся по факту на загруженных шрифтах.

Инварианты:
  VIS-137 (структурный + браузерный + детекторы)  условие в `renderSlide()` до создания `.deck-overflow`
        и до `awaitSlideFonts();`, `autoShrink`/`contentOverflow`/`fit` и три функции VIS-135 байт-равны
        базе `c8ed12f`; база `c8ed12f` страж не проходит; мутанты (показ до `ready`, `&& false`, удаление
        `contentOverflow()` из условия) — красные. Холодный 16-14 (свежий профиль, cache off, метрики
        1280×900 до навигации, шрифты придержаны, без resize): до `ready` `fonts == 'loading'`,
        индикатора нет, переполнение реально (`contentBottom > bodyClientHeight + 1`); после `ready`
        title 2N, body N, 0 переполнения, индикатор false, URL сохранён. Холодный 02-19: до `ready`
        индикатора нет; после `ready` title−4/body−4 (60/32), 0 переполнения, индикатор false. Холодный
        02-1: до `ready` индикатора нет; после `ready` переполнение остаётся, индикатор true. Тёплый
        путь «чтение → Слайды» (02-1 и l17[7]): индикатор true. Поведенческие детекторы: показ до
        `ready` (16-14) и «никогда не показывать» (02-1) — красные.
  VIS-138 (границы + стражи)  дифф коммитов `VIS-136:` (окно от коммита, добавившего `specs/VIS-136.md`,
        без чисто учётных коммитов) ⊆ разрешённых путей, обязательные пути в диффе; `tests/test_VIS09d.py`
        байт-равен базе; `tests/test_VIS09b.py` изменён только в `_open_slide` (`_FONT_FACTS_JS` и
        VIS-28/29 байт-равны 7edd436); `tests/test_VIS09e.py`/`tests/test_VIS09f.py` изменены только в
        разрешённых Т.3 местах с точными множествами; `tests/test_ENV01.py` — +8/-0 от 7edd436 и +14/-0
        от 8ebcf37, блоки VIS-09e/09f/135/136 по одному разу, ровно 4 шаблона VIS-136; мутанты —
        красные. Ноутбуки, `figures/**`, `design/**`, `env/**` (кроме `deck.js`), CSS, ADR, чужие
        спеки/тесты, бэклог/PROGRESS в дифф не входят.

Ожидаемые кегли — из `design/tokens.json` (`slide.font`); литерал N — дефект. Браузерные проверки —
headless Chrome/Edge по CDP (`test_ENV26`), без браузера — skip. Свои helper'ы; helper'ы других
VIS-тестов не импортируются; импорта сборщика сайта нет. Факты — в `site_out/vis136/` (ignored).
Тест не содержит литерала числа слайдов (ENV-181).
"""
import ast
import difflib
import json
import re
import shutil
import subprocess
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
ENV = ROOT / 'env'
DECK_JS = ENV / 'js' / 'deck.js'
TOKENS = ROOT / 'design' / 'tokens.json'
TESTS = ROOT / 'tests'
BASE = 'c8ed12f'  # база VIS-136: закрытие VIS-135; autoShrink/contentOverflow/fit и VIS-135-функции равны ей
PRE_F2 = '1ab6539'  # снимок перед VIS-09f f2: исторические стражи читают субъекты отсюда, не из живого дерева
TASK_TOPIC_RX = re.compile(r'^VIS-136:')
OLD_BASE = '7edd436'  # база VIS-135; для ограниченных проверок test_VIS09b/e/f
ENV01_BASE_09F = '8ebcf37'

# VIS-138: разрешённые пути задачи (specs/VIS-136.md, «Границы»).
ALLOWED_RX = [
    r'^specs/VIS-136\.md$',
    r'^env/js/deck\.js$',
    r'^tests/test_VIS136\.py$',
    r'^tests/test_VIS135\.py$',
    r'^tests/test_VIS09b\.py$',
    r'^tests/test_VIS09e\.py$',
    r'^tests/test_VIS09f\.py$',
    r'^tests/test_ENV01\.py$',
    r'^tests/README\.md$',
    r'^reports/(coder|tester|reviewer)-VIS-136\.md$',
    r'^reports/cycles/VIS-136-.*\.json$',
    r'^site_out/vis136/',
]
FORBIDDEN_RX = [
    r'^1\. Дизайн и анализ экспериментов/.+\.ipynb$',
    r'^figures/', r'^design/', r'^course_viz/', r'^site/', r'^site_build/', r'^research/',
    r'^env/(?!js/deck\.js$)',
    r'^docs/decisions/',
    r'^IMPROVEMENT-BACKLOG\.md$', r'^docs/PROGRESS\.md$',
    r'^tests/test_VIS09d\.py$', r'^tests/test_AI_core_untouched\.py$',
    r'^specs/(?!VIS-136\.md$)',
    r'^reports/(?!(coder|tester|reviewer)-VIS-136\.md$|cycles/VIS-136-.*\.json$)',
]
REQUIRED_PATHS = (
    'env/js/deck.js', 'tests/test_VIS136.py', 'tests/test_VIS135.py', 'tests/test_VIS09b.py',
    'tests/test_VIS09e.py', 'tests/test_VIS09f.py', 'tests/test_ENV01.py', 'tests/README.md',
    'reports/coder-VIS-136.md',
)
ACCOUNTING_PATHS = {'IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md', 'specs/VIS-136.md'}

VIS136_RX = [
    r'^specs/VIS-136\.md$',
    r'^tests/test_VIS136\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-136\.md$',
    r'^reports/cycles/VIS-136-.*\.json$',
]
VIS135_BLOCK = [
    r'^specs/VIS-135\.md$',
    r'^tests/test_VIS135\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-135\.md$',
    r'^reports/cycles/VIS-135-.*\.json$',
]
VIS09E_BLOCK = [
    r'^specs/VIS-09e\.md$',
    r'^tests/test_VIS09e\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-09e\.md$',
    r'^reports/cycles/VIS-09e-.*\.json$',
]
VIS09F_BLOCK = [
    r'^specs/VIS-09f\.md$',
    r'^tests/test_VIS09f\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-09f\.md$',
    r'^reports/cycles/VIS-09f-.*\.json$',
]
CONDITION = ("if (contentOverflow() && (!document.fonts || "
             "document.fonts.status === 'loaded')) {")


# ---------------------------------------------------------------- общие помощники

def _tokens():
    return json.loads(TOKENS.read_text(encoding='utf-8'))


def _slide_fonts():
    return _tokens()['slide']['font']


def _min_font():
    """N = slide.font.min из tokens.json (литерал N — дефект)."""
    return _slide_fonts()['min']


def _save_fact(name, payload):
    out = ROOT / 'site_out' / 'vis136'
    out.mkdir(parents=True, exist_ok=True)
    (out / name).write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding='utf-8')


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


def _flat(text):
    return re.sub(r'\s+', ' ', text or '')


def _js_function_body(js, name):
    """Тело JS-функции `name` (включая фигурные скобки); None, если функции нет."""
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


def _line_diff_counts(base_src, cur_src):
    diff = list(difflib.unified_diff(base_src.splitlines(), cur_src.splitlines(), lineterm=''))
    added = sum(1 for ln in diff if ln.startswith('+') and not ln.startswith('+++'))
    removed = sum(1 for ln in diff if ln.startswith('-') and not ln.startswith('---'))
    return added, removed


def _allowed_rx_list(src):
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'ALLOWED_RX'
                                                for t in node.targets):
            return list(ast.literal_eval(node.value))
    return None


def _top_sources(src):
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


def _const_value(src, name):
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name
                                                for t in node.targets):
            try:
                return ast.literal_eval(node.value)
            except (ValueError, SyntaxError):
                return None
    return None


# ---------------------------------------------------------------- VIS-137: структурный страж

def _structure_problems(js, base_js):
    """VIS-137 (VIS-19): условие шрифтов в renderSlide до .deck-overflow и awaitSlideFonts(); байт-равенство
    contentOverflow/fit и трёх функций VIS-135 базе c8ed12f; autoShrink разрешено менять (полы VIS-19)."""
    problems = []
    for name in ('contentOverflow', 'fit',
                 'refreshSlideAfterFonts', 'awaitSlideFonts', 'watchSlideFonts'):
        base_body = _js_function_body(base_js, name)
        cur_body = _js_function_body(js, name)
        if base_body is None:
            problems.append(f'в базе {BASE} нет функции {name}()')
        elif cur_body != base_body:
            problems.append(f'{name}() изменена относительно {BASE}')
    if _js_function_body(js, 'autoShrink') is None:
        problems.append('deck.js: нет autoShrink()')
    render = _js_function_body(js, 'renderSlide') or ''
    if CONDITION not in render:
        problems.append('renderSlide: нет условия contentOverflow() && '
                        "(!document.fonts || document.fonts.status === 'loaded')")
    else:
        cond_pos = render.index(CONDITION)
        shrink_pos = render.find('autoShrink();')
        if shrink_pos < 0 or shrink_pos > cond_pos:
            problems.append('renderSlide: autoShrink(); должен стоять до условия переполнения')
        mark = render.find('deck-overflow')
        if mark < 0 or mark < cond_pos:
            problems.append('renderSlide: условие должно стоять до создания .deck-overflow')
        await_pos = render.find('awaitSlideFonts();')
        if await_pos < 0:
            problems.append('renderSlide: нет вызова awaitSlideFonts();')
        elif await_pos < cond_pos:
            problems.append('renderSlide: awaitSlideFonts(); должен стоять после условия')
    if 'location.reload' in js:
        problems.append('deck.js: перерисовка не должна вызывать location.reload')
    for name in ('renderSlide', 'refreshSlideAfterFonts', 'awaitSlideFonts', 'watchSlideFonts'):
        if 'setTimeout' in (_js_function_body(js, name) or ''):
            problems.append(f'{name}(): таймаут-фолбэк не вводится')
    return problems


def test_inv_vis137_structure_and_mutants():
    """VIS-137: структурный страж не вакуумен; мутанты (показ до ready, «никогда не показывать»,
    удаление contentOverflow() из условия) — красные; autoShrink/contentOverflow/fit и функции VIS-135
    байт-равны c8ed12f."""
    js = DECK_JS.read_text(encoding='utf-8')
    base_js = _git_text(f'{BASE}:env/js/deck.js')
    assert base_js, f'не читается база {BASE}: env/js/deck.js'
    assert _structure_problems(js, base_js) == [], _structure_problems(js, base_js)
    # база (до VIS-136) страж не проходит — проверка не вакуумна
    assert _structure_problems(base_js, base_js), 'страж пропускает базу без условия шрифтов'
    assert CONDITION in js
    # мутант 1: показ до ready (старое условие) — красный
    mut = js.replace(CONDITION, 'if (contentOverflow()) {', 1)
    assert mut != js and _structure_problems(mut, base_js), 'показ до ready не пойман'
    # мутант 2: «никогда не показывать» — красный
    mut = js.replace(CONDITION, 'if (contentOverflow() && false) {', 1)
    assert mut != js and _structure_problems(mut, base_js), '«никогда не показывать» не поймано'
    # мутант 3: удаление contentOverflow() из условия — красный
    mut = js.replace(CONDITION, "if ((!document.fonts || document.fonts.status === 'loaded')) {", 1)
    assert mut != js and _structure_problems(mut, base_js), 'удаление contentOverflow() из условия не поймано'
    # мутант 4: условие не про loaded — красный
    mut = js.replace(CONDITION,
                     "if (contentOverflow() && (!document.fonts || document.fonts.status === 'loading')) {", 1)
    assert mut != js and _structure_problems(mut, base_js), 'подмена status === loaded не поймана'
    # мутант 5: правка защищённой функции fit (autoShrink с VIS-19 разрешено менять — проверка VIS-100) — красный
    mut = js.replace('  const k = Math.min(vw / width, vh / height);', '  const k = vw / width;', 1)
    assert mut != js and _structure_problems(mut, base_js), 'правка fit не поймана'
    # мутант 6: правка функции VIS-135 — красный
    refresh = _js_function_body(js, 'refreshSlideAfterFonts')
    assert refresh and '  renderSlide();\n' in refresh
    mut = js.replace(refresh, refresh.replace('  renderSlide();\n', '', 1), 1)
    assert mut != js and _structure_problems(mut, base_js), 'правка refreshSlideAfterFonts не поймана'
    print('VIS-136 structure: OK')


# ---------------------------------------------------------------- VIS-137: браузер (CDP)

def _built_env(built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    return built_site.out / 'env'


def _browser():
    env26 = pytest.importorskip('test_ENV26')
    if not env26._find_browser():
        pytest.skip('нет headless-браузера (Chrome/Edge/Chromium): браузерная проверка пропущена')
    return env26


def _eval_await(env26, cdp, expression, timeout=20):
    res = cdp.call('Runtime.evaluate', {'expression': expression, 'awaitPromise': True,
                                        'returnByValue': True}, timeout=timeout)
    if 'exceptionDetails' in res:
        detail = res['exceptionDetails']
        raise AssertionError(f'ошибка в странице: {detail.get("text")} '
                             f'{(detail.get("exception") or {}).get("description", "")}')
    return res['result'].get('value')


def _settle(env26, cdp):
    """Выдержать ≤2 кадра/200 мс: дать отработать rAF-цепочке и асинхронному пересчёту после шрифтов."""
    _eval_await(env26, cdp,
                'new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(() => resolve(true))))')
    time.sleep(0.2)


_MEASURE_JS = r"""(() => {
  const canvas = document.querySelector('.deck-canvas');
  if (!canvas) return null;
  const cs = getComputedStyle(canvas);
  const body = canvas.querySelector('.deck-body');
  let contentBottom = 0;
  if (body) {
    for (const child of body.children) {
      contentBottom = Math.max(contentBottom, child.offsetTop + child.offsetHeight);
    }
  }
  const stage = document.querySelector('.deck-stage');
  const m = /scale\(([\d.]+)\)/.exec(stage ? (stage.style.transform || '') : '');
  const over = canvas.querySelector('.deck-overflow');
  const titleEl = canvas.querySelector('.deck-title');
  return {
    title: cs.getPropertyValue('--slide-font-title').trim(),
    bodyFont: cs.getPropertyValue('--slide-font-body').trim(),
    contentBottom,
    bodyClientHeight: body ? body.clientHeight : null,
    bodyScrollHeight: body ? body.scrollHeight : null,
    canvasClientHeight: canvas.clientHeight,
    canvasScrollHeight: canvas.scrollHeight,
    indicator: !!over && getComputedStyle(over).display !== 'none',
    search: location.search,
    hash: location.hash,
    k: m ? parseFloat(m[1]) : 1,
    theme: document.documentElement.getAttribute('data-theme'),
    scrollY: window.scrollY,
    titleText: titleEl ? titleEl.textContent : '',
    fonts: document.fonts ? document.fonts.status : 'none',
  };
})()"""


def _measure(env26, cdp):
    value = env26._evaluate(cdp, _MEASURE_JS)
    assert value is not None, 'на странице нет .deck-canvas'
    return value


def _overflow_present(f):
    return (f['contentBottom'] > f['bodyClientHeight'] + 1
            or f['bodyScrollHeight'] > f['bodyClientHeight'] + 1
            or f['canvasScrollHeight'] > f['canvasClientHeight'] + 1)


def _continue_paused(cdp, seen):
    for ev in list(cdp.events):
        if ev.get('method') != 'Fetch.requestPaused':
            continue
        params = ev.get('params') or {}
        rid = params.get('requestId')
        if rid and rid not in seen:
            seen.add(rid)
            cdp.call('Fetch.continueRequest', {'requestId': rid})


def _cold_open(env26, cdp, origin, slug, n_slide, hold_fonts=True):
    """Холодный deep-link: метрики до навигации, cache off, прямой URL; шрифты придержаны до .deck-title."""
    cdp.call('Emulation.setDeviceMetricsOverride',
             {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
    cdp.call('Network.setCacheDisabled', {'cacheDisabled': True})
    seen = set()
    if hold_fonts:
        cdp.call('Fetch.enable', {'patterns': [{'urlPattern': '*vendor/fonts/*.woff2',
                                                'requestStage': 'Request'}]})
    url = f'{origin}/read.html?view=slides&slide={n_slide}#{slug}'
    cdp.call('Page.navigate', {'url': url})
    assert env26._wait(cdp, "document.querySelector('.deck-canvas .deck-title') !== null", timeout=40), \
        'слайд не открылся (нет .deck-title)'
    return seen


def _release_fonts(env26, cdp, seen, timeout=20):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        _continue_paused(cdp, seen)
        status = env26._evaluate(cdp, "document.fonts ? document.fonts.status : 'none'")
        if status == 'loaded':
            _continue_paused(cdp, seen)
            cdp.call('Fetch.disable')
            return True
        time.sleep(0.05)
    return False


def _overflow_env(env_dir, dest):
    """Копия бандла со свидетелем переполнения: в колоде l17 (VIS-26, пакет 17 — marked) слайд 12 «Пересечения
    тестов» заменяется прежним auto-слайдом 17[7] — те же 24 ячейки и 10741 знак markdown (`cell-031`). Так
    сохраняется реальный свидетель VIS-136/137: «чтение → Слайды» с ячейки cell-39 открывает именно слайд 12."""
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(env_dir, dest)
    p = dest / 'data' / 'l17.json'
    d = json.loads(p.read_text(encoding='utf-8'))
    src = d['slides'][7]
    sl = d['deck']['slides'][12]
    assert sl['title'] == src['title'] == 'Пересечения тестов', sl['title']
    sl.update({'layout': 'text', 'cells': list(src['cells']), 'title': src['title'],
               'section': src['title'], 'figures': 0, 'text_chars': 10741, 'fragments': 0})
    p.write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8')
    return dest


def _assert_no_overflow(facts, label):
    assert facts['contentBottom'] <= facts['bodyClientHeight'] + 1, \
        f'{label}: переполнение тела {facts["contentBottom"]} > {facts["bodyClientHeight"]} + 1'
    assert facts['bodyScrollHeight'] <= facts['bodyClientHeight'] + 1, \
        f'{label}: body.scrollHeight {facts["bodyScrollHeight"]} > clientHeight + 1'
    assert facts['canvasScrollHeight'] <= facts['canvasClientHeight'] + 1, \
        f'{label}: canvas.scrollHeight {facts["canvasScrollHeight"]} > clientHeight + 1'


def test_inv_vis137_browser_cold_deep_link_16_14(built_site):
    """VIS-137 (холодный 16-14, VIS-19): до fonts.loaded индикатора нет; 16-14 (426 знаков) на fallback-шрифте
    не переполнен (contentBottom ≤ bodyClientHeight); после fonts.ready — дефолтные title/body из токенов
    (56/32), 0 переполнения, индикатор false, URL сохранён, без resize."""
    env26 = _browser()
    env_dir = _built_env(built_site)
    fonts = _slide_fonts()
    facts = {}
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            seen = _cold_open(env26, cdp, origin, 'l16', 14)
            _settle(env26, cdp)
            before = _measure(env26, cdp)
            assert before['fonts'] == 'loading', f'шрифты не придержаны: {before["fonts"]}'
            assert before['indicator'] is False, f'индикатор виден до fonts.loaded: {before}'
            assert before['contentBottom'] <= before['bodyClientHeight'] + 1, \
                f'16-14 на fallback-шрифте переполнен (факт f2 — без переполнения): {before}'
            assert _release_fonts(env26, cdp, seen), 'шрифты не загрузились после continueRequest'
            assert env26._wait(cdp, "document.fonts.status === 'loaded'", timeout=20), 'fonts.status != loaded'
            _settle(env26, cdp)
            _eval_await(env26, cdp, 'document.fonts.ready.then(() => true)')
            _settle(env26, cdp)
            after = _measure(env26, cdp)
            for key in ('search', 'hash', 'theme', 'scrollY', 'k', 'titleText'):
                assert after[key] == before[key], \
                    f'{key} изменился после пересчёта по шрифтам: {before} -> {after}'
            assert (after['title'], after['bodyFont']) == (f'{fonts["title"]}px', f'{fonts["body"]}px'), \
                f'l16[14]: ожидалось title/body {fonts["title"]}/{fonts["body"]}px (VIS-19), факт {after}'
            assert after['search'] == '?view=slides&slide=14', after['search']
            assert after['hash'] == '#l16', after['hash']
            _assert_no_overflow(after, 'l16[14]')
            assert after['indicator'] is False, f'l16[14]: индикатор после fonts.loaded: {after}'
            facts = {
                'before': {k: before[k] for k in ('title', 'bodyFont', 'contentBottom', 'bodyClientHeight',
                                                  'indicator', 'fonts', 'search', 'hash')},
                'after': {k: after[k] for k in ('title', 'bodyFont', 'contentBottom', 'bodyClientHeight',
                                                'bodyScrollHeight', 'canvasScrollHeight',
                                                'canvasClientHeight', 'indicator', 'search', 'hash', 'k',
                                                'fonts')},
            }
    _save_fact('browser-cold-16-14.json', facts)
    print('VIS-136 cold l16[14]:', facts['after'])


def test_inv_vis137_browser_cold_deep_link_02_19(built_site):
    """VIS-137 (холодный 02-21, бывш. 02-19, VIS-19): до fonts.loaded индикатора нет; после fonts.ready —
    дефолтные title/body из токенов (56/32: слайд влезает без autoShrink), 0 переполнения, индикатор false,
    URL сохранён."""
    env26 = _browser()
    env_dir = _built_env(built_site)
    fonts = _slide_fonts()
    facts = {}
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            seen = _cold_open(env26, cdp, origin, 'l02', 21)
            _settle(env26, cdp)
            before = _measure(env26, cdp)
            assert before['fonts'] == 'loading', f'шрифты не придержаны: {before["fonts"]}'
            assert before['indicator'] is False, f'индикатор виден до fonts.loaded: {before}'
            assert _release_fonts(env26, cdp, seen), 'шрифты не загрузились после continueRequest'
            assert env26._wait(cdp, "document.fonts.status === 'loaded'", timeout=20), 'fonts.status != loaded'
            _settle(env26, cdp)
            _eval_await(env26, cdp, 'document.fonts.ready.then(() => true)')
            _settle(env26, cdp)
            after = _measure(env26, cdp)
            assert (after['title'], after['bodyFont']) == (f'{fonts["title"]}px', f'{fonts["body"]}px'), \
                f'l02[21]: ожидалось title {fonts["title"]}px / body {fonts["body"]}px, факт {after}'
            assert after['search'] == '?view=slides&slide=21', after['search']
            assert after['hash'] == '#l02', after['hash']
            _assert_no_overflow(after, 'l02[21]')
            assert after['indicator'] is False, f'l02[21]: индикатор после fonts.loaded: {after}'
            facts = {
                'before': {k: before[k] for k in ('title', 'bodyFont', 'contentBottom', 'bodyClientHeight',
                                                  'indicator', 'fonts', 'search', 'hash')},
                'after': {k: after[k] for k in ('title', 'bodyFont', 'contentBottom', 'bodyClientHeight',
                                                'bodyScrollHeight', 'canvasScrollHeight',
                                                'canvasClientHeight', 'indicator', 'search', 'hash', 'k',
                                                'fonts')},
            }
    _save_fact('browser-cold-02-21.json', facts)
    print('VIS-136 cold l02[21]:', facts['after'])


def test_inv_vis137_browser_cold_deep_link_l11_5(built_site, tmp_path):
    """VIS-137 (холодный l17[7] — эталон реального переполнения; 10741 знаков, только markdown): до fonts.loaded
    индикатора нет; после fonts.ready переполнение остаётся, индикатор true, URL сохранён. VIS-26, пакет 17:
    колода l17 стала marked (39 слайдов без переполнений), поэтому свидетель — синтетический слайд 12 из
    слайда чтения l17[7] (`cell-031`, те же 24 ячейки и 10741 знак)."""
    env26 = _browser()
    env_dir = _built_env(built_site)
    witness = _overflow_env(env_dir, tmp_path / 'vis136-overflow' / 'env')
    n = _min_font()
    facts = {}
    with env26._static_server(witness) as origin:
        with env26._headless() as cdp:
            seen = _cold_open(env26, cdp, origin, 'l17', 12)
            _settle(env26, cdp)
            before = _measure(env26, cdp)
            assert before['fonts'] == 'loading', f'шрифты не придержаны: {before["fonts"]}'
            assert before['indicator'] is False, f'индикатор виден до fonts.loaded: {before}'
            assert _release_fonts(env26, cdp, seen), 'шрифты не загрузились после continueRequest'
            assert env26._wait(cdp, "document.fonts.status === 'loaded'", timeout=20), 'fonts.status != loaded'
            _settle(env26, cdp)
            _eval_await(env26, cdp, 'document.fonts.ready.then(() => true)')
            _settle(env26, cdp)
            after = _measure(env26, cdp)
            assert after['search'] == '?view=slides&slide=12', after['search']
            assert after['hash'] == '#l17', after['hash']
            assert _overflow_present(after), f'l17[7]: переполнения после fonts.loaded нет: {after}'
            assert after['indicator'] is True, f'l17[7]: индикатор после fonts.loaded не показан: {after}'
            assert (after['title'], after['bodyFont']) == (
                f'{n + 8}px', f'{n}px'), f'l17[7]: полы VIS-22 (title N+8, body N) не достигнуты: {after}'
            facts = {
                'before': {k: before[k] for k in ('title', 'bodyFont', 'contentBottom', 'bodyClientHeight',
                                                  'indicator', 'fonts', 'search', 'hash')},
                'after': {k: after[k] for k in ('title', 'bodyFont', 'contentBottom', 'bodyClientHeight',
                                                'bodyScrollHeight', 'canvasScrollHeight',
                                                'canvasClientHeight', 'indicator', 'search', 'hash', 'k',
                                                'fonts')},
            }
    _save_fact('browser-cold-l17-7.json', facts)
    print('VIS-136 cold l17[7]:', facts['after'])


def _warm_measure(env26, cdp, origin, slug, cell_id, slide_n):
    """Тёплый путь «чтение → Слайды»: свежий профиль заводится вызывающим; resize не шлётся."""
    cdp.call('Emulation.setDeviceMetricsOverride',
             {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
    cdp.call('Page.navigate', {'url': f'{origin}/read.html#{slug}'})
    assert env26._wait(cdp, f"document.querySelector('#{cell_id}') !== null", timeout=40), \
        f'чтение не открылось (#{cell_id})'
    assert env26._wait(cdp, "document.fonts.status === 'loaded'", timeout=20), 'шрифты чтения не загрузились'
    assert env26._wait(cdp, "(() => { const b = document.getElementById('btn-slides');"
                            " return !!b && !b.disabled; })()", timeout=20), '#btn-slides не активна'
    # закрытое вью: loadingdone — no-op (слайд не рендерится, URL/чтение не меняются)
    env26._evaluate(cdp, "document.fonts.dispatchEvent(new Event('loadingdone'));"
                         "document.fonts.dispatchEvent(new Event('loadingdone')); true")
    _settle(env26, cdp)
    closed = env26._evaluate(cdp, "({canvas: !!document.querySelector('.deck-canvas'),"
                                  " open: !!document.querySelector('.deck-layer.deck-open'),"
                                  " search: location.search, hash: location.hash})")
    assert closed == {'canvas': False, 'open': False, 'search': '', 'hash': f'#{slug}'}, closed
    # ячейка в видимую область с поправкой на scroll-margin-top чтения → клик «Слайды»
    env26._evaluate(cdp, f"(() => {{ const el = document.getElementById('{cell_id}');"
                         f" el.scrollIntoView({{block: 'start'}});"
                         f" const r = el.getBoundingClientRect();"
                         f" if (r.top > 0) window.scrollBy(0, r.top + 2); return true; }})()")
    _settle(env26, cdp)
    env26._evaluate(cdp, "document.getElementById('btn-slides').click(); true")
    assert env26._wait(cdp, "document.querySelector('.deck-canvas .deck-title') !== null", timeout=20), \
        'слайд не открылся после клика #btn-slides'
    assert env26._wait(cdp, "document.fonts.status === 'loaded'", timeout=20), 'fonts.status != loaded'
    _settle(env26, cdp)
    f = _measure(env26, cdp)
    assert f['search'] == f'?view=slides&slide={slide_n}', \
        f'ожидался слайд {slide_n}: {f["search"]}'
    assert f['hash'] == f'#{slug}', f['hash']
    return f


def test_inv_vis137_browser_warm_path(built_site, tmp_path):
    """VIS-137 (тёплый путь, VIS-19): свежий профиль → чтение → ячейка в видимую область → клик #btn-slides без
    resize: l17[7] (cell-031; DOM-id чтения cell-39 — обёртка по notebook-индексу) — переполнение, индикатор
    true, полы autoShrink N+8/N+4/N; закрытое вью на loadingdone — no-op. VIS-26, пакет 17: колода l17 marked →
    свидетель — синтетический слайд 12 из слайда чтения l17[7] (`_overflow_env`), чтение не менялось."""
    env26 = _browser()
    env_dir = _built_env(built_site)
    witness = _overflow_env(env_dir, tmp_path / 'vis136-overflow-warm' / 'env')
    n = _min_font()
    with env26._static_server(witness) as origin:
        with env26._headless() as cdp:
            f11 = _warm_measure(env26, cdp, origin, 'l17', 'cell-39', 12)
    assert f11['indicator'] is True, f'тёплый l17[7]: индикатор не показан: {f11}'
    assert _overflow_present(f11), f'тёплый l17[7]: переполнение не найдено: {f11}'
    assert (f11['title'], f11['bodyFont']) == (
        f'{n + 8}px', f'{n}px'), f'тёплый l17[7]: полы VIS-22 (title N+8, body N) не достигнуты: {f11}'
    facts = {
        'warm_l17_7': {k: f11[k] for k in ('title', 'bodyFont', 'contentBottom', 'bodyClientHeight',
                                           'indicator', 'search', 'hash', 'k')},
    }
    _save_fact('browser-warm-path.json', facts)
    print('VIS-136 warm:', facts)


# ---------------------------------------------------------------- VIS-137: поведенческие детекторы

def _mutant_env(env_dir, dest, rel, old, new):
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(env_dir, dest)
    path = dest / rel
    text = path.read_text(encoding='utf-8')
    assert old in text, f'нет фрагмента для мутанта {rel}: {old!r}'
    path.write_text(text.replace(old, new, 1), encoding='utf-8')
    return dest


def test_inv_vis137_browser_detector_shows_before_ready(built_site, tmp_path):
    """VIS-137, поведенческий детектор (а): в копии бандла возвращён показ до ready (`if
    (contentOverflow())`); холодный l17[7] (10741 знаков) с придержанными шрифтами до ready даёт видимый
    индикатор (переполнение реально) — условие «до ready индикатора нет» красное."""
    env26 = _browser()
    env_dir = _built_env(built_site)
    base = _overflow_env(env_dir, tmp_path / 'vis136-overflow-det-a' / 'env')
    mutant = _mutant_env(
        base, tmp_path / 'vis136-show-before-ready' / 'env', 'js/deck.js',
        "  if (contentOverflow() && (!document.fonts || document.fonts.status === 'loaded')) {\n",
        "  if (contentOverflow()) {\n")
    with env26._static_server(mutant) as origin:
        with env26._headless() as cdp:
            _cold_open(env26, cdp, origin, 'l17', 12)
            _settle(env26, cdp)
            before = _measure(env26, cdp)
    assert before['fonts'] == 'loading', f'шрифты не придержаны: {before}'
    assert _overflow_present(before), f'переполнение на fallback-шрифте не зафиксировано: {before}'
    assert before['indicator'] is True, f'мутант «показ до ready» не дал индикатора: {before}'
    _save_fact('detector-show-before-ready.json',
               {k: before[k] for k in ('title', 'bodyFont', 'contentBottom', 'bodyClientHeight',
                                       'indicator', 'fonts', 'search', 'hash')})
    print('VIS-136 detector (show before ready):', before['indicator'], before['contentBottom'],
          before['bodyClientHeight'])


def test_inv_vis137_browser_detector_never_shows(built_site, tmp_path):
    """VIS-137, поведенческий детектор (б): в копии бандла условие `contentOverflow() && false`;
    холодный l17[7] после fonts.ready даёт переполнение без индикатора — условие «после ready индикатор
    true» красное."""
    env26 = _browser()
    env_dir = _built_env(built_site)
    base = _overflow_env(env_dir, tmp_path / 'vis136-overflow-det-b' / 'env')
    mutant = _mutant_env(
        base, tmp_path / 'vis136-never-shows' / 'env', 'js/deck.js',
        "  if (contentOverflow() && (!document.fonts || document.fonts.status === 'loaded')) {\n",
        "  if (contentOverflow() && false) {\n")
    with env26._static_server(mutant) as origin:
        with env26._headless() as cdp:
            seen = _cold_open(env26, cdp, origin, 'l17', 12)
            assert _release_fonts(env26, cdp, seen), 'шрифты не загрузились после continueRequest (мутант)'
            assert env26._wait(cdp, "document.fonts.status === 'loaded'", timeout=20), 'fonts.status != loaded'
            _settle(env26, cdp)
            _eval_await(env26, cdp, 'document.fonts.ready.then(() => true)')
            _settle(env26, cdp)
            after = _measure(env26, cdp)
    assert _overflow_present(after), f'переполнения l17[7] нет: {after}'
    assert after['indicator'] is False, f'мутант «никогда не показывать» всё же показал индикатор: {after}'
    _save_fact('detector-never-shows.json',
               {k: after[k] for k in ('title', 'bodyFont', 'contentBottom', 'bodyClientHeight',
                                      'indicator', 'fonts', 'search', 'hash')})
    print('VIS-136 detector (never shows):', after['indicator'], after['contentBottom'],
          after['bodyClientHeight'])


# ---------------------------------------------------------------- VIS-138: границы и стражи

def _commit_subject(sha, cwd=ROOT):
    out = _git('log', '-1', '--format=%s', sha, cwd=cwd)
    return out.decode('utf-8').strip() if out else ''


def _commit_paths(sha, cwd=ROOT):
    out = _git('diff-tree', '--no-commit-id', '--name-only', '-r', sha, cwd=cwd)
    if out is None:
        return []
    return [ln for ln in out.decode('utf-8').splitlines() if ln]


def _start_commit(cwd=ROOT):
    """START VIS-136: коммит, добавляющий specs/VIS-136.md."""
    out = _git('log', '--format=%H', '--reverse', '--', 'specs/VIS-136.md', cwd=cwd)
    if out is None:
        return None
    lines = [ln.strip() for ln in out.decode('utf-8').splitlines() if ln.strip()]
    return lines[0] if lines else None


def _task_commits(cwd=ROOT, start=None):
    """Коммиты задачи VIS-136 в окне START..HEAD: тема `VIS-136:` и не только учётные пути формана."""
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


def _outside_allowed(paths):
    return [p for p in paths if not any(re.match(rx, p) for rx in ALLOWED_RX)]


def _forbidden_hits(paths):
    return [p for p in paths if any(re.search(rx, p) for rx in FORBIDDEN_RX)]


def _only_allowed_changes(base_src, cur_src, allowed):
    """Top-level узлы, изменённые относительно базы, должны входить в `allowed` (fn:/var:/class:)."""
    b, c = _top_sources(base_src), _top_sources(cur_src)
    problems = []
    for key in sorted(set(b) | set(c)):
        if key in allowed:
            continue
        if key not in c:
            problems.append(f'удалено вне разрешённых мест: {key}')
        elif key not in b:
            problems.append(f'добавлено вне разрешённых мест: {key}')
        elif b[key] != c[key]:
            problems.append(f'изменено вне разрешённых мест: {key}')
    for key in allowed:
        if key not in c:
            problems.append(f'нет разрешённого узла: {key}')
    return problems


def _env01_problems(cur_src, base7, base8e):
    """VIS-138/15: test_ENV01 — блоки VIS-09e/09f/135/136 по одному разу, ровно 4 шаблона VIS-136,
    +13/-0 от 7edd436 и +19/-0 от 8ebcf37 (учтены 5 строк VIS-15)."""
    problems = []
    cur_rx = _allowed_rx_list(cur_src)
    if cur_rx is None:
        return ['test_ENV01: нет ALLOWED_RX']
    for block_name, block in (('VIS-09e', VIS09E_BLOCK), ('VIS-09f', VIS09F_BLOCK),
                              ('VIS-135', VIS135_BLOCK), ('VIS-136', VIS136_RX)):
        for item in block:
            if cur_rx.count(item) != 1:
                problems.append(f'ALLOWED_RX: {item} должен встречаться ровно 1 раз '
                                f'(блок {block_name}, есть {cur_rx.count(item)})')
    if _line_diff_counts(base7, cur_src) != (13, 0):
        problems.append(f'test_ENV01: от 7edd436 ожидалось +13/-0, факт '
                        f'{_line_diff_counts(base7, cur_src)}')
    if _line_diff_counts(base8e, cur_src) != (19, 0):
        problems.append(f'test_ENV01: от 8ebcf37 ожидалось +19/-0, факт '
                        f'{_line_diff_counts(base8e, cur_src)}')
    # строки блока VIS-136 — без комментариев, ровно по одной
    for rx in VIS136_RX:
        line = '    r"' + rx + '",'
        if cur_src.splitlines().count(line) != 1:
            problems.append(f'test_ENV01: строка блока VIS-136 должна быть ровно 1: {line!r}')
    return problems


def _allowed_set_problems(cur_src, base_src, name):
    """VIS-138: точное множество-allowlist стража = базовое ∪ {'fn:_open_slide'}."""
    base_set = _const_value(base_src, name)
    cur_set = _const_value(cur_src, name)
    if not (isinstance(base_set, set) and isinstance(cur_set, set)
            and cur_set == base_set | {'fn:_open_slide'}):
        return [f'{name}: ожидалось базовое множество + fn:_open_slide, факт {cur_set}']
    return []


def test_inv_vis138_boundaries_and_guards():
    """VIS-138: дифф коммитов VIS-136 ⊆ разрешённых путей; обязательные пути в диффе; test_VIS09d
    байт-равен c8ed12f; test_VIS09b — только _open_slide (VIS-28/29 байт-равны 7edd436); test_VIS09e/09f —
    только разрешённые Т.3 изменения; test_ENV01 — +13/-0 и +19/-0 (учёт VIS-15), блоки по одному разу."""
    start = _start_commit()
    if start is None:
        pytest.skip('нет коммита спеки specs/VIS-136.md')
    commits = _task_commits(start=start)
    assert commits, 'коммитов задачи VIS-136 нет — граничный тест не проверил бы ничего'
    task = _task_paths(start=start)
    assert task, 'дифф VIS-136 пуст'
    assert _outside_allowed(task) == [], f'вне разрешённых путей: {_outside_allowed(task)}'
    assert _forbidden_hits(task) == [], f'запрещённые пути в диффе: {_forbidden_hits(task)}'
    for rel in REQUIRED_PATHS:
        assert rel in task, f'{rel} не вошёл в дифф VIS-136'
    # test_VIS09d.py на снимке PRE_F2 байт-равен c8ed12f
    base_d = _git_bytes(f'{BASE}:tests/test_VIS09d.py')
    cur_d = _git_bytes(f'{PRE_F2}:tests/test_VIS09d.py')
    assert base_d is not None and cur_d is not None
    assert base_d == cur_d, 'tests/test_VIS09d.py изменён до f2'
    # test_VIS09b.py: только _open_slide; _FONT_FACTS_JS и VIS-28/29 байт-равны 7edd436 (снимок PRE_F2)
    base_09b = _git_text(f'{OLD_BASE}:tests/test_VIS09b.py')
    cur_09b = _git_text(f'{PRE_F2}:tests/test_VIS09b.py')
    assert base_09b is not None and cur_09b is not None
    assert _only_allowed_changes(base_09b, cur_09b, {'fn:_open_slide'}) == [], \
        _only_allowed_changes(base_09b, cur_09b, {'fn:_open_slide'})
    cur_open = _top_sources(cur_09b)['fn:_open_slide']
    assert "document.fonts.status === 'loaded'" in cur_open, '_open_slide не ждёт шрифты'
    # test_VIS09e.py: только _VIS09B_ALLOWED_FNS, _env01_guard_problems и VIS136-константы (снимок PRE_F2)
    base_09e = _git_text(f'{BASE}:tests/test_VIS09e.py')
    cur_09e = _git_text(f'{PRE_F2}:tests/test_VIS09e.py')
    assert base_09e is not None and cur_09e is not None
    expected_09e = {'var:_VIS09B_ALLOWED_FNS', 'fn:_env01_guard_problems',
                    'var:VIS136_ENV01_RX', 'var:VIS136_ENV01_EXTRAS'}
    assert _only_allowed_changes(base_09e, cur_09e, expected_09e) == [], \
        _only_allowed_changes(base_09e, cur_09e, expected_09e)
    assert _allowed_set_problems(cur_09e, base_09e, '_VIS09B_ALLOWED_FNS') == []
    assert _const_value(cur_09e, 'VIS136_ENV01_RX') == VIS136_RX
    assert _const_value(cur_09e, 'VIS136_ENV01_EXTRAS') == [
        '    r"^specs/VIS-136\\.md$",',
        '    r"^tests/test_VIS136\\.py$",',
        '    r"^reports/(coder|tester|reviewer)-VIS-136\\.md$",',
        '    r"^reports/cycles/VIS-136-.*\\.json$",',
    ]
    # test_VIS09f.py: только VIS09B_ALLOWED_FNS и VIS-134 (комментарий + счётчик 19/0; снимок PRE_F2)
    base_09f = _git_text(f'{BASE}:tests/test_VIS09f.py')
    cur_09f = _git_text(f'{PRE_F2}:tests/test_VIS09f.py')
    assert base_09f is not None and cur_09f is not None
    expected_09f = {'var:VIS09B_ALLOWED_FNS',
                    'fn:test_inv_vis134_boundary_task_diff_and_frozen_corpus'}
    assert _only_allowed_changes(base_09f, cur_09f, expected_09f) == [], \
        _only_allowed_changes(base_09f, cur_09f, expected_09f)
    assert _allowed_set_problems(cur_09f, base_09f, 'VIS09B_ALLOWED_FNS') == []
    assert '_line_diff_counts(base_env01, cur_env01) == (19, 0)' in cur_09f
    # test_ENV01.py: блоки и счётчики (снимок PRE_F2)
    base7 = _git_text(f'{OLD_BASE}:tests/test_ENV01.py')
    base8e = _git_text(f'{ENV01_BASE_09F}:tests/test_ENV01.py')
    assert base7 and base8e
    cur_env01 = _git_text(f'{PRE_F2}:tests/test_ENV01.py')
    assert cur_env01
    assert _env01_problems(cur_env01, base7, base8e) == [], _env01_problems(cur_env01, base7, base8e)
    # autoShrink/contentOverflow/fit и функции VIS-135 байт-равны базе (снимок PRE_F2)
    base_js = _git_text(f'{BASE}:env/js/deck.js')
    cur_js = _git_text(f'{PRE_F2}:env/js/deck.js')
    assert base_js and cur_js
    assert _structure_problems(cur_js, base_js) == [], _structure_problems(cur_js, base_js)
    print('VIS-138 boundaries: OK, commits:', len(commits), 'paths:', sorted(task))


def _synthetic_repo(root, commits):
    repo = root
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
        ok = ok and _git('-c', 'user.name=vis136', '-c', 'user.email=vis136@example.com',
                         'commit', '-q', '-m', msg, cwd=repo) is not None
        head = _git('rev-parse', 'HEAD', cwd=repo) if ok else None
        sha = head.decode('ascii').strip() if head else None
        assert sha and sha not in shas, f'синтетический коммит «{msg}» не создан'
        shas.append(sha)
    return repo, shas


def test_inv_vis138_detector_synthetic_history_and_mutants(tmp_path):
    """VIS-138, детекторы: окно `VIS-136:` без учётных коммитов; коммит с запрещённым путём ловится;
    лишняя/удалённая/дублированная строка VIS-136, расширение allowlist, правка 09b вне _open_slide,
    09e/09f вне разрешённых мест — красные."""
    repo, (_base, spec, impl, accounting, _later) = _synthetic_repo(tmp_path / 'task', [
        ('base', ['README.md']),
        ('spec', ['specs/VIS-136.md']),
        ('VIS-136: реализация', ['env/js/deck.js', 'tests/test_VIS136.py', 'tests/test_VIS135.py',
                                 'tests/test_VIS09b.py', 'tests/test_VIS09e.py', 'tests/test_VIS09f.py',
                                 'tests/test_ENV01.py', 'tests/README.md', 'reports/coder-VIS-136.md']),
        ('VIS-136: учёт', ['IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md', 'specs/VIS-136.md']),
        ('после', ['figures/runner.py']),
    ])
    assert _start_commit(cwd=repo) == spec
    commits = _task_commits(cwd=repo, start=spec)
    assert set(commits) == {impl}, commits
    assert accounting not in commits
    paths = _task_paths(cwd=repo, start=spec)
    assert _outside_allowed(paths) == [] and _forbidden_hits(paths) == []
    # коммит задачи с запрещённым путём — красный
    repo2, (_base, spec2, _impl, _later) = _synthetic_repo(tmp_path / 'mutant', [
        ('base', ['README.md']),
        ('spec', ['specs/VIS-136.md']),
        ('VIS-136: реализация', ['env/js/deck.js', 'figures/runner.py']),
        ('после', ['tests/test_B05.py']),
    ])
    mutant = _task_paths(cwd=repo2, start=spec2)
    assert 'figures/runner.py' in _forbidden_hits(mutant)
    assert 'figures/runner.py' in _outside_allowed(mutant)
    # allowlist test_ENV01: мутанты (снимок PRE_F2)
    base7 = _git_text(f'{OLD_BASE}:tests/test_ENV01.py')
    base8e = _git_text(f'{ENV01_BASE_09F}:tests/test_ENV01.py')
    assert base7 and base8e
    cur_env01 = _git_text(f'{PRE_F2}:tests/test_ENV01.py')
    assert cur_env01
    assert _env01_problems(cur_env01, base7, base8e) == []
    mut = cur_env01.replace('    r"^tests/test_VIS136\\.py$",\n', '', 1)
    assert mut != cur_env01 and _env01_problems(mut, base7, base8e), 'удаление строки VIS-136 не поймано'
    mut = cur_env01.replace('    r"^tests/test_VIS136\\.py$",\n',
                            '    r"^tests/test_VIS136\\.py$",\n    r"^tests/test_VIS136\\.py$",\n', 1)
    assert mut != cur_env01 and _env01_problems(mut, base7, base8e), 'дубль строки VIS-136 не пойман'
    mut = cur_env01.replace('    r"^tests/test_VIS136\\.py$",\n',
                            '    r"^tests/test_VIS136\\.py$",\n    r"^env/css/app\\.css$",\n', 1)
    assert mut != cur_env01 and _env01_problems(mut, base7, base8e), 'лишняя строка allowlist не поймана'
    # 09b: правка VIS-28/29 (не _open_slide) — красный (снимок PRE_F2)
    base_09b = _git_text(f'{OLD_BASE}:tests/test_VIS09b.py')
    cur_09b = _git_text(f'{PRE_F2}:tests/test_VIS09b.py')
    assert base_09b and cur_09b
    mut_09b = cur_09b.replace(
        'def test_vis28_29_browser_font_scale_and_overflow_indicator(built_site):',
        'def test_vis28_29_browser_font_scale_and_overflow_indicator(built_site):  # mutant', 1)
    assert mut_09b != cur_09b and _only_allowed_changes(base_09b, mut_09b, {'fn:_open_slide'}), \
        'правка VIS-28/29 в test_VIS09b не поймана'
    # 09e/09f: правка вне разрешённых мест — красный (снимок PRE_F2)
    base_09e = _git_text(f'{BASE}:tests/test_VIS09e.py')
    cur_09e = _git_text(f'{PRE_F2}:tests/test_VIS09e.py')
    base_09f = _git_text(f'{BASE}:tests/test_VIS09f.py')
    cur_09f = _git_text(f'{PRE_F2}:tests/test_VIS09f.py')
    assert base_09e and base_09f and cur_09e and cur_09f
    allowed_09e = {'var:_VIS09B_ALLOWED_FNS', 'fn:_env01_guard_problems',
                   'var:VIS136_ENV01_RX', 'var:VIS136_ENV01_EXTRAS'}
    allowed_09f = {'var:VIS09B_ALLOWED_FNS',
                   'fn:test_inv_vis134_boundary_task_diff_and_frozen_corpus'}
    assert _only_allowed_changes(base_09e, cur_09e + '\n\ndef _unexpected():\n    return 1\n', allowed_09e), \
        'правка test_VIS09e вне разрешённых мест не поймана'
    assert _only_allowed_changes(base_09f, cur_09f + '\n\ndef _unexpected():\n    return 1\n', allowed_09f), \
        'правка test_VIS09f вне разрешённых мест не поймана'
    mut_09e = cur_09e.replace("'fn:_vis73_static_problems', 'fn:_vis11_rebase_line', 'fn:_open_slide',",
                              "'fn:_vis73_static_problems', 'fn:_vis11_rebase_line',", 1)
    assert mut_09e != cur_09e and _allowed_set_problems(mut_09e, base_09e, '_VIS09B_ALLOWED_FNS'), \
        'снятие fn:_open_slide из _VIS09B_ALLOWED_FNS test_VIS09e не поймано'
    mut_09f = cur_09f.replace("    'fn:_vis73_static_problems', 'fn:_vis11_rebase_line', 'fn:_open_slide',\n",
                              "    'fn:_vis73_static_problems', 'fn:_vis11_rebase_line',\n", 1)
    assert mut_09f != cur_09f and _allowed_set_problems(mut_09f, base_09f, 'VIS09B_ALLOWED_FNS'), \
        'снятие fn:_open_slide из VIS09B_ALLOWED_FNS test_VIS09f не поймано'
    print('VIS-138 detector: OK')
