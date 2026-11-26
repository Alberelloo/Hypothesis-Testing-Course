# Тест-отчёт B03

## Сводка
- Инвариантов в спеке: 7 (INV-1…INV-7)
- Покрыто тестами: 7 из 7 (18 тестов `tests/test_B03.py`; INV-7 дополнен проверкой границ файлов из раздела «Границы»)
- Прошло / упало: 18 / 0 (запуск `.venv-tests/bin/pytest tests/test_B03.py -v`)
- Полный корпус `.venv-tests/bin/pytest tests/ -q`: 580 passed, 2 skipped (skip в `tests/test_B01.py:234` и `:328`, не B03)
- Вердикт тестера: ALL_PASS

Примечания к реализации проверок (спека оставляет выбор):
- INV-3: детектор находит 24 ссылки вперёд, не 20 из спеки. Лишние две (03→09 и 06→09) — реальные ссылки по URL (`[09](…/09. Последовательное…)` в 03 и `[лекции про последовательное тестирование](…/09. …)` в 06), у обеих маркер стоит. Тест известных пар проверяет, что известные из спеки ссылки входят в найденное (подмножество), а не равенство.
- INV-3: ссылки (a) с `](URL)` на `2. Causal Inference` пропускаются; окно «Курс II» — 20 символов перед совпадением.
- INV-7: «разница слов» = сумма `max(i2-i1, j2-j1)` по не-equal опкодам difflib. Список INV7-ALLOW в ADR 0004 пуст, исключений нет.
- INV-6: тест запускает `pytest tests/test_B01.py tests/test_B02.py` и `site/build_site.py` через `sys.executable` (venv).

## По инвариантам

### INV-1: порядок в README курса и PLAN.md один и тот же, полный и верный
- Тест: `tests/test_B03.py::test_inv_1_readme_order_matches_canon`
- Тест: `tests/test_B03.py::test_inv_1_plan_matches_readme`
- Тест: `tests/test_B03.py::test_inv_1_sequence_is_permutation_of_corpus`
- Тест: `tests/test_B03.py::test_inv_1_section_before_theory_block`
- Статус: PASS (test_inv_1_readme_order_matches_canon), PASS (test_inv_1_plan_matches_readme), PASS (test_inv_1_sequence_is_permutation_of_corpus), PASS (test_inv_1_section_before_theory_block)
- Код теста `test_inv_1_readme_order_matches_canon`:
```python
def test_inv_1_readme_order_matches_canon():
    """INV-1: README курса содержит M1…M7 с эталонными номерами и названиями."""
    parsed = parse_order_section(read_text(COURSE_README))
    assert parsed is not None, "в README курса нет раздела «## Порядок прохождения»"
    bad = [(m, s) for m, _, _, s in parsed if not SEQ_RE.match(s)]
    assert not bad, f"строка последовательности не по формату: {bad}"
    assert order_from(parsed) == ORDER_EXPECTED, (
        f"README: {order_from(parsed)}\nэталон: {ORDER_EXPECTED}"
    )
```
- Лог `test_inv_1_readme_order_matches_canon`:
```
tests/test_B03.py::test_inv_1_readme_order_matches_canon PASSED
```
- Код теста `test_inv_1_plan_matches_readme`:
```python
def test_inv_1_plan_matches_readme():
    """INV-1: PLAN.md (раздел Курса I) содержит тот же порядок, что README курса."""
    plan_text = read_text(PLAN)
    parsed = parse_order_section(plan_text, after_h1="# Курс I")
    assert parsed is not None, "в PLAN.md внутри «# Курс I» нет раздела «## Порядок прохождения»"
    assert order_from(parsed) == ORDER_EXPECTED, (
        f"PLAN: {order_from(parsed)}\nэталон: {ORDER_EXPECTED}"
    )
    readme_parsed = parse_order_section(read_text(COURSE_README))
    assert order_from(parsed) == order_from(readme_parsed), "PLAN.md и README курса расходятся"
```
- Лог `test_inv_1_plan_matches_readme`:
```
tests/test_B03.py::test_inv_1_plan_matches_readme PASSED
```
- Код теста `test_inv_1_sequence_is_permutation_of_corpus`:
```python
def test_inv_1_sequence_is_permutation_of_corpus():
    """INV-1: конкатенация номеров — перестановка 21 номера корпуса, без повторов."""
    assert len(CORPUS) == 21, f"в корпусе {len(CORPUS)} папок, ожидалось 21: {sorted(CORPUS)}"
    flat = [n for _, _, nums in order_from(parse_order_section(read_text(COURSE_README))) for n in nums]
    assert len(flat) == len(set(flat)), f"повторы в порядке: {flat}"
    assert sorted(flat) == sorted(CORPUS), f"порядок {sorted(flat)} != корпус {sorted(CORPUS)}"
```
- Лог `test_inv_1_sequence_is_permutation_of_corpus`:
```
tests/test_B03.py::test_inv_1_sequence_is_permutation_of_corpus PASSED
```
- Код теста `test_inv_1_section_before_theory_block`:
```python
def test_inv_1_section_before_theory_block():
    """INV-1: раздел «Порядок прохождения» стоит раньше «## Теоретический блок» (README и PLAN)."""
    readme = read_text(COURSE_README).split("\n")
    i_order = readme.index("## Порядок прохождения")
    i_theory = readme.index("## Теоретический блок")
    assert i_order < i_theory, "в README курса раздел стоит после «## Теоретический блок»"
    plan_text = read_text(PLAN)
    lines = plan_text.split("\n")
    c1 = next(i for i, l in enumerate(lines) if l.startswith("# Курс I"))
    o = next(i for i in range(c1, len(lines)) if lines[i] == "## Порядок прохождения")
    t = next(i for i in range(c1, len(lines)) if lines[i] == "## Теоретический блок")
    assert o < t, "в PLAN.md раздел стоит после «## Теоретический блок» Курса I"
```
- Лог `test_inv_1_section_before_theory_block`:
```
tests/test_B03.py::test_inv_1_section_before_theory_block PASSED
```

### INV-2: семинары внутри модулей
- Тест: `tests/test_B03.py::test_inv_2_seminar_last_and_at_most_one_per_module`
- Тест: `tests/test_B03.py::test_inv_2_lecture_follows_each_seminar_and_none_after_15`
- Статус: PASS (test_inv_2_seminar_last_and_at_most_one_per_module), PASS (test_inv_2_lecture_follows_each_seminar_and_none_after_15)
- Код теста `test_inv_2_seminar_last_and_at_most_one_per_module`:
```python
def test_inv_2_seminar_last_and_at_most_one_per_module():
    """INV-2: каждый из П1–П4 последний в своём модуле; в модуле не больше одного семинара."""
    problems = []
    for mod, _, nums in ORDER_EXPECTED:
        sem = [i for i, n in enumerate(nums) if n.startswith("П")]
        if len(sem) > 1:
            problems.append(f"{mod}: больше одного семинара {[nums[i] for i in sem]}")
        for i in sem:
            if i != len(nums) - 1:
                problems.append(f"{mod}: семинар {nums[i]} не последний в модуле: {nums}")
    parsed = order_from(parse_order_section(read_text(COURSE_README)))
    for mod, _, nums in parsed:
        sem = [n for n in nums if n.startswith("П")]
        if len(sem) > 1:
            problems.append(f"README {mod}: больше одного семинара {sem}")
        for n in sem:
            if nums[-1] != n:
                problems.append(f"README {mod}: семинар {n} не последний: {nums}")
    for s in SEMINARS:
        assert s in FLAT_EXPECTED, f"{s} отсутствует в порядке"
    assert not problems, "\n".join(problems)
```
- Лог `test_inv_2_seminar_last_and_at_most_one_per_module`:
```
tests/test_B03.py::test_inv_2_seminar_last_and_at_most_one_per_module PASSED
```
- Код теста `test_inv_2_lecture_follows_each_seminar_and_none_after_15`:
```python
def test_inv_2_lecture_follows_each_seminar_and_none_after_15():
    """INV-2: за каждым семинаром (кроме последнего элемента порядка) следует лекция;
    ни один семинар не стоит после 15."""
    parsed = order_from(parse_order_section(read_text(COURSE_README)))
    flat = [n for _, _, nums in parsed for n in nums]
    problems = []
    for i, n in enumerate(flat):
        if n.startswith("П") and i != len(flat) - 1:
            nxt = flat[i + 1]
            if nxt.startswith("П"):
                problems.append(f"после {n} идёт семинар {nxt}")
    pos15 = flat.index("15") + 1
    late = [n for n in flat if n.startswith("П") and flat.index(n) + 1 > pos15]
    assert not problems, "\n".join(problems)
    assert not late, f"семинары после 15: {late}"
```
- Лог `test_inv_2_lecture_follows_each_seminar_and_none_after_15`:
```
tests/test_B03.py::test_inv_2_lecture_follows_each_seminar_and_none_after_15 PASSED
```

### INV-3: у каждой ссылки вперёд есть маркер «позже в курсе»
- Тест: `tests/test_B03.py::test_inv_3_every_forward_link_has_marker`
- Тест: `tests/test_B03.py::test_inv_3_detector_finds_known_forward_links`
- Статус: PASS (test_inv_3_every_forward_link_has_marker), PASS (test_inv_3_detector_finds_known_forward_links)
- Число ссылок вперёд (вывод `-s`): 24 (требование ≥ 15).
- Код теста `test_inv_3_every_forward_link_has_marker`:
```python
def test_inv_3_every_forward_link_has_marker():
    """INV-3: у каждой ссылки вперёд (pos(Y) > pos(X)) в markdown-ячейках стоит маркер
    «позже в курсе» в text[end:end+40]. Ссылок вперёд не меньше 15."""
    failures = []
    forward = []
    for num in ALL_NUMS:
        nb = load_nb(notebook_path(num))
        for ci, cell in enumerate(nb["cells"]):
            if cell.get("cell_type") != "markdown":
                continue
            text = cell_text(cell)
            for end, (y, start) in sorted(find_forward_candidates(text, num).items()):
                if y == num or y not in POS or num not in POS:
                    continue
                if POS[y] <= POS[num]:
                    continue
                forward.append((num, y))
                if MARKER not in text[end:end + 40]:
                    ctx = text[max(0, start - 40):end + 40].replace("\n", " ")
                    failures.append(f"X={num} Y={y} cell={ci}: нет маркера; контекст: «{ctx}»")
    print(f"\nссылок вперёд найдено: {len(forward)}")
    print("пары (X→Y):", sorted(set(forward)))
    assert len(forward) >= 15, f"ссылок вперёд {len(forward)} < 15: детектор, возможно, не работает"
    assert not failures, f"ссылок вперёд без маркера: {len(failures)}\n" + "\n".join(failures)
```
- Лог `test_inv_3_every_forward_link_has_marker`:
```
tests/test_B03.py::test_inv_3_every_forward_link_has_marker 
ссылок вперёд найдено: 24
пары (X→Y): [('01', 'П1'), ('02', '05'), ('02', '09'), ('02', '11'), ('02', '12'), ('02', 'П1'), ('02', 'П2'), ('03', '09'), ('03', 'П4'), ('05', '09'), ('06', '09'), ('07', '05'), ('07', '09'), ('07', '13'), ('12', '15'), ('П1', '05')]
PASSED
```
- Код теста `test_inv_3_detector_finds_known_forward_links`:
```python
def test_inv_3_detector_finds_known_forward_links():
    """INV-3 (защита детектора): все известные из спеки ссылки вперёд найдены."""
    found = set()
    for num in ALL_NUMS:
        nb = load_nb(notebook_path(num))
        for cell in nb["cells"]:
            if cell.get("cell_type") == "markdown":
                for _, (y, _) in find_forward_candidates(cell_text(cell), num).items():
                    if POS.get(y, 0) > POS[num]:
                        found.add((num, y))
    missing = KNOWN_FORWARD - found
    assert not missing, f"известные ссылки вперёд не найдены детектором: {sorted(missing)}"
```
- Лог `test_inv_3_detector_finds_known_forward_links`:
```
tests/test_B03.py::test_inv_3_detector_finds_known_forward_links PASSED
```

### INV-4: «Опирается на» только назад; набор совпадает с эталоном
- Тест: `tests/test_B03.py::test_inv_4_deps_only_backward_and_match_expected`
- Статус: PASS (test_inv_4_deps_only_backward_and_match_expected)
- Код теста `test_inv_4_deps_only_backward_and_match_expected`:
```python
def test_inv_4_deps_only_backward_and_match_expected():
    """INV-4: «Опирается на» только назад (pos(dep) < pos(self)); набор зависимостей
    совпадает с эталоном из спеки. Лекции без поля проходят."""
    problems = []
    seen = {}
    for num in ALL_NUMS:
        text = read_text(CORPUS[num] / "README.md")
        m = DEPS_RE.search(text)
        if not m:
            continue
        deps = [d.strip() for d in m.group(1).split(",") if d.strip()]
        seen[num] = set(deps)
        for d in deps:
            if d not in CORPUS:
                problems.append(f"{num}: зависимость {d} не из корпуса")
            elif POS[d] >= POS[num]:
                problems.append(f"{num}: зависимость {d} не раньше занятия")
    for num, exp in DEPS_EXPECTED.items():
        assert seen.get(num) == exp, f"{num}: «Опирается на» {seen.get(num)} != эталон {exp}"
    assert not problems, "\n".join(problems)
```
- Лог `test_inv_4_deps_only_backward_and_match_expected`:
```
tests/test_B03.py::test_inv_4_deps_only_backward_and_match_expected PASSED
```

### INV-5: карта номеров docs/NUMBERING.md
- Тест: `tests/test_B03.py::test_inv_5_numbering_table_has_21_rows_and_old_numbers`
- Тест: `tests/test_B03.py::test_inv_5_module_position_folder_and_order`
- Тест: `tests/test_B03.py::test_inv_5_course_readme_links_numbering`
- Статус: PASS (test_inv_5_numbering_table_has_21_rows_and_old_numbers), PASS (test_inv_5_module_position_folder_and_order), PASS (test_inv_5_course_readme_links_numbering)
- Код теста `test_inv_5_numbering_table_has_21_rows_and_old_numbers`:
```python
def test_inv_5_numbering_table_has_21_rows_and_old_numbers():
    """INV-5: docs/NUMBERING.md — таблица из 21 строки; «Старый номер» совпадает с эталоном."""
    rows = _numbering_rows()
    assert len(rows) == 21, f"строк данных {len(rows)}, ожидалось 21"
    got = {r[1]: r[0] for r in rows}
    assert set(got) == set(CORPUS), f"«Номер сейчас» {sorted(got)} != корпус {sorted(CORPUS)}"
    mismatch = {n: (got[n], OLD_NUMBER_EXPECTED[n]) for n in CORPUS if got[n] != OLD_NUMBER_EXPECTED[n]}
    assert not mismatch, f"«Старый номер» расходится с эталоном (факт, эталон): {mismatch}"
```
- Лог `test_inv_5_numbering_table_has_21_rows_and_old_numbers`:
```
tests/test_B03.py::test_inv_5_numbering_table_has_21_rows_and_old_numbers PASSED
```
- Код теста `test_inv_5_module_position_folder_and_order`:
```python
def test_inv_5_module_position_folder_and_order():
    """INV-5: «Модуль» и «Позиция» совпадают с INV-1; «Папка» существует и начинается с номера;
    строки идут по возрастанию позиции."""
    rows = _numbering_rows()
    problems = []
    positions = []
    for r in rows:
        old, num, mod, pos, folder = r
        folder_name = folder.strip("`")
        if num not in CORPUS:
            problems.append(f"{num}: нет в корпусе")
            continue
        if MODULE_OF.get(num) != mod:
            problems.append(f"{num}: модуль {mod} != {MODULE_OF.get(num)}")
        if str(POS[num]) != pos:
            problems.append(f"{num}: позиция {pos} != {POS[num]}")
        if CORPUS[num].name != folder_name:
            problems.append(f"{num}: папка «{folder_name}» != «{CORPUS[num].name}»")
        if not (COURSE / folder_name).is_dir():
            problems.append(f"{num}: папки «{folder_name}» нет")
        positions.append(int(pos))
    assert positions == sorted(positions) and positions == list(range(1, 22)), (
        f"позиции не 1…21 по возрастанию: {positions}"
    )
    assert not problems, "\n".join(problems)
```
- Лог `test_inv_5_module_position_folder_and_order`:
```
tests/test_B03.py::test_inv_5_module_position_folder_and_order PASSED
```
- Код теста `test_inv_5_course_readme_links_numbering`:
```python
def test_inv_5_course_readme_links_numbering():
    """INV-5: в README курса есть ссылка на docs/NUMBERING.md."""
    assert "docs/NUMBERING.md" in read_text(COURSE_README), "в README курса нет ссылки на docs/NUMBERING.md"
```
- Лог `test_inv_5_course_readme_links_numbering`:
```
tests/test_B03.py::test_inv_5_course_readme_links_numbering PASSED
```

### INV-6: регрессия B01/B02, сборка сайта, корневой README, ADR 0004
- Тест: `tests/test_B03.py::test_inv_6_b01_b02_green`
- Тест: `tests/test_B03.py::test_inv_6_build_site_exit_zero`
- Тест: `tests/test_B03.py::test_inv_6_root_readme_pointer_without_sequence`
- Тест: `tests/test_B03.py::test_inv_6_adr_0004_exists_with_required_terms`
- Статус: PASS (test_inv_6_b01_b02_green), PASS (test_inv_6_build_site_exit_zero), PASS (test_inv_6_root_readme_pointer_without_sequence), PASS (test_inv_6_adr_0004_exists_with_required_terms)
- Код теста `test_inv_6_b01_b02_green`:
```python
def test_inv_6_b01_b02_green():
    """INV-6: pytest tests/test_B01.py tests/test_B02.py зелёный без изменений."""
    r = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "tests/test_B01.py", "tests/test_B02.py"],
        cwd=ROOT, capture_output=True, text=True, timeout=540,
    )
    tail = "\n".join(r.stdout.splitlines()[-25:])
    assert r.returncode == 0, f"test_B01/test_B02 упали (код {r.returncode}):\n{tail}\n{r.stderr[-1500:]}"
```
- Лог `test_inv_6_b01_b02_green`:
```
tests/test_B03.py::test_inv_6_b01_b02_green PASSED
```
- Код теста `test_inv_6_build_site_exit_zero`:
```python
def test_inv_6_build_site_exit_zero():
    """INV-6: python site/build_site.py возвращает 0."""
    r = subprocess.run(
        [sys.executable, "site/build_site.py"], cwd=ROOT, capture_output=True, text=True, timeout=540,
    )
    assert r.returncode == 0, f"build_site код {r.returncode}\nstdout:{r.stdout[-1500:]}\nstderr:{r.stderr[-1500:]}"
```
- Лог `test_inv_6_build_site_exit_zero`:
```
tests/test_B03.py::test_inv_6_build_site_exit_zero PASSED
```
- Код теста `test_inv_6_root_readme_pointer_without_sequence`:
```python
def test_inv_6_root_readme_pointer_without_sequence():
    """INV-6: корневой README содержит «Порядок прохождения» и не содержит строки-последовательности."""
    text = read_text(ROOT_README)
    assert "Порядок прохождения" in text, "в корневом README нет «Порядок прохождения»"
    bad = ROOT_SEQ_LINE_RE.findall(text)
    assert not bad, f"в корневом README есть строка-последовательность: {bad}"
    assert "1. Дизайн и анализ экспериментов" in text, "корневой README не ссылается на Курс I"
```
- Лог `test_inv_6_root_readme_pointer_without_sequence`:
```
tests/test_B03.py::test_inv_6_root_readme_pointer_without_sequence PASSED
```
- Код теста `test_inv_6_adr_0004_exists_with_required_terms`:
```python
def test_inv_6_adr_0004_exists_with_required_terms():
    """INV-6: docs/decisions/0004-learning-order.md существует и содержит M1, M7, «позже в курсе»,
    «ADR 0003», «_INDEX»."""
    assert ADR4.exists(), "нет docs/decisions/0004-learning-order.md"
    text = read_text(ADR4)
    for term in ["M1", "M7", MARKER, "ADR 0003", "_INDEX"]:
        assert term in text, f"в ADR 0004 нет «{term}»"
```
- Лог `test_inv_6_adr_0004_exists_with_required_terms`:
```
tests/test_B03.py::test_inv_6_adr_0004_exists_with_required_terms PASSED
```

### INV-7: правки ноутбуков только навигационные; границы файлов коммита
- Тест: `tests/test_B03.py::test_inv_7_notebooks_only_navigation_changes`
- Тест: `tests/test_B03.py::test_inv_7_changed_files_within_scope`
- Статус: PASS (test_inv_7_notebooks_only_navigation_changes), PASS (test_inv_7_changed_files_within_scope)
- Второй тест (границы из спеки, «Границы»): объединение файлов коммитов с темой «B03:» (только 045a060) лежит в разрешённом наборе; раздел Курса II в PLAN.md не изменён; в README курса и PLAN.md не удалено ни одной строки.
- Код теста `test_inv_7_notebooks_only_navigation_changes`:
```python
def test_inv_7_notebooks_only_navigation_changes():
    """INV-7: относительно родителя B03 у ноутбуков Курса I совпадают число ячеек, cell_type,
    outputs и source code-ячеек; в markdown-ячейках после удаления маркеров различие ≤ 6 слов
    (кроме явного списка INV7-ALLOW в ADR 0004)."""
    allowed = _allowed_inv7(read_text(ADR4)) if ADR4.exists() else set()
    problems = []
    for num in ALL_NUMS:
        path = notebook_path(num)
        rel = path.relative_to(ROOT).as_posix()
        try:
            old = _git_nb(B03_PARENT, rel)
        except subprocess.CalledProcessError:
            problems.append(f"{rel}: нет в родителе B03")
            continue
        new = load_nb(path)
        oc, nc = old["cells"], new["cells"]
        if len(oc) != len(nc):
            problems.append(f"{rel}: число ячеек {len(oc)} -> {len(nc)}")
            continue
        for i, (o, n) in enumerate(zip(oc, nc)):
            if o.get("cell_type") != n.get("cell_type"):
                problems.append(f"{rel} cell {i}: cell_type изменён")
                continue
            if n["cell_type"] == "code":
                if cell_text(o) != cell_text(n):
                    problems.append(f"{rel} cell {i}: source code-ячейки изменён")
                if o.get("outputs") != n.get("outputs"):
                    problems.append(f"{rel} cell {i}: outputs изменены")
            elif n["cell_type"] == "markdown":
                ot, nt = cell_text(o), cell_text(n)
                if ot == nt:
                    continue
                ch = _word_changes(ot, _nav_free(nt))
                if ch > 6 and (rel, i) not in allowed and (num, i) not in allowed:
                    problems.append(f"{rel} cell {i}: {ch} слов изменено (>6), не в INV7-ALLOW")
    assert not problems, "\n".join(problems)
```
- Лог `test_inv_7_notebooks_only_navigation_changes`:
```
tests/test_B03.py::test_inv_7_notebooks_only_navigation_changes PASSED
```
- Код теста `test_inv_7_changed_files_within_scope`:
```python
def test_inv_7_changed_files_within_scope():
    """Границы B03: объединение файлов всех коммитов с темой «B03:» лежит в разрешённом наборе;
    PLAN.md и README курса не меняют строк таблиц (только добавлен раздел); код Курса II и
    tests/test_B01.py, tests/test_B02.py, site/ не тронуты."""
    log = _git("log", "--format=%H%x00%s").decode("utf-8").splitlines()
    b03 = [line.split("\x00")[0] for line in log if line.split("\x00", 1)[1].startswith("B03:")]
    assert any(h.startswith(B03_COMMIT) for h in b03), f"коммит {B03_COMMIT} не найден среди коммитов «B03:»: {b03}"
    files = set()
    for h in b03:
        out = _git("show", "--name-only", "--format=", h).decode("utf-8").split("\n")
        files.update(f for f in out if f.strip())

    accounting = [
        re.compile(r"^tests/test_B03\.py$"),
        re.compile(r"^tests/README\.md$"),
        re.compile(r"^reports/[^/]+-B03\.md$"),
        re.compile(r"^docs/PROGRESS\.md$"),
        re.compile(r"^IMPROVEMENT-BACKLOG\.md$"),
        re.compile(r"^specs/B03\.md$"),
    ]
    allowed_fixed = {
        f"{COURSE_DIR_NAME}/README.md", "PLAN.md", "README.md", "docs/NUMBERING.md",
        "docs/decisions/0004-learning-order.md",
    }
    corpus_nb = {notebook_path(n).relative_to(ROOT).as_posix() for n in ALL_NUMS}
    bad = [f for f in files
           if f not in allowed_fixed and f not in corpus_nb
           and not any(p.match(f) for p in accounting)]
    assert not bad, f"изменены неразрешённые файлы: {sorted(bad)}"

    # PLAN.md: изменения только в разделе Курса I, раздел Курса II не тронут
    plan_old = _git("show", f"{B03_PARENT}:PLAN.md").decode("utf-8")
    plan_new = read_text(PLAN)

    def course2(t):
        i = t.find("\n# Курс II")
        return t[i:] if i != -1 else None

    assert course2(plan_old) == course2(plan_new), "в PLAN.md изменён раздел Курса II"

    # README курса: таблицы не менялись — в коммите нет удалённых строк
    numstat = _git("show", "--numstat", "--format=", B03_COMMIT).decode("utf-8").splitlines()
    dels = {p[2]: int(p[1]) for p in (l.split("\t") for l in numstat) if len(p) == 3}
    for f in (f"{COURSE_DIR_NAME}/README.md", "PLAN.md"):
        assert dels.get(f, 0) == 0, f"в {f} удалены строки ({dels.get(f)}): таблицы должны остаться"
```
- Лог `test_inv_7_changed_files_within_scope`:
```
tests/test_B03.py::test_inv_7_changed_files_within_scope PASSED
```

## Непокрытые инварианты
Машинно не проверяется (нужен человек или отдельный тест по смыслу):
- INV-3, требование «маркер не сопровождается утверждением о результате, которого ещё не показано» (раздел «Математическая корректность»). Тест видит наличие маркера, но не смысл фразы. Нужно ревьюерское чтение ячеек 06, 07, 10 и т. п.
- Спека: «ссылка вперёд, без которой текст не читается» должна попасть в ADR 0004 как открытый вопрос. Тест проверяет только наличие слов ADR, не полноту списка.
- Порог «Опирается на» по ADR 0003 D6 (аппарат используется, а не упоминается) — содержательный, не машинный.
- Навигация сайта по порядку (вне B03 по спеке, «Риски») не проверяется.
- Тесты `tests/test_B03.py` не проверяют, что маркер стоит в «правильном» месте фразы, только в окне 40 символов после ссылки.

## Полный лог прогона
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
collecting ... collected 18 items

tests/test_B03.py::test_inv_1_readme_order_matches_canon PASSED
tests/test_B03.py::test_inv_1_plan_matches_readme PASSED
tests/test_B03.py::test_inv_1_sequence_is_permutation_of_corpus PASSED
tests/test_B03.py::test_inv_1_section_before_theory_block PASSED
tests/test_B03.py::test_inv_2_seminar_last_and_at_most_one_per_module PASSED
tests/test_B03.py::test_inv_2_lecture_follows_each_seminar_and_none_after_15 PASSED
tests/test_B03.py::test_inv_3_every_forward_link_has_marker 
ссылок вперёд найдено: 24
пары (X→Y): [('01', 'П1'), ('02', '05'), ('02', '09'), ('02', '11'), ('02', '12'), ('02', 'П1'), ('02', 'П2'), ('03', '09'), ('03', 'П4'), ('05', '09'), ('06', '09'), ('07', '05'), ('07', '09'), ('07', '13'), ('12', '15'), ('П1', '05')]
PASSED
tests/test_B03.py::test_inv_3_detector_finds_known_forward_links PASSED
tests/test_B03.py::test_inv_4_deps_only_backward_and_match_expected PASSED
tests/test_B03.py::test_inv_5_numbering_table_has_21_rows_and_old_numbers PASSED
tests/test_B03.py::test_inv_5_module_position_folder_and_order PASSED
tests/test_B03.py::test_inv_5_course_readme_links_numbering PASSED
tests/test_B03.py::test_inv_6_b01_b02_green PASSED
tests/test_B03.py::test_inv_6_build_site_exit_zero PASSED
tests/test_B03.py::test_inv_6_root_readme_pointer_without_sequence PASSED
tests/test_B03.py::test_inv_6_adr_0004_exists_with_required_terms PASSED
tests/test_B03.py::test_inv_7_notebooks_only_navigation_changes PASSED
tests/test_B03.py::test_inv_7_changed_files_within_scope PASSED

============================= 18 passed in 14.17s ==============================
```

## Круг 2

Основание: спека `specs/B03.md`, раздел «Изменения: круг 2»; коммит кодера `ece0f4b` («B03: круг 2 …»): ячейка 78 лекции 01, «(см. П1)» → «(см. П1, позже в курсе)», счёт ссылок вперёд в ADR 0004 24 → 25.

Что изменено в `tests/test_B03.py`:
- Детектор `find_forward_candidates`: добавлена форма (c) «голый номер семинара» (`BARE_SEM_RE`). Пропуски: Курс II в 20 символах перед совпадением; совпадение внутри уже найденной ссылки (a)/(b); токен, за которым идёт `](` (это текст markdown-ссылки, его уже считают (a) или (b)).
- Счёт: `test_inv_3_every_forward_link_has_marker` сверяет точное число `== 25`.
- Контроль: новый `test_inv_3_control_pair_01_to_P1_cell78` — пара 01→П1 в ячейке 78 найдена и помечена.

Дефект, найденный при проверке круга 2 (исправлен в тесте, не в курсе): первая версия формы (c) давала 29, а не 25. Двойной счёт возникал, когда токен «[П1](…)» попадал и в (a)/(b), и в (c): (a) при дедупликации по концу ссылки терял начало, и проверка перекрытия не срабатывала. Исправлено правилом «`](` после токена — не (c)». Ожидаемые пары (a)/(b) и (c) совпадают с ADR 0004 (01→П1 ×2, 02→П1 ×3, 02→П2, 03→П4 ×2, П1→05 ×2 и т. д.).

Итог на HEAD `ece0f4b`: `tests/test_B03.py -v` — 19 passed; `tests/ -q` — 581 passed, 2 skipped (как и раньше, в `tests/test_B01.py`). Счёт ссылок вперёд: 25.

### Код: `BARE_SEM_RE` (константа)
```python
BARE_SEM_RE = re.compile(r"(?<![\w/.%-])(П\d)(?!\d)")
```

### Код: `find_forward_candidates` (круг 2)
```python
def find_forward_candidates(cell_md, own):
    """Детектор INV-3 (спека, раздел «Ссылки вперёд в ноутбуках»).
    Формы (a) текст «лекция/занятие/практика/семинар NN», (b) markdown-ссылка на папку Курса I,
    (c) голый номер семинара «П\\d» (круг 2, спека «Изменения»). Совпадение (c) — текст markdown-ссылки
    «[П1](…)» или попавшее внутрь уже найденной ссылки — не считается второй ссылкой.
    Возвращает dict: end -> (Y, start)."""
    found = {}
    # (b) markdown-ссылка на папку Курса I
    for m in LINK_B.finditer(cell_md):
        path = _course_url_path(m.group(1))
        if path is None:
            continue
        rest = path[len(COURSE_DIR_NAME) + 1:]
        dm = DIR_RE.match(rest.split("/")[0] + ". ")
        if not dm:
            continue
        found[m.end()] = (dm.group(1), m.start())
    # (a) текстовое упоминание «лекция/занятие/практика/семинар NN»
    for m in LINK_A.finditer(cell_md):
        window = cell_md[max(0, m.start() - 20):m.start()]
        if COURSE2_BEFORE.search(window):
            continue
        end = m.end()
        if cell_md[m.end():m.end() + 2] == "](":
            close = cell_md.find(")", m.end())
            if close == -1:
                continue
            url = cell_md[m.end() + 2:close]
            if "2. Causal Inference" in unquote(url):
                continue
            end = close + 1
        if end in found:
            continue  # та же ссылка, что и в (b)
        found[end] = (m.group(2), m.start())
    # (c) голый номер семинара: «(см. П1)». Курс II и совпадения внутри уже найденных ссылок — пропуск.
    for m in BARE_SEM_RE.finditer(cell_md):
        window = cell_md[max(0, m.start() - 20):m.start()]
        if COURSE2_BEFORE.search(window):
            continue
        if cell_md[m.end():m.end() + 2] == "](":
            continue  # текст markdown-ссылки «[П1](…)»: его считают (a) или (b)
        if any(st <= m.start() < en for en, (_, st) in found.items()):
            continue
        found[m.end()] = (m.group(1), m.start())
    return found
```

### Код: `test_inv_3_every_forward_link_has_marker` (круг 2: счёт 25)
```python
def test_inv_3_every_forward_link_has_marker():
    """INV-3: у каждой ссылки вперёд (pos(Y) > pos(X)) в markdown-ячейках стоит маркер
    «позже в курсе» в text[end:end+40]. Ссылок вперёд не меньше 15."""
    failures = []
    forward = []
    for num in ALL_NUMS:
        nb = load_nb(notebook_path(num))
        for ci, cell in enumerate(nb["cells"]):
            if cell.get("cell_type") != "markdown":
                continue
            text = cell_text(cell)
            for end, (y, start) in sorted(find_forward_candidates(text, num).items()):
                if y == num or y not in POS or num not in POS:
                    continue
                if POS[y] <= POS[num]:
                    continue
                forward.append((num, y))
                if MARKER not in text[end:end + 40]:
                    ctx = text[max(0, start - 40):end + 40].replace("\n", " ")
                    failures.append(f"X={num} Y={y} cell={ci}: нет маркера; контекст: «{ctx}»")
    print(f"\nссылок вперёд найдено: {len(forward)}")
    print("пары (X→Y):", sorted(set(forward)))
    assert len(forward) >= 15, f"ссылок вперёд {len(forward)} < 15: детектор, возможно, не работает"
    assert len(forward) == 25, f"ссылок вперёд {len(forward)} != 25 (счёт ADR 0004, круг 2)"
    assert not failures, f"ссылок вперёд без маркера: {len(failures)}\n" + "\n".join(failures)
```

### Код: `test_inv_3_control_pair_01_to_P1_cell78` (новый)
```python
def test_inv_3_control_pair_01_to_P1_cell78():
    """INV-3 (круг 2, контроль): в ячейке 78 лекции 01 голая ссылка «(см. П1)» детектируется как
    ссылка вперёд 01→П1 и помечена маркером «позже в курсе»."""
    nb = load_nb(notebook_path("01"))
    text = cell_text(nb["cells"][78])
    cands = find_forward_candidates(text, "01")
    pairs = [(end, y) for end, (y, _) in cands.items()]
    hits = [end for end, y in pairs if y == "П1" and POS["П1"] > POS["01"]]
    assert hits, f"в ячейке 78 не найдена ссылка 01→П1; найдено: {pairs}; фрагмент: «{text[text.find('П1')-40:text.find('П1')+10]}»"
    assert any(MARKER in text[end:end + 40] for end in hits), "у ссылки 01→П1 (ячейка 78) нет маркера"
```

### Лог HEAD `ece0f4b`: `tests/test_B03.py -v -s`
```
tests/test_B03.py::test_inv_1_readme_order_matches_canon PASSED
tests/test_B03.py::test_inv_1_plan_matches_readme PASSED
tests/test_B03.py::test_inv_1_sequence_is_permutation_of_corpus PASSED
tests/test_B03.py::test_inv_1_section_before_theory_block PASSED
tests/test_B03.py::test_inv_2_seminar_last_and_at_most_one_per_module PASSED
tests/test_B03.py::test_inv_2_lecture_follows_each_seminar_and_none_after_15 PASSED
tests/test_B03.py::test_inv_3_every_forward_link_has_marker 
ссылок вперёд найдено: 25
пары (X→Y): [('01', 'П1'), ('02', '05'), ('02', '09'), ('02', '11'), ('02', '12'), ('02', 'П1'), ('02', 'П2'), ('03', '09'), ('03', 'П4'), ('05', '09'), ('06', '09'), ('07', '05'), ('07', '09'), ('07', '13'), ('12', '15'), ('П1', '05')]
PASSED
tests/test_B03.py::test_inv_3_control_pair_01_to_P1_cell78 PASSED
tests/test_B03.py::test_inv_3_detector_finds_known_forward_links PASSED
tests/test_B03.py::test_inv_4_deps_only_backward_and_match_expected PASSED
tests/test_B03.py::test_inv_5_numbering_table_has_21_rows_and_old_numbers PASSED
tests/test_B03.py::test_inv_5_module_position_folder_and_order PASSED
tests/test_B03.py::test_inv_5_course_readme_links_numbering PASSED
tests/test_B03.py::test_inv_6_b01_b02_green PASSED
tests/test_B03.py::test_inv_6_build_site_exit_zero PASSED
tests/test_B03.py::test_inv_6_root_readme_pointer_without_sequence PASSED
tests/test_B03.py::test_inv_6_adr_0004_exists_with_required_terms PASSED
tests/test_B03.py::test_inv_7_notebooks_only_navigation_changes PASSED
tests/test_B03.py::test_inv_7_changed_files_within_scope PASSED
```

### Лог `tests/ -q` на HEAD
```
581 passed, 2 skipped in 24.11s
```

### Проверка «падает на родителе круга 2»
Родитель круга 2 = `045a060`. Снимок `git archive 045a060` распакован во временную папку в scratchpad, туда скопирован новый `tests/test_B03.py`. Git в снимке отсутствует, поэтому тесты INV-6 (B01 через git) и INV-7 падают по среде, а не по существу. По существу падают два круговых теста:
- `test_inv_3_every_forward_link_has_marker`: нет маркера у 01→П1 (ячейка 78);
- `test_inv_3_control_pair_01_to_P1_cell78`: у ссылки 01→П1 нет маркера.
Счёт 25 на родителе проходит (ссылка есть, маркера нет), падает именно маркер. Полный лог:
```
tests/test_B03.py::test_inv_1_readme_order_matches_canon PASSED          [  5%]
tests/test_B03.py::test_inv_1_plan_matches_readme PASSED                 [ 10%]
tests/test_B03.py::test_inv_1_sequence_is_permutation_of_corpus PASSED   [ 15%]
tests/test_B03.py::test_inv_1_section_before_theory_block PASSED         [ 21%]
tests/test_B03.py::test_inv_2_seminar_last_and_at_most_one_per_module PASSED [ 26%]
tests/test_B03.py::test_inv_2_lecture_follows_each_seminar_and_none_after_15 PASSED [ 31%]
tests/test_B03.py::test_inv_3_every_forward_link_has_marker FAILED       [ 36%]
tests/test_B03.py::test_inv_3_control_pair_01_to_P1_cell78 FAILED        [ 42%]
tests/test_B03.py::test_inv_3_detector_finds_known_forward_links PASSED  [ 47%]
tests/test_B03.py::test_inv_4_deps_only_backward_and_match_expected PASSED [ 52%]
tests/test_B03.py::test_inv_5_numbering_table_has_21_rows_and_old_numbers PASSED [ 57%]
tests/test_B03.py::test_inv_5_module_position_folder_and_order PASSED    [ 63%]
tests/test_B03.py::test_inv_5_course_readme_links_numbering PASSED       [ 68%]
tests/test_B03.py::test_inv_6_b01_b02_green FAILED                       [ 73%]
tests/test_B03.py::test_inv_6_build_site_exit_zero PASSED                [ 78%]
tests/test_B03.py::test_inv_6_root_readme_pointer_without_sequence PASSED [ 84%]
tests/test_B03.py::test_inv_6_adr_0004_exists_with_required_terms PASSED [ 89%]
tests/test_B03.py::test_inv_7_notebooks_only_navigation_changes FAILED   [ 94%]
tests/test_B03.py::test_inv_7_changed_files_within_scope FAILED          [100%]

___________________ test_inv_3_every_forward_link_has_marker ___________________

    def test_inv_3_every_forward_link_has_marker():
        """INV-3: у каждой ссылки вперёд (pos(Y) > pos(X)) в markdown-ячейках стоит маркер
        «позже в курсе» в text[end:end+40]. Ссылок вперёд не меньше 15."""
        failures = []
        forward = []
        for num in ALL_NUMS:
            nb = load_nb(notebook_path(num))
            for ci, cell in enumerate(nb["cells"]):
                if cell.get("cell_type") != "markdown":
                    continue
                text = cell_text(cell)
                for end, (y, start) in sorted(find_forward_candidates(text, num).items()):
                    if y == num or y not in POS or num not in POS:
                        continue
                    if POS[y] <= POS[num]:
                        continue
                    forward.append((num, y))
                    if MARKER not in text[end:end + 40]:
                        ctx = text[max(0, start - 40):end + 40].replace("\n", " ")
                        failures.append(f"X={num} Y={y} cell={ci}: нет маркера; контекст: «{ctx}»")
        print(f"\nссылок вперёд найдено: {len(forward)}")
        print("пары (X→Y):", sorted(set(forward)))
        assert len(forward) >= 15, f"ссылок вперёд {len(forward)} < 15: детектор, возможно, не работает"
        assert len(forward) == 25, f"ссылок вперёд {len(forward)} != 25 (счёт ADR 0004, круг 2)"
>       assert not failures, f"ссылок вперёд без маркера: {len(failures)}\n" + "\n".join(failures)
E       AssertionError: ссылок вперёд без маркера: 1
E         X=01 Y=П1 cell=78: нет маркера; контекст: «лируем пользователей, а не события (см. П1) | | Временные ряды | Блочный | Ресэмпл»
E       assert not ['X=01 Y=П1 cell=78: нет маркера; контекст: «лируем пользователей, а не события (см. П1) | | Временные ряды | Блочный | Ресэмпл»']

tests/test_B03.py:326: AssertionError
----------------------------- Captured stdout call -----------------------------

ссылок вперёд найдено: 25
пары (X→Y): [('01', 'П1'), ('02', '05'), ('02', '09'), ('02', '11'), ('02', '12'), ('02', 'П1'), ('02', 'П2'), ('03', '09'), ('03', 'П4'), ('05', '09'), ('06', '09'), ('07', '05'), ('07', '09'), ('07', '13'), ('12', '15'), ('П1', '05')]
___________________ test_inv_3_control_pair_01_to_P1_cell78 ____________________

    def test_inv_3_control_pair_01_to_P1_cell78():
        """INV-3 (круг 2, контроль): в ячейке 78 лекции 01 голая ссылка «(см. П1)» детектируется как
        ссылка вперёд 01→П1 и помечена маркером «позже в курсе»."""
        nb = load_nb(notebook_path("01"))
        text = cell_text(nb["cells"][78])
        cands = find_forward_candidates(text, "01")
        pairs = [(end, y) for end, (y, _) in cands.items()]
        hits = [end for end, y in pairs if y == "П1" and POS["П1"] > POS["01"]]
        assert hits, f"в ячейке 78 не найдена ссылка 01→П1; найдено: {pairs}; фрагмент: «{text[text.find('П1')-40:text.find('П1')+10]}»"
>       assert any(MARKER in text[end:end + 40] for end in hits), "у ссылки 01→П1 (ячейка 78) нет маркера"
E       AssertionError: у ссылки 01→П1 (ячейка 78) нет маркера
E       assert False
E        +  where False = any(<generator object test_inv_3_control_pair_01_to_P1_cell78.<locals>.<genexpr> at 0x76ee3cbb1c60>)

tests/test_B03.py:338: AssertionError
___________________________ test_inv_6_b01_b02_green ___________________________

    def test_inv_6_b01_b02_green():
        """INV-6: pytest tests/test_B01.py tests/test_B02.py зелёный без изменений."""
        r = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "tests/test_B01.py", "tests/test_B02.py"],
            cwd=ROOT, capture_output=True, text=True, timeout=540,
        )
        tail = "\n".join(r.stdout.splitlines()[-25:])
>       assert r.returncode == 0, f"test_B01/test_B02 упали (код {r.returncode}):\n{tail}\n{r.stderr[-1500:]}"
E       AssertionError: test_B01/test_B02 упали (код 1):
E                             # read() call run on child threads, with the timeout
E                             # being done in a join() on those threads.  communicate()
E                             # _after_ kill() is required to collect that and add it
E                             # to the exception.
E                             exc.stdout, exc.stderr = process.communicate()
E                         else:
E                             # POSIX _communicate already populated the output so
E                             # far into the TimeoutExpired exception.
E                             process.wait()
E                         raise
E                     except:  # Including KeyboardInterrupt, communicate handled that.
E                         process.kill()
E                         # We don't call process.wait() as .__exit__ does that for us.
E                         raise
E                     retcode = process.poll()
E                     if check and retcode:
E         >               raise CalledProcessError(retcode, process.args,
E                                                  output=stdout, stderr=stderr)
E         E               subprocess.CalledProcessError: Command '['git', '-c', 'core.quotepath=off', 'log', '--reverse', '--format=%H%x09%s']' returned non-zero exit status 128.
E         
E         /usr/lib/python3.12/subprocess.py:571: CalledProcessError
E         =========================== short test summary info ============================
E         FAILED tests/test_B01.py::test_inv_8_only_allowed_files - subprocess.CalledPr...
E         FAILED tests/test_B01.py::test_inv_11_diff_volume - subprocess.CalledProcessE...
E         2 failed, 454 passed, 3 skipped in 8.46s
E         
E       assert 1 == 0
E        +  where 1 = CompletedProcess(args=['/root/Hypothesis-Testing-Course/.venv-tests/bin/python3', '-m', 'pytest', '-q', 'tests/test_B01.py', 'tests/test_B02.py'], returncode=1, stdout='........................................................................ [ 15%]\n........................................................s..........s.... [ 31%]\n........................................................................ [ 47%]\n........................................................................ [ 62%]\n........................................................................ [ 78%]\n...F...sF............................................................... [ 94%]\n...........................                                              [100%]\n=================================== FAILURES ===================================\n________________________ test_inv_8_only_allowed_files _________________________\n\n    def test_inv_8_only_allowed_files():\n        """INV-8: git diff A..B (только коммиты B01) содержит только разрешённые файлы."""\n>       commits = _b01_commits()\n                  ^^^^^^^^^^^^^^\n\ntests/test_B01.py:594: \n_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _...unicate()\n                else:\n                    # POSIX _communicate already populated the output so\n                    # far into the TimeoutExpired exception.\n                    process.wait()\n                raise\n            except:  # Including KeyboardInterrupt, communicate handled that.\n                process.kill()\n                # We don\'t call process.wait() as .__exit__ does that for us.\n                raise\n            retcode = process.poll()\n            if check and retcode:\n>               raise CalledProcessError(retcode, process.args,\n                                         output=stdout, stderr=stderr)\nE               subprocess.CalledProcessError: Command \'[\'git\', \'-c\', \'core.quotepath=off\', \'log\', \'--reverse\', \'--format=%H%x09%s\']\' returned non-zero exit status 128.\n\n/usr/lib/python3.12/subprocess.py:571: CalledProcessError\n=========================== short test summary info ============================\nFAILED tests/test_B01.py::test_inv_8_only_allowed_files - subprocess.CalledPr...\nFAILED tests/test_B01.py::test_inv_11_diff_volume - subprocess.CalledProcessE...\n2 failed, 454 passed, 3 skipped in 8.46s\n', stderr='').returncode

tests/test_B03.py:447: AssertionError
_________________ test_inv_7_notebooks_only_navigation_changes _________________

    def test_inv_7_notebooks_only_navigation_changes():
        """INV-7: относительно родителя B03 у ноутбуков Курса I совпадают число ячеек, cell_type,
        outputs и source code-ячеек; в markdown-ячейках после удаления маркеров различие ≤ 6 слов
        (кроме явного списка INV7-ALLOW в ADR 0004)."""
        allowed = _allowed_inv7(read_text(ADR4)) if ADR4.exists() else set()
        problems = []
        for num in ALL_NUMS:
            path = notebook_path(num)
            rel = path.relative_to(ROOT).as_posix()
            try:
                old = _git_nb(B03_PARENT, rel)
            except subprocess.CalledProcessError:
                problems.append(f"{rel}: нет в родителе B03")
                continue
            new = load_nb(path)
            oc, nc = old["cells"], new["cells"]
            if len(oc) != len(nc):
                problems.append(f"{rel}: число ячеек {len(oc)} -> {len(nc)}")
                continue
            for i, (o, n) in enumerate(zip(oc, nc)):
                if o.get("cell_type") != n.get("cell_type"):
                    problems.append(f"{rel} cell {i}: cell_type изменён")
                    continue
                if n["cell_type"] == "code":
                    if cell_text(o) != cell_text(n):
                        problems.append(f"{rel} cell {i}: source code-ячейки изменён")
                    if o.get("outputs") != n.get("outputs"):
                        problems.append(f"{rel} cell {i}: outputs изменены")
                elif n["cell_type"] == "markdown":
                    ot, nt = cell_text(o), cell_text(n)
                    if ot == nt:
                        continue
                    ch = _word_changes(ot, _nav_free(nt))
                    if ch > 6 and (rel, i) not in allowed and (num, i) not in allowed:
                        problems.append(f"{rel} cell {i}: {ch} слов изменено (>6), не в INV7-ALLOW")
>       assert not problems, "\n".join(problems)
E       AssertionError: 1. Дизайн и анализ экспериментов/01. Статистика в Python. Бутстрап/lecture.ipynb: нет в родителе B03
E         1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb: нет в родителе B03
E         1. Дизайн и анализ экспериментов/03. Метрики и доверие к тесту/lecture.ipynb: нет в родителе B03
E         1. Дизайн и анализ экспериментов/04. Множественное тестирование гипотез/lecture.ipynb: нет в родителе B03
E         1. Дизайн и анализ экспериментов/05. Методы ускорения AB тестов/lecture.ipynb: нет в родителе B03
E         1. Дизайн и анализ экспериментов/06. Подбор уровня значимости и размера выборки теста/lecture.ipynb: нет в родителе B03
E         1. Дизайн и анализ экспериментов/07. Опасность малой мощности. Ошибки S и M типов/lecture.ipynb: нет в родителе B03
E         1. Дизайн и анализ экспериментов/08. Графическое Тестирование/lecture.ipynb: нет в родителе B03
E         1. Дизайн и анализ экспериментов/09. Последовательное тестирование/lecture.ipynb: нет в родителе B03
E         1. Дизайн и анализ экспериментов/10. Futility-анализ/lecture.ipynb: нет в родителе B03
E         1. Дизайн и анализ экспериментов/11. Switchback тестирование/lecture.ipynb: нет в родителе B03
E         1. Дизайн и анализ экспериментов/12. Кластерные AB тесты/lecture.ipynb: нет в родителе B03
E         1. Дизайн и анализ экспериментов/13. Байесовские AB тесты/lecture.ipynb: нет в родителе B03
E         1. Дизайн и анализ экспериментов/14. Многорукие бандиты (MAB)/lecture.ipynb: нет в родителе B03
E         1. Дизайн и анализ экспериментов/15. Interleaving тестирование/lecture.ipynb: нет в родителе B03
E         1. Дизайн и анализ экспериментов/16. Мета-анализ AB тестов/lecture.ipynb: нет в родителе B03
E         1. Дизайн и анализ экспериментов/17. AB тесты в компаниях/lecture.ipynb: нет в родителе B03
E         1. Дизайн и анализ экспериментов/П1. ЦПТ. Дельта метод. Построение оценок и доверительных интервалов/practice.ipynb: нет в родителе B03
E         1. Дизайн и анализ экспериментов/П2. Тестирование новой страницы чекаута. AB тест на z тесте/practice.ipynb: нет в родителе B03
E         1. Дизайн и анализ экспериментов/П3. Тестирование в оффлайн/practice.ipynb: нет в родителе B03
E         1. Дизайн и анализ экспериментов/П4. Последовательное тестирование/practice.ipynb: нет в родителе B03
E       assert not ['1. Дизайн и анализ экспериментов/01. Статистика в Python. Бутстрап/lecture.ipynb: нет в родителе B03', '1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb: нет в родителе B03', '1. Дизайн и анализ экспериментов/03. Метрики и доверие к тесту/lecture.ipynb: нет в родителе B03', '1. Дизайн и анализ экспериментов/04. Множественное тестирование гипотез/lecture.ipynb: нет в родителе B03', '1. Дизайн и анализ экспериментов/05. Методы ускорения AB тестов/lecture.ipynb: нет в родителе B03', '1. Дизайн и анализ экспериментов/06. Подбор уровня значимости и размера выборки теста/lecture.ipynb: нет в родителе B03', ...]

tests/test_B03.py:546: AssertionError
____________________ test_inv_7_changed_files_within_scope _____________________

    def test_inv_7_changed_files_within_scope():
        """Границы B03: объединение файлов всех коммитов с темой «B03:» лежит в разрешённом наборе;
        PLAN.md и README курса не меняют строк таблиц (только добавлен раздел); код Курса II и
        tests/test_B01.py, tests/test_B02.py, site/ не тронуты."""
>       log = _git("log", "--format=%H%x00%s").decode("utf-8").splitlines()
              ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

tests/test_B03.py:553: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
tests/test_B03.py:479: in _git
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT,
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

input = None, capture_output = True, timeout = None, check = True
popenargs = (['git', '-c', 'core.quotepath=off', 'log', '--format=%H%x00%s'],)
kwargs = {'cwd': PosixPath('/tmp/claude-0/-root-Hypothesis-Testing-Course/4a53bf33-a7ca-458b-ab1b-a1293ce4774d/scratchpad/parent_r1'), 'stdout': -1, 'stderr': -1}

    def run(*popenargs,
            input=None, capture_output=False, timeout=None, check=False, **kwargs):
        """Run command with arguments and return a CompletedProcess instance.
    
        The returned instance will have attributes args, returncode, stdout and
        stderr. By default, stdout and stderr are not captured, and those attributes
        will be None. Pass stdout=PIPE and/or stderr=PIPE in order to capture them,
        or pass capture_output=True to capture both.
    
        If check is True and the exit code was non-zero, it raises a
        CalledProcessError. The CalledProcessError object will have the return code
        in the returncode attribute, and output & stderr attributes if those streams
        were captured.
    
        If timeout is given, and the process takes too long, a TimeoutExpired
        exception will be raised.
    
        There is an optional argument "input", allowing you to
        pass bytes or a string to the subprocess's stdin.  If you use this argument
        you may not also use the Popen constructor's "stdin" argument, as
        it will be used internally.
    
        By default, all communication is in bytes, and therefore any "input" should
        be bytes, and the stdout and stderr will be bytes. If in text mode, any
        "input" should be a string, and stdout and stderr will be strings decoded
        according to locale encoding, or by "encoding" if set. Text mode is
        triggered by setting any of text, encoding, errors or universal_newlines.
    
        The other arguments are the same as for the Popen constructor.
        """
        if input is not None:
            if kwargs.get('stdin') is not None:
                raise ValueError('stdin and input arguments may not both be used.')
            kwargs['stdin'] = PIPE
    
        if capture_output:
            if kwargs.get('stdout') is not None or kwargs.get('stderr') is not None:
                raise ValueError('stdout and stderr arguments may not be used '
                                 'with capture_output.')
            kwargs['stdout'] = PIPE
            kwargs['stderr'] = PIPE
    
        with Popen(*popenargs, **kwargs) as process:
            try:
                stdout, stderr = process.communicate(input, timeout=timeout)
            except TimeoutExpired as exc:
                process.kill()
                if _mswindows:
                    # Windows accumulates the output in a single blocking
                    # read() call run on child threads, with the timeout
                    # being done in a join() on those threads.  communicate()
                    # _after_ kill() is required to collect that and add it
                    # to the exception.
                    exc.stdout, exc.stderr = process.communicate()
                else:
                    # POSIX _communicate already populated the output so
                    # far into the TimeoutExpired exception.
                    process.wait()
                raise
            except:  # Including KeyboardInterrupt, communicate handled that.
                process.kill()
                # We don't call process.wait() as .__exit__ does that for us.
                raise
            retcode = process.poll()
            if check and retcode:
>               raise CalledProcessError(retcode, process.args,
                                         output=stdout, stderr=stderr)
E               subprocess.CalledProcessError: Command '['git', '-c', 'core.quotepath=off', 'log', '--format=%H%x00%s']' returned non-zero exit status 128.

/usr/lib/python3.12/subprocess.py:571: CalledProcessError
FAILED tests/test_B03.py::test_inv_3_every_forward_link_has_marker - Assertio...
FAILED tests/test_B03.py::test_inv_3_control_pair_01_to_P1_cell78 - Assertion...
FAILED tests/test_B03.py::test_inv_6_b01_b02_green - AssertionError: test_B01...
FAILED tests/test_B03.py::test_inv_7_notebooks_only_navigation_changes - Asse...
FAILED tests/test_B03.py::test_inv_7_changed_files_within_scope - subprocess....
```

Логи по двум тестам отдельно (HEAD, `-s`):

```
tests/test_B03.py::test_inv_3_every_forward_link_has_marker 
ссылок вперёд найдено: 25
пары (X→Y): [('01', 'П1'), ('02', '05'), ('02', '09'), ('02', '11'), ('02', '12'), ('02', 'П1'), ('02', 'П2'), ('03', '09'), ('03', 'П4'), ('05', '09'), ('06', '09'), ('07', '05'), ('07', '09'), ('07', '13'), ('12', '15'), ('П1', '05')]
PASSED
```

```
tests/test_B03.py::test_inv_3_control_pair_01_to_P1_cell78 PASSED
```

