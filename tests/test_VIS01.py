"""VIS-01 — единый источник палитры: design/tokens.json → генераторы файлов-потребителей (ADR 0047, принято — ревизия 13).

Постановка — specs/VIS-01.md (бэклог VIS-01; круг 2 — границы по решению формана, коммит 08d3469). Перенос, а не
редизайн: три блока env/css/app.css, регион env/js/plotly-theme.js, figures/style/{dark,light}.mplstyle,
figures/palette.py и строка `@token` в site/extra.css генерируются из design/tokens.json скриптом
design/build_tokens.py; вид «Лектория», сайта и фигур не меняется (база содержимого dace30a). Файлы хеша
инструмента (figures/restyle.py, figures/restyle_gif.py, figures/build.py) и 24 манифеста VIS-01 не трогает —
база границ cb98712; перевод restyle* на palette.py, TOOL_FILES += palette.py и переклей манифестов — VIS-02b.

Инварианты (specs/VIS-01.md, раздел «Инварианты для тестов»):

  VIS-1   исполняемость+структурный  сгенерированные части файлов байт-равны выводу генератора из tokens.json;
                                        `--check` через subprocess → rc=0; повторная запись в копии не меняет ни байта;
                                        детектор: `--bg` светлой темы в копии репозитория → rc=1, вывод называет
                                        `env/css/app.css` и `bg`; мутант значения в каждом из шести файлов → rc=1,
                                        вывод называет файл и строку.
  VIS-2   структурный                вне токенов нет литералов палитры в env/js/*.js, figures/*.py, figures/style/*,
                                        site/extra.css (литерал: #rgb/#rrggbb/#rrggbbaa, rgb(/rgba(, white|black);
                                        не считаются генерируемые файлы/регионы VIS-1 и детекторы ахроматики данных);
                                        VIS-02b: список исключений пуст (restyle.py/restyle_gif.py переведены на
                                        palette.py), множество файлов с литералами обязано быть пустым. Детекторы:
                                        '#e8eaed' вне токенов (синтетика и копия всего корпуса) → файл, строка,
                                        литерал; любой файл-исключение (с литералами или без) → нарушение; "black"
                                        в детекторах ахроматики restyle.py (_is_black, _recolor_black_edges) —
                                        не литерал, в другой функции — литерал.
  VIS-3   контентный                 палитра app.css (светлая, тёмная, дубль «как в системе»): 30/30/30 пар,
                                        28 цветовых пар каждого блока = базе `git show dace30a:env/css/app.css`,
                                        2 шрифтовые (`font`, `mono`) — новые (Inter / JetBrains Mono, VIS-02);
                                        themes.light/dark = фикстуре, themes.dark = дублю; palette.data — 4 цвета
                                        в коде ноутбуков (18/18/17/16 из 24).
  VIS-22  структурный+контентный     ADR 0047 — принято (ревизия 13): статус в первых 5 строках, заголовки D1–D8,
                                        оговорённые термины, альтернативы A/B с рекомендацией в D2; числа с единицами (px, МБ,
                                        ч, %) — в абзаце со ссылкой-источником (reviews/, ADR №, ENV-№, VIS-№) или
                                        словом «оценка».
  VIS-23  структурный+контентный     (а) 24 манифеста свежие: tool_sha256 = _env_hashes(занятие)[2] (с palette.py
                                        в TOOL_FILES), notebook_sha256 = sha256(ноутбука), requirements_sha256 =
                                        sha256(requirements-tests.txt); (б) figures/palette.py в build.TOOL_FILES;
                                        (в) константы fix_dark_svg = токенам; (г) в диффе cb98712..VIS01_END нет
                                        манифестов, restyle*.py, build.py; (д) отчёт кодера: переклей, перевод
                                        restyle*, TOOL_FILES — VIS-02b. Детекторы (а), (б), (г). Ре-бейзлайн (а)/(б)
                                        — VIS-02b (в VIS-01 манифесты были байт-равны cb98712, build.py не тронут).
  VIS-24  структурный                `git diff --name-only cb98712..VIS01_END` ⊆ «Разрешённые пути» спеки; в диффе нет путей
                                        из «Не входит» (ноутбуки, файлы хеша инструмента, манифесты, файлы фигур,
                                        test_ENV46.py, build_site.py, runner.py, rc/*, html-output.css …).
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

BASE = 'dace30a'          # база содержимого (перенос без редизайна): app.css, plotly-theme.js, dark.mplstyle
BOUNDARY = 'cb98712'      # база границ (= dace30a + ENV-67 «Источники»): дифф задачи, файлы хеша инструмента, манифесты
VIS01_END = '31027a8'     # закрывающий коммит задачи «VIS-01: ревью PASS (круг 3)…»: дифф границ — BOUNDARY..VIS01_END.
                          # HEAD двигается следующими задачами (ENV-68 правит tests/test_B05.py, test_Q29.py …) — на вердикт
                          # VIS-23(г)/VIS-24 не влияет: их дифф заморожен закрывающим коммитом.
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
# VIS-2: закрытый список исключений-файлов; VIS-02b перевёл restyle*.py на figures/palette.py — список пуст.
VIS2_FILE_EXCEPTIONS = frozenset()
# VIS-02 (типографика A, ADR 0047 D2): новые значения двух шрифтовых пар --font/--mono; 28 цветовых пар = базе dace30a.
FONT_STACK = '"Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif'
MONO_STACK = '"JetBrains Mono", ui-monospace, SFMono-Regular, "Cascadia Mono", "Segoe UI Mono", Consolas, monospace'
FONT_PAIR_VALUES = {'font': FONT_STACK, 'mono': MONO_STACK}

# «Разрешённые пути изменений» specs/VIS-01.md (§Границы) — тело VIS-24. IMPROVEMENT-BACKLOG.md и docs/PROGRESS.md —
# только форман (учётные файлы DoD; коммит 08d3469; поправка круга 2 — 2026-12-18).
ALLOWED_RX = [
    r'^design/tokens\.json$', r'^design/build_tokens\.py$', r'^env/css/app\.css$', r'^env/js/plotly-theme\.js$',
    r'^site/extra\.css$', r'^figures/style/dark\.mplstyle$', r'^figures/style/light\.mplstyle$',
    r'^figures/palette\.py$', r'^figures/fix_dark_svg\.py$', r'^docs/decisions/0047-.*\.md$',
    r'^specs/VIS-01\.md$', r'^tests/test_VIS01\.py$', r'^tests/fixtures/vis-01-.*\.json$',
    r'^tests/test_ENV01\.py$', r'^tests/README\.md$', r'^reports/(coder|tester|reviewer)-VIS-01\.md$',
    r'^reports/cycles/VIS-01-.*\.json$', r'^IMPROVEMENT-BACKLOG\.md$', r'^docs/PROGRESS\.md$',
]
# «Не входит» specs/VIS-01.md (§Границы): любой путь из диффа здесь — нарушение VIS-24.
FORBIDDEN_RX = [
    r'\.ipynb$',                                                   # ноутбуки (в т.ч. ядра 03/07/12/15, П1–П4)
    r'^site/build_site\.py$', r'^env/build\.py$', r'^env/[^/]+\.html$', r'^env/vendor/',
    r'^env/css/(?!app\.css$)', r'^env/js/(?!plotly-theme\.js$)',  # html-output.css; env/js/* кроме plotly-theme.js
    r'^figures/runner\.py$', r'^figures/rc/', r'^figures/(heavy|interact|timeouts)\.json$',
    r'^tests/exec_helpers\.py$',                                   # остальное из TOOL_FILES
    r'^figures/build\.py$', r'^figures/restyle[^/]*\.py$',       # файлы хеша инструмента: перевод — VIS-02b
    r'^figures/[^/]+/manifest\.json$', r'^figures/[^/]+/(numbers\.md|run-outputs\.json)$',
    r'^figures/[^/]+/.*\.(svg|png|gif)$',                         # манифесты и файлы фигур (ENV-1)
    r'^tests/test_ENV46\.py$',                                     # читает DARK_* через ast.literal_eval — без правок
    r'^docs/decisions/(?!0047-)',                                  # ADR 0001…0046 не переписываются
]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _git(*args, cwd=ROOT):
    """stdout команды git (байты) или None, если git/объект недоступны; cwd — каталог репозитория (по умолчанию ROOT;
    синтетические истории детекторов границ — во временном каталоге)."""
    try:
        r = subprocess.run(['git', *args], cwd=cwd, capture_output=True)
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


def _changed_paths(base, end, cwd=ROOT):
    """Пути `git diff --name-only <base> <end>` — замороженный дифф задачи (BOUNDARY..VIS01_END), а не HEAD: коммиты
    следующих задач в него не входят. Без git-объектов — skip с причиной."""
    names = _git('diff', '--name-only', base, end, cwd=cwd)
    if names is None:
        pytest.skip(f'нет git-объектов {base}..{end} (границы диффа задачи)')
    return [n for n in names.decode('utf-8').splitlines() if n]


def _synthetic_repo(tmp_path, commits):
    """Синтетическая история для детекторов границ (во временном каталоге): commits — [(сообщение, [пути])], каждый
    коммит пишет в каждый путь строку «сообщение». Возвращает (каталог репозитория, [sha коммитов] в порядке создания);
    без git в окружении — skip с причиной, коммит не удался — fail (детектор не должен молча проходить)."""
    repo = tmp_path / 'repo'
    repo.mkdir(parents=True)
    if _git('init', '-q', cwd=repo) is None:
        pytest.skip('в окружении нет git: синтетическая история для детектора невозможна')
    shas = []
    for msg, rels in commits:
        for rel in rels:
            p = repo / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(msg + '\n', encoding='utf-8')
        added = _git('add', '-A', cwd=repo) is not None
        committed = added and _git('-c', 'user.name=vis01', '-c', 'user.email=vis01@example.com',
                                   'commit', '-q', '-m', msg, cwd=repo) is not None
        head = _git('rev-parse', 'HEAD', cwd=repo) if committed else None
        sha = head.decode('ascii').strip() if head else None
        assert sha and sha not in shas, f'синтетический коммит «{msg}» не создан'
        shas.append(sha)
    return repo, shas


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


def _copy_tool_tree(tmp_path):
    """Копия figures/build.py с деревом TOOL_FILES во временном каталоге (детектор VIS-23а): ROOT копии —
    временный каталог, ноутбук занятия — пустой JSON (в хеш инструмента [2] не входит)."""
    real = _load('figures_build_vis01', ROOT / 'figures' / 'build.py')
    repo = tmp_path / 'repo'
    for rel in ('figures/build.py', *real.TOOL_FILES, 'tests/requirements-tests.txt'):
        dst = repo / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, dst)
    lesson = repo / real.COURSE / '06. Копия'
    lesson.mkdir(parents=True)
    (lesson / 'lecture.ipynb').write_bytes(b'{}')
    return _load('figures_build_vis01_copy', repo / 'figures' / 'build.py'), lesson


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


HEX6 = re.compile(r'#[0-9a-fA-F]{6}\b')
CSS_DECL = re.compile(r'^[ \t]*--[A-Za-z0-9-]+\s*:')


def _controlled_hex(rel, text, gen):
    """(номер строки, hex-литерал) — первое значение-цвет, контролируемое генератором в файле rel: app.css —
    объявление `--имя: …;` внутри трёх блоков палитры (остальное — VIS-3); plotly-theme.js — регион @tokens;
    extra.css — строка @token; dark/light.mplstyle и palette.py — целиком (строка без комментария `#`)."""
    lines = text.splitlines()
    selectors = {s for s, _ in gen.PALETTE_SELECTORS}
    begin = end = None
    if rel == PLOTLY_JS:
        begin, end = lines.index(REGION_BEGIN), lines.index(REGION_END)
    active = False
    for n, line in enumerate(lines, 1):
        s = line.strip()
        if rel == APP_CSS:
            if s in selectors:
                active = True
                continue
            if active and s == '}':
                active = False
            if not (active and CSS_DECL.match(line)):
                continue
        elif rel == PLOTLY_JS and not begin < n - 1 < end:
            continue
        elif rel == EXTRA_CSS and '@token' not in line:
            continue
        elif rel in GENERIC and s.startswith('#'):
            continue
        m = HEX6.search(line)
        if m:
            return n, m.group(0)
    pytest.fail(f'{rel}: в выводе генератора нет значения-цвета, которое можно мутировать')


def _mutate_hex(lit):
    """Мутант литерала: последняя hex-цифра заменяется (f → 0, иначе → f) — значение отличается от токена."""
    return lit[:-1] + ('0' if lit[-1].lower() != '0' else 'f')


@pytest.mark.parametrize('rel', GENERATED)
def test_inv_1_vis1_detector_drift_in_each_file_fails_check(tmp_path, rel):
    """VIS-1, детектор по каждому из шести файлов: в копии репозитория одно значение-цвет, контролируемое
    генератором, заменено мутантом → `--check` rc=1, вывод называет файл, строку, значение в файле и по токенам."""
    repo = _copy_repo(tmp_path)
    gen = _generator()
    tokens = json.loads((repo / 'design' / 'tokens.json').read_text(encoding='utf-8'))
    want = gen.render_all(tokens, repo)[rel]
    path = repo / rel
    raw = path.read_bytes().decode('utf-8')
    assert raw == want, rel
    n, lit = _controlled_hex(rel, want, gen)
    mutant = _mutate_hex(lit)
    lines = raw.splitlines(keepends=True)
    assert lit in lines[n - 1], (rel, n, lines[n - 1])
    lines[n - 1] = lines[n - 1].replace(lit, mutant, 1)
    path.write_bytes(''.join(lines).encode('utf-8'))
    r = _run_check(repo)
    assert r.returncode == 1, r.stdout + r.stderr
    assert f'{rel}: строка {n}:' in r.stdout, r.stdout
    assert mutant in r.stdout and lit in r.stdout, r.stdout


# ---------------------------------------------------------------- VIS-2: литералы вне токенов

COLOR_RX = re.compile(r'#[0-9a-fA-F]{3,8}\b|rgba?\(|\b(?:white|black)\b')
REGION_BEGIN, REGION_END = '// @tokens:begin', '// @tokens:end'


def _py_literals(rel, text):
    """[(номер строки, литерал)] — строковые константы-цвета вне docstring; закрытый список исключений —
    детекторы ахроматики данных (specs/VIS-01.md, VIS-2): _NAMED и аргумент "#000000" в is_role_dark
    (fix_dark_svg.py), "black" в _is_black/_recolor_black_edges (restyle.py, VIS-02b)."""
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
                achromatic = (
                    (rel == 'figures/fix_dark_svg.py' and node.value == '#000000' and fn == 'is_role_dark')
                    or (rel == 'figures/restyle.py' and node.value == 'black'
                        and fn in ('_is_black', '_recolor_black_edges'))
                )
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
    """[(файл, строка, литерал)] — литералы палитры вне токенов; files — [(относительный путь, текст)].
    Исключения-файлы (VIS2_FILE_EXCEPTIONS) не вычитаются — их проверяет vis2_problems по множеству файлов."""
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


def vis2_problems(found, exceptions):
    """Нарушения VIS-2: found — множество файлов с литералами вне генерируемых регионов, exceptions — закрытый
    список исключений-файлов. VIS-02b: список исключений пуст (restyle*.py переведены на palette.py), поэтому
    (1) непустой список исключений — нарушение сам по себе (файл-исключение падает, даже если у него есть
    литералы); (2) файл с литералом — нарушение; (3) исключение без литералов — список устарел."""
    problems = []
    if exceptions != VIS2_FILE_EXCEPTIONS:
        problems.append(f'список исключений-файлов — пуст (VIS-02b, {sorted(VIS2_FILE_EXCEPTIONS)}), '
                        f'получено {sorted(exceptions)}')
    if found - exceptions:
        problems.append(f'литералы палитры вне токенов: {sorted(found - exceptions)}')
    if exceptions - found:
        problems.append(f'файлы-исключения без литералов (список исключений устарел): {sorted(exceptions - found)}')
    return problems


def _scope(root=ROOT):
    """[(относительный путь, текст)] — корпус VIS-2; root — копия репозитория (детектор на корпусе)."""
    files = []
    for pattern in ('env/js/*.js', 'figures/*.py', 'figures/style/*'):
        files += [(p.relative_to(root).as_posix(), p.read_text(encoding='utf-8')) for p in sorted(root.glob(pattern))]
    files.append((EXTRA_CSS, (root / EXTRA_CSS).read_text(encoding='utf-8')))
    return files


def test_inv_2_vis2_files_with_literals_are_empty_after_restyle_to_palette():
    """VIS-2 (ре-бейзлайн VIS-02b): множество файлов с литералами палитры вне генерируемых регионов и детекторов
    ахроматики пусто; VIS2_FILE_EXCEPTIONS пуст (restyle.py/restyle_gif.py переведены на figures/palette.py)."""
    files = _scope()
    assert {rel for rel, _ in files} >= {PLOTLY_JS, 'figures/restyle.py', 'figures/fix_dark_svg.py',
                                         'figures/restyle_gif.py', 'figures/runner.py', 'figures/build.py',
                                         'figures/palette.py', MPL_DARK, MPL_LIGHT, EXTRA_CSS}
    assert VIS2_FILE_EXCEPTIONS == frozenset(), VIS2_FILE_EXCEPTIONS
    hits = scan_color_literals(files)
    assert hits == [], hits
    assert vis2_problems({rel for rel, _, _ in hits}, VIS2_FILE_EXCEPTIONS) == []


def test_inv_2_vis2_detector_reports_file_line_literal():
    """VIS-2, детектор 1: '#e8eaed' вне токенов → нарушение называет файл, строку и литерал (Python и JS);
    детектор 2 (VIS-02b): любой файл-исключение → нарушение (список исключений пуст)."""
    py = scan_color_literals([('figures/synthetic.py', 'X = 1\nY = "#e8eaed"\n')])
    assert py == [('figures/synthetic.py', 2, '#e8eaed')], py
    js = scan_color_literals([('env/js/synthetic.js', "const c = '#e8eaed'; // #123456\n")])
    assert js == [('env/js/synthetic.js', 1, '#e8eaed')], js
    problems = vis2_problems({h[0] for h in py + js}, VIS2_FILE_EXCEPTIONS)
    assert len(problems) == 1, problems
    assert 'figures/synthetic.py' in problems[0] and 'env/js/synthetic.js' in problems[0], problems
    # любой файл-исключение — нарушение: список исключений пуст
    one = VIS2_FILE_EXCEPTIONS | {'figures/runner.py'}
    problems = vis2_problems(VIS2_FILE_EXCEPTIONS, one)
    assert len(problems) == 2, problems
    assert any('figures/runner.py' in p for p in problems), problems
    # файл-исключение, у которого литералы реально есть (found == exceptions), — тоже нарушение:
    # инвариант — равенство пустой константе, а не «found == exceptions»
    problems = vis2_problems(one, one)
    assert len(problems) == 1 and 'figures/runner.py' in problems[0] and 'пуст' in problems[0], problems
    # docstring и разрешённые детекторы ахроматики (_NAMED, #000000 в is_role_dark; "black" в restyle.py) — не литералы
    ok = scan_color_literals([
        ('figures/synthetic.py', '"""#e8eaed"""\nX = 1\n'),
        ('figures/fix_dark_svg.py', '_NAMED = {"white": "#ffffff", "black": "#000000"}\n'
                                    'def is_role_dark(c):\n    return _near(c, "#000000")\n'),
        ('figures/restyle.py', 'def _is_black(c):\n    return _near(c, "black")\n'
                               'def _recolor_black_edges(c):\n    return _rgb("black")\n'),
    ])
    assert ok == [], ok
    # тот же #000000 в другой функции fix_dark_svg.py — литерал
    bad = scan_color_literals([('figures/fix_dark_svg.py', 'def paint(c):\n    return _near(c, "#000000")\n')])
    assert bad == [('figures/fix_dark_svg.py', 2, '#000000')], bad
    # "black" в другой функции restyle.py — литерал
    bad = scan_color_literals([('figures/restyle.py', 'def paint(c):\n    return _near(c, "black")\n')])
    assert bad == [('figures/restyle.py', 2, 'black')], bad


def test_inv_2_vis2_detector_new_file_in_corpus_copy_is_caught(tmp_path):
    """VIS-2, детектор 1 на корпусе: в копии всего скоупа (env/js/*.js, figures/*.py, figures/style/*,
    site/extra.css) новый файл figures/synthetic.py с '#e8eaed' подхватывается _scope и нарушение называет файл,
    строку и литерал; добавление этого файла в исключения — всё равно нарушение; литерал, дописанный в копию
    figures/fix_dark_svg.py или figures/restyle.py, ловится с номером строки (реальные файлы корпуса)."""
    repo = tmp_path / 'repo'
    corpus = _scope()
    for rel, _ in corpus:
        dst = repo / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, dst)
    assert _scope(repo) == corpus, 'копия корпуса ≠ корпусу'
    (repo / 'figures' / 'synthetic.py').write_text('X = 1\nY = "#e8eaed"\n', encoding='utf-8')
    hits = scan_color_literals(_scope(repo))
    assert ('figures/synthetic.py', 2, '#e8eaed') in hits, hits
    found = {h[0] for h in hits}
    problems = vis2_problems(found, VIS2_FILE_EXCEPTIONS)
    assert len(problems) == 1 and 'figures/synthetic.py' in problems[0], problems
    problems = vis2_problems(found, VIS2_FILE_EXCEPTIONS | {'figures/synthetic.py'})
    assert problems and any('figures/synthetic.py' in p for p in problems), problems      # даже в исключениях
    fix = repo / 'figures' / 'fix_dark_svg.py'
    text = fix.read_text(encoding='utf-8')
    fix.write_text(text + '\nPAINT = "#e8eaed"\n', encoding='utf-8')
    n = len(text.splitlines()) + 2
    hits = scan_color_literals(_scope(repo))
    assert ('figures/fix_dark_svg.py', n, '#e8eaed') in hits, [h for h in hits if h[0] == 'figures/fix_dark_svg.py']
    problems = vis2_problems({h[0] for h in hits}, VIS2_FILE_EXCEPTIONS)
    assert any('figures/fix_dark_svg.py' in p for p in problems), problems
    restyle = repo / 'figures' / 'restyle_gif.py'
    rtext = restyle.read_text(encoding='utf-8')
    restyle.write_text(rtext + '\nLEGACY = "#e8eaed"\n', encoding='utf-8')
    rn = len(rtext.splitlines()) + 2
    hits = scan_color_literals(_scope(repo))
    assert ('figures/restyle_gif.py', rn, '#e8eaed') in hits, [h for h in hits if h[0] == 'figures/restyle_gif.py']


# ---------------------------------------------------------------- VIS-3: палитра сохранена

def _fixture():
    return json.loads(FIXTURE.read_text(encoding='utf-8'))


def _base_blocks():
    """Разбор `git show dace30a:env/css/app.css` (база содержимого); без объекта — skip с причиной."""
    raw = _git('show', f'{BASE}:env/css/app.css')
    if raw is None:
        pytest.skip(f'нет объекта git {BASE}:env/css/app.css (сравнить с базой нельзя)')
    return _generator().parse_palette_blocks(raw.decode('utf-8'))


def test_inv_3_vis3_fixture_equals_base_parse():
    """VIS-3: фикстура = разбору `git show dace30a:env/css/app.css` (30/30/30 пар) с новыми значениями
    `font`/`mono` (VIS-02); 28 цветовых пар каждого блока совпадают с базой, изменены ровно font и mono."""
    base = _base_blocks()
    fx = _fixture()
    assert fx['base'] == BASE and fx['source'] == APP_CSS
    for block, pairs in base.items():
        want = [[n, FONT_PAIR_VALUES.get(n, v)] for n, v in pairs]
        assert fx['blocks'][block] == want, block
        changed = [n for n, v in pairs if FONT_PAIR_VALUES.get(n, v) != v]
        assert changed == ['font', 'mono'], (block, changed)
    assert [len(fx['blocks'][b]) for b in ('light', 'dark', 'system')] == [30, 30, 30]


def vis3_blocks_problems(blocks, base, fx_blocks, font_values):
    """Нарушения VIS-3 в трёх блоках палитры: имена/порядок = базе, 28 цветовых пар = базе dace30a,
    `font`/`mono` = новым значениям (VIS-02), блоки = фикстуре, дубль = тёмной теме. Пусто — норма."""
    problems = []
    if list(blocks) != ['light', 'dark', 'system']:
        return [f'блоки палитры: {list(blocks)}']
    for block in blocks:
        if blocks[block] != fx_blocks[block]:
            problems.append(f'{block}: палитра ≠ фикстуре')
        if len(blocks[block]) != 30:
            problems.append(f'{block}: пар {len(blocks[block])} ≠ 30')
        if [n for n, _ in blocks[block]] != [n for n, _ in base[block]]:
            problems.append(f'{block}: имена/порядок пар ≠ базе {BASE}')
        for (name, value), (base_name, base_value) in zip(blocks[block], base[block]):
            if name in font_values:
                if value != font_values[name]:
                    problems.append(f'{block}: {name} = {value!r}, ожидалось {font_values[name]!r}')
            elif value != base_value:
                problems.append(f'{block}: {name} = {value!r} ≠ базе {base_value!r}')
    if blocks['system'] != blocks['dark']:
        problems.append('дубль «как в системе» ≠ тёмной теме')
    return problems


def test_inv_3_vis3_app_css_palette_unchanged():
    """VIS-3: текущий app.css — 30/30/30 пар: 28 цветовых пар = базе dace30a, `font`/`mono` = новым значениям
    Inter/JetBrains Mono (VIS-02); дубль «как в системе» = тёмной теме."""
    blocks = _generator().parse_palette_blocks((ROOT / APP_CSS).read_text(encoding='utf-8'))
    base = _base_blocks()
    fx = _fixture()['blocks']
    problems = vis3_blocks_problems(blocks, base, fx, FONT_PAIR_VALUES)
    assert problems == [], problems


def test_inv_3_vis3_detector_mutated_font_and_color_pairs_are_caught():
    """VIS-3, детектор (ре-бейзлайн VIS-02): мутант шрифтовой пары (`--font` светлой темы → чужой стек) и мутант
    цветовой пары (`--bg` светлой темы) в реальном app.css, разобранном генератором, ловятся; исходный файл — нет."""
    gen = _generator()
    text = (ROOT / APP_CSS).read_text(encoding='utf-8')
    base = _base_blocks()
    fx = _fixture()['blocks']
    assert gen.parse_palette_blocks(text) == {
        b: [[n, v] for n, v in fx[b]] for b in ('light', 'dark', 'system')}
    old_font = f'--font: {FONT_STACK};'
    assert text.count(old_font) == 3
    blocks = gen.parse_palette_blocks(text.replace(old_font, f'--font: {MONO_STACK};', 1))
    problems = vis3_blocks_problems(blocks, base, fx, FONT_PAIR_VALUES)
    assert problems and any('font' in p for p in problems), problems
    old_bg = '--bg: #ffffff;'
    assert text.count(old_bg) >= 1
    blocks = gen.parse_palette_blocks(text.replace(old_bg, '--bg: #fffff0;', 1))
    problems = vis3_blocks_problems(blocks, base, fx, FONT_PAIR_VALUES)
    assert problems and any('bg' in p for p in problems), problems


def test_inv_3_vis3_tokens_equal_fixture():
    """VIS-3: themes.light/dark = фикстуре (в порядке имён), themes.dark = дублю; system = dark; шрифтовые
    пары — новые значения (Inter / JetBrains Mono, VIS-02); верхние ключи tokens.json — ровно 8 = SCHEMA_KEYS
    (VIS-09b круг 2: ре-бейзлайн под секцию `slide`)."""
    tokens = json.loads(TOKENS.read_text(encoding='utf-8'))
    fx = _fixture()['blocks']
    assert [list(kv) for kv in tokens['themes']['light'].items()] == fx['light']
    assert [list(kv) for kv in tokens['themes']['dark'].items()] == fx['dark']
    assert [list(kv) for kv in tokens['themes']['dark'].items()] == fx['system']
    for theme in ('light', 'dark'):
        for name, value in FONT_PAIR_VALUES.items():
            assert tokens['themes'][theme][name] == value, (theme, name)
    assert tokens['system'] == 'dark' and tokens['version'] == 1
    assert list(tokens) == ['version', 'themes', 'color-scheme', 'system', 'figure', 'palette', 'roles', 'slide']


def _code(nb):
    return '\n'.join(''.join(c['source']) if isinstance(c.get('source'), list) else (c.get('source') or '')
                     for c in nb['cells'] if c.get('cell_type') == 'code')


def test_inv_3_vis3_transfer_is_byte_exact_vs_base():
    """VIS-3 (перенос, не редизайн; VIS-02 — шрифтовая пара): app.css начиная с `:root,` байт-равен dace30a,
    кроме 6 строк `--font:`/`--mono:` (три блока палитры — новые значения Inter/JetBrains Mono); plotly-theme.js
    вне региона @tokens байт-равен dace30a, в регионе изменились только строки `font` (добавлены family/size);
    dark.mplstyle байт-равен dace30a; light.mplstyle существует (файлы хеша инструмента — VIS-23, база cb98712)."""
    base = {rel: _git('show', f'{BASE}:{rel}') for rel in (APP_CSS, PLOTLY_JS, MPL_DARK)}
    if any(v is None for v in base.values()):
        pytest.skip(f'нет объектов git {BASE} (сравнить с базой нельзя)')
    # app.css: шапка и @font-face (VIS-02) перед `:root,` могут отличаться; дальше — байт-в-байт, кроме --font/--mono
    cur_css, old_css = (ROOT / APP_CSS).read_bytes().decode('utf-8'), base[APP_CSS].decode('utf-8')
    cur_tail = cur_css[cur_css.index(':root,'):].splitlines(keepends=True)
    old_tail = old_css[old_css.index(':root,'):].splitlines(keepends=True)
    assert len(cur_tail) == len(old_tail), 'app.css от `:root,` изменил число строк'
    changed = []
    decl = re.compile(r'^(?P<indent>[ \t]*)--(?P<name>[A-Za-z0-9-]+):[ \t]*(?P<value>.*?);(?P<rest>.*)$')
    for n, (new_line, old_line) in enumerate(zip(cur_tail, old_tail), 1):
        if new_line == old_line:
            continue
        m_new, m_old = decl.match(new_line.rstrip('\r\n')), decl.match(old_line.rstrip('\r\n'))
        assert m_new and m_old, (n, old_line, new_line)
        assert m_new['name'] == m_old['name'] in FONT_PAIR_VALUES, (n, old_line, new_line)
        assert m_new['indent'] == m_old['indent'] and m_new['rest'] == m_old['rest'], (n, old_line, new_line)
        assert m_new['value'] == FONT_PAIR_VALUES[m_new['name']], (n, new_line)
        changed.append(m_new['name'])
    assert changed == ['font', 'mono'] * 3, changed
    # plotly-theme.js: голова и хвост — как в базе; в регионе изменились только строки `font` (family/size)
    cur_js = (ROOT / PLOTLY_JS).read_bytes().decode('utf-8')
    old_lines = base[PLOTLY_JS].decode('utf-8').splitlines(keepends=True)
    head, rest = cur_js.split(REGION_BEGIN + '\n', 1)
    region, tail = rest.split(REGION_END + '\n', 1)
    assert head == ''.join(old_lines[:4]), 'голова plotly-theme.js ≠ базе'
    assert tail == ''.join(old_lines[53:]), 'хвост plotly-theme.js ≠ базе'
    old_region = old_lines[4:53]

    def expected_font_line(line):
        m = re.match(r"^(\s*font: \{ color: '([^']+)')( \},)(\r?\n?)$", line)
        if not m:
            return None
        return f"{m.group(1)}, family: '{FONT_STACK}', size: 13{m.group(3)}{m.group(4)}"

    expected = []
    font_lines = 0
    for line in old_region:
        exp = expected_font_line(line)
        if exp is None:
            expected.append(line)
        else:
            expected.append(exp)
            font_lines += 1
    assert font_lines == 2, font_lines
    assert region == ''.join(expected), 'регион @tokens ≠ строк 5–53 базы с добавленными font.family/font.size'
    # dark.mplstyle — целиком как в базе; light.mplstyle — новый файл генератора
    assert (ROOT / MPL_DARK).read_bytes() == base[MPL_DARK]
    assert (ROOT / MPL_LIGHT).is_file()


def test_inv_3_vis3_light_mplstyle_is_seaborn_whitegrid():
    """VIS-3 (критерий 2): 7 значений light.mplstyle = sns.axes_style("whitegrid") (seaborn 0.13.2 закреплён;
    в окружении без seaborn — skip с причиной)."""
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


# ---------------------------------------------------------------- VIS-22: ADR 0047 — принято (ревизия 13)

def test_inv_4_vis22_adr_is_accepted_with_decisions():
    """VIS-22: ADR 0047 — принято (утверждён заказчиком 2026-12-18, ревизия 13): статус в первых 5 строках,
    заголовки D1–D8, оговорённые термины (раздел «Решения заказчика»)."""
    text = ADR.read_text(encoding='utf-8')
    head = '\n'.join(text.split('\n')[:5])
    assert 'принято' in head.lower() and re.search(r'утвержд', head.lower()) and 'ревизия 13' in head.lower(), head
    for n in range(1, 9):
        assert re.search(rf'^#{{1,6}} .*D{n}\b', text, re.M), f'нет заголовка D{n}'
    for term in ('tokens.json', 'Inter', 'JetBrains Mono', 'OFL', 'системн', 'рекомендац', '1×3', '1×2', 'квадрат',
                 'H0', 'H1', 'порог', 'цель', 'плохо', 'SVG', 'кадры', 'plotly', 'iframe', 'ENV-58', 'ENV-20',
                 '2026-12-17', 'VIS-02b', 'VIS-06', 'VIS-08', 'Решения заказчика'):
        assert term in text, f'в ADR 0047 нет «{term}»'
    for section in ('Контекст', 'Решение', 'Альтернативы', 'Последствия', 'Инварианты', 'Риски',
                    'Что НЕ решается', 'История ревизий'):
        assert re.search(rf'^#{{1,6}} .*{re.escape(section)}', text, re.M), section
    # D2 — две альтернативы с рекомендацией (критерий 5): вариант A и вариант B названы в разделе D2
    d2 = text.split('### D2', 1)[1].split('\n### D3', 1)[0]
    assert re.search(r'\*\*A \(рекомендац', d2) and re.search(r'\*\*B:\*\*', d2), d2[:400]


def test_inv_4_vis22_numbers_with_units_have_source():
    """VIS-22: абзац ADR с числом в единицах (px, МБ, ч, %) содержит ссылку-источник — reviews/, ADR с номером,
    ENV-<n>, VIS-<n> — или слово «оценка»; голое «ADR»/«ENV-» без номера источником не считается."""
    text = ADR.read_text(encoding='utf-8')
    number = re.compile(r'\d\s*(?:px|МБ|ч\b|%)')
    source = re.compile(r'reviews/|ADR\s*\d{4}|ENV-\d+|VIS-\d+|оценка', re.I)
    bad = [p.strip()[:120] for p in re.split(r'\n\s*\n', text) if number.search(p) and not source.search(p)]
    assert bad == [], bad


# ---------------------------------------------------------------- VIS-23: пайплайн фигур не затронут (без docker)

def _manifests():
    assert len(MANIFESTS) == SLUGS, len(MANIFESTS)
    return [(p, json.loads(p.read_text(encoding='utf-8'))) for p in MANIFESTS]


def test_inv_5_vis23a_manifests_fresh_hashes(monkeypatch):
    """VIS-23(а) (ре-бейзлайн VIS-02b): 24 манифеста свежие — tool_sha256 == _env_hashes(занятие)[2] (с palette.py
    в TOOL_FILES), notebook_sha256 == sha256(ноутбука), requirements_sha256 == sha256(requirements-tests.txt)
    (чистые хеши файлов; _cache_key и _docker_id не вызываются — docker не нужен)."""
    build = _load('figures_build_vis01', ROOT / 'figures' / 'build.py')
    monkeypatch.setattr(build, '_cache_key', lambda *a, **k: pytest.fail('VIS-23 не зовёт _cache_key (docker)'))
    monkeypatch.setattr(build, '_docker_id', lambda *a, **k: pytest.fail('VIS-23 не зовёт _docker_id (docker)'))
    stale = []
    for p, m in _manifests():
        nb_sha, req_sha, tool_sha = build._env_hashes(build._find_lesson(m['slug']))
        if m.get('tool_sha256') != tool_sha:
            stale.append(f'{m["slug"]}: tool_sha256')
        if m.get('notebook_sha256') != nb_sha:
            stale.append(f'{m["slug"]}: notebook_sha256')
        if m.get('requirements_sha256') != req_sha:
            stale.append(f'{m["slug"]}: requirements_sha256')
    assert stale == [], f'манифесты не свежие (VIS-02b): {stale}'


def test_inv_5_vis23a_detector_changed_tool_byte_changes_hash(tmp_path):
    """VIS-23(а), детектор: в копии build.py (дерево TOOL_FILES во временном каталоге) изменён один байт
    файла TOOL_FILES → _env_hashes(занятие)[2] меняется; без правки хеш копии равен хешу реального инструмента."""
    real = _load('figures_build_vis01', ROOT / 'figures' / 'build.py')
    copy, lesson = _copy_tool_tree(tmp_path)
    assert copy.ROOT != real.ROOT and copy._find_lesson('l06') == lesson
    before = copy._env_hashes(lesson)[2]
    assert before == copy._env_hashes(lesson)[2], 'хеш инструмента недетерминирован'
    assert before == real._env_hashes(real._find_lesson('l06'))[2], 'копия дерева TOOL_FILES ≠ реальному инструменту'
    victim = copy.ROOT / copy.TOOL_FILES[0]
    data = victim.read_bytes()
    victim.write_bytes(data[:-1] + bytes([data[-1] ^ 1]))      # изменён ровно один байт
    assert copy._env_hashes(lesson)[2] != before


def vis23b_problems(tool_files):
    """Нарушения VIS-23(б) (ре-бейзлайн VIS-02b): figures/palette.py обязан быть в build.TOOL_FILES."""
    problems = []
    if 'figures/palette.py' not in tool_files:
        problems.append("'figures/palette.py' не в TOOL_FILES (TOOL_FILES += palette.py — VIS-02b)")
    return problems


def test_inv_5_vis23b_palette_in_tool_files():
    """VIS-23(б) (ре-бейзлайн VIS-02b): 'figures/palette.py' in build.TOOL_FILES — True."""
    build = _load('figures_build_vis01', ROOT / 'figures' / 'build.py')
    assert vis23b_problems(build.TOOL_FILES) == []
    assert 'figures/palette.py' in build.TOOL_FILES


def test_inv_5_vis23b_detector_missing_palette_is_violation():
    """VIS-23(б), детектор (перевёрнут в VIS-02b): список TOOL_FILES с figures/palette.py — не нарушение; без
    figures/palette.py — нарушение."""
    build = _load('figures_build_vis01', ROOT / 'figures' / 'build.py')
    assert vis23b_problems(build.TOOL_FILES) == []
    without = [f for f in build.TOOL_FILES if f != 'figures/palette.py']
    problems = vis23b_problems(without)
    assert len(problems) == 1 and 'palette.py' in problems[0], problems


def test_inv_5_vis23c_fix_dark_svg_constants_equal_tokens():
    """VIS-23(в): fix_dark_svg.DARK_TEXT == themes.dark.text, DARK_PLATE == themes.dark['bg-soft'],
    THEME_TEXT == figure.light.text (атрибуты модуля, импорт по пути; restyle* и ENV-46 не участвуют)."""
    tokens = json.loads(TOKENS.read_text(encoding='utf-8'))
    fix = _load('fix_dark_svg_vis01', ROOT / 'figures' / 'fix_dark_svg.py')
    assert fix.DARK_TEXT == tokens['themes']['dark']['text']
    assert fix.DARK_PLATE == tokens['themes']['dark']['bg-soft']
    assert fix.THEME_TEXT == tokens['figure']['light']['text']
    assert list(fix.LIGHT_FILLS) == tokens['figure']['light']['plate-fills']


VIS23_FORBIDDEN_RX = [r'^figures/[^/]+/manifest\.json$', r'^figures/restyle[^/]*\.py$', r'^figures/build\.py$']


def vis23g_problems(changed):
    """Нарушения VIS-23(г): пути диффа, совпавшие с файлами пайплайна фигур (манифесты, restyle*.py, build.py)."""
    return [n for n in changed if any(re.search(rx, n) for rx in VIS23_FORBIDDEN_RX)]


def test_inv_5_vis23g_diff_touches_no_figure_pipeline_files():
    """VIS-23(г): `git diff --name-only cb98712 31027a8` (BOUNDARY..VIS01_END) не содержит figures/<slug>/manifest.json,
    figures/restyle*.py, figures/build.py. Дифф заморожен закрывающим коммитом задачи: HEAD двигается следующими
    задачами и на вердикт не влияет."""
    bad = vis23g_problems(_changed_paths(BOUNDARY, VIS01_END))
    assert bad == [], f'файлы пайплайна фигур в диффе {BOUNDARY}..{VIS01_END}: {bad}'


def test_inv_5_vis23g_detector_path_after_end_ignored_mutant_in_range_caught(tmp_path):
    """VIS-23(г), детектор на синтетической истории (base → «задача» = END → «позже»): figures/build.py, изменённый
    ПОСЛЕ END, в дифф base..END не попадает (вердикт чист), хотя в диффе base..HEAD он есть — со старой базой (HEAD)
    тест краснел бы по чужой причине; мутант — тот же путь, изменённый внутри диапазона, — ловится."""
    repo, (base, end, _) = _synthetic_repo(tmp_path / 'later', [
        ('base', ['README.md']), ('task', ['design/tokens.json']), ('later', ['figures/build.py'])])
    frozen = _changed_paths(base, end, cwd=repo)
    assert frozen == ['design/tokens.json'], frozen
    assert vis23g_problems(frozen) == []
    assert vis23g_problems(_changed_paths(base, 'HEAD', cwd=repo)) == ['figures/build.py']   # дефект с HEAD воспроизведён
    repo, (base, end, _) = _synthetic_repo(tmp_path / 'mutant', [
        ('base', ['README.md']), ('task', ['design/tokens.json', 'figures/build.py']), ('later', ['tests/test_B05.py'])])
    mutant = _changed_paths(base, end, cwd=repo)
    assert 'figures/build.py' in mutant and 'tests/test_B05.py' not in mutant, mutant
    assert vis23g_problems(mutant) == ['figures/build.py']
    for rel in ('figures/l06/manifest.json', 'figures/restyle_gif.py'):
        assert vis23g_problems([rel]) == [rel]


# VIS-23(д): утверждения, которых в отчёте VIS-01 быть не должно (переклей и доказательство — VIS-02b).
REPORT_FORBIDDEN_RX = [
    r'переклей выполнен', r'манифесты актуальны после переклея', r'доказательство §Р\.1',
    r'^l06: пар до/после: \d+/\d+; расхождений: 0\s*$',          # строка-доказательство прогона л06 (круг 1)
]


def test_inv_5_vis23d_report_status_is_deferred_to_vis02b():
    """VIS-23(д): reports/coder-VIS-01.md — статус «переклей, перевод restyle*, TOOL_FILES — VIS-02b»; нет
    утверждений «переклей выполнен» / «манифесты актуальны после переклея» / «доказательство §Р.1»."""
    if not REPORT.is_file():
        pytest.fail(f'нет отчёта {REPORT.relative_to(ROOT).as_posix()}')
    text = REPORT.read_text(encoding='utf-8')
    paragraphs = [p.replace('\n', ' ').lower() for p in re.split(r'\n\s*\n', text)]
    status = [p for p in paragraphs
              if 'vis-02b' in p and 'перекле' in p and 'restyle' in p and 'tool_files' in p]
    assert status, 'в reports/coder-VIS-01.md нет статуса: переклей, перевод restyle*, TOOL_FILES — VIS-02b'
    for rx in REPORT_FORBIDDEN_RX:
        assert not re.search(rx, text, re.M | re.I), f'в reports/coder-VIS-01.md есть утверждение {rx!r}'


# ---------------------------------------------------------------- VIS-24: границы задачи

def outside_allowed(paths):
    """Пути вне «Разрешённых путей» (ALLOWED_RX) — тело VIS-24."""
    return [n for n in paths if not any(re.match(rx, n) for rx in ALLOWED_RX)]


def in_forbidden(paths):
    """Пути, совпавшие с «Не входит» (FORBIDDEN_RX), — вторая половина тела VIS-24."""
    return [n for n in paths if any(re.search(rx, n) for rx in FORBIDDEN_RX)]


def test_inv_6_vis24_diff_within_allowed_paths():
    """VIS-24: `git diff --name-only cb98712 31027a8` (BOUNDARY..VIS01_END) ⊆ «Разрешённые пути» спеки; в диффе нет
    ни одного пути из «Не входит» (ноутбуки, файлы хеша инструмента, манифесты и файлы фигур, test_ENV46.py,
    build_site.py, runner.py, figures/rc/*, html-output.css …). Дифф заморожен закрывающим коммитом задачи: HEAD
    двигается следующими задачами и на вердикт не влияет."""
    changed = _changed_paths(BOUNDARY, VIS01_END)
    outside = outside_allowed(changed)
    assert outside == [], f'вне разрешённых путей: {outside}'
    forbidden = in_forbidden(changed)
    assert forbidden == [], forbidden


def test_inv_6_vis24_detector_path_after_end_ignored_mutant_in_range_caught(tmp_path):
    """VIS-24, детектор на синтетической истории (base → «задача» = END → «позже»): tests/test_B05.py, изменённый
    ПОСЛЕ END (пример — ENV-68), в дифф base..END не попадает (вердикт чист), хотя в диффе base..HEAD он есть — со
    старой базой (HEAD) тест краснел бы по чужой причине; мутант — тот же путь, изменённый внутри диапазона, — ловится
    outside_allowed, путь figures/build.py внутри диапазона — in_forbidden."""
    repo, (base, end, _) = _synthetic_repo(tmp_path / 'later', [
        ('base', ['README.md']), ('task', ['design/tokens.json']), ('later', ['tests/test_B05.py'])])
    frozen = _changed_paths(base, end, cwd=repo)
    assert frozen == ['design/tokens.json'], frozen
    assert outside_allowed(frozen) == [] and in_forbidden(frozen) == []
    assert outside_allowed(_changed_paths(base, 'HEAD', cwd=repo)) == ['tests/test_B05.py']   # дефект с HEAD воспроизведён
    repo, (base, end, _) = _synthetic_repo(tmp_path / 'mutant', [
        ('base', ['README.md']), ('task', ['design/tokens.json', 'tests/test_B05.py']), ('later', ['figures/build.py'])])
    mutant = _changed_paths(base, end, cwd=repo)
    assert 'tests/test_B05.py' in mutant and 'figures/build.py' not in mutant, mutant
    assert outside_allowed(mutant) == ['tests/test_B05.py'] and in_forbidden(mutant) == []
    assert in_forbidden([*mutant, 'figures/build.py']) == ['figures/build.py']


def test_inv_6_vis24_detector_path_outside_list_is_violation():
    """VIS-24, детектор: путь вне списка (README.md) → нарушение; пути списка — нет; пути из «Не входит» — нарушение."""
    assert outside_allowed(['README.md']) == ['README.md']
    assert outside_allowed(['design/tokens.json', 'figures/fix_dark_svg.py', 'tests/test_VIS01.py',
                            'IMPROVEMENT-BACKLOG.md']) == []
    banned = ['1. Дизайн и анализ экспериментов/06. X/lecture.ipynb', 'figures/build.py', 'figures/restyle_gif.py',
              'tests/test_ENV46.py', 'figures/l06/manifest.json', 'figures/l06/c1-light.svg', 'figures/runner.py',
              'figures/rc/matplotlibrc', 'env/css/html-output.css', 'env/js/other.js', 'env/vendor/x.js',
              'env/build.py', 'env/presenter.html', 'site/build_site.py', 'docs/decisions/0046-reader-repository.md']
    assert [n for n in banned if not any(re.search(rx, n) for rx in FORBIDDEN_RX)] == []
