"""VIS-09e — причёсывание слайдов пилота 02/16, часть 1 (specs/VIS-09e.md): (Т.1) дубль заголовка/bold-лида в
теле слайда не показывается (`env/js/deck.js`: `normSlideText`/`stripRepeatedTitle`), (Т.2) фигура в `text`-слое
при наличии текста не выше 30% тела (`deck-body-with-text`, CSS `min(30cqh, 100cqw/aspect)`), (Т.3) две фигуры
одной code-ячейки — сетка 2 колонок (`groupSlideFigures`, `.deck-figure-grid`, высота от ширины колонки),
(Т.4) `text_chars` без URL (`env/build.py`: `_MD_LINK`/`_MD_URL`), (Т.5) тесты VIS-123…127.

Инварианты:
  VIS-123 (структурный + браузерный стенд)  `normSlideText`/`stripRepeatedTitle` в deck.js; вызов в `renderSlide()`
                                для всех markdown-ячеек после `stripLeadingHeading`; снимается только ведущий ATX
                                H1–H6 или bold-лид `**…**`/`__…__`, равный `slide.title` после пропуска пустых строк
                                и нормализации (пробелы + хвост `.:;!?`, регистр сохраняется); `title`, build-заголовки
                                (`EXPECTED_TITLES` VIS-102), `render.js`/source не меняются; (стенд, 02/16 все слайды)
                                в `.deck-body` нет h1–h6 и ведущего `strong`, равных титулу; 02-19 и 16-14 без дубля;
                                содержимое, НЕ равное титулу, не снимается: bold-лиды 02-1 и 02-9/11/12/14/15/16
                                остаются, ведущий ATX l01[25] («Бутстреп в A/B-тесте» ≠ титул) остаётся; поведение
                                реальных функций проверяется пробой (ATX/bold равный — снимается, не равный/регистр/
                                не-первая строка/H7 — нет); мутанты «снимать любой ATX/bold» — красные.
  VIS-124 (структурный + браузерный стенд)  CSS-правило для `text` + `.deck-body-with-text`: `height: min(30cqh,
                                calc(100cqw / var(--figure-aspect, 1.6)))`; класс ставится при `body.children.length > 1`
                                (только непустые `.deck-cell`) до `autoShrink()`; класс — ровно 02-8/9/11/12/14/15/16/18,
                                не на 02-1/4/5/19 и не на 16 (16-7/10/13/15/14); `overflow: hidden/clip`, новых
                                `font-size`/`max-height` нет; `autoShrink`/`contentOverflow` не изменены; hero/columns/
                                базовая высота не изменены; (стенд, 1280×900) VIS-09f: over(02) = {1}, over(16) = ∅,
                                over ⊂ PRE_OVERFLOW (VIS-09d); на переполненных
                                `--slide-font-body == N` (title = 2N при KaTeX); видимый текст ≥ N × k; 02-1 — индикатор;
                                высота картинки при классе ≤ 30% тела, без класса — > 30% (кап не задел 02-4/5 и
                                16-7/10/13/15).
  VIS-125 (структурный + браузерный стенд)  `groupSlideFigures(box)` после `renderOutputs`: ровно 2 прямых `figure`
                                (VIS-09f: 02-12/15/16 без переполнения — stream скрыт на слайдах)
                                → `.deck-figure-grid` с двумя `.deck-figure-col` (до первой фигуры включительно / до
                                второй включительно, хвост после сетки); вызов после `renderOutputs`; CSS-сетка в
                                `[data-layout="text"]`, `repeat(var(--slide-layout-columns-max), minmax(0, 1fr))`, gap
                                `calc(var(--slide-canvas-pad) / 2)`; высота картинки от ширины колонки; данные
                                02-12/15/16: `layout=text`, `figures=1`, hero нет; (стенд) сетка с 2 фигурами, обе
                                видимы, колонки рядом (верхние края колонок ±0.5 px), без наложения, пропорции
                                картинок не искажены (ширина/высота = `--figure-aspect` ±2%), сетка — ровно на
                                02-12/15/16 и ни на одном слайде 16; 02-12 без переполнения.
  VIS-126 (структурный + контентный)  `_text_chars` заменяет markdown-ссылку на метку (`_MD_LINK`) и удаляет
                                остаточные URL (`_MD_URL`) после картинок и до HTML-картинок/формул/разметки; source,
                                показ, `title` не меняются; синтетика (метка, bare URL/www, картинка, формула);
                                02-19 `text_chars == 815`, 16-14 `== 1129`, layout 02/16 не изменился; по корпусу
                                `text_chars` совпадает с пересчётом, hero = [] (VIS-09f: `l08[18]` → text),
                                `layout` не переехал.
  VIS-127 (структурный + детекторы)  дифф коммитов темы `VIS-09e:` (окно от коммита спеки `specs/VIS-09e.md`
                                до последнего коммита темы, меняющего `tests/test_VIS09e.py`; учётные коммиты формана
                                с бэклогом/PROGRESS/спеками игнорируются) ⊆ «Разрешённые пути»; путей из «Не входит»
                                нет; стражи `test_VIS09d.py` (кроме PRE_OVERFLOW — только не растёт), `test_VIS09b.py`
                                (VIS-28/29/30/35/36/37), `test_VIS09c.py` (кроме `_vis78_problems`/`_vis82_problems`),
                                `test_VIS13.py` (только allowlist VIS-106 при изменении VIS-09c) не изменены;
                                `test_ENV01.py`: блок VIS-09e — ровно 4 строки `ALLOWED_RX` (строка спеки уже в коммите
                                спеки), +3 строки; `sum(slides)=513`, `sum(deck_slides)=500`, 02 — 20, 16 — 16,
                                schema_version=2.

Браузерные проверки — headless Chrome/Edge по CDP (`test_ENV26`), без браузера — skip с причиной (как VIS-09d).
N = `slide.font.min` и дефолты читаются из `design/tokens.json` (литерал N в тестах — дефект).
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
import types
from pathlib import Path

import pytest

import test_VIS09b as vis09b
import test_VIS09c as vis09c
import test_VIS09d as vis09d

ROOT = Path(__file__).resolve().parent.parent
ENV = ROOT / 'env'
BUILD = ENV / 'build.py'
DECK_JS = ENV / 'js' / 'deck.js'
RENDER_JS = ENV / 'js' / 'render.js'
CSS = ENV / 'css' / 'app.css'
TOKENS = ROOT / 'design' / 'tokens.json'
COURSE = ROOT / '1. Дизайн и анализ экспериментов'

PILOTS = {'02': 'l02', '16': 'l16'}
PILOT_DECK = {'l02': 22, 'l16': 16}
READING_SLIDES = 512
DECK_SLIDES_TOTAL = 502
SCHEMA_VERSION = 2

# VIS-124: факт f2 (VIS-09f): переполненных в 02/16 нет; 02-1 разбит на 3 части, stream/execute_result скрыты.
POST_OVERFLOW = {'l02': set(), 'l16': set()}
PRE_OVERFLOW = vis09d.PRE_OVERFLOW  # VIS-09d: строгое подмножество (VIS-101 не ослаблен); историческая нумерация до f2
EXPECTED_TITLES = vis09d.EXPECTED_TITLES  # VIS-102: таблица заголовков (новая нумерация f2)

# VIS-123: содержимое, НЕ равное титулу, не снимается (контроль ложного срабатывания stripRepeatedTitle):
# 02-1 — bold-лид «Рандомизированный эксперимент…» (часть 1a); 02-11/13/14/16/17/18 — bold-лид «Что показывает
# вывод.» (бывшие 9/11/12/14/15/16 +2 после разбивки 02-1); новые 1b/1c/16-15 лида, равного титулу, не дают.
PRESERVED_LEADS = {
    ('l02', 1): 'Рандомизированный эксперимент и почему ему можно верить',
    ('l02', 11): 'При конверсии 10%',
    ('l02', 13): 'Слева — метрика',
    ('l02', 14): 'В обоих сценариях',
    ('l02', 16): 'Слева — наблюдаемые',
    ('l02', 17): 'В обоих сценариях',
    ('l02', 18): 'Эмпирическое α',
}
# VIS-124: класс deck-body-with-text — ровно эти слайды 02/16 (>1 непустого .deck-cell); 16 — ни один.
EXPECTED_WITH_TEXT = {'l02': {6, 7, 10, 11, 13, 14, 16, 17, 18, 20},
                      'l16': {3, 4, 7, 8, 9, 10, 11, 13, 14, 15}}
# VIS-125: .deck-figure-grid — ровно 02-14/17/18 (2 прямые figure в одной code-ячейке, бывшие 12/15/16); 16 — ни одного.
EXPECTED_GRID = {'l02': {14, 17, 18}, 'l16': set()}

# VIS-127: разрешённые пути (specs/VIS-09e.md «Разрешённые пути изменений»).
TASK_TOPIC_RX = re.compile(r'^VIS-09e:')
ACCOUNTING_PATHS = {
    'IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md', 'specs/VIS-09e.md', 'specs/VIS-09f.md',
}
ALLOWED_RX = [
    r'^specs/VIS-09e\.md$',
    r'^env/js/deck\.js$',
    r'^env/css/app\.css$',
    r'^env/build\.py$',
    r'^env/README\.md$',
    r'^tests/test_VIS09e\.py$',
    r'^tests/test_VIS09b\.py$',
    r'^tests/test_VIS09c\.py$',
    r'^tests/test_VIS09d\.py$',
    r'^tests/test_VIS13\.py$',
    r'^tests/test_ENV01\.py$',
    r'^tests/README\.md$',
    r'^reports/(coder|tester|reviewer)-VIS-09e\.md$',
    r'^reports/cycles/VIS-09e-.*\.json$',
]
FORBIDDEN_RX = [
    r'^1\. Дизайн и анализ экспериментов/.+\.ipynb$',
    r'^figures/', r'^course_viz/', r'^design/', r'^site/',
    r'^env/(?!build\.py$|js/deck\.js$|css/app\.css$|README\.md$)',
    r'^docs/decisions/', r'^IMPROVEMENT-BACKLOG\.md$', r'^docs/PROGRESS\.md$',
    r'^README\.md$',
    r'^specs/(?!VIS-09e\.md$)',
    r'^tests/(?!test_VIS09e\.py$|test_VIS09b\.py$|test_VIS09c\.py$|test_VIS09d\.py$'
    r'|test_VIS13\.py$|test_ENV01\.py$|README\.md$)',
    r'^reports/(?!(coder|tester|reviewer)-VIS-09e\.md$|cycles/VIS-09e-.*\.json$)',
]


# ---------------------------------------------------------------- общие помощники

def _tokens():
    return json.loads(TOKENS.read_text(encoding='utf-8'))


def _slide_tokens():
    return _tokens()['slide']


def _min_font():
    """N = slide.font.min из tokens.json (литерал N в тестах — дефект)."""
    return _slide_tokens()['font']['min']


def _load_build():
    spec = importlib.util.spec_from_file_location('env_build_vis09e', str(BUILD))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _mutant_build(*replacements):
    """Модуль env/build.py в памяти с заданными заменами источника (для детекторов VIS-126)."""
    src = BUILD.read_text(encoding='utf-8')
    for old, new in replacements:
        assert old in src, f'нет фрагмента для мутанта: {old!r}'
        src = src.replace(old, new, 1)
    mod = types.ModuleType('env_build_mutant')
    mod.__file__ = str(BUILD)
    exec(compile(src, str(BUILD), 'exec'), mod.__dict__)
    return mod, src


def _git(*args, cwd=ROOT):
    try:
        r = subprocess.run(['git', '-c', 'core.quotepath=off', *args], cwd=cwd, capture_output=True)
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


def _git_text(spec, cwd=ROOT):
    out = _git('show', spec, cwd=cwd)
    return out.decode('utf-8').replace('\r\n', '\n') if out is not None else None


def _git_bytes(spec, cwd=ROOT):
    out = _git('show', spec, cwd=cwd)
    return out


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


def _css_slide_block(css):
    a, b = css.find('/* @slide:begin */'), css.find('/* @slide:end */')
    block = css[a:b] if a != -1 and b != -1 else ''
    return re.sub(r'/\*.*?\*/', '', block, flags=re.S)


def _css_rules(css_block):
    """Правила слайдового блока: (селектор, склеенное объявление) — по одному селектору из списка."""
    out = []
    for m in re.finditer(r'([^{}]+)\{([^{}]*)\}', css_block):
        decls = _flat(m.group(2)).strip()
        for sel in m.group(1).split(','):
            sel = _flat(sel).strip()
            if sel:
                out.append((sel, decls))
    return out


def _rules_with(rules, *needles):
    return [(sel, decls) for sel, decls in rules if all(n in sel for n in needles)]


def _font_sizes(css_block):
    return [v.strip() for v in re.findall(r'font-size\s*:\s*([^;]+);', css_block)]


# ---------------------------------------------------------------- VIS-123: дубль заголовка/bold-лида

def _vis123_js_problems(js, base_js=None):
    """VIS-123: normSlideText/stripRepeatedTitle; вызов в renderSlide() для markdown после stripLeadingHeading;
    пропуск пустых строк, ATX H1–H6 и bold-лид `**`/`__` при равенстве титулу после нормализации;
    сравнение с регистром (без toLowerCase); stripLeadingHeading не изменён."""
    problems = []
    norm = _js_function_body(js, 'normSlideText')
    strip = _js_function_body(js, 'stripRepeatedTitle')
    render = _js_function_body(js, 'renderSlide')
    if norm is None:
        problems.append('в deck.js нет функции normSlideText()')
    if strip is None:
        problems.append('в deck.js нет функции stripRepeatedTitle()')
    if render is None:
        problems.append('в deck.js нет функции renderSlide()')
    if norm is not None:
        if r"String(text).replace(/\s+/g, ' ').trim().replace(/[.:;!?]+$/, '').trim()" not in norm:
            problems.append('normSlideText не схлопывает пробелы/не снимает хвостовую пунктуацию')
        if 'toLowerCase' in norm or 'toUpperCase' in norm:
            problems.append('normSlideText меняет регистр')
    if strip is not None:
        flat = _flat(strip)
        if not re.search(r'while\s*\(\s*first\s*<\s*lines\.length\s*&&\s*!lines\[first\]\.trim\(\)\s*\)\s*first\s*\+=\s*1\s*;',
                         flat):
            problems.append('stripRepeatedTitle не пропускает ведущие пустые строки')
        if r'/^ {0,3}#{1,6}\s+(.+?)\s*#*\s*$/' not in strip:
            problems.append('stripRepeatedTitle: нет ATX H1–H6 с первой непустой строки')
        if r'/^(\*\*|__)([\s\S]+?)\1/' not in strip:
            problems.append('stripRepeatedTitle: нет bold-лида **…**/__…__')
        if 'normSlideText(atx[1]) === normSlideText(title)' not in flat:
            problems.append('ATX сравнивается с титулом без нормализации')
        if 'normSlideText(bold[2]) === normSlideText(title)' not in flat:
            problems.append('bold-лид сравнивается с титулом без нормализации')
        if 'lines.splice(first, 1)' not in flat:
            problems.append('ATX-строка не удаляется')
        if r"rest.slice(bold[0].length).replace(/^\s+/, '')" not in flat:
            problems.append('bold-фрагмент и следующие пробелы не снимаются')
        if 'return source;' not in flat:
            problems.append('stripRepeatedTitle не возвращает source без изменений')
    if render is not None:
        lead = 'if (i === titleCell) source = stripLeadingHeading(source);'
        call = 'source = stripRepeatedTitle(source, slide.title);'
        if lead not in render:
            problems.append('renderSlide: stripLeadingHeading для titleCell не вызывается')
        if call not in render:
            problems.append('renderSlide: stripRepeatedTitle не вызывается')
        a, b = render.find(lead), render.find(call)
        if a != -1 and b != -1 and b < a:
            problems.append('stripRepeatedTitle вызван до stripLeadingHeading')
        md0 = render.find("if (cell.type === 'markdown') {")
        md1 = render.find("} else if (cell.type === 'code') {")
        if not (md0 != -1 and md1 != -1 and md0 < b < md1):
            problems.append('stripRepeatedTitle не в ветке markdown renderSlide')
    if base_js is not None:
        if _js_function_body(base_js, 'stripLeadingHeading') != _js_function_body(js, 'stripLeadingHeading'):
            problems.append('stripLeadingHeading изменён')
    return problems


def _start_commit(cwd=ROOT):
    """START VIS-09e: коммит, добавляющий specs/VIS-09e.md (specs/VIS-09e.md «Статус и зависимости»)."""
    out = _git('log', '--format=%H', '--reverse', '--', 'specs/VIS-09e.md', cwd=cwd)
    if out is None:
        return None
    lines = [ln.strip() for ln in out.decode('utf-8').splitlines() if ln.strip()]
    return lines[0] if lines else None


def _commit_subject(sha, cwd=ROOT):
    out = _git('log', '-1', '--format=%s', sha, cwd=cwd)
    return out.decode('utf-8').strip() if out else ''


def _commit_paths(sha, cwd=ROOT):
    out = _git('diff-tree', '--no-commit-id', '--name-only', '-r', sha, cwd=cwd)
    if out is None:
        return []
    return [ln for ln in out.decode('utf-8').splitlines() if ln]


def test_inv_vis123_structure_and_detectors():
    """VIS-123: normSlideText/stripRepeatedTitle и вызов в renderSlide() для markdown после stripLeadingHeading;
    stripLeadingHeading не изменён; мутанты (без вызова / без пропуска пустых строк / без bold-ветки / сравнение
    без нормализации) — красные."""
    js = DECK_JS.read_text(encoding='utf-8')
    start = _start_commit()
    base_js = _git_text(f'{start}:env/js/deck.js') if start else None
    assert _vis123_js_problems(js, base_js) == [], _vis123_js_problems(js, base_js)
    # Мутант 1: вызов stripRepeatedTitle убран из renderSlide()
    no_call = js.replace('source = stripRepeatedTitle(source, slide.title);', '')
    assert no_call != js
    assert _vis123_js_problems(no_call, base_js), 'отсутствие вызова stripRepeatedTitle не поймано'
    # Мутант 2: нет пропуска ведущих пустых строк (02-19 с `\n### Итоги` не сработает)
    no_skip = js.replace('  while (first < lines.length && !lines[first].trim()) first += 1;\n', '', 1)
    assert no_skip != js
    assert _vis123_js_problems(no_skip, base_js), 'отсутствие пропуска пустых строк не поймано'
    # Мутант 3: нет bold-ветки (16-14 не сработает)
    no_bold = js.replace('if (bold && normSlideText(bold[2]) === normSlideText(title)) {', 'if (false) {', 1)
    assert no_bold != js
    assert _vis123_js_problems(no_bold, base_js), 'отсутствие bold-ветки не поймано'
    # Мутант 4: сравнение ATX с титулом без нормализации (хвостовая пунктуация/пробелы)
    no_norm = js.replace('normSlideText(atx[1]) === normSlideText(title)', 'atx[1] === title', 1)
    assert no_norm != js
    assert _vis123_js_problems(no_norm, base_js), 'сравнение без нормализации не поймано'
    # Мутант 5: титул не передаётся
    no_title = js.replace('stripRepeatedTitle(source, slide.title)', 'stripRepeatedTitle(source)', 1)
    assert no_title != js
    assert _vis123_js_problems(no_title, base_js), 'вызов без титула не пойман'
    # Мутант 6: stripLeadingHeading изменён/переставлен после stripRepeatedTitle
    reordered = js.replace(
        '      if (i === titleCell) source = stripLeadingHeading(source);\n'
        '      source = stripRepeatedTitle(source, slide.title);',
        '      source = stripRepeatedTitle(source, slide.title);\n'
        '      if (i === titleCell) source = stripLeadingHeading(source);', 1)
    assert reordered != js
    assert _vis123_js_problems(reordered, base_js), 'порядок stripLeadingHeading → stripRepeatedTitle не пойман'
    # Мутант 7: ATX снимается без сравнения с титулом (ложное снятие чужого заголовка)
    any_atx = js.replace('if (atx && normSlideText(atx[1]) === normSlideText(title)) {', 'if (atx) {', 1)
    assert any_atx != js
    assert _vis123_js_problems(any_atx, base_js), 'снятие любого ATX без сравнения с титулом не поймано'
    # Мутант 8: bold-лид снимается без сравнения с титулом (ложное снятие «Что показывает вывод.»)
    any_bold = js.replace('if (bold && normSlideText(bold[2]) === normSlideText(title)) {', 'if (bold) {', 1)
    assert any_bold != js
    assert _vis123_js_problems(any_bold, base_js), 'снятие любого bold-лида без сравнения с титулом не поймано'


def test_inv_123_titles_and_sources_unchanged(built_site):
    """VIS-123 (VIS-20): заголовки из EXPECTED_TITLES не изменились; build-заголовки совпадают; 02-21 c110 — ATX
    `### Итоги` (slide), 16-14 b10d-estimate-res-md — ATX `### Что получилось` (slide) + `-2` (fragment), 16-15 —
    hero «Эффект малых исследований»."""
    build = _load_build()
    env_dir = _built_env(built_site)
    datas = _lesson_data(env_dir, _manifest(env_dir))
    for num, slug in PILOTS.items():
        nb = json.loads(_pilot_nb_path(num).read_text(encoding='utf-8'))
        for slide in datas[slug]['deck']['slides']:
            expected = build._deck_slide_title({'cells': slide.get('cells') or [], 'n': slide['n']}, nb['cells'])
            assert slide['title'] == expected, (slug, slide['n'], slide['title'], expected)
    for (slug, n), (want, _rule) in EXPECTED_TITLES.items():
        assert datas[slug]['deck']['slides'][n]['title'] == want, (slug, n)
    # VIS-20: 02-21 c110 и 16-14 b10d-estimate-res-md — ATX H3 (титул снимает рендер, не данные);
    # 16-14 вторая часть b10d-estimate-res-md-2 — fragment-список тезисов; 16-15 — hero «Эффект малых исследований»
    cells02 = {c['id']: c for c in datas['l02']['cells']}
    cells16 = {c['id']: c for c in datas['l16']['cells']}
    assert cells02['c110']['source'].lstrip('\n').startswith('### Итоги')
    assert cells16['b10d-estimate-res-md']['source'].lstrip('\n').startswith('### Что получилось')
    assert datas['l02']['deck']['slides'][21]['title'] == 'Итоги'
    assert datas['l16']['deck']['slides'][14]['title'] == 'Что получилось'
    assert cells16['b10d-estimate-res-md-2']['source'].startswith('- ')
    assert datas['l16']['deck']['slides'][15]['title'] == 'Эффект малых исследований'
    assert datas['l16']['deck']['slides'][15]['layout'] == 'hero'


# --- браузер (headless; без браузера — skip)

def _browser():
    env26 = pytest.importorskip('test_ENV26')
    if not env26._find_browser():
        pytest.skip('нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена')
    return env26


def _open_slide(env26, cdp, origin, slug, n_slide):
    url = f'{origin}/read.html?view=slides&slide={n_slide}#{slug}'
    cdp.call('Page.navigate', {'url': url})
    assert env26._wait(cdp, "document.querySelector('.deck-canvas') !== null", timeout=40), 'слайд не открылся'
    env26._wait(cdp, "document.fonts.status === 'loaded'", timeout=20)
    env26._wait(cdp, "document.querySelectorAll('.deck-canvas .deck-cell').length > 0", timeout=20)


def _norm_text(text):
    """Python-зеркало normSlideText: пробелы схлопнуты, хвост `.:;!?` снят, регистр сохранён."""
    return re.sub(r'[.:;!?]+$', '', re.sub(r'\s+', ' ', str(text)).strip()).strip()


_DUPLICATE_JS = r"""(() => {
  const norm = (t) => String(t).replace(/\s+/g, ' ').trim().replace(/[.:;!?]+$/, '').trim();
  const title = document.querySelector('.deck-title');
  const tn = norm(title ? title.textContent : '');
  const body = document.querySelector('.deck-body');
  const dupHeadings = [];
  const dupLeads = [];
  if (body) {
    for (const h of body.querySelectorAll('h1, h2, h3, h4, h5, h6')) {
      if (norm(h.textContent) === tn) dupHeadings.push(h.textContent.trim().slice(0, 80));
    }
    for (const md of body.querySelectorAll('.deck-cell .markdown')) {
      let block = null;
      for (const ch of md.children) {
        if (['P', 'UL', 'OL', 'DIV', 'BLOCKQUOTE', 'TABLE', 'PRE'].includes(ch.tagName)) { block = ch; break; }
      }
      if (!block) continue;
      const first = block.firstElementChild;
      if (first && first.tagName === 'STRONG' && norm(first.textContent) === tn) {
        dupLeads.push(first.textContent.trim().slice(0, 80));
      }
    }
    // render.js (applyBoxes) превращает ведущий bold-лид в метку бокса `.box-label` — её тоже считаем дублем.
    for (const lab of body.querySelectorAll('.markdown .box-label')) {
      if (norm(lab.textContent) === tn) dupLeads.push(lab.textContent.trim().slice(0, 80));
    }
  }
  return {
    titleNorm: tn,
    titleRaw: title ? title.textContent.trim() : '',
    dupHeadings, dupLeads,
    bodyText: body ? body.textContent : '',
    bodyFirst: body ? (() => {
      const p = body.querySelector('.markdown p, .markdown li');
      return p ? p.textContent.trim().slice(0, 120) : '';
    })() : '',
    cells: body ? body.children.length : 0,
  };
})()"""

_GRID_JS = r"""(() => {
  const stage = document.querySelector('.deck-stage');
  const mm = /scale\(([\d.]+)\)/.exec(stage.style.transform || '');
  const k = mm ? parseFloat(mm[1]) : 1;
  const canvas = document.querySelector('.deck-canvas');
  const visible = (el) => {
    for (let a = el; a && a.nodeType === 1; a = a.parentElement) {
      const s = getComputedStyle(a);
      if (s.display === 'none' || s.visibility === 'hidden' || s.visibility === 'collapse') return false;
    }
    return true;
  };
  const grid = canvas.querySelector('.deck-figure-grid');
  const rect = (el) => {
    if (!el) return null;
    const r = el.getBoundingClientRect();
    return {top: r.top, left: r.left, right: r.right, bottom: r.bottom, w: r.width, h: r.height};
  };
  const aspectOf = (img) => {
    const fig = img ? img.closest('figure') : null;
    return fig ? getComputedStyle(fig).getPropertyValue('--figure-aspect').trim() : '';
  };
  const imgFact = (img) => {
    const r = rect(img);
    if (!r) return {hasImg: false};
    const a = parseFloat(aspectOf(img));
    return Object.assign({hasImg: true, aspect: Number.isFinite(a) ? a : null,
      ratio: r.h > 0 ? r.w / r.h : 0}, r);
  };
  const figRects = [];
  if (grid) {
    for (const fig of grid.querySelectorAll('figure')) {
      const img = Array.from(fig.querySelectorAll('img')).find((i) => visible(i));
      figRects.push(imgFact(img));
    }
  }
  const body = canvas.querySelector('.deck-body');
  const allImgs = body ? Array.from(body.querySelectorAll('figure img')).filter(visible).map(imgFact) : [];
  const colRects = grid ? Array.from(grid.querySelectorAll(':scope > .deck-figure-col')).map(rect) : [];
  return {
    k,
    withText: !!canvas.querySelector('.deck-body.deck-body-with-text'),
    layout: canvas.getAttribute('data-layout'),
    bodyH: body ? body.getBoundingClientRect().height : 0,
    allImgs,
    hasGrid: !!grid,
    gridCols: grid ? grid.querySelectorAll('.deck-figure-col').length : 0,
    gridFigures: grid ? grid.querySelectorAll('figure').length : 0,
    figRects, colRects,
    overflow: getComputedStyle(canvas).overflow,
  };
})()"""


def _dup_problems(dup):
    problems = []
    if dup.get('dupHeadings'):
        problems.append(f"в теле заголовок h1–h6 равен титулу: {dup['dupHeadings']}")
    if dup.get('dupLeads'):
        problems.append(f"ведущий strong первого блока markdown равен титулу: {dup['dupLeads']}")
    return problems


@pytest.fixture(scope='module')
def pilot_browser_facts(built_site):
    """Замер всех слайдов 02/16 в одном headless-браузере: дубль (VIS-123), переполнение/кегли (VIS-124),
    сетка фигур (VIS-125)."""
    env26 = _browser()
    env_dir = _built_env(built_site)
    facts = {}
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            for slug, count in PILOT_DECK.items():
                for n in range(count):
                    _open_slide(env26, cdp, origin, slug, n)
                    facts[(slug, n)] = {
                        'dup': env26._evaluate(cdp, _DUPLICATE_JS),
                        'fonts': env26._evaluate(cdp, vis09d._FACTS_JS),
                        'grid': env26._evaluate(cdp, _GRID_JS),
                    }
    return facts


def test_inv_vis123_browser_no_repeated_title(built_site, pilot_browser_facts):
    """VIS-123 (браузер, 02/16 все 39 слайдов): в .deck-body нет h1–h6 и ведущего strong первого блока markdown-ячейки,
    равных титулу; 02-21 (бывш. 19): в теле нет «Итоги», титул — «Итоги»; 16-14: первый абзац не начинается с bold
    «Что получилось», титул — «Что получилось»; заголовки EXPECTED_TITLES (VIS-102) на месте."""
    problems = []
    for (slug, n), item in pilot_browser_facts.items():
        dup = item['dup']
        problems += [f'{slug}[{n}]: {p}' for p in _dup_problems(dup)]
    d0219 = pilot_browser_facts[('l02', 21)]['dup']
    if d0219['titleNorm'] != 'Итоги':
        problems.append(f"l02[21]: титул {d0219['titleNorm']!r} != 'Итоги'")
    if 'Итоги' in d0219['bodyText']:
        problems.append('l02[21]: «Итоги» осталось в теле')
    d1614 = pilot_browser_facts[('l16', 14)]['dup']
    if d1614['titleNorm'] != 'Что получилось':
        problems.append(f"l16[14]: титул {d1614['titleNorm']!r} != 'Что получилось'")
    if d1614['bodyFirst'].startswith('Что получилось'):
        problems.append('l16[14]: первый абзац начинается с «Что получилось»')
    if not d1614['bodyFirst'].startswith('Средний эффект'):
        problems.append(f"l16[14]: первый абзац не с «Средний эффект…»: {d1614['bodyFirst'][:60]!r}")
    for (slug, n), (want, _rule) in EXPECTED_TITLES.items():
        got = pilot_browser_facts[(slug, n)]['dup']['titleNorm']
        if got != _norm_text(want):
            problems.append(f'{slug}[{n}]: титул {got!r} != {_norm_text(want)!r}')
    # Контроль ложного снятия: лид, НЕ равный титулу, остаётся в теле.
    for (slug, n), phrase in PRESERVED_LEADS.items():
        body = pilot_browser_facts[(slug, n)]['dup']['bodyText']
        if phrase not in body:
            problems.append(f'{slug}[{n}]: снят лид/блок, не равный титулу: {phrase!r}')
    # Факт для отчёта (site_out/ ignored).
    out = ROOT / 'site_out' / 'vis09e'
    out.mkdir(parents=True, exist_ok=True)
    summary = {f'{slug}[{n}]': {
        'title': item['dup']['titleRaw'], 'titleNorm': item['dup']['titleNorm'],
        'dupHeadings': item['dup']['dupHeadings'], 'dupLeads': item['dup']['dupLeads'],
        'bodyFirst': item['dup']['bodyFirst'][:80], 'cells': item['dup']['cells'],
    } for (slug, n), item in pilot_browser_facts.items()}
    (out / 'browser-duplicate-facts.json').write_text(
        json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf-8')
    assert problems == [], problems[:10]


def _mutant_env(env_dir, tmp_path, rel, old, new):
    """Копия собранного env-бандла с одной заменой в файле rel (для браузерных детекторов)."""
    dest = tmp_path / 'env'
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(env_dir, dest)
    path = dest / rel
    text = path.read_text(encoding='utf-8')
    assert old in text, (rel, old)
    path.write_text(text.replace(old, new, 1), encoding='utf-8')
    return dest


def test_inv_vis123_browser_detector_no_strip_mutant_caught(built_site, tmp_path):
    """VIS-123, детектор (браузер): копия бандла с stripRepeatedTitle, возвращающей source, — красная на 02-21
    (h3 «Итоги» в теле) и 16-14 (ведущий strong «Что получилось» в теле)."""
    env26 = _browser()
    env_dir = _built_env(built_site)
    mutant = _mutant_env(env_dir, tmp_path, 'js/deck.js',
                         'function stripRepeatedTitle(source, title) {',
                         'function stripRepeatedTitle(source, title) {\n  return source;')
    with env26._static_server(mutant) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            found = {}
            for slug, n in (('l02', 21), ('l16', 14)):
                _open_slide(env26, cdp, origin, slug, n)
                found[(slug, n)] = env26._evaluate(cdp, _DUPLICATE_JS)
    assert _dup_problems(found[('l02', 21)]), 'мутант 02-21 не пойман (дубль h3 «Итоги» в теле)'
    assert _dup_problems(found[('l16', 14)]), 'мутант 16-14 не пойман (дубль bold-лида в теле)'
    assert 'Итоги' in found[('l02', 21)]['bodyText'], found[('l02', 21)]
    assert any('Что получилось' in h for h in found[('l16', 14)]['dupHeadings']), found[('l16', 14)]
    assert 'Что получилось' in found[('l16', 14)]['bodyText'], found[('l16', 14)]


# VIS-123: поведенческая проба реальных normSlideText/stripRepeatedTitle (JS-выражение собирается из deck.js).
_STRIP_PROBE_CASES = {
    'atx_blank': "stripRepeatedTitle('\\n### Итоги\\n- пункт', 'Итоги')",
    'atx_equal': "stripRepeatedTitle('### Итоги\\nтекст', 'Итоги')",
    'atx_punct': "stripRepeatedTitle('### Итоги.\\nтекст', 'Итоги')",
    'atx_other': "stripRepeatedTitle('### Другое\\nтекст', 'Итоги')",
    'atx_case': "stripRepeatedTitle('### итоги\\nтекст', 'Итоги')",
    'atx_after': "stripRepeatedTitle('текст\\n### Итоги', 'Итоги')",
    'atx_h7': "stripRepeatedTitle('####### Итоги\\nтекст', 'Итоги')",
    'bold_equal': "stripRepeatedTitle('**Что получилось.** Средний эффект', 'Что получилось')",
    'bold_other': "stripRepeatedTitle('**Что показывает вывод.** текст', 'Бутстреп')",
    'bold_underscore': "stripRepeatedTitle('__Итоги__ текст', 'Итоги')",
    'bold_inside': "stripRepeatedTitle('Текст **Итоги** ещё', 'Итоги')",
    'empty': "stripRepeatedTitle('  \\n\\n', 'Итоги')",
    'norm': "normSlideText('  Что   получилось.:  ')",
}
_STRIP_PROBE_EXPECTED = {
    'atx_blank': '\n- пункт',
    'atx_equal': 'текст',
    'atx_punct': 'текст',
    'atx_other': '### Другое\nтекст',
    'atx_case': '### итоги\nтекст',
    'atx_after': 'текст\n### Итоги',
    'atx_h7': '####### Итоги\nтекст',
    'bold_equal': 'Средний эффект',
    'bold_other': '**Что показывает вывод.** текст',
    'bold_underscore': 'текст',
    'bold_inside': 'Текст **Итоги** ещё',
    'empty': '  \n\n',
    'norm': 'Что получилось',
}


def _strip_probe_source(js):
    """JS-проба: тела normSlideText/stripRepeatedTitle из js + вызовы на наборе случаев."""
    norm = _js_function_body(js, 'normSlideText')
    strip = _js_function_body(js, 'stripRepeatedTitle')
    assert norm is not None and strip is not None, 'в deck.js нет normSlideText/stripRepeatedTitle'
    calls = ',\n'.join(f'    {name}: {expr}' for name, expr in _STRIP_PROBE_CASES.items())
    return f"""(() => {{
function normSlideText(text) {norm}
function stripRepeatedTitle(source, title) {strip}
  return {{
{calls}
  }};
}})()"""


def test_inv_vis123_browser_strip_behaviour_and_no_false_positive(built_site):
    """VIS-123 (браузер, поведение): реальные normSlideText/stripRepeatedTitle снимают только ведущий ATX H1–H6
    или bold-лид, равный титулу (после пустых строк и нормализации, регистр сохраняется); не равный титулу/
    не первая строка/H7/__…__ — по правилу; l01[25]: ведущий ATX «Бутстреп в A/B-тесте» ≠ титул остаётся в теле;
    мутанты «снимать любой ATX/bold без сравнения с титулом» — красные (проба расходится с ожиданием)."""
    env26 = _browser()
    env_dir = _built_env(built_site)
    js = (env_dir / 'js' / 'deck.js').read_text(encoding='utf-8')
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            _open_slide(env26, cdp, origin, 'l02', 19)
            got = env26._evaluate(cdp, _strip_probe_source(js))
            bad = {k: (got.get(k), v) for k, v in _STRIP_PROBE_EXPECTED.items() if got.get(k) != v}
            assert bad == {}, bad
            # l01[25]: ведущий ATX «Бутстреп в A/B-тесте» ≠ титул — обязан остаться в теле
            _open_slide(env26, cdp, origin, 'l01', 25)
            dup = env26._evaluate(cdp, _DUPLICATE_JS)
            assert dup['titleNorm'] == _norm_text('Пуассоновский Бутстреп (Poisson Bootstrap)'), dup['titleNorm']
            assert 'Бутстреп в A/B-тесте' in dup['bodyText'], \
                'ложно снят ведущий ATX, не равный титулу (l01[25])'
            # Мутанты: равенство с титулом убрано → проба обязана разойтись с ожиданием
            for label, old, new in (
                    ('ATX без сравнения с титулом',
                     'if (atx && normSlideText(atx[1]) === normSlideText(title)) {', 'if (atx) {'),
                    ('bold без сравнения с титулом',
                     'if (bold && normSlideText(bold[2]) === normSlideText(title)) {', 'if (bold) {')):
                assert old in js, (label, old)
                mutated = js.replace(old, new, 1)
                mres = env26._evaluate(cdp, _strip_probe_source(mutated))
                assert mres != _STRIP_PROBE_EXPECTED, f'мутант «{label}» не пойман поведенческой пробой'


# ---------------------------------------------------------------- VIS-124: высота фигуры в text при тексте

def _vis124_css_problems(css, base_css=None):
    """VIS-124 (VIS-19): правило для text + .deck-body-with-text — высота min(55% тела из токена
    --slide-figure-text-height, 100cqw/aspect) для трёх видов figure; нет overflow: hidden/clip (кроме ellipsis
    .deck-block), max-height, новых font-size; hero/columns/base не изменены."""
    problems = []
    block = _css_slide_block(css)
    rules = _css_rules(block)
    want = ('height: min(calc(var(--slide-figure-text-height) * 1cqh), '
            'calc(100cqw / var(--figure-aspect, 1.6)));')
    sel_rules = _rules_with(rules, 'data-layout="text"', '.deck-body.deck-body-with-text')
    if not sel_rules:
        problems.append('нет правила для [data-layout="text"] .deck-body.deck-body-with-text figure img')
    else:
        sel = ' '.join(s for s, _d in sel_rules)
        for kind in ('figure.figure-svg img', 'figure.figure img', 'figure.figure-media img'):
            if kind not in sel:
                problems.append(f'правило 55% не покрывает {kind}')
        decls = ' '.join(d for _s, d in sel_rules)
        if want not in decls:
            problems.append('нет height: min(calc(var(--slide-figure-text-height) * 1cqh), '
                            'calc(100cqw / var(--figure-aspect, 1.6)))')
    if 'calc(var(--slide-figure-text-height) * 1cqh)' not in block:
        problems.append('в слайдовом CSS нет высоты фигуры с текстом из --slide-figure-text-height')
    if re.search(r'\bmax-height\s*:', block):
        problems.append('в слайдовом CSS введён max-height')
    if re.search(r'overflow(?:-[xy])?\s*:\s*(?:hidden|clip)\b',
                 re.sub(r'[^{}]*\.deck-block[^{}]*\{[^{}]*\}', '', block)):
        problems.append('слайдовый CSS обрезает переполнение (overflow: hidden/clip)')
    if base_css is not None:
        base_block = _css_slide_block(base_css)
        if set(_font_sizes(block)) != set(_font_sizes(base_block)):
            problems.append('в слайдовом CSS изменился набор font-size')
        base_rules = _css_rules(base_block)
        cur_rules = _css_rules(block)
        for needle in ('data-layout="hero"', 'data-layout="columns"'):
            if _rules_with(cur_rules, needle, 'figure') != _rules_with(base_rules, needle, 'figure'):
                problems.append(f'правила фигур {needle} изменены')
        base_sel = ('.deck-canvas figure.figure-svg img', '.deck-canvas figure.figure img',
                    '.deck-canvas figure.figure-media img')
        for sel, decls in base_rules:
            if sel in base_sel and (sel, decls) not in cur_rules:
                problems.append(f'базовое правило {sel} изменено')
    return problems


def _vis124_js_problems(js, base_js=None):
    """VIS-124: класс deck-body-with-text ставится при body.children.length > 1 после сборки тела и до autoShrink;
    autoShrink/contentOverflow не изменены; фигуры не масштабируются (VIS-101)."""
    problems = []
    render = _js_function_body(js, 'renderSlide')
    if render is None:
        return ['в deck.js нет функции renderSlide()']
    toggle = "body.classList.toggle('deck-body-with-text', body.children.length > 1);"
    if toggle not in render:
        problems.append('renderSlide не ставит класс deck-body-with-text при body.children.length > 1')
    else:
        t = render.find(toggle)
        cells_done = render.find('if (box.childNodes.length) body.appendChild(box);')
        if cells_done == -1 or t < cells_done:
            problems.append('класс ставится до сборки непустых .deck-cell')
        app = render.find('canvas.appendChild(body);')
        if app == -1 or t > app:
            problems.append('класс ставится после canvas.appendChild(body)')
        auto = render.find('autoShrink();')
        if auto == -1 or t > auto:
            problems.append('класс ставится после autoShrink() (кап не учтён при замере)')
    if base_js is not None:
        # VIS-19: autoShrink разрешено менять (полы VIS-19); неизменным остаётся contentOverflow() (VIS-101/135)
        if _js_function_body(base_js, 'contentOverflow') != _js_function_body(js, 'contentOverflow'):
            problems.append('contentOverflow() изменён')
    if not re.search(r'const SHRINK_STEP = 4;', js):
        problems.append('SHRINK_STEP автокегля изменён (не 4 px)')
    if "const SHRINK_VARS = ['--slide-font-title', '--slide-font-lead', '--slide-font-body'];" not in js:
        problems.append('SHRINK_VARS автокегля изменены')
    if vis09d._vis101_problems(js):
        problems.extend('VIS-101: ' + p for p in vis09d._vis101_problems(js))
    return problems


def test_inv_vis124_structure_and_detectors():
    """VIS-124 (VIS-19): CSS 55% тела в text + .deck-body-with-text; класс при >1 непустом .deck-cell до
    autoShrink; hero/columns/base и contentOverflow не изменены; нет overflow:hidden (кроме .deck-block)/max-height/
    новых font-size; мутанты (класс не ставится, 55%→35%/100%, overflow:hidden, max-height, фигура в autoShrink) —
    красные."""
    js = DECK_JS.read_text(encoding='utf-8')
    css = CSS.read_text(encoding='utf-8')
    tokens = _tokens()
    start = _start_commit()
    base_js = _git_text(f'{start}:env/js/deck.js') if start else None
    base_css = _git_text(f'{start}:env/css/app.css') if start else None
    assert _vis124_js_problems(js, base_js) == [], _vis124_js_problems(js, base_js)
    assert _vis124_css_problems(css, base_css) == [], _vis124_css_problems(css, base_css)
    assert vis09b._overflow_problems(css, js) == [], vis09b._overflow_problems(css, js)
    assert vis09b._font_problems(css, tokens) == [], vis09b._font_problems(css, tokens)
    st = js
    # Мутант 1: класс не ставится
    no_class = st.replace("  body.classList.toggle('deck-body-with-text', body.children.length > 1);\n", '', 1)
    assert no_class != st
    assert _vis124_js_problems(no_class, base_js), 'отсутствие класса deck-body-with-text не поймано'
    # Мутант 2: доля 55% изменена (35%)
    cap35 = css.replace('calc(var(--slide-figure-text-height) * 1cqh)',
                        'calc(35 * 1cqh)', 1)
    assert cap35 != css
    assert _vis124_css_problems(cap35, base_css), 'подмена 55%→35% не поймана'
    # Мутант 3: overflow: hidden в слайдовом CSS
    hidden = css.replace('.deck-canvas {\n  position: relative;\n  box-sizing: border-box;',
                         '.deck-canvas {\n  position: relative;\n  overflow: hidden;\n  box-sizing: border-box;', 1)
    assert hidden != css
    assert _vis124_css_problems(hidden, base_css), 'overflow: hidden не пойман'
    # Мутант 4: max-height у фигуры
    maxh = css.replace('  height: min(calc(var(--slide-figure-text-height) * 1cqh), '
                       'calc(100cqw / var(--figure-aspect, 1.6)));',
                       '  height: min(calc(var(--slide-figure-text-height) * 1cqh), '
                       'calc(100cqw / var(--figure-aspect, 1.6)));\n  max-height: 300px;', 1)
    assert maxh != css
    assert _vis124_css_problems(maxh, base_css), 'max-height не пойман'
    # Мутант 5: фигура масштабируется в autoShrink (VIS-101)
    with_fig = st.replace('if (!contentOverflow()) return;\n  const min = cssPx',
                          "if (!contentOverflow()) return;\n  const img = canvas.querySelector('figure img');\n"
                          '  if (img) img.style.height = "10px";\n  const min = cssPx', 1)
    assert with_fig != st
    assert _vis124_js_problems(with_fig, base_js), 'масштабирование фигуры в autoShrink не поймано'
    # Мутант 6: autoShrink изменён
    changed_shrink = st.replace('const SHRINK_STEP = 4;', 'const SHRINK_STEP = 6;', 1)
    assert changed_shrink != st
    assert _vis124_js_problems(changed_shrink, base_js), 'изменение autoShrink не поймано'


def _overflow_bounds_problems(facts, slug, n):
    """VIS-124 (VIS-19): over ⊆ POST_OVERFLOW (=∅), over ⊂ PRE_OVERFLOW (VIS-09d, историческая граница); на
    переполненных --slide-font-body == N (title = N+8, lead = N+4 — полы VIS-19, без KaTeX-пола); видимый
    текст ≥ N × k; overflow != hidden."""
    problems = []
    over = {k for k, v in facts.items() if v['indicator']}
    bound = POST_OVERFLOW[slug]
    pre = PRE_OVERFLOW[slug]
    if not over <= bound:
        problems.append(f'{slug}: переполнены сверх прогноза: {sorted(over - bound)}')
    if not over < pre:
        problems.append(f'{slug}: переполненные не строгое подмножество PRE_OVERFLOW: {sorted(over)}')
    for k, v in facts.items():
        if not v['visibleCount'] > 0:
            problems.append(f'{slug}:{k}: нет видимого текста')
            continue
        if v['minSize'] < n * v['k'] - 0.5:
            problems.append(f'{slug}:{k}: видимый кегль {v["minSize"]} < N×k {n * v["k"]}')
        if v['overflow'] == 'hidden':
            problems.append(f'{slug}:{k}: overflow hidden')
        if v['indicator']:
            body = float(v['body'].replace('px', ''))
            title = float(v['title'].replace('px', ''))
            lead = float(v['lead'].replace('px', ''))
            if body != n:
                problems.append(f'{slug}:{k}: переполнение не на N (body={v["body"]})')
            if title != n + 8:
                problems.append(f'{slug}:{k}: title {v["title"]} != N+8 при переполнении')
            if lead != n + 4:
                problems.append(f'{slug}:{k}: lead {v["lead"]} != N+4 при переполнении')
    return problems


def test_inv_124_browser_overflow_bounds(built_site, pilot_browser_facts):
    """VIS-124 (браузер, 02/16 все 39 слайдов, 1280×900, VIS-19): over(02) = ∅ и over(16) = ∅ (⊂ PRE_OVERFLOW);
    на переполненных body == N, title == N+8, lead == N+4 (полы VIS-19); видимый текст ≥ N × k; overflow != hidden;
    на непереполненных после автокегля текст ≥ N × k; кап фигуры с текстом — 55% тела (из токена)."""
    n = _min_font()
    fig_text = _slide_tokens()['figure']['text_height'] / 100.0
    facts_out = {}
    problems = []
    for slug in PILOT_DECK:
        facts = {k: pilot_browser_facts[(slug, k)]['fonts'] for k in range(PILOT_DECK[slug])}
        facts_out[slug] = facts
        problems += _overflow_bounds_problems(facts, slug, n)
        # Класс deck-body-with-text — ровно при >1 непустом .deck-cell; кап 55% тела — только с классом.
        grids = {k: pilot_browser_facts[(slug, k)]['grid'] for k in range(PILOT_DECK[slug])}
        got_with_text = {k for k, g in grids.items() if g.get('withText')}
        if got_with_text != EXPECTED_WITH_TEXT[slug]:
            problems.append(f'{slug}: класс deck-body-with-text на {sorted(got_with_text)}, '
                            f'ожидалось {sorted(EXPECTED_WITH_TEXT[slug])}')
        for k, g in grids.items():
            if g.get('layout') != 'text':
                continue
            imgs = g.get('allImgs') or []
            if not imgs:
                continue
            body_h = g.get('bodyH') or 0
            if body_h <= 0:
                problems.append(f'{slug}:{k}: высота .deck-body не измерена')
                continue
            cap = fig_text * body_h
            if g.get('withText'):
                for idx, im in enumerate(imgs):
                    if not im.get('hasImg') or im.get('w', 0) <= 0 or im.get('h', 0) <= 0:
                        problems.append(f'{slug}:{k}: фигура {idx + 1} не видима: {im}')
                    elif im['h'] > cap + 1.0:
                        problems.append(f'{slug}:{k}: фигура {idx + 1} выше 55% тела: '
                                        f'{im["h"]:.1f} > {cap:.1f}')
            elif all(im.get('h', 0) <= cap + 1.0 for im in imgs):
                problems.append(f'{slug}:{k}: фигура ≤ 55% тела без класса — кап задел нецелевой слайд')
                # (нецелевые: hero/без текста — правило min(65cqh/100cqh, 100cqw/aspect) > 55% тела)
    out = ROOT / 'site_out' / 'vis09e'
    out.mkdir(parents=True, exist_ok=True)
    summary = {s: {str(k): {'indicator': v['indicator'], 'body': v['body'], 'title': v['title'],
                            'lead': v['lead'], 'minSize': v['minSize'], 'k': v['k'], 'katex': v['katex'],
                            'withText': pilot_browser_facts[(s, k)]['grid']['withText'],
                            'layout': pilot_browser_facts[(s, k)]['grid']['layout'],
                            'grid': pilot_browser_facts[(s, k)]['grid']['hasGrid'],
                            'bodyH': pilot_browser_facts[(s, k)]['grid']['bodyH'],
                            'imgs': [{key: im.get(key) for key in ('w', 'h', 'aspect', 'ratio')}
                                     for im in (pilot_browser_facts[(s, k)]['grid']['allImgs'] or [])]}
                   for k, v in f.items()} for s, f in facts_out.items()}
    (out / 'browser-overflow-facts.json').write_text(
        json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf-8')
    print('VIS-124 overflow after:', {s: sorted(k for k, v in f.items() if v['indicator'])
                                     for s, f in facts_out.items()})
    print('VIS-124 with text:', {s: sorted(k for k, g in
                                          ((k, pilot_browser_facts[(s, k)]['grid'])
                                           for k in range(PILOT_DECK[s]))
                                          if g.get('withText')) for s in PILOT_DECK})
    assert problems == [], problems[:10]


def test_inv_vis124_browser_detector_cap_removed_caught(built_site, tmp_path):
    """VIS-124, детектор (браузер): копия бандла с 55% → 100cqh — слайды с текстом и фигурой снова
    переполняются (нарушение границы прогноза ∅)."""
    env26 = _browser()
    env_dir = _built_env(built_site)
    n = _min_font()
    mutant = _mutant_env(
        env_dir, tmp_path, 'css/app.css',
        'height: min(calc(var(--slide-figure-text-height) * 1cqh), '
        'calc(100cqw / var(--figure-aspect, 1.6)));',
        'height: min(100cqh, calc(100cqw / var(--figure-aspect, 1.6)));')
    with env26._static_server(mutant) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            facts = {}
            for k in (10, 11, 13, 16, 14):
                _open_slide(env26, cdp, origin, 'l02', k)
                facts[k] = env26._evaluate(cdp, vis09d._FACTS_JS)
    over = {k for k, v in facts.items() if v['indicator']}
    assert over, f'снятие капа 55% не поймано: переполнений нет {facts}'
    assert not (over <= POST_OVERFLOW['l02']), (over, POST_OVERFLOW['l02'])


# ---------------------------------------------------------------- VIS-125: сетка 2 фигур

def _vis125_js_problems(js, base_js=None):
    """VIS-125: groupSlideFigures(box) — ровно 2 прямые figure, .deck-figure-grid с двумя .deck-figure-col
    (кол. 1 — до первой фигуры включительно, кол. 2 — до второй включительно, хвост после сетки), вызов после
    renderOutputs; deck.js не сравнивает layout литералами (VIS-29)."""
    problems = []
    fn = _js_function_body(js, 'groupSlideFigures')
    render = _js_function_body(js, 'renderSlide')
    if fn is None:
        problems.append('в deck.js нет функции groupSlideFigures()')
    else:
        flat = _flat(fn)
        if 'figures.length !== 2' not in flat:
            problems.append('groupSlideFigures не проверяет «ровно 2 фигуры»')
        if "'FIGURE'" not in fn:
            problems.append('groupSlideFigures не отбирает прямых детей FIGURE')
        if "deck-figure-grid" not in fn:
            problems.append('groupSlideFigures не создаёт .deck-figure-grid')
        if fn.count('deck-figure-col') < 2:
            problems.append('groupSlideFigures не создаёт две .deck-figure-col')
        if 'slice(0, first + 1)' not in flat and 'slice(0, first + 1)' not in fn:
            problems.append('колонка 1 не «до первой фигуры включительно»')
        if 'slice(first + 1, second + 1)' not in flat:
            problems.append('колонка 2 не «до второй фигуры включительно»')
        if 'insertBefore(grid, box.firstChild)' not in flat:
            problems.append('сетка не вставляется первым ребёнком (хвост после сетки)')
    if render is None:
        problems.append('в deck.js нет функции renderSlide()')
    else:
        call = 'groupSlideFigures(box);'
        if call not in render:
            problems.append('renderSlide не вызывает groupSlideFigures(box)')
        else:
            out_idx = render.find('renderOutputs(box, outputs, {')
            call_idx = render.find(call)
            if out_idx == -1 or call_idx < out_idx:
                problems.append('groupSlideFigures вызван до renderOutputs')
            md_start = render.find("if (cell.type === 'markdown') {")
            if not (md_start != -1 and md_start < call_idx):
                problems.append('groupSlideFigures вне ветки code-ячейки')
    if vis09b._js_layout_problems(js):
        problems.extend('VIS-29: ' + p for p in vis09b._js_layout_problems(js))
    if base_js is not None:
        # VIS-19: autoShrink разрешено менять; contentOverflow() неизменен (VIS-101/135)
        if _js_function_body(base_js, 'contentOverflow') != _js_function_body(js, 'contentOverflow'):
            problems.append('contentOverflow() изменён')
    return problems


def _vis125_css_problems(css, base_css=None):
    """VIS-125 (VIS-19): сетка только в [data-layout="text"]; display:grid; столбцы
    repeat(var(--slide-layout-columns-max), minmax(0, 1fr)); gap pad/2; align-items:start; .deck-figure-col
    min-width:0; высота картинок в сетке — min(55% тела из токена, (100cqw − pad)/columns_max/aspect);
    hero/columns/base не меняются."""
    problems = []
    block = _css_slide_block(css)
    rules = _css_rules(block)
    grid_rules = _rules_with(rules, 'data-layout="text"', '.deck-figure-grid')
    if not grid_rules:
        problems.append('нет правила .deck-canvas[data-layout="text"] .deck-figure-grid')
    else:
        decls = ' '.join(d for _s, d in grid_rules)
        for token in ('display: grid;',
                      'grid-template-columns: repeat(var(--slide-layout-columns-max), minmax(0, 1fr));',
                      'gap: calc(var(--slide-canvas-pad) / 2);',
                      'align-items: start;', 'width: 100%;'):
            if token not in decls:
                problems.append(f'сетка потеряла: {token}')
    for sel, decls in rules:
        if '.deck-figure-grid' in sel and 'data-layout="text"' not in sel:
            problems.append(f'сетка без [data-layout="text"]: {sel}')
    col_rules = _rules_with(rules, 'data-layout="text"', '.deck-figure-col')
    if not col_rules or 'min-width: 0;' not in ' '.join(d for _s, d in col_rules):
        problems.append('нет .deck-figure-col { min-width: 0; } в text')
    img_rules = [d for sel, d in rules
                 if '.deck-figure-grid' in sel and 'data-layout="text"' in sel and 'img' in sel]
    want = ('height: min(calc(var(--slide-figure-text-height) * 1cqh), '
            'calc((100cqw - var(--slide-canvas-pad)) / var(--slide-layout-columns-max) '
            '/ var(--figure-aspect, 1.6)));')
    if not img_rules or want not in ' '.join(img_rules):
        problems.append('высота картинки в сетке не от ширины колонки (min(55% тела, (100cqw − pad)/columns/aspect))')
    if base_css is not None:
        base_rules = _css_rules(_css_slide_block(base_css))
        cur_rules = _css_rules(block)
        for needle in ('data-layout="hero"', 'data-layout="columns"'):
            if _rules_with(cur_rules, needle, 'figure') != _rules_with(base_rules, needle, 'figure'):
                problems.append(f'правила фигур {needle} изменены')
        if set(_font_sizes(block)) != set(_font_sizes(_css_slide_block(base_css))):
            problems.append('в слайдовом CSS изменился набор font-size')
    return problems


def test_inv_vis125_structure_data_and_detectors(built_site):
    """VIS-125 (VIS-19): groupSlideFigures (ровно 2 figure → .deck-figure-grid/две колонки; вызов после
    renderOutputs); CSS-сетка только в text (repeat(columns_max), gap pad/2, высота min(55% тела, ширина
    колонки)); данные 02-14/17/18 — layout=text, figures=1; герои пилотов — l02[6], l02[7], l16[10], l16[16];
    JS не сравнивает layout литералами; детекторы мутантов."""
    js = DECK_JS.read_text(encoding='utf-8')
    css = CSS.read_text(encoding='utf-8')
    start = _start_commit()
    base_js = _git_text(f'{start}:env/js/deck.js') if start else None
    base_css = _git_text(f'{start}:env/css/app.css') if start else None
    assert _vis125_js_problems(js, base_js) == [], _vis125_js_problems(js, base_js)
    assert _vis125_css_problems(css, base_css) == [], _vis125_css_problems(css, base_css)
    # данные 02-12/15/16: layout=text, figures=1, hero нет; структура/заголовки/фигуры не менялись
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    for n in (14, 17, 18):
        slide = datas['l02']['deck']['slides'][n]
        assert slide['layout'] == 'text', (n, slide['layout'])
        assert slide['figures'] == 1, (n, slide['figures'])
    heroes = [(slug, s['n']) for slug in PILOT_DECK for s in datas[slug]['deck']['slides']
              if s['layout'] == 'hero']
    assert heroes == [('l02', 6), ('l02', 7), ('l16', 10), ('l16', 15)], heroes
    # 2-изображенческие l02[14/17/18] — text (остаётся)
    assert vis09c._vis82_problems(datas, env_dir, _slide_tokens()) == [], \
        vis09c._vis82_problems(datas, env_dir, _slide_tokens())
    # Мутант 1: без вызова groupSlideFigures
    no_call = js.replace('        groupSlideFigures(box);\n', '', 1)
    assert no_call != js
    assert _vis125_js_problems(no_call, base_js), 'отсутствие вызова groupSlideFigures не поймано'
    # Мутант 2: обёртка не создаётся (ранний выход)
    no_fn = js.replace('if (figures.length !== 2) return;', 'return;', 1)
    assert no_fn != js
    assert _vis125_js_problems(no_fn, base_js), 'groupSlideFigures без обёртки не пойман'
    # Мутант 3: литерал раскладки в JS (VIS-29)
    literal = js.replace("  const children = Array.from(box.children);",
                         "  const children = Array.from(box.children);\n  const lay = 'text';", 1)
    assert literal != js
    assert _vis125_js_problems(literal, base_js), 'литерал layout в deck.js не пойман'
    # Мутант 4: сетка без [data-layout="text"]
    no_text = css.replace('.deck-canvas[data-layout="text"] .deck-figure-grid {',
                          '.deck-canvas .deck-figure-grid {', 1)
    assert no_text != css
    assert _vis125_css_problems(no_text, base_css), 'сетка вне [data-layout="text"] не поймана'
    # Мутант 5: высота картинки в сетке от полной ширины тела (искажение пропорций)
    full_w = css.replace(
        'height: min(calc(var(--slide-figure-text-height) * 1cqh),\n'
        '    calc((100cqw - var(--slide-canvas-pad)) / var(--slide-layout-columns-max) '
        '/ var(--figure-aspect, 1.6)));',
        'height: min(calc(var(--slide-figure-text-height) * 1cqh), '
        'calc(100cqw / var(--figure-aspect, 1.6)));', 1)
    assert full_w != css
    assert _vis125_css_problems(full_w, base_css), 'высота в сетке от полной ширины не поймана'


def _grid_fact_problems(g):
    """VIS-125 (браузер): .deck-figure-grid с 2 figure и 2 .deck-figure-col; колонки рядом (верхние края ±0.5 px,
    правая граница первой ≤ левой второй, без наложения); обе видимые картинки ненулевые, пропорции не искажены
    (w/h = --figure-aspect ±2%); data-layout=text; сетка не видна вне 2-фигурных ячеек."""
    problems = []
    if g.get('layout') != 'text':
        problems.append(f"data-layout={g.get('layout')!r} != 'text'")
    if not g.get('hasGrid'):
        problems.append('нет .deck-figure-grid')
        return problems
    if g.get('gridCols') != 2:
        problems.append(f"колонок {g.get('gridCols')} != 2")
    if g.get('gridFigures') != 2:
        problems.append(f"фигур в сетке {g.get('gridFigures')} != 2")
    cols = g.get('colRects') or []
    if len(cols) != 2 or any(c is None for c in cols):
        problems.append(f'колонки не измерены: {cols}')
    else:
        a, b = cols
        if abs(a['top'] - b['top']) > 0.5:
            problems.append(f"колонки не в одну строку: top {a['top']:.1f} vs {b['top']:.1f}")
        if a['right'] > b['left'] + 0.5:
            problems.append('колонки налагаются/не рядом')
    figs = g.get('figRects') or []
    if len(figs) != 2:
        problems.append(f'фигур измерено {len(figs)} != 2')
    else:
        a, b = figs
        for idx, r in enumerate((a, b)):
            if not r.get('hasImg') or not (r.get('w', 0) > 0 and r.get('h', 0) > 0):
                problems.append(f'фигура {idx + 1} не видима/нулевой размер: {r}')
            elif r.get('aspect') and r.get('ratio'):
                if abs(r['ratio'] - r['aspect']) / r['aspect'] > 0.02:
                    problems.append(f'фигура {idx + 1}: пропорции искажены: ratio {r["ratio"]:.3f} '
                                    f'vs aspect {r["aspect"]:.3f}')
        if a.get('hasImg') and b.get('hasImg') and a['right'] > b['left'] + 0.5:
            problems.append('фигуры налагаются/не рядом')
    return problems


def test_inv_vis125_browser_figures_side_by_side(built_site, pilot_browser_facts):
    """VIS-125 (браузер, 02/16): на 02-14/17/18 (бывшие 12/15/16) есть .deck-figure-grid с 2 figure, обе видимые
    картинки ненулевые, колонки сетки рядом (верхние края колонок ±2 px, без наложения), data-layout=text;
    02-14/17/18 без переполнения; видимый текст ≥ N × k."""
    n = _min_font()
    problems = []
    grid_out = {}
    # Сетка ровно на 02-14/17/18 (2 прямые figure в одной code-ячейке) и ни на одном слайде 16.
    for slug in PILOT_DECK:
        got = {k for k in range(PILOT_DECK[slug]) if pilot_browser_facts[(slug, k)]['grid'].get('hasGrid')}
        if got != EXPECTED_GRID[slug]:
            problems.append(f'{slug}: .deck-figure-grid на {sorted(got)}, ожидалось {sorted(EXPECTED_GRID[slug])}')
    for slug, ns in (('l02', (14, 17, 18)),):
        for k in ns:
            g = pilot_browser_facts[(slug, k)]['grid']
            f = pilot_browser_facts[(slug, k)]['fonts']
            problems += [f'{slug}[{k}]: {p}' for p in _grid_fact_problems(g)]
            if f['minSize'] < n * f['k'] - 0.5:
                problems.append(f'{slug}[{k}]: видимый кегль {f["minSize"]} < N×k')
            if f['overflow'] == 'hidden':
                problems.append(f'{slug}[{k}]: overflow hidden')
            figs = g.get('figRects') or []
            grid_out[f'{slug}[{k}]'] = {
                'k': g.get('k'), 'layout': g.get('layout'), 'cols': g.get('gridCols'),
                'figures': g.get('gridFigures'), 'colRects': g.get('colRects'), 'figRects': figs,
                'bodyH': g.get('bodyH'),
                'figTopDiff': (abs(figs[0]['top'] - figs[1]['top'])
                               if len(figs) == 2 and figs[0].get('hasImg') and figs[1].get('hasImg') else None),
                'indicator': f['indicator'], 'body': f['body'], 'title': f['title'],
                'minSize': f['minSize'],
            }
    # 02-14/17/18 без переполнения (VIS-09f: stream скрыт на слайдах; f2 — без переполнения вовсе)
    for k in (14, 17, 18):
        if pilot_browser_facts[('l02', k)]['fonts']['indicator']:
            problems.append(f'l02[{k}]: 02-{k} переполнен (ожидалось без переполнения)')
    out = ROOT / 'site_out' / 'vis09e'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'browser-grid-facts.json').write_text(
        json.dumps(grid_out, ensure_ascii=False, indent=1), encoding='utf-8')
    print('VIS-125 grid figTopDiff:', {key: round(val['figTopDiff'], 2) if val['figTopDiff'] is not None else None
                                       for key, val in grid_out.items()})
    assert problems == [], problems[:10]


def test_inv_vis125_browser_detector_wrapper_and_grid_css_caught(built_site, tmp_path):
    """VIS-125, детекторы (браузер): без вызова groupSlideFigures (нет сетки) и без grid-CSS (колонки друг под
    другом) — 02-14 (бывш. 12) красный (фигуры не рядом)."""
    env26 = _browser()
    env_dir = _built_env(built_site)
    js = (env_dir / 'js' / 'deck.js').read_text(encoding='utf-8')
    assert 'groupSlideFigures(box);' in js
    mutant_call = _mutant_env(env_dir, tmp_path / 'call', 'js/deck.js',
                              '        groupSlideFigures(box);\n', '')
    css = (env_dir / 'css' / 'app.css').read_text(encoding='utf-8')
    assert 'display: grid;' in css
    mutant_grid = _mutant_env(env_dir, tmp_path / 'grid', 'css/app.css',
                              '.deck-canvas[data-layout="text"] .deck-figure-grid {\n  display: grid;\n',
                              '.deck-canvas[data-layout="text"] .deck-figure-grid {\n')
    for label, directory in (('без вызова groupSlideFigures', mutant_call), ('без display:grid', mutant_grid)):
        with env26._static_server(directory) as origin:
            with env26._headless() as cdp:
                cdp.call('Emulation.setDeviceMetricsOverride',
                         {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
                _open_slide(env26, cdp, origin, 'l02', 14)
                g = env26._evaluate(cdp, _GRID_JS)
        assert _grid_fact_problems(g), f'мутант «{label}» не пойман: {g}'


# ---------------------------------------------------------------- VIS-126: text_chars без URL

def _old_text_chars(source, build):
    """Историческая (до VIS-09e) метрика: те же шаги, но без снятия ссылок/URL — база сравнения."""
    text = source or ''
    text = build._MD_IMAGE.sub(' ', text)
    text = build._MD_HTML_IMAGE.sub(' ', text)
    text = build._MD_DATA_URI.sub(' ', text)
    text = build._MD_MATH_BLOCK.sub(' ', text)
    text = build._MD_MATH_INLINE.sub(' ', text)
    text = build._MD_MARKUP.sub('', text)
    return len(re.sub(r'\s+', ' ', text).strip())


def _vis126_text_problems(build, src):
    """VIS-126: _MD_LINK (ссылка → метка) и _MD_URL (остаточные URL не считаются) после картинок и до
    HTML-картинок/формул/разметки; синтетика: метка, bare/`www.`, картинка, формулы, текст вокруг ссылки."""
    problems = []
    if not hasattr(build, '_MD_LINK') or not hasattr(build, '_MD_URL'):
        return ['в env/build.py нет _MD_LINK/_MD_URL']
    tree = ast.parse(src)
    fn_src = None
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == '_text_chars':
            fn_src = ast.get_source_segment(src, node)
    if fn_src is None:
        problems.append('нет _text_chars')
    else:
        order = [fn_src.find('_MD_IMAGE.sub'), fn_src.find("_MD_LINK.sub(r'\\1', text)"),
                 fn_src.find("_MD_URL.sub(' ', text)"), fn_src.find('_MD_HTML_IMAGE.sub'),
                 fn_src.find('_MD_MATH_BLOCK.sub')]
        if any(i == -1 for i in order) or order != sorted(order):
            problems.append(f'_text_chars: порядок _MD_IMAGE → _MD_LINK → _MD_URL → HTML/формулы нарушен: {order}')
    tc = build._text_chars
    if tc('[П1](https://example.com/' + 'a' * 200 + ')') != len('П1'):
        problems.append('метка markdown-ссылки считается неверно')
    if tc('https://example.com/' + 'a' * 100) != 0:
        problems.append('bare-URL считается')
    if tc('www.example.com/page') != 0:
        problems.append('`www.`-URL считается')
    if tc('WWW.Example.COM/Path') != 0:
        problems.append('`WWW.`-URL считается (регистр)')
    if tc('![x](https://example.com/a.png)') != 0:
        problems.append('картинка-ссылка считается')
    if tc('$x + y$') != 0:
        problems.append('инлайн-формула считается')
    if tc('до [метка](https://example.org/a) после') != len('до метка после'):
        problems.append('текст вокруг ссылки искажён')
    if tc('[вики](https://en.wikipedia.org/wiki/A_(b))') != len('вики'):
        problems.append('ссылка со скобками в URL считается неверно')
    return problems


def test_inv_vis126_text_chars_without_url(built_site):
    """VIS-126 (VIS-20): _text_chars без URL; синтетика; 02-21 == 809, 16-14 == 841, 16-15 == 212, 02-1/2/3 =
    757/872/819; по корпусу 24 занятий text_chars совпадает с пересчётом; героев 4 — l02[6] c15, l02[7] c18,
    l16[10] gen048, l16[15] b10d-funnel (VIS-20: N=20); text_chars пилотов изменены VIS-20."""
    build = _load_build()
    src = BUILD.read_text(encoding='utf-8')
    assert _vis126_text_problems(build, src) == [], _vis126_text_problems(build, src)
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    l02, l16 = datas['l02'], datas['l16']
    s21, s14, s15 = l02['deck']['slides'][21], l16['deck']['slides'][14], l16['deck']['slides'][15]
    assert (s21['text_chars'], s21['layout']) == (809, 'text'), (s21['text_chars'], s21['layout'])
    assert (s14['text_chars'], s14['layout']) == (841, 'text'), (s14['text_chars'], s14['layout'])
    assert (s15['text_chars'], s15['layout']) == (212, 'hero'), (s15['text_chars'], s15['layout'])
    for n, want in ((1, 757), (2, 872), (3, 819)):
        s = l02['deck']['slides'][n]
        assert s['text_chars'] == want, (n, s['text_chars'], want)
    limit = _slide_tokens()['hero']['max_text_chars']
    heroes, changed, crossings = [], 0, []
    for slug, data in datas.items():
        cells = {c['i']: c for c in data.get('cells') or []}
        for slide in (data.get('deck') or {}).get('slides') or []:
            md = [i for i in slide.get('cells') or [] if (cells.get(i) or {}).get('type') == 'markdown']
            new = sum(build._text_chars(cells[i].get('source') or '') for i in md)
            old = sum(_old_text_chars(cells[i].get('source') or '', build) for i in md)
            assert slide.get('text_chars') == new, (slug, slide.get('n'), slide.get('text_chars'), new)
            if new != old:
                changed += 1
            if old > limit >= new:
                crossings.append((slug, slide.get('n'), old, new, slide.get('layout')))
                assert slide.get('figures') == 0, (slug, slide.get('n'), 'переход порога у фигурного слайда')
                assert slide.get('layout') != 'hero', (slug, slide.get('n'), 'переезд в hero')
            if slide.get('layout') == 'hero':
                heroes.append((slug, slide.get('n')))
    assert heroes == [('l02', 6), ('l02', 7), ('l16', 10), ('l16', 15)], heroes
    assert {c[:2] for c in crossings} <= {('l01', 29), ('l14', 14)}, crossings
    assert vis09c._vis82_problems(datas, env_dir, _slide_tokens()) == [], \
        vis09c._vis82_problems(datas, env_dir, _slide_tokens())[:5]
    out = ROOT / 'site_out' / 'vis09e'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'text-chars-facts.json').write_text(json.dumps({
        'changed_slides': changed, 'heroes': heroes, 'hero_threshold_crossings': crossings,
    }, ensure_ascii=False, indent=1), encoding='utf-8')
    print('VIS-126 text_chars changed slides:', changed, '| hero-threshold crossings:', crossings)


def test_inv_vis126_detectors_links_and_hero_caught(built_site):
    """VIS-126, детекторы: мутант _text_chars без _MD_LINK (ссылка считается целиком) и без _MD_URL (bare-URL
    считается) — красные; переезд hero (l08[18] text→hero, l02[21] text→hero) ловится VIS-82."""
    build = _load_build()
    src = BUILD.read_text(encoding='utf-8')
    assert _vis126_text_problems(build, src) == []
    no_link, no_link_src = _mutant_build(("text = _MD_LINK.sub(r'\\1', text)", 'text = text'))
    probs = _vis126_text_problems(no_link, no_link_src)
    assert probs, 'мутант без _MD_LINK не пойман'
    assert no_link._text_chars('[П1](https://example.com/' + 'a' * 200 + ')') > len('П1')
    no_url, no_url_src = _mutant_build(("text = _MD_URL.sub(' ', text)", 'text = text'))
    probs = _vis126_text_problems(no_url, no_url_src)
    assert probs, 'мутант без _MD_URL не пойман'
    assert no_url._text_chars('https://example.com/' + 'a' * 100) > 0
    # 02-21 у мутанта без _MD_LINK не равен 815
    env_dir = _built_env(built_site)
    datas = _lesson_data(env_dir, _manifest(env_dir))
    cells = {c['i']: c for c in datas['l02']['cells']}
    slide = datas['l02']['deck']['slides'][21]
    md = [i for i in slide['cells'] if (cells.get(i) or {}).get('type') == 'markdown']
    assert sum(no_link._text_chars(cells[i].get('source') or '') for i in md) != 809
    # переезд hero: l08[18] text→hero и l02[20] text→hero (VIS-19: c15/c18/gen048/b10d-funnel — герои;
    # l08[18] и c100 остаются text с кеглем в слоте < N)
    tokens = _slide_tokens()
    hero = copy.deepcopy(datas)
    hero['l08']['deck']['slides'][18]['layout'] = 'hero'
    assert vis09c._vis82_problems(hero, env_dir, tokens), 'l08[18] text→hero не пойман VIS-82'
    moved = copy.deepcopy(datas)
    moved['l02']['deck']['slides'][20]['layout'] = 'hero'
    assert vis09c._vis82_problems(moved, env_dir, tokens), 'text→hero не пойман VIS-82'


# ---------------------------------------------------------------- VIS-127: границы и стражи

def _closing_commit(cwd=ROOT, start=None):
    """Закрывающий коммит VIS-09e: последний коммит темы `VIS-09e:`, меняющий tests/test_VIS09e.py."""
    start = start or _start_commit(cwd)
    if start is None:
        return None
    out = _git('log', '--format=%H', f'{start}..HEAD', '--', 'tests/test_VIS09e.py', cwd=cwd)
    if out is None:
        return None
    for line in out.decode('utf-8').splitlines():
        sha = line.strip()
        if sha and TASK_TOPIC_RX.match(_commit_subject(sha, cwd)):
            return sha
    return None


def _task_commits(cwd=ROOT, start=None):
    """Коммиты задачи VIS-09e в окне START..HEAD: тема `VIS-09e:` и не только учётные пути формана."""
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


def _paths(base, end=None, cwd=ROOT):
    if end is not None:
        out = _git('diff', '--name-only', base, end, cwd=cwd)
        if out is None:
            return None
        return [ln for ln in out.decode('utf-8').splitlines() if ln]
    diff = _git('diff', '--name-only', base, cwd=cwd)
    untracked = _git('ls-files', '--others', '--exclude-standard', cwd=cwd)
    if diff is None or untracked is None:
        return None
    return sorted({ln for ln in diff.decode('utf-8').splitlines() + untracked.decode('utf-8').splitlines() if ln})


def outside_allowed(paths):
    return [p for p in paths if not any(re.match(rx, p) for rx in ALLOWED_RX)]


def in_forbidden(paths):
    return [p for p in paths if any(re.search(rx, p) for rx in FORBIDDEN_RX)]


def test_inv_vis127_boundary_task_diff_within_allowed():
    """VIS-127: пути коммитов темы `VIS-09e:` (окно от коммита спеки до последнего коммита темы, меняющего
    tests/test_VIS09e.py; учётные коммиты формана с бэклогом/PROGRESS/спеками игнорируются) ⊆ «Разрешённые пути»;
    путей из «Не входит» нет; нужные пути задачи в диффе есть."""
    start = _start_commit()
    if start is None:
        pytest.skip('нет коммита спеки specs/VIS-09e.md')
    closing = _closing_commit(start=start)
    if closing is None:
        pytest.skip('нет коммита темы VIS-09e: с tests/test_VIS09e.py')
    subject = _commit_subject(closing)
    assert subject.startswith('VIS-09e:'), subject
    commits = _task_commits(start=start)
    assert commits, 'коммитов задачи VIS-09e нет — граничный тест не проверил бы ничего'
    assert closing in commits, (closing, commits)
    task = _task_paths(start=start)
    assert task, 'дифф VIS-09e пуст — граничный тест не проверил бы ничего'
    for rel in ('tests/test_VIS09e.py', 'env/js/deck.js', 'env/css/app.css', 'env/build.py',
                'env/README.md', 'tests/README.md', 'tests/test_ENV01.py', 'reports/coder-VIS-09e.md'):
        assert rel in task, f'{rel} не вошёл в дифф VIS-09e'
    for rel in ('IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md', 'specs/VIS-09f.md'):
        assert rel not in task, f'учётный путь {rel} попал в дифф VIS-09e'
    for sha in commits:
        paths = _commit_paths(sha)
        assert outside_allowed(paths) == [], (sha, outside_allowed(paths))
        assert in_forbidden(paths) == [], (sha, in_forbidden(paths))
    assert outside_allowed(task) == [], f'вне разрешённых путей: {outside_allowed(task)}'
    assert in_forbidden(task) == [], f'пути из «Не входит»: {in_forbidden(task)}'


def test_inv_vis127_detector_lists():
    """VIS-127, детектор списков: разрешённые пути проходят, запрещённые (ноутбуки, figures, env кроме
    разрешённых, design, site, docs/decisions, backlog/PROGRESS, чужие спеки/тесты/отчёты) — forbidden;
    без строки `^tests/test_VIS09e\\.py$` в ALLOWED_RX путь красный."""
    allowed = [
        'specs/VIS-09e.md', 'env/js/deck.js', 'env/css/app.css', 'env/build.py', 'env/README.md',
        'tests/test_VIS09e.py', 'tests/test_VIS09b.py', 'tests/test_VIS09c.py', 'tests/test_VIS09d.py',
        'tests/test_VIS13.py', 'tests/test_ENV01.py', 'tests/README.md',
        'reports/coder-VIS-09e.md', 'reports/tester-VIS-09e.md', 'reports/reviewer-VIS-09e.md',
        'reports/cycles/VIS-09e-round-1.json',
    ]
    assert outside_allowed(allowed) == []
    assert in_forbidden(allowed) == []
    banned = [
        '1. Дизайн и анализ экспериментов/02. X/lecture.ipynb',
        '1. Дизайн и анализ экспериментов/16. X/lecture.ipynb',
        'figures/runner.py', 'figures/l16/manifest.json', 'course_viz/archetypes.py',
        'design/tokens.json', 'design/build_tokens.py', 'site/build_site.py',
        'env/manifest.json', 'env/data/l02.json', 'env/js/render.js', 'env/js/read.js',
        'tests/test_VIS09a.py', 'tests/test_ENV68.py', 'tests/test_AI_core_untouched.py',
        'tests/test_VIS08a.py', 'tests/test_VIS01.py',
        'specs/VIS-09d.md', 'specs/VIS-09f.md', 'specs/VIS-08b.md',
        'docs/decisions/0047-visual-language.md',
        'IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md', 'README.md',
        'reports/coder-VIS-09b.md', 'reports/cycles/VIS-09b-round-1.json',
    ]
    for path in banned:
        assert in_forbidden([path]), path
        assert outside_allowed([path]), path
    rx = r'^tests/test_VIS09e\.py$'
    assert rx in ALLOWED_RX
    ALLOWED_RX.remove(rx)
    try:
        assert outside_allowed(['tests/test_VIS09e.py']) == ['tests/test_VIS09e.py']
    finally:
        ALLOWED_RX.append(rx)
    assert outside_allowed(['tests/test_VIS09e.py']) == []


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
        ok = ok and _git('-c', 'user.name=vis09e', '-c', 'user.email=vis09e@example.com',
                         'commit', '-q', '-m', msg, cwd=repo) is not None
        head = _git('rev-parse', 'HEAD', cwd=repo) if ok else None
        sha = head.decode('ascii').strip() if head else None
        assert sha and sha not in shas, f'синтетический коммит «{msg}» не создан'
        shas.append(sha)
    return repo, shas


def test_inv_vis127_detector_synthetic_history(tmp_path):
    """VIS-127, детектор на синтетической истории: окно — коммиты темы `VIS-09e:` без учётных коммитов
    формана (бэклог/PROGRESS/спеки); закрывающий — последний `VIS-09e:`-коммит, меняющий tests/test_VIS09e.py;
    коммит задачи с запрещённым путём ловится; «учётный» коммит с запрещённым путём не игнорируется."""
    repo, (_base, spec, impl, round2, accounting, tester, reviewer, _later) = _synthetic_repo(tmp_path / 'task', [
        ('base', ['README.md']),
        ('spec', ['specs/VIS-09e.md']),
        ('VIS-09e: реализация', ['tests/test_VIS09e.py', 'env/js/deck.js', 'env/build.py']),
        ('VIS-09e: круг 2', ['env/css/app.css', 'env/README.md', 'reports/coder-VIS-09e.md']),
        ('VIS-09e: учёт', ['IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md', 'specs/VIS-09e.md', 'specs/VIS-09f.md']),
        ('VIS-09e: тесты', ['tests/test_VIS09e.py', 'tests/README.md', 'reports/tester-VIS-09e.md',
                            'tests/test_ENV01.py']),
        ('VIS-09e: отчёт ревьюера', ['reports/reviewer-VIS-09e.md']),
        ('после', ['figures/runner.py']),
    ])
    assert _start_commit(cwd=repo) == spec
    assert _closing_commit(cwd=repo, start=spec) == tester
    commits = _task_commits(cwd=repo, start=spec)
    assert set(commits) == {impl, round2, tester, reviewer}, commits
    assert accounting not in commits
    paths = _task_paths(cwd=repo, start=spec)
    assert paths == ['env/README.md', 'env/build.py', 'env/css/app.css', 'env/js/deck.js',
                     'reports/coder-VIS-09e.md', 'reports/reviewer-VIS-09e.md', 'reports/tester-VIS-09e.md',
                     'tests/README.md', 'tests/test_ENV01.py', 'tests/test_VIS09e.py'], paths
    assert outside_allowed(paths) == [] and in_forbidden(paths) == []
    for rel in ACCOUNTING_PATHS:
        assert rel not in paths, rel
    head = _paths(spec, 'HEAD', cwd=repo)
    assert 'figures/runner.py' in head
    assert 'figures/runner.py' not in paths
    # коммит задачи с запрещённым путём — красный
    repo, (_base, spec, _impl, _later) = _synthetic_repo(tmp_path / 'mutant', [
        ('base', ['README.md']),
        ('spec', ['specs/VIS-09e.md']),
        ('VIS-09e: реализация', ['tests/test_VIS09e.py', 'figures/runner.py']),
        ('после', ['tests/test_B05.py']),
    ])
    mutant = _task_paths(cwd=repo, start=spec)
    assert in_forbidden(mutant) == ['figures/runner.py']
    assert outside_allowed(mutant) == ['figures/runner.py']
    # «учётный» коммит с запрещённым путём (не только учётные файлы) — не игнорируется, красный
    repo, (_base, spec, acc, _later) = _synthetic_repo(tmp_path / 'accounting_mutant', [
        ('base', ['README.md']),
        ('spec', ['specs/VIS-09e.md']),
        ('VIS-09e: учёт', ['IMPROVEMENT-BACKLOG.md', 'figures/runner.py']),
        ('после', ['tests/test_B05.py']),
    ])
    assert acc in _task_commits(cwd=repo, start=spec), 'коммит с неучётным путём не должен игнорироваться'
    acc_paths = _task_paths(cwd=repo, start=spec)
    assert 'figures/runner.py' in in_forbidden(acc_paths)
    assert 'figures/runner.py' in outside_allowed(acc_paths)


# --- стражи VIS-127: байтовое равенство / allowlist

def _ast_top_level(src):
    """Верхнеуровневые функции и присваивания-имена → исходник узла (комментарии вне AST не видны)."""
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


def _pre_overflow(src):
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'PRE_OVERFLOW'
                                                for t in node.targets):
            val = ast.literal_eval(node.value)
            return {k: set(v) for k, v in val.items()}
    return None


_VIS09D_F2_ALLOWED = {
    'var:PILOT_DECK', 'var:DECK_SLIDES_TOTAL', 'var:EXPECTED_TITLES', 'var:READING_SLIDES',
    'fn:test_inv_vis101_browser_pilots_overflow_subset_and_n',
    'fn:test_inv_vis103_reading_deck_and_notebooks_untouched',
    # VIS-19: шкала/полы autoShrink/KaTeX-пол удалён/новые факты браузера
    'fn:_vis100_problems', 'fn:_katex_ladder_js', 'fn:_ladder_probe_js',
    'fn:test_inv_vis100_autoshrink_structure_and_floor',
    'fn:test_inv_vis100_detectors_steps_caption_removeproperty_and_overflow_caught',
    'fn:test_inv_vis100_browser_font_floor_on_overflow_slide', 'var:_FACTS_JS',
}
_VIS09D_F2_TITLES = {
    ('l02', 2): ('Ключевая идея РКИ', 'ATX H3'),
    ('l02', 3): ('Почему РКИ — золотой стандарт', 'ATX H3'),
    ('l02', 21): ('Итоги', 'ATX relaxed'),
    ('l16', 11): ('Визуализация и интерпретация графиков', 'предшествующий ATX H2'),
    ('l16', 13): ('Пример: корпус A/B-тестов компании', 'предшествующий ATX H2'),
    ('l16', 14): ('Что получилось', 'ATX H3'),
    ('l16', 15): ('Эффект малых исследований', 'предшествующий ATX H3'),
}
_VIS09D_F2_SHRUNK_OK = {'l02': {13}, 'l16': set()}  # VIS-20: измеренный Chrome-замер 02/16


def _top_value(src, name):
    """literal_eval верхнеуровневого присваивания `name` (или None)."""
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            try:
                return ast.literal_eval(node.value)
            except (ValueError, SyntaxError):
                return None
    return None


def _shrunk_ok_value(src):
    """SHRUNK_OK из локального присваивания в test_inv_vis101_browser_pilots_overflow_subset_and_n (или None)."""
    def ev(node):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, (ast.Set, ast.List, ast.Tuple)):
            vals = [ev(x) for x in node.elts]
            return set(vals) if isinstance(node, ast.Set) else vals
        if isinstance(node, ast.Dict):
            return {ev(k): ev(v) for k, v in zip(node.keys, node.values)}
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'set' and not node.args:
            return set()
        raise ValueError('unsupported literal')
    for node in ast.parse(src).body:
        if isinstance(node, ast.FunctionDef) and node.name == 'test_inv_vis101_browser_pilots_overflow_subset_and_n':
            for sub in ast.walk(node):
                if isinstance(sub, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'SHRUNK_OK'
                                                       for t in sub.targets):
                    try:
                        val = ev(sub.value)
                        return {k: set(v) for k, v in val.items()}
                    except (ValueError, SyntaxError, TypeError):
                        return None
    return None


def _vis09d_guard_problems(cur_src, base_src):
    """VIS-127: test_VIS09d.py — функции VIS-100/101/102/103/104 и прочие верхнеуровневые узлы байт-равны
    базе; PRE_OVERFLOW только не растёт (подмножество по каждому ключу); VIS-09f f2 разрешает ровно
    `_VIS09D_F2_ALLOWED` и пинит новые значения PILOT_DECK 22/17, DECK_SLIDES_TOTAL 503, EXPECTED_TITLES и
    измеренный SHRUNK_OK."""
    problems = []
    cur, base = _ast_top_level(cur_src), _ast_top_level(base_src)
    for name in sorted(set(cur) | set(base)):
        if name == 'var:PRE_OVERFLOW':
            continue
        if name in _VIS09D_F2_ALLOWED:
            if name not in cur:
                problems.append(f'test_VIS09d.py: удалено {name}')
            continue
        if name not in cur:
            problems.append(f'test_VIS09d.py: удалено {name}')
        elif name not in base:
            problems.append(f'test_VIS09d.py: добавлено {name} (вне разрешённого)')
        elif cur[name] != base[name]:
            problems.append(f'test_VIS09d.py: изменено {name}')
    bp, cp = _pre_overflow(base_src), _pre_overflow(cur_src)
    if bp is None or cp is None:
        problems.append('test_VIS09d.py: PRE_OVERFLOW не найден')
    else:
        if set(bp) != set(cp):
            problems.append('test_VIS09d.py: ключи PRE_OVERFLOW изменены')
        for key in bp:
            extra = cp.get(key, set()) - bp[key]
            if extra:
                problems.append(f'test_VIS09d.py: PRE_OVERFLOW[{key}] расширен: {sorted(extra)}')
    if _top_value(cur_src, 'PILOT_DECK') != {'l02': 22, 'l16': 16}:
        problems.append(f'test_VIS09d.py: PILOT_DECK != 22/16: {_top_value(cur_src, "PILOT_DECK")}')
    if _top_value(cur_src, 'DECK_SLIDES_TOTAL') != 502:
        problems.append(f'test_VIS09d.py: DECK_SLIDES_TOTAL != 502: {_top_value(cur_src, "DECK_SLIDES_TOTAL")}')
    titles = _top_value(cur_src, 'EXPECTED_TITLES')
    if not isinstance(titles, dict) or {k: tuple(v) for k, v in titles.items()} != _VIS09D_F2_TITLES:
        problems.append(f'test_VIS09d.py: EXPECTED_TITLES != таблице f2: {titles}')
    shrunk = _shrunk_ok_value(cur_src)
    if shrunk != _VIS09D_F2_SHRUNK_OK:
        problems.append(f'test_VIS09d.py: SHRUNK_OK != измеренному набору: {shrunk}')
    return problems


_VIS09B_ALLOWED_FNS = {
    'fn:test_vis28_29_browser_font_scale_and_overflow_indicator',
    # VIS-09f f1 (VIS-30/73/11): hero по фактическому слоту, одно изображение, ревизия 10
    'fn:_cell_image_count', 'fn:_hero_slot_w', 'fn:_hero_data_problems', 'fn:_hero_svg_checks',
    'fn:_hero_svg_font_problems', 'fn:_svg_output_font',
    'fn:test_vis30_hero_conditions_on_built_data', 'fn:test_vis30_synthetic_layout_rules',
    'fn:test_vis30_detector_mutant_hero_caught', 'fn:test_vis30_detector_hero_svg_font_below_n_is_caught',
    'fn:_vis73_static_problems', 'fn:_vis11_rebase_line', 'fn:_open_slide',
    # VIS-19: шкала 56/40/32/20/20, pad 48, 17 переменных, KaTeX = body, .mtight исключён из минимума,
    # футер допускает ellipsis .deck-block, ревизия 12
    'var:SLIDE_VAR_MAP', 'var:_FONT_FACTS_JS', 'fn:_canvas_problems', 'fn:_font_problems',
    'fn:_overflow_problems',
    'fn:test_vis28_detector_literal_and_below_min_and_n_read_from_tokens',
    'fn:test_vis28_browser_visible_text_mutant_and_hidden_mutant',
    'fn:test_vis30_detector_mutant_hero_caught',
    'var:READING_SLIDES',
}


def _vis09b_guard_problems(cur_src, base_src):
    """VIS-127: test_VIS09b.py — VIS-28/29/30/35/36/37 и прочие узлы байт-равны базе; допустимо менять только
    имена из _VIS09B_ALLOWED_FNS (VIS-28/29 и ре-бейзлайн VIS-09f f1); новый узел вне allowlist — проблема;
    для VIS-28/29 порог N×k, overflow != hidden и индикатор сохраняются."""
    problems = []
    cur, base = _ast_top_level(cur_src), _ast_top_level(base_src)
    for name in sorted(set(cur) | set(base)):
        if name not in cur:
            problems.append(f'test_VIS09b.py: удалено {name}')
        elif name not in base:
            if name not in _VIS09B_ALLOWED_FNS:
                problems.append(f'test_VIS09b.py: добавлено {name} (вне разрешённого)')
        elif cur[name] != base[name]:
            if name in _VIS09B_ALLOWED_FNS:
                body = cur[name] or ''
                if name == 'fn:test_vis28_29_browser_font_scale_and_overflow_indicator':
                    for token in ("assert facts['minSize'] >= n * facts['k'] - 0.5",
                                  "assert facts['indicator']",
                                  "assert facts['overflow'] != 'hidden'"):
                        if token not in body:
                            problems.append(f'test_VIS09b.py: {name} ослаблен — нет {token!r}')
            else:
                problems.append(f'test_VIS09b.py: изменено {name}')
    return problems


_VIS09C_ALLOWED_FNS = {
    'fn:_vis78_problems', 'fn:_vis82_problems',
    # VIS-09f f1 (VIS-82): hero по фактическому слоту, одно изображение; VIS-19: N=20, body_h=851,6, 4 героя
    'fn:_cell_image_count', 'fn:_hero_slot_w', 'fn:_deck_of_svg',
    'fn:test_inv_vis82_hero_requires_svg_font_at_least_n',
    'fn:test_inv_82_detector_hero_low_svg_font_caught',
    # VIS-09f f2: счётчики 503/22/17, 44/23, круг 3 заморожен на 4c822f4, слайд 2-изображений 02-14
    'fn:_round3_commits', 'fn:test_inv_vis78_marked_deck_only_marked_and_layout',
    'fn:test_inv_vis80_ai_core_layer',
    'var:PILOT_DECK', 'var:PILOT_READING', 'var:DECK_SLIDES_TOTAL', 'var:ROUND3_CLOSING', 'var:READING_SLIDES',
    # VIS-16: перевыгонка кеглей фигур — sha эталонов и инструмента (значения из манифестов)
    'var:C100_LIGHT', 'var:C100_DARK', 'var:GEN026_LIGHT', 'var:GEN026_DARK', 'var:TOOL_SHA',
    # VIS-16: у теста VIS-79 меняется только докстринг (sha инструмента)
    'fn:test_inv_vis79_figures_rebuilt_bytes_unchanged',
}


def _vis09c_guard_problems(cur_src, base_src):
    """VIS-127: test_VIS09c.py — VIS-79/80/83/31/32/33/34/77/81 байт-равны; разрешены только имена из
    _VIS09C_ALLOWED_FNS (VIS-78/82 и ре-бейзлайн VIS-09f f1); новый узел вне allowlist — проблема."""
    problems = []
    cur, base = _ast_top_level(cur_src), _ast_top_level(base_src)
    for name in sorted(set(cur) | set(base)):
        if name not in cur:
            problems.append(f'test_VIS09c.py: удалено {name}')
        elif name not in base:
            if name not in _VIS09C_ALLOWED_FNS:
                problems.append(f'test_VIS09c.py: добавлено {name} (вне разрешённого)')
        elif cur[name] != base[name] and name not in _VIS09C_ALLOWED_FNS:
            problems.append(f'test_VIS09c.py: изменено {name}')
    return problems


def _vis13_guard_problems(cur13, base13, cur09c, base09c):
    """VIS-127/134: test_VIS13.py меняется только при изменении tests/test_VIS09c.py (allowlist VIS-106);
    VIS-09f: при изменении test_VIS09c и test_VIS13 требуются allowlist'ы VIS09C_VIS09F_FNS и VIS09C_VIS09F2_FNS."""
    if cur09c == base09c:
        return [] if cur13 == base13 else ['test_VIS13.py изменён без изменения tests/test_VIS09c.py']
    missing = [name for name in ('VIS09C_VIS09F_FNS', 'VIS09C_VIS09F2_FNS') if name not in cur13]
    return [] if not missing else \
        [f'tests/test_VIS09c.py изменён, а в test_VIS13.py нет allowlist {", ".join(missing)}']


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


VIS09E_ENV01_EXTRAS = [
    r'^tests/test_VIS09e\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-09e\.md$',
    r'^reports/cycles/VIS-09e-.*\.json$',
]
# VIS-09f (f1): база test_ENV01 — коммит спеки VIS-09f (добавил specs/VIS-09f.md и 2 комментария);
# VIS-09e-блок уже в базе и защищён; кодер добавляет ровно 3 строки блока VIS-09f (+3/-0).
# VIS09F_ENV01_BASE остаётся базой VIS-134 test_VIS09f (константу проверяет test_VIS09f).
VIS09F_ENV01_BASE = '8ebcf37'
VIS09F_ENV01_RX = [
    r'^tests/test_VIS09f\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-09f\.md$',
    r'^reports/cycles/VIS-09f-.*\.json$',
]
# VIS-135 (T.5, ре-бейзлайн по решению формана 2026-12-20): база — коммит спеки VIS-135 `7edd436`, где
# `^specs/VIS-135\.md$` и 2 строки комментария уже есть; кодер VIS-135 добавляет ровно 4 строки блока
# VIS-135 (+4/-0): 3 шаблона + 1 строка комментария.
VIS135_ENV01_BASE = '7edd436'
VIS135_ENV01_RX = [
    r'^tests/test_VIS135\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-135\.md$',
    r'^reports/cycles/VIS-135-.*\.json$',
]
VIS135_ENV01_EXTRAS = [
    '    # VIS-135: пути реализации — тест, отчёты ролей и циклы задачи.',
    r'    r"^tests/test_VIS135\.py$",',
    r'    r"^reports/(coder|tester|reviewer)-VIS-135\.md$",',
    r'    r"^reports/cycles/VIS-135-.*\.json$",',
]
# Строки, которые коммит спеки VIS-135 `7edd436` уже добавил к базе `8ebcf37` (для вызова из
# замороженного test_VIS09f.py::_guard_problems, который передаёт базу 8ebcf37).
VIS135_ENV01_SPEC_LINES = [
    '    # VIS-135 (слайды: пересчёт autoShrink после загрузки шрифтов; холодный deep-link 16-14) — спека; тест, отчёты и циклы',
    '    # добавит кодер VIS-135.',
    r'    r"^specs/VIS-135\.md$",',
]
VIS09F_ENV01_ADDED = [
    r'    r"^tests/test_VIS09f\.py$",',
    r'    r"^reports/(coder|tester|reviewer)-VIS-09f\.md$",',
    r'    r"^reports/cycles/VIS-09f-.*\.json$",',
]
# VIS-136 (T.3, ре-бейзлайн по решению формана 2026-12-20): кодер VIS-136 добавляет ровно 4 строки блока
# VIS-136 (+4/-0): шаблон спеки (уже в коммите спеки `0d84954`) и 3 шаблона путей реализации. От базы
# 7edd436 (VIS-135) — +8/-0 (4 VIS-135 + 4 VIS-136); от базы 8ebcf37 (VIS-09f) — +14/-0.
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


def _env01_guard_problems(cur_src, base_src, with_vis16=False, with_vis19=False, with_vis20=False):
    """VIS-127/134/135/136/15/16/19 (T.3): test_ENV01.py — текущая база `VIS135_ENV01_BASE` (7edd436): кодер
    VIS-135 добавляет 4 строки VIS135_ENV01_EXTRAS, VIS-136 — 4 строки VIS136_ENV01_EXTRAS, VIS-15 — 5 строк
    vis15_extras, VIS-16 (with_vis16=True) — 4 строки vis16_extras, VIS-19 (with_vis19=True) — 4 строки:
    spec (в коммите спеки 3595b99), test, отчёты, циклы (diff 7edd436: +17→+21, 8ebcf37: +23→+27);
    блоки VIS-09e/09f/135/136/15/16/19 присутствуют ровно по одному разу. Для вызова из test_VIS09f.py
    допускается база `VIS09F_ENV01_BASE` (8ebcf37): +19/+23 без VIS-19 и +23/+27 с VIS-19."""
    vis15_rx = [
        r'^specs/VIS-15\.md$',
        r'^tests/test_VIS15\.py$',
        r'^tests/test_Q11\.py$',
        r'^reports/(coder|tester|reviewer)-VIS-15\.md$',
        r'^reports/cycles/VIS-15-.*\.json$',
    ]
    vis15_extras = [
        r'    r"^specs/VIS-15\.md$",',
        r'    r"^tests/test_VIS15\.py$",',
        r'    r"^tests/test_Q11\.py$",',
        r'    r"^reports/(coder|tester|reviewer)-VIS-15\.md$",',
        r'    r"^reports/cycles/VIS-15-.*\.json$",',
    ]
    vis16_rx = [
        r'^specs/VIS-16\.md$',
        r'^tests/test_VIS16\.py$',
        r'^reports/(coder|tester|reviewer)-VIS-16\.md$',
        r'^reports/cycles/VIS-16-.*\.json$',
    ]
    vis16_extras = [
        r'    r"^specs/VIS-16\.md$",',
        r'    r"^tests/test_VIS16\.py$",',
        r'    r"^reports/(coder|tester|reviewer)-VIS-16\.md$",',
        r'    r"^reports/cycles/VIS-16-.*\.json$",',
    ]
    vis19_rx = [
        r'^specs/VIS-19\.md$',
        r'^tests/test_VIS19\.py$',
        r'^reports/(coder|tester|reviewer)-VIS-19\.md$',
        r'^reports/cycles/VIS-19-.*\.json$',
        r'^docs/decisions/0048-.*\.md$',      # ADR 0048 (VIS-19 §2) — 5-я строка блока
    ]
    vis19_extras = [
        r'    r"^specs/VIS-19\.md$",',
        r'    r"^tests/test_VIS19\.py$",',
        r'    r"^reports/(coder|tester|reviewer)-VIS-19\.md$",',
        r'    r"^reports/cycles/VIS-19-.*\.json$",',
        r'    r"^docs/decisions/0048-.*\.md$",',
    ]
    vis20_rx = [
        r'^specs/VIS-20\.md$',
        r'^tests/test_VIS20\.py$',
        r'^reports/(coder|tester|reviewer)-VIS-20\.md$',
        r'^reports/cycles/VIS-20-.*\.json$',
    ]
    vis20_extras = [
        r'    r"^specs/VIS-20\.md$",',
        r'    r"^tests/test_VIS20\.py$",',
        r'    r"^reports/(coder|tester|reviewer)-VIS-20\.md$",',
        r'    r"^reports/cycles/VIS-20-.*\.json$",',
    ]
    extra15 = (vis15_extras + (vis16_extras if with_vis16 else [])
               + (vis19_extras if with_vis19 else [])
               + (vis20_extras if with_vis20 else []))
    extra15_rx = (vis15_rx + (vis16_rx if with_vis16 else [])
                  + (vis19_rx if with_vis19 else [])
                  + (vis20_rx if with_vis20 else []))
    problems = []
    cur_rx, base_rx = _allowed_rx_list(cur_src), _allowed_rx_list(base_src)
    if cur_rx is None or base_rx is None:
        return ['test_ENV01.py: ALLOWED_RX не найден']
    base_has_f = all(rx in base_rx for rx in [r'^specs/VIS-09f\.md$'] + VIS09F_ENV01_RX)
    base_has_135_spec = r'^specs/VIS-135\.md$' in base_rx
    if base_has_f and base_has_135_spec:
        expected_lines = list(VIS135_ENV01_EXTRAS) + list(VIS136_ENV01_EXTRAS) + extra15
        expected_rx = list(VIS135_ENV01_RX) + list(VIS136_ENV01_RX) + extra15_rx
        expected_diff = (13 + (4 if with_vis16 else 0) + (5 if with_vis19 else 0)
                         + (4 if with_vis20 else 0), 0)
    elif not base_has_f and not base_has_135_spec:
        expected_lines = (VIS09F_ENV01_ADDED + VIS135_ENV01_SPEC_LINES + VIS135_ENV01_EXTRAS
                          + VIS136_ENV01_EXTRAS + extra15)
        expected_rx = (VIS09F_ENV01_RX + [r'^specs/VIS-135\.md$'] + VIS135_ENV01_RX
                       + VIS136_ENV01_RX + extra15_rx)
        expected_diff = (19 + (4 if with_vis16 else 0) + (5 if with_vis19 else 0)
                         + (4 if with_vis20 else 0), 0)
    else:
        return ['test_ENV01.py: неподдерживаемая база (ожидались 8ebcf37 или 7edd436)']
    if cur_rx[:len(base_rx)] != base_rx:
        problems.append('test_ENV01.py: ALLOWED_RX изменён не только добавлением строк в конец')
    else:
        extra = cur_rx[len(base_rx):]
        if extra != expected_rx:
            problems.append(f'test_ENV01.py: добавлены не те строки: {extra}')
    for rx in [r'^specs/VIS-09e\.md$'] + VIS09E_ENV01_EXTRAS:
        if base_rx.count(rx) != 1 or cur_rx.count(rx) != 1:
            problems.append(f'test_ENV01.py: {rx} должно встречаться ровно 1 раз (блок VIS-09e — 4 строки)')
    for rx in [r'^specs/VIS-09f\.md$'] + VIS09F_ENV01_RX:
        if cur_rx.count(rx) != 1:
            problems.append(f'test_ENV01.py: {rx} должно встречаться ровно 1 раз (блок VIS-09f — 4 строки)')
    for rx in [r'^specs/VIS-135\.md$'] + VIS135_ENV01_RX:
        if cur_rx.count(rx) != 1:
            problems.append(f'test_ENV01.py: {rx} должно встречаться ровно 1 раз (блок VIS-135 — 4 строки)')
    for rx in VIS136_ENV01_RX:
        if cur_rx.count(rx) != 1:
            problems.append(f'test_ENV01.py: {rx} должно встречаться ровно 1 раз (блок VIS-136 — 4 строки)')
    for rx in vis15_rx:
        if cur_rx.count(rx) != 1:
            problems.append(f'test_ENV01.py: {rx} должно встречаться ровно 1 раз (блок VIS-15 — 5 строк)')
    if with_vis16:
        for rx in vis16_rx:
            if cur_rx.count(rx) != 1:
                problems.append(f'test_ENV01.py: {rx} должно встречаться ровно 1 раз (блок VIS-16 — 4 строки)')
    if with_vis19:
        for rx in vis19_rx:
            if cur_rx.count(rx) != 1:
                problems.append(f'test_ENV01.py: {rx} должно встречаться ровно 1 раз (блок VIS-19 — 4 строки)')
    if with_vis20:
        for rx in vis20_rx:
            if cur_rx.count(rx) != 1:
                problems.append(f'test_ENV01.py: {rx} должно встречаться ровно 1 раз (блок VIS-20 — 4 строки)')
    diff = list(difflib.unified_diff(base_src.splitlines(), cur_src.splitlines(), lineterm=''))
    adds = [ln[1:] for ln in diff if ln.startswith('+') and not ln.startswith('+++')]
    removes = [ln[1:] for ln in diff if ln.startswith('-') and not ln.startswith('---')]
    if adds != expected_lines:
        problems.append(f'test_ENV01.py: добавленные строки не равны ожидаемым: {adds}')
    if removes:
        problems.append(f'test_ENV01.py: удалены строки: {removes}')
    if (len(adds), len(removes)) != expected_diff:
        problems.append(f'test_ENV01.py: +{len(adds)}/-{len(removes)} строк к базе, ожидалось '
                        f'+{expected_diff[0]}/-{expected_diff[1]}')
    return problems


def test_inv_127_guards_not_weakened(built_site):
    """VIS-127/134/135/15 (T.5, f2): исторические стражи test_VIS09b/c/d/13 и test_ENV01 сверяются со снимком
    PRE_F2='1ab6539' (а не с живым деревом, которое меняет VIS-09f f2); test_ENV01 — без строк f2 (+19/-0 от
    8ebcf37); живая часть: 513/503, 02 — 22, 16 — 17, schema_version=2; 02 — через слой VIS09F и критерий 1,
    16 — через sha снимка VIS09F_NB_SHA['16']; детекторы мутантов стражей."""
    start = _start_commit()
    if start is None:
        pytest.skip('нет коммита спеки specs/VIS-09e.md')
    PRE_F2 = '1ab6539'
    # Историческая база guard-проверок — снимок PRE_F2 (состояние f1); текущее дерево — f2 (изменения разрешены
    # только именами allowlist и пиннятся фактическими значениями).
    base_d = _git_text(f'{PRE_F2}:tests/test_VIS09d.py')
    base_b = _git_text(f'{PRE_F2}:tests/test_VIS09b.py')
    base_c = _git_text(f'{PRE_F2}:tests/test_VIS09c.py')
    base_13 = _git_text(f'{PRE_F2}:tests/test_VIS13.py')
    base_env01 = _git_text(f'{VIS135_ENV01_BASE}:tests/test_ENV01.py')
    assert all(x is not None for x in (base_d, base_b, base_c, base_13, base_env01)), 'база PRE_F2 не читается'
    cur_d = (ROOT / 'tests' / 'test_VIS09d.py').read_text(encoding='utf-8')
    cur_b = (ROOT / 'tests' / 'test_VIS09b.py').read_text(encoding='utf-8')
    cur_c = (ROOT / 'tests' / 'test_VIS09c.py').read_text(encoding='utf-8')
    cur_13 = (ROOT / 'tests' / 'test_VIS13.py').read_text(encoding='utf-8')
    cur_env01 = _git_text(f'{PRE_F2}:tests/test_ENV01.py')
    assert all(x is not None for x in (cur_d, cur_b, cur_c, cur_13, cur_env01)), 'снимок PRE_F2 не читается'
    problems = []
    problems += _vis09d_guard_problems(cur_d, base_d)
    problems += _vis09b_guard_problems(cur_b, base_b)
    problems += _vis09c_guard_problems(cur_c, base_c)
    problems += _vis13_guard_problems(cur_13, base_13, cur_c, base_c)
    problems += _env01_guard_problems(cur_env01, base_env01)
    # живой test_ENV01: VIS-16 (+4) и VIS-19 (+5: спека, тест, отчёты, циклы, ADR 0048) добавили ровно 9 строк
    live_env01 = (ROOT / 'tests' / 'test_ENV01.py').read_text(encoding='utf-8')
    assert _line_diff_counts(cur_env01, live_env01) == (13, 0), \
        'VIS-16 + VIS-19 + VIS-20: test_ENV01.py изменён не ровно на +13/-0 строк'
    assert _env01_guard_problems(live_env01, base_env01, with_vis16=True, with_vis19=True, with_vis20=True) == [], \
        _env01_guard_problems(live_env01, base_env01, with_vis16=True, with_vis19=True, with_vis20=True)[:5]
    assert problems == [], problems[:10]
    # Детекторы (на снимке PRE_F2): расширение PRE_OVERFLOW, правка VIS-100/102, VIS-80/83, VIS-28/29/30 — красные
    assert _vis09d_guard_problems(cur_d.replace("'l16': {13, 14},", "'l16': {13, 14, 15},", 1), base_d), \
        'расширение PRE_OVERFLOW не поймано'
    mut_d = cur_d.replace('def _vis101_problems(js):', 'def _vis101_problems(js):  # mutant', 1)
    assert mut_d != cur_d
    assert _vis09d_guard_problems(mut_d, base_d), 'правка защищённой VIS-101 не поймана'
    mut_c = cur_c.replace('def _vis83_reading_problems(build, nb_plain, variants, expected_slides):',
                          'def _vis83_reading_problems(build, nb_plain, variants, expected_slides):  # mutant', 1)
    assert mut_c != cur_c
    assert _vis09c_guard_problems(mut_c, base_c), 'правка VIS-83 не поймана'
    mut_b = cur_b.replace('def test_vis35_button_key_switch_and_static_reading():',
                          'def test_vis35_button_key_switch_and_static_reading():  # mutant', 1)
    assert mut_b != cur_b
    assert _vis09b_guard_problems(mut_b, base_b), 'правка VIS-35 не поймана'
    mut_b2 = cur_b.replace("assert facts['minSize'] >= n * facts['k'] - 0.5, (facts, n)",
                           "assert facts['minSize'] >= 0, (facts, n)", 1)
    assert mut_b2 != cur_b
    assert _vis09b_guard_problems(mut_b2, base_b), 'ослабление порога N×k в VIS-28 не поймано'
    mut_e = cur_env01.replace('    r"^tests/test_VIS09e\\.py$",\n', '', 1)
    assert mut_e != cur_env01
    assert _env01_guard_problems(mut_e, base_env01), 'удаление строки белого списка VIS-09e не поймано'
    extra_e = cur_env01.replace('    r"^specs/VIS-09e\\.md$",\n',
                                '    r"^specs/VIS-09e\\.md$",\n    r"^tests/test_OTHER\\.py$",\n', 1)
    assert extra_e != cur_env01
    assert _env01_guard_problems(extra_e, base_env01), 'лишняя строка белого списка не поймана'
    # Счётчики корпуса (живые)
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    assert manifest.get('schema_version') == SCHEMA_VERSION
    assert len(manifest['lessons']) == 24
    assert sum(l['slides'] for l in manifest['lessons']) == READING_SLIDES
    assert sum(l['deck_slides'] for l in manifest['lessons']) == DECK_SLIDES_TOTAL
    by_slug = {l['slug']: l for l in manifest['lessons']}
    for slug, count in PILOT_DECK.items():
        assert by_slug[slug]['deck_slides'] == count, (slug, by_slug[slug]['deck_slides'])
    # История: от START до снимка PRE_F2 ноутбуки и figures/** не изменены
    diff = _git('diff', '--name-only', start, PRE_F2)
    assert diff is not None
    changed = [ln for ln in diff.decode('utf-8').splitlines() if ln]
    bad = [p for p in changed
           if re.match(r'^1\. Дизайн и анализ экспериментов/.+\.ipynb$', p) or p.startswith('figures/')]
    assert bad == [], f'снимок PRE_F2 изменил ноутбуки/фигуры: {bad}'
    # Байты ноутбуков 02/16 до f2 равны START
    for num, slug in PILOTS.items():
        rel = _pilot_nb_path(num).relative_to(ROOT).as_posix()
        base_bytes = _git_bytes(f'{start}:{rel}')
        pre_bytes = _git_bytes(f'{PRE_F2}:{rel}')
        assert base_bytes is not None and pre_bytes is not None, (start, rel)
        assert hashlib.sha256(base_bytes).hexdigest() == hashlib.sha256(pre_bytes).hexdigest(), \
            (slug, 'ноутбук изменён до f2')
    # Живая 02: слой VIS09F и критерий 1; живая 16: sha снимка VIS09F_NB_SHA
    import test_AI_core_untouched as ai
    import test_VIS09f as vis09f
    base_sha = ai.resolve_base()
    assert ai._pinned_vis09f_layer_errors(base_sha) == []
    assert ai.core_files_errors(base_sha, ROOT, keys=['02']) == []
    assert hashlib.sha256(_pilot_nb_path('16').read_bytes()).hexdigest() == vis09f.VIS09F_NB_SHA['16'], \
        'ноутбук 16 не равен состоянию VIS09F'
    assert hashlib.sha256(_pilot_nb_path('02').read_bytes()).hexdigest() == vis09f.VIS09F_NB_SHA['02'], \
        'ноутбук 02 не равен состоянию VIS09F'
