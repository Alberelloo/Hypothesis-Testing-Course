# Тест-отчёт B13-design

> Отчёт перенесён форманом из финального сообщения тестера (тестер не пишет .md-отчёты).

## Сводка
- Инвариантов в спеке: 7 (INV-1…INV-7).
- Покрыто тестами: 7 из 7. Файл `tests/test_B13design.py`, 62 теста: 61 не-slow и 1 slow (вложенный прогон INV-7).
- Прошло / упало: 62 / 0 на HEAD (рабочее дерево 616ca8e, REV = 44d6168). Полный not-slow корпуса: 1925 passed, 2 skipped, 34 deselected, exit 0.
- Детектирующая сила: на `B13DESIGN_REV=44d6168^` (состояние до задачи) падают 49 из 61 не-slow тестов. Проходят 12, и все они проходят по замыслу (см. INV-5, INV-6, INV-7).
- Вердикт тестера: ALL_PASS, с отступлениями и непокрытым, перечисленными ниже.
- Не закоммичено. `git status`: `M tests/README.md`, `?? tests/test_B13design.py`. Worktree не осталось.
- Отчёт не записан в `reports/tester-B13-design.md`, так как по правилам среды отчёты не пишутся файлами. Текст выше можно сохранить туда вручную.

## По инвариантам

Команды: `.venv-tests/bin/pytest tests/test_B13design.py -v -m "not slow"`, затем `-m slow`, затем `tests/ -q -m "not slow"`. Логи: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/` — `b13_notslow.log`, `b13_slow.log`, `full_final.log`, `b13_pretask.log`.

### INV-1: файлы и H2-разделы, сводка 3 строки, ENG-1…ENG-7
- Тесты: `test_inv_1_design_dir_contains_exactly_four_files`, `test_inv_1_index_h2_sequence_equals_spec`, `test_inv_1_h2_sequence_equals_spec_for_seminar[×3]`, `test_inv_1_summary_has_three_rows_and_spec_header`, `test_inv_1_eng_table_has_ids_eng1_to_eng7`
- Статус: PASS (7/7 на HEAD; на 44d6168^ 7/7 FAIL)
- Лог:
```
tests/test_B13design.py::test_inv_1_design_dir_contains_exactly_four_files PASSED
tests/test_B13design.py::test_inv_1_index_h2_sequence_equals_spec PASSED
tests/test_B13design.py::test_inv_1_h2_sequence_equals_spec_for_seminar[docs/seminar-designs/p5-clusters.md] PASSED
...
tests/test_B13design.py::test_inv_1_summary_has_three_rows_and_spec_header PASSED
tests/test_B13design.py::test_inv_1_eng_table_has_ids_eng1_to_eng7 PASSED
```
- Детектирующая сила: подтверждена (падение на 44d6168^ по всем 7).
- Отступление: проверка шапки таблицы «Сводка» и ENG-таблицы добавлена сверх буквы INV-1, она следует формату из «Требуемого результата».

### INV-2: форматы паспорта, целей, хода, рубрики, разминки
- Тесты: `test_inv_2_passport_line_and_values[×3]`, `test_inv_2_goals_…[×3]`, `test_inv_2_hours_sum_90_…[×3]`, `test_inv_2_rubric_header_rows_and_single_key_criterion[×3]`, `test_inv_2_warmup_3_to_5_items_with_source[×3]`, и два синтетических негатива: `test_inv_2_negative_minutes_sum_detected`, `test_inv_2_negative_key_criterion_removed_detected`.
- Статус: PASS (15/15 на HEAD). На 44d6168^ все падают.
- Лог (фрагмент):
```
test_inv_2_passport_line_and_values[docs/seminar-designs/breakage-03.md] PASSED
test_inv_2_hours_sum_90_warmup_first_and_writeup_last[docs/seminar-designs/p5-clusters.md] PASSED
test_inv_2_negative_minutes_sum_detected PASSED
```
- Детектирующая сила: на 44d6168^ падения есть, но синтетические негативы падают не по делу: `_replace_in_section` не находит строку в пустом тексте. Настоящая детекция минут и ключевого критерия показана только на HEAD.
- Отступление: проверки шапки «Ход занятия» и рубрики взяты из «Форматов» спеки, а не из текста INV-2.

### INV-3: ловушки, покрытие, содержание
- Тесты: `test_inv_3_trap_id_sets_exact[×3]`, `test_inv_3_every_trap_in_requirements_and_criteria[×3]`, `test_inv_3_negative_p5_t3_removed_from_criteria_fails_coverage`, `test_inv_3_p5_learning_mindset_only_in_route_and_negated`, `test_inv_3_p5_terms_cr2_icc_ratio_sums`, `test_inv_3_p6_eps_and_rubles_in_scenario_or_lesson`, `test_inv_3_p6_pba_and_expected_loss_terms`, `test_inv_3_breakage_e4_clean_p7_route_and_twitman`
- Статус: PASS (12/12 на HEAD). На 44d6168^ 12/12 FAIL.
- Лог (фрагмент):
```
test_inv_3_trap_id_sets_exact[docs/seminar-designs/p5-clusters.md] PASSED
test_inv_3_every_trap_in_requirements_and_criteria[docs/seminar-designs/p6-bayes-expected-loss.md] PASSED
test_inv_3_negative_p5_t3_removed_from_criteria_fails_coverage PASSED
test_inv_3_breakage_e4_clean_p7_route_and_twitman PASSED
```
- Негативная проверка из спеки: на копии текста P5 в «Критерии успеха» заменяется `P5-T3` на `P5-x3`. Проверка покрытия возвращает `("P5-T3", "нет в «Критерии успеха студента»")`. Контроль на исходном файле без разрывов.
- Отступление: `test_inv_3_every_trap…` сначала проверяет, что набор ловушек равен ожидаемому. Без этого пустой файл давал бы пустое покрытие (вакуумный PASS, найден и исправлен).

### INV-4: локальные ссылки и ADR
- Тесты: `test_inv_4_local_links_resolve[×5]`, `test_inv_4_index_links_to_adr_0018_and_seminars_to_adr_0017`
- Статус: PASS (6/6 на HEAD). На 44d6168^ 6/6 FAIL (пустые файлы, ссылок нет).
- Лог (фрагмент):
```
test_inv_4_local_links_resolve[docs/seminar-designs/index.md] PASSED
test_inv_4_local_links_resolve[docs/decisions/0018-b13-seminar-designs.md] PASSED
test_inv_4_index_links_to_adr_0018_and_seminars_to_adr_0017 PASSED
```
- Детектирующая сила: подтверждена. Тест требует непустого набора локальных ссылок, поэтому пустой файл не проходит.

### INV-5: белый список коммитов «B13-design:», запрещённые пути, диф BACKLOG
- Тесты: `test_inv_5_task_files_within_allowed_list`, `test_inv_5_no_forbidden_paths_in_task_files`, `test_inv_5_negative_synthetic_paths_flagged`, `test_inv_5_backlog_diff_lines_mention_b13`
- Статус: PASS (4/4 на HEAD). На 44d6168^ проходят все 4, это ожидаемо.
- Лог (фрагмент):
```
test_inv_5_task_files_within_allowed_list PASSED
test_inv_5_negative_synthetic_paths_flagged PASSED
test_inv_5_backlog_diff_lines_mention_b13 PASSED
```
- Детектирующая сила: INV-5 проверяет коммиты, а не состояние REV, поэтому `44d6168^` его не меняет. Детекция показана синтетикой: `docs/…/index.md` разрешён, а `*.ipynb`, `data/x.csv`, `PLAN.md`, `README.md`, `site/…` ловятся.
- Отступления:
  - Белый список дополнен `specs/B13-design.md`, `reports/coder-B13-design.md`, `reports/tester-B13-design.md`, `reports/reviewer-B13-design.md` (по указанию формана). Для отчётов список точный, не шаблон `*B13-design*`.
  - Тест диффа BACKLOG требует хотя бы одну изменённую строку, чтобы не пройти вакуумно.

### INV-6: детекторы R1, R2 (RA+RB), старая нумерация, `[123].П`, выдуманный p-value
- Тесты: `test_inv_6_detector_copies_match_source_literal[×5]`, `test_inv_6_detectors_silent_on_every_paragraph[×5]`, `test_inv_6_detectors_fire_on_synthetic_positives`
- Статус: PASS (11/11 на HEAD). На 44d6168^: 5 копий PASS (ожидаемо), 5 «молчат» FAIL, синтетика PASS.
- Лог (фрагмент):
```
test_inv_6_detector_copies_match_source_literal[R1] PASSED
test_inv_6_detectors_silent_on_every_paragraph[docs/seminar-designs/p5-clusters.md] PASSED
test_inv_6_detectors_fire_on_synthetic_positives PASSED
```
- Детектирующая сила: молчание на пустом тексте не считается (guard `assert TEXT[path].strip()`). Синтетика подтверждает, что каждый регэксп срабатывает.
- Отступления:
  - Спека говорит «регэксп импортируется из tests/test_B04.py». Сделано иначе: копии регэкспов плюс тест, что строка-литерал есть в исходнике B04/B01. Импорт `test_B04` запустил бы его модуль с побочными эффектами.
  - R2 реализован как в B04: RA и RB в одном абзаце.

### INV-7: сборка, корпус, вложенный прогон, ADR, PROGRESS
- Тесты: `test_inv_7_build_site_exit_zero_and_no_design_in_site` (not-slow), `test_inv_7_nested_not_slow_suite_of_b01_b04_b12bank_b30_green` (slow), `test_inv_7_adr_0018_has_d1_to_d5_and_not_published`, `test_inv_7_progress_has_b13_design_row`
- Статус: PASS (4/4 на HEAD; slow passed, 651 с). На 44d6168^: build PASS (ожидаемо, утечки нет), ADR FAIL, PROGRESS FAIL.
- Лог (фрагмент):
```
test_inv_7_build_site_exit_zero_and_no_design_in_site PASSED
test_inv_7_nested_not_slow_suite_of_b01_b04_b12bank_b30_green PASSED
1 passed, 61 deselected in 651.31s (0:10:51)
```
- Детектирующая сила: строка журнала должна быть строкой таблицы `| B13-design |`. Прозаическое «(B13-design)» уже есть в `PROGRESS.md` на 44d6168^ (строка 129), поэтому слабая формулировка давала бы ложный PASS на состоянии до задачи.
- Отступления:
  - Буква INV-7 про имена файлов: `index.md` есть в сайте везде. Проверяются уникальные имена `p5-clusters.md`, `p6-bayes-expected-loss.md`, `breakage-03.md`, сегмент `seminar-designs` и байтовая строка `seminar-designs` во всех файлах `site_build/`.
  - Сборка идёт в git worktree на REV, и worktree удаляется в `finally`.
  - Вложенный прогон идёт в рабочем дереве, а не на REV. Он помечен `slow`, потому что `test_B12bank` внутри запускает весь корпус (в сумме ~11 мин).
  - Во время slow-прогона видны параллельные pytest-процессы других агентов в том же дереве (`tests/test_B01…`, `tests/test_B04.py`, `tests/tests/ -q`). Они могут конфликтовать по `site_build/`. Полный not-slow прогон я сделал, когда других pytest-процессов не было.

### Самопроверка
- `test_self_negative_detector_helpers_flag_synthetic_violations`: проверки формата на синтетике дают непустые списки проблем. PASS.

## Непокрытые инварианты и правила
Не покрыто тестами (не машинная проверка или не в INV):
- **Математическая корректность** (раздел в каждом файле). Формулы и условия применимости проверяет ревьюер по `stats-review`. Машинно покрыты только p-value и «незначимо ⇒ безопасно».
- **Правило Блума «уровень активностей не ниже уровня целей»** (формат спеки, не INV). Разминка на `understand` — интерпретация кодера, ей нужно решение архитектора.
- **Пометка «уточнить при реализации»** в «Открытых вопросах» (формат, не INV).
- **Порядок в маршруте** (M5 после П3, П6 сразу после 13, «Найди поломку» после 03). Проверены только модули из паспорта.
- **Номер семинара «Найди поломку» не присваивается**: в заголовке и тексте не проверено.
- **Содержание ENG-4, ENG-6** (целевые доли, 60 с) и «Источник — только задокументированный» (INV-3 этого не требует). Проверяются при реализации B13.
- **Решение ADR 0018** (места, пары, формат рубрики, альтернативы): проверены только D1–D5 и «не публикуется».

## Полный лог прогона
Полный вывод файла `tests/test_B13design.py -v -m "not slow"` (61 строка) — в `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/b13_notslow.log`. Итог: `61 passed, 1 deselected in 2.29s`.
Полный корпус: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/full_final.log`, итог `1925 passed, 2 skipped, 34 deselected in 1218.45s`, exit 0.
Пред-задачное состояние: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/b13_pretask.log`, итог `49 failed, 12 passed`.

## Файлы
- `/root/Hypothesis-Testing-Course/tests/test_B13design.py` (новый, не закоммичен)
- `/root/Hypothesis-Testing-Course/tests/README.md` (строка о тесте в «Что уже есть», не закоммичен)
