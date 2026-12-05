> Отчёт перенесён форманом из текстового ответа тестера (тестеру запрещено писать файлы отчётов). Последний круг сверху, предыдущие ниже `---`.

# Тест-отчёт B22

## Сводка
- REV: `B22_REV=899e6bc` (коммит R7; последний коммит `B22:` с ipynb — `5f5f119`, INV-5 сравнивает коммит `5f5f119`, см. ниже). BASE = `5f5f119^` = `a8cd78b`. HEAD на момент отчёта: `899e6bc`.
- Инвариантов в спеке: 7 (INV-1…INV-7, ревизия 2) + 1 информационный тест.
- Покрыто тестами: 7 из 7. Тестов в файле: 21 (из них 2 slow INV-6, 1 slow INV-7(а)).
- Финальный прогон `tests/test_B22.py` на `B22_REV=899e6bc` (с slow): **21 passed**, 0 failed, 58 мин (в основном INV-7(а), который запускает вложенные наборы).
- Вердикт тестера по `test_B22.py`: **ALL_PASS** на 899e6bc.
- Полный прогон `tests/ -q -m "not slow"`: **не выполнен на чистом дереве** (см. раздел «Полный прогон»). Единственный полный прогон шёл на изменяющемся дереве и даёт 9 падений; их причины разобраны, но он не является финальным.

Файлы:
- Тесты: `/root/Hypothesis-Testing-Course/tests/test_B22.py`
- Строка в `/root/Hypothesis-Testing-Course/tests/README.md` (раздел «Что уже есть»), добавлено описание INV-1…INV-7.
- Логи: каталог `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/b22t/`
  - финальный прогон: `run14_b22_final.log`
  - детектор на BASE: `run15_b22_base_detector.log`
  - поимённо: `run11_b07c.log`, `run12_q07_inv4.log`, `run13_b12bank_inv6.log`
  - полный прогон (старый, см. ниже): `run4_full_not_slow.log`

Ниже приводятся фрагменты. Полный код каждого теста находится в файле `test_B22.py`.

## По инвариантам

### INV-1: пороги SRM — 0.001; 0.0005 только как пример Microsoft
- Тесты: `test_inv_1_a_srm_thresholds_are_0_001_on_rev`, `test_inv_1_b_code_no_0_0005_threshold_on_rev`, `test_inv_1_b_text_0_0005_only_as_microsoft_example_on_rev`, `test_inv_1_detector_on_base_finds_0_0005_threshold`
- Статус: PASS (все 4)
- Фрагмент логики: (а) `\bsrm\w*\s*[<>]=?\s*([0-9][0-9.e-]*)` и `chi2.isf(` в ячейках с SRM — значение 0.001, единственное исключение `srm_itt > 0.05` в `П7/data/generate_data.py`. (б-код) строки с `isf/ppf/[<>]/alpha|threshold|порог = 0.0005` — 0. (б-текст) абзацы с порогом 0.0005 содержат Microsoft; их ровно два: `cell-057` (L17) и строка «Порог:» в RB.
- Лог (ключевые строки):
```
исключения (а): [('…/П7. Финальный кейс/data/generate_data.py', 'srm_itt > 0.05')]
абзацы/строки-пороги 0.0005 (б-текст), с Microsoft: 2
игнорируемые вхождения 0.0005 (не порог SRM), 8 шт.: (01 p-value, 02 gM_Ap0KwRdda, 07 ×5, L17 cell-056 losses, cell-058 ×2)
PASSED test_inv_1_a / test_inv_1_b_code / test_inv_1_b_text / test_inv_1_detector_on_base
```
- Детектор на BASE: `('б-код', L17, 'cell-056')` и `('а', L17, 'cell-056')` найдены (`chi2.isf(0.0005` и `Порог p < 0.0005`).

### INV-2: runbook называет порог курса единым
- Тесты: `test_inv_2_runbook_names_single_course_threshold_on_rev`, `test_inv_2_detector_base_has_not_chosen_threshold`
- Статус: PASS (оба)
- Фрагмент REV: строка 11 RB начинается с `Порог: SRM есть, если p-value критерия χ² согласия меньше 0.001. Порог единый для всего курса…`; 0.0005 встречается один раз, в той же строке с Microsoft.
- Детектор на BASE: `['строк, начинающихся с «Порог:», 0', 'найдено «не выбран»', 'найдено «Известное расхождение»', '0.0005 встречается 0 раз']` — ожидаемо.

### INV-3: ссылки на runbook в 02, П2, 17 и шаблоне
- Тесты: `test_inv_3_pointers_to_runbook_and_threshold_on_rev`, `test_inv_3_detector_base_has_old_wording`
- Статус: PASS (оба)
- Фрагмент REV: L02 `oXITCJx9DuiD` содержит «…с порогом p-value < 0.001… в runbook занятия [17](URL17)…(файл `playbook/srm-runbook.md`)». P2 `46d030c9` — «Порог для SRM строгий и единый во всём курсе: $0.001$». TPL: «**Заполнить:** SRM … порог p < 0.001 — единый порог курса ([runbook SRM](srm-runbook.md))…». URL17 берётся из RB строка 3 (не набирается руками).
- Детектор на BASE: найдены старые формулировки и отсутствие ссылок.

### INV-4: перевыполнение cell-056, мощность 0.037 (в тексте 3.7%)
- Тесты: `test_inv_4_cell056_power_matches_formula_on_rev`, `test_inv_4_detector_base_power_0_024_fails`
- Статус: PASS (оба)
- Проверка: stream `cell-056` содержит ровно одну строку «Вероятность заметить потерю 0.3% группы на 1 млн: X», X = 0.037 (3.7% в `cell-057`). `ncx2.sf(chi2.isf(0.001,1), 1, 2.25)` ≈ 0.03669; |X − 0.03669| = 0.00031 ≤ 0.0005. `execute_result` (text/plain, text/html) равен BASE, один `display_data` с PNG, `execution_count` = 30. `losses = np.array([0.0005, …])` сохранена.
- Детектор на BASE: X = 0.024, `|X − ncx2.sf| = 0.01269 > 0.0005`, `isf(0.0005` остался.
- Лог:
```
PASSED test_inv_4_cell056_power_matches_formula_on_rev
PASSED test_inv_4_detector_base_power_0_024_fails
```

### INV-5: границы коммита (белый список, только названные ячейки/строки)
- Тесты: `test_inv_5_commit_files_within_whitelist`, `test_inv_5_notebooks_only_named_cells_changed`, `test_inv_5_rb_tpl_only_target_lines_changed`, `test_inv_5_selfcheck_detects_corruption`
- Статус: PASS (все 4) на 899e6bc.
- Решение формана учтено: `specs/B22.md` добавлен в белый список (прецедент Q13), `tests/test_B07c.py` — по ревизии 2 (только правка R7).
- Важная правка в ходе работы: проверка ноутбуков и строк RB/TPL сравнивала BASE с `B22_REV`. При REV=899e6bc в эту разницу попали правки Q04 (`afb3ea5`: ячейки `b17b-srm`, `b17b-gra…` в lecture 17), и тест падал. Исправлено: INV-5 смотрит на коммит задачи с ipynb (`COMMIT_NB = NB_COMMITS[-1] = 5f5f119`), то есть на то, что сделал B22, а не на диапазон до HEAD.
- Лог (финальный): `PASSED test_inv_5_commit_files_within_whitelist`, `PASSED test_inv_5_notebooks_only_named_cells_changed`, `PASSED test_inv_5_rb_tpl_only_target_lines_changed`, `PASSED test_inv_5_selfcheck_detects_corruption`.
- Детектор INV-5 на BASE-режиме (`run15`): `notebooks_only_named_cells_changed` и `whitelist` проходят, так как не зависят от REV-override (ожидаемо).

### INV-6: исполнение и время (slow)
- Тесты: `test_inv_6_cell056_executes_and_matches_saved_output`, `test_inv_6_time_le_1_2x_base`
- Статус: PASS (оба)
- Лог:
```
PASSED test_inv_6_cell056_executes_and_matches_saved_output
PASSED test_inv_6_time_le_1_2x_base
время пары: BASE 4.87 c, REV 4.25 c, отношение 0.872
```
(в предыдущем прогоне отношение было 1.030; оба ≤ 1.2.)

### INV-7 (ревизия 2): зелёный HEAD после R7, детектор R7, структура коммита R7
- Тесты:
  - `test_inv_7_a_named_tests_green_on_head` (slow): подпроцесс pytest по списку поимённых тестов (`test_B07c.py`, `test_B17a` и `test_B17b::test_inv_3_b07c_green_on_head`, `test_B17b::test_inv_5…[B17a]`, `test_Q07::test_inv_4`, `test_Q13 -k test_inv_7_named -m slow`, `test_B12bank::test_inv_6`), код возврата 0 каждый.
  - `test_inv_7_a_detector_b07c_inv1_fails_on_b22_commit`: модуль `test_B07c.py` из коммита `5f5f119` (не из рабочего дерева), REV=`5f5f119` → `AssertionError`.
  - `test_inv_7_b_mutants_fail_and_head_passes`: модуль из HEAD, `check_head_prefix(…, later=later_cells(HEAD))` без мутаций проходит, M1–M4 падают `AssertionError`.
  - `test_inv_7_c_r7_commit_structure`: коммит «B22:» с `tests/test_B07c.py` (899e6bc), удалённые строки внутри тел `check_head_prefix` и `test_inv_1_head_prefix…`, число `assert` не уменьшилось, `skip/xfail` не добавлены.
- Статус: PASS (все 4) на 899e6bc.
- Лог (финальный): `PASSED test_inv_7_a_named_tests_green_on_head`, `PASSED test_inv_7_a_detector_b07c_inv1_fails_on_b22_commit`, `PASSED test_inv_7_b_mutants_fail_and_head_passes`, `PASSED test_inv_7_c_r7_commit_structure`.
- Заметка: до коммита R7 (`afb3ea5`) эти тесты падали честно: `R7 не в HEAD: нет later_cells`, `R7: нет коммита «B22:», меняющего tests/test_B07c.py`.

### Информационный (сверх спеки): RB строка 3 не меняется
- `test_info_rb_line3_unchanged_between_base_and_rev` — PASS.

## Детектор на BASE (`B22_REV=5f5f119^`, без slow) — `run15_b22_base_detector.log`
Ожидаемо падают REV-проверки и проходят детекторы:
- FAIL (на BASE падают REV-тесты): `inv_1_a`, `inv_1_b_code`, `inv_1_b_text`, `inv_2_runbook`, `inv_3_pointers`, `inv_4_cell056_power`, `inv_5_rb_tpl` (нет строки 11/37 изменений).
- PASS (детекторы находят нарушения на BASE): `inv_1_detector_on_base`, `inv_2_detector_base`, `inv_3_detector_base`, `inv_4_detector_base`, `inv_7_a_detector`, `inv_7_b_mutants`, `inv_7_c` (структура на 5f5f119 падает по существу, но в этом режиме не вычисляется).
- Итого: 6 failed, 12 passed, 3 deselected (slow).

## Полный прогон `tests/ -q -m "not slow"`
Не выполнен на чистом дереве. Файл `run4_full_not_slow.log` получен во время работы параллельных агентов (HEAD менялся с `5f5f119` на `afb3ea5`, в дереве были незакоммиченные правки Q04 и R7, на disk шла параллельная сборка `site_build`). Результат: 2360 passed, 9 failed, 2 skipped, 53 мин. Уникальные падения и причины:

1. `tests/test_B07c.py::test_inv_1_head_prefix_matches_parent_and_block_order` — `[HEAD] источник ячейки 56 изменён` (R3 законно изменил source `cell-056`). Причина: правка B22, закрыта R7 (`899e6bc`). В прогоне `run11_b07c.log` — PASS.
2. `tests/test_B17a.py::test_inv_3_b07c_green_on_head` и `tests/test_B17b.py::test_inv_3_b07c_green_on_head` — каскад из п.1. В финальном INV-7(а) эти поимённые тесты проходят.
3. `tests/test_B17b.py::test_inv_5_regression_suites_green[B17a]` — вложенный набор, каскад из п.1.
4. `tests/test_B03.py::test_inv_6_build_site_exit_zero` — `OSError: Directory not empty: 'course-2'` в `shutil.rmtree(OUT)` внутри `build_site.py`. Причина: гонка двух параллельных сборок `site_build` (второй прогон другого агента, PID 2717630, шёл одновременно).
5. `tests/test_B10d2.py::test_inv_6_regression_pytest_on_head` и `tests/test_B10d.py::test_inv_6_regression_tests_pass_on_head` — вложенный `test_B01::test_inv_9_site_pages_count`: `5 != 22`. Причина та же: гонка `site_build`.
6. `tests/test_B12bank.py::test_inv_6_nested_not_slow_suite_without_this_file_exit_0` — вложенный набор: 2 failed (B07c-каскад и гонка `site_build`). Отдельный прогон `run13_b12bank_inv6.log`: PASS (R13=0).
7. `tests/test_Q07.py::test_inv_4_regression_files_not_slow_pass` — вложенный набор, rc=1. Отдельный прогон `run12_q07_inv4.log`: PASS (R12=0). Нестабильность или зависимость от состояния среды, не объяснена.
8. `tests/test_B22.py::test_inv_5_commit_files_within_whitelist` — на тот момент `specs/B22.md` не был в белом списке. Закрыто решением формана (в текущем файле).
9. `tests/test_B06a.py::test_inv_6_site_builds_and_b01_b05_suites_green` (присутствует во вложенных логах, в верхнем списке отдельно не значится) — гонка `site_build`.

Полный прогон нужно повторить на чистом дереве при HEAD `899e6bc` (~53 мин), без параллельных сборок; рекомендую это сделать форману.

## Непокрытые инварианты
Нет. Все INV-1…INV-7 покрыты тестами.

Оговорки:
- INV-7(а) запускает вложенные полные наборы (B12bank, Q07, Q13), поэтому занимает ~55 мин. Тест помечен `slow`.
- Q07 INV-4 упал внутри INV-7(а) на 899e6bc (вложенный прогон rc=1), но отдельный запуск прошёл (R12=0). Это не объяснено. *[Примечание формана по ревью: оговорка устарела — относится к промежуточному прогону; в финальном `run14_b22_final.log` все вложенные прогоны INV-7(а), включая Q07 INV-4, дали код возврата 0.]*
- Спека ревизии 2 появилась в рабочем дереве во время работы; тесты переписаны по ней, ревизия 1 больше не является базой.

## Изменения, сделанные в ходе работы
- `tests/test_B22.py` — новый файл (проверки INV-1…INV-7, информационный тест).
- `tests/README.md` — строка «Что уже есть» для `test_B22.py`.
- Коммитов не делал.
