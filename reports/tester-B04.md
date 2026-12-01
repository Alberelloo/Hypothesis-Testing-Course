# Тест-отчёт B04

## Сводка

- Инвариантов в спеке: 7
- Покрыто тестами: 7 (все 7; тестов в `tests/test_B04.py`: 18 после круга 2)
- Прошло / упало: 18 / 0 (`tests/test_B04.py`, HEAD `2ecfb8b`); весь каталог `pytest tests/ -q`: 600 passed, 2 skipped (пропуски были до B04)
- Регрессионная правка тестов B01/B03 (часть 1): 3 теста исправлены, все падают на дефектах, ради которых писались (см. раздел «Регрессионные тесты: правка»)
- Вердикт тестера: ALL_PASS

Окружение: `.venv-tests` (pytest 9.2.0, Python 3.12.3, nbclient 0.11.0; numpy/pandas/scipy/statsmodels/matplotlib/seaborn/ipykernel уже стояли, pip не вызывался). Сеть не нужна.

## По инвариантам

### INV-1: нет вывода «незначимо ⇒ безопасно» (R1 и R2 по корпусу, детектор проверен на родителе d67f29a)

#### `tests/test_B04.py::test_inv_1_no_незначимо_безопасно_in_corpus`
- Статус: PASS
- Код теста:
```python

def test_inv_1_no_незначимо_безопасно_in_corpus():
    """INV-1: в корпусе Курса I (HEAD) нет R1 и R2 (кроме исключений из ADR 0005)."""
    v = _violations(None)
    print(f"\nнарушений на HEAD: {len(v)}")
    for item in v:
        print("  ", item)
    assert not v, f"нарушения INV-1 на HEAD: {len(v)}\n" + "\n".join(map(str, v))
```
- Лог (`pytest -v -s` по этому тесту):
```
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_B04.py::test_inv_1_no_незначимо_безопасно_in_corpus 
нарушений на HEAD: 0
PASSED

/root/Hypothesis-Testing-Course/tests/test_B04.py:368: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
/root/Hypothesis-Testing-Course/tests/test_B04.py:403: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
```

#### `tests/test_B04.py::test_inv_1_detector_finds_violations_on_parent`
- Статус: PASS
- Код теста:
```python

def test_inv_1_detector_finds_violations_on_parent():
    """INV-1 (защита детектора): на родителе d67f29a детектор находит ≥4 нарушения,
    среди них 04 VHh68vhO3TiX, П2 e3594ca8, П4 cell-003, П4 cell-058."""
    v = _violations(B04_PARENT)
    print(f"\nнарушений на {B04_PARENT}: {len(v)}")
    for item in v:
        print("  ", item)
    assert len(v) >= 4, f"детектор на родителе нашёл {len(v)} < 4"
    found = {(lesson, cid) for lesson, cid, _, _ in v}
    for expect in [("04", "VHh68vhO3TiX"), ("П2", "e3594ca8"), ("П4", "cell-003"), ("П4", "cell-058")]:
        assert expect in found, f"детектор на родителе не нашёл {expect}; найдено: {sorted(found)}"
```
- Лог (`pytest -v -s` по этому тесту):
```
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_B04.py::test_inv_1_detector_finds_violations_on_parent 
нарушений на d67f29a^: 4
   ('04', 'VHh68vhO3TiX', 'R1', '| Тип метрики | Что проверяем | Нужно для запуска | Уровень значимости |\n| :--- | :--- | :--- | :--- |\n| Успеха (success) | Метрика улучшила')
   ('П2', 'e3594ca8', 'R1', '1. Новый чекаут **раскатываем**, если основная метрика значимо выросла **и** контрольная значимо не ухудшилась.\n2. Вторичные метрики помогаю')
   ('П4', 'cell-003', 'R1', '**Правило решения.** Раскатываем блок, если значимо выросла **хотя бы одна** основная метрика и контрольная значимо не ухудшилась.')
   ('П4', 'cell-058', 'R2', 'На 6-й день конверсия пересекла границу GST: $z = 3.83$ при границе 3.50. Оценка **+0.94 п.п.**, почти вдвое выше MDE. mSPRT сработал ещё ра')
PASSED

/root/Hypothesis-Testing-Course/tests/test_B04.py:368: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
/root/Hypothesis-Testing-Course/tests/test_B04.py:403: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
```

### INV-2: ровно одна ячейка с «## Позиция курса по guardrail-метрикам», она в 04, и в разделе есть все регэкспы

#### `tests/test_B04.py::test_inv_2_single_section_heading_in_04`
- Статус: PASS
- Код теста:
```python

def test_inv_2_single_section_heading_in_04():
    """INV-2: заголовок «## Позиция курса по guardrail-метрикам» — ровно в одной ячейке корпуса, в 04."""
    pat = re.compile(r"(?m)^## Позиция курса по guardrail-метрикам\s*$")
    hits = []
    for rel in _corpus_rels(None):
        if rel.endswith("README.md"):
            hits += [(rel, "README")] * len(pat.findall(_blob(None, rel)))
            continue
        for i, c in enumerate(_nb(rel)["cells"]):
            if pat.search(_src(c)):
                hits.append((rel, _cid(c) or i))
    print(f"\nячейки с заголовком: {hits}")
    assert len(hits) == 1, f"заголовок встречается {len(hits)} раз: {hits}"
    assert hits[0][0] == NB04, f"заголовок не в 04: {hits[0][0]}"
```
- Лог (`pytest -v -s` по этому тесту):
```
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_B04.py::test_inv_2_single_section_heading_in_04 
ячейки с заголовком: [('1. Дизайн и анализ экспериментов/04. Множественное тестирование гипотез/lecture.ipynb', 78)]
PASSED

/root/Hypothesis-Testing-Course/tests/test_B04.py:368: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
/root/Hypothesis-Testing-Course/tests/test_B04.py:403: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
```

#### `tests/test_B04.py::test_inv_2_section_position_and_content`
- Статус: PASS
- Код теста:
```python

def test_inv_2_section_position_and_content():
    """INV-2: раздел стоит после «## На какую метрику смотреть?» и до «## Заключение»;
    в тексте раздела есть все регэкспы спеки; есть code-ячейка с def ni_n_per_group."""
    cells = _nb(NB04)["cells"]
    h, sec = _section_cells(cells)
    metric = [i for i, c in enumerate(cells) if re.search(r"(?m)^## На какую метрику смотреть\?", _src(c))]
    concl = [i for i, c in enumerate(cells) if re.search(r"(?m)^## Заключение", _src(c))]
    assert metric and concl, f"нет опорных заголовков: metric={metric} concl={concl}"
    assert metric[0] < h < concl[0], f"порядок: метрика {metric[0]}, раздел {h}, заключение {concl[0]}"
    text = "\n".join(_src(c) for c in sec)
    missing = [p for p in SECTION_PATTERNS if not re.search(p, text)]
    assert not missing, f"в разделе нет регэкспов: {missing}"
    code = [c for c in sec if c.get("cell_type") == "code"]
    assert any("def ni_n_per_group" in _src(c) for c in code), "в разделе нет code-ячейки с def ni_n_per_group"
```
- Лог (`pytest -v -s` по этому тесту):
```
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_B04.py::test_inv_2_section_position_and_content PASSED

/root/Hypothesis-Testing-Course/tests/test_B04.py:368: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
/root/Hypothesis-Testing-Course/tests/test_B04.py:403: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
```

### INV-3: 08, П2, П4, 02 ссылаются на раздел 04 (+ маркер в 02); в 05 нет «±3%» и шаблон содержит non-inferiority; в 02 строка Guardrail без «| Увеличение |»

#### `tests/test_B04.py::test_inv_3_links_to_04_in_02_08_P2_P4`
- Статус: PASS
- Код теста:
```python

def test_inv_3_links_to_04_in_02_08_P2_P4():
    """INV-3: в 08, П2, П4, 02 есть markdown-ячейка со ссылкой на 04 и «Позиция курса по guardrail»
    в пределах 200 символов после ссылки; в 02 — ещё маркер «позже в курсе» в 40 символах после ')»."""
    problems = []
    for rel in (NB08, NBP2, NBP4, NB02):
        cells = _nb(rel)["cells"]
        link = f"]({URL04})"
        ok = False
        for c in cells:
            if c.get("cell_type") != "markdown":
                continue
            text = _src(c)
            pos = text.find(link)
            while pos != -1:
                after_end = pos + len(link)
                window = text[after_end:after_end + 200]
                if "Позиция курса по guardrail" in window:
                    if rel == NB02:
                        if "позже в курсе" in text[after_end:after_end + 40]:
                            ok = True
                    else:
                        ok = True
                pos = text.find(link, pos + 1)
        if not ok:
            problems.append(f"{Path(rel).parent.name}: нет ссылки с «Позиция курса по guardrail» в 200 символах"
                            + (" и маркером «позже в курсе» в 40" if rel == NB02 else ""))
    assert not problems, "\n".join(problems)
```
- Лог (`pytest -v -s` по этому тесту):
```
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_B04.py::test_inv_3_links_to_04_in_02_08_P2_P4 PASSED

/root/Hypothesis-Testing-Course/tests/test_B04.py:368: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
/root/Hypothesis-Testing-Course/tests/test_B04.py:403: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
```

#### `tests/test_B04.py::test_inv_3_05_no_pm3_and_template_non_inferiority`
- Статус: PASS
- Код теста:
```python

def test_inv_3_05_no_pm3_and_template_non_inferiority():
    """INV-3: в 05 нет «±3%»; ячейка шаблона (5f10f37ab490) содержит non-inferiority."""
    nb = _nb(NB05)
    all_text = "\n".join(_src(c) for c in nb["cells"])
    assert "±3%" not in all_text, "в 05 осталось «±3%»"
    cell = _find_cell(nb["cells"], "5f10f37ab490")
    assert "non-inferiority" in _src(cell), "в ячейке шаблона 05 нет non-inferiority"
```
- Лог (`pytest -v -s` по этому тесту):
```
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_B04.py::test_inv_3_05_no_pm3_and_template_non_inferiority PASSED

/root/Hypothesis-Testing-Course/tests/test_B04.py:368: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
/root/Hypothesis-Testing-Course/tests/test_B04.py:403: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
```

#### `tests/test_B04.py::test_inv_3_02_guardrail_row_is_non_inferiority`
- Статус: PASS
- Код теста:
```python

def test_inv_3_02_guardrail_row_is_non_inferiority():
    """INV-3: в 02 строка таблицы Guardrail не содержит «| Увеличение |» и говорит про non-inferiority."""
    rows = [line for c in _nb(NB02)["cells"] for line in _src(c).splitlines() if line.startswith("| **Guardrail**")]
    assert len(rows) == 1, f"строк Guardrail в 02: {len(rows)}"
    assert "| Увеличение |" not in rows[0], f"строка осталась «Увеличение»: {rows[0]}"
    assert "non-inferiority" in rows[0] and "Не хуже" in rows[0], f"строка: {rows[0]}"
```
- Лог (`pytest -v -s` по этому тесту):
```
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_B04.py::test_inv_3_02_guardrail_row_is_non_inferiority PASSED

/root/Hypothesis-Testing-Course/tests/test_B04.py:368: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
/root/Hypothesis-Testing-Course/tests/test_B04.py:403: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
```

### INV-4: П2: задание 5б с solution-кодом, правки текста, outputs всех ячеек вне новых совпадают с родителем

#### `tests/test_B04.py::test_inv_4_p2_task_5b_and_solution`
- Статус: PASS
- Код теста:
```python

def test_inv_4_p2_task_5b_and_solution():
    """INV-4: между 5cdad773 и b8504eb6 есть «### Задание 5б» и code-ячейка с тегом solution,
    где определены def ni_test и def ni_sample_size_total."""
    cells = _nb(NBP2)["cells"]
    ids = [_cid(c) for c in cells]
    i0, i1 = ids.index("5cdad773"), ids.index("b8504eb6")
    between = cells[i0 + 1:i1]
    assert any(c.get("cell_type") == "markdown" and re.search(r"(?m)^### Задание 5б", _src(c)) for c in between), \
        "между 5cdad773 и b8504eb6 нет «### Задание 5б»"
    sol = [c for c in between if c.get("cell_type") == "code"
           and "solution" in (c.get("metadata", {}).get("tags") or [])]
    assert any("def ni_test" in _src(c) and "def ni_sample_size_total" in _src(c) for c in sol), \
        "нет code-ячейки с тегом solution и def ni_test / def ni_sample_size_total"
```
- Лог (`pytest -v -s` по этому тесту):
```
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_B04.py::test_inv_4_p2_task_5b_and_solution PASSED

/root/Hypothesis-Testing-Course/tests/test_B04.py:368: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
/root/Hypothesis-Testing-Course/tests/test_B04.py:403: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
```

#### `tests/test_B04.py::test_inv_4_p2_text_changes`
- Статус: PASS
- Код теста:
```python

def test_inv_4_p2_text_changes():
    """INV-4: e3594ca8 содержит non-inferiority и «0.3 п.п.»; «не ухудшилась» нигде в П2 (source и outputs);
    в 2d422eba нет «Non-inferiority для ошибок оплаты»."""
    cells = _nb(NBP2)["cells"]
    e = _src(_find_cell(cells, "e3594ca8"))
    assert "non-inferiority" in e and "0.3 п.п." in e, "e3594ca8 без non-inferiority или 0.3 п.п."
    bad = [(_cid(c) or i) for i, c in enumerate(cells) if "не ухудшилась" in _src(c) or "не ухудшилась" in _out_text(c)]
    assert not bad, f"«не ухудшилась» в ячейках: {bad}"
    assert "Non-inferiority для ошибок оплаты" not in _src(_find_cell(cells, "2d422eba")), \
        "в 2d422eba остался пункт «Non-inferiority для ошибок оплаты»"
```
- Лог (`pytest -v -s` по этому тесту):
```
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_B04.py::test_inv_4_p2_text_changes PASSED

/root/Hypothesis-Testing-Course/tests/test_B04.py:368: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
/root/Hypothesis-Testing-Course/tests/test_B04.py:403: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
```

#### `tests/test_B04.py::test_inv_4_p2_outputs_match_parent_outside_new_cells`
- Статус: PASS
- Код теста:
```python

def test_inv_4_p2_outputs_match_parent_outside_new_cells():
    """INV-4: у всех ячеек П2, кроме новых (b04a5b01…05) и 516ba9a6, outputs совпадают с родителем d67f29a.
    Набор новых ячеек — ровно b04a5b01…05."""
    cur = _nb(NBP2)["cells"]
    old = _nb(NBP2, B04_PARENT)["cells"]
    cur_ids = {_cid(c) for c in cur}
    old_ids = {_cid(c) for c in old}
    assert cur_ids - old_ids == NEW_P2_IDS, f"новые ячейки: {cur_ids - old_ids}"
    old_by = {_cid(c): c for c in old}
    diffs = []
    for c in cur:
        cid = _cid(c)
        if cid in P2_OUTPUT_CHECKED or cid not in old_by:
            continue
        if c.get("outputs") != old_by[cid].get("outputs"):
            diffs.append(cid)
    assert not diffs, f"outputs изменены у ячеек вне списка новых: {diffs}"
```
- Лог (`pytest -v -s` по этому тесту):
```
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_B04.py::test_inv_4_p2_outputs_match_parent_outside_new_cells PASSED

/root/Hypothesis-Testing-Course/tests/test_B04.py:368: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
/root/Hypothesis-Testing-Course/tests/test_B04.py:403: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
```

### INV-5: исполняемость П2 (nbclient, cwd = папка П2, MPLBACKEND=Agg, сеть заблокирована, таймаут 600 с), новая ячейка 04 в чистом namespace, числа в новых markdown есть в outputs

#### `tests/test_B04.py::test_inv_5_p2_exec_prefix_and_516ba9a6`
- Статус: PASS
- Код теста:
```python
@pytest.mark.slow
def test_inv_5_p2_exec_prefix_and_516ba9a6():
    """INV-5: П2 исполняется от первой code-ячейки до b04a5b04 и затем 516ba9a6 (cwd = папка П2,
    MPLBACKEND=Agg, socket заблокирован, таймаут 600 с). Ошибок нет; в stdout 5 строк-префиксов;
    N для guardrail совпадает (±1) с независимым расчётом по формуле."""
    from scipy.stats import norm

    p2_dir = (ROOT / NBP2).parent
    cells = _nb(NBP2)["cells"]
    ids = [_cid(c) for c in cells]
    stop = ids.index("b04a5b04")
    sources = [NET_BLOCK]
    sources += [_src(c) for c in cells[:stop + 1] if c.get("cell_type") == "code"]
    sources += [_src(_find_cell(cells, "516ba9a6"))]
    sources += [PROBE]
    nb = _execute(sources, p2_dir)  # nbclient бросит CellExecutionError при ошибке ячейки
    out = _stdout(nb)
    prefixes = ["N для guardrail", "N по плану дизайна", "Мощность NI", "Относительная граница", "NI на данных"]
    lines = out.splitlines()
    missing = [p for p in prefixes if not any(line.startswith(p) for line in lines)]
    assert not missing, f"нет строк-префиксов в stdout: {missing}\n{out[-1500:]}"

    n_line = next(line for line in lines if line.startswith("N для guardrail"))
    n_printed = int(re.sub(r"[\s, _]", "", n_line.split(":", 1)[1]))
    probe = next(line for line in lines if line.startswith("PROBE")).split()
    share_b, p_err, margin = float(probe[1]), float(probe[2]), float(probe[3])
    alpha, power = 0.05, 0.8
    za, zb = norm.ppf(1 - alpha), norm.ppf(power)
    n_indep = math.ceil((za + zb) ** 2 * (p_err * (1 - p_err) / (1 - share_b) + p_err * (1 - p_err) / share_b)
                        / margin ** 2)
    print(f"\nN printed={n_printed}, N независимо={n_indep}; SHARE_B={share_b} P_ERR_PLAN={p_err} MARGIN={margin}")
    print("stdout:\n" + out)
    assert abs(n_printed - n_indep) <= 1, f"N для guardrail {n_printed} != независимый {n_indep}"
```
- Лог (`pytest -v -s` по этому тесту):
```
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_B04.py::test_inv_5_p2_exec_prefix_and_516ba9a6 
N printed=84152, N независимо=84152; SHARE_B=0.2 P_ERR_PLAN=0.02 MARGIN=0.003
stdout:
Наша формула:  N = 101,408  (A: 81,126, B: 20,282)
statsmodels:   N = 102,016
Доля B на 100 тыс. последовательных user_id: 0.1992
Совпадение групп с тестом с другой солью: 0.681  (при независимости 0.8² + 0.2² = 0.68)
z = 1.295, p-value = 0.1955 — совпадает со statsmodels
A/A: ошибка I рода  0.0492  95% ДИ [0.0463, 0.0523]   (ожидаем 0.05)
A/B: мощность      0.7982  95% ДИ [0.7925, 0.8037]   (ожидаем 0.8)
Мощность при эффекте +0.5 п.п.: 0.29
(105330, 7)
Период: 2026-09-07 — 2026-09-20
Строк было: 105,330, стало: 104,960
  полных дублей:              250
  пользователей в обеих группах: 60
Строк, где группа не совпадает с хешем: до очистки 60, после 0
A: 83,878  B: 21,082  доля B = 0.2009
SRM p-value = 0.487 -> дисбаланса нет
Доля B по дням: от 0.196 до 0.210
Конверсия: A = 69.86%, B = 71.25%
Абсолютный эффект: +1.39 п.п.  95% ДИ [+0.70, +2.07]
Относительный:     +1.99%      95% ДИ [+1.00%, +2.97%]
p-value = 0.00008

При раскатке на всех: +104 заказов в день, 95% ДИ [+53, +156]
Совпадает с тестом Уэлча
Плановая база P_ERR_PLAN = 0.02, δ = MARGIN = 0.003 (0.3 п.п.), α = 0.05 односторонний
N для guardrail (мощность 80%, истинная разность 0): 84,152
N по плану дизайна: 101,408
Мощность NI при фактических n_A, n_B: 87.2% (n_A = 83,878, n_B = 21,082)
Относительная граница: 15% от плановой доли ошибок 2%
NI на данных: эффект +0.220 п.п., верхняя граница 90% ДИ +0.406 п.п., p 0.240, доказана: False
PROBE 0.2 0.02 0.003

PASSED

/root/Hypothesis-Testing-Course/tests/test_B04.py:368: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
/root/Hypothesis-Testing-Course/tests/test_B04.py:403: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
```

#### `tests/test_B04.py::test_inv_5_nb04_new_code_cell_runs_in_clean_namespace`
- Статус: PASS
- Код теста:
```python
@pytest.mark.slow
def test_inv_5_nb04_new_code_cell_runs_in_clean_namespace():
    """INV-5: новая code-ячейка раздела 04 исполняется в чистом namespace (без сети)."""
    cells = _nb(NB04)["cells"]
    _, sec = _section_cells(cells)
    code = [_src(c) for c in sec if c.get("cell_type") == "code"]
    assert code, "в разделе 04 нет code-ячеек"
    _execute([NET_BLOCK] + code, (ROOT / NB04).parent)
```
- Лог (`pytest -v -s` по этому тесту):
```
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_B04.py::test_inv_5_nb04_new_code_cell_runs_in_clean_namespace PASSED

/root/Hypothesis-Testing-Course/tests/test_B04.py:368: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
/root/Hypothesis-Testing-Course/tests/test_B04.py:403: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
```

#### `tests/test_B04.py::test_inv_5_numbers_in_new_markdown_appear_in_outputs`
- Статус: PASS
- Код теста:
```python

def test_inv_5_numbers_in_new_markdown_appear_in_outputs():
    """INV-5: каждое число в новых markdown-ячейках 04 и П2 есть в outputs новых code-ячеек того же
    ноутбука. Номера занятий и δ, α из постановки — в NUM_EXCLUDED."""
    # 04: раздел (markdown и code), outputs новых code-ячеек раздела
    cells = _nb(NB04)["cells"]
    _, sec = _section_cells(cells)
    md04 = "\n".join(_src(c) for c in sec if c.get("cell_type") == "markdown")
    out04 = "\n".join(_out_text(c) for c in sec if c.get("cell_type") == "code")
    # П2: новые markdown (b04a5b01, b04a5b05) и outputs новых code (b04a5b02..04)
    cp = _nb(NBP2)["cells"]
    md_p2 = "\n".join(_src(_find_cell(cp, i)) for i in ("b04a5b01", "b04a5b05"))
    out_p2 = "\n".join(_out_text(_find_cell(cp, i)) for i in ("b04a5b02", "b04a5b03", "b04a5b04"))
    missing = []
    for name, md, out in (("04", md04, out04), ("П2", md_p2, out_p2)):
        for n in sorted(_nums(md)):
            if n not in out:
                missing.append(f"{name}: «{n}»")
    assert not missing, "числа в markdown без вывода:\n" + "\n".join(missing)
```
- Лог (`pytest -v -s` по этому тесту):
```
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_B04.py::test_inv_5_numbers_in_new_markdown_appear_in_outputs PASSED

/root/Hypothesis-Testing-Course/tests/test_B04.py:368: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
/root/Hypothesis-Testing-Course/tests/test_B04.py:403: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
```

### INV-6: П4: cell-003 (0.2 п.п., mSPRT, 14, URL-04), cell-058 без «всё выполнено», cell-087 и числа из вывода cell-086

#### `tests/test_B04.py::test_inv_6_p4_cell_003_legend`
- Статус: PASS
- Код теста:
```python

def test_inv_6_p4_cell_003_legend():
    """INV-6: cell-003 содержит «0.2 п.п.», «mSPRT», «14» и URL-04."""
    c = _src(_find_cell(_nb(NBP4)["cells"], "cell-003"))
    for term in ["0.2 п.п.", "mSPRT", "14", URL04]:
        assert term in c, f"в cell-003 нет «{term}»"
```
- Лог (`pytest -v -s` по этому тесту):
```
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_B04.py::test_inv_6_p4_cell_003_legend PASSED

/root/Hypothesis-Testing-Course/tests/test_B04.py:368: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
/root/Hypothesis-Testing-Course/tests/test_B04.py:403: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
```

#### `tests/test_B04.py::test_inv_6_p4_cell_058_and_087`
- Статус: PASS
- Код теста:
```python

def test_inv_6_p4_cell_058_and_087():
    """INV-6: cell-058 не содержит «всё выполнено»; cell-087 содержит +0.43, +0.34, +0.36, 0.2 п.п.,
    а каждое из трёх чисел есть в выводе cell-086."""
    cells = _nb(NBP4)["cells"]
    assert "всё выполнено" not in _src(_find_cell(cells, "cell-058")), "в cell-058 осталось «всё выполнено»"
    c87 = _src(_find_cell(cells, "cell-087"))
    out86 = _out_text(_find_cell(cells, "cell-086"))
    for term in ["+0.43", "+0.34", "+0.36", "0.2 п.п."]:
        assert term in c87, f"в cell-087 нет «{term}»"
    for term in ["+0.43", "+0.34", "+0.36"]:
        assert term in out86, f"«{term}» нет в выводе cell-086: {out86[:300]!r}"
```
- Лог (`pytest -v -s` по этому тесту):
```
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_B04.py::test_inv_6_p4_cell_058_and_087 PASSED

/root/Hypothesis-Testing-Course/tests/test_B04.py:368: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
/root/Hypothesis-Testing-Course/tests/test_B04.py:403: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
```

### INV-7: регрессия: ADR 0005 с нужными терминами и build_site (код 0); pytest tests/ зелёный — проверяется прогоном всего каталога

#### `tests/test_B04.py::test_inv_7_adr_0005_terms`
- Статус: PASS
- Код теста:
```python

def test_inv_7_adr_0005_terms():
    """INV-7: ADR 0005 существует и содержит «позиция по умолчанию», «non-inferiority», «гейткипинг», «вопрос 5»."""
    assert ADR5.exists(), "нет docs/decisions/0005-guardrail-position.md"
    low = ADR5.read_text(encoding="utf-8").lower()
    for term in ["позиция по умолчанию", "non-inferiority", "гейткипинг", "вопрос 5"]:
        assert term in low, f"в ADR 0005 нет «{term}»"
```
- Лог (`pytest -v -s` по этому тесту):
```
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_B04.py::test_inv_7_adr_0005_terms PASSED

/root/Hypothesis-Testing-Course/tests/test_B04.py:368: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
/root/Hypothesis-Testing-Course/tests/test_B04.py:403: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
```

#### `tests/test_B04.py::test_inv_7_build_site_exit_zero`
- Статус: PASS
- Код теста:
```python

def test_inv_7_build_site_exit_zero():
    """INV-7: python site/build_site.py возвращает 0."""
    r = subprocess.run([sys.executable, "site/build_site.py"], cwd=ROOT, capture_output=True, text=True,
                       timeout=540)
    assert r.returncode == 0, f"build_site код {r.returncode}\nstderr:{r.stderr[-1500:]}"
```
- Лог (`pytest -v -s` по этому тесту):
```
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 1 item

tests/test_B04.py::test_inv_7_build_site_exit_zero PASSED

/root/Hypothesis-Testing-Course/tests/test_B04.py:368: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
/root/Hypothesis-Testing-Course/tests/test_B04.py:403: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
```

## Регрессионные тесты: правка

Решение формана (записано в `tests/README.md`, раздел «Соглашения»): тесты задачи Bxx проверяют (а) «что изменила задача» — по коммитам с темой `Bxx:` относительно родителей (`git show <h>` против `git show <h>^`), (б) инварианты состояния на HEAD без точных счётчиков. Точное число — только на коммите задачи через `git show`.

Исправлено три теста (остальное в старых тестах не трогалось):

1. `tests/test_B01.py::test_inv_10_only_source_changed` — было: рабочее дерево против базы A (`_b01_base()`), падало на 04 (79→82 ячейки) и П2 (48→53) из-за B04. Стало: по каждому коммиту B01, менявшему ноутбук, `h` против `h^`; сравнение логики вынесено в `_nb_nonsource_diffs`.
2. `tests/test_B03.py::test_inv_3_every_forward_link_has_marker` — было: `== 25` на HEAD (падало: 30). Стало: на HEAD ≥25 и у всех маркер; точное `== 25` перенесено в новый `test_inv_3_exact_count_on_commit_ece0f4b` (`git show ece0f4b:…`). Детектор `forward_report(rev)` общий для HEAD и коммита.
3. `tests/test_B03.py::test_inv_7_notebooks_only_navigation_changes` — было: родитель B03 против рабочего дерева (падало на правках B04). Стало: `git show 045a060^:path` против `git show 045a060:path`.

### Код до правки (как было в `d67f29a`)

`tests/test_B01.py::test_inv_10_only_source_changed` (до):
```python
def test_inv_10_only_source_changed(rel):
    """INV-10: ноутбук отличается от базы только в source (cell_type, outputs, metadata,
    execution_count, id, верхнеуровневые metadata/nbformat неизменны; число ячеек то же)."""
    base = _b01_base()  # база A; новая версия — из рабочего дерева
    old = json.loads(_git("show", f"{base}:{rel}"))
    new = nb_load(ROOT / rel)
    assert len(old["cells"]) == len(new["cells"]), "число ячеек изменилось"
    diffs = []
    for i, (a, b) in enumerate(zip(old["cells"], new["cells"])):
        for key in ("cell_type", "outputs", "metadata", "execution_count", "id"):
            if (key in a or key in b) and a.get(key) != b.get(key):
                diffs.append(f"ячейка {i}: поле {key} изменилось")
    for key in ("metadata", "nbformat", "nbformat_minor"):
        if old.get(key) != new.get(key):
            diffs.append(f"верхний уровень {key} изменился")
    assert not diffs, "\n".join(diffs)
```
`tests/test_B03.py::test_inv_3_every_forward_link_has_marker` (до):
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
`tests/test_B03.py::test_inv_7_notebooks_only_navigation_changes` (до, фрагмент сравнения):
```python
def test_inv_7_notebooks_only_navigation_changes():
    """INV-7: относительно родителя B03 у ноутбуков Курса I совпадают число ячеек, cell_type,
    outputs и source code-ячеек; в markdown-ячейках после удаления маркеров различие ≤ 6 слов
    (кроме явного списка INV7-ALLOW в ADR 0004)."""
    allowed = _allowed_inv7(read_text(ADR4)) if ADR4.exists() else set()
    problems = []
    ...
            old = _git_nb(B03_PARENT, rel)
        new = load_nb(path)
```

### Код после правки

`tests/test_B01.py` (новая логика; `_nb_nonsource_diffs` и тест):
```python
def _nb_nonsource_diffs(old, new):
    """Различия ноутбуков, не относящиеся к source (INV-10): число ячеек, cell_type, outputs,
    metadata, execution_count, id ячеек; верхний уровень metadata/nbformat."""
    diffs = []
    if len(old["cells"]) != len(new["cells"]):
        diffs.append(f"число ячеек {len(old['cells'])} -> {len(new['cells'])}")
        return diffs
    for i, (a, b) in enumerate(zip(old["cells"], new["cells"])):
        for key in ("cell_type", "outputs", "metadata", "execution_count", "id"):
            if (key in a or key in b) and a.get(key) != b.get(key):
                diffs.append(f"ячейка {i}: поле {key} изменилось")
    for key in ("metadata", "nbformat", "nbformat_minor"):
        if old.get(key) != new.get(key):
            diffs.append(f"верхний уровень {key} изменился")
    return diffs

def test_inv_10_only_source_changed(rel):
    """INV-10: каждый коммит B01, менявший ноутбук, меняет в нём только source.
    Сравнение по коммитам: `git show <h>:path` против `git show <h>^:path` (не рабочее дерево)."""
    touched, diffs = 0, []
    for h in _b01_commits():
        files = _git("show", "--name-only", "--no-renames", "--format=", h).splitlines()
        if rel not in files:
            continue
        touched += 1
        old = json.loads(_git("show", f"{h}^:{rel}"))
        new = json.loads(_git("show", f"{h}:{rel}"))
        diffs += [f"коммит {h[:7]}: {d}" for d in _nb_nonsource_diffs(old, new)]
    assert touched > 0, f"ни один коммит B01 не менял {rel}"
    assert not diffs, "\n".join(diffs)
```
`tests/test_B03.py` (новые и изменённые функции):
```python
def forward_report(rev=None):
    """Ссылки вперёд по корпусу (INV-3): (список пар (X, Y), список нарушений без маркера)."""
    forward, failures = [], []
    for num in ALL_NUMS:
        nb = _nb_at(num, rev)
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
    return forward, failures

def test_inv_3_every_forward_link_has_marker():
    """INV-3 на HEAD: у каждой ссылки вперёд стоит маркер «позже в курсе» в text[end:end+40];
    ссылок вперёд не меньше 25 (ADR 0004 + ADR 0005; число растёт с B04, поэтому не «== N»).
    Точный счёт — в test_inv_3_exact_count_on_commit_ece0f4b (через git show)."""
    forward, failures = forward_report(None)
    print(f"\nссылок вперёд найдено: {len(forward)}")
    print("пары (X→Y):", sorted(set(forward)))
    assert len(forward) >= 25, f"ссылок вперёд {len(forward)} < 25: детектор или корпус изменились"
    assert not failures, f"ссылок вперёд без маркера: {len(failures)}\n" + "\n".join(failures)

def test_inv_3_exact_count_on_commit_ece0f4b():
    """INV-3 (точный счёт на коммите B03): на ece0f4b через git show ровно 25 ссылок вперёд,
    все с маркером. Проверка на коммите, а не на HEAD: последующие задачи добавляют ссылки."""
    forward, failures = forward_report(INV3_COUNT_COMMIT)
    print(f"\n{INV3_COUNT_COMMIT}: ссылок вперёд {len(forward)}")
    assert len(forward) == 25, f"на {INV3_COUNT_COMMIT} ссылок вперёд {len(forward)} != 25"
    assert not failures, "\n".join(failures)

```
Диф B03 INV-7 (относительно HEAD `d67f29a`): в `_git_nb(B03_PARENT, rel)` добавлено `new = _git_nb(B03_COMMIT, rel)` вместо `load_nb(path)`; сам цикл и проверки не менялись.

### Лог до правки (клон на `d67f29a`, файлы тестов из коммита до правки)

```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /tmp/claude-0/-root-Hypothesis-Testing-Course/4a53bf33-a7ca-458b-ab1b-a1293ce4774d/scratchpad/clone
plugins: platformdirs-4.14.8
collecting ... collected 22 items

tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb0] PASSED [  4%]
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb1] PASSED [  9%]
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb2] PASSED [ 13%]
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb3] FAILED [ 18%]
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb4] PASSED [ 22%]
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb5] PASSED [ 27%]
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb6] PASSED [ 31%]
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb7] PASSED [ 36%]
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb8] PASSED [ 40%]
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb9] PASSED [ 45%]
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb10] PASSED [ 50%]
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb11] PASSED [ 54%]
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb12] PASSED [ 59%]
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb13] PASSED [ 63%]
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb14] PASSED [ 68%]
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb15] PASSED [ 72%]
tests/test_B01.py::test_inv_10_only_source_changed[practice.ipynb0] PASSED [ 77%]
tests/test_B01.py::test_inv_10_only_source_changed[practice.ipynb1] FAILED [ 81%]
tests/test_B01.py::test_inv_10_only_source_changed[practice.ipynb2] PASSED [ 86%]
tests/test_B01.py::test_inv_10_only_source_changed[practice.ipynb3] PASSED [ 90%]
tests/test_B03.py::test_inv_3_every_forward_link_has_marker FAILED       [ 95%]
tests/test_B03.py::test_inv_7_notebooks_only_navigation_changes FAILED   [100%]

=================================== FAILURES ===================================
_______________ test_inv_10_only_source_changed[lecture.ipynb3] ________________

rel = '1. Дизайн и анализ экспериментов/04. Множественное тестирование гипотез/lecture.ipynb'

    @pytest.mark.parametrize("rel", _nb_list_safe(), ids=lambda x: Path(x).name)
    def test_inv_10_only_source_changed(rel):
        """INV-10: ноутбук отличается от базы только в source (cell_type, outputs, metadata,
        execution_count, id, верхнеуровневые metadata/nbformat неизменны; число ячеек то же)."""
        base = _b01_base()  # база A; новая версия — из рабочего дерева
        old = json.loads(_git("show", f"{base}:{rel}"))
        new = nb_load(ROOT / rel)
>       assert len(old["cells"]) == len(new["cells"]), "число ячеек изменилось"
E       AssertionError: число ячеек изменилось
E       assert 79 == 82
E        +  where 79 = len([{'cell_type': 'markdown', 'metadata': {}, 'source': ['# 1.03. Множественное тестирование гипотез\n', '\n', '**План занятия**\n', '\n', '1. Задачка про «экстрасенсов» и суть проблемы множественных сравнений.\n', '2. FWER и FDR: определения, формулы, симуляции и чем они отличаются.\n', ...]}, {'cell_type': 'markdown', 'metadata': {}, 'source': ['## Библиотеки']}, {'cell_type': 'code', 'execution_count': 1, 'metadata': {}, 'outputs': [], ...}, {'cell_type': 'markdown', 'metadata': {'id': 'zBbI-EN60bQ-'}, 'source': ['## Задачка']}, {'cell_type': 'markdown', 'metadata': {'id': 'qU0-XZJwyBxN'}, 'source': ['Начнём с задачки. Это учебный пример, известный как **парадокс Райна**: он назван в честь парапсихолога Джозефа Бэнкса Райна (Joseph Banks Rhine), изучавшего экстрасенсорное восприятие. Настоящие опыты Райна были устроены сложнее, а числа ниже условные.\n', '\n', 'Каждый испытуемый должен угадать цвет 10 карт подряд, причём каждая карта с равной вероятностью оказывается одного из двух цветов. Исследователь считает, что случайно угадать 9 или 10 карт из десяти почти невозможно, поэтому такой результат будет свидетельством экстрасенсорных способностей.\n', '\n', 'Из тысячи испытуемых 12 человек угадали 9 карт из 10, а двое угадали все 10. Однако при повторной проверке способности этих людей не подтвердились.\n', '\n', ...]}, {'cell_type': 'markdown', 'metadata': {'id': 'XtXVt72pzkPW'}, 'source': ['### Ответы']}, ...])
E        +  and   82 = len([{'cell_type': 'markdown', 'metadata': {}, 'source': ['# 04. Множественное тестирование гипотез\n', '\n', '**План занятия**\n', '\n', '1. Задачка про «экстрасенсов» и суть проблемы множественных сравнений.\n', '2. FWER и FDR: определения, формулы, симуляции и чем они отличаются.\n', ...]}, {'cell_type': 'markdown', 'metadata': {}, 'source': ['## Библиотеки']}, {'cell_type': 'code', 'execution_count': 1, 'metadata': {}, 'outputs': [], ...}, {'cell_type': 'markdown', 'metadata': {'id': 'zBbI-EN60bQ-'}, 'source': ['## Задачка']}, {'cell_type': 'markdown', 'metadata': {'id': 'qU0-XZJwyBxN'}, 'source': ['Начнём с задачки. Это учебный пример, известный как **парадокс Райна**: он назван в честь парапсихолога Джозефа Бэнкса Райна (Joseph Banks Rhine), изучавшего экстрасенсорное восприятие. Настоящие опыты Райна были устроены сложнее, а числа ниже условные.\n', '\n', 'Каждый испытуемый должен угадать цвет 10 карт подряд, причём каждая карта с равной вероятностью оказывается одного из двух цветов. Исследователь считает, что случайно угадать 9 или 10 карт из десяти почти невозможно, поэтому такой результат будет свидетельством экстрасенсорных способностей.\n', '\n', 'Из тысячи испытуемых 12 человек угадали 9 карт из 10, а двое угадали все 10. Однако при повторной проверке способности этих людей не подтвердились.\n', '\n', ...]}, {'cell_type': 'markdown', 'metadata': {'id': 'XtXVt72pzkPW'}, 'source': ['### Ответы']}, ...])

tests/test_B01.py:656: AssertionError
_______________ test_inv_10_only_source_changed[practice.ipynb1] _______________

rel = '1. Дизайн и анализ экспериментов/П2. Тестирование новой страницы чекаута. AB тест на z тесте/practice.ipynb'

    @pytest.mark.parametrize("rel", _nb_list_safe(), ids=lambda x: Path(x).name)
    def test_inv_10_only_source_changed(rel):
        """INV-10: ноутбук отличается от базы только в source (cell_type, outputs, metadata,
        execution_count, id, верхнеуровневые metadata/nbformat неизменны; число ячеек то же)."""
        base = _b01_base()  # база A; новая версия — из рабочего дерева
        old = json.loads(_git("show", f"{base}:{rel}"))
        new = nb_load(ROOT / rel)
>       assert len(old["cells"]) == len(new["cells"]), "число ячеек изменилось"
E       AssertionError: число ячеек изменилось
E       assert 48 == 53
E        +  where 48 = len([{'cell_type': 'markdown', 'id': '87cd12a0', 'metadata': {}, 'source': ['# 1.П2. Тестирование новой страницы чекаута. A/B тест на z-тесте\n', '\n', '> **Модуль:** A/B тестирование · **Блок:** практический · **Время:** 1.5 ч · **Опирается на:** 1.02, 1.03, 1.П1\n', '\n', 'Интернет-магазин переделал страницу оформления заказа (чекаут) и хочет проверить её A/B тестом. На лекциях мы разобрали все кусочки по отдельности: размер выборки, z-тест, ошибки I и II рода, множественное тестирование, доверительные интервалы. В этой практике соберём их в **один сквозной кейс** — от дизайна теста до решения, которое мы принесём владельцу продукта.\n', '\n', ...]}, {'cell_type': 'markdown', 'id': '97cf0429', 'metadata': {}, 'source': ['## 0. Подготовка\n', '\n', '### Библиотеки']}, {'cell_type': 'code', 'execution_count': 1, 'id': 'a6b26eac', 'metadata': {'execution': {'iopub.execute_input': '2026-10-29T21:17:26.674885Z', 'iopub.status.busy': '2026-10-29T21:17:26.674684Z', 'iopub.status.idle': '2026-10-29T21:17:28.135336Z', 'shell.execute_reply': '2026-10-29T21:17:28.134637Z'}}, ...}, {'cell_type': 'markdown', 'id': '23de33d7', 'metadata': {}, 'source': ['## 1. Дизайн теста\n', '\n', '**Легенда.*...ута в заказ — **70%**. Команда сделала новую версию страницы, и владелец продукта ставит цель: *«новый чекаут должен поднять конверсию хотя бы на 1%»*. Версия сырая, поэтому рисковать всем трафиком он не хочет: на новый чекаут пойдут только **20% пользователей**. До чекаута в среднем доходит **7 500 пользователей в день**.\n', '\n', 'Единица рандомизации и анализа — **пользователь**: группа назначается по `user_id`, конверсия считается как доля пользователей, оформивших заказ.\n', '\n', ...]}, {'cell_type': 'code', 'execution_count': 2, 'id': 'b184649c', 'metadata': {'execution': {'iopub.execute_input': '2026-10-29T21:17:28.137906Z', 'iopub.status.busy': '2026-10-29T21:17:28.137504Z', 'iopub.status.idle': '2026-10-29T21:17:28.141243Z', 'shell.execute_reply': '2026-10-29T21:17:28.140531Z'}}, ...}, {'cell_type': 'code', 'execution_count': 3, 'id': 'f211df7f', 'metadata': {'cellView': 'form', 'execution': {'iopub.execute_input': '2026-10-29T21:17:28.142849Z', 'iopub.status.busy': '2026-10-29T21:17:28.142570Z', 'iopub.status.idle': '2026-10-29T21:17:28.146251Z', 'shell.execute_reply': '2026-10-29T21:17:28.145627Z'}, 'jupyter': {'source_hidden': True}, 'tags': ['solution']}, ...}, ...])
E        +  and   53 = len([{'cell_type': 'markdown', 'id': '87cd12a0', 'metadata': {}, 'source': ['# П2. Тестирование новой страницы чекаута. A/B тест на z-тесте\n', '\n', '> **Модуль:** A/B тестирование · **Блок:** практический · **Время:** 1.5 ч · **Опирается на:** 02, 04, П1\n', '\n', 'Интернет-магазин переделал страницу оформления заказа (чекаут) и хочет проверить её A/B тестом. На лекциях мы разобрали все кусочки по отдельности: размер выборки, z-тест, ошибки I и II рода, множественное тестирование, доверительные интервалы. В этой практике соберём их в **один сквозной кейс** — от дизайна теста до решения, которое мы принесём владельцу продукта.\n', '\n', ...]}, {'cell_type': 'markdown', 'id': '97cf0429', 'metadata': {}, 'source': ['## 0. Подготовка\n', '\n', '### Библиотеки']}, {'cell_type': 'code', 'execution_count': 1, 'id': 'a6b26eac', 'metadata': {'execution': {'iopub.execute_input': '2026-10-29T21:17:26.674885Z', 'iopub.status.busy': '2026-10-29T21:17:26.674684Z', 'iopub.status.idle': '2026-10-29T21:17:28.135336Z', 'shell.execute_reply': '2026-10-29T21:17:28.134637Z'}}, ...}, {'cell_type': 'markdown', 'id': '23de33d7', 'metadata': {}, 'source': ['## 1. Дизайн теста\n', '\n', '**Легенда.** Сейчас...ута в заказ — **70%**. Команда сделала новую версию страницы, и владелец продукта ставит цель: *«новый чекаут должен поднять конверсию хотя бы на 1%»*. Версия сырая, поэтому рисковать всем трафиком он не хочет: на новый чекаут пойдут только **20% пользователей**. До чекаута в среднем доходит **7 500 пользователей в день**.\n', '\n', 'Единица рандомизации и анализа — **пользователь**: группа назначается по `user_id`, конверсия считается как доля пользователей, оформивших заказ.\n', '\n', ...]}, {'cell_type': 'code', 'execution_count': 2, 'id': 'b184649c', 'metadata': {'execution': {'iopub.execute_input': '2026-10-29T21:17:28.137906Z', 'iopub.status.busy': '2026-10-29T21:17:28.137504Z', 'iopub.status.idle': '2026-10-29T21:17:28.141243Z', 'shell.execute_reply': '2026-10-29T21:17:28.140531Z'}}, ...}, {'cell_type': 'code', 'execution_count': 3, 'id': 'f211df7f', 'metadata': {'cellView': 'form', 'execution': {'iopub.execute_input': '2026-10-29T21:17:28.142849Z', 'iopub.status.busy': '2026-10-29T21:17:28.142570Z', 'iopub.status.idle': '2026-10-29T21:17:28.146251Z', 'shell.execute_reply': '2026-10-29T21:17:28.145627Z'}, 'jupyter': {'source_hidden': True}, 'tags': ['solution']}, ...}, ...])

tests/test_B01.py:656: AssertionError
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
>       assert len(forward) == 25, f"ссылок вперёд {len(forward)} != 25 (счёт ADR 0004, круг 2)"
E       AssertionError: ссылок вперёд 30 != 25 (счёт ADR 0004, круг 2)
E       assert 30 == 25
E        +  where 30 = len([('01', 'П1'), ('01', 'П1'), ('02', '04'), ('02', 'П1'), ('02', '05'), ('02', '05'), ...])

tests/test_B03.py:325: AssertionError
----------------------------- Captured stdout call -----------------------------

ссылок вперёд найдено: 30
пары (X→Y): [('01', 'П1'), ('02', '04'), ('02', '05'), ('02', '09'), ('02', '11'), ('02', '12'), ('02', 'П1'), ('02', 'П2'), ('03', '09'), ('03', 'П4'), ('04', '05'), ('04', '08'), ('04', 'П2'), ('04', 'П4'), ('05', '09'), ('06', '09'), ('07', '05'), ('07', '09'), ('07', '13'), ('12', '15'), ('П1', '05')]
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
E       AssertionError: 1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb cell 23: 25 слов изменено (>6), не в INV7-ALLOW
E         1. Дизайн и анализ экспериментов/04. Множественное тестирование гипотез/lecture.ipynb: число ячеек 79 -> 82
E         1. Дизайн и анализ экспериментов/05. Методы ускорения AB тестов/lecture.ipynb cell 68: 12 слов изменено (>6), не в INV7-ALLOW
E         1. Дизайн и анализ экспериментов/08. Графическое Тестирование/lecture.ipynb cell 60: 55 слов изменено (>6), не в INV7-ALLOW
E         1. Дизайн и анализ экспериментов/08. Графическое Тестирование/lecture.ipynb cell 118: 38 слов изменено (>6), не в INV7-ALLOW
E         1. Дизайн и анализ экспериментов/П2. Тестирование новой страницы чекаута. AB тест на z тесте/practice.ipynb: число ячеек 48 -> 53
E         1. Дизайн и анализ экспериментов/П4. Последовательное тестирование/practice.ipynb cell 3: 76 слов изменено (>6), не в INV7-ALLOW
E         1. Дизайн и анализ экспериментов/П4. Последовательное тестирование/practice.ipynb cell 58: 24 слов изменено (>6), не в INV7-ALLOW
E         1. Дизайн и анализ экспериментов/П4. Последовательное тестирование/practice.ipynb cell 87: 40 слов изменено (>6), не в INV7-ALLOW
E       assert not ['1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb cell 23: 25 слов изменено (>6), не в INV7-ALLOW', '1. Дизайн и анализ экспериментов/04. Множественное тестирование гипотез/lecture.ipynb: число ячеек 79 -> 82', '1. Дизайн и анализ экспериментов/05. Методы ускорения AB тестов/lecture.ipynb cell 68: 12 слов изменено (>6), не в INV7-ALLOW', '1. Дизайн и анализ экспериментов/08. Графическое Тестирование/lecture.ipynb cell 60: 55 слов изменено (>6), не в INV7-ALLOW', '1. Дизайн и анализ экспериментов/08. Графическое Тестирование/lecture.ipynb cell 118: 38 слов изменено (>6), не в INV7-ALLOW', '1. Дизайн и анализ экспериментов/П2. Тестирование новой страницы чекаута. AB тест на z тесте/practice.ipynb: число ячеек 48 -> 53', ...]

tests/test_B03.py:546: AssertionError
=========================== short test summary info ============================
FAILED tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb3] - A...
FAILED tests/test_B01.py::test_inv_10_only_source_changed[practice.ipynb1] - ...
FAILED tests/test_B03.py::test_inv_3_every_forward_link_has_marker - Assertio...
FAILED tests/test_B03.py::test_inv_7_notebooks_only_navigation_changes - Asse...
========================= 4 failed, 18 passed in 2.62s =========================
```

### Лог после правки (рабочее дерево; INV-3 включая точный счёт на ece0f4b)

```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 23 items

tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb0] PASSED [  4%]
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb1] PASSED [  8%]
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb2] PASSED [ 13%]
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb3] PASSED [ 17%]
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb4] PASSED [ 21%]
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb5] PASSED [ 26%]
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb6] PASSED [ 30%]
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb7] PASSED [ 34%]
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb8] PASSED [ 39%]
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb9] PASSED [ 43%]
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb10] PASSED [ 47%]
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb11] PASSED [ 52%]
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb12] PASSED [ 56%]
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb13] PASSED [ 60%]
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb14] PASSED [ 65%]
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb15] PASSED [ 69%]
tests/test_B01.py::test_inv_10_only_source_changed[practice.ipynb0] PASSED [ 73%]
tests/test_B01.py::test_inv_10_only_source_changed[practice.ipynb1] PASSED [ 78%]
tests/test_B01.py::test_inv_10_only_source_changed[practice.ipynb2] PASSED [ 82%]
tests/test_B01.py::test_inv_10_only_source_changed[practice.ipynb3] PASSED [ 86%]
tests/test_B03.py::test_inv_3_every_forward_link_has_marker PASSED       [ 91%]
tests/test_B03.py::test_inv_3_exact_count_on_commit_ece0f4b PASSED       [ 95%]
tests/test_B03.py::test_inv_7_notebooks_only_navigation_changes PASSED   [100%]

============================== 23 passed in 5.08s ==============================
```

### Проверка, что исправленные тесты всё ещё ловят свои дефекты

Скрипт `defect_check.py` (в scratchpad, в репозиторий не коммитится): реальные данные для INV-3, инъекции в памяти для INV-7 и INV-10. Вывод:

```
== B03 INV-3 на 045a060 (до маркера 01→П1), реальные данные git show
ссылок вперёд: 25
  FAIL-нарушение: X=01 Y=П1 cell=78: нет маркера; контекст: «лируем пользователей, а не события (см. П1) | | Временные ряды | Бл
== B03 INV-7 с инъекцией: в коммите 045a060 меняем код-ячейку 2 лекции 01 (source)
FAIL (дефект пойман): 1. Дизайн и анализ экспериментов/01. Статистика в Python. Бутстрап/lecture.ipynb cell 3: source code-ячейки изменён
== B01 INV-10 с инъекцией: outputs в одной B01-коммит-версии ноутбука
FAIL (дефект пойман): коммит f4e96fb: ячейка 7: поле outputs изменилось
```

Пояснения: 045a060 без маркера у 01→П1 ловится (INV-3). Инъекция не-source изменения в коммит B03 ловится (INV-7; первая попытка с 2-словной правкой в markdown-ячейке не ловилась, потому что это в пределах допуска ≤6 слов существующего теста, а не дефект правки — ячейка переделана на code). Инъекция outputs в коммит B01 `f4e96fb` ловится (INV-10).

Тот же `test_B04.py` на дереве до B04 (`d67f29a^`, из `git archive`, без изменений тестов): 16 из 17 падают, проходит только сборка сайта. Лог:

```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /tmp/claude-0/-root-Hypothesis-Testing-Course/4a53bf33-a7ca-458b-ab1b-a1293ce4774d/scratchpad/pre
plugins: platformdirs-4.14.8
collecting ... collected 17 items

tests/test_B04.py::test_inv_1_no_незначимо_безопасно_in_corpus FAILED    [  5%]
tests/test_B04.py::test_inv_1_detector_finds_violations_on_parent FAILED [ 11%]
tests/test_B04.py::test_inv_2_single_section_heading_in_04 FAILED        [ 17%]
tests/test_B04.py::test_inv_2_section_position_and_content FAILED        [ 23%]
tests/test_B04.py::test_inv_3_links_to_04_in_02_08_P2_P4 FAILED          [ 29%]
tests/test_B04.py::test_inv_3_05_no_pm3_and_template_non_inferiority FAILED [ 35%]
tests/test_B04.py::test_inv_3_02_guardrail_row_is_non_inferiority FAILED [ 41%]
tests/test_B04.py::test_inv_4_p2_task_5b_and_solution FAILED             [ 47%]
tests/test_B04.py::test_inv_4_p2_text_changes FAILED                     [ 52%]
tests/test_B04.py::test_inv_4_p2_outputs_match_parent_outside_new_cells FAILED [ 58%]
tests/test_B04.py::test_inv_5_p2_exec_prefix_and_516ba9a6 FAILED         [ 64%]
tests/test_B04.py::test_inv_5_nb04_new_code_cell_runs_in_clean_namespace FAILED [ 70%]
tests/test_B04.py::test_inv_5_numbers_in_new_markdown_appear_in_outputs FAILED [ 76%]
tests/test_B04.py::test_inv_6_p4_cell_003_legend FAILED                  [ 82%]
tests/test_B04.py::test_inv_6_p4_cell_058_and_087 FAILED                 [ 88%]
tests/test_B04.py::test_inv_7_adr_0005_terms FAILED                      [ 94%]
tests/test_B04.py::test_inv_7_build_site_exit_zero PASSED                [100%]

=================================== FAILURES ===================================
_________________ test_inv_1_no_незначимо_безопасно_in_corpus __________________

    def test_inv_1_no_незначимо_безопасно_in_corpus():
        """INV-1: в корпусе Курса I (HEAD) нет R1 и R2 (кроме исключений из ADR 0005)."""
        v = _violations(None)
        print(f"\nнарушений на HEAD: {len(v)}")
        for item in v:
            print("  ", item)
>       assert not v, f"нарушения INV-1 на HEAD: {len(v)}\n" + "\n".join(map(str, v))
E       AssertionError: нарушения INV-1 на HEAD: 4
E         ('04', 'VHh68vhO3TiX', 'R1', '| Тип метрики | Что проверяем | Нужно для запуска | Уровень значимости |\n| :--- | :--- | :--- | :--- |\n| Успеха (success) | Метрика улучшила')
E         ('П2', 'e3594ca8', 'R1', '1. Новый чекаут **раскатываем**, если основная метрика значимо выросла **и** контрольная значимо не ухудшилась.\n2. Вторичные метрики помогаю')
E         ('П4', 'cell-003', 'R1', '**Правило решения.** Раскатываем блок, если значимо выросла **хотя бы одна** основная метрика и контрольная значимо не ухудшилась.')
E         ('П4', 'cell-058', 'R2', 'На 6-й день конверсия пересекла границу GST: $z = 3.83$ при границе 3.50. Оценка **+0.94 п.п.**, почти вдвое выше MDE. mSPRT сработал ещё ра')
E       assert not [('04', 'VHh68vhO3TiX', 'R1', '| Тип метрики | Что проверяем | Нужно для запуска | Уровень значимости |\n| :--- | :--- | :--- | :--- |\n| Успеха (success) | Метрика улучшила'), ('П2', 'e3594ca8', 'R1', '1. Новый чекаут **раскатываем**, если основная метрика значимо выросла **и** контрольная значимо не ухудшилась.\n2. Вторичные метрики помогаю'), ('П4', 'cell-003', 'R1', '**Правило решения.** Раскатываем блок, если значимо выросла **хотя бы одна** основная метрика и контрольная значимо не ухудшилась.'), ('П4', 'cell-058', 'R2', 'На 6-й день конверсия пересекла границу GST: $z = 3.83$ при границе 3.50. Оценка **+0.94 п.п.**, почти вдвое выше MDE. mSPRT сработал ещё ра')]

tests/test_B04.py:186: AssertionError
----------------------------- Captured stdout call -----------------------------

нарушений на HEAD: 4
   ('04', 'VHh68vhO3TiX', 'R1', '| Тип метрики | Что проверяем | Нужно для запуска | Уровень значимости |\n| :--- | :--- | :--- | :--- |\n| Успеха (success) | Метрика улучшила')
   ('П2', 'e3594ca8', 'R1', '1. Новый чекаут **раскатываем**, если основная метрика значимо выросла **и** контрольная значимо не ухудшилась.\n2. Вторичные метрики помогаю')
   ('П4', 'cell-003', 'R1', '**Правило решения.** Раскатываем блок, если значимо выросла **хотя бы одна** основная метрика и контрольная значимо не ухудшилась.')
   ('П4', 'cell-058', 'R2', 'На 6-й день конверсия пересекла границу GST: $z = 3.83$ при границе 3.50. Оценка **+0.94 п.п.**, почти вдвое выше MDE. mSPRT сработал ещё ра')
________________ test_inv_1_detector_finds_violations_on_parent ________________

    def test_inv_1_detector_finds_violations_on_parent():
        """INV-1 (защита детектора): на родителе d67f29a детектор находит ≥4 нарушения,
        среди них 04 VHh68vhO3TiX, П2 e3594ca8, П4 cell-003, П4 cell-058."""
>       v = _violations(B04_PARENT)
            ^^^^^^^^^^^^^^^^^^^^^^^

tests/test_B04.py:192: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
tests/test_B04.py:156: in _violations
    for rel in _corpus_rels(rev):
               ^^^^^^^^^^^^^^^^^
tests/test_B04.py:101: in _corpus_rels
    files = _git("ls-tree", "-r", "--name-only", rev, "--", C1_NAME).splitlines()
            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
tests/test_B04.py:62: in _git
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT,
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

input = None, capture_output = True, timeout = None, check = True
popenargs = (['git', '-c', 'core.quotepath=off', 'ls-tree', '-r', '--name-only', ...],)
kwargs = {'cwd': PosixPath('/tmp/claude-0/-root-Hypothesis-Testing-Course/4a53bf33-a7ca-458b-ab1b-a1293ce4774d/scratchpad/pre'), 'text': True, 'encoding': 'utf-8', 'stdout': -1, ...}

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
E               subprocess.CalledProcessError: Command '['git', '-c', 'core.quotepath=off', 'ls-tree', '-r', '--name-only', 'd67f29a^', '--', '1. Дизайн и анализ экспериментов']' returned non-zero exit status 128.

/usr/lib/python3.12/subprocess.py:571: CalledProcessError
___________________ test_inv_2_single_section_heading_in_04 ____________________

    def test_inv_2_single_section_heading_in_04():
        """INV-2: заголовок «## Позиция курса по guardrail-метрикам» — ровно в одной ячейке корпуса, в 04."""
        pat = re.compile(r"(?m)^## Позиция курса по guardrail-метрикам\s*$")
        hits = []
        for rel in _corpus_rels(None):
            if rel.endswith("README.md"):
                hits += [(rel, "README")] * len(pat.findall(_blob(None, rel)))
                continue
            for i, c in enumerate(_nb(rel)["cells"]):
                if pat.search(_src(c)):
                    hits.append((rel, _cid(c) or i))
        print(f"\nячейки с заголовком: {hits}")
>       assert len(hits) == 1, f"заголовок встречается {len(hits)} раз: {hits}"
E       AssertionError: заголовок встречается 0 раз: []
E       assert 0 == 1
E        +  where 0 = len([])

tests/test_B04.py:215: AssertionError
----------------------------- Captured stdout call -----------------------------

ячейки с заголовком: []
___________________ test_inv_2_section_position_and_content ____________________

    def test_inv_2_section_position_and_content():
        """INV-2: раздел стоит после «## На какую метрику смотреть?» и до «## Заключение»;
        в тексте раздела есть все регэкспы спеки; есть code-ячейка с def ni_n_per_group."""
        cells = _nb(NB04)["cells"]
>       h, sec = _section_cells(cells)
                 ^^^^^^^^^^^^^^^^^^^^^

tests/test_B04.py:223: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

cells = [{'cell_type': 'markdown', 'metadata': {}, 'source': ['# 04. Множественное тестирование гипотез\n', '\n', '**План заня...рдились.\n', '\n', ...]}, {'cell_type': 'markdown', 'metadata': {'id': 'XtXVt72pzkPW'}, 'source': ['### Ответы']}, ...]

    def _section_cells(cells):
        """Раздел «Позиция курса»: ячейки от заголовка до следующей ячейки, начинающейся с «## »."""
        idx = [i for i, c in enumerate(cells)
               if c.get("cell_type") == "markdown" and re.search(r"(?m)^## Позиция курса по guardrail-метрикам\s*$", _src(c))]
>       assert len(idx) == 1, f"ячеек с заголовком раздела: {len(idx)}"
E       AssertionError: ячеек с заголовком раздела: 0
E       assert 0 == 1
E        +  where 0 = len([])

tests/test_B04.py:171: AssertionError
____________________ test_inv_3_links_to_04_in_02_08_P2_P4 _____________________

    def test_inv_3_links_to_04_in_02_08_P2_P4():
        """INV-3: в 08, П2, П4, 02 есть markdown-ячейка со ссылкой на 04 и «Позиция курса по guardrail»
        в пределах 200 символов после ссылки; в 02 — ещё маркер «позже в курсе» в 40 символах после ')»."""
        problems = []
        for rel in (NB08, NBP2, NBP4, NB02):
            cells = _nb(rel)["cells"]
            link = f"]({URL04})"
            ok = False
            for c in cells:
                if c.get("cell_type") != "markdown":
                    continue
                text = _src(c)
                pos = text.find(link)
                while pos != -1:
                    after_end = pos + len(link)
                    window = text[after_end:after_end + 200]
                    if "Позиция курса по guardrail" in window:
                        if rel == NB02:
                            if "позже в курсе" in text[after_end:after_end + 40]:
                                ok = True
                        else:
                            ok = True
                    pos = text.find(link, pos + 1)
            if not ok:
                problems.append(f"{Path(rel).parent.name}: нет ссылки с «Позиция курса по guardrail» в 200 символах"
                                + (" и маркером «позже в курсе» в 40" if rel == NB02 else ""))
>       assert not problems, "\n".join(problems)
E       AssertionError: 08. Графическое Тестирование: нет ссылки с «Позиция курса по guardrail» в 200 символах
E         П2. Тестирование новой страницы чекаута. AB тест на z тесте: нет ссылки с «Позиция курса по guardrail» в 200 символах
E         П4. Последовательное тестирование: нет ссылки с «Позиция курса по guardrail» в 200 символах
E         02. Введение в тестирование гипотез и дизайн AB: нет ссылки с «Позиция курса по guardrail» в 200 символах и маркером «позже в курсе» в 40
E       assert not ['08. Графическое Тестирование: нет ссылки с «Позиция курса по guardrail» в 200 символах', 'П2. Тестирование новой страницы чекаута. AB тест на z тесте: нет ссылки с «Позиция курса по guardrail» в 200 символах', 'П4. Последовательное тестирование: нет ссылки с «Позиция курса по guardrail» в 200 символах', '02. Введение в тестирование гипотез и дизайн AB: нет ссылки с «Позиция курса по guardrail» в 200 символах и маркером «позже в курсе» в 40']

tests/test_B04.py:262: AssertionError
______________ test_inv_3_05_no_pm3_and_template_non_inferiority _______________

    def test_inv_3_05_no_pm3_and_template_non_inferiority():
        """INV-3: в 05 нет «±3%»; ячейка шаблона (5f10f37ab490) содержит non-inferiority."""
        nb = _nb(NB05)
        all_text = "\n".join(_src(c) for c in nb["cells"])
>       assert "±3%" not in all_text, "в 05 осталось «±3%»"
E       AssertionError: в 05 осталось «±3%»
E       assert '±3%' not in '# 05. Метод... сам себя.\n'
E         
E         '±3%' is contained here:
E           # 05. Методы ускорения A/B-тестов
E           
E           **План занятия**
E           
E           1. Зачем ускорять A/B-тесты и что можно изменить в дизайне теста....
E         
E         ...Full output truncated, use '-vv' to show

tests/test_B04.py:269: AssertionError
________________ test_inv_3_02_guardrail_row_is_non_inferiority ________________

    def test_inv_3_02_guardrail_row_is_non_inferiority():
        """INV-3: в 02 строка таблицы Guardrail не содержит «| Увеличение |» и говорит про non-inferiority."""
        rows = [line for c in _nb(NB02)["cells"] for line in _src(c).splitlines() if line.startswith("| **Guardrail**")]
        assert len(rows) == 1, f"строк Guardrail в 02: {len(rows)}"
>       assert "| Увеличение |" not in rows[0], f"строка осталась «Увеличение»: {rows[0]}"
E       AssertionError: строка осталась «Увеличение»: | **Guardrail** | Прослушанных минут подкастов | Увеличение |
E       assert '| Увеличение |' not in '| **Guardra...Увеличение |'
E         
E         '| Увеличение |' is contained here:
E           | **Guardrail** | Прослушанных минут подкастов | Увеличение |
E         ?                                                ++++++++++++++

tests/test_B04.py:278: AssertionError
______________________ test_inv_4_p2_task_5b_and_solution ______________________

    def test_inv_4_p2_task_5b_and_solution():
        """INV-4: между 5cdad773 и b8504eb6 есть «### Задание 5б» и code-ячейка с тегом solution,
        где определены def ni_test и def ni_sample_size_total."""
        cells = _nb(NBP2)["cells"]
        ids = [_cid(c) for c in cells]
        i0, i1 = ids.index("5cdad773"), ids.index("b8504eb6")
        between = cells[i0 + 1:i1]
>       assert any(c.get("cell_type") == "markdown" and re.search(r"(?m)^### Задание 5б", _src(c)) for c in between), \
            "между 5cdad773 и b8504eb6 нет «### Задание 5б»"
E       AssertionError: между 5cdad773 и b8504eb6 нет «### Задание 5б»
E       assert False
E        +  where False = any(<generator object test_inv_4_p2_task_5b_and_solution.<locals>.<genexpr> at 0x776e5e3bbe20>)

tests/test_B04.py:290: AssertionError
__________________________ test_inv_4_p2_text_changes __________________________

    def test_inv_4_p2_text_changes():
        """INV-4: e3594ca8 содержит non-inferiority и «0.3 п.п.»; «не ухудшилась» нигде в П2 (source и outputs);
        в 2d422eba нет «Non-inferiority для ошибок оплаты»."""
        cells = _nb(NBP2)["cells"]
        e = _src(_find_cell(cells, "e3594ca8"))
>       assert "non-inferiority" in e and "0.3 п.п." in e, "e3594ca8 без non-inferiority или 0.3 п.п."
E       AssertionError: e3594ca8 без non-inferiority или 0.3 п.п.
E       assert ('non-inferiority' in '## 4. Несколько метрик и итоговое решение\n\nНа одну конверсию в реальном тесте не смотрят. До запуска мы договорились о **ролях метрик** и о **правиле решения** — это делается заранее, чтобы потом не подгонять выводы под результат.\n\n| Метрика | Колонка | Роль | Что хотим | Альтернатива |\n|---|---|---|---|---|\n| Конверсия в заказ | `converted` | **основная** | рост | двусторонняя |\n| Выручка на пользователя (ARPU) | `revenue` | вторичная | рост | двусторонняя |\n| Время на чекауте | `checkout_time_sec` | вторичная | снижение | двусторонняя |\n| Доля пользователей с ошибкой оплаты | `payment_error` | **контрольная** (guardrail) | не вырасти | односторонняя: B хуже A |\n\n**Правило решения:**\n\n1. Новый чекаут **раскатываем**, если основная метрика значимо выросла **и** контрольная значимо не ухудшилась.\n2. Вторичные метрики помогают понять механизм эффекта. Их несколько, поэтому применяем к ним **поправку Холма**: иначе с ростом числа метрик растёт шанс случайно «найти» эффект хоть где-то (лекция 04).\n3. Контрольную метрику проверяем **односторонне и без поправки**: здесь страшнее пропустить вред (ошибка II рода), чем лишний раз поднять тревогу (ошибка I рода). Поправка ослабила бы её чувствительность к вреду.\n\nОсновная метрика одна, поэтому её α не делим.\n\n### Задание 5. Тест для средних\n\nВсе четыре метрики — средние по пользователям (конверсия и ошибка оплаты — средние 0/1). Реализуйте `mean_test(x_a, x_b, alternative)` — z-тест для разности средних с непулированной дисперсией (при наших размерах выборок он совпадает с t-тестом Уэлча):\n\n* `effect` — $\\bar x_B - \\bar x_A$, `ci` — его двусторонний 95% ДИ;\n* `uplift` — $\\bar x_B / \\bar x_A - 1$;\n* `p_value`: при `alternative="two-sided"` — двусторонний, при `alternative="larger"` — односторонний для $H_1: \\mu_B > \\mu_A$.')

tests/test_B04.py:303: AssertionError
_____________ test_inv_4_p2_outputs_match_parent_outside_new_cells _____________

    def test_inv_4_p2_outputs_match_parent_outside_new_cells():
        """INV-4: у всех ячеек П2, кроме новых (b04a5b01…05) и 516ba9a6, outputs совпадают с родителем d67f29a.
        Набор новых ячеек — ровно b04a5b01…05."""
        cur = _nb(NBP2)["cells"]
>       old = _nb(NBP2, B04_PARENT)["cells"]
              ^^^^^^^^^^^^^^^^^^^^^

tests/test_B04.py:314: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
tests/test_B04.py:71: in _nb
    return json.loads(_blob(rev, rel))
                      ^^^^^^^^^^^^^^^
tests/test_B04.py:67: in _blob
    return (ROOT / rel).read_text(encoding="utf-8") if rev is None else _git("show", f"{rev}:{rel}")
                                                                        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
tests/test_B04.py:62: in _git
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT,
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

input = None, capture_output = True, timeout = None, check = True
popenargs = (['git', '-c', 'core.quotepath=off', 'show', 'd67f29a^:1. Дизайн и анализ экспериментов/П2. Тестирование новой страницы чекаута. AB тест на z тесте/practice.ipynb'],)
kwargs = {'cwd': PosixPath('/tmp/claude-0/-root-Hypothesis-Testing-Course/4a53bf33-a7ca-458b-ab1b-a1293ce4774d/scratchpad/pre'), 'text': True, 'encoding': 'utf-8', 'stdout': -1, ...}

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
E               subprocess.CalledProcessError: Command '['git', '-c', 'core.quotepath=off', 'show', 'd67f29a^:1. Дизайн и анализ экспериментов/П2. Тестирование новой страницы чекаута. AB тест на z тесте/practice.ipynb']' returned non-zero exit status 128.

/usr/lib/python3.12/subprocess.py:571: CalledProcessError
____________________ test_inv_5_p2_exec_prefix_and_516ba9a6 ____________________

    @pytest.mark.slow
    def test_inv_5_p2_exec_prefix_and_516ba9a6():
        """INV-5: П2 исполняется от первой code-ячейки до b04a5b04 и затем 516ba9a6 (cwd = папка П2,
        MPLBACKEND=Agg, socket заблокирован, таймаут 600 с). Ошибок нет; в stdout 5 строк-префиксов;
        N для guardrail совпадает (±1) с независимым расчётом по формуле."""
        from scipy.stats import norm
    
        p2_dir = (ROOT / NBP2).parent
        cells = _nb(NBP2)["cells"]
        ids = [_cid(c) for c in cells]
>       stop = ids.index("b04a5b04")
               ^^^^^^^^^^^^^^^^^^^^^
E       ValueError: 'b04a5b04' is not in list

tests/test_B04.py:378: ValueError
____________ test_inv_5_nb04_new_code_cell_runs_in_clean_namespace _____________

    @pytest.mark.slow
    def test_inv_5_nb04_new_code_cell_runs_in_clean_namespace():
        """INV-5: новая code-ячейка раздела 04 исполняется в чистом namespace (без сети)."""
        cells = _nb(NB04)["cells"]
>       _, sec = _section_cells(cells)
                 ^^^^^^^^^^^^^^^^^^^^^

tests/test_B04.py:407: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

cells = [{'cell_type': 'markdown', 'metadata': {}, 'source': ['# 04. Множественное тестирование гипотез\n', '\n', '**План заня...рдились.\n', '\n', ...]}, {'cell_type': 'markdown', 'metadata': {'id': 'XtXVt72pzkPW'}, 'source': ['### Ответы']}, ...]

    def _section_cells(cells):
        """Раздел «Позиция курса»: ячейки от заголовка до следующей ячейки, начинающейся с «## »."""
        idx = [i for i, c in enumerate(cells)
               if c.get("cell_type") == "markdown" and re.search(r"(?m)^## Позиция курса по guardrail-метрикам\s*$", _src(c))]
>       assert len(idx) == 1, f"ячеек с заголовком раздела: {len(idx)}"
E       AssertionError: ячеек с заголовком раздела: 0
E       assert 0 == 1
E        +  where 0 = len([])

tests/test_B04.py:171: AssertionError
_____________ test_inv_5_numbers_in_new_markdown_appear_in_outputs _____________

    def test_inv_5_numbers_in_new_markdown_appear_in_outputs():
        """INV-5: каждое число в новых markdown-ячейках 04 и П2 есть в outputs новых code-ячеек того же
        ноутбука. Номера занятий и δ, α из постановки — в NUM_EXCLUDED."""
        # 04: раздел (markdown и code), outputs новых code-ячеек раздела
        cells = _nb(NB04)["cells"]
>       _, sec = _section_cells(cells)
                 ^^^^^^^^^^^^^^^^^^^^^

tests/test_B04.py:422: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

cells = [{'cell_type': 'markdown', 'metadata': {}, 'source': ['# 04. Множественное тестирование гипотез\n', '\n', '**План заня...рдились.\n', '\n', ...]}, {'cell_type': 'markdown', 'metadata': {'id': 'XtXVt72pzkPW'}, 'source': ['### Ответы']}, ...]

    def _section_cells(cells):
        """Раздел «Позиция курса»: ячейки от заголовка до следующей ячейки, начинающейся с «## »."""
        idx = [i for i, c in enumerate(cells)
               if c.get("cell_type") == "markdown" and re.search(r"(?m)^## Позиция курса по guardrail-метрикам\s*$", _src(c))]
>       assert len(idx) == 1, f"ячеек с заголовком раздела: {len(idx)}"
E       AssertionError: ячеек с заголовком раздела: 0
E       assert 0 == 1
E        +  where 0 = len([])

tests/test_B04.py:171: AssertionError
________________________ test_inv_6_p4_cell_003_legend _________________________

    def test_inv_6_p4_cell_003_legend():
        """INV-6: cell-003 содержит «0.2 п.п.», «mSPRT», «14» и URL-04."""
        c = _src(_find_cell(_nb(NBP4)["cells"], "cell-003"))
        for term in ["0.2 п.п.", "mSPRT", "14", URL04]:
>           assert term in c, f"в cell-003 нет «{term}»"
E           AssertionError: в cell-003 нет «0.2 п.п.»
E           assert '0.2 п.п.' in '### Легенда\n\nСервис бронирования отелей добавил на главную блок **«Горящие предложения»**. Скидочные варианты должны подтолкнуть пользователей к бронированию. В тест приходит около **6 000 новых пользователей в день**, сплит 50/50, поэтому в группе примерно 3 000 человек в день. Единица рандомизации и анализа — пользователь, момент попадания в тест — первый заход на главную.\n\nПродакт хочет смотреть результаты **каждый день** и закончить тест, как только «стало значимо». Обычный z-тест из П2 этого не позволяет, поэтому нам нужен план.\n\n| Метрика | Роль | Что хотим |\n|---|---|---|\n| Конверсия в бронирование | **основная** | рост, MDE +0.5 п.п. при базе 5% |\n| Выручка на пользователя | **основная** | рост |\n| Доля пользователей с отменой брони | **контрольная** | не вырасти |\n\n**Правило решения.** Раскатываем блок, если значимо выросла **хотя бы одна** основная метрика и контрольная значимо не ухудшилась.\n\n**Вопрос.** Почему у основных метрик в плане стоит уровень значимости 2.5%, а не 5%?\n\n<details>\n<summary><b>Ответ</b> (нажмите, чтобы раскрыть)</summary>\n\nШансов на победу два: конверсия и выручка. Если проверять каждую на уровне 5%, вероятность хотя бы одного ложного «раскатываем» при отсутствии эффектов приблизится к 10%. По Бонферрони (лекция 04) делим $\\alpha$ поровну: 2.5% на метрику. Контрольная метрика в этой поправке не участвует: она не открывает раскатку, а только запрещает её, поэтому лишние проверки по ней не повышают шанс ложного запуска.\n\n</details>'

tests/test_B04.py:442: AssertionError
________________________ test_inv_6_p4_cell_058_and_087 ________________________

    def test_inv_6_p4_cell_058_and_087():
        """INV-6: cell-058 не содержит «всё выполнено»; cell-087 содержит +0.43, +0.34, +0.36, 0.2 п.п.,
        а каждое из трёх чисел есть в выводе cell-086."""
        cells = _nb(NBP4)["cells"]
>       assert "всё выполнено" not in _src(_find_cell(cells, "cell-058")), "в cell-058 осталось «всё выполнено»"
E       AssertionError: в cell-058 осталось «всё выполнено»
E       assert 'всё выполнено' not in 'На 6-й день...десь не так.'
E         
E         'всё выполнено' is contained here:
E           На 6-й день конверсия пересекла границу GST: $z = 3.83$ при границе 3.50. Оценка **+0.94 п.п.**, почти вдвое выше MDE. mSPRT сработал ещё раньше, на 2-й день, с оценкой +1.74 п.п. Выручка и отмены значимо не изменились. По правилу решения всё выполнено: основная метрика выросла, контрольная не ухудшилась.
E         ?                                                                                                                                                                                                                                                ++++++...
E         
E         ...Full output truncated, use '-vv' to show

tests/test_B04.py:449: AssertionError
__________________________ test_inv_7_adr_0005_terms ___________________________

    def test_inv_7_adr_0005_terms():
        """INV-7: ADR 0005 существует и содержит «позиция по умолчанию», «non-inferiority», «гейткипинг», «вопрос 5»."""
>       assert ADR5.exists(), "нет docs/decisions/0005-guardrail-position.md"
E       AssertionError: нет docs/decisions/0005-guardrail-position.md
E       assert False
E        +  where False = exists()
E        +    where exists = PosixPath('/tmp/claude-0/-root-Hypothesis-Testing-Course/4a53bf33-a7ca-458b-ab1b-a1293ce4774d/scratchpad/pre/docs/decisions/0005-guardrail-position.md').exists

tests/test_B04.py:461: AssertionError
=========================== short test summary info ============================
FAILED tests/test_B04.py::test_inv_1_no_незначимо_безопасно_in_corpus - Asser...
FAILED tests/test_B04.py::test_inv_1_detector_finds_violations_on_parent - su...
FAILED tests/test_B04.py::test_inv_2_single_section_heading_in_04 - Assertion...
FAILED tests/test_B04.py::test_inv_2_section_position_and_content - Assertion...
FAILED tests/test_B04.py::test_inv_3_links_to_04_in_02_08_P2_P4 - AssertionEr...
FAILED tests/test_B04.py::test_inv_3_05_no_pm3_and_template_non_inferiority
FAILED tests/test_B04.py::test_inv_3_02_guardrail_row_is_non_inferiority - As...
FAILED tests/test_B04.py::test_inv_4_p2_task_5b_and_solution - AssertionError...
FAILED tests/test_B04.py::test_inv_4_p2_text_changes - AssertionError: e3594c...
FAILED tests/test_B04.py::test_inv_4_p2_outputs_match_parent_outside_new_cells
FAILED tests/test_B04.py::test_inv_5_p2_exec_prefix_and_516ba9a6 - ValueError...
FAILED tests/test_B04.py::test_inv_5_nb04_new_code_cell_runs_in_clean_namespace
FAILED tests/test_B04.py::test_inv_5_numbers_in_new_markdown_appear_in_outputs
FAILED tests/test_B04.py::test_inv_6_p4_cell_003_legend - AssertionError: в c...
FAILED tests/test_B04.py::test_inv_6_p4_cell_058_and_087 - AssertionError: в ...
FAILED tests/test_B04.py::test_inv_7_adr_0005_terms - AssertionError: нет doc...
========================= 16 failed, 1 passed in 3.67s =========================
```

## Непокрытые инварианты

Все семь инвариантов B04 покрыты машинной проверкой. Оговорки, которые надо знать ревьюеру:
- INV-5, «socket заблокирован»: блокировка ставится в ядре (`socket.socket` подменяется в setup-ячейке). Отрицательная проверка «попытка соединения бросает исключение» не делалась: тест проверяет, что ячейки исполняются без ошибок, а не что сеть реально недоступна.
- INV-5, «числа из текста задания 5б сверены с выводом»: сверка выполнена по committed outputs ячеек (regex `\d+[.,]\d+|\d{2,}`), исключения — `NUM_EXCLUDED` в тесте (номера занятий 04/05/08 и δ, α из постановки). Список исключений — кандидат на ревью, а не произвольный.
- INV-5: N для guardrail сверяется с независимой формулой (scipy `norm.ppf`), значения SHARE_B, P_ERR_PLAN, MARGIN берутся из той же исполненной ячейки (probe-ячейка в памяти, файл не меняется).
- INV-1: исключения берутся из раздела «### Исключения INV-1» ADR 0005; сейчас список пуст, так что тест строгий.
- INV-7: «pytest tests/ зелёный» проверяется прогоном каталога, а не отдельным тестом (рекурсия исключена).
- Маркер `slow` зарегистрирован в `tests/conftest.py` (круг 2). Тесты не пропускаются.
- Правило «фрагменты URL в 04» из заметки кодера: в 04 проверяемые числа вычисляются после удаления `](…)` — URL не дают ложных нарушений.

## Полный лог прогона

### `tests/test_B04.py` целиком (`pytest tests/test_B04.py -v -s`)
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
cachedir: .pytest_cache
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... /root/Hypothesis-Testing-Course/tests/test_B04.py:368: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
/root/Hypothesis-Testing-Course/tests/test_B04.py:403: PytestUnknownMarkWarning: Unknown pytest.mark.slow - is this a typo?  You can register custom marks to avoid this warning - for details, see https://docs.pytest.org/en/stable/how-to/mark.html
  @pytest.mark.slow
collected 17 items

tests/test_B04.py::test_inv_1_no_незначимо_безопасно_in_corpus 
нарушений на HEAD: 0
PASSED
tests/test_B04.py::test_inv_1_detector_finds_violations_on_parent 
нарушений на d67f29a^: 4
   ('04', 'VHh68vhO3TiX', 'R1', '| Тип метрики | Что проверяем | Нужно для запуска | Уровень значимости |\n| :--- | :--- | :--- | :--- |\n| Успеха (success) | Метрика улучшила')
   ('П2', 'e3594ca8', 'R1', '1. Новый чекаут **раскатываем**, если основная метрика значимо выросла **и** контрольная значимо не ухудшилась.\n2. Вторичные метрики помогаю')
   ('П4', 'cell-003', 'R1', '**Правило решения.** Раскатываем блок, если значимо выросла **хотя бы одна** основная метрика и контрольная значимо не ухудшилась.')
   ('П4', 'cell-058', 'R2', 'На 6-й день конверсия пересекла границу GST: $z = 3.83$ при границе 3.50. Оценка **+0.94 п.п.**, почти вдвое выше MDE. mSPRT сработал ещё ра')
PASSED
tests/test_B04.py::test_inv_2_single_section_heading_in_04 
ячейки с заголовком: [('1. Дизайн и анализ экспериментов/04. Множественное тестирование гипотез/lecture.ipynb', 78)]
PASSED
tests/test_B04.py::test_inv_2_section_position_and_content PASSED
tests/test_B04.py::test_inv_3_links_to_04_in_02_08_P2_P4 PASSED
tests/test_B04.py::test_inv_3_05_no_pm3_and_template_non_inferiority PASSED
tests/test_B04.py::test_inv_3_02_guardrail_row_is_non_inferiority PASSED
tests/test_B04.py::test_inv_4_p2_task_5b_and_solution PASSED
tests/test_B04.py::test_inv_4_p2_text_changes PASSED
tests/test_B04.py::test_inv_4_p2_outputs_match_parent_outside_new_cells PASSED
tests/test_B04.py::test_inv_5_p2_exec_prefix_and_516ba9a6 [IPKernelApp] WARNING | Kernel is running over TCP without encryption. All communication (including code and outputs) is sent in plain text and is susceptible to eavesdropping. Use IPC transport or launch with kernel manager-provisioned CurveZMQ keys to enable transport encryption.

N printed=84152, N независимо=84152; SHARE_B=0.2 P_ERR_PLAN=0.02 MARGIN=0.003
stdout:
Наша формула:  N = 101,408  (A: 81,126, B: 20,282)
statsmodels:   N = 102,016
Доля B на 100 тыс. последовательных user_id: 0.1992
Совпадение групп с тестом с другой солью: 0.681  (при независимости 0.8² + 0.2² = 0.68)
z = 1.295, p-value = 0.1955 — совпадает со statsmodels
A/A: ошибка I рода  0.0492  95% ДИ [0.0463, 0.0523]   (ожидаем 0.05)
A/B: мощность      0.7982  95% ДИ [0.7925, 0.8037]   (ожидаем 0.8)
Мощность при эффекте +0.5 п.п.: 0.29
(105330, 7)
Период: 2026-09-07 — 2026-09-20
Строк было: 105,330, стало: 104,960
  полных дублей:              250
  пользователей в обеих группах: 60
Строк, где группа не совпадает с хешем: до очистки 60, после 0
A: 83,878  B: 21,082  доля B = 0.2009
SRM p-value = 0.487 -> дисбаланса нет
Доля B по дням: от 0.196 до 0.210
Конверсия: A = 69.86%, B = 71.25%
Абсолютный эффект: +1.39 п.п.  95% ДИ [+0.70, +2.07]
Относительный:     +1.99%      95% ДИ [+1.00%, +2.97%]
p-value = 0.00008

При раскатке на всех: +104 заказов в день, 95% ДИ [+53, +156]
Совпадает с тестом Уэлча
Плановая база P_ERR_PLAN = 0.02, δ = MARGIN = 0.003 (0.3 п.п.), α = 0.05 односторонний
N для guardrail (мощность 80%, истинная разность 0): 84,152
N по плану дизайна: 101,408
Мощность NI при фактических n_A, n_B: 87.2% (n_A = 83,878, n_B = 21,082)
Относительная граница: 15% от плановой доли ошибок 2%
NI на данных: эффект +0.220 п.п., верхняя граница 90% ДИ +0.406 п.п., p 0.240, доказана: False
PROBE 0.2 0.02 0.003

PASSED
tests/test_B04.py::test_inv_5_nb04_new_code_cell_runs_in_clean_namespace [IPKernelApp] WARNING | Kernel is running over TCP without encryption. All communication (including code and outputs) is sent in plain text and is susceptible to eavesdropping. Use IPC transport or launch with kernel manager-provisioned CurveZMQ keys to enable transport encryption.
PASSED
tests/test_B04.py::test_inv_5_numbers_in_new_markdown_appear_in_outputs PASSED
tests/test_B04.py::test_inv_6_p4_cell_003_legend PASSED
tests/test_B04.py::test_inv_6_p4_cell_058_and_087 PASSED
tests/test_B04.py::test_inv_7_adr_0005_terms PASSED
tests/test_B04.py::test_inv_7_build_site_exit_zero PASSED

============================= 17 passed in 14.81s ==============================
```

### `pytest tests/ -q` (весь каталог)
```
........................................................................ [ 11%]
........................................................s..........s.... [ 23%]
........................................................................ [ 35%]
........................................................................ [ 47%]
........................................................................ [ 59%]
........................................................................ [ 71%]
........................................................................ [ 83%]
........................................................................ [ 95%]
.........................                                                [100%]
599 passed, 2 skipped in 48.32s
```

## Круг 2

Замечания ревьюера `reports/reviewer-B04.md` (вердикт FAIL, круг 1) и указания формана. HEAD на момент прогона — `2ecfb8b` (круг 2 кодера, ячейка 80 лекции 04 изменена). Файлы курса не менялись, не коммичено.

### 1. Счёт ссылок вперёд на коммите B04 (`d67f29a`)

Новый тест `test_inv_7_forward_links_30_on_commit_d67f29a` через `forward_report` из `test_B03.py`: на `d67f29a` ровно 30 ссылок, у всех маркер, и `Counter(forward(d67f29a)) − Counter(forward(ece0f4b))` равно `{02→04, 04→05, 04→08, 04→П2, 04→П4}`; пары с ece0f4b не пропадают.

```python
def test_inv_7_forward_links_30_on_commit_d67f29a():
    """INV-7(b): на коммите B04 (d67f29a) ссылок вперёд ровно 30, все с маркером «позже в курсе»;
    относительно ece0f4b (счёт B03) новые пары — ровно {02→04, 04→05, 04→08, 04→П2, 04→П4}.
    Точный счёт — только на коммите задачи через git show (соглашение tests/README.md)."""
    from collections import Counter
    import test_B03 as b3  # детектор ссылок вперёд (тот же, что в B03 INV-3)

    forward, failures = b3.forward_report(B04_COMMIT)
    base, base_fail = b3.forward_report("ece0f4b")
    assert not base_fail, "на ece0f4b уже есть ссылки без маркера"
    print(f"\n{B04_COMMIT}: ссылок вперёд {len(forward)}; ece0f4b: {len(base)}")
    assert len(forward) == 30, f"на {B04_COMMIT} ссылок вперёд {len(forward)} != 30"
    assert not failures, "\n".join(failures)
    cf, cb = Counter(forward), Counter(base)
    assert not (cb - cf), f"пары, пропавшие относительно ece0f4b: {cb - cf}"
    new = cf - cb
    expected = Counter({("02", "04"), ("04", "05"), ("04", "08"), ("04", "П2"), ("04", "П4")})
    print("новые пары относительно ece0f4b:", sorted(new.elements()))
    assert new == expected, f"новые пары {sorted(new.elements())} != {sorted(expected.elements())}"
```

### 2. B03 INV-7 — все коммиты с темой «B03:» против родителей

Теперь перебираются `045a060` и `ece0f4b` (и `971bd97`, который ноутбуков не меняет), каждый против `h^`. Проверка на непустой набор затронутых ноутбуков. Порог ≤6 слов и `INV7-ALLOW` не менялись.

```python
def b03_commits():
    """Коммиты с темой «B03:», от старого к новому (как _b01_commits в test_B01)."""
    log = _git("log", "--reverse", "--format=%H%x00%s").decode("utf-8").splitlines()
    return [line.split("\x00")[0] for line in log if line.split("\x00", 1)[1].startswith("B03:")]

def test_inv_7_notebooks_only_navigation_changes():
    """INV-7: каждый коммит с темой «B03:», менявший ноутбук Курса I, сравнивается с родителем
    (`h^:path` против `h:path`, не с рабочим деревом). Проверки: число ячеек, cell_type,
    outputs и source code-ячеек; в markdown-ячейках после удаления маркеров различие ≤ 6 слов
    (кроме явного списка INV7-ALLOW в ADR 0004). Ноутбуки должны быть затронуты хотя бы одним коммитом."""
    allowed = _allowed_inv7(read_text(ADR4)) if ADR4.exists() else set()
    num_of = {notebook_path(n).relative_to(ROOT).as_posix(): n for n in ALL_NUMS}
    commits = b03_commits()
    assert commits, "нет коммитов «B03:»"
    touched_nb = []
    problems = []
    for h in commits:
        files = _git("show", "--name-only", "--no-renames", "--format=", h).decode("utf-8").split("\n")
        for rel in (f for f in files if f in num_of):
            touched_nb.append((h[:7], rel))
            num = num_of[rel]
            old = _git_nb(f"{h}^", rel)
            new = _git_nb(h, rel)
            oc, nc = old["cells"], new["cells"]
            if len(oc) != len(nc):
                problems.append(f"{h[:7]} {rel}: число ячеек {len(oc)} -> {len(nc)}")
                continue
            for i, (o, n) in enumerate(zip(oc, nc)):
                if o.get("cell_type") != n.get("cell_type"):
                    problems.append(f"{h[:7]} {rel} cell {i}: cell_type изменён")
                    continue
                if n["cell_type"] == "code":
                    if cell_text(o) != cell_text(n):
                        problems.append(f"{h[:7]} {rel} cell {i}: source code-ячейки изменён")
                    if o.get("outputs") != n.get("outputs"):
                        problems.append(f"{h[:7]} {rel} cell {i}: outputs изменены")
                elif n["cell_type"] == "markdown":
                    ot, nt = cell_text(o), cell_text(n)
                    if ot == nt:
                        continue
                    ch = _word_changes(ot, _nav_free(nt))
                    if ch > 6 and (rel, i) not in allowed and (num, i) not in allowed:
                        problems.append(f"{h[:7]} {rel} cell {i}: {ch} слов изменено (>6), не в INV7-ALLOW")
    print(f"\nкоммиты B03: {[c[:7] for c in commits]}; пары (коммит, ноутбук): {touched_nb}")
    assert touched_nb, "ни один коммит B03 не менял ноутбуки Курса I"
    assert not problems, "\n".join(problems)
```

### 3. `NUM_EXCLUDED` в INV-5 (числа в новых markdown 04 и П2)

```python
NUM_EXCLUDED = {"08"}
```

Проверка необходимости: с пустым множеством тест падает ровно на одном числе — «08» в 04 (номер занятия в ссылке «([занятие 08](URL))» в новой ячейке 80). Все прочие числа (0.3, 0.2, 0.05, 0.003, 0.002, 90, 95, 2.5, 80, 10, 04, 05 и т.п.) уже есть в outputs или отсутствуют в новых markdown. Записи-«мёртвые» убраны; «08» оставлена с обоснованием в комментарии кода.

### 4. Маркер `slow`

```python
"""Общая настройка pytest для tests/: регистрация маркеров."""


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "slow: медленный тест (например, исполнение ячеек ноутбука); не пропускается, а помечен",
    )
```

Предупреждение `PytestUnknownMarkWarning` исчезло. Прежняя строка про отсутствие регистрации в разделе «Непокрытые» выше устарела и исправлена этим пунктом.

### Проверка: тесты ловят дефекты (скрипт `defect_r2.py` в scratchpad, в репозиторий не коммитится)

```python
import sys, json, copy
sys.path.insert(0, "/root/Hypothesis-Testing-Course/tests")
import test_B03 as b3
import test_B04 as b4
from collections import Counter

L01 = "1. Дизайн и анализ экспериментов/01. Статистика в Python. Бутстрап/lecture.ipynb"
orig_git_nb = b3._git_nb

def inject_ece(rev, rel):
    nb = orig_git_nb(rev, rel)
    if rev == "ece0f4b^" or rev == "ece0f4b":
        pass
    return nb

print("== (2) инъекция в ece0f4b-версию 01 (маркдаун ячейка 78: +9 слов)")
def fake_ece(rev, rel):
    nb = orig_git_nb(rev, rel)
    if rev[:7] == "ece0f4b" and not rev.endswith("^") and rel == L01:
        c = nb["cells"][78]
        c["source"] = (c["source"] if isinstance(c["source"], list) else [c["source"]]) + ["\n\nИнъекция: этот абзац добавлен для проверки детектора B03."]
    return nb
b3._git_nb = fake_ece
try:
    b3.test_inv_7_notebooks_only_navigation_changes(); print("новый INV-7: PASS (дефект НЕ пойман)")
except AssertionError as e:
    print("новый INV-7: FAIL (пойман):", str(e).splitlines()[0][:160], "...")
# старая логика: только 045a060^ -> 045a060 (как было в круге 1 тестера)
def old_inv7():
    bad=[]
    for num in b3.ALL_NUMS:
        rel = b3.notebook_path(num).relative_to(b3.ROOT).as_posix()
        old = orig_git_nb(b3.B03_PARENT, rel); new = orig_git_nb(b3.B03_COMMIT, rel)
        for i,(o,n) in enumerate(zip(old["cells"], new["cells"])):
            if n["cell_type"]=="markdown" and b3.cell_text(o)!=b3.cell_text(n) and b3._word_changes(b3.cell_text(o), b3._nav_free(b3.cell_text(n)))>6 and (rel,i) not in b3._allowed_inv7(b3.read_text(b3.ADR4)):
                bad.append((rel,i))
    return bad
print("старая логика (045a060 only) на инъекции в ece0f4b: нарушений =", len(old_inv7()), "(дефект НЕ пойман)")
b3._git_nb = orig_git_nb

print("== (1) счёт ссылок вперёд на d67f29a")
orig_nb_at = b3._nb_at
def fake_d67_remove_marker(num, rev=None):
    nb = orig_nb_at(num, rev)
    if rev and rev.startswith("d67f29a") and num == "02":
        for c in nb["cells"]:
            src = b3.cell_text(c)
            if "позже в курсе" in src and "04" in src and c["cell_type"]=="markdown":
                c["source"] = [src.replace("позже в курсе", "")]
                break
    return nb
b3._nb_at = fake_d67_remove_marker
try:
    b4.test_inv_7_forward_links_30_on_commit_d67f29a(); print("PASS (не пойман)")
except AssertionError as e:
    print("FAIL (пойман, маркер снят у 02→04):", str(e).splitlines()[0][:160])
def fake_d67_extra(num, rev=None):
    nb = orig_nb_at(num, rev)
    if rev and rev.startswith("d67f29a") and num == "04":
        nb["cells"][0]["source"] = [b3.cell_text(nb["cells"][0]) + "\nДоп. ссылка: (см. занятие 09)"]
    return nb
b3._nb_at = fake_d67_extra
try:
    b4.test_inv_7_forward_links_30_on_commit_d67f29a(); print("PASS (не пойман)")
except AssertionError as e:
    print("FAIL (пойман, лишняя ссылка 04→09):", str(e).splitlines()[0][:160])
b3._nb_at = orig_nb_at
```

Вывод:

```
== (2) инъекция в ece0f4b-версию 01 (маркдаун ячейка 78: +9 слов)

новый INV-7: FAIL (пойман): ece0f4b 1. Дизайн и анализ экспериментов/01. Статистика в Python. Бутстрап/lecture.ipynb cell 78: 8 слов изменено (>6), не в INV7-ALLOW ...
старая логика (045a060 only) на инъекции в ece0f4b: нарушений = 0 (дефект НЕ пойман)
== (1) счёт ссылок вперёд на d67f29a

d67f29a: ссылок вперёд 30; ece0f4b: 25
FAIL (пойман, маркер снят у 02→04): X=02 Y=04 cell=23: нет маркера; контекст: «ать при нехватке мощности — ([занятие 04](https://github.com/Alberelloo/Hypothesis-Testing-C

d67f29a: ссылок вперёд 31; ece0f4b: 25
FAIL (пойман, лишняя ссылка 04→09): на d67f29a ссылок вперёд 31 != 30
```

Итог: инъекция в ece0f4b-версию 01 (+8 слов в markdown-ячейке 78) ловится новой логикой INV-7 и не ловится старой (`045a060` only) — именно пропуск, на который указал ревьюер. Маркер, снятый у 02→04, и лишняя ссылка 04→09 ловятся тестом на 30.

### Прогон на HEAD (`2ecfb8b`)

Целевые тесты:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 3 items

tests/test_B03.py::test_inv_7_notebooks_only_navigation_changes 
коммиты B03: ['045a060', 'ece0f4b', '971bd97']; пары (коммит, ноутбук): [('045a060', '1. Дизайн и анализ экспериментов/01. Статистика в Python. Бутстрап/lecture.ipynb'), ('045a060', '1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb'), ('045a060', '1. Дизайн и анализ экспериментов/03. Метрики и доверие к тесту/lecture.ipynb'), ('045a060', '1. Дизайн и анализ экспериментов/05. Методы ускорения AB тестов/lecture.ipynb'), ('045a060', '1. Дизайн и анализ экспериментов/06. Подбор уровня значимости и размера выборки теста/lecture.ipynb'), ('045a060', '1. Дизайн и анализ экспериментов/07. Опасность малой мощности. Ошибки S и M типов/lecture.ipynb'), ('045a060', '1. Дизайн и анализ экспериментов/12. Кластерные AB тесты/lecture.ipynb'), ('045a060', '1. Дизайн и анализ экспериментов/П1. ЦПТ. Дельта метод. Построение оценок и доверительных интервалов/practice.ipynb'), ('ece0f4b', '1. Дизайн и анализ экспериментов/01. Статистика в Python. Бутстрап/lecture.ipynb')]
PASSED
tests/test_B04.py::test_inv_7_forward_links_30_on_commit_d67f29a 
d67f29a: ссылок вперёд 30; ece0f4b: 25
новые пары относительно ece0f4b: [('02', '04'), ('04', '05'), ('04', '08'), ('04', 'П2'), ('04', 'П4')]
PASSED
tests/test_B04.py::test_inv_5_numbers_in_new_markdown_appear_in_outputs PASSED

============================== 3 passed in 2.93s ===============================
```
Весь `tests/test_B04.py`:
```
18 passed in 12.36s (`pytest tests/test_B04.py -v -s`, HEAD `2ecfb8b`)
```
Весь каталог `pytest tests/ -q`:
```
600 passed, 2 skipped in 44.75s
```

