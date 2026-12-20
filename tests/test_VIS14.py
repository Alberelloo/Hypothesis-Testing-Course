"""VIS-14 — ре-бейзлайн стражей ENV-46, ENV-13, ENV-31 после VIS-08a (без ослабления; specs/VIS-14.md).

Постановка — specs/VIS-14.md (Т.1–Т.5, инварианты VIS-120…VIS-122). VIS-08a заменила 4 GIF л01/л02 (×2)/л04
на PNG-кадры с парой тем, сняла 4 статичных дубля (у которых были пары KNOWN_TWINS) и оставила на диске
7×3 gif-файлов. Задача возвращает трём стражам точные ожидания фактам на диске и добавляет контроль
«ожидания = фактам» с детекторами. Тест не содержит литерала числа слайдов (ENV-181), не импортирует
`site/build_site.py` и не запускает перевыгонку.

Инварианты:
  VIS-120 (контентный+детектор)  ENV-46 зелёный по факту: в markdown корпуса ровно 3 gif-ссылки — л06, л14, л10;
                                 `data:image/gif` нет; 7×3 gif-файлов и 4×3 PNG-файлов существуют; у 4 PNG-кадров
                                 light == исходник, dark != light; ENV-95 проверяет все 7 theme-пар бандла
                                 (3 gif + 4 PNG-кадра) байт-в-байт, точное множество; детектор возврата
                                 gif-ссылки в л01/л02/л04 (in-memory копия ноутбука, помощник ENV-46) — красный.
  VIS-121 (контентный+детектор)  ENV-13/ENV-83 зелёный по факту: 7 theme-кадров (3 gif + 4 PNG-кадра), у каждого
                                 `{light, dark}` в данных и бандле, пути с сохранением расширения, байт-в-байт
                                 с файлами занятия, `-light` == исходник, `-dark` != `-light`; 6 нетематических
                                 картинок — `pair is None`; счётчики 3/4/7/6 точные; детектор (PNG-кадр без
                                 `-dark`/без пары в `media`/с подменой байтов) — красный; полупара не подхватывается.
  VIS-122 (контентный+детектор+границы)  ENV-31 зелёный по факту: `KNOWN_TWINS` == 3 парам (л12 gen017, л15 gen013,
                                 л15 gen031); независимый пересчёт по манифестам/данным бандла == `KNOWN_TWINS`;
                                 удалённых id и пары `('l04','c35')` нет; `NEAR_MISSES` без снятого id; l04 c35 —
                                 interact (ось m), не фигура; детектор синтетического лишнего байт-равного статика
                                 вне `KNOWN_TWINS` и подмены пары — красный; границы диффа START..<закрывающий
                                 VIS-14> ⊆ «Разрешённые пути», без «Не входит», детекторы списков и синтетической
                                 истории. Чужие коммиты параллельной VIS-09d после коммита спеки в дифф задачи
                                 не входят (считаются только коммиты темы `VIS-14:`), списки не ослаблены.
"""
import copy
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
COURSE = ROOT / '1. Дизайн и анализ экспериментов'
FIG = ROOT / 'figures'
TESTS = ROOT / 'tests'
if str(TESTS) not in sys.path:
    sys.path.insert(0, str(TESTS))

# VIS-120: gif-ссылки markdown корпуса (3) и PNG-кадры вместо бывших GIF (4) — замороженные факты VIS-08a.
GIF_REFS = [('06', 'l06_rollout'), ('14', 'l14_thompson'), ('10', 'l10_recursion')]
FRAME_REFS = [('01', 'l01_bootstrap'), ('02', 'l02_power_n'), ('02', 'l02_peeking'), ('04', 'l04_bh')]
# VIS-121: theme-кадры (3 gif + 4 PNG-кадра = 7) и нетематические картинки (6).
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
# VIS-122: три оставшихся байт-равных дубля и пять «похожих, но не равных» пар после VIS-08a.
KNOWN_TWINS = {
    ('l12', 'gen017'): ('gen015', 'above'),
    ('l15', 'gen013'): ('gen012', 'above'),
    ('l15', 'gen031'): ('gen030', 'above'),
}
EXPECTED_NEAR_MISSES = [('l01', 'c48'), ('l02', 'E2tV7JY0ibGs'), ('l12', 'gen011'),
                        ('l12', 'gen024'), ('l13', 'gen011')]
REMOVED_IDS = ('c41', 'TUvTnG90daBO', 'wpgH-4J28ndK')   # удалённые статичные id (l02/l04)

# VIS-122: границы VIS-14. START — коммит спеки specs/VIS-14.md (24470b6, вместе с учётом VIS-09d);
# после него в истории лежат чужие коммиты параллельной VIS-09d (тестер/ревьюер) — в дифф задачи VIS-14
# входят только коммиты с темой `VIS-14:` (списки путей те же, чужие пути не приписываются).
SPEC_COMMIT = '24470b6'
TASK_TOPIC_RX = re.compile(r'^VIS-14:')
ACCOUNTING_PATHS = {'IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md'}
ALLOWED_RX = [
    r'^specs/VIS-14\.md$',
    r'^tests/test_ENV46\.py$',
    r'^tests/test_ENV13\.py$',
    r'^tests/test_ENV31\.py$',
    r'^tests/test_VIS14\.py$',
    r'^tests/test_ENV01\.py$',
    r'^tests/README\.md$',
    r'^reports/(coder|tester|reviewer)-VIS-14\.md$',
    r'^reports/cycles/VIS-14-.*\.json$',
]
FORBIDDEN_RX = [
    r'^1\. Дизайн и анализ экспериментов/',
    r'^figures/', r'^env/', r'^design/', r'^course_viz/', r'^site/',
    r'^docs/decisions/', r'^specs/(?!VIS-14\.md$)',
    r'^IMPROVEMENT-BACKLOG\.md$', r'^docs/PROGRESS\.md$',
    r'^reports/(?!(coder|tester|reviewer)-VIS-14\.md$|cycles/VIS-14-.*\.json$)',
    r'^tests/(?!test_ENV46\.py$|test_ENV13\.py$|test_ENV31\.py$|test_VIS14\.py$|test_ENV01\.py$|README\.md$)',
]


# ---------------------------------------------------------------- общие помощники

def _load_module(name):
    spec = importlib.util.spec_from_file_location(f'vis14_{name}', TESTS / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@lru_cache(maxsize=None)
def _env46():
    return _load_module('test_ENV46')


@lru_cache(maxsize=None)
def _env13():
    return _load_module('test_ENV13')


@lru_cache(maxsize=None)
def _env31():
    return _load_module('test_ENV31')


@lru_cache(maxsize=None)
def _env_build():
    spec = importlib.util.spec_from_file_location('env_build_vis14', ROOT / 'env' / 'build.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _add_gif_ref(notebooks, num, ref):
    """In-memory мутация ноутбука занятия `num`: дописать `<img src="ref">` в первую markdown-ячейку.
    Возвращает функцию восстановления; файлы на диске не меняются."""
    for n, nb, _nbdir in notebooks:
        if n != num:
            continue
        cell = next(c for c in nb['cells'] if c.get('cell_type') == 'markdown')
        original = cell['source']
        text = original if isinstance(original, str) else ''.join(original)
        cell['source'] = text + f'\n\n<img src="{ref}">\n'
        return lambda: cell.__setitem__('source', original)
    raise AssertionError(f'ноутбук занятия {num} не найден')


# ---------------------------------------------------------------- VIS-120: ENV-46 зелёный по факту

def test_vis120_env46_guard_matches_fact(built_site):
    """VIS-120: ENV-46 зелёный по факту — 3 gif-ссылки ровно в л06/л14/л10; 7×3 gif-файлов и 4×3 PNG-файлов
    существуют; у 4 PNG-кадров light == исходник, dark != light; ENV-95 — на 7 theme-парах бандла."""
    env46 = _env46()
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    assert env46.GIF_REFS == GIF_REFS and env46.FRAME_REFS == FRAME_REFS
    assert len(env46.GIFS) == 7
    notebooks = env46._corpus_notebooks()
    assert env46.gif_ref_problems(notebooks) == []
    refs = []
    for num, nb, nbdir in notebooks:
        for _path, ref in env46.gif_refs_of(nb, nbdir):
            refs.append((num, ref))
    assert sorted(refs) == sorted((num, f'assets/{name}.gif') for num, name in GIF_REFS)
    for num, name in env46.GIFS:
        for suffix in (f'{name}.gif', f'{name}-light.gif', f'{name}-dark.gif'):
            assert (env46._folder(num) / 'assets' / suffix).is_file(), (num, suffix)
    for num, name in FRAME_REFS:
        assets = env46._folder(num) / 'assets'
        src = (assets / f'{name}.png').read_bytes()
        light = (assets / f'{name}-light.png').read_bytes()
        dark = (assets / f'{name}-dark.png').read_bytes()
        assert light == src, (num, name, 'light != исходник')
        assert dark != light, (num, name, 'dark == light')
    env_dir = built_site.out / 'env'
    assert env46.theme_pair_problems(env_dir) == []
    pairs = env46.bundle_theme_pairs(env_dir)
    assert len(pairs) == 7 and pairs == env46._theme_expected_pairs(), sorted(pairs)


def test_vis120_detector_returned_gif_in_01_02_04_is_red():
    """VIS-120, детектор: возврат gif-ссылки в л01/л02/л04 (in-memory копия ноутбука, помощник ENV-46) — красный;
    факт без мутации — зелёный."""
    env46 = _env46()
    notebooks = env46._corpus_notebooks()
    assert env46.gif_ref_problems(notebooks) == []
    for num, name in FRAME_REFS:
        restore = _add_gif_ref(notebooks, num, f'assets/{name}.gif')
        try:
            problems = env46.gif_ref_problems(notebooks)
            assert any(f'{name}.gif' in p for p in problems), (num, name, problems)
        finally:
            restore()
        assert env46.gif_ref_problems(notebooks) == [], (num, name)


# ---------------------------------------------------------------- VIS-121: ENV-13/ENV-83 зелёный по факту

def test_vis121_env13_guard_matches_fact(built_site):
    """VIS-121: ENV-13/ENV-83 зелёный по факту — 7 theme-кадров (3 gif + 4 PNG-кадра), 6 без пары; все пары
    light/dark на месте и байт-в-байт, `-light` == исходник, `-dark` != `-light`; счётчики 3/4/7/6 точные."""
    env13 = _env13()
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    assert env13.THEMED_REFS == THEMED_REFS and env13.PLAIN_REFS == PLAIN_REFS
    assert env13.THEME_COUNTS == {'gif': 3, 'frame': 4, 'themed': 7, 'plain': 6}
    lessons = [(entry, data) for entry, data, _ in env13._lessons(built_site)]
    problems, counts = env13.env83_problems(built_site.out, lessons)
    assert problems == [], problems
    assert counts == {'gif': 3, 'frame': 4, 'themed': 7, 'plain': 6}, counts


def test_vis121_detector_frame_pair_mutations_are_red(built_site, tmp_path):
    """VIS-121, детектор: PNG-кадр без пары в `media`, без `-dark.png` (копия бандла) или с подменёнными байтами —
    красные через помощник ENV-83; полупара (только `-light`) не подхватывается."""
    env13 = _env13()
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    lessons = [(entry, data) for entry, data, _ in env13._lessons(built_site)]
    l01_entry, l01_data = next((entry, data) for entry, data in lessons if entry['slug'] == 'l01')
    expected = {('l01', 'assets/l01_bootstrap.png')}
    assert env13.env83_problems(built_site.out, [(l01_entry, l01_data)], expected=expected)[0] == []
    env_dir = built_site.out / 'env'

    # (1) пара убрана из media (in-memory копия данных)
    mutant = copy.deepcopy(l01_data)
    for cell in mutant['cells']:
        if cell.get('media'):
            cell['media'].pop('assets/l01_bootstrap.png', None)
    problems, _ = env13.env83_problems(built_site.out, [(l01_entry, mutant)], expected=expected)
    assert any('assets/l01_bootstrap.png' in p for p in problems), problems

    # копия бандла занятия л01 во временном каталоге: (2) удаление -dark.png, (3) подмена байтов PNG-кадра
    tmp_env = tmp_path / 'env'
    (tmp_env / 'data').mkdir(parents=True)
    shutil.copy2(env_dir / 'data' / 'l01.json', tmp_env / 'data' / 'l01.json')
    shutil.copytree(env_dir / 'notebooks' / 'l01', tmp_env / 'notebooks' / 'l01')
    assets = tmp_env / 'notebooks' / 'l01' / 'assets'
    dark = assets / 'l01_bootstrap-dark.png'
    original_dark = dark.read_bytes()
    dark.unlink()
    problems, _ = env13.env83_problems(tmp_path, [(l01_entry, l01_data)], expected=expected)
    assert any('l01_bootstrap-dark.png' in p for p in problems), problems
    dark.write_bytes(original_dark)
    assert env13.env83_problems(tmp_path, [(l01_entry, l01_data)], expected=expected)[0] == []
    light = assets / 'l01_bootstrap-light.png'
    mutated = bytearray(light.read_bytes())
    mutated[-1] ^= 0xFF
    light.write_bytes(bytes(mutated))
    problems, _ = env13.env83_problems(tmp_path, [(l01_entry, l01_data)], expected=expected)
    assert any('не равен исходнику' in p for p in problems), problems

    # (4) полупара не подхватывается: только -light без -dark → пары нет
    half = tmp_path / 'half'
    half.mkdir()
    (half / 'x.png').write_bytes(b'x')
    (half / 'x-light.png').write_bytes(b'x')
    assert env13.env._themed_pair(half / 'x.png') is None


# ---------------------------------------------------------------- VIS-122: ENV-31 зелёный по факту

def test_vis122_env31_guard_matches_fact(built_site):
    """VIS-122: ENV-31 зелёный по факту — KNOWN_TWINS == 3 парам, независимый пересчёт == KNOWN_TWINS;
    удалённых id и ('l04','c35') нет; NEAR_MISSES без снятого id; l04 c35 — interact (ось m), не фигура."""
    env31 = _env31()
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    assert env31.KNOWN_TWINS == KNOWN_TWINS and len(env31.KNOWN_TWINS) == 3
    assert env31.NEAR_MISSES == EXPECTED_NEAR_MISSES, env31.NEAR_MISSES
    for removed in REMOVED_IDS:
        assert all(cell != removed for _, cell in env31.KNOWN_TWINS), removed
        assert all(cell != removed for _, cell in env31.NEAR_MISSES), removed
    assert ('l04', 'c35') not in env31.KNOWN_TWINS
    assert ('l04', 'c35') not in env31.NEAR_MISSES
    env_dir = built_site.out / 'env'
    manifest = json.loads((env_dir / 'manifest.json').read_text(encoding='utf-8'))
    recomputed, marked = {}, {}
    for entry in manifest['lessons']:
        slug = entry['slug']
        data = json.loads((env_dir / 'data' / f'{slug}.json').read_text(encoding='utf-8'))
        fig_path = FIG / slug / 'manifest.json'
        fig_manifest = json.loads(fig_path.read_text(encoding='utf-8')) if fig_path.is_file() else {}
        expected_twins = env31._expected_twins(data, fig_manifest)
        for (cell, _light), value in expected_twins.items():
            recomputed[(slug, cell)] = value
        marked_data = env31._marked(data)
        for (cell, _light), value in marked_data.items():
            marked[(slug, cell)] = value
        if fig_manifest.get('interact'):
            assert marked_data == expected_twins, slug
        else:
            assert marked_data == {} and expected_twins == {}, slug
    assert recomputed == KNOWN_TWINS, recomputed
    assert marked == KNOWN_TWINS, marked
    # l04 c35 — ячейка interact (ось m), не статичная фигура и не двойник
    l04_manifest = json.loads((FIG / 'l04' / 'manifest.json').read_text(encoding='utf-8'))
    c35_entries = [e for e in l04_manifest.get('interact') or [] if e.get('cell') == 'c35']
    assert len(c35_entries) == 1 and c35_entries[0]['axis']['name'] == 'm', c35_entries
    assert not any(f.get('cell') == 'c35' for f in l04_manifest.get('figures') or [])
    l04 = json.loads((env_dir / 'data' / 'l04.json').read_text(encoding='utf-8'))
    c35 = next(c for c in l04['cells'] if c.get('id') == 'c35')
    assert (c35.get('interact') or {}).get('status') == 'ok' and c35['interact']['axis']['name'] == 'm'


def test_vis122_detector_extra_twin_and_pair_substitution_are_red():
    """VIS-122, детектор: синтетический лишний байт-равный статик вне KNOWN_TWINS ловится `_mark_twin_figures` /
    `_marked` (сравнение с KNOWN_TWINS красное); подмена пары (sha) снимает близнеца — пересчёт != KNOWN_TWINS."""
    env31 = _env31()
    build = _env_build()
    pair = lambda name: {'light': f'figures/l99/{name}-light.svg', 'dark': f'figures/l99/{name}-dark.svg'}  # noqa: E731
    ok = {'status': 'ok', 'axis': {'name': 'x', 'default_index': 0},
          'frames': [{'sha256': {'light': 'L', 'dark': 'D'}}]}
    data = {'cells': [
        {'i': 1, 'id': 'twin', 'type': 'code', 'outputs': [], 'figures': pair('a')},
        {'i': 2, 'id': 'w', 'type': 'code', 'outputs': [], 'interact': ok},
    ]}
    manifest = {'figures': [{'cell': 'twin', 'light': 'a-light.svg', 'dark': 'a-dark.svg',
                             'light_sha256': 'L', 'dark_sha256': 'D'}]}
    marked_data = copy.deepcopy(data)
    assert build._mark_twin_figures(marked_data, manifest, 'l99') == [('w', 'twin')]
    assert env31._marked(marked_data) == {('twin', 'a-light.svg'): ('w', 'below')}
    assert env31._expected_twins(data, manifest) == {('twin', 'a-light.svg'): ('w', 'below')}
    # лишний байт-равный статик синтетического занятия — вне KNOWN_TWINS: сравнение красное
    extra = {('l99', 'twin'): ('w', 'below')}
    assert extra != KNOWN_TWINS and (KNOWN_TWINS | extra) != KNOWN_TWINS
    # подмена пары: другой sha светлой версии — близнец не помечается и не пересчитывается
    mutant = copy.deepcopy(manifest)
    mutant['figures'][0]['light_sha256'] = 'X'
    mutated_data = copy.deepcopy(data)
    assert build._mark_twin_figures(mutated_data, mutant, 'l99') == []
    assert env31._marked(mutated_data) == {}
    assert env31._expected_twins(data, mutant) == {}
    assert env31._expected_twins(data, mutant) != KNOWN_TWINS


# ---------------------------------------------------------------- VIS-122: границы VIS-14

def _git(*args, cwd=ROOT):
    try:
        r = subprocess.run(['git', '-c', 'core.quotepath=off', *args], cwd=cwd, capture_output=True,
                           stdin=subprocess.DEVNULL)
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


def _commit_subject(sha, cwd=ROOT):
    out = _git('log', '-1', '--format=%s', sha, cwd=cwd)
    return out.decode('utf-8').strip() if out else ''


def _commit_paths(sha, cwd=ROOT):
    """Пути, изменённые коммитом sha (diff-tree, без имени коммита)."""
    out = _git('diff-tree', '--no-commit-id', '--name-only', '-r', sha, cwd=cwd)
    if out is None:
        return []
    return [ln for ln in out.decode('utf-8').splitlines() if ln]


def _first_commit_adding(rel, cwd=ROOT):
    out = _git('log', '--format=%H', '--reverse', '--', rel, cwd=cwd)
    if out is None:
        return None
    lines = [ln.strip() for ln in out.decode('utf-8').splitlines() if ln.strip()]
    return lines[0] if lines else None


def _start_commit(cwd=ROOT):
    return _first_commit_adding('specs/VIS-14.md', cwd=cwd)


def _closing_commit(cwd=ROOT, start=None):
    """Закрывающий коммит VIS-14: последний коммит темы `VIS-14:`, меняющий tests/test_VIS14.py."""
    start = start or _start_commit(cwd)
    if start is None:
        return None
    out = _git('log', '--format=%H', f'{start}..HEAD', '--', 'tests/test_VIS14.py', cwd=cwd)
    if out is None:
        return None
    for line in out.decode('utf-8').splitlines():
        sha = line.strip()
        if sha and TASK_TOPIC_RX.match(_commit_subject(sha, cwd)):
            return sha
    return None


def _task_commits(cwd=ROOT, start=None):
    """Коммиты задачи VIS-14 в окне START..<закрывающий>: тема `VIS-14:` и не только учётные пути
    (backlog/PROGRESS); чужие коммиты (VIS-09d после коммита спеки) в выборку не входят."""
    start = start or _start_commit(cwd)
    closing = _closing_commit(cwd=cwd, start=start)
    if start is None or closing is None:
        return []
    out = _git('log', '--format=%H', f'{start}..{closing}', cwd=cwd)
    if out is None:
        return []
    commits = []
    for line in out.decode('utf-8').splitlines():
        sha = line.strip()
        if not sha or not TASK_TOPIC_RX.match(_commit_subject(sha, cwd)):
            continue
        paths = _commit_paths(sha, cwd)
        if not paths or set(paths) <= ACCOUNTING_PATHS:
            continue
        commits.append(sha)
    return commits


def _task_paths(cwd=ROOT, start=None):
    """Объединение путей коммитов задачи (каждый коммит — отдельно); чужие и учётные коммиты не входят."""
    paths = set()
    for sha in _task_commits(cwd, start):
        paths.update(_commit_paths(sha, cwd))
    return sorted(paths)


def _paths_between(a, b, cwd=ROOT):
    out = _git('diff', '--name-only', f'{a}..{b}', cwd=cwd)
    if out is None:
        return None
    return sorted(ln for ln in out.decode('utf-8').splitlines() if ln)


def outside_allowed(paths):
    return [p for p in paths if not any(re.match(rx, p) for rx in ALLOWED_RX)]


def in_forbidden(paths):
    return [p for p in paths if any(re.search(rx, p) for rx in FORBIDDEN_RX)]


def test_vis122_boundary_task_diff_within_allowed():
    """VIS-122: START — коммит спеки specs/VIS-14.md (24470b6); коммиты задачи (тема `VIS-14:` без учётных)
    ⊆ «Разрешённые пути», путей из «Не входит» нет; чужие коммиты VIS-09d в дифф не входят; обязательные
    правки (ENV-46/13/31, test_VIS14, ENV01, README) и отчёт кодера входят."""
    start = _start_commit()
    if start is None:
        pytest.skip('нет git-коммита specs/VIS-14.md')
    expected = (_git('rev-parse', SPEC_COMMIT) or b'').decode('ascii', 'replace').strip()
    assert expected and start == expected, f'START VIS-14 не совпадает с коммитом спеки: {start} != {expected}'
    closing = _closing_commit(start=start)
    if closing is None:
        pytest.skip('нет коммита реализации VIS-14 (tests/test_VIS14.py ещё не закоммичен)')
    subject = _commit_subject(closing)
    assert subject.startswith('VIS-14:'), subject
    commits = _task_commits(start=start)
    assert commits and closing in commits, (closing, commits)
    paths = _task_paths(start=start)
    assert paths, 'дифф VIS-14 пуст — граничный тест не проверил бы ничего'
    assert 'tests/test_VIS14.py' in paths
    assert outside_allowed(paths) == [], f'вне разрешённых путей: {outside_allowed(paths)}'
    assert in_forbidden(paths) == [], f'пути из «Не входит»: {in_forbidden(paths)}'
    for rel in ('tests/test_ENV46.py', 'tests/test_ENV13.py', 'tests/test_ENV31.py',
                'tests/test_VIS14.py', 'tests/test_ENV01.py', 'tests/README.md',
                'reports/coder-VIS-14.md'):
        assert rel in paths, f'обязательная правка VIS-14 не входит в дифф: {rel}'
    # чужие коммиты после спеки (VIS-09d) лежат в start..HEAD, но в дифф задачи не входят
    foreign = _paths_between(start, 'HEAD')
    assert foreign is not None
    for rel in ('tests/test_VIS09d.py', 'reports/tester-VIS-09d.md', 'reports/reviewer-VIS-09d.md'):
        assert rel in foreign, f'чужих коммитов VIS-09d нет в истории после старта: {rel}'
        assert rel not in paths, rel


def test_vis122_detector_lists():
    """VIS-122, детектор списков: разрешённые пути проходят; env/figures/design/site/ADR/бэклог/PROGRESS/
    ноутбуки/другие спеки/чужие тесты и отчёты — forbidden."""
    allowed = [
        'specs/VIS-14.md', 'tests/test_ENV46.py', 'tests/test_ENV13.py', 'tests/test_ENV31.py',
        'tests/test_VIS14.py', 'tests/test_ENV01.py', 'tests/README.md',
        'reports/coder-VIS-14.md', 'reports/tester-VIS-14.md', 'reports/reviewer-VIS-14.md',
        'reports/cycles/VIS-14-round-1.json',
    ]
    assert outside_allowed(allowed) == []
    assert in_forbidden(allowed) == []
    banned = [
        'figures/l04/manifest.json', 'figures/l12/gen017-light.svg', 'env/build.py', 'env/js/render.js',
        'design/tokens.json', 'course_viz/archetypes.py', 'site/build_site.py',
        'docs/decisions/0047-visual-language.md', 'IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md',
        'reports/viz-figures.json', 'reports/tester-VIS-09d.md',
        'tests/test_VIS08a.py', 'tests/test_ENV09.py', 'tests/test_ENV21.py', 'tests/test_ENV58.py',
        'tests/test_ENV67.py', 'tests/test_ENV68.py', 'tests/test_VIS09b.py', 'tests/test_VIS09c.py',
        'tests/test_VIS13.py', 'tests/test_VIS09d.py', 'tests/test_AI_core_untouched.py',
        'tests/test_V1.py', 'tests/test_VIZ_figures.py', 'tests/test_VIS06.py',
        'specs/ENV-58.md', 'specs/VIS-08.md',
        '1. Дизайн и анализ экспериментов/01. Статистика в Python. Бутстрап/lecture.ipynb',
        '1. Дизайн и анализ экспериментов/04. Множественное тестирование гипотез/lecture.ipynb',
    ]
    for p in banned:
        assert outside_allowed([p]) and in_forbidden([p]), p


def _synthetic_repo(tmp_path, commits):
    """Синтетическая история: [(msg, [rel, …])]."""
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
        ok = ok and _git('-c', 'user.name=vis14', '-c', 'user.email=vis14@example.com',
                         'commit', '-q', '-m', msg, cwd=repo) is not None
        head = _git('rev-parse', 'HEAD', cwd=repo) if ok else None
        sha = head.decode('ascii').strip() if head else None
        assert sha and sha not in shas, f'синтетический коммит «{msg}» не создан'
        shas.append(sha)
    return repo, shas


def test_vis122_detector_synthetic_history(tmp_path):
    """VIS-122, детектор синтетической истории: чужой коммит после спеки (VIS-09d) в дифф задачи не входит;
    правка после закрывающего не входит; учётный коммит задачи (только backlog/PROGRESS) не входит;
    запрещённый путь внутри коммита задачи ловится."""
    repo, (_base, spec, _foreign, task, _accounting, _later) = _synthetic_repo(tmp_path / 'history', [
        ('base', ['README.md']),
        ('spec: specs/VIS-14', ['specs/VIS-14.md']),
        ('VIS-09d: тесты и отчёт', ['tests/test_VIS09d.py', 'reports/tester-VIS-09d.md']),
        ('VIS-14: ре-бейзлайн стражей', ['tests/test_VIS14.py', 'tests/test_ENV46.py', 'reports/coder-VIS-14.md']),
        ('VIS-14: учёт', ['IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md']),
        ('later', ['figures/l02/manifest.json']),
    ])
    start = _start_commit(cwd=repo)
    assert start == spec
    assert _closing_commit(cwd=repo, start=start) == task
    assert _task_commits(cwd=repo, start=start) == [task]
    paths = _task_paths(cwd=repo, start=start)
    assert paths == ['reports/coder-VIS-14.md', 'tests/test_ENV46.py', 'tests/test_VIS14.py'], paths
    assert outside_allowed(paths) == [] and in_forbidden(paths) == []
    between = _paths_between(start, 'HEAD', cwd=repo)
    assert 'tests/test_VIS09d.py' in between and 'tests/test_VIS09d.py' not in paths
    assert 'IMPROVEMENT-BACKLOG.md' in between and 'IMPROVEMENT-BACKLOG.md' not in paths
    # запрещённый путь внутри коммита задачи — красный
    repo, (_base, _spec, _task, _later) = _synthetic_repo(tmp_path / 'mutant', [
        ('base', ['README.md']),
        ('spec', ['specs/VIS-14.md']),
        ('VIS-14: ре-бейзлайн стражей', ['tests/test_VIS14.py', 'env/build.py']),
        ('later', ['tests/test_B05.py']),
    ])
    start = _start_commit(cwd=repo)
    assert start == _spec
    mutant = _task_paths(cwd=repo, start=start)
    assert in_forbidden(mutant) == ['env/build.py'], mutant
    assert outside_allowed(mutant) == ['env/build.py'], mutant


def test_vis122_detector_accounting_commit_with_non_accounting_path_is_red(tmp_path):
    """VIS-122, детектор: чисто учётный коммит задачи (только backlog/PROGRESS) исключается, а коммит с тем же
    учётным путём и не-учётным (env/build.py) — нет: запрещённый путь ловится (красный)."""
    repo, (_base, _spec, accounting, bad, task, _later) = _synthetic_repo(tmp_path / 'acc', [
        ('base', ['README.md']),
        ('spec', ['specs/VIS-14.md']),
        ('VIS-14: учёт', ['IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md']),
        ('VIS-14: учёт с лишним', ['IMPROVEMENT-BACKLOG.md', 'env/build.py']),
        ('VIS-14: тесты', ['tests/test_VIS14.py']),
        ('later', ['tests/test_B05.py']),
    ])
    start = _start_commit(cwd=repo)
    assert start == _spec
    assert _closing_commit(cwd=repo, start=start) == task
    commits = _task_commits(cwd=repo, start=start)
    assert bad in commits and task in commits and accounting not in commits, commits
    paths = _task_paths(cwd=repo, start=start)
    assert 'env/build.py' in paths and 'IMPROVEMENT-BACKLOG.md' in paths, paths
    assert set(in_forbidden(paths)) == {'IMPROVEMENT-BACKLOG.md', 'env/build.py'}, paths
    assert 'tests/test_B05.py' not in paths          # правка после закрывающего не входит
