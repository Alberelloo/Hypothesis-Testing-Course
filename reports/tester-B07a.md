# Тест-отчёт B07a

## Сводка

- Инвариантов в спеке: 7 (INV-1…INV-7, `specs/B07a.md`, раздел «Инварианты для тестов»)
- Покрыто тестами: 7 из 7 (`tests/test_B07a.py`: 33 тестовых элемента, из них 2 `slow`)
- Прошло / упало: 33 / 0 (`tests/test_B07a.py`, полный прогон с `slow`); набор `tests/ -q -m "not slow"`: 840 passed, 2 skipped, 9 deselected, 0 failed
- Часть 1 (обновление старых тестов): было 22 падения (воспроизведено на `dd4b9d4`), стало 0.
- Вердикт тестера: **ALL_PASS** (с оговорками из раздела «Решения тестера и ограничения»)

Проверены: рабочее дерево `HEAD = dd4b9d4` (реализация B07a: `7503666` + `a867886` + `dd4b9d4`). Родитель WIP-коммита `7503666` — `927b452`; на нём тесты B07a падают (см. раздел «Родитель»).

## Решения тестера и ограничения

1. **Противоречие спеки по MPLBACKEND.** Спека INV-3 требует `MPLBACKEND=Agg`; задание тестеру требует исполнение «без MPLBACKEND=Agg». Сделано оба: `test_inv_3a` (склейка code-ячеек с Agg, как в спеке) и `test_inv_3b` (полное исполнение через nbclient без MPLBACKEND). Оба зелёные.
2. **«≤ 15 МБ»** проверено как 15 000 000 байт (строже, чем 15 · 2^20). Факт: 9 139 204 байт.
3. **Исполнение nbclient.** Ноутбук парсится через `json`; nbformat используется только внутри дочернего процесса для передачи в nbclient (в памяти source-список → строка; на диск ничего не пишется).
4. **INV-5 — токенизация.** Совпадение «число → вывод» проверяется по границам токена; запятая в выводах нормализуется в точку, поэтому тысячные разделители вида `40,649` дают токен `40.649` (ложных совпадений на проверенных числах не обнаружено). Список параметров плана применён буквально.
5. **Спецификационные пункты вне INV-1…INV-7** (ДИ без «с 95% вероятностью», Welch на тяжёлых хвостах, формулировки CUPED) в `specs/B07a.md` перечислены в «Математической корректности», но инвариантами не оформлены. Тестами не покрыты (см. «Непокрытые инварианты»).
6. **Сеть не используется.** Ссылки GitHub (`raw.githubusercontent`, `tree/main/…`) проверяются только по строке URL, не открываются; ветка `main` ещё не содержит П7.
7. **Исследование на родителе.** Тесты на `927b452` и на WIP `7503666` прогонялись в клонах (`git clone --no-checkout` + checkout), в репозиторий ничего не добавлено; `.venv-tests` подключён симлинком.

## Часть 1. Обновление ожиданий старых тестов

Принцип: только смена ожидаемого состояния (П7 в корпусе, ADR 0004/0008) либо исправление дефекта самого теста. Ослабления — только там, где указано явно. Ниже каждый файл отдельным пунктом.

Падения до правок (воспроизведено на `dd4b9d4`, `pytest tests/ -q -m "not slow"`: 22 failed, 782 passed):

```
FAILED tests/test_B01.py::test_inv_7_marker_count - AssertionError: ожидалось...
FAILED tests/test_B02.py::test_corpus_has_21_lectures_and_seminars - Assertio...
FAILED tests/test_B02.py::test_inv_1_no_duplicate_numbers_in_tables - Asserti...
FAILED tests/test_B02.py::test_inv_6_summary_equals_table_sums - AssertionErr...
FAILED tests/test_B03.py::test_inv_1_readme_order_matches_canon - AssertionEr...
FAILED tests/test_B03.py::test_inv_1_plan_matches_readme - AssertionError: PL...
FAILED tests/test_B03.py::test_inv_1_sequence_is_permutation_of_corpus - Asse...
FAILED tests/test_B03.py::test_inv_2_lecture_follows_each_seminar_and_none_after_15
FAILED tests/test_B03.py::test_inv_3_exact_count_on_commit_ece0f4b - subproce...
FAILED tests/test_B03.py::test_inv_3_detector_finds_known_forward_links - Key...
FAILED tests/test_B03.py::test_inv_4_deps_only_backward_and_match_expected - ...
FAILED tests/test_B03.py::test_inv_5_numbering_table_has_21_rows_and_old_numbers
FAILED tests/test_B03.py::test_inv_6_b01_b02_green - AssertionError: test_B01...
FAILED tests/test_B04.py::test_inv_7_forward_links_30_on_commit_d67f29a - sub...
FAILED tests/test_B06a.py::test_inv_6_site_builds_and_b01_b05_suites_green - ...
FAILED tests/test_B08.py::test_inv_1_corpus_and_audit_cover_21_items - Assert...
FAILED tests/test_B08.py::test_inv_2_plan_p5_p7_stay_1_5 - AssertionError: I....
FAILED tests/test_B08.py::test_inv_3a_plan_itog_literals_equal_table_sums - A...
FAILED tests/test_B08.py::test_inv_3b_objem_single_line_four_pairs - Assertio...
FAILED tests/test_B08.py::test_inv_3b_objem_pairs_equal_table_sums - Assertio...
FAILED tests/test_B08.py::test_inv_6a_b08_commits_touch_only_allowed_files - ...
FAILED tests/test_meta_structure.py::test_meta_1_structure_numbering - Assert...
```

### 1.1 `tests/test_B01.py`
- Тип: **смена ожидаемого состояния** (не ослабление).
- `test_inv_7_marker_count`: 8 → 10 файлов с «Опирается на:» (+ README и practice.ipynb П7). Пункт docstring обновлён до 5 семинаров.
- Статус: до — FAIL (`AssertionError: ожидалось 8 файлов, найдено 10`), после — PASS.

### 1.2 `tests/test_B02.py`
- Тип: **смена ожидаемого состояния**; один дефект не исправлялся.
- `CORPUS`: 21 → 22 (`test_corpus_has_21_lectures_and_seminars` → проверка `== 22`, docstring обновлён).
- `SEMINARS` += «П7»; `TARGET` += `"П7": ("Финальный", "✅", 3.0, ["02","03","04","05","06","П2"])` — эталон из ADR 0008 D1/D2.
- `test_inv_6_summary_equals_table_sums`: литералы «Практический блок» `17.5 ч` → `19 ч`, «Итого» `64.25 ч` → `65.75 ч` (значения вычисляются из таблиц; сверка с таблицами не ослаблена).
- Статус: до — 3 FAIL (`test_corpus_has_21…`, `test_inv_1_no_duplicate…`, `test_inv_6_summary…`), после — 94 passed.

### 1.3 `tests/test_B03.py`
- `ORDER_EXPECTED`: M7 `["16","17"]` → `["16","17","П7"]` (смена состояния, ADR 0004 + ADR 0008). Затрагивает `test_inv_1_readme_order_matches_canon`, `test_inv_1_plan_matches_readme`.
- `test_inv_1_sequence_is_permutation_of_corpus`: 21 → 22 папки.
- `test_inv_2_lecture_follows_each_seminar_and_none_after_15`: правило «ни один семинар после 15» заменено на «после 15 допустим только финальный П7, и П7 обязан быть последним элементом порядка». Это **смена состояния** по ADR 0008 D1, при этом любой другой семинар после 15 по-прежнему ловится.
- `SEMINARS` += «П7»; `DEPS_EXPECTED` += `"П7": {02,03,04,05,06,П2}` (смена состояния, ADR 0008 D1).
- `test_inv_5_numbering_table_has_21_rows_and_old_numbers`: введено `NEW_AFTER_B03 = {"П7"}` — таблица `docs/NUMBERING.md` (карта старых номеров) не содержит П7, т.к. у П7 нет старого номера. Строк по-прежнему 21; проверка «Старый номер» идёт по корпусу без П7. **Решение тестера, требует оценки ревьюера:** спека B07a не перечисляет `docs/NUMBERING.md` в «Границах», поэтому строку П7 в карту я не добавлял.
- **Дефект теста (не смена состояния), исправлен:** `test_inv_3_exact_count_on_commit_ece0f4b` и `test_inv_3_detector_finds_known_forward_links`/`test_inv_4_*` падали: `forward_report(rev)` обходил текущий корпус (`git show ece0f4b:…/П7…` — файла в том коммите нет). Исправлено: `_corpus_at(rev)` берёт корпус и пути ноутбуков из дерева коммита (`git ls-tree`); П7 вне исторического корпуса пропускается. Счёт на `ece0f4b` = 25 не изменился.
- **Дефект теста, исправлен:** `KeyError: 'П7'` в `test_inv_3_detector_finds_known_forward_links`, `test_inv_4_deps_only_backward_and_match_expected`: словари `POS`/`DEPS_EXPECTED` были захардкожены под 21 занятие, при обходе корпуса П7 не находилась. Исправлено согласованием словарей с корпусом (см. две записи выше о смене состояния).
- Статус: до — 9 FAIL: смена состояния — inv_1 (×3), inv_2, inv_5; дефекты — inv_3 exact count, inv_3 detector, inv_4 deps; `test_inv_6_b01_b02_green` — агрегатор, следствие B01/B02. После — 20 passed.

### 1.4 `tests/test_B04.py`
- **Дефект теста, исправлен без правок самого файла B04:** `test_inv_7_forward_links_30_on_commit_d67f29a` вызывал `b3.forward_report(B04_COMMIT)`, который использовал текущий корпус (П7 отсутствует в `d67f29a`). Исправление — в `test_B03.py::forward_report` (см. 1.3), сам тест B04 не менялся.
- Счёт 30 и набор новых пар `{02→04, 04→05, 04→08, 04→П2, 04→П4}` не изменились.
- Статус: до — FAIL (`git show d67f29a:…П7…`), после — PASS.

### 1.5 `tests/test_B08.py`
- Тип: **смена ожидаемого состояния** с сужением охвата там, где П7 не должен был попадать по смыслу теста.
- `B08_NUMS` (21 занятие, охват таблицы E1 и `OLD`) введён отдельно от `ALL_NUMS` (22, с П7). `test_inv_1_corpus_and_audit_cover_21_items`: корпус сверяется с 22; таблица E1 и `OLD` — с 21 (E1 не содержит П7). `test_inv_1_hours_recomputed_from_audit_rule` параметризован по `B08_NUMS`.
- `test_inv_2_plan_p5_p7_stay_1_5` **переименован** в `test_inv_2_plan_p5_p6_stay_1_5_and_p7_three`: П5, П6 — 1.5 ч; П7 — 3 ч (ADR 0008 D2, «часы по паспорту»). Литерал «П7 = 1.5» снят.
- `test_inv_2_hours_same_in_all_places`: канон для П7 берётся из `CANON_EXTRA = {"П7": 3.0}` (ADR 0008 D2), остальное — из таблицы спеки B08.
- `test_inv_3a`: «Итог» `17.5 → 19 ч`, `64.25 → 65.75 ч`.
- `test_inv_3b_objem_single_line_four_pairs`: пары `(21, 59.75), (4, 13), (24, 64.25)` → `(22, 62.75), (5, 16), (24, 65.75)`; `test_inv_3b_objem_pairs_equal_table_sums` — по таблицам с П7.
- `test_inv_6b_passport_unchanged_except_time` параметризован по `B08_NUMS`: сравнение идёт с `14de535`, в котором П7 не существовал.
- **Дефект теста, исправлен (учётные файлы DoD):** `test_inv_6a_b08_commits_touch_only_allowed_files` падал, т.к. коммиты тестера (`tests/*.py`, `tests/README.md`, `reports/tester-B08.md`) не входили в список. Добавлено `DOD_ACCOUNTING = [tests/.+\.py, tests/README\.md, reports/[^/]+-B08\.md]`. Проверка файлов курса, сайта, `reviews/`, лекций не ослаблена (проверено: `commit_allowed(lecture.ipynb) = False`).
- Статус: до — 6 FAIL (`inv_1_corpus`, `inv_2_plan`, `inv_3a`, `inv_3b` ×2, `inv_6a` — дефект учёта DoD), после — 84 passed.

### 1.6 `tests/test_meta_structure.py`
- `test_meta_1_structure_numbering`: **смена состояния с ограничением**. Прежнее: семинары непрерывны П1…ПN. Теперь пропуск номеров допускается только для `RESERVED_SEMINARS = {"П5", "П6"}` (ADR 0004 «Планируемые места»; ADR 0008). Любой другой пропуск — FAIL (проверено: без П3 → AssertionError, см. негативные проверки).
- Статус: до — FAIL, после — PASS.

### 1.7 `tests/test_B06a.py`
- `test_inv_6_site_builds_and_b01_b05_suites_green` — агрегатор: падал, т.к. входящие B01–B04 падали (п. 1.1–1.6). Сам файл `test_B06a.py` **не менялся**. Статус: до — FAIL, после — PASS.

### 1.8 `tests/README.md`
- Добавлена строка про `tests/test_B07a.py` в «Что уже есть».

### 1.9 Проверка, что исправленные тесты по-прежнему ловят свои дефекты

Негативные проверки (скрипт в scratchpad, подмена входа в тесты, без правок файлов):

```
d67f29a: ссылок вперёд 30
[CAUGHT] B03 test_inv_3_exact_count (подмена коммита на d67f29a): AssertionError: на d67f29a ссылок вперёд 30 != 25

ece0f4b: ссылок вперёд 25; ece0f4b: 25
[CAUGHT] B04 test_inv_7_forward_links_30 (подмена коммита на ece0f4b): AssertionError: на ece0f4b ссылок вперёд 25 != 30
[CHECK] B08 commit_allowed(lecture.ipynb) = False (ожидается False)
[CHECK] B08 commit_allowed(tests/test_B07a.py) = True (ожидается True: учёт DoD)
[CHECK] B08 commit_allowed(reports/tester-B07a.md) = False (ожидается False: не B08)
[CAUGHT] META-1 без П3 (не зарезервирован): AssertionError: семинары не непрерывны (кроме зарезервированных ['П5', 'П6']): ['П1', 'П2', 'П4', 'П7']
```

Все подмены дали AssertionError с ожидаемым сообщением. Тесты не ослаблены до тавтологии.

### 1.10 Полный diff старых тестов (`git diff -- tests/`, относительно `dd4b9d4`)

```diff
diff --git a/tests/README.md b/tests/README.md
index bd1cee4..f5f262d 100644
--- a/tests/README.md
+++ b/tests/README.md
@@ -75,0 +76 @@ def notebook_source(path):
+- `tests/test_B07a.py` — П7 «Финальный кейс» (B07a): файлы и размер csv ≤ 15 МБ (INV-1), побайтный детерминизм генератора через `--out` во временной папке, SEED и `default_rng`, импорт без записи (INV-2), импорты и исполнение ноутбука: склейка code-ячеек с MPLBACKEND=Agg и полное исполнение через nbclient без MPLBACKEND (INV-3, slow), разделы 1–8 и тройки задание→решение→assert (INV-4), числа markdown ⊂ выводы и выводы у проверок (INV-5), паспорт, README курса, PLAN.md, «Объём», ADR 0004 (INV-6), ссылка на лекцию 04 по ADR 0002 D3 и детектор B04 (INV-7).
diff --git a/tests/test_B01.py b/tests/test_B01.py
index 7348568..55603a1 100644
--- a/tests/test_B01.py
+++ b/tests/test_B01.py
@@ -480 +480 @@ def test_inv_7_marker_count():
-    """INV-7 (информация/контроль): «Опирается на:» в 4 ноутбуках семинаров и 4 README семинаров."""
+    """INV-7 (информация/контроль): «Опирается на:» в 5 ноутбуках семинаров и 5 README семинаров (П1–П4, П7)."""
@@ -483 +483,2 @@ def test_inv_7_marker_count():
-    assert len(cnt) == 8, f"ожидалось 8 файлов, найдено {len(cnt)}"
+    # B07a (ADR 0008): + README и practice.ipynb П7 → 10 (смена ожидаемого состояния, не ослабление)
+    assert len(cnt) == 10, f"ожидалось 10 файлов, найдено {len(cnt)}"
diff --git a/tests/test_B02.py b/tests/test_B02.py
index ac620a8..4deb83f 100644
--- a/tests/test_B02.py
+++ b/tests/test_B02.py
@@ -4 +4 @@
-все тесты по корпусу Курса I (21 занятие), а не по одному файлу.
+все тесты по корпусу Курса I (22 занятия, с П7 по B07a), а не по одному файлу.
@@ -21 +21 @@ LECTURES = [f"{i:02d}" for i in range(1, 18)]
-SEMINARS = ["П1", "П2", "П3", "П4"]
+SEMINARS = ["П1", "П2", "П3", "П4", "П7"]  # П7 — B07a (ADR 0008); П5, П6 — ещё не созданы
@@ -46,0 +47 @@ TARGET = {
+    "П7": ("Финальный", "✅", 3.0, ["02", "03", "04", "05", "06", "П2"]),
@@ -200,2 +201,2 @@ def test_corpus_has_21_lectures_and_seminars():
-    """Предусловие корпуса: ровно 21 занятие и совпадение с эталоном."""
-    assert len(CORPUS) == 21, f"папок с номером: {len(CORPUS)}, ожидалось 21: {sorted(CORPUS)}"
+    """Предусловие корпуса: ровно 22 занятия (17 + 5 семинаров) и совпадение с эталоном."""
+    assert len(CORPUS) == 22, f"папок с номером: {len(CORPUS)}, ожидалось 22: {sorted(CORPUS)}"
@@ -336,2 +337,2 @@ def test_inv_6_summary_equals_table_sums():
-        "Практический блок": "7 занятий · 17.5 ч",
-        "Итого": "24 занятия · 64.25 ч",
+        "Практический блок": "7 занятий · 19 ч",
+        "Итого": "24 занятия · 65.75 ч",
diff --git a/tests/test_B03.py b/tests/test_B03.py
index 977453d..cd21491 100644
--- a/tests/test_B03.py
+++ b/tests/test_B03.py
@@ -39 +39 @@ ORDER_EXPECTED = [
-    ("M7", "Культура экспериментов", ["16", "17"]),
+    ("M7", "Культура экспериментов", ["16", "17", "П7"]),  # П7 — B07a, ADR 0008 (последний в M7)
@@ -44 +44 @@ MODULE_OF = {num: mod for mod, _, nums in ORDER_EXPECTED for num in nums}
-SEMINARS = ["П1", "П2", "П3", "П4"]
+SEMINARS = ["П1", "П2", "П3", "П4", "П7"]
@@ -59,0 +60 @@ DEPS_EXPECTED = {
+    "П7": {"02", "03", "04", "05", "06", "П2"},  # B07a, ADR 0008 D1
@@ -182,2 +183,2 @@ def test_inv_1_sequence_is_permutation_of_corpus():
-    """INV-1: конкатенация номеров — перестановка 21 номера корпуса, без повторов."""
-    assert len(CORPUS) == 21, f"в корпусе {len(CORPUS)} папок, ожидалось 21: {sorted(CORPUS)}"
+    """INV-1: конкатенация номеров — перестановка 22 номеров корпуса (с П7, B07a), без повторов."""
+    assert len(CORPUS) == 22, f"в корпусе {len(CORPUS)} папок, ожидалось 22: {sorted(CORPUS)}"
@@ -230 +231,2 @@ def test_inv_2_lecture_follows_each_seminar_and_none_after_15():
-    ни один семинар не стоит после 15."""
+    после 15 стоит только финальный семинар П7 (ADR 0004 «Планируемые места», ADR 0008 D1);
+    никакой другой семинар после 15 не допускается и П7 обязан быть последним элементом порядка."""
@@ -242 +244 @@ def test_inv_2_lecture_follows_each_seminar_and_none_after_15():
-    assert not late, f"семинары после 15: {late}"
+    assert late == ["П7"] and flat[-1] == "П7", f"семинары после 15 (допустим только финальный П7): {late}, последний: {flat[-1]}"
@@ -302,2 +304,3 @@ def find_forward_candidates(cell_md, own):
-def _nb_at(num, rev=None):
-    """Ноутбук занятия: из рабочего дерева (rev=None) или `git show <rev>:path`."""
+def _corpus_at(rev=None):
+    """num -> путь ноутбука (относительно ROOT). rev=None: рабочее дерево; иначе — дерево коммита
+    (`git ls-tree`), чтобы исторический коммит проверялся на своём корпусе, а не на текущем."""
@@ -305,2 +308,17 @@ def _nb_at(num, rev=None):
-        return load_nb(notebook_path(num))
-    return json.loads(_git("show", f"{rev}:{notebook_path(num).relative_to(ROOT).as_posix()}").decode("utf-8"))
+        return {n: notebook_path(n).relative_to(ROOT).as_posix() for n in ALL_NUMS}
+    files = _git("ls-tree", "-r", "--name-only", rev, "--", COURSE_DIR_NAME + "/").decode("utf-8").splitlines()
+    out = {}
+    for f in files:
+        parts = f.split("/")
+        if len(parts) == 3 and parts[2] in ("lecture.ipynb", "practice.ipynb"):
+            m = DIR_RE.match(parts[1] + ". ")
+            if m:
+                out[m.group(1)] = f
+    return out
+
+
+def _nb_at(rel, rev=None):
+    """Ноутбук по относительному пути: из рабочего дерева (rev=None) или `git show <rev>:path`."""
+    if rev is None:
+        return load_nb(ROOT / rel)
+    return json.loads(_git("show", f"{rev}:{rel}").decode("utf-8"))
@@ -310 +328,2 @@ def forward_report(rev=None):
-    """Ссылки вперёд по корпусу (INV-3): (список пар (X, Y), список нарушений без маркера)."""
+    """Ссылки вперёд по корпусу (INV-3): (список пар (X, Y), список нарушений без маркера).
+    Корпус — _corpus_at(rev): на историческом коммите П7 отсутствует и в корпус не попадает."""
@@ -311,0 +331 @@ def forward_report(rev=None):
+    corpus_rev = _corpus_at(rev)
@@ -313 +333,3 @@ def forward_report(rev=None):
-        nb = _nb_at(num, rev)
+        if num not in corpus_rev:
+            continue
+        nb = _nb_at(corpus_rev[num], rev)
@@ -319 +341 @@ def forward_report(rev=None):
-                if y == num or y not in POS or num not in POS:
+                if y == num or y not in POS or num not in POS or y not in corpus_rev:
@@ -419,0 +442,4 @@ def _numbering_rows():
+# П7 создан в B07a (ADR 0008): у него нет старого номера, карта старых номеров его не содержит.
+NEW_AFTER_B03 = {"П7"}
+
+
@@ -421 +447,2 @@ def test_inv_5_numbering_table_has_21_rows_and_old_numbers():
-    """INV-5: docs/NUMBERING.md — таблица из 21 строки; «Старый номер» совпадает с эталоном."""
+    """INV-5: docs/NUMBERING.md — таблица из 21 строки (корпус минус занятия, созданные после B03:
+    NEW_AFTER_B03); «Старый номер» совпадает с эталоном."""
@@ -425,2 +452,3 @@ def test_inv_5_numbering_table_has_21_rows_and_old_numbers():
-    assert set(got) == set(CORPUS), f"«Номер сейчас» {sorted(got)} != корпус {sorted(CORPUS)}"
-    mismatch = {n: (got[n], OLD_NUMBER_EXPECTED[n]) for n in CORPUS if got[n] != OLD_NUMBER_EXPECTED[n]}
+    assert set(got) == set(CORPUS) - NEW_AFTER_B03, f"«Номер сейчас» {sorted(got)} != корпус без {NEW_AFTER_B03}"
+    mismatch = {n: (got[n], OLD_NUMBER_EXPECTED[n]) for n in set(CORPUS) - NEW_AFTER_B03
+                if got[n] != OLD_NUMBER_EXPECTED[n]}
diff --git a/tests/test_B08.py b/tests/test_B08.py
index 187038e..f26c4d2 100644
--- a/tests/test_B08.py
+++ b/tests/test_B08.py
@@ -32 +32,6 @@ LECTURES = [f"{i:02d}" for i in range(1, 18)]
-SEMINARS = ["П1", "П2", "П3", "П4"]
+# Охват B08 (аудит E1, спека B08): 21 занятие до появления П7.
+B08_SEMINARS = ["П1", "П2", "П3", "П4"]
+B08_NUMS = LECTURES + B08_SEMINARS
+# П7 создан в B07a (ADR 0008): часы — по паспорту (3 ч, поблочный тайминг), в таблице E1 его нет.
+NEW_AFTER_B08 = ["П7"]
+SEMINARS = B08_SEMINARS + NEW_AFTER_B08
@@ -33,0 +39 @@ ALL_NUMS = LECTURES + SEMINARS
+CANON_EXTRA = {"П7": 3.0}  # ADR 0008 D2; B07a
@@ -57,0 +64,3 @@ ALLOWED_ROOT = {
+# Учётные файлы DoD (CLAUDE.md §6, tests/README.md): тесты и отчёты задачи B08 — разрешены (B08 INV-6a
+# ослаблен только по учёту DoD; проверка файлов курса, сайта, reviews и лекций — без изменений).
+DOD_ACCOUNTING = [r"tests/.+\.py", r"tests/README\.md", r"reports/[^/]+-B08\.md"]
@@ -161 +170 @@ def audit_rows():
-        if len(cells) >= 3 and cells[0] in ALL_NUMS:
+        if len(cells) >= 3 and cells[0] in B08_NUMS:
@@ -241,0 +251,2 @@ def commit_allowed(path):
+    if any(re.fullmatch(p, path) for p in DOD_ACCOUNTING):
+        return True
@@ -254,0 +266 @@ def test_inv_1_corpus_and_audit_cover_21_items():
+    """Корпус — 22 занятия (с П7, B07a); таблица E1 и OLD — прежние 21 занятие (охват B08)."""
@@ -256,2 +268,2 @@ def test_inv_1_corpus_and_audit_cover_21_items():
-    assert sorted(audit_rows()) == sorted(ALL_NUMS), f"таблица E1: {sorted(audit_rows())}"
-    assert sorted(OLD) == sorted(ALL_NUMS)
+    assert sorted(audit_rows()) == sorted(B08_NUMS), f"таблица E1: {sorted(audit_rows())}"
+    assert sorted(OLD) == sorted(B08_NUMS)
@@ -260 +272 @@ def test_inv_1_corpus_and_audit_cover_21_items():
-@pytest.mark.parametrize("num", ALL_NUMS)
+@pytest.mark.parametrize("num", B08_NUMS)
@@ -283 +295,2 @@ def test_inv_1_hours_recomputed_from_audit_rule(num):
-def test_inv_2_plan_p5_p7_stay_1_5():
+def test_inv_2_plan_p5_p6_stay_1_5_and_p7_three():
+    """П5, П6 — планируемые, остаются 1.5 ч. П7 (B07a, ADR 0008 D2) — 3 ч по паспорту."""
@@ -285 +298 @@ def test_inv_2_plan_p5_p7_stay_1_5():
-    for num in ("П5", "П6", "П7"):
+    for num in ("П5", "П6"):
@@ -287,0 +301 @@ def test_inv_2_plan_p5_p7_stay_1_5():
+    assert float(rows["П7"]["Время (ч)"]) == 3.0, f"I.П7: {rows['П7']['Время (ч)']}"
@@ -292 +306 @@ def test_inv_2_hours_same_in_all_places(num):
-    canonical = spec_canon_table()[num]
+    canonical = {**spec_canon_table(), **CANON_EXTRA}[num]
@@ -333,2 +347,2 @@ def test_inv_3a_plan_itog_literals_equal_table_sums():
-    assert itog["Практический блок"] == "7 занятий · 17.5 ч", itog["Практический блок"]
-    assert itog["Итого"] == "24 занятия · 64.25 ч", itog["Итого"]
+    assert itog["Практический блок"] == "7 занятий · 19 ч", itog["Практический блок"]
+    assert itog["Итого"] == "24 занятия · 65.75 ч", itog["Итого"]
@@ -336,2 +350,2 @@ def test_inv_3a_plan_itog_literals_equal_table_sums():
-    assert pr == (7, pytest.approx(17.5, abs=EPS))
-    assert tot == (24, pytest.approx(64.25, abs=EPS))
+    assert pr == (7, pytest.approx(19.0, abs=EPS))
+    assert tot == (24, pytest.approx(65.75, abs=EPS))
@@ -342 +356 @@ def test_inv_3b_objem_single_line_four_pairs():
-    assert pairs == [("21", "59.75"), ("17", "46.75"), ("4", "13"), ("24", "64.25")], pairs
+    assert pairs == [("22", "62.75"), ("17", "46.75"), ("5", "16"), ("24", "65.75")], pairs
@@ -364,2 +378,2 @@ def test_inv_3b_objem_pairs_equal_table_sums():
-    assert itog == "24 занятия · 64.25 ч"
-    assert got[3] == (24, pytest.approx(64.25, abs=EPS))
+    assert itog == "24 занятия · 65.75 ч"
+    assert got[3] == (24, pytest.approx(65.75, abs=EPS))
@@ -452 +466 @@ def test_inv_6a_b08_commits_touch_only_allowed_files():
-@pytest.mark.parametrize("num", ALL_NUMS)
+@pytest.mark.parametrize("num", B08_NUMS)
@@ -453,0 +468 @@ def test_inv_6b_passport_unchanged_except_time(num):
+    """Паспорт сравнивается с BASE (14de535), где П7 ещё не существовало, — поэтому только B08_NUMS."""
diff --git a/tests/test_meta_structure.py b/tests/test_meta_structure.py
index b18f6e3..9986f0f 100644
--- a/tests/test_meta_structure.py
+++ b/tests/test_meta_structure.py
@@ -15,0 +16,2 @@ LESSON_RE = re.compile(r"^(\d{2}|П\d+)\. ")
+# Зарезервированные номера семинаров (ADR 0004, «Планируемые места»; ADR 0008 — П7 создан).
+RESERVED_SEMINARS = {"П5", "П6"}
@@ -53 +55,5 @@ def test_meta_1_structure_numbering():
-    expected_sem = [f"П{i}" for i in range(1, len(seminars) + 1)]
+    # Пропуск номеров допускается только для зарезервированных в ADR 0004 («Планируемые места»)
+    # и ADR 0008: П5 (M5), П6 (M6). П7 создан в B07a и стоит после П4 без пропуска по существу.
+    # Любой другой пропуск — дефект.
+    max_n = max(int(s[1:]) for s in seminars)
+    expected_sem = [f"П{i}" for i in range(1, max_n + 1) if f"П{i}" not in RESERVED_SEMINARS]
@@ -55 +61 @@ def test_meta_1_structure_numbering():
-        f"семинары не непрерывны: {seminars}"
+        f"семинары не непрерывны (кроме зарезервированных {sorted(RESERVED_SEMINARS)}): {seminars}"
```

## Часть 2. `tests/test_B07a.py` — по инвариантам

Родитель: `927b452` (родитель WIP `7503666`). Итог по родителю — см. ниже.

### INV-1: структурный: файлы П7 существуют, суммарный размер csv ≤ 15 МБ (спека: 15 МБ); csv лежат в git.
- Тест: `tests/test_B07a.py::test_inv_1_files_exist_and_csv_total_le_15mb`
- Статус: PASS
- Тест: `tests/test_B07a.py::test_inv_1_csv_tracked_in_git`
- Статус: PASS
- Код теста `test_inv_1_files_exist_and_csv_total_le_15mb`:
```python
def test_inv_1_files_exist_and_csv_total_le_15mb():
    """INV-1: README, practice.ipynb, generate_data.py и три csv существуют; csv суммарно ≤ 15 МБ."""
    required = [README_P7, NB_PATH, GEN] + [DATA / n for n in CSV_NAMES]
    missing = [str(p.relative_to(ROOT)) for p in required if not p.is_file()]
    assert not missing, f"нет файлов: {missing}"
    total = sum((DATA / n).stat().st_size for n in CSV_NAMES)
    assert total <= 15_000_000, f"суммарный размер csv {total} байт > 15 МБ"
```
- Код теста `test_inv_1_csv_tracked_in_git`:
```python
def test_inv_1_csv_tracked_in_git():
    """Спека, «Требуемый результат» (прецедент П2–П4): csv лежат в git рядом с генератором."""
    tracked = set(_git("ls-files", "--", f"{COURSE_DIR_NAME}/П7. Финальный кейс/data/").splitlines())
    not_tracked = [n for n in CSV_NAMES
                   if f"{COURSE_DIR_NAME}/П7. Финальный кейс/data/{n}" not in tracked]
    assert not not_tracked, f"csv не в git: {not_tracked}"
```
- Лог:
```
$ pytest tests/test_B07a.py::test_inv_1_files_exist_and_csv_total_le_15mb -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_1_files_exist_and_csv_total_le_15mb PASSED

============================== 1 passed in 0.02s ===============================

$ pytest tests/test_B07a.py::test_inv_1_csv_tracked_in_git -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_1_csv_tracked_in_git PASSED

============================== 1 passed in 0.02s ===============================

```

### INV-2: исполняемость: `python -I data/generate_data.py --out <tmp>` → код 0, три файла побайтно равны закоммиченным csv (детерминизм, C1–C5 внутри генератора).
- Тест: `tests/test_B07a.py::test_inv_2_generator_exit0_and_output_bytes_equal_committed`
- Статус: PASS
- Тест: `tests/test_B07a.py::test_inv_2_seed_int_and_randomness_only_via_default_rng`
- Статус: PASS
- Тест: `tests/test_B07a.py::test_inv_2_import_of_generator_writes_no_data_files`
- Статус: PASS
- Код теста `test_inv_2_generator_exit0_and_output_bytes_equal_committed`:
```python
def test_inv_2_generator_exit0_and_output_bytes_equal_committed(tmp_path):
    """INV-2: python -I generate_data.py --out <tmp> → код 0; три файла побайтно равны закоммиченным."""
    out = tmp_path / "out"
    r = _run_gen(out)
    assert r.returncode == 0, f"код {r.returncode}\nstderr: {r.stderr[-2000:]}"
    diffs = {}
    for n in CSV_NAMES:
        new, old = (out / n).read_bytes(), (DATA / n).read_bytes()
        if new != old:
            first = next((i for i, (a, b) in enumerate(zip(new, old)) if a != b), min(len(new), len(old)))
            diffs[n] = f"len {len(new)} vs {len(old)}, первое различие на байте {first}"
    assert not diffs, f"побайтное различие с закоммиченными csv: {diffs}"
```
- Код теста `test_inv_2_seed_int_and_randomness_only_via_default_rng`:
```python
def test_inv_2_seed_int_and_randomness_only_via_default_rng():
    """INV-2 (спека, «Данные»): SEED — int-константа модуля; случайность — только через default_rng(SEED)
    (legacy np.random.* и модуль random не используются)."""
    tree = ast.parse(GEN.read_text(encoding="utf-8"))
    seed_vals = [n.value for n in tree.body if isinstance(n, ast.Assign)
                 and any(isinstance(t, ast.Name) and t.id == "SEED" for t in n.targets)]
    assert len(seed_vals) == 1 and isinstance(seed_vals[0], ast.Constant) \
        and isinstance(seed_vals[0].value, int), f"SEED: {seed_vals}"
    calls = [ast.unparse(n.func) for n in ast.walk(tree) if isinstance(n, ast.Call)]
    legacy = [c for c in calls if c.startswith(("np.random.", "numpy.random."))
              and not c.endswith("default_rng")]
    assert not legacy, f"legacy-вызовы случайности: {legacy}"
    imports = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    assert "random" not in imports, "модуль random импортирован"
    assert any(c.endswith("default_rng") for c in calls), "нет вызова default_rng"
```
- Код теста `test_inv_2_import_of_generator_writes_no_data_files`:
```python
def test_inv_2_import_of_generator_writes_no_data_files(tmp_path):
    """INV-2 (спека, «Данные»): импорт модуля не пишет файлов (генерация под __main__)."""
    d = tmp_path / "gen"
    d.mkdir()
    shutil.copy(GEN, d / "generate_data.py")
    r = subprocess.run([sys.executable, "-I", "-c",
                        "import sys; sys.path.insert(0, sys.argv[1]); import generate_data",
                        str(d)], cwd=str(tmp_path), capture_output=True, encoding="utf-8", timeout=300)
    assert r.returncode == 0, r.stderr[-1500:]
    names = {p.name for p in d.iterdir()}
    assert not (names & set(CSV_NAMES)), f"при импорте записаны данные: {names}"
    assert names <= {"generate_data.py", "__pycache__"}, f"лишние файлы после импорта: {names}"
```
- Лог:
```
$ pytest tests/test_B07a.py::test_inv_2_generator_exit0_and_output_bytes_equal_committed -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_2_generator_exit0_and_output_bytes_equal_committed PASSED

============================== 1 passed in 3.08s ===============================

$ pytest tests/test_B07a.py::test_inv_2_seed_int_and_randomness_only_via_default_rng -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_2_seed_int_and_randomness_only_via_default_rng PASSED

============================== 1 passed in 0.04s ===============================

$ pytest tests/test_B07a.py::test_inv_2_import_of_generator_writes_no_data_files -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_2_import_of_generator_writes_no_data_files PASSED

============================== 1 passed in 1.67s ===============================

```

### INV-3: исполняемость: code-ячейки, склеенные по порядку (строки с %/! выкинуты), исполняются в .venv-tests/bin/python, cwd = папка П7, MPLBACKEND=Agg, таймаут 600 с, код 0; импорты ⊂ {numpy, pandas, scipy, statsmodels, matplotlib, seaborn, stdlib}. Дополнительно по заданию пользователя: полное исполнение ноутбука через nbclient БЕЗ MPLBACKEND.
- Тест: `tests/test_B07a.py::test_inv_3_code_imports_within_allowed_set`
- Статус: PASS
- Код теста `test_inv_3_code_imports_within_allowed_set`:
```python
def test_inv_3_code_imports_within_allowed_set():
    """INV-3: импорты code-ячеек ⊂ {numpy, pandas, scipy, statsmodels, matplotlib, seaborn, stdlib}."""
    tree = ast.parse(_code_concat(load_nb()))
    tops = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            tops |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            tops.add(node.module.split(".")[0])
    bad = sorted(tops - ALLOWED_IMPORTS)
    assert not bad, f"импорты вне разрешённого набора: {bad}"
```
- Лог:
```
$ pytest tests/test_B07a.py::test_inv_3_code_imports_within_allowed_set -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_3_code_imports_within_allowed_set PASSED

============================== 1 passed in 0.04s ===============================

```

### INV-3A: исполняемость: code-ячейки, склеенные по порядку (строки с %/! выкинуты), исполняются в .venv-tests/bin/python, cwd = папка П7, MPLBACKEND=Agg, таймаут 600 с, код 0; импорты ⊂ {numpy, pandas, scipy, statsmodels, matplotlib, seaborn, stdlib}. Дополнительно по заданию пользователя: полное исполнение ноутбука через nbclient БЕЗ MPLBACKEND.
- Тест: `tests/test_B07a.py::test_inv_3a_concatenated_code_cells_run_with_agg_backend`
- Статус: PASS
- Код теста `test_inv_3a_concatenated_code_cells_run_with_agg_backend`:
```python
@pytest.mark.slow
def test_inv_3a_concatenated_code_cells_run_with_agg_backend(tmp_path):
    """INV-3a (спека): склейка code-ячеек исполняется в .venv-tests/bin/python, cwd = папка П7,
    MPLBACKEND=Agg, код 0 (таймаут 600 с)."""
    assert VENV_PY.exists(), f"нет {VENV_PY}: создайте .venv-tests (CLAUDE.md §8)"
    script = tmp_path / "concat_p7.py"
    script.write_text(_code_concat(load_nb()), encoding="utf-8")
    env = dict(os.environ, MPLBACKEND="Agg")
    r = subprocess.run([str(VENV_PY), str(script)], cwd=str(P7), env=env,
                       capture_output=True, encoding="utf-8", timeout=600)
    assert r.returncode == 0, f"код {r.returncode}\nstderr: {r.stderr[-3000:]}"
```
- Лог:
```
$ pytest tests/test_B07a.py::test_inv_3a_concatenated_code_cells_run_with_agg_backend -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_3a_concatenated_code_cells_run_with_agg_backend PASSED

============================== 1 passed in 4.31s ===============================

```

### INV-3B: исполняемость: code-ячейки, склеенные по порядку (строки с %/! выкинуты), исполняются в .venv-tests/bin/python, cwd = папка П7, MPLBACKEND=Agg, таймаут 600 с, код 0; импорты ⊂ {numpy, pandas, scipy, statsmodels, matplotlib, seaborn, stdlib}. Дополнительно по заданию пользователя: полное исполнение ноутбука через nbclient БЕЗ MPLBACKEND.
- Тест: `tests/test_B07a.py::test_inv_3b_full_notebook_executes_without_mplbackend`
- Статус: PASS
- Код теста `test_inv_3b_full_notebook_executes_without_mplbackend`:
```python
@pytest.mark.slow
def test_inv_3b_full_notebook_executes_without_mplbackend():
    """INV-3b (исполнение целиком, без MPLBACKEND=Agg): ноутбук выполняется сверху вниз в nbclient
    (ядро python3 из .venv-tests), ошибок нет, assert-ячейки проходят. Вывод не записывается в репозиторий.
    Парсинг — json; nbformat используется только для передачи в nbclient внутри дочернего процесса."""
    assert VENV_PY.exists(), f"нет {VENV_PY}"
    env = {k: v for k, v in os.environ.items() if k != "MPLBACKEND"}
    r = subprocess.run([str(VENV_PY), "-c", CHILD_EXEC, str(NB_PATH), str(P7)], cwd=str(P7),
                       env=env, capture_output=True, encoding="utf-8", timeout=900)
    assert r.returncode == 0 and "EXEC_OK" in r.stdout, (
        f"код {r.returncode}\nstdout: {r.stdout[-1500:]}\nstderr: {r.stderr[-3000:]}")
    m = re.search(r"EXEC_OK cells=(\d+) errors=(\d+)", r.stdout)
    assert m and m.group(2) == "0", f"ошибки в ячейках: {r.stdout[-500:]}"
```
- Лог:
```
$ pytest tests/test_B07a.py::test_inv_3b_full_notebook_executes_without_mplbackend -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_3b_full_notebook_executes_without_mplbackend PASSED

============================== 1 passed in 5.79s ===============================

```

### INV-4: структурный: заголовки `## 1.`…`## 8.` ровно по одному разу по возрастанию; в разделах 1, 3, 4, 5, 6, 7 тройка «# ВАШ КОД → решение (# @title, tags solution) → assert».
- Тест: `tests/test_B07a.py::test_inv_4_headings_1_to_8_once_ascending_with_titles`
- Статус: PASS
- Тест: `tests/test_B07a.py::test_inv_4_section_has_task_solution_assert_triple[1]`
- Статус: PASS
- Тест: `tests/test_B07a.py::test_inv_4_section_has_task_solution_assert_triple[3]`
- Статус: PASS
- Тест: `tests/test_B07a.py::test_inv_4_section_has_task_solution_assert_triple[4]`
- Статус: PASS
- Тест: `tests/test_B07a.py::test_inv_4_section_has_task_solution_assert_triple[5]`
- Статус: PASS
- Тест: `tests/test_B07a.py::test_inv_4_section_has_task_solution_assert_triple[6]`
- Статус: PASS
- Тест: `tests/test_B07a.py::test_inv_4_section_has_task_solution_assert_triple[7]`
- Статус: PASS
- Тест: `tests/test_B07a.py::test_inv_4_task_raises_only_inside_function[1]`
- Статус: PASS
- Тест: `tests/test_B07a.py::test_inv_4_task_raises_only_inside_function[3]`
- Статус: PASS
- Тест: `tests/test_B07a.py::test_inv_4_task_raises_only_inside_function[4]`
- Статус: PASS
- Тест: `tests/test_B07a.py::test_inv_4_task_raises_only_inside_function[5]`
- Статус: PASS
- Тест: `tests/test_B07a.py::test_inv_4_task_raises_only_inside_function[6]`
- Статус: PASS
- Тест: `tests/test_B07a.py::test_inv_4_task_raises_only_inside_function[7]`
- Статус: PASS
- Тест: `tests/test_B07a.py::test_inv_4_section8_only_heading_and_one_task_no_service_marks`
- Статус: PASS
- Код теста `test_inv_4_headings_1_to_8_once_ascending_with_titles`:
```python
def test_inv_4_headings_1_to_8_once_ascending_with_titles():
    """INV-4: «## n.» для n = 1…8 встречаются ровно по одному разу, по возрастанию, с названиями спеки."""
    nb = load_nb()
    nums = []
    titles = {}
    for c in md_cells(nb):
        for line in src(c).splitlines():
            m = re.match(r"^## (\d+)\. (.*)$", line)
            if m:
                nums.append(int(m.group(1)))
                titles[int(m.group(1))] = m.group(2).strip()
    assert nums == list(range(1, 9)), f"порядок заголовков «## n.»: {nums}"
    assert titles == HEADINGS, f"названия: {titles}"
```
- Код теста `test_inv_4_section_has_task_solution_assert_triple`:
```python
@pytest.mark.parametrize("n", TRIPLE_SECTIONS)
def test_inv_4_section_has_task_solution_assert_triple(n):
    """INV-4: в разделе n есть тройка: ячейка с «# ВАШ КОД» → решение (первая строка — TITLE_LINE,
    тег solution, cellView form, source_hidden) → ячейка с assert. Все задания раздела — тройки."""
    nb = load_nb()
    cells = nb["cells"]
    idx = _sections(cells)[n]
    tasks = [i for i in idx if cells[i]["cell_type"] == "code" and TASK_MARK in src(cells[i])]
    assert tasks, f"раздел {n}: нет ячеек с «{TASK_MARK}»"
    problems = []
    for i in tasks:
        if i + 2 >= len(cells):
            problems.append(f"ячейка {i}: нет двух следующих ячеек")
            continue
        sol, chk = cells[i + 1], cells[i + 2]
        if not src(sol).startswith(TITLE_LINE):
            problems.append(f"ячейка {i+1}: первая строка не «{TITLE_LINE}»")
        if "solution" not in sol.get("metadata", {}).get("tags", []):
            problems.append(f"ячейка {i+1}: нет тега solution")
        md = sol.get("metadata", {})
        if md.get("cellView") != "form" or md.get("jupyter", {}).get("source_hidden") is not True:
            problems.append(f"ячейка {i+1}: нет cellView=form / jupyter.source_hidden=true")
        if not re.search(r"^assert\b", src(chk), re.M):
            problems.append(f"ячейка {i+2}: нет assert")
    assert not problems, f"раздел {n}: " + "; ".join(problems)
```
- Код теста `test_inv_4_task_raises_only_inside_function`:
```python
@pytest.mark.parametrize("n", TRIPLE_SECTIONS)
def test_inv_4_task_raises_only_inside_function(n):
    """INV-4 (спека, «Задания»): в заготовке raise NotImplementedError внутри функции; на уровне модуля
    заготовка не бросает."""
    cells = load_nb()["cells"]
    tasks = [src(cells[i]) for i in _sections(cells)[n]
             if cells[i]["cell_type"] == "code" and TASK_MARK in src(cells[i])]
    for t in tasks:
        tree = ast.parse(t)
        top_raise = [s for s in tree.body if isinstance(s, ast.Raise)]
        inside = any(isinstance(x, ast.Raise) and ast.unparse(x.exc) == "NotImplementedError"
                     for f in tree.body if isinstance(f, ast.FunctionDef) for x in ast.walk(f))
        assert not top_raise, "raise на уровне модуля в заготовке"
        assert inside, "в заготовке нет raise NotImplementedError внутри функции"
```
- Код теста `test_inv_4_section8_only_heading_and_one_task_no_service_marks`:
```python
def test_inv_4_section8_only_heading_and_one_task_no_service_marks():
    """INV-4 / B07a раздел 8: только заголовок и задание «Напишите решение…»; служебных пометок нет."""
    cells = load_nb()["cells"]
    idx = list(_sections(cells)[8])
    texts = [src(cells[i]) for i in idx]
    assert len(idx) == 2 and texts[0].startswith("## 8. Письменное решение"), texts
    assert texts[1].strip() == "Напишите решение для продакта (не больше 1 страницы).", texts[1]
    whole = "\n".join(src(c) for c in cells).casefold()
    for mark in ["todo", "b07b", "наполняется"]:
        assert mark not in whole, f"служебная пометка «{mark}» в ноутбуке"
```
- Лог:
```
$ pytest tests/test_B07a.py::test_inv_4_headings_1_to_8_once_ascending_with_titles -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_4_headings_1_to_8_once_ascending_with_titles PASSED

============================== 1 passed in 0.03s ===============================

$ pytest tests/test_B07a.py::test_inv_4_section_has_task_solution_assert_triple[1] -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_4_section_has_task_solution_assert_triple[1] PASSED

============================== 1 passed in 0.02s ===============================

$ pytest tests/test_B07a.py::test_inv_4_section_has_task_solution_assert_triple[3] -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_4_section_has_task_solution_assert_triple[3] PASSED

============================== 1 passed in 0.03s ===============================

$ pytest tests/test_B07a.py::test_inv_4_section_has_task_solution_assert_triple[4] -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_4_section_has_task_solution_assert_triple[4] PASSED

============================== 1 passed in 0.03s ===============================

$ pytest tests/test_B07a.py::test_inv_4_section_has_task_solution_assert_triple[5] -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_4_section_has_task_solution_assert_triple[5] PASSED

============================== 1 passed in 0.03s ===============================

$ pytest tests/test_B07a.py::test_inv_4_section_has_task_solution_assert_triple[6] -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_4_section_has_task_solution_assert_triple[6] PASSED

============================== 1 passed in 0.02s ===============================

$ pytest tests/test_B07a.py::test_inv_4_section_has_task_solution_assert_triple[7] -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_4_section_has_task_solution_assert_triple[7] PASSED

============================== 1 passed in 0.02s ===============================

$ pytest tests/test_B07a.py::test_inv_4_task_raises_only_inside_function[1] -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_4_task_raises_only_inside_function[1] PASSED

============================== 1 passed in 0.03s ===============================

$ pytest tests/test_B07a.py::test_inv_4_task_raises_only_inside_function[3] -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_4_task_raises_only_inside_function[3] PASSED

============================== 1 passed in 0.03s ===============================

$ pytest tests/test_B07a.py::test_inv_4_task_raises_only_inside_function[4] -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_4_task_raises_only_inside_function[4] PASSED

============================== 1 passed in 0.04s ===============================

$ pytest tests/test_B07a.py::test_inv_4_task_raises_only_inside_function[5] -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_4_task_raises_only_inside_function[5] PASSED

============================== 1 passed in 0.03s ===============================

$ pytest tests/test_B07a.py::test_inv_4_task_raises_only_inside_function[6] -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_4_task_raises_only_inside_function[6] PASSED

============================== 1 passed in 0.02s ===============================

$ pytest tests/test_B07a.py::test_inv_4_task_raises_only_inside_function[7] -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_4_task_raises_only_inside_function[7] PASSED

============================== 1 passed in 0.02s ===============================

$ pytest tests/test_B07a.py::test_inv_4_section8_only_heading_and_one_task_no_service_marks -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_4_section8_only_heading_and_one_task_no_service_marks PASSED

============================== 1 passed in 0.02s ===============================

```

### INV-5: контентный: числа с десятичной точкой/запятой или %/п.п. в markdown ⊂ {5%, 80%, 0.3 п.п., 0.05, 14, 3} ∪ выводы stream/execute_result; у всех ячеек-проверок есть выводы.
- Тест: `tests/test_B07a.py::test_inv_5_markdown_numbers_are_plan_params_or_in_outputs`
- Статус: PASS
- Тест: `tests/test_B07a.py::test_inv_5_checking_cells_have_outputs`
- Статус: PASS
- Код теста `test_inv_5_markdown_numbers_are_plan_params_or_in_outputs`:
```python
def test_inv_5_markdown_numbers_are_plan_params_or_in_outputs():
    """INV-5: каждое число с десятичной точкой/запятой или с %/п.п. в markdown входит в список
    параметров плана {5%, 80%, 0.3 п.п., 0.05, 14, 3} или встречается в stream/execute_result-выводах."""
    nb = load_nb()
    tokens = sorted(set(extract_md_numbers(_md_text_all(nb))))
    outs = _outputs_text(nb)
    missing = []
    for tok in tokens:
        if tok in PLAN_PARAMS:
            continue
        core = tok.replace("п.п.", "").rstrip("%")
        if not re.search(rf"(?<![\d.]){re.escape(core)}(?!\d)(?!\.\d)", outs):
            missing.append(tok)
    print(f"\nчисел в markdown: {len(tokens)}: {tokens}")
    assert not missing, f"числа в markdown без подтверждения выводом: {missing}"
```
- Код теста `test_inv_5_checking_cells_have_outputs`:
```python
def test_inv_5_checking_cells_have_outputs():
    """INV-5: у всех ячеек-проверок (с assert или с «# Проверка») есть выводы."""
    nb = load_nb()
    checks = [c for c in code_cells(nb) if re.search(r"^assert\b", src(c), re.M) or src(c).startswith("# Проверка")]
    assert len(checks) >= 7, f"ячеек-проверок {len(checks)}, ожидалось ≥ 7"
    empty = [src(c).splitlines()[0] for c in checks if not c.get("outputs")]
    assert not empty, f"ячейки-проверки без выводов: {empty}"
```
- Лог:
```
$ pytest tests/test_B07a.py::test_inv_5_markdown_numbers_are_plan_params_or_in_outputs -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_5_markdown_numbers_are_plan_params_or_in_outputs 
чисел в markdown: 38: ['0.0', '0.001', '0.010', '0.043', '0.04п.п.', '0.05', '0.117', '0.237', '0.24п.п.', '0.288', '0.317', '0.3п.п.', '0.458', '0.507', '0.57п.п.', '0.83', '0.91', '1.0', '2.8%', '20.2', '20.6', '24.4', '39.4', '4.6%', '42.0%', '44%', '45%', '5%', '5.1', '5.2', '55.4%', '63.1', '69.5', '73.7', '74.5', '80%', '90%', '95%']
PASSED

============================== 1 passed in 0.03s ===============================

$ pytest tests/test_B07a.py::test_inv_5_checking_cells_have_outputs -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_5_checking_cells_have_outputs PASSED

============================== 1 passed in 0.03s ===============================

```

### INV-6: структурный: паспорт README П7 = ожидаемой строке; README курса и PLAN.md: П7 — 3 ч, опоры, ✅; шапка ноутбука с 3 ч и опорами; M7 = «16 → 17 → П7»; «Объём» и «Итог» равны суммам таблиц.
- Тест: `tests/test_B07a.py::test_inv_6_readme_p7_passport_exact_and_h1`
- Статус: PASS
- Тест: `tests/test_B07a.py::test_inv_6_course_readme_row_and_m7_order`
- Статус: PASS
- Тест: `tests/test_B07a.py::test_inv_6_plan_row_m7_and_itog`
- Статус: PASS
- Тест: `tests/test_B07a.py::test_inv_6_notebook_header_has_3h_and_deps`
- Статус: PASS
- Тест: `tests/test_B07a.py::test_inv_6_objem_literal_and_sums_equal_course_table`
- Статус: PASS
- Тест: `tests/test_B07a.py::test_inv_6_adr_0004_p7_moved_into_order_table`
- Статус: PASS
- Код теста `test_inv_6_readme_p7_passport_exact_and_h1`:
```python
def test_inv_6_readme_p7_passport_exact_and_h1():
    """INV-6: паспорт README П7 равен ожидаемой строке; H1 «# П7. Финальный кейс»."""
    lines = README_P7.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "# П7. Финальный кейс", lines[0]
    passports = [l for l in lines if l.startswith("> **Курс:**")]
    assert passports == [PASSPORT], passports
```
- Код теста `test_inv_6_course_readme_row_and_m7_order`:
```python
def test_inv_6_course_readme_row_and_m7_order():
    """INV-6: строка П7 в README курса: «| П7 | Финальный кейс | 3 | 02, 03, 04, 05, 06, П2 | ✅ |»;
    M7 = «16 → 17 → П7»."""
    lines = [l.strip() for l in COURSE_README.read_text(encoding="utf-8").splitlines()]
    assert "| П7 | Финальный кейс | 3 | 02, 03, 04, 05, 06, П2 | ✅ |" in lines
    assert "16 → 17 → П7" in lines
```
- Код теста `test_inv_6_plan_row_m7_and_itog`:
```python
def test_inv_6_plan_row_m7_and_itog():
    """INV-6: PLAN.md — строка I.П7 (время 3, опоры, данные, ✅), M7 = «16 → 17 → П7», «Итог»: практика
    7 занятий · 19 ч, итого 24 занятия · 65.75 ч."""
    text = PLAN.read_text(encoding="utf-8")
    rows = [l for l in text.splitlines() if l.startswith("| I.П7 |")]
    assert len(rows) == 1, rows
    cells = [c.strip() for c in rows[0].strip().strip("|").split("|")]
    assert cells[3] == "3", f"время: {cells[3]}"
    assert [x.strip() for x in cells[4].split(",")] == ["I.02", "I.03", "I.04", "I.05", "I.06", "I.П2"], cells[4]
    for name in CSV_NAMES:
        assert f"`{name}`" in cells[5], f"нет данных {name}: {cells[5]}"
    assert "✅" in cells[6], cells[6]
    assert "16 → 17 → П7" in text.splitlines()
    assert "| Практический блок | 7 занятий · 19 ч |" in text
    assert "24 занятия · 65.75 ч" in text
```
- Код теста `test_inv_6_notebook_header_has_3h_and_deps`:
```python
def test_inv_6_notebook_header_has_3h_and_deps():
    """INV-6: первая markdown-ячейка ноутбука содержит паспорт (3 ч и опоры)."""
    nb = load_nb()
    first = [c for c in md_cells(nb)][0]
    assert PASSPORT in src(first), "в шапке ноутбука нет паспорта с 3 ч и опорами"
```
- Код теста `test_inv_6_objem_literal_and_sums_equal_course_table`:
```python
def test_inv_6_objem_literal_and_sums_equal_course_table():
    """INV-6: строка «Объём» равна суммам таблиц README курса (22 занятия, 62.75 ч; 17 лекций;
    5 семинаров; с планируемыми — 24 занятия, 65.75 ч)."""
    lines = [l for l in COURSE_README.read_text(encoding="utf-8").splitlines() if l.startswith("**Объём:**")]
    assert lines == ["**Объём:** 22 занятия · 62.75 ч (17 лекций · 46.75 ч, 5 семинаров · 16 ч); "
                     "с двумя планируемыми семинарами — 24 занятия · 65.75 ч."], lines
    hours = {}
    header = None
    for l in COURSE_README.read_text(encoding="utf-8").splitlines():
        if not l.startswith("|"):
            continue
        cells = [c.strip() for c in l.strip().strip("|").split("|")]
        if cells and cells[0] == "№":
            header = cells
        elif header and cells and re.fullmatch(r"\d\d|П\d", cells[0]) and "Время (ч)" in header:
            hours[cells[0]] = float(cells[header.index("Время (ч)")])
    assert len(hours) == 22, sorted(hours)
    assert abs(sum(hours.values()) - 62.75) < 1e-9, sum(hours.values())
    lec = [v for k, v in hours.items() if k.isdigit()]
    assert len(lec) == 17 and abs(sum(lec) - 46.75) < 1e-9
    assert abs(sum(v for k, v in hours.items() if k.startswith("П")) - 16) < 1e-9
```
- Код теста `test_inv_6_adr_0004_p7_moved_into_order_table`:
```python
def test_inv_6_adr_0004_p7_moved_into_order_table():
    """INV-6: ADR 0004 — в таблице порядка M7 = «16 → 17 → П7»; в «Планируемых местах» (буллеты) П7 нет."""
    text = ADR4.read_text(encoding="utf-8")
    assert "| M7 | Культура экспериментов | 16 → 17 → П7 |" in text
    sec = text.split("### Планируемые места", 1)[1].split("\n### ", 1)[0]
    bullets = [l for l in sec.splitlines() if l.startswith("- ")]
    assert not any("П7" in b for b in bullets), bullets
```
- Лог:
```
$ pytest tests/test_B07a.py::test_inv_6_readme_p7_passport_exact_and_h1 -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_6_readme_p7_passport_exact_and_h1 PASSED

============================== 1 passed in 0.02s ===============================

$ pytest tests/test_B07a.py::test_inv_6_course_readme_row_and_m7_order -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_6_course_readme_row_and_m7_order PASSED

============================== 1 passed in 0.02s ===============================

$ pytest tests/test_B07a.py::test_inv_6_plan_row_m7_and_itog -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_6_plan_row_m7_and_itog PASSED

============================== 1 passed in 0.02s ===============================

$ pytest tests/test_B07a.py::test_inv_6_notebook_header_has_3h_and_deps -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_6_notebook_header_has_3h_and_deps PASSED

============================== 1 passed in 0.03s ===============================

$ pytest tests/test_B07a.py::test_inv_6_objem_literal_and_sums_equal_course_table -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_6_objem_literal_and_sums_equal_course_table PASSED

============================== 1 passed in 0.02s ===============================

$ pytest tests/test_B07a.py::test_inv_6_adr_0004_p7_moved_into_order_table -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_6_adr_0004_p7_moved_into_order_table PASSED

============================== 1 passed in 0.02s ===============================

```

### INV-7: контентный: ссылка на папку лекции 04 по ADR 0002 D3; фраза «незначимый тест на вред не доказывает отсутствие вреда»; нет «незначимо, значит безопасно» (детектор B04).
- Тест: `tests/test_B07a.py::test_inv_7_link_to_lecture_04_folder_adr0002_d3`
- Статус: PASS
- Тест: `tests/test_B07a.py::test_inv_7_guardrail_phrase_present_and_no_safe_claim`
- Статус: PASS
- Тест: `tests/test_B07a.py::test_inv_7_b04_detector_finds_no_violations_in_p7`
- Статус: PASS
- Код теста `test_inv_7_link_to_lecture_04_folder_adr0002_d3`:
```python
def test_inv_7_link_to_lecture_04_folder_adr0002_d3():
    """INV-7: ссылка на папку лекции 04 — ровно по ADR 0002 D3: RAW_PREFIX + quote(путь папки от корня)."""
    folders = [d for d in COURSE.iterdir() if d.is_dir() and d.name.startswith("04. ")]
    assert len(folders) == 1, folders
    expected = RAW_PREFIX + quote(f"{COURSE_DIR_NAME}/{folders[0].name}")
    urls = re.findall(r"\]\((https://github\.com/[^)\s]+)\)", _p7_md())
    assert expected in urls, f"ожидалась ссылка {expected}; найдено: {urls}"
    for u in urls:
        if "Hypothesis-Testing-Course/tree/main/" in u:
            path = unquote(u.split("tree/main/", 1)[1])
            assert u == RAW_PREFIX + quote(path), f"ссылка не по D3 (quote): {u}"
            assert not path.endswith(".ipynb"), f"ссылка на файл, а не папку: {path}"
```
- Код теста `test_inv_7_guardrail_phrase_present_and_no_safe_claim`:
```python
def test_inv_7_guardrail_phrase_present_and_no_safe_claim():
    """INV-7: есть фраза «незначимый тест на вред не доказывает отсутствие вреда»;
    нет «незначимо, значит безопасно» (в любой форме детектора B04)."""
    norm = " ".join(_p7_md().split()).casefold()
    assert "незначимый тест на вред не доказывает отсутствие вреда" in norm
    bad = re.findall(r"незначим\w*[^.!?\n]{0,30}значит\s+безопасн\w*", norm)
    assert not bad, bad
```
- Код теста `test_inv_7_b04_detector_finds_no_violations_in_p7`:
```python
def test_inv_7_b04_detector_finds_no_violations_in_p7():
    """INV-7: детектор B04 INV-1 (R1/R2) не находит нарушений в единицах П7."""
    import test_B04 as b4  # детектор B04 (tests/test_B04.py)
    assert NB_PATH.is_file(), "П7 не существует: детектор должен был бы просмотреть её единицы"
    viol = [v for v in b4._violations(None) if v[0] == "П7"]
    assert not viol, viol
```
- Лог:
```
$ pytest tests/test_B07a.py::test_inv_7_link_to_lecture_04_folder_adr0002_d3 -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_7_link_to_lecture_04_folder_adr0002_d3 PASSED

============================== 1 passed in 0.03s ===============================

$ pytest tests/test_B07a.py::test_inv_7_guardrail_phrase_present_and_no_safe_claim -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_7_guardrail_phrase_present_and_no_safe_claim PASSED

============================== 1 passed in 0.02s ===============================

$ pytest tests/test_B07a.py::test_inv_7_b04_detector_finds_no_violations_in_p7 -v -s
============================= test session starts ==============================
collecting ... collected 1 item

tests/test_B07a.py::test_inv_7_b04_detector_finds_no_violations_in_p7 PASSED

============================== 1 passed in 0.67s ===============================

```

## Родитель и WIP (проверка, что тесты B07a падают на родителе)

| Ревизия | Не-slow (31) | Slow (2) |
|---|---|---|
| `927b452` — родитель WIP `7503666`, П7 не существует | 31 failed (все) | 2 failed (нет ноутбука / файла) |
| `7503666` — WIP B07a | 31 passed | 2 passed |
| рабочее дерево: HEAD `dd4b9d4` + тесты B07a (тестовый файл не менялся после проверки) | 31 passed | 2 passed |

Тесты на родителе падают по существу: «нет файла», «нет ссылки», «нет разделов» и т. д. Тест детектора B04 (`test_inv_7_b04_detector_finds_no_violations_in_p7`) на родителе тоже падает: в нём добавлена проверка, что П7 существует, иначе он был бы проходным на отсутствующем занятии. Вывод: тесты различают родитель и реализацию, но **не различают WIP `7503666` от финального `dd4b9d4`** — финальные правки (`dd4b9d4`: перевыполнение ноутбука, переименование переменной в генераторе) не меняют проверяемых инвариантов.

В WIP-коммите `7503666` тест `test_inv_1_csv_tracked_in_git` проходит в клоне с `.git`; в архиве без `.git` он падает по технической причине (нет репозитория), поэтому клон с `.git` — единственно корректный способ.

## Непокрытые инварианты

Все инварианты INV-1…INV-7 из `specs/B07a.md` покрыты тестами. Непокрытыми остаются:
- **Формулировки раздела «Математическая корректность»** (не инварианты, а требования текста): «ДИ без «с 95% вероятностью»», «CUPED не меняет Δ, запрещена фраза «без CUPED эффекта нет»», «оговорка о границах вывода A/A», «допущение о ρ назвать». Проверяются только через INV-5/INV-7 частично (фраза про незначимый тест на вред). Для полного покрытия нужен отдельный контентный инвариант со списком фраз и запрещённых формулировок.
- **Численная корректность результатов** (правильность Welch, CUPED, NI-формулы): тесты проверяют, что числа в markdown совпадают с выводами ячеек (INV-5), но не пересчитывают сами формулы независимо. Пересчёт требует независимого эталона; сейчас его нет в спеке.
- **Ссылки GitHub и `DATA_URL`** (`raw.githubusercontent.com`): не проверяются по сети (тесты без сети); проверяется только форма URL по ADR 0002 D3.
- **Качество задания** (пойдёт ли слушатель по заготовке, понятность текста): вне машинной проверки.

## Полный лог прогона

Прогон `tests/test_B07a.py -v` (все 33 элемента, включая `slow`):

```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 33 items

tests/test_B07a.py::test_inv_1_files_exist_and_csv_total_le_15mb PASSED  [  3%]
tests/test_B07a.py::test_inv_1_csv_tracked_in_git PASSED                 [  6%]
tests/test_B07a.py::test_inv_2_generator_exit0_and_output_bytes_equal_committed PASSED [  9%]
tests/test_B07a.py::test_inv_2_seed_int_and_randomness_only_via_default_rng PASSED [ 12%]
tests/test_B07a.py::test_inv_2_import_of_generator_writes_no_data_files PASSED [ 15%]
tests/test_B07a.py::test_inv_3_code_imports_within_allowed_set PASSED    [ 18%]
tests/test_B07a.py::test_inv_3a_concatenated_code_cells_run_with_agg_backend PASSED [ 21%]
tests/test_B07a.py::test_inv_3b_full_notebook_executes_without_mplbackend PASSED [ 24%]
tests/test_B07a.py::test_inv_4_headings_1_to_8_once_ascending_with_titles PASSED [ 27%]
tests/test_B07a.py::test_inv_4_section_has_task_solution_assert_triple[1] PASSED [ 30%]
tests/test_B07a.py::test_inv_4_section_has_task_solution_assert_triple[3] PASSED [ 33%]
tests/test_B07a.py::test_inv_4_section_has_task_solution_assert_triple[4] PASSED [ 36%]
tests/test_B07a.py::test_inv_4_section_has_task_solution_assert_triple[5] PASSED [ 39%]
tests/test_B07a.py::test_inv_4_section_has_task_solution_assert_triple[6] PASSED [ 42%]
tests/test_B07a.py::test_inv_4_section_has_task_solution_assert_triple[7] PASSED [ 45%]
tests/test_B07a.py::test_inv_4_task_raises_only_inside_function[1] PASSED [ 48%]
tests/test_B07a.py::test_inv_4_task_raises_only_inside_function[3] PASSED [ 51%]
tests/test_B07a.py::test_inv_4_task_raises_only_inside_function[4] PASSED [ 54%]
tests/test_B07a.py::test_inv_4_task_raises_only_inside_function[5] PASSED [ 57%]
tests/test_B07a.py::test_inv_4_task_raises_only_inside_function[6] PASSED [ 60%]
tests/test_B07a.py::test_inv_4_task_raises_only_inside_function[7] PASSED [ 63%]
tests/test_B07a.py::test_inv_4_section8_only_heading_and_one_task_no_service_marks PASSED [ 66%]
tests/test_B07a.py::test_inv_5_markdown_numbers_are_plan_params_or_in_outputs PASSED [ 69%]
tests/test_B07a.py::test_inv_5_checking_cells_have_outputs PASSED        [ 72%]
tests/test_B07a.py::test_inv_6_readme_p7_passport_exact_and_h1 PASSED    [ 75%]
tests/test_B07a.py::test_inv_6_course_readme_row_and_m7_order PASSED     [ 78%]
tests/test_B07a.py::test_inv_6_plan_row_m7_and_itog PASSED               [ 81%]
tests/test_B07a.py::test_inv_6_notebook_header_has_3h_and_deps PASSED    [ 84%]
tests/test_B07a.py::test_inv_6_objem_literal_and_sums_equal_course_table PASSED [ 87%]
tests/test_B07a.py::test_inv_6_adr_0004_p7_moved_into_order_table PASSED [ 90%]
tests/test_B07a.py::test_inv_7_link_to_lecture_04_folder_adr0002_d3 PASSED [ 93%]
tests/test_B07a.py::test_inv_7_guardrail_phrase_present_and_no_safe_claim PASSED [ 96%]
tests/test_B07a.py::test_inv_7_b04_detector_finds_no_violations_in_p7 PASSED [100%]

============================= 33 passed in 15.89s ==============================
```

Набор `tests/ -q -m "not slow"` (после правок): `840 passed, 2 skipped, 9 deselected in 96.75s`.

Исходные падения до правок (`dd4b9d4`, те же команды): `22 failed, 782 passed, 2 skipped, 7 deselected in 94.18s`.

## Вердикт

ALL_PASS: 7 из 7 инвариантов B07a покрыты тестами, все проходят на HEAD, на родителе падают. Часть 1 — 22 ожидания обновлены (смена состояния или дефект теста, см. пункты 1.1–1.6), ослаблений нет, кроме явно перечисленных в «Решения тестера» (п. 1.3 `NEW_AFTER_B03`, п. 1.5 `B08_NUMS`, п. 1.6 `RESERVED_SEMINARS`). Решения, которые требуют оценки ревьюера: `docs/NUMBERING.md` без П7 и исключение `NEW_AFTER_B03`; `test_inv_3b` выполняет ноутбук без MPLBACKEND, а `test_inv_3a` — с ним.

## Круг 2 (по `reports/reviewer-B07a.md`, FAIL круга 1)

Коммит кодера круга 2: `5f436c7` (строка П7 в `docs/NUMBERING.md`, assert по сырым данным в ячейке 7 задания 1). Тесты B07a и B03 не завязаны на префиксы коммитов, поэтому «B07a: круг 2» на их результаты не влияет; проверки пересчитаны на текущем HEAD.

### К2.1 `tests/test_B03.py` (INV-5 карты номеров) — убрано исключение `NEW_AFTER_B03`

- Тип: **смена состояния по ревью** (не ослабление). Исключение `NEW_AFTER_B03 = {"П7"}` снято.
- Ожидания: 22 строки данных; набор «Номер сейчас» = корпус (22); `OLD_NUMBER_EXPECTED` += `"П7": "—"`; позиции 1…22; модуль и папка П7 проверяются наравне с остальными (M7, 22).
- Переименовано: `test_inv_5_numbering_table_has_21_rows_and_old_numbers` → `test_inv_5_numbering_table_has_22_rows_and_old_numbers`.
- Статус: до круга 2 — PASS с исключением; после — PASS без исключения (`3 passed` на inv_5).

Diff `tests/test_B03.py` круга 2:
```diff
diff --git a/tests/test_B03.py b/tests/test_B03.py
index 977453d..947f018 100644
--- a/tests/test_B03.py
+++ b/tests/test_B03.py
@@ -36,19 +36,19 @@ ORDER_EXPECTED = [
     ("M4", "Последовательные дизайны", ["09", "10", "П4"]),
     ("M5", "Сложные единицы рандомизации", ["11", "12", "П3"]),
     ("M6", "Байес, бандиты, ранжирование", ["13", "14", "15"]),
-    ("M7", "Культура экспериментов", ["16", "17"]),
+    ("M7", "Культура экспериментов", ["16", "17", "П7"]),  # П7 — B07a, ADR 0008 (последний в M7)
 ]
 FLAT_EXPECTED = [n for _, _, nums in ORDER_EXPECTED for n in nums]
 POS = {num: i + 1 for i, num in enumerate(FLAT_EXPECTED)}
 MODULE_OF = {num: mod for mod, _, nums in ORDER_EXPECTED for num in nums}
-SEMINARS = ["П1", "П2", "П3", "П4"]
+SEMINARS = ["П1", "П2", "П3", "П4", "П7"]
 
 # Эталон «старый номер» из specs/B03.md (INV-5), 10 — «—».
 OLD_NUMBER_EXPECTED = {
     "01": "1.01", "02": "1.02", "04": "1.03", "05": "1.04", "06": "1.05", "07": "1.06",
     "08": "1.07", "03": "1.08", "09": "2.01", "10": "—", "11": "2.02", "12": "2.03",
     "13": "2.04", "14": "2.05", "15": "2.06", "16": "3.01", "17": "3.02",
-    "П1": "1.П1", "П2": "1.П2", "П3": "1.П3", "П4": "2.П1",
+    "П1": "1.П1", "П2": "1.П2", "П3": "1.П3", "П4": "2.П1", "П7": "—",
 }
 
 # Эталон зависимостей из INV-4 (сейчас): П1 {01,02}; П2 {02,04,П1}; П3 {02,05}; П4 {04,07,09,П2}.
@@ -57,6 +57,7 @@ DEPS_EXPECTED = {
     "П2": {"02", "04", "П1"},
     "П3": {"02", "05"},
     "П4": {"04", "07", "09", "П2"},
+    "П7": {"02", "03", "04", "05", "06", "П2"},  # B07a, ADR 0008 D1
 }
 
 # Известные ссылки вперёд из specs/B03.md (раздел «Ссылки вперёд в ноутбуках»).
@@ -179,8 +180,8 @@ def test_inv_1_plan_matches_readme():
 
 
 def test_inv_1_sequence_is_permutation_of_corpus():
-    """INV-1: конкатенация номеров — перестановка 21 номера корпуса, без повторов."""
-    assert len(CORPUS) == 21, f"в корпусе {len(CORPUS)} папок, ожидалось 21: {sorted(CORPUS)}"
+    """INV-1: конкатенация номеров — перестановка 22 номеров корпуса (с П7, B07a), без повторов."""
+    assert len(CORPUS) == 22, f"в корпусе {len(CORPUS)} папок, ожидалось 22: {sorted(CORPUS)}"
     flat = [n for _, _, nums in order_from(parse_order_section(read_text(COURSE_README))) for n in nums]
     assert len(flat) == len(set(flat)), f"повторы в порядке: {flat}"
     assert sorted(flat) == sorted(CORPUS), f"порядок {sorted(flat)} != корпус {sorted(CORPUS)}"
@@ -227,7 +228,8 @@ def test_inv_2_seminar_last_and_at_most_one_per_module():
 
 def test_inv_2_lecture_follows_each_seminar_and_none_after_15():
     """INV-2: за каждым семинаром (кроме последнего элемента порядка) следует лекция;
-    ни один семинар не стоит после 15."""
+    после 15 стоит только финальный семинар П7 (ADR 0004 «Планируемые места», ADR 0008 D1);
+    никакой другой семинар после 15 не допускается и П7 обязан быть последним элементом порядка."""
     parsed = order_from(parse_order_section(read_text(COURSE_README)))
     flat = [n for _, _, nums in parsed for n in nums]
     problems = []
@@ -239,7 +241,7 @@ def test_inv_2_lecture_follows_each_seminar_and_none_after_15():
     pos15 = flat.index("15") + 1
     late = [n for n in flat if n.startswith("П") and flat.index(n) + 1 > pos15]
     assert not problems, "\n".join(problems)
-    assert not late, f"семинары после 15: {late}"
+    assert late == ["П7"] and flat[-1] == "П7", f"семинары после 15 (допустим только финальный П7): {late}, последний: {flat[-1]}"
 
 
 # ---------- INV-3 ----------
@@ -299,24 +301,44 @@ def find_forward_candidates(cell_md, own):
     return found
 
 
-def _nb_at(num, rev=None):
-    """Ноутбук занятия: из рабочего дерева (rev=None) или `git show <rev>:path`."""
+def _corpus_at(rev=None):
+    """num -> путь ноутбука (относительно ROOT). rev=None: рабочее дерево; иначе — дерево коммита
+    (`git ls-tree`), чтобы исторический коммит проверялся на своём корпусе, а не на текущем."""
     if rev is None:
-        return load_nb(notebook_path(num))
-    return json.loads(_git("show", f"{rev}:{notebook_path(num).relative_to(ROOT).as_posix()}").decode("utf-8"))
+        return {n: notebook_path(n).relative_to(ROOT).as_posix() for n in ALL_NUMS}
+    files = _git("ls-tree", "-r", "--name-only", rev, "--", COURSE_DIR_NAME + "/").decode("utf-8").splitlines()
+    out = {}
+    for f in files:
+        parts = f.split("/")
+        if len(parts) == 3 and parts[2] in ("lecture.ipynb", "practice.ipynb"):
+            m = DIR_RE.match(parts[1] + ". ")
+            if m:
+                out[m.group(1)] = f
+    return out
+
+
+def _nb_at(rel, rev=None):
+    """Ноутбук по относительному пути: из рабочего дерева (rev=None) или `git show <rev>:path`."""
+    if rev is None:
+        return load_nb(ROOT / rel)
+    return json.loads(_git("show", f"{rev}:{rel}").decode("utf-8"))
 
 
 def forward_report(rev=None):
-    """Ссылки вперёд по корпусу (INV-3): (список пар (X, Y), список нарушений без маркера)."""
+    """Ссылки вперёд по корпусу (INV-3): (список пар (X, Y), список нарушений без маркера).
+    Корпус — _corpus_at(rev): на историческом коммите П7 отсутствует и в корпус не попадает."""
     forward, failures = [], []
+    corpus_rev = _corpus_at(rev)
     for num in ALL_NUMS:
-        nb = _nb_at(num, rev)
+        if num not in corpus_rev:
+            continue
+        nb = _nb_at(corpus_rev[num], rev)
         for ci, cell in enumerate(nb["cells"]):
             if cell.get("cell_type") != "markdown":
                 continue
             text = cell_text(cell)
             for end, (y, start) in sorted(find_forward_candidates(text, num).items()):
-                if y == num or y not in POS or num not in POS:
+                if y == num or y not in POS or num not in POS or y not in corpus_rev:
                     continue
                 if POS[y] <= POS[num]:
                     continue
@@ -417,13 +439,15 @@ def _numbering_rows():
     return rows
 
 
-def test_inv_5_numbering_table_has_21_rows_and_old_numbers():
-    """INV-5: docs/NUMBERING.md — таблица из 21 строки; «Старый номер» совпадает с эталоном."""
+def test_inv_5_numbering_table_has_22_rows_and_old_numbers():
+    """INV-5 (круг 2, по ревью B07a): docs/NUMBERING.md — таблица из 22 строк, набор «Номер сейчас»
+    равен корпусу (включая П7); «Старый номер» совпадает с эталоном (у П7 — «—»)."""
     rows = _numbering_rows()
-    assert len(rows) == 21, f"строк данных {len(rows)}, ожидалось 21"
+    assert len(rows) == 22, f"строк данных {len(rows)}, ожидалось 22"
     got = {r[1]: r[0] for r in rows}
     assert set(got) == set(CORPUS), f"«Номер сейчас» {sorted(got)} != корпус {sorted(CORPUS)}"
-    mismatch = {n: (got[n], OLD_NUMBER_EXPECTED[n]) for n in CORPUS if got[n] != OLD_NUMBER_EXPECTED[n]}
+    mismatch = {n: (got[n], OLD_NUMBER_EXPECTED[n]) for n in CORPUS
+                if got[n] != OLD_NUMBER_EXPECTED[n]}
     assert not mismatch, f"«Старый номер» расходится с эталоном (факт, эталон): {mismatch}"
 
 
@@ -448,8 +472,8 @@ def test_inv_5_module_position_folder_and_order():
         if not (COURSE / folder_name).is_dir():
             problems.append(f"{num}: папки «{folder_name}» нет")
         positions.append(int(pos))
-    assert positions == sorted(positions) and positions == list(range(1, 22)), (
-        f"позиции не 1…21 по возрастанию: {positions}"
+    assert positions == sorted(positions) and positions == list(range(1, 23)), (
+        f"позиции не 1…22 по возрастанию: {positions}"
     )
     assert not problems, "\n".join(problems)
```

### К2.2 `tests/test_B07a.py` — INV-6 (карта покрывает корпус)

Новый тест `test_inv_6_numbering_map_covers_corpus_22_rows`: 22 строки, «Номер сейчас» = корпус, папки совпадают, позиции 1…22, П7 = `—` / M7 / 22 / папка.

```python
def test_inv_6_numbering_map_covers_corpus_22_rows():
    """INV-6 (круг 2): docs/NUMBERING.md содержит 22 строки; «Номер сейчас» — весь корпус Курса I
    (включая П7); П7 стоит в M7 на позиции 22 со старым номером «—» и папкой «П7. Финальный кейс»."""
    lines = NUMBERING.read_text(encoding="utf-8").splitlines()
    h = lines.index(NUM_HEADER)
    rows = []
    for line in lines[h + 2:]:
        if not line.startswith("|"):
            break
        rows.append([c.strip() for c in line.strip().strip("|").split("|")])
    assert len(rows) == 22, f"строк данных {len(rows)}, ожидалось 22"
    corpus_nums = {}
    for d in COURSE.iterdir():
        m = re.match(r"^(\d\d|П\d)\. ", d.name)
        if d.is_dir() and m:
            corpus_nums[m.group(1)] = d.name
    assert len(corpus_nums) == 22, sorted(corpus_nums)
    got = {r[1]: r for r in rows}
    assert set(got) == set(corpus_nums), f"«Номер сейчас» {sorted(got)} != корпус {sorted(corpus_nums)}"
    bad_folder = [n for n, r in got.items() if r[4].strip("`") != corpus_nums[n]]
    assert not bad_folder, f"папка не совпадает с корпусом: {bad_folder}"
    assert [int(r[3]) for r in rows] == list(range(1, 23)), [r[3] for r in rows]
    p7 = got["П7"]
    assert p7[0] == "—" and p7[2] == "M7" and p7[3] == "22" and p7[4] == "`П7. Финальный кейс`", p7
```

### К2.3 `tests/test_B07a.py` — INV-4 (ленивое решение задания 1)

Тест подставляет «ленивое» `clean_logs` (через `drop_duplicates("user_id")` без удаления пользователей в обеих группах) в ячейку с решением и запускает код setup-ячеек, этой функции и **ячейки-проверки задания 1 из ноутбука** (читается из `practice.ipynb`, не копируется). Ожидается AssertionError именно по сообщению «пользователи в обеих группах не удалены». Контрольный тест — тот же запуск с эталонным решением из ноутбука — должен пройти.

Ленивое решение (как в тесте):
```python
def clean_logs(assignments, events, start, end):
    # «ленивое» решение: не удаляет пользователей в обеих группах, оставляет первую строку назначения
    counts = {}
    is_bot = assignments["user_agent"].str.contains("bot", case=False)
    a = assignments[~is_bot].drop_duplicates("user_id").reset_index(drop=True)
    e = events.drop_duplicates()
    ts = pd.to_datetime(e["ts"])
    e = e[(ts >= start) & (ts < end)]
    e = e[e["user_id"].isin(a["user_id"])].reset_index(drop=True)
    return a, e, counts
```

```python
def test_inv_4_task1_check_rejects_lazy_clean_logs(tmp_path):
    """INV-4 (круг 2): «ленивое» clean_logs (drop_duplicates без удаления пользователей в обеих группах)
    подставляется вместо решения; ячейка-проверка задания 1 обязана дать AssertionError именно по
    пользователям в обеих группах."""
    assert VENV_PY.exists(), f"нет {VENV_PY}"
    r = _run_task1_check(LAZY_CLEAN_LOGS, tmp_path, "lazy_check.py")
    assert r.returncode != 0, "проверка задания 1 приняла ленивое решение"
    assert "AssertionError" in r.stderr and "пользователи в обеих группах не удалены" in r.stderr, (
        f"упала не та проверка:\n{r.stderr[-1500:]}")
```

```python
def test_inv_4_task1_check_accepts_reference_solution(tmp_path):
    """INV-4 (контроль к предыдущему тесту): эталонное решение из ячейки-решения проходит ту же проверку."""
    assert VENV_PY.exists(), f"нет {VENV_PY}"
    _, solution, _ = _task1_parts()
    r = _run_task1_check(solution, tmp_path, "ref_check.py")
    assert r.returncode == 0, f"эталонное решение не прошло проверку:\n{r.stderr[-1500:]}"
```

Лог (`pytest <id> -v -s`, все 4 теста круга 2):
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 4 items

tests/test_B07a.py::test_inv_6_numbering_map_covers_corpus_22_rows PASSED
tests/test_B07a.py::test_inv_4_task1_check_rejects_lazy_clean_logs PASSED
tests/test_B07a.py::test_inv_4_task1_check_accepts_reference_solution PASSED
tests/test_B03.py::test_inv_5_numbering_table_has_22_rows_and_old_numbers PASSED

============================== 4 passed in 5.61s ===============================
```

### К2.4 Прогоны после круга 2

- `pytest tests/ -q -m "not slow"`: **843 passed, 2 skipped, 9 deselected, 0 failed** (103.89 s).
- `pytest tests/test_B07a.py -m slow -v`: `test_inv_3a` PASSED, `test_inv_3b` PASSED (ноутбук 5f436c7 исполнен целиком, ошибок нет).
- Сводка первого раздела: инвариантов 7, тестов B07a — 36 элементов (2 slow), все PASS на HEAD.

### К2.5 Итог круга 2
Вердикт тестера: **ALL_PASS**. Оба пункта ревью (карта номеров и проверка очистки в обеих группах) закрыты тестами; исключение `NEW_AFTER_B03` удалено.
