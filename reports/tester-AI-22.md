# Тестер AI-22 (прогон ревьюера)

Коммиты: b06239d (22a), 75ae5b5 (22b), ea5abb2 (22c). Python: `/root/Hypothesis-Testing-Course/.venv-tests/bin/python`.

## Прогоны

- `pytest -v tests/test_AI_22*.py`: **44 passed** (4.9 с).
- `python -O -m pytest -q tests/test_AI_22*.py`: 44 passed. Отдельный тест под `-O` есть:
  `test_criterion_7_checks_survive_python_O` (подпроцесс `python -O`, поломка → `False False`).
- not slow: `test_AI_05*`, `test_AI_core_untouched*`, `test_meta_structure*`: **140 passed**.
- INV-6: `git diff --name-status d74dd70..HEAD -- tests/` — только `A`.
- Критерий 8 (зёрна 1…200, defaults): `187/200, rate = 0.935, [0.891; 0.965] (clopper-pearson)`, `fail_counts = {'icc_within_tol': 13}`.

## Покрытие критериев и инвариантов

| Критерий / INV | Тест |
|---|---|
| 1 | `test_criterion_1_rejects` (-1, 2**63, True, 1.0, "1"), `test_criterion_1_accepts` (0, 2**63−1) |
| 2, INV-22-1 | `test_inv_22_1_two_processes_bytewise_equal` (2 подпроцесса, PYTHONHASHSEED 0/1, зерно 2**62+7, sha256 трёх файлов), `test_inv_22_1_different_seeds_differ` |
| 3 | `test_criterion_3_new_stream_does_not_change_old`, `test_criterion_3_resolve` (KeyError, domain при любом strict, corridor при strict) |
| 4, INV-22-2 | `test_inv_22_2_no_truth_in_tables_and_unique_keys` (обход `engine.packs` через pkgutil), `test_criterion_4_leak_raises_schema_error` |
| 5, INV-22-3 | `test_inv_22_3_breakages_in_truth` |
| 6 | `test_criterion_6_balanced_assignment` (50 зёрен), `test_criterion_6_tau_zero_does_not_consume_stream` |
| 7, INV-22-4 | `test_criterion_7_breakage_detected_on_seeds_1_20`, `..._survive_python_O`, `test_inv_22_4_fail_counts_with_breakage` |
| 8, INV-22-4 | `test_criterion_8_acceptance_rate_cp` (lo ≤ rate ≤ hi, сумма fail_counts, совпадение с binomtest ≤ 1e-12), `test_criterion_8_cp_matches_binomtest` (x=0, x=n), `test_wilson_matches_binomtest` |
| 9, INV-22-5 | `test_inv_22_5_no_assert_no_hardcode` |
| INV-22-6 | `test_inv_22_6_scope` (допускает также `specs/AI-22…24.md` — расширение против текста спеки, см. ревью) |
| ENG-5 / Р5 | `test_eng_5_duplicate_key_in_clean_mode_raises`, `test_schema_column_order_enforced` |

## Дополнительные проверки ревьюера (скрипты в scratchpad, в репозиторий не добавлялись)

1. **Мутационная проверка INV-22-5** (копия `engine/` + вставка): `OFFSET = 10_000` в core.py, `assert` в rates.py,
   `1.96` в primitives.py, второй литерал `63` в seeds.py, `import importlib` в io.py — **все 5 пойманы**. Тест не тавтологичен.
2. **Независимость потоков на уровне варианта** (зёрна 1 и 2**62+7): `tau` 0 → 1 не меняет `units` и `value` контрольных
   кластеров, меняет `value` воздействия; поломка `duplicate_events` после `drop_duplicates` даёт исходную `events`.
3. **Пред-период** (k=4000, m=10, ICC 0.3): корреляция средних кластера 0.806 против теории σ_u²/(σ_u²+σ_e²/m) = 0.811.
   **Размеры**: mean 20.002, CV 0.300 при min_size=1 (параметризация LogNormal верна).
4. **Калибровка `icc_within_tol`** (2000 зёрен на точку, `strict=True`, внутри коридора пака):

| Параметры | Доля отказов | CP 95% | отказы вверх / вниз | Только контроль (A) |
|---|---|---|---|---|
| defaults (θ=0.5, τ=0) | 0.037 | [0.030; 0.047] | 30 / 45 | — |
| θ=0 | 0.034 | [0.026; 0.043] | 20 / 48 | — |
| θ=1, τ=0 | 0.043 | — | — | 0.016 |
| θ=0.5, τ=1 | 0.086 | — | — | 0.016 |
| θ=1, τ=1 (край коридора) | 0.116 | [0.102; 0.131] | 217 / 15 | 0.016 |

Номинал правила «|ICĈ − icc| ≤ 2·SE» при нормальном приближении ≈ 0.046. 13/200 = 0.065 на defaults — шум
(CP [0.035; 0.109] накрывает 0.037). На краю коридора отказы втрое чаще и почти все вверх: смещение оценки, а не шум
(подробно — `reports/reviewer-AI-22.md`).
