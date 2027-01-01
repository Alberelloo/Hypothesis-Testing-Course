"""Разметка практик и генератор student-версии (handout) — только stdlib.

Загружается `env/build.py` на сборке; CLI — `python env/practice.py student <practice.ipynb> --out <dir>`.
Спека specs/ENV-08.md §A–C. Функции: `analyze_practice(nb)`, `student_notebook(nb)`,
`write_handout(nb, lesson, env_dst)`, `copy_handout_data(lesson, dest)`.

Правила (spec B–C):
- один ключ `metadata.practice` на ячейке: открыватель фазы `{id, title, minutes, kind}`
  (kind ∈ self/warmup/intro/checkpoint/wrapup; у warmup допустим `bank`), неоткрыватель — `{role}`
  (role ∈ task/starter/solution/check/discussion; task — по умолчанию);
- целевое решение точки — ячейки checkpoint-фазы с ролью solution/check/discussion (тег `solution`
  равнозначен); эти роли вне checkpoint — BuildError;
- чтение ключа (`truth*.csv|json`, `truth[`, `TRUE_PARAMS`, `KEY_PATH`) в task/starter — BuildError;
- 90 минут — пара: минуты фаз в аудитории (`warmup`, `intro`, `checkpoint`, `wrapup`) + подфазы точек; `self` —
  материал вне формата (ENV-08 §B, ENV-34 раздел F), в сумме 90 не участвует — только отчётается (`minutes_self`);
- student = teacher без вырезанных ячеек + 2 заготовки на точку (spec C).

Манифест данных (specs/ENV-37.md §E): если в `data/` есть `manifest.json` формата
`practice-data/1`, `read_manifest` его читает, а раздача (`copy_handout_data`) не копирует
файл общего генератора `dgp.path` — то же правило, что для `generate*.py` по имени.
Без манифеста поведение прежнее (обратная совместимость): `read_manifest` → None.
"""
import argparse
import ast
import builtins
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

KINDS = ('self', 'warmup', 'intro', 'checkpoint', 'wrapup')
ROLES = ('task', 'starter', 'solution', 'check', 'discussion')
# Контракт practice-skeleton/3 (ADR 0056): brief → ticket → case × N → submission, без минут.
KINDS_V3 = ('brief', 'ticket', 'case', 'submission')
# Контракт practice-skeleton/4 (ADR 0058): краткий студенческий ноутбук и teacher-only эталон.
KINDS_V4 = ('brief', 'data', 'task', 'criteria', 'case')
STUDENT_KINDS_V4 = ('brief', 'data', 'task', 'criteria')
SOLUTION_FIELD_TITLE = '# Решение'
SOLUTION_FIELD_CELLS = 3
# Роли ячеек /3: решение, проверка и разбор teacher-only; task — открыватель/справочник/заглушка.
ROLES_V3 = ('task', 'starter', 'solution', 'check', 'discussion')

# Манифест данных практики (specs/ENV-37.md §E).
MANIFEST_NAME = 'manifest.json'
SCHEMA_ID = 'practice-data/1'

# Ключ ответа (spec B): truth*.csv|json, truth[, TRUE_PARAMS, KEY_PATH.
KEY_RX = re.compile(r'truth[\w.-]*\.(?:csv|json)|truth\s*\[|TRUE_PARAMS|KEY_PATH')

ID_RX = re.compile(r'^[A-Za-z0-9_-]{1,16}$')

# Подфазы точки (spec B/D): work (минуты точки) → post 2 → explain 3 (teams 1) → review 5.
STAGES = [
    {'id': 'work', 'minutes': None},
    {'id': 'post', 'minutes': 2},
    {'id': 'explain', 'minutes': 3, 'teams': 1},
    {'id': 'review', 'minutes': 5},
]
SUB_MINUTES = {'post': 2, 'explain': 3, 'review': 5}

WARMUP_MINUTES = 10
INTRO_MINUTES = 5
CHECKPOINT_COUNT = 3
CHECKPOINT_MIN = 10
CHECKPOINT_MAX = 15
TOTAL_MINUTES = 90
# Фазы пары: их минуты плюс подфазы точек дают TOTAL_MINUTES; `self` в эту сумму не входит.
IN_CLASS_KINDS = ('warmup', 'intro', 'checkpoint', 'wrapup')


class BuildError(Exception):
    """Ошибка разметки/сборки практики. `lesson` — id занятия, `cell` — индекс ячейки."""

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


def _atx_title(source):
    """Текст первого ATX-заголовка без `#` и крайних пробелов; иначе None."""
    first = source.split('\n', 1)[0]
    m = re.match(r'^ {0,3}#{1,6}\s+(.+?)\s*$', first)
    if not m:
        return None
    return m.group(1).rstrip('#').strip()


def _is_solution_tag(cell):
    return 'solution' in ((cell.get('metadata') or {}).get('tags') or [])


def _eff_role(cell, role):
    """Роль ячейки с учётом тега `solution` (равнозначен роли solution) и умолчания task."""
    if role is not None:
        return role
    if _is_solution_tag(cell):
        return 'solution'
    return 'task'


def _eff_role_v3(cell, role):
    """Роль ячейки /3: тег `solution`/`check`/`discussion` равнозначен роли — при любой роли metadata."""
    tags = (cell.get('metadata') or {}).get('tags') or []
    if 'solution' in tags:
        return 'solution'
    if 'check' in tags:
        return 'check'
    if 'discussion' in tags:
        return 'discussion'
    if role in ('solution', 'check', 'discussion'):
        return role
    return role if role is not None else 'task'


def _is_tool_preamble(cell):
    """Преамбула инструментов: code-ячейка с тегом `tool` — единственное исключение C.1 в /3."""
    tags = (cell.get('metadata') or {}).get('tags') or []
    return cell.get('cell_type') == 'code' and 'tool' in tags


def _minutes_split(phases):
    """`(minutes_in_class, minutes_self)` — минуты открывателей фаз пары и self-фаз.

    90 минут — пара: `minutes_in_class` + подфазы точек (число точек × SUB_MINUTES) = TOTAL_MINUTES.
    `self` — материал вне формата (самостоятельная работа до пары или первая пара 3-часовой практики:
    ENV-08 §B, ENV-34 раздел F): в сумме 90 не участвует, только возвращается отчётом.
    """
    minutes_in_class = sum(ph['meta']['minutes'] for ph in phases if ph['meta']['kind'] in IN_CLASS_KINDS)
    minutes_self = sum(ph['meta']['minutes'] for ph in phases if ph['meta']['kind'] == 'self')
    return minutes_in_class, minutes_self


def analyze_practice(nb):
    """Разметка практики (spec B) → dict или None (practice: null).

    Валидирует закрытые множества, порядок фаз, минуты, ключ, банк. Ошибки — BuildError.
    Возвращает:
      {
        'plan': [{id, title, kind, minutes, cells: [i], tasks: [заголовки]}],
        'stages': [{id, minutes, ...}],
        'total': 90,                    # пара: minutes_in_class + подфазы точек
        'minutes_in_class': 60,         # warmup + intro + checkpoint × 3 + wrapup (минуты открывателей)
        'minutes_self': 0,              # self-фазы — вне формата, в total не входят
        'warmup_bank': '<файл банка>' | None,
        'cell_phase': [str|None] * n,   # фаза каждой ячейки
        'cell_prole': [str|None] * n,   # роль каждой ячейки (None у открывателя)
        'removed': [int],               # индексы вырезаемых ячеек student
      }
    """
    cells = nb['cells']
    # /4 узнаётся по kind, которых нет в /3 (data/task/criteria): brief и case общие для обоих контрактов.
    for cell in cells:
        p = (cell.get('metadata') or {}).get('practice')
        if isinstance(p, dict) and p.get('kind') in STUDENT_KINDS_V4[1:]:
            return _analyze_practice_v4(nb)
    for cell in cells:
        p = (cell.get('metadata') or {}).get('practice')
        if isinstance(p, dict) and p.get('kind') in KINDS_V3:
            return _analyze_practice_v3(nb)
    n = len(cells)
    openers = []      # (index, meta)
    roles = [None] * n

    for i, cell in enumerate(cells):
        md = cell.get('metadata') or {}
        p = md.get('practice')
        if p is None:
            continue
        if not isinstance(p, dict):
            raise BuildError('metadata.practice не словарь', cell=i)
        if 'kind' in p:
            if 'role' in p:
                raise BuildError('открыватель не должен иметь role', cell=i)
            if cell.get('cell_type') != 'markdown':
                raise BuildError('открыватель не markdown', cell=i)
            for k in ('id', 'title', 'minutes', 'kind'):
                if k not in p:
                    raise BuildError(f'открыватель без ключа {k}', cell=i)
            if p['kind'] not in KINDS:
                raise BuildError(f'kind {p["kind"]!r} вне {list(KINDS)}', cell=i)
            if not isinstance(p['minutes'], int) or isinstance(p['minutes'], bool) or p['minutes'] < 1:
                raise BuildError('minutes открывателя не целое ≥ 1', cell=i)
            if not isinstance(p['id'], str) or not ID_RX.match(p['id']):
                raise BuildError(f'id {p["id"]!r} вне {ID_RX.pattern}', cell=i)
            if not isinstance(p['title'], str) or not p['title'].strip():
                raise BuildError('title открывателя пуст', cell=i)
            if 'bank' in p and p['kind'] != 'warmup':
                raise BuildError('bank допустим только у warmup', cell=i)
            openers.append((i, p))
        elif 'role' in p:
            if p['role'] not in ROLES:
                raise BuildError(f'role {p["role"]!r} вне {list(ROLES)}', cell=i)
            roles[i] = p['role']
        else:
            raise BuildError('metadata.practice: нужен kind (открыватель) или role', cell=i)

    if not openers:
        return None
    if openers[0][0] != 0:
        raise BuildError('первая ячейка практики — не открыватель', cell=openers[0][0])

    ids = [m['id'] for _, m in openers]
    if len(set(ids)) != len(ids):
        raise BuildError('id фаз не уникальны', cell=openers[0][0])

    # Фазы — непрерывные отрезки от открывателя до следующего (последняя — до конца).
    bounds = [i for i, _ in openers] + [n]
    phases = []
    for k, (start, meta) in enumerate(openers):
        phases.append({'start': start, 'end': bounds[k + 1], 'meta': meta,
                       'cells': list(range(start, bounds[k + 1]))})

    # Порядок: [self]* → warmup(10) → intro(5) → checkpoint ×3 → wrapup → [self]*.
    kinds = [p['meta']['kind'] for p in phases]
    leading = 0
    while leading < len(kinds) and kinds[leading] == 'self':
        leading += 1
    trailing = 0
    while trailing < len(kinds) and kinds[-1 - trailing] == 'self':
        trailing += 1
    core = kinds[leading:len(kinds) - trailing]
    expected = ['warmup', 'intro'] + ['checkpoint'] * CHECKPOINT_COUNT + ['wrapup']
    if core != expected:
        raise BuildError(f'порядок фаз: {expected} (self — только по краям)', cell=phases[0]['start'])

    # Минуты фаз.
    for ph in phases:
        meta = ph['meta']
        if meta['kind'] == 'warmup' and meta['minutes'] != WARMUP_MINUTES:
            raise BuildError(f'warmup.minutes != {WARMUP_MINUTES}', cell=ph['start'])
        if meta['kind'] == 'intro' and meta['minutes'] != INTRO_MINUTES:
            raise BuildError(f'intro.minutes != {INTRO_MINUTES}', cell=ph['start'])
        if meta['kind'] == 'checkpoint' and not (CHECKPOINT_MIN <= meta['minutes'] <= CHECKPOINT_MAX):
            raise BuildError(f'checkpoint.minutes вне [{CHECKPOINT_MIN}, {CHECKPOINT_MAX}]', cell=ph['start'])

    # Роли и ключ.
    cell_phase = [None] * n
    cell_prole = [None] * n
    for ph in phases:
        meta = ph['meta']
        cell_phase[ph['start']] = meta['id']
        cell_prole[ph['start']] = None  # открыватель роли не имеет
        for i in range(ph['start'] + 1, ph['end']):
            role = _eff_role(cells[i], roles[i])
            cell_phase[i] = meta['id']
            cell_prole[i] = role
            if role in ('solution', 'check', 'discussion') and meta['kind'] != 'checkpoint':
                raise BuildError(f'role {role} вне checkpoint', cell=i)
            if cells[i].get('cell_type') == 'code' and role in ('task', 'starter') \
                    and KEY_RX.search(''.join(cells[i].get('source', []))):
                raise BuildError(f'чтение ключа в {role}-ячейке', cell=i)

    # Вырезаемые ячейки student = checkpoint-ячейки с ролью solution/check/discussion.
    removed = sorted(
        i for ph in phases if ph['meta']['kind'] == 'checkpoint'
        for i in range(ph['start'] + 1, ph['end'])
        if cell_prole[i] in ('solution', 'check', 'discussion')
    )

    # План и заголовки task-markdown.
    plan = []
    for ph in phases:
        meta = ph['meta']
        tasks = []
        for i in range(ph['start'] + 1, ph['end']):
            cell = cells[i]
            if cell.get('cell_type') == 'markdown' and cell_prole[i] == 'task':
                t = _atx_title(''.join(cell.get('source', [])))
                if t:
                    tasks.append(t)
        plan.append({
            'id': meta['id'],
            'title': meta['title'],
            'kind': meta['kind'],
            'minutes': meta['minutes'],
            'cells': ph['cells'],
            'tasks': tasks,
        })

    # Пара = минуты фаз в аудитории + подфазы точек; self-фазы — вне суммы.
    n_check = sum(1 for ph in phases if ph['meta']['kind'] == 'checkpoint')
    sub_total = n_check * sum(SUB_MINUTES.values())
    minutes_in_class, minutes_self = _minutes_split(phases)
    total = minutes_in_class + sub_total
    if total != TOTAL_MINUTES:
        raise BuildError(f'сумма минут в аудитории {total} != {TOTAL_MINUTES} '
                         f'(фазы {minutes_in_class} + подфазы точек {sub_total}; '
                         f'self {minutes_self} вне суммы)', cell=phases[0]['start'])

    warmup_bank = None
    for ph in phases:
        if ph['meta']['kind'] == 'warmup':
            warmup_bank = ph['meta'].get('bank')
            break

    return {
        'plan': plan,
        'stages': STAGES,
        'total': total,
        'minutes_in_class': minutes_in_class,
        'minutes_self': minutes_self,
        'warmup_bank': warmup_bank,
        'cell_phase': cell_phase,
        'cell_prole': cell_prole,
        'removed': removed,
    }


def _analyze_practice_v3(nb):
    """Разметка практики `practice-skeleton/3`: brief → ticket → case × N → submission.

    Минут нет: открыватель — `{id, title, kind}`; `minutes`/`bank` в нём — ошибка. Teacher-only ячейки
    (роль или тег solution/check, роль discussion) живут только внутри `case` и удаляются все без исключения.
    Возвращает plan `[{id, title, kind, cells}]`, карты фаз/ролей и `removed`; без stages/total/minutes.
    """
    cells = nb['cells']
    n = len(cells)
    openers = []
    roles = [None] * n
    for i, cell in enumerate(cells):
        p = (cell.get('metadata') or {}).get('practice')
        if p is None:
            continue
        if not isinstance(p, dict):
            raise BuildError('metadata.practice не словарь', cell=i)
        if 'kind' in p:
            if 'role' in p:
                raise BuildError('открыватель не должен иметь role', cell=i)
            if cell.get('cell_type') != 'markdown':
                raise BuildError('открыватель не markdown', cell=i)
            for k in ('id', 'title', 'kind'):
                if k not in p:
                    raise BuildError(f'открыватель без ключа {k}', cell=i)
            if p['kind'] not in KINDS_V3:
                raise BuildError(f'kind {p["kind"]!r} вне {list(KINDS_V3)}', cell=i)
            for k in ('minutes', 'bank'):
                if k in p:
                    raise BuildError(f'у открывателя /3 поле {k} запрещено', cell=i)
            if not isinstance(p['id'], str) or not ID_RX.match(p['id']):
                raise BuildError(f'id {p["id"]!r} вне {ID_RX.pattern}', cell=i)
            if not isinstance(p['title'], str) or not p['title'].strip():
                raise BuildError('title открывателя пуст', cell=i)
            openers.append((i, p))
        elif 'role' in p:
            if p['role'] not in ROLES_V3:
                raise BuildError(f'role {p["role"]!r} вне {list(ROLES_V3)}', cell=i)
            roles[i] = p['role']
        else:
            raise BuildError('metadata.practice: нужен kind (открыватель) или role', cell=i)

    if not openers:
        raise BuildError('ноутбук без разметки practice')
    if openers[0][0] != 0:
        raise BuildError('первая ячейка практики — не открыватель', cell=openers[0][0])
    ids = [m['id'] for _, m in openers]
    if len(set(ids)) != len(ids):
        raise BuildError('id фаз не уникальны', cell=openers[0][0])

    bounds = [i for i, _ in openers] + [n]
    phases = []
    for k, (start, meta) in enumerate(openers):
        phases.append({'start': start, 'end': bounds[k + 1], 'meta': meta,
                       'cells': list(range(start, bounds[k + 1]))})
    kinds = [ph['meta']['kind'] for ph in phases]
    if len(kinds) < 4 or kinds[0] != 'brief' or kinds[1] != 'ticket' or kinds[-1] != 'submission':
        raise BuildError('порядок /3: brief → ticket → case × N → submission', cell=phases[0]['start'])
    middle = kinds[2:-1]
    if not middle or any(k != 'case' for k in middle):
        raise BuildError('порядок /3: после ticket — только case (≥ 1), затем submission', cell=phases[1]['start'])
    if kinds.count('brief') != 1 or kinds.count('ticket') != 1 or kinds.count('submission') != 1:
        raise BuildError('в /3 ровно один brief, один ticket и один submission', cell=phases[0]['start'])

    cell_phase = [None] * n
    cell_prole = [None] * n
    for ph in phases:
        meta = ph['meta']
        cell_phase[ph['start']] = meta['id']
        cell_prole[ph['start']] = None
        for i in range(ph['start'] + 1, ph['end']):
            role = _eff_role_v3(cells[i], roles[i])
            cell_phase[i] = meta['id']
            cell_prole[i] = role
            if role in ('solution', 'check', 'discussion') and meta['kind'] != 'case':
                raise BuildError(f'role {role} в /3 допустима только внутри case', cell=i)
            if cells[i].get('cell_type') == 'code' and role in ('task', 'starter') \
                    and KEY_RX.search(''.join(cells[i].get('source', []))):
                raise BuildError(f'чтение ключа в {role}-ячейке', cell=i)

    removed = sorted(
        i for ph in phases for i in range(ph['start'] + 1, ph['end'])
        if cell_prole[i] in ('solution', 'check', 'discussion')
    )
    plan = [{'id': ph['meta']['id'], 'title': ph['meta']['title'], 'kind': ph['meta']['kind'],
             'cells': ph['cells']} for ph in phases]
    return {'schema': 'practice-skeleton/3', 'plan': plan, 'cell_phase': cell_phase,
            'cell_prole': cell_prole, 'removed': removed}


_V4_TEACHER_ROLES = ('solution', 'check', 'discussion', 'method', 'tool')


def _eff_role_v4(cell, role):
    """Роль ячейки /4: тег solution/check/discussion равнозначен роли, method/tool — как объявлены."""
    return _eff_role_v3(cell, role)


def _is_solution_field(cell):
    """Ячейка поля решения /4: metadata.practice.field == 'solution' (заголовок и пустые code-ячейки)."""
    p = (cell.get('metadata') or {}).get('practice')
    return isinstance(p, dict) and p.get('field') == 'solution'


def _analyze_practice_v4(nb):
    """Разметка practice-skeleton/4 (ADR 0058): четыре общих открывателя, остальное — teacher-only.

    Ячейки 0–3 — markdown-открыватели brief → data → task → criteria (kind без role, без minutes/bank).
    После них: teacher-only (kind=case, role/tag solution/check/discussion, role method/tool) — `removed`;
    поле решения студента (`field == 'solution'`) и произвольные студенческие ячейки остаются.
    Возвращает plan открывателей, карты фаз/ролей и removed; без total/stages.
    """
    cells = nb['cells']
    n = len(cells)
    if n < 4:
        raise BuildError('в /4 меньше четырёх открывателей: нужны brief → data → task → criteria', cell=0)
    plan = []
    cell_phase = [None] * n
    cell_prole = [None] * n
    ids = set()
    current = None
    for i, expected in enumerate(STUDENT_KINDS_V4):
        cell = cells[i]
        p = (cell.get('metadata') or {}).get('practice')
        if not isinstance(p, dict) or 'kind' not in p:
            raise BuildError(f'порядок /4: ячейка {i} — не открыватель {expected}', cell=i)
        if 'role' in p:
            raise BuildError('открыватель не должен иметь role', cell=i)
        if cell.get('cell_type') != 'markdown':
            raise BuildError('открыватель не markdown', cell=i)
        if p.get('kind') != expected:
            raise BuildError(f'порядок /4: ячейка {i} — kind {p.get("kind")!r}, ожидается {expected!r}', cell=i)
        for k in ('id', 'title'):
            if k not in p:
                raise BuildError(f'открыватель без ключа {k}', cell=i)
        for k in ('minutes', 'bank'):
            if k in p:
                raise BuildError(f'у открывателя /4 поле {k} запрещено', cell=i)
        if not isinstance(p['id'], str) or not ID_RX.match(p['id']):
            raise BuildError(f'id {p["id"]!r} вне {ID_RX.pattern}', cell=i)
        if p['id'] in ids:
            raise BuildError('id открывателей не уникальны', cell=i)
        ids.add(p['id'])
        if not isinstance(p['title'], str) or not p['title'].strip():
            raise BuildError('title открывателя пуст', cell=i)
        if KEY_RX.search(''.join(cell.get('source', []))):
            raise BuildError(f'чтение ключа в открывателе {expected}', cell=i)
        plan.append({'id': p['id'], 'title': p['title'], 'kind': expected, 'cells': [i]})
        cell_phase[i] = p['id']
        current = p['id']
    removed = []
    for i in range(4, n):
        cell = cells[i]
        p = (cell.get('metadata') or {}).get('practice')
        if p is not None and not isinstance(p, dict):
            raise BuildError('metadata.practice не словарь', cell=i)
        if isinstance(p, dict) and 'kind' in p:
            if p.get('kind') == 'tools-doc':
                # P1-09 §4.7.5 F-1: teacher-only markdown-копия кода функций перед преамбулой
                # (kind=tools-doc, role=tool, id=T-code). Студенту не публикуется — в removed.
                if p.get('role') != 'tool':
                    raise BuildError(f'tools-doc должен иметь role tool, а не {p.get("role")!r}', cell=i)
                if cell.get('cell_type') != 'markdown':
                    raise BuildError('tools-doc не markdown', cell=i)
                cell_phase[i] = current or 'student'
                cell_prole[i] = 'tool'
                removed.append(i)
                continue
            if p.get('kind') != 'case':
                raise BuildError(f'порядок /4: после открывателей допустим только case, а не {p.get("kind")!r}', cell=i)
            if 'role' in p:
                raise BuildError('открыватель не должен иметь role', cell=i)
            if cell.get('cell_type') != 'markdown':
                raise BuildError('открыватель не markdown', cell=i)
            for k in ('id', 'title'):
                if k not in p:
                    raise BuildError(f'открыватель без ключа {k}', cell=i)
            for k in ('minutes', 'bank'):
                if k in p:
                    raise BuildError(f'у открывателя /4 поле {k} запрещено', cell=i)
            if not isinstance(p['id'], str) or not ID_RX.match(p['id']):
                raise BuildError(f'id {p["id"]!r} вне {ID_RX.pattern}', cell=i)
            if p['id'] in ids:
                raise BuildError('id открывателей не уникальны', cell=i)
            ids.add(p['id'])
            if not isinstance(p['title'], str) or not p['title'].strip():
                raise BuildError('title открывателя пуст', cell=i)
            plan.append({'id': p['id'], 'title': p['title'], 'kind': 'case', 'cells': [i]})
            cell_phase[i] = p['id']
            current = p['id']
            removed.append(i)
            continue
        role = _eff_role_v4(cell, p.get('role') if isinstance(p, dict) else None)
        # P1-07 §3: эталон шага режется на части `# %%`; `metadata.practice.part = k` — номер части (>= 1)
        # и только у solution-ячейки. Проверка (role check) в /4 допустима, но не обязательна.
        part = p.get('part') if isinstance(p, dict) else None
        if part is not None:
            if role != 'solution':
                raise BuildError(f'metadata.practice.part только у solution-ячейки, а роль {role!r}', cell=i)
            if not isinstance(part, int) or isinstance(part, bool) or part < 1:
                raise BuildError(f'metadata.practice.part {part!r} — целое >= 1 (номер части эталона)', cell=i)
        cell_phase[i] = current or 'student'
        cell_prole[i] = role
        if role in _V4_TEACHER_ROLES:
            removed.append(i)
            continue
        # студенческое поле решения и собственные ячейки студента остаются
        if cell.get('cell_type') == 'code' and role in ('task', 'starter') \
                and KEY_RX.search(''.join(cell.get('source', []))):
            raise BuildError(f'чтение ключа в {role}-ячейке', cell=i)
    return {'schema': 'practice-skeleton/4', 'plan': plan, 'cell_phase': cell_phase,
            'cell_prole': cell_prole, 'removed': sorted(removed)}


def _inserted_cells(k):
    """Две ячейки-заготовки для точки k (spec C.2): code `work-<K>` и markdown `answer-<K>`."""
    work = {
        'cell_type': 'code',
        'execution_count': None,
        'metadata': {'practice': {'inserted': k}},
        'outputs': [],
        'source': [
            f'# РАБОТА ГРУППЫ · {k}\n',
            '# Код для доски: график или таблица. Сохраните вывод как PNG/SVG или скопируйте текст.\n',
        ],
        'id': f'work-{k}',
    }
    answer = {
        'cell_type': 'markdown',
        'metadata': {'practice': {'inserted': k}},
        'source': [
            f'## Ответ группы · {k}\n',
            '\n',
            f'<!-- GROUP_ANSWER:{k} -->\n',
            '\n',
            '**Решение → основание → условия → следующий шаг** (≤ 10 строк).\n',
        ],
        'id': f'answer-{k}',
    }
    return work, answer


def _inserted_cells_v3(step_id, title):
    """Две ячейки-заглушки шага /3: пустой код и «Ваш ответ» (спека P1-01 §4.4)."""
    work = {
        'cell_type': 'code',
        'execution_count': None,
        'metadata': {'practice': {'id': step_id, 'role': 'task'}, 'tags': ['placeholder']},
        'outputs': [],
        'source': [f'# Шаг {step_id} · {title} — ваш код\n'],
        'id': f'stub-{step_id}-code',
    }
    answer = {
        'cell_type': 'markdown',
        'metadata': {'practice': {'id': step_id, 'role': 'task'}, 'tags': ['placeholder']},
        'source': [
            f'## Ваш ответ · {step_id}\n',
            '\n',
            'Решение → основание → условия → следующий шаг. Заполните до сдачи: голосовая защита '
            'опирается на этот текст.\n',
        ],
        'id': f'stub-{step_id}-answer',
    }
    return work, answer


def student_notebook(nb, key_dir=None):
    """Чистая функция: teacher-ноутбук → (student, report) (spec C).

    Удаляет solution/check/discussion внутри checkpoint, вставляет по 2 заготовки на точку;
    остальные ячейки — поэлементно равны teacher (source/outputs/metadata/id/порядок),
    nb.metadata/nbformat/nbformat_minor равны. report — множество вырезанных и вставленные id.
    Перед вставкой прогоняет детекторы C.1/C.2 (нарушение → BuildError); `key_dir` — папка
    `data/` занятия для чисел ключа S1.
    """
    analysis = analyze_practice(nb)
    if analysis is None:
        raise BuildError('ноутбук без разметки practice')
    check_student(nb, analysis, key_dir)
    cells = nb['cells']
    removed = set(analysis['removed'])

    if analysis.get('schema') == 'practice-skeleton/3':
        student_cells = []
        report = {'schema': 'practice-skeleton/3', 'removed': list(analysis['removed']), 'inserted': []}
        for ph in analysis['plan']:
            for i in ph['cells']:
                if i in removed:
                    continue
                student_cells.append(json.loads(json.dumps(cells[i])))
                if i == ph['cells'][0] and ph['kind'] == 'case':
                    work, answer = _inserted_cells_v3(ph['id'], ph['title'])
                    student_cells.extend([work, answer])
                    report['inserted'].extend([work['id'], answer['id']])
        student = {
            'cells': student_cells,
            'metadata': json.loads(json.dumps(nb.get('metadata', {}))),
            'nbformat': nb.get('nbformat'),
            'nbformat_minor': nb.get('nbformat_minor'),
        }
        return student, report

    if analysis.get('schema') == 'practice-skeleton/4':
        student_cells = []
        report = {'schema': 'practice-skeleton/4', 'removed': list(analysis['removed']), 'inserted': []}
        for i, cell in enumerate(cells):
            if i not in removed:
                student_cells.append(json.loads(json.dumps(cell)))
        title = {
            'cell_type': 'markdown',
            'metadata': {'practice': {'role': 'task', 'field': 'solution'}, 'tags': ['placeholder']},
            'source': SOLUTION_FIELD_TITLE + '\n',
            'id': 'stub-solution-title',
        }
        student_cells.append(title)
        report['inserted'].append(title['id'])
        for k in range(1, SOLUTION_FIELD_CELLS + 1):
            stub = {
                'cell_type': 'code',
                'execution_count': None,
                'metadata': {'practice': {'role': 'task', 'field': 'solution'}, 'tags': ['placeholder']},
                'outputs': [],
                'source': '',
                'id': f'stub-solution-{k}',
            }
            student_cells.append(stub)
            report['inserted'].append(stub['id'])
        student = {
            'cells': student_cells,
            'metadata': json.loads(json.dumps(nb.get('metadata', {}))),
            'nbformat': nb.get('nbformat'),
            'nbformat_minor': nb.get('nbformat_minor'),
        }
        return student, report

    student_cells = []
    report = {'removed': list(analysis['removed']), 'inserted': [], 'by_point': {}}
    for ph in analysis['plan']:
        for i in ph['cells']:
            if i not in removed:
                student_cells.append(json.loads(json.dumps(cells[i])))
        if ph['kind'] == 'checkpoint':
            work, answer = _inserted_cells(ph['id'])
            student_cells.append(work)
            student_cells.append(answer)
            report['inserted'].extend([work['id'], answer['id']])
            report['by_point'][ph['id']] = {
                'removed': [i for i in ph['cells'] if i in removed],
                'inserted': [work['id'], answer['id']],
            }

    student = {
        'cells': student_cells,
        'metadata': json.loads(json.dumps(nb.get('metadata', {}))),
        'nbformat': nb.get('nbformat'),
        'nbformat_minor': nb.get('nbformat_minor'),
    }
    return student, report


def _copy_handout_data_src(src, dest, exclude=()):
    """Копия data/** → dest без `truth*`, `generate*.py`, `__pycache__`, `*.pyc`, `exclude`; rel-пути."""
    if not src.is_dir():
        return []
    excluded = {Path(p).as_posix() for p in exclude}
    files = []
    for f in sorted(src.rglob('*')):
        if not f.is_file():
            continue
        if f.name.endswith('.pyc') or '__pycache__' in f.parts:
            continue
        if f.name.startswith('truth') or (f.name.startswith('generate') and f.name.endswith('.py')):
            continue
        rel = f.relative_to(src)
        if rel.as_posix() in excluded:
            continue
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, target)
        files.append(rel.as_posix())
    return files


def read_manifest(data_dir):
    """Манифест `data/manifest.json` формата `practice-data/1` (specs/ENV-37.md §E) или None.

    None — манифеста нет (старое поведение, обратная совместимость). Манифест не того
    формата или без `data_seed` — BuildError: данные практики объявлены не по схеме.
    """
    path = Path(data_dir) / MANIFEST_NAME
    if not path.is_file():
        return None
    try:
        manifest = json.loads(path.read_text(encoding='utf-8'))
    except ValueError as exc:
        raise BuildError(f'{MANIFEST_NAME}: не JSON ({exc})')
    if not isinstance(manifest, dict):
        raise BuildError(f'{MANIFEST_NAME}: не словарь')
    if manifest.get('schema') != SCHEMA_ID:
        raise BuildError(f'{MANIFEST_NAME}: schema {manifest.get("schema")!r} != {SCHEMA_ID!r}')
    seed = manifest.get('data_seed')
    if not isinstance(seed, int) or isinstance(seed, bool) or seed < 0:
        raise BuildError(f'{MANIFEST_NAME}: data_seed {seed!r} не целое >= 0')
    return manifest


def _manifest_excludes(manifest):
    """Файлы `data/`, которые не копируются в раздачу по манифесту (§E).

    Общий генератор `dgp.path` (когда появится, ENV-34b) и сам `manifest.json`: в нём сид данных
    и sha256 таблиц, то есть ключ воспроизведения сценария. `truth*` и `generate*.py` режет
    `_copy_handout_data_src` по имени — манифест для этого правила не нужен.
    """
    excludes = [MANIFEST_NAME]
    if not manifest:
        return excludes
    dgp = manifest.get('dgp')
    if isinstance(dgp, dict) and isinstance(dgp.get('path'), str) and dgp['path']:
        excludes.append(dgp['path'])
    return excludes


def copy_handout_data(lesson, dest):
    """Копия `data/` занятия → handout/<slug>/data/ (без ключа и генератора), файлы байт-в-байт."""
    src = lesson.folder / 'data'
    return _copy_handout_data_src(src, dest, exclude=_manifest_excludes(read_manifest(src)))


# ---------------------------------------------------------------- C.1: эталон и признаки ответа

_URL_RE = re.compile(r'https?://\S+')
_DIGIT_GROUP_RE = re.compile(r'(?<=\d)[ \u00a0](?=\d{3}(?!\d))')
_NUM_TOKEN_RE = re.compile(r'[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?')
_ANSWER_SUMMARY_RE = re.compile(r'<details>\s*<summary>\s*(Ответ|Решение|Разбор|Эталон)')
_CHECK_LINE_RE = re.compile(r'^\s*#\s*Проверка\b')


def _normalize(text):
    """C.1: убрать URL, `−` → `-`, NBSP → пробел, групповые пробелы между цифрами."""
    text = _URL_RE.sub(' ', text)
    text = text.replace('\u2212', '-')
    text = text.replace('\u00a0', ' ')
    text = _DIGIT_GROUP_RE.sub('', text)
    return text


def _parse_number(tok):
    """(value, unit, sig) числового токена: unit — цена последнего разряда, sig — значащие цифры."""
    m = re.fullmatch(r'([+-]?)(\d+)(?:\.(\d+))?(?:[eE]([+-]?\d+))?', tok)
    intpart, frac, exp = m.group(2), m.group(3), m.group(4)
    value = float(tok)
    exp = int(exp) if exp else 0
    digits_after = len(frac) if frac else 0
    unit = 10.0 ** (-digits_after + exp)
    digits = intpart + (frac or '')
    sig = len(digits.lstrip('0'))
    return value, unit, sig


def _iter_numbers(text):
    """Числовые токены `text` (C.1): слева не буква/цифра/`_`/`.`/`-`, справа не буква/цифра/`_`.

    Точка справа — конец фразы, а не часть числа, если за ней нет цифры: `p = 0.4836.` и `69.0.` — числа,
    `1.2.3` и `3.12.3` (версии) — нет. Знаки `; , ) ] ? !` справа числу не мешают.
    """
    out = []
    for m in _NUM_TOKEN_RE.finditer(text):
        tok = m.group(0)
        s, e = m.start(), m.end()
        left = text[s - 1] if s > 0 else ''
        right = text[e] if e < len(text) else ''
        if left and (left.isalnum() or left in '_.-'):
            continue
        if right and (right.isalnum() or right == '_' or (right == '.' and e + 1 < len(text) and text[e + 1].isdigit())):
            continue
        out.append((tok, *_parse_number(tok)))
    return out


def _scales(e):
    scales = [1.0]
    if abs(e) <= 1:
        scales.append(100.0)
    if abs(e) >= 1:
        scales.append(0.01)
    return scales


def _approx(value, unit, e):
    """`value ≈ e` при масштабах C.1 (m=1 всегда; 100/0.01 по условию на |e| и |e·m|)."""
    for m in _scales(e):
        if m != 1 and not (abs(e * m) > 0.5 * unit):
            continue
        if abs(value - e * m) <= 0.5 * unit:
            return True
    return False


def _informative(x, sig, is_code_source):
    """C.1: `x` информативно (иначе числом-ответом не считается)."""
    if sig >= 3:
        return True
    if sig >= 2 and abs(x) >= 10:
        return True
    if not is_code_source and 0 < abs(x) < 0.01:
        return True
    return False


def _cell_output_text(cell):
    """Текст выводов ячейки (C.1): stream.text, text/* у execute_result/display_data, ename:evalue."""
    parts = []
    for o in cell.get('outputs', []):
        if not isinstance(o, dict):
            continue
        ot = o.get('output_type')
        if ot == 'stream':
            t = o.get('text')
            if isinstance(t, list):
                parts.append(''.join(str(x) for x in t))
            elif isinstance(t, str):
                parts.append(t)
        elif ot in ('execute_result', 'display_data'):
            data = o.get('data') or {}
            for mime in ('text/plain', 'text/html', 'text/markdown'):
                if mime in data:
                    val = data[mime]
                    parts.append(''.join(val) if isinstance(val, list) else str(val))
        elif ot == 'error':
            parts.append(f"{o.get('ename')}: {o.get('evalue')}")
    return '\n'.join(parts)


def key_numbers(data_dir):
    """S1: все числа файлов `data/truth*.{csv,json}` (C.1)."""
    data_dir = Path(data_dir)
    if not data_dir.is_dir():
        return []
    vals = []
    for p in sorted(data_dir.glob('truth*')):
        if p.suffix.lower() not in ('.csv', '.json'):
            continue
        text = p.read_text(encoding='utf-8')
        vals.extend(v for _, v, _, _ in _iter_numbers(_normalize(text)))
    return vals


def _phase_maps(analysis):
    kind, opener = {}, {}
    for ph in analysis['plan']:
        opener[ph['cells'][0]] = ph['kind']
        for i in ph['cells']:
            kind[i] = ph['kind']
    return kind, opener


def _answer_marker(cell):
    if cell.get('cell_type') == 'markdown':
        m = _ANSWER_SUMMARY_RE.search(''.join(cell.get('source', [])))
        return f'<details> с <summary>{m.group(1)}' if m else None
    if cell.get('cell_type') == 'code':
        for line in ''.join(cell.get('source', [])).split('\n'):
            if _CHECK_LINE_RE.match(line):
                return line.strip()
    return None


def _check_leaks(nb, analysis, key_dir=None):
    """C.1: нарушение → BuildError (файл, ячейка, число/признак). Пусто → None."""
    if analysis.get('schema') in ('practice-skeleton/3', 'practice-skeleton/4'):
        return _check_leaks_v3(nb, analysis, key_dir)
    cells = nb['cells']
    removed = set(analysis['removed'])
    s1 = key_numbers(key_dir) if key_dir else []
    s2 = []
    for i in removed:
        cell = cells[i]
        if cell.get('cell_type') == 'markdown':
            text = ''.join(cell.get('source', []))
            s2.extend(v for _, v, _, _ in _iter_numbers(_normalize(text)))
        else:
            s2.extend(v for _, v, _, _ in _iter_numbers(_normalize(_cell_output_text(cell))))
    E = list(s1) + s2

    kind, opener = _phase_maps(analysis)
    G = []  # (value, unit, from_cell, is_output)
    for i, cell in enumerate(cells):
        k = kind.get(i)
        if k is None or k == 'self':
            continue
        role = analysis['cell_prole'][i]
        if i in opener and k in ('warmup', 'intro', 'checkpoint'):
            for _, v, u, _ in _iter_numbers(_normalize(''.join(cell.get('source', [])))):
                G.append((v, u, i, False))
        elif role in ('task', 'starter') and k != 'wrapup':
            for _, v, u, _ in _iter_numbers(_normalize(''.join(cell.get('source', [])))):
                G.append((v, u, i, False))
            if k != 'checkpoint':
                for _, v, u, _ in _iter_numbers(_normalize(_cell_output_text(cell))):
                    G.append((v, u, i, True))

    for i, cell in enumerate(cells):
        k = kind.get(i)
        if k is None or k == 'self' or i in removed:
            continue
        cid = cell.get('id') or f'index {i}'
        marker = _answer_marker(cell)
        if marker:
            raise BuildError(f'признак ответа в student: {cid}: {marker}', cell=i)
        G_c = [(v, u) for (v, u, fc, out) in G if not (fc == i and not out)]
        if cell.get('cell_type') == 'code':
            for tok, x, unit, sig in _iter_numbers(_normalize(''.join(cell.get('source', [])))):
                if _informative(x, sig, is_code_source=True):
                    _raise_leak(cid, i, tok, x, unit, E, G_c)
            for tok, x, unit, sig in _iter_numbers(_normalize(_cell_output_text(cell))):
                if _informative(x, sig, is_code_source=False):
                    _raise_leak(cid, i, tok, x, unit, E, G_c)
        else:
            for tok, x, unit, sig in _iter_numbers(_normalize(''.join(cell.get('source', [])))):
                if _informative(x, sig, is_code_source=False):
                    _raise_leak(cid, i, tok, x, unit, E, G_c)


def _raise_leak(cid, i, tok, x, unit, E, G_c):
    for e in E:
        if _approx(x, unit, e) and not any(u <= unit * (1 + 1e-9) and _approx(v, u, e) for v, u in G_c):
            raise BuildError(f'утечка эталона: {cid}: число {tok} совпадает с эталоном {e:g}', cell=i)


def _check_leaks_v3(nb, analysis, key_dir=None):
    """C.1 для /3: G — числа открывателей и справочных (task) ячеек; удалено всё teacher-only, без исключений."""
    cells = nb['cells']
    removed = set(analysis['removed'])
    s1 = key_numbers(key_dir) if key_dir else []
    s2 = []
    for i in removed:
        cell = cells[i]
        if cell.get('cell_type') == 'markdown':
            text = ''.join(cell.get('source', []))
            s2.extend(v for _, v, _, _ in _iter_numbers(_normalize(text)))
        else:
            s2.extend(v for _, v, _, _ in _iter_numbers(_normalize(_cell_output_text(cell))))
    E = list(s1) + s2

    G = []
    for i, cell in enumerate(cells):
        if analysis['cell_phase'][i] is None or i in removed:
            continue
        role = analysis['cell_prole'][i]
        # G — открыватели и справочные task/starter-ячейки; пропускается только преамбула инструментов.
        if role is None or (role in ('task', 'starter') and not _is_tool_preamble(cell)):
            for _, v, u, _ in _iter_numbers(_normalize(''.join(cell.get('source', [])))):
                G.append((v, u, i, False))
            for _, v, u, _ in _iter_numbers(_normalize(_cell_output_text(cell))):
                G.append((v, u, i, True))

    for i, cell in enumerate(cells):
        if analysis['cell_phase'][i] is None or i in removed:
            continue
        if _is_tool_preamble(cell):
            continue          # только преамбула инструментов: её код и числа студент получает как есть
        cid = cell.get('id') or f'index {i}'
        marker = _answer_marker(cell)
        if marker:
            raise BuildError(f'признак ответа в student: {cid}: {marker}', cell=i)
        G_c = [(v, u) for (v, u, fc, out) in G if not (fc == i and not out)]
        if cell.get('cell_type') == 'code':
            for tok, x, unit, sig in _iter_numbers(_normalize(''.join(cell.get('source', [])))):
                if _informative(x, sig, is_code_source=True):
                    _raise_leak(cid, i, tok, x, unit, E, G_c)
            for tok, x, unit, sig in _iter_numbers(_normalize(_cell_output_text(cell))):
                if _informative(x, sig, is_code_source=False):
                    _raise_leak(cid, i, tok, x, unit, E, G_c)
        else:
            for tok, x, unit, sig in _iter_numbers(_normalize(''.join(cell.get('source', [])))):
                if _informative(x, sig, is_code_source=False):
                    _raise_leak(cid, i, tok, x, unit, E, G_c)


# ---------------------------------------------------------------- C.2: статические зависимости

_BUILTINS = set(dir(builtins))


def _parse_code(source):
    try:
        return ast.parse(source)
    except SyntaxError:
        return None


def _name_binding_targets(target, names):
    if isinstance(target, ast.Name):
        names.add(target.id)
    elif isinstance(target, (ast.Tuple, ast.List)):
        for elt in target.elts:
            _name_binding_targets(elt, names)
    elif isinstance(target, ast.Starred):
        _name_binding_targets(target.value, names)


def _expr_bindings(node, names):
    if isinstance(node, ast.NamedExpr):
        _name_binding_targets(node.target, names)
        _expr_bindings(node.value, names)
    else:
        for child in ast.iter_child_nodes(node):
            _expr_bindings(child, names)


def _match_pattern_bindings(pattern, names):
    if isinstance(pattern, ast.MatchAs):
        if pattern.name:
            names.add(pattern.name)
        if pattern.pattern:
            _match_pattern_bindings(pattern.pattern, names)
    elif isinstance(pattern, ast.MatchStar):
        if pattern.name:
            names.add(pattern.name)
    elif isinstance(pattern, ast.MatchMapping):
        for p in pattern.patterns:
            _match_pattern_bindings(p, names)
        if pattern.rest:
            names.add(pattern.rest)
    elif isinstance(pattern, ast.MatchClass):
        for p in pattern.patterns:
            _match_pattern_bindings(p, names)
    elif isinstance(pattern, ast.MatchOr):
        for p in pattern.patterns:
            _match_pattern_bindings(p, names)


def _stmt_bindings(node, names):
    """Связывания одного statement на уровне модуля (не заходит в тела def/class)."""
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        names.add(node.name)
        return
    if isinstance(node, ast.Import):
        for a in node.names:
            names.add((a.asname or a.name).split('.')[0])
        return
    if isinstance(node, ast.ImportFrom):
        for a in node.names:
            if a.name != '*':
                names.add(a.asname or a.name)
        return
    if isinstance(node, ast.Assign):
        for t in node.targets:
            _name_binding_targets(t, names)
        return
    if isinstance(node, ast.AnnAssign):
        _name_binding_targets(node.target, names)
        return
    if isinstance(node, ast.AugAssign):
        _name_binding_targets(node.target, names)
        return
    if isinstance(node, ast.NamedExpr):
        _name_binding_targets(node.target, names)
        return
    if isinstance(node, (ast.For, ast.AsyncFor)):
        _name_binding_targets(node.target, names)
        for s in node.body + node.orelse:
            _stmt_bindings(s, names)
        return
    if isinstance(node, (ast.With, ast.AsyncWith)):
        for item in node.items:
            if item.optional_vars:
                _name_binding_targets(item.optional_vars, names)
        for s in node.body:
            _stmt_bindings(s, names)
        return
    if isinstance(node, ast.If):
        for s in node.body + node.orelse:
            _stmt_bindings(s, names)
        return
    if isinstance(node, ast.While):
        for s in node.body + node.orelse:
            _stmt_bindings(s, names)
        return
    if isinstance(node, ast.Try):
        for s in node.body + node.orelse + node.finalbody:
            _stmt_bindings(s, names)
        for h in node.handlers:
            if h.name:
                names.add(h.name)
            for s in h.body:
                _stmt_bindings(s, names)
        return
    if isinstance(node, ast.Match):
        for case in node.cases:
            _match_pattern_bindings(case.pattern, names)
            for s in case.body:
                _stmt_bindings(s, names)
        return
    if isinstance(node, ast.Expr):
        _expr_bindings(node.value, names)


def _module_bindings(tree):
    names = set()
    for stmt in tree.body:
        _stmt_bindings(stmt, names)
    return names


def _arg_names(args):
    names = set()
    for a in [*args.posonlyargs, *args.args, *args.kwonlyargs]:
        names.add(a.arg)
    if args.vararg:
        names.add(args.vararg.arg)
    if args.kwarg:
        names.add(args.kwarg.arg)
    return names


def _args_loads(args, loads):
    for a in [*args.posonlyargs, *args.args, *args.kwonlyargs]:
        if a.annotation:
            _module_loads_walk(a.annotation, loads)
    if args.vararg and args.vararg.annotation:
        _module_loads_walk(args.vararg.annotation, loads)
    if args.kwarg and args.kwarg.annotation:
        _module_loads_walk(args.kwarg.annotation, loads)
    for d in args.defaults:
        _module_loads_walk(d, loads)
    for d in args.kw_defaults:
        if d:
            _module_loads_walk(d, loads)


def _module_loads_walk(node, loads):
    """Load-имена модульного уровня в statement (не заходит в тела def/class/lambda)."""
    if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
        loads.append(node.id)
        return
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        for d in node.decorator_list:
            _module_loads_walk(d, loads)
        _args_loads(node.args, loads)
        if node.returns:
            _module_loads_walk(node.returns, loads)
        return
    if isinstance(node, ast.Lambda):
        _args_loads(node.args, loads)
        return
    if isinstance(node, ast.ClassDef):
        for d in node.decorator_list:
            _module_loads_walk(d, loads)
        for b in node.bases:
            _module_loads_walk(b, loads)
        for kw in node.keywords:
            _module_loads_walk(kw.value, loads)
        return
    for child in ast.iter_child_nodes(node):
        _module_loads_walk(child, loads)


def _declared(body, kind):
    names = set()
    cls = ast.Global if kind == 'global' else ast.Nonlocal
    for stmt in body:
        if isinstance(stmt, cls):
            names.update(stmt.names)
    return names


def _func_scope_walk(node, params, locals_, globals_, nonlocals_, free):
    if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
        n = node.id
        if n not in params and n not in locals_ and n not in globals_ and n not in nonlocals_:
            free.append(n)
        return
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        for d in node.decorator_list:
            _func_scope_walk(d, params, locals_, globals_, nonlocals_, free)
        for a in [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]:
            if a.annotation:
                _func_scope_walk(a.annotation, params, locals_, globals_, nonlocals_, free)
        if node.args.vararg and node.args.vararg.annotation:
            _func_scope_walk(node.args.vararg.annotation, params, locals_, globals_, nonlocals_, free)
        if node.args.kwarg and node.args.kwarg.annotation:
            _func_scope_walk(node.args.kwarg.annotation, params, locals_, globals_, nonlocals_, free)
        for d in node.args.defaults:
            _func_scope_walk(d, params, locals_, globals_, nonlocals_, free)
        for d in node.args.kw_defaults:
            if d:
                _func_scope_walk(d, params, locals_, globals_, nonlocals_, free)
        if node.returns:
            _func_scope_walk(node.returns, params, locals_, globals_, nonlocals_, free)
        free.extend(_function_free_loads(node))
        return
    if isinstance(node, ast.Lambda):
        for a in [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]:
            if a.annotation:
                _func_scope_walk(a.annotation, params, locals_, globals_, nonlocals_, free)
        for d in node.args.defaults:
            _func_scope_walk(d, params, locals_, globals_, nonlocals_, free)
        free.extend(_lambda_free_loads(node))
        return
    if isinstance(node, ast.ClassDef):
        for d in node.decorator_list:
            _func_scope_walk(d, params, locals_, globals_, nonlocals_, free)
        for b in node.bases:
            _func_scope_walk(b, params, locals_, globals_, nonlocals_, free)
        for kw in node.keywords:
            _func_scope_walk(kw.value, params, locals_, globals_, nonlocals_, free)
        _class_body_loads(node.body, free)
        return
    for child in ast.iter_child_nodes(node):
        _func_scope_walk(child, params, locals_, globals_, nonlocals_, free)


def _function_free_loads(fn):
    params = _arg_names(fn.args)
    body = fn.body
    locals_ = _bound_names_in_scope(body)
    globals_ = _declared(body, 'global')
    nonlocals_ = _declared(body, 'nonlocal')
    free = []
    for stmt in body:
        _func_scope_walk(stmt, params, locals_, globals_, nonlocals_, free)
    return free


def _bound_names_in_scope(body):
    names = set()
    for stmt in body:
        _stmt_bindings(stmt, names)
    return names


def _lambda_free_loads(lam):
    params = _arg_names(lam.args)
    free = []

    def visit(node):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            if node.id not in params:
                free.append(node.id)
            return
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            return
        if isinstance(node, ast.Lambda):
            free.extend(_lambda_free_loads(node))
            return
        for child in ast.iter_child_nodes(node):
            visit(child)

    visit(lam.body)
    return free


def _class_body_loads(body, free):
    for stmt in body:
        for node in ast.walk(stmt):
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
                free.append(node.id)


def _collect_stmt_function_free(stmt, free):
    if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
        free.extend(_function_free_loads(stmt))
        return
    if isinstance(stmt, ast.ClassDef):
        _class_body_loads(stmt.body, free)
        return
    for node in ast.walk(stmt):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            free.extend(_function_free_loads(node))
        elif isinstance(node, ast.Lambda):
            free.extend(_lambda_free_loads(node))


def _unverifiable_reason(source):
    """C.2(в): магия, `from ... import *`, вызовы exec/eval/globals/locals."""
    for line in source.split('\n'):
        if re.match(r'^\s*[%!]{1,2}', line):
            return f'магия IPython: {line.strip()!r}'
    tree = _parse_code(source)
    if tree is None:
        return 'синтаксическая ошибка (непроверяемо)'
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if any(a.name == '*' for a in node.names):
                return 'from ... import *'
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                and node.func.id in ('exec', 'eval', 'globals', 'locals'):
            return f'вызов {node.func.id}()'
    return None


def _check_deps(nb, analysis):
    """C.2: нарушение → BuildError (имя и ячейки-источники). Пусто → None."""
    cells = nb['cells']
    removed = set(analysis['removed'])
    kept = [i for i in range(len(cells)) if i not in removed]
    kept_set = set(kept)

    student_module_names = set()
    teacher_binding_cells = {}
    for i, cell in enumerate(cells):
        if cell.get('cell_type') != 'code':
            continue
        tree = _parse_code(''.join(cell.get('source', [])))
        if tree is None:
            continue
        for name in _module_bindings(tree):
            teacher_binding_cells.setdefault(name, []).append(i)
            if i in kept_set:
                student_module_names.add(name)

    earlier = set()
    for i in kept:
        cell = cells[i]
        if cell.get('cell_type') != 'code':
            continue
        source = ''.join(cell.get('source', []))
        reason = _unverifiable_reason(source)
        if reason:
            raise BuildError(f'статически непроверяемо: {cell.get("id") or i}: {reason}', cell=i)
        tree = _parse_code(source)
        if tree is None:
            raise BuildError(f'статически непроверяемо: {cell.get("id") or i}: синтаксическая ошибка', cell=i)
        unresolved = {}
        for stmt in tree.body:
            stmt_bindings = _stmt_bindings_set(stmt)
            module_loads = _stmt_module_loads(stmt)
            free = []
            _collect_stmt_function_free(stmt, free)
            for name in module_loads:
                if name not in earlier and name not in stmt_bindings and name not in _BUILTINS:
                    unresolved.setdefault(name, set()).update(teacher_binding_cells.get(name, []))
            for name in free:
                if name not in student_module_names and name not in _BUILTINS:
                    unresolved.setdefault(name, set()).update(teacher_binding_cells.get(name, []))
            earlier.update(stmt_bindings)
        if unresolved:
            parts = []
            for name, binds in sorted(unresolved.items()):
                ids = [cells[j].get('id') or f'index {j}' for j in sorted(binds)]
                removed_ids = [cells[j].get('id') or f'index {j}' for j in sorted(binds) if j in removed]
                if ids and set(binds) <= removed:
                    parts.append(f'{name} (определено только в вырезанных: {", ".join(ids)})')
                elif removed_ids:
                    parts.append(f'{name} (определено в: {", ".join(ids) or "—"}; вырезанные: {", ".join(removed_ids)})')
                else:
                    parts.append(f'{name} (определено в: {", ".join(ids) or "—"})')
            raise BuildError(
                f'имя в student не определено: {cell.get("id") or i}: ' + '; '.join(parts), cell=i)


def _stmt_module_loads(stmt):
    loads = []
    _module_loads_walk(stmt, loads)
    return loads


def _stmt_bindings_set(stmt):
    names = set()
    _stmt_bindings(stmt, names)
    return names


def check_student(nb, analysis, key_dir=None):
    """C.0–C.2: детекторы на промежуточном student. Нарушение → BuildError, пусто → None."""
    _check_leaks(nb, analysis, key_dir)
    _check_deps(nb, analysis)


def write_handout(nb, lesson, env_dst):
    """Пишет `handout/<slug>/`: student-ноутбук + data/. Возвращает {student, handout, report}."""
    student, report = student_notebook(nb, key_dir=lesson.folder / 'data')
    slug = lesson.slug
    nb_name = lesson.notebook.name
    handout_dir = env_dst / 'handout' / slug
    nb_path = handout_dir / nb_name
    nb_path.parent.mkdir(parents=True, exist_ok=True)
    nb_path.write_text(json.dumps(student, ensure_ascii=False, indent=1) + '\n',
                       encoding='utf-8', newline='\n')
    data_files = copy_handout_data(lesson, handout_dir / 'data')
    return {
        'student': {'path': f'handout/{slug}/{nb_name}', 'sha256': _sha256(nb_path)},
        'handout': [
            {'path': f'handout/{slug}/data/{rel}', 'sha256': _sha256(handout_dir / 'data' / rel)}
            for rel in data_files
        ],
        'report': report,
    }


def _cli(argv):
    parser = argparse.ArgumentParser(prog='practice.py')
    sub = parser.add_subparsers(dest='cmd')
    sp = sub.add_parser('student', help='сгенерировать student-версию из teacher-ноутбука')
    sp.add_argument('nb', help='путь к practice.ipynb')
    sp.add_argument('--out', required=True, help='каталог вывода')
    args = parser.parse_args(argv)

    if args.cmd == 'student':
        nb_path = Path(args.nb)
        nb = json.loads(nb_path.read_text(encoding='utf-8'))
        student, report = student_notebook(nb, key_dir=nb_path.parent / 'data')
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / 'practice.ipynb').write_text(
            json.dumps(student, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
        _copy_handout_data_src(nb_path.parent / 'data', out / 'data')
        print(f'student: {len(student["cells"])} ячеек, удалено {len(report["removed"])}, '
              f'вставлено {len(report["inserted"])}')
        return 0

    parser.print_help()
    return 2


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    raise SystemExit(_cli(sys.argv[1:]))
