> Отчёт перенесён форманом из ответа субагента-тестера (субагент отказался писать `.md`).

# Тест-отчёт B29

## Сводка
- Инвариантов в спеке: 7 (INV-1…INV-7)
- Покрыто тестами: 7 (187 тестов в `tests/test_B29.py`)
- Прошло / упало: 186 / 1
- Вердикт тестера: SOME_FAIL

Тесты читают состояние на HEAD (e4f0be4). Что изменила задача, проверяется по коммитам с темой «B29:» относительно родителя (единственный такой коммит e4f0be4, родитель 07fc528). Код каждого теста лежит в файле, указанном выше; здесь он не дублируется.

## По инвариантам

| INV | Тесты (`tests/test_B29.py::`) | Кол-во | Итог |
|---|---|---|---|
| INV-1 канон единственен | `test_inv_1_corpus_is_22_folders_equal_canon`, `test_inv_1_pairs_in_1_or_2_and_hours_formula[N]`, `test_inv_1_two_pair_set_is_exactly_criterion_a_and_b`, `test_inv_1_passport_single_entry_equals_canon[N]`, `test_inv_1_spec_canon_table_equals_module`, `test_inv_1_canon_literals_identical_to_spec_text`, `test_inv_1_canon_is_single_source_no_stale_totals_in_tests` | 49 | PASS |
| INV-2 одно значение в копиях | `test_inv_2_course_readme_column_equals_canon[N]`, `test_inv_2_plan_kurs1_row_equals_canon[N]`, `test_inv_2_plan_planned_rows_p5_p6_are_1_5`, `test_inv_2_notebook_first_markdown_cell_equals_canon[П1,П2,П3,П4,П7]`, `test_inv_2_all_copies_same_value[N]` | 72 | PASS |
| INV-3 итоги = суммы = литералы | `test_inv_3_objem_single_line_exact`, `test_inv_3_objem_pairs_equal_sums_of_canon`, `test_inv_3_norm_line_exact_and_next_to_objem`, `test_inv_3_plan_rule_line_is_line_6`, `test_inv_3_plan_itog_kurs1_literals_equal_sums_of_tables`, `test_inv_3_plan_itog_course2_unchanged_vs_parent` | 6 | PASS |
| INV-4 ADR 0007 / 0009 | `test_inv_4_adr7_status_mentions_revision`, `test_inv_4_adr7_revision_section_terms`, `test_inv_4_adr7_revision_table_24_rows_equal_canon`, `test_inv_4_adr7_revision_totals_lines`, `test_inv_4_adr7_old_terms_kept_for_b08_inv5`, `test_inv_4_adr9_status_and_sections` | 6 | PASS |
| INV-5 тесты сменили ожидания без ослабления | `test_inv_5_imports_hours_canon[файл]` (4), `test_inv_5_no_stale_hour_literals_outside_comments_docstrings[файл]` (4), `test_inv_5_no_skip_xfail_added_in_b29_commits[файл]` (5), `test_inv_5_skip_xfail_count_not_increased[файл]` (5), `test_inv_5_collected_tests_not_fewer_than_parent[файл]` (5), `test_inv_5_b08_inv1_collects_21_params_and_reads_revision` | 24 | PASS |
| INV-6 бэклог | `test_inv_6_header_rule_present`, `test_inv_6_l_tasks_not_done_marked_exactly`, `test_inv_6_b29_in_p1_before_b10` | 3 | PASS |
| INV-7 исполняемость и границы | `test_inv_7_site_build_exit_zero` (PASS), `test_inv_7_b29_commits_touch_only_allowed_files` (FAIL), `test_inv_7_seminar_notebook_diff_is_one_line[П3,П4]` (PASS), `test_inv_7_course_readme_changes_only_passport_line[N]` (22, PASS), `test_inv_7_lectures_and_course2_untouched` (PASS) | 27 | 26 PASS, 1 FAIL |

### Причина FAIL INV-7
`test_inv_7_b29_commits_touch_only_allowed_files` сравнивает файлы коммитов B29 со списком «Можно менять» из спеки. Вне списка два файла:
```
файлы коммитов B29 вне «Можно менять»: ['reports/coder-B29.md', 'specs/B29.md']
```
Оба — артефакты пайплайна (спека архитектора и отчёт кодера), в списке спеки их нет. Буквальный INV-7 не выполнен. Засчитывать ли эти файлы, решает ревьюер; тест я не смягчал.

### INV-5: счётчик тестов (факт)
Собрано тестов через `pytest --collect-only` на `git archive` родителя 07fc528 и на HEAD:

| Файл | Родитель | HEAD | Пропавших node-id |
|---|---|---|---|
| test_B02.py | 94 | 94 | 0 |
| test_B05.py | 19 | 19 | 0 |
| test_B07a.py | 36 | 36 | 0 |
| test_B07c.py | 11 | 11 | 0 |
| test_B08.py | 84 | 84 | 0 |

Новых skip/xfail в диффе коммитов B29 нет. В `test_B08.py::test_inv_1_hours_recomputed_from_audit_rule` 21 параметр, ревизия `e31f672` существует.

## Пункт 2: отклонение кодера в test_B08 INV-6c (только факты)

Часы П3 и П4 (ноутбук, первая ячейка, и README). Получены скриптом `git show <rev>:<path>` по всем папкам П3 и П4:

| Ревизия | П3 (ноутбук / README) | П4 (ноутбук / README) |
|---|---|---|
| 14de535 (BASE в test_B08) | 3 / 3 | 2.5 / 2.5 |
| 07fc528 (родитель B29) | 5.5 / 5.5 | 4.5 / 4.5 |
| e4f0be4 (HEAD) | 3 / 3 | 3 / 3 |

Канон (`hours_canon`): П3 = 3, П4 = 3.

Факты о условии:
1. Исходная проверка: `len(diff) == 1` безусловно, только для параметров `["П3", "П4"]`.
2. Новая проверка: `expected = 0 if base_hours == HOURS[num] else 1`, где `base_hours` — часы на BASE 14de535. Для П3 это 0 (3 = 3), для П4 это 1 (2.5 ≠ 3). Если ожидание 0, дополнительно требуется `old == new` (весь ноутбук совпадает с BASE).
3. Для П4 новое условие совпадает с исходным (1 элемент). Для П3 результат другой: исходное ожидание 1 элемент, новое 0 элементов.
4. Для «всех других занятий»: проверка применяется только к П3 и П4, для других занятий её нет. Поэтому утверждение «эквивалентно для всех других занятий» неприменимо: условие не вычисляется ни для одного другого занятия. Для гипотетического занятия с часами BASE ≠ канон новое условие совпадало бы с исходным; при BASE = канон — отличается.
5. Фактический дифф B29 относительно родителя: П3 5.5 → 3 (одна строка), П4 4.5 → 3 (одна строка). Подтверждено `test_inv_7_seminar_notebook_diff_is_one_line`.
6. `test_inv_6c` на HEAD: 2 passed (П3, П4).

## Непокрытое и замечания
- `tests/test_B10a.py` (строки 457–461) и `tests/test_B10b.py` (472–491) содержат устаревшие итоги (47.25, 66.25, 46 ч, 65 ч). Спека B29 закрепляет их на своих TIP и запрещает трогать, поэтому INV-1 их исключает. В INV-5 они не входят.
- Два skip в `tests/test_B01.py` (строки 234, 328) существовали до B29; B29 `test_B01.py` не меняет.
- Ошибка в моём первом варианте парсера «Объём» (четвёртая строка парсилась дважды) устранена в тесте. Это ошибка теста, не курса.
- Спека B29 не содержит отдельной проверки «совпадения строки ВЫВОД» в бэклоге для B29 (статус B29 в бэклоге остаётся `spec`, как сказано в отчёте кодера).

## Хвост лога (`test_B29.py`, `-v`)
```
tests/test_B29.py::test_inv_7_site_build_exit_zero PASSED                [ 86%]
tests/test_B29.py::test_inv_7_b29_commits_touch_only_allowed_files FAILED [ 86%]
...
tests/test_B29.py:567: AssertionError
E       AssertionError: файлы коммитов B29 вне «Можно менять»: ['reports/coder-B29.md', 'specs/B29.md']
FAILED tests/test_B29.py::test_inv_7_b29_commits_touch_only_allowed_files
======================== 1 failed, 186 passed in 7.69s =========================
```

Хвост полного прогона `pytest tests/ -q -m "not slow"`:
```
FAILED tests/test_B29.py::test_inv_7_b29_commits_touch_only_allowed_files - A...
1 failed, 1110 passed, 2 skipped, 10 deselected in 110.27s (0:01:50)
```


## Круг 2
> Перенесено форманом из ответа субагента-тестера.

- Правка 1: `_allowed` в `tests/test_B29.py` дополнен учётными файлами DoD (`specs/B29.md`, `reports/(coder|tester|reviewer)-B29.md`); список «Можно менять» не расширен. `test_inv_7_b29_commits_touch_only_allowed_files`: PASS.
- Правка 2: `tests/test_B08.py` INV-6c возвращён к безусловной проверке `len(diff) == 1`, `new` из `git_show(B08_REV, rel)` (`e31f672`); ветка `base_hours/expected_diff/return` удалена. Число тестов в файле: 84. INV-6c: PASS для П3 и П4.
- `.venv-tests/bin/pytest tests/ -q -m "not slow"`: 1111 passed, 2 skipped (test_B01, до B29), 10 deselected, rc=0.
- `python3 site/build_site.py`: rc=0.
- `tests/test_B29.py`: 187 passed.
- Вердикт тестера: ALL_PASS.
