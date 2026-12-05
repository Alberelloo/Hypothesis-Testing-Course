# Тест-отчёт B15c

> Отчёт перенесён форманом из финального сообщения тестера (тестер не пишет .md-отчёты).

## Сводка
- Инвариантов в спеке B15 (INV-1…INV-7) и критериев: в части B15c проверяются INV-3, INV-4, INV-5, INV-7 (строки ADR по П3, 05, 12, 13), INV-6 не применим (см. ниже), критерий 7 (итоговая таблица ADR). Границы коммитов «B15c:» проверены отдельно.
- Покрыто тестами: 50 тестов в `tests/test_B15c.py`, из них 50 на REV.
- Прошло / упало: 50 / 0 на REV (`275827a`). На состоянии до задачи (`B15C_REV=275827a^`, BASE=`3da551b`): 24 / 26, падают все проверки ADR, что ожидаемо.
- Полный not-slow набор: 2053 passed, 2 skipped, 37 deselected, EXIT=0. B15a и B15b зелёные.
- Вердикт тестера: ALL_PASS. Есть три замечания по полноте документации (см. «Замечания») и непокрытые утверждения (см. «Непокрытые инварианты»).

Базовые ревизии: BASE = `3da551b` (родитель `275827a`), REV = `275827a`. Коммиты «B15c:» — только `275827a`. Его файлы: `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`, `docs/decisions/0019-b15-sessions-fast.md`, `reports/coder-B15c.md`. Все в белом списке. `*.ipynb` и README занятий не менялись.

Код тестов: `/root/Hypothesis-Testing-Course/tests/test_B15c.py` (595 строк). В отчёт код не вставлен целиком: файл лежит в репозитории, а полный текст 50 тестов занял бы сотни строк. Имена и статусы тестов приведены ниже дословно из `-v`-прогона. Изменения вне файла: строка про `tests/test_B15c.py` добавлена в `tests/README.md` («Что уже есть»), без коммита.

## По инвариантам

### Границы коммитов «B15c:» (вне INV, спека «Границы» и белый список)
- `test_bnd_1_task_files_within_whitelist` — PASS
- `test_bnd_2_no_notebook_and_no_lesson_readme_in_task` — PASS
- `test_bnd_3_adr_section_and_progress_on_rev` — PASS

### INV-3: ноутбуки П3, 05, 12, 13 и README не менялись, ячеек b15-fast* нет
- `test_inv_3_notebooks_and_readmes_byte_equal_base[...]` — PASS (×8: по 4 ноутбука и 4 README, побайтно REV = BASE)
- `test_inv_3_no_b15_fast_cells_in_b15c_notebooks[П3|05|12|13]` — PASS
- `test_inv_3_selfcheck_detector_flags_inserted_fast_cell_and_substitution` — PASS (синтетика: вставленная `b15-fast` и новая подстановка в 05 детектором находятся; на BASE детектор молчит)

### INV-4: нет новых подстановок «A if FAST else B» относительно BASE
- `test_inv_4_no_new_substitution_in_b15c_notebooks` — PASS (в П3, 05, 12 подстановок нет; в 13 набор подстановок равен BASE, т.е. это прежние ADR 0010 D4)

### INV-5: решения ADR согласованы с ноутбуками
- `test_inv_5_heavy_rows_are_exactly_the_cells_ge_30s_and_timings_consistent` — PASS (ровно 4 строки: П3 `cell-085` (индекс 86), 05 `9aaf00dc248c` (70), 12 `gen024` (24), 12 `gen028` (28); индексы совпадают с ноутбуком; решение «не трогать: …»; 13 без строк ≥ 30 с)
- `test_inv_5_heavy_cells_listed_in_total_table_match_rows` — PASS
- `test_inv_5_fast_not_added_and_fast_decisions_absent[П3|05|12|13]` — PASS
- `test_inv_5_not_touch_cells_byte_equal_base` — PASS (ячейки «не трогать» по canonical JSON равны BASE)
- `test_inv_5_parameter_literals_in_adr_exist_in_cell[П3|05|12]` — PASS (литералы `range(100)`, `/ 101`, `"n_simulations": 150`, `reps=1500` есть в ячейках)
- `test_inv_5_gen024_repetitions_come_from_defining_cell` — PASS (в `gen024` литерала `reps` нет; умолчание `reps=3000` в `gen022`; вызов `compare_designs(r)`)
- `test_inv_5_no_admissible_reduction_by_se_rule[П3|05|12]` — PASS. Проверка арифметики правила отбора: при самом щадящем A = B/5 хотя бы один допуск не ≥ 3·SE. Расчёт по формулам спеки: П3 R_min ≈ 779 > 20; 05 SD R_min ≈ 314 > 30, доля R_min ≈ 265 > 30; 12 gen028 R_min ≈ 628 > 300.

### INV-6: исполнение с COURSE_FAST=1
- Не применяется, slow-тестов нет. Обоснование: ни один из четырёх ноутбуков в B15c не содержит `b15-fast*`, чтения `COURSE_FAST` или подстановок; ноутбуки побайтно равны BASE. Исполнять с FAST нечего.

### INV-7: по строке на тяжёлую ячейку, допуск и числа из выводов
- `test_inv_7_numbers_of_admissibility_come_from_cell_outputs[П3|05|12]` — PASS (числа `0.079`; `0.075`, `0.107`/«10.7 %», `0.066`; `0.083` есть в выводе ячейки и цитируются в пункте ADR)
- `test_inv_7_each_heavy_cell_has_tolerance_line_in_adr[П3|05|12 gen024|12 gen028]` — PASS (пункт ADR содержит «допуск» и «3·SE»)
- `test_inv_7_gen024_tolerance_numbers_present_not_rederived` — PASS (числа 0.019, 0.025, 600 записаны; пересчёт не выполнен, см. ниже)

### Пара 1 и условие B15d
- `test_inv_adr_pair1_counts_and_break_consistent_with_notebook` — PASS (code-ячеек до разреза: П3 35, 05 12, 12 18; время пары 1 ≥ суммы её тяжёлых ячеек: у 12 это 94.8 ≥ 37.5 + 33.4)
- `test_inv_adr_pair1_under_5min_and_b15d_not_required_statement` — PASS (25.2, 42.8, 94.8 с < 300 с; в ADR записано «B15d … не срабатывает»)
- `test_inv_adr_pair1_totals_within_whole_notebook_and_total_table` — PASS

### Критерий 7: итоговая таблица ADR и согласованность
- `test_crit_7_total_table_has_all_b15_lessons` — PASS (10, П4, П3, 05, 12, 13)
- `test_crit_7_total_table_pairs_match_readme_and_spec` — PASS (пар: 10 и 13 — 1, П4, П3, 05, 12 — 2; «## Две пары» в README тех же занятий, что и 2 пары)
- `test_crit_7_total_values_match_sections_and_notebooks` — PASS (max 58.0 / 107.9 / 37.5 / 11.9 согласованы с ячейками; индекс gen081 = 50)
- `test_crit_7_13_no_heavy_and_pm_sample_cells_exist_and_sum_to_44` — PASS (8 ячеек `pm.sample`-списка существуют, сумма 44.0; «тяжёлых нет»; в 13 нет `b15-*`)
- `test_crit_7_adr_has_cache_decision_and_b15c_section` — PASS
- `test_inv_adr_declares_05_measured_with_agg_deviation` — PASS
- `test_inv_adr_task_status_text_for_b15c_present` — PASS
- `test_readme_tests_lists_test_b15c` — PASS (читается из рабочего дерева, см. выше)

### Полный список статусов `-v` (REV)
Все 50 тестов PASSED. Итог: `50 passed in 0.66s`.

## Детектирующая сила

1. `B15C_REV=275827a^ pytest tests/test_B15c.py -q` → `26 failed, 24 passed in 1.09s`. Падают все тесты, которые читают раздел «Решение (B15c)» / итоговую таблицу, строки ADR и PROGRESS (`test_bnd_3`, `test_inv_5_heavy_*`, `test_inv_5_fast_not_added_*`, `test_inv_5_not_touch_*`, `test_inv_5_no_admissible_*`, `test_inv_7_*` (кроме `numbers_of_admissibility`), `test_inv_adr_pair1_*`, `test_crit_7_*`, `test_inv_adr_declares_05_*`, `test_inv_adr_task_status_*`). Проходят те, что не зависят от ADR: REV = BASE для ноутбуков (тождество), детектор, границы, README.

2. Мутации (в памяти, через подмену читателей; файлы и коммиты не менялись): `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/mutate2.py`

```
[baseline] failing 0: []
[M6 no 3SE for 05] failing 2: [test_inv_5_no_admissible_reduction_by_se_rule[05,...], test_inv_7_each_heavy_cell_has_tolerance_line_in_adr[05,...]]
[M9 p-hat text changed] failing 1: [test_inv_7_numbers_of_admissibility_come_from_cell_outputs[П3,cell-085,...]]
[M9b 05 error rate in ADR changed] failing 1: [test_inv_7_numbers_of_admissibility_come_from_cell_outputs[05,9aaf00dc248c,...]]
[M11 П3 byte change] failing 1: [test_inv_3_notebooks_and_readmes_byte_equal_base[...]]
[M10 П3 with b15-fast cell] failing 4: [test_inv_3_notebooks_and_readmes_byte_equal_base, test_inv_3_no_b15_fast_cells[П3], test_inv_5_heavy_rows_are_exactly..., test_inv_adr_pair1_counts...]
[M12 П3 substitution-like edit] failing 2: [test_inv_3_notebooks_and_readmes_byte_equal_base, test_inv_5_not_touch_cells_byte_equal_base]
[M13 П3 trailing byte] failing 1: [test_inv_3_notebooks_and_readmes_byte_equal_base[...]]
[baseline-05 identity] failing 0: []
[restored] failing 0: []
```

Ранний прогон мутаций (без параметризованных тестов) и пункт M1–M5, M7, M8 (решение FAST в строке П3, неверный индекс 05, занижённая пара 1 у 12, удалённое «B15d», удалённая строка 13 в итоговой таблице, неверный индекс 13, неверная сумма pm.sample) тоже ловятся нужными тестами; скрипт: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/mutate.py`. Во время мутаций обнаружен пробел (M9): числа в пункте ADR не сверялись с выводом ячейки. Добавлена проверка `test_inv_7_numbers_of_admissibility_come_from_cell_outputs`.

## Полный лог прогона
- Свой файл: `.venv-tests/bin/pytest tests/test_B15c.py -v` → `50 passed in 0.66s`.
- Полный набор: `.venv-tests/bin/pytest tests/ -q -m "not slow"` → `2053 passed, 2 skipped, 37 deselected in 1339.24s (0:22:19)`, EXIT=0. Лог: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/full_not_slow.log`. Прогон занял 22 минуты, так как часть тестов запускает вложенные наборы. Первый запуск прервал мой `timeout 580`, он не дал результата; повтор без лимита дал результат выше.

## Замечания (не тестовые FAIL, для ревьюера)
1. **Колонка «FAST=True, с» пуста для всех четырёх тяжёлых ячеек** («—»). Спека требует в таблице для всех тяжёлых ячеек. Кодер не замерял, так как допустимого A нет и подстановки не будет. Логика обоснована, но формально столбец не заполнен. Ни один инвариант INV-3…7 это не требует, поэтому тест не падает.
2. **05 замерено с `MPLBACKEND=Agg`**, а спека требует замер без `Agg`. Отклонение честно записано в ADR («Отклонение для 05»), и тест его фиксирует. Времена 05 (157.4 / 107.9 / 42.8 с) зависят от этого режима.
3. **Правило отбора 5–10× против INV-5 (B/A ≥ 2).** Для 12 `gen028` решение «не трогать» опирается на 5–10×: допуск выполним лишь при сокращении ≈ в 2.4 раза. Тест проверяет решение по более строгому чтению (5–10×). Кодер уже записал это как кандидат в PROGRESS.

## Непокрытые инварианты и утверждения
- **Все времена в ADR** (весь ноутбук, пара 1, максимум, «остальные ячейки < 17 с»): тесты проверяют согласованность таблиц между собой и с ноутбуком, но не сами цифры. Перепроверка требует nbclient-прогона П3 (≈86 с), 05 (≈157 с, с `Agg`), 12 (≈146 с) и 13 (≈81 с). Спека для B15c не требует slow-прогона, поэтому не выполнено. Если нужно, это отдельный замер.
- **Полнота списка тяжёлых ячеек** (нет ли других ячеек ≥ 30 с): тестер не может проверить без замера.
- **gen024, допуск 0.019 и 3·SE 0.025 при A = 600**: формула SE для разности двух стратифицированных оценок в спеке не задана. Тест проверяет только наличие чисел в пункте ADR.
- **Числа из текста в 05 и 12, кроме допусков** (например, «AUC 0.63» в тексте ячейки П3): не входят в INV-7 B15c и не проверены.

Что сделано по ограничениям задачи: ничего не закоммичено, `reports/tester-B15c.md` не записан (по указанию вернуть отчёт текстом). Полный текст тестов не вставлен (см. выше, код в файле).
