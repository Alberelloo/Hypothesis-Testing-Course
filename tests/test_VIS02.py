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
import shutil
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

def _vendor_font_problems(vendor_dir):
    """Нарушения VIS-4(б) в реестре шрифтов: по записи на каждый файл `fonts/*`, sha256 = файлу, поля/версии/
    лицензия/url; осиротевших файлов нет. Пусто — норма (используется и детектором на мутантах)."""
    problems = []
    try:
        data = json.loads((vendor_dir / 'vendor.json').read_text(encoding='utf-8'))
    except (OSError, ValueError) as e:
        return [f'vendor.json не читается: {e}']
    files = [e.get('file') for e in data if isinstance(e, dict)]
    if len(files) != len(data) or len(set(files)) != len(files):
        problems.append('в vendor.json есть не-записи или дубли file')
    entries = {e['file']: e for e in data if isinstance(e, dict) and str(e.get('file', '')).startswith('fonts/')}
    expected = {'fonts/' + n for names in FONT_FILES.values() for n in names} | {'fonts/' + n for n in LICENSE_FILES}
    if set(entries) != expected:
        problems.append(f'записи fonts/* ≠ ожидаемым: {sorted(set(entries) ^ expected)}')
    actual = {p.relative_to(vendor_dir).as_posix() for p in (vendor_dir / 'fonts').rglob('*') if p.is_file()}
    if actual != set(entries):
        problems.append(f'файлы fonts/* ≠ записям vendor.json: {sorted(actual ^ set(entries))}')
    for rel, e in entries.items():
        missing = {'file', 'version', 'license', 'url', 'sha256'} - set(e)
        if missing:
            problems.append(f'{rel}: в записи нет полей {sorted(missing)}')
            continue
        path = vendor_dir / rel
        if not path.is_file():
            problems.append(f'{rel}: файла нет на диске')
            continue
        if e['sha256'] != _sha256(path):
            problems.append(f'{rel}: sha256 в vendor.json ≠ фактическому файлу')
        if e['license'] != 'SIL OFL 1.1':
            problems.append(f'{rel}: license = {e["license"]!r} ≠ SIL OFL 1.1')
        name = path.name
        if name.endswith('.woff2'):
            fam = 'Inter' if name.startswith('Inter-') else 'JetBrains Mono'
            if name not in FONT_FILES.get(fam, []):
                problems.append(f'{rel}: неожиданное имя woff2')
            want_version = '21' if fam == 'Inter' else '24'
            if e['version'] != want_version:
                problems.append(f'{rel}: version = {e["version"]!r} ≠ {want_version}')
            if not str(e['url']).startswith('https://fonts.gstatic.com/'):
                problems.append(f'{rel}: url = {e["url"]!r} не gstatic')
        else:
            if name not in LICENSE_FILES:
                problems.append(f'{rel}: неожиданный файл лицензии')
            if e['version'] not in ('4.1', '2.304'):
                problems.append(f'{rel}: version = {e["version"]!r}')
            if not str(e['url']).startswith('https://'):
                problems.append(f'{rel}: url = {e["url"]!r}')
    return problems


def test_inv_4_vis4_vendor_fonts_registered_and_hashed():
    """VIS-4 (а, б): `env/vendor/vendor.json` — по записи на каждый файл `env/vendor/fonts/*` (8 woff2 + 2 лицензии),
    sha256 = фактическому файлу, версии Google (21/24) и GitHub-лицензий (4.1/2.304), лицензия SIL OFL 1.1;
    осиротевших файлов нет; вес 8 woff2-сабсетов = 248 036 Б (0,24 МБ), Inter latin sha256 — из adr-0047-facts."""
    problems = _vendor_font_problems(VENDOR_DIR)
    assert problems == [], problems
    total = 0
    for name, size in WOFF2_SIZES.items():
        path = FONT_DIR / name
        assert path.stat().st_size == size, name
        total += path.stat().st_size
    assert total == 248036, total
    # sha256 Inter latin из adr-0047-facts §2.2 (совпал у 400 и 600) — фактический файл
    assert _sha256(FONT_DIR / 'Inter-latin.woff2') == '7607354f1c7c3affaa83d5efbc70b35528d5f4a9d2976f5537c21a5ffc9caa90'


def _font_face_problems(text, css_dir, font_dir, vendor_files=None):
    """Нарушения VIS-4(а, в) в CSS: внешние ссылки/@import, 8 `@font-face` до `:root,`, диапазоны весов Inter
    100 900 / JetBrains Mono 100 800, `font-display: swap`, один относительный `src: url(...)` на файл в
    `font_dir`, unicode-range сабсета, связка с реестром (`vendor_files`). Пусто — норма."""
    problems = []
    if 'http://' in text or 'https://' in text:
        problems.append('внешняя ссылка в app.css')
    if re.search(r'url\(\s*[\'"]?(?:https?:)?//', text):
        problems.append('внешний url() в app.css')
    if '@import' in text:
        problems.append('@import в app.css')
    blocks = _font_faces(text)
    if len(blocks) != 8:
        problems.append(f'@font-face объявлений {len(blocks)} ≠ 8')
    root_pos = text.find(':root,')
    first_face = text.find('@font-face')
    if root_pos < 0 or first_face < 0 or first_face >= root_pos:
        problems.append('@font-face должен быть до блока :root,')
    seen = set()
    for block in blocks:
        family = (_prop(block, 'font-family') or '').strip('\'"')
        if family not in FONT_FILES:
            problems.append(f'неизвестное семейство @font-face: {family!r}')
            continue
        if _prop(block, 'font-weight') != WEIGHT_RANGE[family]:
            problems.append(f'{family}: font-weight = {_prop(block, "font-weight")!r} ≠ {WEIGHT_RANGE[family]!r}')
        if _prop(block, 'font-display') != 'swap':
            problems.append(f'{family}: font-display ≠ swap')
        if _prop(block, 'font-style') != 'normal':
            problems.append(f'{family}: font-style ≠ normal')
        src = _prop(block, 'src') or ''
        if "format('woff2')" not in src:
            problems.append(f'{family}: src без format(woff2)')
        urls = _src_urls(block)
        if len(urls) != 1:
            problems.append(f'{family}: src url() = {urls!r}, ожидался один')
            continue
        url = urls[0]
        if re.match(r'^(?:[a-z]+:)?//', url) or url.startswith('/'):
            problems.append(f'{family}: url() не относительный: {url!r}')
            continue
        target = (css_dir / url).resolve()
        if target.parent != font_dir.resolve():
            problems.append(f'{family}: {url!r} ведёт не в {font_dir}')
            continue
        if not target.is_file():
            problems.append(f'{family}: файл {url!r} не найден')
            continue
        if target.name not in FONT_FILES[family]:
            problems.append(f'{family}: {target.name} не из списка семейства')
        else:
            urange = _prop(block, 'unicode-range') or ''
            pin = UNICODE_PIN[_subset_of(target.name)]
            if pin not in urange:
                problems.append(f'{target.name}: unicode-range без {pin!r}')
        if target.name in seen:
            problems.append(f'файл {target.name} объявлен дважды')
        seen.add(target.name)
    expected = {n for names in FONT_FILES.values() for n in names}
    if seen != expected:
        problems.append(f'объявлены файлы {sorted(seen)} ≠ {sorted(expected)}')
    if vendor_files is not None:
        for name in sorted(seen):
            if f'fonts/{name}' not in vendor_files:
                problems.append(f'fonts/{name}: нет записи в vendor.json')
    return problems


def test_inv_4_vis4_font_face_declarations_in_app_css():
    """VIS-4 (а, в): в `env/css/app.css` 8 объявлений `@font-face`: Inter 100 900 / JetBrains Mono 100 800,
    один файл на сабсет, unicode-range с нужными диапазонами, `font-display: swap`; все `src: url(...)` —
    относительные пути, ведущие в `env/vendor/fonts/` к существующим файлам; внешних http(s)-ссылок нет;
    объявления вне трёх блоков палитры (до `:root,`); связка с `vendor.json`."""
    text = APP_CSS.read_text(encoding='utf-8')
    vendor = {e['file'] for e in json.loads(VENDOR_JSON.read_text(encoding='utf-8'))}
    problems = _font_face_problems(text, APP_CSS.parent, FONT_DIR, vendor)
    assert problems == [], problems


def test_inv_4_vis4_detector_mutants_vendor_and_font_face_caught(tmp_path):
    """VIS-4, детекторы: файл без записи в vendor.json, битый sha256 (запись или файл), осиротевший файл,
    внешний url() и url() на отсутствующий файл в @font-face — нарушение; чистая копия — норма."""
    vendor = tmp_path / 'vendor'
    shutil.copytree(VENDOR_DIR, vendor)
    assert _vendor_font_problems(vendor) == []
    vj = vendor / 'vendor.json'
    data = json.loads(vj.read_text(encoding='utf-8'))

    def write(obj):
        vj.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding='utf-8')

    # (1) битый sha256 в записи
    bad = json.loads(json.dumps(data))
    next(e for e in bad if e['file'] == 'fonts/Inter-latin.woff2')['sha256'] = '0' * 64
    write(bad)
    problems = _vendor_font_problems(vendor)
    assert any('Inter-latin.woff2' in p and 'sha256' in p for p in problems), problems
    # (2) файл без записи в vendor.json
    write([e for e in data if e['file'] != 'fonts/Inter-latin.woff2'])
    problems = _vendor_font_problems(vendor)
    assert any('Inter-latin.woff2' in p for p in problems), problems
    write(data)
    # (3) битый sha256 фактического файла
    victim = vendor / 'fonts' / 'Inter-latin.woff2'
    original = victim.read_bytes()
    victim.write_bytes(original[:-1] + bytes([original[-1] ^ 1]))
    problems = _vendor_font_problems(vendor)
    assert any('Inter-latin.woff2' in p and 'sha256' in p for p in problems), problems
    victim.write_bytes(original)
    # (4) осиротевший файл
    orphan = vendor / 'fonts' / 'Orphan.woff2'
    orphan.write_bytes(b'x')
    problems = _vendor_font_problems(vendor)
    assert any('Orphan.woff2' in p for p in problems), problems
    orphan.unlink()
    assert _vendor_font_problems(vendor) == []

    # (5) @font-face: внешний url() и url() на отсутствующий файл
    css = APP_CSS.read_text(encoding='utf-8')
    vendor_files = {e['file'] for e in data}
    src = "url('../vendor/fonts/Inter-latin.woff2')"
    assert css.count(src) == 1
    ext = css.replace(src, "url('https://fonts.gstatic.com/s/inter/Inter-latin.woff2')", 1)
    problems = _font_face_problems(ext, APP_CSS.parent, FONT_DIR, vendor_files)
    assert any('внешн' in p for p in problems), problems
    missing = css.replace(src, "url('../vendor/fonts/Missing.woff2')", 1)
    problems = _font_face_problems(missing, APP_CSS.parent, FONT_DIR, vendor_files)
    assert any('Missing.woff2' in p for p in problems), problems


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
    js = (env_dir / 'js' / 'plotly-theme.js').read_text(encoding='utf-8')
    assert 'http://' not in js and 'https://' not in js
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


def _closing_commit(cwd=ROOT, base=BASE):
    """Закрывающий коммит VIS-02 — первый коммит после базы, добавивший `tests/test_VIS02.py`; до коммита — None."""
    out = _git('log', '--format=%H', '--reverse', f'{base}..HEAD', '--', 'tests/test_VIS02.py', cwd=cwd)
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


def _task_and_full_paths(cwd=ROOT, base=BASE, start=START):
    """(пути VIS-02, весь дифф от базы): после коммита — замороженные на закрывающем коммите (дифф от START,
    чтобы чужие коммиты BASE..START не влияли), до коммита — рабочее дерево против START/BASE."""
    end = _closing_commit(cwd=cwd, base=base)
    task = _paths(start, end, cwd=cwd) if end else _paths(start, cwd=cwd)
    full = _paths(base, end, cwd=cwd) if end else _paths(base, cwd=cwd)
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


def test_inv_vis4_boundary_closing_commit_freezes_end(tmp_path):
    """Границы, детектор заморозки (урок VIS-01): закрывающий коммит — первый, добавивший `tests/test_VIS02.py`;
    правки ПОСЛЕ него (в т.ч. тестера и запрещённые пути) в дифф задачи не входят, хотя в диффе от базы до HEAD
    они есть; мутант — запрещённый путь внутри диапазона — ловится."""
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / 'frozen', [
        ('base', ['README.md']), ('spec', ['specs/VIS-02.md']),
        ('task', ['tests/test_VIS02.py', 'design/tokens.json']),
        ('later', ['tests/test_VIS02.py', 'figures/build.py'])])
    assert _closing_commit(cwd=repo, base=base) == task
    task_paths, full_paths = _task_and_full_paths(cwd=repo, base=base, start=start)
    assert task_paths == ['design/tokens.json', 'tests/test_VIS02.py'], task_paths
    assert outside_allowed(task_paths) == [] and in_forbidden(task_paths) == []
    assert 'figures/build.py' in _paths(base, 'HEAD', cwd=repo)      # дефект с HEAD воспроизведён
    assert 'figures/build.py' not in full_paths
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / 'mutant', [
        ('base', ['README.md']), ('spec', ['specs/VIS-02.md']),
        ('task', ['tests/test_VIS02.py', 'figures/build.py']),
        ('later', ['tests/test_B05.py'])])
    assert _closing_commit(cwd=repo, base=base) == task
    task_paths, _ = _task_and_full_paths(cwd=repo, base=base, start=start)
    assert in_forbidden(task_paths) == ['figures/build.py']
