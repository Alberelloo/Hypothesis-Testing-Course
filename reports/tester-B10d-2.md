> Отчёт перенесён форманом из ответа субагента-тестера.

# Тест-отчёт B10d-2

Файл: `/root/Hypothesis-Testing-Course/tests/test_B10d2.py`. Не закоммичен. Коммит задачи: `522a083` (префикс «B10d-2:»). BASE = `522a083^`, REV = `522a083`.

## Сводка
- Инвариантов в спеке: 6 (INV-1…INV-6)
- Покрыто тестами: 6 из 6
- Прошло / упало: 71 / 0 (файл), полный прогон 1228 / 0
- Вердикт тестера: ALL_PASS

## Что проверено сверх спеки
- Префикс: `test_B10d.py` по-прежнему берёт `a95b30d` и `e8541bf`. Коммит `522a083` в его выборку не попадает.
- Самопроверки детекторов: `0.777` ловится, `0.01243` нет. Подмена `0.01243→0.01250` в 06 и 13 и `0.00090→0.00091` в 07 ловится. Удаление маркера «позже в курсе» ловится в 06, 07 и 13. OLD из `test_B01` ловит `1.05` и не ловит `1.72` и `2.28%`.
- Диапазон: ни одного `-` в diff ячеек (`--numstat`, удалённых строк 0 во всех трёх ноутбуках).

## По инвариантам

### INV-1 (структура: одна вставка после якоря, остальное равно BASE)
- Тесты: `test_inv_1_structure_single_insert[06|07|13]`, `test_inv_1_diff_only_additions[06|07|13]`, `test_inv_1_changed_files_within_allowed`, `test_inv_1_commit_prefix_isolated_from_B10d`, `test_inv_1_selfcheck_detects_wrong_anchor`
- Статус: PASS
- Хвост лога (полный вывод в прогоне файла):
```
tests/test_B10d2.py::test_inv_1_structure_single_insert[06] PASSED
tests/test_B10d2.py::test_inv_1_structure_single_insert[07] PASSED
tests/test_B10d2.py::test_inv_1_structure_single_insert[13] PASSED
tests/test_B10d2.py::test_inv_1_diff_only_additions[06..13] PASSED
tests/test_B10d2.py::test_inv_1_changed_files_within_allowed PASSED
tests/test_B10d2.py::test_inv_1_commit_prefix_isolated_from_B10d PASSED
tests/test_B10d2.py::test_inv_1_selfcheck_detects_wrong_anchor PASSED
```
- Первый прогон: самопроверка `test_inv_1_selfcheck_detects_wrong_anchor` упала (`assert wrong != real`). Причина в самом тесте: `6c1296ff7351` стоит прямо перед `c8628ac1d141`, поэтому «вставка перед c8628…» совпадает с «вставкой после 6c12…». Я исправил самопроверку: контрольная позиция теперь после первой ячейки. Ноутбук 07 и кодер не трогались.

### INV-2 (07: два абзаца, токены, условия)
- Тесты: `test_inv_2_07_two_paragraphs`, `test_inv_2_07_required_tokens[...]` (11 параметров), `test_inv_2_07_conditions[все|значим]`
- Статус: PASS (все 14 проверок)
- Ключевой лог: `test_inv_2_07_two_paragraphs PASSED`, `required_tokens[0.00090|0.00043|0.00054|0.00049|1.72|типа M|конверси|\max|\tau^2|SE|\overline{SE^2}] PASSED`, `conditions[(?i)все|(?i)значим] PASSED`

### INV-3 (06: π(θ), приор, MDE, условия, без формул выборки)
- Тесты: `test_inv_3_06_required_tokens[4]`, `test_inv_3_06_decision_rule_present`, `test_inv_3_06_conditions[3]`, `test_inv_3_06_no_sample_size_formulas[3]`
- Статус: PASS (все 12 проверок)

### INV-4 (13: details, параметризация по θ, python-блок, стоп-лист)
- Тесты: `test_inv_4_13_details_block_structure`, `test_inv_4_13_required_tokens[6]`, `test_inv_4_13_one_python_block_parses`, `test_inv_4_13_forbidden_phrases[4]`
- Статус: PASS (все 13 проверок)

### INV-5 (числа ⊂ выводы 16; ссылки D3 с маркером; детектор OLD)
- Тесты:
  - (а) `test_inv_5a_numbers_are_substrings_of_16_outputs[06|07|13]`: PASS
  - (а, строго) `test_inv_5a_numbers_within_spec_allowlist[06|07|13]`: PASS. Дополнительная проверка сверх спеки: десятичные и процентные числа новых ячеек входят в список спеки.
  - (а) самопроверки: `test_inv_5a_detector_selfcheck`, `test_inv_5a_detector_catches_mutation[06|07|13]`: PASS
  - (б) `test_inv_5b_refs_to_16_are_d3_links_with_marker[06|07|13]`: PASS
  - (б) самопроверки: `test_inv_5b_detector_selfcheck`, `test_inv_5b_detector_catches_marker_removal[06|07|13]`: PASS
  - (в) `test_inv_5c_old_numbering_detector_silent[06|07|13]`: PASS. Детектор `OLD` импортирован из `tests/test_B01.py`.
  - (в) самопроверка: `test_inv_5c_old_detector_selfcheck`: PASS
- Ключевой лог: `test_inv_5a_numbers_are_substrings_of_16_outputs[06|07|13] PASSED`, `test_inv_5b_refs_to_16_are_d3_links_with_marker[06|07|13] PASSED`, `test_inv_5c_old_numbering_detector_silent[06|07|13] PASSED`
- Замечание: ссылки в URL вырезаются перед поиском чисел, иначе `%D0` даёт ложные `0%`. Целые числа (`40`, `7`, `300`) спека не задаёт регуляркой, поэтому тест их не проверяет. Они остаются непокрытыми машинно.

### INV-6 (регрессия на HEAD, сборка, пути, ADR)
- Тесты: `test_inv_6_regression_pytest_on_head` (вложенный pytest по восьми файлам из спеки, `-m "not slow"`), `test_inv_6_build_site_exit_zero`, `test_inv_6_no_forbidden_paths_in_diff`, `test_inv_6_adr_on_head_has_task_section`
- Статус: PASS (все четыре)
- Ключевой лог: `test_inv_6_regression_pytest_on_head PASSED`, `test_inv_6_build_site_exit_zero PASSED`, `test_inv_6_no_forbidden_paths_in_diff PASSED`, `test_inv_6_adr_on_head_has_task_section PASSED`

## Непокрытые инварианты
- Целые числа из разрешённого списка спеки (`40`, `7`, `300`, `0`) в новых ячейках не проверяются машинно: спецификация задаёт проверку только десятичных и процентных чисел.
- Смысловые критерии («что такое взаимозаменяемость», корректность формулировок про MEI) машинно не проверяются. Вердикт по ним принадлежит ревьюеру.

## Полный лог прогона
Файл `tests/test_B10d2.py` целиком (71 тест): `71 passed in 63.76s`.
Полный прогон `pytest tests/ -q -m "not slow"`: `1228 passed, 2 skipped, 12 deselected in 181.90s`, код 0. Лог сохранён в `/root/Hypothesis-Testing-Course/.venv-tests/full_run.txt`.

## Круг 2
> Перенесено форманом из ответа субагента-тестера.

REV = `ee720c2` (последний коммит «B10d-2:», меняющий ноутбуки).
- Allowlist INV-5(а) читается из раздела «Разрешённые значения» спеки на REV (20 элементов, включая `2.1%`; на `522a083` — 19).
- INV-2: токены `MCSE` и `2.1%` для 07; `test_inv_2_07_mcse_in_rev_matches_output`; самопроверка `test_inv_2_07_mcse_selfcheck_pre_circle2` — на `522a083` токенов нет.
- Целые 40, 7, 300: `test_inv_5a_integers_match_16_outputs[...]` по маркерам `CORPUS: k=40` (ячейка `b10d-corpus`), `significant=7` (`b10d-prior`), `R=300` (`b10d-check`). Расхождение: спека называет источником только `b10d-estimate/check/prior`, а `CORPUS` — в `b10d-corpus`; тест ищет по всем выводам 16.
- INV-1: удалённые строки 07 допускаются только как строки прежней версии `b10d2-07-tau` (`ee720c2^`); существующие ячейки — поэлементное равенство с BASE.
- `test_rev_is_last_task_commit_touching_notebooks`.
- `tests/test_B10d2.py` — все зелёные; `pytest tests/ -q -m "not slow"`: 1236 passed, 2 skipped, 12 deselected, rc 0.
