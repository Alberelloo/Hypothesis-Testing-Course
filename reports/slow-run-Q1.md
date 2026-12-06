# Полный slow-прогон цикла Q1 (решение заказчика 2026-12-05, п. 2)

Окружение: `.venv-tests` из `tests/requirements-tests.txt` (C2: numpy 2.5.5, numba 0.68.1, llvmlite 0.50.0,
pytensor 2.38.2; ADR 0028). Машина: 2 ядра. Прогон шёл с 2026-12-05 18:31 по 2026-12-06 03:00 (CET) в несколько этапов.

## Итог

- **Slow-тестов при сборе: 88** (82 до цикла + 2 Q05 + 3 Q14 + 1 Q17). После ревизии 2 Q17 добавился 89-й
  (`test_Q17::test_r2_inv_4_q08_slow_06_green_and_detector_red`) — зелёный.
- **Красных в прогоне — 3 теста, 2 причины. После исправлений — 0.**

| # | Тест | Причина | Исправление |
|---|---|---|---|
| 1 | `test_B13design.py::test_inv_7_nested_not_slow_suite_of_b01_b04_b12bank_b30_green` | вложенный `test_B12bank` INV-6 → `test_B12a::test_inv_4_saved_output_equals_fresh_stdout[02]`: дрейф вывода лекции 02 (`b12a-02-task`, мощность 0.795 → 0.796) после смены numpy | Q17 (ревизия 1); после слияния — PASSED |
| 2 | `test_Q08.py::test_inv_4_06_outputs_equal_saved_rev` | дрейф сохранённого вывода лекции 06 `gen032` (симуляция `simulate_design`, `rng.binomial`) после смены numpy | Q17 (ревизия 2), `8dfe53f`; PASSED |
| 3 | `test_Q08.py::test_info_06_widget_filter_scope` | та же ячейка `gen032` (та же сверка `_compare_run_to_saved`) | Q17 (ревизия 2); PASSED |

Отдельно: `test_B17c.py::test_inv_6_slow_full_not_slow_suite_green_without_this_file` упал в части 1 (см. ниже).
Текст ошибки не сохранился: часть прогона оборвалась по общему таймауту до печати сводки. Причина выведена из
замера: вложенный полный не-slow набор идёт 2644–2772 с, а `timeout` вызова был 1800 с. Исправлено Q18
(`timeout=5400`, решение заказчика); тест засчитан по зелёному быстрому набору (см. «Вложенные полные наборы»).

## Как шёл прогон

1. **Единый прогон** (`pytest tests -m slow`, HEAD `65fe744`, общий таймаут 5 ч). 24 теста прошли, 1 упал
   (B13design INV-7). Прогон остановлен вручную на 29% (`B16` INV-7): Q17 сливалась в ветку, а темп
   (≈2 ч на 29%) не укладывался в 5 ч — несколько slow-тестов сами запускают полный не-slow набор (40–70 мин).
2. **Части по 20** (HEAD `10ee23c`, после слияния Q17; таймаут 2 ч на часть). Часть 1: 7 passed, 1 failed
   (B17c INV-6), остальные 12 не успели — часть оборвалась по таймауту 2 ч. Прогон частями остановлен.
3. **По одному тесту** (свой лог и таймаут 90 мин на тест, итог пишется сразу). Решение заказчика: slow-тесты,
   которые запускают весь быстрый набор, не гонять, а засчитать по одному прогону быстрого набора.

## Вложенные полные наборы (засчитаны по быстрому набору)

| Тест | Таймаут вложенного вызова | Засчитан |
|---|---|---|
| `test_B13design.py::test_inv_7_…` (B01, B04, B12bank, B30 — B12bank INV-6 внутри гоняет весь набор) | нет | прогнан: PASSED (этап 2) |
| `test_B17c.py::test_inv_6_slow_full_not_slow_suite_green_without_this_file` | 1800 → 5400 с (Q18) | по быстрому набору |
| `test_B17site.py::test_inv_5_not_slow_suite_green` | нет | по быстрому набору |
| `test_Q11.py::test_inv_5_full_non_slow_suite_exit_zero` | 3600 с | по быстрому набору |
| `test_Q12.py::test_inv_5_full_not_slow_suite_green` | 3600 с | по быстрому набору |
| `test_Q13.py::test_inv_7_suite_not_slow_no_failures_on_head` | нет | по быстрому набору |
| `test_Q17.py::test_inv_5_not_slow_suite_has_no_named_reds` | 3000 → 5400 с (Q17 ревизия 2) | по быстрому набору |

`test_B12bank.py::test_inv_6_nested_not_slow_suite_without_this_file_exit_0` не slow — входит в быстрый набор.

**Быстрый набор** (`pytest tests -m "not slow"`):

| HEAD | Результат | Длительность |
|---|---|---|
| `1161f51` (`10ee23c` + локальный коммит README, отменён) | 3 failed, 2513 passed — все 3 из-за коммита формана: строка README в коммите «Q14:» нарушила белый список `test_Q14` INV-5 (+ каскад в B12bank INV-6 и Q07 INV-4). Коммит отменён (не был запушен), строка внесена коммитом «Q1:»; перепроверка Q14 + Q07 + B12bank INV-6: 37 passed | 2772 с |
| `fe2c559` (после Q17 ревизии 2 и Q18) | **2528 passed, 0 failed, 2 skipped** | **2644 с** |

Запас таймаутов (доля от таймаута, по 2644 с; по 2772 с — в скобках): 5400 с — 51% (49%);
3600 с (Q11, Q12) — 27% (23%). Сборка сайта `python site/build_site.py` на `fe2c559`: rc 0.

## Время П4 (принцип «не замедлять ноутбуки больше чем на 20%»)

Пара `test_B06c::test_inv_1_*` (два полных исполнения П4) в `.venv-tests` C2: **86 с** против 79 с до смены
окружения (+9%, порог +20% = 94.8 с). Замер 2026-12-06 03:00, load average ≈1.1 (параллельно шли короткие
тесты Q17/Q18) — не идеально чистый, но в пределах порога. Предыдущие замеры 104–142 с шли под нагрузкой ≈2–3.

## Этап 1: прошли на `65fe744` (не затронуты Q17)

- `test_B04.py::test_inv_5_p2_exec_prefix_and_516ba9a6`
- `test_B04.py::test_inv_5_nb04_new_code_cell_runs_in_clean_namespace`
- `test_B05.py::test_inv_3_code_inflation_factor_and_simulation`
- `test_B05.py::test_inv_6_notebook_executes_end_to_end`
- `test_B06a.py::test_inv_5_01a_executes_and_reproduces_saved_output`
- `test_B06c.py::test_inv_1_head_executes_without_errors_and_outputs_match_head`
- `test_B06c.py::test_inv_1_second_run_is_deterministic`
- `test_B07a.py::test_inv_3a_concatenated_code_cells_run_with_agg_backend`
- `test_B07a.py::test_inv_3b_full_notebook_executes_without_mplbackend`
- `test_B10b.py::test_inv_4_notebook_executes_without_cell_errors_and_gen119_shares_equal_base`
- `test_B10c.py::test_inv_5_notebook_executes_fast_and_exact_line_matches`
- `test_B10d.py::test_inv_5_notebook_executes_and_key_lines_match`
- `test_B11.py::test_inv_4_a_notebook_executes_and_b11_lines_match_saved`
- `test_B12bank.py::test_inv_5_mkdocs_build_and_zero_broken_hrefs`
- `test_B14a.py::test_inv_4_slow_full_execution_stream_matches_saved[05]`
- `test_B14b.py::test_inv_4_slow_full_execution_10_stream_matches_saved`
- `test_B14b.py::test_inv_4_slow_prefix_12_stream_matches_saved_and_static_names`
- `test_B15b.py::test_inv_6_slow_no_new_errors_and_asserts_pass`
- `test_B15b.py::test_inv_6_slow_heatmaps_le_120s_and_other_substituted_le_30s`
- `test_B15b.py::test_inv_7_slow_heatmap_lines_qualitative`
- `test_B16.py::test_inv_6_slow_executes_without_errors`
- `test_B16.py::test_inv_6_slow_new_cells_within_60s`
- `test_B16.py::test_inv_6_slow_reserve_qualitative_and_asserts`
- `test_B16.py::test_inv_6_slow_after_stop_qualitative_and_asserts`

## Этап 2: часть 1 на `10ee23c`

- PASSED: `test_B13design.py::test_inv_7_nested_not_slow_suite_of_b01_b04_b12bank_b30_green`,
  `test_B14a.py::test_inv_4_slow_full_execution_stream_matches_saved[02]`, `test_B16.py::test_inv_7_slow_regression_suites_exit_zero`,
  `test_B17c.py::test_inv_6_slow_rev_mkdocs_build_exit_0`, `test_B17c.py::test_inv_6_slow_rev_zero_broken_internal_links`,
  `test_B17c.py::test_inv_6_slow_l05_to_l17_and_l17_to_playbook_resolve`, `test_B17site.py::test_inv_4_site_unchanged_except_playbook`
- FAILED: `test_B17c.py::test_inv_6_slow_full_not_slow_suite_green_without_this_file` (см. выше; Q18)

## Этап 3: по одному (начат на `1161f51`; по ходу этапа закоммичены закрытие Q17, отчёт Q05 и строка README `204bba7` — тесты и ноутбуки не менялись)

| # | Итог | Время | Тест |
|---|---|---|---|
| 1 | passed | 9s | `test_B22.py::test_inv_6_cell056_executes_and_matches_saved_output` |
| 2 | passed | 9s | `test_B22.py::test_inv_6_time_le_1_2x_base` |
| 3 | passed | 3035s | `test_B22.py::test_inv_7_a_named_tests_green_on_head` |
| 4 | passed | 142s | `test_B30.py::test_inv_1_rev_mkdocs_build_exit_0_without_link_warnings` |
| 5 | passed | 143s | `test_B30.py::test_inv_1_rev_zero_broken_internal_links` |
| 6 | passed | 149s | `test_B30.py::test_inv_1_rev_control_links_resolve` |
| 7 | passed | 146s | `test_B30.py::test_inv_1_detector_base_build_finds_control_links_broken` |
| 8 | passed | 4s | `test_B30.py::test_inv_3_site_file_set_equal` |
| 9 | passed | 4s | `test_B30.py::test_inv_3_mkdocs_yml_and_other_files_bytes_equal` |
| 10 | passed | 4s | `test_B30.py::test_inv_3_md_pages_equal_or_only_blob_lines_differ` |
| 11 | passed | 4s | `test_B30.py::test_inv_3_notebook_pages_differ_only_in_link_targets` |
| 12 | passed | 5s | `test_B30.py::test_inv_3_changed_pages_equal_expected_set` |
| 13 | passed | 1455s | `test_Q01.py::test_inv_6_regression_files_not_slow_exit_zero` |
| 14 | passed | 142s | `test_Q02.py::test_inv_5_slow_full_execution_no_errors_and_q02_output` |
| 15 | passed | 5s | `test_Q02.py::test_inv_5_slow_p7_prefix_to_cell_042_last_line` |
| 16 | passed | 159s | `test_Q05.py::test_a_inv_2_clean_venv_from_file_gives_two_b06c_passes` |
| 17 | passed | 73s | `test_Q05.py::test_inv_5_nbclient_kernel_runs_in_checked_venv` |
| 18 | passed | 42s | `test_Q06.py::test_inv_5_slow_p4_prefix_executes_and_qualitative_conditions` |
| 19 | passed | 36s | `test_Q06.py::test_inv_5_slow_stream_equals_saved_or_drift_skip` |
| 20 | passed | 35s | `test_Q06.py::test_inv_3_slow_p4_prefix_stop_conditions_on_fresh_run` |
| 21 | passed | 12s | `test_Q08.py::test_inv_4_p7_executes_without_errors` |
| 22 | passed | 5s | `test_Q08.py::test_inv_4_p7_outputs_equal_saved_rev` |
| 23 | passed | 9s | `test_Q08.py::test_inv_4_p7_cell042_last_lines` |
| 24 | passed | 12s | `test_Q08.py::test_inv_4_06_executes_without_errors` |
| 25 | **FAILED** | 12s | `test_Q08.py::test_inv_4_06_outputs_equal_saved_rev` |
| 26 | passed | 20s | `test_Q08.py::test_inv_4_existing_slow_b07a_b11_green` |
| 27 | **FAILED** | 13s | `test_Q08.py::test_info_06_widget_filter_scope` |
| 28 | passed | 5s | `test_Q10.py::test_inv_1_a_default_build_creates_site_build` |
| 29 | passed | 4s | `test_Q10.py::test_inv_1_b_env_build_writes_only_dest` |
| 30 | passed | 4s | `test_Q10.py::test_inv_1_c_default_and_env_trees_equal` |
| 31 | passed | 6s | `test_Q10.py::test_inv_1_d_rev_default_tree_equals_base_default` |
| 32 | passed | 4s | `test_Q10.py::test_inv_1_e_three_parallel_builds_on_rev` |
| 33 | passed | 2s | `test_Q10.py::test_inv_1_detector_base_ignores_env_and_writes_site_build` |
| 34 | passed | 3s | `test_Q10.py::test_inv_1_info_base_parallel_builds_log` |
| 35 | passed | 155s | `test_Q10.py::test_inv_3_dynamic_nested_run_leaves_root_site_build_untouched` |
| 36 | passed | 1062s | `test_Q10.py::test_inv_6_full_run_backend_table_slow[02]` |
| 37 | passed | 145s | `test_Q10.py::test_inv_6_full_run_backend_table_slow[05]` |
| 38 | passed | 17s | `test_Q10.py::test_inv_6_full_run_backend_table_slow[16]` |
| 39 | passed | 70s | `test_Q12.py::test_inv_2b_rev_rendered_img_src_resolve_in_mkdocs_output` |
| 40 | passed | 71s | `test_Q12.py::test_inv_3_mkdocs_build_exit0_no_contains_a_link_warning` |
| 41 | passed | 35s | `test_Q12.py::test_inv_5_b30_not_slow_green` |
| 42 | passed | 3s | `test_Q12.py::test_inv_5_b01_inv9_green` |
| 43 | passed | 6s | `test_Q12.py::test_inv_5_b05_not_slow_green` |
| 44 | passed | 1s | `test_Q13.py::test_inv_7_named_b07c_inv1_green_on_head` |
| 45 | passed | 2s | `test_Q13.py::test_inv_7_named_b17a_inv3_b07c_green_on_head` |
| 46 | passed | 2s | `test_Q13.py::test_inv_7_named_b17b_inv3_b07c_green_on_head` |
| 47 | passed | 22s | `test_Q13.py::test_inv_7_named_b17b_inv5_regression_suites_green_b17a` |
| 48 | passed | 656s | `test_Q13.py::test_inv_7_named_q07_inv4_regression_files_not_slow_pass` |
| 49 | passed | 10s | `test_Q14.py::test_inv_4_a_p7_base_and_rev_execute_without_errors` |
| 50 | passed | 11s | `test_Q14.py::test_inv_4_b_rev_run_equals_base_run_per_code_cell` |
| 51 | passed | 5s | `test_Q14.py::test_inv_4_c_rev_run_cells_042_044_055_equal_saved_rev` |

После Q17 ревизии 2 (`8dfe53f`…`fe2c559`) тесты 25 и 27 перепрогнаны: PASSED (тестер и ревьюер Q17, каждый
отдельно), плюс `test_Q17::test_r2_inv_4_…` — PASSED.
