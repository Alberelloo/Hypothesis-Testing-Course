> Отчёт перенесён форманом из текстового ответа тестера (тестеру запрещено писать файлы отчётов). Последний круг сверху, предыдущие ниже `---`.

# Тест-отчёт Q08 (круг 2)

## Что изменено
1. `_norm_outputs` (в `tests/test_Q08.py`): text/plain, начинающийся с `interactive(`, отбрасывается; остальное сравнение строгое. Решение формана применено. Фильтр симметричен: действует и на прогон, и на сохранённый вывод.
2. Вынесена чистая функция `_mismatch_cells(run, saved)`. Её использует и тест INV-4(б) для 06, и детектор.
3. Новый детектор `test_inv_4_06_detector_mutant_saved_output_caught` (быстрый, попадает в `-k "detector"`). Контроль: без мутации расхождений нет. Мутант: один изменённый символ в stream или text/plain другой ячейки 06 (не `b11-func`/`b11-func-md`). Проверка: `_mismatch_cells` возвращает ровно эту ячейку. В прогоне мутант пришёлся на `b11-gen`, вывод stream, первый символ.
4. Информационный тест `test_info_06_diff_only_widget_reprs` заменён на `test_info_06_widget_filter_scope` (slow, сверх спеки). Он проверяет, что фильтр срабатывает ровно в `gen043` и `gen056`. Старая версия после фильтра проходила бы вхолостую.

## Прогон
Команда: `pytest tests/test_Q08.py -k "inv_4_06 or detector" -v`, с slow, `< /dev/null`, через nohup, ожидание по PID 2691554. Лог: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q08t/07_round2_inv4_06_detector.log`.

| Тест | Статус | Комментарий |
|---|---|---|
| `test_inv_4_06_executes_without_errors` | PASS | исполнение 06 без ошибок |
| `test_inv_4_06_outputs_equal_saved_rev` | PASS | было FAIL в круге 1 (`gen043`, `gen056`), теперь PASS после фильтра |
| `test_inv_4_06_detector_mutant_saved_output_caught` | PASS | контроль без мутации и поимка мутанта |

Итог: 3 passed, 27 deselected, 13.52 с.

## Что не проверялось в круге 2
- Полный набор не запускался (по указанию формана; повторит после коммита B22).
- Детекторы на BASE (`Q08_REV=50fbe27^`) и `test_info_06_widget_filter_scope` в этом круге не перепрогонялись. Правки круга 2 не трогали INV-1…INV-3, поэтому их результаты на BASE из круга 1 остаются в силе. Информационный тест `test_info_06_widget_filter_scope` ещё не запускался ни разу.

## Итоговый вердикт круга 2
- INV-4(б) для 06: закрыт, PASS на REV. Расхождение `gen043`/`gen056` было вызвано виджетами и отфильтровано по решению формана.
- Детектор мутанта: PASS, ловит изменение символа в выводе другой ячейки 06.
- Остальные инварианты без изменений относительно круга 1: INV-1, INV-2, INV-3, INV-5 — PASS; детекторы на BASE падают как требуется.
- **Вердикт тестера круга 2: ALL_PASS** для целевого набора (`inv_4_06` и `detector`). Полный набор ещё не прогнан.

Файлы: `/root/Hypothesis-Testing-Course/tests/test_Q08.py` (изменён), `/root/Hypothesis-Testing-Course/tests/README.md` (без изменений в круге 2). Ничего не закоммичено.

---

# Тест-отчёт Q08

## Сводка
- Инвариантов в спеке: 5 (INV-1…INV-5), с подпунктами (а–г и т. д.).
- Покрыто тестами: 5 из 5. Файл `tests/test_Q08.py`: 29 тестов, из них 22 быстрых и 7 slow; 4 INV-1, 2 INV-2, 2 INV-3, 7 INV-4, 4 INV-5, 10 информационных (`test_info_…`, сверх спеки, в вердикт не входят).
- Прогон на REV (`50fbe27`): 28 passed, 1 failed. Упал `test_inv_4_06_outputs_equal_saved_rev` (INV-4(б) для 06).
- Детектор на BASE (`Q08_REV=50fbe27^`, без slow): 14 failed, 8 passed, 7 deselected. Детекторы INV-1(а–г), INV-2(а, б), INV-3(б) падают, как требуется.
- Полный прогон `tests/ -q -m "not slow"`: 5 failed, 2348 passed, 2 skipped, 61 deselected. Ни один из 5 падений не относится к Q08 (см. раздел «Полный прогон»).
- **Вердикт тестера: SOME_FAIL.** Причина: INV-4(б) на 06, расхождение в `gen043` и `gen056`. Расхождение воспроизводится и на BASE, то есть код Q08 его не вносит (см. INV-4).

Файлы: тест — `/root/Hypothesis-Testing-Course/tests/test_Q08.py` (новый, не закоммичен); строка в `/root/Hypothesis-Testing-Course/tests/README.md` (добавлена в «Что уже есть»). Логи — в `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q08t/`: `01_main_all.log` (первый прогон REV), `03_main_all_rerun.log` (финальный прогон REV), `02_detector_base.log` и `04_detector_base_rerun.log` (BASE), `05_base_06_widget_check.log` (проверка 06 на BASE), `06_full_suite.log` (полный прогон).

Соглашения: `REV` = `50fbe27` (последний коммит `Q08:` с ipynb), `BASE` = `50fbe27^` = `c38ca6b`. Все тесты читают git-объекты (`git show`, `git archive`), а не рабочее дерево. Ноутбуки парсятся через json, исполняются из распакованного REV во временной папке. Ожидаемые тексты спеки (абзац 039, блок 042, строки 027, предложение в 06) читаются из `git show <последний Q08-коммит, трогавший specs/Q08.md>:specs/Q08.md`, а не копируются в тест.

## По инвариантам

### INV-1: П7 `cuped` ≡ 05 `cuped` (контент и исполняемость) — PASS (а–г)

**INV-1(а): один класс EffectResult, стоит между cell-039 и cell-040, сегмент класса равен 05 — PASS**
- Тест: `tests/test_Q08.py::test_inv_1_a_single_effectresult_cell_between_039_and_040`
- Фрагмент:
```python
hits = [c for c in cells if c["cell_type"] == "code" and "class EffectResult" in _src(c)]
assert [_cid(c) for c in hits] == [Q08_CELL]
assert ids.index(Q08_CELL) == ids.index("cell-039") + 1
assert p7_seg == seg05   # ast.get_source_segment класса EffectResult, П7 vs 05 b14-func
```
- Лог: `PASSED`. На BASE: `AssertionError: ячейки с class EffectResult: []`.

**INV-1(б): сигнатура cuped в cell-040 и cell-041 равна 05, возврат EffectResult — PASS**
- Тест: `test_inv_1_b_cuped_signature_equals_05`
- Фрагмент: сравнивается каноническая сигнатура (виды аргументов, имена, аннотации и значения по умолчанию через `ast.unparse`, `returns`).
- Лог: `PASSED`. На BASE: `AssertionError: cell-040: сигнатура ([('pos', 'df', 'pd.DataFrame', None), ('pos', 'y', 'str', None), ('pos', 'x', 'str', None)], 'pd.Series') != 05 (...)`.

**INV-1(в): исполнение в отдельном процессе, численное равенство с 05 (rel 1e-9) — PASS**
- Тест: `test_inv_1_c_executes_and_matches_05_numerically`
- Фрагмент:
```python
spec = {"p7": "\n".join(["ALPHA = 0.05", cell002, q08, cell041]), "c05": b14_func}
r = subprocess.run([VENV_PY, "-I", driver, spec_json], ...)
assert math.isclose(a[f], b[f], rel_tol=1e-9, abs_tol=1e-12)  # estimate, ci_low, ci_high, p_value, se, details
```
Данные: seed 0, n = 500/600; вторая выборка — с группой C и перемешанными строками; `conf_level` ∈ {0.95, 0.9}. `n_control`, `n_treatment`, `method`, `conf_level` — точное равенство.
- Лог: `PASSED`. На BASE тест падает (`KeyError`/нет ячейки `q08-effectresult`), что ожидаемо.

**INV-1(г): в cell-041 нет `theta` — PASS**
- Тест: `test_inv_1_d_no_theta_identifier_in_solution`
- Фрагмент: `assert "theta" not in names` (имена, аргументы, атрибуты) и `not re.search(r"\btheta\b", src)`.
- Лог: `PASSED`. На BASE: `AssertionError: идентификатор theta в cell-041`.

### INV-2: самодостаточность `b11-func` в 06 (исполняемость) — PASS (а, б)

**INV-2(а): узлы верхнего уровня до первого не-Import/ImportFrom/FunctionDef/Assign исполняются в `python -I` — PASS**
- Тест: `test_inv_2_b11_func_prefix_runs_in_clean_process`
- Фрагмент:
```python
for node in ast.parse(src).body:
    if not isinstance(node, (Import, ImportFrom, FunctionDef, Assign)): break
...
r = subprocess.run([VENV_PY, "-I", script], ...)
assert r.returncode == 0 and "INV2_OK" in r.stdout
# plan_by_weeks для conversion/arpu/check, cuped=True, required_weeks(…, 0.10): индекс [1…6], результат int или None
```
- Лог: `PASSED`. На BASE: `NameError: name 'np' is not defined` (строка `def ratio_linearized_var(y: np.ndarray, …)`), код возврата 1.

**INV-2(б): сегмент `user_table` в b11-func равен сегменту в b11-gen — PASS**
- Тест: `test_inv_2_user_table_segment_equals_b11_gen`
- Лог: `PASSED`. На BASE: `AssertionError: функция user_table: найдено 0`.

### INV-3: задание 3 П7 отвергает константу (исполняемость) — PASS (а, б)

**INV-3(а): эталон cell-026 даёт код 0 — PASS**
- Тест: `test_inv_3_reference_solution_passes`
- Фрагмент: склейка code-ячеек П7 до cell-025 (без строк с `%`/`!`), затем cell-026 (эталон), затем cell-027; `MPLBACKEND=Agg`, cwd — распакованная папка П7.
- Лог: `PASSED`. Примечание: на BASE этот тест тоже проходит, потому что BASE уже содержит верный эталон. Значит, (а) не является детектором; детектором служит (б).

**INV-3(б): заглушка `return 0.05` даёт код ≠ 0 и AssertionError — PASS**
- Тест: `test_inv_3_constant_stub_rejected`
- Фрагмент:
```python
STUB = "def aa_false_positive_rate(df, col, n_iter=2000, alpha=ALPHA, seed=0): return 0.05"
assert r.returncode != 0
assert "AssertionError" in r.stderr
```
- Лог на REV: `PASSED`. На BASE: `AssertionError: заглушка return 0.05 прошла проверку задания 3` (код 0).
- Для отчёта по спеке: значение `rate_half` эталона при α = 0.5 = **0.5125** (|Δ| = 0.0125 < 0.05, эскалация не нужна). Тест `test_info_rate_half_reference_close_to_half` PASSED.

### INV-4: исполнение П7 и 06, сохранённые выводы (охранный, slow) — FAIL (INV-4(б) для 06)

**INV-4(а): П7 исполняется целиком без ошибок — PASS** (`test_inv_4_p7_executes_without_errors`, slow)
- Лог: `PASSED`.

**INV-4(б): П7 — вывод каждой code-ячейки (stream склеен, text/plain) равен REV — PASS** (`test_inv_4_p7_outputs_equal_saved_rev`, slow)
- Фрагмент:
```python
def _norm_outputs(outputs):   # соседние stream склеиваются; image/* не сравниваются
    ...
assert not bad, f"расхождение вывода с сохранённым REV в ячейках: {bad}"
```
- Лог: `PASSED`. Склейка соседних stream-кусков нужна для cell-037 (как и просил кодер).

**INV-4(а): 06 исполняется без ошибок — PASS** (`test_inv_4_06_executes_without_errors`, slow). Лог: `PASSED`.

**INV-4(б): 06 — вывод каждой code-ячейки равен REV — FAIL** (`test_inv_4_06_outputs_equal_saved_rev`, slow)
- Лог:
```
tests/test_Q08.py::test_inv_4_06_outputs_equal_saved_rev FAILED
>       assert not bad, f"расхождение вывода с сохранённым REV в ячейках: {bad}"
E       AssertionError: расхождение вывода с сохранённым REV в ячейках: ['gen043', 'gen056']
E       assert not ['gen043', 'gen056']
```
- Разбор расхождения (diff по выводам, через `difflib`): в обеих ячейках прогон даёт `text/plain` вида `interactive(children=(FloatSlider(value=0.0, description='μ, %', …)))`, то есть repr виджета ipywidgets без менеджера виджетов. В сохранённом REV у этих ячеек нет `text/plain`.
- Не из-за Q08: на BASE тот же прогон даёт то же самое расхождение в `gen043` и `gen056` (лог `05_base_06_widget_check.log`). Q08 меняет только `b11-func` и `b11-func-md`, в этих ячейках виджетов нет.
- Информационный тест `test_info_06_diff_only_widget_reprs` (slow, PASSED) подтверждает: расхождения есть только в этих двух ячейках, и только в виде `interactive(...)` без `text/plain` на REV.
- Тест не ослаблен. Снятие расхождения требует решения по спеке: исключить виджетные выводы из сравнения так же, как картинки, либо оставить как есть. Это решение за ревьюером/форманом; сам тестер его не принимает.

**INV-4(в): cell-042 — последняя строка и вторая строка — PASS** (`test_inv_4_p7_cell042_last_lines`, slow)
- Фрагмент: `lines[-1] == "разница групп по выручке до теста (B − A): -63.1 ₽, κ = 0.237"`, `lines[1] == "с CUPED: Δ = 39.4 ₽, 95% ДИ [5.1; 73.7], p = 0.025"`.
- Лог: `PASSED`.

**INV-4 (сохранённые выводы REV = BASE) — PASS** (`test_inv_4_saved_outputs_rev_equal_base`, быстрый). На BASE проходит по построению.

**INV-4 (существующие медленные тесты B07a INV-3a/3b, B11 INV-4(a)) — PASS** (`test_inv_4_existing_slow_b07a_b11_green`, slow). Запускаются подпроцессом pytest только по трём node-id, без рекурсии в корпус.

### INV-5: структура и белый список (охранный) — PASS (4 теста)

- `test_inv_5_changed_files_within_whitelist` — PASS. Файлы коммитов `Q08:` внутри белого списка: `practice.ipynb` П7, `lecture.ipynb` 06, `specs/`, `reports/`, `docs/`, `tests/`, бэклог. `hours_canon.py`, `PLAN.md` и README вне `tests/` не тронуты.
- `test_inv_5_p7_cell_list_is_base_plus_effectresult` — PASS. Список id П7 равен BASE с `q08-effectresult` после cell-039 (на BASE, где её нет, список совпадает с BASE).
- `test_inv_5_p7_other_cells_equal_base_and_changed_keep_outputs` — PASS. Ячейки вне {cell-027, 039, 040, 041, 042, 055} равны BASE как dict; у изменённых outputs и metadata равны BASE.
- `test_inv_5_06_only_b11_func_cells_changed` — PASS. В 06 вне `b11-func-md` и `b11-func` все ячейки равны BASE как dict; у `b11-func` равны outputs и metadata.
- Лог: все четыре `PASSED`.
- Существующие быстрые `test_B07a`, `test_B11`, `test_B14a` проверяются полным прогоном (раздел ниже); отдельного теста на них в Q08 нет.

### Тесты сверх спеки (информационные, не входят в вердикт)
- `test_info_q08_cell_format` — PASS (формат ячейки: top-level id, metadata {}, outputs [], execution_count null).
- `test_info_cell039_paragraph_replaced_verbatim` — PASS (последний абзац дословно из спеки).
- `test_info_cell042_equals_spec_block` — PASS (блок побайтно равен спеке).
- `test_info_cell027_two_lines_added_verbatim` — PASS.
- `test_info_cell055_only_four_replacements` — PASS.
- `test_info_welch_diff_unchanged` — PASS.
- `test_info_no_revenue_cuped_column_read` — PASS.
- `test_info_06_b11_func_header_and_md_sentence` — PASS.
- `test_info_rate_half_reference_close_to_half` — PASS.
- `test_info_06_diff_only_widget_reprs` — PASS (slow, см. INV-4(б)).

## Детектор на BASE (`Q08_REV=50fbe27^`, без slow)
Итог: 14 failed, 8 passed, 7 deselected. Лог: `04_detector_base_rerun.log`.

| Инвариант | Статус на BASE | Причина |
|---|---|---|
| INV-1(а) | FAIL | `ячейки с class EffectResult: []` |
| INV-1(б) | FAIL | cell-040: сигнатура `(df, y, x) -> pd.Series` |
| INV-1(в) | FAIL | нет ячейки `q08-effectresult` |
| INV-1(г) | FAIL | `theta` в cell-041 |
| INV-2(а) | FAIL | `NameError: name 'np' is not defined` |
| INV-2(б) | FAIL | `user_table` в b11-func: найдено 0 |
| INV-3(а) | PASS | по построению (BASE уже содержит верный эталон), не детектор |
| INV-3(б) | FAIL | заглушка проходит, код 0 |
| INV-4 (REV = BASE) | PASS | по построению |
| INV-5 (4 теста) | PASS | по построению |

Информационные тесты на BASE: 7 FAIL, ожидаемо (они проверяют изменения, которых на BASE нет). PASS остаются `test_info_welch_diff_unchanged` и `test_info_rate_half_reference_close_to_half`.

Дополнительно: 06 slow-тест (`test_inv_4_06_outputs_equal_saved_rev`) на BASE дал тот же FAIL для `gen043`, `gen056` (лог `05_base_06_widget_check.log`). Расхождение виджетов предсуществует задаче Q08.

## Непокрытые инварианты
Все пять инвариантов покрыты машинно. Ограничения:
- INV-4(б) для 06 упал не из-за Q08, а из-за расхождения в выводе виджетов. Машинно это можно обойти только правкой спеки (исключение для виджетов), а не тестом. Решение за ревьюером/форманом.
- Численная эквивалентность INV-1(в) проверяется как прохождение порога 1e-9. Фактическое максимальное отклонение тест не печатает. Кодер сообщал 3.8e-16.

## Полный прогон
`tests/ -q -m "not slow"`: **5 failed, 2348 passed, 2 skipped, 61 deselected** за 3237 с. Лог: `06_full_suite.log`.

Падения (ни одно не из Q08):
- `tests/test_B03.py::test_inv_6_b01_b02_green`
- `tests/test_B06a.py::test_inv_6_site_builds_and_b01_b05_suites_green`
- `tests/test_B10d.py::test_inv_6_regression_tests_pass_on_head`
- `tests/test_B10d2.py::test_inv_6_regression_pytest_on_head`
- `tests/test_B12bank.py::test_inv_6_nested_not_slow_suite_without_this_file_exit_0`

Все пять — тесты, которые сами запускают корпус или сайт. Внутри вложенных прогонов `test_B01::test_inv_9_site_pages_count` давал `AssertionError: 7 != 22`, `0 != 22`, `2 != 22`, `1 != 22`, `20 != 22`, `18 != 22` — счётчик страниц `site_build` менялся между вложенными прогонами. Изолированный запуск `test_B01::test_inv_9_site_pages_count` проходит (0.25 с). Вывод: гонка вложенных прогонов, не Q08.

Оговорка о чистоте снимка: в рабочем дереве до полного прогона появились незакоммиченные правки, которые не мои: `02`, `17` и `П2` ноутбуки, два playbook-файла 17, untracked `docs/decisions/0026-b22-srm-threshold.md` (mtime 10:31:33). Они появились между моими прогонами, не во время них, но полный прогон шёл уже поверх них. Перепроверить 4 вложенных теста поштучно не удалось: каждый запускает корпус (порядка 30–50 минут). Рекомендация: повторить полный прогон на чистом дереве или после того, как B22 зафиксирует свои правки.

Мои изменения в git: `tests/test_Q08.py` (новый, untracked), `tests/README.md` (+1 строка). Курс, спеки, чужие тесты не трогались. Ничего не закоммичено. Посторонний процесс `fakelib.py` (pid 106796, от другой сессии) не трогался.
