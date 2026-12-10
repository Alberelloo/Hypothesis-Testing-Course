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
- student = teacher без вырезанных ячеек + 2 заготовки на точку (spec C).
"""
import argparse
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

KINDS = ('self', 'warmup', 'intro', 'checkpoint', 'wrapup')
ROLES = ('task', 'starter', 'solution', 'check', 'discussion')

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


def analyze_practice(nb):
    """Разметка практики (spec B) → dict или None (practice: null).

    Валидирует закрытые множества, порядок фаз, минуты, ключ, банк. Ошибки — BuildError.
    Возвращает:
      {
        'plan': [{id, title, kind, minutes, cells: [i], tasks: [заголовки]}],
        'stages': [{id, minutes, ...}],
        'total': 90,
        'warmup_bank': '<файл банка>' | None,
        'cell_phase': [str|None] * n,   # фаза каждой ячейки
        'cell_prole': [str|None] * n,   # роль каждой ячейки (None у открывателя)
        'removed': [int],               # индексы вырезаемых ячеек student
      }
    """
    cells = nb['cells']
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

    n_check = sum(1 for ph in phases if ph['meta']['kind'] == 'checkpoint')
    total = sum(ph['meta']['minutes'] for ph in phases) + n_check * sum(SUB_MINUTES.values())
    if total != TOTAL_MINUTES:
        raise BuildError(f'сумма минут {total} != {TOTAL_MINUTES}', cell=phases[0]['start'])

    warmup_bank = None
    for ph in phases:
        if ph['meta']['kind'] == 'warmup':
            warmup_bank = ph['meta'].get('bank')
            break

    return {
        'plan': plan,
        'stages': STAGES,
        'total': total,
        'warmup_bank': warmup_bank,
        'cell_phase': cell_phase,
        'cell_prole': cell_prole,
        'removed': removed,
    }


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


def student_notebook(nb):
    """Чистая функция: teacher-ноутбук → (student, report) (spec C).

    Удаляет solution/check/discussion внутри checkpoint, вставляет по 2 заготовки на точку;
    остальные ячейки — поэлементно равны teacher (source/outputs/metadata/id/порядок),
    nb.metadata/nbformat/nbformat_minor равны. report — множество вырезанных и вставленные id.
    """
    analysis = analyze_practice(nb)
    if analysis is None:
        raise BuildError('ноутбук без разметки practice')
    cells = nb['cells']
    removed = set(analysis['removed'])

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


def _copy_handout_data_src(src, dest):
    """Копия data/** → dest без `truth*`, `generate*.py`, `__pycache__`, `*.pyc`; возвращает rel-пути."""
    if not src.is_dir():
        return []
    files = []
    for f in sorted(src.rglob('*')):
        if not f.is_file():
            continue
        if f.name.endswith('.pyc') or '__pycache__' in f.parts:
            continue
        if f.name.startswith('truth') or (f.name.startswith('generate') and f.name.endswith('.py')):
            continue
        rel = f.relative_to(src)
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, target)
        files.append(rel.as_posix())
    return files


def copy_handout_data(lesson, dest):
    """Копия `data/` занятия → handout/<slug>/data/ (без ключа и генератора), файлы байт-в-байт."""
    return _copy_handout_data_src(lesson.folder / 'data', dest)


def write_handout(nb, lesson, env_dst):
    """Пишет `handout/<slug>/`: student-ноутбук + data/. Возвращает {student, handout, report}."""
    student, report = student_notebook(nb)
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
        student, report = student_notebook(nb)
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
