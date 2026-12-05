> Отчёт перенесён форманом из текстового ответа тестера (тестеру запрещено писать файлы отчётов). Последний круг сверху, предыдущие ниже `---`.

# Отчёт тестера Q17

**Итог:** 106 не-slow тестов прошли (`tests/test_Q17.py` + `tests/test_B12a.py`, 1 deselected = INV-5 slow). Мутационная проверка выявила два пробела. Один исправлен коммитом в worktree (INV-6). INV-5 я не запускал и не мутировал, как и требовалось.

- Worktree: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q17wt`, новый коммит `b543ea4` поверх `6c4d509`.
- Патч: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/0001-Q17-INV-6-LATER_EDITS-seed-Q17-ADR-0028.patch`
- Лог всех мутаций: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q17_mutation_log.txt`
- Клон для мутаций (отдельно от worktree, не для слияния): `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/mutclone`
- Основное дерево `/root/Hypothesis-Testing-Course` не трогал, в `ROOT/site_build` ничего не собирал. Фикстура `built_site` в `tests/conftest.py` пишет во временный каталог.

## Команда и результат
```
cd q17wt && .venv-tests/bin/python -m pytest tests/test_Q17.py tests/test_B12a.py -m "not slow" -q < /dev/null
106 passed, 1 deselected in 69.32s
```
Клон на `6c4d509`: `tests/test_Q17.py -m "not slow"` дал 7 passed (до исправления INV-6).

## По инвариантам

### INV-1 (исполняемость b12a-02-task, source == B12a)
- Тест: `tests/test_Q17.py::test_inv_1_saved_stdout_equals_fresh_run_and_source_is_b12a`
- Статус: PASS. Покрыт, проверяет то, что требует спека (`sys.executable -I`, `MPLBACKEND=Agg`, таймаут 10 с, rc 0, одна строка `stream/stdout`, `execution_count` null, последняя строка «Все проверки пройдены», сравнение с source B12a).
- Лог (worktree): `1 passed` (в полном прогоне).
- Мутации:
  - A: stdout `0.796 → 0.797` в коммите → FAILED `test_inv_1_saved_stdout_equals_fresh_run_and_source_is_b12a`. Ловится.
  - B: `seed 1202 → 1203` в source → FAILED INV-1 и INV-2. Ловится.
- Не мутировалось: `execution_count` и число выходов по отдельности (проверки есть в коде, но без мутационного прогона).

### INV-2 (структура: изменены только outputs b12a-02-task и числа разбора)
- Тест: `test_inv_2_only_task_output_and_review_numbers_changed`
- Статус: PASS. Покрыт.
- Мутации:
  - B (source задания): FAILED.
  - C (произвольная markdown-ячейка, дописан «.»): FAILED.
  - D (`nb.metadata["mut"]=1`): FAILED.
  - E (в разборе «обе внутри полос» → «внутри полос»): FAILED. Ловится.

### INV-3 (контентный, Q-INV-C: числа разбора ⊂ вывод ∪ source; полосы)
- Тест: `test_inv_3_review_numbers_confirmed_by_saved_output_and_bands`
- Статус: PASS. Покрыт.
- Мутации (запускался только `-k inv_3`, чтобы изолировать):
  - F (в разбор добавлено «0.799»): FAILED, ловится.
  - G (в разборе 0.795 при выводе 0.796): FAILED, ловится.
  - H (мощность 0.700 и в выводе, и в разборе): FAILED по полосе, ловится.

### INV-4 (механизм LATER_EDITS, исполняемая часть)
- Тесты: `test_inv_4_mechanism_present_in_b12a` и `test_inv_4_b12a_green_and_detector_red_on_base`.
- Статус: PASS. Покрыт. Исполняемая часть: зелёно на HEAD, с `B12A_LATER_FROM=<Q17_BASE>` красный с `FAILED ...test_inv_4_saved_output_equals_fresh_stdout[02]`. Прогон ~40 с.
- Мутации:
  - I (запись task-review удалена из LATER_EDITS): FAILED механизм. Ловится.
  - J (`assert True or saved == …` в B12a): FAILED и механизм, и исполняемый детектор. Ловится.
  - K (`B12A_LATER_FROM` игнорируется): FAILED только исполняемый детектор. Ловится.
  - B' (поздняя правка source Q17-коммитом): FAILED `test_B12a::test_inv_4_later_edits_keep_task_source[02-b12a-02-task]`. Ловится.
- Замечание: skip в `test_inv_4_later_edits_keep_task_source` при `B12A_LATER_FROM=<Q17_BASE>` ожидаем (поздняя версия не применяется). Без переменной skip нет.
- Пробел (вне INV-списка спеки): проверка `merge-base --is-ancestor` в `_later_commit` (B12a) не покрыта ни одним тестом. Мутация «убрать проверку предка» не ловится. Для неё нет INV в спеке, поэтому я не добавлял тест.

### INV-5 (регрессия не-slow набора)
- Тест: `test_inv_5_not_slow_suite_has_no_named_reds` (помечен slow).
- Статус: НЕ ЗАПУСКАЛСЯ. Выполнение запрещено в задании (полный набор, будет запущен форманом после слияния). Мутации не проводились.
- Не проверено: что `-rfE` печатает строки `FAILED …` в нужном формате, на которых основана проверка. Это должен подтвердить прогон формана.

### INV-6 (документация)
- Тест: `test_inv_6_docs`.
- Статус: PASS после исправления.
- Пробел до исправления: подстроки `seed` и `исходник` искались по всему ADR. Строка «Одинаковый seed…» (строка 18) уже есть в ADR до Q17. Мутация O (слово `seed` удалено только из раздела Q17) проходила (`1 passed`).
- Исправление (коммит `b543ea4`): проверка ищет раздел «## …Q17…» (до следующего `## `) и подстроки `LATER_EDITS`, `seed`, `исходник` только в нём. Сообщения проверок стали информативными (раньше было голое `assert False`).
- Мутации после исправления (клон, новый тест):
  - M (в README убран `LATER_EDITS` из строки «История правок: Q17»): FAILED. Ловится.
  - N (заголовок ADR без «Q17»): FAILED «в ADR нет заголовка «## …Q17…»». Ловится.
  - O (`seed` удалён из раздела Q17): FAILED «в разделе Q17 ADR нет «seed»». Ловится. До исправления проходила.

### INV-7 (Q-INV-A…D: границы коммитов, замороженные файлы, ядро)
- Тест: `test_inv_7_boundaries`.
- Статус: PASS. Покрыт.
- Мутации (коммиты поверх `6c4d509`, `Q17_REV` на новый SHA):
  - P (коммит «Q17:» с файлом `tests/extra_mut.txt`): FAILED, не в белом списке. Ловится.
  - Q (PLAN.md изменён на REV): FAILED. Ловится.
  - R (лекция 03 изменена на REV): FAILED. Ловится.
  - S (README 02 изменён на REV): FAILED. Ловится.
- Не мутировались отдельно 07, 12, 15 и П1–П4: это тот же код-путь, что 03.

## Непокрытые инварианты
- INV-5 не запущен (slow, полный набор). Нужно: `pytest tests -q -m "not slow" --ignore=tests/test_Q17.py` на слитом HEAD, лог приложить форману. Мутационно не проверен.
- Проверка предка (`merge-base --is-ancestor`) в механизме B12a: не покрыта, INV в спеке не имеет.

## Расхождения с заданием
- Co-Authored-By в коммите `b543ea4`: в задании указано «Claude Opus 5.5», но системная инструкция по атрибуции требует «Claude Haiku 5.5». Я использовал Haiku. Если нужен Opus, поправит форман при слиянии.

## Полный лог прогона (worktree, HEAD `b543ea4`)
```
tests/test_Q17.py ... 7 tests (INV-5 deselected)
tests/test_B12a.py  ... 99 tests
106 passed, 1 deselected in 69.32s
```
Подробные логи каждой мутации: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q17_mutation_log.txt` (первый прогон M и N шёл со старой версией INV-6, его результаты заменены повторными, см. выше).
