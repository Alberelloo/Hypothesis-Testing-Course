# Тестер AI-19 (прогон выполнен ревьюером)

Коммит: `a77cf86` (ветка `feat/ai-impl`). Интерпретатор: `/root/Hypothesis-Testing-Course/.venv-tests/bin/python`.
В рабочем дереве были чужие незакоммиченные файлы (AI-31/AI-41: `ai-track/cases/`, `tests/test_AI_03.py`, `test_AI_39.py`,
`test_AI_31.py` и др.); `ai-track/p4/*` и `tests/test_AI_19.py` в них не входят — на результаты AI-19 не влияют.

## Инварианты → тесты (`tests/test_AI_19.py`)

| Инвариант | Критерий приёмки | Тест | Итог |
|---|---|---|---|
| AI19-INV-1 | 1(а) 10×5, ровно 4 совпадения → A = 0.8, CI = [0.8, 0.8] | `test_inv1_exact4` (approx abs=1e-12; B и зерно из `ppa_04`) | PASS |
| AI19-INV-1 | 1(б) все совпали → A = 1, `degenerate_ci`; DL-34 | `test_inv1_all_match_degenerate` (предупреждение в stdout, `reasons ∋ degenerate_ci`, `--accept-degenerate-ci` → `human_decision`, подделка `summative_allowed=true` без `human_decision` отвергается схемой, флаг без вырожденного CI → 2, флаг при n < PPA-02 → `n_below_min`) | PASS |
| AI19-INV-1 | 2 n < PPA-02 → `n_below_min` | `test_inv1_n_below_min` (n = PPA-02 − 1 из `pre_pilot.toml`) | PASS |
| AI19-INV-1 | 6 негативы входа | `test_inv1_negative_inputs` (работа без сводки, критерий вне рубрики, пропуск уровня, неверный sha256, разные model_id, `--out` в репозитории → 2; `freeze` печатает sha256) | PASS |
| AI19-INV-2 | 1(в) покрытие | `test_inv2_coverage` (M = 300, n = 30, m = 5, Beta(8,2)-Bernoulli, B = 2000 через копию `pre_pilot.toml`; покрытие 0.947 ∈ [0.88, 0.99]; 0.2 с) | PASS |
| AI19-INV-3 | 3 порог из конфигурации | `test_inv3_thresholds_from_config` (ppa_01, ppa_02, ppa_03 по отдельности; метрики не меняются, меняется только решение) | PASS |
| AI19-INV-4 | 4 литералы | `test_inv4_no_threshold_literals` (AST: {0, 1, 2, 0.95}, 0.95 один раз; `calib_literals` test_AI_05 по calibrate/config/batch/build.py; нет `finalized_by`) | PASS |
| AI19-INV-5 | 5 шлюз (INV-11) | `test_inv5_config_gate` (без записи → «AI-19», `summative_allowed=false`, лишнее поле `name`), `test_inv5_batch_gate` (без записи, запрет, чужой промпт/рубрика — до вызова, журнал не создан; чужая модель — `calibration_mismatch`, код 2, сводки нет; подходящая — `calibration` в сводке, валидна по `p4-summary`) | PASS |

## Прогоны

```
pytest -v tests/test_AI_19.py                      9 passed in 0.89s
pytest -q -m "not slow" tests/test_AI_05.py        14 passed in 0.49s
pytest -q -m "not slow" tests/test_AI_17.py        30 passed in 2.44s
pytest -q -m "not slow" tests/test_AI_18.py        13 passed in 0.62s
```
Наборы 17 и 18 — по отдельности (известный дефект изоляции 17+18 в одном процессе — за AI-18, не учитывается).

## Дополнительные проверки (скрипт `/tmp/claude-0/s/784499173140/scratchpad/ai19/check.py`)

1. **Независимый пересчёт на `pass/`** (свой код, без `calibrate.py`): A = 0.9167, K = 0.9167,
   CI = [0.8667, 0.9667] (то же зерно и B), κ_w = 0.85 — совпадает с выводом `run`.
2. **Покрытие при большом M** (M = 3000, B = 2000, n = 30): ресэмплинг по работам — 0.940 (MCSE 0.004, зерно 190019)
   и 0.930 (MCSE 0.005, зерно 7) — ниже номинала 0.95, как и ожидается для перцентильного бутстрепа при n = 30.
   Значение теста 0.947 при M = 300 имеет MCSE ≈ 0.013 — согласуется и с 0.935, и с 0.95; различить их тест не может
   и не обязан (полоса спеки [0.88, 0.99]).
3. **Различающая сила INV-2:** заведомо неверный бутстреп по парам на том же генераторе даёт 0.927 / 0.916 —
   тоже внутри полосы [0.88, 0.99]. При Beta(8, 2) ICC = 1/11, дизайн-эффект 1 + 4/11 ≈ 1.36, сужение CI ≈ 15% —
   мало для полосы ±3.5 MCSE. Вывод: INV-2 проверяет исполняемость и разумное покрытие, но **не** ловит ресэмплинг
   по парам; ресэмплинг по работам подтверждён чтением кода (`bootstrap_ci` получает вектор a_w длины n,
   `idx = rng.integers(0, n, (B, n))`).
4. **Журнал стоимости при `calibration_mismatch`:** строка со `status = "calibration_mismatch"` и `cost_usd = 0.0195`
   записана; `spent_usd` суммирует все строки — вызов учитывается в потолке PPA-15.
