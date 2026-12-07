# Отчёт тестера AI-26

Отчёт составил ревьюер по поручению формана. Тесты написал кодер, здесь их сопоставление со спекой и прогон.
Коммит `e6f9aa2`. Рабочий каталог `/root/hyp-ai-impl`, ветка `feat/ai-impl`,
python `/root/Hypothesis-Testing-Course/.venv-tests/bin/python`. Незакоммиченная правка `specs/AI-30.md` (чужая задача)
на результаты не влияет.

## Прогоны

```
pytest -v -rs tests/test_AI_26.py tests/test_AI_core_untouched.py        → 38 passed, 1 skipped in 5.81s
  SKIPPED test_AI_26.py:159: реальная панель недоступна офлайн — внешняя проверка у преподавателя
pytest -q -m "not slow" tests/test_B13h.py tests/test_Q05.py tests/test_AI_29*.py → 59 passed, 2 deselected
git show e6f9aa2 --numstat                                                → только добавления (67/0, 10/0, 1/0, 80/0, 186/0)
git diff --stat d74dd70 HEAD -- "<П3>/"                                   → только generate_pilots.py, 67 insertions(+), 0 удалений;
                                                                            pilot_stores.csv, practice.ipynb, README.md не тронуты
git diff --name-status d74dd70..HEAD -- tests/                            → не-A только test_B13h.py, test_Q05.py (ревизия DL-22, не AI-26)
```

## Сопоставление инвариантов и тестов

| Инвариант | Тест | Результат |
|---|---|---|
| AI26-INV-1 | `test_inv_1_offline_subprocess`: подпроцесс `python -I`, `network_blocked`, `check_scenario(generate(), *iid_panel())`, затем контроль `socket.socket()` → `SOCKET_BLOCKED` | PASS |
| AI26-INV-2 (а–е) | `test_inv_2_negative` × 6: drop column → C0; несуществующий store → C0; пул 59+21 → C1; магазин пула в списке → C1; swap stockout крупный/мелкий → C2; `check_uplift_other=0.06` → C3. Каждый случай сначала проверяет, что исходная таблица проходит (положительный контроль) | 6 PASS |
| AI26-INV-3 | `test_inv_3_ast_structure`: функции на верхнем уровне, префиксы `C0:`…`C3:` в `Assert`, хвост `__main__` (print, перед ним `check_scenario`), в `generate` нет If/For/While/comprehension | PASS |
| AI26-INV-4 | `test_inv_4_truth_deterministic`: детерминированность, сортировка ключей, точные суммы, копия параметров | PASS |
| AI26-INV-5 | `test_inv_5_real_panel` (slow + skipif без `AI_P3_PANEL_DIR`): C0–C3 на реальной панели + побайтное равенство `pilot_stores.csv`; kagglehub подменён, возвращается каталог, сеть заблокирована | SKIP (внешняя проверка) |
| AI26-INV-6 | `test_inv_6_registry`: таблица `[p3]` совпадает с полями спеки, `path_glob` находит ровно этот генератор | PASS |
| Крит. 1 (INV-13 / DL-05) | `tests/test_AI_core_untouched.py` целиком (22 теста, в т.ч. `test_inv_4_generator_run_p3`, `test_neg_9_p3_generate_branching_guard`) | 22 PASS |

## Дополнительные мутации (вне набора, скрипт ревьюера, iid-панель, сеть заблокирована)

```
исходно: {'n_stores': 300, 'pool_a': 60, 'pool_other': 20, 'n_business': 40, 'n_stockout': 26,
          'check_mean_a': 0.05023, 'check_mean_other': 0.02568, 'traffic_mean': -0.01099}
список: магазин списка ↔ магазин вне пула и списка → C2: список директора — не самый сильный летний пик 2013 года
stockout вне пула                                → C2: нехватка товара вне пула
traffic_uplift + 0.005 (данные)                  → C3: средний traffic_uplift -0.00599 дальше 0.00231 …
check_uplift формата a − 0.05 (данные)           → C3: средний check_uplift формата a 0.0002 не выше прочих 0.0257
params traffic_uplift = +0.01                    → C3: параметры нарушают легенду …
params store_noise = 0                           → C3: store_noise должен быть положительным
in_pool = 2 / NaN в check_uplift / дубль store   → C0 (все три)
```

Каждая ветка `assert` в `check_scenario` срабатывает от своей поломки, а не от соседней ошибки.

## Покрытие

Каждый инвариант AI26-INV-1…6 имеет тест. INV-5 по построению пропускается офлайн. Это внешняя проверка у
преподавателя (ADR 0033 рев. 2 п. 15, DL-16), а не непокрытый инвариант.
