# Тест AI-29 — самопроверка генератора П4 (`check_scenario`, `scenario_truth`)

Коммит `44c0b4e` (ветка `feat/ai-impl`). Прогон — в чистом detached-worktree на `44c0b4e` (во временной папке,
после прогона удалён), чтобы незакоммиченные правки AI-26 (`generate_pilots.py` П3, `ai-track/generators.toml`,
`tests/test_AI_26.py`) не влияли на результат. Python: `/root/Hypothesis-Testing-Course/.venv-tests/bin/python`.

## Сводка по инвариантам

| Инвариант | Тест | Результат |
|---|---|---|
| AI29-INV-1 (исполняемость) | `test_AI_29.py::test_inv_1_check_passes_on_default` | PASS: `cancel_p_d14` = 0.016406 → 0.016; `srm_p` = 0.3326 |
| AI29-INV-2 (негативные, 7 случаев а–ж) | `test_AI_29.py::test_inv_2_negative[*]` | PASS 7/7, префиксы C0, C0, C0, C1, C2, C2, C3 |
| AI29-INV-3 (AST) | `test_AI_29.py::test_inv_3_ast` | PASS |
| AI29-INV-4 (`scenario_truth`) | `test_AI_29.py::test_inv_4_truth` | PASS: week1 0.00627 > week4 0.00202 > 0 |
| AI29-INV-5 (реестр) | `test_AI_29.py::test_inv_5_registry` | PASS |
| AI29-INV-6 / INV-13 | `tests/test_AI_core_untouched.py` целиком | PASS 31/31 (в т. ч. `test_inv_4_generators_ast`, `test_inv_4_generator_run_p4`) |
| AI29-INV-6 / INV-6 (`-m "not slow"`, `build_site.py`) | процедура формана | не прогонялось здесь (корпус гоняет форман; параллельно работает кодер AI-26) |

## Лог pytest

```
$ python -m pytest -v -p no:cacheprovider tests/test_AI_29.py tests/test_AI_core_untouched.py -s
tests/test_AI_29.py::test_inv_1_check_passes_on_default PASSED
tests/test_AI_29.py::test_inv_2_negative[a-no-cancelled] PASSED
tests/test_AI_29.py::test_inv_2_negative[b-dup-row] PASSED
tests/test_AI_29.py::test_inv_2_negative[c-revenue-no-booking] PASSED
tests/test_AI_29.py::test_inv_2_negative[d-srm] PASSED
tests/test_AI_29.py::test_inv_2_negative[e-early-below-late] PASSED
tests/test_AI_29.py::test_inv_2_negative[f-cancel-b-lower] PASSED
tests/test_AI_29.py::test_inv_2_negative[g-swap-groups] PASSED
tests/test_AI_29.py::test_inv_3_ast PASSED
tests/test_AI_29.py::test_inv_4_truth PASSED
tests/test_AI_29.py::test_inv_5_registry PASSED
tests/test_AI_core_untouched.py::... (31 тест) PASSED
  П4: solution 13 -> 13; assert 23 -> 23
======================= 39 passed, 28 warnings in 6.91s ========================
```
Предупреждения — `Pandas4Warning: Timestamp.dayofweek is deprecated` в базовой строке `generate` (не правка AI-29).

## Дополнительные проверки (вне тестов)

1. **Только добавления в генератор.** `git diff d74dd70 44c0b4e -- '*П4.*/data/generate_data.py' | grep '^-[^-]'` → 0
   строк. Добавлено: `import math` после импортов, `check_scenario` и `scenario_truth` между `generate` и `__main__`,
   две строки в конце `__main__`. `generate`, `effect_by_cohort`, `SEED`, `START_DATE`, `N_DAYS`, `USERS_*`,
   `TRUE_PARAMS`, докстринг — без изменений.
2. **Побайтное воспроизведение CSV** (копия `data/` во временной папке, `python -I generate_data.py`):
   sha256 до и после = `1ce46fb0…2724178` = blob на `d74dd70`; `cmp` с закоммиченным — идентичен. Время 0.9 с.
   В папке после запуска только `generate_data.py` и `hotdeals_ab.csv` — новых файлов нет. Печать:
   `C0–C3 выполнены: {'n': 167861.0, 'n_b': 83732.0, 'srm_p': 0.3326, 'cancel_p_d14': 0.0164, 'conv_diff_d28': 0.0036, 'check_mean_a': 24642.5008, 'check_mean_b': 24219.9016}`.
3. **Независимая сверка чисел (scipy, только в проверке):**
   - p отмен на день 14 по схеме ноутбука (`logs["day"] = (date − date.min()).days + 1`, `day ≤ 14`, ddof = 0,
     `norm.sf`) = 0.016405978 — совпадает с `check_scenario` до 1e-15 и с выводом `cell-086` (0.016).
   - SRM: `stats.chisquare(counts).pvalue` = 0.332554 (совпадает с erfc-z, df = 1 ≡ z²); точный `binomtest` = 0.3338.
   - `effect_week1` вручную (среднее `effect_by_cohort` по дням 0–6) = 0.0062688 — совпадает.
   - `check_scenario` на CSV, прочитанном с `parse_dates=["date"]` (как в ноутбуке), проходит с теми же числами.
4. **Доп. негатив (не в спеке):** удвоение `revenue` в B → `C3: брони в B не дешевле` — подусловие «чек» тоже реально падает.
5. **INV-6, файлы `tests/`:** коммит `44c0b4e` добавляет только `A tests/test_AI_29.py`. Два `M` в
   `git diff --name-status d74dd70..HEAD -- tests/` (`test_B13h.py`, `test_Q05.py`) — из `a3b29f1` (AI-04b, DL-22), не AI-29.
