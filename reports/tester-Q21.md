# Тест-отчёт Q21

## Сводка
- Инвариантов в спеке: 5 (INV-1…INV-5, `specs/Q21.md`)
- Покрыто тестами: 5 из 5 (10 тестов в `tests/test_Q21.py`: проверочные и детекторные тесты на INV-1…INV-4, INV-4 — три теста, INV-5 — один)
- Прошло / упало (`tests/test_Q21.py`, HEAD `3216aaf`, REV `3dff9c1`): 9 / 1
- Вердикт тестера: SOME_FAIL

Причина падения — INV-4, часть «A-INV-3 на HEAD зелёный»: `tests/test_Q05.py` на текущем HEAD краснеет с
`cell-087: различаются ['source']`. Подробности и факты — в разделе INV-4 ниже. Тесты `test_Q21.py` не менялись
из-за этого падения: тест фиксирует состояние, код курса не правился.

Окружение и ревизии (все значения — из прогона, не из памяти):
- REV = `3dff9c1` (последний коммит «Q21:», меняющий *.ipynb; `Q21_REV` не задан).
- BASE = `21ece5a` (родитель `3dff9c1`).
- HEAD на момент прогона = `3216aaf` («Q28: тесты и отчёт тестера»); `3dff9c1` — его предок. Тесты на HEAD читают
  только git-объекты (`git show`), рабочее дерево не используют; `tests/test_Q05.py` тоже читает через `git show`.
- В рабочем дереве есть незакоммиченная правка `practice.ipynb` П4 (`git status`: ` M`). Она не принадлежит этой
  задаче, тесты её не читают; в отчёте не учитывалась.
- Python: `.venv-tests/bin/python3.12`, pytest из `.venv-tests`.

## По инвариантам

### INV-1: Крит. 1–2: cell-087 на REV = BASE с одной заменой; «вдвое» нет, «меньше половины MDE» есть
- Тест: `tests/test_Q21.py::test_inv_1_cell_087_single_replacement`
- Статус: PASS
- Код теста:
```python
def test_inv_1_cell_087_single_replacement():
    """INV-1 (крит. 1–2): cell-087 на REV = cell-087 на BASE с одной заменой OLD → NEW; «вдвое» нет, NEW есть."""
    base_src, rev_src = _src(_nb(BASE), CELL), _src(_nb(REV), CELL)
    assert base_src.count(OLD) == 1, f"OLD в BASE встречается {base_src.count(OLD)} раз"
    assert rev_src == base_src.replace(OLD, NEW), "cell-087 на REV отличается от BASE не единственной заменой"
    assert "вдвое" not in rev_src
    assert rev_src.count(NEW) == 1
    assert _inv1_pred(rev_src)
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q21.py::test_inv_1_cell_087_single_replacement PASSED         [100%]

============================== 1 passed in 0.15s ===============================
```

- Тест: `tests/test_Q21.py::test_inv_1_detector_base_fails_in_memory`
- Статус: PASS
- Код теста:
```python
def test_inv_1_detector_base_fails_in_memory():
    """INV-1, детектор: предикат «нет вдвое и есть NEW» на BASE (с «вдвое») ложен."""
    base_src = _src(_nb(BASE), CELL)
    assert "вдвое" in base_src, "на BASE ожидалось «вдвое» в cell-087"
    assert not _inv1_pred(base_src)
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q21.py::test_inv_1_detector_base_fails_in_memory PASSED       [100%]

============================== 1 passed in 0.13s ===============================
```


### INV-2: Крит. 3: 2·L < MDE и 2·0.2 < MDE (п.п.), якорь «+0.2» и num_explained на REV
- Тест: `tests/test_Q21.py::test_inv_2_late_effect_and_anchor_below_half_mde`
- Статус: PASS
- Код теста:
```python
def test_inv_2_late_effect_and_anchor_below_half_mde():
    """INV-2 (крит. 3): 2·(поздняя оценка cell-072) < MDE cell-030 и 2·0.2 < MDE (в п.п.) на REV;
    якорь «+0.2» сохранён, num_explained.errors("П4") на cells REV пуст."""
    nb = _nb(REV)
    L, M, A = _inv2_values(nb)
    print(f"\nL={L} п.п., MDE={M} п.п., A={A} п.п.; 2L={2 * L}, 2A={2 * A}")
    assert _inv2_pred(L, M, A), f"2·L={2 * L} или 2·A={2 * A} не меньше MDE={M} (п.п.)"
    assert "в поздних когортах около +0.2 п.п." in _src(nb, CELL)
    errs = num_explained.errors("П4", cells=nb["cells"])
    assert errs == [], errs
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q21.py::test_inv_2_late_effect_and_anchor_below_half_mde PASSED [100%]

============================== 1 passed in 0.12s ===============================
```

- Тест: `tests/test_Q21.py::test_inv_2_detector_late_026_fails_in_memory`
- Статус: PASS
- Код теста:
```python
def test_inv_2_detector_late_026_fails_in_memory():
    """INV-2, детектор: подстановка L = 0.26 (2·0.26 = 0.52 > 0.5) делает предикат ложным."""
    nb = _nb(REV)
    _, M, A = _inv2_values(nb)
    assert not _inv2_pred(Decimal("0.26"), M, A)
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q21.py::test_inv_2_detector_late_026_fails_in_memory PASSED   [100%]

============================== 1 passed in 0.13s ===============================
```


### INV-3: Крит. 4 / Q-INV-D: прочие ячейки и metadata/nbformat равны BASE как json; у cell-087 только source
- Тест: `tests/test_Q21.py::test_inv_3_only_cell_087_source_differs_from_base`
- Статус: PASS
- Код теста:
```python
def test_inv_3_only_cell_087_source_differs_from_base():
    """INV-3 (крит. 4; Q-INV-D): все ячейки, кроме cell-087, и верхнеуровневые metadata/nbformat* равны BASE как json;
    у cell-087 различается только source."""
    errs = _inv3_errors(_nb(BASE), _nb(REV))
    assert errs == [], errs
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q21.py::test_inv_3_only_cell_087_source_differs_from_base PASSED [100%]

============================== 1 passed in 0.19s ===============================
```

- Тест: `tests/test_Q21.py::test_inv_3_detector_mutated_cell_086_fails_in_memory`
- Статус: PASS
- Код теста:
```python
def test_inv_3_detector_mutated_cell_086_fails_in_memory():
    """INV-3, детектор: мутация source cell-086 в памяти (хвост «x») даёт ошибку."""
    b, r = _nb(BASE), _nb(REV)
    m = copy.deepcopy(r)
    cell = _cell(m, CELL_OTHER)
    cell["source"] = _j(cell["source"]) + "x"
    errs = _inv3_errors(b, m)
    assert errs and any(CELL_OTHER in e for e in errs), errs
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q21.py::test_inv_3_detector_mutated_cell_086_fails_in_memory PASSED [100%]

============================== 1 passed in 0.19s ===============================
```


### INV-4: Крит. 5: LATER_EDITS в test_Q05 с записью cell-087→Q21; A-INV-3 на HEAD зелёный; при Q05_LATER_FROM=<BASE> красный с cell-087
- Тест: `tests/test_Q21.py::test_inv_4_test_q05_has_later_edit_entry_on_rev`
- Статус: PASS
- Код теста:
```python
def test_inv_4_test_q05_has_later_edit_entry_on_rev():
    """INV-4 (крит. 5), часть 1: tests/test_Q05.py на REV содержит LATER_EDITS == {"cell-087": "Q21"}."""
    assert _later_edits_from_file(_show(REV, "tests/test_Q05.py")) == {CELL: "Q21"}
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q21.py::test_inv_4_test_q05_has_later_edit_entry_on_rev PASSED [100%]

============================== 1 passed in 0.13s ===============================
```

- Тест: `tests/test_Q21.py::test_inv_4_head_nb_boundary_no_violations`
- Статус: FAIL
- Код теста:
```python
def test_inv_4_head_nb_boundary_no_violations():
    """INV-4 (крит. 5), часть 2: A-INV-3 в test_Q05 на HEAD зелёный (поздняя правка cell-087 учтена)."""
    r = _run_pytest(["tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source"], {})
    print("\n" + r.stdout[-1500:])
    assert r.returncode == 0, r.stdout[-3000:]
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q21.py::test_inv_4_head_nb_boundary_no_violations FAILED      [100%]

=================================== FAILURES ===================================
__________________ test_inv_4_head_nb_boundary_no_violations ___________________

    def test_inv_4_head_nb_boundary_no_violations():
        """INV-4 (крит. 5), часть 2: A-INV-3 в test_Q05 на HEAD зелёный (поздняя правка cell-087 учтена)."""
        r = _run_pytest(["tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source"], {})
        print("\n" + r.stdout[-1500:])
>       assert r.returncode == 0, r.stdout[-3000:]
E       AssertionError: F                                                                        [100%]
E         =================================== FAILURES ===================================
E         ______ test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source _______
E         
E             def test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source():
E                 """A-INV-3: П4 на A_BASE и REV различается только выводом q06-p4-aa-mcse и source cell-041."""
E                 errs = nb_boundary_violations(_nb(A_BASE), _nb(REV), later=_later_cells(REV))
E                 print(f"\nA_BASE={A_BASE[:9]} REV={REV[:9]}; нарушения границ: {errs}")
E         >       assert not errs, "\n".join(errs)
E         E       AssertionError: cell-087: различаются ['source']
E         E       assert not ["cell-087: различаются ['source']"]
E         
E         tests/test_Q05.py:523: AssertionError
E         ----------------------------- Captured stdout call -----------------------------
E         
E         A_BASE=b8f88561f REV=3216aafa4; нарушения границ: ["cell-087: различаются ['source']"]
E         =========================== short test summary info ============================
E         FAILED tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source
E         1 failed in 0.40s
E         
E       assert 1 == 0
E        +  where 1 = CompletedProcess(args=['/root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12', '-m', 'pytest', '-q', '-p', 'no:cacheprovider', 'tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source'], returncode=1, stdout='F                                                                        [100%]\n=================================== FAILURES ===================================\n______ test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source _______\n\n    def test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source():\n        """A-INV-3: П4 на A_BASE и REV различается только выводом q06-p4-aa-mcse и source cell-041."""\n        errs = nb_boundary_violations(_nb(A_BASE), _nb(REV), later=_later_cells(REV))\n        print(f"\\nA_BASE={A_BASE[:9]} REV={REV[:9]}; нарушения границ: {errs}")\n>       assert not errs, "\\n".join(errs)\nE       AssertionError: cell-087: различаются [\'source\']\nE       assert not ["cell-087: различаются [\'source\']"]\n\ntests/test_Q05.py:523: AssertionError\n----------------------------- Captured stdout call -----------------------------\n\nA_BASE=b8f88561f REV=3216aafa4; нарушения границ: ["cell-087: различаются [\'source\']"]\n=========================== short test summary info ============================\nFAILED tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source\n1 failed in 0.40s\n', stderr='').returncode

tests/test_Q21.py:253: AssertionError
----------------------------- Captured stdout call -----------------------------

F                                                                        [100%]
=================================== FAILURES ===================================
______ test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source _______

    def test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source():
        """A-INV-3: П4 на A_BASE и REV различается только выводом q06-p4-aa-mcse и source cell-041."""
        errs = nb_boundary_violations(_nb(A_BASE), _nb(REV), later=_later_cells(REV))
        print(f"\nA_BASE={A_BASE[:9]} REV={REV[:9]}; нарушения границ: {errs}")
>       assert not errs, "\n".join(errs)
E       AssertionError: cell-087: различаются ['source']
E       assert not ["cell-087: различаются ['source']"]

tests/test_Q05.py:523: AssertionError
----------------------------- Captured stdout call -----------------------------

A_BASE=b8f88561f REV=3216aafa4; нарушения границ: ["cell-087: различаются ['source']"]
=========================== short test summary info ============================
FAILED tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source
1 failed in 0.40s

=========================== short test summary info ============================
FAILED tests/test_Q21.py::test_inv_4_head_nb_boundary_no_violations - Asserti...
============================== 1 failed in 0.88s ===============================
```

- Тест: `tests/test_Q21.py::test_inv_4_detector_later_from_base_names_cell_087`
- Статус: PASS
- Код теста:
```python
def test_inv_4_detector_later_from_base_names_cell_087():
    """INV-4, детектор: Q05_LATER_FROM=<BASE> отключает поздний коммит Q21 — A-INV-3 красный и называет cell-087."""
    r = _run_pytest(["tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source"],
                    {"Q05_LATER_FROM": BASE})
    print("\n" + r.stdout[-1500:])
    assert r.returncode != 0, "A-INV-3 должен быть красным при Q05_LATER_FROM=BASE"
    assert "failed" in r.stdout
    assert CELL in r.stdout, r.stdout[-3000:]
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q21.py::test_inv_4_detector_later_from_base_names_cell_087 PASSED [100%]

============================== 1 passed in 0.81s ===============================
```


### INV-5: Крит. 6 / Q-INV-B: файлы всех коммитов «Q21:» ⊆ белый список
- Тест: `tests/test_Q21.py::test_inv_5_q21_commits_touch_only_whitelisted_files`
- Статус: PASS
- Код теста:
```python
def test_inv_5_q21_commits_touch_only_whitelisted_files():
    """INV-5 (крит. 6; Q-INV-B): объединение файлов всех коммитов «Q21:» ⊆ белый список спеки."""
    commits = _q21_commits()
    assert commits, "нет коммитов «Q21:»"
    files = set()
    for h, _ in commits:
        files |= set(filter(None, _git("show", "--name-only", "--format=", h).splitlines()))
    bad = sorted(f for f in files if not any(rx.match(f) for rx in WHITELIST))
    print(f"\nкоммиты Q21: {[h[:9] for h, _ in commits]}; файлы: {sorted(files)}")
    assert bad == [], f"вне белого списка: {bad}"
```
- Лог:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_Q21.py::test_inv_5_q21_commits_touch_only_whitelisted_files PASSED [100%]

============================== 1 passed in 0.12s ===============================
```

## Непокрытые инварианты
Все пять инвариантов спеки проверяются машинно; пробелов покрытия нет.

Ограничения:
- INV-4 часть 2 («A-INV-3 на HEAD зелёный») по спеке проверяется на HEAD. HEAD движется (параллельные коммиты), поэтому
  результат зависит от того, какой коммит стоит на HEAD. Сейчас это `3216aaf`.
- Детектор INV-4 запускает `tests/test_Q05.py` подпроцессом `sys.executable -m pytest` с `Q05_LATER_FROM=<BASE>`;
  сам `test_Q05.py` не меняется.

## Детекторы и контроль механизма (только факты, правок не делалось)
- (а) `Q21_REV=21ece5a` (состояние до задачи), `tests/test_Q21.py`: 3 failed, 7 passed. Красные:
  `test_inv_1_cell_087_single_replacement` (OLD есть в BASE, «вдвое» есть), `test_inv_4_test_q05_has_later_edit_entry_on_rev`
  (на BASE нет `LATER_EDITS`), `test_inv_4_head_nb_boundary_no_violations` (зависит от HEAD, см. выше). Лог ниже.
- (б) механизм `LATER_EDITS` в `tests/test_Q05.py`, `test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source`:
  - `Q05_REV=3dff9c1` (LATER_FROM по умолчанию HEAD = `3216aaf`): 1 passed.
  - `Q05_REV=3dff9c1 Q05_LATER_FROM=21ece5a` (родитель `3dff9c1`): 1 failed, `cell-087: различаются ['source']`. Детектор работает.
  - `Q05_LATER_FROM=21ece5a` на HEAD `3216aaf`: 1 failed, тот же `cell-087`.
  - HEAD `3216aaf` без переменных: 1 failed, `cell-087: различаются ['source']`. Это INV-4 часть 2, FAIL.
- Факт для координатора (не исправлялся): `git merge-base --is-ancestor 3dff9c1 3216aaf` → код 0 (коммит «Q21:» — предок HEAD),
  `git merge-base --is-ancestor 3216aaf 3dff9c1` → код 1. В `tests/test_Q05.py::_later_cells` вызов
  `_is_ancestor(rev, found)` проверяет обратное направление относительно спеки («этот коммит — предок REV или равен ему»).
  При REV = `3dff9c1` направление не видно (rev == found), поэтому прогон кодера был зелёным. Так механизм падает на любом
  HEAD, который стоит после коммита «Q21:».

## Полный лог прогона
Прогон `tests/test_Q21.py -v`, HEAD `3216aaf`, REV `3dff9c1`:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 10 items

tests/test_Q21.py::test_inv_1_cell_087_single_replacement PASSED         [ 10%]
tests/test_Q21.py::test_inv_1_detector_base_fails_in_memory PASSED       [ 20%]
tests/test_Q21.py::test_inv_2_late_effect_and_anchor_below_half_mde PASSED [ 30%]
tests/test_Q21.py::test_inv_2_detector_late_026_fails_in_memory PASSED   [ 40%]
tests/test_Q21.py::test_inv_3_only_cell_087_source_differs_from_base PASSED [ 50%]
tests/test_Q21.py::test_inv_3_detector_mutated_cell_086_fails_in_memory PASSED [ 60%]
tests/test_Q21.py::test_inv_4_test_q05_has_later_edit_entry_on_rev PASSED [ 70%]
tests/test_Q21.py::test_inv_4_head_nb_boundary_no_violations FAILED      [ 80%]
tests/test_Q21.py::test_inv_4_detector_later_from_base_names_cell_087 PASSED [ 90%]
tests/test_Q21.py::test_inv_5_q21_commits_touch_only_whitelisted_files PASSED [100%]

=================================== FAILURES ===================================
__________________ test_inv_4_head_nb_boundary_no_violations ___________________

    def test_inv_4_head_nb_boundary_no_violations():
        """INV-4 (крит. 5), часть 2: A-INV-3 в test_Q05 на HEAD зелёный (поздняя правка cell-087 учтена)."""
        r = _run_pytest(["tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source"], {})
        print("\n" + r.stdout[-1500:])
>       assert r.returncode == 0, r.stdout[-3000:]
E       AssertionError: F                                                                        [100%]
E         =================================== FAILURES ===================================
E         ______ test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source _______
E         
E             def test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source():
E                 """A-INV-3: П4 на A_BASE и REV различается только выводом q06-p4-aa-mcse и source cell-041."""
E                 errs = nb_boundary_violations(_nb(A_BASE), _nb(REV), later=_later_cells(REV))
E                 print(f"\nA_BASE={A_BASE[:9]} REV={REV[:9]}; нарушения границ: {errs}")
E         >       assert not errs, "\n".join(errs)
E         E       AssertionError: cell-087: различаются ['source']
E         E       assert not ["cell-087: различаются ['source']"]
E         
E         tests/test_Q05.py:523: AssertionError
E         ----------------------------- Captured stdout call -----------------------------
E         
E         A_BASE=b8f88561f REV=3216aafa4; нарушения границ: ["cell-087: различаются ['source']"]
E         =========================== short test summary info ============================
E         FAILED tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source
E         1 failed in 0.76s
E         
E       assert 1 == 0
E        +  where 1 = CompletedProcess(args=['/root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12', '-m', 'pytest', '-q', '-p', 'no:cacheprovider', 'tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source'], returncode=1, stdout='F                                                                        [100%]\n=================================== FAILURES ===================================\n______ test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source _______\n\n    def test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source():\n        """A-INV-3: П4 на A_BASE и REV различается только выводом q06-p4-aa-mcse и source cell-041."""\n        errs = nb_boundary_violations(_nb(A_BASE), _nb(REV), later=_later_cells(REV))\n        print(f"\\nA_BASE={A_BASE[:9]} REV={REV[:9]}; нарушения границ: {errs}")\n>       assert not errs, "\\n".join(errs)\nE       AssertionError: cell-087: различаются [\'source\']\nE       assert not ["cell-087: различаются [\'source\']"]\n\ntests/test_Q05.py:523: AssertionError\n----------------------------- Captured stdout call -----------------------------\n\nA_BASE=b8f88561f REV=3216aafa4; нарушения границ: ["cell-087: различаются [\'source\']"]\n=========================== short test summary info ============================\nFAILED tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source\n1 failed in 0.76s\n', stderr='').returncode

tests/test_Q21.py:253: AssertionError
----------------------------- Captured stdout call -----------------------------

F                                                                        [100%]
=================================== FAILURES ===================================
______ test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source _______

    def test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source():
        """A-INV-3: П4 на A_BASE и REV различается только выводом q06-p4-aa-mcse и source cell-041."""
        errs = nb_boundary_violations(_nb(A_BASE), _nb(REV), later=_later_cells(REV))
        print(f"\nA_BASE={A_BASE[:9]} REV={REV[:9]}; нарушения границ: {errs}")
>       assert not errs, "\n".join(errs)
E       AssertionError: cell-087: различаются ['source']
E       assert not ["cell-087: различаются ['source']"]

tests/test_Q05.py:523: AssertionError
----------------------------- Captured stdout call -----------------------------

A_BASE=b8f88561f REV=3216aafa4; нарушения границ: ["cell-087: различаются ['source']"]
=========================== short test summary info ============================
FAILED tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source
1 failed in 0.76s

=========================== short test summary info ============================
FAILED tests/test_Q21.py::test_inv_4_head_nb_boundary_no_violations - Asserti...
========================= 1 failed, 9 passed in 2.86s ==========================
```

Прогон (а), `Q21_REV=21ece5a`, `tests/test_Q21.py -v`:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 10 items

tests/test_Q21.py::test_inv_1_cell_087_single_replacement FAILED         [ 10%]
tests/test_Q21.py::test_inv_1_detector_base_fails_in_memory PASSED       [ 20%]
tests/test_Q21.py::test_inv_2_late_effect_and_anchor_below_half_mde PASSED [ 30%]
tests/test_Q21.py::test_inv_2_detector_late_026_fails_in_memory PASSED   [ 40%]
tests/test_Q21.py::test_inv_3_only_cell_087_source_differs_from_base PASSED [ 50%]
tests/test_Q21.py::test_inv_3_detector_mutated_cell_086_fails_in_memory PASSED [ 60%]
tests/test_Q21.py::test_inv_4_test_q05_has_later_edit_entry_on_rev FAILED [ 70%]
tests/test_Q21.py::test_inv_4_head_nb_boundary_no_violations FAILED      [ 80%]
tests/test_Q21.py::test_inv_4_detector_later_from_base_names_cell_087 PASSED [ 90%]
tests/test_Q21.py::test_inv_5_q21_commits_touch_only_whitelisted_files PASSED [100%]

=================================== FAILURES ===================================
____________________ test_inv_1_cell_087_single_replacement ____________________

    def test_inv_1_cell_087_single_replacement():
        """INV-1 (крит. 1–2): cell-087 на REV = cell-087 на BASE с одной заменой OLD → NEW; «вдвое» нет, NEW есть."""
        base_src, rev_src = _src(_nb(BASE), CELL), _src(_nb(REV), CELL)
        assert base_src.count(OLD) == 1, f"OLD в BASE встречается {base_src.count(OLD)} раз"
>       assert rev_src == base_src.replace(OLD, NEW), "cell-087 на REV отличается от BASE не единственной заменой"
E       AssertionError: cell-087 на REV отличается от BASE не единственной заменой
E       assert '<details>\n<...s/1902.02021)' == '<details>\n<...s/1902.02021)'
E         
E           <details>
E           <summary><b>Ответ</b> (нажмите, чтобы раскрыть)</summary>
E           
E         - * **Конверсия.** Рост есть, но он живёт в первой неделе: +0.94 п.п. на день 6, +0.47 п.п. на день 14, а в поздних когортах около +0.2 п.п., что меньше половины MDE.
E         ?                                                                                                                                                 ^  ^^ ---------
E         + * **Конверсия.** Рост есть, но он живёт в первой неделе: +0.94 п.п. на день 6, +0.47 п.п. на день 14, а в поздних когортах около +0.2 п.п., что вдвое ниже MDE....
E         
E         ...Full output truncated, use '-vv' to show

tests/test_Q21.py:119: AssertionError
_______________ test_inv_4_test_q05_has_later_edit_entry_on_rev ________________

    def test_inv_4_test_q05_has_later_edit_entry_on_rev():
        """INV-4 (крит. 5), часть 1: tests/test_Q05.py на REV содержит LATER_EDITS == {"cell-087": "Q21"}."""
>       assert _later_edits_from_file(_show(REV, "tests/test_Q05.py")) == {CELL: "Q21"}
E       assert None == {'cell-087': 'Q21'}
E        +  where None = _later_edits_from_file('"""Тесты Q05 (тестер, ревизия A): окружение тестов — файл версий C2 и воспроизводимость П4.\n\nСпека specs/Q05.md, ADR 0028. Действуют:\n- тело спеки: INV-1 (точные пины), INV-3 (README «## Окружение»), INV-4 (покрытие импортов), INV-5 (ядро nbclient из venv);\n- «Ревизия 1» (исход A): A-INV-1…A-INV-7. A-INV-2 заменяет INV-2 тела, A-INV-7 заменяет INV-6 тела;\n  A-INV-6 — контентная проверка документов исхода A;\n- «Ревизия 2»: A-INV-4 проверяет зазоры по точной доле k/n (прообраз напечатанной доли), детекторы Д1/Д2.\n\nИсход B здесь не проверяется: `EXPECTED_B06C_RED`, ожидание «1 failed» и логика исхода B удалены.\n\nОбозначения: REV = HEAD репозитория (env `Q05_REV` переопределяет); A_BASE = родитель первого коммита «Q05:»,\nменяющего П4 (env `Q05A_BASE`). Ноутбуки и тексты читаются через `git show` и `json.loads`.\nТесты функций `tests/test_Q06.py` импортируются, сам `test_Q06.py` не меняется.\n\nМаркер `slow`: `test_a_inv_2_*` и `test_inv_5_*` ставят чистый venv из файла (python3.12, ~1–2 мин) и исполняют\nпару B06c (~100 с). Запуск: `pytest tests/test_Q05.py -m "not slow"` — без них.\n"""\nimport ast\nimport copy\nimport json\nimport os\nimport re\nimport shutil\nimport su...\n        elif p.endswith(".ipynb"):\n            bad.append(f"{p}: *.ipynb (единственный допустимый — П4)")\n        elif not any(rx.fullmatch(p) for rx in WHITELIST_RX):\n            bad.append(f"{p}: вне белого списка")\n    return bad\n\n\ndef test_a_inv_7_commit_boundaries_of_q05():\n    """A-INV-7: объединение файлов коммитов «Q05:» ⊆ белого списка + CLAUDE.md + П4; *.ipynb только П4."""\n    paths = set()\n    for c in Q05_COMMITS:\n        paths |= files_of(c)\n    bad = boundary_violations_a(paths)\n    print(f"\\nкоммиты Q05: {[c[:9] for c in Q05_COMMITS]}\\nфайлы: {sorted(paths)}\\nнарушения: {bad}")\n    assert not bad, f"нарушение границ: {bad}"\n\n\ndef test_a_inv_7_detector_flags_foreign_paths_and_passes_allowed():\n    """A-INV-7, детектор: П3 *.ipynb, site/build_site.py и tests/test_Q06.py — ловятся; П4 и CLAUDE.md — нет."""\n    flagged = boundary_violations_a([P3, "site/build_site.py", "tests/test_Q06.py"])\n    passed = boundary_violations_a([NB, CLAUDE_REL])\n    print(f"\\nпойманы: {flagged}\\nпропущены (ожидается пусто): {passed}")\n    assert len(flagged) == 3, f"детектор границ: {flagged}"\n    assert passed == [], f"разрешённые пути помечены: {passed}"\n')
E        +    where '"""Тесты Q05 (тестер, ревизия A): окружение тестов — файл версий C2 и воспроизводимость П4.\n\nСпека specs/Q05.md, ADR 0028. Действуют:\n- тело спеки: INV-1 (точные пины), INV-3 (README «## Окружение»), INV-4 (покрытие импортов), INV-5 (ядро nbclient из venv);\n- «Ревизия 1» (исход A): A-INV-1…A-INV-7. A-INV-2 заменяет INV-2 тела, A-INV-7 заменяет INV-6 тела;\n  A-INV-6 — контентная проверка документов исхода A;\n- «Ревизия 2»: A-INV-4 проверяет зазоры по точной доле k/n (прообраз напечатанной доли), детекторы Д1/Д2.\n\nИсход B здесь не проверяется: `EXPECTED_B06C_RED`, ожидание «1 failed» и логика исхода B удалены.\n\nОбозначения: REV = HEAD репозитория (env `Q05_REV` переопределяет); A_BASE = родитель первого коммита «Q05:»,\nменяющего П4 (env `Q05A_BASE`). Ноутбуки и тексты читаются через `git show` и `json.loads`.\nТесты функций `tests/test_Q06.py` импортируются, сам `test_Q06.py` не меняется.\n\nМаркер `slow`: `test_a_inv_2_*` и `test_inv_5_*` ставят чистый venv из файла (python3.12, ~1–2 мин) и исполняют\nпару B06c (~100 с). Запуск: `pytest tests/test_Q05.py -m "not slow"` — без них.\n"""\nimport ast\nimport copy\nimport json\nimport os\nimport re\nimport shutil\nimport su...\n        elif p.endswith(".ipynb"):\n            bad.append(f"{p}: *.ipynb (единственный допустимый — П4)")\n        elif not any(rx.fullmatch(p) for rx in WHITELIST_RX):\n            bad.append(f"{p}: вне белого списка")\n    return bad\n\n\ndef test_a_inv_7_commit_boundaries_of_q05():\n    """A-INV-7: объединение файлов коммитов «Q05:» ⊆ белого списка + CLAUDE.md + П4; *.ipynb только П4."""\n    paths = set()\n    for c in Q05_COMMITS:\n        paths |= files_of(c)\n    bad = boundary_violations_a(paths)\n    print(f"\\nкоммиты Q05: {[c[:9] for c in Q05_COMMITS]}\\nфайлы: {sorted(paths)}\\nнарушения: {bad}")\n    assert not bad, f"нарушение границ: {bad}"\n\n\ndef test_a_inv_7_detector_flags_foreign_paths_and_passes_allowed():\n    """A-INV-7, детектор: П3 *.ipynb, site/build_site.py и tests/test_Q06.py — ловятся; П4 и CLAUDE.md — нет."""\n    flagged = boundary_violations_a([P3, "site/build_site.py", "tests/test_Q06.py"])\n    passed = boundary_violations_a([NB, CLAUDE_REL])\n    print(f"\\nпойманы: {flagged}\\nпропущены (ожидается пусто): {passed}")\n    assert len(flagged) == 3, f"детектор границ: {flagged}"\n    assert passed == [], f"разрешённые пути помечены: {passed}"\n' = _show('21ece5abd15feb0b00ea4ecb71f3bdc6bbc30433', 'tests/test_Q05.py')

tests/test_Q21.py:238: AssertionError
__________________ test_inv_4_head_nb_boundary_no_violations ___________________

    def test_inv_4_head_nb_boundary_no_violations():
        """INV-4 (крит. 5), часть 2: A-INV-3 в test_Q05 на HEAD зелёный (поздняя правка cell-087 учтена)."""
        r = _run_pytest(["tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source"], {})
        print("\n" + r.stdout[-1500:])
>       assert r.returncode == 0, r.stdout[-3000:]
E       AssertionError: F                                                                        [100%]
E         =================================== FAILURES ===================================
E         ______ test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source _______
E         
E             def test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source():
E                 """A-INV-3: П4 на A_BASE и REV различается только выводом q06-p4-aa-mcse и source cell-041."""
E                 errs = nb_boundary_violations(_nb(A_BASE), _nb(REV), later=_later_cells(REV))
E                 print(f"\nA_BASE={A_BASE[:9]} REV={REV[:9]}; нарушения границ: {errs}")
E         >       assert not errs, "\n".join(errs)
E         E       AssertionError: cell-087: различаются ['source']
E         E       assert not ["cell-087: различаются ['source']"]
E         
E         tests/test_Q05.py:523: AssertionError
E         ----------------------------- Captured stdout call -----------------------------
E         
E         A_BASE=b8f88561f REV=3216aafa4; нарушения границ: ["cell-087: различаются ['source']"]
E         =========================== short test summary info ============================
E         FAILED tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source
E         1 failed in 0.35s
E         
E       assert 1 == 0
E        +  where 1 = CompletedProcess(args=['/root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12', '-m', 'pytest', '-q', '-p', 'no:cacheprovider', 'tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source'], returncode=1, stdout='F                                                                        [100%]\n=================================== FAILURES ===================================\n______ test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source _______\n\n    def test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source():\n        """A-INV-3: П4 на A_BASE и REV различается только выводом q06-p4-aa-mcse и source cell-041."""\n        errs = nb_boundary_violations(_nb(A_BASE), _nb(REV), later=_later_cells(REV))\n        print(f"\\nA_BASE={A_BASE[:9]} REV={REV[:9]}; нарушения границ: {errs}")\n>       assert not errs, "\\n".join(errs)\nE       AssertionError: cell-087: различаются [\'source\']\nE       assert not ["cell-087: различаются [\'source\']"]\n\ntests/test_Q05.py:523: AssertionError\n----------------------------- Captured stdout call -----------------------------\n\nA_BASE=b8f88561f REV=3216aafa4; нарушения границ: ["cell-087: различаются [\'source\']"]\n=========================== short test summary info ============================\nFAILED tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source\n1 failed in 0.35s\n', stderr='').returncode

tests/test_Q21.py:253: AssertionError
----------------------------- Captured stdout call -----------------------------

F                                                                        [100%]
=================================== FAILURES ===================================
______ test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source _______

    def test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source():
        """A-INV-3: П4 на A_BASE и REV различается только выводом q06-p4-aa-mcse и source cell-041."""
        errs = nb_boundary_violations(_nb(A_BASE), _nb(REV), later=_later_cells(REV))
        print(f"\nA_BASE={A_BASE[:9]} REV={REV[:9]}; нарушения границ: {errs}")
>       assert not errs, "\n".join(errs)
E       AssertionError: cell-087: различаются ['source']
E       assert not ["cell-087: различаются ['source']"]

tests/test_Q05.py:523: AssertionError
----------------------------- Captured stdout call -----------------------------

A_BASE=b8f88561f REV=3216aafa4; нарушения границ: ["cell-087: различаются ['source']"]
=========================== short test summary info ============================
FAILED tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source
1 failed in 0.35s

=========================== short test summary info ============================
FAILED tests/test_Q21.py::test_inv_1_cell_087_single_replacement - AssertionE...
FAILED tests/test_Q21.py::test_inv_4_test_q05_has_later_edit_entry_on_rev - a...
FAILED tests/test_Q21.py::test_inv_4_head_nb_boundary_no_violations - Asserti...
========================= 3 failed, 7 passed in 1.68s ==========================
```

Прогон `tests/test_Q05.py -m "not slow" -v`, HEAD `3216aaf` (27 passed, 1 failed, 2 deselected — slow):
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 30 items / 2 deselected / 28 selected

tests/test_Q05.py::test_inv_1_requirements_are_exact_pins PASSED         [  3%]
tests/test_Q05.py::test_inv_1_detector_ge_and_editable_fail_in_memory PASSED [  7%]
tests/test_Q05.py::test_a_inv_1_requirements_are_c2_against_a_base PASSED [ 10%]
tests/test_Q05.py::test_a_inv_1_detector_numpy_2_4_6_fails_in_memory PASSED [ 14%]
tests/test_Q05.py::test_inv_3_readme_describes_venv_from_file PASSED     [ 17%]
tests/test_Q05.py::test_inv_3_detector_old_readme_fails PASSED           [ 21%]
tests/test_Q05.py::test_inv_4_required_names_and_constraints PASSED      [ 25%]
tests/test_Q05.py::test_inv_4_corpus_imports_are_in_requirements PASSED  [ 28%]
tests/test_Q05.py::test_inv_4_detector_removed_xxhash_fails PASSED       [ 32%]
tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source FAILED [ 35%]
tests/test_Q05.py::test_a_inv_3_detector_mutated_cell_039_and_cell_008_fail_in_memory PASSED [ 39%]
tests/test_Q05.py::test_a_inv_4_aa_cell_structure_except_gap_branch PASSED [ 42%]
tests/test_Q05.py::test_a_inv_4_exact_gap_on_rev_all_16_gaps_reachable PASSED [ 46%]
tests/test_Q05.py::test_a_inv_4_detector_d1_swapped_gaps_flagged PASSED  [ 50%]
tests/test_Q05.py::test_a_inv_4_detector_d2_each_gap_pm_0_1_flagged_iff_unreachable PASSED [ 53%]
tests/test_Q05.py::test_a_inv_4_cell_041_text_and_stream_values_on_rev PASSED [ 57%]
tests/test_Q05.py::test_a_inv_4_detector_cell_041_from_a_base_flagged PASSED [ 60%]
tests/test_Q05.py::test_a_inv_4_detector_old_stream_passes_exact_check_documented PASSED [ 64%]
tests/test_Q05.py::test_a_inv_5_no_stale_numbers_in_p4_text PASSED       [ 67%]
tests/test_Q05.py::test_a_inv_5_no_new_unconfirmed_numbers_per_cell PASSED [ 71%]
tests/test_Q05.py::test_a_inv_5_detector_old_cell_041_in_rev_is_flagged_or_covered_by_a_inv_4 PASSED [ 75%]
tests/test_Q05.py::test_a_inv_6_claude_section_8 PASSED                  [ 78%]
tests/test_Q05.py::test_a_inv_6_detector_claude_section_8_on_a_base_fails PASSED [ 82%]
tests/test_Q05.py::test_a_inv_6_readme_environment_section PASSED        [ 85%]
tests/test_Q05.py::test_a_inv_6_adr_0028_describes_revision_a PASSED     [ 89%]
tests/test_Q05.py::test_a_inv_6_progress_has_q05_revision_a_line PASSED  [ 92%]
tests/test_Q05.py::test_a_inv_7_commit_boundaries_of_q05 PASSED          [ 96%]
tests/test_Q05.py::test_a_inv_7_detector_flags_foreign_paths_and_passes_allowed PASSED [100%]

=================================== FAILURES ===================================
______ test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source _______

    def test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source():
        """A-INV-3: П4 на A_BASE и REV различается только выводом q06-p4-aa-mcse и source cell-041."""
        errs = nb_boundary_violations(_nb(A_BASE), _nb(REV), later=_later_cells(REV))
        print(f"\nA_BASE={A_BASE[:9]} REV={REV[:9]}; нарушения границ: {errs}")
>       assert not errs, "\n".join(errs)
E       AssertionError: cell-087: различаются ['source']
E       assert not ["cell-087: различаются ['source']"]

tests/test_Q05.py:523: AssertionError
----------------------------- Captured stdout call -----------------------------

A_BASE=b8f88561f REV=3216aafa4; нарушения границ: ["cell-087: различаются ['source']"]
=========================== short test summary info ============================
FAILED tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source
================= 1 failed, 27 passed, 2 deselected in 10.23s ==================
```

## Код tests/test_Q21.py (полностью)
```python
"""Тесты Q21 (тестер): П4 `cell-087` — «вдвое ниже MDE» → «меньше половины MDE»; механизм LATER_EDITS в test_Q05.

Спека specs/Q21.md, INV-1…INV-5 (имена `test_inv_N_…`). Детекторы — в памяти (`…_detector_…`).

Обозначения: BASE = родитель первого коммита «Q21:» (env `Q21_BASE` переопределяет); REV = последний коммит
«Q21:», меняющий *.ipynb (env `Q21_REV` переопределяет). REV определяется по коммиту, а не по HEAD: параллельные
задачи (Q22 и др.) меняют другие ячейки П4 на HEAD. Ноутбуки — через `git show` и `json.loads`.

INV-4 проверяет `tests/test_Q05.py` на HEAD подпроцессом pytest (`sys.executable -m pytest`), детектор — подпроцессом с
`Q05_LATER_FROM=<BASE>`. INV-5 — белый список файлов всех коммитов «Q21:».
"""
import ast
import copy
import json
import os
import re
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

import num_explained
import numcheck

ROOT = Path(__file__).resolve().parents[1]
P4 = "1. Дизайн и анализ экспериментов/П4. Последовательное тестирование/practice.ipynb"
CELL = "cell-087"
CELL_TAU = "cell-030"    # печатает «tau по формуле: …, MDE: 0.005»
CELL_LATE = "cell-072"   # печатает «Дни 8–28: +0.17 п.п. …»
CELL_OTHER = "cell-086"  # для детектора INV-3
OLD = "в поздних когортах около +0.2 п.п., что вдвое ниже MDE."
NEW = "в поздних когортах около +0.2 п.п., что меньше половины MDE."
WHITELIST = [
    re.compile(r"^" + re.escape(P4) + r"$"),
    re.compile(r"^tests/test_Q21\.py$"),
    re.compile(r"^tests/test_Q05\.py$"),
    re.compile(r"^tests/README\.md$"),
    re.compile(r"^specs/Q21\.md$"),
    re.compile(r"^reports/[^/]*Q21[^/]*$"),
    re.compile(r"^docs/PROGRESS\.md$"),
    re.compile(r"^IMPROVEMENT-BACKLOG\.md$"),
]


def _git(*args):
    r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=str(ROOT), stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, f"git {' '.join(args)}: {r.stderr}"
    return r.stdout


def _q21_commits():
    """(hash, subject) коммитов «Q21:» на HEAD, от старого к новому."""
    lines = _git("log", "--reverse", "--format=%H%x09%s", "HEAD").splitlines()
    return [tuple(ln.split("\t", 1)) for ln in lines if ln.split("\t", 1)[1].startswith("Q21:")]


def _rev_and_base():
    if os.environ.get("Q21_REV"):
        rev = _git("rev-parse", os.environ["Q21_REV"]).strip()
    else:
        rev = None
        for ln in _git("log", "--format=%H%x09%s", "HEAD", "--", "*.ipynb").splitlines():
            h, subj = ln.split("\t", 1)
            if subj.startswith("Q21:"):
                rev = h
                break
        assert rev, "нет коммита «Q21:», меняющего *.ipynb"
    if os.environ.get("Q21_BASE"):
        base = _git("rev-parse", os.environ["Q21_BASE"]).strip()
    else:
        base = _git("rev-parse", f"{_q21_commits()[0][0]}^").strip()
    return rev, base


REV, BASE = _rev_and_base()


def _show(rev, path):
    r = subprocess.run(["git", "-c", "core.quotepath=off", "show", f"{rev}:{path}"], cwd=str(ROOT),
                       stdin=subprocess.DEVNULL, capture_output=True)
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")
    return r.stdout.decode("utf-8")


def _nb(rev):
    return json.loads(_show(rev, P4))


def _cid(c):
    return c.get("id") or (c.get("metadata") or {}).get("id")


def _j(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _cell(nb, cid):
    found = [c for c in nb["cells"] if _cid(c) == cid]
    assert len(found) == 1, f"{cid}: найдено {len(found)}"
    return found[0]


def _src(nb, cid):
    return _j(_cell(nb, cid).get("source"))


# ---------------------------------------------------------------- INV-1: единственная замена в cell-087

def _inv1_pred(src):
    """Предикат спеки: «вдвое» нет и «меньше половины MDE» есть."""
    return "вдвое" not in src and NEW in src


def test_inv_1_cell_087_single_replacement():
    """INV-1 (крит. 1–2): cell-087 на REV = cell-087 на BASE с одной заменой OLD → NEW; «вдвое» нет, NEW есть."""
    base_src, rev_src = _src(_nb(BASE), CELL), _src(_nb(REV), CELL)
    assert base_src.count(OLD) == 1, f"OLD в BASE встречается {base_src.count(OLD)} раз"
    assert rev_src == base_src.replace(OLD, NEW), "cell-087 на REV отличается от BASE не единственной заменой"
    assert "вдвое" not in rev_src
    assert rev_src.count(NEW) == 1
    assert _inv1_pred(rev_src)


def test_inv_1_detector_base_fails_in_memory():
    """INV-1, детектор: предикат «нет вдвое и есть NEW» на BASE (с «вдвое») ложен."""
    base_src = _src(_nb(BASE), CELL)
    assert "вдвое" in base_src, "на BASE ожидалось «вдвое» в cell-087"
    assert not _inv1_pred(base_src)


# ---------------------------------------------------------------- INV-2: согласование с числами

def _outputs_matching(nb, pattern):
    """(cid, совпадения) для code-ячеек, в выводе которых есть pattern (regex)."""
    out = []
    for c in nb["cells"]:
        if c.get("cell_type") != "code":
            continue
        t = numcheck._output_text(c)
        ms = re.findall(pattern, t)
        if ms:
            out.append((_cid(c), ms))
    return out


def _inv2_values(nb):
    """L — поздняя оценка (п.п.) из cell-072; M — MDE в п.п. из единственной ячейки с «tau по формуле: … MDE: »; A — «+0.2» из cell-087."""
    late = _outputs_matching(nb, r"Дни 8–28: ([+-]\d+\.\d+) п\.п\.")
    assert [cid for cid, _ in late] == [CELL_LATE] and len(late[0][1]) == 1, late
    mde = [(cid, ms) for cid, ms in _outputs_matching(nb, r"tau по формуле: .*?MDE: (\d\.\d+)")]
    assert [cid for cid, _ in mde] == [CELL_TAU] and len(mde[0][1]) == 1, mde
    a = re.findall(r"около \+(\d\.\d+) п\.п\.", _src(nb, CELL))
    assert len(a) == 1, a
    L = Decimal(late[0][1][0])
    M = Decimal(mde[0][1][0]) * 100
    A = Decimal(a[0])
    return L, M, A


def _inv2_pred(L, M, A):
    """Предикат спеки: 2·L < M и 2·A < M (в п.п.)."""
    return 2 * L < M and 2 * A < M


def test_inv_2_late_effect_and_anchor_below_half_mde():
    """INV-2 (крит. 3): 2·(поздняя оценка cell-072) < MDE cell-030 и 2·0.2 < MDE (в п.п.) на REV;
    якорь «+0.2» сохранён, num_explained.errors("П4") на cells REV пуст."""
    nb = _nb(REV)
    L, M, A = _inv2_values(nb)
    print(f"\nL={L} п.п., MDE={M} п.п., A={A} п.п.; 2L={2 * L}, 2A={2 * A}")
    assert _inv2_pred(L, M, A), f"2·L={2 * L} или 2·A={2 * A} не меньше MDE={M} (п.п.)"
    assert "в поздних когортах около +0.2 п.п." in _src(nb, CELL)
    errs = num_explained.errors("П4", cells=nb["cells"])
    assert errs == [], errs


def test_inv_2_detector_late_026_fails_in_memory():
    """INV-2, детектор: подстановка L = 0.26 (2·0.26 = 0.52 > 0.5) делает предикат ложным."""
    nb = _nb(REV)
    _, M, A = _inv2_values(nb)
    assert not _inv2_pred(Decimal("0.26"), M, A)


# ---------------------------------------------------------------- INV-3: побайтно прочие ячейки (Q-INV-D)

def _inv3_errors(b, r):
    """Ошибки: порядок id, верхнеуровневые ключи кроме cells, ячейки вне CELL как json, у CELL — только source."""
    errs = []
    ids_b = [_cid(c) for c in b["cells"]]
    ids_r = [_cid(c) for c in r["cells"]]
    if ids_b != ids_r:
        errs.append("порядок или набор id различается")
        return errs
    for k in (set(b) | set(r)) - {"cells"}:
        if b.get(k) != r.get(k):
            errs.append(f"верхнеуровневое {k} различается")
    for cb, cr in zip(b["cells"], r["cells"]):
        cid = _cid(cb)
        if cid == CELL:
            strip = lambda c: {k: v for k, v in c.items() if k != "source"}
            if strip(cb) != strip(cr):
                errs.append(f"{cid}: различается не только source")
        elif json.dumps(cb, sort_keys=True, ensure_ascii=False) != json.dumps(cr, sort_keys=True, ensure_ascii=False):
            errs.append(f"{cid}: отличается от BASE")
    return errs


def test_inv_3_only_cell_087_source_differs_from_base():
    """INV-3 (крит. 4; Q-INV-D): все ячейки, кроме cell-087, и верхнеуровневые metadata/nbformat* равны BASE как json;
    у cell-087 различается только source."""
    errs = _inv3_errors(_nb(BASE), _nb(REV))
    assert errs == [], errs


def test_inv_3_detector_mutated_cell_086_fails_in_memory():
    """INV-3, детектор: мутация source cell-086 в памяти (хвост «x») даёт ошибку."""
    b, r = _nb(BASE), _nb(REV)
    m = copy.deepcopy(r)
    cell = _cell(m, CELL_OTHER)
    cell["source"] = _j(cell["source"]) + "x"
    errs = _inv3_errors(b, m)
    assert errs and any(CELL_OTHER in e for e in errs), errs


# ---------------------------------------------------------------- INV-4: согласование test_Q05 (LATER_EDITS)

def _later_edits_from_file(text):
    """Значение присваивания LATER_EDITS верхнего уровня в исходнике (ast)."""
    for node in ast.parse(text).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "LATER_EDITS" for t in node.targets):
            return ast.literal_eval(node.value)
    return None


def test_inv_4_test_q05_has_later_edit_entry_on_rev():
    """INV-4 (крит. 5), часть 1: tests/test_Q05.py на REV содержит LATER_EDITS == {"cell-087": "Q21"}."""
    assert _later_edits_from_file(_show(REV, "tests/test_Q05.py")) == {CELL: "Q21"}


def _run_pytest(args, env_extra):
    env = {k: v for k, v in os.environ.items() if k not in ("Q05_LATER_FROM", "Q05_REV", "Q05A_BASE")}
    env.update(env_extra)
    return subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *args],
                          cwd=str(ROOT), env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                          encoding="utf-8", timeout=900)


def test_inv_4_head_nb_boundary_no_violations():
    """INV-4 (крит. 5), часть 2: A-INV-3 в test_Q05 на HEAD зелёный (поздняя правка cell-087 учтена)."""
    r = _run_pytest(["tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source"], {})
    print("\n" + r.stdout[-1500:])
    assert r.returncode == 0, r.stdout[-3000:]


def test_inv_4_detector_later_from_base_names_cell_087():
    """INV-4, детектор: Q05_LATER_FROM=<BASE> отключает поздний коммит Q21 — A-INV-3 красный и называет cell-087."""
    r = _run_pytest(["tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source"],
                    {"Q05_LATER_FROM": BASE})
    print("\n" + r.stdout[-1500:])
    assert r.returncode != 0, "A-INV-3 должен быть красным при Q05_LATER_FROM=BASE"
    assert "failed" in r.stdout
    assert CELL in r.stdout, r.stdout[-3000:]


# ---------------------------------------------------------------- INV-5: белый список коммитов «Q21:»

def test_inv_5_q21_commits_touch_only_whitelisted_files():
    """INV-5 (крит. 6; Q-INV-B): объединение файлов всех коммитов «Q21:» ⊆ белый список спеки."""
    commits = _q21_commits()
    assert commits, "нет коммитов «Q21:»"
    files = set()
    for h, _ in commits:
        files |= set(filter(None, _git("show", "--name-only", "--format=", h).splitlines()))
    bad = sorted(f for f in files if not any(rx.match(f) for rx in WHITELIST))
    print(f"\nкоммиты Q21: {[h[:9] for h, _ in commits]}; файлы: {sorted(files)}")
    assert bad == [], f"вне белого списка: {bad}"
```
