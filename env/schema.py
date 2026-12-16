"""Единая схема данных практик — закрытые списки и валидатор (specs/ENV-37.md §A–D, ENV-37a).

Только stdlib. Модуль — единственный источник правды о формате `data/` практики:
  * роли таблиц (`grain` манифеста) — девять закрытых ролей §A;
  * словарь колонок (имя → тип, единица, семантика) — §«Словарь колонок»;
  * правила времени (§B), отсутствия значения (§C), истины (§D);
  * формат манифеста `practice-data/1` (§E) и его построитель `manifest_for_dir`;
  * валидатор `validate_practice_data(dir_path, manifest)` → список ошибок.

Конвертер старых файлов лежит отдельно (`env/schema_convert.py`): здесь только чтение и проверка.
Валидатор не бросает исключений на нарушения данных: он возвращает список словарей
`{'code','file','column','row','message'}` — путь к файлу, колонка и номер строки CSV (1 — шапка).

Панель магазин-день и паспорт магазина (ENV-37d-fix). Спека §A объявляет: «`lines`/`panel` добавляет
37d». Роль `panel` — панель точка-день (`store_id,date` + метрики из словаря: `revenue_rub`,
`customers`); снимком не является, `date` обязателен и проверяется по §B. Паспорт магазина (`legend`
П3) несёт ковариаты точки до воздействия — `store_type`, `assortment` (формат/ассортимент, строка),
`competition_distance` (метры до конкурента, целое), `promo2` (участие в постоянной акции, 0/1) —
они внесены в словарь и в `allowed` роли `legend`. Ключ `(store_id, date)` панели уникален — это
требование данных, а не формата, и проверяется тестами практики, не валидатором.

Метрика без денег (ENV-37b-fix). У роли `obs` обязательна `revenue_rub`, но у П6 `users.csv` денег
нет по построению: это конверсия без выручки (аудит `reports/audit-practices-data.md`). Выдумывать
суммы запрещено, поэтому таблица объявляет свою метрику в манифесте — `"metric": {"users.csv":
"converted"}` — и тогда `revenue_rub` для этой таблицы не обязателен, а `converted` остаётся
обязательным. Объявление проверяется: роль без метрик, метрика вне §A и метрика, которой нет
в файле, — ошибки (`metric.role`, `metric.unknown`, `column.metric`). Без объявления действует
прежнее требование §A: `revenue_rub` обязателен. Валидатор объявления не угадывает.
"""
import csv
import hashlib
import json
import re
from pathlib import Path

SCHEMA_ID = 'practice-data/1'
MANIFEST_NAME = 'manifest.json'
TIMEZONE = 'UTC'

# ---------------------------------------------------------------- §A: роли таблиц

# Роль → обязательные колонки и допустимые сверх обязательных (закрытый список, §A).
ROLES = {
    'assign': {
        'required': ('user_id', 'group', 'date'),
        'allowed': ('platform', 'app_version', 'user_agent'),
        'what': 'назначение пользователя',
    },
    'assign_cluster': {
        'required': ('store_id', 'group'),
        'allowed': (),
        'what': 'назначение точки',
    },
    'obs': {
        'required': ('user_id', 'group', 'date', 'converted', 'revenue_rub'),
        'allowed': ('cancelled', 'payment_error', 'checkout_time_sec'),
        'what': 'пользователь-день',
    },
    'obs_cluster': {
        'required': ('order_id', 'store_id'),
        'allowed': ('delivery_min',),
        'what': 'заказ в кластере',
    },
    # ENV-37d-fix: панель точка-день (П3 `sales.csv`): дата по §B обязательна, метрики — из словаря.
    'panel': {
        'required': ('store_id', 'date'),
        'allowed': ('revenue_rub', 'customers'),
        'what': 'панель точка-день',
    },
    'events': {
        'required': ('user_id', 'ts', 'event', 'amount_rub'),
        'allowed': (),
        'what': 'событие',
    },
    'pre': {
        'required': ('user_id', 'pre_revenue_rub_1', 'pre_revenue_rub_2'),
        'allowed': (),
        'what': 'ковариаты до старта',
    },
    'plan': {
        'required': ('parameter', 'value', 'unit', 'fixed_on'),
        'allowed': (),
        'what': 'план до данных',
    },
    'legend': {
        'required': ('store_id', 'in_pool', 'business_list'),
        # ENV-37d-fix: паспорт магазина — ковариаты точки до воздействия (П3 `stores.csv`).
        'allowed': ('store_type', 'assortment', 'competition_distance', 'promo2'),
        'what': 'снимок пула точек',
    },
    'truth': {
        'required': ('scope', 'key', 'value', 'kind', 'unit'),
        'allowed': (),
        'what': 'ключ истины',
    },
}

# Роли, где зерно — снимок без времени (§B): `date`/`ts` не выводятся из имени таблицы.
SNAPSHOT_ROLES = ('assign_cluster', 'pre', 'plan', 'legend')

# Роли с метрикой из манифеста: какие метрики словаря роль вправе объявить (`§A`).
OBS_METRICS = ('converted',)
OBS_CLUSTER_METRICS = ('delivery_min',)
# Роль → метрики, которые она вправе объявить в манифесте (ENV-37b-fix: `obs` без денег).
METRICS_BY_ROLE = {'obs': OBS_METRICS, 'obs_cluster': OBS_CLUSTER_METRICS}

# Роли наблюдения (§D): в них не бывает колонок истины и значений, равных ключу.
OBSERVATION_ROLES = ('assign', 'obs', 'obs_cluster', 'panel', 'events', 'pre', 'plan', 'legend')

# ---------------------------------------------------------------- словарь колонок

# имя: (тип, единица, семантика) — закрытый словарь §«Словарь колонок».
COLUMNS = {
    'user_id': ('int64', '—', 'пользователь (единица рандомизации)'),
    'order_id': ('int64', '—', 'заказ'),
    'store_id': ('str', '—', 'точка (единица кластерной рандомизации)'),
    'group': ('str', '—', 'A/B, единственное имя группы'),
    'date': ('str', 'день', 'YYYY-MM-DD, день строки (= день назначения в assign)'),
    'ts': ('str', 'секунда UTC', 'YYYY-MM-DDTHH:MM:SSZ, только в events'),
    'converted': ('int8', '0/1', 'покупка/бронь строки (в П4 — бывший booked)'),
    'cancelled': ('int8', '0/1', 'отмена'),
    'payment_error': ('int8', '0/1', 'ошибка оплаты'),
    'in_pool': ('int8', '0/1', 'точка в пуле'),
    'business_list': ('int8', '0/1', 'точка в списке директора'),
    'checkout_time_sec': ('float64', 'секунда', 'время оформления'),
    'delivery_min': ('float64', 'минута', 'время доставки'),
    'revenue_rub': ('float64', '₽', 'выручка строки'),
    'amount_rub': ('float64', '₽', 'сумма события (2 знака); пусто ⇔ event ≠ purchase'),
    'pre_revenue_rub_1': ('float64', '₽', 'выручка за 1-е окно до старта'),
    'pre_revenue_rub_2': ('float64', '₽', 'выручка за 2-е окно до старта'),
    'event': ('str', '—', 'exposure / purchase / support_ticket'),
    'platform': ('str', '—', 'признак до воздействия'),
    'app_version': ('str', '—', 'признак до воздействия'),
    'user_agent': ('str', '—', 'признак до воздействия'),
    # ENV-37d-fix: панель и паспорт точки (П3). Типы — по фактическим значениям `data/` П3.
    'customers': ('int64', 'покупатель', 'число покупателей точки за день (панель; > 0 в открытый день)'),
    'store_type': ('str', '—', 'формат точки (passport): a / b / c / d'),
    'assortment': ('str', '—', 'ассортимент точки: a / b / c'),
    'competition_distance': ('int64', 'метр', 'расстояние до ближайшего конкурента (паспорт точки)'),
    'promo2': ('int8', '0/1', 'точка участвует в постоянной акции Promo2 (паспорт точки)'),
    'parameter': ('str', '—', 'параметр плана'),
    'value': ('float', '—', 'значение параметра плана / истины'),
    'unit': ('str', '—', 'единица'),
    'fixed_on': ('str', '—', 'дата фиксации плана'),
    'scope': ('str', '—', 'global или id сущности (store_id)'),
    'key': ('str', '—', 'имя ключа истины'),
    'kind': ('str', '—', 'param/realised/plan/count/rate/pvalue/threshold/seed'),
}

# Закрытые множества значений словаря.
GROUPS = ('A', 'B')
EVENTS = ('exposure', 'purchase', 'support_ticket')
TRUTH_KINDS = ('param', 'realised', 'plan', 'count', 'rate', 'pvalue', 'threshold', 'seed')
TRUTH_UNITS = ('—', '₽', 'п.п.', 'доля', 'секунда', 'минута', 'пользователь', 'заказ', 'date')

# Колонки-деньги (float64, экспонента допустима, repr-точность).
MONEY_COLUMNS = ('revenue_rub', 'amount_rub', 'pre_revenue_rub_1', 'pre_revenue_rub_2')
# Колонки-счётчики (int8: 0/1).
FLAG_COLUMNS = ('converted', 'cancelled', 'payment_error', 'in_pool', 'business_list', 'promo2')
# Колонки-id: числа, но суммы/средние по ним не считаются.
ID_COLUMNS = ('user_id', 'order_id')

# ---------------------------------------------------------------- §B: время

DATE_RX = re.compile(r'^\d{4}-\d{2}-\d{2}$')
TS_RX = re.compile(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$')

# ---------------------------------------------------------------- §C: отсутствие значения

# Пустое поле — `,,`. Эти токены вместо пустоты запрещены (ENV-155).
EMPTY_TOKENS = ('NaN', 'nan', 'None', 'none', 'NA', 'N/A', 'null', '-')
# Единственная колонка, где пустота законна (§C).
OPTIONAL_EMPTY = {('events', 'amount_rub')}

# ---------------------------------------------------------------- §D: имена, запрещённые детектором

# Точные имена (детектор, не соглашение).
FORBIDDEN_NAMES = (
    'variant', 'day', 'assign_date', 'revenue', 'amount', 'store', 'booked', 'week',
    'is_treatment', 'DATE',
)
# Шаблоны запрещённых имён (истина не живёт в данных наблюдения).
FORBIDDEN_RX = tuple(re.compile(p) for p in (
    r'^.*_uplift$', r'^true_.*$', r'^theta_.*$', r'^stockout_if_treated$', r'^params$', r'^seed$',
))

# Словарь закрытого списка «истины в данных» (§D) — для сообщений.
TRUTH_COLUMN_NAMES = ('*_uplift', 'stockout_if_treated', 'theta_*', 'true_*', 'params', 'seed')


def forbidden_reason(name):
    """`name` запрещён детектором → причина; иначе None."""
    if name in FORBIDDEN_NAMES:
        return f'запрещённое имя {name!r} (закрытый список §D)'
    for rx in FORBIDDEN_RX:
        if rx.match(name):
            return f'запрещённое имя {name!r} по шаблону {rx.pattern!r}'
    return None


def is_date(text):
    """`text` — `YYYY-MM-DD` и существует как дата."""
    if not DATE_RX.match(text or ''):
        return False
    try:
        import datetime
        datetime.date.fromisoformat(text)
    except ValueError:
        return False
    return True


def is_ts(text):
    """`text` — `YYYY-MM-DDTHH:MM:SSZ` и существует как момент UTC."""
    if not TS_RX.match(text or ''):
        return False
    import datetime
    try:
        datetime.datetime.strptime(text, '%Y-%m-%dT%H:%M:%SZ')
    except ValueError:
        return False
    return True


def is_monday(text):
    """`text` — `YYYY-MM-DD` понедельника (ISO-8601, пн–вс)."""
    if not is_date(text):
        return False
    import datetime
    return datetime.date.fromisoformat(text).isoweekday() == 1


# ---------------------------------------------------------------- чтение CSV

def read_table(path):
    """`(header, rows)` CSV: header — список имён, rows — список списков значений (как в файле)."""
    with open(path, encoding='utf-8', newline='') as fh:
        reader = csv.reader(fh)
        header = next(reader, [])
        rows = [row for row in reader]
    return header, rows


def _sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b''):
            h.update(chunk)
    return h.hexdigest()


def _as_float(text):
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def _is_int(text):
    try:
        int(text)
    except (TypeError, ValueError):
        return False
    return True


# ---------------------------------------------------------------- манифест §E

def manifest_for_dir(dir_path, practice, grain, data_seed, truth_file=None, metric=None, dgp=None):
    """Собрать манифест `practice-data/1` по фактическим файлам каталога.

    `grain` — {имя файла: роль} §A; `truth_file` — `truth*.csv` (по умолчанию первый такой файл);
    `metric` — {файл: колонка-метрика} §A: для `obs_cluster` по умолчанию `delivery_min`,
    для `obs` объявляется явно (`{"users.csv": "converted"}` — конверсия без выручки, ENV-37b-fix);
    `dgp` — {path, sha256} общего генератора (`practice-kit/domains/<domain>/dgp.py`, ENV-34b), если есть.
    Значений истины в манифесте нет: только имя файла, строки и sha256 (§E).
    """
    dir_path = Path(dir_path)
    names = sorted(p.name for p in dir_path.glob('*.csv'))
    truth_file = truth_file or next((n for n in names if n.startswith('truth')), None)
    tables = []
    for name in names:
        if name == truth_file:
            continue
        header, rows = read_table(dir_path / name)
        tables.append({
            'name': name,
            'rows': len(rows),
            'sha256': _sha256(dir_path / name),
            'columns': header,
        })
    manifest = {
        'practice': practice,
        'schema': SCHEMA_ID,
        'data_seed': data_seed,
        'timezone': TIMEZONE,
        'grain': {name: role for name, role in grain.items()},
        'tables': tables,
    }
    if truth_file:
        header, rows = read_table(dir_path / truth_file)
        manifest['truth'] = {'file': truth_file, 'rows': len(rows), 'sha256': _sha256(dir_path / truth_file)}
        manifest['grain'].setdefault(truth_file, 'truth')
    if metric:
        manifest['metric'] = dict(metric)
    if dgp:
        manifest['dgp'] = dict(dgp)
    return manifest


def save_manifest(manifest, dir_path):
    """Записать `data/manifest.json` (§E): UTF-8, `\\n`, без значений истины."""
    path = Path(dir_path) / MANIFEST_NAME
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=1, sort_keys=False) + '\n',
                    encoding='utf-8', newline='\n')
    return path


def load_manifest(dir_path):
    """Манифест из `dir_path/manifest.json`; None, если файла нет. Не JSON — ValueError."""
    path = Path(dir_path) / MANIFEST_NAME
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding='utf-8'))


# ---------------------------------------------------------------- валидатор

class _Errors:
    """Список ошибок валидатора: `{'code','file','column','row','message'}`."""

    def __init__(self):
        self.items = []

    def add(self, code, message, file='', column='', row=None):
        self.items.append({'code': code, 'file': file, 'column': column, 'row': row,
                           'message': message})

    def __bool__(self):
        return bool(self.items)


def validate_practice_data(dir_path, manifest):
    """Проверить каталог `data/` практики по схеме §A–D и манифесту §E.

    Возвращает список ошибок (пустой список — данные соответствуют схеме). Не бросает
    исключений на нарушения данных; отсутствие каталога/манифеста — тоже ошибка списка.
    """
    dir_path = Path(dir_path)
    errors = _Errors()
    if not dir_path.is_dir():
        errors.add('dir.missing', f'каталог данных не найден: {dir_path}')
        return errors.items
    _check_manifest(errors, manifest, dir_path)
    files = sorted(p.name for p in dir_path.glob('*.csv'))
    if not files:
        errors.add('dir.empty', f'в каталоге нет CSV: {dir_path}')
        return errors.items

    grain = (manifest or {}).get('grain') or {}
    truth_file = ((manifest or {}).get('truth') or {}).get('file')
    metric = ((manifest or {}).get('metric') or {})
    tables = (manifest or {}).get('tables') or []
    by_name = {t.get('name'): t for t in tables if isinstance(t, dict)}

    for name in files:
        role = grain.get(name)
        if role is None:
            if name == truth_file:
                role = 'truth'
            else:
                errors.add('table.undeclared',
                           f'{name}: таблица не объявлена в grain манифеста', file=name)
                continue
        if role not in ROLES:
            errors.add('role.unknown', f'{name}: роль {role!r} вне §A', file=name)
            continue
        if name.startswith('truth') != (role == 'truth'):
            errors.add('truth.location',
                       f'{name}: роль {role!r} и носитель истины `truth*.csv` расходятся', file=name)
        if name in by_name:
            entry = by_name[name]
            header, rows = read_table(dir_path / name)
            if entry.get('rows') != len(rows):
                errors.add('manifest.rows',
                           f'{name}: строк в манифесте {entry.get("rows")}, в файле {len(rows)}',
                           file=name)
            if entry.get('sha256') and entry.get('sha256') != _sha256(dir_path / name):
                errors.add('manifest.sha256', f'{name}: sha256 в манифесте не совпадает с файлом',
                           file=name)
            if entry.get('columns') is not None and list(entry['columns']) != header:
                errors.add('manifest.columns',
                           f'{name}: колонки в манифесте {entry["columns"]} ≠ {header}', file=name)
        elif name != truth_file:
            errors.add('manifest.table', f'{name}: таблицы нет в списке tables манифеста', file=name)
    for t in tables:
        if isinstance(t, dict) and t.get('name') and t['name'] not in files:
            errors.add('manifest.missing_file',
                       f'{t["name"]}: объявлена в манифесте, но файла нет', file=t['name'])
    if truth_file and truth_file not in files:
        errors.add('truth.missing', f'{truth_file}: файл истины объявлен, но отсутствует', file=truth_file)
    for name in metric:
        if name not in files:
            errors.add('manifest.metric',
                       f'{name}: метрика объявлена в манифесте, но таблицы нет в каталоге', file=name)

    truth_values = []
    for name in files:
        role = grain.get(name) or ('truth' if name == truth_file else None)
        if role in OBSERVATION_ROLES or role == 'truth':
            header, rows = read_table(dir_path / name)
            truth_values += _check_table(errors, dir_path, name, role, header, rows, metric)
    _check_truth_leak(errors, dir_path, files, grain, truth_file, truth_values)
    return errors.items


def _check_manifest(errors, manifest, dir_path):
    """§E: `data/manifest.json` есть и построен по формату `practice-data/1`."""
    if manifest is None:
        errors.add('manifest.missing', f'нет {MANIFEST_NAME}: схема данных не объявлена')
        return
    if not isinstance(manifest, dict):
        errors.add('manifest.type', 'манифест не словарь')
        return
    if manifest.get('schema') != SCHEMA_ID:
        errors.add('manifest.schema',
                   f'schema {manifest.get("schema")!r} ≠ {SCHEMA_ID!r}')
    practice = manifest.get('practice')
    if not isinstance(practice, str) or not practice.strip():
        errors.add('manifest.practice', 'practice не непустая строка')
    seed = manifest.get('data_seed')
    if not isinstance(seed, int) or isinstance(seed, bool) or seed < 0:
        errors.add('manifest.data_seed', f'data_seed {seed!r} не целое ≥ 0 (§E)')
    if manifest.get('timezone') != TIMEZONE:
        errors.add('manifest.timezone', f'timezone {manifest.get("timezone")!r} ≠ {TIMEZONE!r} (§B)')
    if not isinstance(manifest.get('grain'), dict):
        errors.add('manifest.grain', 'grain не словарь {файл: роль}')
    for name, role in (manifest.get('grain') or {}).items():
        if role not in ROLES:
            errors.add('manifest.grain_role', f'{name}: роль {role!r} вне §A', file=name)
    if not isinstance(manifest.get('tables'), list):
        errors.add('manifest.tables', 'tables не список')
    metric = manifest.get('metric')
    if metric is not None:
        if not isinstance(metric, dict):
            errors.add('manifest.metric', 'metric не словарь {файл: колонка-метрика} (§A)')
        else:
            for file, column in metric.items():
                if not isinstance(file, str) or not file.strip() \
                        or not isinstance(column, str) or not column.strip():
                    errors.add('manifest.metric',
                               f'metric[{file!r}] = {column!r}: нужны непустые строки (§A)',
                               file=file if isinstance(file, str) else '')
    truth = manifest.get('truth')
    if not isinstance(truth, dict) or not truth.get('file'):
        errors.add('manifest.truth', 'truth не объявлен: нет {file, rows, sha256} (§E)')


def _check_table(errors, dir_path, name, role, header, rows, metric):
    """Проверить одну таблицу; вернуть числа её колонки `value` (для истины) — иначе []."""
    req = list(ROLES[role]['required'])
    allowed = list(ROLES[role]['allowed'])
    # Объявленная в манифесте метрика (§A): `obs_cluster` — обязательная, `obs` — снимает деньги.
    declared = (metric or {}).get(name)
    if declared is not None:
        role_metrics = METRICS_BY_ROLE.get(role)
        if not role_metrics:
            errors.add('metric.role',
                       f'{name} ({role}): манифест объявляет метрику {declared!r} у роли без метрик §A',
                       file=name, column=declared)
        elif declared not in role_metrics:
            errors.add('metric.unknown',
                       f'{name} ({role}): метрика {declared!r} вне {role_metrics} (§A)',
                       file=name, column=declared)
        elif declared not in header:
            errors.add('column.metric',
                       f'{name} ({role}): объявленной метрики {declared!r} нет в файле',
                       file=name, column=declared)
        elif role == 'obs':
            # ENV-37b-fix: конверсионная метрика без выручки объявлена явно — `revenue_rub`
            # для этой таблицы не обязателен (денег в данных нет по построению, не выдумываем).
            req = [c for c in req if c != 'revenue_rub']
            allowed = allowed + ['revenue_rub']
    elif role == 'obs_cluster':
        metric_col = next((c for c in OBS_CLUSTER_METRICS if c in header), None)
        if metric_col is None:
            errors.add('column.metric',
                       f'{name} (obs_cluster): нет метрики из манифеста (допустимо: {OBS_CLUSTER_METRICS})',
                       file=name)
        else:
            declared = metric_col

    # Заголовок: запрещённые имена, словарь, обязательные/лишние колонки.
    seen = set()
    for col in header:
        reason = forbidden_reason(col)
        if reason:
            errors.add('column.forbidden', f'{name}: колонка {col!r}: {reason}', file=name, column=col)
        if col in seen:
            errors.add('column.duplicate', f'{name}: колонка {col!r} повторяется', file=name, column=col)
        seen.add(col)
        if col not in COLUMNS and not reason:
            errors.add('column.unknown', f'{name}: колонка {col!r} вне словаря §«Словарь колонок»',
                       file=name, column=col)
    for col in req:
        if col not in header:
            errors.add('column.required', f'{name} ({role}): нет обязательной колонки {col!r}',
                       file=name, column=col)
    extra = [c for c in header if c not in req and c not in allowed]
    for col in extra:
        if role == 'obs_cluster' and col in OBS_CLUSTER_METRICS:
            continue
        errors.add('column.extra', f'{name} ({role}): колонка {col!r} не разрешена ролью §A',
                   file=name, column=col)

    idx = {c: i for i, c in enumerate(header)}
    amount_idx = idx.get('amount_rub')
    converted_idx = idx.get('converted')
    revenue_idx = idx.get('revenue_rub')
    cancelled_idx = idx.get('cancelled')
    event_idx = idx.get('event')
    date_idx = idx.get('date')
    ts_idx = idx.get('ts')
    group_idx = idx.get('group')

    for n, row in enumerate(rows, start=2):                     # 1 — шапка, 2 — первая строка
        if len(row) != len(header):
            errors.add('row.width', f'{name}: в строке {len(row)} полей вместо {len(header)}',
                       file=name, row=n)
            continue
        for col in header:
            cell = row[idx[col]]
            if cell in EMPTY_TOKENS and (role, col) not in OPTIONAL_EMPTY:
                errors.add('value.empty_token',
                           f'{name}.{col}: пустота записана как {cell!r} (нужно пустое поле `,,` §C)',
                           file=name, column=col, row=n)
            if (role, col) not in OPTIONAL_EMPTY and cell == '' and col in COLUMNS:
                errors.add('value.empty', f'{name}.{col}: пустое поле запрещено (§C)',
                           file=name, column=col, row=n)
        if date_idx is not None:
            cell = row[date_idx]
            if cell and not is_date(cell):
                errors.add('time.date', f'{name}.date: {cell!r} не YYYY-MM-DD (§B)',
                           file=name, column='date', row=n)
        if ts_idx is not None:
            cell = row[ts_idx]
            if cell and not is_ts(cell):
                errors.add('time.ts', f'{name}.ts: {cell!r} не YYYY-MM-DDTHH:MM:SSZ (§B)',
                           file=name, column='ts', row=n)
        if group_idx is not None:
            cell = row[group_idx]
            if cell and cell not in GROUPS:
                errors.add('value.group', f'{name}.group: {cell!r} вне {GROUPS}',
                           file=name, column='group', row=n)
        if event_idx is not None:
            cell = row[event_idx]
            if cell and cell not in EVENTS:
                errors.add('value.event', f'{name}.event: {cell!r} вне {EVENTS}',
                           file=name, column='event', row=n)
        for col in FLAG_COLUMNS:
            if col in idx:
                cell = row[idx[col]]
                if cell and cell not in ('0', '1'):
                    errors.add('value.flag', f'{name}.{col}: {cell!r} не 0/1',
                               file=name, column=col, row=n)
        for col in header:
            if col not in COLUMNS:
                continue
            cell = row[idx[col]]
            if not cell or (role, col) in OPTIONAL_EMPTY:
                continue
            if role == 'truth' and col == 'value' and 'unit' in idx and row[idx['unit']] == 'date':
                continue                                    # значение-дата: формат проверяет _check_truth
            dtype = COLUMNS[col][0]
            if dtype.startswith('int') and not _is_int(cell):
                errors.add('value.int', f'{name}.{col}: {cell!r} не целое (тип {dtype})',
                           file=name, column=col, row=n)
            elif dtype.startswith('float') and _as_float(cell) is None:
                errors.add('value.float', f'{name}.{col}: {cell!r} не число (тип {dtype})',
                           file=name, column=col, row=n)
        # §C: «нет покупки» = 0 метрики; purchase ⇒ положительная сумма; пусто ⇔ не покупка.
        if converted_idx is not None and revenue_idx is not None:
            conv, rev = row[converted_idx], row[revenue_idx]
            rev_num = _as_float(rev) if rev else None
            if conv in ('0', '1') and rev_num is not None:
                if conv == '0' and rev_num != 0:
                    errors.add('value.no_purchase',
                               f'{name}: converted=0 при revenue_rub={rev!r} (§C)',
                               file=name, column='revenue_rub', row=n)
                if conv == '1' and rev_num <= 0:
                    errors.add('value.purchase_revenue',
                               f'{name}: converted=1 при revenue_rub={rev!r} (нужно > 0, §C)',
                               file=name, column='revenue_rub', row=n)
        if converted_idx is not None and cancelled_idx is not None:
            conv, canc = row[converted_idx], row[cancelled_idx]
            if conv in ('0', '1') and canc in ('0', '1') and int(canc) > int(conv):
                errors.add('value.cancelled',
                           f'{name}: cancelled={canc} > converted={conv} (§C)',
                           file=name, column='cancelled', row=n)
        if amount_idx is not None and event_idx is not None:
            amount, event = row[amount_idx], row[event_idx]
            if amount and event != 'purchase':
                errors.add('value.event_amount',
                           f'{name}: amount_rub={amount!r} при event={event!r} (пусто ⇔ не purchase §C)',
                           file=name, column='amount_rub', row=n)
            if not amount and event == 'purchase':
                errors.add('value.empty',
                           f'{name}: purchase без amount_rub (пусто ⇔ не purchase §C)',
                           file=name, column='amount_rub', row=n)

    if role == 'truth':
        return _check_truth(errors, name, header, rows, idx)
    return []


def _check_truth(errors, name, header, rows, idx):
    """§D: ключ истины — длинный формат, закрытые kind/unit, один старт недели, значения как числа."""
    values = []
    keys = set()
    for n, row in enumerate(rows, start=2):
        if len(row) != len(header):
            continue
        scope, key = row[idx.get('scope', 0)] if 'scope' in idx else '', row[idx.get('key', 0)] if 'key' in idx else ''
        if (scope, key) in keys:
            errors.add('truth.duplicate', f'{name}: ключ ({scope!r},{key!r}) повторяется',
                       file=name, column='key', row=n)
        keys.add((scope, key))
        if not scope:
            errors.add('truth.scope', f'{name}: scope пуст (global или id сущности §D)',
                       file=name, column='scope', row=n)
        if not key:
            errors.add('truth.key', f'{name}: key пуст', file=name, column='key', row=n)
        if key == 'start_date':
            text = row[idx['value']] if 'value' in idx else ''
            if not is_monday(text):
                errors.add('time.start_date',
                           f'{name}: start_date={text!r} не понедельник YYYY-MM-DD (§B)',
                           file=name, column='value', row=n)
        if 'unit' in idx and row[idx['unit']] == 'date' and 'value' in idx \
                and not is_date(row[idx['value']]):
            errors.add('truth.date_value',
                       f'{name}: unit=date при value={row[idx["value"]]!r} не YYYY-MM-DD (§B)',
                       file=name, column='value', row=n)
        if 'kind' in idx and row[idx['kind']] not in TRUTH_KINDS:
            errors.add('truth.kind', f'{name}: kind={row[idx["kind"]]!r} вне {TRUTH_KINDS}',
                       file=name, column='kind', row=n)
        if 'unit' in idx and row[idx['unit']] not in TRUTH_UNITS:
            errors.add('truth.unit', f'{name}: unit={row[idx["unit"]]!r} вне {TRUTH_UNITS}',
                       file=name, column='unit', row=n)
        if 'value' in idx:
            num = _as_float(row[idx['value']])
            if num is not None:
                values.append(num)
    return values


def _check_truth_leak(errors, dir_path, files, grain, truth_file, truth_values):
    """§D: в данных наблюдения нет колонок истины и значений, равных ключу (допуск 1e-9).

    «Колонка, значения которой совпадают с ключом» — колонка, у которой больше половины
    непустых значений повторяют одно значение истины (перенос эффекта в данные). Единичное
    совпадение (заказ доставлен за 40 минут против `k=40`) утечкой не считается; id-колонки
    и флаги 0/1 не сравниваются: 0 и 1 встречаются в любой таблице.
    """
    uniq = sorted({v for v in truth_values if v not in (0.0, 1.0)})
    if not uniq:
        return
    for name in files:
        role = grain.get(name) or ('truth' if name == truth_file else None)
        if role not in OBSERVATION_ROLES:
            continue
        header, rows = read_table(dir_path / name)
        for col in header:
            if col in ID_COLUMNS or col in FLAG_COLUMNS:
                continue
            if not COLUMNS.get(col, ('',))[0].startswith(('int', 'float')):
                continue
            i = header.index(col)
            counts = {}
            for row in rows:
                if len(row) != len(header) or not row[i]:
                    continue
                num = _as_float(row[i])
                if num is None or num in (0.0, 1.0):
                    continue
                counts[num] = counts.get(num, 0) + 1
            total = sum(counts.values())
            if not total:
                continue
            for value, count in counts.items():
                hit = _close_any(value, uniq)
                if hit is not None and 2 * count > total:
                    errors.add('truth.leak',
                               f'{name}.{col}: {count} из {total} значений равны ключу истины '
                               f'{hit!r} (допуск 1e-9, §D)',
                               file=name, column=col)
                    break


def _close_any(value, uniq, tol=1e-9):
    """`t` из отсортированного `uniq` с |value − t| ≤ tol·max(1,|value|,|t|); иначе None."""
    import bisect
    pos = bisect.bisect_left(uniq, value)
    for k in (pos - 1, pos):
        if 0 <= k < len(uniq):
            t = uniq[k]
            if abs(value - t) <= tol * max(1.0, abs(value), abs(t)):
                return t
    return None
