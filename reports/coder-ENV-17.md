# ENV-17 — отчёт кодера: numcheck подтверждает только результат, не логи и не repr виджетов

Коммит: `ENV-17: numcheck — подтверждает только результат, не логи и не repr`. Задача начата на `a7d6886`; коммит лёг поверх
`893f613` (ENV-21c) — за это время менялись только `figures/**` (550 файлов), два файла `env/` и один отчёт, `tests/` и ноутбуки
те же, поэтому все прогоны ниже относятся и к `a7d6886`, и к родителю коммита. Спеки `specs/ENV-17.md` нет —
работа по формулировке формана и инвариантам бэклога: ENV-80 (структурный), ENV-81 (контентный). Сырые логи прогонов —
`reports-local/_env17_*.txt` (каталог игнорируется git); хвосты ключевых — в разделе 6.

## 1. Что изменено в источнике подтверждения — `tests/numcheck.py`

| Вид (`output_kind`) | Вывод | Подтверждает |
|---|---|---|
| `result` | `stream` канала `stdout` (печать кода; канал не назван — считается `stdout`), `execute_result`, `display_data` без widget-view | да |
| `log` | `stream` канала `stderr`: логгер библиотек («took 23 seconds», «at least 4 chains»), предупреждения, tqdm | нет |
| `widget` | вывод с `application/vnd.jupyter.widget-view+json`: его `text/plain` — repr виджета (значения и границы слайдеров) | нет |

- `_output_text(cell, kinds=(RESULT,))`, `output_numbers(cell, kinds=(RESULT,))` — по умолчанию только результаты.
- `confirm(token, cells, derivations=("id",), lesson=None)`, `unconfirmed(tokens, cells, derivations=("id",), lesson=None)`: новый
  параметр `lesson` — последний по счёту, у существующих вызовов сигнатура не менялась.
- `NONRESULT_EXCEPTIONS = {(занятие, id ячейки, токен): пояснение}` и `is_exception(lesson, cell, token)`: запись открывает
  лог/repr только для названного занятия, ячейки и токена и только если вызов передал `lesson`.
- `num_explained.py` не менялась: её сверка вида `value` читает `numcheck._output_text(found[0])` и автоматически получила
  правило «только результат».
- Подстроки `interact` в `numcheck.py` нет (требование `test_ENV21`).

## 2. Решение: граница проходит по автору текста, а не по типу вывода

Формулировка задачи говорит «не `stream`». Реализовано иначе: **`stream`/`stdout` остаётся результатом**, логом признан только
`stream`/`stderr`. Почему (числа — вывод скрипта, `reports-local/_env17_diff2.txt`, 24 ноутбука Курса I):

| Вывод | выводов | чисел |
|---|---:|---:|
| `stream`/`stdout` | 283 | 2750 |
| `execute_result` | 124 | 2620 |
| `display_data` без widget-view | 207 | 196 |
| `display_data` с widget-view | 31 | 105 |
| `stream`/`stderr` | 88 | 85 |

`stream` без поля `name` в корпусе нет. Исключить весь `stream` нельзя:

1. INV-1 `test_Q11` (контракт numcheck) построен на синтетических `stream`/`stdout`-ячейках — «не ослаблять test_Q11».
2. `print` в ноутбуках — основной законный источник (2750 чисел); например, П4 `cell-072` (`+0.17 п.п.`) читается через
   `_output_text` в `num_explained`/Q16, синтетический `stream` без `name` — в `test_V4._source_cell`.
3. Все 132 ложные пары ENV-80/81 лежат в `stderr` и widget-view (л13 — 76 чисел в логе, л12 — 17 в repr); в `stdout` их нет.

Расхождение с буквой задания зафиксировано здесь и в `tests/README.md` («Контракт»). Решение неочевидное — ADR предлагаю
оформить форману (`docs/decisions/` вне моего списка файлов).

## 3. Список исключений — пуст

Дифференциал «старое правило → новое» по всему корпусу (токены markdown, пул — все code-ячейки ноутбука): подтверждение
потеряли 26 токенов в 12 ноутбуках — и все через лог или repr:

`л01` 200; `л02` 0.10 0.5 05 5; `л05` -1 05 3000 5 5.0; `л07` 1.5; `л08` 6; `л09` 07 7; `л10` 0,057 057 50 6; `л11` 10 100 60;
`л12` 0.02; `л13` 23 34 4; `л14` 5.

Среди них нет значения, которое курс считает и печатает только в лог, поэтому в `NONRESULT_EXCEPTIONS` записывать нечего.
Механизм и валидатор (форма ключа, пояснение ≥ 30 символов, занятие и ячейка существуют, запись не устарела) готовы
к появлению такой записи. Для сравнения: законные подтверждения не потерял ни один токен.

## 4. Токены л13 `4`, `23`, `34` и л12 `0.02` — «не подтверждено» (ENV-81)

Что подтверждало их на `a7d6886` (вывод `reports-local/_env17_hits.txt`):

- `4` — «We recommend running at least 4 chains…» из stderr `b10c-wf-fit`, `b10c-wf-overdisp`, `gen073`.
- `23` — «took 23 seconds» из stderr `gen100`, `gen102`.
- `34` — «took 34 seconds» из stderr `gen073`.
- `0.02` — `FloatSlider(value=0.02, …)` из repr виджетов `cell-009`, `cell-015` (л12).

Исключением это не делаем: ни одно из этих чисел не является результатом расчёта, который курс печатает только в лог.
`23` и `34` — целые токены без результата; «23%» и «34%» подтверждаются настоящими источниками и остались подтверждёнными:
`confirm("23%", [b10c-wf-fit], ("id", "pct"))` → True, `confirm("34%", [gen081], ("id", "pct"))` → True (0.344).

## 5. Детекторы — `tests/test_ENV17.py` (50 тестов, без `slow`)

- **Правило** — три мутанта `numcheck` в памяти (файл не меняется): stderr-лог читается как результат; repr виджета
  читается; фильтр видов игнорируется. Каждый обязан дать непустой список нарушений с названной парой (11 параметров:
  л13 `23`/`34`/`4` из лога, л10 `57`/`50` из лога, л12 `0.02` и л13 `0.05` из repr, л10 `50` из repr).
- **Данные** — подмена в тексте: л13 «$p_{ppc}$ = 0.956» → «= 58» (58 — «took 58 seconds» из stderr `b10c-wf-fit`);
  л12 «ICC 0.02» → «ICC 0.2» (0.2 — параметр слайдера из repr `cell-009`). На текущей ревизии подмена отвергнута; тот же
  тест утверждает, что на родителе она проходила (`old.confirm(...) is True`).
- **Ревизия** — `numcheck` с родителя первого коммита «ENV-17:» через `git show`: 132 ложные пары в 15 ноутбуках, с
  названными парами в л10, л12, л13; на текущей ревизии — 0. Переменная `ENV17_REV=<rev>` применяет чужую ревизию
  ко всем тестам файла.
- **Исключения** — механизм открывает лог только названному занятию, ячейке и токену; валидатор отвергает каждый вид
  неверной записи.
- **Корпус** — параметризованный обход 24 ноутбуков: ни одно число из stderr/repr ячейки не подтверждает токен, если его
  нет среди результатов той же ячейки.

## 6. Итог pytest (Docker `course-tests:latest`, `-m "not slow" -p no:cacheprovider`)

| Набор | Итог |
|---|---|
| `tests/test_ENV17.py` | `50 passed in 11.21s` |
| он же с `ENV17_REV=a7d6886` (старый numcheck) | `26 failed, 24 passed` — красные ровно корпусные и контентные проверки |
| база `a7d6886` до правки, набор из задания (`test_Q11 test_Q16 test_Q29 test_B05 test_B10d`) | `2 failed, 98 passed, 4 deselected` |
| тот же набор + `test_ENV17`, `test_B06b`, `test_B07a`, `test_B10c` + все импортёры numcheck (`test_B04 test_B06c test_B11 test_B10d2 test_B13_P5 test_B13_P6 test_B16 test_ENV09 test_ENV21 test_Q05 test_Q14 test_Q21 test_Q22 test_Q23 test_Q24 test_Q27 test_V3 test_V4 test_V5`), 27 файлов | `14 failed, 770 passed, 38 deselected` |
| то же без 5 тестов с вложенным pytest | `12 failed, 767 passed, 43 deselected` |
| читатели `tests/README.md` (`test_Q15 test_V15 test_Q18 test_Q31 test_Q17 test_Q30 test_B15c test_B13h test_ENV01`) | `2 failed, 171 passed` — оба разобраны ниже; после правки белого списка `test_ENV01.py` — `25 passed` |
| финальная проверка на `893f613` + коммит: `test_ENV17.py test_ENV01.py` | `75 passed in 175.26s` |

Вывод по таблице: **ни один тест, который вызывает `numcheck`, не покраснел из-за ENV-17**. Законные подтверждения
импортёров (`test_Q11`, `test_Q16`, `test_Q29`, `test_B04`, `test_B06c`, `test_B11`, `test_B10d2`, `test_B13_P5/P6`,
`test_B16`, `test_ENV09`, `test_Q05`, `test_Q14`, `test_Q21`–`test_Q24`, `test_Q27`, `test_V3`–`test_V5`) — зелёные, кроме
перечисленных ниже, где причина не в numcheck.

### 6.1. Красные, существовавшие на `a7d6886` до правки (не правились)

- `test_Q16::test_inv_4b_p4_output_changed` — с `3ea4960` (ENV-09e-p4): `text` stream-вывода `cell-072` П4 стал `str`
  (был `list`), мутация теста `[t.replace("+0.17", "+0.47") for t in o["text"]]` перебирает символы и ничего не меняет.
- `test_Q16::test_inv_5_consumer_tests_pass` → `test_B04::test_inv_4_p2_outputs_match_parent_outside_new_cells` —
  с `9d6b609` (ENV-09e-p2): outputs П2 перевыполнены, у 14 ячеек отличаются от родителя `d67f29a`.
- `test_Q05::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source` и три его зеркала
  (`test_Q21::test_inv_4_head_nb_boundary_no_violations`, `test_Q22::test_inv_5_a_inv_3_green_on_head`,
  `test_Q23::test_inv_4_a_inv_3_green_on_head`) — с `3ea4960`: П4 перевыполнен (outputs ~28 ячеек, source `cell-002`).
- `test_Q05::test_a_inv_1_requirements_are_c2_against_a_base` — в `tests/requirements-tests.txt` добавлены пакеты
  (jupyter-server, nbconvert, …) сверх четырёх пинов ревизии A.
- `test_Q05::test_inv_4_corpus_imports_are_in_requirements` — импорты `websocket` (`test_ENV02`, `test_ENV14`) и `runner`
  (`test_ENV09`) без распределения в файле версий.
- `test_B13_P5::test_inv_1_proverte_sebya_heading_has_4plus_details` — в П5 два заголовка «Проверьте себя» (ячейки 42, 43).
- `test_Q15::test_inv_5_q15_commits_touch_only_whitelist_and_code_untouched` — с `80b3e3d` (ENV-09b): `tests/exec_helpers.py`
  менялся после коммитов Q15.

Все они читают ноутбуки, версии пакетов или историю git, которые ENV-17 не трогает. На чистом `a7d6886` (второй клон, без
моих файлов) эти десять тестов дают `10 failed in 135.05s` — та же картина, что и с коммитом (`reports-local/_env17_base_red.txt`);
набор из задания на чистом `a7d6886` — `2 failed, 98 passed, 4 deselected` (`_env17_baseline_clean.txt`).

### 6.2. Красные только из-за окружения (не связаны с ENV-17)

`test_B07a::test_inv_4_task1_check_rejects_lazy_clean_logs`, `test_B07a::test_inv_4_task1_check_accepts_reference_solution` и
`test_V5::test_inv_5_test_b07c_green_on_head` ждут `/work/.venv-tests/bin/python` — Linux-venv, которого нет ни во временном
клоне, ни в основном дереве (там Windows-venv: `.venv-tests/Scripts/`); `numcheck` эти тесты не проверяют.
`test_B11::test_inv_6_regression_pytest_on_head` в клоне превысил таймаут 1500 с под нагрузкой (другие агенты параллельно
гоняли Docker) — в основном дереве зелёный (6.3).

### 6.3. Контрольные прогоны после коммита (основное дерево, HEAD `024e31f`)

- `pytest tests/test_ENV17.py tests/test_Q11.py -q -m "not slow"` — `62 passed, 1 deselected in 43.90s`
  (`test_Q11` читает `numcheck` из HEAD, то есть уже новый).
- Команда задания `pytest tests/test_ENV17.py tests/test_Q11.py tests/test_Q16.py tests/test_Q29.py tests/test_B05.py
  tests/test_B10d.py -q -m "not slow"` — `2 failed, 148 passed, 4 deselected in 413.67s`; красные — два из п. 6.1
  (`test_Q16::test_inv_4b_p4_output_changed` и `test_Q16::test_inv_5_consumer_tests_pass` →
  `test_B04::test_inv_4_p2_outputs_match_parent_outside_new_cells`).
- Три вложенных регрессионных набора, снятые в клоне: `test_B10d2::test_inv_6_regression_pytest_on_head`,
  `test_B06c::test_inv_4_b04_p4_checks_pass_on_head`, `test_B11::test_inv_6_regression_pytest_on_head` —
  `3 passed in 1272.32s`.
- `tests/test_ENV17.py` + `tests/test_ENV01.py` (белый список с тремя строками ENV-17) — `75 passed in 175.26s`.

Логи: `reports-local/_env17_post_fast.txt`, `_env17_post_lead.txt`, `_env17_post_nested.txt`, `_env17_final_trial.txt`.

## 7. Файлы

Изменены: `tests/numcheck.py`, `tests/test_ENV17.py` (новый), `tests/README.md` (контракт numcheck, раздел «Что уже есть»,
«История правок: ENV-17»), `reports/coder-ENV-17.md`, `tests/test_ENV01.py` — три строки в `ALLOWED_RX` (`tests/numcheck.py`,
`tests/test_ENV17.py`, `reports/.*ENV-17.*\.md`): конвенция ENV-серии, без них `test_ENV01E_diff_within_whitelist` красный
после коммита (было проверено). Не менялись: ноутбуки, `figures/**`, `env/**`, `site/**`, `ai-track/**`, `docs/**`,
`tests/num_explained.py`, `test_Q11`, `test_Q16`, `test_Q29` и остальные тесты.

## 8. Замечания вне рамок задачи

1. «Открытый вопрос» в `figures/l12/numbers.md` и `figures/l13/numbers.md` (числа текста подтверждались логом/repr) этой
   задачей закрывается на уровне `numcheck`; сами файлы менять было запрещено. В `figures/l12/numbers.md` источники
   названы `gen009`/`gen015`, тогда как id этих ячеек в ноутбуке л12 — `cell-009`/`cell-015` (текст с «ICC 0.02» — `cell-016`).
2. Проверки с собственным пулом вывода (B05, B06b, B07a, B10c, B10d, B06c INV-3, Q02/Q03/Q06) `numcheck` не используют
   и по-прежнему читают лог/repr в своих пулах — отдельная задача, если правило ENV-80 распространять и на них.
3. `display_data` без widget-view у фигур содержит строку `Figure size 640x480` — ещё один «чужой» источник чисел: она есть
   в 196 выводах корпуса. Токенов текста, подтверждаемых только этой строкой, — 0 (`reports-local/_env17_figsize.txt`),
   поэтому строка не фильтровалась (ограничение описано в docstring `numcheck`).
4. Пять тестов с вложенным pytest (`test_Q16::test_inv_5_consumer_tests_pass`, `test_B10d::test_inv_6_regression_tests_pass_on_head`,
   `test_B10d2::test_inv_6_regression_pytest_on_head`, `test_B11::test_inv_6_regression_pytest_on_head`,
   `test_B06c::test_inv_4_b04_p4_checks_pass_on_head`) под полной нагрузкой машины не укладываются в таймауты —
   прогон 27 файлов занял 52 мин.
5. В `IMPROVEMENT-BACKLOG.md` идентификатор `ENV-17` используется дважды: карточка этой задачи и инвариант
   «виджет на слайде пересчитывается при изменении параметра» в блоке слайдов.
6. Если появится `specs/ENV-17.md`, в белый список `ALLOWED_RX` (`tests/test_ENV01.py`) понадобится строка
   `^specs/ENV-17\.md$` — по конвенции других ENV-задач; сейчас её нет, потому что файла спеки нет.
