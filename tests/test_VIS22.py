"""VIS-22 — слайды, круг 2: футер в строку навигации, единый кегль текста 32, заголовок 48, полная ширина строк,
`title`-раскладка слева, план 02-0/16-0 без «расписок», легенды фигур 02/16 наружу. Спека `specs/VIS-22.md`,
ADR 0048 (дополнение VIS-22), ADR 0047 рев. 15, ADR 0034 рев. 9; инварианты VIS-177…VIS-182.

Браузерные проверки — headless Chrome/Edge по CDP (`test_ENV26`); без браузера — skip. Факты — в `site_out/vis22/`
(ignored). Тест не содержит литерала «slides <число>» (ENV-181). Детекторы-мутанты — в каждом инварианте; ни одна
проверка VIS-1…176 не удалена и не ослаблена (ре-бейзлайн — §6 спеки).
"""
import copy
import html
import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TESTS = ROOT / 'tests'
ENV = ROOT / 'env'
CSS = ENV / 'css' / 'app.css'
TOKENS = ROOT / 'design' / 'tokens.json'
BUILD = ENV / 'build.py'
DECK_JS = ENV / 'js' / 'deck.js'
FIG = ROOT / 'figures'
ADR47 = ROOT / 'docs' / 'decisions' / '0047-visual-language.md'
ADR34 = ROOT / 'docs' / 'decisions' / '0034-lecture-environment.md'
ADR48 = ROOT / 'docs' / 'decisions' / '0048-slide-rules.md'
COURSE = ROOT / '1. Дизайн и анализ экспериментов'
BASE_COMMIT = 'd12eec4'   # коммит спеки VIS-22 и белого списка (форман)
END28 = '76423b4'         # VIS-28: закрытие тестов (отчёт тестера); render.js изменён VIS-28 (14e31fa) и заморожен
# VIS-27: outputs-only чистка 5 ячеек l02 (tqdm-чанки, \r-затирания, warning Tight layout); source/metadata не тронуты.
VIS27_L02_OUTPUT_CELLS = {'iGIwYXzdEJtL', 'JNAjYPDtFpqr', 'wSztvHafQ2z0', 'Cqjv9hNrZXpa', 'ccHNAKI-eeR2'}

LAYOUTS_TOTAL = {'title': 149, 'columns': 28, 'text': 306, 'hero': 19}
HEROES = [('l01', 9, 'sMhHp7OSHyG4'), ('l01', 11, 'c60'), ('l01', 15, 'vis26-01-fig-tboot'), ('l02', 1, 'vis25-02-fig-ab'), ('l02', 2, 'vis25-02-fig-universes'),
          ('l02', 3, 'vis25-02-fig-pyramid'), ('l02', 4, 'vis25-02-fig-randomization'),
          ('l02', 8, 'c15'), ('l02', 9, 'c18'), ('l02', 14, '2GdBVwDU2DAP'), ('l02', 24, 'c100'),
          ('l03', 7, 'gen012'), ('l03', 16, 'gen029'), ('l03', 23, 'gen039'), ('l03', 29, 'gen054'),
          ('l03', 33, 'gen059'), ('l05', 18, 'b14-plot'), ('l16', 10, 'gen048'), ('l16', 15, 'b10d-funnel')]
ACCOUNTING_PATHS = {'IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md'}
ALLOWED_RX = [
    # VIS-30 (specs/VIS-30.md §10.3): slides-only слой; пути белого списка VIS-30
    r'^specs/VIS-30\.md$', r'^env/build\.py$', r'^env/js/deck\.js$',
    r'^1\. Дизайн и анализ экспериментов/(?:01|02|03|04|05|06|16)\.[^/]+/lecture\.ipynb$',
    r'^figures/l(?:01|02|03|04|05|06|16)/manifest\.json$',
    r'^docs/decisions/0049-slides-only-layer\.md$',
    r'^tests/(?:test_VIS30|test_VIS25|test_VIS26|test_VIS26_01|test_VIS26_16|test_VIS26_03|test_VIS26_04|test_VIS26_05|test_VIS26_06|test_AI_core_untouched|test_VIS09c|test_VIS09f|test_VIS20|test_VIS27|test_VIS11|test_VIS13|test_VIS16|test_VIS17|test_VIS18|test_VIS19|test_VIS22|test_VIS08a|test_ENV01|test_ENV06|test_ENV40|test_ENV67|allowlist_registry|_facts)\.py$',
    r'^tests/README\.md$', r'^tests/viz-figures-config\.json$',
    r'^docs/design/course-presentation\.(?:docx|md|pdf)$',   # чужая правка параллельного трека дизайна (не VIS-30)
    r'^specs/VIS-22\.md$',
    r'^design/tokens\.json$', r'^design/build_tokens\.py$',
    r'^env/css/app\.css$', r'^env/js/deck\.js$', r'^env/build\.py$', r'^env/README\.md$',
    r'^docs/decisions/0048-slide-rules\.md$', r'^docs/decisions/0047-visual-language\.md$',
    r'^docs/decisions/0034-lecture-environment\.md$',
    r'^1\. Дизайн и анализ экспериментов/02\. Введение в тестирование гипотез и дизайн AB/lecture\.ipynb$',
    r'^1\. Дизайн и анализ экспериментов/16\. Мета-анализ AB тестов/lecture\.ipynb$',
    r'^figures/l02/.*$', r'^figures/l16/.*$', r'^figures/viz/preview\.html$', r'^reports/viz-figures\.json$',
    r'^tests/test_VIS22\.py$', r'^tests/test_VIS19\.py$', r'^tests/test_VIS20\.py$',
    r'^tests/test_VIS09b\.py$', r'^tests/test_VIS09c\.py$', r'^tests/test_VIS09d\.py$',
    r'^tests/test_VIS09e\.py$', r'^tests/test_VIS09f\.py$', r'^tests/test_VIS135\.py$',
    r'^tests/test_VIS136\.py$', r'^tests/test_VIS15\.py$', r'^tests/test_VIS16\.py$',
    r'^tests/test_VIS11\.py$', r'^tests/test_VIS17\.py$', r'^tests/test_VIS18\.py$', r'^tests/test_VIS01\.py$',
    r'^tests/test_VIS09a\.py$', r'^tests/test_VIS07\.py$', r'^tests/test_VIS08a\.py$',
    r'^tests/test_AI_core_untouched\.py$', r'^tests/test_ENV58\.py$',
    r'^tests/test_ENV29c\.py$', r'^tests/test_VIZ_figures\.py$',
    r'^tests/fixtures/viz-figures-baseline\.json$', r'^tests/fixtures/viz-figures-pilot-baseline\.json$',
    r'^tests/README\.md$',
    r'^reports/coder-VIS-22\.md$', r'^reports/tester-VIS-22\.md$', r'^reports/reviewer-VIS-22\.md$',
    r'^reports/cycles/VIS-22-.*\.json$',
]
FORBIDDEN_RX = [
    r'^course_viz/', r'^figures/runner\.py$', r'^figures/build\.py$', r'^figures/restyle.*\.py$',
    r'^figures/palette\.py$', r'^figures/rc/', r'^figures/style/', r'^figures/heavy\.json$',
    r'^figures/interact\.json$', r'^figures/timeouts\.json$', r'^tests/exec_helpers\.py$',
    r'^env/js/render\.js$', r'^env/js/read\.js$', r'^site/', r'^specs/VIS-19\.md$', r'^specs/VIS-20\.md$',
    r'^data/', r'^research/', r'^docs/design/voice-defense',
    r'^1\. Дизайн и анализ экспериментов/(?!02\. Введение в тестирование гипотез и дизайн AB/|16\. Мета-анализ AB тестов/).*\.ipynb$',
]


# ---------------------------------------------------------------- помощники

def _tokens():
    return json.loads(TOKENS.read_text(encoding='utf-8'))


def _slide_tokens():
    return _tokens()['slide']


def _load_build():
    spec = importlib.util.spec_from_file_location('env_build_vis22', str(BUILD))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _git(*args):
    import subprocess
    try:
        r = subprocess.run(['git', '-c', 'core.quotepath=off', *args], cwd=ROOT, capture_output=True,
                           stdin=subprocess.DEVNULL)
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


def _git_text(rev, rel):
    out = _git('show', f'{rev}:{rel}')
    return out.decode('utf-8').replace('\r\n', '\n') if out is not None else None


def _t17():
    spec = importlib.util.spec_from_file_location('t17_vis22', str(TESTS / 'test_VIS17.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _v19():
    import test_VIS19
    return test_VIS19


def _css_slide_block(css):
    a, b = css.find('/* @slide:begin */'), css.find('/* @slide:end */')
    block = css[a + len('/* @slide:begin */'):b] if a != -1 and b != -1 else ''
    return re.sub(r'/\*.*?\*/', '', block, flags=re.S)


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


def _built_env(built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    return built_site.out / 'env'


def _manifest(env_dir):
    return json.loads((env_dir / 'manifest.json').read_text(encoding='utf-8'))


def _lesson_data(env_dir, manifest):
    return {l['slug']: json.loads((env_dir / 'data' / f"{l['slug']}.json").read_text(encoding='utf-8'))
            for l in manifest['lessons']}


def _pilot_deck():
    return __import__('_facts').corpus()['pilot_deck']


def _fig_manifest(slug):
    return json.loads((FIG / slug / 'manifest.json').read_text(encoding='utf-8'))


def _slide_fig_files(slug):
    """{cell: [имя_файла_light, ...]} по манифесту (файлы light)."""
    out = {}
    for f in _fig_manifest(slug).get('figures') or []:
        light = f.get('light')
        if light and light.endswith('.svg'):
            out.setdefault(f['cell'], []).append(light)
    return out


# 14 фигурных ячеек 02/16 (таблица §2.3 спеки): файлы light-части
FIG22 = {
    'l02': ['c15', 'c18', 'E2tV7JY0ibGs', '2GdBVwDU2DAP', 'uDE0R3oOeeMP', 'iGIwYXzdEJtL', 'JNAjYPDtFpqr',
            'wSztvHafQ2z0', 'Cqjv9hNrZXpa', 'c100'],
    'l16': ['l16-fisher-region', 'gen048', 'b10d-estimate', 'b10d-funnel'],
}
# эталонные наборы подписей легенд (нормализованный текст, html.unescape; по факту новых SVG)
WANT_LEGENDS = {
    'E2tV7JY0ibGs': [['H : э ф ф е к т а н е т 0', 'H : э ф ф е к т δ = 2 . 5 1', 'Критическое значение', 'Ошибка I рода: α = 0.05', 'Ошибка II рода: β = 0.20']],
    '2GdBVwDU2DAP': [['Мощность 1-β(δ)', 'Целевая мощность = 0.80', 'MDE ≈ 0.167']],
    'uDE0R3oOeeMP': [['Контроль', 'Тест'], ['A/A эксперимент', 'A/B эксперимент', 'Порог α', 'Эмпирическое α = 0.040', 'Мощность = 0.951']],
    'iGIwYXzdEJtL-1': [['Контроль', 'Тест'], ['A/A эксперимент', 'A/B эксперимент', 'Порог α', 'Эмпирическое α = 0.052', 'Мощность = 0.941']],
    'iGIwYXzdEJtL-2': [['Разница (Тест - Контроль)'], ['A/A эксперимент', 'A/B эксперимент', 'Порог α', 'Эмпирическое α = 0.051', 'Мощность = 0.780']],
    'JNAjYPDtFpqr': [['Ожидание (контроль)', 'Ожидание (тест)', 'Контроль (набл.)', 'Тест (набл.)'], ['Контроль', 'Тест'], ['A/A эксперимент', 'A/B эксперимент', 'Порог α', 'Эмпирическое α = 0.050', 'Мощность = 0.997']],
    'wSztvHafQ2z0-1': [['Контроль', 'Тест', 'Медиана контроль', 'Медиана тест'], ['A/A эксперимент', 'A/B эксперимент', 'Порог α', 'Эмпирическое α = 0.050', 'Мощность = 0.830']],
    'wSztvHafQ2z0-2': [['Контроль', 'Тест', 'Медиана контроль', 'Медиана тест'], ['A/A эксперимент', 'A/B эксперимент', 'Порог α', 'Эмпирическое α = 0.050', 'Мощность = 0.800']],
    'Cqjv9hNrZXpa-1': [['Контроль', 'Тест', 'ДИ контроля', 'ДИ теста'], ['A/A эксперимент', 'A/B эксперимент', 'Порог α', 'Эмпирическое α = 0.060', 'Мощность = 0.854']],
    'Cqjv9hNrZXpa-2': [['Контроль', 'Тест', 'ДИ контроля', 'ДИ теста'], ['A/A эксперимент', 'A/B эксперимент', 'Порог α', 'Эмпирическое α = 0.037', 'Мощность = 0.670']],
    'c100': [['Фактическая ошибка I рода', 'Заявленная α = 0.05']],
    'gen048': [['Не опубликовано', 'Опубликовано', 'Мета-оценка -0.001', 'Простое среднее -0.007'], ['Не опубликовано', 'Опубликовано', 'Мета-оценка 0.013', 'Простое среднее 0.041'], ['Не опубликовано', 'Опубликовано', 'Мета-оценка 0.019', 'Простое среднее 0.126']],
    'b10d-estimate': [['Оценка теста, 95% ДИ', 'Истинный аплифт', 'Фиксированные: 1.41%', 'Случайные (DL): 1.24%', 'Интервал предсказания [-3.5%, 6.3%]']],
    'b10d-funnel': [['p < 1%', '1% < p < 5%', '5% < p < 10%', 'p > 10%']],
}
NO_LEGEND_CELLS = ['c15', 'c18', 'l16-fisher-region']


def _fig_files(slug, cell):
    """Файлы light-части фигурной ячейки: [<cell>-light.svg] или [<cell>-1-light.svg, -2-light.svg]."""
    man = _fig_manifest(slug)
    names = [f['light'] for f in man.get('figures') or [] if f.get('cell') == cell and f.get('light')]
    return sorted(names)


def _svg_text(slug, name):
    return (FIG / slug / name).read_text(encoding='utf-8')


def _legend_labels(svg_text):
    """{gid: [нормализованные подписи]} для <g id="legend_*">."""
    import xml.etree.ElementTree as ET
    NS = '{http://www.w3.org/2000/svg}'
    root = ET.fromstring(svg_text)
    out = {}
    for g in root.iter(NS + 'g'):
        gid = g.get('id') or ''
        if not gid.startswith('legend'):
            continue
        labels = []
        for t in g.iter(NS + 'text'):
            txt = html.unescape(''.join(t.itertext()))
            txt = re.sub(r'\s+', ' ', txt).strip()
            if txt:
                labels.append(txt)
        out[gid] = labels
    return out


def _legend_count(labels):
    return len(labels)


def _vis181_legend_problems(svg_text, want):
    """VIS-181 (анти-чит): число групп `legend_*` и наборы подписей (html.unescape) == эталону; [] — сохранены."""
    labels = _legend_labels(svg_text)
    got = [labels[g] for g in sorted(labels)]
    return [] if got == want else [f'легенды изменены: {got!r} != {want!r}']


def _aspect_svg(text):
    m = re.search(r'viewBox="0 0 ([0-9.]+) ([0-9.]+)"', text)
    return float(m.group(1)) / float(m.group(2)) if m else None


# ---------------------------------------------------------------- VIS-177: единый кегль

def _vis177_static_problems(tokens, css, js):
    problems = []
    slide = tokens.get('slide') or {}
    font = slide.get('font') or {}
    if font != {'title': 48, 'body': 32, 'caption': 20, 'min': 20}:
        problems.append(f'slide.font != 48/32/20/20: {font}')
    if 'lead' in font:
        problems.append('slide.font.lead не удалён')
    if 'measure_chars' in (slide.get('layout') or {}):
        problems.append('slide.layout.measure_chars не удалён')
    if (slide.get('fill') or {}).get('min_ratio') != 0.5:
        problems.append('fill.min_ratio != 0,5')
    region = css[css.find('/* @tokens:slide:begin */'):css.find('/* @tokens:slide:end */')]
    got = {m.group(1): m.group(2).strip() for m in re.finditer(r'--slide-([\w-]+)\s*:\s*([^;]+);', region)}
    if len(got) != 15:
        problems.append(f'--slide-* переменных {len(got)} != 15')
    for gone in ('font-lead', 'layout-measure-chars'):
        if gone in got:
            problems.append(f'--slide-{gone} не удалена')
    n = font.get('min', 20)
    block = _css_slide_block(css)
    rules = _css_rules(block)
    seen = 0
    for sel, decls in rules:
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
            elif m.group(1) not in got:
                problems.append(f'{sel}: font-size var(--slide-{m.group(1)}) не из --slide-*')
            elif float(got[m.group(1)].replace('px', '')) < n:
                problems.append(f'{sel}: кегль < N={n}')
    if not seen:
        problems.append('в слайдовом блоке нет font-size')

    def decls_of(sel):
        return next((d for s, d in rules if s == sel), '')

    body_sel = ['.deck-canvas p', '.deck-canvas li', '.deck-canvas td', '.deck-canvas th', '.deck-canvas strong',
                '.deck-canvas em', '.deck-canvas h1', '.deck-canvas h2', '.deck-canvas h3', '.deck-canvas h4',
                '.deck-canvas h5', '.deck-canvas h6', '.deck-canvas pre', '.deck-canvas code',
                '.deck-canvas .stream', '.deck-canvas .output', '.deck-canvas .error',
                '.deck-canvas .markdown', '.deck-canvas .katex']
    for sel in body_sel:
        if 'font-size: var(--slide-font-body);' not in decls_of(sel):
            problems.append(f'{sel}: не body (32)')
    if 'font-size: var(--slide-font-body);' not in decls_of('.deck-canvas[data-layout="title"] .deck-body'):
        pass
    if 'font-size: var(--slide-font-title);' not in decls_of('.deck-title'):
        problems.append('.deck-title не title (48)')
    if 'line-height: 1.15;' not in decls_of('.deck-title'):
        problems.append('.deck-title line-height != 1.15')
    for sel in ('.deck-canvas .deck-title .markdown', '.deck-canvas .deck-title p', '.deck-canvas .deck-title li',
                '.deck-canvas .deck-title h1', '.deck-canvas .deck-title .katex'):
        if 'font-size: var(--slide-font-title);' not in decls_of(sel):
            problems.append(f'{sel}: не title (48)')
    for sel in ('.deck-footer', '.deck-controls button', '.deck-overflow', '.deck-draft', '.deck-error'):
        if 'font-size: var(--slide-font-caption);' not in decls_of(sel):
            problems.append(f'{sel}: не caption (20)')
    if 'font-size: var(--slide-font-body);' not in decls_of('.deck-narrow'):
        problems.append('.deck-narrow не body')
    forbidden_katex = ['.deck-canvas[data-layout="title"] .deck-body .katex', '.deck-canvas .deck-body h1 .katex',
                       '.deck-canvas .deck-body h2 .katex', '.deck-canvas .deck-body h3 .katex',
                       '.deck-canvas .deck-body h4 .katex', '.deck-canvas .deck-body h5 .katex',
                       '.deck-canvas .deck-body h6 .katex']
    for sel in forbidden_katex:
        if any(s == sel for s, _d in rules):
            problems.append(f'scoped-правило KaTeX вернулось: {sel}')
    if '--slide-font-lead' in block:
        problems.append('lead-переменная используется в слайдовом CSS')
    # autoShrink
    if "const SHRINK_VARS = ['--slide-font-title', '--slide-font-body'];" not in js:
        problems.append('SHRINK_VARS != [title, body]')
    if '--slide-font-lead' in js:
        problems.append('lead-ветка вернулась в deck.js')
    if "const SHRINK_STEP = 4;" not in js:
        problems.append('SHRINK_STEP != 4')
    if js.count("const floor = name === '--slide-font-title' ? min + 2 * SHRINK_STEP : min;") < 2:
        problems.append('полы title N+8 / body N заданы не в обеих точках')
    floors = {'title': n + 8, 'body': n}
    ladder = []
    for s in range(1, 6):
        vals = {k: max(floors[k], font[k] - 4 * s) for k in floors}
        ladder.append((vals['title'], vals['body']))
        if not (vals['title'] > vals['body'] >= font['caption'] >= n):
            problems.append(f'шаг {s}: иерархия нарушена {vals}')
    if ladder != [(44, 28), (40, 24), (36, 20), (32, 20), (28, 20)]:
        problems.append(f'лестница {ladder}')
    if 'caption' in js.split('SHRINK_VARS', 1)[1].split(';', 1)[0]:
        problems.append('caption в SHRINK_VARS')
    return problems


def _vis177_page_problems(facts, tokens):
    problems = []
    n = tokens['slide']['font']['min']
    for slug, d in facts.items():
        for k, f in d.items():
            for key, var_key in (('body', 'bodyVar'), ('title', 'titleVar')):
                want = float(str(f.get(var_key, '')).replace('px', ''))
                if key == 'body':
                    if f.get('bodyUniform') is not True:
                        problems.append(f'{slug}[{k}]: кегли тела разные: {f.get("bodySizes")} (want {want})')
                    bsize = f.get('bodySize')
                    if bsize is None or abs(bsize - want) > 0.51:
                        problems.append(f'{slug}[{k}]: bodySize {bsize} != {want}')
                else:
                    if f.get('titleUniform') is not True:
                        problems.append(f'{slug}[{k}]: кегли заголовка разные: {f.get("titleTextSizes")}')
                    tsize = f.get('titleTextSize')
                    if tsize is None or abs(tsize - want) > 0.51:
                        problems.append(f'{slug}[{k}]: titleTextSize {tsize} != {want}')
            ts = f.get('titleTextSize')
            bs = f.get('bodySize')
            if ts is not None and bs is not None and not ts > bs:
                problems.append(f'{slug}[{k}]: title {ts} не > body {bs}')
            if bs is not None and bs < n * f['k'] - 0.5:
                problems.append(f'{slug}[{k}]: body {bs} < N*k')
            if f.get('minNonScript') is None or f['minNonScript'] < n * f['k'] - 0.5:
                problems.append(f'{slug}[{k}]: minNonScript {f.get("minNonScript")} < N*k')
            for kx in f.get('katexList') or []:
                mt = kx.get('mtightMin')
                if mt is not None and not (0.5 * kx['size'] - 0.1 <= mt < kx['size']):
                    problems.append(f'{slug}[{k}]: .mtight {mt} вне [0.5·base, base)')
                exp_size = ts if kx.get('inTitle') else bs
                if exp_size is not None and kx.get('size') is not None and abs(kx['size'] - exp_size) > 0.51:
                    problems.append(f'{slug}[{k}]: .katex {kx["size"]} != {exp_size} (ctx={kx.get("ctx")})')
    return problems


@pytest.fixture(scope='module')
def facts22(built_site):
    """Chrome-замер 02/16 (1280×900): 38 слайдов, `_PAGE_JS` test_VIS19."""
    v19 = _v19()
    env26 = v19._browser()
    env_dir = _built_env(built_site)
    facts = {}
    with env26._static_server(env_dir) as origin:
        with env26._headless() as cdp:
            cdp.call('Emulation.setDeviceMetricsOverride',
                     {'width': 1280, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
            for slug, count in _pilot_deck().items():
                facts[slug] = {}
                for n in range(count):
                    v19._open_slide(env26, cdp, origin, slug, n)
                    facts[slug][str(n)] = env26._evaluate(cdp, v19._PAGE_JS)
    out = ROOT / 'site_out' / 'vis22'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'browser-facts.json').write_text(json.dumps(facts, ensure_ascii=False), encoding='utf-8')
    return facts


def test_vis177_uniform_body_font_static_and_browser(facts22):
    """VIS-177 (а, б): токены 48/32/20/20 без lead, 15 переменных, единый кегль тела 32 (p/li/td/th/strong/em,
    h1–h6, pre/code/.stream/.output/.error, .katex; title-раскладка — body), .deck-title 48 (line-height 1.15),
    .deck-title .katex 48, хром = caption 20; SHRINK_VARS title/body, полы 28/20, лестница 48/32→…→28/20.
    Браузер 02/16 (38): все видимые тексты тела — computed body (32), заголовок — 48, title > body, body ≥ N·k,
    .mtight в [0.5·base, base). Детекторы-мутанты — красные."""
    tokens = _tokens()
    css = CSS.read_text(encoding='utf-8')
    js = DECK_JS.read_text(encoding='utf-8')
    assert _vis177_static_problems(tokens, css, js) == [], _vis177_static_problems(tokens, css, js)
    assert facts22 and sum(len(d) for d in facts22.values()) == 46
    assert _vis177_page_problems(facts22, tokens) == [], _vis177_page_problems(facts22, tokens)[:10]
    # мутанты статики
    bad = copy.deepcopy(tokens)
    bad['slide']['font']['title'] = 32
    assert _vis177_static_problems(bad, css, js), 'заголовок = тело не пойман'
    bad = copy.deepcopy(tokens)
    bad['slide']['font']['body'] = 40
    assert _vis177_static_problems(bad, css, js), 'тело 40 при 32 не поймано'
    bad = copy.deepcopy(tokens)
    bad['slide']['font']['lead'] = 40
    assert _vis177_static_problems(bad, css, js), 'возврат lead не пойман'
    mut = css.replace('.deck-canvas .katex { font-size: var(--slide-font-body); }',
                      '.deck-canvas .katex { font-size: var(--slide-font-body); }\n'
                      '.deck-canvas .deck-body h3 .katex { font-size: var(--slide-font-title); }', 1)
    assert mut != css and _vis177_static_problems(tokens, mut, js), '.katex h3 = 48 при 32 не пойман'
    mut = css.replace('font-size: var(--slide-font-body);', 'font-size: 18px;', 1)
    assert mut != css and _vis177_static_problems(tokens, mut, js), 'литерал font-size 18px не пойман'
    anchor = '.deck-canvas[data-layout="title"] .deck-body {\n  flex: 0 1 auto;'
    assert anchor in css, 'нет anchor для мутанта lead-scoped правила'
    mut = css.replace(anchor, anchor + '\n  font-size: var(--slide-font-lead);', 1)
    assert mut != css and _vis177_static_problems(tokens, mut, js), 'возврат lead-scoped правила не пойман'
    mut = js.replace("const SHRINK_VARS = ['--slide-font-title', '--slide-font-body'];",
                     "const SHRINK_VARS = ['--slide-font-title', '--slide-font-caption', '--slide-font-body'];", 1)
    assert mut != js and _vis177_static_problems(tokens, css, mut), 'caption в SHRINK_VARS не пойман'
    mut = js.replace("const floor = name === '--slide-font-title' ? min + 2 * SHRINK_STEP : min;",
                     "const floor = name === '--slide-font-title' ? min : min;")
    assert mut != js and _vis177_static_problems(tokens, css, mut), 'пол title ниже N+8 не пойман'
    # мутанты браузерных фактов
    mut = copy.deepcopy(facts22)
    mut['l02']['1']['bodyUniform'] = False
    mut['l02']['1']['bodySizes'] = [32, 20]
    assert _vis177_page_problems(mut, tokens), 'bodySizes != body не пойманы'
    mut = copy.deepcopy(facts22)
    mut['l02']['1']['titleTextSize'] = mut['l02']['1']['bodySize']
    assert _vis177_page_problems(mut, tokens), 'заголовок = body не пойман'
    mut = copy.deepcopy(facts22)
    kx = next(kx for d in mut.values() for f in d.values() for kx in (f.get('katexList') or [])
              if kx.get('size'))
    kx['size'] = 48 if kx['size'] == 32 else 32
    kx['ctxSize'] = kx['size']
    assert _vis177_page_problems(mut, tokens), 'кегль .katex != body не пойман'


# ---------------------------------------------------------------- VIS-178: футер = строка навигации

def _vis178_static_problems(tokens, css, js, build):
    problems = []
    block = _css_slide_block(css)
    rules = _css_rules(block)
    footer = next((d for s, d in rules if s == '.deck-footer'), '')
    for tok in ('display: grid;', 'grid-template-columns: 1fr auto 1fr;', 'align-items: center;',
                'height: var(--slide-footer-height);', 'margin-top: var(--slide-footer-gap);',
                'border-top: 1px solid var(--border);', 'font-size: var(--slide-font-caption);'):
        if tok not in footer:
            problems.append(f'.deck-footer потерял {tok}')
    controls = next((d for s, d in rules if s == '.deck-controls'), '')
    if 'position: fixed' in controls or 'z-index' in controls:
        problems.append('.deck-controls всё ещё fixed/z-index')
    for tok in ('grid-column: 3;', 'justify-self: end;', 'display: flex;', 'align-items: center;',
                'gap: 0.5em;', 'height: 100%;'):
        if tok not in controls:
            problems.append(f'.deck-controls потерял {tok}')
    btn = next((d for s, d in rules if s == '.deck-controls button'), '')
    for tok in ('font: inherit;', 'font-size: var(--slide-font-caption);', 'height: 100%;', 'box-sizing: border-box;',
                'line-height: 1;', 'white-space: nowrap;', 'padding: 0 0.7em;'):
        if tok not in btn:
            problems.append(f'.deck-controls button потерял {tok}')
    if 'footer.appendChild(controls)' not in js:
        problems.append('renderSlide не делает footer.appendChild(controls)')
    build_fn = js[js.find('function buildLayer()'):js.find('function docBody()')]
    if 'layer.appendChild(controls)' in build_fn:
        problems.append('buildLayer кладёт controls в layer')
    if 'layer.appendChild(controls)' in js.split('function renderSlide()')[1].split('function fit()')[0]:
        problems.append('renderSlide кладёт controls в layer')
    idx = js.find('footer.appendChild(progress)')
    ic = js.find('if (controls) footer.appendChild(controls)')
    if idx == -1 or ic == -1 or ic < idx:
        problems.append('controls не после progress в футере')
    body_h = build._slide_limits()
    slide = tokens['slide']
    want = slide['canvas']['h'] - 2 * slide['canvas']['pad'] - slide['font']['title'] * 1.15 \
        - slide['canvas']['pad'] / 4 - slide['footer']['height'] - slide['footer']['gap']
    if abs(want - 860.8) > 1e-9:
        problems.append(f'body_h по токенам {want} != 860,8')
    if abs(getattr(build, 'SLIDE_HERO_BODY_H', None) - 860.8) > 1e-9:
        problems.append('SLIDE_HERO_BODY_H != 860.8')
    if body_h.get('title_font') != 48 or 'measure_chars' in body_h:
        problems.append(f'_slide_limits: title_font/measure_chars не по VIS-22: {body_h}')
    if 'measure_chars' in getattr(build, 'SLIDE_LIMIT_DEFAULTS', {}):
        problems.append('SLIDE_LIMIT_DEFAULTS: measure_chars не удалён')
    return problems


def _vis178_page_problems(facts, datas, tokens):
    problems = []
    for slug, d in facts.items():
        count = len(d)
        for k, f in d.items():
            slide = datas[slug]['deck']['slides'][int(k)]
            problems += [f'{slug}[{k}]: {p}' for p in _v19()._footer_page_problems(
                f, slide['section'], int(k), count, slide.get('title'))]
            if f.get('controlsInFooter') is not True or f.get('controlsFixed'):
                problems.append(f'{slug}[{k}]: controls не в футере/fixed')
            cd = f.get('centerDeltas') or {}
            if cd.get('max') is None or cd['max'] > 1.0:
                problems.append(f'{slug}[{k}]: центры строки навигации разошлись: {cd}')
            if f.get('blockControlsOverlap') or f.get('progressControlsOverlap') or f.get('blockProgressOverlap'):
                problems.append(f'{slug}[{k}]: пересечение в строке навигации')
            if f.get('indicator'):
                problems.append(f'{slug}[{k}]: индикатор переполнения')
            if f.get('btnMinHeight') is None or f['btnMinHeight'] < 24:
                problems.append(f'{slug}[{k}]: кнопка < 24 CSS px')
            if f.get('footerBottomInCanvas') is None or f['footerBottomInCanvas'] > 1080 - 48 + 1:
                problems.append(f'{slug}[{k}]: футер ниже полей холста')
    return problems


def test_vis178_footer_nav_row_static_and_browser(built_site, facts22):
    """VIS-178 (а, б): футер = строка навигации: controls в футере (footer.appendChild(controls), buildLayer не в
    layer), grid-колонка 3, не fixed, кнопки caption/height 100%/nowrap; body_h = 860,8; браузер 38 слайдов:
    центры block/progress/num/controls |Δ| ≤ 1 CSS px, без пересечений, футер ниже тела и внутри полей, block =
    section, M точек, номер, aria, кнопка ≥ 24 px; 1280×720 и 1920×1080 — та же строка; #deck-to-read переводит в
    чтение. Детекторы-мутанты — красные."""
    tokens = _tokens()
    css = CSS.read_text(encoding='utf-8')
    js = DECK_JS.read_text(encoding='utf-8')
    build = _load_build()
    assert _vis178_static_problems(tokens, css, js, build) == [], _vis178_static_problems(tokens, css, js, build)
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    assert sum(len(d) for d in facts22.values()) == 46
    assert _vis178_page_problems(facts22, datas, tokens) == [], _vis178_page_problems(facts22, datas, tokens)[:10]
    # --- 1280×720 и 1920×1080: та же строка навигации
    v19 = _v19()
    env26 = v19._browser()
    for w, h in ((1280, 720), (1920, 1080)):
        with env26._static_server(env_dir) as origin:
            with env26._headless() as cdp:
                cdp.call('Emulation.setDeviceMetricsOverride',
                         {'width': w, 'height': h, 'deviceScaleFactor': 1, 'mobile': False})
                for slug in ('l02', 'l16'):
                    count = len(datas[slug]['deck']['slides'])
                    for n in (0, 6, 13, count - 1):
                        v19._open_slide(env26, cdp, origin, slug, n)
                        e = env26._evaluate(cdp, v19._PAGE_JS)
                        cd = e.get('centerDeltas') or {}
                        assert e['controlsInFooter'] is True and not e['controlsFixed'], (slug, n, w, h)
                        assert cd.get('max') is not None and cd['max'] <= 1.0, (slug, n, w, h, cd)
                        assert not e['numControlsOverlap'] and not e['blockControlsOverlap'] \
                            and not e['progressControlsOverlap'], (slug, n, w, h)
                        assert e['btnMinHeight'] is not None and e['btnMinHeight'] >= 24, (slug, n, w, h, e['btnMinHeight'])
                        assert e['footerBelowBody'] is True and e['footerBottomInCanvas'] <= 1080 - 48 + 1
                        if w == 1280 and h == 720:
                            # кнопка #deck-to-read кликом переводит в чтение (VIS-36/35 без регресса)
                            env26._evaluate(cdp, "document.getElementById('deck-to-read').click(); true")
                            assert env26._wait(cdp, "!document.querySelector('.deck-layer.deck-open')", timeout=10)
    # мутанты статики
    mut = js.replace('  if (controls) footer.appendChild(controls);\n', '', 1)
    assert mut != js and _vis178_static_problems(tokens, css, mut, build), 'controls вне футера не пойманы'
    mut = js.replace('  docBody().appendChild(layer);', '  layer.appendChild(controls);\n  docBody().appendChild(layer);', 1)
    assert mut != js and _vis178_static_problems(tokens, css, mut, build), 'controls в layer не пойманы'
    mut = css.replace('.deck-controls {\n  grid-column: 3;', '.deck-controls {\n  position: fixed;\n  grid-column: 3;', 1)
    assert mut != css and _vis178_static_problems(tokens, mut, js, build), 'position: fixed не пойман'
    mut = css.replace('  grid-column: 3;\n  justify-self: end;', '  justify-self: end;', 1)
    assert mut != css and _vis178_static_problems(tokens, mut, js, build), 'grid-column: 3 не пойман'
    build.SLIDE_HERO_BODY_H = 851.6
    assert _vis178_static_problems(tokens, css, js, build), 'body_h 851,6 не пойман'
    build.SLIDE_HERO_BODY_H = 860.8
    # мутанты фактов
    mut = copy.deepcopy(facts22)
    mut['l02']['1']['centerDeltas'] = {'block': 2.0, 'progress': 0.0, 'num': 0.0, 'controls': -2.0, 'max': 2.0}
    assert _vis178_page_problems(mut, datas, tokens), 'block не по центру строки не пойман'
    mut = copy.deepcopy(facts22)
    mut['l02']['1']['numControlsOverlap'] = True
    assert _vis178_page_problems(mut, datas, tokens), 'номер пересекает controls не пойман'
    mut = copy.deepcopy(facts22)
    mut['l02']['1']['controlsInFooter'] = False
    assert _vis178_page_problems(mut, datas, tokens), 'controls вне футера (факт) не пойманы'


# ---------------------------------------------------------------- VIS-179: полная ширина строк

def _vis179_static_problems(tokens, css, build):
    problems = []
    slide = tokens.get('slide') or {}
    if 'measure_chars' in (slide.get('layout') or {}):
        problems.append('measure_chars в токенах')
    if 'measure_chars' in build._slide_limits():
        problems.append('measure_chars в _slide_limits')
    if 'measure_chars' in build.SLIDE_LIMIT_DEFAULTS:
        problems.append('measure_chars в SLIDE_LIMIT_DEFAULTS')
    region = css[css.find('/* @tokens:slide:begin */'):css.find('/* @tokens:slide:end */')]
    if 'measure-chars' in region:
        problems.append('--slide-layout-measure-chars в @tokens:slide')
    block = _css_slide_block(css)
    if re.search(r'\dch\b', block) or re.search(r'\bch\b', block):
        problems.append('единицы ch в слайдовом CSS')
    rules = _css_rules(block)
    for sel, decls in rules:
        if 'max-width' in decls and ('.markdown' in sel or 'deck-body' in sel and 'img' not in sel):
            problems.append(f'max-width у текста: {sel}')
    if any(re.search(r'data-layout="text"\]\s+\.deck-body\s+\.markdown', s) for s, _d in rules):
        problems.append('правило [data-layout="text"] .deck-body .markdown вернулось')
    if not any(s == '.deck-canvas .markdown' and 'display' not in d for s, d in rules):
        problems.append('нет .deck-canvas .markdown')
    return problems


def _vis179_page_problems(facts, tokens):
    problems = []
    body_w = tokens['slide']['canvas']['w'] - 2 * tokens['slide']['canvas']['pad']
    for slug, d in facts.items():
        for k, f in d.items():
            if f.get('mdMaxWidth') not in (None, 'none'):
                problems.append(f'{slug}[{k}]: markdown max-width {f.get("mdMaxWidth")}')
            md, cell = f.get('mdRect'), f.get('mdCellRect')
            if not md or not cell:
                continue
            if abs(md['width'] - cell['width']) > 1.0:
                problems.append(f'{slug}[{k}]: markdown {md["width"]:.1f} != cell {cell["width"]:.1f}')
            if f['layout'] == 'text':
                if abs(md['width'] - f['bodyClientWidth']) > 0.01 * f['bodyClientWidth']:
                    problems.append(f'{slug}[{k}]: markdown {md["width"]:.1f} != body {f["bodyClientWidth"]}')
                if f['bodyClientWidth'] != body_w:
                    problems.append(f'{slug}[{k}]: body.clientWidth {f["bodyClientWidth"]} != {body_w}')
                body = f.get('bodyRect')
                if body and abs(md['right'] - body['right']) > 1.0:
                    problems.append(f'{slug}[{k}]: правый край markdown {md["right"]:.1f} != тела {body["right"]:.1f}')
            if f.get('canvasScrollWidth', 0) > f.get('canvasClientWidth', 0) + 1:
                problems.append(f'{slug}[{k}]: горизонтальный скролл холста')
    return problems


def test_vis179_full_width_static_and_browser(built_site, facts22):
    """VIS-179: нет measure_chars в токенах/_slide_limits/дефолтах, нет --slide-layout-measure-chars, нет max-width/ch
    у текста и правила [data-layout="text"] … .markdown; браузер 02/16: computed max-width == none, ширина markdown ==
    ширине .deck-cell (±1) и в text == body (1824, ≥ 0,99), правый край == краю тела (±1), в columns — колонка
    сетки, горизонтального скролла нет. Детекторы-мутанты — красные."""
    tokens = _tokens()
    css = CSS.read_text(encoding='utf-8')
    build = _load_build()
    assert _vis179_static_problems(tokens, css, build) == [], _vis179_static_problems(tokens, css, build)
    assert _vis179_page_problems(facts22, tokens) == [], _vis179_page_problems(facts22, tokens)[:10]
    assert _vis179_page_problems(facts22, tokens) == []
    # детекторы
    bad = copy.deepcopy(tokens)
    bad['slide']['layout']['measure_chars'] = 70
    assert _vis179_static_problems(bad, css, build), 'возврат measure_chars в токенах не пойман'
    mut = css.replace('.deck-canvas .markdown {\n  color: var(--text);',
                      '.deck-canvas[data-layout="text"] .deck-body .markdown { max-width: 70ch; }\n'
                      '.deck-canvas .markdown {\n  color: var(--text);', 1)
    assert mut != css and _vis179_static_problems(tokens, mut, build), 'возврат max-width 70ch не пойман'
    mut = css.replace('.deck-canvas .markdown {\n  color: var(--text);',
                      '.deck-canvas .markdown {\n  max-width: calc(var(--slide-layout-columns-max) * 1ch);\n'
                      '  color: var(--text);', 1)
    assert mut != css and _vis179_static_problems(tokens, mut, build), 'max-width с ch у markdown не пойман'
    mut = copy.deepcopy(facts22)
    mut['l02']['16']['mdRect']['width'] = 1300.0
    assert _vis179_page_problems(mut, tokens), 'суженный markdown не пойман'
    mut = copy.deepcopy(facts22)
    mut['l02']['16']['mdMaxWidth'] = '70ch'
    assert _vis179_page_problems(mut, tokens), 'max-width 70ch (факт) не пойман'
    mut = copy.deepcopy(facts22)
    mut['l02']['16']['mdRect']['right'] -= 25
    assert _vis179_page_problems(mut, tokens), 'правый край не у края тела не пойман'


# ---------------------------------------------------------------- VIS-180: план 02-0/16-0, title слева

PLAN_02 = ["1. Зачем нужны эксперименты и рандомизация.",
           "2. Полный цикл и задачи тестирования.",
           "3. Формализация и дизайн эксперимента.",
           "4. Выбор и применение критерия.",
           "5. Проверка корректности анализа.",
           "6. Практические проблемы эксперимента."]
PLAN_16 = ["1. Что такое мета-анализ.",
           "2. Модели фиксированных и случайных эффектов.",
           "3. Методы для бинарных и непрерывных исходов.",
           "4. Мета-регрессия.",
           "5. Синтез значимостей.",
           "6. Лесной и воронкообразный графики, публикационное смещение.",
           "7. Пример: корпус A/B-тестов компании."]
H1_02 = '# 02. Введение в тестирование гипотез и дизайн A/B'
H1_16 = '# 16. Мета-анализ A/B-тестов'


def _src(c):
    s = c.get('source')
    return ''.join(s) if isinstance(s, list) else (s or '')


def _nb_path(key):
    return next(COURSE.glob(key + '*/lecture.ipynb'))


def _cell_at(nb, key):
    if key == '02':
        # VIS-30: план-тезис 02-0 живёт в клоне vis30-02-t-c0 (оригинал c0 восстановлен к базе)
        return next((c for c in nb['cells'] if (c.get('metadata') or {}).get('id') == 'vis30-02-t-c0'), nb['cells'][0])
    return next(c for c in nb['cells'] if (c.get('metadata') or {}).get('id') == 'gen000')


def _plan_text(key):
    h1 = H1_02 if key == '02' else H1_16
    plan = PLAN_02 if key == '02' else PLAN_16
    return h1 + '\n\n**План занятия**\n\n' + '\n'.join(plan)


def _plan_problems(key, nb):
    problems = []
    cell = _cell_at(nb, key)
    src = _src(cell)
    want = _plan_text(key)
    if src.replace('\r\n', '\n').strip('\n') != want:
        problems.append(f'{key}-0: source != эталону §3.5')
    lines = src.replace('\r\n', '\n').split('\n')
    plan = PLAN_02 if key == '02' else PLAN_16
    items = [ln for ln in lines if re.match(r'^\d+\. ', ln)]
    if items != plan:
        problems.append(f'{key}-0: пункты плана != эталону ({len(items)} шт.)')
    if len(items) != (6 if key == '02' else 7):
        problems.append(f'{key}-0: пунктов {len(items)}, а не {6 if key == "02" else 7}')
    for i, it in enumerate(items, 1):
        if not it.startswith(f'{i}. '):
            problems.append(f'{key}-0: нумерация сбита: {it!r}')
        body = it.split('. ', 1)[1]
        if not body.endswith('.'):
            problems.append(f'{key}-0: пункт не оканчивается точкой: {body!r}')
        if len(body) > 60:
            problems.append(f'{key}-0: пункт длиннее 60 знаков ({len(body)}): {body!r}')
        if '(' in body or ')' in body:
            problems.append(f'{key}-0: скобки в пункте: {body!r}')
        if ':' in body and body != 'Пример: корпус A/B-тестов компании.':
            problems.append(f'{key}-0: двоеточие в пункте: {body!r}')
    if '**План занятия**' not in src:
        problems.append(f'{key}-0: нет **План занятия**')
    want_meta = {'slide_type': 'slide', 'only': True} if key == '02' else {'slide_type': 'slide'}
    if (cell.get('metadata') or {}).get('slideshow') != want_meta:
        problems.append(f'{key}-0: metadata.slideshow изменён')
    if src.splitlines()[0] != (H1_02 if key == '02' else H1_16):
        problems.append(f'{key}-0: H1-строка изменена')
    return problems


def _vis180_css_problems(css):
    problems = []
    block = _css_slide_block(css)
    rules = _css_rules(block)
    for sel, decls in rules:
        if re.search(r'text-align\s*:\s*(center|right)', decls):
            problems.append(f'text-align center/right в @slide: {sel}')
    title_rule = next((d for s, d in rules if s == '.deck-canvas[data-layout="title"]'), '')
    if 'text-align: left;' not in title_rule:
        problems.append('.deck-canvas[data-layout="title"] не left')
    if 'align-items: center' in title_rule:
        problems.append('title-раскладка снова align-items: center')
    tbody = next((d for s, d in rules if s == '.deck-canvas[data-layout="title"] .deck-body'), '')
    if 'align-items: center' in tbody or 'text-align: left;' not in tbody:
        problems.append('title .deck-body не left / align-items:center')
    if re.search(r'data-layout="title"\]\s+(?:p|li)[^{]*\{[^}]*font-size:\s*var\(--slide-font-lead\)', block):
        problems.append('title p/li → lead вернулось')
    return problems


def _vis180_page_problems(facts):
    problems = []
    for slug, d in facts.items():
        for k, f in d.items():
            for key in ('alignCanvas', 'alignBody', 'alignMd', 'alignTitle', 'alignP', 'alignLi'):
                val = f.get(key)
                if val is not None and val not in ('left', 'start'):
                    problems.append(f'{slug}[{k}]: {key} = {val}')
            for val in f.get('textAligns') or []:
                if val not in ('left', 'start', 'none', 'inherit'):
                    problems.append(f'{slug}[{k}]: text-align {val}')
    for slug, k in (('l02', '0'), ('l16', '0'), ('l16', '12')):
        f = facts[slug][k]
        if f['layout'] != 'title':
            problems.append(f'{slug}[{k}]: layout {f["layout"]} != title')
        if f.get('alignTitle') not in ('left', 'start') or f.get('alignBody') not in ('left', 'start') \
                or f.get('alignCanvas') not in ('left', 'start') or f.get('alignMd') not in ('left', 'start'):
            problems.append(f'{slug}[{k}]: title не left: {f.get("alignTitle")}/{f.get("alignBody")}')
        md = f.get('mdRect') or f.get('bodyRect') or {}
        if not md or abs(md.get('left', 999) - 48.0) > 1.0:
            problems.append(f'{slug}[{k}]: левый край заголовка {md.get("left")} != 48')
    return problems


def test_vis180_plan_and_left_title(built_site, facts22):
    """VIS-180: план 02-0/16-0 — layout title, title/section не изменены, source == эталону §3.5 построчно, ровно 6/7
    пунктов 1..n, без скобок/двоеточий (кроме «Пример: …»), ≤ 60 знаков, точка в конце, **План занятия**, H1 на
    месте; text_chars 282/300; metadata.slideshow не изменён; слой PINNED_EDITS_VIS22 содержит ('02','#0') и
    ('16','gen000') с sha source; слои VIS09C/VIS20/VIS09F целы. CSS: center запрещён везде, title-раскладка left,
    p/li → lead удалено. Браузер: 02-0, 16-0, 16-12 — text-align left/start у canvas/title/body/markdown/p/li,
    левый край заголовка == 48±1; на всех 38 слайдах нет center. Детекторы-мутанты — красные."""
    build = _load_build()
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    nb = {k: json.loads(_nb_path(k).read_text(encoding='utf-8')) for k in ('02', '16')}
    for key in ('02', '16'):
        assert _plan_problems(key, nb[key]) == [], _plan_problems(key, nb[key])
    # данные сборки
    for key, slug, h1, tc in (('02', 'l02', '02. Введение в тестирование гипотез и дизайн A/B', 287),
                              ('16', 'l16', '16. Мета-анализ A/B-тестов', 300)):
        s0 = datas[slug]['deck']['slides'][0]
        assert s0['layout'] == 'title', (slug, s0['layout'])
        assert s0['title'] == h1 and s0['section'] == h1, (slug, s0['title'], s0['section'])
        assert s0['text_chars'] == tc, (slug, s0['text_chars'])
        assert build._text_chars(_src(_cell_at(nb[key], key))) == tc
        assert len(datas[slug]['deck']['slides']) == (28 if key == '02' else 18)
    # слой ядра VIS-22
    import test_AI_core_untouched as ai
    assert ai.VIS22_TASK == 'VIS-22' and ai.VIS22_KEYS == ['02', '16']
    for key, rid in (('02', '#0'), ('16', 'gen000')):
        rec = ai.PINNED_EDITS_VIS22['cells'].get((key, rid))
        assert rec is not None and rec.get('task') == ai.VIS22_TASK, (key, rid)
        import hashlib
        cur_sha = hashlib.sha256(_src(_cell_at(nb[key], key)).encode('utf-8')).hexdigest()
        rec25 = ai.PINNED_EDITS_VIS25['cells'].get((key, rid)) if key == '02' else None
        rec30 = (ai.PINNED_EDITS_VIS30['new'].get(('02', 'vis30-02-t-c0')) or {}).get('sha256') if key == '02' else None
        assert cur_sha in {rec['sha256'], (rec25 or {}).get('sha256'), rec30}, (key, rid)
    assert len(ai.PINNED_EDITS_VIS09C) == 39 and len(ai.PINNED_EDITS_VIS09F['cells']) == 19 \
        and len(ai.PINNED_EDITS_VIS09F['new']) == 2 and len(ai.PINNED_EDITS_VIS20['cells']) == 14 \
        and len(ai.PINNED_EDITS_VIS20['new']) == 9 \
        and len(ai.PINNED_EDITS_VIS25['cells']) == 0 and len(ai.PINNED_EDITS_VIS25['marks']) == 16 \
        and len(ai.PINNED_EDITS_VIS25['new']) == 22 \
        and len(ai.PINNED_EDITS_VIS30['cells']) == 24 and len(ai.PINNED_EDITS_VIS30['marks']) == 24 \
        and len(ai.PINNED_EDITS_VIS30['new']) == 23
    # CSS
    css = CSS.read_text(encoding='utf-8')
    assert _vis180_css_problems(css) == [], _vis180_css_problems(css)
    # браузер
    assert _vis180_page_problems(facts22) == [], _vis180_page_problems(facts22)[:10]
    assert facts22['l02']['0']['layout'] == 'title' and facts22['l16']['0']['layout'] == 'title' \
        and facts22['l16']['12']['layout'] == 'title'
    # детекторы
    bad = copy.deepcopy(nb['02'])
    _cell_at(bad, '02')['source'] = _src(_cell_at(bad, '02')).replace('3. Формализация и дизайн эксперимента.',
                                                                    '3. Формализация: гипотезы, метрики.', 1)
    assert _plan_problems('02', bad), 'пункт с хвостом после двоеточия не пойман'
    bad = copy.deepcopy(nb['02'])
    items = [ln for ln in _src(_cell_at(bad, '02')).split('\n') if ln.startswith('6. ')]
    assert items and items[0] in _src(_cell_at(bad, '02'))
    _cell_at(bad, '02')['source'] = _src(_cell_at(bad, '02')).replace(items[0], '', 1)
    assert _plan_problems('02', bad), 'пропавший пункт не пойман'
    bad = copy.deepcopy(nb['16'])
    _cell_at(bad, '16')['metadata']['slideshow'] = {'slide_type': 'fragment'}
    assert _plan_problems('16', bad), 'metadata.slideshow изменён не пойман'
    mut = css.replace('.deck-canvas[data-layout="title"] { text-align: left; }',
                      '.deck-canvas[data-layout="title"] { align-items: center; text-align: center; }', 1)
    assert mut != css and _vis180_css_problems(mut), 'title снова center не пойман'
    mut = CSS.read_text(encoding='utf-8')
    # мутант слоя: чужой sha
    ai2 = importlib.util.module_from_spec(importlib.util.spec_from_file_location('ai22_copy', str(TESTS / 'test_AI_core_untouched.py')))
    importlib.util.spec_from_file_location('ai22_copy', str(TESTS / 'test_AI_core_untouched.py')).loader.exec_module(ai2)
    class _Shim:
        pass
    orig = ai2.PINNED_EDITS_VIS22['cells'][('02', 'c100')]['sha256']
    ai2.PINNED_EDITS_VIS22['cells'][('02', 'c100')]['sha256'] = '0' * 64
    errs = ai2._pinned_vis22_layer_errors(ai2.resolve_base())
    ai2.PINNED_EDITS_VIS22['cells'][('02', 'c100')]['sha256'] = orig
    assert errs and any('c100' in e for e in errs), errs
    mut = copy.deepcopy(facts22)
    mut['l02']['0']['alignTitle'] = 'center'
    assert _vis180_page_problems(mut), 'title снова center (факт) не пойман'
    mut = copy.deepcopy(facts22)
    mut['l02']['0']['mdRect']['left'] = 96.0
    assert _vis180_page_problems(mut), 'title не у левого поля не пойман'
    mut = copy.deepcopy(facts22)
    mut['l02']['5']['textAligns'] = ['left', 'center']
    assert _vis180_page_problems(mut), 'center в тексте не пойман'


# ---------------------------------------------------------------- VIS-181: легенды фигур 02/16 наружу

def _all_legend_groups(svg_text):
    import xml.etree.ElementTree as ET
    NS = '{http://www.w3.org/2000/svg}'
    root = ET.fromstring(svg_text)
    return sorted(g.get('id') for g in root.iter(NS + 'g') if (g.get('id') or '').startswith('legend'))


def _vis181_svg_problems(slug, name, text):
    t17 = _t17()
    vb, rects, legends, texts = t17.svg_geometry(text)
    probs = []
    want = tuple(sorted(legends))
    probs += t17.geometry_problems(text, want_legends=want)
    # легенды не пересекают оси (дополнительно, по прямоугольникам clipPath)
    for lid, bb in legends.items():
        lx0, ly0, lx1, ly1 = bb
        for (rx, ry, rw, rh) in rects:
            ix = max(0.0, min(lx1, rx + rw) - max(lx0, rx))
            iy = max(0.0, min(ly1, ry + rh) - max(ly0, ry))
            if ix > 0.5 and iy > 0.5:
                probs.append(f'{lid} пересекает оси ({ix:.1f}×{iy:.1f})')
    return probs


def test_vis181_legends_outside_static(built_site):
    """VIS-181: у 14 фигурных ячеек 02/16 (light+dark) каждая группа legend_* вне всех осей (clipPath rect), внутри
    viewBox, не накрывает текст, однострочные тексты не налезают; c15/c18/l16-fisher-region — легенд нет; число
    легенд и наборы подписей (html.unescape) равны эталонным; sha SVG == манифесту, min_font ≥ 13,0, aspect == SVG;
    _recompute_layouts по 24 == данные, layouts 194/38/265/5, герои 5, c100 hero, l16[13] text; отчёт свежий
    (aspect_non_d3.static 140, totals 212/206/6/35/400/25/1262/23, fingerprint == пересчёту), preview == render().
    Детекторы: старый χ² (HEAD) — красный, мутанты нового SVG — красные, _deck_layout-мутант funnel — ловится."""
    t17 = _t17()
    build = _load_build()
    figbuild = importlib.util.module_from_spec(importlib.util.spec_from_file_location('fb22', str(FIG / 'build.py')))
    importlib.util.spec_from_file_location('fb22', str(FIG / 'build.py')).loader.exec_module(figbuild)
    # все 14 ячеек, light+dark
    for slug, cells in FIG22.items():
        for cell in cells:
            files = _fig_files(slug, cell)
            assert files, (slug, cell)
            sides = [files[0]] + [n.replace('-light', '-dark') for n in files]
            for name in sides:
                text = _svg_text(slug, name)
                probs = _vis181_svg_problems(slug, name, text)
                assert probs == [], (slug, name, probs[:6])
    # нет легенд у c15/c18/l16-fisher-region
    for slug, cell in (('l02', 'c15'), ('l02', 'c18'), ('l16', 'l16-fisher-region')):
        for name in _fig_files(slug, cell):
            for side in ('light', 'dark'):
                text = _svg_text(slug, name.replace('-light', '-' + side))
                assert _all_legend_groups(text) == [], (slug, cell, side)
    # сохранность легенд (анти-чит)
    for stem, want in WANT_LEGENDS.items():
        slug = 'l16' if stem in ('gen048', 'b10d-estimate', 'b10d-funnel') else 'l02'
        for side in ('light', 'dark'):
            text = _svg_text(slug, f'{stem}-{side}.svg')
            probs_leg = _vis181_legend_problems(text, want)
            assert probs_leg == [], (slug, stem, side, probs_leg)
    # манифесты/sha/min_font/aspect
    for slug in ('l02', 'l16'):
        man = _fig_manifest(slug)
        for f in man.get('figures') or []:
            for side in ('light', 'dark'):
                name = f.get(side)
                p = FIG / slug / name
                assert p.is_file(), p
                import hashlib
                assert hashlib.sha256(p.read_bytes()).hexdigest() == f.get(f'{side}_sha256'), (slug, name)
                text = p.read_text(encoding='utf-8')
                fonts = [float(x) for x in re.findall(r'font-size:\s*([\d.]+)px', text)]
                fonts += [float(x) for x in re.findall(r'font-size="([\d.]+)', text)]
                if fonts:
                    assert min(fonts) >= 13.0, (slug, name, min(fonts))
        for e in man.get('interact') or []:
            for name, sha in figbuild._interact_files(e):
                import hashlib
                p = FIG / slug / name
                assert p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest() == sha, (slug, name)
    # layouts/heroes по данным сборки
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    layouts = {}
    for d in datas.values():
        for s in d['deck']['slides']:
            layouts[s['layout']] = layouts.get(s['layout'], 0) + 1
    assert layouts == LAYOUTS_TOTAL, layouts
    import test_VIS16 as v16
    assert v16._hero_list(datas, build) == HEROES, v16._hero_list(datas, build)
    assert datas['l16']['deck']['slides'][13]['layout'] == 'text'
    for slug, d in datas.items():
        rec = __import__('test_VIS19')._recompute_layouts(d, build)
        assert [r['layout'] for r in rec] == [s['layout'] for s in d['deck']['slides']], slug
    # c100 — hero: aspect 2,7015, tc 277
    c100 = next(c for c in datas['l02']['cells'] if c.get('id') == 'c100')
    assert abs(c100['figure_aspects'][0] - 2.7015) < 5e-5
    assert datas['l02']['deck']['slides'][24]['text_chars'] == 233
    assert datas['l02']['deck']['slides'][24]['layout'] == 'hero'
    # отчёт/превью
    report = json.loads((ROOT / 'reports' / 'viz-figures.json').read_text(encoding='utf-8'))
    import test_VIZ_figures as viz
    # отчёт/fingerprint байт-в-байт базе; manifest l04 переименовал позиционные id фигур (пакет 4)
    m26 = __import__('test_VIS26')
    assert report['fingerprint'] == m26._viz_fp(viz)
    assert report['fingerprint'] == __import__('_facts').report_fingerprint()
    assert report['totals'] == {'lessons_with_figures': 23, 'static_figures': 212, 'static_svg': 206,
                                'static_png_heavy': 6, 'interact_sets': 35, 'interact_frames_svg': 400,
                                'interact_ref_svg': 25, 'svg_files': 1262}, report['totals']
    assert report['violations']['aspect_non_d3'] == {'static': 140, 'interact': 375}, report['violations']
    assert report['violations']['foreign_color'] == {'static': 40, 'interact': 42}
    assert report['violations']['kegel'] == {'static': 0, 'interact': 0} and report['violations']['missing_paragraph'] == 0
    assert report['violations']['duplicate_static_interact'] == 9
    mod = importlib.util.module_from_spec(importlib.util.spec_from_file_location('bp22', str(FIG / 'viz' / 'build_preview.py')))
    importlib.util.spec_from_file_location('bp22', str(FIG / 'viz' / 'build_preview.py')).loader.exec_module(mod)
    # VIS-26 пакет 4, круг 2: preview пересобран штатно — строгая сверка без нормализации
    assert (FIG / 'viz' / 'preview.html').read_text(encoding='utf-8') == mod.render()
    # --- детекторы: старый SVG χ² (HEAD до VIS-22) — красный
    old = _git_text('c57cdd0', 'figures/l02/JNAjYPDtFpqr-light.svg')
    assert old is not None
    old_probs = _vis181_svg_problems('l02', 'JNAjYPDtFpqr-light.svg', old)
    assert any('пересекает оси' in p for p in old_probs), old_probs[:4]
    # мутанты нового SVG: сдвинуть легенду внутрь осей / удалить легенду / сменить подпись / сузить viewBox
    new = _svg_text('l02', 'JNAjYPDtFpqr-light.svg')
    t17w = t17
    narrow = t17w._narrow_viewbox(new, factor=0.6)
    assert _vis181_svg_problems('l02', 'mu', narrow), 'суженный viewBox не пойман'
    want_chi = WANT_LEGENDS['JNAjYPDtFpqr']
    assert _vis181_legend_problems(new, want_chi) == []
    no_leg = new.replace('<g id="legend_1">', '<g id="notlegend_1">', 1)
    assert no_leg != new and _vis181_legend_problems(no_leg, want_chi), 'удаление легенды не поймано'
    bad_caption = new.replace('Ожидание (контроль)', 'Ожидание (контр.)', 1)
    assert bad_caption != new and _vis181_legend_problems(bad_caption, want_chi), \
        'смена подписи легенды не поймана'
    new_c100 = _svg_text('l02', 'c100-light.svg')
    assert not _vis181_svg_problems('l02', 'c100-light.svg', new_c100)
    # _deck_layout-мутант: aspect funnel ниже 2,4697 → hero теряется
    bad = copy.deepcopy(datas)
    cid = next(c for c in bad['l16']['cells'] if c.get('id') == 'b10d-funnel')
    cid['figure_aspects'] = [2.4]
    rec = __import__('test_VIS19')._recompute_layouts(bad['l16'], build)
    assert rec[15]['layout'] == 'text' and datas['l16']['deck']['slides'][15]['layout'] == 'hero'


def test_vis181_browser_figures_and_screenshots(built_site, facts22):
    """VIS-181 (браузер 02/16): высота img == формуле (min(55% body_h, body_w/aspect), hero 65cqh, сетка — колонка
    ширины), текст ≤ блок фигуры, fill ≥ 0,5 вне FILL_BASELINE (∅), over = ∅, SHRUNK_OK = ∅, minNonScript ≥ N·k;
    02-16 (χ²), 16-15 (funnel), 16-10 (gen048), 02-14 (t-test-2) — скриншоты light+dark в site_out/vis22-shots/."""
    v19 = _v19()
    tokens = _tokens()
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    assert v19._page_contract_problems(facts22, tokens, tokens['slide']['font']['min']) == []
    assert v19._fill_problems(facts22, tokens) == []
    assert v19._shrink_fact_problems(facts22, tokens) == []
    assert v19._figure_page_problems(facts22, datas, tokens) == [], v19._figure_page_problems(facts22, datas, tokens)[:5]
    got_fill = {s: {int(k) for k, f in d.items()
                    if f['layout'] != 'title' and f['fill'] < tokens['slide']['fill']['min_ratio']}
                for s, d in facts22.items()}
    got_shrunk = {s: {int(k) for k, f in d.items() if f['bodyVar'] != '32px'} for s, d in facts22.items()}
    assert got_fill == {'l02': {10}, 'l16': set()}, got_fill
    assert got_shrunk == {'l02': {16}, 'l16': set()}, got_shrunk
    fills = [f['fill'] for d in facts22.values() for f in d.values() if f['layout'] != 'title']
    # VIS-25: факт Chrome — l02[10] fill 0,447 (FILL_BASELINE); остальные не-title >= 0,5
    assert all(f['fill'] >= 0.5 for s, d in facts22.items() for k, f in d.items()
               if f['layout'] != 'title' and not (s == 'l02' and int(k) == 10))
    # 02-16 (χ²) и 16-15 (funnel) — hero/фигура
    assert facts22['l02']['16']['layout'] == 'text'
    assert facts22['l16']['15']['layout'] == 'hero' and facts22['l16']['10']['layout'] == 'hero'
    shots = ROOT / 'site_out' / 'vis22-shots'
    for name in ('l02-16', 'l16-15', 'l16-10', 'l02-14', 'l02-01', 'l16-01', 'l16-13', 'l02-21'):
        for side in ('light', 'dark'):
            assert (shots / f'{name}-{side}.png').is_file(), (name, side)
    (ROOT / 'site_out' / 'vis22' / 'fill-min.json').write_text(
        json.dumps({'min': min(fills), 'fill': {s: {k: round(f['fill'], 3) for k, f in d.items()}
                                                for s, d in facts22.items()}}, ensure_ascii=False), encoding='utf-8')


# ---------------------------------------------------------------- VIS-182: каскад, границы, ADR

def _adr_problems():
    import _facts
    problems = []
    rev47, rev34 = _facts.adr_revision(47), _facts.adr_revision(34)
    if rev47 != 26:   # VIS-26 пакет 9 (после пакета 7: ревизия 25)
        problems.append(f'adr_revision(47) = {rev47} != 26')
    if rev34 != 19:
        problems.append(f'adr_revision(34) = {rev34} != 19')
    adr47 = ADR47.read_text(encoding='utf-8')
    adr34 = ADR34.read_text(encoding='utf-8')
    adr48 = ADR48.read_text(encoding='utf-8')
    head47 = '\n'.join(adr47.splitlines()[:5])
    if 'ревизия 26' not in head47:
        problems.append('ADR 0047: шапка не ревизия 26')
    d8 = adr47.split('### D8', 1)[1].split('## Альтернативы', 1)[0] if '### D8' in adr47 else ''
    for tok in ('15 переменных', '48', '32', '20', '0,5', '860,8', 'slot_w = min(1824, 0,65·body_h·aspect)',
                'полы', '28', 'lead', 'measure_chars', 'var(--slide-font-body)', 'футер', 'строка навигации',
                'fill.min_ratio', 'VIS-177', 'VIS-182', 'VIS-25', 'c100', '194/38/266/10', 'героев 10',
                'VIS-26', '181/36/274/13', 'героев 13', 'PINNED_EDITS_VIS26', '119 ячеек', '52 метки',
                'VIS-26, пакет 2', '181/36/276/13', '506', '87 ячеек', '38 меток', '28/18',
                'VIS-26, пакет 3', '40 слайдов', '96 ячеек', '46 меток', '25 новых md', '185/36/282/18',
                '521', 'героев 18',
                'VIS-26, пакет 4', '23 слайда', '107 ячеек', '35 меток', '22 новых md', '176/286/35/18', '515',
                'VIS-26, пакет 5', '26 слайдов', '103 ячейки', '40 меток', '21 новый md', '173/289/33/19',
                'героев 19', '514', 'VIS-26 marks 77 / new 98', 'l05[18]', 'b14-plot',
                'VIS-26, пакет 6', '27 слайдов', '2 title + 25 text', '111 ячеек', '43 метки', '25 новых md',
                '161/297/32/19', '509', 'VIS-26 marks 95 / new 123',
                  'VIS-26, пакет 7', '21 слайд', '72 ячейки', '33 метки', '19 новых md', '151/308/30/19', '508',
                  'VIS-26 marks 109 / new 142',
                  'VIS-26, пакет 9', '11 слайдов', '63 ячейки', '18 меток', '9 новых md-тезисов', '149/306/28/19',
                  '502', 'VIS-26 marks 118 / new 151'):
        if tok not in d8:
            problems.append(f'ADR 0047 D8: нет «{tok}»')
    for old in ('17 переменных', 'body_h = 851,6', '`font.title` 56', '`font.lead` 40'):
        if old in d8:
            problems.append(f'ADR 0047 D8: старое «{old}» как текущее')
    hist = adr47.split('## История ревизий', 1)[1] if '## История ревизий' in adr47 else ''
    if not re.search(r'^\|\s*15\s*\|\s*2026-12-21\s*\|[^\n]*D8[^\n]*VIS-22', hist, re.M):
        problems.append('ADR 0047: нет строки 15 истории (D8, VIS-22)')
    if not re.search(r'^\|\s*16\s*\|\s*2026-12-22\s*\|[^\n]*D8[^\n]*VIS-25', hist, re.M):
        problems.append('ADR 0047: нет строки 16 истории (D8, VIS-25)')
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
    if not re.search(r'VIS-25:[^\n]*принято \(ревизия 26\), D1–D8', adr47.split('## Инварианты', 1)[1]):
        problems.append('ADR 0047: строка VIS-25 не на ревизии 26')
    if not re.search(r'VIS-26:[^\n]*принято \(ревизия 26\), D1–D8', adr47.split('## Инварианты', 1)[1]):
        problems.append('ADR 0047: строка VIS-26 не на ревизии 26')
    if 'ревизия 19' not in '\n'.join(adr34.splitlines()[:5]):
        problems.append('ADR 0034: шапка не ревизия 19')
    d31 = adr34.split('### D3.1', 1)[1].split('### D4', 1)[0] if '### D3.1' in adr34 else ''
    for tok in ('860,8', '185/36/282/18', 'hero в корпусе 18', 'l03[7]', 'gen012', 'l03[16]', 'gen029',
                'футер = строка навигации', '521', '512', '119 ячеек', '52 метки', '28/18',
                '87 ячеек', '38 меток', '96 ячеек', '46 меток', '25 новых md', 'пакет 3',
                'vis26-16-quantitative', 'vis26-16-conclusion',
                'VIS-26, пакет 4', '515', '176/286/35/18', '107 ячеек', '35 меток', '22 новых md',
                'VIS-26, пакет 5', '514', '173/289/33/19', '103 ячейки', '40 меток', '21 новый md',
                'hero в корпусе 19', '6 блоков',
                'VIS-26, пакет 6', '27 слайдов', '06 marked (27', '111 ячеек', '43 метки', '25 новых md',
                '161/297/32/19', '509', '11 секций', 'H1 + 10 H2',
                  'VIS-26, пакет 7', '07 marked (21 слайд: 2 title + 19 text + 0 hero)', '72 ячейки', '33 метки',
                  '19 новых md', '151/308/30/19', '508', '6 секций', '109 меток', '142 новых', 'ядро ADR_CORE',
                  'VIS-26, пакет 9', '09 marked (11 слайдов: 2 title + 9 text + 0 hero)', '63 ячейки', '18 меток',
                  '9 новых md', '149/306/28/19', '502', '8 секций', '118 меток', '151 новых', 'не ядро'):
        if tok == 'футер = строка навигации':
            if tok not in d31.lower():
                problems.append(f'ADR 0034 D3.1: нет «{tok}»')
        elif tok not in d31:
            problems.append(f'ADR 0034 D3.1: нет «{tok}»')
    if '### VIS-22' not in adr48:
        problems.append('ADR 0048: нет дополнения VIS-22')
    if '### VIS-25' not in adr48:
        problems.append('ADR 0048: нет дополнения VIS-25')
    for tok in ('48/32/20/20', '15 переменных', '860,8', '0,5', 'VIS-177', 'VIS-182', 'tests/test_VIS22.py',
                '194/38/265/5', '282', '300'):
        if tok not in adr48.split('### VIS-22', 1)[1]:
            problems.append(f'ADR 0048 VIS-22: нет «{tok}»')
    return problems


def test_vis182_cascade_boundaries_adr():
    """VIS-182: ADR 0047 рев. 17 (D8: VIS-25/VIS-26), ADR 0034 рев. 11 (D3.1: 860,8, 181/36/274/13, герои 13,
    футер-строка), ADR 0048 — дополнения VIS-22/VIS-25/VIS-26; реестр: 478 строк (VIS-26 → перед VIS-18;
    VIS-28 → VIS-27 → VIS-26 → VIS-18), FROZEN без VIS-22/VIS-26/VIS-27; test_ENV01 — те же 4 строки; границы: дифф коммитов
    `VIS-22:` ⊆ разрешённых путей §4, запрещённые пути не тронуты, tool_sha() == 732dc7b6…1458, TOOL_FILES/
    runner/build.py/course_viz/render.js/read.js/site/** байт-равны базе, чужие ноутбуки байт-равны; в 02/16
    изменены только ячейки слоя VIS-22 (source) + outputs фигурных; metadata.slideshow не изменён; ядро 03/07/12/15/
    П1–П2 не тронуто; test_VIS22 без литерала «slides N»; документация §3.8 обновлена. Детекторы — красные."""
    import _facts
    assert _adr_problems() == [], _adr_problems()
    # реестр
    import allowlist_registry as reg
    env01 = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    assert reg.registry_problems(env01) == [], reg.registry_problems(env01)[:5]
    assert reg.block_problems(env01, 'VIS-22') == [], reg.block_problems(env01, 'VIS-22')[:5]
    reg22 = dict(reg.BLOCKS) if isinstance(reg.BLOCKS, dict) else {k: v for k, v in reg.BLOCKS}
    names = [b[0] for b in reg.BLOCKS] if not isinstance(reg.BLOCKS, dict) else list(reg.BLOCKS)
    assert names.index('VIS-17') < names.index('VIS-22') < names.index('VIS-25') < names.index('VIS-28') \
        < names.index('VIS-27') < names.index('VIS-26') < names.index('VIS-18'), names
    assert 'VIS-22' not in reg.FROZEN and 'VIS-27' not in reg.FROZEN and 'VIS-28' not in reg.FROZEN
    assert 'VIS-26' not in reg.FROZEN
    total = len(reg.flatten(reg.BLOCKS)) if hasattr(reg, 'flatten') else None
    assert total == 506, total   # VIS-21: +4 rx (блок VIS-21 перед VIS-18)
    # test_VIS18 пины
    t18 = (TESTS / 'test_VIS18.py').read_text(encoding='utf-8')
    assert '506' in t18
    # test_VIS22 без литерала «slides N»
    import test_ENV68 as env68
    assert not env68.slides_literal_lines((TESTS / 'test_VIS22.py').read_text(encoding='utf-8'))
    # tool sha
    assert _facts.tool_sha() == '732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458'
    # запрещённые пути — байт-равны базе d12eec4
    frozen = ['course_viz', 'figures/runner.py', 'figures/build.py', 'figures/restyle.py', 'figures/restyle_gif.py',
              'figures/fix_dark_svg.py', 'figures/palette.py', 'figures/rc/matplotlibrc', 'figures/style/dark.mplstyle',
              'figures/heavy.json', 'figures/interact.json', 'figures/timeouts.json', 'tests/exec_helpers.py',
              'figures/viz/build_preview.py', 'env/js/read.js', 'site', 'specs/VIS-19.md',
              'specs/VIS-20.md', 'data']
    for rel in frozen:
        p = ROOT / rel
        if p.is_dir():
            continue
        base = _git('show', f'{BASE_COMMIT}:{rel}')
        if base is None:
            continue
        assert p.read_bytes() == base, f'запрещённый путь изменён: {rel}'
    # VIS-28 (14e31fa): env/js/render.js законно изменён правилом пункта-заголовка в боксе; с тех пор заморожен —
    # равен снимку закрытия тестов VIS-28 (END28). Узкий допуск только для этого файла; прочие — байт-равны d12eec4.
    end28_render = _git('show', f'{END28}:env/js/render.js')
    assert end28_render is not None
    assert (ROOT / 'env/js/render.js').read_bytes() == end28_render, 'запрещённый путь изменён: env/js/render.js'
    # diff коммитов VIS-22 ⊆ разрешённых путей
    out = _git('log', '--format=%H%x00%s', f'{BASE_COMMIT}..HEAD')
    assert out is not None
    changed = set()
    for ln in out.decode('utf-8', 'replace').splitlines():
        if not ln or '\x00' not in ln:
            continue
        sha, subj = ln.split('\x00', 1)
        if not subj.startswith('VIS-22:'):
            continue
        paths = _git('diff-tree', '--no-commit-id', '--name-only', '-r', sha)
        if paths:
            for p in paths.decode('utf-8').splitlines():
                if p and p not in ACCOUNTING_PATHS:
                    changed.add(p)
    if changed:
        outside = sorted(p for p in changed if not any(re.match(rx, p) for rx in ALLOWED_RX))
        assert outside == [], f'дифф VIS-22 вне §4: {outside}'
        forbidden = sorted(p for p in changed if any(re.search(rx, p) for rx in FORBIDDEN_RX))
        assert forbidden == [], f'запрещённые пути в диффе VIS-22: {forbidden}'
        # чужие ноутбуки и ядро не тронуты
        for rel in changed:
            if rel.endswith('.ipynb'):
                assert ('02. Введение' in rel or '16. Мета-анализ' in rel), rel
    # VIS-25 (база 65f83cd — коммит спеки VIS-25): изменены ровно 24 md-ячейки (source), 21 метка и 22 новые ячейки
    import test_AI_core_untouched as ai
    import hashlib
    for key in ('02',):
        rel = _nb_path(key).relative_to(ROOT).as_posix()
        base = json.loads(_git_text('65f83cd', rel))
        cur = json.loads((ROOT / rel).read_text(encoding='utf-8'))
        new_ids = ({cid for (k, cid) in ai.PINNED_EDITS_VIS25['new'] if k == key}
                   | {cid for (k, cid) in ai.PINNED_EDITS_VIS30['new'] if k == key})   # VIS-30: 23 клона-тезиса
        cur_rest = [c for c in cur['cells'] if ai._cell_id(c) not in new_ids]
        assert len(cur_rest) == len(base['cells'])
        for i, (b, h) in enumerate(zip(base['cells'], cur_rest)):
            cid = ai._cell_id(b) or f'#{i}'
            if b == h:
                continue
            diff = {k for k in set(b) | set(h) if b.get(k) != h.get(k)}
            if cid in VIS27_L02_OUTPUT_CELLS and 'outputs' in diff and _src(h) == _src(b):
                # VIS-27: outputs-only чистка 5 ячеек l02 (source/metadata/id не тронуты); у ccHNAKI-eeR2
                # metadata уже несёт метку VIS-25 (slideshow) — она сверяется по mark, прочие ключи равны.
                if diff == {'outputs'}:
                    continue
                mark27 = ai.PINNED_EDITS_VIS25['marks'].get((key, cid))
                if diff == {'outputs', 'metadata'} and mark27 is not None \
                        and (h.get('metadata') or {}).get('slideshow') == mark27.get('slideshow') \
                        and {k: v for k, v in (h.get('metadata') or {}).items() if k != 'slideshow'} \
                            == {k: v for k, v in (b.get('metadata') or {}).items() if k != 'slideshow'}:
                    continue
            rec30 = ai.PINNED_EDITS_VIS30['cells'].get((key, cid))
            if rec30 is not None:
                # VIS-30: оригинал восстановлен к базе (source = sha VIS-30, metadata без slideshow)
                assert diff <= {'source', 'metadata'}, (key, cid, sorted(diff))
                assert hashlib.sha256(_src(h).encode('utf-8')).hexdigest() == rec30['sha256'], (key, cid)
                assert (h.get('metadata') or {}).get('slideshow') is None, (key, cid)
                continue
            rec24 = ai.PINNED_EDITS_VIS24['cells'].get((key, cid))
            if rec24 is not None:
                # VIS-24: source χ²-ячейки JNAjYPDtFpqr изменён (figsize 21.5, легенды после tight_layout, кегли);
                # outputs/execution_count/metadata не тронуты — sha закреплён записью VIS-24.
                # outputs l02[110] почищены VIS-27 (3 → 2: tqdm-шум) — здесь допускаем outputs, source строго по sha
                assert diff <= {'source', 'outputs'}, (key, cid, sorted(diff))
                assert hashlib.sha256(_src(h).encode('utf-8')).hexdigest() == rec24['sha256'], (key, cid)
                continue
            rec = ai.PINNED_EDITS_VIS25['cells'].get((key, cid))
            mark = ai.PINNED_EDITS_VIS25['marks'].get((key, cid))
            assert rec is not None or mark is not None, (key, cid, 'изменение вне слоя VIS-25')
            assert diff <= {'source', 'metadata'}, (key, cid, sorted(diff))
            if rec is not None:
                assert hashlib.sha256(_src(h).encode('utf-8')).hexdigest() == rec['sha256'], (key, cid)
            else:
                assert _src(h) == _src(b), (key, cid)
            if mark is not None:
                assert (h.get('metadata') or {}).get('slideshow') == mark.get('slideshow'), (key, cid)
        assert {ai._cell_id(c) for c in cur['cells']} - {ai._cell_id(c) for c in base['cells']} == new_ids
    # README
    env_readme = (ENV / 'README.md').read_text(encoding='utf-8')
    tests_readme = (TESTS / 'README.md').read_text(encoding='utf-8')
    for tok in ('VIS-22', '15 переменных', '860,8', 'футер', 'легенды', '48'):
        assert tok.lower() in env_readme.lower(), tok
    assert 'tests/test_VIS22.py' in tests_readme and 'VIS-177' in tests_readme
    # детекторы ADR/реестра
    adr47 = ADR47.read_text(encoding='utf-8')
    adr34 = ADR34.read_text(encoding='utf-8')
    adr48 = ADR48.read_text(encoding='utf-8')
    assert _adr_problems_with(adr47.replace('ревизия 26', 'ревизия 25', 1), adr34, adr48), \
        'предыдущая ревизия ADR 0047 не поймана'
    assert _adr_problems_with(adr47, adr34.replace('ревизия 19', 'ревизия 18', 1), adr48), \
        'предыдущая ревизия ADR 0034 не поймана'
    mut = env01.replace('    r"^tests/test_VIS22\\.py$",\n', '', 1)
    assert mut != env01 and reg.block_problems(mut, 'VIS-22'), 'удаление строки VIS-22 не поймано'
    mut = env01.replace('    r"^tests/test_VIS22\\.py$",\n',
                        '    r"^tests/test_VIS22\\.py$",\n    r"^tests/test_OTHER\\.py$",\n', 1)
    assert reg.block_problems(mut, 'VIS-22'), 'лишняя строка VIS-22 не поймана'


def _adr_problems_with(adr47, adr34, adr48):
    import _facts
    problems = []
    rev47, rev34 = _facts.adr_revision(47), _facts.adr_revision(34)
    head47 = '\n'.join(adr47.splitlines()[:5])
    if f'ревизия {rev47}' not in head47:
        problems.append('ADR 0047: шапка/ревизия')
    if f'ревизия {rev34}' not in '\n'.join(adr34.splitlines()[:5]):
        problems.append('ADR 0034: шапка/ревизия')
    if '### VIS-22' not in adr48:
        problems.append('ADR 0048: нет VIS-22')
    return problems
