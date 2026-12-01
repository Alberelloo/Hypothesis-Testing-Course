# Тест-отчёт B06c

Задача: B06c (часть B06), П4 — воспроизводимость и сравнение когорт 8–14. Спека: `specs/B06c.md`. Реализация: коммит `f3eda98`. Тесты: `tests/test_B06c.py`.

## Сводка

- Инвариантов в спеке: 5 (INV-1…INV-5)
- Покрыто тестами: 5 из 5 (тестов: 16, из них slow: 2)
- Прошло / упало: 16 / 0 (`tests/test_B06c.py -v`, включая slow: 16 passed за 89 с)
- Полный корпус `tests/ -q -m "not slow"`: 687 passed, 2 skipped, **2 failed** — оба падения в файлах других тестеров (`test_B06a.py::test_inv_6_site_builds_and_b01_b05_suites_green`, `test_B06b.py::test_inv_3_changed_md_cells_are_allowed[17]`). В файлах B06c падений нет. Причину этих падений я не разбирал (задача тестера — факты).
- Вердикт тестера: **SOME_FAIL**. Все 16 тестов B06c проходят, но: (1) условие INV-5 «`pytest tests/` зелёный» на текущем корпусе не выполнено (2 падения выше); (2) детектор INV-3 не покрывает числа ячейки 078 (см. «Непокрытые инварианты»).

## По инвариантам

### INV-1: Исполняемость и детерминизм П4 (nbclient, без MPLBACKEND, сеть заблокирована; выводы = HEAD)
- Тест: `tests/test_B06c.py::test_inv_1_static_replay_gst_has_copy_and_keeps_share_line`
- Статус: PASS
- Тест: `tests/test_B06c.py::test_inv_1_head_executes_without_errors_and_outputs_match_head`
- Статус: PASS
- Тест: `tests/test_B06c.py::test_inv_1_second_run_is_deterministic`
- Статус: PASS

#### `test_inv_1_static_replay_gst_has_copy_and_keeps_share_line` (PASS)

Код теста:
```python
def test_inv_1_static_replay_gst_has_copy_and_keeps_share_line():
    """INV-1 (исходник): в replay_gst (cell-054) есть .to_numpy().copy(), строка share[-1] = 1.0 сохранена."""
    src = _src(_by_id(_nb())[CELL_REPLAY])
    m = re.search(r"def replay_gst\(.*?(?=\ndef |\Z)", src, re.S)
    assert m, "в cell-054 нет def replay_gst"
    body = m.group(0)
    assert ".to_numpy().copy()" in body or "copy=True" in body, "нет copy() в replay_gst"
    assert "share[-1] = 1.0" in body, "строка share[-1] = 1.0 удалена"
```

Лог:
```
tests/test_B06c.py::test_inv_1_static_replay_gst_has_copy_and_keeps_share_line
 PASSED
```

#### `test_inv_1_head_executes_without_errors_and_outputs_match_head` (PASS)

Код теста:
```python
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
    assert not mism, f"расхождения с HEAD ({len(mism)}):\n" + _fmt(mism)
```

Лог:
```
tests/test_B06c.py::test_inv_1_head_executes_without_errors_and_outputs_match_head
 [IPKernelApp] WARNING | Kernel is running over TCP without encryption. All communication (including code and outputs) is sent in plain text and is susceptible to eavesdropping. Use IPC transport or launch with kernel manager-provisioned CurveZMQ keys to enable transport encryption.

code-ячеек: 55; расхождений: 0; картинок HEAD/прогон: 8/8
PASSED
```

#### `test_inv_1_second_run_is_deterministic` (PASS)

Код теста:
```python
def test_inv_1_second_run_is_deterministic(run_a, run_b):
    """INV-1 (детерминизм, slow): второй независимый прогон даёт те же stream- и text/plain-выводы,
    что и первый (пути ipykernel нормализованы)."""
    cb = run_b.cells
    n_code, mism, (ia, ib) = _compare_runs(run_a.cells, cb)
    print(f"\ncode-ячеек: {n_code}; расхождений прогон1/прогон2: {len(mism)}; картинок: {ia}/{ib}")
    assert not mism, f"прогоны различаются ({len(mism)}):\n" + _fmt(mism)
    assert ia == ib and ia > 0
```

Лог:
```
tests/test_B06c.py::test_inv_1_second_run_is_deterministic
 [IPKernelApp] WARNING | Kernel is running over TCP without encryption. All communication (including code and outputs) is sent in plain text and is susceptible to eavesdropping. Use IPC transport or launch with kernel manager-provisioned CurveZMQ keys to enable transport encryption.

code-ячеек: 55; расхождений прогон1/прогон2: 0; картинок: 8/8
PASSED
```

### INV-2: Когорты 8–14 сравниваются среди значимых; число в тексте равно выводу; «почти честны» удалено
- Тест: `tests/test_B06c.py::test_inv_2_cohort_row_uses_significant_mask_in_solution`
- Статус: PASS
- Тест: `tests/test_B06c.py::test_inv_2_cohort_effect_in_output_above_1_366`
- Статус: PASS
- Тест: `tests/test_B06c.py::test_inv_2_markdown_cohort_text_is_honest_and_matches_output`
- Статус: PASS

#### `test_inv_2_cohort_row_uses_significant_mask_in_solution` (PASS)

Код теста:
```python
def test_inv_2_cohort_row_uses_significant_mask_in_solution():
    """INV-2 (код): в ячейке задания 12 (diff_late) маска значимости z_late присвоена имени и
    diff_late[маска]; diff_late.mean() нет."""
    cells = _by_id(_nb())
    hits = [cid for cid, c in cells.items() if c.get("cell_type") == "code" and "diff_late" in _src(c)]
    assert hits == [CELL_RULES], f"ячейки с diff_late: {hits}"
    src = _src(cells[CELL_RULES])
    m = re.search(r"diff_late\[\s*(\w+)\s*\]", src)
    assert m, "нет diff_late[маска]"
    mask = m.group(1)
    assert re.search(rf"\b{mask}\s*=\s*[^\n]*z_late", src), f"маска {mask} не выражена через z_late"
    assert "diff_late.mean()" not in src, "осталось diff_late.mean() (среднее по всем тестам)"
```

Лог:
```
tests/test_B06c.py::test_inv_2_cohort_row_uses_significant_mask_in_solution
 PASSED
```

#### `test_inv_2_cohort_effect_in_output_above_1_366` (PASS)

Код теста:
```python
def test_inv_2_cohort_effect_in_output_above_1_366():
    """INV-2 (вывод): в text/plain cell-077 у «Когорты 8–14 дня, день 14» «Завышение к долгосрочному» > 1.366."""
    cell = _by_id(_nb())[CELL_RULES_OUT]
    plain = "".join(_text(o["data"]["text/plain"]) for o in cell["outputs"]
                    if o.get("output_type") == "execute_result")
    v = _table_value(plain, "Когорты 8–14 дня, день 14", "Завышение к долгосрочному")
    print(f"\nзавышение когорт 8–14 (вывод cell-077): {v}")
    assert v > 1.366, f"завышение {v} не больше 1.366"
```

Лог:
```
tests/test_B06c.py::test_inv_2_cohort_effect_in_output_above_1_366
 
завышение когорт 8–14 (вывод cell-077): 3.028
PASSED
```

#### `test_inv_2_markdown_cohort_text_is_honest_and_matches_output` (PASS)

Код теста:
```python
def test_inv_2_markdown_cohort_text_is_honest_and_matches_output():
    """INV-2 (текст): в П4 нет «почти честны»; в пункте «Когорты дней 8–14» есть «значим» и число
    завышения, совпадающее с выводом cell-077 с точностью до последнего знака текста."""
    nb = _nb()
    md = _md_by_id(nb)
    assert not any("почти честны" in t for t in md.values()), "осталось «почти честны»"
    bullet_starts = [cid for cid, t in md.items() if "* **Когорты дней 8–14**" in t]
    assert bullet_starts == [CELL_COH_MD], f"пункт «Когорты дней 8–14» в ячейках: {bullet_starts}"
    lines = md[CELL_COH_MD].splitlines()
    i = next(k for k, ln in enumerate(lines) if ln.startswith("* **Когорты дней 8–14**"))
    bullet = lines[i]
    assert "значим" in bullet, f"в пункте нет «значим»: {bullet!r}"
    m = re.search(r"завышение\s+(\d+\.\d+)\s+раза", bullet)
    assert m, f"в пункте нет «завышение N.N раза»: {bullet!r}"
    text_val = Decimal(m.group(1))
    out_cell = _by_id(nb)[CELL_RULES_OUT]
    plain = "".join(_text(o["data"]["text/plain"]) for o in out_cell["outputs"]
                    if o.get("output_type") == "execute_result")
    out_val = _table_value(plain, "Когорты 8–14 дня, день 14", "Завышение к долгосрочному")
    rounded = Decimal(str(out_val)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    print(f"\nтекст: {text_val}; вывод: {out_val} → округлено {rounded}")
    assert rounded == text_val, f"текст {text_val} не совпадает с выводом {out_val} (округл. {rounded})"
```

Лог:
```
tests/test_B06c.py::test_inv_2_markdown_cohort_text_is_honest_and_matches_output
 
текст: 3.0; вывод: 3.028 → округлено 3.0
PASSED
```

### INV-3: Ни одно число markdown П4, цитирующее вывод, не устарело (детектор «текст ⊂ выводы» по коммиту f3eda98)
- Тест: `tests/test_B06c.py::test_inv_3_real_commit_no_stale_numbers_head_vs_parent`
- Статус: PASS
- Тест: `tests/test_B06c.py::test_inv_3_fails_on_parent_state_after_rerun`
- Статус: PASS
- Тест: `tests/test_B06c.py::test_inv_3_detector_catches_stale_number_on_synthetic_violation`
- Статус: PASS

#### `test_inv_3_real_commit_no_stale_numbers_head_vs_parent` (PASS)

Код теста:
```python
def test_inv_3_real_commit_no_stale_numbers_head_vs_parent():
    """INV-3 (по коммиту f3eda98): ни одно поддержанное выводами родителя число markdown не осталось
    в тексте, если выводы HEAD его больше не поддерживают; каждое число изменённой ячейки есть в
    выводах HEAD или было в ячейке на родителе."""
    parent = _nb(PARENT)
    head = _nb(COMMIT)
    stale = _stale_violations(parent, head)
    changed = _changed_violations(parent, head)
    print(f"\nчисел на родителе проверено: {sum(len(_tokens(t)) for t in _md_by_id(parent).values())}")
    print(f"устаревших: {stale}\nнеподдержанных в изменённых ячейках: {changed}")
    assert not stale, f"устаревшие числа: {stale}"
    assert not changed, f"числа без вывода: {changed}"
```

Лог:
```
tests/test_B06c.py::test_inv_3_real_commit_no_stale_numbers_head_vs_parent
 
чисел на родителе проверено: 145
устаревших: []
неподдержанных в изменённых ячейках: []
PASSED
```

#### `test_inv_3_fails_on_parent_state_after_rerun` (PASS)

Код теста:
```python
def test_inv_3_fails_on_parent_state_after_rerun():
    """INV-3 (детектор на родителе): текст родителя при перевыполнении даёт устаревшие числа —
    детектор их находит (состояние «до» правки). Это проверка чувствительности, не инвариант HEAD."""
    parent = _nb(PARENT)
    stale = _stale_violations(parent, _parent_after_rerun())
    print(f"\nустаревшие числа на родителе после перевыполнения: {stale}")
    assert stale, "детектор не нашёл устаревших чисел на родителе после перевыполнения"
    cids = {cid for cid, _, _ in stale}
    assert "cell-078" in cids or "cell-087" in cids or "cell-010" in cids, cids
```

Лог:
```
tests/test_B06c.py::test_inv_3_fails_on_parent_state_after_rerun
 
устаревшие числа на родителе после перевыполнения: [('cell-010', '21.8%', 'устаревшее число осталось в тексте'), ('cell-010', '8.3%', 'устаревшее число осталось в тексте'), ('cell-087', '21.8%', 'устаревшее число осталось в тексте')]
PASSED
```

#### `test_inv_3_detector_catches_stale_number_on_synthetic_violation` (PASS)

Код теста:
```python
def test_inv_3_detector_catches_stale_number_on_synthetic_violation():
    """INV-3 (самопроверка детектора): устаревшее «21.8%» в cell-010 (вывод уже 21.9%) детектор ловит;
    выдуманное «7.7%» в изменённой ячейке тоже."""
    parent, head = _nb(PARENT), _nb(COMMIT)
    bad = copy.deepcopy(head)
    cells = _by_id(bad)
    cells["cell-010"]["source"] = _src(cells["cell-010"]).replace("21.9%", "21.8%")
    stale = _stale_violations(parent, bad)
    print(f"\nсинтетическое устаревшее число: {stale}")
    assert any(cid == "cell-010" and num == "21.8%" for cid, num, _ in stale), \
        f"детектор не нашёл устаревшее 21.8% в cell-010: {stale}"
    bad2 = copy.deepcopy(head)
    cells2 = _by_id(bad2)
    cells2["cell-087"]["source"] = _src(cells2["cell-087"]) + " Выдуманная цифра 7.7%."
    changed = _changed_violations(parent, bad2)
    print(f"синтетическое неподдержанное число: {changed}")
    assert any(cid == "cell-087" and num == "7.7%" for cid, num, _ in changed), \
        f"детектор не нашёл 7.7% в cell-087: {changed}"
```

Лог:
```
tests/test_B06c.py::test_inv_3_detector_catches_stale_number_on_synthetic_violation
 
синтетическое устаревшее число: [('cell-010', '21.8%', 'устаревшее число осталось в тексте')]
синтетическое неподдержанное число: [('cell-087', '7.7%', 'нет в выводах HEAD')]
PASSED
```

### INV-4: Тесты B04 по П4 согласованы с новыми выводами (cell-003, cell-058, знаковые числа cell-087 в выводе cell-086)
- Тест: `tests/test_B06c.py::test_inv_4_b04_p4_checks_pass_on_head`
- Статус: PASS
- Тест: `tests/test_B06c.py::test_inv_4_signed_numbers_of_cell_087_are_in_cell_086_output`
- Статус: PASS

#### `test_inv_4_b04_p4_checks_pass_on_head` (PASS)

Код теста:
```python
def test_inv_4_b04_p4_checks_pass_on_head():
    """INV-4: тесты B04 по П4 (INV-6: cell-003 и cell-058/087) проходят на HEAD без правок."""
    b04 = _load_b04()
    b04.test_inv_6_p4_cell_003_legend()
    b04.test_inv_6_p4_cell_058_and_087()
```

Лог:
```
tests/test_B06c.py::test_inv_4_b04_p4_checks_pass_on_head
 PASSED
```

#### `test_inv_4_signed_numbers_of_cell_087_are_in_cell_086_output` (PASS)

Код теста:
```python
def test_inv_4_signed_numbers_of_cell_087_are_in_cell_086_output():
    """INV-4: каждое число со знаком, которое цитирует cell-087, есть в выводе cell-086."""
    cells = _by_id(_nb())
    signed = sorted(set(re.findall(r"[+-]\d+\.\d+", _src(cells[CELL_NUM_MD]))))
    out86 = "\n".join(_out_texts(cells[CELL_BUG_MD]))
    print(f"\nчисла со знаком в cell-087: {signed}")
    assert signed, "в cell-087 нет чисел со знаком"
    missing = [s for s in signed if s not in out86]
    assert not missing, f"нет в выводе cell-086: {missing}"
```

Лог:
```
tests/test_B06c.py::test_inv_4_signed_numbers_of_cell_087_are_in_cell_086_output
 
числа со знаком в cell-087: ['+0.2', '+0.34', '+0.36', '+0.43', '+0.47', '+0.94']
PASSED
```

### INV-5: Код изменён только в шагах 1 и 3; границы коммита; число ячеек; markdown только в числах; сборка сайта
- Тест: `tests/test_B06c.py::test_inv_5_commit_touches_only_allowed_files`
- Статус: PASS
- Тест: `tests/test_B06c.py::test_inv_5_cell_count_and_order_equal_parent`
- Статус: PASS
- Тест: `tests/test_B06c.py::test_inv_5_code_sources_equal_parent_except_054_and_076`
- Статус: PASS
- Тест: `tests/test_B06c.py::test_inv_5_changed_markdown_differs_only_in_numbers_and_cohort_bullet`
- Статус: PASS
- Тест: `tests/test_B06c.py::test_inv_5_build_site_exit_zero`
- Статус: PASS

#### `test_inv_5_commit_touches_only_allowed_files` (PASS)

Код теста:
```python
def test_inv_5_commit_touches_only_allowed_files():
    """INV-5: коммит f3eda98 меняет только разрешённые файлы (ноутбук, спека, отчёты, учётные файлы)."""
    files = [f for f in _git("show", "--name-only", "--format=", COMMIT).splitlines() if f.strip()]
    print(f"\nфайлы коммита: {files}")
    bad = [f for f in files if f not in ALLOWED_FILES and not any(p.match(f) for p in ALLOWED_PATTERNS)]
    assert files and not bad, f"запрещённые файлы: {bad}"
```

Лог:
```
tests/test_B06c.py::test_inv_5_commit_touches_only_allowed_files
 
файлы коммита: ['1. Дизайн и анализ экспериментов/П4. Последовательное тестирование/practice.ipynb', 'reports/coder-B06c.md', 'specs/B06c.md']
PASSED
```

#### `test_inv_5_cell_count_and_order_equal_parent` (PASS)

Код теста:
```python
def test_inv_5_cell_count_and_order_equal_parent():
    p, h = _nb(PARENT), _nb(COMMIT)
    assert len(p["cells"]) == len(h["cells"]), f"{len(p['cells'])} != {len(h['cells'])}"
    assert [_cid(c) for c in p["cells"]] == [_cid(c) for c in h["cells"]]
```

Лог:
```
tests/test_B06c.py::test_inv_5_cell_count_and_order_equal_parent
 PASSED
```

#### `test_inv_5_code_sources_equal_parent_except_054_and_076` (PASS)

Код теста:
```python
def test_inv_5_code_sources_equal_parent_except_054_and_076():
    """INV-5: исходники code-ячеек побайтно равны родителю (включая заготовку cell-053), кроме
    cell-054 (одна строка: .to_numpy() → .to_numpy().copy()) и cell-076 (строки шага 3)."""
    pc, hc = _by_id(_nb(PARENT)), _by_id(_nb(COMMIT))
    changed_code = []
    for cid, c in pc.items():
        if c.get("cell_type") != "code":
            continue
        if _src(c) != _src(hc[cid]):
            changed_code.append(cid)
    print(f"\nизменённые code-ячейки: {sorted(changed_code)}")
    assert set(changed_code) == {CELL_REPLAY, CELL_RULES}, f"лишние правки кода: {changed_code}"
    assert _src(pc["cell-053"]) == _src(hc["cell-053"]), "заготовка cell-053 изменена"

    old = _src(pc[CELL_REPLAY]).splitlines()
    new = _src(hc[CELL_REPLAY]).splitlines()
    assert len(old) == len(new)
    diffs = [(o, n) for o, n in zip(old, new) if o != n]
    assert len(diffs) == 1, f"в cell-054 изменено строк: {len(diffs)}"
    o, n = diffs[0]
    assert o.count(".to_numpy()") == 1 and n == o.replace(".to_numpy()", ".to_numpy().copy()"), (o, n)

    old = _src(pc[CELL_RULES]).splitlines()
    new = _src(hc[CELL_RULES]).splitlines()
    sm = difflib.SequenceMatcher(None, old, new, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        for ln in old[i1:i2]:
            assert "z_late" in ln or "diff_late.mean()" in ln, f"лишняя удалённая строка: {ln!r}"
        for ln in new[j1:j2]:
            assert "sig_late" in ln, f"лишняя добавленная строка: {ln!r}"
```

Лог:
```
tests/test_B06c.py::test_inv_5_code_sources_equal_parent_except_054_and_076
 
изменённые code-ячейки: ['cell-054', 'cell-076']
PASSED
```

#### `test_inv_5_changed_markdown_differs_only_in_numbers_and_cohort_bullet` (PASS)

Код теста:
```python
def test_inv_5_changed_markdown_differs_only_in_numbers_and_cohort_bullet():
    """INV-5: изменённые markdown-ячейки отличаются от родителя только числами и пунктом
    «Когорты дней 8–14»."""
    pm, hm = _md_by_id(_nb(PARENT)), _md_by_id(_nb(COMMIT))
    NUM = re.compile(r"\d+(?:\.\d+)?%?")
    BUL = re.compile(r"(?m)^\* \*\*Когорты дней 8–14\*\*.*$")

    def norm(s):
        return NUM.sub("N", BUL.sub("<КОГОРТЫ>", s))

    changed = sorted(cid for cid in pm if pm[cid] != hm[cid])
    print(f"\nизменённые markdown-ячейки: {changed}")
    assert changed, "markdown не менялся — ожидались числа"
    for cid in changed:
        assert norm(pm[cid]) == norm(hm[cid]), f"{cid}: изменено больше чисел и пункта когорт"
```

Лог:
```
tests/test_B06c.py::test_inv_5_changed_markdown_differs_only_in_numbers_and_cohort_bullet
 
изменённые markdown-ячейки: ['cell-010', 'cell-078', 'cell-087']
PASSED
```

#### `test_inv_5_build_site_exit_zero` (PASS)

Код теста:
```python
def test_inv_5_build_site_exit_zero():
    """INV-5: python site/build_site.py возвращает 0."""
    r = subprocess.run([sys.executable, "site/build_site.py"], cwd=ROOT, capture_output=True, text=True)
    print((r.stdout + r.stderr)[-800:])
    assert r.returncode == 0, f"код возврата {r.returncode}"
```

Лог:
```
tests/test_B06c.py::test_inv_5_build_site_exit_zero
 lessons: 28

PASSED
```

## Ответы на задачи лида (что показано)

- **INV-3 на родителе f3eda98 падает.** Литеральная проверка «родитель как HEAD» бессмысленна: родитель внутренне согласован со своими выводами (`cell-008` 0.218 ↔ «21.8%»). Падение видно на состоянии «текст родителя + выводы HEAD», то есть родитель после перевыполнения в текущем окружении (выводы HEAD совпадают с двумя независимыми прогонами, INV-1). Там детектор находит три устаревших числа: `cell-010` 21.8% и 8.3%, `cell-087` 21.8% — и основной assert INV-3 вернул бы:

```
AssertionError: устаревшие числа: [('cell-010', '21.8%', 'устаревшее число осталось в тексте'), ('cell-010', '8.3%', 'устаревшее число осталось в тексте'), ('cell-087', '21.8%', 'устаревшее число осталось в тексте')]
```

  Этот вывод получен отдельным вызовом тех же функций `tests/test_B06c.py`; тест `test_inv_3_fails_on_parent_state_after_rerun` в полном логе ниже печатает тот же список.

- **Детерминизм INV-1.** Два независимых прогона (оба без `MPLBACKEND`) дают 0 расхождений по stream и text/plain с HEAD и между собой; путь `/tmp/ipykernel_<PID>/` в stderr `cell-077` нормализуется (PID разный у каждого прогона). Картинки 8/8.

- **Проверка «поддержано выводами» для cell-078 вручную** (детектор её не покрывает, см. ниже). Сверка по выводу `cell-077` (HEAD): 0.744 → 74%; 0.756 → +0.76; 3.780 → 3.8; 3.456 → 3.5; 2.581 → 2.6; 1.850 → 1.9; 3.028 → 3.0; 0.159 → 16%. Все совпадают.

## Непокрытые инварианты и ограничения

1. **INV-3, покрытие чисел cell-078 — не закрыто машинно.** Детектор «текст ⊂ выводы» с округлением (число текста считается поддержанным, если какое-то число вывода после округления до точности текста совпадает с ним) на состоянии родителя после перевыполнения ловит 3 из 6 изменённых чисел (cell-010 ×2, cell-087). Не ловятся `75%`, `+0.75`, `1.8`, `1.4`, `3.5`, `2.6`, `3.8` в cell-078: их округлённые значения совпадают с числами других строк таблицы (например, 0.746 даёт 75%). Значит, отсутствие устаревших чисел в cell-078 доказано только ручной сверкой выше. Нужно: детектор, который связывает число текста со строкой и колонкой таблицы вывода (а не с любым числом вывода). Это ограничение детектора, не ошибка кодера: числа cell-078 верны.

2. **INV-5, «pytest tests/ зелёный»** — тест не запускает весь корпус (рекурсия). Проверено командой на текущем корпусе: 2 падения вне файлов B06c (см. Сводку). Пока они есть, эта часть INV-5 не выполнена.

3. **INV-1, картинки** сравниваются только по количеству (8/8), байты не сравниваются, как и велит спека.

4. **INV-1, время.** Исполнение П4 занимает около 2–3 минут (два прогона в одном модуле, 165 с). Тесты помечены `slow`, в `-m "not slow"` не запускаются.

5. **INV-4** импортирует функции `tests/test_B04.py` напрямую. Если тестер B04 переименует их, тест B06c упадёт.

## Полный лог прогона

Команда: `.venv-tests/bin/pytest tests/test_B06c.py -v -s` (из корня репозитория, Python 3.12, pytest 9.2.0, pandas 3.1.1, nbclient 0.11.0). Полный корпус отдельно: `.venv-tests/bin/pytest tests/ -q -m "not slow"`.

```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
cachedir: .pytest_cache
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 16 items

tests/test_B06c.py::test_inv_1_static_replay_gst_has_copy_and_keeps_share_line PASSED
tests/test_B06c.py::test_inv_1_head_executes_without_errors_and_outputs_match_head [IPKernelApp] WARNING | Kernel is running over TCP without encryption. All communication (including code and outputs) is sent in plain text and is susceptible to eavesdropping. Use IPC transport or launch with kernel manager-provisioned CurveZMQ keys to enable transport encryption.

code-ячеек: 55; расхождений: 0; картинок HEAD/прогон: 8/8
PASSED
tests/test_B06c.py::test_inv_1_second_run_is_deterministic [IPKernelApp] WARNING | Kernel is running over TCP without encryption. All communication (including code and outputs) is sent in plain text and is susceptible to eavesdropping. Use IPC transport or launch with kernel manager-provisioned CurveZMQ keys to enable transport encryption.

code-ячеек: 55; расхождений прогон1/прогон2: 0; картинок: 8/8
PASSED
tests/test_B06c.py::test_inv_2_cohort_row_uses_significant_mask_in_solution PASSED
tests/test_B06c.py::test_inv_2_cohort_effect_in_output_above_1_366 
завышение когорт 8–14 (вывод cell-077): 3.028
PASSED
tests/test_B06c.py::test_inv_2_markdown_cohort_text_is_honest_and_matches_output 
текст: 3.0; вывод: 3.028 → округлено 3.0
PASSED
tests/test_B06c.py::test_inv_3_real_commit_no_stale_numbers_head_vs_parent 
чисел на родителе проверено: 145
устаревших: []
неподдержанных в изменённых ячейках: []
PASSED
tests/test_B06c.py::test_inv_3_fails_on_parent_state_after_rerun 
устаревшие числа на родителе после перевыполнения: [('cell-010', '21.8%', 'устаревшее число осталось в тексте'), ('cell-010', '8.3%', 'устаревшее число осталось в тексте'), ('cell-087', '21.8%', 'устаревшее число осталось в тексте')]
PASSED
tests/test_B06c.py::test_inv_3_detector_catches_stale_number_on_synthetic_violation 
синтетическое устаревшее число: [('cell-010', '21.8%', 'устаревшее число осталось в тексте')]
синтетическое неподдержанное число: [('cell-087', '7.7%', 'нет в выводах HEAD')]
PASSED
tests/test_B06c.py::test_inv_4_b04_p4_checks_pass_on_head PASSED
tests/test_B06c.py::test_inv_4_signed_numbers_of_cell_087_are_in_cell_086_output 
числа со знаком в cell-087: ['+0.2', '+0.34', '+0.36', '+0.43', '+0.47', '+0.94']
PASSED
tests/test_B06c.py::test_inv_5_commit_touches_only_allowed_files 
файлы коммита: ['1. Дизайн и анализ экспериментов/П4. Последовательное тестирование/practice.ipynb', 'reports/coder-B06c.md', 'specs/B06c.md']
PASSED
tests/test_B06c.py::test_inv_5_cell_count_and_order_equal_parent PASSED
tests/test_B06c.py::test_inv_5_code_sources_equal_parent_except_054_and_076 
изменённые code-ячейки: ['cell-054', 'cell-076']
PASSED
tests/test_B06c.py::test_inv_5_changed_markdown_differs_only_in_numbers_and_cohort_bullet 
изменённые markdown-ячейки: ['cell-010', 'cell-078', 'cell-087']
PASSED
tests/test_B06c.py::test_inv_5_build_site_exit_zero lessons: 28

PASSED

======================== 16 passed in 89.25s (0:01:29) =========================
```

## Приложение: полный файл `tests/test_B06c.py`

```python
"""Тесты B06c: П4 — воспроизводимость и сравнение когорт 8–14. INV-1…INV-5 из specs/B06c.md.

Объект: `1. Дизайн и анализ экспериментов/П4. Последовательное тестирование/practice.ipynb`.
- Содержимое ноутбука — HEAD (git show HEAD:…), там же выводы для сравнения.
- Что изменил коммит — только по коммиту f3eda98 относительно родителя f3eda98^.
Ноутбук парсится через json.loads (без nbformat); ячейки ищутся по `id`.

INV-1 (исполнение, slow): копия папки семинара (HEAD-версия ноутбука) исполняется через nbclient,
ядро python3 из .venv-tests, сеть заблокирована sitecustomize, MPLBACKEND в окружении НЕ задан
(иначе теряются картинки). Два прогона: первый сравнивается с выводами HEAD, второй — с первым.
Пути `/tmp/ipykernel_<PID>/` в stderr нормализуются. Картинки не сравниваются побайтно, только
их количество.
"""
import copy
import difflib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
C1_NAME = "1. Дизайн и анализ экспериментов"
P4_DIR = f"{C1_NAME}/П4. Последовательное тестирование"
NB = f"{P4_DIR}/practice.ipynb"
COMMIT = "f3eda98"
PARENT = COMMIT + "^"
CELL_REPLAY = "cell-054"     # решение replay_gst (шаг 1)
CELL_RULES = "cell-076"      # решение задания 12, simulate_rules (шаг 3)
CELL_RULES_OUT = "cell-077"  # проверка задания 12 (вывод таблицы)
CELL_COH_MD = "cell-078"     # markdown «Что показывает таблица» (когорты)
CELL_BUG_MD = "cell-086"     # вывод: знаковые числа отмен/конверсии
CELL_NUM_MD = "cell-087"     # markdown: цитирует +0.43 и др.

# Учётные файлы DoD разрешены (как в B05): тесты, отчёты задачи, спека, статус.
ALLOWED_FILES = {NB, "specs/B06c.md", "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md"}
ALLOWED_PATTERNS = (re.compile(r"^tests/.+"), re.compile(r"^reports/.+B06c.*\.md$"))

# ---------------------------------------------------------------- общие хелперы


def _git_bytes(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT,
                          capture_output=True, check=True).stdout


def _git(*args):
    return _git_bytes(*args).decode("utf-8")


def _blob(rev, rel):
    return (ROOT / rel).read_text(encoding="utf-8") if rev is None else _git(
        "show", f"{rev}:{rel}")


def _nb(rev=None):
    return json.loads(_blob(rev, NB))


def _text(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _src(cell):
    return _text(cell.get("source"))


def _cid(cell):
    return cell.get("id") or (cell.get("metadata") or {}).get("id")


def _by_id(nb):
    d = {}
    for c in nb["cells"]:
        cid = _cid(c)
        assert cid not in d, f"дубликат id ячейки: {cid}"
        d[cid] = c
    return d


def _md_by_id(nb):
    return {cid: _src(c) for cid, c in _by_id(nb).items() if c.get("cell_type") == "markdown"}


def _out_texts(cell):
    """stream- и text/plain-выводы ячейки (image/* и html не берём)."""
    parts = []
    for o in cell.get("outputs", []) or []:
        if o.get("output_type") == "stream":
            parts.append(_text(o.get("text")))
        elif "data" in o and "text/plain" in o["data"]:
            parts.append(_text(o["data"]["text/plain"]))
    return parts


# ---------------------------------------------------------------- детектор «текст ⊂ выводы»
# Числа текста: 21.8%, 0.75, 3.0, 74%. Текст пишет числа с округлением до своей точности
# (3.028 → «3.0», 0.744 → «74%»), поэтому число текста «поддержано», если какое-то число выводов
# после умножения на 100 (для процентов) и округления до точности текста совпадает с ним.
TOKEN_RE = re.compile(r"(?<![\d.])(?:\d+\.\d+%?|\d+%)(?!\d)")
OUT_DEC_RE = re.compile(r"(?<![\d.])-?\d+\.\d+(?!\d)")


def _tokens(text):
    out = set()
    for m in TOKEN_RE.finditer(text):
        s = m.group(0)
        pct = s.endswith("%")
        out.add((s.rstrip("%"), pct))
    return out


def _outvals(nb):
    vals = []
    for c in nb["cells"]:
        if c.get("cell_type") != "code":
            continue
        for t in _out_texts(c):
            vals += [Decimal(m.group(0)) for m in OUT_DEC_RE.finditer(t)]
    return vals


def _supported(num, pct, outvals):
    d = Decimal(num)
    q = Decimal(1).scaleb(-(len(num.split(".")[1]) if "." in num else 0))
    target = d.quantize(q)
    for x in outvals:
        y = x * 100 if pct else x
        if y.quantize(q, rounding=ROUND_HALF_UP) == target:
            return True
    return False


def _stale_violations(parent, head):
    """Число в markdown на родителе, поддержанное выводами родителя, но не выводами HEAD,
    на HEAD должно исчезнуть из той же ячейки."""
    po, ho = _outvals(parent), _outvals(head)
    pm, hm = _md_by_id(parent), _md_by_id(head)
    out = []
    for cid in sorted(pm):
        if cid not in hm:
            out.append((cid, "ячейка удалена", ""))
            continue
        htoks = _tokens(hm[cid])
        for num, pct in sorted(_tokens(pm[cid])):
            if (_supported(num, pct, po) and not _supported(num, pct, ho)
                    and (num, pct) in htoks):
                out.append((cid, num + ("%" if pct else ""), "устаревшее число осталось в тексте"))
    return out


def _changed_violations(parent, head):
    """Markdown-ячейка, изменённая коммитом: каждое её число есть в выводах HEAD или было в ячейке."""
    ho = _outvals(head)
    pm, hm = _md_by_id(parent), _md_by_id(head)
    out = []
    for cid in sorted(hm):
        if cid not in pm or pm[cid] == hm[cid]:
            continue
        ptoks = _tokens(pm[cid])
        for num, pct in sorted(_tokens(hm[cid])):
            if (num, pct) in ptoks:
                continue
            if not _supported(num, pct, ho):
                out.append((cid, num + ("%" if pct else ""), "нет в выводах HEAD"))
    return out


# ---------------------------------------------------------------- INV-2 хелпер
def _table_value(text, row_label, col_header):
    """Значение строки row_label в колонке col_header для pandas-таблицы, которую pandas
    разбивает на блоки колонок. Колонка — последняя в своём блоке: берём последнее число строки
    после строки заголовка этой колонки."""
    lines = text.splitlines()
    h = [i for i, ln in enumerate(lines) if col_header in ln]
    assert len(h) == 1, f"заголовок «{col_header}» встречается {len(h)} раз"
    for ln in lines[h[0] + 1:]:
        if ln.startswith(row_label):
            return float(ln.split()[-1])
    raise AssertionError(f"строка «{row_label}» после заголовка «{col_header}» не найдена")


# ---------------------------------------------------------------- INV-1 хелперы (исполнение)
NET_BLOCK_SRC = r'''
import socket as _s
_LOOP = ("127.0.0.1", "localhost", "::1")
_orig_connect = _s.socket.connect
def _connect(self, addr):
    host = addr[0] if isinstance(addr, tuple) else addr
    if isinstance(host, str) and host in _LOOP:
        return _orig_connect(self, addr)
    raise OSError("сеть заблокирована в тесте B06c")
def _connect_ex(self, addr):
    raise OSError("сеть заблокирована в тесте B06c")
_s.socket.connect = _connect
_s.socket.connect_ex = _connect_ex
'''

PID_RE = re.compile(r"/tmp/ipykernel_\d+/")


def _norm(s):
    return PID_RE.sub("/tmp/ipykernel_<PID>/", s)


def _cell_outputs(cell):
    stdout, stderr, plain, imgs = [], [], [], 0
    for o in cell.get("outputs", []) or []:
        t = o.get("output_type")
        if t == "stream":
            (stderr if o.get("name") == "stderr" else stdout).append(_text(o.get("text")))
        elif t in ("execute_result", "display_data"):
            d = o.get("data", {}) or {}
            if "text/plain" in d:
                plain.append(_norm(_text(d["text/plain"])))
            imgs += sum(1 for k in d if k.startswith("image/"))
        elif t == "error":
            plain.append("ERROR " + str(o.get("ename", "")))
    return {"stdout": _norm("".join(stdout)), "stderr": _norm("".join(stderr)),
            "plain": plain, "imgs": imgs}


def _execute_head_copy(base: Path):
    """Копия папки семинара с HEAD-версией ноутбука, исполнение через nbclient. Без MPLBACKEND."""
    import nbformat
    from nbclient import NotebookClient

    assert ".venv-tests" in sys.executable, f"тест должен идти из .venv-tests: {sys.executable}"
    work = base / "p4"
    shutil.copytree(ROOT / P4_DIR, work)
    (work / "practice.ipynb").write_bytes(_git_bytes("show", f"HEAD:{NB}"))
    netdir = base / "netblock"
    netdir.mkdir()
    (netdir / "sitecustomize.py").write_text(NET_BLOCK_SRC, encoding="utf-8")
    nb = nbformat.read(work / "practice.ipynb", 4)

    saved = {k: os.environ.get(k) for k in ("PYTHONPATH", "PATH", "MPLBACKEND")}
    os.environ.pop("MPLBACKEND", None)  # без Agg: иначе inline-картинки не пишутся
    os.environ["PYTHONPATH"] = str(netdir)
    os.environ["PATH"] = os.path.dirname(sys.executable) + os.pathsep + os.environ.get("PATH", "")
    try:
        assert "MPLBACKEND" not in os.environ
        client = NotebookClient(nb, timeout=900, kernel_name="python3", allow_errors=False,
                                resources={"metadata": {"path": str(work)}})
        client.execute()
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    return nb


@pytest.fixture(scope="module")
def run_a(tmp_path_factory):
    return _execute_head_copy(tmp_path_factory.mktemp("b06c_run_a"))


@pytest.fixture(scope="module")
def run_b(tmp_path_factory):
    return _execute_head_copy(tmp_path_factory.mktemp("b06c_run_b"))


def _compare_runs(ref_cells, run_nb_cells):
    """Сравнивает выводы code-ячеек по id. Возвращает (число code-ячеек, список расхождений, картинки)."""
    run_by = {_cid(c): c for c in run_nb_cells}
    mism, n_code, imgs_ref, imgs_run = [], 0, 0, 0
    for c_ref in ref_cells:
        if c_ref.get("cell_type") != "code":
            continue
        n_code += 1
        cid = _cid(c_ref)
        a = _cell_outputs(c_ref)
        b = _cell_outputs(run_by[cid])
        imgs_ref += a["imgs"]
        imgs_run += b["imgs"]
        for key in ("stdout", "stderr", "plain"):
            if a[key] != b[key]:
                mism.append((cid, key, a[key], b[key]))
    return n_code, mism, (imgs_ref, imgs_run)


def _fmt(mism):
    lines = []
    for cid, key, a, b in mism[:5]:
        lines.append(f"{cid} [{key}]\n  HEAD: {str(a)[:400]!r}\n  RUN : {str(b)[:400]!r}")
    return "\n".join(lines)


# ---------------------------------------------------------------- INV-1
def test_inv_1_static_replay_gst_has_copy_and_keeps_share_line():
    """INV-1 (исходник): в replay_gst (cell-054) есть .to_numpy().copy(), строка share[-1] = 1.0 сохранена."""
    src = _src(_by_id(_nb())[CELL_REPLAY])
    m = re.search(r"def replay_gst\(.*?(?=\ndef |\Z)", src, re.S)
    assert m, "в cell-054 нет def replay_gst"
    body = m.group(0)
    assert ".to_numpy().copy()" in body or "copy=True" in body, "нет copy() в replay_gst"
    assert "share[-1] = 1.0" in body, "строка share[-1] = 1.0 удалена"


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
    assert not mism, f"расхождения с HEAD ({len(mism)}):\n" + _fmt(mism)


@pytest.mark.slow
def test_inv_1_second_run_is_deterministic(run_a, run_b):
    """INV-1 (детерминизм, slow): второй независимый прогон даёт те же stream- и text/plain-выводы,
    что и первый (пути ipykernel нормализованы)."""
    cb = run_b.cells
    n_code, mism, (ia, ib) = _compare_runs(run_a.cells, cb)
    print(f"\ncode-ячеек: {n_code}; расхождений прогон1/прогон2: {len(mism)}; картинок: {ia}/{ib}")
    assert not mism, f"прогоны различаются ({len(mism)}):\n" + _fmt(mism)
    assert ia == ib and ia > 0


# ---------------------------------------------------------------- INV-2
def test_inv_2_cohort_row_uses_significant_mask_in_solution():
    """INV-2 (код): в ячейке задания 12 (diff_late) маска значимости z_late присвоена имени и
    diff_late[маска]; diff_late.mean() нет."""
    cells = _by_id(_nb())
    hits = [cid for cid, c in cells.items() if c.get("cell_type") == "code" and "diff_late" in _src(c)]
    assert hits == [CELL_RULES], f"ячейки с diff_late: {hits}"
    src = _src(cells[CELL_RULES])
    m = re.search(r"diff_late\[\s*(\w+)\s*\]", src)
    assert m, "нет diff_late[маска]"
    mask = m.group(1)
    assert re.search(rf"\b{mask}\s*=\s*[^\n]*z_late", src), f"маска {mask} не выражена через z_late"
    assert "diff_late.mean()" not in src, "осталось diff_late.mean() (среднее по всем тестам)"


def test_inv_2_cohort_effect_in_output_above_1_366():
    """INV-2 (вывод): в text/plain cell-077 у «Когорты 8–14 дня, день 14» «Завышение к долгосрочному» > 1.366."""
    cell = _by_id(_nb())[CELL_RULES_OUT]
    plain = "".join(_text(o["data"]["text/plain"]) for o in cell["outputs"]
                    if o.get("output_type") == "execute_result")
    v = _table_value(plain, "Когорты 8–14 дня, день 14", "Завышение к долгосрочному")
    print(f"\nзавышение когорт 8–14 (вывод cell-077): {v}")
    assert v > 1.366, f"завышение {v} не больше 1.366"


def test_inv_2_markdown_cohort_text_is_honest_and_matches_output():
    """INV-2 (текст): в П4 нет «почти честны»; в пункте «Когорты дней 8–14» есть «значим» и число
    завышения, совпадающее с выводом cell-077 с точностью до последнего знака текста."""
    nb = _nb()
    md = _md_by_id(nb)
    assert not any("почти честны" in t for t in md.values()), "осталось «почти честны»"
    bullet_starts = [cid for cid, t in md.items() if "* **Когорты дней 8–14**" in t]
    assert bullet_starts == [CELL_COH_MD], f"пункт «Когорты дней 8–14» в ячейках: {bullet_starts}"
    lines = md[CELL_COH_MD].splitlines()
    i = next(k for k, ln in enumerate(lines) if ln.startswith("* **Когорты дней 8–14**"))
    bullet = lines[i]
    assert "значим" in bullet, f"в пункте нет «значим»: {bullet!r}"
    m = re.search(r"завышение\s+(\d+\.\d+)\s+раза", bullet)
    assert m, f"в пункте нет «завышение N.N раза»: {bullet!r}"
    text_val = Decimal(m.group(1))
    out_cell = _by_id(nb)[CELL_RULES_OUT]
    plain = "".join(_text(o["data"]["text/plain"]) for o in out_cell["outputs"]
                    if o.get("output_type") == "execute_result")
    out_val = _table_value(plain, "Когорты 8–14 дня, день 14", "Завышение к долгосрочному")
    rounded = Decimal(str(out_val)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    print(f"\nтекст: {text_val}; вывод: {out_val} → округлено {rounded}")
    assert rounded == text_val, f"текст {text_val} не совпадает с выводом {out_val} (округл. {rounded})"


# ---------------------------------------------------------------- INV-3
def test_inv_3_real_commit_no_stale_numbers_head_vs_parent():
    """INV-3 (по коммиту f3eda98): ни одно поддержанное выводами родителя число markdown не осталось
    в тексте, если выводы HEAD его больше не поддерживают; каждое число изменённой ячейки есть в
    выводах HEAD или было в ячейке на родителе."""
    parent = _nb(PARENT)
    head = _nb(COMMIT)
    stale = _stale_violations(parent, head)
    changed = _changed_violations(parent, head)
    print(f"\nчисел на родителе проверено: {sum(len(_tokens(t)) for t in _md_by_id(parent).values())}")
    print(f"устаревших: {stale}\nнеподдержанных в изменённых ячейках: {changed}")
    assert not stale, f"устаревшие числа: {stale}"
    assert not changed, f"числа без вывода: {changed}"


def _parent_after_rerun():
    """Состояние родителя f3eda98^ после перевыполнения П4: текст родителя, выводы HEAD.
    Выводы HEAD совпадают с выводами двух независимых прогонов (INV-1), поэтому это точная модель
    «ноутбук родителя, перевыполненный в текущем окружении»."""
    st = copy.deepcopy(_nb(PARENT))
    hc = _by_id(_nb(COMMIT))
    for c in st["cells"]:
        if c.get("cell_type") == "code":
            c["outputs"] = copy.deepcopy(hc[_cid(c)].get("outputs", []))
    return st


def test_inv_3_fails_on_parent_state_after_rerun():
    """INV-3 (детектор на родителе): текст родителя при перевыполнении даёт устаревшие числа —
    детектор их находит (состояние «до» правки). Это проверка чувствительности, не инвариант HEAD."""
    parent = _nb(PARENT)
    stale = _stale_violations(parent, _parent_after_rerun())
    print(f"\nустаревшие числа на родителе после перевыполнения: {stale}")
    assert stale, "детектор не нашёл устаревших чисел на родителе после перевыполнения"
    cids = {cid for cid, _, _ in stale}
    assert "cell-078" in cids or "cell-087" in cids or "cell-010" in cids, cids


def test_inv_3_detector_catches_stale_number_on_synthetic_violation():
    """INV-3 (самопроверка детектора): устаревшее «21.8%» в cell-010 (вывод уже 21.9%) детектор ловит;
    выдуманное «7.7%» в изменённой ячейке тоже."""
    parent, head = _nb(PARENT), _nb(COMMIT)
    bad = copy.deepcopy(head)
    cells = _by_id(bad)
    cells["cell-010"]["source"] = _src(cells["cell-010"]).replace("21.9%", "21.8%")
    stale = _stale_violations(parent, bad)
    print(f"\nсинтетическое устаревшее число: {stale}")
    assert any(cid == "cell-010" and num == "21.8%" for cid, num, _ in stale), \
        f"детектор не нашёл устаревшее 21.8% в cell-010: {stale}"
    bad2 = copy.deepcopy(head)
    cells2 = _by_id(bad2)
    cells2["cell-087"]["source"] = _src(cells2["cell-087"]) + " Выдуманная цифра 7.7%."
    changed = _changed_violations(parent, bad2)
    print(f"синтетическое неподдержанное число: {changed}")
    assert any(cid == "cell-087" and num == "7.7%" for cid, num, _ in changed), \
        f"детектор не нашёл 7.7% в cell-087: {changed}"


# ---------------------------------------------------------------- INV-4
def _load_b04():
    spec = importlib.util.spec_from_file_location("b04_for_b06c", ROOT / "tests" / "test_B04.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_inv_4_b04_p4_checks_pass_on_head():
    """INV-4: тесты B04 по П4 (INV-6: cell-003 и cell-058/087) проходят на HEAD без правок."""
    b04 = _load_b04()
    b04.test_inv_6_p4_cell_003_legend()
    b04.test_inv_6_p4_cell_058_and_087()


def test_inv_4_signed_numbers_of_cell_087_are_in_cell_086_output():
    """INV-4: каждое число со знаком, которое цитирует cell-087, есть в выводе cell-086."""
    cells = _by_id(_nb())
    signed = sorted(set(re.findall(r"[+-]\d+\.\d+", _src(cells[CELL_NUM_MD]))))
    out86 = "\n".join(_out_texts(cells[CELL_BUG_MD]))
    print(f"\nчисла со знаком в cell-087: {signed}")
    assert signed, "в cell-087 нет чисел со знаком"
    missing = [s for s in signed if s not in out86]
    assert not missing, f"нет в выводе cell-086: {missing}"


# ---------------------------------------------------------------- INV-5
def test_inv_5_commit_touches_only_allowed_files():
    """INV-5: коммит f3eda98 меняет только разрешённые файлы (ноутбук, спека, отчёты, учётные файлы)."""
    files = [f for f in _git("show", "--name-only", "--format=", COMMIT).splitlines() if f.strip()]
    print(f"\nфайлы коммита: {files}")
    bad = [f for f in files if f not in ALLOWED_FILES and not any(p.match(f) for p in ALLOWED_PATTERNS)]
    assert files and not bad, f"запрещённые файлы: {bad}"


def test_inv_5_cell_count_and_order_equal_parent():
    p, h = _nb(PARENT), _nb(COMMIT)
    assert len(p["cells"]) == len(h["cells"]), f"{len(p['cells'])} != {len(h['cells'])}"
    assert [_cid(c) for c in p["cells"]] == [_cid(c) for c in h["cells"]]


def test_inv_5_code_sources_equal_parent_except_054_and_076():
    """INV-5: исходники code-ячеек побайтно равны родителю (включая заготовку cell-053), кроме
    cell-054 (одна строка: .to_numpy() → .to_numpy().copy()) и cell-076 (строки шага 3)."""
    pc, hc = _by_id(_nb(PARENT)), _by_id(_nb(COMMIT))
    changed_code = []
    for cid, c in pc.items():
        if c.get("cell_type") != "code":
            continue
        if _src(c) != _src(hc[cid]):
            changed_code.append(cid)
    print(f"\nизменённые code-ячейки: {sorted(changed_code)}")
    assert set(changed_code) == {CELL_REPLAY, CELL_RULES}, f"лишние правки кода: {changed_code}"
    assert _src(pc["cell-053"]) == _src(hc["cell-053"]), "заготовка cell-053 изменена"

    old = _src(pc[CELL_REPLAY]).splitlines()
    new = _src(hc[CELL_REPLAY]).splitlines()
    assert len(old) == len(new)
    diffs = [(o, n) for o, n in zip(old, new) if o != n]
    assert len(diffs) == 1, f"в cell-054 изменено строк: {len(diffs)}"
    o, n = diffs[0]
    assert o.count(".to_numpy()") == 1 and n == o.replace(".to_numpy()", ".to_numpy().copy()"), (o, n)

    old = _src(pc[CELL_RULES]).splitlines()
    new = _src(hc[CELL_RULES]).splitlines()
    sm = difflib.SequenceMatcher(None, old, new, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        for ln in old[i1:i2]:
            assert "z_late" in ln or "diff_late.mean()" in ln, f"лишняя удалённая строка: {ln!r}"
        for ln in new[j1:j2]:
            assert "sig_late" in ln, f"лишняя добавленная строка: {ln!r}"


def test_inv_5_changed_markdown_differs_only_in_numbers_and_cohort_bullet():
    """INV-5: изменённые markdown-ячейки отличаются от родителя только числами и пунктом
    «Когорты дней 8–14»."""
    pm, hm = _md_by_id(_nb(PARENT)), _md_by_id(_nb(COMMIT))
    NUM = re.compile(r"\d+(?:\.\d+)?%?")
    BUL = re.compile(r"(?m)^\* \*\*Когорты дней 8–14\*\*.*$")

    def norm(s):
        return NUM.sub("N", BUL.sub("<КОГОРТЫ>", s))

    changed = sorted(cid for cid in pm if pm[cid] != hm[cid])
    print(f"\nизменённые markdown-ячейки: {changed}")
    assert changed, "markdown не менялся — ожидались числа"
    for cid in changed:
        assert norm(pm[cid]) == norm(hm[cid]), f"{cid}: изменено больше чисел и пункта когорт"


def test_inv_5_build_site_exit_zero():
    """INV-5: python site/build_site.py возвращает 0."""
    r = subprocess.run([sys.executable, "site/build_site.py"], cwd=ROOT, capture_output=True, text=True)
    print((r.stdout + r.stderr)[-800:])
    assert r.returncode == 0, f"код возврата {r.returncode}"
```
