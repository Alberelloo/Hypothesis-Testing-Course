# Отчёт тестера AI-30 (прогон ревьюера)

Ветка `feat/ai-impl`, HEAD `9b9471a` (коммиты задачи 3a4f104, 753245b, d0b7c64, 9b9471a). Интерпретатор
`/root/Hypothesis-Testing-Course/.venv-tests/bin/python` (Python 3.12.3, pytest 9.2.0). Логи —
`/tmp/claude-0/s/784499173140/scratchpad/rev30/`.

## Прогоны

| Набор | Команда | Итог | Лог |
|---|---|---|---|
| AI-30, быстрые (19) | `pytest -v tests/test_AI_30.py` (первые 19 тестов полного прогона) | 19 passed | `ai30-fast19.log` |
| AI-30, slow INV-7 | `pytest -v -s tests/test_AI_30.py::test_inv_7_acceptance_rate_200` | 1 passed, 1133 с | `ai30-slow.log` |
| Затронутые | `pytest -m "not slow" tests/test_AI_0{5..9}.py test_AI_10.py test_AI_24_parity.py test_AI_24_registry.py test_AI_29.py test_AI_core_untouched.py test_Q05.py` | 223 passed, 1 failed, 3 deselected | `related.log` |

Полный прогон `test_AI_30.py` был запущен одним вызовом; после 19 зелёных быстрых тестов он остановлен и
`test_inv_7` перезапущен отдельно с `-s`, чтобы напечатанная сводка попала в лог (без `-s` pytest её глотает).

Единственное падение — `test_AI_10.py::test_inv1_composition_and_names`: `ai-track/variants/p4/key.py` начинается
с `key` (то же у `p3/key.py`, `p5/key.py`). Известно, отложено форману в AI-24c (переименование в `keybuild.py`).

## Инварианты → тесты

| Инвариант | Тест(ы) | Итог |
|---|---|---|
| AI30-INV-1 паритет seed 2027 | `test_inv_1_parity_default_seed`: CSV генератора = файл по умолчанию побайтно; `accept` проходит; stop 6, harm 20, `+0.297`, день 11, `0.016`; `repr(report)` = `text/plain` `cell-086` посимвольно; stream `cell-086` и `q06-p4-ni-min` посимвольно | PASS |
| AI30-INV-2 детерминизм | `test_inv_2_deterministic` (две сборки, sha256 каждого файла, включая CSV); `test_inv_2_refuses_out_inside_repo`; `test_inv_2_refuses_under_python_O` | PASS |
| AI30-INV-3 cells.toml и сеть | `test_inv_3_cells_exist_code_no_stub`, `test_inv_3_strip_magics`, `test_inv_3_nbexec_no_network` (подмена `socket.socket`, полный `evaluate` на seed 2027) | PASS |
| AI30-INV-4 критерии 3, 6 | `test_inv_4_fixture`, `test_inv_4_fresh_build` (схемы, `check_key == []`, поля ⊄ столбцы CSV, нет `key*`/`truth*` в `data/`, sha256 CSV = манифест) | PASS |
| AI30-INV-5 отбор | `test_inv_5_accept_m2_shifted_bound`, `…_m1_range`, `…_m4_no_harm`, `…_c3`, `…_exhaustion_exit_2`, `…_summary_lines_have_ci`, `…_cost_criterion_and_budget` | PASS |
| AI30-INV-6 критерий 7 | `test_inv_6_artifacts_not_in_git`, `…_fixture_readme_and_entropy`, `…_known_error_ids_in_bank` | PASS |
| AI30-INV-7 slow | `test_inv_7_acceptance_rate_200` (критерий стоимости, решение формана 3) | PASS |

## Вывод INV-7 (entropy 777001, N = 200)

```
принято: 3/200 = 0.015 [0.003; 0.043] (95 % CP)
отбраковано по M0: 53/200 = 0.265 [0.205; 0.332]
отбраковано по M1: 37/200 = 0.185 [0.134; 0.246]
отбраковано по M2: 20/200 = 0.100 [0.062; 0.150]
отбраковано по M3: 83/200 = 0.415 [0.346; 0.487]
отбраковано по M4: 3/200 = 0.015 [0.003; 0.043]
отбраковано по M5: 0/200; M6: 0/200; M7: 1/200 = 0.005 [0.000; 0.028]; M8: 0/200
время на кандидата: среднее 5.6 с, максимум 18.8 с
stop_day_gst по принятым: min 4, медиана 6, max 8
harm_day по принятым: min 11, медиана 17, max 22
conv_diff_d14 по принятым: min 0.00420346, медиана 0.00451737, max 0.00819937
cancel_diff_d28 по принятым: min 0.00161343, медиана 0.00173667, max 0.0017754
стоимость на принятый вариант: ожидаемая t̄/p̂ = 6.2 мин, верхняя t̄/p_lo = 30.2 мин (бюджет 60.0 мин)
на N = 30: ожидаемо 187.4 мин, верхняя оценка 905.6 мин
всего 1124 с на 200 кандидатов
```

Счётчики совпадают с README варианта и `docs/PROGRESS.md` (3/200, M0 53, M1 37, M2 20, M3 83, M4 3, M7 1).
Время другое (5.6 с против 6.1 с), README оговаривает зависимость от машины.

## Дополнительные проверки ревьюера (вне `tests/`)

1. **Воспроизводимость фикстуры.** `build.py --entropy 20261208 --n-accepted 1 --allow-dirty` в scratchpad:
   `registry.csv`, ключ и `manifest.json` совпадают с `ai-track/fixtures/variants-p4/`, если не считать 40-символьного
   `commit` (фикстура собрана на 5adb827). 16 кандидатов, принят 16-й, как в фикстуре.
2. **Запас M2 на seed 2027** (`rev30/m2check.py`): дни 1–5 — формульная ветка `gst_boundaries`
   (`k = int(step·n_paths) < 100`), mcse ≈ 0 (≤ 1e-16, погрешность округления std); день 6 (остановка):
   |z| = 3.8300, b = 3.4970, mcse = 0.0095, запас 35 mcse; день 7: 91 mcse. Граница дня 6 совпадает с выводом
   `cell-057` (3.497).
3. **Границы правок.** `git diff --name-status 3a4f104~1..HEAD`: коммиты AI-30 меняют только `ai-track/variants/{common,p4}`,
   `ai-track/fixtures/variants-p4`, `specs/AI-30.md`, `tests/test_AI_30.py` и `docs/PROGRESS.md`. В папке П4 от
   `d74dd70` изменён только `data/generate_data.py`, это AI-29; ноутбук, README и CSV не тронуты.
