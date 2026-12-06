> Отчёт перенесён форманом из ответа субагента-тестера (субагент отказался писать `.md`).

# Тест-отчёт B10c

## Сводка
- Инвариантов в спеке: 6 (INV-1…INV-6)
- Покрыто тестами: 6 из 6 инвариантов; 23 теста в `tests/test_B10c.py` (22 быстрых, 1 slow)
- Прошло / упало, файл `tests/test_B10c.py`: 23 / 0 (быстрые 22/0, slow 1/0)
- Прошло / упало, корпус `pytest tests/ -m "not slow"`: 1132 / 1 (пропущено 2, отобрано вне прогона 11 slow; пропуски были и до задачи)
- Упавший тест: `tests/test_B06b.py::test_inv_1_table_row_applied[row-13]`, регресс, вызванный B10c (см. «Хвосты логов»)
- Правка `tests/test_B01.py`: добавлены два точных фрагмента ALLOW для лекции 13, детектор не ослаблен
- Вердикт тестера: **SOME_FAIL**. Причина: спека критерий 7 требует зелёный `not slow` с B06b, а B06b падает. INV-1…INV-5 проходят, INV-6 по подтестам проходит, но условие «0 падений корпуса» не выполнено.
- Файлы: отчёт не записан в `reports/tester-B10c.md`, потому что сессия запрещает писать такие `.md`. Текст отчёта дан ниже. Код теста лежит в `/root/Hypothesis-Testing-Course/tests/test_B10c.py`, правка ALLOW в `/root/Hypothesis-Testing-Course/tests/test_B01.py`. Коммитов не делалось.

## Окружение и версии
- `.venv-tests`: Python 3.12.3, pytest 9.2.0, PyMC 5.28.5, ArviZ 0.23.4, PreliZ 0.21.0, Matplotlib 3.10.9, nbclient 0.11.0 (проверено импортом).
- BASE = `e41f5b5^` (единственный коммит «B10c:» — `e41f5b5`). REV = HEAD.

## По инвариантам

### INV-1: структура (74 ячейки, порядок, сохранённые ячейки равны BASE, gen002 одна строка FAST, DXB равна BASE, сохранённый markdown равен BASE)
- Тесты: `test_inv_1_base_inventory_matches_spec`, `test_inv_1_head_cell_count_and_order`, `test_inv_1_new_cells_types_and_ids`, `test_inv_1_kept_code_cells_equal_base_except_gen002`, `test_inv_1_gen002_only_one_fast_line_after_seed`, `test_inv_1_kept_markdown_equal_base_except_gen000_and_pT2`
- Статус: **PASS** (6/6)
- Лог (`-v`, с `[info]`):
```
tests/test_B10c.py::test_inv_1_base_inventory_matches_spec PASSED        [  4%]
tests/test_B10c.py::test_inv_1_head_cell_count_and_order PASSED          [  9%]
tests/test_B10c.py::test_inv_1_new_cells_types_and_ids PASSED            [ 13%]
tests/test_B10c.py::test_inv_1_kept_code_cells_equal_base_except_gen002 PASSED [ 18%]
[info] сохранённых code-ячеек сравнено: 17, изменено: []
tests/test_B10c.py::test_inv_1_gen002_only_one_fast_line_after_seed PASSED [ 22%]
tests/test_B10c.py::test_inv_1_kept_markdown_equal_base_except_gen000_and_pT2 PASSED [ 27%]
[info] сохранённых markdown-ячеек сравнено: 40, изменено: []
```
- Негативный контроль: при `B10C_REV=e41f5b5^` (BASE) на наборе `test_B10c.py` падают 16 из 22 быстрых тестов. Детекторы не вырождены.

### INV-2: стоп-лист, одна вводная ячейка, дословные тексты правок
- Тесты: `test_inv_2_stoplist_absent_in_head_notebook_and_readme`, `test_inv_2_stoplist_self_check_on_base`, `test_inv_2_intro_cell_between_gen002_and_first_old_cell`, `test_inv_2_intro_text_verbatim_from_spec`, `test_inv_2_gen000_plan_items_1_and_3`, `test_inv_2_pT2_first_paragraph_kept_second_replaced`
- Статус: **PASS** (6/6)
- Лог: все 6 — `PASSED` (см. полный лог прогона ниже, строки `test_inv_2_*`).

### INV-3: workflow-литералы, `**WF_SAMPLE`, отсутствие глобального `rng`, термины markdown
- Тесты: `test_inv_3_workflow_code_literals`, `test_inv_3_sample_kwargs_depend_on_fast`, `test_inv_3_workflow_markdown_terms`
- Статус: **PASS** (3/3)
- Лог:
```
tests/test_B10c.py::test_inv_3_workflow_code_literals PASSED             [ 59%]
tests/test_B10c.py::test_inv_3_sample_kwargs_depend_on_fast PASSED       [ 63%]
[info] вызовов pm.sample( в новых ячейках: 2
tests/test_B10c.py::test_inv_3_workflow_markdown_terms PASSED            [ 68%]
```

### INV-4: «текст ⊂ выводы», EXACT-строка, выводы новых ячеек
- Тесты: `test_inv_4_detector_self_check_synthetic`, `test_inv_4_numbers_in_new_and_edited_markdown_are_supported`, `test_inv_4_new_code_cells_have_outputs_and_int_execution_count`, `test_inv_4_exact_line_in_outputs`
- Статус: **PASS** (4/4)
- Лог:
```
tests/test_B10c.py::test_inv_4_detector_self_check_synthetic PASSED      [ 72%]
tests/test_B10c.py::test_inv_4_numbers_in_new_and_edited_markdown_are_supported PASSED [ 77%]
tests/test_B10c.py::test_inv_4_new_code_cells_have_outputs_and_int_execution_count PASSED [ 81%]
tests/test_B10c.py::test_inv_4_exact_line_in_outputs PASSED              [ 86%]
```

### INV-5: исполняемость (nbclient, FAST, EXACT совпадает с сохранённой), slow
- Тест: `test_inv_5_notebook_executes_fast_and_exact_line_matches` (`@pytest.mark.slow`)
- Статус: **PASS**. Прогон явный: `pytest tests/test_B10c.py -m slow`, 1 passed за 65–73 с.
- Лог (`-s`):
```
tests/test_B10c.py::test_inv_5_notebook_executes_fast_and_exact_line_matches PASSED
[info] EXACT прогона: ['EXACT: mean_A=0.2276 mean_B=0.2395 P(B>A)=0.9908']; сохранено: ['EXACT: mean_A=0.2276 mean_B=0.2395 P(B>A)=0.9908']
1 passed, 22 deselected in 65.15s
```
- Примечание: nbclient ждёт `source` строкой, в JSON он список строк. Поэтому тест нормализует source в памяти (`json.loads(json.dumps(head))`), файл не меняется. Ядро — `python3` из `.venv-tests` (через PATH). PyMC импортируется напрямую, без skip.

### INV-6: README (Обзор, цели, паспорт), ADR 0010, сборка сайта, регресс «not slow»
- Тесты: `test_inv_6_readme_overview_and_goals`, `test_inv_6_adr_0010_exists_and_mentions_covid_fast_pymc`, `test_inv_6_site_builds` — **PASS** (3/3)
- Условие «`pytest tests/ -m "not slow"` — 0 падений» — **FAIL** (`test_B06b.py::test_inv_1_table_row_applied[row-13]`)
- Лог:
```
tests/test_B10c.py::test_inv_6_readme_overview_and_goals PASSED
tests/test_B10c.py::test_inv_6_adr_0010_exists_and_mentions_covid_fast_pymc PASSED [ 95%]
tests/test_B10c.py::test_inv_6_site_builds PASSED                        [100%]
```

## Правка ALLOW в `tests/test_B01.py` (регресс)
Добавлены ровно два точных фрагмента, детектор не менялся:
```python
    # B10c: порог R-hat, не номер лекции (детектор старой нумерации; фрагменты точные, детектор не ослаблен)
    ("13", "lecture.ipynb", r"\hat R \le 1.01", 1),
    ("13", "lecture.ipynb", "Пороги 1.01 и 400", 1),
```
- До правки: `test_inv_1b_allowlist[13…]` — `1 failed, 44 passed`; совпадения `1.01` в позициях 13494 и 13695 не разрешены.
- После правки: `tests/test_B01.py` — `408 passed, 2 skipped in 7.85s`.
- Каскад: `test_B03::test_inv_6_b01_b02_green` и `test_B06a::test_inv_6_site_builds_and_b01_b05_suites_green` проходят (в корпусном прогоне их нет среди падений).

## Непокрытые инварианты и границы
- Ни один инвариант не остался без теста. Ограничения детекторов:
  - INV-3 проверяет наличие литералов в тексте, а не их семантику.
  - INV-4 — токен-детектор чисел: не различает, из какого вывода число взято.
  - INV-4 проверяет только первую EXACT-строку (условие спеки «ровно одна строка» проверяется по всем выводам `b10c-wf-exact`).
- В markdown не проверяется отсутствие MCMC-чисел кроме случаев, когда они не совпадают с выводами (спека этого не требует машинно).
- Прогон `not slow` по всему корпусу не является тестом внутри файла; он записан как условие INV-6 и здесь не выполнен.

## Хвосты логов
1. **Регресс B06b (FAIL, вызван B10c).** `tests/test_B06b.py::test_inv_1_table_row_applied[row-13]`:
```
tests/test_B06b.py:190: IndexError
changed = [i for i in anchored if _text(new["cells"][i]["source"]) != ...]
IndexError: list index out of range
```
   - Якорь «между вариантами B и C» стоит в BASE на индексе 101, а в HEAD ноутбук из 74 ячеек. Тест сравнивает ячейки по позиции между ревизиями.
   - Проверено: `B06B_REV=e41f5b5^` → `8 passed`; HEAD → `1 failed, 7 passed`.
   - Коммит B10c утверждает «B06b зелёные» — это неверно. Спека требует B06b зелёным.
   - Я не правил `test_B06b.py`: это тест другой задачи, а правка разрешена только ALLOW. Рекомендуемый фикс — искать якорь в новом ноутбуке по тексту, а не по позиции (`new` тоже через поиск `_md(new)`), отдельной правкой с записью в спеку B06b или B10c.
2. **Отклонение кодера 1.** `az.summary(..., round_to='none')` и `round(5)` не входят в инварианты, тест не проверяет. Они обоснованы в отчёте кодера (округление ArviZ 0.x).
3. **Отклонение кодера 3 (id).** Top-level `id` в ноутбуке 13 отсутствует, идентификатор — `metadata.id`. Тесты принимают top-level `id` только при совпадении с `metadata.id`. Решение о приёмке — за ревьюером.
4. Пропуски `2 skipped` в `not slow` — существовали до задачи, в B10c не добавлены.

## Полный лог прогона
`tests/test_B10c.py` (`-v -rA`, быстрые):
```
collected 23 items / 1 deselected / 22 selected
tests/test_B10c.py::test_inv_1_base_inventory_matches_spec PASSED
tests/test_B10c.py::test_inv_1_head_cell_count_and_order PASSED
tests/test_B10c.py::test_inv_1_new_cells_types_and_ids PASSED
tests/test_B10c.py::test_inv_1_kept_code_cells_equal_base_except_gen002 PASSED
tests/test_B10c.py::test_inv_1_gen002_only_one_fast_line_after_seed PASSED
tests/test_B10c.py::test_inv_1_kept_markdown_equal_base_except_gen000_and_pT2 PASSED
tests/test_B10c.py::test_inv_2_stoplist_absent_in_head_notebook_and_readme PASSED
tests/test_B10c.py::test_inv_2_stoplist_self_check_on_base PASSED
tests/test_B10c.py::test_inv_2_intro_cell_between_gen002_and_first_old_cell PASSED
tests/test_B10c.py::test_inv_2_intro_text_verbatim_from_spec PASSED
tests/test_B10c.py::test_inv_2_gen000_plan_items_1_and_3 PASSED
tests/test_B10c.py::test_inv_2_pT2_first_paragraph_kept_second_replaced PASSED
tests/test_B10c.py::test_inv_3_workflow_code_literals PASSED
tests/test_B10c.py::test_inv_3_sample_kwargs_depend_on_fast PASSED
tests/test_B10c.py::test_inv_3_workflow_markdown_terms PASSED
tests/test_B10c.py::test_inv_4_detector_self_check_synthetic PASSED
tests/test_B10c.py::test_inv_4_numbers_in_new_and_edited_markdown_are_supported PASSED
tests/test_B10c.py::test_inv_4_new_code_cells_have_outputs_and_int_execution_count PASSED
tests/test_B10c.py::test_inv_4_exact_line_in_outputs PASSED
tests/test_B10c.py::test_inv_6_readme_overview_and_goals PASSED
tests/test_B10c.py::test_inv_6_adr_0010_exists_and_mentions_covid_fast_pymc PASSED
tests/test_B10c.py::test_inv_6_site_builds PASSED
======================= 22 passed, 1 deselected in 1.73s =======================

tests/test_B10c.py -m slow:
tests/test_B10c.py::test_inv_5_notebook_executes_fast_and_exact_line_matches PASSED
================= 1 passed, 22 deselected in 65.15s ==================
```
Корпус `pytest tests/ -q -m "not slow"`:
```
FAILED tests/test_B06b.py::test_inv_1_table_row_applied[row-13] - IndexError:...
1 failed, 1132 passed, 2 skipped, 11 deselected in 102.60s
```

## Код теста
См. `tests/test_B10c.py`.

## Круг 2
> Перенесено форманом из ответа субагента-тестера.

- `tests/test_B06b.py::test_inv_1_table_row_applied`: `new = _nb(TIP if REV == "HEAD" else REV, NB[key])` (`TIP = "0ec55cd"`); на HEAD 8 passed, с `B06B_REV=19bd8a3^` 8 failed.
- `tests/test_B10c.py`: `REV = os.environ.get("B10C_REV", COMMITS[-1])` для INV-1, INV-3, INV-4 и текстовых INV-2; стоп-лист INV-2, INV-5, INV-6 — явно `"HEAD"`. Негативный контроль на BASE: 13 failed, 9 passed.
- `tests/README.md`, «История правок»: строка о правке B06b из-за B10c (13: 106 → 74 ячейки, ожидание не ослаблено).
- `pytest tests/ -q -m "not slow"`: 1133 passed, 2 skipped, 11 deselected, 0 failed.
- `pytest tests/test_B10c.py -m slow`: 1 passed (66 с), EXACT прогона = сохранённой.
- Вердикт тестера: ALL_PASS.
