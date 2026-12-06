# Тест-отчёт V5

## Сводка

- Инвариантов в спеке: 5 (INV-1…INV-5)
- Покрыто тестами: 5 из 5 (с оговоркой по INV-5: полный быстрый набор не запускался по указанию формана)
- Прошло / упало: 38 / 1 (всего 39 тестов в `tests/test_V5.py`)
- Вердикт тестера: SOME_FAIL

Причина SOME_FAIL: `test_inv_2_exceptions_are_marked_before_v5_as_spec_claims`. Спека называет 06_06 (`Gc_niXtqCy2M`, логарифмическая ось X — размер выборки n) и 07_03 (`17614bc78f00`, логарифмическая ось Y) «помеченными до V5». На BASE (`7927622`) рядом с этими графиками нет слова «логарифмическ» (проверено по ячейкам ±2). На REV эти два графика не размечены: 06_06 — ни одной пометки по лог-оси n, 07_03 — ни одной. Общий `test_inv_2_every_log_figure_marked_on_rev` зелёный только потому, что эти два графика стоят в списке исключений `EXCEPT`. Это не смягчено тестом: фиксирую как FAIL покрытия.

## Диапазоны и ревизии

- BASE = `7927622` (родитель коммита V5 `e288dff`)
- REV = `e288dff` (единственный коммит «V5:», меняющий ноутбуки)
- HEAD на момент тестов: `e288dff`

## По инвариантам

### INV-1 (структурный): ячейки v5-* только после якорей; без них ноутбуки равны BASE; в 17 — только дописывание

- Тесты: `tests/test_V5.py::test_inv_1_non17_cells_equal_base_after_removing_v5`, `tests/test_V5.py::test_inv_1_top_level_metadata_and_nbformat_equal`, `tests/test_V5.py::test_inv_1_v5_cells_follow_their_anchor_and_set_matches_table`, `tests/test_V5.py::test_inv_1_17_only_three_cells_changed_and_only_by_appended_paragraph`
- Статус: test_inv_1_non17_cells_equal_base_after_removing_v5: PASS, test_inv_1_top_level_metadata_and_nbformat_equal: PASS, test_inv_1_v5_cells_follow_their_anchor_and_set_matches_table: PASS, test_inv_1_17_only_three_cells_changed_and_only_by_appended_paragraph: PASS

#### `test_inv_1_non17_cells_equal_base_after_removing_v5`

Код теста:
```python
@pytest.mark.parametrize("prefix", NON17)
def test_inv_1_non17_cells_equal_base_after_removing_v5(prefix):
    """INV-1: без ячеек v5-* список ячеек REV json-равен BASE (ноутбуки кроме 17)."""
    path = _nb_path(prefix)
    base = _nb(BASE, path)
    rev = _nb(REV, path)
    rev_wo = [c for c in rev["cells"] if not _is_v5(c)]
    assert len(rev_wo) == len(base["cells"]), f"[{prefix}] ячеек без v5: {len(rev_wo)}, BASE: {len(base['cells'])}"
    k = _first_diff(rev_wo, base["cells"])
    assert k == len(base["cells"]) or rev_wo[k] == base["cells"][k], f"[{prefix}] первая разница в ячейке {k}"
```
Лог:
```
tests/test_V5.py::test_inv_1_non17_cells_equal_base_after_removing_v5[01.] PASSED [  2%]
tests/test_V5.py::test_inv_1_non17_cells_equal_base_after_removing_v5[02.] PASSED [  5%]
tests/test_V5.py::test_inv_1_non17_cells_equal_base_after_removing_v5[05.] PASSED [  7%]
tests/test_V5.py::test_inv_1_non17_cells_equal_base_after_removing_v5[06.] PASSED [ 10%]
tests/test_V5.py::test_inv_1_non17_cells_equal_base_after_removing_v5[07.] PASSED [ 12%]
tests/test_V5.py::test_inv_1_non17_cells_equal_base_after_removing_v5[09.] PASSED [ 15%]
tests/test_V5.py::test_inv_1_non17_cells_equal_base_after_removing_v5[12.] PASSED [ 17%]
tests/test_V5.py::test_inv_1_non17_cells_equal_base_after_removing_v5[13.] PASSED [ 20%]
tests/test_V5.py::test_inv_1_non17_cells_equal_base_after_removing_v5[15.] PASSED [ 23%]
```


#### `test_inv_1_top_level_metadata_and_nbformat_equal`

Код теста:
```python
@pytest.mark.parametrize("prefix", PREFIXES)
def test_inv_1_top_level_metadata_and_nbformat_equal(prefix):
    """INV-1: метаданные ноутбука и nbformat равны BASE (все 10 ноутбуков)."""
    path = _nb_path(prefix)
    top_b = {k: v for k, v in _nb(BASE, path).items() if k != "cells"}
    top_r = {k: v for k, v in _nb(REV, path).items() if k != "cells"}
    assert top_b == top_r, f"[{prefix}] верхний уровень ноутбука изменён"
```
Лог:
```
tests/test_V5.py::test_inv_1_top_level_metadata_and_nbformat_equal[01.] PASSED [ 25%]
tests/test_V5.py::test_inv_1_top_level_metadata_and_nbformat_equal[02.] PASSED [ 28%]
tests/test_V5.py::test_inv_1_top_level_metadata_and_nbformat_equal[05.] PASSED [ 30%]
tests/test_V5.py::test_inv_1_top_level_metadata_and_nbformat_equal[06.] PASSED [ 33%]
tests/test_V5.py::test_inv_1_top_level_metadata_and_nbformat_equal[07.] PASSED [ 35%]
tests/test_V5.py::test_inv_1_top_level_metadata_and_nbformat_equal[09.] PASSED [ 38%]
tests/test_V5.py::test_inv_1_top_level_metadata_and_nbformat_equal[12.] PASSED [ 41%]
tests/test_V5.py::test_inv_1_top_level_metadata_and_nbformat_equal[13.] PASSED [ 43%]
tests/test_V5.py::test_inv_1_top_level_metadata_and_nbformat_equal[15.] PASSED [ 46%]
tests/test_V5.py::test_inv_1_top_level_metadata_and_nbformat_equal[17.] PASSED [ 48%]
```


#### `test_inv_1_v5_cells_follow_their_anchor_and_set_matches_table`

Код теста:
```python
def test_inv_1_v5_cells_follow_their_anchor_and_set_matches_table():
    """INV-1: набор v5-* — ровно 14 id из таблицы, каждый один раз; индекс v5-* = индекс якоря + 1."""
    found = {}
    for prefix in NON17:
        cells = _cells(REV, prefix)
        for i, c in enumerate(cells):
            if _is_v5(c):
                assert _cid(c) not in found, f"[{REV[:7]}] повтор {_cid(c)}"
                found[_cid(c)] = (prefix, i)
                assert i >= 1, f"{_cid(c)} стоит первой ячейкой"
                assert c["cell_type"] == "markdown", f"{_cid(c)} не markdown"
                anchor_prefix, pred = ANCHORS[_cid(c)]
                assert anchor_prefix == prefix, f"{_cid(c)} в ноутбуке {prefix}, якорь в {anchor_prefix}"
                assert pred(cells[i - 1]), f"{_cid(c)}: ячейка {i - 1} не якорь (тип {cells[i - 1]['cell_type']})"
    assert set(found) == set(ANCHORS) == set(V5_TEXTS), f"набор v5-*: лишние {set(found) - set(ANCHORS)}, нет {set(ANCHORS) - set(found)}"
    assert len(found) == 14
```
Лог:
```
tests/test_V5.py::test_inv_1_v5_cells_follow_their_anchor_and_set_matches_table PASSED [ 51%]
```


#### `test_inv_1_17_only_three_cells_changed_and_only_by_appended_paragraph`

Код теста:
```python
def test_inv_1_17_only_three_cells_changed_and_only_by_appended_paragraph():
    """INV-1: в 17 число и порядок ячеек равны BASE; отличаются ровно cell-043/054/057;
    у каждой BASE-source — префикс REV-source, добавлен абзац через пустую строку; метаданные ячеек равны."""
    b = _cells(BASE, "17.")
    r = _cells(REV, "17.")
    assert len(b) == len(r), f"ячеек в 17: REV {len(r)}, BASE {len(b)}"
    changed = []
    for i, (x, y) in enumerate(zip(b, r)):
        if x == y:
            continue
        changed.append(_cid(x))
        assert _cid(x) == _cid(y), f"id ячейки {i}"
        assert x["cell_type"] == y["cell_type"] == "markdown", f"тип ячейки {i}"
        xs, ys = _src(x), _src(y)
        assert ys.startswith(xs), f"source {_cid(x)} не начинается с BASE-source"
        assert ys[len(xs):].startswith("\n\n"), f"{_cid(x)}: абзац не отделён пустой строкой"
        assert {k: v for k, v in x.items() if k != "source"} == {k: v for k, v in y.items() if k != "source"}, \
            f"{_cid(x)}: метаданные ячейки изменены"
    assert sorted(changed) == sorted(V5_APPEND), f"изменённые ячейки 17: {sorted(changed)}"
    assert not any(_is_v5(c) for c in r), "в 17 не должно быть ячеек v5-*"
```
Лог:
```
tests/test_V5.py::test_inv_1_17_only_three_cells_changed_and_only_by_appended_paragraph PASSED [ 53%]
```


### INV-2 (контентный, весь корпус): каждый лог-график размечен текстом

- Тесты: `tests/test_V5.py::test_inv_2_every_log_figure_marked_on_rev`, `tests/test_V5.py::test_inv_2_detector_base_lists_01_07`, `tests/test_V5.py::test_inv_2_exceptions_are_marked_before_v5_as_spec_claims`
- Статус: test_inv_2_every_log_figure_marked_on_rev: PASS, test_inv_2_detector_base_lists_01_07: PASS, test_inv_2_exceptions_are_marked_before_v5_as_spec_claims: FAIL

#### `test_inv_2_every_log_figure_marked_on_rev`

Код теста:
```python
def test_inv_2_every_log_figure_marked_on_rev():
    """INV-2: на REV у каждого лог-графика корпуса (10 ноутбуков) есть пометка «логарифмическ» рядом
    или он в списке исключений EXCEPT."""
    assert _log_violations(REV) == []
```
Лог:
```
tests/test_V5.py::test_inv_2_every_log_figure_marked_on_rev PASSED       [ 56%]
```


#### `test_inv_2_detector_base_lists_01_07`

Код теста:
```python
def test_inv_2_detector_base_lists_01_07():
    """INV-2 детектор: на BASE список нарушений непуст и содержит 01_07 (axes[1].set_yscale('log'))."""
    v = _log_violations(BASE)
    assert v, "на BASE нарушений нет — детектор не работает"
    assert any(p == "01." and "axes[1].set_yscale('log')" in s for p, _, _, s in v), v
```
Лог:
```
tests/test_V5.py::test_inv_2_detector_base_lists_01_07 PASSED            [ 58%]
```


#### `test_inv_2_exceptions_are_marked_before_v5_as_spec_claims`

Код теста:
```python
def test_inv_2_exceptions_are_marked_before_v5_as_spec_claims():
    """INV-2 (обоснование исключений): спека называет 06_06 (Gc_niXtqCy2M) и 07_03 (17614bc78f00)
    «помеченными до V5». Проверка: на BASE рядом (в пределах двух ячеек) есть «логарифмическ»."""
    for prefix, cid in sorted(EXCEPT):
        cells = _cells(BASE, prefix)
        i = next(k for k, c in enumerate(cells) if _cid(c) == cid)
        assert _near_log(cells, i), f"[{BASE[:7]}] {prefix}{cid}: на BASE рядом с графиком нет «логарифмическ»"
```
Лог:
```
tests/test_V5.py::test_inv_2_exceptions_are_marked_before_v5_as_spec_claims FAILED [ 61%]
__________ test_inv_2_exceptions_are_marked_before_v5_as_spec_claims ___________

    def test_inv_2_exceptions_are_marked_before_v5_as_spec_claims():
        """INV-2 (обоснование исключений): спека называет 06_06 (Gc_niXtqCy2M) и 07_03 (17614bc78f00)
        «помеченными до V5». Проверка: на BASE рядом (в пределах двух ячеек) есть «логарифмическ»."""
        for prefix, cid in sorted(EXCEPT):
            cells = _cells(BASE, prefix)
            i = next(k for k, c in enumerate(cells) if _cid(c) == cid)
>           assert _near_log(cells, i), f"[{BASE[:7]}] {prefix}{cid}: на BASE рядом с графиком нет «логарифмическ»"
E           AssertionError: [7927622] 06.Gc_niXtqCy2M: на BASE рядом с графиком нет «логарифмическ»
E           assert False
E            +  where False = _near_log([{'cell_type': 'markdown', 'metadata': {'id': '0'}, 'source': ['# 06. Подбор уровня значимости и размера выборки теста\n', '\n', '**План занятия**\n', '\n', '**Часть 1. MDE и длительность на своих данных (≈40 мин)**\n', '\n', ...], 'id': '0'}, {'cell_type': 'markdown', 'metadata': {'id': 'setup'}, 'source': ['### Библиотеки и общие параметры'], 'id': 'setup'}, {'cell_type': 'code', 'metadata': {'id': 'imports'}, 'source': ['from dataclasses import dataclass\n', '\n', 'import matplotlib.pyplot as plt\n', 'import numpy as np\n', 'import pandas as pd\n', 'import seaborn as sns\n', ...], 'id': 'imports', ...}, {'cell_type': 'markdown', 'metadata': {'id': 'b11-intro'}, 'source': ['## Часть 1. MDE и длительность на своих данных (≈40 мин)\n', '\n', '**Результат части:** после неё вы посчитаете длительность теста в полных неделях для своей метрики по историческому логу — для конверсии, выручки на пользователя и среднего чека, с CUPED и без.\n', '\n', 'Часть 2 ниже подбирает $\\alpha$ и $n$ под деньги и считает поток пользователей известным. Часть 1 решает более частую рабочую задачу: метрика и MDE заданы, сколько **полных недель** держать тест на нашем трафике. Ответ «визитов в день × дн...Timestamp('2026-01-05')  # понедельник\n", ...], 'id': 'b11-gen', ...}, {'cell_type': 'markdown', 'metadata': {'id': 'b11-weekly-md'}, 'source': ['### Почему только полные недели\n', '\n', '**Ловушка:** тест запускают в среду и останавливают, «когда набралось», например через 10 дней. **Что происходит:** состав пользователей и сама метрика зависят от дня недели — в выходные приходит больше людей и других людей. Окно из целых недель содержит каждый день недели одинаково часто; неполная неделя перевешивает часть дней и смещает базу метрики и $\\sigma$, а с ними и MDE. **Как заметить:** посмотреть на недельную сезонность своего трафика. **Правило:** длительность — целое число недель, и в плане, и в исторических окнах, по которым считаются $\\sigma$ и $U(T)$.\n', '\n', 'Ниже слева — визиты по дням истории: недельная волна видна сразу, самый загруженный день в среднем выше самого слабого в 1.45 раза (строка `B11-WEEKDAY`). Справа — достижимый относительный MDE выручки на пользователя для окна из $T$ полных недель без CUPED и с ним; пунктир — цель 5%. Каждая следующая неделя снижает MDE меньше предыдущей; одна из причин — в следующем разделе.\n', '\n', ...], 'id': 'b11-weekly-md'}, ...], 54)

tests/test_V5.py:253: AssertionError
```


### INV-3 (контентный): тексты пометок равны таблице спеки

- Тесты: `tests/test_V5.py::test_inv_3_v5_texts_equal_table_with_declared_substitutions`, `tests/test_V5.py::test_inv_3_appended_paragraphs_in_17_equal_table`, `tests/test_V5.py::test_inv_3_06_alpha_grid_declared_words`, `tests/test_V5.py::test_inv_3_06_substitution_recorded_as_deviation`, `tests/test_V5.py::test_inv_3_cell_054_has_artefakt_phrase`, `tests/test_V5.py::test_inv_3_no_lower_bound_phrase_in_changed_17_cells`
- Статус: test_inv_3_v5_texts_equal_table_with_declared_substitutions: PASS, test_inv_3_appended_paragraphs_in_17_equal_table: PASS, test_inv_3_06_alpha_grid_declared_words: PASS, test_inv_3_06_substitution_recorded_as_deviation: PASS, test_inv_3_cell_054_has_artefakt_phrase: PASS, test_inv_3_no_lower_bound_phrase_in_changed_17_cells: PASS

#### `test_inv_3_v5_texts_equal_table_with_declared_substitutions`

Код теста:
```python
def test_inv_3_v5_texts_equal_table_with_declared_substitutions():
    """INV-3: нормализованный текст каждой пометки (14) равен таблице с разрешёнными заменами 06_06."""
    for cid, (prefix, text) in V5_TEXTS.items():
        cells = _cells(REV, prefix)
        c = next(x for x in cells if _cid(x) == cid)
        assert _norm(_src(c)) in _expected_variants(cid, text), f"{cid}: {_norm(_src(c))!r}"
```
Лог:
```
tests/test_V5.py::test_inv_3_v5_texts_equal_table_with_declared_substitutions PASSED [ 64%]
```


#### `test_inv_3_appended_paragraphs_in_17_equal_table`

Код теста:
```python
def test_inv_3_appended_paragraphs_in_17_equal_table():
    """INV-3: три дописанных абзаца в 17 (cell-043/054/057) равны таблице."""
    b = {_cid(c): c for c in _cells(BASE, "17.")}
    r = {_cid(c): c for c in _cells(REV, "17.")}
    for cid, text in V5_APPEND.items():
        para = _src(r[cid])[len(_src(b[cid])) + 2:]
        assert _norm(para) == _norm(text), f"{cid}: {_norm(para)!r}"
```
Лог:
```
tests/test_V5.py::test_inv_3_appended_paragraphs_in_17_equal_table PASSED [ 66%]
```


#### `test_inv_3_06_alpha_grid_declared_words`

Код теста:
```python
def test_inv_3_06_alpha_grid_declared_words():
    """INV-3: в v5-06-alpha-grid есть «неравномерн» и «насыщенност»."""
    c = next(x for x in _cells(REV, "06.") if _cid(x) == "v5-06-alpha-grid")
    assert "неравномерн" in _src(c) and "насыщенност" in _src(c)
```
Лог:
```
tests/test_V5.py::test_inv_3_06_alpha_grid_declared_words PASSED         [ 69%]
```


#### `test_inv_3_06_substitution_recorded_as_deviation`

Код теста:
```python
def test_inv_3_06_substitution_recorded_as_deviation():
    """INV-3 (факт для отчёта): какие замены применены в 06_06. Спека разрешает только «столбцы»→«строки»;
    кодер дополнительно заменил «одинаковой ширины»→«одинаковой высоты». Тест фиксирует фактический текст."""
    c = next(x for x in _cells(REV, "06.") if _cid(x) == "v5-06-alpha-grid")
    txt = _norm(_src(c))
    assert "нарисованы одинаковой высоты" in txt and "столбцы" not in txt and "строки" in txt
```
Лог:
```
tests/test_V5.py::test_inv_3_06_substitution_recorded_as_deviation PASSED [ 71%]
```


#### `test_inv_3_cell_054_has_artefakt_phrase`

Код теста:
```python
def test_inv_3_cell_054_has_artefakt_phrase():
    """INV-3: в cell-054 есть «артефакт оси»."""
    c = next(x for x in _cells(REV, "17.") if _cid(x) == "cell-054")
    assert "артефакт оси" in _src(c)
```
Лог:
```
tests/test_V5.py::test_inv_3_cell_054_has_artefakt_phrase PASSED         [ 74%]
```


#### `test_inv_3_no_lower_bound_phrase_in_changed_17_cells`

Код теста:
```python
def test_inv_3_no_lower_bound_phrase_in_changed_17_cells():
    """INV-3: ни одна новая/изменённая ячейка 17 не содержит «нижн… границ»."""
    r = _cells(REV, "17.")
    for c in r:
        if _cid(c) in V5_APPEND:
            assert not re.search(r"нижн\w* границ", _src(c)), _cid(c)
```
Лог:
```
tests/test_V5.py::test_inv_3_no_lower_bound_phrase_in_changed_17_cells PASSED [ 76%]
```


### INV-4 (числа): числа пометок имеют источник

- Тесты: `tests/test_V5.py::test_inv_4_numbers_in_texts_have_sources`, `tests/test_V5.py::test_inv_4_801_1_and_140_1_confirmed_by_cell_050_output`, `tests/test_V5.py::test_inv_4_detector_800_1_is_red`
- Статус: test_inv_4_numbers_in_texts_have_sources: PASS, test_inv_4_801_1_and_140_1_confirmed_by_cell_050_output: PASS, test_inv_4_detector_800_1_is_red: PASS

#### `test_inv_4_numbers_in_texts_have_sources`

Код теста:
```python
def test_inv_4_numbers_in_texts_have_sources():
    """INV-4: каждое число пометок (17 текстов, включая дописывания в 17) — из «Источников чисел»."""
    ctx = _ctx()
    texts = _all_texts()
    bad, total = [], 0
    for cid, text in texts.items():
        for tok in NUM_RE.findall(text):
            total += 1
            if not _token_ok(cid, tok, ctx):
                bad.append((cid, tok))
    assert total >= 20, f"слишком мало чисел в пометках: {total}"  # защита от пустой проверки
    assert not bad, f"числа без источника: {bad}"
```
Лог:
```
tests/test_V5.py::test_inv_4_numbers_in_texts_have_sources PASSED        [ 79%]
```


#### `test_inv_4_801_1_and_140_1_confirmed_by_cell_050_output`

Код теста:
```python
def test_inv_4_801_1_and_140_1_confirmed_by_cell_050_output():
    """INV-4: 801.1 и 140.1 — в text/plain вывода cell-050 (numcheck.confirm)."""
    ctx = _ctx()
    assert numcheck.confirm("801.1", [ctx["mde_cell"]], ("id",))
    assert numcheck.confirm("140.1", [ctx["mde_cell"]], ("id",))
```
Лог:
```
tests/test_V5.py::test_inv_4_801_1_and_140_1_confirmed_by_cell_050_output PASSED [ 82%]
```


#### `test_inv_4_detector_800_1_is_red`

Код теста:
```python
def test_inv_4_detector_800_1_is_red():
    """INV-4 детектор: «801.1» → «800.1» должно быть красным."""
    ctx = _ctx()
    assert not _token_ok("v5-12-mde-above-100", "800.1", ctx)
    mutated = _norm(V5_TEXTS["v5-12-mde-above-100"][1]).replace("801.1", "800.1")
    bad = [t for t in NUM_RE.findall(mutated) if not _token_ok("v5-12-mde-above-100", t, ctx)]
    assert bad == ["800.1"], bad
```
Лог:
```
tests/test_V5.py::test_inv_4_detector_800_1_is_red PASSED                [ 84%]
```


### INV-5 (регрессия): test_B07c, LATER_EDITS, границы коммитов, сборка

- Тесты: `tests/test_V5.py::test_inv_5_test_b07c_green_on_head`, `tests/test_V5.py::test_inv_5_later_edits_map_as_spec`, `tests/test_V5.py::test_inv_5_detector_base_v5_in_later_is_red`, `tests/test_V5.py::test_inv_5_test_b07c_not_weakened`, `tests/test_V5.py::test_inv_5_v5_commits_touch_only_allowed_files`, `tests/test_V5.py::test_inv_5_site_build_exit_zero`
- Статус: test_inv_5_test_b07c_green_on_head: PASS, test_inv_5_later_edits_map_as_spec: PASS, test_inv_5_detector_base_v5_in_later_is_red: PASS, test_inv_5_test_b07c_not_weakened: PASS, test_inv_5_v5_commits_touch_only_allowed_files: PASS, test_inv_5_site_build_exit_zero: PASS

#### `test_inv_5_test_b07c_green_on_head`

Код теста:
```python
def test_inv_5_test_b07c_green_on_head():
    """INV-5: tests/test_B07c.py зелёный на HEAD с LATER_EDITS (только этот файл, не корпус)."""
    proc = subprocess.run([str(ROOT / ".venv-tests" / "bin" / "pytest"), "tests/test_B07c.py", "-q", "-p", "no:cacheprovider"],
                          cwd=ROOT, capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=600)
    assert proc.returncode == 0, proc.stdout[-3000:] + proc.stderr[-1000:]
```
Лог:
```
tests/test_V5.py::test_inv_5_test_b07c_green_on_head PASSED              [ 87%]
```


#### `test_inv_5_later_edits_map_as_spec`

Код теста:
```python
def test_inv_5_later_edits_map_as_spec():
    """INV-5: LATER_EDITS = cell-043/054/057 → V5, cell-056 → B22 (спека V5, «Затронутые старые тесты»)."""
    m = _load_b07c()
    assert m.LATER_EDITS == {"cell-043": "V5", "cell-054": "V5", "cell-056": "B22", "cell-057": "V5"}
```
Лог:
```
tests/test_V5.py::test_inv_5_later_edits_map_as_spec PASSED              [ 89%]
```


#### `test_inv_5_detector_base_v5_in_later_is_red`

Код теста:
```python
def test_inv_5_detector_base_v5_in_later_is_red():
    """INV-5 детектор: если в later_cells подставить BASE-версии cell-043/054/057 (как до V5),
    check_head_prefix должен упасть."""
    m = _load_b07c()
    later = dict(m.later_cells(m.REV))
    base17 = {_cid(c): c for c in _cells(BASE, "17.")}
    for cid in ("cell-043", "cell-054", "cell-057"):
        later[cid] = base17[cid]
    with pytest.raises(AssertionError):
        m.check_head_prefix(m.nb_cells(m.PARENT), m.nb_cells(m.REV), m.REV, later=later)
```
Лог:
```
tests/test_V5.py::test_inv_5_detector_base_v5_in_later_is_red PASSED     [ 92%]
```


#### `test_inv_5_test_b07c_not_weakened`

Код теста:
```python
def test_inv_5_test_b07c_not_weakened():
    """INV-5: изменение tests/test_B07c.py в коммитах V5 — только строка LATER_EDITS."""
    diff = _git("diff", "-U0", BASE, REV, "--", "tests/test_B07c.py").splitlines()
    changed = [ln for ln in diff if (ln.startswith("+") or ln.startswith("-")) and not ln.startswith(("+++", "---"))]
    assert changed, "diff tests/test_B07c.py пуст — проверка бессмысленна"
    assert all("LATER_EDITS" in ln for ln in changed), changed
```
Лог:
```
tests/test_V5.py::test_inv_5_test_b07c_not_weakened PASSED               [ 94%]
```


#### `test_inv_5_v5_commits_touch_only_allowed_files`

Код теста:
```python
def test_inv_5_v5_commits_touch_only_allowed_files():
    """INV-5: коммиты «V5:» меняют только файлы из «Границ» спеки."""
    allowed = {_nb_path(p) for p in PREFIXES}
    allowed |= {"tests/test_B07c.py", "tests/README.md", "tests/test_V5.py", "docs/PROGRESS.md",
                "IMPROVEMENT-BACKLOG.md", "specs/V5.md", "reports/coder-V5.md", "reports/tester-V5.md"}
    touched = set(_git("log", "--format=", "--name-only", "--grep=^V5:", BASE + ".." + REV).splitlines())
    touched.discard("")
    extra = touched - allowed
    assert not extra, f"файлы вне «Границ» V5: {sorted(extra)}"
```
Лог:
```
tests/test_V5.py::test_inv_5_v5_commits_touch_only_allowed_files PASSED  [ 97%]
```


#### `test_inv_5_site_build_exit_zero`

Код теста:
```python
def test_inv_5_site_build_exit_zero(built_site):
    """INV-5: сборка сайта отрабатывает с кодом 0 (фикстура conftest, без записи в ROOT/site_build)."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
```
Лог:
```
tests/test_V5.py::test_inv_5_site_build_exit_zero PASSED                 [100%]
```


## Отступления кодера и расхождения спеки (факты, без оценки)

1. **06_06, замена слов.** Спека разрешает только «столбцы» → «строки». Кодер дополнительно заменил «одинаковой ширины» → «одинаковой высоты» (отчёт кодера, раздел «Сверка осей»). Тест `test_inv_3_06_substitution_recorded_as_deviation` фиксирует фактический текст. Лог-шкала по n в 06_06 — X (`ax.set_xscale('log')` в `Gc_niXtqCy2M`), α — по Y (`axes[0].set_yticks(np.arange(alpha_grid.size), alpha_grid)`); текст о логарифмической оси n в v5-06 отсутствует (см. пункт 4).
2. **09_01, лог-ось только у правой панели.** `axes[1].set_xscale('log')` (правая панель); левая линейная. Текст v5-09 — «Ось X логарифмическая» без уточнения «правого графика» (как в таблице спеки). Тест `test_inv_3_v5_texts_equal_table_with_declared_substitutions` проходит по тексту спеки.
3. **15, две ячейки вместо одной.** `gen024` (15_06, PNG) и `gen031` (вызов `power_demo(0.8)`, PNG 15_08) — разные code-ячейки, поэтому созданы `v5-15-log-axis-1` и `-2`. Спека: `-2` не создаётся только если обе картинки в одной ячейке — здесь не так, отступления по правилу нет.
4. **06_06, логарифмическая ось n не названа.** В спеке строка 5 описывает только α-сетку. Фактически n по X — логарифмическая (`geomspace`, `set_xscale('log')`). Пометки «логарифмическ» в v5-06 нет. См. FAIL `test_inv_2_exceptions_are_marked_before_v5_as_spec_claims`.
5. **07_03 (`17614bc78f00`), лог-ось Y без пометки на REV.** Не входит в таблицу спеки. Спека называет его исключением «помечен до V5»; на BASE пометки нет (см. выше).
6. **Интерпретация INV-2 (неоднозначность спеки).** Текст «каждая code-ячейка … и у которой есть PNG-вывод, либо …» прочитан как: проверяются ячейки с PNG; ячейки без PNG (функции для вызова: 12 `cell-015`, 12 `cell-042`, 15 `gen030`, 02 `cell-40`) проверяются через «ближайшую code-ячейку с PNG в пределах 4 следующих» либо собственную пометку. Если спека имела в виду иное, INV-2 нужно переписать.
7. **17, дописывания.** В 17 на BASE ни одна md-ячейка не содержит «логарифмическ» (проверено по всем md-ячейкам лекции); `cell-043` и `cell-057` получили абзац «Ось X логарифмическая…», `cell-054` — абзац «Как читать ось X… артефакт оси».

## Затронутые старые тесты (прогоны по файлам, не корпус)

| Файл | В списке спеки V5 | Результат | Примечание |
|---|---|---|---|
| `tests/test_B07c.py` | да | зелёный | через `test_inv_5_test_b07c_green_on_head` (subprocess, HEAD) |
| `tests/test_B06b.py` | да (17) | 47 passed | |
| `tests/test_B05.py` | да (10) | НЕ ЗАВЕРШЁН | `timeout 600` сработал, результата нет |
| `tests/test_B10c.py` | да (13) | 23 passed | стоп-лист |
| `tests/test_Q08.py` | да (06) | 32 passed | |
| `tests/test_Q17.py` | да (02, 06) | НЕ ЗАВЕРШЁН | `timeout 600` сработал, результата нет |
| `tests/test_B07a.py` | нет | 36 passed | дополнительно |
| `tests/test_B10d.py` | нет | 25 passed | дополнительно |
| `tests/test_Q29.py` | нет | 31 passed | дополнительно: карта Q29_SOURCES (лекции 10, 13, 16, 17, П7) |
| `tests/test_B22.py` | нет | НЕ ЗАВЕРШЁН | дополнительно; `timeout 600` сработал (INV-6 — slow) |

Быстрый набор (`pytest tests -q -m 'not slow'`) и полный корпус НЕ запускались по указанию формана. INV-5 «быстрый набор зелёный» не проверен тестером.

## Непокрытые инварианты и пробелы

- **INV-5, быстрый набор.** Не запускался (полный корпус не гоняем по указанию). Нужно для DoD: `.venv-tests/bin/pytest tests -q -m 'not slow'` в отдельном прогоне.
- **INV-2, полнота детектора.** Детектор ловит только 4 паттерна из спеки (`set_xscale('log'`, `set_yscale('log'`, `xscale='log`, `loglog`). Лог-шкалы, заданные иначе (например, `ax.set(xscale='log')` через `set(...)`, `base=`), он не видит. Поиска по другим написаниям тестер не делал.
- **INV-4, число «10» в декадах.** Токен «10» в пометках принят как константа «каждое деление — ×10», без проверки по выводу (спека это разрешает).
- **INV-3, смысл «вертикальных» и «горизонтальных» формулировок.** Проверка текста — дословная. Что пометка верна для картинки (какая ось лог), проверяется только ручным сличением с PNG аудита (`docs/VISUAL-AUDIT.md`), машинно не покрывается.

## Полный код `tests/test_V5.py`

```python
"""Тесты V5 (specs/V5.md): пометки лог-шкал и неравномерных осей текстом. INV-1…INV-5.

Ревизии: BASE — родитель первого коммита «V5:»; REV — последний коммит «V5:», меняющий *.ipynb.
Переопределяются env V5_BASE / V5_REV. Все сравнения — через `git show <rev>:<path>`.
Ноутбуки читаются через json (без nbformat).
"""
import ast
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numcheck  # noqa: E402

COURSE = "1. Дизайн и анализ экспериментов/"
PREFIXES = ["01.", "02.", "05.", "06.", "07.", "09.", "12.", "13.", "15.", "17."]
NON17 = [p for p in PREFIXES if p != "17."]
LOG_PATTERNS = ("set_xscale('log'", "set_yscale('log'", "xscale='log", "loglog")


def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", check=True).stdout


def _v5_commits():
    return _git("log", "--reverse", "--format=%H", "--grep=^V5:").split()


def _commit_touches_ipynb(sha):
    return any(p.endswith(".ipynb") for p in _git("diff-tree", "--no-commit-id", "--name-only", "-r", sha).split())


BASE = os.environ.get("V5_BASE") or _git("rev-parse", f"{_v5_commits()[0]}^").strip()
REV = os.environ.get("V5_REV") or next(s for s in reversed(_v5_commits()) if _commit_touches_ipynb(s))


def _nb_path(prefix):
    names = _git("ls-tree", "-r", "--name-only", REV).splitlines()
    hits = [n for n in names if n.startswith(COURSE + prefix) and n.endswith("/lecture.ipynb")]
    assert len(hits) == 1, f"ноутбук {prefix}: {hits}"
    return hits[0]


def _nb(rev, path):
    return json.loads(_git("show", f"{rev}:{path}"))


def _cells(rev, prefix):
    return _nb(rev, _nb_path(prefix))["cells"]


def _src(c):
    s = c.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def _cid(c):
    return c.get("id") or (c.get("metadata") or {}).get("id")


def _is_v5(c):
    cid = _cid(c)
    return isinstance(cid, str) and cid.startswith("v5-")


def _has_png(c):
    return any("image/png" in (o.get("data") or {}) for o in (c.get("outputs") or []))


def _norm(s):
    return re.sub(r"\s+", " ", s).strip()


# ---------- ожидаемые тексты (specs/V5.md, таблица «Требуемый результат») ----------

V5_TEXTS = {
    "v5-01-se-loglog": ("01.", "Ось X левого графика и обе оси правого — логарифмические: каждое деление — умножение в 10 раз. На такой шкале убывание как $1/\\sqrt{n}$ — прямая с наклоном −1/2 (пунктир), поэтому точки вдоль пунктира и означают такое убывание."),
    "v5-02-peeks-axis": ("02.", "Ось X логарифмическая: отрезок от 1 до 10 взглядов такой же длины, как от 10 до 100. На обычной оси кривая круто росла бы в начале и выполаживалась к концу."),
    "v5-05-trim-axis": ("05.", "Ось X логарифмическая: доли обрезки от 0.1% до 10% отложены так, что каждое деление — умножение в 10 раз; подписаны не все точки."),
    "v5-05-buckets-axis": ("05.", "Ось X (число бакетов) логарифмическая: от 10 до 5000 бакетов, каждое деление — умножение в 10 раз."),
    "v5-06-alpha-grid": ("06.", "**Как читать карту.** Сетка α неравномерна, но столбцы нарисованы одинаковой ширины: соседние столбцы — не равные шаги по α. Цветовая шкала несимметрична относительно нуля: одинаковая насыщенность красного и синего не означает одинаковую величину, значения сверяйте по шкале справа."),
    "v5-07-log-axis": ("07.", "Ось X логарифмическая: каждое деление — умножение в 10 раз."),
    "v5-09-log-axis": ("09.", "Ось X логарифмическая: каждое деление — умножение в 10 раз."),
    "v5-12-mde-loglog": ("12.", "Обе оси логарифмические: каждое деление — умножение в 10 раз."),
    "v5-12-fpr-loglog": ("12.", "Обе оси логарифмические. Поэтому превышение над заявленными 5% у верхних кривых на глаз сжато: точные доли — в таблице под графиком."),
    "v5-12-network-axis": ("12.", "Ось X логарифмическая: каждое деление — умножение в 10 раз."),
    "v5-12-mde-above-100": ("12.", "Ось Y логарифмическая, подписи доходят только до 100%. Значения выше — в таблице под графиком: например, у «Случайно, разница сумм» 801.1% в первой строке и 140.1% в последней."),
    "v5-13-peeks-axis": ("13.", "Ось X логарифмическая: каждое деление — умножение числа взглядов в 10 раз."),
    "v5-15-log-axis-1": ("15.", "Ось X логарифмическая: каждое деление — умножение в 10 раз."),
    "v5-15-log-axis-2": ("15.", "Ось X логарифмическая: каждое деление — умножение в 10 раз."),
}
# дописывания в 17: id ячейки -> (текст абзаца, из таблицы)
V5_APPEND = {
    "cell-043": "Ось X логарифмическая: каждое деление — умножение числа пользователей в 10 раз.",
    "cell-054": "**Как читать ось X.** Доли пар отложены как равноотстоящие категории, хотя шаги между ними разные: от 1 п.п. в начале до 30 п.п. в конце. Поэтому излом линий справа — артефакт оси, а не ускорение; значения читайте по точкам и по таблице под графиком.",
    "cell-057": "Ось X логарифмическая: каждое деление — умножение в 10 раз.",
}
# Разрешённые замены (отчёт кодера coder-V5.md, «Сверка осей и разрешённые замены»):
# для 06_06 — «столбцы»→«строки» (правило строки 5 спеки) и «ширины»→«высоты» (отступление кодера, см. отчёт тестера).
ALPHA_SUBST = [("столбцы", "строки"), ("одинаковой ширины", "одинаковой высоты")]

# Якорь каждой пометки: (ноутбук, предикат на code-ячейке, которая стоит ПЕРЕД пометкой)
ANCHORS = {
    "v5-01-se-loglog": ("01.", lambda c: "axes[1].set_yscale('log')" in _src(c)),
    "v5-02-peeks-axis": ("02.", lambda c: "n_peeks = np.array(" in _src(c)),
    "v5-05-trim-axis": ("05.", lambda c: _cid(c) == "8809b7f37779"),
    "v5-05-buckets-axis": ("05.", lambda c: _cid(c) == "316a0caaa516"),
    "v5-06-alpha-grid": ("06.", lambda c: _cid(c) == "Gc_niXtqCy2M"),
    "v5-07-log-axis": ("07.", lambda c: _cid(c) == "588eb637ee34"),
    "v5-09-log-axis": ("09.", lambda c: _cid(c) == "gen005"),
    "v5-12-mde-loglog": ("12.", lambda c: _cid(c) == "cell-017"),
    "v5-12-fpr-loglog": ("12.", lambda c: _cid(c) == "cell-028"),
    "v5-12-network-axis": ("12.", lambda c: _cid(c) == "cell-044"),
    "v5-12-mde-above-100": ("12.", lambda c: _cid(c) == "cell-050"),
    "v5-13-peeks-axis": ("13.", lambda c: _cid(c) == "gen081"),
    "v5-15-log-axis-1": ("15.", lambda c: _cid(c) == "gen024"),
    "v5-15-log-axis-2": ("15.", lambda c: _cid(c) == "gen031"),
}
# Исключения INV-2: (ноутбук, id ячейки) — графики, которые спека считает «помеченными до V5».
EXCEPT = {("06.", "Gc_niXtqCy2M"), ("07.", "17614bc78f00")}


def _first_diff(a, b):
    for k, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return k
    return min(len(a), len(b))


# ---------- INV-1 (структурный) ----------

@pytest.mark.parametrize("prefix", NON17)
def test_inv_1_non17_cells_equal_base_after_removing_v5(prefix):
    """INV-1: без ячеек v5-* список ячеек REV json-равен BASE (ноутбуки кроме 17)."""
    path = _nb_path(prefix)
    base = _nb(BASE, path)
    rev = _nb(REV, path)
    rev_wo = [c for c in rev["cells"] if not _is_v5(c)]
    assert len(rev_wo) == len(base["cells"]), f"[{prefix}] ячеек без v5: {len(rev_wo)}, BASE: {len(base['cells'])}"
    k = _first_diff(rev_wo, base["cells"])
    assert k == len(base["cells"]) or rev_wo[k] == base["cells"][k], f"[{prefix}] первая разница в ячейке {k}"


@pytest.mark.parametrize("prefix", PREFIXES)
def test_inv_1_top_level_metadata_and_nbformat_equal(prefix):
    """INV-1: метаданные ноутбука и nbformat равны BASE (все 10 ноутбуков)."""
    path = _nb_path(prefix)
    top_b = {k: v for k, v in _nb(BASE, path).items() if k != "cells"}
    top_r = {k: v for k, v in _nb(REV, path).items() if k != "cells"}
    assert top_b == top_r, f"[{prefix}] верхний уровень ноутбука изменён"


def test_inv_1_v5_cells_follow_their_anchor_and_set_matches_table():
    """INV-1: набор v5-* — ровно 14 id из таблицы, каждый один раз; индекс v5-* = индекс якоря + 1."""
    found = {}
    for prefix in NON17:
        cells = _cells(REV, prefix)
        for i, c in enumerate(cells):
            if _is_v5(c):
                assert _cid(c) not in found, f"[{REV[:7]}] повтор {_cid(c)}"
                found[_cid(c)] = (prefix, i)
                assert i >= 1, f"{_cid(c)} стоит первой ячейкой"
                assert c["cell_type"] == "markdown", f"{_cid(c)} не markdown"
                anchor_prefix, pred = ANCHORS[_cid(c)]
                assert anchor_prefix == prefix, f"{_cid(c)} в ноутбуке {prefix}, якорь в {anchor_prefix}"
                assert pred(cells[i - 1]), f"{_cid(c)}: ячейка {i - 1} не якорь (тип {cells[i - 1]['cell_type']})"
    assert set(found) == set(ANCHORS) == set(V5_TEXTS), f"набор v5-*: лишние {set(found) - set(ANCHORS)}, нет {set(ANCHORS) - set(found)}"
    assert len(found) == 14


def test_inv_1_17_only_three_cells_changed_and_only_by_appended_paragraph():
    """INV-1: в 17 число и порядок ячеек равны BASE; отличаются ровно cell-043/054/057;
    у каждой BASE-source — префикс REV-source, добавлен абзац через пустую строку; метаданные ячеек равны."""
    b = _cells(BASE, "17.")
    r = _cells(REV, "17.")
    assert len(b) == len(r), f"ячеек в 17: REV {len(r)}, BASE {len(b)}"
    changed = []
    for i, (x, y) in enumerate(zip(b, r)):
        if x == y:
            continue
        changed.append(_cid(x))
        assert _cid(x) == _cid(y), f"id ячейки {i}"
        assert x["cell_type"] == y["cell_type"] == "markdown", f"тип ячейки {i}"
        xs, ys = _src(x), _src(y)
        assert ys.startswith(xs), f"source {_cid(x)} не начинается с BASE-source"
        assert ys[len(xs):].startswith("\n\n"), f"{_cid(x)}: абзац не отделён пустой строкой"
        assert {k: v for k, v in x.items() if k != "source"} == {k: v for k, v in y.items() if k != "source"}, \
            f"{_cid(x)}: метаданные ячейки изменены"
    assert sorted(changed) == sorted(V5_APPEND), f"изменённые ячейки 17: {sorted(changed)}"
    assert not any(_is_v5(c) for c in r), "в 17 не должно быть ячеек v5-*"


# ---------- INV-2 (контентный, весь корпус) ----------

def _near_log(cells, i):
    return any(cells[j]["cell_type"] == "markdown" and "логарифмическ" in _src(cells[j])
               for j in range(i + 1, min(i + 3, len(cells))))


def _log_violations(rev):
    """Code-ячейки с лог-шкалой по паттернам спеки, у которых нет пометки (см. INV-2 и «Исключения»).

    Ячейка с PNG-выводом: пометка в пределах двух следующих ячеек или исключение.
    Ячейка без PNG (функция для вызова): пометка рядом, либо пометка у ближайшей code-ячейки с PNG в
    пределах четырёх следующих (функция, которую вызывает картинка)."""
    out = []
    for prefix in PREFIXES:
        cells = _cells(rev, prefix)
        for i, c in enumerate(cells):
            if c["cell_type"] != "code":
                continue
            s = _src(c)
            if not any(p in s for p in LOG_PATTERNS):
                continue
            if _has_png(c):
                ok = _near_log(cells, i) or (prefix, _cid(c)) in EXCEPT
            else:
                j = next((k for k in range(i + 1, min(i + 5, len(cells)))
                          if cells[k]["cell_type"] == "code" and _has_png(cells[k])), None)
                ok = _near_log(cells, i) or (j is not None and _near_log(cells, j))
            if not ok:
                out.append((prefix, _cid(c), i, s))
    return out


def test_inv_2_every_log_figure_marked_on_rev():
    """INV-2: на REV у каждого лог-графика корпуса (10 ноутбуков) есть пометка «логарифмическ» рядом
    или он в списке исключений EXCEPT."""
    assert _log_violations(REV) == []


def test_inv_2_detector_base_lists_01_07():
    """INV-2 детектор: на BASE список нарушений непуст и содержит 01_07 (axes[1].set_yscale('log'))."""
    v = _log_violations(BASE)
    assert v, "на BASE нарушений нет — детектор не работает"
    assert any(p == "01." and "axes[1].set_yscale('log')" in s for p, _, _, s in v), v


def test_inv_2_exceptions_are_marked_before_v5_as_spec_claims():
    """INV-2 (обоснование исключений): спека называет 06_06 (Gc_niXtqCy2M) и 07_03 (17614bc78f00)
    «помеченными до V5». Проверка: на BASE рядом (в пределах двух ячеек) есть «логарифмическ»."""
    for prefix, cid in sorted(EXCEPT):
        cells = _cells(BASE, prefix)
        i = next(k for k, c in enumerate(cells) if _cid(c) == cid)
        assert _near_log(cells, i), f"[{BASE[:7]}] {prefix}{cid}: на BASE рядом с графиком нет «логарифмическ»"


# ---------- INV-3 (контентный): тексты пометок ----------

def _expected_variants(cid, text):
    base = _norm(text)
    out = {base}
    if cid == "v5-06-alpha-grid":
        s1 = base.replace(*ALPHA_SUBST[0])
        out.add(s1)
        out.add(s1.replace(*ALPHA_SUBST[1]))
    return out


def test_inv_3_v5_texts_equal_table_with_declared_substitutions():
    """INV-3: нормализованный текст каждой пометки (14) равен таблице с разрешёнными заменами 06_06."""
    for cid, (prefix, text) in V5_TEXTS.items():
        cells = _cells(REV, prefix)
        c = next(x for x in cells if _cid(x) == cid)
        assert _norm(_src(c)) in _expected_variants(cid, text), f"{cid}: {_norm(_src(c))!r}"


def test_inv_3_appended_paragraphs_in_17_equal_table():
    """INV-3: три дописанных абзаца в 17 (cell-043/054/057) равны таблице."""
    b = {_cid(c): c for c in _cells(BASE, "17.")}
    r = {_cid(c): c for c in _cells(REV, "17.")}
    for cid, text in V5_APPEND.items():
        para = _src(r[cid])[len(_src(b[cid])) + 2:]
        assert _norm(para) == _norm(text), f"{cid}: {_norm(para)!r}"


def test_inv_3_06_alpha_grid_declared_words():
    """INV-3: в v5-06-alpha-grid есть «неравномерн» и «насыщенност»."""
    c = next(x for x in _cells(REV, "06.") if _cid(x) == "v5-06-alpha-grid")
    assert "неравномерн" in _src(c) and "насыщенност" in _src(c)


def test_inv_3_06_substitution_recorded_as_deviation():
    """INV-3 (факт для отчёта): какие замены применены в 06_06. Спека разрешает только «столбцы»→«строки»;
    кодер дополнительно заменил «одинаковой ширины»→«одинаковой высоты». Тест фиксирует фактический текст."""
    c = next(x for x in _cells(REV, "06.") if _cid(x) == "v5-06-alpha-grid")
    txt = _norm(_src(c))
    assert "нарисованы одинаковой высоты" in txt and "столбцы" not in txt and "строки" in txt


def test_inv_3_cell_054_has_artefakt_phrase():
    """INV-3: в cell-054 есть «артефакт оси»."""
    c = next(x for x in _cells(REV, "17.") if _cid(x) == "cell-054")
    assert "артефакт оси" in _src(c)


def test_inv_3_no_lower_bound_phrase_in_changed_17_cells():
    """INV-3: ни одна новая/изменённая ячейка 17 не содержит «нижн… границ»."""
    r = _cells(REV, "17.")
    for c in r:
        if _cid(c) in V5_APPEND:
            assert not re.search(r"нижн\w* границ", _src(c)), _cid(c)


# ---------- INV-4 (числа) ----------

NUM_RE = re.compile(r"\d+(?:[.,]\d+)?")


def _ctx():
    """Значения из source и вывода ячеек REV, на которые опираются числа пометок (спека, «Источники чисел»)."""
    cells = {p: _cells(REV, p) for p in PREFIXES}

    def find(prefix, pat):
        hits = [c for c in cells[prefix] if re.search(pat, _src(c))]
        assert len(hits) == 1, f"{prefix} {pat}: {len(hits)} ячеек"
        return hits[0]

    def lit(src, name):
        m = (re.search(name + r"\s*=\s*(?:np\.array\()?(\[[^\]]*\])", src)
             or re.search(r'"' + name + r'":\s*(\[[^\]]*\])', src))
        assert m, f"нет {name}"
        return ast.literal_eval(m.group(1))

    n_peeks_c = find("02.", r"n_peeks = np\.array\(")
    trim_c = next(c for c in cells["05."] if _cid(c) == "8809b7f37779")
    bucket_c = next(c for c in cells["05."] if _cid(c) == "316a0caaa516")
    fpr_c = next(c for c in cells["12."] if _cid(c) == "cell-028")
    mde_c = next(c for c in cells["12."] if _cid(c) == "cell-050")
    rates_c = next(c for c in cells["17."] if _cid(c) == "cell-052")
    return {
        "n_peeks": lit(_src(n_peeks_c), "n_peeks"),
        "tail_shares": lit(_src(trim_c), "tail_shares"),
        "bucket_counts": lit(_src(bucket_c), "bucket_counts"),
        "axhline_alpha": re.search(r"axhline\(0\.05", _src(fpr_c)) is not None,
        "mde_cell": mde_c,
        "rates": lit(_src(rates_c), "rates"),
    }


def _allowed_tokens(cid, ctx):
    """Токены, допустимые в пометке cid, с их происхождением (проверяется здесь)."""
    if cid == "v5-01-se-loglog":
        return {"1", "2", "10"}  # константы формулы 1/√n и наклона −1/2, декада
    if cid == "v5-02-peeks-axis":
        assert {1, 10, 100} <= set(ctx["n_peeks"]), "n_peeks не содержит 1, 10, 100"
        return {"1", "10", "100"}
    if cid == "v5-05-trim-axis":
        ts = ctx["tail_shares"]
        assert 0.001 in ts and 0.1 in ts, "tail_shares не содержит 0.001 и 0.1"
        return {"0.1", "10"}  # 0.001 → 0.1%, 0.1 → 10%; 10 — декада
    if cid == "v5-05-buckets-axis":
        bc = ctx["bucket_counts"]
        assert min(bc) == 10 and max(bc) == 5000, f"bucket_counts: {bc}"
        return {"10", "5000"}
    if cid == "v5-06-alpha-grid":
        return set()
    if cid == "v5-12-fpr-loglog":
        assert ctx["axhline_alpha"], "axhline(0.05 не найден в cell-028"
        return {"5"}
    if cid == "v5-12-mde-above-100":
        return {"100", "801.1", "140.1"}  # 100 — верхняя подпись оси; 801.1/140.1 — проверяются numcheck
    if cid in ("v5-15-log-axis-1", "v5-15-log-axis-2", "v5-13-peeks-axis", "v5-07-log-axis",
               "v5-09-log-axis", "v5-12-mde-loglog", "v5-12-network-axis"):
        return {"10"}
    if cid in ("cell-043", "cell-057"):
        return {"10"}
    if cid == "cell-054":
        r = ctx["rates"]
        assert round((r[1] - r[0]) * 100) == 1 and round((r[-1] - r[-2]) * 100) == 30, f"rates {r}"
        return {"1", "30"}
    raise KeyError(cid)


def _token_ok(cid, tok, ctx):
    if cid == "v5-12-mde-above-100" and tok in ("801.1", "140.1"):
        return numcheck.confirm(tok, [ctx["mde_cell"]], ("id",))
    return tok in _allowed_tokens(cid, ctx)


def _all_texts():
    out = {}
    for cid, (prefix, text) in V5_TEXTS.items():
        out[cid] = _norm(text)
    for cid, text in V5_APPEND.items():
        out[cid] = _norm(text)
    return out


def test_inv_4_numbers_in_texts_have_sources():
    """INV-4: каждое число пометок (17 текстов, включая дописывания в 17) — из «Источников чисел»."""
    ctx = _ctx()
    texts = _all_texts()
    bad, total = [], 0
    for cid, text in texts.items():
        for tok in NUM_RE.findall(text):
            total += 1
            if not _token_ok(cid, tok, ctx):
                bad.append((cid, tok))
    assert total >= 20, f"слишком мало чисел в пометках: {total}"  # защита от пустой проверки
    assert not bad, f"числа без источника: {bad}"


def test_inv_4_801_1_and_140_1_confirmed_by_cell_050_output():
    """INV-4: 801.1 и 140.1 — в text/plain вывода cell-050 (numcheck.confirm)."""
    ctx = _ctx()
    assert numcheck.confirm("801.1", [ctx["mde_cell"]], ("id",))
    assert numcheck.confirm("140.1", [ctx["mde_cell"]], ("id",))


def test_inv_4_detector_800_1_is_red():
    """INV-4 детектор: «801.1» → «800.1» должно быть красным."""
    ctx = _ctx()
    assert not _token_ok("v5-12-mde-above-100", "800.1", ctx)
    mutated = _norm(V5_TEXTS["v5-12-mde-above-100"][1]).replace("801.1", "800.1")
    bad = [t for t in NUM_RE.findall(mutated) if not _token_ok("v5-12-mde-above-100", t, ctx)]
    assert bad == ["800.1"], bad


# ---------- INV-5 (регрессия и границы коммитов) ----------

def _load_b07c():
    spec = importlib.util.spec_from_file_location("test_B07c_mod", ROOT / "tests" / "test_B07c.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_inv_5_test_b07c_green_on_head():
    """INV-5: tests/test_B07c.py зелёный на HEAD с LATER_EDITS (только этот файл, не корпус)."""
    proc = subprocess.run([str(ROOT / ".venv-tests" / "bin" / "pytest"), "tests/test_B07c.py", "-q", "-p", "no:cacheprovider"],
                          cwd=ROOT, capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=600)
    assert proc.returncode == 0, proc.stdout[-3000:] + proc.stderr[-1000:]


def test_inv_5_later_edits_map_as_spec():
    """INV-5: LATER_EDITS = cell-043/054/057 → V5, cell-056 → B22 (спека V5, «Затронутые старые тесты»)."""
    m = _load_b07c()
    assert m.LATER_EDITS == {"cell-043": "V5", "cell-054": "V5", "cell-056": "B22", "cell-057": "V5"}


def test_inv_5_detector_base_v5_in_later_is_red():
    """INV-5 детектор: если в later_cells подставить BASE-версии cell-043/054/057 (как до V5),
    check_head_prefix должен упасть."""
    m = _load_b07c()
    later = dict(m.later_cells(m.REV))
    base17 = {_cid(c): c for c in _cells(BASE, "17.")}
    for cid in ("cell-043", "cell-054", "cell-057"):
        later[cid] = base17[cid]
    with pytest.raises(AssertionError):
        m.check_head_prefix(m.nb_cells(m.PARENT), m.nb_cells(m.REV), m.REV, later=later)


def test_inv_5_test_b07c_not_weakened():
    """INV-5: изменение tests/test_B07c.py в коммитах V5 — только строка LATER_EDITS."""
    diff = _git("diff", "-U0", BASE, REV, "--", "tests/test_B07c.py").splitlines()
    changed = [ln for ln in diff if (ln.startswith("+") or ln.startswith("-")) and not ln.startswith(("+++", "---"))]
    assert changed, "diff tests/test_B07c.py пуст — проверка бессмысленна"
    assert all("LATER_EDITS" in ln for ln in changed), changed


def test_inv_5_v5_commits_touch_only_allowed_files():
    """INV-5: коммиты «V5:» меняют только файлы из «Границ» спеки."""
    allowed = {_nb_path(p) for p in PREFIXES}
    allowed |= {"tests/test_B07c.py", "tests/README.md", "tests/test_V5.py", "docs/PROGRESS.md",
                "IMPROVEMENT-BACKLOG.md", "specs/V5.md", "reports/coder-V5.md", "reports/tester-V5.md"}
    touched = set(_git("log", "--format=", "--name-only", "--grep=^V5:", BASE + ".." + REV).splitlines())
    touched.discard("")
    extra = touched - allowed
    assert not extra, f"файлы вне «Границ» V5: {sorted(extra)}"


def test_inv_5_site_build_exit_zero(built_site):
    """INV-5: сборка сайта отрабатывает с кодом 0 (фикстура conftest, без записи в ROOT/site_build)."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
```

## Полный лог прогона

```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 39 items

tests/test_V5.py::test_inv_1_non17_cells_equal_base_after_removing_v5[01.] PASSED [  2%]
tests/test_V5.py::test_inv_1_non17_cells_equal_base_after_removing_v5[02.] PASSED [  5%]
tests/test_V5.py::test_inv_1_non17_cells_equal_base_after_removing_v5[05.] PASSED [  7%]
tests/test_V5.py::test_inv_1_non17_cells_equal_base_after_removing_v5[06.] PASSED [ 10%]
tests/test_V5.py::test_inv_1_non17_cells_equal_base_after_removing_v5[07.] PASSED [ 12%]
tests/test_V5.py::test_inv_1_non17_cells_equal_base_after_removing_v5[09.] PASSED [ 15%]
tests/test_V5.py::test_inv_1_non17_cells_equal_base_after_removing_v5[12.] PASSED [ 17%]
tests/test_V5.py::test_inv_1_non17_cells_equal_base_after_removing_v5[13.] PASSED [ 20%]
tests/test_V5.py::test_inv_1_non17_cells_equal_base_after_removing_v5[15.] PASSED [ 23%]
tests/test_V5.py::test_inv_1_top_level_metadata_and_nbformat_equal[01.] PASSED [ 25%]
tests/test_V5.py::test_inv_1_top_level_metadata_and_nbformat_equal[02.] PASSED [ 28%]
tests/test_V5.py::test_inv_1_top_level_metadata_and_nbformat_equal[05.] PASSED [ 30%]
tests/test_V5.py::test_inv_1_top_level_metadata_and_nbformat_equal[06.] PASSED [ 33%]
tests/test_V5.py::test_inv_1_top_level_metadata_and_nbformat_equal[07.] PASSED [ 35%]
tests/test_V5.py::test_inv_1_top_level_metadata_and_nbformat_equal[09.] PASSED [ 38%]
tests/test_V5.py::test_inv_1_top_level_metadata_and_nbformat_equal[12.] PASSED [ 41%]
tests/test_V5.py::test_inv_1_top_level_metadata_and_nbformat_equal[13.] PASSED [ 43%]
tests/test_V5.py::test_inv_1_top_level_metadata_and_nbformat_equal[15.] PASSED [ 46%]
tests/test_V5.py::test_inv_1_top_level_metadata_and_nbformat_equal[17.] PASSED [ 48%]
tests/test_V5.py::test_inv_1_v5_cells_follow_their_anchor_and_set_matches_table PASSED [ 51%]
tests/test_V5.py::test_inv_1_17_only_three_cells_changed_and_only_by_appended_paragraph PASSED [ 53%]
tests/test_V5.py::test_inv_2_every_log_figure_marked_on_rev PASSED       [ 56%]
tests/test_V5.py::test_inv_2_detector_base_lists_01_07 PASSED            [ 58%]
tests/test_V5.py::test_inv_2_exceptions_are_marked_before_v5_as_spec_claims FAILED [ 61%]
tests/test_V5.py::test_inv_3_v5_texts_equal_table_with_declared_substitutions PASSED [ 64%]
tests/test_V5.py::test_inv_3_appended_paragraphs_in_17_equal_table PASSED [ 66%]
tests/test_V5.py::test_inv_3_06_alpha_grid_declared_words PASSED         [ 69%]
tests/test_V5.py::test_inv_3_06_substitution_recorded_as_deviation PASSED [ 71%]
tests/test_V5.py::test_inv_3_cell_054_has_artefakt_phrase PASSED         [ 74%]
tests/test_V5.py::test_inv_3_no_lower_bound_phrase_in_changed_17_cells PASSED [ 76%]
tests/test_V5.py::test_inv_4_numbers_in_texts_have_sources PASSED        [ 79%]
tests/test_V5.py::test_inv_4_801_1_and_140_1_confirmed_by_cell_050_output PASSED [ 82%]
tests/test_V5.py::test_inv_4_detector_800_1_is_red PASSED                [ 84%]
tests/test_V5.py::test_inv_5_test_b07c_green_on_head PASSED              [ 87%]
tests/test_V5.py::test_inv_5_later_edits_map_as_spec PASSED              [ 89%]
tests/test_V5.py::test_inv_5_detector_base_v5_in_later_is_red PASSED     [ 92%]
tests/test_V5.py::test_inv_5_test_b07c_not_weakened PASSED               [ 94%]
tests/test_V5.py::test_inv_5_v5_commits_touch_only_allowed_files PASSED  [ 97%]
tests/test_V5.py::test_inv_5_site_build_exit_zero PASSED                 [100%]

=================================== FAILURES ===================================
__________ test_inv_2_exceptions_are_marked_before_v5_as_spec_claims ___________

    def test_inv_2_exceptions_are_marked_before_v5_as_spec_claims():
        """INV-2 (обоснование исключений): спека называет 06_06 (Gc_niXtqCy2M) и 07_03 (17614bc78f00)
        «помеченными до V5». Проверка: на BASE рядом (в пределах двух ячеек) есть «логарифмическ»."""
        for prefix, cid in sorted(EXCEPT):
            cells = _cells(BASE, prefix)
            i = next(k for k, c in enumerate(cells) if _cid(c) == cid)
>           assert _near_log(cells, i), f"[{BASE[:7]}] {prefix}{cid}: на BASE рядом с графиком нет «логарифмическ»"
E           AssertionError: [7927622] 06.Gc_niXtqCy2M: на BASE рядом с графиком нет «логарифмическ»
E           assert False
E            +  where False = _near_log([{'cell_type': 'markdown', 'metadata': {'id': '0'}, 'source': ['# 06. Подбор уровня значимости и размера выборки теста\n', '\n', '**План занятия**\n', '\n', '**Часть 1. MDE и длительность на своих данных (≈40 мин)**\n', '\n', ...], 'id': '0'}, {'cell_type': 'markdown', 'metadata': {'id': 'setup'}, 'source': ['### Библиотеки и общие параметры'], 'id': 'setup'}, {'cell_type': 'code', 'metadata': {'id': 'imports'}, 'source': ['from dataclasses import dataclass\n', '\n', 'import matplotlib.pyplot as plt\n', 'import numpy as np\n', 'import pandas as pd\n', 'import seaborn as sns\n', ...], 'id': 'imports', ...}, {'cell_type': 'markdown', 'metadata': {'id': 'b11-intro'}, 'source': ['## Часть 1. MDE и длительность на своих данных (≈40 мин)\n', '\n', '**Результат части:** после неё вы посчитаете длительность теста в полных неделях для своей метрики по историческому логу — для конверсии, выручки на пользователя и среднего чека, с CUPED и без.\n', '\n', 'Часть 2 ниже подбирает $\\alpha$ и $n$ под деньги и считает поток пользователей известным. Часть 1 решает более частую рабочую задачу: метрика и MDE заданы, сколько **полных недель** держать тест на нашем трафике. Ответ «визитов в день × дн...Timestamp('2026-01-05')  # понедельник\n", ...], 'id': 'b11-gen', ...}, {'cell_type': 'markdown', 'metadata': {'id': 'b11-weekly-md'}, 'source': ['### Почему только полные недели\n', '\n', '**Ловушка:** тест запускают в среду и останавливают, «когда набралось», например через 10 дней. **Что происходит:** состав пользователей и сама метрика зависят от дня недели — в выходные приходит больше людей и других людей. Окно из целых недель содержит каждый день недели одинаково часто; неполная неделя перевешивает часть дней и смещает базу метрики и $\\sigma$, а с ними и MDE. **Как заметить:** посмотреть на недельную сезонность своего трафика. **Правило:** длительность — целое число недель, и в плане, и в исторических окнах, по которым считаются $\\sigma$ и $U(T)$.\n', '\n', 'Ниже слева — визиты по дням истории: недельная волна видна сразу, самый загруженный день в среднем выше самого слабого в 1.45 раза (строка `B11-WEEKDAY`). Справа — достижимый относительный MDE выручки на пользователя для окна из $T$ полных недель без CUPED и с ним; пунктир — цель 5%. Каждая следующая неделя снижает MDE меньше предыдущей; одна из причин — в следующем разделе.\n', '\n', ...], 'id': 'b11-weekly-md'}, ...], 54)

tests/test_V5.py:253: AssertionError
=========================== short test summary info ============================
FAILED tests/test_V5.py::test_inv_2_exceptions_are_marked_before_v5_as_spec_claims
========================= 1 failed, 38 passed in 6.24s =========================
EXIT 1
```

## Круг 2

Основание: «Решение формана 2» в `specs/V5.md` (коммит `c0948d7`); кодер — `b492c39`. Тесты перепрошиты по спеке.

**Что изменено в тестах:**
- `SCAN` = 10 ноутбуков + 11 (исключение `base=2`). `EXCEPT` = `{("11.", "gen028")}` — 06_06 и 07_03 из исключений удалены.
- INV-3: тексты v5-06-alpha-grid (с «Ось n (X) логарифмическая…», «строки», «высоты»), v5-09-log-axis («Ось X правого графика…»), новая v5-07-typesm-log — дословно. Замены «ширины→высоты» больше не «отступление»: приняты формааном.
- INV-1: 15 пометок (было 14), якорь v5-07-typesm-log = `17614bc78f00`.
- INV-2 детектор: удаление пометок v5-06-alpha-grid или v5-07-typesm-log из REV-копии даёт красное нарушение на `Gc_niXtqCy2M` и `17614bc78f00`.
- INV-3 по коду: n — X (`pcolormesh(n_grid, ...)`, `set_xscale('log')`), 07 — `axes[1].set_yscale('log')`, 09 — `axes[1].set_xscale('log')`.

**Итог круга 2:** `.venv-tests/bin/pytest tests/test_V5.py -m "not slow"` — 40 passed, 0 failed (вердикт тестера по V5 круг 2: ALL_PASS для тестов V5). Вердикт круга 1 (SOME_FAIL) сохранён выше как история.

Не запускались по указанию формана: `test_B05`, `test_Q17`, `test_B22`, полный быстрый набор корпуса (прогонит форман). Сборка сайта — тест `test_inv_5_site_build_exit_zero` входит в не-slow набор и прошёл.

**Код изменённых/новых тестов (круг 2):**

#### `test_inv_1_v5_cells_follow_their_anchor_and_set_matches_table`

```python
def test_inv_1_v5_cells_follow_their_anchor_and_set_matches_table():
    """INV-1: набор v5-* — ровно 15 id из таблицы, каждый один раз; индекс v5-* = индекс якоря + 1."""
    found = {}
    for prefix in NON17:
        cells = _cells(REV, prefix)
        for i, c in enumerate(cells):
            if _is_v5(c):
                assert _cid(c) not in found, f"[{REV[:7]}] повтор {_cid(c)}"
                found[_cid(c)] = (prefix, i)
                assert i >= 1, f"{_cid(c)} стоит первой ячейкой"
                assert c["cell_type"] == "markdown", f"{_cid(c)} не markdown"
                anchor_prefix, pred = ANCHORS[_cid(c)]
                assert anchor_prefix == prefix, f"{_cid(c)} в ноутбуке {prefix}, якорь в {anchor_prefix}"
                assert pred(cells[i - 1]), f"{_cid(c)}: ячейка {i - 1} не якорь (тип {cells[i - 1]['cell_type']})"
    assert set(found) == set(ANCHORS) == set(V5_TEXTS), f"набор v5-*: лишние {set(found) - set(ANCHORS)}, нет {set(ANCHORS) - set(found)}"
    assert len(found) == 15
```

#### `test_inv_2_exceptions_only_11_base2`

```python
def test_inv_2_exceptions_only_11_base2():
    """INV-2 (круг 2): единственное исключение — 11, gen028 (`set_xscale('log', base=2)`, вне аудита); 06_06 и 07_03 не исключены."""
    assert EXCEPT == {("11.", "gen028")}
    cells = _cells(REV, "11.")
    c = next(x for x in cells if _cid(x) == "gen028")
    assert "base=2" in _src(c)
```

#### `test_inv_2_detector_without_06_07_marks_is_red`

```python
def test_inv_2_detector_without_06_07_marks_is_red():
    """INV-2 детектор (круг 2): без пометок 06_06 (v5-06-alpha-grid) и 07_03 (v5-07-typesm-log) INV-2 краснеет
    на этих графиках. Пометки удаляются из REV-копии ноутбуков, остальное не меняется."""
    fails = []
    for prefix, cid in (("06.", "v5-06-alpha-grid"), ("07.", "v5-07-typesm-log")):
        cells = [c for c in _cells(REV, prefix) if _cid(c) != cid]
        viol = _log_violations(REV, cells_override={prefix: cells})
        fails.append((prefix, [v[1] for v in viol if v[0] == prefix]))
    assert fails == [("06.", ["Gc_niXtqCy2M"]), ("07.", ["17614bc78f00"])], fails
```

#### `test_inv_3_v5_texts_equal_table_with_declared_substitutions`

```python
def test_inv_3_v5_texts_equal_table_with_declared_substitutions():
    """INV-3: нормализованный текст каждой пометки (14) равен таблице с разрешёнными заменами 06_06."""
    for cid, (prefix, text) in V5_TEXTS.items():
        cells = _cells(REV, prefix)
        c = next(x for x in cells if _cid(x) == cid)
        assert _norm(_src(c)) in _expected_variants(cid, text), f"{cid}: {_norm(_src(c))!r}"
```

#### `test_inv_3_06_wording_and_axis_facts_match_code`

```python
def test_inv_3_06_wording_and_axis_facts_match_code():
    """INV-3 (круг 2): в 06 — «строки» и «высоты» (принято формааном); «Ось n (X)» — по коду Gc_niXtqCy2M:
    n — первый аргумент pcolormesh по X и set_xscale('log'). В 07 и 09 — панель axes[1] с лог-осью."""
    cells = _cells(REV, "06.")
    c = next(x for x in cells if _cid(x) == "v5-06-alpha-grid")
    txt = _norm(_src(c))
    assert "нарисованы одинаковой высоты" in txt and "строки" in txt and "столбцы" not in txt
    g = _src(next(x for x in cells if _cid(x) == "Gc_niXtqCy2M"))
    assert "pcolormesh(n_grid, np.arange(alpha_grid.size)" in g and "ax.set_xscale('log')" in g
    assert "Ось n (X) логарифмическая" in txt
    code07 = _src(next(x for x in _cells(REV, "07.") if _cid(x) == "17614bc78f00"))
    assert "axes[1].set_yscale('log')" in code07
    code09 = _src(next(x for x in _cells(REV, "09.") if "axes[1].set_xscale('log')" in _src(x)))
    assert "axes[1].set_xscale('log')" in code09
```

**Лог прогона круга 2 (полный вывод `pytest -m "not slow" -v`):**

```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 40 items

tests/test_V5.py::test_inv_1_non17_cells_equal_base_after_removing_v5[01.] PASSED [  2%]
tests/test_V5.py::test_inv_1_non17_cells_equal_base_after_removing_v5[02.] PASSED [  5%]
tests/test_V5.py::test_inv_1_non17_cells_equal_base_after_removing_v5[05.] PASSED [  7%]
tests/test_V5.py::test_inv_1_non17_cells_equal_base_after_removing_v5[06.] PASSED [ 10%]
tests/test_V5.py::test_inv_1_non17_cells_equal_base_after_removing_v5[07.] PASSED [ 12%]
tests/test_V5.py::test_inv_1_non17_cells_equal_base_after_removing_v5[09.] PASSED [ 15%]
tests/test_V5.py::test_inv_1_non17_cells_equal_base_after_removing_v5[12.] PASSED [ 17%]
tests/test_V5.py::test_inv_1_non17_cells_equal_base_after_removing_v5[13.] PASSED [ 20%]
tests/test_V5.py::test_inv_1_non17_cells_equal_base_after_removing_v5[15.] PASSED [ 22%]
tests/test_V5.py::test_inv_1_top_level_metadata_and_nbformat_equal[01.] PASSED [ 25%]
tests/test_V5.py::test_inv_1_top_level_metadata_and_nbformat_equal[02.] PASSED [ 27%]
tests/test_V5.py::test_inv_1_top_level_metadata_and_nbformat_equal[05.] PASSED [ 30%]
tests/test_V5.py::test_inv_1_top_level_metadata_and_nbformat_equal[06.] PASSED [ 32%]
tests/test_V5.py::test_inv_1_top_level_metadata_and_nbformat_equal[07.] PASSED [ 35%]
tests/test_V5.py::test_inv_1_top_level_metadata_and_nbformat_equal[09.] PASSED [ 37%]
tests/test_V5.py::test_inv_1_top_level_metadata_and_nbformat_equal[12.] PASSED [ 40%]
tests/test_V5.py::test_inv_1_top_level_metadata_and_nbformat_equal[13.] PASSED [ 42%]
tests/test_V5.py::test_inv_1_top_level_metadata_and_nbformat_equal[15.] PASSED [ 45%]
tests/test_V5.py::test_inv_1_top_level_metadata_and_nbformat_equal[17.] PASSED [ 47%]
tests/test_V5.py::test_inv_1_v5_cells_follow_their_anchor_and_set_matches_table PASSED [ 50%]
tests/test_V5.py::test_inv_1_17_only_three_cells_changed_and_only_by_appended_paragraph PASSED [ 52%]
tests/test_V5.py::test_inv_2_every_log_figure_marked_on_rev PASSED       [ 55%]
tests/test_V5.py::test_inv_2_detector_base_lists_01_07 PASSED            [ 57%]
tests/test_V5.py::test_inv_2_exceptions_only_11_base2 PASSED             [ 60%]
tests/test_V5.py::test_inv_2_detector_without_06_07_marks_is_red PASSED  [ 62%]
tests/test_V5.py::test_inv_3_v5_texts_equal_table_with_declared_substitutions PASSED [ 65%]
tests/test_V5.py::test_inv_3_appended_paragraphs_in_17_equal_table PASSED [ 67%]
tests/test_V5.py::test_inv_3_06_alpha_grid_declared_words PASSED         [ 70%]
tests/test_V5.py::test_inv_3_06_wording_and_axis_facts_match_code PASSED [ 72%]
tests/test_V5.py::test_inv_3_cell_054_has_artefakt_phrase PASSED         [ 75%]
tests/test_V5.py::test_inv_3_no_lower_bound_phrase_in_changed_17_cells PASSED [ 77%]
tests/test_V5.py::test_inv_4_numbers_in_texts_have_sources PASSED        [ 80%]
tests/test_V5.py::test_inv_4_801_1_and_140_1_confirmed_by_cell_050_output PASSED [ 82%]
tests/test_V5.py::test_inv_4_detector_800_1_is_red PASSED                [ 85%]
tests/test_V5.py::test_inv_5_test_b07c_green_on_head PASSED              [ 87%]
tests/test_V5.py::test_inv_5_later_edits_map_as_spec PASSED              [ 90%]
tests/test_V5.py::test_inv_5_detector_base_v5_in_later_is_red PASSED     [ 92%]
tests/test_V5.py::test_inv_5_test_b07c_not_weakened PASSED               [ 95%]
tests/test_V5.py::test_inv_5_v5_commits_touch_only_allowed_files PASSED  [ 97%]
tests/test_V5.py::test_inv_5_site_build_exit_zero PASSED                 [100%]

============================== 40 passed in 7.20s ==============================
EXIT 0
```
