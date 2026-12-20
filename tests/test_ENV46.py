"""ENV-46 — GIF-анимации лекций в теме, а не на белом холсте.

Постановка — бриф ведущего (претензия заказчика: «Наивный Бутстреп» в л01 — «всегда на белом фоне»); спеки нет.
Шесть анимаций (л01, л02 ×2, л04, л06, л14) были вставлены base64 в markdown-ячейки; генераторов в репозитории
нет. Теперь каждая — файл `assets/<name>.gif` рядом с ноутбуком (байт-в-байт прежняя вставка) со ссылкой
`<img src="assets/<name>.gif">` и парой тем `<name>-light.gif` / `<name>-dark.gif` (механизм ENV-13, л10).
Тёмная версия — та же анимация с перекрашенными таблицами цветов (`figures/restyle_gif.py`).

Инварианты (нумерация продолжает ENV-серию после ENV-87):

  ENV-91  структурный  во всех ноутбуках корпуса нет `data:image/gif` (ни в `source`, ни в `outputs`); gif-ссылки
                         markdown — ровно 3: `assets/l06_rollout.gif` (л06), `assets/l14_thompson.gif` (л14),
                         `assets/l10_recursion.gif` (л10), по одной на файл в папке занятия. Четыре бывшие
                         анимации л01/л02 (×2)/л04 заменены PNG-кадрами (FRAME_REFS, VIS-08a); при этом все
                         7×3 gif-файлов (`<name>.gif` + пара тем) остаются на диске (ENV-92/93/94/96).
  ENV-92  структурный  у каждого `assets/<name>.gif` есть пара: `-light.gif` байт-в-байт равен исходнику; `-dark.gif`
                         — тот же файл с заменёнными только таблицами цветов (прочие байты совпадают, размер равен).
  ENV-93  пиксельный   тёмная версия: почти белых пикселей (все каналы ≥ 240) не больше 5 % в каждом кадре,
                         холст — цвет `--bg` тёмной темы; светлая — белый холст. Число кадров, размеры, задержки
                         и число повторов у пары совпадают (анимация та же).
  ENV-94  исходники    перекраска воспроизводима и в палитре темы: `restyle_gif(исходник)` байт-в-байт даёт файл
                         `-dark.gif`; константы `DARK_BG`/`DARK_TEXT` равны `--bg`/`--text` тёмной темы app.css.
  ENV-95  структурный  в собранном «Лектории» theme-пары — все 7 (3 gif + 4 PNG-кадра): `cell.media[ref] ==
                         {light, dark}`, путь = `asset_base + <ref без расширения>-<тема><расширение>`, файлы
                         пары в бандле байт-в-байт равны исходникам занятия; множество theme-пар точно равно 7.
  ENV-96  детектор     подмена белого в тёмный файл ловится пиксельным критерием ENV-93: светлый файл под видом
                         тёмного и тёмный с перекрашенным в белый холстом — красные; настоящие тёмные — зелёные.
"""
import importlib.util
import io
import json
import re
from pathlib import Path

from PIL import Image, ImageChops, ImageSequence

from exec_helpers import ROOT

COURSE = ROOT / '1. Дизайн и анализ экспериментов'
ENV_CSS = ROOT / 'env' / 'css' / 'app.css'
TOOL = ROOT / 'figures' / 'restyle_gif.py'
WHITE_MIN = 240          # «почти белый»: каждый канал не меньше
MAX_WHITE_SHARE = 0.05   # ENV-93: доля таких пикселей в кадре тёмной версии
# (занятие, файл анимации без расширения) — 7 файлов на диске (3 ссылки + 4 PNG-кадра после VIS-08a)
GIFS = [('01', 'l01_bootstrap'), ('02', 'l02_power_n'), ('02', 'l02_peeking'), ('04', 'l04_bh'),
        ('06', 'l06_rollout'), ('14', 'l14_thompson'), ('10', 'l10_recursion')]
# gif-ссылки markdown корпуса — ровно 3 (л06, л14, л10); в л01/л02/л04 GIF заменены PNG-кадрами.
GIF_REFS = [('06', 'l06_rollout'), ('14', 'l14_thompson'), ('10', 'l10_recursion')]
# PNG-кадры вместо бывших GIF: у каждого пара тем `<имя>-light.png` / `<имя>-dark.png`.
FRAME_REFS = [('01', 'l01_bootstrap'), ('02', 'l02_power_n'), ('02', 'l02_peeking'), ('04', 'l04_bh')]
IMG_SRC = re.compile(r'<img\b[^>]*\bsrc="([^"]+)"|!\[[^\]]*\]\(([^)\s]+)')


def _tool():
    spec = importlib.util.spec_from_file_location('restyle_gif_u46', str(TOOL))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _folder(num):
    hits = [d for d in COURSE.iterdir() if d.is_dir() and d.name.split('. ', 1)[0] == num]
    assert len(hits) == 1, hits
    return hits[0]


def _notebooks():
    return sorted(p for p in COURSE.rglob('*.ipynb') if '.ipynb_checkpoints' not in p.parts)


def _lesson_num(nbp):
    return nbp.parent.name.split('. ', 1)[0]


def _corpus_notebooks():
    """[(номер занятия, ноутбук, папка ноутбука), …] — все ноутбуки корпуса."""
    return [(_lesson_num(nbp), json.loads(nbp.read_text(encoding='utf-8')), nbp.parent)
            for nbp in _notebooks()]


def gif_refs_of(nb, notebook_dir):
    """ENV-91: gif-ссылки markdown-ячеек ноутбука — [(абсолютный путь цели, ref), …]."""
    out = []
    for cell in nb.get('cells', []):
        if cell.get('cell_type') != 'markdown':
            continue
        for md, html in IMG_SRC.findall(''.join(cell.get('source', []))):
            ref = md or html
            if ref.lower().endswith('.gif'):
                out.append(((Path(notebook_dir) / ref).resolve(), ref))
    return out


def gif_ref_problems(notebooks, expected=None):
    """ENV-91: чистая проверка корпуса `notebooks` = [(номер, nb, папка), …].
    `data:image/gif` нет; gif-ссылки markdown — ровно `expected` (по умолчанию GIF_REFS): по одной на файл
    `assets/<имя>.gif` в папке занятия, файл существует и начинается с GIF87a/GIF89a; иных gif-ссылок нет."""
    expected = GIF_REFS if expected is None else expected
    problems, refs = [], []
    for num, nb, nbdir in notebooks:
        if 'data:image/gif' in json.dumps(nb, ensure_ascii=False):
            problems.append(f'{num}: data:image/gif в ноутбуке')
        refs.extend(gif_refs_of(nb, nbdir))
    expected_paths = {}
    for num, name in expected:
        path = _folder(num) / 'assets' / f'{name}.gif'
        expected_paths[path.resolve()] = (num, name)
        hits = [ref for p, ref in refs if p == path.resolve()]
        if len(hits) != 1:
            problems.append(f'{num}: {name}.gif — gif-ссылок {len(hits)} вместо 1: {hits}')
        elif hits[0] != f'assets/{name}.gif':
            problems.append(f'{num}: {name}.gif — ссылка {hits[0]!r} вместо assets/{name}.gif')
        if not path.is_file():
            problems.append(f'{num}: файл {name}.gif отсутствует')
        elif path.read_bytes()[:6] not in (b'GIF87a', b'GIF89a'):
            problems.append(f'{num}: {name}.gif — не GIF')
    actual_paths = {p for p, _ in refs}
    for p in sorted(actual_paths - set(expected_paths)):
        problems.append(f'лишняя gif-ссылка: {p}')
    for p in sorted(set(expected_paths) - actual_paths):
        num, name = expected_paths[p]
        problems.append(f'нет gif-ссылки: {num}/{name}.gif')
    return problems


def _theme_expected_pairs():
    """(slug, ref) всех theme-пар бандла по фактам: 3 gif + 4 PNG-кадра = 7."""
    out = set()
    for num, name in GIF_REFS:
        out.add((f'l{num}', f'assets/{name}.gif'))
    for num, name in FRAME_REFS:
        out.add((f'l{num}', f'assets/{name}.png'))
    return out


def bundle_theme_pairs(env_dir):
    """ENV-95: (slug, ref) всех theme-пар (`cell.media`) в данных бандла."""
    env_dir = Path(env_dir)
    out = set()
    manifest = json.loads((env_dir / 'manifest.json').read_text(encoding='utf-8'))
    for entry in manifest['lessons']:
        data = json.loads((env_dir / 'data' / f'{entry["slug"]}.json').read_text(encoding='utf-8'))
        for cell in data['cells']:
            for ref in (cell.get('media') or {}):
                out.add((entry['slug'], ref))
    return out


def theme_pair_problems(env_dir):
    """ENV-95: все theme-пары бандла (gif и PNG-кадры): `cell.media[ref] == {light, dark}` (ровно эти ключи),
    путь = `asset_base + <ref без расширения>-<тема><расширение>`, файлы бандла байт-в-байт равны файлам пары
    в занятии, `ref in cell['source']`; множество theme-пар точно равно 7 (3 gif + 4 PNG-кадра)."""
    env_dir = Path(env_dir)
    manifest = json.loads((env_dir / 'manifest.json').read_text(encoding='utf-8'))
    problems, seen = [], set()
    for entry in manifest['lessons']:
        slug = entry['slug']
        data = json.loads((env_dir / 'data' / f'{slug}.json').read_text(encoding='utf-8'))
        base = data['asset_base']
        lesson_root = ROOT / entry['folder']
        for cell in data['cells']:
            for ref, pair in (cell.get('media') or {}).items():
                seen.add((slug, ref))
                if set(pair) != {'light', 'dark'}:
                    problems.append(f'{slug}: {ref}: ключи пары {sorted(pair)} вместо [dark, light]')
                    continue
                suffix = Path(ref).suffix
                stem = ref[:-len(suffix)] if suffix else ref
                for theme in ('light', 'dark'):
                    want = f'{base}{stem}-{theme}{suffix}'
                    if pair[theme] != want:
                        problems.append(f'{slug}: {ref}: {theme} = {pair[theme]!r}, ожидается {want!r}')
                        continue
                    bundled = env_dir / pair[theme]
                    original = lesson_root / pair[theme][len(base):] if pair[theme].startswith(base) else None
                    if not bundled.is_file():
                        problems.append(f'{slug}: {ref}: нет файла бандла {pair[theme]}')
                    elif original is None or not original.is_file():
                        problems.append(f'{slug}: {ref}: нет файла занятия {stem}-{theme}{suffix}')
                    elif bundled.read_bytes() != original.read_bytes():
                        problems.append(f'{slug}: {ref}: файл бандла {theme} не равен исходнику занятия')
                if ref not in cell.get('source', ''):
                    problems.append(f'{slug}: {ref}: ссылки нет в source ячейки')
    expected = _theme_expected_pairs()
    for item in sorted(expected - seen):
        problems.append(f'нет theme-пары: {item[0]} {item[1]}')
    for item in sorted(seen - expected):
        problems.append(f'лишняя theme-пара: {item[0]} {item[1]}')
    return problems


def _near_white_share(img):
    """Доля пикселей, у которых каждый канал ≥ WHITE_MIN (масками PIL)."""
    img = img.convert('RGB')
    mask = None
    for k in range(3):
        m = img.getchannel(k).point(lambda v: 255 if v >= WHITE_MIN else 0)
        mask = m if mask is None else ImageChops.multiply(mask, m)
    return mask.histogram()[255] / (img.size[0] * img.size[1])


def _hexrgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def _dark_palette(css):
    block = re.search(r':root\[data-theme="dark"\]\s*\{([^}]*)\}', css).group(1)
    return dict(re.findall(r'(--[a-z-]+):\s*(#[0-9a-fA-F]{6})', block))


def _white_errors(dark_bytes, light_bytes=None):
    """Ошибки пиксельного критерия ENV-93 для пары (пустой список — норма)."""
    dark = Image.open(io.BytesIO(dark_bytes))
    errs = []
    for i, frame in enumerate(ImageSequence.Iterator(dark)):
        share = _near_white_share(frame)
        if share > MAX_WHITE_SHARE:
            errs.append(f'кадр {i}: почти белых пикселей {share:.1%} > {MAX_WHITE_SHARE:.0%}')
    if light_bytes is not None:
        light = Image.open(io.BytesIO(light_bytes))
        if (light.size != dark.size or getattr(light, 'n_frames', 1) != getattr(dark, 'n_frames', 1)
                or light.info.get('loop') != dark.info.get('loop')):
            errs.append('размер, число кадров или число повторов пары различаются')
        for i, (fl, fd) in enumerate(zip(ImageSequence.Iterator(light), ImageSequence.Iterator(dark))):
            if fl.info.get('duration') != fd.info.get('duration'):
                errs.append(f'кадр {i}: задержка различается')
            if _near_white_share(fl) < 0.6:
                errs.append(f'кадр {i}: светлая версия перестала быть белой')
    return errs


# ---------------------------------------------------------------- ENV-91 / ENV-92: исходники

def test_env91_no_embedded_gifs_and_files_are_referenced():
    """ENV-91: в корпусе нет `data:image/gif`; gif-ссылок markdown ровно 3 (л06, л14, л10) — по одной на файл
    `assets/<имя>.gif` в папке занятия; файлы существуют и начинаются с GIF87a/GIF89a; других gif-ссылок нет."""
    for nbp in _notebooks():
        raw = nbp.read_text(encoding='utf-8')
        assert 'data:image/gif' not in raw, nbp
    assert gif_ref_problems(_corpus_notebooks()) == []


def test_env92_pair_files_and_dark_differs_only_by_palette():
    """ENV-92: `-light.gif` байт-в-байт равен исходнику; `-dark.gif` — тот же файл, но таблицы цветов (skeleton равен)."""
    rg = _tool()
    for num, name in GIFS:
        src = (_folder(num) / 'assets' / f'{name}.gif').read_bytes()
        light = (_folder(num) / 'assets' / f'{name}-light.gif').read_bytes()
        dark = (_folder(num) / 'assets' / f'{name}-dark.gif').read_bytes()
        assert light == src, (name, 'светлая версия ≠ прежнему файлу')
        assert dark != light, (name, 'тёмная версия совпадает со светлой')
        if name == 'l10_recursion':
            continue                                     # л10 рисуется генератором (ENV-13), не перекраской
        assert len(dark) == len(src), (name, 'размер файла изменился')
        assert rg.skeleton(dark) == rg.skeleton(src), (name, 'помимо палитры изменилось что-то ещё')


# ---------------------------------------------------------------- ENV-93: пиксели

def test_env93_dark_has_no_white_canvas_and_same_animation():
    """ENV-93: в тёмной версии почти белых пикселей ≤ 5 % в каждом кадре (по факту 0), холст --bg; у пары одна анимация."""
    bg = _hexrgb(_dark_palette(ENV_CSS.read_text(encoding='utf-8'))['--bg'])
    for num, name in GIFS:
        assets = _folder(num) / 'assets'
        light, dark = (assets / f'{name}-light.gif').read_bytes(), (assets / f'{name}-dark.gif').read_bytes()
        assert _white_errors(dark, light) == [], name
        first = next(ImageSequence.Iterator(Image.open(io.BytesIO(dark)))).convert('RGB')
        assert first.getpixel((2, 2)) == bg, (name, 'холст тёмной версии не --bg')


# ---------------------------------------------------------------- ENV-94: исходники перекраски

def test_env94_restyle_is_reproducible_and_uses_theme_palette():
    """ENV-94: `restyle_gif(исходник)` == файл `-dark.gif`; DARK_BG/DARK_TEXT инструмента равны --bg/--text app.css."""
    rg = _tool()
    # VIS-02b: DARK_* — атрибуты модуля (константы приходят из figures/palette.py), а не литералы в исходнике.
    consts = {'DARK_BG': rg.DARK_BG, 'DARK_TEXT': rg.DARK_TEXT}
    dark_css = _dark_palette(ENV_CSS.read_text(encoding='utf-8'))
    assert consts == {'DARK_BG': dark_css['--bg'], 'DARK_TEXT': dark_css['--text']}
    assert dark_css['--bg'] == '#111418'
    for num, name in GIFS[:-1]:
        assets = _folder(num) / 'assets'
        assert rg.restyle_gif((assets / f'{name}.gif').read_bytes()) == \
            (assets / f'{name}-dark.gif').read_bytes(), name


# ---------------------------------------------------------------- ENV-95: бандл

def test_env95_bundle_has_theme_pairs(built_site):
    """ENV-95: в «Лектории» ровно 7 theme-пар (3 gif + 4 PNG-кадра): `cell.media[ref] == {light, dark}`, путь с
    сохранением расширения, файлы пары в бандле байт-в-байт равны исходникам занятия, `ref in cell['source']`."""
    env_dir = built_site.out / 'env'
    assert theme_pair_problems(env_dir) == []
    pairs = bundle_theme_pairs(env_dir)
    assert len(pairs) == 7, sorted(pairs)
    assert pairs == _theme_expected_pairs(), sorted(pairs)


# ---------------------------------------------------------------- ENV-96: детекторы

def test_env96_detector_white_in_dark_is_caught():
    """ENV-96: светлый файл под видом тёмного и тёмный с белым холстом — красные по критерию ENV-93."""
    rg = _tool()
    for num, name in GIFS[:-1]:
        assets = _folder(num) / 'assets'
        src = (assets / f'{name}.gif').read_bytes()
        dark = (assets / f'{name}-dark.gif').read_bytes()
        bg = _hexrgb(_dark_palette(ENV_CSS.read_text(encoding='utf-8'))['--bg'])
        mutated = bytearray(dark)                       # холст --bg в таблицах → белый
        for off, n in rg.parse_gif(dark):
            for i in range(n):
                if tuple(dark[off + 3 * i: off + 3 * i + 3]) == bg:
                    mutated[off + 3 * i: off + 3 * i + 3] = b'\xff\xff\xff'
        assert mutated != dark, name
        assert rg.skeleton(bytes(mutated)) == rg.skeleton(src), name   # структурно «пара», ловит только пиксели
        assert any('почти белых' in e for e in _white_errors(bytes(mutated), src)), name
        assert any('почти белых' in e for e in _white_errors(src, src)), name       # светлый под видом тёмного
