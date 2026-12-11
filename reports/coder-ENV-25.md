# ENV-25 — база тестов под перевыполнение ENV-09 (отчёт кодера, круг 1)

Ревизия до правок: `32fb9c7` (ветка `autonomous-merged`). Эталон красных — Docker-прогон на `32fb9c7`
(`reports-local/final-fast2.log`: 4008 passed, 44 failed, 3 skipped, 2 errors) — чистый checkout **без правок
этой задачи**: это и есть доказательство класса «окружение» (все перечисленные красные воспроизводятся на нетронутом
HEAD). Локальные прогоны «до» (Windows, `.venv-tests`, Python 3.13.3): `reports-local/env25-A-before.log`,
`reports-local/env25-B-before.log` — сняты до первой правки.

Локальное окружение отличается от эталонного (Windows/3.13 вместо Linux/3.12), поэтому локально есть дополнительные
красные, которых нет в Docker-списке (AI_08 ×~27, AI_24_registry, AI_30, B13h, V8, B13_P5, `test_inv_4_generator_run_p4`,
`test_neg_8_p3_stub_and_socket_block_network` — кодировка cp1251 в stderr подпроцессов и т. п.). Сверка ведётся
по Docker-списку из 44 failed + 2 errors.

Попытка второго доказательства «на чистой копии родителя» (`git worktree add` на `32fb9c7` вне каталога репозитория)
не удалась по причине окружения, не тестов: python не смог создать ни одного временного каталога
(`FileNotFoundError: No usable temporary directory found`, лог `reports-local/env25-parent-proof.log`); worktree удалён.
Worktree внутри репозитория не создавался, чтобы не мешать идущему итоговому прогону.

## 1. Классификация красных (Docker-список, `32fb9c7`)

Классы: **(а)** долг базы под ENV-09/ENV-трек — инвариант заморожен на HEAD до перевыполнения; **(б)** окружение —
красный без правок задачи, причина в образе/ОС; **(в)** предсуществующий дефект или не диагностировано — нужна карта.

| Файл | Тест | Причина | Класс | Действие |
|---|---|---|---|---|
| test_AI_core_untouched | `test_inv_1_core_bytes_equal_base` | л01, ячейки 51 `xj6SoUaCNjh7` и 63 `uPv5zbq-DLwI`: ENV-15 (`a3f118b`) увеличила отступы строк вложенных списков (2→3, 4→5 пробелов), правило ENV-09 в markdown разрешает только числа | (а), ENV-15 | переведено: `INDENT_EDITS` + защита + детекторы |
| test_AI_core_untouched | `test_env09_pristine_copies_pass` | то же (копия HEAD л01) | (а) | переведено |
| test_AI_core_untouched | `test_neg_env09_source_outside_seed` | то же (лишняя ошибка «вне чисел» рядом с ожидаемой) | (а) | переведено |
| test_AI_core_untouched | `test_neg_env09_seed_line_outside_first_cell` | то же | (а) | переведено |
| test_AI_core_untouched | `test_neg_env09_seed_call_core_vs_noncore` | то же | (а) | переведено |
| test_AI_core_untouched | `test_neg_env09_cells_and_metadata` | то же | (а) | переведено |
| test_AI_core_untouched | `test_neg_env09_markdown_only_numbers` | то же | (а) | переведено |
| test_B04 | `test_inv_4_p2_outputs_match_parent_outside_new_cells` | П2: ENV-09e-p2 (`9d6b609`) перенёс outputs в 14 базовых ячейках вне списка новых; эталон был — родитель `d67f29a^` | (а), ENV-09e-p2 | переведено: `P2_LATER_EDITS` |
| test_Q05 | `test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source` | П4: ENV-09e-p4 (`3ea4960`) — outputs 29 code-ячеек из 58, строка SEED в `cell-002`, версии ячеек Q21/Q22/Q23/Q27 | (а), ENV-09e-p4 | переведено: слой `ENV09_LAYER` + цепочка |
| test_Q21 | `test_inv_4_head_nb_boundary_no_violations` | вложенный запуск A-INV-3 `test_Q05` → тот же корень | (а) | закрывается корнем |
| test_Q22 | `test_inv_5_a_inv_3_green_on_head` | то же | (а) | закрывается корнем |
| test_Q23 | `test_inv_4_a_inv_3_green_on_head` | то же | (а) | закрывается корнем |
| test_B17a | `test_inv_6_regression_suites_green[tests/test_B04.py]` | вложенный `test_B04` → корень INV-4 П2 | (а) | закрывается корнем |
| test_B17b | `test_inv_5_regression_suites_green[B04]` | то же | (а) | закрывается корнем |
| test_B17b | `test_inv_5_regression_suites_green[B17a]` | вложенный B17a → B04 | (а) | закрывается корнем |
| test_B18 | `test_inv_5_e_detectors_b01_b03_b04_pass_on_worktree` | вложенные B01/B03/B04 | (а) | закрывается корнем |
| test_Q07 | `test_inv_4_regression_files_not_slow_pass` | вложенные `test_B04.py`/`test_Q05.py` | (а) | закрывается корнем |
| test_Q16 | `test_inv_5_consumer_tests_pass` | вложенный `test_B04.py` | (а) | закрывается корнем |
| test_Q05 | `test_a_inv_1_requirements_are_c2_against_a_base` | файл пинов после ревизии A переписан задачами ENV-трека (`7845979` ENV-02a, `ba55157` ENV-22): +36 имён (anyio, anywidget, nbconvert…), llvmlite 0.47.0→0.50.0, numba 0.65.1→0.68.1, numpy 2.4.6→2.5.5, pytensor 2.38.3→2.38.2 | (а), ENV-02a/ENV-22 | **не переведено** (не хватило бюджета): нужна поимённая запись «задача → имена/пины» с защитой |
| test_Q05 | `test_inv_4_corpus_imports_are_in_requirements` | `test_ENV02.py`, `test_ENV14.py` импортируют `websocket`, `test_ENV09.py` — `runner`; распределения не описаны в `tests/requirements-tests.txt` | (в) кандидат: реальный пробел ENV-02/ENV-09/ENV-14 | **не переведено** — не ослаблять, нужна карта |
| test_Q15 | `test_inv_5_q15_commits_touch_only_whitelist_and_code_untouched` | `tests/exec_helpers.py` изменён после Q15 задачей `80b3e3d ENV-09b` (инструмент фигур); белый список Q15 этого не знает | (а), ENV-09b | **не переведено**: нужна запись поздней правки с защитой |
| test_Q16 | `test_inv_4b_p4_output_changed` | детектор Q16 подменяет `+0.17`→`+0.47` в `stream.text` ячейки `cell-072` П4; после ENV-09e-p4 подмена не попадает в текст вывода (`'+0.47' in …` ложно, в выводе «Дни 8–28: +0.17 п.п.») — формат хранения вывода изменился | (а), ENV-09e-p4 — точная причина не доказана | **не переведено** |
| test_AI_28 | `test_inv5_p3_untouched` | П3 `practice.ipynb` отличается от базы AI-28 — ENV-09e-p3 (`ad28436`) | (а), ENV-09e-p3 | **не переведено**: «равен версии ENV-09e-p3, differs от базы только outputs + SEED» |
| test_AI_31 | `test_inv5_p4_untouched` | П4 `practice.ipynb` — ENV-09e-p4 (`3ea4960`) | (а), ENV-09e-p4 | **не переведено** (тот же рецепт) |
| test_AI_30 | `test_inv_6_artifacts_not_in_git` | в списке «артефактов» П4 `practice.ipynb` (и `data/generate_data.py`) — перевыполненный ENV-09e-p4 ноутбук | (а) кандидат, не доказано | **не переведено** |
| test_AI_12 | `test_inv6_p5_untouched` | П5 `data/truth.csv` изменён `f18ec5a ENV-08a-fix` (эталон не утекает в student) — не ENV-09 | (а)-аналог: долг под ENV-08a-fix | **не переведено** |
| test_AI_24_parity | `test_inv_24_3_p5_data_untouched` | то же (`truth.csv` П5) | то же | **не переведено** |
| test_AI_24_registry | `test_inv_24_7_fixture_rebuild_equal_except_commit` | то же (реестр(fixture) П5 разошёлся после `f18ec5a`) | то же | **не переведено** |
| test_B14a | `test_inv_5_solution_details_count_matches_tags` | `(55, 550)`: сборка сайта даёт 55 `<summary>Решение` в `docs/**/*.ipynb` против 550 solution-ячеек корпуса — **не диагностировано**; возможен реальный дефект сборки (ENV-20 `e52cae6`) или среды образа | (в) — нужен диагноз | **не переведено, не ослаблено** |
| test_B17site | `test_inv_5_b14a_inv5_and_b01_green` | вложенный B14a INV-5 → корень `(55, 550)` | (в) | остаётся красным |
| test_B30 | `test_inv_5_regression_nested_runs_green` | вложенный B14a INV-5 → корень `(55, 550)` | (в) | остаётся красным |
| test_B17b | `test_inv_5_regression_suites_green[B17site]` | вложенный B17site → B14a | (в) | остаётся красным |
| test_B17b | `test_inv_5_regression_suites_green[B30]` | вложенный B30 → B14a | (в) | остаётся красным |
| test_B06a | `test_inv_6_site_builds_and_b01_b05_suites_green` | вложенные наборы b01–b05 (среди них B04); локально падает по кодировке вывода подпроцесса (`stdout = None`), в режиме UTF-8 — по кодировке же в B05; **причина красного в образе не подтверждена** | (а) кандидат / нужен диагноз | **не подтверждено**: нужен прогон b01–b05 в образе |
| test_B13_P5 | `test_inv_1_proverte_sebya_heading_has_4plus_details` | в П5 две ячейки `^#+ .*Проверьте себя` (индексы 42, 43), тест ждёт одну; какая задача добавила — не установлено | (в) — нужен диагноз | **не переведено** |
| test_B13h | `test_inv_6_changed_paths_within_allowed_set` | в рабочем дереве 6 незtracked-файлов `docs/design/course-presentation.*`, `docs/design/one-pager-course-1.*` (не мои, не удалял); в образе — не диагностировано | (б)/(в) | остаётся красным |
| test_Q08 | `test_inv_1_c_executes_and_matches_05_numerically` | нет `/work/.venv-tests/bin/python` (жёстко POSIX-путь к venv, в образе venv другой) | (б) | остаётся, вне объёма |
| test_Q08 | `test_inv_2_b11_func_prefix_runs_in_clean_process` | то же | (б) | остаётся |
| test_Q08 | `test_inv_3_constant_stub_rejected` | то же | (б) | остаётся |
| test_Q08 | ERROR `test_info_rate_half_reference_close_to_half` | то же (fixture) | (б) | остаётся |
| test_Q08 | ERROR `test_inv_3_reference_solution_passes` | то же (fixture) | (б) | остаётся |
| test_B07a | `test_inv_4_task1_check_rejects_lazy_clean_logs` | `нет /work/.venv-tests/bin/python` (строка ошибки в логе) | (б) | остаётся |
| test_B07a | `test_inv_4_task1_check_accepts_reference_solution` | тот же предикат venv (один fixture/константа) | (б) | остаётся |
| test_V5 | `test_inv_5_test_b07c_green_on_head` | жёстко `.venv-tests/bin/pytest` (POSIX-путь), в образе его нет | (б) | остаётся |
| test_V8 | `test_inv_1_rev_legend_clear_of_crossings` | нет шрифта Liberation в образе (метрики легенды) | (б) | остаётся |
| test_AI_08 | `test_f1_fs_modification_outside_work_blocked` | POSIX-права: `fchmod_ro_fd` под root в образе даёт `FileNotFoundError` вместо `PermissionError` | (б) | остаётся |

Итого 46 строк = 44 failed + 2 errors Docker-списка. Из них: переведено напрямую 3 файла — 9 тестов (7 `test_AI_core_untouched`,
INV-4 `test_B04`, A-INV-3 `test_Q05`); закрывается корнями 9 вложенных (Q21, Q22, Q23, B17a, B17b ×2, B18, Q07, Q16);
10 — окружение (б); 18 не закрыто (17 без перевода/диагноза + B06a).

## 2. Переводы: что именно разрешено

Записи называют задачу, которая изменила ячейку/файл; «разрешить всё» нет ни в одной записи.

1. `tests/test_B04.py` — `P2_LATER_EDITS = {NBP2: "ENV-09e-p2"}`. Эталон outputs ячейки П2 — версия самого позднего
   коммита цепочки «ENV-09e-p2 + ENV-09a…e», достижимого из `B04_LATER_FROM` (по умолчанию HEAD) и новее родителя
   B04; без записи — родитель. Слой вправе относительно **родителя своего коммита**: только `outputs`/
   `execution_count` code-ячеек и **одна** добавленная строка `SEED = <целое>` в **первой** code-ячейке; id, порядок,
   тип, metadata, markdown и source остальных ячеек — как у родителя.
2. `tests/test_Q05.py` — `ENV09_LAYER = "ENV-09e-p4"`, `SEED_CELL = "cell-002"`. (1) `_later_cells` для ячейки записи
   `LATER_EDITS` берёт самый поздний коммит цепочки «задача записи + ENV-09a…e». (2) `nb_boundary_violations(…, layer=…)`:
   HEAD обязан быть **строго** равен версии слоя; относительно A_BASE code-ячейка различается сверх прежнего только
   `outputs`/`execution_count` и одной добавленной строкой SEED ровно в `cell-002`. Списки id, metadata/nbformat,
   `cell-041` (только source) и `q06-p4-aa-mcse` — как прежде. Слой неприменим (REV старше ENV-09e-p4) — правило исходное.
3. `tests/test_AI_core_untouched.py` — `INDENT_EDITS = {("01", "xj6SoUaCNjh7"): "ENV-15", ("01", "uPv5zbq-DLwI"): "ENV-15"}`.
   В двух записанных markdown-ячейках лекции 01 дерево может отличаться от базы ещё и **отступами строк** (текст без
   отступов тот же; числа — по прежнему правилу). Коммит ENV-15 — самый поздний в цепочке «ENV-15 + ENV-09a…e», меняет
   ноутбук ровно в записанных ячейках и только отступами (отступ не уменьшается, число строк то же).

Ни один тест не удалён и не переименован; `tests/README.md` — три записи «История правок: ENV-25» (в конце списка).

## 3. Детекторы (мутации), вывод — `reports-local/env25-mutations.log`

| Файл | Мутация | Результат |
|---|---|---|
| test_B04 | слой `9d6b609` как есть | `[]`; outputs перенесены в 16 ячейках (14 вне списка новых) |
| test_B04 | `B04_LATER_FROM` = родитель слоя | INV-4 красный: 14 ячеек |
| test_B04 | HEAD + подмена outputs `adba2f96` | `['adba2f96']`; без мутации `[]` |
| test_B04 | слой + `x = 1` / `SEED = 2026` в первой code-ячейке `a6b26eac` | 1 ошибка «сверх outputs и строки SEED…» |
| test_B04 | слой + `SEED = 2026` в `491c830f` (не первая code-ячейка) | 1 ошибка |
| test_B04 | слой + слово в markdown `87cd12a0`; слой + metadata | по 1 ошибке |
| test_Q05 | слой `3ea4960` как есть | `[]`; outputs в 29 code-ячейках из 58; SEED строкой в `cell-002`: True |
| test_Q05 | слой + `x = 1` / вторая `SEED` в `cell-002`; `SEED` в `cell-004`; слово в `cell-000`; metadata | по 1 ошибке «слой меняет […]» |
| test_Q05 | A-INV-3: HEAD со слоем / без слоя | `[]` / 28 нарушений |
| test_Q05 | HEAD + outputs `cell-008` | ровно `['cell-008: ≠ версии слоя ENV-09e-p4']` |
| test_Q05 | HEAD + source `cell-039` / + metadata `cell-039` | 3 / 2 нарушения, все с именем `cell-039` |
| test_AI_core | слой `a3f118b` как есть | `[]`; изменены ровно `uPv5zbq-DLwI`, `xj6SoUaCNjh7` |
| test_AI_core | слой + строка / слово в записанной ячейке, отступ в ячейке вне записи, строка в code-ячейке | по 1 ошибке |
| test_AI_core | слой + metadata; мёртвая запись (ячейка = родитель) | по 1 ошибке |
| test_AI_core | дерево без допуска отступов / с допуском | ровно 2 ошибки (ячейки 51, 63) / `[]` |

Эти же мутации зашиты в тесты (по одной ошибке на мутацию): `test_inv_4_p2_later_edit_is_outputs_only_and_live`,
детектор внутри `test_inv_4_p2_outputs_match_parent_outside_new_cells`, `test_a_inv_3_env09_layer_is_outputs_seed_only_and_live`,
`test_a_inv_3_detector_mutated_cell_039_and_cell_008_fail_in_memory`, `test_env15_indent_layer_guards`,
`test_neg_env15_indent_detectors`.

## 4. Итоговый прогон (локально, Windows / Python 3.13.3 / `.venv-tests`)

Команда: `pytest tests/test_AI_core_untouched.py tests/test_Q05.py tests/test_B04.py tests/test_B17a.py tests/test_B17b.py
tests/test_B17site.py tests/test_B18.py tests/test_B30.py tests/test_Q21.py tests/test_Q22.py tests/test_Q23.py
tests/test_Q15.py tests/test_B06a.py tests/test_B13h.py tests/test_B13_P5.py tests/test_B14a.py -q -m "not slow"`.

Три переведённых файла отдельно (`-m "not slow"`): `test_B04.py` — 17 passed; `test_AI_core_untouched.py` + `test_Q05.py`
+ `test_B04.py` вместе — 83 passed, 4 failed (все 4 — не переводились: 2 локальных Windows-красных AI_core и 2 корня Q05
A-INV-1 / INV-4 из таблицы).

Результат (локально, 10:35:29–10:46:36): `34 failed, 462 passed, 25 deselected, 25 warnings in 664.38s (0:11:04)`;
полный лог — `reports-local/env25-final.log` (игнорируется, в коммит не входит). Хвост:

```
FAILED tests/test_B13h.py::test_inv_6_changed_paths_within_allowed_set - Asse...
FAILED tests/test_B13_P5.py::test_inv_1_proverte_sebya_heading_has_4plus_details
FAILED tests/test_B14a.py::test_inv_3_c_value_error_cases[02] - AttributeErro...
FAILED tests/test_B14a.py::test_inv_3_c_value_error_cases[05] - AttributeErro...
FAILED tests/test_B14a.py::test_inv_3_d_bootstrap_seed_reproducible[02] - Att...
FAILED tests/test_B14a.py::test_inv_5_solution_details_count_matches_tags - A...
34 failed, 462 passed, 25 deselected, 25 warnings in 664.38s (0:11:04)
```

Сверка 34 локальных красных с Docker-списком (46):

- **Зеленели после перевода — 18 из Docker-списка**: 7 тестов `test_AI_core_untouched`, INV-4 `test_B04`,
  A-INV-3 `test_Q05`, `test_Q21::test_inv_4_head_nb_boundary_no_violations`, `test_Q22::test_inv_5_a_inv_3_green_on_head`,
  `test_Q23::test_inv_4_a_inv_3_green_on_head`, `test_B17a[tests/test_B04.py]`, `test_B17b[B04]`, `test_B17b[B17a]`,
  `test_Q07::test_inv_4_regression_files_not_slow_pass`, `test_Q16::test_inv_5_consumer_tests_pass` (17 — в прогоне
  выше) и `test_B18::test_inv_5_e_detectors_b01_b03_b04_pass_on_worktree` (в прогоне выше красный только из-за
  кодировки: дочерний pytest печатает cp1251, родитель читает UTF-8 → `stdout = None`; с `PYTHONUTF8=1` — зелёный).
- **Остались красными из Docker-списка — 12**: Q05 `test_a_inv_1_requirements_are_c2_against_a_base`,
  Q05 `test_inv_4_corpus_imports_are_in_requirements`, Q15 `test_inv_5_q15_commits_touch_only_whitelist_and_code_untouched`,
  B14a `test_inv_5_solution_details_count_matches_tags`, B17site `test_inv_5_b14a_inv5_and_b01_green`,
  B30 `test_inv_5_regression_nested_runs_green`, B17b `[B17site]`, B17b `[B30]`, B13_P5
  `test_inv_1_proverte_sebya_heading_has_4plus_details`, B13h `test_inv_6_changed_paths_within_allowed_set`
  (те же 6 чужих untracked-файлов `docs/design/*`), B06a `test_inv_6_site_builds_and_b01_b05_suites_green`.
- **Локальные, вне Docker-списка — 22** (окружение: Windows / Python 3.13 / cp1251): `test_AI_core_untouched` ×2
  (`test_inv_4_generator_run_p4`, `test_neg_8_p3_stub_and_socket_block_network`), детекторы `test_Q21`, `test_Q22`,
  `test_Q23` «…_when_later_from_base» (все три зелёные с `PYTHONUTF8=1` — причина только кодировка вывода подпроцесса),
  B17b `[B01]`, `[B03]` (зеленеют с `PYTHONUTF8=1`), B13h ×3, B13_P5 ×5, B14a ×7 (`AttributeError: 'NoneType'…`,
  локально `(55, 1624)`).
- Не входили в команду и не менялись (10, класс «окружение»): Q08 ×5, B07a ×2, V5, V8, AI_08.

18 + 12 + 10 = 46 — строк Docker-списка; «наших» (класс «долг базы под ENV-09», переведённых и оставшихся) в прогоне
выше — 11 красных + B06a; ни один из них не стал красным из-за этой задачи (все 12 были красными в Docker-списке).

Контрольный прогон с `PYTHONUTF8=1` (`tests/test_Q21`, `test_Q22`, `test_Q23` — детекторы; `test_B18`;
`test_B17b::test_inv_5_regression_suites_green`; `test_B06a::test_inv_6_site_builds_and_b01_b05_suites_green`;
`reports-local/env25-final-utf8.log`): `4 failed, 7 passed in 423.07s`. Зелёные: три детектора Q21/Q22/Q23, B18,
B17b `[B01]`, `[B03]`, `[B17a]`. Красные: B17b `[B17site]`, `[B30]` (корень B14a, ожидаемо); B17b `[B04]` — артефакт
режима UTF-8 на Windows (`NoSuchKernel: No such kernel named python3` в двух исполняющих тестах B04, которые эта задача
не трогала; в обычном прогоне `[B04]` зелёный); B06a — в режиме UTF-8 падает B05 по кодировке (`UnicodeEncodeError`
в пробе подпроцесса), т. е. причину красного B06a в Docker локально подтвердить или опровергнуть нельзя: нужен прогон
наборов b01–b05 в образе.

## 5. Что не закрыто

1. 18 красных из таблицы «не переведено/остаётся» — долг под ENV-09b/ENV-09e-p3/ENV-09e-p4/ENV-08a-fix/ENV-02a/ENV-22
   либо не диагностированные корни (B14a `(55, 550)` и 4 вложенных в него, B13_P5, B13h) либо неподтверждённый B06a.
   Рецепты для AI_28/AI_31/Q15 — в таблице.
2. Доказательство класса (б) «на чистой копии» сделано только базовым Docker-логом на нетронутом `32fb9c7` и локальными
   логами «до»; повторный прогон в worktree заблокирован окружением (нет writable temp вне каталога репозитория).
3. Эталонный Docker-прогон после правок не выполнялся (нет образа в этом окружении) — вложенные наборы подтверждены
   только локально; локальные Windows-красные в отчёт как «наши» не записываются.
