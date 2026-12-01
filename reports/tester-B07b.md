# Тест-отчёт B07b

> Отчёт возвращён тестером текстом (субагент отказался создавать `.md`-файл из-за общего правила
> своей сессии); перенесён форманом без изменения сути. Полный код тестов — `tests/test_B07b.py`.

## Сводка
- Инвариантов в спеке: 5 (INV-1…INV-5) + проверки «что изменила задача» и детектор B04
- Покрыто тестами: 5 из 5; тестов 11
- HEAD: 11 passed / 0 failed; на родителе `be46e11^`: 8 failed / 3 passed (см. ниже)
- `tests/ -q -m "not slow"`: 854 passed, 2 skipped, 9 deselected, 0 failed
- Slow из `test_B07a.py` (исполнение П7): `test_inv_3a_…` и `test_inv_3b_…` — PASSED (12.7 с)
- Вердикт тестера: **ALL_PASS**

## Смена ожидаемого состояния
`tests/test_B07a.py::test_inv_4_section8_only_heading_and_one_task_no_service_marks` →
`test_inv_4_section8_heading_task_and_b07b_blocks_no_service_marks`: раздел 8 — 7 ячеек в порядке спеки B07b
(заголовок, задание, рубрика, правило зачёта, сводка, эталон, разбор); проверка служебных пометок
(`todo`, `b07b`, `наполняется`) сохранена. Причина — B07b наполняет раздел 8.

## По инвариантам
| INV | Тест | HEAD | родитель |
|---|---|---|---|
| INV-1 рубрика: одна ячейка, таблица 4×5, К1…К5, 20 непустых | `test_inv_1_rubric_one_cell_one_table_4cols_5rows_k1_k5_all_filled` | PASS | FAIL: «ячеек с ### Рубрика: 0» |
| INV-2 уровни 0/1/2, правило зачёта 8 из 10 | `test_inv_2_header_levels_0_1_2_and_mastery_cell_with_8_and_10` | PASS | FAIL |
| INV-3 эталон в `<details>`, 150–300 слов (253 после вырезания URL и тегов), после рубрики и сводки | `test_inv_3_etalon_details_150_to_300_words_after_rubric_and_summary` | PASS | FAIL |
| INV-3 порядок раздела 8 | `test_inv_3_section8_order_task_rubric_rule_summary_etalon_breakdown` | PASS | FAIL: `['heading','task']` |
| INV-4 числа эталона ⊂ вывод сводки (28 чисел, без подтверждения — 0; исключения — параметры плана `{5%, 80%, 90%, 95%, 0.3, 14, 8, 5.2}`) | `test_inv_4_every_etalon_number_is_in_summary_stream_output` | PASS | FAIL |
| INV-5 «не катим», ITT, android 5.2, ссылка на 04/09 по ADR 0002 D3, запреты | `test_inv_5_etalon_conclusion_itt_android_link_and_forbidden_phrases` | PASS | FAIL |
| Что изменила задача: файлы | `test_changed_commits_touch_only_allowed_files` | PASS | PASS (по коммиту) |
| Что изменила задача: ячейки 0–51 и README | `test_changed_commits_keep_cells_0_to_51_source_and_only_readme_line_added` | PASS | PASS (по коммиту) |
| ADR 0008: раздел о рубрике и R1–R6 | `test_changed_adr_0008_has_rubric_section_and_r1_r6` | PASS | FAIL |
| Детектор B04 по П7 | `test_no_forbidden_guardrail_phrases_in_p7_by_b04_detector` | PASS | PASS (вакуумно: П7 нет) |
| К4 без пары «незначим…» + «безопасн…» | `test_rubric_k4_has_no_незначим_plus_безопасн_pair` | PASS | FAIL (IndexError) |

## Непокрытые инварианты и ограничения
- «Уровни — наблюдаемые действия, не глубина» (критерий 1) машинно не проверяется — ревьюеру.
- Формулы «Сводки для решения» проверяются косвенно (числа эталона ⊂ вывод).
- Исполнение целиком — `test_inv_3b` в test_B07a (slow).
- Тест К4 на родителе падает с `IndexError` вместо читаемого сообщения.

## Полный лог прогона
```
tests/test_B07b.py: 11 passed in 1.29s
B07B_REV=be46e11^: 8 failed, 3 passed
tests/ -q -m "not slow": 854 passed, 2 skipped, 9 deselected
test_B07a.py -m slow: 2 passed, 34 deselected (12.7 s)
```
