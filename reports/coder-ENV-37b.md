# ENV-37b — П5 и П6 переведены на единую схему данных

Спека: [specs/ENV-37.md](../specs/ENV-37.md) (§A–F, §Миграция п.1), база `b3a049d` (ветка `autonomous-merged`).
Предыдущий шаг: [reports/coder-ENV-37a.md](coder-ENV-37a.md) — схема, валидатор, конвертер.
Границы задачи: `data/**` и `practice.ipynb` (только чтение) П5/П6, генераторы практик, `figures/p5|p6/**`,
`env/practice.py`, тесты, отчёт. `env/schema*.py`, `site/build_site.py`, лекции и другие практики не тронуты.

## 0. Итог

| Что | П5 | П6 |
|---|---|---|
| Конвертация данных (`schema_convert --apply`) | готово, чисел не изменилось | готово, `day→date` из `start_date` |
| `data/manifest.json` (`practice-data/1`) | готово | готово |
| Валидатор на реальных `data/` | **0 нарушений** | **1 нарушение** — дыра схемы §A (см. §8.1, эскалация) |
| Ноутбук (ячейки чтения) | правок не нужно: имена колонок те же | 5 code-ячеек + 2 markdown; перевыполнен |
| Генератор `data/generate_data.py` | пишет схему + манифест, LF | то же |
| Повторный прогон генератора | байт-в-байт (= закоммиченные файлы, docker) | байт-в-байт (= закоммиченные) |
| Раздача без ключа | `truth*` + `generate*.py` + `manifest.json` | то же |
| Числа | те же (см. §4) | те же (см. §4) |

**Требует решения (не закрыто кодом):** роли `obs` в §A обязательна колонка `revenue_rub`, а у П6 `users.csv`
денег нет по построению (аудит: «users.csv не содержит сумм»). Это единственное нарушение схемы на реальных
данных П6; исправлять данные (дописывать выручку) нельзя — это выдуманные числа. Нужна правка схемы
(предложение — §8.1) или разрешение на неё; `env/schema*.py` в этой задаче править запрещено.

## 1. Что изменилось в данных

### П5 (`П5. Кластерные AB тесты на практике/data/`)

| Файл | Было | Стало |
|---|---|---|
| `assignments.csv` | 40×2, `store_id,group` | без изменений (роль `assign_cluster`) |
| `orders.csv` | 19016×3, `order_id,store_id,delivery_min` | без изменений (роль `obs_cluster`) |
| `truth.csv` | 20×2, `key,value` | 20×5, **длинный ключ** `scope,key,value,kind,unit`; `scope=global`, `kind`/`unit` — из словаря конвертера (`TRUTH_META['П5']`) |
| `manifest.json` | нет | `practice-data/1`: `practice=П5`, `data_seed=4`, `timezone=UTC`, `grain` (3 таблицы), `tables` (rows/sha256/columns), `truth` (file/rows/sha256), `metric={"orders.csv":"delivery_min"}` |
| `generate_data.py` | писал `key,value` через `to_csv` (на Windows — CRLF) | пишет схему + манифест, CSV `\n` UTF-8 без BOM, длинный ключ, `manifest.json` через `env/schema.py` |

Значения `truth.csv` — те же строки, что в старом файле (конвертер их не «причёсывал»): `cluster_p` остался
`0.4835910145280843`, а не пересчитанным в текущем окружении `…3566`.

### П6 (`П6. Байесовские AB тесты/data/`)

| Файл | Было | Стало |
|---|---|---|
| `users.csv` | 56000×4, `user_id,variant,day,converted` | 56000×4, `user_id,group,date,converted`; `date = 2026-11-02 + (day − 1)` (§B), 14 дат `2026-11-02…2026-11-15`, `converted` ∈ {0,1} |
| `second_run.csv` | 20000×4, `user_id,variant,converted,amount_rub` | 20000×5, `user_id,group,converted,revenue_rub,date`; `amount_rub`→`revenue_rub` (int→float64 без потери значения), `date` = `2026-11-02` |
| `plan.csv` | 9×4 | без изменений (роль `plan`) |
| `truth.csv` | 7×2, `parameter,value` | 8×5, длинный ключ; 7 прежних значений совпадают посимвольно + новая строка `global,start_date,2026-11-02,param,date` |
| `manifest.json` | нет | `practice-data/1`: `data_seed=3`, `grain` (`users.csv`/`second_run.csv` — `obs`, `plan.csv` — `plan`, `truth.csv` — `truth`) |
| `generate_data.py` | `variant`/`day`/`amount_rub`, широкий ключ | схема + манифест, даты от `START_DATE`, `truth_table()` в длинном формате |

**Две ступени миграции П6, которых не было в маппинге 37a** (доменное решение 37b, записано здесь, а не
«попутно»):

1. `start_date` = `2026-11-02` (понедельник; `START_DATE` генератора) добавлен в ключ истины
   (`kind=param`, `unit=date`) — §B требует хранить старт недели именно там. Конвертер 37a не знает этого
   ключа (`TRUTH_META` без `start_date`), поэтому после `--apply` строке вручную проставлен `unit=date`;
   `env/schema_convert.py` не трогал (запрещено границами).
2. `second_run.csv` получил `date` = `2026-11-02`: у второго запуска нет дней (снимок внутри окна теста),
   а роль `obs` требует `date`. Все строки датированы днём старта — это объявленный снимок, а не выдуманная
   дневная динамика.

## 2. Диффы ячеек ноутбука П6 (`practice.ipynb`)

Правки только там, где старое имя ломает исполнение или вводит читателя в заблуждение (§спека: «переписывание
текста сверх правок, которые требует смена имён» — не входит).

| Ячейка | Что изменено |
|---|---|
| 1 (md, «Файлы») | `users.csv (user_id, variant, day, converted)` → `(user_id, group, date, converted)`; `second_run.csv (… amount_rub)` → `(user_id, group, converted, revenue_rub)`; ключ — «в длинном формате (`scope`, `key`, `value`, `kind`, `unit`)» |
| 3 (чтение) | `truth = …set_index("parameter")["value"]` → `truth_rows = load(...)`; `truth = truth_rows.loc[truth_rows["unit"] != "date"].set_index("key")["value"].astype(float)`; добавлен `START_DATE = pd.Timestamp(users["date"].min())` (старт — из данных, не константа истины); `users["variant"]`/`users['day']` → `users["group"]`/`users['date']` |
| 12 (`slice_counts`) | `users[users["day"] <= max_day]` → `last = (START_DATE + pd.Timedelta(days=max_day - 1)).strftime("%Y-%m-%d")`; `users[users["date"] <= last].groupby("group")` — срез «первые `max_day` дней» даёт те же строки, что `day ≤ max_day` |
| 33 (md) | «на срезе `day ≤ max_day`» → «на срезе первых `max_day` дней» (имя колонки в прозе) |
| 55 (решение доп. задания) | `paid["variant"]`/`"amount_rub"` → `paid["group"]`/`"revenue_rub"` |
| 56 (проверка доп. задания) | `second_run[… "amount_rub"].unique().tolist()` → `sorted({int(x) for x in second_run[… "revenue_rub"]})` — суммы тарифов печатаются как `[990, 2490]`, а не `[990.0, 2490.0]` (тип в данных стал float64) |

Ноутбук **перевыполнен** в контейнере `course-tests:latest` тем же механизмом, что у `figures/runner.py`
(`tests/exec_helpers.execute_notebook`, backend inline): 58 ячеек, 27 code-ячеек с выводами, ошибок нет.

**Ноутбук П5 не менялся:** `assignments.csv`/`orders.csv` сохранили колонки, а `truth.set_index("key")["value"]`
работает и с длинным ключом (все 20 значений — числа). Это осознанно: правка «для полноты» потянула бы слой
AI-04 без пользы.

**Слой AI-04 нужен для П6** (правка ячеек ноутбука, который под сторожем ядра): регистрацию слоя делает
отдельная задача — здесь ячейки не зарегистрированы, `tests/test_AI_core_untouched.py` может покраснеть.

## 3. Числа не изменились — доказательство

| Проверка | П5 | П6 |
|---|---|---|
| `schema_convert.diff_dirs(старый формат → закоммиченные данные)` | `problems == []` | `problems == []` (`--start-date 2026-11-02`) |
| Сумма `delivery_min` по `orders.csv` | `765301.6000000000` → `765301.6000000000` | — |
| Конверсии по группам (`users.csv`) | — | A 1162 / B 1281 → A 1162 / B 1281 |
| Строк в срезе «день 1» | — | `day==1`: 4133 → `date==2026-11-02`: 4133 |
| Сумма денег (`second_run.csv`) | — | `amount_rub` 1183590.000000 → `revenue_rub` 1183590.000000 |
| Значения ключа истины | 20/20 посимвольно те же | 7/7 те же + `start_date` |
| Выводы ноутбука: числовые токены по всем code-ячейкам | — | совпадают во всех ячейках, кроме cell 3 (там дни `1…14` стали датами) |
| Фигуры | кэш `--verify` совпадает с ноутбуком (кэш-ключ тот же) | SVG `cell-017-light/dark.svg` — те же sha256 (`e1f1ae00dcda…`, `b5830dec770a…`), `numbers.md` — тот же sha256 (`bd5d0d16256a…`) |

Вывод: миграция — переименование, приведение типа без потери значения и перенос места истины. Ни одно
число, которое печатает ноутбук или фигура, не изменилось.

## 4. Генераторы: схема, манифест, воспроизводимость

`data/generate_data.py` у обеих практик теперь:

- пишет CSV схемы §E через `write_csv()` — UTF-8 без BOM, `\n` (pandas на Windows иначе писала CRLF,
  из-за чего старый тест побайтового сравнения был красным локально);
- пишет длинный ключ (`truth_table()` у П6, `write_truth()` у П5) и `data/manifest.json`
  (`schema.manifest_for_dir` + `save_manifest`, `data_seed = SEED`);
- берёт словарь `kind`/`unit` ключа из `schema_convert.TRUTH_META` — один источник правды, пока ENV-34b
  не перенёс его в общий `dgp.py` (дублировать таблицу не стали);
- у П6 считает даты от `START_DATE` и режет срезы по `date`, а не по `day` (внутренние проверки C1–C6
  остались теми же и проходят: `p_early_flat 0.914722`, `p_final_flat 0.993088`,
  `loss_rub_final_flat 1168.161643`, `welch_diff −265.534431`).

**Байт-в-байт:** прогон генератора в контейнере `course-tests:latest` даёт файлы, **побайтово равные
закоммиченным** (все CSV + `manifest.json`) для П5 и П6; второй прогон — те же байты (тест
`test_env37b_generators_reproduce_committed_data`, `slow`).

Локально (Windows, `.venv-tests`) `truth.csv` П5 отличается от закоммиченного в 13-м знаке
`cluster_p` (`0.4835910145280843` в закоммиченном файле против `0.4835910145283566` при пересчёте):
разница ∼2.7e-13 — шум линейной алгебры statsmodels/BLAS, а не правка. Закоммиченные файлы — вывод
конвертера (посимвольно те же значения, что в данных на `9dae6fb`); генератор в каноническом окружении
(docker) воспроизводит их точно. Это же объясняет, почему `test_inv_2a_generator_reproducible_bytes`
(П5) красный локально и зелёный в контейнере — предсуществующее поведение, не регрессия 37b.

## 5. `env/practice.py` — что не едет в раздачу

Фактическая проверка 37a: `_manifest_excludes` возвращал **только** `dgp.path` — `manifest.json` в раздачу
попадал (его тогда не было ни у одной практики). Теперь манифест появился и содержит `data_seed` и sha256
таблиц, поэтому:

- `_manifest_excludes` всегда исключает `manifest.json` и, если есть, `dgp.path`;
- `truth*` и `generate*.py` по-прежнему режет `_copy_handout_data_src` по имени;
- поведение без манифеста не изменилось (обратная совместимость).

Тест: `test_env37b_handout_without_truth_and_manifest` — в раздаче П5/П6 нет `truth*`, `generate*`,
`manifest.json`, а таблицы данных скопированы.

## 6. Тесты

`tests/test_ENV37b.py` (13 тестов, 12 быстрых + 1 `slow`):

| Тест | Инвариант | Что проверяет |
|---|---|---|
| `test_env37b_p5_validates_real_data` | ENV-152/155/156 | реальные `data/` П5 → 0 ошибок валидатора |
| `test_env37b_p6_validates_real_data` | ENV-152/155/156 | `data/` П6: ровно одна ошибка — дыра §A (`P6_KNOWN_GAP`), любой другой дефект красный |
| `test_env37b_manifests_follow_practice_data_1` | §E | `practice-data/1`, `data_seed`, `timezone`, `grain`, rows/sha256/columns против файлов; значений истины в манифесте нет |
| `test_env37b_p5_truth_has_long_key` | §D | длинный ключ П5: 20 строк, `seed=4`, закрытые `kind`/`unit` |
| `test_env37b_p6_time_and_key` | §B | `start_date` — понедельник в ключе c `unit=date`; 14 дат от старта; `second_run.date` = день старта |
| `test_env37b_forbidden_names_gone` | ENV-153 | в заголовках CSV нет запрещённых имён; в code-ячейках П5/П6 нет обращений к `variant`/`day`/`amount_rub`/… |
| `test_env37b_detector_variant_returns_red` | ENV-153 (отриц. контроль) | вернули `variant` в копию `users.csv` → `column.forbidden` с файлом и колонкой |
| `test_env37b_p5_numbers_unchanged` | ENV-158 | старый формат П5 → `--diff` пуст, валидатор зелёный |
| `test_env37b_p6_numbers_unchanged` | ENV-158 | старый формат П6 (`variant`/`day`/`amount_rub`, широкий ключ) → `--diff` пуст; набор `(группа, converted)` тот же |
| `test_env37b_handout_without_truth_and_manifest` | §D | раздача без `truth*`, `generate*`, `manifest.json` |
| `test_env37b_p5_notebook_numbers_match_data` | числа | `k = 40`, `m̄`, `N = 19016` из вывода ноутбука = пересчёт по `orders.csv` |
| `test_env37b_p6_notebook_numbers_match_data` | числа | `x`/`n` раннего среза и суммы тарифов из вывода ноутбука = пересчёт по `users.csv` / `second_run.csv` |
| `test_env37b_generators_reproduce_committed_data` (`slow`) | §E/ENV-157 | два прогона генераторов = побайтово = закоммиченные данные (все CSV + манифесты) |

Сторожа, пинующие старые имена, обновлены по именам (не ослаблены):

- `tests/test_ENV37.py::test_env37_converter_p5_new_schema_and_numbers` — последняя проверка
  («источник `key,value`») заменена на «каталог-источник не переписан байт-в-байт» (`_tree(old) == before`);
  сам дифф, суммы и валидатор не тронуты. **Причина:** П5 теперь и есть каталог схемы, старого формата на диске нет.
- `tests/test_B13_P6.py` — `_counts()` режет по `date` от минимальной даты; ключ истины читается по `key`
  (и проверяется полный список из уже 8 ключей, включая `start_date`); структура CSV — по схеме
  (`group`/`date`/`revenue_rub`/`date`); `data/` содержит `manifest.json`; в белый список импортов
  генератора добавлены `sys`, `datetime`, `schema`, `schema_convert` (манифест и дата дня — §E/§B);
  суммы доп. задания — по `group`/`revenue_rub`. Проверки чисел C1–C6 и сверки с выводами не ослаблены.
- `tests/test_B13_P5.py` — заголовок `truth.csv` ожидается длинный (`scope,key,value,kind,unit`).

Сравнение с базой (worktree на `b3a049d`, те же два файла, `-m "not slow"`):

```
до правок (HEAD b3a049d):   5 failed, 66 passed
после (этот коммит):        4 failed, 67 passed
```

Оставшиеся 4 — предсуществующий долг/окружение, не регрессия 37b:
`test_inv_2a_generator_reproducible_bytes` (шум BLAS 1e-13 локально; в docker — зелёный),
`test_inv_6_hours_canon_transitional_state`, `test_inv_6_reserved_seminars_is_p6`,
`test_adr_0004_revision_and_m5_order` (исторические сторожа B13-P5; падают и на базе).

### Логи

```
python -m pytest tests/test_ENV37b.py -q -m "not slow"
12 passed, 1 deselected in 4.00s

python -m pytest tests/test_ENV37.py tests/test_ENV37b.py tests/test_ENV08.py tests/test_ENV01.py -q -m "not slow"
77 passed, 3 deselected in 116.04s                 (.venv-tests, Python 3.12, Windows)

python -m pytest tests/test_B13_P6.py tests/test_B13_P5.py -q -m "not slow"
4 failed, 67 passed, 9 deselected in 24.13s        (4 — см. выше, падают и на базе)

python site/build_site.py
lessons: 24; playbook pages: 5; bank pages: 9; env: lessons 24, slides 494      rc 0
```

**Ограничение окружения:** `figures/build.py` из этой сессии не запускается — песочинца блокирует доступ
python-подпроцесса к named-pipe Docker (`permission denied … npipe:////./pipe/dockerDesktopLinuxEngine`),
хотя прямой `docker run` из shell работает. Поэтому перевыгон сделан тем же инструментом вручную:

```
docker run --rm --network none -v <repo>:/work course-tests:latest python /work/figures/runner.py \
  --lesson p6 --nb-sha aaa944ad… --req-sha cc94c7c2… --tool-sha 534c6149… --docker-id sha256:b42878a2… \
  --out /work/figures/p6
figures: 1 light + 1 dark -> figures/p6
```
`cache_key`, `notebook_sha256` и `figures[]` манифеста пересчитаны теми же функциями `figures/build.py`
(`_env_hashes`, `_cache_key`, `_verify_lesson`):

```
verify p6: key fae844c4d09f… OK      (структура, лимиты, sha256 файлов)
verify p5: key 6fcb64ec718f… OK      (ноутбук П5 не менялся — кэш-ключ тот же)
```

## 7. `schema_convert --check` до и после

До миграции (факт 37a, повторено): П5 — 0 нарушений, 0 ошибок миграции; П6 — 1 нарушение
(`obs` без `date` у `second_run.csv`) и 1 ошибка миграции (`day→date` без `start_date`).

После миграции `--check` перестал быть осмысленным для этих практик, и это ожидаемо: это **инструмент
до миграции**, он применяет маппинг 37a к файлам, которых больше нет.

```
$ python -m env.schema_convert --check ".../П5…/data"        → итог П5: нарушений 0, ошибок миграции 0
$ python -m env.schema_convert --check ".../П6…/data"        → итог П6: нарушений 1, ошибок миграции 1
   ошибка миграции: users.csv: day_to_date: в таблице нет колонки day          ← файл уже по схеме
   [value.float] truth.csv.value: '2026-11-02' не число                        ← повторная конвертация
                                                                                 длинного ключа теряет
                                                                                 unit=date у start_date
```

Обе строки П6 — артефакт повторной конвертации, а не дефект данных: валидатор на этих же файлах даёт
только дыру §A (см. §8.1), а равенство чисел доказывается `--diff` от старого формата (тест
`test_env37b_p6_numbers_unchanged`). Чинить это надо в `env/schema_convert.py` (идемпотентность `--check`
на уже мигрированных файлах и знание `start_date` в `TRUTH_META`) — файл в 37b запрещён к правке.

## 8. Решения, отклонения, что осталось

### 8.1 Дыра схемы §A: П6 `users.csv` (требует решения, эскалация)

§A: роль `obs` требует `user_id, group, date, converted, revenue_rub`; §C: `converted=0 ⇔ revenue_rub=0`,
`converted=1 ⇒ revenue_rub>0`. У П6 `users.csv` денег нет **по построению** — это конверсия без сумм
(аудит `reports/audit-practices-data.md`: «утечки нет: users.csv не содержит сумм»). Варианты, которые
я отверг как дефект:

- дописать `revenue_rub` (0 для непокупателей и любую сумму для покупателей) — это выдуманные данные,
  меняет смысл и нарушает «числа не меняются»;
- объявить `users.csv` другой ролью — `assign` не разрешает `converted`, `obs_cluster`/`pre`/`legend`/`plan`
  не подходят по зерну; девятая роль §A закрыта;
- выкинуть `converted` — тогда семинар теряет метрику.

Предложение (одна из двух правок §A, ~10 строк в `env/schema.py`, ENV-37a): для `obs` разрешить
**конверсионную метрику без денег**, объявляемую в манифесте (`"metric": {"users.csv": "converted"}`) —
по той же механике, что `metric` у `obs_cluster`; либо добавить роль `obs_conv` (пользователь-день,
`converted` без `revenue_rub`). После правки `P6_KNOWN_GAP` в тесте станет пустым списком, и
`test_env37b_p6_validates_real_data` будет требовать 0 ошибок, как П5.

Пока правка не сделана, тест фиксирует **ровно одну** разрешённую ошибку (код/файл/колонка), а не любой
набор: `column.required users.csv revenue_rub`. Молча «зеленеть» тест не может.

### 8.2 Прочее

1. **`second_run.date` = `2026-11-02`** (снимок) и **`start_date` в ключе П6** — ступени миграции, которых
   нет в маппинге 37a (§8 выше, §1). Если ревьюер считает снимок недопустимым для `obs`, это правка §B,
   а не данных: дневной динамики у второго запуска в генераторе нет.
2. **П5 не перевыгонялся фигурами**: ноутбук байт-в-байт тот же, кэш-ключ `figures/p5/manifest.json`
   совпадает с пересчитанным — `--verify p5` OK. `figures/p6/manifest.json` обновлён только в
   `notebook_sha256`/`cache_key`; SVG, `numbers.md` — те же байты.
3. **`--check` после миграции** — см. §7: инструмент до миграции, П6 даёт артефакт повторной конвертации.
4. **Слой AI-04** для П6 (§2) — отдельная задача; здесь правки ячеек не зарегистрированы.
5. **ENV-157** (переименовать `generate_data.py` → `generate.py` + общий `dgp.py` ≤ 40 строк) не входит
   в 37b: генераторы обновлены в схеме, но остаются отдельными файлами в `data/`.
6. `tests/test_ENV01.py` (`ALLOWED_RX`): добавлены `tests/test_ENV37b.py`, `reports/coder-ENV-37b.md`,
   `П[0-9]/data/*.py` (генераторы практик) и `tests/test_B13_P6.py`. Проверки не ослаблены — только
   новые пути, которые задача обязана менять.
7. Не тронуто: `env/schema.py`, `env/schema_convert.py`, `site/build_site.py`, лекции, другие практики,
   часы, `docs/PROGRESS.md` и статус в бэклоге (закрывает форман).
