"""ENV-46 — GIF-анимации лекций в теме, а не на белом холсте.

Постановка — бриф ведущего (претензия заказчика: «Наивный Бутстреп» в л01 — «всегда на белом фоне»); спеки нет.
Шесть анимаций (л01, л02 ×2, л04, л06, л14) были вставлены base64 в markdown-ячейки; генераторов в репозитории
нет. Теперь каждая — файл `assets/<name>.gif` рядом с ноутбуком (байт-в-байт прежняя вставка) со ссылкой
`<img src="assets/<name>.gif">` и парой тем `<name>-light.gif` / `<name>-dark.gif` (механизм ENV-13, л10).
Тёмная версия — та же анимация с перекрашенными таблицами цветов (`figures/restyle_gif.py`).

Инварианты (нумерация продолжает ENV-серию после ENV-87):

  ENV-91  структурный  во всех ноутбуках корпуса нет `data:image/gif` (ни в `source`, ни в `outputs`); каждая
                         анимация — файл `assets/<name>.gif` в папке занятия, на который ссылается markdown-ячейка.
                         Состав: ровно 7 анимаций — 6 бывших вставок и `l10_recursion` л10.
  ENV-92  структурный  у каждого `assets/<name>.gif` есть пара: `-light.gif` байт-в-байт равен исходнику; `-dark.gif`
                         — тот же файл с заменёнными только таблицами цветов (прочие байты совпадают, размер равен).
  ENV-93  пиксельный   тёмная версия: почти белых пикселей (все каналы ≥ 240) не больше 5 % в каждом кадре,
                         холст — цвет `--bg` тёмной темы; светлая — белый холст. Число кадров, размеры, задержки
                         и число повторов у пары совпадают (анимация та же).
  ENV-94  исходники    перекраска воспроизводима и в палитре темы: `restyle_gif(исходник)` байт-в-байт даёт файл
                         `-dark.gif`; константы `DARK_BG`/`DARK_TEXT` равны `--bg`/`--text` тёмной темы app.css.
  ENV-95  структурный  в собранном «Лектории» у каждой из 7 анимаций `cell.media[ref] == {light, dark}` и файлы
                         пары в бандле байт-в-байт равны исходникам.
  ENV-96  детектор     подмена белого в тёмный файл ловится пиксельным критерием ENV-93: светлый файл под видом
                         тёмного и тёмный с перекрашенным в белый холстом — красные; настоящие тёмные — зелёные.
"""
import ast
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
# (занятие, файл анимации без расширения)
GIFS = [('01', 'l01_bootstrap'), ('02', 'l02_power_n'), ('02', 'l02_peeking'), ('04', 'l04_bh'),
        ('06', 'l06_rollout'), ('14', 'l14_thompson'), ('10', 'l10_recursion')]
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
    """ENV-91: в корпусе нет `data:image/gif`; каждая из 7 анимаций — файл в assets/, на который ссылается markdown."""
    found, refs = [], []
    for nbp in _notebooks():
        raw = nbp.read_text(encoding='utf-8')
        assert 'data:image/gif' not in raw, nbp
        for cell in json.loads(raw)['cells']:
            if cell.get('cell_type') != 'markdown':
                continue
            for md, html in IMG_SRC.findall(''.join(cell.get('source', []))):
                if (md or html).lower().endswith('.gif'):
                    refs.append(((nbp.parent / (md or html)).resolve(), md or html))
    for num, name in GIFS:
        path = _folder(num) / 'assets' / f'{name}.gif'
        found.append(path)
        hits = [ref for p, ref in refs if p == path.resolve()]
        assert len(hits) == 1, (num, name, hits)        # ровно одна ссылка из markdown занятия
        assert hits[0] == f'assets/{name}.gif'
        assert path.read_bytes()[:6] in (b'GIF87a', b'GIF89a')
    assert sorted(p for p, _ in refs) == sorted(p.resolve() for p in found)   # других GIF-ссылок нет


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
    tree = ast.parse(TOOL.read_text(encoding='utf-8'))
    consts = {t.id: ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
              for t in n.targets if isinstance(t, ast.Name) and t.id.startswith('DARK_')}
    dark_css = _dark_palette(ENV_CSS.read_text(encoding='utf-8'))
    assert consts == {'DARK_BG': dark_css['--bg'], 'DARK_TEXT': dark_css['--text']}
    assert dark_css['--bg'] == '#111418'
    for num, name in GIFS[:-1]:
        assets = _folder(num) / 'assets'
        assert rg.restyle_gif((assets / f'{name}.gif').read_bytes()) == \
            (assets / f'{name}-dark.gif').read_bytes(), name


# ---------------------------------------------------------------- ENV-95: бандл

def test_env95_bundle_has_theme_pairs(built_site):
    """ENV-95: в «Лектории» у каждой из 7 анимаций `cell.media[ref] == {light, dark}`, файлы пары = исходники."""
    env_dir = built_site.out / 'env'
    gifs = 0
    for entry in json.loads((env_dir / 'manifest.json').read_text(encoding='utf-8'))['lessons']:
        data = json.loads((env_dir / 'data' / f'{entry["slug"]}.json').read_text(encoding='utf-8'))
        for cell in data['cells']:
            for ref, pair in (cell.get('media') or {}).items():
                if not ref.lower().endswith('.gif'):
                    continue
                gifs += 1
                assert set(pair) == {'light', 'dark'}, (entry['slug'], ref)
                stem = re.sub(r'\.gif$', '', ref, flags=re.I)
                for theme in ('light', 'dark'):
                    assert pair[theme] == f'{data["asset_base"]}{stem}-{theme}.gif'
                    bundled = (env_dir / pair[theme]).read_bytes()
                    assert bundled == (ROOT / entry['folder'] / f'{stem}-{theme}.gif').read_bytes(), pair[theme]
                assert ref in cell['source']
    assert gifs == len(GIFS), gifs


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
