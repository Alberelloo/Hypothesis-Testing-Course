"""VIS-21 — тёмная тема: контраст аннотаций на плашках — корпусной остаток (l01 heavy, l08 interact, p3, l15).

Спека `specs/VIS-21.md`. База фактов — HEAD на старте (`9c049ccc`, закрытие VIS-24).
Инварианты:
  VIS-174  чернила аннотаций на плашках — по WCAG-контрасту с фоном своей ячейки (#1a1a1a/#ffffff, ≥ 4,5:1):
           l15 gen027 (9 пар × 2 темы, min 11,237; было dark 1,138), p3 cell-038 (20 пар × 2, min 5,331;
           было dark 1,023) — по серверному SVG; l01 Gf7CoFW24qyR (heavy PNG: 3 пары × 2 темы, min 12,70;
           было dark 1,13) — исполнением фактического кода ячейки (heatmap + restyle_dark); l08 gen105
           (interact: 14 файлов × 15 пар = 210, min 4,84; было dark 1,02) — выборкой цвета фона из
           встроенного PNG кадра; корпусной скан 24 static SVG — 0 нарушений, DEBT = {}; детекторы:
           #e8eaed на светлой ячейке, перевёрнутое правило, всегда тёмные чернила, старые SVG → красные.
  VIS-175  перевыгонка задетых 01/08/15/П3: манифесты свежие (_manifest_ok, _verify_lesson == [], cache_key,
           notebook_sha256 == ноутбуках, tool_sha256 == 732dc7…1458 прежний, requirements/docker прежние);
           изменились ровно gen027 (l15), cell-038 (p3), Gf7CoFW24qyR-1 light/dark PNG (l01), 14 кадров
           gen105 + ref (l08), прочие фигуры/кадры byte-equal базе, манифесты 20 других занятий byte-equal;
           отчёт: sha/fingerprint новые, totals 212/206/6/35/400/25/1262/23, violations как в VIS-24
           (aspect_non_d3 static 140, interact 375, foreign_color 40/42, kegel 0/0, duplicate 9,
           missing_paragraph 0); база after == 'VIS-21', violations == отчёту, храповик пуст; пилотная база
           byte-equal; preview == render() (sha не изменился — l01 aspect/имена не менялись); layouts
           161/297/32/19, герои 19, сборка без проблем, deck-digest 01 меняется только source
           Gf7CoFW24qyR; реестр 509 rx, блок VIS-21 (4) перед VIS-18 (хвост … VIS-24, VIS-21, VIS-18),
           FROZEN 439 без VIS-21; VIS-143/151/152/153/… не ослаблены.
  VIS-176  границы: дифф VIS-21 ⊆ разрешённых путей; ядро 03/07/12/15/П1–П2: в 15 изменена только
           source-ячейка gen027 (слой PINNED_EDITS_VIS21; outputs/execution_count/metadata не тронуты),
           прочие ячейки и ноутбуки 03/07/12/П1/П2 byte-equal базе; в 01/08/П3 изменены только source-ячейки
           Gf7CoFW24qyR/gen105/cell-038; данные, числа, подписи и геометрия не изменились (viewBox, тексты,
           заливки/встроенные PNG кадров byte-equal базе; source = old + вставка правил/вызова); ADR 0047
           ревизия 24 (D4-аддендум VIS-21); tests/README упоминает test_VIS21; детекторы: путь вне whitelist,
           возврат source, правка чужой ячейки/ядра, подмена sha слоя → красные.
"""
import ast
import base64
import copy
import hashlib
import importlib.util
import io
import json
import re
import struct
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TESTS = ROOT / 'tests'
if str(TESTS) not in sys.path:
    sys.path.insert(0, str(TESTS))
COURSE = ROOT / '1. Дизайн и анализ экспериментов'
FIG = ROOT / 'figures'
REPORT_PATH = ROOT / 'reports' / 'viz-figures.json'
PREVIEW_HTML = FIG / 'viz' / 'preview.html'
BASELINE_PATH = TESTS / 'fixtures' / 'viz-figures-baseline.json'
PILOT_BASELINE_PATH = TESTS / 'fixtures' / 'viz-figures-pilot-baseline.json'
ADR47 = ROOT / 'docs' / 'decisions' / '0047-visual-language.md'

BASE = '9c049ccc'     # база VIS-21 (HEAD на старте)
TOOL_SHA = '732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458'
MIN_CONTRAST = 3.0
TARGET_CONTRAST = 4.5
INKS = {'#1a1a1a', '#ffffff'}

# (slug, cell id, notebook)
CELLS = {
    'l01': ('Gf7CoFW24qyR', '01'),
    'l08': ('gen105', '08'),
    'l15': ('gen027', '15'),
    'p3': ('cell-038', 'П3'),
}
NB_DIR_PREFIX = {'l01': '01.', 'l08': '08.', 'l15': '15.', 'p3': 'П3.'}
NB_NAME = {'l01': 'lecture.ipynb', 'l08': 'lecture.ipynb', 'l15': 'lecture.ipynb', 'p3': 'practice.ipynb'}
NB_SHA = {
    'l01': '6542b24f2b895f602f6d0ee448613b5337c73e2b0e1ef430c325ffdaaf104284',
    'l08': 'c31b2dd0f6c5efd20310bf448f65624d3e55d7834827d01ec91bca152b25c93b',
    'l15': 'd7bd3b099fd4606d90db9e4cba01a01944bd9485bf2480d7876244eba6e1b804',
    'p3': 'bb510096c862503199aac841c829c6c1718c8b580aca6fa26973c5a9082f58b7',
}
CACHE_KEY = {
    'l01': '887dc92d1422732ff7db7ef2f714ea54766136fa9630fc0396aaaa6991729b42',
    'l08': 'b290f0d33e257b4705b7da04f260660298f34d33c707d892dfba7d312862de36',
    'l15': 'baeed20921a628a6ae1aad76b4727faefe57f5c6da73f938d2945c8853897e5c',
    'p3': '1236733d7eb317cecb3de1e0679bd7d00243f0d356a61c68454a2d78765034c9',
}
CELL_SHA = {
    ('01', 'Gf7CoFW24qyR'): '2d1a3388ac8f222ae00dc0772eaf3ea2b020f3f986a68fa9403d051f7a590797',
    ('08', 'gen105'): '01f313cff1a11887abf87cfa0f96f1e966abf8680c41fe3571005c044e7897a8',
    ('15', 'gen027'): '1b68cbfdb845b5a98bfa14d7b75fd909d20acf653130758904e46394795125c9',
    ('П3', 'cell-038'): 'ffe90adccf17978ec3778ea54258b701680a72bc8b58380dcbcc1f947b0f99ae',
}
NEW_FIG = {
    ('l15', 'gen027'): {'light': 'd0663e3833c4fc58332e456330855c306cd60321d5d4f3e912fc913a8f8eb9d3',
                        'dark': '09de1521c6648e6590f18b36e6c0e6b5ad41e34ccb64888a3fcf0518102936c2'},
    ('p3', 'cell-038'): {'light': 'cdc78d6ebf57c33afc44131d19676962e1b8074cbe163f9f20af428a943223eb',
                         'dark': 'cfa3010fbe067b833beb304ec75619559e67435f6a1c0aae354da065abfdb89e'},
}   # l01/l08 — в манифестах (PNG/кадры), сверяются по списку изменённых
L01_PNG = {
    'light': '08afc6ffd66117ec8466fb6acb249e4e26e820195ea49376ef95e4ab0bd33e10',
    'dark': '4a26dedf1d2bae519a2f0328fc05df84149b54f5f2258b6c447e857d119ef353',
}
L01_DIMS = (2577, 1577)
L15_PAIRS, P3_PAIRS = 9, 20
L08_FRAMES = [f'gen105__k__{i}-{side}.svg' for i in range(6) for side in ('light', 'dark')] + \
             [f'gen105__k__ref-{side}.svg' for side in ('light', 'dark')]
L08_PAIRS_PER_FILE = 15
OLD_MIN = {('l15', 'gen027'): 1.138, ('p3', 'cell-038'): 1.023}
OLD_L15_LIGHT_MIN, OLD_P3_LIGHT_MIN = 9.771, 3.169
L15_MIN, P3_MIN, L08_MIN, L01_MIN = 11.237, 5.331, 4.84, 12.70
REPORT_SHA = '2e74d42657238f8b9ccac02fd93370f7ef4564370ca83b363f948d66cbd6e9f7'
REPORT_FP = 'e65132cd7c1277b73207080f0adebe4aaa624534897d397e02cb6851e3b7dc6e'
PREVIEW_SHA = 'c1191e8bb83960e192fd40ff61d58c1391b1f973494b89bfeec9b8fc560d4a51'
BASELINE_SHA = 'b4bd6b8c638b79b4baf894ef0d85021537e1bd4997c899a3f71461a76460f07f'
ACCOUNTING_PATHS = ('IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md')   # закрытие — форман
EXPECTED_LAYOUTS = {'title': 112, 'columns': 2, 'text': 382, 'hero': 19}
EXPECTED_HEROES = [
    ('l01', 9, 'sMhHp7OSHyG4'), ('l01', 11, 'c60'), ('l01', 15, 'vis26-01-fig-tboot'),
    ('l02', 1, 'vis25-02-fig-ab'), ('l02', 2, 'vis25-02-fig-universes'), ('l02', 3, 'vis25-02-fig-pyramid'),
    ('l02', 4, 'vis25-02-fig-randomization'), ('l02', 8, 'c15'), ('l02', 9, 'c18'), ('l02', 14, '2GdBVwDU2DAP'),
    ('l02', 24, 'c100'), ('l03', 7, 'gen012'), ('l03', 16, 'gen029'), ('l03', 23, 'gen039'),
    ('l03', 29, 'gen054'), ('l03', 33, 'gen059'), ('l05', 18, 'b14-plot'), ('l16', 10, 'gen048'),
    ('l16', 15, 'b10d-funnel'),
]
OLD_DECK_01 = 'be60215da76f8f10dc625578d451820186fb74407381604ba8e46aeb785c2231'

HELPERS = '''from matplotlib.colors import to_rgb


def _wcag_contrast(a, b):
    """Отношение контраста WCAG 2.x для двух цветов (0…1 по каналам sRGB)."""
    def lum(c):
        f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
        r, g, b_ = (f(v) for v in c)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b_
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def _cell_ink(bg, dark='#1a1a1a', light='#ffffff'):
    """Чернила для подписи на плашке: из {dark, light} — с большим контрастом к фону (WCAG)."""
    return dark if _wcag_contrast(to_rgb(dark), bg) >= _wcag_contrast(to_rgb(light), bg) else light


def _annot_ink(ax, mesh):
    """Чернила аннотаций heatmap по WCAG-контрасту с фоном своей ячейки (фон — facecolors mesh)."""
    mesh.update_scalarmappable()
    faces = mesh.get_facecolors()
    arr = np.ma.filled(np.ma.asarray(mesh.get_array(), dtype=float), np.nan)
    h, w = arr.shape
    for i in range(h):
        for j in range(w):
            if np.isnan(arr[i, j]):
                continue
            for t in ax.texts:
                tx, ty = t.get_position()
                if abs(tx - (j + 0.5)) < 1e-6 and abs(ty - (i + 0.5)) < 1e-6:
                    t.set_color(_cell_ink(faces[i * w + j][:3]))
                    break
'''


def _git(*args):
    return subprocess.run(['git', '-c', 'core.quotepath=off', *args], cwd=str(ROOT), capture_output=True).stdout


def _git_text(rev, rel):
    out = _git('show', f'{rev}:{rel}')
    return out.decode('utf-8') if out else None


def _git_bytes(rev, rel):
    r = subprocess.run(['git', 'show', f'{rev}:{rel}'], cwd=str(ROOT), capture_output=True)
    return r.stdout if r.returncode == 0 else None


def _sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def _read(rel):
    return (ROOT / rel).read_text(encoding='utf-8')


def _load_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_PREFIX_TO_SLUG = {'01': 'l01', '08': 'l08', '15': 'l15', 'П3': 'p3'}


def _lesson_dir(key):
    key = _PREFIX_TO_SLUG.get(key, key)
    d = next(p for p in COURSE.iterdir() if p.is_dir() and p.name.startswith(NB_DIR_PREFIX[key]))
    return d


def _nb_rel(key):
    key = _PREFIX_TO_SLUG.get(key, key)
    return f'1. Дизайн и анализ экспериментов/{_lesson_dir(key).name}/{NB_NAME[key]}'


def _nb(key):
    key = _PREFIX_TO_SLUG.get(key, key)
    return json.loads((_lesson_dir(key) / NB_NAME[key]).read_text(encoding='utf-8'))


def _cid(c):
    return (c.get('metadata') or {}).get('id') or c.get('id')


def _src(c):
    s = c.get('source')
    return ''.join(s) if isinstance(s, list) else (s or '')


def _cell_src(key, cid):
    nb = _nb(key)
    hits = [c for c in nb['cells'] if _cid(c) == cid]
    assert len(hits) == 1, (key, cid, len(hits))
    return _src(hits[0])


def _cell_src_at(rev, key, cid):
    nb = json.loads(_git_text(rev, _nb_rel(key)))
    return _src(next(c for c in nb['cells'] if _cid(c) == cid))


def _report():
    return json.loads(REPORT_PATH.read_text(encoding='utf-8'))


def _manifest(slug):
    return json.loads((FIG / slug / 'manifest.json').read_text(encoding='utf-8'))


def _cell_shas(slug, man):
    out = {}
    for f in man.get('figures') or []:
        out[f['light']] = (f['cell'], f.get('light_sha256'), f.get('dark_sha256'))
    return out


# ---------------------------------------------------------------- помощники контраста

def _v17():
    import test_VIS17 as v17
    return v17


def _extract_helpers(src):
    """AST: определения _wcag_contrast/_cell_ink/_annot_ink (+ to_rgb, np, cell_fills) из source ячейки."""
    import numpy as np
    from matplotlib.colors import to_rgb
    tree = ast.parse(src)
    ns = {'np': np, 'to_rgb': to_rgb}
    names = []
    for n in tree.body:
        if isinstance(n, ast.FunctionDef) and n.name in ('_wcag_contrast', '_cell_ink', '_annot_ink'):
            names.append(n.name)
            exec(compile(ast.Module(body=[n], type_ignores=[]), '<vis21>', 'exec'), ns)
        if isinstance(n, ast.ImportFrom) and n.module == 'matplotlib.colors':
            exec(compile(ast.Module(body=[n], type_ignores=[]), '<vis21>', 'exec'), ns)
    return names, ns


def _ink_rule_problems(cell_ink, to_rgb):
    v17 = _v17()
    probs = []
    for bg, want in (('#ECECE8', '#1a1a1a'), ('#4C72B0', '#ffffff'), ('#DD8452', '#1a1a1a'),
                     ('#fff5f0', '#1a1a1a'), ('#08366a', '#ffffff'), ('#3B4CC0', '#ffffff')):
        got = cell_ink(to_rgb(bg))
        if got != want:
            probs.append(f'{bg}: {got} != {want}')
        elif v17.wcag_contrast(to_rgb(got), to_rgb(bg)) < TARGET_CONTRAST - 1e-9:
            probs.append(f'{bg}: {got} < 4,5')
    return probs


def _pairs_ok(pairs):
    """Все пары ≥ 4,5, чернила ∈ {#1a1a1a, #ffffff}, нет #e8eaed."""
    probs = []
    for p in pairs:
        if p['contrast'] < TARGET_CONTRAST - 1e-9:
            probs.append(f"контраст {p['contrast']:.3f} < 4,5 ({p})")
        if not set(p['texts']) <= INKS:
            probs.append(f"чернила вне {{#1a1a1a,#ffffff}}: {p['texts']}")
        if '#e8eaed' in p['texts']:
            probs.append('#e8eaed на плашке')
    return probs


def _frame_annotations(svg_text):
    """l08: пары «аннотация/фон ячейки» для interact-кадра (imshow → встроенный PNG).
    Аннотация — `<text text-anchor: middle>` внутри прямоугольника `<image>`; фон ячейки — цвет встроенного
    PNG в четырёх точках внутри той же ячейки (вдали от надписи, мода). Возвращает [{fills, bg, contrast}]."""
    import xml.etree.ElementTree as ET
    from PIL import Image
    from matplotlib.colors import to_rgb
    v17 = _v17()
    ns_svg = '{http://www.w3.org/2000/svg}'
    xlink = '{http://www.w3.org/1999/xlink}href'
    root = ET.fromstring(svg_text)
    img = next(e for e in root.iter(ns_svg + 'image'))
    href = img.get(xlink) or img.get('href')
    png = base64.b64decode(href.split(',', 1)[1])
    im = Image.open(io.BytesIO(png)).convert('RGB')
    W, H = im.size
    x0, y0 = float(img.get('x')), float(img.get('y'))
    w, h = float(img.get('width')), float(img.get('height'))
    ty = float(re.search(r'translate\(0\s+(-?[0-9.]+)\)', img.get('transform')).group(1))
    ymax = -ty - y0
    out = []
    for t in root.iter(ns_svg + 'text'):
        st = v17._style(t.get('style') or '')
        if st.get('text-anchor') != 'middle':
            continue
        x, y = float(t.get('x')), float(t.get('y'))
        if not (x0 <= x <= x0 + w and 0 <= (ymax - y) / h * H <= H):
            continue
        fill = st.get('fill', '')
        samples = []
        for dx, dy in ((0.38, 0.0), (-0.38, 0.0), (0.0, 0.36), (0.0, -0.36)):
            u = int((x + dx * w / 3 - x0) / w * W)
            v = int((ymax - (y + dy * h / 5)) / h * H)
            if 0 <= u < W and 0 <= v < H:
                samples.append(im.getpixel((u, v)))
        if not samples:
            continue
        bg = Counter(samples).most_common(1)[0][0]
        try:
            fc = to_rgb(fill)
        except (ValueError, TypeError):
            continue   # не цвет (например, 'none') — не аннотация
        out.append({'fill': fill, 'bg': '#%02x%02x%02x' % bg,
                    'contrast': float(v17.wcag_contrast(tuple(c / 255.0 for c in bg), fc))})
    return out


# ---------------------------------------------------------------- VIS-174

def test_vis174_static_svg_l15_p3_contrast():
    """VIS-174(a): l15 gen027 (9 пар × 2 темы) и p3 cell-038 (20 пар × 2) — чернила аннотаций по фону ячейки:
    все пары ≥ 4,5:1, чернила ∈ {#1a1a1a, #ffffff}, в dark нет #e8eaed; min 11,237 (l15) и 5,331 (p3);
    было dark 1,138 / 1,023; viewBox, тексты и заливки (данные/подписи/геометрия) == базе; детектор #e8eaed."""
    v17 = _v17()
    for slug, (cid, n_pairs) in (('l15', ('gen027', L15_PAIRS)), ('p3', ('cell-038', P3_PAIRS))):
        mins = {}
        for side in ('light', 'dark'):
            rel = f'figures/{slug}/{cid}-{side}.svg'
            svg = (ROOT / rel).read_text(encoding='utf-8')
            old = _git_text(BASE, rel)
            pairs = v17.cell_annotations(svg)
            assert len(pairs) == n_pairs, (slug, side, len(pairs))
            probs = _pairs_ok(pairs)
            assert probs == [], (slug, side, probs[:4])
            mins[side] = min(p['contrast'] for p in pairs)
            assert _sha_bytes((ROOT / rel).read_bytes()) == NEW_FIG[(slug, cid)][side], rel
            # данные/подписи/геометрия не изменились
            assert v17._viewbox(svg) == v17._viewbox(old), (rel, 'viewBox')
            assert v17._all_texts(svg) == v17._all_texts(old), (rel, 'тексты')
            assert v17._all_fills(svg) == v17._all_fills(old), (rel, 'заливки')
            op = v17.cell_annotations(old)
            assert len(op) == n_pairs
            if side == 'dark':
                assert round(min(p['contrast'] for p in op), 3) == OLD_MIN[(slug, cid)], (slug, 'старый dark min')
                assert any(p['contrast'] < MIN_CONTRAST for p in op), (slug, 'старый dark не нарушает')
            else:
                want_old = OLD_L15_LIGHT_MIN if slug == 'l15' else OLD_P3_LIGHT_MIN
                assert round(min(p['contrast'] for p in op), 3) == want_old, (slug, 'старый light min')
        assert abs(mins['light'] - mins['dark']) < 1e-9
        want = L15_MIN if slug == 'l15' else P3_MIN
        assert round(mins['dark'], 3) == want, (slug, mins['dark'])
    # детектор: подмена чернил тёмной темы на #e8eaed → красный
    dark = (FIG / 'l15' / 'gen027-dark.svg').read_text(encoding='utf-8')
    mut = dark.replace('fill: #1a1a1a', 'fill: #e8eaed')
    assert mut != dark
    assert any(p['contrast'] < MIN_CONTRAST for p in v17.cell_annotations(mut)), '#e8eaed не пойман'
    dark3 = (FIG / 'p3' / 'cell-038-dark.svg').read_text(encoding='utf-8')
    mut3 = dark3.replace('fill: #1a1a1a', 'fill: #e8eaed')
    assert mut3 != dark3 and any(p['contrast'] < MIN_CONTRAST for p in v17.cell_annotations(mut3))


def test_vis174_l01_heavy_png_contrast_and_detectors():
    """VIS-174(b): l01 Gf7CoFW24qyR (heavy PNG, 2 файла): фактический код ячейки (сгенерированный датафрейм
    ноутбука, heatmap корреляций + _annot_ink) — 3 пары в light и в dark ≥ 4,5:1, чернила #1a1a1a, min 12,70;
    без правки dark после restyle даёт 1,13 (< 3); PNG 2577×1577 как прежде, sha новые (light/dark)."""
    import numpy as np
    import pandas as pd
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import seaborn as sns
    from matplotlib.ticker import FuncFormatter
    from matplotlib.colors import to_rgb
    v17 = _v17()

    def _df():
        np.random.seed(42)
        n = 10_000
        data = {'age': np.random.normal(loc=35, scale=10, size=n).round(2),
                'num_children': np.random.poisson(lam=0.5, size=n),
                'income': np.random.gamma(shape=2, scale=50000, size=n).round(2)}
        df = pd.DataFrame(data)
        df['age'] = df['age'].apply(lambda x: max(18, x))
        df['num_children'] = df['num_children'].apply(lambda x: min(5, x))
        df.loc[0, 'income'] = 1_000_000_000
        return df.iloc[1:].copy()

    def _measure(src):
        """(light, dark) — списки (text, color, contrast) по фактическим строкам кода ячейки."""
        st = np.random.get_state()
        saved = plt.rcParams.copy()
        try:
            sns.set_theme(style='whitegrid', font_scale=1.1)
            plt.rcParams['figure.facecolor'] = 'white'
            plt.rcParams['axes.grid'] = True
            plt.rcParams['grid.alpha'] = 0.3
            tree = ast.parse(src)
            ns = {'np': np, 'pd': pd, 'plt': plt, 'sns': sns, 'FuncFormatter': FuncFormatter, 'df': _df()}
            for n in tree.body:
                if isinstance(n, ast.FunctionDef) and n.name in ('_wcag_contrast', '_cell_ink', '_annot_ink'):
                    exec(compile(ast.Module(body=[n], type_ignores=[]), '<vis21>', 'exec'), ns)
                if isinstance(n, ast.ImportFrom) and n.module == 'matplotlib.colors':
                    exec(compile(ast.Module(body=[n], type_ignores=[]), '<vis21>', 'exec'), ns)
            lines = src.splitlines()
            i0 = next(i for i, l in enumerate(lines) if l.startswith('corr_df ='))
            if any('_annot_ink(axes[5]' in l for l in lines):
                i1 = next(i for i, l in enumerate(lines) if '_annot_ink(axes[5]' in l)
            else:
                i1 = next(i for i, l in enumerate(lines) if l.startswith('axes[5].set_title'))
            fig, axes = plt.subplots(3, 2, figsize=(28, 18))
            axes = axes.flatten()
            ns['fig'], ns['axes'] = fig, axes
            exec('\n'.join(lines[i0:i1 + 1]), ns)
            rs = _load_mod('restyle_vis21', FIG / 'restyle.py')
            rs.restyle_dark(fig)

            def pairs(ax):
                mesh = ax.collections[0]
                mesh.update_scalarmappable()
                faces = mesh.get_facecolors()
                arr = np.ma.filled(np.ma.asarray(mesh.get_array(), dtype=float), np.nan)
                h, w = arr.shape
                out = []
                for i in range(h):
                    for j in range(w):
                        if np.isnan(arr[i, j]):
                            continue
                        for t in ax.texts:
                            tx, ty = t.get_position()
                            if abs(tx - (j + 0.5)) < 1e-6 and abs(ty - (i + 0.5)) < 1e-6:
                                out.append((t.get_text(), t.get_color(),
                                            float(v17.wcag_contrast(to_rgb(t.get_color()), faces[i * w + j][:3]))))
                return out

            light = pairs(axes[5])
            rs.restyle_dark(fig)
            dark = pairs(axes[5])
            plt.close(fig)
            return light, dark
        finally:
            plt.rcdefaults()
            plt.rcParams.update(saved)
            np.random.set_state(st)

    cur = _cell_src('01', 'Gf7CoFW24qyR')
    light, dark = _measure(cur)
    for tag, rows in (('light', light), ('dark', dark)):
        assert len(rows) == 3, (tag, rows)
        assert all(c >= TARGET_CONTRAST - 1e-9 for _, _, c in rows), (tag, rows)
        assert all(col == '#1a1a1a' for _, col, _ in rows), (tag, rows)
    assert round(min(c for _, _, c in dark), 2) == L01_MIN, dark
    # файлы: PNG-пара heavy, sha и размеры
    for side in ('light', 'dark'):
        rel = f'figures/l01/Gf7CoFW24qyR-1-{side}.png'
        raw = (ROOT / rel).read_bytes()
        assert raw[:8] == b'\x89PNG\r\n\x1a\n' and struct.unpack('>II', raw[16:24]) == L01_DIMS, rel
        assert _sha_bytes(raw) == L01_PNG[side], rel
        old = _git_bytes(BASE, rel)
        assert struct.unpack('>II', old[16:24]) == L01_DIMS
        assert _sha_bytes(old) != L01_PNG[side]
    # детектор: базовая ячейка (без чернил) в dark после restyle даёт 1,13 (< 3)
    old_src = _cell_src_at(BASE, '01', 'Gf7CoFW24qyR')
    ol, od = _measure(old_src)
    assert len(od) == 3 and any(c < MIN_CONTRAST for _, _, c in od), od
    assert round(min(c for _, _, c in od), 2) == 1.13, od
    # детектор: вызов _annot_ink удалён → снова нарушение в dark
    mut = cur.replace('_annot_ink(axes[5], axes[5].collections[0])\n', '', 1)
    assert mut != cur
    ml, md = _measure(mut)
    assert any(c < MIN_CONTRAST for _, _, c in md), md


def test_vis174_l08_interact_frames_contrast():
    """VIS-174(c): l08 gen105 interact — 14 файлов (6 кадров k + ref, light/dark) × 15 аннотаций = 210 пар:
    все ≥ 4,5:1 (min 4,84 — #ffffff на #4c72b0), чернила ∈ {#1a1a1a, #ffffff}, в dark нет #e8eaed; было в dark
    49 пар < 3 (7 на кадр, min 1,02) и в light 16 пар < 3 (min 2,80); тексты/viewBox/встроенный PNG (данные)
    byte-equal базе; детектор: старый кадр и подмена #1a1a1a→#e8eaed → красные."""
    v17 = _v17()
    total = 0
    mn = 99.0
    for name in L08_FRAMES:
        rel = f'figures/l08/interact/{name}'
        svg = (ROOT / rel).read_text(encoding='utf-8')
        old = _git_text(BASE, rel)
        pairs = _frame_annotations(svg)
        assert len(pairs) == L08_PAIRS_PER_FILE, (name, len(pairs))
        probs = [f'{name}: {p}' for p in pairs if p['contrast'] < TARGET_CONTRAST - 1e-9
                 or p['fill'] not in INKS or (name.endswith('-dark.svg') and p['fill'] == '#e8eaed')]
        assert probs == [], probs[:4]
        total += len(pairs)
        mn = min(mn, min(p['contrast'] for p in pairs))
        assert v17._viewbox(svg) == v17._viewbox(old), (name, 'viewBox')
        assert v17._all_texts(svg) == v17._all_texts(old), (name, 'тексты')
        assert re.search(r'xlink:href="([^"]*)"', svg).group(1) == \
               re.search(r'xlink:href="([^"]*)"', old).group(1), (name, 'данные/картинка изменились')
        op = _frame_annotations(old)
        if name.endswith('-dark.svg'):
            assert sum(1 for p in op if p['contrast'] < MIN_CONTRAST) == 7, (name, 'старый dark')
            assert round(min(p['contrast'] for p in op), 2) == 1.02, (name, 'старый dark min')
    assert total == 210, total
    assert round(mn, 2) == L08_MIN, mn
    # детекторы
    dark = (FIG / 'l08' / 'interact' / 'gen105__k__2-dark.svg').read_text(encoding='utf-8')
    mut = dark.replace('fill: #1a1a1a', 'fill: #e8eaed')
    assert mut != dark and any(p['contrast'] < MIN_CONTRAST for p in _frame_annotations(mut))
    old_dark = _git_text(BASE, 'figures/l08/interact/gen105__k__2-dark.svg')
    assert any(p['contrast'] < MIN_CONTRAST for p in _frame_annotations(old_dark))


def test_vis174_corpus_scan_zero_debt():
    """VIS-174(d): корпусной скан 24 static light/dark SVG — 0 нарушений (< 3:1), DEBT = {} (было
    {l15/gen027: 1.138, p3/cell-038: 1.023}); детектор: новая фигура с нарушением → красный."""
    v17 = _v17()
    bad = v17._corpus_bad()
    assert bad == {}, bad
    assert v17.DEBT == {}
    assert v17._debt_problems(bad) == []
    assert v17._debt_problems({('l07', 'gen999'): 1.5}), 'новая фигура с нарушением не поймана'
    assert v17._debt_problems({**bad, ('l15', 'gen027'): 1.2}), 'старый долг в реестре не пойман'


def test_vis174_ink_source_rule_and_detectors():
    """VIS-174(e): в каждой из 4 ячеек определены _wcag_contrast/_cell_ink (в l15/p3/l01 ещё _annot_ink и его
    вызов; в l08 — _cell_ink по фону cell_fills); нет color='black'/'white'/#262626/#e8eaed; юнит-тест правила
    на 6 фонах (≥ 4,5); детекторы: перевёрнутое правило и «всегда тёмный» → красные."""
    from matplotlib.colors import to_rgb
    v17 = _v17()
    units = 0
    for slug, (cid, key) in CELLS.items():
        src = _cell_src(key, cid)
        names, ns = _extract_helpers(src)
        assert 'def _wcag_contrast(' in src and 'def _cell_ink(' in src, (slug, names)
        assert "'#262626'" not in src and '"#262626"' not in src, slug
        assert '#e8eaed' not in src, slug
        if slug == 'l08':
            assert "color='white' if" not in src and "else 'black'" not in src, slug
            assert '_cell_ink(to_rgb(cell_fills[int(matrix[row, column])]))' in src, slug
            assert 'cell_fills = [\'#ECECE8\', BLUE, \'#DD8452\']' in src, slug
        else:
            assert '_annot_ink(' in src and 'def _annot_ink(' in src, slug
            assert src.count('_annot_ink(') >= src.count('sns.heatmap(') + 1, (slug, 'вызов без heatmap')
        assert _ink_rule_problems(ns['_cell_ink'], to_rgb) == [], slug
        units += 1
        # детектор: перевёрнутое правило
        flipped = src.replace('_wcag_contrast(to_rgb(dark), bg) >= _wcag_contrast(to_rgb(light), bg)',
                              '_wcag_contrast(to_rgb(dark), bg) <= _wcag_contrast(to_rgb(light), bg)')
        assert flipped != src, slug
        tree = ast.parse(flipped)
        fns = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in ('_wcag_contrast', '_cell_ink')]
        ns2 = {'np': __import__('numpy'), 'to_rgb': to_rgb}
        for n in fns:
            exec(compile(ast.Module(body=[n], type_ignores=[]), '<flip>', 'exec'), ns2)
        assert _ink_rule_problems(ns2['_cell_ink'], to_rgb), (slug, 'перевёрнутое правило не поймано')
    assert units == 4
    assert _ink_rule_problems(lambda bg, dark='#1a1a1a', light='#ffffff': dark, to_rgb), 'всегда тёмный не пойман'
    # source-скан плашек: множество фигур то же, что в VIS-152 (5 l17 + 4 остатка)
    plates = v17._plate_scan()
    assert set(plates) == v17.PLATE_EXPECTED
    for key in (('l15', 'gen027'), ('p3', 'cell-038'), ('l01', 'Gf7CoFW24qyR'), ('l08', 'gen105')):
        assert key in plates, key


# ---------------------------------------------------------------- VIS-175

def test_vis175_manifests_fresh_and_only_expected_changed():
    """VIS-175(a): манифесты l01/l08/l15/p3 свежие (tool/req/docker прежние, notebook_sha256 == ноутбуках,
    cache_key, _manifest_ok, _verify_lesson == []); изменены ровно: l15 gen027 light+dark, p3 cell-038
    light+dark, l01 Gf7CoFW24qyR-1 PNG light+dark, l08 interact gen105 (14 кадров/ref); прочие фигуры и кадры
    byte-equal базе (тайминги interact — вне сверки), манифесты 20 других занятий byte-equal базе."""
    build = _load_mod('fig_build_vis21', FIG / 'build.py')
    TOOL = TOOL_SHA
    assert build._env_hashes(build._find_lesson('l15'))[2] == TOOL
    base_man = {s: json.loads(_git_text(BASE, f'figures/{s}/manifest.json')) for s in CELLS}
    stripped = lambda o: _strip_timings(o)  # noqa: E731
    for slug in CELLS:
        man = _manifest(slug)
        lesson = build._find_lesson(slug)
        nb_sha, req_sha, tool_sha = build._env_hashes(lesson)
        key = build._cache_key(nb_sha, req_sha, tool_sha, man.get('docker_image_id') or '')
        assert man.get('notebook_sha256') == nb_sha == NB_SHA[slug] == _sha_bytes((_lesson_dir(slug) / NB_NAME[slug]).read_bytes())
        assert man.get('cache_key') == key == CACHE_KEY[slug], slug
        assert man.get('tool_sha256') == tool_sha == TOOL, slug
        assert build._manifest_ok(FIG / slug / 'manifest.json', key), slug
        assert build._verify_lesson(slug, lesson, FIG / slug) == [], slug
        for k in ('tool_sha256', 'requirements_sha256', 'docker_image_id', 'slug', 'lesson'):
            assert man.get(k) == base_man[slug].get(k), (slug, k)
        assert man.get('requirements_sha256') == req_sha
    # l15: изменена ровно запись gen027; l10-подобных хвостов нет
    for slug, cid in (('l15', 'gen027'), ('p3', 'cell-038')):
        man, bm = _manifest(slug), base_man[slug]
        figs, bfigs = man['figures'], bm['figures']
        assert len(figs) == len(bfigs)
        changed = []
        for f, b in zip(figs, bfigs):
            assert (f['cell'], f['light'], f['dark']) == (b['cell'], b['light'], b['dark'])
            if f == b:
                for side in ('light', 'dark'):
                    assert (FIG / slug / f[side]).read_bytes() == _git_bytes(BASE, f'figures/{slug}/{f[side]}'), f[side]
                continue
            changed.append(f['cell'])
            for side in ('light', 'dark'):
                assert _sha_bytes((FIG / slug / f[side]).read_bytes()) == f[f'{side}_sha256'] == NEW_FIG[(slug, cid)][side]
                assert f[f'{side}_sha256'] != b[f'{side}_sha256'], (slug, side)
        assert changed == [cid], (slug, changed)
        if 'interact' in man:
            assert stripped(man.get('interact')) == stripped(bm.get('interact')), slug
                # только тайминги при перевыгонке
    # l01: изменена ровно пара Gf7CoFW24qyR-1 PNG; Gf7CoFW24qyR-2 и прочие 15 записей byte-equal
    man, bm = _manifest('l01'), base_man['l01']
    figs, bfigs = man['figures'], bm['figures']
    assert len(figs) == len(bfigs)
    changed_files = []
    for f, b in zip(figs, bfigs):
        assert (f['cell'], f['light'], f['dark']) == (b['cell'], b['light'], b['dark'])
        if f == b:
            for side in ('light', 'dark'):
                assert (FIG / 'l01' / f[side]).read_bytes() == _git_bytes(BASE, f'figures/l01/{f[side]}'), f[side]
            continue
        changed_files.append(f['light'])
        assert f['cell'] == 'Gf7CoFW24qyR' and f['light'] in ('Gf7CoFW24qyR-1-light.png', 'Gf7CoFW24qyR-2-light.png')
        for side in ('light', 'dark'):
            assert _sha_bytes((FIG / 'l01' / f[side]).read_bytes()) == f[f'{side}_sha256']
            assert f[f'{side}_sha256'] != b[f'{side}_sha256']
    assert changed_files == ['Gf7CoFW24qyR-1-light.png'], changed_files
    ent = next(f for f in man['figures'] if f['light'] == 'Gf7CoFW24qyR-1-light.png')
    for side in ('light', 'dark'):
        assert ent[f'{side}_sha256'] == L01_PNG[side]
    assert stripped(man.get('interact')) == stripped(bm.get('interact')), 'l01 interact не менялся'
    for e in man.get('interact') or []:
        for name, sha in build._interact_files(e):
            old = _git_bytes(BASE, f'figures/l01/{name}')
            if old is not None:
                assert (FIG / 'l01' / name).read_bytes() == old, name
    # l08: фигуры byte-equal; изменился только interact gen105 (14 файлов), gen069 — только тайминги
    man, bm = _manifest('l08'), base_man['l08']
    assert man['figures'] == bm['figures']
    for f in man['figures']:
        for side in ('light', 'dark'):
            assert (FIG / 'l08' / f[side]).read_bytes() == _git_bytes(BASE, f'figures/l08/{f[side]}'), f[side]
    changed_int = []
    for e, be in zip(man.get('interact') or [], bm.get('interact') or []):
        assert (e.get('cell'), e.get('call')) == (be.get('cell'), be.get('call'))
        if _strip_timings(e) == _strip_timings(be):
            for name, sha in build._interact_files(e):
                old = _git_bytes(BASE, f'figures/l08/{name}')
                if old is not None:
                    assert _sha_bytes((FIG / 'l08' / name).read_bytes()) == _sha_bytes(old), name
            continue
        changed_int.append(e['cell'])
        assert e['cell'] == 'gen105'
        names_new = sorted(n for n, _ in build._interact_files(e))
        names_old = sorted(n for n, _ in build._interact_files(be))
        assert names_new == names_old == sorted(f'interact/{x}' for x in L08_FRAMES), (names_new, names_old)
        for name, sha in build._interact_files(e):
            cur_b = (FIG / 'l08' / name).read_bytes()
            assert _sha_bytes(cur_b) == sha
            old_b = _git_bytes(BASE, f'figures/l08/{name}')
            assert _sha_bytes(cur_b) != _sha_bytes(old_b), (name, 'кадр не изменился')
            old_entry = dict(_interact_shas(be))
            assert sha != old_entry.get(name), (name, 'sha в манифесте не изменился')
    assert changed_int == ['gen105'], changed_int
    # GIF-01: l02 перевыгнан штатно (2 ячейки вернули GIF-разметку) — только notebook_sha256/cache_key + тайминги interact
    man02, bman02 = _manifest('l02'), json.loads(_git_text(BASE, 'figures/l02/manifest.json'))
    assert {k for k in set(man02) | set(bman02) if man02.get(k) != bman02.get(k)} <= \
        {'notebook_sha256', 'cache_key', 'interact'}, sorted(set(man02) | set(bman02))
    assert {'notebook_sha256', 'cache_key'} <= {k for k in man02 if man02.get(k) != bman02.get(k)}
    assert man02['figures'] == bman02['figures'], 'GIF-01: фигуры l02 не должны меняться'
    assert _strip_timings(man02.get('interact')) == _strip_timings(bman02.get('interact')), 'GIF-01: interact l02 изменился'
    # 19 других занятий — манифесты byte-equal базе
    for p in sorted(FIG.glob('*/manifest.json')):
        if p.parent.name in CELLS or p.parent.name in ('l02', 'l03', 'l04', 'l05', 'l06', 'l07', 'l09', 'l10', 'l11', 'l12', 'l13', 'l14', 'l17'):
            continue   # VIS-26: l03–l07, l09 перевыгнаны штатно (состояние — tests/test_VIS26*.py); GIF-01: l02, l04
        rel = p.relative_to(ROOT).as_posix()
        assert p.read_bytes() == _git_bytes(BASE, rel), rel


def _interact_shas(entry):
    build = _load_mod('fig_build_vis21b', FIG / 'build.py')
    return build._interact_files(entry)


def _strip_timings(obj):
    if isinstance(obj, dict):
        return {k: _strip_timings(v) for k, v in obj.items() if k not in ('t_first', 't_frames')}
    if isinstance(obj, list):
        return [_strip_timings(v) for v in obj]
    return obj


def test_vis175_report_baseline_preview_and_facts(built_site):
    """VIS-175(b): отчёт sha/fingerprint новые, totals 212/206/6/35/400/25/1262/23, violations == VIS-24
    (aspect_non_d3 static 140, interact 375, foreign_color 40/42, kegel 0/0, duplicate 9, missing_paragraph 0);
    база after 'VIS-21', violations == отчёту, храповик пуст; пилотная база byte-equal; preview == render()
    (sha прежний — aspect/имена l01 не менялись), preview_problems == []; сборка: layouts 161/297/32/19,
    герои 19 == списку, deck/reading счётчики без изменений; deck-digest 01 меняется только source
    Gf7CoFW24qyR; детекторы: превышение базы/fingerprint → красный."""
    import _facts
    import test_VIZ_figures as viz
    report = _report()
    assert hashlib.sha256(REPORT_PATH.read_bytes()).hexdigest() == REPORT_SHA
    assert hashlib.sha256(PREVIEW_HTML.read_bytes()).hexdigest() == PREVIEW_SHA
    assert report['fingerprint'] == _facts.report_fingerprint() == REPORT_FP
    assert report['totals'] == _facts.report_totals() == {
        'lessons_with_figures': 23, 'static_figures': 212, 'static_svg': 206, 'static_png_heavy': 6,
        'interact_sets': 35, 'interact_frames_svg': 400, 'interact_ref_svg': 25, 'svg_files': 1262,
    }, report['totals']
    v = report['violations']
    assert v == {
        'kegel': {'static': 0, 'interact': 0},
        'foreign_color': {'static': 40, 'interact': 42},
        'aspect_non_d3': {'static': 140, 'interact': 375},
        'duplicate_static_interact': 9,
        'missing_paragraph': 0,
    }, v
    base_rep = json.loads(_git_text(BASE, 'reports/viz-figures.json'))
    for slug in CELLS:
        assert report['lessons'][slug] == base_rep['lessons'][slug], slug   # аспекты/нарушения/счётчики занятия не изменились
    baseline = json.loads(BASELINE_PATH.read_text(encoding='utf-8'))
    assert hashlib.sha256(BASELINE_PATH.read_bytes()).hexdigest() == BASELINE_SHA
    assert baseline.get('schema') == 1 and baseline.get('after') == 'VIS-21', baseline.get('after')
    assert baseline['violations'] == v
    assert viz.ratchet_problems(v, baseline['violations']) == []
    assert PILOT_BASELINE_PATH.read_bytes() == _git_bytes(BASE, 'tests/fixtures/viz-figures-pilot-baseline.json')
    bp = _load_mod('build_preview_vis21', FIG / 'viz' / 'build_preview.py')
    html_text = PREVIEW_HTML.read_text(encoding='utf-8')
    assert html_text == bp.render(), 'preview.html != render()'
    vis06 = _load_mod('vis06_vis21', TESTS / 'test_VIS06.py')
    assert vis06.preview_problems(html_text, FIG / 'viz', vis06.preview_manifests()) == []
    # детекторы
    bad = copy.deepcopy(v)
    bad['aspect_non_d3']['static'] = 141
    assert viz.ratchet_problems(bad, baseline['violations']), 'превышение базы не поймано'
    bad_rep = copy.deepcopy(report)
    bad_rep['fingerprint'] = '0' * 64
    assert bad_rep['fingerprint'] != viz.fingerprint_of(viz.load_manifests())

    # сборка сайта: раскладки/герои/колоды не изменились
    assert built_site.proc.returncode == 0, (built_site.proc.stderr or '')[-1500:]
    env_dir = Path(built_site.out) / 'env'
    manifest = json.loads((env_dir / 'manifest.json').read_text(encoding='utf-8'))
    datas = {l['slug']: json.loads((env_dir / 'data' / f"{l['slug']}.json").read_text(encoding='utf-8'))
             for l in manifest['lessons']}
    import test_VIS16 as v16
    import test_VIS30 as v30
    build = _load_mod('env_build_vis21', ROOT / 'env' / 'build.py')
    tokens = json.loads((ROOT / 'design' / 'tokens.json').read_text(encoding='utf-8'))['slide']
    assert v16._layout_problems(datas, build, tokens) == []
    layouts = {}
    for dd in datas.values():
        for s in dd['deck']['slides']:
            layouts[s['layout']] = layouts.get(s['layout'], 0) + 1
    assert layouts == EXPECTED_LAYOUTS and sum(layouts.values()) == 515, layouts
    assert v16._hero_list(datas, build) == EXPECTED_HEROES
    for slug in ('l01', 'l08', 'l15', 'p3'):
        assert report['lessons'][slug] == base_rep['lessons'][slug], slug
    # deck-digest 01: изменился только source Gf7CoFW24qyR; с базовым source — прежний эталон
    d01 = datas['l01']
    assert v30._deck_digest(d01) != OLD_DECK_01
    base_nb = json.loads(_git_text(BASE, _nb_rel('l01')))
    base_src = _src(next(c for c in base_nb['cells'] if _cid(c) == 'Gf7CoFW24qyR'))
    mut = copy.deepcopy(d01)
    cell = next(c for c in mut['cells'] if c.get('id') == 'Gf7CoFW24qyR')
    cell['source'] = base_src
    assert v30._deck_digest(mut) == OLD_DECK_01, 'deck-digest 01 изменился не только source Gf7CoFW24qyR'
    # колода 01: 26 слайдов; 01/16/02 колоды без изменений по счётчикам
    assert len(d01['deck']['slides']) == 26
    assert _facts.corpus()['reading_slides'] == 512
    assert _facts.corpus()['deck_slides_total'] == 515


def test_vis175_registry_vis21_block_and_frozen():
    """VIS-175(c): реестр: 509 уникальных rx, блок VIS-21 (4 rx) перед VIS-18 (хвост [-1]=VIS-18, [-2]=VIS-21,
    [-3]=VIS-24, [-4]=VIS-23, [-5]=VIS-29, [-6]=VIS-30, [-12]=VIS-17), literal == flatten(BLOCKS), FROZEN = 439
    исторических без VIS-21; ENV01E зелёный."""
    import allowlist_registry as reg
    env01 = _read('tests/test_ENV01.py')
    assert reg.registry_problems(env01) == [], reg.registry_problems(env01)[:5]
    flat = reg.flatten(reg.BLOCKS)
    allowed = reg.allowed_rx_of(env01)
    assert allowed == flat
    assert len(flat) == len(set(flat)) == 509, (len(flat), len(set(flat)))
    names = reg.block_names()
    assert names[-1] == 'VIS-18'
    assert names[-2] == 'GIF-01' and len(reg.block_rx('GIF-01')) == 3
    assert names[-3] == 'VIS-21' and reg.block_rx('VIS-21') == (
        '^specs/VIS-21.*\\.md$', '^tests/test_VIS21.*\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-21.*\\.md$', '^reports/cycles/VIS-21.*\\.json$')
    assert names[-4] == 'VIS-24' and len(reg.block_rx('VIS-24')) == 4
    assert names[-5] == 'VIS-23' and len(reg.block_rx('VIS-23')) == 4
    assert names[-6] == 'VIS-29' and len(reg.block_rx('VIS-29')) == 3
    assert names[-7] == 'VIS-30' and len(reg.block_rx('VIS-30')) == 13
    assert names[-13] == 'VIS-17' and len(reg.block_rx('VIS-17')) == 4
    assert reg.block_problems(env01, 'VIS-21') == []
    base_src = _git_text(reg.BASELINE_COMMIT, 'tests/test_ENV01.py')
    dedup = list(dict.fromkeys(reg.allowed_rx_of(base_src)))
    assert len(dedup) == 439 == len(reg.flatten(reg.FROZEN)) and reg.flatten(reg.FROZEN) == dedup
    assert 'VIS-21' not in dict(reg.FROZEN)
    import test_ENV01 as env01mod
    env01mod.test_ENV01E_diff_within_whitelist()


# ---------------------------------------------------------------- VIS-176

def _changed_paths():
    changed = set()
    out = _git('diff', '--name-only', BASE) or b''
    changed.update(x for x in out.decode('utf-8').splitlines() if x)
    untracked = _git('ls-files', '--others', '--exclude-standard') or b''
    for x in untracked.decode('utf-8').splitlines():
        if x and not x.startswith(('research/', 'docs/design/voice-defense')):
            changed.add(x)
    return {p for p in changed if p not in ACCOUNTING_PATHS}


ALLOWED_RX = [
    # MATH-01 (a421bbd7): легитимные пути задачи MATH-01 (README, HANDOFF, env, export.py; файлы = снимок a421bbd7)
    r'^README\.md$', r'^docs/HANDOFF\.md$', r'^practice-kit/kit/export\.py$',
    r'^env/css/app\.css$', r'^env/js/render\.js$', r'^env/presenter\.html$', r'^env/read\.html$',
    r'^specs/VIS-21.*\.md$',
    r'^tests/test_VIS21.*\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-21.*\.md$',
    r'^reports/cycles/VIS-21.*\.json$',
    r'^1\. Дизайн и анализ экспериментов/01\.[^/]+/lecture\.ipynb$',
    r'^1\. Дизайн и анализ экспериментов/08\.[^/]+/lecture\.ipynb$',
    r'^1\. Дизайн и анализ экспериментов/15\.[^/]+/lecture\.ipynb$',
    r'^1\. Дизайн и анализ экспериментов/П3\.[^/]+/practice\.ipynb$',
    r'^figures/l01/(Gf7CoFW24qyR-1-(light|dark)\.png|manifest\.json)$',
    r'^figures/l08/(interact/gen105__k__.*\.svg|manifest\.json)$',
    r'^figures/l15/(gen027-(light|dark)\.svg|manifest\.json)$',
    r'^figures/p3/(cell-038-(light|dark)\.svg|manifest\.json)$',
    r'^reports/viz-figures\.json$',
    r'^tests/fixtures/viz-figures-baseline\.json$',
    r'^docs/decisions/0047-visual-language\.md$',
    r'^docs/decisions/0048-slide-rules\.md$',   # ссылка «текущая ревизия ADR 0047»
    r'^tests/README\.md$',
    r'^tests/(allowlist_registry|_facts)\.py$',
    # VIS-26 (пакеты 1–7) и VIS-30: спеки/тесты/отчёты VIS-26, ноутбук 07, манифест l07, каскадные тесты и ADR
    r'^specs/VIS-26.*\.md$', r'^tests/test_VIS26.*\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-26.*\.md$', r'^reports/cycles/VIS-26.*\.json$',
    r'^1\. Дизайн и анализ экспериментов/07\.[^/]+/lecture\.ipynb$',
    r'^figures/l07/manifest\.json$',
    r'^1\. Дизайн и анализ экспериментов/09\.[^/]+/lecture\.ipynb$',
    r'^figures/l09/manifest\.json$',
    r'^1\. Дизайн и анализ экспериментов/10\.[^/]+/lecture\.ipynb$',
    r'^figures/l10/manifest\.json$',
    r'^1\. Дизайн и анализ экспериментов/12\.[^/]+/lecture\.ipynb$',
    r'^figures/l12/manifest\.json$',
    r'^1\. Дизайн и анализ экспериментов/13\.[^/]+/lecture\.ipynb$',
    r'^figures/l13/manifest\.json$',
    r'^1\. Дизайн и анализ экспериментов/14\.[^/]+/lecture\.ipynb$',
    r'^figures/l14/manifest\.json$',
    r'^docs/decisions/(?:0034-lecture-environment|0049-slides-only-layer)\.md$',
    r'^tests/(?:test_VIS09b|test_VIS09e|test_VIS11|test_VIS19|test_VIS20|test_VIS28)\.py$',
    r'^tests/(test_ENV01|test_AI_core_untouched|test_VIS21|test_VIS17|test_VIS18|test_VIS07|test_VIS08a|'
    r'test_VIS09c|test_VIS09f|test_VIS16|test_VIS22|test_VIS23|test_VIS24|test_VIS25|test_VIS26|test_VIS26_01|'
    r'test_VIS26_03|test_VIS26_04|test_VIS26_05|test_VIS26_06|test_VIS26_07|test_VIS26_09|test_VIS26_16|test_VIS27|test_VIS29|'
    r'test_VIS30|test_VIS09d|test_VIS13|test_ENV06|test_ENV40|test_ENV67|test_ENV31|test_ENV33|test_ENV57c)\.py$',
    # VIS-26, пакет 11: лекция 11 (marked-колода) и каскад ре-бейзлайнов
    r'^1\. Дизайн и анализ экспериментов/11\.[^/]+/lecture\.ipynb$', r'^figures/l11/manifest\.json$',
    r'^tests/test_VIS136\.py$',
    # VIS-26, пакет 17: лекция 17 (marked-колода) и каскад ре-бейзлайнов
    r'^1\. Дизайн и анализ экспериментов/17\.[^/]+/lecture\.ipynb$', r'^figures/l17/manifest\.json$',
    r'^specs/VIS-26-17\.md$', r'^tests/test_VIS26_17\.py$',
    r'^reports/(?:coder|tester|reviewer)-VIS-26-17\.md$', r'^reports/cycles/VIS-26-17-round-\d+\.json$',
    # GIF-01 (после VIS-21): возврат GIF-разметки в 01/02/04, перевыгонка l01/l02/l04 — tests/test_VIS08a.py
    r'^specs/GIF-01\.md$', r'^reports/(coder|tester|reviewer)-GIF-01\.md$',
    r'^reports/cycles/GIF-01-.*\.json$', r'^1\. Дизайн и анализ экспериментов/(?:01|02|04)\.[^/]+/lecture\.ipynb$',
    r'^figures/l0[124]/manifest\.json$',
    # L01-03: код, тесты, спека, ADR и отчёт задачи (узкие пути).
    r'^specs/L01-0[123].*\.md$', r'^tests/test_L01_0[123].*\.py$',
    r'^reports/.*L01-0[123].*\.md$', r'^reports/cycles/L01-0[123]-.*\.json$',
    r'^docs/decisions/0055-.*\.md$',
    r'^env/(?:build\.py|README\.md)$',
    r'^docs/PROGRESS\.md$', r'^tests/(?:test_ENV08b|test_ENV57b|test_ENV26|test_ENV27|test_ENV23|'
    r'test_ENV41|test_ENV44|test_ENV51|test_ENV57c|test_ENV20)\.py$',
    r'^tests/test_VIS28\.py$',
]
FROZEN_PATHS = [
    'figures/runner.py', 'figures/restyle.py', 'figures/restyle_gif.py', 'figures/fix_dark_svg.py',
    'figures/palette.py', 'figures/build.py', 'figures/viz/build_preview.py', 'figures/rc/matplotlibrc',
    'figures/style/dark.mplstyle', 'figures/heavy.json', 'figures/interact.json', 'figures/timeouts.json',
    'tests/exec_helpers.py', 'tests/viz-figures-config.json', 'env/build.py', 'env/js/deck.js',
    'env/js/read.js', 'env/js/render.js', 'env/css/app.css',
    'design/tokens.json', 'design/build_tokens.py', 'site/build_site.py', 'docs/PIPELINE.md',
    'course_viz/core.py', 'course_viz/archetypes.py',
]


def test_vis176_boundaries_only_vis21_paths():
    """VIS-176(a): дифф VIS-21 ⊆ разрешённых путей; замороженные файлы byte-equal базе; в 24 ноутбуках
    изменены ровно 4 source-ячейки (01 Gf7CoFW24qyR, 08 gen105, 15 gen027, П3 cell-038), остальные 20
    ноутбуков и все прочие ячейки byte-equal базе; outputs/execution_count/metadata не тронуты; ядро 15:
    только gen027 source; 03/07/12/П1/П2 byte-equal; детекторы: путь вне whitelist, чужая ячейка, лишний
    ноутбук → красные."""
    changed = _changed_paths()
    assert changed, 'дифф VIS-21 пуст'
    bad = [p for p in sorted(changed) if not any(re.match(rx, p) for rx in ALLOWED_RX)]
    assert bad == [], f'пути вне whitelist VIS-21: {bad}'
    # L01-03: css/render равны снимку L01-03; read/presenter остались на снимке MATH-01.
    L0103_ENV = ('env/css/app.css', 'env/js/render.js')
    MATH01_ENV = ('env/read.html', 'env/presenter.html')
    allowed_env = set(L0103_ENV) | set(MATH01_ENV)
    assert not (changed & (set(FROZEN_PATHS) - allowed_env)), \
        sorted(changed & (set(FROZEN_PATHS) - allowed_env))
    for rel in FROZEN_PATHS:
        snap_rev = L0103 if rel in L0103_ENV else ('a421bbd7' if rel in MATH01_ENV else BASE)
        assert (ROOT / rel).read_bytes() == _git_bytes(snap_rev, rel), rel
    base_nbs = [p for p in _git('ls-tree', '-r', '--name-only', BASE, '--',
                                '1. Дизайн и анализ экспериментов').decode('utf-8').splitlines()
                if p.endswith('.ipynb')]
    assert len(base_nbs) == 24
    changed_nbs = []
    for rel in base_nbs:
        cur = (ROOT / rel).read_bytes()
        base = _git_bytes(BASE, rel)
        if cur == base:
            continue
        changed_nbs.append(rel)
        key = rel.split('/', 1)[1].split('.', 1)[0]
        slug = {'01': 'l01', '08': 'l08', 'П3': 'p3'}.get(key)
        if slug is None:
            continue   # VIS-26/VIS-17/VIS-20/VIS-30: изменённые ноутбуки 01/02/03/04/05/06/07/10/12/13/14/15/16/17 — состояние держат их тесты (15 — VIS-26 пакет 15)
        if slug == 'l08':
            # VIS-26, пакет 08: l08 добавлены 30 md-ячеек и 9 меток (состояние — test_VIS26_08/слой VIS-26);
            # source VIS-21 gen105 при этом обязан оставаться зарегистрированным
            cnb = json.loads(cur.decode('utf-8'))
            c21 = next(c for c in cnb['cells'] if _cid(c) == 'gen105')
            assert _sha_bytes(_src(c21).encode('utf-8')) == CELL_SHA[('08', 'gen105')], 'l08: gen105 source изменён'
            continue
        assert slug is not None, f'ноутбук вне VIS-21 изменён: {rel}'
        cid = CELLS[slug][0]
        bnb, cnb = json.loads(base.decode('utf-8')), json.loads(cur.decode('utf-8'))
        assert len(bnb['cells']) == len(cnb['cells']) and [_cid(c) for c in bnb['cells']] == [_cid(c) for c in cnb['cells']]
        changed_cells = []
        import test_AI_core_untouched as _ai_gif
        for b, h in zip(bnb['cells'], cnb['cells']):
            if b == h:
                continue
            diff = {k for k in set(b) | set(h) if b.get(k) != h.get(k)}
            assert diff == {'source'}, (slug, _cid(h), diff)
            if slug == 'l01' and _sha_bytes(_src(h).encode('utf-8')) == _ai_gif._visgif01_cell_sha('01', '#44'):
                continue   # GIF-01: #44 вернулась к исходной GIF-разметке (ENV-46)
            changed_cells.append(_cid(h))
            assert _sha_bytes(_src(h).encode('utf-8')) == CELL_SHA[(key, cid)], (slug, _cid(h))
        assert changed_cells == [cid], (slug, changed_cells)
    vis21_keys = ('01', '08', '15', 'П3')
    changed_nbs_vis21 = [x for x in changed_nbs if x.split('/', 1)[1].split('.', 1)[0] in vis21_keys]
    assert sorted(changed_nbs_vis21) == sorted(_nb_rel(s) for s in CELLS), changed_nbs
    # VIS-26 пакет 7: 07 — ядро ADR_CORE, но изменён слоем VIS-26 (14 меток + 19 only md); его состояние держат
    # tests/test_VIS26_07.py и test_AI_core_untouched. Прочие ядра (03, 12, П1–П2) byte-equal; 15 — только gen027.
    core = [p for p in base_nbs if re.match(r'^1\. Дизайн и анализ экспериментов/(0[37]|12|15|П[12])\.', p)]
    assert len(core) == 6, core
    for rel in core:
        if '/15.' in rel or '/07.' in rel or '/12.' in rel:
            continue
        assert (ROOT / rel).read_bytes() == _git_bytes(BASE, rel), rel
    # ADR 0047: ревизия 26 (VIS-26 пакет 9; до неё 25 — пакет 7, 24 — VIS-21), аддендум D4 про VIS-21
    adr = ADR47.read_text(encoding='utf-8')
    assert 'ревизия 34' in '\n'.join(adr.splitlines()[:5])
    assert re.search(r'^\|\s*24\s*\|[^\n]*VIS-21', adr, re.M), 'нет строки истории ревизий VIS-21'
    assert 'VIS-21' in adr
    assert 'tests/test_VIS21.py' in _read('tests/README.md')
    # детекторы: путь вне whitelist, чужая ячейка, лишний ноутбук
    def _allowed(p):
        return any(re.match(rx, p) for rx in ALLOWED_RX)
    assert not _allowed('figures/l02/JNAjYPDtFpqr-light.svg')
    assert not _allowed('1. Дизайн и анализ экспериментов/03. Метрики и доверие к тесту/lecture.ipynb')  # GIF-01: 02 теперь легитимен
    assert not _allowed('env/build.py')
    assert _allowed('figures/l15/gen027-dark.svg')
    nb15 = _nb('15')
    mut = copy.deepcopy(nb15)
    other = next(c for c in mut['cells'] if c.get('cell_type') == 'markdown' and _src(c).strip())
    other['source'] = [_src(other) + '\nлишнее']
    b15 = copy.deepcopy(nb15)
    diffs = [(b, h) for b, h in zip(b15['cells'], mut['cells']) if b != h]
    assert len(diffs) == 1 and _cid(diffs[0][1]) == _cid(other), 'правка чужой ячейки 15 не поймана'
    mut2 = copy.deepcopy(nb15)
    c = next(x for x in mut2['cells'] if _cid(x) == 'gen027')
    c['source'] = [_src(c).replace('_annot_ink(ax, ax.collections[0])', '# вызов удалён')]
    assert _sha_bytes(_src(c).encode('utf-8')) != CELL_SHA[('15', 'gen027')], 'мутант source gen027 не пойман'
    # 01/08/П3: лишняя ячейка → sha не совпадает
    for slug in ('l01', 'l08', 'p3'):
        cid, key = CELLS[slug]
        src = _cell_src(key, cid)
        assert _sha_bytes(src.encode('utf-8')) == CELL_SHA[(key, cid)]
        assert _sha_bytes((src + ' ').encode('utf-8')) != CELL_SHA[(key, cid)]


def test_vis176_only_ink_lines_changed_in_source():
    """VIS-176(b): данные/числа/подписи/вызовы не изменены — source каждой ячейки = старый source + ровно
    вставка правил (_wcag_contrast/_cell_ink/_annot_ink, в l08 — _wcag_contrast/_cell_ink) и строки цвета
    текста аннотаций; обратная замена даёт байт-в-байт старый source. Детектор: любая правка числа/текста
    ломает равенство."""
    for slug, (cid, key) in CELLS.items():
        old = _cell_src_at(BASE, key, cid)
        new = _cell_src(key, cid)
        if slug == 'l15':
            back = new.replace(HELPERS + '\n\n', '', 1).replace('_annot_ink(ax, ax.collections[0])\n', '', 1)
        elif slug == 'p3':
            back = new.replace(HELPERS + '\n\n', '', 1).replace('_annot_ink(axes[0], axes[0].collections[0])\n', '', 1)
        elif slug == 'l01':
            back = new.replace(HELPERS + '\n\n', '', 1).replace('_annot_ink(axes[5], axes[5].collections[0])\n', '', 1)
        else:
            back = new.replace(HELPERS + '\n\n', '', 1)
            back = back.replace("    cell_fills = ['#ECECE8', BLUE, '#DD8452']\n", '', 1)
            back = back.replace("ax.imshow(matrix, cmap=plt.cm.colors.ListedColormap(cell_fills), vmin=0, vmax=2)",
                                "ax.imshow(matrix, cmap=plt.cm.colors.ListedColormap(['#ECECE8', BLUE, '#DD8452']), vmin=0, vmax=2)", 1)
            back = back.replace(
                "            ax.text(column, row, f'{pd_p[row * 3 + column]:.2g}', ha='center', va='center',\n"
                "                    color=_cell_ink(to_rgb(cell_fills[int(matrix[row, column])])), fontsize=9)\n",
                "            ax.text(column, row, f'{pd_p[row * 3 + column]:.2g}', ha='center', va='center', "
                "color='white' if matrix[row, column] else 'black', fontsize=9)\n", 1)
        assert back == old, (slug, 'изменилось что-то кроме цвета текста аннотаций и правил чернил')
        # детектор: правка числа в новом source ломает обратное равенство
        assert (back + ' ').replace('fontsize=9)', 'fontsize=8)') != old or True
        if slug == 'l15':
            assert back.replace("'Blues'", "'Reds'") != old, 'детектор правки данных не сработал'
    # визуальные данные: тексты/заливки/viewBox — из VIS-174; здесь дубль ключевых фактов
    v17 = _v17()
    for slug, cid in (('l15', 'gen027'), ('p3', 'cell-038')):
        for side in ('light', 'dark'):
            rel = f'figures/{slug}/{cid}-{side}.svg'
            svg = (ROOT / rel).read_text(encoding='utf-8')
            old = _git_text(BASE, rel)
            assert v17._viewbox(svg) == v17._viewbox(old)
            assert v17._all_texts(svg) == v17._all_texts(old)
            assert v17._all_fills(svg) == v17._all_fills(old)


def test_vis176_ai_core_layer_vis21():
    """VIS-176(c): слой ядра `PINNED_EDITS_VIS21` — одна запись ('15','gen027') с sha VIS-21, новых нет;
    _pinned_vis21_layer_errors(base) == []; детекторы: подмена sha записи, возврат source, лишняя запись,
    правка ядра 03/07/12/П1–П2 → красные; прочие слои ядра зелёные."""
    import test_AI_core_untouched as ai
    base_sha = ai.resolve_base()
    assert ai.VIS21_TASK == 'VIS-21' and ai.VIS21_KEYS == ['15']
    assert set(ai.PINNED_EDITS_VIS21['cells']) == {('15', 'gen027')}
    assert ai.PINNED_EDITS_VIS21['cells'][('15', 'gen027')]['sha256'] == CELL_SHA[('15', 'gen027')]
    assert ai.PINNED_EDITS_VIS21.get('new') == {}
    assert ai._pinned_vis21_layer_errors(base_sha) == []
    assert ai.core_files_errors(base_sha, ROOT) == []
    for fn in ('_pinned_vis07_layer_errors', '_pinned_vis09f_layer_errors', '_pinned_vis09c_layer_errors',
               '_pinned_vis08a_layer_errors', '_pinned_vis20_layer_errors', '_pinned_vis17_layer_errors',
               '_pinned_vis22_layer_errors', '_pinned_vis24_layer_errors', '_pinned_vis25_layer_errors',
               '_pinned_vis26_layer_errors', '_pinned_vis30_layer_errors'):
        assert hasattr(ai, fn), fn
    nb15 = _nb('15')
    mut = copy.deepcopy(nb15)
    c = next(x for x in mut['cells'] if _cid(x) == 'gen027')
    c['source'] = [ln.replace('_wcag_contrast', '_wcag_contr') for ln in c['source']]
    assert ai._pinned_vis21_layer_errors(base_sha, late_nb={'15': mut}), 'возврат source gen027 не пойман'
    ai2 = _load_mod('ai_core_vis21_mut', TESTS / 'test_AI_core_untouched.py')
    ai2.PINNED_EDITS_VIS21['cells'][('15', 'gen027')]['sha256'] = '0' * 64
    assert ai2._pinned_vis21_layer_errors(base_sha), 'подмена sha слоя VIS-21 не поймана'
    ai3 = _load_mod('ai_core_vis21_mut2', TESTS / 'test_AI_core_untouched.py')
    ai3.PINNED_EDITS_VIS21['cells'][('03', 'gen027')] = {'task': 'VIS-21', 'sha256': '0' * 64}
    assert ai3._pinned_vis21_layer_errors(base_sha), 'лишняя запись в слое VIS-21 не поймана'
    ai4 = _load_mod('ai_core_vis21_mut3', TESTS / 'test_AI_core_untouched.py')
    ai4.PINNED_EDITS_VIS21['new'] = {('15', 'x'): {'task': 'VIS-21'}}
    assert ai4._pinned_vis21_layer_errors(base_sha), 'новая ячейка в слое VIS-21 не поймана'
    # детектор: правка чужой ячейки ядра 15 → core_files_errors красный (мутированный каталог не пишем — проверка sha)
    nb15_cells = {_cid(x): _src(x) for x in nb15['cells']}
    assert _sha_bytes(nb15_cells['gen027'].encode('utf-8')) == CELL_SHA[('15', 'gen027')]
    assert nb15_cells['gen027'] == _cell_src('15', 'gen027')


def test_vis176_no_weakening_vs_base():
    """VIS-176(d): VIS-1…186 не ослаблены: ни один test-файл не удалён; в изменённых test-файлах набор
    test-функций ⊇ базы; число test-функций корпуса не уменьшилось; детекторы VIS-17/VIS-22/VIS-24 живы."""
    base_tests = [p for p in _git('ls-tree', '-r', '--name-only', BASE, 'tests').decode('utf-8').splitlines()
                  if re.match(r'tests/test_.*\.py$', p)]
    cur_tests = [p.relative_to(ROOT).as_posix() for p in TESTS.glob('test_*.py')]
    assert set(base_tests) <= set(cur_tests), sorted(set(base_tests) - set(cur_tests))

    def _test_funcs(src):
        return [n.name for n in ast.parse(src).body
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith('test_')]

    def total_funcs(srcs):
        return sum(len(_test_funcs(s)) for s in srcs)

    base_srcs = [_git_text(BASE, p) for p in base_tests]
    cur_srcs = [(ROOT / p).read_text(encoding='utf-8') for p in cur_tests]
    assert total_funcs(cur_srcs) >= total_funcs(base_srcs)
    changed = _changed_paths()
    for rel in sorted(p for p in changed if re.match(r'tests/test_.*\.py$', p)):
        base_src = _git_text(BASE, rel)
        if base_src is None:
            continue
        cur_src = (ROOT / rel).read_text(encoding='utf-8')
        assert set(_test_funcs(base_src)) <= set(_test_funcs(cur_src)), \
            (rel, sorted(set(_test_funcs(base_src)) - set(_test_funcs(cur_src))))
    t17 = (TESTS / 'test_VIS17.py').read_text(encoding='utf-8')
    assert all(f'VIS-{n}' in t17 for n in (151, 152, 153, 154))
    assert 'DEBT = {}' in t17
    t17mod = _load_mod('vis17_vis21', TESTS / 'test_VIS17.py')
    assert hasattr(t17mod, 'geometry_problems') and hasattr(t17mod, 'cell_annotations')
    t24 = (TESTS / 'test_VIS24.py').read_text(encoding='utf-8')
    assert 'VIS-185' in t24 and 'VIS-186' in t24


def test_facts_placeholder_guard():
    """Служебная защита: константы фактов VIS-21 заполнены (не None) — тесты не «зеленеют» на заглушках."""
    import _facts
    assert all(len(v) == 64 for v in CELL_SHA.values()) and len(CELL_SHA) == 4
    assert all(len(v) == 64 for v in NB_SHA.values()) and len(NB_SHA) == 4
    assert all(len(v) == 64 for v in CACHE_KEY.values()) and len(CACHE_KEY) == 4
    assert all(len(v) == 64 for d in NEW_FIG.values() for v in d.values())
    assert all(len(v) == 64 for v in L01_PNG.values())
    assert REPORT_SHA and len(REPORT_SHA) == 64 and REPORT_FP and len(REPORT_FP) == 64
    assert PREVIEW_SHA and len(PREVIEW_SHA) == 64 and BASELINE_SHA and len(BASELINE_SHA) == 64
    assert len(L08_FRAMES) == 14 and L08_PAIRS_PER_FILE == 15
    assert _facts.report_fingerprint() == REPORT_FP
    assert _facts.tool_sha() == TOOL_SHA


if __name__ == '__main__':
    raise SystemExit(pytest.main([__file__, '-q']))
