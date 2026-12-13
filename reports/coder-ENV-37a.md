# ENV-37a — схема данных практик, валидатор и конвертер старых файлов

Спека: [specs/ENV-37.md](../specs/ENV-37.md), база `b6319ea` (ветка `autonomous-merged`).
Границы задачи — только 37a: схема, валидатор, конвертер, чтение манифеста в `env/practice.py`, тесты.
Практики не мигрированы: `data/**`, ноутбуки, `figures/**`, `site/**` не тронуты.

## 0. Итог

| Что | Где | Состояние |
|---|---|---|
| Закрытая схема (роли, словарь, время, пустота, истина) | `env/schema.py` | готово, stdlib |
| Валидатор `validate_practice_data(dir, manifest)` | `env/schema.py` | готово, ошибки — список, не исключение |
| Формат манифеста `practice-data/1` (`manifest_for_dir`, `save_manifest`, `load_manifest`) | `env/schema.py` | готово |
| Конвертер `--check` / `--apply` / `--diff` | `env/schema_convert.py` | готово, stdlib `csv` |
| Чтение манифеста в раздаче (обратная совместимость) | `env/practice.py` | готово |
| Тесты ENV-152/154/155/156/158 (части 37a) | `tests/test_ENV37.py` | 18 тестов |
| Белый список правок | `tests/test_ENV01.py` (ALLOWED_RX) | +спека ENV-37, тест, отчёт |

Числа данных не менялись: `--apply` на копиях П2/П5 проходит `--diff` с допуском 1e-9 (см. §3, §6).

## 1. Схема (`env/schema.py`)

Закрытые списки из спеки, без pandas/numpy — только `csv`, `re`, `hashlib`, `json`, `datetime`.

* **Роли таблиц (§A)** — девять, `ROLES`: `assign`, `assign_cluster`, `obs`, `obs_cluster`, `events`,
  `pre`, `plan`, `legend`, `truth`. У роли — обязательные колонки и допустимые сверх них; всё прочее —
  ошибка `column.extra`. Роль объявляется манифестом (`grain`), не угадывается по имени файла.
  `obs_cluster` требует метрику: колонку из `metric{файл: колонка}` манифеста либо `delivery_min`
  (`OBS_CLUSTER_METRICS`).
* **Словарь колонок** — `COLUMNS`: имя → (тип, единица, семантика), 27 колонок спеки §«Словарь колонок».
  Деньги — `float64`, счётчики — `int8` 0/1, даты — `str` строго `YYYY-MM-DD` / `...Z`.
* **Запрещённые имена (§D)** — `forbidden_reason(name)`: точные `variant`, `day`, `assign_date`,
  `revenue`, `amount`, `store`, `booked`, `week`, `is_treatment`, `DATE` и шаблоны `*_uplift`,
  `true_*`, `theta_*`, `stockout_if_treated`, `params`, `seed`.
* **Время (§B)** — `is_date`, `is_ts`, `is_monday`; зона UTC; `ts` только в `events`;
  `day`/`assign_date` — запрещённые имена, потому что производные; `start_date` в ключе истины —
  понедельник `YYYY-MM-DD`.
* **Отсутствие значения (§C)** — «нет покупки» = `0` метрики, пустое поле запрещено везде, кроме
  `events.amount_rub`; токены `NaN/None/NA/-/null` — ошибка `value.empty_token`.
* **Истина (§D)** — единственный носитель `truth*.csv` с `scope,key,value,kind,unit`; закрытые
  `TRUTH_KINDS` (8) и `TRUTH_UNITS` (9); `(scope,key)` уникальны; значение с `unit=date` — дата.

## 2. Валидатор `validate_practice_data(dir_path, manifest)`

Возвращает список `{'code','file','column','row','message'}`; пустой список — данные по схеме.
Нарушения данных не бросают исключений; `row` — номер строки CSV (1 — шапка).

| Проверка | Коды |
|---|---|
| Манифест есть, `schema=practice-data/1`, `practice`, `data_seed` целое ≥ 0, `timezone=UTC`, `grain`, `tables`, `truth` | `manifest.*` |
| Каждая таблица объявлена в `grain` с ролью §A; лишних CSV нет; объявленного файла нет — ошибка | `table.undeclared`, `role.unknown`, `manifest.table`, `manifest.missing_file` |
| `rows`/`sha256`/`columns` манифеста сверены с файлами | `manifest.rows`, `manifest.sha256`, `manifest.columns` |
| Колонки из закрытого словаря, обязательные на месте, лишние запрещены | `column.required`, `column.unknown`, `column.extra`, `column.duplicate` |
| Запрещённые имена в любой таблице, включая `truth*` | `column.forbidden` |
| `date`/`ts` по формату, `ts` только в `events`, `unit=date` — дата, `start_date` — понедельник | `time.date`, `time.ts`, `time.start_date`, `truth.date_value` |
| Значения: `group ∈ {A,B}`, `event ∈ ?`, `kind`/`unit` закрыты, int-колонки целые, деньги/время — числа | `value.group`, `value.event`, `truth.kind`, `truth.unit`, `value.int`, `value.float` |
| §C: `converted=0 ⇔ revenue_rub=0`, `converted=1 ⇒ revenue_rub>0`, `cancelled ≤ converted`, пусто ⇔ не purchase | `value.no_purchase`, `value.purchase_revenue`, `value.cancelled`, `value.event_amount`, `value.empty` |
| §D: истина только в `truth*.csv`; в данных наблюдения нет колонок истины и колонки, >50 % значений которой равны ключу (1e-9) | `truth.location`, `truth.leak` |

Что сознательно **не** проверяет 37a: непрерывность `date` в окне и объявленную «грязь» (нужен
список снимков и окон — ENV-154 в 37b/c), `plan.unit` против закрытого списка единиц (доменное
решение 37b: в П6 единицы «₽ за конверсию», «пользователей»), побайтную стабильность генератора (ENV-157).

## 3. Конвертер (`env/schema_convert.py`)

CLI (stdlib `csv`, ничего не знает о ноутбуках):

```
python env/schema_convert.py --check DIR            # отчёт, в DIR ничего не пишет
python env/schema_convert.py --apply DIR            # переписать data/ в новой схеме
python env/schema_convert.py --diff BEFORE AFTER    # статистики старого и нового каталогов
python env/schema_convert.py --check "1. Дизайн и анализ экспериментов"   # все практики П1…П7
```

Маппинг — закрытая таблица `TABLES` (одна практика → файлы → роль и правка), поэтому «похожесть»
имени файла ничего не решает:

| Практика | Было → стало |
|---|---|
| П2 | `checkout_ab.csv`: `revenue`→`revenue_rub` |
| П4 | `hotdeals_ab.csv`: `revenue`→`revenue_rub` (int→float64), `booked`→`converted` |
| П5 | `assignments.csv`→`assign_cluster`, `orders.csv`→`obs_cluster`, `truth.csv`→длинный ключ |
| П6 | `users.csv`: `variant`→`group`, `day`→`date` (`start_date + day − 1`); `second_run.csv`: `variant`→`group`, `amount_rub`→`revenue_rub`; `plan.csv`→`plan`; `truth.csv`→длинный ключ |
| П7 | `assign_date`→`date`, `amount`→`amount_rub`, `revenue_pre_k`→`pre_revenue_rub_k`, `ts` без `Z` приведён к `...Z` (тот же момент UTC) |
| П1, П3 | не конвертируются: исключение 37a, закрывается в 37d |

Механика:

* `convert_table` — переименование, производная дата, `int`-деньги → `float64` (только если все значения
  int-подобны, т.е. реально был `int`; иначе текст не «причёсывается»), длинный ключ истины.
  Сразу после конвертации проверяется, что **удержанные значения равны как числа** (`_retained`).
* `--apply` пишет CSV (UTF-8 без BOM, `\n`), затем снимает статистики до/после; расхождение > 1e-9 —
  файлы восстанавливаются из снимка и возвращается ошибка. Старые файлы не сохраняются: история в git.
* `--diff` сравнивает строки и по колонкам: `n`, `sum`, `mean` (числа) или `n`, `distinct` (не числа);
  расхождение > 1e-9·max(1,|a|,|b|) — ошибка. Подмена одного числа в копии после конвертации ловится
  (тест `test_env37_diff_detector_red`).
* `--check` конвертирует в памяти, строит манифест и гоняет валидатор по временному каталогу вне `data/`;
  сам каталог практики остаётся байт-в-байт (тест `test_env37_check_writes_nothing`).
* Манифест конвертер не пишет — это 37b/c (`+manifest.json` в маппинге). В 37a манифест строит
  `schema.manifest_for_dir`; `data_seed` для проверки берётся из старого ключа `seed`.

## 4. `env/practice.py` — манифест в раздаче

* `read_manifest(data_dir)` — `data/manifest.json` формата `practice-data/1` → dict; нет файла → `None`
  (прежнее поведение); не тот `schema` или нет `data_seed` → `BuildError`.
* `copy_handout_data` читает манифест и не копирует в раздачу файл общего генератора `dgp.path`
  (то же правило, что по имени для `generate*.py`); без манифеста список исключений пуст.
* `key_numbers`, `_copy_handout_data_src` (сигнатура с `exclude=()`) и остальное поведение не изменились —
  сторож ENV-36 (`tests/test_ENV36.py`) и ENV-08 проходят.

## 5. Отчёт `--check` по семи практикам (`1. Дизайн и анализ экспериментов`, rc 1)

```
practice П1
  нет data/: нет data/ (kagglehub, ADR 0043 D10) — синтетика в 37d
итог П1: файлов 0, нарушений 0, ошибок миграции 0
practice П2
  checkout_ab.csv → obs; строк 105330; переименовано: revenue→revenue_rub; …
  [manifest.truth] —: truth не объявлен: нет {file, rows, sha256} (§E) — 1 шт.
итог П2: файлов 1, нарушений 1, ошибок миграции 0
practice П3
  ошибка миграции: П3: исключение 37a — Rossmann, длинный ключ пилота — 37d
итог П3: файлов 0, нарушений 0, ошибок миграции 1
practice П4
  hotdeals_ab.csv → obs; строк 167861; переименовано: revenue→revenue_rub, booked→converted;
  int→float64 без потери значения: revenue_rub
  [manifest.truth] … — 1 шт.
итог П4: файлов 1, нарушений 1, ошибок миграции 0
practice П5
  assignments.csv → assign_cluster; строк 40
  orders.csv → obs_cluster; строк 19016
  truth.csv → truth; строк 20; добавлено: scope, kind, unit
итог П5: файлов 3, нарушений 0, ошибок миграции 0
practice П6
  plan.csv → plan; строк 9
  second_run.csv → obs; строк 20000; variant→group, amount_rub→revenue_rub
  truth.csv → truth; строк 7; добавлено: scope, kind, unit
  ошибка миграции: users.csv: day_to_date: нет start_date (ключ истины start_date или --start-date)
  [column.required] second_run.csv.date: obs без обязательной колонки 'date' — 1 шт.
итог П6: файлов 3, нарушений 1, ошибок миграции 1
practice П7
  assignments.csv → assign; строк 40649; assign_date→date
  events.csv → events; строк 143743; amount→amount_rub; ts приведён к YYYY-MM-DDTHH:MM:SSZ
  pre_period.csv → pre; строк 40559; revenue_pre_1/2→pre_revenue_rub_1/2
  [manifest.truth] … — 1 шт.
итог П7: файлов 3, нарушений 1, ошибок миграции 0
```

**Итог по семи практикам: нарушений схемы 4, ошибок миграции 2.** Все 6 — ожидаемые и закрываются
следующими шагами, а не дефекты конвертера:

| Нарушение | Практика | Кто закрывает |
|---|---|---|
| нет файла истины (`manifest.truth`) | П2, П4, П7 | 37c: `truth.csv` добавляется при миграции денег/имён |
| `day`→`date` без `start_date` | П6 `users.csv` | 37b: в ключ П6 добавляется `start_date` (`2026-11-02`) |
| `obs` без обязательной `date` | П6 `second_run.csv` | 37b: решается вместе с `start_date`/зерном `second_run` |
| исключение по границам 37a | П1, П3 | 37d: синтетика DGP вместо Kaggle/Rossmann |

П5 после конвертации проходит валидатор **без единого нарушения** (тест
`test_env37_converter_p5_new_schema_and_numbers`): роли, длинный ключ, числа и `--diff` сходятся.

## 6. Тесты (`tests/test_ENV37.py`, 18 тестов)

| Тест | Инвариант | Что проверяет |
|---|---|---|
| `test_env152_validator_accepts_correct_set` | ENV-152 | синтетический корректный набор на все 9 ролей → 0 ошибок |
| `test_env152_forbidden_column_red` | ENV-152 | `variant` в `obs` → `column.forbidden` с файлом и колонкой |
| `test_env152_roles_and_names_closed` | ENV-152/153 | 9 ролей, 17 запрещённых имён, исключение `{П1, П3}`, П2…П7 в маппинге |
| `test_env152_unknown_role_and_column_red` | ENV-152 | роль вне §A, колонка вне словаря |
| `test_env154_date_ts_rules` | ENV-154 | `date`/`ts` формат, `ts` только в `events`, `start_date` — понедельник |
| `test_env154_forbidden_time_names_red` | ENV-154 | `day`, `assign_date` красные |
| `test_env155_missing_values` | ENV-155 | 7 нарушений §C по одному: пусто в purchase, пусто в `obs`, `NA`, `converted=1` при 0 ₽, `converted=0` при выручке, `cancelled>converted`, `amount` у exposure |
| `test_env156_truth_leak_red` | ENV-156 | колонка, повторяющая ключ → `truth.leak`; `true_theta` → `column.forbidden`; ключ без `kind` → `column.required` |
| `test_env156_truth_must_be_long_key` | ENV-156 | `kind`/`unit` вне закрытых списков |
| `test_env37_manifest_requires_data_seed` | §E | нет `data_seed` → `manifest.data_seed` |
| `test_env37_manifest_missing_and_wrong_schema` | §E | нет манифеста, `schema=practice-data/0` |
| `test_env37_manifest_sha256_and_rows` | §E | `rows`/`sha256` сверяются с файлами |
| `test_env37_converter_p5_new_schema_and_numbers` | ENV-158 | П5 → новые имена/длинный ключ, `--diff` пуст, валидатор зелёный, старый файл цел |
| `test_env37_converter_p2_rename_and_numbers` | ENV-158 | П2: `revenue`→`revenue_rub`, сумма та же |
| `test_env37_check_writes_nothing` | §F | `--check` не пишет в `data/`, печатает отчёт |
| `test_env37_diff_detector_red` | ENV-158 | подмена одного числа → `--diff` красный |
| `test_env37_converter_refuses_excluded_practices` | §Миграция п.3 | П1/П3 не конвертируются, причина названа |
| `test_env37_schema_modules_are_stdlib` | §Границы | в `schema.py`/`schema_convert.py` нет pandas/numpy |

### Тесты (локально, `.venv-tests`, Python 3.12)

```
python -m pytest tests/test_ENV37.py -q -m "not slow"
18 passed in 9.05s
```

## 7. Прогоны

```
python -m pytest tests/test_ENV37.py tests/test_ENV08.py tests/test_ENV01.py -q -m "not slow"
65 passed, 2 deselected in 115.84s                       (локально, .venv-tests, Python 3.12)

python site/build_site.py
lessons: 24, playbook pages: 5, bank pages: 9, env: lessons 24, slides 494     rc 0
```

Docker `course-tests:latest` (Python 3.12):

```
python -m pytest tests/test_ENV37.py tests/test_ENV08.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider
65 passed, 2 deselected in 174.98s
```

Медленных тестов в 37a нет: все 18 быстрые (копии `data/` в `tmp_path`, `subprocess` только для CLI).

## 8. Отклонения, решения, границы

1. **Валидатор лежит в `env/schema.py`**, а спека §Критерии 1 называет `env/schema_check.py`.
   Границы задачи 37a перечисляют только `schema.py`/`schema_convert.py`, поэтому валидатор —
   публичная функция `validate_practice_data` в `schema.py`; тонкую обёртку `schema_check.py` можно
   добавить в 37b, если имя нужно. Схема и проверка в одном модуле — один источник правды.
2. **Детектор утечки истины (§D).** «Колонка, значения которой совпадают с ключом» реализована как
   колонка, у которой **>50 % непустых значений** равны одному значению ключа (допуск 1e-9);
   id-колонки (`user_id`, `order_id`) и флаги 0/1 не сравниваются. Причина: одиночное совпадение
   (заказ доставлен за 40.0 минут против ключа `k=40` в П5) утечкой не является, а перенос эффекта
   в колонку — является. Это ужесточение к точному смыслу спеки, а не ослабление: тест с колонкой,
   повторяющей ключ, красный.
3. **`ts` в П7.** Старые `events.csv` хранят `2026-10-02T00:05:17` без `Z`. §B требует `...Z`,
   поэтому конвертер дописывает `Z` — это тот же момент UTC, числа не меняются; без этого П7
   остаётся красным после миграции. Решение записать в 37c-отчёте при переносе П7.
4. **`obs_cluster` и метрика.** §A говорит «метрика из манифеста», а схема манифеста §E поля для неё
   не содержит. Валидатор принимает `metric{файл: колонка}` (необязательное расширение) либо
   `delivery_min` из словаря.
5. **`plan.unit`** не сверяется с закрытым списком единиц: §D закрывает `unit` для истины, а в П6 план
   использует «₽ за конверсию», «пользователей». Приведение единиц плана — доменное решение 37b;
   в отчёте `--check` это не нарушение, а пункт «что не проверяет 37a».
6. **Манифест в раздаче.** `env/practice.py` читает манифест, но `manifest.json` в handout пока
   копируется (вопрос 5 спеки «Что спорно» — решение за ENV-34); исключается только `dgp.path`.
7. **`tests/test_ENV01.py`.** В `ALLOWED_RX` добавлены `specs/ENV-37.md` (коммит архитектора `b6319ea`
   сделал сторож красным ещё до этой задачи), `tests/test_ENV37.py` и `reports/coder-ENV-37a.md`.
   Проверки не ослаблены: другие строки списка не менялись.
8. **Не тронуто:** ноутбуки, `data/**` практик (конвертер вызывался только на копиях в `tmp_path`),
   `figures/**`, `site/build_site.py`, `ai-track/`, часы, `docs/PROGRESS.md` (закрывает форман).

## 9. Время

Спека прочитана, схема + валидатор + конвертер + тесты + прогоны — в пределах оценённых 45 минут
на задачу 37a.
