# Тест-отчёт B17b

> Отчёт перенесён форманом из финального сообщения тестера.

## Сводка
- Инвариантов в спеке: 6 (INV-1…INV-6)
- Покрыто тестами: 6 из 6, всего 45 тестов в `tests/test_B17b.py` (ни один не помечен slow)
- На HEAD 403bf57: прошло 45 / упало 0
- Полный прогон `pytest tests/ -q -m "not slow"` (последовательно): 1731 passed, 2 skipped, 28 deselected, 544 с. Оба skip — существующие пути в `tests/test_B01.py:237` и `:331` («файл вне папки занятия», «семинар без путей к данным»), к B17b не относятся.
- Детектирующая сила, `B17B_REV=403bf57^`: 28 failed, 17 passed
- Самопроверка детекторов: PASS; дополнительно семь подброшенных нарушений (см. раздел «Детектирующая сила»)
- Вердикт тестера: **ALL_PASS** на HEAD (с оговорками из раздела «Замечания»)

Коммиты не делались, файлы курса и спека не менялись. Изменены два файла:
- `/root/Hypothesis-Testing-Course/tests/test_B17b.py` (новый, полный код там; в отчёт вынесены хвосты логов)
- `/root/Hypothesis-Testing-Course/tests/README.md` (+1 строка о `test_B17b.py`, остальное без изменений)

Полные логи: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/full_not_slow.log`, `…/scratchpad/detect_pre.log`, `…/scratchpad/detect_pre_line.log`.

## По инвариантам

### INV-1: структура плейбука по R1/R2 (структурный)
- Тесты: `test_inv_1_srm_runbook_structure`, `test_inv_1_srm_steps_six_keys_in_order_with_d3`, `test_inv_1_srm_decision_table`, `test_inv_1_srm_small_team_keys`, `test_inv_1_gray_protocol_structure`, `test_inv_1_gray_not_do_list_with_d3`, `test_inv_1_gray_small_team_keys`
- Статус: PASS (7/7)
- Лог (фрагмент `pytest -v`):
```
tests/test_B17b.py::test_inv_1_srm_runbook_structure PASSED
tests/test_B17b.py::test_inv_1_srm_steps_six_keys_in_order_with_d3 PASSED
tests/test_B17b.py::test_inv_1_srm_decision_table PASSED
tests/test_B17b.py::test_inv_1_srm_small_team_keys PASSED
tests/test_B17b.py::test_inv_1_gray_protocol_structure PASSED
tests/test_B17b.py::test_inv_1_gray_not_do_list_with_d3 PASSED
tests/test_B17b.py::test_inv_1_gray_small_team_keys PASSED
```

### INV-2: статистические опоры и D3-ссылки (контентный)
- Тесты: `test_inv_2_d3_links_exist_and_lesson_numbers_allowed`, `test_inv_2_relative_links_resolve_in_rev` (дополнительно), `test_inv_2_srm_when_to_check_refs_and_microsoft`, `test_inv_2_srm_check_terms`, `test_inv_2_srm_step_content`, `test_inv_2_srm_table_not_found_row`, `test_inv_2_gray_defence_and_mde_rows`, `test_inv_2_gray_links_to_srm_runbook`
- Статус: PASS (8/8)
- Лог:
```
tests/test_B17b.py::test_inv_2_d3_links_exist_and_lesson_numbers_allowed PASSED
tests/test_B17b.py::test_inv_2_relative_links_resolve_in_rev PASSED
tests/test_B17b.py::test_inv_2_srm_when_to_check_refs_and_microsoft PASSED
tests/test_B17b.py::test_inv_2_srm_check_terms PASSED
tests/test_B17b.py::test_inv_2_srm_step_content PASSED
tests/test_B17b.py::test_inv_2_srm_table_not_found_row PASSED
tests/test_B17b.py::test_inv_2_gray_defence_and_mde_rows PASSED
tests/test_B17b.py::test_inv_2_gray_links_to_srm_runbook PASSED
```

### INV-3: лекция 17 — ячейки 0…69 и три новые ячейки (структурный)
- Тесты: `test_inv_3_cells_0_69_and_metadata_equal_base`, `test_inv_3_cells_0_69_equal_parent_per_commit[403bf57]`, `test_inv_3_new_cells_count_types_ids`, `test_inv_3_srm_cell_steps_and_small_team`, `test_inv_3_gray_cell_table_and_small_team`, `test_inv_3_new_cells_links_and_forbidden`, `test_inv_3_b07c_green_on_head` (подпроцесс)
- Статус: PASS (7/7)
- Лог:
```
tests/test_B17b.py::test_inv_3_cells_0_69_and_metadata_equal_base PASSED
tests/test_B17b.py::test_inv_3_cells_0_69_equal_parent_per_commit[403bf57] PASSED
tests/test_B17b.py::test_inv_3_new_cells_count_types_ids PASSED
tests/test_B17b.py::test_inv_3_srm_cell_steps_and_small_team PASSED
tests/test_B17b.py::test_inv_3_gray_cell_table_and_small_team PASSED
tests/test_B17b.py::test_inv_3_new_cells_links_and_forbidden PASSED
tests/test_B17b.py::test_inv_3_b07c_green_on_head PASSED
```

### INV-4: детекторы, правило чисел, запрещённые подстроки (контентный)
- Тесты: `test_inv_4a_no_guardrail_detectors`, `test_inv_4b_no_old_numbering`, `test_inv_4c_no_forward_refs_without_marker`, `test_inv_4d_number_rule_leaves_no_digits`, `test_inv_4e_forbidden_substrings`, `test_inv_4_detectors_self_check`
- Статус: PASS (6/6)
- Лог:
```
tests/test_B17b.py::test_inv_4a_no_guardrail_detectors PASSED
tests/test_B17b.py::test_inv_4b_no_old_numbering PASSED
tests/test_B17b.py::test_inv_4c_no_forward_refs_without_marker PASSED
tests/test_B17b.py::test_inv_4d_number_rule_leaves_no_digits PASSED
tests/test_B17b.py::test_inv_4e_forbidden_substrings PASSED
tests/test_B17b.py::test_inv_4_detectors_self_check PASSED
```

### INV-5: публикация, сборка сайта, регрессии, diff R5 в test_B17site (исполняемость/сайт)
- Тесты: `test_inv_5_build_exit_zero_and_pages_exist` (фикстура `site_build` запускает `site/build_site.py`, код 0), `test_inv_5_nav_playbook_lines` (4 строки nav с `-playbook/`), `test_inv_5_regression_suites_green[B17site|B30|B17a|B01|B04|B03]` (подпроцессы, последовательно; B17site и B30 с `-m "not slow"`), `test_inv_5_test_b17site_diff_only_read_swaps`
- Статус: PASS (10/10)
- Проверка R5: в диффе `tests/test_B17site.py` 6 удалённых строк, каждая заменена на `_read(ROOT / …)`. Затронуты ровно пять функций R5 и строка docstring «источники корпуса — рабочее дерево (B17b)». Строк с `assert` в диффе нет.
- Лог:
```
tests/test_B17b.py::test_inv_5_build_exit_zero_and_pages_exist PASSED
tests/test_B17b.py::test_inv_5_nav_playbook_lines PASSED
tests/test_B17b.py::test_inv_5_regression_suites_green[B17site] PASSED
tests/test_B17b.py::test_inv_5_regression_suites_green[B30] PASSED
tests/test_B17b.py::test_inv_5_regression_suites_green[B17a] PASSED
tests/test_B17b.py::test_inv_5_regression_suites_green[B01] PASSED
tests/test_B17b.py::test_inv_5_regression_suites_green[B04] PASSED
tests/test_B17b.py::test_inv_5_regression_suites_green[B03] PASSED
tests/test_B17b.py::test_inv_5_test_b17site_diff_only_read_swaps PASSED
```

### INV-6: границы коммитов (структурный)
- Тесты: `test_inv_6_task_files_within_allowed_list`, `test_inv_6_playbook_only_new_files`, `test_inv_6_canon_course_docs_and_build_untouched[hours_canon|PLAN|README_C1|build_site]`, `test_inv_6_readme17_one_goal_line_and_passport`, `test_inv_6_adr_terms`
- Статус: PASS (8/8)
- Лог:
```
tests/test_B17b.py::test_inv_6_task_files_within_allowed_list PASSED
tests/test_B17b.py::test_inv_6_playbook_only_new_files PASSED
tests/test_B17b.py::test_inv_6_canon_course_docs_and_build_untouched[hours_canon] PASSED
tests/test_B17b.py::test_inv_6_canon_course_docs_and_build_untouched[PLAN] PASSED
tests/test_B17b.py::test_inv_6_canon_course_docs_and_build_untouched[README_C1] PASSED
tests/test_B17b.py::test_inv_6_canon_course_docs_and_build_untouched[build_site] PASSED
tests/test_B17b.py::test_inv_6_readme17_one_goal_line_and_passport PASSED
tests/test_B17b.py::test_inv_6_adr_terms PASSED
```

Итог прогона файла: `45 passed in 101.66s`.

## Детектирующая сила (B17B_REV=403bf57^)
Итог: `28 failed, 17 passed`, 103 с.

Упавшие (28), по инвариантам:
- INV-1: все 7 тестов. Причина: `srm-runbook.md` и `gray-result-protocol.md` отсутствуют на ревизии `403bf57^`.
- INV-2: все 8 тестов. Та же причина; для связанных с пунктами плейбука — ошибки отсутствия файла.
- INV-3: 4 из 7 (`new_cells_count_types_ids`: «новых ячеек: 0»; `srm_cell_steps_and_small_team`: IndexError; `gray_cell_table_and_small_team`: IndexError; `new_cells_links_and_forbidden`: KeyError 'b17b-intro').
- INV-4: 5 из 6 (4a–4e; причина — отсутствие файлов плейбука на REV). `detectors_self_check` прошёл, как и должен.
- INV-5: `test_inv_5_test_b17site_diff_only_read_swaps` («в диффе нет удалённых строк»).
- INV-6: `playbook_only_new_files` («изменения в PB: []» вместо двух добавлений), `readme17_one_goal_line_and_passport` («numstat README 17: []»), `adr_terms` («в ADR нет: srm-runbook, gray-result-protocol»).

Прошли (17) — по конструкции не зависят от REV: `cells_0_69_and_metadata_equal_base` и `cells_0_69_equal_parent_per_commit` (на `403bf57^` REV = BASE, сравнение тривиально), `b07c_green_on_head`, `detectors_self_check`, 2 теста сборки и nav (рабочее дерево), 6 регрессий (рабочее дерево), 4 canon-теста (BASE = REV), `task_files_within_allowed_list`.

Самопроверка детекторов на подброшенных нарушениях (отдельный прогон, ad hoc):
- «вреда нет» → RB срабатывает
- «значимо не ухудшился» → R1 и RB срабатывают
- «порог 0.001» → правило чисел срабатывает, найдено `0.001` в запрещённых подстроках
- «1.05» → OLD_RE срабатывает
- «занятие П7 ниже» без маркера → ссылка вперёд найдена
- «B22» → запрещённая подстрока найдена и правило чисел срабатывает
- «95%» → запрещённая подстрока найдена

## Непокрытые инварианты
Нет. Все шесть INV покрыты тестами.

## Замечания (факты, без анализа)
- Тесты INV-5 с регрессиями — сквозные подпроцессы. Они зелёные, но сами по себе инвариант не доказывают. Файл `test_B17b.py` целиком занимает 101 с, почти всё в INV-5 и в `test_B07c`.
- Детекторы подтверждены подброшенными нарушениями. Мутационного теста на git-ревизии (правка содержимого файла плейбука в отдельной ревизии) не делалось; падения на `403bf57^` в основном вызваны отсутствием файлов, а не содержимым.
- Сверх спеки добавлены проверки: относительные ссылки внутри новых текстов существуют (INV-2), D3-номера занятий входят в {01…17, П1…П4} (INV-2), точное размещение ссылок по ячейкам из R3 (INV-3), `numstat` README 17 = `1/0` и точный текст R4 (INV-6), только добавления в `PB/` (INV-6).
- Тест INV-5 запускает `python site/build_site.py` и перезаписывает `site_build/` (каталог в `.gitignore`).
- Файл `reports/tester-B17b.md` не создавался: системная инструкция запрещает отчёты `.md`, и отчёт передан текстом по запросу.
- Коммитов не делал.