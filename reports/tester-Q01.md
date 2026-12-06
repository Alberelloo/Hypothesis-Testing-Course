# Тест-отчёт Q01

> Отчёт перенесён форманом из финального сообщения тестера (тестер не пишет .md-отчёты).

## Сводка
- Инвариантов в спеке: 6 (INV-1…INV-6) плюс общие Q-INV-A, Q-INV-C, Q-INV-D из раздела «Цикл качества Q1» (Q-INV-B покрыт через INV-5).
- Покрыто тестами: 6 из 6, плюс Q-INV-A, C, D.
- Прошло / упало: 22 / 0 в `tests/test_Q01.py` (полный прогон); 2134 passed, 2 skipped, 43 deselected в `tests/` с `-m "not slow"`.
- Вердикт тестера: ALL_PASS

Ревизии: REV = `865ec05` (единственный коммит «Q01:», меняющий `*.ipynb`), BASE = `ed6e533` (его родитель).

## По инвариантам

### INV-1: в 16 нет вывода «эффекта нет» по пересечению алмазом линии; строка П1 дословно
- Тесты: `tests/test_Q01.py::test_inv_1_no_zero_effect_claim_from_crossing`, `::test_inv_1_single_almaz_line_equals_new_p1`, `::test_inv_1_detector_power_on_base`
- Статус: PASS
- Ключевой код:
```python
BAD_ZERO_RE = re.compile(r"(?i)(эффекта нет|нет эффекта|нет общего эффекта|эффект отсутствует)")

def _violations(nb):
    return [(cid, ln) for cid, ln in _md_lines(nb) if "пересека" in ln.lower() and BAD_ZERO_RE.search(ln)]

# test_inv_1_single_almaz_line_equals_new_p1: ровно 1 строка с «Если алмаз пересекает линию отсутствия эффекта»,
# в ячейке Ru9T-SuGEa-I, равна new из П1 (читается из specs/Q01.md), содержит 5 подстрок варианта C
# test_inv_1_detector_power_on_base: на BASE _violations → ровно 1 нарушение в Ru9T-SuGEa-I
```
- Лог (verbose, `tests/test_Q01.py`):
```
tests/test_Q01.py::test_inv_1_no_zero_effect_claim_from_crossing PASSED
tests/test_Q01.py::test_inv_1_single_almaz_line_equals_new_p1 PASSED
tests/test_Q01.py::test_inv_1_detector_power_on_base PASSED
```
- Лог на родителе (`Q01_REV=865ec05^`), сработал детектор:
```
E  AssertionError: строки с выводом «эффекта нет» по пересечению на REV=865ec05^: [('Ru9T-SuGEa-I', '    *   **Если алмаз пересекает линию отсутствия эффекта:** Общего эффекта нет, или он не статистически значим.')]
FAILED tests/test_Q01.py::test_inv_1_no_zero_effect_claim_from_crossing
E  AssertionError: строка не равна new из П1
FAILED tests/test_Q01.py::test_inv_1_single_almaz_line_equals_new_p1
```

### INV-2: запрещённые подстроки отсутствуют; строки П2–П4 на месте; числа в изменённых строках сохранены
- Тесты: `test_inv_2_forbidden_substrings_absent_on_rev`, `test_inv_2_new_lines_present_for_p2_p3_p4`, `test_inv_2_numeric_tokens_preserved_in_changed_lines` (Q-INV-C), `test_inv_2_detector_power_on_base`
- Статус: PASS
- Ключевой код:
```python
FORBIDDEN_SUBSTR = ("такой же или меньшей вероятност", "эффект препарата", "та же дисперсия, что в интервале предсказания")
NUM_RE = re.compile(r"\d+(?:\.\d+)?")
# new-строки читаются из specs/Q01.md по шаблону r"^- new: `(.*)`$" (4 штуки, П1…П4)
assert Counter(NUM_RE.findall(old)) == Counter(NUM_RE.findall(new))   # по 4 изменённым строкам
```
- Лог (PASS):
```
tests/test_Q01.py::test_inv_2_forbidden_substrings_absent_on_rev PASSED
tests/test_Q01.py::test_inv_2_new_lines_present_for_p2_p3_p4 PASSED
tests/test_Q01.py::test_inv_2_numeric_tokens_preserved_in_changed_lines PASSED
tests/test_Q01.py::test_inv_2_detector_power_on_base PASSED
```
- Лог на родителе:
```
E  AssertionError: запрещённые подстроки на REV=865ec05^: {'такой же или меньшей вероятност': [...], 'эффект препарата': [...], 'та же дисперсия, что в интервале предсказания': [...]}
E  AssertionError: в ячейке Ru9T-SuGEa-I нет строки new: '    *   **Ось X:** Показывает ... оценку эффекта A/B-теста ...'
E  AssertionError: изменённых строк: 0, ожидалось 4
```

### INV-3: нумерация «Дополнительных материалов» README 16 — 1…6; URL те же; остальной README побайтно
- Тесты: `test_inv_3_readme_numbering_is_1_to_6`, `test_inv_3_readme_urls_same_order_as_base`, `test_inv_3_readme_rest_unchanged_except_numbers`, `test_inv_3_detector_power_on_base`
- Статус: PASS
- Ключевой код:
```python
ITEM_RE = re.compile(r"^(\d+)\. ")
# _readme_split: строки до «### Дополнительные материалы», раздел (до следующего заголовка), хвост
assert _items(section) == [1, 2, 3, 4, 5, 6]
assert head_r == head_b and tail_r == tail_b   # побайтно вне раздела
```
- Лог (PASS):
```
tests/test_Q01.py::test_inv_3_readme_numbering_is_1_to_6 PASSED
tests/test_Q01.py::test_inv_3_readme_urls_same_order_as_base PASSED
tests/test_Q01.py::test_inv_3_readme_rest_unchanged_except_numbers PASSED
tests/test_Q01.py::test_inv_3_detector_power_on_base PASSED
```
- Лог на родителе:
```
E  AssertionError: нумерация на REV: [1, 2, 3, 2, 3, 5]
E  assert [1, 2, 3, 2, 3, 5] == [1, 2, 3, 4, 5, 6]
```

### INV-4: побайтная неизменность код-ячеек; ровно 3 изменённые markdown-ячейки (2/1/1 строки); numstat 4/4
- Тесты: `test_inv_4_ids_and_cell_order_same_as_base`, `test_inv_4_code_cells_equal_base_as_dict` (Q-INV-D внутри 16), `test_inv_4_changed_markdown_cells_are_exactly_three_with_expected_line_counts`, `test_inv_4_notebook_metadata_equal_base`, `test_inv_4_numstat_is_4_4`
- Статус: PASS
- Ключевой код:
```python
assert changed == {ID_ALMAZ: 2, ID_FISHER: 1, ID_PRIOR: 1}   # по строкам, при равном числе строк в ячейке
out = _git("diff", "--numstat", BASE, REV, "--", NB16).strip()
assert out.split("\t")[:2] == ["4", "4"]
```
- Лог (PASS):
```
tests/test_Q01.py::test_inv_4_ids_and_cell_order_same_as_base PASSED
tests/test_Q01.py::test_inv_4_code_cells_equal_base_as_dict PASSED
tests/test_Q01.py::test_inv_4_changed_markdown_cells_are_exactly_three_with_expected_line_counts PASSED
tests/test_Q01.py::test_inv_4_notebook_metadata_equal_base PASSED
tests/test_Q01.py::test_inv_4_numstat_is_4_4 PASSED
```
- Лог на родителе (падают только сравнения с REV, как и ожидалось):
```
E  AssertionError: изменённые markdown-ячейки: []
E  assert set() == {'Q_KhgE4I1D-...10d-prior-md'}
FAILED tests/test_Q01.py::test_inv_4_numstat_is_4_4 - AssertionError: numstat...
```

### INV-5: файлы коммитов «Q01:» в белом списке; банк не изменён; первая ссылка вопроса 2 банка — на 16
- Тесты: `test_inv_5_commit_files_within_whitelist`, `test_inv_5_bank_question2_first_link_is_16`
- Статус: PASS
- Ключевой код:
```python
ALLOWED_FILES = {NB16, README16, "IMPROVEMENT-BACKLOG.md"}; ALLOWED_PREFIXES = ("specs/", "reports/", "docs/", "tests/")
assert "/16.%20" in link.group(1)   # первая ссылка после «**Где разобрано:**» в блоке «## Вопрос 2»
assert _bytes(REV, BANK6) == _bytes(BASE, BANK6)
```
- Лог (PASS):
```
tests/test_Q01.py::test_inv_5_commit_files_within_whitelist PASSED
tests/test_Q01.py::test_inv_5_bank_question2_first_link_is_16 PASSED
```
- Файлы коммита: `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`, `reports/coder-Q01.md`, `specs/Q01.md`, README 16, lecture 16. Банка нет.

### INV-6: сборка сайта и регрессионный набор возвращают 0
- Тесты: `test_inv_6_build_site_exit_zero` (не slow), `test_inv_6_regression_files_not_slow_exit_zero` (помечен `slow`, ≈14 мин)
- Статус: PASS (оба)
- Лог (PASS):
```
tests/test_Q01.py::test_inv_6_build_site_exit_zero PASSED
tests/test_Q01.py::test_inv_6_regression_files_not_slow_exit_zero PASSED
```
- Регрессия: nested `pytest` по B04, B01, B03, B06b, B10d, B10d2, B12bank, B29 с `-m "not slow"` — код 0. Полный not-slow прогон корпуса тоже зелёный (см. ниже).

### Q-INV-A: часы, паспорта, hours_canon не меняются
- Тест: `test_qinv_a_hours_and_passports_untouched`
- Статус: PASS
- Проверка: в файлах коммитов нет `tests/hours_canon.py`, `PLAN.md`, README курса; паспорт README 16 (строки до «Дополнительных материалов») побайтно как BASE.
- Лог: `tests/test_Q01.py::test_qinv_a_hours_and_passports_untouched PASSED`

### Q-INV-C: числа в тексте по значению
- Проверяется внутри `test_inv_2_numeric_tokens_preserved_in_changed_lines`. Новых чисел нет, мультимножества токенов совпадают (единственные числа 0.05 и 0.9 в П3 сохранены). Числа из выводов ячеек не менялись, сверки с выводами не требуется.

### Q-INV-D: код-ячейки 03/07/12/15 и П1–П4 побайтно как BASE
- Тест: `test_qinv_d_other_core_notebooks_code_cells_unchanged`
- Статус: PASS. Проверено по всем ноутбукам обоих курсов в папках 03., 07., 12., 15., П1–П4 (не менее 8 файлов).
- Лог: `tests/test_Q01.py::test_qinv_d_other_core_notebooks_code_cells_unchanged PASSED`

## Детектирующая сила (Q01_REV=865ec05^, not slow)
```
8 failed, 13 passed, 1 deselected in 3.22s
FAILED test_inv_1_no_zero_effect_claim_from_crossing
FAILED test_inv_1_single_almaz_line_equals_new_p1
FAILED test_inv_2_forbidden_substrings_absent_on_rev
FAILED test_inv_2_new_lines_present_for_p2_p3_p4
FAILED test_inv_2_numeric_tokens_preserved_in_changed_lines
FAILED test_inv_3_readme_numbering_is_1_to_6
FAILED test_inv_4_changed_markdown_cells_are_exactly_three_with_expected_line_counts
FAILED test_inv_4_numstat_is_4_4
```
Самопроверки детекторов на BASE (`*_detector_power_on_base`) проходят, так как проверяют сам BASE. Тесты, которые не зависят от REV (белый список, банк, Q-INV-D, сборка), на родителе проходят ожидаемо.

## Непокрытые инварианты
- Нет. Замечания:
  - Регрессионный nested-прогон (INV-6) помечен `slow` и занимает ≈14 мин. Его выполнение проверено в собственном прогоне файла. В полном not-slow прогоне он не участвует, но сами регрессионные файлы там запущены.
  - Q-INV-C проверяется только в части «новых чисел нет»: сверки с выводами ячеек не нужно, так как код-ячейки и выводы не менялись.
  - Q-INV-A проверяется через список файлов коммита и побайтное равенство паспорта; часы в шапках ноутбуков не сверялись отдельно, поскольку коммит не трогает ни одну их шапку.

## Полный лог прогона

Файл `tests/test_Q01.py` (`.venv-tests/bin/pytest tests/test_Q01.py -v`):
```
tests/test_Q01.py::test_inv_1_no_zero_effect_claim_from_crossing PASSED
tests/test_Q01.py::test_inv_1_single_almaz_line_equals_new_p1 PASSED
tests/test_Q01.py::test_inv_1_detector_power_on_base PASSED
tests/test_Q01.py::test_inv_2_forbidden_substrings_absent_on_rev PASSED
tests/test_Q01.py::test_inv_2_new_lines_present_for_p2_p3_p4 PASSED
tests/test_Q01.py::test_inv_2_numeric_tokens_preserved_in_changed_lines PASSED
tests/test_Q01.py::test_inv_2_detector_power_on_base PASSED
tests/test_Q01.py::test_inv_3_readme_numbering_is_1_to_6 PASSED
tests/test_Q01.py::test_inv_3_readme_urls_same_order_as_base PASSED
tests/test_Q01.py::test_inv_3_readme_rest_unchanged_except_numbers PASSED
tests/test_Q01.py::test_inv_3_detector_power_on_base PASSED
tests/test_Q01.py::test_inv_4_ids_and_cell_order_same_as_base PASSED
tests/test_Q01.py::test_inv_4_code_cells_equal_base_as_dict PASSED
tests/test_Q01.py::test_inv_4_changed_markdown_cells_are_exactly_three_with_expected_line_counts PASSED
tests/test_Q01.py::test_inv_4_notebook_metadata_equal_base PASSED
tests/test_Q01.py::test_inv_4_numstat_is_4_4 PASSED
tests/test_Q01.py::test_inv_5_commit_files_within_whitelist PASSED
tests/test_Q01.py::test_inv_5_bank_question2_first_link_is_16 PASSED
tests/test_Q01.py::test_qinv_a_hours_and_passports_untouched PASSED
tests/test_Q01.py::test_qinv_d_other_core_notebooks_code_cells_unchanged PASSED
tests/test_Q01.py::test_inv_6_build_site_exit_zero PASSED
tests/test_Q01.py::test_inv_6_regression_files_not_slow_exit_zero PASSED

======================== 22 passed in 862.91s (0:14:22) ========================
```

Полный not-slow прогон `.venv-tests/bin/pytest tests/ -q -m "not slow"`:
```
2134 passed, 2 skipped, 43 deselected in 1448.81s (0:24:08)   EXIT=0
```

## Файлы и изменения
- Создан: `/root/Hypothesis-Testing-Course/tests/test_Q01.py`
- Изменён: `/root/Hypothesis-Testing-Course/tests/README.md` (одна строка в «Что уже есть»)
- Коммитов не делалось. `git status`: `M tests/README.md`, `?? tests/test_Q01.py`.
- Логи прогонов лежат в `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q01_own.log`, `.../q01_base.log`, `.../q01_full.log`.
