> Отчёт перенесён форманом из текстового ответа тестера (тестеру запрещено писать файлы отчётов). Последний круг сверху, предыдущие ниже `---`.

# Тест-отчёт Q04

## Сводка
- Инвариантов в спеке: 7 (INV-1…INV-7)
- Покрыто тестами: 7 из 7. Тестов 24: 14 основных и доп. по точным формулировкам R1, R3, R5, плюс детекторы на BASE и проверки границ коммита.
- Прогон на REV (`afb3ea5`, по умолчанию): 24 passed, 0 failed.
- Прогон с `Q04_REV=5f5f119` (BASE): 12 failed, 12 passed. Все проверки INV-1…INV-6 по содержанию падают на BASE. Детекторы на BASE находят нарушения. INV-7 проходит, как и предусмотрено спекой.
- Вердикт тестера: ALL_PASS на REV (с оговоркой по покрытию ниже).

Файлы:
- Тесты: `/root/Hypothesis-Testing-Course/tests/test_Q04.py`. Не закоммичено.
- `/root/Hypothesis-Testing-Course/tests/README.md`: добавлена одна строка для `test_Q04.py` после строки `test_Q07.py`. Строка `test_B22.py` не тронута (она уже закоммичена в `b277ad7`).
- Логи: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q04t/`
  - `rev.log`, `base.log` — полный вывод `test_Q04.py` на REV и на BASE
  - `reg_*.log` и `status.txt` — регрессии
  - `counts.py`, `mut_inv6.py` — скрипты проверки предикатов и мутаций

## По инвариантам

Все тесты в файле `tests/test_Q04.py`; полный код там же.

### INV-1: П4 вопрос 2 (R1, R2)
- Тесты:
  - `test_inv_1_p4_no_constant_effect_or_consolidated_source`: REV PASS, BASE FAIL
  - `test_inv_1_p4_q2_sources_c_and_d_point_to_09`: REV PASS, BASE FAIL
  - доп. `test_inv_1_p4_q2_condition_r1_exact_extra`: REV PASS, BASE FAIL
  - детектор `test_inv_1_detector_base_finds_p4_violations`: на BASE PASS (находит нарушения)
- Ключевые строки лога:
  - BASE: `AssertionError: в П4 осталось «постоянен во времени»`
  - BASE: `строка C не заканчивается на «*Источник:* занятие 09, «Сравнение подходов».»`
  - BASE: `в условиях вопроса 2 нет точной формулировки R1`, `старая формулировка R1 осталась`
  - REV: все 3 основных и доп. теста PASS
- Детектор на BASE: находит `постоянен во времени`, `CONSOLIDATED §7, 09`, строки C и D.

### INV-2: ссылки «занятие NN, «Раздел»» (R2, по всему банку)
- Тесты:
  - `test_inv_2_every_bank_section_reference_resolves_in_rev`: REV PASS, BASE PASS
  - `test_inv_2_p4_r2_09_sections_present_in_rev_set`: REV PASS, BASE FAIL
  - детектор `test_inv_2_detector_base_p4_lacks_r2_09_sections`: на BASE PASS
- Ключевые строки лога:
  - REV: 17 ссылок-имён в банке, все находятся в строках-заголовках (`#` или `**`) ноутбуков; ошибок 0
  - BASE: `assert ('09', 'Сравнение подходов') in {...}`, т.е. на BASE ссылки на разделы 09 отсутствуют, как и должно быть
- Замечание: структурный тест проходит и на BASE, потому что на BASE нет новых ссылок и нарушать там нечего. Дискриминирующую силу для INV-2 даёт тест R2 (второй). Спека называет INV-2 «падающим на BASE», и это выполняется через R2-тест.
- Расхождение со спекой: спека пишет «14 текущих ссылок», по факту 17 имён (в `03` — 5, в `04` — 6, в `05` — 3, в `06` — 2, в `02` — 1).

### INV-3: П2 вопрос 1, абзац «Правильный ответ: B.» (R3)
- Тесты:
  - `test_inv_3_p2_answer_b_mei_after_range_and_before_conditions`: REV PASS, BASE FAIL
  - доп. `test_inv_3_p2_r3_exact_extra`: REV PASS, BASE FAIL
  - детектор `test_inv_3_detector_base_p2_has_no_mei_in_range_sentence`: на BASE PASS
- Ключевые строки лога:
  - BASE: `после «(−MDE, MDE)» нет «MEI» в абзаце B`
  - REV: PASS (первое MEI после (−MDE, MDE) и до **Условия:**)

### INV-4: шапка набора = «Где разобрано» = столбец `index.md` (R4)
- Тесты:
  - `test_inv_4_every_set_header_equals_where_studied_and_index_rev`: цикл по всем шести наборам; REV PASS, BASE FAIL
  - `test_inv_4_p7_header_is_02_04_13_16_17_rev`: REV PASS, BASE FAIL
  - детектор `test_inv_4_detector_base_p7_mismatch`: на BASE PASS
- Ключевые строки лога:
  - BASE: `06-p7-decision.md: шапка ['03', '04', '13', '16', '17'] ≠ «Где разобрано» ['02', '04', '13', '16', '17']`
  - REV: 6 наборов совпадают по трём источникам
- Замечание: тест один, а не параметризован по файлам. Ошибки выводятся по каждому набору.

### INV-5: GRAY, TOST и уровень интервала 1−2α (R5)
- Тесты:
  - `test_inv_5_gray_tost_paragraph_states_interval_level_1_minus_2alpha`: REV PASS, BASE FAIL
  - доп. `test_inv_5_gray_r5_exact_tail_extra`: REV PASS, BASE FAIL
  - детектор `test_inv_5_detector_base_gray_tost_without_level`: на BASE PASS
- Ключевые строки лога:
  - BASE: `в абзаце TOST нет уровня интервала 1−2α`, `осталось «тот же, что дают»`
  - REV: один абзац с TOST, содержит 1−2α и 1−α, фразы «тот же, что дают» нет

### INV-6: L17 `b17b-srm`, `b17b-gray` (R6, R7)
- Тесты:
  - `test_inv_6_l17_only_two_b17b_sources_changed_and_content_r6_r7`: REV PASS, BASE FAIL
  - детектор `test_inv_6_detector_base_l17_fails_content`: на BASE PASS
  - доп. `test_inv_6_extra_raw_diff_is_exactly_two_source_lines_doc`: REV PASS, BASE FAIL (`изменено строк: -0 +0` на BASE, т.е. проверка сравнивает REV с BASE)
  - доп. `test_inv_6_extra_roundtrip_format_preserved_on_rev`: PASS на обоих
- Ключевые строки лога:
  - BASE: `b17b-srm: осталась старая фраза «Идите по стадиям…»`, `b17b-gray: нет «исключён на уровне интервала из дизайна»`
  - REV: 0 ошибок
- Мутационная проверка (`mut_inv6.py`, в памяти, файлы не менялись):
  - побочная правка `cell-056`: `ячейка 57 (cell-056) отличается от BASE`
  - `execution_count` в `b17b-srm`: `поля, кроме source, отличаются от BASE`
  - метаданные ноутбука: `ноутбук: metadata отличается от BASE`
  - Сравнение ловит побочные изменения.

### INV-7: границы коммита и белый список (Q-INV-A, Q-INV-B, Q-INV-D)
- Тесты:
  - `test_inv_7_commit_files_within_whitelist`: PASS на REV и на BASE
  - `test_inv_7_no_hours_canon_or_readme_or_plan_in_task_commits`: PASS
  - доп. (Q-INV-D) `test_inv_7_only_l17_notebook_changed_qind`: PASS
  - доп. `test_inv_7_boundary_rev_is_afb3ea5_and_base_is_parent`: PASS
- Q-INV-C не применим: R1–R7 не добавляют новых числовых выводов, кроме уровней записи 1−2α и 1−α. Ядро 03/07/12/15 и П1–П4 не затронуто. Это указано в отчёте, не в тестах.

## Регрессии (поимённо, без вложенных наборов и site-builds)

| Набор | Прогон | Итог | Лог |
|---|---|---|---|
| test_B12bank.py (`-k "not inv_5 and not nested"`) | собственный REV | 62 passed | `reg_B12bank_default.log` |
| test_B12bank.py | `B12BANK_REV=afb3ea5` | 2 failed, 60 passed | `reg_B12bank_q04rev.log` |
| test_B17b.py (`-k "not inv_5 and not b07c_green"`) | собственный REV | 36 passed | `reg_B17b_default.log` |
| test_B17b.py | `B17B_REV=afb3ea5` | 12 failed, 24 passed | `reg_B17b_q04rev.log` |
| test_B07c.py | HEAD (`b277ad7`) | 11 passed | `reg_B07c_head.log` |
| test_B04.py `inv_1_no…corpus`, `inv_1_detector…` | HEAD | 2 passed | `reg_B04_corpus.log` |
| test_B01.py (`inv_1a`, `inv_2`, `inv_5`, `inv_6`) | HEAD | 311 passed, 1 skipped | `reg_B01_links.log` |

Разбор падений B12bank и B17b при `…_REV=afb3ea5`: они вызваны не Q04.
- B12bank: `05-p3` правил Q02 (`e314cd5`, банк П3 в. 3). README курса с добавленной строкой меняла Q13 (`1128f22`). Тесты проверяют свой REV, и их собственный прогон зелёный.
- B17b: тесты ожидают состояние на своём коммите. Позже менялись `hours_canon`, PLAN, README курса, `srm-runbook`, `design-doc-template` и добавлялась ячейка `b17-task` (Q13, B22 и др.). Q04 трогает только `b17b-srm` и `b17b-gray`, и эти проверки в собственном прогоне B17b проходят. Построчной атрибуции каждого падения я не делал.

**Инцидент.** В первом прогоне B12bank без `-k` запустился вложенный `pytest tests/ -m "not slow"` (тест `test_inv_6_nested_not_slow_suite_without_this_file_exit_0`). Я остановил его процессами через `kill`, через ~2 минуты. Ни один файл курса этим не менялся: `git status` показал только `tests/test_Q04.py` и untracked `specs/Q10–Q12.md`, которые не мои. Регрессии перезапущены с фильтром.

## Непокрытые инварианты и ограничения
- Сборка сайта (`python site/build_site.py`, DoD п. 6) мной не запускалась. Тесты сборки (B01 INV-9, B04 INV-7, B12bank/B17b fixtures) не запускались по ограничению «без вложенных полных наборов». Форман должен прогнать сборку отдельно.
- `tests/test_B22.py`, `test_B12bank`, `test_B17b` полностью не прогонялись; только перечисленные выше части.
- HEAD сдвинулся во время работы: `899e6bc` → `b277ad7` (B22 ревью). Регрессии B07c/B04/B01 — на `b277ad7`.
- В спеке ровно один инвариант помечен как «падает на BASE» в структурной части (INV-2). Структурная часть на BASE проходит, а падение обеспечивает R2-тест. Это расхождение с буквой спеки, его стоит учесть при ревью.
- Мой собственный баг, исправлен до финального прогона: `BASE` в тесте INV-7 не резолвился (строка `afb3ea5^`). Файл теста исправлен, логи пересняты.

## Полный вывод на REV (кратко)
```
tests/test_Q04.py ... 24 passed in 0.65s   (rev.log)
Q04_REV=5f5f119: 12 failed, 12 passed        (base.log)
```
