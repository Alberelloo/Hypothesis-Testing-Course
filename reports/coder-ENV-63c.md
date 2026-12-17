# Отчёт кодера — ENV-63c: долг AI-трека

Задача: разобрать и закрыть долг AI-трека после ENV-37b/37c/37d (данные П2, П4–П7 по единой схеме practice-data/1),
ENV-53 (`pages.yml`) и ENV-60 (README П4/П5): на чистом HEAD `dc0ebf2` в Docker `course-tests`
`python -m pytest tests/test_AI_*.py -q -m "not slow"` даёт `21 failed, 651 passed, 11 skipped, 14 deselected, 7 errors
in 1546.02s` (лог — `reports-local/_env63c/debt-ai.utf8.log`). Границы: `tests/test_AI_*.py`, `ai-track/**` (минимально,
только реальный дефект), этот отчёт. `tests/test_ENV01.py`, `env/**`, `site/**`, B/Q/V-тесты, папки занятий, часы не
тронуты. Skip/xfail не добавлялись: все 28 падений закрыты по существу.

Бюджет задачи — 80 мин; фактически ≈ 3 ч 45 мин. Причины: четыре независимые корневые причины (§1), две пересборки фикстур,
четыре полных прогона Docker по 20–25 мин (AI_30 и финальный набор) на загруженной машине.

Коммит: `ENV-63c: долг AI-трека` (хеш — в конце, §8).

## 1. Корневые причины

| # | Причина | Что падало |
|---|---|---|
| A | **ENV-37c: данные П4 по единой схеме.** Ноутбук П4 (cell-072) читает ключ истины `data/truth.csv`; `Session` сборки вариантов клала во временный каталог только `hotdeals_ab.csv` → ячейка уходила за файлом в сеть → `RuntimeError` (сокет закрыт). Фикстура `ai-track/fixtures/variants-p4` осталась от старого формата CSV (манифест `afa8adc4…`, свежая сборка — `1c0c4061…`): `rehearsal/run.py::_build_variant` падал на шаге 1 («sha256 не совпал с manifest (дрейф генератора П4)»). Решения кейса `p4-group` считали старые колонки `booked`/`revenue` | AI_30: 4 failed + 7 errors; AI_15 ×5 (каскад репетиций p4-group); AI_31 e2e (slow); AI_29 `test_inv_2_negative[c-revenue-no-booking]` — `KeyError: 'booked'` |
| B | **Слои задач после базы в «замороженных» тестах.** `pages.yml` менял ENV-53; П5 (truth/generate_data/manifest — ENV-08a-fix, ENV-37b; README — ENV-60; добавлен `manifest.json`); П4 (practice.ipynb — ENV-09e, ENV-37c; data/* — ENV-37c, два файла добавлены; README — ENV-60) | AI_10 ×1; AI_12 ×2; AI_24_parity ×2; AI_30 INV-6 ×2; AI_31 INV-5 ×3 |
| C | **Устаревшие ожидания структуры генератора П4** (practice-data/1: `main`, `truth_table`, `write_csv` через `StringIO`) | AI_29 `test_inv_3_ast`; AI_30 `CSV_COLUMNS` (упало бы сразу после A) |
| D | **Окружение.** В образе без venv нет `sys.prefix/pyvenv.cfg` → `FileNotFoundError` до хука песочницы. Фикстура `engine-p5` собрана 2026-12-07 в другом окружении: CR1-статистика (`cluster_p`, `se_cluster`, `de_emp`) разошлась в последних цифрах (относительно ≈ 1e-14) | AI_08 ×1; AI_24_registry `test_inv_24_7_fixture_rebuild_equal_except_commit` |

Ни одно падение не было «плохим тестом»: инварианты сохранены, записи слоёв (`tests/later_edits.py`) снабжены
детекторами по прецеденту ENV-25b (каждая запись красная на подмене).

## 2. Падение → действие → результат

| Тест (падение на `dc0ebf2`) | Причина | Действие | Результат |
|---|---|---|---|
| AI_08 `test_f1_fs_modification_outside_work_blocked` | D: `open(sys.prefix/pyvenv.cfg)` — файла нет в образе | Дескриптор для `fchmod` — файл стандартной библиотеки (`os.__file__`, корень только для чтения); новая обязательная проверка `open_ro_sys_file == allowed` (отказ `chmod` не из-за `open`) | pass |
| AI_10 `test_inv5_course_untouched` | B: `pages.yml` ← ENV-53 | Запись `WORKFLOW_EDITS = {pages.yml: "ENV-53"}`, `untouched_errors == []`, состав дерева HEAD == база; новый `test_inv5_course_record_detector_is_red` | pass |
| AI_12 `test_inv6_p5_untouched`, `…_named_and_live` | B: П5 ← ENV-37b/60, добавлен `manifest.json` | Состав = база ∪ `P5_ADDED`; цепочка записей `P5_LATER_EDITS`; «слой снят» (родитель ENV-08a-fix): 5 ошибок, 1 мёртвая запись, 3 «санкционированной записи нет»; manifest без записи → `AssertionError` | pass |
| AI_15 ×5 (`inv2_distribution[p4-group]`, `inv3_no_network`, `inv4_snapshot[correct/naive-ni]`, `inv5_p4_final`) | A: фикстура `variants-p4` устарела | Пересборка фикстуры (entropy 20261208) в образе; решения кейса на новые колонки | pass (24/24, вкл. slow) |
| AI_24_parity `test_inv_24_3_*` ×2 | B: П5 data/ ← ENV-37b, `manifest.json` добавлен | Состав = база ∪ `DATA_ADDED`; цепочка записей; дифф `cluster_p` с родителем ENV-08a-fix (`0.48359101452808007` → `0.4835910145280843`) — как прежде; manifest без записи → `AssertionError` | pass |
| AI_24_registry `test_inv_24_7_fixture_rebuild_equal_except_commit` | D: фикстура из другого окружения | Пересборка ключей и реестра `engine-p5` в образе (данные побайтно прежние — проверено скриптом) | pass (26/26 вместе с AI_24_parity) |
| AI_29 `test_inv_2_negative[c-revenue-no-booking]` | A/C: breaker по `booked` | Breaker C0 через `revenue_rub = 1` при `converted == 0` | pass |
| AI_29 `test_inv_3_ast` | C | AST `main()`: `check_scenario` ×1 → `write_csv` ×2 → `save_manifest` → только `print` → `return checks`; `__main__` вызывает `main`; писатели только в `write_csv` (`to_csv` в `StringIO`, `Path.write_text` utf-8/`newline=""`) | pass (11/11) |
| AI_30 4 failed + 7 errors | A + B + C | `Session._write_truth_key()`; `CSV_COLUMNS` новой схемы, сверенные с `data/manifest.json` П4; INV-6: записи `P4_LATER_EDITS`, `P4_ADDED`, детектор | pass (21/21) |
| AI_31 ×3 | B | Записи `P4_LATER_EDITS` (practice.ipynb: ENV-09e → ENV-37c; README: ENV-60); родитель ENV-09e-p4 — «санкционированной записи нет» по обоим файлам; детектор README → `≠ версии коммита ENV-60` | pass (17/17, вкл. slow e2e) |

## 3. Правки `ai-track/**` (минимально, по причине A/D)

- `ai-track/variants/p4/build.py`: `Session.__init__` пишет ключ истины во **временный рабочий каталог**
  (`workdir/data/<truth.csv>`) функциями самого генератора (`truth_table` + `write_csv`; имя файла — по `GRAIN`
  генератора, роль `truth`). Значения ключа — константы `TRUE_PARAMS`, от зерна не зависят. В выход сборки файл
  не попадает (`write_outputs` не тронут, DL-21). Единственная правка кода подсистемы вариантов.
- `ai-track/fixtures/cases/p4-group/{correct,naive-ni}/src/solution.py`: метрика когорт — `converted`
  (было `booked`), выручка — `revenue_rub` (было `revenue`). Формулы и пороги не менялись.
- `ai-track/fixtures/variants-p4/` — пересборка (той же командой из README, в образе): `registry.csv`,
  `keys/p4-group-sequential/v-f92affea5b89.json`, `data/v-f92affea5b89/manifest.json`, `task.json`. Зёрна кандидатов
  идут от entropy, поэтому ID и число кандидатов прежние: 16, принят 16-й `v-f92affea5b89` (сид `7330304495613005947`),
  отбраковки M3 ×7, C3 ×5, M1/M4/M7 ×1. CSV 168 455 строк, sha256 `1c0c40613670352e8a1f798110342797ce1dfd7abeb92010d84584d395b1a8ae`.
  Ключ: `stop_day_gst` = 4, `harm_day` = 12, `ni_upper_min` = 0.0033790485078346692 (день 26),
  `cancel_p1_d14` = 0.00036223291478625096. `generator.commit` = `222d360` (HEAD на момент пересборки, дерево грязное
  по `build.py` — `--allow-dirty`, как и в исходной сборке AI-30: `5adb827` при фиксации в `3a4f104`). Первая строка
  README фикстуры (`FIXTURE_FIRST_LINE`) сохранена, добавлена заметка о пересборке.
- `ai-track/fixtures/engine-p5/` — пересборка в образе (entropy 20261207): только `registry.csv`
  (`generator_commit`) и два ключа; `assignments.csv`, `orders.csv`, `manifest.json` побайтно прежние. В ключах
  изменились только последние цифры CR1 (например, `v-a1ccdcb1f74d`: `cluster_p` 0.40160058376026964 →
  0.40160058376027574, `se_cluster` 0.621284604183266 → 0.6212846041832635, `de_emp` 26.23764235419073 →
  26.23764235419052). `tests/test_AI_24_registry.py` не менялся. Заметка в README фикстуры.
- `ai-track/variants/p4/README.md`: одна фраза — `Session` пишет `data/truth.csv` во временный каталог, в выход
  сборки он не попадает.
- `ai-track/generators.toml`: только комментарий шапки («истина не пишется файлом, кроме П3» — устарел: с ENV-37c
  файл ключа пишет и П4); таблицы `[p4]`/`[p3]` не менялись (`test_inv_5_registry` AI-29 — точное равенство).

## 4. Что держат тесты теперь

- **AI_08**: вне рабочего каталога `truncate/chmod/fchmod/chown/utime/xattr/rename/remove/shutil.*` → `PermissionError`,
  файлы не изменились; чтение из корня интерпретатора разрешено (`allowed`) — отказ `fchmod` не объясняется отказом `open`.
- **AI_10**: состав `.github/workflows/` HEAD == база; каждый файл строго равен версии самого позднего коммита своей
  задачи (ENV-53) или базы; задачи вне записи файл не трогали; в worktree ровно HEAD. Детектор: подмена → «≠ версии
  коммита … (ENV-53)», родитель коммита или пустая запись → «изменён относительно базы».
- **AI_12, AI_24_parity** (П5): состав = база ∪ `data/manifest.json`; `truth.csv` изменён только ENV-08a-fix (одна
  цифра `cluster_p`) и ENV-37b (длинный формат `scope,key,value,kind,unit`); генератор и манифест — ENV-37b; README —
  ENV-60; задачи вне записей файлы не трогали. Детекторы подмен — красные и называют файл.
- **AI_15, AI_31 e2e**: репетиция p4-group на пересобранной фикстуре — `correct` проходит все проверки, `naive-ni`
  падает ровно по `ni_upper_min` (наивная верхняя граница выше истинного минимума эффекта).
- **AI_29**: самопроверка C0–C3 на данных practice-data/1, breaker C0 по новой схеме (`revenue_rub` при
  `converted == 0`), AST `main()` нового генератора.
- **AI_30**: сборка вариантов на новом ноутбуке без сети; `CSV_COLUMNS` == манифест П4 == заголовок CSV; детерминизм
  (две сборки), воспроизведение фикстуры, критерии M1/M2/M4/C3, исчерпание (код 2); INV-6: состав П4 = база ∪
  `data/{truth.csv,manifest.json}`, записи `practice.ipynb: (ENV-09e, ENV-37c)`, `README.md: ENV-60`,
  `data/*: ENV-37c`; детектор по каждому наблюдаемому файлу и по добавленным файлам без записи.
- **AI_31**: слой ENV-09e-p4 — только outputs/seed (сравнение с родителем) и «живой» (файл равен версии коммита
  ENV-37c, позже которого ноутбук не трогали); детекторы подмен ноутбука и README.

Неподтвердившееся: в промежуточном прогоне на рабочем дереве один раз упал AI_30 `test_inv_2_deterministic`
(отличался один ключ). Не воспроизведено: две отдельные сборки в разных процессах идентичны
(`reports-local/_env63c/p4-build-diff.log`), все последующие прогоны (3 пары) зелёные; прогон совпал по времени с
двумя чужими коммитами в общий чекаут (HEAD сместился в 13:47 и 13:52). Правок не делалось.

## 5. Skip / xfail

Нет. Все 28 падений закрыты исправлением; ни один инвариант не ослаблен и не снят.

## 6. Прогоны (Docker `course-tests:latest`, `--network none`, `-p no:cacheprovider`)

| Прогон | Результат |
|---|---|
| Долг, чистый `dc0ebf2` | `21 failed, 651 passed, 11 skipped, 14 deselected, 7 errors in 1546.02s` |
| AI_30 целиком, рабочее дерево | `1 failed, 20 passed in 1152.81s` — упал мой новый код теста (имена из `git ls-files` с экранированием); исправлено (`le.tracked`) |
| Быстрый набор (AI_08, AI_10, AI_12, AI_24_parity, AI_29, AI_30 `-k inv_6`, AI_31 not slow) | `2 failed, 105 passed, 19 deselected in 102.70s` — две неточности моих ожиданий (AST `write_text`, текст ошибки без записи); исправлены |
| AI_29 после правок | `11 passed in 2.35s` |
| AI_31 целиком (вкл. slow e2e) после пересборки фикстуры | `17 passed in 33.83s` |
| AI_24_registry + AI_24_parity после пересборки engine-p5 | `26 passed in 62.12s` |
| AI_15 целиком (вкл. slow репетиции) | `24 passed, 56 warnings in 122.59s` |
| **Финал: чистый клон `222d360` + коммит ENV-63c, `tests/test_AI_*.py -m "not slow"`** | `682 passed, 11 skipped, 14 deselected, 140 warnings in 1486.74s (0:24:46)` — 0 failed, 0 errors |
| **Там же, `-m "slow"`** | `10 passed, 4 skipped, 693 deselected in 974.41s (0:16:14)` |
| `site/build_site.py` (клон) | rc 0 (`playbook pages: 5`, `bank pages: 9`, `env: lessons 24, slides 494`; в образе, на том же клоне) |

Число тестов 679 → 682: +1 — детектор записи AI-10 (ENV-63c), +2 — ENV-38 (`test_AI_core_untouched`). Все 11 skipped
в not slow — прежние (ENV-37d-fix2: подсистема варианта П3 AI-трека построена на удалённом генераторе, нужен редизайн —
отдельная задача); в slow 4 skipped — те же плюс ручной прогон `AI_P3_PANEL_DIR`. После финального прогона изменена
только строка docstring `test_AI_10` (уточнение текста без записи) — файл перепроверен в клоне: `36 passed` (AI_10, AI_12).

## 7. Строки для белого списка `tests/test_ENV01.py` (файл вне границ — правит ведущий)

```python
    # ENV-63c: долг AI-трека после ENV-37b/37c, ENV-53, ENV-60 — тесты, фикстуры и подсистема вариантов, отчёт кодера.
    r"^tests/test_AI_08\.py$",
    r"^tests/test_AI_10\.py$",
    r"^tests/test_AI_29\.py$",
    r"^ai-track/variants/p4/(build\.py|README\.md)$",
    r"^ai-track/fixtures/cases/p4-group/(correct|naive-ni)/src/solution\.py$",
    r"^ai-track/fixtures/variants-p4/(README\.md|registry\.csv|task\.json|keys/p4-group-sequential/v-[0-9a-f]{12}\.json|data/v-[0-9a-f]{12}/manifest\.json)$",
    r"^ai-track/fixtures/engine-p5/(README\.md|registry\.csv|keys/p5-group-clusters/v-[0-9a-f]{12}\.json)$",
```

Уже есть в списке: `^tests/test_AI_(12|24_parity|30|31)\.py$` (ENV-25b), `^ai-track/generators\.toml$`
(ENV-37d-fix2), `^reports/coder-ENV-63c\.md$` (ENV-01, `c24d854`).

## 8. Коммит

52c1d9e0472c955bf0e70aa553a96ea3297bb647 ENV-63c: долг AI-трека — …

Родитель `2a485fb` (ENV-63a: отчёт кодера). Финальный прогон сделан в чистом клоне `222d360` + техкоммит `e184f26` с теми же 21 файлом кода/тестов (сверено по sha256; отличие коммита от проверенного дерева — только строка docstring `test_AI_10`, перепроверена отдельно, — и этот отчёт). Хеш дописан после коммита (прецедент ENV-37d-fix2): эта правка отчёта не закоммичена.
