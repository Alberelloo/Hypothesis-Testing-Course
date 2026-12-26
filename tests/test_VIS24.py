"""VIS-24 — χ² на 02-16 (ячейка JNAjYPDtFpqr, слайд 19): читаемость после выноса легенд.

Спека `specs/VIS-24.md`. Инварианты:
  VIS-185  χ²-фигура l02 JNAjYPDtFpqr (light+dark): aspect (viewBox w/h) ∈ [2,9; 3,1] (D3 3,0 ± 0,1),
           min(font-size) ≥ 13,0 и VIS-6 (max × 900 / viewBox_width ≥ 13); легенды вне осей и без налезаний
           (`test_VIS17.geometry_problems`, наборы подписей == VIS-181 WANT_LEGENDS); на слайде 02-19
           (text-раскладка, 1 фигура, 432 знака) фигура занимает ≥ 60 % ширины тела, а рендер min-кегля при
           1280×900 ≥ 10,0 CSS px; fill-нижняя граница ≥ 0,5; layout/hero/колода 02 не изменились (28 слайдов,
           l02[19] text, layouts корпуса 161/297/32/19, герои 19, deck-digest меняется только source χ²-ячейки);
           детекторы: узкий viewBox / кегль 12 / подмена легенды / расширенные оси → красные.
  VIS-186  перевыгонка только l02: манифест свежий (notebook_sha256 = ноутбуку, cache_key, _manifest_ok,
           _verify_lesson == [], tool/requirements/docker прежние); изменились sha ровно JNAjYPDtFpqr light+dark,
           прочие 23 фигуры l02 и interact byte-equal базе, манифесты 23 других занятий byte-equal; отчёт:
           fingerprint == пересчёту, totals 212/206/6/35/400/25/1262/23, aspect_non_d3.static == 140 (χ²
           остаётся в D3: 1,7437 → 3,0024), interact 375, foreign_color 40/42, kegel 0/0, missing_paragraph 0,
           duplicate 9; preview == render(), preview_problems == []; база after == 'VIS-24', violations ==
           отчёту, храповик пуст; пилотная база не менялась; реестр: 502 rx, блок VIS-24 (4) перед VIS-18
           (хвост … VIS-30 → VIS-29 → VIS-23 → VIS-24 → VIS-18), FROZEN = 439; границы: дифф VIS-24 ⊆
           разрешённых путей, в ноутбуке 02 изменена только source-ячейка JNAjYPDtFpqr (sha VIS-24), outputs/
           execution_count/metadata не тронуты, ядро 03/07/12/15 и П1–П2 byte-equal; VIS-1…183 не ослаблены.
"""
import ast
import copy
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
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
NB02_REL = '1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb'

BASE = 'e0466f4e'     # база VIS-24 (HEAD на старте)
L0103 = '__L0103__'   # L01-03: снимок render.js/app.css с обёрткой li-scroll
MIN_FONT = 13.0
TOOL_SHA = '732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458'
VIS24_CELL_ID = 'JNAjYPDtFpqr'
VIS24_CELL_SHA = 'c5936eaeb74f0f3b972416f01460e700edc0a83fec0e346d77176c932859727c'
NB02_SHA = '093864fc41205fc7aa00950cf41460ced454e9fff5f3fef1faca6e1c7f65bb49'
L02_CACHE_KEY = '075b05f8e19d8e2490dc1190bae124f8fcbd6ea687933d577ccdb15f49ee41b6'
# факты перевыгонки VIS-24 (из вывода кода/сборки: figures/l02/manifest.json, reports/viz-figures.json)
NEW_FIG = {
    'light': '6e87f533a6864349d1d6b9680adf3fbee39441b29d3ce149780d2dba4a33706d',
    'dark': '3afcbd42cd41326bf5c0f88002b5a7220e658b1cae869f7e827e486fc9929ea6',
}
OLD_FIG = {
    'light': '5a5fbdf451697c81cf29860a35176d93938e66f3d61ed40c42cd1958f5f08b1a',
    'dark': '080ac9c3b6e4c338b73205253bb5515e3dc1a6af005e01be1256bcc25eefb295',
}
REPORT_SHA = '2e74d42657238f8b9ccac02fd93370f7ef4564370ca83b363f948d66cbd6e9f7'   # VIS-21: после перевыгонки 01/08/15/П3
PREVIEW_SHA = 'c1191e8bb83960e192fd40ff61d58c1391b1f973494b89bfeec9b8fc560d4a51'
REPORT_FP = 'e65132cd7c1277b73207080f0adebe4aaa624534897d397e02cb6851e3b7dc6e'   # VIS-21: fingerprint после перевыгонки
BASELINE_SHA = 'b4bd6b8c638b79b4baf894ef0d85021537e1bd4997c899a3f71461a76460f07f'   # VIS-21: after == 'VIS-21'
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
# токены раскладки (design/tokens.json / env/build.py): тело слайда 860,8 canvas-px; --slide-figure-text-height: 55
CANVAS_W, CANVAS_H, CANVAS_PAD = 1920, 1080, 48
BODY_H = 860.8
BODY_W = CANVAS_W - 2 * CANVAS_PAD
FIG_TEXT_FRAC = 0.55          # CSS: height: min(calc(var(--slide-figure-text-height) * 1cqh), 100cqw / aspect)
CSS_SCALE_1280 = 1280 / 1920  # 1280×900: холст 1920×1080 масштабируется в 1280×900
MIN_RENDERED_CSS_PX = 10.0


def _git(*args):
    return subprocess.run(['git', *args], cwd=str(ROOT), capture_output=True).stdout


def _git_text(rev, rel):
    out = _git('show', f'{rev}:{rel}')
    return out.decode('utf-8') if out else None


def _git_bytes(rev, rel):
    out = subprocess.run(['git', 'show', f'{rev}:{rel}'], cwd=str(ROOT), capture_output=True)
    return out.stdout if out.returncode == 0 else None


def _sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def _read(rel):
    return (ROOT / rel).read_text(encoding='utf-8')


def _load_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _nb():
    return json.loads((ROOT / NB02_REL).read_text(encoding='utf-8'))


def _report():
    return json.loads(REPORT_PATH.read_text(encoding='utf-8'))


def _svg(side):
    return (FIG / 'l02' / f'{VIS24_CELL_ID}-{side}.svg').read_text(encoding='utf-8')


def _min_font(svg):
    fonts = [float(x) for x in re.findall(r'font-size:\s*([0-9.]+)px', svg)]
    fonts += [float(x) for x in re.findall(r'font-size="([0-9.]+)', svg)]
    return min(fonts) if fonts else None


def _max_ratio(svg):
    _, _, w, _ = _viewbox(svg)
    fonts = [float(x) for x in re.findall(r'font-size:\s*([0-9.]+)px', svg)]
    return max(fonts) * 900.0 / w if fonts and w else None


def _viewbox(svg):
    m = re.search(r'viewBox="([^"]+)"', svg)
    v = [float(x) for x in m.group(1).replace(',', ' ').split()]
    return v[0], v[1], v[2], v[3]


def _display_size(aspect):
    """(w, h) в canvas-px: text-раскладка с текстом, CSS `height: min(55% body, 100cqw/aspect)`."""
    h = min(FIG_TEXT_FRAC * BODY_H, BODY_W / aspect)
    return h * aspect, h


def _vis185_svg_problems(svg):
    """VIS-185(a–c): один SVG (light|dark) χ²-фигуры."""
    import test_VIS17 as v17
    problems = []
    _, _, vw, vh = _viewbox(svg)
    aspect = vw / vh
    if not (2.9 <= aspect <= 3.1):
        problems.append(f'aspect {aspect:.4f} вне D3 [2,9; 3,1]')
    mf = _min_font(svg)
    if mf is None or mf < MIN_FONT:
        problems.append(f'min_font {mf} < 13,0')
    mr = _max_ratio(svg)
    if mr is None or mr < MIN_FONT:
        problems.append(f'VIS-6 max ratio {mr} < 13')
    _, rects, legends, _ = v17.svg_geometry(svg)
    if len(rects) != 3:
        problems.append(f'осей {len(rects)} != 3')
    if len(legends) != 3:
        problems.append(f'легенд {len(legends)} != 3')
    probs = v17.geometry_problems(svg, tuple(sorted(legends)))
    problems += [f'геометрия: {p}' for p in probs[:6]]
    # легенды вне осей + наборы подписей == VIS-181
    import test_VIS22 as v22
    want = v22.WANT_LEGENDS[VIS24_CELL_ID]
    got = v22._legend_labels(svg)
    if [got[g] for g in sorted(got)] != want:
        problems.append('наборы подписей легенд != эталону VIS-181')
    for lid, bb in legends.items():
        lx0, ly0, lx1, ly1 = bb
        for (rx, ry, rw, rh) in rects:
            ix = max(0.0, min(lx1, rx + rw) - max(lx0, rx))
            iy = max(0.0, min(ly1, ry + rh) - max(ly0, ry))
            if ix > 0.5 and iy > 0.5:
                problems.append(f'{lid} пересекает оси ({ix:.1f}×{iy:.1f})')
    # рендер в text-раскладке слайда 02-19: ширина ≥ 60 % тела, min-кегль при 1280×900 ≥ 10 CSS px
    dw, dh = _display_size(aspect)
    if dw < 0.6 * BODY_W:
        problems.append(f'фигура {dw:.1f}px < 60% тела ({0.6 * BODY_W:.1f}px)')
    css_px = mf * dw / vw * CSS_SCALE_1280
    if css_px < MIN_RENDERED_CSS_PX:
        problems.append(f'min-кегль на слайде {css_px:.2f} CSS px < {MIN_RENDERED_CSS_PX}')
    if dh / BODY_H < 0.5:
        problems.append(f'fill-нижняя граница {dh / BODY_H:.3f} < 0,5')
    return problems


# ---------------------------------------------------------------- VIS-185: фигура

def test_vis185_chi2_figure_aspect_fonts_legends_render():
    """VIS-185(a–c): χ² JNAjYPDtFpqr light+dark — aspect ∈ [2,9; 3,1] (факт 3,0024), min_font ≥ 13,0 (21,14),
    VIS-6 ≥ 13 (13,02), 3 оси и 3 легенды вне осей без налезаний (geometry_problems пуст), подписи легенд ==
    VIS-181; на слайде 02-19 text-раскладки фигура 1421,3×473,4 canvas-px (77,9 % тела по ширине, 55 % по высоте),
    min-кегль при 1280×900 = 12,33 CSS px ≥ 10; fill-нижняя граница 0,55 ≥ 0,5."""
    aspects = {}
    for side in ('light', 'dark'):
        svg = _svg(side)
        probs = _vis185_svg_problems(svg)
        assert probs == [], (side, probs[:6])
        _, _, vw, vh = _viewbox(svg)
        aspects[side] = vw / vh
        assert _sha_bytes((FIG / 'l02' / f'{VIS24_CELL_ID}-{side}.svg').read_bytes()) == NEW_FIG[side]
    assert abs(aspects['light'] - aspects['dark']) < 1e-9, aspects
    light = _svg('light')
    # факт: размеры/кегли/рендер (числа — из сборки и формулы CSS; закреплены, чтобы регресс не прошёл молча)
    vw, vh = _viewbox(light)[2:]
    assert abs(vw - 1624.155369) < 1e-3 and abs(vh - 540.960791) < 1e-3, (vw, vh)
    assert abs(aspects['light'] - 3.0024) < 1e-3, aspects['light']
    dw, dh = _display_size(aspects['light'])
    assert abs(dw - 1421.3) < 0.2 and abs(dh - 473.4) < 0.2, (dw, dh)
    assert dw / BODY_W >= 0.6 and dh / BODY_H >= 0.5
    mf = _min_font(light)
    assert abs(mf - 21.142944) < 1e-5, mf
    css_px = mf * dw / vw * CSS_SCALE_1280
    assert abs(css_px - 12.33) < 0.02 and css_px >= 10.0, css_px
    # тексты панелей/субтитр на месте
    for needle in ('Наблюдаемые и ожидаемые частоты', 'Доли по категориям', 'Накопленные доли p-value',
                   'Ожидание (контроль)', 'Эмпирическое', 'χ²-тест категории'):
        assert needle in light, needle


def test_vis185_detectors_narrow_font_legend_axes():
    """VIS-185 детекторы: суженный viewBox (aspect вне D3 + геометрия), кегль 12, смена подписи легенды,
    расширенные оси (легенда пересекает оси) → красные."""
    import test_VIS17 as v17
    light = _svg('light')
    assert _vis185_svg_problems(light) == []
    narrow = v17._narrow_viewbox(light, factor=0.6)
    assert narrow != light and _vis185_svg_problems(narrow), 'суженный viewBox не пойман'
    small = re.sub(r'font-size:\s*[0-9.]+px', 'font-size: 12px', light)
    assert small != light and any('min_font' in p for p in _vis185_svg_problems(small)), 'кегль 12 не пойман'
    bad_label = light.replace('Ожидание (контроль)', 'Ожидание (контр.)', 1)
    assert bad_label != light and any('подписей' in p for p in _vis185_svg_problems(bad_label)), \
        'смена подписи легенды не поймана'
    # «легенда внутри осей»: растягиваем первую clipPath-ось до полосы легенды (y до 420) — легенда пересекает оси
    inside = re.sub(r'(<clipPath id="[^"]+">\s*<rect x="[0-9.]+" y="[0-9.]+" width="[0-9.]+" height=")'
                    r'[0-9.]+(")', r'\g<1>420.0\g<2>', light, count=1)
    assert inside != light and any('пересекает оси' in p for p in _vis185_svg_problems(inside)), \
        'легенда внутри осей не поймана'


def test_vis185_layout_hero_deck_unchanged(built_site):
    """VIS-185(d): сборка — `_layout_problems` пуст; 02: 28 слайдов, слайд 19 — text/1 фигура/432 знака, ячейки
    [JzbqcXGjUnYb, vis25-02-chi2, JNAjYPDtFpqr]; layouts корпуса 161/297/32/19 (509 слайдов), герои 19 (без χ²);
    `_recompute_layouts` == данным; deck-digest 02 изменился только source χ²-ячейки (с базовым source ==
    dd16765-эталону); в данных figure_aspects[0] == 3,0024, figure_min_fonts ≥ 13,0."""
    import test_VIS16 as v16
    import test_VIS19 as v19
    import test_VIS30 as v30
    assert built_site.proc.returncode == 0, (built_site.proc.stderr or '')[-1500:]
    env_dir = Path(built_site.out) / 'env'
    manifest = json.loads((env_dir / 'manifest.json').read_text(encoding='utf-8'))
    datas = {l['slug']: json.loads((env_dir / 'data' / f"{l['slug']}.json").read_text(encoding='utf-8'))
             for l in manifest['lessons']}
    build = _load_mod('env_build_vis24', ROOT / 'env' / 'build.py')
    tokens = json.loads((ROOT / 'design' / 'tokens.json').read_text(encoding='utf-8'))['slide']
    assert v16._layout_problems(datas, build, tokens) == []
    d02 = datas['l02']
    slides = d02['deck']['slides']
    assert len(slides) == 28, len(slides)
    s19 = slides[19]
    assert (s19['layout'], s19['figures'], s19['text_chars']) == ('text', 1, 432), \
        (s19['layout'], s19['figures'], s19['text_chars'])
    by_i = {c['i']: c for c in d02['cells']}
    assert [by_i[i]['id'] for i in s19['cells']] == ['JzbqcXGjUnYb', 'vis25-02-chi2', VIS24_CELL_ID]
    import test_VIS25 as v25
    assert [s['layout'] for s in slides] == v25.LAYOUTS, 'layout слайдов 02 изменился'
    cell = next(c for c in d02['cells'] if c.get('id') == VIS24_CELL_ID)
    assert abs(cell['figure_aspects'][0] - 3.0024) < 1e-3, cell['figure_aspects']
    assert cell['figure_min_fonts'] and all(v >= MIN_FONT for v in cell['figure_min_fonts']), cell['figure_min_fonts']
    layouts = {}
    for dd in datas.values():
        for s in dd['deck']['slides']:
            layouts[s['layout']] = layouts.get(s['layout'], 0) + 1
    assert layouts == EXPECTED_LAYOUTS and sum(layouts.values()) == 515, layouts
    assert v16._hero_list(datas, build) == EXPECTED_HEROES
    for slug, dd in datas.items():
        rec = v19._recompute_layouts(dd, build)
        assert [(r['layout'], r['figures'], r['text_chars']) for r in rec] == \
               [(s['layout'], s['figures'], s['text_chars']) for s in dd['deck']['slides']], slug
    # deck-digest 02: изменился только source χ²-ячейки; текст/разметка/структура — те же
    assert v30._deck_digest(d02) == v30.DECK_DIGEST['02'] == v30._deck_digest(d02)
    base_nb = json.loads(_git_text(BASE, NB02_REL))
    base_src = next(''.join(c['source']) for c in base_nb['cells']
                    if (c.get('id') or (c.get('metadata') or {}).get('id')) == VIS24_CELL_ID)
    mut = copy.deepcopy(d02)
    chi = next(c for c in mut['cells'] if c.get('id') == VIS24_CELL_ID)
    chi['source'] = base_src
    assert v30._deck_digest(mut) == '9d3511c4adaf64b26d7d454ec934abaaf1d45e9244741d8f76bc137fd46a24f2', \
        'deck-digest 02 изменился не только source χ²-ячейки'


# ---------------------------------------------------------------- VIS-186: перевыгонка/эталоны/храповик

def _manifest_fresh(slug, man, build):
    lesson = build._find_lesson(slug)
    nb_sha, req_sha, tool_sha = build._env_hashes(lesson)
    key = build._cache_key(nb_sha, req_sha, tool_sha, man.get('docker_image_id') or '')
    return {
        'tool': tool_sha == TOOL_SHA and man.get('tool_sha256') == tool_sha,
        'req': man.get('requirements_sha256') == req_sha,
        'nb': man.get('notebook_sha256') == nb_sha,
        'key': man.get('cache_key') == key,
        'ok': build._manifest_ok(FIG / slug / 'manifest.json', key),
    }


def test_vis186_manifest_l02_fresh_only_chi2_changed():
    """VIS-186(a): l02-манифест свежий (cache_key, notebook_sha256 == sha ноутбука, _verify_lesson пуст); изменились
    sha ровно JNAjYPDtFpqr light+dark (NEW_FIG); прочие 23 фигуры l02 и interact byte-equal e0466f4e; tool/
    requirements/docker прежние; манифесты 23 других занятий byte-equal базе."""
    build = _load_mod('fig_build_vis24', FIG / 'build.py')
    man = json.loads((FIG / 'l02' / 'manifest.json').read_text(encoding='utf-8'))
    base = json.loads(_git_text(BASE, 'figures/l02/manifest.json'))
    fresh = _manifest_fresh('l02', man, build)
    assert all(fresh.values()), fresh
    lesson = build._find_lesson('l02')
    assert build._verify_lesson('l02', lesson, FIG / 'l02') == []
    for k in ('tool_sha256', 'requirements_sha256', 'docker_image_id', 'slug', 'lesson'):
        assert man.get(k) == base.get(k), k
    assert man['notebook_sha256'] == hashlib.sha256((ROOT / NB02_REL).read_bytes()).hexdigest() == NB02_SHA
    assert man['cache_key'] == L02_CACHE_KEY and man['cache_key'] != base['cache_key']
    figs, base_figs = man.get('figures') or [], base.get('figures') or []
    assert [(f['cell'], f['light'], f['dark']) for f in figs] == \
           [(f['cell'], f['light'], f['dark']) for f in base_figs]
    changed = []
    for f, b in zip(figs, base_figs):
        if f == b:
            for side in ('light', 'dark'):
                assert (FIG / 'l02' / f[side]).read_bytes() == _git_bytes(BASE, f'figures/l02/{f[side]}'), f[side]
            continue
        changed.append(f['cell'])
        assert f['cell'] == VIS24_CELL_ID
        for side in ('light', 'dark'):
            p = FIG / 'l02' / f[side]
            assert _sha_bytes(p.read_bytes()) == f[f'{side}_sha256'] == NEW_FIG[side], f[side]
            assert f[f'{side}_sha256'] != b[f'{side}_sha256'] == OLD_FIG[side], f[side]
    assert changed == [VIS24_CELL_ID], changed

    def strip_t(o):
        if isinstance(o, dict):
            return {k: strip_t(v) for k, v in o.items() if k not in ('t_first', 't_frames')}
        if isinstance(o, list):
            return [strip_t(v) for v in o]
        return o
    assert strip_t(man.get('interact')) == strip_t(base.get('interact'))
    for e in man.get('interact') or []:
        for name, _sha in build._interact_files(e):
            rel = f'figures/l02/{name}'
            old = _git_bytes(BASE, rel)
            if old is not None:
                assert (FIG / 'l02' / name).read_bytes() == old, rel
    for p in sorted(FIG.glob('*/manifest.json')):
        if p.parent.name in ('l02', 'l01', 'l08', 'l15', 'p3', 'l03', 'l04', 'l05', 'l06', 'l07', 'l09', 'l10', 'l11', 'l12', 'l13', 'l14', 'l17'):
            continue   # VIS-21: l01/l08/l15/p3 перевыгнаны; VIS-26: l03–l07 перевыгнаны штатно (состояние — tests/test_VIS26*.py)
        rel = p.relative_to(ROOT).as_posix()
        assert p.read_bytes() == _git_bytes(BASE, rel), rel


def test_vis186_report_baselines_preview():
    """VIS-186(b,c): отчёт: sha == REPORT_SHA, fingerprint == пересчёту == REPORT_FP, totals как в VIS-30,
    violations по факту (aspect_non_d3 static 140 — χ² остаётся в D3: 1,7437 → 3,0024, l02 == 12), база after
    'VIS-24' и violations == отчёту, храповик пуст; пилотная база byte-equal базе; preview == render(),
    preview_problems == [], sha == PREVIEW_SHA; детекторы: превышение базы/подмена fingerprint → красный."""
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
    assert report['lessons']['l02']['aspect_non_d3'] == base_rep['lessons']['l02']['aspect_non_d3'], \
        'χ² вышел из D3 (aspect 3,0024) или сломал счёт l02'
    assert report['lessons']['l02'].get('foreign_color_figures', 0) == 0
    baseline = json.loads(BASELINE_PATH.read_text(encoding='utf-8'))
    assert hashlib.sha256(BASELINE_PATH.read_bytes()).hexdigest() == BASELINE_SHA
    assert baseline.get('schema') == 1 and baseline.get('after') == 'VIS-21', baseline.get('after')
    assert baseline['violations'] == v, (baseline['violations'], v)
    assert viz.ratchet_problems(v, baseline['violations']) == []
    assert PILOT_BASELINE_PATH.read_bytes() == _git_bytes(BASE, 'tests/fixtures/viz-figures-pilot-baseline.json')
    bp = _load_mod('build_preview_vis24', FIG / 'viz' / 'build_preview.py')
    html_text = PREVIEW_HTML.read_text(encoding='utf-8')
    assert html_text == bp.render(), 'preview.html != render()'
    vis06 = _load_mod('vis06_vis24', TESTS / 'test_VIS06.py')
    assert vis06.preview_problems(html_text, FIG / 'viz', vis06.preview_manifests()) == []
    # детекторы
    bad = copy.deepcopy(v)
    bad['aspect_non_d3']['static'] = 141
    assert viz.ratchet_problems(bad, baseline['violations']), 'превышение базы не поймано'
    bad2 = copy.deepcopy(v)
    bad2['foreign_color']['static'] = 41
    assert viz.ratchet_problems(bad2, baseline['violations']), 'превышение foreign_color не поймано'
    bad_rep = copy.deepcopy(report)
    bad_rep['fingerprint'] = '0' * 64
    assert bad_rep['fingerprint'] != viz.fingerprint_of(viz.load_manifests())


def test_vis186_registry_vis24_block_and_frozen():
    """VIS-186(d): реестр: 509 уникальных rx, блок VIS-24 (4 rx) перед VIS-18 (хвост [-1]=VIS-18, [-2]=VIS-21,
    [-3]=VIS-24, [-4]=VIS-23, [-5]=VIS-29, [-6]=VIS-30), literal == flatten(BLOCKS), FROZEN = 439 исторических
    и без VIS-24/VIS-21; ENV01E зелёный."""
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
    assert names[-3] == 'VIS-21' and len(reg.block_rx('VIS-21')) == 4
    assert names[-4] == 'VIS-24' and reg.block_rx('VIS-24') == (
        '^specs/VIS-24.*\\.md$', '^tests/test_VIS24.*\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-24.*\\.md$', '^reports/cycles/VIS-24.*\\.json$')
    assert names[-5] == 'VIS-23' and len(reg.block_rx('VIS-23')) == 4
    assert names[-6] == 'VIS-29' and len(reg.block_rx('VIS-29')) == 3
    assert names[-7] == 'VIS-30' and len(reg.block_rx('VIS-30')) == 13
    assert reg.block_problems(env01, 'VIS-24') == []
    base_src = _git_text(reg.BASELINE_COMMIT, 'tests/test_ENV01.py')
    dedup = list(dict.fromkeys(reg.allowed_rx_of(base_src)))
    assert len(dedup) == 439 == len(reg.flatten(reg.FROZEN)) and reg.flatten(reg.FROZEN) == dedup
    assert 'VIS-24' not in dict(reg.FROZEN)
    import test_ENV01 as env01mod
    env01mod.test_ENV01E_diff_within_whitelist()


# ---------------------------------------------------------------- VIS-186(e,f): границы и неослабление

ALLOWED_RX = [
    # MATH-01 (a421bbd7): легитимные пути задачи MATH-01 (README, HANDOFF, env, export.py; файлы = снимок a421bbd7)
    r'^README\.md$', r'^docs/HANDOFF\.md$', r'^practice-kit/kit/export\.py$',
    r'^env/css/app\.css$', r'^env/js/render\.js$', r'^env/presenter\.html$', r'^env/read\.html$',
    r'^specs/VIS-24.*\.md$',
    r'^tests/test_VIS24.*\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-24.*\.md$',
    r'^reports/cycles/VIS-24.*\.json$',
    r'^tests/allowlist_registry\.py$', r'^tests/test_ENV01\.py$', r'^tests/README\.md$',
    r'^tests/test_AI_core_untouched\.py$', r'^tests/test_VIS07\.py$', r'^tests/test_VIS08a\.py$',
    r'^tests/test_VIS09c\.py$', r'^tests/test_VIS09f\.py$', r'^tests/test_VIS16\.py$', r'^tests/test_VIS17\.py$', r'^tests/test_VIS18\.py$',
    r'^tests/test_VIS22\.py$', r'^tests/test_VIS23\.py$', r'^tests/test_VIS25\.py$', r'^tests/test_VIS26\.py$',
    r'^tests/test_VIS26_01\.py$', r'^tests/test_VIS26_03\.py$', r'^tests/test_VIS26_04\.py$',
    r'^tests/test_VIS26_05\.py$', r'^tests/test_VIS26_06\.py$', r'^tests/test_VIS26_16\.py$',
    r'^tests/test_VIS27\.py$', r'^tests/test_VIS29\.py$', r'^tests/test_VIS30\.py$',
    r'^1\. Дизайн и анализ экспериментов/02\.[^/]+/lecture\.ipynb$',
    r'^figures/l02/JNAjYPDtFpqr-(light|dark)\.svg$', r'^figures/l02/manifest\.json$',
    r'^figures/viz/preview\.html$', r'^reports/viz-figures\.json$',
    r'^tests/fixtures/viz-figures-baseline\.json$',
    r'^docs/decisions/0047-visual-language\.md$', r'^docs/decisions/0048-slide-rules\.md$',
    # VIS-21 (после VIS-24): чернила аннотаций l01/l08/l15/П3 — проверяются tests/test_VIS21.py
    r'^specs/VIS-21.*\.md$', r'^tests/test_VIS21.*\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-21.*\.md$', r'^reports/cycles/VIS-21.*\.json$',
    r'^1\. Дизайн и анализ экспериментов/(?:01|08|15|П3)\.[^/]+/(?:lecture|practice)\.ipynb$',
    r'^figures/(?:l01|l08|l15|p3)/',
    # VIS-26 (пакеты 1–7): спеки/тесты/отчёты VIS-26, ноутбук 07 и манифест l07; VIS-30/VIS-21: каскадные тесты и ADR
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
    r'^tests/(?:test_VIS09b|test_VIS09d|test_VIS09e|test_VIS11|test_VIS13|test_VIS19|test_VIS20|test_VIS28|test_ENV06|test_ENV40|test_ENV67|test_ENV31|test_ENV33|test_ENV57c)\.py$',
    # VIS-26, пакет 11: лекция 11 (marked-колода) и каскад ре-бейзлайнов
    r'^1\. Дизайн и анализ экспериментов/11\.[^/]+/lecture\.ipynb$', r'^figures/l11/manifest\.json$', r'^tests/test_VIS136\.py$',
    # VIS-26, пакет 17: лекция 17 (marked-колода) и каскад ре-бейзлайнов
    r'^1\. Дизайн и анализ экспериментов/17\.[^/]+/lecture\.ipynb$', r'^figures/l17/manifest\.json$',
    r'^specs/VIS-26-17\.md$', r'^tests/test_VIS26_17\.py$',
    r'^reports/(?:coder|tester|reviewer)-VIS-26-17\.md$', r'^reports/cycles/VIS-26-17-round-\d+\.json$',
    # GIF-01 (после VIS-24): возврат GIF-разметки в 01/02/04, перевыгонка l01/l02/l04
    r'^specs/GIF-01\.md$', r'^reports/(coder|tester|reviewer)-GIF-01\.md$',
    r'^reports/cycles/GIF-01-.*\.json$', r'^1\. Дизайн и анализ экспериментов/(?:01|04)\.[^/]+/lecture\.ipynb$',
    r'^figures/l0[14]/manifest\.json$',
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


def _changed_paths():
    changed = set()
    out = _git('diff', '--name-only', BASE) or b''
    changed.update(x for x in out.decode('utf-8').splitlines() if x)
    untracked = _git('ls-files', '--others', '--exclude-standard') or b''
    for x in untracked.decode('utf-8').splitlines():
        if x and not x.startswith(('research/', 'docs/design/voice-defense')):
            changed.add(x)
    return {p for p in changed if p not in ACCOUNTING_PATHS}


def test_vis186_boundaries_only_vis24_paths():
    """VIS-186(e): дифф VIS-24 ⊆ разрешённых путей; замороженные файлы byte-equal базе; ядро 03/07/12/15 и
    П1–П2 byte-equal; в ноутбуке 02 изменена только source-ячейка JNAjYPDtFpqr (sha VIS-24; outputs/
    execution_count/metadata не тронуты), прочие ячейки byte-equal; ADR 0047 — факт VIS-24 без ревизии;
    tests/README упоминает test_VIS24. Детекторы: путь вне whitelist → красный; мутант source → красный."""
    changed = _changed_paths()
    assert changed, 'дифф VIS-24 пуст'
    bad = [p for p in sorted(changed) if not any(re.match(rx, p) for rx in ALLOWED_RX)]
    assert bad == [], f'пути вне whitelist VIS-24: {bad}'
    # L01-03: env/css/app.css и env/js/render.js равны снимку L01-03; MATH-01 оставил read/presenter.
    L0103_ENV = ('env/css/app.css', 'env/js/render.js')
    MATH01_ENV = ('env/presenter.html', 'env/read.html')
    allowed_env = set(L0103_ENV) | set(MATH01_ENV)
    assert not (changed & (set(FROZEN_PATHS) - allowed_env)), \
        sorted(changed & (set(FROZEN_PATHS) - allowed_env))
    for rel in FROZEN_PATHS:
        snap_rev = L0103 if rel in L0103_ENV else ('a421bbd7' if rel in MATH01_ENV else BASE)
        assert (ROOT / rel).read_bytes() == _git_bytes(snap_rev, rel), rel
    core = [p for p in sorted(_git('ls-tree', '-r', '--name-only', BASE, '--',
                                   '1. Дизайн и анализ экспериментов').decode('utf-8').splitlines())
            if re.match(r'^1\. Дизайн и анализ экспериментов/(0[37]|12|15|П[12])\.', p) and p.endswith('.ipynb')]
    assert core, 'нет файлов ядра'
    for rel in core:

        if '/15.' in rel:
            # VIS-26 пакет 15: ядро 15 — только 8 меток и 17 новых slides-only md; source/gen027 не менялся
            h15 = json.loads((ROOT / rel).read_text(encoding='utf-8'))
            b15 = json.loads(_git_text(BASE, rel))
            assert len(h15['cells']) == len(b15['cells']) + 17
            assert sum(1 for c in h15['cells'] if (c.get('metadata') or {}).get('slideshow', {}).get('only') is True) == 17
            assert sum(1 for c in h15['cells'] if (c.get('metadata') or {}).get('slideshow', {}).get('slide_type') == 'slide') == 19
            assert any((c.get('metadata') or {}).get('id') == 'gen027' for c in h15['cells'])
            continue
        if '/07.' in rel or '/12.' in rel:
            continue   # VIS-26 пакет 7/12: 07/12 — ядро, state держит tests/test_VIS26_07.py / _12.py и слой PINNED_EDITS_VIS26
        assert (ROOT / rel).read_bytes() == _git_bytes(BASE, rel), rel
    # ноутбук 02: только source-ячейка JNAjYPDtFpqr (sha VIS-24), прочие ячейки byte-equal
    base_nb = json.loads(_git_text(BASE, NB02_REL))
    cur_nb = _nb()
    assert len(base_nb['cells']) == len(cur_nb['cells'])
    import test_AI_core_untouched as _ai_gif
    _gif02 = {rec['sha256'] for (k, _), rec in _ai_gif.PINNED_EDITS_GIF01['cells'].items() if k == '02'}
    changed_cells, gif_cells = [], []
    for b, h in zip(base_nb['cells'], cur_nb['cells']):
        if b != h:
            cid_h = h.get('id') or (h.get('metadata') or {}).get('id')
            diff = {k for k in set(b) | set(h) if b.get(k) != h.get(k)}
            assert diff == {'source'}, (cid_h, diff)
            if _sha_bytes(''.join(h['source']).encode('utf-8')) in _gif02:
                gif_cells.append(cid_h)   # GIF-01: c33/c99 вернулись к исходной GIF-разметке (ENV-46)
                continue
            changed_cells.append(cid_h)
            assert _sha_bytes(''.join(h['source']).encode('utf-8')) == VIS24_CELL_SHA
    assert sorted(gif_cells) == ['c33', 'c99'], gif_cells
    assert changed_cells == [VIS24_CELL_ID], changed_cells
    cell = next(c for c in cur_nb['cells']
                if (c.get('id') or (c.get('metadata') or {}).get('id')) == VIS24_CELL_ID)
    src = ''.join(cell['source'])
    assert 'figsize=(21.5, 6)' in src and 'figsize=(20, 6)' not in src
    assert 'bbox_to_anchor=(0.5, -0.52)' in src
    assert 'fontsize=0.9 * plt.rcParams[\'legend.fontsize\']' in src

    def allowed(p):
        return any(re.match(rx, p) for rx in ALLOWED_RX)
    assert not allowed('figures/l06/l06-design-plane-light.svg')
    assert not allowed('env/build.py')
    assert not allowed('figures/l02/c100-light.svg')
    assert allowed('figures/l02/JNAjYPDtFpqr-light.svg')
    mut = copy.deepcopy(cur_nb)
    c = next(c for c in mut['cells'] if (c.get('id') or (c.get('metadata') or {}).get('id')) == VIS24_CELL_ID)
    c['source'] = [''.join(c['source']).replace('figsize=(21.5, 6)', 'figsize=(20, 6)')]
    m = next(x for x in mut['cells'] if (x.get('id') or (x.get('metadata') or {}).get('id')) == VIS24_CELL_ID)
    assert _sha_bytes(''.join(m['source']).encode('utf-8')) != VIS24_CELL_SHA, 'мутант source VIS-24 не пойман'
    # ADR 0047: VIS-21 поднял ревизию до 24 (D4-аддендум); факт VIS-24 в аддендуме D3 сохранён
    adr = ADR47.read_text(encoding='utf-8')
    assert 'ревизия 34' in '\n'.join(adr.splitlines()[:5])
    assert 'VIS-24' in adr
    assert 'tests/test_VIS24.py' in _read('tests/README.md')


def test_vis186_no_weakening_vs_base():
    """VIS-186(f): VIS-1…183 не ослаблены: ни один test-файл не удалён; в изменённых test-файлах набор
    test-функций ⊇ базы e0466f4e; число test-функций корпуса не уменьшилось; детекторы VIS-17/VIS-22 живы."""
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
    t17mod = _load_mod('vis17_vis24', TESTS / 'test_VIS17.py')
    assert hasattr(t17mod, 'geometry_problems')
    t22 = (TESTS / 'test_VIS22.py').read_text(encoding='utf-8')
    assert 'VIS-181' in t22 and 'WANT_LEGENDS' in t22


def test_facts_placeholder_guard():
    """Служебная защита: константы фактов VIS-24 заполнены (не None) — тесты не «зеленеют» на заглушках."""
    import _facts
    assert NEW_FIG and all(isinstance(v, str) and len(v) == 64 for v in NEW_FIG.values())
    assert OLD_FIG and all(isinstance(v, str) and len(v) == 64 for v in OLD_FIG.values())
    assert REPORT_SHA and len(REPORT_SHA) == 64 and PREVIEW_SHA and len(PREVIEW_SHA) == 64
    assert REPORT_FP and len(REPORT_FP) == 64 and BASELINE_SHA and len(BASELINE_SHA) == 64
    assert VIS24_CELL_SHA and len(VIS24_CELL_SHA) == 64 and NB02_SHA and len(NB02_SHA) == 64
    assert _facts.report_fingerprint() == REPORT_FP


if __name__ == '__main__':
    raise SystemExit(pytest.main([__file__, '-q']))
