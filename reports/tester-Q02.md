# Тест-отчёт Q02 (круг 3)

> Отчёт перенесён форманом. Дополнение формана: `test_B12bank` перезапущен отдельно (без параллельных прогонов, stdin из /dev/null) — **74 passed, 1 deselected** (639 с); падение в прогоне тестера — гонка двух одновременных сборок `site_build/` (`Directory not empty: 'bank'`), не Q02 (кандидат Q10).

Вердикт: INV-4 ревизии 2 проверен и проходит, детектор мутации ловит. Цепочка `test_B12bank.py` не ушла: 1 тест из 74 падает (`test_inv_6_nested_not_slow_suite_without_this_file_exit_0`), причина не из Q02. Коммитов не делал, курс не трогал.

## Что изменено в этом круге
- `tests/test_Q02.py`: ревизия 2 уже была в файле с прерванного запуска. Проверил, что она соответствует спеке, и оставил как есть:
  - `md_units(src)` режет source по `"\n\n"`, затем по `LIST_ITEM_SPLIT = \n(?=[ \t]*(?:\d+\.|[*+-])[ \t])`.
  - `cuped_theta_unit_violations(src)` проверяет (а) блок с `cuped` (без регистра) и θ/`\theta` одновременно и (б) блок с θ/`\theta` без «эффект».
  - `test_inv_4_corpus_theta_is_effect_in_06_and_10` применяет функцию к `06/b11-intro`, `06/b11-summary`. Проверка `10/b14-func` не менялась. Ветки `item_hits`/`warnings` в INV-4 нет.
  - `test_inv_4_detector_mutated_item2_summary_fails` в памяти заменяет пункт 2 `b11-summary` и требует срабатывания. Исходная копия на BASE проходит.
- `tests/README.md`: в строке `test_Q02` INV-4 дополнен корпусной проверкой (ревизия 2). Добавлена запись «История правок: Q02 (круг 3, ревизия 2 спеки)» с единицей проверки markdown-блок и пояснением, что это не ослабление.

## Логи

`.venv-tests/bin/pytest -q tests/test_Q02.py -m "not slow"` (REV по умолчанию):
```
34 passed, 2 deselected in 4.36s   (exit 0)
```

`pytest -v tests/test_Q02.py -k "inv_4_corpus_theta or inv_4_detector_mutated"`:
```
tests/test_Q02.py::test_inv_4_corpus_theta_is_effect_in_06_and_10 PASSED
tests/test_Q02.py::test_inv_4_detector_mutated_item2_summary_fails PASSED
2 passed, 34 deselected in 0.16s
```

Проверка детектора по значениям (отдельный скрипт, без записи ноутбука):
```
BASE violations: []
MUTANT violations: ["блок с CUPED и θ: '2. **CUPED** с коэффициентом $\\theta$.'",
                    "блок с θ без «эффект»: '2. **CUPED** с коэффициентом $\\theta$.'"]
REV b11-intro: []
```

`Q02_REV=e314cd5^ pytest -q tests/test_Q02.py -m "not slow"`: 20 failed, 14 passed. Падают настоящие проверки INV-1, INV-2, INV-3 и INV-4 (множество ячеек, θ в 05, банк, П3/П7). Проверка блоков 06/10 на этом состоянии проходит, потому что 06 и 10 в задаче не менялись. Ловит её детектор мутации (проходит).

`pytest -q tests/test_B12bank.py -m "not slow"` (запущено в фоне, PID 1967661):
```
FAILED tests/test_B12bank.py::test_inv_6_nested_not_slow_suite_without_this_file_exit_0
1 failed, 73 passed, 1 deselected in 653.53s (0:10:53)
```
Вложенный `pytest tests/ -m "not slow" --ignore=tests/test_B12bank.py` возвращает код 1. В его выводе падают `test_B01::test_inv_9_site_pages_count` (`0 != 22`, потом `1 != 22`), `test_B10d::test_inv_6_site_builds` и `test_B10d2::test_inv_6_regression_pytest_on_head`. В ошибке сборки `OSError: [Errno 39] Directory not empty: 'bank'` в `_rmtree_safe_fd`. Одиночный `python3 site/build_site.py` сейчас возвращает 0. Причину не установил. Гипотеза: вложенные прогоны сборки конфликтуют по `site_build/`. Это тест и сборка, которыми владеет B12bank и остальные задачи, не Q02. Кандидат на эскалацию по правилу трёх кругов, а не правка тестов Q02.

Логи в scratchpad: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/b12.log`, `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q02_base.log`.

## Непокрытое и оговорки
- `tests/README.md` правился после прогона B12bank. Тесты, которые читают этот файл, в B12bank не участвуют, но повторного прогона после правки не делал.
- `test_inv_5_slow_*` (`-m slow`) не запускались по условию круга.

---

# Тест-отчёт Q02 (круг 2)

> Отчёт перенесён форманом из финального сообщения тестера (тестер не пишет .md-отчёты). Отчёт круга 1 — ниже, после разделителя.

## Сводка
- Инвариантов в спеке: 6 (INV-1…INV-6), плюс дополнения «Ревизии 1» (R1, R4; дополнения INV-3, INV-4, INV-5, INV-6)
- Покрыто тестами: 6 из 6 инвариантов; все дополнения ревизии покрыты
- Прошло / упало, `tests/test_Q02.py`, не-slow, REV = 0416bdf: 32 / 1
- Slow (05 и П7 до `cell-042`): 2 / 0
- Полный корпус `pytest tests/ -q -m "not slow"`: 2165 passed, 2 failed, 2 skipped, 45 deselected (1407.53 с). Один провал мой (тот же тест, что выше), второй каскадный (см. ниже)
- Детектор на `Q02_REV=e314cd5^`: 21 failed, 12 passed (ожидаемое падение тестов ревизии)
- Вердикт тестера: **SOME_FAIL**

**Причина SOME_FAIL.** Тест `test_inv_4_corpus_theta_is_effect_in_06_and_10` (INV-4, ревизия 1, часть про `b11-intro`/`b11-summary`) падает по букве спеки. Блок «абзац (между пустыми строками)» в `06/b11-summary` содержит весь нумерованный список из пяти пунктов, и в пункте 1 стоит `$P_\pi(\theta\ge\mathrm{MDE})$` (эффект), а CUPED — в пункте 2. Литеральное условие спеки нарушено. По смыслу θ здесь не коэффициент CUPED, а проверка «по пунктам списка» проходит (информационная проверка, `UserWarning`). Решение, переопределять ли «абзац» или переписать текст, за архитектором. Тест я не смягчал.

**Каскадный провал.** `tests/test_B12bank.py::test_inv_6_nested_not_slow_suite_without_this_file_exit_0` запускает вложенный `pytest tests/ -m "not slow"`. Вложенный прогон включает `test_Q02.py` и падает из-за того же теста. Сам B12bank этим не нарушен.

**Примечание о BASE.** `BASE` = `e314cd5^` = `3673885589b83fb05b942fdbf9f0e7fc79e5888b`, то есть `Q02_REV=e314cd5^` и «на BASE» — одно и то же состояние. Детекторные тесты (`*_detector_*`) вычисляют предикаты на BASE независимо от `Q02_REV`, поэтому они прошли и в дефолтном прогоне, и в прогоне с `Q02_REV`.

## По инвариантам

Тесты INV-1…INV-6 круга 1 без изменений кода (строки файла — в `tests/test_Q02.py`): код не менялся, поэтому ниже дан статус и лог. Изменённые и новые тесты приведены полностью.

### INV-1: ячейка `q02-ml-mcse` (контентный, крит. 1)
- Тесты: `test_inv_1_cell_exists_once_in_place_and_structure` (стр. 577), `test_inv_1_values_consistent_with_saved_ml_output` (584), `test_inv_1_detector_power_on_base` (591), `test_inv_1_saved_outputs_have_mcse_and_se_sd_labels` (597)
- Статус: PASS (структура и значения); детектор PASS
- Лог (дефолтный прогон):
```
test_inv_1_cell_exists_once_in_place_and_structure PASSED
test_inv_1_values_consistent_with_saved_ml_output PASSED
test_inv_1_detector_power_on_base PASSED
test_inv_1_saved_outputs_have_mcse_and_se_sd_labels PASSED
```

#### `test_inv_1_metadata_id_and_no_top_level_id` (новый, ревизия 1, R1) — стр. 789
```python
def test_inv_1_metadata_id_and_no_top_level_id():
    """INV-1 (ревизия 1, R1): metadata.id = q02-ml-mcse ровно у одной ячейки; ни у одной ячейки 05 на REV нет
    top-level поля id (схема nbformat 4.0 его не допускает)."""
    nb = _nb(REV)
    errs = []
    top = [i for i, c in enumerate(nb["cells"]) if "id" in c]
    if top:
        errs.append(f"у ячеек 05 есть top-level id (индексы {top[:10]}), схема 4.0 его не допускает")
    n = sum(1 for c in nb["cells"] if _cid(c) == NEW_ID)
    if n != 1:
        errs.append(f"ячеек с metadata.id «{NEW_ID}»: {n}, ожидалась 1")
    assert not errs, "\n".join(errs)
```
- Статус: PASS
- Лог: `test_inv_1_metadata_id_and_no_top_level_id PASSED`

### INV-2: текст `1c0e85bfa1b6` (контентный, крит. 2)
- Тесты: `test_inv_2_r2_text_required_and_forbidden_phrases` (604), `test_inv_2_new_numbers_match_q02_output_and_gaps_present` (615), `test_inv_2_detector_power_on_base` (624)
- Статус: PASS (все три)
- Лог:
```
test_inv_2_r2_text_required_and_forbidden_phrases PASSED
test_inv_2_new_numbers_match_q02_output_and_gaps_present PASSED
test_inv_2_detector_power_on_base PASSED
```

### INV-3: структура ячеек 05 (структурный, крит. 4) + дополнение ревизии 1 для П3/П7
- Тесты: `test_inv_3_ids_and_cells_outside_set_equal_base` (632), `test_inv_3_detector_power_on_mutated_outside_cell` (640) — PASS; новые ниже
- Лог:
```
test_inv_3_ids_and_cells_outside_set_equal_base PASSED
test_inv_3_detector_power_on_mutated_outside_cell PASSED
```

#### `test_inv_3_p3_p7_cells_equal_base_after_pairs` (новый, ревизия 1, R4) — стр. 804
```python
@pytest.mark.parametrize("path", [P3, P7], ids=["P3", "P7"])
def test_inv_3_p3_p7_cells_equal_base_after_pairs(path):
    """INV-3 (ревизия 1): П3/П7 на REV: список id, nbformat, nbformat_minor, metadata — как в BASE; ячейки вне R4
    побайтно (json sort_keys) как в BASE; ячейки R4 = BASE после пар old→new (разбиение на строки как в BASE)."""
    errs = r4_violations(_nb_at(BASE, path), _nb_at(REV, path), path)
    assert not errs, "\n".join(errs)
```
- Статус: PASS (P3 и P7)
- Лог:
```
test_inv_3_p3_p7_cells_equal_base_after_pairs[P3] PASSED
test_inv_3_p3_p7_cells_equal_base_after_pairs[P7] PASSED
```

#### `test_inv_3_p3_p7_numstat_base_to_rev` (новый, ревизия 1) — стр. 812
```python
def test_inv_3_p3_p7_numstat_base_to_rev():
    """INV-3 (ревизия 1): git diff --numstat BASE REV: П3 «2 2», П7 «5 5»."""
    got3, got7 = numstat(BASE, REV, P3), numstat(BASE, REV, P7)
    assert got3 == (2, 2), f"П3 numstat {got3}, ожидалось (2, 2)"
    assert got7 == (5, 5), f"П7 numstat {got7}, ожидалось (5, 5)"
```
- Статус: PASS
- Лог: `test_inv_3_p3_p7_numstat_base_to_rev PASSED`

#### `test_inv_3_detector_p3_p7_r4_on_base` (новый, детектор) — стр. 819
```python
@pytest.mark.parametrize("path", [P3, P7], ids=["P3", "P7"])
def test_inv_3_detector_p3_p7_r4_on_base(path):
    """INV-3 (детектор, ревизия 1): на BASE пары R4 не применены — проверка обязана падать."""
    errs = r4_violations(_nb_at(BASE, path), _nb_at(BASE, path), path)
    assert errs, f"детектор R4 не сработал на BASE ({path})"
```
- Статус: PASS (детектор срабатывает на BASE)
- Лог: `test_inv_3_detector_p3_p7_r4_on_base[P3] PASSED`, `[P7] PASSED`

### INV-4: θ → κ (контентный, крит. 3) + расширение на корпус (ревизия 1)
- Тесты круга 1: `test_inv_4_no_theta_in_code_source_and_text_outputs`, `test_inv_4_theta_in_markdown_only_in_one_disclaimer_paragraph`, `test_inv_4_r3_markdown_cells_contain_kappa_and_no_dollar_k`, `test_inv_4_saved_dced_stream_has_kappa_label`, `test_inv_4_bank_question3_has_kappa_and_no_theta`, `test_inv_4_detector_power_on_base` — PASS (код без изменений)
- Лог:
```
test_inv_4_no_theta_in_code_source_and_text_outputs PASSED
test_inv_4_theta_in_markdown_only_in_one_disclaimer_paragraph PASSED
test_inv_4_r3_markdown_cells_contain_kappa_and_no_dollar_k PASSED
test_inv_4_saved_dced_stream_has_kappa_label PASSED
test_inv_4_bank_question3_has_kappa_and_no_theta PASSED
test_inv_4_detector_power_on_base PASSED
```

#### `test_inv_4_corpus_cuped_theta_cells_equal_expected_set` (новый, ревизия 1) — стр. 827
```python
def test_inv_4_corpus_cuped_theta_cells_equal_expected_set():
    """INV-4 (ревизия 1): множество ячеек *.ipynb Курса I на REV, где есть cuped и θ/\\theta одновременно, равно
    {05 543487322d1f, 06 b11-intro, 06 b11-summary, 10 b14-func}. В П3 и П7 θ нет."""
    got = cuped_theta_cells(REV)
    assert got == EXP_CUPED_THETA, f"лишние: {sorted(got - EXP_CUPED_THETA)}; отсутствуют: {sorted(EXP_CUPED_THETA - got)}"
```
- Статус: PASS
- Лог: `test_inv_4_corpus_cuped_theta_cells_equal_expected_set PASSED`

#### `test_inv_4_corpus_theta_is_effect_in_06_and_10` (новый, ревизия 1) — стр. 834. **FAIL**
```python
def test_inv_4_corpus_theta_is_effect_in_06_and_10():
    """INV-4 (ревизия 1): в b11-intro и b11-summary ни один абзац не содержит одновременно CUPED и θ/\\theta;
    в b14-func каждая строка с θ содержит «эффект» и не содержит cuped."""
    errs = []
    item_hits = []  # информационно: то же, но по пунктам нумерованного списка внутри блока
    for key, cid in (("06", "b11-intro"), ("06", "b11-summary")):
        for para in _src(_cell_at(REV, key, cid)).split("\n\n"):
            if "cuped" in para.lower() and (THETA in para or "\\theta" in para):
                errs.append(f"{key}/{cid}: абзац с CUPED и θ: {para[:60]!r}")
                for item in re.split(r"\n(?=\d+\. )", para):
                    if "cuped" in item.lower() and (THETA in item or "\\theta" in item):
                        item_hits.append(f"{key}/{cid}: пункт с CUPED и θ: {item[:60]!r}")
    if errs and not item_hits:
        warnings.warn("INFO: при разбиении по пунктам списка совпадений CUPED и θ нет "
                      "(блок «абзац» здесь — нумерованный список)")
    for line in _src(_cell_at(REV, "10", "b14-func")).split("\n"):
        if (THETA in line or "\\theta" in line) and ("эффект" not in line or "cuped" in line.lower()):
            errs.append(f"10/b14-func: строка с θ не про эффект или с cuped: {line[:60]!r}")
    assert not errs, "\n".join(errs)
```
- Статус: **FAIL**
- Лог:
```
test_inv_4_corpus_theta_is_effect_in_06_and_10 FAILED
>       assert not errs, "\n".join(errs)
E       AssertionError: 06/b11-summary: абзац с CUPED и θ: '1. **Сознательно увеличить MDE** — и проверить, что он правд'
E       assert not ["06/b11-summary: абзац с CUPED и θ: '1. **Сознательно увеличить MDE** — и проверить, что он правд'"]
tests/test_Q02.py:852: AssertionError
UserWarning: INFO: при разбиении по пунктам списка совпадений CUPED и θ нет (блок «абзац» здесь — нумерованный список)
```
- Диагноз (для архитектора, тестер не правит): абзац, по которому считается нарушение, — нумерованный список из пяти пунктов без пустых строк между ними. В нём θ стоит в пункте 1 как эффект `$P_\pi(\theta\ge\mathrm{MDE})$`, CUPED — в пункте 2. Литеральная формулировка «блок между пустыми строками» этого не различает. Решение: уточнить спеку («пункт списка» вместо «абзац») или переписать пункт 1 без θ. Тест оставлен строгим.

#### `test_inv_4_corpus_md_paragraphs_with_cuped_have_no_theta` (новый, ревизия 1) — стр. 855
```python
def test_inv_4_corpus_md_paragraphs_with_cuped_have_no_theta():
    """INV-4 (ревизия 1): во всех *.md Курса I ни один абзац, где есть cuped, не содержит θ/\\theta."""
    errs = []
    for p in _corpus(REV, ".md"):
        for para in _text(REV, p).split("\n\n"):
            if "cuped" in para.lower() and (THETA in para or "\\theta" in para):
                errs.append(f"{p}: {para[:60]!r}")
    assert not errs, "\n".join(errs)
```
- Статус: PASS
- Лог: `test_inv_4_corpus_md_paragraphs_with_cuped_have_no_theta PASSED`

#### `test_inv_4_p3_p7_no_theta_and_r4_cells_have_kappa` (новый, ревизия 1) — стр. 865
```python
def test_inv_4_p3_p7_no_theta_and_r4_cells_have_kappa():
    """INV-4 (ревизия 1): в П3 и П7 нет θ и \\theta ни в source, ни в выводах; ячейки R4 содержат κ или \\kappa."""
    errs = []
    for p in (P3, P7):
        nb = _nb_at(REV, p)
        for c in nb["cells"]:
            T = _src(c) + json.dumps(c.get("outputs", []), ensure_ascii=False)
            if THETA in T or "\\theta" in T:
                errs.append(f"{_course_key(p)}: θ/\\theta в ячейке {_cid2(c)}")
        for cid, fields in R4[p].items():
            c = _by_id2(nb, cid)
            if "source" in fields and KAPPA not in _src(c) and "\\kappa" not in _src(c):
                errs.append(f"{_course_key(p)}/{cid}: нет κ/\\kappa в source")
            if "stream" in fields and KAPPA not in _stream(c):
                errs.append(f"{_course_key(p)}/{cid}: нет κ в stream-выводе")
    assert not errs, "\n".join(errs)
```
- Статус: PASS
- Лог: `test_inv_4_p3_p7_no_theta_and_r4_cells_have_kappa PASSED`

#### `test_inv_4_corpus_detector_on_base` (новый, детектор) — стр. 883
```python
def test_inv_4_corpus_detector_on_base():
    """INV-4 (детектор, ревизия 1): на BASE множество cuped+θ включает П3 b18-did, cell-022, П7 cell-039,
    cell-042, cell-043; банк и 05 на BASE тоже ловятся прежними проверками."""
    got = cuped_theta_cells(BASE)
    assert DETECT_P3_P7 <= got, f"детектор не нашёл на BASE: {sorted(DETECT_P3_P7 - got)}"
```
- Статус: PASS
- Лог: `test_inv_4_corpus_detector_on_base PASSED`

Лог `Q02_REV=e314cd5^` по INV-4 (падают ожидаемо): `test_inv_4_corpus_cuped_theta_cells_equal_expected_set FAILED` (лишние 05 ×10, П3 b18-did, cell-022, П7 cell-039, cell-042, cell-043), `test_inv_4_p3_p7_no_theta_and_r4_cells_have_kappa FAILED`, `test_inv_4_corpus_md_paragraphs_with_cuped_have_no_theta FAILED` (18 абзацев, в т.ч. банк Q3).

### INV-5: исполняемость (slow, крит. 5) + П7 до `cell-042` (ревизия 1)
- Тесты: `test_inv_5_saved_dced_qualitative_rows` (695) — PASS; `test_inv_5_slow_full_execution_no_errors_and_q02_output` (718, slow) — PASS
- Лог (не-slow): `test_inv_5_saved_dced_qualitative_rows PASSED`

#### `test_inv_5_slow_p7_prefix_to_cell_042_last_line` (новый, ревизия 1, slow) — стр. 892
```python
@pytest.mark.slow
def test_inv_5_slow_p7_prefix_to_cell_042_last_line(tmp_path, monkeypatch):
    """INV-5 (ревизия 1, slow): префикс П7 (ячейки 0…cell-042) исполняется nbclient-ом (MPLBACKEND=Agg, cwd —
    копия папки П7 с data/) без error-выводов; последняя строка stream-вывода cell-042 в прогоне совпадает
    с сохранённой на REV и равна «разница групп по выручке до теста (B − A): -63.1 ₽, κ = 0.237»."""
    import nbformat
    import shutil
    from nbclient import NotebookClient
    src = ROOT / P7_DIR
    assert list((src / "data").glob("*.csv")), "в П7/data нет *.csv — стоп (спека: в сеть не ходить)"
    work = tmp_path / "p7"
    shutil.copytree(src, work)
    raw = _nb_at(REV, P7)
    raw["cells"] = raw["cells"][:_ids2(raw).index("cell-042") + 1]
    for c in raw["cells"]:
        c["source"] = _src(c)
    monkeypatch.setenv("MPLBACKEND", "Agg")
    nb = nbformat.from_dict(raw)
    client = NotebookClient(nb, timeout=900, kernel_name="python3", allow_errors=False,
                            resources={"metadata": {"path": str(work)}})
    client.execute()  # CellExecutionError при ошибке ячейки
    errs = [_cid2(c) for c in nb["cells"] for o in c.get("outputs", []) if o.get("output_type") == "error"]
    assert not errs, f"error-выводы в ячейках: {errs}"
    fresh = _stream(_by_id2(nb, "cell-042"))
    saved = _stream(_by_id2(_nb_at(REV, P7), "cell-042"))
    last = lambda s: s.rstrip("\n").splitlines()[-1]
    assert last(fresh) == last(saved), f"последняя строка в прогоне {last(fresh)!r} ≠ сохранённой {last(saved)!r}"
    assert last(saved) == P7_CELL042_LAST, f"сохранённая строка {last(saved)!r} ≠ спеки {P7_CELL042_LAST!r}"
    # информационно: полный текст cell-042 относительно BASE с заменой θ = 0.237 → κ = 0.237
    base_txt = _stream(_by_id2(_nb_at(BASE, P7), "cell-042")).replace("θ = 0.237", "κ = 0.237")
    if base_txt != fresh:
        warnings.warn("INFO: stream cell-042 в прогоне отличается от BASE с заменой θ = 0.237 → κ = 0.237")
```
- Статус: PASS (2 passed в slow-прогоне; копия П7 исполнена, `data/*.csv` есть, сети не было)
- Лог (`/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q02_slow_rev.log`, полностью):
```
tests/test_Q02.py::test_inv_5_slow_full_execution_no_errors_and_q02_output PASSED
tests/test_Q02.py::test_inv_5_slow_p7_prefix_to_cell_042_last_line PASSED
UserWarning: INFO: stream 9aaf00dc248c в прогоне отличается от сохранённого (дрейф): ...
=========== 2 passed, 33 deselected, 1 warning in 165.90s (0:02:45) ============
```
Информационное предупреждение про `9aaf00dc248c` — дрейф строк прогресса (tqdm) при исполнении; таблица `dced6d5acd33` в норме. Про дрейф в `cell-042` предупреждения не было, то есть полный текст совпал с BASE после замены `θ = 0.237 → κ = 0.237`.

Для слоя «как было»: `test_inv_5_slow_full_execution_no_errors_and_q02_output` в круге 1 не менялся.

### INV-6: файлы, ADR, регрессия (структурный, крит. 5, Q-INV-A/B/D)
- Тесты: `test_inv_6_commit_files_within_whitelist` (739) — PASS; `test_qinv_a_header_readme_and_hours_canon_unchanged` (771) — PASS; `test_inv_6_build_site_exit_zero` (781) — PASS

#### `test_inv_6_ipynb_changed_by_task_are_exactly_05_p3_p7` (заменяет «только 05», ревизия 1) — стр. 748
```python
def test_inv_6_ipynb_changed_by_task_are_exactly_05_p3_p7():
    """INV-6 (Q-INV-D, ревизия 1): ноутбуки, которые меняют коммиты «Q02:», — ровно 05, П3, П7.
    Ядро 03/07/12/15 и П1, П2, П4 не затронуто; тест по ревизии 1 заменяет прежнее «только 05» (не ослаблен)."""
    changed = {f for f in TASK_FILES if f.endswith(".ipynb")}
    assert changed == {NB, P3, P7}, f"ipynb-файлы задачи: {sorted(changed)}, ожидались 05, П3, П7"
```
- Статус: PASS
- Лог: `test_inv_6_ipynb_changed_by_task_are_exactly_05_p3_p7 PASSED`

#### `test_inv_6_p3_code_cells_equal_base` (новый, Q-INV-D) — стр. 755
```python
def test_inv_6_p3_code_cells_equal_base():
    """INV-6 (Q-INV-D, ревизия 1): code-ячейки П3 равны BASE (правки в П3 только markdown)."""
    bm = {_cid2(c): c for c in _nb_at(BASE, P3)["cells"]}
    bad = [_cid2(c) for c in _nb_at(REV, P3)["cells"]
           if c.get("cell_type") == "code" and _dump(c) != _dump(bm.get(_cid2(c)))]
    assert not bad, f"code-ячейки П3, отличные от BASE: {bad}"
```
- Статус: PASS. Регрессионный охранник (П3 code не менялась); детектором R4 не является.
- Лог: `test_inv_6_p3_code_cells_equal_base PASSED`

#### `test_inv_6_adr_exists_and_has_required_terms` (расширен, ревизия 1) — стр. 763
```python
def test_inv_6_adr_exists_and_has_required_terms():
    """INV-6 (крит. 5; ревизия 1): ADR 0022 содержит «κ», «θ», «параметр эффекта», «MCSE», «226», «П3», «П7»,
    «b18-did», «уведомл»."""
    txt = _text(REV, ADR)
    for term in (KAPPA, THETA, "параметр эффекта", "MCSE", "226", "П3", "П7", "b18-did", "уведомл"):
        assert term in txt, f"в ADR нет «{term}»"
```
- Статус: PASS
- Лог: `test_inv_6_adr_exists_and_has_required_terms PASSED`

Лог `test_inv_6_commit_files_within_whitelist PASSED`, `test_qinv_a_header_readme_and_hours_canon_unchanged PASSED`, `test_inv_6_build_site_exit_zero PASSED`.

Замечание по охвату: `commit_files_within_whitelist` и `ipynb_changed_by_task` читают коммиты «Q02:», а не `Q02_REV`, поэтому на состоянии до задачи они проходят. Это по дизайну, но детектором ревизии они не служат.

## Детектор, `Q02_REV=e314cd5^` (= BASE), `-m "not slow"`
```
21 failed, 12 passed, 2 deselected
PASSED: inv_1_detector, inv_2_detector, inv_3_detector_mutated, inv_4_detector,
        inv_3_p3_p7_detector[P3], [P7], inv_4_corpus_detector, whitelist, ipynb_changed (commit-based),
        p3_code_cells_equal_base, qinv_a, build_site
FAILED (ожидаемо): все тесты 05 на состоянии до задачи, ADR (нет файла),
        inv_3_p3_p7_cells_equal_base_after_pairs[P3],[P7], inv_3_p3_p7_numstat (None вместо (2, 2)),
        inv_4_corpus_cuped_theta_cells_equal_expected_set (лишние 15 ячеек), inv_4_p3_p7_no_theta_and_r4 ...
```

## Полный прогон `tests/test_Q02.py -m "not slow"` на REV
```
tests/test_Q02.py  (33 selected, 2 deselected)
... 32 PASSED, 1 FAILED: test_inv_4_corpus_theta_is_effect_in_06_and_10
1 failed, 32 passed, 2 deselected, 1 warning in 4.39s
```
Полный лог: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q02_notslow_rev.log`.

## Полный корпус `tests/ -q -m "not slow"`
```
2 failed, 2165 passed, 2 skipped, 45 deselected in 1407.53s (0:23:27)
FAILED tests/test_B12bank.py::test_inv_6_nested_not_slow_suite_without_this_file_exit_0   (каскад: вложенный прогон включает test_Q02.py)
FAILED tests/test_Q02.py::test_inv_4_corpus_theta_is_effect_in_06_and_10
```
Лог: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/tasks/be8xzndj1.output`. В файле — только вывод `-rfE` (вывод через `tail`), полный построчный лог не сохранён.

## Непокрытые инварианты и оговорки
- Решение по INV-4 для `b11-summary`: литеральный абзац в спеке не соответствует списку, см. выше. Нужно решение архитектора.
- INV-5: количественная сверка прогона с сохранённым выводом не делается, только качественные условия и информационные предупреждения о дрейфе.
- Корпус: все `*.md` Курса I проверены только на «абзац с cuped и θ»; проверки «θ как эффект» вне 06 и 10 нет, потому что спека её не требует.
- Тесты INV-6 по списку ноутбуков и whitelist читают коммиты, а не `Q02_REV`; детектора на состоянии до задачи у них нет.
- Файл `reports/tester-Q02.md` (круг 1) не переписан: по указанию отчёт возвращён текстом. Изменены `tests/test_Q02.py` (не закоммичен) и строка `test_Q02` в `/root/Hypothesis-Testing-Course/tests/README.md` (не закоммичена). Коммитов нет.

---

# Тест-отчёт Q02

> Отчёт перенесён форманом из финального сообщения тестера (тестер не пишет .md-отчёты).

## Сводка
- Инвариантов в спеке: 6 (INV-1…INV-6) плюс общие Q-INV-A/B/C/D, применимые к Q02.
- Покрыто тестами: 6 из 6. Q-INV-A, Q-INV-B, Q-INV-D проверены, Q-INV-C проверен в INV-2 для R2.
- Тестов в `tests/test_Q02.py`: 23 (22 не-slow, 1 slow).
- Прошло / упало на REV (`e314cd5`): 23 / 0 (включая slow INV-5).
- Детектирующая сила (`Q02_REV=e314cd5^`): 14 падают, 8 проходят (детекторы и инварианты, которые на состоянии до задачи выполнены по построению).
- Полный корпус `pytest tests/ -q -m "not slow"`: 2156 passed, 2 skipped, 44 deselected, EXIT 0.
- Вердикт тестера: ALL_PASS. Оговорки ревьюеру перечислены ниже.
- Ничего не закоммичено. Изменены два файла: новый `tests/test_Q02.py` и строка в `tests/README.md`. Файл `reports/tester-Q02.md` не записан, отчёт возвращён текстом по вашему указанию.

## Решения формана, отмеченные для ревьюера
1. **INV-4, «ровно один раз»**: тест проверяет, что все вхождения `\theta`/θ в markdown 05 лежат в одном абзаце, и что этот абзац в `543487322d1f` совпадает с текстом спеки дословно и стоит сразу после `$$Y_{cuped}…$$`. Счётчик `\theta` в абзаце равен 2, это ожидаемо.
2. **INV-2, «N%» как N/100**: новые токены `5%` сверяются как 0.05, совпадение с `зазор до 0.05`.
3. **Нет верхнего поля `id` у новой ячейки**: тест опознаёт ячейку только по `metadata.id`. Отсутствие верхнего `id` зафиксировано информационным предупреждением `test_info_new_cell_has_no_top_level_id`, не падением. Это отступление от R1 спеки, принятое формано по nbformat 4.0.

## Ключевые фрагменты тестов

Порядок и единственность ячейки и литералы (INV-1):
```python
if i != ids.index(ML_ID) + 1: errs.append(...)
if ids.index(R2_ID) != i + 1: errs.append(...)
lits = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and type(n.value) in (int, float)}
if lits - {1, 2}: errs.append(...)
```

Сверка с сохранённым выводом `9aaf00dc248c` (INV-1, допуски спеки):
```python
checks = [
    ("|MCSE − √(p(1−p)/R)| ≤ 0.001", abs(mcse_q - mcse_t) <= 0.001, ...),
    ("|Z1 − (p−0.05)/MCSE| ≤ 0.15", abs(z1_q - z1_t) <= 0.15, ...),
    ("|SE(SD) − SD/√(2(R−1))| ≤ 0.0002", abs(sesd_q - sesd_t) <= 0.0002, ...),
    ("|Z2 − (SD−SE)/SE(SD)| ≤ 0.35", abs(z2_q - z2_t) <= 0.35, ...),
    ("Z1 < 3", z1_q < 3, ...), ("Z2 < 3", z2_q < 3, ...),
]
```

Оговорка про θ (INV-4):
```python
paras = theta_md_paragraphs(nb)          # абзацы md с θ или \theta
if len(paras) != 1: ...                  # ровно один абзац
if p.strip() != DENG_PARA: ...           # дословно текст спеки
```

Детектор INV-3 (мутация вне множества) и детекторы INV-1/2/4 на BASE вычисляют предикаты на предыдущем состоянии независимо от `Q02_REV`.

## По инвариантам

### INV-1: ячейка `q02-ml-mcse` и её числа (крит. 1)
- Тесты: `test_inv_1_cell_exists_once_in_place_and_structure` (PASS), `test_inv_1_values_consistent_with_saved_ml_output` (PASS), `test_inv_1_detector_power_on_base` (PASS, детектор), `test_inv_1_saved_outputs_have_mcse_and_se_sd_labels` (PASS).
- Лог на REV: ячейка одна, code, индекс сразу после `9aaf00dc248c` и перед `1c0e85bfa1b6`. Литералы ⊆ {1, 2}. Вывод:
```
Лес на контроле, симуляций: 150
Ошибка I рода 0.107, MCSE 0.025, зазор до 0.05: 2.2 MCSE
SD оценки 0.075, средняя SE 0.066, SE(SD) 0.0044, зазор: 2.1 SE(SD)
```
- Сверка с `9aaf00dc248c`: MCSE 0.025 против 0.02524; Z1 2.2 против 2.259 (разница 0.059); SE(SD) 0.0044 против 0.004345; Z2 2.1 против 2.071. Оба зазора < 3.

### INV-2: текст R2 `1c0e85bfa1b6` (крит. 2)
- Тесты: `test_inv_2_r2_text_required_and_forbidden_phrases` (PASS), `test_inv_2_new_numbers_match_q02_output_and_gaps_present` (PASS), `test_inv_2_detector_power_on_base` (PASS, детектор).
- Новые числовые токены REV относительно BASE: `5%` (→0.05), `0.025`, `5%` (→0.05), `2.2`, `2.1`. Все совпадают с выводом q02 по значению с допуском 0.0005. Оба зазора в тексте равны 2.2 MCSE и 2.1 своей стандартной ошибки, как в выводе.
- Запрещённые фразы отсутствуют, обязательные («в этом прогоне», «MCSE», «меньше трёх стандартных ошибок») присутствуют.

### INV-3: структура ячеек (крит. 4)
- Тесты: `test_inv_3_ids_and_cells_outside_set_equal_base` (PASS), `test_inv_3_detector_power_on_mutated_outside_cell` (PASS, детектор).
- Список id без новой ячейки совпадает с BASE. Ячейки вне {R2, R3-таблица} равны BASE по `json.dumps(sort_keys=True)`. `b14-func`, `b14-demo`, `b14-check`, `b14-plot` равны BASE. `9aaf00dc248c`: outputs равны BASE, source отличается одной строкой (докстринг).
- На состоянии до задачи тест падает по ожидаемой причине: в `9aaf00dc248c` нет правки докстринга, которую проверяет тест.

### INV-4: θ → κ (крит. 3)
- Тесты: `test_inv_4_no_theta_in_code_source_and_text_outputs` (PASS), `test_inv_4_theta_in_markdown_only_in_one_disclaimer_paragraph` (PASS), `test_inv_4_r3_markdown_cells_contain_kappa_and_no_dollar_k` (PASS), `test_inv_4_saved_dced_stream_has_kappa_label` (PASS), `test_inv_4_bank_question3_has_kappa_and_no_theta` (PASS, банк вне Q3 побайтно равен BASE), `test_inv_4_detector_power_on_base` (PASS, детектор).
- На BASE θ найден в 4 ячейках кода (`d9e3bedaffed`, `885ff11f31ac`, `dced6d5acd33`, `9aaf00dc248c`) и в 18 абзацах markdown.

### INV-5: исполняемость (slow, крит. 5)
- Тесты: `test_inv_5_slow_full_execution_no_errors_and_q02_output` (PASS, 2 мин 45 с и 2 мин 38 с в двух прогонах), `test_inv_5_saved_dced_qualitative_rows` (PASS).
- Полное исполнение 05 через nbclient с `MPLBACKEND=Agg`, timeout 900, kernel `python3` из `.venv-tests`: без error-выводов, вывод q02 содержит «MCSE» и «SE(SD)», строка «Свой κ в группе, X без центрирования» > 0.5, остальные в [0.03, 0.07].
- Информационно (предупреждение, не падение): stream `9aaf00dc248c` в прогоне отличается от сохранённого только служебными строками tqdm и пустой строкой. Строки таблицы совпадают с сохранённым выводом. Числового дрейфа нет.

### INV-6 и Q-INV-A/B/D: файлы, ADR, регрессия (крит. 5)
- Тесты: `test_inv_6_commit_files_within_whitelist` (PASS), `test_inv_6_only_05_notebook_among_ipynb_changed` (PASS), `test_inv_6_adr_exists_and_has_required_terms` (PASS), `test_qinv_a_header_readme_and_hours_canon_unchanged` (PASS), `test_inv_6_build_site_exit_zero` (PASS).
- `pytest -m "not slow"` по `tests/` и `site/build_site.py` выполнены отдельными командами (см. полный прогон ниже). Внутри `test_Q02` вложенный запуск корпуса не делается, чтобы не было рекурсии.

## Непокрытые инварианты и места, требующие внимания
- Все инварианты спеки покрыты машинно. Правка «`\theta` ровно один раз» заменена проверкой «один абзац» по решению формана.
- Top-level `id` новой ячейки не проверяется (решение формана, см. выше).
- Регрессии вне Q02 (ядро 03/07/12/15 и П1–П4) покрыты через белый список файлов и полный корпусный прогон, отдельного побайтного сравнения всех ячеек этих занятий тест не делает.

## Полный лог прогона

Не-slow, `tests/test_Q02.py` на REV (`-v -m "not slow"`), 22 passed, 1 deselected:
```
test_inv_1_cell_exists_once_in_place_and_structure PASSED
test_inv_1_values_consistent_with_saved_ml_output PASSED
test_inv_1_detector_power_on_base PASSED
test_inv_1_saved_outputs_have_mcse_and_se_sd_labels PASSED
test_inv_2_r2_text_required_and_forbidden_phrases PASSED
test_inv_2_new_numbers_match_q02_output_and_gaps_present PASSED
test_inv_2_detector_power_on_base PASSED
test_inv_3_ids_and_cells_outside_set_equal_base PASSED
test_inv_3_detector_power_on_mutated_outside_cell PASSED
test_inv_4_no_theta_in_code_source_and_text_outputs PASSED
test_inv_4_theta_in_markdown_only_in_one_disclaimer_paragraph PASSED
test_inv_4_r3_markdown_cells_contain_kappa_and_no_dollar_k PASSED
test_inv_4_saved_dced_stream_has_kappa_label PASSED
test_inv_4_bank_question3_has_kappa_and_no_theta PASSED
test_inv_4_detector_power_on_base PASSED
test_inv_5_saved_dced_qualitative_rows PASSED
test_inv_6_commit_files_within_whitelist PASSED
test_inv_6_only_05_notebook_among_ipynb_changed PASSED
test_inv_6_adr_exists_and_has_required_terms PASSED
test_qinv_a_header_readme_and_hours_canon_unchanged PASSED
test_inv_6_build_site_exit_zero PASSED
test_info_new_cell_has_no_top_level_id PASSED
======================= 22 passed, 1 deselected in 2.33s =======================
```

Slow (`-m slow -s`), итог:
```
tests/test_Q02.py::test_inv_5_slow_full_execution_no_errors_and_q02_output PASSED
UserWarning: INFO: stream 9aaf00dc248c ... (дрейф): только tqdm-строки и пустая строка; строки таблицы совпадают
=========== 1 passed, 22 deselected, 1 warning in 158.61s (0:02:38) ============
EXIT 0
```

Детектирующая сила, `Q02_REV=e314cd5^` (состояние до задачи):
```
14 failed, 8 passed, 1 deselected in 2.66s
FAILED: inv_1_cell_exists_once_in_place_and_structure, inv_1_values_consistent_with_saved_ml_output,
inv_1_saved_outputs_have_mcse_and_se_sd_labels, inv_2_r2_text_required_and_forbidden_phrases,
inv_2_new_numbers_match_q02_output_and_gaps_present, inv_3_ids_and_cells_outside_set_equal_base,
inv_4_no_theta_in_code_source_and_text_outputs, inv_4_theta_in_markdown_only_in_one_disclaimer_paragraph,
inv_4_r3_markdown_cells_contain_kappa_and_no_dollar_k, inv_4_saved_dced_stream_has_kappa_label,
inv_4_bank_question3_has_kappa_and_no_theta, inv_5_saved_dced_qualitative_rows,
inv_6_adr_exists_and_has_required_terms, info_new_cell_has_no_top_level_id
PASSED (ожидаемо): детекторы inv_1/2/3/4, inv_6 whitelist, only_05_ipynb, qinv_a, build_site
```

Полный корпус `pytest tests/ -q -m "not slow"`:
```
2156 passed, 2 skipped, 44 deselected in 1379.46s (0:22:59)
EXIT 0
```

Изменённые файлы:
- `/root/Hypothesis-Testing-Course/tests/test_Q02.py` (новый)
- `/root/Hypothesis-Testing-Course/tests/README.md` (одна строка «Что уже есть» для `test_Q02.py`)
