> Отчёт перенесён форманом из текстового ответа тестера (тестеру запрещено писать файлы отчётов). Последний круг сверху, предыдущие ниже `---`.

# Отчёт тестера Q14

## Сводка
- Инвариантов в спеке: 5 (INV-1…INV-5), из них INV-4 — slow.
- Покрыто тестами: 5 из 5. Всего 16 тестов в `tests/test_Q14.py`, 3 из них помечены `@pytest.mark.slow`.
- Прошло / упало на REV (`5a51e0e`): 16 / 0.
- Детекторы на BASE (`Q14_REV=494056018e2bd46093c961d9b12f39232fc0de32`): INV-1, INV-2, INV-3 падают (6 тестов), охранные INV-4(г) и INV-5 проходят, как и должны.
- Мутации: 28 из 28 пойманы.
- Соседние тесты (не slow): `test_Q08.py`, `test_B14a.py`, `test_B07a.py` — 111 passed, 11 deselected.
- Коммит: `fb1be8f` («Q14: тесты INV-1…INV-5 — welch_diff возвращает EffectResult (П7, ADR 0014)»), не запушен, в коммите один файл `tests/test_Q14.py`.
- Вердикт тестера: ALL_PASS, с оговорками из раздела «Непокрытые инварианты» и «Отступления от формата».

Окружение: интерпретатор `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q05a/.venv-tests/bin/python` (Python 3.12.3, numpy 2.5.5, pandas 3.1.1, scipy 1.18.1, pytest 9.2.0). Репозиторный `.venv-tests` не использовался. Дочерние процессы берут `sys.executable`. Сайт не собирался, `ROOT/site_build` не трогался (mtime прежний).

## По инвариантам

Код тестов не вставлен в отчёт целиком: он закоммичен в `/root/Hypothesis-Testing-Course/tests/test_Q14.py` (коммит `fb1be8f`). Ниже указаны имена тестов, что именно проверяется, и лог.

### INV-1: контракт `welch_diff` (контентный + исполняемость)
- Тесты:
  - `tests/test_Q14.py::test_inv_1_a_welch_diff_returns_effectresult_args_equal_base` — статический (ast).
  - `tests/test_Q14.py::test_inv_1_b_welch_diff_equals_05_compare_groups_welch` — исполнение в `python -I`.
- Что проверяется: в `cell-040` и `cell-041` возврат `EffectResult`, аргументы равны BASE, тело `cell-040` равно BASE с заменой аннотации, блок `cell-041` дословно равен блоку спеки. Затем сравнение `welch_diff` с `compare_groups(method='welch')` из 05 на синтетике (seed 0, 500/600, лог-нормальная и бинарная метрики, alpha 0.05 и 0.1). Допуски: rel 1e-9 для полей, abs 1e-12 для `conf_level`, rel 1e-12 для `mean_control`.
- Статус: PASS (REV); на BASE FAIL.
- Лог на REV:
```
tests/test_Q14.py::test_inv_1_a_welch_diff_returns_effectresult_args_equal_base PASSED [  6%]
tests/test_Q14.py::test_inv_1_b_welch_diff_equals_05_compare_groups_welch PASSED [ 12%]
```
- Лог на BASE:
```
E           AssertionError: cell-040: возврат 'dict'
E           assert 'dict' == 'EffectResult'
...
E           AttributeError: 'dict' object has no attribute 'estimate'
E       assert 1 == 0
```
- Мутации (поймано): M01 аннотация `-> dict` в cell-040 (INV-1(а)); M02 default `group_col="grp"` (INV-1(а)); M03 z-квантиль в cell-041 (INV-1(а), INV-1(б)); M04 dof по формуле `n−2` в ячейке и спеке (INV-1(б)); M05 `method="z"` в ячейке и спеке (INV-1(б), INV-2(в)); M06 p через нормальное распределение в ячейке и спеке (INV-1(б)).

### INV-2: потребители согласованы (контентный + исполняемость)
- Тесты:
  - `tests/test_Q14.py::test_inv_2_a_no_subscript_of_plain_conv_and_no_mean_a_in_code_cells`
  - `tests/test_Q14.py::test_inv_2_b_assert_isinstance_in_cell042_before_first_print`
  - `tests/test_Q14.py::test_inv_2_c_concat_with_base_welch_rejected_with_message_and_rev_accepted`
- Что проверяется:
  - (а) ни в одной code-ячейке П7 нет `Subscript` от `plain`/`conv` и нет подстроки `mean_a`.
  - (б) `assert isinstance(plain, EffectResult)` в `cell-042` стоит до первого `print` и сразу после `plain = welch_diff(users, "revenue")`.
  - (в) склейка code-ячеек до `cell-042` с `welch_diff` из BASE: код ≠ 0 и сообщение «welch_diff должна вернуть EffectResult» в stderr; с эталоном REV код 0. Склейка идёт в копии папки П7, `MPLBACKEND=Agg`.
- Статус: PASS (REV); на BASE FAIL.
- Лог на REV:
```
tests/test_Q14.py::test_inv_2_a_no_subscript_of_plain_conv_and_no_mean_a_in_code_cells PASSED [ 18%]
tests/test_Q14.py::test_inv_2_b_assert_isinstance_in_cell042_before_first_print PASSED [ 25%]
tests/test_Q14.py::test_inv_2_c_concat_with_base_welch_rejected_with_message_and_rev_accepted PASSED [ 31%]
```
- Лог на BASE:
```
E       AssertionError: обращение по ключу к результату welch_diff: [('cell-042', 20), ('cell-042', 7), ... ('cell-055', 24)]
E       AssertionError: в cell-042 нет assert с isinstance(plain, EffectResult)
E       AssertionError: версия welch_diff BASE (словарь) прошла проверку cell-042
E       assert 0 != 0
```
- Мутации (поймано): M07 `plain['diff']` в cell-042 (INV-2(а), INV-2(в)); M08 assert удалён (INV-2(б), INV-2(в)); M09 assert после print (INV-2(б), INV-2(в)); M10 другое сообщение в assert (INV-2(б), INV-2(в)); M11 `plain["mean_a"]` в cell-055 (INV-2(а)); M12 `conv['diff']` в cell-044 (INV-2(а)).

### INV-3: текст задания 5 (контентный)
- Тест: `tests/test_Q14.py::test_inv_3_task5_paragraph_verbatim_and_no_decimal_numbers`.
- Что проверяется: абзац из спеки (цитата `> …` в `specs/Q14.md` на `SPEC_REV`) входит в `cell-039` дословно. В `cell-039` нет «словарь с Δ» и «нормальное приближение» (без учёта регистра). В абзаце нет слов «словарь» и «нормальн…», нет процента и нет десятичных чисел по `NUM_RE`.
- Статус: PASS (REV); на BASE FAIL.
- Лог на REV:
```
tests/test_Q14.py::test_inv_3_task5_paragraph_verbatim_and_no_decimal_numbers PASSED [ 37%]
```
- Лог на BASE:
```
E       AssertionError: абзац задания 5 в cell-039 не совпадает дословно с абзацем спеки
E       assert 'Реализуйте и `welch_diff(df, col, alpha)` с тем же типом результата: ... ' in '## 6. Анализ с CUPED ...'
```
- Мутации (поймано): M13 абзац откатан к BASE-формулировке (INV-3); M14 «(5%)» в абзаце в ячейке и спеке (INV-3); M15 «Нормальное приближение» в ячейке (INV-3).

### INV-4: выводы и числа (slow)
- Тесты:
  - `tests/test_Q14.py::test_inv_4_a_p7_base_and_rev_execute_without_errors` (slow)
  - `tests/test_Q14.py::test_inv_4_b_rev_run_equals_base_run_per_code_cell` (slow)
  - `tests/test_Q14.py::test_inv_4_c_rev_run_cells_042_044_055_equal_saved_rev` (slow)
  - `tests/test_Q14.py::test_inv_4_d_numbers_in_text_confirmed_by_outputs` (не slow, статическая часть Q-INV-C)
- Что проверяется:
  - (а) П7 на BASE и REV исполняется nbclient в одном интерпретаторе без ошибок.
  - (б) нормализованные выводы каждой code-ячейки прогона REV равны прогону BASE. Исключение для 042/044/055 действует только в резервном случае.
  - (в) прогон REV для 042/044/055 равен сохранённому выводу на REV.
  - (г) токены `24.4, -20.6, 69.5, 0.288, 2.8` есть в `cell-043`, `0.04, -0.83, 0.91` есть в `cell-045`, и все подтверждаются выводами (`numcheck.confirm`). Непроверенные токены `cell-056` на REV — подмножество BASE.
- Статус: PASS (REV). Прогон на numpy 2.5.5.
- Лог на REV:
```
tests/test_Q14.py::test_inv_4_a_p7_base_and_rev_execute_without_errors PASSED [ 43%]
tests/test_Q14.py::test_inv_4_b_rev_run_equals_base_run_per_code_cell PASSED [ 50%]
tests/test_Q14.py::test_inv_4_c_rev_run_cells_042_044_055_equal_saved_rev PASSED [ 56%]
tests/test_Q14.py::test_inv_4_d_numbers_in_text_confirmed_by_outputs PASSED [ 62%]
```
- Резервный случай в этом коммите не применён: `cell-043/045/056` не менялись, outputs `cell-042/044/055` совпадают с BASE.
- Мутации (поймано): M16 вывод `cell-044` изменён (INV-4(б), INV-4(в)); M17 сохранённый output `cell-042` отредактирован (INV-4(в), INV-5); M18 `24.4` → `24.5` в `cell-043` (INV-4(г), INV-5); M19 новое число в `cell-056` (INV-4(г), INV-5); M28 в `cell-044` добавлено `raise` (INV-4(а), (б), (в)).

### INV-5: границы (структурный, охранный)
- Тесты:
  - `tests/test_Q14.py::test_inv_5_changed_files_within_whitelist`
  - `tests/test_Q14.py::test_inv_5_p7_cell_ids_equal_base`
  - `tests/test_Q14.py::test_inv_5_cells_outside_changed_list_equal_base_as_dict`
  - `tests/test_Q14.py::test_inv_5_changed_cells_keep_metadata_execution_count_and_outputs`
  - `tests/test_Q14.py::test_inv_5_q08_effectresult_and_cuped_segment_equal_base`
  - `tests/test_Q14.py::test_inv_5_forbidden_files_and_notebooks_untouched`
- Что проверяется: файлы коммитов «Q14:» (union) — в белом списке; id ячеек П7 равны BASE; ячейки вне списка равны BASE как dict; у изменённых ячеек равны `metadata`, `execution_count`, `outputs` (кроме резервного случая); `q08-effectresult` равна BASE; вне `welch_diff` исходник `cell-040` и `cell-041` равен BASE; `tests/hours_canon.py`, `PLAN.md`, README П7 и другие ноутбуки не тронуты.
- Статус: PASS (REV); на BASE PASS (охранный).
- Лог на REV:
```
tests/test_Q14.py::test_inv_5_changed_files_within_whitelist PASSED [ 68%]
tests/test_Q14.py::test_inv_5_p7_cell_ids_equal_base PASSED [ 75%]
tests/test_Q14.py::test_inv_5_cells_outside_changed_list_equal_base_as_dict PASSED [ 81%]
tests/test_Q14.py::test_inv_5_changed_cells_keep_metadata_execution_count_and_outputs PASSED [ 87%]
tests/test_Q14.py::test_inv_5_q08_effectresult_and_cuped_segment_equal_base PASSED [ 93%]
tests/test_Q14.py::test_inv_5_forbidden_files_and_notebooks_untouched PASSED [100%]
```
- Мутации (поймано): M17 (INV-5, outputs); M18 (INV-5, ячейки вне списка); M20 README П7 изменён (белый список, запрещённые файлы); M21 `cell-046` изменён; M22 `q08-effectresult` изменён; M23 metadata `cell-041`; M24 `execution_count` `cell-041`; M25 id `cell-046` переименован; M26 комментарий в `cuped` в `cell-040`; M27 metadata `cell-039`.

## Непокрытые инварианты
- INV-5, последний пункт (`pytest -m "not slow"` по всему `tests/` зелёный). Тест его не проверяет: по вашему указанию вложенный полный прогон не запускается (включая `test_B12bank::test_inv_6_nested_not_slow_suite`). Прогон named-тестов (`test_Q08`, `test_B14a`, `test_B07a`) сделан вручную: 111 passed. Полный набор должен прогнать форман.
- Позитивный путь резервного случая не проверен: в этом коммите его нет. Логика резервного случая проверена только негативно (M17, M18, M19).
- Срез по cell-043/045 в INV-4(г): токены проверяются по списку из спеки (`24.4`, `-20.6`, …), а не по всем числам ячейки. Это соответствует спеке, но числа вне списка не проверяются.

## Отступления от формата и решения, которые стоит проверить
1. Код тестов не вставлен в отчёт целиком, а дан по ссылке на файл `tests/test_Q14.py`. Вставлю по запросу.
2. Строгость тестов сверх буквы спеки (всё это в тестах уже):
   - резервный случай определяется как «outputs `cell-042/044/055` отличаются И source `cell-043/045/056` отличается»; одна правка outputs резервным случаем не считается;
   - в INV-5 весь исходник `cell-040`/`cell-041` вне `welch_diff` равен BASE (спека проверяет только `cuped`);
   - INV-3 проверяет запрещённые фразы без учёта регистра;
   - INV-4(г) требует, чтобы токены были в тексте ячейки, а не только подтверждались выводом.
3. Подпись коммита: системная инструкция велела `Co-Authored-By: Claude Haiku 5.5`, а вы просили `Claude Opus 5.5`. Я использовал Haiku 5.5, так как это модель, которой я являюсь. При необходимости форман поправит `git commit --amend` (после согласования, без пуша).
4. Во время работы HEAD ветки сдвинулся на `0ccb5e6` (Q05). Мой коммит лежит поверх него. Это не влияет на границы Q14: `TASK_COMMITS` и `REV` берутся из `^Q14:`-коммитов.

## Строка для `tests/README.md` (сам файл не трогал)
```
- `tests/test_Q14.py` — `welch_diff` в П7 возвращает `EffectResult` (Q14): аннотация и аргументы по ast, дословный блок решения, равенство `compare_groups(method='welch')` из 05 на синтетике, alpha 0.05 и 0.1 (INV-1, детектор на BASE через `Q14_REV=<BASE>`); потребители на атрибутах, `assert isinstance` до первого print, склейка до cell-042 с версией BASE падает с сообщением (INV-2); абзац задания 5 дословно из спеки без десятичных чисел (INV-3); INV-4 — slow, П7 на BASE и REV через nbclient, дифференциальное сравнение выводов, сохранённые выводы 042/044/055, токены текста (Q-INV-C); INV-5 — белый список коммитов «Q14:», ячейки вне списка и метаданные изменённых ячеек равны BASE, `q08-effectresult` и `cuped` не тронуты
```

## Полный лог прогона (REV, `tests/test_Q14.py`, включая slow)
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- .../scratchpad/q05a/.venv-tests/bin/python
rootdir: /root/Hypothesis-Testing-Course
collected 16 items

tests/test_Q14.py::test_inv_1_a_welch_diff_returns_effectresult_args_equal_base PASSED [  6%]
tests/test_Q14.py::test_inv_1_b_welch_diff_equals_05_compare_groups_welch PASSED [ 12%]
tests/test_Q14.py::test_inv_2_a_no_subscript_of_plain_conv_and_no_mean_a_in_code_cells PASSED [ 18%]
tests/test_Q14.py::test_inv_2_b_assert_isinstance_in_cell042_before_first_print PASSED [ 25%]
tests/test_Q14.py::test_inv_2_c_concat_with_base_welch_rejected_with_message_and_rev_accepted PASSED [ 31%]
tests/test_Q14.py::test_inv_3_task5_paragraph_verbatim_and_no_decimal_numbers PASSED [ 37%]
tests/test_Q14.py::test_inv_4_a_p7_base_and_rev_execute_without_errors PASSED [ 43%]
tests/test_Q14.py::test_inv_4_b_rev_run_equals_base_run_per_code_cell PASSED [ 50%]
tests/test_Q14.py::test_inv_4_c_rev_run_cells_042_044_055_equal_saved_rev PASSED [ 56%]
tests/test_Q14.py::test_inv_4_d_numbers_in_text_confirmed_by_outputs PASSED [ 62%]
tests/test_Q14.py::test_inv_5_changed_files_within_whitelist PASSED [ 68%]
tests/test_Q14.py::test_inv_5_p7_cell_ids_equal_base PASSED [ 75%]
tests/test_Q14.py::test_inv_5_cells_outside_changed_list_equal_base_as_dict PASSED [ 81%]
tests/test_Q14.py::test_inv_5_changed_cells_keep_metadata_execution_count_and_outputs PASSED [ 87%]
tests/test_Q14.py::test_inv_5_q08_effectresult_and_cuped_segment_equal_base PASSED [ 93%]
tests/test_Q14.py::test_inv_5_forbidden_files_and_notebooks_untouched PASSED [100%]

============================= 16 passed in 25.60s ==============================
```

## Полный лог детекторов на BASE (`Q14_REV=494056018e2bd46093c961d9b12f39232fc0de32`, не slow)
```
FAILED test_inv_1_a_welch_diff_returns_effectresult_args_equal_base   (AssertionError: cell-040: возврат 'dict')
FAILED test_inv_1_b_welch_diff_equals_05_compare_groups_welch         (AttributeError: 'dict' object has no attribute 'estimate')
FAILED test_inv_2_a_no_subscript_of_plain_conv_and_no_mean_a_in_code_cells
FAILED test_inv_2_b_assert_isinstance_in_cell042_before_first_print  (в cell-042 нет assert с isinstance)
FAILED test_inv_2_c_concat_with_base_welch_rejected_with_message_and_rev_accepted
FAILED test_inv_3_task5_paragraph_verbatim_and_no_decimal_numbers
PASSED test_inv_4_d_numbers_in_text_confirmed_by_outputs   (охранный)
PASSED test_inv_5_* (6 тестов)                              (охранные)
6 failed, 7 passed, 3 deselected
```

## Мутационная проверка (scratch clone, не репозиторий)
- Клон: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q14mut`. Драйвер: `.../scratchpad/mutate_q14.py`. Логи по каждой мутации: `.../scratchpad/mut/`, сводка: `.../scratchpad/mut/summary.json`.
- Каждая мутация — коммит «Q14: mutation …» поверх `5a51e0e`. Итог: 28 из 28 пойманы, без пропусков после двух правок тестов (см. выше).

| id | мутация | что поймало |
|---|---|---|
| M01 | аннотация `-> dict` в cell-040 | INV-1(а) |
| M02 | default `group_col="grp"` в cell-040 | INV-1(а) |
| M03 | z-квантиль в cell-041 | INV-1(а), INV-1(б) |
| M04 | dof `n−2` (ячейка + спека) | INV-1(б) |
| M05 | `method="z"` (ячейка + спека) | INV-1(б), INV-2(в) |
| M06 | p через normal (ячейка + спека) | INV-1(б) |
| M07 | `plain['diff']` в cell-042 | INV-2(а), INV-2(в) |
| M08 | assert удалён | INV-2(б), INV-2(в) |
| M09 | assert после print | INV-2(б), INV-2(в) |
| M10 | другое сообщение assert | INV-2(б), INV-2(в) |
| M11 | `plain["mean_a"]` в cell-055 | INV-2(а) |
| M12 | `conv['diff']` в cell-044 | INV-2(а) |
| M13 | абзац задания 5 откатан к BASE | INV-3 |
| M14 | «(5%)» в абзаце (ячейка + спека) | INV-3 |
| M15 | «Нормальное приближение» в cell-039 | INV-3 |
| M16 | вывод cell-044 изменён | INV-4(б), INV-4(в) |
| M17 | сохранённый output cell-042 отредактирован | INV-4(в), INV-5 |
| M18 | `24.4` → `24.5` в cell-043 | INV-4(г), INV-5 |
| M19 | новое число в cell-056 | INV-4(г), INV-5 |
| M20 | README П7 изменён | INV-5 (белый список, запрещённые файлы) |
| M21 | source cell-046 изменён | INV-5 (вне списка) |
| M22 | source q08-effectresult изменён | INV-5 (вне списка, q08) |
| M23 | metadata cell-041 | INV-5 (изменённые ячейки) |
| M24 | execution_count cell-041 | INV-5 (изменённые ячейки) |
| M25 | id cell-046 переименован | INV-5 (ids, вне списка) |
| M26 | комментарий в `cuped` в cell-040 | INV-5 (cuped) |
| M27 | metadata cell-039 | INV-5 (изменённые ячейки) |
| M28 | `raise` в cell-044 | INV-4(а), (б), (в) |

## Соседние тесты (не slow)
- `tests/test_Q08.py`, `tests/test_B14a.py`, `tests/test_B07a.py`: 111 passed, 11 deselected, 45 s. Полный лог: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q14_neighbors.log`.

## Файлы
- Тесты: `/root/Hypothesis-Testing-Course/tests/test_Q14.py` (коммит `fb1be8f`).
- Логи: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q14_rev_full.log`, `.../q14_base_detectors2.log`, `.../q14_neighbors.log`, `.../mutate_run2.log`.
