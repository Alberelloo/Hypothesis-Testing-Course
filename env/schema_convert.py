"""Конвертер старых данных практик в единую схему (specs/ENV-37.md §F, ENV-37a).

Только stdlib (`csv`). Три режима CLI:

  * `--check DIR`  — ничего не пишет в DIR: конвертирует файлы в памяти, печатает отчёт
    (роль, строки, переименования) и нарушения схемы, найденные валидатором `env/schema.py`;
    DIR — каталог `data/` практики или корень курса (тогда проверяются все практики П1…П7).
    Практики, рождённые сразу в схеме (П1, П3 — ENV-37d), проверяются без переименований.
  * `--apply DIR`  — переписывает `data/` практики в новую схему; перед записью снимает
    контрольные суммы до/после и при расхождении чисел > 1e-9 откатывает файлы.
  * `--diff BEFORE AFTER` — сравнивает канонические статистики старого каталога (в памяти
    приведённого к новой схеме) и уже сконвертированного: строки, суммы, средние, конверсии.

Правила миграции — только переименование, приведение типа без потери значения и производные
колонки (§«Маппинг миграции»). Значения не меняются: `--diff` падает при расхождении > 1e-9.
Ноутбуки и `data/` практик конвертер не правит, пока не вызван `--apply` явно.

Идемпотентность (ENV-37b-fix): повторный `--check`/`--apply` на уже сконвертированных данных
даёт 0 ошибок и те же байты. Таблица, в которой нет старых имён (`variant`, `day`, `amount_rub`, …),
считается уже приведённой к схеме и проходит без изменений; длинный ключ истины
(`scope,key,value,kind,unit`) не пересобирается — `kind`/`unit` из файла остаются источником
правды (иначе `start_date` с `unit=date` терял бы единицу). `start_date` — параметр ключа
(`key="start_date"`, `unit="date"`, §B): читается из ключа, из `--start-date` или не нужен,
если `day` в файле уже нет.
"""
import argparse
import csv
import datetime
import re
import sys
import tempfile
from pathlib import Path

_ENV_DIR = Path(__file__).resolve().parent
if str(_ENV_DIR) not in sys.path:
    sys.path.insert(0, str(_ENV_DIR))

import schema  # noqa: E402  (соседний модуль env/schema.py)

MAX_DIFF = 1e-9

# Практики вне маппинга. В 37a здесь было исключение {П1, П3} (§Миграция п.3): обе не имели `data/`
# в схеме (Kaggle/Rossmann). ENV-37d перевёл их на синтетику DGP сразу в новой схеме, ENV-37d-fix
# закрыл маппинг — исключений нет, `EXCLUDED` пуст. Конвертер обязан знать все практики с `data/`;
# неизвестная практика — ошибка `нет маппинга миграции`, а не молчаливый пропуск.
EXCLUDED = {}

# Маппинг миграции (§F, §«Маппинг миграции»): файл → роль, переименования, производные колонки.
TABLES = {
    # ENV-37d-fix (П1): синтетический журнал заказов сразу в схеме — конвертировать нечего, только
    # роль и проверка; ключ длинный, `kind`/`unit` из файла (как 37c-fix).
    'П1': {
        'events.csv': {'role': 'events'},
        'truth.csv': {'role': 'truth', 'truth_long': True},
    },
    # ENV-37d-fix (П3): панель точка-день, паспорт = легенда + ковариаты, длинный ключ пилота.
    'П3': {
        'sales.csv': {'role': 'panel'},
        'stores.csv': {'role': 'legend'},
        'truth_pilot.csv': {'role': 'truth', 'truth_long': True},
    },
    'П2': {
        'checkout_ab.csv': {'role': 'obs', 'rename': {'revenue': 'revenue_rub'}},
        # ENV-37c-fix: ключ истины появился в ENV-37c; длинный ключ уже в схеме — `kind`/`unit`
        # берутся из файла (§D), пересборки нет (идемпотентность ENV-37b-fix).
        'truth.csv': {'role': 'truth', 'truth_long': True},
    },
    'П4': {
        'hotdeals_ab.csv': {'role': 'obs',
                            'rename': {'revenue': 'revenue_rub', 'booked': 'converted'}},
        'truth.csv': {'role': 'truth', 'truth_long': True},
    },
    'П5': {
        'assignments.csv': {'role': 'assign_cluster'},
        'orders.csv': {'role': 'obs_cluster'},
        'truth.csv': {'role': 'truth', 'truth_long': True},
    },
    'П6': {
        # ENV-37b-fix: `users.csv` — конверсия без выручки (денег в данных нет по построению),
        # поэтому метрика объявляется в манифесте, а `revenue_rub` для неё не обязателен (§A).
        'users.csv': {'role': 'obs', 'rename': {'variant': 'group'}, 'day_to_date': True,
                      'metric': {'users.csv': 'converted'}},
        'second_run.csv': {'role': 'obs',
                           'rename': {'variant': 'group', 'amount_rub': 'revenue_rub'}},
        'plan.csv': {'role': 'plan'},
        'truth.csv': {'role': 'truth', 'truth_long': True},
    },
    'П7': {
        'assignments.csv': {'role': 'assign', 'rename': {'assign_date': 'date'}},
        'events.csv': {'role': 'events', 'rename': {'amount': 'amount_rub'}, 'utc_ts': True},
        'pre_period.csv': {'role': 'pre',
                           'rename': {'revenue_pre_1': 'pre_revenue_rub_1',
                                      'revenue_pre_2': 'pre_revenue_rub_2'}},
        'truth.csv': {'role': 'truth', 'truth_long': True},
    },
}

# Ключ истины → (kind, unit) из закрытых списков §D. Значения ключей — доменное решение 37b/c.
TRUTH_META = {
    # ENV-37d-fix (П3): длинный ключ уже в файле — `kind`/`unit` из него и есть источник правды
    # (`_convert_truth` не пересобирает). Запись документирует словарь ключа и применяется, только
    # если ключ придёт широким. Значения — из фактического `data/truth_pilot.csv` П3.
    'П3': {
        'seed': ('seed', '—'),
        'start_date': ('param', 'date'),
        'wave2_start': ('param', 'date'),
        'check_uplift_a': ('param', 'доля'),
        'check_uplift_other': ('param', 'доля'),
        'traffic_uplift_mean': ('param', 'доля'),
        'store_noise': ('param', 'доля'),
        'traffic_uplift': ('param', 'доля'),
        'check_uplift': ('param', 'доля'),
        'stockout_if_treated': ('param', '—'),
    },
    # ENV-37d-fix (П1): то же — длинный ключ в файле, значения из `data/truth.csv` П1 (23 ключа).
    'П1': {
        'seed': ('seed', '—'),
        'start_date': ('param', 'date'),
        'n_days': ('param', '—'),
        'n_users': ('count', 'пользователь'),
        'share_retail': ('param', 'доля'),
        'share_smb': ('param', 'доля'),
        'share_wholesale': ('param', 'доля'),
        'base_orders_retail': ('param', 'заказ'),
        'base_orders_smb': ('param', 'заказ'),
        'base_orders_wholesale': ('param', 'заказ'),
        'lam_orders_retail': ('param', 'заказ'),
        'lam_orders_smb': ('param', 'заказ'),
        'lam_orders_wholesale': ('param', 'заказ'),
        'order_median_retail': ('param', '₽'),
        'order_median_smb': ('param', '₽'),
        'order_median_wholesale': ('param', '₽'),
        'sigma_customer': ('param', '—'),
        'sigma_within': ('param', '—'),
        'n_orders': ('count', 'заказ'),
        'mean_revenue_rub': ('realised', '₽'),
        'repeat_rate': ('realised', 'доля'),
        'aov_rub': ('realised', '₽'),
        'p95_order_rub': ('realised', '₽'),
    },
    'П5': {
        'seed': ('seed', '—'),
        'k': ('count', 'пользователь'),
        'm_mean_realized': ('param', '₽'),
        'cv_realized': ('param', 'доля'),
        'icc': ('param', 'доля'),
        'sigma_e': ('param', '₽'),
        'sigma_u': ('param', '₽'),
        'theta': ('param', 'доля'),
        'de_equal': ('param', 'пользователь'),
        'de_unequal': ('param', 'пользователь'),
        'icc_se': ('param', 'доля'),
        'icc_tol': ('param', 'доля'),
        'naive_p': ('pvalue', '—'),
        'cluster_p': ('pvalue', '—'),
        'agg_p': ('pvalue', '—'),
        'placebo_reps': ('count', '—'),
        'placebo_seed': ('seed', '—'),
        'placebo_naive_rate': ('rate', 'доля'),
        'placebo_cluster_rate': ('rate', 'доля'),
        'placebo_agg_rate': ('rate', 'доля'),
    },
    'П6': {
        'theta_A': ('param', 'доля'),
        'theta_B': ('param', 'доля'),
        'theta2_A': ('param', 'доля'),
        'theta2_B': ('param', 'доля'),
        'V2_A': ('param', '₽'),
        'V2_B': ('param', '₽'),
        'V_rub': ('param', '₽'),
        # §B: `start_date` — строка ключа (`unit=date`, не число); старт недели, а не метрика.
        'start_date': ('param', 'date'),
    },
}
TRUTH_DEFAULT = ('param', '—')
TRUTH_COLUMNS = ('scope', 'key', 'value', 'kind', 'unit')

PRACTICE_RX = re.compile(r'^П(\d)(?!\d)')


def practice_of(path):
    """Метка практики из пути (`.../П5*/data` → `П5`); None, если в пути её нет."""
    for part in Path(path).resolve().parts:
        m = PRACTICE_RX.match(part)
        if m:
            return part[:2]
    return None


def _num(text):
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def _is_int_text(text):
    return bool(re.fullmatch(r'-?\d+', text or ''))


def _csv_read(path):
    with open(path, encoding='utf-8', newline='') as fh:
        reader = csv.reader(fh)
        header = next(reader, [])
        rows = [row for row in reader]
    return header, rows


def _csv_write(path, header, rows):
    """CSV экс§E: UTF-8 без BOM, `\\n`, без индекса."""
    tmp = Path(str(path) + '.tmp')
    with open(tmp, 'w', encoding='utf-8', newline='') as fh:
        writer = csv.writer(fh, lineterminator='\n')
        writer.writerow(header)
        writer.writerows(rows)
    tmp.replace(path)


# ---------------------------------------------------------------- конвертация таблиц

def table_spec(practice, name):
    """Описание миграции файла `name` практики `practice`; None, если файла нет в маппинге."""
    return (TABLES.get(practice) or {}).get(name)


def convert_table(header, rows, spec, practice, start_date=None):
    """Привести одну таблицу к новой схеме: переименования, `day→date`, длинный ключ истины.

    Возвращает `(new_header, new_rows, report)`; report — {'renames','added','dropped','notes'}.
    Значения сохраняются: `day` заменяется производной датой `start_date + (day − 1)` (§B),
    `int`-деньги становятся `float` без потери значения, истина переезжает в длинный формат (§D).
    Таблица, уже приведённая к схеме (старых имён нет), возвращается без изменений — идемпотентность.
    """
    if spec.get('truth_long'):
        return _convert_truth(header, rows, practice)
    rename = dict(spec.get('rename') or {})
    new_header = [rename.get(col, col) for col in header]
    notes = []
    day_to_date = bool(spec.get('day_to_date'))
    if day_to_date:
        if 'day' in header:
            if not start_date:
                raise ValueError('day_to_date: нет start_date (ключ истины start_date или --start-date)')
            if 'date' in new_header:
                raise ValueError('day_to_date: колонка date уже есть')
            new_header = ['date' if col == 'day' else col for col in new_header]
        elif 'date' in new_header:
            # уже сконвертировано: `day` производное и в схеме не хранится, `date` на месте
            day_to_date = False
            notes.append('уже в новой схеме: day→date не нужен')
        else:
            raise ValueError('day_to_date: в таблице нет колонки day')
    money_idx = [i for i, col in enumerate(new_header) if col in schema.MONEY_COLUMNS]
    cast_int = {}
    for i in money_idx:
        vals = [row[i] for row in rows if i < len(row) and row[i] != '']
        if vals and all(_is_int_text(v) for v in vals):
            cast_int[new_header[i]] = True
    new_rows = []
    utc_ts = spec.get('utc_ts')
    for row in rows:
        if len(row) != len(header):
            raise ValueError(f'строка {len(row)} полей вместо {len(header)}')
        out = []
        for i, col in enumerate(header):
            if day_to_date and col == 'day':
                text = row[i]
                if not _is_int_text(text):
                    raise ValueError(f'day={text!r} не целое')
                d = datetime.date.fromisoformat(start_date) + datetime.timedelta(days=int(text) - 1)
                out.append(d.isoformat())
                continue
            cell = row[i]
            if utc_ts and col == 'ts' and cell and not cell.endswith('Z'):
                moment = _ts_moment(cell)
                out.append(moment)
                continue
            if cast_int and rename.get(col, col) in cast_int and cell != '':
                cell = repr(float(cell))
            out.append(cell)
        new_rows.append(out)

    added = [c for c in new_header if c not in header and not (day_to_date and c == 'date')]
    if day_to_date:
        added = added + ['date']
    dropped = [c for c in header if c not in new_header]
    report = {
        'renames': {old: new for old, new in rename.items() if old in header},
        'added': [c for c in added if c != 'date'],
        'dropped': dropped,
        'notes': [_cast_note(cast_int),
                  'ts приведён к YYYY-MM-DDTHH:MM:SSZ (тот же момент UTC)' if utc_ts else ''] + notes,
    }
    _retained(new_rows, header, new_header)
    return new_header, new_rows, report


def _ts_moment(text):
    """§B: `ts` без суффикса Z — тот же момент UTC в каноническом виде `...Z`."""
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?', text or ''):
        raise ValueError(f'ts={text!r} не момент UTC')
    return text.split('.')[0] + 'Z'


def _cast_note(cast_int):
    if not cast_int:
        return ''
    cols = ', '.join(sorted(cast_int))
    return f'int→float64 без потери значения: {cols}'


def _retained(new_rows, header, new_header):
    """§F: удержанные значения равны как числа (иначе исключение — нечего «причёсывать»)."""
    pairs = []
    for i, col in enumerate(header):
        if col not in new_header:
            continue
        j = new_header.index(col)
        pairs.append((i, j))
    for row_n, row in enumerate(new_rows, start=2):
        for i, j in pairs:
            old, new = row[i], row[j]
            if old == new:
                continue
            a, b = _num(old), _num(new)
            if a is None or b is None or a != b:
                raise ValueError(f'строка {row_n}: значение {old!r} → {new!r} изменилось')


def _convert_truth(header, rows, practice):
    """Широкий ключ (`key|parameter, value`) → длинный `scope,key,value,kind,unit` (§D).

    Длинный ключ уже в схеме (`scope,key,value,kind,unit`) — возвращается без изменений:
    `kind`/`unit` из файла остаются источником правды, `start_date` не теряет `unit=date`
    (§B; идемпотентность ENV-37b-fix).
    """
    if list(header) == list(TRUTH_COLUMNS):
        return list(header), [list(row) for row in rows], {
            'renames': {}, 'added': [], 'dropped': [],
            'notes': ['уже в новой схеме: длинный ключ сохранён (kind/unit из файла)'],
        }
    key_col = 'key' if 'key' in header else ('parameter' if 'parameter' in header else None)
    if key_col is None or 'value' not in header:
        raise ValueError(f'truth_long: ожидались колонки key|parameter,value, а есть {header}')
    ki, vi = header.index(key_col), header.index('value')
    meta = TRUTH_META.get(practice) or {}
    new_rows = []
    unknown = set()
    for row in rows:
        key = row[ki]
        kind, unit = meta.get(key, TRUTH_DEFAULT)
        if key not in meta:
            unknown.add(key)
        new_rows.append(['global', key, row[vi], kind, unit])
    report = {
        'renames': {}, 'added': ['scope', 'kind', 'unit'],
        'dropped': [c for c in header if c not in ('key', 'value', 'parameter')],
        'notes': [(f'kind/unit из умолчания {TRUTH_DEFAULT} (домен — 37b): ' + ', '.join(sorted(unknown)))
                  if unknown else ''],
    }
    return list(TRUTH_COLUMNS), new_rows, report


# ---------------------------------------------------------------- каталог целиком

def convert_dir(src, practice=None, start_date=None):
    """Конвертировать `src` в памяти. Возвращает {'practice','files','tables','metric','errors'}.

    `files` — отчёты по файлам, `tables` — {имя: (header, rows)} в новой схеме,
    `metric` — {файл: метрика} из маппинга (объявление §A для `--check`),
    `errors` — нарушения миграции (нет маппинга, нет start_date и т.п.).
    """
    src = Path(src)
    practice = practice or practice_of(src)
    out = {'practice': practice, 'files': [], 'tables': {}, 'metric': {}, 'errors': []}
    if practice is None:
        out['errors'].append(f'{src}: не удалось определить практику (--practice Пn)')
        return out
    if practice in EXCLUDED:
        out['errors'].append(f'{practice}: исключение — {EXCLUDED[practice]}')
        return out
    if practice not in TABLES:
        out['errors'].append(f'{practice}: нет маппинга миграции')
        return out
    names = sorted(p.name for p in src.glob('*.csv'))
    if not names:
        out['errors'].append(f'{src}: нет CSV')
        return out
    start_date = start_date or _start_date_from_truth(src, practice)
    for name in names:
        spec = table_spec(practice, name)
        if spec is None:
            out['errors'].append(f'{name}: файла нет в маппинге практики {practice}')
            continue
        if spec.get('metric'):
            out['metric'].update(spec['metric'])
        header, rows = _csv_read(src / name)
        try:
            new_header, new_rows, report = convert_table(header, rows, spec, practice, start_date)
        except ValueError as exc:
            out['errors'].append(f'{name}: {exc}')
            continue
        out['tables'][name] = (new_header, new_rows)
        out['files'].append({'name': name, 'role': spec['role'], 'rows': len(new_rows),
                             'before': header, 'after': new_header, **report})
    return out


def _start_date_from_truth(src, practice):
    """§B: `start_date` — строка ключа истины (`key="start_date"`, `unit="date"`), если она есть."""
    for name in sorted(p.name for p in Path(src).glob('truth*.csv')):
        header, rows = _csv_read(Path(src) / name)
        key_col = 'key' if 'key' in header else ('parameter' if 'parameter' in header else None)
        if key_col is None or 'value' not in header:
            continue
        ki, vi = header.index(key_col), header.index('value')
        for row in rows:
            if row[ki] == 'start_date' and schema.is_date(row[vi]):
                return row[vi]
    return None


def _seed_from_truth(converted, truth_name):
    """`data_seed` из ключа истины `seed` (старые файлы его хранят); иначе 0."""
    if not truth_name:
        return 0
    header, rows = converted['tables'][truth_name]
    if 'key' not in header or 'value' not in header:
        return 0
    ki, vi = header.index('key'), header.index('value')
    for row in rows:
        if row[ki] == 'seed':
            num = _num(row[vi])
            if num is not None and num == int(num):
                return int(num)
    return 0


def check_dir(src, practice=None, start_date=None, out=None):
    """`--check`: отчёт по каталогу без записи в него. Возвращает {'practice','files','violations','errors'}.

    Конвертация идёт в памяти, валидатор работает по временному каталогу: `data/` практики
    не меняется ни одним байтом. Объявление метрики (§A) берётся из маппинга и из уже
    существующего `data/manifest.json` — поэтому повторный `--check` на сконвертированных
    данных даёт 0 нарушений (идемпотентность ENV-37b-fix).
    """
    src = Path(src)
    converted = convert_dir(src, practice, start_date)
    existing = schema.load_manifest(src) or {}
    metric = dict(existing.get('metric') or {})
    metric.update(converted.get('metric') or {})
    result = {'practice': converted['practice'], 'files': converted['files'],
              'errors': list(converted['errors']), 'violations': [],
              'metric': metric, 'manifest_present': bool(existing)}
    if converted['tables']:
        grain = {f['name']: f['role'] for f in converted['files']}
        truth = next((n for n in converted['tables'] if n.startswith('truth')), None)
        seed = _seed_from_truth(converted, truth)
        with tempfile.TemporaryDirectory(prefix='schema-check-') as tmp:
            for name, (header, rows) in converted['tables'].items():
                _csv_write(Path(tmp) / name, header, rows)
            manifest = schema.manifest_for_dir(tmp, converted['practice'], grain, seed,
                                               truth_file=truth, metric=metric or None)
            result['violations'] = schema.validate_practice_data(tmp, manifest)
        result['data_seed'] = seed
    if out is not None:
        _print_check(result, out)
    return result


def _print_check(result, out=sys.stdout, examples=2):
    """Отчёт `--check`: таблицы и нарушения схемы, сгруппированные по (код, файл, колонка)."""
    practice = result['practice'] or '?'
    print(f'practice {practice}', file=out)
    for f in result['files']:
        parts = [f'{f["name"]} → {f["role"]}', f'строк {f["rows"]}']
        if f['renames']:
            parts.append('переименовано: ' + ', '.join(f'{a}→{b}' for a, b in f['renames'].items()))
        if f['added']:
            parts.append('добавлено: ' + ', '.join(f['added']))
        if f['dropped']:
            parts.append('убрано: ' + ', '.join(f['dropped']))
        parts += [n for n in f['notes'] if n]
        print('  ' + '; '.join(parts), file=out)
    for err in result['errors']:
        print(f'  ошибка миграции: {err}', file=out)
    if not result['errors']:
        metric = result.get('metric') or {}
        shown = ', '.join(f'{file}→{column}' for file, column in sorted(metric.items()))
        origin = 'прочитан' if result.get('manifest_present') else 'нет — data_seed в проверке'
        print(f'  manifest: {schema.MANIFEST_NAME} {origin}'
              + (f'; метрики из манифеста: {shown}' if shown else '')
              + (f'; data_seed {result.get("data_seed")}' if not result.get('manifest_present') else ''),
              file=out)
    groups = {}
    for v in result['violations']:
        groups.setdefault((v['code'], v['file'], v['column']), []).append(v)
    for (code, file, column), items in groups.items():
        where = file or '—'
        if column:
            where += f'.{column}'
        shown = items[:examples]
        rows = ', '.join(str(v['row']) for v in shown if v['row'] is not None)
        tail = f' (строки {rows})' if rows else ''
        more = f' … ещё {len(items) - len(shown)}' if len(items) > len(shown) else ''
        print(f'  [{code}] {where}: {shown[0]["message"]} — {len(items)} шт.{tail}{more}', file=out)
    print(f'итог {practice}: файлов {len(result["files"])}, '
          f'нарушений {len(result["violations"])}, ошибок миграции {len(result["errors"])}', file=out)


# ---------------------------------------------------------------- контрольные суммы

def stats(header, rows):
    """Канонические статистики таблицы: строки; по колонкам сумма/среднее (числа) или число значений."""
    out = {'rows': float(len(rows))}
    for i, col in enumerate(header):
        vals = [row[i] for row in rows if i < len(row)]
        filled = [v for v in vals if v != '']
        nums = [_num(v) for v in filled]
        if filled and all(n is not None for n in nums):
            out[f'{col}:n'] = float(len(nums))
            out[f'{col}:sum'] = float(sum(nums))
            out[f'{col}:mean'] = float(sum(nums) / len(nums))
        else:
            out[f'{col}:n'] = float(len(filled))
            out[f'{col}:distinct'] = float(len(set(filled)))
    return out


def compare_stats(before, after, max_diff=MAX_DIFF):
    """Расхождения статистик до/после: список строк; пусто — числа не изменились (§F)."""
    problems = []
    for key in sorted(before):
        b = before[key]
        if key not in after:
            problems.append(f'{key}: метрики нет после конвертации')
            continue
        a = after[key]
        if key == 'rows' or key.endswith(':n') or key.endswith(':distinct'):
            if int(a) != int(b):
                problems.append(f'{key}: {int(b)} → {int(a)}')
            continue
        scale = max(1.0, abs(b), abs(a))
        if abs(a - b) > max_diff * scale:
            problems.append(f'{key}: {b!r} → {a!r} (расхождение > {max_diff:g})')
    return problems


def diff_dirs(before_dir, after_dir, practice=None, start_date=None):
    """`--diff`: старый каталог (в памяти приведён к новой схеме) против нового.

    Возвращает {'problems': [...], 'tables': [{'name','stats_before','stats_after','problems'}]};
    `problems` непусто, если строки/значения/статистики разошлись.
    """
    before_dir, after_dir = Path(before_dir), Path(after_dir)
    converted = convert_dir(before_dir, practice or practice_of(after_dir), start_date)
    result = {'practice': converted['practice'], 'problems': list(converted['errors']), 'tables': []}
    for f in converted['files']:
        name = f['name']
        after_path = after_dir / name
        if not after_path.is_file():
            result['problems'].append(f'{name}: нет файла после конвертации')
            continue
        a_header, a_rows = _csv_read(after_path)
        b_header, b_rows = converted['tables'][name]
        if a_header != b_header:
            result['problems'].append(f'{name}: шапка {a_header} ≠ ожидаемой {b_header}')
            continue
        s_before = stats(b_header, b_rows)
        s_after = stats(a_header, a_rows)
        problems = compare_stats(s_before, s_after)
        result['problems'] += [f'{name}: {p}' for p in problems]
        result['tables'].append({'name': name, 'stats_before': s_before,
                                 'stats_after': s_after, 'problems': problems})
    return result


def apply_dir(src, practice=None, start_date=None, out=sys.stdout):
    """`--apply`: переписать `data/` в новой схеме; расхождение чисел → откат.

    Возвращает {'applied': [имя], 'problems': [...]}; problems непусто — файлы восстановлены.
    """
    src = Path(src)
    converted = convert_dir(src, practice, start_date)
    if converted['errors'] or not converted['tables']:
        return {'applied': [], 'problems': list(converted['errors']) or ['нечего конвертировать']}
    original = {name: (src / name).read_bytes() for name in converted['tables']}
    try:
        for name, (header, rows) in converted['tables'].items():
            _csv_write(src / name, header, rows)
        problems = []
        for f in converted['files']:
            name = f['name']
            a_header, a_rows = _csv_read(src / name)
            b_header, b_rows = converted['tables'][name]
            if a_header != b_header:
                problems.append(f'{name}: шапка после записи {a_header} ≠ {b_header}')
                continue
            problems += [f'{name}: {p}'
                         for p in compare_stats(stats(b_header, b_rows), stats(a_header, a_rows))]
    except Exception:
        _restore(src, original)
        raise
    if problems:
        _restore(src, original)
        return {'applied': [], 'problems': problems}
    applied = sorted(converted['tables'])
    print(f'apply {converted["practice"]}: переписано {len(applied)} файлов, '
          f'чисел изменено 0 (допуск {MAX_DIFF:g})', file=out)
    for f in converted['files']:
        print(f'  {f["name"]} → {f["role"]}: строк {f["rows"]}'
              + ('; ' + ', '.join(f'{a}→{b}' for a, b in f['renames'].items()) if f['renames'] else ''),
              file=out)
    return {'applied': applied, 'problems': []}


def _restore(src, original):
    for name, data in original.items():
        (src / name).write_bytes(data)


# ---------------------------------------------------------------- CLI

def _check_paths(path, out=sys.stdout):
    """`--check` по каталогу `data/` или по корню курса (все практики П1…П7)."""
    path = Path(path)
    if (path / schema.MANIFEST_NAME).is_file() or list(path.glob('*.csv')):
        res = check_dir(path, out=out)
        return [res]
    results = []
    for folder in sorted(p for p in path.iterdir() if p.is_dir() and PRACTICE_RX.match(p.name)):
        practice = folder.name[:2]
        data = folder / 'data'
        if not data.is_dir():
            print(f'practice {practice}', file=out)
            print(f'  нет data/: {EXCLUDED.get(practice, "не практика с данными")}', file=out)
            print(f'итог {practice}: файлов 0, нарушений 0, ошибок миграции 0', file=out)
            continue
        results.append(check_dir(data, practice, out=out))
    return results


def _cli(argv):
    parser = argparse.ArgumentParser(prog='schema_convert.py',
                                     description='Конвертер данных практик в единую схему ENV-37')
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--check', metavar='DIR', help='проверить, ничего не писать')
    group.add_argument('--apply', metavar='DIR', help='переписать data/ в новой схеме')
    group.add_argument('--diff', nargs=2, metavar=('BEFORE', 'AFTER'),
                       help='сравнить статистики старого и нового каталогов')
    parser.add_argument('--practice', help='метка практики (П1…П7); по умолчанию из пути')
    parser.add_argument('--start-date', help='YYYY-MM-DD для day→date, если ключа start_date нет')
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding='utf-8')

    if args.check:
        results = _check_paths(args.check)
        bad = sum(len(r['violations']) + len(r['errors']) for r in results)
        return 1 if bad else 0
    if args.apply:
        res = apply_dir(args.apply, args.practice, args.start_date)
        for p in res['problems']:
            print(f'  ошибка: {p}')
        return 1 if res['problems'] else 0
    before, after = args.diff
    res = diff_dirs(before, after, args.practice, args.start_date)
    print(f'diff {res["practice"]}: таблиц {len(res["tables"])}')
    for t in res['tables']:
        print(f'  {t["name"]}: строк {int(t["stats_after"]["rows"])}, '
              f'метрик {len(t["stats_after"])}, расхождений {len(t["problems"])}')
    for p in res['problems']:
        print(f'  расхождение: {p}')
    return 1 if res['problems'] else 0


if __name__ == '__main__':
    raise SystemExit(_cli(sys.argv[1:]))
