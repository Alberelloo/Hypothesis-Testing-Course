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
import copy
import hashlib
import importlib.util
import json
import re
import shutil
import struct
import sys
from pathlib import Path
from typing import NamedTuple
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

# ENV-13: обычные ссылки markdown-ячеек (без `!` перед `[`); виджет без исполнения — заглушка в рендере.
LINK_MD = re.compile(r'(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+"[^"]*")?\)')
LINK_HTML = re.compile(r'<a\b[^>]*\bhref="([^"]+)"')
WIDGET_VIEW = 'application/vnd.jupyter.widget-view+json'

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
        re.compile(r"^\S+:\d+: UserWarning: FigureCanvasAgg is non-interactive[^\n]*$"),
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


def _slides_only(cell, i=None):
    """VIS-30: валидация `metadata.slideshow.only`; True только для строгого JSON true с marked-меткой.

    `only` — булев флаг slides-only слоя: ячейка видна колоде (marked), но не чтению. Допустим только
    у markdown/code-ячеек и только вместе со `slide_type` из `slide`/`subslide`/`fragment`; `only: false`,
    не-булево, без `slide_type`, у `notes`/`skip`/`raw` — BuildError."""
    md = cell.get('metadata')
    sw = md.get('slideshow') if isinstance(md, dict) else None
    if not isinstance(sw, dict) or 'only' not in sw:
        return False
    only = sw.get('only')
    if only is not True:
        raise BuildError(f'metadata.slideshow.only должно быть true, получено {only!r}', cell=i)
    st = sw.get('slide_type')
    if st not in ('slide', 'subslide', 'fragment'):
        raise BuildError(f'slideshow.only допустимо только со slide/subslide/fragment, получено {st!r}', cell=i)
    if cell.get('cell_type') not in ('markdown', 'code'):
        raise BuildError(f'slideshow.only на ячейке типа {cell.get("cell_type")}', cell=i)
    return True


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
    _slides_only(cell, i)  # VIS-30: валидация флага only (тип, метка, тип ячейки)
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


def _cell_id(cell, i=None):
    """Id ячейки для маппинга фигур (ENV-09b): верхний `cell.id`, затем `metadata.id`, затем `c<индекс>`.

    Зеркало figures/runner.py::_cell_id + fallback: у л01/02/04/05 id живёт в `metadata.id`
    (верхний пуст), у ячейки без id вообще — `c<индекс>` (порядковый индекс в ноутбуке).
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
    """Возвращает (mode, slides, roles, slide_of, codes, runs) по ноутбуку (C)."""
    cells = nb['cells']
    slide_types, codes, runs = [], [], []
    for i, cell in enumerate(cells):
        st, code, run = _cell_meta(cell, i)
        slide_types.append(st)
        codes.append(code)
        runs.append(run)
    mode = 'marked' if 'slide' in slide_types else 'auto'
    if mode == 'auto':
        for i, cell in enumerate(cells):
            if _slides_only(cell, i):
                raise BuildError('slideshow.only запрещено в auto-режиме (нужна marked-модель)', cell=i)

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


# VIS-09d Т.2: окно поиска предшествующего ATX-заголовка H2–H4 для code-стартовых слайдов колоды.
DECK_TITLE_WINDOW = 8


def _atx_heading(source):
    """VIS-09d Т.2: `(уровень, текст)` ATX-заголовка с первой непустой строки markdown; иначе `(None, None)`."""
    for line in (source or '').split('\n'):
        if not line.strip():
            continue
        m = re.match(r'^ {0,3}(#{1,6})\s+(.+?)\s*$', line)
        if not m:
            return None, None
        return len(m.group(1)), m.group(2).rstrip('#').strip()
    return None, None


def _bold_lead(source):
    """VIS-09d Т.2: текст болд-лида `**…**`/`__…__` в начале markdown (крайние пробелы и один хвостовой
    `.:;!?` срезаны); иначе None."""
    text = (source or '').strip()
    m = re.match(r'^(?:\*\*|__)(.+?)(?:\*\*|__)', text, re.S)
    if not m:
        return None
    lead = m.group(1).strip()
    if lead and lead[-1] in '.:;!?':
        lead = lead[:-1].rstrip()
    return lead or None


def _deck_slide_title(slide, nb_cells):
    """VIS-09d Т.2: заголовок слайда колоды из существующего текста ноутбука (подстрока source ячейки):
    (1) ATX relaxed по первой непустой строке markdown-ячейки слайда → (2) bold-лид первой markdown-ячейки →
    (3) ближайший предшествующий ATX H2–H4 в окне DECK_TITLE_WINDOW ячеек → (4) «Слайд N+1»."""
    cells = slide.get('cells') or []
    md = [nb_cells[i] for i in cells if nb_cells[i].get('cell_type') == 'markdown']
    for c in md:
        _level, title = _atx_heading(''.join(c.get('source', [])))
        if title:
            return title
    if md:
        lead = _bold_lead(''.join(md[0].get('source', [])))
        if lead:
            return lead
    start = cells[0] if cells else 0
    for i in range(start - 1, max(-1, start - 1 - DECK_TITLE_WINDOW), -1):
        c = nb_cells[i]
        if c.get('cell_type') != 'markdown':
            continue
        level, title = _atx_heading(''.join(c.get('source', [])))
        if title and level in (2, 3, 4):
            return title
    return f'Слайд {slide["n"] + 1}'


def _strip_slideshow(nb):
    """VIS-09c круг 2 (VIS-32/VIS-83): копия ноутбука без меток колоды в `metadata.slideshow`.

    Удаляются метки `slide`/`subslide`/`fragment` (разбивка чтения — как у ноутбука без разметки);
    `notes`/`skip` — часть модели чтения (ENV-4), их метки сохраняются; прочие `metadata` (`id`,
    `lecture`, `tags`) не трогаются.

    VIS-30: ячейка с `metadata.slideshow.only is True` (slides-only слой) для чтения — `skip`:
    метка заменяется на `{"slide_type": "skip"}` в копии, чтобы `_analyze` не видел её ни в
    `slides`, ни в группах, ни в TOC."""
    out = copy.deepcopy(nb)
    for i, cell in enumerate(out.get('cells') or []):
        md = cell.get('metadata')
        sw = md.get('slideshow') if isinstance(md, dict) else None
        if isinstance(sw, dict) and sw.get('only') is not None:
            _slides_only(cell, i)
            cell['metadata'] = dict(md)
            cell['metadata']['slideshow'] = {'slide_type': 'skip'}
            continue
        if isinstance(sw, dict) and sw.get('slide_type') in ('slide', 'subslide', 'fragment'):
            cell['metadata'] = {k: v for k, v in md.items() if k != 'slideshow'}
    return out


def split_slides(nb):
    """Модель слайдов ноутбука (C): `{'split': 'auto'|'marked', 'slides': [...]}`."""
    mode, slides, _roles, _slide_of, _codes, _runs = _analyze(nb)
    return {'split': mode, 'slides': slides}


# --- VIS-09b: колода презентации «Слайды» (deck) ---

# Мимы фигурных выводов (Т.4): картинка PNG/SVG или plotly. Ячейка с записью в фигурном манифесте (figures или
# interact) — тоже фигурная; это решает `_cell_is_figure` по переданным словарям сборки.
DECK_FIGURE_MIMES = ('image/png', 'image/svg', 'image/svg+xml', 'application/vnd.plotly.v1+json')
DECK_LAYOUTS = ('title', 'hero', 'columns', 'text')
SLIDE_FIG_VB = 900.0  # ширина viewBox фигур курса (нормировка кегля × slot_w / 900, зеркало VIS-30)
# VIS-09f Т.2: hero-слот по фактической ширине: slot_w = min(canvas_w − 2·pad, 0,65·body_h·aspect).
# VIS-22: body_h = 1080 − 2·48 − 48·1.15 − 12 − 44 − 12 = 860.8 (canvas.h − 2·pad − title·1.15 − pad/4 − footer.h − footer.gap)
SLIDE_HERO_HEIGHT_FRAC = 0.65   # = 65cqh из env/css/app.css (зеркало CSS)
SLIDE_HERO_BODY_H = 860.8       # px холста: 1080 − 2·48 − 48·1.15 − 12 − 44 − 12 (токены VIS-22: title 48)

# Лимиты раскладки из design/tokens.json (slide.hero.*, slide.layout.*, slide.footer.*, slide.font.*). В режиме repo
# (ENV-34e-b) копия стенда собирается без design/, поэтому значения по умолчанию совпадают с tokens.json; при наличии
# токенов читаются они. VIS-22: measure_chars удалён, title_font 48.
SLIDE_LIMIT_DEFAULTS = {'hero_max_text_chars': 280, 'hero_min_aspect': 1.2, 'columns_max': 2,
                        'font_min': 20, 'canvas_w': 1920, 'canvas_h': 1080, 'title_font': 48,
                        'canvas_pad': 48, 'footer_h': 44, 'footer_gap': 12}

_MD_IMAGE = re.compile(r'!\[[^\]]*\]\([^)]*\)')
# VIS-09e Т.4: markdown-ссылка → её видимая метка; остаточные URL (bare/`www.`) не считаются.
_MD_LINK = re.compile(r'\[([^\]]*)\]\((?:[^()]|\([^()]*\))*\)')
_MD_URL = re.compile(r'https?://[^\s)\]<>]+|www\.[^\s)\]<>]+', re.I)
_MD_HTML_IMAGE = re.compile(r'<img\b[^>]*>', re.I)
_MD_DATA_URI = re.compile(r'data:image/[^;\s]+;base64,[A-Za-z0-9+/=]+')
_MD_MATH_BLOCK = re.compile(r'\$\$.*?\$\$', re.S)
_MD_MATH_INLINE = re.compile(r'\$[^$\n]+\$')
_MD_MARKUP = re.compile(r'[#*_`|]')


def _slide_limits():
    """Лимиты раскладки слайда: slide.* из design/tokens.json, иначе те же значения (repo-режим без design/)."""
    path = Path(__file__).resolve().parent.parent / 'design' / 'tokens.json'
    try:
        slide = json.loads(path.read_text(encoding='utf-8')).get('slide') or {}
    except (OSError, ValueError):
        slide = {}

    def num(node, *keys):
        cur = node
        for key in keys:
            if not isinstance(cur, dict) or key not in cur:
                return None
            cur = cur[key]
        return float(cur) if isinstance(cur, (int, float)) and not isinstance(cur, bool) else None

    limits = {}
    sources = (('hero_max_text_chars', ('hero', 'max_text_chars')),
               ('hero_min_aspect', ('hero', 'min_aspect')),
               ('columns_max', ('layout', 'columns_max')),
               ('font_min', ('font', 'min')),
               ('canvas_w', ('canvas', 'w')),
               ('canvas_h', ('canvas', 'h')),
               ('title_font', ('font', 'title')),
               ('canvas_pad', ('canvas', 'pad')),
               ('footer_h', ('footer', 'height')),
               ('footer_gap', ('footer', 'gap')))
    for name, keys in sources:
        value = num(slide, *keys)
        limits[name] = value if value is not None else SLIDE_LIMIT_DEFAULTS[name]
    return limits


def _text_chars(source):
    """VIS-09b Т.4: видимая длина markdown-ячейки (приближение, не точный замер): source минус разметка
    (`#`, `*`, `_`, `` ` ``, `|` таблиц), минус блоки формул `$$…$$`/`$…$`, минус вставки картинок/base64,
    ссылки — только видимая метка, URL не считается; пробелы схлопываются до одного.
    Детерминированно, тестируется без браузера."""
    text = source or ''
    text = _MD_IMAGE.sub(' ', text)
    text = _MD_LINK.sub(r'\1', text)
    text = _MD_URL.sub(' ', text)
    text = _MD_HTML_IMAGE.sub(' ', text)
    text = _MD_DATA_URI.sub(' ', text)
    text = _MD_MATH_BLOCK.sub(' ', text)
    text = _MD_MATH_INLINE.sub(' ', text)
    text = _MD_MARKUP.sub('', text)
    return len(re.sub(r'\s+', ' ', text).strip())


_SVG_FONT_CSS = re.compile(r'font-size:\s*([\d.]+)px')
_SVG_FONT_ATTR = re.compile(r'font-size="([\d.]+)')


def _svg_min_font(text):
    """Минимальный кегль текста SVG (px): `font-size: Npx` и `font-size="N"`; None — не найден.

    Побайтно тот же regex/min, что `tests/test_VIS09b.py::_svg_min_font` (источник VIS-30)."""
    fonts = [float(x) for x in _SVG_FONT_CSS.findall(text)]
    fonts += [float(x) for x in _SVG_FONT_ATTR.findall(text)]
    return min(fonts) if fonts else None


def _cell_figure_min_font(cell, figures, interact):
    """VIS-09c круг 2 (VIS-30/VIS-82): минимальный кегль SVG-фигуры ячейки или None (кегль неизвестен).

    Источники по порядку: `cell['figure_min_fonts']` (уже собранная ячейка — пересчёт VIS-78),
    `figures[cell_id].min_font` (сборка), затем SVG в `outputs` (синтетика); у interact-кадров
    SVG-кегля нет — None. None означает «кегль неизвестен»: hero не отвергается (зеркало VIS-30)."""
    if isinstance(cell.get('figure_min_fonts'), list):
        vals = [v for v in cell['figure_min_fonts']
                if isinstance(v, (int, float)) and not isinstance(v, bool)]
        return min(vals) if vals else None
    cid = cell.get('id')
    entry = (figures or {}).get(cid) if figures else None
    if entry is not None:
        items = entry if isinstance(entry, list) else ([entry] if isinstance(entry, dict) else [])
        vals = [it.get('min_font') for it in items
                if isinstance(it, dict) and isinstance(it.get('min_font'), (int, float))
                and not isinstance(it.get('min_font'), bool)]
        return min(vals) if vals else None
    fonts = []
    for out in cell.get('outputs') or []:
        if not isinstance(out, dict) or out.get('output_type') not in ('execute_result', 'display_data'):
            continue
        data = out.get('data') or {}
        for mime in ('image/svg', 'image/svg+xml'):
            svg = data.get(mime)
            if isinstance(svg, (list, tuple)):
                svg = ''.join(str(x) for x in svg)
            if isinstance(svg, str):
                font = _svg_min_font(svg)
                if font is not None:
                    fonts.append(font)
    return min(fonts) if fonts else None


def _cell_is_figure(cell, figures, interact):
    """Фигурная ячейка (Т.4): outputs содержат image/png, image/svg, plotly или запись в фигурном манифесте
    занятия (figures — cell id → фигуры, interact — cell id → кадры interact)."""
    cid = cell.get('id')
    if cid and ((figures and cid in figures) or (interact and cid in interact)):
        return True
    for out in cell.get('outputs') or []:
        if not isinstance(out, dict) or out.get('output_type') not in ('execute_result', 'display_data'):
            continue
        data = out.get('data') or {}
        if any(mime in data for mime in DECK_FIGURE_MIMES):
            return True
    return False


def _png_aspect(b64):
    """Пропорция PNG из base64-вывода ячейки (без фигурного манифеста); None — не PNG."""
    if not isinstance(b64, str):
        return None
    head = b64[:256]
    try:
        raw = base64.b64decode(head + '=' * ((4 - len(head) % 4) % 4))
    except (ValueError, TypeError):
        return None
    if raw[:8] != b'\x89PNG\r\n\x1a\n' or raw[12:16] != b'IHDR' or len(raw) < 24:
        return None
    w, h = struct.unpack('>II', raw[16:24])
    return w / h if w and h else None


def _output_aspect(cell):
    """Пропорция первой фигуры из outputs ячейки: PNG (IHDR), SVG (width/height или viewBox), plotly
    (layout.width/layout.height, если оба заданы); иначе None."""
    for out in cell.get('outputs') or []:
        if not isinstance(out, dict) or out.get('output_type') not in ('execute_result', 'display_data'):
            continue
        data = out.get('data') or {}
        if 'image/png' in data:
            aspect = _png_aspect(data['image/png'])
            if aspect:
                return aspect
        for mime in ('image/svg', 'image/svg+xml'):
            if mime in data:
                svg = data[mime]
                if isinstance(svg, (list, tuple)):
                    svg = ''.join(str(x) for x in svg)
                if isinstance(svg, str):
                    size = _svg_size(svg)
                    if size:
                        return size[0] / size[1]
        if 'application/vnd.plotly.v1+json' in data:
            spec = data['application/vnd.plotly.v1+json']
            if isinstance(spec, str):
                try:
                    spec = json.loads(spec)
                except ValueError:
                    spec = None
            layout = (spec or {}).get('layout') or {}
            w, h = layout.get('width'), layout.get('height')
            if isinstance(w, (int, float)) and isinstance(h, (int, float)) and w > 0 and h > 0:
                return float(w) / float(h)
    return None


def _cell_figure_aspect(cell, figures, interact):
    """Пропорция фигуры ячейки: запись фигурного манифеста (figures, затем кадры interact), иначе outputs."""
    cid = cell.get('id')
    entry = (figures or {}).get(cid)
    if entry:
        items = entry if isinstance(entry, list) else [entry]
        for item in items:
            if not isinstance(item, dict):
                continue
            aspect = item.get('aspect')
            if isinstance(aspect, (int, float)) and not isinstance(aspect, bool) and aspect > 0:
                return float(aspect)
    for item in (interact or {}).get(cid) or []:
        for frame in item.get('frames') or []:
            aspects = frame.get('aspect')
            for aspect in (aspects if isinstance(aspects, list) else [aspects]):
                if isinstance(aspect, (int, float)) and not isinstance(aspect, bool) and aspect > 0:
                    return float(aspect)
    return _output_aspect(cell)


def _cell_figure_count(cell, figures, interact):
    """VIS-09f Т.2 (У.2): число изображений клетки — запись манифеста figures[cid] (dict → 1, list → len),
    иначе собранные cell['figures'] (то же правило), иначе interact-кадр → 1, иначе число фигурных выводов."""
    cid = cell.get('id')
    entry = (figures or {}).get(cid) if figures else None
    if entry is None:
        entry = cell.get('figures')
    if entry is not None:
        if isinstance(entry, list):
            return len([it for it in entry if it])
        return 1
    if (interact and cid in interact) or cell.get('interact'):
        return 1
    count = 0
    for out in cell.get('outputs') or []:
        if not isinstance(out, dict) or out.get('output_type') not in ('execute_result', 'display_data'):
            continue
        data = out.get('data') or {}
        if any(mime in data for mime in DECK_FIGURE_MIMES):
            count += 1
    return count


def _deck_layout(by_i, cells, fig_idx, md_idx, text_chars, limits, figures, interact):
    """Раскладка слайда колоды по правилам Т.4 (детерминированно, на сборке); возвращает (layout, ошибка|None).

    VIS-09c круг 2 (VIS-30/VIS-82): hero — только если кегль SVG-фигуры в слоте (кегль × slot_w / 900)
    не меньше N = slide.font.min; иначе фигура остаётся на слайде, но layout `text`.
    VIS-09f Т.2 (VIS-133): слот — фактическая ширина min(canvas_w − 2·pad, 0,65·body_h·aspect) и ровно одно
    изображение в фигурной ячейке."""
    if not fig_idx and len(md_idx) == 1 and _is_atx(by_i[md_idx[0]].get('source') or ''):
        return 'title', None
    if len(fig_idx) == 1:
        cell = by_i[fig_idx[0]]
        aspect = _cell_figure_aspect(cell, figures, interact)
        if (text_chars <= limits['hero_max_text_chars'] and aspect is not None
                and aspect > limits['hero_min_aspect']
                and _cell_figure_count(cell, figures, interact) == 1):
            min_font = _cell_figure_min_font(cell, figures, interact)
            slot_w = min(limits['canvas_w'] - 2 * limits['canvas_pad'],
                         SLIDE_HERO_HEIGHT_FRAC * SLIDE_HERO_BODY_H * aspect)
            font_ok = (min_font is None) or (min_font * slot_w / SLIDE_FIG_VB >= limits['font_min'])
            if font_ok:
                return 'hero', None
    if len(fig_idx) >= 2:
        return 'columns', ('columns_max' if len(fig_idx) > limits['columns_max'] else None)
    return 'text', None


def _deck_section(nb_cells, deck_cells, slide):
    """VIS-19: блок-подпись слайда (`section`) из существующего текста ноутбука (подстрока source/title):
    ближайший ATX H2 среди markdown-ячеек колоды с индексом ≤ первой ячейки слайда (собственный H2 слайда
    считается), иначе ближайший H1 там же, иначе `title` слайда. H3–H6 — заголовки слайдов/подпунктов, блоком
    не являются; H2/H1 из ячеек вне колоды (notes/skip/непомеченные) игнорируются."""
    cells = slide.get('cells') or []
    first = cells[0] if cells else -1
    deck = set(deck_cells or ())
    best = {1: None, 2: None}
    for i in sorted(deck):
        if i < 0 or i > first or i >= len(nb_cells):
            continue
        cell = nb_cells[i]
        if cell.get('cell_type') != 'markdown':
            continue
        level, text = _atx_heading(''.join(cell.get('source', [])))
        if level in (1, 2) and text:
            best[level] = text
    if best[2]:
        return best[2]
    if best[1]:
        return best[1]
    return slide.get('title') or ''


def _deck_marked_slides(nb, cells_by_i):
    """Слайды колоды marked-ноутбука (VIS-09b Т.2): только помеченные ячейки (slide/subslide/fragment);
    непомеченные остаются чтению, skip/notes в колоду не входят."""
    slides, cur, start = [], None, None
    for i, cell in enumerate(nb['cells']):
        st, _code, _run = _cell_meta(cell, i)
        if st in ('slide', 'subslide'):
            cur = {'n': len(slides), 'cells': [], 'title': '', 'fragments': 0}
            slides.append(cur)
            start = i
        elif st == 'fragment':
            if cur is None:
                cur = {'n': len(slides), 'cells': [], 'title': '', 'fragments': 0}
                slides.append(cur)
                start = i
        else:
            continue
        data_cell = cells_by_i.get(i)
        if not data_cell or not (data_cell.get('role') in ('content', 'fragment') or data_cell.get('slides_only')):
            continue
        cur['cells'].append(i)
        if st == 'fragment':
            cur['fragments'] += 1
    out = []
    for k, slide in enumerate(slides):
        if not slide['cells']:
            raise BuildError('пустой слайд колоды', cell=start)
        slide['n'] = k
        slide['title'] = _deck_slide_title({'cells': slide['cells'], 'n': k}, nb['cells'])
        out.append(slide)
    return out


def _build_deck(nb, cells, slides, mode, figures=None, interact=None):
    """VIS-09b Т.1/Т.2: колода презентации `{'split', 'draft', 'slides': [...]}` для всех занятий.
    auto — 1:1 проекция слайдов чтения (draft), marked — только помеченные ячейки; layout/text_chars/figures
    вычисляются на сборке (Т.4), JS их не выбирает."""
    by_i = {c['i']: c for c in cells}
    limits = _slide_limits()
    if mode == 'marked':
        base = _deck_marked_slides(nb, by_i)
    else:
        base = [{'n': k, 'cells': list(s['cells']), 'title': s['title'], 'fragments': 0}
                for k, s in enumerate(slides)]
    out = []
    deck_cells = sorted({i for slide in base for i in (slide.get('cells') or [])})
    for k, slide in enumerate(base):
        indices = [i for i in slide['cells'] if i in by_i]
        fig_idx = [i for i in indices if _cell_is_figure(by_i[i], figures, interact)]
        md_idx = [i for i in indices if by_i[i].get('type') == 'markdown']
        text_chars = sum(_text_chars(by_i[i].get('source') or '') for i in md_idx)
        layout, error = _deck_layout(by_i, cells, fig_idx, md_idx, text_chars, limits, figures, interact)
        item = {
            'n': k,
            'layout': layout,
            'cells': indices,
            'title': slide['title'],
            'section': _deck_section(nb.get('cells') or [], deck_cells, slide),
            'figures': len(fig_idx),
            'text_chars': text_chars,
            'fragments': 0 if mode == 'auto' else slide.get('fragments', 0),
        }
        if error:
            item['layout_error'] = error
        out.append(item)
    return {'split': mode, 'draft': mode == 'auto', 'slides': out}


def build_lesson_data(nb, lesson, practice_info=None, figures=None, interact=None):
    """Содержимое `data/<slug>.json` (B, I): ячейки без заметок/skip-текста, слайды, группы, решения.

    `practice_info` — результат `analyze_practice(nb)` (или None): даёт `phase`/`prole` на ячейку (ENV-08).
    `figures`/`interact` — записи фигурного манифеста занятия (cell id → фигуры / кадры interact; VIS-09b):
    нужны для определения фигурных ячеек колоды; без них фигура узнаётся по выводам ячейки.

    ENV-33: `outputs` проходят `clean_outputs` (tqdm ENV-06 + технический шум `NOISE_LINE`); ячейка, у которой
    сработал шаблон шума, получает `outputs_filtered: ["warnings"]`.
    ENV-57c: после чистки пустые выводы (пробельный `stream`, пустые `display_data`/`execute_result`/`error`)
    убираются `_drop_empty_outputs` — в данных чтения их нет, как и `clean_outputs` от ноутбука (ENV-01 B).
    VIS-09b: аддитивный ключ `deck` — колода презентации (модель чтения `slides` не меняется).
    """
    mode, _m_slides, _m_roles, _m_slide_of, codes, runs = _analyze(nb)          # режим + валидация slide_type (C.1)
    _, slides, roles, slide_of, _c, _r = _analyze(_strip_slideshow(nb))         # чтение — всегда auto (VIS-83)
    solution = _solution_flags(nb)
    groups, group_of = _compute_groups(nb, roles, slide_of, codes, solution)
    cell_phase = practice_info['cell_phase'] if practice_info else [None] * len(nb['cells'])
    cell_prole = practice_info['cell_prole'] if practice_info else [None] * len(nb['cells'])
    cleaned = [_clean_streams(cell.get('outputs', [])) for cell in nb['cells']]
    outputs = [_drop_empty_outputs(c[0]) for c in cleaned]
    cells = []
    for i, cell in enumerate(nb['cells']):
        tags = (cell.get('metadata') or {}).get('tags') or []
        role = roles[i]
        is_only = _slides_only(cell, i)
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
            # ENV-13: в выводах есть виджет (widget-view) — без исполнения заглушка; помечаем ячейку и слайд.
            d['interactive'] = any(
                o.get('output_type') in ('execute_result', 'display_data')
                and WIDGET_VIEW in (o.get('data') or {}) for o in outputs[i])
        if is_only:
            # VIS-30: slides-only ячейка имеет role='skip' (невидима чтению), но колоде нужен source/outputs.
            d['slides_only'] = True
        if role not in ('notes', 'skip') or is_only:
            d['source'] = ''.join(cell.get('source', []))
            d['outputs'] = outputs[i]
            if cleaned[i][1]:
                # ENV-33: в выводах ячейки был отфильтрован технический шум — пометка в данных.
                d['outputs_filtered'] = cleaned[i][1]
        cells.append(d)
    for s in slides:
        s['interactive'] = any(cells[i].get('interactive') for i in s['cells'])
    data = {'schema_version': 2, 'lesson': lesson.id, 'cells': cells, 'slides': slides,
            'groups': groups, 'deck': _build_deck(nb, cells, slides, mode, figures=figures, interact=interact)}
    slug = getattr(lesson, 'slug', None)
    if slug:
        # ENV-13: база относительных путей медиа/ссылок markdown — копия занятия (страницы лежат в корне бандла).
        data['asset_base'] = f'notebooks/{slug}/'
    return data


def _is_local(ref):
    """Относительная ссылка на файл занятия: без схемы (`http:`, `data:`), не от корня и не якорь."""
    return bool(ref) and not re.match(r'[A-Za-z][A-Za-z0-9+.-]*:', ref) and not ref.startswith(('/', '#'))


def _themed_pair(src):
    """ENV-13: (`<stem>-light<ext>`, `<stem>-dark<ext>`) рядом с файлом — пара тем, если есть оба; иначе None."""
    light = src.with_name(f'{src.stem}-light{src.suffix}')
    dark = src.with_name(f'{src.stem}-dark{src.suffix}')
    return (light, dark) if light.is_file() and dark.is_file() else None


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


def _copy_assets(lesson, nb, dest, asset_base=''):
    """Локальные картинки markdown-ячеек → `notebooks/<slug>/<путь>` (фильтр как copy_images).

    ENV-13: рядом с картинкой `<stem>.<ext>` может лежать пара тем `<stem>-light<ext>` и
    `<stem>-dark<ext>` (как SVG-фигуры ENV-09) — копируем оба и запоминаем пару для рендера.
    Возвращает `(пути, пары)`: пути — все скопированные файлы (картинки и их пары тем), пары —
    `{индекс ячейки: {ссылка: {light: <путь от корня бандла>, dark: <путь от корня бандла>}}}`.
    """
    seen = set()
    pairs = {}
    folder_res = lesson.folder.resolve()

    def copy(src, rel):
        dst = dest / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        seen.add(rel)

    for i, cell in enumerate(nb['cells']):
        for p in _local_refs(cell, (IMG_MD, IMG_HTML)):
            rel = unquote(p)
            src = (lesson.folder / rel).resolve()
            if not (src.is_file() and src.is_relative_to(folder_res)):
                print(f'WARNING: image not found: {lesson.id}: {p}', file=sys.stderr)
                continue
            copy(src, rel)
            pair = _themed_pair(src)
            if pair:
                entry = {}
                for theme, sib in zip(('light', 'dark'), pair):
                    sib_rel = (Path(rel).parent / sib.name).as_posix()
                    copy(sib, sib_rel)
                    entry[theme] = asset_base + sib_rel
                pairs.setdefault(i, {})[rel] = entry
    return sorted(seen), pairs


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


# --- ENV-09: SVG-фигуры из figures/<slug>/ (ADR 0036 D1) ---

# --- ENV-45: пропорция файла фигуры (ширина/высота) для предела высоты в CSS ---

_SVG_ROOT = re.compile(r'<svg\b([^>]*)>', re.S)
_SVG_ATTR = re.compile(r'\s([\w:-]+)\s*=\s*"([^"]*)"')
_SVG_LENGTH = re.compile(r'(-?[\d.]+)([a-z%]*)$')
# Абсолютные единицы SVG-атрибутов в px (96 dpi) — как naturalWidth у <img src="…svg"> в браузере.
_LENGTH_PX = {'px': 1.0, 'pt': 96 / 72, 'pc': 16.0, 'in': 96.0, 'cm': 96 / 2.54, 'mm': 96 / 25.4, 'q': 96 / 101.6}


def _svg_size(text):
    """(ширина, высота) корневого <svg> в px: атрибуты width/height в абсолютных единицах, иначе viewBox;
    иначе None (проценты, без размеров)."""
    m = _SVG_ROOT.search(text)
    if not m:
        return None
    attrs = dict(_SVG_ATTR.findall(m.group(1)))

    def length(value):
        mm = value and _SVG_LENGTH.match(value.strip())
        if not mm or mm.group(2).lower() not in _LENGTH_PX:
            return None
        return float(mm.group(1)) * _LENGTH_PX[mm.group(2).lower()]

    w, h = length(attrs.get('width')), length(attrs.get('height'))
    if w and h and w > 0 and h > 0:
        return w, h
    box = re.findall(r'-?[\d.]+(?:[eE][-+]?\d+)?', attrs.get('viewBox') or '')
    if len(box) == 4 and float(box[2]) > 0 and float(box[3]) > 0:
        return float(box[2]), float(box[3])
    return None


def _raster_size(head):
    """(ширина, высота) PNG/GIF/JPEG по началу файла; иначе None."""
    if head[:8] == b'\x89PNG\r\n\x1a\n' and head[12:16] == b'IHDR':
        return struct.unpack('>II', head[16:24])
    if head[:6] in (b'GIF87a', b'GIF89a'):
        return struct.unpack('<HH', head[6:10])
    if head[:2] == b'\xff\xd8':  # JPEG: размеры в сегменте SOF (C0–CF кроме C4, C8, CC)
        i = 2
        while i + 4 <= len(head) and head[i] == 0xFF:
            marker = head[i + 1]
            if marker in (0x01, 0xD8) or 0xD0 <= marker <= 0xD7:
                i += 2
                continue
            if marker in (0x4F, 0xFF) or not 0xC0 <= marker <= 0xFE:
                return None
            if marker in (0xDA, 0xD9):
                return None
            if marker not in (0xC4, 0xC8, 0xCC):  # SOF: длина (2), точность (1), высота (2), ширина (2)
                return struct.unpack('>HH', head[i + 5:i + 9])[::-1]
            i += 2 + int.from_bytes(head[i + 2:i + 4], 'big')
    return None


def _figure_aspect(path):
    """ENV-45: отношение ширины к высоте файла фигуры (SVG, PNG, GIF, JPEG), 4 знака; None — не определено."""
    path = Path(path)
    try:
        if path.suffix.lower() == '.svg':
            with open(path, 'rb') as f:
                size = _svg_size(f.read(1 << 14).decode('utf-8', 'ignore'))
        else:
            with open(path, 'rb') as f:
                size = _raster_size(f.read(1 << 16))
    except (OSError, ValueError, struct.error):
        return None
    if not size or not size[0] or not size[1]:
        return None
    return round(size[0] / size[1], 4)


def _figures_dir(lesson):
    """Каталог фигур занятия с `manifest.json` внутри.

    Режим source: `<repo>/figures/<slug>/`. Режим repo (ENV-34e-b): `figures/` внутри item-каталога
    репозитория читки (атрибут `figures_dir` у Lesson), без подкаталога `<slug>`.
    """
    own = getattr(lesson, 'figures_dir', None)
    if own is not None:
        return Path(own)
    return Path(__file__).resolve().parent.parent / 'figures' / lesson.slug


def _figures_manifest(lesson):
    """`figures/<slug>/manifest.json` (словарь) или None, если манифеста нет."""
    path = _figures_dir(lesson) / 'manifest.json'
    return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else None


def _load_figures(lesson, nb, env_dst, figures_root=None):
    """Читает `figures/<slug>/manifest.json`, сверяет sha256 ноутбука, копирует SVG/PNG в бандл.

    Возвращает {cell_id: [{light, dark, format?}, ...]} — пути относительно корня бандла env; ячейка
    с одной фигурой сворачивается в {light, dark[, format]}. У тяжёлой ячейки (format: "png") — пара
    PNG-карточек вместо SVG-пары (ADR 0036 D4); у остальных `format` отсутствует (SVG, обратная
    совместимость с л03/л06 и тестом ENV-34). Без манифеста — None (PNG-карточка).
    Расхождение sha256 — BuildError. `figures_root` — корень `figures/` (как у source-режима);
    по умолчанию — `_figures_dir(lesson)` (у repo-режима это сразу каталог item-фигур).
    """
    fig_dir = (Path(figures_root) / lesson.slug) if figures_root is not None else _figures_dir(lesson)
    manifest_path = fig_dir / 'manifest.json'
    if not manifest_path.is_file():
        return None
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    if manifest.get('notebook_sha256') != _sha256(lesson.notebook):
        raise BuildError(
            f'sha256 ноутбука расходится с figures/{lesson.slug}/manifest.json; '
            f'пересоберите фигуры: python figures/build.py --lesson {lesson.number}',
            lesson=lesson.id)
    dst_dir = env_dst / 'figures' / lesson.slug
    dst_dir.mkdir(parents=True, exist_ok=True)
    figures = {}
    for f in manifest.get('figures', []):
        cell, light, dark = f.get('cell'), f.get('light'), f.get('dark')
        if not cell or not light or not dark:
            raise BuildError(f'неполная запись фигуры в figures/{lesson.slug}/manifest.json', lesson=lesson.id)
        for name in (light, dark):
            src = manifest_path.parent / name
            if not src.is_file():
                raise BuildError(f'нет файла фигуры {name}', lesson=lesson.id)
            shutil.copyfile(src, dst_dir / name)
        entry = {
            'light': f'figures/{lesson.slug}/{light}',
            'dark': f'figures/{lesson.slug}/{dark}',
        }
        if f.get('format') == 'png':
            entry['format'] = 'png'  # тяжёлая ячейка — PNG-карточка, а не SVG-пара (ADR 0036 D4)
        aspect = _figure_aspect(manifest_path.parent / light)  # ENV-45: пропорция файла — предел высоты в CSS
        if aspect is not None:
            entry['aspect'] = aspect
        # VIS-09c круг 2: кегль SVG-фигуры (VIS-30) — служебное поле записи; изымается в `_build_lesson`
        # до `c['figures']` (набор ключей пары закреплён ENV-31). PNG-карточка и SVG без font-size — None.
        if f.get('format') != 'png' and str(light).lower().endswith('.svg'):
            try:
                svg_text = (manifest_path.parent / light).read_text(encoding='utf-8', errors='ignore')
            except OSError:
                svg_text = ''
            entry['min_font'] = _svg_min_font(svg_text)
        else:
            entry['min_font'] = None
        figures.setdefault(cell, []).append(entry)
    # ENV-09b: у мульти-ячейки (`<cell>-1`, `-2`) — список пар light/dark; одну пару сворачиваем
    # в {light, dark}, чтобы формат л03/л06 и `c["figures"]["light"]` (ENV-34) не менялись.
    for cell, pairs in figures.items():
        if len(pairs) == 1:
            figures[cell] = pairs[0]
    return figures


# --- ENV-21b: предрасчитанные кадры interact (`interact` манифеста фигур) ---

INTERACT_STATUSES = ('ok', 'static')


def _interact_files(entry):
    """[(путь относительно figures/<slug>/, ожидаемый sha256)] всех файлов записи `interact` манифеста:
    кадры (пара тем — одна или список для мульти-фигуры; txt/html/plotly), эталон `ref` и `ref.more`."""
    out = []

    def pairs(files, shas):
        if isinstance(files, list):
            return list(zip(files, shas if isinstance(shas, list) else []))
        return [(files, shas)]

    for fr in entry.get('frames') or []:
        if fr.get('files'):
            for files, shas in pairs(fr['files'], fr.get('sha256')):
                for side in ('light', 'dark'):
                    if files.get(side):
                        out.append((files[side], (shas or {}).get(side)))
        for key in ('txt', 'html', 'plotly'):
            if fr.get(key):
                out.append((fr[key], (fr.get('sha256') or {}).get(key)))
    ref = entry.get('ref')
    if ref:
        for r in [ref] + list(ref.get('more') or []):
            for side in ('light', 'dark'):
                if r.get(side):
                    out.append((r[side], (r.get('sha256') or {}).get(side)))
    return out


def _bundle_paths(node, base):
    """Копия записи с путями `interact/<имя>` → `figures/<slug>/interact/<имя>` (от корня бандла env)."""
    if isinstance(node, dict):
        return {k: _bundle_paths(v, base) for k, v in node.items()}
    if isinstance(node, list):
        return [_bundle_paths(v, base) for v in node]
    if isinstance(node, str) and node.startswith('interact/'):
        return base + node
    return node


def _load_interact(lesson, env_dst, figures_root=None):
    """ENV-21b: ключ `interact` манифеста фигур → {cell_id: [записи по вызовам]} для `cell.interact`.

    Нет манифеста или ключа — None (данные занятия не меняются). Файлы кадров копируются в
    `figures/<slug>/interact/` бандла, sha256 каждого сверяется с манифестом (нет файла или расхождение —
    BuildError, как у фигур). Запись `ok` идёт в данных с путями от корня бандла; `static` сжимается до
    `{cell, call, status, reason[, detail]}`. `cell.interactive` не трогается. `figures_root` — каталог
    `figures/` (по умолчанию в репозитории; тесты подставляют копию с испорченным кадром).
    """
    fig_dir = (Path(figures_root) / lesson.slug) if figures_root else _figures_dir(lesson)
    manifest_path = fig_dir / 'manifest.json'
    if not manifest_path.is_file():
        return None
    entries = json.loads(manifest_path.read_text(encoding='utf-8')).get('interact')
    if not entries:
        return None
    base = f'figures/{lesson.slug}/'
    dst_dir = env_dst / 'figures' / lesson.slug
    by_cell = {}
    for e in entries:
        cell, status = e.get('cell'), e.get('status')
        if status not in INTERACT_STATUSES:
            raise BuildError(f'запись interact со статусом {status!r} в figures/{lesson.slug}/manifest.json',
                             lesson=lesson.id)
        if not cell:
            continue  # вызов вне ячейки-кандидата (псевдоним импорта, служебная ошибка) — нечего показывать
        if status != 'ok':
            item = {'cell': cell, 'call': e.get('call'), 'status': 'static', 'reason': e.get('reason') or 'error'}
            if e.get('detail'):
                item['detail'] = e['detail']
        else:
            for rel, sha in _interact_files(e):
                src = manifest_path.parent / rel
                if not src.is_file():
                    raise BuildError(f'нет файла кадра {rel}', lesson=lesson.id, cell=cell)
                if not sha or _sha256(src) != sha:
                    raise BuildError(
                        f'sha256 кадра {rel} расходится с figures/{lesson.slug}/manifest.json; '
                        f'пересоберите фигуры: python figures/build.py --lesson {lesson.number} --force',
                        lesson=lesson.id, cell=cell)
                target = dst_dir / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, target)
            item = _bundle_paths(e, base)
            for p in item.get('fixed') or []:  # подпись «зафиксировано при сборке» — repr как в repr виджета
                p['label'] = repr(p.get('value'))                             # (JSON-число 3.0 в JS теряет «.0»)
            # ENV-45: пропорция кадра (ширина/высота светлого файла) — рядом с `files`, той же формы: число
            # у одной пары, список у мульти-фигуры; сам `files` не меняется (формат ENV-95).
            for fr, fr_out in zip(e.get('frames') or [], item.get('frames') or []):
                files = fr.get('files')
                multi = isinstance(files, list)
                aspects = [_figure_aspect(manifest_path.parent / p['light'])
                           for p in (files if multi else [files]) if p and p.get('light')]
                if aspects and (multi or aspects[0] is not None):
                    fr_out['aspect'] = aspects if multi else aspects[0]
        by_cell.setdefault(cell, []).append((e.get('call') or 0, item))
    return {cell: [it[1] for it in sorted(items, key=lambda it: it[0])] for cell, items in by_cell.items()}


# --- ENV-31: статичный дубль кадра по умолчанию interact ---

TWIN_WINDOW = 4  # дубль и его интерактив — не дальше стольких ячеек (пометка указывает на соседнюю карточку)


def _pairs(item):
    """Список пар из одной пары или списка пар (мульти-фигура)."""
    return list(item) if isinstance(item, list) else [item]


def _mark_twin_figures(data, manifest, slug):
    """ENV-31: помечает в данных ячеек статичные фигуры-дубли кадра по умолчанию interact (то же занятие).

    Дубль — пара {light, dark} у ячейки не далее TWIN_WINDOW ячеек от ячейки с показываемой записью `interact`
    (`status == "ok"`), у которой sha256 светлой и тёмной версии (`figures` манифеста) равны sha256 кадра по
    умолчанию (`axis.default_index`) этой записи. Такой паре ставятся `twin_of: <id ячейки interact>` и
    `twin_dir: "above" | "below"` — в чтении она не показывается: интерактивная карточка рядом даёт тот же
    график (render.js), на месте пары — пометка с направлением. Похожие, но не равные байт в байт фигуры
    не помечаются. Возвращает [(id ячейки interact, id ячейки-дубля)].
    """
    cells = data['cells']
    by_id = {c.get('id'): c for c in cells}
    twins = {}  # (id ячейки-дубля, имя светлой версии) → (расстояние, id interact, где интерактив)
    for c in cells:  # ячейки по порядку ноутбука: при равном расстоянии остаётся интерактив выше
        it = c.get('interact')
        if not it or it.get('status') != 'ok':
            continue
        di = (it.get('axis') or {}).get('default_index')
        frames = it.get('frames') or []
        if not isinstance(di, int) or not 0 <= di < len(frames):
            continue
        for sha in _pairs(frames[di].get('sha256')):
            for f in manifest.get('figures') or []:
                static = by_id.get(f.get('cell'))
                dist = abs(static['i'] - c['i']) if static else None
                if not dist or dist > TWIN_WINDOW:
                    continue
                if (f.get('light_sha256') and f.get('dark_sha256')
                        and f['light_sha256'] == sha.get('light') and f['dark_sha256'] == sha.get('dark')):
                    key = (f['cell'], f['light'])
                    if key not in twins or dist < twins[key][0]:
                        twins[key] = (dist, c['id'], 'above' if c['i'] < static['i'] else 'below')
    out = []
    for (cell_id, light), (_, twin_of, where) in twins.items():
        for pair in _pairs(by_id[cell_id].get('figures')):
            if pair.get('light') == f'figures/{slug}/{light}':
                pair['twin_of'] = twin_of
                pair['twin_dir'] = where
                out.append((twin_of, cell_id))
    return sorted(out)


# --- ENV-07: главная страница, чистка паспорта, пустые титулы ---

PASSPORT_TIME = re.compile(r'\*\*Время:\*\*\s*([\d.]+)\s*ч')


def _lesson_hours(readme_text):
    """Часы занятия из паспорта README («**Время:** X ч»); None, если паспорта нет (в README исходника его
    с ENV-60 нет — часы даёт `_plan_hours`, канон PLAN.md)."""
    m = PASSPORT_TIME.search(readme_text)
    return float(m.group(1)) if m else None


# --- ENV-60-fix2: часы занятий source-режима — канон PLAN.md (паспорт README с ENV-60 убран)

ROOT_DIR = Path(__file__).resolve().parent.parent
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
# Ключи — технические id блоков (M1…M7 в PLAN.md); значения — имена без кода.
MODULE_SHORT = {
    'M1': 'Основы вывода',
    'M2': 'Ошибки и мощность',
    'M3': 'Метрики и доверие',
    'M4': 'Последовательные дизайны',
    'M5': 'Единицы рандомизации',
    'M6': 'Байес и бандиты',
    'M7': 'Культура экспериментов',
}


def _parse_blocks(plan_path, reader=False):
    """Модули M1–M7: режим source — раздел «Порядок прохождения» PLAN.md; режим repo (`reader=True`, ENV-56b) —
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
    """Блоки README читки (ENV-56b; README-PR): карта Mermaid (7 subgraph'ов) → блоки M1…M7: тема = подпись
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


def _build_lesson(lesson, nb, env_dst, block_id=None):
    slug = lesson.slug
    try:
        practice_info = practice.analyze_practice(nb)
    except practice.BuildError as e:
        raise BuildError(str(e), lesson=lesson.id, cell=e.cell) from None
    # VIS-09b: манифест фигур/interact читается до данных — колоде нужны фигурные ячейки (в т.ч. кадры interact).
    figures = _load_figures(lesson, nb, env_dst)
    # ENV-21b: предрасчитанные кадры interact — записи манифеста фигур с путями от корня бандла; без
    # манифеста/ключа `interact` данные не меняются (занятие показывается как раньше, ENV-13/14).
    interact = _load_interact(lesson, env_dst)
    data = build_lesson_data(nb, lesson, practice_info, figures=figures, interact=interact)
    if figures:
        for c in data['cells']:
            if c.get('id') in figures:
                recs = figures[c['id']]
                recs = recs if isinstance(recs, list) else [recs]
                # ENV-45: пропорции файлов (ширина/высота) — отдельным ключом ячейки, по порядку figures.
                # VIS-09c круг 2: кегль SVG-фигур (min_font) — тоже отдельным ключом, до c['figures'].
                # Запись фигуры не меняется: набор её ключей закреплён тестами ENV-31.
                c['figure_aspects'] = [r.pop('aspect', None) for r in recs]
                c['figure_min_fonts'] = [r.pop('min_font', None) for r in recs]
                c['figures'] = figures[c['id']]
    if interact:
        for c in data['cells']:
            items = interact.get(c.get('id'))
            if items and c.get('type') == 'code':
                c['interact'] = items[0]
                if len(items) > 1:
                    c['interact_more'] = items[1:]   # несколько interact() в ячейке — рендерится первый вызов
        # ENV-31: статичный график, байт в байт равный кадру по умолчанию interact, — дубль: в чтении скрыт.
        _mark_twin_figures(data, _figures_manifest(lesson) or {}, slug)
    readme_text = lesson.readme.read_text(encoding='utf-8').replace('\r\n', '\n') if lesson.readme.exists() else ''
    hours = getattr(lesson, 'hours', None)      # ENV-56b: режим repo — из export.json (паспорта в снимках нет)
    if hours is None:
        hours = _lesson_hours(readme_text)       # паспорт README (синтетические занятия тестов; в исходнике с ENV-60 его нет)
    if hours is None:
        hours = _plan_hours(lesson)              # ENV-60-fix2: режим source — канон PLAN.md
    if hours is not None:
        _add_subtitles(data, _kind_label(lesson.kind), hours)
    # ENV-13: медиа и ссылки markdown-ячеек. Картинки (и их пары тем) и data/ копируются рядом
    # с ноутбуком; в данных — база путей, пары light/dark (`media`) и ссылки на файлы копии (`links`).
    lesson_dst = env_dst / 'notebooks' / slug
    asset_base = data.get('asset_base', '')
    assets, media = _copy_assets(lesson, nb, lesson_dst, asset_base)
    _copy_data(lesson, lesson_dst)
    links = _lesson_links(lesson, nb, lesson_dst, asset_base)
    for c in data['cells']:
        if media.get(c['i']):
            c['media'] = media[c['i']]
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
        'deck_slides': len(data['deck']['slides']),
        'assets': len(assets),
        'groups': data['groups'],
        'data': {'path': f'data/{slug}.json', 'sha256': _sha256(data_path)},
        'notes': {'path': f'notes/{slug}.json', 'sha256': _sha256(notes_path), 'cells': len(notes)},
        'outputs': _count_outputs(nb),
        'figures': sorted(figures) if figures else [],
        'practice': practice_manifest,
    }


def data_split(nb):
    """Режим разбивки (`auto`|`marked`) без полного анализа — для манифеста."""
    for cell in nb['cells']:
        sw = (cell.get('metadata') or {}).get('slideshow')
        if isinstance(sw, dict) and sw.get('slide_type') == 'slide':
            return 'marked'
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
    for name in ('index.html', 'read.html', 'audience.html', 'presenter.html'):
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
    # ENV-34e-b/ENV-56b: в режиме repo блоки M1–M7 — из «Списка материалов» `lectures/README.md`,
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
