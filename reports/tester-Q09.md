> Отчёт перенесён форманом из текстового ответа тестера (тестеру запрещено писать файлы отчётов).

# Тест-отчёт Q09

## Сводка
- Инвариантов в спеке: 7 (INV-1…INV-7, спека с ревизией 1)
- Покрыто тестами: 7 из 7 (INV-7 — сборка сайта и логика «падающих не больше»; см. ниже)
- Прошло / упало на REV (`a1eb61e`, `tests/test_Q09.py`): 42 / 0
- Детектор на BASE (`Q09_REV=a1eb61e^`): 28 прошли / 14 упали. Все 14 падений ожидаемы: они приходятся на INV-1, INV-2, INV-3 и INV-6 на 02/П7 и на шаблон 05/12/П3/П4
- Полный прогон `pytest tests/ -q -m "not slow"`: 2291 passed, 2 skipped, 48 deselected, 0 failed (2644 с)
- Вердикт тестера: ALL_PASS. Оговорки перечислены в конце отчёта

Файлы: тест — `/root/Hypothesis-Testing-Course/tests/test_Q09.py`; строка в `/root/Hypothesis-Testing-Course/tests/README.md` добавлена перед строкой Q07 (строка Q07 не тронута). Отчёт записан текстом, файл `reports/tester-Q09.md` не создавался. Ничего не закоммичено.

Логи (в scratchpad):
- `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q09/run1_test_Q09.log` — прогон на REV
- `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q09/run2_detector_base.log` — детектор на BASE
- `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q09/run3_full_not_slow.log` — полный прогон

Предварительные факты, которые проверены перед тестами (скрипты в том же каталоге, `explore*.py`):
- Маркеры стоят там, где указано в спеке: в 02 индекс 57 между `iGIwYXzdEJtL` и `--ELfN5-UO55`; в П7 индекс 29 между `cell-028` и `cell-029`.
- Формат полей: в 02 (`nbformat_minor` 0) верхнего `id` нет, в П7 (5) есть.
- H по правилу test_B15a для 02 (21 заголовок) и П7 (9 заголовков) совпадает с парами README.
- Доля 02 по регулярке ревизии 1: 92842/164416 = 0.5647 (ADR пишет 0.565).
- П7, блоки `cell-000`: 30+15+25+15 = 85 и 20+25+20+30 = 95.

---

### INV-1: структура разреза (шесть занятий, соседи, поля, отсутствие в прочих ноутбуках)
- Тесты:
  - `test_inv_1_break_cell_in_place[02|П7|05|12|П3|П4]`
  - `test_inv_1_two_pair_set_from_hours_canon_at_rev`
  - `test_inv_1_no_break_cell_elsewhere`
  - `test_inv_1_detector_base_02_and_p7_have_no_break_cell`
- Статус: PASS (9 из 9 на REV)
- Ключевой фрагмент:
```python
@pytest.mark.parametrize("key", list(X))
def test_inv_1_break_cell_in_place(key):
    errs = _inv1_errors(REV, key)   # ровно одна ячейка с маркером; markdown; верхний id ⇔ minor ≥ 5;
    assert errs == [], f"{key} на {REV}: {errs}"  # соседи (02, П7 по id); первая строка после разреза == X
```
  Множество PAIRS==2 берётся из `tests/hours_canon.py@REV` через `ast`. Поиск по `git ls-tree`: вне шести занятий маркеров нет.
- Лог:
```
tests/test_Q09.py::test_inv_1_break_cell_in_place[02] PASSED
tests/test_Q09.py::test_inv_1_break_cell_in_place[\u041f7] PASSED
tests/test_Q09.py::test_inv_1_break_cell_in_place[05] PASSED
tests/test_Q09.py::test_inv_1_break_cell_in_place[12] PASSED
tests/test_Q09.py::test_inv_1_break_cell_in_place[\u041f3] PASSED
tests/test_Q09.py::test_inv_1_break_cell_in_place[\u041f4] PASSED
tests/test_Q09.py::test_inv_1_two_pair_set_from_hours_canon_at_rev PASSED
tests/test_Q09.py::test_inv_1_no_break_cell_elsewhere PASSED
tests/test_Q09.py::test_inv_1_detector_base_02_and_p7_have_no_break_cell PASSED
```
- Детектор на BASE (`a1eb61e^`):
  - `test_inv_1_break_cell_in_place[02]` FAILED: `02 на a1eb61e^: ['ячеек с маркером b15-session-break: 0, ожидалась 1']`
  - `test_inv_1_break_cell_in_place[П7]` FAILED: та же причина
  - 05/12/П3/П4 PASSED: маркер уже стоял на BASE, правка только текста (проверяет INV-2)
  - `test_inv_1_no_break_cell_elsewhere` PASSED, `test_inv_1_detector_base_02_and_p7_have_no_break_cell` PASSED

### INV-2: текст шести ячеек разреза
- Тесты:
  - `test_inv_2_source_matches_template[02|П7|05|12|П3|П4]`
  - `test_inv_2_six_texts_equal_after_x_substitution`
  - `test_inv_2_detector_base_05_12_p3_p4_template_fails`
- Статус: PASS (8 из 8 на REV)
- Ключевой фрагмент:
```python
def _inv2_errors(rev, key):
    ...
    if s != TEMPLATE.format(X=X[key]): errs.append("source не равен шаблону с подстановкой X")
    if "выделите эту ячейку" not in s: errs.append("нет подстроки «выделите эту ячейку»")
    if "Выполнить предшествующие" in s: errs.append("есть устаревшая подстрока «Выполнить предшествующие»")
```
  Шаблон хранится в тесте литералом (строки спеки, `\n` без хвостового перевода).
- Лог:
```
tests/test_Q09.py::test_inv_2_source_matches_template[02] PASSED
tests/test_Q09.py::test_inv_2_source_matches_template[\u041f7] PASSED
tests/test_Q09.py::test_inv_2_source_matches_template[05] PASSED
tests/test_Q09.py::test_inv_2_source_matches_template[12] PASSED
tests/test_Q09.py::test_inv_2_source_matches_template[\u041f3] PASSED
tests/test_Q09.py::test_inv_2_source_matches_template[\u041f4] PASSED
tests/test_Q09.py::test_inv_2_six_texts_equal_after_x_substitution PASSED
tests/test_Q09.py::test_inv_2_detector_base_05_12_p3_p4_template_fails PASSED
```
- Детектор на BASE:
  - 05 FAILED: `['source не равен шаблону с подстановкой X', 'нет подстроки «выделите эту ячейку»', 'есть устаревшая подстрока «Выполнить предшествующие»']`. Аналогично 12, П3, П4
  - 02 и П7 FAILED: `ячеек с маркером b15-session-break: 0`
  - `test_inv_2_six_texts_equal_after_x_substitution` FAILED (нет маркера в 02)
  - `test_inv_2_detector_base_05_12_p3_p4_template_fails` PASSED: предикат находит старый текст во всех четырёх

### INV-3: раздел «## Две пары» в README 02 и П7
- Тесты:
  - `test_inv_3_readme_pairs_section[02|П7]`
  - `test_inv_3_detector_base_readme_fails[02|П7]`
- Статус: PASS (2 из 2 на REV; детекторы 2 из 2)
- Ключевой фрагмент:
```python
def _readme_errs(rev, key):
    # следующий «## » после «## Цели занятия» == «## Две пары»; ровно 2 непустые строки «- **Пара N:** »;
    # split("; ") == списки спеки; p1 + p2 == H (правило test_B15a); p2[0] == X
```
- Лог:
```
tests/test_Q09.py::test_inv_3_readme_pairs_section[02] PASSED
tests/test_Q09.py::test_inv_3_readme_pairs_section[\u041f7] PASSED
tests/test_Q09.py::test_inv_3_detector_base_readme_fails[02] PASSED
tests/test_Q09.py::test_inv_3_detector_base_readme_fails[\u041f7] PASSED
```
- Детектор на BASE: `test_inv_3_readme_pairs_section[02]` и `[П7]` FAILED (раздела нет). Сами детекторы PASSED, т. е. предикат на BASE возвращает ошибки.

### INV-4: регрессия «прочее побайтно как BASE»
- Тесты:
  - `test_inv_4_notebook_without_break_equals_base[02|П7]`: REV без ячейки разреза равен BASE как dict и по байтам `json.dumps(indent=k, ensure_ascii=False)+"\n"`
  - `test_inv_4_notebook_with_source_swapped_equals_base[05|12|П3|П4]`: source разреза заменён на source BASE, файл побайтно равен BASE
  - `test_inv_4_readme_only_inserts[02|П7]`: difflib, только `insert` с пустыми строками, `## Две пары` и `- **Пара `
  - `test_inv_4_readme_untouched_bytes[05|12|П3|П4]`
  - `test_inv_4_hours_canon_untouched_bytes`
- Статус: PASS (13 из 13 на REV)
- Ключевой фрагмент:
```python
rev_wo = {**rev, "cells": [c for c in rev["cells"] if not _has_break(c)]}
assert rev_wo == base
ks = [k for k in (1, 2) if _dumps(rev_wo, k) == base_raw]
assert ks, "json.dumps(indent=1|2) REV без разреза не воспроизводит байты BASE"
```
- Лог: 13 строк `PASSED` (полный список в `run1_test_Q09.log`), в т. ч.
```
tests/test_Q09.py::test_inv_4_notebook_without_break_equals_base[02] PASSED
tests/test_Q09.py::test_inv_4_notebook_with_source_swapped_equals_base[05] PASSED
tests/test_Q09.py::test_inv_4_readme_only_inserts[02] PASSED
tests/test_Q09.py::test_inv_4_hours_canon_untouched_bytes PASSED
```
- Детектор на BASE: все 13 PASSED. Это ожидаемо: на BASE REV-сравнение тривиально истинно (состояние «до задачи»). INV-4 не детектор и не обязан падать.

### INV-5: состав файлов коммитов Q09
- Тесты: `test_inv_5_files_within_whitelist`, `test_inv_5_notebooks_exactly_six`
- Статус: PASS (2 из 2)
- Ключевой фрагмент:
```python
union = set().union(*(_files_of(c) for c in TASK_COMMITS))
assert not sorted(union - allowed)
assert nbs == {_nb_path(REV, k) for k in X}
```
- Лог:
```
tests/test_Q09.py::test_inv_5_files_within_whitelist PASSED
tests/test_Q09.py::test_inv_5_notebooks_exactly_six PASSED
```
- Детектор на BASE: не применим, файлы коммитов не зависят от REV (проход на BASE тот же).

### INV-6: баланс пар 02 (ревизия 1: без base64) и П7 (85/95 мин)
- Тесты:
  - `test_inv_6_share_marker_unique_and_in_range`: доля ∈ [0.40; 0.60]
  - `test_inv_6_share_matches_adr`: ADR `**0.565**` ±0.01 от 0.5647; есть пометка «без встроенных base64-картинок»
  - `test_inv_6_p7_block_minutes_85_95_in_adr`
  - `test_inv_6_detector_base_02_marker_missing_fails`
  - `test_inv_6_info_adr_base64_figure_vs_spec_regex` (информационный, сверх спеки)
- Статус: PASS (4 из 4 обязательных; info — предупреждение)
- Ключевой фрагмент:
```python
B64 = re.compile(r"""data:[^)\s"']*;base64,[A-Za-z0-9+/=]+""")   # регулярка спеки, ревизия 1
...
pre = sum(n(c) for c in cells[:i]); tot = sum(n(c) for c in cells)   # ячейка разреза — только в знаменателе
assert 0.40 <= share <= 0.60
```
- Лог:
```
tests/test_Q09.py::test_inv_6_share_marker_unique_and_in_range PASSED
tests/test_Q09.py::test_inv_6_share_matches_adr PASSED
tests/test_Q09.py::test_inv_6_p7_block_minutes_85_95_in_adr PASSED
tests/test_Q09.py::test_inv_6_detector_base_02_marker_missing_fails PASSED
tests/test_Q09.py::test_inv_6_info_adr_base64_figure_vs_spec_regex PASSED
UserWarning: INFO: в ADR base64-символы 1 709 054, по регулярке спеки 1701521; доля 0.565 от этого не меняется
```
  Числа: pre 92842, tot 164416, доля 0.5647. Без регулярки (сырые символы) доля 0.2329 и она вне диапазона, поэтому ревизия 1 нужна.
- Детектор на BASE:
  - `test_inv_6_share_marker_unique_and_in_range` FAILED: `в 02 на a1eb61e^ ячеек с маркером b15-session-break: 0 — доля не считается`
  - `test_inv_6_share_matches_adr` FAILED (раздела «Решение (Q09)» на BASE нет)
  - `test_inv_6_p7_block_minutes_85_95_in_adr` FAILED (нет раздела ADR)
  - `test_inv_6_detector_base_02_marker_missing_fails` PASSED: на BASE `pytest.raises(AssertionError)` срабатывает

### INV-7: исполняемость
- Тесты: `test_inv_7_site_build_exit_zero`
- Статус: PASS. Вторая половина инварианта («падающих не больше, чем на BASE») подтверждена полным прогоном: на REV падений 0, а `0 ≤` числа падений на BASE при любом значении. Отдельный прогон BASE не понадобился.
- Ключевой фрагмент:
```python
r = subprocess.run([sys.executable, "site/build_site.py"], cwd=ROOT, capture_output=True, text=True, timeout=900, stdin=subprocess.DEVNULL)
assert r.returncode == 0, r.stderr[-2000:]
```
- Лог:
```
tests/test_Q09.py::test_inv_7_site_build_exit_zero PASSED
```
- Детектор на BASE: не применим (сборка сайта проверяется на рабочем дереве). Сборка прошла в прогоне на REV.

---

## Полный лог прогона (`tests/test_Q09.py`, REV = a1eb61e)
```
tests/test_Q09.py::test_inv_1_break_cell_in_place[02] PASSED
tests/test_Q09.py::test_inv_1_break_cell_in_place[\u041f7] PASSED
tests/test_Q09.py::test_inv_1_break_cell_in_place[05] PASSED
tests/test_Q09.py::test_inv_1_break_cell_in_place[12] PASSED
tests/test_Q09.py::test_inv_1_break_cell_in_place[\u041f3] PASSED
tests/test_Q09.py::test_inv_1_break_cell_in_place[\u041f4] PASSED
tests/test_Q09.py::test_inv_1_two_pair_set_from_hours_canon_at_rev PASSED
tests/test_Q09.py::test_inv_1_no_break_cell_elsewhere PASSED
tests/test_Q09.py::test_inv_1_detector_base_02_and_p7_have_no_break_cell PASSED
tests/test_Q09.py::test_inv_2_source_matches_template[02] PASSED
tests/test_Q09.py::test_inv_2_source_matches_template[\u041f7] PASSED
tests/test_Q09.py::test_inv_2_source_matches_template[05] PASSED
tests/test_Q09.py::test_inv_2_source_matches_template[12] PASSED
tests/test_Q09.py::test_inv_2_source_matches_template[\u041f3] PASSED
tests/test_Q09.py::test_inv_2_source_matches_template[\u041f4] PASSED
tests/test_Q09.py::test_inv_2_six_texts_equal_after_x_substitution PASSED
tests/test_Q09.py::test_inv_2_detector_base_05_12_p3_p4_template_fails PASSED
tests/test_Q09.py::test_inv_3_readme_pairs_section[02] PASSED
tests/test_Q09.py::test_inv_3_readme_pairs_section[\u041f7] PASSED
tests/test_Q09.py::test_inv_3_detector_base_readme_fails[02] PASSED
tests/test_Q09.py::test_inv_3_detector_base_readme_fails[\u041f7] PASSED
tests/test_Q09.py::test_inv_4_notebook_without_break_equals_base[02] PASSED
tests/test_Q09.py::test_inv_4_notebook_without_break_equals_base[\u041f7] PASSED
tests/test_Q09.py::test_inv_4_notebook_with_source_swapped_equals_base[05] PASSED
tests/test_Q09.py::test_inv_4_notebook_with_source_swapped_equals_base[12] PASSED
tests/test_Q09.py::test_inv_4_notebook_with_source_swapped_equals_base[\u041f3] PASSED
tests/test_Q09.py::test_inv_4_notebook_with_source_swapped_equals_base[\u041f4] PASSED
tests/test_Q09.py::test_inv_4_readme_only_inserts[02] PASSED
tests/test_Q09.py::test_inv_4_readme_only_inserts[\u041f7] PASSED
tests/test_Q09.py::test_inv_4_readme_untouched_bytes[05] PASSED
tests/test_Q09.py::test_inv_4_readme_untouched_bytes[12] PASSED
tests/test_Q09.py::test_inv_4_readme_untouched_bytes[\u041f3] PASSED
tests/test_Q09.py::test_inv_4_readme_untouched_bytes[\u041f4] PASSED
tests/test_Q09.py::test_inv_4_hours_canon_untouched_bytes PASSED
tests/test_Q09.py::test_inv_5_files_within_whitelist PASSED
tests/test_Q09.py::test_inv_5_notebooks_exactly_six PASSED
tests/test_Q09.py::test_inv_6_share_marker_unique_and_in_range PASSED
tests/test_Q09.py::test_inv_6_share_matches_adr PASSED
tests/test_Q09.py::test_inv_6_p7_block_minutes_85_95_in_adr PASSED
tests/test_Q09.py::test_inv_6_detector_base_02_marker_missing_fails PASSED
tests/test_Q09.py::test_inv_6_info_adr_base64_figure_vs_spec_regex PASSED
tests/test_Q09.py::test_inv_7_site_build_exit_zero PASSED
UserWarning: INFO: в ADR base64-символы 1 709 054, по регулярке спеки 1701521; доля 0.565 от этого не меняется
======================== 42 passed, 1 warning in 2.80s =========================
```

## Детектор на BASE (`Q09_REV=a1eb61e^ pytest tests/test_Q09.py -v`)
```
FAILED test_inv_1_break_cell_in_place[02] / [П7]              (ячеек с маркером 0)
FAILED test_inv_2_source_matches_template[02] / [П7]          (ячеек с маркером 0)
FAILED test_inv_2_source_matches_template[05|12|П3|П4]        (старый шаблон B15a)
FAILED test_inv_2_six_texts_equal_after_x_substitution        (нет маркера в 02)
FAILED test_inv_3_readme_pairs_section[02] / [П7]
FAILED test_inv_6_share_marker_unique_and_in_range
FAILED test_inv_6_share_matches_adr
FAILED test_inv_6_p7_block_minutes_85_95_in_adr
======================== 14 failed, 28 passed in 2.85s ========================
```
Детекторы (`*_detector_*`) на BASE прошли: они находят нарушения. INV-4 и INV-5 на BASE проходят по построению.

## Полный прогон (`.venv-tests/bin/pytest tests/ -q -m "not slow"`, рабочее дерево)
```
2291 passed, 2 skipped, 48 deselected, 37 warnings in 2644.13s (0:44:04)
```
- Падений нет. В том числе 42 теста `test_Q09.py` прошли.
- Предупреждения: одно от `test_Q09.py` (информационное, см. INV-6).
- Полный лог — `run3_full_not_slow.log` в scratchpad.

---

## Непокрытые инварианты и оговорки
1. **INV-7 — сравнение «падающих на BASE»** этим файлом не выполнялось (по инструкции был один полный прогон). Вывод из логики: на REV падений 0, значит условие «не больше, чем на BASE» выполнено при любом BASE. Отдельный прогон BASE для закрытия не нужен.
2. **Спека в коммите `a1eb61e` — до ревизии 1** (INV-6 там считает сырые символы, доля 0.233 и вне диапазона). В рабочем дереве `specs/Q09.md` уже с ревизией 1, и тесты написаны по ревизии. Ревизию надо закоммитить вместе с задачей, иначе спека и тесты разойдутся.
3. **Расхождение числа в ADR (информационно):** ADR пишет «1 709 054 из 1 865 937» base64-символов (считал кодер другой регуляркой). По регулярке спеки получается 1 701 521. Доля 0.565 от этого не меняется. Для точности ADR стоит поправить число; это решает кодер или ревьюер.
4. **Полный прогон шёл 44 минуты:** регрессионные тесты (test_B12bank и др.) запускают вложенные прогоны pytest, включая сборку сайта. Это наблюдение для форамана, на результат не влияет.
5. **Рабочее дерево во время прогона менялось:** другие агенты коммитили свои задачи (появлялись `specs/B22.md`, `specs/Q13.md`, строка Q07 в README закоммичена). Ноутбуки при этом не менялись (`git status` их не показывал), так что тесты на REV корректны. Тесты читают REV через `git show`.
6. Тесты `test_inv_1_break_cell_in_place[05|12|П3|П4]` проверяют соседей только по заголовку X: таблица соседних id в спеке дана только для 02 и П7.

Вердикт тестера: **ALL_PASS**. Все инварианты INV-1…INV-7 подтверждены кодом и логом. Оговорки 1–2 касаются процесса и коммита, а не результата теста.
