# Тест-отчёт B02

## Сводка
- Инвариантов в спеке: 7 (INV-1…INV-7, `specs/B02.md`, раздел «Инварианты для тестов»)
- Покрыто тестами: 7 из 7 (плюс предусловие корпуса `test_corpus_has_21_lectures_and_seminars`)
- Прошло / упало: 90 / 0 (всего 90 тестов в `tests/test_B02.py`, круг 2)
- Вердикт тестера: ALL_PASS

Круг 2: переписан только `test_inv_4_deps_exist_earlier_and_mentioned` по уточнённому определению тела
(спека `specs/B02.md`, INV-4, строка «Изменения: круг 2»). Код и лог круга 2 — в разделе «Круг 2».

Круг 1 давал SOME_FAIL у `test_inv_4_deps_exist_earlier_and_mentioned[П4]`. Вывод круга 1 «дефект курса»
был ошибочным: тело исключало всю первую ячейку, а упоминание «В лекции 09» стоит во вводном абзаце
этой ячейки под паспортом. Дефекта курса нет, дефект был в определении тела теста.

Прогон всего корпуса `tests/ -q`: 562 passed, 2 skipped, 0 failed.
`tests/test_B01.py::test_inv_8_only_allowed_files` зелёный (весь `tests/test_B01.py`: 386 passed, 2 skipped).

## По инвариантам

Общие хелперы парсинга (корпус, README занятия, README курса, PLAN.md Курса I, шапка ноутбука, эталон TARGET)
находятся в `tests/test_B02.py`, блок «общий парсинг» и константы в начале файла.

### INV-1: номер в имени папки, H1 README, H1 ноутбука совпадает; есть строка в README курса и PLAN.md Курса I
- Тест: `tests/test_B02.py::test_inv_1_number_consistent_across_sources[NN]` (21 вариант) и
  `tests/test_B02.py::test_inv_1_no_duplicate_numbers_in_tables`
- Статус: PASS
- Код теста:
```python
@pytest.mark.parametrize("num", ALL_NUMS)
def test_inv_1_number_consistent_across_sources(num):
    folder = CORPUS[num]
    folder_num = DIR_RE.match(folder.name).group(1)
    readme_h1 = H1_RE.search(read(folder / "README.md"))
    nb_h1 = H1_RE.search(cell_text(nb_cells(folder)[0]))
    assert folder_num == num
    assert readme_h1 and readme_h1.group(1) == num, f"H1 README: {readme_h1 and readme_h1.group(0)}"
    assert nb_h1 and nb_h1.group(1) == num, f"H1 ноутбука: {nb_h1 and nb_h1.group(0)}"
    assert num in [n for n, _ in course_readme_rows()], "нет строки с номером в README курса"
    assert num in [n for n, _ in plan_course1_rows()], "нет строки с номером в PLAN.md Курса I"


def test_inv_1_no_duplicate_numbers_in_tables():
    course_nums = [n for n, _ in course_readme_rows()]
    assert sorted(course_nums) == sorted(ALL_NUMS), f"README курса: {course_nums}"
    plan_nums = [n for n, _ in plan_course1_rows()]
    assert len(plan_nums) == len(set(plan_nums)), f"дубли в PLAN.md: {plan_nums}"
    assert set(ALL_NUMS) <= set(plan_nums)
```
- Лог:
```
tests/test_B02.py::test_inv_1_number_consistent_across_sources[01] PASSED
tests/test_B02.py::test_inv_1_number_consistent_across_sources[02] PASSED
tests/test_B02.py::test_inv_1_number_consistent_across_sources[03] PASSED
tests/test_B02.py::test_inv_1_number_consistent_across_sources[04] PASSED
tests/test_B02.py::test_inv_1_number_consistent_across_sources[05] PASSED
tests/test_B02.py::test_inv_1_number_consistent_across_sources[06] PASSED
tests/test_B02.py::test_inv_1_number_consistent_across_sources[07] PASSED
tests/test_B02.py::test_inv_1_number_consistent_across_sources[08] PASSED
tests/test_B02.py::test_inv_1_number_consistent_across_sources[09] PASSED
tests/test_B02.py::test_inv_1_number_consistent_across_sources[10] PASSED
tests/test_B02.py::test_inv_1_number_consistent_across_sources[11] PASSED
tests/test_B02.py::test_inv_1_number_consistent_across_sources[12] PASSED
tests/test_B02.py::test_inv_1_number_consistent_across_sources[13] PASSED
tests/test_B02.py::test_inv_1_number_consistent_across_sources[14] PASSED
tests/test_B02.py::test_inv_1_number_consistent_across_sources[15] PASSED
tests/test_B02.py::test_inv_1_number_consistent_across_sources[16] PASSED
tests/test_B02.py::test_inv_1_number_consistent_across_sources[17] PASSED
tests/test_B02.py::test_inv_1_number_consistent_across_sources[П1] PASSED
tests/test_B02.py::test_inv_1_number_consistent_across_sources[П2] PASSED
tests/test_B02.py::test_inv_1_number_consistent_across_sources[П3] PASSED
tests/test_B02.py::test_inv_1_number_consistent_across_sources[П4] PASSED
tests/test_B02.py::test_inv_1_no_duplicate_numbers_in_tables PASSED
```

### INV-2: часы и статус совпадают между источниками и равны целевой таблице
- Тест: `tests/test_B02.py::test_inv_2_hours_and_status_match_target[NN]` (21 вариант)
- Статус: PASS
- Код теста:
```python
@pytest.mark.parametrize("num", ALL_NUMS)
def test_inv_2_hours_and_status_match_target(num):
    _, status, hours, _ = TARGET[num]
    srcs = sources_for(num)
    readme = srcs["README занятия"]
    assert readme["time"] is not None and readme["status"] is not None, "в README занятия нет Время/Статус"
    for name, f in srcs.items():
        if f.get("time") is not None:
            assert f["time"] == hours, f"{num}: часы в «{name}» = {f['time']}, ожидалось {hours}"
        if f.get("status") is not None:
            assert f["status"] == status, f"{num}: статус в «{name}» = {f['status']}, ожидалось {status}"
```
- Лог:
```
tests/test_B02.py::test_inv_2_hours_and_status_match_target[01] PASSED
tests/test_B02.py::test_inv_2_hours_and_status_match_target[02] PASSED
tests/test_B02.py::test_inv_2_hours_and_status_match_target[03] PASSED
tests/test_B02.py::test_inv_2_hours_and_status_match_target[04] PASSED
tests/test_B02.py::test_inv_2_hours_and_status_match_target[05] PASSED
tests/test_B02.py::test_inv_2_hours_and_status_match_target[06] PASSED
tests/test_B02.py::test_inv_2_hours_and_status_match_target[07] PASSED
tests/test_B02.py::test_inv_2_hours_and_status_match_target[08] PASSED
tests/test_B02.py::test_inv_2_hours_and_status_match_target[09] PASSED
tests/test_B02.py::test_inv_2_hours_and_status_match_target[10] PASSED
tests/test_B02.py::test_inv_2_hours_and_status_match_target[11] PASSED
tests/test_B02.py::test_inv_2_hours_and_status_match_target[12] PASSED
tests/test_B02.py::test_inv_2_hours_and_status_match_target[13] PASSED
tests/test_B02.py::test_inv_2_hours_and_status_match_target[14] PASSED
tests/test_B02.py::test_inv_2_hours_and_status_match_target[15] PASSED
tests/test_B02.py::test_inv_2_hours_and_status_match_target[16] PASSED
tests/test_B02.py::test_inv_2_hours_and_status_match_target[17] PASSED
tests/test_B02.py::test_inv_2_hours_and_status_match_target[П1] PASSED
tests/test_B02.py::test_inv_2_hours_and_status_match_target[П2] PASSED
tests/test_B02.py::test_inv_2_hours_and_status_match_target[П3] PASSED
tests/test_B02.py::test_inv_2_hours_and_status_match_target[П4] PASSED
```

### INV-3: «опирается на» у П1–П4 одинаково в четырёх источниках, равно целевой таблице, в каноническом порядке
- Тест: `tests/test_B02.py::test_inv_3_deps_agree_and_canonical[ПN]` (4 варианта)
- Статус: PASS
- Код теста:
```python
@pytest.mark.parametrize("num", SEMINARS)
def test_inv_3_deps_agree_and_canonical(num):
    target = TARGET[num][3]
    srcs = sources_for(num)
    assert canonical(target) == target, "эталон не в каноническом порядке"
    assert set(srcs) == {"README занятия", "README курса", "PLAN.md", "шапка ноутбука"}, sorted(srcs)
    for name, f in srcs.items():
        deps = f.get("deps")
        assert deps is not None, f"{num}: в «{name}» нет поля «Опирается на»"
        assert deps == target, f"{num}: в «{name}» {deps}, ожидалось {target}"
        assert deps == canonical(deps), f"{num}: в «{name}» не канонический порядок: {deps}"
```
- Лог:
```
tests/test_B02.py::test_inv_3_deps_agree_and_canonical[П1] PASSED
tests/test_B02.py::test_inv_3_deps_agree_and_canonical[П2] PASSED
tests/test_B02.py::test_inv_3_deps_agree_and_canonical[П3] PASSED
tests/test_B02.py::test_inv_3_deps_agree_and_canonical[П4] PASSED
```

### INV-4: каждый элемент «опирается на» существует, строго раньше текущего и упомянут в теле ноутбука
- Тест: `tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[NN]` (21 вариант; лекции проверяют, что у них нет поля)
- Статус: PASS (круг 2). Круг 1 дал FAIL у `[П4]`, см. раздел «Круг 2».
- Код теста и лог круга 2: раздел «Круг 2».
- Проверка упоминаний П4 по коду ноутбука (`1. Дизайн и анализ экспериментов/П4. Последовательное тестирование/practice.ipynb`):
  лекция 04 — ячейка 3 «(лекция 04)»; лекция 05 — ячейка 87 «(лекция 05)»; лекция 07 — ячейка 59 «из лекции 07»;
  лекция 09 — ячейка 0 (вводный абзац под паспортом) «В лекции 09 мы разобрали…». Строка паспорта
  «Опирается на: 04, 07, 09, П2» в тело не входит (проверено `assert`). Упоминание «П2» проходит по regex.

### INV-5: строки теоретической таблицы PLAN.md Курса I идут по возрастанию номера; тема содержит ключ
- Тесты: `tests/test_B02.py::test_inv_5_plan_theory_rows_in_order` и `tests/test_B02.py::test_inv_5_plan_theme_contains_key[NN]` (17 вариантов)
- Статус: PASS
- Код теста:
```python
def test_inv_5_plan_theory_rows_in_order():
    theory = [n for n, r in plan_course1_rows() if r["_table"] == "theory"]
    assert theory == LECTURES, f"порядок строк теории: {theory}"


@pytest.mark.parametrize("num", LECTURES)
def test_inv_5_plan_theme_contains_key(num):
    rows = {n: r for n, r in plan_course1_rows() if r["_table"] == "theory"}
    key = TARGET[num][0]
    theme = rows[num]["Тема"]
    assert key.casefold() in theme.casefold(), f"в строке I.{num} тема «{theme}» без ключа «{key}»"
```
- Лог:
```
tests/test_B02.py::test_inv_5_plan_theory_rows_in_order PASSED
tests/test_B02.py::test_inv_5_plan_theme_contains_key[01] PASSED
tests/test_B02.py::test_inv_5_plan_theme_contains_key[02] PASSED
tests/test_B02.py::test_inv_5_plan_theme_contains_key[03] PASSED
tests/test_B02.py::test_inv_5_plan_theme_contains_key[04] PASSED
tests/test_B02.py::test_inv_5_plan_theme_contains_key[05] PASSED
tests/test_B02.py::test_inv_5_plan_theme_contains_key[06] PASSED
tests/test_B02.py::test_inv_5_plan_theme_contains_key[07] PASSED
tests/test_B02.py::test_inv_5_plan_theme_contains_key[08] PASSED
tests/test_B02.py::test_inv_5_plan_theme_contains_key[09] PASSED
tests/test_B02.py::test_inv_5_plan_theme_contains_key[10] PASSED
tests/test_B02.py::test_inv_5_plan_theme_contains_key[11] PASSED
tests/test_B02.py::test_inv_5_plan_theme_contains_key[12] PASSED
tests/test_B02.py::test_inv_5_plan_theme_contains_key[13] PASSED
tests/test_B02.py::test_inv_5_plan_theme_contains_key[14] PASSED
tests/test_B02.py::test_inv_5_plan_theme_contains_key[15] PASSED
tests/test_B02.py::test_inv_5_plan_theme_contains_key[16] PASSED
tests/test_B02.py::test_inv_5_plan_theme_contains_key[17] PASSED
```

### INV-6: «Итог» PLAN.md, столбец Курса I, равен суммам по таблицам Курса I (включая П5–П7)
- Тест: `tests/test_B02.py::test_inv_6_summary_equals_table_sums`
- Статус: PASS
- Код теста:
```python
def test_inv_6_summary_equals_table_sums():
    text = read(PLAN)
    itog = text[text.index("## Итог"):text.index("# Курс I ·")]
    cells = {}
    for line in itog.splitlines():
        if line.startswith("|"):
            c = split_row(line)
            cells[c[0].replace("*", "")] = c
    def course1(label):
        cell = cells[label][1].replace("*", "")
        m = re.search(r"(\d+) заняти\w* · ([\d.]+) ч", cell)
        assert m, f"не распарсилось «{label}»: {cell!r}"
        return int(m.group(1)), float(m.group(2)), cell

    rows = plan_course1_rows()
    theory = [r for _, r in rows if r["_table"] == "theory"]
    practice = [r for _, r in rows if r["_table"] == "practice"]
    th_sum = sum(float(r["Время (ч)"]) for r in theory)
    pr_sum = sum(float(r["Время (ч)"]) for r in practice)
    expected = {
        "Теоретический блок": (len(theory), th_sum),
        "Практический блок": (len(practice), pr_sum),
        "Итого": (len(theory) + len(practice), th_sum + pr_sum),
    }
    literal = {
        "Теоретический блок": "17 занятий · 30.5 ч",
        "Практический блок": "7 занятий · 13 ч",
        "Итого": "24 занятия · 43.5 ч",
    }
    for label, (cnt, hrs) in expected.items():
        n, h, cell = course1(label)
        assert (n, h) == (cnt, hrs), f"«{label}»: в «Итог» {cell!r}, по таблицам {cnt} · {hrs} ч"
        assert cell == literal[label], f"«{label}»: {cell!r} != {literal[label]!r}"
```
- Лог:
```
tests/test_B02.py::test_inv_6_summary_equals_table_sums PASSED
```

### INV-7: ADR 0003 существует и содержит подстроки; `python site/build_site.py` завершается с кодом 0
- Тесты: `tests/test_B02.py::test_inv_7_adr_0003_has_required_terms`, `tests/test_B02.py::test_inv_7_site_build_exit_zero`
- Статус: PASS
- Код теста:
```python
def test_inv_7_adr_0003_has_required_terms():
    files = glob.glob(str(ROOT / "docs" / "decisions" / "0003-*.md"))
    assert files, "нет docs/decisions/0003-*.md"
    text = read(files[0])
    for term in ["README занятия", "канонич", "10", "🛠"]:
        assert term in text, f"в ADR 0003 нет подстроки {term!r}"


def test_inv_7_site_build_exit_zero():
    r = subprocess.run(
        [sys.executable, str(ROOT / "site" / "build_site.py")],
        cwd=str(ROOT), capture_output=True, text=True, timeout=300,
    )
    assert r.returncode == 0, f"код {r.returncode}\nstderr: {r.stderr[-2000:]}"
```
- Лог:
```
tests/test_B02.py::test_inv_7_adr_0003_has_required_terms PASSED
tests/test_B02.py::test_inv_7_site_build_exit_zero PASSED
```

## Круг 2

Что изменилось:
- Спека `specs/B02.md`, INV-4: введено определение шапки (H1 `^# ` и строки паспорта `^> **` первой ячейки)
  и тела (остаток первой ячейки без этих строк + все остальные ячейки). Вводный абзац под паспортом входит в тело.
- Переписан только `test_inv_4_deps_exist_earlier_and_mentioned`. Остальные тесты `tests/test_B02.py` не менялись.
- Добавлена проверка `"**Опирается на:**" not in body`. Исключение `("П1", "02")` сохранено.
- Причина FAIL круга 1: определение тела исключало всю первую ячейку П4, где стоит «В лекции 09».
  Вывод круга 1 «лекция 09 не упомянута по номеру» был ошибочным.

### Код нового теста

```python
# INV-4 (контентный): каждый элемент существует, строго раньше текущего, и упомянут в теле ноутбука.

@pytest.mark.parametrize("num", ALL_NUMS)
def test_inv_4_deps_exist_earlier_and_mentioned(num):
    srcs = sources_for(num)
    union = []
    for f in srcs.values():
        for x in f.get("deps") or []:
            if x not in union:
                union.append(x)
    if num in LECTURES:
        assert union == [], f"у лекции {num} появилось поле «Опирается на»: {union}"
        return
    # Тело (спека, INV-4, круг 2): из ячейки 0 убираются только H1 (^# ) и строки паспорта (^> **),
    # остальной текст ячейки 0 идёт в тело; плюс все остальные ячейки.
    cells = nb_cells(CORPUS[num])
    head_lines = cell_text(cells[0]).splitlines()
    head_body = [ln for ln in head_lines if not ln.startswith("# ") and not ln.startswith("> **")]
    body = "\n".join(head_body + [cell_text(c) for c in cells[1:]])
    assert "**Опирается на:**" not in body, f"{num}: строка паспорта попала в тело ноутбука"
    cur_k = int(num[1:])
    for x in union:
        assert x in CORPUS, f"{num}: «{x}» не существует в корпусе"
        if x in LECTURES:
            earlier = True  # любая лекция раньше любого семинара
            pat = re.compile(rf"(лекци\w*|заняти\w*|практик\w*|семинар\w*)\s+{x}")
        else:
            earlier = int(x[1:]) < cur_k
            pat = re.compile(rf"(?<![\wА-Яа-я]){x}(?!\d)")
        assert earlier, f"{num}: «{x}» не раньше текущего занятия"
        if (num, x) in BODY_MENTION_EXCEPTIONS:
            continue
        assert pat.search(body), f"{num}: «{x}» не упомянут в теле ноутбука (regex {pat.pattern})"
```

### Лог круга 2 (`.venv-tests/bin/pytest tests/test_B02.py -v -k inv_4`)

```
collecting ... collected 90 items / 69 deselected / 21 selected

tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[01] PASSED [  4%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[02] PASSED [  9%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[03] PASSED [ 14%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[04] PASSED [ 19%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[05] PASSED [ 23%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[06] PASSED [ 28%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[07] PASSED [ 33%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[08] PASSED [ 38%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[09] PASSED [ 42%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[10] PASSED [ 47%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[11] PASSED [ 52%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[12] PASSED [ 57%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[13] PASSED [ 61%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[14] PASSED [ 66%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[15] PASSED [ 71%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[16] PASSED [ 76%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[17] PASSED [ 80%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[\u041f1] PASSED [ 85%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[\u041f2] PASSED [ 90%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[\u041f3] PASSED [ 95%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[\u041f4] PASSED [100%]

====================== 21 passed, 69 deselected in 0.18s =======================
```

### Полный файл `tests/test_B02.py` после круга 2

Итог: 90 passed (полный лог — в разделе «Полный лог прогона»). Корпус `tests/ -q`:
`562 passed, 2 skipped in 9.28s`.

### История: лог круга 1 (FAIL у П4, до переписывания теста)

```
_____________ test_inv_4_deps_exist_earlier_and_mentioned[П4] _____________
...
        if (num, x) in BODY_MENTION_EXCEPTIONS:
            continue
>       assert pat.search(body), f"{num}: «{x}» не упомянут в теле ноутбука (regex {pat.pattern})"
E       AssertionError: П4: «09» не упомянут в теле ноутбука (regex (лекци\w*|заняти\w*|практик\w*|семинар\w*)\s+09)
E       assert None
tests/test_B02.py:284: AssertionError
```

## Непокрытые инварианты

- В спеке B02 нет инварианта «изменены только разрешённые файлы», поэтому дифф-тест по коммитам B02 не написан.
  Список разрешённых файлов есть в разделе «Можно менять» спеки, но это ограничение, а не инвариант из раздела
  «Инварианты для тестов». Если его нужно проверять машинно, в спеку надо добавить INV-8 с явным списком файлов
  (и с правилом для учётных файлов, как в задании тестера). Дифф по коммиту 73433dd здесь не проверялся.
- Критерий приёмки 6 (ADR 0003 «фиксирует канонический источник, правило статуса и решение по 10») проверяется
  только по подстрокам INV-7. Смысл решения по 10 и правило статуса машинно не проверить.
- Критерий приёмки 1 сверяет значения «README курса / PLAN / шапка ноутбука», но у лекций шапка ноутбука
  не содержит паспорта, поэтому по лекциям сравниваются три источника; это соответствует спеке («поле может отсутствовать»).
- Интерпретация (не отклонение): в INV-4 «тело» по определению круга 2 — остаток первой ячейки без H1 и строк паспорта плюс все остальные ячейки, включая код.
  Регулярное выражение лекции не использует флаг IGNORECASE, как в спеке.

## Полный лог прогона

Прогон `.venv-tests/bin/pytest tests/test_B02.py -v` после круга 2 (python 3.12.3, pytest 9.2.0):
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
cachedir: .pytest_cache
rootdir: /root/Hypothesis-Testing-Course
collecting ... collected 90 items

tests/test_B02.py::test_corpus_has_21_lectures_and_seminars PASSED       [  1%]
tests/test_B02.py::test_inv_1_number_consistent_across_sources[01] PASSED [  2%]
tests/test_B02.py::test_inv_1_number_consistent_across_sources[02] PASSED [  3%]
tests/test_B02.py::test_inv_1_number_consistent_across_sources[03] PASSED [  4%]
tests/test_B02.py::test_inv_1_number_consistent_across_sources[04] PASSED [  5%]
tests/test_B02.py::test_inv_1_number_consistent_across_sources[05] PASSED [  6%]
tests/test_B02.py::test_inv_1_number_consistent_across_sources[06] PASSED [  7%]
tests/test_B02.py::test_inv_1_number_consistent_across_sources[07] PASSED [  8%]
tests/test_B02.py::test_inv_1_number_consistent_across_sources[08] PASSED [ 10%]
tests/test_B02.py::test_inv_1_number_consistent_across_sources[09] PASSED [ 11%]
tests/test_B02.py::test_inv_1_number_consistent_across_sources[10] PASSED [ 12%]
tests/test_B02.py::test_inv_1_number_consistent_across_sources[11] PASSED [ 13%]
tests/test_B02.py::test_inv_1_number_consistent_across_sources[12] PASSED [ 14%]
tests/test_B02.py::test_inv_1_number_consistent_across_sources[13] PASSED [ 15%]
tests/test_B02.py::test_inv_1_number_consistent_across_sources[14] PASSED [ 16%]
tests/test_B02.py::test_inv_1_number_consistent_across_sources[15] PASSED [ 17%]
tests/test_B02.py::test_inv_1_number_consistent_across_sources[16] PASSED [ 18%]
tests/test_B02.py::test_inv_1_number_consistent_across_sources[17] PASSED [ 20%]
tests/test_B02.py::test_inv_1_number_consistent_across_sources[\u041f1] PASSED [ 21%]
tests/test_B02.py::test_inv_1_number_consistent_across_sources[\u041f2] PASSED [ 22%]
tests/test_B02.py::test_inv_1_number_consistent_across_sources[\u041f3] PASSED [ 23%]
tests/test_B02.py::test_inv_1_number_consistent_across_sources[\u041f4] PASSED [ 24%]
tests/test_B02.py::test_inv_1_no_duplicate_numbers_in_tables PASSED      [ 25%]
tests/test_B02.py::test_inv_2_hours_and_status_match_target[01] PASSED   [ 26%]
tests/test_B02.py::test_inv_2_hours_and_status_match_target[02] PASSED   [ 27%]
tests/test_B02.py::test_inv_2_hours_and_status_match_target[03] PASSED   [ 28%]
tests/test_B02.py::test_inv_2_hours_and_status_match_target[04] PASSED   [ 30%]
tests/test_B02.py::test_inv_2_hours_and_status_match_target[05] PASSED   [ 31%]
tests/test_B02.py::test_inv_2_hours_and_status_match_target[06] PASSED   [ 32%]
tests/test_B02.py::test_inv_2_hours_and_status_match_target[07] PASSED   [ 33%]
tests/test_B02.py::test_inv_2_hours_and_status_match_target[08] PASSED   [ 34%]
tests/test_B02.py::test_inv_2_hours_and_status_match_target[09] PASSED   [ 35%]
tests/test_B02.py::test_inv_2_hours_and_status_match_target[10] PASSED   [ 36%]
tests/test_B02.py::test_inv_2_hours_and_status_match_target[11] PASSED   [ 37%]
tests/test_B02.py::test_inv_2_hours_and_status_match_target[12] PASSED   [ 38%]
tests/test_B02.py::test_inv_2_hours_and_status_match_target[13] PASSED   [ 40%]
tests/test_B02.py::test_inv_2_hours_and_status_match_target[14] PASSED   [ 41%]
tests/test_B02.py::test_inv_2_hours_and_status_match_target[15] PASSED   [ 42%]
tests/test_B02.py::test_inv_2_hours_and_status_match_target[16] PASSED   [ 43%]
tests/test_B02.py::test_inv_2_hours_and_status_match_target[17] PASSED   [ 44%]
tests/test_B02.py::test_inv_2_hours_and_status_match_target[\u041f1] PASSED [ 45%]
tests/test_B02.py::test_inv_2_hours_and_status_match_target[\u041f2] PASSED [ 46%]
tests/test_B02.py::test_inv_2_hours_and_status_match_target[\u041f3] PASSED [ 47%]
tests/test_B02.py::test_inv_2_hours_and_status_match_target[\u041f4] PASSED [ 48%]
tests/test_B02.py::test_inv_3_deps_agree_and_canonical[\u041f1] PASSED   [ 50%]
tests/test_B02.py::test_inv_3_deps_agree_and_canonical[\u041f2] PASSED   [ 51%]
tests/test_B02.py::test_inv_3_deps_agree_and_canonical[\u041f3] PASSED   [ 52%]
tests/test_B02.py::test_inv_3_deps_agree_and_canonical[\u041f4] PASSED   [ 53%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[01] PASSED [ 54%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[02] PASSED [ 55%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[03] PASSED [ 56%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[04] PASSED [ 57%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[05] PASSED [ 58%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[06] PASSED [ 60%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[07] PASSED [ 61%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[08] PASSED [ 62%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[09] PASSED [ 63%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[10] PASSED [ 64%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[11] PASSED [ 65%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[12] PASSED [ 66%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[13] PASSED [ 67%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[14] PASSED [ 68%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[15] PASSED [ 70%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[16] PASSED [ 71%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[17] PASSED [ 72%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[\u041f1] PASSED [ 73%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[\u041f2] PASSED [ 74%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[\u041f3] PASSED [ 75%]
tests/test_B02.py::test_inv_4_deps_exist_earlier_and_mentioned[\u041f4] PASSED [ 76%]
tests/test_B02.py::test_inv_5_plan_theory_rows_in_order PASSED           [ 77%]
tests/test_B02.py::test_inv_5_plan_theme_contains_key[01] PASSED         [ 78%]
tests/test_B02.py::test_inv_5_plan_theme_contains_key[02] PASSED         [ 80%]
tests/test_B02.py::test_inv_5_plan_theme_contains_key[03] PASSED         [ 81%]
tests/test_B02.py::test_inv_5_plan_theme_contains_key[04] PASSED         [ 82%]
tests/test_B02.py::test_inv_5_plan_theme_contains_key[05] PASSED         [ 83%]
tests/test_B02.py::test_inv_5_plan_theme_contains_key[06] PASSED         [ 84%]
tests/test_B02.py::test_inv_5_plan_theme_contains_key[07] PASSED         [ 85%]
tests/test_B02.py::test_inv_5_plan_theme_contains_key[08] PASSED         [ 86%]
tests/test_B02.py::test_inv_5_plan_theme_contains_key[09] PASSED         [ 87%]
tests/test_B02.py::test_inv_5_plan_theme_contains_key[10] PASSED         [ 88%]
tests/test_B02.py::test_inv_5_plan_theme_contains_key[11] PASSED         [ 90%]
tests/test_B02.py::test_inv_5_plan_theme_contains_key[12] PASSED         [ 91%]
tests/test_B02.py::test_inv_5_plan_theme_contains_key[13] PASSED         [ 92%]
tests/test_B02.py::test_inv_5_plan_theme_contains_key[14] PASSED         [ 93%]
tests/test_B02.py::test_inv_5_plan_theme_contains_key[15] PASSED         [ 94%]
tests/test_B02.py::test_inv_5_plan_theme_contains_key[16] PASSED         [ 95%]
tests/test_B02.py::test_inv_5_plan_theme_contains_key[17] PASSED         [ 96%]
tests/test_B02.py::test_inv_6_summary_equals_table_sums PASSED           [ 97%]
tests/test_B02.py::test_inv_7_adr_0003_has_required_terms PASSED         [ 98%]
tests/test_B02.py::test_inv_7_site_build_exit_zero PASSED                [100%]

============================== 90 passed in 1.65s ==============================
```
`tests/test_B01.py` отдельно: 386 passed, 2 skipped (включая `test_inv_8`).

Изменения тестера: созданы `tests/test_B02.py` и `reports/tester-B02.md`; дописана строка в `tests/README.md` (раздел «Что уже есть»).
Круг 2: переписан только тест INV-4 в `tests/test_B02.py`, отчёт обновлён. Файлы курса не менялись, ничего не закоммичено. Побочный эффект `site/build_site.py`: каталог `site_build/` (в `.gitignore`).
