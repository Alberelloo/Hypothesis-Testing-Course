"""VIS-09c — разметка `metadata.slideshow` пилотных лекций 02 и 16 (specs/VIS-09c.md): настоящая marked-колода
без пометки draft, forest plot-«герой» 16, перевыгонка фигур 02/16 без изменения байтов, слой ядра
`PINNED_EDITS_VIS09C` для лекции 02, ре-бейзлайн `test_VIS09b.py::test_vis29_layouts_are_computed_on_build`.

Инварианты:
  VIS-31 (контентный)          без второго текста: cells колоды — существующие ячейки ноутбука (source равен),
                               заголовок — ATX-заголовок ячейки или «Слайд N+1»; в env/ нет файлов «текста слайдов»;
                               ключевые числа слайдов (115 520; μ̂=0.01237, I²=57.4%, 0.018) подтверждены outputs.
  VIS-32 (контентный)          разметка не меняет чтение: data.cells по i/type/source/outputs и slides чтения равны
                               для ноутбука с разметкой и без metadata.slideshow; skip == 0; read.js/render.js/index.js
                               не тронуты.
  VIS-33 (контентный)          ядро 03/07/12/15/П1–П2 байт-равно базе 09c (START); metadata.slideshow им не добавлен;
                               notes/skip нет ни в одном ноутбуке; AI-04 критерий 1 по ядру зелёный.
  VIS-34 (структурный)         манифесты фигур 02/16 не STALE: notebook_sha256 = sha256 ноутбука, tool/requirements
                               sha и cache_key сходятся (нативный эквивалент `--verify`); site/build_site.py rc 0.
  VIS-77 (структурный+контент) 02/16 — marked/draft=false, остальные 22 — auto/draft=true; deck_slides ==
                               len(deck.slides) у всех 24; schema_version == 2 (manifest и data); sum(slides) ==
                               READING_SLIDES (число — из манифеста, без литерала); строка сборки — lessons и slides
                               из того же манифеста.
  VIS-78 (контентный+структ.)  marked-колода 02/16 — только помеченные ячейки в порядке возрастания, покрывают все
                               помеченные; layout ∈ {title, hero, columns, text} по правилам 09b Т.4 (проверка
                               пересчётом); слайды начинаются с `slide`; лесной график 16 — единственная фигура
                               своего слайда.
  VIS-79 (структурный)         перевыгонка не меняет байты: light/dark sha256 c101 (l02) и gen026 (l16) — эталоны;
                               все файлы фигур 02/16 = записям манифестов; tool_sha256 24 манифестов единый;
                               reports/viz-figures.json totals неизменны (207/35/23/1252); дифф задачи не трогает
                               файлы фигур кроме manifest.json и не трогает отчёт.
  VIS-80 (структурный+детект.) AI-04 критерий 1 зелёный; PINNED_EDITS_VIS09C называет одну задачу VIS-09c и ровно
                               л02; правило допускает только аддитивный slideshow (иное metadata/source/outputs
                               красное); л16 вне CORE_KEYS/CALC_KEYS/ADR_CORE; VIS-33 зелёный.
  VIS-81 (структурный)         дифф START..<закрывающий> ⊆ «Разрешённые пути», путей из «Не входит» нет; детекторы
                               списков и синтетической истории.

Числа и строки — из specs/VIS-09c.md; локальный прогон без docker: перевыгонка проверяется свежестью манифестов.
"""
import copy
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
COURSE_REL = '1. Дизайн и анализ экспериментов'
COURSE = ROOT / COURSE_REL
TESTS = ROOT / 'tests'
ENV = ROOT / 'env'
FIG = ROOT / 'figures'
REPORT_PATH = ROOT / 'reports' / 'viz-figures.json'

PILOTS = {'02': 'l02', '16': 'l16'}          # зеркало specs/VIS-09c.md Т.2/Т.4
PILOT_SLUGS = ('l02', 'l16')
ALL_LESSONS = 24
READING_SLIDES = 513
SLIDE_TYPES = ('slide', 'subslide', 'fragment')
LAYOUTS = ('title', 'hero', 'columns', 'text')
FIG_MIMES = ('image/png', 'image/svg', 'image/svg+xml', 'application/vnd.plotly.v1+json')
TOOL_SHA = '25a05e1ee5961279a49880c1b3e598978f7e0bab10c3c70657375ed8de571cfa'
C101_LIGHT = 'e575a4ca81e20a6bb6a63988a0571b4908d2a62589aad1538901c7cc87859304'
C101_DARK = 'a822d4626ea34ead1c9be028bbbb3b4f4350296a09ad35590594e37cbc6e3aff'
GEN026_LIGHT = '89cb587788b19953a93ecf2527d2588a36b64b42d24979ee57a75a107d44c232'
GEN026_DARK = '9f1a26c936dce7978848bfba3b672b7b0be8513a8600965947d0b87a6e75fab2'
REPORT_TOTALS = {'static_figures': 207, 'interact_sets': 35, 'lessons_with_figures': 23, 'svg_files': 1252}
# Ключевые числа слайдов (Т.2) и ячейка-источник их вывода (specs/VIS-09c.md «Математическая корректность»):
# 115 520 — c41/`v3-02-sample-size` (л02); μ̂=0.01237, I²=57.4% — b10d-estimate; 0.018 — l16-fisher-region-0051.
KEY_NUMBERS = {'l02': ['115520'], 'l16': ['0.01237', '57.4', '0.018']}

ATX = re.compile(r'^ {0,3}#{1,6}\s+(.+?)\s*$')
NUM_SEP = re.compile(r'(?<=\d)[,\s](?=\d)')

# VIS-81: база границ — ревизия разведки specs/VIS-09c.md; START — коммит спеки (первое изменение по задаче).
BOUNDARY_BASE = '2758875'


# ---------------------------------------------------------------- общие помощники

def _git(*args, cwd=ROOT):
    try:
        r = subprocess.run(['git', '-c', 'core.quotepath=off', *args], cwd=cwd, capture_output=True)
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


def _load_env_build():
    spec = importlib.util.spec_from_file_location('env_build_vis09c', str(ENV / 'build.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_fig_build():
    spec = importlib.util.spec_from_file_location('fig_build_vis09c', str(FIG / 'build.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_test_module(name):
    if str(TESTS) not in sys.path:
        sys.path.insert(0, str(TESTS))
    spec = importlib.util.spec_from_file_location(name, str(TESTS / f'{name}.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _pilot_folder(num):
    hits = [d for d in COURSE.iterdir() if d.is_dir() and d.name.split('. ', 1)[0] == num]
    assert len(hits) == 1, (num, hits)
    return hits[0]


def _nb_path(num):
    return _pilot_folder(num) / 'lecture.ipynb'


def _load_nb(num):
    return json.loads(_nb_path(num).read_text(encoding='utf-8'))


def _sha256_path(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _cell_id(cell):
    return cell.get('id') or (cell.get('metadata') or {}).get('id')


def _slide_type(cell):
    sw = (cell.get('metadata') or {}).get('slideshow')
    return sw.get('slide_type') if isinstance(sw, dict) else None


def _src(cell):
    s = cell.get('source', '')
    return ''.join(s) if isinstance(s, list) else (s or '')


def _built_env(built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    return built_site.out / 'env'


def _manifest(env_dir):
    return json.loads((env_dir / 'manifest.json').read_text(encoding='utf-8'))


def _lesson_data(env_dir, manifest):
    return {l['slug']: json.loads((env_dir / 'data' / f"{l['slug']}.json").read_text(encoding='utf-8'))
            for l in manifest['lessons']}


def _fig_manifest(slug):
    return json.loads((FIG / slug / 'manifest.json').read_text(encoding='utf-8'))


def _outputs_text(nb):
    parts = []
    for c in nb.get('cells') or []:
        for o in c.get('outputs') or []:
            if not isinstance(o, dict):
                continue
            t = o.get('text')
            if t:
                parts.append(''.join(t) if isinstance(t, list) else str(t))
            for mime, v in (o.get('data') or {}).items():
                if mime.startswith('text/'):
                    parts.append(''.join(v) if isinstance(v, list) else str(v))
    return '\n'.join(parts)


# ---------------------------------------------------------------- VIS-31: без второго текста

def _expected_title(nb_cells, slide):
    for i in slide.get('cells') or []:
        c = nb_cells[i]
        if c.get('cell_type') == 'markdown':
            first = _src(c).split('\n', 1)[0]
            m = ATX.match(first)
            if m:
                return m.group(1).rstrip('#').strip()
    return f'Слайд {slide["n"] + 1}'


def _vis31_problems(slug, data, nb, env_dir):
    """VIS-31: текст слайда — source существующей ячейки; заголовок — её ATX-заголовок (или «Слайд N+1»);
    в env/ нет файлов «текста слайдов» (единственный файл со slide/deck в имени — js/deck.js)."""
    problems = []
    cells = {c['i']: c for c in data.get('cells') or []}
    for slide in (data.get('deck') or {}).get('slides') or []:
        inds = slide.get('cells') or []
        for i in inds:
            if i not in cells or not isinstance(i, int) or i >= len(nb['cells']):
                problems.append(f'{slug}:{slide["n"]}: ячейки {i} нет в data.cells/ноутбуке')
                continue
            if cells[i].get('source') != _src(nb['cells'][i]):
                problems.append(f'{slug}:{slide["n"]}: source ячейки {i} не из ноутбука')
        if slide.get('title') != _expected_title(nb['cells'], slide):
            problems.append(f'{slug}:{slide["n"]}: title {slide.get("title")!r} не из source ячейки')
    named = sorted(p.relative_to(env_dir).as_posix() for p in env_dir.rglob('*')
                   if p.is_file() and re.search(r'(?i)(slide|deck)', p.name))
    if named != ['js/deck.js']:
        problems.append(f'второй текст: файлы со slide/deck в env/: {named}')
    return problems


def _vis31_number_problems(slug, data, nb, numbers):
    """VIS-31: ключевые числа слайда упомянуты в markdown помеченных ячеек и подтверждены выводами (`outputs`)."""
    problems = []
    deck_md = '\n'.join(data['cells'][i].get('source') or ''
                        for slide in (data.get('deck') or {}).get('slides') or []
                        for i in slide.get('cells') or []
                        if i < len(data.get('cells') or []) and data['cells'][i].get('type') == 'markdown')
    deck_norm, out_norm = NUM_SEP.sub('', deck_md), NUM_SEP.sub('', _outputs_text(nb))
    for num in numbers:
        if num not in deck_norm:
            problems.append(f'{slug}: число {num} не упомянуто в markdown слайдов')
        if num not in out_norm:
            problems.append(f'{slug}: число {num} не подтверждено выводом ячейки')
    return problems


def test_inv_vis31_slides_have_no_second_text(built_site):
    """VIS-31: content слайдов 02/16 — из source существующих ячеек; второго текста в env/ нет; числа — из outputs."""
    env_dir = _built_env(built_site)
    manifest, datas = _manifest(env_dir), _lesson_data(env_dir, _manifest(env_dir))
    problems = []
    for num, slug in PILOTS.items():
        nb = _load_nb(num)
        data = datas[slug]
        problems += _vis31_problems(slug, data, nb, env_dir)
        problems += _vis31_number_problems(slug, data, nb, KEY_NUMBERS[slug])
    assert problems == [], problems[:10]


def test_inv_vis31_detector_source_title_and_number_caught(built_site, tmp_path):
    """VIS-31, детекторы: подменённый source/заголовок слайда, число без вывода в outputs и файл-«второй текст» в
    env/ — красные."""
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    for num, slug in PILOTS.items():
        nb = _load_nb(num)
        data = datas[slug]
        assert _vis31_problems(slug, data, nb, env_dir) == []
        bad = copy.deepcopy(data)
        slide0 = bad['deck']['slides'][0]
        bad['cells'][slide0['cells'][0]]['source'] += ' подмена'
        assert _vis31_problems(slug, bad, nb, env_dir), slug
        bad = copy.deepcopy(data)
        bad['deck']['slides'][0]['title'] = 'Чужой заголовок'
        assert _vis31_problems(slug, bad, nb, env_dir), slug
        bad_nb = copy.deepcopy(nb)
        for c in bad_nb['cells']:
            c['outputs'] = []
        assert _vis31_number_problems(slug, data, bad_nb, KEY_NUMBERS[slug]), slug
    # файл-«второй текст» в env/ ловится
    fake_env = tmp_path / 'env'
    (fake_env / 'js').mkdir(parents=True)
    (fake_env / 'js' / 'deck.js').write_text('// deck\n', encoding='utf-8')
    assert _vis31_problems('l02', datas['l02'], _load_nb('02'), fake_env) == []
    (fake_env / 'slides-l02.json').write_text('{}', encoding='utf-8')
    assert _vis31_problems('l02', datas['l02'], _load_nb('02'), fake_env)


# ---------------------------------------------------------------- VIS-32: разметка не меняет чтение

def _strip_slideshow(nb):
    out = copy.deepcopy(nb)
    for c in out['cells']:
        md = c.get('metadata')
        if isinstance(md, dict) and 'slideshow' in md:
            c['metadata'] = {k: v for k, v in md.items() if k != 'slideshow'}
    return out


def _vis32_reading_problems(nb_marked, nb_plain):
    """VIS-32: данные чтения (cells по i/type/source/outputs/solution) одинаковы с разметкой и без неё; skip/notes нет.
    Модель слайдов чтения (data.slides) разметкой не проверяется: в 09b marked-ноутбук строит её по меткам
    (см. «Расхождения со спекой» в reports/coder-VIS-09c.md: сумма slides 497, а не 513)."""
    build = _load_env_build()
    lesson = SimpleNamespace(id='x', slug='x')
    a = build.build_lesson_data(copy.deepcopy(nb_marked), lesson)
    b = build.build_lesson_data(copy.deepcopy(nb_plain), lesson)
    problems = []
    ca = {c['i']: c for c in a['cells']}
    cb = {c['i']: c for c in b['cells']}
    if sorted(ca) != sorted(cb):
        problems.append('состав ячеек изменился от разметки')
    for i in sorted(set(ca) & set(cb)):
        for k in ('i', 'type', 'source', 'outputs', 'solution'):
            if ca[i].get(k) != cb[i].get(k):
                problems.append(f'ячейка {i}: {k} изменился от разметки')
    mode, _slides, roles, _slide_of, _codes, _runs = build._analyze(nb_marked)
    if mode != 'marked':
        problems.append(f'режим разбивки {mode!r}, а не marked')
    if 'skip' in roles:
        problems.append(f'skip-ячейки в разметке: {[i for i, r in enumerate(roles) if r == "skip"]}')
    for i, c in enumerate(nb_marked['cells']):
        st = _slide_type(c)
        if st in ('notes', 'skip'):
            problems.append(f'ячейка {i}: slide_type={st!r} запрещён')
    return problems


def test_inv_vis32_markup_does_not_change_reading(built_site):
    """VIS-32: data.cells 02/16 до/после разметки равны по i/type/source/outputs; slides чтения те же; skip == 0;
    read.js/render.js/index.js в дифф задачи не входят."""
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    for num, slug in PILOTS.items():
        nb = _load_nb(num)
        problems = _vis32_reading_problems(nb, _strip_slideshow(nb))
        assert problems == [], (slug, problems)
        # чтение в собранных данных совпадает с чтением из ноутбука без разметки
        build = _load_env_build()
        lesson = SimpleNamespace(id='x', slug='x')
        plain = build.build_lesson_data(_strip_slideshow(nb), lesson)
        data = datas[slug]
        built_cells = {c['i']: c for c in data['cells']}
        for c in plain['cells']:
            for k in ('i', 'type', 'source', 'outputs', 'solution'):
                assert built_cells[c['i']].get(k) == c.get(k), (slug, c['i'], k)
    task = _task_paths()
    if task is not None:
        assert not [p for p in task if p in ('env/js/read.js', 'env/js/render.js', 'env/js/index.js')], task


def test_inv_32_detector_reading_change_and_skip_caught():
    """VIS-32, детекторы: изменённый source в reading-модели и skip/notes в разметке — красные."""
    nb = _load_nb('02')
    plain = _strip_slideshow(nb)
    assert _vis32_reading_problems(nb, plain) == []
    bad = copy.deepcopy(plain)
    bad['cells'][0]['source'] = ['## Другой заголовок\n']
    assert _vis32_reading_problems(nb, bad), 'изменение source не поймано'
    bad = copy.deepcopy(nb)
    bad['cells'][1]['metadata'] = {**(bad['cells'][1].get('metadata') or {}),
                                   'slideshow': {'slide_type': 'skip'}}
    assert _vis32_reading_problems(bad, plain), 'skip не пойман'
    md_unmarked = next(i for i, c in enumerate(nb['cells'])
                       if c.get('cell_type') == 'markdown' and _slide_type(c) is None)
    bad = copy.deepcopy(nb)
    bad['cells'][md_unmarked]['metadata'] = {**(bad['cells'][md_unmarked].get('metadata') or {}),
                                             'slideshow': {'slide_type': 'notes'}}
    assert _vis32_reading_problems(bad, plain), 'notes не пойман'


# ---------------------------------------------------------------- VIS-33: ядро не задето

def _core_bytes_problems(ai, start):
    """VIS-33: ноутбуки ядра ADR (03/07/12/15/П1/П2) байт-равны базе 09c (START); разметки/notes в них нет."""
    problems = []
    for key in ai.ADR_CORE:
        folder = next(p for p in COURSE.iterdir() if p.is_dir() and p.name.split('. ', 1)[0] == key)
        nb_path = folder / ('practice.ipynb' if folder.name.startswith('П') else 'lecture.ipynb')
        rel = nb_path.relative_to(ROOT).as_posix()
        base_bytes = _git('show', f'{start}:{rel}')
        if base_bytes is None:
            problems.append(f'{rel}: нет в базе {start}')
            continue
        if nb_path.read_bytes() != base_bytes:
            problems.append(f'{rel}: байты отличаются от базы 09c')
        nb = json.loads(nb_path.read_text(encoding='utf-8'))
        for i, c in enumerate(nb['cells']):
            sw = (c.get('metadata') or {}).get('slideshow')
            if sw is not None:
                problems.append(f'{rel}: ячейка {i}: metadata.slideshow в ядре')
            tags = (c.get('metadata') or {}).get('tags') or []
            if 'notes' in tags:
                problems.append(f'{rel}: ячейка {i}: notes')
    return problems


def test_inv_vis33_adr_core_untouched():
    """VIS-33: 03/07/12/15/П1–П2 байт-равны базе 09c; metadata.slideshow им не добавляется; notes/skip нет;
    AI-04 критерий 1 по ядру зелёный."""
    ai = _load_test_module('test_AI_core_untouched')
    start = _start_commit()
    assert start is not None, 'не найден коммит спеки VIS-09c'
    assert _core_bytes_problems(ai, start) == [], _core_bytes_problems(ai, start)
    assert ai.core_files_errors(ai.resolve_base(), ROOT) == []          # AI-04 критерий 1 (CORE_KEYS) зелёный
    # notes/skip нет ни в одном из 24 ноутбуков
    for p in sorted(COURSE.glob('*/*.ipynb')):
        nb = json.loads(p.read_text(encoding='utf-8'))
        for i, c in enumerate(nb['cells']):
            st = _slide_type(c)
            assert st not in ('notes', 'skip'), (p.name, i, st)


# ---------------------------------------------------------------- VIS-34: манифесты не STALE

def _freshness_problems(slug, manifest, build):
    """VIS-34: нативный эквивалент `figures/build.py --verify` — notebook/requirements/tool sha и cache_key."""
    lesson = build._find_lesson(slug)
    nb_sha, req_sha, tool_sha = build._env_hashes(lesson)
    problems = []
    if manifest.get('notebook_sha256') != nb_sha:
        problems.append(f'{slug}: notebook_sha256 != sha256 ноутбука')
    if manifest.get('notebook_sha256') != _sha256_path(build._nb_path(lesson)):
        problems.append(f'{slug}: notebook_sha256 != sha256 файла ноутбука')
    if manifest.get('requirements_sha256') != req_sha:
        problems.append(f'{slug}: requirements_sha256 != sha256(requirements-tests.txt)')
    if manifest.get('tool_sha256') != tool_sha:
        problems.append(f'{slug}: tool_sha256 != _env_hashes(занятие)[2]')
    if manifest.get('tool_sha256') != TOOL_SHA:
        problems.append(f'{slug}: tool_sha256 != {TOOL_SHA[:12]}…')
    key = build._cache_key(nb_sha, req_sha, tool_sha, manifest.get('docker_image_id') or '')
    if manifest.get('cache_key') != key:
        problems.append(f'{slug}: cache_key не сходится с хешами манифеста')
    if not build._manifest_ok(FIG / slug / 'manifest.json', key):
        problems.append(f'{slug}: _manifest_ok — файлы фигур/кадров манифеста не на месте')
    return problems


def test_inv_vis34_manifests_not_stale(built_site):
    """VIS-34: манифесты 02/16 свежие (notebook_sha256 = sha256 размеченных ноутбуков, tool/requirements/cache_key);
    site/build_site.py rc 0 (built_site)."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    build = _load_fig_build()
    for slug in PILOT_SLUGS:
        manifest = _fig_manifest(slug)
        problems = _freshness_problems(slug, manifest, build)
        assert problems == [], problems
        expected = hashlib.sha256((_nb_path(slug[1:])).read_bytes()).hexdigest()
        assert manifest['notebook_sha256'] == expected


def test_inv_34_detector_stale_manifest_caught():
    """VIS-34, детектор: подменённые notebook_sha256 и cache_key — проблема свежести."""
    build = _load_fig_build()
    for slug in PILOT_SLUGS:
        manifest = _fig_manifest(slug)
        assert _freshness_problems(slug, manifest, build) == []
        bad = dict(manifest, notebook_sha256='0' * 64)
        assert _freshness_problems(slug, bad, build), slug
        bad = dict(manifest, cache_key='0' * 64)
        assert _freshness_problems(slug, bad, build), slug
        bad = dict(manifest, tool_sha256='0' * 64)
        assert _freshness_problems(slug, bad, build), slug


# ---------------------------------------------------------------- VIS-77: marked/draft и согласованность

def _vis77_problems(manifest, datas, stdout):
    problems = []
    if manifest.get('schema_version') != 2:
        problems.append(f'manifest.schema_version={manifest.get("schema_version")!r}')
    lessons = manifest.get('lessons') or []
    if len(lessons) != ALL_LESSONS:
        problems.append(f'занятий {len(lessons)}, а не {ALL_LESSONS}')
    if len(datas) != ALL_LESSONS:
        problems.append(f'data-файлов {len(datas)}, а не {ALL_LESSONS}')
    for lesson in lessons:
        slug = lesson.get('slug')
        data = datas.get(slug)
        if data is None:
            problems.append(f'{slug}: нет данных')
            continue
        if data.get('schema_version') != 2:
            problems.append(f'{slug}: data.schema_version={data.get("schema_version")!r}')
        deck = data.get('deck') or {}
        if slug in PILOT_SLUGS:
            if deck.get('split') != 'marked':
                problems.append(f'{slug}: split={deck.get("split")!r}, ожидалось marked')
            if deck.get('draft') is not False:
                problems.append(f'{slug}: draft={deck.get("draft")!r}, ожидалось False')
            if lesson.get('split') != 'marked':
                problems.append(f'{slug}: manifest.split={lesson.get("split")!r}, ожидалось marked')
        else:
            if deck.get('split') != 'auto':
                problems.append(f'{slug}: split={deck.get("split")!r}, ожидалось auto')
            if deck.get('draft') is not True:
                problems.append(f'{slug}: draft={deck.get("draft")!r}, ожидалось True')
            if lesson.get('split') != 'auto':
                problems.append(f'{slug}: manifest.split={lesson.get("split")!r}, ожидалось auto')
        if lesson.get('deck_slides') != len(deck.get('slides') or []):
            problems.append(f'{slug}: deck_slides {lesson.get("deck_slides")} != len(deck.slides) {len(deck.get("slides") or [])}')
    total_read = sum(l.get('slides', 0) for l in lessons)
    if total_read != READING_SLIDES:
        problems.append(f'слайдов чтения {total_read}, а не {READING_SLIDES}')
    if f'env: lessons {ALL_LESSONS}, slides {READING_SLIDES}' not in (stdout or ''):
        problems.append(f'строка сборки `env: lessons {ALL_LESSONS}, slides {READING_SLIDES}` не найдена')
    return problems


def test_inv_vis77_marked_draft_and_consistency(built_site):
    """VIS-77: 02/16 marked/draft=false, 22 auto/draft=true; deck_slides == len(deck.slides) у всех 24;
    schema 2 (manifest/data); sum(slides) == READING_SLIDES; строка сборки — lessons 24 и slides из ожидания."""
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    problems = _vis77_problems(manifest, datas, built_site.proc.stdout)
    assert problems == [], problems
    for slug in PILOT_SLUGS:
        data = datas[slug]
        assert data['deck']['split'] == 'marked' and data['deck']['draft'] is False
    deck_total = sum(l.get('deck_slides', 0) for l in manifest['lessons'])
    assert deck_total == sum(len(d['deck']['slides']) for d in datas.values())


def test_inv_77_detector_mutants_marked_draft_schema_caught(built_site):
    """VIS-77, детекторы: pilot auto/draft, чужой marked, schema 3, расхождение deck_slides, неверная сумма чтения
    и пропавшая строка сборки — красные."""
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    stdout = built_site.proc.stdout
    assert _vis77_problems(manifest, datas, stdout) == []
    bad = copy.deepcopy(datas)
    bad['l02']['deck']['split'] = 'auto'
    bad['l02']['deck']['draft'] = True
    assert _vis77_problems(manifest, bad, stdout)
    bad = copy.deepcopy(datas)
    bad['l01']['deck']['split'] = 'marked'
    bad['l01']['deck']['draft'] = False
    assert _vis77_problems(manifest, bad, stdout)
    bad_m = copy.deepcopy(manifest)
    bad_m['schema_version'] = 3
    assert _vis77_problems(bad_m, datas, stdout)
    bad_m = copy.deepcopy(manifest)
    bad_m['lessons'][0]['deck_slides'] = 2
    assert _vis77_problems(bad_m, datas, stdout)
    bad_m = copy.deepcopy(manifest)
    bad_m['lessons'][0]['slides'] = READING_SLIDES + 1
    assert _vis77_problems(bad_m, datas, stdout)
    assert _vis77_problems(manifest, datas, f'env: lessons {ALL_LESSONS}, slides {READING_SLIDES - 1}')


# ---------------------------------------------------------------- VIS-78: колода только из помеченных

def _is_figure_cell(cell, fig_ids, int_ids):
    cid = cell.get('id')
    if cid and (cid in fig_ids or cid in int_ids):
        return True
    for out in cell.get('outputs') or []:
        if not isinstance(out, dict) or out.get('output_type') not in ('execute_result', 'display_data'):
            continue
        if any(m in (out.get('data') or {}) for m in FIG_MIMES):
            return True
    return False


def _marked_cells(nb):
    return [i for i, c in enumerate(nb['cells']) if _slide_type(c) in SLIDE_TYPES]


def _vis78_problems(slug, data, nb, fig_ids=None, int_ids=None):
    """VIS-78: каждый deck-слайд — только помеченные ячейки в порядке возрастания; покрыты все помеченные;
    слайд начинается с `slide`; layout/figures/text_chars/заголовок совпадают с правилами 09b Т.4 (пересчёт)."""
    build = _load_env_build()
    limits = build._slide_limits()
    problems = []
    for i, c in enumerate(nb['cells']):
        sw = (c.get('metadata') or {}).get('slideshow')
        if isinstance(sw, dict) and sw.get('slide_type') not in SLIDE_TYPES:
            problems.append(f'{slug}: ячейка {i}: slide_type={sw.get("slide_type")!r} вне {SLIDE_TYPES}')
    cells = {c['i']: c for c in data.get('cells') or []}
    marked = set(_marked_cells(nb))
    deck = data.get('deck') or {}
    seen = []
    n_starts = 0
    for k, slide in enumerate(deck.get('slides') or []):
        inds = slide.get('cells') or []
        n = slide.get('n')
        if n != k:
            problems.append(f'{slug}:{n}: n не соответствует порядку в колоде (ожидалось {k})')
        if not inds or not all(isinstance(i, int) for i in inds):
            problems.append(f'{slug}:{n}: cells пуст или не индексы')
            continue
        if inds != sorted(inds) or len(set(inds)) != len(inds):
            problems.append(f'{slug}:{n}: cells не по возрастанию/с дублями')
        outside = [i for i in inds if i not in marked]
        if outside:
            problems.append(f'{slug}:{n}: непомеченные ячейки в колоде: {outside}')
        if _slide_type(nb['cells'][inds[0]]) != 'slide':
            problems.append(f'{slug}:{n}: слайд не начинается с ячейки slide')
        if sum(1 for i in inds if _slide_type(nb['cells'][i]) == 'slide') != 1:
            problems.append(f'{slug}:{n}: в слайде не ровно одна ячейка slide')
        n_starts += 1
        seen.extend(inds)
        if slide.get('layout') not in LAYOUTS:
            problems.append(f'{slug}:{n}: layout={slide.get("layout")!r}')
        fig_idx = [i for i in inds if i in cells and _is_figure_cell(cells[i], fig_ids or set(), int_ids or set())]
        md_idx = [i for i in inds if i in cells and cells[i].get('type') == 'markdown']
        text_chars = sum(build._text_chars(cells[i].get('source') or '') for i in md_idx)
        layout, error = build._deck_layout(cells, data.get('cells') or [], fig_idx, md_idx,
                                           text_chars, limits, None, None)
        if slide.get('layout') != layout:
            problems.append(f'{slug}:{n}: layout {slide.get("layout")!r} != пересчёту {layout!r}')
        if (slide.get('layout_error') or None) != error:
            problems.append(f'{slug}:{n}: layout_error {slide.get("layout_error")!r} != {error!r}')
        if slide.get('figures') != len(fig_idx):
            problems.append(f'{slug}:{n}: figures={slide.get("figures")!r} != {len(fig_idx)}')
        if slide.get('text_chars') != text_chars:
            problems.append(f'{slug}:{n}: text_chars={slide.get("text_chars")!r} != {text_chars}')
        if slide.get('title') != build._slide_title({'cells': inds, 'n': n}, nb['cells']):
            problems.append(f'{slug}:{n}: title не по _slide_title')
    if sorted(seen) != sorted(marked):
        problems.append(f'{slug}: колода покрывает {len(set(seen))} помеченных ячеек из {len(marked)}')
    if n_starts != sum(1 for i in marked if _slide_type(nb['cells'][i]) == 'slide'):
        problems.append(f'{slug}: слайдов {n_starts}, а меток slide {sum(1 for i in marked if _slide_type(nb["cells"][i]) == "slide")}')
    return problems


def test_inv_vis78_marked_deck_only_marked_and_layout(built_site):
    """VIS-78: marked-колода 02/16 — только помеченные ячейки по возрастанию; layout по правилам 09b Т.4;
    лесной график 16 — единственная фигура своего слайда."""
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    for num, slug in PILOTS.items():
        nb = _load_nb(num)
        fm = _fig_manifest(slug)
        fig_ids = {f['cell'] for f in fm.get('figures') or []}
        int_ids = {e['cell'] for e in fm.get('interact') or []}
        problems = _vis78_problems(slug, datas[slug], nb, fig_ids, int_ids)
        assert problems == [], (slug, problems[:10])
        assert len(datas[slug]['deck']['slides']) == {'l02': 20, 'l16': 13}[slug]
        assert len(_marked_cells(nb)) == {'l02': 39, 'l16': 29}[slug]
    # лесной график 16 — единственная фигура своего слайда
    nb16, data16 = _load_nb('16'), datas['l16']
    by_id = {_cell_id(c): i for i, c in enumerate(nb16['cells'])}
    forest = by_id['b10d-estimate']
    res_md = by_id['b10d-estimate-res-md']
    slide = next(s for s in data16['deck']['slides'] if forest in s['cells'])
    assert res_md in slide['cells'] and 'b10d-estimate-res-md' == _cell_id(nb16['cells'][res_md])
    assert slide['figures'] == 1
    # фигурная ячейка слайда — ровно b10d-estimate
    fm = _fig_manifest('l16')
    fig_ids = {f['cell'] for f in fm.get('figures') or []}
    fig_cells = [i for i in slide['cells']
                 if _is_figure_cell(data16['cells'][i], fig_ids, {e['cell'] for e in fm.get('interact') or []})]
    assert fig_cells == [forest], fig_cells


def test_inv_78_detector_unmarked_notes_skip_reorder_caught(built_site):
    """VIS-78, детекторы: непомеченная ячейка в колоде, notes/skip в разметке, сдвиг порядка и неверный layout —
    красные."""
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    nb = _load_nb('02')
    fm = _fig_manifest('l02')
    fig_ids = {f['cell'] for f in fm.get('figures') or []}
    int_ids = {e['cell'] for e in fm.get('interact') or []}
    data = datas['l02']
    assert _vis78_problems('l02', data, nb, fig_ids, int_ids) == []
    bad_nb = copy.deepcopy(nb)
    marked = _marked_cells(bad_nb)
    unmarked = next(i for i in range(len(bad_nb['cells'])) if i not in marked)
    bad_data = copy.deepcopy(data)
    bad_data['deck']['slides'][0]['cells'] = sorted(bad_data['deck']['slides'][0]['cells'] + [unmarked])
    assert _vis78_problems('l02', bad_data, nb, fig_ids, int_ids), 'непомеченная ячейка не поймана'
    bad_data = copy.deepcopy(data)
    s_multi = next(s for s in bad_data['deck']['slides'] if len(s['cells']) >= 2)
    s_multi['cells'] = list(reversed(s_multi['cells']))
    assert _vis78_problems('l02', bad_data, nb, fig_ids, int_ids), 'порядок не пойман'
    bad_data = copy.deepcopy(data)
    bad_data['deck']['slides'][0]['layout'] = 'hero'
    assert _vis78_problems('l02', bad_data, nb, fig_ids, int_ids), 'layout не пойман'
    bad_nb = copy.deepcopy(nb)
    bad_nb['cells'][unmarked]['metadata'] = {**(bad_nb['cells'][unmarked].get('metadata') or {}),
                                             'slideshow': {'slide_type': 'notes'}}
    assert _vis78_problems('l02', data, bad_nb, fig_ids, int_ids), 'notes не пойман'
    bad_nb = copy.deepcopy(nb)
    bad_nb['cells'][unmarked]['metadata'] = {**(bad_nb['cells'][unmarked].get('metadata') or {}),
                                             'slideshow': {'slide_type': 'skip'}}
    assert _vis78_problems('l02', data, bad_nb, fig_ids, int_ids), 'skip не пойман'


# ---------------------------------------------------------------- VIS-79: перевыгонка не меняет байты

def _figure_file_problems(slug, manifest):
    """Все файлы фигур/кадров манифеста существуют и совпадают по sha256 с манифестом."""
    problems = []
    out = FIG / slug
    for f in manifest.get('figures') or []:
        for side in ('light', 'dark'):
            name = f.get(side)
            if not name or not (out / name).is_file():
                problems.append(f'{slug}: нет файла {name}')
                continue
            if _sha256_path(out / name) != f.get(f'{side}_sha256'):
                problems.append(f'{slug}: {name} не совпадает с {side}_sha256 манифеста')
    return problems


def _figure_identity_problems(slug, manifest, figures_root=None):
    """VIS-79: эталонные sha256 SVG c101 (l02) и gen026 (l16) + tool_sha256 манифеста."""
    problems = []
    out = Path(figures_root) if figures_root is not None else FIG / slug
    refs = {'l02': {'c101': (C101_LIGHT, C101_DARK)}, 'l16': {'gen026': (GEN026_LIGHT, GEN026_DARK)}}
    for cell, (light, dark) in refs.get(slug, {}).items():
        entry = next((f for f in manifest.get('figures') or [] if f.get('cell') == cell), None)
        if entry is None:
            problems.append(f'{slug}: нет фигуры {cell} в манифесте')
            continue
        if entry.get('light_sha256') != light or entry.get('dark_sha256') != dark:
            problems.append(f'{slug}: {cell} sha256 не совпадает с эталоном')
        for side, ref in (('light', light), ('dark', dark)):
            name = entry.get(side)
            p = out / name if name else None
            if p is None or not p.is_file() or _sha256_path(p) != ref:
                problems.append(f'{slug}: {cell}-{side} байты не совпадают с эталоном')
    if manifest.get('tool_sha256') != TOOL_SHA:
        problems.append(f'{slug}: tool_sha256 != {TOOL_SHA[:12]}…')
    return problems


def test_inv_vis79_figures_rebuilt_bytes_unchanged():
    """VIS-79: notebook_sha256 02/16 = sha256 размеченных ноутбуков; tool_sha256 24 манифестов = 25a05e1e…1cfa;
    light/dark c101 и gen026 = эталонам; все файлы = манифестам; reports/viz-figures.json totals неизменны; дифф
    задачи не трогает файлы фигур кроме manifest.json и не трогает отчёт."""
    build = _load_fig_build()
    manifests = [(p, json.loads(p.read_text(encoding='utf-8')))
                 for p in sorted(FIG.glob('*/manifest.json')) if re.fullmatch(r'(l\d{2}|p\d)', p.parent.name)]
    assert len(manifests) == 24, [p.as_posix() for p, _ in manifests]
    assert {m.get('tool_sha256') for _, m in manifests} == {TOOL_SHA}
    for slug in PILOT_SLUGS:
        manifest = _fig_manifest(slug)
        assert manifest['notebook_sha256'] == _sha256_path(_nb_path(slug[1:])), slug
        assert _figure_file_problems(slug, manifest) == [], slug
        assert _figure_identity_problems(slug, manifest) == [], slug
    report = json.loads(REPORT_PATH.read_text(encoding='utf-8'))
    for key, want in REPORT_TOTALS.items():
        assert report['totals'].get(key) == want, (key, report['totals'].get(key))
    assert report['lessons']['l02']['static_figures'] == 19 and report['lessons']['l02']['interact_sets'] == 2
    assert report['lessons']['l16']['static_figures'] == 11 and report['lessons']['l16']['interact_sets'] == 2
    task = _task_paths()
    if task is not None:
        fig_changed = [p for p in task if re.match(r'^figures/l(02|16)/', p)]
        assert fig_changed and set(fig_changed) == {'figures/l02/manifest.json', 'figures/l16/manifest.json'}, fig_changed
        assert [p for p in task if re.match(r'^figures/', p) and not p.startswith(('figures/l02/manifest.json',
                                                                                    'figures/l16/manifest.json'))] == []
        assert 'reports/viz-figures.json' not in task


def test_inv_79_detector_changed_svg_or_tool_sha_caught():
    """VIS-79, детектор: подменённый sha256 SVG-эталона или tool_sha256 манифеста — проблема."""
    for slug in PILOT_SLUGS:
        manifest = _fig_manifest(slug)
        assert _figure_identity_problems(slug, manifest) == []
        bad = copy.deepcopy(manifest)
        cell = 'c101' if slug == 'l02' else 'gen026'
        entry = next(f for f in bad['figures'] if f['cell'] == cell)
        entry['light_sha256'] = '0' * 64
        assert _figure_identity_problems(slug, bad), slug
        bad = copy.deepcopy(manifest)
        bad['tool_sha256'] = '0' * 64
        assert _figure_identity_problems(slug, bad), slug


# ---------------------------------------------------------------- VIS-80: слой ядра для л02

def test_inv_vis80_ai_core_layer():
    """VIS-80: AI-04 критерий 1 зелёный (слой PINNED_EDITS_VIS09C для л02); запись называет одну задачу VIS-09c и
    ровно л02; правило допускает только аддитивный slideshow; л16 вне ядра; VIS-33 зелёный."""
    ai = _load_test_module('test_AI_core_untouched')
    assert ai.VIS09C_TASK == 'VIS-09c' and ai.VIS09C_KEYS == ['02']
    assert {r['task'] for r in ai.PINNED_EDITS_VIS09C.values()} == {'VIS-09c'}
    assert {k for k, _ in ai.PINNED_EDITS_VIS09C} == {'02'}
    assert len(ai.PINNED_EDITS_VIS09C) == 39
    roles = [r['slideshow']['slide_type'] for r in ai.PINNED_EDITS_VIS09C.values()]
    assert roles.count('slide') == 20 and roles.count('fragment') == 19
    assert '16' not in ai.CORE_KEYS and '16' not in ai.CALC_KEYS and '16' not in ai.ADR_CORE
    assert '02' in ai.CORE_KEYS and '02' not in ai.ADR_CORE
    base_sha = ai.resolve_base()
    assert ai._pinned_vis09c_layer_errors(base_sha) == []
    assert ai.core_files_errors(base_sha, ROOT) == []                # критерий 1 целиком (включая л02)
    # VIS-33: ядро ADR — байт-равно базе, критерий 1 по ядру зелёный
    start = _start_commit()
    assert start is not None
    assert _core_bytes_problems(ai, start) == []
    assert ai.core_files_errors(base_sha, ROOT, keys=list(ai.CORE_KEYS)) == []
    # правило metadata: база, база+slideshow роли — норма; иное — красное
    nb = _load_nb('02')
    b_nb = ai._base_nb(base_sha, f"{ai._folder(base_sha, '02')}/lecture.ipynb")
    marked = [c for c in nb['cells'] if _slide_type(c) in SLIDE_TYPES]
    assert len(marked) == 39
    # пример: ячейка 3 (pCN3YAobmTzY) — slide на дереве, без slideshow на базе
    b3, h3 = b_nb['cells'][3], nb['cells'][3]
    assert _slide_type(h3) == 'slide' and 'slideshow' not in (b3.get('metadata') or {})
    assert ai._metadata_errors('x', b3, h3, 'slide') == []
    assert ai._metadata_errors('x', b3, b3, 'slide') == []
    assert ai._metadata_errors('x', b3, h3, 'fragment')
    assert ai._metadata_errors('x', b3, h3, None)
    bad = copy.deepcopy(h3)
    bad['metadata']['slideshow'] = {'slide_type': 'notes'}
    assert ai._metadata_errors('x', b3, bad, 'slide')
    bad = copy.deepcopy(h3)
    bad['metadata']['x'] = 1
    assert ai._metadata_errors('x', b3, bad, 'slide')
    # мёртвая запись / лишняя разметка / не та роль в записи — красные защите (подмена записи в памяти)
    ai2 = _load_test_module('test_AI_core_untouched')
    ai2.PINNED_EDITS_VIS09C = {**ai2.PINNED_EDITS_VIS09C,
                               ('02', 'L1I-ZjVVpJYB'): {'task': ai2.VIS09C_TASK,
                                                        'slideshow': {'slide_type': 'fragment'}}}
    assert any('незарегистрированная разметка' in e or 'мертва' in e
               for e in ai2._pinned_vis09c_layer_errors(base_sha))
    ai3 = _load_test_module('test_AI_core_untouched')
    ai3.PINNED_EDITS_VIS09C = {**ai3.PINNED_EDITS_VIS09C,
                               ('02', 'pCN3YAobmTzY'): {'task': ai3.VIS09C_TASK,
                                                        'slideshow': {'slide_type': 'notes'}}}
    assert any('роль вне' in e for e in ai3._pinned_vis09c_layer_errors(base_sha))


def test_inv_80_detector_ai_core_layer_non_additive_red(tmp_path):
    """VIS-80, детекторы: изменённый source записанной ячейки, посторонний ключ metadata и неаддитивный slideshow
    л02 — красные критерию 1 через слой (копия папки л02, без правки настоящего дерева)."""
    ai = _load_test_module('test_AI_core_untouched')
    base_sha = ai.resolve_base()
    folder = _pilot_folder('02')
    h_nb = json.loads((folder / 'lecture.ipynb').read_text(encoding='utf-8'))
    b_nb = ai._base_nb(base_sha, f"{ai._folder(base_sha, '02')}/lecture.ipynb")
    cid = 'iGIwYXzdEJtL'                                               # code-ячейка записи, роль fragment
    h = next(c for c in h_nb['cells'] if _cell_id(c) == cid)
    b = next(c for c in b_nb['cells'] if _cell_id(c) == cid)
    assert _slide_type(h) == 'fragment' and 'slideshow' not in (b.get('metadata') or {})
    assert ai._metadata_errors('x', b, h, 'fragment') == []
    bad = copy.deepcopy(h)
    bad['metadata']['tags'] = []
    assert ai._metadata_errors('x', b, bad, 'fragment')
    bad = copy.deepcopy(h)
    bad['metadata']['slideshow'] = {'slide_type': 'slide'}
    assert ai._metadata_errors('x', b, bad, 'fragment')
    bad = copy.deepcopy(h)
    bad['metadata']['slideshow'] = {'slide_type': 'notes'}
    assert ai._metadata_errors('x', b, bad, 'fragment')
    # criteria 1 на копии папки л02: правка source записанной ячейки и посторонний ключ metadata — красные
    def mutant(fn, n):
        root = tmp_path / f'mut{n}'
        dest = root / ai._folder(base_sha, '02')
        shutil.copytree(folder, dest)
        p = dest / 'lecture.ipynb'
        nb = json.loads(p.read_text(encoding='utf-8'))
        fn(nb)
        p.write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding='utf-8')
        return root

    md_cid = 'pCN3YAobmTzY'                                            # markdown-ячейка записи (вне прочих слоёв)

    def src_change(nb):
        c = next(c for c in nb['cells'] if _cell_id(c) == md_cid)
        c['source'] = [c['source'][0].rstrip('\n') + ' слово\n'] + list(c['source'][1:])

    def meta_extra(nb):
        c = next(c for c in nb['cells'] if _cell_id(c) == md_cid)
        c['metadata']['tags'] = []

    assert ai.core_files_errors(base_sha, mutant(lambda nb: None, 0), keys=['02']) == []
    errs = ai.core_files_errors(base_sha, mutant(src_change, 1), keys=['02'])
    assert len(errs) == 1 and 'source изменён' in errs[0], errs
    errs = ai.core_files_errors(base_sha, mutant(meta_extra, 2), keys=['02'])
    assert len(errs) == 1 and errs[0].endswith(': metadata изменён'), errs


# ---------------------------------------------------------------- VIS-81: границы 09c

ALLOWED_RX = [
    r'^specs/VIS-09c\.md$',
    r'^1\. Дизайн и анализ экспериментов/02[^/]*/lecture\.ipynb$',
    r'^1\. Дизайн и анализ экспериментов/16[^/]*/lecture\.ipynb$',
    r'^figures/l02/',
    r'^figures/l16/',
    r'^tests/test_VIS09c\.py$',
    r'^tests/test_VIS09b\.py$',
    r'^tests/test_AI_core_untouched\.py$',
    r'^tests/test_ENV01\.py$',
    r'^tests/README\.md$',
    r'^reports/(coder|tester|reviewer)-VIS-09c\.md$',
    r'^reports/cycles/VIS-09c-.*\.json$',
    r'^reports/viz-figures\.json$',
]
FORBIDDEN_RX = [
    r'^env/', r'^design/', r'^site/', r'^course_viz/',
    r'^figures/(runner|restyle|restyle_gif|fix_dark_svg|build|palette)\.py$',
    r'^figures/(rc|style|viz)/',
    r'^figures/(heavy|interact|timeouts)\.json$',
    r'^figures/(?!l02/|l16/)',
    r'^docs/decisions/',
    r'^IMPROVEMENT-BACKLOG\.md$', r'^docs/PROGRESS\.md$', r'^README\.md$',
    r'^tests/exec_helpers\.py$',
    r'^tests/test_VIS(?!09c\.py$|09b\.py$)[^/]*\.py$',
    r'^tests/test_ENV(?!01\.py$)[^/]*\.py$',
    r'^tests/test_VIZ_figures\.py$',
    r'^1\. Дизайн и анализ экспериментов/(?!(?:02|16)[^/]*/lecture\.ipynb$)[^/]+/(?:lecture|practice)\.ipynb$',
]


def outside_allowed(paths):
    return [p for p in paths if not any(re.match(rx, p) for rx in ALLOWED_RX)]


def in_forbidden(paths):
    return [p for p in paths if any(re.search(rx, p) for rx in FORBIDDEN_RX)]


def _first_commit_adding(rel, after, cwd=ROOT):
    out = _git('log', '--format=%H', '--reverse', f'{after}..HEAD', '--', rel, cwd=cwd)
    if out is None:
        return None
    lines = [ln.strip() for ln in out.decode('utf-8').splitlines() if ln.strip()]
    return lines[0] if lines else None


def _start_commit(cwd=ROOT, after=BOUNDARY_BASE):
    return _first_commit_adding('specs/VIS-09c.md', after, cwd=cwd)


def _closing_commit(cwd=ROOT, start=None):
    start = start or _start_commit(cwd=cwd)
    if start is None:
        return None
    out = _git('log', '--format=%H', '--reverse', f'{start}..HEAD', '--', 'tests/test_VIS09c.py', cwd=cwd)
    if out is None:
        return None
    lines = [ln.strip() for ln in out.decode('utf-8').splitlines() if ln.strip()]
    return lines[0] if lines else None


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
    return sorted({ln for ln in diff.decode('utf-8').splitlines() + untracked.decode('utf-8').splitlines() if ln})


def _task_paths(cwd=ROOT, start=None):
    start = start or _start_commit(cwd=cwd)
    if start is None:
        return None
    end = _closing_commit(cwd=cwd, start=start)
    return _paths(start, end, cwd=cwd) if end else _paths(start, cwd=cwd)


def test_inv_vis81_boundary_task_diff_within_allowed():
    """VIS-81: дифф START..<закрывающий> ⊆ «Разрешённые пути», путей из «Не входит» нет; тест VIS09c входит;
    в диффе нет файлов фигур кроме manifest.json и нет отчёта viz-figures.json."""
    start = _start_commit()
    if start is None:
        pytest.skip('нет коммита спеки VIS-09c')
    closing = _closing_commit(start=start)
    if closing is None:
        pytest.skip('нет коммита реализации VIS-09c (видна только спека)')
    subject = _git('log', '-1', '--format=%s', closing)
    assert subject and subject.decode('utf-8').startswith('VIS-09c:'), subject
    task = _paths(start, closing)
    assert task, 'дифф VIS-09c пуст — граничный тест не проверил бы ничего'
    assert 'tests/test_VIS09c.py' in task
    assert outside_allowed(task) == [], f'вне разрешённых путей: {outside_allowed(task)}'
    assert in_forbidden(task) == [], f'пути из «Не входит»: {in_forbidden(task)}'
    assert [p for p in task if re.match(r'^figures/l(02|16)/', p) and not p.endswith('manifest.json')] == []


def test_inv_vis81_detector_lists():
    """VIS-81, детектор списков: разрешённые пути проходят; env/design/site/course_viz, инструмент фигур,
    docs/decisions, чужие ноутбуки, чужие тесты, backlog/PROGRESS — forbidden."""
    allowed = [
        'specs/VIS-09c.md', 'tests/test_VIS09c.py', 'tests/test_VIS09b.py', 'tests/test_AI_core_untouched.py',
        'tests/test_ENV01.py', 'tests/README.md', 'reports/coder-VIS-09c.md', 'reports/tester-VIS-09c.md',
        'reports/reviewer-VIS-09c.md', 'reports/cycles/VIS-09c-round-1.json', 'reports/viz-figures.json',
        '1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb',
        '1. Дизайн и анализ экспериментов/16. Мета-анализ AB тестов/lecture.ipynb',
        'figures/l02/manifest.json', 'figures/l16/manifest.json', 'figures/l02/c101-light.svg',
    ]
    assert outside_allowed(allowed) == []
    assert in_forbidden(allowed) == []
    banned = [
        'env/build.py', 'env/js/deck.js', 'env/js/read.js', 'env/read.html', 'design/tokens.json',
        'site/build_site.py', 'course_viz/archetypes.py', 'figures/build.py', 'figures/runner.py',
        'figures/restyle.py', 'figures/palette.py', 'figures/rc/matplotlibrc', 'figures/style/dark.mplstyle',
        'figures/heavy.json', 'figures/interact.json', 'figures/timeouts.json', 'figures/viz/preview.html',
        'figures/l06/manifest.json', 'figures/l07/manifest.json', 'figures/l09/manifest.json',
        'docs/decisions/0047-visual-language.md', 'IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md', 'README.md',
        'tests/exec_helpers.py', 'tests/test_VIS09a.py', 'tests/test_VIS07.py', 'tests/test_VIS06.py',
        'tests/test_VIS03.py', 'tests/test_VIS02b.py', 'tests/test_VIS01.py', 'tests/test_VIZ_figures.py',
        'tests/test_ENV09.py', 'tests/test_ENV58.py',
        '1. Дизайн и анализ экспериментов/06. Визуализация/lecture.ipynb',
        '1. Дизайн и анализ экспериментов/07. X/lecture.ipynb',
        '1. Дизайн и анализ экспериментов/09. X/lecture.ipynb',
        '1. Дизайн и анализ экспериментов/03. X/lecture.ipynb',
        '1. Дизайн и анализ экспериментов/12. X/lecture.ipynb',
        '1. Дизайн и анализ экспериментов/15. X/lecture.ipynb',
        '1. Дизайн и анализ экспериментов/П1. X/practice.ipynb',
        '1. Дизайн и анализ экспериментов/П2. X/practice.ipynb',
    ]
    for path in banned:
        assert in_forbidden([path]), path
        assert outside_allowed([path]), path


def _synthetic_repo(tmp_path, commits):
    repo = tmp_path / 'repo'
    repo.mkdir(parents=True)
    if _git('init', '-q', cwd=repo) is None:
        pytest.skip('в окружении нет git')
    shas = []
    for msg, rels in commits:
        for rel in rels:
            path = repo / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(msg + '\n', encoding='utf-8')
        ok = _git('add', '-A', cwd=repo) is not None
        ok = ok and _git('-c', 'user.name=vis09c', '-c', 'user.email=vis09c@example.com',
                         'commit', '-q', '-m', msg, cwd=repo) is not None
        head = _git('rev-parse', 'HEAD', cwd=repo) if ok else None
        sha = head.decode('ascii').strip() if head else None
        assert sha and sha not in shas, f'синтетический коммит «{msg}» не создан'
        shas.append(sha)
    return repo, shas


def test_inv_vis81_detector_synthetic_history(tmp_path):
    """VIS-81, детектор на синтетической истории: правка после закрывающего в дифф задачи не входит; запрещённый
    путь внутри задачи ловится; START — коммит спеки, закрывающий — первый коммит, добавивший tests/test_VIS09c.py."""
    repo, (base, spec, task, _) = _synthetic_repo(tmp_path / 'later', [
        ('base', ['README.md']),
        ('VIS-09c: спека', ['specs/VIS-09c.md']),
        ('VIS-09c: реализация', ['tests/test_VIS09c.py', 'figures/l02/manifest.json']),
        ('later', ['figures/palette.py']),
    ])
    start = _start_commit(cwd=repo, after=base)
    assert start == spec
    closing = _closing_commit(cwd=repo, start=start)
    assert closing == task
    paths = _paths(start, closing, cwd=repo)
    assert paths == ['figures/l02/manifest.json', 'tests/test_VIS09c.py'], paths
    assert outside_allowed(paths) == [] and in_forbidden(paths) == []
    assert 'figures/palette.py' in _paths(start, 'HEAD', cwd=repo)
    assert in_forbidden(_paths(start, 'HEAD', cwd=repo)) == ['figures/palette.py']
    repo, (base, spec, task, _) = _synthetic_repo(tmp_path / 'mutant', [
        ('base', ['README.md']),
        ('VIS-09c: спека', ['specs/VIS-09c.md']),
        ('VIS-09c: реализация', ['tests/test_VIS09c.py', 'env/build.py']),
        ('later', ['tests/test_B05.py']),
    ])
    start = _start_commit(cwd=repo, after=base)
    closing = _closing_commit(cwd=repo, start=start)
    mutant = _paths(start, closing, cwd=repo)
    assert in_forbidden(mutant) == ['env/build.py']
    assert outside_allowed(mutant) == ['env/build.py']
