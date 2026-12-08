# Тестер AI-06

Коммит `764645a`, окружение `/root/Hypothesis-Testing-Course/.venv-tests` (Python 3.12.3).

## Прогон
- `pytest -v tests/test_AI_06.py` — 13 passed за 3.1 с.
- `python ai-track/fixtures/build_fixtures.py --check` — «фикстура совпадает с пересборкой», код 0.
- `pytest -q -m "not slow" tests/test_AI_05.py tests/test_AI_core_untouched.py tests/test_meta_structure.py` —
  140 passed (в т.ч. AI05-INV-6: в решениях-фикстурах нет литералов `CALIB`; `REPS = 2000` в `CALIB` не входит).
- `git diff --name-status d74dd70..HEAD -- tests/` — только `A` (INV-6 ADR 0033).

## Независимый пересчёт (скрипт вне теста кодера, `pd.read_csv` по закоммиченному `groups.csv`)
| Величина | Пересчёт | В ключе / сдаче |
|---|---|---|
| `diff_mean` = mean(B) − mean(A) | 0.26854746833333465 | совпадает |
| t Уэлча (свой код и `scipy.stats.ttest_ind(b, a, equal_var=False)`) | 1.0620330971047365 | совпадает |
| t pooled (`known_errors`, `wrong-method`; свой код и `ttest_ind(b, a)`) | 1.3955916094124972 | совпадает |
| `perm_p`, алгоритм P, зерно s+1 = 990002, R = 2000 | 0.1505 | совпадает |
| MCSE = √(p(1−p)/R) | 0.007995303308818247 | совпадает |
| `perm_p` «студента», зерно 11 | 0.1595 | совпадает (`correct`, `wrong-*`, `bad-format`, `nondeterministic`) |
| `wrong-number`: diff / t (среднее B = ΣB/(n_B+1)) | 0.09905660467213195 / 0.39174226181139243 | совпадает |
| sha256 CSV, `params_sha256` | совпадают | — |
| Регенерация данных из `s = 990001` | расхождение ≤ 5·10⁻⁷ (округление `%.6f`) | — |

## Вердикты при текущем `pre_pilot.toml` (`ppa_09 = 1e-6 rel`, `ppa_10.k = 4`, прочитано из файла)
- `correct`: относительное отклонение diff/t = 0 → ok; |p_st − p_ref| = 0.009, полоса k·√(MCSE_ref² + MCSE_st²) = 0.0458
  (z = 0.79) → ok.
- `wrong-number`: diff и t — rel 0.631 ≫ 1e-6 → fail; `perm_p` = верный → ok. Итог [7, 5].
- `wrong-method`: t pooled 1.396 vs Уэлч 1.062, rel 0.314 → fail, значение точно = `known_errors[0].value` → `MC-fixture-2b`. Итог [7, 6].
- Запасы фикстуры: |diff − θ| = 0.0185 ≥ 0.001; |p_st − p_ref| = 0.009 ≤ 2√2·MCSE = 0.0226; R·p = 301 ≥ 10.

## Инварианты
| Инвариант | Тест | Статус |
|---|---|---|
| AI06-INV-1 | `test_inv1_composition_exists`, `test_inv1_schemas_valid`, `test_inv1_task_no_secret_keys_and_data_matches` | подтверждён; ошибки `bad-format` = `["$.values.diff_mean.value"]` |
| AI06-INV-2 | `test_inv2_synthetic_markers_and_seeds` (SEED П2–П7 = {2035, 2027, 2027, 4, 3, 4} через `ast`), `test_inv2_no_secrets` | подтверждён |
| AI06-INV-3 | `test_inv3_check_and_double_build`, `test_inv3_check_detects_drift` | подтверждён |
| AI06-INV-4 | `test_inv4_key_equals_estimates_on_data`, `test_inv4_seed_is_first_valid`, `test_inv4_expectation_conditions_hold_for_config` | подтверждён; пересчёт в тесте свой (не импортирует сборщик) |
| AI06-INV-5 | `test_inv5_solutions_reproduce_results`, `test_inv5_nondeterministic_differs`, `test_inv5_manifest_matches_table` | подтверждён |
