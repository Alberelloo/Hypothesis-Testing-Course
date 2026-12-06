> Отчёт перенесён форманом из текстового ответа тестера (тестеру запрещено писать файлы отчётов). Последний круг сверху, предыдущие ниже `---`.

# Отчёт тестера Q05 (ревизия A)

## Сводка
- Инвариантов в спеке, действующих на ревизии A: 11 (тело INV-1, INV-3, INV-4, INV-5; ревизии A-INV-1…A-INV-7). INV-2 и INV-6 тела заменены A-INV-2 и A-INV-7.
- Покрыто тестами: 11 из 11. Тестов в `tests/test_Q05.py`: 30 (28 не-slow, 2 slow).
- Прошло / упало: 29 / 1.
- Вердикт тестера: **SOME_FAIL**. Единственный FAIL — `test_a_inv_6_progress_has_q05_revision_a_line`: в `docs/PROGRESS.md` на HEAD нет строки `Q05 (ревизия A)`, статус Q05 там по-прежнему `escalated`. Кодер сообщил, что строку не внёс и передал её форману. Проверка корректна, FAIL честный.
- Ещё одна находка вне Q05: `tests/test_B12a.py::test_inv_4_saved_output_equals_fresh_stdout[02]` падает на numpy 2.5.5 (см. «Корпус»).
- Тест-файл закоммичен: `0ccb5e6` (только `tests/test_Q05.py` и строка списка тестов в `tests/README.md`), не запушен. Отчёт в файл не записывал, по инструкции возвращаю текстом. Трейлер коммита — по вашей формулировке (Opus 5.5).

## По инвариантам

Код тестов: `/root/Hypothesis-Testing-Course/tests/test_Q05.py` (в коммите `0ccb5e6`). Ниже — имя теста, статус и выдержки лога. Полные логи — в разделе «Логи».

### INV-1 (тело): точные пины
- Тесты: `test_inv_1_requirements_are_exact_pins`, `test_inv_1_detector_ge_and_editable_fail_in_memory`
- Статус: PASS, PASS. Детектор проверяет в памяти `numpy>=…` и `-e .`.

### A-INV-1: файл версий C2 относительно A_BASE
- Тесты: `test_a_inv_1_requirements_are_c2_against_a_base` (PASS), `test_a_inv_1_detector_numpy_2_4_6_fails_in_memory` (PASS)
- A_BASE = `c633a0c` (родитель `b8f8856`). Пины, отличающиеся от A_BASE: numpy 2.4.6→2.5.5, numba 0.65.1→0.68.1, llvmlite 0.47.0→0.50.0, pytensor 2.38.3→2.38.2. Больше ни один пин не меняется.
- Лог детектора: `ошибки детектора` непуст, проверка падает на `numpy==2.4.6`.
- Мутация в клоне (рабочее дерево, numpy→2.4.6): `test_a_inv_1_requirements_are_c2_against_a_base` и детектор FAIL.

### A-INV-2 (slow): чистый venv из файла и пара B06c
- Тест: `test_a_inv_2_clean_venv_from_file_gives_two_b06c_passes` — PASS
- Лог: `install: 124.3 с (python3.12 из /usr/bin/python3.12)`; `pip freeze: 105 пинов == файл; pip check: rc=0 No broken requirements found.`; `2 passed in 141.73s (0:02:21)`; `rc=0; время процесса: 142.4 с`.
- Время пары B06c: 141.7 с (pytest), 142.4 с (процесс). Порог 1.2 × 79 = 94.8 с из ревизии 1 превышен. Это наблюдение, не тест. Кодер в этапе 1 мерил 104.5 с, в этом прогоне load average ≈ 2.2 на 2 ядрах.
- Пара B06c исполняет HEAD-версию П4; она не менялась, поэтому прогон валиден.

### INV-5 (тело, часть A-INV-2, slow): ядро nbclient из venv
- Тест: `test_inv_5_nbclient_kernel_runs_in_checked_venv` — PASS
- Лог: `вывод ядра: ['…/q05venv0/.venv-tests', '2.5.5']`. Ядро из проверяемого venv, numpy из файла.

### A-INV-3: границы правки П4
- Тесты: `test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source` (PASS), `test_a_inv_3_detector_mutated_cell_039_and_cell_008_fail_in_memory` (PASS)
- Проверка: id и их порядок совпадают; `metadata`, `nbformat` равны; у `q06-p4-aa-mcse` различается только `outputs`; у `cell-041` — только `source`; остальные ячейки равны как dict; source code-ячеек равен.
- Детектор: мутация source `cell-039` и outputs `cell-008` ловится.
- Мутации в клоне (коммитом): `m4` (cell-039 source) — FAIL; `m8` (cell-008 outputs) — FAIL.

### A-INV-4: A/A-вывод, cell-041, точная доля k/n (Ревизия 2)
- `test_a_inv_4_aa_cell_structure_except_gap_branch` (PASS). Ветка зазора `_print_consistent` даёт на REV ровно 4 ложных нарушения (как в Ревизии 2): `(300, 0.5, 'Как есть') mSPRT: зазор -49.0`, `(300, 0.5, 'С порогом') mSPRT: -27.2`, `(6000, 0.5, 'С порогом') mSPRT: -16.3`, `(6000, 0.2, 'Как есть') GST: 1.2`. Исключаются только строки, совпадающие с регуляркой ветки. Прочих ошибок нет.
- `test_a_inv_4_exact_gap_on_rev_all_16_gaps_reachable` (PASS). Лог: `n=2000, знаков доли=3; нарушений exact-gap: 0 []`.
- `test_a_inv_4_detector_d1_swapped_gaps_flagged` (PASS). Д1: 1.200 ↔ −5.000 в строке 6000/0.2/«Как есть». Лог: `('6000', '0.200', 'Как есть') GST: зазор -5.000 недостижим при доле 0.029`; `… mSPRT: зазор 1.200 недостижим при доле 0.013`.
- `test_a_inv_4_detector_d2_each_gap_pm_0_1_flagged_iff_unreachable` (PASS). Д2: 16 зазоров, 32 мутации, поймано 24, не поймано 8. Предикат совпал с критерием «iff» во всех 32 случаях. Не пойманные — там, где мутированное значение совпадает с достижимым соседним k: `(300, 0.500, С порогом) GST -1.200+0.1 -> -1.1`, `(300, 0.200, Как есть) GST 6.600+0.1 -> 6.7`, `(300, 0.200, Как есть) mSPRT 0.800-0.1 -> 0.7`, `(300, 0.200, С порогом) mSPRT 1.900+0.1 -> 2.0`, `(6000, 0.500, Как есть) GST -0.300-0.1 -> -0.4`, `(6000, 0.500, С порогом) GST -0.100+0.1 -> 0.0`, `(6000, 0.200, Как есть) GST 1.200-0.1 -> 1.1`, `(6000, 0.200, С порогом) GST 0.400-0.1 -> 0.3`.
- `test_a_inv_4_cell_041_text_and_stream_values_on_rev` (PASS). `p4_text41_violations == []`; «на 1.2 MCSE», «на 0.8 и 1.9 MCSE» есть; «на 1.1 MCSE» и «2.0 MCSE» нет; stream: 1.900 и 1.200.
- `test_a_inv_4_detector_cell_041_from_a_base_flagged` (PASS). Лог: `cell-041 ≠ BASE + R4`, `новое число 1.1 не совпадает ни с одним зазором`, `новое число 2.0 …`.
- `test_a_inv_4_detector_old_stream_passes_exact_check_documented` (PASS). Ограничение, как в спеке: старый вывод A_BASE проходит точную проверку, `exact_gap_violations(A_BASE): []`. Точная проверка не отличает «живой» расчёт от округлённого; живой расчёт подтверждают A-INV-2 и A-INV-3.
- Мутации в клоне: `m7` (зазоры поменяны в stream, коммитом) — FAIL у exact-gap, у текста cell-041 и у теста Д1 (тест Д1 проверяет предусловие «REV чист»); `m5` (cell-041 1.2→1.1) — FAIL у текста cell-041.

### A-INV-5: числа текста П4 (дифференциально)
- `test_a_inv_5_no_stale_numbers_in_p4_text` (PASS). Лог: `устаревшие (а): []; EXCEPTIONS_A: {}`.
- `test_a_inv_5_no_new_unconfirmed_numbers_per_cell` (PASS). Лог: `неподтверждённых токенов: A_BASE 50 в 13 ячейках; REV 48 в 12 ячейках`. Для каждой ячейки REV ⊆ A_BASE.
- `test_a_inv_5_detector_old_cell_041_in_rev_is_flagged_or_covered_by_a_inv_4` (PASS). Ограничение numcheck, зафиксировано: токены `1.1` и `2.0` подтверждаются другими ячейками. `1.1` — через `0.011` в `cell-039`/`q06-p4-aa-mcse` (pct) и `1.104` в `cell-062`; `2.0` — через `2.000` в ряде ячеек. Поэтому детектор (а) их не находит, и покрывает их A-INV-4. Так и предусмотрено спекой; подгонять текст или список исключений я не стал.
- Мутации в клоне: `m12` (новое непокрытое число 7.777 в cell-041, коммитом) — FAIL у (б), а также у текста cell-041; `m5`, `m6` (1.1 и 2.0 возвращены) — (а) и (б) **не** ловят (см. выше), ловит A-INV-4.

### A-INV-6: документы описывают исход A
- `test_a_inv_6_claude_section_8` (PASS). CLAUDE §8 содержит `pip install -r tests/requirements-tests.txt` и `-m venv .venv-tests`, без `pip install -q pytest`.
- `test_a_inv_6_detector_claude_section_8_on_a_base_fails` (PASS). Детектор на A_BASE срабатывает.
- `test_a_inv_6_readme_environment_section` (PASS). «## Окружение» проходит INV-3, содержит 2.5.5, без «Известные красные» и 2.4.6.
- `test_a_inv_6_adr_0028_describes_revision_a` (PASS). Содержит «Ревизия: Исход A», 2.5.5, 1.2, 1.9.
- `test_a_inv_6_progress_has_q05_revision_a_line` — **FAIL**. Лог: `AssertionError: в docs/PROGRESS.md (REV) нет строки «Q05 (ревизия A)»`. В PROGRESS на HEAD есть только `| Q05 | escalated | …` и история `эскалация Q05`.
- Мутации в клоне: `m3c` (CLAUDE §8 со старой командой, коммитом) — FAIL у `test_a_inv_6_claude_section_8`. `m13` (строка PROGRESS добавлена, положительный контроль) — PASS, 28 passed.
- Ограничение: `m3` (та же правка в рабочем дереве, без коммита) не ловится. Документные проверки читают `REV` через `git show`, то есть закоммиченное состояние; так и задано спекой.

### A-INV-7: границы коммитов «Q05:»
- `test_a_inv_7_commit_boundaries_of_q05` (PASS). Файлы коммитов Q05: П4 (единственный ipynb), `CLAUDE.md`, `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`, `docs/decisions/0028-…`, `reports/*Q05*`, `specs/Q05.md`, `tests/README.md`, `tests/requirements-tests.txt`, `tests/test_Q05.py`. Нарушений нет.
- `test_a_inv_7_detector_flags_foreign_paths_and_passes_allowed` (PASS). Пойманы П3 `practice.ipynb`, `site/build_site.py`, `tests/test_Q06.py`; П4 и `CLAUDE.md` не помечены.
- Мутации в клоне: `m9` (site/build_site.py) — FAIL; `m10` (tests/test_Q06.py) — FAIL; `m11` (П3 ipynb) — FAIL. У `m11` также падают INV-4 (`test_inv_4_corpus_imports…`, `…detector_removed_xxhash…`), но это побочный эффект: мутация испортила JSON ноутбука, парсер корпуса падает. Не сигнал INV-4.

### INV-3 (тело): README «## Окружение»
- `test_inv_3_readme_describes_venv_from_file` (PASS), `test_inv_3_detector_old_readme_fails` (PASS; детектор на README до Q05 падает).
- Мутация в клоне `m2` (3.12→3.11 в разделе): `test_inv_3_readme…` FAIL.

### INV-4 (тело): покрытие импортов
- `test_inv_4_required_names_and_constraints` (PASS), `test_inv_4_corpus_imports_are_in_requirements` (PASS), `test_inv_4_detector_removed_xxhash_fails` (PASS).
- Лог: `сторонние модули корпуса (...)`, ограничения pymc<6, arviz<1, preliz==0.21.0, matplotlib<3.11 выполнены. Список исключений пуст, как в ADR.

## Прогон до ревизии A (`Q05_REV=c633a0c`, только чтение)
7 FAIL, все ожидаемые: `test_a_inv_3…` (вывод ячейки не изменился), `test_a_inv_4_cell_041_text…` и детектор cell-041 (на этом REV детектор не отличается от A_BASE), четыре документные проверки A-INV-6 (CLAUDE, README, ADR, PROGRESS).

## Корпус `tests/` (не-slow)
- Полный не-slow прогон не завершён. Причина: пять файлов (`test_B12bank`, `test_B17c`, `test_B17site`, `test_Q12`, `test_Q13`) и ещё `test_Q07` запускают корпус `pytest tests/` вложенно, и прогон рекурсивно разрастается. Я исключил пять оркестраторов (`--ignore`), но и после этого `test_Q07` порождал вложенный прогон, который я остановил вручную.
- Выполнено 2065 из 2296 не-slow тестов. Не выполнено 231 тест в 9 файлах: `test_Q07`, `Q08`, `Q09`, `Q10`, `Q11`, `Q14`, `Q15`, `Q16`, `test_meta_structure`.
- Отметки F/E в выполненной части:
  - `tests/test_B12a.py::test_inv_4_saved_output_equals_fresh_stdout[02]` — **FAIL** (не Q05). Лог: сохранённая мощность `0.795 (полоса ±3 SE: ±0.019)`, свежий прогон на 2.5.5 — `0.796`. Это тот класс дрейфа, который спека назвала в рисках (B12a «могут разойтись на 2.5.5»). Кодер этапа 2 это не отмечает. Причину (именно numpy) я не доказывал: для этого нужен тот же тест на numpy 2.4.6. По ревизии 1 такие красные чужие тесты форман заводит в PROGRESS, Q05 не переоткрывают; но это должно быть видно форману.
  - `tests/test_Q05.py::test_a_inv_6_progress_has_q05_revision_a_line` — FAIL (см. выше).
  - `tests/test_Q07.py::test_inv_4_regression_files_not_slow_pass` — ERROR. Вызван моей остановкой вложенного прогона, не анализирован.
- Тесты, которые читают `/root/…/.venv-tests`, я не запускал. Repo `.venv-tests` не трогал.

## Непокрытое и ограничения
- A-INV-2 (slow) выполнен один раз, как задано.
- Q05_VENV (опция из тела INV-2) не реализована: не требуется заданием.
- A-INV-5 (а) слеп к токенам `1.1` и `2.0` (см. выше). Покрыто A-INV-4.
- Д2 не ловит ±0.1, совпадающие с достижимым соседним k (8 из 32), это предел печатной точности, как сказано в Ревизии 2.
- Регрессия полного slow-набора (82 теста) не проводилась: по спеке её делает форман.

## Логи и артефакты
Все в `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q05t/`:
- `run_notslow1.log` — не-slow Q05, полный вывод с `-v -s`, HEAD `e0b96de`.
- `run_slow.log` — slow A-INV-2 и INV-5, полный вывод, время и `EXIT=0`.
- `final_notslow_head.log` — не-slow Q05 на HEAD `0ccb5e6`: 27 passed, 1 failed.
- `mutations_final.log` — все мутации (m0…m13) в клоне `…/q05t/clone` (клон; мутации не в репозитории). Скрипт: `…/q05t/mutate.py`.
- `run_pre_revA_state.log` — прогон на `c633a0c`.
- `b12a_inv4.log` — деталь по B12a.
- `corpus2_notslow.log` — частичный корпусный прогон (прерван).

## Коммит
- `0ccb5e6` «Q05: тесты A-INV-1…7 (ревизия A) …», файлы: `tests/test_Q05.py` (+671/−131), `tests/README.md` (строка списка тестов). Чужие правки в дереве (П7, PROGRESS, ADR 0014, Q14, Q16, `reports/coder-Q05.md`) не трогал и не индексировал.
- Пуш не делал.
