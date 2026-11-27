# Тест-отчёт B05

> Отчёт возвращён тестером текстом (субагент отказался создавать `.md`-файл из-за общего правила
> своей сессии); перенесён форманом без изменения сути. Полный код каждого теста —
> в `tests/test_B05.py` (имена функций указаны ниже). Черновик полного лога:
> scratchpad-файл `full-run.log` текущей сессии.

## Сводка
- Инвариантов в спеке: 7 (INV-1…INV-7)
- Покрыто тестами: 7 (19 тестов в `tests/test_B05.py`)
- Прошло / упало: 19 / 0 (быстрых 17, медленных `slow` 2)
- Полный корпус `.venv-tests/bin/pytest tests/ -q`: 619 passed, 2 skipped, exit 0 (пропуски не из B05)
- Вердикт тестера: **ALL_PASS**

## Изменённые файлы
- `tests/test_B05.py` (новый)
- `tests/test_B02.py`: `TARGET["10"]` `("Futility", "🛠", 1.5, [])` → `("Futility", "✅", 1.5, [])` —
  законное изменение ожидаемого состояния по B05 (статус 10 ✅ на HEAD в PLAN.md, README курса,
  README занятия; часы и «опирается на» совпадают с паспортом), не ослабление.
- `tests/README.md`: строка про `test_B05.py` в «Что уже есть».

## Отклонения и решения тестера
1. `ALLOWED` (исключения INV-1) пуст: на HEAD 78 контролируемых чисел, без исключений ненайденных 0.
2. Детектор INV-1: на `c84aa6c^` ненайденных чисел 30, на HEAD 0.
3. Из `text/html` вырезаются `<script>`; `text/plain` у `FigureWidget`/`Figure` (repr данных) не берётся.
4. Слабое место: для целых чисел с `%` допуск по спеке 0,5 («5%» совпадёт с [4,5; 5,5]).
5. INV-2 строже буквы спеки: блок «Какое θ подставить» обязан существовать; ни одно предложение
   с θ=0 во всём markdown не содержит «редко останавливает/консерватив/осторожн» (иначе §4.5
   родителя не ловится).
6. INV-3 берёт `R`, `fut_R`/`eff_R` из ячейки `code-inflation` (без повторного вызова, −60 с).
7. Быстрые тесты INV-2/4/5/6 исполняют core-ячейки без `code-inflation`; полный набор —
   в `test_inv_3_code_inflation_factor_and_simulation` и INV-6.
8. Сеть блокируется через `sitecustomize` в `PYTHONPATH`: для core-runner проверено
   (`import plotly` → ImportError, внешний connect → OSError, loopback работает); для ядра
   nbclient отдельно не проверялось.
9. PLAN.md берётся из корня репозитория (в спеке путь указан внутри папки курса — опечатка спеки).
10. `specs/B05.md` и `reports/coder-B05.md` — разрешённые учётные файлы для INV-7.
11. Вне тестов: «очень консервативен» для PPoS при θ₀=0 и «консервативно рано» для β(t) с ρ=3
    к CP при θ=0 не относятся; числа подписи анимации «масса 1,00→0,97…» стоят в LaTeX без `\approx`
    и INV-1 не контролируются.

## По инвариантам

### INV-1: каждое контролируемое число markdown есть в выводах
- Тесты: `test_inv_1_markdown_numbers_found_in_outputs_on_head`,
  `test_inv_1_allowed_exceptions_are_minimal_and_documented`,
  `test_inv_1_detector_finds_mismatches_on_parent_of_b05`
- Статус: PASS
- Лог:
```
tests/test_B05.py::test_inv_1_markdown_numbers_found_in_outputs_on_head PASSED
tests/test_B05.py::test_inv_1_allowed_exceptions_are_minimal_and_documented PASSED
tests/test_B05.py::test_inv_1_detector_finds_mismatches_on_parent_of_b05
родитель c84aa6c^: ненайденных чисел = 30; примеры: [('6_EN73xFVmBi', '0.78', 0.78, 2), ('md-031', '0.005', 0.005, 3), ('md-031', '1.74', 1.74, 2), ('md-031', '78,5', 78.5, 1), ('md-031', '78,1', 78.1, 1), ('md-031', '74,3', 74.3, 1), ('md-031', '40,8', 40.8, 1), ('md-031', '19,4', 19.4, 1)]
PASSED
```
- Доп. проверка: на HEAD 78 чисел, все найдены (49 точно, 24 доля↔процент, 5 только через проценты).

### INV-2: CP возрастает по θ, текст это не отрицает
- Тесты: `test_inv_2_markdown_theta0_cp_is_aggressive_not_conservative`,
  `test_inv_2_conditional_power_strictly_increasing_in_theta` (сетка z∈{−1,0,1,2}, t∈{0.3,0.5,0.8})
- Статус: PASS
- Лог:
```
tests/test_B05.py::test_inv_2_markdown_theta0_cp_is_aggressive_not_conservative PASSED
tests/test_B05.py::test_inv_2_conditional_power_strictly_increasing_in_theta PASSED
```
- Контроль на родителе: ловится md-008 («θ=0 … консервативно, редко останавливает») и md-031
  («θ=0 даёт слишком осторожное правило…»).

### INV-3: нет безусловной «гарантии β»
- Тесты: `test_inv_3_markdown_no_unconditional_beta_guarantee`,
  `test_inv_3_markdown_has_inflation_cell_with_R_and_gap`,
  `test_inv_3_code_inflation_factor_and_simulation` (slow: R > 1; |f_K − e_K| < 0.02; мощность ≥ 0.80 − 3·SE)
- Статус: PASS
- Лог:
```
tests/test_B05.py::test_inv_3_markdown_no_unconditional_beta_guarantee PASSED
tests/test_B05.py::test_inv_3_markdown_has_inflation_cell_with_R_and_gap PASSED
tests/test_B05.py::test_inv_3_code_inflation_factor_and_simulation PASSED [ 50%]
```
- Контроль на родителе: 10 безусловных формулировок; ячейки «инфляц+R+зазор» нет.

### INV-4: ползунки живые
- Тесты: `test_inv_4_every_interact_slider_is_used_in_function_body`,
  `test_inv_4_no_sigma_mde_sliders_and_signature_clean_by_ast`,
  `test_inv_4_compare_methods_signature_clean_and_K_changes_result`
- Статус: PASS
- Лог:
```
tests/test_B05.py::test_inv_4_every_interact_slider_is_used_in_function_body PASSED
tests/test_B05.py::test_inv_4_no_sigma_mde_sliders_and_signature_clean_by_ast PASSED
tests/test_B05.py::test_inv_4_compare_methods_signature_clean_and_K_changes_result PASSED
```

### INV-5: Design корректен
- Тесты: `test_inv_5_design_n_max_formula_and_scaling` (n_max = 2σ²(z₀.₉₅+z₀.₈)²/MDE², масштаб σ² и
  MDE⁻², K = len(t)), `test_inv_5_printed_n_max_in_outputs` (1237 / 1236.5 в выводе `code-003`)
- Статус: PASS (последний assert первого теста тавтологичен при `has_K=False`)
- Лог:
```
tests/test_B05.py::test_inv_5_design_n_max_formula_and_scaling PASSED
tests/test_B05.py::test_inv_5_printed_n_max_in_outputs PASSED
```

### INV-6: ноутбук исполняется; core-ячейки без plotly/ipywidgets/сети
- Тесты: `test_inv_6_core_tags_cover_required_functions_and_no_drawing`,
  `test_inv_6_core_cells_run_without_plotly_widgets_network`,
  `test_inv_6_notebook_executes_end_to_end` (slow, nbclient, timeout 1800 с, сеть заблокирована)
- Статус: PASS
- Лог:
```
tests/test_B05.py::test_inv_6_core_tags_cover_required_functions_and_no_drawing PASSED
tests/test_B05.py::test_inv_6_core_cells_run_without_plotly_widgets_network PASSED
tests/test_B05.py::test_inv_3_code_inflation_factor_and_simulation PASSED [ 50%]
tests/test_B05.py::test_inv_6_notebook_executes_end_to_end PASSED        [100%]
================= 2 passed, 17 deselected in 633.92s (0:10:33) =================
```

### INV-7: границы и статус
- Тесты: `test_inv_7_b05_commits_touch_only_allowed_files` (по коммитам «B05:»),
  `test_inv_7_status_10_same_in_three_places_and_done`,
  `test_inv_7_test_b02_target_for_10_matches_done_state`
- Статус: PASS
- Лог:
```
tests/test_B05.py::test_inv_7_b05_commits_touch_only_allowed_files PASSED
tests/test_B05.py::test_inv_7_status_10_same_in_three_places_and_done PASSED
tests/test_B05.py::test_inv_7_test_b02_target_for_10_matches_done_state PASSED
```

## Непокрытые инварианты
Нет. Ограничения: INV-1 не видит числа внутри LaTeX без `≈`; допуск 0,5 для целых с `%`;
текстовые проверки INV-2/3 — регэкспы (синонимы вне списка не ловятся); блокировка сети
в ядре nbclient отдельно не проверялась.

## Полный лог прогона
```
======================= 17 passed, 2 deselected in 7.95s =======================   (быстрые)
================= 2 passed, 17 deselected in 633.92s (0:10:33) =================  (slow)
pytest tests/ -q: 619 passed, 2 skipped in 611.25s, exit 0
```
