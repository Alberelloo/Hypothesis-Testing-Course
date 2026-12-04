> Отчёт перенесён форманом из текстового ответа тестера (тестеру запрещено писать файлы отчётов). Последний круг сверху, предыдущие ниже `---`.

# Тест-отчёт Q11 (круг 2)

## Сводка
- Инвариантов в спеке (ревизия 1): 9 (INV-1…INV-8 и Q-INV-B).
- Покрыто тестами: 9 из 9. INV-5 написан, но не прогонялся тестером (см. ниже).
- Прошло / упало (не-slow, REV = HEAD = bc59e1a): 12 / 0. Один slow-тест (INV-5) не запускался.
- Детектор на BASE (`Q11_REV=c0a8e5e^`): 11 падают, 1 проходит (Q-INV-B, не зависит от ревизии).
- Вердикт тестера: ALL_PASS по прогнанной части. INV-5 не прогнан (полный набор, форман). INV-7 теперь покрыт полным путём T2.

Изменения круга 2 в `/root/Hypothesis-Testing-Course/tests/test_Q11.py` (не закоммичено):
1. `test_inv_7` дополнен полным путём T2 через `_t2_unconfirmed(md_cells, src_cells, name, indices)` из bc59e1a. Синтетика: markdown «Δ₁/δ = -0.25» с выводом «-0.25».
2. В `_rejected` для B04 (INV-4) вызов `_t2_unconfirmed()` заменён на `_t2_actual()`. Старый вызов без аргументов упал с TypeError после смены сигнатуры. Исправлено до прогона.

## Что проверяет INV-7 (круг 2)
- Тест: `tests/test_Q11.py::test_inv_7_t2_abs_only_for_three_named_tokens`
- Статус: PASS (HEAD). Детектор на BASE: FAIL (`ImportError: tests/numcheck.py нет на ревизии c0a8e5e^`, падение до проверки T2).
- Ключевое:
  - `Q11_T2_DERIVATIONS` ровно из трёх ключей (0.25, 0.50, 0.75), индекс 80, значение `("id","abs")`.
  - `_t2_unconfirmed([md «Δ₁/δ = -0.25»], [code «-0.25»], "04", [5]) == {("04","0.25")}`: индекс вне карты, токен отвергается.
  - Тот же вызов с индексом `[80]` возвращает `set()`: abs применяется, токен принимается.
  - Без `indices` (позиция 0) токен отвергается.
  - Правило `_derivations` проверено отдельно.
- Лог (HEAD, `-s`): `test_inv_7_t2_abs_only_for_three_named_tokens PASSED`.

## По инвариантам (статусы круга 2)

### INV-1: контракт numcheck на синтетике
- Тест: `test_inv_1_numcheck_contract_on_synthetic_cells`. HEAD: PASS. BASE: FAIL (`ImportError`).
- Без изменений относительно круга 1.

### INV-2: T1–T5 вызывают numcheck, старых выражений нет
- Тест: `test_inv_2_t1_t5_call_numcheck_and_drop_old_expression[T1…T5]`. HEAD: PASS ×5. BASE: FAIL ×5.
- Без изменений. Для T2 закрытие теперь проходит через `_t2_unconfirmed` и `_t2_actual`.

### INV-3: подмена 75.487 в gen039 ловится
- Тест: `test_inv_3_t1_catches_substituted_75487_in_gen039`. HEAD: PASS. BASE: FAIL (`AttributeError: ... '_inv5_violations'`).
- Лог (HEAD, `-s`): `старая подстрочная проверка на копии: «25» in out09 -> True`. Новая проверка ловит «25» и «45», старая пропускает «25».

### INV-4: Q11_UNCONFIRMED точен в пяти файлах
- Тест: `test_inv_4_q11_unconfirmed_keys_equal_rejected_tokens`. HEAD: PASS (после исправления вызова на `_t2_actual`). BASE: FAIL (`AttributeError: ... '_inv5_raw'`).
- Ключевое: единственная запись `(OlgXEQP1rjhC, "09")`, причина «(н)». Записей (в) нет.

### INV-5: весь не-slow набор возвращает 0
- Тест: `test_inv_5_full_non_slow_suite_exit_zero` (slow). НЕ ПРОГНАН тестером: полный набор запускает форман.
- Без изменений.

### Q-INV-B: файлы коммитов Q11 в пределах набора
- Тест: `test_qinv_b_q11_commit_files_within_scope`. HEAD: PASS. BASE: PASS (ожидаемо, не зависит от ревизии).
- Примечание: в круге 2 в список файлов входит `tests/test_B04.py` из bc59e1a. Он разрешён, проверка проходит.

### INV-6: разделители тысяч «1,237»
- Тест: `test_inv_6_thousands_separator_rule`. HEAD: PASS. BASE: FAIL (`ImportError`).

### INV-7: «abs» только для трёх токенов T2
- Тест: `test_inv_7_t2_abs_only_for_three_named_tokens` (см. выше). HEAD: PASS. BASE: FAIL (`ImportError`).
- Покрытие полное: и правило, и полный путь T2 на синтетике.

### INV-8: карта Q11_SOURCES точная
- Тест: `test_inv_8_q11_sources_map_exact`. HEAD: PASS. BASE: FAIL (`AttributeError: ... 'Q11_SOURCES'`).

## Прогоны круга 2 (по одному, `< /dev/null`)
1. test_Q11 не-slow, HEAD: 12 passed, 1 deselected (`q11_notslow_r2.log`).
2. Детектор, `Q11_REV=c0a8e5e^`: 11 failed, 1 passed (`q11_detector_base_r2.log`).

Пять файлов (B16, B04, B06c, B10d2, B11) в этом круге не перегонялись: в круге 1 они прошли, B04 изменён коммитом bc59e1a. Если нужен свежий прогон B04 (16 passed, 2 deselected в круге 1), его надо запустить отдельно.

## Непокрытые инварианты
- INV-5 не прогнан тестером. Для закрытия нужен полный прогон формана, включая `test_inv_5_full_non_slow_suite_exit_zero`.
- Детектора «версия этапа 1» для INV-6 в git нет, поэтому проверяется только BASE (ImportError).

## Логи
Каталог: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q11t/`
- Круг 2: `q11_notslow_r2.log`, `q11_detector_base_r2.log`.
- Круг 1 (для сравнения): `q11_notslow.log`, `q11_notslow_s.log`, `q11_detector_base.log`, `b16_notslow.log`, `b04_notslow.log`, `b06c_notslow.log`, `b10d2_notslow.log`, `b11_notslow.log`.

Коммит не делал. Файлы курса не менял. `tests/test_Q10.py` и строку Q10 в `tests/README.md` не трогал.

---

# Тест-отчёт Q11

## Сводка
- Инвариантов в спеке (ревизия 1): 9 (INV-1…INV-8 и Q-INV-B).
- Покрыто тестами: 9 из 9. INV-5 написан, но не прогонялся тестером (см. ниже).
- Прошло / упало (не-slow, REV = HEAD): 12 / 0. Один slow-тест (INV-5) не запускался.
- Детектор на BASE (`Q11_REV=c0a8e5e^`): 11 падают, 1 проходит (Q-INV-B, см. примечание).
- Вердикт тестера: ALL_PASS по прогнанной части. INV-5 не прогнан, INV-7 покрыт частично.

Файлы: `/root/Hypothesis-Testing-Course/tests/test_Q11.py` (новый, не закоммичен), строка в `/root/Hypothesis-Testing-Course/tests/README.md` (после чужой строки про test_Q10, сама чужая строка не тронута). `reports/tester-Q11.md` не записывал: по правилам окружения отчёты возвращаются текстом.

Загрузка: тесты читают код по ревизии через `git show` и исполняют его в отдельном модуле (без `sys.modules`). Поэтому `Q11_REV=<BASE>` даёт настоящий детектор, а не проверку рабочего дерева.

## По инвариантам

### INV-1: контракт numcheck на синтетике (крит. 1)
- Тест: `tests/test_Q11.py::test_inv_1_numcheck_contract_on_synthetic_cells`
- Статус: PASS (HEAD). Детектор BASE: FAIL (`ImportError: tests/numcheck.py нет на ревизии c0a8e5e^`).
- Ключевое: все пункты (а)–(ж) выполняются. Ловушка (а) подтверждена: `confirm("25%", [B])` с ячейкой «0.251» даёт True, а с ячейкой «share 0.5» даёт False.
- Лог (HEAD): `test_inv_1_numcheck_contract_on_synthetic_cells PASSED`

### INV-2: T1–T5 вызывают numcheck, старых выражений нет (крит. 2)
- Тест: `tests/test_Q11.py::test_inv_2_t1_t5_call_numcheck_and_drop_old_expression[T1…T5]`
- Статус: PASS ×5 (HEAD). Детектор BASE: FAIL ×5.
- Ключевое: для каждой строки проверяется закрытие функции (сама функция плюс вызываемые ею модульные функции по AST). Для T1 дополнительно проверяется `_inv5_violations`.
- Лог (BASE): `AssertionError: T1: в закрытии test_inv_5_numbers_confirmed_by_09_outputs нет вызова numcheck`. Аналогично T2–T5 (в T4/T5 функция `unsupported_numbers`).
- Примечание: T2 вызывает numcheck через `_t2_unconfirmed`, а не напрямую. Поэтому проверка идёт через закрытие, а не только по самой функции.

### INV-3: подмена 75.487 в gen039 ловится (крит. 3)
- Тест: `tests/test_Q11.py::test_inv_3_t1_catches_substituted_75487_in_gen039`
- Статус: PASS (HEAD). Детектор BASE: FAIL (`AttributeError: module 'test_B16@c0a8e5e' has no attribute '_inv5_violations'`).
- Ключевое на HEAD: после подмены 75.487 и 54.749 на 70.000 в gen039 возвращаются нарушения «25» и «45» из qgGVBSLFD-vb. Ячейка с «0.251» остаётся.
- Лог (HEAD, `-s`):
  ```
  нарушения на копии с подменой:
     qgGVBSLFD-vb: «25» — «…т в мощности (78%) и экономит в среднем 25% выборки при MDE и …»
     qgGVBSLFD-vb: «45» — «…кономит в среднем 25% выборки при MDE и 45% при эффекте в 1.5 …»
  старая подстрочная проверка на копии: «25» in out09 -> True
  ```
- Итог по критерию 3: новая проверка ловит подмену, старая подстрочная на той же копии пропускает «25» (печатается `True`, как и требует спека: информационно, без assert).

### INV-4: Q11_UNCONFIRMED точен в пяти файлах (крит. 4)
- Тест: `tests/test_Q11.py::test_inv_4_q11_unconfirmed_keys_equal_rejected_tokens`
- Статус: PASS (HEAD). Детектор BASE: FAIL (`AttributeError: ... has no attribute '_inv5_raw'`).
- Ключевое: единственная запись — `(OlgXEQP1rjhC, "09")` с причиной «(н)…». Записей (в) нет. Для B04, B06c, B10d2, B11 словаря нет, и отвергаемых токенов там тоже нет.
- Интерпретация: «ключи во всех пяти файлах равны {(OlgXEQP1rjhC,"09")}» понято как объединение ключей по файлам.

### INV-5: весь не-slow набор возвращает 0 (крит. 5)
- Тест: `tests/test_Q11.py::test_inv_5_full_non_slow_suite_exit_zero` (помечен `slow`)
- Статус: НЕ ПРОГНАН тестером. По указанию полный набор запускает форман. В slow-прогоне тест снят (`--collect-only -m slow` показывает 1 из 13; тест собран, но не выполнялся). Детектора на BASE не делалось.
- Код теста готов: `subprocess` с `stdin=DEVNULL`, `pytest -m "not slow" -q tests/`, проверка кода 0 и «N passed».

### Q-INV-B: файлы коммитов Q11 в пределах набора (структурный)
- Тест: `tests/test_Q11.py::test_qinv_b_q11_commit_files_within_scope`
- Статус: PASS (HEAD). Детектор BASE: PASS (ожидаемо).
- Примечание: тест не зависит от ревизии (он смотрит на коммиты «Q11:»). Поэтому детектора на BASE у него нет, и это не дефект. Q-INV-A и Q-INV-D покрыты той же проверкой: `hours_canon.py` и ноутбуки в файлах коммита не встречаются.

### INV-6: разделители тысяч «1,237» (ревизия 1, R1)
- Тест: `tests/test_Q11.py::test_inv_6_thousands_separator_rule`
- Статус: PASS (HEAD). Детектор BASE: FAIL (`ImportError`, numcheck на BASE нет).
- Ключевое: `parse_token("1,237") == (1237, 0)`, `parse_token("19,785.5") == (19785.5, 1)`, `output_numbers(L) == [1237]`.
- Ограничение: детектор «версия этапа 1, без R1» (`output_numbers(L) = [1, 237]`) в git не лежит, поэтому на нём тест не прогонялся.

### INV-7: «abs» только для трёх токенов T2 (ревизия 1, R3)
- Тест: `tests/test_Q11.py::test_inv_7_t2_abs_only_for_three_named_tokens`
- Статус: PASS (HEAD). Детектор BASE: FAIL (`ImportError`).
- Ключевое: `Q11_T2_DERIVATIONS` ровно из 3 ключей с токенами {0.25, 0.50, 0.75}, одна ячейка 80, значение `("id","abs")`. Синтетика: `"0.25"` вне карты с выводом `-0.25` отвергается, в карте подтверждается.
- Покрытие частичное: спека предписывала вынести шаг сверки в `_t2_unconfirmed(md_cells, src_cells)`. Кодер этого не сделал, поэтому полный путь T2 на синтетике не вызывается. Проверены правило `_derivations` и numcheck на тех же данных.

### INV-8: карта Q11_SOURCES точная (ревизия 1, R2)
- Тест: `tests/test_Q11.py::test_inv_8_q11_sources_map_exact`
- Статус: PASS (HEAD). Детектор BASE: FAIL (`AttributeError: ... no attribute 'Q11_SOURCES'`).
- Ключевое: `qgGVBSLFD-vb → (gen039,)`, `b16-reserve-result-md → (b16-reserve-code, gen039)`, `b16-reserve-md → (b16-reserve-code,)`, остальные ключи как в теле спеки (всего 7).

## Непокрытые инварианты
- INV-5 не прогонялся тестером (полный набор, по указанию формана). Для закрытия нужен полный прогон формана, который включает `test_inv_5_full_non_slow_suite_exit_zero`.
- INV-7 покрыт частично: полный путь T2 на синтетике не вызывается, потому что шаг сверки не вынесен в `_t2_unconfirmed(md_cells, src_cells)`. Это расхождение со спекой, решать кодеру или форману.
- Детектор «версия этапа 1» для INV-6 в git отсутствует, поэтому проверяется только BASE (ImportError).

## Прогоны пяти затронутых файлов (не-slow, HEAD)
- `test_B16.py`: 22 passed, 5 deselected.
- `test_B04.py`: 16 passed, 2 deselected.
- `test_B06c.py`: 14 passed, 2 deselected.
- `test_B10d2.py`: 79 passed.
- `test_B11.py`: 72 passed, 1 deselected.

## Пути к логам
Каталог: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q11t/`
- `q11_notslow.log`: test_Q11 не-slow, HEAD, 12 passed.
- `q11_notslow_s.log`: то же с `-s` (печатные значения INV-3).
- `q11_detector_base.log`: test_Q11 не-slow с `Q11_REV=c0a8e5e^`, 11 failed, 1 passed (Q-INV-B).
- `b16_notslow.log`, `b04_notslow.log`, `b06c_notslow.log`, `b10d2_notslow.log`, `b11_notslow.log`: пять затронутых файлов.

Коммит не делал, файлы курса не менял, `tests/test_Q10.py` не трогал.
