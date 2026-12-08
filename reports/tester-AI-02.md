# Отчёт тестера — AI-02 (разминка П6)

Коммит `2ba5709`, ветка `feat/ai-impl`. Записан форманом по выводу тестера. Прогоны — на клоне с checkout `2ba5709`
(рабочее дерево во время прогона содержало незакоммиченные правки AI-03) и отдельно на HEAD `893482f`.

| Инвариант | Тесты (`tests/test_AI_02.py::…`) | Результат |
|---|---|---|
| AI02-INV-1 формат, буквы B/D/A/C | `test_inv1_four_questions_four_options_one_correct_fixed_letters`, `test_inv1_header_lines`, `test_inv1_wrong_options_fields_and_ids`, `test_inv1_ids_unique_in_bank` | PASS 4/4 |
| AI02-INV-2 правило чисел | `test_inv2_numbers_rule`, `test_inv2_detectors_zero`, `test_inv2_product_of_probabilities_not_written`, `test_inv2_selfcheck_number_detector` | PASS 4/4 |
| AI02-INV-3 ссылки и порядок | `test_inv3_section_refs_resolve`, `test_inv3_d3_urls_existing_course1_folders`, `test_inv3_header_lessons_equal_where_and_precede_seminar` | PASS 3/3 |
| AI02-INV-4 нет инструкций про ИИ | `test_inv4_no_ai_instructions` | PASS |
| AI02-INV-5 дистракторы | `test_inv5_misconceptions_unique_vs_other_sets`, `test_inv5_correct_not_longest_in_more_than_two` | PASS 2/2 |
| AI02-INV-6 сайт, порядок 05a → 05b | `test_inv6_site_has_page_and_nav_after_05a` | PASS |
| AI02-INV-7 банк покрывает П1–П7 | `test_inv7_bank_covers_all_seminars` | PASS |
| INV-6 трека | `git diff --name-status d74dd70..2ba5709 -- tests/` — только `A` | PASS |

Логи: `pytest -v tests/test_AI_02.py` — `16 passed in 1.45s` (2ba5709), `16 passed in 1.73s` (893482f); регрессия
банка not slow — `134 passed, 3 deselected`; `build_site.py` rc 0 (24 занятия, bank pages 9, `05a` перед `05b` в nav).

**Не покрыто тестами (передано ревьюеру):** математические требования В1–В4 спеки проверяются только частично
(«0.18 не печатается»); формулировки В1–В3 — предмет ревью stats-review. Замечание к дизайну: тесты читают рабочее
дерево, а не коммит.
