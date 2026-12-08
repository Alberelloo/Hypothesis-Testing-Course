# Отчёт тестера AI-31 (прогон ревьюера)

Коммит `9f7049f` (ветка `feat/ai-impl`), интерпретатор `/root/Hypothesis-Testing-Course/.venv-tests/bin/python`
(Python 3.12.3, pytest 9.2.0). В рабочем дереве на момент прогона — незакоммиченные правки других агентов
(П3, AI-41, `tests/test_AI_03.py`, `tests/test_AI_39.py`); файлов AI-31 они не касаются.

## Команды

```
python -m pytest -v -s -p no:cacheprovider tests/test_AI_31.py -m "slow or not slow"
python -m pytest -q -p no:cacheprovider tests/test_AI_10.py tests/test_AI_12.py tests/test_AI_28.py \
    tests/test_AI_30.py tests/test_Q05.py -m "not slow"
```

## Результат

| Набор | Итог | Время |
|---|---|---|
| `tests/test_AI_31.py` (вместе со slow) | 14 passed | 27.9 с |
| `test_AI_10`, `12`, `28`, `30`, `Q05` (not slow) | 98 passed, 4 deselected | 130.4 с |

## Инварианты → тесты → лог

| Инвариант | Тест | Лог |
|---|---|---|
| AI31-INV-1 (критерий 1) | `test_inv1_make_task_valid_and_key_fits[v-f92affea5b89]`, `test_inv1_descriptions_name_existing_cells` | `check_key: []; полей: 13`; поля = `reference` ключа, методы = `task_fields()` AI-30, `mc` нет, `cancel_p1_*` нет |
| AI31-INV-2 (критерий 2) | `test_inv2_case_errors_empty`, `test_inv2_contents`, `test_inv2_detector` | `case_errors == []`; детектор ловит снятую фразу честного ограничения и «Монте-Карло» у `harm_day` |
| AI31-INV-3 (критерий 3) | `test_inv3_cell_refs_exist_and_code`, `test_inv3_no_plan_constants_in_task_md` | ссылок на ячейки: 30, все `code`; константы плана из выводов ноутбука `['0.002', '0.00474', '0.00481', '0.005', '0.025', '0.05', '0.2', '0.5', '0.8', '0.80', '14', '196000', '3000', '42000']` в `task.md` не встречаются; детектор срабатывает на 7 подставных строках |
| AI31-INV-4 (критерий 4, slow) | `test_inv4_end_to_end[v-f92affea5b89]` | CSV по `generate(seed)` совпал с `manifest.json` по sha256 и числу строк; `CSV + ноутбук 9.4 с, решение 0.9 с, correct 7.9 с, naive-ni 8.0 с`; эталонное решение == исполнение ячеек ноутбука == ключ по всем 13 полям (точное равенство); correct → `report: all_passed`; naive-ni → fail только у `ni_upper_min`, `misconception_id = MC-sequential-1a`; сокет подменён в pytest и в процессе грейдера |
| AI31-INV-5 (критерий 5) | `test_inv5_p4_untouched`, `test_inv5_no_reference_values_in_case_files`, `test_inv5_int_leak_detector` | `git diff d74dd70` ноутбука и README П4 пуст; значений `reference`: 62, в 5 файлах кейса не найдены |
| AI31-INV-6 (критерий 6) | `test_inv6_bridge_table`, `test_inv6_distributed_set_clean`, `test_inv6_detector` | перечень «моста»: 4 строки, id — code-ячейки до `b15-session-break`, поля ⊆ кейсу и покрывают все поля, кроме когортных; раздаваемых файлов 13, фикстурных решений 2, утечек нет; детектор ловит решение, подложенное в кейс |

Время slow-теста (≈ 26 с на один вариант с двумя прогонами грейдера и GST при `n_paths = 10⁶`) укладывается в
таймаут; сигнала для PPA-11 нет.

## Наблюдения о покрытии (для ревьюера)

1. `test_inv1_make_task_valid_and_key_fits` закрепляет единицу выручки `UNIT_REV = "у.е. на пользователя (с кэпом CAP)"`.
   Ноутбук П4 и генератор используют рубли (`revenue — стоимость бронирования, ₽`; `Выручка с порогом, ₽` в `cell-055`,
   `cell-086`; `CAP` печатается в ₽ в `cell-037`), ключ AI-30 — «₽ на пользователя». Тест проверяет совпадение со
   спекой, а не с ноутбуком.
2. Содержание `required_checks` и уровней рубрики проверяется только на равенство чек-листу и на состав id; утверждения
   о non-inferiority («по всем дням», «не в один выбранный день») тестом против ноутбука не сверяются.
