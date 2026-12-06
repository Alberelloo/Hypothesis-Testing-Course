> Отчёт перенесён форманом из текстового ответа тестера (тестеру запрещено писать файлы отчётов).

# Тест-отчёт Q07

## Сводка
- Инвариантов в спеке: INV-1…INV-5 (5). Общие Q-INV-A, Q-INV-B, Q-INV-C, Q-INV-D покрыты тестами внутри файла (C через INV-2, B через INV-4).
- Тестов: 23 в `tests/test_Q07.py` (из них 4 детектора на BASE/мутантах и 1 информационный). Прогон на рабочем дереве с REV по умолчанию (201ffff): 22 PASS, 1 FAIL.
- Единственное падение: `test_inv_4_regression_files_not_slow_pass` (подпроцесс `pytest` по шести файлам с `-m "not slow"`). Причина в падающих тестах существующего вложенного набора, не в содержимом Q07. На чистом снимке ad38ea0 тот же тест проходит (см. ниже).
- Вердикт тестера: **SOME_FAIL** (INV-4 регрессия в рабочем дереве). Все остальные инварианты PASS, детекторы срабатывают.

## По инвариантам

Файлы: `/root/Hypothesis-Testing-Course/tests/test_Q07.py`, `/root/Hypothesis-Testing-Course/tests/README.md` (строка в «Что уже есть»). Оба не закоммичены.

### INV-1: строка «Взглядов мало» только с GST; одна строка-сноска с Бонферрони и мощностью
- Тесты: `test_inv_1_table_row_gst_only_on_rev` (а, б), `test_inv_1_footnote_one_bonferroni_with_terms_on_rev` (в), `test_inv_1_markdown_bonferroni_and_gst_lines_mention_power_on_rev` (г), `test_inv_1_detector_power_on_base`
- Статус: PASS (все 4)
- Ключевой фрагмент:
```python
rows = [ln for ln in src.splitlines() if ln.startswith("| Взглядов мало")]
if rows != [ROW_NEW_NOLF]:
    errs.append(f"строки «| Взглядов мало» = {rows!r}, ожидалась одна {ROW_NEW_NOLF!r}")
```
- Лог:
```
test_inv_1_table_row_gst_only_on_rev PASSED
test_inv_1_footnote_one_bonferroni_with_terms_on_rev PASSED
test_inv_1_markdown_bonferroni_and_gst_lines_mention_power_on_rev PASSED
test_inv_1_detector_power_on_base PASSED
```

### INV-2: 0.578 и 0.777 совпадают по значению с 09 (|Δ| < 5e-4)
- Тесты: `test_inv_2_footnote_numbers_match_lecture09_on_rev`, `test_inv_2_lecture09_table_values_read_as_expected_on_rev` (сверх спеки, опора сверки), `test_inv_2_detector_power_on_base`, `test_inv_2_detector_substituted_0587_fails_on_rev`
- Статус: PASS (все 4)
- Ячейка 09 без id найдена по подстроке `looks_share = np.arange(1, 11) / 10` (единственная), значения взяты из первого блока text/plain с «Доля значимых» (до «Размер, %»): Бонферрони 0.578, GST, O'Brien-Fleming 0.777.
- Ключевой фрагмент:
```python
a, b = nums  # сноска: 0.578 (Бонферрони), 0.777 (GST)
if abs(a - values[BONF_LABEL]) >= TOL: errs.append(...)
if abs(b - values[GST_LABEL]) >= TOL: errs.append(...)
```
- Лог:
```
test_inv_2_footnote_numbers_match_lecture09_on_rev PASSED
test_inv_2_lecture09_table_values_read_as_expected_on_rev PASSED
test_inv_2_detector_power_on_base PASSED
test_inv_2_detector_substituted_0587_fails_on_rev PASSED
```

### INV-3: остальные ячейки П4 и метаданные равны BASE; обратная замена R1/R2 даёт BASE
- Тесты: `test_inv_3_ids_and_other_cells_and_metadata_equal_base_on_rev`, `test_inv_3_cell087_reverse_substitution_gives_base_on_rev`, `test_inv_3_old_lines_unique_in_base_and_bytes_format_on_rev`, `test_inv_3_detector_structure_flags_base_and_mutants`
- Статус: PASS (все 4)
- Ключевой фрагмент (обратная замена):
```python
lst[idx[0]] = ROW_OLD          # ROW_NEW -> ROW_OLD
del lst[i:i + 2]               # сноска FOOT и следующий за ней "\n"
```
- Лог:
```
test_inv_3_ids_and_other_cells_and_metadata_equal_base_on_rev PASSED
test_inv_3_cell087_reverse_substitution_gives_base_on_rev PASSED
test_inv_3_old_lines_unique_in_base_and_bytes_format_on_rev PASSED
test_inv_3_detector_structure_flags_base_and_mutants PASSED
```

### INV-4: регрессия, сайт, белый список
- Тесты: `test_inv_4_regression_files_not_slow_pass` (FAIL на рабочем дереве, PASS на чистом снимке), `test_inv_4_build_site_exit_zero` (PASS), `test_inv_4_commit_files_within_whitelist` (PASS), `test_inv_4_detector_whitelist_flags_foreign_files` (PASS)
- Ключевой лог регрессии на рабочем дереве:
```
AssertionError: регрессия код 1
...
11 failed, 2163 passed, 3 skipped, 47 deselected in 684.74s
FAILED tests/test_B01.py::test_inv_9_site_pages_count - AssertionError: 5 != 22
FAILED tests/test_B17site.py::test_inv_3_relative_links_resolve[...] (5 шт.)
FAILED tests/test_B18.py::test_inv_5_e_detectors_b01_b03_b04_pass_on_worktree
FAILED tests/test_Q02.py::test_inv_6_build_site_exit_zero ...
FAILED tests/test_Q06.py::test_inv_6_build_site_exit_zero ...
1 failed, 226 passed in 737.61s  (tests/test_B12bank.py::test_inv_6_nested_not_slow_suite_without_this_file_exit_0)
```
- Ошибки в падениях вложенного набора: `OSError: [Errno 39] Directory not empty: 'course-1'` при `build_site.py` и `2 != 22`, `12 != 22`, `5 != 22` по страницам. Набор падающих тестов меняется от прогона к прогону. Каждый из трёх тестов, упавших в первом вложенном прогоне, отдельно проходит.
- Чистый снимок (клон на ad38ea0 с моими тестами): после подключения `.venv-tests` к клону `tests/test_B07a.py` и `test_inv_4_regression_files_not_slow_pass` дают `35 passed, 2 deselected` (лог ниже).
- Причина, наиболее вероятная, но не доказанная: в рабочем дереве общий `site_build/`, и другой агент в это же время работал в том же репозитории (коммит Q09 `a1eb61e` появился в 02:07:52, во время полного прогона).

### INV-5: ADR 0025 содержит обязательные термины
- Тесты: `test_inv_5_adr_has_required_terms_on_rev`, `test_inv_5_detector_adr_without_hybrid_is_flagged`
- Статус: PASS (оба)
- Замечание: в ADR написано «D1. Гибрид» с заглавной буквы. Проверка сделана без учёта регистра (`adr.lower()`). Это не ослабление: слово то же.
- Лог:
```
test_inv_5_adr_has_required_terms_on_rev PASSED
test_inv_5_detector_adr_without_hybrid_is_flagged PASSED
```

### Q-INV-A, Q-INV-D (и Q-INV-B через INV-4)
- Тесты: `test_qinv_a_no_readme_hours_passports_touched`, `test_qinv_a_detector_readme_of_lesson_is_flagged`, `test_qinv_d_only_p4_notebook_changed`, `test_qinv_d_detector_foreign_notebook_is_flagged`
- Статус: PASS (все 4)

### Сверх спеки (информационно)
- `test_info_beyond_spec_hints`: PASS с предупреждениями. Кодер в отчёте написал, что в 17 «Бонферрони» не упоминается. Это неверно: в `17/lecture.ipynb` есть `cell-035`, `cell-048` (код) и `cell-049` (текст о поправках). Регламента «GST или Бонферрони» там нет, поэтому инвариант Q07 не нарушен. Упоминания есть и в 04, 08, 15, 16, `bank/02`.

## Детектор на Q07_REV=201ffff^ (состояние до задачи)
Лог: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q07/run_detector_rev_parent2.log`
```
FAILED test_inv_1_table_row_gst_only_on_rev
  AssertionError: строка таблицы с «Бонферрони»: '| Взглядов мало, ... **GST** или Бонферрони |'
FAILED test_inv_1_footnote_one_bonferroni_with_terms_on_rev
FAILED test_inv_1_markdown_bonferroni_and_gst_lines_mention_power_on_rev
FAILED test_inv_2_footnote_numbers_match_lecture09_on_rev
FAILED test_inv_3_cell087_reverse_substitution_gives_base_on_rev   (ROW_NEW встречается 0 раз)
FAILED test_inv_5_adr_has_required_terms_on_rev                   (ADR нет на 201ffff^)
6 failed, 16 passed
PASSED: все детекторы (inv_1/2/3/5 detector_*), подмена 0.587 падает
```

## Полный прогон набора (`tests/ -q -m "not slow"`)
- Рабочее дерево: `66 failed, 2183 passed, 2 skipped, 48 deselected`. Прогон шёл с 01:26 до 02:14, коммит `a1eb61e` (Q09) появился в 02:07:52. Результат не является снимком одного состояния, поэтому не принимается. В падениях: `test_B30`, `test_B17site`, `test_B17a/b/c`, `test_B02`, `test_B03`, `test_B12bank` (вложенный), `test_Q07` (регрессия). `test_Q06` в падениях нет.
- Чистый снимок ad38ea0 (клон, наши файлы): `4 failed, 2245 passed, 2 skipped`. Два падения `test_B07a` связаны с отсутствием `.venv-tests` в клоне. Из-за них упали `test_B12bank` и регрессия Q07. После подключения venv эти тесты проходят. `test_Q06` в падениях нет.

## Непокрытые или оговорённые пункты
- Цепочка B12bank → nested-набор → Q07 могла зациклиться (`test_B12bank` INV-6 запускает набор `tests/`, в который входит `test_Q07`). Добавлен защитный флаг `Q07_NESTED=1`, дочерний прогон получает его, и регрессия в нём пропускается. Рекурсия после этого не возникает.
- Ячейки лекции 09 без id: `gen039` найден по подстроке, а не по id.
- Ошибки моих тестов, найденные и исправлены при первом прогоне: разбор таблицы (выбрал не тот text/plain), регистр «гибрид», детекторы, которые читали REV вместо коммита задачи. Все исправлено в `tests/test_Q07.py`; это мои тесты, не тесты кодера.
- Отчёт `reports/tester-Q07.md` не записан: системное правило запрещает писать отчёты файлами, отчёт возвращён текстом.
- Коммитов не делалось. Состояние git: `?? tests/test_Q07.py`, ` M tests/README.md`. Модификация `specs/Q09.md` принадлежит другому агенту, не мне.

## Логи (полные)
- Файл Q07 на рабочем дереве: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q07/final_own.log`
- Детектор на 201ffff^: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q07/run_detector_rev_parent2.log`
- Полный набор на рабочем дереве: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q07/full_notslow.log`
- Полный набор на чистом снимке: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q07/clean_full_notslow.log`
- Повтор B07a и регрессии на чистом снимке: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q07/clean_rerun_b07a_q07reg.log`
