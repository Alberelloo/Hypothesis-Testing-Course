"""VIS-06 — пилот фигур лекций 06/07/09: превью, попилотная база и храповик (без правки TOOL_FILES).

Постановка — specs/VIS-06.md. Инварианты:

  VIS-17  структурный + исполняемость  свежесть 3 пилотных манифестов: tool/notebook/requirements sha256
                                       равны источникам; build.py --verify OK (без docker — skip).
  VIS-18  контентный (fast, два JSON)  попилотный храповик: по всем 5 критериям каждого слага число из
                                       reports/viz-figures.json ≤ базы; детектор — завышение → красный.
  VIS-50  структурный + детектор       дифф задачи не трогает TOOL_FILES и figures/<slug>/; tool_sha256
                                       всех 24 манифестов = _env_hashes(занятие)[2]; байт TOOL_FILES меняет хеш.
  VIS-51  структурный                 preview.html: пары light/dark всех фигур пилота, src локальны и
                                       существуют, внешних URL и JS нет; генератор детерминирован.
  VIS-52  структурный                  figures/viz/ без manifest.json и interact/; глоб манифестов = 24.
  VIS-53  контентный                   чужие цвета пилота из отчёта = документированному множеству.
  VIS-54  структурный                  границы диффа START..<закрывающий> ⊆ «Разрешённые пути», «Не входит» нет.

Числа — только из reports/viz-figures.json и манифестов; канонический детектор VIS-05 не переписывается.
"""
import copy
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

import pytest

from exec_helpers import ROOT

FIG = ROOT / 'figures'
BUILD_PY = FIG / 'build.py'
VIZ_DIR = FIG / 'viz'
PREVIEW_SCRIPT = VIZ_DIR / 'build_preview.py'
PREVIEW_HTML = VIZ_DIR / 'preview.html'
BASELINE_PATH = ROOT / 'tests' / 'fixtures' / 'viz-figures-pilot-baseline.json'
REPORT_PATH = ROOT / 'reports' / 'viz-figures.json'
MODULE_PATH = Path(__file__).resolve()

PILOT_SLUGS = ('l06', 'l07', 'l09')
# VIS-08a: превью расширено на пакет 01/02/04/05 (Т.8/Т.9 specs/VIS-08.md) — пары light/dark этих манифестов тоже
# входят в preview.html; пилотная база VIS-18 по-прежнему только PILOT_SLUGS.
PREVIEW_SLUGS = ('l01', 'l02', 'l04', 'l05') + PILOT_SLUGS
SLUG_RX = re.compile(r'^(l\d{2}|p\d)$')
MANIFEST_SLUGS = 24
SCHEMA = 1
# 5 критериев VIS-05/16 в разрезе одного занятия; пары static/interact проверяются по компонентам.
PILOT_CRITERIA_KEYS = (
    'kegel_violations',
    'foreign_color_figures', 'foreign_color_interact',
    'aspect_non_d3', 'aspect_non_d3_interact',
    'duplicate_static_interact',
    'missing_paragraph',
)
PILOT_COUNT_KEYS = ('static_figures', 'static_svg', 'interact_sets', 'interact_svg_pairs')
TOOL_FILES = [
    'figures/runner.py',
    'figures/restyle.py',
    'figures/palette.py',
    'figures/rc/matplotlibrc',
    'figures/style/dark.mplstyle',
    'figures/heavy.json',
    'figures/interact.json',
    'figures/timeouts.json',
    'tests/exec_helpers.py',
]


# ---------------------------------------------------------------- общие помощники

def _sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 16), b''):
            h.update(chunk)
    return h.hexdigest()


def _load_build():
    spec = importlib.util.spec_from_file_location('figures_build_vis06', str(BUILD_PY))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_preview():
    spec = importlib.util.spec_from_file_location('build_preview_vis06', str(PREVIEW_SCRIPT))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def pilot_manifests():
    """{slug: manifest | None} по трём пилотным манифестам."""
    out = {}
    for slug in PILOT_SLUGS:
        path = FIG / slug / 'manifest.json'
        out[slug] = json.loads(path.read_text(encoding='utf-8')) if path.is_file() else None
    return out


def preview_manifests():
    """{slug: manifest | None} для превью VIS-51: пакет 01/02/04/05 (VIS-08a) + пилот 06/07/09."""
    out = {}
    for slug in PREVIEW_SLUGS:
        path = FIG / slug / 'manifest.json'
        out[slug] = json.loads(path.read_text(encoding='utf-8')) if path.is_file() else None
    return out


def load_baseline():
    assert BASELINE_PATH.is_file(), 'нет tests/fixtures/viz-figures-pilot-baseline.json (VIS-18)'
    return json.loads(BASELINE_PATH.read_text(encoding='utf-8'))


def load_report():
    assert REPORT_PATH.is_file(), 'нет reports/viz-figures.json (VIS-05)'
    return json.loads(REPORT_PATH.read_text(encoding='utf-8'))


# ---------------------------------------------------------------- VIS-17: свежесть пилотных манифестов

def pilot_freshness_problems(manifests, build):
    """VIS-17: 3 пилотных манифеста свежие — tool/notebook/requirements sha256 = источникам, cache_key и файлы."""
    problems = []
    req_path = ROOT / 'tests' / 'requirements-tests.txt'
    for slug in PILOT_SLUGS:
        manifest = manifests.get(slug)
        if manifest is None:
            problems.append(f'{slug}: нет манифеста figures/{slug}/manifest.json')
            continue
        lesson = build._find_lesson(slug)
        nb_sha, req_sha, tool_sha = build._env_hashes(lesson)
        nb_path = build._nb_path(lesson)
        if manifest.get('slug') != slug:
            problems.append(f'{slug}: slug в манифесте {manifest.get("slug")!r}')
        if manifest.get('tool_sha256') != tool_sha:
            problems.append(f'{slug}: tool_sha256 != _env_hashes(занятие)[2]')
        if manifest.get('notebook_sha256') != nb_sha:
            problems.append(f'{slug}: notebook_sha256 != _env_hashes(занятие)[0]')
        if manifest.get('notebook_sha256') != _sha256(nb_path):
            problems.append(f'{slug}: notebook_sha256 != sha256(ноутбука) (ENV-1)')
        if manifest.get('requirements_sha256') != req_sha:
            problems.append(f'{slug}: requirements_sha256 != sha256(requirements-tests.txt)')
        if manifest.get('requirements_sha256') != _sha256(req_path):
            problems.append(f'{slug}: requirements_sha256 != sha256(tests/requirements-tests.txt)')
        docker_id = manifest.get('docker_image_id') or ''
        if manifest.get('cache_key') != build._cache_key(nb_sha, req_sha, tool_sha, docker_id):
            problems.append(f'{slug}: cache_key не сходится с хешами манифеста')
        if not build._manifest_ok(FIG / slug / 'manifest.json', manifest.get('cache_key')):
            problems.append(f'{slug}: _manifest_ok — файлы фигур/кадров манифеста не на месте')
    return problems


def test_inv_vis17_pilot_manifests_are_fresh():
    """VIS-17: ровно 3 пилотных манифеста, у каждого tool/notebook/requirements sha256 = источникам."""
    build = _load_build()
    manifests = pilot_manifests()
    assert all(manifests[slug] is not None for slug in PILOT_SLUGS)
    assert sorted(p.parent.name for p in FIG.glob('*/manifest.json') if SLUG_RX.fullmatch(p.parent.name)) == \
        sorted([f'l{n:02d}' for n in range(1, 18)] + [f'p{n}' for n in range(1, 8)])
    problems = pilot_freshness_problems(manifests, build)
    assert problems == [], problems


def test_inv_vis17_detector_tampered_pilot_manifest_caught():
    """VIS-17, детектор: подмена tool/notebook/requirements sha256, cache_key или пропажа манифеста — нарушение."""
    build = _load_build()
    manifests = pilot_manifests()
    assert pilot_freshness_problems(manifests, build) == []
    base = manifests['l06']
    for key in ('tool_sha256', 'notebook_sha256', 'requirements_sha256'):
        bad = copy.deepcopy(manifests)
        bad['l06'] = dict(base, **{key: '0' * 64})
        hits = pilot_freshness_problems(bad, build)
        assert any(key in p for p in hits), (key, hits)
    bad = copy.deepcopy(manifests)
    bad['l06'] = dict(base, cache_key='0' * 64)
    assert any('cache_key' in p for p in pilot_freshness_problems(bad, build))
    missing = copy.deepcopy(manifests)
    missing['l07'] = None
    assert any('l07' in p for p in pilot_freshness_problems(missing, build))


@pytest.mark.parametrize('slug', PILOT_SLUGS)
def test_inv_vis17_verify_ok_without_rerun(slug):
    """VIS-17 (исполняемость): `figures/build.py --verify` OK для l06/l07/l09 (нужен docker; без docker — skip,
    как test_ENV28/test_VIS02b)."""
    if not shutil.which('docker'):
        pytest.skip('build.py --verify сверяет id docker-образа (нужен docker)')
    r = subprocess.run([sys.executable, str(BUILD_PY), '--lesson', slug, '--verify'],
                       cwd=str(ROOT), capture_output=True, timeout=300)
    out = (r.stdout + r.stderr).decode('utf-8', errors='replace')
    assert r.returncode == 0, f'{slug}: {out}'


# ---------------------------------------------------------------- VIS-18: попилотный храповик

def pilot_ratchet_problems(report, baseline):
    """VIS-18: для каждого пилотного слага и каждого из 5 критериев (по компонентам) отчёт ≤ базы."""
    problems = []
    if baseline.get('schema') != SCHEMA:
        problems.append(f'schema базы {baseline.get("schema")!r} != {SCHEMA}')
    if sorted(baseline.get('lessons') or {}) != sorted(PILOT_SLUGS):
        problems.append(f'база: занятия {sorted(baseline.get("lessons") or {})} != {sorted(PILOT_SLUGS)}')
    lessons = report.get('lessons') or {}
    base_lessons = baseline.get('lessons') or {}
    for slug in PILOT_SLUGS:
        cur = lessons.get(slug)
        base = base_lessons.get(slug)
        if cur is None or base is None:
            problems.append(f'{slug}: нет раздела в отчёте или базе')
            continue
        for key in PILOT_CRITERIA_KEYS:
            if key not in cur or key not in base:
                problems.append(f'{slug}.{key}: нет в отчёте или базе')
                continue
            if not isinstance(cur[key], int) or not isinstance(base[key], int):
                problems.append(f'{slug}.{key}: не целое ({cur[key]!r} / {base[key]!r})')
            elif cur[key] > base[key]:
                problems.append(f'{slug}.{key}: {cur[key]} > базы {base[key]}')
    return problems


def test_inv_vis18_pilot_ratchet_not_above_baseline():
    """VIS-18: по каждому пилотному слагу и критерию число из отчёта ≤ попилотной базы (сейчас равенство)."""
    report = load_report()
    baseline = load_baseline()
    assert baseline['schema'] == SCHEMA
    assert baseline['pilot_slugs'] == list(PILOT_SLUGS)
    for slug in PILOT_SLUGS:
        for key in PILOT_COUNT_KEYS:
            assert isinstance(baseline['lessons'][slug][key], int), (slug, key)
    problems = pilot_ratchet_problems(report, baseline)
    assert problems == [], problems
    # попилотная база — срез отчёта (числа Ф.1; ре-бейзлайн VIS-07: новые фигуры 06/07/09): 7 критериев + 4 счётчика
    for slug in PILOT_SLUGS:
        assert set(baseline['lessons'][slug]) == set(PILOT_CRITERIA_KEYS) | set(PILOT_COUNT_KEYS), \
            (slug, sorted(baseline['lessons'][slug]))
        for key in PILOT_CRITERIA_KEYS + PILOT_COUNT_KEYS:
            assert baseline['lessons'][slug][key] == report['lessons'][slug][key], (slug, key)


def test_inv_vis18_detector_inflated_pilot_violation_caught():
    """VIS-18, детектор: рост нарушения в отчёте или заниженная база → красный; падение — зелёный."""
    report = load_report()
    baseline = load_baseline()
    assert pilot_ratchet_problems(report, baseline) == []
    for slug in PILOT_SLUGS:
        for key in PILOT_CRITERIA_KEYS:
            inflated = copy.deepcopy(report)
            inflated['lessons'][slug][key] += 1
            assert pilot_ratchet_problems(inflated, baseline), (slug, key)
            lowered = copy.deepcopy(report)
            lowered['lessons'][slug][key] -= 1
            assert pilot_ratchet_problems(lowered, baseline) == [], (slug, key)
            low_base = copy.deepcopy(baseline)
            low_base['lessons'][slug][key] -= 1
            assert pilot_ratchet_problems(report, low_base), (slug, key)


# ---------------------------------------------------------------- VIS-50: граница инструмента

def _git(*args, cwd=ROOT):
    try:
        r = subprocess.run(['git', *args], cwd=cwd, capture_output=True)
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


def _paths(base, end=None, cwd=ROOT):
    if end is not None:
        out = _git('diff', '--name-only', base, end, cwd=cwd)
        if out is None:
            return None
        return [ln for ln in out.decode('utf-8').splitlines() if ln]
    diff = _git('diff', '--name-only', base, cwd=cwd)
    untracked = _git('ls-files', '--others', '--exclude-standard', cwd=cwd)
    if diff is None or untracked is None:
        return None
    return sorted({ln for ln in diff.decode('utf-8').splitlines()
                   + untracked.decode('utf-8').splitlines() if ln})


def test_inv_vis50_tool_files_and_figure_dirs_untouched():
    """VIS-50: TOOL_FILES не в диффе задачи, figures/<slug>/ не в диффе; tool_sha256 24 манифестов = источникам."""
    build = _load_build()
    assert build.TOOL_FILES == TOOL_FILES
    task = _task_paths()
    if task is None:
        pytest.skip('нет git-объектов для диффа VIS-06')
    assert task, 'дифф VIS-06 пуст — граничный тест не проверил бы ничего'
    tool_hits = [p for p in task if p in TOOL_FILES]
    slug_hits = [p for p in task if re.match(r'^figures/(l\d{2}|p\d)/', p)]
    assert tool_hits == [], f'TOOL_FILES изменены: {tool_hits}'
    assert slug_hits == [], f'фигуры/манифесты перевыгнаны: {slug_hits}'
    manifests = sorted(p for p in FIG.glob('*/manifest.json') if SLUG_RX.fullmatch(p.parent.name))
    assert len(manifests) == MANIFEST_SLUGS, [p.as_posix() for p in manifests]
    problems = []
    for path in manifests:
        manifest = json.loads(path.read_text(encoding='utf-8'))
        lesson = build._find_lesson(manifest['slug'])
        tool_sha = build._env_hashes(lesson)[2]
        if manifest.get('tool_sha256') != tool_sha:
            problems.append(f'{path.parent.name}: tool_sha256 != _env_hashes(занятие)[2]')
    assert problems == [], problems


def test_inv_vis50_detector_tool_byte_change_changes_hash(monkeypatch, tmp_path):
    """VIS-50, детектор: изменённый байт TOOL_FILES-файла меняет `_env_hashes(занятие)[2]` (на копии дерева)."""
    build = _load_build()
    for rel in TOOL_FILES:
        src = ROOT / rel
        dst = tmp_path / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(src.read_bytes())
    req = tmp_path / 'tests' / 'requirements-tests.txt'
    req.parent.mkdir(parents=True, exist_ok=True)
    req.write_bytes((ROOT / 'tests' / 'requirements-tests.txt').read_bytes())
    lesson = tmp_path / 'lesson'
    lesson.mkdir()
    (lesson / 'lecture.ipynb').write_bytes(b'{"cells": []}\n')
    real_tool_sha = build._env_hashes(build._find_lesson('l06'))[2]
    monkeypatch.setattr(build, 'ROOT', tmp_path)
    _, _, before = build._env_hashes(lesson)
    assert before == real_tool_sha
    target = tmp_path / 'figures' / 'runner.py'
    target.write_bytes(target.read_bytes() + b'\n')
    _, _, after = build._env_hashes(lesson)
    assert after != before, 'изменённый байт TOOL_FILES не изменил tool_sha256'
    assert build.TOOL_FILES == TOOL_FILES


def test_inv_vis50_detector_tool_paths_are_forbidden():
    """VIS-50, детектор списков: каждый TOOL_FILES и файл figures/<slug>/ — из «Не входит»."""
    for path in TOOL_FILES + ['figures/l06/manifest.json', 'figures/l06/b11-weekly-light.svg']:
        assert in_forbidden([path]), path
        assert outside_allowed([path]), path


# ---------------------------------------------------------------- VIS-51: превью

class _ImgCollector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.srcs = []

    def handle_starttag(self, tag, attrs):
        if tag == 'img':
            for name, val in attrs:
                if name == 'src' and val:
                    self.srcs.append(val)


def preview_problems(html_text, preview_dir, manifests):
    """VIS-51: пары light/dark всех фигур переданных манифестов, src относительные и ведут в существующие файлы,
    без URL/JS; лишние <img> — только вне пар всех манифестов `figures/*/manifest.json` (VIS-08a расширил превью
    на 01–05 + пилот: вызов с подмножеством пилота не считает пары пакета лишними, а случайный src — по-прежнему ловит)."""
    problems = []
    preview_dir = Path(preview_dir)
    if 'http://' in html_text or 'https://' in html_text:
        problems.append('в preview.html есть внешний URL http(s)')
    if re.search(r'<script\b', html_text, re.I):
        problems.append('в preview.html есть <script> (страница статичная, без JS)')
    parser = _ImgCollector()
    parser.feed(html_text)
    if not parser.srcs:
        problems.append('нет ни одного <img src>')
    expected = set()
    for slug, manifest in manifests.items():
        if manifest is None:
            problems.append(f'{slug}: нет манифеста')
            continue
        for fig in manifest.get('figures') or []:
            expected.add((preview_dir / '..' / slug / fig['light']).resolve())
            expected.add((preview_dir / '..' / slug / fig['dark']).resolve())
    known = set(expected)
    for path in (Path(preview_dir) / '..').glob('*/manifest.json'):
        if not SLUG_RX.fullmatch(path.parent.name):
            continue
        try:
            manifest = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        for fig in manifest.get('figures') or []:
            for key in ('light', 'dark'):
                known.add((preview_dir / '..' / path.parent.name / fig[key]).resolve())
    refs = set()
    for src in parser.srcs:
        if re.match(r'^[A-Za-z][A-Za-z0-9+.-]*:', src) or src.startswith('//') or src.startswith('/'):
            problems.append(f'не относительный src: {src!r}')
            continue
        resolved = (preview_dir / src).resolve()
        if not resolved.is_file():
            problems.append(f'файл не существует: {src!r}')
            continue
        refs.add(resolved)
    if len(parser.srcs) != len(refs):
        problems.append(f'повтор <img>: {len(parser.srcs)} тегов, {len(refs)} уникальных файлов')
    missing = sorted(str(p) for p in expected - refs)
    extra = sorted(str(p) for p in refs - known)
    if missing:
        problems.append(f'нет <img> для файлов манифестов: {missing}')
    if extra:
        problems.append(f'лишние <img> вне пар манифестов: {extra}')
    for slug, manifest in manifests.items():
        if manifest is None:
            continue
        for fig in manifest.get('figures') or []:
            for key in ('light', 'dark'):
                target = (preview_dir / '..' / slug / fig[key]).resolve()
                if target not in refs:
                    problems.append(f'{slug}/{fig["cell"]}: нет пары {key}')
    return problems


def test_inv_vis51_preview_pairs_local_and_files_exist():
    """VIS-51: preview.html существует, содержит пары light/dark всех SVG-фигур пилота и пакета 01/02/04/05
    (VIS-08a), src локальны и существуют."""
    assert PREVIEW_HTML.is_file(), 'нет figures/viz/preview.html (VIS-51)'
    import _facts
    manifests = preview_manifests()
    html_text = PREVIEW_HTML.read_text(encoding='utf-8')
    # preview.html байт-в-байт базе; manifest l04 после VIS-26 пакета 4 переименовал позиционные id фигур
    # (static c7→c8, c49→c60, c75→c97) — ссылки l04 в копии текста переводим на новые имена
    problems = preview_problems(_facts.preview_text_normalized(html_text), PREVIEW_HTML.parent, manifests)
    assert problems == [], problems
    figures = sum(len(m.get('figures') or []) for m in manifests.values())
    assert figures == 77, figures          # 51 (01–05: 17+18+6+10; VIS-26: l01 +3) + 20 (пилот 06/07/09)
    svg_figures = sum(1 for m in manifests.values() for f in (m.get('figures') or [])
                      if Path(f['light']).suffix.lower() == '.svg')
    assert svg_figures == 74, svg_figures  # 48 (01–05; VIS-26: l01 +3 SVG) + 20 (пилот, 19 SVG + PNG l09)


def test_inv_vis51_preview_is_generated_deterministically():
    """VIS-51: генератор stdlib детерминирован; preview.html байт-равен его выводу."""
    import _facts
    module = _load_preview()
    first = module.render()
    second = module.render()
    assert first == second, 'генератор превью недетерминирован'
    # preview.html байт-в-байт базе; render с манифестом l04, возвращённым к базовым именам фигур
    assert PREVIEW_HTML.read_text(encoding='utf-8') == _facts.preview_render_normalized(module), \
        'preview.html устарел: пересоберите build_preview.py'


def test_inv_vis51_detector_broken_preview_caught():
    """VIS-51, детектор: пропавшая пара, внешний URL, лишняя картинка, <script> — нарушение."""
    import _facts
    manifests = preview_manifests()
    html_text = _facts.preview_text_normalized(PREVIEW_HTML.read_text(encoding='utf-8'))
    assert preview_problems(html_text, PREVIEW_HTML.parent, manifests) == []
    dark = '../l06/b11-weekly-dark.svg'
    assert dark in html_text
    needle = f'<img src="{dark}"'
    broken = '\n'.join(ln for ln in html_text.splitlines() if needle not in ln)
    assert broken != html_text
    assert preview_problems(broken, PREVIEW_HTML.parent, manifests)
    external = html_text.replace(dark, 'https://example.com/x.svg', 1)
    assert preview_problems(external, PREVIEW_HTML.parent, manifests)
    extra = html_text.replace('</body>', '<img src="../l01/x-light.svg"></body>', 1)
    assert preview_problems(extra, PREVIEW_HTML.parent, manifests)
    # несуществующий локальный файл при том же числе <img> (замена src, а не лишняя картинка)
    missing_file = html_text.replace(dark, '../l06/b11-weekly-dark-missing.svg', 1)
    missing_problems = preview_problems(missing_file, PREVIEW_HTML.parent, manifests)
    assert any('не существует' in p for p in missing_problems), missing_problems
    script = html_text.replace('</body>', '<script>1</script></body>', 1)
    assert preview_problems(script, PREVIEW_HTML.parent, manifests)


# ---------------------------------------------------------------- VIS-52: figures/viz/ и глоб манифестов

def viz_dir_problems(viz_dir):
    """VIS-52: в figures/viz/ не должно быть manifest.json и interact/ (иначе ломается глоб VIS-01)."""
    problems = []
    viz_dir = Path(viz_dir)
    if (viz_dir / 'manifest.json').exists():
        problems.append('figures/viz/manifest.json')
    if (viz_dir / 'interact').exists():
        problems.append('figures/viz/interact/')
    return problems


def test_inv_vis52_viz_dir_does_not_break_manifest_glob():
    """VIS-52: figures/viz/ без manifest.json и interact/; glob figures/*/manifest.json и MANIFESTS VIS-01 = 24."""
    assert VIZ_DIR.is_dir()
    assert viz_dir_problems(VIZ_DIR) == []
    manifests = sorted(ROOT.glob('figures/*/manifest.json'))
    assert len(manifests) == MANIFEST_SLUGS, [p.as_posix() for p in manifests]
    from test_VIS01 import MANIFESTS as VIS01_MANIFESTS
    assert len(VIS01_MANIFESTS) == MANIFEST_SLUGS, [p.as_posix() for p in VIS01_MANIFESTS]
    assert not any(p.parent.name == 'viz' for p in VIS01_MANIFESTS)


def test_inv_vis52_detector_viz_manifest_or_interact_caught(tmp_path):
    """VIS-52, детектор: manifest.json или interact/ в figures/viz/ — нарушение; глоб без фильтра видит лишний."""
    viz = tmp_path / 'figures' / 'viz'
    viz.mkdir(parents=True)
    assert viz_dir_problems(viz) == []
    (viz / 'manifest.json').write_text('{}', encoding='utf-8')
    assert viz_dir_problems(viz)
    (viz / 'manifest.json').unlink()
    (viz / 'interact').mkdir()
    assert viz_dir_problems(viz)
    (viz / 'manifest.json').write_text('{}', encoding='utf-8')
    l06 = tmp_path / 'figures' / 'l06'
    l06.mkdir()
    (l06 / 'manifest.json').write_text('{}', encoding='utf-8')
    assert len(sorted((tmp_path / 'figures').glob('*/manifest.json'))) == 2


# ---------------------------------------------------------------- VIS-53: честные чужие цвета

def foreign_color_problems(report, baseline):
    """VIS-53: множество чужих hex пилота в отчёте == документированному (по слагу и hex); число фигур совпадает."""
    problems = []
    exceptions = baseline.get('foreign_color_exceptions')
    if not isinstance(exceptions, list):
        return ['foreign_color_exceptions должен быть списком']
    base_lessons = baseline.get('lessons') or {}
    report_lessons = report.get('lessons') or {}
    documented = {slug: set() for slug in PILOT_SLUGS}
    seen_cells = set()
    count = {slug: 0 for slug in PILOT_SLUGS}
    for entry in exceptions:
        if not isinstance(entry, dict) or not all(k in entry for k in ('slug', 'cell', 'reason', 'hexes')):
            problems.append(f'запись без slug/cell/reason/hexes: {entry!r}')
            continue
        slug = entry['slug']
        if slug not in PILOT_SLUGS:
            problems.append(f'исключение вне пилота: {slug!r}')
            continue
        if not str(entry['cell']).strip() or not str(entry['reason']).strip():
            problems.append(f'{slug}: пустой cell или reason')
        key = (slug, entry['cell'])
        if key in seen_cells:
            problems.append(f'дубль записи {key}')
        seen_cells.add(key)
        count[slug] += 1
        hexes = entry['hexes']
        if not isinstance(hexes, list) or not hexes:
            problems.append(f'{slug}/{entry["cell"]}: hexes должен быть непустым списком')
            continue
        for hex_color in hexes:
            if not isinstance(hex_color, str) or not re.fullmatch(r'#[0-9a-f]{6}', hex_color):
                problems.append(f'{slug}/{entry["cell"]}: hex не #rrggbb в нижнем регистре: {hex_color!r}')
            else:
                documented[slug].add(hex_color)
    for slug in PILOT_SLUGS:
        reported = {c.lower() for c in ((report_lessons.get(slug) or {}).get('foreign_colors') or [])}
        if reported != documented[slug]:
            problems.append(f'{slug}: недокументированные {sorted(reported - documented[slug])}, '
                            f'лишние в документе {sorted(documented[slug] - reported)}')
        expected = (base_lessons.get(slug) or {}).get('foreign_color_figures')
        if expected != count[slug]:
            problems.append(f'{slug}: фигур с чужими цветами {expected}, документировано {count[slug]}')
    return problems


def exception_cell_problems(baseline, manifests):
    """VIS-53: каждая запись исключения указывает на существующую SVG-фигуру пилотного манифеста."""
    problems = []
    for entry in baseline.get('foreign_color_exceptions') or []:
        if not isinstance(entry, dict):
            problems.append(f'запись не объект: {entry!r}')
            continue
        slug = entry.get('slug')
        manifest = manifests.get(slug)
        if manifest is None:
            problems.append(f'{slug}: нет манифеста')
            continue
        cells = {fig.get('cell'): fig for fig in manifest.get('figures') or []}
        fig = cells.get(entry.get('cell'))
        if fig is None:
            problems.append(f'{slug}: cell {entry.get("cell")!r} нет среди figures манифеста')
        elif Path(fig.get('light') or '').suffix.lower() != '.svg':
            problems.append(f'{slug}/{entry.get("cell")}: не SVG-фигура (чужие цвета считаются по SVG)')
    return problems


def test_inv_vis53_foreign_colors_equal_documented():
    """VIS-53: чужие цвета пилота из отчёта == документированному множеству базы (4 фигуры: 2+1+1)."""
    report = load_report()
    baseline = load_baseline()
    problems = foreign_color_problems(report, baseline)
    assert problems == [], problems
    cfg = json.loads((ROOT / 'tests' / 'viz-figures-config.json').read_text(encoding='utf-8'))
    assert cfg.get('allowed_extra_colors') == [], \
        'чужие цвета нельзя скрывать через allowed_extra_colors (VIS-53)'
    assert exception_cell_problems(baseline, pilot_manifests()) == []
    assert sum(1 for e in baseline['foreign_color_exceptions']) == 4
    for slug in PILOT_SLUGS:
        assert report['lessons'][slug]['foreign_color_figures'] == \
            sum(1 for e in baseline['foreign_color_exceptions'] if e['slug'] == slug)


def test_inv_vis53_detector_undocumented_and_stale_colors_caught():
    """VIS-53, детектор: новый чужой цвет в отчёте, забытый/лишний цвет в документе, пропавшая запись — нарушение."""
    report = load_report()
    baseline = load_baseline()
    assert foreign_color_problems(report, baseline) == []
    new_color = copy.deepcopy(report)
    new_color['lessons']['l06']['foreign_colors'].append('#123456')
    assert foreign_color_problems(new_color, baseline)
    doc_extra = copy.deepcopy(baseline)
    doc_extra['foreign_color_exceptions'].append(
        {'slug': 'l07', 'cell': '34777e7daf50', 'reason': 'синтетика', 'hexes': ['#abcdef']})
    assert foreign_color_problems(report, doc_extra)
    doc_stale = copy.deepcopy(baseline)
    for entry in doc_stale['foreign_color_exceptions']:
        if entry['slug'] == 'l09':
            entry['hexes'] = ['#000001']
    assert foreign_color_problems(report, doc_stale)
    doc_dropped = copy.deepcopy(baseline)
    doc_dropped['foreign_color_exceptions'] = [e for e in doc_dropped['foreign_color_exceptions']
                                               if e['slug'] != 'l06']
    assert foreign_color_problems(report, doc_dropped)
    doc_no_hex = copy.deepcopy(baseline)
    for entry in doc_no_hex['foreign_color_exceptions']:
        if entry['slug'] == 'l06' and entry['cell'] == 'Gc_niXtqCy2M':
            entry['hexes'] = entry['hexes'][:-1]
    assert foreign_color_problems(report, doc_no_hex)


# ---------------------------------------------------------------- VIS-54: границы диффа

BASE = 'cdd2e89'          # закрывающий коммит VIS-05 (specs/VIS-06.md, §Статус)
START = 'ea5647b'         # коммит спеки VIS-06 (первый после BASE, добавивший specs/VIS-06.md)
INHERITED_PATHS = frozenset({
    'IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md', 'reports/reviewer-VIS-05.md',
    'reports/tester-VIS-05.md', 'specs/VIS-06.md', 'tests/test_ENV01.py',
    'tests/test_VIZ_figures.py',
})
ALLOWED_RX = [
    r'^specs/VIS-06\.md$',
    r'^figures/viz/build_preview\.py$',
    r'^figures/viz/preview\.html$',
    r'^tests/fixtures/viz-figures-pilot-baseline\.json$',
    r'^tests/test_VIS06\.py$',
    r'^tests/README\.md$',
    r'^tests/test_ENV01\.py$',
    r'^reports/viz-figures\.json$',
    r'^reports/(coder|tester|reviewer)-VIS-06\.md$',
    r'^reports/cycles/VIS-06-.*\.json$',
]
FORBIDDEN_RX = [
    r'\.ipynb$',
    r'^figures/(runner|restyle|restyle_gif|fix_dark_svg|build|palette)\.py$',
    r'^figures/rc/', r'^figures/style/', r'^figures/fonts/',
    r'^figures/(heavy|interact|timeouts)\.json$',
    r'^figures/(l\d{2}|p\d)/',
    r'^figures/viz/(?!build_preview\.py$|preview\.html$)',
    r'^tests/exec_helpers\.py$',
    r'^tests/test_VIZ_figures\.py$', r'^tests/viz-figures-config\.json$',
    r'^tests/fixtures/viz-figures-baseline\.json$',
    r'^tests/test_VIS01\.py$', r'^tests/test_VIS02b\.py$', r'^tests/test_ENV28\.py$',
    r'^env/', r'^design/', r'^site/', r'^docs/decisions/',
    r'^IMPROVEMENT-BACKLOG\.md$', r'^docs/PROGRESS\.md$',
]


def _closing_commit(cwd=ROOT, start=START):
    """Первый коммит после START, добавивший tests/test_VIS06.py; до коммита — None."""
    out = _git('log', '--format=%H', '--reverse', f'{start}..HEAD', '--', 'tests/test_VIS06.py', cwd=cwd)
    if out is None:
        return None
    lines = [ln.strip() for ln in out.decode('utf-8').splitlines() if ln.strip()]
    return lines[0] if lines else None


def _task_paths(cwd=ROOT, start=START):
    end = _closing_commit(cwd=cwd, start=start)
    return _paths(start, end, cwd=cwd) if end else _paths(start, cwd=cwd)


def outside_allowed(paths):
    return [p for p in paths if not any(re.match(rx, p) for rx in ALLOWED_RX)]


def in_forbidden(paths):
    return [p for p in paths if any(re.search(rx, p) for rx in FORBIDDEN_RX)]


def test_inv_vis54_boundary_task_diff_within_allowed_and_no_forbidden():
    """VIS-54: дифф задачи START..<закрывающий> ⊆ разрешённых путей, «Не входит» нет; полный дифф
    BASE..<закрывающий> = унаследованные BASE..START ∪ задача."""
    task = _task_paths()
    if task is None:
        pytest.skip('нет git-объектов для диффа VIS-06')
    assert task, 'дифф VIS-06 пуст — граничный тест не проверил бы ничего'
    outside = outside_allowed(task)
    assert outside == [], f'вне разрешённых путей: {outside}'
    forbidden = in_forbidden(task)
    assert forbidden == [], f'пути из «Не входит»: {forbidden}'
    end = _closing_commit()
    inherited = _paths(BASE, START)
    full = _paths(BASE, end) if end else _paths(BASE)
    if inherited is None or full is None:
        pytest.skip('нет git-объектов BASE..START (унаследованные пути)')
    assert set(inherited) == set(INHERITED_PATHS), sorted(set(inherited) ^ set(INHERITED_PATHS))
    assert set(full) == set(inherited) | set(task), sorted(set(full) ^ (set(inherited) | set(task)))
    beyond = [p for p in full if p not in set(inherited)]
    assert outside_allowed(beyond) == [], f'вне разрешённых путей: {outside_allowed(beyond)}'
    assert in_forbidden(beyond) == [], f'пути из «Не входит»: {in_forbidden(beyond)}'


def test_inv_vis54_boundary_detectors_lists():
    """VIS-54, детектор списков: разрешённые пути проходят, запрещённые (TOOL_FILES, фигуры/манифесты,
    figures/viz вне двух файлов, ноутбуки, env/design/site, docs/decisions, test_VIS01/VIS02b, backlog/PROGRESS) —
    нарушение."""
    assert outside_allowed(['README.md']) == ['README.md']
    allowed = [
        'specs/VIS-06.md', 'figures/viz/build_preview.py', 'figures/viz/preview.html',
        'tests/fixtures/viz-figures-pilot-baseline.json', 'tests/test_VIS06.py',
        'tests/README.md', 'tests/test_ENV01.py', 'reports/viz-figures.json',
        'reports/coder-VIS-06.md', 'reports/tester-VIS-06.md', 'reports/reviewer-VIS-06.md',
        'reports/cycles/VIS-06-round-1.json',
    ]
    assert outside_allowed(allowed) == []
    assert in_forbidden(allowed) == []
    banned = [
        '1. Дизайн и анализ экспериментов/06. X/lecture.ipynb',
        'figures/runner.py', 'figures/restyle.py', 'figures/palette.py', 'figures/rc/matplotlibrc',
        'figures/style/dark.mplstyle', 'figures/heavy.json', 'figures/interact.json',
        'figures/timeouts.json', 'figures/build.py', 'figures/fix_dark_svg.py',
        'figures/l06/manifest.json', 'figures/l06/b11-weekly-light.svg', 'figures/l06/numbers.md',
        'figures/viz/manifest.json', 'figures/viz/interact/frames.svg', 'figures/viz/extra.txt',
        'tests/exec_helpers.py', 'tests/test_VIS01.py', 'tests/test_VIS02b.py',
        'tests/test_VIZ_figures.py', 'tests/viz-figures-config.json',
        'tests/fixtures/viz-figures-baseline.json', 'tests/test_ENV28.py',
        'env/css/app.css', 'design/tokens.json', 'site/build_site.py',
        'docs/decisions/0047-visual-language.md', 'IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md',
    ]
    for path in banned:
        assert in_forbidden([path]), path
        assert outside_allowed([path]), path


def _synthetic_repo(tmp_path, commits):
    repo = tmp_path / 'repo'
    repo.mkdir(parents=True)
    if _git('init', '-q', cwd=repo) is None:
        pytest.skip('в окружении нет git: синтетическая история для детектора невозможна')
    shas = []
    for msg, rels in commits:
        for rel in rels:
            path = repo / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(msg + '\n', encoding='utf-8')
        ok = _git('add', '-A', cwd=repo) is not None
        ok = ok and _git('-c', 'user.name=vis06', '-c', 'user.email=vis06@example.com',
                         'commit', '-q', '-m', msg, cwd=repo) is not None
        head = _git('rev-parse', 'HEAD', cwd=repo) if ok else None
        sha = head.decode('ascii').strip() if head else None
        assert sha and sha not in shas, f'синтетический коммит «{msg}» не создан'
        shas.append(sha)
    return repo, shas


def test_inv_vis54_boundary_detector_synthetic_history(tmp_path):
    """VIS-54, детектор на синтетической истории: правка после закрывающего коммита не входит в дифф задачи;
    запрещённый путь внутри задачи ловится; путь вне списка — outside_allowed."""
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / 'later', [
        ('base', ['README.md']), ('spec', ['specs/VIS-06.md']),
        ('task', ['tests/test_VIS06.py', 'figures/viz/build_preview.py']),
        ('later', ['figures/palette.py'])])
    paths = _paths(start, task, cwd=repo)
    assert paths == ['figures/viz/build_preview.py', 'tests/test_VIS06.py'], paths
    assert outside_allowed(paths) == [] and in_forbidden(paths) == []
    assert 'figures/palette.py' in _paths(start, 'HEAD', cwd=repo)
    assert in_forbidden(_paths(start, 'HEAD', cwd=repo)) == ['figures/palette.py']
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / 'mutant', [
        ('base', ['README.md']), ('spec', ['specs/VIS-06.md']),
        ('task', ['tests/test_VIS06.py', 'figures/runner.py']),
        ('later', ['tests/test_B05.py'])])
    mutant = _paths(start, task, cwd=repo)
    assert in_forbidden(mutant) == ['figures/runner.py']
    assert outside_allowed(['README.md']) == ['README.md']


def test_inv_vis54_boundary_closing_commit_freezes_end(tmp_path):
    """VIS-54, детектор заморозки: закрывающий коммит — первый, добавивший tests/test_VIS06.py; правки после
    него не входят в дифф задачи; мутант внутри диапазона ловится."""
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / 'frozen', [
        ('base', ['README.md']), ('spec', ['specs/VIS-06.md']),
        ('task', ['tests/test_VIS06.py', 'tests/README.md']),
        ('later', ['tests/test_VIS06.py', 'figures/palette.py'])])
    assert _closing_commit(cwd=repo, start=start) == task
    paths = _task_paths(cwd=repo, start=start)
    assert paths == ['tests/README.md', 'tests/test_VIS06.py'], paths
    assert outside_allowed(paths) == [] and in_forbidden(paths) == []
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / 'mutant', [
        ('base', ['README.md']), ('spec', ['specs/VIS-06.md']),
        ('task', ['tests/test_VIS06.py', 'figures/l06/manifest.json']),
        ('later', ['tests/test_B05.py'])])
    assert _closing_commit(cwd=repo, start=start) == task
    assert in_forbidden(_task_paths(cwd=repo, start=start)) == ['figures/l06/manifest.json']


def test_inv_vis54_boundary_inherited_spec_commit_accounted(tmp_path):
    """VIS-54, детектор учёта унаследованных путей: BASE..START в дифф задачи не входит; полный дифф
    base..task = inherited ∪ task; мутант — запрещённый путь внутри задачи — ловится."""
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / 'inherited', [
        ('base', ['README.md']),
        ('spec', ['IMPROVEMENT-BACKLOG.md', 'specs/VIS-06.md', 'tests/test_ENV01.py']),
        ('task', ['tests/test_VIS06.py']), ('later', ['figures/palette.py'])])
    inherited = _paths(base, start, cwd=repo)
    assert inherited == ['IMPROVEMENT-BACKLOG.md', 'specs/VIS-06.md', 'tests/test_ENV01.py'], inherited
    task_paths = _paths(start, task, cwd=repo)
    assert task_paths == ['tests/test_VIS06.py'], task_paths
    full = _paths(base, task, cwd=repo)
    assert set(full) == set(inherited) | set(task_paths)
    assert [p for p in full if p not in set(inherited)] == ['tests/test_VIS06.py']
    assert in_forbidden(inherited) == ['IMPROVEMENT-BACKLOG.md']
    assert outside_allowed(task_paths) == [] and in_forbidden(task_paths) == []
    mutant = _paths(start, 'HEAD', cwd=repo)
    assert in_forbidden(mutant) == ['figures/palette.py']
    assert 'figures/palette.py' not in full
