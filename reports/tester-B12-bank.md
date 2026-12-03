# Тест-отчёт B12-bank

> Отчёт перенесён форманом из финального сообщения тестера (тестер не пишет .md-отчёты).

## Сводка
- Инвариантов в спеке: 6 (INV-1…INV-6)
- Покрыто тестами: 6 из 6 (`tests/test_B12bank.py`, 75 тестов: 74 не-slow, из них 1 вложенный INV-6; 1 slow)
- Прошло / упало на HEAD `be7b243`: 75 / 0 (не-slow 74/0, slow 1/0)
- Полный корпус `.venv-tests/bin/pytest tests/ -q -m "not slow"`: 1864 passed, 2 skipped, 33 deselected, код 0 (19 мин 52 с)
- Детектирующая сила на `B12BANK_REV=be7b243^` (состояние до задачи): не-slow 22 FAILED / 5 passed; slow 1 FAILED
- Вердикт тестера: ALL_PASS по тестам. Содержательная правильность ответов и дистракторов тестами не проверяется (см. «Непокрытые инварианты»).

## Изменения в проекте
- Создан `/root/Hypothesis-Testing-Course/tests/test_B12bank.py`.
- В `/root/Hypothesis-Testing-Course/tests/README.md` добавлена строка о `test_B12bank.py` в «Что уже есть». Других правок нет.
- `git status`: `M tests/README.md`, `?? tests/test_B12bank.py`. Коммитов нет. `git worktree list`: только `/root/Hypothesis-Testing-Course  be7b243`. Курс, спека и сборщик не трогались.
- Лог-файлы прогонов лежат в `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/`: `b12_fast_v.log`, `b12_slow.log`, `b12_full_notslow_final.log`, `b12_rev_parent_fast.log`, `b12_rev_parent_slow.log`, `meta_probe.py`.

## Отступления кодера (проверка по заданию)
1. `tests/test_meta_structure.py` (`NON_LESSON_DIRS = {"bank"}`). Синтетика во временной копии: контрольная копия с текущим META-1 дала exit 0; копия с дополнительной папкой `1. Дизайн…/zzz-other/` дала exit 1, `assert not ['zzz-other']`. Значит, исключение только для `bank` и других папок META-1 не ослабляет. Временная копия удалена.
2. Белый список INV-6 дополнен `tests/test_meta_structure.py` и `reports/coder-B12-bank.md`. Остальное по спеке: `bank/*.md`, `site/build_site.py`, README курса, ADR 0017, `tests/test_B12bank.py`, `tests/README.md`, `docs/PROGRESS.md`, `IMPROVEMENT-BACKLOG.md`, `specs/B12-bank.md`.

## По инвариантам

### INV-1: Структура (структурный)
- Тесты: `test_inv_1_bank_entries_index_and_five_to_seven_sets`; `test_inv_1_set_h1_and_single_seminar_d3[×6]`; `test_inv_1_questions_numbered_from_1_and_3_to_5[×6]`; `test_inv_1_index_table_row_per_set_links_resolve`
- Статус: PASS (14 из 14)
- Лог (фрагмент `b12_fast_v.log`):
```
tests/test_B12bank.py::test_inv_1_bank_entries_index_and_five_to_seven_sets PASSED
tests/test_B12bank.py::test_inv_1_set_h1_and_single_seminar_d3[01-p1-inference.md] PASSED
... [02..06] PASSED
tests/test_B12bank.py::test_inv_1_questions_numbered_from_1_and_3_to_5[01-p1-inference.md] PASSED
... [02..06] PASSED
tests/test_B12bank.py::test_inv_1_index_table_row_per_set_links_resolve PASSED
```

### INV-2: Один правильный ответ (контентный)
- Тесты: `test_inv_2_options_once_in_order_and_one_details[×6]`; `test_inv_2_exactly_one_correct_answer_followed_by_conditions[×6]`; `test_inv_2_each_wrong_option_once_with_misconception_and_source[×6]`; `test_inv_2_each_letter_correct_at_least_3_times_of_21`
- Статус: PASS (19 из 19)
- Лог: все 19 строк `PASSED`. По банку: 21 вопрос, правильные буквы A=5, B=5, C=6, D=5 (по порогу ≥3). Строк «неверно» 63 (21 × 3).

### INV-3: Ссылки и порядок (структурный)
- Тесты: `test_inv_3_every_d3_url_points_to_existing_course1_folder`; `test_inv_3_relative_links_resolve_from_bank`; `test_inv_3_each_question_has_where_studied_with_d3[×6]`; `test_inv_3_referenced_lessons_precede_seminar_in_order[×6]`
- Статус: PASS (14 из 14)
- Лог: все строки `PASSED`. Найдено 53 D3-ссылки в банке. Порядок по наборам: П1 {01, 02}; П2 {02, 04, 08} и {02, 06, 07}; П4 {02, 07, 09, 10}; П3 {02, 03, 05, 12, П1, П2}; П7 {02, 04, 13, 16, 17}. Все стоят в `ORDER_FLAT` раньше своего семинара.

### INV-4: Детекторы и числа (контентный)
- Тесты: `test_inv_4_R1_and_RB_zero_over_bank`; `test_inv_4_OLD_RE_zero_over_bank`; `test_inv_4_forbidden_substrings_absent`; `test_inv_4_numbers_in_options_and_answers_appear_in_condition[×6]`; `test_inv_4_selfcheck_number_rule_catches_0_75`; `test_inv_4_selfcheck_RB_catches_bezopasno`
- Статус: PASS (11 из 11)
- Лог: все строки `PASSED`. R1 и RB по банку: 0 срабатываний. OLD_RE: 0. Нарушений числового правила: 0. Самопроверка: правило ловит `0.75` в разборе без опоры в условии, при опоре молчит; RB ловит «безопасна», R1 ловит «значимо не ухудшилась».

### INV-5: Публикация (структурный + slow)
- Тесты: `test_inv_5_build_site_exit_0_on_rev`; `test_inv_5_each_bank_file_published[×7]`; `test_inv_5_nav_lines_after_overview_index_first`; `test_inv_5_published_bank_has_no_tree_links_to_lesson_folders`; `test_inv_5_synthetic_no_bank_dir_build_passes_without_bank_lines`; `test_inv_5_mkdocs_build_and_zero_broken_hrefs` (slow)
- Статус: PASS (12 из 12)
- Лог (фрагмент `b12_fast_v.log`): все строки `PASSED`.
- Лог slow (`b12_slow.log`):
```
tests/test_B12bank.py::test_inv_5_mkdocs_build_and_zero_broken_hrefs HTML-страниц 44, из них банка 7, внутренних href 2383, разрешено 2383, битых 0
PASSED
1 passed, 74 deselected in 74.68s
```

### INV-6: Регрессия и границы (структурный)
- Тесты: `test_inv_6_nested_not_slow_suite_without_this_file_exit_0`; `test_inv_6_task_files_within_allowed_list`; `test_inv_6_no_ipynb_in_task_files`; `test_inv_6_course_readme_one_added_line_with_bank_index`; `test_inv_6_adr_0017_mentions_bank_0013_0015_0016`
- Статус: PASS (5 из 5)
- Лог: все строки `PASSED`. Вложенный прогон: тот же набор, что в полном прогоне (1864 passed, 2 skipped, 33 deselected, код 0). Время вложенного прогона 9 мин 28 с. Файлы коммита `be7b243` ⊂ белого списка; `*.ipynb` нет; в README курса одна непустая добавленная строка с `bank/index.md`; ADR 0017 упоминает `bank/`, ADR 0013, 0015, 0016.

## Детектирующая сила (`B12BANK_REV=be7b243^`)
- Не-slow (`b12_rev_parent_fast.log`): 22 FAILED, 5 passed. Проходят: `test_inv_4_selfcheck_number_rule_catches_0_75`, `test_inv_4_selfcheck_RB_catches_bezopasno` (самопроверки детекторов), `test_inv_5_synthetic_no_bank_dir_build_passes_without_bank_lines` (по замыслу, без `bank/` сборка проходит), `test_inv_6_task_files_within_allowed_list` и `test_inv_6_no_ipynb_in_task_files` (читают коммиты, а не REV).
- Характерные строки падений: `E assert 'index.md' in []`; `AssertionError: нет index.md в bank/ на REV: []`; `AssertionError: вопросов в банке 0, ожидалось 21`; `AssertionError: в выводе нет «bank pages:»: lessons: 29`; `AssertionError: непустых добавленных строк 0: []`.
- Slow (`b12_rev_parent_slow.log`): FAILED на `assert 0 > 0` (страницы банка не попали в обход HTML).
- Для тестов на пустом банке в ряде случаев падение идёт через `KeyError` (`'index.md'`, `'__нет наборов на REV__'`), а не через читаемое сообщение. Это FAIL, но сообщение неудобное.

## Дефекты тестов, найденные и исправленные в ходе работы
- Три теста проходили вакуумно на родителе (пустой банк): `test_inv_5_nav_lines_after_overview_index_first` (сравнивал пустой список с пустым), `test_inv_4_OLD_RE_zero_over_bank`, `test_inv_4_forbidden_substrings_absent`. Добавлена явная проверка непустоты банка и наличия `index.md`. После правки все три падают на родителе.
- Первый полный прогон `tests/ -q -m "not slow"` (1864 passed) выполнен до этой правки. Итоговый полный прогон после правки выполнен отдельно (см. сводку). Все прогоны финального состояния: быстрая часть 73 passed (с `-v`), slow 1 passed, полный корпус 1864 passed.

## Непокрытые инварианты и ограничения
- Содержательная правильность (какой вариант верен, верны ли «Условия», корректны ли заблуждения в разборе) машинно не проверяется. Тесты проверяют форму, порядок, наличие строк и допустимую форму источника (подстрока `stats-review`, `CONSOLIDATED §`, `ADR 0013`, `ADR 0005`, `занятие `, D3). Для этого нужен ревьюер по `stats-review`: раздел «Математическая корректность» спеки.
- Правило чисел лексическое: проверяет, что число из разбора есть в условии, но не консистентность самих значений.
- Порядок прохождения `ORDER_FLAT` скопирован из `tests/test_B17b.py` (копия, не импорт). При изменении порядка в B17b копию нужно обновить.
- Не-slow INV-6 вложенный прогон занимает ~9,5 мин и сам по себе делает полный прогон быстрой части. Итоговый полный корпус занимает ~20 мин.
- Два пропуска в полном прогоне принадлежат `tests/test_B01.py` (параметризованные случаи «файл вне папки занятия» и «семинар без путей к данным»). Из `test_B12bank.py` пропусков нет: пропуски в нём возможны только в slow-пути при отсутствии `.venv-site/bin/mkdocs`, а он на месте.

## Полный лог прогона (сводки)
```
tests/test_B12bank.py -v -m "not slow" -k "not nested"  →  73 passed, 2 deselected in 4.21s   (EXIT 0)
tests/test_B12bank.py -v -s -m slow                      →  1 passed, 74 deselected in 74.68s  (EXIT 0)
tests/ -q -m "not slow" (final)                          →  1864 passed, 2 skipped, 33 deselected in 1176.20s (0:19:36)  (EXIT 0)
B12BANK_REV=be7b243^ tests/test_B12bank.py -v -m "not slow" -k "not nested"  →  22 failed, 5 passed   (EXIT 1)
B12BANK_REV=be7b243^ tests/test_B12bank.py -v -s -m slow                     →  1 failed                (EXIT 1)
```
