# Тест-отчёт B15b

> Отчёт перенесён форманом из финального сообщения тестера (тестер не пишет .md-отчёты). Пункт 2 «Расхождений» возник из формулировки задания формана («ровно три подстановки» = три пары в двух ячейках, как в спеке), расхождения со спекой нет.

**Вердикт тестера: SOME_FAIL** (нет падений на REV, но есть расхождения спеки с фактами и два пункта, которые тест не может проверить полностью. Подробности ниже.)

## Сводка
- Инвариантов в части B15b: INV-3…INV-7 (6 инвариантов) плюс границы коммита (bnd_1…bnd_3)
- Покрыто тестами: 6 из 6 инвариантов; INV-7 покрыт для 10, для П4 неприменим (тяжёлых ячеек нет)
- Прошло / упало на REV `82d519f`: not-slow 15 / 0, slow 3 / 0; полный корпус `-m "not slow"`: 2003 passed, 2 skipped
- Детектирующая сила, `B15B_REV=82d519f^` (состояние до задачи): 11 failed, 4 passed (ожидаемо: проходят только bnd_1, bnd_2 и два теста, которые на неизменённом состоянии тривиально равны BASE)
- Регрессия B15a: `tests/test_B15a.py` 63 passed; тест «нет b15-fast* в B15a» читает `3eea38a` и от B15b не зависит
- Вердикт тестера: **SOME_FAIL** по причинам ниже (не по коду, а по спеке/ADR)

Файлы: тест `/root/Hypothesis-Testing-Course/tests/test_B15b.py`, строка в `/root/Hypothesis-Testing-Course/tests/README.md` (строка 94, «Что уже есть»). Ничего не закоммичено.

## Расхождения, которые надо решить (вердикт SOME_FAIL)

1. **INV-6 «три ячейки anywidget с error в BASE» — неверно.** В `d4f50eb` ни одна ячейка лекции 10 не содержит error-вывода. Три `ImportError` (`Please install anywidget…`) лежат в `metadata.widgets` как осиротевшие модели OutputModel; ни одна ячейка на них не ссылается. Поэтому тест считает допустимое множество error-ячеек пустым. ADR 0019 («ошибки ImportError в трёх ячейках») и спека («в 10 — три ячейки anywidget») описывают это неточно. Исправить формулировку в ADR/спеке, не в тесте.
2. **«Ровно три подстановки в 10»** (ваша формулировка) и спека: в коде шесть вхождений `A if FAST else B` — три пары (31/71, 31/70, 3000/15000) в двух ячейках (`code-heatmap`, `code-powerloss-heatmap`). Тест проверяет именно это. Если имелось в виду «три вхождения», это противоречит спеке (обе карты нужны).
3. **Лекция 13 уже содержит `FAST = True`** (введён B10c, коммит `e41f5b5`), не B15. Тест «ноутбуки с FAST» поэтому опирается на `b15-fast*` и `COURSE_FAST`, а 13 проверяется побайтно с BASE. Стоит отметить в спеке B15c, что в 13 «FAST не добавляется» неверно: он уже есть.
4. **Ограничение ADR-проверок.** INV-5 (отношение FAST/полный ≤ 0.5) и INV-7 для таблицы ADR проверяют числа, записанные кодером; полный режим тестер не перезапускал (по ТЗ). Значения: `code-heatmap` 77.0/226.8 ≈ 0.34, `code-powerloss-heatmap` 67.5/168.2 ≈ 0.40, контрольные 68.0 и 70.7 тоже ≤ 0.5.

## По инвариантам

### Границы коммита (спека «Границы»)
- `test_bnd_1_task_files_within_whitelist` — PASS. Файлы коммитов «B15b:» внутри белого списка.
- `test_bnd_2_only_lecture10_notebook_changed_p4_and_13_untouched` — PASS. Меняется только ноутбук 10; П4 (ноутбук и README) и 13 вне задачи.
- `test_bnd_3_adr_0019_section_on_rev` — PASS.

### INV-3: структура FAST-ячеек (ноутбук 10, П4, 13 побайтно)
- Тесты: `test_inv_3_fast_notebooks_at_rev_are_exactly_lecture10`, `test_inv_3_fast_note_and_cell_exact_single_source[10]`, `test_inv_3_fast_position_after_imports_and_before_first_use`, `test_inv_3_fast_default_is_false_and_env_switch_works`, `test_inv_3_other_notebooks_and_p4_readme_byte_equal_base`
- Статус: PASS (все пять)
- Код, ключевые строки (полный файл — в `tests/test_B15b.py`):
```python
FAST_SRC = (
    "import os\n"
    "\n"
    "# FAST = True — быстрый режим: меньше повторов в тяжёлых симуляциях (см. оговорку выше).\n"
    "FAST = os.environ.get(\"COURSE_FAST\", \"0\") == \"1\""
)
...
def test_inv_3_fast_default_is_false_and_env_switch_works():
    cell = _find(_nb(REV_NB, NB10)["cells"], FAST_ID)
    code = _src(cell) + "\nprint(FAST)\n"
    for env_val, want in ((None, "False"), ("1", "True")):
        ...
        out = subprocess.run([sys.executable, "-I", "-c", code], ...).stdout.strip()
        assert out == want
```
- Лог (not-slow, фрагмент): `test_inv_3_fast_notebooks_at_rev_are_exactly_lecture10 PASSED`, `test_inv_3_fast_note_and_cell_exact_single_source[…/10…] PASSED`, `test_inv_3_fast_position_after_imports_and_before_first_use PASSED`, `test_inv_3_fast_default_is_false_and_env_switch_works PASSED`, `test_inv_3_other_notebooks_and_p4_readme_byte_equal_base PASSED`.

### INV-4: обратная подстановка даёт BASE
- Тесты: `test_inv_4_only_substitutions_vs_base[10]`, `test_inv_4_substitution_counts`
- Статус: PASS
- Код: `r_src = SUB_RE.sub(r"\2", _src(r))`; `assert r_src == _src(b)`; outputs/execution_count/metadata/id — сравнением канонического JSON (68 ячеек после удаления `b15-*`, совпадают с BASE).
- Лог: `test_inv_4_only_substitutions_vs_base[…10…] PASSED`, `test_inv_4_substitution_counts PASSED`.

### INV-5: значения подстановок и ADR
- Тесты: `test_inv_5_substitution_values_and_bounds`, `test_inv_5_adr_fast_rows_equal_substitution_cells_and_not_touch_byte_equal`, `test_inv_5_adr_p4_line_names_cell_and_timings`, `test_inv_5_adr_ratio_fast_vs_full_at_most_half`
- Статус: PASS (все четыре)
- Ключ: `PATTERNS_10 = [("31","71"), ("31","70"), ("3000","15000")]`, `HEAVY_10 = ["code-heatmap","code-powerloss-heatmap"]`, `NOT_TOUCH_10 = ["code-inflation"]`; ADR-строки FAST — ровно эти две; `code-inflation` побайтно = BASE; П4: строка «тяжёлых нет … cell-082 индекс 83» соответствует фактическому индексу 83 в П4.
- Тест ADR-отношения: `full, fast = rows[cid][0], rows[cid][1]`; `for t in fast: assert t <= 0.5 * full`.
- Лог: `test_inv_5_substitution_values_and_bounds PASSED`, `test_inv_5_adr_fast_rows_equal_substitution_cells_and_not_touch_byte_equal PASSED`, `test_inv_5_adr_p4_line_names_cell_and_timings PASSED`, `test_inv_5_adr_ratio_fast_vs_full_at_most_half PASSED`.

### INV-6: исполнение лекции 10, COURSE_FAST=1 (slow)
- Тесты: `test_inv_6_slow_no_new_errors_and_asserts_pass`, `test_inv_6_slow_heatmaps_le_120s_and_other_substituted_le_30s`
- Статус: PASS (оба). Прогон nbclient, `allow_errors=True`, `record_timing=True`, `timeout=600`, без MPLBACKEND, фикстура — один прогон на модуль.
- Код (фрагмент):
```python
mp.setenv("COURSE_FAST", "1")
mp.delenv("MPLBACKEND", raising=False)
client = NotebookClient(nb, timeout=600, kernel_name="python3", allow_errors=True, record_timing=True, ...)
client.execute()
...
assert fresh <= base_err   # base_err = пусто, см. расхождение 1
...
assert times[cid] <= 120
```
- Лог: `test_inv_6_slow_no_new_errors_and_asserts_pass PASSED`, `test_inv_6_slow_heatmaps_le_120s_and_other_substituted_le_30s PASSED`; время прогона модуля 220.06 с. Точные времена карт в лог не выводились (тест их не печатает); проверено только ≤ 120 с.

### INV-7: качественные выводы
- Тесты: `test_inv_7_slow_heatmap_lines_qualitative` (slow, на исполнении), `test_inv_7_adr_qualitative_values_within_tolerance` (по ADR)
- Статус: PASS (оба). Экономия на диагонали ⊂ [0.5, 8] %, минимум > 0; падение мощности у θ_MDE < 5 п.п.
- Для П4: по спеке строк не требуется (тяжёлых ячеек нет, см. `test_inv_5_adr_p4_line…`).
- Лог: `test_inv_7_slow_heatmap_lines_qualitative PASSED`, `test_inv_7_adr_qualitative_values_within_tolerance PASSED`.

## Непокрытые инварианты
- INV-6 для «карт ≤ 120 с» и отношения FAST/полный проверяются по измерениям этой машины; повторное полное исполнение не делалось (по ТЗ).
- INV-7: числа не сравниваются с BASE (дрейф numpy). Проверяется только смысл строк.

## Полный лог прогона
Файлы полных логов (в scratchpad, не в репозитории):
- not-slow B15b: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/tester-B15b/notslow2.log`
- slow B15b: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/tester-B15b/slow1.log` — `3 passed, 15 deselected in 220.06s`
- детектирующая сила `B15B_REV=82d519f^`: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/tester-B15b/detect_parent.log` — `11 failed, 4 passed, 3 deselected`
- полный корпус `-m "not slow"`: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/tester-B15b/full_notslow2.log` — `2003 passed, 2 skipped, 37 deselected in 1301.63s`

Два замечания по процессу. Первый полный прогон убит моим внешним `timeout 590` на 57 % (rc=124), он не завершился; повторный прогон без внешнего таймаута прошёл. Во время разработки тестов я дважды ошибся сам (детекция FAST цепляла ячейки B15a `b15-session-break`; сравнение id ячейки П4 через `metadata.id` вместо `id`) и исправил тесты, не трогая спеку.
