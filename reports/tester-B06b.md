# Тест-отчёт B06b

Объект: коммит `19bd8a3` (тема `B06b:`), занятия 13, 16, 17. Спека `specs/B06b.md` ред. 2.
Тесты: `tests/test_B06b.py` (37 тестов, INV-1…INV-5). Прогон на HEAD = `19bd8a3`.
Вердикт тестера круга 1: SOME_FAIL (см. INV-3 и «Что означает FAIL» ниже). Актуальный вердикт — в разделе «Круг 2» в конце файла.

## Сводка
- Инвариантов в спеке: 5 (INV-1…INV-5)
- Покрыто тестами: 5 из 5 (37 тестов: INV-1 — 20, INV-2 — 2, INV-3 — 10, INV-4 — 4, INV-5 — 1; при подсчёте по параметрам)
- Прошло / упало (`tests/test_B06b.py`, HEAD): 36 / 1
- Прошло / упало (`tests/ -q -m "not slow"`, HEAD): 674 / 1 (+2 skipped, 5 deselected). Единственное падение — `test_B06b.py::test_inv_3_changed_md_cells_are_allowed[17]`.
- Контрольный прогон на родителе `19bd8a3^` (`B06B_REV=19bd8a3^`, INV-1): 18 упало / 2 прошло из 20.
- Вердикт тестера: **SOME_FAIL**

## Что означает FAIL (для ревьюера)
Падает `test_inv_3_changed_md_cells_are_allowed[17]`: коммит меняет ячейку 49 лекции 17
(«Что показали реальные данные? … на четвёртом взаимодействие обнаружено в 0.002% комбинаций»).
Этой ячейки нет в таблице спеки. Кодер сообщил об этом как о правке 17-c (`reports/coder-B06b.md`).

Факты, которые ревьюер должен взвесить:
1. Ячейка 49 на родителе содержит `0.002%`. Условие INV-1 для триггера `0\.002%` требует `обнаруж`
   в **каждой** такой ячейке. Значит, без правки 49 INV-1 (17, `0.002%`) падает. Правка 49 нужна,
   чтобы выполнить INV-1, но спека её не перечисляет: это противоречие внутри спеки.
2. Тест на ячейку 49 не подгонялся: по правилу задачи «если спека не разрешает ячейку 49, тест должен на ней падать».
3. Варианты решения (не тестера): (а) добавить строку 17-c в таблицу спеки и разрешить ячейку 49 в INV-3
   (тогда тест надо обновить на якорь `Что показали реальные данные`); (б) ослабить INV-1 для 17 так, чтобы
   триггер `0\.002%` относился только к ячейке с «Сравните эти цифры» (тогда правка 49 откатывается).
   Выбор между (а) и (б) — за ревьюером/форманом.

Остальные проверки на HEAD: INV-1, INV-2, INV-4, INV-5 — PASS. INV-3 (файлы коммита, код-ячейки,
структура ноутбуков) — PASS, падает только проверка разрешённых ячеек.

Пояснения по допустимым файлам INV-3: разрешены три ноутбука, `docs/PROGRESS.md`, `IMPROVEMENT-BACKLOG.md`,
`tests/test_B06b.py`, `tests/README.md`, `specs/B06b.md` и `reports/*B06b*.md` (учётные и pipeline-артефакты;
спека в списке «Можно менять» явно не называет `specs/B06b.md` и `reports/coder-B06b.md`, но они в коммите).

## По инвариантам

### INV-1: Контентный, параметризован по таблице: FORBIDDEN / CONDITIONAL / строки таблицы применены.
- Тесты: `tests/test_B06b.py::test_inv_1_forbidden`, `tests/test_B06b.py::test_inv_1_conditional`, `tests/test_B06b.py::test_inv_1_table_row_applied`
- Статус (HEAD): PASS (20 прошло, 0 упало)
- Код теста:
```python
FORBIDDEN = [
    pytest.param("13", r"HDI[^\n]{0,30}крайне сильно пересекаются", id="13-forbidden-HDI-пересекаются"),
    pytest.param("16", r"два независимых события со своими вероятностями", id="16-F1-forbidden-независимых-событий"),
    pytest.param("16", r"вероятность получить такую вероятность совместных событий", id="16-F2-forbidden-вероятность-совместных"),
    pytest.param("16", r"Её цена\s*—\s*более широкий интервал\.", id="16-HK-forbidden-цена-шире"),
    pytest.param("16", r"Röver|Rover", id="16-HK-forbidden-Röver-ссылка"),
    pytest.param("17", r"Настоящие взаимодействия редки", id="17-b-forbidden-настоящие-редки"),
]

CONDITIONAL = [
    pytest.param("13", [r"между вариантами B и C"],
                 [r"совместн", r"P\(p_B\s*>\s*p_C\)|ожидаем\w* потер"],
                 id="13-B-vs-C-совместная-апостериорная"),
    pytest.param("16", [r"P\[0\.051, 0\.051\]"], [r"глобальн", r"хотя бы в одном"],
                 id="16-F2-P0051-глобальная-H0"),
    pytest.param("16", [r"перемножени"], [r"статистик"],
                 id="16-F1-перемножение-статистика"),
    pytest.param("16", [r"масштаб\w* остатков", r"совпали"], [r"Пауле", r"момент"],
                 id="16-PM-Пауле-Мандель-момент"),
    pytest.param("16", [r"Хартунга\s*—\s*Кнаппа даёт заявленные"], [r"max\(1,\s*q\)", r"не всегда"],
                 id="16-HK-max1q-не-всегда"),
    pytest.param("17", [r"0\.002%"], [r"обнаруж"],
                 id="17-a-0002-обнаружено"),
    pytest.param("17", [r"Сравните эти цифры"], [r"нижн\w* границ", r"мощност"],
                 id="17-a-нижняя-граница-мощность"),
]

TABLE_ROWS = [
    pytest.param("13", "между вариантами B и C", id="row-13"),
    pytest.param("16", "Ответ: такие комбинации", id="row-16-F1"),
    pytest.param("16", "P[0.051, 0.051] = 0.018", id="row-16-F2"),
    pytest.param("16", "Здесь две стандартные ошибки совпали", id="row-16-PM"),
    pytest.param("16", "Модель фиксированных эффектов верна только при", id="row-16-HK"),
    pytest.param("17", "Сравните эти цифры с реальными", id="row-17-a"),
    pytest.param("17", "Настоящие взаимодействия редки", id="row-17-b"),
]

ALLOWED_CELL_ANCHORS = {
    "13": ["между вариантами B и C"],
    "16": ["Модель фиксированных эффектов верна", "Здесь две стандартные ошибки совпали",
           "Ответ: такие комбинации", "P[0.051, 0.051] = 0.018"],
    "17": ["Сравните эти цифры с реальными", "Настоящие взаимодействия редки"],
}

ALLOWED_FILES = {NB["13"], NB["16"], NB["17"], "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md",
                 "tests/test_B06b.py", "tests/README.md", "specs/B06b.md"}

pytest.mark.parametrize("key,pattern", FORBIDDEN)
def test_inv_1_forbidden(key, pattern):
    nb = _nb(REV, NB[key])
    hits = [i for i, t in _md(nb) if re.search(pattern, t, re.I)]
    assert not hits, f"[{REV}] ноутбук {key}: запрещённая формулировка «{pattern}» в ячейках {hits}"

pytest.mark.parametrize("key,trigger,required", CONDITIONAL)
def test_inv_1_conditional(key, trigger, required):
    nb = _nb(REV, NB[key])
    triggered = _md_cells_matching(nb, trigger)
    assert triggered, f"[{REV}] ноутбук {key}: триггер {trigger} не сработал ни в одной ячейке"
    bad = []
    for i, t in triggered:
        missing = [r for r in required if not re.search(r, t, re.I)]
        if missing:
            bad.append((i, missing))
    assert not bad, f"[{REV}] ноутбук {key}: в ячейках с триггером {trigger} нет требуемого (ячейка, нет): {bad}"

pytest.mark.parametrize("key,anchor", TABLE_ROWS)
def test_inv_1_table_row_applied(key, anchor):
    old = _nb(B06B_PARENT, NB[key])
    new = _nb(REV, NB[key])
    assert len(old["cells"]) == len(new["cells"])
    anchored = [i for i, t in _md(old) if anchor in t]
    assert anchored, f"якорь «{anchor}» не найден в родителе {B06B_PARENT} — строка таблицы неверно описана"
    changed = [i for i in anchored
               if _text(new["cells"][i]["source"]) != _text(old["cells"][i]["source"])]
    assert changed, f"[{REV}] строка таблицы «{anchor}»: ячейка {anchored} не изменена"

```
- Лог (HEAD, `pytest tests/test_B06b.py -v --tb=short`):
```
tests/test_B06b.py::test_inv_1_forbidden[13-forbidden-HDI-\u043f\u0435\u0440\u0435\u0441\u0435\u043a\u0430\u044e\u0442\u0441\u044f] PASSED [  2%]
tests/test_B06b.py::test_inv_1_forbidden[16-F1-forbidden-\u043d\u0435\u0437\u0430\u0432\u0438\u0441\u0438\u043c\u044b\u0445-\u0441\u043e\u0431\u044b\u0442\u0438\u0439] PASSED [  5%]
tests/test_B06b.py::test_inv_1_forbidden[16-F2-forbidden-\u0432\u0435\u0440\u043e\u044f\u0442\u043d\u043e\u0441\u0442\u044c-\u0441\u043e\u0432\u043c\u0435\u0441\u0442\u043d\u044b\u0445] PASSED [  8%]
tests/test_B06b.py::test_inv_1_forbidden[16-HK-forbidden-\u0446\u0435\u043d\u0430-\u0448\u0438\u0440\u0435] PASSED [ 10%]
tests/test_B06b.py::test_inv_1_forbidden[16-HK-forbidden-R\xf6ver-\u0441\u0441\u044b\u043b\u043a\u0430] PASSED [ 13%]
tests/test_B06b.py::test_inv_1_forbidden[17-b-forbidden-\u043d\u0430\u0441\u0442\u043e\u044f\u0449\u0438\u0435-\u0440\u0435\u0434\u043a\u0438] PASSED [ 16%]
tests/test_B06b.py::test_inv_1_conditional[13-B-vs-C-\u0441\u043e\u0432\u043c\u0435\u0441\u0442\u043d\u0430\u044f-\u0430\u043f\u043e\u0441\u0442\u0435\u0440\u0438\u043e\u0440\u043d\u0430\u044f] PASSED [ 18%]
tests/test_B06b.py::test_inv_1_conditional[16-F2-P0051-\u0433\u043b\u043e\u0431\u0430\u043b\u044c\u043d\u0430\u044f-H0] PASSED [ 21%]
tests/test_B06b.py::test_inv_1_conditional[16-F1-\u043f\u0435\u0440\u0435\u043c\u043d\u043e\u0436\u0435\u043d\u0438\u0435-\u0441\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430] PASSED [ 24%]
tests/test_B06b.py::test_inv_1_conditional[16-PM-\u041f\u0430\u0443\u043b\u0435-\u041c\u0430\u043d\u0434\u0435\u043b\u044c-\u043c\u043e\u043c\u0435\u043d\u0442] PASSED [ 27%]
tests/test_B06b.py::test_inv_1_conditional[16-HK-max1q-\u043d\u0435-\u0432\u0441\u0435\u0433\u0434\u0430] PASSED [ 29%]
tests/test_B06b.py::test_inv_1_conditional[17-a-0002-\u043e\u0431\u043d\u0430\u0440\u0443\u0436\u0435\u043d\u043e] PASSED [ 32%]
tests/test_B06b.py::test_inv_1_conditional[17-a-\u043d\u0438\u0436\u043d\u044f\u044f-\u0433\u0440\u0430\u043d\u0438\u0446\u0430-\u043c\u043e\u0449\u043d\u043e\u0441\u0442\u044c] PASSED [ 35%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-13] PASSED          [ 37%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-16-F1] PASSED       [ 40%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-16-F2] PASSED       [ 43%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-16-PM] PASSED       [ 45%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-16-HK] PASSED       [ 48%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-17-a] PASSED        [ 51%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-17-b] PASSED        [ 54%]
```

### INV-2: Контентный, по коммиту: в ячейке 13 нет «занятие NN» и нет новых номеров занятий относительно родителя.
- Тесты: `tests/test_B06b.py::test_inv_2_cell13_no_lesson_number_and_no_new_refs`, `tests/test_B06b.py::test_inv_2_detector_synthetic`
- Статус (HEAD): PASS (2 прошло, 0 упало)
- Код теста:
```python

def test_inv_2_cell13_no_lesson_number_and_no_new_refs():
    old = _nb(B06B_PARENT, NB["13"])
    new = _nb(B06B_COMMIT, NB["13"])
    assert len(old["cells"]) == len(new["cells"])
    triggered = _md_cells_matching(new, [r"между вариантами B и C"])
    assert triggered, "ячейка 13 с триггером не найдена на коммите"
    for i, t in triggered:
        assert not re.search(r"занят\w*\s+\d\d", t, re.I), f"ячейка {i}: «занятие NN» в тексте"
        old_t = _text(old["cells"][i]["source"])
        assert _lesson_refs(t) <= _lesson_refs(old_t), (
            f"ячейка {i}: номеров занятий {_lesson_refs(t)} > родитель {_lesson_refs(old_t)}")


def test_inv_2_detector_synthetic():
    assert _lesson_refs("см. занятие 13") == 1
    assert _lesson_refs("см. семинар П4") == 1
    assert _lesson_refs("число 13 без контекста") == 0

```
- Лог (HEAD, `pytest tests/test_B06b.py -v --tb=short`):
```
tests/test_B06b.py::test_inv_2_cell13_no_lesson_number_and_no_new_refs PASSED [ 56%]
tests/test_B06b.py::test_inv_2_detector_synthetic PASSED                 [ 59%]
```

### INV-3: Структурный, по коммиту: только разрешённые файлы; code-ячейки и их выводы равны родителю; изменены только ячейки таблицы; ноутбук равен родителю кроме source md.
- Тесты: `tests/test_B06b.py::test_inv_3_commit_touches_only_allowed_files`, `tests/test_B06b.py::test_inv_3_code_cells_and_outputs_unchanged`, `tests/test_B06b.py::test_inv_3_changed_md_cells_are_allowed`, `tests/test_B06b.py::test_inv_3_notebook_identical_except_md_source`
- Статус (HEAD): FAIL (9 прошло, 1 упало)
- Код теста:
```python

def test_inv_3_commit_touches_only_allowed_files():
    files = [f for f in _git("show", "--name-only", "--format=", B06B_COMMIT).splitlines() if f]
    assert files, "коммит не меняет файлов"
    bad = [f for f in files
           if f not in ALLOWED_FILES and not any(fnmatch.fnmatch(f, g) for g in ALLOWED_GLOBS)]
    assert not bad, f"коммит {B06B_COMMIT} меняет неразрешённые файлы: {bad}"

pytest.mark.parametrize("key", ["13", "16", "17"])
def test_inv_3_code_cells_and_outputs_unchanged(key):
    old = _nb(B06B_PARENT, NB[key])
    new = _nb(B06B_COMMIT, NB[key])
    assert len(old["cells"]) == len(new["cells"]), "число ячеек изменилось"
    for i, (co, cn) in enumerate(zip(old["cells"], new["cells"])):
        assert co.get("cell_type") == cn.get("cell_type"), f"ячейка {i}: тип изменился"
        if co.get("cell_type") == "code":
            assert co == cn, f"ячейка {i} (code): исходник, выводы или метаданные изменены"

pytest.mark.parametrize("key", ["13", "16", "17"])
def test_inv_3_changed_md_cells_are_allowed(key):
    """Изменённые markdown-ячейки обязаны быть ячейками строк таблицы спеки (ячейки вне таблицы — FAIL)."""
    old = _nb(B06B_PARENT, NB[key])
    new = _nb(B06B_COMMIT, NB[key])
    changed = [i for i, (co, cn) in enumerate(zip(old["cells"], new["cells"]))
               if co.get("cell_type") == "markdown"
               and _text(co.get("source")) != _text(cn.get("source"))]
    unauthorized = [i for i in changed
                    if not any(a in _text(old["cells"][i]["source"]) for a in ALLOWED_CELL_ANCHORS[key])]
    assert not unauthorized, (
        f"ноутбук {key}: изменены ячейки вне строк таблицы спеки B06b: {unauthorized} "
        f"(первые 80 симв.: {[_text(old['cells'][i]['source'])[:80] for i in unauthorized]})")

pytest.mark.parametrize("key", ["13", "16", "17"])
def test_inv_3_notebook_identical_except_md_source(key):
    """Всё, кроме source markdown-ячеек, совпадает с родителем (метаданные, id, порядок, картинки)."""
    old = _nb(B06B_PARENT, NB[key])
    new = _nb(B06B_COMMIT, NB[key])
    norm = copy.deepcopy(new)
    for i, c in enumerate(norm["cells"]):
        if c.get("cell_type") == "markdown":
            c["source"] = old["cells"][i]["source"]
    assert norm == old, "ноутбук отличается от родителя не только source markdown-ячеек"

```
- Лог (HEAD, `pytest tests/test_B06b.py -v --tb=short`):
```
tests/test_B06b.py::test_inv_3_commit_touches_only_allowed_files PASSED  [ 62%]
tests/test_B06b.py::test_inv_3_code_cells_and_outputs_unchanged[13] PASSED [ 64%]
tests/test_B06b.py::test_inv_3_code_cells_and_outputs_unchanged[16] PASSED [ 67%]
tests/test_B06b.py::test_inv_3_code_cells_and_outputs_unchanged[17] PASSED [ 70%]
tests/test_B06b.py::test_inv_3_changed_md_cells_are_allowed[13] PASSED   [ 72%]
tests/test_B06b.py::test_inv_3_changed_md_cells_are_allowed[16] PASSED   [ 75%]
tests/test_B06b.py::test_inv_3_changed_md_cells_are_allowed[17] FAILED   [ 78%]
tests/test_B06b.py::test_inv_3_notebook_identical_except_md_source[13] PASSED [ 81%]
tests/test_B06b.py::test_inv_3_notebook_identical_except_md_source[16] PASSED [ 83%]
tests/test_B06b.py::test_inv_3_notebook_identical_except_md_source[17] PASSED [ 86%]

_________________ test_inv_3_changed_md_cells_are_allowed[17] __________________
tests/test_B06b.py:214: in test_inv_3_changed_md_cells_are_allowed
    assert not unauthorized, (
E   AssertionError: ноутбук 17: изменены ячейки вне строк таблицы спеки B06b: [49] (первые 80 симв.: ['Без поправок мы получаем 86 ложных срабатываний на 17 найденных настоящих: разби'])
E   assert not [49]
```

### INV-4: Контентный «текст ⊂ выводы»: числа изменённых md-ячеек есть в выводах (HEAD) или в ячейке до правки; детектор проверен на синтетике.
- Тесты: `tests/test_B06b.py::test_inv_4_numbers_in_changed_md_cells_supported`, `tests/test_B06b.py::test_inv_4_detector_catches_synthetic_violation`
- Статус (HEAD): PASS (4 прошло, 0 упало)
- Код теста:
```python
pytest.mark.parametrize("key", ["13", "16", "17"])
def test_inv_4_numbers_in_changed_md_cells_supported(key):
    old = _nb(B06B_PARENT, NB[key])
    new = _nb(B06B_COMMIT, NB[key])
    outputs = _outputs_text(_nb("HEAD", NB[key]))
    problems = {}
    for i, (co, cn) in enumerate(zip(old["cells"], new["cells"])):
        if co.get("cell_type") != "markdown":
            continue
        ot, nt = _text(co.get("source")), _text(cn.get("source"))
        if ot == nt:
            continue
        bad = _unsupported_numbers(nt, ot, outputs)
        if bad:
            problems[i] = bad
    assert not problems, f"ноутбук {key}: числа без опоры в выводах или в ячейке до правки: {problems}"


def test_inv_4_detector_catches_synthetic_violation():
    outputs = "stream: 0.5 и 12%"
    assert _unsupported_numbers("новое 0.777 и 12%", "старое 12%", outputs) == ["0.777"]
    assert _unsupported_numbers("старое 0.5 и 12%", "старое 12%", outputs) == []
    assert _unsupported_numbers("0.50 — не то же, что 0.5", "", outputs) == ["0.50"]

```
- Лог (HEAD, `pytest tests/test_B06b.py -v --tb=short`):
```
tests/test_B06b.py::test_inv_4_numbers_in_changed_md_cells_supported[13] PASSED [ 89%]
tests/test_B06b.py::test_inv_4_numbers_in_changed_md_cells_supported[16] PASSED [ 91%]
tests/test_B06b.py::test_inv_4_numbers_in_changed_md_cells_supported[17] PASSED [ 94%]
tests/test_B06b.py::test_inv_4_detector_catches_synthetic_violation PASSED [ 97%]
```

### INV-5: Регрессия: pytest tests/ зелёный (прогон всего набора, см. лог ниже); python site/build_site.py возвращает 0.
- Тесты: `tests/test_B06b.py::test_inv_5_build_site_exit_zero`
- Статус (HEAD): PASS (1 прошло, 0 упало)
- Код теста:
```python

def test_inv_5_build_site_exit_zero():
    r = subprocess.run([sys.executable, "site/build_site.py"], cwd=ROOT, capture_output=True,
                       text=True, encoding="utf-8", timeout=900)
    assert r.returncode == 0, f"site/build_site.py: код {r.returncode}\n{r.stderr[-2000:]}"

```
- Лог (HEAD, `pytest tests/test_B06b.py -v --tb=short`):
```
tests/test_B06b.py::test_inv_5_build_site_exit_zero PASSED               [100%]
```


### Контрольный прогон INV-1 на родителе `19bd8a3^`
Команда: `B06B_REV=19bd8a3^ .venv-tests/bin/pytest tests/test_B06b.py -k inv_1 -v`
Итог: `================= 18 failed, 2 passed, 17 deselected in 1.93s ==================`

Статусы:
```
tests/test_B06b.py::test_inv_1_forbidden[13-forbidden-HDI-\u043f\u0435\u0440\u0435\u0441\u0435\u043a\u0430\u044e\u0442\u0441\u044f] FAILED [  5%]
tests/test_B06b.py::test_inv_1_forbidden[16-F1-forbidden-\u043d\u0435\u0437\u0430\u0432\u0438\u0441\u0438\u043c\u044b\u0445-\u0441\u043e\u0431\u044b\u0442\u0438\u0439] FAILED [ 10%]
tests/test_B06b.py::test_inv_1_forbidden[16-F2-forbidden-\u0432\u0435\u0440\u043e\u044f\u0442\u043d\u043e\u0441\u0442\u044c-\u0441\u043e\u0432\u043c\u0435\u0441\u0442\u043d\u044b\u0445] FAILED [ 15%]
tests/test_B06b.py::test_inv_1_forbidden[16-HK-forbidden-\u0446\u0435\u043d\u0430-\u0448\u0438\u0440\u0435] FAILED [ 20%]
tests/test_B06b.py::test_inv_1_forbidden[16-HK-forbidden-R\xf6ver-\u0441\u0441\u044b\u043b\u043a\u0430] PASSED [ 25%]
tests/test_B06b.py::test_inv_1_forbidden[17-b-forbidden-\u043d\u0430\u0441\u0442\u043e\u044f\u0449\u0438\u0435-\u0440\u0435\u0434\u043a\u0438] FAILED [ 30%]
tests/test_B06b.py::test_inv_1_conditional[13-B-vs-C-\u0441\u043e\u0432\u043c\u0435\u0441\u0442\u043d\u0430\u044f-\u0430\u043f\u043e\u0441\u0442\u0435\u0440\u0438\u043e\u0440\u043d\u0430\u044f] FAILED [ 35%]
tests/test_B06b.py::test_inv_1_conditional[16-F2-P0051-\u0433\u043b\u043e\u0431\u0430\u043b\u044c\u043d\u0430\u044f-H0] FAILED [ 40%]
tests/test_B06b.py::test_inv_1_conditional[16-F1-\u043f\u0435\u0440\u0435\u043c\u043d\u043e\u0436\u0435\u043d\u0438\u0435-\u0441\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430] PASSED [ 45%]
tests/test_B06b.py::test_inv_1_conditional[16-PM-\u041f\u0430\u0443\u043b\u0435-\u041c\u0430\u043d\u0434\u0435\u043b\u044c-\u043c\u043e\u043c\u0435\u043d\u0442] FAILED [ 50%]
tests/test_B06b.py::test_inv_1_conditional[16-HK-max1q-\u043d\u0435-\u0432\u0441\u0435\u0433\u0434\u0430] FAILED [ 55%]
tests/test_B06b.py::test_inv_1_conditional[17-a-0002-\u043e\u0431\u043d\u0430\u0440\u0443\u0436\u0435\u043d\u043e] FAILED [ 60%]
tests/test_B06b.py::test_inv_1_conditional[17-a-\u043d\u0438\u0436\u043d\u044f\u044f-\u0433\u0440\u0430\u043d\u0438\u0446\u0430-\u043c\u043e\u0449\u043d\u043e\u0441\u0442\u044c] FAILED [ 65%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-13] FAILED          [ 70%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-16-F1] FAILED       [ 75%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-16-F2] FAILED       [ 80%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-16-PM] FAILED       [ 85%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-16-HK] FAILED       [ 90%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-17-a] FAILED        [ 95%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-17-b] FAILED        [100%]
```

Два теста на родителе проходят. Это не покрытие-дефект, а слабость правила:
- `test_inv_1_forbidden[16-HK-forbidden-Röver-ссылка]`: Röver на родителе тоже нет, запрет ничего не различает;
  проверка на «не вставлено» на коммите выполнена, но не дискриминирует.
- `test_inv_1_conditional[16-F1-перемножение-статистика]`: на родителе в ячейке 31 слово «статистика»
  есть в другом предложении («Эта суммарная статистика χ²…»). Требование `статистик` в триггерной ячейке
  выполняется без правки. Дискриминирует здесь FORBIDDEN-строка F1 и строка таблицы `row-16-F1`.
  Для будущей спеки: требовать более точную формулировку (например, `произведение.{0,40}статистик`).

Полный лог родительского прогона (INV-1, `-k inv_1`, `--tb=short`) сохранён в scratchpad:
`/tmp/claude-0/-root-Hypothesis-Testing-Course/4a53bf33-a7ca-458b-ab1b-a1293ce4774d/scratchpad/parent_full.txt`.

## Непокрытые инварианты
- Полностью непокрытых нет. Машинно не проверяются только содержательные формулировки (правильность
  математики текста: «Фишер», «Пауле — Мандель», «HK»). Тест проверяет наличие/отсутствие формулировок и
  якорей, а не верность вывода. Для этого нужна проверка статистиком (ревьюер, skill `stats-review`).
- Ячейки 13 с PyMC не исполнялись (спека запрещает перевыполнение code-ячеек); проверяется только текст и неизменность code-ячеек.
- INV-5, пункт «pytest tests/ зелёный», проверен прогоном всего набора (см. лог ниже), а не отдельным тестом
  (тест, вызывающий pytest из pytest, не делается).
- Наблюдение (не падение): `test_inv_5_build_site_exit_zero` один раз упал в параллельном прогоне:
  другой процесс pytest (`test_B01–B03`, тоже запускают `site/build_site.py`) одновременно делал
  `shutil.rmtree(site_build)` — `OSError: Directory not empty: 'docs'`. Изолированный запуск и повтор: PASS.
  Это гонка на общем каталоге `site_build/`, не нарушение инварианта. В финальном прогоне его не было.

## Полный лог прогона
Файл `tests/test_B06b.py` на HEAD (`pytest tests/test_B06b.py -v --tb=short -p no:cacheprovider`):
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 37 items

tests/test_B06b.py::test_inv_1_forbidden[13-forbidden-HDI-\u043f\u0435\u0440\u0435\u0441\u0435\u043a\u0430\u044e\u0442\u0441\u044f] PASSED [  2%]
tests/test_B06b.py::test_inv_1_forbidden[16-F1-forbidden-\u043d\u0435\u0437\u0430\u0432\u0438\u0441\u0438\u043c\u044b\u0445-\u0441\u043e\u0431\u044b\u0442\u0438\u0439] PASSED [  5%]
tests/test_B06b.py::test_inv_1_forbidden[16-F2-forbidden-\u0432\u0435\u0440\u043e\u044f\u0442\u043d\u043e\u0441\u0442\u044c-\u0441\u043e\u0432\u043c\u0435\u0441\u0442\u043d\u044b\u0445] PASSED [  8%]
tests/test_B06b.py::test_inv_1_forbidden[16-HK-forbidden-\u0446\u0435\u043d\u0430-\u0448\u0438\u0440\u0435] PASSED [ 10%]
tests/test_B06b.py::test_inv_1_forbidden[16-HK-forbidden-R\xf6ver-\u0441\u0441\u044b\u043b\u043a\u0430] PASSED [ 13%]
tests/test_B06b.py::test_inv_1_forbidden[17-b-forbidden-\u043d\u0430\u0441\u0442\u043e\u044f\u0449\u0438\u0435-\u0440\u0435\u0434\u043a\u0438] PASSED [ 16%]
tests/test_B06b.py::test_inv_1_conditional[13-B-vs-C-\u0441\u043e\u0432\u043c\u0435\u0441\u0442\u043d\u0430\u044f-\u0430\u043f\u043e\u0441\u0442\u0435\u0440\u0438\u043e\u0440\u043d\u0430\u044f] PASSED [ 18%]
tests/test_B06b.py::test_inv_1_conditional[16-F2-P0051-\u0433\u043b\u043e\u0431\u0430\u043b\u044c\u043d\u0430\u044f-H0] PASSED [ 21%]
tests/test_B06b.py::test_inv_1_conditional[16-F1-\u043f\u0435\u0440\u0435\u043c\u043d\u043e\u0436\u0435\u043d\u0438\u0435-\u0441\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430] PASSED [ 24%]
tests/test_B06b.py::test_inv_1_conditional[16-PM-\u041f\u0430\u0443\u043b\u0435-\u041c\u0430\u043d\u0434\u0435\u043b\u044c-\u043c\u043e\u043c\u0435\u043d\u0442] PASSED [ 27%]
tests/test_B06b.py::test_inv_1_conditional[16-HK-max1q-\u043d\u0435-\u0432\u0441\u0435\u0433\u0434\u0430] PASSED [ 29%]
tests/test_B06b.py::test_inv_1_conditional[17-a-0002-\u043e\u0431\u043d\u0430\u0440\u0443\u0436\u0435\u043d\u043e] PASSED [ 32%]
tests/test_B06b.py::test_inv_1_conditional[17-a-\u043d\u0438\u0436\u043d\u044f\u044f-\u0433\u0440\u0430\u043d\u0438\u0446\u0430-\u043c\u043e\u0449\u043d\u043e\u0441\u0442\u044c] PASSED [ 35%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-13] PASSED          [ 37%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-16-F1] PASSED       [ 40%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-16-F2] PASSED       [ 43%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-16-PM] PASSED       [ 45%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-16-HK] PASSED       [ 48%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-17-a] PASSED        [ 51%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-17-b] PASSED        [ 54%]
tests/test_B06b.py::test_inv_2_cell13_no_lesson_number_and_no_new_refs PASSED [ 56%]
tests/test_B06b.py::test_inv_2_detector_synthetic PASSED                 [ 59%]
tests/test_B06b.py::test_inv_3_commit_touches_only_allowed_files PASSED  [ 62%]
tests/test_B06b.py::test_inv_3_code_cells_and_outputs_unchanged[13] PASSED [ 64%]
tests/test_B06b.py::test_inv_3_code_cells_and_outputs_unchanged[16] PASSED [ 67%]
tests/test_B06b.py::test_inv_3_code_cells_and_outputs_unchanged[17] PASSED [ 70%]
tests/test_B06b.py::test_inv_3_changed_md_cells_are_allowed[13] PASSED   [ 72%]
tests/test_B06b.py::test_inv_3_changed_md_cells_are_allowed[16] PASSED   [ 75%]
tests/test_B06b.py::test_inv_3_changed_md_cells_are_allowed[17] FAILED   [ 78%]
tests/test_B06b.py::test_inv_3_notebook_identical_except_md_source[13] PASSED [ 81%]
tests/test_B06b.py::test_inv_3_notebook_identical_except_md_source[16] PASSED [ 83%]
tests/test_B06b.py::test_inv_3_notebook_identical_except_md_source[17] PASSED [ 86%]
tests/test_B06b.py::test_inv_4_numbers_in_changed_md_cells_supported[13] PASSED [ 89%]
tests/test_B06b.py::test_inv_4_numbers_in_changed_md_cells_supported[16] PASSED [ 91%]
tests/test_B06b.py::test_inv_4_numbers_in_changed_md_cells_supported[17] PASSED [ 94%]
tests/test_B06b.py::test_inv_4_detector_catches_synthetic_violation PASSED [ 97%]
tests/test_B06b.py::test_inv_5_build_site_exit_zero PASSED               [100%]

=================================== FAILURES ===================================
_________________ test_inv_3_changed_md_cells_are_allowed[17] __________________
tests/test_B06b.py:214: in test_inv_3_changed_md_cells_are_allowed
    assert not unauthorized, (
E   AssertionError: ноутбук 17: изменены ячейки вне строк таблицы спеки B06b: [49] (первые 80 симв.: ['Без поправок мы получаем 86 ложных срабатываний на 17 найденных настоящих: разби'])
E   assert not [49]
=========================== short test summary info ============================
FAILED tests/test_B06b.py::test_inv_3_changed_md_cells_are_allowed[17] - Asse...
========================= 1 failed, 36 passed in 4.75s =========================
```

Набор `tests/ -q -m "not slow"` на HEAD:
```
1 failed, 674 passed, 2 skipped, 5 deselected in 108.53s (0:01:48)
```


---

## Круг 2 (спека ред. 3, коммиты 0ec55cd и 588ea8b)

Объект: `specs/B06b.md` ред. 3; код-коммит круга 2 `0ec55cd` (13, 16, 17); коммит `588ea8b` — только отчёт кодера.
Тесты обновлены строго под ред. 3 (`tests/test_B06b.py`, 43 теста).

### Вердикт тестера круга 2: ALL_PASS
- `tests/test_B06b.py -v` на HEAD (588ea8b): **43 passed**, 0 failed.
- Полный корпус не запускался (по указанию формана: ревьюеры работают параллельно).
- Прежний FAIL (ячейка 49, «17-c») снят: строка 17-c есть в таблице спеки ред. 3, и `ALLOWED_CELL_ANCHORS["17"]`
  содержит «Что показали реальные данные». Тест INV-3 на разрешённые ячейки проходит.

### Что изменилось в тестах
- FORBIDDEN: добавлены `13 это и делает Подход 2`, `16 p-value не вероятност`, `16 не «?вероятность совместного появления`,
  `17 нижн\w* границ` (перенесён из CONDITIONAL).
- CONDITIONAL: 16-F1 → `Произведение p-value[^.]{0,20}статистик` и `не мета-p-value|не является мета`;
  16-PM добавлен `положительн`; 17-a → `мощн`, `ложн`, `не распространённост`; 17 `0.002%` → `обнаруж` (ячейки 49, 54, 61).
- TABLE_ROWS: 8 строк (добавлена row-17-c).
- Новый `test_inv_1_forbidden_vs_required`: FORBIDDEN не матчит дословные тексты «Стало» (STALO), каждая CONDITIONAL-регулярка
  своего ноутбука находит совпадение в «Стало». Для 13, 16-F1, 16-F2, 16-PM, 16-HK, 17-a, 17-b, 17-c в STALO взяты дословные
  фрагменты спеки; где триггер стоит в ведущей фразе ячейки, эта фраза добавлена к «Стало» (иначе триггер не сработал бы).
- INV-2…INV-4 теперь сравнивают **базу** `19bd8a3^` с **концом круга 2** `0ec55cd` (накопленные изменения задачи);
  INV-3 по файлам проверяет все коммиты задачи `19bd8a3`, `0ec55cd`, `588ea8b`. Причина: круг 1 и круг 2 меняют
  одни и те же ячейки, и сравнение только с одним родителем пропустило бы правки круга 1.
- В ALLOWED_FILES нет изменений: `reports/*B06b*.md` покрывает `reports/reviewer-B06b.md`.

### Демонстрация: INV-1 падает на состояниях до круга 2
Команды: `B06B_REV=19bd8a3 pytest tests/test_B06b.py -k inv_1 -v` и `B06B_REV=19bd8a3^ ...`.

- Состояние круга 1 (`19bd8a3`): **7 упало / 19 прошло** из 26 тестов INV-1. Падают новые правила 17 и 16-F1:
```
============================= test session starts ==============================
tests/test_B06b.py::test_inv_1_forbidden[13-forbidden-HDI-\u043f\u0435\u0440\u0435\u0441\u0435\u043a\u0430\u044e\u0442\u0441\u044f] PASSED [  3%]
tests/test_B06b.py::test_inv_1_forbidden[13-forbidden-\u041f\u043e\u0434\u0445\u043e\u04342-\u0434\u0435\u043b\u0430\u0435\u0442] FAILED [  7%]
tests/test_B06b.py::test_inv_1_forbidden[16-F1-forbidden-\u043d\u0435\u0437\u0430\u0432\u0438\u0441\u0438\u043c\u044b\u0445-\u0441\u043e\u0431\u044b\u0442\u0438\u0439] PASSED [ 11%]
tests/test_B06b.py::test_inv_1_forbidden[16-F2-forbidden-\u0432\u0435\u0440\u043e\u044f\u0442\u043d\u043e\u0441\u0442\u044c-\u0441\u043e\u0432\u043c\u0435\u0441\u0442\u043d\u044b\u0445] PASSED [ 15%]
tests/test_B06b.py::test_inv_1_forbidden[16-HK-forbidden-\u0446\u0435\u043d\u0430-\u0448\u0438\u0440\u0435] PASSED [ 19%]
tests/test_B06b.py::test_inv_1_forbidden[16-F1-forbidden-p-value-\u043d\u0435-\u0432\u0435\u0440\u043e\u044f\u0442\u043d\u043e\u0441\u0442\u044c] FAILED [ 23%]
tests/test_B06b.py::test_inv_1_forbidden[16-F1-forbidden-\u0441\u043e\u0432\u043c\u0435\u0441\u0442\u043d\u043e\u0433\u043e-\u043f\u043e\u044f\u0432\u043b\u0435\u043d\u0438\u044f] FAILED [ 26%]
tests/test_B06b.py::test_inv_1_forbidden[16-HK-forbidden-R\xf6ver-\u0441\u0441\u044b\u043b\u043a\u0430] PASSED [ 30%]
tests/test_B06b.py::test_inv_1_forbidden[17-b-forbidden-\u043d\u0430\u0441\u0442\u043e\u044f\u0449\u0438\u0435-\u0440\u0435\u0434\u043a\u0438] PASSED [ 34%]
tests/test_B06b.py::test_inv_1_forbidden[17-ab-forbidden-\u043d\u0438\u0436\u043d\u044f\u044f-\u0433\u0440\u0430\u043d\u0438\u0446\u0430] FAILED [ 38%]
tests/test_B06b.py::test_inv_1_conditional[13-B-vs-C-\u0441\u043e\u0432\u043c\u0435\u0441\u0442\u043d\u0430\u044f-\u0430\u043f\u043e\u0441\u0442\u0435\u0440\u0438\u043e\u0440\u043d\u0430\u044f] PASSED [ 42%]
tests/test_B06b.py::test_inv_1_conditional[16-F2-P0051-\u0433\u043b\u043e\u0431\u0430\u043b\u044c\u043d\u0430\u044f-H0] PASSED [ 46%]
tests/test_B06b.py::test_inv_1_conditional[16-F1-\u043f\u0435\u0440\u0435\u043c\u043d\u043e\u0436\u0435\u043d\u0438\u0435-\u0441\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430-\u043d\u0435-\u043c\u0435\u0442\u0430] FAILED [ 50%]
tests/test_B06b.py::test_inv_1_conditional[16-PM-\u041f\u0430\u0443\u043b\u0435-\u041c\u0430\u043d\u0434\u0435\u043b\u044c-\u043c\u043e\u043c\u0435\u043d\u0442-\u043f\u043e\u043b\u043e\u0436\u0438\u0442\u0435\u043b\u044c\u043d] FAILED [ 53%]
tests/test_B06b.py::test_inv_1_conditional[16-HK-max1q-\u043d\u0435-\u0432\u0441\u0435\u0433\u0434\u0430] PASSED [ 57%]
tests/test_B06b.py::test_inv_1_conditional[17-ac-0002-\u043e\u0431\u043d\u0430\u0440\u0443\u0436\u0435\u043d\u043e] PASSED [ 61%]
tests/test_B06b.py::test_inv_1_conditional[17-a-\u043c\u043e\u0449\u043d-\u043b\u043e\u0436\u043d-\u043d\u0435-\u0440\u0430\u0441\u043f\u0440\u043e\u0441\u0442\u0440\u0430\u043d\u0451\u043d\u043d\u043e\u0441\u0442\u044c] FAILED [ 65%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-13] PASSED          [ 69%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-16-F1] PASSED       [ 73%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-16-F2] PASSED       [ 76%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-16-PM] PASSED       [ 80%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-16-HK] PASSED       [ 84%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-17-a] PASSED        [ 88%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-17-b] PASSED        [ 92%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-17-c] PASSED        [ 96%]
tests/test_B06b.py::test_inv_1_forbidden_vs_required PASSED              [100%]
=================================== FAILURES ===================================
E   AssertionError: [19bd8a3] ноутбук 13: запрещённая формулировка «это и делает Подход 2» в ячейках [101]
E   AssertionError: [19bd8a3] ноутбук 16: запрещённая формулировка «p-value не вероятност» в ячейках [31]
E   AssertionError: [19bd8a3] ноутбук 16: запрещённая формулировка «не «?вероятность совместного появления» в ячейках [31]
E   AssertionError: [19bd8a3] ноутбук 17: запрещённая формулировка «нижн\w* границ» в ячейках [54, 61]
E   AssertionError: [19bd8a3] ноутбук 16: в ячейках с триггером ['перемножени'] нет требуемого (ячейка, нет): [(31, ['не мета-p-value|не является мета'])]
E   AssertionError: [19bd8a3] ноутбук 16: в ячейках с триггером ['масштаб\\w* остатков', 'совпали'] нет требуемого (ячейка, нет): [(27, ['положительн'])]
E   AssertionError: [19bd8a3] ноутбук 17: в ячейках с триггером ['Сравните эти цифры'] нет требуемого (ячейка, нет): [(54, ['ложн', 'не распространённост'])]
=========================== short test summary info ============================
================= 7 failed, 19 passed, 17 deselected in 1.83s ==================
```
  Упавшие тесты: `test_inv_1_forbidden[17-ab-…нижняя-граница]`, `test_inv_1_forbidden[16-F1-…p-value-не-вероятность]`,
  `test_inv_1_forbidden[16-F1-…совместного-появления]`, `test_inv_1_forbidden[13-…Подход2]`,
  `test_inv_1_conditional[16-F1-перемножение-статистика-не-мета]`, `test_inv_1_conditional[16-PM-…положительн]`,
  `test_inv_1_conditional[17-a-мощн-ложн-не-распространённость]`.

- Родитель первого коммита (`19bd8a3^`): **20 упало / 6 прошло** из 26. Прошли: четыре FORBIDDEN-правила, формулировки
  которых появились только в круге 1 (`13 Подход 2`, `16-F1 p-value не вероятност`, `16-F1 совместного появления`,
  `17 нижн\w* границ`), плюс `16-HK Röver` (на родителе этой строки тоже нет) и самопроверка `test_inv_1_forbidden_vs_required`.
  Эти FORBIDDEN на родителе не дискриминируют; падают CONDITIONAL и строки таблицы.
```
============================= test session starts ==============================
tests/test_B06b.py::test_inv_1_forbidden[13-forbidden-HDI-\u043f\u0435\u0440\u0435\u0441\u0435\u043a\u0430\u044e\u0442\u0441\u044f] FAILED [  3%]
tests/test_B06b.py::test_inv_1_forbidden[13-forbidden-\u041f\u043e\u0434\u0445\u043e\u04342-\u0434\u0435\u043b\u0430\u0435\u0442] PASSED [  7%]
tests/test_B06b.py::test_inv_1_forbidden[16-F1-forbidden-\u043d\u0435\u0437\u0430\u0432\u0438\u0441\u0438\u043c\u044b\u0445-\u0441\u043e\u0431\u044b\u0442\u0438\u0439] FAILED [ 11%]
tests/test_B06b.py::test_inv_1_forbidden[16-F2-forbidden-\u0432\u0435\u0440\u043e\u044f\u0442\u043d\u043e\u0441\u0442\u044c-\u0441\u043e\u0432\u043c\u0435\u0441\u0442\u043d\u044b\u0445] FAILED [ 15%]
tests/test_B06b.py::test_inv_1_forbidden[16-HK-forbidden-\u0446\u0435\u043d\u0430-\u0448\u0438\u0440\u0435] FAILED [ 19%]
tests/test_B06b.py::test_inv_1_forbidden[16-F1-forbidden-p-value-\u043d\u0435-\u0432\u0435\u0440\u043e\u044f\u0442\u043d\u043e\u0441\u0442\u044c] PASSED [ 23%]
tests/test_B06b.py::test_inv_1_forbidden[16-F1-forbidden-\u0441\u043e\u0432\u043c\u0435\u0441\u0442\u043d\u043e\u0433\u043e-\u043f\u043e\u044f\u0432\u043b\u0435\u043d\u0438\u044f] PASSED [ 26%]
tests/test_B06b.py::test_inv_1_forbidden[16-HK-forbidden-R\xf6ver-\u0441\u0441\u044b\u043b\u043a\u0430] PASSED [ 30%]
tests/test_B06b.py::test_inv_1_forbidden[17-b-forbidden-\u043d\u0430\u0441\u0442\u043e\u044f\u0449\u0438\u0435-\u0440\u0435\u0434\u043a\u0438] FAILED [ 34%]
tests/test_B06b.py::test_inv_1_forbidden[17-ab-forbidden-\u043d\u0438\u0436\u043d\u044f\u044f-\u0433\u0440\u0430\u043d\u0438\u0446\u0430] PASSED [ 38%]
tests/test_B06b.py::test_inv_1_conditional[13-B-vs-C-\u0441\u043e\u0432\u043c\u0435\u0441\u0442\u043d\u0430\u044f-\u0430\u043f\u043e\u0441\u0442\u0435\u0440\u0438\u043e\u0440\u043d\u0430\u044f] FAILED [ 42%]
tests/test_B06b.py::test_inv_1_conditional[16-F2-P0051-\u0433\u043b\u043e\u0431\u0430\u043b\u044c\u043d\u0430\u044f-H0] FAILED [ 46%]
tests/test_B06b.py::test_inv_1_conditional[16-F1-\u043f\u0435\u0440\u0435\u043c\u043d\u043e\u0436\u0435\u043d\u0438\u0435-\u0441\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430-\u043d\u0435-\u043c\u0435\u0442\u0430] FAILED [ 50%]
tests/test_B06b.py::test_inv_1_conditional[16-PM-\u041f\u0430\u0443\u043b\u0435-\u041c\u0430\u043d\u0434\u0435\u043b\u044c-\u043c\u043e\u043c\u0435\u043d\u0442-\u043f\u043e\u043b\u043e\u0436\u0438\u0442\u0435\u043b\u044c\u043d] FAILED [ 53%]
tests/test_B06b.py::test_inv_1_conditional[16-HK-max1q-\u043d\u0435-\u0432\u0441\u0435\u0433\u0434\u0430] FAILED [ 57%]
tests/test_B06b.py::test_inv_1_conditional[17-ac-0002-\u043e\u0431\u043d\u0430\u0440\u0443\u0436\u0435\u043d\u043e] FAILED [ 61%]
tests/test_B06b.py::test_inv_1_conditional[17-a-\u043c\u043e\u0449\u043d-\u043b\u043e\u0436\u043d-\u043d\u0435-\u0440\u0430\u0441\u043f\u0440\u043e\u0441\u0442\u0440\u0430\u043d\u0451\u043d\u043d\u043e\u0441\u0442\u044c] FAILED [ 65%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-13] FAILED          [ 69%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-16-F1] FAILED       [ 73%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-16-F2] FAILED       [ 76%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-16-PM] FAILED       [ 80%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-16-HK] FAILED       [ 84%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-17-a] FAILED        [ 88%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-17-b] FAILED        [ 92%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-17-c] FAILED        [ 96%]
tests/test_B06b.py::test_inv_1_forbidden_vs_required PASSED              [100%]
=================================== FAILURES ===================================
E   AssertionError: [19bd8a3^] ноутбук 13: запрещённая формулировка «HDI[^\n]{0,30}крайне сильно пересекаются» в ячейках [101]
E   AssertionError: [19bd8a3^] ноутбук 16: запрещённая формулировка «два независимых события со своими вероятностями» в ячейках [31]
E   AssertionError: [19bd8a3^] ноутбук 16: запрещённая формулировка «вероятность получить такую вероятность совместных событий» в ячейках [31]
E   AssertionError: [19bd8a3^] ноутбук 16: запрещённая формулировка «Её цена\s*—\s*более широкий интервал\.» в ячейках [15]
E   AssertionError: [19bd8a3^] ноутбук 17: запрещённая формулировка «Настоящие взаимодействия редки» в ячейках [61]
E   AssertionError: [19bd8a3^] ноутбук 13: в ячейках с триггером ['между вариантами B и C'] нет требуемого (ячейка, нет): [(101, ['совместн', 'P\\(p_B\\s*>\\s*p_C\\)|ожидаем\\w* потер'])]
E   AssertionError: [19bd8a3^] ноутбук 16: в ячейках с триггером ['P\\[0\\.051, 0\\.051\\]'] нет требуемого (ячейка, нет): [(31, ['глобальн', 'хотя бы в одном'])]
E   AssertionError: [19bd8a3^] ноутбук 16: в ячейках с триггером ['перемножени'] нет требуемого (ячейка, нет): [(31, ['Произведение p-value[^.]{0,20}статистик', 'не мета-p-value|не является мета'])]
E   AssertionError: [19bd8a3^] ноутбук 16: в ячейках с триггером ['масштаб\\w* остатков', 'совпали'] нет требуемого (ячейка, нет): [(27, ['Пауле', 'момент', 'положительн'])]
E   AssertionError: [19bd8a3^] ноутбук 16: в ячейках с триггером ['Хартунга\\s*—\\s*Кнаппа даёт заявленные'] нет требуемого (ячейка, нет): [(15, ['max\\(1,\\s*q\\)', 'не всегда'])]
E   AssertionError: [19bd8a3^] ноутбук 17: в ячейках с триггером ['0\\.002%'] нет требуемого (ячейка, нет): [(49, ['обнаруж']), (54, ['обнаруж']), (61, ['обнаруж'])]
E   AssertionError: [19bd8a3^] ноутбук 17: в ячейках с триггером ['Сравните эти цифры'] нет требуемого (ячейка, нет): [(54, ['ложн', 'не распространённост'])]
E   AssertionError: [19bd8a3^] строка таблицы «между вариантами B и C»: ячейка [101] не изменена относительно 19bd8a3^
E   AssertionError: [19bd8a3^] строка таблицы «Ответ: такие комбинации»: ячейка [31] не изменена относительно 19bd8a3^
E   AssertionError: [19bd8a3^] строка таблицы «P[0.051, 0.051] = 0.018»: ячейка [31] не изменена относительно 19bd8a3^
E   AssertionError: [19bd8a3^] строка таблицы «Здесь две стандартные ошибки совпали»: ячейка [27] не изменена относительно 19bd8a3^
E   AssertionError: [19bd8a3^] строка таблицы «Модель фиксированных эффектов верна только при»: ячейка [15] не изменена относительно 19bd8a3^
E   AssertionError: [19bd8a3^] строка таблицы «Сравните эти цифры с реальными»: ячейка [54] не изменена относительно 19bd8a3^
E   AssertionError: [19bd8a3^] строка таблицы «Настоящие взаимодействия редки»: ячейка [61] не изменена относительно 19bd8a3^
E   AssertionError: [19bd8a3^] строка таблицы «Что показали реальные данные»: ячейка [49] не изменена относительно 19bd8a3^
=========================== short test summary info ============================
================= 20 failed, 6 passed, 17 deselected in 1.95s ==================
```

Полный лог (`-k inv_1`, `--tb=short`): `/tmp/claude-0/-root-Hypothesis-Testing-Course/4a53bf33-a7ca-458b-ab1b-a1293ce4774d/scratchpad/r2_rev_19bd8a3.txt` и `/tmp/claude-0/-root-Hypothesis-Testing-Course/4a53bf33-a7ca-458b-ab1b-a1293ce4774d/scratchpad/r2_rev_19bd8a3p.txt`.

### Код изменённых таблиц и новых проверок (`tests/test_B06b.py`, ред. 3)
```python
FORBIDDEN = [
    pytest.param("13", r"HDI[^\n]{0,30}крайне сильно пересекаются", id="13-forbidden-HDI-пересекаются"),
    pytest.param("13", r"это и делает Подход 2", id="13-forbidden-Подход2-делает"),
    pytest.param("16", r"два независимых события со своими вероятностями", id="16-F1-forbidden-независимых-событий"),
    pytest.param("16", r"вероятность получить такую вероятность совместных событий", id="16-F2-forbidden-вероятность-совместных"),
    pytest.param("16", r"Её цена\s*—\s*более широкий интервал\.", id="16-HK-forbidden-цена-шире"),
    pytest.param("16", r"p-value не вероятност", id="16-F1-forbidden-p-value-не-вероятность"),
    pytest.param("16", r"не «?вероятность совместного появления", id="16-F1-forbidden-совместного-появления"),
    pytest.param("16", r"Röver|Rover", id="16-HK-forbidden-Röver-ссылка"),
    pytest.param("17", r"Настоящие взаимодействия редки", id="17-b-forbidden-настоящие-редки"),
    pytest.param("17", r"нижн\w* границ", id="17-ab-forbidden-нижняя-граница"),
]

CONDITIONAL = [
    pytest.param("13", [r"между вариантами B и C"],
                 [r"совместн", r"P\(p_B\s*>\s*p_C\)|ожидаем\w* потер"],
                 id="13-B-vs-C-совместная-апостериорная"),
    pytest.param("16", [r"P\[0\.051, 0\.051\]"], [r"глобальн", r"хотя бы в одном"],
                 id="16-F2-P0051-глобальная-H0"),
    pytest.param("16", [r"перемножени"],
                 [r"Произведение p-value[^.]{0,20}статистик", r"не мета-p-value|не является мета"],
                 id="16-F1-перемножение-статистика-не-мета"),
    pytest.param("16", [r"масштаб\w* остатков", r"совпали"], [r"Пауле", r"момент", r"положительн"],
                 id="16-PM-Пауле-Мандель-момент-положительн"),
    pytest.param("16", [r"Хартунга\s*—\s*Кнаппа даёт заявленные"], [r"max\(1,\s*q\)", r"не всегда"],
                 id="16-HK-max1q-не-всегда"),
    pytest.param("17", [r"0\.002%"], [r"обнаруж"],
                 id="17-ac-0002-обнаружено"),
    pytest.param("17", [r"Сравните эти цифры"], [r"мощн", r"ложн", r"не распространённост"],
                 id="17-a-мощн-ложн-не-распространённость"),
]

TABLE_ROWS = [
    pytest.param("13", "между вариантами B и C", id="row-13"),
    pytest.param("16", "Ответ: такие комбинации", id="row-16-F1"),
    pytest.param("16", "P[0.051, 0.051] = 0.018", id="row-16-F2"),
    pytest.param("16", "Здесь две стандартные ошибки совпали", id="row-16-PM"),
    pytest.param("16", "Модель фиксированных эффектов верна только при", id="row-16-HK"),
    pytest.param("17", "Сравните эти цифры с реальными", id="row-17-a"),
    pytest.param("17", "Настоящие взаимодействия редки", id="row-17-b"),
    pytest.param("17", "Что показали реальные данные", id="row-17-c"),
]

ALLOWED_CELL_ANCHORS = {
    "13": ["между вариантами B и C"],
    "16": ["Модель фиксированных эффектов верна", "Здесь две стандартные ошибки совпали",
           "Ответ: такие комбинации", "P[0.051, 0.051] = 0.018"],
    "17": ["Сравните эти цифры с реальными", "Настоящие взаимодействия редки",
           "Что показали реальные данные"],
}

STALO = [
    ("13", "Однако по отдельным распределениям прироста против A нельзя решить, есть ли победитель между вариантами B и C: "
           "Отдельные распределения прироста против A не отвечают на вопрос «B или C»: перекрытие маргинальных HDI "
           "не означает отсутствия разницы — та же ловушка, что и с перекрытием доверительных интервалов двух групп. "
           "Сравнение B и C требует **совместной** апостериорной: например, $P(p_B > p_C)$ или ожидаемых потерь от выбора, "
           "посчитанных по совместным сэмплам. Подход 2 ниже тоже опирается на совместные сэмплы: он сравнивает каждый "
           "вариант с лучшим из остальных."),
    ("16", "Почему перемножение? Произведение p-value — это **статистика**, выбранная потому, что она мала, когда "
           "p-value в совокупности малы. При верной глобальной $H_0$ и независимых тестах само произведение $p_1p_2$ — "
           "вероятность, что *оба* p-value окажутся не больше наблюдаемых (прямоугольник у начала координат). Но это не "
           "мета-p-value: «такие же или более экстремальные» исходы — все пары с произведением не больше наблюдаемого, "
           "и эта область больше прямоугольника. Её вероятность и есть красная площадь на картинках ниже."),
    ("16", "P[0.051, 0.051] = 0.018, то есть стат. значимый результат! Интерпретация такого мета-p-value: "
           "мета-p-value — вероятность при верной **глобальной** $H_0$ (верны все $k$ нулевых гипотез, тесты независимы) "
           "получить произведение p-value не больше наблюдаемого. Отвержение означает лишь, что **хотя бы в одном** тесте "
           "эффект ненулевой; о размере и знаке общего эффекта метод Фишера ничего не утверждает."),
    ("16", "Здесь две стандартные ошибки совпали в этом примере. По построению масштаб остатков равен единице только у "
           "оценки Пауле — Манделя: она подбирает $\\tau^2$ так, что взвешенная сумма квадратов остатков равна $k-p$ "
           "(если оценка $\\tau^2$ положительна; при усечении в ноль масштаб равен $Q/(k-p)<1$). У оценки методом "
           "моментов (DerSimonian — Laird), которая используется здесь, масштаб равен $Q^*/(k-p)$ и в общем случае не "
           "равен 1, поэтому `scale=1` стоит указывать явно."),
    ("16", "поправка Хартунга — Кнаппа даёт заявленные 94–95%. Обычно интервал HK шире, но не всегда: множитель $q$ "
           "может быть меньше 1, и при малом наблюдаемом разбросе интервал HK уже нормального даже с квантилем "
           "$t_{k-1}$. Поэтому часто используют модификацию с $\\max(1, q)$."),
    ("17", "Сравните эти цифры с реальными, но осторожно. 0.002% — доля комбинаций, где взаимодействие **обнаружено** "
           "(аномально малое p-value) на одном из четырёх продуктов за один день. Это доля обнаружений, а не "
           "распространённость взаимодействий. Проверка маломощна (см. выше в этом занятии), поэтому часть реальных, "
           "особенно слабых, взаимодействий пропущена. А часть обнаруженных может оказаться ложной: проверяются тысячи "
           "пар. Строгой границы ни в одну сторону эта доля не даёт."),
    ("17", "Обнаруженные взаимодействия редки (у Microsoft 0.002% комбинаций на одном продукте); это доля обнаружений, "
           "а не распространённость: слабые взаимодействия проверка пропускает, а часть обнаруженных может быть ложной."),
    ("17", "Что показали реальные данные? **Microsoft** взяла четыре крупных продукта. На четвёртом взаимодействие "
           "обнаружено в 0.002% комбинаций, примерно 1 из 50 000."),
]

def test_inv_1_forbidden(key, pattern):
    nb = _nb(REV, NB[key])
    hits = [i for i, t in _md(nb) if re.search(pattern, t, re.I)]
    assert not hits, f"[{REV}] ноутбук {key}: запрещённая формулировка «{pattern}» в ячейках {hits}"

def test_inv_1_conditional(key, trigger, required):
    nb = _nb(REV, NB[key])
    triggered = _md_cells_matching(nb, trigger)
    assert triggered, f"[{REV}] ноутбук {key}: триггер {trigger} не сработал ни в одной ячейке"
    bad = []
    for i, t in triggered:
        missing = [r for r in required if not re.search(r, t, re.I)]
        if missing:
            bad.append((i, missing))
    assert not bad, f"[{REV}] ноутбук {key}: в ячейках с триггером {trigger} нет требуемого (ячейка, нет): {bad}"

def test_inv_1_table_row_applied(key, anchor):
    old = _nb(BASE, NB[key])
    new = _nb(REV, NB[key])
    assert len(old["cells"]) == len(new["cells"])
    anchored = [i for i, t in _md(old) if anchor in t]
    assert anchored, f"якорь «{anchor}» не найден в базе {BASE} — строка таблицы неверно описана"
    changed = [i for i in anchored
               if _text(new["cells"][i]["source"]) != _text(old["cells"][i]["source"])]
    assert changed, f"[{REV}] строка таблицы «{anchor}»: ячейка {anchored} не изменена относительно {BASE}"

def test_inv_1_forbidden_vs_required():
    """Самопроверка спеки: FORBIDDEN не находит дословных текстов «Стало»; CONDITIONAL находит."""
    forbidden = [(p.values[0], p.values[1], p.id) for p in FORBIDDEN]
    for key, text in STALO:
        for fk, pat, pid in forbidden:
            if fk == key:
                assert not re.search(pat, text, re.I), f"«Стало» ({key}: {text[:60]}…) матчит FORBIDDEN {pid}"
    for ck, trigger, required in (p.values for p in CONDITIONAL):
        matches = [t for k, t in STALO if k == ck and all(re.search(p, t, re.I) for p in trigger)]
        assert matches, f"CONDITIONAL {trigger} ({ck}): ни одно «Стало» не срабатывает"
        for t in matches:
            missing = [r for r in required if not re.search(r, t, re.I)]
            assert not missing, f"«Стало» ({ck}: {t[:60]}…) не содержит требуемого {missing}"

def test_inv_2_cell13_no_lesson_number_and_no_new_refs():
    old = _nb(BASE, NB["13"])
    new = _nb(TIP, NB["13"])
    assert len(old["cells"]) == len(new["cells"])
    triggered = _md_cells_matching(new, [r"между вариантами B и C"])
    assert triggered, f"ячейка 13 с триггером не найдена на {TIP}"
    for i, t in triggered:
        assert not re.search(r"занят\w*\s+\d\d", t, re.I), f"ячейка {i}: «занятие NN» в тексте"
        old_t = _text(old["cells"][i]["source"])
        assert _lesson_refs(t) <= _lesson_refs(old_t), (
            f"ячейка {i}: номеров занятий {_lesson_refs(t)} > база {_lesson_refs(old_t)}")

def test_inv_3_commits_touch_only_allowed_files():
    allowed_exact = {NB["13"], NB["16"], NB["17"], "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md",
                     "tests/test_B06b.py", "tests/README.md", "specs/B06b.md"}
    allowed_globs = ["reports/*B06b*.md"]  # учётные и pipeline-артефакты задачи
    for c in B06B_COMMITS:
        files = [f for f in _git("show", "--name-only", "--format=", c).splitlines() if f]
        assert files, f"коммит {c} не меняет файлов"
        bad = [f for f in files
               if f not in allowed_exact and not any(fnmatch.fnmatch(f, g) for g in allowed_globs)]
        assert not bad, f"коммит {c} меняет неразрешённые файлы: {bad}"
```

### Лог прогона на HEAD (`pytest tests/test_B06b.py -v --tb=short`, круг 2)
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 43 items

tests/test_B06b.py::test_inv_1_forbidden[13-forbidden-HDI-\u043f\u0435\u0440\u0435\u0441\u0435\u043a\u0430\u044e\u0442\u0441\u044f] PASSED [  2%]
tests/test_B06b.py::test_inv_1_forbidden[13-forbidden-\u041f\u043e\u0434\u0445\u043e\u04342-\u0434\u0435\u043b\u0430\u0435\u0442] PASSED [  4%]
tests/test_B06b.py::test_inv_1_forbidden[16-F1-forbidden-\u043d\u0435\u0437\u0430\u0432\u0438\u0441\u0438\u043c\u044b\u0445-\u0441\u043e\u0431\u044b\u0442\u0438\u0439] PASSED [  6%]
tests/test_B06b.py::test_inv_1_forbidden[16-F2-forbidden-\u0432\u0435\u0440\u043e\u044f\u0442\u043d\u043e\u0441\u0442\u044c-\u0441\u043e\u0432\u043c\u0435\u0441\u0442\u043d\u044b\u0445] PASSED [  9%]
tests/test_B06b.py::test_inv_1_forbidden[16-HK-forbidden-\u0446\u0435\u043d\u0430-\u0448\u0438\u0440\u0435] PASSED [ 11%]
tests/test_B06b.py::test_inv_1_forbidden[16-F1-forbidden-p-value-\u043d\u0435-\u0432\u0435\u0440\u043e\u044f\u0442\u043d\u043e\u0441\u0442\u044c] PASSED [ 13%]
tests/test_B06b.py::test_inv_1_forbidden[16-F1-forbidden-\u0441\u043e\u0432\u043c\u0435\u0441\u0442\u043d\u043e\u0433\u043e-\u043f\u043e\u044f\u0432\u043b\u0435\u043d\u0438\u044f] PASSED [ 16%]
tests/test_B06b.py::test_inv_1_forbidden[16-HK-forbidden-R\xf6ver-\u0441\u0441\u044b\u043b\u043a\u0430] PASSED [ 18%]
tests/test_B06b.py::test_inv_1_forbidden[17-b-forbidden-\u043d\u0430\u0441\u0442\u043e\u044f\u0449\u0438\u0435-\u0440\u0435\u0434\u043a\u0438] PASSED [ 20%]
tests/test_B06b.py::test_inv_1_forbidden[17-ab-forbidden-\u043d\u0438\u0436\u043d\u044f\u044f-\u0433\u0440\u0430\u043d\u0438\u0446\u0430] PASSED [ 23%]
tests/test_B06b.py::test_inv_1_conditional[13-B-vs-C-\u0441\u043e\u0432\u043c\u0435\u0441\u0442\u043d\u0430\u044f-\u0430\u043f\u043e\u0441\u0442\u0435\u0440\u0438\u043e\u0440\u043d\u0430\u044f] PASSED [ 25%]
tests/test_B06b.py::test_inv_1_conditional[16-F2-P0051-\u0433\u043b\u043e\u0431\u0430\u043b\u044c\u043d\u0430\u044f-H0] PASSED [ 27%]
tests/test_B06b.py::test_inv_1_conditional[16-F1-\u043f\u0435\u0440\u0435\u043c\u043d\u043e\u0436\u0435\u043d\u0438\u0435-\u0441\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430-\u043d\u0435-\u043c\u0435\u0442\u0430] PASSED [ 30%]
tests/test_B06b.py::test_inv_1_conditional[16-PM-\u041f\u0430\u0443\u043b\u0435-\u041c\u0430\u043d\u0434\u0435\u043b\u044c-\u043c\u043e\u043c\u0435\u043d\u0442-\u043f\u043e\u043b\u043e\u0436\u0438\u0442\u0435\u043b\u044c\u043d] PASSED [ 32%]
tests/test_B06b.py::test_inv_1_conditional[16-HK-max1q-\u043d\u0435-\u0432\u0441\u0435\u0433\u0434\u0430] PASSED [ 34%]
tests/test_B06b.py::test_inv_1_conditional[17-ac-0002-\u043e\u0431\u043d\u0430\u0440\u0443\u0436\u0435\u043d\u043e] PASSED [ 37%]
tests/test_B06b.py::test_inv_1_conditional[17-a-\u043c\u043e\u0449\u043d-\u043b\u043e\u0436\u043d-\u043d\u0435-\u0440\u0430\u0441\u043f\u0440\u043e\u0441\u0442\u0440\u0430\u043d\u0451\u043d\u043d\u043e\u0441\u0442\u044c] PASSED [ 39%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-13] PASSED          [ 41%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-16-F1] PASSED       [ 44%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-16-F2] PASSED       [ 46%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-16-PM] PASSED       [ 48%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-16-HK] PASSED       [ 51%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-17-a] PASSED        [ 53%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-17-b] PASSED        [ 55%]
tests/test_B06b.py::test_inv_1_table_row_applied[row-17-c] PASSED        [ 58%]
tests/test_B06b.py::test_inv_1_forbidden_vs_required PASSED              [ 60%]
tests/test_B06b.py::test_inv_2_cell13_no_lesson_number_and_no_new_refs PASSED [ 62%]
tests/test_B06b.py::test_inv_2_detector_synthetic PASSED                 [ 65%]
tests/test_B06b.py::test_inv_3_commits_touch_only_allowed_files PASSED   [ 67%]
tests/test_B06b.py::test_inv_3_code_cells_and_outputs_unchanged[13] PASSED [ 69%]
tests/test_B06b.py::test_inv_3_code_cells_and_outputs_unchanged[16] PASSED [ 72%]
tests/test_B06b.py::test_inv_3_code_cells_and_outputs_unchanged[17] PASSED [ 74%]
tests/test_B06b.py::test_inv_3_changed_md_cells_are_allowed[13] PASSED   [ 76%]
tests/test_B06b.py::test_inv_3_changed_md_cells_are_allowed[16] PASSED   [ 79%]
tests/test_B06b.py::test_inv_3_changed_md_cells_are_allowed[17] PASSED   [ 81%]
tests/test_B06b.py::test_inv_3_notebook_identical_except_md_source[13] PASSED [ 83%]
tests/test_B06b.py::test_inv_3_notebook_identical_except_md_source[16] PASSED [ 86%]
tests/test_B06b.py::test_inv_3_notebook_identical_except_md_source[17] PASSED [ 88%]
tests/test_B06b.py::test_inv_4_numbers_in_changed_md_cells_supported[13] PASSED [ 90%]
tests/test_B06b.py::test_inv_4_numbers_in_changed_md_cells_supported[16] PASSED [ 93%]
tests/test_B06b.py::test_inv_4_numbers_in_changed_md_cells_supported[17] PASSED [ 95%]
tests/test_B06b.py::test_inv_4_detector_catches_synthetic_violation PASSED [ 97%]
tests/test_B06b.py::test_inv_5_build_site_exit_zero PASSED               [100%]

============================== 43 passed in 4.84s ==============================
```
