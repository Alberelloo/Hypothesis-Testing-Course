# ENV-63b — отчёт кодера: старый долг Q/V-трека (Q05, Q07, Q08, Q16, Q21–Q23, Q32, V5, V8)

Ветка `autonomous-merged`, база на момент старта `dc0ebf2` («ENV-01: белый список — отчёт ENV-62»). Воспроизведено
в каноническом окружении (Docker `course-tests:latest`, Python 3.12.16, все 143 закрепа
`tests/requirements-tests.txt`, `-m "not slow"`): **14 failed, 237 passed, 13 deselected, 2 errors** (12:48) — ровно
список ведущего (`reports-local/_env63b/baseline.log`).

Классификация: ни одно из 16 красных не является дефектом кода или контента курса. 10 — устаревшие ожидания/разбор
самих тестов после законных поздних правок (ENV-25b → ENV-34, ENV-37c, ENV-56a/60, окружение Docker), 6 — каскады
(Q07, Q16 ← test_B04; Q21, Q22, Q23 ← Q05). Код курса, ноутбуки, данные и тексты не менялись.

## 1. Что сделано

| № | Неисправность | Причина | Действие | Файл |
|---|---|---|---|---|
| 1 | Q05 `test_inv_4_corpus_imports_are_in_requirements` | `repo_local_modules` (ENV-25b) не знал пакетов верхнего уровня: `practice_kit/` (ENV-34) принят за сторонний дистрибутив | отслеживаемые `<пакет>/__init__.py` → локальный модуль; подтверждение + детектор | `tests/test_Q05.py` |
| 2–3 | Q05 A-INV-3 (основной + детектор) | после слоя ENV-09e-p4 лёг второй слой ENV-37c (a0d778a): source 6 ячеек П4 + перевыполнение; тест знал один слой | цепочка слоёв `LAYERS`, `_layer(rev)`, регистрация source-ячеек ENV-37c, общий `layer_violations`, страж по каждому слою, новый детектор | `tests/test_Q05.py` |
| 4–5 | Q07 `test_inv_4_regression_files_not_slow_pass`, Q16 `test_inv_5_consumer_tests_pass` | каскад: прогоняют `test_B04`, чьи 2 теста устарели после ENV-38 (л08) и ENV-37c (П2) | сами не менялись; зелёные после коммитов B-трека `c203434` (ENV-38) и `fae0265` (ENV-63a) | — |
| 6–10 | Q08 (3 failed + 2 errors) | `VENV_PY = .venv-tests/bin/python` — путь вместо окружения (ENV-30: локальной venv нет; в контейнере интерпретатор — `/usr/local/bin/python`) | `pinned_python()`: окружение опознаётся по содержимому (все 143 закрепа), не по пути; `pin_errors`; 2 детектора | `tests/test_Q08.py` |
| 11 | V5 `test_inv_5_test_b07c_green_on_head` | тот же жёсткий путь `VENV_PY` | `q08.pinned_python()` | `tests/test_V5.py` |
| 12–14 | Q21 `…head_nb_boundary_no_violations`, Q22/Q23 `…a_inv_3_green_on_head` | каскад Q05 (зовут `nb_boundary_violations` / `_later_cells`) | не менялись; зелёные после п. 2–3 | — |
| 15 | Q32 `test_inv_4_frozen_sources_equal_base` | после `Q32_BASE` замороженные файлы законно меняли ENV-56a (d9bf1d4) и ENV-60 (8a5bc40) | регистр слоёв `FROZEN_LAYERS` (задача, полный хеш, sha256), точность + полнота + живость, детекторы | `tests/test_Q32.py` |
| 16 | V8 `test_inv_1_rev_legend_clear_of_crossings` | в образе `course-tests` нет Liberation Sans (только шрифты matplotlib): алиас Arial → Liberation Sans не действует, зазоры при подстановке шрифта не отвечают на вопрос INV-1 | проверка выполняется полностью при наличии шрифта; иначе именованный skip; детектор шлюза | `tests/test_V8.py` |

## 2. Диагноз → правка → почему инвариант не ослаблен

### 2.1 Q05 `test_inv_4_corpus_imports_are_in_requirements` — `{'practice_kit': ('practice-kit', […])}`

Диагноз. ENV-34 принёс в корень репозитория пакет `practice_kit/` (`practice_kit/__init__.py`, импортируют
`test_ENV34a.py`, `test_ENV34b.py`, `test_ENV34c_p1.py`). `repo_local_modules()` опознавал только файлы
`<каталог>/<модуль>.py` верхнего уровня (`figures/runner.py` → `runner`), каталог с `__init__.py` не опознавал, и
`norm("practice_kit")` превращал имя в «дистрибутив» `practice-kit`, которого нет в пинах. Ошибка разбора самого теста,
не пробел пинов.

Правка. `repo_local_modules`: отслеживаемый (`git ls-files`) путь ровно из двух частей `<имя>/__init__.py`, где
`<имя>` — идентификатор, даёт локальный модуль `<имя>`. `test_inv_4_local_repo_modules_and_dist_map_are_proven`
дополнен: `practice_kit` в локальных, `practice_kit/__init__.py` существует, `__init__` не попал в имена, оба
(`runner`, `practice_kit`) действительно импортируются корпусом и не попадают в `missing_distributions`. Новый
`test_inv_4_detector_repo_local_modules_only_tracked_top_level` (временный git-репозиторий): отслеживаемые
`figures/runner.py` и `foo_pkg/__init__.py` опознаны; **неотслеживаемый** `bar_pkg/__init__.py`, пакет глубже
верхнего уровня (`deep/kit/`) и имя `__init__` — нет; при подмене `corpus_imports`/`local_modules` импорт
`bar_pkg` по-прежнему попадает в `missing`. `EXCLUSIONS` пуст, сигнатуры `missing_distributions`/
`ai_track_local_modules` не менялись (их зовут `test_AI_04b_detectors.py`).

Не ослаблено: локальным считается только код, отслеживаемый git'ом, и только пакет верхнего уровня — такой же
импорт разрешается и в самом репозитории. Стороннее имя по-прежнему требует закрепа.

### 2.2 Q05 A-INV-3 — «source code-ячейки изменён» в cell-046/047/051/070/071/072

Диагноз. A-INV-3 сравнивает П4 на A_BASE с HEAD и с уровнем слоя перевыполнения ENV-09e-p4 (ENV-25). Поверх этого
слоя ENV-37c (`a0d778a`, `specs/ENV-37.md`, ADR 0043 D10/D11) перевёл П4 на единую схему данных: сверх
перевыполнения изменил source ровно шести ячеек (`cell-046` — текст; код `cell-047/051/070/071`: `booked → converted`,
`revenue → revenue_rub`; `cell-072`: константы истины читаются из `data/truth.csv`), строк `SEED` не добавил. Числа
не изменились — их держит `tests/test_ENV37c.py`. Для теста это «чужие» правки source.

Правка. (1) Запись слоёв `LAYERS = ((ENV-09e-p4, ENV-09a…e, ∅, SEED), (ENV-37c, ∅, {6 ячеек}, без SEED))` и
`_layer(rev)` — эффективный слой: самый поздний слой, чей коммит новее A_BASE и предок `rev`; им стал ENV-37c.
(2) Шесть ячеек ENV-37c внесены в `LATER_EDITS` (их эффективная версия — коммит слоя), `LAYER_TASKS` — темы всех
слоёв в цепочке `_chain_commit`. (3) `_later_cells`: запись применяется, только если найден коммит **самой** задачи —
иначе цепочка могла бы указывать на версию старше правки (латентная дыра семантики, вскрыта новым детектором; для
записей Q21–Q27 поведение не меняется: их коммиты старше слоёв). (4) `nb_boundary_violations(..., layer_task=…)` —
сообщение называет эффективный слой. (5) `layer_violations` (вместо `env09_layer_violations`): коммит слоя меняет
сверх outputs/execution_count только source ячеек записи (тип ячейки прежний) и одну строку `SEED` в `cell-002`
(ENV-09e-p4). Страж `test_a_inv_3_layer_commits_change_registered_cells_only_and_live` параметризован по слоям:
норма; живость (≥ 10 code-ячеек с перенесёнными outputs; множество ячеек с изменённым source **равно** записанному;
у ENV-09e-p4 строка `SEED` реально добавлена); мутации — строка кода в `cell-002`, вторая `SEED`, `SEED`/код вне
записи, слово в markdown вне записи, metadata любой ячейки (включая ячейку записи ENV-37c), удаление ячейки,
верхнеуровневое metadata — каждая даёт ровно одну ошибку с именем ячейки. (6) Детектор
`test_a_inv_3_detector_env37c_layer_off_is_red_and_names_registered_cells`: `Q05_LATER_FROM=<родитель ENV-37c>`
выключает слой → эффективный снова ENV-09e-p4, записи ENV-37c не применяются, проверка красная, названы все шесть
ячеек (у code — «source code-ячейки изменён», у markdown — «различаются ['source']»). Детектор подмены outputs
перенесён на эффективный слой; отключение слоёв на родителе самого раннего коммита по-прежнему красит outputs.

Не ослаблено: каждая ячейка HEAD по-прежнему **строго** равна версии эффективного слоя; относительно A_BASE
разрешены только outputs/execution_count, одна строка `SEED` в `cell-002` и source ровно шести названных ячеек —
и доказано, что коммит ENV-37c не тронул ничего сверх (то, что раньше было «красным без объяснения», теперь
записано и охраняется).

### 2.3 Q07 `test_inv_4_regression_files_not_slow_pass`, Q16 `test_inv_5_consumer_tests_pass` — каскад B-трека

Диагноз. Оба теста запускают соседние файлы как подпроцессы (Q07 — `test_B04/B06c/B16/B15a/B18/B12bank` с
`Q07_NESTED=1`; Q16 — `test_B04/B06c/Q11`). Красные давал `test_B04`: `test_inv_1_no_незначимо_безопасно_in_corpus`
(ENV-38 переформулировал правило решения в л08, ячейка `LVN8rbUz-P-P`) и `test_inv_4_p2_outputs_match_parent_outside_new_cells`
(ENV-37c перевыполнил П2). В границах ENV-63b файла `test_B04.py` нет.

Действие. Файлы Q07/Q16 не менялись. Обе причины закрыты B-треком: `c203434` (ENV-38, слой sha256 в стороже ядра) и
`fae0265` (ENV-63a, эталон outputs П2 со звеном ENV-37c). Итоговый прогон ниже — уже на `fae0265`.

Не ослаблено: оба теста выполняют те же наборы подпроцессов; списки не менялись.

### 2.4 Q08 (3 failed + 2 errors), V5 — `FileNotFoundError: …/.venv-tests/bin/python`

Диагноз. `VENV_PY = ROOT / ".venv-tests" / "bin" / "python"` — путь в unix-раскладке; локальной venv нет (ENV-30), в
каноническом окружении закреплённый интерпретатор — интерпретатор самого процесса (`/usr/local/bin/python`).
Доверие к пути не проверяло ничего: по этому пути мог стоять любой интерпретатор.

Правка. `pinned_python(venv=None)`: берёт `.venv-tests/bin/python`, если файл существует, иначе `sys.executable`;
перед возвратом сверяет интерпретатор с файлом закрепов через `pin_errors` (дочерний процесс, `python -I`, ≥ 100
закрепов) и падает с «… — не закреплённое окружение ADR 0028 (venv|интерпретатор процесса): N версий отличаются…».
Все места Q08 (inv_1, inv_2, fixture `task3_reference`, stub inv_3, `_execute_nb`, slow b07a/b11) и V5 переведены
на `pinned_python()`. Новые: `test_env_pinned_python_satisfies_file_pins` (Python 3.12, расхождений 0),
`test_env_pinned_python_detector_empty_venv_is_rejected` (пустая venv → AssertionError с «не закреплённое окружение
ADR 0028»), `test_env_pinned_python_detector_foreign_pin_is_named` (чужой закреп → назван: `numpy`, ожидаемый/фактический).

Не ослаблено — усилено: окружение опознаётся по содержимому (все 143 закрепа), а не по пути; B07c в V5 выполняется
тем же проверенным интерпретатором.

### 2.5 Q32 `test_inv_4_frozen_sources_equal_base` — «изменены замороженные файлы: […]

Диагноз. Требование «побайтно равны `Q32_BASE` (c9500dd)» устарело: после базы замороженные файлы законно меняли
ENV-56a (`d9bf1d4`: README курса под структуру читателя, `tests/hours_canon.py` — `NORM_LINE` без строки
«Критерий — …») и ENV-60 (`8a5bc40`: паспорт «> **Курс:**» убран из README занятий 10 и 16, `hours_canon.py`).
`PLAN.md` с базы не менялся. Никаких иных коммитов, тронувших замороженные файлы, в `Q32_BASE..HEAD` нет.

Правка. Регистр `FROZEN_LAYERS` в формате ADR 0042 (`PINNED_EDITS`: задача, полный хеш коммита, sha256 содержимого
после коммита); sha256 ENV-56a для `hours_canon.py` совпадает с записью `PINNED_EDITS_56A` в
`tests/test_AI_core_untouched.py`. Норма (`frozen_state_errors`): на HEAD файл равен базе **или** зарегистрированному
состоянию. Страж `test_inv_4_frozen_layers_exact_and_complete`: каждая запись точна (полный хеш разрешается, коммит
новее базы, тема коммита «<задача>: …», `git show <коммит>:<файл>` даёт записанный sha256, коммит реально трогает
файл); полнота (`frozen_history_errors`): каждый коммит `Q32_BASE..HEAD`, тронувший замороженный файл, зарегистрирован
и тронул **ровно** приписанные файлы; живость: HEAD отличается от базы ровно в файлах записи, `PLAN.md` — нет.
Детекторы (`test_inv_4_frozen_detectors`, всё в памяти): чужой байт в `hours_canon.py` → назван файл; регистр без
ENV-60 → HEAD-состояния часов и README 10/16 не принимаются (запись несущая); испорченный sha256 → состояния не
принимаются; незарегистрированный коммит, тронувший `PLAN.md`; коммит, тронувший сверх приписанного; коммит,
приписанный другой задаче. Тест переименован в `test_inv_4_frozen_sources_equal_base_or_registered_layers`.

Не ослаблено: база по-прежнему норма; всё, что не база, обязано совпадать с конкретным коммитом конкретной задачи
по sha256 и исчерпывающе перечислено; `PLAN.md` — только база.

### 2.6 V8 `test_inv_1_rev_legend_clear_of_crossings` — зазоры легенды < 10 px

Диагноз. Тест ставит алиас Arial → Liberation Sans и проверяет, что легенда REV не задевает скрещения (зазоры ≥ 10 px
и больше зазоров BASE). В образе `course-tests` нет Liberation Sans (нет системных шрифтов вовсе, только DejaVu/STIX/cm
из matplotlib): алиас не действует, `font_path` указывает DejaVu, зазоры при подстановке другого шрифта (A/B 189.95 px,
Interleaving 308.73 px против BASE 0.0/0.0) не отвечают на вопрос INV-1. С установленным `fonts-liberation` (эфемерный контейнер): `font_path` = `…/liberation/LiberationSans-Regular.ttf`, зазоры REV A/B 217.82 px,
Interleaving 348.48 px, BASE 22.39 / 5.19 px — проверка зелёная.

Правка. Тест рендерит REV и печатает зазоры в обоих случаях; шлюз — отсутствие «Liberation Sans» в списке шрифтов
matplotlib (не ОС и не путь): тогда `pytest.skip` с точной причиной, `font_path`, зазорами и способом устранить
(`fonts-liberation`, `reports-local/Dockerfile.tests`); при наличии шрифта — строго: `font_path` содержит
«Liberation» и зазоры ≥ 10 px по-прежнему. Новый `test_inv_1_detector_font_gate_is_presence_of_liberation`: подстановка
списка шрифтов переворачивает шлюз ровно вместе с наличием Liberation Sans.

Не ослаблено: вариант «считать зазоры DejaVu достаточным доказательством» отвергнут — для INV-1 это не строго.
Пропуск — не зелёный: он именован в `-rs`, а строгая ветка доказано зелёная при наличии шрифта. Рекомендация
ведущему: добавить `fonts-liberation` в `reports-local/Dockerfile.tests`, чтобы в каноническом окружении проверка
выполнялась полностью и skip исчез.

## 3. Прогоны (Docker `env63b-*`, `course-tests:latest`, `-m "not slow"`, `-p no:cacheprovider`)

- Базовая линия (`dc0ebf2`, чистый клон): **14 failed, 237 passed, 13 deselected, 2 errors** (12:48).
- По файлам после правок: `tests/test_Q05.py` → 34 passed, 2 deselected (3:46 → целевые 7 passed, 1:30);
  `tests/test_Q32.py` → 41 passed, 1 deselected (3 новых теста — 11.6 s); `tests/test_Q08.py` → 28 passed, 7 deselected;
  `tests/test_V5.py::test_inv_5_test_b07c_green_on_head` → 1 passed (11.05 s);
  `tests/test_V8.py` → 10 passed, 1 skipped (skip — п. 2.6), с `fonts-liberation` → 11 passed.
- Итоговый прогон на `fae0265` (все правки): `pytest tests/test_Q05.py tests/test_Q07.py tests/test_Q08.py
  tests/test_Q16.py tests/test_Q21.py tests/test_Q22.py tests/test_Q23.py tests/test_Q32.py tests/test_V5.py
  tests/test_V8.py tests/test_ENV01.py -q -m "not slow"` → **261 passed, 1 skipped, 13 deselected** (20:45), 0 failed
  (`reports-local/_env63b/final2.log`). Единственный skip — V8 INV-1 (п. 2.6), причина названа в `-rs`.
- `python site/build_site.py` → rc 0 (`lessons: 24, playbook pages: 5, bank pages: 9, env: lessons 24, slides 494`);
  в контейнере с `SITE_BUILD_DIR=/tmp/env63b_site_build`.

## 4. Коммит и что нужно от ведущего

Коммит: только `tests/test_Q05.py`, `tests/test_Q08.py`, `tests/test_Q32.py`, `tests/test_V5.py`, `tests/test_V8.py`,
`reports/coder-ENV-63b.md`; хеш — в финальном сообщении. `git add` явными путями (в дереве — незакоммиченные правки
других треков).

`tests/test_ENV01.py` не трогал. После коммита `test_ENV01E_diff_within_whitelist` будет красным, пока в `ALLOWED_RX`
не добавлена строка:

```python
    r"^reports/coder-ENV-63b\.md$",
```

Наблюдения вне границ (не правил):

- `tests/test_AI_31.py` (AI-трек) держит собственный сторож слоя ENV-09 для П4 — после ENV-37c ему нужна такая же
  регистрация слоя (задача ENV-63c).
- `reports-local/Dockerfile.tests`: без `fonts-liberation` V8 INV-1 в каноническом окружении пропускается (п. 2.6).
