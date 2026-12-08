# Отчёт тестера — AI-01 (разминка П5)

Коммит `f0d1dbe`, ветка `feat/ai-impl`. Отчёт записан форманом по выводу тестера (тестер-Haiku не пишет .md).

| Инвариант | Тесты (`tests/test_AI_01.py::…`) | Результат |
|---|---|---|
| AI01-INV-1 формат, буквы C/A/D/B | `test_inv1_four_questions_four_options_one_correct_fixed_letters`, `test_inv1_header_lines`, `test_inv1_wrong_options_fields_and_ids`, `test_inv1_ids_unique_in_bank` | PASS 4/4 |
| AI01-INV-2 правило чисел | `test_inv2_numbers_rule`, `test_inv2_detectors_zero`, `test_inv2_selfcheck_number_detector` | PASS 3/3 |
| AI01-INV-3 ссылки и порядок курса | `test_inv3_section_refs_resolve`, `test_inv3_d3_urls_existing_course1_folders`, `test_inv3_header_lessons_equal_where_and_precede_seminar`, `test_inv3_selfcheck_course_order` | PASS 4/4 |
| AI01-INV-4 нет инструкций про ИИ | `test_inv4_no_ai_instructions`, `test_inv4_selfcheck_ai_re` | PASS 2/2 |
| AI01-INV-5 уникальность заблуждений, дистракторы | `test_inv5_misconceptions_unique_vs_other_sets`, `test_inv5_correct_not_longest_in_more_than_two` | PASS 2/2 |
| AI01-INV-6 сайт: страница и навигация | `test_inv6_site_has_page_and_nav` | PASS 1/1 |
| Критерий 10 (INV-6 трека) | `git diff --name-status d74dd70..HEAD -- tests/` → `A tests/ai_bank_helpers.py`, `A tests/test_AI_01.py` | PASS |

Прогон `pytest -q tests/test_AI_01.py tests/test_B12bank.py tests/test_Q01.py tests/test_Q04.py -m "not slow"`:
`134 passed, 3 deselected in 8.45s`. `test_AI_01.py -v`: `16 passed in 1.26s`. `site/build_site.py`: rc 0, 24 занятия,
bank pages: 8. Непокрытых инвариантов нет.
