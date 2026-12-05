# Тест-отчёт B12a

> Отчёт перенесён форманом из финального сообщения тестера.

## Сводка
- Инвариантов в спеке: 7 (INV-1…INV-7)
- Покрыто тестами: 7 из 7 (`tests/test_B12a.py`, 98 тестов)
- Тесты B12a: прошло 98 / упало 0
- Регрессия INV-7 (`pytest tests/ --ignore=tests/test_B12a.py`, включая slow): 12 прошло, 1 упал. Падение в `test_B06c.py`, не в файлах задачи (см. ниже).
- Вердикт тестера по B12a-тестам: ALL_PASS. По INV-7 в буквальной формулировке спеки: FAIL (регрессия зелёная не полностью).
- Не закоммичено. Изменены: `tests/test_B12a.py` (новый), `tests/README.md` (+1 строка). Ноутбуки и спека не трогались.

## По инвариантам

### INV-1: структура вставок, неизменность прочих ячеек, metadata/nbformat, файлы коммита
- Тесты (все PASS):
  - `test_inv_1_non_b12a_cells_equal_base[01..04]`: PASS ×4
  - `test_inv_1_positions_of_new_cells[01..04]`: PASS ×4
  - `test_inv_1_new_cells_format[01..04]`: PASS ×4
  - `test_inv_1_notebook_metadata_nbformat_equal[01..04]`: PASS ×4
  - `test_inv_1_task_commit_files_within_allowed`: PASS
- Факты, которые проверены: BASE = `5734bee^`, REV = `5734bee` (единственный коммит «B12a:», меняющий ноутбуки). Удалённых строк в коммите 0, добавлено 950.

Код (ключевой фрагмент):
```python
@pytest.mark.parametrize("k", LECTURES)
def test_inv_1_non_b12a_cells_equal_base(k):
    base = _cells(BASE, k)
    rev = [c for c in _cells(REV, k) if not _is_new(c)]
    assert [_cid(c) for c in rev] == [_cid(c) for c in base], "список id без b12a отличается от BASE"
    diff = [i for i, (a, b) in enumerate(zip(rev, base)) if a != b]
    assert not diff, f"ячейки, отличающиеся от BASE (позиции без b12a): {diff[:10]}"
```

Лог (`-v`, фрагмент):
```
tests/test_B12a.py::test_inv_1_non_b12a_cells_equal_base[01] PASSED
tests/test_B12a.py::test_inv_1_non_b12a_cells_equal_base[02] PASSED
tests/test_B12a.py::test_inv_1_non_b12a_cells_equal_base[03] PASSED
tests/test_B12a.py::test_inv_1_non_b12a_cells_equal_base[04] PASSED
tests/test_B12a.py::test_inv_1_positions_of_new_cells[01] PASSED
tests/test_B12a.py::test_inv_1_positions_of_new_cells[02] PASSED
tests/test_B12a.py::test_inv_1_positions_of_new_cells[03] PASSED
tests/test_B12a.py::test_inv_1_positions_of_new_cells[04] PASSED
tests/test_B12a.py::test_inv_1_new_cells_format[01] PASSED
tests/test_B12a.py::test_inv_1_new_cells_format[02] PASSED
tests/test_B12a.py::test_inv_1_new_cells_format[03] PASSED
tests/test_B12a.py::test_inv_1_new_cells_format[04] PASSED
tests/test_B12a.py::test_inv_1_notebook_metadata_nbformat_equal[01] PASSED
tests/test_B12a.py::test_inv_1_notebook_metadata_nbformat_equal[02] PASSED
tests/test_B12a.py::test_inv_1_notebook_metadata_nbformat_equal[03] PASSED
tests/test_B12a.py::test_inv_1_notebook_metadata_nbformat_equal[04] PASSED
tests/test_B12a.py::test_inv_1_task_commit_files_within_allowed PASSED
```

### INV-2: блок check (4 ситуации, `<details>`, одна «Типичная ошибка» в паре); 03 — эталон
- Тесты (все PASS):
  - `test_inv_2_header_and_four_situations_in_order[01,02,04]`: PASS ×3
  - `test_inv_2_details_summary_counts[01,02,04]`: PASS ×3
  - `test_inv_2_one_pair_between_consecutive_situations[01,02,04]`: PASS ×3
  - `test_inv_2_one_typical_error_line_per_pair[01,02,04]`: PASS ×3
  - `test_inv_2_03_reference_cells_and_no_check_block`: PASS

Код (ключевой фрагмент):
```python
@pytest.mark.parametrize("k", CHECK_NB)
def test_inv_2_one_pair_between_consecutive_situations(k):
    t = _check_text(k)
    starts = [m.start() for m in re.finditer(r"\*\*Ситуация [1-4]\.\*\*", t)]
    assert len(starts) == 4, f"ситуаций {len(starts)}"
    bounds = starts[1:] + [len(t)]
    for i, (s, e) in enumerate(zip(starts, bounds), 1):
        seg = t[s:e]
        n_open, n_close = seg.count("<details>"), seg.count("</details>")
        assert n_open == 1 and n_close == 1, f"ситуация {i}: <details> {n_open}, </details> {n_close}"
```

Лог (фрагмент):
```
tests/test_B12a.py::test_inv_2_header_and_four_situations_in_order[01] PASSED
tests/test_B12a.py::test_inv_2_header_and_four_situations_in_order[02] PASSED
tests/test_B12a.py::test_inv_2_header_and_four_situations_in_order[04] PASSED
tests/test_B12a.py::test_inv_2_details_summary_counts[01] PASSED
tests/test_B12a.py::test_inv_2_details_summary_counts[02] PASSED
tests/test_B12a.py::test_inv_2_details_summary_counts[04] PASSED
tests/test_B12a.py::test_inv_2_one_pair_between_consecutive_situations[01] PASSED
tests/test_B12a.py::test_inv_2_one_pair_between_consecutive_situations[02] PASSED
tests/test_B12a.py::test_inv_2_one_pair_between_consecutive_situations[04] PASSED
tests/test_B12a.py::test_inv_2_one_typical_error_line_per_pair[01] PASSED
tests/test_B12a.py::test_inv_2_one_typical_error_line_per_pair[02] PASSED
tests/test_B12a.py::test_inv_2_one_typical_error_line_per_pair[04] PASSED
tests/test_B12a.py::test_inv_2_03_reference_cells_and_no_check_block PASSED
```

### INV-3: ключевые слова в k-м `<details>` по таблице спеки
- Тесты: `test_inv_3_keywords_in_detail_block[01-1..4, 02-1..4, 04-1..4]`, 12 тестов, все PASS.
- Код (фрагмент): группы из таблицы, OR внутри группы, AND между группами, регистр не учитывается.
```python
KEYWORDS = {
    ("01", 1): [["Монте-Карло"], ["\\sqrt{n}"]],
    ("02", 2): [["последовательн"], ["α", "\\alpha"]],
    ("02", 4): [["χ²", "хи-квадрат"], ["причин"]],
    ("04", 3): [["Буля"], ["любой зависимост"]],
    ...
}
```
- Лог (фрагмент):
```
tests/test_B12a.py::test_inv_3_keywords_in_detail_block[01-1] PASSED
tests/test_B12a.py::test_inv_3_keywords_in_detail_block[01-2] PASSED
tests/test_B12a.py::test_inv_3_keywords_in_detail_block[01-3] PASSED
tests/test_B12a.py::test_inv_3_keywords_in_detail_block[01-4] PASSED
tests/test_B12a.py::test_inv_3_keywords_in_detail_block[02-1] PASSED
tests/test_B12a.py::test_inv_3_keywords_in_detail_block[02-2] PASSED
tests/test_B12a.py::test_inv_3_keywords_in_detail_block[02-3] PASSED
tests/test_B12a.py::test_inv_3_keywords_in_detail_block[02-4] PASSED
tests/test_B12a.py::test_inv_3_keywords_in_detail_block[04-1] PASSED
tests/test_B12a.py::test_inv_3_keywords_in_detail_block[04-2] PASSED
tests/test_B12a.py::test_inv_3_keywords_in_detail_block[04-3] PASSED
tests/test_B12a.py::test_inv_3_keywords_in_detail_block[04-4] PASSED
```

### INV-4: code-ячейки `b12a-*-task` исполняются как отдельные скрипты
- Тесты (быстрые, не помечены slow, см. расхождение ниже):
  - `test_inv_4_exit_zero_within_timeout[01..04]`: PASS ×4
  - `test_inv_4_asserts_imports_seed_and_done_line[01..04]`: PASS ×4
  - `test_inv_4_deterministic_two_runs[01..04]`: PASS ×4
  - `test_inv_4_saved_output_equals_fresh_stdout[01..04]`: PASS ×4
  - `test_inv_4_mutation_breaks_cell[01-percentile_ci, 01-bootstrap_t_ci, 02-sample_size_per_group, 02-rejection_rate, 03-denominator_check, 04-n_per_group, 04-decision_power]`: PASS ×7
- Условия: `python -I`, `MPLBACKEND=Agg`, таймаут 10 с, временная папка. Подмена тела функции на `return None` проверяется отдельно для каждой функции ячейки. Проверка исключает SyntaxError как причину падения.
- Лог (фрагмент):
```
tests/test_B12a.py::test_inv_4_exit_zero_within_timeout[01] PASSED
tests/test_B12a.py::test_inv_4_exit_zero_within_timeout[02] PASSED
tests/test_B12a.py::test_inv_4_exit_zero_within_timeout[03] PASSED
tests/test_B12a.py::test_inv_4_exit_zero_within_timeout[04] PASSED
tests/test_B12a.py::test_inv_4_asserts_imports_seed_and_done_line[01] PASSED
tests/test_B12a.py::test_inv_4_asserts_imports_seed_and_done_line[02] PASSED
tests/test_B12a.py::test_inv_4_asserts_imports_seed_and_done_line[03] PASSED
tests/test_B12a.py::test_inv_4_asserts_imports_seed_and_done_line[04] PASSED
tests/test_B12a.py::test_inv_4_deterministic_two_runs[01] PASSED
tests/test_B12a.py::test_inv_4_deterministic_two_runs[02] PASSED
tests/test_B12a.py::test_inv_4_deterministic_two_runs[03] PASSED
tests/test_B12a.py::test_inv_4_deterministic_two_runs[04] PASSED
tests/test_B12a.py::test_inv_4_saved_output_equals_fresh_stdout[01] PASSED
tests/test_B12a.py::test_inv_4_saved_output_equals_fresh_stdout[02] PASSED
tests/test_B12a.py::test_inv_4_saved_output_equals_fresh_stdout[03] PASSED
tests/test_B12a.py::test_inv_4_saved_output_equals_fresh_stdout[04] PASSED
tests/test_B12a.py::test_inv_4_mutation_breaks_cell[01-percentile_ci] PASSED
tests/test_B12a.py::test_inv_4_mutation_breaks_cell[01-bootstrap_t_ci] PASSED
tests/test_B12a.py::test_inv_4_mutation_breaks_cell[02-sample_size_per_group] PASSED
tests/test_B12a.py::test_inv_4_mutation_breaks_cell[02-rejection_rate] PASSED
tests/test_B12a.py::test_inv_4_mutation_breaks_cell[03-denominator_check] PASSED
tests/test_B12a.py::test_inv_4_mutation_breaks_cell[04-n_per_group] PASSED
tests/test_B12a.py::test_inv_4_mutation_breaks_cell[04-decision_power] PASSED
```

### INV-5: числа, детекторы OLD/LINK_A/RA+RB, самопроверка детектора
- Тесты (все PASS):
  - `test_inv_5_task_review_numbers_subset[01..04]`: PASS ×4
  - `test_inv_5_task_md_numbers_subset[01..04]`: PASS ×4
  - `test_inv_5_check_details_numbers_subset_of_prefix[01,02,04]`: PASS ×3
  - `test_inv_5_no_old_numbering_in_new_md[01..04]`: PASS ×4
  - `test_inv_5_no_link_to_lesson_by_number_in_new_md[01..04]`: PASS ×4
  - `test_inv_5_no_paragraph_with_RA_and_RB[01..04]`: PASS ×4
  - `test_inv_5_detector_selfcheck`: PASS
- Интерпретация, которую я принял: «токены Ситуации до него» понимаются как весь текст check до `<details>`, включая ситуации 1…k.
- Лог (фрагмент):
```
tests/test_B12a.py::test_inv_5_task_review_numbers_subset[01] PASSED
tests/test_B12a.py::test_inv_5_task_review_numbers_subset[02] PASSED
tests/test_B12a.py::test_inv_5_task_review_numbers_subset[03] PASSED
tests/test_B12a.py::test_inv_5_task_review_numbers_subset[04] PASSED
tests/test_B12a.py::test_inv_5_task_md_numbers_subset[01] PASSED
tests/test_B12a.py::test_inv_5_task_md_numbers_subset[02] PASSED
tests/test_B12a.py::test_inv_5_task_md_numbers_subset[03] PASSED
tests/test_B12a.py::test_inv_5_task_md_numbers_subset[04] PASSED
tests/test_B12a.py::test_inv_5_check_details_numbers_subset_of_prefix[01] PASSED
tests/test_B12a.py::test_inv_5_check_details_numbers_subset_of_prefix[02] PASSED
tests/test_B12a.py::test_inv_5_check_details_numbers_subset_of_prefix[04] PASSED
tests/test_B12a.py::test_inv_5_no_old_numbering_in_new_md[01] PASSED
tests/test_B12a.py::test_inv_5_no_old_numbering_in_new_md[02] PASSED
tests/test_B12a.py::test_inv_5_no_old_numbering_in_new_md[03] PASSED
tests/test_B12a.py::test_inv_5_no_old_numbering_in_new_md[04] PASSED
tests/test_B12a.py::test_inv_5_no_link_to_lesson_by_number_in_new_md[01] PASSED
tests/test_B12a.py::test_inv_5_no_link_to_lesson_by_number_in_new_md[02] PASSED
tests/test_B12a.py::test_inv_5_no_link_to_lesson_by_number_in_new_md[03] PASSED
tests/test_B12a.py::test_inv_5_no_link_to_lesson_by_number_in_new_md[04] PASSED
tests/test_B12a.py::test_inv_5_no_paragraph_with_RA_and_RB[01] PASSED
tests/test_B12a.py::test_inv_5_no_paragraph_with_RA_and_RB[02] PASSED
tests/test_B12a.py::test_inv_5_no_paragraph_with_RA_and_RB[03] PASSED
tests/test_B12a.py::test_inv_5_no_paragraph_with_RA_and_RB[04] PASSED
tests/test_B12a.py::test_inv_5_detector_selfcheck PASSED
```

### INV-6: ADR 0013
- Тест: `test_inv_6_adr_exists_with_required_tokens` — PASS. Файл есть на REV; подстроки D1…D8, «Проверьте себя», «Задание», «<details>», «Типичная ошибка», «после итогов», «03» найдены (точное совпадение, без учёта регистра).
- Лог:
```
tests/test_B12a.py::test_inv_6_adr_exists_with_required_tokens PASSED
```

### INV-7: регрессия
- Тесты B12a (PASS):
  - `test_inv_7_frozen_files_equal_base[tests/hours_canon.py, PLAN.md, README курса, README 01/02/03/04]`: PASS ×7
  - `test_inv_7_site_build_exit_zero`: PASS (`site/build_site.py`, код 0)
- Регрессия по всему `tests/` (без test_B12a):
  - Non-slow прогон `pytest tests/ -q -m "not slow"` (включая test_B12a): 1406 passed, 2 skipped, 13 deselected.
    - 2 skipped — `pytest.skip` в test_B01 (файлы вне папки занятия; семинар без путей к данным). Не B12a.
  - Slow прогон `pytest tests/ --ignore=tests/test_B12a.py -m slow -rs`: 12 passed, 1 failed, 1310 deselected.
    - Упал `tests/test_B06c.py::test_inv_1_head_executes_without_errors_and_outputs_match_head`.
    - Ассерт: «расхождения с HEAD (4)» по П4 `practice.ipynb` (например, cell-008: `0.050` против `0.049`).
    - Коммит B12a не меняет П4 и `test_B06c.py` (в `git show --name-only 5734bee` ни одного файла П4). Причину не разбирал по заданию.
    - Не проверял, падает ли тест на `5734bee^`: для этого нужен checkout родителя, а worktree я не создавал.
- Лог (фрагмент slow-прогона):
```
.....F...
AssertionError: расхождения с HEAD (4): ... ('cell-008', 'stdout', 'Один взгляд: 0.050, каждый день: 0.219\n', 'Один взгляд: 0.049, каждый день: 0.218\n') ...
tests/test_B06c.py:321: AssertionError
1 failed, 12 passed, 1310 deselected in 819.27s (0:13:39)
exit=1
```

## Проверка детектирующей силы
- Запуск B12a-тестов против состояния без правок (`B12A_REV=5734bee^`): 32 из 33 выбранных упали (`-k "inv_2 or inv_3 or inv_4_exit or positions"`). Прошёл только `test_inv_2_03_reference_cells_and_no_check_block`. Это ожидаемо: эталонные ячейки 03 существовали до задачи.
- Во время подготовки я нашёл дефект своего теста: параметризация мутаций читала ячейки на этапе сбора, и на состоянии без правок вся коллекция падала с ошибкой. Исправлено: список функций задан в `TASK_FUNCS` и сверяется внутри теста. Сбор теперь не зависит от состояния ноутбука.

## Расхождения со спекой и решения тестера
1. INV-4 в спеке помечен `slow`. По указанию формана тесты исполнения task-ячеек сделаны быстрыми (около 1.3 с на ячейку), `slow` не ставил. Полного прогона ноутбука в спеке нет, поэтому отдельного slow-теста B12a не добавлял.
2. INV-7 в буквальной формулировке («pytest tests/ --ignore=tests/test_B12a.py (включая slow) зелёный») не выполнен из-за `test_B06c`, см. выше.
3. Не запускал `reports/tester-B12a.md`: по указанию отчёт передан текстом.

## Непокрытые инварианты
- Нет. Все семь инвариантов покрыты машинными тестами.
- Ограничение: INV-3 проверяет наличие ключевых слов, а не содержательную правильность ответа. Смысл ответов проверяется ревьюером.

## Файлы
- Тест: `/root/Hypothesis-Testing-Course/tests/test_B12a.py`
- Строка в README тестов: `/root/Hypothesis-Testing-Course/tests/README.md`
- Логи прогонов: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/run_notslow.txt` и `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/run_slow.txt`