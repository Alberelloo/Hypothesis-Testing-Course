"""VIS-16 — глобальный минимальный кегль фигур (min(font-size) ≥ 13,0) и полная перевыгонка 24 занятий.

Спека `specs/VIS-16.md`. Инварианты: VIS-143 (кегль/манифесты/отчёт/превью), VIS-147 (hero/layout),
VIS-148 (границы/стражи), VIS-149 (плотные фигуры + снимки/раздел отчёта), VIS-150 (каскад allowlist/стражей).
Метрика `figure_min_fonts` — min `font-size` light-SVG (единицы viewBox), а не нормированный на viewBox кегль.
Машинно «читаемость» плотных фигур не проверяется — человеческая приёмка (снимки `site_out/vis16-shots/`).
"""
import ast
import copy
import difflib
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
COURSE = ROOT / '1. Дизайн и анализ экспериментов'
FIG = ROOT / 'figures'
TESTS = ROOT / 'tests'
ENV = ROOT / 'env'
REPORT_PATH = ROOT / 'reports' / 'viz-figures.json'
PREVIEW_HTML = FIG / 'viz' / 'preview.html'
ADR47 = ROOT / 'docs' / 'decisions' / '0047-visual-language.md'
ADR34 = ROOT / 'docs' / 'decisions' / '0034-lecture-environment.md'
BASE = 'd9d7f07'          # база границ и фактов VIS-16
END28 = '76423b4'         # VIS-28: закрытие тестов; env/js/render.js законно изменён VIS-28 (14e31fa), с тех пор заморожен
MATH01 = 'a421bbd7'       # MATH-01: render.js/read.html/presenter.html (и css) законно изменены после VIS-28; снимок сверки
L0103 = '__L0103__'       # L01-03: render.js и css — скролл в обёртке li-scroll; отдельный снимок сверки
PRE_F2 = '1ab6539'        # снимок перед VIS-09f f2 (исторические стражи)
VIS16_TOOL_SHA = __import__('_facts').tool_sha()   # VIS-18: из figures/build.py::TOOL_FILES + sha файлов
MIN_FONT = 13.0
SLUGS = [f'l{i:02d}' for i in range(1, 18)] + [f'p{i}' for i in range(1, 8)]
DENSE = [
    ('l06', 'l06-design-plane'),
    ('l10', 'l10-recursion-steps-1'), ('l10', 'l10-recursion-steps-2'), ('l10', 'l10-recursion-steps-3'),
    ('l16', 'b10d-estimate'), ('l16', 'l16-fisher-cloud'), ('l16', 'l16-fisher-pairs'),
    ('l16', 'l16-fisher-region'), ('l16', 'l16-fisher-region-0051'), ('l16', 'l16-fisher-swap'),
    ('l17', 'cell-021'), ('l17', 'cell-033'), ('l17', 'cell-035'), ('l17', 'cell-041'), ('l17', 'cell-046'),
]
HEAVY_CELL_IDS = {('l01', 'Gf7CoFW24qyR'): 2, ('l09', 'TwqqpRb125sI'): 1, ('l12', 'gen038'): 1,
                  ('p1', '6138f219'): 1, ('p3', 'cell-008'): 1}
REPORT_MD = ROOT / 'reports' / 'coder-VIS-16.md'


# ---------------------------------------------------------------- общие помощники

def _git(*args, cwd=ROOT):
    try:
        r = subprocess.run(['git', '-c', 'core.quotepath=off', *args], cwd=cwd,
                           capture_output=True, stdin=subprocess.DEVNULL)
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


def _git_text(rev, rel):
    out = _git('show', f'{rev}:{rel}')
    return out.decode('utf-8').replace('\r\n', '\n') if out is not None else None


def _git_bytes(rev, rel):
    return _git('show', f'{rev}:{rel}')


def _sha_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_env_build():
    return _load_module('env_build_vis16', ENV / 'build.py')


def _load_fig_build():
    return _load_module('fig_build_vis16', FIG / 'build.py')


def _built_env(built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    return built_site.out / 'env'


def _manifest(env_dir):
    return json.loads((env_dir / 'manifest.json').read_text(encoding='utf-8'))


def _lesson_data(env_dir, manifest):
    return {l['slug']: json.loads((env_dir / 'data' / f"{l['slug']}.json").read_text(encoding='utf-8'))
            for l in manifest['lessons']}


def _report():
    return json.loads(REPORT_PATH.read_text(encoding='utf-8'))


def _equal_base_bytes(rel, data):
    """VIS-148: байты текущего файла равны его байтам в базе границ (BASE)."""
    base = _git_bytes(BASE, rel)
    return base is not None and _sha_bytes(base) == _sha_bytes(data)


def _manifest_fresh_problems(m, build, lesson, path, req_sha):
    """VIS-143: свежесть манифеста — tool/notebook/requirements sha == текущим файлам/инструменту, cache_key,
    _manifest_ok; любой расхождение — проблема (для детекторов подмены полей)."""
    problems = []
    nb_sha, req, tool = build._env_hashes(lesson)
    if tool != VIS16_TOOL_SHA:
        problems.append(f'tool_sha {tool} != VIS16_TOOL_SHA')
    if m.get('tool_sha256') != tool:
        problems.append('tool_sha256 != _env_hashes')
    if req != req_sha or m.get('requirements_sha256') != req:
        problems.append('requirements_sha256 != sha256(requirements-tests.txt)')
    if m.get('notebook_sha256') != nb_sha:
        problems.append('notebook_sha256 != sha256(ноутбука)')
    key = build._cache_key(nb_sha, req, tool, m.get('docker_image_id') or '')
    if m.get('cache_key') != key:
        problems.append('cache_key не сходится с хешами')
    if not build._manifest_ok(path, key):
        problems.append('_manifest_ok false')
    return problems


def _slide_tokens():
    return json.loads((ROOT / 'design' / 'tokens.json').read_text(encoding='utf-8'))['slide']


# ---------------------------------------------------------------- кегль SVG

def _min_font_text(text):
    fonts = [float(x) for x in re.findall(r'font-size:\s*([0-9.]+)px', text)]
    fonts += [float(x) for x in re.findall(r'font-size="([0-9.]+)"', text)]
    return min(fonts) if fonts else None


def _max_ratio_text(text):
    m = re.search(r'viewBox="([^"]+)"', text)
    if not m:
        return None
    try:
        width = float(m.group(1).replace(',', ' ').split()[2])
    except (IndexError, ValueError):
        return None
    sizes = [float(x) for x in re.findall(r'font-size:\s*([0-9.]+)px', text)]
    sizes += [float(x) for x in re.findall(r'font-size="([0-9.]+)"', text)]
    if not sizes or width <= 0:
        return None
    return max(sizes) * 900.0 / width


def min_font_problems(svg_text):
    """VIS-143: минимальный font-size SVG ≥ 13,0 (единицы viewBox); None — текста нет (не проблема)."""
    mf = _min_font_text(svg_text)
    if mf is None:
        return []
    return [] if mf >= MIN_FONT else [f'min font-size {mf} < {MIN_FONT}']


def vis6_problems(svg_text):
    """VIS-6 сохранён: max font-size × 900 / viewBox_width ≥ 13."""
    ratio = _max_ratio_text(svg_text)
    if ratio is None:
        return []
    return [] if ratio >= MIN_FONT else [f'max ratio {ratio:.3f} < {MIN_FONT}']


# ---------------------------------------------------------------- VIS-143

def test_inv_vis143_manifest_counts_and_svg_min_fonts():
    """VIS-143: 24 манифеста — 212/206/6/23 (факт после VIS-26); min(font-size) ≥ 13,0 у всех 206 light+dark SVG и
    у всех 850 SVG interact-кадров/эталонов (где есть текст; 412 light+dark static после VIS-26); 6 PNG-записей — ровно 5 тяжёлых ячеек; VIS-6
    (max × 900 / viewBox ≥ 13) сохранён; plotly/PNG-кадры не измеряются."""
    manifests = {}
    for slug in SLUGS:
        p = FIG / slug / 'manifest.json'
        assert p.is_file(), f'нет манифеста {slug}'
        manifests[slug] = json.loads(p.read_text(encoding='utf-8'))
    static_total = sum(len(m.get('figures') or []) for m in manifests.values())
    svg_total = sum(1 for m in manifests.values() for f in m.get('figures') or [] if f.get('format') != 'png')
    png_total = sum(1 for m in manifests.values() for f in m.get('figures') or [] if f.get('format') == 'png')
    lessons_with = sum(1 for m in manifests.values() if m.get('figures'))
    assert static_total == 212, static_total
    assert svg_total == 206, svg_total
    assert png_total == 6, png_total
    assert lessons_with == 23, lessons_with
    problems = []
    checked_svg = 0
    png_cells = {}
    for slug, m in manifests.items():
        for f in m.get('figures') or []:
            if f.get('format') == 'png':
                png_cells[f.get('cell')] = png_cells.get(f.get('cell'), 0) + 1
                continue
            for side in ('light', 'dark'):
                name = f.get(side)
                assert name and name.lower().endswith('.svg'), (slug, f.get('cell'), side, name)
                path = FIG / slug / name
                assert path.is_file(), (slug, name)
                text = path.read_text(encoding='utf-8')
                checked_svg += 1
                problems += [f'{slug}/{name}: {p}' for p in min_font_problems(text)]
                problems += [f'{slug}/{name}: VIS-6 {p}' for p in vis6_problems(text)]
    assert checked_svg == 412, checked_svg
    assert problems == [], problems[:10]
    assert png_cells == {'Gf7CoFW24qyR': 2, 'TwqqpRb125sI': 1, 'gen038': 1, '6138f219': 1, 'cell-008': 1}, png_cells
    # interact SVG (850, включая __ref): если есть font-size — min ≥ 13,0
    interact_svg = sorted((FIG).glob('*/interact/**/*.svg'))
    assert len(interact_svg) == 850, len(interact_svg)
    iproblems = []
    for path in interact_svg:
        text = path.read_text(encoding='utf-8', errors='ignore')
        if _min_font_text(text) is not None:
            iproblems += [f'{path.relative_to(FIG).as_posix()}: {p}' for p in min_font_problems(text)]
    assert iproblems == [], iproblems[:10]


def test_inv_vis143_manifests_fresh_and_verify_clean():
    """VIS-143: tool_sha256 24 манифестов == _env_hashes == VIS16_TOOL_SHA; notebook_sha256/requirements_sha256/
    docker_image_id прежние (== базе); cache_key = _cache_key; _manifest_ok; _verify_lesson пуст для всех 24
    (без docker); детекторы подмены полей манифеста (tool_sha256/notebook_sha256/requirements_sha256/cache_key) —
    красные."""
    build = _load_fig_build()
    req_sha = _sha_bytes((TESTS / 'requirements-tests.txt').read_bytes())
    checked = 0
    for slug in SLUGS:
        p = FIG / slug / 'manifest.json'
        m = json.loads(p.read_text(encoding='utf-8'))
        lesson = build._find_lesson(slug)
        fresh = _manifest_fresh_problems(m, build, lesson, p, req_sha)
        assert fresh == [], (slug, fresh)
        probs = build._verify_lesson(slug, lesson, FIG / slug)
        assert probs == [], (slug, probs[:5])
        base_m = json.loads(_git_text(BASE, f'figures/{slug}/manifest.json'))
        assert m.get('requirements_sha256') == base_m.get('requirements_sha256'), slug
        assert m.get('docker_image_id') == base_m.get('docker_image_id'), slug
        if slug not in ('l01', 'l02', 'l16', 'l03', 'l04', 'l05', 'l06', 'l07', 'l09', 'l10', 'l12', 'l13', 'l14', 'l17',
                        'l08', 'l15', 'p3', 'l11'):
            # VIS-20: ноутбуки 02/16 переделаны; VIS-17: 06/10/17; VIS-26: 01 (пакет 1), 03 (пакет 3), 04 (пакет 4);
            # VIS-21: 08/15/П3 (чернила аннотаций; их состояние — tests/test_VIS21.py) —
            # notebook_sha256 сверяется с текущим файлом (_manifest_fresh_problems)
            assert m.get('notebook_sha256') == base_m.get('notebook_sha256'), slug
        checked += 1
    assert checked == 24, checked
    # детекторы: подмена поля манифеста — красный; STALE cache_key — _manifest_ok false
    p16 = FIG / 'l16' / 'manifest.json'
    m16 = json.loads(p16.read_text(encoding='utf-8'))
    lesson16 = build._find_lesson('l16')
    assert _manifest_fresh_problems(m16, build, lesson16, p16, req_sha) == []
    for field in ('tool_sha256', 'notebook_sha256', 'requirements_sha256', 'cache_key'):
        bad = dict(m16)
        bad[field] = '0' * 64
        assert _manifest_fresh_problems(bad, build, lesson16, p16, req_sha), f'подмена {field} не поймана'
    assert not build._manifest_ok(p16, '0' * 64), 'STALE cache_key не пойман'


def test_inv_vis143_built_data_min_fonts(built_site):
    """VIS-143: в данных сборки все числовые figure_min_fonts ≥ 13,0 (ровно 197), None — ровно 6 в 5 тяжёлых
    ячейках; report: kegel static/interact = 0; у всех 197 light-SVG VIS-6 (max ratio ≥ 13)."""
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    values, nones = [], {}
    for slug, data in datas.items():
        for cell in data.get('cells') or []:
            vals = cell.get('figure_min_fonts')
            if not isinstance(vals, list):
                continue
            for v in vals:
                if v is None:
                    key = (slug, cell.get('id'))
                    nones[key] = nones.get(key, 0) + 1
                else:
                    values.append((slug, cell.get('id'), v))
    assert len(values) == 206, len(values)
    assert sum(nones.values()) == 6, nones
    assert nones == HEAVY_CELL_IDS, nones
    bad = [(s, c, v) for s, c, v in values if not isinstance(v, (int, float)) or isinstance(v, bool) or v < MIN_FONT]
    assert bad == [], bad[:10]
    assert min(v for _s, _c, v in values) >= MIN_FONT
    report = _report()
    assert report['violations'].get('kegel') == {'static': 0, 'interact': 0}, report['violations'].get('kegel')
    for slug, info in (report.get('lessons') or {}).items():
        assert info.get('kegel_violations', 0) == 0, (slug, info.get('kegel_violations'))
    # VIS-6 по всем 197 light-SVG (независимо от отчёта)
    probs = []
    for slug, m in ((s, json.loads((FIG / s / 'manifest.json').read_text(encoding='utf-8'))) for s in SLUGS):
        for f in m.get('figures') or []:
            if f.get('format') == 'png':
                continue
            text = (FIG / slug / f['light']).read_text(encoding='utf-8')
            probs += [f'{slug}/{f["light"]}: {p}' for p in vis6_problems(text)]
    assert probs == [], probs[:10]


def _runner_mechanism_problems(runner_src):
    """VIS-143: в SETUP_TEMPLATE есть _svg_font_ratio21/_svg_min_font21/_enforce_min_font21; порог 13.0
    применяется к min и к ratio; фактор = max(13/min, 13/ratio)*1.002; лимит итераций 8."""
    problems = []
    tree = ast.parse(runner_src)
    tpl = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'SETUP_TEMPLATE'
                                                for t in node.targets):
            try:
                tpl = ast.literal_eval(node.value)
            except (ValueError, SyntaxError):
                problems.append('SETUP_TEMPLATE не литерал')
            break
    if not tpl:
        return problems + ['в figures/runner.py нет SETUP_TEMPLATE']
    for name in ('_svg_font_ratio21', '_svg_min_font21', '_enforce_min_font21'):
        if f'def {name}(' not in tpl:
            problems.append(f'в SETUP_TEMPLATE нет {name}')
    if '_MIN_FONT_PX21 = 13.0' not in tpl:
        problems.append('в SETUP_TEMPLATE нет порога _MIN_FONT_PX21 = 13.0')
    m = re.search(r'def _enforce_min_font21\(fig, lp\):(.*?)\ndef ', tpl, re.S)
    body = m.group(1) if m else ''
    for token in ('_svg_min_font21(lp)', '_svg_font_ratio21(lp)', 'min_raw >= _MIN_FONT_PX21 and ratio >= _MIN_FONT_PX21',
                  'max(_MIN_FONT_PX21 / min_raw, _MIN_FONT_PX21 / ratio) * 1.002', 'range(8)'):
        if token not in body:
            problems.append(f'в _enforce_min_font21 нет {token!r}')
    return problems


def test_inv_vis143_mechanism_and_detectors():
    """VIS-143: механизм в SETUP_TEMPLATE (min+ratio, порог 13.0); синтетика min_font_problems: 12.99 —
    нарушение, 13.0/13.026 — чисто; детекторы: пониженный порог в копии шаблона и font-size 12.99 в копии
    реального SVG — красные."""
    runner_src = (FIG / 'runner.py').read_text(encoding='utf-8')
    assert _runner_mechanism_problems(runner_src) == [], _runner_mechanism_problems(runner_src)
    svg = ('<svg viewBox="0 0 900 500"><text style="font-size: 12.99px">x</text></svg>')
    assert min_font_problems(svg), '12.99px не пойман'
    assert min_font_problems(svg.replace('12.99', '13.0')) == []
    assert min_font_problems(svg.replace('12.99', '13.026')) == []
    assert min_font_problems('<svg viewBox="0 0 900 500"/>') == []   # текста нет — не нарушение
    # мутант: понизить порог в копии шаблона
    mut = runner_src.replace('_MIN_FONT_PX21 = 13.0', '_MIN_FONT_PX21 = 12.0', 1)
    assert mut != runner_src and _runner_mechanism_problems(mut), 'понижение порога не поймано'
    # мутант «не масштабировать по min»: условие выхода без min и множитель без min
    mut_nomin = runner_src.replace('min_raw >= _MIN_FONT_PX21 and ratio >= _MIN_FONT_PX21',
                                   'ratio >= _MIN_FONT_PX21', 1)
    assert mut_nomin != runner_src and _runner_mechanism_problems(mut_nomin), 'снятие min-условия не поймано'
    mut_factor = runner_src.replace('max(_MIN_FONT_PX21 / min_raw, _MIN_FONT_PX21 / ratio) * 1.002',
                                    '_MIN_FONT_PX21 / ratio * 1.002', 1)
    assert mut_factor != runner_src and _runner_mechanism_problems(mut_factor), \
        'множитель без min-ветки не пойман'
    # мутант: подменить font-size в копии реального SVG
    real = (FIG / 'l16' / 'l16-fisher-pairs-light.svg').read_text(encoding='utf-8')
    assert min_font_problems(real) == []
    mutated = re.sub(r'font-size:\s*[0-9.]+px', 'font-size: 12.99px', real, count=1)
    assert mutated != real and min_font_problems(mutated), 'подмена font-size в реальном SVG не поймана'
    mutated2 = re.sub(r'font-size="[0-9.]+"', 'font-size="12.99"', real, count=1)
    if mutated2 != real:
        assert min_font_problems(mutated2), 'подмена font-size="…" не поймана'


def test_inv_vis143_report_and_preview_consistent(built_site):
    """VIS-143: fingerprint отчёта == пересчёту по 24 манифестам; totals 212/206/6/35/400/25/1262/23;
    preview.html == build_preview.render(); 7 занятий превью — 77 записей/74 SVG (VIS-26: l01 +3); l02 c18 и l16 gen048 ≥ 13,0 (файлы и данные)."""
    viz = _load_module('viz_figures_vis16', TESTS / 'test_VIZ_figures.py')
    report = _report()
    manifests = viz.load_manifests()
    # отчёт/fingerprint и preview — байт-в-байт базе; пакет 4 переименовал позиционные id фигур l04
    # (c7→c8, c49→c60, c75→c97; interact c15→c18, c35→c42, c72→c88) — сверяем через имена базы
    m26 = _load_module('vis26_master_for_16', TESTS / 'test_VIS26.py')
    assert m26._viz_fp(viz) == report['fingerprint']
    assert report['totals'] == {
        'lessons_with_figures': 23, 'static_figures': 212, 'static_svg': 206, 'static_png_heavy': 6,
        'interact_sets': 35, 'interact_frames_svg': 400, 'interact_ref_svg': 25, 'svg_files': 1262,
    }, report['totals']
    mod = _load_module('build_preview_vis16', FIG / 'viz' / 'build_preview.py')
    html_text = PREVIEW_HTML.read_text(encoding='utf-8')
    # VIS-26 пакет 4, круг 2 (уточнение №2): preview.html пересобран штатно; сверка строгая, без нормализации имён
    assert html_text == mod.render()
    vis06 = _load_module('vis06_vis16', TESTS / 'test_VIS06.py')
    pm = vis06.preview_manifests()
    assert list(pm) == ['l01', 'l02', 'l04', 'l05', 'l06', 'l07', 'l09']
    figures = sum(len(m.get('figures') or []) for m in pm.values())
    svg_figures = sum(1 for m in pm.values() for f in m.get('figures') or []
                      if Path(f['light']).suffix.lower() == '.svg')
    assert figures == 77 and svg_figures == 74, (figures, svg_figures)   # VIS-26: l01 +3 схемы
    # c18 и gen048: файлы ≥ 13,0 и данные figure_min_fonts ≥ 13,0
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    for slug, cell in (('l02', 'c18'), ('l16', 'gen048')):
        m = json.loads((FIG / slug / 'manifest.json').read_text(encoding='utf-8'))
        entry = next(f for f in m['figures'] if f['cell'] == cell)
        for side in ('light', 'dark'):
            text = (FIG / slug / entry[side]).read_text(encoding='utf-8')
            mf = _min_font_text(text)
            assert mf is not None and mf >= MIN_FONT, (slug, cell, side, mf)
        built_cell = next(c for c in datas[slug]['cells'] if c.get('id') == cell)
        fonts = built_cell.get('figure_min_fonts')
        assert isinstance(fonts, list) and fonts and all(v is not None and v >= MIN_FONT for v in fonts), \
            (slug, cell, fonts)


# ---------------------------------------------------------------- VIS-147

def _image_count(cell):
    figs = cell.get('figures')
    if figs is not None:
        return len([x for x in figs if x]) if isinstance(figs, list) else 1
    if cell.get('interact') or cell.get('interact_more'):
        return 1
    n = 0
    for o in cell.get('outputs') or []:
        if not isinstance(o, dict) or o.get('output_type') not in ('execute_result', 'display_data'):
            continue
        data = o.get('data') or {}
        if any(k in data for k in ('image/png', 'image/svg', 'image/svg+xml',
                                   'application/vnd.plotly.v1+json')):
            n += 1
    return n


def _recompute_layouts(data, build):
    """Пересчёт layout всех слайдов колоды из собранных данных (rule env/build.py::_deck_layout)."""
    cells = data.get('cells') or []
    by_i = {c['i']: c for c in cells}
    figures, interact = {}, {}
    for c in cells:
        cid = c.get('id')
        figs = c.get('figures')
        if figs is not None and cid:
            items = figs if isinstance(figs, list) else [figs]
            acts = c.get('figure_aspects')
            fnts = c.get('figure_min_fonts')
            asp = acts if isinstance(acts, list) else ([acts] if acts is not None else [])
            fnt = fnts if isinstance(fnts, list) else ([fnts] if fnts is not None else [])
            entries = []
            for k, item in enumerate(items):
                if not isinstance(item, dict):
                    continue
                e = dict(item)
                e['aspect'] = asp[k] if k < len(asp) else None
                e['min_font'] = fnt[k] if k < len(fnt) else None
                entries.append(e)
            figures[cid] = entries
        if isinstance(c.get('interact'), dict) and cid:
            interact[cid] = [c['interact']]
    limits = build._slide_limits()
    out = []
    for slide in (data.get('deck') or {}).get('slides') or []:
        inds = list(slide.get('cells') or [])
        md_idx = [i for i in inds if i in by_i and by_i[i].get('type') == 'markdown']
        fig_idx = [i for i in inds if i in by_i and build._cell_is_figure(by_i[i], figures, interact)]
        tc = sum(build._text_chars(by_i[i].get('source') or '') for i in md_idx)
        layout, _err = build._deck_layout(by_i, cells, fig_idx, md_idx, tc, limits, figures, interact)
        out.append({'n': slide.get('n'), 'layout': layout, 'figures': len(fig_idx), 'fig_idx': fig_idx,
                    'text_chars': tc})
    return out


def _layout_problems(datas, build, tokens):
    """Проверка «layout == пересчёту» и условий hero по собранным данным."""
    problems = []
    for slug, data in datas.items():
        rec = _recompute_layouts(data, build)
        slides = (data.get('deck') or {}).get('slides') or []
        if len(rec) != len(slides):
            problems.append(f'{slug}: число пересчитанных слайдов {len(rec)} != {len(slides)}')
        for s, r in zip(slides, rec):
            if s.get('layout') != r['layout']:
                problems.append(f'{slug}[{s.get("n")}]: layout {s.get("layout")!r} != пересчёту {r["layout"]!r}')
            if s.get('text_chars') != r['text_chars']:
                problems.append(f'{slug}[{s.get("n")}]: text_chars {s.get("text_chars")} != {r["text_chars"]}')
            if s.get('figures') != r['figures']:
                problems.append(f'{slug}[{s.get("n")}]: figures {s.get("figures")} != {r["figures"]}')
            if r['layout'] == 'hero':
                cells = data.get('cells') or []
                by_i = {c['i']: c for c in cells}
                cell = by_i.get(r['fig_idx'][0]) if r['fig_idx'] else None
                if cell is None:
                    problems.append(f'{slug}[{s.get("n")}]: hero без фигурной ячейки')
                    continue
                asp = (cell.get('figure_aspects') or [None])[0]
                mf = (cell.get('figure_min_fonts') or [None])[0]
                slot = min(tokens['canvas']['w'] - 2 * tokens['canvas']['pad'],
                           build.SLIDE_HERO_HEIGHT_FRAC * build.SLIDE_HERO_BODY_H * asp) if asp else 0
                if mf is not None and mf < MIN_FONT:
                    problems.append(f'{slug}[{s.get("n")}]: hero min_font {mf} < {MIN_FONT}')
                if mf is not None and mf * slot / build.SLIDE_FIG_VB < tokens['font']['min']:
                    problems.append(f'{slug}[{s.get("n")}]: hero min_font*slot/900 < N')
                if not isinstance(asp, (int, float)) or asp <= tokens['hero']['min_aspect']:
                    problems.append(f'{slug}[{s.get("n")}]: hero aspect {asp} <= min')
                if _image_count(cell) != 1 or r['figures'] != 1:
                    problems.append(f'{slug}[{s.get("n")}]: hero не 1 фигура/1 изображение')
                if (s.get('text_chars') or 0) > tokens['hero']['max_text_chars']:
                    problems.append(f'{slug}[{s.get("n")}]: hero text_chars > limit')
    return problems


def _hero_list(datas, build):
    out = []
    for slug, data in datas.items():
        rec = _recompute_layouts(data, build)
        cells = {c['i']: c for c in data.get('cells') or []}
        slides = (data.get('deck') or {}).get('slides') or []
        for s, r in zip(slides, rec):
            if s.get('layout') == 'hero':
                cid = cells[r['fig_idx'][0]].get('id') if r['fig_idx'] else None
                out.append((slug, s.get('n'), cid))
    return out


def test_inv_vis147_layouts_heroes_and_fact(built_site):
    """VIS-147 (VIS-19/22/26): чтение 512, колода 509, l02 28, l16 18, l03 40, l04 23, l05 26, l06 27; пересчёт _deck_layout по 24
    колодам даёт {'title':161,'columns':32,'text':297,'hero':19}; герои — 3 у l01 (VIS-26), 8 у l02, 5 у l03
    (VIS-26, пакет 3: 7 gen012, 16 gen029, 23 gen039, 29 gen054, 33 gen059), 1 у l05 (l05[18] b14-plot), 2 у l16 (gen048, b10d-funnel);
    (VIS-22: aspect 2,7015 после выноса легенды, tc 277 ≤ 280); прочие text; l08[18], l02[13], l02[14/17/18] — text;
    ячейки/text_chars не изменились (пересчёт совпадает)."""
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    build = _load_env_build()
    tokens = _slide_tokens()
    assert sum(l['slides'] for l in manifest['lessons']) == 512
    assert sum(l['deck_slides'] for l in manifest['lessons']) == 515
    by_slug = {l['slug']: l for l in manifest['lessons']}
    assert by_slug['l02']['deck_slides'] == 28 and by_slug['l16']['deck_slides'] == 18
    assert by_slug['l03']['deck_slides'] == 40 and by_slug['l04']['deck_slides'] == 23
    assert by_slug['l05']['deck_slides'] == 20 + 6 and by_slug['l06']['deck_slides'] == 27
    assert by_slug['l07']['deck_slides'] == 21
    assert by_slug['l09']['deck_slides'] == 11
    assert by_slug['l10']['deck_slides'] == 16
    assert by_slug['l12']['deck_slides'] == 14
    assert by_slug['l13']['deck_slides'] == 19
    assert by_slug['l14']['deck_slides'] == 19
    assert sum(len((d.get('deck') or {}).get('slides') or []) for d in datas.values()) == 515
    assert _layout_problems(datas, build, tokens) == [], _layout_problems(datas, build, tokens)[:10]
    layouts = {}
    for s in (s for d in datas.values() for s in (d.get('deck') or {}).get('slides') or []):
        layouts[s.get('layout')] = layouts.get(s.get('layout'), 0) + 1
    assert layouts == {'title': 112, 'columns': 2, 'text': 382, 'hero': 19}, layouts
    assert sum(layouts.values()) == 515
    heroes = _hero_list(datas, build)
    assert heroes == [('l01', 9, 'sMhHp7OSHyG4'), ('l01', 11, 'c60'), ('l01', 15, 'vis26-01-fig-tboot'), ('l02', 1, 'vis25-02-fig-ab'), ('l02', 2, 'vis25-02-fig-universes'),
                      ('l02', 3, 'vis25-02-fig-pyramid'), ('l02', 4, 'vis25-02-fig-randomization'),
                      ('l02', 8, 'c15'), ('l02', 9, 'c18'), ('l02', 14, '2GdBVwDU2DAP'), ('l02', 24, 'c100'),
                      ('l03', 7, 'gen012'), ('l03', 16, 'gen029'), ('l03', 23, 'gen039'), ('l03', 29, 'gen054'),
                      ('l03', 33, 'gen059'), ('l05', 18, 'b14-plot'), ('l16', 10, 'gen048'), ('l16', 15, 'b10d-funnel')], heroes
    # явно названные text-слайды (VIS-22: c100 переехал в hero)
    for slug, n in (('l02', 13), ('l01', 3), ('l02', 17), ('l02', 18), ('l02', 20), ('l02', 21)):
        s = datas[slug]['deck']['slides'][n]
        assert s.get('layout') == 'text', (slug, n, s.get('layout'))
    for slug, n in (('l02', 1), ('l02', 8), ('l02', 24), ('l16', 15)):
        assert datas[slug]['deck']['slides'][n].get('layout') == 'hero', (slug, n)
    # l02[20] c100 — hero (VIS-22): aspect 2,7015 > 2,4697 (порог кегля 13,026), tc 277 ≤ 280, кегль в слоте ≥ N
    for slug, n, cid in (('l02', 24, 'c100'),):
        cells = {c['i']: c for c in datas[slug]['cells']}
        rec = _recompute_layouts(datas[slug], build)
        fig_i = rec[n]['fig_idx'][0]
        cell = cells[fig_i]
        assert cell.get('id') == cid, (slug, n, cell.get('id'))
        asp = (cell.get('figure_aspects') or [None])[0]
        mf = (cell.get('figure_min_fonts') or [None])[0]
        slot = min(tokens['canvas']['w'] - 2 * tokens['canvas']['pad'],
                   build.SLIDE_HERO_HEIGHT_FRAC * build.SLIDE_HERO_BODY_H * asp)
        assert mf is not None and mf >= MIN_FONT and mf * slot / build.SLIDE_FIG_VB >= tokens['font']['min'], \
            (slug, n, cid, mf, asp, slot)
        assert (datas[slug]['deck']['slides'][n].get('text_chars') or 0) <= tokens['hero']['max_text_chars']
    # l01[3] (`nXpHz8_18cXK`): text при фактическом кегле/слоте; факты — из данных, не литерал
    # (l08 после пакета 08 — marked-колода без фигур; факт l08[18] исторический)
    l01 = datas['l01']
    cells01 = {c['i']: c for c in l01['cells']}
    s3 = l01['deck']['slides'][3]
    rec01 = _recompute_layouts(l01, build)
    fig3 = cells01[rec01[3]['fig_idx'][0]]
    asp3 = (fig3.get('figure_aspects') or [None])[0]
    mf3 = (fig3.get('figure_min_fonts') or [None])[0]
    slot3 = min(tokens['canvas']['w'] - 2 * tokens['canvas']['pad'],
                build.SLIDE_HERO_HEIGHT_FRAC * build.SLIDE_HERO_BODY_H * asp3)
    assert mf3 is not None and mf3 >= MIN_FONT, mf3
    assert mf3 * slot3 / build.SLIDE_FIG_VB < tokens['font']['min'], (mf3, slot3)
    assert mf3 * (tokens['canvas']['w'] - 2 * tokens['canvas']['pad']) / build.SLIDE_FIG_VB >= tokens['font']['min']
    # text_chars/ячейки 02 и 16: пересчёт из source совпадает (не изменились); ячейки слайдов совпадают
    # с пересборкой из сырых ноутбуков (ноутбуки и env/build.py байт-равны базе — VIS-148)
    fig_build = _load_fig_build()
    for slug in ('l02', 'l16', 'l03'):
        data = datas[slug]
        by_i = {c['i']: c for c in data['cells']}
        for s in data['deck']['slides']:
            md = [i for i in s['cells'] if by_i[i].get('type') == 'markdown']
            tc = sum(build._text_chars(by_i[i].get('source') or '') for i in md)
            assert s['text_chars'] == tc, (slug, s['n'])
        folder = fig_build._find_lesson(slug)
        nb = json.loads(fig_build._nb_path(folder).read_text(encoding='utf-8'))
        lesson = types.SimpleNamespace(id=slug, slug=slug, notebook=fig_build._nb_path(folder), folder=folder)
        fresh = build.build_lesson_data(nb, lesson, practice_info=None)
        assert [s['cells'] for s in fresh['deck']['slides']] == [s['cells'] for s in data['deck']['slides']], slug
        assert [c.get('source') for c in fresh['cells']] == [c.get('source') for c in data['cells']], slug


def test_inv_vis147_detectors_hero_mutants(built_site):
    """VIS-147, детекторы: понизить min_font героя до 12,0 / сузить aspect до 1,1 ⇒ пересчёт даёт text;
    подмена layout на hero у l02[6]/l08[18] ⇒ проверка красная; удаление min_font у героя (None) не делает
    его не-героем (правило прежнее)."""
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    build = _load_env_build()
    tokens = _slide_tokens()
    assert _layout_problems(datas, build, tokens) == []

    def hero_cell(d, slug, n):
        cells = {c['i']: c for c in d[slug]['cells']}
        rec = _recompute_layouts(d[slug], build)
        return cells[rec[n]['fig_idx'][0]]

    # 1) min_font героя 9,8 (ниже порога 9,87 для 02-7, слот 1824) → text
    d1 = copy.deepcopy(datas)
    c = hero_cell(d1, 'l02', 8)
    c['figure_min_fonts'] = [9.8]
    r = _recompute_layouts(d1['l02'], build)[8]
    assert r['layout'] == 'text', r
    # 2) aspect героя 1,1 → text
    d2 = copy.deepcopy(datas)
    c = hero_cell(d2, 'l16', 10)
    c['figure_aspects'] = [1.1]
    r = _recompute_layouts(d2['l16'], build)[10]
    assert r['layout'] == 'text', r
    # 3) подмена layout на hero у l02[13] (text) и l08[18] — проверка красная (VIS-22: l02[20] c100 — уже hero)
    d3 = copy.deepcopy(datas)
    d3['l02']['deck']['slides'][13]['layout'] = 'hero'
    assert _layout_problems(d3, build, tokens), 'подмена layout l02[13] → hero не поймана'
    d4 = copy.deepcopy(datas)
    d4['l01']['deck']['slides'][3]['layout'] = 'hero'
    assert _layout_problems(d4, build, tokens), 'подмена layout l01[3] → hero не поймана'
    # 3б) снятие hero у реального героя (layout text) — пересчёт даёт hero, проверка красная
    d6 = copy.deepcopy(datas)
    d6['l02']['deck']['slides'][8]['layout'] = 'text'
    assert _layout_problems(d6, build, tokens), 'снятие hero у l02[8] не поймано'
    # 4) min_font None у героя — герой остаётся (правило прежнее)
    d5 = copy.deepcopy(datas)
    c = hero_cell(d5, 'l02', 8)
    c['figure_min_fonts'] = [None]
    r = _recompute_layouts(d5['l02'], build)[8]
    assert r['layout'] == 'hero', r


# ---------------------------------------------------------------- VIS-148

VIS16_ALLOWED_RX = [
    # VIS-30 (specs/VIS-30.md §10.3): slides-only слой; пути белого списка VIS-30
    r'^specs/VIS-30\.md$', r'^env/build\.py$', r'^env/js/deck\.js$',
    r'^1\. Дизайн и анализ экспериментов/(?:01|02|03|04|05|06|07|09|16)\.[^/]+/lecture\.ipynb$',
    r'^figures/l(?:01|02|03|04|05|06|07|09|16)/manifest\.json$',
    r'^docs/decisions/0049-slides-only-layer\.md$',
    r'^tests/(?:test_VIS30|test_VIS25|test_VIS26|test_VIS26_01|test_VIS26_16|test_VIS26_03|test_VIS26_04|test_VIS26_05|test_VIS26_06|test_AI_core_untouched|test_VIS09c|test_VIS09f|test_VIS20|test_VIS27|test_VIS11|test_VIS13|test_VIS16|test_VIS17|test_VIS18|test_VIS19|test_VIS22|test_VIS08a|test_ENV01|test_ENV06|test_ENV40|test_ENV67|allowlist_registry|_facts)\.py$',
    r'^tests/README\.md$', r'^tests/viz-figures-config\.json$',
    r'^docs/design/course-presentation\.(?:docx|md|pdf)$',   # чужая правка параллельного трека дизайна (не VIS-30)
    r'^reports/(?:coder|tester|reviewer)-VIS-30\.md$', r'^reports/cycles/VIS-30-.*\.json$',
    r'^specs/VIS-16\.md$',
    r'^figures/runner\.py$',
    r'^figures/(?:l\d{2}|p\d)/',
    r'^figures/viz/preview\.html$',
    r'^reports/viz-figures\.json$',
    r'^docs/decisions/0047-visual-language\.md$',
    r'^docs/decisions/0034-lecture-environment\.md$',
    r'^docs/decisions/0048-slide-rules\.md$', r'^tests/test_AI_core_untouched\.py$',
    r'^tests/test_VIS16\.py$',
    r'^tests/test_ENV01\.py$',
    r'^tests/test_VIS01\.py$',
    r'^tests/test_VIS09a\.py$',
    r'^tests/test_VIS09b\.py$',
    r'^tests/test_VIS11\.py$',
    # VIS-25: каскад ре-бейзлайнов и новые пути задачи
    r'^tests/test_VIS13\.py$', r'^tests/test_VIS17\.py$', r'^tests/test_VIS19\.py$', r'^tests/test_VIS20\.py$',
    r'^tests/test_VIS135\.py$', r'^tests/test_VIS136\.py$',
    r'^tests/test_VIS22\.py$', r'^tests/test_VIS25\.py$', r'^tests/allowlist_registry\.py$',
    r'^tests/test_VIS18\.py$', r'^tests/test_VIS09d\.py$', r'^specs/VIS-25\.md$', r'^figures/l02/',
    r'^reports/viz-figures\.json$', r'^1\. Дизайн и анализ экспериментов/02\.[^/]+/lecture\.ipynb$',
    r'^reports/(?:coder|tester|reviewer)-VIS-25\.md$', r'^reports/cycles/VIS-25-.*\.json$',
    r'^tests/test_VIS07\.py$',
    r'^tests/test_VIS08a\.py$',
    r'^tests/test_VIS09c\.py$',
    r'^tests/test_VIS09e\.py$',
    r'^tests/test_VIS09f\.py$',
    r'^tests/test_VIS15\.py$',
    r'^tests/test_ENV58\.py$',
    r'^tests/test_ENV29c\.py$',
    r'^tests/fixtures/viz-figures-(?:pilot-)?baseline\.json$',
    r'^tests/README\.md$',
    r'^reports/(?:coder|tester|reviewer)-VIS-16\.md$',
    r'^reports/cycles/VIS-16-.*\.json$',
    r'^IMPROVEMENT-BACKLOG\.md$',
    r'^docs/PROGRESS\.md$',
    # VIS-26 (пакеты 1–6): ноутбуки 01/03/04/05/06, манифесты l01/l03/l04/l05/l06, тесты/отчёты/спеки VIS-26
    r'^1\. Дизайн и анализ экспериментов/(?:01|03|04|05|06|07|09|10|12|13|14)\.[^/]+/lecture\.ipynb$',
    r'^tests/test_VIS26(?:_01|_16|_03|_04|_05|_06|_07|_09|_10|_12|_13|_14)?\.py$',
    r'^specs/VIS-26(?:-16|-03|-04|-05|-06|-07|-09|-10|-12|-13|-14)?\.md$',
    r'^reports/(?:coder|tester|reviewer)-VIS-26(?:-16|-03|-04|-05|-06|-07|-09|-10|-12|-13|-14)?\.md$',
    # VIS-26, пакет 17: лекция 17 (marked-колода), спека, тест, отчёты, циклы
    r'^1\. Дизайн и анализ экспериментов/17\.[^/]+/lecture\.ipynb$',
    r'^specs/VIS-26-17\.md$', r'^tests/test_VIS26_17\.py$',
    r'^reports/(?:coder|tester|reviewer)-VIS-26-17\.md$', r'^reports/cycles/VIS-26-17-round-\d+\.json$',
    r'^reports/cycles/VIS-26(?:-16|-03|-04|-05|-06|-07|-09|-10|-12|-13|-14)?-.*\.json$',
    r'^tests/test_B04\.py$', r'^tests/test_Q11\.py$',
    r'^tests/test_VIS27\.py$', r'^tests/test_VIS28\.py$', r'^tests/test_V15\.py$',
    # VIS-24: χ²-фигура 02 JNAjYPDtFpqr (figsize/легенды/кегли) и каскад ре-бейзлайнов
    r'^specs/VIS-24\.md$', r'^tests/test_VIS24\.py$', r'^tests/test_VIS23\.py$', r'^tests/test_VIS29\.py$',
    r'^reports/(?:coder|tester|reviewer)-VIS-24\.md$', r'^reports/cycles/VIS-24-.*\.json$',
    # VIS-21: чернила аннотаций l01/l08/l15/П3 (source-ячейки, фигуры, каскад ре-бейзлайнов)
    r'^specs/VIS-21.*\.md$', r'^tests/test_VIS21.*\.py$',
    r'^reports/(?:coder|tester|reviewer)-VIS-21.*\.md$', r'^reports/cycles/VIS-21.*\.json$',
    r'^1\. Дизайн и анализ экспериментов/(?:08|15|П3)\.[^/]+/(?:lecture|practice)\.ipynb$',
    # VIS-26, пакет 9: ре-бейзлайн каскада (09 marked)
    r'^tests/(?:test_ENV31|test_ENV33|test_ENV57c|test_VIS09d|test_VIS30|test_VIS29|test_VIS21|test_VIS23|test_VIS24)\.py$',
    # VIS-26, пакет 15: спека и тест пакета
    r'^specs/VIS-26-15\.md$', r'^tests/test_VIS26_15\.py$',
    # VIS-26, пакет 08: спека, тест, отчёты и циклы пакета
    r'^specs/VIS-26-08\.md$', r'^tests/test_VIS26_08\.py$',
    r'^reports/(?:coder|tester|reviewer)-VIS-26-08\.md$', r'^reports/cycles/VIS-26-08-round-\d+\.json$',
    # VIS-26, пакет 11: лекция 11 (marked-колода) и каскад ре-бейзлайнов
    r'^1\. Дизайн и анализ экспериментов/11\.[^/]+/lecture\.ipynb$', r'^figures/l11/',
    r'^specs/VIS-26-11\.md$', r'^tests/test_VIS26_11\.py$', r'^tests/test_VIS136\.py$',
    r'^reports/(?:coder|tester|reviewer)-VIS-26-11\.md$', r'^reports/cycles/VIS-26-11-round-\d+\.json$',
]
GUARD_ALLOWED = {
    'tests/test_ENV01.py': {'var:ALLOWED_RX', 'fn:test_ENV4_notes_skip_have_no_source',   # VIS-30: skip+slides_only не в чтении
                            # voice-defense (интеграция): узкое исключение research/voice-agent/** в ENV01E (ALLOWED_RX/реестр не тронуты)
                            'fn:test_ENV01E_diff_within_whitelist',
                            # MATH-01: 2 теста формул/ссылок «Лектория» (не ослабляют прежние)
                            'fn:test_ENV01_math_inline_display_dollars', 'fn:test_ENV01_home_link_to_index'},
    'tests/test_VIS01.py': {'fn:test_inv_4_vis22_adr_is_accepted_with_decisions', 'doc:module'},
    'tests/test_VIS09a.py': {'fn:vis25_adr_problems', 'fn:test_vis25_spec_consistent_with_adr0047_d6'},
    'tests/test_VIS09b.py': {'fn:test_vis30_hero_conditions_on_built_data', 'fn:_vis73_static_problems',
                             'fn:_vis11_rebase_line', 'var:READING_SLIDES',
                             # VIS-19: шкала/pad/17 переменных/KaTeX = body/ellipsis .deck-block/ревизия 12
                             'var:SLIDE_VAR_MAP', 'var:_FONT_FACTS_JS', 'fn:_canvas_problems',
                             'fn:_font_problems', 'fn:_overflow_problems',
                             'fn:_hero_slot_w', 'fn:test_vis28_29_browser_font_scale_and_overflow_indicator',
                             'fn:test_vis28_detector_literal_and_below_min_and_n_read_from_tokens',
                             'fn:test_vis28_browser_visible_text_mutant_and_hidden_mutant',
                             'fn:test_vis30_synthetic_layout_rules',
                             'fn:test_vis29_layouts_are_computed_on_build',   # VIS-26: l01 тоже marked (пакет 1); l07 — пакет 7
                             'fn:_deck_cell_problems',   # VIS-30: slides-only (role=skip + slides_only=True) видна колоде; VIS-26 пакет 7
                             'fn:test_vis30_detector_mutant_hero_caught',
                             'fn:test_vis30_detector_hero_svg_font_below_n_is_caught'},
    'tests/test_VIS11.py': {
        'var:REBASE_REPLACEMENTS', 'var:_CSS_PX_SECTIONS', 'fn:vis84_problems',
        'fn:test_vis84_adr0034_deck_section_and_revision4', 'fn:vis85_problems',
        'fn:test_vis85_adr0047_d8_section_and_revision9', 'fn:vis86_problems',
        'fn:test_vis86_d8_consistent_with_tokens_and_code', 'fn:vis87_problems',
        'fn:test_vis87_pins_rebased_not_weakened', 'fn:test_vis84_detectors_mutants_are_caught',
        'fn:test_vis85_detectors_mutants_are_caught', 'fn:test_vis86_detectors_mutants_are_caught',
        'fn:test_vis87_detectors_weakening_is_caught'},
    'tests/test_VIS07.py': {'var:VIOLATION_LIMITS', 'fn:test_inv_vis67_report_baselines_preview_consistent',
                            # VIS-26, пакет 6 (specs/VIS-26-06.md §7.6): узкая правка VIS-19 для 06 — слой VIS-26
                            'fn:vis19_problems', 'doc:module'},
    'tests/test_VIS08a.py': {'var:TOOL_SHA', 'fn:test_inv_vis95_manifests_fresh_and_tool_sha',
                             'fn:test_inv_vis93_base64_moved_to_assets',
                             'fn:test_inv_vis96_report_baselines_preview',
                             'fn:test_inv_vis96_rebaselines_exact_not_weakened',
                             # VIS-20: VIS-97 допуск VIS20-sha, VIS-99 53/36 + новые 02/16-ячейки
                             'fn:_vis99_slideshow_problems',
                             'fn:test_inv_vis97_core_layer_and_sources',
                             'fn:test_inv_vis99_detector_changed_slideshow_caught',
                             'fn:test_inv_vis99_slideshow_unchanged',
                             # VIS-26: l01 тоже marked (пакет 1) — VIS-89 (c46→c58) и VIS-97/VIS-99 переякорены на факт
                             'fn:vis89_problems', 'fn:test_inv_vis89_detector_unconverted_or_touched_cell_caught',
                            # GIF-01: VIS-92 переписан на возврат GIF-разметки (детекторы/числа/сборка) — узкие узлы
                            'doc:module', 'fn:_md_number_text', 'fn:vis92_gif_ref_problems', 'var:GIF_STEMS',
                            'var:GIF_OUTPUT_NUMBERS', 'var:GIF_MEDIA', 'fn:gif_media_pairs_problems',
                            'fn:test_inv_gif012_media_pairs_in_built_env_data',
                            'fn:test_inv_vis92_gifs_replaced_by_theme_frame_pairs',
                            'fn:test_inv_vis92_output_numbers_from_old_alt_confirmed',
                            'fn:test_inv_vis92_detector_left_gif_img_caught', 'var:RESULT_MD'},
    'tests/test_VIS09c.py': {'var:TOOL_SHA', 'var:C100_LIGHT', 'var:C100_DARK', 'var:GEN026_LIGHT',
                             'fn:test_inv_80_detector_ai_core_layer_non_additive_red',
                             # VIS-26: VIS-77/VIS-82 (l01 marked, l16 38 меток) переякорены на факт
                             'fn:_vis77_problems', 'fn:test_inv_77_detector_mutants_marked_draft_schema_caught',
                             'var:GEN026_DARK', 'fn:test_inv_vis82_hero_requires_svg_font_at_least_n',
                             'fn:test_inv_vis79_figures_rebuilt_bytes_unchanged',
                             'fn:_hero_slot_w', 'fn:test_inv_82_detector_hero_low_svg_font_caught',
                             # VIS-20: счётчики 512/502/22-16/53-36, герой l16[15]
                             'var:READING_SLIDES', 'var:PILOT_READING', 'var:PILOT_DECK',
                             'var:DECK_SLIDES_TOTAL', 'var:REPORT_TOTALS',
                             'fn:test_inv_vis78_marked_deck_only_marked_and_layout',
                             'fn:test_inv_vis80_ai_core_layer',
                             # VIS-26 (пакет 3, лекция 03, ядро): VIS-33 допускает состояние VIS-26 только для 03
                             'fn:_core_bytes_problems', 'fn:test_inv_vis33_adr_core_untouched',
                             # VIS-30: чтение игнорирует only-ячейки (slides-only слой) — VIS-32/83/80 пере-бейзлайнены
                             'fn:_strip_slideshow', 'fn:_vis32_reading_problems', 'fn:_vis83_reading_problems',
                             'fn:test_inv_32_detector_reading_change_and_skip_caught',
                             'fn:test_inv_vis32_markup_does_not_change_reading',
                             'fn:test_inv_vis83_corpus_reading_independent_of_labels',
                             'var:VIS26_07_BASE', 'var:VIS26_12_BASE'},   # VIS-26, пакет 7/12: 07/12 — ядро, VIS33 сверяется с состоянием до VIS-26
    'tests/test_VIS09e.py': {'var:_VIS09C_ALLOWED_FNS', 'var:_VIS09D_F2_ALLOWED', 'var:_VIS09D_F2_SHRUNK_OK',
                             # VIS-26: интеграционная проба снятия дубля на l01[1] новой marked-колоды
                             'fn:test_inv_vis123_browser_strip_behaviour_and_no_false_positive',
                             'var:_VIS09B_ALLOWED_FNS', 'fn:_env01_guard_problems',
                             # VIS-20: счётчики 512/502/22-16, PRESERVED_LEADS/EXPECTED_WITH_TEXT, with_vis20
                             'var:READING_SLIDES', 'var:PILOT_DECK', 'var:DECK_SLIDES_TOTAL',
                             'var:PRESERVED_LEADS', 'var:EXPECTED_WITH_TEXT', 'var:_VIS09D_F2_TITLES',
                             'fn:test_inv_127_guards_not_weakened',   # VIS-26 (пакет 2): якорь 16 VIS26_16_NB_SHA
                             'fn:_vis09d_guard_problems',
                             'fn:test_inv_123_titles_and_sources_unchanged',
                             'fn:test_inv_vis123_browser_detector_no_strip_mutant_caught',
                             'fn:test_inv_vis123_browser_no_repeated_title',
                             'fn:test_inv_vis125_browser_figures_side_by_side',
                             'var:EXPECTED_GRID',
                             'fn:test_inv_127_guards_not_weakened',
                             'fn:_vis124_css_problems', 'fn:_vis124_js_problems',
                             'fn:test_inv_vis124_structure_and_detectors',
                             'fn:_overflow_bounds_problems', 'fn:test_inv_124_browser_overflow_bounds',
                             'fn:test_inv_vis124_browser_detector_cap_removed_caught',
                             'fn:_vis125_js_problems', 'fn:_vis125_css_problems',
                             'fn:test_inv_vis125_structure_data_and_detectors',
                             'fn:test_inv_vis126_text_chars_without_url',
                             'fn:test_inv_vis126_detectors_links_and_hero_caught'},
    'tests/test_VIS09f.py': {
        'var:VIS09C_ALLOWED_FNS', 'var:VIS09B_ALLOWED_FNS', 'var:VIS09D_F2_ALLOWED', 'var:VIS09D_F2_SHRUNK_OK',
        'var:PROTECTED_VIS09C_FNS', 'var:PROTECTED_VIS09C_VARS', 'var:_SLIDE_FACTS_JS',
        'var:VIS13_REBASELINE_FNS',
        'var:KATEX_RULE', 'var:OLD_KATEX_RULE',
        'fn:_guard_problems', 'fn:_vis146_manifest_problems', 'fn:_fig_tree_problems',
        'fn:test_inv_vis146_rebuild_only_manifests',
        'fn:test_inv_vis130_browser_slides_and_reading',
        'fn:_vis132_static_problems', 'fn:test_inv_vis132_katex_floor_static_and_detectors',
        'fn:test_inv_vis132_browser_katex_floor_and_detector',
        'fn:_vis133_static_problems', 'fn:_hero_slot_w', 'fn:_old_rule_heroes',
        'fn:test_inv_vis133_hero_formula_and_corpus',
        'fn:test_inv_vis133_browser_l08_text_and_slot_width',
        'fn:test_inv_vis134_boundary_task_diff_and_frozen_corpus',
        'fn:test_inv_vis134_guards_not_weakened_and_detectors',
        # VIS-20: счётчики 512/502/22-16, слияние 16-14, VIS20-записи и слой
        'var:READING_SLIDES', 'var:PILOT_DECK', 'var:DECK_SLIDES_TOTAL', 'var:VIS09F_NB_SHA',
        'var:VIS09F_SOURCES', 'var:VIS20_16_SOURCES', 'var:VIS20_NEW_16',
        'var:VIS26_16_NB_SHA',   # VIS-26 (пакет 2): якорь post-VIS-26 ноутбука 16
        'fn:_vis20_02_sha', 'fn:_vis20_subset_problems', 'fn:_vis08a_critical_problems',
        'fn:_vis128_problems', 'fn:_vis131_problems', 'fn:_vis144_problems',
        'fn:test_inv_vis128_split_bytes_titles_and_counts', 'fn:test_inv_vis131_marks_and_empty_slides',
        'fn:test_inv_vis145_layer_and_chaining', 'fn:_vis130_data_problems',
        # VIS-27: факты VIS-130 (75/2, expected_only), VIS-28-хвост render.js (END28) в статическом/браузерном
        # VIS-130; модульный докстринг (185/75/2) и var:END28 — узкие разрешённые узлы этой же задачи.
        'fn:test_inv_vis130_corpus_filter_facts', 'fn:test_inv_vis130_static_js_and_reading_unchanged',
        'var:END28', 'doc:module'},
    'tests/test_VIS15.py': {'var:VIS16_ENV01_RX', 'var:VIS16_ENV01_EXTRAS',
                            'var:VIS19_ENV01_RX', 'var:VIS19_ENV01_EXTRAS',
                            'var:VIS20_ENV01_RX', 'var:VIS20_ENV01_EXTRAS',
                            'fn:_env01_allowlist_problems', 'fn:test_inv_vis142_env01_allowlist',
                            'fn:test_inv_vis141_env16_counts', 'fn:test_inv_vis141_detectors',
                            # VIS-26 (пакет 1): докстринг 57/126 и заголовок VIS-141 над _raw_env_totals
                            'doc:module', 'fn:_raw_env_totals',
                            # VIS-26 (пакет 4): T2_ABS_CELL04 78→100 (сдвиг ячеек 04 после вставок md)
                            'fn:test_inv_vis139_index_and_map_match_fact', 'fn:test_inv_vis139_detectors'},
    'tests/test_ENV58.py': {'var:C100_SHA256'},
    'tests/test_ENV29c.py': {'var:GEN026_SHA'},
}


def _top_sources(src):
    out = {}
    for node in ast.parse(src).body:
        seg = ast.get_source_segment(src, node)
        if isinstance(node, ast.FunctionDef):
            out['fn:' + node.name] = seg
        elif isinstance(node, ast.Assign):
            names = [t.id for t in node.targets if isinstance(t, ast.Name)]
            if len(names) == 1:
                out['var:' + names[0]] = seg
    return out


def _outside_lines(src, allowed):
    """Строки файла вне разрешённых узлов (с прилегающими комментариями и, если разрешён 'doc:module',
    строками модульного докстринга)."""
    lines = src.splitlines()
    drop = set()
    tree = ast.parse(src)
    if 'doc:module' in allowed and tree.body and isinstance(tree.body[0], ast.Expr) \
            and isinstance(tree.body[0].value, ast.Constant) and isinstance(tree.body[0].value.value, str):
        node = tree.body[0]
        drop.update(range(node.lineno, node.end_lineno + 1))
    for node in tree.body:
        key = None
        if isinstance(node, ast.FunctionDef):
            key = 'fn:' + node.name
        elif isinstance(node, ast.Assign):
            names = [t.id for t in node.targets if isinstance(t, ast.Name)]
            key = 'var:' + names[0] if len(names) == 1 else None
        if key in allowed:
            start = node.lineno
            for d in getattr(node, 'decorator_list', []) or []:
                start = min(start, d.lineno)
            # прилегающие комментарии над узлом (через пустые строки) — часть правки узла
            k = start - 1
            comment_start = None
            while k >= 1:
                s = lines[k - 1].strip()
                if s.startswith('#'):
                    comment_start = k
                elif s == '':
                    pass
                else:
                    break
                k -= 1
            if comment_start is not None:
                start = comment_start
            drop.update(range(start, node.end_lineno + 1))
    return [ln for i, ln in enumerate(lines, 1) if i not in drop]


def _guard_change_problems(rel):
    base_src = _git_text(BASE, rel)
    assert base_src is not None, rel
    cur_src = (ROOT / rel).read_text(encoding='utf-8')
    allowed = GUARD_ALLOWED.get(rel, set())
    problems = []
    b, c = _top_sources(base_src), _top_sources(cur_src)
    for key in sorted(set(b) | set(c)):
        if key in allowed:
            if key not in c:
                problems.append(f'{rel}: удалён разрешённый узел {key}')
            continue
        if key not in c:
            problems.append(f'{rel}: удалён узел вне разрешённых {key}')
        elif key not in b:
            problems.append(f'{rel}: добавлен узел вне разрешённых {key}')
        elif b[key] != c[key]:
            problems.append(f'{rel}: изменён узел вне разрешённых {key}')
    # пустые строки — не код: сравнение значимых строк вне разрешённых узлов (MATH-01 добавил блок в конец ENV01)
    if [x for x in _outside_lines(base_src, allowed) if x.strip()] != \
            [x for x in _outside_lines(cur_src, allowed) if x.strip()]:
        problems.append(f'{rel}: изменены строки вне разрешённых узлов (импорты/докстринг/комментарии)')
    return problems


def test_inv_vis148_boundaries_and_frozen_areas():
    """VIS-148: дифф VIS-16 ⊆ разрешённых путей; ноутбуки байт-равны базе; замороженные области
    (env/design/course_viz/site/figures/build.py и пр.) байт-равны; TOOL_FILES: изменён только runner.py;
    изменения в страж-тестах — только в названных узлах T.6; слои ядра не ослаблены."""
    # 1) дифф: коммиты VIS-16 + рабочее дерево ⊆ разрешённых
    commits = (_git('log', '--format=%H%x00%s', f'{BASE}..HEAD') or b'').decode('utf-8').splitlines()
    task_commits = [ln.split('\x00')[0] for ln in commits if ln.split('\x00')[1].startswith('VIS-16:')]
    changed = set()
    for sha in task_commits:
        out = _git('diff-tree', '--no-commit-id', '--name-only', '-r', sha)
        if out:
            changed.update(out.decode('utf-8').splitlines())
    dirty = _git('diff', '--name-only') or b''
    changed.update(dirty.decode('utf-8').splitlines())
    untracked = (_git('ls-files', '--others', '--exclude-standard') or b'').decode('utf-8').splitlines()
    for p in untracked:
        if p.startswith(('research/', 'docs/design/voice-defense')):
            continue   # файлы заказчика (untracked) — не трогаются
        if p == 'specs/VIS-17.md':
            continue   # VIS-18: параллельная спека архитектора VIS-17 — в коммит VIS-18 не входит
        changed.add(p)
    outside = sorted(p for p in changed if not any(re.match(rx, p) for rx in VIS16_ALLOWED_RX))
    assert outside == [], f'дифф VIS-16 вне разрешённых путей: {outside}'
    # 2) ноутбуки и source фигурных ячеек байт-равны базе; notebook_sha256 == файлам
    nbs = sorted(COURSE.glob('*/lecture.ipynb')) + sorted(COURSE.glob('*/practice.ipynb'))
    assert len(nbs) == 24, len(nbs)
    for path in nbs:
        rel = path.relative_to(ROOT).as_posix()
        key = path.parent.name.split('.', 1)[0]
        if key in ('02', '16'):
            continue   # VIS-20: переделка колод 02/16 (состояние — слой VIS20 и VIS09F_NB_SHA)
        if key in ('06', '10', '17'):
            continue   # VIS-17: правка ячеек 06/10/17 (состояние — tests/test_VIS17.py VIS-154)
        if key == '01':
            continue   # VIS-26 (пакет 1): ноутбук 01 — новые ячейки/метки, слой PINNED_EDITS_VIS26
        if key == '03':
            continue   # VIS-26 (пакет 3, ядро): ноутбук 03 — метки/новые md, слой PINNED_EDITS_VIS26
        if key == '04':
            continue   # VIS-26 (пакет 4): ноутбук 04 — метки/22 новых md, слой PINNED_EDITS_VIS26
        if key == '05':
            continue   # VIS-26 (пакет 5): ноутбук 05 — метки/21 новых md, слой PINNED_EDITS_VIS26
        if key == '07':
            continue   # VIS-26 (пакет 7, ядро): ноутбук 07 — 14 меток/19 slides-only md, слой PINNED_EDITS_VIS26
        if key == '09':
            continue   # VIS-26 (пакет 9): ноутбук 09 — 9 меток/9 slides-only md, слой PINNED_EDITS_VIS26
        if key == '12':
            continue   # VIS-26 (пакет 12, ядро): ноутбук 12 — 8 меток/9 slides-only md, слой PINNED_EDITS_VIS26
        if key == '13':
            continue   # VIS-26 (пакет 13): ноутбук 13 — 10 меток/17 slides-only md, слой PINNED_EDITS_VIS26
        if key == '14':
            continue   # VIS-26 (пакет 14): ноутбук 14 — 11 меток/18 slides-only md, слой PINNED_EDITS_VIS26
        if key in ('08', '15', 'П3'):
            continue   # VIS-21: source-ячейки 08/15/П3 — чернила аннотаций (состояние — tests/test_VIS21.py)
        if key == '11':
            continue   # VIS-26 (пакет 11): ноутбук 11 — метки/15 slides-only md, слой PINNED_EDITS_VIS26
        assert _equal_base_bytes(rel, path.read_bytes()), rel
    import test_AI_core_untouched as _ai
    assert _ai._pinned_vis20_layer_errors(_ai.resolve_base()) == []
    assert _ai._pinned_vis17_layer_errors(_ai.resolve_base()) == []
    import test_VIS09f as _vis09f
    for key, slug in (('02', 'l02'), ('16', 'l16')):
        path = next(COURSE.glob(key + '*/lecture.ipynb'))
        # VIS-26 (пакет 2): ноутбук 16 изменён (2 новых md-слайда) → якорь post-VIS-26; 02 — снимок VIS-09f.
        anchor = _vis09f.VIS26_16_NB_SHA if key == '16' else _vis09f.VIS09F_NB_SHA[key]
        assert _sha_bytes(path.read_bytes()) == anchor, key
    build = _load_fig_build()
    for slug in SLUGS:
        m = json.loads((FIG / slug / 'manifest.json').read_text(encoding='utf-8'))
        lesson = build._find_lesson(slug)
        nb_sha = _sha_bytes(build._nb_path(lesson).read_bytes())
        assert m.get('notebook_sha256') == nb_sha, slug
    # 3) замороженные области байт-равны базе (кроме ровно путей VIS-19 §2: токены/генератор и слайд-часть env)
    vis19_frozen = {'env/build.py', 'env/css/app.css', 'env/js/deck.js', 'env/README.md',
                    'design/tokens.json', 'design/build_tokens.py'}
    frozen_prefixes = ('env/', 'design/', 'course_viz/', 'site/')
    base_files = (_git('ls-tree', '-r', '--name-only', BASE, '--', *frozen_prefixes) or b'').decode('utf-8').splitlines()
    for rel in base_files:
        cur = ROOT / rel
        if rel.endswith(('.pyc',)) or '/__pycache__/' in rel:
            continue
        if rel in vis19_frozen:
            continue
        if rel in ('env/js/render.js', 'env/read.html', 'env/presenter.html'):
            # L01-03: render.js обязан быть равен его снимку; read/presenter — прежнему снимку MATH-01.
            snap = _git('show', f'{L0103 if rel == "env/js/render.js" else MATH01}:{rel}')
            assert snap is not None and cur.is_file() and cur.read_bytes() == snap, rel
            continue
        if rel == 'site/build_site.py':
            # README-PR (0976e11/cb3676e): принятый слой ссылок/экспорта README (как в test_VIS25/26/30) — снимок
            # cb3676e; любая правка сверх этого снимка — красная. VIS-23: тест VIS-153 вызывает VIS-148, факт по факту.
            snap = _git('show', f'cb3676e:{rel}')
            assert snap is not None and cur.is_file() and cur.read_bytes() == snap, rel
            continue
        assert cur.is_file() and _equal_base_bytes(rel, cur.read_bytes()), rel
    # новых файлов в замороженных областях нет (кроме ignored и путей VIS-19)
    status = (_git('status', '--porcelain', '--', *frozen_prefixes) or b'').decode('utf-8').splitlines()
    novi = [ln for ln in status
            if ln and not (ln.startswith('??') and '/__pycache__/' in ln)
            and (ln[3:] if len(ln) > 3 else ln) not in vis19_frozen]
    assert novi == [], f'изменения в замороженных областях: {novi[:5]}'
    frozen_exact = [
        'figures/build.py', 'figures/palette.py', 'figures/restyle.py', 'figures/restyle_gif.py',
        'figures/fix_dark_svg.py', 'figures/rc/matplotlibrc', 'figures/style/dark.mplstyle',
        'figures/heavy.json', 'figures/interact.json', 'figures/timeouts.json',
        'tests/exec_helpers.py', 'figures/viz/build_preview.py',
        # VIS-20: слой ядра и VIS-99-ре-бейзлайн разрешены (остальные заморожены байт-равно BASE)
        
    ]
    for rel in frozen_exact:
        assert _equal_base_bytes(rel, (ROOT / rel).read_bytes()), rel
    for slug in SLUGS:
        rel = f'figures/{slug}/numbers.md'
        if (ROOT / rel).is_file():
            assert _equal_base_bytes(rel, (ROOT / rel).read_bytes()), rel
    # 4) TOOL_FILES: изменён только figures/runner.py
    tool_files = ['figures/runner.py', 'figures/restyle.py', 'figures/palette.py', 'figures/rc/matplotlibrc',
                  'figures/style/dark.mplstyle', 'figures/heavy.json', 'figures/interact.json',
                  'figures/timeouts.json', 'tests/exec_helpers.py']
    assert tool_files == build.TOOL_FILES
    for rel in tool_files:
        cur = (ROOT / rel).read_bytes()
        if rel == 'figures/runner.py':
            base = _git_bytes(BASE, rel)
            assert base is not None and _sha_bytes(base) != _sha_bytes(cur), 'runner.py не изменён'
        else:
            assert _equal_base_bytes(rel, cur), rel
    # 5) страж-тесты: только разрешённые узлы T.6
    for rel in GUARD_ALLOWED:
        assert _guard_change_problems(rel) == [], _guard_change_problems(rel)[:10]
    # 6) слои ядра не ослаблены
    sys.path.insert(0, str(TESTS))
    import test_AI_core_untouched as ai
    base_sha = ai.resolve_base()
    assert ai._pinned_vis09f_layer_errors(base_sha) == []
    assert ai._pinned_vis09c_layer_errors(base_sha) == []
    assert ai._pinned_vis17_layer_errors(base_sha) == []
    assert ai.core_files_errors(base_sha, ROOT, keys=['02']) == []
    assert ai.core_files_errors(base_sha, ROOT, keys=ai.VIS17_KEYS) == []


def test_inv_vis148_detectors_paths_and_guards():
    """VIS-148, детекторы: путь вне whitelist (env/ и др.) — красный; изменённый ноутбук/замороженный файл/
    страж вне узлов — красный; ослабленная проверка в разрешённом узле (снятое assert-условие) — красный."""
    allowed = lambda p: any(re.match(rx, p) for rx in VIS16_ALLOWED_RX)
    # VIS-30: env/build.py — механизм only (slides-only) разрешён белым списком VIS-30, не «вне whitelist»
    for bad in ('site/build_site.py', 'design/tokens.json', 'course_viz/archetypes.py',
                '1. Дизайн и анализ экспериментов/04. X/practice.ipynb', 'tests/test_VIS06.py',
                'figures/build.py', 'tests/exec_helpers.py', 'docs/decisions/0046-x.md'):
        assert not allowed(bad.strip()), bad
    assert allowed('figures/runner.py') and allowed('figures/l16/gen048-light.svg')
    assert allowed('tests/test_VIS16.py') and allowed('reports/coder-VIS-16.md')
    # изменённый страж вне разрешённых узлов
    rel = 'tests/test_VIS09a.py'
    base_src = _git_text(BASE, rel)
    cur_src = (ROOT / rel).read_text(encoding='utf-8')
    assert _guard_change_problems(rel) == []
    mut = cur_src + '\n\ndef _extra():\n    return 1\n'
    assert 'fn:_extra' not in _top_sources(base_src) and 'fn:_extra' in _top_sources(mut)
    assert _outside_lines(base_src, GUARD_ALLOWED[rel]) != _outside_lines(mut, GUARD_ALLOWED[rel])
    # ослабление в разрешённом узле: снят assert ревизии в VIS-22
    src01 = (ROOT / 'tests' / 'test_VIS01.py').read_text(encoding='utf-8')
    old_pin = "    assert 'принято' in head.lower() and re.search(r'утвержд', head.lower()) and f'ревизия {__import__(\"_facts\").adr_revision(47)}' in head.lower(), head\n"
    weak01 = src01.replace(old_pin, "    assert 'принято' in head.lower(), head\n", 1)
    assert weak01 != src01
    import test_VIS11 as vis11
    vis09a = (ROOT / 'tests' / 'test_VIS09a.py').read_text(encoding='utf-8')
    vis09b = (ROOT / 'tests' / 'test_VIS09b.py').read_text(encoding='utf-8')
    assert vis11.vis87_problems(weak01, vis09a, vis09b), 'снятие assert ревизии VIS-22 не поймано'
    # изменённый ноутбук и изменённый замороженный файл — красные (байтовое сравнение с базой)
    # VIS-26: l01/l03/l04/l05 изменены (пакеты 1/3/4/5) — для детектора берём байт-равный BASE ноутбук 07 (ядро)
    # VIS-26 пакет 11: 11 изменён (marked-колода) — байт-равный BASE ноутбук-практика П4
    nb_rel = next(COURSE.glob('П4*/practice.ipynb')).relative_to(ROOT).as_posix()
    nb_bytes = (ROOT / nb_rel).read_bytes()
    assert _equal_base_bytes(nb_rel, nb_bytes), nb_rel
    assert not _equal_base_bytes(nb_rel, nb_bytes + b'\n'), 'мутация ноутбука не поймана'
    env_rel = 'env/serve.py'
    env_bytes = (ROOT / env_rel).read_bytes()
    assert _equal_base_bytes(env_rel, env_bytes), env_rel
    assert not _equal_base_bytes(env_rel, env_bytes + b'\n'), 'мутация замороженного env/serve.py не поймана'
    runner_rel = 'figures/runner.py'
    assert not _equal_base_bytes(runner_rel, (ROOT / runner_rel).read_bytes()), \
        'runner.py должен отличаться от базы (изменённый TOOL_FILE)'


# ---------------------------------------------------------------- VIS-149

def test_inv_vis149_dense_figures_and_artifacts(built_site):
    """VIS-149: плотные фигуры (было < 8) достигли min ≥ 13,0 в обеих темах, не потеряны/не переименованы
    (имена файлов 24 манифестов = базе), figure_aspects есть; превью содержит пары для фигур preview-пакета;
    раздел «Визуальная проверка плотных фигур» в отчёте VIS-16. VIS-17: ignored-снимки site_out/vis16-shots/
    больше не проверяются — вместо них committed-отчёт reports/coder-VIS-17.md (раздел «Визуальная проверка»)
    и машинные инварианты VIS-151/VIS-152 в tests/test_VIS17.py; DENSE дополнен cell-021/033/041 (l17)."""
    for slug, cell in DENSE:
        for side in ('light', 'dark'):
            p = FIG / slug / f'{cell}-{side}.svg'
            assert p.is_file(), p
            mf = _min_font_text(p.read_text(encoding='utf-8'))
            assert mf is not None and mf >= MIN_FONT, (slug, cell, side, mf)
    # фигуры не потеряны/не переименованы относительно базы
    for slug in SLUGS:
        cur = json.loads((FIG / slug / 'manifest.json').read_text(encoding='utf-8'))
        base = json.loads(_git_text(BASE, f'figures/{slug}/manifest.json') or '{}')
        def names(m):
            out = []
            for f in m.get('figures') or []:
                out.append((f.get('cell'), f.get('format', 'svg'), f.get('light'), f.get('dark')))
            return sorted(out)
        if slug == 'l02':
            # VIS-25: +6 новых схем в l02; старые имена сохранены
            vis25_new = {'vis25-02-fig-ab', 'vis25-02-fig-universes', 'vis25-02-fig-pyramid',
                         'vis25-02-fig-randomization', 'vis25-02-fig-why-random', 'vis25-02-fig-criterion'}
            want_extra = {(cid, 'svg', cid + '-light.svg', cid + '-dark.svg') for cid in vis25_new}
            assert set(names(base)) <= set(names(cur)) and set(names(cur)) - set(names(base)) == want_extra, slug
        elif slug == 'l01':
            # VIS-26 (пакет 1): +3 схемы; c48→c60 (фигура) — те же байты, позиционный id после 12 вставок
            vis26_new = {'vis26-01-fig-resample', 'vis26-01-fig-ci', 'vis26-01-fig-tboot'}
            renamed = {((('c60' if c == 'c48' else c)), fmt,
                        (l.replace('c48', 'c60') if l else l), (d.replace('c48', 'c60') if d else d))
                       for c, fmt, l, d in names(base)}
            want_extra = {(cid, 'svg', cid + '-light.svg', cid + '-dark.svg') for cid in vis26_new}
            assert renamed <= set(names(cur)) and set(names(cur)) - renamed == want_extra, slug
        elif slug == 'l04':
            # VIS-26 (пакет 4): позиционные id фигур сдвинулись (static c7→c8, c49→c60, c75→c97),
            # контент байт-в-байт (sha те же)
            shift = {'c7': 'c8', 'c49': 'c60', 'c75': 'c97'}
            renamed = {((shift.get(c, c)), fmt, (l.replace('c49-', 'c60-').replace('c75-', 'c97-')
                                                 .replace('c7-', 'c8-') if l else l),
                        (d.replace('c49-', 'c60-').replace('c75-', 'c97-').replace('c7-', 'c8-') if d else d))
                       for c, fmt, l, d in names(base)}
            assert names(cur) == sorted(renamed), slug
        else:
            assert names(cur) == names(base), slug
        # interact-файлы не потеряны/не переименованы
        def inames(m):
            out = []
            for e in m.get('interact') or []:
                for fr in e.get('frames') or []:
                    for item in (fr.get('files') if isinstance(fr.get('files'), list) else [fr.get('files')]):
                        if isinstance(item, dict):
                            out += [item.get('light'), item.get('dark')]
                    if fr.get('plotly'):
                        out.append(fr.get('plotly'))
                    if fr.get('txt'):
                        out.append(fr.get('txt'))
                    if fr.get('html'):
                        out.append(fr.get('html'))
                ref = e.get('ref') or {}
                out += [ref.get(k) for k in ('light', 'dark', 'plotly') if ref.get(k)]
                for x in ref.get('more') or []:
                    out += [x.get('light'), x.get('dark')]
            return sorted(x for x in out if x)
        if slug == 'l01':
            assert inames(cur) == [x.replace('c46__', 'c58__') for x in inames(base)], slug
        elif slug == 'l04':
            assert inames(cur) == [x.replace('c15__', 'c18__').replace('c35__', 'c42__')
                                   .replace('c72__', 'c88__') for x in inames(base)], slug
        else:
            assert inames(cur) == inames(base), slug
    # figure_aspects присутствуют у плотных статичных фигур в собранных данных
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    for slug, cell in DENSE:
        data = datas[slug]
        cid = 'l10-recursion-steps' if slug == 'l10' else cell
        matches = [c for c in data['cells'] if c.get('id') == cid]
        assert matches, (slug, cell)
        c = matches[0]
        assert isinstance(c.get('figure_aspects'), list) and c['figure_aspects'], (slug, cell)
    # превью: пары для фигур preview-пакета (l06 design-plane)
    html_text = PREVIEW_HTML.read_text(encoding='utf-8')
    for side in ('light', 'dark'):
        assert f'../l06/l06-design-plane-{side}.svg' in html_text
    # отчёт: раздел визуальной проверки; VIS-17: без зависимости от ignored-снимков — committed-отчёт и машинные тесты
    assert REPORT_MD.is_file(), 'нет reports/coder-VIS-16.md'
    rep = REPORT_MD.read_text(encoding='utf-8')
    assert 'Визуальная проверка' in rep and 'плотных фигур' in rep.lower(), 'в отчёте нет раздела визуальной проверки'
    rep17 = ROOT / 'reports' / 'coder-VIS-17.md'
    assert rep17.is_file(), 'нет reports/coder-VIS-17.md'
    text17 = rep17.read_text(encoding='utf-8')
    assert 'Визуальная проверка' in text17 and '|' in text17.split('Визуальная проверка', 1)[1], \
        'в отчёте VIS-17 нет раздела «Визуальная проверка» с таблицей'
    t17 = (TESTS / 'test_VIS17.py').read_text(encoding='utf-8')
    assert 'VIS-151' in t17 and 'VIS-152' in t17, 'машинные VIS-151/152 не найдены в tests/test_VIS17.py'


# ---------------------------------------------------------------- VIS-150

VIS16_ENV01_RX = [
    r'^specs/VIS-16\.md$',
    r'^tests/test_VIS16\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-16\.md$',
    r'^reports/cycles/VIS-16-.*\.json$',
]
VIS16_ENV01_EXTRAS = [
    r'    r"^specs/VIS-16\.md$",',
    r'    r"^tests/test_VIS16\.py$",',
    r'    r"^reports/(coder|tester|reviewer)-VIS-16\.md$",',
    r'    r"^reports/cycles/VIS-16-.*\.json$",',
]
# VIS-19: 4 строки блока VIS-19 в test_ENV01 (спека — в коммите 3595b99; тест, отчёты, циклы — кодер),
# от BASE d9d7f07 — +8/-0 (VIS-16 ∪ VIS-19), от 7edd436 21/0, от 8ebcf37 27/0, от aa858c0 13/0.
VIS19_ENV01_RX = [
    r'^specs/VIS-19\.md$',
    r'^tests/test_VIS19\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-19\.md$',
    r'^reports/cycles/VIS-19-.*\.json$',
    r'^docs/decisions/0048-.*\.md$',
]
VIS19_ENV01_EXTRAS = [
    r'    r"^specs/VIS-19\.md$",',
    r'    r"^tests/test_VIS19\.py$",',
    r'    r"^reports/(coder|tester|reviewer)-VIS-19\.md$",',
    r'    r"^reports/cycles/VIS-19-.*\.json$",',
    r'    r"^docs/decisions/0048-.*\.md$",',
]


# VIS-20: 4 строки блока VIS-20 в test_ENV01 (спека, тест, отчёты, циклы); от BASE d9d7f07 — +13/-0
VIS20_ENV01_RX = [
    r'^specs/VIS-20\.md$',
    r'^tests/test_VIS20\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-20\.md$',
    r'^reports/cycles/VIS-20-.*\.json$',
]
VIS20_ENV01_EXTRAS = [
    r'    r"^specs/VIS-20\.md$",',
    r'    r"^tests/test_VIS20\.py$",',
    r'    r"^reports/(coder|tester|reviewer)-VIS-20\.md$",',
    r'    r"^reports/cycles/VIS-20-.*\.json$",',
]

def _allowed_rx(src):
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'ALLOWED_RX'
                                                for t in node.targets):
            return list(ast.literal_eval(node.value))
    return None


def _diff_counts(base_src, cur_src):
    diff = list(difflib.unified_diff(base_src.splitlines(), cur_src.splitlines(), lineterm=''))
    adds = [ln[1:] for ln in diff if ln.startswith('+') and not ln.startswith('+++')]
    rems = [ln[1:] for ln in diff if ln.startswith('-') and not ln.startswith('---')]
    return len(adds), len(rems)


def test_inv_vis150_env01_allowlist_exact():
    """VIS-150 (VIS-19) + VIS-18: ALLOWED_RX — через единый реестр allowlist_registry: registry_problems(live) пуст
    (литерал == flatten(BLOCKS), формат, без дублей/лишних), свой блок VIS-16 — каждый шаблон ровно 1 раз;
    исторические базы (d9d7f07/7edd436/8ebcf37/aa858c0/1ab6539) сравниваются множеством через extension_problems.
    Точные счётчики строк диффа и вызовы guard на снимке PRE_F2 сняты (историю держат снимковые test_VIS135/136)."""
    cur_src = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    import allowlist_registry as reg
    assert reg.registry_problems(cur_src) == [], reg.registry_problems(cur_src)[:5]
    assert reg.block_problems(cur_src, 'VIS-16') == [], reg.block_problems(cur_src, 'VIS-16')[:5]
    for rev in ('d9d7f07', '7edd436', '8ebcf37', 'aa858c0', '1ab6539'):
        base = _git_text(rev, 'tests/test_ENV01.py')
        assert base is not None, rev
        assert reg.extension_problems(cur_src, base) == [], (rev, reg.extension_problems(cur_src, base)[:5])
    # test_VIS15: live-страж allowlist (реестр + блок VIS-15) на живом дереве чист
    import test_VIS15 as vis15
    aa = _git_text('aa858c0', 'tests/test_ENV01.py')
    assert aa is not None and vis15._env01_allowlist_problems(cur_src, aa) == []
    # VIS-19: test_VIS135/136 — ре-бейзлайн каскада (разрешённые узлы — GUARD_ALLOWED; проверка в test_inv_vis148)
    for rel in ('tests/test_VIS135.py', 'tests/test_VIS136.py'):
        base = _git_bytes(BASE, rel)
        assert base is not None and _sha_bytes(base) != _sha_bytes((ROOT / rel).read_bytes()), \
            f'{rel}: VIS-19 должен был его ре-бейзлайнить'
    # tests/README.md обновлён (есть строка test_VIS16 и история VIS-16)
    readme = (TESTS / 'README.md').read_text(encoding='utf-8')
    assert 'tests/test_VIS16.py' in readme and 'VIS-16' in readme


def test_inv_vis150_detectors_allowlist_blocks():
    """VIS-150 (VIS-19), детекторы: удаление/дубль/лишняя строка/комментарий в блоках VIS-16 и VIS-19 — красные
    (_env01_guard_problems with_vis16/19=True и _env01_allowlist_problems test_VIS15)."""
    import test_VIS09e as vis09e
    import test_VIS15 as vis15
    live = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    base7 = _git_text('7edd436', 'tests/test_ENV01.py')
    aa = _git_text('aa858c0', 'tests/test_ENV01.py')
    assert base7 and aa
    for line in VIS16_ENV01_EXTRAS + VIS19_ENV01_EXTRAS + VIS20_ENV01_EXTRAS:
        mut = live.replace(line + '\n', '', 1)
        assert mut != live
        assert vis09e._env01_guard_problems(mut, base7, with_vis16=True, with_vis19=True, with_vis20=True), \
            f'удаление {line!r} не поймано'
        assert vis15._env01_allowlist_problems(mut, aa), f'удаление {line!r} не поймано (VIS-15)'
    dup = live.replace(VIS16_ENV01_EXTRAS[1] + '\n', VIS16_ENV01_EXTRAS[1] + '\n' + VIS16_ENV01_EXTRAS[1] + '\n', 1)
    assert dup != live and vis09e._env01_guard_problems(dup, base7, with_vis16=True, with_vis19=True, with_vis20=True)
    dup19 = live.replace(VIS19_ENV01_EXTRAS[1] + '\n', VIS19_ENV01_EXTRAS[1] + '\n' + VIS19_ENV01_EXTRAS[1] + '\n', 1)
    assert dup19 != live and vis09e._env01_guard_problems(dup19, base7, with_vis16=True, with_vis19=True, with_vis20=True)
    extra = live.replace(VIS16_ENV01_EXTRAS[1] + '\n',
                         VIS16_ENV01_EXTRAS[1] + '\n    r"^tests/test_OTHER\\.py$",\n', 1)
    assert extra != live and vis09e._env01_guard_problems(extra, base7, with_vis16=True, with_vis19=True, with_vis20=True)
    comment = live.replace(VIS16_ENV01_EXTRAS[0] + '\n',
                           '    # VIS-16\n' + VIS16_ENV01_EXTRAS[0] + '\n', 1)
    assert comment != live and vis09e._env01_guard_problems(comment, base7, with_vis16=True, with_vis19=True, with_vis20=True)
    comment19 = live.replace(VIS19_ENV01_EXTRAS[0] + '\n',
                             '    # VIS-19\n' + VIS19_ENV01_EXTRAS[0] + '\n', 1)
    assert comment19 != live and vis09e._env01_guard_problems(comment19, base7, with_vis16=True, with_vis19=True, with_vis20=True)
    dup20 = live.replace(VIS20_ENV01_EXTRAS[1] + '\n', VIS20_ENV01_EXTRAS[1] + '\n' + VIS20_ENV01_EXTRAS[1] + '\n', 1)
    assert dup20 != live and vis09e._env01_guard_problems(dup20, base7, with_vis16=True, with_vis19=True, with_vis20=True)
    comment20 = live.replace(VIS20_ENV01_EXTRAS[0] + '\n', '    # VIS-20\n' + VIS20_ENV01_EXTRAS[0] + '\n', 1)
    assert comment20 != live and vis09e._env01_guard_problems(comment20, base7, with_vis16=True, with_vis19=True, with_vis20=True)
    # новый файл нарушает ENV-181 (литерал «slides <число>» в коде) — сканер test_ENV68
    import test_ENV68 as env68
    bad = 'def test_x():\n    assert "env: lessons 2, slides' + ' 7" in out\n'
    assert env68.slides_literal_lines(bad), 'ENV-181 не ловит литерал'
    assert not env68.slides_literal_lines((TESTS / 'test_VIS16.py').read_text(encoding='utf-8'))


def test_inv_vis150_adr_pins_and_detectors():
    """VIS-150 (VIS-19) + VIS-18: пины ревизий ADR (VIS-22/25/73/84/85/86/87) читают _facts.adr_revision(47|34):
    шапки ADR, история ревизий и строка VIS-22 сверяются с текущим номером; мутанты — подмена ревизии в шапке
    ADR 0047/0034, «hero в корпусе 3» в D3.1, подмена вызова adr_revision(47) на adr_revision(34) в
    test_VIS01/test_VIS09a (пин VIS-22/VIS-25), подмена в VIS-73 — красные."""
    import _facts
    import test_VIS11 as vis11
    import test_VIS09b as vis09b
    import test_VIS09a as vis09a
    adr47 = ADR47.read_text(encoding='utf-8')
    adr34 = ADR34.read_text(encoding='utf-8')
    build = (ENV / 'build.py').read_text(encoding='utf-8')
    vis01 = (TESTS / 'test_VIS01.py').read_text(encoding='utf-8')
    a09 = (TESTS / 'test_VIS09a.py').read_text(encoding='utf-8')
    b09 = (TESTS / 'test_VIS09b.py').read_text(encoding='utf-8')
    rev47, rev34 = _facts.adr_revision(47), _facts.adr_revision(34)
    assert vis11.vis84_problems(adr34, build) == []
    assert vis11.vis85_problems(adr47) == []
    assert vis11.vis87_problems(vis01, a09, b09) == []
    # видимые пины — из _facts.adr_revision
    assert f'ревизия {rev47}' in adr47.splitlines()[2] or f'ревизия {rev47}' in adr47.splitlines()[0]
    assert f'ревизия {rev34}' in '\n'.join(adr34.splitlines()[:5])
    assert 'hero в корпусе 19' in adr34
    fn22 = _top_sources(vis01).get('fn:test_inv_4_vis22_adr_is_accepted_with_decisions') or ''
    fn25 = _top_sources(a09).get('fn:vis25_adr_problems') or ''
    assert 'adr_revision(47)' in fn22 and all(f'ревизия {n}' not in fn22 for n in (12, 13, 14, 15))
    assert 'adr_revision(47)' in fn25 and all(f'ревизия {n}' not in fn25 for n in (12, 13, 14, 15))
    # мутанты
    assert vis11.vis85_problems(adr47.replace(f'ревизия {rev47}', f'ревизия {rev47 - 1}', 1)), \
        'возврат к предыдущей ревизии в ADR 0047 не пойман'
    assert vis11.vis84_problems(adr34.replace(f'ревизия {rev34}', f'ревизия {rev34 - 1}', 1), build), \
        'возврат к предыдущей ревизии в ADR 0034 не пойман'
    assert vis11.vis84_problems(adr34.replace('hero в корпусе 19', 'hero в корпусе 3'), build), \
        'hero 3 в D3.1 не пойман'
    assert vis11.vis87_problems(vis01.replace('adr_revision(47)', 'adr_revision(34)'), a09, b09), \
        'подмена пина VIS-22 на adr_revision(34) не поймана'
    assert vis11.vis87_problems(vis01, a09.replace('adr_revision(47)', 'adr_revision(34)'), b09), \
        'подмена пина VIS-25 на adr_revision(34) не поймана'
    tokens = json.loads((ROOT / 'design' / 'tokens.json').read_text(encoding='utf-8'))
    gen = (ROOT / 'design' / 'build_tokens.py').read_text(encoding='utf-8')
    assert vis09b._vis73_static_problems(tokens, gen, vis01) == []
    assert vis09b._vis73_static_problems(tokens, gen, vis01.replace('adr_revision(47)', 'adr_revision(34)')), \
        'VIS-73 не ловит подмену пина VIS-22 на adr_revision(34)'
    # VIS-25 (ADR 0047 — ревизия из _facts) и мутант шапки
    spec09 = (ROOT / 'specs' / 'VIS-09.md').read_text(encoding='utf-8')
    assert vis09a.vis25_adr_problems(spec09, adr47) == []
    assert vis09a.vis25_adr_problems(spec09, adr47.replace(f'ревизия {rev47}', f'ревизия {rev47 - 1}', 1)), \
        'VIS-25 не ловит подмену ревизии в ADR 0047'
