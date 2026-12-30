> **Отменено ADR 0061** (P1-06: презентационный слой удалён).

# VIS-15 · Латентные красные полного набора после VIS-08a/09f/135/136: B04/Q11/Q16, B14a[02,05], ENV-06 (ENV-16), агрегаторы B-трека

**Статус:** todo.
**Трудоёмкость:** S–M.
**Найдено:** 2026-12-20, полный быстрый набор на `c245068` (Docker, лог `%LOCALAPPDATA%\Temp\vis136-full-final.log`):
**18 failed / 5304 passed / 129 skipped / 179 deselected** (2:56:24). Уникальных красных (без повторов из вложенных
прогонов агрегаторов): B04 — 1, Q11 — 1, Q16 — 1 (вложенный), B14a[02,05] — 2, ENV-06 — 2, B13h — 1 (untracked
`research/`, не курс), агрегаторы B17a/B17b/B17site/B18/B30/B06a/Q07 — остальные (падения вложенных B04/B14a).
Перепроверка целевым блоком на HEAD `aa858c0` (Docker, 2:56):
`tests/test_B04.py tests/test_Q11.py tests/test_B14a.py tests/test_ENV06.py -q -m "not slow"` →
**6 failed, 91 passed, 5 deselected** (B04 inv_5, Q11 inv_4, B14a[02], B14a[05], ENV16 consistent, ENV16 synthetic).

## Зачем

Три задачи изменили корпус и тесты-стражи, но стражи B-трека и ENV, которые замораживали старые факты, остались
на прежних ожиданиях. Целевые контуры задач (B04/Q11/Q16/B14a/ENV-06 не входят в контур VIS-08a/09f/135/136)
их не видели; латентные красные всплыли только в полном быстром наборе:

- **VIS-08a** (`9cd68b7`) сняла в 04 три статичные code-ячейки до раздела «Позиция курса» (`wpgH-4J28ndK` #14,
  `#35` #35, `TUvTnG90daBO` #73) и сдвинула индексы markdown-раздела; в `tests/test_B04.py` жёстко зафиксирован
  `T2_ABS_CELL04 = 81` (V6), и `test_inv_5_numbers_in_new_markdown_appear_in_outputs`, `test_Q11::inv_4`
  и вложенный `test_Q16::inv_5_consumer_tests_pass` падают на `assert 81 in [76, 78]`.
- **VIS-08a** (тот же коммит) добавила в начало всех code-ячеек пакета 01/02/04/05 helper `import sys … import
  course_viz as cv`; в `b14-plot` лекций 02 и 05 строка `# @title Код графика` перестала быть первой и ушла на
  16-ю строку (индекс 15). `site/build_site.py::hidden_code_to_details` вырезает `# @title` только первой строкой,
  поэтому в `<details>` сайта строка осталась; `test_B14a::test_inv_5_site_details_before_hide_input[02,05]` красный.
- **VIS-08a** сняла в 02 статичный дубль (code-ячейка на базовой позиции 41), и группа ENV-16 `[40, 41]` исчезла:
  по корпусу стало **55 групп / 122 ячейки** вместо замороженных 56/124 (`test_ENV06::test_ENV16_groups_consistent`).
  **VIS-09c/VIS-83** (`env/build.py:906`) перевела чтение на `_strip_slideshow`: `metadata.slideshow` больше не
  разбивает слайды чтения, поэтому синтетика ENV-16 с `fragment`/`slide` тоже устарела
  (`test_ENV06::test_ENV16_groups_synthetic`: `[{'id':'g1','kind':'code','cells':[0,1,2]}] == []`).
- **VIS-09e/09f/135/136** заморозили `tests/test_ENV01.py` по строкам: их стражи требуют ровно +8/-0 строк
  от `7edd436` и +14/-0 от `8ebcf37` и точный список новых шаблонов `ALLOWED_RX`. Любая новая задача, добавляющая
  пути в `tests/test_ENV01.py`, красит четыре стража (сейчас они зелёные, потому что `test_ENV01.py` не менялся).
  Это та же ловушка, что VIS-10, и её нужно закрыть в этой же задаче.

Урок (в бэклог): **полный быстрый набор — после каждой задачи, касающейся ноутбуков, и после любой задачи,
меняющей `tests/test_ENV01.py`**; целевые контуры B-трека и ENV-стражи этого не видят.

Задача — **ре-бейзлайн без ослабления**: индексы и счётчики берутся из факта ноутбука/кода, каждая проверка
сохраняется (с детекторами), а «замороженные» ожидания снова совпадают с фактом. Новых чисел в тексте — нет.

## Границы

**Разрешённые пути (правки только здесь):**
- `tests/test_B04.py` — `T2_ABS_CELL04` 81 → 78 и комментарий;
- `tests/test_Q11.py` — проверка `T2_ABS_CELL04 == 81` → `78` и докстринги/комментарии с индексом;
- `tests/test_B14a.py` — **только** `test_inv_5_site_details_before_hide_input`: правило «details — копия кода;
  ведущая строка `# @title` исключается, `# @title` в другой позиции — обычный комментарий и сохраняется»;
- `tests/test_ENV06.py` — счётчики 55/122 и комментарий; синтетика `test_ENV16_groups_synthetic` (правило чтения
  без `metadata.slideshow`, граница слайда — ATX-заголовок);
- `tests/test_Q16.py` — **не требует правок** (путь разрешён на случай, если кодер докажет необходимость;
  ожидается, что файл не меняется);
- `tests/test_VIS15.py` — **новый** страж VIS-139…VIS-142 + детекторы;
- `tests/test_ENV01.py` — **только** +5 строк `ALLOWED_RX` в конец списка (без комментариев):
  `^specs/VIS-15\.md$`, `^tests/test_VIS15\.py$`, `^tests/test_Q11\.py$`,
  `^reports/(coder|tester|reviewer)-VIS-15\.md$`, `^reports/cycles/VIS-15-.*\.json$`;
- `tests/test_VIS09e.py` — **только** `_env01_guard_problems` (ре-бейзлайн счётчиков 8→13/14→19 и VIS-15-блока;
  без новых модульных имён, локальные списки внутри функции);
- `tests/test_VIS09f.py` — **только** `test_inv_134_boundary_task_diff_and_frozen_corpus`: комментарий и литерал
  `(14, 0)` → `(19, 0)`;
- `tests/test_VIS135.py` — **только** ре-бейзлайн allowlist-стражей: `_env01_problems` (диф 8→13, новые шаблоны
  VIS-15), `_vis09e_rebaseline_problems` (токены `(13, 0)`, `(19, 0)`), `_vis09f_rebaseline_problems`
  (ожидаемая строка VIS-134 → `(19, 0)`), соответствующие мутанты в
  `test_inv_vis136_detector_allowlist_and_checks_removed`;
- `tests/test_VIS136.py` — **только** `_env01_problems` (счётчики 8→13, 14→19) и литерал
  `_line_diff_counts(base_env01, cur_env01) == (14, 0)` → `19` в `test_inv_vis138_boundaries_and_guards`;
- `tests/README.md` — запись в «История правок» (после VIS-136) и актуализация текущего описания Q11 T2
  (строка 312: индекс 80 → 78 со ссылкой на VIS-15);
- `specs/VIS-15.md` (этот файл);
- `reports/coder-VIS-15.md`, `reports/tester-VIS-15.md`, `reports/reviewer-VIS-15.md`,
  `reports/cycles/VIS-15-*.json`.

**Не входит (не править):** ноутбуки (`*.ipynb`), `figures/**`, `reports/viz-figures.json`, `env/**`, `design/**`,
`course_viz/**`, `site/**` (включая `site/build_site.py`), `docs/decisions/**`, `IMPROVEMENT-BACKLOG.md`,
`docs/PROGRESS.md`, `specs/*` кроме VIS-15, прочие тесты (включая `test_B14b.py`, `test_B17*`, `test_B18.py`,
`test_B30.py`, `test_B06a.py`, `test_Q07.py`, `test_AI_core_untouched.py`, `test_VIS08a.py`, `test_VIS09b/c/d.py`,
`test_VIS13.py`, `test_VIS14.py`, `test_VIS04.py`, `test_V1.py`, `test_ENV68.py`), `research/`
(untracked, не курс), перевыгонка фигур, ручной запуск `site/build_site.py` (сборка в тестах — через фикстуру
`built_site` в tmp).

**Решение по `# @title` — вариант (б), не (а) и не (в).** Обоснование:
- (а) правка source `b14-plot` в 02/05 меняет sha ноутбуков → `figures/l02|l05/manifest.json` (`notebook_sha256`,
  `cache_key`), fingerprint `reports/viz-figures.json`, перевыгонка, а также слой `PINNED_EDITS_VIS08A` (обе ячейки
  в записи) и замороженную проверку `test_VIS09f` (ноутбуки/фигуры/site от `8ebcf37`) — дорого и рискованно;
- (в) правка `site/build_site.py` — тоже дорого: `site/` заморожен в `test_VIS09f` от `8ebcf37`, а любое изменение
  не-`make_link_rewriter` функции запрещает `test_ENV01E_build_site_functions_unchanged` (нужен новый except),
  плюс правка вне `ALLOWED_RX` ломает «только добавления» в четырёх allowlist-стражах;
- (б) — чёткое правило, не ослабляющее прозрачность: `details` — копия source code-ячейки; **ведущая** строка
  `# @title` (директива Colab, если она первая) в копию не входит; `# @title` в другой позиции — обычный
  комментарий и копируется как есть. В 02/05 это оставляет строку в копии (она на 16-й строке), в 10/12
  (где `# @title` первая) — вырезает, как и раньше (B14b зелёный). Тест B14a сравнивает код-блок `<details>`
  с source минус ведущая строка-директива (сильнее прежнего «plot_effects есть, # @title нет»), детектор — в
  `tests/test_VIS15.py` (VIS-140) на 02/05 и 10/12.

## Факты разведки (проверено на HEAD `aa858c0`, файлы/строки)

- **04, раздел guardrail.** Всего 85 ячеек. `test_B04._section_cells`: заголовок «## Позиция курса по
  guardrail-метрикам» — индекс **76** (markdown), code-ячейка `ni_n_per_group` — **77**, markdown с числами и
  опорными фразами — **78**; `_section_cells` возвращает markdown-индексы `[76, 78]`. В ячейке 78 ровно по
  одному разу встречаются `\Delta_1/\delta = -0.25`, `-0.50`, `-0.75`, `CUPED, занятие 05`,
  `Гейткипинг из ([занятие 08](`. До VIS-08a (база `ccd0c6f`) раздел был `[79, 81]`; удалены code-ячейки
  #14 `wpgH-4J28ndK`, #35 (без id, `def plot_thresholds`), #73 `TUvTnG90daBO` (`def calculate_mde`) → 81 − 3 = 78.
- **Числа markdown-раздела 04.** Токены ячейки 78: `0.25`, `0.50`, `0.75`, `1,237`, `1.8`, `16.0`, `19,785`,
  `2,199`, `4,947`, `4.0`; при правиле `("id",)` не подтверждаются только `0.25/0.50/0.75` (знак в тексте вне
  токена), с `Q11_T2_DERIVATIONS[(“04”, 78, tok)] = ("id", "abs")` подтверждаются все; `_t2_actual()` с индексом
  78 возвращает пустое множество, `Q11_UNCONFIRMED == {}`, `test_B04.Q11_UNCONFIRMED` пуст.
  `num_explained.errors("04") == []` (3 записи `EXPLAINED` на месте, anchor-фразы ровно по одному разу).
- **Новые markdown-абзацы VIS-08a в 04.** Шесть пар «абзац → code-ячейка» из `RESULT_MD` (`tests/test_VIS08a.py:119–129`)
  проверены `numcheck` по выводам названных ячеек: «Столбики выше пунктира номинала» (idx 14) → `def fwer_fdr_demo`
  (15), «Без поправки семейная ошибка FWER 84.2%» (`BuNlSBnTetoD`, 16) → 15, «Теперь сравним методы…» (33) → 35,
  «Столбики — доля ложных открытий…» (34) → 35, «При m = 50 и 10 реальных эффектах» (`sfQkJ58-twOg`, 36) → 35,
  «При N = 10000 и k = 4 правило корня» (`oQd4CR9i3TiX`, 73) → `def allocation_demo` (72): **unconfirmed = []**
  у всех шести. Дефекта чисел VIS-08a нет; `num_explained` не меняется.
- **`# @title` в 02/05.** В корпусе только две ячейки с `# @title` не на первой строке: 02 `lecture.ipynb` idx 86
  и 05 `lecture.ipynb` idx 64, обе `id=b14-plot`, tags `['hide-input']`, строка `# @title Код графика` на 16-й
  строке (после helper `import sys … import course_viz as cv`, внесённого VIS-08a `9cd68b7`; до VIS-08a строка
  была первой). Остальные `# @title` (10/12 `b14-plot`, решения П1–П7) — на первой строке. `git log` ноутбуков
  02/05 после `ccd0c6f` — единственный коммит `9cd68b7`. `site/build_site.py:465–471` (`hidden_code_to_details`)
  вырезает `# @title` только если он `lines[0]`; `solution_to_details` — та же логика (не трогаем).
- **ENV-16 (группы).** `env/build.py::_compute_groups` — максимальные серии ≥ 2 подряд groupable code-ячеек
  (`code`, роль `content`, `show`, не solution) внутри одного слайда модели чтения; `build_lesson_data` строит
  чтение по `_analyze(_strip_slideshow(nb))` (строка 906, VIS-09c/VIS-83): `metadata.slideshow` (`slide`,
  `subslide`, `fragment`) в чтении игнорируется, слайд в auto-режиме режется ATX-заголовком markdown.
  По корпусу на HEAD: **55 групп / 122 ячейки**; по занятиям с группами: 01 1/2, **02 1/3 `[83,84,85]`**,
  03 9/19, **04 1/2 `[64,65]`**, 05 2/5, 06 1/2, 07 1/2, 10 8/22, 12 2/5, 15 3/6, 17 7/15, П1 1/2, П2 1/2,
  П3 2/4, П4 8/17, П5 2/4, П6 1/2, П7 4/8. До VIS-08a (`ccd0c6f`): 56/124, у 02 было 2 группы/5 ячеек
  `[40,41]` и `[84,85,86]`; удаление 02-ячейки #41 убрало `[40,41]` → −1 группа, −2 ячейки. Удаления в 04
  (`wpgH-4J28ndK`, #35, `TUvTnG90daBO`) группу `[64,65]` (была `[66,67]`) не задели; VIS-09c/09f/135/136
  состав групп не меняли.
- **Синтетика ENV-16.** После `_strip_slideshow` три code-ячейки подряд с `slideshow.fragment`/`slideshow.slide`
  дают одну группу `[0,1,2]`; старые ожидания `[]`/`[1,2]` фиксировали прежнее поведение чтения.
- **Агрегаторы B-трека (без правок, зелены после Т.1–Т.3).** `test_B17a::test_inv_6_regression_suites_green[tests/test_B04.py]`,
  `test_B17b::test_inv_5_regression_suites_green[B17site,B30,B17a,B04]`,
  `test_B17site::test_inv_5_b14a_inv5_and_b01_green`, `test_B18::test_inv_5_e_detectors_b01_b03_b04_pass_on_worktree`,
  `test_B30::test_inv_5_regression_nested_runs_green`, `test_B06a::test_inv_6_site_builds_and_b01_b05_suites_green`,
  `test_Q07::test_inv_4_regression_files_not_slow_pass`, `test_Q16::test_inv_5_consumer_tests_pass` — все падали
  только из-за вложенных B04/B14a/Q11 (лог полного набора).
- **Латентные стражи `tests/test_ENV01.py` (сейчас зелёные — в списке FAILED их нет, потому что test_ENV01 не менялся).**
  `tests/test_VIS09e.py::_env01_guard_problems` (строки 1753–1804) ждёт от `7edd436` ровно `+8/-0` и
  точный список добавленных строк `VIS135_ENV01_EXTRAS + VIS136_ENV01_EXTRAS`, от `8ebcf37` — `+14/-0`;
  `tests/test_VIS09f.py:1346,1356` — блок VIS-09f и `_line_diff_counts(...) == (14, 0)` от `8ebcf37`;
  `tests/test_VIS135.py:740–763` — новые шаблоны ровно `VIS135 ∪ VIS136` и `+8/-0` от `7edd436`, а также
  `_vis09e_rebaseline_problems` (токены `(8, 0)`, `(14, 0)` в guard) и `_vis09f_rebaseline_problems`
  (точный текст VIS-134, детекторы на строках 1191–1204); `tests/test_VIS136.py:746–770,835` — `+8/-0`/`+14/-0`
  и литерал `(14, 0)` в test_VIS09f. После добавления 5 строк в `test_ENV01.py` факт: от `7edd436` — **+13/-0**
  (проверено текущее 8/-0 + 5), от `8ebcf37` — **+19/-0** (14 + 5). Требуют ре-бейзлайна ровно эти четыре файла;
  содержимое инвариантов VIS-123…127, 130…138 (кроме allowlist-счётчиков test_ENV01) не меняется.
- **Не менять:** `test_VIS09f` дополнительно держит заморозку `8ebcf37..HEAD` по префиксам
  `1. Дизайн и анализ экспериментов/`, `figures/`, `design/`, `course_viz/`, `site/` и файлам
  `reports/viz-figures.json`, `tests/exec_helpers.py` — вариант (б) эти пути не трогает, поэтому проверка
  остаётся байт-в-байт; варианты (а)/(в) её бы сломали. `tests/test_VIS04.py::test_inv_vis63_env01_allowed_rx_has_10_vis04_lines`
  проверяет только вхождение 10 строк VIS-04 — добавление новых строк его не ломает.
- **`tests/test_B13h.py::test_inv_6_changed_paths_within_allowed_set`** красный из-за untracked `research/`
  (не курс) — ожидаемо, не трогать и не чинить в VIS-15 (останется единственным известным красным полного набора).

## Требуемый результат (Т.1–Т.6)

### Т.1 — B04/Q11/Q16: индекс 81 → 78 без подгонки
- `tests/test_B04.py:66`: `T2_ABS_CELL04 = 81` → `78`; комментарий: «VIS-15: 81 − 3 после VIS-08a (сняты
  wpgH-4J28ndK #14, #35, TUvTnG90daBO #73); индекс раздела 04 — 76, code — 77, markdown — 78». Остальные
  конструкции (`Q11_T2_DERIVATIONS = {("04", T2_ABS_CELL04, t): ("id","abs") ...}`, `_t2_actual`, опорные фразы
  в source) не меняются; `Q11_UNCONFIRMED` остаётся `{}`.
- `tests/test_Q11.py`:
  - строка 380–382 (докстринг INV-7): «индекс 81 после V6; было 80» → «индекс 78 после VIS-08a (было 81, до
    V6 — 80)», «при индексе 81 (abs)» → 78;
  - строка 392: `assert b04.T2_ABS_CELL04 == 81` → `== 78`;
  - строки 402/404: комментарии/сообщения «индекс 80» → «индекс из карты (`b04.T2_ABS_CELL04` = 78)».
- `tests/test_Q16.py` не меняется; после исправления `test_inv_5_consumer_tests_pass` зелёный (вложенный
  `pytest B04/B06c/Q11` — **запускать после коммита кодера**: `test_Q11` читает `git show HEAD:tests/test_B04.py`,
  а не рабочее дерево; при REV=HEAD до коммита он видит старый 81).
- `num_explained`: не править; `errors("04") == []` и 0 лишних записей — проверить тестом VIS-139.

### Т.2 — B14a[02,05]: правило (б) + детектор
- `tests/test_B14a.py:747–763`, `test_inv_5_site_details_before_hide_input(k, ...)`:
  - оставить: build ok, одна hide-input-ячейка, непосредственно перед ней markdown, `text.startswith("<details>")`,
    `"plot_effects" in text`;
  - заменить `assert "# @title" not in text` на проверку **копии кода**: извлечь содержимое блока
    ```` ```python … ``` ```` из `<details>`; ожидаемая копия = source code-ячейки `cells[i]` (после `_src`),
    из которого удалена ведущая строка, если она `lstrip().startswith("# @title")` (и только она); остальные
    строки, включая `# @title` не в первой позиции, сохраняются дословно. Сравнение — после `.strip("\n")`.
    Для 02/05 теперь ожидается, что `# @title Код графика` **есть** в копии (строка 16 source); для 10/12
    (`b14-plot` первой строкой `# @title`) — его нет (B14b-проверки не меняются).
  - имя теста, параметризация, проверки REV (`test_inv_5_plot_cell_folded_with_output`, строки 711–720:
    первая строка `# @title` на историческом REV B14a) **не меняются**.
- `site/build_site.py`, ноутбуки 02/05, `PINNED_EDITS_VIS08A`, `figures/**`, `reports/viz-figures.json` — **не
  меняются**. Никаких изменений `test_B14b.py`/`test_AI_core_untouched.py` не требуется.

### Т.3 — ENV-06 / ENV-16: 55 групп / 122 ячейки и синтетика
- `tests/test_ENV06.py:101–109`: обновить комментарий (история 54/120 → 55/122 ENV-09b-fix2 → 56/124 ENV-37d →
  **55/122 после VIS-08a**: снятие л02 #41 убрало группу `[40,41]`; снятия л04 групп не задели; VIS-09c/09f/135/136
  состав не меняли) и литералы:
  `assert total_groups == 55`, `assert total_cells == 122`. Точное равенство и остальные проверки в цикле
  (len ≥ 2, id `g…`, kind, code/show/non-solution, одна слайд-принадлежность, непрерывность индексов, отсутствие
  пересечений) не трогать.
- `tests/test_ENV06.py:112–144`, `test_ENV16_groups_synthetic`:
  - три code-ячейки → группа `[0,1,2]` (как есть);
  - markdown между code (`"текст"`, не ATX-заголовок) → `[]` (как есть; markdown не groupable);
  - solution-тег и hide-input между code → `[]` (как есть);
  - **fragment** (`slideshow={"slide_type":"fragment"}`) и **slide** (`slideshow={"slide_type":"slide"}`):
    по VIS-83/чтению без `metadata.slideshow` это одна группа `[0,1,2]` (обновить ожидания: len==1,
    cells==[0,1,2]); комментарий «VIS-09c/VIS-83: чтение игнорирует metadata.slideshow»;
  - **новый кейс границы слайда**: code, `_md("## Заголовок")`, code → `groups == []`, и `cells[0]["slide"] !=
    cells[2]["slide"]` (ATX-заголовок начинает новый слайд auto-чтения; группа через слайд не идёт).
- Никаких правок `env/build.py` (факт — 55/122, правило чтения закреплено VIS-83).

### Т.4 — `tests/test_VIS15.py` (новый): VIS-139…VIS-142 и детекторы
Страж без литерала `slides <число>` (ENV-181), без импорта/запуска `site/build_site.py` через `main`, без
вложенных `pytest`-подпроцессов; использует фикстуру `built_site` (сборка сайта уже в conftest) и модули
`test_B04`, `test_ENV06`, `numcheck`, `num_explained` через `importlib`/sys.path.
Минимум тестов:
1. **VIS-139 (индексы = факту).** Загрузить 04 ноутбук и `test_B04`: найти markdown-индекс ячейки с
   `\Delta_1/\delta = -0.25` и `_section_cells`; проверить `b04.T2_ABS_CELL04 == 78 == фактический индекс`;
   ключи `Q11_T2_DERIVATIONS` — ровно 3 токена {0.25,0.50,0.75} на этот индекс со значением `("id","abs")`;
   опорные фразы встречаются по одному разу; `b04._t2_actual() == set()`, `b04.Q11_UNCONFIRMED == {}`;
   `num_explained.errors("04") == []`, `EXPLAINED` — 3 записи; в исходниках `test_B04.py`/`test_Q11.py` нет
   `== 81` и есть `== 78`/`T2_ABS_CELL04 = 78` (литерал-страж).
2. **VIS-139, детектор.** Мутации в памяти: (а) сдвинуть индекс в карте (77/79) → `_t2_actual()` падает
   `AssertionError: ячейка … не markdown раздела 04`; (б) убрать исключение `abs` → unconfirmed ==
   {`0.25`,`0.50`,`0.75`} (не пусто); (в) заменить число в markdown 78 (0.25→0.99) → `_t2_unconfirmed` ловит
   токен; (г) по шести абзацам VIS-08a в 04 (`RESULT_MD`) — все числа подтверждены выводами названных
   code-ячеек, подмена цифры в копии абзаца даёт непустой unconfirmed. Q16: мутация anchor/числа даёт
   `num_explained.errors("04") != []` (проверяется существующими `test_Q16`, здесь — контроль «0 лишних»).
3. **VIS-140 (details).** Расширить проверку B14a-правила: для страниц 02/05 в предыдущем `<details>` блок
   ` ```python ` равен source b14-plot (без ведущей директивы; там её нет) — `# @title Код графика` внутри
   копии присутствует; для страниц 10/12 с ведущей `# @title` — директива в копии отсутствует, остальной код
   совпадает с source; `plot_effects` есть, `<details>` в начале. Детектор: подмена в копии details (срезать
   встроенный `# @title` в 02/05 или оставить ведущий в 10/12, или заменить строку кода) → проверка правила
   красная; `b14-plot` в 02/05 на HEAD по-прежнему содержит `# @title` на 16-й строке (вариант (б), не (а)).
4. **VIS-141 (ENV-16).** По `built_site` (`env/data/*.json`, manifest) сумма групп == 55, сумма ячеек в группах
   == 122; независимый пересчёт по сырым JSON всех 24 ноутбуков через `env.build_lesson_data` даёт те же 55/122
   и группы л02 `[83,84,85]`, л04 `[64,65]`; в `tests/test_ENV06.py` есть точные литералы `== 55`/`== 122`;
   `test_ENV06.test_ENV16_groups_synthetic()` зелёный. Детектор: синтетика `env.build_lesson_data` — три code
   подряд → 1 группа `[0,1,2]`; code + `_md("## Заголовок")` + code → 0 групп и разные `slide`; code + md
   не-заголовок → 0 групп; solution/hide-input → 0 групп; один и тот же ноутбук с `metadata.slideshow` и без
   даёт одинаковые `groups` и `slides` (VIS-83); удаление code-ячейки из группы л02 в копии меняет пару
   (55,122) (проверка не вакуумна).
5. **VIS-142 (границы/стражи).** (а) В `tests/test_ENV01.py` `ALLOWED_RX` содержит ровно по одному разу все 5
   новых шаблонов и по-прежнему `^tests/test_ENV06\.py$`, `^tests/test_B04\.py$`, `^tests/test_Q16\.py$`,
   `^tests/test_B14a\.py$`, `^tests/test_ENV01\.py$`, `^tests/README\.md$`, `^site/build_site\.py$`; файл
   `test_ENV01.py` отличается от `aa858c0` ровно `+5/-0` строк (нетронутые строки вне `ALLOWED_RX`).
   (б) Изменения `test_VIS09e/09f/135/136.py` относительно `aa858c0` ограничены разрешёнными узлами:
   09e — только `fn:_env01_guard_problems`; 09f — только `fn:test_inv_134_boundary_task_diff_and_frozen_corpus`;
   135 — `fn:_env01_problems`, `fn:_vis09e_rebaseline_problems`, `fn:_vis09f_rebaseline_problems`,
   `fn:test_inv_vis136_detector_allowlist_and_checks_removed` (VIS-15-набор шаблонов — локально внутри
   `_env01_problems`, без новых модульных констант); 136 — `fn:_env01_problems`,
   `fn:test_inv_vis138_boundaries_and_guards`.
   Остальные функции/константы (включая инварианты VIS-123…127, 130…138) байт-равны `aa858c0`; `site/**`,
   ноутбуки, `figures/**`, `reports/viz-figures.json` равны `aa858c0`. (в) Границы коммитов `VIS-15:` (окно от
   первого коммита, добавившего `specs/VIS-15.md`, до последнего коммита `VIS-15:`, меняющего
   `tests/test_VIS15.py`; учётные — только backlog/PROGRESS — исключаются): пути ⊆ разрешённых путей выше, без
   запрещённых (ноутбуки, figures, env, design, course_viz, site, ADR, другие спеки/тесты/отчёты, backlog/PROGRESS);
   обязательные правки в диффе: `test_B04.py`, `test_Q11.py`, `test_B14a.py`, `test_ENV06.py`, `test_VIS15.py`,
   `test_ENV01.py`, `test_VIS09e.py`, `test_VIS09f.py`, `test_VIS135.py`, `test_VIS136.py`, `tests/README.md`,
   `reports/coder-VIS-15.md`. (г) Детекторы списков и синтетической истории: разрешённый путь проходит,
   запрещённый (например, `figures/l02/manifest.json`, `site/build_site.py`, ноутбук 04, чужой тест/отчёт) —
   красный; чужой коммит после спеки в дифф задачи не входит; учётный коммит задачи исключается; коммит с
   учётным и запрещённым путём не игнорируется.

### Т.5 — `tests/test_ENV01.py` и ре-бейзлайн allowlist-стражей VIS-09e/09f/135/136
- `tests/test_ENV01.py`: перед `]` списка `ALLOWED_RX` (строка 1097) добавить **5 строк** (без комментариев):
  ```python
      r"^specs/VIS-15\.md$",
      r"^tests/test_VIS15\.py$",
      r"^tests/test_Q11\.py$",
      r"^reports/(coder|tester|reviewer)-VIS-15\.md$",
      r"^reports/cycles/VIS-15-.*\.json$",
  ```
  Все изменяемые тесты покрыты: `test_B04.py`, `test_Q16.py`, `test_B14a.py`, `test_ENV06.py`,
  `test_ENV01.py`, `tests/README.md`, `site/build_site.py` (не меняется) — есть в списке; `test_Q11.py` — новая
  строка (проверено: прежними строками не покрывался). Прочие строки `ALLOWED_RX` и
  `test_ENV01E_build_site_functions_unchanged` (сам `site/build_site.py` не меняется) — **не трогать**.
- `tests/test_VIS09e.py::_env01_guard_problems` (1753–1804): локальные `vis15_rx` (5 шаблонов) и
  `vis15_extras` (5 строк-литералов `    r"…",`); в ветке `7edd436` expected_lines = VIS135_ENV01_EXTRAS +
  VIS136_ENV01_EXTRAS + vis15_extras, expected_rx = VIS135_ENV01_RX + VIS136_ENV01_RX + vis15_rx,
  expected_diff = (13, 0); в ветке `8ebcf37` expected_lines = VIS09F_ENV01_ADDED + VIS135_ENV01_SPEC_LINES +
  VIS135_ENV01_EXTRAS + VIS136_ENV01_EXTRAS + vis15_extras, expected_rx = … + vis15_rx, expected_diff = (19, 0);
  добавить проверку каждого vis15_rx ровно один раз. Имя/формат/сообщения для старых блоков сохранить; новых
  модульных имён не добавлять (их не пускает `test_VIS136` expected_09e).
- `tests/test_VIS09f.py`: в `test_inv_134_boundary_task_diff_and_frozen_corpus` заменить комментарий
  «+14/-0 … (VIS-09f 3 + спека VIS-135 3 + VIS-135 4 + VIS-136 4)» на
  «+19/-0 … (+ VIS-15 5)» и `(14, 0)` → `(19, 0)`; **только эти две строки** (иначе
  `_vis09f_rebaseline_problems` test_VIS135 упадёт).
- `tests/test_VIS135.py`: `_env01_problems` — expected_new = VIS135_NEW_RX | VIS136_NEW_RX | {5 шаблонов VIS-15},
  диф `(8, 0)` → `(13, 0)`; проверка блоков VIS-15 по одному разу; `_vis09e_rebaseline_problems` — токены
  `('(8, 0)', '(14, 0)')` → `('(13, 0)', '(19, 0)')`; `_vis09f_rebaseline_problems` — ожидаемая замена
  комментария и `(3, 0)`→`(19, 0)`; детекторы в `test_inv_vis136_detector_allowlist_and_checks_removed`
  (строки 1191–1192, 1203–1204) — литералы `(14, 0)` → `(19, 0)`.
- `tests/test_VIS136.py`: `_env01_problems` — ожидания `(8, 0)` → `(13, 0)` и `(14, 0)` → `(19, 0)`;
  в `test_inv_vis138_boundaries_and_guards` строка 835 — проверяемый литерал в test_VIS09f
  `'_line_diff_counts(base_env01, cur_env01) == (19, 0)'`. Блоки VIS-09e/09f/135/136 и прочие проверки
  сохранить; новые строки/константы в test_ENV01 вне `ALLOWED_RX` не появляются.

### Т.6 — `tests/README.md`
- В «История правок» (после записи VIS-136, конец списка) добавить строку VIS-15: перечислить точные
  ре-бейзлайны (T2 81→78 в B04/Q11; B14a правило `# @title` (б); ENV-16 55/122 и синтетика по VIS-83;
  `test_ENV01` +5 `ALLOWED_RX`; ре-бейзлайн счётчиков VIS-09e/f/135/136 13/19); «ожидания не ослаблены, детекторы
  в `tests/test_VIS15.py`; `test_Q16.py` не менялся; ноутбуки/фигуры/site не тронуты».
- В текущем описании Q11 (строка 312) исправить «markdown-ячейке 04 с индексом 80» → «с индексом **78**
  (VIS-15; до VIS-08a — 81, до V6 — 80)», не меняя смысл правила `("id","abs")`. Исторические записи V6/строку 347
  можно не переписывать (это история); при желании — уточнить «на момент V6 — 81».

## Критерии приёмки

1. Целевой Docker-блок зелёный (после коммита кодера):
   `tests/test_B04.py tests/test_Q11.py tests/test_Q16.py tests/test_B14a.py tests/test_B14b.py tests/test_ENV06.py
   tests/test_ENV01.py tests/test_VIS15.py tests/test_VIS09e.py tests/test_VIS09f.py tests/test_VIS135.py
   tests/test_VIS136.py` с `-q -m "not slow"`.
2. Агрегаторы B-трека зелёные (или подтверждено, что красных, кроме вложенных B04/B14a, не осталось):
   `test_B17a.py test_B17b.py test_B17site.py test_B18.py test_B30.py test_B06a.py test_Q07.py`.
3. `python -m pytest tests/test_VIS15.py` подтверждает каждый инвариант VIS-139…VIS-142 + детекторы (в отчёте
   тестера — код тестов и логи).
4. Полный быстрый набор (`-m "not slow"`, в фоне, Docker, лог в `%LOCALAPPDATA%\Temp\`) зелёный, кроме
   ожидаемого `test_B13h::test_inv_6_changed_paths_within_allowed_set` (untracked `research/`, не курс).
5. Сборка сайта: тесты с фикстурой `built_site` (B04/B14a/B14b/ENV-01/VIS-15) проходят; `site/build_site.py`
   не изменён; ручная перевыгонка не запускалась.
6. Дифф задачи ⊆ разрешённых путей, перечисленные обязательные файлы на месте; `IMPROVEMENT-BACKLOG.md`,
   `docs/PROGRESS.md`, ADR, ноутбуки, figures, env, design, course_viz, site — не изменены.
7. `tests/test_VIS09e/09f/135/136.py` зелёные; их изменения — ровно allowlist-счётчики (VIS-142).
8. `tests/README.md` обновлён; отчёты ролей + циклы есть.

## Инварианты

- **VIS-139** — B04/Q11/Q16 зелёные по факту: `T2_ABS_CELL04 == 78` == индексу markdown-ячейки раздела 04 с
  опорными фразами `\Delta_1/\delta = -0.25/0.50/0.75`; `Q11_T2_DERIVATIONS` — ровно 3 ключа на этот индекс;
  `_t2_actual() == set()`, `Q11_UNCONFIRMED == {}`, `num_explained.errors("04") == []` (0 лишних записей);
  числа шести markdown-абзацев VIS-08a в 04 подтверждены выводами названных code-ячеек; в исходниках
  B04/Q11 нет старого `== 81`; детекторы (сдвиг индекса, снятие `abs`, подмена числа в markdown 78/абзаце,
  подмена anchor Q16) — красные.
- **VIS-140** — B14a-тест деталей зелёный по выбранному решению (б): `<details>` перед hide-input — копия source
  code-ячейки, из которой удалена только ведущая строка `# @title`; `# @title` не в первой позиции (02/05,
  строка 16) сохраняется; для 10/12 (ведущая `# @title`) директива отсутствует; `plot_effects` и `<details>`
  на месте; детектор (подмена копии/срезание встроенного заголовка/возврат ведущего) — красный; ноутбуки
  02/05 и `site/build_site.py` не изменены (вариант (б), не (а)/(в)).
- **VIS-141** — ENV-06/ENV-16 зелёные по факту: по бандлу и независимо по сырым ноутбукам ровно **55 групп /
  122 ячейки**; группы л02 `[83,84,85]`, л04 `[64,65]`; синтетика: три code подряд → одна группа `[0,1,2]`,
  `metadata.slideshow` (fragment/slide) в чтении игнорируется (VIS-83), граница слайда — ATX-заголовок markdown
  (code+`## Заголовок`+code → нет группы, разные `slide`), markdown-не-заголовок/solution/hide-input → нет групп;
  удаление code-ячейки из группы меняет счётчики; детектор (изменение правил/подмена ожиданий) — красный.
- **VIS-142** — агрегаторы B-трека зелёные после Т.1–Т.3; границы VIS-15: дифф ⊆ разрешённых путей, запрещённые
  (ноутбуки/figures/env/design/course_viz/site/ADR/чужие тесты/отчёты/бэклог/PROGRESS) не входят, учётные коммиты
  исключены, списки и синтетическая история ловят мутанты; `test_ENV01.py` — ровно +5 строк `ALLOWED_RX`
  (13/0 от `7edd436`, 19/0 от `8ebcf37`); `test_VIS09e/f/135/136.py` изменены только в разрешённых allowlist-узлах,
  счётчики 13/19 согласованы; инварианты VIS-1/2/3, 77…83, 89…99, 100…104, 105…108, 120…122, 123…127, 130…138
  не ослаблены (их тестовые файлы/функции не изменены, кроме перечисленных allowlist-страхов; ноутбуки/фигуры/site
  байт-равны `aa858c0`).

## Математическая корректность

- Содержание курса не меняется, формулы/определения/данные не трогаются; меняются только ожидания тестов,
  сверенные с фактом ноутбуков/кода.
- Индекс `78` получен кодом: `_section_cells` (04) + поиск опорной фразы, и арифметикой удалений VIS-08a
  (81 − 3; удалены #14, #35, #73). Числа раздела 04 подтверждены `numcheck` по выводу code-ячейки 77:
  `0.25/0.50/0.75` — только с `("id","abs")`, остальные (`1,237`, `2,199`, `4,947`, `19,785`, `1.8`, `4.0`,
  `16.0`, `16.0`, `2.5`, `80%`, `90%`, `95%`) — с `("id",)`/`("id","pct")`; лишних необъяснённых токенов нет.
- Шесть абзацев VIS-08a в 04 (включая `BuNlSBnTetoD`, `sfQkJ58-twOg`, `oQd4CR9i3TiX`) подтверждены выводами
  названных в `RESULT_MD` code-ячеек (unconfirmed = [] по всем); `num_explained` (Q16) не меняется.
- 55 групп / 122 ячейки измерены `env.build_lesson_data` по всем 24 ноутбукам и совпадают с `built_site`; синтетика
  проверяет правило, а не один пример.
- Это не симуляция и не новое статистическое утверждение; статистические выводы занятия не затрагиваются.

## План (Т.1–Т.6)

1. Кодер (flash) реализует Т.1, Т.2, Т.3, Т.5 (ENV01 + VIS-09e/f/135/136), Т.4 (`tests/test_VIS15.py`), Т.6
   (README); коммит `VIS-15: …` **до** прогона Q11/Q16 (они читают HEAD через git show).
2. Тестер (flash) пишет/дополняет тесты VIS-139…VIS-142 в `tests/test_VIS15.py` и отчёт с логами; прогоняет:
   - точечно Docker: `python -m pytest tests/test_B04.py tests/test_Q11.py tests/test_Q16.py tests/test_B14a.py
     tests/test_B14b.py tests/test_ENV06.py tests/test_ENV01.py tests/test_VIS15.py tests/test_VIS09e.py
     tests/test_VIS09f.py tests/test_VIS135.py tests/test_VIS136.py -q -m "not slow" -p no:cacheprovider`;
   - агрегаторы: `tests/test_B17a.py tests/test_B17b.py tests/test_B17site.py tests/test_B18.py tests/test_B30.py
     tests/test_B06a.py tests/test_Q07.py` (по одному/по мере времени; вложенные B04/B14a/Q11 — зелёные);
   - `test_ENV01E_diff_within_whitelist` (в составе test_ENV01) и `test_ENV01E_build_site_functions_unchanged`;
   - сборка сайта — только внутри тестов (`built_site` в tmp), не `python site/build_site.py` вручную.
3. Ревьюер (pro) проверяет критерии приёмки и инварианты VIS-139…VIS-142, отсутствие ослаблений (в т.ч.
   что изменённые стражи VIS-09e/f/135/136 меняют только allowlist-счётчики, а не проверки инвариантов).
4. После PASS форман: полный быстрый набор в фоне (Docker, `-m "not slow"`, лог в `%LOCALAPPDATA%\Temp\`),
   обновление PROGRESS/бэклога; ожидаемый единственный красный — `test_B13h::test_inv_6` (research/).
5. Перед прогонами: проверить утечки `python -m http.server 8010` (`Get-CimInstance Win32_Process`); порт 8765
   не трогать (сейчас на 8765 работает сервер стенда, 8010 нет). Docker-тесты — точечно, нативный pytest нельзя.
   `git worktree/prune/gc/stash/checkout/reset` и установка пакетов запрещены.

## Риски

- **Каскад allowlist-стражей.** Добавление 5 строк в `test_ENV01.py` обязательно красит
  `test_VIS09e/f/135/136`; их ре-бейзлайн нужно сделать синхронно (13/0 и 19/0), иначе полный набор не станет
  зелёным. Ошибка в порядке строк/ожидаемых списков (`_env01_guard_problems` сравнивает точный список добавленных
  строк) — красный. Не добавлять комментарии в `ALLOWED_RX` (счёт строк).
- **Без ослабления.** В `test_VIS09e/f/135/136` не удалять проверки инвариантов VIS-123…138; не трогать
  `test_VIS09f` frozen-проверку; не менять `site/build_site.py`/ноутбуки (иначе понадобятся новые исключения и
  перевыгонка).
- **B14a (б):** сравнение копии `<details>` с source code-ячейки должно учитывать только удаление ведущей
  `# @title`-строки; в 02/05 она на 16-й строке и должна остаться; в 10/12 — быть удалена. Не перепутать
  `source` ячейки на странице сайта (код-ячейка не переписывается) и текст markdown-копии.
- **Q11/Q16 читают HEAD:** прогон до коммита кодера увидит старый `test_B04.py` (81) и даст ложный красный;
  тестер запускает после коммита.
- **ENV-181:** `tests/test_VIS15.py` и изменённые тесты не должны содержать литерал `slides <число>` (в т.ч. в
  докстрингах), иначе `test_ENV68::test_env181_no_slides_literal_in_code_of_any_test_file` красный.
- **Синтетика ENV-16** не должна опираться на индексы реальных ноутбуков; проверять правило (`## ` заголовок
  режет слайд; `metadata.slideshow` игнорируется).
- **B13h:** остаётся красным из-за untracked `research/`; не пытаться «позеленить» и не трогать `research/`.
- **Тяжёлые вложенные прогоны:** `test_Q16::inv_5` и агрегаторы запускают pytest подпроцессами (несколько минут);
  в `test_VIS15` вложенных подпроцессов не добавлять.

## Что НЕ делается

- Не меняются ноутбуки 02/04/05 (и любые другие), `figures/**`, `reports/viz-figures.json`, `env/**`, `design/**`,
  `course_viz/**`, `site/**`; перевыгонка и ручная сборка сайта не запускаются.
- Не меняются `tests/test_AI_core_untouched.py` (слои `PINNED_EDITS_VIS08A`/`VIS09C`), `tests/test_VIS08a.py`,
  `tests/test_B14b.py`, `tests/test_VIS09b/c/d.py`, `tests/test_VIS13.py`, `tests/test_VIS14.py`, `tests/test_VIS04.py`,
  `tests/test_V1.py`, `tests/test_ENV68.py`, `tests/test_Q16.py` (ожидается без правок), `test_B17*/B18/B30/B06a/Q07`.
- Не меняются ADR, `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`, `specs/*` кроме VIS-15, `research/`.
- Не ослабляются и не удаляются инварианты VIS-1/2/3, 77…83, 89…99, 100…104, 105…108, 120…122, 123…127, 130…138;
  изменения в VIS-09e/f/135/136 — только allowlist-счётчики test_ENV01.
- Не «подгоняются» числа/индексы руками: 78 — из ячейки и арифметики удалений VIS-08a; 55/122 — из расчёта
  `env.build_lesson_data`; 13/19 — из diff `test_ENV01.py`.
- Не чинится `test_B13h`/`research/` и не меняется `test_Q11` сверх индекса/докстрингов.

## Документация

- `specs/VIS-15.md` (этот файл).
- `reports/coder-VIS-15.md`, `reports/tester-VIS-15.md`, `reports/reviewer-VIS-15.md`,
  `reports/cycles/VIS-15-*.json`; отчёт тестера — с кодом тестов и логами по каждому инварианту VIS-139…VIS-142.
- `tests/README.md`: история правок VIS-15 и актуализированный текущий индекс Q11 T2 (78).
- `IMPROVEMENT-BACKLOG.md` (статус VIS-15) и `docs/PROGRESS.md` — обновляет форман после PASS, не кодер.
