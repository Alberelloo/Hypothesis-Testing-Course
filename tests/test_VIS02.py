"""VIS-02 — типографика A: Inter + JetBrains Mono в странице, коде, plotly и фигурах (ADR 0047 D2, D3).

Постановка — specs/VIS-02.md (база границ `31027a8`, закрывающий коммит VIS-02; спека — коммит `a550ae1`).

Инварианты (specs/VIS-02.md, раздел «Инварианты для тестов»):

  VIS-4   структурный + исполняемость   в бандле нет внешних ссылок на шрифты; 8 woff2-сабсетов и лицензии
                                        `env/vendor/fonts/*` — из `env/vendor/vendor.json` с sha256; `@font-face`
                                        в `env/css/app.css` — 8 объявлений (Inter 100 900, JetBrains Mono 100 800,
                                        один файл на сабсет, unicode-range) вне трёх блоков палитры, все `src: url`
                                        относительные и существуют на диске; `--font`/`--mono` = Inter/JetBrains Mono
                                        во всех трёх блоках; регион @tokens `env/js/plotly-theme.js` содержит
                                        `font.family` (стек Inter) и `font.size`; `design/build_tokens.py --check`
                                        rc=0; собранный бандл несёт те же файлы и vendor.json.
  VIS-5   исполняемость (подпроцесс)     `font_manager.addfont` на `figures/fonts/*.ttf` → `findfont` находит
                                        `Inter` и `JetBrains Mono` в `figures/fonts/`; без `addfont` — NOT FOUND
                                        (отрицательный детектор); `figures/fonts/fonts.json` — sha256/размеры/версии
                                        6 TTF и лицензий, `manifest.json` нет.
  границы структурный                    дифф VIS-02 (от коммита спеки `a550ae1` до закрывающего коммита VIS-02)
                                        ⊆ «Разрешённые пути» спеки; путей из «Не входит» нет; весь дифф от базы
                                        `31027a8` — только унаследованные пути прошлых задач или разрешённые VIS-02.
                                        Детекторы — на синтетической истории и на списках.

Файлы хеша инструмента (`figures/runner.py`, `figures/rc/*`, `figures/build.py`, `figures/restyle*.py`),
24 манифеста, файлы фигур и ноутбуки — VIS-02b/другие задачи: в задаче не меняются.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from exec_helpers import ROOT

BASE = '31027a8'          # база границ VIS-02 (закрывающий коммит VIS-01)
START = 'a550ae1'         # коммит спеки VIS-02: до него в BASE..START — чужие задачи (ENV-68, VIS-09, ADR 0047)
TOKENS = ROOT / 'design' / 'tokens.json'
APP_CSS = ROOT / 'env' / 'css' / 'app.css'
PLOTLY_JS = ROOT / 'env' / 'js' / 'plotly-theme.js'
VENDOR_DIR = ROOT / 'env' / 'vendor'
VENDOR_JSON = VENDOR_DIR / 'vendor.json'
FONT_DIR = VENDOR_DIR / 'fonts'
FIG_FONTS = ROOT / 'figures' / 'fonts'

FONT_STACK = '"Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif'
MONO_STACK = ('"JetBrains Mono", ui-monospace, SFMono-Regular, "Cascadia Mono", "Segoe UI Mono", Consolas, '
              'monospace')
FONT_FILES = {
    'Inter': ['Inter-latin.woff2', 'Inter-latin-ext.woff2', 'Inter-cyrillic.woff2', 'Inter-cyrillic-ext.woff2'],
    'JetBrains Mono': ['JetBrainsMono-latin.woff2', 'JetBrainsMono-latin-ext.woff2',
                       'JetBrainsMono-cyrillic.woff2', 'JetBrainsMono-cyrillic-ext.woff2'],
}
WEIGHT_RANGE = {'Inter': '100 900', 'JetBrains Mono': '100 800'}
WOFF2_SIZES = {
    'Inter-latin.woff2': 48368, 'Inter-latin-ext.woff2': 85164,
    'Inter-cyrillic.woff2': 18780, 'Inter-cyrillic-ext.woff2': 25988,
    'JetBrainsMono-latin.woff2': 40404, 'JetBrainsMono-latin-ext.woff2': 15196,
    'JetBrainsMono-cyrillic.woff2': 12108, 'JetBrainsMono-cyrillic-ext.woff2': 2028,
}
LICENSE_FILES = ['Inter-LICENSE.txt', 'JetBrainsMono-OFL.txt']
UNICODE_PIN = {'latin': 'U+0000-00FF', 'latin-ext': 'U+1E00-1E9F',
               'cyrillic': 'U+0400-045F', 'cyrillic-ext': 'U+0460-052F'}
TTF_FILES = {
    'Inter': ['Inter-Regular.ttf', 'Inter-Medium.ttf', 'Inter-SemiBold.ttf', 'Inter-Bold.ttf'],
    'JetBrains Mono': ['JetBrainsMono-Regular.ttf', 'JetBrainsMono-Bold.ttf'],
}
PLOTLY_FONT_SIZE = 13

# «Разрешённые пути изменений» specs/VIS-02.md (§Границы) — тело граничного теста.
ALLOWED_RX = [
    r'^env/vendor/fonts/', r'^env/vendor/vendor\.json$', r'^env/css/app\.css$', r'^env/js/plotly-theme\.js$',
    r'^design/tokens\.json$', r'^design/build_tokens\.py$',
    r'^figures/fonts/(?!manifest\.json$)',                 # figures/fonts/* без manifest.json
    r'^tests/test_VIS02\.py$', r'^tests/test_VIS01\.py$', r'^tests/fixtures/vis-01-.*\.json$',
    r'^tests/README\.md$', r'^tests/test_ENV01\.py$',
    r'^specs/VIS-02\.md$',
    r'^reports/(coder|tester|reviewer)-VIS-02\.md$', r'^reports/cycles/VIS-02-.*\.json$',
]
# «Не входит» specs/VIS-02.md (§Границы): любой путь из изменений VIS-02 здесь — нарушение.
FORBIDDEN_RX = [
    r'\.ipynb$',                                                              # ноутбуки (ядра 03/07/12/15, П1–П2)
    r'^figures/runner\.py$', r'^figures/rc/', r'^figures/style/',
    r'^figures/(heavy|interact|timeouts)\.json$', r'^tests/exec_helpers\.py$',
    r'^figures/build\.py$', r'^figures/restyle[^/]*\.py$', r'^figures/palette\.py$',
    r'^figures/fix_dark_svg\.py$',
    r'^figures/[^/]+/manifest\.json$',                                        # в т.ч. figures/fonts/manifest.json
    r'^figures/[^/]+/(numbers\.md|run-outputs\.json)$', r'^figures/[^/]+/.*\.(svg|png|gif)$',
    r'^tests/test_ENV46\.py$', r'^tests/test_ENV28\.py$', r'^tests/test_V8\.py$',
    r'^site/build_site\.py$', r'^env/build\.py$', r'^env/[^/]+\.html$',
    r'^env/css/(?!app\.css$)', r'^env/js/(?!plotly-theme\.js$)',
    r'^docs/decisions/',                                                      # ADR 0001…0047 не переписываются
    r'^docs/PROGRESS\.md$', r'^IMPROVEMENT-BACKLOG\.md$',                     # только форман
]


def _sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 16), b''):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------- общие разборы

def _font_faces(text):
    return [m.group(1) for m in re.finditer(r'@font-face\s*\{(.*?)\}', text, re.S)]


def _prop(block, name):
    """Значение свойства блока @font-face (пробелы/переводы строк нормализованы) или None."""
    m = re.search(r'(?:^|[;{])\s*' + re.escape(name) + r'\s*:\s*([^;]+);', block, re.S)
    return ' '.join(m.group(1).split()) if m else None


def _src_urls(block):
    return [u.strip().strip('\'"') for u in re.findall(r'url\(\s*([^)]+?)\s*\)', block)]


def _subset_of(filename):
    """`Inter-latin-ext.woff2` → `latin-ext`; `JetBrainsMono-cyrillic.woff2` → `cyrillic`."""
    prefix = 'JetBrainsMono-' if filename.startswith('JetBrainsMono-') else 'Inter-'
    assert filename.startswith(prefix) and filename.endswith('.woff2'), filename
    return filename[len(prefix):-len('.woff2')]


# ---------------------------------------------------------------- VIS-4: вендоринг и @font-face

def test_inv_4_vis4_vendor_fonts_registered_and_hashed():
    """VIS-4 (а, б): `env/vendor/vendor.json` — по записи на каждый файл `env/vendor/fonts/*` (8 woff2 + 2 лицензии),
    sha256 = фактическому файлу, версии Google (21/24) и GitHub-лицензий (4.1/2.304), лицензия SIL OFL 1.1;
    осиротевших файлов нет; вес 8 woff2-сабсетов = 248 036 Б (0,24 МБ), Inter latin sha256 — из adr-0047-facts."""
    data = json.loads(VENDOR_JSON.read_text(encoding='utf-8'))
    assert len({e['file'] for e in data}) == len(data), 'дубли записей vendor.json'
    entries = {e['file']: e for e in data if e['file'].startswith('fonts/')}
    expected = {n for names in FONT_FILES.values() for n in names} | set(LICENSE_FILES)
    assert set(entries) == {'fonts/' + n for n in expected}, sorted(set(entries) ^ {'fonts/' + n for n in expected})
    actual = {p.relative_to(VENDOR_DIR).as_posix() for p in FONT_DIR.rglob('*') if p.is_file()}
    assert actual == set(entries), sorted(actual ^ set(entries))
    for rel, e in entries.items():
        assert {'file', 'version', 'license', 'url', 'sha256'} <= set(e), rel
        path = VENDOR_DIR / rel
        assert path.is_file(), rel
        assert e['sha256'] == _sha256(path), rel
        assert e['license'] == 'SIL OFL 1.1', rel
        name = path.name
        if name.endswith('.woff2'):
            fam = 'Inter' if name.startswith('Inter-') else 'JetBrains Mono'
            assert name in FONT_FILES[fam], name
            assert e['version'] == ('21' if fam == 'Inter' else '24'), rel
            assert e['url'].startswith('https://fonts.gstatic.com/'), rel
        else:
            assert name in LICENSE_FILES, name
            assert e['version'] in ('4.1', '2.304'), rel
            assert e['url'].startswith('https://'), rel
    total = 0
    for name, size in WOFF2_SIZES.items():
        path = FONT_DIR / name
        assert path.stat().st_size == size, name
        total += path.stat().st_size
    assert total == 248036, total
    # sha256 Inter latin из adr-0047-facts §2.2 (совпал у 400 и 600) — фактический файл
    assert _sha256(FONT_DIR / 'Inter-latin.woff2') == '7607354f1c7c3affaa83d5efbc70b35528d5f4a9d2976f5537c21a5ffc9caa90'


def test_inv_4_vis4_font_face_declarations_in_app_css():
    """VIS-4 (а, в): в `env/css/app.css` 8 объявлений `@font-face`: Inter 100 900 / JetBrains Mono 100 800,
    один файл на сабсет, unicode-range с нужными диапазонами, `font-display: swap`; все `src: url(...)` —
    относительные пути, ведущие в `env/vendor/fonts/` к существующим файлам; внешних http(s)-ссылок нет;
    объявления вне трёх блоков палитры (до `:root,`)."""
    text = APP_CSS.read_text(encoding='utf-8')
    assert 'http://' not in text and 'https://' not in text, 'внешняя ссылка в app.css'
    assert not re.search(r'url\(\s*[\'"]?(?:https?:)?//', text), 'внешний url() в app.css'
    assert '@import' not in text
    blocks = _font_faces(text)
    assert len(blocks) == 8, len(blocks)
    assert text.find('@font-face') < text.index(':root,'), '@font-face должен быть до блока :root,'
    seen = set()
    for block in blocks:
        family = (_prop(block, 'font-family') or '').strip('\'"')
        assert family in FONT_FILES, family
        assert _prop(block, 'font-weight') == WEIGHT_RANGE[family], (family, _prop(block, 'font-weight'))
        assert _prop(block, 'font-display') == 'swap', family
        assert _prop(block, 'font-style') == 'normal', family
        src = _prop(block, 'src') or ''
        assert "format('woff2')" in src, src
        urls = _src_urls(block)
        assert len(urls) == 1, urls
        url = urls[0]
        assert not re.match(r'^(?:[a-z]+:)?//', url) and not url.startswith('/'), url
        target = (APP_CSS.parent / url).resolve()
        assert target.parent == FONT_DIR.resolve(), target
        assert target.is_file(), target
        assert target.name in FONT_FILES[family], (family, target.name)
        assert target.name not in seen, f'файл {target.name} объявлен дважды'
        seen.add(target.name)
        urange = _prop(block, 'unicode-range') or ''
        assert UNICODE_PIN[_subset_of(target.name)] in urange, (target.name, urange)
    assert seen == {n for names in FONT_FILES.values() for n in names}, sorted(seen)
    # все 8 файлов — на диске и с записью в vendor.json (связка @font-face ↔ реестр)
    vendor = {e['file'] for e in json.loads(VENDOR_JSON.read_text(encoding='utf-8'))}
    for name in seen:
        assert f'fonts/{name}' in vendor, name


def test_inv_4_vis4_typography_tokens_and_plotly_theme():
    """VIS-4 / критерий 3: `--font`/`--mono` в трёх блоках app.css и themes.* = Inter / JetBrains Mono + fallback;
    roles.plotly.{light,dark}.font.family = токен `font`, font.size — число; регион @tokens plotly-theme.js
    содержит family и size в обеих темах; http(s) в plotly-theme.js нет; генератор `--check` rc=0."""
    tokens = json.loads(TOKENS.read_text(encoding='utf-8'))
    for theme in ('light', 'dark'):
        assert tokens['themes'][theme]['font'] == FONT_STACK, theme
        assert tokens['themes'][theme]['mono'] == MONO_STACK, theme
        roles = tokens['roles'][f'plotly.{theme}']
        assert roles['font.family'] == 'font', theme
        assert roles['font.size'] == PLOTLY_FONT_SIZE, theme
    css = APP_CSS.read_text(encoding='utf-8')
    assert css.count(f'--font: {FONT_STACK};') == 3, 'не во всех трёх блоках палитры новый --font'
    assert css.count(f'--mono: {MONO_STACK};') == 3, 'не во всех трёх блоках палитры новый --mono'
    js = PLOTLY_JS.read_text(encoding='utf-8')
    assert 'http://' not in js and 'https://' not in js
    assert '// @tokens:begin' in js and '// @tokens:end' in js
    region = js.split('// @tokens:begin', 1)[1].split('// @tokens:end', 1)[0]
    for name in ('PLOTLY_THEME_LIGHT', 'PLOTLY_THEME_DARK'):
        assert f'export const {name}' in region, name
        part = region.split(f'export const {name}', 1)[1].split('};', 1)[0]
        assert f"family: '{FONT_STACK}'" in part, name
        assert f'size: {PLOTLY_FONT_SIZE}' in part, name
    r = subprocess.run([sys.executable, str(ROOT / 'design' / 'build_tokens.py'), '--check'],
                       cwd=ROOT, capture_output=True, text=True, encoding='utf-8',
                       env={**os.environ, 'PYTHONUTF8': '1'})
    assert r.returncode == 0, r.stdout + r.stderr


def test_inv_4_vis4_built_bundle_carries_fonts(built_site):
    """VIS-4 (исполняемость сборки): собранный бандл несёт те же 8 `@font-face`, все их relative-url
    разрешаются в `env/vendor/fonts/` бандла, sha256 файлов совпадают с `vendor/vendor.json` бандла."""
    env_dir = built_site.out / 'env'
    css = (env_dir / 'css' / 'app.css').read_text(encoding='utf-8')
    assert 'http://' not in css and 'https://' not in css
    blocks = _font_faces(css)
    assert len(blocks) == 8, len(blocks)
    bundle_fonts = (env_dir / 'vendor' / 'fonts').resolve()
    for block in blocks:
        url = _src_urls(block)[0]
        assert not re.match(r'^(?:[a-z]+:)?//', url) and not url.startswith('/'), url
        target = (env_dir / 'css' / url).resolve()
        assert target.parent == bundle_fonts and target.is_file(), target
    vendor = json.loads((env_dir / 'vendor' / 'vendor.json').read_text(encoding='utf-8'))
    listed = {e['file']: e for e in vendor if e['file'].startswith('fonts/')}
    actual = {p.relative_to(env_dir / 'vendor').as_posix() for p in bundle_fonts.iterdir() if p.is_file()}
    assert actual == set(listed), sorted(actual ^ set(listed))
    for rel, e in listed.items():
        assert _sha256(env_dir / 'vendor' / rel) == e['sha256'], rel


# ---------------------------------------------------------------- VIS-5: findfont в фигурах

VIS5_POSITIVE = r'''
import glob, json
from matplotlib import font_manager as fm
files = sorted(glob.glob("figures/fonts/*.ttf"))
for f in files:
    fm.fontManager.addfont(f)
out = {}
for fam in ("Inter", "JetBrains Mono"):
    try:
        out[fam] = fm.findfont(fm.FontProperties(family=fam), fallback_to_default=False)
    except Exception:
        out[fam] = "NOT FOUND"
print("RESULT=" + json.dumps(out))
'''

VIS5_NEGATIVE = r'''
import json
from matplotlib import font_manager as fm
out = {}
for fam in ("Inter", "JetBrains Mono"):
    try:
        out[fam] = fm.findfont(fm.FontProperties(family=fam), fallback_to_default=False)
    except Exception:
        out[fam] = "NOT FOUND"
print("RESULT=" + json.dumps(out))
'''


def _run_font_script(code):
    r = subprocess.run([sys.executable, '-c', code], cwd=ROOT, capture_output=True, text=True,
                       encoding='utf-8', env={**os.environ, 'PYTHONUTF8': '1'})
    assert r.returncode == 0, r.stdout + r.stderr
    lines = [ln for ln in r.stdout.splitlines() if ln.startswith('RESULT=')]
    assert lines, r.stdout + r.stderr
    return json.loads(lines[-1][len('RESULT='):])


def test_inv_5_vis5_findfont_finds_both_families_after_addfont():
    """VIS-5: подпроцесс добавляет `figures/fonts/*.ttf` через `font_manager.addfont` (как это сделает
    `figures/runner.py` в VIS-02b) и `findfont` находит `Inter` и `JetBrains Mono` в `figures/fonts/`."""
    res = _run_font_script(VIS5_POSITIVE)
    fig_fonts = FIG_FONTS.resolve()
    for fam in ('Inter', 'JetBrains Mono'):
        assert res.get(fam) != 'NOT FOUND', res
        path = Path(res[fam]).resolve()
        assert path.is_file(), path
        assert path.parent == fig_fonts, (fam, path)
        assert path.name in TTF_FILES[fam], (fam, path.name)


def test_inv_5_vis5_without_addfont_is_not_found():
    """VIS-5, отрицательный детектор: в свежем подпроцессе без `addfont` ни `Inter`, ни `JetBrains Mono`
    не находятся (NOT FOUND), т.е. зелёный VIS-5 — заслуга файлов `figures/fonts/`, а не системной установки."""
    res = _run_font_script(VIS5_NEGATIVE)
    assert res == {'Inter': 'NOT FOUND', 'JetBrains Mono': 'NOT FOUND'}, res


def test_inv_5_vis5_figures_fonts_metadata():
    """VIS-5: `figures/fonts/fonts.json` — метаданные 6 TTF (bytes/sha256/weight/версии 4.1 и 2.304) и лицензий
    (sha256), все файлы на диске; `manifest.json` в `figures/fonts/` нет (glob `figures/*/manifest.json` = 24)."""
    meta = json.loads((FIG_FONTS / 'fonts.json').read_text(encoding='utf-8'))
    files = {f['file']: f for f in meta['files']}
    expected_ttf = {n for names in TTF_FILES.values() for n in names}
    assert set(files) == expected_ttf, sorted(set(files) ^ expected_ttf)
    for name, f in files.items():
        path = FIG_FONTS / name
        assert path.is_file(), name
        assert f['bytes'] == path.stat().st_size, name
        assert f['sha256'] == _sha256(path), name
        assert f['cyrillic_ok'] is True, name
        fam = 'Inter' if name.startswith('Inter-') else 'JetBrains Mono'
        assert name in TTF_FILES[fam]
    assert [fam['version'] for fam in meta['families']] == ['4.1', '2.304']
    for fam in meta['families']:
        lic = FIG_FONTS / fam['license_file']
        assert lic.is_file(), fam['license_file']
        assert fam['license_file_sha256'] == _sha256(lic), fam['license_file']
        assert fam['license'] == 'SIL Open Font License 1.1'
    assert meta['total_bytes'] == 2220840 and sum(f['bytes'] for f in meta['files']) == meta['total_bytes']
    assert not (FIG_FONTS / 'manifest.json').exists(), 'manifest.json в figures/fonts сломает SLUGS = 24'
    assert {p.name for p in FIG_FONTS.iterdir() if p.is_file()} == \
        expected_ttf | set(LICENSE_FILES) | {'fonts.json'}


# ---------------------------------------------------------------- границы VIS-02

def _git(*args, cwd=ROOT):
    try:
        r = subprocess.run(['git', *args], cwd=cwd, capture_output=True)
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


def _closing_commit(cwd=ROOT):
    """Закрывающий коммит VIS-02 — первый коммит после базы, добавивший `tests/test_VIS02.py`; до коммита — None."""
    out = _git('log', '--format=%H', '--reverse', f'{BASE}..HEAD', '--', 'tests/test_VIS02.py', cwd=cwd)
    if out is None:
        return None
    lines = [ln.strip() for ln in out.decode('utf-8').splitlines() if ln.strip()]
    return lines[0] if lines else None


def _paths(base, end=None, cwd=ROOT):
    """Пути `git diff --name-only base end`; end=None — рабочее дерево против base (отслеживаемые изменения +
    неотслеживаемые файлы) — состояние до закрывающего коммита. None — git недоступен."""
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
    """Пути вне «Разрешённых путей» (ALLOWED_RX) — тело граничного теста."""
    return [p for p in paths if not any(re.match(rx, p) for rx in ALLOWED_RX)]


def in_forbidden(paths):
    """Пути, совпавшие с «Не входит» (FORBIDDEN_RX)."""
    return [p for p in paths if any(re.search(rx, p) for rx in FORBIDDEN_RX)]


def _task_and_full_paths(cwd=ROOT):
    """(пути VIS-02, весь дифф от базы): после коммита — замороженные на закрывающем коммите (дифф от START,
    чтобы чужие коммиты BASE..START не влияли), до коммита — рабочее дерево против START/BASE."""
    end = _closing_commit(cwd=cwd)
    task = _paths(START, end, cwd=cwd) if end else _paths(START, cwd=cwd)
    full = _paths(BASE, end, cwd=cwd) if end else _paths(BASE, cwd=cwd)
    return task, full


def test_inv_vis4_boundary_task_diff_within_allowed_and_no_forbidden():
    """Границы: изменения VIS-02 (от коммита спеки `a550ae1` до закрывающего коммита VIS-02; до коммита —
    рабочее дерево) ⊆ «Разрешённые пути» спеки; путей из «Не входит» нет; в диффе от базы `31027a8` нет
    ничего, кроме унаследованных путей прошлых задач и разрешённых VIS-02."""
    task, full = _task_and_full_paths()
    inherited = _paths(BASE, START)
    if task is None or full is None or inherited is None:
        pytest.skip('нет git-объектов базы/старта/закрывающего коммита (границы диффа задачи)')
    assert task, 'дифф VIS-02 пуст — граничный тест не проверил бы ничего'
    outside = outside_allowed(task)
    assert outside == [], f'вне разрешённых путей: {outside}'
    forbidden = in_forbidden(task)
    assert forbidden == [], f'пути из «Не входит»: {forbidden}'
    unknown = [p for p in full if p not in set(inherited) and not any(re.match(rx, p) for rx in ALLOWED_RX)]
    assert unknown == [], f'в диффе от базы не унаследованные и не разрешённые VIS-02 пути: {unknown}'


def test_inv_vis4_boundary_detectors_lists():
    """Детектор списков: путь вне разрешённых → нарушение; запрещённые пути (файлы хеша инструмента, манифесты,
    фигурные файлы, ноутбуки, test_ENV46/28/V8, env/js кроме plotly-theme, docs/decisions) → нарушение;
    разрешённые пути VIS-02 — нет."""
    assert outside_allowed(['README.md']) == ['README.md']
    assert outside_allowed(['env/vendor/fonts/Inter-latin.woff2', 'env/vendor/vendor.json', 'env/css/app.css',
                            'env/js/plotly-theme.js', 'design/tokens.json', 'design/build_tokens.py',
                            'figures/fonts/Inter-Regular.ttf', 'figures/fonts/fonts.json',
                            'tests/test_VIS02.py', 'tests/test_VIS01.py', 'tests/README.md', 'tests/test_ENV01.py',
                            'specs/VIS-02.md', 'reports/coder-VIS-02.md', 'reports/cycles/VIS-02-round-1.json']) == []
    assert outside_allowed(['figures/fonts/manifest.json']) == ['figures/fonts/manifest.json']
    banned = ['figures/runner.py', 'figures/rc/matplotlibrc', 'figures/build.py', 'figures/restyle_gif.py',
              'figures/palette.py', 'figures/fix_dark_svg.py', 'figures/style/dark.mplstyle',
              'figures/heavy.json', 'figures/interact.json', 'figures/timeouts.json', 'tests/exec_helpers.py',
              'figures/l06/manifest.json', 'figures/fonts/manifest.json', 'figures/l06/c1-light.svg',
              'figures/l06/c1.png', 'figures/l06/c1.gif', 'tests/test_ENV46.py', 'tests/test_ENV28.py',
              'tests/test_V8.py', '1. Дизайн и анализ экспериментов/06. X/lecture.ipynb', 'site/build_site.py',
              'env/build.py', 'env/index.html', 'env/css/html-output.css', 'env/js/render.js',
              'docs/decisions/0047-visual-language.md', 'docs/PROGRESS.md', 'IMPROVEMENT-BACKLOG.md']
    assert [p for p in banned if not any(re.search(rx, p) for rx in FORBIDDEN_RX)] == []


def _synthetic_repo(tmp_path, commits):
    """Синтетическая история: commits — [(сообщение, [пути])]; каждый коммит пишет в путь строку-сообщение.
    Возвращает (каталог, [sha коммитов]). Без git — skip с причиной."""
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
        ok = _git('add', '-A', cwd=repo) is not None
        ok = ok and _git('-c', 'user.name=vis02', '-c', 'user.email=vis02@example.com',
                         'commit', '-q', '-m', msg, cwd=repo) is not None
        head = _git('rev-parse', 'HEAD', cwd=repo) if ok else None
        sha = head.decode('ascii').strip() if head else None
        assert sha and sha not in shas, f'синтетический коммит «{msg}» не создан'
        shas.append(sha)
    return repo, shas


def test_inv_vis4_boundary_detector_synthetic_history(tmp_path):
    """Детектор на синтетической истории (base → спека=START → VIS-02 → позже): путь, изменённый ПОСЛЕ
    закрывающего коммита, в дифф VIS-02 не попадает; запрещённый путь внутри задачи ловится in_forbidden;
    путь вне списка — outside_allowed."""
    repo, (_, start, task, _) = _synthetic_repo(tmp_path / 'later', [
        ('base', ['README.md']), ('spec', ['specs/VIS-02.md']),
        ('task', ['design/tokens.json', 'env/vendor/fonts/Inter-latin.woff2']),
        ('later', ['figures/build.py'])])
    task_paths = _paths(start, task, cwd=repo)
    assert task_paths == ['design/tokens.json', 'env/vendor/fonts/Inter-latin.woff2'], task_paths
    assert outside_allowed(task_paths) == [] and in_forbidden(task_paths) == []
    assert 'figures/build.py' in _paths(start, 'HEAD', cwd=repo)          # дефект с HEAD воспроизведён
    repo, (_, start, task, _) = _synthetic_repo(tmp_path / 'mutant', [
        ('base', ['README.md']), ('spec', ['specs/VIS-02.md']),
        ('task', ['design/tokens.json', 'figures/build.py']), ('later', ['tests/test_B05.py'])])
    mutant = _paths(start, task, cwd=repo)
    assert in_forbidden(mutant) == ['figures/build.py']
    assert outside_allowed(['README.md']) == ['README.md']
