# Тест-отчёт Q03

> Отчёт перенесён форманом из финального сообщения тестера (тестер не пишет .md-отчёты).

## Сводка
- Инвариантов в спеке: 6 (INV-1…INV-6). Общие инварианты Q1, применимые к Q03: Q-INV-A, Q-INV-B (через INV-6), Q-INV-C (числа в INV-4 и INV-2(б)), Q-INV-D.
- Покрыто тестами: 6 из 6 INV, плюс Q-INV-A и Q-INV-D. Файл `/root/Hypothesis-Testing-Course/tests/test_Q03.py`, 31 тест, из них 11 детекторов на BASE или мутантах и 1 информационный.
- Прошло / упало на REV `31abd46`: 31 / 0.
- Детекторный прогон `Q03_REV=31abd46^`: 11 падений, все на REV-инвариантах; все детекторы прошли.
- Полный корпус `pytest tests/ -q -m "not slow"`: 2199 passed, 2 skipped, 45 deselected, 1 warning, 1367 с. Ограничение: во время прогона другой агент менял рабочее дерево (см. ниже).
- Вердикт тестера: **ALL_PASS**.

Замечание о расхождении: бэклог (INV-3 Q03) требует «как правило» в `b10d2-07-tau`. Спека и ADR 0023 D1 это сознательно отменяют. По правилу задания действует спека. Тест INV-3 проверяет формулировку спеки: одностороннего «$s^2$ и $\hat\mu$ завышены» нет, оба направления названы.

Файл `reports/tester-Q03.md` не записан: по вашему указанию отчёт возвращён текстом. Коммитов нет. Изменены `tests/README.md` (одна строка в «Что уже есть», строка 100) и новый `tests/test_Q03.py`.

## По инвариантам

### INV-1 (02): ЦПТ с условиями
- Тесты: `test_inv_1_cpt_paragraphs_name_independence_and_finite_variance_on_rev` — PASS; `test_inv_1_detector_power_on_base` — PASS (на BASE ловит нарушение).
- Ключевой фрагмент:
```python
def _cpt_violations(nb):
    errs, seen = [], set()
    for c in _md_cells(nb):
        for p in _paras(_src(c)):
            if "ЦПТ" not in p:
                continue
            seen.add(_label(c))
            miss = [w for w in CPT_WORDS if w not in p]   # ("конечн", "дисперс", "независим")
            ...
    for cid in sorted(CPT_IDS - seen): errs.append(...)
```
- Лог: `PASSED test_inv_1_cpt_paragraphs_name_independence_and_finite_variance_on_rev`; `PASSED test_inv_1_detector_power_on_base`.
- Лог детектора на BASE (падение REV-версии): `EZ_d373QgZyL: абзац с ЦПТ без ['конечн', 'дисперс', 'независим']`, `pirTWcjvYxbI: … без ['конечн', 'независим']`, `8Q3UXQ3dYxbI: … без ['конечн']`, `h9HGaM6VZ9IX: … без ['конечн']`.

### INV-2 (04): правило метрик, β-поправка, исполнение
- (а) `test_inv_2_a_no_old_metric_rule_and_new_rule_in_b12a_on_rev` — PASS; детектор `test_inv_2_a_detector_power_on_base` — PASS.
- (б) `test_inv_2_b_beta_cell_one_sided_z_and_printed_m_equals_analytic` — PASS; детектор `test_inv_2_b_detector_power_on_base` — PASS.
```python
m = ((z(1-0.05) + z(1-0.2/11)) / (z(1-0.05) + z(1-0.2))) ** 2   # z = scipy.stats.norm.ppf
assert m_out == 2.26 and abs(m_out - m) <= 0.005                  # m ≈ 2.259637 (аналитика)
assert "Мощность решения при G = 10 без поправки: 8.6%" in stream
```
- (в) `test_inv_2_c_beta_cell_executes_and_stdout_equals_saved_stream` — PASS. Выполняется `sys.executable -I -X utf8` в `tmp_path`, `MPLBACKEND=Agg`, таймаут 60 с. Первая code-ячейка без строк `ipywidgets`, `tqdm`, `statsmodels`. Построчное равенство stdout и сохранённого stream.
- Детектор (в): `test_inv_2_c_detector_mutated_formula_breaks_stream_match` — PASS. Мутант с `ppf(1 - 0.05 / 2)` печатает 2.09, это расходится с сохранённым stream.
- Замечание: (в) на BASE проходит. Это ожидаемо: (в) проверяет согласованность кода и вывода, а ошибку значения ловит (б).
- Детальный лог детектора (BASE): `AssertionError: β-ячейка содержит ppf(1 - 0.05 / 2) (двусторонний z)`, `β-ячейка не содержит ppf(1 - 0.05) (односторонний z)`. На REV этот тест падает на `assert m_out == 2.26`, если значение не совпадает.
- Лог REV: `PASSED …_(б)…`, `PASSED test_inv_2_c_beta_cell_executes_and_stdout_equals_saved_stream`.

### INV-3 (07): направление смещения s²
- Тесты: `test_inv_3_tau_cell_names_both_directions_and_no_one_sided_claim_on_rev` — PASS; `test_inv_3_other_cells_of_07_and_metadata_equal_base` — PASS; детектор `test_inv_3_detector_power_on_base` — PASS.
```python
assert S07_OLD not in s  # r"$s^2$ и $\hat\mu$ завышены"
paras = [p for p in _paras(s) if "При отборе по значимости" in p]
for need in ("завышен", "занижен", "вычитание шума это не исправляет"): assert need in paras[0]
```
- Лог детектора (BASE): `b10d2-07-tau: есть одностороннее «$s^2$ и $\hat\mu$ завышены»`.

### INV-4 (10): PPoS и числа по `code-033`
- Формулировки: `test_inv_4_forbidden_phrases_absent_and_required_phrases_present_on_rev` — PASS; детектор `test_inv_4_detector_power_on_base` — PASS.
- Числа: `test_inv_4_numbers_match_code_033_by_value_on_rev` — PASS; детектор `test_inv_4_numbers_detector_power_on_base` — PASS.
- Значения таблицы `code-033` (разобраны из text/plain, округление до 0.05 п.п.):

| Строка | FPR | Мощность | Futility при H1 |
|---|---|---|---|
| GST + PPoS-futility | 2.7 | 58.5 | 40.8 |
| GST + CP-futility | 5.0 | 78.5 | 19.1 |
| GST + futility (non-binding) | 4.8 | 78.1 | 19.4 |

- Ключевой фрагмент:
```python
EC_CLAIMS = [(40.8, "GST + PPoS-futility", 2), (19.1, "GST + CP-futility", 2), (58.5, "GST + PPoS-futility", 1),
             (2.7, "GST + PPoS-futility", 0), (5.0, "GST + CP-futility", 0)]
MD031_CLAIMS = [(4.8, "GST + futility (non-binding)", 0), (5.0, "GST + CP-futility", 0), (2.7, "GST + PPoS-futility", 0)]
```
- Число 5 в md-031 («не выше 5%») проверяется отдельно как номинальный α из `alpha=0.05` в `code-033`, а не как выход таблицы.
- Лог REV: `PASSED …forbidden_phrases…`, `PASSED …numbers_match_code_033_by_value_on_rev`.
- Лог детектора (BASE): `ec4881ec: есть «очень консервативен»`, `ec4881ec: есть «близок к CP»`, `md-031: есть «в пределах шума около 5%»`, `ec4881ec: нет «агрессивен по futility»`; числовой детектор: `ec4881ec: проценты [] ≠ ожидаемые [40.8, 19.1, 58.5, 2.7, 5.0]`, `md-031: строк с «FPR у вариантов с futility»: 0`.

### INV-5 (структура всех ноутбуков): изменены ровно ячейки из списка
- Тесты: `test_inv_5_changed_cells_equal_allowed_list[02|04|07|10]` — PASS (4 параметра); `test_inv_5_beta_cell_only_one_source_line_and_outputs_changed` — PASS; `test_inv_5_json_format_and_source_types_preserved` — PASS; детекторы `test_inv_5_format_detector_reindented_text_is_flagged`, `test_inv_5_detector_unlisted_cell_mutation_is_flagged` — PASS.
- Списки на REV: 02 — `EZ_d373QgZyL, pirTWcjvYxbI, 8Q3UXQ3dYxbI, h9HGaM6VZ9IX`; 04 — `b12a-04-task-review`, β-ячейка (метка SM); 07 — `b10d2-07-tau`; 10 — `ec4881ec`, `md-031`.
- Ключевой фрагмент:
```python
assert changed == EXPECTED_CHANGED[nb_rel]        # по индексу, структура (число, порядок, metadata, nbformat) равна BASE
assert diff[0][1].startswith("z_alpha = stats.norm.ppf(1 - 0.05)  # односторонний")   # одна строка source
assert json.dumps(json.loads(text), ensure_ascii=False, indent=INDENT[nb_rel]) + "\n" == text
```
- Лог детектора (BASE): `изменённые ячейки [] ≠ ожидаемые ['8Q3UXQ3dYxbI', 'EZ_d373QgZyL', 'h9HGaM6VZ9IX', 'pirTWcjvYxbI']`; `… ['b12a-04-task-review', 'code-sm']`; `… ['b10d2-07-tau']`; `… ['ec4881ec', 'md-031']`; `отличающихся строк source: 0` (`assert 0 == 1`).
- Формат: JSON на REV и BASE совпадает при round-trip (отступ 1 для 02/10, 2 для 04/07). Формат не менялся, поэтому тест проходит и на BASE. Это тест сохранения, а не изменения.

### INV-6 (регрессия, Q-INV-A/B/D)
- `test_inv_6_commit_files_within_whitelist` — PASS. Файлы коммита `31abd46`: четыре ноутбука, `specs/Q03.md`, `reports/coder-Q03.md`, `docs/PROGRESS.md`, `IMPROVEMENT-BACKLOG.md`, `docs/decisions/0023-q03-selection-direction-ppos.md`.
- Детектор `test_inv_6_detector_whitelist_flags_foreign_files` — PASS: поймал `site/build_site.py`, `PLAN.md`, `tests/hours_canon.py`, фиктивное ядро 03.
- `test_inv_6_build_site_exit_zero` — PASS: `python site/build_site.py` код 0.
- Q-INV-A: `test_qinv_a_no_readme_hours_passports_touched` — PASS; детектор `test_qinv_a_detector_readme_of_lesson_is_flagged` — PASS.
- Q-INV-D: `test_qinv_d_only_four_notebooks_changed_no_core_notebook_touched` — PASS; детектор `test_qinv_d_detector_foreign_notebook_is_flagged` — PASS.

## Полный лог прогона файла (REV 31abd46)
```
tests/test_Q03.py::test_inv_1_cpt_paragraphs_name_independence_and_finite_variance_on_rev PASSED
tests/test_Q03.py::test_inv_1_detector_power_on_base PASSED
tests/test_Q03.py::test_inv_2_a_no_old_metric_rule_and_new_rule_in_b12a_on_rev PASSED
tests/test_Q03.py::test_inv_2_a_detector_power_on_base PASSED
tests/test_Q03.py::test_inv_2_b_beta_cell_one_sided_z_and_printed_m_equals_analytic PASSED
tests/test_Q03.py::test_inv_2_b_detector_power_on_base PASSED
tests/test_Q03.py::test_inv_2_c_beta_cell_executes_and_stdout_equals_saved_stream PASSED
tests/test_Q03.py::test_inv_2_c_detector_mutated_formula_breaks_stream_match PASSED
tests/test_Q03.py::test_inv_3_tau_cell_names_both_directions_and_no_one_sided_claim_on_rev PASSED
tests/test_Q03.py::test_inv_3_other_cells_of_07_and_metadata_equal_base PASSED
tests/test_Q03.py::test_inv_3_detector_power_on_base PASSED
tests/test_Q03.py::test_inv_4_forbidden_phrases_absent_and_required_phrases_present_on_rev PASSED
tests/test_Q03.py::test_inv_4_numbers_match_code_033_by_value_on_rev PASSED
tests/test_Q03.py::test_inv_4_detector_power_on_base PASSED
tests/test_Q03.py::test_inv_4_numbers_detector_power_on_base PASSED
tests/test_Q03.py::test_inv_5_changed_cells_equal_allowed_list[02] PASSED
tests/test_Q03.py::test_inv_5_changed_cells_equal_allowed_list[04] PASSED
tests/test_Q03.py::test_inv_5_changed_cells_equal_allowed_list[07] PASSED
tests/test_Q03.py::test_inv_5_changed_cells_equal_allowed_list[10] PASSED
tests/test_Q03.py::test_inv_5_beta_cell_only_one_source_line_and_outputs_changed PASSED
tests/test_Q03.py::test_inv_5_json_format_and_source_types_preserved PASSED
tests/test_Q03.py::test_inv_5_format_detector_reindented_text_is_flagged PASSED
tests/test_Q03.py::test_inv_5_detector_unlisted_cell_mutation_is_flagged PASSED
tests/test_Q03.py::test_inv_6_commit_files_within_whitelist PASSED
tests/test_Q03.py::test_inv_6_detector_whitelist_flags_foreign_files PASSED
tests/test_Q03.py::test_qinv_a_no_readme_hours_passports_touched PASSED
tests/test_Q03.py::test_qinv_a_detector_readme_of_lesson_is_flagged PASSED
tests/test_Q03.py::test_qinv_d_only_four_notebooks_changed_no_core_notebook_touched PASSED
tests/test_Q03.py::test_qinv_d_detector_foreign_notebook_is_flagged PASSED
tests/test_Q03.py::test_inv_6_build_site_exit_zero PASSED
tests/test_Q03.py::test_info_beyond_spec_consistency_hints PASSED
UserWarning: 10 6_EN73xFVmBi: «консерватив» вне PPoS (OBF-описание), спеке не противоречит
======================== 31 passed, 1 warning in 8.09s =========================
```

## Детекторный прогон (Q03_REV=31abd46^)
```
11 failed, 20 passed in 7.37s
FAILED test_inv_1_cpt_paragraphs_name_independence_and_finite_variance_on_rev
FAILED test_inv_2_a_no_old_metric_rule_and_new_rule_in_b12a_on_rev
FAILED test_inv_2_b_beta_cell_one_sided_z_and_printed_m_equals_analytic
FAILED test_inv_3_tau_cell_names_both_directions_and_no_one_sided_claim_on_rev
FAILED test_inv_4_forbidden_phrases_absent_and_required_phrases_present_on_rev
FAILED test_inv_4_numbers_match_code_033_by_value_on_rev
FAILED test_inv_5_changed_cells_equal_allowed_list[02|04|07|10]   (4 шт.)
FAILED test_inv_5_beta_cell_only_one_source_line_and_outputs_changed
PASSED: все детекторы, test_inv_2_c_beta_cell_executes…, test_inv_3_other_cells…, test_inv_5_json_format…, test_inv_6_commit_files_within_whitelist, test_qinv_a/d, test_inv_6_build_site_exit_zero
```

## Полный корпус (not-slow, рабочая ревизия)
```
2199 passed, 2 skipped, 45 deselected, 1 warning in 1367.42s (0:22:47)
```
Ограничение: в 23:08–23:14 во время прогона в рабочем дереве появились изменения другого агента (Q06: `specs/Q06.md`, `reports/coder-Q06.md`, `docs/decisions/0024-q06-p3-p4-mcse.md`, правки `docs/PROGRESS.md`, `IMPROVEMENT-BACKLOG.md`, `practice.ipynb` П3 и П4). Тесты Q03 читают ревизии через `git show` и от этого не зависят, но общий результат полного прогона относится к смешанному состоянию дерева. Я эти файлы не трогал. Перед закрытием Q03 имеет смысл повторить полный прогон на чистом дереве.

## Непокрытые инварианты и проверки вне машины
- Аналитические утверждения, которые тест видит только как текст: условие конечной дисперсии в ЦПТ (02); утверждение «PPoS строго возрастает по θ₀» (10, `ec4881ec`); оба направления смещения s² (07). Нужна проверка ревьюером по `stats-review`.
- PNG-график β-ячейки 04 не сверяется побайтно. Проверяется только stream-вывод.
- Комментарий `α = 5%` в коде β-ячейки 04 не проверяется по Q-INV-C: это параметр, а не выход ячейки.
- Отдельного вызова `python site/build_site.py` вне pytest не было. Тот же вызов выполняет `test_inv_6_build_site_exit_zero` (код 0).
- Информационно (не падает): в 10 `6_EN73xFVmBi` стоит «консервативно рано» про OBF-семейство, не про PPoS. Спеке это не противоречит.

Ключевые файлы:
- `/root/Hypothesis-Testing-Course/tests/test_Q03.py`
- `/root/Hypothesis-Testing-Course/tests/README.md`
- Логи: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q03_run2.log`, `…/q03_detector2.log`, `…/full_notslow.log`
