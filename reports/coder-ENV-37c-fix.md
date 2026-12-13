# ENV-37c-fix — конвертер знает `truth.csv` П2/П4/П7

Спека: [specs/ENV-37.md](../specs/ENV-37.md) §A (`truth`: `scope,key,value,kind,unit`), §D (длинный ключ,
`kind`/`unit`), §F (`--check`/`--apply`, идемпотентность). База: `a0d778a` (ветка `autonomous-merged`).
Предшественник: [coder-ENV-37c](coder-ENV-37c.md) §0/§4 — там долг зафиксирован как «требует решения».

Границы: `env/schema_convert.py` (**только `TABLES`**), `tests/test_ENV37*.py`, `tests/test_ENV01.py`
(`ALLOWED_RX`), этот отчёт. Не тронуты: `data/**`, ноутбуки, генераторы, `env/schema.py`,
`figures/**`, `site/build_site.py`, `ai-track/`, часы, `docs/PROGRESS.md`, бэклог.

## 0. Итог

| Проверка | До | После |
|---|---|---|
| `--check` П2/П4/П7 | `truth.csv: файла нет в маппинге практики ПN`; нарушений 1, ошибок 1; rc 1 | **нарушений 0, ошибок 0**; rc 0 |
| `--apply` П2/П4/П7 (2 прогона) | ошибка миграции, каталог не меняется | **0 проблем**, байты до/после и между прогонами совпадают |
| Валидатор `env/schema.py` на этих же `data/` | 0 ошибок | 0 ошибок (не менялся) |
| `pytest tests/test_ENV37.py tests/test_ENV37c.py tests/test_ENV01.py -q -m "not slow"` (Docker) | 3 теста держали долг зелёными | см. §5 |
| `python site/build_site.py` | rc 0 | rc 0 |

Причина была ровно одна: `truth.csv` появился у П2/П4/П7 в ENV-37c, а `TABLES` конвертера (ENV-37a)
его не знает. Новых правил схемы не добавлено — только три записи в маппинг.

## 1. Что добавлено в маппинг

`env/schema_convert.py`, `TABLES` (по одной строке в П2, П4, П7):

```python
    'П2': {
        'checkout_ab.csv': {'role': 'obs', 'rename': {'revenue': 'revenue_rub'}},
        # ENV-37c-fix: ключ истины появился в ENV-37c; длинный ключ уже в схеме — `kind`/`unit`
        # берутся из файла (§D), пересборки нет (идемпотентность ENV-37b-fix).
        'truth.csv': {'role': 'truth', 'truth_long': True},
    },
    # П4: hotdeals_ab.csv + 'truth.csv': {'role': 'truth', 'truth_long': True}
    # П7: assignments/events/pre_period + 'truth.csv': {'role': 'truth', 'truth_long': True}
```

Почему этого достаточно и почему ничего не пересобирается:

- шапка всех трёх файлов — ровно `scope,key,value,kind,unit` (`TRUTH_COLUMNS`): `_convert_truth`
  возвращает таблицу без изменений и пишет в отчёт «уже в новой схеме: длинный ключ сохранён
  (kind/unit из файла)» — `kind`/`unit` остаются источником правды (§D), `start_date` не теряет `unit=date`;
- `TRUTH_META` для П2/П4/П7 не нужен: он работает только на широком ключе (`key|parameter,value`),
  которого здесь нет. Дубля таблицы `kind`/`unit` в `env/` не появилось;
- роль `truth` берётся из `TABLES`, а не угадывается по имени: `convert_dir` передаёт её в `grain`
  манифеста, `schema.manifest_for_dir` пишет `truth{file,rows,sha256}`, `data_seed` читается из ключа
  `seed` (2035 / 2027 / 4 — совпадает с манифестами данных).

## 2. `--check` до и после

До (модуль из `a0d778a`, реальные `data/`):

```
=== П2
practice П2
  checkout_ab.csv → obs; строк 105330
  ошибка миграции: truth.csv: файла нет в маппинге практики П2
  [manifest.truth] —: truth не объявлен: нет {file, rows, sha256} (§E) — 1 шт.
итог П2: файлов 1, нарушений 1, ошибок миграции 1        rc 1
=== П4
  ошибка миграции: truth.csv: файла нет в маппинге практики П4
итог П4: файлов 1, нарушений 1, ошибок миграции 1        rc 1
=== П7
  assignments.csv → assign; events.csv → events; pre_period.csv → pre
  ошибка миграции: truth.csv: файла нет в маппинге практики П7
итог П7: файлов 3, нарушений 1, ошибок миграции 1        rc 1
```

После (HEAD + правка):

```
practice П2
  checkout_ab.csv → obs; строк 105330
  truth.csv → truth; строк 14; уже в новой схеме: длинный ключ сохранён (kind/unit из файла)
  manifest: manifest.json прочитан
итог П2: файлов 2, нарушений 0, ошибок миграции 0        rc 0

practice П4
  hotdeals_ab.csv → obs; строк 167861
  truth.csv → truth; строк 12; уже в новой схеме: длинный ключ сохранён (kind/unit из файла)
  manifest: manifest.json прочитан
итог П4: файлов 2, нарушений 0, ошибок миграции 0        rc 0

practice П7
  assignments.csv → assign; строк 40649
  events.csv → events; строк 143743; ts приведён к YYYY-MM-DDTHH:MM:SSZ (тот же момент UTC)
  pre_period.csv → pre; строк 40559
  truth.csv → truth; строк 11; уже в новой схеме: длинный ключ сохранён (kind/unit из файла)
  manifest: manifest.json прочитан
итог П7: файлов 4, нарушений 0, ошибок миграции 0        rc 0
```

Заметка про `ts` в П7 — это описание шага (момент не меняется), а не правка: байты после `--apply` те же.

## 3. Идемпотентность `--apply`

`--apply` вызван на реальных `data/` П2/П4/П7 дважды; sha256 снят до, после первого и после второго
прогона — **все совпали** (сравнение по каждому файлу):

| Практика | Файл | sha256 (до = после #1 = после #2) |
|---|---|---|
| П2 | `checkout_ab.csv` | `0647e17a4048…` |
| П2 | `truth.csv` | `38b9dab79a00…` |
| П4 | `hotdeals_ab.csv` | `721715b59d2e…` |
| П4 | `truth.csv` | `ed9aa68a6c05…` |
| П7 | `assignments.csv` | `04d21cfaa302…` |
| П7 | `events.csv` | `77cab91bdcd9…` |
| П7 | `pre_period.csv` | `ac3aec00309a…` |
| П7 | `truth.csv` | `52a6a7070c65…` |

Вывод `--apply` (оба прогона одинаковы, проблемы пусты):

```
apply П2: переписано 2 файлов, чисел изменено 0 (допуск 1e-09)   rc 0
apply П4: переписано 2 файлов, чисел изменено 0 (допуск 1e-09)   rc 0
apply П7: переписано 4 файлов, чисел изменено 0 (допуск 1e-09)   rc 0
```

То есть пересборка не порождает ни нового значения, ни новых байт: `git status` после двух прогонов
не показывает изменений в `data/**`.

## 4. Тесты

`tests/test_ENV37c.py`:

| Тест | Что проверяет |
|---|---|
| `test_env37c_check_clean_and_idempotent[П2/П4/П7]` | `--check` на копии `data/` — rc 0, `нарушений 0, ошибок миграции 0`, `truth.csv → truth` в отчёте, каталог байт-в-байт, два прогона дают одинаковый вывод, валидатор — 0 ошибок |
| `test_env37c_apply_twice_same_bytes[П2/П4/П7]` | `--apply` дважды — `problems == []`, `truth.csv` в списке переписанных, `_tree()` до/после побайтно равен |
| `test_env37c_diff_detector_truth_red[П2/П4/П7]` | подмена значения в `truth.csv` копии → `--diff` rc 1 и `расхождение: truth.csv: value:distinct` |

Два прежних теста (`test_env37c_check_idempotent_and_mapping_gap`, `test_env37c_apply_twice_same_bytes`)
держали ровно долг («файла нет в маппинге», rc 1, problems с этим сообщением). Теперь они проверяют
обратное — 0/0 и отсутствие проблем; ни один инвариант не удалён, проверка только ужесточена
(добавились rc 0, `truth.csv → truth`, `truth.csv` в `applied`, побайтность после записи).

`tests/test_ENV37.py::test_env37_converter_p2_rename_and_numbers` — из копии П2 больше не вырезаются
`truth.csv`/`manifest.json` (они в маппинге): проверка стала строже — `truth.csv` в `applied`,
шапка `scope,key,value,kind,unit`, источник байт-в-байт, `--diff` пуст.

`tests/test_ENV01.py` (`ALLOWED_RX`): добавлена строка `^reports/coder-ENV-37c-fix\.md$`
(`env/` и `tests/test_ENV37*.py` в списке уже есть).

## 5. Прогоны

```
$ docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" course-tests:latest \
      python -m pytest tests/test_ENV37.py tests/test_ENV37c.py tests/test_ENV01.py -q -m "not slow"
81 passed, 1 deselected in 331.31s          (закреплённое окружение course-tests: Python 3.12)

$ python site/build_site.py
lessons: 24; playbook pages: 5; bank pages: 9; env: lessons 24, slides 494     rc 0
```

`git status` — файлы этой задачи (плюс параллельная правка `tests/test_AI_core_untouched.py`, не эта задача;
в мои прогоны она не входит):

```
 M env/schema_convert.py
 M tests/test_ENV01.py
 M tests/test_ENV37.py
 M tests/test_ENV37c.py
?? reports/coder-ENV-37c-fix.md
```

## 6. Что осталось / ограничения

1. **`--diff` по `truth.csv` сравнивает строки и число различных значений, а не значения построчно.**
   Колонка `value` не числовая целиком (`start_date` — дата, §B), поэтому `stats()` даёт для неё
   `value:n`/`value:distinct`. Следствие: замена уникального значения на другое уникальное
   (`conv_a: 0.7 → 0.9`) `--diff` не ловит; ловится подмена, меняющая число различных значений
   (тест §4), и изменение числа строк. Построчная сверка значений — правка `stats`/`diff_dirs`,
   это вне границ задачи (`env/schema_convert.py`: только `TABLES`); целостность `truth.csv` при этом
   закрыта `manifest.json` (sha256, `env/schema.py`) и `test_env37c_manifest*`. Если нужен сильный
   `--diff` по ключу истины — отдельная задача с ревизией §F.
2. **`kind`/`unit` П2/П4/П7 живут в генераторах, а не в `TRUTH_META`** — для длинного ключа это
   правильно (§D: единица из файла); долг из coder-ENV-37c §7 п.3 снят как неактуальный.
3. **Долг coder-ENV-37c §0/§4/§7 п.1 закрыт** этой задачей; файл предшественника не правился
   (вне границ), закрытие зафиксировано здесь.
4. **Слой AI-04 для П2/П4** (ядро и `CALC_KEYS`) остаётся отдельной задачей; здесь ноутбуки не
   трогались.
5. Прогон конвертера по корню курса по-прежнему сообщает про исключение П3 (`{П1, П3}` до 37d) —
   это ожидаемое состояние, не связанное с правкой.
