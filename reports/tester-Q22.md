# Тест-отчёт Q22

Объект: П4 `practice.ipynb` (`cell-082`, `cell-084`). Спека: `specs/Q22.md`. Тесты: `tests/test_Q22.py`.
BASE = `8cfb470c2` (родитель первого коммита «Q22:», `aec3915`). REV = `aec391581` (последний коммит «Q22:», меняющий *.ipynb).
HEAD на момент прогона — `3ea96e2` (Q24, не Q22); тесты Q22 читают REV через `git show`, не HEAD.

## Сводка
- Инвариантов в спеке: 6 (INV-1…INV-6) + общий Q-INV-B (белый список коммитов, спека требует его в том же файле)
- Покрыто тестами: 6 из 6 + Q-INV-B; тестов 17 (16 не-slow, 1 slow)
- Прошло / упало (test_Q22.py): 17 / 0 (slow INV-6 прогнан один раз: 1 passed, 39 с)
- Вердикт тестера: SOME_FAIL

Почему SOME_FAIL, хотя все инварианты Q22 PASS:
1. `tests/test_B06c.py::test_inv_1_head_executes_without_errors_and_outputs_match_head` (slow, крит. 7 спеки) — FAIL,
   1 расхождение: `cell-032`. Эталон этого теста — не HEAD: `_nb()` читает рабочее дерево (`_blob(None, …)` →
   `read_text`), а в рабочем дереве есть незакоммиченная правка `cell-032` (вывод из трёх строк, относится к Q23). Исполнение
   HEAD-копии дало одну строку, совпадающую с HEAD. Это наблюдение по коду и логу; причину не чинил (не моя зона).
2. `tests/test_Q17.py::test_inv_7_boundaries` (не Q22) — FAIL при полном не-slow прогоне корпуса: ядро
   `07.../lecture.ipynb` ≠ базе Q17, потому что коммит `e68eab3` (Q26) меняет лекцию 07; Q17 INV-7 его не учитывает.
   Красный не из-за Q22; Q22 лекцию 07 не трогает.

Существующие тесты, которых касается правка: `test_Q05` (A-INV-3, не-slow) — зелёный; `test_B06c` и `test_Q16` (не-slow) — зелёные; вместе с `test_Q05` 58 passed, 4 deselected.

## По инвариантам

### INV-1: числа cell-084 подтверждаются выводом cell-082 по значению (Q-INV-C, крит. 3); детекторы на BASE и в памяти

### INV-1
- Тест: `tests/test_Q22.py::test_inv_1_rev_cell_084_numbers_confirmed_by_cell_082_output`
- Статус: PASS
- Код теста:
```python
def test_inv_1_rev_cell_084_numbers_confirmed_by_cell_082_output():
    """INV-1 (Q-INV-C, крит. 3): каждое число cell-084 подтверждается выводом cell-082 по значению (id, pct)."""
    unc = _unconfirmed_084(_nb(REV))
    print(f"\nREV={REV[:9]}: токены cell-084 = {_tokens(_src(_by_id(_nb(REV), CELL_TXT)))}; "
          f"не подтверждены = {unc}")
    assert unc == [], f"не подтверждены выводом cell-082: {unc}"
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q22.py::test_inv_1_rev_cell_084_numbers_confirmed_by_cell_082_output PASSED [100%]

==================================== PASSES ====================================
_________ test_inv_1_rev_cell_084_numbers_confirmed_by_cell_082_output _________
----------------------------- Captured stdout call -----------------------------

REV=aec391581: токены cell-084 = ['2.5', '2.54', '3.4', '4.4', '3.8', '3']; не подтверждены = []
=========================== short test summary info ============================
PASSED tests/test_Q22.py::test_inv_1_rev_cell_084_numbers_confirmed_by_cell_082_output
============================== 1 passed in 0.16s ===============================
```

### INV-1
- Тест: `tests/test_Q22.py::test_inv_1_detector_base_unconfirmed_is_exactly_2_54`
- Статус: PASS
- Код теста:
```python
def test_inv_1_detector_base_unconfirmed_is_exactly_2_54():
    """INV-1 (детектор на BASE): в родителе «2.54» не подтверждён выводом cell-082 — других нет."""
    unc = _unconfirmed_084(_nb(BASE))
    print(f"\nBASE={BASE[:9]}: не подтверждены = {unc}")
    assert unc == ["2.54"], unc
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q22.py::test_inv_1_detector_base_unconfirmed_is_exactly_2_54 PASSED [100%]

==================================== PASSES ====================================
_____________ test_inv_1_detector_base_unconfirmed_is_exactly_2_54 _____________
----------------------------- Captured stdout call -----------------------------

BASE=8cfb470c2: не подтверждены = ['2.54']
=========================== short test summary info ============================
PASSED tests/test_Q22.py::test_inv_1_detector_base_unconfirmed_is_exactly_2_54
============================== 1 passed in 0.13s ===============================
```

### INV-1
- Тест: `tests/test_Q22.py::test_inv_1_detector_mutated_2_55_in_memory_fails`
- Статус: PASS
- Код теста:
```python
def test_inv_1_detector_mutated_2_55_in_memory_fails():
    """INV-1 (детектор в памяти): «2.54%» заменено на «2.55%» в REV — детектор обязан назвать «2.55»."""
    nb = _nb(REV)
    c = _by_id(nb, CELL_TXT)
    c["source"] = _src(c).replace("2.54%", "2.55%")
    unc = _unconfirmed_084(nb)
    print(f"\nмутация 2.54→2.55 в памяти: не подтверждены = {unc}")
    assert "2.55" in unc, unc
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q22.py::test_inv_1_detector_mutated_2_55_in_memory_fails PASSED [100%]

==================================== PASSES ====================================
_______________ test_inv_1_detector_mutated_2_55_in_memory_fails _______________
----------------------------- Captured stdout call -----------------------------

мутация 2.54→2.55 в памяти: не подтверждены = ['2.55']
=========================== short test summary info ============================
PASSED tests/test_Q22.py::test_inv_1_detector_mutated_2_55_in_memory_fails
============================== 1 passed in 0.12s ===============================
```

### INV-2: stream cell-082: формат, доля = таблице ±0.0005, MCSE = √(r(1−r)/N) с 3 значащими цифрами, путей = default n_paths (крит. 2)

### INV-2
- Тест: `tests/test_Q22.py::test_inv_2_rev_stream_cell_082_format_share_mcse_paths`
- Статус: PASS
- Код теста:
```python
def test_inv_2_rev_stream_cell_082_format_share_mcse_paths():
    """INV-2 (крит. 2): stream cell-082 на REV — одна строка формата, доля = таблице ±0.0005, MCSE = √(r(1−r)/N),
    3 значащие цифры, путей = default n_paths."""
    c = _by_id(_nb(REV), CELL_DEV)
    print(f"\nREV stdout cell-082: {_stdout(c)!r}")
    errs = _inv2_errors(_nb(REV))
    assert errs == [], errs
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q22.py::test_inv_2_rev_stream_cell_082_format_share_mcse_paths PASSED [100%]

==================================== PASSES ====================================
____________ test_inv_2_rev_stream_cell_082_format_share_mcse_paths ____________
----------------------------- Captured stdout call -----------------------------

REV stdout cell-082: 'Внеплановый взгляд по тренду: доля 0.0254, MCSE 0.000157, путей 1,000,000\n'
=========================== short test summary info ============================
PASSED tests/test_Q22.py::test_inv_2_rev_stream_cell_082_format_share_mcse_paths
============================== 1 passed in 0.16s ===============================
```

### INV-2
- Тест: `tests/test_Q22.py::test_inv_2_detector_mcse_doubled_in_memory_fails`
- Статус: PASS
- Код теста:
```python
def test_inv_2_detector_mcse_doubled_in_memory_fails():
    """INV-2 (детектор в памяти): MCSE ×2 (0.000157 → 0.000314) в stream — проверка обязана упасть."""
    nb = _nb(REV)
    c = _by_id(nb, CELL_DEV)
    idx = next(i for i, o in enumerate(c["outputs"]) if o.get("output_type") == "stream")
    c["outputs"][idx]["text"] = _stdout(c).replace("MCSE 0.000157", "MCSE 0.000314")
    errs = _inv2_errors(nb)
    print(f"\nMCSE ×2 в памяти: ошибки = {errs}")
    assert errs and any("MCSE" in e for e in errs), errs
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q22.py::test_inv_2_detector_mcse_doubled_in_memory_fails PASSED [100%]

==================================== PASSES ====================================
_______________ test_inv_2_detector_mcse_doubled_in_memory_fails _______________
----------------------------- Captured stdout call -----------------------------

MCSE ×2 в памяти: ошибки = ['MCSE 0.000314 ≠ √(r(1−r)/N) = 0.000157337']
=========================== short test summary info ============================
PASSED tests/test_Q22.py::test_inv_2_detector_mcse_doubled_in_memory_fails
============================== 1 passed in 0.13s ===============================
```

### INV-2
- Тест: `tests/test_Q22.py::test_inv_2_detector_base_without_stream_fails`
- Статус: PASS
- Код теста:
```python
def test_inv_2_detector_base_without_stream_fails():
    """INV-2 (детектор на BASE): в родителе stream cell-082 отсутствует — проверка обязана упасть."""
    errs = _inv2_errors(_nb(BASE))
    print(f"\nBASE (stream отсутствует): ошибки = {errs}")
    assert errs, "на BASE проверка прошла, хотя stream отсутствует"
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q22.py::test_inv_2_detector_base_without_stream_fails PASSED  [100%]

==================================== PASSES ====================================
________________ test_inv_2_detector_base_without_stream_fails _________________
----------------------------- Captured stdout call -----------------------------

BASE (stream отсутствует): ошибки = ["stdout cell-082: ожидалась одна строка, найдено 0: ''"]
=========================== short test summary info ============================
PASSED tests/test_Q22.py::test_inv_2_detector_base_without_stream_fails
============================== 1 passed in 0.13s ===============================
```

### INV-3: source cell-082 и cell-084 на REV = BASE + правка спеки, строковое равенство (крит. 1, 4)

### INV-3
- Тест: `tests/test_Q22.py::test_inv_3_rev_source_cell_082_equals_base_plus_insert`
- Статус: PASS
- Код теста:
```python
def test_inv_3_rev_source_cell_082_equals_base_plus_insert():
    """INV-3 (структурный, крит. 1): source cell-082 на REV = BASE с вставкой из спеки после `deviations = deviation_table()`."""
    base_src = _src(_by_id(_nb(BASE), CELL_DEV))
    assert base_src.count(ANCHOR) == 1, "якорь вставки не единственный в BASE"
    expected = base_src.replace(ANCHOR, ANCHOR + INSERT, 1)
    got = _src(_by_id(_nb(REV), CELL_DEV))
    assert got == expected, "source cell-082 на REV отличается от BASE+вставка (см. diff в логе ниже)\n" + \
        "\n".join(__import__("difflib").unified_diff(expected.splitlines(), got.splitlines(), "expected", "rev", lineterm=""))
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q22.py::test_inv_3_rev_source_cell_082_equals_base_plus_insert PASSED [100%]

==================================== PASSES ====================================
=========================== short test summary info ============================
PASSED tests/test_Q22.py::test_inv_3_rev_source_cell_082_equals_base_plus_insert
============================== 1 passed in 0.19s ===============================
```

### INV-3
- Тест: `tests/test_Q22.py::test_inv_3_rev_source_cell_084_equals_base_plus_one_replacement`
- Статус: PASS
- Код теста:
```python
def test_inv_3_rev_source_cell_084_equals_base_plus_one_replacement():
    """INV-3 (структурный, крит. 4): source cell-084 на REV = BASE с одной заменой OLD_TXT → NEW_TXT."""
    base_src = _src(_by_id(_nb(BASE), CELL_TXT))
    assert base_src.count(OLD_TXT) == 1, "фраза для замены не единственная в BASE"
    expected = base_src.replace(OLD_TXT, NEW_TXT, 1)
    got = _src(_by_id(_nb(REV), CELL_TXT))
    assert got == expected, "source cell-084 на REV ≠ BASE + замена"
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q22.py::test_inv_3_rev_source_cell_084_equals_base_plus_one_replacement PASSED [100%]

==================================== PASSES ====================================
=========================== short test summary info ============================
PASSED tests/test_Q22.py::test_inv_3_rev_source_cell_084_equals_base_plus_one_replacement
============================== 1 passed in 0.16s ===============================
```

### INV-3
- Тест: `tests/test_Q22.py::test_inv_3_rev_cell_084_says_this_run_and_mcse_and_2_54_is_printed_value`
- Статус: PASS
- Код теста:
```python
def test_inv_3_rev_cell_084_says_this_run_and_mcse_and_2_54_is_printed_value():
    """INV-3 (крит. 4 + крит. 3): в cell-084 есть «в этом прогоне» и «MCSE»; число 2.54 = 100·доля из напечатанного вывода."""
    nb = _nb(REV)
    txt = _src(_by_id(nb, CELL_TXT))
    assert "в этом прогоне" in txt and "MCSE" in txt
    r = Decimal(PRINT_RE.match(_stdout(_by_id(nb, CELL_DEV)).splitlines()[0]).group(1))
    assert f"{100 * r:.2f}%" in txt or f"{100 * r:.2f} " in txt, f"100·доля={100 * r:.2f} не в тексте"
    print(f"\n100·доля из вывода = {100 * r:.2f}; фраза: {NEW_TXT!r}")
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q22.py::test_inv_3_rev_cell_084_says_this_run_and_mcse_and_2_54_is_printed_value PASSED [100%]

==================================== PASSES ====================================
___ test_inv_3_rev_cell_084_says_this_run_and_mcse_and_2_54_is_printed_value ___
----------------------------- Captured stdout call -----------------------------

100·доля из вывода = 2.54; фраза: 'почти безвреден: в этом прогоне 2.54% (доля и её MCSE напечатаны в выводе ячейки с таблицей).'
=========================== short test summary info ============================
PASSED tests/test_Q22.py::test_inv_3_rev_cell_084_says_this_run_and_mcse_and_2_54_is_printed_value
============================== 1 passed in 0.13s ===============================
```

### INV-3
- Тест: `tests/test_Q22.py::test_inv_3_detector_base_source_fails`
- Статус: PASS
- Код теста:
```python
def test_inv_3_detector_base_source_fails():
    """INV-3 (детектор на BASE): на родителе source cell-082 и cell-084 не равны BASE+правка."""
    base = _nb(BASE)
    assert _src(_by_id(base, CELL_DEV)) != _src(_by_id(base, CELL_DEV)).replace(ANCHOR, ANCHOR + INSERT, 1)
    assert _src(_by_id(base, CELL_TXT)) != _src(_by_id(base, CELL_TXT)).replace(OLD_TXT, NEW_TXT, 1)
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q22.py::test_inv_3_detector_base_source_fails PASSED          [100%]

==================================== PASSES ====================================
=========================== short test summary info ============================
PASSED tests/test_Q22.py::test_inv_3_detector_base_source_fails
============================== 1 passed in 0.13s ===============================
```

### INV-4: прочие ячейки и метаданные П4 на REV равны BASE; cell-082 различается только source/outputs; execute_result и execution_count прежние (крит. 5, Q-INV-D)

### INV-4
- Тест: `tests/test_Q22.py::test_inv_4_rev_other_cells_and_metadata_equal_base`
- Статус: PASS
- Код теста:
```python
def test_inv_4_rev_other_cells_and_metadata_equal_base():
    """INV-4 (структурный, крит. 5; Q-INV-D): на REV все ячейки кроме cell-082/084 и метаданные равны BASE;
    cell-082 различается только source/outputs (execute_result и execution_count прежние); cell-084 — только source."""
    errs = _inv4_errors(_nb(BASE), _nb(REV))
    print(f"\nINV-4 на REV, ошибки: {errs}")
    assert errs == [], errs
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q22.py::test_inv_4_rev_other_cells_and_metadata_equal_base PASSED [100%]

==================================== PASSES ====================================
______________ test_inv_4_rev_other_cells_and_metadata_equal_base ______________
----------------------------- Captured stdout call -----------------------------

INV-4 на REV, ошибки: []
=========================== short test summary info ============================
PASSED tests/test_Q22.py::test_inv_4_rev_other_cells_and_metadata_equal_base
============================== 1 passed in 0.16s ===============================
```

### INV-4
- Тест: `tests/test_Q22.py::test_inv_4_detector_mutated_cell_083_outputs_fails`
- Статус: PASS
- Код теста:
```python
def test_inv_4_detector_mutated_cell_083_outputs_fails():
    """INV-4 (детектор в памяти): мутация outputs cell-083 в копии REV — проверка обязана упасть."""
    rev = copy.deepcopy(_nb(REV))
    c = _by_id(rev, CELL_PLOT)
    c["outputs"][0]["data"]["text/plain"] = ["<mutated>"]
    errs = _inv4_errors(_nb(BASE), rev)
    print(f"\nмутация outputs cell-083 в памяти: ошибки = {errs}")
    assert any(CELL_PLOT in e for e in errs), errs
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q22.py::test_inv_4_detector_mutated_cell_083_outputs_fails PASSED [100%]

==================================== PASSES ====================================
______________ test_inv_4_detector_mutated_cell_083_outputs_fails ______________
----------------------------- Captured stdout call -----------------------------

мутация outputs cell-083 в памяти: ошибки = ['cell-083: ≠ BASE (как json)']
=========================== short test summary info ============================
PASSED tests/test_Q22.py::test_inv_4_detector_mutated_cell_083_outputs_fails
============================== 1 passed in 0.19s ===============================
```

### INV-5: LATER_EDITS в test_Q05 содержит cell-082/084 → Q22; A-INV-3 зелёный; при Q05_LATER_FROM=BASE красный и называет cell-082 (крит. 7)

### INV-5
- Тест: `tests/test_Q22.py::test_inv_5_later_edits_maps_cell_082_and_084_to_q22`
- Статус: PASS
- Код теста:
```python
def test_inv_5_later_edits_maps_cell_082_and_084_to_q22():
    """INV-5 (структурный, крит. 7): test_Q05.LATER_EDITS содержит cell-082 и cell-084 → 'Q22'."""
    mod = _load_q05()
    print(f"\nLATER_EDITS = {mod.LATER_EDITS}")
    assert mod.LATER_EDITS.get("cell-082") == "Q22"
    assert mod.LATER_EDITS.get("cell-084") == "Q22"
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q22.py::test_inv_5_later_edits_maps_cell_082_and_084_to_q22 PASSED [100%]

==================================== PASSES ====================================
_____________ test_inv_5_later_edits_maps_cell_082_and_084_to_q22 ______________
----------------------------- Captured stdout call -----------------------------

LATER_EDITS = {'cell-087': 'Q21', 'cell-082': 'Q22', 'cell-084': 'Q22', 'cell-032': 'Q23', 'cell-033': 'Q23', 'q06-p4-aa-mcse': 'Q27'}
=========================== short test summary info ============================
PASSED tests/test_Q22.py::test_inv_5_later_edits_maps_cell_082_and_084_to_q22
============================== 1 passed in 0.27s ===============================
```

### INV-5
- Тест: `tests/test_Q22.py::test_inv_5_a_inv_3_green_on_head`
- Статус: PASS
- Код теста:
```python
def test_inv_5_a_inv_3_green_on_head():
    """INV-5 (крит. 7): A-INV-3 test_Q05 на HEAD (Q05_LATER_FROM по умолчанию) зелёный."""
    r = _run_q05_a_inv_3()
    print("\n" + r.stdout[-1500:] + r.stderr[-500:])
    assert r.returncode == 0, "A-INV-3 на HEAD красный"
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q22.py::test_inv_5_a_inv_3_green_on_head PASSED               [100%]

==================================== PASSES ====================================
_______________________ test_inv_5_a_inv_3_green_on_head _______________________
----------------------------- Captured stdout call -----------------------------

.                                                                        [100%]
1 passed in 0.55s

=========================== short test summary info ============================
PASSED tests/test_Q22.py::test_inv_5_a_inv_3_green_on_head
============================== 1 passed in 1.05s ===============================
```

### INV-5
- Тест: `tests/test_Q22.py::test_inv_5_a_inv_3_red_naming_cell_082_when_later_from_base`
- Статус: PASS
- Код теста:
```python
def test_inv_5_a_inv_3_red_naming_cell_082_when_later_from_base():
    """INV-5 (детектор): при Q05_LATER_FROM=BASE записи Q22 не применяются — A-INV-3 красный и называет cell-082."""
    r = _run_q05_a_inv_3({"Q05_LATER_FROM": BASE})
    out = r.stdout + r.stderr
    print("\n" + out[-1500:])
    assert r.returncode != 0, "при Q05_LATER_FROM=BASE A-INV-3 зелёный — детектор не работает"
    assert "cell-082" in out, "красный A-INV-3 не назвал cell-082"
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q22.py::test_inv_5_a_inv_3_red_naming_cell_082_when_later_from_base PASSED [100%]

==================================== PASSES ====================================
_________ test_inv_5_a_inv_3_red_naming_cell_082_when_later_from_base __________
----------------------------- Captured stdout call -----------------------------

}; нарушения границ: {errs}")
>       assert not errs, "\n".join(errs)
E       AssertionError: cell-032: различаются ['outputs', 'source']
E         cell-032: source code-ячейки изменён
E         cell-033: различаются ['source']
E         q06-p4-aa-mcse: различаются ['outputs', 'source'], ожидалось ['outputs']
E         q06-p4-aa-mcse: source code-ячейки изменён
E         cell-082: различаются ['outputs', 'source']
E         cell-082: source code-ячейки изменён
E         cell-084: различаются ['source']
E       assert not ["cell-032: различаются ['outputs', 'source']", 'cell-032: source code-ячейки изменён', "cell-033: различаются ['sourc...идалось ['outputs']", 'q06-p4-aa-mcse: source code-ячейки изменён', "cell-082: различаются ['outputs', 'source']", ...]

tests/test_Q05.py:534: AssertionError
----------------------------- Captured stdout call -----------------------------

A_BASE=b8f88561f REV=f1f3c519f; нарушения границ: ["cell-032: различаются ['outputs', 'source']", 'cell-032: source code-ячейки изменён', "cell-033: различаются ['source']", "q06-p4-aa-mcse: различаются ['outputs', 'source'], ожидалось ['outputs']", 'q06-p4-aa-mcse: source code-ячейки изменён', "cell-082: различаются ['outputs', 'source']", 'cell-082: source code-ячейки изменён', "cell-084: различаются ['source']"]
=========================== short test summary info ============================
FAILED tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source
1 failed in 0.48s

=========================== short test summary info ============================
PASSED tests/test_Q22.py::test_inv_5_a_inv_3_red_naming_cell_082_when_later_from_base
============================== 1 passed in 0.93s ===============================
```

### INV-6: slow: префикс П4 до cell-082 исполняется в .venv-tests без ошибок; stream cell-082 равен сохранённому (исполняемость)

### INV-6 (slow)
- Тест: `tests/test_Q22.py::test_inv_6_slow_prefix_to_cell_082_executes_and_stream_equals_saved`
- Статус: PASS
- Код теста:
```python
def test_inv_6_slow_prefix_to_cell_082_executes_and_stream_equals_saved(tmp_path):
    """INV-6 (slow, исполняемость): префикс П4 до cell-082 включительно исполняется nbclient ядром из .venv-tests
    без ошибок; stdout cell-082 прогона равен сохранённому на REV (пути ipykernel нормализованы)."""
    assert ".venv-tests" in sys.executable, f"тест должен идти из .venv-tests: {sys.executable}"
    saved_nb = _nb(REV)
    idx = next(i for i, c in enumerate(saved_nb["cells"]) if c.get("id") == CELL_DEV)
    prefix = copy.deepcopy(saved_nb)
    prefix["cells"] = prefix["cells"][: idx + 1]

    work = tmp_path / "p4"
    shutil.copytree(ROOT / P4_DIR, work, ignore=shutil.ignore_patterns("*.ipynb"))
    netdir = tmp_path / "netblock"
    netdir.mkdir()
    (netdir / "sitecustomize.py").write_text(NET_BLOCK_SRC, encoding="utf-8")
    path = os.path.dirname(sys.executable) + os.pathsep + os.environ.get("PATH", "")

    # backend=None: MPLBACKEND не задан (как B06c), иначе картинки не пишутся
    import nbformat  # нормализация: source/text как строки, как в B06c (nbformat.read)
    prefix = nbformat.reads(json.dumps(prefix, ensure_ascii=False), as_version=4)
    run = execute_notebook(prefix, cwd=work, backend=None, cell_timeout=900, total_timeout=2400,
                           extra_env={"PYTHONPATH": str(netdir), "PATH": path})
    errs = [c.get("id") for c in run.cells if c.get("cell_type") == "code"
            for o in c.get("outputs", []) if o.get("output_type") == "error"]
    got = _norm(_stdout(_by_id(run, CELL_DEV)))
    saved = _norm(_stdout(_by_id(saved_nb, CELL_DEV)))
    print(f"\nпрефикс: {len(prefix['cells'])} ячеек; ячейки с ошибками: {errs}\n"
          f"stdout прогона: {got!r}\nstdout сохранённый: {saved!r}")
    assert not errs, f"ячейки с ошибками: {errs}"
    assert got == saved, "stream cell-082 прогона ≠ сохранённому"
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q22.py::test_inv_6_slow_prefix_to_cell_082_executes_and_stream_equals_saved PASSED [100%]

==================================== PASSES ====================================
_____ test_inv_6_slow_prefix_to_cell_082_executes_and_stream_equals_saved ______
----------------------------- Captured stdout call -----------------------------

префикс: 86 ячеек; ячейки с ошибками: []
stdout прогона: 'Внеплановый взгляд по тренду: доля 0.0254, MCSE 0.000157, путей 1,000,000\n'
stdout сохранённый: 'Внеплановый взгляд по тренду: доля 0.0254, MCSE 0.000157, путей 1,000,000\n'
----------------------------- Captured stderr call -----------------------------
[IPKernelApp] WARNING | Kernel is running over TCP without encryption. All communication (including code and outputs) is sent in plain text and is susceptible to eavesdropping. Use IPC transport or launch with kernel manager-provisioned CurveZMQ keys to enable transport encryption.
=========================== short test summary info ============================
PASSED tests/test_Q22.py::test_inv_6_slow_prefix_to_cell_082_executes_and_stream_equals_saved
============================== 1 passed in 39.06s ==============================
```

### Q-INV-B: белый список файлов коммитов «Q22:» (не slow, в том же файле)

### Q-INV-B
- Тест: `tests/test_Q22.py::test_q_inv_b_q22_commits_touch_only_whitelisted_files`
- Статус: PASS
- Код теста:
```python
def test_q_inv_b_q22_commits_touch_only_whitelisted_files():
    """Q-INV-B (крит. белого списка спеки): каждый коммит «Q22:» меняет только файлы белого списка."""
    errs = []
    n = 0
    for ln in _git("log", "--format=%H%x09%s").splitlines():
        h, s = ln.split("\t", 1)
        if not s.startswith("Q22:"):
            continue
        n += 1
        for f in [x for x in _git("show", "--name-only", "--format=", h).splitlines() if x]:
            if f not in WHITELIST and not WHITELIST_RE.match(f):
                errs.append(f"{h[:9]}: {f}")
    print(f"\ncommits Q22: {n}; вне белого списка: {errs}")
    assert n >= 1
    assert errs == [], errs
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q22.py::test_q_inv_b_q22_commits_touch_only_whitelisted_files PASSED [100%]

==================================== PASSES ====================================
____________ test_q_inv_b_q22_commits_touch_only_whitelisted_files _____________
----------------------------- Captured stdout call -----------------------------

commits Q22: 1; вне белого списка: []
=========================== short test summary info ============================
PASSED tests/test_Q22.py::test_q_inv_b_q22_commits_touch_only_whitelisted_files
============================== 1 passed in 0.14s ===============================
```

## Непокрытые инварианты и ограничения
- **Полное перевыполнение П4 (критерий 6 спеки) машинно не покрыто тестом Q22.** INV-6 исполняет только префикс до `cell-082`
  и сверяет только stream `cell-082`. Полный прогон 58 code-ячеек сделан кодером (`reports/coder-Q22.md`: расхождение одно,
  ожидаемое; ошибок нет; 8/8 картинок). Полный сравнительный прогон — `test_B06c` INV-1 slow — сейчас КРАСНЫЙ по причине
  из раздела «Вердикт» (эталон из рабочего дерева). Для зелёного нужно: эталон B06c из HEAD (`git show`), а не рабочее дерево
  (правка `tests/test_B06c.py`, не моя задача), либо коммит/откат чужой незакоммиченной правки `cell-032`.
- **Критерий 7 — сборка сайта.** Не тест Q22. Я отдельно собрал сайт через `exec_helpers.build_site` в каталог scratch:
  код возврата 0. Для автоматического покрытия нужна фикстура `built_site` в тесте (сейчас `test_B17site` её не запускал в
  моём корпусном прогоне — см. ниже).
- **Числа 2.54 и MCSE как статистика.** Тест проверяет согласованность напечатанного вывода (r, MCSE по формуле, N), но не
  независимую симуляцию. Что MCSE ≈ 1.6·10⁻⁴ — формула (предпосылка независимости путей из спеки), а не проверка по второму
  генератору. Разность строк с MCSE тесты не сравнивают (и спека этого не требует).
- **Корпусный прогон не-slow (`tests/`) не завершён как есть.** Девять файлов рекурсивно запускают `pytest tests/` внутри себя
  (`test_B12bank` (604), `test_B17site` (367), `test_Q11` (337), `test_Q12` (598), `test_Q13` (704), `test_B17c` (764),
  `test_Q18` (67), `test_B13design` (587), `test_B16` (611)). Полный прогон без исключений шёл рекурсивно (вложенные `pytest tests/`), первая попытка остановлена вручную на 47%. Для
  корпусного прогона я исключил эти 9 файлов (список в разделе «Полный лог»); их собственные тесты в этом отчёте не прогонялись.
- Q-INV-A (часы, паспорта) в этом отчёте не проверялся: в спеке Q22 он не описан, тестов на него нет.
- INV-5 и окружение: `tests/test_Q05.py` берётся из рабочего дерева, где есть незакоммиченная чужая запись `cell-032: Q23`. Красный сценарий идёт с REV = HEAD (`3ea96e2`), а не с коммитом Q22; имя `cell-082` от этого не меняется.

## Полный лог прогона

### tests/test_Q22.py, не-slow (`-m "not slow"`), файл целиком
Команда: `.venv-tests/bin/pytest tests/test_Q22.py -v -rA --tb=long -m "not slow"`
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 17 items / 1 deselected / 16 selected

tests/test_Q22.py::test_inv_1_rev_cell_084_numbers_confirmed_by_cell_082_output PASSED [  6%]
tests/test_Q22.py::test_inv_1_detector_base_unconfirmed_is_exactly_2_54 PASSED [ 12%]
tests/test_Q22.py::test_inv_1_detector_mutated_2_55_in_memory_fails PASSED [ 18%]
tests/test_Q22.py::test_inv_2_rev_stream_cell_082_format_share_mcse_paths PASSED [ 25%]
tests/test_Q22.py::test_inv_2_detector_mcse_doubled_in_memory_fails PASSED [ 31%]
tests/test_Q22.py::test_inv_2_detector_base_without_stream_fails PASSED  [ 37%]
tests/test_Q22.py::test_inv_3_rev_source_cell_082_equals_base_plus_insert PASSED [ 43%]
tests/test_Q22.py::test_inv_3_rev_source_cell_084_equals_base_plus_one_replacement PASSED [ 50%]
tests/test_Q22.py::test_inv_3_rev_cell_084_says_this_run_and_mcse_and_2_54_is_printed_value PASSED [ 56%]
tests/test_Q22.py::test_inv_3_detector_base_source_fails PASSED          [ 62%]
tests/test_Q22.py::test_inv_4_rev_other_cells_and_metadata_equal_base PASSED [ 68%]
tests/test_Q22.py::test_inv_4_detector_mutated_cell_083_outputs_fails PASSED [ 75%]
tests/test_Q22.py::test_inv_5_later_edits_maps_cell_082_and_084_to_q22 PASSED [ 81%]
tests/test_Q22.py::test_inv_5_a_inv_3_green_on_head PASSED               [ 87%]
tests/test_Q22.py::test_inv_5_a_inv_3_red_naming_cell_082_when_later_from_base PASSED [ 93%]
tests/test_Q22.py::test_q_inv_b_q22_commits_touch_only_whitelisted_files PASSED [100%]

==================================== PASSES ====================================
_________ test_inv_1_rev_cell_084_numbers_confirmed_by_cell_082_output _________
----------------------------- Captured stdout call -----------------------------

REV=aec391581: токены cell-084 = ['2.5', '2.54', '3.4', '4.4', '3.8', '3']; не подтверждены = []
_____________ test_inv_1_detector_base_unconfirmed_is_exactly_2_54 _____________
----------------------------- Captured stdout call -----------------------------

BASE=8cfb470c2: не подтверждены = ['2.54']
_______________ test_inv_1_detector_mutated_2_55_in_memory_fails _______________
----------------------------- Captured stdout call -----------------------------

мутация 2.54→2.55 в памяти: не подтверждены = ['2.55']
____________ test_inv_2_rev_stream_cell_082_format_share_mcse_paths ____________
----------------------------- Captured stdout call -----------------------------

REV stdout cell-082: 'Внеплановый взгляд по тренду: доля 0.0254, MCSE 0.000157, путей 1,000,000\n'
_______________ test_inv_2_detector_mcse_doubled_in_memory_fails _______________
----------------------------- Captured stdout call -----------------------------

MCSE ×2 в памяти: ошибки = ['MCSE 0.000314 ≠ √(r(1−r)/N) = 0.000157337']
________________ test_inv_2_detector_base_without_stream_fails _________________
----------------------------- Captured stdout call -----------------------------

BASE (stream отсутствует): ошибки = ["stdout cell-082: ожидалась одна строка, найдено 0: ''"]
___ test_inv_3_rev_cell_084_says_this_run_and_mcse_and_2_54_is_printed_value ___
----------------------------- Captured stdout call -----------------------------

100·доля из вывода = 2.54; фраза: 'почти безвреден: в этом прогоне 2.54% (доля и её MCSE напечатаны в выводе ячейки с таблицей).'
______________ test_inv_4_rev_other_cells_and_metadata_equal_base ______________
----------------------------- Captured stdout call -----------------------------

INV-4 на REV, ошибки: []
______________ test_inv_4_detector_mutated_cell_083_outputs_fails ______________
----------------------------- Captured stdout call -----------------------------

мутация outputs cell-083 в памяти: ошибки = ['cell-083: ≠ BASE (как json)']
_____________ test_inv_5_later_edits_maps_cell_082_and_084_to_q22 ______________
----------------------------- Captured stdout call -----------------------------

LATER_EDITS = {'cell-087': 'Q21', 'cell-082': 'Q22', 'cell-084': 'Q22', 'cell-032': 'Q23'}
_______________________ test_inv_5_a_inv_3_green_on_head _______________________
----------------------------- Captured stdout call -----------------------------

.                                                                        [100%]
1 passed in 0.48s

_________ test_inv_5_a_inv_3_red_naming_cell_082_when_later_from_base __________
----------------------------- Captured stdout call -----------------------------

F                                                                        [100%]
=================================== FAILURES ===================================
______ test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source _______

    def test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source():
        """A-INV-3: П4 на A_BASE и REV различается только выводом q06-p4-aa-mcse и source cell-041."""
        errs = nb_boundary_violations(_nb(A_BASE), _nb(REV), later=_later_cells(REV))
        print(f"\nA_BASE={A_BASE[:9]} REV={REV[:9]}; нарушения границ: {errs}")
>       assert not errs, "\n".join(errs)
E       AssertionError: cell-082: различаются ['outputs', 'source']
E         cell-082: source code-ячейки изменён
E         cell-084: различаются ['source']
E       assert not ["cell-082: различаются ['outputs', 'source']", 'cell-082: source code-ячейки изменён', "cell-084: различаются ['source']"]

tests/test_Q05.py:523: AssertionError
----------------------------- Captured stdout call -----------------------------

A_BASE=b8f88561f REV=3ea96e27d; нарушения границ: ["cell-082: различаются ['outputs', 'source']", 'cell-082: source code-ячейки изменён', "cell-084: различаются ['source']"]
=========================== short test summary info ============================
FAILED tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source
1 failed in 0.46s

____________ test_q_inv_b_q22_commits_touch_only_whitelisted_files _____________
----------------------------- Captured stdout call -----------------------------

commits Q22: 1; вне белого списка: []
=========================== short test summary info ============================
PASSED tests/test_Q22.py::test_inv_1_rev_cell_084_numbers_confirmed_by_cell_082_output
PASSED tests/test_Q22.py::test_inv_1_detector_base_unconfirmed_is_exactly_2_54
PASSED tests/test_Q22.py::test_inv_1_detector_mutated_2_55_in_memory_fails
PASSED tests/test_Q22.py::test_inv_2_rev_stream_cell_082_format_share_mcse_paths
PASSED tests/test_Q22.py::test_inv_2_detector_mcse_doubled_in_memory_fails
PASSED tests/test_Q22.py::test_inv_2_detector_base_without_stream_fails
PASSED tests/test_Q22.py::test_inv_3_rev_source_cell_082_equals_base_plus_insert
PASSED tests/test_Q22.py::test_inv_3_rev_source_cell_084_equals_base_plus_one_replacement
PASSED tests/test_Q22.py::test_inv_3_rev_cell_084_says_this_run_and_mcse_and_2_54_is_printed_value
PASSED tests/test_Q22.py::test_inv_3_detector_base_source_fails
PASSED tests/test_Q22.py::test_inv_4_rev_other_cells_and_metadata_equal_base
PASSED tests/test_Q22.py::test_inv_4_detector_mutated_cell_083_outputs_fails
PASSED tests/test_Q22.py::test_inv_5_later_edits_maps_cell_082_and_084_to_q22
PASSED tests/test_Q22.py::test_inv_5_a_inv_3_green_on_head
PASSED tests/test_Q22.py::test_inv_5_a_inv_3_red_naming_cell_082_when_later_from_base
PASSED tests/test_Q22.py::test_q_inv_b_q22_commits_touch_only_whitelisted_files
======================= 16 passed, 1 deselected in 2.36s =======================
```

### tests/test_Q22.py::test_inv_6_slow_prefix_to_cell_082_executes_and_stream_equals_saved (slow), один прогон
Команда: `.venv-tests/bin/pytest "tests/test_Q22.py::test_inv_6_slow_prefix_to_cell_082_executes_and_stream_equals_saved" -v -rA --tb=long`
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q22.py::test_inv_6_slow_prefix_to_cell_082_executes_and_stream_equals_saved PASSED [100%]

==================================== PASSES ====================================
_____ test_inv_6_slow_prefix_to_cell_082_executes_and_stream_equals_saved ______
----------------------------- Captured stdout call -----------------------------

префикс: 86 ячеек; ячейки с ошибками: []
stdout прогона: 'Внеплановый взгляд по тренду: доля 0.0254, MCSE 0.000157, путей 1,000,000\n'
stdout сохранённый: 'Внеплановый взгляд по тренду: доля 0.0254, MCSE 0.000157, путей 1,000,000\n'
----------------------------- Captured stderr call -----------------------------
[IPKernelApp] WARNING | Kernel is running over TCP without encryption. All communication (including code and outputs) is sent in plain text and is susceptible to eavesdropping. Use IPC transport or launch with kernel manager-provisioned CurveZMQ keys to enable transport encryption.
=========================== short test summary info ============================
PASSED tests/test_Q22.py::test_inv_6_slow_prefix_to_cell_082_executes_and_stream_equals_saved
============================== 1 passed in 39.06s ==============================
```

### Соседние тесты (не-slow): tests/test_Q05.py, tests/test_B06c.py, tests/test_Q16.py
Команда: `.venv-tests/bin/pytest tests/test_Q05.py tests/test_B06c.py tests/test_Q16.py -q -m "not slow"`
```
..........................................................               [100%]
58 passed, 4 deselected in 17.33s
```

### tests/test_B06c.py::test_inv_1_head_executes_without_errors_and_outputs_match_head (slow), один прогон — КРАСНЫЙ
Команда: `.venv-tests/bin/pytest "tests/test_B06c.py::test_inv_1_head_executes_without_errors_and_outputs_match_head" -v -rA --tb=long`
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_B06c.py::test_inv_1_head_executes_without_errors_and_outputs_match_head FAILED [100%]

=================================== FAILURES ===================================
________ test_inv_1_head_executes_without_errors_and_outputs_match_head ________

run_a = {'cells': [{'cell_type': 'markdown', 'id': 'cell-000', 'metadata': {}, 'source': '# П4. Последовательное тестирование ...nbconvert_exporter': 'python', 'pygments_lexer': 'ipython3', 'version': '3.13.3'}}, 'nbformat': 4, 'nbformat_minor': 5}

    @pytest.mark.slow
    def test_inv_1_head_executes_without_errors_and_outputs_match_head(run_a):
        """INV-1 (исполнение, slow): HEAD-копия П4 исполняется через nbclient без ошибок; stream- и
        text/plain-выводы каждой code-ячейки совпадают с сохранёнными в HEAD (пути ipykernel нормализованы);
        число картинок совпадает с HEAD (сами байты не сравниваются)."""
        ref = _nb()["cells"]
        n_code, mism, (ir, ib) = _compare_runs(ref, run_a.cells)
        errs = [_cid(c) for c in run_a.cells if c.get("cell_type") == "code"
                for o in c.get("outputs", []) if o.get("output_type") == "error"]
        print(f"\ncode-ячеек: {n_code}; расхождений: {len(mism)}; картинок HEAD/прогон: {ir}/{ib}")
        assert not errs, f"ячейки с ошибками: {errs}"
        assert n_code > 0
        assert ib == ir, f"картинки потеряны: HEAD {ir}, прогон {ib} (проверьте, что MPLBACKEND не задан)"
>       assert not mism, f"расхождения с HEAD ({len(mism)}):\n" + _fmt(mism)
E       AssertionError: расхождения с HEAD (1):
E         cell-032 [stdout]
E           HEAD: 'GST при MDE: мощность 0.824, средняя выборка 74.1% от Nmax\nmSPRT, τ = план: минимум ширины 1.46 обычного интервала при выборке 103% от Nmax\nGST при 2 MDE: средняя выборка 39.5% от Nmax\n'
E           RUN : 'GST при MDE: мощность 0.824, средняя выборка 74.1% от Nmax\n'
E       assert not [('cell-032', 'stdout', 'GST при MDE: мощность 0.824, средняя выборка 74.1% от Nmax\nmSPRT, τ = план: минимум ширины 1.46 обычного интервала при выборке 103% от Nmax\nGST при 2 MDE: средняя выборка 39.5% от Nmax\n', 'GST при MDE: мощность 0.824, средняя выборка 74.1% от Nmax\n')]

tests/test_B06c.py:314: AssertionError
---------------------------- Captured stderr setup -----------------------------
[IPKernelApp] WARNING | Kernel is running over TCP without encryption. All communication (including code and outputs) is sent in plain text and is susceptible to eavesdropping. Use IPC transport or launch with kernel manager-provisioned CurveZMQ keys to enable transport encryption.
----------------------------- Captured stdout call -----------------------------

code-ячеек: 58; расхождений: 1; картинок HEAD/прогон: 8/8
=========================== short test summary info ============================
FAILED tests/test_B06c.py::test_inv_1_head_executes_without_errors_and_outputs_match_head
============================== 1 failed in 40.02s ==============================
```

### Корпус: tests/ -m "not slow" с исключением 9 файлов, рекурсивно запускающих корпус (см. «Непокрытые»)
Команда: `.venv-tests/bin/pytest tests/ -q -m "not slow" --ignore=tests/test_B17site.py --ignore=tests/test_Q13.py --ignore=tests/test_B12bank.py --ignore=tests/test_Q11.py --ignore=tests/test_Q12.py --ignore=tests/test_B17c.py --ignore=tests/test_Q18.py --ignore=tests/test_B13design.py --ignore=tests/test_B16.py`
```
........................................................................ [  3%]
............................................................s........... [  6%]
.s...................................................................... [  9%]
........................................................................ [ 12%]
........................................................................ [ 15%]
........................................................................ [ 19%]
........................................................................ [ 22%]
........................................................................ [ 25%]
........................................................................ [ 28%]
........................................................................ [ 31%]
........................................................................ [ 35%]
........................................................................ [ 38%]
........................................................................ [ 41%]
........................................................................ [ 44%]
........................................................................ [ 47%]
........................................................................ [ 51%]
........................................................................ [ 54%]
........................................................................ [ 57%]
........................................................................ [ 60%]
........................................................................ [ 63%]
........................................................................ [ 67%]
........................................................................ [ 70%]
........................................................................ [ 73%]
........................................................................ [ 76%]
........................................................................ [ 79%]
........................................................................ [ 83%]
........................................................................ [ 86%]
........................................................................ [ 89%]
........................................................................ [ 92%]
...........F............................................................ [ 95%]
........................................................................ [ 99%]
.....................                                                    [100%]
=================================== FAILURES ===================================
____________________________ test_inv_7_boundaries _____________________________

    def test_inv_7_boundaries():
        files = set()
        for sha in Q17_COMMITS:
            files |= _files_of(sha)
        bad = sorted(f for f in files if f not in ALLOWED and not any(r.match(f) for r in ALLOWED_RE))
        assert not bad, bad
        frozen = ["tests/hours_canon.py",
                  f"{C1}/02. Введение в тестирование гипотез и дизайн AB/README.md", README06]
        for path in frozen:
            assert _git("show", f"{REV}:{path}") == _git("show", f"{Q17_BASE}:{path}"), path
        # ADR 0029 (B31) намеренно изменил PLAN.md и README.md: Курс II вынесен
        # в отдельный репозиторий. Для этих двух файлов базовая точка — коммит B31.
        split = _commits("B31:")
        assert split, "нет коммита B31: (ADR 0029)"
        for path in ("PLAN.md", "README.md"):
            assert _git("show", f"{REV}:{path}") == _git("show", f"{split[0]}:{path}"), path
        names = _git("ls-tree", "-r", "--name-only", REV).splitlines()
        core = [n for n in names if n.endswith(".ipynb") and re.match(
            rf"^{re.escape(C1)}/(03\.|07\.|12\.|15\.|П[1-4]\.)", n)]
        assert len(core) >= 8, core
        for n in core:
>           assert _git("show", f"{REV}:{n}") == _git("show", f"{Q17_BASE}:{n}"), n
E           AssertionError: 1. Дизайн и анализ экспериментов/07. Опасность малой мощности. Ошибки S и M типов/lecture.ipynb
E           assert '{\n  "nbform...  }\n  ]\n}\n' == '{\n  "nbform...  }\n  ]\n}\n'
E             
E             Skipping 446302 identical leading characters in diff, use -v to show
E             - тесты, он завышен отбором.\n* **Репликация** не смещена, но у одного запуска ошибка высока: $SE$ тот же. Она надёжна по среднему, а на отдельном тесте шумна.\n\n**Попробуйте сами.** Поменяйте SE и разброс истории $\\tau$: посмотрите, когда данные перевешивают prior.\n",
E             + тесты, он ещё и смещён отбором, причём не обязательно вверх: отбор «победителей» одного знака его сужает, а двусторонний отбор при среднем эффекте около нуля расширяет (подробнее — ниже в этом разделе).\n* **Репликация** не смещена, н...
E             
E             ...Full output truncated, use '-vv' to show

tests/test_Q17.py:224: AssertionError
=============================== warnings summary ===============================
tests/test_B11.py: 18 warnings
  /root/Hypothesis-Testing-Course/.venv-tests/lib/python3.12/site-packages/matplotlib/dates.py:328: DeprecationWarning: The 'generic' unit for NumPy timedelta is deprecated, and will raise an error in the future. This includes implicit conversion of bare integers (e.g. `+ 1`). Please use a specific unit instead.
    NaT_int = np.datetime64('NaT').astype(np.int64)

tests/test_Q03.py::test_info_beyond_spec_consistency_hints
  /root/Hypothesis-Testing-Course/tests/test_Q03.py:619: UserWarning: 10 6_EN73xFVmBi: «консерватив» вне PPoS (OBF-описание), спеке не противоречит
    warnings.warn(n)

tests/test_Q06.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q06.py:1005: UserWarning: 1. Дизайн и анализ экспериментов/12. Кластерные AB тесты/lecture.ipynb cell-029: «держат уровень» (вне Q06, кандидат)
    warnings.warn(n)

tests/test_Q06.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q06.py:1005: UserWarning: 1. Дизайн и анализ экспериментов/15. Interleaving тестирование/lecture.ipynb None: «держат уровень» (вне Q06, кандидат)
    warnings.warn(n)

tests/test_Q06.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q06.py:1005: UserWarning: П4 cell-077: Pandas4Warning при dayofweek (вне Q06, кандидат)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/04. Множественное тестирование гипотез/lecture.ipynb None: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/04. Множественное тестирование гипотез/lecture.ipynb b12a-04-check: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/04. Множественное тестирование гипотез/lecture.ipynb b12a-04-task: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/08. Графическое Тестирование/README.md: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/08. Графическое Тестирование/lecture.ipynb I-eB2nBw2Xok: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/08. Графическое Тестирование/lecture.ipynb b6vwXFIHwGoc: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/08. Графическое Тестирование/lecture.ipynb xFoDXS35dAzM: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/08. Графическое Тестирование/lecture.ipynb VtU1bgrZdFrb: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/08. Графическое Тестирование/lecture.ipynb zQbZvk2_ewOj: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/08. Графическое Тестирование/lecture.ipynb jR6iFWTakEsZ: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/08. Графическое Тестирование/lecture.ipynb HfAy2RaZfeD9: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/08. Графическое Тестирование/lecture.ipynb ouOt252zlUj5: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/08. Графическое Тестирование/lecture.ipynb 5iCcl6binYa7: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/08. Графическое Тестирование/lecture.ipynb ODPUk9CRAk7q: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/08. Графическое Тестирование/lecture.ipynb mTAP7D9G2Xou: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/08. Графическое Тестирование/lecture.ipynb gen050: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/08. Графическое Тестирование/lecture.ipynb gen069: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/08. Графическое Тестирование/lecture.ipynb gen118: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/08. Графическое Тестирование/lecture.ipynb gen119: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/08. Графическое Тестирование/lecture.ipynb gen120: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/08. Графическое Тестирование/lecture.ipynb X0N0z90kQrbG: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/08. Графическое Тестирование/lecture.ipynb A5GsGsLbQVdz: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/08. Графическое Тестирование/lecture.ipynb iljR--8lQWFd: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/08. Графическое Тестирование/lecture.ipynb 73SgQzdJxy-g: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/08. Графическое Тестирование/lecture.ipynb OhbNieTANDhi: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/08. Графическое Тестирование/lecture.ipynb 2O0YijCvyl3a: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/15. Interleaving тестирование/lecture.ipynb None: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/16. Мета-анализ AB тестов/lecture.ipynb None: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/17. AB тесты в компаниях/lecture.ipynb cell-035: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/17. AB тесты в компаниях/lecture.ipynb cell-048: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/17. AB тесты в компаниях/lecture.ipynb cell-049: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/bank/02-p2-multiplicity-guardrail.md: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q09.py::test_inv_6_info_adr_base64_figure_vs_spec_regex
  /root/Hypothesis-Testing-Course/tests/test_Q09.py:497: UserWarning: INFO: в ADR base64-символы 1 709 054, по регулярке спеки 1701521; доля 0.565 от этого не меняется
    warnings.warn(f"INFO: в ADR base64-символы {shown}, по регулярке спеки {b64}; доля 0.565 от этого не меняется")

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ============================
FAILED tests/test_Q17.py::test_inv_7_boundaries - AssertionError: 1. Дизайн и...
1 failed, 2250 passed, 2 skipped, 65 deselected, 55 warnings in 843.97s (0:14:03)
rc=1
```

## Код tests/test_Q22.py целиком
```python
"""Тесты Q22: П4 `cell-082` печатает долю внепланового взгляда, её MCSE и число путей; `cell-084` — «в этом прогоне 2.54%».

Спека: specs/Q22.md, раздел «Инварианты для тестов». Объект: `1. Дизайн и анализ экспериментов/П4. Последовательное
тестирование/practice.ipynb`.
- BASE = родитель первого коммита «Q22:»; REV = последний коммит «Q22:», меняющий *.ipynb (env `Q22_REV` переопределяет).
  HEAD не используется: тесты задачи проверяют коммит задачи.
- Ноутбук парсится через json.loads (без nbformat); ячейки ищутся по `id`.
- Числа сверяются по значению через tests/numcheck.py (NUM_RE, confirm/unconfirmed).

Детекторы: каждый инвариант проверен на BASE (должен падать) и на мутации в памяти (должен падать).
INV-6 (slow): префикс П4 до cell-082 исполняется nbclient ядром из .venv-tests; stream cell-082 равен сохранённому.
"""
import copy
import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
import numcheck  # noqa: E402  (Q11: сверка чисел по значению)
from exec_helpers import ROOT, execute_notebook  # noqa: E402

C1 = "1. Дизайн и анализ экспериментов"
P4_DIR = f"{C1}/П4. Последовательное тестирование"
NB = f"{P4_DIR}/practice.ipynb"
CELL_DEV = "cell-082"   # deviations = deviation_table() + вывод таблицы (Q22: + stream)
CELL_PLOT = "cell-083"  # график, не меняется
CELL_TXT = "cell-084"   # markdown «Безвредные … почти безвреден»
ROW = "Внеплановый взгляд по тренду, границы пересчитаны"

# Правка source cell-082 из specs/Q22.md, п. 1 «Требуемого результата» (вставка после строки `deviations = deviation_table()`).
ANCHOR = "deviations = deviation_table()\n"
INSERT = r'''# Точность строки, на которую ссылается текст ниже: MCSE доли при n_paths нулевых путях
import inspect

dev_paths = inspect.signature(deviation_table).parameters["n_paths"].default
dev_rate = deviations.loc["Внеплановый взгляд по тренду, границы пересчитаны", "Ложных срабатываний"]
print(f"Внеплановый взгляд по тренду: доля {dev_rate:.4f}, MCSE {np.sqrt(dev_rate * (1 - dev_rate) / dev_paths):.3g}, путей {dev_paths:,}")
'''
OLD_TXT = "почти безвреден: 2.54% в нашем сценарии."
NEW_TXT = "почти безвреден: в этом прогоне 2.54% (доля и её MCSE напечатаны в выводе ячейки с таблицей)."

# INV-2: разбор stream cell-082
PRINT_RE = re.compile(
    r"^Внеплановый взгляд по тренду: доля (0\.\d{4}), MCSE (\d\.\d+(?:e-\d+)?), путей ([\d,]+)$")
N_PATHS_RE = re.compile(r"n_paths: int = (\d[\d_]*)")

# Q-INV-B: белый список коммитов «Q22:» (specs/Q22.md)
WHITELIST = {NB, "tests/test_Q22.py", "tests/test_Q05.py", "tests/README.md", "specs/Q22.md",
             "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md"}
WHITELIST_RE = re.compile(r"^reports/[^/]*Q22[^/]*$")

# INV-6: сетевой блок как в B06c (ядро не должно ходить в сеть)
NET_BLOCK_SRC = r'''
import socket as _s
_LOOP = ("127.0.0.1", "localhost", "::1")
_orig_connect = _s.socket.connect
def _connect(self, addr):
    host = addr[0] if isinstance(addr, tuple) else addr
    if isinstance(host, str) and host in _LOOP:
        return _orig_connect(self, addr)
    raise OSError("сеть заблокирована в тесте Q22")
def _connect_ex(self, addr):
    raise OSError("сеть заблокирована в тесте Q22")
_s.socket.connect = _connect
_s.socket.connect_ex = _connect_ex
'''
PID_RE = re.compile(r"/tmp/ipykernel_\d+/")


# ---------------------------------------------------------------- общие хелперы

def _git_bytes(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT, capture_output=True,
                          check=True, stdin=subprocess.DEVNULL).stdout


def _git(*args):
    return _git_bytes(*args).decode("utf-8")


def _find_base():
    rows = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H%x09%s").splitlines()]
    first = next(h for h, s in rows if s.startswith("Q22:"))
    return _git("rev-parse", first + "^").strip()


def _find_rev():
    env = os.environ.get("Q22_REV")
    if env:
        return _git("rev-parse", env).strip()
    for ln in _git("log", "--format=%H%x09%s", "--", "*.ipynb").splitlines():
        h, s = ln.split("\t", 1)
        if s.startswith("Q22:"):
            return h
    raise AssertionError("нет коммита «Q22:», меняющего *.ipynb")


BASE = _find_base()
REV = _find_rev()


def _nb(rev):
    return json.loads(_git_bytes("show", f"{rev}:{NB}").decode("utf-8"))


def _by_id(nb, cid):
    m = [c for c in nb["cells"] if c.get("id") == cid]
    assert len(m) == 1, f"ячейка {cid}: найдено {len(m)}"
    return m[0]


def _text(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _src(cell):
    return _text(cell.get("source"))


def _canon(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False)


def _stdout(cell):
    return "".join(_text(o.get("text")) for o in cell.get("outputs", [])
                   if o.get("output_type") == "stream" and o.get("name", "stdout") == "stdout")


def _plain(cell):
    return "\n".join(_text((o.get("data") or {}).get("text/plain")) for o in cell.get("outputs", [])
                     if o.get("output_type") == "execute_result")


def _norm(s):
    return PID_RE.sub("/tmp/ipykernel_<PID>/", s)


def _tokens(src):
    return [m.group(0) for m in numcheck.NUM_RE.finditer(src)]


# ---------------------------------------------------------------- INV-1: числа cell-084 подтверждены cell-082

def _unconfirmed_084(nb):
    cell82 = _by_id(nb, CELL_DEV)
    return numcheck.unconfirmed(_tokens(_src(_by_id(nb, CELL_TXT))), [cell82], ("id", "pct"))


def test_inv_1_rev_cell_084_numbers_confirmed_by_cell_082_output():
    """INV-1 (Q-INV-C, крит. 3): каждое число cell-084 подтверждается выводом cell-082 по значению (id, pct)."""
    unc = _unconfirmed_084(_nb(REV))
    print(f"\nREV={REV[:9]}: токены cell-084 = {_tokens(_src(_by_id(_nb(REV), CELL_TXT)))}; "
          f"не подтверждены = {unc}")
    assert unc == [], f"не подтверждены выводом cell-082: {unc}"


def test_inv_1_detector_base_unconfirmed_is_exactly_2_54():
    """INV-1 (детектор на BASE): в родителе «2.54» не подтверждён выводом cell-082 — других нет."""
    unc = _unconfirmed_084(_nb(BASE))
    print(f"\nBASE={BASE[:9]}: не подтверждены = {unc}")
    assert unc == ["2.54"], unc


def test_inv_1_detector_mutated_2_55_in_memory_fails():
    """INV-1 (детектор в памяти): «2.54%» заменено на «2.55%» в REV — детектор обязан назвать «2.55»."""
    nb = _nb(REV)
    c = _by_id(nb, CELL_TXT)
    c["source"] = _src(c).replace("2.54%", "2.55%")
    unc = _unconfirmed_084(nb)
    print(f"\nмутация 2.54→2.55 в памяти: не подтверждены = {unc}")
    assert "2.55" in unc, unc


# ---------------------------------------------------------------- INV-2: разбор stream cell-082

def _inv2_errors(nb):
    errs = []
    c = _by_id(nb, CELL_DEV)
    m_n = N_PATHS_RE.search(_src(c))
    if not m_n:
        return ["в source cell-082 нет n_paths по умолчанию"]
    n_default = int(m_n.group(1).replace("_", ""))
    out = _stdout(c)
    lines = out.splitlines()
    if len(lines) != 1:
        return [f"stdout cell-082: ожидалась одна строка, найдено {len(lines)}: {out!r}"]
    m = PRINT_RE.match(lines[0])
    if not m:
        return [f"строка не по формату INV-2: {lines[0]!r}"]
    r_print = Decimal(m.group(1))
    mcse = float(m.group(2))
    n_printed = int(m.group(3).replace(",", ""))
    rows = [ln for ln in _plain(c).splitlines() if ln.startswith(ROW)]
    if len(rows) != 1:
        return [f"в text/plain нет строки «{ROW}»"]
    r_tab = Decimal(rows[0].split()[-1])
    if abs(r_print - r_tab) > Decimal("0.0005"):
        errs.append(f"доля печати {r_print} ≠ таблица {r_tab} (±0.0005)")
    if n_printed != n_default:
        errs.append(f"путей напечатано {n_printed} ≠ default n_paths {n_default}")
    expected = math.sqrt(float(r_print) * (1 - float(r_print)) / n_default)
    if abs(mcse - expected) > 0.005 * mcse + 5e-7:
        errs.append(f"MCSE {mcse} ≠ √(r(1−r)/N) = {expected:.6g}")
    mantissa = m.group(2).split("e")[0].replace(".", "").lstrip("0")
    if len(mantissa) != 3:
        errs.append(f"у MCSE {m.group(2)!r} не 3 значащие цифры")
    return errs


def test_inv_2_rev_stream_cell_082_format_share_mcse_paths():
    """INV-2 (крит. 2): stream cell-082 на REV — одна строка формата, доля = таблице ±0.0005, MCSE = √(r(1−r)/N),
    3 значащие цифры, путей = default n_paths."""
    c = _by_id(_nb(REV), CELL_DEV)
    print(f"\nREV stdout cell-082: {_stdout(c)!r}")
    errs = _inv2_errors(_nb(REV))
    assert errs == [], errs


def test_inv_2_detector_mcse_doubled_in_memory_fails():
    """INV-2 (детектор в памяти): MCSE ×2 (0.000157 → 0.000314) в stream — проверка обязана упасть."""
    nb = _nb(REV)
    c = _by_id(nb, CELL_DEV)
    idx = next(i for i, o in enumerate(c["outputs"]) if o.get("output_type") == "stream")
    c["outputs"][idx]["text"] = _stdout(c).replace("MCSE 0.000157", "MCSE 0.000314")
    errs = _inv2_errors(nb)
    print(f"\nMCSE ×2 в памяти: ошибки = {errs}")
    assert errs and any("MCSE" in e for e in errs), errs


def test_inv_2_detector_base_without_stream_fails():
    """INV-2 (детектор на BASE): в родителе stream cell-082 отсутствует — проверка обязана упасть."""
    errs = _inv2_errors(_nb(BASE))
    print(f"\nBASE (stream отсутствует): ошибки = {errs}")
    assert errs, "на BASE проверка прошла, хотя stream отсутствует"


# ---------------------------------------------------------------- INV-3: source cell-082 и cell-084 = BASE + правка

def test_inv_3_rev_source_cell_082_equals_base_plus_insert():
    """INV-3 (структурный, крит. 1): source cell-082 на REV = BASE с вставкой из спеки после `deviations = deviation_table()`."""
    base_src = _src(_by_id(_nb(BASE), CELL_DEV))
    assert base_src.count(ANCHOR) == 1, "якорь вставки не единственный в BASE"
    expected = base_src.replace(ANCHOR, ANCHOR + INSERT, 1)
    got = _src(_by_id(_nb(REV), CELL_DEV))
    assert got == expected, "source cell-082 на REV отличается от BASE+вставка (см. diff в логе ниже)\n" + \
        "\n".join(__import__("difflib").unified_diff(expected.splitlines(), got.splitlines(), "expected", "rev", lineterm=""))


def test_inv_3_rev_source_cell_084_equals_base_plus_one_replacement():
    """INV-3 (структурный, крит. 4): source cell-084 на REV = BASE с одной заменой OLD_TXT → NEW_TXT."""
    base_src = _src(_by_id(_nb(BASE), CELL_TXT))
    assert base_src.count(OLD_TXT) == 1, "фраза для замены не единственная в BASE"
    expected = base_src.replace(OLD_TXT, NEW_TXT, 1)
    got = _src(_by_id(_nb(REV), CELL_TXT))
    assert got == expected, "source cell-084 на REV ≠ BASE + замена"


def test_inv_3_rev_cell_084_says_this_run_and_mcse_and_2_54_is_printed_value():
    """INV-3 (крит. 4 + крит. 3): в cell-084 есть «в этом прогоне» и «MCSE»; число 2.54 = 100·доля из напечатанного вывода."""
    nb = _nb(REV)
    txt = _src(_by_id(nb, CELL_TXT))
    assert "в этом прогоне" in txt and "MCSE" in txt
    r = Decimal(PRINT_RE.match(_stdout(_by_id(nb, CELL_DEV)).splitlines()[0]).group(1))
    assert f"{100 * r:.2f}%" in txt or f"{100 * r:.2f} " in txt, f"100·доля={100 * r:.2f} не в тексте"
    print(f"\n100·доля из вывода = {100 * r:.2f}; фраза: {NEW_TXT!r}")


def test_inv_3_detector_base_source_fails():
    """INV-3 (детектор на BASE): на родителе source cell-082 и cell-084 не равны BASE+правка."""
    base = _nb(BASE)
    assert _src(_by_id(base, CELL_DEV)) != _src(_by_id(base, CELL_DEV)).replace(ANCHOR, ANCHOR + INSERT, 1)
    assert _src(_by_id(base, CELL_TXT)) != _src(_by_id(base, CELL_TXT)).replace(OLD_TXT, NEW_TXT, 1)


# ---------------------------------------------------------------- INV-4: остальное побайтно как BASE

def _inv4_errors(base, rev):
    errs = []
    for k in ("metadata", "nbformat", "nbformat_minor"):
        if base.get(k) != rev.get(k):
            errs.append(f"верхнеуровневое {k} различается")
    ids_b = [c.get("id") for c in base["cells"]]
    ids_r = [c.get("id") for c in rev["cells"]]
    if ids_b != ids_r:
        errs.append("списки id различаются или порядок другой")
    rb = {c.get("id"): c for c in base["cells"]}
    rr = {c.get("id"): c for c in rev["cells"]}
    for cid in ids_b:
        cb, cr = rb[cid], rr.get(cid)
        if cr is None:
            continue
        if cid == CELL_DEV:
            diff = sorted(k for k in set(cb) | set(cr) if k not in ("source", "outputs") and cb.get(k) != cr.get(k))
            if diff:
                errs.append(f"{cid}: различаются ключи {diff} (разрешены только source, outputs)")
            ob, orr = cb.get("outputs", []), cr.get("outputs", [])
            ex_b = [o for o in ob if o.get("output_type") == "execute_result"]
            ex_r = [o for o in orr if o.get("output_type") == "execute_result"]
            if _canon(ex_b) != _canon(ex_r):
                errs.append(f"{cid}: execute_result ≠ BASE")
            streams = [o for o in orr if o.get("output_type") == "stream"]
            others = [o for o in orr if o.get("output_type") not in ("stream", "execute_result")]
            if len(streams) != 1 or others:
                errs.append(f"{cid}: ожидался один stream и прежний execute_result, получено "
                            f"{[o.get('output_type') for o in orr]}")
            elif not orr or orr[0].get("output_type") != "stream" or orr[-1].get("output_type") != "execute_result":
                errs.append(f"{cid}: stream должен стоять перед execute_result")
        elif cid == CELL_TXT:
            diff = sorted(k for k in set(cb) | set(cr) if k != "source" and cb.get(k) != cr.get(k))
            if diff:
                errs.append(f"{cid}: различаются ключи {diff} (разрешён только source)")
        elif _canon(cb) != _canon(cr):
            errs.append(f"{cid}: ≠ BASE (как json)")
    return errs


def test_inv_4_rev_other_cells_and_metadata_equal_base():
    """INV-4 (структурный, крит. 5; Q-INV-D): на REV все ячейки кроме cell-082/084 и метаданные равны BASE;
    cell-082 различается только source/outputs (execute_result и execution_count прежние); cell-084 — только source."""
    errs = _inv4_errors(_nb(BASE), _nb(REV))
    print(f"\nINV-4 на REV, ошибки: {errs}")
    assert errs == [], errs


def test_inv_4_detector_mutated_cell_083_outputs_fails():
    """INV-4 (детектор в памяти): мутация outputs cell-083 в копии REV — проверка обязана упасть."""
    rev = copy.deepcopy(_nb(REV))
    c = _by_id(rev, CELL_PLOT)
    c["outputs"][0]["data"]["text/plain"] = ["<mutated>"]
    errs = _inv4_errors(_nb(BASE), rev)
    print(f"\nмутация outputs cell-083 в памяти: ошибки = {errs}")
    assert any(CELL_PLOT in e for e in errs), errs


# ---------------------------------------------------------------- INV-5: LATER_EDITS в test_Q05 и его A-INV-3

def _load_q05():
    spec = importlib.util.spec_from_file_location("test_Q05_for_q22", TESTS / "test_Q05.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _run_q05_a_inv_3(extra_env=None):
    env = dict(os.environ)
    env.pop("Q05_LATER_FROM", None)
    env.update(extra_env or {})
    return subprocess.run(
        [sys.executable, "-m", "pytest", "tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source",
         "-q", "-p", "no:cacheprovider"],
        cwd=str(ROOT), env=env, capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=600)


def test_inv_5_later_edits_maps_cell_082_and_084_to_q22():
    """INV-5 (структурный, крит. 7): test_Q05.LATER_EDITS содержит cell-082 и cell-084 → 'Q22'."""
    mod = _load_q05()
    print(f"\nLATER_EDITS = {mod.LATER_EDITS}")
    assert mod.LATER_EDITS.get("cell-082") == "Q22"
    assert mod.LATER_EDITS.get("cell-084") == "Q22"


def test_inv_5_a_inv_3_green_on_head():
    """INV-5 (крит. 7): A-INV-3 test_Q05 на HEAD (Q05_LATER_FROM по умолчанию) зелёный."""
    r = _run_q05_a_inv_3()
    print("\n" + r.stdout[-1500:] + r.stderr[-500:])
    assert r.returncode == 0, "A-INV-3 на HEAD красный"


def test_inv_5_a_inv_3_red_naming_cell_082_when_later_from_base():
    """INV-5 (детектор): при Q05_LATER_FROM=BASE записи Q22 не применяются — A-INV-3 красный и называет cell-082."""
    r = _run_q05_a_inv_3({"Q05_LATER_FROM": BASE})
    out = r.stdout + r.stderr
    print("\n" + out[-1500:])
    assert r.returncode != 0, "при Q05_LATER_FROM=BASE A-INV-3 зелёный — детектор не работает"
    assert "cell-082" in out, "красный A-INV-3 не назвал cell-082"


# ---------------------------------------------------------------- Q-INV-B: белый список коммитов «Q22:»

def test_q_inv_b_q22_commits_touch_only_whitelisted_files():
    """Q-INV-B (крит. белого списка спеки): каждый коммит «Q22:» меняет только файлы белого списка."""
    errs = []
    n = 0
    for ln in _git("log", "--format=%H%x09%s").splitlines():
        h, s = ln.split("\t", 1)
        if not s.startswith("Q22:"):
            continue
        n += 1
        for f in [x for x in _git("show", "--name-only", "--format=", h).splitlines() if x]:
            if f not in WHITELIST and not WHITELIST_RE.match(f):
                errs.append(f"{h[:9]}: {f}")
    print(f"\ncommits Q22: {n}; вне белого списка: {errs}")
    assert n >= 1
    assert errs == [], errs


# ---------------------------------------------------------------- INV-6 (slow): префикс П4 до cell-082 исполняется

@pytest.mark.slow
def test_inv_6_slow_prefix_to_cell_082_executes_and_stream_equals_saved(tmp_path):
    """INV-6 (slow, исполняемость): префикс П4 до cell-082 включительно исполняется nbclient ядром из .venv-tests
    без ошибок; stdout cell-082 прогона равен сохранённому на REV (пути ipykernel нормализованы)."""
    assert ".venv-tests" in sys.executable, f"тест должен идти из .venv-tests: {sys.executable}"
    saved_nb = _nb(REV)
    idx = next(i for i, c in enumerate(saved_nb["cells"]) if c.get("id") == CELL_DEV)
    prefix = copy.deepcopy(saved_nb)
    prefix["cells"] = prefix["cells"][: idx + 1]

    work = tmp_path / "p4"
    shutil.copytree(ROOT / P4_DIR, work, ignore=shutil.ignore_patterns("*.ipynb"))
    netdir = tmp_path / "netblock"
    netdir.mkdir()
    (netdir / "sitecustomize.py").write_text(NET_BLOCK_SRC, encoding="utf-8")
    path = os.path.dirname(sys.executable) + os.pathsep + os.environ.get("PATH", "")

    # backend=None: MPLBACKEND не задан (как B06c), иначе картинки не пишутся
    import nbformat  # нормализация: source/text как строки, как в B06c (nbformat.read)
    prefix = nbformat.reads(json.dumps(prefix, ensure_ascii=False), as_version=4)
    run = execute_notebook(prefix, cwd=work, backend=None, cell_timeout=900, total_timeout=2400,
                           extra_env={"PYTHONPATH": str(netdir), "PATH": path})
    errs = [c.get("id") for c in run.cells if c.get("cell_type") == "code"
            for o in c.get("outputs", []) if o.get("output_type") == "error"]
    got = _norm(_stdout(_by_id(run, CELL_DEV)))
    saved = _norm(_stdout(_by_id(saved_nb, CELL_DEV)))
    print(f"\nпрефикс: {len(prefix['cells'])} ячеек; ячейки с ошибками: {errs}\n"
          f"stdout прогона: {got!r}\nstdout сохранённый: {saved!r}")
    assert not errs, f"ячейки с ошибками: {errs}"
    assert got == saved, "stream cell-082 прогона ≠ сохранённому"
```
