"""VIS-09d — причёсывание слайдов пилота 02/16 (specs/VIS-09d.md): (а) авто-уменьшение кегля текста при
переполнении до N = `slide.font.min` в `env/js/deck.js`, (б) заголовки code-стартовых слайдов из существующего
текста ноутбука в `env/build.py`; ре-бейзлайн title-проверок VIS-31/72/78 (только формула ожидания).

Инварианты:
  VIS-100 (структурный + браузерный стенд)  в deck.js есть `autoShrink()`/`contentOverflow()`; уменьшаются только
                                `--slide-font-title/lead/body`, caption не трогается; ступени 4 px,
                                `value = max(пол ≥ N, дефолт − 4·s)`, ни одна ступень не ниже N = slide.font.min;
                                на слайдах с KaTeX пол заголовка 2N (скрипты `.mtight` = 0.5em от `.katex`, иначе
                                VIS-28-browser: minSize 12 < N); уменьшение только через `style.setProperty(...)`,
                                без новых font-size-правил в CSS, `overflow: hidden` нет; сброс через removeProperty
                                в начале каждого рендера; (стенд) computed кегль видимого текста переполненного
                                слайда ≥ N × k (VIS-28 не нарушен), индикатор на самом длинном текстовом слайде
                                с формулой сохраняется.
  VIS-101 (структурный + браузерный)  `contentOverflow()` — прежняя формула в координатах холста
                                (`offsetTop/offsetHeight`/`scrollHeight`/`clientHeight`, не transform/scale);
                                фигуры не масштабируются; (02/16) множество слайдов с `.deck-overflow` после (а)
                                ⊆ PRE_OVERFLOW (Ф.9), на каждом переполненном `--slide-font-body` == N; на
                                непереполненных — дефолт (сброс переменных работает).
  VIS-102 (структурный + контентный)  `_deck_slide_title` с порядком ATX relaxed → bold-лид → предшествующий
                                ATX H2–H4 (окно 8) → «Слайд N+1»; 5 слайдов таблицы Т.2 получают свои заголовки;
                                каждый title — подстрока markdown-stripped source ячейки; уже-ATX заголовки не
                                изменились; `_slide_title` (чтение) байт-равен базе.
  VIS-103 (структурный + контентный)  чтение/колода не задеты: sum(slides) == 513, sum(deck_slides) == 500,
                                02 — 20, 16 — 16; schema_version == 2; ноутбуки 02/16 байт-равны базе.
  VIS-104 (структурный + детекторы)  дифф START..<закрывающий> ⊆ «Разрешённые пути», путей из «Не входит» нет;
                                детекторы списков и синтетической истории (образец test_VIS07.py::test_inv_vis68_*).

Браузерные проверки — headless Chrome/Edge по CDP (`test_ENV26`), без браузера — skip с причиной (как VIS-09b).
N = `slide.font.min` и дефолты кегля читаются из `design/tokens.json` (литерал N в тестах — дефект).
"""
import ast
import hashlib
import importlib.util
import json
import math
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
ENV = ROOT / 'env'
BUILD = ENV / 'build.py'
DECK_JS = ENV / 'js' / 'deck.js'
CSS = ENV / 'css' / 'app.css'
TOKENS = ROOT / 'design' / 'tokens.json'
COURSE = ROOT / '1. Дизайн и анализ экспериментов'

PILOTS = {'02': 'l02', '16': 'l16'}
PILOT_DECK = __import__('_facts').corpus()['pilot_deck']
READING_SLIDES = __import__('_facts').corpus()['reading_slides']
DECK_SLIDES_TOTAL = __import__('_facts').corpus()['deck_slides_total']
SCHEMA_VERSION = 2

# VIS-101: переполненные слайды 02/16 ДО (а) (specs/VIS-09d.md Ф.9, номера n колоды 0-based).
PRE_OVERFLOW = {
    'l02': {1, 8, 9, 11, 12, 14, 15, 16, 18, 19},
    'l16': {13, 14},
}

# VIS-102: таблица «слайд → новый заголовок → правило» (specs/VIS-09d.md Т.2; f2 VIS-09f — новая нумерация).
EXPECTED_TITLES = {
    ('l02', 2): ('Идеальный эксперимент: две параллельные вселенные', 'bold-лид'),
    ('l02', 3): ('Уровни уверенности доказательства', 'bold-лид'),
    ('l02', 27): ('Итоги: от бизнес-гипотезы к обоснованному решению', 'ATX relaxed'),
    ('l16', 11): ('Визуализация и интерпретация графиков', 'предшествующий ATX H2'),
    ('l16', 13): ('Пример: корпус A/B-тестов компании', 'предшествующий ATX H2'),
    ('l16', 14): ('Что получилось', 'ATX H3'),
    ('l16', 15): ('Эффект малых исследований', 'предшествующий ATX H3'),
}

# VIS-104: база разведки specs/VIS-09d.md; START — родитель первого коммита, добавившего tests/test_VIS09d.py.
BOUNDARY_BASE = 'ad3ad99'
# VIS-104 (Т.7 и уточнение формана, круг 2/3): коммит задачи — тема `VIS-09d:`, кроме учётных коммитов формана
# (только бэклог/PROGRESS/спеки других задач/уточнения спеки/белый список — без кода и тестов задачи).
TASK_TOPIC_RX = re.compile(r'^VIS-09d:')
ACCOUNTING_PATHS = {
    'IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md', 'specs/VIS-08b.md', 'specs/VIS-14.md',
    # учётный 24470b6 также добавил уточнение Т.1/Т.7 в спеку VIS-09d и 4 строки белого списка VIS-14/VIS-08b
    'specs/VIS-09d.md', 'tests/test_ENV01.py',
}
ALLOWED_RX = [
    r'^specs/VIS-09d\.md$',
    r'^env/build\.py$',
    r'^env/js/deck\.js$',
    r'^env/css/app\.css$',
    r'^env/README\.md$',
    r'^tests/test_VIS09d\.py$',
    r'^tests/test_VIS09b\.py$',
    r'^tests/test_VIS09c\.py$',
    r'^tests/test_VIS13\.py$',
    r'^tests/test_ENV01\.py$',
    r'^tests/README\.md$',
    r'^reports/(coder|tester|reviewer)-VIS-09d\.md$',
    r'^reports/cycles/VIS-09d-.*\.json$',
]
FORBIDDEN_RX = [
    r'^1\. Дизайн и анализ экспериментов/.+\.ipynb$',
    r'^figures/', r'^course_viz/', r'^design/', r'^site/',
    r'^env/(?!build\.py$|js/deck\.js$|css/app\.css$|README\.md$)',
    r'^docs/decisions/', r'^IMPROVEMENT-BACKLOG\.md$', r'^docs/PROGRESS\.md$',
    r'^README\.md$',
    r'^specs/(?!VIS-09d\.md$)',
    r'^tests/(?!test_VIS09d\.py$|test_VIS09b\.py$|test_VIS09c\.py$|test_VIS13\.py$|test_ENV01\.py$|README\.md$)',
    r'^reports/(?!(coder|tester|reviewer)-VIS-09d\.md$|cycles/VIS-09d-.*\.json$)',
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
    spec = importlib.util.spec_from_file_location('env_build_vis09d', str(BUILD))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _git(*args, cwd=ROOT):
    try:
        r = subprocess.run(['git', '-c', 'core.quotepath=off', *args], cwd=cwd, capture_output=True)
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


def _git_text(spec, cwd=ROOT):
    out = _git('show', spec, cwd=cwd)
    return out.decode('utf-8') if out is not None else None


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


def _load_pilot_nb(slug):
    num = [n for n, s in PILOTS.items() if s == slug][0]
    return json.loads(_pilot_nb_path(num).read_text(encoding='utf-8'))


def _src(cell):
    s = cell.get('source', '')
    return ''.join(s) if isinstance(s, list) else (s or '')


def _title_in_sources(title, nb_cells):
    """VIS-09d Т.4: заголовок — подстрока source какой-то markdown-ячейки ноутбука (сам заголовок
    извлекается из source без разметки `#`/`**`/`__`); сырой source, чтобы не портить ссылки с `_`."""
    return any(title in _src(c) for c in nb_cells if c.get('cell_type') == 'markdown')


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


def _css_slide_block(css):
    a, b = css.find('/* @slide:begin */'), css.find('/* @slide:end */')
    block = css[a:b] if a != -1 and b != -1 else ''
    return re.sub(r'/\*.*?\*/', '', block, flags=re.S)


def _font_sizes(css_block):
    return [v.strip() for v in re.findall(r'font-size\s*:\s*([^;]+);', css_block)]


# ---------------------------------------------------------------- VIS-100: автокегль не ниже N

def _vis100_problems(js, css, tokens):
    """VIS-100 (VIS-19/22): структура автокегля — только title/body (lead удалён VIS-22), ступени 4 px, setProperty,
    сброс removeProperty до первого замера, caption не трогается, фигуры/раскладка не масштабируются, overflow: hidden
    нет (кроме ellipsis .deck-block), CSS font-size только var(--slide-*). Полы VIS-22: title N+2·4, body N;
    KaTeX-пола 2N и hasKatex нет. Шкала VIS-22: title/body 48/32 (полы 28/20), caption/min 20;
    SHRINK_VARS = title/body."""
    n = tokens['slide']['font']['min']
    problems = []
    shrink = _js_function_body(js, 'autoShrink')
    over = _js_function_body(js, 'contentOverflow')
    render = _js_function_body(js, 'renderSlide')
    if shrink is None:
        problems.append('в deck.js нет функции autoShrink()')
    if over is None:
        problems.append('в deck.js нет функции contentOverflow()')
    if render is None:
        problems.append('в deck.js нет функции renderSlide()')
    if render is not None:
        if 'autoShrink()' not in render:
            problems.append('renderSlide не вызывает autoShrink()')
        if 'contentOverflow()' not in render:
            problems.append('renderSlide не вызывает contentOverflow()')
        if render.find('autoShrink()') > render.find('deck-overflow'):
            problems.append('autoShrink() вызывается после пометки .deck-overflow')
        if render.find('autoShrink()') > render.find('contentOverflow()'):
            problems.append('autoShrink() не перед проверкой contentOverflow()')
    shrink_vars = re.search(r'SHRINK_VARS\s*=\s*\[([^\]]*)\]', js)
    names = re.findall(r"['\"](--[\w-]+)['\"]", shrink_vars.group(1)) if shrink_vars else []
    expected_vars = ['--slide-font-title', '--slide-font-body']
    if names != expected_vars:
        problems.append(f'SHRINK_VARS {names!r} != {expected_vars!r}')
    if '--slide-font-caption' in names or re.search(r"setProperty\(\s*['\"]--slide-font-caption['\"]", js):
        problems.append('caption уменьшается (--slide-font-caption)')
    set_vars = re.findall(r"setProperty\(\s*['\"](--[\w-]+)['\"]", js)
    if set_vars and sorted(set(set_vars)) != sorted(expected_vars):
        problems.append(f'setProperty по неслайд-переменным: {sorted(set(set_vars))}')
    step = re.search(r'SHRINK_STEP\s*=\s*(\d+)', js)
    if not step or int(step.group(1)) != 4:
        problems.append('ступень автокегля не 4 px (SHRINK_STEP)')
    if shrink is not None:
        flat = re.sub(r'\s+', ' ', shrink)
        if 'Math.max(floor, defaults[name] - SHRINK_STEP * s)' not in flat:
            problems.append('лестница не clamp(max(пол, дефолт − 4·s))')
        # полы — в обеих точках (расчёт steps и присвоение value): по два вхождения каждого
        for pat, label in (("const floor = name === '--slide-font-title' ? min + 2 * SHRINK_STEP : min;",
                            'пол заголовка не N+2·4 или тела не N (VIS-22)'),
                           ("name === '--slide-font-title' ? min + 2 * SHRINK_STEP", 'пол заголовка не N+2·4 (VIS-22)')):
            if flat.count(pat) < 2:
                problems.append(label)
        if '--slide-font-lead' in shrink or '--slide-font-lead' in js:
            problems.append('lead-ветка вернулась в deck.js (VIS-22: lead удалён)')
        if 'hasKatex' in js or re.search(r'min \* 2\b', js):
            problems.append('в deck.js остался KaTeX-пол (hasKatex/min * 2) — VIS-19 удаляет его')
        if shrink.count('if (!contentOverflow()) return;') < 2:
            problems.append('autoShrink без раннего выхода при отсутствии переполнения')
        if 'removeProperty' not in shrink:
            problems.append('нет сброса inline-переменных (removeProperty)')
        elif shrink.find('removeProperty') > shrink.find('contentOverflow()'):
            problems.append('сброс removeProperty не в начале autoShrink()')
        for token in ("'figure'", '"figure"', "'img'", '"img"', 'stage', 'layout', '.style.height', '.style.width'):
            if token in shrink:
                problems.append(f'autoShrink трогает не текст: {token}')
        if 'style.setProperty(name, value + \'px\')' not in flat:
            problems.append('уменьшение не через style.setProperty(name, value + \'px\')')
    if re.search(r'\bfontSize\s*[:=]', js):
        problems.append('прямое задание fontSize в JS (нужно setProperty)')
    for m in re.finditer(r"['\"](-?[\d.]+)px['\"]", js):
        problems.append(f'литерал кегля в deck.js: {m.group(0)}')
    block = _css_slide_block(css)
    if re.search(r'overflow(?:-[xy])?\s*:\s*(?:hidden|clip)\b',
                 re.sub(r'[^{}]*\.deck-block[^{}]*\{[^{}]*\}', '', block)):
        problems.append('слайдовый CSS обрезает переполнение (overflow: hidden/clip)')
    if re.search(r'\.overflow\s*=\s*[\'"](?:hidden|clip)[\'"]', js):
        problems.append('deck.js ставит overflow: hidden/clip')
    for value in _font_sizes(block):
        if not re.fullmatch(r'var\(\s*--slide-[\w-]+\s*\)', value):
            problems.append(f'CSS font-size {value!r} не var(--slide-*)')
    # Лестница VIS-22 из токенов: полы title N+8, body N; ступень 4; ни одной < пола.
    floors = {'title': n + 8, 'body': n}
    for name in ('title', 'body'):
        default = tokens['slide']['font'][name]
        values, s = [], 1
        while True:
            v = max(floors[name], default - 4 * s)
            values.append(v)
            if v == floors[name]:
                break
            s += 1
        if min(values) < floors[name] or values[-1] != floors[name]:
            problems.append(f'ступени {name} выходят за пол {floors[name]}: {values}')
    steps = max(math.ceil(max(0, tokens['slide']['font'][name] - floors[name]) / 4)
                for name in ('title', 'body'))
    for s in range(1, steps + 1):
        vals = {name: max(floors[name], tokens['slide']['font'][name] - 4 * s) for name in floors}
        if not (vals['title'] > vals['body'] >= tokens['slide']['font']['caption'] >= n):
            problems.append(f'иерархия нарушена на шаге {s}: {vals}')
    return problems


def _ladder_probe_js(js, tokens):
    """VIS-22: исполняет лестницу JS-формулы в Python по константам из deck.js (полы title N+8, body N) —
    для детектора/сверки с токенами."""
    step = int(re.search(r'SHRINK_STEP\s*=\s*(\d+)', js).group(1))
    n = tokens['slide']['font']['min']
    floors = {'title': n + 2 * step, 'body': n}
    out = {}
    for name in ('title', 'body'):
        default = tokens['slide']['font'][name]
        s, values = 1, []
        while True:
            v = max(floors[name], default - step * s)
            values.append(v)
            if v == floors[name]:
                break
            s += 1
        out[name] = values
    return out


def _katex_ladder_js(js, tokens):
    """VIS-22: лестница autoShrink без KaTeX-пола: полы title N+2·4, body N; шагов столько же,
    сколько в JS (steps по максимальному числу ступеней); каждая ступень ≥ своего пола, title > body и
    body ≥ caption ≥ N."""
    step = int(re.search(r'SHRINK_STEP\s*=\s*(\d+)', js).group(1))
    n = tokens['slide']['font']['min']
    font = tokens['slide']['font']
    floors = {'title': n + 2 * step, 'body': n}
    steps = max(math.ceil(max(0, font[name] - floors[name]) / step) for name in floors)
    out = {}
    for name in ('title', 'body'):
        out[name] = [max(floors[name], font[name] - step * s) for s in range(1, steps + 1)]
    return out


def test_inv_vis100_autoshrink_structure_and_floor():
    """VIS-100 (VIS-19/22): autoShrink/contentOverflow в deck.js; уменьшаются только title/body через
    setProperty; caption не трогается; ступени 4 px, полы title N+8/body N; сброс removeProperty;
    CSS без новых font-size; overflow нет (кроме .deck-block); KaTeX-пола 2N нет."""
    js = DECK_JS.read_text(encoding='utf-8')
    css = CSS.read_text(encoding='utf-8')
    tokens = _tokens()
    assert _vis100_problems(js, css, tokens) == [], _vis100_problems(js, css, tokens)
    ladder = _ladder_probe_js(js, tokens)
    n = _min_font()
    assert min(min(v) for v in ladder.values()) == n, ladder
    # Таблица лестницы VIS-22: title 48→…→28, body 32→…→20 (дефолты — из tokens.json).
    font = tokens['slide']['font']
    assert ladder['title'][0] == max(n, font['title'] - 4), ladder
    assert ladder['title'][-1] == n + 8 and ladder['body'][-1] == n, ladder
    assert ladder['title'] == [44, 40, 36, 32, 28], ladder
    assert ladder['body'] == [28, 24, 20], ladder
    kladder = _katex_ladder_js(js, tokens)
    assert min(min(v) for v in kladder.values()) >= n, kladder
    assert min(kladder['title']) == n + 8, kladder
    assert min(kladder['body']) == n, kladder
    for s in range(len(kladder['title'])):
        t, b = kladder['title'][s], kladder['body'][s]
        assert t > b >= font['caption'] >= n, (s, t, b, font['caption'])
    assert 'hasKatex' not in js and 'min * 2' not in js


def test_inv_vis100_detectors_steps_caption_removeproperty_and_overflow_caught():
    """VIS-100, детекторы: ступень ниже N, снятый/неверный пол (KaTeX 2N, пол title/lead ниже N), caption в
    списке, нет сброса, нет раннего выхода, литерал кегля и overflow: hidden — красные."""
    js = DECK_JS.read_text(encoding='utf-8')
    css = CSS.read_text(encoding='utf-8')
    tokens = _tokens()
    assert _vis100_problems(js, css, tokens) == []
    # 1) убран clamp max(пол, …) — ступень может уйти ниже пола
    no_clamp = js.replace('Math.max(floor, defaults[name] - SHRINK_STEP * s)', 'defaults[name] - SHRINK_STEP * s')
    assert no_clamp != js
    assert _vis100_problems(no_clamp, css, tokens), 'ступень ниже пола не поймана'
    # 1б) пол заголовка снят до N — ломает иерархию (title = body на последней ступени)
    no_floor = js.replace('min + 2 * SHRINK_STEP', 'min', 1)
    assert no_floor != js
    assert _vis100_problems(no_floor, css, tokens), 'снятый пол title N+8 не пойман'
    # 1в) пол тела снят ниже N — ломает body ≥ N (VIS-22: lead удалён)
    no_body = js.replace('min + 2 * SHRINK_STEP : min;', 'min + 2 * SHRINK_STEP : min - 4;')
    assert no_body != js
    assert _vis100_problems(no_body, css, tokens), 'снятый пол body N не пойман'
    # 1в-2) lead-ветка вернулась — красный (VIS-22: lead удалён)
    lead_back = js.replace("const SHRINK_VARS = ['--slide-font-title', '--slide-font-body'];",
                           "const SHRINK_VARS = ['--slide-font-title', '--slide-font-lead', '--slide-font-body'];")
    assert lead_back != js
    assert _vis100_problems(lead_back, css, tokens), 'возврат lead в SHRINK_VARS не пойман'
    # 1г) KaTeX-пол 2N возвращён (hasKatex/min * 2) — красный
    back = js.replace('const floor = name === \'--slide-font-title\' ? min + 2 * SHRINK_STEP',
                      "const hasKatex = !!canvas.querySelector('.katex');\n"
                      "    const floor = name === '--slide-font-title' && hasKatex ? min * 2 : min", 1)
    if back == js:
        back = js.replace("const floor = name === '--slide-font-title' ? min + 2 * SHRINK_STEP",
                          "const hasKatex = !!canvas.querySelector('.katex');\n"
                          "    const floor = name === '--slide-font-title' && hasKatex ? min * 2 : min")
    assert back != js
    assert _vis100_problems(back, css, tokens), 'возврат KaTeX-пола 2N не пойман'
    # 2) caption попал в уменьшаемые переменные
    with_caption = js.replace("const SHRINK_VARS = ['--slide-font-title', '--slide-font-body'];",
                              "const SHRINK_VARS = ['--slide-font-title', '--slide-font-body', "
                              "'--slide-font-caption'];")
    assert with_caption != js
    assert _vis100_problems(with_caption, css, tokens), 'уменьшение caption не поймано'
    # 3) нет сброса removeProperty — inline-кегль залипает между слайдами
    no_reset = js.replace("for (const name of SHRINK_VARS) canvas.style.removeProperty(name);", '')
    assert no_reset != js
    assert _vis100_problems(no_reset, css, tokens), 'отсутствие сброса не поймано'
    # 3б) нет раннего выхода при отсутствии переполнения
    no_early = js.replace('  if (!contentOverflow()) return;\n  const min = cssPx', '  const min = cssPx', 1)
    assert no_early != js
    assert _vis100_problems(no_early, css, tokens), 'правка autoShrink (нет раннего выхода) не поймана'
    # 4) литерал кегля вместо токена переменной
    literal = js.replace("canvas.style.setProperty(name, value + 'px');",
                         "canvas.style.setProperty(name, '24px');")
    assert literal != js
    assert _vis100_problems(literal, css, tokens), 'литерал кегля не пойман'
    # 5) overflow: hidden в слайдовом CSS
    hidden = css.replace('.deck-canvas {\n  position: relative;\n  box-sizing: border-box;',
                         '.deck-canvas {\n  position: relative;\n  overflow: hidden;\n  box-sizing: border-box;', 1)
    assert hidden != css
    assert _vis100_problems(js, hidden, tokens), 'overflow: hidden не пойман'
    # 6) font-size литералом в CSS
    lit_css = css.replace('font-size: var(--slide-font-body);', 'font-size: 18px;', 1)
    assert lit_css != css
    assert _vis100_problems(js, lit_css, tokens), 'font-size-литерал в CSS не пойман'


# ---------------------------------------------------------------- VIS-101: замер и множество переполнений

def _vis101_problems(js):
    """VIS-101: contentOverflow — прежняя формула в координатах холста; фигуры не масштабируются."""
    problems = []
    over = _js_function_body(js, 'contentOverflow')
    shrink = _js_function_body(js, 'autoShrink')
    if over is None:
        return ['в deck.js нет функции contentOverflow()']
    flat = re.sub(r'\s+', ' ', over)
    terms = (
        'child.offsetTop + child.offsetHeight',
        'contentBottom > body.clientHeight + 1',
        'body.scrollHeight > body.clientHeight + 1',
        'canvas.scrollHeight > canvas.clientHeight + 1',
    )
    for term in terms:
        if term not in flat:
            problems.append(f'формула contentOverflow() потеряла: {term}')
    for token in ('transform', 'scale(', 'getBoundingClientRect'):
        if token in over:
            problems.append(f'contentOverflow() зависит от масштаба: {token}')
    if shrink is not None:
        for token in ("'figure'", '"figure"', "'img'", '"img"', 'stage', 'layout', 'scale('):
            if token in shrink:
                problems.append(f'autoShrink трогает фигуру/масштаб: {token}')
        if re.search(r'style\.(?:height|width)\s*=', shrink):
            problems.append('autoShrink меняет размеры (height/width)')
    return problems


def test_inv_vis101_content_overflow_measurement_and_figures_not_scaled():
    """VIS-101: contentOverflow() — прежняя формула (offset*/scrollHeight/clientHeight, не transform/scale);
    autoShrink не трогает фигуры, stage, layout и размеры."""
    js = DECK_JS.read_text(encoding='utf-8')
    assert _vis101_problems(js) == [], _vis101_problems(js)


def test_inv_vis101_detectors_scale_measurement_and_figure_shrink_caught():
    """VIS-101, детекторы: замер через transform/scale, потерянный терм формулы и масштаб фигуры — красные."""
    js = DECK_JS.read_text(encoding='utf-8')
    assert _vis101_problems(js) == []
    scaled = js.replace(
        'for (const child of body.children) contentBottom = Math.max(contentBottom, child.offsetTop + child.offsetHeight);',
        'const box = canvas.getBoundingClientRect(); contentBottom = box.height * '
        '(parseFloat(/scale\\(([\\d.]+)\\)/.exec(stage.style.transform)[1]) || 1);')
    assert scaled != js
    assert _vis101_problems(scaled), 'замер в координатах экрана не пойман'
    dropped = js.replace(' || canvas.scrollHeight > canvas.clientHeight + 1', '')
    assert dropped != js
    assert _vis101_problems(dropped), 'потерянный терм формулы не пойман'
    with_fig = js.replace('if (!contentOverflow()) return;\n  const min = cssPx',
                          "if (!contentOverflow()) return;\n  const img = canvas.querySelector('figure img');\n"
                          '  if (img) img.style.height = "10px";\n  const min = cssPx', 1)
    assert with_fig != js
    assert _vis101_problems(with_fig), 'масштабирование фигуры не поймано'


# ---------------------------------------------------------------- VIS-102: заголовки code-стартовых слайдов

def _vis102_problems(build, nb_cells, slide):
    """VIS-102: заголовок слайда — по _deck_slide_title; для не-«Слайд N» — подстрока markdown-stripped source."""
    problems = []
    expected = build._deck_slide_title({'cells': slide.get('cells') or [], 'n': slide['n']}, nb_cells)
    title = slide.get('title')
    if title != expected:
        problems.append(f'{slide["n"]}: title {title!r} != {expected!r}')
    if title and title != f'Слайд {slide["n"] + 1}' and not _title_in_sources(title, nb_cells):
        problems.append(f'{slide["n"]}: title {title!r} вне source ячеек')
    return problems


def test_inv_vis102_titles_from_existing_text(built_site):
    """VIS-102: 5 code-стартовых слайдов 02/16 получают заголовки таблицы Т.2; все title — подстрока source;
    уже-ATX заголовки не изменились; `_slide_title` (чтение) не менялся."""
    build = _load_build()
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    # 1) `_slide_title`/`_atx_title` (чтение) не менялись относительно базы задачи.
    base_src = _git_text(f'{_base_commit()}:env/build.py')
    assert base_src, 'не читается env/build.py базы задачи'
    for name in ('_slide_title', '_atx_title'):
        assert _func_source(ast.parse(base_src), base_src, name) == \
            _func_source(ast.parse(BUILD.read_text(encoding='utf-8')), BUILD.read_text(encoding='utf-8'), name), \
            f'{name} изменён (чтение не должно меняться)'
    # 2) таблица Т.2 на собранных данных
    found = {}
    for num, slug in PILOTS.items():
        nb = _load_pilot_nb(slug)
        data = datas[slug]
        deck = (data.get('deck') or {}).get('slides') or []
        assert len(deck) == PILOT_DECK[slug], (slug, len(deck))
        for slide in deck:
            assert _vis102_problems(build, nb['cells'], slide) == [], \
                (slug, _vis102_problems(build, nb['cells'], slide))
            old = build._slide_title({'cells': slide.get('cells') or [], 'n': slide['n']}, nb['cells'])
            key = (slug, slide['n'])
            if key in EXPECTED_TITLES:
                want, _rule = EXPECTED_TITLES[key]
                assert slide.get('title') == want, (key, slide.get('title'), want)
                found[key] = slide.get('title')
            if old != f'Слайд {slide["n"] + 1}':
                assert slide.get('title') == old, (key, 'уже-ATX заголовок изменился', slide.get('title'), old)
    assert set(found) == set(EXPECTED_TITLES), (sorted(found), sorted(EXPECTED_TITLES))
    assert all(not t.startswith('Слайд ') for t in found.values()), found
    # 3) правило в build.py: `_deck_marked_slides` использует `_deck_slide_title`; `_slide_title` — чтение.
    src = BUILD.read_text(encoding='utf-8')
    marked = src[src.find('def _deck_marked_slides'):src.find('def _build_deck')]
    assert '_deck_slide_title(' in marked
    assert not re.search(r'(?<![\w_])_slide_title\s*\(', marked), 'колода marked использует чтение _slide_title'
    assert "s['title'] = _slide_title(" in src, 'чтение больше не использует _slide_title'


def _func_source(tree, src, name):
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return ast.get_source_segment(src, node)
    return None


def _synthetic_cells():
    """Синтетические ячейки для проверки приоритета правил `_deck_slide_title`."""
    cells = [
        {'cell_type': 'markdown', 'source': ['# H1 в начале']},                     # 0: H1
        {'cell_type': 'markdown', 'source': ['### Итоги\n\nтекст']},                # 1: ATX H3
        {'cell_type': 'markdown', 'source': ['\n\n## Заголовок после пустых']},     # 2: ATX relaxed
        {'cell_type': 'code', 'source': ['x = 1']},                                # 3: код
        {'cell_type': 'markdown', 'source': ['**Что получилось.** Текст']},         # 4: bold-лид
        {'cell_type': 'markdown', 'source': ['__Двойное подчёркивание:__ дальше']}, # 5: bold-лид __
        {'cell_type': 'markdown', 'source': ['просто текст без заголовка']},        # 6
        {'cell_type': 'markdown', 'source': ['##### H5 — не кандидат']},            # 7: H5
        {'cell_type': 'markdown', 'source': ['#### H4 — кандидат']},                # 8: H4
        {'cell_type': 'markdown', 'source': ['## H2 на расстоянии 8']},             # 9: H2
        {'cell_type': 'markdown', 'source': ['## H2 на расстоянии 9']},             # 10: H2
    ]
    return cells


def test_inv_vis102_detectors_rule_order_window_and_source():
    """VIS-102, детекторы: приоритет ATX relaxed → bold-лид → предшествующий ATX H2–H4 (окно 8) → «Слайд N»;
    заголовок вне source ловится."""
    build = _load_build()
    cells = _synthetic_cells()
    # 1) ATX relaxed по первой непустой строке (пустые строки перед `##` допустимы)
    assert build._deck_slide_title({'cells': [2], 'n': 0}, cells) == 'Заголовок после пустых'
    assert build._deck_slide_title({'cells': [1], 'n': 0}, cells) == 'Итоги'
    # 2) bold-лид приоритетнее предшествующего ATX; хвостовая точка снята
    assert build._deck_slide_title({'cells': [4], 'n': 0}, cells) == 'Что получилось'
    assert build._deck_slide_title({'cells': [5], 'n': 0}, cells) == 'Двойное подчёркивание'
    # 3) ATX relaxed приоритетнее bold-лида: вторая markdown-ячейка даёт ATX
    assert build._deck_slide_title({'cells': [4, 2], 'n': 0}, cells) == 'Заголовок после пустых'
    # 4) окно 8: slide.cells[0] = 8 → окно 7..0; H2 в 0 найден; при slide.cells[0] = 9 окно 8..1, H2 в 0 — вне.
    head = [{'cell_type': 'markdown', 'source': ['## H2 в окне']}] + \
           [{'cell_type': 'code', 'source': ['y']} for _ in range(8)]
    assert build._deck_slide_title({'cells': [8], 'n': 0}, head) == 'H2 в окне'
    head2 = [{'cell_type': 'markdown', 'source': ['## H2 вне окна']}] + \
            [{'cell_type': 'code', 'source': ['y']} for _ in range(9)]
    assert build._deck_slide_title({'cells': [9], 'n': 0}, head2) == 'Слайд 1'
    # 5) H1/H5 не кандидаты (только H2–H4): H5 пропускается, H4 за ним — кандидат
    h45 = [{'cell_type': 'markdown', 'source': ['#### H4 — кандидат']},
           {'cell_type': 'markdown', 'source': ['##### H5 — не кандидат']},
           {'cell_type': 'code', 'source': ['x = 1']}]
    assert build._deck_slide_title({'cells': [2], 'n': 0}, h45) == 'H4 — кандидат'
    # 5б) H1 и H6 в предшествующем ATX не кандидаты (только H2–H4) — fallback; H1 на самом слайде
    # допустим в ATX relaxed (уровень H1–H6).
    h1 = [{'cell_type': 'markdown', 'source': ['# H1 не кандидат для предшествующего']},
          {'cell_type': 'code', 'source': ['x = 1']}]
    assert build._deck_slide_title({'cells': [1], 'n': 0}, h1) == 'Слайд 1'
    h6 = [{'cell_type': 'markdown', 'source': ['###### H6 не кандидат']},
          {'cell_type': 'code', 'source': ['x = 1']}]
    assert build._deck_slide_title({'cells': [1], 'n': 0}, h6) == 'Слайд 1'
    assert build._deck_slide_title({'cells': [0], 'n': 0}, cells) == 'H1 в начале'
    # fallback «Слайд N+1», когда текста-кандидата нет
    plain = [{'cell_type': 'markdown', 'source': ['просто текст']},
             {'cell_type': 'code', 'source': ['x = 1']},
             {'cell_type': 'markdown', 'source': ['без заголовка']}]
    assert build._deck_slide_title({'cells': [2], 'n': 3}, plain) == 'Слайд 4'
    assert build._deck_slide_title({'cells': [1], 'n': 0}, plain) == 'Слайд 1'
    # 6) «чужой» заголовок (не подстрока source) ловится VIS-102
    fake_slide = {'n': 0, 'cells': [1], 'title': 'Чужой заголовок'}
    assert _vis102_problems(build, cells, fake_slide), 'заголовок вне source не пойман'
    ok_slide = {'n': 0, 'cells': [1], 'title': 'Итоги'}
    assert _vis102_problems(build, cells, ok_slide) == []
    # 7) подмена/удаление кандидата в ноутбуке — VIS-102 красный (title не совпадает с правилом / вне source)
    cand = [{'cell_type': 'markdown', 'source': ['## Кандидат']},
            {'cell_type': 'code', 'source': ['x = 1']}]
    slide = {'n': 1, 'cells': [1], 'title': 'Кандидат'}
    assert _vis102_problems(build, cand, slide) == []
    swapped = [{'cell_type': 'markdown', 'source': ['## Подмена']},
               {'cell_type': 'code', 'source': ['x = 1']}]
    assert _vis102_problems(build, swapped, slide), 'подмена кандидата не поймана'
    deleted = [{'cell_type': 'markdown', 'source': ['просто текст']},
               {'cell_type': 'code', 'source': ['x = 1']}]
    assert _vis102_problems(build, deleted, slide), 'удаление кандидата не поймано'


# ---------------------------------------------------------------- VIS-103: чтение/колода не задеты

def test_inv_vis103_reading_deck_and_notebooks_untouched(built_site):
    """VIS-103: sum(slides)=513, sum(deck_slides)=503, 02=22/16=17; schema_version=2; ноутбуки 02/16 на снимке
    VIS-09d (старт → закрывающий коммит VIS-09d) байт-равны (текущее f2-состояние держат VIS-134/146)."""
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    assert manifest.get('schema_version') == SCHEMA_VERSION
    assert len(manifest['lessons']) == 24
    total_slides = sum(l['slides'] for l in manifest['lessons'])
    total_deck = sum(l['deck_slides'] for l in manifest['lessons'])
    assert total_slides == READING_SLIDES, total_slides
    assert total_deck == DECK_SLIDES_TOTAL, total_deck
    by_slug = {l['slug']: l for l in manifest['lessons']}
    for slug, count in PILOT_DECK.items():
        assert by_slug[slug]['deck_slides'] == count, (slug, by_slug[slug]['deck_slides'])
        data = json.loads((env_dir / 'data' / f'{slug}.json').read_text(encoding='utf-8'))
        assert data.get('schema_version') == SCHEMA_VERSION
        assert len(data['deck']['slides']) == count
        assert by_slug[slug]['deck_slides'] == len(data['deck']['slides'])
    # Историческая проверка VIS-09d: ноутбуки 02/16 байт-равны между START VIS-09d и его закрывающим коммитом
    # (не текущему дереву: VIS-09f f2 меняет 02/16; текущее состояние держат VIS-134/146).
    base = _base_commit()
    closing = _closing_commit()
    assert closing is not None and closing != base, 'нет закрывающего коммита VIS-09d'
    for num, slug in PILOTS.items():
        rel = _pilot_nb_path(num).relative_to(ROOT).as_posix()
        base_bytes = _git('show', f'{base}:{rel}')
        close_bytes = _git('show', f'{closing}:{rel}')
        assert base_bytes is not None and close_bytes is not None, (base, closing, rel)
        assert hashlib.sha256(base_bytes).hexdigest() == \
            hashlib.sha256(close_bytes).hexdigest(), (slug, 'ноутбук изменён в VIS-09d')


# ---------------------------------------------------------------- VIS-104: границы 09d

def _first_commit_touching(rel, cwd=ROOT):
    out = _git('log', '--format=%H', '--reverse', '--', rel, cwd=cwd)
    if out is None:
        return None
    lines = [ln.strip() for ln in out.decode('utf-8').splitlines() if ln.strip()]
    return lines[0] if lines else None


def _implementation_commit(cwd=ROOT):
    """Первый коммит, добавивший tests/test_VIS09d.py (его родитель — START задачи)."""
    return _first_commit_touching('tests/test_VIS09d.py', cwd=cwd)


def _start_commit(cwd=ROOT):
    impl = _implementation_commit(cwd)
    if impl is None:
        return None
    out = _git('rev-parse', impl + '^', cwd=cwd)
    return out.decode('ascii').strip() if out else None


def _commit_subject(sha, cwd=ROOT):
    out = _git('log', '-1', '--format=%s', sha, cwd=cwd)
    return out.decode('utf-8').strip() if out else ''


def _commit_paths(sha, cwd=ROOT):
    """Пути, изменённые коммитом sha (diff-tree, без имени коммита)."""
    out = _git('diff-tree', '--no-commit-id', '--name-only', '-r', sha, cwd=cwd)
    if out is None:
        return []
    return [ln for ln in out.decode('utf-8').splitlines() if ln]


def _closing_commit(cwd=ROOT, start=None):
    """Закрывающий коммит VIS-09d: последний коммит темы `VIS-09d:`, меняющий tests/test_VIS09d.py
    (не голый HEAD; учётные коммиты формана и отчёты ревьюера тест не меняют)."""
    start = start or _start_commit(cwd)
    if start is None:
        return None
    out = _git('log', '--format=%H', f'{start}..HEAD', '--', 'tests/test_VIS09d.py', cwd=cwd)
    if out is None:
        return None
    for line in out.decode('utf-8').splitlines():
        sha = line.strip()
        if sha and TASK_TOPIC_RX.match(_commit_subject(sha, cwd)):
            return sha
    return None


def _task_commits(cwd=ROOT, start=None):
    """Коммиты задачи VIS-09d в окне START..HEAD: тема `VIS-09d:` и не только учётные пути формана
    (ACCOUNTING_PATHS: бэклог/PROGRESS/спеки других задач/уточнение спеки/белый список). Учётный коммит
    формана в выборку не входит; коммит темы с любым иным путём (включая запрещённый) — входит."""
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
    """Объединение путей коммитов задачи (каждый коммит задачи — отдельно); учётные коммиты не входят."""
    paths = set()
    for sha in _task_commits(cwd, start):
        paths.update(_commit_paths(sha, cwd))
    return sorted(paths)


def _base_commit(cwd=ROOT):
    """База задачи (START); пока реализация не закоммичена — HEAD (коммит спеки)."""
    start = _start_commit(cwd)
    if start:
        return start
    out = _git('rev-parse', 'HEAD', cwd=cwd)
    return out.decode('ascii').strip() if out else None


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


def test_inv_vis104_boundary_task_diff_within_allowed():
    """VIS-104: пути коммитов задачи (тема `VIS-09d:`, кроме учётных коммитов формана) ⊆ «Разрешённые пути»;
    путей из «Не входит» нет; учётные пути (бэклог/PROGRESS/спеки других задач) в окно не входят; закрывающий —
    последний коммит темы `VIS-09d:`, меняющий tests/test_VIS09d.py; круг 2 (tests/test_VIS13.py) покрыт."""
    start = _start_commit()
    if start is None:
        pytest.skip('нет коммита реализации VIS-09d (tests/test_VIS09d.py ещё не закоммичен)')
    closing = _closing_commit(start=start)
    if closing is None:
        pytest.skip('нет коммита темы VIS-09d: с tests/test_VIS09d.py')
    subject = _commit_subject(closing)
    assert subject.startswith('VIS-09d:'), subject
    commits = _task_commits(start=start)
    assert commits, 'коммитов задачи VIS-09d нет — граничный тест не проверил бы ничего'
    assert closing in commits, (closing, commits)
    task = _task_paths(start=start)
    assert task, 'дифф VIS-09d пуст — граничный тест не проверил бы ничего'
    for rel in ('tests/test_VIS09d.py', 'env/js/deck.js', 'env/build.py', 'tests/test_VIS13.py'):
        assert rel in task, f'{rel} не вошёл в дифф VIS-09d'
    # учётные коммиты формана (24470b6 и подобные) в дифф задачи не входят
    for rel in ('IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md', 'specs/VIS-08b.md', 'specs/VIS-14.md'):
        assert rel not in task, f'учётный путь {rel} попал в дифф VIS-09d'
    for sha in commits:
        paths = _commit_paths(sha)
        assert outside_allowed(paths) == [], (sha, outside_allowed(paths))
        assert in_forbidden(paths) == [], (sha, in_forbidden(paths))
    assert outside_allowed(task) == [], f'вне разрешённых путей: {outside_allowed(task)}'
    assert in_forbidden(task) == [], f'пути из «Не входит»: {in_forbidden(task)}'


def test_inv_vis104_detector_lists():
    """VIS-104, детектор списков: разрешённые пути проходят (включая tests/test_VIS13.py — Т.7 и
    env/css/app.css — разрешённый путь из спеки); ноутбуки, figures, env/manifest, design, site,
    docs/decisions, backlog/PROGRESS, спеки других задач, чужие тесты/отчёты — forbidden; без строки
    `^tests/test_VIS13\\.py$` в ALLOWED_RX этот путь красный."""
    allowed = [
        'specs/VIS-09d.md', 'env/build.py', 'env/js/deck.js', 'env/css/app.css', 'env/README.md',
        'tests/test_VIS09d.py', 'tests/test_VIS09b.py', 'tests/test_VIS09c.py', 'tests/test_VIS13.py',
        'tests/test_ENV01.py', 'tests/README.md', 'reports/coder-VIS-09d.md', 'reports/tester-VIS-09d.md',
        'reports/reviewer-VIS-09d.md', 'reports/cycles/VIS-09d-round-1.json',
    ]
    assert outside_allowed(allowed) == []
    assert in_forbidden(allowed) == []
    banned = [
        '1. Дизайн и анализ экспериментов/02. X/lecture.ipynb',
        '1. Дизайн и анализ экспериментов/16. X/lecture.ipynb',
        'figures/runner.py', 'figures/l16/manifest.json', 'course_viz/archetypes.py',
        'design/tokens.json', 'site/build_site.py', 'env/manifest.json', 'env/data/l02.json',
        'tests/test_VIS09a.py', 'tests/test_ENV68.py', 'tests/test_AI_core_untouched.py',
        'tests/test_VIS08a.py', 'tests/test_VIS01.py',
        'specs/VIS-09b.md', 'specs/VIS-08b.md', 'specs/VIS-14.md',
        'docs/decisions/0047-visual-language.md',
        'IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md', 'README.md',
        'reports/coder-VIS-09b.md', 'reports/cycles/VIS-09b-round-1.json',
    ]
    for path in banned:
        assert in_forbidden([path]), path
        assert outside_allowed([path]), path
    # Т.7: tests/test_VIS13.py разрешён (круг 2) и не запрещён; env/css/app.css — разрешённый путь, не forbidden.
    for path in ('tests/test_VIS13.py', 'env/css/app.css'):
        assert outside_allowed([path]) == [] and in_forbidden([path]) == [], path
    # Детектор «tests/test_VIS13.py вне разрешённых → красный»: без строки в ALLOWED_RX путь ловится.
    rx = r'^tests/test_VIS13\.py$'
    assert rx in ALLOWED_RX
    ALLOWED_RX.remove(rx)
    try:
        assert outside_allowed(['tests/test_VIS13.py']) == ['tests/test_VIS13.py']
        assert 'tests/test_VIS13.py' in banned_effective()
    finally:
        ALLOWED_RX.append(rx)
    assert outside_allowed(['tests/test_VIS13.py']) == []


def banned_effective(paths=('tests/test_VIS13.py',)):
    return [p for p in paths if outside_allowed([p]) or in_forbidden([p])]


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
        ok = ok and _git('-c', 'user.name=vis09d', '-c', 'user.email=vis09d@example.com',
                         'commit', '-q', '-m', msg, cwd=repo) is not None
        head = _git('rev-parse', 'HEAD', cwd=repo) if ok else None
        sha = head.decode('ascii').strip() if head else None
        assert sha and sha not in shas, f'синтетический коммит «{msg}» не создан'
        shas.append(sha)
    return repo, shas


def test_inv_vis104_detector_synthetic_history(tmp_path):
    """VIS-104, детектор на синтетической истории: окно — коммиты темы `VIS-09d:` без учётных коммитов
    формана (бэклог/PROGRESS/спеки других задач/уточнение спеки/белый список); закрывающий — последний
    `VIS-09d:`-коммит, меняющий tests/test_VIS09d.py; правка после закрывающего не входит; коммит задачи с
    запрещённым путём ловится; «учётный» коммит с запрещённым путём — красный."""
    repo, (_base, spec, impl, round2, accounting, tester, reviewer, _later) = _synthetic_repo(tmp_path / 'task', [
        ('base', ['README.md']),
        ('spec', ['specs/VIS-09d.md']),
        ('VIS-09d: реализация', ['tests/test_VIS09d.py', 'env/js/deck.js', 'env/build.py']),
        ('VIS-09d: круг 2', ['tests/test_VIS13.py', 'reports/coder-VIS-09d.md']),
        ('VIS-09d: учёт', ['IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md', 'specs/VIS-08b.md',
                           'specs/VIS-14.md', 'specs/VIS-09d.md', 'tests/test_ENV01.py']),
        ('VIS-09d: тесты', ['tests/test_VIS09d.py', 'tests/README.md', 'reports/tester-VIS-09d.md']),
        ('VIS-09d: отчёт ревьюера', ['reports/reviewer-VIS-09d.md']),
        ('после', ['figures/runner.py']),
    ])
    assert _implementation_commit(cwd=repo) == impl
    assert _start_commit(cwd=repo) == spec
    assert _closing_commit(cwd=repo, start=spec) == tester
    commits = _task_commits(cwd=repo, start=spec)
    assert set(commits) == {impl, round2, tester, reviewer}, commits
    assert accounting not in commits
    paths = _task_paths(cwd=repo, start=spec)
    assert paths == ['env/build.py', 'env/js/deck.js', 'reports/coder-VIS-09d.md',
                     'reports/reviewer-VIS-09d.md', 'reports/tester-VIS-09d.md', 'tests/README.md',
                     'tests/test_VIS09d.py', 'tests/test_VIS13.py'], paths
    assert outside_allowed(paths) == [] and in_forbidden(paths) == []
    for rel in ACCOUNTING_PATHS:
        assert rel not in paths, rel
    # полный дифф START..HEAD (без фильтра коммитов задачи) видит и учётные пути, и правку после
    # закрывающего; в диффе задачи (по коммитам темы VIS-09d:) ни тех, ни другой нет
    head_forbidden = in_forbidden(_paths(spec, 'HEAD', cwd=repo))
    assert 'figures/runner.py' in _paths(spec, 'HEAD', cwd=repo)
    assert set(head_forbidden) - ACCOUNTING_PATHS == {'figures/runner.py'}, head_forbidden
    assert 'figures/runner.py' not in paths
    # коммит задачи с запрещённым путём — красный
    repo, (_base, spec, impl, _later) = _synthetic_repo(tmp_path / 'mutant', [
        ('base', ['README.md']),
        ('spec', ['specs/VIS-09d.md']),
        ('VIS-09d: реализация', ['tests/test_VIS09d.py', 'figures/runner.py']),
        ('после', ['tests/test_B05.py']),
    ])
    mutant = _task_paths(cwd=repo, start=spec)
    assert in_forbidden(mutant) == ['figures/runner.py']
    assert outside_allowed(mutant) == ['figures/runner.py']
    # «учётный» коммит с запрещённым путём (не только учётные файлы) — не игнорируется, красный
    repo, (_base, spec, acc, _later) = _synthetic_repo(tmp_path / 'accounting_mutant', [
        ('base', ['README.md']),
        ('spec', ['specs/VIS-09d.md']),
        ('VIS-09d: учёт', ['IMPROVEMENT-BACKLOG.md', 'figures/runner.py']),
        ('после', ['tests/test_B05.py']),
    ])
    assert acc in _task_commits(cwd=repo, start=spec), 'коммит с неучётным путём не должен игнорироваться'
    acc_paths = _task_paths(cwd=repo, start=spec)
    assert 'figures/runner.py' in in_forbidden(acc_paths), acc_paths
    assert 'figures/runner.py' in outside_allowed(acc_paths), acc_paths


# ---------------------------------------------------------------- браузерные проверки (headless; без браузера — skip)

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


_FACTS_JS = r"""(() => {
  const stage = document.querySelector('.deck-stage');
  const m = /scale\(([\d.]+)\)/.exec(stage.style.transform || '');
  const k = m ? parseFloat(m[1]) : 1;
  const canvas = document.querySelector('.deck-canvas');
  const cs = getComputedStyle(canvas);
  const ZERO = /[\u200b-\u200f\u2028-\u202f\u2060\ufeff]/g;
  const hidden = (el) => {
    for (let a = el; a && a.nodeType === 1; a = a.parentElement) {
      const s = getComputedStyle(a);
      if (s.display === 'none' || s.visibility === 'hidden' || s.visibility === 'collapse') return true;
    }
    return false;
  };
  let minSize = Infinity, mtightMin = Infinity, visibleCount = 0;
  const walker = document.createTreeWalker(canvas, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const node = walker.currentNode, el = node.parentElement;
    if (!el) continue;
    if (el.closest('.vlist-s, .strut')) continue;
    if (el.closest('.katex-mathml')) continue;
    if (!(node.nodeValue || '').replace(ZERO, '').trim()) continue;
    if (hidden(el)) continue;
    const size = parseFloat(getComputedStyle(el).fontSize);
    // VIS-19: скрипты KaTeX (.mtight) в минимум видимого текста не входят (проверяются отдельно)
    if (el.closest('.mtight')) { if (Number.isFinite(size)) mtightMin = Math.min(mtightMin, size); continue; }
    if (Number.isFinite(size)) { minSize = Math.min(minSize, size); visibleCount += 1; }
  }
  const over = document.querySelector('.deck-overflow');
  const katexEl = canvas.querySelector('.katex');
  return {
    k, minSize, visibleCount,
    katexBase: katexEl ? parseFloat(getComputedStyle(katexEl).fontSize) : null,
    mtightMin: Number.isFinite(mtightMin) ? mtightMin : null,
    indicator: !!over && getComputedStyle(over).display !== 'none',
    overflow: cs.overflow,
    body: cs.getPropertyValue('--slide-font-body').trim(),
    title: cs.getPropertyValue('--slide-font-title').trim(),
    canvasOverflow: canvas.scrollHeight - canvas.clientHeight,
    katex: canvas.querySelectorAll('.katex').length,
    n: document.querySelectorAll('.deck-canvas .deck-cell, .deck-canvas .deck-footer').length,
  };
})()"""

FORMULA_RX = re.compile(r'\$[^$\n]+\$|\$\$|\\\(|\\\[|\\begin\{')


def _formula_text_slide(datas):
    """Самый длинный текстовый слайд с формулой (KaTeX) — тот же выбор, что VIS-28 браузерный."""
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


def test_inv_vis100_browser_font_floor_on_overflow_slide(built_site):
    """VIS-100 (браузер, VIS-19): computed кегль видимого текста (вне скриптов) переполненного слайда с
    формулой ≥ N × k; .katex = computed body; скрипты .mtight ≥ 0.5·base и < base; индикатор сохраняется,
    canvas не обрезает (overflow != hidden)."""
    env26 = _browser()
    env_dir = _built_env(built_site)
    datas = _lesson_data(env_dir, _manifest(env_dir))
    n = _min_font()
    pick = _formula_text_slide(datas)
    assert pick, 'нет текстового слайда с формулой (KaTeX) для браузерной проверки кегля'
    slug, n_slide, _ = pick
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            _open_slide(env26, cdp, origin, slug, n_slide)
            facts = env26._evaluate(cdp, _FACTS_JS)
            assert facts['k'] > 0 and facts['katex'] > 0, facts
            assert facts['visibleCount'] > 0, facts
            assert facts['minSize'] >= n * facts['k'] - 0.5, (facts, n)
            assert facts['katexBase'] is not None, facts
            assert abs(facts['katexBase'] - float(facts['body'].replace('px', ''))) < 0.51, facts
            if facts['mtightMin'] is not None:
                assert 0.5 * facts['katexBase'] - 0.1 <= facts['mtightMin'] < facts['katexBase'], facts
            assert facts['overflow'] != 'hidden', facts
            assert facts['indicator'], 'индикатор переполнения на самом длинном слайде с формулой пропал'


def _browser_overflow_facts(env26, cdp, origin, slug, count):
    """Замеры всех слайдов колоды slug: индикатор, computed --slide-font-* и минимальный кегль."""
    facts = {}
    for n_slide in range(count):
        _open_slide(env26, cdp, origin, slug, n_slide)
        facts[n_slide] = env26._evaluate(cdp, _FACTS_JS)
    return facts


def test_inv_vis101_browser_pilots_overflow_subset_and_n(built_site):
    """VIS-101 (браузер, 02/16, VIS-19/22): переполненных нет (over=∅); SHRUNK_OK — измеренный набор слайдов без
    переполнения с телом < дефолта (VIS-22 — по замеру); на них полы N ≤ body, N+8 ≤ title, дефолты не
    превышены; на прочих body/title = дефолты; видимый текст ≥ N × k; индикатор не на «невидимых» слайдах."""
    SHRUNK_OK = {'l02': {16}, 'l16': set()}
    env26 = _browser()
    env_dir = _built_env(built_site)
    n = _min_font()
    font = _slide_tokens()['font']
    facts_out = {}
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            for slug, count in PILOT_DECK.items():
                facts = _browser_overflow_facts(env26, cdp, origin, slug, count)
                facts_out[slug] = facts
                over = {k for k, v in facts.items() if v['indicator']}
                assert over == set(), (slug, 'переполнение после f2', sorted(over))
                assert over <= PRE_OVERFLOW[slug], (slug, 'переполнение вне PRE_OVERFLOW')
                for k, v in facts.items():
                    assert v['visibleCount'] > 0, (slug, k, v)
                    assert v['minSize'] >= n * v['k'] - 0.5, (slug, k, v, n)
                    assert v['overflow'] != 'hidden', (slug, k, v)
                    body = float(v['body'].replace('px', ''))
                    title = float(v['title'].replace('px', ''))
                    if k in SHRUNK_OK[slug]:
                        # слайд сократил переполнение автокеглем и влез: тело < дефолта, но ≥ N (VIS-22)
                        assert n <= body <= font['body'], (slug, k, 'кегль вне [N, дефолт]', v['body'])
                        assert n + 8 <= title <= font['title'], (slug, k, v['title'])
                        assert title > body, (slug, k, v['title'], v['body'])
                    else:
                        # слайд не переполнялся вовсе: кегль сброшен к дефолту (removeProperty)
                        assert body == font['body'], (slug, k, 'кегль не сброшен', v['body'])
                        assert title == font['title'], (slug, k, v['title'])
    # Факт для отчёта (site_out/ ignored): какие слайды остались переполненными и их кегли.
    out = ROOT / 'site_out' / 'vis09d'
    out.mkdir(parents=True, exist_ok=True)
    summary = {s: {str(k): {'indicator': v['indicator'], 'body': v['body'], 'title': v['title'],
                            'minSize': v['minSize'], 'k': v['k']}
                   for k, v in f.items()} for s, f in facts_out.items()}
    (out / 'browser-overflow-facts.json').write_text(
        json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf-8')
    print('VIS-101 overflow after:', {s: sorted(k for k, v in f.items() if v['indicator'])
                                     for s, f in facts_out.items()})
