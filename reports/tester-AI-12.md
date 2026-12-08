# Тестер AI-12 (прогон ревьюера)

Коммит `7810bc6` (ветка `feat/ai-impl`, `/root/hyp-ai-impl`), интерпретатор
`/root/Hypothesis-Testing-Course/.venv-tests/bin/python` (Python 3.12.3, pytest 9.2.0). Спека — `specs/AI-12.md`.
Рабочее дерево содержит чужие незакоммиченные правки AI-30 (`ai-track/variants/p4/*`, `specs/AI-30.md`,
`tests/test_AI_30.py`) — на AI-12 не влияют.

## Прогоны

| Команда | Итог | Время |
|---|---|---|
| `pytest -v tests/test_AI_12.py tests/test_AI_17.py -rs` | **51 passed, 0 skipped**, 0 failed | 46.9 с |
| `pytest -q -m "not slow" tests/test_AI_05.py … test_AI_09.py tests/test_AI_24_*.py tests/test_AI_core_untouched.py tests/test_Q05.py -rs` | **200 passed**, 3 deselected (slow), 0 skipped | 114 с |
| `pytest -q -s tests/test_AI_12.py -k "inv5 or inv6 or inv7_distributed or inv3_plan or inv2_tol or checklist"` | 8 passed (печать ниже) | 23.5 с |

AI-17: `skipped = 0` — подтверждено (раньше пропуск зависел от кейса П5; теперь все 30 тестов AI-17 проходят).
Известный внешний `test_AI_10::test_inv1_composition_and_names` не запускался и к AI-12 не относится.

Печать тестов (лог):

```
допуски: {'icc_hat': 'замкнутая форма', … 'de_emp': 'замкнутая форма', 'placebo_naive_rate': 'Монте-Карло',
          'placebo_cluster_rate': 'Монте-Карло', 'placebo_agg_rate': 'Монте-Карло'}
план: {'warmup': [10, 12], 'setup': [5, 8], 'groups': [40, 45], 'defense': [18, 21], 'submit': [3, 4]} сумма максимумов: 90 ≤ 90
ID кейса: ['MC-clusters-1b', 'MC-clusters-2b', 'MC-clusters-3a', 'MC-clusters-3c', 'MC-clusters-4d', 'MC-trust-4a']
AI12-INV-5 v-08b619cafe69: correct 6.0 с, naive-cluster 5.4 с
AI12-INV-5 v-a1ccdcb1f74d: correct 6.0 с, naive-cluster 5.9 с
AI12-INV-6: проверено строк значений: 34, файлов кейса: 5
раздаваемых файлов: 13 фикстурных решений: 2
```

## Инвариант → тест → результат

| Инвариант | Тесты (`tests/test_AI_12.py`) | Результат |
|---|---|---|
| AI12-INV-1 | `test_inv1_make_task_valid_and_key_fits[v-08b619cafe69, v-a1ccdcb1f74d]` (все ключи фикстуры, схема `task`, `check_key == []`), `test_inv1_fields_and_methods_match_key_builder` (поля/методы = `REFERENCE_METHODS`/`PLACEBO_*` из `variants/p5/key.py`, `mc = {reps: 1000, seed_param: seed}`), `test_inv1_make_task_rejects_bad_data` | PASS |
| AI12-INV-2 | `test_inv2_tolerance_table_matches_fields`, `test_inv2_detector` (удалённая строка и неверный тип ловятся) | PASS |
| AI12-INV-3 | `test_inv3_plan_matches_ppa13`, `test_inv3_detector` | PASS |
| AI12-INV-4 | `test_inv4_case_errors_empty`, `test_inv4_checklist_ids_honest`, `test_inv4_rubric`, `test_inv4_rubric_levels_verbatim_from_notebook`, `test_inv4_rubric_detector`, `test_inv4_template_has_no_forbidden_keys`, `test_inv4_case_schema_accepts_correct_rejects_bad` (`reps = 999`, `ship = "maybe"`, нет поля, чужой метод — отвергнуты) | PASS |
| AI12-INV-5 | `test_inv5_end_to_end[оба варианта]` — подпроцесс `python -m grader`, `socket.socket` подменён в pytest и в подпроцессе; correct → `all_passed`; naive-cluster → только `cluster_p` fail, `MC-trust-4a`; ≈ 6 с на прогон, не slow | PASS |
| AI12-INV-6 | `test_inv6_p5_untouched` (`git diff d74dd70 -- П5/` пуст), `test_inv6_no_reference_values_in_case_files` (34 строки `repr`/`.4g`) | PASS |
| AI12-INV-7 | `test_inv7_distributed_set_clean`, `test_inv7_detector` (вставка решения с пустыми строками, слово `reference`, ссылка `fixtures/cases` — ловятся) | PASS |

## Дополнительные ручные проверки

- ID `MC-trust-4a` (`bank/05-p3-trust-clusters.md`), `MC-clusters-1b/2b/3a/3c/4d` (`bank/05a-p5-clusters.md`) —
  существуют; смысл в `teacher.md` совпадает с текстом заблуждений банка.
- `git show --stat 7810bc6`: изменены только пути из «Границ» спеки + строка `docs/PROGRESS.md`; в `tests/` — только `A`
  `tests/test_AI_12.py` (M у `test_B13h.py`/`test_Q05.py` в `d74dd70..HEAD` — из DL-22, не из этого коммита).
- `ai-track/cases/common.py`: литералов `CALIB` AI-05 нет.
- θ и τ в коридоре П5 зафиксированы в 0 (`pack.toml`), поэтому эталон `icc_hat` считается по всем дарксторам
  (`scenario_p5.icc_c3`) — совпадает с `description` поля.
- `R·p ≥ 10`: `compare.check_key` это не проверяет (только `0 < r < 1` и `mcse/sd ∈ [0.5; 2]`); `variants/p5/key.py`
  явной проверки тоже не содержит; условие следует из отбора C5 при `placebo_reps = 1000` (коридор `[1000, 1000]`):
  cluster/agg ∈ [0.025; 0.085] → `R·p ≥ 25`; naive ≥ 0.40 → `R·p ≥ 400`; верхняя граница naive (`R(1 − p) ≥ 10`,
  т.е. naive ≤ 0.99) не проверяется нигде. Подробно — в отчёте ревьюера.
