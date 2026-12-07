# Отчёт тестера AI-24 (AI-24a + AI-24b)

Составлен ревьюером по поручению формана (тесты написаны кодером; здесь сопоставление и прогон).
Коммиты: `6b99da8` (AI-24a), `161cfe6` (AI-24b). Рабочий каталог `/root/hyp-ai-impl`, ветка `feat/ai-impl`,
python `/root/Hypothesis-Testing-Course/.venv-tests/bin/python`.

## Прогоны

```
pytest -v -s -m "slow or not slow" tests/test_AI_24_parity.py tests/test_AI_24_registry.py   → 25 passed in 77.65s
pytest -q -m "not slow" tests/test_AI_05…09, test_AI_22*, test_AI_23*, test_B13h.py           → 210 passed, 1 failed
    FAILED test_B13h.py::test_inv_6_changed_paths_within_allowed_set — ['tests/_ai_p3_panels.py', 'tests/test_AI_26.py']
    (неотслеживаемые файлы чужой незакоммиченной работы AI-26 в worktree; к AI-24 не относится)
pytest -q -m "not slow" tests/test_Q05.py                                                       → 27 passed, 1 failed
    FAILED test_Q05.py::test_inv_4_corpus_imports_are_in_requirements
    «в корпусе есть импорты без распределения в файле: {'variants': ('variants', ['test_AI_24_registry.py'])}»
    — регрессия AI-24b (см. reviewer-AI-24.md)
git diff --name-status 6b99da8~1..161cfe6 -- "1. Дизайн…/" ai-track/engine ai-track/contracts tests/
    → только A tests/test_AI_24_parity.py, A tests/test_AI_24_registry.py (П5, его data/, ядро, схемы не тронуты)
```

Вывод slow-теста (`-s`):

```
эквивалентность по условиям сценария, таблицы П5, s = 1…20: принятые [4, 7, 8, 12, 13, 17]
S_eng (первые два принятых зерна движка): [1, 2]
движок: 67/200, p̂ = 0.335, CP 95% [0.270; 0.405]
П5:     72/200, p̂ = 0.360, CP 95% [0.294; 0.431]
fail_counts движка (первая проваленная проверка): {'C0': 2, 'C1': 62, 'C2': 59, 'C3': 1, 'C4': 5, 'C5': 4}
Фишер двусторонний: p = 0.6746
m_mean_realized: движок 500.036, П5 499.291, разность 0.7448, интервал [-14.04; 15.53] (z = 3.2905)
cv_realized: движок 0.574269, П5 0.558748, разность 0.01552, интервал [-0.01537; 0.04641]
icc_hat: движок 0.0496301, П5 0.0503576, разность -0.0007275, интервал [-0.004854; 0.003399]
placebo_naive_rate: движок 0.73663, П5 0.734345, разность 0.002285, интервал [-0.01468; 0.01925]
placebo_cluster_rate: движок 0.063765, П5 0.06423, разность -0.000465, интервал [-0.004136; 0.003206]
placebo_agg_rate: движок 0.04919, П5 0.04979, разность -0.0006, интервал [-0.002794; 0.001594]
ENG-6: построение варианта П5 с проверками (reps = 1000): 0.49 с
```

Дополнительно (вне тестов, скрипт ревьюера): `grader.compare.check_key` на обоих ключах фикстуры с синтетической
задачей (все поля `reference`, плацебо — `unit = "доля"`, `mc.reps = 1000`) → `[]`; при `mc.reps = 200` — три ошибки
«mcse не согласован с mc.reps (DL-13)», т. е. согласованность MCSE с R проверяется по существу.

## Инварианты → тесты

| Инвариант / критерий | Тест | Статус |
|---|---|---|
| INV-24-1, крит. 1 (вердикты 1…20 и 8 чисел до rtol 1e-12 на принятых) | `test_AI_24_parity.py::test_inv_24_1_checks_equivalent_on_p5_tables_seeds_1_20` | PASS |
| INV-24-1, крит. 2 (S_eng проходят `check_scenario` П5; числа истины = П5) | `::test_inv_24_1_engine_variants_pass_p5_check_scenario` | PASS |
| INV-24-2, крит. 3 (CP, `lo > 0.05`, Фишер ≥ 0.01, 6 интервалов ∋ 0; slow) | `::test_inv_24_2_acceptance_rate_and_distributions_n200` | PASS |
| INV-24-3, крит. 4 (ENG-6 < 60 с) | `::test_inv_24_3_eng6_one_variant_under_60s` | PASS |
| INV-24-3, крит. 4 (ENG-7: движок и `variants/p5`) | `::test_inv_24_3_eng7_engine_and_p5_do_not_read_course_files` | PASS |
| INV-24-3, крит. 5 (`П5/data/` не изменён; CSV побайтно) | `::test_inv_24_3_p5_data_untouched`, `::test_inv_24_3_p5_generator_reproduces_csv` | PASS |
| INV-24-4, крит. 6 (два процесса, PYTHONHASHSEED 0/1, sha256 дерева) | `test_AI_24_registry.py::test_inv_24_4_deterministic_across_processes` | PASS |
| INV-24-5, крит. 7 (поля ключа ∉ столбцы; нет `seed/truth/reference`) | `::test_inv_24_5_key_fields_not_in_student_tables`, `::test_inv_24_5_manifest_matches_files` | PASS |
| INV-24-5, крит. 9 (схемы ключа и строки, `seed < 2**63`, уникальные id; MCSE по формуле; known_errors) | `::test_inv_24_5_schemas_and_seeds`, `::test_inv_24_5_fixture_schemas` | PASS |
| INV-24-6, крит. 8 (rejected без ключа/данных; θ = 5 → 20 × `C2:`; CLI без `strict`) | `::test_inv_24_6_rejected_have_no_key_or_data`, `::test_inv_24_6_negative_selection_theta5`, `::test_inv_24_6_cli_does_not_call_strict_false` | PASS |
| INV-24-7, крит. 10 (`--out` в репозитории → 2, файлов нет) | `::test_inv_24_7_out_inside_repo_refused` | PASS |
| INV-24-7, крит. 11 (нет рабочих ключей/реестров в git; README фикстур; пересборка = фикстура без commit; entropy ≠ SEED) | `::test_inv_24_7_no_working_keys_or_registries_in_git`, `::test_inv_24_7_fixture_readme_first_line`, `::test_inv_24_7_fixture_rebuild_equal_except_commit`, `::test_inv_24_7_fixture_entropy_not_a_seminar_seed` | PASS (исключение для README AI-06 — см. ревью) |
| INV-24-8, крит. 12 (MC-trust-4a, без `approx`, ровно один раз в банке, строка «кластерной рандомизации»; нет `ВРЕМЕННО/приближ/AI-40`; коммиты не трогают `bank/`) | `::test_inv_24_8_known_errors_toml_dl11`, `::test_inv_24_8_misconception_ids_exist_in_bank_once`, `::test_inv_24_8_no_temporary_markers`, `::test_inv_24_8_ai24_commits_do_not_touch_bank` | PASS |
| INV-24-8, крит. 13 (DL-09: строка README; коридоры — точки) | `::test_inv_24_8_dl09_readme_and_point_corridors` | PASS |

Каждый критерий 1–13 покрыт хотя бы одним тестом; непокрытых инвариантов нет.

## Регрессии соседних тестов

- `test_Q05.py::test_inv_4_corpus_imports_are_in_requirements` — **падает из-за AI-24b**: `ai-track/variants/` и
  `ai-track/variants/p5/` без `__init__.py`, детектор DL-22 не считает `variants` локальным пакетом.
- `test_B13h.py::test_inv_6_changed_paths_within_allowed_set` — падает из-за неотслеживаемых файлов AI-26 в worktree
  (`tests/_ai_p3_panels.py`, `tests/test_AI_26.py`), не из-за AI-24; на чистом дереве по коммитам AI-24 повторить после доработки.
