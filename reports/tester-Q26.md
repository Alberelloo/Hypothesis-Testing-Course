# Тест-отчёт Q26

## Сводка
- Инвариантов в спеке: 4 (INV-1…INV-4)
- Покрыто тестами: 4 (INV-3 — два теста; всего 6 тестов в файле)
- Прошло / упало на REV (`e68eab3`): 6 / 0
- Детектор на BASE (`eabeef5`, env `Q26_REV=eabeef5…`): 4 падают, 2 проходят (ожидаемо, см. ниже)
- Вердикт тестера: ALL_PASS

Файл: `tests/test_Q26.py`. Тесты читают ноутбук через `git show` (BASE = `e68eab3^`, REV = последний «Q26:» с `*.ipynb` = `e68eab3`).

Изменения тестера относительно кодера: добавлен `test_inv3_raw_file_one_line_diff` (сырой файл 07 отличается от BASE ровно одной строкой, и в ней ровно старый фрагмент → новый). Это прямая проверка «git diff --stat — одна строка» из спеки и побайтного равенства `b10d2-07-tau` (INV-2): если диф не задевает строк ячейки `b10d2-07-tau`, её байты не менялись. Остальные тесты кодера не менялись.

## По инвариантам

### INV-1: в `3b9de2059c82` нет «завышен отбором», есть new-фрагмент, `сужает`/`расширяет` с условиями, ячейка раньше `b10d2-07-tau`
- Тесты: `tests/test_Q26.py::test_inv1_content` (REV), `tests/test_Q26.py::test_inv1_detector_base` (детектор: предикат на BASE должен быть ложным)
- Статус: PASS (оба)
- Код теста (ключевое):
```python
def _inv1(nb):
    t = _src(_cell(nb, CELL))
    if "завышен отбором" in t or NEW not in t:
        return False
    s = t.index("сужает"); r = t.index("расширяет")
    ok = t.rfind("одного знака", 0, s) != -1 and t.rfind("двусторонний отбор", 0, r) != -1
    ok = ok and "." not in t[t.index("одного знака"):s].replace("т.е.", "")
    ids = [_id(c) for c in nb["cells"]]
    return ok and ids.index(CELL) < ids.index(TAU)

def test_inv1_content():           assert _inv1(_nb(REV))
def test_inv1_detector_base():     assert not _inv1(_nb(BASE))
```
- Лог (REV):
```
tests/test_Q26.py::test_inv1_content PASSED
tests/test_Q26.py::test_inv1_detector_base PASSED
```
- Лог детектора (`Q26_REV=eabeef5…`, BASE — это состояние до задачи):
```
tests/test_Q26.py::test_inv1_content FAILED
E       AssertionError: assert False
E        +  where False = _inv1({...})
tests/test_Q26.py::test_inv1_detector_base PASSED
```
  Пояснение: при `Q26_REV=BASE` `test_inv1_content` падает (предикат ложен на старом тексте), что и требуется от детектора. Тест `test_inv1_detector_base` на BASE проходит — он проверяет обратное утверждение «предикат на BASE ложен», это и есть вторая половина детектора.

### INV-2: `b10d2-07-tau` побайтно как BASE, содержит `завышенным`/`заниженным`, нет одностороннего «он/разброс завышен/занижен отбором»
- Тесты: `tests/test_Q26.py::test_inv2_consistency`; побайтность тау-ячейки дополнительно покрыта `test_inv3_raw_file_one_line_diff` (диф не задевает её строки)
- Статус: PASS
- Код теста (ключевое):
```python
def test_inv2_consistency():
    nb, base = _nb(REV), _nb(BASE)
    assert _cell(nb, TAU) == _cell(base, TAU)
    tau = _src(_cell(nb, TAU))
    assert "завышенным" in tau and "заниженным" in tau
    joined = _src(_cell(nb, CELL)) + "\n" + tau
    assert not re.search(r"(разброс|s\^2|он)\s+(завышен|занижен)\s+отбором", joined)
```
- Лог (REV):
```
tests/test_Q26.py::test_inv2_consistency PASSED
```
- Лог детектора (BASE):
```
tests/test_Q26.py::test_inv2_consistency FAILED
E       AssertionError: assert not <re.Match object; span=(588, 606), match='он завышен отбором'>
```
  Пояснение: на BASE регэксп находит «он завышен отбором» в ячейке `3b9de2059c82` — детектор краснеет, как и должен.

### INV-3: source `3b9de2059c82` == BASE с единственной заменой; прочие ячейки 07 равны BASE; множество чисел в ячейке не меняется
- Тесты: `tests/test_Q26.py::test_inv3_only_replacement`, `tests/test_Q26.py::test_inv3_raw_file_one_line_diff` (добавлен тестером)
- Статус: PASS (оба)
- Код теста (ключевое):
```python
def test_inv3_only_replacement():
    nb, base = _nb(REV), _nb(BASE)
    assert _src(_cell(nb, CELL)) == _src(_cell(base, CELL)).replace(OLD, NEW)
    assert _src(_cell(base, CELL)).count(OLD) == 1
    assert len(nb["cells"]) == len(base["cells"])
    for a, b in zip(nb["cells"], base["cells"]):
        if _id(a) != CELL:
            assert a == b
    assert {k: v for k, v in nb.items() if k != "cells"} == {k: v for k, v in base.items() if k != "cells"}
    num = lambda c: re.findall(r"\d+(?:[.,]\d+)?", _src(c))
    assert num(_cell(nb, CELL)) == num(_cell(base, CELL))

def test_inv3_raw_file_one_line_diff():
    base, rev = raw(BASE), raw(REV)          # splitlines сырого файла через git show
    assert len(base) == len(rev)
    diff = [i for i, (a, b) in enumerate(zip(base, rev)) if a != b]
    assert len(diff) == 1, diff
    assert OLD in base[diff[0]] and NEW in rev[diff[0]]
    assert base[diff[0]].replace(OLD, NEW) == rev[diff[0]]
```
- Лог (REV):
```
tests/test_Q26.py::test_inv3_only_replacement PASSED
tests/test_Q26.py::test_inv3_raw_file_one_line_diff PASSED
```
- Лог детектора (BASE):
```
tests/test_Q26.py::test_inv3_only_replacement FAILED
E       AssertionError: assert 'Среди победи...вают prior.\n' == 'Среди победи...вают prior.\n'
E         - тесты, он ещё и смещён отбором, причём не обязательно вверх: ...
E         + тесты, он завышен отбором.
tests/test_Q26.py::test_inv3_raw_file_one_line_diff FAILED
E       AssertionError: []
E       assert 0 == 1
```
  Пояснение: на BASE `diff` пуст, потому что BASE сравнивается сам с собой — детектор краснеет.

### INV-4: файлы коммитов «Q26:» ⊆ белый список; из `*.ipynb` изменён только 07
- Тест: `tests/test_Q26.py::test_inv4_files`
- Статус: PASS
- Код теста (ключевое):
```python
def test_inv4_files():
    for c in COMMITS:
        fs = _files(c)
        bad = {f for f in fs if f not in ALLOWED and not re.fullmatch(r"reports/[a-z]+-Q26\.md", f)}
        assert not bad, bad
        assert {f for f in fs if f.endswith(".ipynb")} <= {NB07}
```
- Лог (REV):
```
tests/test_Q26.py::test_inv4_files PASSED
```
- Замечание: этот тест структурный по истории коммитов, а не по содержимому; на BASE он проходит (коммитов «Q26:» нет в BASE-дереве по определению). Детектором для него служит не BASE-прогон, а сам состав коммитов `e68eab3` (`lecture.ipynb`, `reports/coder-Q26.md`, `tests/README.md`, `tests/test_Q26.py`) — все в белом списке. Коммит тестера (`tests/test_Q26.py`, `specs/Q26.md`, `reports/tester-Q26.md`) тоже в белом списке.

## Проверка смежных тестов (лекция 07, grep «07. Опасность» по `tests/`)
Файлы: `tests/test_Q03.py`, `tests/test_B10d2.py`, `tests/test_B01.py`, `tests/test_Q26.py`. Запуск:
`.venv-tests/bin/pytest tests/test_Q03.py tests/test_B10d2.py tests/test_B01.py tests/test_Q26.py -q -m "not slow"` → `536 passed, 2 skipped, 1 warning in 73.48s`.
Предупреждение (`test_Q03.py:619`, «консерватив» вне PPoS) — не связано с Q26, существовало до задачи.

## Непокрытые инварианты
- Все четыре инварианта покрыты. Ограничения, которые тест не закрывает:
  - Аналитическая часть «сужает/расширяет» (раздел «Математическая корректность» спеки) машинно не проверяется; тест проверяет только текст. Математика — в спеке (усечение нормального; двусторонний отбор при μ≈0), проверка — ревьюером по stats-review.
  - `python site/build_site.py` и полный `pytest -m "not slow"` тестером не запускались (задача ставила только Q26-тесты и смежные не-slow). Это остаётся в Definition of Done задачи.

## Полный лог прогона
Прогон на REV (`.venv-tests/bin/pytest tests/test_Q26.py -v`):
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
cachedir: .pytest_cache
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 6 items

tests/test_Q26.py::test_inv1_content PASSED                              [ 16%]
tests/test_Q26.py::test_inv1_detector_base PASSED                        [ 33%]
tests/test_Q26.py::test_inv2_consistency PASSED                          [ 50%]
tests/test_Q26.py::test_inv3_only_replacement PASSED                     [ 66%]
tests/test_Q26.py::test_inv4_files PASSED                                [ 83%]
tests/test_Q26.py::test_inv3_raw_file_one_line_diff PASSED               [100%]

============================== 6 passed in 0.13s ===============================
```

Детектор (`Q26_REV=eabeef534ad139b0615180022d2a8a52b162d849`, то есть состояние до Q26):
```
tests/test_Q26.py::test_inv1_content FAILED
tests/test_Q26.py::test_inv1_detector_base PASSED
tests/test_Q26.py::test_inv2_consistency FAILED
tests/test_Q26.py::test_inv3_only_replacement FAILED
tests/test_Q26.py::test_inv4_files PASSED
tests/test_Q26.py::test_inv3_raw_file_one_line_diff FAILED
========================= 4 failed, 2 passed in 0.17s =========================
```

Смежные не-slow тесты (`tests/test_Q03.py tests/test_B10d2.py tests/test_B01.py tests/test_Q26.py -q -m "not slow"`):
```
536 passed, 2 skipped, 1 warning in 73.48s (0:01:13)
```
