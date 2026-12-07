# Отчёт тестера AI-23 (+ AI-22d)

Составлен ревьюером по поручению формана (тесты написаны кодером; здесь сопоставление и прогон).
Коммиты: `f355c22` (AI-23), `d58c42e` (AI-23, восстановление строки AI-10 в PROGRESS), `561cbf7` (AI-22d, `tables_for`),
`a602059` (AI-22d, границы правок). Рабочий каталог `/root/hyp-ai-impl`, ветка `feat/ai-impl`,
python `/root/Hypothesis-Testing-Course/.venv-tests/bin/python`.

## Прогоны

```
pytest -v tests/test_AI_23*.py tests/test_AI_22*.py      → 68 passed in 35.43s
pytest -q -m "not slow" tests/test_AI_core_untouched.py tests/test_meta_structure.py → 126 passed in 5.66s
git diff --name-status d74dd70..HEAD -- tests/ | grep -v '^A'  → пусто (INV-6)
git show --stat f355c22 561cbf7 a602059 d58c42e              → П5 и его data/ не затронуты
```

`test_icc_control_bias_negligible_on_p5_params` (вывод `-s`):
`bias = -0.000074, upper = 0.002520, mean tol = 0.048075`.

## Инварианты → тесты

| Инвариант / критерий | Тест | Статус |
|---|---|---|
| INV-23-1 (крит. 1: словарь, единицы; README = pack.toml) | `test_AI_23_pack.py::test_inv_23_1_dictionary_and_units` | PASS |
| INV-23-2 (крит. 2: умолчания = константы П5; пороги ∈ литералы `check_scenario/analyze/wilson`; коридор = точка, DL-09) | `test_AI_23_pack.py::test_inv_23_2_params_match_p5` | PASS |
| INV-23-3 (крит. 3: столбцы П5 на зерне 1, `orders_pre` только при true, ENG-5 на 1…5) | `test_AI_23_scenario.py::test_inv_23_3_schema_seed_1`, `::test_inv_23_3_unique_keys_seeds_1_5` | PASS |
| крит. 3 (а) — DL-10: при true данные П5 и истина (кроме `pre_*`) побайтно/точно те же, зёрна 1…5 | `::test_inv_23_3a_pre_period_does_not_shift_p5_data` | PASS |
| крит. 3 (б) — детерминизм трёх CSV в двух процессах (PYTHONHASHSEED 0/1) | `::test_inv_23_3b_pre_period_deterministic_across_processes` | PASS |
| крит. 3 (в) — PRE проходит на 1…20 | `::test_inv_23_3c_pre_check_passes_seeds_1_20` | PASS |
| крит. 3 (г) — PRE падает при перестановке `store_id` в `orders_pre` (rng 0), 1…20 | `::test_inv_23_3d_pre_check_fails_on_permuted_stores` | PASS |
| INV-23-4 (крит. 4: `allowed_breakages == []`, потоки ⊆ шести, файлы пака) | `test_AI_23_pack.py::test_inv_23_4_only_p5_mechanisms` | PASS |
| INV-23-5 (крит. 5: θ = 5 → не принято, `first_failure == "C2"`, 1…20) | `test_AI_23_scenario.py::test_inv_23_5_theta_5_fails_on_c2` | PASS |
| крит. 6: INV-22-5 (без assert, литералы ⊆ {0,1,2,4}, без импорта П5) | `test_AI_23_pack.py::test_criterion_6_inv_22_5_for_ecom` | PASS |
| крит. 6: INV-22-2 (нет полей истины в таблицах, ключи уникальны, порядок столбцов) | `::test_criterion_6_inv_22_2_for_ecom` | PASS |
| план п. 2: методы = П5 на данных `SEED = 4`, rtol 1e-12; плацебо — точное `==` | `::test_methods_match_p5` | PASS |
| Решение формана 1: поломки — `BreakageSpec` с явным `violates_unique` | `::test_breakages_are_breakagespec_with_explicit_violates_unique` | PASS (пустой цикл — см. ниже) |
| Решение формана 1: C3 по контролю, не зависит от θ | `test_AI_23_scenario.py::test_icc_check_uses_control_only` | PASS |
| Решение формана 1: смещение ICC по k_A пренебрежимо на параметрах П5 (200 зёрен) | `::test_icc_control_bias_negligible_on_p5_params` | PASS |
| Домены, не выразимые интервалом | `::test_param_domain_checks` | PASS |
| AI-22d: `tables_for` используется, расхождение → `SchemaError`, без него — `tables` | `test_AI_22d_tables_for.py` (2 теста) | PASS |
| AI-22d: границы правок с отчётами | `test_AI_22_static.py::test_inv_22_6_scope` | PASS |
| AI-22 (регресс после `tables_for`) | `test_AI_22_*.py` целиком | PASS |

## Дополнительная проверка ревьюера (не в наборе; скрипты в scratchpad)

Сверка вердиктов пака и `check_scenario` П5 на одних таблицах, зёрна 1…300, параметры по умолчанию:

| Источник таблиц | пак ✓ / П5 ✓ | пак ✓ / П5 ✗ | пак ✗ / П5 ✓ | пак ✗ / П5 ✗ |
|---|---|---|---|---|
| движок (`build_variant`) | 96 | 0 | 0 | 204 |
| генератор П5 (`generate(s)`) | 99 | **1 (зерно 51, C3)** | 0 | 200 |

Только C3 (пак — по контролю, П5 — по всем дарксторам): расхождение вердикта C3 у 3/300 зёрен движка и 6/300 зёрен П5.
Зерно 51 (П5): ICC по всем = 0.0870 при допуске 0.0336 (П5 отвергает); по контролю = 0.0921 при допуске 0.0479 (пак принимает).
На `SEED = 4` П5 пак принимает (ICC по контролю 0.0457, допуск 0.0481).

Домены: `mu = inf`, `sigma_e = inf`, `tau = inf` проходят `resolve` и падают невнятными ошибками statsmodels/JSON,
а не `ValueError` домена (спека для них верхней границы не задаёт).
