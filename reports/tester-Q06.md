# Тест-отчёт Q06 (круг 2)

> Отчёт перенесён форманом. Отчёт круга 1 — ниже, после разделителя.

Вердикт тестера: ALL_PASS. Не-slow 26 passed (4 deselected по `-m slow`, `build_site` исключён). Slow 3 passed (42 с). Коммитов нет, материалы курса не трогались.

Изменены только `/root/Hypothesis-Testing-Course/tests/test_Q06.py` (функция INV-3 slow и новый детектор) и `/root/Hypothesis-Testing-Course/tests/README.md` (строка в «История правок»). Сборку сайта и полный корпус не запускал.

## Что сделано

1. **Сравнение cell-039.** `_plain(cell-039)` свежего прогона сравнивается с сохранённым на REV. Дрейф есть. Строки 6000 (GST, mSPRT): (0.025, 0.018), (0.024, 0.011), (0.023, 0.004), (0.025, 0.004). Сохранённые значения: GST 0.029, 0.026, 0.024, 0.025.
2. **Без дрейфа.** Текущие проверки оставлены без изменений, в ветке `else`.
3. **При дрейфе.** Вызывается `warnings.warn` (INFO, Q05) и предикат `_drift_z_violations(rates)`. Он проверяет Z = (r − 0.025)/√(r(1−r)/2000) одним знаком, не |Z|, при r = 0 Z = −∞:
   - все 8 значений GST и mSPRT при 6000: Z < 3;
   - mSPRT в строках 300/0.2 (обе): Z < 3.
   
   Конкретные 2.9%, Z1–Z3 в этой ветке не проверяются.
4. **Безусловно в обеих ветках:** `{K}` ∈ [1.30, 1.42], минимум NI > 0.2 п.п. и дней ниже границы 0.
5. **Новый не-slow детектор** `test_inv_3_detector_drift_predicate_on_saved_table_and_substitution`: предикат на сохранённой таблице REV проходит, после подмены GST 6000/0.2/«Как есть» 0.029 → 0.040 падает.

**Расхождение с постановкой.** Z для 0.040 равен 3.42, а не 4.9. Значение 4.9 соответствует доле около 0.0485. Подмена оставлена по постановке (0.040). Детектор всё равно срабатывает, потому что 3.42 ≥ 3.

Slow-тест читает REV через `git show`, а ядро исполняет префикс из REV, не из рабочего дерева. Незакоммиченные правки Q07 в `practice.ipynb` на него не влияют. Данные `П4/data` не менялись.

## Код (новые части)

```python
DRIFT_Z_LIMIT = 3.0
DRIFT_300_KEYS = ((300, 0.2, "Как есть"), (300, 0.2, "С порогом"))

def _z_one_sided(r, n=2000):
    return -math.inf if r <= 0 else _z_of(r, n)

def _drift_z_violations(rates):
    errs = []
    if len(rates) != 8: errs.append(...)
    at6000 = sorted(k for k in rates if k[0] == 6000)
    if len(at6000) != 4: errs.append(...)
    for k in at6000:
        for name, r in zip(("GST", "mSPRT"), rates[k]):
            z = _z_one_sided(r)
            if not z < DRIFT_Z_LIMIT: errs.append(f"{k} {name} = {r}: Z = {z:.2f} ≥ 3 ...")
    for k in DRIFT_300_KEYS:
        if k not in rates: errs.append(...); continue
        z = _z_one_sided(rates[k][1])
        if not z < DRIFT_Z_LIMIT: errs.append(f"{k} mSPRT = {rates[k][1]}: Z = {z:.2f} ≥ 3 ...")
    return errs
```

Slow-тест: `if _plain(fresh cell-039) != _plain(saved cell-039)` → `warnings.warn(...)` + `errs += _drift_z_violations(rates)`; иначе прежние проверки Z1–Z3 и максимума GST; затем безусловные K и NI; `assert not errs`.

Детектор (не slow):
```python
saved = _cell039_rates(_nb(REV, P4))
assert not _drift_z_violations(saved)
sub = dict(saved); sub[(6000, 0.2, "Как есть")] = (0.040, saved[(6000, 0.2, "Как есть")][1])
assert any("0.04" in e and "Z = 3.42" in e for e in _drift_z_violations(sub))
```

## Логи

Slow (`-m slow -v`):
```
tests/test_Q06.py ...   [100%]
UserWarning: INFO дрейф окружения: text/plain cell-039 в прогоне отличается от сохранённого (строки 6000 (GST, mSPRT): [(0.025, 0.018), (0.024, 0.011), (0.023, 0.004), (0.025, 0.004)]); проверяется качественный текст R4 (Z < 3), точные числа — не-slow INV-3
3 passed, 27 deselected, 1 warning in 42.43s
```

Не-slow (`-m "not slow" -k "not build_site"`):
```
collected 30 items / 4 deselected / 26 selected
26 passed, 3 warnings in 2.59s
```
Предупреждения относятся к `test_info_beyond_spec_hints` (вне Q06, кандидаты).

Детектор отдельно:
```
test_inv_3_detector_drift_predicate_on_saved_table_and_substitution PASSED
```

Предикат на таблице с подменой:
```
(6000, 0.2, 'Как есть') GST = 0.04: Z = 3.42 ≥ 3 (утверждение «не превышает … на три MCSE» неверно)
```

Предикат на сохранённой таблице REV возвращает пустой список (8 строк).

Поправка в `tests/README.md`: добавлена строка «История правок: Q06 (круг 2, по ревью круга 1)». Файлы не закоммичены; `git status` показывает `tests/test_Q06.py` (untracked) и `tests/README.md` (modified).

---

# Тест-отчёт Q06

> Отчёт перенесён форманом из финального сообщения тестера (тестер не пишет .md-отчёты).

## Сводка
- Инвариантов в спеке: 6 (INV-1…INV-6). Общие Q-INV-A/B/D проверены отдельными тестами, Q-INV-C встроен в INV-1…INV-4.
- Покрыто тестами: 6 из 6, плюс Q-INV-A/B/D. Детектор есть у каждого инварианта и у двух общих правил (8 детекторов).
- Не-slow (`tests/test_Q06.py -m "not slow"`): 26 прошли, 0 упали.
- Slow: 2 прошли, 1 упал (`test_inv_3_slow_p4_prefix_stop_conditions_on_fresh_run`). Причина: свежий прогон префикса П4 в текущем `.venv-tests` даёт другую таблицу `cell-039`, и стоп-условие R4 нарушено (Z1 = −0.1).
- Детекторный прогон на `Q06_REV=910c2f4^` (состояние до задачи): 11 REV-тестов упали как и должны, все 8 детекторов сработали.
- Полный корпус `pytest tests/ -q -m "not slow"`: 2225 passed, 2 skipped, 47 deselected за 1260 с. Прогон шёл до добавления slow-теста; не-slow набор файла с тех пор не менялся. Два skipped в Q06 не относятся (в Q06 не-slow пропусков нет).
- Вердикт тестера: **SOME_FAIL**.

Контекст: REV = `910c2f4` (единственный коммит «Q06:», меняющий ноутбуки), BASE = `910c2f4^` = `31abd46`. Тест-файл: `/root/Hypothesis-Testing-Course/tests/test_Q06.py` (959 строк, 29 тестов: 26 не-slow и 3 slow). Строка в README добавлена в `/root/Hypothesis-Testing-Course/tests/README.md` (строка 101, «Что уже есть»). Ничего не закоммичено. Файл `reports/tester-Q06.md` не записан: отчёт возвращён текстом по запросу.

## По инвариантам

### INV-1: в П4 нет «при любом дне остановки»; `cell-068` содержит R5; «97–100%» по `cell-067`
- Тесты: `test_inv_1_cell068_text_and_no_phrase_on_rev` PASS; `test_inv_1_cell068_numbers_match_cell067_on_rev` PASS; `test_inv_1_detector_power_on_base` PASS (детектор).
- Ключевой фрагмент:
```python
t = _src(_by_id(nb, "cell-068"))
if t != _apply(_src(_by_id(base, "cell-068")), [(R5_OLD, R5_NEW)]):
    errs.append("cell-068 ≠ BASE + R5")
...
pct = tok.endswith("%") or ("." not in tok and "," not in tok)  # «97–100%»: 97 — процент
ok = any(abs(100 * x - v) <= 0.5 for x in fracs) if pct else any(abs(x - v) <= PRINT_TOL for x in fracs)
```
- Значения: новые числа `cell-068` = {97, 100%}. Строки «до дня 7» `cell-067`: минимум 0.974, максимум 1.000, то есть «97–100%».
- Лог:
```
tests/test_Q06.py::test_inv_1_cell068_text_and_no_phrase_on_rev PASSED
tests/test_Q06.py::test_inv_1_cell068_numbers_match_cell067_on_rev PASSED
tests/test_Q06.py::test_inv_1_detector_power_on_base PASSED
```

### INV-2: `q06-p3-mcse` одна, code, после `cell-085`; `cell-086` говорит «в этом прогоне»
- Тесты: `test_inv_2_cell_structure_and_values_on_rev` PASS; `test_inv_2_cell086_text_on_rev` PASS; `test_inv_2_detector_power_on_base` PASS.
- Значения: R = 100; MCSE из stream 0.027 против расчёта √(0.079·0.921/100) = 0.02697 (|Δ| = 0.00003 ≤ 0.001); Z из stream 1.1 против (0.079−0.05)/0.02697 = 1.075 (|Δ| = 0.025 ≤ 0.15). Новые числа `cell-086`: 0.027, 0.05, 1.1, 100, все допустимы.
- Лог:
```
tests/test_Q06.py::test_inv_2_cell_structure_and_values_on_rev PASSED
tests/test_Q06.py::test_inv_2_cell086_text_on_rev PASSED
tests/test_Q06.py::test_inv_2_detector_power_on_base PASSED
```

### INV-3: `q06-p4-aa-mcse`, `cell-041`, стоп-условия R4
- Тесты (не-slow): `test_inv_3_aa_cell_structure_stream_and_stop_conditions_on_rev` PASS; `test_inv_3_cell041_text_on_rev` PASS; `test_inv_3_detector_power_on_base` PASS.
- Тест (slow): `test_inv_3_slow_p4_prefix_stop_conditions_on_fresh_run` **FAIL** (см. раздел «Slow» ниже).
- Допуск на печатные MCSE и зазоры: см. раздел «Отступления от спеки».
- Ключевой фрагмент (проверка округления через интервал доли):
```python
def _print_consistent(fn, printed, rate, steps=10000):
    for k in range(steps + 1):
        r = rate - 0.0005 + 0.001 * k / steps
        if abs(fn(r) - printed) <= PRINT_TOL + 1e-9:
            return True
    return False
```
- Значения (сохранённый вывод): плейсхолдеры V = 2.9%, Z1 = 1.1, P1 = 2.8%, Z2 = 0.8, P2 = 3.3%, Z3 = 2.0. Зазоры и доли из stream совпадают с `cell-039` в пределах 0.0005.
- Лог (не-slow):
```
tests/test_Q06.py::test_inv_3_aa_cell_structure_stream_and_stop_conditions_on_rev PASSED
tests/test_Q06.py::test_inv_3_cell041_text_on_rev PASSED
tests/test_Q06.py::test_inv_3_detector_power_on_base PASSED
```

### INV-4: `q06-p4-cohort` и `cell-078`
- Тесты: `test_inv_4_cohort_cell_matches_independent_recompute_on_rev` PASS; `test_inv_4_cell078_text_on_rev` PASS; `test_inv_4_detector_power_on_base` PASS.
- Значения: пересчёт ожидаемой оценки = 0.2716 п.п., stream = 0.272 (|Δ| = 0.0004 ≤ 0.0005). Отношение пересчёта 1.3580, stream 1.36 (|Δ| = 0.002 ≤ 0.005). Параметры E = 0.010, L = 0.002, T = 4.0 разобраны из `cell-072`. Веса 2800 (пн–пт) и 3500 (сб, вс) от 2026-09-07.
- Ключевой фрагмент:
```python
if t != _apply(_src(_by_id(base, "cell-078")), [(R7_OLD, _fill(R7_NEW, K=K))]):
    errs.append("cell-078 ≠ BASE + R7 (с {K} из stream q06-p4-cohort)")
```
- Лог:
```
tests/test_Q06.py::test_inv_4_cohort_cell_matches_independent_recompute_on_rev PASSED
tests/test_Q06.py::test_inv_4_cell078_text_on_rev PASSED
tests/test_Q06.py::test_inv_4_detector_power_on_base PASSED
```

### INV-5: `q06-p4-ni-min` между `cell-086` и `cell-087`; `cell-087` неизменна
- Тесты (не-slow): `test_inv_5_ni_cell_position_and_stream_on_rev` PASS; `test_inv_5_cell087_unchanged_on_rev` PASS; `test_inv_5_detector_power_on_base` PASS.
- Тесты (slow): `test_inv_5_slow_p4_prefix_executes_and_qualitative_conditions` PASS; `test_inv_5_slow_stream_equals_saved_or_drift_skip` PASS (stream `cell-086` и `q06-p4-ni-min` совпали побайтно, skip не понадобился).
- Значения: минимум +0.297 п.п. на день 11 (> 0.2); верхние границы «Отмены» +0.43, +0.34, +0.36; 0.297 ≤ 0.34 + 0.005; дней ниже границы NI: 0.
- Лог:
```
tests/test_Q06.py::test_inv_5_ni_cell_position_and_stream_on_rev PASSED
tests/test_Q06.py::test_inv_5_cell087_unchanged_on_rev PASSED
tests/test_Q06.py::test_inv_5_detector_power_on_base PASSED
tests/test_Q06.py::test_inv_5_slow_p4_prefix_executes_and_qualitative_conditions PASSED
tests/test_Q06.py::test_inv_5_slow_stream_equals_saved_or_drift_skip PASSED
```

### INV-6: структура, формат, белый список, ADR, сборка сайта (+ Q-INV-A/B/D)
- Тесты: `test_inv_6_structure_p3_p4_on_rev` PASS; `test_inv_6_json_format_roundtrip_on_rev_and_base` PASS; `test_inv_6_commit_files_within_whitelist` PASS; `test_inv_6_adr_has_required_terms_on_rev` PASS; `test_inv_6_build_site_exit_zero` PASS; `test_qinv_a_…` PASS; `test_qinv_d_only_p3_p4_notebooks_changed` PASS; детекторы `test_inv_6_detector_structure_flags_base`, `test_qinv_d_detector_foreign_notebook_is_flagged`, `test_whitelist_detector_flags_foreign_files` PASS.
- Ключевой фрагмент:
```python
if _ids(nb) != exp_ids:  # exp_ids = BASE + вставки R1/R3/R6/R8
    return errs + [f"список id ≠ BASE + вставки {sorted(INSERTS[rel])}; новые на REV: {added}"]
```

## Slow (`pytest tests/test_Q06.py -v -m slow`), вывод целиком
```
tests/test_Q06.py::test_inv_5_slow_p4_prefix_executes_and_qualitative_conditions PASSED [ 33%]
tests/test_Q06.py::test_inv_5_slow_stream_equals_saved_or_drift_skip PASSED [ 66%]
tests/test_Q06.py::test_inv_3_slow_p4_prefix_stop_conditions_on_fresh_run FAILED [100%]

E       AssertionError: стоп-условия спеки в прогоне П4 нарушены:
E         в прогоне Z1 = -0.1 не в (0, 3): текст R4 про «выше 2.5%» неверен
UserWarning: INFO дрейф окружения: text/plain cell-039 в прогоне отличается от сохранённого
  (строки 6000: [(0.023, 0.004), (0.025, 0.004), (0.025, 0.018), (0.024, 0.011)])
====== 1 failed, 2 passed, 26 deselected, 1 warning in 34.94s ======
```
Сравнение свежего прогона с сохранёнными выводами (`/tmp/…/scratchpad/drift_p4.log`): `cell-067`, `cell-086`, `q06-p4-cohort`, `q06-p4-ni-min` совпали; `cell-039` (A/A-таблица) и `q06-p4-aa-mcse` — нет.

| строка (6000) | GST сохр. | GST свеж. | mSPRT сохр. | mSPRT свеж. |
|---|---|---|---|---|
| 0.5 / Как есть | 0.024 | 0.023 | 0.004 | 0.004 |
| 0.5 / С порогом | 0.025 | 0.025 | 0.004 | 0.004 |
| 0.2 / Как есть | 0.029 | 0.025 | 0.013 | 0.018 |
| 0.2 / С порогом | 0.026 | 0.024 | 0.011 | 0.011 |

Текст `cell-041` «Самое большое, 2.9% у GST … выше 2.5% на 1.1 MCSE» в этой среде не воспроизводится: зазор −0.1 MCSE. Инвариант INV-3 требует все {Z*} ∈ (0, 3), поэтому это нарушение, а не дефект теста. Тесты не-slow проверяют сохранённые выводы REV и проходят.

## Отступления от спеки (для ревьюера)
1. **Допуск печати (INV-3).** Спека даёт MCSE ±0.0001 и зазор ±0.15, но `display.float_format` печатает 3 знака. Пример: строка 6000 / 0.5 / С порогом, GST печатается 0.004; при r = 0.025 расчёт 0.00349 даёт |Δ| = 0.0005 и не проходит строгий допуск. Поэтому печатное значение сверяется с округлением для некоторого r из интервала округления доли (допуск 0.0005, как у кодера). Для INV-2 допуск 0.001 и 0.15 оставлен из спеки.
2. **Пробел в спеке.** Список стоп-условий R4 упоминает только Z2 ≤ 0 и Z ≥ 3, но не Z1 ≤ 0. При этом INV-3 требует Z ∈ (0, 3) для всех Z, а текст «выше 2.5% на {Z1}» без Z1 > 0 неверен. Нужно решение: добавить Z1 ≤ 0 в стоп-список.
3. **Воспроизводимость (блокер для R4).** Как описано выше, `cell-039` в текущем `.venv-tests` не воспроизводит сохранённую таблицу для трафика 6000. Это вопрос окружения (Q05) или переформулировки R4, а не правки теста.
4. **Не проверяется машинно.** Корректность самих утверждений (одновременное покрытие GST и mSPRT, модель новизны 1.36, рассуждение о NI) — задача ревьюера по `stats-review`. Тесты проверяют текст и числа.
5. **Не покрыто.** Критерий «время ноутбуков растёт < 1 с» тестом не проверяется (данные кодера: 0.016–0.029 с на ячейку). Прогон П3 в slow не выполнялся (спека требует slow только для П4); дрейф `cell-085`, о котором сообщил кодер, я не перепроверял.
6. **Сверх спеки (только информационно).** `держат уровень` в лекциях 12 и 15 (кандидаты в PROGRESS); `Pandas4Warning` в `cell-077` П4.

## Полный лог (не-slow), `tests/test_Q06.py`
```
collected 28 items / 2 deselected / 26 selected
tests/test_Q06.py::test_inv_1_cell068_text_and_no_phrase_on_rev PASSED
tests/test_Q06.py::test_inv_1_cell068_numbers_match_cell067_on_rev PASSED
tests/test_Q06.py::test_inv_1_detector_power_on_base PASSED
tests/test_Q06.py::test_inv_2_cell_structure_and_values_on_rev PASSED
tests/test_Q06.py::test_inv_2_cell086_text_on_rev PASSED
tests/test_Q06.py::test_inv_2_detector_power_on_base PASSED
tests/test_Q06.py::test_inv_3_aa_cell_structure_stream_and_stop_conditions_on_rev PASSED
tests/test_Q06.py::test_inv_3_cell041_text_on_rev PASSED
tests/test_Q06.py::test_inv_3_detector_power_on_base PASSED
tests/test_Q06.py::test_inv_4_cohort_cell_matches_independent_recompute_on_rev PASSED
tests/test_Q06.py::test_inv_4_cell078_text_on_rev PASSED
tests/test_Q06.py::test_inv_4_detector_power_on_base PASSED
tests/test_Q06.py::test_inv_5_ni_cell_position_and_stream_on_rev PASSED
tests/test_Q06.py::test_inv_5_cell087_unchanged_on_rev PASSED
tests/test_Q06.py::test_inv_5_detector_power_on_base PASSED
tests/test_Q06.py::test_inv_6_structure_p3_p4_on_rev PASSED
tests/test_Q06.py::test_inv_6_json_format_roundtrip_on_rev_and_base PASSED
tests/test_Q06.py::test_inv_6_commit_files_within_whitelist PASSED
tests/test_Q06.py::test_inv_6_adr_has_required_terms_on_rev PASSED
tests/test_Q06.py::test_inv_6_build_site_exit_zero PASSED
tests/test_Q06.py::test_qinv_a_no_readme_hours_passports_touched PASSED
tests/test_Q06.py::test_qinv_d_only_p3_p4_notebooks_changed PASSED
tests/test_Q06.py::test_inv_6_detector_structure_flags_base PASSED
tests/test_Q06.py::test_qinv_d_detector_foreign_notebook_is_flagged PASSED
tests/test_Q06.py::test_whitelist_detector_flags_foreign_files PASSED
tests/test_Q06.py::test_info_beyond_spec_hints PASSED
====== 26 passed, 3 deselected, 3 warnings in 2.62s ======
```
Предупреждения (информационные): `держат уровень` в `12. Кластерные AB тесты` cell-029 и `15. Interleaving тестирование` (без id), `Pandas4Warning` в П4 cell-077.

## Детекторный прогон (`Q06_REV=910c2f4^`, не-slow)
```
FAILED test_inv_1_cell068_text_and_no_phrase_on_rev
FAILED test_inv_1_cell068_numbers_match_cell067_on_rev
FAILED test_inv_2_cell_structure_and_values_on_rev
FAILED test_inv_2_cell086_text_on_rev
FAILED test_inv_3_aa_cell_structure_stream_and_stop_conditions_on_rev
FAILED test_inv_3_cell041_text_on_rev
FAILED test_inv_4_cohort_cell_matches_independent_recompute_on_rev
FAILED test_inv_4_cell078_text_on_rev
FAILED test_inv_5_ni_cell_position_and_stream_on_rev
FAILED test_inv_6_structure_p3_p4_on_rev
FAILED test_inv_6_adr_has_required_terms_on_rev
=========== 11 failed, 15 passed, 3 deselected in 2.80s ===========
```
Примеры причин: «markdown cell-068: осталась фраза «при любом дне остановки»», «q06-p3-mcse: ячеек 0, ожидалась 1», «нет ячейки q06-p4-cohort». 15 прошедших: 8 детекторов и 7 тестов, не зависящих от REV (белый список, Q-INV-A/D, сборка сайта, неизменность `cell-087` при REV = BASE, формат JSON).

## README
В `tests/README.md` добавлена строка для `tests/test_Q06.py` в «Что уже есть». Тесты, читающие README (B01, B03, B06b, B30, meta_structure, Q06), после правки: 696 passed, 2 skipped.

## Файлы
- Тест: `/root/Hypothesis-Testing-Course/tests/test_Q06.py`
- README: `/root/Hypothesis-Testing-Course/tests/README.md`
- Логи прогонов: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q06_notslow.log`, `…/q06_slow.log`, `…/q06_detector.log`, `…/full_notslow.log`, `…/drift_p4.log`

Примечания: в `git status` есть неотслеживаемый `specs/Q07.md`, не мой, не трогал. В одном из ответов инструмента была строка о смене даты; к задаче она не относится, на неё я не опирался.
