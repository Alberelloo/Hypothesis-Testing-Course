"""VIS-09c — разметка `metadata.slideshow` пилотных лекций 02 и 16 (specs/VIS-09c.md): настоящая marked-колода
без пометки draft, forest plot-«герой» 16, перевыгонка фигур 02/16 без изменения байтов, слой ядра
`PINNED_EDITS_VIS09C` для лекции 02, ре-бейзлайн `test_VIS09b.py::test_vis29_layouts_are_computed_on_build`.

Инварианты:
  VIS-31 (контентный)          без второго текста: cells колоды — существующие ячейки ноутбука (source равен),
                               заголовок — по `_deck_slide_title` и подстрока source ячейки (VIS-09d: ATX relaxed →
                               bold-лид → предшествующий ATX H2–H4 → «Слайд N+1»); в env/ нет файлов «текста слайдов»;
                               ключевые числа слайдов (115 520; μ̂=0.01237, I²=57.4%, 0.018) подтверждены outputs.
  VIS-32 (контентный)          разметка не меняет чтение: data.cells по i/type/source/outputs и slides чтения равны
                               для ноутбука с разметкой и без metadata.slideshow (база — ноутбук без разметки);
                               skip == 0; read.js/render.js/index.js не тронуты.
  VIS-33 (контентный)          ядро 03/07/12/15/П1–П2 байт-равно базе 09c (START); metadata.slideshow им не добавлен;
                               notes/skip нет ни в одном ноутбуке; AI-04 критерий 1 по ядру зелёный.
  VIS-34 (структурный)         манифесты фигур 02/16 не STALE: notebook_sha256 = sha256 ноутбука, tool/requirements
                               sha и cache_key сходятся (нативный эквивалент `--verify`); site/build_site.py rc 0.
  VIS-77 (структурный+контент) 02/16 — marked/draft=false, остальные 22 — auto/draft=true; deck_slides ==
                               len(deck.slides) у всех 24; schema_version == 2 (manifest и data); sum(slides) ==
                               READING_SLIDES (513), чтение 02/16 — 30/19, колода 02/16 — 20/16 (круг 3: слайд
                               16-11 разбит); строка сборки — lessons и slides из того же манифеста.
  VIS-78 (контентный+структ.)  marked-колода 02/16 — только помеченные ячейки в порядке возрастания, покрывают все
                               помеченные; layout ∈ {title, hero, columns, text} по правилам 09b Т.4 (проверка
                               пересчётом); слайды начинаются с `slide`; лесной график 16 — отдельный слайд и
                               единственная фигура своего слайда (круг 3); вводный текст и вывод — отдельные слайды.
  VIS-79 (структурный)         перевыгонка не меняет байты: light/dark sha256 c100 (l02) и gen026 (l16) — эталоны;
                               все файлы фигур 02/16 = записям манифестов; tool_sha256 24 манифестов единый;
                               reports/viz-figures.json totals неизменны (203/35/23/1244); дифф задачи не трогает
                               файлы фигур кроме manifest.json и не трогает отчёт.
  VIS-80 (структурный+детект.) AI-04 критерий 1 зелёный; PINNED_EDITS_VIS09C называет одну задачу VIS-09c и ровно
                               л02; правило допускает только аддитивный slideshow (иное metadata/source — красное;
                               outputs markdown-записанной ячейки — красное, outputs code-ячейки — по общему
                               правилу ENV-09/ENV-43); л16 вне CORE_KEYS/CALC_KEYS/ADR_CORE; VIS-33 зелёный.
  VIS-81 (структурный)         дифф START..<закрывающий> ⊆ «Разрешённые пути» (круг 1 + круг 2, конец заморожен
                               на cd77f9e; env/build.py разрешён только правками 1–2 круга 2), путей из «Не входит»
                               нет; коммит круга 3 (после cd77f9e, правит figures/l16/manifest.json или ноутбук 16)
                               проверяется по своему диффу ⊆ тех же разрешённых путей; детекторы списков,
                               синтетической истории и круга 3 (тема, файл фигуры, запрещённый путь).
  VIS-82 (контентный+детект.)  hero ⟺ 1 фигура & text_chars ≤ лимита & aspect > 1.2 & кегль SVG-фигуры в слоте
                               ≥ N (кегль × слот_w / 900 ≥ N = 24): l08 — единственный hero; l02 c15/c18/c100 —
                               text (фигура остаётся); синтетика/мутанты с кеглем < N, квадратом и hero→text красные.
  VIS-83 (контентный+детект.)  чтение marked = auto: 513 слайдов (02 — 30, 16 — 19) независимо от меток; на всём
                               корпусе (24 занятия) чтение равно чтению без меток; мутант: смена/снятие меток
                               чтение не меняет, чтение по меткам ловится.

Числа и строки — из specs/VIS-09c.md; локальный прогон без docker: перевыгонка проверяется свежестью манифестов.
"""
import base64
import copy
import hashlib
import importlib.util
import json
import re
import shutil
import struct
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
VIS26_12_BASE = 'd6ad7512'   # HEAD перед VIS-26, пакет 12 (состояние 12 до 9 slides-only md и 8 меток)
VIS26_07_BASE = '6464642b'   # HEAD перед VIS-26, пакет 7 (состояние 07 до 19 slides-only md и 14 меток)
ALL_LESSONS = 24
READING_SLIDES = __import__('_facts').corpus()['reading_slides']   # VIS-18: модель сборки, не литерал
PILOT_READING = __import__('_facts').corpus()['pilot_reading']
PILOT_DECK = __import__('_facts').corpus()['pilot_deck']
DECK_SLIDES_TOTAL = __import__('_facts').corpus()['deck_slides_total']
SLIDE_TYPES = ('slide', 'subslide', 'fragment')
LAYOUTS = ('title', 'hero', 'columns', 'text')
FIG_MIMES = ('image/png', 'image/svg', 'image/svg+xml', 'application/vnd.plotly.v1+json')
TOOL_SHA = __import__('_facts').tool_sha()
C100_LIGHT = __import__('_facts').figure_sha('l02', 'c100')['light']
C100_DARK = __import__('_facts').figure_sha('l02', 'c100')['dark']
GEN026_LIGHT = __import__('_facts').figure_sha('l16', 'gen026')['light']
GEN026_DARK = __import__('_facts').figure_sha('l16', 'gen026')['dark']
REPORT_TOTALS = __import__('_facts').report_totals()
# Ключевые числа слайдов (Т.2) и ячейка-источник их вывода (specs/VIS-09c.md «Математическая корректность»):
# 115 520 — c40 (л02, позиционный id; после снятия дубля c41 в VIS-08a — та же ячейка вывода);
# μ̂=0.01237, I²=57.4% — b10d-estimate-res-md (вывод b10d-estimate);
# 0.018 — markdown `gen037` (круг 3: fragment слайда 8), подтверждено outputs ячеек 38/40/44.
KEY_NUMBERS = {'l02': ['115520'], 'l16': ['0.01237', '57.4', '0.018']}

ATX = re.compile(r'^ {0,3}#{1,6}\s+(.+?)\s*$')
NUM_SEP = re.compile(r'(?<=\d)[,\s](?=\d)')

# VIS-81: база границ — ревизия разведки specs/VIS-09c.md; START — коммит спеки (первое изменение по задаче).
BOUNDARY_BASE = '2758875'
# VIS-09c круг 2: конец диффа заморожен на коммите кодера (tester/reviewer-коммиты в дифф задачи не входят);
# разрешённые пути круга 2 (env/build.py — только правки 1 и 2 спеки) дополняют круг 1.
ROUND2_CLOSING = 'cd77f9e'
ROUND3_CLOSING = '4c822f4'   # VIS-09f f2: единственный коммит VIS-09c круг 3, меняющий ноутбук 16/l16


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
    """VIS-09d Т.2/Т.4 (ре-бейзлайн VIS-31): заголовок — детерминированное правило сборки
    `_deck_slide_title` (ATX relaxed → bold-лид → предшествующий ATX H2–H4 в окне 8 → «Слайд N+1»);
    для не-«Слайд N+1» дополнительно — `title` подстрока source какой-то markdown-ячейки ноутбука
    (усиление «title ⊆ source»), иначе None (проблема VIS-31)."""
    build = _load_env_build()
    expected = build._deck_slide_title({'cells': slide.get('cells') or [], 'n': slide['n']}, nb_cells)
    fallback = f'Слайд {slide["n"] + 1}'
    if expected != fallback:
        title = slide.get('title')
        sources = [_src(c) for c in nb_cells if c.get('cell_type') == 'markdown']
        if title != expected or not any(title in source for source in sources):
            return None
    return expected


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
    """Зеркало env/build.py::_strip_slideshow после VIS-30: slide/subslide/fragment снимаются, notes/skip
    сохраняются, а slides-only (`only: true`) для чтения становится `skip` (slides-only слой невидим чтению)."""
    out = copy.deepcopy(nb)
    for c in out['cells']:
        md = c.get('metadata')
        sw = md.get('slideshow') if isinstance(md, dict) else None
        if isinstance(sw, dict) and sw.get('only') is not None:
            c['metadata'] = {**md, 'slideshow': {'slide_type': 'skip'}}
        elif isinstance(md, dict) and 'slideshow' in md:
            c['metadata'] = {k: v for k, v in md.items() if k != 'slideshow'}
    return out


def _slides_without_subtitles(slides):
    """Модель чтения без подзаголовка «Лекция · N ч», который добавляет _build_lesson уже после build_lesson_data."""
    out = []
    for slide in slides or []:
        item = dict(slide)
        item.pop('subtitle', None)
        out.append(item)
    return out


def _vis32_reading_problems(nb_marked, nb_plain):
    """VIS-32: данные чтения (cells по i/type/source/outputs/solution и модель slides) одинаковы с разметкой
    и без неё; skip/notes нет. Круг 2: чтение не зависит от metadata.slideshow (база — ноутбук без разметки)."""
    build = _load_env_build()
    lesson = SimpleNamespace(id='x', slug='x')
    a = build.build_lesson_data(copy.deepcopy(nb_marked), lesson)
    b = build.build_lesson_data(copy.deepcopy(nb_plain), lesson)
    problems = []
    if a.get('slides') != b.get('slides'):
        problems.append(f'слайды чтения изменились от разметки: {len(a.get("slides") or [])} '
                        f'вместо {len(b.get("slides") or [])}')
    ca = {c['i']: c for c in a['cells']}
    cb = {c['i']: c for c in b['cells']}
    if sorted(ca) != sorted(cb):
        problems.append('состав ячеек изменился от разметки')
    for i in sorted(set(ca) & set(cb)):
        # VIS-30: slides-only ячейка в чтении — skip; её source/outputs принадлежат колоде, не чтению
        skip_like = ca[i].get('role') in ('skip', 'notes') or cb[i].get('role') in ('skip', 'notes')
        keys = ('i', 'type', 'solution', 'role') if skip_like else ('i', 'type', 'source', 'outputs', 'solution', 'role')
        for k in keys:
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
        assert _slides_without_subtitles(data['slides']) == _slides_without_subtitles(plain['slides']), \
            (slug, 'слайды чтения')
        built_cells = {c['i']: c for c in data['cells']}
        for c in plain['cells']:
            # VIS-30: у skip-ячеек (slides-only в собранных данных) source/outputs принадлежат колоде, не чтению
            keys = (('i', 'type', 'solution', 'role', 'slide') if c.get('role') in ('skip', 'notes')
                    else ('i', 'type', 'source', 'outputs', 'solution', 'role', 'slide'))
            for k in keys:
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
    # VIS-30: первая ячейка 02 — восстановленный оригинал без метки (c0); notes до первого слайда запрещены,
    # поэтому берём непомеченную markdown-ячейку в середине (после первого slide-клона).
    md_unmarked = next(i for i, c in enumerate(nb['cells'])
                       if i > 1 and c.get('cell_type') == 'markdown' and _slide_type(c) is None)
    bad = copy.deepcopy(nb)
    bad['cells'][md_unmarked]['metadata'] = {**(bad['cells'][md_unmarked].get('metadata') or {}),
                                             'slideshow': {'slide_type': 'notes'}}
    assert _vis32_reading_problems(bad, plain), 'notes не пойман'


# ---------------------------------------------------------------- VIS-33: ядро не задето

def _core_bytes_problems(ai, start):
    """VIS-33: ноутбуки ядра ADR (03/07/12/15/П1/П2) байт-равны базе 09c (START); разметки/notes в них нет.
    VIS-26 (пакеты 3 и 7): для ядра 03/07 допускается ровно зарегистрированное состояние слоя VIS-26 — существующие
    ячейки (71 у 03; 53 у 07): cell_type/id/execution_count/не-code outputs равны базе AI-04, source байт-в-байт состоянию до VIS-26
    (база или зарегистрированные старшие слои; строгий ADR_CORE-режим `ai._vis26_source_ok`), metadata = база +
    ровно 21 метка VIS-26; 25 новых md — по записи `PINNED_EDITS_VIS26['new']`; прочих меток/notes/skip нет.
    Остальные ядра (12/15/П1/П2) — прежняя строгость байт-равенства START."""
    problems = []
    for key in ai.ADR_CORE:
        folder = next(p for p in COURSE.iterdir() if p.is_dir() and p.name.split('. ', 1)[0] == key)
        nb_path = folder / ('practice.ipynb' if folder.name.startswith('П') else 'lecture.ipynb')
        rel = nb_path.relative_to(ROOT).as_posix()
        base_bytes = _git('show', f'{start}:{rel}')
        if base_bytes is None:
            problems.append(f'{rel}: нет в базе {start}')
            continue
        if key in ('03', '07', '12', '15'):
            nb = json.loads(nb_path.read_text(encoding='utf-8'))
            new = ai._pinned_vis26_new_cells(key)
            if key == '15':
                b_nb = json.loads(_git('show', f'138dfa84:{rel}').decode('utf-8'))
            elif key == '12':
                b_nb = json.loads(_git('show', f'{VIS26_12_BASE}:{rel}').decode('utf-8'))
            elif key == '07':
                # 07 до VIS-26 — не база AI-04 (d74dd70, 49 ячеек), а состояние после VIS-07/ENV-67 (53 ячейки):
                # слой VIS-26 добавляет 19 slides-only md и 14 меток; старшие слои — байт-в-байт.
                b_nb = json.loads(_git('show', f'{VIS26_07_BASE}:{rel}').decode('utf-8'))
            else:
                b_nb = ai._base_nb(ai.resolve_base(), rel)
            h_cells = [c for c in nb['cells'] if ai._cell_id(c) not in new]
            if len(h_cells) != len(b_nb['cells']):
                problems.append(f'{rel}: базовая часть {len(h_cells)} ячеек != {len(b_nb["cells"])}')
            else:
                for i, (b, h) in enumerate(zip(b_nb['cells'], h_cells)):
                    cid = ai._cell_id(b)
                    rid = cid if cid else f'#{i}'
                    rec = ai._pinned_vis26_cell_rec(key, i, cid)
                    if not ai._vis26_source_ok(key, rid, b, h, True):
                        problems.append(f'{rel}: ячейка {i} ({cid}): source ядра {key} не байт-в-байт состоянию до VIS-26')
                    if (h.get('metadata') or {}) != ai._vis26_expected_meta(b, rec):
                        problems.append(f'{rel}: ячейка {i} ({cid}): metadata не база + зарегистрированная метка VIS-26')
                    for k in ('cell_type', 'id', 'execution_count'):
                        if b.get(k) != h.get(k):
                            problems.append(f'{rel}: ячейка {i} ({cid}): {k} изменён')
                    if b.get('cell_type') != 'code' and b.get('outputs') != h.get('outputs'):
                        problems.append(f'{rel}: ячейка {i} ({cid}): outputs markdown изменён')
            problems += ai._pinned_vis26_new_cell_errors(rel, key, nb, new)
            for i, c in enumerate(nb['cells']):
                sw = (c.get('metadata') or {}).get('slideshow')
                if sw is not None and sw.get('slide_type') not in ('slide', 'fragment'):
                    problems.append(f'{rel}: ячейка {i}: metadata.slideshow {sw!r} в ядре')
                tags = (c.get('metadata') or {}).get('tags') or []
                if 'notes' in tags:
                    problems.append(f'{rel}: ячейка {i}: notes')
            continue
        if key == '15':
            # VIS-21: ядро 15 — разрешена source-правка только gen027 (чернила аннотаций heatmap, sha VIS-21);
            # прочие ячейки/ключи byte-equal базе, меток/notes/skip нет.
            nb = json.loads(nb_path.read_text(encoding='utf-8'))
            b_nb = json.loads(base_bytes.decode('utf-8'))
            if len(nb['cells']) != len(b_nb['cells']):
                problems.append(f'{rel}: число ячеек изменено')
            else:
                for i, (b, h) in enumerate(zip(b_nb['cells'], nb['cells'])):
                    if ai._cell_id(b) != ai._cell_id(h):
                        problems.append(f'{rel}: ячейка {i}: id изменён')
                    if b == h:
                        continue
                    cid = ai._cell_id(b)
                    diff = {k for k in set(b) | set(h) if b.get(k) != h.get(k)}
                    if cid == 'gen027' and diff == {'source'} and \
                            hashlib.sha256(ai._src(h).encode('utf-8')).hexdigest() == ai._vis21_cell_sha('15', 'gen027'):
                        continue
                    problems.append(f'{rel}: ячейка {i} ({cid}): изменение вне разрешённой VIS-21 (gen027 source)')
            for i, c in enumerate(nb['cells']):
                sw = (c.get('metadata') or {}).get('slideshow')
                if sw is not None:
                    problems.append(f'{rel}: ячейка {i}: metadata.slideshow в ядре')
                tags = (c.get('metadata') or {}).get('tags') or []
                if 'notes' in tags:
                    problems.append(f'{rel}: ячейка {i}: notes')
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
    """VIS-33: 07/12/15/П1–П2 байт-равны базе 09c; 03 — ровно состояние слоя VIS-26 (source 71 ячейки байт-в-байт
    состоянию до VIS-26, metadata = база + 21 метка, 25 новых md; прочих меток нет); notes/skip нет;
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
        if slug in PILOT_SLUGS or slug in ('l01', 'l03', 'l04', 'l05', 'l06', 'l07', 'l08', 'l09', 'l10', 'l11', 'l12', 'l13', 'l14', 'l15', 'l17'):   # VIS-26: l01, l03–l10, l12–l15, l17 — marked-колоды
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
        if lesson.get('slides') != len(data.get('slides') or []):
            problems.append(f'{slug}: manifest.slides {lesson.get("slides")} != len(data.slides) {len(data.get("slides") or [])}')
        if slug in PILOT_SLUGS:
            if len(data.get('slides') or []) != PILOT_READING[slug]:
                problems.append(f'{slug}: слайдов чтения {len(data.get("slides") or [])}, '
                                f'а не {PILOT_READING[slug]} (чтение не зависит от меток)')
            if len(deck.get('slides') or []) != PILOT_DECK[slug]:
                problems.append(f'{slug}: слайдов колоды {len(deck.get("slides") or [])}, '
                                f'а не {PILOT_DECK[slug]}')
    total_read = sum(l.get('slides', 0) for l in lessons)
    if total_read != READING_SLIDES:
        problems.append(f'слайдов чтения {total_read}, а не {READING_SLIDES}')
    total_deck = sum(l.get('deck_slides', 0) for l in lessons)
    if total_deck != DECK_SLIDES_TOTAL:
        problems.append(f'сумма deck_slides {total_deck}, а не {DECK_SLIDES_TOTAL}')
    if sum(len((datas.get(l.get('slug')) or {}).get('deck', {}).get('slides') or []) for l in lessons) != DECK_SLIDES_TOTAL:
        problems.append(f'сумма длин deck.slides не {DECK_SLIDES_TOTAL}')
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
    assert deck_total == DECK_SLIDES_TOTAL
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
    bad['p1']['deck']['split'] = 'marked'      # p1 — заведомо auto (все лекции marked после пакета 17)
    bad['p1']['deck']['draft'] = False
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
        if slide.get('title') != build._deck_slide_title({'cells': inds, 'n': n}, nb['cells']):
            problems.append(f'{slug}:{n}: title не по _deck_slide_title')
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
        assert len(datas[slug]['deck']['slides']) == PILOT_DECK[slug]
        assert len(_marked_cells(nb)) == {'l02': 64, 'l16': 38}[slug]
    # VIS-26 пакет 3: 03 — 46 меток (40 slide + 6 fragment); пакет 4: 04 — 35 меток (23 slide + 12 fragment)
    assert len(_marked_cells(_load_nb('03'))) == 46
    assert len(_marked_cells(_load_nb('04'))) == 35
    # пакет 5: 05 — 40 меток (26 slide + 14 fragment)
    nb05 = _load_nb('05')
    assert len(_marked_cells(nb05)) == 40
    assert sum(1 for i in _marked_cells(nb05) if _slide_type(nb05['cells'][i]) == 'slide') == 26
    assert sum(1 for i in _marked_cells(nb05) if _slide_type(nb05['cells'][i]) == 'fragment') == 14
    assert any(_cell_id(c).startswith('vis26-05-') for c in nb05['cells'])
    # пакет 6: 06 — 43 метки (27 slide + 16 fragment; 18 существующих slide + 9 новых md slide + 16 новых md fragment)
    nb06 = _load_nb('06')
    assert len(_marked_cells(nb06)) == 43
    assert sum(1 for i in _marked_cells(nb06) if _slide_type(nb06['cells'][i]) == 'slide') == 27
    assert sum(1 for i in _marked_cells(nb06) if _slide_type(nb06['cells'][i]) == 'fragment') == 16
    assert any(_cell_id(c).startswith('vis26-06-') for c in nb06['cells'])
    # пакет 9: 09 — 18 меток (11 slide + 7 fragment; 9 существующих slide + 2 новых md slide + 7 новых md fragment)
    nb09 = _load_nb('09')
    assert len(_marked_cells(nb09)) == 18
    assert sum(1 for i in _marked_cells(nb09) if _slide_type(nb09['cells'][i]) == 'slide') == 11
    assert sum(1 for i in _marked_cells(nb09) if _slide_type(nb09['cells'][i]) == 'fragment') == 7
    assert any(_cell_id(c).startswith('vis26-09-') for c in nb09['cells'])
    # пакет 10: 10 — 25 меток (16 slide + 9 fragment; 11 существующих slide + 5 новых md slide + 9 новых md fragment)
    nb10 = _load_nb('10')
    assert len(_marked_cells(nb10)) == 25
    assert sum(1 for i in _marked_cells(nb10) if _slide_type(nb10['cells'][i]) == 'slide') == 16
    assert sum(1 for i in _marked_cells(nb10) if _slide_type(nb10['cells'][i]) == 'fragment') == 9
    assert any(_cell_id(c).startswith('vis26-10-') for c in nb10['cells'])
    # круг 3: лесной график 16 — отдельный слайд и единственная фигура своего слайда;
    # вводный текст (rZQRF3IdSodB) и вывод (b10d-estimate-res-md) — отдельные слайды, не вместе с фигурой
    nb16, data16 = _load_nb('16'), datas['l16']
    by_id = {_cell_id(c): i for i, c in enumerate(nb16['cells'])}
    forest = by_id['b10d-estimate']
    forest_md = by_id['vis20-16-forest-thesis']
    res_md = by_id['b10d-estimate-res-md']
    intro = by_id['rZQRF3IdSodB']
    slide = next(s for s in data16['deck']['slides'] if forest in s['cells'])
    assert slide['cells'] == [forest, forest_md], slide['cells']
    assert slide['figures'] == 1
    res_slide = next(s for s in data16['deck']['slides'] if res_md in s['cells'])
    assert res_slide is not slide, 'вывод b10d-estimate-res-md не делит слайд с forest'
    intro_slide = next(s for s in data16['deck']['slides'] if intro in s['cells'])
    assert intro_slide is not slide and intro_slide is not res_slide, intro_slide
    assert intro_slide['cells'] == [intro], intro_slide['cells']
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
    """VIS-79: эталонные sha256 SVG c100 (l02) и gen026 (l16) + tool_sha256 манифеста."""
    problems = []
    out = Path(figures_root) if figures_root is not None else FIG / slug
    refs = {'l02': {'c100': (C100_LIGHT, C100_DARK)}, 'l16': {'gen026': (GEN026_LIGHT, GEN026_DARK)}}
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
    """VIS-79: notebook_sha256 02/16 = sha256 размеченных ноутбуков; tool_sha256 24 манифестов = 732dc7b6…1458;
    light/dark c100 и gen026 = эталонам; все файлы = манифестам; reports/viz-figures.json totals неизменны; дифф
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
    assert report['lessons']['l02']['static_figures'] == 24 and report['lessons']['l02']['interact_sets'] == 2  # VIS-25: +6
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
        cell = 'c100' if slug == 'l02' else 'gen026'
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
    # VIS-26: слой жив (пакеты 1–7 и 9), 05, 06 и 09 — не ADR_CORE (CORE_KEY), 07 — ADR_CORE
    assert ai.VIS26_KEYS == ['01', '16', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14', '15', '17']
    assert len(ai.PINNED_EDITS_VIS26['marks']) == 191 and len(ai.PINNED_EDITS_VIS26['new']) == 303
    assert sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['marks'].items() if k == '08') == 9
    assert sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['new'].items() if k == '08') == 30
    assert sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['marks'].items() if k == '11') == 5
    assert sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['new'].items() if k == '11') == 15
    assert '11' not in ai.CORE_KEYS and '11' not in ai.ADR_CORE
    assert '08' in ai.CORE_KEYS and '08' not in ai.ADR_CORE
    assert '07' in ai.ADR_CORE and '07' in ai.CORE_KEYS
    assert sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['marks'].items() if k == '07') == 14
    assert sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['new'].items() if k == '07') == 19
    assert sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['marks'].items() if k == '09') == 9
    assert sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['new'].items() if k == '09') == 9
    assert '09' not in ai.CORE_KEYS and '09' not in ai.ADR_CORE
    assert sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['marks'].items() if k == '10') == 11
    assert sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['new'].items() if k == '10') == 14
    assert '10' not in ai.CORE_KEYS and '10' not in ai.ADR_CORE
    assert sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['marks'].items() if k == '12') == 8
    assert sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['new'].items() if k == '12') == 9
    assert '12' in ai.ADR_CORE and '12' not in ai.CORE_KEYS
    assert sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['marks'].items() if k == '13') == 10
    assert sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['new'].items() if k == '13') == 17
    assert '13' not in ai.CORE_KEYS and '13' not in ai.ADR_CORE
    assert sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['marks'].items() if k == '14') == 11
    assert sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['new'].items() if k == '14') == 18
    assert sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['marks'].items() if k == '15') == 8
    assert sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['new'].items() if k == '15') == 17
    assert '15' in ai.ADR_CORE and '15' not in ai.CORE_KEYS
    assert '14' not in ai.CORE_KEYS and '14' not in ai.ADR_CORE
    assert '05' in ai.CORE_KEYS and '05' not in ai.ADR_CORE
    assert sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['marks'].items() if k == '05') == 19
    assert sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['new'].items() if k == '05') == 21
    assert '06' in ai.CORE_KEYS and '06' not in ai.ADR_CORE
    assert sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['marks'].items() if k == '06') == 18
    assert sum(1 for (k, _), r in ai.PINNED_EDITS_VIS26['new'].items() if k == '06') == 25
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
    assert len(marked) == 64
    # пример: ячейка 3 (pCN3YAobmTzY) — slide на дереве, без slideshow на базе
    # VIS-30: pCN3YAobmTzY — оригинал (slideshow снят, VIS-30); правило metadata проверяем на не перекрытой ячейке
    b3, h3 = ai._by_cid(b_nb)['YDS4seyU6t9u'], ai._by_cid(nb)['YDS4seyU6t9u']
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
    assert len(errs) == 1 and ('source изменён' in errs[0] or 'VIS-25' in errs[0] or 'VIS-30' in errs[0]), errs
    errs = ai.core_files_errors(base_sha, mutant(meta_extra, 2), keys=['02'])
    assert len(errs) == 1 and (errs[0].endswith(': metadata изменён') or 'VIS-25' in errs[0] or 'VIS-30' in errs[0]), errs

    def md_outputs(nb):
        c = next(c for c in nb['cells'] if _cell_id(c) == md_cid)
        c['outputs'] = [{'output_type': 'stream', 'name': 'stdout', 'text': ['лишний вывод\n']}]

    # outputs markdown-записанной ячейки — как в прочих слоях: красный (T.5; code-ячейки — общее правило ENV-09)
    errs = ai.core_files_errors(base_sha, mutant(md_outputs, 3), keys=['02'])
    assert len(errs) == 1 and errs[0].endswith(': outputs изменён'), errs


# ---------------------------------------------------------------- VIS-82: hero только при кегле SVG ≥ N

def _slide_tokens():
    return json.loads((ROOT / 'design' / 'tokens.json').read_text(encoding='utf-8'))['slide']


def _svg_font_file(path):
    """Минимальный кегль SVG-файла (как VIS-30: font-size: Npx / font-size="N"); None — не найден."""
    text = Path(path).read_text(encoding='utf-8', errors='ignore')
    fonts = [float(x) for x in re.findall(r'font-size:\s*([\d.]+)px', text)]
    fonts += [float(x) for x in re.findall(r'font-size="([\d.]+)', text)]
    return min(fonts) if fonts else None


def _is_figure_data_cell(cell):
    if cell.get('figures') or cell.get('interact'):
        return True
    for out in cell.get('outputs') or []:
        if not isinstance(out, dict) or out.get('output_type') not in ('execute_result', 'display_data'):
            continue
        if any(m in (out.get('data') or {}) for m in FIG_MIMES):
            return True
    return False


def _cell_svg_fonts(cell, env_dir):
    """Кегли светлых SVG-файлов фигурной ячейки из собранного бандла (запись cell.figures)."""
    entries = cell.get('figures')
    entries = entries if isinstance(entries, list) else ([entries] if isinstance(entries, dict) else [])
    fonts = []
    found_svg = False
    for entry in entries:
        light = (entry or {}).get('light') or ''
        if not str(light).lower().endswith('.svg'):
            continue
        found_svg = True
        path = Path(env_dir) / light
        if path.is_file():
            font = _svg_font_file(path)
            if font is not None:
                fonts.append(font)
    if not entries and not found_svg:
        # синтетика без записи фигур: inline SVG в outputs
        for out in cell.get('outputs') or []:
            if not isinstance(out, dict) or out.get('output_type') not in ('execute_result', 'display_data'):
                continue
            data = out.get('data') or {}
            for mime in ('image/svg', 'image/svg+xml'):
                svg = data.get(mime)
                if isinstance(svg, (list, tuple)):
                    svg = ''.join(str(x) for x in svg)
                if isinstance(svg, str):
                    fonts += [float(x) for x in re.findall(r'font-size:\s*([\d.]+)px', svg)]
                    fonts += [float(x) for x in re.findall(r'font-size="([\d.]+)', svg)]
    return fonts


def _cell_aspect_value(cell):
    """Пропорция фигуры собранной ячейки: figure_aspects → interact-кадры → outputs (как _cell_figure_aspect сборки)."""
    fa = cell.get('figure_aspects')
    if isinstance(fa, list):
        for v in fa:
            if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0:
                return float(v)
    build = _load_env_build()
    cid = cell.get('id')
    interact = {cid: [cell['interact']]} if cid and isinstance(cell.get('interact'), dict) else None
    return build._cell_figure_aspect(cell, None, interact)


def _cell_image_count(cell):
    """VIS-09f (У.2): число изображений клетки — figures (dict → 1, list → len), interact-кадр → 1,
    иначе число фигурных выводов execute_result/display_data (FIG_MIMES)."""
    figs = cell.get('figures')
    if figs is not None:
        if isinstance(figs, list):
            return len([it for it in figs if it])
        return 1
    if cell.get('interact') or cell.get('interact_more'):
        return 1
    count = 0
    for out in cell.get('outputs') or []:
        if not isinstance(out, dict) or out.get('output_type') not in ('execute_result', 'display_data'):
            continue
        data = out.get('data') or {}
        if any(mime in data for mime in FIG_MIMES):
            count += 1
    return count


def _hero_slot_w(aspect, tokens):
    """VIS-19/22: фактическая ширина hero-слота min(canvas.w − 2·pad, 0,65·body_h·aspect);
    body_h = canvas.h − 2·pad − font.title·1.15 − pad/4 − footer.height − footer.gap (860,8 по токенам VIS-22)."""
    canvas = tokens['canvas']
    pad = canvas['pad']
    footer = tokens.get('footer') or {}
    body_h = (canvas['h'] - 2 * pad - tokens['font']['title'] * 1.15 - pad / 4
              - footer.get('height', 44) - footer.get('gap', 12))
    return min(canvas['w'] - 2 * pad, 0.65 * body_h * aspect)


def _vis82_problems(datas, env_dir, tokens):
    """VIS-82 (VIS-09f): hero ⟺ ровно 1 фигура & 1 изображение & text_chars ≤ лимита & aspect > порога &
    (кегль SVG неизвестен или кегль × slot_w / 900 ≥ N), slot_w = min(1728, 0,65·790,4·aspect).
    Фигура с кеглем SVG < N или с 2 изображениями остаётся на слайде, но layout — text, не hero."""
    problems = []
    n = tokens['font']['min']
    limit = tokens['hero']['max_text_chars']
    min_aspect = tokens['hero']['min_aspect']
    for slug, data in datas.items():
        cells = {c['i']: c for c in data.get('cells') or []}
        for slide in (data.get('deck') or {}).get('slides') or []:
            inds = slide.get('cells') or []
            figs = [i for i in inds if i in cells and _is_figure_data_cell(cells[i])]
            font = None
            aspect = None
            images = None
            slot_w = None
            if len(figs) == 1:
                fonts = _cell_svg_fonts(cells[figs[0]], env_dir)
                font = min(fonts) if fonts else None
                aspect = _cell_aspect_value(cells[figs[0]])
                images = _cell_image_count(cells[figs[0]])
                if aspect is not None:
                    slot_w = _hero_slot_w(aspect, tokens)
            low = font is not None and aspect is not None and font * slot_w / 900 < n
            ok_fig = len(figs) == 1 and slide.get('figures') == 1
            ok_images = images == 1
            ok_text = slide.get('text_chars', 0) <= limit
            ok_aspect = aspect is not None and aspect > min_aspect
            expected = 'hero' if (ok_fig and ok_images and ok_text and ok_aspect and not low) else 'text'
            layout = slide.get('layout')
            if layout == 'hero':
                if not ok_fig:
                    problems.append(f'{slug}:{slide.get("n")}: hero с {len(figs)} фигурными ячейками')
                if not ok_images:
                    problems.append(f'{slug}:{slide.get("n")}: hero с {images} изображениями')
                if not ok_text:
                    problems.append(f'{slug}:{slide.get("n")}: hero с text_chars {slide.get("text_chars")} > {limit}')
                if not ok_aspect:
                    problems.append(f'{slug}:{slide.get("n")}: hero с aspect {aspect} ≤ {min_aspect}')
                if low:
                    problems.append(f'{slug}:{slide.get("n")}: hero с кеглем SVG {font} × {slot_w} / 900 < {n}')
            elif len(figs) == 1 and layout != expected:
                problems.append(f'{slug}:{slide.get("n")}: layout {layout!r}, а по правилу hero ожидалось {expected!r} '
                                f'(figures={slide.get("figures")}, images={images}, '
                                f'text_chars={slide.get("text_chars")}, aspect={aspect}, кегль={font}, '
                                f'slot_w={slot_w})')
    return problems


def _deck_of_svg(font_px, width=200, height=100, images=1):
    build = _load_env_build()
    text = f'<text style="font-size: {font_px}px">x</text>' if font_px is not None else ''
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}px" height="{height}px">'
           f'{text}</svg>')
    cells = [
        {'cell_type': 'markdown', 'source': ['# Слайд\n\nТезис'], 'metadata': {}},
        {'cell_type': 'code', 'source': ['x = 1'], 'metadata': {}, 'outputs': [
            {'output_type': 'display_data', 'data': {'image/svg+xml': svg}} for _ in range(images)]},
    ]
    return build.build_lesson_data({'cells': cells}, SimpleNamespace(id='x', slug='x'))['deck']


def _deck_of_png(width=200, height=100):
    build = _load_env_build()
    raw = (b'\x89PNG\r\n\x1a\n' + struct.pack('>I', 13) + b'IHDR' + struct.pack('>II', width, height)
           + b'\x08\x02\x00\x00\x00' + b'\x00\x00\x00\x00')
    cells = [
        {'cell_type': 'markdown', 'source': ['# Слайд\n\nТезис'], 'metadata': {}},
        {'cell_type': 'code', 'source': ['x = 1'], 'metadata': {}, 'outputs': [
            {'output_type': 'display_data', 'data': {'image/png': base64.b64encode(raw).decode('ascii')}}]},
    ]
    return build.build_lesson_data({'cells': cells}, SimpleNamespace(id='x', slug='x'))['deck']


def test_inv_vis82_hero_requires_svg_font_at_least_n(built_site):
    """VIS-82 (VIS-19/22): hero ⟺ 1 фигура & 1 изображение & text_chars ≤ лимита & aspect > 1.2 & кегль SVG в
    фактическом слоте ≥ N; в корпусе героев 5: `l02[6]` (`c15`), `l02[7]` (`c18`), `l02[20]` (`c100`; aspect
    2,7015 после выноса легенды, tc 277 ≤ 280), `l16[10]` (`gen048`), `l16[15]` (`b10d-funnel`); `l08[18]` — text
    (кегль × slot / 900 < 20); `c15`/`c18`/`c100` — hero."""
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    tokens = _slide_tokens()
    assert _vis82_problems(datas, env_dir, tokens) == [], _vis82_problems(datas, env_dir, tokens)[:10]
    n = tokens['font']['min']
    # min_font не просочился в запись фигуры (ENV-31: ключи пары ⊆ {light, dark, format}); кегль — в figure_min_fonts
    for slug in PILOT_SLUGS:
        for cell in datas[slug]['cells']:
            figs = cell.get('figures')
            for entry in (figs if isinstance(figs, list) else ([figs] if isinstance(figs, dict) else [])):
                assert 'min_font' not in entry and 'aspect' not in entry, (slug, cell.get('i'), sorted(entry))
            if figs is not None:
                assert isinstance(cell.get('figure_min_fonts'), list), (slug, cell.get('i'))
    # VIS-22: героев 5 — l02[6] (c15), l02[7] (c18), l02[20] (c100; aspect 2,7015 ≥ 2,4697, tc 277 ≤ 280),
    # l16[10] (gen048), l16[15] (b10d-funnel)
    all_heroes = [(slug, s['n']) for slug, d in datas.items()
                  for s in d['deck']['slides'] if s.get('layout') == 'hero']
    assert all_heroes == [('l01', 9), ('l01', 11), ('l01', 15), ('l02', 1), ('l02', 2), ('l02', 3), ('l02', 4), ('l02', 8), ('l02', 9), ('l02', 14), ('l02', 24), ('l03', 7), ('l03', 16), ('l03', 23), ('l03', 29), ('l03', 33), ('l05', 18), ('l16', 10), ('l16', 15)], \
        f'hero в корпусе 19 — l01[9,11,15], l02[1..4,8,9,14,24], l03[7,16,23,29,33], l05[18], l16[10,15]: {all_heroes}'
    # l01[3] (`nXpHz8_18cXK`): текст-слайд с фигурой, кегль SVG в фактическом слоте ниже N (l08 после пакета 08 —
    # marked-колода без фигур, факт про l08[18] исторический)
    l01 = datas['l01']
    cells01 = {c['i']: c for c in l01['cells']}
    slide3 = l01['deck']['slides'][3]
    assert slide3['layout'] == 'text', slide3
    fig3 = next(cells01[i] for i in slide3['cells'] if _is_figure_data_cell(cells01[i]))
    aspect3 = _cell_aspect_value(fig3)
    slot3 = _hero_slot_w(aspect3, tokens)
    fonts3 = _cell_svg_fonts(fig3, env_dir)
    assert aspect3 is not None and 0 < slot3 < tokens['canvas']['w'] - 2 * tokens['canvas']['pad'], (aspect3, slot3)
    assert fonts3 and min(fonts3) >= 13.0 and min(fonts3) * slot3 / 900 < n, (fonts3, slot3, n)
    # l02: c15/c18/c100 — hero (VIS-22: c100 aspect 2,7015 ≥ 2,4697, tc 277 ≤ 280; кегль в слоте ≥ N); кортеж сохранён
    cells = {c['id']: c for c in datas['l02']['cells']}
    by_i = {c['i']: c for c in datas['l02']['cells']}
    for cid in ('c15', 'c18', 'c100'):
        idx = cells[cid]['i']
        slide = next(s for s in datas['l02']['deck']['slides'] if idx in s['cells'])
        assert slide['figures'] == 1 and _is_figure_data_cell(by_i[idx]), (cid, slide)
        aspect = _cell_aspect_value(by_i[idx])
        slot = _hero_slot_w(aspect, tokens) if aspect is not None else None
        fonts = _cell_svg_fonts(by_i[idx], env_dir)
        assert fonts and slot is not None, (cid, fonts, slot)
        assert slide['layout'] == 'hero', (cid, slide)
        assert min(fonts) * slot / 900 >= n, (cid, fonts, slot)
        assert (slide.get('text_chars') or 0) <= tokens['hero']['max_text_chars'], (cid, slide)
    assert ('l16', 10) in all_heroes and ('l16', 15) in all_heroes and ('l02', 8) in all_heroes
    # SVG-кегль hero-слайдов проверяется, только когда hero-список непуст (f2)
    l08 = datas['l08']
    cells08 = {c['i']: c for c in l08['cells']}
    l08_heroes = [s for s in l08['deck']['slides'] if s['layout'] == 'hero']
    for slide in l08_heroes:
        fig_idx = [i for i in slide['cells'] if _is_figure_data_cell(cells08[i])]
        assert fig_idx, slide
        fig = cells08[fig_idx[0]]
        fonts = _cell_svg_fonts(fig, env_dir)
        slot = _hero_slot_w(_cell_aspect_value(fig), tokens)
        assert fonts and min(fonts) * slot / 900 >= n, (slide['n'], fonts, slot)


def test_inv_82_detector_hero_low_svg_font_caught(built_site):
    """VIS-82 (VIS-19), детекторы: синтетика с кеглем SVG < N в фактическом слоте даёт text, выше порога —
    hero (200×100: порог 16,09; 400×100: порог 9,87); 2 изображения в клетке → text; мутанты собранных данных
    «l02 c100 → hero», «l08[18] text → hero» и «02-14 (2 изображения) → hero» ловятся."""
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    tokens = _slide_tokens()
    n = tokens['font']['min']
    border = n * 900 / _hero_slot_w(2.0, tokens)
    assert abs(border - 16.0852) < 0.05, border
    low = _deck_of_svg(border - 0.2)
    high = _deck_of_svg(border + 0.2)
    assert low['slides'][0]['figures'] == 1
    assert low['slides'][0]['layout'] == 'text', low['slides'][0]
    assert high['slides'][0]['layout'] == 'hero', high['slides'][0]
    # aspect 4 (400×100): слот 1824 → порог 9,87
    border4 = n * 900 / _hero_slot_w(4.0, tokens)
    assert abs(border4 - 9.8684210526) < 1e-6, border4
    low4 = _deck_of_svg(border4 - 0.2, width=400, height=100)
    high4 = _deck_of_svg(border4 + 0.2, width=400, height=100)
    assert low4['slides'][0]['layout'] == 'text', low4['slides'][0]
    assert high4['slides'][0]['layout'] == 'hero', high4['slides'][0]
    # кегль неизвестен (SVG без font-size; PNG) → hero не отвергается
    no_font = _deck_of_svg(None)
    assert no_font['slides'][0]['figures'] == 1
    assert no_font['slides'][0]['layout'] == 'hero', no_font['slides'][0]
    png = _deck_of_png()
    assert png['slides'][0]['figures'] == 1
    assert png['slides'][0]['layout'] == 'hero', png['slides'][0]
    # 2 изображения в одной клетке → text (фигурная ячейка одна)
    multi = _deck_of_svg(border + 0.2, images=2)
    assert multi['slides'][0]['figures'] == 1
    assert multi['slides'][0]['layout'] == 'text', multi['slides'][0]
    # квадратная фигура (aspect 1 ≤ 1.2) — text, даже при достаточном кегле
    square = _deck_of_svg(border + 0.2, width=100, height=100)
    assert square['slides'][0]['figures'] == 1
    assert square['slides'][0]['layout'] == 'text', square['slides'][0]
    # мутант: text-слайд с text_chars > 280, принудительно hero (l02[13] uDE0, tc 467) → красный
    bad = copy.deepcopy(datas)
    idx = next(c['i'] for c in bad['l02']['cells'] if c.get('id') == 'uDE0R3oOeeMP')
    slide = next(s for s in bad['l02']['deck']['slides'] if idx in s['cells'])
    assert slide['layout'] == 'text' and (slide.get('text_chars') or 0) > tokens['hero']['max_text_chars']
    slide['layout'] = 'hero'
    assert _vis82_problems(bad, env_dir, tokens), 'hero с text_chars > 280 не пойман'
    # мутант: l01[3] text → hero (кегль в фактическом слоте < N) — красный
    bad2 = copy.deepcopy(datas)
    bad2['l01']['deck']['slides'][3]['layout'] = 'hero'
    assert _vis82_problems(bad2, env_dir, tokens), 'l01[3] text → hero не пойман'
    # мутант: слайд с 2 изображениями одной клетки (02-14, бывший 02-12) → hero — красный
    bad3 = copy.deepcopy(datas)
    bad3['l02']['deck']['slides'][18]['layout'] = 'hero'
    problems3 = _vis82_problems(bad3, env_dir, tokens)
    assert any('изображени' in p for p in problems3), problems3[:5]


# ---------------------------------------------------------------- VIS-83: чтение marked = auto

def _vis83_reading_problems(build, nb_plain, variants, expected_slides):
    """VIS-83: чтение = модель ноутбука без разметки (slides, roles, slide_of, data.cells по
    i/type/source/outputs/solution/role/slide), не зависит от меток; ожидаемый deck.split — в варианте."""
    lesson = SimpleNamespace(id='x', slug='x')
    base = build.build_lesson_data(copy.deepcopy(nb_plain), lesson)
    base_slides = base['slides']
    base_cells = {c['i']: c for c in base['cells']}
    problems = []
    if len(base_slides) != expected_slides:
        problems.append(f'чтение без разметки: {len(base_slides)} слайдов, а не {expected_slides}')
    for label, nb, want_split in variants:
        cur = build.build_lesson_data(copy.deepcopy(nb), lesson)
        if cur['slides'] != base_slides:
            problems.append(f'{label}: слайды чтения {len(cur["slides"])} отличаются от чтения без разметки '
                            f'({len(base_slides)})')
        for c in cur['cells']:
            ref = base_cells.get(c['i']) or {}
            keys = (('i', 'type', 'solution', 'role', 'slide') if c.get('role') in ('skip', 'notes')
                    else ('i', 'type', 'source', 'outputs', 'solution', 'role', 'slide'))
            for k in keys:
                if c.get(k) != ref.get(k):
                    problems.append(f'{label}: ячейка {c["i"]}: {k} изменился от разметки')
        if want_split is not None and (cur.get('deck') or {}).get('split') != want_split:
            problems.append(f'{label}: deck.split {(cur.get("deck") or {}).get("split")!r}, ожидалось {want_split}')
    return problems


def test_inv_vis83_reading_marked_equals_auto(built_site):
    """VIS-83: чтение marked = auto: 513 слайдов (02 — 30, 16 — 19) независимо от меток; снятие меток даёт
    deck auto, смена/добавление меток чтение не меняет; в собранных данных slides равны сборке без разметки."""
    env_dir = _built_env(built_site)
    manifest = _manifest(env_dir)
    datas = _lesson_data(env_dir, manifest)
    assert sum(l['slides'] for l in manifest['lessons']) == READING_SLIDES
    build = _load_env_build()
    lesson = SimpleNamespace(id='x', slug='x')
    for num, slug in PILOTS.items():
        nb = _load_nb(num)
        plain = _strip_slideshow(nb)
        assert len(datas[slug]['slides']) == PILOT_READING[slug], (slug, len(datas[slug]['slides']))
        assert _slides_without_subtitles(datas[slug]['slides']) == \
            _slides_without_subtitles(build.build_lesson_data(copy.deepcopy(plain), lesson)['slides']), slug

        def toggle(nb0):
            out = copy.deepcopy(nb0)
            for c in out['cells']:
                md = c.get('metadata')
                sw = md.get('slideshow') if isinstance(md, dict) else None
                if isinstance(sw, dict) and sw.get('slide_type') in ('slide', 'subslide', 'fragment'):
                    sw['slide_type'] = 'fragment' if sw['slide_type'] == 'slide' else 'slide'
            return out

        added = copy.deepcopy(plain)
        added['cells'][3].setdefault('metadata', {})['slideshow'] = {'slide_type': 'fragment'}
        variants = [('без меток', plain, 'auto'), ('метки переставлены', toggle(nb), 'marked'),
                    ('добавлена метка fragment', added, 'auto')]
        problems = _vis83_reading_problems(build, plain, variants, PILOT_READING[slug])
        assert problems == [], (slug, problems)
        # снять метки → deck auto; добавить slide-метку → reading не меняется, deck marked
        assert build.build_lesson_data(copy.deepcopy(plain), lesson)['deck']['split'] == 'auto'
        with_slide = copy.deepcopy(plain)
        with_slide['cells'][3].setdefault('metadata', {})['slideshow'] = {'slide_type': 'slide'}
        res = build.build_lesson_data(with_slide, lesson)
        assert res['deck']['split'] == 'marked'
        assert _slides_without_subtitles(res['slides']) == _slides_without_subtitles(datas[slug]['slides'])


def test_inv_vis83_corpus_reading_independent_of_labels():
    """VIS-83: на всём корпусе (24 занятия) чтение не зависит от metadata.slideshow: build_lesson_data(nb) и
    build_lesson_data(nb без slideshow) дают те же slides и те же cells (i/type/source/outputs/solution/role/slide);
    deck.split — marked при наличии метки slide, иначе auto; сумма слайдов чтения = 513."""
    build = _load_env_build()
    lesson = SimpleNamespace(id='x', slug='x')
    total = 0
    seen = 0
    for p in sorted(list(COURSE.glob('*/lecture.ipynb')) + list(COURSE.glob('*/practice.ipynb'))):
        nb = json.loads(p.read_text(encoding='utf-8'))
        plain = _strip_slideshow(nb)
        base = build.build_lesson_data(copy.deepcopy(plain), lesson)
        cur = build.build_lesson_data(copy.deepcopy(nb), lesson)
        assert cur['slides'] == base['slides'], (p.parent.name, 'slides чтения изменились от меток')
        ref_cells = {c['i']: c for c in base['cells']}
        assert sorted(c['i'] for c in cur['cells']) == sorted(ref_cells), p.parent.name
        for c in cur['cells']:
            keys = (('i', 'type', 'solution', 'role', 'slide') if c.get('role') in ('skip', 'notes')
                    else ('i', 'type', 'source', 'outputs', 'solution', 'role', 'slide'))
            for k in keys:
                assert c.get(k) == (ref_cells.get(c['i']) or {}).get(k), (p.parent.name, c['i'], k)
        want_split = 'marked' if any(_slide_type(c) == 'slide' for c in nb['cells']) else 'auto'
        assert cur['deck']['split'] == want_split, (p.parent.name, cur['deck']['split'], want_split)
        total += len(cur['slides'])
        seen += 1
    assert seen == ALL_LESSONS, seen
    assert total == READING_SLIDES, total


def test_inv_83_detector_label_dependent_reading_caught():
    """VIS-83, детекторы: чтение по старым правилам (по меткам) ловится; смена меток на синтетике чтение не
    меняет; мутант «подменённый источник» красный."""
    build = _load_env_build()
    nb_plain = {'cells': [
        {'cell_type': 'markdown', 'source': ['# A'], 'metadata': {}},
        {'cell_type': 'markdown', 'source': ['текст'], 'metadata': {}},
        {'cell_type': 'markdown', 'source': ['## B'], 'metadata': {}},
    ]}
    nb_marked = copy.deepcopy(nb_plain)
    nb_marked['cells'][1]['metadata']['slideshow'] = {'slide_type': 'slide'}
    nb_marked['cells'][2]['metadata']['slideshow'] = {'slide_type': 'fragment'}
    problems = _vis83_reading_problems(build, nb_plain, [('метки', nb_marked, 'marked')], 2)
    assert problems == [], problems
    # мутант: чтение по старым правилам (marked-разбивка по меткам) даёт другую модель — детектор красный
    legacy = build.split_slides(copy.deepcopy(nb_marked))['slides']
    plain_slides = build.build_lesson_data(copy.deepcopy(nb_plain),
                                           SimpleNamespace(id='x', slug='x'))['slides']
    assert legacy != plain_slides, 'ожидалась разница marked-разбивки по меткам и auto'
    bad_nb = copy.deepcopy(nb_plain)
    bad_nb['cells'][2]['source'] = ['без заголовка']
    assert _vis83_reading_problems(build, nb_plain, [('подменённый источник', bad_nb, 'auto')], 2)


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
    r'^env/build\.py$',                      # круг 2: только правки 1–2 (чтение всегда auto; hero-кегль)
]
FORBIDDEN_RX = [
    r'^env/(?!build\.py$)', r'^design/', r'^site/', r'^course_viz/',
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
    # Настоящее дерево: конец заморожен (VIS-09c круг 2 — cd77f9e), иначе коммит тестера/ревьюера сдвигал бы дифф.
    if Path(cwd).resolve() == ROOT.resolve() and ROUND2_CLOSING \
            and _git('cat-file', '-e', f'{ROUND2_CLOSING}^{{commit}}', cwd=cwd) is not None \
            and _git('merge-base', '--is-ancestor', start, ROUND2_CLOSING, cwd=cwd) is not None:
        return ROUND2_CLOSING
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
    assert closing == ROUND2_CLOSING, 'конец диффа задачи должен быть заморожен на cd77f9e (круг 2)'
    task = _paths(start, closing)
    assert task, 'дифф VIS-09c пуст — граничный тест не проверил бы ничего'
    assert 'tests/test_VIS09c.py' in task
    assert 'env/build.py' in task, 'дифф круга 2 (env/build.py) должен входить в границы задачи'
    assert outside_allowed(task) == [], f'вне разрешённых путей: {outside_allowed(task)}'
    assert in_forbidden(task) == [], f'пути из «Не входит»: {in_forbidden(task)}'
    assert [p for p in task if re.match(r'^figures/l(02|16)/', p) and not p.endswith('manifest.json')] == []


ROUND3_BASE = ROUND2_CLOSING


ROUND3_WATCH = ('figures/l16/manifest.json',
                '1. Дизайн и анализ экспериментов/16. Мета-анализ AB тестов/lecture.ipynb')


def _round3_commits(cwd=ROOT, base=ROUND3_BASE):
    """Коммиты круга 3 после заморозки cd77f9e, правящие figures/l16/manifest.json или ноутбук 16.

    Настоящее дерево: диапазон заморожен на ROUND3_CLOSING (`4c822f4`, единственный коммит круга 3);
    f2-коммиты `VIS-09f:` в «круг 3» не входят. Синтетическая история (детекторы) — как прежде до HEAD.
    Мета-коммиты закрытия (бэклог/PROGRESS/спека) эти пути не трогают и в выборку не попадают."""
    end = 'HEAD'
    if Path(cwd).resolve() == ROOT.resolve() and ROUND3_CLOSING \
            and _git('cat-file', '-e', f'{ROUND3_CLOSING}^{{commit}}', cwd=cwd) is not None \
            and _git('merge-base', '--is-ancestor', base, ROUND3_CLOSING, cwd=cwd) is not None:
        end = ROUND3_CLOSING
    out = _git('log', '--format=%H', f'{base}..{end}', '--', *ROUND3_WATCH, cwd=cwd)
    if out is None:
        return []
    return [ln.strip() for ln in out.decode('utf-8').splitlines() if ln.strip()]


def _round3_problems(cwd=ROOT, base=ROUND3_BASE):
    """VIS-81, круг 3: каждый коммит после заморозки, правящий manifest l16 или ноутбук 16, имеет тему
    `VIS-09c:` и меняет только разрешённые пути (без «Не входит»; файлы фигур — только manifest.json)."""
    problems = []
    commits = _round3_commits(cwd=cwd, base=base)
    for sha in commits:
        subject = (_git('log', '-1', '--format=%s', sha, cwd=cwd) or b'').decode('utf-8')
        if not subject.startswith('VIS-09c:'):
            problems.append(f'{sha}: тема {subject!r} не начинается с VIS-09c:')
        out = _git('diff-tree', '--no-commit-id', '--name-only', '-r', sha, cwd=cwd)
        paths = [ln for ln in (out or b'').decode('utf-8').splitlines() if ln]
        if not paths:
            problems.append(f'{sha}: пустой дифф')
        if outside_allowed(paths):
            problems.append(f'{sha}: вне разрешённых путей (круг 3): {outside_allowed(paths)}')
        if in_forbidden(paths):
            problems.append(f'{sha}: пути из «Не входит» (круг 3): {in_forbidden(paths)}')
        extra_fig = [p for p in paths if re.match(r'^figures/', p) and not p.endswith('manifest.json')]
        if extra_fig:
            problems.append(f'{sha}: файлы фигур кроме manifest.json (круг 3): {extra_fig}')
    return problems


def test_inv_vis81_round3_commit_within_allowed():
    """VIS-81, круг 3: коммит после заморозки cd77f9e, правящий figures/l16/manifest.json или ноутбук 16, меняет
    только разрешённые пути (круг 1–3), без «Не входит»; файлы фигур 16 — только manifest.json."""
    commits = _round3_commits()
    if not commits:
        pytest.skip('коммит круга 3 ещё не сделан (замороженный диапазон VIS-81 проверяется отдельно)')
    problems = _round3_problems()
    assert problems == [], problems


def test_inv_vis81_round3_detector_mutant_caught(tmp_path):
    """VIS-81, круг 3, детектор: корректный коммит круга 3 проходит; тема не `VIS-09c:`, файл fig в коммите
    (кроме manifest.json) и запрещённый путь (`env/js/deck.js`) — красные."""
    repo, (base, good) = _synthetic_repo(tmp_path / 'good', [
        ('base', ['README.md']),
        ('VIS-09c: круг 3 — разбит слайд 16-11', list(ROUND3_WATCH)),
    ])
    assert _round3_commits(cwd=repo, base=base) == [good]
    assert _round3_problems(cwd=repo, base=base) == []
    repo, (base, _bad_subject) = _synthetic_repo(tmp_path / 'bad_subject', [
        ('base', ['README.md']),
        ('B99: чужая задача', ['figures/l16/manifest.json']),
    ])
    assert _round3_problems(cwd=repo, base=base), 'тема не VIS-09c: не поймана'
    repo, (base, _svg) = _synthetic_repo(tmp_path / 'svg', [
        ('base', ['README.md']),
        ('VIS-09c: правка svg', ['figures/l16/manifest.json', 'figures/l16/b10d-estimate-light.svg']),
    ])
    assert _round3_problems(cwd=repo, base=base), 'файл фигуры (не manifest.json) не пойман'
    repo, (base, _env) = _synthetic_repo(tmp_path / 'env', [
        ('base', ['README.md']),
        ('VIS-09c: правка env', [ROUND3_WATCH[1], 'env/js/deck.js']),
    ])
    assert _round3_problems(cwd=repo, base=base), 'запрещённый путь env/js/deck.js не пойман'


def test_inv_vis81_detector_lists():
    """VIS-81, детектор списков: разрешённые пути проходят; env/design/site/course_viz, инструмент фигур,
    docs/decisions, чужие ноутбуки, чужие тесты, backlog/PROGRESS — forbidden."""
    allowed = [
        'specs/VIS-09c.md', 'env/build.py', 'tests/test_VIS09c.py', 'tests/test_VIS09b.py',
        'tests/test_AI_core_untouched.py', 'tests/test_ENV01.py', 'tests/README.md',
        'reports/coder-VIS-09c.md', 'reports/tester-VIS-09c.md',
        'reports/reviewer-VIS-09c.md', 'reports/cycles/VIS-09c-round-1.json', 'reports/viz-figures.json',
        '1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb',
        '1. Дизайн и анализ экспериментов/16. Мета-анализ AB тестов/lecture.ipynb',
        'figures/l02/manifest.json', 'figures/l16/manifest.json', 'figures/l02/c101-light.svg',
    ]
    assert outside_allowed(allowed) == []
    assert in_forbidden(allowed) == []
    banned = [
        'env/js/deck.js', 'env/js/read.js', 'env/read.html', 'design/tokens.json',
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
        ('VIS-09c: реализация', ['tests/test_VIS09c.py', 'figures/l02/manifest.json', 'env/build.py']),
        ('later', ['figures/palette.py']),
    ])
    start = _start_commit(cwd=repo, after=base)
    assert start == spec
    closing = _closing_commit(cwd=repo, start=start)
    assert closing == task
    paths = _paths(start, closing, cwd=repo)
    assert paths == ['env/build.py', 'figures/l02/manifest.json', 'tests/test_VIS09c.py'], paths
    assert outside_allowed(paths) == [] and in_forbidden(paths) == []
    assert 'figures/palette.py' in _paths(start, 'HEAD', cwd=repo)
    assert in_forbidden(_paths(start, 'HEAD', cwd=repo)) == ['figures/palette.py']
    repo, (base, spec, task, _) = _synthetic_repo(tmp_path / 'mutant', [
        ('base', ['README.md']),
        ('VIS-09c: спека', ['specs/VIS-09c.md']),
        ('VIS-09c: реализация', ['tests/test_VIS09c.py', 'env/js/deck.js']),
        ('later', ['tests/test_B05.py']),
    ])
    start = _start_commit(cwd=repo, after=base)
    closing = _closing_commit(cwd=repo, start=start)
    mutant = _paths(start, closing, cwd=repo)
    assert in_forbidden(mutant) == ['env/js/deck.js']
    assert outside_allowed(mutant) == ['env/js/deck.js']
