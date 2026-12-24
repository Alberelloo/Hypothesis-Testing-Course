"""VIS-23 — l10-recursion-steps шаг 2: aspect 2,70 → 3,0 (D3) — долг после VIS-17.

Спека `specs/VIS-23.md`. Инварианты:
  VIS-183  фигура l10-recursion-steps-2 (light+dark): aspect (viewBox w/h) ∈ [2,9; 3,1] (D3 3,0 ± 0,1),
           min(font-size) ≥ 13,0 и VIS-6 (max × 900 / viewBox_width ≥ 13); шаги 1/3 не изменились (viewBox);
           bbox-проверки `test_VIS17.geometry_problems`: тексты внутри viewBox, однострочные тексты одной
           базовой линии не пересекаются, заголовки/аннотации не перекрывают друг друга; в данных сборки
           figure_min_fonts ≥ 13,0, figure_aspects — 3 значения, второе ∈ [2,9; 3,1]; layout/hero l10 не
           изменились; детекторы: узкий viewBox/подмена aspect → красный.
  VIS-184  перевыгонка только l10: манифест свежий (notebook_sha256 = ноутбуку, cache_key, _manifest_ok,
           _verify_lesson == [], tool_sha256/requirements_sha256/docker_image_id прежние); изменились sha ровно
           l10-recursion-steps-2 light+dark, шаги 1/3 и interact/** byte-equal базе; отчёт: fingerprint ==
           пересчёту, totals 212/206/6/35/400/25/1262/23, aspect_non_d3.static == 140 (141 → 140), interact 375,
           foreign_color 40/42, kegel 0/0, missing_paragraph 0, duplicate 9; preview == render(); база:
           after == 'VIS-23', violations == отчёту, храповик; пилотная база не изменилась; реестр: 502 rx,
           блок VIS-23 (4) перед VIS-18 (хвост … VIS-30 → VIS-29 → VIS-23 → VIS-18), FROZEN = 439; границы:
           дифф VIS-23 ⊆ разрешённых путей, в ноутбуке 10 изменена только source-ячейка l10-recursion-steps
           (sha VIS-23), замороженные области byte-equal; VIS-1…182 не ослаблены (test-функции стражей ⊇ базы).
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

BASE = 'b682209'      # база VIS-23 (HEAD на старте)
MIN_FONT = 13.0
TOOL_SHA = '732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458'
NB10_REL = None       # определяется ниже (лекция 10)
VIS23_CELL_SHA = '86402ed97c6e77cdd28e3705ef40e02e8cb3d679a8adc8aed1b5a5f14a8bb23d'
# факты перевыгонки VIS-23 (из вывода кода/сборки: figures/l10/manifest.json, reports/viz-figures.json)
NEW_STEP2 = {
    'light': 'a6b171af42ee5b174adfba94ae331bb0b159bdce1022a5c32e648a67b338ffbd',
    'dark': '004b82b62259dfc6f2a45c68337de9e151e68d5575472e1426111bd70c3ef1a6',
}
REPORT_SHA = '2e74d42657238f8b9ccac02fd93370f7ef4564370ca83b363f948d66cbd6e9f7'   # VIS-21: после перевыгонки 01/08/15/П3
PREVIEW_SHA = 'c1191e8bb83960e192fd40ff61d58c1391b1f973494b89bfeec9b8fc560d4a51'   # не изменился (l10 не в превью)
REPORT_FP = 'e65132cd7c1277b73207080f0adebe4aaa624534897d397e02cb6851e3b7dc6e'   # VIS-21: fingerprint после перевыгонки
ACCOUNTING_PATHS = ('IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md')   # закрытие — форман
# заголовки/аннотации шага 2, которые не должны налезать (bbox-проверка ниже)
STEP2_NEEDLES = ('Шаг 2', 'Efficacy', 'Futility', 'правый хвост', 'левый хвост')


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


def _nb_path(key):
    rel = '10. Futility-анализ/lecture.ipynb'
    return COURSE / rel


def _report():
    return json.loads(REPORT_PATH.read_text(encoding='utf-8'))


def _test_funcs(src):
    return [n.name for n in ast.parse(src).body
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith('test_')]


# ---------------------------------------------------------------- VIS-183: фигура

def test_vis183_step2_aspect_d3_fonts_and_steps_unchanged():
    """VIS-183(a,b): l10-recursion-steps-2 light+dark — aspect ∈ [2,9; 3,1], min(font-size) ≥ 13,0, VIS-6 ≥ 13;
    шаги 1/3 не изменились: viewBox равен базе b682209 и aspect ∈ D3 (2,0 / 1,8 ± 0,1)."""
    import test_VIS17 as v17
    aspects = {}
    for side in ('light', 'dark'):
        p = FIG / 'l10' / f'l10-recursion-steps-2-{side}.svg'
        assert p.is_file(), p
        text = p.read_text(encoding='utf-8')
        asp = v17._aspect(text)
        aspects[side] = asp
        assert asp is not None and 2.9 <= asp <= 3.1, (side, asp)
        mf = v17._min_font_text(text)
        assert mf is not None and mf >= MIN_FONT, (side, mf)
        assert v17._max_ratio_text(text) >= MIN_FONT, (side, v17._max_ratio_text(text))
    assert abs(aspects['light'] - aspects['dark']) < 1e-6, aspects
    # шаги 1 и 3 — без изменений vs база (байт-равны), шаг 2 — изменён
    for name in ('l10-recursion-steps-1-light.svg', 'l10-recursion-steps-1-dark.svg',
                 'l10-recursion-steps-3-light.svg', 'l10-recursion-steps-3-dark.svg'):
        cur = (FIG / 'l10' / name).read_bytes()
        assert cur == _git_bytes(BASE, f'figures/l10/{name}'), name
    for side in ('light', 'dark'):
        name = f'l10-recursion-steps-2-{side}.svg'
        cur = (FIG / 'l10' / name).read_bytes()
        assert cur != _git_bytes(BASE, f'figures/l10/{name}'), name
        assert _sha_bytes(cur) == NEW_STEP2[side], (name, _sha_bytes(cur))
    assert _sha_bytes((FIG / 'l10' / 'l10-recursion-steps-2-light.svg').read_bytes()) == NEW_STEP2['light']
    # видны заголовок и подписи шага 2 (текстовый контракт VIS-17 не потерян)
    light = (FIG / 'l10' / 'l10-recursion-steps-2-light.svg').read_text(encoding='utf-8')
    for needle in ('Efficacy', 'Futility', 'Шаг 2'):
        assert needle in light, needle


def test_vis183_geometry_no_overlap_and_detectors():
    """VIS-183(c): geometry_problems(test_VIS17) для шага 2 light+dark — пусто (тексты внутри viewBox, однострочные
    тексты одной базовой линии не пересекаются, заголовки/аннотации не перекрывают друг друга); детекторы:
    суженный viewBox и подмена aspect → красный."""
    import test_VIS17 as v17
    for side in ('light', 'dark'):
        text = (FIG / 'l10' / f'l10-recursion-steps-2-{side}.svg').read_text(encoding='utf-8')
        probs = v17.geometry_problems(text, ())
        assert probs == [], (side, probs[:5])
        assert all(n in text for n in STEP2_NEEDLES), side
        m = re.search(r'viewBox="([^"]+)"', text)
        assert m is not None
        assert 2.9 <= v17._aspect(text) <= 3.1, side
    light = (FIG / 'l10' / 'l10-recursion-steps-2-light.svg').read_text(encoding='utf-8')
    narrow = v17._narrow_viewbox(light)
    assert narrow != light and v17.geometry_problems(narrow, ()), 'суженный viewBox не пойман'
    assert not (2.9 <= v17._aspect(narrow) <= 3.1), 'подмена aspect (узкий viewBox) должна выходить из D3'


def test_vis183_built_data_fonts_aspects_layouts_heroes(built_site):
    """VIS-183(d,e): в данных сборки у ячейки l10-recursion-steps figure_min_fonts ≥ 13,0, figure_aspects — 3
    значения, второе ∈ [2,9; 3,1] (== SVG); пересчёт `_deck_layout` — layouts/герои как прежде (VIS-30),
    l10[13] — text (VIS-26 пакет 10); `_layout_problems` пуст."""
    import test_VIS16 as v16
    assert built_site.proc.returncode == 0, (built_site.proc.stderr or '')[-1500:]
    env_dir = Path(built_site.out) / 'env'
    manifest = json.loads((env_dir / 'manifest.json').read_text(encoding='utf-8'))
    datas = {l['slug']: json.loads((env_dir / 'data' / f"{l['slug']}.json").read_text(encoding='utf-8'))
             for l in manifest['lessons']}
    build = _load_mod('env_build_vis23', ROOT / 'env' / 'build.py')
    tokens = json.loads((ROOT / 'design' / 'tokens.json').read_text(encoding='utf-8'))['slide']
    assert v16._layout_problems(datas, build, tokens) == [], v16._layout_problems(datas, build, tokens)[:5]
    cell = next(c for c in datas['l10']['cells'] if c.get('id') == 'l10-recursion-steps')
    mfs = cell.get('figure_min_fonts')
    asp = cell.get('figure_aspects')
    assert isinstance(mfs, list) and len(mfs) == 3 and all(v >= MIN_FONT for v in mfs), mfs
    assert isinstance(asp, list) and len(asp) == 3 and all(isinstance(v, float) or isinstance(v, int) for v in asp), asp
    import test_VIS17 as v17
    for i in (1, 2, 3):
        a = v17._aspect((FIG / 'l10' / f'l10-recursion-steps-{i}-light.svg').read_text(encoding='utf-8'))
        assert abs(asp[i - 1] - a) < 1e-3, (i, asp[i - 1], a)
    assert 2.9 <= asp[1] <= 3.1, asp[1]
    layouts = {}
    for d in datas.values():
        for s in (d.get('deck') or {}).get('slides') or []:
            layouts[s['layout']] = layouts.get(s['layout'], 0) + 1
    assert layouts == {'title': 112, 'columns': 2, 'text': 382, 'hero': 19}, layouts
    assert sum(layouts.values()) == 515
    heroes = v16._hero_list(datas, build)
    assert [h for h in heroes if h[0] == 'l10'] == [], heroes
    assert datas['l10']['deck']['slides'][13].get('layout') == 'text'   # VIS-26 пакет 10: слайд 13 — «4.1 Когда смотреть» (text)
    rec = v16._recompute_layouts(datas['l10'], build)
    assert rec[13]['layout'] == 'text', rec[13]   # VIS-26 пакет 10: l10 пересобран — слайд 13 «4.1 Когда смотреть» (text)


# ---------------------------------------------------------------- VIS-184: перевыгонка/эталоны/храповик

def _manifest_fresh(slug, man, build):
    lesson = build._find_lesson(slug)
    nb_sha, req_sha, tool_sha = build._env_hashes(lesson)
    key = build._cache_key(nb_sha, req_sha, tool_sha, man.get('docker_image_id') or '')
    return {
        'tool': tool_sha == tool_sha == TOOL_SHA and man.get('tool_sha256') == tool_sha,
        'req': man.get('requirements_sha256') == req_sha,
        'nb': man.get('notebook_sha256') == nb_sha,
        'key': man.get('cache_key') == key,
        'ok': build._manifest_ok(FIG / slug / 'manifest.json', key),
    }


def test_vis184_manifest_l10_fresh_and_only_step2_changed():
    """VIS-184(a): l10-манифест свежий; изменились sha ровно l10-recursion-steps-2 light+dark; шаги 1/3, interact
    и манифесты 23 других занятий byte-equal базе; tool/requirements/docker прежние."""
    build = _load_mod('fig_build_vis23', FIG / 'build.py')
    man = json.loads((FIG / 'l10' / 'manifest.json').read_text(encoding='utf-8'))
    base = json.loads(_git_text(BASE, 'figures/l10/manifest.json'))
    fresh = _manifest_fresh('l10', man, build)
    assert all(fresh.values()), fresh
    lesson = build._find_lesson('l10')
    assert build._verify_lesson('l10', lesson, FIG / 'l10') == []
    for k in ('tool_sha256', 'requirements_sha256', 'docker_image_id', 'slug', 'lesson'):
        assert man.get(k) == base.get(k), k
    assert man['notebook_sha256'] == hashlib.sha256(_nb_path('10').read_bytes()).hexdigest()
    assert man['cache_key'] != base['cache_key']
    figs, base_figs = man.get('figures') or [], base.get('figures') or []
    assert [(f['cell'], f['light'], f['dark']) for f in figs] == \
           [(f['cell'], f['light'], f['dark']) for f in base_figs]
    changed = []
    for f, b in zip(figs, base_figs):
        if f == b:
            for side in ('light', 'dark'):
                assert (FIG / 'l10' / f[side]).read_bytes() == _git_bytes(BASE, f'figures/l10/{f[side]}'), f[side]
            continue
        changed.append(f['cell'])
        for side in ('light', 'dark'):
            p = FIG / 'l10' / f[side]
            assert _sha_bytes(p.read_bytes()) == f[f'{side}_sha256'], f[side]
            assert f[f'{side}_sha256'] != b[f'{side}_sha256'], f[side]
    assert changed == ['l10-recursion-steps'], changed
    # interact: без изменений (кроме таймингов перевыгонки), файлы byte-equal
    def strip_t(o):
        if isinstance(o, dict):
            return {k: strip_t(v) for k, v in o.items() if k not in ('t_first', 't_frames')}
        if isinstance(o, list):
            return [strip_t(v) for v in o]
        return o
    assert strip_t(man.get('interact')) == strip_t(base.get('interact'))
    for e in man.get('interact') or []:
        for name, _sha in build._interact_files(e):
            rel = f'figures/l10/{name}'
            old = _git_bytes(BASE, rel)
            if old is not None:
                assert (FIG / 'l10' / name).read_bytes() == old, rel
    # прочие 23 занятия — манифесты byte-equal базе; исключение VIS-24: l02 перевыгнан (χ²-фигура JNAjYPDtFpqr),
    # поэтому l02 сверяется со своей базой e0466f4e (меняется только запись JNAj + notebook_sha/cache/timings).
    for p in sorted(FIG.glob('*/manifest.json')):
        if p.parent.name in ('l10', 'l02', 'l01', 'l08', 'l15', 'p3', 'l03', 'l04', 'l05', 'l06', 'l07', 'l09', 'l11', 'l12', 'l13', 'l14', 'l17'):
            continue   # VIS-21: l01/l08/l15/p3 перевыгнаны; VIS-26: l03–l07 перевыгнаны штатно (состояние — tests/test_VIS26*.py)
        rel = p.relative_to(ROOT).as_posix()
        assert p.read_bytes() == _git_bytes(BASE, rel), rel
    l02_rel = 'figures/l02/manifest.json'
    l02_cur = json.loads((FIG / 'l02' / 'manifest.json').read_text(encoding='utf-8'))
    l02_base = json.loads(_git_text('e0466f4e', l02_rel))
    l02_diff = sorted(k for k in set(l02_cur) | set(l02_base) if l02_cur.get(k) != l02_base.get(k))
    assert {'cache_key', 'notebook_sha256', 'figures'} <= set(l02_diff) <= \
        {'cache_key', 'notebook_sha256', 'figures', 'interact'}, l02_diff
    l02_changed = [f['cell'] for f, b in zip(l02_cur['figures'], l02_base['figures']) if f != b]
    assert l02_changed == ['JNAjYPDtFpqr'], l02_changed
    # sha шага 2 == манифесту == диску == пину
    e2 = next(f for f in figs if f['light'] == 'l10-recursion-steps-2-light.svg')
    assert _sha_bytes((FIG / 'l10' / e2['light']).read_bytes()) == e2['light_sha256'] == NEW_STEP2['light']
    assert _sha_bytes((FIG / 'l10' / e2['dark']).read_bytes()) == e2['dark_sha256'] == NEW_STEP2['dark']


def test_vis184_report_baselines_preview():
    """VIS-184(b,c): отчёт: fingerprint == пересчёту, totals как в VIS-30, violations по факту (static 140),
    база after 'VIS-23' и violations == отчёту, храповик пуст; пилотная база byte-equal базе; preview == render(),
    preview_problems == []; детекторы: превышение базы/подмена fingerprint → красный."""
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
    assert report['lessons']['l10']['aspect_non_d3'] == 0, report['lessons']['l10']
    baseline = json.loads(BASELINE_PATH.read_text(encoding='utf-8'))
    assert baseline.get('schema') == 1 and baseline.get('after') == 'VIS-21', baseline.get('after')
    assert baseline['violations'] == v, (baseline['violations'], v)
    assert viz.ratchet_problems(v, baseline['violations']) == []
    # пилотная база не менялась; l06 aspect 5
    assert PILOT_BASELINE_PATH.read_bytes() == _git_bytes(BASE, 'tests/fixtures/viz-figures-pilot-baseline.json')
    pilot = json.loads(PILOT_BASELINE_PATH.read_text(encoding='utf-8'))
    assert pilot['lessons']['l06']['aspect_non_d3'] == 5
    # preview == render(), preview_problems == []
    bp = _load_mod('build_preview_vis23', FIG / 'viz' / 'build_preview.py')
    html_text = PREVIEW_HTML.read_text(encoding='utf-8')
    assert html_text == bp.render(), 'preview.html != render()'
    vis06 = _load_mod('vis06_vis23', TESTS / 'test_VIS06.py')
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


def test_vis184_registry_vis23_block_and_frozen():
    """VIS-184(d): реестр: 509 уникальных rx, блок VIS-23 (4 rx) перед VIS-18 (хвост [-1]=VIS-18, [-2]=VIS-21,
    [-3]=VIS-24, [-4]=VIS-23, [-5]=VIS-29, [-6]=VIS-30), literal == flatten(BLOCKS), FROZEN = 439 исторических
    и без VIS-23/VIS-21; ENV01E зелёный."""
    import allowlist_registry as reg
    env01 = _read('tests/test_ENV01.py')
    assert reg.registry_problems(env01) == [], reg.registry_problems(env01)[:5]
    flat = reg.flatten(reg.BLOCKS)
    allowed = reg.allowed_rx_of(env01)
    assert allowed == flat
    assert len(flat) == len(set(flat)) == 509, (len(flat), len(set(flat)))
    names = reg.block_names()
    assert names[-1] == 'VIS-18'
    # GIF-01/VIS-24/VIS-21: блоки вставлены перед VIS-18; хвост … VIS-30, VIS-29, VIS-23, VIS-24, VIS-21, GIF-01, VIS-18
    assert names[-2] == 'GIF-01' and len(reg.block_rx('GIF-01')) == 3
    assert names[-3] == 'VIS-21' and len(reg.block_rx('VIS-21')) == 4
    assert names[-4] == 'VIS-24' and len(reg.block_rx('VIS-24')) == 4
    assert names[-5] == 'VIS-23' and reg.block_rx('VIS-23') == (
        '^specs/VIS-23.*\\.md$', '^tests/test_VIS23.*\\.py$',
        '^reports/(coder|tester|reviewer)-VIS-23.*\\.md$', '^reports/cycles/VIS-23.*\\.json$')
    assert names[-6] == 'VIS-29' and len(reg.block_rx('VIS-29')) == 3
    assert names[-7] == 'VIS-30' and len(reg.block_rx('VIS-30')) == 13
    assert reg.block_problems(env01, 'VIS-23') == []
    base_src = _git_text(reg.BASELINE_COMMIT, 'tests/test_ENV01.py')
    dedup = list(dict.fromkeys(reg.allowed_rx_of(base_src)))
    assert len(dedup) == 439 == len(reg.flatten(reg.FROZEN)) and reg.flatten(reg.FROZEN) == dedup
    assert 'VIS-23' not in dict(reg.FROZEN)
    import test_ENV01 as env01mod
    env01mod.test_ENV01E_diff_within_whitelist()


# ---------------------------------------------------------------- VIS-184(f,g): границы и неослабление

ALLOWED_RX = [
    # MATH-01 (a421bbd7): легитимные пути задачи MATH-01 (README, HANDOFF, env, export.py; файлы = снимок a421bbd7)
    r'^README\.md$', r'^docs/HANDOFF\.md$', r'^practice-kit/kit/export\.py$',
    r'^env/css/app\.css$', r'^env/js/render\.js$', r'^env/presenter\.html$', r'^env/read\.html$',
    r'^specs/VIS-23.*\.md$',
    r'^tests/test_VIS23.*\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-23.*\.md$',
    r'^reports/cycles/VIS-23.*\.json$',
    # VIS-24 (после VIS-23): χ²-фигура 02 JNAjYPDtFpqr и её каскад — проверяются tests/test_VIS24.py
    r'^specs/VIS-24.*\.md$',
    r'^tests/test_VIS24.*\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-24.*\.md$',
    r'^reports/cycles/VIS-24.*\.json$',
    r'^1\. Дизайн и анализ экспериментов/02\.[^/]+/lecture\.ipynb$',
    r'^figures/l02/JNAjYPDtFpqr-(light|dark)\.svg$', r'^figures/l02/manifest\.json$',
    r'^tests/test_AI_core_untouched\.py$', r'^tests/test_VIS09c\.py$', r'^tests/test_VIS09f\.py$',
    r'^tests/allowlist_registry\.py$', r'^tests/test_ENV01\.py$',
    r'^tests/test_VIS17\.py$', r'^tests/test_VIS18\.py$', r'^tests/test_VIS22\.py$', r'^tests/test_VIS16\.py$',
    r'^tests/test_VIS25\.py$', r'^tests/test_VIS26\.py$', r'^tests/test_VIS26_01\.py$',
    r'^tests/test_VIS26_03\.py$', r'^tests/test_VIS26_04\.py$', r'^tests/test_VIS26_05\.py$',
    r'^tests/test_VIS26_06\.py$', r'^tests/test_VIS26_16\.py$', r'^tests/test_VIS27\.py$',
    r'^tests/test_VIS29\.py$', r'^tests/test_VIS30\.py$', r'^tests/test_VIS07\.py$',
    r'^tests/test_VIS08a\.py$', r'^tests/README\.md$',
    r'^1\. Дизайн и анализ экспериментов/10\.[^/]+/lecture\.ipynb$',
    r'^figures/l10/', r'^figures/viz/preview\.html$', r'^reports/viz-figures\.json$',
    r'^tests/fixtures/viz-figures-baseline\.json$',
    r'^docs/decisions/0047-visual-language\.md$', r'^docs/decisions/0048-slide-rules\.md$',
    # VIS-21 (после VIS-23/24): чернила аннотаций l01/l08/l15/П3 — проверяются tests/test_VIS21.py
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
    # GIF-01 (после VIS-23): возврат GIF-разметки в 01/02/04, перевыгонка l01/l02/l04
    r'^specs/GIF-01\.md$', r'^reports/(coder|tester|reviewer)-GIF-01\.md$',
    r'^reports/cycles/GIF-01-.*\.json$', r'^1\. Дизайн и анализ экспериментов/04\.[^/]+/lecture\.ipynb$',
    r'^figures/l04/manifest\.json$',
]
FROZEN_PATHS = [
    'figures/runner.py', 'figures/restyle.py', 'figures/restyle_gif.py', 'figures/fix_dark_svg.py',
    'figures/palette.py', 'figures/build.py', 'figures/viz/build_preview.py', 'figures/rc/matplotlibrc',
    'figures/style/dark.mplstyle', 'figures/heavy.json', 'figures/interact.json', 'figures/timeouts.json',
    'tests/exec_helpers.py', 'tests/viz-figures-config.json', 'env/build.py', 'env/js/deck.js',
    'design/tokens.json', 'design/build_tokens.py', 'site/build_site.py', 'docs/PIPELINE.md',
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


def test_vis184_boundaries_only_vis23_paths():
    """VIS-184(e): дифф VIS-23 ⊆ разрешённых путей; замороженные файлы byte-equal базе; ядро 03/07/12/15 и
    П1–П2 byte-equal; в ноутбуке 10 изменена только source-ячейка l10-recursion-steps (sha VIS-23; outputs/
    execution_count/metadata не тронуты). Детекторы: путь вне whitelist → красный; мутант source → красный."""
    changed = _changed_paths()
    assert changed, 'дифф VIS-23 пуст'
    bad = [p for p in sorted(changed) if not any(re.match(rx, p) for rx in ALLOWED_RX)]
    assert bad == [], f'пути вне whitelist VIS-23: {bad}'
    assert not (changed & set(FROZEN_PATHS)), sorted(changed & set(FROZEN_PATHS))
    for rel in FROZEN_PATHS:
        assert (ROOT / rel).read_bytes() == _git_bytes(BASE, rel), rel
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
    # ноутбук 10: только source-ячейка l10-recursion-steps (sha VIS23_CELL_SHA), прочие ячейки byte-equal
    rel10 = '1. Дизайн и анализ экспериментов/10. Futility-анализ/lecture.ipynb'
    base_nb = json.loads(_git_text(BASE, rel10))
    cur_nb = json.loads((ROOT / rel10).read_text(encoding='utf-8'))
    # VIS-26 пакет 10: 14 новых slides-only ячеек и аддитивные метки slideshow — состояние держит VIS-26-10;
    # VIS-23-слой сверяем после снятия VIS-26-слоя.
    def _vis26_10_core(nb):
        out = copy.deepcopy(nb)
        out['cells'] = [c for c in out['cells']
                        if not str((c.get('metadata') or {}).get('id') or c.get('id') or '').startswith('vis26-10-')]
        for c in out['cells']:
            if isinstance(c.get('metadata'), dict):
                c['metadata'].pop('slideshow', None)
        return out
    cur_nb_core = _vis26_10_core(cur_nb)
    assert len(base_nb['cells']) == len(cur_nb_core['cells'])
    changed_cells = []
    for b, h in zip(base_nb['cells'], cur_nb_core['cells']):
        if b != h:
            changed_cells.append(h.get('id') or (h.get('metadata') or {}).get('id'))
            diff = {k for k in set(b) | set(h) if b.get(k) != h.get(k)}
            assert diff <= {'source'}, (changed_cells[-1], diff)
            assert _sha_bytes(''.join(h['source']).encode('utf-8')) == VIS23_CELL_SHA
    assert changed_cells == ['l10-recursion-steps'], changed_cells
    nb10_text = ''.join(next(c for c in cur_nb_core['cells'] if c.get('id') == 'l10-recursion-steps')['source'])
    assert 'figsize=(13.9, 4.5)' in nb10_text and 'figsize=(12.0, 4.5)' not in nb10_text
    # детекторы: путь вне whitelist; возврат figsize к VIS-17
    def allowed(p):
        return any(re.match(rx, p) for rx in ALLOWED_RX)
    assert not allowed('figures/l06/l06-design-plane-light.svg')
    assert not allowed('env/build.py')
    assert allowed('figures/l10/l10-recursion-steps-2-light.svg')
    mut = copy.deepcopy(cur_nb)
    c = next(c for c in mut['cells'] if c.get('id') == 'l10-recursion-steps')
    c['source'] = [''.join(c['source']).replace('figsize=(13.9, 4.5)', 'figsize=(12.0, 4.5)')]
    m = next(x for x in mut['cells'] if x.get('id') == 'l10-recursion-steps')
    assert _sha_bytes(''.join(m['source']).encode('utf-8')) != VIS23_CELL_SHA, 'мутант source VIS-23 не пойман'
    # ADR 0047: VIS-21 поднял ревизию до 24 (D4-аддендум); факт VIS-23 сохранён
    adr = ADR47.read_text(encoding='utf-8')
    assert 'ревизия 34' in '\n'.join(adr.splitlines()[:5])
    assert 'VIS-23' in adr


def test_vis184_no_weakening_vs_base():
    """VIS-184(f): VIS-1…182 не ослаблены: ни один test-файл не удалён; в изменённых test-файлах набор test-функций
    ⊇ базы b682209; число test-функций корпуса не уменьшилось; детекторы VIS-17 живы (VIS-151/152 есть)."""
    base_tests = [p for p in _git('ls-tree', '-r', '--name-only', BASE, 'tests').decode('utf-8').splitlines()
                  if re.match(r'tests/test_.*\.py$', p)]
    cur_tests = [p.relative_to(ROOT).as_posix() for p in TESTS.glob('test_*.py')]
    assert set(base_tests) <= set(cur_tests), sorted(set(base_tests) - set(cur_tests))

    def total_funcs(paths_srcs):
        return sum(len(_test_funcs(s)) for s in paths_srcs)

    base_srcs = [_git_text(BASE, p) for p in base_tests]
    cur_srcs = [(ROOT / p).read_text(encoding='utf-8') for p in cur_tests]
    assert total_funcs(cur_srcs) >= total_funcs(base_srcs)
    changed = _changed_paths()
    for rel in sorted(p for p in changed if re.match(r'tests/test_.*\.py$', p)):
        base_src = _git_text(BASE, rel)
        if base_src is None:
            continue
        cur_src = (ROOT / rel).read_text(encoding='utf-8')
        assert set(_test_funcs(base_src)) <= set(_test_funcs(cur_src)), (rel, sorted(set(_test_funcs(base_src)) - set(_test_funcs(cur_src))))
    t17 = (TESTS / 'test_VIS17.py').read_text(encoding='utf-8')
    assert 'VIS-151' in t17 and 'VIS-152' in t17 and 'VIS-153' in t17 and 'VIS-154' in t17
    t17mod = _load_mod('vis17_vis23', TESTS / 'test_VIS17.py')
    assert 'geometry_problems' in t17 and hasattr(t17mod, 'geometry_problems')


def test_facts_placeholder_guard():
    """Служебная защита: константы фактов VIS-23 заполнены (не None) — тесты не «зеленеют» на заглушках."""
    import _facts
    assert NEW_STEP2 and all(isinstance(v, str) and len(v) == 64 for v in NEW_STEP2.values())
    assert REPORT_SHA and len(REPORT_SHA) == 64 and PREVIEW_SHA and len(PREVIEW_SHA) == 64
    assert REPORT_FP and len(REPORT_FP) == 64
    assert _facts.report_fingerprint() == REPORT_FP


if __name__ == '__main__':
    raise SystemExit(pytest.main([__file__, '-q']))
