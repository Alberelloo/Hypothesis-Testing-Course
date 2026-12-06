# Тест-отчёт Q23

## Сводка
- Инвариантов в спеке: 5 (INV-1…INV-5) + Q-INV-B (белый список, указан в спеке как общий инвариант)
- Покрыто тестами: 5 из 5 INV-n; Q-INV-B — отдельным тестом (17 тестов в файле, 1 slow)
- Прошло / упало: 17 / 0 (быстрый набор 16 + slow INV-5, прогнан один раз)
- Вердикт тестера: ALL_PASS
- Объект: коммит `f176d5c` (REV, последний «Q23:» меняющий *.ipynb); BASE = `3ea96e2` (родитель). HEAD не использован.
- Проверки вне файла: `test_Q05.py` и `test_B06c.py` (не-slow): 42 passed, 4 deselected.

## По инвариантам

### INV-1: числа `cell-033` подтверждаются выводом `cell-032` по значению (кроме «2.5» — ALPHA_PRIMARY)
- Тесты: `tests/test_Q23.py::test_inv_1_rev_cell_033_numbers_confirmed_by_cell_032_output`, `tests/test_Q23.py::test_inv_1_rev_2_5_is_alpha_primary_source`, `tests/test_Q23.py::test_inv_1_detector_base_unconfirmed_contains_1_46_and_40`, `tests/test_Q23.py::test_inv_1_detector_mutated_1_66_in_memory_fails`
- Статус: PASS (все тесты блока зелёные; детекторы на BASE/мутациях падают как требуется)

#### `test_inv_1_rev_cell_033_numbers_confirmed_by_cell_032_output`
- Код теста:
```python
def test_inv_1_rev_cell_033_numbers_confirmed_by_cell_032_output():
    """INV-1 (Q-INV-C, крит. 2 и 4): каждое число cell-033 подтверждается выводом cell-032 по значению (id, pct),
    кроме «2.5» — источник ALPHA_PRIMARY (ожидаемое исключение спеки)."""
    nb = _nb(REV)
    unc = _unconfirmed_033(nb)
    print(f"\nREV={REV[:9]}: токены cell-033 = {_tokens(_src(_by_id(nb, CELL_TXT)))}; не подтверждены = {unc}")
    assert set(unc) <= {"2.5"}, f"не подтверждены выводом cell-032 (кроме 2.5): {sorted(set(unc) - {'2.5'})}"
```
- Лог:
```
tests/test_Q23.py::test_inv_1_rev_cell_033_numbers_confirmed_by_cell_032_output 
REV=f176d5c0b: токены cell-033 = ['1.46', '55', '82', '10', '34', '40', '2', '74', '81', '0.5', '2.5']; не подтверждены = ['2.5']
PASSED
```

#### `test_inv_1_rev_2_5_is_alpha_primary_source`
- Код теста:
```python
def test_inv_1_rev_2_5_is_alpha_primary_source():
    """INV-1 (источник исключения «2.5»): в REV ALPHA = 0.05 и ALPHA_PRIMARY = ALPHA / 2 = 0.025."""
    src_all = "\n".join(_src(c) for c in _nb(REV)["cells"] if c.get("cell_type") == "code")
    assert "ALPHA = 0.05" in src_all and "ALPHA_PRIMARY = ALPHA / 2" in src_all
```
- Лог:
```
tests/test_Q23.py::test_inv_1_rev_2_5_is_alpha_primary_source PASSED
```

#### `test_inv_1_detector_base_unconfirmed_contains_1_46_and_40`
- Код теста:
```python
def test_inv_1_detector_base_unconfirmed_contains_1_46_and_40():
    """INV-1 (детектор на BASE): в родителе «1.46» и «40» не подтверждены выводом cell-032."""
    unc = _unconfirmed_033(_nb(BASE))
    print(f"\nBASE={BASE[:9]}: не подтверждены = {unc}")
    assert "1.46" in unc and "40" in unc, unc
```
- Лог:
```
tests/test_Q23.py::test_inv_1_detector_base_unconfirmed_contains_1_46_and_40 
BASE=3ea96e27d: не подтверждены = ['1.46', '2.5', '40']
PASSED
```

#### `test_inv_1_detector_mutated_1_66_in_memory_fails`
- Код теста:
```python
def test_inv_1_detector_mutated_1_66_in_memory_fails():
    """INV-1 (детектор в памяти): «1.46» заменено на «1.66» в cell-033 REV — детектор обязан назвать «1.66»."""
    nb = _nb(REV)
    c = _by_id(nb, CELL_TXT)
    c["source"] = _src(c).replace("1.46", "1.66")
    unc = _unconfirmed_033(nb)
    print(f"\nмутация 1.46→1.66 в памяти: не подтверждены = {unc}")
    assert "1.66" in unc, unc
```
- Лог:
```
tests/test_Q23.py::test_inv_1_detector_mutated_1_66_in_memory_fails 
мутация 1.46→1.66 в памяти: не подтверждены = ['1.66', '2.5']
PASSED
```

### INV-2: stdout `cell-032` печатает минимум ширины (≈1.46, выборка ∈ [85%, 120%]) и долю GST при 2 MDE; минимум = аналитический 1.463 ±0.01
- Тесты: `tests/test_Q23.py::test_inv_2_rev_stream_cell_032_printed_minimum_and_gst_share`, `tests/test_Q23.py::test_inv_2_analytic_stationary_point_is_minimum`, `tests/test_Q23.py::test_inv_2_detector_mutated_1_66_in_stream_fails`, `tests/test_Q23.py::test_inv_2_detector_base_without_lines_fails`
- Статус: PASS (все тесты блока зелёные; детекторы на BASE/мутациях падают как требуется)

#### `test_inv_2_rev_stream_cell_032_printed_minimum_and_gst_share`
- Код теста:
```python
def test_inv_2_rev_stream_cell_032_printed_minimum_and_gst_share():
    """INV-2 (крит. 2 и 3): stdout cell-032 на REV содержит напечатанный минимум ширины (1.46 при 103%, ±0.01 от
    аналитического) и долю GST при 2 MDE."""
    nb = _nb(REV)
    out = _stdout(_by_id(nb, CELL_OBJ))
    print(f"\nREV stdout cell-032: {out!r}")
    u_star, ratio_star, grid_min = _analytic_min_ratio()
    print(f"аналитика: u* = {u_star:.4f}, ratio* = {ratio_star:.4f}, минимум по сетке u = {grid_min:.4f}")
    errs = _inv2_errors(nb)
    assert errs == [], errs
```
- Лог:
```
tests/test_Q23.py::test_inv_2_rev_stream_cell_032_printed_minimum_and_gst_share 
REV stdout cell-032: 'GST при MDE: мощность 0.824, средняя выборка 74.1% от Nmax\nmSPRT, τ = план: минимум ширины 1.46 обычного интервала при выборке 103% от Nmax\nGST при 2 MDE: средняя выборка 39.5% от Nmax\n'
аналитика: u* = 9.7529, ratio* = 1.4630, минимум по сетке u = 1.4630
PASSED
```

#### `test_inv_2_analytic_stationary_point_is_minimum`
- Код теста:
```python
def test_inv_2_analytic_stationary_point_is_minimum():
    """INV-2 (проверка пересчёта): стационарная точка u − ln(1+u) = 2 ln 40 даёт минимум отношения по сетке u."""
    u_star, ratio_star, grid_min = _analytic_min_ratio()
    print(f"\nu* = {u_star:.6f}, ratio* = {ratio_star:.6f}, min по сетке = {grid_min:.6f}")
    assert abs(u_star - math.log1p(u_star) - 2 * math.log(40)) < 1e-9
    assert ratio_star <= grid_min + 1e-9 and abs(ratio_star - 1.463) <= RATIO_TOL, (ratio_star, grid_min)
```
- Лог:
```
tests/test_Q23.py::test_inv_2_analytic_stationary_point_is_minimum 
u* = 9.752938, ratio* = 1.462998, min по сетке = 1.462998
PASSED
```

#### `test_inv_2_detector_mutated_1_66_in_stream_fails`
- Код теста:
```python
def test_inv_2_detector_mutated_1_66_in_stream_fails():
    """INV-2 (детектор в памяти): «1.46» → «1.66» в stdout cell-032 — проверка обязана упасть."""
    nb = _nb(REV)
    c = _by_id(nb, CELL_OBJ)
    idx = next(i for i, o in enumerate(c["outputs"]) if o.get("output_type") == "stream"
               and o.get("name", "stdout") == "stdout" and "минимум ширины" in _text(o.get("text")))
    c["outputs"][idx]["text"] = _text(c["outputs"][idx]["text"]).replace("ширины 1.46", "ширины 1.66")
    errs = _inv2_errors(nb)
    print(f"\nмутация 1.46→1.66 в stream в памяти: ошибки = {errs}")
    assert errs and any("1.66" in e for e in errs), errs
```
- Лог:
```
tests/test_Q23.py::test_inv_2_detector_mutated_1_66_in_stream_fails 
мутация 1.46→1.66 в stream в памяти: ошибки = ['напечатанный минимум 1.66 ≠ аналитический 1.4630 (±0.01)']
PASSED
```

#### `test_inv_2_detector_base_without_lines_fails`
- Код теста:
```python
def test_inv_2_detector_base_without_lines_fails():
    """INV-2 (детектор на BASE): в родителе строк минимума и GST при 2 MDE нет — проверка обязана упасть."""
    errs = _inv2_errors(_nb(BASE))
    print(f"\nBASE: ошибки = {errs}")
    assert errs, "на BASE проверка прошла, хотя строк нет"
```
- Лог:
```
tests/test_Q23.py::test_inv_2_detector_base_without_lines_fails 
BASE: ошибки = ["в stdout cell-032 нет строки «минимум ширины … при выборке …%»: 'GST при MDE: мощность 0.824, средняя выборка 74.1% от Nmax\\n'", "в stdout cell-032 нет строки «GST при 2 MDE: средняя выборка …%»: 'GST при MDE: мощность 0.824, средняя выборка 74.1% от Nmax\\n'"]
PASSED
```

### INV-3: `source` `cell-032` = BASE + вставка трёх строк; остальные ячейки = BASE; display_data и execute_result cell-032 = BASE
- Тесты: `tests/test_Q23.py::test_inv_3_rev_source_cell_032_equals_base_plus_insert`, `tests/test_Q23.py::test_inv_3_rev_other_cells_and_cell_032_display_execute_equal_base`, `tests/test_Q23.py::test_inv_3_detector_mutated_png_in_memory_fails`, `tests/test_Q23.py::test_inv_3_detector_base_source_fails`
- Статус: PASS (все тесты блока зелёные; детекторы на BASE/мутациях падают как требуется)

#### `test_inv_3_rev_source_cell_032_equals_base_plus_insert`
- Код теста:
```python
def test_inv_3_rev_source_cell_032_equals_base_plus_insert():
    """INV-3 (структурный, крит. 1): source cell-032 на REV = BASE с вставкой трёх строк из спеки после строки печати GST."""
    base_src = _src(_by_id(_nb(BASE), CELL_OBJ))
    assert base_src.count(ANCHOR) == 1, "якорь вставки не единственный в BASE"
    expected = base_src.replace(ANCHOR, ANCHOR + INSERT, 1)
    got = _src(_by_id(_nb(REV), CELL_OBJ))
    assert got == expected, "source cell-032 на REV отличается от BASE+вставка (diff ниже)\n" + \
        "\n".join(difflib.unified_diff(expected.splitlines(), got.splitlines(), "expected", "rev", lineterm=""))
```
- Лог:
```
tests/test_Q23.py::test_inv_3_rev_source_cell_032_equals_base_plus_insert PASSED
```

#### `test_inv_3_rev_other_cells_and_cell_032_display_execute_equal_base`
- Код теста:
```python
def test_inv_3_rev_other_cells_and_cell_032_display_execute_equal_base():
    """INV-3 (структурный, крит. 1 и 5; Q-INV-D): на REV все ячейки кроме cell-032 равны BASE как json; в cell-032
    display_data и execute_result равны BASE, execution_count прежний, состав типов outputs прежний."""
    errs = _inv3_errors(_nb(BASE), _nb(REV))
    print(f"\nINV-3 на REV, ошибки: {errs}")
    assert errs == [], errs
```
- Лог:
```
tests/test_Q23.py::test_inv_3_rev_other_cells_and_cell_032_display_execute_equal_base 
INV-3 на REV, ошибки: []
PASSED
```

#### `test_inv_3_detector_mutated_png_in_memory_fails`
- Код теста:
```python
def test_inv_3_detector_mutated_png_in_memory_fails():
    """INV-3 (детектор в памяти): PNG-строка display_data cell-032 в копии REV изменена — проверка обязана упасть."""
    rev = copy.deepcopy(_nb(REV))
    c = _by_id(rev, CELL_OBJ)
    dd = next(o for o in c["outputs"] if o.get("output_type") == "display_data")
    dd["data"]["image/png"] = "AAAA" + dd["data"]["image/png"][4:]
    errs = _inv3_errors(_nb(BASE), rev)
    print(f"\nмутация PNG в памяти: ошибки = {errs}")
    assert any(CELL_OBJ in e and "display_data" in e for e in errs), errs
```
- Лог:
```
tests/test_Q23.py::test_inv_3_detector_mutated_png_in_memory_fails 
мутация PNG в памяти: ошибки = ['cell-032: display_data ≠ BASE']
PASSED
```

#### `test_inv_3_detector_base_source_fails`
- Код теста:
```python
def test_inv_3_detector_base_source_fails():
    """INV-3 (детектор на BASE): на родителе source cell-032 не равен BASE+вставка."""
    base_src = _src(_by_id(_nb(BASE), CELL_OBJ))
    assert base_src != base_src.replace(ANCHOR, ANCHOR + INSERT, 1)
```
- Лог:
```
tests/test_Q23.py::test_inv_3_detector_base_source_fails PASSED
```

### INV-4: `tests/test_Q05.py` `LATER_EDITS` содержит `cell-032: Q23`; A-INV-3 на HEAD зелёный; при `Q05_LATER_FROM=BASE` красный и называет cell-032
- Тесты: `tests/test_Q23.py::test_inv_4_later_edits_maps_cell_032_to_q23_and_cell_033_absent`, `tests/test_Q23.py::test_inv_4_a_inv_3_green_on_head`, `tests/test_Q23.py::test_inv_4_a_inv_3_red_naming_cell_032_when_later_from_base`
- Статус: PASS (все тесты блока зелёные; детекторы на BASE/мутациях падают как требуется)

#### `test_inv_4_later_edits_maps_cell_032_to_q23_and_cell_033_absent`
- Код теста:
```python
def test_inv_4_later_edits_maps_cell_032_to_q23_and_cell_033_absent():
    """INV-4 (структурный, крит. 7): test_Q05.LATER_EDITS содержит cell-032 → 'Q23'; cell-033 не менялась — записи нет."""
    mod = _load_q05()
    print(f"\nLATER_EDITS = {mod.LATER_EDITS}")
    assert mod.LATER_EDITS.get("cell-032") == "Q23"
    assert "cell-033" not in mod.LATER_EDITS
```
- Лог:
```
tests/test_Q23.py::test_inv_4_later_edits_maps_cell_032_to_q23_and_cell_033_absent 
LATER_EDITS = {'cell-087': 'Q21', 'cell-082': 'Q22', 'cell-084': 'Q22', 'cell-032': 'Q23'}
PASSED
```

#### `test_inv_4_a_inv_3_green_on_head`
- Код теста:
```python
def test_inv_4_a_inv_3_green_on_head():
    """INV-4 (крит. 7): A-INV-3 test_Q05 на HEAD (Q05_LATER_FROM по умолчанию) зелёный."""
    r = _run_q05_a_inv_3()
    print("\n" + r.stdout[-1500:] + r.stderr[-500:])
    assert r.returncode == 0, "A-INV-3 на HEAD красный"
```
- Лог:
```
tests/test_Q23.py::test_inv_4_a_inv_3_green_on_head 
.                                                                        [100%]
1 passed in 0.92s
PASSED
```

#### `test_inv_4_a_inv_3_red_naming_cell_032_when_later_from_base`
- Код теста:
```python
def test_inv_4_a_inv_3_red_naming_cell_032_when_later_from_base():
    """INV-4 (детектор): при Q05_LATER_FROM=BASE запись Q23 не применяется — A-INV-3 красный и называет cell-032."""
    r = _run_q05_a_inv_3({"Q05_LATER_FROM": BASE})
    out = r.stdout + r.stderr
    print("\n" + out[-1500:])
    assert r.returncode != 0, "при Q05_LATER_FROM=BASE A-INV-3 зелёный — детектор не работает"
    assert "cell-032" in out, "красный A-INV-3 не назвал cell-032"
```
- Лог:
```
tests/test_Q23.py::test_inv_4_a_inv_3_red_naming_cell_032_when_later_from_base 
F                                                                        [100%]
=================================== FAILURES ===================================
______ test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source _______
    def test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source():
        """A-INV-3: П4 на A_BASE и REV различается только выводом q06-p4-aa-mcse и source cell-041."""
        errs = nb_boundary_violations(_nb(A_BASE), _nb(REV), later=_later_cells(REV))
        print(f"\nA_BASE={A_BASE[:9]} REV={REV[:9]}; нарушения границ: {errs}")
>       assert not errs, "\n".join(errs)
E       AssertionError: cell-032: различаются ['outputs', 'source']
E         cell-032: source code-ячейки изменён
E       assert not ["cell-032: различаются ['outputs', 'source']", 'cell-032: source code-ячейки изменён']
tests/test_Q05.py:523: AssertionError
----------------------------- Captured stdout call -----------------------------
A_BASE=b8f88561f REV=f176d5c0b; нарушения границ: ["cell-032: различаются ['outputs', 'source']", 'cell-032: source code-ячейки изменён']
=========================== short test summary info ============================
FAILED tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source
1 failed in 0.87s
PASSED
```

### INV-5 (slow): префикс П4 до `cell-032` исполняется в `.venv-tests` без ошибок; stdout `cell-032` прогона равен сохранённому
- Тесты: `tests/test_Q23.py::test_inv_5_slow_prefix_to_cell_032_executes_and_stream_equals_saved`
- Статус: PASS (все тесты блока зелёные; детекторы на BASE/мутациях падают как требуется)

#### `test_inv_5_slow_prefix_to_cell_032_executes_and_stream_equals_saved`
- Код теста:
```python
def test_inv_5_slow_prefix_to_cell_032_executes_and_stream_equals_saved(tmp_path):
    """INV-5 (slow, исполняемость): префикс П4 до cell-032 включительно исполняется nbclient ядром из .venv-tests
    без ошибок; stdout cell-032 прогона равен сохранённому на REV (пути ipykernel нормализованы)."""
    assert ".venv-tests" in sys.executable, f"тест должен идти из .venv-tests: {sys.executable}"
    saved_nb = _nb(REV)
    idx = next(i for i, c in enumerate(saved_nb["cells"]) if c.get("id") == CELL_OBJ)
    prefix = copy.deepcopy(saved_nb)
    prefix["cells"] = prefix["cells"][: idx + 1]

    work = tmp_path / "p4"
    shutil.copytree(ROOT / P4_DIR, work, ignore=shutil.ignore_patterns("*.ipynb"))
    netdir = tmp_path / "netblock"
    netdir.mkdir()
    (netdir / "sitecustomize.py").write_text(NET_BLOCK_SRC, encoding="utf-8")
    path = os.path.dirname(sys.executable) + os.pathsep + os.environ.get("PATH", "")

    # backend=None: MPLBACKEND не задан (как B06c/Q22)
    import nbformat
    prefix = nbformat.reads(json.dumps(prefix, ensure_ascii=False), as_version=4)
    run = execute_notebook(prefix, cwd=work, backend=None, cell_timeout=900, total_timeout=2400,
                           extra_env={"PYTHONPATH": str(netdir), "PATH": path})
    errs = [c.get("id") for c in run.cells if c.get("cell_type") == "code"
            for o in c.get("outputs", []) if o.get("output_type") == "error"]
    got = _norm(_stdout(_by_id(run, CELL_OBJ)))
    saved = _norm(_stdout(_by_id(saved_nb, CELL_OBJ)))
    print(f"\nпрефикс: {len(prefix['cells'])} ячеек; ячейки с ошибками: {errs}\n"
          f"stdout прогона: {got!r}\nstdout сохранённый: {saved!r}")
    assert not errs, f"ячейки с ошибками: {errs}"
    assert got == saved, "stream cell-032 прогона ≠ сохранённому"
```
- Лог:
```
tests/test_Q23.py::test_inv_5_slow_prefix_to_cell_032_executes_and_stream_equals_saved [IPKernelApp] WARNING | Kernel is running over TCP without encryption. All communication (including code and outputs) is sent in plain text and is susceptible to eavesdropping. Use IPC transport or launch with kernel manager-provisioned CurveZMQ keys to enable transport encryption.
префикс: 33 ячеек; ячейки с ошибками: []
stdout прогона: 'GST при MDE: мощность 0.824, средняя выборка 74.1% от Nmax\nmSPRT, τ = план: минимум ширины 1.46 обычного интервала при выборке 103% от Nmax\nGST при 2 MDE: средняя выборка 39.5% от Nmax\n'
stdout сохранённый: 'GST при MDE: мощность 0.824, средняя выборка 74.1% от Nmax\nmSPRT, τ = план: минимум ширины 1.46 обычного интервала при выборке 103% от Nmax\nGST при 2 MDE: средняя выборка 39.5% от Nmax\n'
PASSED
```

### Q-INV-B (белый список, не slow; не отдельный INV-n спеки, но указан в спеке): каждый коммит «Q23:» меняет только файлы белого списка
- Тесты: `tests/test_Q23.py::test_q_inv_b_q23_commits_touch_only_whitelisted_files`
- Статус: PASS (все тесты блока зелёные; детекторы на BASE/мутациях падают как требуется)

#### `test_q_inv_b_q23_commits_touch_only_whitelisted_files`
- Код теста:
```python
def test_q_inv_b_q23_commits_touch_only_whitelisted_files():
    """Q-INV-B (белый список спеки): каждый коммит «Q23:» меняет только файлы белого списка."""
    errs = []
    n = 0
    for ln in _git("log", "--format=%H%x09%s").splitlines():
        h, s = ln.split("\t", 1)
        if not s.startswith("Q23:"):
            continue
        n += 1
        for f in [x for x in _git("show", "--name-only", "--format=", h).splitlines() if x]:
            if f not in WHITELIST and not WHITELIST_RE.match(f):
                errs.append(f"{h[:9]}: {f}")
    print(f"\nкоммиты Q23: {n}; вне белого списка: {errs}")
    assert n >= 1
    assert errs == [], errs
```
- Лог:
```
tests/test_Q23.py::test_q_inv_b_q23_commits_touch_only_whitelisted_files 
коммиты Q23: 1; вне белого списка: []
PASSED
```

## Непокрытые инварианты и ограничения
- Критерий приёмки 6 спеки (выводы всех прочих code-ячеек при полном перевыполнении совпали с сохранёнными) тестом Q23 не проверяется: INV-5 покрывает только префикс до `cell-032`. Полный прогон сделан кодером, см. `reports/coder-Q23.md` (57 ячеек совпали, расхождение только в stdout `cell-032`). Для полного сравнения нужен отдельный slow-тест на весь ноутбук.
- `gst_share_2` (39.5%) — симуляция `gst_power` (400 000 путей). Тест проверяет только печатное значение и округление в тексте; MCSE не печатается и не проверяется. Спека требует записать это кандидатом в `docs/PROGRESS.md` (сделано кодером), а не расширять Q23.
- Округление «40%»: напечатано 39.5, `numcheck` принимает «40» на границе допуска (|39.5 − 40| = 0.5 ≤ 0.5). Это допуск `numcheck` по спеке, но подтверждение держится на границе; тест фиксирует это как есть.
- `tests/README.md` входит в «Входит» спеки, но в нём нет упоминания Q23; ни один инвариант спеки этого не требует, тест не добавлен. Отмечено для форумана.
- Q-INV-A (часы и паспорта не меняются) в спеке Q23 не перечислен; тестом Q23 не проверяется. Косвенно: белый список (Q-INV-B) не допускает изменения файлов вне П4 и учётных документов.

## Полный лог прогона

### Быстрый набор: `pytest tests/test_Q23.py -v -s -m "not slow"`
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 17 items / 1 deselected / 16 selected

tests/test_Q23.py::test_inv_1_rev_cell_033_numbers_confirmed_by_cell_032_output 
REV=f176d5c0b: токены cell-033 = ['1.46', '55', '82', '10', '34', '40', '2', '74', '81', '0.5', '2.5']; не подтверждены = ['2.5']
PASSED
tests/test_Q23.py::test_inv_1_rev_2_5_is_alpha_primary_source PASSED
tests/test_Q23.py::test_inv_1_detector_base_unconfirmed_contains_1_46_and_40 
BASE=3ea96e27d: не подтверждены = ['1.46', '2.5', '40']
PASSED
tests/test_Q23.py::test_inv_1_detector_mutated_1_66_in_memory_fails 
мутация 1.46→1.66 в памяти: не подтверждены = ['1.66', '2.5']
PASSED
tests/test_Q23.py::test_inv_2_rev_stream_cell_032_printed_minimum_and_gst_share 
REV stdout cell-032: 'GST при MDE: мощность 0.824, средняя выборка 74.1% от Nmax\nmSPRT, τ = план: минимум ширины 1.46 обычного интервала при выборке 103% от Nmax\nGST при 2 MDE: средняя выборка 39.5% от Nmax\n'
аналитика: u* = 9.7529, ratio* = 1.4630, минимум по сетке u = 1.4630
PASSED
tests/test_Q23.py::test_inv_2_analytic_stationary_point_is_minimum 
u* = 9.752938, ratio* = 1.462998, min по сетке = 1.462998
PASSED
tests/test_Q23.py::test_inv_2_detector_mutated_1_66_in_stream_fails 
мутация 1.46→1.66 в stream в памяти: ошибки = ['напечатанный минимум 1.66 ≠ аналитический 1.4630 (±0.01)']
PASSED
tests/test_Q23.py::test_inv_2_detector_base_without_lines_fails 
BASE: ошибки = ["в stdout cell-032 нет строки «минимум ширины … при выборке …%»: 'GST при MDE: мощность 0.824, средняя выборка 74.1% от Nmax\\n'", "в stdout cell-032 нет строки «GST при 2 MDE: средняя выборка …%»: 'GST при MDE: мощность 0.824, средняя выборка 74.1% от Nmax\\n'"]
PASSED
tests/test_Q23.py::test_inv_3_rev_source_cell_032_equals_base_plus_insert PASSED
tests/test_Q23.py::test_inv_3_rev_other_cells_and_cell_032_display_execute_equal_base 
INV-3 на REV, ошибки: []
PASSED
tests/test_Q23.py::test_inv_3_detector_mutated_png_in_memory_fails 
мутация PNG в памяти: ошибки = ['cell-032: display_data ≠ BASE']
PASSED
tests/test_Q23.py::test_inv_3_detector_base_source_fails PASSED
tests/test_Q23.py::test_inv_4_later_edits_maps_cell_032_to_q23_and_cell_033_absent 
LATER_EDITS = {'cell-087': 'Q21', 'cell-082': 'Q22', 'cell-084': 'Q22', 'cell-032': 'Q23'}
PASSED
tests/test_Q23.py::test_inv_4_a_inv_3_green_on_head 
.                                                                        [100%]
1 passed in 0.92s

PASSED
tests/test_Q23.py::test_inv_4_a_inv_3_red_naming_cell_032_when_later_from_base 
F                                                                        [100%]
=================================== FAILURES ===================================
______ test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source _______

    def test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source():
        """A-INV-3: П4 на A_BASE и REV различается только выводом q06-p4-aa-mcse и source cell-041."""
        errs = nb_boundary_violations(_nb(A_BASE), _nb(REV), later=_later_cells(REV))
        print(f"\nA_BASE={A_BASE[:9]} REV={REV[:9]}; нарушения границ: {errs}")
>       assert not errs, "\n".join(errs)
E       AssertionError: cell-032: различаются ['outputs', 'source']
E         cell-032: source code-ячейки изменён
E       assert not ["cell-032: различаются ['outputs', 'source']", 'cell-032: source code-ячейки изменён']

tests/test_Q05.py:523: AssertionError
----------------------------- Captured stdout call -----------------------------

A_BASE=b8f88561f REV=f176d5c0b; нарушения границ: ["cell-032: различаются ['outputs', 'source']", 'cell-032: source code-ячейки изменён']
=========================== short test summary info ============================
FAILED tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source
1 failed in 0.87s

PASSED
tests/test_Q23.py::test_q_inv_b_q23_commits_touch_only_whitelisted_files 
коммиты Q23: 1; вне белого списка: []
PASSED

======================= 16 passed, 1 deselected in 7.12s =======================
```

### Slow INV-5 (один прогон, `< /dev/null`, `timeout 1200`, 44 с): `pytest tests/test_Q23.py::test_inv_5_... -v -s`
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q23.py::test_inv_5_slow_prefix_to_cell_032_executes_and_stream_equals_saved [IPKernelApp] WARNING | Kernel is running over TCP without encryption. All communication (including code and outputs) is sent in plain text and is susceptible to eavesdropping. Use IPC transport or launch with kernel manager-provisioned CurveZMQ keys to enable transport encryption.

префикс: 33 ячеек; ячейки с ошибками: []
stdout прогона: 'GST при MDE: мощность 0.824, средняя выборка 74.1% от Nmax\nmSPRT, τ = план: минимум ширины 1.46 обычного интервала при выборке 103% от Nmax\nGST при 2 MDE: средняя выборка 39.5% от Nmax\n'
stdout сохранённый: 'GST при MDE: мощность 0.824, средняя выборка 74.1% от Nmax\nmSPRT, τ = план: минимум ширины 1.46 обычного интервала при выборке 103% от Nmax\nGST при 2 MDE: средняя выборка 39.5% от Nmax\n'
PASSED

============================== 1 passed in 43.32s ==============================
```

### Смежные наборы: `pytest tests/test_Q05.py tests/test_B06c.py -q -m "not slow"`
```
..........................................                               [100%]
42 passed, 4 deselected in 16.72s
```

---

## Круг 2 (решение формана: два знака в `cell-032`, «39%» в `cell-033`)

Объект круга 2: REV = `bd6ab88` (последний «Q23:», меняющий *.ipynb; `_find_rev`), BASE = `3ea96e2` (родитель `f176d5c`).
Вердикт тестера: ALL_PASS (решение PASS/FAIL — за ревьюером).

### Сводка круга 2
- Инварианты INV-1…INV-5 и Q-INV-B: покрыты; изменены тесты INV-2, INV-3 (`cell-033`), INV-4, INV-5 (slow).
- Быстрый набор `tests/test_Q23.py` + `tests/test_Q05.py` + `tests/test_B06c.py` (`-m "not slow"`): 60 passed, 5 deselected.
- Slow (один раз каждый): `test_B06c.py::test_inv_1_head_executes_without_errors_and_outputs_match_head` — PASSED (полный
  прогон П4, 58 code-ячеек, расхождений 0, картинок 8/8); `test_Q23.py::test_inv_5_slow_prefix_…` — PASSED.
- Запуски: `timeout`, `< /dev/null`, `-p no:cacheprovider`; логи slow — в scratchpad (`q23-b06c-slow.log`, `q23-inv5-slow.log`), текст ниже.

### Что изменено в тестах (по решению формана)
- **INV-2.** Регулярка печати доли GST — два знака:
  `RE_GST2 = re.compile(r"GST при 2 MDE: средняя выборка (\d+\.\d{2})% от Nmax")`. Ожидание спеки «.1%» заменено решением формана.
- **INV-3.** `cell-033` больше не сравнивается с BASE как json. Допускается ровно одна замена
  `«против 40% при эффекте 2 MDE»` → `«против 39% при эффекте 2 MDE»` в `source`, прочие ключи равны BASE. Детектор на BASE:
  `test_inv_3_detector_base_cell_033_differs_from_expected_39`. Прочие ячейки — как прежде; `INSERT` в `cell-032` с `{gst_share_2:.2%}`.
- **INV-4.** `test_inv_4_later_edits_maps_cell_032_and_cell_033_to_q23`: `LATER_EDITS["cell-032"] == "Q23"` и `LATER_EDITS["cell-033"] == "Q23"`.
- **INV-5 (slow).** Служебная ячейка `print(repr(gst_share_2))` добавлена в копию префикса только в памяти (после `cell-032`);
  проверяется `round(100·gst_share_2) == N` из «против N% при эффекте 2 MDE» в `cell-033` REV, детектор «39» → «40» в памяти.
  Быстрая часть: `test_inv_5_fast_share_text_matches_saved_stream_and_detector_39_to_40` (без запуска П4, по сохранённому stream `39.45`).

Код ключевых тестов (круг 2):
```python
def _share_errors(gst2_fraction, text033):
    """Круг 2 (решение формана): round(100·gst_share_2) обязан равняться целому «против N%» в cell-033.
    Двойное округление (39.45 → 39.5 → 40) даёт «40» при значении 0.39454 → ошибка."""
    m = RE_TXT_GST2.search(text033)
    if not m:
        return ["в cell-033 нет «против N% при эффекте 2 MDE»"]
    k, r = int(m.group(1)), round(100 * gst2_fraction)
    return [] if r == k else [f"round(100·gst_share_2) = {r} ≠ {k} в тексте cell-033 (двойное округление?)"]


@pytest.mark.slow
def test_inv_5_slow_prefix_to_cell_032_executes_and_stream_equals_saved(tmp_path):
    # ... (префикс П4 до cell-032 + служебная ячейка PROBE_SRC = "print(repr(gst_share_2))\n" в памяти)
    assert got == saved, "stream cell-032 прогона ≠ сохранённому"
    assert probe_out, "служебная ячейка не вывела gst_share_2"
    frac = float(probe_out)
    txt = _src(_by_id(saved_nb, CELL_TXT))
    assert _share_errors(frac, txt) == [], _share_errors(frac, txt)
    errs_mut = _share_errors(frac, txt.replace(NEW_033, "против 40% при эффекте 2 MDE"))
    assert errs_mut, "детектор двойного округления не сработал на «40» в прогоне"
```
Полный файл: `tests/test_Q23.py` (коммит круга 2).

### Лог: быстрый набор (`-m "not slow"`)
```
$ .venv-tests/bin/pytest tests/test_Q23.py tests/test_Q05.py tests/test_B06c.py -v -m "not slow" -p no:cacheprovider < /dev/null
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
collected 65 items / 5 deselected / 60 selected

tests/test_Q23.py::test_inv_1_rev_cell_033_numbers_confirmed_by_cell_032_output PASSED
tests/test_Q23.py::test_inv_1_rev_2_5_is_alpha_primary_source PASSED
tests/test_Q23.py::test_inv_1_detector_base_unconfirmed_contains_1_46_and_40 PASSED
tests/test_Q23.py::test_inv_1_detector_mutated_1_66_in_memory_fails PASSED
tests/test_Q23.py::test_inv_2_rev_stream_cell_032_printed_minimum_and_gst_share PASSED
tests/test_Q23.py::test_inv_2_analytic_stationary_point_is_minimum PASSED
tests/test_Q23.py::test_inv_2_detector_mutated_1_66_in_stream_fails PASSED
tests/test_Q23.py::test_inv_2_detector_base_without_lines_fails PASSED
tests/test_Q23.py::test_inv_3_rev_source_cell_032_equals_base_plus_insert PASSED
tests/test_Q23.py::test_inv_3_rev_other_cells_and_cell_032_display_execute_equal_base PASSED
tests/test_Q23.py::test_inv_3_detector_mutated_png_in_memory_fails PASSED
tests/test_Q23.py::test_inv_3_detector_base_source_fails PASSED
tests/test_Q23.py::test_inv_3_detector_base_cell_033_differs_from_expected_39 PASSED
tests/test_Q23.py::test_inv_4_later_edits_maps_cell_032_and_cell_033_to_q23 PASSED
tests/test_Q23.py::test_inv_4_a_inv_3_green_on_head PASSED
tests/test_Q23.py::test_inv_4_a_inv_3_red_naming_cell_032_when_later_from_base PASSED
tests/test_Q23.py::test_q_inv_b_q23_commits_touch_only_whitelisted_files PASSED
tests/test_Q23.py::test_inv_5_fast_share_text_matches_saved_stream_and_detector_39_to_40 PASSED
tests/test_Q05.py::test_inv_1_requirements_are_exact_pins PASSED
tests/test_Q05.py::test_inv_1_detector_ge_and_editable_fail_in_memory PASSED
tests/test_Q05.py::test_a_inv_1_requirements_are_c2_against_a_base PASSED
tests/test_Q05.py::test_a_inv_1_detector_numpy_2_4_6_fails_in_memory PASSED
tests/test_Q05.py::test_inv_3_readme_describes_venv_from_file PASSED
tests/test_Q05.py::test_inv_3_detector_old_readme_fails PASSED
tests/test_Q05.py::test_inv_4_required_names_and_constraints PASSED
tests/test_Q05.py::test_inv_4_corpus_imports_are_in_requirements PASSED
tests/test_Q05.py::test_inv_4_detector_removed_xxhash_fails PASSED
tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source PASSED
tests/test_Q05.py::test_a_inv_3_detector_mutated_cell_039_and_cell_008_fail_in_memory PASSED
tests/test_Q05.py::test_a_inv_4_aa_cell_structure_except_gap_branch PASSED
tests/test_Q05.py::test_a_inv_4_exact_gap_on_rev_all_16_gaps_reachable PASSED
tests/test_Q05.py::test_a_inv_4_detector_d1_swapped_gaps_flagged PASSED
tests/test_Q05.py::test_a_inv_4_detector_d2_each_gap_pm_0_1_flagged_iff_unreachable PASSED
tests/test_Q05.py::test_a_inv_4_cell_041_text_and_stream_values_on_rev PASSED
tests/test_Q05.py::test_a_inv_4_detector_cell_041_from_a_base_flagged PASSED
tests/test_Q05.py::test_a_inv_4_detector_old_stream_passes_exact_check_documented PASSED
tests/test_Q05.py::test_a_inv_5_no_stale_numbers_in_p4_text PASSED
tests/test_Q05.py::test_a_inv_5_no_new_unconfirmed_numbers_per_cell PASSED
tests/test_Q05.py::test_a_inv_5_detector_old_cell_041_in_rev_is_flagged_or_covered_by_a_inv_4 PASSED
tests/test_Q05.py::test_a_inv_6_claude_section_8 PASSED
tests/test_Q05.py::test_a_inv_6_detector_claude_section_8_on_a_base_fails PASSED
tests/test_Q05.py::test_a_inv_6_readme_environment_section PASSED
tests/test_Q05.py::test_a_inv_6_adr_0028_describes_revision_a PASSED
tests/test_Q05.py::test_a_inv_6_progress_has_q05_revision_a_line PASSED
tests/test_Q05.py::test_a_inv_7_commit_boundaries_of_q05 PASSED
tests/test_Q05.py::test_a_inv_7_detector_flags_foreign_paths_and_passes_allowed PASSED
tests/test_B06c.py::test_inv_1_static_replay_gst_has_copy_and_keeps_share_line PASSED
tests/test_B06c.py::test_inv_2_cohort_row_uses_significant_mask_in_solution PASSED
tests/test_B06c.py::test_inv_2_cohort_effect_in_output_above_1_366 PASSED
tests/test_B06c.py::test_inv_2_markdown_cohort_text_is_honest_and_matches_output PASSED
tests/test_B06c.py::test_inv_3_real_commit_no_stale_numbers_head_vs_parent PASSED
tests/test_B06c.py::test_inv_3_fails_on_parent_state_after_rerun PASSED
tests/test_B06c.py::test_inv_3_detector_catches_stale_number_on_synthetic_violation PASSED
tests/test_B06c.py::test_inv_4_b04_p4_checks_pass_on_head PASSED
tests/test_B06c.py::test_inv_4_signed_numbers_of_cell_087_are_in_cell_086_output PASSED
tests/test_B06c.py::test_inv_5_commit_touches_only_allowed_files PASSED
tests/test_B06c.py::test_inv_5_cell_count_and_order_equal_parent PASSED
tests/test_B06c.py::test_inv_5_code_sources_equal_parent_except_054_and_076 PASSED
tests/test_B06c.py::test_inv_5_changed_markdown_differs_only_in_numbers_and_cohort_bullet PASSED
tests/test_B06c.py::test_inv_5_build_site_exit_zero PASSED

====================== 60 passed, 5 deselected in 17.51s =======================
```

### Лог: slow, полный прогон П4 (`test_B06c` INV-1, один раз)
```
$ timeout 560 .venv-tests/bin/pytest "tests/test_B06c.py::test_inv_1_head_executes_without_errors_and_outputs_match_head" -v -s -p no:cacheprovider < /dev/null
collected 1 item

tests/test_B06c.py::test_inv_1_head_executes_without_errors_and_outputs_match_head [IPKernelApp] WARNING | Kernel is running over TCP without encryption. ...

code-ячеек: 58; расхождений: 0; картинок HEAD/прогон: 8/8
PASSED

========================= 1 passed in 65.93s (0:01:05) =========================
rc=0
```

### Лог: slow, префикс П4 до `cell-032` + проверка округления (`test_Q23` INV-5, один раз)
```
$ timeout 560 .venv-tests/bin/pytest tests/test_Q23.py -m slow -v -s -p no:cacheprovider < /dev/null
collected 19 items / 18 deselected / 1 selected

tests/test_Q23.py::test_inv_5_slow_prefix_to_cell_032_executes_and_stream_equals_saved PASSED

префикс: 34 ячеек; ячейки с ошибками: []
stdout прогона: 'GST при MDE: мощность 0.824, средняя выборка 74.1% от Nmax\nmSPRT, τ = план: минимум ширины 1.46 обычного интервала при выборке 103% от Nmax\nGST при 2 MDE: средняя выборка 39.45% от Nmax\n'
stdout сохранённый: 'GST при MDE: мощность 0.824, средняя выборка 74.1% от Nmax\nmSPRT, τ = план: минимум ширины 1.46 обычного интервала при выборке 103% от Nmax\nGST при 2 MDE: средняя выборка 39.45% от Nmax\n'
gst_share_2 (repr, прогон) = 0.39454482142857145
round(100·gst_share_2) = 39; текст cell-033: против 39% при эффекте 2 MDE
мутация 39→40 в памяти: ошибки = ['round(100·gst_share_2) = 39 ≠ 40 в тексте cell-033 (двойное округление?)']

====================== 1 passed, 18 deselected in 31.80s =======================
rc=0
```

### Что закрывает этот круг по ревью круга 1
- Крит. 2 / п. 3 («40%» → «39%»): `test_inv_3_rev_other_cells_…` проверяет точную замену в `cell-033`; INV-5 slow ловит двойное округление (детектор «39→40» срабатывает).
- Крит. 6 (полный перевыполнение, выводы прочих code-ячеек совпали): закрыт slow-логом выше (58 code-ячеек, расхождений 0; сравнение stream/text/plain и число картинок, байты PNG не сравниваются — как в B06c).
- `tests/README.md`: строка про `test_Q23.py` добавлена.

### Расхождение спеки и теста (зафиксировано)
- Спека («Требуемый результат» п. 1 и INV-2) задаёт `{gst_share_2:.1%}` и регулярку с одним знаком. Решение формана заменило это на `.2%`.
  Тест следует решению формана; сама спека не правилась (не роль тестера) — нужна ревизия спеки архитектором или отметка решения в `specs/Q23.md` (уже есть раздел «Решение формана»).

## Непокрытые инварианты (круг 2)
- Нет. Q-INV-B проверяется не-slow тестом; INV-5 — slow (выполнено один раз).
- Ограничение: slow-сравнение B06c не сверяет байты PNG (по дизайну B06c); PNG cell-032 в BASE/REV проверяется INV-3 структурно (`display_data` равен BASE).
