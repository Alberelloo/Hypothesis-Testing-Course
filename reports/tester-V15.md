# Тест-отчёт V15

## Сводка
- Инвариантов в спеке: 6
- Покрыто тестами: 6 (функций test_* в tests/test_V15.py: 22, пунктов прогона с параметрами: 24; все инварианты — минимум один тест)
- Прошло / упало: 23 / 1 (пункты прогона `pytest tests/test_V15.py`, 24 пункта; функций 22, две параметризованы)
- Вердикт тестера: SOME_FAIL
  - FAIL: INV-6 (`test_inv_6_impl_diff_within_whitelist`) — коммит 49dade8 добавляет `reports/coder-V15.md`, а белый список критерия 5 спеки содержит только `reports/V15*.md`; по соглашению pipeline отчёт роли кодера называется `reports/coder-<id>.md` и под шаблон `reports/V15*.md` не подходит. Это расхождение спеки с соглашением об именах отчётов, не дефект курса. Решение нужно принять формантом/архитектором (расширить шаблон до `reports/*V15*.md` или считать coder-отчёт вне границы); тестер шаблон не менял.
  - Все остальные инварианты подтверждены прогоном (см. ниже), включая детекторы-мутанты.

## По инвариантам

### INV-1: Q15: ячейки 02/05/16 на HEAD находятся по id/якорю (единственная code-ячейка с interact), детекторы краснеют
- Тесты: `tests/test_V15.py::test_inv_1_q15_keys_resolve_once_to_interact_code_cells_at_head`, `tests/test_V15.py::test_inv_1_head_hard_index_05_7_is_stale_so_key_is_needed`, `tests/test_V15.py::test_inv_1_mutant_interact_removed_from_05_is_red`, `tests/test_V15.py::test_inv_1_mutant_duplicated_anchor_in_02_is_red`, `tests/test_V15.py::test_inv_1_mutant_gen046_turned_markdown_is_red`
- Статус: test_inv_1_q15_keys_resolve_once_to_interact_code_cells_at_head=PASS, test_inv_1_head_hard_index_05_7_is_stale_so_key_is_needed=PASS, test_inv_1_mutant_interact_removed_from_05_is_red=PASS, test_inv_1_mutant_duplicated_anchor_in_02_is_red=PASS, test_inv_1_mutant_gen046_turned_markdown_is_red=PASS

- Код теста `test_inv_1_q15_keys_resolve_once_to_interact_code_cells_at_head`:
```python
def test_inv_1_q15_keys_resolve_once_to_interact_code_cells_at_head():
    """INV-1: на HEAD каждая из шести пар находит ровно одну code-ячейку с interact (и id, если ключ id)."""
    Q15M.test_inv_4_corpus_cells_are_interact_code_cells_at_head()
```
- Лог:
```
tests/test_V15.py::test_inv_1_q15_keys_resolve_once_to_interact_code_cells_at_head PASSED [  4%]
```


- Код теста `test_inv_1_head_hard_index_05_7_is_stale_so_key_is_needed`:
```python
def test_inv_1_head_hard_index_05_7_is_stale_so_key_is_needed():
    """INV-1 (обоснование): на HEAD cells[7] в 05 — не диагностированная ячейка; ключ 7306ba9b0e17 → индекс 8."""
    cells = Q15M.lesson_cells("HEAD", "05")
    assert Q15M._cell_id(cells[7]) != "7306ba9b0e17"
    assert Q15M.resolve(cells, ("id", "7306ba9b0e17")) == 8
    print(f"\nHEAD 05: cells[7] id={Q15M._cell_id(cells[7])!r} type={cells[7]['cell_type']}; ключ → 8")
```
- Лог:
```
tests/test_V15.py::test_inv_1_head_hard_index_05_7_is_stale_so_key_is_needed PASSED [  8%]
__________ test_inv_1_head_hard_index_05_7_is_stale_so_key_is_needed ___________
----------------------------- Captured stdout call -----------------------------

HEAD 05: cells[7] id='4c9a0b31ac46' type=markdown; ключ → 8
```


- Код теста `test_inv_1_mutant_interact_removed_from_05_is_red`:
```python
def test_inv_1_mutant_interact_removed_from_05_is_red():
    """INV-1 детектор (а): в копии ячеек HEAD 05 у 7306ba9b0e17 удалён interact → проверка краснеет."""
    cells = {l: Q15M.lesson_cells("HEAD", l) for l in Q15M.LESSON_DIR}
    cells["05"] = _interact_mutant_removed(cells["05"], "7306ba9b0e17")
    with pytest.raises(AssertionError) as exc:
        Q15M.check_interact_cells(cells, Q15M.PAIRS)
    print(f"\nмутант (а) → {exc.value}")
```
- Лог:
```
tests/test_V15.py::test_inv_1_mutant_interact_removed_from_05_is_red PASSED [ 12%]
______________ test_inv_1_mutant_interact_removed_from_05_is_red _______________
----------------------------- Captured stdout call -----------------------------

мутант (а) → занятие 05, ячейка 8: в source нет interact
```


- Код теста `test_inv_1_mutant_duplicated_anchor_in_02_is_red`:
```python
def test_inv_1_mutant_duplicated_anchor_in_02_is_red():
    """INV-1 детектор (б): дубль anchor-ячейки пары 02 → resolve бросает (≥ 2 кандидатов)."""
    cells = copy.deepcopy(Q15M.lesson_cells("HEAD", "02"))
    key = Q15M.PAIRS[0][2]
    i = Q15M.resolve(cells, key)
    cells.append(copy.deepcopy(cells[i]))
    with pytest.raises(AssertionError, match="кандидатов 2"):
        Q15M.resolve(cells, key)
```
- Лог:
```
tests/test_V15.py::test_inv_1_mutant_duplicated_anchor_in_02_is_red PASSED [ 16%]
```


- Код теста `test_inv_1_mutant_gen046_turned_markdown_is_red`:
```python
def test_inv_1_mutant_gen046_turned_markdown_is_red():
    """INV-1 детектор (в): ячейка gen046 в 16 превращена в markdown → проверка краснеет."""
    cells = {l: Q15M.lesson_cells("HEAD", l) for l in Q15M.LESSON_DIR}
    cells["16"] = copy.deepcopy(cells["16"])
    i = Q15M.resolve(cells["16"], ("id", "gen046"))
    cells["16"][i]["cell_type"] = "markdown"
    with pytest.raises(AssertionError):
        Q15M.check_interact_cells(cells, Q15M.PAIRS)
```
- Лог:
```
tests/test_V15.py::test_inv_1_mutant_gen046_turned_markdown_is_red PASSED [ 20%]
```


### INV-2: Q15: на Q15_REV resolve(cells, key) == прежний индекс для всех шести пар; сдвиг 7→8 краснеет
- Тесты: `tests/test_V15.py::test_inv_2_q15_rev_is_latest_q15_commit_and_keys_match_indices`, `tests/test_V15.py::test_inv_2_mutant_shifted_index_7_to_8_is_red`
- Статус: test_inv_2_q15_rev_is_latest_q15_commit_and_keys_match_indices=PASS, test_inv_2_mutant_shifted_index_7_to_8_is_red=PASS

- Код теста `test_inv_2_q15_rev_is_latest_q15_commit_and_keys_match_indices`:
```python
def test_inv_2_q15_rev_is_latest_q15_commit_and_keys_match_indices():
    """INV-2: на Q15_REV (последний «Q15:») resolve(cells, key) == idx_q15 для всех шести пар."""
    subject = _git("log", "-1", "--format=%s", Q15M.Q15_REV).strip()
    assert subject.startswith("Q15:"), subject
    Q15M.test_inv_4_keys_match_q15_indices()
```
- Лог:
```
tests/test_V15.py::test_inv_2_q15_rev_is_latest_q15_commit_and_keys_match_indices PASSED [ 25%]
```


- Код теста `test_inv_2_mutant_shifted_index_7_to_8_is_red`:
```python
def test_inv_2_mutant_shifted_index_7_to_8_is_red():
    """INV-2 детектор: пара (05, 7) с подменённым idx 7 → 8 на Q15_REV → сверка краснеет."""
    bad = [(l, 8 if (l, i) == ("05", 7) else i, k) for l, i, k in Q15M.PAIRS]
    red = []
    for lesson, idx, key in bad:
        got = Q15M.resolve(Q15M.lesson_cells(Q15M.Q15_REV, lesson), key)
        if got != idx:
            red.append((lesson, key, got, idx))
    print(f"\nмутант 7→8: расхождения {red}")
    assert red == [("05", ("id", "7306ba9b0e17"), 7, 8)]
```
- Лог:
```
tests/test_V15.py::test_inv_2_mutant_shifted_index_7_to_8_is_red PASSED  [ 29%]
________________ test_inv_2_mutant_shifted_index_7_to_8_is_red _________________
----------------------------- Captured stdout call -----------------------------

мутант 7→8: расхождения [('05', ('id', '7306ba9b0e17'), 7, 8)]
```


### INV-3: Q30: INV2_REV — последний «Q30:»-коммит, меняющий test_Q11/test_Q12; минимальная правка 3600→5400; дрейф HEAD краснеет
- Тесты: `tests/test_V15.py::test_inv_3_inv2_rev_is_last_q30_commit_touching_q11_q12`, `tests/test_V15.py::test_inv_3_minimal_diff_on_inv2_rev_is_one_line_per_file`, `tests/test_V15.py::test_inv_3_detector_head_drift_is_red`, `tests/test_V15.py::test_inv_3_detector_two_lines_changed_is_red`, `tests/test_V15.py::test_inv_3_detector_timeout_5000_instead_of_5400_is_red`
- Статус: test_inv_3_inv2_rev_is_last_q30_commit_touching_q11_q12=PASS, test_inv_3_minimal_diff_on_inv2_rev_is_one_line_per_file=PASS, test_inv_3_detector_head_drift_is_red=PASS, test_inv_3_detector_two_lines_changed_is_red=PASS, test_inv_3_detector_timeout_5000_instead_of_5400_is_red=PASS

- Код теста `test_inv_3_inv2_rev_is_last_q30_commit_touching_q11_q12`:
```python
def test_inv_3_inv2_rev_is_last_q30_commit_touching_q11_q12():
    """INV-3: INV2_REV — коммит с темой «Q30:», меняющий test_Q11/test_Q12 (без env — проверяются тема и пути)."""
    rev = Q30M._inv2_rev()
    if not os.environ.get("Q30_INV2_REV"):
        assert _git("log", "-1", "--format=%s", rev).strip().startswith("Q30:")
    touched = _git("show", "--name-only", "--format=", rev).split()
    assert {"tests/test_Q11.py", "tests/test_Q12.py"} & set(touched), touched
    print(f"\nINV2_REV={rev[:12]} touched={touched}")
```
- Лог:
```
tests/test_V15.py::test_inv_3_inv2_rev_is_last_q30_commit_touching_q11_q12 PASSED [ 33%]
___________ test_inv_3_inv2_rev_is_last_q30_commit_touching_q11_q12 ____________
----------------------------- Captured stdout call -----------------------------

INV2_REV=f1f3c519f890 touched=['reports/coder-Q30.md', 'tests/README.md', 'tests/test_B12bank.py', 'tests/test_Q11.py', 'tests/test_Q12.py']
```


- Код теста `test_inv_3_minimal_diff_on_inv2_rev_is_one_line_per_file`:
```python
def test_inv_3_minimal_diff_on_inv2_rev_is_one_line_per_file():
    """INV-3: на INV2_REV в test_Q11/test_Q12 ровно одна строка 3600 → 5400 относительно BASE."""
    Q30M.test_inv_2_minimal_diff_q11_q12()
```
- Лог:
```
tests/test_V15.py::test_inv_3_minimal_diff_on_inv2_rev_is_one_line_per_file PASSED [ 37%]
___________ test_inv_3_minimal_diff_on_inv2_rev_is_one_line_per_file ___________
----------------------------- Captured stdout call -----------------------------

BASE=f77846bf9b4b INV2_REV=f1f3c519f890
--- BASE/test_Q11.py
+++ INV2_REV/test_Q11.py
@@ -338 +338 @@
-                       stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", timeout=3600)
+                       stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", timeout=5400)
--- BASE/test_Q12.py
+++ INV2_REV/test_Q12.py
@@ -598 +598 @@
-    r = _pytest_sub("tests/", "-m", "not slow", "-q", "--ignore=tests/test_Q12.py", timeout=3600)
+    r = _pytest_sub("tests/", "-m", "not slow", "-q", "--ignore=tests/test_Q12.py", timeout=5400)
```


- Код теста `test_inv_3_detector_head_drift_is_red`:
```python
def test_inv_3_detector_head_drift_is_red():
    """INV-3 детектор: BASE ↔ HEAD непусто (правка V6 в test_Q11 видна как лишнее отличие)."""
    probs = Q30M._inv2_problems(Q30M._test_sources(Q30M._base()), Q30M._test_sources("HEAD"), Q30M.Q11)
    print(f"\nBASE ↔ HEAD: {probs}")
    assert probs
```
- Лог:
```
tests/test_V15.py::test_inv_3_detector_head_drift_is_red PASSED          [ 41%]
____________________ test_inv_3_detector_head_drift_is_red _____________________
----------------------------- Captured stdout call -----------------------------

BASE ↔ HEAD: ['test_Q11.py: отличаются 4 строк(и), ожидалась 1']
```


- Код теста `test_inv_3_detector_two_lines_changed_is_red`:
```python
def test_inv_3_detector_two_lines_changed_is_red():
    """INV-3 детектор: кроме замены 3600 → 5400 изменена вторая строка (число строк то же) → проверка краснеет."""
    base = Q30M._test_sources(Q30M._base())
    lines = base[Q30M.Q11].splitlines()
    t = next(i for i, ln in enumerate(lines) if "timeout=3600" in ln)
    other = next(i for i, ln in enumerate(lines) if i != t and ln.strip())
    lines[t] = lines[t].replace("timeout=3600", "timeout=5400", 1)
    lines[other] = lines[other] + "  # мутант"
    rev = dict(base)
    rev[Q30M.Q11] = "\n".join(lines) + "\n"
    probs = Q30M._inv2_problems(base, rev, Q30M.Q11)
    print(f"\nдве строки: {probs}")
    assert probs, "две изменённые строки не обнаружены"
```
- Лог:
```
tests/test_V15.py::test_inv_3_detector_two_lines_changed_is_red PASSED   [ 45%]
_________________ test_inv_3_detector_two_lines_changed_is_red _________________
----------------------------- Captured stdout call -----------------------------

две строки: ['test_Q11.py: отличаются 2 строк(и), ожидалась 1']
```


- Код теста `test_inv_3_detector_timeout_5000_instead_of_5400_is_red`:
```python
def test_inv_3_detector_timeout_5000_instead_of_5400_is_red():
    """INV-3 детектор: замена 3600 → 5000 (не 5400) → проверка краснеет."""
    base = Q30M._test_sources(Q30M._base())
    rev = dict(base)
    rev[Q30M.Q12] = base[Q30M.Q12].replace("timeout=3600", "timeout=5000", 1)
    if rev[Q30M.Q12] == base[Q30M.Q12]:
        pytest.skip("в BASE test_Q12.py нет timeout=3600 для мутанта")
    assert Q30M._inv2_problems(base, rev, Q30M.Q12), "замена на 5000 не обнаружена"
```
- Лог:
```
tests/test_V15.py::test_inv_3_detector_timeout_5000_instead_of_5400_is_red PASSED [ 50%]
```


### INV-4: V6: прямая probplot красная по спецификации; зелёная при seaborn-кодах; глобальные коды восстановлены; синяя краснит
- Тесты: `tests/test_V15.py::test_inv_4_p1_fit_line_is_red_executed`, `tests/test_V15.py::test_inv_4_p1_fit_line_red_under_seaborn_color_codes_and_state_restored`, `tests/test_V15.py::test_inv_4_mutant_blue_fit_line_turns_main_test_red`, `tests/test_V15.py::test_inv_4_mutant_blue_under_seaborn_codes_is_red_and_state_restored`
- Статус: test_inv_4_p1_fit_line_is_red_executed=PASS, test_inv_4_p1_fit_line_red_under_seaborn_color_codes_and_state_restored=PASS, test_inv_4_mutant_blue_fit_line_turns_main_test_red=PASS, test_inv_4_mutant_blue_under_seaborn_codes_is_red_and_state_restored=PASS

- Код теста `test_inv_4_p1_fit_line_is_red_executed`:
```python
def test_inv_4_p1_fit_line_is_red_executed():
    """INV-4: основной тест V6 зелёный при умолчательных кодах matplotlib."""
    V6M.test_inv_4_p1_fit_line_is_red_executed()
```
- Лог:
```
tests/test_V15.py::test_inv_4_p1_fit_line_is_red_executed PASSED         [ 54%]
```


- Код теста `test_inv_4_p1_fit_line_red_under_seaborn_color_codes_and_state_restored`:
```python
def test_inv_4_p1_fit_line_red_under_seaborn_color_codes_and_state_restored():
    """INV-4: зелёный при seaborn.set_color_codes("deep"); после теста коды и кэш цвета совпадают со снимком."""
    import matplotlib.colors as mc
    conv = mc.colorConverter
    codes = "bgrcmyk"
    colors_before = {c: conv.colors[c] for c in codes}
    cache_before = dict(conv.cache)
    V6M.test_inv_4_p1_fit_line_red_under_seaborn_color_codes()
    assert {c: conv.colors[c] for c in codes} == colors_before
    assert dict(conv.cache) == cache_before
```
- Лог:
```
tests/test_V15.py::test_inv_4_p1_fit_line_red_under_seaborn_color_codes_and_state_restored PASSED [ 58%]
```


- Код теста `test_inv_4_mutant_blue_fit_line_turns_main_test_red`:
```python
@pytest.mark.parametrize("color", ["b", "C0"])
def test_inv_4_mutant_blue_fit_line_turns_main_test_red(monkeypatch, color):
    """INV-4/INV-5 детектор: прямая, перекрашенная в «b» или «C0», краснит основной тест."""
    _patch_probplot_color(monkeypatch, color)
    with pytest.raises(AssertionError):
        V6M.test_inv_4_p1_fit_line_is_red_executed()
```
- Лог:
```
tests/test_V15.py::test_inv_4_mutant_blue_fit_line_turns_main_test_red[b] PASSED [ 62%]
tests/test_V15.py::test_inv_4_mutant_blue_fit_line_turns_main_test_red[C0] PASSED [ 66%]
```


- Код теста `test_inv_4_mutant_blue_under_seaborn_codes_is_red_and_state_restored`:
```python
@pytest.mark.parametrize("color", ["b", "C0"])
def test_inv_4_mutant_blue_under_seaborn_codes_is_red_and_state_restored(monkeypatch, color):
    """INV-4 детектор при seaborn-кодах: мутант краснит тест; глобальные коды после него восстановлены."""
    import matplotlib.colors as mc
    conv = mc.colorConverter
    codes = "bgrcmyk"
    colors_before = {c: conv.colors[c] for c in codes}
    cache_before = dict(conv.cache)
    _patch_probplot_color(monkeypatch, color)
    with pytest.raises(AssertionError):
        V6M.test_inv_4_p1_fit_line_red_under_seaborn_color_codes()
    assert {c: conv.colors[c] for c in codes} == colors_before
    assert dict(conv.cache) == cache_before
```
- Лог:
```
tests/test_V15.py::test_inv_4_mutant_blue_under_seaborn_codes_is_red_and_state_restored[b] PASSED [ 70%]
tests/test_V15.py::test_inv_4_mutant_blue_under_seaborn_codes_is_red_and_state_restored[C0] PASSED [ 75%]
```


### INV-5: V6: _is_red_spec('b') и 'C0' и '#c44e52' — не красные; 'r' — красная
- Тесты: `tests/test_V15.py::test_inv_5_is_red_spec_contract`, `tests/test_V15.py::test_inv_5_detector_via_set_color_blue_and_c0_are_not_red`
- Статус: test_inv_5_is_red_spec_contract=PASS, test_inv_5_detector_via_set_color_blue_and_c0_are_not_red=PASS

- Код теста `test_inv_5_is_red_spec_contract`:
```python
def test_inv_5_is_red_spec_contract():
    """INV-5: _is_red_spec('b') и 'C0' и '#c44e52' — не красные; 'r' — красная."""
    assert V6M._is_red_spec("b") is False
    assert V6M._is_red_spec("C0") is False
    assert V6M._is_red_spec("#c44e52") is False
    assert V6M._is_red_spec("r") is True
    assert V6M._is_red_spec((1, 0, 0)) is True
    assert V6M._is_red_spec((0, 0, 1)) is False
```
- Лог:
```
tests/test_V15.py::test_inv_5_is_red_spec_contract PASSED                [ 79%]
```


- Код теста `test_inv_5_detector_via_set_color_blue_and_c0_are_not_red`:
```python
def test_inv_5_detector_via_set_color_blue_and_c0_are_not_red():
    """INV-5 детектор через fit.set_color: после probplot перекраска в «b»/«C0» даёт «не красная»."""
    import matplotlib.pyplot as plt
    import numpy as np
    from scipy import stats
    fig, ax = plt.subplots()
    try:
        x = np.random.default_rng(0).standard_normal(50)
        stats.probplot(x, dist="norm", plot=ax)
        fit = ax.get_lines()[-1]
        for bad in ("b", "C0"):
            fit.set_color(bad)
            assert V6M._is_red_spec(fit.get_color()) is False, bad
    finally:
        plt.close(fig)
```
- Лог:
```
tests/test_V15.py::test_inv_5_detector_via_set_color_blue_and_c0_are_not_red PASSED [ 83%]
```


### INV-6: Границы коммита реализации 49dade8: белый список diff, подраздел Q15 README не менялся, одна строка «История правок: V15»
- Тесты: `tests/test_V15.py::test_inv_6_impl_commit_is_v15_and_child_of_parent`, `tests/test_V15.py::test_inv_6_impl_diff_within_whitelist`, `tests/test_V15.py::test_inv_6_q15_subsection_of_readme_unchanged`, `tests/test_V15.py::test_inv_6_exactly_one_history_line_v15_naming_three_tests`
- Статус: test_inv_6_impl_commit_is_v15_and_child_of_parent=PASS, test_inv_6_impl_diff_within_whitelist=FAIL, test_inv_6_q15_subsection_of_readme_unchanged=PASS, test_inv_6_exactly_one_history_line_v15_naming_three_tests=PASS

- Код теста `test_inv_6_impl_commit_is_v15_and_child_of_parent`:
```python
def test_inv_6_impl_commit_is_v15_and_child_of_parent():
    """INV-6: коммит реализации имеет тему «V15:» и родителя PARENT."""
    assert _git("log", "-1", "--format=%s", IMPL).strip().startswith("V15:")
    assert _git("rev-parse", f"{IMPL}^").strip().startswith(PARENT)
```
- Лог:
```
tests/test_V15.py::test_inv_6_impl_commit_is_v15_and_child_of_parent PASSED [ 87%]
```


- Код теста `test_inv_6_impl_diff_within_whitelist`:
```python
def test_inv_6_impl_diff_within_whitelist():
    """INV-6: diff PARENT..IMPL — только белый список (критерий приёмки 5 спеки, буквально)."""
    names = _git("diff", "--name-only", PARENT, IMPL).split()
    outside = [n for n in names if not any(fnmatch.fnmatchcase(n, p) for p in WHITELIST)]
    print(f"\nдиф {PARENT}..{IMPL}: {names}\nвне белого списка: {outside}")
    assert not outside, outside
```
- Лог:
```
tests/test_V15.py::test_inv_6_impl_diff_within_whitelist FAILED          [ 91%]
____________________ test_inv_6_impl_diff_within_whitelist _____________________

    def test_inv_6_impl_diff_within_whitelist():
        """INV-6: diff PARENT..IMPL — только белый список (критерий приёмки 5 спеки, буквально)."""
        names = _git("diff", "--name-only", PARENT, IMPL).split()
        outside = [n for n in names if not any(fnmatch.fnmatchcase(n, p) for p in WHITELIST)]
        print(f"\nдиф {PARENT}..{IMPL}: {names}\nвне белого списка: {outside}")
>       assert not outside, outside
E       AssertionError: ['reports/coder-V15.md']
E       assert not ['reports/coder-V15.md']

tests/test_V15.py:271: AssertionError
----------------------------- Captured stdout call -----------------------------

диф 03e0d74..49dade8: ['reports/coder-V15.md', 'specs/V15.md', 'tests/README.md', 'tests/test_Q15.py', 'tests/test_Q30.py', 'tests/test_V6.py']
вне белого списка: ['reports/coder-V15.md']
```


- Код теста `test_inv_6_q15_subsection_of_readme_unchanged`:
```python
def test_inv_6_q15_subsection_of_readme_unchanged():
    """INV-6: подраздел «Известное поведение» (Q15) в tests/README.md на IMPL байт-в-байт равен PARENT."""
    before = _q15_subsection(_git("show", f"{PARENT}:{README}"))
    after = _q15_subsection(_git("show", f"{IMPL}:{README}"))
    assert after == before
```
- Лог:
```
tests/test_V15.py::test_inv_6_q15_subsection_of_readme_unchanged PASSED  [ 95%]
```


- Код теста `test_inv_6_exactly_one_history_line_v15_naming_three_tests`:
```python
def test_inv_6_exactly_one_history_line_v15_naming_three_tests():
    """INV-6: в README на IMPL ровно одна строка «- История правок: V15», в ней три теста."""
    lines = [ln for ln in _git("show", f"{IMPL}:{README}").splitlines() if ln.startswith("- История правок: V15")]
    assert len(lines) == 1, lines
    for name in ("test_inv_4_corpus_cells_are_interact_code_cells_at_head",
                 "test_inv_2_minimal_diff_q11_q12",
                 "test_inv_4_p1_fit_line_is_red_executed"):
        assert name in lines[0], name
```
- Лог:
```
tests/test_V15.py::test_inv_6_exactly_one_history_line_v15_naming_three_tests PASSED [100%]
```


## Непокрытые инварианты
- Нет. Оговорка: INV-4 «прогон pytest -p no:randomly tests/test_V6.py после теста, импортирующего seaborn» — плагин pytest-randomly в .venv-tests не установлен, флаг не нужен; порядок зафиксирован прогоном в полном порядке (см. ниже), а не отдельным файлом.
- Оговорка: `tests/test_V15.py` загружает `test_Q15.py`, `test_Q30.py`, `test_V6.py` по путям (importlib) и вызывает их функции; мутанты строятся на копиях, рабочие файлы не меняются.

## Полный лог прогона
### tests/test_V15.py (целиком, -v -rA)
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 24 items

tests/test_V15.py::test_inv_1_q15_keys_resolve_once_to_interact_code_cells_at_head PASSED [  4%]
tests/test_V15.py::test_inv_1_head_hard_index_05_7_is_stale_so_key_is_needed PASSED [  8%]
tests/test_V15.py::test_inv_1_mutant_interact_removed_from_05_is_red PASSED [ 12%]
tests/test_V15.py::test_inv_1_mutant_duplicated_anchor_in_02_is_red PASSED [ 16%]
tests/test_V15.py::test_inv_1_mutant_gen046_turned_markdown_is_red PASSED [ 20%]
tests/test_V15.py::test_inv_2_q15_rev_is_latest_q15_commit_and_keys_match_indices PASSED [ 25%]
tests/test_V15.py::test_inv_2_mutant_shifted_index_7_to_8_is_red PASSED  [ 29%]
tests/test_V15.py::test_inv_3_inv2_rev_is_last_q30_commit_touching_q11_q12 PASSED [ 33%]
tests/test_V15.py::test_inv_3_minimal_diff_on_inv2_rev_is_one_line_per_file PASSED [ 37%]
tests/test_V15.py::test_inv_3_detector_head_drift_is_red PASSED          [ 41%]
tests/test_V15.py::test_inv_3_detector_two_lines_changed_is_red PASSED   [ 45%]
tests/test_V15.py::test_inv_3_detector_timeout_5000_instead_of_5400_is_red PASSED [ 50%]
tests/test_V15.py::test_inv_4_p1_fit_line_is_red_executed PASSED         [ 54%]
tests/test_V15.py::test_inv_4_p1_fit_line_red_under_seaborn_color_codes_and_state_restored PASSED [ 58%]
tests/test_V15.py::test_inv_4_mutant_blue_fit_line_turns_main_test_red[b] PASSED [ 62%]
tests/test_V15.py::test_inv_4_mutant_blue_fit_line_turns_main_test_red[C0] PASSED [ 66%]
tests/test_V15.py::test_inv_4_mutant_blue_under_seaborn_codes_is_red_and_state_restored[b] PASSED [ 70%]
tests/test_V15.py::test_inv_4_mutant_blue_under_seaborn_codes_is_red_and_state_restored[C0] PASSED [ 75%]
tests/test_V15.py::test_inv_5_is_red_spec_contract PASSED                [ 79%]
tests/test_V15.py::test_inv_5_detector_via_set_color_blue_and_c0_are_not_red PASSED [ 83%]
tests/test_V15.py::test_inv_6_impl_commit_is_v15_and_child_of_parent PASSED [ 87%]
tests/test_V15.py::test_inv_6_impl_diff_within_whitelist FAILED          [ 91%]
tests/test_V15.py::test_inv_6_q15_subsection_of_readme_unchanged PASSED  [ 95%]
tests/test_V15.py::test_inv_6_exactly_one_history_line_v15_naming_three_tests PASSED [100%]

=================================== FAILURES ===================================
____________________ test_inv_6_impl_diff_within_whitelist _____________________

    def test_inv_6_impl_diff_within_whitelist():
        """INV-6: diff PARENT..IMPL — только белый список (критерий приёмки 5 спеки, буквально)."""
        names = _git("diff", "--name-only", PARENT, IMPL).split()
        outside = [n for n in names if not any(fnmatch.fnmatchcase(n, p) for p in WHITELIST)]
        print(f"\nдиф {PARENT}..{IMPL}: {names}\nвне белого списка: {outside}")
>       assert not outside, outside
E       AssertionError: ['reports/coder-V15.md']
E       assert not ['reports/coder-V15.md']

tests/test_V15.py:271: AssertionError
----------------------------- Captured stdout call -----------------------------

диф 03e0d74..49dade8: ['reports/coder-V15.md', 'specs/V15.md', 'tests/README.md', 'tests/test_Q15.py', 'tests/test_Q30.py', 'tests/test_V6.py']
вне белого списка: ['reports/coder-V15.md']
==================================== PASSES ====================================
__________ test_inv_1_head_hard_index_05_7_is_stale_so_key_is_needed ___________
----------------------------- Captured stdout call -----------------------------

HEAD 05: cells[7] id='4c9a0b31ac46' type=markdown; ключ → 8
______________ test_inv_1_mutant_interact_removed_from_05_is_red _______________
----------------------------- Captured stdout call -----------------------------

мутант (а) → занятие 05, ячейка 8: в source нет interact
________________ test_inv_2_mutant_shifted_index_7_to_8_is_red _________________
----------------------------- Captured stdout call -----------------------------

мутант 7→8: расхождения [('05', ('id', '7306ba9b0e17'), 7, 8)]
___________ test_inv_3_inv2_rev_is_last_q30_commit_touching_q11_q12 ____________
----------------------------- Captured stdout call -----------------------------

INV2_REV=f1f3c519f890 touched=['reports/coder-Q30.md', 'tests/README.md', 'tests/test_B12bank.py', 'tests/test_Q11.py', 'tests/test_Q12.py']
___________ test_inv_3_minimal_diff_on_inv2_rev_is_one_line_per_file ___________
----------------------------- Captured stdout call -----------------------------

BASE=f77846bf9b4b INV2_REV=f1f3c519f890
--- BASE/test_Q11.py
+++ INV2_REV/test_Q11.py
@@ -338 +338 @@
-                       stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", timeout=3600)
+                       stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", timeout=5400)
--- BASE/test_Q12.py
+++ INV2_REV/test_Q12.py
@@ -598 +598 @@
-    r = _pytest_sub("tests/", "-m", "not slow", "-q", "--ignore=tests/test_Q12.py", timeout=3600)
+    r = _pytest_sub("tests/", "-m", "not slow", "-q", "--ignore=tests/test_Q12.py", timeout=5400)
____________________ test_inv_3_detector_head_drift_is_red _____________________
----------------------------- Captured stdout call -----------------------------

BASE ↔ HEAD: ['test_Q11.py: отличаются 4 строк(и), ожидалась 1']
_________________ test_inv_3_detector_two_lines_changed_is_red _________________
----------------------------- Captured stdout call -----------------------------

две строки: ['test_Q11.py: отличаются 2 строк(и), ожидалась 1']
=========================== short test summary info ============================
PASSED tests/test_V15.py::test_inv_1_q15_keys_resolve_once_to_interact_code_cells_at_head
PASSED tests/test_V15.py::test_inv_1_head_hard_index_05_7_is_stale_so_key_is_needed
PASSED tests/test_V15.py::test_inv_1_mutant_interact_removed_from_05_is_red
PASSED tests/test_V15.py::test_inv_1_mutant_duplicated_anchor_in_02_is_red
PASSED tests/test_V15.py::test_inv_1_mutant_gen046_turned_markdown_is_red
PASSED tests/test_V15.py::test_inv_2_q15_rev_is_latest_q15_commit_and_keys_match_indices
PASSED tests/test_V15.py::test_inv_2_mutant_shifted_index_7_to_8_is_red
PASSED tests/test_V15.py::test_inv_3_inv2_rev_is_last_q30_commit_touching_q11_q12
PASSED tests/test_V15.py::test_inv_3_minimal_diff_on_inv2_rev_is_one_line_per_file
PASSED tests/test_V15.py::test_inv_3_detector_head_drift_is_red
PASSED tests/test_V15.py::test_inv_3_detector_two_lines_changed_is_red
PASSED tests/test_V15.py::test_inv_3_detector_timeout_5000_instead_of_5400_is_red
PASSED tests/test_V15.py::test_inv_4_p1_fit_line_is_red_executed
PASSED tests/test_V15.py::test_inv_4_p1_fit_line_red_under_seaborn_color_codes_and_state_restored
PASSED tests/test_V15.py::test_inv_4_mutant_blue_fit_line_turns_main_test_red[b]
PASSED tests/test_V15.py::test_inv_4_mutant_blue_fit_line_turns_main_test_red[C0]
PASSED tests/test_V15.py::test_inv_4_mutant_blue_under_seaborn_codes_is_red_and_state_restored[b]
PASSED tests/test_V15.py::test_inv_4_mutant_blue_under_seaborn_codes_is_red_and_state_restored[C0]
PASSED tests/test_V15.py::test_inv_5_is_red_spec_contract
PASSED tests/test_V15.py::test_inv_5_detector_via_set_color_blue_and_c0_are_not_red
PASSED tests/test_V15.py::test_inv_6_impl_commit_is_v15_and_child_of_parent
PASSED tests/test_V15.py::test_inv_6_q15_subsection_of_readme_unchanged
PASSED tests/test_V15.py::test_inv_6_exactly_one_history_line_v15_naming_three_tests
FAILED tests/test_V15.py::test_inv_6_impl_diff_within_whitelist - AssertionEr...
========================= 1 failed, 23 passed in 3.88s =========================
exit=1
```

### Три исправленных файла, not-slow (`pytest tests/test_Q15.py tests/test_Q30.py tests/test_V6.py -m "not slow" -v`)
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 53 items / 1 deselected / 52 selected

tests/test_Q15.py::test_inv_1_heading_is_single_and_between_table_and_section PASSED [  1%]
tests/test_Q15.py::test_inv_2_content_substrings_pairs_and_non_obvious_sentence PASSED [  3%]
tests/test_Q15.py::test_inv_3_forbidden_claims_absent_and_execution_paragraph_updated PASSED [  5%]
tests/test_Q15.py::test_inv_4_corpus_cells_are_interact_code_cells_at_head PASSED [  7%]
tests/test_Q15.py::test_inv_4_keys_match_q15_indices PASSED              [  9%]
tests/test_Q15.py::test_inv_4_detector_interact_removed_is_red PASSED    [ 11%]
tests/test_Q15.py::test_inv_4_detector_duplicated_anchor_cell_is_red PASSED [ 13%]
tests/test_Q15.py::test_inv_4_detector_cell_turned_markdown_is_red PASSED [ 15%]
tests/test_Q15.py::test_inv_4_detector_shifted_index_is_red PASSED       [ 17%]
tests/test_Q15.py::test_inv_5_q15_commits_touch_only_whitelist_and_code_untouched PASSED [ 19%]
tests/test_Q30.py::test_inv_1_timeouts_q11_q12_give_margin_40pct PASSED  [ 21%]
tests/test_Q30.py::test_inv_1_detector_timeout_3600_is_red PASSED        [ 23%]
tests/test_Q30.py::test_inv_2_minimal_diff_q11_q12 PASSED                [ 25%]
tests/test_Q30.py::test_inv_2_detector_no_change_is_red PASSED           [ 26%]
tests/test_Q30.py::test_inv_2_detector_head_drift_is_red PASSED          [ 28%]
tests/test_Q30.py::test_inv_3_scan_all_nested_full_runs_with_timeouts PASSED [ 30%]
tests/test_Q30.py::test_inv_3_detector_q11_3600_reports_only_q11 PASSED  [ 32%]
tests/test_Q30.py::test_inv_3_detector_q12_timeout_removed_is_default_1800 PASSED [ 34%]
tests/test_Q30.py::test_inv_3_detector_unresolvable_timeout_fails PASSED [ 36%]
tests/test_Q30.py::test_inv_4_constants_match_progress_and_readme PASSED [ 38%]
tests/test_Q30.py::test_inv_4_margin_percentages_are_computed_values PASSED [ 40%]
tests/test_Q30.py::test_inv_5_q30_commits_touch_only_allowed_files PASSED [ 42%]
tests/test_Q30.py::test_inv_6_no_nonslow_test_runs_nested_full_suite PASSED [ 44%]
tests/test_Q30.py::test_inv_6_detector_removing_slow_from_b12bank_is_red PASSED [ 46%]
tests/test_Q30.py::test_inv_6_b12bank_diff_is_single_marker_line PASSED  [ 48%]
tests/test_V6.py::test_inv_1_new_cells_present_once_and_anchored PASSED  [ 50%]
tests/test_V6.py::test_inv_1_rest_of_notebooks_equal_base PASSED         [ 51%]
tests/test_V6.py::test_inv_1_format_by_nbformat_minor PASSED             [ 53%]
tests/test_V6.py::test_inv_1_spec_text_verbatim PASSED                   [ 55%]
tests/test_V6.py::test_inv_1_spec_anchor_column_matches PASSED           [ 57%]
tests/test_V6.py::test_inv_1_q02_order_in_05_kept PASSED                 [ 59%]
tests/test_V6.py::test_inv_1_detector_insert_before_anchor_is_red PASSED [ 61%]
tests/test_V6.py::test_inv_1_detector_rest_mutation_is_red PASSED        [ 63%]
tests/test_V6.py::test_inv_2_05_keys_match_code PASSED                   [ 65%]
tests/test_V6.py::test_inv_2_wilson_is_95_percent_default PASSED         [ 67%]
tests/test_V6.py::test_inv_2_04_scenarios_key_matches_code PASSED        [ 69%]
tests/test_V6.py::test_inv_2_detector_wilson_to_normal_is_red PASSED     [ 71%]
tests/test_V6.py::test_inv_3_13_key_matches_code_and_position PASSED     [ 73%]
tests/test_V6.py::test_inv_3_13_extra_claims_about_plot PASSED           [ 75%]
tests/test_V6.py::test_inv_3_detector_key_after_gen071_is_red PASSED     [ 76%]
tests/test_V6.py::test_inv_4_p1_p2_keys_match_code PASSED                [ 78%]
tests/test_V6.py::test_inv_4_p1_fit_line_is_red_executed PASSED          [ 80%]
tests/test_V6.py::test_inv_4_p1_fit_line_red_under_seaborn_color_codes PASSED [ 82%]
tests/test_V6.py::test_inv_4_detector_p1_fit_line_blue_is_red PASSED     [ 84%]
tests/test_V6.py::test_inv_4_p2_sample_size_is_total_and_executed_output_matches PASSED [ 86%]
tests/test_V6.py::test_inv_4_detector_p2_second_yscale_is_red PASSED     [ 88%]
tests/test_V6.py::test_inv_5_numbers_in_new_cells_are_allowed PASSED     [ 90%]
tests/test_V6.py::test_inv_5_number_sources_exist PASSED                 [ 92%]
tests/test_V6.py::test_inv_5_p2_log_decade_wording_matches_code PASSED   [ 94%]
tests/test_V6.py::test_inv_5_commits_only_allowed_files_and_pure_insertions PASSED [ 96%]
tests/test_V6.py::test_inv_5_test_b04_test_q11_changes_are_index_and_id_only PASSED [ 98%]
tests/test_V6.py::test_detector_base_is_red PASSED                       [100%]

======================= 52 passed, 1 deselected in 9.66s =======================
```

### Упорядоченный прогон (`pytest tests/test_B0*.py tests/test_Q1*.py tests/test_Q3*.py tests/test_V6.py -m "not slow" -v`)
Полный лог: `/tmp/claude-0/s/784499173140/scratchpad/v15_ordered.log`. Сводка и строки исправленных тестов:
```
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[README.md] SKIPPED [ 13%]
tests/test_B01.py::test_inv_3a_seminar_data_paths[\u041f1] SKIPPED (...) [ 14%]
tests/test_Q15.py::test_inv_4_corpus_cells_are_interact_code_cells_at_head PASSED [ 90%]
tests/test_Q15.py::test_inv_4_keys_match_q15_indices PASSED              [ 90%]
tests/test_Q15.py::test_inv_4_detector_interact_removed_is_red PASSED    [ 90%]
tests/test_Q15.py::test_inv_4_detector_duplicated_anchor_cell_is_red PASSED [ 91%]
tests/test_Q15.py::test_inv_4_detector_cell_turned_markdown_is_red PASSED [ 91%]
tests/test_Q15.py::test_inv_4_detector_shifted_index_is_red PASSED       [ 91%]
tests/test_Q30.py::test_inv_2_minimal_diff_q11_q12 PASSED                [ 95%]
tests/test_Q30.py::test_inv_2_detector_no_change_is_red PASSED           [ 95%]
tests/test_Q30.py::test_inv_2_detector_head_drift_is_red PASSED          [ 95%]
tests/test_V6.py::test_inv_4_p1_p2_keys_match_code PASSED                [ 98%]
tests/test_V6.py::test_inv_4_p1_fit_line_is_red_executed PASSED          [ 98%]
tests/test_V6.py::test_inv_4_p1_fit_line_red_under_seaborn_color_codes PASSED [ 99%]
tests/test_V6.py::test_inv_4_detector_p1_fit_line_blue_is_red PASSED     [ 99%]
tests/test_V6.py::test_inv_4_p2_sample_size_is_total_and_executed_output_matches PASSED [ 99%]
tests/test_V6.py::test_inv_4_detector_p2_second_yscale_is_red PASSED     [ 99%]
tests/test_V6.py::test_inv_5_numbers_in_new_cells_are_allowed PASSED     [ 99%]
tests/test_V6.py::test_inv_5_number_sources_exist PASSED                 [ 99%]
tests/test_V6.py::test_inv_5_p2_log_decade_wording_matches_code PASSED   [ 99%]
tests/test_V6.py::test_inv_5_commits_only_allowed_files_and_pure_insertions PASSED [ 99%]
tests/test_V6.py::test_inv_5_test_b04_test_q11_changes_are_index_and_id_only PASSED [ 99%]
========== 990 passed, 2 skipped, 39 deselected in 197.28s (0:03:17) ===========
exit=0
```

Пропуски `test_B01` (SKIPPED) — существующие условные пропуски, не относятся к V15.

## Круг 2

По решению формана (specs/V15.md, раздел «Решение формана»): белый список INV-6 — `reports/*-V15.md` (опечатка `reports/V15*.md` исправлена в тесте; спека не менялась). Тест `test_inv_6_impl_diff_within_whitelist` перепрогнан.

- Вердикт круга 2: ALL_PASS (24 из 24 пунктов прогона `pytest tests/test_V15.py`).
- Полный лог круга 2 (`-v -rA`):

```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 24 items

tests/test_V15.py::test_inv_1_q15_keys_resolve_once_to_interact_code_cells_at_head PASSED [  4%]
tests/test_V15.py::test_inv_1_head_hard_index_05_7_is_stale_so_key_is_needed PASSED [  8%]
tests/test_V15.py::test_inv_1_mutant_interact_removed_from_05_is_red PASSED [ 12%]
tests/test_V15.py::test_inv_1_mutant_duplicated_anchor_in_02_is_red PASSED [ 16%]
tests/test_V15.py::test_inv_1_mutant_gen046_turned_markdown_is_red PASSED [ 20%]
tests/test_V15.py::test_inv_2_q15_rev_is_latest_q15_commit_and_keys_match_indices PASSED [ 25%]
tests/test_V15.py::test_inv_2_mutant_shifted_index_7_to_8_is_red PASSED  [ 29%]
tests/test_V15.py::test_inv_3_inv2_rev_is_last_q30_commit_touching_q11_q12 PASSED [ 33%]
tests/test_V15.py::test_inv_3_minimal_diff_on_inv2_rev_is_one_line_per_file PASSED [ 37%]
tests/test_V15.py::test_inv_3_detector_head_drift_is_red PASSED          [ 41%]
tests/test_V15.py::test_inv_3_detector_two_lines_changed_is_red PASSED   [ 45%]
tests/test_V15.py::test_inv_3_detector_timeout_5000_instead_of_5400_is_red PASSED [ 50%]
tests/test_V15.py::test_inv_4_p1_fit_line_is_red_executed PASSED         [ 54%]
tests/test_V15.py::test_inv_4_p1_fit_line_red_under_seaborn_color_codes_and_state_restored PASSED [ 58%]
tests/test_V15.py::test_inv_4_mutant_blue_fit_line_turns_main_test_red[b] PASSED [ 62%]
tests/test_V15.py::test_inv_4_mutant_blue_fit_line_turns_main_test_red[C0] PASSED [ 66%]
tests/test_V15.py::test_inv_4_mutant_blue_under_seaborn_codes_is_red_and_state_restored[b] PASSED [ 70%]
tests/test_V15.py::test_inv_4_mutant_blue_under_seaborn_codes_is_red_and_state_restored[C0] PASSED [ 75%]
tests/test_V15.py::test_inv_5_is_red_spec_contract PASSED                [ 79%]
tests/test_V15.py::test_inv_5_detector_via_set_color_blue_and_c0_are_not_red PASSED [ 83%]
tests/test_V15.py::test_inv_6_impl_commit_is_v15_and_child_of_parent PASSED [ 87%]
tests/test_V15.py::test_inv_6_impl_diff_within_whitelist PASSED          [ 91%]
tests/test_V15.py::test_inv_6_q15_subsection_of_readme_unchanged PASSED  [ 95%]
tests/test_V15.py::test_inv_6_exactly_one_history_line_v15_naming_three_tests PASSED [100%]

==================================== PASSES ====================================
__________ test_inv_1_head_hard_index_05_7_is_stale_so_key_is_needed ___________
----------------------------- Captured stdout call -----------------------------

HEAD 05: cells[7] id='4c9a0b31ac46' type=markdown; ключ → 8
______________ test_inv_1_mutant_interact_removed_from_05_is_red _______________
----------------------------- Captured stdout call -----------------------------

мутант (а) → занятие 05, ячейка 8: в source нет interact
________________ test_inv_2_mutant_shifted_index_7_to_8_is_red _________________
----------------------------- Captured stdout call -----------------------------

мутант 7→8: расхождения [('05', ('id', '7306ba9b0e17'), 7, 8)]
___________ test_inv_3_inv2_rev_is_last_q30_commit_touching_q11_q12 ____________
----------------------------- Captured stdout call -----------------------------

INV2_REV=f1f3c519f890 touched=['reports/coder-Q30.md', 'tests/README.md', 'tests/test_B12bank.py', 'tests/test_Q11.py', 'tests/test_Q12.py']
___________ test_inv_3_minimal_diff_on_inv2_rev_is_one_line_per_file ___________
----------------------------- Captured stdout call -----------------------------

BASE=f77846bf9b4b INV2_REV=f1f3c519f890
--- BASE/test_Q11.py
+++ INV2_REV/test_Q11.py
@@ -338 +338 @@
-                       stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", timeout=3600)
+                       stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", timeout=5400)
--- BASE/test_Q12.py
+++ INV2_REV/test_Q12.py
@@ -598 +598 @@
-    r = _pytest_sub("tests/", "-m", "not slow", "-q", "--ignore=tests/test_Q12.py", timeout=3600)
+    r = _pytest_sub("tests/", "-m", "not slow", "-q", "--ignore=tests/test_Q12.py", timeout=5400)
____________________ test_inv_3_detector_head_drift_is_red _____________________
----------------------------- Captured stdout call -----------------------------

BASE ↔ HEAD: ['test_Q11.py: отличаются 4 строк(и), ожидалась 1']
_________________ test_inv_3_detector_two_lines_changed_is_red _________________
----------------------------- Captured stdout call -----------------------------

две строки: ['test_Q11.py: отличаются 2 строк(и), ожидалась 1']
____________________ test_inv_6_impl_diff_within_whitelist _____________________
----------------------------- Captured stdout call -----------------------------

диф 03e0d74..49dade8: ['reports/coder-V15.md', 'specs/V15.md', 'tests/README.md', 'tests/test_Q15.py', 'tests/test_Q30.py', 'tests/test_V6.py']
вне белого списка: []
=========================== short test summary info ============================
PASSED tests/test_V15.py::test_inv_1_q15_keys_resolve_once_to_interact_code_cells_at_head
PASSED tests/test_V15.py::test_inv_1_head_hard_index_05_7_is_stale_so_key_is_needed
PASSED tests/test_V15.py::test_inv_1_mutant_interact_removed_from_05_is_red
PASSED tests/test_V15.py::test_inv_1_mutant_duplicated_anchor_in_02_is_red
PASSED tests/test_V15.py::test_inv_1_mutant_gen046_turned_markdown_is_red
PASSED tests/test_V15.py::test_inv_2_q15_rev_is_latest_q15_commit_and_keys_match_indices
PASSED tests/test_V15.py::test_inv_2_mutant_shifted_index_7_to_8_is_red
PASSED tests/test_V15.py::test_inv_3_inv2_rev_is_last_q30_commit_touching_q11_q12
PASSED tests/test_V15.py::test_inv_3_minimal_diff_on_inv2_rev_is_one_line_per_file
PASSED tests/test_V15.py::test_inv_3_detector_head_drift_is_red
PASSED tests/test_V15.py::test_inv_3_detector_two_lines_changed_is_red
PASSED tests/test_V15.py::test_inv_3_detector_timeout_5000_instead_of_5400_is_red
PASSED tests/test_V15.py::test_inv_4_p1_fit_line_is_red_executed
PASSED tests/test_V15.py::test_inv_4_p1_fit_line_red_under_seaborn_color_codes_and_state_restored
PASSED tests/test_V15.py::test_inv_4_mutant_blue_fit_line_turns_main_test_red[b]
PASSED tests/test_V15.py::test_inv_4_mutant_blue_fit_line_turns_main_test_red[C0]
PASSED tests/test_V15.py::test_inv_4_mutant_blue_under_seaborn_codes_is_red_and_state_restored[b]
PASSED tests/test_V15.py::test_inv_4_mutant_blue_under_seaborn_codes_is_red_and_state_restored[C0]
PASSED tests/test_V15.py::test_inv_5_is_red_spec_contract
PASSED tests/test_V15.py::test_inv_5_detector_via_set_color_blue_and_c0_are_not_red
PASSED tests/test_V15.py::test_inv_6_impl_commit_is_v15_and_child_of_parent
PASSED tests/test_V15.py::test_inv_6_impl_diff_within_whitelist
PASSED tests/test_V15.py::test_inv_6_q15_subsection_of_readme_unchanged
PASSED tests/test_V15.py::test_inv_6_exactly_one_history_line_v15_naming_three_tests
============================== 24 passed in 4.53s ==============================
exit=0
```

## Круг 3

По «Решению формана 2» (specs/V15.md): предусловие seaborn-кодов заменено проверкой «после `set_color_codes("deep")` код `conv.colors["r"]` равен `seaborn.color_palette("deep")[3]`» (вместо «изменился»). Правка в `tests/test_V15.py`: `_seaborn_deep_check()` используется тестами `test_inv_4_p1_fit_line_red_under_seaborn_color_codes_and_state_restored` и мутантом синей прямой под seaborn-кодами. Кодер исправил копию в `tests/test_V6.py` (515f621).

- Вердикт круга 3: ALL_PASS (24 из 24 пунктов `pytest tests/test_V15.py`; в смешанном порядке `pytest tests/test_V8.py tests/test_V15.py tests/test_V6.py -m "not slow"` — 61 passed, 2 deselected).
- Лог смешанного прогона (`-v`):

```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 63 items / 2 deselected / 61 selected

tests/test_V8.py::test_inv_1_rev_legend_clear_of_crossings PASSED        [  1%]
tests/test_V8.py::test_inv_1_detector_base_legend_covers_crossing PASSED [  3%]
tests/test_V8.py::test_inv_2_single_line_replacement PASSED              [  4%]
tests/test_V8.py::test_inv_2_loc_code_lower_right PASSED                 [  6%]
tests/test_V8.py::test_inv_3_rest_of_notebook_equals_base PASSED         [  8%]
tests/test_V8.py::test_inv_3_detector_mutated_other_cell_fails PASSED    [  9%]
tests/test_V8.py::test_inv_3_detector_mutated_text_plain_fails PASSED    [ 11%]
tests/test_V8.py::test_inv_3_roundtrip_indent1 PASSED                    [ 13%]
tests/test_V8.py::test_inv_3_base_equals_parent_first_v8 PASSED          [ 14%]
tests/test_V8.py::test_inv_3_commits_whitelist PASSED                    [ 16%]
tests/test_V15.py::test_inv_1_q15_keys_resolve_once_to_interact_code_cells_at_head PASSED [ 18%]
tests/test_V15.py::test_inv_1_head_hard_index_05_7_is_stale_so_key_is_needed PASSED [ 19%]
tests/test_V15.py::test_inv_1_mutant_interact_removed_from_05_is_red PASSED [ 21%]
tests/test_V15.py::test_inv_1_mutant_duplicated_anchor_in_02_is_red PASSED [ 22%]
tests/test_V15.py::test_inv_1_mutant_gen046_turned_markdown_is_red PASSED [ 24%]
tests/test_V15.py::test_inv_2_q15_rev_is_latest_q15_commit_and_keys_match_indices PASSED [ 26%]
tests/test_V15.py::test_inv_2_mutant_shifted_index_7_to_8_is_red PASSED  [ 27%]
tests/test_V15.py::test_inv_3_inv2_rev_is_last_q30_commit_touching_q11_q12 PASSED [ 29%]
tests/test_V15.py::test_inv_3_minimal_diff_on_inv2_rev_is_one_line_per_file PASSED [ 31%]
tests/test_V15.py::test_inv_3_detector_head_drift_is_red PASSED          [ 32%]
tests/test_V15.py::test_inv_3_detector_two_lines_changed_is_red PASSED   [ 34%]
tests/test_V15.py::test_inv_3_detector_timeout_5000_instead_of_5400_is_red PASSED [ 36%]
tests/test_V15.py::test_inv_4_p1_fit_line_is_red_executed PASSED         [ 37%]
tests/test_V15.py::test_inv_4_p1_fit_line_red_under_seaborn_color_codes_and_state_restored PASSED [ 39%]
tests/test_V15.py::test_inv_4_mutant_blue_fit_line_turns_main_test_red[b] PASSED [ 40%]
tests/test_V15.py::test_inv_4_mutant_blue_fit_line_turns_main_test_red[C0] PASSED [ 42%]
tests/test_V15.py::test_inv_4_mutant_blue_under_seaborn_codes_is_red_and_state_restored[b] PASSED [ 44%]
tests/test_V15.py::test_inv_4_mutant_blue_under_seaborn_codes_is_red_and_state_restored[C0] PASSED [ 45%]
tests/test_V15.py::test_inv_5_is_red_spec_contract PASSED                [ 47%]
tests/test_V15.py::test_inv_5_detector_via_set_color_blue_and_c0_are_not_red PASSED [ 49%]
tests/test_V15.py::test_inv_6_impl_commit_is_v15_and_child_of_parent PASSED [ 50%]
tests/test_V15.py::test_inv_6_impl_diff_within_whitelist PASSED          [ 52%]
tests/test_V15.py::test_inv_6_q15_subsection_of_readme_unchanged PASSED  [ 54%]
tests/test_V15.py::test_inv_6_exactly_one_history_line_v15_naming_three_tests PASSED [ 55%]
tests/test_V6.py::test_inv_1_new_cells_present_once_and_anchored PASSED  [ 57%]
tests/test_V6.py::test_inv_1_rest_of_notebooks_equal_base PASSED         [ 59%]
tests/test_V6.py::test_inv_1_format_by_nbformat_minor PASSED             [ 60%]
tests/test_V6.py::test_inv_1_spec_text_verbatim PASSED                   [ 62%]
tests/test_V6.py::test_inv_1_spec_anchor_column_matches PASSED           [ 63%]
tests/test_V6.py::test_inv_1_q02_order_in_05_kept PASSED                 [ 65%]
tests/test_V6.py::test_inv_1_detector_insert_before_anchor_is_red PASSED [ 67%]
tests/test_V6.py::test_inv_1_detector_rest_mutation_is_red PASSED        [ 68%]
tests/test_V6.py::test_inv_2_05_keys_match_code PASSED                   [ 70%]
tests/test_V6.py::test_inv_2_wilson_is_95_percent_default PASSED         [ 72%]
tests/test_V6.py::test_inv_2_04_scenarios_key_matches_code PASSED        [ 73%]
tests/test_V6.py::test_inv_2_detector_wilson_to_normal_is_red PASSED     [ 75%]
tests/test_V6.py::test_inv_3_13_key_matches_code_and_position PASSED     [ 77%]
tests/test_V6.py::test_inv_3_13_extra_claims_about_plot PASSED           [ 78%]
tests/test_V6.py::test_inv_3_detector_key_after_gen071_is_red PASSED     [ 80%]
tests/test_V6.py::test_inv_4_p1_p2_keys_match_code PASSED                [ 81%]
tests/test_V6.py::test_inv_4_p1_fit_line_is_red_executed PASSED          [ 83%]
tests/test_V6.py::test_inv_4_p1_fit_line_red_under_seaborn_color_codes PASSED [ 85%]
tests/test_V6.py::test_inv_4_detector_p1_fit_line_blue_is_red PASSED     [ 86%]
tests/test_V6.py::test_inv_4_p2_sample_size_is_total_and_executed_output_matches PASSED [ 88%]
tests/test_V6.py::test_inv_4_detector_p2_second_yscale_is_red PASSED     [ 90%]
tests/test_V6.py::test_inv_5_numbers_in_new_cells_are_allowed PASSED     [ 91%]
tests/test_V6.py::test_inv_5_number_sources_exist PASSED                 [ 93%]
tests/test_V6.py::test_inv_5_p2_log_decade_wording_matches_code PASSED   [ 95%]
tests/test_V6.py::test_inv_5_commits_only_allowed_files_and_pure_insertions PASSED [ 96%]
tests/test_V6.py::test_inv_5_test_b04_test_q11_changes_are_index_and_id_only PASSED [ 98%]
tests/test_V6.py::test_detector_base_is_red PASSED                       [100%]

====================== 61 passed, 2 deselected in 12.48s =======================
```

- Лог test_V15 отдельно (`-v -rA`):

```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 24 items

tests/test_V15.py::test_inv_1_q15_keys_resolve_once_to_interact_code_cells_at_head PASSED [  4%]
tests/test_V15.py::test_inv_1_head_hard_index_05_7_is_stale_so_key_is_needed PASSED [  8%]
tests/test_V15.py::test_inv_1_mutant_interact_removed_from_05_is_red PASSED [ 12%]
tests/test_V15.py::test_inv_1_mutant_duplicated_anchor_in_02_is_red PASSED [ 16%]
tests/test_V15.py::test_inv_1_mutant_gen046_turned_markdown_is_red PASSED [ 20%]
tests/test_V15.py::test_inv_2_q15_rev_is_latest_q15_commit_and_keys_match_indices PASSED [ 25%]
tests/test_V15.py::test_inv_2_mutant_shifted_index_7_to_8_is_red PASSED  [ 29%]
tests/test_V15.py::test_inv_3_inv2_rev_is_last_q30_commit_touching_q11_q12 PASSED [ 33%]
tests/test_V15.py::test_inv_3_minimal_diff_on_inv2_rev_is_one_line_per_file PASSED [ 37%]
tests/test_V15.py::test_inv_3_detector_head_drift_is_red PASSED          [ 41%]
tests/test_V15.py::test_inv_3_detector_two_lines_changed_is_red PASSED   [ 45%]
tests/test_V15.py::test_inv_3_detector_timeout_5000_instead_of_5400_is_red PASSED [ 50%]
tests/test_V15.py::test_inv_4_p1_fit_line_is_red_executed PASSED         [ 54%]
tests/test_V15.py::test_inv_4_p1_fit_line_red_under_seaborn_color_codes_and_state_restored PASSED [ 58%]
tests/test_V15.py::test_inv_4_mutant_blue_fit_line_turns_main_test_red[b] PASSED [ 62%]
tests/test_V15.py::test_inv_4_mutant_blue_fit_line_turns_main_test_red[C0] PASSED [ 66%]
tests/test_V15.py::test_inv_4_mutant_blue_under_seaborn_codes_is_red_and_state_restored[b] PASSED [ 70%]
tests/test_V15.py::test_inv_4_mutant_blue_under_seaborn_codes_is_red_and_state_restored[C0] PASSED [ 75%]
tests/test_V15.py::test_inv_5_is_red_spec_contract PASSED                [ 79%]
tests/test_V15.py::test_inv_5_detector_via_set_color_blue_and_c0_are_not_red PASSED [ 83%]
tests/test_V15.py::test_inv_6_impl_commit_is_v15_and_child_of_parent PASSED [ 87%]
tests/test_V15.py::test_inv_6_impl_diff_within_whitelist PASSED          [ 91%]
tests/test_V15.py::test_inv_6_q15_subsection_of_readme_unchanged PASSED  [ 95%]
tests/test_V15.py::test_inv_6_exactly_one_history_line_v15_naming_three_tests PASSED [100%]

==================================== PASSES ====================================
__________ test_inv_1_head_hard_index_05_7_is_stale_so_key_is_needed ___________
----------------------------- Captured stdout call -----------------------------

HEAD 05: cells[7] id='4c9a0b31ac46' type=markdown; ключ → 8
______________ test_inv_1_mutant_interact_removed_from_05_is_red _______________
----------------------------- Captured stdout call -----------------------------

мутант (а) → занятие 05, ячейка 8: в source нет interact
________________ test_inv_2_mutant_shifted_index_7_to_8_is_red _________________
----------------------------- Captured stdout call -----------------------------

мутант 7→8: расхождения [('05', ('id', '7306ba9b0e17'), 7, 8)]
___________ test_inv_3_inv2_rev_is_last_q30_commit_touching_q11_q12 ____________
----------------------------- Captured stdout call -----------------------------

INV2_REV=f1f3c519f890 touched=['reports/coder-Q30.md', 'tests/README.md', 'tests/test_B12bank.py', 'tests/test_Q11.py', 'tests/test_Q12.py']
___________ test_inv_3_minimal_diff_on_inv2_rev_is_one_line_per_file ___________
----------------------------- Captured stdout call -----------------------------

BASE=f77846bf9b4b INV2_REV=f1f3c519f890
--- BASE/test_Q11.py
+++ INV2_REV/test_Q11.py
@@ -338 +338 @@
-                       stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", timeout=3600)
+                       stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", timeout=5400)
--- BASE/test_Q12.py
+++ INV2_REV/test_Q12.py
@@ -598 +598 @@
-    r = _pytest_sub("tests/", "-m", "not slow", "-q", "--ignore=tests/test_Q12.py", timeout=3600)
+    r = _pytest_sub("tests/", "-m", "not slow", "-q", "--ignore=tests/test_Q12.py", timeout=5400)
____________________ test_inv_3_detector_head_drift_is_red _____________________
----------------------------- Captured stdout call -----------------------------

BASE ↔ HEAD: ['test_Q11.py: отличаются 4 строк(и), ожидалась 1']
_________________ test_inv_3_detector_two_lines_changed_is_red _________________
----------------------------- Captured stdout call -----------------------------

две строки: ['test_Q11.py: отличаются 2 строк(и), ожидалась 1']
____________________ test_inv_6_impl_diff_within_whitelist _____________________
----------------------------- Captured stdout call -----------------------------

диф 03e0d74..49dade8: ['reports/coder-V15.md', 'specs/V15.md', 'tests/README.md', 'tests/test_Q15.py', 'tests/test_Q30.py', 'tests/test_V6.py']
вне белого списка: []
=========================== short test summary info ============================
PASSED tests/test_V15.py::test_inv_1_q15_keys_resolve_once_to_interact_code_cells_at_head
PASSED tests/test_V15.py::test_inv_1_head_hard_index_05_7_is_stale_so_key_is_needed
PASSED tests/test_V15.py::test_inv_1_mutant_interact_removed_from_05_is_red
PASSED tests/test_V15.py::test_inv_1_mutant_duplicated_anchor_in_02_is_red
PASSED tests/test_V15.py::test_inv_1_mutant_gen046_turned_markdown_is_red
PASSED tests/test_V15.py::test_inv_2_q15_rev_is_latest_q15_commit_and_keys_match_indices
PASSED tests/test_V15.py::test_inv_2_mutant_shifted_index_7_to_8_is_red
PASSED tests/test_V15.py::test_inv_3_inv2_rev_is_last_q30_commit_touching_q11_q12
PASSED tests/test_V15.py::test_inv_3_minimal_diff_on_inv2_rev_is_one_line_per_file
PASSED tests/test_V15.py::test_inv_3_detector_head_drift_is_red
PASSED tests/test_V15.py::test_inv_3_detector_two_lines_changed_is_red
PASSED tests/test_V15.py::test_inv_3_detector_timeout_5000_instead_of_5400_is_red
PASSED tests/test_V15.py::test_inv_4_p1_fit_line_is_red_executed
PASSED tests/test_V15.py::test_inv_4_p1_fit_line_red_under_seaborn_color_codes_and_state_restored
PASSED tests/test_V15.py::test_inv_4_mutant_blue_fit_line_turns_main_test_red[b]
PASSED tests/test_V15.py::test_inv_4_mutant_blue_fit_line_turns_main_test_red[C0]
PASSED tests/test_V15.py::test_inv_4_mutant_blue_under_seaborn_codes_is_red_and_state_restored[b]
PASSED tests/test_V15.py::test_inv_4_mutant_blue_under_seaborn_codes_is_red_and_state_restored[C0]
PASSED tests/test_V15.py::test_inv_5_is_red_spec_contract
PASSED tests/test_V15.py::test_inv_5_detector_via_set_color_blue_and_c0_are_not_red
PASSED tests/test_V15.py::test_inv_6_impl_commit_is_v15_and_child_of_parent
PASSED tests/test_V15.py::test_inv_6_impl_diff_within_whitelist
PASSED tests/test_V15.py::test_inv_6_q15_subsection_of_readme_unchanged
PASSED tests/test_V15.py::test_inv_6_exactly_one_history_line_v15_naming_three_tests
============================== 24 passed in 3.65s ==============================
```
