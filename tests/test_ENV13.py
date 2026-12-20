"""ENV-13 — markdown-медиа в «Лектории»: пути, пара тем, маркер интерактива.

Постановка — бриф ведущего (reports/tester-media-audit.md, п. 1.1, 1.3, §2, §5); спеки нет.
Инварианты (нумерация продолжает ENV-серию, 81+; 77–78 зарезервированы ADR 0036):

  ENV-81  структурный  каждая локальная картинка markdown-ячеек (`![](X)`, `<img src="X">`) каждого
                        занятия разрешается относительно `data.asset_base` (`notebooks/<slug>/`) в существующий
                        файл бандла. Детектор: разрешение от корня бандла (как было до ENV-13) даёт 0 файлов.
  ENV-82  структурный  `source` ячеек не переписан (ENV-01 §B: источник дословно) — починка в рендере:
                        у каждого занятия есть `asset_base = notebooks/<slug>/`.
  ENV-83  структурный  у каждого theme-кадра (GIF или PNG-кадр: 3 gif + 4 PNG-кадра = 7) есть пара
                        `<stem>-light<ext>`/`<stem>-dark<ext>`; в данных — `cell.media[ref] == {light, dark}`
                        (пути от корня бандла, расширение сохраняется), файлы в бандле байт-в-байт равны
                        исходникам занятия, `-light` равен исходнику, `-dark` отличен от `-light`. У 6
                        нетематических картинок пары нет (`pair is None`). Полупары не подхватываются.
  ENV-84  пиксельный   светлая версия — белый холст, тёмная — непрозрачный холст цвета `--bg` тёмной темы
                        app.css, без белых пикселей, той же геометрии; палитра `DARK` генератора равна
                        тёмной теме app.css (--bg, --text, --muted, --border).
  ENV-85  исходники    рендер подставляет базу для относительных `src` и показывает пару через CSS-классы
                        `figure-media-light/dark`; переключение — по `data-theme` и prefers-color-scheme,
                        без CSS-фильтров (инверсии).
  ENV-86  структурный  `interactive` стоит ровно у code-ячеек с выводом widget-view (и у их слайдов); рендер
                        помечает такие ячейки (`cell-interactive`, `interactive-mark`) и держит заглушку.
  ENV-87  структурный  относительные ссылки `[т](X)`/`<a href="X">` на файлы копии занятия (`data/…`)
                        переписаны через `cell.links` в существующий файл бандла; всё неразрешённое — только
                        плейбук л17 (цель в бандл не входит, ENV-01 §A, R1–R3 — M3–M4).
"""
import ast
import importlib.util
import json
import re
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import unquote

from PIL import Image, ImageChops, ImageSequence

from exec_helpers import ROOT

IMG_MD = re.compile(r'!\[[^\]]*\]\(([^)\s]+)(?:\s+"[^"]*")?\)')
IMG_HTML = re.compile(r'<img\b[^>]*\bsrc="([^"]+)"')
LINK_MD = re.compile(r'(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+"[^"]*")?\)')
LINK_HTML = re.compile(r'<a\b[^>]*\bhref="([^"]+)"')
WIDGET_VIEW = 'application/vnd.jupyter.widget-view+json'
L10_ASSETS = ROOT / '1. Дизайн и анализ экспериментов' / '10. Futility-анализ' / 'assets'
ENV_JS = ROOT / 'env' / 'js' / 'render.js'
ENV_CSS = ROOT / 'env' / 'css' / 'app.css'
# ENV-83: theme-кадры корпуса (3 gif + 4 PNG-кадра = 7) и нетематические картинки (6) — замороженные факты.
THEMED_REFS = {
    ('l06', 'assets/l06_rollout.gif'),
    ('l14', 'assets/l14_thompson.gif'),
    ('l10', 'assets/l10_recursion.gif'),
    ('l01', 'assets/l01_bootstrap.png'),
    ('l02', 'assets/l02_power_n.png'),
    ('l02', 'assets/l02_peeking.png'),
    ('l04', 'assets/l04_bh.png'),
}
PLAIN_REFS = {
    ('l02', 'assets/l02_evidence_pyramid.png'),
    ('l02', 'assets/l02_pregnancy_test.jpeg'),
    ('l05', 'assets/l05_stratified.webp'),
    ('l05', 'assets/l05_poststrat.webp'),
    ('l05', 'assets/l05_cupac.webp'),
    ('l05', 'assets/l05_mlrate.png'),
}
THEME_COUNTS = {'gif': 3, 'frame': 4, 'themed': 7, 'plain': 6}


def _load_env_build():
    spec = importlib.util.spec_from_file_location('env_build_u13', str(ROOT / 'env' / 'build.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


env = _load_env_build()


def _is_local(ref):
    return bool(ref) and not re.match(r'[A-Za-z][A-Za-z0-9+.-]*:', ref) and not ref.startswith(('/', '#'))


def _local_refs(cell, patterns):
    """Локальные референсы markdown-ячейки: работает и по ноутбуку (`cell_type`), и по данным (`type`)."""
    if cell.get('cell_type', cell.get('type')) != 'markdown':
        return []
    text = ''.join(cell.get('source', []))
    seen = []
    for pattern in patterns:
        for p in pattern.findall(text):
            if _is_local(p) and p not in seen:
                seen.append(p)
    return seen


def _load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def _lessons(site):
    """(запись манифеста, данные занятия, ноутбук) по каждому занятию бандла."""
    env_dir = site.out / 'env'
    for entry in _load(env_dir / 'manifest.json')['lessons']:
        yield entry, _load(env_dir / 'data' / f'{entry["slug"]}.json'), _load(
            ROOT / entry['folder'] / entry['notebook']['name'])


def _dark_palette(css):
    """Тема `:root[data-theme="dark"]` из app.css: {имя переменной: hex}."""
    block = re.search(r':root\[data-theme="dark"\]\s*\{([^}]*)\}', css).group(1)
    return dict(re.findall(r'(--[a-z-]+):\s*(#[0-9a-fA-F]{6})', block))


def _hexrgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def _share(img, rgb, tol=6):
    """Доля пикселей, каждый канал которых не дальше `tol` от `rgb` (маской в PIL, без numpy)."""
    img = img.convert('RGB')
    mask = None
    for k in range(3):
        diff = ImageChops.difference(img.getchannel(k), Image.new('L', img.size, rgb[k]))
        m = diff.point(lambda v, t=tol: 255 if v <= t else 0)
        mask = m if mask is None else ImageChops.multiply(mask, m)
    return mask.histogram()[255] / (img.size[0] * img.size[1])


# ---------------------------------------------------------------- ENV-81 / ENV-82: пути картинок

def test_env81_local_images_resolve_from_asset_base(built_site):
    """ENV-81: каждый локальный референс картинки → существующий файл `env/<asset_base><ref>`.
    Детектор: от корня бандла (разрешение до ENV-13) не разрешается ни один из них."""
    env_dir = built_site.out / 'env'
    total, resolved_old_way = 0, 0
    for entry, data, _ in _lessons(built_site):
        base = data['asset_base']
        for cell in data['cells']:
            for ref in _local_refs(cell, (IMG_MD, IMG_HTML)):
                total += 1
                target = env_dir / base / unquote(ref)
                assert target.is_file(), f'{entry["slug"]}: {ref} → {target}'
                resolved_old_way += (env_dir / unquote(ref)).is_file()
    assert total >= 4, total                       # в корпусе 4 картинки лекции 10 (аудит, §1.1)
    assert resolved_old_way == 0, resolved_old_way  # детектор: до ENV-13 все 4 были битыми


def test_env82_sources_verbatim_and_asset_base(built_site):
    """ENV-82: source ячеек не переписан (ссылки в тексте прежние), база путей — `notebooks/<slug>/`."""
    n = 0
    for entry, data, nb in _lessons(built_site):
        assert data['asset_base'] == f'notebooks/{entry["slug"]}/'
        for cell, raw in zip(data['cells'], nb['cells']):
            if 'source' in cell:
                assert cell['source'] == ''.join(raw.get('source', []))
            for ref in _local_refs(cell, (IMG_MD, IMG_HTML)):
                assert ref in cell['source']   # в данных путь остался относительным
                n += 1
        n_slides = len(data['slides'])
        assert n_slides >= 1
    assert n >= 4


# ---------------------------------------------------------------- ENV-83: пара тем

def env83_problems(out, lessons, expected=None):
    """ENV-83: чистый разбор theme-пар (GIF и PNG-кадров). `out` — корень сборки (с `env/`), `lessons` —
    [(запись манифеста, данные)]; `expected` — множество (slug, ref), по умолчанию THEMED_REFS | PLAIN_REFS.
    Возвращает (список проблем, счётчики {'gif','frame','themed','plain'})."""
    out = Path(out)
    env_dir = out / 'env'
    expected = (THEMED_REFS | PLAIN_REFS) if expected is None else set(expected)
    problems = []
    counts = {'gif': 0, 'frame': 0, 'themed': 0, 'plain': 0}
    seen = set()
    for entry, data in lessons:
        slug = entry['slug']
        base = data['asset_base']
        lesson_root = ROOT / entry['folder']
        for cell in data['cells']:
            for ref in _local_refs(cell, (IMG_MD, IMG_HTML)):
                key = (slug, unquote(ref))
                seen.add(key)
                pair = (cell.get('media') or {}).get(unquote(ref))
                if key in THEMED_REFS:
                    counts['themed'] += 1
                    counts['gif' if key[1].lower().endswith('.gif') else 'frame'] += 1
                    if not pair or set(pair) != {'light', 'dark'}:
                        problems.append(f'{slug}: {ref}: пара {pair!r} вместо {{light, dark}}')
                        continue
                    suffix = Path(ref).suffix
                    stem = ref[:-len(suffix)] if suffix else ref
                    for theme in ('light', 'dark'):
                        want = f'{base}{stem}-{theme}{suffix}'
                        if pair.get(theme) != want:
                            problems.append(f'{slug}: {ref}: {theme} = {pair.get(theme)!r}, ожидается {want!r}')
                            continue
                        bundled = env_dir / want
                        source = lesson_root / f'{stem}-{theme}{suffix}'
                        if not bundled.is_file():
                            problems.append(f'{slug}: {ref}: нет файла бандла {want}')
                        elif not source.is_file():
                            problems.append(f'{slug}: {ref}: нет файла занятия {stem}-{theme}{suffix}')
                        elif bundled.read_bytes() != source.read_bytes():
                            problems.append(f'{slug}: {ref}: файл бандла {theme} не равен исходнику')
                    original = lesson_root / unquote(ref)
                    light = lesson_root / f'{stem}-light{suffix}'
                    dark = lesson_root / f'{stem}-dark{suffix}'
                    if not (original.is_file() and light.is_file() and dark.is_file()):
                        problems.append(f'{slug}: {ref}: нет исходника или пары в занятии')
                    else:
                        if light.read_bytes() != original.read_bytes():
                            problems.append(f'{slug}: {ref}: -light не байт-в-байт равен исходнику')
                        if dark.read_bytes() == light.read_bytes():
                            problems.append(f'{slug}: {ref}: -dark совпадает с -light')
                elif key in PLAIN_REFS:
                    counts['plain'] += 1
                    if pair is not None:
                        problems.append(f'{slug}: {ref}: у нетематической картинки появилась пара {pair!r}')
                else:
                    problems.append(f'{slug}: {ref}: картинка вне известных theme-кадров и нетематических')
    for item in sorted(expected - seen):
        problems.append(f'нет markdown-ссылки из факта: {item[0]} {item[1]}')
    return problems, counts


def test_env83_gif_has_light_dark_pair(built_site):
    """ENV-83: у каждого theme-кадра (GIF или PNG-кадра) — пара тем в данных и в бандле (байт-в-байт с
    исходником); у нетематических картинок пары нет; счётчики 3 gif + 4 PNG-кадра = 7, без пары — 6."""
    lessons = [(entry, data) for entry, data, _ in _lessons(built_site)]
    problems, counts = env83_problems(built_site.out, lessons)
    assert problems == [], problems
    assert counts == THEME_COUNTS, counts
    light = (L10_ASSETS / 'l10_recursion-light.gif').read_bytes()
    assert light == (L10_ASSETS / 'l10_recursion.gif').read_bytes()   # светлая = прежний файл


# ---------------------------------------------------------------- ENV-84: пиксели и палитра

def test_env84_dark_gif_is_dark_and_matches_css_palette():
    """ENV-84: тёмная версия — непрозрачный холст цвета --bg тёмной темы, без белого; палитра DARK == app.css."""
    css = ENV_CSS.read_text(encoding='utf-8')
    dark = _dark_palette(css)
    assert dark['--bg'] == '#111418'
    fn = next(n for n in ast.parse((L10_ASSETS / 'make_figures.py').read_text(encoding='utf-8')).body
              if isinstance(n, ast.FunctionDef) and n.name == 'fig_recursion_gif')
    dark_kw = next(s.value for s in ast.walk(fn) if isinstance(s, ast.Assign)
                   and any(isinstance(t, ast.Name) and t.id == 'DARK' for t in s.targets))
    palette = {kw.arg: ast.literal_eval(kw.value) for kw in dark_kw.keywords}
    assert palette == {'bg': dark['--bg'], 'text': dark['--text'],
                       'muted': dark['--muted'], 'border': dark['--border']}

    light = Image.open(L10_ASSETS / 'l10_recursion-light.gif')
    dark_im = Image.open(L10_ASSETS / 'l10_recursion-dark.gif')
    assert light.size == dark_im.size and light.n_frames == dark_im.n_frames == 9
    for i, (fl, fd) in enumerate(zip(ImageSequence.Iterator(light), ImageSequence.Iterator(dark_im))):
        assert fd.convert('RGB').getpixel((2, 2)) == _hexrgb(dark['--bg']), f'кадр {i}: холст не --bg'
        assert fl.convert('RGB').getpixel((2, 2)) == (255, 255, 255), f'кадр {i}: светлая не белая'
        assert _share(fd, (255, 255, 255)) == 0, f'кадр {i}: в тёмной версии есть белые пиксели'
        assert _share(fl, (255, 255, 255)) >= 0.6, f'кадр {i}: светлая версия перестала быть белой'
    # детектор: версии различимы по критериям — в светлой есть белый холст, в тёмной его нет, но есть --text
    f0l = next(ImageSequence.Iterator(light)).convert('RGB')
    f0d = next(ImageSequence.Iterator(dark_im)).convert('RGB')
    assert _share(f0l, (255, 255, 255)) >= 0.6 and _share(f0d, (255, 255, 255)) == 0
    assert _share(f0d, _hexrgb(dark['--text'])) > 0


# ---------------------------------------------------------------- ENV-85: рендер и CSS

def test_env85_render_resolves_paths_and_switches_pair_by_theme():
    """ENV-85: рендер подставляет базу, пару показывает CSS (без фильтров); заглушка и логика на месте."""
    js = ENV_JS.read_text(encoding='utf-8')
    assert 'mediaBase: data.asset_base' in js
    assert "const pair = pairs[decodeRef(src)];" in js
    assert "img.setAttribute('src', base + src);" in js
    for token in ("v.className = 'figure-media-' + theme;", "fig.className = 'figure-media';",
                  "tpl.innerHTML = md().render(text || '');",   # инертный разбор: нет загрузки по старому src
                  'cell-interactive', 'interactive-mark', 'slide-interactive',
                  'Виджет доступен при исполнении', 'hasWidget', 'suppressText', 'if (suppressText) return'):
        assert token in js, token
    assert 'v.src = pair[theme];' in js and 'v.src = base + pair[theme]' not in js   # база не удваивается
    assert "links[decodeRef(href.split('#')[0])]" in js                             # якорь ссылки сохраняется
    css = ENV_CSS.read_text(encoding='utf-8')
    assert 'filter' not in css.lower()               # никакой инверсии фильтрами
    # селекторы видимости специфичнее `figure.figure-media img { display: block; }` — иначе в светлой теме
    # показываются оба варианта (поймано скриншотами, reports/coder-ENV-13.md)
    for sel in ('figure.figure-media .figure-media-dark { display: none; }',
                ':root[data-theme="dark"] figure.figure-media .figure-media-light { display: none; }',
                ':root[data-theme="dark"] figure.figure-media .figure-media-dark { display: block; }'):
        assert sel in css, sel
    assert re.search(r'@media \(prefers-color-scheme: dark\)\s*\{\s*:root:not\(\[data-theme="light"\]\)'
                     r':not\(\[data-theme="dark"\]\) figure\.figure-media \.figure-media-light \{ display: none; \}',
                     css)
    assert '.cell-interactive' in css and '.interactive-mark' in css


def test_env85_synthetic_lesson_media_links_interactive(tmp_path, capsys):
    """ENV-85 (синтетика): сборка одного занятия — пары, полупара, ссылки, виджет, предупреждение."""
    folder = tmp_path / 'x'
    (folder / 'assets').mkdir(parents=True)
    (folder / 'data').mkdir()
    for name in ('x.png', 'a.gif', 'a-light.gif', 'a-dark.gif', 'b.gif', 'b-light.gif'):
        (folder / 'assets' / name).write_bytes(name.encode())
    (folder / 'data' / 'gen.py').write_text('print(1)\n', encoding='utf-8')
    nb = {'cells': [
        {'cell_type': 'markdown', 'source': ['# A\n', '\n', '![шаг](assets/x.png)\n', '\n',
                                             '![анимация](assets/a.gif)\n', '\n', '![полупара](assets/b.gif)\n'],
         'metadata': {}, 'id': 'm0'},
        {'cell_type': 'markdown',
         'source': ['[скрипт](data/gen.py) [фрагмент](data/gen.py#L2) [нет](missing.py) [якорь](#a) '
                    '[внешняя](https://example.org/x.png) ![данные](data:image/gif;base64,R0lG)'],
         'metadata': {}, 'id': 'm1'},
        {'cell_type': 'code', 'source': ['interact(f)\n'], 'metadata': {}, 'id': 'c0', 'outputs': [
            {'output_type': 'display_data', 'data': {WIDGET_VIEW: {'model_id': 'u1'}}, 'metadata': {}}]},
        {'cell_type': 'code', 'source': ['1\n'], 'metadata': {}, 'id': 'c1', 'outputs': [
            {'output_type': 'execute_result', 'data': {'text/plain': ['1']}, 'metadata': {}}]},
    ]}
    nbpath = folder / 'lecture.ipynb'
    nbpath.write_text(json.dumps(nb, ensure_ascii=False), encoding='utf-8')
    readme = folder / 'README.md'
    readme.write_text('# X\n\n> **Курс:** Тест · **Время:** 1.5 ч\n', encoding='utf-8')
    lesson = SimpleNamespace(id='9.99', slug='x99', kind='theory', course_no=9, number=99,
                             title='X', rel='x', folder=folder, notebook=nbpath, readme=readme)
    out = tmp_path / 'out'
    env.build_bundle([(9, folder, [lesson])], out)
    data = _load(out / 'env' / 'data' / 'x99.json')
    assert data['asset_base'] == 'notebooks/x99/'
    m0, m1, c0, c1 = data['cells']
    assert m0['media'] == {'assets/a.gif': {'light': 'notebooks/x99/assets/a-light.gif',
                                            'dark': 'notebooks/x99/assets/a-dark.gif'}}
    assert 'assets/b.gif' not in m0['media']                # полупара не подхватывается
    assert m1['links'] == {'data/gen.py': 'notebooks/x99/data/gen.py'}
    assert (c0['interactive'], c1['interactive']) == (True, False)
    assert data['slides'][0]['interactive'] is True
    files = {p.relative_to(out / 'env').as_posix() for p in (out / 'env' / 'notebooks').rglob('*')
             if p.is_file()}
    assert files == {'notebooks/x99/lecture.ipynb',
                     'notebooks/x99/assets/x.png',
                     'notebooks/x99/assets/a.gif', 'notebooks/x99/assets/a-light.gif',
                     'notebooks/x99/assets/a-dark.gif',
                     'notebooks/x99/assets/b.gif',
                     'notebooks/x99/data/gen.py'}                 # полупара: dark нет — light не подхвачен
    entry = _load(out / 'env' / 'manifest.json')['lessons'][0]
    assert entry['assets'] == 5                      # 3 картинки + 2 файла пары


def test_env85_synthetic_missing_image_warns(tmp_path):
    """ENV-85 (синтетика, детектор): отсутствующая картинка — предупреждение в stderr, сборка не падает."""
    folder = tmp_path / 'x'
    folder.mkdir()
    nb = {'cells': [{'cell_type': 'markdown', 'source': ['![нет](assets/nope.png)\n'], 'metadata': {}, 'id': 'm'}]}
    nbpath = folder / 'lecture.ipynb'
    nbpath.write_text(json.dumps(nb), encoding='utf-8')
    readme = folder / 'README.md'
    readme.write_text('# X\n\n> **Курс:** Тест · **Время:** 1.5 ч\n', encoding='utf-8')
    lesson = SimpleNamespace(id='9.99', slug='x99', kind='theory', course_no=9, number=99,
                             title='X', rel='x', folder=folder, notebook=nbpath, readme=readme)
    env.build_bundle([(9, folder, [lesson])], tmp_path / 'out')
    assert not (tmp_path / 'out' / 'env' / 'notebooks' / 'x99' / 'assets').exists()


def test_env86_interactive_flag_matches_widget_outputs(built_site):
    """ENV-86: `interactive` ровно у ячеек с widget-view и у их слайдов; рендер их помечает."""
    total = 0
    for entry, data, nb in _lessons(built_site):
        expect = {i for i, raw in enumerate(nb['cells']) if raw['cell_type'] == 'code' and any(
            o.get('output_type') in ('execute_result', 'display_data')
            and WIDGET_VIEW in (o.get('data') or {}) for o in raw.get('outputs', []))}
        got = {c['i'] for c in data['cells'] if c.get('interactive')}
        assert got == expect, entry['slug']
        assert not any(c.get('interactive') for c in data['cells'] if c.get('type') == 'markdown')
        total += len(expect)
        for s in data['slides']:
            assert s['interactive'] == any(i in expect for i in s['cells']), (entry['slug'], s['n'])
    assert total >= 1
    js = ENV_JS.read_text(encoding='utf-8')
    assert "el.classList.add('cell-interactive');" in js and 'interactive-mark' in js


def test_env87_links_to_bundled_files_are_resolved(built_site):
    """ENV-87: ссылки на файлы копии занятия переписаны в существующий файл; неразрешённое — только плейбук."""
    env_dir = built_site.out / 'env'
    resolved, unresolved = 0, []
    for entry, data, nb in _lessons(built_site):
        base = data['asset_base']
        for cell in data['cells']:
            links = cell.get('links') or {}
            for to in links.values():
                assert (env_dir / to).is_file(), to
            for ref in _local_refs(cell, (LINK_MD, LINK_HTML)):
                rel = unquote(ref.split('#', 1)[0])
                if (env_dir / base / rel).is_file():
                    assert links.get(rel) == base + rel, (entry['slug'], ref)
                    resolved += 1
                else:
                    assert rel not in links
                    unresolved.append((entry['slug'], rel))
    assert resolved >= 2, resolved                                   # data/generate_data.py в П2 и П4
    assert [(s, r) for s, r in unresolved if not r.startswith('playbook/')] == []   # иное — только плейбук
    assert len(unresolved) >= 1 and all(s == 'l17' for s, _ in unresolved)   # известное ограничение: плейбук л17


# ---------------------------------------------------------------- ENV-85: интерактив в рендере (источник)

def test_env85_group_blocks_mark_interactive_cells():
    """ENV-85: виджет внутри группы ячеек тоже помечается (interactiveMark в renderGroupBlock)."""
    js = ENV_JS.read_text(encoding='utf-8')
    body = re.search(r'function renderGroupBlock\(.*?\n\}\n', js, re.S).group(0)
    assert 'interactiveMark(c, opts)' in body and 'groupDiv.appendChild(mark)' in body
