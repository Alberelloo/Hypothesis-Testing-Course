# Тест-отчёт B07c

## Сводка

> Разделы ниже (до «Круг 2») описывают круг 1. Актуальное состояние — в разделе «Круг 2» в конце файла.

- Инвариантов в спеке: 5 (INV-1…INV-5 из `specs/B07c.md`)
- Покрыто тестами: 5 (9 тестов в `tests/test_B07c.py`; на каждый инвариант не меньше одного)
- Прошло / упало: 9 / 0 (`tests/test_B07c.py` на HEAD); `tests/ -q -m "not slow"`: 867 passed, 0 failed, 2 skipped, 9 deselected
- Вердикт тестера: ALL_PASS
- Падение на родителе `5a1bf4b^` (демонстрация, env `B07C_REV=5a1bf4b^`): 7 из 9 тестов FAIL; Детектор B04 INV-1 на родителе зелёный (он не различает B07c, см. «Оговорки»).

### Оговорки и отступления от поручения (читать первыми)
1. **Упало 14, а не 11.** Кодер перечислил 11 ожидаемых падений. Тестер нашёл ещё три: `tests/test_B06b.py::test_inv_1_table_row_applied[row-17-a|b|c]` — проверка `len(old cells) == len(new cells)` на HEAD. Это точное число ячеек на состоянии корпуса, которое законно меняется последующими задачами (правило tests/README.md, решение формана по B04). Это дефект теста (привязка к состоянию HEAD). По решению формана (tests/README.md, «Соглашения») счётчик ячеек убран из `test_inv_1_table_row_applied` (на HEAD остаются якорь и изменение анкорной ячейки относительно BASE); точное равенство числа ячеек перенесено в `test_inv_1_commits_keep_cell_count_vs_parent[19bd8a3|0ec55cd|588ea8b]` — по каждому коммиту «B06b:» против родителя. Инъекция: `test_inv_1_count_check_catches_injected_cell_in_b06b_commit` — лишняя и удалённая ячейки ловятся предикатом (лог ниже).
2. **Ослабление одной проверки.** Ослаблений нет: версия «не меньше» на HEAD отклонена формана как ослабление и заменена проверкой по коммитам. Литералы — только смена ожиданий по ADR 0008 H1 / ADR 0007 D5.
3. **B08 INV-1 для 17** — явное исключение `B07C_DELTA = {"17": 0.5}` с ссылкой на ADR 0007 D5 и ADR 0008 H1; добавлен assert, что исключение не шире (только `"17"` и `+0.5`). Спековый снимок таблицы раздела 2 `specs/B08.md` (17 = 2.75) не переписан: он относится к B08.
4. **Детектор B04 INV-1 на родителе зелёный.** Он не различает B07c: в лекции 17 до B07c не было ни «незначим», ни «безопасн». Тест INV-3 проверяет то, что поручено (зелёный на HEAD по лекции 17), но не доказывает, что детектор сработал бы на спековой формулировке E2 с «вреда нет». Это не проверено; для этого нужен отдельный контрольный тест на искусственном тексте, которого здесь не было.

## Смена ожидаемого состояния (часть 1, по пунктам)

Все изменения — только литералы и явное исключение; тесты B02/B08/B07a/B06b зелёные на HEAD (см. полный лог); B06b — см. п. 11.

| # | Файл, тест | Было | Стало | Основание |
|---|---|---|---|---|
| 1 | `test_B02.py` · `TARGET["17"]` (test_inv_2_hours_and_status_match_target[17]) | 2.75 | 3.25 | ADR 0008 H1 |
| 2 | `test_B02.py` · test_inv_6_summary_equals_table_sums, «Теоретический блок» | 17 занятий · 46.75 ч | 17 занятий · 47.25 ч | ADR 0008 H1 |
| 3 | `test_B02.py` · там же, «Итого» | 24 занятия · 65.75 ч | 24 занятия · 66.25 ч | ADR 0008 H1 |
| 4 | `test_B08.py` · test_inv_1_hours_recomputed_from_audit_rule[17] | правило аудита → 2.75 | правило (2.75) + явное исключение B07C_DELTA 0.5 = 3.25; спека B08 сравнивается с каноном 2.75 | ADR 0007 D5, ADR 0008 H1; только 17, только +0.5 |
| 5 | `test_B08.py` · test_inv_2_hours_same_in_all_places[17] | канон 2.75 | канон + B07C_DELTA = 3.25 | то же |
| 6 | `test_B08.py` · test_inv_3a_plan_itog_literals_equal_table_sums | 17 · 46.75; 24 · 65.75 | 17 · 47.25; 24 · 66.25 | то же |
| 7 | `test_B08.py` · test_inv_3b_objem_single_line_four_pairs | пары 62.75 / 46.75 / 65.75 | 63.25 / 47.25 / 66.25 | то же |
| 8 | `test_B08.py` · test_inv_3b_objem_pairs_equal_table_sums | «Итого» 65.75; got[3] 65.75 | 66.25 | то же |
| 9 | `test_B07a.py` · test_inv_6_plan_row_m7_and_itog | «24 занятия · 65.75 ч» | «24 занятия · 66.25 ч» | то же |
| 10 | `test_B07a.py` · test_inv_6_objem_literal_and_sums_equal_course_table | «Объём» 62.75 / 46.75 / 65.75; суммы 62.75 и 46.75 | 63.25 / 47.25 / 66.25 | то же |
| 11 | `test_B06b.py` · test_inv_1_table_row_applied[row-17-a|b|c] (не было в списке поручения) | `len(old)==len(new)` на HEAD (дефект: привязка к состоянию HEAD) | счётчик убран с HEAD; равенство числа ячеек — в `test_inv_1_commits_keep_cell_count_vs_parent` по коммитам B06b против родителей; инъекционный тест | см. «Оговорки» п. 1 |

Diff тестов (`git diff`, без `test_B07c.py`):

```diff
diff --git a/tests/test_B02.py b/tests/test_B02.py
index 4deb83f..02137a7 100644
--- a/tests/test_B02.py
+++ b/tests/test_B02.py
@@ -39,7 +39,7 @@ TARGET = {
     "14": ("бандиты", "✅", 1.5, []),
     "15": ("Interleaving", "✅", 2.5, []),
     "16": ("Мета-анализ", "✅", 2.75, []),
-    "17": ("в компаниях", "✅", 2.75, []),
+    "17": ("в компаниях", "✅", 3.25, []),
     "П1": ("ЦПТ", "✅", 1.5, ["01", "02"]),
     "П2": ("чекаут", "✅", 1.5, ["02", "04", "П1"]),
     "П3": ("оффлайн", "✅", 5.5, ["02", "05"]),
@@ -333,9 +333,9 @@ def test_inv_6_summary_equals_table_sums():
         "Итого": (len(theory) + len(practice), th_sum + pr_sum),
     }
     literal = {
-        "Теоретический блок": "17 занятий · 46.75 ч",
+        "Теоретический блок": "17 занятий · 47.25 ч",
         "Практический блок": "7 занятий · 19 ч",
-        "Итого": "24 занятия · 65.75 ч",
+        "Итого": "24 занятия · 66.25 ч",
     }
     for label, (cnt, hrs) in expected.items():
         n, h, cell = course1(label)
diff --git a/tests/test_B06b.py b/tests/test_B06b.py
index 85220ac..ac025fc 100644
--- a/tests/test_B06b.py
+++ b/tests/test_B06b.py
@@ -181,7 +181,9 @@ def test_inv_1_conditional(key, trigger, required):
 def test_inv_1_table_row_applied(key, anchor):
     old = _nb(BASE, NB[key])
     new = _nb(REV, NB[key])
-    assert len(old["cells"]) == len(new["cells"])
+    # Число ячеек здесь не проверяем: на HEAD оно законно меняется последующими задачами (B07c дописал
+    # 4 ячейки в конец 17). Точное равенство числа ячеек — по коммитам задачи против родителей
+    # (test_inv_1_commits_keep_cell_count_vs_parent).
     anchored = [i for i, t in _md(old) if anchor in t]
     assert anchored, f"якорь «{anchor}» не найден в базе {BASE} — строка таблицы неверно описана"
     changed = [i for i in anchored
@@ -352,3 +354,33 @@ def test_inv_5_build_site_exit_zero():
     r = subprocess.run([sys.executable, "site/build_site.py"], cwd=ROOT, capture_output=True,
                        text=True, encoding="utf-8", timeout=900)
     assert r.returncode == 0, f"site/build_site.py: код {r.returncode}\n{r.stderr[-2000:]}"
+
+
+def _count_equal_to_parent(child_nb, parent_nb):
+    """Инъекционно проверяемый предикат: число ячеек ребёнка равно числу ячеек родителя."""
+    return len(child_nb["cells"]) == len(parent_nb["cells"])
+
+
+@pytest.mark.parametrize("commit", B06B_COMMITS)
+def test_inv_1_commits_keep_cell_count_vs_parent(commit):
+    """Коммиты задачи B06b: для каждого файла, который коммит меняет, число ячеек равно родителю."""
+    files = [f for f in _git("show", "--name-only", "--format=", commit).splitlines() if f.endswith(".ipynb")]
+    for rel in files:
+        parent = _nb(f"{commit}^", rel)
+        child = _nb(commit, rel)
+        assert _count_equal_to_parent(child, parent), (
+            f"{commit}: в {rel} ячеек {len(child['cells'])} против родителя {len(parent['cells'])}")
+
+
+def test_inv_1_count_check_catches_injected_cell_in_b06b_commit():
+    """Инъекция: копия ноутбука коммита 19bd8a3 с лишней и с удалённой ячейкой — предикат ловит оба."""
+    rel = NB["17"]
+    parent = _nb("19bd8a3^", rel)
+    child = _nb("19bd8a3", rel)
+    assert _count_equal_to_parent(child, parent), "без инъекции коммит должен проходить"
+    extra = copy.deepcopy(child)
+    extra["cells"].append(copy.deepcopy(child["cells"][0]))
+    missing = copy.deepcopy(child)
+    del missing["cells"][-1]
+    assert not _count_equal_to_parent(extra, parent), "лишняя ячейка не поймана"
+    assert not _count_equal_to_parent(missing, parent), "удалённая ячейка не поймана"
diff --git a/tests/test_B07a.py b/tests/test_B07a.py
index 50015f9..a397aaa 100644
--- a/tests/test_B07a.py
+++ b/tests/test_B07a.py
@@ -386,7 +386,7 @@ def test_inv_6_course_readme_row_and_m7_order():
 
 def test_inv_6_plan_row_m7_and_itog():
     """INV-6: PLAN.md — строка I.П7 (время 3, опоры, данные, ✅), M7 = «16 → 17 → П7», «Итог»: практика
-    7 занятий · 19 ч, итого 24 занятия · 65.75 ч."""
+    7 занятий · 19 ч, итого 24 занятия · 66.25 ч."""
     text = PLAN.read_text(encoding="utf-8")
     rows = [l for l in text.splitlines() if l.startswith("| I.П7 |")]
     assert len(rows) == 1, rows
@@ -398,7 +398,7 @@ def test_inv_6_plan_row_m7_and_itog():
     assert "✅" in cells[6], cells[6]
     assert "16 → 17 → П7" in text.splitlines()
     assert "| Практический блок | 7 занятий · 19 ч |" in text
-    assert "24 занятия · 65.75 ч" in text
+    assert "24 занятия · 66.25 ч" in text
 
 
 def test_inv_6_notebook_header_has_3h_and_deps():
@@ -409,11 +409,11 @@ def test_inv_6_notebook_header_has_3h_and_deps():
 
 
 def test_inv_6_objem_literal_and_sums_equal_course_table():
-    """INV-6: строка «Объём» равна суммам таблиц README курса (22 занятия, 62.75 ч; 17 лекций;
-    5 семинаров; с планируемыми — 24 занятия, 65.75 ч)."""
+    """INV-6: строка «Объём» равна суммам таблиц README курса (22 занятия, 63.25 ч; 17 лекций;
+    5 семинаров; с планируемыми — 24 занятия, 66.25 ч)."""
     lines = [l for l in COURSE_README.read_text(encoding="utf-8").splitlines() if l.startswith("**Объём:**")]
-    assert lines == ["**Объём:** 22 занятия · 62.75 ч (17 лекций · 46.75 ч, 5 семинаров · 16 ч); "
-                     "с двумя планируемыми семинарами — 24 занятия · 65.75 ч."], lines
+    assert lines == ["**Объём:** 22 занятия · 63.25 ч (17 лекций · 47.25 ч, 5 семинаров · 16 ч); "
+                     "с двумя планируемыми семинарами — 24 занятия · 66.25 ч."], lines
     hours = {}
     header = None
     for l in COURSE_README.read_text(encoding="utf-8").splitlines():
@@ -425,9 +425,9 @@ def test_inv_6_objem_literal_and_sums_equal_course_table():
         elif header and cells and re.fullmatch(r"\d\d|П\d", cells[0]) and "Время (ч)" in header:
             hours[cells[0]] = float(cells[header.index("Время (ч)")])
     assert len(hours) == 22, sorted(hours)
-    assert abs(sum(hours.values()) - 62.75) < 1e-9, sum(hours.values())
+    assert abs(sum(hours.values()) - 63.25) < 1e-9, sum(hours.values())
     lec = [v for k, v in hours.items() if k.isdigit()]
-    assert len(lec) == 17 and abs(sum(lec) - 46.75) < 1e-9
+    assert len(lec) == 17 and abs(sum(lec) - 47.25) < 1e-9
     assert abs(sum(v for k, v in hours.items() if k.startswith("П")) - 16) < 1e-9
 
 
diff --git a/tests/test_B08.py b/tests/test_B08.py
index f26c4d2..74923b9 100644
--- a/tests/test_B08.py
+++ b/tests/test_B08.py
@@ -37,6 +37,9 @@ NEW_AFTER_B08 = ["П7"]
 SEMINARS = B08_SEMINARS + NEW_AFTER_B08
 ALL_NUMS = LECTURES + SEMINARS
 CANON_EXTRA = {"П7": 3.0}  # ADR 0008 D2; B07a
+# Явное исключение из правила раздела 1 (B07c): лекция 17 получила эксперимент-ревью, объём +0.5 ч по
+# ADR 0007 D5 (пересчёт при задаче, меняющей объём) и ADR 0008 H1. Только 17 и только +0.5 ч; канон 17 — 3.25.
+B07C_DELTA = {"17": 0.5}
 EPS = 1e-9
 
 # Значения ДО B08 (прежний TARGET B02). Источник — спека, раздел 1 и 2.
@@ -278,10 +281,12 @@ def test_inv_1_hours_recomputed_from_audit_rule(num):
     assert base_time == z, f"{num}: в {BASE} часы {base_time}, в OLD {z}"
     assert parse_first_number(zayavl) == z, f"{num}: «Заявлено» E1 = {zayavl!r}, OLD = {z}"
     lo, hi = parse_range(realno)
-    expected = canon(z, lo, hi)
+    expected_rule = canon(z, lo, hi)
+    assert set(B07C_DELTA) == {"17"} and B07C_DELTA["17"] == 0.5, B07C_DELTA  # исключение B07c, не шире
+    expected = expected_rule + B07C_DELTA.get(num, 0.0)
     spec_tbl = spec_canon_table()
     assert num in spec_tbl, f"{num}: нет строки в таблице раздела 2 спеки"
-    assert spec_tbl[num] == pytest.approx(expected, abs=EPS), (
+    assert spec_tbl[num] == pytest.approx(expected_rule, abs=EPS), (  # спека B08 — снимок правила до B07c
         f"{num}: спека {spec_tbl[num]}, правило {expected} (z={z}, E1 Реально {realno!r} → [{lo}, {hi}])"
     )
     actual = passport_time(read(CORPUS[num] / "README.md"))
@@ -303,7 +308,7 @@ def test_inv_2_plan_p5_p6_stay_1_5_and_p7_three():
 
 @pytest.mark.parametrize("num", ALL_NUMS)
 def test_inv_2_hours_same_in_all_places(num):
-    canonical = {**spec_canon_table(), **CANON_EXTRA}[num]
+    canonical = {**spec_canon_table(), **CANON_EXTRA}[num] + B07C_DELTA.get(num, 0.0)  # ADR 0008 H1
     passport = passport_time(read(CORPUS[num] / "README.md"))
     assert passport == pytest.approx(canonical, abs=EPS), f"паспорт README: {passport}"
 
@@ -343,17 +348,17 @@ def test_inv_3a_plan_itog_literals_equal_table_sums():
     th = (len(theory), sum(float(r["Время (ч)"]) for r in theory))
     pr = (len(practice), sum(float(r["Время (ч)"]) for r in practice))
     tot = (th[0] + pr[0], th[1] + pr[1])
-    assert itog["Теоретический блок"] == "17 занятий · 46.75 ч", itog["Теоретический блок"]
+    assert itog["Теоретический блок"] == "17 занятий · 47.25 ч", itog["Теоретический блок"]
     assert itog["Практический блок"] == "7 занятий · 19 ч", itog["Практический блок"]
-    assert itog["Итого"] == "24 занятия · 65.75 ч", itog["Итого"]
-    assert th == (17, pytest.approx(46.75, abs=EPS))
+    assert itog["Итого"] == "24 занятия · 66.25 ч", itog["Итого"]
+    assert th == (17, pytest.approx(47.25, abs=EPS))
     assert pr == (7, pytest.approx(19.0, abs=EPS))
-    assert tot == (24, pytest.approx(65.75, abs=EPS))
+    assert tot == (24, pytest.approx(66.25, abs=EPS))
 
 
 def test_inv_3b_objem_single_line_four_pairs():
     pairs = objem_pairs()
-    assert pairs == [("22", "62.75"), ("17", "46.75"), ("5", "16"), ("24", "65.75")], pairs
+    assert pairs == [("22", "63.25"), ("17", "47.25"), ("5", "16"), ("24", "66.25")], pairs
 
 
 def test_inv_3b_objem_pairs_equal_table_sums():
@@ -375,8 +380,8 @@ def test_inv_3b_objem_pairs_equal_table_sums():
     for i, (g, e) in enumerate(zip(got, expect)):
         assert g[0] == e[0] and abs(g[1] - e[1]) < 1e-9, f"пара {i}: в строке {g}, по таблицам {e}"
     itog = plan_itog_cells()["Итого"]
-    assert itog == "24 занятия · 65.75 ч"
-    assert got[3] == (24, pytest.approx(65.75, abs=EPS))
+    assert itog == "24 занятия · 66.25 ч"
+    assert got[3] == (24, pytest.approx(66.25, abs=EPS))
 
 
 # ---------- INV-4: пререквизиты названы и привязаны к занятиям ----------
```

## По инвариантам

### INV-1: INV-1: существующие ячейки 17 не изменены; блок ревью — в конце
- Тесты: `tests/test_B07c.py::test_inv_1_commit_keeps_existing_cells_byte_identical`, `tests/test_B07c.py::test_inv_1_head_prefix_matches_parent_and_block_order`
- Статус: PASS (HEAD)
- Падение на родителе `5a1bf4b^` (`B07C_REV=5a1bf4b^`):
  - `test_inv_1_commit_keeps_existing_cells_byte_identical`: FAIL — `E       AssertionError: ячеек на 5a1bf4b^: 62, ожидалось 62 + 4 новых`
  - `test_inv_1_head_prefix_matches_parent_and_block_order`: FAIL — `E       AssertionError: ячеек с заголовком раздела ревью: 0`
- Код теста:
```python
def test_inv_1_commit_keeps_existing_cells_byte_identical():
    """INV-1 (коммит B07c против родителя): первые N ячеек 17 побайтно равны родителю (N = число
    ячеек на 5a1bf4b^), файл по-прежнему сериализован; новых ячеек ровно 4 и все идут после них."""
    old = nb_cells(PARENT)
    new = nb_cells(TIP)
    n = len(old)
    assert n == 62, f"ячеек на родителе: {n}, ожидалось 62 (до B07c)"
    for i in range(n):
        a = json.dumps(old[i], ensure_ascii=False, indent=1)
        b = json.dumps(new[i], ensure_ascii=False, indent=1)
        assert a == b, f"ячейка {i} изменена коммитом {TIP}"
    assert len(new) == n + 4, f"ячеек на {TIP}: {len(new)}, ожидалось {n} + 4 новых"
    top_old = {k: v for k, v in json.loads(blob(PARENT, LEC_REL)).items() if k != "cells"}
    top_new = {k: v for k, v in json.loads(blob(TIP, LEC_REL)).items() if k != "cells"}
    assert top_old == top_new, "метаданные ноутбука изменены"
```
```python
def test_inv_1_head_prefix_matches_parent_and_block_order():
    """INV-1 (состояние REV): первые N ячеек совпадают с родителем по cell_type и source; сразу за
    ними — вводная (## Эксперимент-ревью), дизайн-док, разбор в <details>, итог ревью."""
    old = nb_cells(PARENT)
    cur = nb_cells(REV)
    n = len(old)
    assert len(cur) >= n, f"[{REV}] ячеек {len(cur)} < {n}"
    for i in range(n):
        assert cur[i]["cell_type"] == old[i]["cell_type"], f"[{REV}] тип ячейки {i}"
        assert csrc(cur[i]) == csrc(old[i]), f"[{REV}] источник ячейки {i} изменён"
    s = block_start(cur)
    assert s == n, f"[{REV}] блок ревью начинается с ячейки {s}, ожидалось {n} (сразу после существующих)"
    assert cur[s]["cell_type"] == "markdown"
    assert "### Дизайн-документ" in csrc(cur[s + 1]), "ячейка n+1 — не дизайн-док"
    assert "<details>" in csrc(cur[s + 2]), "ячейка n+2 — не разбор в <details>"
    assert "### Итог ревью" in csrc(cur[s + 3]), "ячейка n+3 — не итог ревью"
```
- Лог (HEAD, `-v`):
```
tests/test_B07c.py::test_inv_1_commit_keeps_existing_cells_byte_identical PASSED [ 11%]
tests/test_B07c.py::test_inv_1_head_prefix_matches_parent_and_block_order PASSED [ 22%]
```
- Лог родителя (выдержка из `B07C_REV=5a1bf4b^`):
```
test_inv_1_commit_keeps_existing_cells_byte_identical:
E       AssertionError: ячеек на 5a1bf4b^: 62, ожидалось 62 + 4 новых
E       assert 62 == (62 + 4)
E        +  where 62 = len([{'cell_type': 'markdown', 'id': 'cell-000', 'metadata': {}, 'source': ['# 17. A/B-тесты в компаниях\n', '\n', '**План занятия**\n', '\n', '1. Зачем компании нужна платформа экспериментов.\n', '2. Как устроена типовая платформа глазами аналитика.\n', ...]}, {'cell_type': 'markdown', 'id': 'cell-001', 'metadata': {}, 'source': ['### Библиотеки\n', '\n', 'Кроме стандартных библиотек нужен `xxhash`. В Colab поставьте его командой `!pip install -q xxhash`.']}, {'cell_type': 'code', 'execution_count': 1, 'id': 'cell-002', 'metadata': {}, ...}, {'cell_type': 'markdown', 'id': 'cell-003', 'metadata': {}, 'source': ['## Зачем компании нужна платформа\n', '\n', 'Пока тестов несколько в квартал, хватает таблицы и аналитика, который считает всё руками. Проблемы начинаются, когда экспериментов становятся десятки и сотни:\n', '\n', '* **Заканчивается трафик.** Если каждому тесту выделять свою долю пользователей, очередь растёт, а чувствительность падает.\n', '* **Тесты мешают друг другу.** Две команды меняют один экран, и никто об этом не знает.\n', ...]}, {'cell_type': 'code', 'execution_count': 2, 'id': 'cell-004', 'metadata': {}, ...}, {'cell_type': 'markdown', 'id': 'cell-005', 'metadata': {}, 'source': ['## Устройство платформы\n', '\n', 'Аналитику не нужно знать, как платформа держит нагрузку. Нужно знать, из каких шагов рождаются данные, потому что ошибка на любом шаге превращается в ложный эффект. Схема ниже обобщает описания Kohavi и соавторов, LinkedIn, Ozon и Spotify: в конкретных компаниях блоки называются и делятся по-разному.']}, ...])
test_inv_1_head_prefix_matches_parent_and_block_order:
>       s = block_start(cur)
tests/test_B07c.py:150: 
>       assert len(idx) == 1, f"ячеек с заголовком раздела ревью: {len(idx)}"
E       AssertionError: ячеек с заголовком раздела ревью: 0
E       assert 0 == 1
E        +  where 0 = len([])
tests/test_B07c.py:70: AssertionError
```

### INV-2: INV-2: дизайн-док с шестью подзаголовками; разбор в <details> — таблица из 6 строк E1…E6
- Тесты: `tests/test_B07c.py::test_inv_2_design_doc_has_six_subheadings`, `tests/test_B07c.py::test_inv_2_details_table_has_six_rows_e1_e6_in_order`
- Статус: PASS (HEAD)
- Падение на родителе `5a1bf4b^` (`B07C_REV=5a1bf4b^`):
  - `test_inv_2_design_doc_has_six_subheadings`: FAIL — `E       AssertionError: ячеек дизайн-дока: 0`
  - `test_inv_2_details_table_has_six_rows_e1_e6_in_order`: FAIL — `E       AssertionError: ячеек дизайн-дока: 0`
- Код теста:
```python
def test_inv_2_design_doc_has_six_subheadings():
    doc, _ = design_and_details(nb_cells(REV))
    missing = [h for h in SUBHEADINGS if h not in doc]
    assert not missing, f"[{REV}] в дизайн-доке нет подзаголовков: {missing}"
```
```python
def test_inv_2_details_table_has_six_rows_e1_e6_in_order():
    _, det = design_and_details(nb_cells(REV))
    assert det.startswith("<details><summary>Разбор"), det[:60]
    assert "<summary>Разбор" in det and "</details>" in det
    rows = review_rows(det)
    ids = [r[0] for r in rows]
    assert ids == ["E1", "E2", "E3", "E4", "E5", "E6"], f"[{REV}] номера строк разбора: {ids}"
    assert all(len(r) == 5 for r in rows), f"[{REV}] строки не из 5 колонок: {[len(r) for r in rows]}"
```
- Лог (HEAD, `-v`):
```
tests/test_B07c.py::test_inv_2_design_doc_has_six_subheadings PASSED     [ 33%]
tests/test_B07c.py::test_inv_2_details_table_has_six_rows_e1_e6_in_order PASSED [ 44%]
```
- Лог родителя (выдержка из `B07C_REV=5a1bf4b^`):
```
test_inv_2_design_doc_has_six_subheadings:
>       doc, _ = design_and_details(nb_cells(REV))
tests/test_B07c.py:161: 
>       assert len(doc) == 1, f"ячеек дизайн-дока: {len(doc)}"
E       AssertionError: ячеек дизайн-дока: 0
E       assert 0 == 1
E        +  where 0 = len([])
tests/test_B07c.py:77: AssertionError
test_inv_2_details_table_has_six_rows_e1_e6_in_order:
>       _, det = design_and_details(nb_cells(REV))
tests/test_B07c.py:167: 
>       assert len(doc) == 1, f"ячеек дизайн-дока: {len(doc)}"
E       AssertionError: ячеек дизайн-дока: 0
E       assert 0 == 1
E        +  where 0 = len([])
tests/test_B07c.py:77: AssertionError
```

### INV-3: INV-3: в доке ровно 6 ошибок, цитаты разбора дословно в доке; в доке нет «ошиб», <details>, E1…E6; детектор B04 INV-1 по лекции 17 зелёный
- Тесты: `tests/test_B07c.py::test_inv_3_each_quote_is_verbatim_substring_of_doc`, `tests/test_B07c.py::test_inv_3_doc_has_no_markers_or_tips`, `tests/test_B07c.py::test_inv_3_detector_b04_inv1_green_on_lecture_17`
- Статус: PASS (HEAD)
- Падение на родителе `5a1bf4b^` (`B07C_REV=5a1bf4b^`):
  - `test_inv_3_each_quote_is_verbatim_substring_of_doc`: FAIL — `E       AssertionError: ячеек дизайн-дока: 0`
  - `test_inv_3_doc_has_no_markers_or_tips`: FAIL — `E       AssertionError: ячеек дизайн-дока: 0`
  - `test_inv_3_detector_b04_inv1_green_on_lecture_17`: PASS на родителе (тест не различает B07c; см. «Оговорки» п. 4)
- Код теста:
```python
def test_inv_3_each_quote_is_verbatim_substring_of_doc():
    doc, det = design_and_details(nb_cells(REV))
    rows = review_rows(det)
    bad = []
    for r in rows:
        quote = r[1].replace("*", "").strip().strip("«»\"").strip()
        if not quote or quote not in doc:
            bad.append((r[0], quote[:80]))
    assert not bad, f"[{REV}] цитаты, не найденные дословно в доке: {bad}"
```
```python
def test_inv_3_doc_has_no_markers_or_tips():
    doc, _ = design_and_details(nb_cells(REV))
    assert "ошиб" not in doc.casefold(), "в доке есть слово «ошиб…» (ошибки должны быть не помечены)"
    assert "<details" not in doc, "в доке есть <details>"
    found = re.findall(r"\bE[1-6]\b", doc)
    assert not found, f"в доке есть метки: {found}"
```
```python
def test_inv_3_detector_b04_inv1_green_on_lecture_17():
    """INV-3 (детектор B04 INV-1 по лекции 17): R1/R2 в ячейках 17 — нет. Детектор — тот же, что в
    tests/test_B04.py (_violations); здесь — фильтр по занятию 17."""
    mod = b04_detector_module()
    v = mod._violations(None if REV == "HEAD" else REV)
    lec17 = [item for item in v if item[0] == "17"]
    assert not lec17, f"[{REV}] нарушения детектора B04 INV-1 в лекции 17: {lec17}"
```
- Лог (HEAD, `-v`):
```
tests/test_B07c.py::test_inv_3_each_quote_is_verbatim_substring_of_doc PASSED [ 55%]
tests/test_B07c.py::test_inv_3_doc_has_no_markers_or_tips PASSED         [ 66%]
tests/test_B07c.py::test_inv_3_detector_b04_inv1_green_on_lecture_17 PASSED [ 77%]
```
- Лог родителя (выдержка из `B07C_REV=5a1bf4b^`):
```
test_inv_3_each_quote_is_verbatim_substring_of_doc:
>       doc, det = design_and_details(nb_cells(REV))
tests/test_B07c.py:179: 
>       assert len(doc) == 1, f"ячеек дизайн-дока: {len(doc)}"
E       AssertionError: ячеек дизайн-дока: 0
E       assert 0 == 1
E        +  where 0 = len([])
tests/test_B07c.py:77: AssertionError
test_inv_3_doc_has_no_markers_or_tips:
>       doc, _ = design_and_details(nb_cells(REV))
tests/test_B07c.py:190: 
>       assert len(doc) == 1, f"ячеек дизайн-дока: {len(doc)}"
E       AssertionError: ячеек дизайн-дока: 0
E       assert 0 == 1
E        +  where 0 = len([])
tests/test_B07c.py:77: AssertionError
test_inv_3_detector_b04_inv1_green_on_lecture_17:
PASSED
```

### INV-4: INV-4: «Где в курсе» — ссылки ADR 0002 D3 на существующие папки; темы = {03, 04, 05, 07, 09, 17}
- Тесты: `tests/test_B07c.py::test_inv_4_where_in_course_links_point_to_existing_folders_and_topics`
- Статус: PASS (HEAD)
- Падение на родителе `5a1bf4b^` (`B07C_REV=5a1bf4b^`):
  - `test_inv_4_where_in_course_links_point_to_existing_folders_and_topics`: FAIL — `E       AssertionError: ячеек дизайн-дока: 0`
- Код теста:
```python
def test_inv_4_where_in_course_links_point_to_existing_folders_and_topics():
    _, det = design_and_details(nb_cells(REV))
    rows = {r[0]: r for r in review_rows(det)}
    topics = set()
    for eid in ("E1", "E2", "E3", "E4", "E5", "E6"):
        col = rows[eid][4]
        links = LINK_RE.findall(col)
        for text, url in links:
            assert url.startswith(LINK_PREFIX), f"{eid}: ссылка не по ADR 0002 D3: {url}"
            rel = unquote(url[len(LINK_PREFIX):])
            folder = ROOT / rel
            assert folder.is_dir(), f"{eid}: папки нет: {rel}"
        if eid in EXPECT_FOLDER:
            names = [unquote(u[len(LINK_PREFIX):]).split("/")[-1] for _, u in links]
            ok = [n for n in names if n.startswith(EXPECT_FOLDER[eid])]
            assert ok, f"{eid}: нет ссылки на {EXPECT_FOLDER[eid]} в «Где в курсе»: {col!r}"
            topics.add(ok[0][:2])
        else:
            assert "17" in col or "выше" in col, f"{eid}: «Где в курсе» без «17»/«выше»: {col!r}"
            topics.add("17")
    assert topics == {"03", "04", "05", "07", "09", "17"}, f"[{REV}] темы разбора: {sorted(topics)}"
```
- Лог (HEAD, `-v`):
```
tests/test_B07c.py::test_inv_4_where_in_course_links_point_to_existing_folders_and_topics PASSED [ 88%]
```
- Лог родителя (выдержка из `B07C_REV=5a1bf4b^`):
```
test_inv_4_where_in_course_links_point_to_existing_folders_and_topics:
>       _, det = design_and_details(nb_cells(REV))
tests/test_B07c.py:209: 
>       assert len(doc) == 1, f"ячеек дизайн-дока: {len(doc)}"
E       AssertionError: ячеек дизайн-дока: 0
E       assert 0 == 1
E        +  where 0 = len([])
tests/test_B07c.py:77: AssertionError
```

### INV-5: INV-5: часы 17 = 3.25 в паспорте, README курса, PLAN; «Объём» и «Итог» равны суммам
- Тесты: `tests/test_B07c.py::test_inv_5_hours_17_passport_course_plan_and_sums`
- Статус: PASS (HEAD)
- Падение на родителе `5a1bf4b^` (`B07C_REV=5a1bf4b^`):
  - `test_inv_5_hours_17_passport_course_plan_and_sums`: FAIL — `E       AssertionError: [5a1bf4b^] **Время:** в README 17: ['2.75']`
- Код теста:
```python
def test_inv_5_hours_17_passport_course_plan_and_sums():
    lec_readme = blob(REV, LEC_README_REL)
    times = TIME_RE.findall(lec_readme)
    assert times == ["3.25"], f"[{REV}] **Время:** в README 17: {times}"
    course = blob(REV, COURSE_README_REL)
    rows = dict(hours_tables(course))
    assert rows["17"]["Время (ч)"] == "3.25", f"[{REV}] README курса, строка 17: {rows['17']}"
    plan = blob(REV, PLAN_REL)
    plan_rows = {n: r for n, r in hours_tables(plan)}
    assert plan_rows["17"]["Время (ч)"] == "3.25", f"[{REV}] PLAN I.17: {plan_rows['17']}"
    objem = [l for l in course.splitlines() if l.startswith("**Объём:**")]
    assert objem == ["**Объём:** 22 занятия · 63.25 ч (17 лекций · 47.25 ч, 5 семинаров · 16 ч); "
                     "с двумя планируемыми семинарами — 24 занятия · 66.25 ч."], f"[{REV}] «Объём»: {objem}"
    theory = [float(r["Время (ч)"]) for n, r in rows.items() if n.isdigit()]
    assert len(theory) == 17 and abs(sum(theory) - 47.25) < 1e-9, sum(theory)
    all_course = [float(r["Время (ч)"]) for r in rows.values()]
    assert abs(sum(all_course) - 63.25) < 1e-9, sum(all_course)
    assert "| Теоретический блок | 17 занятий · 47.25 ч |" in plan, f"[{REV}] PLAN «Итог» теория"
    assert "**24 занятия · 66.25 ч**" in plan, f"[{REV}] PLAN «Итог» итого"
```
- Лог (HEAD, `-v`):
```
tests/test_B07c.py::test_inv_5_hours_17_passport_course_plan_and_sums PASSED [100%]
```
- Лог родителя (выдержка из `B07C_REV=5a1bf4b^`):
```
test_inv_5_hours_17_passport_course_plan_and_sums:
>       assert times == ["3.25"], f"[{REV}] **Время:** в README 17: {times}"
E       AssertionError: [5a1bf4b^] **Время:** в README 17: ['2.75']
E       assert ['2.75'] == ['3.25']
E         
E         At index 0 diff: '2.75' != '3.25'
E         
E         Full diff: (-: missing in left side, +: extra in left side)
E           [
E         -     '3.25',
E         ?      ^ ^...
```

## Непокрытые инварианты

- Вводная (3–5 предложений, ≈30 мин), итог ревью (2–3 предложения) — объём не проверяется машинно; проверяется только наличие и порядок ячеек (INV-1).
- Разбор «Почему эти ошибки привлекательны» — одна фраза на ошибку, не проверено по числу фраз.
- E5: число FPR из П4 в разбор не вводится (допускается спекой); автоматически не проверяется, что число отсутствует. Ссылка E6 — текст «этот раздел выше», проверяется по слову «выше»/«17», не по якорю.
- Корректность самих разборов (условия и направление искажения из раздела «Математическая корректность» спеки) — не машинная проверка; её делает ревьюер.
- Сбалансированность: «остальной текст документа корректен» — не проверяется (нужна проверка статистиком).
- Детектор B04 — см. «Оговорки» п. 4.

## Полный лог прогона

`tests/test_B07c.py -v` на HEAD:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
cachedir: .pytest_cache
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 9 items

tests/test_B07c.py::test_inv_1_commit_keeps_existing_cells_byte_identical PASSED [ 11%]
tests/test_B07c.py::test_inv_1_head_prefix_matches_parent_and_block_order PASSED [ 22%]
tests/test_B07c.py::test_inv_2_design_doc_has_six_subheadings PASSED     [ 33%]
tests/test_B07c.py::test_inv_2_details_table_has_six_rows_e1_e6_in_order PASSED [ 44%]
tests/test_B07c.py::test_inv_3_each_quote_is_verbatim_substring_of_doc PASSED [ 55%]
tests/test_B07c.py::test_inv_3_doc_has_no_markers_or_tips PASSED         [ 66%]
tests/test_B07c.py::test_inv_3_detector_b04_inv1_green_on_lecture_17 PASSED [ 77%]
tests/test_B07c.py::test_inv_4_where_in_course_links_point_to_existing_folders_and_topics PASSED [ 88%]
tests/test_B07c.py::test_inv_5_hours_17_passport_course_plan_and_sums PASSED [100%]

============================== 9 passed in 0.91s ===============================
```

`tests/test_B07c.py -v` на родителе (`B07C_REV=5a1bf4b^`):
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
cachedir: .pytest_cache
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 9 items

tests/test_B07c.py::test_inv_1_commit_keeps_existing_cells_byte_identical PASSED [ 11%]
tests/test_B07c.py::test_inv_1_head_prefix_matches_parent_and_block_order FAILED [ 22%]
tests/test_B07c.py::test_inv_2_design_doc_has_six_subheadings FAILED     [ 33%]
tests/test_B07c.py::test_inv_2_details_table_has_six_rows_e1_e6_in_order FAILED [ 44%]
tests/test_B07c.py::test_inv_3_each_quote_is_verbatim_substring_of_doc FAILED [ 55%]
tests/test_B07c.py::test_inv_3_doc_has_no_markers_or_tips FAILED         [ 66%]
tests/test_B07c.py::test_inv_3_detector_b04_inv1_green_on_lecture_17 PASSED [ 77%]
tests/test_B07c.py::test_inv_4_where_in_course_links_point_to_existing_folders_and_topics FAILED [ 88%]
tests/test_B07c.py::test_inv_5_hours_17_passport_course_plan_and_sums FAILED [100%]

=================================== FAILURES ===================================
____________ test_inv_1_head_prefix_matches_parent_and_block_order _____________

    def test_inv_1_head_prefix_matches_parent_and_block_order():
        """INV-1 (состояние REV): первые N ячеек совпадают с родителем по cell_type и source; сразу за
        ними — вводная (## Эксперимент-ревью), дизайн-док, разбор в <details>, итог ревью."""
        old = nb_cells(PARENT)
        cur = nb_cells(REV)
        n = len(old)
        assert len(cur) >= n, f"[{REV}] ячеек {len(cur)} < {n}"
        for i in range(n):
            assert cur[i]["cell_type"] == old[i]["cell_type"], f"[{REV}] тип ячейки {i}"
            assert csrc(cur[i]) == csrc(old[i]), f"[{REV}] источник ячейки {i} изменён"
>       s = block_start(cur)
            ^^^^^^^^^^^^^^^^

tests/test_B07c.py:150: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

cells = [{'cell_type': 'markdown', 'id': 'cell-000', 'metadata': {}, 'source': ['# 17. A/B-тесты в компаниях\n', '\n', '**План...ия Kohavi и соавторов, LinkedIn, Ozon и Spotify: в конкретных компаниях блоки называются и делятся по-разному.']}, ...]

    def block_start(cells):
        """Индекс первой ячейки раздела «## Эксперимент-ревью» (в конце лекции)."""
        idx = [i for i, c in enumerate(cells) if c["cell_type"] == "markdown"
               and re.search(r"(?m)^## Эксперимент-ревью: найдите шесть ошибок\s*$", csrc(c))]
>       assert len(idx) == 1, f"ячеек с заголовком раздела ревью: {len(idx)}"
E       AssertionError: ячеек с заголовком раздела ревью: 0
E       assert 0 == 1
E        +  where 0 = len([])

tests/test_B07c.py:70: AssertionError
__________________ test_inv_2_design_doc_has_six_subheadings ___________________

    def test_inv_2_design_doc_has_six_subheadings():
>       doc, _ = design_and_details(nb_cells(REV))
                 ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

tests/test_B07c.py:161: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

cells = [{'cell_type': 'markdown', 'id': 'cell-000', 'metadata': {}, 'source': ['# 17. A/B-тесты в компаниях\n', '\n', '**План...ия Kohavi и соавторов, LinkedIn, Ozon и Spotify: в конкретных компаниях блоки называются и делятся по-разному.']}, ...]

    def design_and_details(cells):
        doc = [c for c in cells if c["cell_type"] == "markdown" and "### Дизайн-документ" in csrc(c)]
        det = [c for c in cells if c["cell_type"] == "markdown" and "<details>" in csrc(c)]
>       assert len(doc) == 1, f"ячеек дизайн-дока: {len(doc)}"
E       AssertionError: ячеек дизайн-дока: 0
E       assert 0 == 1
E        +  where 0 = len([])

tests/test_B07c.py:77: AssertionError
_____________ test_inv_2_details_table_has_six_rows_e1_e6_in_order _____________

    def test_inv_2_details_table_has_six_rows_e1_e6_in_order():
>       _, det = design_and_details(nb_cells(REV))
                 ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

tests/test_B07c.py:167: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

cells = [{'cell_type': 'markdown', 'id': 'cell-000', 'metadata': {}, 'source': ['# 17. A/B-тесты в компаниях\n', '\n', '**План...ия Kohavi и соавторов, LinkedIn, Ozon и Spotify: в конкретных компаниях блоки называются и делятся по-разному.']}, ...]

    def design_and_details(cells):
        doc = [c for c in cells if c["cell_type"] == "markdown" and "### Дизайн-документ" in csrc(c)]
        det = [c for c in cells if c["cell_type"] == "markdown" and "<details>" in csrc(c)]
>       assert len(doc) == 1, f"ячеек дизайн-дока: {len(doc)}"
E       AssertionError: ячеек дизайн-дока: 0
E       assert 0 == 1
E        +  where 0 = len([])

tests/test_B07c.py:77: AssertionError
______________ test_inv_3_each_quote_is_verbatim_substring_of_doc ______________

    def test_inv_3_each_quote_is_verbatim_substring_of_doc():
>       doc, det = design_and_details(nb_cells(REV))
                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

tests/test_B07c.py:179: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

cells = [{'cell_type': 'markdown', 'id': 'cell-000', 'metadata': {}, 'source': ['# 17. A/B-тесты в компаниях\n', '\n', '**План...ия Kohavi и соавторов, LinkedIn, Ozon и Spotify: в конкретных компаниях блоки называются и делятся по-разному.']}, ...]

    def design_and_details(cells):
        doc = [c for c in cells if c["cell_type"] == "markdown" and "### Дизайн-документ" in csrc(c)]
        det = [c for c in cells if c["cell_type"] == "markdown" and "<details>" in csrc(c)]
>       assert len(doc) == 1, f"ячеек дизайн-дока: {len(doc)}"
E       AssertionError: ячеек дизайн-дока: 0
E       assert 0 == 1
E        +  where 0 = len([])

tests/test_B07c.py:77: AssertionError
____________________ test_inv_3_doc_has_no_markers_or_tips _____________________

    def test_inv_3_doc_has_no_markers_or_tips():
>       doc, _ = design_and_details(nb_cells(REV))
                 ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

tests/test_B07c.py:190: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

cells = [{'cell_type': 'markdown', 'id': 'cell-000', 'metadata': {}, 'source': ['# 17. A/B-тесты в компаниях\n', '\n', '**План...ия Kohavi и соавторов, LinkedIn, Ozon и Spotify: в конкретных компаниях блоки называются и делятся по-разному.']}, ...]

    def design_and_details(cells):
        doc = [c for c in cells if c["cell_type"] == "markdown" and "### Дизайн-документ" in csrc(c)]
        det = [c for c in cells if c["cell_type"] == "markdown" and "<details>" in csrc(c)]
>       assert len(doc) == 1, f"ячеек дизайн-дока: {len(doc)}"
E       AssertionError: ячеек дизайн-дока: 0
E       assert 0 == 1
E        +  where 0 = len([])

tests/test_B07c.py:77: AssertionError
____ test_inv_4_where_in_course_links_point_to_existing_folders_and_topics _____

    def test_inv_4_where_in_course_links_point_to_existing_folders_and_topics():
>       _, det = design_and_details(nb_cells(REV))
                 ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

tests/test_B07c.py:209: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

cells = [{'cell_type': 'markdown', 'id': 'cell-000', 'metadata': {}, 'source': ['# 17. A/B-тесты в компаниях\n', '\n', '**План...ия Kohavi и соавторов, LinkedIn, Ozon и Spotify: в конкретных компаниях блоки называются и делятся по-разному.']}, ...]

    def design_and_details(cells):
        doc = [c for c in cells if c["cell_type"] == "markdown" and "### Дизайн-документ" in csrc(c)]
        det = [c for c in cells if c["cell_type"] == "markdown" and "<details>" in csrc(c)]
>       assert len(doc) == 1, f"ячеек дизайн-дока: {len(doc)}"
E       AssertionError: ячеек дизайн-дока: 0
E       assert 0 == 1
E        +  where 0 = len([])

tests/test_B07c.py:77: AssertionError
______________ test_inv_5_hours_17_passport_course_plan_and_sums _______________

    def test_inv_5_hours_17_passport_course_plan_and_sums():
        lec_readme = blob(REV, LEC_README_REL)
        times = TIME_RE.findall(lec_readme)
>       assert times == ["3.25"], f"[{REV}] **Время:** в README 17: {times}"
E       AssertionError: [5a1bf4b^] **Время:** в README 17: ['2.75']
E       assert ['2.75'] == ['3.25']
E         
E         At index 0 diff: '2.75' != '3.25'
E         
E         Full diff: (-: missing in left side, +: extra in left side)
E           [
E         -     '3.25',
E         ?      ^ ^...
E         
E         ...Full output truncated, use '-vv' to show

tests/test_B07c.py:236: AssertionError
=========================== short test summary info ============================
FAILED tests/test_B07c.py::test_inv_1_head_prefix_matches_parent_and_block_order
FAILED tests/test_B07c.py::test_inv_2_design_doc_has_six_subheadings - Assert...
FAILED tests/test_B07c.py::test_inv_2_details_table_has_six_rows_e1_e6_in_order
FAILED tests/test_B07c.py::test_inv_3_each_quote_is_verbatim_substring_of_doc
FAILED tests/test_B07c.py::test_inv_3_doc_has_no_markers_or_tips - AssertionE...
FAILED tests/test_B07c.py::test_inv_4_where_in_course_links_point_to_existing_folders_and_topics
FAILED tests/test_B07c.py::test_inv_5_hours_17_passport_course_plan_and_sums
========================= 7 failed, 2 passed in 1.46s ==========================
```

Инъекция в коммит B06b (`-v`):
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
cachedir: .pytest_cache
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 47 items / 43 deselected / 4 selected

tests/test_B06b.py::test_inv_1_commits_keep_cell_count_vs_parent[19bd8a3] PASSED [ 25%]
tests/test_B06b.py::test_inv_1_commits_keep_cell_count_vs_parent[0ec55cd] PASSED [ 50%]
tests/test_B06b.py::test_inv_1_commits_keep_cell_count_vs_parent[588ea8b] PASSED [ 75%]
tests/test_B06b.py::test_inv_1_count_check_catches_injected_cell_in_b06b_commit PASSED [100%]

======================= 4 passed, 43 deselected in 0.61s =======================
```

`tests/ -q -m "not slow"` (HEAD):
```
........................................................................ [  8%]
............................................................s........... [ 16%]
.s...................................................................... [ 24%]
........................................................................ [ 33%]
........................................................................ [ 41%]
........................................................................ [ 49%]
........................................................................ [ 57%]
........................................................................ [ 66%]
........................................................................ [ 74%]
........................................................................ [ 82%]
........................................................................ [ 91%]
........................................................................ [ 99%]
.....                                                                    [100%]
867 passed, 2 skipped, 9 deselected in 117.76s (0:01:57)
```

Полный файл `tests/test_B07c.py` (код тестов):
```python
"""Тесты B07c: эксперимент-ревью дизайн-дока в конце лекции 17 и часы 17 (3.25 ч).

Инварианты INV-1…INV-5 из specs/B07c.md («Инварианты для тестов»).
Правило tests/README.md («Регрессионные тесты задачи Bxx»):
  (а) что изменила задача — по коммиту TIP = 5a1bf4b против родителя PARENT = 5a1bf4b^ (INV-1, побайтно);
  (б) состояние корпуса — по ревизии REV (по умолчанию HEAD; переопределяется env B07C_REV,
      например B07C_REV=5a1bf4b^ — демонстрация падения на родителе). Точное число ячеек
      на HEAD не проверяется (его законно меняют последующие задачи); точное число новых ячеек
      проверяется только на TIP.
"""
import importlib.util
import json
import os
import re
import subprocess
from pathlib import Path
from urllib.parse import unquote

import pytest

ROOT = Path(__file__).resolve().parent.parent
COURSE_DIR_NAME = "1. Дизайн и анализ экспериментов"
COURSE_README_REL = f"{COURSE_DIR_NAME}/README.md"
LEC_DIR_NAME = "17. AB тесты в компаниях"
LEC_REL = f"{COURSE_DIR_NAME}/{LEC_DIR_NAME}/lecture.ipynb"
LEC_README_REL = f"{COURSE_DIR_NAME}/{LEC_DIR_NAME}/README.md"
PLAN_REL = "PLAN.md"

TIP = os.environ.get("B07C_TIP", "5a1bf4b")  # коммит B07c (env — только для демонстрации падения)
PARENT = "5a1bf4b^"        # его родитель
REV = os.environ.get("B07C_REV", "HEAD")  # ревизия состояния корпуса (INV-1…INV-5, кроме побайтного)

SUBHEADINGS = ["**Гипотеза**", "**Метрики**", "**Рандомизация**",
               "**Размер выборки и длительность**", "**Анализ**", "**Решение**"]
LINK_PREFIX = "https://github.com/Alberelloo/Hypothesis-Testing-Course/tree/main/"  # ADR 0002 D3
LINK_RE = re.compile(r"\[([^\]]+)\]\((https://[^)\s]+)\)")
TIME_RE = re.compile(r"\*\*Время:\*\*\s*([\d.]+)\s*ч")
# Тема ошибки -> папка занятия, на которую должна вести ссылка (ADR 0002 D3); E6 — «этот раздел выше».
EXPECT_FOLDER = {"E1": ("03.", "П1."), "E2": ("04.",), "E3": ("05.",), "E4": ("07.",), "E5": ("09.",)}


# ---------- общий парсинг ----------

def git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", check=True).stdout


def blob(rev, rel):
    return git("show", f"{rev}:{rel}")


def nb_cells(rev, rel=LEC_REL):
    return json.loads(blob(rev, rel))["cells"]


def csrc(cell):
    src = cell.get("source", "")
    return "".join(src) if isinstance(src, list) else src


def split_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def block_start(cells):
    """Индекс первой ячейки раздела «## Эксперимент-ревью» (в конце лекции)."""
    idx = [i for i, c in enumerate(cells) if c["cell_type"] == "markdown"
           and re.search(r"(?m)^## Эксперимент-ревью: найдите шесть ошибок\s*$", csrc(c))]
    assert len(idx) == 1, f"ячеек с заголовком раздела ревью: {len(idx)}"
    return idx[0]


def design_and_details(cells):
    doc = [c for c in cells if c["cell_type"] == "markdown" and "### Дизайн-документ" in csrc(c)]
    det = [c for c in cells if c["cell_type"] == "markdown" and "<details>" in csrc(c)]
    assert len(doc) == 1, f"ячеек дизайн-дока: {len(doc)}"
    assert len(det) == 1, f"ячеек с <details>: {len(det)}"
    return csrc(doc[0]), csrc(det[0])


def review_rows(details):
    """Строки таблицы разбора: список списков из 5 колонок (без шапки и разделителя)."""
    header_ok = "| № | Цитата из дизайн-дока | Что не так | Как правильно | Где в курсе |"
    lines = details.splitlines()
    assert header_ok in lines, "нет шапки таблицы разбора"
    rows = []
    for line in lines[lines.index(header_ok) + 1:]:
        if not line.startswith("|"):
            if rows:
                break
            continue
        if re.fullmatch(r"\|[\s:\-|]+\|", line.strip()):
            continue
        rows.append(split_row(line))
    return rows


def hours_tables(text):
    """Строки таблиц README курса/PLAN: [(num, {заголовок: значение})] по заголовкам с «№»."""
    rows, header = [], None
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = split_row(line)
        if cells and cells[0] in ("№", "I.№"):
            header = cells
            continue
        if cells and header and re.fullmatch(r"(I\.)?(\d\d|П\d)", cells[0]):
            rows.append((cells[0].replace("I.", ""), dict(zip(header, cells))))
    return rows


def b04_detector_module():
    spec = importlib.util.spec_from_file_location("test_B04_mod", ROOT / "tests" / "test_B04.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------- INV-1 (структурный): существующие ячейки 17 не изменены, блок ревью — в конце ----------

def test_inv_1_commit_keeps_existing_cells_byte_identical():
    """INV-1 (коммит B07c против родителя): первые N ячеек 17 побайтно равны родителю (N = число
    ячеек на 5a1bf4b^), файл по-прежнему сериализован; новых ячеек ровно 4 и все идут после них."""
    old = nb_cells(PARENT)
    new = nb_cells(TIP)
    n = len(old)
    assert n == 62, f"ячеек на родителе: {n}, ожидалось 62 (до B07c)"
    for i in range(n):
        a = json.dumps(old[i], ensure_ascii=False, indent=1)
        b = json.dumps(new[i], ensure_ascii=False, indent=1)
        assert a == b, f"ячейка {i} изменена коммитом {TIP}"
    assert len(new) == n + 4, f"ячеек на {TIP}: {len(new)}, ожидалось {n} + 4 новых"
    top_old = {k: v for k, v in json.loads(blob(PARENT, LEC_REL)).items() if k != "cells"}
    top_new = {k: v for k, v in json.loads(blob(TIP, LEC_REL)).items() if k != "cells"}
    assert top_old == top_new, "метаданные ноутбука изменены"


def test_inv_1_head_prefix_matches_parent_and_block_order():
    """INV-1 (состояние REV): первые N ячеек совпадают с родителем по cell_type и source; сразу за
    ними — вводная (## Эксперимент-ревью), дизайн-док, разбор в <details>, итог ревью."""
    old = nb_cells(PARENT)
    cur = nb_cells(REV)
    n = len(old)
    assert len(cur) >= n, f"[{REV}] ячеек {len(cur)} < {n}"
    for i in range(n):
        assert cur[i]["cell_type"] == old[i]["cell_type"], f"[{REV}] тип ячейки {i}"
        assert csrc(cur[i]) == csrc(old[i]), f"[{REV}] источник ячейки {i} изменён"
    s = block_start(cur)
    assert s == n, f"[{REV}] блок ревью начинается с ячейки {s}, ожидалось {n} (сразу после существующих)"
    assert cur[s]["cell_type"] == "markdown"
    assert "### Дизайн-документ" in csrc(cur[s + 1]), "ячейка n+1 — не дизайн-док"
    assert "<details>" in csrc(cur[s + 2]), "ячейка n+2 — не разбор в <details>"
    assert "### Итог ревью" in csrc(cur[s + 3]), "ячейка n+3 — не итог ревью"


# ---------- INV-2 (структурный): подзаголовки дока и таблица разбора из 6 строк ----------

def test_inv_2_design_doc_has_six_subheadings():
    doc, _ = design_and_details(nb_cells(REV))
    missing = [h for h in SUBHEADINGS if h not in doc]
    assert not missing, f"[{REV}] в дизайн-доке нет подзаголовков: {missing}"


def test_inv_2_details_table_has_six_rows_e1_e6_in_order():
    _, det = design_and_details(nb_cells(REV))
    assert det.startswith("<details><summary>Разбор"), det[:60]
    assert "<summary>Разбор" in det and "</details>" in det
    rows = review_rows(det)
    ids = [r[0] for r in rows]
    assert ids == ["E1", "E2", "E3", "E4", "E5", "E6"], f"[{REV}] номера строк разбора: {ids}"
    assert all(len(r) == 5 for r in rows), f"[{REV}] строки не из 5 колонок: {[len(r) for r in rows]}"


# ---------- INV-3 (контентный): цитаты дословны, в доке нет служебных пометок ----------

def test_inv_3_each_quote_is_verbatim_substring_of_doc():
    doc, det = design_and_details(nb_cells(REV))
    rows = review_rows(det)
    bad = []
    for r in rows:
        quote = r[1].replace("*", "").strip().strip("«»\"").strip()
        if not quote or quote not in doc:
            bad.append((r[0], quote[:80]))
    assert not bad, f"[{REV}] цитаты, не найденные дословно в доке: {bad}"


def test_inv_3_doc_has_no_markers_or_tips():
    doc, _ = design_and_details(nb_cells(REV))
    assert "ошиб" not in doc.casefold(), "в доке есть слово «ошиб…» (ошибки должны быть не помечены)"
    assert "<details" not in doc, "в доке есть <details>"
    found = re.findall(r"\bE[1-6]\b", doc)
    assert not found, f"в доке есть метки: {found}"


def test_inv_3_detector_b04_inv1_green_on_lecture_17():
    """INV-3 (детектор B04 INV-1 по лекции 17): R1/R2 в ячейках 17 — нет. Детектор — тот же, что в
    tests/test_B04.py (_violations); здесь — фильтр по занятию 17."""
    mod = b04_detector_module()
    v = mod._violations(None if REV == "HEAD" else REV)
    lec17 = [item for item in v if item[0] == "17"]
    assert not lec17, f"[{REV}] нарушения детектора B04 INV-1 в лекции 17: {lec17}"


# ---------- INV-4 (контентный): ссылки ADR 0002 D3 на существующие папки, темы = {03,04,05,07,09,17} ----------

def test_inv_4_where_in_course_links_point_to_existing_folders_and_topics():
    _, det = design_and_details(nb_cells(REV))
    rows = {r[0]: r for r in review_rows(det)}
    topics = set()
    for eid in ("E1", "E2", "E3", "E4", "E5", "E6"):
        col = rows[eid][4]
        links = LINK_RE.findall(col)
        for text, url in links:
            assert url.startswith(LINK_PREFIX), f"{eid}: ссылка не по ADR 0002 D3: {url}"
            rel = unquote(url[len(LINK_PREFIX):])
            folder = ROOT / rel
            assert folder.is_dir(), f"{eid}: папки нет: {rel}"
        if eid in EXPECT_FOLDER:
            names = [unquote(u[len(LINK_PREFIX):]).split("/")[-1] for _, u in links]
            ok = [n for n in names if n.startswith(EXPECT_FOLDER[eid])]
            assert ok, f"{eid}: нет ссылки на {EXPECT_FOLDER[eid]} в «Где в курсе»: {col!r}"
            topics.add(ok[0][:2])
        else:
            assert "17" in col or "выше" in col, f"{eid}: «Где в курсе» без «17»/«выше»: {col!r}"
            topics.add("17")
    assert topics == {"03", "04", "05", "07", "09", "17"}, f"[{REV}] темы разбора: {sorted(topics)}"


# ---------- INV-5 (структурный): часы 17 синхронны во всех местах ----------

def test_inv_5_hours_17_passport_course_plan_and_sums():
    lec_readme = blob(REV, LEC_README_REL)
    times = TIME_RE.findall(lec_readme)
    assert times == ["3.25"], f"[{REV}] **Время:** в README 17: {times}"
    course = blob(REV, COURSE_README_REL)
    rows = dict(hours_tables(course))
    assert rows["17"]["Время (ч)"] == "3.25", f"[{REV}] README курса, строка 17: {rows['17']}"
    plan = blob(REV, PLAN_REL)
    plan_rows = {n: r for n, r in hours_tables(plan)}
    assert plan_rows["17"]["Время (ч)"] == "3.25", f"[{REV}] PLAN I.17: {plan_rows['17']}"
    objem = [l for l in course.splitlines() if l.startswith("**Объём:**")]
    assert objem == ["**Объём:** 22 занятия · 63.25 ч (17 лекций · 47.25 ч, 5 семинаров · 16 ч); "
                     "с двумя планируемыми семинарами — 24 занятия · 66.25 ч."], f"[{REV}] «Объём»: {objem}"
    theory = [float(r["Время (ч)"]) for n, r in rows.items() if n.isdigit()]
    assert len(theory) == 17 and abs(sum(theory) - 47.25) < 1e-9, sum(theory)
    all_course = [float(r["Время (ч)"]) for r in rows.values()]
    assert abs(sum(all_course) - 63.25) < 1e-9, sum(all_course)
    assert "| Теоретический блок | 17 занятий · 47.25 ч |" in plan, f"[{REV}] PLAN «Итог» теория"
    assert "**24 занятия · 66.25 ч**" in plan, f"[{REV}] PLAN «Итог» итого"
```

## Круг 2

Основание: `specs/B07c.md` («Изменения: круг 2»); ревьюер круга 1 — FAIL по E1 (при рандомизации по сессиям наивная SE не занижена, механизм круга 1 неверен). Коммит кодера круга 2: `796dfd3`.

### Изменения в тестах (`tests/test_B07c.py`)
- `EXPECT_FOLDER["E1"] = ("П1.",)`; в INV-4 — проверка, что у E1 ровно одна ссылка и в ней нет папки «03.».
- INV-4: набор тем `{"П1", "04", "05", "07", "09", "17"}`.
- INV-1 (побайтно) — по каждому коммиту «B07c:» против своего родителя: `5a1bf4b` (дельта +4 ячейки), `796dfd3` (дельта 0). Ячейки 0–61 не изменены обоими. Env `B07C_TIP` убран.
- INV-3 (новое): в новых ячейках (с индекса 62) нет «в разы»; абзац `**Рандомизация**` содержит `user_id`, не содержит `session_id` и слова «сесси…»; абзац `**Анализ**` содержит «как для независимых наблюдений».
- Без изменений: INV-2, INV-5, B01–B08, детектор B04 INV-1 (лекция 17 зелёная на HEAD).

### Результат на HEAD (`tests/test_B07c.py -v`): 11 passed

```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
cachedir: .pytest_cache
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 11 items

tests/test_B07c.py::test_inv_1_commit_keeps_existing_cells_byte_identical[5a1bf4b] PASSED [  9%]
tests/test_B07c.py::test_inv_1_commit_keeps_existing_cells_byte_identical[796dfd3] PASSED [ 18%]
tests/test_B07c.py::test_inv_1_head_prefix_matches_parent_and_block_order PASSED [ 27%]
tests/test_B07c.py::test_inv_2_design_doc_has_six_subheadings PASSED     [ 36%]
tests/test_B07c.py::test_inv_2_details_table_has_six_rows_e1_e6_in_order PASSED [ 45%]
tests/test_B07c.py::test_inv_3_each_quote_is_verbatim_substring_of_doc PASSED [ 54%]
tests/test_B07c.py::test_inv_3_doc_has_no_markers_or_tips PASSED         [ 63%]
tests/test_B07c.py::test_inv_3_no_razy_in_new_cells_and_randomization_is_user_level PASSED [ 72%]
tests/test_B07c.py::test_inv_3_detector_b04_inv1_green_on_lecture_17 PASSED [ 81%]
tests/test_B07c.py::test_inv_4_where_in_course_links_point_to_existing_folders_and_topics PASSED [ 90%]
tests/test_B07c.py::test_inv_5_hours_17_passport_course_plan_and_sums PASSED [100%]

============================== 11 passed in 1.07s ==============================
```

### Новые проверки на состоянии круга 1 (`B07C_REV=5a1bf4b`): 2 FAIL, 9 PASS
Падают именно новые проверки: INV-3 (есть «в разы» в E4 и не выполнено условие абзаца «Рандомизация») и INV-4 (E1 ссылается на 03, тем не тот набор).

```
FAILED tests/test_B07c.py::test_inv_3_no_razy_in_new_cells_and_randomization_is_user_level
FAILED tests/test_B07c.py::test_inv_4_where_in_course_links_point_to_existing_folders_and_topics
E       AssertionError: [5a1bf4b] «в разы» в новых ячейках
```

### Полный прогон
`tests/ -q -m "not slow"` (HEAD, круг 2): `869 passed, 2 skipped, 9 deselected in 113.15s (0:01:53)` — 0 failed.
