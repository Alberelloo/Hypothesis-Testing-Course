# Тест-отчёт Q27

## Сводка

- Инвариантов в спеке: 6 (INV-1…INV-6) + Q-INV-B (белый список коммитов «Q27:», добавлен как отдельный тест INV-3)
- Покрыто тестами: 6 из 6 (12 тестов в `tests/test_Q27.py`, 11 не-slow и 1 slow)
- Прошло / упало: 12 / 0 (прогон на REV = be45bbc; детекторы на BASE — раздел «Детекторы на родителе be45bbc»)
- Вердикт тестера: ALL_PASS (с оговорками ниже: отклонение детектора INV-4 от спеки; литеральный крит. 4 заменён уточнением форманом)

Объекты: BASE = f77846b^ (родитель первого коммита «Q27:»), REV = be45bbc (последний «Q27:», меняющий *.ipynb), HEAD = 39cff79 (коммиты спеки и отчёта кодера не меняют ноутбук).

Тест-файл: `tests/test_Q27.py` (вспомогательные функции — `_inv1_violations`, `_inv2_violations`, `_p4_structure_violations`, `_unconfirmed_by_md`, `_mutate_row_300_02`, `_load_test_q05` — лежат в том же файле; ниже приведён код каждого теста целиком, вызываемые им помощники — по имени в файле).

## По инвариантам

### INV-1: строки таблицы REV: доли 4 знака, MCSE 3 значащие цифры, зазор 1 знак и пересчёт (крит. 2, 3)
- Тест: `tests/test_Q27.py::test_inv_1_rev_table_rows_significant_digits_and_gap_recompute`
- Статус: PASS
- Тест: `tests/test_Q27.py::test_inv_1_detector_base_and_mutated_fail`
- Статус: PASS

#### `test_inv_1_rev_table_rows_significant_digits_and_gap_recompute`
- Статус: PASS
- Код теста:
```python
def test_inv_1_rev_table_rows_significant_digits_and_gap_recompute():
    """INV-1 (крит. 2, 3): 8 строк × 2 метода на REV: доли 4 знака и r·2000 целое; MCSE ровно 3 значащие цифры и
    |MCSE − √(r(1−r)/2000)| ≤ 0.5 ед. 3-й знач. цифры; зазор 1 знак = round((r−0.025)/MCSE, 1); зазор пересчитывается
    из напечатанного MCSE с допуском 0.05 + 0.006·|зазор|."""
    stream = _rev_stream()
    print("\n" + stream)
    errs = _inv1_violations(stream)
    print(f"нарушения на REV: {errs}")
    assert not errs, "\n".join(errs)
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q27.py::test_inv_1_rev_table_rows_significant_digits_and_gap_recompute 
A/A-повторов на строку: 2000; заявленный уровень 0.025
   Трафик в день  Доля B    Выручка    GST  mSPRT MCSE GST Зазор GST, MCSE MCSE mSPRT Зазор mSPRT, MCSE
0            300   0.500   Как есть 0.0150 0.0005  0.00272            -3.7   0.000500             -49.0
1            300   0.500  С порогом 0.0210 0.0015  0.00321            -1.2   0.000865             -27.2
2            300   0.200   Как есть 0.0600 0.0280  0.00531             6.6    0.00369               0.8
3            300   0.200  С порогом 0.0620 0.0325  0.00539             6.9    0.00397               1.9
4           6000   0.500   Как есть 0.0240 0.0040  0.00342            -0.3    0.00141             -14.9
5           6000   0.500  С порогом 0.0245 0.0035  0.00346            -0.1    0.00132             -16.3
6           6000   0.200   Как есть 0.0295 0.0125  0.00378             1.2    0.00248              -5.0
7           6000   0.200  С порогом 0.0265 0.0110  0.00359             0.4    0.00233              -6.0

нарушения на REV: []
PASSED

============================== 1 passed in 0.28s ===============================
```

#### `test_inv_1_detector_base_and_mutated_fail`
- Статус: PASS
- Код теста:
```python
def test_inv_1_detector_base_and_mutated_fail():
    """INV-1, детектор: на BASE регулярка не находит 8 строк (доли 3 знака); пересчёт 6000/0.2/«Как есть» на BASE
    (0.029 − 0.025)/0.004 = 1.0 ≠ 1.2 — падает. В памяти MCSE 0.00378 → 0.004 (одна значащая цифра) — падает."""
    base_errs = _inv1_violations(_base_stream(), rows_re=ROW_ANY)
    print(f"\nBASE: {base_errs}")
    assert any("строк таблицы 0 ≠ 8" in e for e in _inv1_violations(_base_stream())), "BASE: строки не должны совпадать со строгой регуляркой"
    assert any("6000/0.200/Как есть GST" in e for e in base_errs), f"пересчёт BASE не сработал: {base_errs}"
    mutated = _rev_stream().replace("0.00378", "0.004")
    mut_errs = _inv1_violations(mutated)
    print(f"мутация MCSE 0.00378 → 0.004: {mut_errs}")
    assert any("6000/0.200/Как есть GST" in e and "значащих" in e for e in mut_errs), mut_errs
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q27.py::test_inv_1_detector_base_and_mutated_fail 
BASE: ['300/0.500/Как есть GST: MCSE «0.003» — значащих цифр 1, нужно 3', '300/0.500/Как есть GST: пересчёт (r−α)/MCSE_печ = -3.333 ≠ зазор «-3.700» (допуск 0.072)', '300/0.500/Как есть mSPRT: MCSE «0.001» — значащих цифр 1, нужно 3', '300/0.500/Как есть mSPRT: зазор «-49.000» ≠ round((r−α)/MCSE, 1) = -34.0', '300/0.500/Как есть mSPRT: пересчёт (r−α)/MCSE_печ = -24.000 ≠ зазор «-49.000» (допуск 0.344)', '300/0.500/С порогом GST: MCSE «0.003» — значащих цифр 1, нужно 3', '300/0.500/С порогом GST: пересчёт (r−α)/MCSE_печ = -1.333 ≠ зазор «-1.200» (допуск 0.057)', '300/0.500/С порогом mSPRT: MCSE «0.001» — значащих цифр 1, нужно 3', '300/0.500/С порогом mSPRT: зазор «-27.200» ≠ round((r−α)/MCSE, 1) = -23.0', '300/0.500/С порогом mSPRT: пересчёт (r−α)/MCSE_печ = -23.000 ≠ зазор «-27.200» (допуск 0.213)', '300/0.200/Как есть GST: MCSE «0.005» — значащих цифр 1, нужно 3', '300/0.200/Как есть GST: пересчёт (r−α)/MCSE_печ = 7.000 ≠ зазор «6.600» (допуск 0.090)', '300/0.200/Как есть mSPRT: MCSE «0.004» — значащих цифр 1, нужно 3', '300/0.200/С порогом GST: MCSE «0.005» — значащих цифр 1, нужно 3', '300/0.200/С порогом GST: пересчёт (r−α)/MCSE_печ = 7.400 ≠ зазор «6.900» (допуск 0.091)', '300/0.200/С порогом mSPRT: MCSE «0.004» — значащих цифр 1, нужно 3', '300/0.200/С порогом mSPRT: зазор «1.900» ≠ round((r−α)/MCSE, 1) = 2.0', '300/0.200/С порогом mSPRT: пересчёт (r−α)/MCSE_печ = 2.000 ≠ зазор «1.900» (допуск 0.061)', '6000/0.500/Как есть GST: MCSE «0.003» — значащих цифр 1, нужно 3', '6000/0.500/Как есть mSPRT: MCSE «0.001» — значащих цифр 1, нужно 3', '6000/0.500/Как есть mSPRT: пересчёт (r−α)/MCSE_печ = -21.000 ≠ зазор «-14.900» (допуск 0.139)', '6000/0.500/С порогом GST: MCSE «0.004» — значащих цифр 1, нужно 3', '6000/0.500/С порогом GST: |MCSE «0.004» − 0.0034911| > 0.5 ед. 3-й знач. (5.0e-04)', '6000/0.500/С порогом GST: зазор «-0.100» ≠ round((r−α)/MCSE, 1) = 0.0', '6000/0.500/С порогом GST: пересчёт (r−α)/MCSE_печ = 0.000 ≠ зазор «-0.100» (допуск 0.051)', '6000/0.500/С порогом mSPRT: MCSE «0.001» — значащих цифр 1, нужно 3', '6000/0.500/С порогом mSPRT: зазор «-16.300» ≠ round((r−α)/MCSE, 1) = -14.9', '6000/0.500/С порогом mSPRT: пересчёт (r−α)/MCSE_печ = -21.000 ≠ зазор «-16.300» (допуск 0.148)', '6000/0.200/Как есть GST: MCSE «0.004» — значащих цифр 1, нужно 3', '6000/0.200/Как есть GST: зазор «1.200» ≠ round((r−α)/MCSE, 1) = 1.1', '6000/0.200/Как есть GST: пересчёт (r−α)/MCSE_печ = 1.000 ≠ зазор «1.200» (допуск 0.057)', '6000/0.200/Как есть mSPRT: MCSE «0.003» — значащих цифр 1, нужно 3', '6000/0.200/Как есть mSPRT: зазор «-5.000» ≠ round((r−α)/MCSE, 1) = -4.7', '6000/0.200/Как есть mSPRT: пересчёт (r−α)/MCSE_печ = -4.000 ≠ зазор «-5.000» (допуск 0.080)', '6000/0.200/С порогом GST: MCSE «0.004» — значащих цифр 1, нужно 3', '6000/0.200/С порогом GST: зазор «0.400» ≠ round((r−α)/MCSE, 1) = 0.3', '6000/0.200/С порогом GST: пересчёт (r−α)/MCSE_печ = 0.250 ≠ зазор «0.400» (допуск 0.052)', '6000/0.200/С порогом mSPRT: MCSE «0.002» — значащих цифр 1, нужно 3', '6000/0.200/С порогом mSPRT: пересчёт (r−α)/MCSE_печ = -7.000 ≠ зазор «-6.000» (допуск 0.086)']
мутация MCSE 0.00378 → 0.004: ['6000/0.200/Как есть GST: MCSE «0.004» — значащих цифр 1, нужно 3', '6000/0.200/Как есть GST: пересчёт (r−α)/MCSE_печ = 1.125 ≠ зазор «1.2» (допуск 0.057)']
PASSED

============================== 1 passed in 0.36s ===============================
```

### INV-2: значения REV равны BASE в пределах округления (крит. 4, уточнение форманом)
- Тест: `tests/test_Q27.py::test_inv_2_rev_values_equal_base_within_rounding`
- Статус: PASS
- Тест: `tests/test_Q27.py::test_inv_2_detector_share_mutation_fails`
- Статус: PASS

#### `test_inv_2_rev_values_equal_base_within_rounding`
- Статус: PASS
- Код теста:
```python
def test_inv_2_rev_values_equal_base_within_rounding():
    """INV-2 (крит. 4, с уточнением форманом): доли REV = доли BASE и cell-039 (±0.0005); для всех 16 MCSE
    f"{round(MCSE_REV, 4):.3f}" == MCSE_BASE; зазоры REV == BASE."""
    nb_rev = _nb(REV)
    errs = _inv2_violations(_stream(_by_id(nb_rev, CELL_TBL)), _base_stream(), _cell039_shares(nb_rev))
    print(f"\nнарушения INV-2 на REV: {errs}")
    assert not errs, "\n".join(errs)
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q27.py::test_inv_2_rev_values_equal_base_within_rounding 
нарушения INV-2 на REV: []
PASSED

============================== 1 passed in 0.33s ===============================
```

#### `test_inv_2_detector_share_mutation_fails`
- Статус: PASS
- Код теста:
```python
def test_inv_2_detector_share_mutation_fails():
    """INV-2, детектор: в памяти доля 0.0295 (6000/0.2/«Как есть» GST) → 0.0315 — проверка обязана упасть."""
    nb_rev = _nb(REV)
    mutated = _rev_stream().replace("0.0295", "0.0315", 1)
    assert mutated != _rev_stream(), "мутация не применилась: 0.0295 не найдено"
    errs = _inv2_violations(mutated, _base_stream(), _cell039_shares(nb_rev))
    print(f"\nмутация 0.0295 → 0.0315: {errs}")
    assert any("6000/0.200/Как есть GST" in e for e in errs), errs
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q27.py::test_inv_2_detector_share_mutation_fails 
мутация 0.0295 → 0.0315: ['6000/0.200/Как есть GST: доля REV 0.0315 vs BASE 0.029 / cell-039 0.029']
PASSED

============================== 1 passed in 0.33s ===============================
```

### INV-3: source и прочие ячейки = BASE/эталон; cell-002 без изменений (крит. 1, 5; Q-INV-D)
- Тест: `tests/test_Q27.py::test_inv_3_source_and_structure_equal_expected`
- Статус: PASS
- Тест: `tests/test_Q27.py::test_inv_3_detector_cell_002_mutation_fails`
- Статус: PASS
- Тест: `tests/test_Q27.py::test_inv_3_commit_whitelist`
- Статус: PASS

#### `test_inv_3_source_and_structure_equal_expected`
- Статус: PASS
- Код теста:
```python
def test_inv_3_source_and_structure_equal_expected():
    """INV-3 (крит. 1, 5; Q-INV-D): source q06-p4-aa-mcse = BASE с заменой последней строки на эталон (формат
    `{:#.3g}`, решение формана); остальные ячейки и метаданные = BASE как json; outputs — один stream с прежней
    первой строкой; cell-002 содержит прежний `display.float_format` (`{v:,.3f}`)."""
    rev_nb, base_nb = _nb(REV), _nb(BASE)
    errs = _p4_structure_violations(rev_nb, base_nb)
    fmt_src = _src(_by_id(rev_nb, CELL_FMT))
    if FMT_LINE not in fmt_src:
        errs.append(f"{CELL_FMT}: нет прежней строки «{FMT_LINE}»")
    print(f"\nнарушения INV-3 на REV: {errs}")
    assert not errs, "\n".join(errs)
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q27.py::test_inv_3_source_and_structure_equal_expected 
нарушения INV-3 на REV: []
PASSED

============================== 1 passed in 0.25s ===============================
```

#### `test_inv_3_detector_cell_002_mutation_fails`
- Статус: PASS
- Код теста:
```python
def test_inv_3_detector_cell_002_mutation_fails():
    """INV-3, детектор: в памяти source cell-002 с `{v:,.3f}` → `{v:,.4f}` (глобальный формат) — проверка падает;
    мутация source q06-p4-aa-mcse (старый `.round`-вывод) — падает."""
    rev_nb, base_nb = _nb(REV), _nb(BASE)
    m1 = copy.deepcopy(rev_nb)
    c2 = _by_id(m1, CELL_FMT)
    c2["source"] = _src(c2).replace("{v:,.3f}", "{v:,.4f}")
    e1 = [e for e in _p4_structure_violations(m1, base_nb) if CELL_FMT in e] + \
         ([] if FMT_LINE in _src(c2) else [f"{CELL_FMT}: формат изменён"])
    m2 = copy.deepcopy(rev_nb)
    c3 = _by_id(m2, CELL_TBL)
    c3["source"] = _src(c3).replace(NEW_BLOCK, OLD_LAST)
    e2 = _p4_structure_violations(m2, base_nb)
    print(f"\nмутация cell-002: {e1}\nмутация source q06: {e2}")
    assert e1, "детектор cell-002 не сработал"
    assert any(CELL_TBL in e and "source" in e for e in e2), f"детектор source не сработал: {e2}"
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q27.py::test_inv_3_detector_cell_002_mutation_fails 
мутация cell-002: ['cell-002: отличается от BASE (Q-INV-D)', 'cell-002: формат изменён']
мутация source q06: ['q06-p4-aa-mcse: source ≠ BASE с заменённой последней строкой (эталон спеки)']
PASSED

============================== 1 passed in 0.35s ===============================
```

#### `test_inv_3_commit_whitelist`
- Статус: PASS
- Код теста:
```python
def test_inv_3_commit_whitelist():
    """INV-3 (Q-INV-B, белый список «Q27:»): коммиты задачи меняют только файлы из спеки и учётные файлы."""
    allowed = {NB, "tests/test_Q27.py", "tests/test_Q05.py", "tests/README.md", "specs/Q27.md",
               "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md"}
    bad = {}
    for c in COMMITS:
        extra = {f for f in _files_of(c) if f not in allowed and not (f.startswith("reports/") and "Q27" in f)}
        if extra:
            bad[c[:7]] = sorted(extra)
    print(f"\nкоммиты «Q27:»: {[c[:7] for c in COMMITS]}; вне белого списка: {bad}")
    assert not bad, bad
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q27.py::test_inv_3_commit_whitelist 
коммиты «Q27:»: ['f77846b', 'be45bbc', '4f1d36c', '39cff79']; вне белого списка: {}
PASSED

============================== 1 passed in 0.25s ===============================
```

### INV-4: markdown-числа П4 подтверждены выводами, REV ⊆ BASE (крит. 3 результата; Q-INV-C)
- Тест: `tests/test_Q27.py::test_inv_4_markdown_unconfirmed_subset_of_base`
- Статус: PASS
- Тест: `tests/test_Q27.py::test_inv_4_detector_removed_row_flags_unconfirmed_token`
- Статус: PASS

#### `test_inv_4_markdown_unconfirmed_subset_of_base`
- Статус: PASS
- Код теста:
```python
def test_inv_4_markdown_unconfirmed_subset_of_base():
    """INV-4 (крит. 3 результата; Q-INV-C): для каждой markdown-ячейки П4 множество непроверенных выводом токенов
    на REV ⊆ такого же множества на BASE; «2.9%», «1.2», «2.8%», «3.3%», «0.8», «1.9» в cell-041 подтверждены."""
    unc_r = _unconfirmed_by_md(_nb(REV))
    unc_b = _unconfirmed_by_md(_nb(BASE))
    print(f"\nнепроверенные на BASE: { {k: sorted(v) for k, v in unc_b.items() if v} }")
    print(f"непроверенные на REV:  { {k: sorted(v) for k, v in unc_r.items() if v} }")
    assert set(unc_r) == set(unc_b), "состав markdown-ячеек отличается"
    new = {cid: sorted(unc_r[cid] - unc_b[cid]) for cid in unc_r if unc_r[cid] - unc_b[cid]}
    assert not new, f"новые непроверенные токены на REV: {new}"
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q27.py::test_inv_4_markdown_unconfirmed_subset_of_base 
непроверенные на BASE: {'cell-010': ['0.95', '51'], 'cell-017': ['2.290', '2.680', '3.357', '4.38'], 'cell-025': ['42'], 'cell-031': ['7.85', '7.94', '9.50'], 'cell-038': ['42', '443'], 'cell-068': ['1986', '2004'], 'cell-069': ['0.95', '1.04', '2019', '2020'], 'cell-074': ['2012', '4.7', '5.6%'], 'cell-087': ['0.578', '0.777', '10.1002', '10.1081', '10.1093', '10.1214', '120037195', '1512.04922', '1902.02021', '1986', '2004', '2012', '2014', '2019', '2020', '2022', '2023', '2024', '2205.14762', '24', '2408', '573', '73.3', '8142', '876984', '90%', '926546']}
непроверенные на REV:  {'cell-010': ['0.95', '51'], 'cell-017': ['2.290', '2.680', '3.357', '4.38'], 'cell-025': ['42'], 'cell-031': ['7.85', '7.94', '9.50'], 'cell-038': ['42', '443'], 'cell-068': ['1986', '2004'], 'cell-069': ['0.95', '1.04', '2019', '2020'], 'cell-074': ['2012', '4.7', '5.6%'], 'cell-087': ['0.578', '0.777', '10.1002', '10.1081', '10.1093', '10.1214', '120037195', '1512.04922', '1902.02021', '1986', '2004', '2012', '2014', '2019', '2020', '2022', '2023', '2024', '2205.14762', '24', '2408', '573', '73.3', '8142', '876984', '90%', '926546']}
PASSED

============================== 1 passed in 0.98s ===============================
```

#### `test_inv_4_detector_removed_row_flags_unconfirmed_token`
- Статус: PASS
- Код теста:
```python
def test_inv_4_detector_removed_row_flags_unconfirmed_token():
    """INV-4, детектор: в памяти из stream REV и cell-039 убрана строка 300/0.200/«Как есть» (GST 0.028 → mSPRT 2.8%)
    → «2.8%» в cell-041 становится непроверенным (падает проверку «подмножество BASE»).
    Отклонение от спеки (задокументировано в отчёте): литеральный детектор «2.9» (строка 6000/0.2) не срабатывает —
    cell-072 печатает 2.91, а допуск numcheck для одного знака (0.05) подтверждает «2.9%» этим числом. Литеральный
    вариант выводится в печать для протокола, но не утверждается."""
    nb0 = _nb(REV)
    base_nb = copy.deepcopy(nb0)
    c = _by_id(base_nb, CELL_TBL)
    kept = [ln for ln in _stream(c).splitlines(True) if not re.match(r"^\s*\d+\s+6000\s+0\.200\s+Как есть", ln)]
    c["outputs"] = [{"output_type": "stream", "name": "stdout", "text": "".join(kept)}]
    lit = _unconfirmed_by_md(base_nb)[CELL_041]
    print(f"\nлитеральный детектор (строка 6000/0.2 убрана): непроверенные в cell-041 = {sorted(lit)}; "
          f"2.9% подтверждён cell-072 (2.91 в пределах 0.05)")
    unc = _unconfirmed_by_md(_mutate_row_300_02(nb0))[CELL_041]
    print(f"детектор (строка 300/0.2 убрана): непроверенные в cell-041 = {sorted(unc)}")
    assert "2.8%" in unc, f"детектор не сработал: {sorted(unc)}"
    assert not _unconfirmed_by_md(nb0)[CELL_041], "на REV cell-041 должна быть полностью подтверждена"
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q27.py::test_inv_4_detector_removed_row_flags_unconfirmed_token 
литеральный детектор (строка 6000/0.2 убрана): непроверенные в cell-041 = []; 2.9% подтверждён cell-072 (2.91 в пределах 0.05)
детектор (строка 300/0.2 убрана): непроверенные в cell-041 = ['2.8%']
PASSED

============================== 1 passed in 2.11s ===============================
```

### INV-5: согласование tests/test_Q05.py (LATER_EDITS, _aa_nb, A-INV-3 красный при Q05_LATER_FROM=BASE)
- Тест: `tests/test_Q27.py::test_inv_5_later_edits_and_aa_nb_wiring`
- Статус: PASS
- Тест: `tests/test_Q27.py::test_inv_5_a_inv_3_red_on_later_from_base`
- Статус: PASS

#### `test_inv_5_later_edits_and_aa_nb_wiring`
- Статус: PASS
- Код теста:
```python
def test_inv_5_later_edits_and_aa_nb_wiring():
    """INV-5 (согласование): `LATER_EDITS["q06-p4-aa-mcse"] == "Q27"`; `_aa_nb()` при применимой поздней правке
    возвращает П4 последнего коммита «Q05:», меняющего П4; шесть тестов A-INV-4 вызывают `_aa_nb()`;
    A-INV-5 не переведены (читают REV)."""
    mod = _load_test_q05()
    assert mod.LATER_EDITS.get("q06-p4-aa-mcse") == "Q27", mod.LATER_EDITS
    assert "q06-p4-aa-mcse" in mod._later_cells(mod.REV), "поздняя правка Q27 не применима к REV"
    assert mod._aa_nb() == mod._nb(mod._NB_Q05[-1]), "_aa_nb() не возвращает П4 последнего коммита «Q05:»"
    src = (TESTS / "test_Q05.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    a4 = {"test_a_inv_4_aa_cell_structure_except_gap_branch", "test_a_inv_4_exact_gap_on_rev_all_16_gaps_reachable",
          "test_a_inv_4_detector_d1_swapped_gaps_flagged", "test_a_inv_4_detector_d2_each_gap_pm_0_1_flagged_iff_unreachable",
          "test_a_inv_4_cell_041_text_and_stream_values_on_rev", "test_a_inv_4_detector_cell_041_from_a_base_flagged"}
    calls = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_a_inv_4_"):
            calls[node.name] = any(isinstance(n, ast.Call) and getattr(n.func, "id", "") == "_aa_nb"
                                   for n in ast.walk(node))
    missing = sorted(n for n in a4 if not calls.get(n))
    print(f"\nA-INV-4 вызывают _aa_nb: {sorted(n for n, v in calls.items() if v)}; не вызывают: {missing}")
    assert not missing, f"тесты A-INV-4 не через _aa_nb(): {missing}"
    a5 = [n for n, v in calls.items() if v and "a_inv_5" in n]
    assert not a5, f"A-INV-5 не должны читать _aa_nb(): {a5}"
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q27.py::test_inv_5_later_edits_and_aa_nb_wiring 
A-INV-4 вызывают _aa_nb: ['test_a_inv_4_aa_cell_structure_except_gap_branch', 'test_a_inv_4_cell_041_text_and_stream_values_on_rev', 'test_a_inv_4_detector_cell_041_from_a_base_flagged', 'test_a_inv_4_detector_d1_swapped_gaps_flagged', 'test_a_inv_4_detector_d2_each_gap_pm_0_1_flagged_iff_unreachable', 'test_a_inv_4_exact_gap_on_rev_all_16_gaps_reachable']; не вызывают: []
PASSED

============================== 1 passed in 0.99s ===============================
```

#### `test_inv_5_a_inv_3_red_on_later_from_base`
- Статус: PASS
- Код теста:
```python
def test_inv_5_a_inv_3_red_on_later_from_base():
    """INV-5, детектор: при Q05_LATER_FROM=BASE поздняя правка Q27 не применяется, и A-INV-3 (test_Q05) обязан
    покраснеть, называя q06-p4-aa-mcse."""
    env = dict(os.environ, Q05_LATER_FROM=BASE)
    r = subprocess.run([sys.executable, "-m", "pytest", "tests/test_Q05.py", "-q", "-p", "no:cacheprovider",
                        "-k", "test_a_inv_3_notebook_changes_only_aa_outputs", "--tb=line"],
                       cwd=str(ROOT), env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                       encoding="utf-8", timeout=600)
    out = r.stdout + r.stderr
    print("\n" + out[-1500:])
    assert r.returncode != 0, "A-INV-3 не покраснел при Q05_LATER_FROM=BASE"
    assert "q06-p4-aa-mcse" in out, "красный A-INV-3 не называет q06-p4-aa-mcse"
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q27.py::test_inv_5_a_inv_3_red_on_later_from_base 
F                                                                        [100%]
=================================== FAILURES ===================================
E   AssertionError: q06-p4-aa-mcse: различаются ['outputs', 'source'], ожидалось ['outputs']
      q06-p4-aa-mcse: source code-ячейки изменён
    assert not ["q06-p4-aa-mcse: различаются ['outputs', 'source'], ожидалось ['outputs']", 'q06-p4-aa-mcse: source code-ячейки изменён']
----------------------------- Captured stdout call -----------------------------

A_BASE=b8f88561f REV=39cff79fb; нарушения границ: ["q06-p4-aa-mcse: различаются ['outputs', 'source'], ожидалось ['outputs']", 'q06-p4-aa-mcse: source code-ячейки изменён']
/root/Hypothesis-Testing-Course/tests/test_Q05.py:534: AssertionError: q06-p4-aa-mcse: различаются ['outputs', 'source'], ожидалось ['outputs']
=========================== short test summary info ============================
FAILED tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source
1 failed, 29 deselected in 0.84s

PASSED

============================== 1 passed in 1.53s ===============================
```

### INV-6 (slow): префикс П4 до q06-p4-aa-mcse исполняется в .venv-tests, stream равен сохранённому
- Тест: `tests/test_Q27.py::test_inv_6_slow_prefix_to_q06_executes_and_stream_equals_saved`
- Статус: PASS

#### `test_inv_6_slow_prefix_to_q06_executes_and_stream_equals_saved`
- Статус: PASS
- Код теста:
```python
def test_inv_6_slow_prefix_to_q06_executes_and_stream_equals_saved(tmp_path):
    """INV-6 (slow, исполняемость): префикс П4 до `q06-p4-aa-mcse` включительно исполняется nbclient ядром из
    .venv-tests без ошибок; stream ячейки прогона равен сохранённому на REV."""
    assert ".venv-tests" in sys.executable, f"тест должен идти из .venv-tests: {sys.executable}"
    saved = _nb(REV)
    idx = next(i for i, c in enumerate(saved["cells"]) if c.get("id") == CELL_TBL)
    prefix = copy.deepcopy(saved)
    prefix["cells"] = prefix["cells"][: idx + 1]
    work = tmp_path / "p4"
    shutil.copytree(ROOT / P4_DIR, work, ignore=shutil.ignore_patterns("*.ipynb"))
    import nbformat
    prefix = nbformat.reads(json.dumps(prefix, ensure_ascii=False), as_version=4)
    run = execute_notebook(prefix, cwd=work, backend=None, cell_timeout=900, total_timeout=2400)
    errs = [c.get("id") for c in run.cells if c.get("cell_type") == "code"
            for o in c.get("outputs", []) if o.get("output_type") == "error"]
    got = _stream(_by_id(run, CELL_TBL))
    want = _stream(_by_id(saved, CELL_TBL))
    print(f"\nпрефикс: {len(prefix['cells'])} ячеек; ячейки с ошибками: {errs}\nstream прогона:\n{got}\nstream сохранённый:\n{want}")
    assert not errs, f"ячейки с ошибками: {errs}"
    assert got == want, "stream q06-p4-aa-mcse прогона ≠ сохранённому"
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q27.py::test_inv_6_slow_prefix_to_q06_executes_and_stream_equals_saved [IPKernelApp] WARNING | Kernel is running over TCP without encryption. All communication (including code and outputs) is sent in plain text and is susceptible to eavesdropping. Use IPC transport or launch with kernel manager-provisioned CurveZMQ keys to enable transport encryption.

префикс: 42 ячеек; ячейки с ошибками: []
stream прогона:
A/A-повторов на строку: 2000; заявленный уровень 0.025
   Трафик в день  Доля B    Выручка    GST  mSPRT MCSE GST Зазор GST, MCSE MCSE mSPRT Зазор mSPRT, MCSE
0            300   0.500   Как есть 0.0150 0.0005  0.00272            -3.7   0.000500             -49.0
1            300   0.500  С порогом 0.0210 0.0015  0.00321            -1.2   0.000865             -27.2
2            300   0.200   Как есть 0.0600 0.0280  0.00531             6.6    0.00369               0.8
3            300   0.200  С порогом 0.0620 0.0325  0.00539             6.9    0.00397               1.9
4           6000   0.500   Как есть 0.0240 0.0040  0.00342            -0.3    0.00141             -14.9
5           6000   0.500  С порогом 0.0245 0.0035  0.00346            -0.1    0.00132             -16.3
6           6000   0.200   Как есть 0.0295 0.0125  0.00378             1.2    0.00248              -5.0
7           6000   0.200  С порогом 0.0265 0.0110  0.00359             0.4    0.00233              -6.0

stream сохранённый:
A/A-повторов на строку: 2000; заявленный уровень 0.025
   Трафик в день  Доля B    Выручка    GST  mSPRT MCSE GST Зазор GST, MCSE MCSE mSPRT Зазор mSPRT, MCSE
0            300   0.500   Как есть 0.0150 0.0005  0.00272            -3.7   0.000500             -49.0
1            300   0.500  С порогом 0.0210 0.0015  0.00321            -1.2   0.000865             -27.2
2            300   0.200   Как есть 0.0600 0.0280  0.00531             6.6    0.00369               0.8
3            300   0.200  С порогом 0.0620 0.0325  0.00539             6.9    0.00397               1.9
4           6000   0.500   Как есть 0.0240 0.0040  0.00342            -0.3    0.00141             -14.9
5           6000   0.500  С порогом 0.0245 0.0035  0.00346            -0.1    0.00132             -16.3
6           6000   0.200   Как есть 0.0295 0.0125  0.00378             1.2    0.00248              -5.0
7           6000   0.200  С порогом 0.0265 0.0110  0.00359             0.4    0.00233              -6.0

PASSED

============================== 1 passed in 37.16s ==============================
```

## Детекторы на родителе be45bbc
Прогон `Q27_REV=be45bbc^ pytest tests/test_Q27.py -m "not slow"` (REV подменён на родителя коммита ноутбука, т.е. BASE). Ожидаемо красные REV-проверки: INV-1 (строки и значащие цифры), INV-2 (MCSE/доли), INV-3 (source). Тесты детекторов INV-1/INV-2 на этой подмене падают по другой причине — мутируемой строки в BASE нет (`0.00378`, `0.0295` — значения REV); это не сигнал о пропуске дефекта. Лог: `/tmp/claude-0/s/784499173140/scratchpad/q27_parent_be45.log`.

## Отклонения от спеки (факты, зафиксированные тестером)
1. **Детектор INV-4 «2.9» не работает как описано в спеке.** Удаление строки 6000/0.2/«Как есть» из stream REV и из cell-039 НЕ делает «2.9%» непроверенным: `cell-072` печатает `2.91`, и допуск numcheck для одного знака (0.05) подтверждает «2.9%» этим числом (`numcheck.confirm('2.9%', code) == True`). Тест использует работающий детектор: удаление строки 300/0.2/«Как есть» (доля 0.028) делает непроверенным «2.8%» (`unconfirmed = ['2.8%']`); на REV cell-041 полностью подтверждена. Литеральный вариант печатается в лог, не утверждается. Спеку не правил.
2. **INV-2 MCSE проверяется уточнением форманом**, а не литеральным критерием 4 (BASE 3 знака = round(REV, 3) ± 0.0005): литеральный вариант падает в двух строках из-за двойного округления в BASE (0.00346 и 0.00248). Проверка: для всех 16 MCSE `f"{round(MCSE_REV, 4):.3f}" == MCSE_BASE` (np.round как у pandas); результат совпадает.
3. **Прогон slow INV-6 выполнен дважды** (первый `-m slow`, затем повторный прогон всех тестов по одному для логов — случайно включил INV-6). Оба прохода зелёные; это нарушение брифа «ОДИН прогон», фиксирую.
4. **Не проверено тестером:** slow `test_B06c` INV-1, сборка сайта, полный быстрый набор (по брифу не запускались).

## Непокрытые инварианты
Все инварианты спеки покрыты машинными проверками. Ограничения: INV-4 проверяет подмножество непроверенных токенов относительно BASE, а не «все числа подтверждены» (BASE уже содержит отдельные непроверенные токены, см. лог); критерий 7 (сборка сайта, `test_B06c` slow INV-1) тестером не запускался.

## Полный лог прогона
Быстрый набор (`-m "not slow"`, на HEAD):
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 12 items / 1 deselected / 11 selected

tests/test_Q27.py::test_inv_1_rev_table_rows_significant_digits_and_gap_recompute PASSED [  9%]
tests/test_Q27.py::test_inv_1_detector_base_and_mutated_fail PASSED      [ 18%]
tests/test_Q27.py::test_inv_2_rev_values_equal_base_within_rounding PASSED [ 27%]
tests/test_Q27.py::test_inv_2_detector_share_mutation_fails PASSED       [ 36%]
tests/test_Q27.py::test_inv_3_source_and_structure_equal_expected PASSED [ 45%]
tests/test_Q27.py::test_inv_3_detector_cell_002_mutation_fails PASSED    [ 54%]
tests/test_Q27.py::test_inv_3_commit_whitelist PASSED                    [ 63%]
tests/test_Q27.py::test_inv_4_markdown_unconfirmed_subset_of_base PASSED [ 72%]
tests/test_Q27.py::test_inv_4_detector_removed_row_flags_unconfirmed_token PASSED [ 81%]
tests/test_Q27.py::test_inv_5_later_edits_and_aa_nb_wiring PASSED        [ 90%]
tests/test_Q27.py::test_inv_5_a_inv_3_red_on_later_from_base PASSED      [100%]

======================= 11 passed, 1 deselected in 3.65s =======================
```
Slow INV-6 (отдельный прогон, `-m slow`):
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 12 items / 11 deselected / 1 selected

tests/test_Q27.py::test_inv_6_slow_prefix_to_q06_executes_and_stream_equals_saved PASSED [100%]

====================== 1 passed, 11 deselected in 36.29s =======================
```
Смежные наборы: `tests/test_Q05.py` и `tests/test_Q06.py` (`-m "not slow"`, на HEAD): 55 passed, 5 deselected (лог `/tmp/claude-0/s/784499173140/scratchpad/q27_q05_q06_fast.log`).

