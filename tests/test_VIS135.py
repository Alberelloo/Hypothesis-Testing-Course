"""VIS-135 — слайды: пересчёт `autoShrink`/`contentOverflow` после загрузки шрифтов (холодный deep-link 16-14).

Спека `specs/VIS-135.md`. Причина дефекта: `renderSlide()` меряет автокегль и переполнение до загрузки
шрифтов (`font-display: swap`), перерисовки по `document.fonts.ready`/`loadingdone` не было. Исправление
(Т.1): `refreshSlideAfterFonts()` (только при `opened`, `canvas` и `status === 'loaded'` — `renderSlide()`),
`awaitSlideFonts()` (`document.fonts.ready.then`, флаг `fontsWait`, при `status === 'loaded'` не ждёт),
`watchSlideFonts()` (`loadingdone` → `refreshSlideAfterFonts`); вызовы в конце `renderSlide()` и в `main()`.

Инварианты:
  VIS-135 (структурный + браузерный + детекторы)  три функции и вызовы на месте; `autoShrink`/`contentOverflow`/
        `fit` байт-равны стартовому коммиту спеки; мутанты (без `watchSlideFonts` в `main`, без
        `awaitSlideFonts` в `renderSlide`, без `renderSlide()` в `refreshSlideAfterFonts`) — красные.
        Холодный deep-link 16-14 (свежий профиль, cache off, метрики 1280×900 до навигации, без resize):
        title 48 = 2N, body 24 = N, `contentBottom ≤ body.clientHeight + 1`, индикатор false, URL
        `?view=slides&slide=14#l16`; после `document.fonts.ready` без resize — то же; два `loadingdone`
        состояние (title/body/индикатор/URL/тему/scrollY/fit/k) не меняют. Холодный 02-19 — 60/32.
        Тёплый путь «чтение → Слайды» (16-14 — 48/24, 02-19 — 60/32), закрытое вью на `loadingdone` — no-op.
        Детектор: в копии бандла нейтрализован пересчёт — холодный 02-19 при придержанных шрифтах
        остаётся на fallback 56/28 вместо 60/32 (на 16-14 после VIS-136 финал совпадает с правильным;
        без удержания — гонка), т.е. условие «title−4/body−4 без переполнения и индикатора» красное.
  VIS-136 (границы + детекторы)  дифф коммитов `VIS-135:` (окно от коммита, добавившего `specs/VIS-135.md`)
        ⊆ разрешённых путей; обязательные пути в диффе; `tests/test_VIS09d.py` байт-равен базе;
        `tests/test_VIS09b.py` изменён только в `_open_slide` (ожидание fonts.status === 'loaded'), а
        `_FONT_FACTS_JS` и `test_vis28_29_browser_font_scale_and_overflow_indicator` байт-равны 7edd436;
        `tests/test_VIS09e/09f.py` — ограниченный ре-бейзлайн (allowlist `_VIS09B_ALLOWED_FNS` + строки
        VIS-136/счётчики 8/14, блоки VIS-09e/09f/135/136 по одному разу); `autoShrink`/`contentOverflow`/
        `fit` не изменены; `test_ENV01.py` — ровно +8/-0 строк от 7edd436 и ровно новые шаблоны
        VIS-135 ∪ VIS-136; ноутбуки, `figures/**`, `design/**`, `env/**` (кроме `deck.js`), ADR,
        бэклог/PROGRESS в дифф задачи не входят. Детекторы: синтетическая история, расширение
        allowlist, удаление строк VIS-135/VIS-136, снятие проверок — красные.

Браузерные проверки — headless Chrome/Edge по CDP (`test_ENV26`), без браузера — skip. Свои helper'ы;
`_open_slide` из `test_VIS09f.py` не используется. Факты — в `site_out/vis135/` (ignored). N и дефолты
кеглей читаются из `design/tokens.json` (литерал N — дефект). Тест не содержит литерала числа слайдов
(ENV-181).

VIS-22 (ре-бейзлайн фактов, §6 спеки): шкала 48/32/20/20, полы 28/20; Chrome-замер 02/16 при 1280×900 —
сжатия нет, реестр `SHRUNK_OK` пуст (`{'l02': set(), 'l16': set()}`); холодные 16-14 и 02-21 и тёплый путь
получают дефолты токенов (48/32) без autoShrink; детектор нейтрализованного пересчёта остаётся красным.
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
BASE = '7edd436'  # коммит, добавивший specs/VIS-135.md (стартовый коммит спеки)
PRE_F2 = '1ab6539'  # снимок перед VIS-09f f2: исторические стражи читают субъекты отсюда, не из живого дерева
TASK_TOPIC_RX = re.compile(r'^VIS-135:')

# VIS-136: разрешённые пути задачи (specs/VIS-135.md, «Границы»).
ALLOWED_RX = [
    r'^specs/VIS-135\.md$',
    r'^env/js/deck\.js$',
    r'^tests/test_VIS135\.py$',
    r'^tests/test_ENV01\.py$',
    r'^tests/test_VIS09e\.py$',   # T.5: только ре-бейзлайн _env01_guard_problems/констант
    r'^tests/test_VIS09f\.py$',   # T.5: только ожидание VIS-134 _line_diff_counts
    r'^tests/README\.md$',
    r'^reports/(coder|tester|reviewer)-VIS-135\.md$',
    r'^reports/cycles/VIS-135-.*\.json$',
]
# Замороженные области: в дифф задачи входить не должны.
FROZEN_RX = [
    r'^1\. Дизайн и анализ экспериментов/.+\.ipynb$',
    r'^figures/', r'^design/', r'^course_viz/', r'^site/',
    r'^env/(?!js/deck\.js$)',
    r'^docs/decisions/',
    r'^IMPROVEMENT-BACKLOG\.md$', r'^docs/PROGRESS\.md$',
    r'^specs/(?!VIS-135\.md$)',
    r'^tests/(?!test_VIS135\.py$|test_ENV01\.py$|test_VIS09e\.py$|test_VIS09f\.py$|README\.md$)',
    r'^reports/(?!(coder|tester|reviewer)-VIS-135\.md$|cycles/VIS-135-.*\.json$)',
]
REQUIRED_PATHS = (
    'env/js/deck.js', 'tests/test_VIS135.py', 'tests/test_ENV01.py', 'tests/README.md',
    'reports/coder-VIS-135.md',
)
# T.5: байт-равен базе остаётся 09d; 09b изменён только в `_open_slide`; 09e/09f меняются только в
# разрешённых местах (см. ниже).
FROZEN_TEST_FILES = ('tests/test_VIS09d.py',)
RESTRICTED_TEST_FILES = ('tests/test_VIS09e.py', 'tests/test_VIS09f.py')
ACCOUNTING_PATHS = {'IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md', 'specs/VIS-135.md'}
VIS135_NEW_RX = {
    r'^tests/test_VIS135\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-135\.md$',
    r'^reports/cycles/VIS-135-.*\.json$',
}
VIS135_ALL_RX = {r'^specs/VIS-135\.md$'} | VIS135_NEW_RX
# VIS-136: шаблон спеки уже в коммите спеки `0d84954`, кодер добавляет тест, отчёты ролей и циклы.
VIS136_NEW_RX = {
    r'^specs/VIS-136\.md$',
    r'^tests/test_VIS136\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-136\.md$',
    r'^reports/cycles/VIS-136-.*\.json$',
}
VIS136_ALL_RX = set(VIS136_NEW_RX)
# Точные строки блока VIS-136 в ALLOWED_RX (4 строки, без комментариев).
VIS136_ENV01_RX = [
    r'^specs/VIS-136\.md$',
    r'^tests/test_VIS136\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-136\.md$',
    r'^reports/cycles/VIS-136-.*\.json$',
]
VIS136_ENV01_EXTRAS = [
    r'    r"^specs/VIS-136\.md$",',
    r'    r"^tests/test_VIS136\.py$",',
    r'    r"^reports/(coder|tester|reviewer)-VIS-136\.md$",',
    r'    r"^reports/cycles/VIS-136-.*\.json$",',
]


# ---------------------------------------------------------------- общие помощники

def _tokens():
    return json.loads(TOKENS.read_text(encoding='utf-8'))


def _slide_tokens():
    return _tokens()['slide']


def _min_font():
    """N = slide.font.min из tokens.json (литерал N — дефект)."""
    return _slide_tokens()['font']['min']


def _slide_fonts():
    return _slide_tokens()['font']


def _save_fact(name, payload):
    out = ROOT / 'site_out' / 'vis135'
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


# ---------------------------------------------------------------- VIS-135: структурный страж

def _auto_functions_unchanged(base_js, cur_js):
    """VIS-19: contentOverflow/fit байт-равны базе; autoShrink разрешено менять (полы VIS-19, проверка — VIS-100);
    autoShrink обязан существовать и иметь ранний выход при отсутствии переполнения."""
    problems = []
    for name in ('contentOverflow', 'fit'):
        base_body = _js_function_body(base_js, name)
        cur_body = _js_function_body(cur_js, name)
        if base_body is None:
            problems.append(f'в базе {BASE} нет функции {name}()')
        elif cur_body != base_body:
            problems.append(f'{name}() изменена относительно {BASE}')
    shrink = _js_function_body(cur_js, 'autoShrink')
    if shrink is None:
        problems.append(f'в {BASE} нет функции autoShrink()')
    elif shrink.count('if (!contentOverflow()) return;') < 2:
        problems.append('autoShrink() потерял ранний выход при отсутствии переполнения')
    return problems


def _structure_problems(js, base_js):
    """VIS-135: три функции и вызовы на месте; guard'ы и порядок; autoShrink/contentOverflow/fit не тронуты."""
    problems = []
    for name in ('refreshSlideAfterFonts', 'awaitSlideFonts', 'watchSlideFonts'):
        if _js_function_body(js, name) is None:
            problems.append(f'deck.js: нет функции {name}()')
    refresh = _js_function_body(js, 'refreshSlideAfterFonts') or ''
    await_b = _js_function_body(js, 'awaitSlideFonts') or ''
    watch = _js_function_body(js, 'watchSlideFonts') or ''
    flat_refresh = _flat(refresh)
    if '!opened' not in refresh:
        problems.append('refreshSlideAfterFonts: нет проверки opened')
    if 'canvas' not in refresh:
        problems.append('refreshSlideAfterFonts: нет проверки canvas')
    if "document.fonts.status !== 'loaded'" not in refresh:
        problems.append('refreshSlideAfterFonts: нет guard status === \'loaded\'')
    if 'renderSlide()' not in refresh:
        problems.append('refreshSlideAfterFonts: не вызывает renderSlide()')
    if 'document.fonts.ready.then' not in await_b:
        problems.append('awaitSlideFonts: нет document.fonts.ready.then')
    if 'refreshSlideAfterFonts' not in await_b:
        problems.append('awaitSlideFonts: не вызывает refreshSlideAfterFonts')
    if 'fontsWait' not in await_b:
        problems.append('awaitSlideFonts: нет флага fontsWait (подписки могут копиться)')
    if "status === 'loaded'" not in await_b:
        problems.append('awaitSlideFonts: нет выхода при status === \'loaded\'')
    if 'loadingdone' not in watch:
        problems.append('watchSlideFonts: нет loadingdone')
    if 'refreshSlideAfterFonts' not in watch or 'addEventListener' not in watch:
        problems.append('watchSlideFonts: loadingdone не подписан на refreshSlideAfterFonts')
    render = _js_function_body(js, 'renderSlide') or ''
    if 'awaitSlideFonts();' not in render:
        problems.append('renderSlide: нет вызова awaitSlideFonts();')
    else:
        pos = render.index('awaitSlideFonts();')
        mark = render.find('deck-overflow')
        if mark < 0 or pos < mark:
            problems.append('renderSlide: awaitSlideFonts(); должен стоять после блока .deck-overflow')
    main = _js_function_body(js, 'main') or ''
    if main.count('watchSlideFonts();') != 1:
        problems.append(f'main: watchSlideFonts(); должен быть ровно один раз (есть {main.count("watchSlideFonts();")})')
    else:
        try:
            ok_order = (main.index('buildLayer();') < main.index('watchSlideFonts();')
                        < main.index("addEventListener('resize'"))
        except ValueError:
            ok_order = False
        if not ok_order:
            problems.append('main: watchSlideFonts(); должен стоять после buildLayer() и до resize')
    if 'location.reload' in js:
        problems.append('deck.js: перерисовка не должна вызывать location.reload')
    problems.extend(_auto_functions_unchanged(base_js, js))
    if 'font-size' in (refresh + await_b + watch):
        problems.append('новые функции не должны вводить литералы кегля')
    if flat_refresh.count('renderSlide()') == 0:
        problems.append('refreshSlideAfterFonts: нет renderSlide()')
    return problems


def test_inv_vis135_structure_and_detectors():
    """VIS-135: структурный страж не вакуумен; мутанты без watchSlideFonts/awaitSlideFonts/renderSlide —
    красные; base (без функций) — красный; autoShrink/contentOverflow/fit равны базе."""
    js = DECK_JS.read_text(encoding='utf-8')
    base_js = _git_text(f'{BASE}:env/js/deck.js')
    assert base_js, f'не читается база {BASE}: env/js/deck.js'
    problems = _structure_problems(js, base_js)
    assert problems == [], problems
    # база (до VIS-135) страж не проходит — проверка не вакуумна
    assert _structure_problems(base_js, base_js), 'страж пропускает базу без функций VIS-135'
    # мутант 1: убран вызов watchSlideFonts() в main
    mut = js.replace('  watchSlideFonts();\n', '', 1)
    assert mut != js
    assert _structure_problems(mut, base_js), 'удаление watchSlideFonts() из main не поймано'
    # мутант 2: убран вызов awaitSlideFonts() в renderSlide
    mut = js.replace('  awaitSlideFonts();\n', '', 1)
    assert mut != js
    assert _structure_problems(mut, base_js), 'удаление awaitSlideFonts() из renderSlide не поймано'
    # мутант 3: убран renderSlide() из refreshSlideAfterFonts
    refresh = _js_function_body(js, 'refreshSlideAfterFonts')
    assert refresh and '  renderSlide();\n' in refresh
    mut = js.replace(refresh, refresh.replace('  renderSlide();\n', '', 1), 1)
    assert mut != js and _structure_problems(mut, base_js), \
        'удаление renderSlide() из refreshSlideAfterFonts не поймано'
    # мутант 4: снят guard status === 'loaded' в refreshSlideAfterFonts
    mut = js.replace(refresh, refresh.replace("document.fonts.status !== 'loaded'", 'false'), 1)
    assert mut != js and _structure_problems(mut, base_js), 'снятие guard status в refresh не поймано'
    # мутант 5: loadingdone не подписан
    watch = _js_function_body(js, 'watchSlideFonts')
    assert watch and "'loadingdone'" in watch
    mut = js.replace(watch, watch.replace("'loadingdone'", "'other'"), 1)
    assert mut != js and _structure_problems(mut, base_js), 'потеря loadingdone не поймана'
    # мутант 6: правка autoShrink — красная
    mut = js.replace('    if (!contentOverflow()) return;\n', '', 1)
    assert mut != js and _structure_problems(mut, base_js), 'правка autoShrink не поймана'
    # мутант 7: вызов awaitSlideFonts() до пометки .deck-overflow — красный
    render = _js_function_body(js, 'renderSlide')
    early = render.replace('  awaitSlideFonts();\n', '', 1)
    early = early.replace('  autoShrink();\n', '  awaitSlideFonts();\n  autoShrink();\n', 1)
    mut = js.replace(render, early, 1)
    assert mut != js and _structure_problems(mut, base_js), 'awaitSlideFonts() до пометки не пойман'
    print('VIS-135 structure: OK')


# ---------------------------------------------------------------- VIS-135: браузер (CDP)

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


def _assert_no_overflow(facts, label):
    assert facts['contentBottom'] <= facts['bodyClientHeight'] + 1, \
        f'{label}: переполнение тела {facts["contentBottom"]} > {facts["bodyClientHeight"]} + 1'
    assert facts['bodyScrollHeight'] <= facts['bodyClientHeight'] + 1, \
        f'{label}: body.scrollHeight {facts["bodyScrollHeight"]} > clientHeight + 1'
    assert facts['canvasScrollHeight'] <= facts['canvasClientHeight'] + 1, \
        f'{label}: canvas.scrollHeight {facts["canvasScrollHeight"]} > clientHeight + 1'
    assert facts['indicator'] is False, f'{label}: индикатор переполнения виден'


def test_inv_vis135_browser_cold_deep_link_16_14(built_site):
    """VIS-135 (холодный 16-14, VIS-19): свежий профиль, cache off, метрики 1280×900 до навигации, без resize;
    шрифты придержаны до .deck-title. До загрузки шрифтов `loadingdone` ничего не меняет; после fonts.loaded
    title/body — дефолты из tokens.json (56/32; 16-14 — 426 знаков, сжатия нет), переполнения нет, индикатор
    false, URL сохранён; после fonts.ready без resize — те же значения; два loadingdone не меняют состояние."""
    fonts = _slide_fonts()
    env26 = _browser()
    env_dir = _built_env(built_site)
    n = _min_font()
    facts = {}
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            seen = _cold_open(env26, cdp, origin, 'l16', 14)
            _settle(env26, cdp)
            before = _measure(env26, cdp)
            assert before['fonts'] == 'loading', f'шрифты не придержаны: {before["fonts"]}'
            # loadingdone, пока шрифты не загружены: guard status === 'loaded' — состояние не меняется
            env26._evaluate(cdp, "document.fonts.dispatchEvent(new Event('loadingdone'));"
                                 "document.fonts.dispatchEvent(new Event('loadingdone')); true")
            _settle(env26, cdp)
            loading_done = _measure(env26, cdp)
            assert loading_done['title'] == before['title'] and loading_done['bodyFont'] == before['bodyFont'], \
                f'loadingdone при status !== loaded изменил кегли: {before} -> {loading_done}'
            assert loading_done['indicator'] == before['indicator'], \
                f'loadingdone при status !== loaded изменил индикатор: {before} -> {loading_done}'
            assert loading_done['contentBottom'] == before['contentBottom'], \
                f'loadingdone при status !== loaded изменил вёрстку: {before} -> {loading_done}'
            # отпускаем шрифты и ждём document.fonts.status === 'loaded' (без resize)
            assert _release_fonts(env26, cdp, seen), 'шрифты не загрузились после continueRequest'
            assert env26._wait(cdp, "document.fonts.status === 'loaded'", timeout=20), 'fonts.status != loaded'
            _settle(env26, cdp)
            _eval_await(env26, cdp, 'document.fonts.ready.then(() => true)')
            _settle(env26, cdp)
            after = _measure(env26, cdp)
            # пересчёт по шрифтам не меняет current/URL/тему/scrollY/fit(k) и текст слайда
            for key in ('search', 'hash', 'theme', 'scrollY', 'k', 'titleText'):
                assert after[key] == before[key], \
                    f'{key} изменился после пересчёта по шрифтам: {before} -> {after}'
            # после fonts.ready без resize — то же самое
            after_ready = _measure(env26, cdp)
            for key in ('title', 'bodyFont', 'contentBottom', 'indicator', 'search', 'hash'):
                assert after_ready[key] == after[key], f'{key} изменился после fonts.ready: {after} -> {after_ready}'
            assert (after['title'], after['bodyFont']) == (f'{fonts["title"]}px', f'{fonts["body"]}px'), \
                f'l16[14]: ожидалось title/body {fonts["title"]}/{fonts["body"]}px (VIS-19), факт {after}'
            assert after['k'] > 0
            assert after['search'] == '?view=slides&slide=14', after['search']
            assert after['hash'] == '#l16', after['hash']
            _assert_no_overflow(after, 'l16[14]')
            # два loadingdone после успеха: состояние идемпотентно
            env26._evaluate(cdp, "document.fonts.dispatchEvent(new Event('loadingdone'));"
                                 "document.fonts.dispatchEvent(new Event('loadingdone')); true")
            _settle(env26, cdp)
            idem = _measure(env26, cdp)
            for key in ('title', 'bodyFont', 'contentBottom', 'indicator', 'search', 'hash',
                        'k', 'theme', 'scrollY', 'titleText'):
                assert idem[key] == after[key], f'{key} изменился после повторных loadingdone: {after} -> {idem}'
            assert (idem['title'], idem['bodyFont']) == (f'{fonts["title"]}px', f'{fonts["body"]}px'), idem
            facts = {
                'held_before': {k: before[k] for k in ('title', 'bodyFont', 'indicator', 'fonts', 'search', 'hash')},
                'loadingdone_while_loading': {k: loading_done[k] for k in
                                              ('title', 'bodyFont', 'indicator', 'search', 'hash')},
                'after_fonts': {k: after[k] for k in
                                ('title', 'bodyFont', 'contentBottom', 'bodyClientHeight',
                                 'bodyScrollHeight', 'canvasScrollHeight', 'canvasClientHeight',
                                 'indicator', 'search', 'hash', 'k', 'fonts')},
                'after_ready': {k: after_ready[k] for k in ('title', 'bodyFont', 'indicator', 'search', 'hash')},
                'after_two_loadingdone': {k: idem[k] for k in
                                          ('title', 'bodyFont', 'contentBottom', 'indicator', 'search',
                                           'hash', 'k', 'theme', 'scrollY', 'titleText')},
            }
    _save_fact('browser-cold-16-14.json', facts)
    print('VIS-135 cold l16[14]:', facts['after_fonts'])


def test_inv_vis135_browser_cold_deep_link_02_19(built_site):
    """VIS-135 (холодный 02-21, бывш. 02-19, VIS-19): отдельный свежий профиль, прямой deep-link
    `?view=slides&slide=21#l02`, cache off, метрики до навигации, без resize — дефолтные title/body из токенов
    (56/32: при N=20 и теле 32 слайд влезает без сжатия), переполнения и индикатора нет."""
    env26 = _browser()
    env_dir = _built_env(built_site)
    fonts = _slide_fonts()
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            seen = _cold_open(env26, cdp, origin, 'l02', 27)
            assert _release_fonts(env26, cdp, seen), 'шрифты не загрузились после continueRequest'
            assert env26._wait(cdp, "document.fonts.status === 'loaded'", timeout=20), 'fonts.status != loaded'
            _settle(env26, cdp)
            _eval_await(env26, cdp, 'document.fonts.ready.then(() => true)')
            _settle(env26, cdp)
            f = _measure(env26, cdp)
    expected_title = f'{fonts["title"]}px'  # VIS-19: 02-27 (VIS-25: бывш. 02-21) влезает без autoShrink (56/32)
    expected_body = f'{fonts["body"]}px'
    assert (f['title'], f['bodyFont']) == (expected_title, expected_body), \
        f'l02[27]: ожидалось title {expected_title} / body {expected_body}, факт {f}'
    assert f['search'] == '?view=slides&slide=27', f['search']
    assert f['hash'] == '#l02', f['hash']
    _assert_no_overflow(f, 'l02[27]')
    summary = {k: f[k] for k in ('title', 'bodyFont', 'contentBottom', 'bodyClientHeight', 'indicator',
                                 'search', 'hash', 'k', 'fonts')}
    _save_fact('browser-cold-02-21.json', summary)
    print('VIS-135 cold l02[27]:', summary)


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
    # ячейка в видимую область (scroll-margin-top чтения оставляет сверху 1.25rem предыдущей ячейки;
    # доводим прокрутку, чтобы предыдущая ячейка ушла из вьюпорта → scroll-spy выбирает именно её слайд)
    # → клик «Слайды»
    env26._evaluate(cdp, f"(() => {{ const el = document.getElementById('{cell_id}');"
                         f" el.scrollIntoView({{block: 'start'}});"
                         f" const r = el.getBoundingClientRect();"
                         f" if (r.top > 0) window.scrollBy(0, r.top + 2); return true; }})()")
    _settle(env26, cdp)
    visible = env26._evaluate(cdp, "Array.from(document.querySelectorAll('#app .cell[data-cell]'))"
                                   ".filter((n) => { const r = n.getBoundingClientRect();"
                                   " return r.bottom > 0 && r.top < (window.innerHeight ||"
                                   " document.documentElement.clientHeight); })"
                                   ".map((n) => n.getAttribute('data-cell')).slice(0, 4)")
    env26._evaluate(cdp, "document.getElementById('btn-slides').click(); true")
    assert env26._wait(cdp, "document.querySelector('.deck-canvas .deck-title') !== null", timeout=20), \
        'слайд не открылся после клика #btn-slides'
    assert env26._wait(cdp, "document.fonts.status === 'loaded'", timeout=20), 'fonts.status != loaded'
    _settle(env26, cdp)
    f = _measure(env26, cdp)
    assert f['search'] == f'?view=slides&slide={slide_n}', \
        f'ожидался слайд {slide_n}: {f["search"]}; видимые ячейки до клика: {visible}'
    assert f['hash'] == f'#{slug}', f['hash']
    _assert_no_overflow(f, f'warm {slug}[{slide_n}]')
    return f


def test_inv_vis135_browser_warm_path(built_site):
    """VIS-135 (тёплый путь, VIS-19): свежий профиль → чтение → ячейка в видимую область → клик #btn-slides без
    resize: 16-14 (cell-74) и 02-21 (cell-121) — дефолтные title/body из токенов (56/32); закрытое вью на
    loadingdone — no-op."""
    env26 = _browser()
    env_dir = _built_env(built_site)
    fonts = _slide_fonts()
    facts = {}
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            f16 = _warm_measure(env26, cdp, origin, 'l16', 'cell-74', 14)
        with env26._headless() as cdp:
            f02 = _warm_measure(env26, cdp, origin, 'l02', 'cell-143', 27)
    assert (f16['title'], f16['bodyFont']) == (f'{fonts["title"]}px', f'{fonts["body"]}px'), \
        f'тёплый l16[14]: ожидалось {fonts["title"]}/{fonts["body"]}px, факт {f16}'
    assert (f02['title'], f02['bodyFont']) == (f'{fonts["title"]}px', f'{fonts["body"]}px'), \
        f'тёплый l02[27] (cell-143): факт {f02}'
    assert f16['indicator'] is False and f02['indicator'] is False
    facts = {
        'warm_l16_14': {k: f16[k] for k in ('title', 'bodyFont', 'contentBottom', 'bodyClientHeight',
                                            'indicator', 'search', 'hash', 'k')},
        'warm_l02_21': {k: f02[k] for k in ('title', 'bodyFont', 'contentBottom', 'bodyClientHeight',
                                            'indicator', 'search', 'hash', 'k')},
    }
    _save_fact('browser-warm-path.json', facts)
    print('VIS-135 warm:', facts)


# ---------------------------------------------------------------- VIS-135: поведенческий детектор

def _mutant_env(env_dir, dest, rel, old, new):
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(env_dir, dest)
    path = dest / rel
    text = path.read_text(encoding='utf-8')
    assert old in text, f'нет фрагмента для мутанта {rel}: {old!r}'
    path.write_text(text.replace(old, new, 1), encoding='utf-8')
    return dest


def test_inv_vis135_browser_detector_neutralized_refresh(built_site, tmp_path):
    """VIS-135 (VIS-19), поведенческий детектор: в копии бандла нейтрализован `refreshSlideAfterFonts`;
    холодный 02-13 при придержанных шрифтах без пересчёта залипает на fallback-кегле (48/24) вместо
    измеренного 52/28 (title−4/body−4; 16-14 и 02-21 после VIS-19 влезают без сжатия) — приёмочное условие
    «title−4/body−4 без переполнения и индикатора» красное."""
    env26 = _browser()
    env_dir = _built_env(built_site)
    fonts = _slide_fonts()
    mutant = _mutant_env(
        env_dir, tmp_path / 'vis135-mutant' / 'env', 'js/deck.js',
        "function refreshSlideAfterFonts() {\n"
        "  if (!opened || !canvas || !document.fonts || document.fonts.status !== 'loaded') return;\n"
        "  renderSlide();\n"
        "}",
        "function refreshSlideAfterFonts() {\n"
        "  return;\n"
        "}")
    with env26._static_server(mutant) as origin:
        with env26._headless() as cdp:
            seen = _cold_open(env26, cdp, origin, 'l02', 13)
            assert _release_fonts(env26, cdp, seen), 'шрифты не загрузились после continueRequest (мутант)'
            assert env26._wait(cdp, "document.fonts.status === 'loaded'", timeout=20), 'fonts.status != loaded'
            _settle(env26, cdp)
            _eval_await(env26, cdp, 'document.fonts.ready.then(() => true)')
            _settle(env26, cdp)
            f = _measure(env26, cdp)
    summary = {k: f[k] for k in ('title', 'bodyFont', 'contentBottom', 'bodyClientHeight',
                                 'bodyScrollHeight', 'canvasScrollHeight', 'canvasClientHeight',
                                 'indicator', 'search', 'hash', 'k', 'fonts')}
    _save_fact('browser-detector-neutralized.json', summary)
    print('VIS-135 detector (neutralized refresh):', summary)
    # без пересчёта холодный 02-13 не удовлетворяет приёмочному условию (52/28 = title−4/body−4 без
    # переполнения и индикатора): fallback-замер залипает на 48/24
    fixed = ((f['title'], f['bodyFont']) == (f'{fonts["title"] - 4}px', f'{fonts["body"] - 4}px')
             and f['indicator'] is False
             and f['contentBottom'] <= f['bodyClientHeight'] + 1
             and f['bodyScrollHeight'] <= f['bodyClientHeight'] + 1
             and f['canvasScrollHeight'] <= f['canvasClientHeight'] + 1)
    assert not fixed, f'детектор не поймал нейтрализованный пересчёт: {summary}'


# ---------------------------------------------------------------- VIS-136: границы и детекторы

def _commit_subject(sha, cwd=ROOT):
    out = _git('log', '-1', '--format=%s', sha, cwd=cwd)
    return out.decode('utf-8').strip() if out else ''


def _commit_paths(sha, cwd=ROOT):
    out = _git('diff-tree', '--no-commit-id', '--name-only', '-r', sha, cwd=cwd)
    if out is None:
        return []
    return [ln for ln in out.decode('utf-8').splitlines() if ln]


def _start_commit(cwd=ROOT):
    """START VIS-135: коммит, добавляющий specs/VIS-135.md."""
    out = _git('log', '--format=%H', '--reverse', '--', 'specs/VIS-135.md', cwd=cwd)
    if out is None:
        return None
    lines = [ln.strip() for ln in out.decode('utf-8').splitlines() if ln.strip()]
    return lines[0] if lines else None


def _task_commits(cwd=ROOT, start=None):
    """Коммиты задачи VIS-135 в окне START..HEAD: тема `VIS-135:` и не только учётные пути формана."""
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


def _frozen_hits(paths):
    return [p for p in paths if any(re.search(rx, p) for rx in FROZEN_RX)]


def _frozen_file_problems(rel, base_bytes, cur_bytes):
    if base_bytes is None:
        return [f'{rel}: не читается база']
    if base_bytes != cur_bytes:
        return [f'{rel}: изменён (должен быть байт-равен {BASE})']
    return []


def _env01_problems(cur_src, base_src):
    """VIS-136/15: test_ENV01 — ровно +13/-0 строк от 7edd436 и ровно новые шаблоны VIS-135 ∪ VIS-136 ∪ VIS-15
    (VIS-135: 3 шаблона + 1 комментарий; VIS-136: 4 шаблона без комментариев; VIS-15: 5 шаблонов без комментариев;
    спеки уже в базах)."""
    vis15_rx = {
        r'^specs/VIS-15\.md$',
        r'^tests/test_VIS15\.py$',
        r'^tests/test_Q11\.py$',
        r'^reports/(coder|tester|reviewer)-VIS-15\.md$',
        r'^reports/cycles/VIS-15-.*\.json$',
    }
    vis15_extras = [
        r'    r"^specs/VIS-15\.md$",',
        r'    r"^tests/test_VIS15\.py$",',
        r'    r"^tests/test_Q11\.py$",',
        r'    r"^reports/(coder|tester|reviewer)-VIS-15\.md$",',
        r'    r"^reports/cycles/VIS-15-.*\.json$",',
    ]
    problems = []
    cur_rx = _allowed_rx_list(cur_src)
    base_rx = _allowed_rx_list(base_src)
    if cur_rx is None or base_rx is None:
        return ['test_ENV01: нет ALLOWED_RX']
    expected_new = VIS135_NEW_RX | VIS136_NEW_RX | vis15_rx
    if set(cur_rx) - set(base_rx) != expected_new:
        problems.append(f'ALLOWED_RX: новые шаблоны {sorted(set(cur_rx) - set(base_rx))} '
                        f'!= VIS-135 ∪ VIS-136 ∪ VIS-15')
    if set(base_rx) - set(cur_rx):
        problems.append(f'ALLOWED_RX: удалены шаблоны {sorted(set(base_rx) - set(cur_rx))}')
    for item in sorted(VIS135_ALL_RX | VIS136_ALL_RX | vis15_rx):
        if cur_rx.count(item) != 1:
            problems.append(f'ALLOWED_RX: {item} должен встречаться ровно один раз (есть {cur_rx.count(item)})')
    added, removed = _line_diff_counts(base_src, cur_src)
    if (added, removed) != (13, 0):
        problems.append(f'test_ENV01: ожидалось +13/-0 строк, факт +{added}/-{removed}')
    # точные строки блока VIS-136 (без комментариев) и блок ровно по одному разу
    for line in VIS136_ENV01_EXTRAS:
        if cur_src.count(line) != 1:
            problems.append(f'test_ENV01: строка блока VIS-136 должна встречаться ровно 1 раз: {line!r}')
    # VIS-15: 5 строк-шаблонов без комментариев, каждая ровно по одному разу
    for line in vis15_extras:
        if cur_src.count(line) != 1:
            problems.append(f'test_ENV01: строка блока VIS-15 должна встречаться ровно 1 раз: {line!r}')
    return problems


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


def _const_value(src, name):
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name
                                                for t in node.targets):
            try:
                return ast.literal_eval(node.value)
            except (ValueError, SyntaxError):
                return None
    return None


def _var_span(src, name):
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name
                                                for t in node.targets):
            return (node.lineno, node.end_lineno)
    return None


def _fn_body_dump(src, name):
    """AST-dump тела функции без docstring (проверка «изменено только названное»)."""
    for node in ast.parse(src).body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            body = node.body
            if (body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant)
                    and isinstance(body[0].value.value, str)):
                body = body[1:]
            return ast.dump(ast.Module(body=body, type_ignores=[]), annotate_fields=False,
                            include_attributes=False)
    return None


def _fn_span(src, name):
    for node in ast.parse(src).body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return (node.lineno, node.end_lineno)
    return None


def _line_of(src, needle):
    for i, ln in enumerate(src.splitlines(), 1):
        if needle in ln:
            return i
    return None


def _changed_outside_allowed(base_src, cur_src, allowed_base, allowed_cur):
    """Строковые изменения base→cur должны лежать внутри разрешённых диапазонов (1-based, включительно)."""
    def within(rng, spans):
        return any(a <= rng[0] and rng[1] <= b for a, b in spans)

    matcher = difflib.SequenceMatcher(None, base_src.splitlines(), cur_src.splitlines())
    problems = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == 'equal':
            continue
        if i2 > i1 and not within((i1 + 1, i2), allowed_base):
            problems.append(f'изменение вне разрешённых мест (база, строки {i1 + 1}-{i2})')
        if j2 > j1 and not within((j1 + 1, j2), allowed_cur):
            problems.append(f'изменение вне разрешённых мест (файл, строки {j1 + 1}-{j2})')
    return problems


def _vis09b_only_open_slide_problems(base_src, cur_src):
    """VIS-136: в test_VIS09b.py изменена только `_open_slide` (ожидание fonts.status === 'loaded' до
    замера .deck-cell); `_FONT_FACTS_JS` и VIS-28/29 байт-равны базе 7edd436; новый узел вне — красный."""
    problems = []
    b, c = _top_sources(base_src), _top_sources(cur_src)
    allowed = {'fn:_open_slide'}
    for key in sorted(set(b) | set(c)):
        if key in allowed:
            continue
        if key not in c:
            problems.append(f'test_VIS09b.py: удалено {key}')
        elif key not in b:
            problems.append(f'test_VIS09b.py: добавлено {key} (вне _open_slide)')
        elif b[key] != c[key]:
            problems.append(f'test_VIS09b.py: изменено вне _open_slide: {key}')
    cur_fn = c.get('fn:_open_slide')
    if not cur_fn:
        problems.append('test_VIS09b.py: нет _open_slide')
    else:
        wait = "env26._wait(cdp, \"document.fonts.status === 'loaded'\""
        cell = cur_fn.find(".deck-cell")
        if wait not in cur_fn:
            problems.append("test_VIS09b.py: _open_slide не ждёт document.fonts.status === 'loaded'")
        elif cell >= 0 and cur_fn.index(wait) > cell:
            problems.append('test_VIS09b.py: _open_slide ждёт шрифты после замера .deck-cell')
    return problems


def _vis09e_rebaseline_problems(base_src, cur_src):
    """T.5/T.3: в test_VIS09e.py изменены только _env01_guard_problems, extras-константы, base-строка
    test_inv_127 (база 7edd436, +4/-0 от VIS-135) и VIS-136-блок (+4: VIS136_ENV01_RX/EXTRAS, ветки 7edd436
    +8/-0 и 8ebcf37 +14/-0; VIS-15 — ещё +5 строк: ветки 7edd436 +13/-0 и 8ebcf37 +19/-0), а также
    `_VIS09B_ALLOWED_FNS` (+`fn:_open_slide`); иное — красное."""
    problems = []
    allowed_fns = {'fn:_env01_guard_problems', 'fn:test_inv_127_guards_not_weakened'}
    added_vars = {'var:VIS09F_ENV01_RX', 'var:VIS135_ENV01_BASE', 'var:VIS135_ENV01_RX',
                  'var:VIS135_ENV01_EXTRAS', 'var:VIS135_ENV01_SPEC_LINES', 'var:VIS09F_ENV01_ADDED',
                  'var:_VIS09B_ALLOWED_FNS', 'var:VIS136_ENV01_RX', 'var:VIS136_ENV01_EXTRAS'}
    removed_vars = {'var:VIS09F_ENV01_EXTRAS'}
    b, c = _top_sources(base_src), _top_sources(cur_src)
    for key in set(b) | set(c):
        if key in allowed_fns or key in added_vars or key in removed_vars:
            continue
        if b.get(key) != c.get(key):
            problems.append(f'test_VIS09e: изменено вне разрешённых мест: {key}')
    for key in allowed_fns | added_vars:
        if key not in c:
            problems.append(f'test_VIS09e: нет {key}')
    if 'var:VIS09F_ENV01_EXTRAS' in c:
        problems.append('test_VIS09e: VIS09F_ENV01_EXTRAS не переименован в VIS135_ENV01_EXTRAS')
    base_allowed = _const_value(base_src, '_VIS09B_ALLOWED_FNS')
    cur_allowed = _const_value(cur_src, '_VIS09B_ALLOWED_FNS')
    if not (isinstance(base_allowed, set) and isinstance(cur_allowed, set)
            and cur_allowed == base_allowed | {'fn:_open_slide'}):
        problems.append('test_VIS09e: _VIS09B_ALLOWED_FNS изменён (ожидалось +fn:_open_slide)')
    base_mod = base_src.replace("f'{VIS09F_ENV01_BASE}:tests/test_ENV01.py'",
                                "f'{VIS135_ENV01_BASE}:tests/test_ENV01.py'", 1)
    if base_mod == base_src:
        problems.append('test_VIS09e: в базе не найдена base-строка test_inv_127')
    elif _fn_body_dump(base_mod, 'test_inv_127_guards_not_weakened') != \
            _fn_body_dump(cur_src, 'test_inv_127_guards_not_weakened'):
        problems.append('test_VIS09e: test_inv_127 изменён сверх base-строки/докстринга')
    if _const_value(cur_src, 'VIS09F_ENV01_BASE') != '8ebcf37':
        problems.append('test_VIS09e: VIS09F_ENV01_BASE изменён (нужен test_VIS09f)')
    if _const_value(cur_src, 'VIS135_ENV01_BASE') != '7edd436':
        problems.append('test_VIS09e: VIS135_ENV01_BASE != 7edd436')
    if _const_value(cur_src, 'VIS09F_ENV01_RX') != _const_value(base_src, 'VIS09F_ENV01_EXTRAS'):
        problems.append('test_VIS09e: VIS09F_ENV01_RX != базовым VIS-09f extras')
    extras = _const_value(cur_src, 'VIS135_ENV01_EXTRAS')
    if not (isinstance(extras, list) and len(extras) == 4):
        problems.append(f'test_VIS09e: VIS135_ENV01_EXTRAS должен быть списком из 4 строк: {extras}')
    if _const_value(cur_src, 'VIS136_ENV01_RX') != VIS136_ENV01_RX:
        problems.append(f'test_VIS09e: VIS136_ENV01_RX != ожидаемому: '
                        f'{_const_value(cur_src, "VIS136_ENV01_RX")}')
    if _const_value(cur_src, 'VIS136_ENV01_EXTRAS') != VIS136_ENV01_EXTRAS:
        problems.append(f'test_VIS09e: VIS136_ENV01_EXTRAS != ожидаемому: '
                        f'{_const_value(cur_src, "VIS136_ENV01_EXTRAS")}')
    guard = c.get('fn:_env01_guard_problems') or ''
    for token in ('VIS135_ENV01_EXTRAS', 'VIS135_ENV01_RX', 'VIS09F_ENV01_RX',
                  'VIS136_ENV01_EXTRAS', 'VIS136_ENV01_RX'):
        if token not in guard:
            problems.append(f'test_VIS09e: _env01_guard_problems не использует {token}')
    for token in ('(13, 0)', '(19, 0)'):
        if token not in guard:
            problems.append(f'test_VIS09e: _env01_guard_problems не ждёт {token}')
    start_b = _line_of(base_src, '# VIS-09f (f1): база test_ENV01')
    start_c = _line_of(cur_src, '# VIS-09f (f1): база test_ENV01')
    end_b = _fn_span(base_src, '_env01_guard_problems')
    end_c = _fn_span(cur_src, '_env01_guard_problems')
    fn_b = _fn_span(base_src, 'test_inv_127_guards_not_weakened')
    fn_c = _fn_span(cur_src, 'test_inv_127_guards_not_weakened')
    var_b = _var_span(base_src, '_VIS09B_ALLOWED_FNS')
    var_c = _var_span(cur_src, '_VIS09B_ALLOWED_FNS')
    if None in (start_b, start_c, end_b, end_c, fn_b, fn_c, var_b, var_c):
        problems.append('test_VIS09e: не найдены опорные места T.5/T.3')
    else:
        problems.extend(_changed_outside_allowed(base_src, cur_src,
                                                 [(start_b, end_b[1]), fn_b, var_b],
                                                 [(start_c, end_c[1]), fn_c, var_c]))
    return problems


def _vis09f_rebaseline_problems(base_src, cur_src):
    """T.5/T.3: в test_VIS09f.py изменены только ожидание VIS-134 `_line_diff_counts` (3,0)→(19,0) с
    комментарием (учёт VIS-15) и `VIS09B_ALLOWED_FNS` (+`fn:_open_slide`); иное — красное."""
    problems = []
    b, c = _top_sources(base_src), _top_sources(cur_src)
    allowed = {'fn:test_inv_vis134_boundary_task_diff_and_frozen_corpus', 'var:VIS09B_ALLOWED_FNS'}
    for key in set(b) | set(c):
        if key in allowed:
            continue
        if b.get(key) != c.get(key):
            problems.append(f'test_VIS09f: изменено вне VIS-134 _line_diff_counts: {key}')
    base_allowed = _const_value(base_src, 'VIS09B_ALLOWED_FNS')
    cur_allowed = _const_value(cur_src, 'VIS09B_ALLOWED_FNS')
    if not (isinstance(base_allowed, set) and isinstance(cur_allowed, set)
            and cur_allowed == base_allowed | {'fn:_open_slide'}):
        problems.append('test_VIS09f: VIS09B_ALLOWED_FNS изменён (ожидалось +fn:_open_slide)')
    base_fn = b.get('fn:test_inv_vis134_boundary_task_diff_and_frozen_corpus') or ''
    cur_fn = c.get('fn:test_inv_vis134_boundary_task_diff_and_frozen_corpus') or ''
    expected = base_fn.replace(
        '    # test_ENV01: блок VIS-09f ровно 4 строки, +3/-0 от 8ebcf37',
        '    # test_ENV01: блок VIS-09f ровно 4 строки; +19/-0 от 8ebcf37 '
        '(VIS-09f 3 + спека VIS-135 3 + VIS-135 4 + VIS-136 4 + VIS-15 5)',
        1)
    expected = expected.replace('_line_diff_counts(base_env01, cur_env01) == (3, 0)',
                                '_line_diff_counts(base_env01, cur_env01) == (19, 0)', 1)
    if expected == base_fn:
        problems.append('test_VIS09f: в базе не найдено ожидание VIS-134 _line_diff_counts')
    elif cur_fn != expected:
        problems.append('test_VIS09f: VIS-134 изменён сверх ожидания _line_diff_counts (3,0)→(14,0)')
    sb = _fn_span(base_src, 'test_inv_vis134_boundary_task_diff_and_frozen_corpus')
    sc = _fn_span(cur_src, 'test_inv_vis134_boundary_task_diff_and_frozen_corpus')
    vb = _var_span(base_src, 'VIS09B_ALLOWED_FNS')
    vc = _var_span(cur_src, 'VIS09B_ALLOWED_FNS')
    if sb and sc and vb and vc:
        problems.extend(_changed_outside_allowed(base_src, cur_src, [sb, vb], [sc, vc]))
    else:
        problems.append('test_VIS09f: не найдена функция VIS-134 boundary или VIS09B_ALLOWED_FNS')
    return problems


def test_inv_vis136_task_boundaries():
    """VIS-136 (с T.5/T.3): дифф коммитов VIS-135 (окно от коммита спеки) ⊆ разрешённых путей; обязательные
    пути в диффе; test_VIS09d байт-равен базе; test_VIS09b изменён только в _open_slide; test_VIS09e/09f
    изменены только в разрешённых местах; autoShrink/contentOverflow/fit не изменены; test_ENV01 — ровно
    +8/-0 от 7edd436 и новые шаблоны VIS-135 ∪ VIS-136; замороженные области не входят в дифф."""
    start = _start_commit()
    if start is None:
        pytest.skip('нет коммита спеки specs/VIS-135.md')
    assert start.startswith(BASE), (start, BASE)
    commits = _task_commits(start=start)
    assert commits, 'коммитов задачи VIS-135 нет — граничный тест не проверил бы ничего'
    task = _task_paths(start=start)
    assert task, 'дифф VIS-135 пуст'
    assert _outside_allowed(task) == [], f'вне разрешённых путей: {_outside_allowed(task)}'
    assert _frozen_hits(task) == [], f'замороженные пути в диффе: {_frozen_hits(task)}'
    for rel in REQUIRED_PATHS:
        assert rel in task, f'{rel} не вошёл в дифф VIS-135'
    # тесты-стражи регресса (снимок PRE_F2: f2 не делает живое дерево историческим свидетелем)
    for rel in FROZEN_TEST_FILES:
        base_b = _git_bytes(f'{BASE}:{rel}')
        cur_b = _git_bytes(f'{PRE_F2}:{rel}')
        assert base_b is not None and cur_b is not None
        assert _frozen_file_problems(rel, base_b, cur_b) == [], _frozen_file_problems(rel, base_b, cur_b)
    # VIS-136: test_VIS09b.py — изменена только _open_slide (ожидание шрифтов); VIS-28/29 байт-равны
    base_09b = _git_text(f'{BASE}:tests/test_VIS09b.py')
    cur_09b = _git_text(f'{PRE_F2}:tests/test_VIS09b.py')
    assert base_09b is not None and cur_09b is not None
    assert _vis09b_only_open_slide_problems(base_09b, cur_09b) == [], \
        _vis09b_only_open_slide_problems(base_09b, cur_09b)
    # T.5: test_VIS09e/09f — только разрешённый ре-бейзлайн (снимок PRE_F2)
    for rel in RESTRICTED_TEST_FILES:
        base_src = _git_text(f'{BASE}:{rel}')
        cur_src = _git_text(f'{PRE_F2}:{rel}')
        assert base_src is not None and cur_src is not None
        check = _vis09e_rebaseline_problems if rel.endswith('test_VIS09e.py') else _vis09f_rebaseline_problems
        assert check(base_src, cur_src) == [], (rel, check(base_src, cur_src))
    # autoShrink/contentOverflow/fit не изменены относительно базы (снимок PRE_F2)
    base_js = _git_text(f'{BASE}:env/js/deck.js')
    cur_js = _git_text(f'{PRE_F2}:env/js/deck.js')
    assert base_js and cur_js
    assert _auto_functions_unchanged(base_js, cur_js) == [], _auto_functions_unchanged(base_js, cur_js)
    # test_ENV01: +4/-0 строк и ровно три новых шаблона (спека уже была в базе; снимок PRE_F2)
    base_env01 = _git_text(f'{BASE}:tests/test_ENV01.py')
    cur_env01 = _git_text(f'{PRE_F2}:tests/test_ENV01.py')
    assert base_env01 and cur_env01
    assert _env01_problems(cur_env01, base_env01) == [], _env01_problems(cur_env01, base_env01)
    print('VIS-136 boundaries: OK, commits:', len(commits), 'paths:', sorted(task))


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
        ok = ok and _git('-c', 'user.name=vis135', '-c', 'user.email=vis135@example.com',
                         'commit', '-q', '-m', msg, cwd=repo) is not None
        head = _git('rev-parse', 'HEAD', cwd=repo) if ok else None
        sha = head.decode('ascii').strip() if head else None
        assert sha and sha not in shas, f'синтетический коммит «{msg}» не создан'
        shas.append(sha)
    return repo, shas


def test_inv_vis136_detector_synthetic_history(tmp_path):
    """VIS-136, детектор на синтетической истории: окно `VIS-135:` без учётных коммитов; коммит задачи с
    запрещённым путём ловится; «учётный» коммит с запрещённым путём не игнорируется."""
    repo, (_base, spec, impl, accounting, _later) = _synthetic_repo(tmp_path / 'task', [
        ('base', ['README.md']),
        ('spec', ['specs/VIS-135.md']),
        ('VIS-135: реализация', ['env/js/deck.js', 'tests/test_VIS135.py', 'tests/test_ENV01.py',
                                 'tests/README.md', 'reports/coder-VIS-135.md']),
        ('VIS-135: учёт', ['IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md', 'specs/VIS-135.md']),
        ('после', ['figures/runner.py']),
    ])
    assert _start_commit(cwd=repo) == spec
    commits = _task_commits(cwd=repo, start=spec)
    assert set(commits) == {impl}, commits
    assert accounting not in commits
    paths = _task_paths(cwd=repo, start=spec)
    assert paths == ['env/js/deck.js', 'reports/coder-VIS-135.md', 'tests/README.md',
                     'tests/test_ENV01.py', 'tests/test_VIS135.py'], paths
    assert _outside_allowed(paths) == [] and _frozen_hits(paths) == []
    # коммит задачи с запрещённым путём — красный
    repo2, (_base, spec2, _impl, _later) = _synthetic_repo(tmp_path / 'mutant', [
        ('base', ['README.md']),
        ('spec', ['specs/VIS-135.md']),
        ('VIS-135: реализация', ['env/js/deck.js', 'figures/runner.py']),
        ('после', ['tests/test_B05.py']),
    ])
    mutant = _task_paths(cwd=repo2, start=spec2)
    assert _frozen_hits(mutant) == ['figures/runner.py'], mutant
    assert _outside_allowed(mutant) == ['figures/runner.py'], mutant
    # «учётный» коммит с запрещённым путём (не только учётные файлы) — не игнорируется
    repo3, (_base, spec3, acc, _later) = _synthetic_repo(tmp_path / 'accounting_mutant', [
        ('base', ['README.md']),
        ('spec', ['specs/VIS-135.md']),
        ('VIS-135: учёт', ['IMPROVEMENT-BACKLOG.md', 'figures/runner.py']),
        ('после', ['tests/test_B05.py']),
    ])
    assert acc in _task_commits(cwd=repo3, start=spec3), 'коммит с неучётным путём не должен игнорироваться'
    acc_paths = _task_paths(cwd=repo3, start=spec3)
    assert 'figures/runner.py' in _frozen_hits(acc_paths)
    assert 'figures/runner.py' in _outside_allowed(acc_paths)


def test_inv_vis136_detector_allowlist_and_checks_removed():
    """VIS-136, детекторы ослабления: лишний шаблон в ALLOWED_RX, удаление шаблона VIS-135/VIS-136/VIS-15,
    правка test_ENV01 не на +13/-0 (учёт VIS-15), правка замороженного теста или autoShrink, правка 09b вне
    `_open_slide`, откат VIS09B_ALLOWED_FNS — красные."""
    base_env01 = _git_text(f'{BASE}:tests/test_ENV01.py')
    assert base_env01
    cur_env01 = _git_text(f'{PRE_F2}:tests/test_ENV01.py')
    assert cur_env01
    assert _env01_problems(cur_env01, base_env01) == [], _env01_problems(cur_env01, base_env01)
    # 1) расширение allowlist — красный
    mut = cur_env01.replace('    r"^tests/test_VIS135\\.py$",\n',
                            '    r"^tests/test_VIS135\\.py$",\n    r"^env/css/app\\.css$",\n', 1)
    assert mut != cur_env01 and _env01_problems(mut, base_env01), 'лишний шаблон allowlist не пойман'
    # 2) удаление шаблона VIS-135 — красный
    mut = cur_env01.replace('    r"^reports/cycles/VIS-135-.*\\.json$",\n', '', 1)
    assert mut != cur_env01 and _env01_problems(mut, base_env01), 'удаление шаблона VIS-135 не поймано'
    # 2b) VIS-136: удаление шаблона VIS-136 (тест/отчёт/цикл/спека) — красный
    for line in VIS136_ENV01_EXTRAS:
        mut = cur_env01.replace(line + '\n', '', 1)
        assert mut != cur_env01 and _env01_problems(mut, base_env01), \
            f'удаление строки VIS-136 {line!r} не поймано'
    # 3) лишняя строка (не +8/-0) — красный
    mut = cur_env01.replace('    r"^tests/test_VIS135\\.py$",\n',
                            '    # комментарий-мутант\n    r"^tests/test_VIS135\\.py$",\n', 1)
    assert mut != cur_env01 and _env01_problems(mut, base_env01), 'лишняя строка test_ENV01 не поймана'
    # 3b) комментарий в блоке VIS-136 (счёт поедет) — красный
    mut = cur_env01.replace('    r"^tests/test_VIS136\\.py$",\n',
                            '    # лишний комментарий VIS-136\n    r"^tests/test_VIS136\\.py$",\n', 1)
    assert mut != cur_env01 and _env01_problems(mut, base_env01), 'комментарий в блоке VIS-136 не пойман'
    # 4) правка замороженного теста-стража — красный
    for rel in FROZEN_TEST_FILES:
        base_b = _git_bytes(f'{BASE}:{rel}')
        assert base_b is not None
        cur_b = _git_bytes(f'{PRE_F2}:{rel}')
        assert cur_b is not None
        assert _frozen_file_problems(rel, base_b, cur_b) == []
        assert _frozen_file_problems(rel, base_b, cur_b + b'\n'), f'правка {rel} не поймана'
    # 4a) VIS-136: test_VIS09b.py — только _open_slide; снятие ожидания шрифтов и правка VIS-28/29 — красные
    base_09b = _git_text(f'{BASE}:tests/test_VIS09b.py')
    cur_09b = _git_text(f'{PRE_F2}:tests/test_VIS09b.py')
    assert base_09b and cur_09b and _vis09b_only_open_slide_problems(base_09b, cur_09b) == [], \
        _vis09b_only_open_slide_problems(base_09b, cur_09b)
    assert _vis09b_only_open_slide_problems(base_09b, base_09b), 'страж 09b не ловит базу без ожидания шрифтов'
    cur_open = _top_sources(cur_09b)['fn:_open_slide']
    mut_open = cur_09b.replace(
        cur_open, cur_open.replace("    env26._wait(cdp, \"document.fonts.status === 'loaded'\", timeout=20)\n",
                                   '', 1), 1)
    assert mut_open != cur_09b and _vis09b_only_open_slide_problems(base_09b, mut_open), \
        'снятие ожидания шрифтов в _open_slide не поймано'
    mut_09b = cur_09b.replace(
        'def test_vis28_29_browser_font_scale_and_overflow_indicator(built_site):',
        'def test_vis28_29_browser_font_scale_and_overflow_indicator(built_site):  # mutant', 1)
    assert mut_09b != cur_09b and _vis09b_only_open_slide_problems(base_09b, mut_09b), \
        'правка test_vis28_29 в test_VIS09b не поймана'
    # 4b) T.5/T.3: ре-бейзлайн test_VIS09e/_env01_guard_problems и VIS-134 test_VIS09f не ослаблен
    import test_VIS09e as vis09e
    base_09e = _git_text(f'{BASE}:tests/test_VIS09e.py')
    base_09f = _git_text(f'{BASE}:tests/test_VIS09f.py')
    assert base_09e and base_09f
    cur_09e = _git_text(f'{PRE_F2}:tests/test_VIS09e.py')
    cur_09f = _git_text(f'{PRE_F2}:tests/test_VIS09f.py')
    assert cur_09e and cur_09f
    assert _vis09e_rebaseline_problems(base_09e, cur_09e) == [], _vis09e_rebaseline_problems(base_09e, cur_09e)
    assert _vis09f_rebaseline_problems(base_09f, cur_09f) == [], _vis09f_rebaseline_problems(base_09f, cur_09f)
    assert _const_value(cur_09e, 'VIS135_ENV01_BASE') == '7edd436'
    assert len(_const_value(cur_09e, 'VIS135_ENV01_EXTRAS')) == 4
    assert _const_value(cur_09e, 'VIS136_ENV01_RX') == VIS136_ENV01_RX
    assert _const_value(cur_09e, 'VIS136_ENV01_EXTRAS') == VIS136_ENV01_EXTRAS
    assert _const_value(cur_09e, '_VIS09B_ALLOWED_FNS') == _const_value(base_09e, '_VIS09B_ALLOWED_FNS') | {'fn:_open_slide'}
    # снятие fn:_open_slide из allowlist 09e/09f — красный
    mut_09e = cur_09e.replace("'fn:_vis73_static_problems', 'fn:_vis11_rebase_line', 'fn:_open_slide',",
                              "'fn:_vis73_static_problems', 'fn:_vis11_rebase_line',", 1)
    assert mut_09e != cur_09e and _vis09e_rebaseline_problems(base_09e, mut_09e), \
        'возврат _VIS09B_ALLOWED_FNS test_VIS09e (без fn:_open_slide) не пойман'
    mut_09f = cur_09f.replace("    'fn:_vis73_static_problems', 'fn:_vis11_rebase_line', 'fn:_open_slide',\n",
                              "    'fn:_vis73_static_problems', 'fn:_vis11_rebase_line',\n", 1)
    assert mut_09f != cur_09f and _vis09f_rebaseline_problems(base_09f, mut_09f), \
        'возврат VIS09B_ALLOWED_FNS test_VIS09f (без fn:_open_slide) не пойман'
    # 4c) VIS-18: live-страж ALLOWED_RX — через единый реестр allowlist_registry (без точных счётчиков и без
    # вызовов guard на снимке PRE_F2; снимковые проверки выше — замороженный свидетель и не меняются)
    import allowlist_registry as reg
    live_env01 = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    assert reg.registry_problems(live_env01) == [], reg.registry_problems(live_env01)[:5]
    base_7e = _git_text(f'{BASE}:tests/test_ENV01.py')
    assert base_7e
    base_8e = _git_text('8ebcf37:tests/test_ENV01.py')
    assert base_8e
    for base_src in (base_7e, base_8e):
        assert reg.extension_problems(live_env01, base_src) == [], reg.extension_problems(live_env01, base_src)[:5]
    for line in ('    r"^tests/test_VIS135\\.py$",\n', '    r"^tests/test_VIS09e\\.py$",\n',
                 '    r"^tests/test_VIS09f\\.py$",\n'):
        mut = live_env01.replace(line, '', 1)
        assert mut != live_env01 and reg.registry_problems(mut), \
            f'удаление строки {line.strip()!r} не поймано реестром allowlist'
    mut = live_env01.replace('    r"^reports/cycles/VIS-135-.*\\.json$",\n',
                             '    r"^reports/cycles/VIS-135-.*\\.json$",\n    r"^tests/test_OTHER\\.py$",\n', 1)
    assert mut != live_env01 and reg.registry_problems(mut), \
        'лишняя строка allowlist не поймана реестром allowlist'
    # правка 09e/09f вне разрешённых мест — красная
    mut_09e = cur_09e + '\n\ndef _unexpected_helper():\n    return 1\n'
    assert mut_09e != cur_09e and _vis09e_rebaseline_problems(base_09e, mut_09e), \
        'правка test_VIS09e вне разрешённых мест T.5 не поймана'
    mut_09f = cur_09f + '\n\ndef _unexpected_helper():\n    return 1\n'
    assert mut_09f != cur_09f and _vis09f_rebaseline_problems(base_09f, mut_09f), \
        'правка test_VIS09f вне разрешённых мест T.5 не поймана'
    mut_09f = cur_09f.replace('_line_diff_counts(base_env01, cur_env01) == (19, 0)',
                              '_line_diff_counts(base_env01, cur_env01) == (3, 0)', 1)
    assert mut_09f != cur_09f and _vis09f_rebaseline_problems(base_09f, mut_09f), \
        'откат ожидания VIS-134 к (3,0) не пойман'
    # удаление строки из разрешённых extras test_VIS09e — красный
    mut_09e = cur_09e.replace(
        "VIS135_ENV01_EXTRAS = [\n    '    # VIS-135: пути реализации — тест, отчёты ролей и циклы задачи.',\n",
        'VIS135_ENV01_EXTRAS = [\n', 1)
    assert mut_09e != cur_09e and _vis09e_rebaseline_problems(base_09e, mut_09e), \
        'удаление строки VIS135_ENV01_EXTRAS не поймано'
    # лишняя строка внутри разрешённой функции test_VIS09f VIS-134 — красный
    mut_09f = cur_09f.replace(
        '    assert _line_diff_counts(base_env01, cur_env01) == (19, 0), _line_diff_counts(base_env01, cur_env01)',
        '    assert _line_diff_counts(base_env01, cur_env01) == (19, 0), _line_diff_counts(base_env01, cur_env01)\n'
        '    # лишняя строка', 1)
    assert mut_09f != cur_09f and _vis09f_rebaseline_problems(base_09f, mut_09f), \
        'лишняя строка в test_VIS09f VIS-134 не поймана'
    # 5) правка autoShrink — красный
    base_js = _git_text(f'{BASE}:env/js/deck.js')
    assert base_js
    mut_js = base_js.replace('    if (!contentOverflow()) return;\n', '', 1)
    assert mut_js != base_js and _auto_functions_unchanged(base_js, mut_js), 'правка autoShrink не поймана'
    # 6) снятие проверки в структурном страже (без renderSlide в refresh) — красный
    cur_js = _git_text(f'{PRE_F2}:env/js/deck.js')
    assert cur_js
    refresh = _js_function_body(cur_js, 'refreshSlideAfterFonts')
    mut_js = cur_js.replace(refresh, refresh.replace('  renderSlide();\n', '', 1), 1)
    assert mut_js != cur_js and _structure_problems(mut_js, base_js), \
        'снятие пересчёта в refreshSlideAfterFonts не поймано'
