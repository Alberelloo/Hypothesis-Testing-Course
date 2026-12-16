# ENV-37d-fix — роль `panel` и паспорт магазина в схеме, П1/П3 без исключений

Задача: закрыть пробелы схемы для П1 и П3 и снять их из `EXCLUDED` конвертера. Спека `specs/ENV-37.md`
(§A «`lines`/`panel` добавляет 37d», §E манифест, §Миграция п.3 «37d … обнуляет список исключений»).
Вход: [coder-ENV-37d-p1](coder-ENV-37d-p1.md) §4 п.1, [coder-ENV-37d-p3](coder-ENV-37d-p3.md) §4 и §7.
База: `autonomous-merged`, HEAD `440a4cb`. Границы: `env/schema.py`, `env/schema_convert.py`,
`tests/test_ENV37.py`, этот отчёт. Данные практик (`1. …/**`), ноутбуки, `tests/test_ENV01.py`,
`figures/**`, `site/build_site.py`, `ai-track/`, часы — не тронуты.

## 1. Итог

| Что | Было | Стало |
|---|---|---|
| `env/schema.py` — роли | 9 ролей, `panel` вне §A | 10 ролей: + `panel` (`required: store_id,date`; `allowed: revenue_rub,customers`); в `OBSERVATION_ROLES`, не снимок |
| `env/schema.py` — словарь | `store_type`, `assortment`, `competition_distance`, `promo2`, `customers` неизвестны | 5 колонок в `COLUMNS` с типами по фактическим данным; `legend.allowed` = 4 колонки паспорта; `promo2` в `FLAG_COLUMNS` |
| `env/schema_convert.py` — `EXCLUDED` | `{П1, П3}` | `{}` — исключений нет, все 7 практик в `TABLES` |
| `env/schema_convert.py` — `TABLES` | П2…П7 | + `П1` (`events`, `truth_long`), + `П3` (`panel`, `legend`, `truth_long`) |
| `env/schema_convert.py` — `TRUTH_META` | П5, П6 | + `П1` (23 ключа), `П3` (10 ключей) — значения из фактических файлов ключа |
| Валидатор `validate_practice_data` на П3 | 10 ошибок пробела схемы | **0** |
| `--check` на П1 | rc 1 «исключение 37a» | **rc 0: 0 нарушений, 0 ошибок** |
| `--check` на П3 | rc 1 «исключение 37a» | **rc 0: 0 нарушений, 0 ошибок** |
| `--check` на `1. Дизайн и анализ экспериментов/` | 5 практик + 2 «нет data/» | **7 практик, у всех 0/0, rc 0** |
| `pytest tests/test_ENV37.py` (локальный venv) | 22 passed | **22 passed** (31.8 с) |
| `python site/build_site.py` | rc 0 | **rc 0** (lessons 24, slides 494) |

## 2. Что добавлено в схему (`env/schema.py`)

Типы и семантика взяты из фактических `data/` П3 (вывод кода, не выдумано):

| Колонка | Тип | Единица | Факт из `stores.csv` / `sales.csv` |
|---|---|---|---|
| `customers` | int64 | покупатель | `sales.csv`: все 845 659 значений целые, > 0 |
| `store_type` | str | — | 1115 значений ∈ {a: 590, b: 7, c: 161, d: 357}, пустых 0 |
| `assortment` | str | — | ∈ {a: 831, b: 7, c: 277}, пустых 0 |
| `competition_distance` | int64 | метр | целые 69…93 419, 1019 различных, пустых 0 |
| `promo2` | int8 | 0/1 | {0: 577, 1: 538}; внесена в `FLAG_COLUMNS` → автоматическая проверка 0/1 |

* Роль `panel` обязана иметь `date` (проверяется по §B — не снимок: время в панели есть) и не вправе
  нести `ts` (только `events`), `group`, флаги — это наблюдение без назначения.
* `panel` входит в `OBSERVATION_ROLES` → детектор утечки истины (§D, 1e-9) работает и для панели.
  Ложных срабатываний нет: самые частые значения `competition_distance` (3 из 1115) и `customers`
  (1253 из 845 659) далеки от порога «больше половины», ни одно не совпадает с ключом (проверено кодом).
* Единицы словаря (`покупатель`, `метр`) не пересекаются с `TRUTH_UNITS` — тот список относится только
  к ключу истины (`_check_truth`), это разные закрытые множества.

## 3. Что добавлено в маппинг (`env/schema_convert.py`)

* `EXCLUDED = {}`. Ветки «исключение» и «нет data/» в коде сохранены (рабочие, с общими сообщениями):
  практика вне `TABLES` отказывает ошибкой `нет маппинга миграции`, а не молчаливым пропуском.
* `TABLES['П1'] = {events.csv: events, truth.csv: truth_long}`, ровно как доказано monkeypatch-тестом
  кодера П1. `TABLES['П3'] = {sales.csv: panel, stores.csv: legend, truth_pilot.csv: truth_long}`.
  Ничего конвертировать не нужно — обе практики рождены в схеме; `--check` только проверяет.
* `TRUTH_META['П1']` (23 ключа) и `TRUTH_META['П3']` (10 ключей) — дословно `(kind, unit)` из файлов
  ключа. Для длинного ключа файл остаётся источником правды (`_convert_truth` не пересобирает), запись
  нужна как документ словаря ключа и на случай широкого ключа.
* Help `--practice`: «П2…П7» → «П1…П7»; docstring `--check` дополнен.

## 4. Вывод `--check` (фактический)

```
practice П1
  events.csv → events; строк 21974
  truth.csv → truth; строк 23; уже в новой схеме: длинный ключ сохранён (kind/unit из файла)
  manifest: manifest.json прочитан
итог П1: файлов 2, нарушений 0, ошибок миграции 0          (rc 0)

practice П3
  sales.csv → panel; строк 845659
  stores.csv → legend; строк 1115
  truth_pilot.csv → truth; строк 2572; уже в новой схеме: длинный ключ сохранён (kind/unit из файла)
  manifest: manifest.json прочитан
итог П3: файлов 3, нарушений 0, ошибок миграции 0          (rc 0)
```

На каталоге курса: П1…П7 — все «нарушений 0, ошибок миграции 0», rc 0. Ни один `data/` не изменён
(`git status` по `П1*/data`, `П3*/data` пуст).

**Состояние данных П3.** В дереве — файлы отчёта `coder-ENV-37d-p3` (sha256 манифеста совпадают с §1 отчёта:
`sales.csv d423d003…`, `stores.csv d3554fcf…`, `truth_pilot.csv 276987cf…`). Параллельно работает другой
агент (контейнер `p3_seed_search.py` — подбор сида), данные будут перегенерированы. Схема и тест держат
**структуру** (роли, словарь, типы, §B/D/E), а не sha256 конкретного сида — на любом сиде с той же
структурой результат тот же. Тест `test_env37_check_p1_and_p3_real_data_clean` это фиксирует явно.

Замечание (не моё, вне границ): `--check .` от корня репозитория ничего не проверяет — `_check_paths`
обходит только прямых потомков, а практики лежат в `1. Дизайн и анализ экспериментов/`. Запускать нужно
на этой папке. Существующее поведение 37a, не менял.

## 5. Тесты `tests/test_ENV37.py` (22 passed)

| Тест | Изменение |
|---|---|
| `test_env152_validator_accepts_correct_set` | набор `_valid_set` теперь 10 таблиц: + `panel.csv`, `legend.csv` с паспортом |
| `test_env152_roles_and_names_closed` | кортеж 10 ролей; `panel` в `OBSERVATION_ROLES`/не в `SNAPSHOT_ROLES`; словарь паспорта; `EXCLUDED == {}`; `set(TABLES) == {П1…П7}` |
| `test_env152_unknown_role_and_column_red` | неизвестная роль `panel` → `timeseries` (`panel` легальна) |
| **`test_env152_panel_and_passport_detectors_red`** (новый) | (а) `panel` не объявлена → `table.undeclared`; `panel`→`lines` → `role.unknown`; (б) лишняя колонка паспорта → `column.extra`+`column.unknown`; (в) `promo2=2` → `value.flag`; `competition_distance='1.5 km'` → `value.int`; дата панели `2013/01/08` → `time.date`; `customers=1103.5` → `value.int`; `ts` в панели → `column.extra`; (г) `panel` без `date` → `column.required` |
| `test_env37_converter_refuses_excluded_practices` | переформулирован: `EXCLUDED == {}`, маппинг всех 7 практик, неизвестная П8 → `нет маппинга миграции`, каталог не тронут |
| **`test_env37_check_p1_and_p3_real_data_clean`** (новый) | `--check` на копиях реальных `data/` П1 и П3: rc 0, роли из маппинга, 0/0, каталог байт-в-байт; валидатор по манифесту — `[]` |

Инварианты не ослаблены: `test_env152_forbidden_column_red`, ENV-154/155/156/158 тесты — без изменений.
Модули по-прежнему только stdlib (`test_env37_schema_modules_are_stdlib` зелёный).

## 6. Прогон из задачи (Docker `course-tests:latest`)

`pytest tests/test_ENV37.py tests/test_ENV37d.py tests/test_ENV37d_p1.py tests/test_ENV08.py -q -m "not slow"`
→ **69 passed, 7 failed, 3 deselected** (259 с). `test_ENV37.py` (22) и `test_ENV08.py` — все зелёные.

**Все 7 красных — ожидаемое следствие фикса**, это тесты, пинующие старое состояние пробела схемы
(отчёт П3 §4 предсказал: «После `-fix` три `xfail(strict=True)` станут XPASS → их нужно снять»).
Файлы `tests/test_ENV37d.py` и `tests/test_ENV37d_p1.py` вне границ задачи — не трогал, не подгонял.
Что в них нужно снять (следующая задача, по именам):

| Файл | Тест | Действие |
|---|---|---|
| `test_ENV37d.py` | `test_env37d_p3_validator_only_schema_gap` | переписать под `== set()` (или заменить на `test_env37d_p3_validates_clean`), `SCHEMA_GAP` удалить |
| `test_ENV37d.py` | `test_env37d_p3_validates_clean` | снять `xfail(strict)` — теперь зелёный |
| `test_ENV37d.py` | `test_env37d_p3_check_zero` | снять `xfail(strict)` — теперь зелёный |
| `test_ENV37d.py` | `test_env37d_detector_edited_sales_value_breaks_manifest_sha` | снять `xfail(strict)` — теперь зелёный (sha256 `sales.csv` сверяется) |
| `test_ENV37d.py` | `test_env37d_p3_check_currently_refused_as_exclusion` | удалить — дублирует `test_env37d_p3_check_zero` в новой реальности |
| `test_ENV37d.py` | `test_env37d_detector_edited_value_breaks_manifest_sha` | последняя строка `_codes(_errors(P3)) == SCHEMA_GAP` → `== set()`; `codes - SCHEMA_GAP` → `codes` |
| `test_ENV37d_p1.py` | `test_env37d_p1_check_excluded_until_converter_mapping` | заменить на rc 0 / «нарушений 0, ошибок миграции 0» (или удалить — `test_env37d_p1_ready_for_check_once_mapped` и новый тест ENV37 это покрывают) |

## 7. Строка белого списка (`tests/test_ENV01.py` — правит ведущий)

`env/schema*.py` покрыты `^env/`, `tests/test_ENV37.py` — строкой 740. Нужна только одна строка
(в конец `ALLOWED_RX`, рядом с блоком ENV-37d, перед `]`):

```python
    # ENV-37d-fix (роль panel и паспорт магазина в схеме, П1/П3 без исключений в конвертере):
    # отчёт кодера; env/schema*.py — `^env/`, tests/test_ENV37.py — строкой выше.
    r"^reports/coder-ENV-37d-fix\.md$",
```

## 8. Коммит

`env/schema.py`, `env/schema_convert.py`, `tests/test_ENV37.py`, `reports/coder-ENV-37d-fix.md`
(4 файла, +217/−26 в трёх кодовых). Чужие незакоммиченные пути П3, `figures/p3/**`, `build_presentation/`,
`tests/test_ENV37d.py`, `reports/coder-ENV-37d-p3.md` — не индексированы. Хеш — в ответе ведущему.
