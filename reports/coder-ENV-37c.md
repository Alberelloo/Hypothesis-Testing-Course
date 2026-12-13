# ENV-37c — П2, П4 и П7 переведены на единую схему данных

Спека: [specs/ENV-37.md](../specs/ENV-37.md) (§A–F, §Миграция п.2), база `6575703` (ветка `autonomous-merged`).
Предыдущие шаги: [coder-ENV-37a](coder-ENV-37a.md) — схема/валидатор/конвертер, [coder-ENV-37b](coder-ENV-37b.md) — П5/П6.
Границы задачи: `data/**` и `practice.ipynb` (только чтение) П2/П4/П7, генераторы практик,
`figures/p2|p4|p7/**`, `tests/test_ENV37c.py`, `tests/test_ENV01.py` (`ALLOWED_RX`), отчёт.
`env/schema*.py`, `site/build_site.py`, лекции, П1/П3, часы не тронуты.

## 0. Итог

| Что | П2 | П4 | П7 |
|---|---|---|---|
| Конвертация (`schema_convert --apply`) | `revenue_rub` | `revenue_rub` (int→float64), `converted` | `date`, `amount_rub`, `pre_revenue_rub_*`, `ts…Z` |
| `data/truth.csv` (длинный ключ) | 14 ключей | 12 ключей | 11 ключей |
| `data/manifest.json` (`practice-data/1`) | `data_seed=2035` | `data_seed=2027` | `data_seed=4` |
| Валидатор на реальных `data/` | **0 ошибок** | **0 ошибок** | **0 ошибок** |
| Ноутбук (только имена/ключ/UTC) | 2 code + 2 md | 6 code + 1 md | 4 code + 1 md |
| Генератор пишет схему + манифест | да | да | да |
| Повторный прогон генератора | байт-в-байт = закоммиченные файлы | то же | то же |
| Числа | не изменились | не изменились | не изменились |

**Требует решения (не закрыто кодом):** `schema_convert --check/--apply` на уже переведённых П2/П4/П7
сообщает `truth.csv: файла нет в маппинге практики П2`. Причина: `truth.csv` у этих практик появился
этой задачей, а в `TABLES` конвертера 37a его нет; правка `env/schema_convert.py` в ENV-37c **запрещена**
границами. Данные при этом валидатор принимает без ошибок, а тест `test_env37c_check_idempotent_and_mapping_gap`
держит ровно это сообщение (не любой набор) и побайтную неизменность каталога. Закрыть — строкой
`'truth.csv': {'role': 'truth', 'truth_long': True}` в `TABLES` для П2/П4/П7 (задача ENV-37a/fix).

## 1. Что изменилось в данных

### П2 (`П2. Тестирование новой страницы чекаута…/data/`)

| Файл | Было | Стало |
|---|---|---|
| `checkout_ab.csv` | 105330×7, `revenue` float64 | `revenue_rub` float64, значения посимвольно те же |
| `truth.csv` | нет | 14×5, `scope,key,value,kind,unit`; константы `TRUE_PARAMS` генератора: `seed`, `start_date`, `conv_a/b`, `aov_mu_a/b`, `aov_sigma`, `time_mu_a/b` (`log(95)`, `log(95·0.98)`), `time_sigma`, `pay_err_a/b`, `n_duplicates`, `n_both_groups` |
| `manifest.json` | нет | `practice-data/1`: `data_seed=2035`, `grain` (`checkout_ab.csv`→`obs`, `truth.csv`→`truth`) |

`kind`/`unit` — локальный словарь в генераторе: `env/schema_convert.TRUTH_META` П2 не знает, а править
`env/schema_convert.py` в этой задаче запрещено (не дублируем таблицу в `env/`, держим рядом со сценарием).

### П4 (`П4. Последовательное тестирование/data/`)

| Файл | Было | Стало |
|---|---|---|
| `hotdeals_ab.csv` | 167861×6, `booked`, `revenue` int | `converted` 0/1, `revenue_rub` float64 (int→float без потери значения) |
| `truth.csv` | нет | 12×5; `TRUE_PARAMS`: `conv_weekday/weekend`, `effect_early`, `effect_late`, `effect_decay_days`, `check_median`, `check_sigma`, `check_ratio_b`, `cancel_a/b`, `seed`, `start_date` |
| `manifest.json` | нет | `practice-data/1`: `data_seed=2027`, `grain` (`hotdeals_ab.csv`→`obs`, `truth.csv`→`truth`) |

### П7 (`П7. Финальный кейс/data/`)

| Файл | Было | Стало |
|---|---|---|
| `assignments.csv` | 40649×6, `assign_date` | `date`, роли `assign`; колонки те же по порядку |
| `events.csv` | 143743×4, `amount`, `ts` без `Z` | `amount_rub`, `ts` в UTC с `Z` (тот же момент) |
| `pre_period.csv` | 40559×3, `revenue_pre_1/2` | `pre_revenue_rub_1/2`, роль `pre` |
| `truth.csv` | нет | 11×5; `TRUE_*`: `rev_lift`, `conv_lift`, `ticket_diff_pp`, `base_ticket`, `broken_from_day`, `n_*`, `seed`, `start_date` |
| `manifest.json` | нет | `practice-data/1`: `data_seed=4`, `grain` (assign/events/pre + truth) |

`events.amount_rub` пусто ⇔ `event ≠ purchase` (116880 пустых, 26863 purchase, сумма 35841807.57) — §C.

## 2. Дифф ячеек ноутбуков (текст и числа не менялись)

### П2 (`practice.ipynb`, 54 ячейки)

| Ячейка | Что изменено |
|---|---|
| 36 (`# Проверка`) | `A["revenue"]`/`B["revenue"]` → `revenue_rub` (обе метрики mean_test и Welch) |
| 38 (`METRICS`) | `("revenue", …)` → `("revenue_rub", …)` — вывод таблицы тот же, имя метрики в данных одно |
| 20 (md, словарь данных) | `revenue` → `revenue_rub` (имя колонки в прозе) |
| 33 (md, роли метрик) | `revenue` → `revenue_rub` (имя колонки в таблице) |

### П4 (`practice.ipynb`, 92 ячейки)

| Ячейка | Что изменено |
|---|---|
| 49 (чтение) | `logs["revenue"]` → `logs["revenue_rub"]`; `logs["day"]` — производная (§B), остаётся |
| 53 (`# Проверка`) | `daily_cumulative(..., "booked")`, `groupby(...)["booked"]` → `"converted"` |
| 72, 73 (`cohort_effects`) | значение по умолчанию `metric="booked"` → `"converted"` (задание и решение) |
| 74 (`# Проверка`) | `"booked"` → `"converted"`; `TRUE_EARLY, TRUE_LATE, TRUE_DECAY = 0.010, 0.002, 4.0` → чтение `data/truth.csv` (`effect_early`, `effect_late`, `effect_decay_days`) с Colab-фолбэком по URL, как у файла данных |
| 48 (md, словарь колонок) | `booked` → `converted`, `revenue` → `revenue_rub` |

### П7 (`practice.ipynb`, 60 ячеек)

| Ячейка | Что изменено |
|---|---|
| 6, 7 (решение и проверка очистки) | `pd.to_datetime(e["ts"])` → `pd.to_datetime(..., utc=True).dt.tz_localize(None)`: `ts` теперь с `Z` (§B), момент и окно те же |
| 10 (`user_table`) | `["amount"]` → `["amount_rub"]`; `revenue_pre_1/2` → `pre_revenue_rub_1/2`; `df["assign_date"]` → `df["date"]` |
| 13 (план длительности) | `users["revenue_pre_1/2"]` → `users["pre_revenue_rub_1/2"]` (сырые колонки pre-периода) |
| 12 (md) | имена `revenue_pre_1/2` → `pre_revenue_rub_1/2` |

Ноутбуки П2/П4/П7 **перевыполнены** в контейнере `course-tests:latest` (`tests/exec_helpers.execute_notebook`,
backend `inline`, чтобы сохранить выводы-картинки): 54/92/60 ячеек, 0 ошибок.

**Слой AI-04 нужен для П2 и П4** (П2 — ядро `CORE_KEYS`, П4 — `CALC_KEYS`): правка ячеек и данных
без регистрации слоя покраснит `tests/test_AI_core_untouched.py`. Слой регистрируется **отдельной
задачей** (как `ENV-37b-layer`); здесь ячейки не регистрировались. П7 в сторожа ядра не входит.

## 3. Числа не изменились — доказательство

| Проверка | П2 | П4 | П7 |
|---|---|---|---|
| `schema_convert.diff_dirs(обратный маппинг → закоммиченные данные)` | `problems == []` | `problems == []` | `problems == []` |
| Сумма денег | `revenue` = `revenue_rub` | `revenue` = `revenue_rub` (int→float) | `amount` = `amount_rub` = 35841807.57 |
| Числовые токены выводов ноутбука (все code-ячейки, до/после) | 0 расхождений | 1 ячейка (49): `plan_logs.head()` печатает `0.0` вместо `0` — тип колонки стал float64, **значения те же** | 0 расхождений |
| Генератор: 2 прогона | байт-в-байт = закоммиченные CSV + `manifest.json` | то же | то же |
| sha256 данных | `checkout_ab.csv 0647e17a…` | `hotdeals_ab.csv 721715b5…` | `assignments 04d21cfa…`, `events 77cab91b…`, `pre_period ac3aec00…` |

## 4. `schema_convert --check` после миграции

```
П2: truth.csv: файла нет в маппинге практики П2; итог: нарушений 1, ошибок миграции 1
П4: truth.csv: файла нет в маппинге практики П4; итог: нарушений 1, ошибок миграции 1
П7: truth.csv: файла нет в маппинге практики П7; итог: нарушений 1, ошибок миграции 1
```

Это единственный остаток (см. §0): инструмент писался до появления ключа у этих практик. Валидатор
`env/schema.py` на этих же файлах — **0 ошибок** (`test_env37c_real_data_validates_clean`), числа
доказаны обратным маппингом (`test_env37c_numbers_unchanged`). `--check` при этом ничего не пишет
и два прогона дают побайтно одинаковый вывод (`test_env37c_check_idempotent_and_mapping_gap`).

## 5. Тесты

`tests/test_ENV37c.py` (30 тестов: 29 быстрых + 1 `slow`):

| Тест | Инвариант | Что проверяет |
|---|---|---|
| `test_env37c_real_data_validates_clean` (×3) | ENV-152/155/156 | реальные П2/П4/П7 — 0 ошибок валидатора |
| `test_env37c_manifests_follow_practice_data_1` (×3) | §E | `practice-data/1`, seed/timezone/grain, rows/sha256/columns, truth sha; значений истины в манифесте нет |
| `test_env37c_truth_long_key_from_generator` (×3) | §D | длинный ключ, закрытые kind/unit, `start_date` — понедельник |
| `test_env37c_p{2,4,7}_truth_numbers_from_generator` | §D/ENV-158 | значения ключа = константы генератора (0.711, 0.002, 0.05, 8, …) |
| `test_env37c_p2_p4_dates`, `test_env37c_p7_time_and_missing` | ENV-154/155 | 14/28 дней от старта; `ts` с Z; пусто ⇔ не purchase; 116880/26863 |
| `test_env37c_p4_no_purchase_is_zero` | ENV-155 | `converted=0 ⇔ revenue_rub=0`, покупка > 0, `cancelled ≤ converted` |
| `test_env37c_data_files_lf_without_bom` | §E | UTF-8 без BOM, `\n` |
| `test_env37c_forbidden_names_gone` | ENV-153 | старых имён нет в заголовках и в строках чтения |
| `test_env37c_detector_revenue_returns_red` | ENV-153 (отриц.) | вернули `revenue` в копию П2 → `column.forbidden` с файлом и колонкой |
| `test_env37c_numbers_unchanged` (×3) | ENV-158 | обратный маппинг → `--diff` пуст |
| `test_env37c_p4_money_sum_and_types`, `test_env37c_p7_amount_sum_unchanged` | ENV-158 | суммы и число пустых прежние |
| `test_env37c_check_idempotent_and_mapping_gap`, `test_env37c_apply_twice_same_bytes` | §F (идемп.) | повтор ничего не меняет; известный долг инструмента держится точечно |
| `test_env37c_handout_without_truth_and_manifest` | §D | раздача без `truth*`, `generate*`, `manifest.json` |
| `test_env37c_p{2,4,7}_notebook_numbers_match_data` | числа | выводы ноутбуков = пересчёт по CSV |
| `test_env37c_generators_reproduce_committed_data` (`slow`) | §E/ENV-157 | 2 прогона = байт-в-байт = закоммиченные данные |

Сторожа, пинующие старый формат П2:

- `tests/test_ENV37.py::test_env37_converter_p2_rename_and_numbers` — последняя проверка
  «старый файл не переписан» заменена на «источник не переписан байт-в-байт» (П2 теперь и есть
  каталог схемы, старого формата на диске нет); сам дифф, сумма и валидатор не тронуты.
- `tests/test_ENV01.py` (`ALLOWED_RX`): добавлены `tests/test_ENV37c.py`, `reports/coder-ENV-37c.md`;
  `data/**` практик, генераторы и ноутбуки П2/П4/П7 уже покрыты строками ENV-09e/37b.

## 6. Прогоны

```
$ .venv-tests/Scripts/python -m pytest tests/test_ENV37.py tests/test_ENV37b.py tests/test_ENV37c.py \
      tests/test_ENV08.py tests/test_ENV01.py -q -m "not slow"
113 passed, 4 deselected in 161.61s

$ .venv-tests/Scripts/python -m pytest tests/test_ENV37c.py -q -m "not slow"
29 passed, 1 deselected in 51.42s

$ python site/build_site.py
lessons: 24; playbook pages: 5; bank pages: 9                         rc 0

$ python figures/build.py --lesson p2 --force   → figures: 3 light + 3 dark → figures/p2
$ python figures/build.py --lesson p4 --force   → figures: 8 light + 8 dark → figures/p4
$ python figures/build.py --lesson p7 --force   → figures: 1 light + 1 dark → figures/p7
$ python figures/build.py --lesson p2 --verify  → verify p2: key c257364e0f14… OK
$ python figures/build.py --lesson p4 --verify  → verify p4: key 82c862e1dc76… OK
$ python figures/build.py --lesson p7 --verify  → verify p7: key f370fe2c5f23… OK
```

`git status` показывает изменёнными **только** `figures/p2|p4|p7/manifest.json` (`notebook_sha256`/`cache_key`):
SVG/PNG-файлы после `--force` побайтно те же — картинки от смены имён колонок не изменились.

## 7. Что осталось / отклонения

1. **`--check/--apply` после миграции** — известный долг §0/§4 (правка `env/schema_convert.py` запрещена
   этой задачей). Это единственный пункт спеки §F, который здесь не позеленел.
2. **Слой AI-04** для П2 (ядро) и П4 (`CALC_KEYS`) — отдельная задача; здесь ячейки не регистрировались.
3. **`kind`/`unit` П2/П4/П7** живут в генераторах, а не в `schema_convert.TRUTH_META` (запрет на правку
   `env/schema*.py`); при следующей правке конвертера словарь стоит перенести туда.
4. `logs["day"]` в П4 и `df["day"]`/`df["revenue"]` в П7 — производные колонки ноутбука, не данные:
   §B требует не хранить `day`, а `revenue` в П7 — локальная агрегация событий, не колонка CSV.
5. Не тронуто: `env/schema*.py`, `site/build_site.py`, лекции, П1/П3, часы, `docs/PROGRESS.md`
   и статус в бэклоге (закрывает форман).
