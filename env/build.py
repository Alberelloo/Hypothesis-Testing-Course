"""Сборка бандла «Лекторий» из ноутбуков курса (только stdlib).

Загружается `site/build_site.py` через importlib на последнем шаге `main()`.
Модель слайдов — specs/ENV-01.md §C, схема манифеста и данных — §B, рендер — §D.

Функции: `BuildError`, `split_slides(nb)`, `build_lesson_data(nb, lesson)`,
`build_bundle(modules, out)`. Ошибки модели — `BuildError` (называют ячейку).
"""
import ast
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import unquote

SLIDE_TYPES = ('slide', 'subslide', 'fragment', 'skip', 'notes')
CODE_MODES = ('show', 'collapse', 'hide')
RUN_MODES = ('auto', 'manual')
GROUP_KINDS = ('imports', 'functions', 'plotting', 'code')
SOLUTION_WORDS = ('решение', 'эталон', 'ответ')

# Фильтр ассетов — как copy_images в site/build_site.py (ADR 0016 R4).
IMG_MD = re.compile(r'!\[[^\]]*\]\(([^)\s]+)(?:\s+"[^"]*")?\)')
IMG_HTML = re.compile(r'<img\b[^>]*\bsrc="([^"]+)"')
ATX = re.compile(r'^ {0,3}#{1,6}\s+\S')

# ENV-06 C.1: закрытое множество строк прогресс-баров tqdm.
PROGRESS_LINE = re.compile(
    r"^\s*(?:\d+%\|[^|\r\n]*\|\s*\d+/\d+\s*\[[^\]\r\n]*\][^\r\n]*"
    r"|\d+it\s+\[[^\]\r\n]*\]"
    r"|\d+/\d+\s+\[[^\]\r\n]*\])\s*$"
)


class BuildError(Exception):
    """Ошибка модели слайдов/сборки бандла. `lesson` — id занятия, `cell` — индекс ячейки."""

    def __init__(self, message, lesson=None, cell=None):
        super().__init__(message)
        self.lesson = lesson
        self.cell = cell


def _sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 16), b''):
            h.update(chunk)
    return h.hexdigest()


def _write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n')


def _is_atx(source):
    """Начинается ли источник markdown-ячейки с ATX-заголовка (C.3)."""
    return bool(ATX.match(source.split('\n', 1)[0]))


def _atx_title(source):
    """Текст ATX-заголовка без `#` и крайних пробелов; иначе None."""
    first = source.split('\n', 1)[0]
    m = re.match(r'^ {0,3}#{1,6}\s+(.+?)\s*$', first)
    if not m:
        return None
    return m.group(1).rstrip('#').strip()


def _cell_meta(cell, i):
    """Валидация metadata.slideshow / metadata.lecture (C.1); возвращает (slide_type, code, run)."""
    md = cell.get('metadata') or {}
    sw = md.get('slideshow')
    st = None
    if sw is not None:
        if not isinstance(sw, dict):
            raise BuildError('metadata.slideshow не словарь', cell=i)
        if 'slide_type' in sw:
            st = sw['slide_type']
            if st not in SLIDE_TYPES:
                raise BuildError(f'slide_type {st!r} вне {list(SLIDE_TYPES)}', cell=i)
    lec = md.get('lecture')
    code = run = None
    if lec is not None:
        if not isinstance(lec, dict):
            raise BuildError('metadata.lecture не словарь', cell=i)
        if 'code' in lec:
            if lec['code'] not in CODE_MODES:
                raise BuildError(f'lecture.code {lec["code"]!r} вне {list(CODE_MODES)}', cell=i)
            code = lec['code']
        if 'run' in lec:
            if lec['run'] not in RUN_MODES:
                raise BuildError(f'lecture.run {lec["run"]!r} вне {list(RUN_MODES)}', cell=i)
            run = lec['run']
    return st, code, run


def clean_outputs(outputs):
    """ENV-06 C.2: удалить сегменты прогресс-баров из каждого `stream`, пустой поток — отбросить."""
    result = []
    for o in outputs:
        if not isinstance(o, dict) or o.get('output_type') != 'stream':
            result.append(o)
            continue
        text = o.get('text', '')
        if isinstance(text, list):
            text = ''.join(str(t) for t in text)
        elif not isinstance(text, str):
            text = str(text)
        segments = re.split(r'[\r\n]', text)
        kept = [s for s in segments if not PROGRESS_LINE.match(s)]
        cleaned = '\n'.join(kept)
        if cleaned == '':
            continue
        new_o = dict(o)
        new_o['text'] = cleaned
        result.append(new_o)
    return result


def _solution_word(text):
    """Текст ATX-заголовка — `Решение`/`Эталон`/`Ответ` (F.1: регистр и крайние `:` `.` `*` не важны)."""
    s = text.strip()
    s = s.strip('*').strip()
    s = s.strip(':.').strip()
    return s.casefold() in SOLUTION_WORDS


def _auto_kind(source):
    """ENV-06 A.4: авто-вид группы по ast (imports/functions/code)."""
    cleaned = '\n'.join(line for line in source.split('\n') if not re.match(r'^\s*[%!]{1,2}\w', line))
    try:
        tree = ast.parse(cleaned)
    except SyntaxError:
        return 'code'
    stmts = []
    for n in tree.body:
        if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str):
            continue  # docstring
        stmts.append(n)
    if not stmts:
        return 'code'
    if all(isinstance(n, (ast.Import, ast.ImportFrom)) for n in stmts):
        return 'imports'
    if any(isinstance(n, (ast.FunctionDef, ast.ClassDef)) for n in stmts) and \
            all(isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom)) for n in stmts):
        return 'functions'
    return 'code'


def _solution_flags(nb):
    """ENV-06 F.1: решение = тег `solution` ИЛИ ячейка раздела решения (текстовое правило)."""
    cells = nb['cells']
    solution = ['solution' in ((c.get('metadata') or {}).get('tags') or []) for c in cells]
    section_level = None
    for i, c in enumerate(cells):
        if c.get('cell_type') != 'markdown':
            if section_level is not None:
                solution[i] = True
            continue
        first = ''.join(c.get('source', [])).split('\n', 1)[0]
        m = re.match(r'^ {0,3}(#{1,6})\s+(.+?)\s*$', first)
        if m is None:
            if section_level is not None:
                solution[i] = True
            continue
        level = len(m.group(1))
        text = m.group(2).rstrip('#').strip()
        if section_level is not None and level <= section_level:
            section_level = None
        if _solution_word(text):
            section_level = level
            solution[i] = True
            continue
        if section_level is not None:
            solution[i] = True
    return solution


def _compute_groups(nb, roles, slide_of, codes, solution):
    """ENV-06 A: максимальные последовательности группируемых code-ячеек внутри слайда, длина ≥ 2."""
    cells = nb['cells']
    eff = []
    for i, c in enumerate(cells):
        tags = (c.get('metadata') or {}).get('tags') or []
        eff.append(codes[i] or ('collapse' if 'hide-input' in tags else 'show'))
    labels = {}
    for i, c in enumerate(cells):
        lec = (c.get('metadata') or {}).get('lecture')
        if isinstance(lec, dict) and 'group' in lec:
            g = lec['group']
            if g not in GROUP_KINDS:
                raise BuildError(f'lecture.group {g!r} вне {list(GROUP_KINDS)}', cell=i)
            labels[i] = g

    groups = []
    group_of = {}
    cur = []
    cur_kind = None

    def flush():
        nonlocal cur, cur_kind
        if len(cur) >= 2:
            kind = cur_kind
            if kind is None:
                combined = '\n'.join(''.join(cells[ci].get('source', [])) for ci in cur)
                kind = _auto_kind(combined)
            gid = 'g%d' % (len(groups) + 1)
            groups.append({'id': gid, 'kind': kind, 'cells': list(cur)})
            for ci in cur:
                group_of[ci] = gid
        cur = []
        cur_kind = None

    for i in range(len(cells)):
        c = cells[i]
        groupable = (c.get('cell_type') == 'code' and roles[i] == 'content'
                     and eff[i] == 'show' and not solution[i])
        label = labels.get(i)
        if not groupable:
            flush()
            continue
        if label is not None:
            flush()
            cur = [i]
            cur_kind = label
            continue
        if cur:
            prev = cur[-1]
            if slide_of[prev] == slide_of[i] and prev + 1 == i:
                cur.append(i)
            else:
                flush()
                cur = [i]
        else:
            cur = [i]
    flush()
    return groups, group_of


def _analyze(nb):
    """Возвращает (mode, slides, roles, slide_of, codes, runs) по ноутбуку (C)."""
    cells = nb['cells']
    slide_types, codes, runs = [], [], []
    for i, cell in enumerate(cells):
        st, code, run = _cell_meta(cell, i)
        slide_types.append(st)
        codes.append(code)
        runs.append(run)
    mode = 'marked' if 'slide' in slide_types else 'auto'

    slides = []
    roles = ['skip'] * len(cells)
    slide_of = [None] * len(cells)
    starts = []
    current = None

    def new_slide(kind, parent):
        slides.append({'n': len(slides), 'kind': kind, 'parent': parent, 'title': '',
                       'cells': [], 'fragments': 0, 'notes': []})
        return len(slides) - 1

    def last_slide_n():
        for s in reversed(slides):
            if s['kind'] == 'slide':
                return s['n']
        return None

    for i, cell in enumerate(cells):
        st = slide_types[i]
        ctype = cell.get('cell_type')
        if st == 'skip':
            roles[i] = 'skip'
            continue
        if st == 'notes':
            if ctype != 'markdown':
                raise BuildError(f'notes на ячейке типа {ctype}', cell=i)
            if current is None:
                raise BuildError('notes до первого слайда', cell=i)
            roles[i] = 'notes'
            slide_of[i] = current
            slides[current]['notes'].append(i)
            continue
        if st == 'slide':
            current = new_slide('slide', None)
            starts.append(i)
        elif st == 'subslide':
            current = new_slide('subslide', last_slide_n())
            starts.append(i)
        elif st == 'fragment':
            if current is None:
                current = new_slide('slide', None)
                starts.append(i)
            roles[i] = 'fragment'
            slide_of[i] = current
            slides[current]['cells'].append(i)
            slides[current]['fragments'] += 1
            continue
        else:
            if ctype == 'raw':
                roles[i] = 'skip'
                continue
            if current is None:
                current = new_slide('slide', None)
                starts.append(i)
            elif mode == 'auto' and ctype == 'markdown' and _is_atx(''.join(cell.get('source', []))):
                current = new_slide('slide', None)
                starts.append(i)
        if ctype == 'raw':
            # raw → роль skip (C.4); слайд, открытый меткой slide/subslide на raw-ячейке, остаётся пустым → C.6.
            roles[i] = 'skip'
            continue
        roles[i] = 'content'
        slide_of[i] = current
        slides[current]['cells'].append(i)

    for idx, s in enumerate(slides):
        if not s['cells']:
            raise BuildError('пустой слайд', cell=(starts[idx] if idx < len(starts) else None))
        s['title'] = _slide_title(s, cells)
    return mode, slides, roles, slide_of, codes, runs


def _slide_title(slide, cells):
    for i in slide['cells']:
        c = cells[i]
        if c.get('cell_type') == 'markdown':
            t = _atx_title(''.join(c.get('source', [])))
            if t:
                return t
    return f'Слайд {slide["n"] + 1}'


def split_slides(nb):
    """Модель слайдов ноутбука (C): `{'split': 'auto'|'marked', 'slides': [...]}`."""
    mode, slides, _roles, _slide_of, _codes, _runs = _analyze(nb)
    return {'split': mode, 'slides': slides}


def build_lesson_data(nb, lesson):
    """Содержимое `data/<slug>.json` (B, I): ячейки без заметок/skip-текста, слайды, группы, решения."""
    mode, slides, roles, slide_of, codes, runs = _analyze(nb)
    solution = _solution_flags(nb)
    groups, group_of = _compute_groups(nb, roles, slide_of, codes, solution)
    cells = []
    for i, cell in enumerate(nb['cells']):
        tags = (cell.get('metadata') or {}).get('tags') or []
        role = roles[i]
        d = {
            'i': i,
            'id': cell.get('id'),
            'type': cell.get('cell_type'),
            'slide': slide_of[i],
            'role': role,
            'solution': solution[i],
            'hidden_input': 'hide-input' in tags,
            'code': None,
            'run': None,
            'group': None,
        }
        if cell.get('cell_type') == 'code':
            d['code'] = codes[i] or ('collapse' if 'hide-input' in tags else 'show')
            d['run'] = runs[i] or 'auto'
            d['group'] = group_of.get(i)
        if role not in ('notes', 'skip'):
            d['source'] = ''.join(cell.get('source', []))
            d['outputs'] = clean_outputs(cell.get('outputs', []))
        cells.append(d)
    return {'schema_version': 2, 'lesson': lesson.id, 'cells': cells, 'slides': slides,
            'groups': groups}


def _count_outputs(nb):
    """Счётчик MIME каждого `data` вывода + `stream` + `error` (B)."""
    out = {}
    for cell in nb['cells']:
        for o in cell.get('outputs', []):
            ot = o.get('output_type')
            if ot == 'stream':
                out['stream'] = out.get('stream', 0) + 1
            elif ot == 'error':
                out['error'] = out.get('error', 0) + 1
            elif ot in ('execute_result', 'display_data'):
                for mime in o.get('data', {}):
                    out[mime] = out.get(mime, 0) + 1
    return out


def _copy_assets(lesson, nb, dest):
    """Локальные картинки markdown-ячеек → `notebooks/<slug>/<путь>` (фильтр как copy_images)."""
    seen = set()
    folder_res = lesson.folder.resolve()
    for cell in nb['cells']:
        if cell.get('cell_type') != 'markdown':
            continue
        text = ''.join(cell.get('source', []))
        for p in IMG_MD.findall(text) + IMG_HTML.findall(text):
            if re.match(r'[A-Za-z][A-Za-z0-9+.-]*:', p) or p.startswith(('/', '#')):
                continue
            rel = unquote(p)
            src = (lesson.folder / rel).resolve()
            if src.is_file() and src.is_relative_to(folder_res):
                dst = dest / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dst)
                seen.add(rel)
            else:
                print(f'WARNING: image not found: {lesson.id}: {p}', file=sys.stderr)
    return sorted(seen)


def _build_lesson(lesson, nb, env_dst):
    slug = lesson.slug
    data = build_lesson_data(nb, lesson)
    data_path = env_dst / 'data' / f'{slug}.json'
    _write_json(data_path, data)

    notes = {}
    for c in data['cells']:
        if c['role'] == 'notes':
            notes[str(c['i'])] = ''.join(nb['cells'][c['i']].get('source', []))
    notes_path = env_dst / 'notes' / f'{slug}.json'
    _write_json(notes_path, {'schema_version': 1, 'lesson': lesson.id, 'notes': notes})

    nb_name = lesson.notebook.name
    nb_dst = env_dst / 'notebooks' / slug / nb_name
    nb_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(lesson.notebook, nb_dst)

    assets = _copy_assets(lesson, nb, env_dst / 'notebooks' / slug)

    passport = None
    if lesson.readme.exists():
        readme = lesson.readme.read_text(encoding='utf-8').replace('\r\n', '\n')
        passport = next((l for l in readme.split('\n') if l.startswith('> **Курс:**')), None)

    return {
        'id': lesson.id,
        'slug': slug,
        'kind': lesson.kind,
        'course': lesson.course_no,
        'number': lesson.number,
        'title': lesson.title,
        'folder': lesson.rel,
        'notebook': {'path': f'notebooks/{slug}/{nb_name}', 'name': nb_name, 'sha256': _sha256(lesson.notebook)},
        'readme': {'passport': passport},
        'split': data_split(nb),
        'cells': len(nb['cells']),
        'cell_ids': [c.get('id') for c in nb['cells']],
        'slides': len(data['slides']),
        'assets': len(assets),
        'groups': data['groups'],
        'data': {'path': f'data/{slug}.json', 'sha256': _sha256(data_path)},
        'notes': {'path': f'notes/{slug}.json', 'sha256': _sha256(notes_path), 'cells': len(notes)},
        'outputs': _count_outputs(nb),
    }


def data_split(nb):
    """Режим разбивки (`auto`|`marked`) без полного анализа — для манифеста."""
    for cell in nb['cells']:
        sw = (cell.get('metadata') or {}).get('slideshow')
        if isinstance(sw, dict) and sw.get('slide_type') == 'slide':
            return 'marked'
    return 'auto'


def build_bundle(modules, out):
    """Собирает `<OUT>/env/` и возвращает манифест (dict)."""
    env_src = Path(__file__).resolve().parent
    env_dst = Path(out) / 'env'
    env_dst.mkdir(parents=True, exist_ok=True)
    for name in ('index.html', 'read.html', 'audience.html', 'presenter.html'):
        shutil.copyfile(env_src / name, env_dst / name)
    for sub in ('css', 'js', 'vendor'):
        shutil.copytree(env_src / sub, env_dst / sub)

    lessons = [l for _, _, ls in modules for l in ls]
    manifest_lessons = []
    for lesson in lessons:
        nb = json.loads(lesson.notebook.read_text(encoding='utf-8'))
        try:
            manifest_lessons.append(_build_lesson(lesson, nb, env_dst))
        except BuildError as e:
            if e.lesson is None:
                e.lesson = lesson.id
            raise
    manifest = {
        'schema_version': 2,
        'product': 'Лекторий',
        'lessons': manifest_lessons,
        'vendor': 'vendor/vendor.json',
    }
    _write_json(env_dst / 'manifest.json', manifest)
    return manifest
