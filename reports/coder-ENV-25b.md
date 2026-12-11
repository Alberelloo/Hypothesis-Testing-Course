# ENV-25b — остаток базы тестов под перевыполнение ENV-09 (отчёт кодера)

**Задача:** ENV-25b — вторая половина таблицы «Не закрыто» отчёта [coder-ENV-25.md](coder-ENV-25.md)
(9 пунктов / 18 тестов, красных в Docker на `dcc40ba`).
**Границы:** правились только `tests/**` и этот отчёт. Ноутбуки, `figures/**`, `env/**`, `site/build_site.py`,
`ai-track/**`, часы и требования не тронуты. Ни один тест не удалён и не переименован.
**Эталонное окружение:** Docker `course-tests:latest`, `--network none`, `-m "not slow"`.

## Принцип

Каждое перенесённое ожидание — поимённая запись «файл (или задача) → задача-виновник» с защитой; «разрешить всё»
не используется ни разу. Общий помощник — `tests/later_edits.py` (тестов внутри нет):

- файл без записи строго равен базе;
- файл с записью строго равен версии самого позднего коммита названной задачи, новее базы;
- мёртвая запись (задача файл после базы не меняла) и коммиты задач вне записи — красные;
- запись неприменима (её коммит не достижим из `<X>_LATER_FROM`) — файл обязан быть равен базе, т. е. исходная
  красная проверка возвращается (`AI28_LATER_FROM`, `AI31_LATER_FROM`, `AI12_LATER_FROM`, `AI24P_LATER_FROM`,
  `Q15_LATER_FROM`, `Q05_REQ_FROM`);
- слой перевыполнения (`layer_violations`): коммит ENV-09e меняет ноутбук относительно родителя только
  `outputs`/`execution_count` code-ячеек и одной строкой SEED в первой code-ячейке, если её не было.

## Сводка: тест → причина → действие → проверка

| № | Тест | Причина красного | Действие | Проверка |
|---|---|---|---|---|
| 1 | `test_Q15.py::test_inv_5_q15_commits_touch_only_whitelist_and_code_untouched` | `tests/exec_helpers.py` менял ENV-09b (`80b3e3d`), тест требовал пустого diff с родителя первого коммита Q15 | Запись `{tests/exec_helpers.py: ENV-09b}`; `conftest.py` — без записи, строго как до Q15 | `test_inv_5_q15_later_edit_is_env09b_and_live`: задач вне записи нет; без записи (`Q15_LATER_FROM`) — красный по exec_helpers.py; правка любого из двух файлов в памяти и уведёншаяся запись — красные |
| 2 | `test_AI_28.py::test_inv5_p3_untouched` | П3 перевыполнена ENV-09e-p3 (`ad28436`) | Запись `{practice.ipynb: ENV-09e}`; README.md строго равен базе | `test_inv5_p3_env09_layer_is_outputs_only_and_live` (слой — только outputs; SEED в П3 уже был, вторая строка — красная; ≥ 10 code-ячеек с перенесёнными outputs; без записи — красный), `test_inv5_p3_detector_mutations_are_red` |
| 2 | `test_AI_31.py::test_inv5_p4_untouched` | П4 перевыполнена ENV-09e-p4 (`3ea4960`) | Та же запись для П4 | `test_inv5_p4_env09_layer_is_outputs_seed_only_and_live` (слой — outputs + одна строка SEED в первой code-ячейке; мутации — красные), `test_inv5_p4_detector_mutations_are_red` |
| 2 | `test_AI_30.py::test_inv_6_artifacts_not_in_git` | Тот же ENV-09e-p4 | Состав папки П4 — как в базе; README.md и `data/*.csv` — строго база; practice.ipynb — по записи | `test_inv_6_p4_record_detector_is_red` |
| 3 | `test_AI_12.py::test_inv6_p5_untouched` | П5 меняли ENV-08a (`a59e254`), ENV-08a-fix (`f18ec5a`: ноутбук + `data/truth.csv`), ENV-09e-p5 (`9a34318`) | Записи `{practice.ipynb: (ENV-08a, ENV-08a-fix, ENV-09e), data/truth.csv: ENV-08a-fix}`; состав файлов и остальные файлы П5 — как в базе | `test_inv6_p5_later_edits_are_named_and_live`: каждая названная задача меняла файл, задач вне записи нет, слой ENV-09e-p5 — только outputs/SEED, подмена truth.csv/ноутбука в памяти — красная, без записи — красный по двум файлам |
| 3 | `test_AI_24_parity.py::test_inv_24_3_p5_data_untouched` | ENV-08a-fix пересчитал `truth.csv` | Запись `{data/truth.csv: ENV-08a-fix}`; остальные файлы `data/` и их состав — база | `test_inv_24_3_truth_edit_is_cluster_p_only_and_live`: коммит ENV-08a-fix меняет только `cluster_p` (`0.48359101452808007` → `0.4835910145280843`), состав и порядок ключей те же; подмена и отсутствие записи — красные |
| 3 | `test_AI_24_registry.py::test_inv_24_7_fixture_rebuild_equal_except_commit` | Фикстуры `ai-track/fixtures/engine-p5` разошлись с пересборкой в машинной точности (кластерная SE) в Linux-окружении пинов | **Не правился** — остаётся красным | — (правка в `ai-track/`, вне границ; ослаблять до допуска нельзя) |
| 4 | `test_Q05.py::test_a_inv_1_requirements_are_c2_against_a_base` | ENV-02a (`7845979`, +36 пинов) и ENV-22 (`ba55157`, +2 пина) добавили пины после ревизии A | Таблица `REQ_LATER_EDITS` {задача: ровно добавленные строки}; ожидание = A_BASE + C2_PINS + добавки | `test_a_inv_1_req_later_edits_are_named_and_live` (5 критериев + 8 детекторов); `test_a_inv_1_detector_numpy_2_4_6_fails_in_memory` требует имени numpy |
| 5 | `test_Q05.py::test_inv_4_corpus_imports_are_in_requirements` | **Не пробел, а ошибка теста:** `websocket` ставит `websocket-client` (пин есть), `runner` — модуль репозитория `figures/runner.py` | `DIST_MAP["websocket"]`, `repo_local_modules()` (отслеживаемые `<каталог>/<модуль>.py`) | `test_inv_4_local_repo_modules_and_dist_map_are_proven`: записи DIST_MAP сверены с `importlib.metadata.packages_distributions()`; без строки `websocket-client==` — красный по websocket. Карточка в бэклог не нужна |
| 6 | `test_Q16.py::test_inv_4b_p4_output_changed` | **Дефект теста:** замена «+0.17»→«+0.47» шла «по списку строк», а после ENV-09e-p4 `stream.text` — одна строка: подмена не меняла вывод | `_replace_in_streams` сохраняет форму хранения; тест идёт для формы в дереве, `str` и `list` | `test_inv_4b_detector_control_and_wrong_mutation` |
| 7 | `test_B14a.py::test_inv_5_solution_details_count_matches_tags` (+ вложенные B17site, B30, B17b) | **Дефект теста:** корпус = `ROOT.rglob("*.ipynb")` захватывал копии `practice.ipynb` из сборок, офлайн-бандлов и временных каталогов: (55, 550) вместо (55, 55) | Корпус — ноутбуки занятий Курса I по `hours_canon.PAIRS` (ровно 24) | `test_inv_5_solution_count_corpus_is_course_only_and_sees_tags`: копия вне курса не попадает в корпус, ±1 тег — ±1 |
| 8 | `test_B13_P5.py::test_inv_1_proverte_sebya_heading_has_4plus_details` | ENV-08a-fix разделила блок по specs/ENV-08 (ревизия 1, §C.7): `cell-041` — вопросы без `<details>`, `cell-041b` (`discussion`) — ответы | Ожидание: ячейка с заголовком одна, вопросов ряд 1..n, в следующей markdown-ячейке ровно n ответов (≥ 4), роль discussion | `test_inv_1_answers_split_is_env08a_fix_and_live`: раздел сделал коммит ENV-08a-fix, до него — одна ячейка с тем же числом вопросов и ответов; на родителе и в 4 мутациях — красный |
| 9 | `test_B13h.py::test_inv_6_changed_paths_within_allowed_set` | Чужие неотслеживаемые `docs/design/*` в рабочем дереве (6 файлов) | **Не правился**; файлы не коммитятся и не удаляются | Зелёный на чистом клоне коммита (см. «Прогоны») — долг описан ниже |

Внеплановая находка (№ 10): `test_ENV01.py::test_ENV01E_diff_within_whitelist` краснел уже на `dcc40ba` — коммит ENV-25
добавил `reports/coder-ENV-25.md`, `tests/test_B04.py`, `tests/test_Q05.py` вне белого списка. Список дополнен точными
путями правок ENV-25 и ENV-25b (15 строк `ALLOWED_RX`, блок «ENV-25 / ENV-25b»). Из-за общего рабочего дерева этот блок
уже вошёл в HEAD чужим коммитом: параллельная задача ENV-28 закоммитила `tests/test_ENV01.py` целиком (`0feb006`),
поэтому в коммите ENV-25b файла `tests/test_ENV01.py` нет.

## Что осталось красным и почему

1. `test_AI_24_registry.py::test_inv_24_7_fixture_rebuild_equal_except_commit` — эталонные фикстуры
   `ai-track/fixtures/engine-p5` (`v-08b619cafe69.json`, `v-a1ccdcb1f74d.json`) отличаются от пересборки в
   закреплённом Linux-окружении на машинную точность кластерной SE. Правка лежит в `ai-track/` (запрет для ENV-25b),
   перевод сравнения на допуск — ослабление. Нужна отдельная задача с решением формана: пересобрать фикстуры в
   опорном окружении и зафиксировать это ADR.
2. `test_B13h.py::test_inv_6_changed_paths_within_allowed_set` — красный только в рабочем дереве с чужими
   неотслеживаемыми `docs/design/*`; на чистом клоне зелёный. Долг владельца дерева: убрать файлы или добавить
   их в `.gitignore` — тест править не за что.

## Замечания форману

- Санкция на раздел «Проверьте себя» П5 взята из specs/ENV-08 (ревизия 1, §C.7, строки 98–99). Отчёта ревьюера
  с PASS по ENV-08a-fix в `reports/` нет (есть только `reviewer-ENV-08a.md` — FAIL на `a59e254`); migrация опирается
  на спеку и защищена тестом, но вердикт ревьюера по фиксу стоит получить.
- Во время работы в дереве параллельно шли ENV-26 и ENV-28 (правки `env/**`, `figures/**`, `tests/test_ENV20.py`,
  `tests/test_ENV21.py`, новый `tests/test_ENV26.py`, `tests/test_ENV01.py`) и лежат чужие неотслеживаемые
  `docs/design/*`. HEAD сдвинулся с `dcc40ba` на `0feb006`. В коммит ENV-25b чужое не входит: файлы добавлены по точным
  путям; единственное пересечение — блок ENV-25/ENV-25b в белом списке `tests/test_ENV01.py`, уехавший в коммит ENV-28.
- Прогон набора A шёл по рабочему дереву с чужими правками; заключительная проверка новых защит — на чистом клоне
  коммита ENV-25b (п. 3 «Прогонов»).

## Прогоны

Все прогоны — Docker `course-tests:latest`, `--network none`, `-p no:cacheprovider`, `-m "not slow"`
(`docker run --rm --network none -v "<репозиторий>:/work" -w /work course-tests:latest python -m pytest … -q`).
Машина была загружена прогонами параллельных задач, поэтому время большое.

1. **Затронутые файлы, набор A** — `tests/test_Q16.py tests/test_Q15.py tests/test_AI_28.py tests/test_AI_31.py
   tests/test_AI_30.py tests/test_AI_12.py tests/test_AI_24_parity.py tests/test_Q05.py tests/test_B13_P5.py
   tests/test_ENV01.py tests/test_AI_04b_detectors.py` (рабочее дерево до последних правок):
   `4 failed, 197 passed, 11 deselected in 1763.37s (0:29:23)`. Все 9 мигрированных тестов таблицы (кроме
   B14a, B13_P5 на тот момент и `AI_24_registry`) зелёные. Красные — четыре:
   - `test_AI_12.py::test_inv6_p5_later_edits_are_named_and_live`, `test_B13_P5.py::test_inv_1_proverte_sebya_…`,
     `test_B13_P5.py::test_inv_1_answers_split_…` — дефекты новых проверок (при снятом слое ошибок 3, а не 2 —
     мёртвая запись; у коммита, создавшего П5, нет родительской версии ноутбука; индексы «до/после» сдвинут
     `cell-027b`; заголовок «Ответы к «Проверьте себя»» подходил под прежнее регулярное выражение). Исправлены,
     повторно в Docker: `test_B13_P5.py -k "answers_split or proverte_sebya"` → `2 passed`;
     `test_AI_12.py -k p5_later` → `1 passed`.
   - `test_ENV01.py::test_ENV01E_diff_within_whitelist` — вне списка `reports/coder-ENV-28.md` (параллельная
     задача ENV-28). На HEAD `0feb006` (коммит ENV-28) повторная проверка тем же кодом: вне списка 0 файлов.
2. **`tests/test_B14a.py`** (сборка сайта во вложении): `55 passed, 2 deselected in 139.20s (0:02:19)`.
3. **Чистый клон коммита ENV-25b** (`git clone /src /work` внутри контейнера, HEAD `aa846b0`, без чужих
   неотслеживаемых файлов). Все новые защиты, детекторы и мигрированные тесты девяти файлов
   (`-k "later_edit or env09_layer or detector_mutations or p4_record or p5_later or truth_edit or req_later or
   local_repo_modules or numpy_2_4_6 or answers_split or proverte_sebya or inv5_p3_untouched or inv5_p4_untouched or
   inv_6_artifacts_not or inv6_p5_untouched or inv_24_3_p5_data or a_inv_1_requirements or inv_4_corpus or inv_4b"`):
   `24 passed, 157 deselected in 16.74s`. Пункт 9 и находка № 10
   (`tests/test_B13h.py tests/test_ENV01.py -k "inv_6_changed_paths or ENV01E_diff"`): `2 passed, 43 deselected in 0.60s`.
   Логи: `reports-local/_env25b_docker_{a,b,clean}.log` (каталог игнорируется).
4. **Сборка сайта:** `python site/build_site.py` → `RC=0`
   (`lessons: 24`, `playbook pages: 5`, `bank pages: 9`, `env: lessons 24, slides 494`).

Полный прогон всей базы не выполнялся: один набор A из 11 файлов шёл 29 минут. Эталон для сравнения —
44 failed + 2 errors из [coder-ENV-25.md](coder-ENV-25.md); из них закрыты 8 тестов таблицы (п. 1–8),
`test_AI_24_registry` остаётся красным, `test_B13h` зелёный вне загрязнённого дерева.

## Уборка

Диагностические скрипты и пробные сборки сайта (`reports-local/_env25b_diag_*.py`, `_env25b_site*`, `_env25b_build*.log`)
удалены; остались только логи прогонов в Docker. Чужие неотслеживаемые `docs/design/*` и правки параллельной задачи
(`figures/l07/*-dark.svg`) не тронуты.
