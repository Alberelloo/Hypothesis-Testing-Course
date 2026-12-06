# Полный slow-прогон мандата 2026-12-06 (Q2, визуальный аудит, П5/П6)

Окружение: `.venv-tests` из `tests/requirements-tests.txt` (C2: numpy 2.5.5; ADR 0028). Машина: 2 ядра.
HEAD прогона: `412be99` (после блоков 1–3). Время: 2026-12-06 21:26 → 2026-12-07 00:11 (2 ч 45 мин; сумма по
тестам 9 916 с). Способ — как в `reports/slow-run-Q1.md`: по одному тесту, свой лог и таймаут 5 400 с на тест.

## Итог

- **Slow-тестов при сборе: 112.** Прогнано 105, засчитано по быстрому набору 7 (вложенный полный не-slow набор).
- **Прошло 104, упал 1. После исправления — 0 красных.**

| Тест | Причина | Исправление |
|---|---|---|
| `test_B30.py::test_inv_3_changed_pages_equal_expected_set` | `PAGES` строился по текущему корпусу (24 занятия), а в сборке BASE задачи B30 страниц П5/П6 нет → `FileNotFoundError` на `course-1/p5.ipynb` | B13-P6, решение формана 4 (`a76cd6a`): сравниваются страницы, существующие в обеих сборках; новые страницы допустимы только для занятий без папки на BASE; детектор. Перепрогон этого slow-теста: 1 passed. Ревью PASS круг 4 |

## Засчитаны по быстрому набору (вложенный полный не-slow набор)

- `test_B12bank.py::test_inv_6_nested_not_slow_suite_without_this_file_exit_0` (slow с Q30)
- `test_B17c.py::test_inv_6_slow_full_not_slow_suite_green_without_this_file`
- `test_B17site.py::test_inv_5_not_slow_suite_green`
- `test_Q11.py::test_inv_5_full_non_slow_suite_exit_zero`
- `test_Q12.py::test_inv_5_full_not_slow_suite_green`
- `test_Q13.py::test_inv_7_suite_not_slow_no_failures_on_head`
- `test_Q17.py::test_inv_5_not_slow_suite_has_no_named_reds`

Быстрый набор: `ab9afd5` — 3112 passed, 0 failed, 2 skipped (856 с); итоговый `818c267` — 3113 passed, 0 failed, 2 skipped (776 с); `site/build_site.py` rc 0.
Запас таймаутов вложенных наборов (5 400 с) по 856–912 с — ≈83%.

## Самые долгие тесты

| с | Тест |
|---|---|
| 1093 | `test_B14a.py::test_inv_4_slow_full_execution_stream_matches_saved[02]` |
| 1078 | `test_Q10.py::test_inv_6_full_run_backend_table_slow[02]` |
| 992 | `test_B22.py::test_inv_7_a_named_tests_green_on_head` |
| 919 | `test_Q10.py::test_inv_6_full_run_backend_table_slow[16]` |
| 508 | `test_B05.py::test_inv_6_notebook_executes_end_to_end` |
| 486 | `test_B14b.py::test_inv_4_slow_full_execution_10_stream_matches_saved` |

Лог по тестам: `/tmp/claude-0/s/784499173140/scratchpad/runs/slow/summary.txt`, `t<N>.log` (вне репозитория).
