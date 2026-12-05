> Отчёт перенесён форманом из текстового ответа тестера (тестеру запрещено писать файлы отчётов). Последний круг сверху, предыдущие ниже `---`.

# Отчёт тестера Q16

## Сводка
- Инвариантов в спеке: 6 (INV-1…INV-6), подпункты INV-4a…4g.
- Покрыто тестами: 6 из 6. Все инварианты проверяются тестами в `tests/test_Q16.py`.
- Прогон четырёх файлов на коммите `7cc201c` (`tests/test_Q16.py tests/test_B04.py tests/test_B06c.py tests/test_Q11.py -m "not slow"`, stdin из /dev/null, интерпретатор scratchpad venv): **57 passed, 1 xfailed, 5 deselected, exit 0**.
- Мутации: 24 мутации во временных копиях репо, каждая поймана хотя бы одним тестом. Тесты не ловили только мутацию «+0.3 в cell-086» в первом заходе, и то из-за ошибки моей мутации (правил только `stream`, а число 0.34 лежит в `text/plain`). После исправления мутация поймана.
- Вердикт по спеке: **INV-1…INV-6 PASS**.
- Дополнительно найден дефект `num_explained.strip` (не из спеки, отвечает на вопрос об отступлении кодера): **при якоре, оканчивающемся на `](`, без закрывающей `)` в хвосте ячейки `strip` стирает весь хвост ячейки**. Дефект зафиксирован `xfail(strict=True)`, требует решения кодера или ревьюера.

## Ответ на вопрос про отступление кодера (strip и `](`)
- Корректная ссылка (`([занятие 08](URL), …)`): `strip` удаляет только опорную фразу и цель ссылки до первой `)`. Числа вне ссылки не теряются. Поведение совпадает с регуляркой `_nums` (`\]\([^)]*\)`). Проверено тестом `test_inv_5_strip_removes_only_anchor_in_well_formed_link` (PASS).
- Ссылка без закрывающей `)` и без `)` дальше в ячейке: `strip` делает `j = len(text)` и стирает весь хвост. `_nums` в этом случае ничего не стирает. Пример (проверено на копии кодера, без правок в репо):
  - вход: `Вступление 0.5 п.п. Гейткипинг из ([занятие 08](https://x.example/a%20b — хвост без скобки. Итог: эффект 7.5 п.п., p = 0.031.`
  - `strip` оставляет `'Вступление 0.5 п.п. '`, сверяемые числа: `['0.5']`
  - `_nums` без strip даёт `['0.031', '0.5', '08', '20', '7.5']`
  - то есть `7.5` и `0.031` молча выпадают из сверки. Для текущего корпуса это не срабатывает: в `cell-80` 04 ссылка закрыта правильно, `errors("04") == []`, и это проверено. Дефект латентный.
- Вывод: для текущего корпуса число скрыть нельзя, но для незакрытой ссылки скрыть можно. Исправление за кодером: при отсутствии `)` не вырезать хвост (оставить текст или сообщить об ошибке в `errors`).

## По инвариантам

### INV-1: `EXPLAINED` содержит ровно три записи, структура и отсутствие `NUM_EXCLUDED`
- Тест: `tests/test_Q16.py::test_inv_1_explained_list_structure`
- Статус: PASS
- Что проверяет: набор `{(П4,+0.2),(04,05),(04,08)}`; `len(reason) >= 30`; `kind` и обязательные поля; токен входит в находки регулярки по anchor; регулярки `CONSUMER_RE["04"]` равна `test_B04.NUM_RE` и `CONSUMER_RE["П4"]` равна `[+-]\d+\.\d+` из T3; `NUM_EXCLUDED` нет в `test_B04.py`; в исходниках `_nums`, `_t2_unconfirmed`, `_t2_actual`, T3 нет литералов `'05'`, `"05"`, `'08'`, `"08"`, `'+0.2'`, `"+0.2"`.
- Лог:
```
tests/test_Q16.py::test_inv_1_explained_list_structure PASSED            [  1%]
```
- Код: `tests/test_Q16.py`, функция `test_inv_1_explained_list_structure` (коммит `7cc201c`).
- Мутации:
  - удалён токен «+0.2» (переименован в `+0.2X`): FAILED test_inv_1, а также 7 других Q16-тестов и T3. Поймана.
  - `reason` сокращён до «ок»: FAILED test_inv_1 (и test_inv_2, test_inv_4e/f, test_B04 INV-5). Поймана.
  - возвращён `NUM_EXCLUDED = {"08"}` в `_nums`: FAILED test_inv_1. Поймана.
  - литерал `"05"` добавлен в тело `_nums`: FAILED test_inv_1. Поймана.

### INV-2: `errors("04") == []`, `errors("П4") == []` на HEAD; причина «+0.2» (cell-072 = 0.17)
- Тест: `tests/test_Q16.py::test_inv_2_head_errors_empty_and_reason_of_plus_02`
- Статус: PASS
- Лог:
```
tests/test_Q16.py::test_inv_2_head_errors_empty_and_reason_of_plus_02 PASSED [  3%]
```
- Отдельный запуск с `-s` печатает: `Дни 8–28: 0.17`.
- Мутации:
  - cell-072 `+0.17` → `+0.47`: FAILED test_inv_2, test_inv_4_control, test_inv_3, test_inv_5_consumer и `test_B06c INV-4`. Поймана.
  - cell-072 `+0.17` → `+0.12` (вне допуска 0.05): FAILED test_inv_2 и test_inv_4b. Поймана.

### INV-3: общая сверка принимает «+0.3» случайно; причина по значению его отвергает
- Тест: `tests/test_Q16.py::test_inv_3_old_check_accepts_plus_03_by_coincidence_new_reason_rejects`
- Статус: PASS
- Что проверяет: `numcheck.confirm("+0.3", [cell-086]) is True` (ловушка через `+0.34`). Затем `verify` с token `+0.3` и заменой в cell-087 даёт непустой список, и среди сообщений есть `значение в выводе 0.17`.
- Лог:
```
tests/test_Q16.py::test_inv_3_old_check_accepts_plus_03_by_coincidence_new_reason_rejects PASSED [  5%]
```
- Мутации:
  - отключена проверка значения (`if False and abs(v - x) > Decimal(5)…`): FAILED test_inv_3 (assert `errs` и `значение в выводе 0.17`) и test_inv_4b. Поймана.
  - в cell-086 (stream и text/plain) `+0.3` → `+0.9`, то есть ловушка-предпосылка разрушена: FAILED test_inv_3, test_inv_5_consumer, test_B04 INV-6 и test_B06c INV-4. Поймана.
  - первая попытка этой мутации была ошибочной (правились только stream), число 0.34 лежит в `execute_result/text/plain`. Перезапуск с исправленной мутацией дал поимку.

### INV-4: мутационная матрица (а)…(ж)
- Тесты: `test_inv_4_control_unmutated_is_clean`, `test_inv_4a_p4_text_changed`, `test_inv_4b_p4_output_changed`, `test_inv_4c_04_lesson_05_changed`, `test_inv_4d_04_lesson_08_changed`, `test_inv_4e_missing_folder`, `test_inv_4f_missing_marker`, `test_inv_4g_anchor_duplicated`.
- Статус: PASS (все 8 зелёные на HEAD; контроль без мутации даёт `[]`).
- Лог (фрагмент):
```
tests/test_Q16.py::test_inv_4_control_unmutated_is_clean PASSED          [  6%]
tests/test_Q16.py::test_inv_4a_p4_text_changed PASSED                    [  8%]
tests/test_Q16.py::test_inv_4b_p4_output_changed PASSED                  [ 10%]
tests/test_Q16.py::test_inv_4c_04_lesson_05_changed PASSED               [ 12%]
tests/test_Q16.py::test_inv_4d_04_lesson_08_changed PASSED               [ 13%]
tests/test_Q16.py::test_inv_4e_missing_folder PASSED                     [ 15%]
tests/test_Q16.py::test_inv_4f_missing_marker PASSED                     [ 17%]
tests/test_Q16.py::test_inv_4g_anchor_duplicated PASSED                  [ 18%]
```
- Дописано тестером: 4a и 4c теперь вызывают настоящие потребители на мутированных ячейках (`test_B06c` и `test_B04`, через monkeypatch, диск не трогается). Тест требует, чтобы сообщение содержало `П4 «+0.2»` или `04 «05»`. 4b проверяет причину по значению 0.47, 4e и 4f проверяют текст сообщения.
- Мутации на ноутбуках (копии в scratchpad):
  - (а) П4 cell-087 `+0.2`→`+0.3`: FAILED test_B06c INV-4 и test_B04 INV-6 и test_inv_4a и test_inv_5_strip. Поймана.
  - (б) П4 cell-072 `+0.17`→`+0.47`: FAILED test_B06c INV-4 и test_inv_2. Поймана.
  - (в) 04 `занятие 05`→`занятие 06`: FAILED test_B04 INV-5 (первая строка `errors("04")`). Поймана.
  - (г) 04 `занятие 08`→`занятие 09`: FAILED test_B04 INV-5. Поймана.
- Мутации самих проверок `verify`:
  - `verify` всегда `[]`: FAILED 8 тестов (3, 4a–4g). Поймана.
  - без проверки папки: FAILED 4e, но с `IndexError`, а не с assert. Поймана, но слабо.
  - без проверки маркера: FAILED 4f. Поймана.
  - без проверки числа вхождений: FAILED 4a, 4c, 4d, 4g. Поймана.
- Замечание о хрупкости: мутационные тесты в тестах рассчитывают на чистый диск. Если мутация уже записана на диск, `replace` падает на `count` и даёт «ложный» FAIL. Для текущего репо не важно.

### INV-5: `pytest test_B04 test_B06c test_Q11 -m "not slow"` зелёный; strip даёт набор без «+0.2» с «+0.94», «+0.47»
- Тесты:
  - `tests/test_Q16.py::test_inv_5_strip_and_signed_set` (PASS)
  - `tests/test_Q16.py::test_inv_5_strip_removes_only_anchor_in_well_formed_link` (PASS, добавлен тестером)
  - `tests/test_Q16.py::test_inv_5_strip_does_not_hide_tail_after_unclosed_link` (XFAIL strict, добавлен тестером)
  - `tests/test_Q16.py::test_inv_5_consumer_tests_pass` (PASS)
- Лог:
```
tests/test_Q16.py::test_inv_5_strip_and_signed_set PASSED                [ 20%]
tests/test_Q16.py::test_inv_5_strip_removes_only_anchor_in_well_formed_link PASSED [ 22%]
tests/test_Q16.py::test_inv_5_strip_does_not_hide_tail_after_unclosed_link XFAIL [ 24%]
tests/test_Q16.py::test_inv_5_consumer_tests_pass PASSED                 [ 25%]
```
- Лог xfail при `--runxfail`:
```
>       assert {"7.5", "0.031"} <= kept
E       AssertionError: assert {'0.031', '7.5'} <= set()
E         Extra items in the left set:
E         '0.031'
E         '7.5'
```
- Мутации:
  - `strip` сделан no-op: FAILED test_inv_5_strip_and_signed_set, well-formed, xfail (XPASS strict → FAILED), test_inv_5_consumer, test_B04 INV-5 и test_Q11 INV-4. Поймана.
  - потребитель B06c сломан (`assert False` в начале теста): FAILED test_B06c INV-4, test_inv_5_consumer и test_inv_4a (сообщение «мутация потребителя» не совпадает с ожидаемым). Поймана.

### INV-6: коммиты `^Q16:` только из белого списка
- Тест: `tests/test_Q16.py::test_inv_6_commit_files_whitelist`
- Статус: PASS. Добавлена проверка непустоты набора (раньше пустой набор проходил бы зелёным).
- Лог:
```
tests/test_Q16.py::test_inv_6_commit_files_whitelist PASSED              [ 27%]
```
- Мутации (в копиях с git):
  - коммит `Q16: мутация — правка numcheck` с файлом `tests/numcheck.py`: FAILED, `AssertionError: {'tests/numcheck.py'}`. Поймана.
  - HEAD переименован в `Q99:` (Q16-коммитов нет): FAILED, `нет коммитов с темой Q16:`. Поймана.

## Непокрытые инварианты
- Нет. Все INV-1…INV-6 покрыты тестами, каждый проверен мутацией.
- Ограничение: INV-6 проверяет только историю Q16-коммитов, не будущие коммиты. Это свойство самой спеки.
- Дефект strip (см. выше) спеке не противоречит напрямую, но он не покрыт спекой. Нужно решение кодера или ревьюера: исправить `strip` для незакрытой ссылки или зафиксировать как известное ограничение в `tests/README.md`.

## Коммит и состояние репо
- Коммит: `7cc201c` «Q16: тесты INV-1…INV-6 …», только `tests/test_Q16.py`, последняя строка `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` (по указанию заказчика задачи). Не запушен.
- В дереве остались чужие правки (П7, PROGRESS, ADR 0014, `specs/Q14.md`, а также во время работы появились `tests/README.md` и `tests/test_Q05.py`). Я их не трогал и не коммитил.

## Полный лог прогона
- Полный лог финального прогона четырёх файлов: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/final_run.txt`
- Итог: `57 passed, 5 deselected, 1 xfailed in 30.01s`, exit 0.
- Логи мутаций: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/mut/log_*.txt`.
- Скрипт мутаций: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/mutate.py`, runner: `.../scratchpad/mut/run_mut.sh`. Мутации применялись только к копиям в `.../scratchpad/mut/`, репо не менялось.

## Вердикт
- INV-1…INV-6: **PASS** (каждый покрыт тестом с реальной проверкой, каждый поймал мутацию).
- Дополнительно: дефект `num_explained.strip` при незакрытой ссылке, зафиксирован `xfail(strict=True)`. Требует решения кодера.
