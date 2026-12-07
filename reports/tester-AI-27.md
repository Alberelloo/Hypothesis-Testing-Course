# Отчёт тестера AI-27 (AI-27a f510ac8, AI-27b daffbf7)

Прогон выполнил ревьюер (по поручению формана), рабочий каталог `/root/hyp-ai-impl`, ветка `feat/ai-impl`,
интерпретатор `/root/Hypothesis-Testing-Course/.venv-tests/bin/python` (Python 3.12.3, pytest 9.2.0).
Чужие незакоммиченные изменения (AI-12, AI-30) в рабочем дереве есть; на тесты AI-27 они не влияют
(пути `ai-track/variants/p4/`, `ai-track/cases/`, `tests/test_AI_12.py`, `tests/test_AI_30.py`).

Панель во всех офлайн-тестах — **тестовая синтетика** (`ai-track/variants/p3/synthetic_rossmann.py`), а не Rossmann.
Синтетика подтверждает только работоспособность кода, исполнения ячеек и отбора; доля принятых на ней
не оценивает долю на Rossmann.

## Команды

```
pytest -v tests/test_AI_27a.py tests/test_AI_27b.py -m "slow or not slow" -rs
pytest -q -m "not slow" tests/test_AI_05.py tests/test_AI_26.py tests/test_Q05.py tests/test_AI_core_untouched.py
pytest -q -s tests/test_AI_27b.py -k "acceptance_rate or offline_build_deterministic"
```

## Результат

- `test_AI_27a.py` + `test_AI_27b.py` (вместе с slow): **21 passed, 1 skipped, 209.5 с**.
  Пропуск: `test_inv_6_parity_real_panel` — `AI_P3_PANEL_DIR не задан` (реальная панель Rossmann, ручной прогон
  преподавателя, DL-16; ожидаемо по критерию 7).
- Соседние: `test_AI_05`, `test_AI_26`, `test_Q05`, `test_AI_core_untouched` (not slow): **80 passed, 3 deselected, 33 с**.

## Инварианты → тесты

| Инвариант | Тест(ы) | Итог |
|---|---|---|
| AI27-INV-1 (крит. 1–2) | `test_inv_1_offline_build_deterministic` (подпроцесс `-I`, сокет подменён, `SOCKET_BLOCKED`; две сборки побайтно равны; другая entropy — другое дерево); `test_inv_1_deterministic_with_adv_matches_fixture` (slow, со scikit-learn, совпадение с фикстурой кроме commit) | PASS |
| AI27-INV-2 | `test_inv_2_cells_exist_code_no_stub`, `test_inv_2_kagglehub_cell_refuses_without_stub` (без подмены — `NotStubbed`, вызова сети нет), `test_inv_2_cells_execute_on_synthetic` | PASS |
| AI27-INV-3 (крит. 3, 6) | `test_inv_3_key_fields_not_columns[fixture/fresh]`, `test_inv_3_keys_valid_and_check_key`, `test_inv_3_key_valid_check_key` (`adv_fields_included = false` через отсутствие sklearn) | PASS |
| AI27-INV-4 (крит. 4) | `test_inv_4_accept_iid_rejects_m2`, `test_inv_4_accept_seasonal_passes`, `test_inv_4_legend_c1_rejected`, `test_inv_4_accept_pure_function` | PASS |
| AI27-INV-5 (крит. 5) | `test_inv_5_acceptance_rate` (slow), `test_inv_5_max_candidates_exhausted` (20·N по умолчанию, код 2; `--max-candidates 3`) | PASS |
| AI27-INV-6 (крит. 7) | `test_inv_6_parity_real_panel` (slow + skipif) | SKIP — внешняя проверка |
| AI27-INV-7 (крит. 8 и др.) | `test_inv_7_artifacts_not_in_git`, `test_inv_7_refusals`, `test_inv_7_fixture_readme_and_entropy`, `test_inv_7_corridor_config_and_params`, `test_inv_7_draw_params_redraws`, `test_inv_7_known_errors_ids_in_bank` | PASS |

## Печать slow-тестов

```
принято 100/100 = 1.00, 95 % CP [0.964; 1.000]; 0.04 с на кандидата (без adv)
Синтетическая панель: доля не оценивает долю на Rossmann (другая структура сезонности).
кандидатов: 2, принято: 2; отклонено по условиям: {}; поля adv_*: нет (scikit-learn недоступен)
SOCKET_BLOCKED
```

Отклонений по условиям на синтетике N = 100 нет (печать по условиям пуста). Отказ M2 подтверждён отдельно
на `iid`-панели (`test_inv_4_accept_iid_rejects_m2`), отказ C1 — на испорченной легенде.

## Дополнительная проверка (вне набора, ревьюер)

Допускаемый assert `cell-045` («два p-value должны быть близки»): на 30 кандидатах синтетики (entropy 20261209)
ни разу не нарушен. На Rossmann не проверялось.

## Границы правок

`git diff --name-status 93485aa..daffbf7`: только `A` в `ai-track/variants/p3/`, `ai-track/fixtures/variants-p3/`,
`tests/test_AI_27a.py`, `tests/test_AI_27b.py`, и `M docs/PROGRESS.md`. Папка П3 (ноутбук, README, `data/`) коммитами
AI-27 не изменена (последняя правка — AI-26 e6f9aa2). INV-6: изменения `tests/` относительно d74dd70, кроме `A`, —
только `test_B13h.py`, `test_Q05.py` (DL-22, не AI-27).
