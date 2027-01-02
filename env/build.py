"""Сборка бандла «Лекторий» из ноутбуков курса (только stdlib).

Загружается `site/build_site.py` через importlib на последнем шаге `main()`.
Модель слайдов — specs/ENV-01.md §C, схема манифеста и данных — §B, рендер — §D.
Чистка выводов при сборке — `clean_outputs`: прогресс-бары tqdm (specs/ENV-06.md §C.1) и технический
шум по закрытому списку `NOISE_LINE` (ENV-33, пометка ячейки `outputs_filtered`); пустые (пробельные)
выводы в данные чтения не попадают (ENV-57c, `_drop_empty_outputs`).
Часы занятий source-режима — канон PLAN.md (`_plan_hours`, ENV-60-fix2: паспорт README с ENV-60 убран; разбор
строк `| I.<id> |` — `practice-kit/kit/export.py::_plan_lessons`, тот же, что у экспорта читки).

Функции: `BuildError`, `split_slides(nb)`, `build_lesson_data(nb, lesson)`,
`build_bundle(modules, out)`. Ошибки модели — `BuildError` (называют ячейку).
"""
import argparse
import ast
import base64
import hashlib
import importlib.util
import json
import re
import shutil
import sys
from pathlib import Path
from typing import NamedTuple
from urllib.parse import unquote

CODE_MODES = ('show', 'collapse', 'hide')
RUN_MODES = ('auto', 'manual')
GROUP_KINDS = ('imports', 'functions', 'plotting', 'code')
SOLUTION_WORDS = ('решение', 'эталон', 'ответ')

# Фильтр ассетов — как copy_images в site/build_site.py (ADR 0016 R4).
IMG_MD = re.compile(r'!\[[^\]]*\]\(([^)\s]+)(?:\s+"[^"]*")?\)')
IMG_HTML = re.compile(r'<img\b[^>]*\bsrc="([^"]+)"')
ATX = re.compile(r'^ {0,3}#{1,6}\s+\S')

# ENV-13: обычные ссылки markdown-ячеек (без `!` перед `[`).
LINK_MD = re.compile(r'(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+"[^"]*")?\)')
LINK_HTML = re.compile(r'<a\b[^>]*\bhref="([^"]+)"')

# ENV-06 C.1: закрытое множество строк прогресс-баров tqdm.
PROGRESS_LINE = re.compile(
    r"^\s*(?:.*?\d+%\|[^|\r\n]*\|\s*\d+/\d+\s*\[[^\]\r\n]*\][^\r\n]*"
    r"|.*?\d+it\s+\[[^\]\r\n]*\]"
    r"|.*?\d+/\d+\s+\[[^\]\r\n]*\])\s*$"
)

# ENV-33: закрытый список технического шума в `stream` — предупреждения среды исполнения, которые не говорят
# о расчёте занятия. Строка, ЦЕЛИКОМ совпавшая с шаблоном, удаляется при сборке тем же механизмом, что и tqdm
# (ENV-06 C.2); новый шаблон добавляется только вместе с задачей и обоснованием (`why`).
# Намеренно НЕ входит: служебные строки PyMC («Initializing NUTS…», «Auto-assigning NUTS sampler…»,
# «Sampling …») — заказчик просил сохранить ход байесовского расчёта; предупреждения, поднятые кодом самого
# занятия (путь к файлу занятия), и предупреждения прочих библиотек — их исправляют в ячейке, а не прячут;
# ошибки (`error`, `Traceback`) — фильтр смотрит только `stream` и только целые строки по шаблону.


class _NoiseLine(NamedTuple):
    """Шаблон одной строки шума: `rx` — совпадение с целой строкой, `why` — обоснование, `task` — задача,
    `kind` — вид шума в пометке ячейки (`outputs_filtered`).

    `source_line`: вслед за таким предупреждением Python печатает строку исходника с отступом
    (`  from … import …`); она удаляется, только если стоит непосредственно за совпавшим предупреждением.
    """

    rx: re.Pattern
    why: str
    kind: str = 'warnings'
    task: str = 'ENV-33'
    source_line: bool = False


_NOISE_LIBS = r'(?:preliz|pymc|pytensor|arviz|statsmodels|matplotlib)'
NOISE_LINE = (
    _NoiseLine(
        re.compile(r"^WARNING \(pytensor\.configdefaults\): g\+\+ not detected![^\n]*$"),
        "в окружении исполнения нет компилятора g++: pytensor сообщает, что не соберёт C-код и будет "
        "считать на Python; о расчёте занятия это не говорит",
    ),
    _NoiseLine(
        re.compile(r"^(?:\S*[\\/])?" + _NOISE_LIBS
                   + r"[\\/][^\s:]*:\d+: (?:FutureWarning|DeprecationWarning): [^\n]*$"),
        "FutureWarning/DeprecationWarning изнутри перечисленных библиотек — про их внутренние API "
        "(например, preliz → pytensor.graph.basic.ancestors), к занятию отношения не имеет",
        source_line=True,
    ),
    _NoiseLine(
        re.compile(r"^\S+:\d+: UserWarning: FigureCanvasAgg is non-inter[a]ctive[^\n]*$"),
        "UserWarning про неинтерактивный холст Agg: среда исполнения сохраняет рисунок в PNG и не открывает окон",
        source_line=True,
    ),
)
# Строка исходника за предупреждением: непустая, с отступом (формат warnings.formatwarning).
WARNING_SOURCE_LINE = re.compile(r'^[ \t]+\S.*$')


def noise_line(line):
    """ENV-33: запись `NOISE_LINE`, с которой `line` совпадает целиком; иначе None."""
    for pattern in NOISE_LINE:
        if pattern.rx.match(line):
            return pattern
    return None


# ENV-02 E: статический запрет установки пакетов — ячейка с %pip/!pip/%conda не исполняется.
EXEC_BLOCKED_RX = re.compile(r'^\s*[%!]{1,2}\s*(pip|conda)\b')


def _exec_blocked(source):
    """`exec_blocked: "pip"` для ячеек с `%pip`/`!pip`/`%conda` (ENV-02 E); иначе None."""
    return 'pip' if any(EXEC_BLOCKED_RX.match(line) for line in source.split('\n')) else None


# ENV-08: разметка практик и student-версия (handout) — env/practice.py, загружается рядом с build.py.
_practice_spec = importlib.util.spec_from_file_location(
    'env_practice', str(Path(__file__).resolve().parent / 'practice.py'))
practice = importlib.util.module_from_spec(_practice_spec)
_practice_spec.loader.exec_module(practice)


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
    """Валидация metadata.lecture (C.1); возвращает (code, run)."""
    md = cell.get('metadata') or {}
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
    return code, run


def _cell_id(cell, i=None):
    """Id ячейки: `metadata.id`, затем верхний `cell.id`, затем `c<индекс>`. Публичные id ноутбуков —
    в `metadata.id` (верхний пустой); у ячейки без id — `c<индекс>` (порядковый индекс в ноутбуке).
    """
    cid = (cell.get('metadata') or {}).get('id') or cell.get('id')
    if cid:
        return cid
    return f'c{i}' if i is not None else None


def _clean_streams(outputs):
    """ENV-06 C.2 + ENV-33: чистка `stream` → `(outputs, виды удалённого шума)`.

    Сегменты потока, совпавшие с `PROGRESS_LINE` (tqdm, любой `name`), или строки, целиком совпавшие
    с шаблоном `NOISE_LINE` (вместе со своей строкой исходника), удаляются; остальные склеиваются через
    `\\n` в прежнем порядке; пустой поток отбрасывается — в том числе пробельный (`'\\n'`, ENV-57c: перевод
    строки, который tqdm печатает после своей строки, не превращается на сайте в пустую рамку). Прочие
    типы выводов проходят без изменений.
    Второй элемент — виды шума (`kind` шаблона, например `['warnings']`), сработавшие хотя бы в одном
    потоке; прогресс tqdm ENV-06 не помечается. Пусто — если ничего не удалено.
    """
    result = []
    kinds = []
    for o in outputs:
        if not isinstance(o, dict) or o.get('output_type') != 'stream':
            result.append(o)
            continue
        text = o.get('text', '')
        if isinstance(text, list):
            text = ''.join(str(t) for t in text)
        elif not isinstance(text, str):
            text = str(text)
        kept = []
        after_warning = False  # предыдущая строка — предупреждение: следующая может быть его исходником
        for s in re.split(r'[\r\n]', text):
            if after_warning and WARNING_SOURCE_LINE.match(s):
                continue
            after_warning = False
            if PROGRESS_LINE.match(s):
                continue
            pattern = noise_line(s)
            if pattern is not None:
                if pattern.kind not in kinds:
                    kinds.append(pattern.kind)
                after_warning = pattern.source_line
                continue
            kept.append(s)
        cleaned = '\n'.join(kept)
        if not cleaned.strip():
            continue
        new_o = dict(o)
        new_o['text'] = cleaned
        result.append(new_o)
    return result, kinds


def _blank(value):
    """ENV-57c: строка или список строк (nbformat) целиком из пробелов; не-текст (json виджета, число,
    base64-картинка) — содержательный, не пустой."""
    if isinstance(value, str):
        return value.strip() == ''
    if isinstance(value, list):
        return all(_blank(v) for v in value)
    return False


def _output_empty(o):
    """ENV-57c (specs/ENV-57.md §2.4): вывод пуст, если у `stream` текст без непробельных символов; у
    `display_data`/`execute_result` `data` пуста или каждое её значение (строка или список строк)
    пробельное; у `error` пусты `ename`, `evalue`, `traceback`. Прочие типы не пусты."""
    kind = o.get('output_type')
    if kind == 'stream':
        return _blank(o.get('text', ''))
    if kind in ('display_data', 'execute_result'):
        data = o.get('data')
        return not data or all(_blank(v) for v in data.values())
    if kind == 'error':
        return not (o.get('ename') or o.get('evalue') or o.get('traceback'))
    return False


def _drop_empty_outputs(outputs):
    """ENV-57c: убрать пустые выводы (`_output_empty`) — вызывается после чистки `_clean_streams`; вход не
    мутируется. Пометка `outputs_filtered` — только о шуме ENV-33, на пустые выводы не распространяется."""
    return [o for o in outputs if not (isinstance(o, dict) and _output_empty(o))]


def clean_outputs(outputs):
    """ENV-06 C.2 + ENV-33 + ENV-57c: удалить из каждого `stream` прогресс-бары и строки технического шума
    (`NOISE_LINE`), пустой (пробельный) поток — отбросить; затем убрать пустые выводы любого типа
    (`_drop_empty_outputs`). Виды удалённого шума — `_clean_streams`."""
    return _drop_empty_outputs(_clean_streams(outputs)[0])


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
    """Чтение: разбивка только auto — слайд начинается на markdown-ячейке с ATX-заголовком.

    Возвращает (mode, slides, roles, slide_of, codes, runs).
    """
    cells = nb['cells']
    codes, runs = [], []
    for i, cell in enumerate(cells):
        code, run = _cell_meta(cell, i)
        codes.append(code)
        runs.append(run)
    slides = []
    roles = ['skip'] * len(cells)
    slide_of = [None] * len(cells)
    starts = []
    current = None

    def new_slide():
        slides.append({'n': len(slides), 'kind': 'slide', 'parent': None, 'title': '',
                       'cells': [], 'fragments': 0, 'notes': []})
        return len(slides) - 1

    for i, cell in enumerate(cells):
        ctype = cell.get('cell_type')
        if ctype == 'raw':
            roles[i] = 'skip'
            continue
        if current is None:
            current = new_slide()
            starts.append(i)
        elif ctype == 'markdown' and _is_atx(''.join(cell.get('source', []))):
            current = new_slide()
            starts.append(i)
        roles[i] = 'content'
        slide_of[i] = current
        slides[current]['cells'].append(i)

    for idx, s in enumerate(slides):
        if not s['cells']:
            raise BuildError('пустой слайд', cell=(starts[idx] if idx < len(starts) else None))
        s['title'] = _slide_title(s, cells)
    return 'auto', slides, roles, slide_of, codes, runs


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
    _mode, slides, _roles, _slide_of, _codes, _runs = _analyze(nb)
    return {'split': 'auto', 'slides': slides}


def build_lesson_data(nb, lesson, practice_info=None):
    """Содержимое `data/<slug>.json` (B, I): ячейки без заметок/skip-текста, слайды, группы, решения.

    `practice_info` — результат `analyze_practice(nb)` (или None): даёт `phase`/`prole` на ячейку (ENV-08).

    ENV-33: `outputs` проходят `clean_outputs` (tqdm ENV-06 + технический шум `NOISE_LINE`); ячейка, у которой
    сработал шаблон шума, получает `outputs_filtered: ["warnings"]`.
    ENV-57c: после чистки пустые выводы (пробельный `stream`, пустые `display_data`/`execute_result`/`error`)
    убираются `_drop_empty_outputs` — в данных чтения их нет, как и `clean_outputs` от ноутбука (ENV-01 B).
    """
    _mode, slides, roles, slide_of, codes, runs = _analyze(nb)
    solution = _solution_flags(nb)
    groups, group_of = _compute_groups(nb, roles, slide_of, codes, solution)
    cell_phase = practice_info['cell_phase'] if practice_info else [None] * len(nb['cells'])
    cell_prole = practice_info['cell_prole'] if practice_info else [None] * len(nb['cells'])
    cleaned = [_clean_streams(cell.get('outputs', [])) for cell in nb['cells']]
    outputs = [_drop_empty_outputs(c[0]) for c in cleaned]
    cells = []
    for i, cell in enumerate(nb['cells']):
        tags = (cell.get('metadata') or {}).get('tags') or []
        toc = (cell.get('metadata') or {}).get('toc', True)
        role = roles[i]
        d = {
            'i': i,
            'id': _cell_id(cell, i),
            'type': cell.get('cell_type'),
            'slide': slide_of[i],
            'role': role,
            'solution': solution[i],
            'hidden_input': 'hide-input' in tags,
            'code': None,
            'run': None,
            'group': None,
            'phase': cell_phase[i],
            'prole': cell_prole[i],
        }
        if cell.get('cell_type') == 'code':
            d['code'] = codes[i] or ('collapse' if 'hide-input' in tags else 'show')
            d['run'] = runs[i] or 'auto'
            d['group'] = group_of.get(i)
            d['exec_blocked'] = _exec_blocked(''.join(cell.get('source', [])))
        if toc is False:
            d['toc'] = False
        if role not in ('notes', 'skip'):
            d['source'] = ''.join(cell.get('source', []))
            d['outputs'] = outputs[i]
            if cleaned[i][1]:
                # ENV-33: в выводах ячейки был отфильтрован технический шум — пометка в данных.
                d['outputs_filtered'] = cleaned[i][1]
        cells.append(d)
    data = {'schema_version': 2, 'lesson': lesson.id, 'cells': cells, 'slides': slides,
            'groups': groups}
    slug = getattr(lesson, 'slug', None)
    if slug:
        # ENV-13: база относительных путей медиа/ссылок markdown — копия занятия (страницы лежат в корне бандла).
        data['asset_base'] = f'notebooks/{slug}/'
    return data


def _is_local(ref):
    """Относительная ссылка на файл занятия: без схемы (`http:`, `data:`), не от корня и не якорь."""
    return bool(ref) and not re.match(r'[A-Za-z][A-Za-z0-9+.-]*:', ref) and not ref.startswith(('/', '#'))


def _local_refs(cell, patterns):
    """Локальные ссылки markdown-ячейки под регулярками `patterns`: в порядке вхождения, без повторов."""
    if cell.get('cell_type') != 'markdown':
        return []
    text = ''.join(cell.get('source', []))
    seen = []
    for pattern in patterns:
        for p in pattern.findall(text):
            if _is_local(p) and p not in seen:
                seen.append(p)
    return seen


def _copy_assets(lesson, nb, dest):
    """Локальные картинки markdown-ячеек → `notebooks/<slug>/<путь>` (фильтр как copy_images).

    Возвращает отсортированные пути всех скопированных файлов (относительно копии занятия).
    """
    seen = set()
    folder_res = lesson.folder.resolve()

    def copy(src, rel):
        dst = dest / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        seen.add(rel)

    for cell in nb['cells']:
        for p in _local_refs(cell, (IMG_MD, IMG_HTML)):
            rel = unquote(p)
            src = (lesson.folder / rel).resolve()
            if not (src.is_file() and src.is_relative_to(folder_res)):
                print(f'WARNING: image not found: {lesson.id}: {p}', file=sys.stderr)
                continue
            copy(src, rel)
    return sorted(seen)


def _lesson_links(lesson, nb, lesson_dst, asset_base):
    """ENV-13: `{индекс ячейки: {ссылка: <путь от корня бандла>}}` — относительные ссылки `[текст](X)`/`<a href="X">`
    на файлы, которые есть в копии занятия (`data/…`, картинки). Прочие (плейбук, `../l04/`) не трогаем:
    их цель в бандл не входит (ENV-01 §A, R1–R3 — M3–M4)."""
    links = {}
    for i, cell in enumerate(nb['cells']):
        for p in _local_refs(cell, (LINK_MD, LINK_HTML)):
            rel = unquote(p.split('#', 1)[0])
            if rel and (lesson_dst / rel).is_file():
                links.setdefault(i, {})[rel] = asset_base + rel
    return links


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


def _copy_data(lesson, dest):
    """Копия `data/**` занятия → `notebooks/<slug>/data/` (cwd ядра — копия занятия, ENV-02 §A)."""
    src = lesson.folder / 'data'
    if not src.is_dir():
        return 0
    dst = dest / 'data'
    n = 0
    for f in src.rglob('*'):
        if not f.is_file():
            continue
        if f.name.endswith('.pyc') or '__pycache__' in f.parts:
            continue  # не git-артефакты данных занятия
        rel = f.relative_to(src)
        target = dst / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, target)
        n += 1
    return n


# --- ENV-07: главная страница, чистка паспорта, пустые титулы ---

PASSPORT_TIME = re.compile(r'\*\*Время:\*\*\s*([\d.]+)\s*ч')


def _lesson_hours(readme_text):
    """Часы занятия из паспорта README («**Время:** X ч»); None, если паспорта нет (в README исходника его
    с ENV-60 нет — часы даёт `_plan_hours`, канон PLAN.md)."""
    m = PASSPORT_TIME.search(readme_text)
    return float(m.group(1)) if m else None


# --- ENV-60-fix2: часы занятий source-режима — канон PLAN.md (паспорт README с ENV-60 убран)

ROOT_DIR = Path(__file__).resolve().parent.parent
FRAMES_DIR = Path(__file__).resolve().parent / 'frames'
PLAN_PATH = ROOT_DIR / 'PLAN.md'
KIT_EXPORT = ROOT_DIR / 'practice-kit' / 'kit' / 'export.py'
_PLAN = {}


def _plan_hours(lesson):
    """Часы занятия из канона PLAN.md — колонка «Время» строки `| I.<id> |` (`id` занятия после точки: «01», «П1»);
    None, если строки занятия нет (занятие вне Курса I — синтетические занятия тестов).

    Разбор — `practice-kit/kit/export.py::_plan_lessons`: тот же парсер и те же детекторы, что у экспорта читки
    (ENV-60-fix), поэтому часы source-режима = `items[].hours` экспорта (режим repo: оттуда приходят `Lesson.hours`,
    и эта функция не вызывается). export.py — код стенда (как site/ и env/, входит в sparse-checkout pages.yml и
    в копию кода стенда). PLAN.md читается один раз за процесс; битая строка — BuildError с текстом парсера
    (строка PLAN.md и причина), как ExportError у экспорта.
    """
    if 'plan' not in _PLAN:
        if not PLAN_PATH.is_file():
            raise BuildError(f'нет {PLAN_PATH}: канон часов занятий (режим source) — PLAN.md')
        if not KIT_EXPORT.is_file():
            raise BuildError(f'нет {KIT_EXPORT}: разбор канона PLAN.md — код стенда practice-kit/kit/export.py')
        spec = importlib.util.spec_from_file_location('env_plan_canon', str(KIT_EXPORT))
        kit = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(kit)
        try:
            _PLAN['plan'] = kit._plan_lessons(PLAN_PATH.read_text(encoding='utf-8'))
        except kit.ExportError as e:
            raise BuildError(str(e), lesson=lesson.id) from None
    item = _PLAN['plan'].get(lesson.id.split('.', 1)[-1])
    return item[0] if item else None


# ENV-11: описание занятия на главной — одно предложение, не длиннее ABOUT_LIMIT символов.
ABOUT_LIMIT = 120


def _first_sentence(text, limit=ABOUT_LIMIT):
    """Первое предложение `text`, обрезанное до `limit` по границе предложения или слова.

    Если первое предложение длиннее лимита, обрезка идёт по границе слова (не рвёт слово
    посреди) и завершается «…», чтобы описание не читалось как оборванная фраза.
    """
    text = re.sub(r'\s+', ' ', text).strip()
    if not text:
        return ''
    m = re.search(r'[.!?…](?:\s|$)', text)
    first = text[:m.end()].rstrip() if m else text
    if len(first) <= limit:
        return first
    head = text[:limit]
    cut = head.rfind(' ')
    if cut > 0:
        base = head[:cut].rstrip()
    else:
        base = head[:limit - 1].rstrip() if limit > 1 else ''
    return base + '…'


def _lesson_about(readme_text):
    """Первое предложение «о чём» из README (без заголовка, паспорта и заголовков секций), ≤ ABOUT_LIMIT."""
    for line in readme_text.split('\n'):
        s = line.strip()
        if not s or s.startswith('#') or s.startswith('> **Курс:**'):
            continue
        return _first_sentence(s)
    return ''


def _kind_label(kind):
    return 'Лекция' if kind == 'theory' else 'Практика'


def _fmt_hours(hours):
    return ('%g' % hours) + ' ч'


def _strip_heading(src):
    first = src.split('\n', 1)[0]
    if re.match(r'^\s{0,3}#{1,6}\s+\S', first):
        idx = src.find('\n')
        return '' if idx == -1 else src[idx + 1:]
    return src


def _cell_visible(cell, title_cell):
    """Рендерится ли ячейка непустым блоком после дедупликации заголовка-титула (зеркало render.js)."""
    if cell.get('type') == 'markdown':
        src = ''.join(cell.get('source', []))
        if title_cell:
            src = _strip_heading(src)
        return bool(src.strip())
    if cell.get('type') == 'code':
        return bool(''.join(cell.get('source', [])).strip()) or bool(cell.get('outputs'))
    return bool(''.join(cell.get('source', [])).strip())


def _slide_has_content(slide, cells):
    """Есть ли на слайде хотя бы один непустой блок после дедупликации (ENV-41)."""
    title_i = None
    for i in slide['cells']:
        c = cells[i]
        if c.get('type') == 'markdown' and _atx_title(''.join(c.get('source', []))):
            title_i = i
            break
    return any(_cell_visible(cells[i], i == title_i) for i in slide['cells'])


def _add_subtitles(data, kind_label, hours):
    """Титульным слайдам из одного заголовка даём подзаголовок (тип · часы), чтобы слайд не был пуст."""
    subtitle = f'{kind_label} · {_fmt_hours(hours)}'
    cells = data['cells']
    for s in data['slides']:
        if not _slide_has_content(s, cells):
            s['subtitle'] = subtitle


def _token_slug(token):
    if token.startswith('П'):
        return 'p' + str(int(token[1:]))
    return 'l' + token  # «01» → «l01» (slug лекции с ведущим нулём, как в build_site.py)


# ENV-12: короткие человекочитаемые подписи модулей для чипов навигации главной.
# Ключи — технические id блоков (M1…M6 в PLAN.md); значения — имена без кода.
MODULE_SHORT = {
    'M1': 'Основы A/B',
    'M2': 'Множественное тестирование',
    'M3': 'Компоненты тестов',
    'M4': 'Последовательные дизайны',
    'M5': 'Альтернативные дизайны',
    'M6': 'Культура экспериментов',
}


def _parse_blocks(plan_path, reader=False):
    """Модули M1–M6: режим source — раздел «Порядок прохождения» PLAN.md; режим repo (`reader=True`, ENV-56b) —
    раздел «Список материалов» `lectures/README.md` репозитория читки.

    PLAN.md: токены строк вида «01 → 02 → П1» переводятся в слаги; порядок модулей и занятий внутри
    модуля — порядок прохождения (детерминированный, не по номеру занятия).
    README читки (README-PR): Mermaid-карта — `subgraph` темы → блок (`id` = M<k> по порядку следования,
    `title` = `short` = тема), слаги — узлы карты в порядке строк; fallback без карты — прежние таблицы
    `### <тема>` с строками `| NN |` / `| ПN |`.
    Правило собрано здесь, а не размазано по JS: один источник правды для главной страницы.
    """
    text = plan_path.read_text(encoding='utf-8').replace('\r\n', '\n')
    if reader:
        return _parse_reader_blocks(text)
    blocks = []
    cur = None
    for line in text.split('\n'):
        m = re.match(r'^###\s+(M\d+)\s*·\s*(.+?)\s*$', line)
        if m:
            mid = m.group(1)
            cur = {
                'id': mid,
                'title': m.group(2).strip(),
                'short': MODULE_SHORT.get(mid, m.group(2).strip()),
                'slugs': [],
            }
            blocks.append(cur)
            continue
        if cur is None or '→' not in line:
            continue
        tokens = [t.strip() for t in line.split('→')]
        if tokens and all(re.match(r'^(?:П\d+|\d{1,2})$', t) for t in tokens):
            cur['slugs'].extend(_token_slug(t) for t in tokens)
    return blocks


READER_ROW_RX = re.compile(r'^\|\s*(П\d+|\d{2})\s*\|')
MERMAID_FENCE_RX = re.compile(r'```mermaid[ \t]*\n(.*?)\n```', re.S)
MERMAID_SUBGRAPH_RX = re.compile(r'^\s*subgraph\s+\w+\["(.+?)"\]\s*$')
MERMAID_NODE_RX = re.compile(r'^\s*(n(?:P\d+|\d{2}))\["(.+?)"\]\s*$')


def _parse_reader_mermaid(text):
    """Блоки из Mermaid-карты README читки (README-PR): `subgraph T<k>["<тема>"]` открывает блок M<k> (по
    порядку следования), узлы `n01["…"]`/`nP1["…"]` в порядке строк дают слаги (`l01`, `p1`). Нет карты — []."""
    m = MERMAID_FENCE_RX.search(text)
    if not m:
        return []
    blocks, cur = [], None
    for line in m.group(1).split('\n'):
        s = MERMAID_SUBGRAPH_RX.match(line)
        if s:
            theme = s.group(1).strip()
            cur = {'id': f'M{len(blocks) + 1}', 'title': theme, 'short': theme, 'slugs': []}
            blocks.append(cur)
            continue
        if cur is None:
            continue
        if line.strip() == 'end':
            cur = None
            continue
        n = MERMAID_NODE_RX.match(line)
        if n:
            key = n.group(1)
            token = ('П' + key[2:]) if key.startswith('nP') else key[1:]
            cur['slugs'].append(_token_slug(token))
    return blocks


def _parse_reader_blocks(text):
    """Блоки README читки (ENV-56b; README-PR): карта Mermaid (6 subgraph'ов) → блоки M1…M6: тема = подпись
    subgraph, слаги — узлы в порядке строк. Таблицы «Лекции»/«Практики» (стр. 2 презентации) тематических строк не
    несут, поэтому основной формат — карта. Fallback, если карты нет (старый формат README): `### <тема>` внутри
    `## Список материалов` открывает блок, строки `| NN |`/`| ПN |` добавляют слаги; вне раздела строки не читаются."""
    blocks = _parse_reader_mermaid(text)
    if blocks:
        return blocks
    blocks, cur, in_list = [], None, False
    for line in text.split('\n'):
        if line.startswith('## '):
            in_list = line.strip() == '## Список материалов'
            cur = None
            continue
        if not in_list:
            continue
        m = re.match(r'^###\s+(.+?)\s*$', line)
        if m:
            cur = {'id': f'M{len(blocks) + 1}', 'title': m.group(1), 'short': m.group(1), 'slugs': []}
            blocks.append(cur)
            continue
        m = READER_ROW_RX.match(line) if cur is not None else None
        if m:
            cur['slugs'].append(_token_slug(m.group(1)))
    return blocks


def _attach_frames(data, slug):
    """Встраивает предрасчитанные кадры демо (L01-04) в ячейку `cell_id` из `env/frames/<slug>/manifest.json`.

    Манифеста нет — ничего не делает (остальные занятия не меняются). Манифест есть — проверяет схему,
    файлы PNG и sha256 и записывает в ячейку `frames` с base64-картинками; путей `env/frames` в данных чтения нет.
    """
    frames_dir = FRAMES_DIR / slug
    manifest_path = frames_dir / 'manifest.json'
    if not manifest_path.is_file():
        return

    def bad(message, cell=None):
        return BuildError(f'кадры {slug}: {message}', lesson=slug, cell=cell)

    try:
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as e:
        raise bad(f'не читается манифест: {e}') from None
    if not isinstance(manifest, dict) or manifest.get('schema') != 'frames/1':
        raise bad('схема манифеста не frames/1')
    if manifest.get('lesson') != slug:
        raise bad(f'lesson={manifest.get("lesson")!r} не совпадает с {slug!r}')
    cell_id = manifest.get('cell_id')
    if not isinstance(cell_id, str) or not cell_id:
        raise bad('нет cell_id')
    for key in ('param', 'label'):
        if not isinstance(manifest.get(key), str) or not manifest[key]:
            raise bad(f'нет поля {key}')
    values = manifest.get('values')
    if not isinstance(values, list) or not values or len(set(json.dumps(v, sort_keys=True) for v in values)) != len(values):
        raise bad('values: нужен непустой список уникальных значений')
    default = manifest.get('default')
    if default not in values:
        raise bad('default отсутствует в values')
    fixed = manifest.get('fixed')
    if (not isinstance(fixed, list) or not all(isinstance(f, dict) and f.get('name') and 'value' in f for f in fixed)
            or not any(f.get('name') == 'B' for f in fixed)):
        raise bad('fixed: нужен непустой список с фиксированным B')
    frames = manifest.get('frames')
    if not isinstance(frames, list) or len(frames) != len(values):
        raise bad('frames: длина не совпадает с values')
    images = []
    for i, (frame, value) in enumerate(zip(frames, values)):
        name = f'frame-{i:02d}.png'
        if not isinstance(frame, dict) or frame.get('value') != value:
            raise bad(f'frames[{i}].value не совпадает с values[{i}]')
        if frame.get('file') != name:
            raise bad(f'frames[{i}].file должен быть {name}')
        path = frames_dir / name
        if not path.is_file():
            raise bad(f'нет файла {name}')
        blob = path.read_bytes()
        if not blob.startswith(b'\x89PNG\r\n\x1a\n'):
            raise bad(f'{name}: нет сигнатуры PNG')
        if len(blob) <= 1000:
            raise bad(f'{name}: слишком маленький PNG')
        if frame.get('sha256') != hashlib.sha256(blob).hexdigest():
            raise bad(f'{name}: sha256 не совпадает с манифестом')
        images.append('data:image/png;base64,' + base64.b64encode(blob).decode('ascii'))

    cells = [c for c in data['cells'] if c.get('id') == cell_id]
    if len(cells) != 1:
        raise bad(f'ячейка {cell_id!r} найдена {len(cells)} раз, нужна ровно одна', cell=cell_id)
    cells[0]['frames'] = {
        'param': manifest['param'], 'label': manifest['label'], 'default': default,
        'fixed': fixed, 'values': values, 'images': images,
    }


def _build_lesson(lesson, nb, env_dst, block_id=None):
    slug = lesson.slug
    try:
        practice_info = practice.analyze_practice(nb)
    except practice.BuildError as e:
        raise BuildError(str(e), lesson=lesson.id, cell=e.cell) from None
    data = build_lesson_data(nb, lesson, practice_info)
    _attach_frames(data, slug)
    readme_text = lesson.readme.read_text(encoding='utf-8').replace('\r\n', '\n') if lesson.readme.exists() else ''
    hours = getattr(lesson, 'hours', None)      # ENV-56b: режим repo — из export.json (паспорта в снимках нет)
    if hours is None:
        hours = _lesson_hours(readme_text)       # паспорт README (синтетические занятия тестов; в исходнике с ENV-60 его нет)
    if hours is None:
        hours = _plan_hours(lesson)              # ENV-60-fix2: режим source — канон PLAN.md
    if hours is not None:
        _add_subtitles(data, _kind_label(lesson.kind), hours)
    # ENV-13: медиа и ссылки markdown-ячеек. Картинки и data/ копируются рядом с ноутбуком;
    # в данных — база путей и ссылки на файлы копии (`links`).
    lesson_dst = env_dst / 'notebooks' / slug
    asset_base = data.get('asset_base', '')
    assets = _copy_assets(lesson, nb, lesson_dst)
    _copy_data(lesson, lesson_dst)
    links = _lesson_links(lesson, nb, lesson_dst, asset_base)
    for c in data['cells']:
        if c['i'] in links:
            c['links'] = links[c['i']]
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

    # ENV-08: раздача handout/<slug>/ (student-ноутбук + data/ без ключа) для размеченных практик.
    practice_manifest = None
    if practice_info is not None:
        try:
            handout = practice.write_handout(nb, lesson, env_dst)
        except practice.BuildError as e:
            raise BuildError(str(e), lesson=lesson.id, cell=e.cell) from None
        if practice_info.get('schema') == 'practice-skeleton/4':
            # P1-03 (ADR 0058): /4 — минимальный студент, без stages/total/warmup_bank (как /3, но без них).
            practice_manifest = {
                'plan': practice_info['plan'],
                'student': handout['student'],
                'handout': handout['handout'],
                'warmup_bank': None,
            }
        else:
            practice_manifest = {
                'plan': practice_info['plan'],
                'stages': practice_info['stages'],
                'total': practice_info['total'],
                'student': handout['student'],
                'handout': handout['handout'],
                'warmup_bank': None,
            }
            bank_name = practice_info['warmup_bank']
            if bank_name:
                bank_dir = getattr(lesson, 'bank_dir', None) or (lesson.folder.parent / 'bank')
                bank_src = Path(bank_dir) / bank_name
                if not bank_src.is_file():
                    raise BuildError(f'нет банка разминки {bank_name}', lesson=lesson.id)
                bank_dst = env_dst / 'bank' / bank_name
                bank_dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(bank_src, bank_dst)
                practice_manifest['warmup_bank'] = {'path': f'bank/{bank_name}', 'sha256': _sha256(bank_dst)}

    return {
        'id': lesson.id,
        'slug': slug,
        'kind': lesson.kind,
        'course': lesson.course_no,
        'number': lesson.number,
        'title': lesson.title,
        'hours': hours,
        'about': _lesson_about(readme_text),
        'block': block_id,
        'folder': lesson.rel,
        'notebook': {'path': f'notebooks/{slug}/{nb_name}', 'name': nb_name, 'sha256': _sha256(lesson.notebook)},
        'split': data_split(nb),
        'cells': len(nb['cells']),
        'cell_ids': [c.get('id') for c in nb['cells']],
        'slides': len(data['slides']),
        'assets': len(assets),
        'groups': data['groups'],
        'data': {'path': f'data/{slug}.json', 'sha256': _sha256(data_path)},
        'notes': {'path': f'notes/{slug}.json', 'sha256': _sha256(notes_path), 'cells': len(notes)},
        'outputs': _count_outputs(nb),
        'practice': practice_manifest,
    }


def data_split(nb):
    """Режим разбивки чтения — всегда auto (по ATX-заголовкам)."""
    return 'auto'


def _static_version(env_src) -> str:
    """L01-03: версия статики в URL — обход HTTP-кэша без валидации (http.server отдаёт только Last-Modified);
    исходники без `?v=`. sha256 от «относительный путь + \\n + байты» всех файлов css/, js/, vendor/."""
    env_src = Path(env_src)
    h = hashlib.sha256()
    paths = set()
    for sub in ('css', 'js', 'vendor'):
        paths.update(env_src.joinpath(sub).rglob('*'))
    for path in sorted((p for p in paths if p.is_file()), key=lambda p: p.relative_to(env_src).as_posix()):
        rel = path.relative_to(env_src)
        if '__pycache__' in rel.parts or path.suffix == '.pyc':
            continue
        h.update(rel.as_posix().encode('utf-8'))
        h.update(b'\n')
        h.update(path.read_bytes())
    return h.hexdigest()[:12]


def _stamp_html(text, v):
    """L01-03: версия в локальных href/src HTML; остальные ссылки не трогаем."""
    return re.sub(r'(href|src)="((?:css|js|vendor)/[^"?]+)"', r'\1="\2?v=' + v + '"', text)


def _stamp_js(text, v):
    """L01-03: версия в относительных статических импортах ES-модулей."""
    return re.sub(r"(from\s+')(\.{1,2}/[^'?\"']+\.js)(')", r'\1\2?v=' + v + r'\3', text)


def build_bundle(modules, out):
    """Собирает `<OUT>/env/` и возвращает манифест (dict)."""
    env_src = Path(__file__).resolve().parent
    env_dst = Path(out) / 'env'
    env_dst.mkdir(parents=True, exist_ok=True)
    v = _static_version(env_src)
    for name in ('index.html', 'read.html'):
        text = (env_src / name).read_bytes().decode('utf-8')
        (env_dst / name).write_bytes(_stamp_html(text, v).encode('utf-8'))
    for sub in ('css', 'vendor'):
        shutil.copytree(env_src / sub, env_dst / sub)
    for src in sorted((env_src / 'js').rglob('*')):
        dst = env_dst / 'js' / src.relative_to(env_src / 'js')
        if src.is_dir():
            dst.mkdir(parents=True, exist_ok=True)
        elif src.suffix == '.js':
            dst.parent.mkdir(parents=True, exist_ok=True)
            text = src.read_bytes().decode('utf-8')
            dst.write_bytes(_stamp_js(text, v).encode('utf-8'))
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)

    root = Path(__file__).resolve().parent.parent
    # ENV-34e-b/ENV-56b: в режиме repo блоки M1–M6 — из «Списка материалов» `lectures/README.md`,
    # путь передаёт course_dir (ReaderCourse.blocks_path); в режиме source — прежний PLAN.md.
    blocks_path = getattr(modules[0][1], 'blocks_path', None) if modules else None
    blocks = _parse_blocks(Path(blocks_path) if blocks_path is not None else root / 'PLAN.md',
                           reader=blocks_path is not None)
    block_of = {slug: b['id'] for b in blocks for slug in b['slugs']}

    lessons = [l for _, _, ls in modules for l in ls]
    manifest_lessons = []
    for lesson in lessons:
        nb = json.loads(lesson.notebook.read_text(encoding='utf-8'))
        try:
            manifest_lessons.append(_build_lesson(lesson, nb, env_dst, block_id=block_of.get(lesson.slug)))
        except BuildError as e:
            if e.lesson is None:
                e.lesson = lesson.id
            raise
    manifest = {
        'schema_version': 2,
        'product': 'Лекторий',
        'lessons': manifest_lessons,
        'blocks': blocks,
        'vendor': 'vendor/vendor.json',
    }
    _write_json(env_dst / 'manifest.json', manifest)
    return manifest


# --- P1-05-5 (I13): «Лекторий» = ноутбуки — механическая сверка артефакта с источниками ---

def check_bundle(root=None, out=None):
    """Сверяет `site_build/env/manifest.json` с ноутбуками-источниками и копиями в бандле, без сборки.

    Для каждого `lessons[i]` пересчитывает sha256 источника (`<root>/<folder>/<notebook.name>`), сверяет
    с `notebook.sha256` манифеста и с sha256 копии `notebooks/<slug>/<name>` в бандле. Ничего не пишет.
    `root` — корень репозитория (по умолчанию корень `env/build.py`), `out` — каталог сборки (по умолчанию
    `<root>/site_build`), манифест — `<out>/env/manifest.json`. Возвращает `(ok, rows)`: `ok` — все
    предметы сошлись, `rows` — список словарей `{id, slug, ok, source, manifest, artifact}` с sha256
    (None — файла нет). Нет манифеста, он битый или пустой — `ok = False`."""
    root = Path(root).resolve() if root is not None else Path(__file__).resolve().parent.parent
    out = Path(out).resolve() if out is not None else root / 'site_build'
    env_dst = out / 'env'
    manifest_path = env_dst / 'manifest.json'
    if not manifest_path.is_file():
        print(f'РАСХОЖДЕНИЕ: нет манифеста {manifest_path} — пересоберите: python site/build_site.py')
        return False, []
    try:
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as e:
        print(f'РАСХОЖДЕНИЕ: не читается манифест {manifest_path}: {e}')
        return False, []
    lessons = manifest.get('lessons') if isinstance(manifest, dict) else None
    if not isinstance(lessons, list) or not lessons:
        print(f'РАСХОЖДЕНИЕ: в манифесте {manifest_path} нет списка lessons')
        return False, []
    print(f'Проверка «Лекторий» = ноутбуки: {manifest_path}')
    rows = []
    for lesson in lessons:
        lid = lesson.get('id') if isinstance(lesson, dict) else None
        slug = lesson.get('slug') if isinstance(lesson, dict) else None
        nb = lesson.get('notebook') if isinstance(lesson, dict) else None
        nb = nb if isinstance(nb, dict) else {}
        name = nb.get('name')
        folder = lesson.get('folder') if isinstance(lesson, dict) else None
        src = root / folder / name if folder and name else None
        art = env_dst / 'notebooks' / slug / name if slug and name else None
        sha_src = _sha256(src) if src is not None and src.is_file() else None
        sha_art = _sha256(art) if art is not None and art.is_file() else None
        sha_manifest = nb.get('sha256')
        ok = bool(sha_src) and sha_src == sha_manifest == sha_art
        rows.append({'id': lid, 'slug': slug, 'ok': ok, 'source': sha_src,
                     'manifest': sha_manifest, 'artifact': sha_art})
        print(f'{lid} · {slug} · {"ok" if ok else "РАСХОЖДЕНИЕ"}')
        if not ok:
            print(f'    источник: {sha_src or "ФАЙЛА НЕТ"} ({src})')
            print(f'    манифест: {sha_manifest or "НЕТ sha256"}')
            print(f'    бандл:    {sha_art or "ФАЙЛА НЕТ"} ({art})')
    good = sum(1 for r in rows if r['ok'])
    print(f'Итог: {good} из {len(rows)} ok' + ('' if good == len(rows) else f', расхождений {len(rows) - good}'))
    return good == len(rows), rows


def main(argv=None):
    """CLI: `python env/build.py --check` — сверка артефакта с источниками (сборка — `site/build_site.py`)."""
    parser = argparse.ArgumentParser(description='«Лекторий»: сверка site_build/env с ноутбуками-источниками')
    parser.add_argument('--check', action='store_true',
                        help='прочитать site_build/env/manifest.json и сверить sha256 всех предметов (без сборки)')
    parser.add_argument('--root', default=None,
                        help='корень репозитория (по умолчанию — корень env/build.py); нужно для тестов и чужой копии')
    parser.add_argument('--out', default=None,
                        help='каталог сборки (по умолчанию <root>/site_build)')
    args = parser.parse_args(argv)
    if not args.check:
        parser.error('нужен --check (сборка бандла — python site/build_site.py)')
    ok, _rows = check_bundle(args.root, args.out)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main())
