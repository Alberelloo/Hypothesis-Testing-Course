"""VIS-01 — единый источник палитры: design/tokens.json → генераторы файлов-потребителей (ADR 0047, черновик).

Постановка — specs/VIS-01.md (бэклог VIS-01). Перенос, а не редизайн: три блока env/css/app.css, регион
env/js/plotly-theme.js, figures/style/{dark,light}.mplstyle, figures/palette.py и строка `@token` в
site/extra.css генерируются из design/tokens.json скриптом design/build_tokens.py; вид «Лектория», сайта
и фигур не меняется (проверка на базе dace30a).

Инварианты (specs/VIS-01.md, раздел «Инварианты для тестов»):

  VIS-1   исполняемость+структурный  сгенерированные части файлов байт-равны выводу генератора из tokens.json;
                                       `--check` через subprocess → rc=0; повторная запись в копии не меняет ни байта;
                                       детектор: `--bg` светлой темы в копии репозитория → rc=1, вывод называет
                                       `env/css/app.css` и `bg`.
  VIS-2   структурный                вне токенов нет литералов палитры в env/js/*.js, figures/*.py, figures/style/*,
                                       site/extra.css (литерал: #rgb/#rrggbb/#rrggbbaa, rgb(/rgba(, white|black);
                                       не считаются генерируемые файлы/регионы VIS-1 и закрытый список детекторов
                                       ахроматики данных); детектор: '#e8eaed' вне исключений → файл, строка, литерал.
  VIS-3   контентный                 палитра app.css (светлая, тёмная, дубль «как в системе») = фикстуре — разбору
                                       `git show dace30a:env/css/app.css`: 30/30/30 пар, 0 расхождений;
                                       themes.light/dark = фикстуре, themes.dark = дублю; palette.data — 4 цвета
                                       в коде ноутбуков (18/18/17/16 из 24).
  VIS-22  структурный+контентный     ADR 0047 — черновик: статус в первых 5 строках, заголовки D1–D7, оговорённые
                                       термины; числа с единицами (px, МБ, ч, %) — в абзаце со ссылкой-источником
                                       (reviews/, ADR, ENV-, VIS-) или словом «оценка».
  VIS-23  структурный+исполняемость  переклей манифестов законен: (а) tool_sha256 24 манифестов = хешу инструмента
                                       figures/build.py; (б) cache_key = _cache_key(nb, req, tool, docker_id) — без
                                       docker skip с причиной; (в) константы трёх модулей = токенам; (г) отчёт кодера
                                       содержит доказательство §Р.1: пары l06 до/после = числу записей манифеста,
                                       «расхождений: 0».
  VIS-24  структурный                `git diff --name-only dace30a` ⊆ «Разрешённые пути» спеки; в диффе нет ноутбуков,
                                       site/build_site.py, env/build.py, figures/runner.py, figures/rc/*,
                                       env/css/html-output.css и файлов фигур figures/<slug>/*.{svg,png,gif}.
"""
import ast
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from exec_helpers import ROOT

BASE = 'dace30a'
COURSE = ROOT / '1. Дизайн и анализ экспериментов'
TOKENS = ROOT / 'design' / 'tokens.json'
GEN = ROOT / 'design' / 'build_tokens.py'
APP_CSS = 'env/css/app.css'
PLOTLY_JS = 'env/js/plotly-theme.js'
EXTRA_CSS = 'site/extra.css'
MPL_DARK, MPL_LIGHT = 'figures/style/dark.mplstyle', 'figures/style/light.mplstyle'
PALETTE_PY = 'figures/palette.py'
GENERATED = (APP_CSS, PLOTLY_JS, MPL_DARK, MPL_LIGHT, PALETTE_PY, EXTRA_CSS)   # файлы, которые пишет генератор
GENERIC = {PALETTE_PY, MPL_DARK, MPL_LIGHT}                                     # целиком вывод генератора
FIXTURE = ROOT / 'tests' / 'fixtures' / 'vis-01-app-css-baseline.json'
ADR = ROOT / 'docs' / 'decisions' / '0047-visual-language.md'
REPORT = ROOT / 'reports' / 'coder-VIS-01.md'
MANIFESTS = sorted(ROOT.glob('figures/*/manifest.json'))
SLUGS = 24
PALETTE_DATA_COUNTS = {'h0': 18, 'h1': 18, 'target': 17, 'neutral': 16}      # ноутбуков из 24 с цветом в коде

# «Разрешённые пути изменений» specs/VIS-01.md (§Границы) — тело VIS-24.
ALLOWED_RX = [
    r'^design/tokens\.json$', r'^design/build_tokens\.py$', r'^env/css/app\.css$', r'^env/js/plotly-theme\.js$',
    r'^site/extra\.css$', r'^figures/style/dark\.mplstyle$', r'^figures/style/light\.mplstyle$',
    r'^figures/palette\.py$', r'^figures/restyle\.py$', r'^figures/fix_dark_svg\.py$', r'^figures/restyle_gif\.py$',
    r'^figures/build\.py$', r'^figures/(l\d\d|p\d)/manifest\.json$', r'^docs/decisions/0047-.*\.md$',
    r'^specs/VIS-01\.md$', r'^tests/test_VIS01\.py$', r'^tests/fixtures/vis-01-.*\.json$', r'^tests/test_ENV01\.py$',
    r'^tests/README\.md$', r'^reports/(coder|tester|reviewer)-VIS-01\.md$', r'^reports/cycles/VIS-01-.*\.json$',
]
FORBIDDEN_RX = [
    r'\.ipynb$', r'^site/build_site\.py$', r'^env/build\.py$', r'^figures/runner\.py$', r'^figures/rc/',
    r'^env/css/html-output\.css$', r'^figures/[^/]+/.*\.(svg|png|gif)$',
]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _git(*args):
    """stdout команды git (байты) или None, если git/объект недоступны."""
    try:
        r = subprocess.run(['git', *args], cwd=ROOT, capture_output=True)
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


def _generator():
    return _load('build_tokens_vis01', GEN)


def _copy_repo(tmp_path):
    """Копия репозитория в том объёме, который нужен генератору (скрипт, токены, шесть файлов-потребителей)."""
    repo = tmp_path / 'repo'
    for rel in ('design/build_tokens.py', 'design/tokens.json', *GENERATED):
        dst = repo / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, dst)
    return repo


def _run_check(repo):
    env = {**__import__('os').environ, 'PYTHONUTF8': '1'}
    return subprocess.run([sys.executable, str(repo / 'design' / 'build_tokens.py'), '--check'],
                          cwd=repo, capture_output=True, text=True, encoding='utf-8', env=env)


# ---------------------------------------------------------------- VIS-1: генератор = файлы

def test_inv_1_vis1_generated_parts_equal_generator_output():
    """VIS-1: каждый файл-потребитель байт-в-байт равен выводу design/build_tokens.py из design/tokens.json."""
    gen, tokens = _generator(), json.loads(TOKENS.read_text(encoding='utf-8'))
    rendered = gen.render_all(tokens, ROOT)
    assert set(rendered) == set(GENERATED), sorted(rendered)
    for rel, want in rendered.items():
        assert (ROOT / rel).read_bytes() == want.encode('utf-8'), rel
    # три блока палитры по отдельности: значения — из tokens.json, прочие строки не тронуты
    blocks = gen.parse_palette_blocks((ROOT / APP_CSS).read_text(encoding='utf-8'))
    for block, pairs in blocks.items():
        theme = tokens['themes'][tokens['system'] if block == 'system' else block]
        assert pairs == [[name, theme[name]] for name in theme], block


def test_inv_1_vis1_check_subprocess_rc0():
    """VIS-1: `python design/build_tokens.py --check` → rc=0."""
    r = subprocess.run([sys.executable, str(GEN), '--check'], cwd=ROOT, capture_output=True, text=True,
                       encoding='utf-8')
    assert r.returncode == 0, r.stdout + r.stderr
    assert 'OK' in r.stdout, r.stdout


def test_inv_1_vis1_rerun_is_idempotent_in_copy(tmp_path):
    """VIS-1: повторная запись генератора не меняет ни байта (в копии репозитория)."""
    repo = _copy_repo(tmp_path)
    script = repo / 'design' / 'build_tokens.py'
    digest = lambda: [hashlib.sha256((repo / rel).read_bytes()).hexdigest() for rel in GENERATED]   # noqa: E731
    before = digest()
    for _ in range(2):
        r = subprocess.run([sys.executable, str(script)], cwd=repo, capture_output=True, text=True, encoding='utf-8')
        assert r.returncode == 0, r.stderr
    assert digest() == before


def test_inv_1_vis1_detector_changed_light_bg_fails_check(tmp_path):
    """VIS-1, детектор: в копии `--bg` светлой темы ≠ токену → --check rc=1, вывод называет env/css/app.css и bg."""
    repo = _copy_repo(tmp_path)
    css = repo / APP_CSS
    text = css.read_text(encoding='utf-8')
    old, new = '  --bg: #ffffff;', '  --bg: #fffffe;'
    assert text.count(old) == 1
    css.write_text(text.replace(old, new), encoding='utf-8')
    r = _run_check(repo)
    assert r.returncode == 1, r.stdout + r.stderr
    assert 'env/css/app.css' in r.stdout and 'bg' in r.stdout, r.stdout
    assert 'fffffe' in r.stdout and 'ffffff' in r.stdout, r.stdout


# ---------------------------------------------------------------- VIS-2: литералы вне токенов

COLOR_RX = re.compile(r'#[0-9a-fA-F]{3,8}\b|rgba?\(|\b(?:white|black)\b')
REGION_BEGIN, REGION_END = '// @tokens:begin', '// @tokens:end'


def _py_literals(rel, text):
    """[(номер строки, литерал)] — строковые константы-цвета вне docstring; закрытый список исключений —
    детекторы ахроматики данных (specs/VIS-01.md, VIS-2)."""
    tree = ast.parse(text)
    docs = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) \
                    and isinstance(first.value.value, str):
                docs.add(id(first.value))
    hits, stack = [], []

    def visit(node):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            stack.append(node.name)
        if isinstance(node, ast.Assign) and rel == 'figures/fix_dark_svg.py' \
                and any(isinstance(t, ast.Name) and t.id == '_NAMED' for t in node.targets):
            return                                            # таблица имён SVG — детектор, не палитра
        if isinstance(node, ast.Constant) and id(node) not in docs and isinstance(node.value, str):
            m = COLOR_RX.search(node.value)
            if m:
                fn = stack[-1] if stack else ''
                achromatic = (rel == 'figures/restyle.py' and node.value == 'black'
                              and fn in ('_is_black', '_recolor_black_edges')) or \
                             (rel == 'figures/fix_dark_svg.py' and node.value == '#000000' and fn == 'is_role_dark')
                if not achromatic:
                    hits.append((node.lineno, m.group(0)))
        for child in ast.iter_child_nodes(node):
            visit(child)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            stack.pop()

    visit(tree)
    return hits


def _text_literals(rel, text, comment_rx):
    """[(номер строки, литерал)] — regex по тексту без комментариев; регион @tokens plotly-theme.js исключён."""
    if rel == PLOTLY_JS:
        head, rest = text.split(REGION_BEGIN, 1)
        region, tail = rest.split(REGION_END, 1)
        text = head + '\n' * region.count('\n') + tail                 # номера строк сохраняются
    managed = ['@token' in line for line in text.split('\n')]          # до снятия комментариев
    text = comment_rx.sub(lambda m: '\n' * m.group(0).count('\n'), text)
    hits = []
    for n, line in enumerate(text.split('\n'), 1):
        if rel == EXTRA_CSS and managed[n - 1]:
            continue                                               # значение строки — вывод генератора (VIS-1)
        if rel == PLOTLY_JS and ('BLACKS' in line or 'WHITES' in line):
            continue                                               # детекторы ахроматики данных
        for m in COLOR_RX.finditer(line):
            if rel == PLOTLY_JS and line[max(0, m.start() - 1):m.end() + 1] == "'rgba(0,0,0,0)'":
                continue
            hits.append((n, m.group(0)))
    return hits


def scan_color_literals(files):
    """[(файл, строка, литерал)] — литералы палитры вне токенов; files — [(относительный путь, текст)]."""
    out = []
    for rel, text in sorted(files):
        if rel in GENERIC:
            continue                                               # целиком вывод генератора (VIS-1)
        if rel.endswith('.py'):
            hits = _py_literals(rel, text)
        elif rel.endswith('.js'):
            hits = _text_literals(rel, text, re.compile(r'/\*.*?\*/|//[^\n]*', re.S))
        else:
            hits = _text_literals(rel, text, re.compile(r'/\*.*?\*/', re.S))
        out += [(rel, n, lit) for n, lit in hits]
    return out


def _scope():
    files = []
    for pattern in ('env/js/*.js', 'figures/*.py', 'figures/style/*'):
        files += [(p.relative_to(ROOT).as_posix(), p.read_text(encoding='utf-8')) for p in sorted(ROOT.glob(pattern))]
    files.append((EXTRA_CSS, (ROOT / EXTRA_CSS).read_text(encoding='utf-8')))
    return files


def test_inv_2_vis2_no_palette_literals_outside_tokens():
    """VIS-2: в env/js/*.js, figures/*.py, figures/style/*, site/extra.css вне генерируемого и исключений
    нет литералов палитры."""
    files = _scope()
    assert {rel for rel, _ in files} >= {PLOTLY_JS, 'figures/restyle.py', 'figures/fix_dark_svg.py',
                                         'figures/restyle_gif.py', 'figures/runner.py', 'figures/build.py',
                                         MPL_DARK, MPL_LIGHT, EXTRA_CSS}
    assert scan_color_literals(files) == []


def test_inv_2_vis2_detector_reports_file_line_literal():
    """VIS-2, детектор: '#e8eaed' вне исключений → нарушение называет файл, строку и литерал (Python и JS)."""
    py = scan_color_literals([('figures/synthetic.py', 'X = 1\nY = "#e8eaed"\n')])
    assert py == [('figures/synthetic.py', 2, '#e8eaed')], py
    js = scan_color_literals([('env/js/synthetic.js', "const c = '#e8eaed'; // #123456\n")])
    assert js == [('env/js/synthetic.js', 1, '#e8eaed')], js
    # docstring и разрешённые детекторы ахроматики (black в _is_black, #000000 в is_role_dark) — не нарушение
    ok = scan_color_literals([
        ('figures/restyle.py', '"""#e8eaed"""\ndef _is_black(color):\n    return _near(color, "black")\n'),
        ('figures/fix_dark_svg.py', 'def is_role_dark(c):\n    return _near(c, "#000000")\n'),
    ])
    assert ok == [], ok
    # тот же black в другой функции — нарушение
    bad = scan_color_literals([('figures/restyle.py', 'def paint(c):\n    return _rgb("black")\n')])
    assert bad == [('figures/restyle.py', 2, 'black')], bad


# ---------------------------------------------------------------- VIS-3: палитра сохранена

def _fixture():
    return json.loads(FIXTURE.read_text(encoding='utf-8'))


def test_inv_3_vis3_fixture_equals_base_parse():
    """VIS-3: фикстура = разбору `git show dace30a:env/css/app.css` (30/30/30 пар)."""
    raw = _git('show', f'{BASE}:env/css/app.css')
    if raw is None:
        pytest.skip(f'нет объекта git {BASE}:env/css/app.css (сравнить фикстуру с базей нельзя)')
    blocks = _generator().parse_palette_blocks(raw.decode('utf-8'))
    fx = _fixture()
    assert fx['base'] == BASE and fx['source'] == APP_CSS
    assert {b: [list(p) for p in v] for b, v in blocks.items()} == fx['blocks']
    assert [len(fx['blocks'][b]) for b in ('light', 'dark', 'system')] == [30, 30, 30]


def test_inv_3_vis3_app_css_palette_unchanged():
    """VIS-3: текущий app.css — те же 30/30/30 пар (имя, значение), 0 расхождений с базой dace30a."""
    blocks = _generator().parse_palette_blocks((ROOT / APP_CSS).read_text(encoding='utf-8'))
    fx = _fixture()['blocks']
    assert list(blocks) == ['light', 'dark', 'system']
    for block in blocks:
        assert blocks[block] == fx[block], block
        assert len(blocks[block]) == 30, block
    assert blocks['system'] == blocks['dark'], 'дубль «как в системе» ≠ тёмной теме'


def test_inv_3_vis3_tokens_equal_fixture():
    """VIS-3: themes.light/dark = фикстуре (в порядке имён), themes.dark = дублю; system = dark."""
    tokens = json.loads(TOKENS.read_text(encoding='utf-8'))
    fx = _fixture()['blocks']
    assert [list(kv) for kv in tokens['themes']['light'].items()] == fx['light']
    assert [list(kv) for kv in tokens['themes']['dark'].items()] == fx['dark']
    assert [list(kv) for kv in tokens['themes']['dark'].items()] == fx['system']
    assert tokens['system'] == 'dark' and tokens['version'] == 1
    assert list(tokens) == ['version', 'themes', 'color-scheme', 'system', 'figure', 'palette', 'roles']


def _code(nb):
    return '\n'.join(''.join(c['source']) if isinstance(c.get('source'), list) else (c.get('source') or '')
                     for c in nb['cells'] if c.get('cell_type') == 'code')


def test_inv_3_vis3_transfer_is_byte_exact_vs_base():
    """VIS-3 (перенос, не редизайн): app.css начиная с `:root,` байт-равен dace30a; plotly-theme.js вне региона
    @tokens (и сам регион) байт-равен dace30a (строки 5–53); dark.mplstyle байт-равен dace30a; figures/build.py
    отличается от dace30a только добавлением figures/palette.py в TOOL_FILES; light.mplstyle — 7 значений
    sns.axes_style("whitegrid") (seaborn 0.13.2 закреплён; без seaborn — skip с причиной)."""
    base = {rel: _git('show', f'{BASE}:{rel}') for rel in (APP_CSS, PLOTLY_JS, MPL_DARK, 'figures/build.py')}
    if any(v is None for v in base.values()):
        pytest.skip(f'нет объектов git {BASE} (сравнить с базей нельзя)')
    # app.css: шапка-комментарий может быть переписана, всё начиная с `:root,` — байт-в-байт
    cur, old = (ROOT / APP_CSS).read_bytes(), base[APP_CSS]
    assert cur[cur.index(b':root,'):] == old[old.index(b':root,'):]
    # plotly-theme.js: голова, регион и хвост — как в базе
    cur_js = (ROOT / PLOTLY_JS).read_bytes().decode('utf-8')
    old_lines = base[PLOTLY_JS].decode('utf-8').splitlines(keepends=True)
    head, rest = cur_js.split(REGION_BEGIN + '\n', 1)
    region, tail = rest.split(REGION_END + '\n', 1)
    assert head == ''.join(old_lines[:4]) and region == ''.join(old_lines[4:53]), 'регион @tokens ≠ строк 5–53 базы'
    assert tail == ''.join(old_lines[53:]), 'хвост plotly-theme.js ≠ базе'
    # dark.mplstyle — целиком как в базе
    assert (ROOT / MPL_DARK).read_bytes() == base[MPL_DARK]
    # build.py — единственное изменение: строка figures/palette.py в TOOL_FILES
    import difflib
    new_lines = (ROOT / 'figures' / 'build.py').read_bytes().decode('utf-8').splitlines(keepends=True)
    old_src = base['figures/build.py'].decode('utf-8')
    ops = [op for op in difflib.SequenceMatcher(None, old_src.splitlines(keepends=True), new_lines).get_opcodes()
           if op[0] != 'equal']
    assert len(ops) == 1 and ops[0][0] == 'insert', ops
    added = new_lines[ops[0][3]:ops[0][4]]
    assert len(added) == 1 and "'figures/palette.py'" in added[0], added
    # light.mplstyle = seaborn whitegrid (критерий 3 спеки)
    sns = pytest.importorskip('seaborn', reason='в окружении нет seaborn (пины tests/requirements-tests.txt: seaborn 0.13.2)')
    style = dict(line.split(':', 1) for line in (ROOT / MPL_LIGHT).read_text(encoding='utf-8').splitlines()
                 if line and not line.startswith('#'))
    style = {k.strip(): v.strip().strip('"') for k, v in style.items()}
    keys = ('text.color', 'axes.edgecolor', 'xtick.color', 'ytick.color', 'grid.color', 'figure.facecolor',
            'axes.facecolor')
    assert tuple(style) == keys, tuple(style)
    want, to_hex = sns.axes_style('whitegrid'), __import__('matplotlib.colors', fromlist=['to_hex']).to_hex
    assert {k: to_hex(style[k]) for k in keys} == {k: to_hex(want[k]) for k in keys}, style


def test_inv_3_vis3_palette_data_in_notebooks():
    """VIS-3: palette.data — 4 цвета в коде ноутбуков корпуса: 18/18/17/16 из 24 (вывод скрипта спеки)."""
    nbs = sorted(COURSE.glob('*/*.ipynb'))
    assert len(nbs) == 24, len(nbs)
    texts = [_code(json.loads(p.read_text(encoding='utf-8'))) for p in nbs]
    data = json.loads(TOKENS.read_text(encoding='utf-8'))['palette']['data']
    assert list(data) == list(PALETTE_DATA_COUNTS)
    for name, color in data.items():
        n = sum(color.lower() in t.lower() for t in texts)
        assert n == PALETTE_DATA_COUNTS[name], (name, color, n)


# ---------------------------------------------------------------- VIS-22: ADR 0047 — черновик

def test_inv_4_vis22_adr_is_draft_with_decisions():
    """VIS-22: ADR 0047 — черновик (статус в первых 5 строках), заголовки D1–D7, оговорённые термины."""
    text = ADR.read_text(encoding='utf-8')
    head = '\n'.join(text.split('\n')[:5])
    assert 'черновик' in head.lower() and re.search(r'утвержд', head.lower()), head
    for n in range(1, 8):
        assert re.search(rf'^#{{1,6}} .*D{n}\b', text, re.M), f'нет заголовка D{n}'
    for term in ('tokens.json', 'Inter', 'JetBrains Mono', 'OFL', 'системн', '1×3', '1×2', 'квадрат', 'H0', 'H1',
                 'порог', 'цель', 'плохо', 'SVG', 'кадры', 'plotly', 'iframe', 'ENV-58', 'ENV-20', '2026-12-17',
                 'VIS-02b', 'VIS-06', 'VIS-08', 'Открытые вопросы'):
        assert term in text, f'в ADR 0047 нет «{term}»'
    for section in ('Контекст', 'Решение', 'Альтернативы', 'Последствия', 'Инварианты', 'Риски',
                    'Что НЕ решается', 'История ревизий'):
        assert re.search(rf'^#{{1,6}} .*{re.escape(section)}', text, re.M), section


def test_inv_4_vis22_numbers_with_units_have_source():
    """VIS-22: абзац ADR с числом в единицах (px, МБ, ч, %) содержит ссылку-источник (reviews/, ADR, ENV-, VIS-)
    или слово «оценка»."""
    text = ADR.read_text(encoding='utf-8')
    number = re.compile(r'\d\s*(?:px|МБ|ч\b|%)')
    source = re.compile(r'reviews/|ADR|ENV-|VIS-|оценка', re.I)
    bad = [p.strip()[:120] for p in re.split(r'\n\s*\n', text) if number.search(p) and not source.search(p)]
    assert bad == [], bad


# ---------------------------------------------------------------- VIS-23: переклей манифестов законен

def _manifests():
    assert len(MANIFESTS) == SLUGS, len(MANIFESTS)
    return [(p, json.loads(p.read_text(encoding='utf-8'))) for p in MANIFESTS]


def test_inv_5_vis23a_manifest_tool_sha():
    """VIS-23(а): manifest.tool_sha256 == figures/build.py::_env_hashes(занятие)[2] для всех 24 слогов."""
    build = _load('figures_build_vis01', ROOT / 'figures' / 'build.py')
    stale = [m['slug'] for _, m in _manifests()
             if m.get('tool_sha256') != build._env_hashes(build._find_lesson(m['slug']))[2]]
    assert stale == [], f'манифесты не переклеены к текущему инструменту: {stale} (ждёт прогона l06, §Р.1)'


def test_inv_5_vis23b_cache_key():
    """VIS-23(б): cache_key == _cache_key(nb, req, tool, docker_id); docker_image_id манифеста = образу; без docker — skip."""
    build = _load('figures_build_vis01', ROOT / 'figures' / 'build.py')
    try:
        docker_id = build._docker_id()
    except SystemExit as e:
        pytest.skip(f'docker недоступен: {e}')
    bad = [m['slug'] for _, m in _manifests()
           if m.get('docker_image_id') != docker_id
           or m.get('cache_key') != build._cache_key(m['notebook_sha256'], m['requirements_sha256'],
                                                     m['tool_sha256'], docker_id)]
    assert bad == [], bad


def test_inv_5_vis23c_constants_equal_tokens():
    """VIS-23(в): константы restyle/fix_dark_svg/restyle_gif = themes.dark.* и figure.light.text (без литералов)."""
    dark = json.loads(TOKENS.read_text(encoding='utf-8'))['themes']['dark']
    light = json.loads(TOKENS.read_text(encoding='utf-8'))['figure']['light']
    restyle = _load('restyle_vis01', ROOT / 'figures' / 'restyle.py')
    fix = _load('fix_dark_svg_vis01', ROOT / 'figures' / 'fix_dark_svg.py')
    gif = _load('restyle_gif_vis01', ROOT / 'figures' / 'restyle_gif.py')
    assert (restyle.DARK_TEXT, restyle.DARK_MUTED, restyle.DARK_BORDER, restyle.DARK_PLATE) == \
        (dark['text'], dark['muted'], dark['border'], dark['bg-soft'])
    assert (fix.DARK_TEXT, fix.DARK_PLATE, fix.THEME_TEXT) == (dark['text'], dark['bg-soft'], light['text'])
    assert list(fix.LIGHT_FILLS) == light['plate-fills']
    assert (gif.DARK_TEXT, gif.DARK_BG) == (dark['text'], dark['bg'])


def test_inv_5_vis23d_report_has_l06_proof():
    """VIS-23(г): reports/coder-VIS-01.md содержит доказательство §Р.1 — пары l06 до/после = числу записей
    манифеста l06, «расхождений: 0»."""
    l06 = json.loads((ROOT / 'figures' / 'l06' / 'manifest.json').read_text(encoding='utf-8'))
    if not REPORT.is_file():
        pytest.fail(f'нет отчёта {REPORT.relative_to(ROOT).as_posix()}')
    m = re.search(r'^l06: пар до/после: (\d+)/(\d+); расхождений: 0\s*$', REPORT.read_text(encoding='utf-8'), re.M)
    if m is None:
        pytest.fail('в reports/coder-VIS-01.md нет доказательства §Р.1 (прогон l06 в docker, «расхождений: 0»)')
    assert (int(m.group(1)), int(m.group(2))) == (len(l06['figures']), len(l06['figures']))


# ---------------------------------------------------------------- VIS-24: границы задачи

def test_inv_6_vis24_diff_within_allowed_paths():
    """VIS-24: изменённые с dace30a пути ⊆ «Разрешённые пути»; нет ноутбуков, build_site.py, runner.py,
    figures/rc/*, html-output.css и файлов фигур."""
    names = _git('diff', '--name-only', BASE)
    if names is None:
        pytest.skip(f'нет git-объекта {BASE} (база задачи)')
    changed = [n for n in names.decode('utf-8').splitlines() if n]
    outside = [n for n in changed if not any(re.match(rx, n) for rx in ALLOWED_RX)]
    assert outside == [], f'вне разрешённых путей: {outside}'
    forbidden = [n for n in changed if any(re.search(rx, n) for rx in FORBIDDEN_RX)]
    assert forbidden == [], forbidden
