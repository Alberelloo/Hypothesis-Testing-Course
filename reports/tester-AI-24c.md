# Тестер AI-24c (прогон выполнен ревьюером)

Коммит: `29c4f27` (ветка `feat/ai-impl`, HEAD при прогоне `f2d7f82` — сверху только спека AI-31).
Интерпретатор: `/root/Hypothesis-Testing-Course/.venv-tests/bin/python` (симлинк `.venv-tests` в worktree).
В рабочем дереве были чужие незакоммиченные файлы (AI-19/AI-31: `ai-track/p4/*`, `cases/p4-group/`, `tests/test_AI_19.py`);
на результаты AI-24c не влияют (INV-1 сканирует и их — зелёный).

## Инварианты → тесты (`tests/test_AI_24c.py`)

| Инвариант | Тест | Итог |
|---|---|---|
| AI24c-INV-1 | `test_inv1_no_key_modules_and_no_old_refs`, `test_inv1_detector` (детектор регэкспа на склеенных строках) | PASS |
| AI24c-INV-2 | `test_inv2_normal_approx_boundaries` (таблица спеки, литералы из `MC_NORMAL_MIN`), `test_inv2_p5_make_key_refuses`, `test_inv2_p5_make_variants_rejects` (строка реестра валидна по `registry-row`) | PASS |
| AI24c-INV-3 | `test_inv3a_key_cell_assert_rejects_candidate` (cell-098 → `nb_assert:cell-098`, код 0, 1 принятый), `test_inv3b_tolerated_assert_in_reason` (cell-045 → `tolerated:` содержит `cell-045`; без sklearn ключа `mc_normal_approx` нет), `test_inv3c_p3_key_mc_flag_matches_rule`, `test_inv3c_with_tolerated` | PASS |
| AI24c-INV-4 | `test_inv4_texts` (grader/README, teacher.md ×3, P3 README CP/<0.02, M3 в README и docstring, P4 README) | PASS |
| AI24c-INV-5 | `test_inv5_fixture_keys_only_mc_flag[p5,p3]` (BASE24C = родитель 29c4f27; без `generator.commit` — решение формана 2.3) | PASS |
| Дополнение формана (AI-30) | `test_p4_stop_nonzero_exit` (STOP → `EXIT_STOP = 3`, без STOP → 0) | PASS |

## Прогоны

```
pytest -m "not slow" tests/test_AI_05.py test_AI_05b test_AI_06 test_AI_07 test_AI_08 test_AI_09 test_AI_10
       test_AI_12 test_AI_24c test_AI_24_parity test_AI_24_registry test_AI_27a test_AI_27b test_AI_28
       test_AI_30 test_Q05 test_AI_core_untouched
310 passed, 8 deselected, 56 warnings in 226.74s

pytest -m slow test_AI_27b::test_inv_1_deterministic_with_adv_matches_fixture
               test_AI_28::test_inv4_end_to_end
               test_AI_24_parity::test_inv_24_2_acceptance_rate_and_distributions_n200
               test_AI_27b::test_inv_5_acceptance_rate
4 passed in 180.80s

pytest tests/test_AI_24c.py tests/test_AI_10.py
26 passed in 7.44s
```

Логи: `/tmp/claude-0/s/784499173140/scratchpad/ai24c-fast.log`, `/tmp/claude-0/s/784499173140/scratchpad/ai24c-slow.log`.

## Дополнительные проверки

- `git diff --name-status d74dd70..29c4f27 -- tests/`: кроме `A` — только `M test_B13h.py`, `M test_Q05.py` из `a3b29f1` (AI-04b, DL-22), не AI-24c.
- Запрещённые пути (ноутбуки, `generate*.py`, `contracts/`, `pre_pilot.toml`, `grader/*.py`, `site/`, workflows) в 29c4f27 не тронуты.
- `git grep` старых ссылок `variants[./]p[345][./]key` вне `specs/`, `reports/`: 0. Остались только исторические спеки/отчёты и `specs/AI-31.md:21` (в той же спеке, строка 136, — оговорка про `make_key.py`).
- `normal_approx_ok(k/1000, 1000)` для k = 0…1000 совпадает с точным целочисленным правилом; П3 `(k+1)/101` при R = 100 — тоже совпадает.
- CP 95 % для 3/200: [0.0031; 0.0432] → «≈ 0.3–4.3 %» в README П4 верно.
