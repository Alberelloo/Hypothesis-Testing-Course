# Тест-отчёт B17c

> Отчёт перенесён форманом из финального сообщения тестера.

Тесты: `/root/Hypothesis-Testing-Course/tests/test_B17c.py` (новый, 49 тестов: 45 быстрых, 4 slow). Строка о файле добавлена в `/root/Hypothesis-Testing-Course/tests/README.md`. Коммитов не делалось, курс и спека не менялись. `git worktree list` показывает только основной worktree. Прогоны: BASE = f33b847, REV = adf4b24.

## Сводка
- Инвариантов в спеке: 7 (INV-1…INV-7)
- Покрыто тестами: 7 из 7
- Прошло / упало (финальный прогон): 49 / 0 (45 быстрых + 4 slow)
- Вердикт тестера: ALL_PASS с оговорками. Оговорки: INV-4 проверен с исключениями, которые предписывает сама спека (см. ниже), и два факта расхождения с буквой R-пунктов (id ячейки 17, формулировка «Руководство»).

## Прогоны (последовательно)
1. `pytest tests/ -q -m "not slow"`: **1783 passed, 2 skipped, 32 deselected** (553.85 s). Лог: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/full-notslow.log`
2. `pytest tests/test_B17c.py -q -m slow`: **4 passed, 45 deselected** (636 s). Хвост лога:
```
tests/test_B17c.py::test_inv_6_slow_rev_mkdocs_build_exit_0 PASSED
tests/test_B17c.py::test_inv_6_slow_rev_zero_broken_internal_links PASSED
tests/test_B17c.py::test_inv_6_slow_l05_to_l17_and_l17_to_playbook_resolve PASSED
tests/test_B17c.py::test_inv_6_slow_full_not_slow_suite_green_without_this_file ... 
1738 passed, 2 skipped, 28 deselected in 561.29s (0:09:21)
PASSED
================= 4 passed, 45 deselected in 636.43s (0:10:36) =================
```
Полный лог: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/slow-b17c.log`

Прогон быстрой части файла (45 тестов) выполнен до последней правки, которая только добавляет печать факта в INV-5. Итоговый файл прогонялся в slow-части, в которой быстрые тесты не запускались; перед отчётом быстрая часть не перепрогонялась.

## Детектирующая сила: B17C_REV=adf4b24^
Запуск `-k "inv_1 or inv_2 or inv_3 or inv_4 or inv_5 or inv_7"` без INV-6, чтобы не пересобирать `site_build` параллельно. Итог: **35 failed, 6 passed**. Лог: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/detect-base.log`
- Проходят на BASE (ожидаемо, так как сравнивают BASE с BASE или не зависят от REV): `inv_1_unchanged_cells_are_json_equal…`, `inv_1_notebook_metadata…`, `inv_5_cells_0_to_72…`, `inv_7_task_files…`, `inv_7_forbidden…`, `inv_4_detectors_fire_on_synthetic…`.
- Падают: все остальные, включая `inv_1_ids…`, `inv_1_last_cell…`, `inv_1_intro…`, `inv_1_head…`, все U1…U12, `inv_5_17_has_74…`, `inv_5_readme17…`, `inv_7_adr…`.

## По инвариантам

### INV-1 (структура 05): PASS
Тесты: `test_inv_1_ids_are_base_minus_removed_plus_link_in_order`, `…last_cell_is_markdown_link…`, `…unchanged_cells_are_json_equal…`, `…intro_cell_equals_first_paragraph…`, `…head_cell_differs…plan_item_4`, `…notebook_metadata_and_format…`.
Лог, ключевые строки: `6 тестов из группы INV-1 — PASSED`. Падение на BASE: `test_inv_1_ids…`, `…last_cell…`, `…intro…`, `…head…` (FAILED).

### INV-2 (контент 05 и README 05): PASS
Тесты: `test_inv_2_no_culture_word_in_markdown_cells_of_05`, `test_inv_2_link_cell_points_to_d3_folder_17_then_positive_marker_and_file`, `test_inv_2_readme05_has_no_culture_four_goals_no_836056_line3_unchanged`. Все PASSED.

### INV-3 (плейбук): PASS
Тесты: `test_inv_3_file_exists_h1_and_h2_list_equal_r2`, `test_inv_3_u_items_found_in_their_section[U1…U12]` (12 параметров, все PASSED), `…calendar_table_at_least_5_rows_and_header`, `…team_agreements_table_exactly_4_rows`, `…source_habr_836056…`, `…d3_links_point_to_existing_folders…`, `…relative_links_resolve…`. Все PASSED.

### INV-4 (статистика и детекторы): PASS с исключениями
Тесты: `test_inv_4_no_numbers_outside_d3_urls_and_mandated_heading`, `test_inv_4_no_fivetoten_outside_mandated_heading`, `test_inv_4_no_code_in_backticks_except_r14_file_name`, `test_inv_4_no_plain_lesson_number_references_or_pair_02_05`, `test_inv_4_detectors_b04_b01_b03_on_new_texts`, `test_inv_4_detectors_fire_on_synthetic_violations`, `test_inv_4_no_banned_phrases_in_new_texts`, `test_inv_4_fact_literal_readings_of_backticks_and_5_10_counted` (факт, без assert). Все PASSED.

Исключения, которые тест допускает, потому что их предписывает сама спека:
- Бэктики: `playbook/process-infrastructure.md` в `b17c-link` (R1.4 требует бэктики для имени файла). По буквальному чтению INV-4 это 1 нарушение.
- «5–10»: заголовок `## Если тестов 5–10 в квартал` (R2.6). По буквальному чтению это 1 нарушение.
- «занятия 17» без ссылки: фраза в строке «Обзор» README 05 (R1.5 цитирует её буквально). По буквальному чтению это 1 нарушение.
- Спека R2.6 сама пишет имена функций в бэктиках (`compare_groups`, `cuped`), а INV-4 их запрещает. Coder выбрал INV-4, в плейбуке имена без бэктиков.

Детекторы B04 (R1, RA+RB), B01 (INV-1b) и B03 (ссылки вперёд из 05 без «позже в курсе») срабатывают на синтетике и не срабатывают на новых текстах.

### INV-5 (лекция 17, README 17): PASS с фактом
Тесты: `test_inv_5_cells_0_to_72_json_equal_base`, `test_inv_5_17_has_74_cells_last_is_b17c_infra…`, `test_inv_5_readme17_diff_only_line6_insertion_of_three_items`. Все PASSED.
Факт: id `b17c-infra` лежит на верхнем уровне ячейки, а R3.1 пишет `metadata.id`. Так же устроены `b17b-*` в этом ноутбуке (nbformat 4.5). INV-5 местоположение id не задаёт, поэтому тест не падает.

### INV-6 (сайт, R4): PASS
Быстрые: `test_inv_6_build_site_exit_0`, `test_inv_6_playbook_page_and_nav_line_exist`, `test_inv_6_r4_b04_inv3_passes_on_repo_and_fails_on_template_without_non_inferiority` (контроль проходит, синтетика «шаблон без non-inferiority» даёт AssertionError), `test_inv_6_r4_b17b_inv5_passes_on_site_and_fails_when_nav_one_less` (контроль проходит, синтетика «nav на 1 меньше» даёт AssertionError). Все PASSED.
Slow: `test_inv_6_slow_rev_mkdocs_build_exit_0` (PASSED), `test_inv_6_slow_rev_zero_broken_internal_links` (PASSED, 0 битых href), `test_inv_6_slow_l05_to_l17_and_l17_to_playbook_resolve` (PASSED), `test_inv_6_slow_full_not_slow_suite_green_without_this_file` (PASSED, 1738 passed, 2 skipped, 28 deselected).

### INV-7 (границы): PASS
Тесты: `test_inv_7_task_files_within_allowed_list`, `test_inv_7_forbidden_files_equal_base_and_not_in_task_files`, `test_inv_7_adr_0015_addendum_describes_file_pointer_and_r4`. Все PASSED.

## Непокрытые инварианты
Нет. Машинно проверяется всё, что перечислено в INV-1…INV-7.

## Факты расхождений спеки и отчёта кодера (без анализа)
1. Бэктики в `b17c-link` (R1.4) и бэктики в INV-4 — конфликт, см. INV-4.
2. «5–10» в заголовке плейбука (R2.6) и INV-4 — конфликт.
3. «занятия 17» в README 05 (R1.5) и INV-4 — конфликт.
4. Строка «Руководство» в таблице договорённостей: по R2.5 текст `незначимый и «серый» результат — нормальный исход`, в файле `Результат без значимого эффекта, в том числе «серый», — нормальный исход теста, его записывают в каталог`. U12 (`каталог`, `нормальн`) тестом выполняется. Довод кодера о детекторе RA не проверялся запуском. По регэкспам test_B04 литеральная формулировка содержит RA, но не RB, поэтому R2 по ней не сработал бы.
5. id `b17c-infra` на верхнем уровне ячейки, R3.1 пишет `metadata.id` (см. INV-5).
6. Мои правки тестов в ходе работы (не спеки): детектор INV-4 по ссылкам вперёд переведён на `find_forward_candidates` из test_B03 (собственная упрощённая версия давала ложное срабатывание на `[17](url)`), а для README 17 проверяется вставка R3.2, а не вся переписанная строка 6 (иначе попадали старые «5–10» и «`playbook/`»).