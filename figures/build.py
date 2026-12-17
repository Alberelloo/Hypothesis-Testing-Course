"""figures/build.py — оркестратор пересборки SVG-фигур (только stdlib, ADR 0036 D1).

Ключ кэша = sha256 ноутбука занятия + sha256 пинов (tests/requirements-tests.txt) +
sha256 инструмента (figures/*.py, rc, стиль, tests/exec_helpers.py) + id образа Docker.
Ключ не изменился и файлы на месте — прогон пропускается (`--force` — пересборка).

Исполнитель `figures/runner.py` запускается в Docker `course-tests` (Python 3.12, пины
tests/requirements-tests.txt); он исполняет копию занятия, захватывает `<cell>-light.svg`
и `<cell>-dark.svg` и пишет `figures/<slug>/manifest.json`.

Семинары П1…П7 (ENV-09e): ноутбук — `practice.ipynb` (если нет `lecture.ipynb`), слаг — `p1`…`p7`;
контейнер без сети; занятие с `kagglehub` требует офлайн-кеш хоста (`KAGGLEHUB_CACHE`,
по умолчанию `~/.cache/kagglehub`) — он монтируется read-only. Формат манифеста и ключ кэша те же.

Предрасчитанная интерактивность (ENV-21a, specs/ENV-21.md): ключ `interact` манифеста и файлы
`figures/<slug>/interact/` собираются тем же прогоном; конфиг `figures/interact.json` входит в ключ
кэша; `--verify` проверяет структуру записей, лимиты (файл, вызов, занятие, курс) и sha256 файлов.

Индивидуальные лимиты ячеек (ENV-18, ADR 0036 D9): конфиг `figures/timeouts.json` (входит в ключ кэша).
Перед запуском Docker оркестратор проверяет его по ноутбуку занятия (`BuildError`: записи — только
существующие code-ячейки, лимит 300…3600 с, обоснование, задача) и печатает применённые записи;
исполнитель сам читает тот же файл и применяет записи к названным ячейкам, остальным — лимиты D9.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COURSE = "1. Дизайн и анализ экспериментов"
DOCKER_IMAGE = "course-tests:latest"

TOOL_FILES = [
    'figures/runner.py',
    'figures/restyle.py',
    'figures/palette.py',   # VIS-01: палитра restyle.py (генерируется из design/tokens.json)
    'figures/rc/matplotlibrc',
    'figures/style/dark.mplstyle',
    'figures/heavy.json',
    'figures/interact.json',
    'figures/timeouts.json',
    'tests/exec_helpers.py',
]

# ADR 0036 D4: один файл (SVG или PNG-карточка) ≤ 3 МБ.
LIMIT_FILE = 3 * 1024 * 1024

# ENV-18 (ADR 0036 D9): индивидуальный лимит ячейки — запись `by_cell` конфига `figures/timeouts.json`.
# Границы общие с исполнителем (`runner.py::CELL_TIMEOUT_MIN/MAX`); значения D9 (300 / 30 / 2400 с) не меняются.
CELL_TIMEOUT_MIN = 300
CELL_TIMEOUT_MAX = 3600
TIMEOUT_FIELDS = {'lesson', 'cell', 'cell_timeout', 'reason', 'task'}


class BuildError(SystemExit):
    """Ошибка конфигурации фигур (ENV-18): ведёт себя как `SystemExit` со строкой — сообщение уходит
    в stderr, код возврата 1, — но ловится тестами по типу."""

# ENV-21 D/E: закрытые множества статуса и причины записи `interact`.
INTERACT_STATUSES = ('ok', 'static')
INTERACT_REASONS = ('no_output', 'slow', 'too_heavy', 'timeout', 'unsupported', 'manual', 'decorator',
                    'in_function', 'unsupported_widget', 'no_parameter', 'unsupported_output',
                    'mixed_output', 'error', 'not_executed')


def _sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 16), b''):
            h.update(chunk)
    return h.hexdigest()


def _num(slug):
    """Номер занятия из аргумента `--lesson`: '06', '6', 'l06' → '06'; 'П1', 'p1' → 'П1'."""
    s = slug.strip()
    if s[:1].lower() == 'l':
        return s[1:].zfill(2)
    if s[:1].lower() in ('p', 'п'):
        return 'П' + s[1:]
    return s.zfill(2)


def _slug(slug):
    """Слаг занятия: лекции → 'l06', семинары П1…П7 → 'p1'…'p7' (ENV-09e)."""
    num = _num(slug)
    return ('p' + num[1:]) if num.startswith('П') else ('l' + num)


def _nb_path(lesson):
    """Ноутбук занятия: `lecture.ipynb`, если его нет — `practice.ipynb` (семинары)."""
    for name in ('lecture.ipynb', 'practice.ipynb'):
        p = lesson / name
        if p.is_file():
            return p
    raise SystemExit(f'нет ноутбука (lecture.ipynb / practice.ipynb): {lesson}')


def _find_lesson(slug):
    num = _num(slug)
    hits = [d for d in (ROOT / COURSE).iterdir()
            if d.is_dir() and d.name.split('. ', 1)[0] == num]
    if len(hits) != 1:
        raise SystemExit(f'занятие {slug!r}: найдено папок {len(hits)}')
    return hits[0]


def _docker_id():
    r = subprocess.run(['docker', 'inspect', '--format', '{{.Id}}', DOCKER_IMAGE],
                       capture_output=True, text=True, encoding='utf-8')
    if r.returncode != 0:
        raise SystemExit(f'docker inspect {DOCKER_IMAGE} не удался: {r.stderr.strip()}')
    return r.stdout.strip()


def _env_hashes(lesson):
    nb_sha = _sha256(_nb_path(lesson))
    req_sha = _sha256(ROOT / 'tests' / 'requirements-tests.txt')
    tool = hashlib.sha256()
    for rel in TOOL_FILES:
        p = ROOT / rel
        if not p.is_file():
            raise SystemExit(f'нет файла инструмента: {rel}')
        tool.update(rel.encode('utf-8') + b'\0' + _sha256(p).encode('utf-8') + b'\n')
    return nb_sha, req_sha, tool.hexdigest()


def _cache_key(nb_sha, req_sha, tool_sha, docker_id):
    return hashlib.sha256('\n'.join([nb_sha, req_sha, tool_sha, docker_id]).encode('utf-8')).hexdigest()


def _manifest_ok(manifest_path, key):
    if not manifest_path.is_file():
        return False
    try:
        m = json.loads(manifest_path.read_text(encoding='utf-8'))
    except (json.JSONDecodeError, OSError):
        return False
    if m.get('cache_key') != key:
        return False
    for f in m.get('figures', []):
        for name in (f.get('light'), f.get('dark')):
            if not name or not (manifest_path.parent / name).is_file():
                return False
    for e in m.get('interact') or []:
        for name, _sha in _interact_files(e):
            if not (manifest_path.parent / name).is_file():
                return False
    return True


def _load_interact_cfg():
    """`figures/interact.json` (ENV-21 A): сетка по умолчанию, бюджеты, исключения с задачей."""
    return json.loads((ROOT / 'figures' / 'interact.json').read_text(encoding='utf-8'))


def _pairs(files, sha):
    """[(относительный путь, sha256 | None)] из `files`/`sha256` кадра или эталона (словарь либо параллельные списки)."""
    if isinstance(files, dict):
        files, sha = [files], [sha or {}]
    out = []
    for f, s in zip(files or [], sha or []):
        out.extend((f[k], (s or {}).get(k)) for k in ('light', 'dark') if isinstance(f.get(k), str))
    return out


def _ref_files(ref):
    """[(относительный путь, sha256 | None)] эталона живого вызова: пара тем light/dark (SVG, PNG) и/или
    один файл `plotly` (ENV-22, ADR 0040: JSON фигуры, которую показал `FigureWidget`)."""
    sha = ref.get('sha256') or {}
    out = _pairs(ref, sha)
    out += [(ref[k], sha.get(k)) for k in ('plotly',) if isinstance(ref.get(k), str)]
    return out


def _interact_files(entry):
    """[(относительный путь, sha256 | None)] всех файлов записи `interact`: кадры, эталон, текст/HTML/plotly."""
    out = []
    for fr in entry.get('frames') or []:
        out += _pairs(fr.get('files'), fr.get('sha256'))
        out += [(fr[k], (fr.get('sha256') or {}).get(k)) for k in ('txt', 'html', 'plotly') if fr.get(k)]
    ref = entry.get('ref') or {}
    out += _ref_files(ref)
    for extra in ref.get('more') or []:
        out += _pairs(extra, extra.get('sha256'))
    return out


def _check_interact_files(out, files, tag, problems):
    """Файлы на месте, sha256 совпадает, каждый ≤ LIMIT_FILE (ENV-21 D). Возвращает сумму байт."""
    total = 0
    for name, sha in files:
        p = out / name
        if not name or not p.is_file():
            problems.append(f'{tag}: нет файла {name}')
            continue
        if p.stat().st_size > LIMIT_FILE:
            problems.append(f'{name}: {p.stat().st_size} байт > {LIMIT_FILE} (3 МБ)')
        if sha and _sha256(p) != sha:
            problems.append(f'{name}: sha256 не совпадает с манифестом')
        total += p.stat().st_size
    return total


def _expected_grid(axis, n):
    """ENV-47: сколько значений обязано быть в сетке оси при бюджете `n` точек (зеркало
    `runner.py::_grid21`): непрерывная ось — все значения шага, если они помещаются, иначе ровно n;
    Dropdown/SelectionSlider — все варианты (обрезаны до n); Checkbox — [False, True]."""
    t = axis.get('type')
    if t == 'Checkbox':
        return 2
    if t in ('Dropdown', 'SelectionSlider'):
        return min(n, len(axis.get('options') or []))
    lo, hi, step = axis.get('min'), axis.get('max'), axis.get('step')
    if t == 'IntSlider':
        return min(n, int((hi - lo) // step) + 1)
    if t == 'FloatLogSlider' or not step:
        return n
    n_steps = int(round((hi - lo) / step))
    return n_steps + 1 if n_steps + 1 <= n else n


def _verify_interact(out, manifest):
    """ENV-21 D/E, ENV-93/94/96: структура ключа `interact`, сетка ↔ кадры, лимиты, sha256.
    ENV-47: сетка = n точек конфига (или overrides), SVG-вызов — не выше порога PNG."""
    problems = []
    entries = manifest.get('interact')
    if entries is None:
        return problems   # занятие собрано до ENV-21: показывается как сейчас
    if not isinstance(entries, list):
        return ['interact: ключ не список']
    cfg = _load_interact_cfg()
    lim = cfg.get('limits') or {}
    limit_call = int(float(lim.get('call_mb', 18)) * 1048576)
    limit_lesson = int(float(lim.get('lesson_mb', 40)) * 1048576)
    limit_course = int(float(lim.get('course_mb', 30)) * 1048576)
    limit_svg = int(float(lim.get('svg_call_mb', 1.5)) * 1048576)
    for e in entries:
        tag = f"interact {e.get('cell')}#{e.get('call')}"
        if e.get('status') not in INTERACT_STATUSES:
            problems.append(f'{tag}: статус {e.get("status")!r}')
            continue
        if e['status'] == 'static':
            if e.get('reason') not in INTERACT_REASONS:
                problems.append(f'{tag}: причина {e.get("reason")!r} вне закрытого множества')
            if e.get('frames'):
                problems.append(f'{tag}: статичная запись с кадрами')
            continue
        axis, grid, frames = e.get('axis') or {}, e.get('grid') or [], e.get('frames') or []
        if not axis.get('name') or not grid:
            problems.append(f'{tag}: нет оси или сетки')
            continue
        vals = [repr(g.get('value')) for g in grid]
        if [g.get('index') for g in grid] != list(range(len(grid))) or len(set(vals)) != len(vals):
            problems.append(f'{tag}: индексы сетки не 0..n-1 или значения повторяются')
        di = axis.get('default_index')
        if not isinstance(di, int) or not 0 <= di < len(grid) or grid[di].get('value') != axis.get('default'):
            problems.append(f'{tag}: значение по умолчанию не в сетке')
        if [f.get('index') for f in frames] != [g.get('index') for g in grid]:
            problems.append(f'{tag}: число кадров {len(frames)} != число значений сетки {len(grid)}')
        n = int(cfg.get('grid', 20))
        for ov in cfg.get('overrides') or []:   # ENV-47: исключение занятия/ячейки — как в исполнителе
            if ov.get('lesson') == out.name and ov.get('cell') == e.get('cell'):
                n = int(ov.get('grid', n))
                break
        expected = _expected_grid(axis, n)
        # ENV-47: размер сетки — только у манифеста текущего инструмента; собранный прежним (grid 9) и так STALE
        same_tool = manifest.get('tool_sha256') == _env_hashes(_find_lesson(out.name))[2]
        if same_tool and len(grid) != expected:
            problems.append(f'{tag}: в сетке {len(grid)} значений, ожидалось {expected} (сетка {n})')
        if sum(1 for f in frames if f.get('default')) != 1:
            problems.append(f'{tag}: кадров с default=true — {sum(1 for f in frames if f.get("default"))} (нужен 1)')
        if len({f.get('kind') for f in frames}) != 1:
            problems.append(f'{tag}: типы кадров различаются')
        marked = [f for f in frames if f.get('default')]
        ref = e.get('ref') or {}
        ref_sha = ref.get('sha256') or {}
        if (len(marked) == 1 and ref_sha and marked[0].get('kind') in ('svg', 'png')
                and marked[0].get('sha256') != ref.get('sha256')):
            problems.append(f'{tag}: кадр по умолчанию отличается от эталона живого вызова __ref')
        if (len(marked) == 1 and ref_sha.get('plotly') and marked[0].get('kind') == 'plotly'
                and (marked[0].get('sha256') or {}).get('plotly') != ref_sha.get('plotly')):
            # ENV-22: кадр по умолчанию записан из эталона живого FigureWidget — байты обязаны совпасть
            problems.append(f'{tag}: кадр по умолчанию отличается от эталона живого вызова __ref')
        call_bytes = 0
        for f in frames:
            call_bytes += _check_interact_files(out, _interact_files({'frames': [f]}), tag, problems)
        if call_bytes > limit_call:
            problems.append(f'{tag}: файлы вызова {call_bytes} байт > {limit_call}')
        if {f.get('kind') for f in frames} == {'svg'} and call_bytes > limit_svg:
            # ENV-47: SVG-вызов сверх порога обязан быть переснят PNG-парами light/dark
            problems.append(f'{tag}: SVG-кадры {call_bytes} байт > порога PNG {limit_svg}')
        if e.get('ref'):
            files = _ref_files(e['ref'])
            for extra in e['ref'].get('more') or []:
                files += _pairs(extra, extra.get('sha256'))
            _check_interact_files(out, files, tag + ' ref', problems)
    lesson_bytes = 0
    inter_dir = out / 'interact'
    referenced = {name for e in entries for name, _sha in _interact_files(e)}
    if inter_dir.is_dir():
        for p in inter_dir.rglob('*'):
            if p.is_file():
                rel = p.relative_to(out).as_posix()
                lesson_bytes += p.stat().st_size
                if rel not in referenced:
                    problems.append(f'{rel}: файл без записи в манифесте')
    if lesson_bytes > limit_lesson:
        problems.append(f'interact: файлы занятия {lesson_bytes} байт > {limit_lesson}')
    course_bytes = sum(p.stat().st_size for d in (ROOT / 'figures').glob('*/interact') for p in d.rglob('*') if p.is_file())
    if course_bytes > limit_course:
        problems.append(f'interact: файлы курса {course_bytes} байт > {limit_course}')
    return problems


def _cell_id(cell):
    return ((cell.get('metadata') or {}).get('id')) or cell.get('id') or None


def _load_heavy():
    """Записи `figures/heavy.json` (ADR 0036 D4): список `{"lesson", "cell", "cause", …}`."""
    p = ROOT / 'figures' / 'heavy.json'
    if not p.is_file():
        return []
    return (json.loads(p.read_text(encoding='utf-8')) or {}).get('heavy', [])


def _n_images(cell):
    n = 0
    for o in cell.get('outputs', []) or []:
        if o.get('output_type') in ('display_data', 'execute_result'):
            d = o.get('data') or {}
            if 'image/png' in d or 'image/svg+xml' in d:
                n += 1
    return n


def _png_b64_len(cell):
    """Сумма длин base64-строк `image/png` фигурных выводов ячейки (порог D4)."""
    n = 0
    for o in cell.get('outputs', []) or []:
        if o.get('output_type') in ('display_data', 'execute_result'):
            d = o.get('data') or {}
            if 'image/png' in d:
                n += len(d['image/png'])
    return n


def _heavy_in_notebook(slug, heavy_entries, cells):
    """Тяжёлые ячейки занятия, которых нет среди code-ячеек ноутбука (ENV-76: иначе ошибка)."""
    code_ids = {_cell_id(c) for c in cells if c.get('cell_type') == 'code'}
    return sorted({e.get('cell') for e in heavy_entries
                   if e.get('lesson') == slug and e.get('cell') not in code_ids})


def _load_timeouts():
    """`figures/timeouts.json` (ENV-18): `{"version": 1, "by_cell": [{"lesson", "cell", "cell_timeout",
    "reason", "task"}]}`. Файл обязан быть на месте — он входит в ключ кэша (`TOOL_FILES`)."""
    p = ROOT / 'figures' / 'timeouts.json'
    if not p.is_file():
        raise BuildError('figures/timeouts.json не найден (файл инструмента, входит в ключ кэша)')
    try:
        return json.loads(p.read_text(encoding='utf-8'))
    except json.JSONDecodeError as e:
        raise BuildError(f'figures/timeouts.json: не JSON ({e})') from None


def _timeouts_problems(slug, cells, data):
    """Проблемы `figures/timeouts.json` (ENV-18): схема всего файла + ячейки занятия `slug`.
    Список строк; пустой — конфиг действителен. Правила те же, что в `runner.py::_timeouts_problems`
    (исполнитель проверяет их ещё раз до старта ядра). `cells` — ячейки ноутбука занятия."""
    name = 'figures/timeouts.json'
    if not isinstance(data, dict) or set(data) != {'version', 'by_cell'}:
        return [f'{name}: ожидались ровно ключи version и by_cell, получено '
                f'{sorted(data) if isinstance(data, dict) else type(data).__name__}']
    problems = [] if data['version'] == 1 else [f"{name}: версия {data['version']!r}, ожидается 1"]
    if not isinstance(data['by_cell'], list):
        return problems + [f'{name}: by_cell — не список']
    seen = set()
    for e in data['by_cell']:
        if not isinstance(e, dict):
            problems.append(f'{name}: запись by_cell — не объект')
            continue
        where = f'{name} [{e.get("lesson")}/{e.get("cell")}]'
        if set(e) != TIMEOUT_FIELDS:
            problems.append(f'{where}: поля {sorted(e)}, ожидаются ровно {sorted(TIMEOUT_FIELDS)}')
            continue
        if (e['lesson'], e['cell']) in seen:
            problems.append(f'{where}: дубль ключа lesson/cell')
        seen.add((e['lesson'], e['cell']))
        if not (isinstance(e['lesson'], str) and re.fullmatch(r'l\d{2}|p\d', e['lesson'])):
            problems.append(f'{where}: lesson {e["lesson"]!r} — не слаг занятия (l01…l17, p1…p7)')
        if (not isinstance(e['cell'], str) or not e['cell'].strip()) or re.fullmatch(r'c\d+', e['cell']):
            problems.append(f'{where}: cell {e["cell"]!r} — нужен устойчивый id ячейки (не c<индекс>)')
        t = e['cell_timeout']
        if isinstance(t, bool) or not isinstance(t, int) or not CELL_TIMEOUT_MIN <= t <= CELL_TIMEOUT_MAX:
            problems.append(f'{where}: cell_timeout {t!r} — нужно целое {CELL_TIMEOUT_MIN}…{CELL_TIMEOUT_MAX}')
        for f in ('reason', 'task'):
            if not (isinstance(e[f], str) and e[f].strip()):
                problems.append(f'{where}: {f} пуст — исключение без обоснования/задачи')
    code_ids = {_cell_id(c) for c in cells if c.get('cell_type') == 'code'}
    for e in data['by_cell']:
        if isinstance(e, dict) and e.get('lesson') == slug and e.get('cell') not in code_ids:
            problems.append(f"{name}: ячейки {e.get('cell')!r} нет среди code-ячеек ноутбука {slug}")
    return problems


def _cell_timeouts(slug, cells, data=None):
    """`{id ячейки: секунд}` — индивидуальные лимиты ячеек занятия (ENV-18). Недействительный конфиг
    или запись без ячейки в ноутбуке — `BuildError` до запуска Docker. Ячейки без записи в словарь
    не попадают: их лимиты — значения D9 исполнителя."""
    data = _load_timeouts() if data is None else data
    problems = _timeouts_problems(slug, cells, data)
    if problems:
        raise BuildError('\n'.join(problems))
    return {e['cell']: e['cell_timeout'] for e in data['by_cell'] if e['lesson'] == slug}


def _verify_lesson(slug, lesson, out):
    """ENV-74/75/76: тяжёлые ячейки — только PNG ≤ 3 МБ, SVG нет; порог D4 для остальных.

    Возвращает список проблем (пустой = OK). Порог D4 считается по нетяжёлым фигурным ячейкам:
    Σ(light+dark SVG нетяжёлых) ≤ 3× PNG base64 нетяжёлых фигурных ячеек; каждый файл ≤ 3 МБ.
    """
    problems = []
    heavy = {e.get('cell') for e in _load_heavy() if e.get('lesson') == slug}
    nb_path = _nb_path(lesson)
    cells = json.loads(nb_path.read_text(encoding='utf-8')).get('cells', [])

    missing = _heavy_in_notebook(slug, _load_heavy(), cells)
    if missing:
        problems.append(f'heavy.json: ячеек нет в ноутбуке {lesson.name}: {missing}')
    problems += _timeouts_problems(slug, cells, _load_timeouts())   # ENV-82: профиль лимитов действителен

    svg_bytes = 0
    for f in out.glob('*.svg'):
        svg_bytes += f.stat().st_size
        if f.stat().st_size > LIMIT_FILE:
            problems.append(f'{f.name}: {f.stat().st_size} байт > {LIMIT_FILE} (3 МБ)')

    png_b64 = 0
    for c in cells:
        if c.get('cell_type') != 'code' or _n_images(c) == 0:
            continue
        if _cell_id(c) in heavy:
            continue
        png_b64 += _png_b64_len(c)
    if svg_bytes > 3 * png_b64:
        problems.append(f'порог D4: light+dark SVG {svg_bytes} > 3×PNG base64 {3 * png_b64}')

    manifest = json.loads((out / 'manifest.json').read_text(encoding='utf-8'))
    for f in manifest.get('figures', []):
        if f.get('cell') not in heavy:
            continue
        if f.get('format') != 'png':
            problems.append(f'тяжёлая ячейка {f.get("cell")}: format != png')
        for side in ('light', 'dark'):
            name = f.get(side)
            if not name or not name.endswith('.png'):
                problems.append(f'тяжёлая ячейка {f.get("cell")}: нет PNG в {side!r} ({name})')
                continue
            p = out / name
            if not p.is_file():
                problems.append(f'тяжёлая ячейка {f.get("cell")}: нет файла {name}')
                continue
            if p.stat().st_size > LIMIT_FILE:
                problems.append(f'{name}: {p.stat().st_size} байт > {LIMIT_FILE} (3 МБ)')
    for cid in heavy:
        for p in out.glob(f'{cid}*.svg'):
            problems.append(f'тяжёлая ячейка {cid}: остался SVG {p.name}')
    problems += _verify_interact(out, manifest)
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--lesson', required=True)
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--verify', action='store_true')
    args = ap.parse_args()

    slug = _slug(args.lesson)
    lesson = _find_lesson(args.lesson)
    out = ROOT / 'figures' / slug
    nb_sha, req_sha, tool_sha = _env_hashes(lesson)
    docker_id = _docker_id()
    key = _cache_key(nb_sha, req_sha, tool_sha, docker_id)
    manifest_path = out / 'manifest.json'

    if args.verify:
        ok = _manifest_ok(manifest_path, key)
        problems = _verify_lesson(slug, lesson, out) if ok else []
        if ok and not problems:
            print(f'verify {slug}: key {key[:12]}… OK')
            return
        print(f'verify {slug}: key {key[:12]}… STALE')
        if not ok:
            print('  - кэш не совпадает с ноутбуком/окружением/инструментом')
        for p in problems:
            print(f'  - {p}')
        sys.exit(1)

    if not args.force and _manifest_ok(manifest_path, key):
        m = json.loads(manifest_path.read_text(encoding='utf-8'))
        print(f'{slug}: cache hit ({len(m["figures"])} figures, key {key[:12]}…) — прогон пропущен')
        return

    out.mkdir(parents=True, exist_ok=True)
    cells = json.loads(_nb_path(lesson).read_text(encoding='utf-8'))['cells']
    by_cell = _cell_timeouts(slug, cells)   # ENV-18: проверка конфига до запуска Docker
    limits = ''.join(f', {cid}={sec} с' for cid, sec in sorted(by_cell.items()))
    mount = str(ROOT).replace('\\', '/')
    cmd = [
        'docker', 'run', '--rm',
        '-v', f'{mount}:/work',
    ]
    if slug.startswith('p'):
        # Семинары: сеть выключена жёстко (isolation контейнера). Если занятие читает датасет
        # через kagglehub — обязателен офлайн-кеш хоста (read-only); без кеша отказ (ADR 0036 D8).
        cmd += ['--network', 'none']
        nb_src = '\n'.join(''.join(c.get('source', [])) if isinstance(c.get('source'), list) else (c.get('source') or '')
                           for c in json.loads(_nb_path(lesson).read_text(encoding='utf-8'))['cells']
                           if c.get('cell_type') == 'code')
        if 'kagglehub' in nb_src:
            cache = Path(os.environ.get('KAGGLEHUB_CACHE') or (Path.home() / '.cache' / 'kagglehub'))
            if not (cache / 'datasets').is_dir():
                raise SystemExit(
                    f'{slug}: занятие использует kagglehub — нужен офлайн-кеш: {cache} (datasets/ не найден). '
                    'Сеть в прогоне выключена.')
            cache_mount = str(cache).replace('\\', '/')
            cmd += ['-v', f'{cache_mount}:/root/.cache/kagglehub:ro',
                    '-e', 'KAGGLEHUB_CACHE=/root/.cache/kagglehub']
    cmd += [
        DOCKER_IMAGE, 'python', '/work/figures/runner.py',
        '--lesson', slug,
        '--nb-sha', nb_sha, '--req-sha', req_sha, '--tool-sha', tool_sha,
        '--docker-id', docker_id,
        '--out', f'/work/figures/{slug}',
    ]
    print(f'{slug}: запуск прогона в Docker (key {key[:12]}…); индивидуальные лимиты по timeouts.json'
          f'{limits or ": нет"}')
    r = subprocess.run(cmd, cwd=str(ROOT))
    if r.returncode != 0:
        sys.exit(r.returncode)

    if not manifest_path.is_file():
        raise SystemExit(f'прогон завершился, но манифеста нет: {manifest_path}')
    m = json.loads(manifest_path.read_text(encoding='utf-8'))
    m['cache_key'] = key
    manifest_path.write_text(json.dumps(m, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'{slug}: {len(m["figures"])} figures -> {out}')


if __name__ == '__main__':
    main()
