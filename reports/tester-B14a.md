# Тест-отчёт B14a

> Отчёт перенесён форманом из финального сообщения тестера.

## Сводка
- Инвариантов в спеке: 7 (INV-1…INV-7)
- Покрыто тестами: 7 из 7
- Тестов: 56 (54 быстрых и 2 slow), прошло 56, упало 0 (на финальном прогоне)
- Вердикт тестера: ALL_PASS, с оговорками из разделов «Слабые места» и «Непокрытое»
- Файлы: `/root/Hypothesis-Testing-Course/tests/test_B14a.py` (новый, не закоммичен), `/root/Hypothesis-Testing-Course/tests/README.md` (+1 строка, не закоммичено)
- Границы соблюдены: ноутбуки, спека и коммиты не трогались. `site_build/` перегенерирован `build_site.py` (он в `.gitignore`).

Конвенции: REV = `af97d24` (единственный коммит «B14a:» с ноутбуками), BASE = `601066e`, файлы задачи = объединение файлов коммитов «B14a:» (8 файлов).

## По инвариантам

### INV-1: место блока `b14-*` и неизменность прочих ячеек (структурный)
- `test_inv_1_non_b14_cells_equal_base[02]` PASSED, `[05]` PASSED
- `test_inv_1_single_block_before_anchor[02]` PASSED, `[05]` PASSED
- `test_inv_1_cell_ids_and_types[02]` PASSED, `[05]` PASSED
- `test_inv_1_notebook_metadata_nbformat_equal[02]` PASSED, `[05]` PASSED
- `test_inv_1_task_commit_files_within_allowed` PASSED

Лог (фрагмент):
```
test_inv_1_non_b14_cells_equal_base[02] PASSED
test_inv_1_non_b14_cells_equal_base[05] PASSED
test_inv_1_single_block_before_anchor[02] PASSED
test_inv_1_single_block_before_anchor[05] PASSED
test_inv_1_cell_ids_and_types[02] PASSED
test_inv_1_cell_ids_and_types[05] PASSED
test_inv_1_notebook_metadata_nbformat_equal[02] PASSED
test_inv_1_notebook_metadata_nbformat_equal[05] PASSED
test_inv_1_task_commit_files_within_allowed PASSED
```

### INV-2: сигнатуры, `EffectResult`, запреты в `b14-func` (статика AST)
- `test_inv_2_compare_groups_signature[02]` PASSED, `[05]` PASSED
- `test_inv_2_cuped_signature[02]` PASSED (в 02 проверяется отсутствие `cuped`), `[05]` PASSED
- `test_inv_2_effect_result_dataclass_fields[02]` PASSED, `[05]` PASSED
- `test_inv_2_effect_result_source_identical_in_02_and_05` PASSED
- `test_inv_2_no_plot_or_print_names_in_func[02]` PASSED, `[05]` PASSED
- `test_inv_2_no_theta_key_in_details[02]` PASSED, `[05]` PASSED

### INV-3: исполнение `b14-func` через `python -I`
- `test_inv_3_a_func_alone_exit_zero[02]` PASSED, `[05]` PASSED
- `test_inv_3_b_results_are_valid_effect_results[02]` PASSED, `[05]` PASSED
- `test_inv_3_b_other_group_rows_ignored[02]` PASSED, `[05]` PASSED
- `test_inv_3_c_value_error_cases[02]` PASSED (11 случаев), `[05]` PASSED (15 случаев)
- `test_inv_3_d_bootstrap_seed_reproducible[02]` PASSED

Лог (фрагмент):
```
test_inv_3_a_func_alone_exit_zero[02] PASSED
test_inv_3_a_func_alone_exit_zero[05] PASSED
test_inv_3_b_results_are_valid_effect_results[02] PASSED
test_inv_3_b_results_are_valid_effect_results[05] PASSED
test_inv_3_b_other_group_rows_ignored[02] PASSED
test_inv_3_b_other_group_rows_ignored[05] PASSED
test_inv_3_c_value_error_cases[02] PASSED
test_inv_3_c_value_error_cases[05] PASSED
test_inv_3_d_bootstrap_seed_reproducible[02] PASSED
```

### INV-4: эквивалентность (scipy / numpy / копия `bootstrap_compare_means` из 02) и сохранённые выводы
- `test_inv_4_welch_and_z_match_scipy_formulas[02]` PASSED
- `test_inv_4_bootstrap_equals_lecture_copy[02]` PASSED
- `test_inv_4_cuped_matches_numpy_pooled_reference[05]` PASSED
- `test_inv_4_saved_check_output_ok_and_no_errors[02]` PASSED, `[05]` PASSED
- `test_inv_4_slow_full_execution_stream_matches_saved[02]` PASSED (slow), `[05]` PASSED (slow)

Лог (slow, финальный прогон):
```
tests/test_B14a.py::test_inv_4_slow_full_execution_stream_matches_saved[02] PASSED [ 50%]
tests/test_B14a.py::test_inv_4_slow_full_execution_stream_matches_saved[05] PASSED [100%]
================ 2 passed, 54 deselected in 1235.68s (0:20:35) =================
```

### INV-5: свёртка графика и сайт
- `test_inv_5_plot_cell_folded_with_output[02]` PASSED, `[05]` PASSED
- `test_inv_5_no_plotting_outside_plot_cell[02]` PASSED, `[05]` PASSED
- `test_inv_5_site_details_before_hide_input[02]` PASSED, `[05]` PASSED
- `test_inv_5_mkdocs_remove_input_tags` PASSED
- `test_inv_5_solution_details_count_matches_tags` PASSED (по корпусу: 79 ячеек `solution` и 79 `<summary>Решение`)

### INV-6: текст, детекторы, ADR
- `test_inv_6_numbers_in_md_are_in_outputs[02]` PASSED, `[05]` PASSED
- `test_inv_6_no_old_numbering_in_new_md[02]` PASSED, `[05]` PASSED
- `test_inv_6_forward_links_have_marker[02]` PASSED, `[05]` PASSED
- `test_inv_6_no_paragraph_with_RA_and_RB[02]` PASSED, `[05]` PASSED
- `test_inv_6_required_phrases` PASSED
- `test_inv_6_adr_exists_with_d1_to_d5` PASSED

### INV-7: регрессия
- `test_inv_7_build_site_exit_zero` PASSED
- `test_inv_7_task_commits_do_not_touch_frozen_files` PASSED
- Полный `pytest tests/ -q -m "not slow"` (отдельная команда, не тест в файле): `1460 passed, 2 skipped, 15 deselected in 362.26s (0:06:02)`, код 0.

## Детектирующая сила (B14A_REV=af97d24^, быстрые тесты)
Итог: `41 failed, 13 passed, 2 deselected in 4.85s`.

Причины падений (из `--tb=line`):
- `ячеек с id 'b14-func': 0, ожидалась одна`: 23 теста
- `ячеек с id 'b14-func-md': 0, ожидалась одна`: 9 тестов
- `ячеек с id 'b14-demo' / 'b14-check' / 'b14-plot': 0`: по 2 теста
- `число ячеек b14-*: ожидалось 6`, фактически 0: 2 теста
- `нет docs/decisions/0014-b14-portable-functions.md на REV`: 1 тест

Проходят на BASE (13):
- `test_inv_1_non_b14_cells_equal_base[02]`, `[05]`: тривиально, b14-ячеек нет
- `test_inv_1_notebook_metadata_nbformat_equal[02]`, `[05]`: тривиально
- `test_inv_1_task_commit_files_within_allowed`: смотрит коммиты, не REV
- `test_inv_5_no_plotting_outside_plot_cell[02]`, `[05]`: вакуумно, b14-ячеек нет
- `test_inv_5_site_details_before_hide_input[02]`, `[05]`, `test_inv_5_mkdocs_remove_input_tags`, `test_inv_5_solution_details_count_matches_tags`, `test_inv_7_build_site_exit_zero`: читают рабочее дерево `site_build/`, которое строит текущий `build_site.py` (HEAD), а не REV
- `test_inv_7_task_commits_do_not_touch_frozen_files`: смотрит коммиты, не REV

Лог: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/neg_rev.log`

## Слабые места и отступления от спеки
- Тесты сайта (5 штук: `test_inv_5_site_*`, `test_inv_5_mkdocs_*`, `test_inv_5_solution_*`, плюс `test_inv_7_build_site_exit_zero`) проверяют состояние рабочего дерева и не зависят от `B14A_REV`. Они не ловят регрессию, внесённую именно коммитом, если сборка остаётся зелёной.
- В INV-6 числа считаются по регулярке `NUM`: проверяется, что число из md есть среди чисел в stream-выводе, а не что оно стоит в той же строке. Однозначных ложных срабатываний не было.
- Дополнительно к спеке: `test_inv_4_welch_and_z_match_scipy_formulas` проверяет и CI для `z` (нормальный квантиль), это есть в разделе «Математическая корректность», но не в INV-4.
- Slow-тест выполняет ноутбук через nbclient. Nbclient не принимает dict, поэтому json-разобранный REV передаётся через `nbformat.from_dict`; парсинг по-прежнему через json.
- INV-7 «pytest по всему tests/ зелёный» проверен командой, а не тестом в файле (тест, запускающий pytest рекурсивно, я не писал).

## Непокрытое
- Полный slow-набор не гонялся (по указанию), `test_B06c` с дрейфом numpy не трогался.
- Слабость nbclient-прогона под pytest (см. ниже): один и тот же slow-тест дважды завис, пока не разобрано.

## Факты по slow-прогону (без анализа)
1. Первый запуск: оба slow-теста FAILED сразу, `AttributeError: 'dict' object has no attribute 'metadata'` (ошибка теста, исправлено через `nbformat.from_dict`).
2. Второй запуск: `AttributeError: 'list' object has no attribute 'strip'` (source-список, исправлено склейкой строк).
3. Третий запуск (после исправлений, `-v -m slow`): 02 завис, CPU ядра около 0%, остановлен на 9:52 без индекса ячейки.
4. Четвёртый запуск (одиночный 02, `-s`): завис, CPU около 0%, остановлен через >10 мин.
5. Отдельный `nbclient` (скрипт в scratchpad, `timeout=120` на ячейку): 02 прошёл все 107 ячеек за 323 с, 05 прошёл все 80 ячеек за 153 с, без ошибок.
6. Зонд под pytest с `-s` и хуками на ячейки (скрипт в scratchpad, не в `tests/`): 02 прошёл за 299.7 с.
7. Финальный прогон `tests/test_B14a.py -m slow`, последовательно: оба PASSED, 1235.68 с.

Причина зависания в пп. 3–4 не установлена. Диагностики по ячейкам при зависании не было.

## Прочее
- В папке `1. Дизайн и анализ экспериментов/05. Методы ускорения AB тестов/` лежат `kernel-ipc-1…5` (unix-сокеты, дата 21:54, до коммита кодера). Git их не видит (не отслеживаются и не в `status`). Я их не трогал.
- Файлы для ревьюера: тесты `/root/Hypothesis-Testing-Course/tests/test_B14a.py`, строка в `/root/Hypothesis-Testing-Course/tests/README.md`.
- Логи: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/slow_b14a.log` (финальный slow), `.../scratchpad/neg_rev.log` (негативная проверка), `.../scratchpad/diag02.log` и `.../scratchpad/diag05.log` (standalone nbclient).