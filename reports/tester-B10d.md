> Отчёт перенесён форманом из ответа субагента-тестера.

# Тест-отчёт B10d

passed 25 / failed 0 (`tests/test_B10d.py`: 24 не-slow + 1 slow)

## Сводка
- Инвариантов в спеке: 6 (INV-1…INV-6), критерии приёмки 1–7 проверены через них.
- Покрыто тестами: 6 из 6 инвариантов; всего 25 тестов в файле.
- Прошло / упало: 25 / 0.
- Вердикт тестера: ALL_PASS, с двумя наблюдениями ниже (отклонение стоп-листа и время прогона INV-5).
- Код тестов: `/root/Hypothesis-Testing-Course/tests/test_B10d.py` (не дублирую). Не коммитил.
- Окружение: Python 3.12.3, pytest 9.2.0, statsmodels 0.15.0, nbclient 0.11.0, ipykernel 7.4.0, nbformat 5.11.1, scipy 1.18.1, pandas 3.1.1.
- Задача: одна задача, один коммит `a95b30d`. BASE = `a95b30d^` (`e41f5b5`), TIP = REV = HEAD = `a95b30d`.

## По инвариантам

### INV-1: структура (60 ячеек, порядок, сохранённые равны BASE, правки gen002/OTSdPZV_DGRQ/67fB18xlc3k8)
- Тесты: `test_inv_1_base_inventory_matches_spec`, `test_inv_1_head_cell_count_and_order`, `test_inv_1_new_cells_types`, `test_inv_1_kept_code_cells_equal_base_except_gen002`, `test_inv_1_gen002_only_import_line_removed`, `test_inv_1_kept_markdown_equal_base_except_edited`, `test_inv_1_smd_block_in_details`, `test_inv_1_otsd_peto_removed_as_spec`, `test_inv_1_listed_edits_text` (последний — дополнительная проверка критерия 1 «кроме перечисленных правок», он не из текста INV-1).
- Статус: PASS (9 тестов).
- Лог (фрагменты `-s`):
```
test_inv_1_new_cells_types [info] новые ячейки: ['b10d-corpus', 'b10d-estimate-md', 'b10d-estimate', 'b10d-estimate-res-md', 'b10d-check', 'b10d-prior-md', 'b10d-prior', 'b10d-prior-use-md', 'b10d-funnel']  PASSED
test_inv_1_kept_code_cells_equal_base_except_gen002 [info] сохранённых code-ячеек (без gen002) сравнено: 9; различий: []  PASSED
test_inv_1_kept_markdown_equal_base_except_edited [info] сохранённых markdown сравнено: 35; различий: []  PASSED
test_inv_1_gen002_only_import_line_removed PASSED
test_inv_1_smd_block_in_details PASSED
test_inv_1_otsd_peto_removed_as_spec PASSED
test_inv_1_listed_edits_text PASSED
```

### INV-2: стоп-лист (HEAD) + README + Haloperidol.txt + самопроверка на BASE
- Тесты: `test_inv_2_stoplist_absent_in_head_notebook`, `test_inv_2_image_carve_out_hides_only_base64`, `test_inv_2_stoplist_self_check_on_base`, `test_inv_2_haloperidol_txt_removed_in_head`, `test_inv_2_readme_no_halo_passport_and_overview`.
- Статус: PASS (5 тестов).
- Лог:
```
test_inv_2_stoplist_absent_in_head_notebook PASSED
test_inv_2_image_carve_out_hides_only_base64 [info] сырые совпадения стоп-листа внутри base64-картинок: [('Q_KhgE4I1D-Q', 'peto')]  PASSED
test_inv_2_stoplist_self_check_on_base PASSED   (на BASE после вырезания находятся Haloperidol, галоперид, Пето, PythonMeta, плацебо)
test_inv_2_haloperidol_txt_removed_in_head PASSED
test_inv_2_readme_no_halo_passport_and_overview PASSED   (паспорт «**Время:** 1.5 ч», «Обзор» содержит τ² и приор)
```
- Отклонение кодера 1 (вырезание base64): принято, с проверками. Вырезается только полезная нагрузка `data:image/...;base64,...`, outputs image/* в стоп-лист не входят. Единственное сырое совпадение `peto` в HEAD лежит внутри base64 в Q_KhgE4I1D-Q, текстового совпадения нет. Стоп-лист также прогнан по text/plain и stream outputs code-ячеек, совпадений нет.

### INV-3: генератор и код (литералы, детерминизм вне ноутбука, seed-чувствительность)
- Тесты: `test_inv_3_code_literals_and_no_global_rng`, `test_inv_3_corpus_deterministic_and_seed_sensitive`.
- Статус: PASS (2 теста).
- Лог:
```
test_inv_3_corpus_deterministic_and_seed_sensitive CORPUS: k=40 n_min=20018 n_max=181553 users_total=5299894 se_min=0.0101 se_max=0.0403
[info] make_corpus(1616): len=40 columns=['test', 'n', 'p_a', 'theta', 'x_a', 'x_b', 'y', 'v']  PASSED
```

### INV-4: «текст ⊂ выводы», формат строк, непустые outputs
- Тесты: `test_inv_4_detector_self_check_synthetic`, `test_inv_4_numbers_in_new_and_edited_markdown_supported`, `test_inv_4_new_code_cells_have_outputs_and_int_execution_count`, `test_inv_4_exact_lines_in_outputs_one_each`.
- Статус: PASS (4 теста).
- Лог:
```
test_inv_4_numbers_in_new_and_edited_markdown_supported [info] числа в проверенных ячейках: {'b10d-estimate-md': ['0.00090', '0.03'], 'b10d-estimate-res-md': ['0.00043', '0.00049', '0.00054', '0.00090', '0.01237', '0.22', '1.24', '1.96', '2.21', '2.28', '2.33', '3.00', '3.54', '57.4', '6.26'], 'b10d-prior-md': ['0.015', '0.927', '1.3', '1.96', '2.1', '2.5', '95%'], 'b10d-prior-use-md': ['0.01243', '0.02265', '1.72', '2.03', '2.49', '5%'], 'gen060': ['0.43', '0.55'], 'rZQRF3IdSodB': []}  PASSED
test_inv_4_exact_lines_in_outputs_one_each [info] CORPUS: k=40 n_min=20018 n_max=181553 users_total=5299894 se_min=0.0101 se_max=0.0403 | META: mu=0.01237 lift=1.24% tau2_naive=0.00043 tau2_DL=0.00054 tau2_PM=0.00049 tau2_true=0.00090 I2=57.4% | CHECK: R=300 bias_DL=+1.3% bias_PM=+2.5% PI_coverage=0.927 MCSE_cov=0.015 | PRIOR: mean=0.01243 sd=0.02265 RMSE_raw=2.49% RMSE_EB=2.03% significant=7 exaggeration=1.72 sign_errors=0  PASSED
```
- Самопроверка детектора: на синтетике `9.87` и `12%` определяются правильно, частичное совпадение `0.43` в `10.43` не засчитывается. Одна моя ошибка в самопроверке (`0.430` не считается поддержкой `0.43`) исправлена до прогона: детектор точный по строке, это корректное поведение, а не дефект курса.

### INV-5: исполняемость (nbclient, MPLBACKEND=Agg, таймаут 600 с) — `@pytest.mark.slow`
- Тест: `test_inv_5_notebook_executes_and_key_lines_match`.
- Статус: PASS (1 тест, прогон один раз явно: `pytest tests/test_B10d.py -v -m slow`).
- Лог:
```
tests/test_B10d.py::test_inv_5_notebook_executes_and_key_lines_match [IPKernelApp] WARNING | Kernel is running over TCP without encryption. ...
[info] строки прогона: ['CORPUS: k=40 n_min=20018 n_max=181553 users_total=5299894 se_min=0.0101 se_max=0.0403', 'META: mu=0.01237 lift=1.24% tau2_naive=0.00043 tau2_DL=0.00054 tau2_PM=0.00049 tau2_true=0.00090 I2=57.4%', 'CHECK: R=300 bias_DL=+1.3% bias_PM=+2.5% PI_coverage=0.927 MCSE_cov=0.015', 'PRIOR: mean=0.01243 sd=0.02265 RMSE_raw=2.49% RMSE_EB=2.03% significant=7 exaggeration=1.72 sign_errors=0']
PASSED
=================== 1 passed, 24 deselected in 614.82s (0:10:14) ===================
```
- Наблюдение (факт, не диагноз): прогон занял 614.8 с, а не ~15 с, как в `reports/coder-B10d.md`. Все asserts прошли, строки прогона совпали с сохранёнными. За время ожидания ядро простаивало: по `/proc` процесс ядра имел около 3 с CPU за 8 минут, состояние `ep_poll`. Причину я не разбирал (это роль кодера/форман). Для воспроизводимости стоит повторить замер по ячейкам.

### INV-6: регрессия (B10c-условия B06b в markdown HEAD, B06b/B01/B02, сборка, ADR 0011)
- Тесты: `test_inv_6_b06b_conditions_kept_in_markdown_head`, `test_inv_6_regression_tests_pass_on_head`, `test_inv_6_site_builds`, `test_inv_6_adr_0011_exists_and_mentions_key_terms`.
- Статус: PASS (4 теста).
- Лог:
```
test_inv_6_b06b_conditions_kept_in_markdown_head PASSED
test_inv_6_regression_tests_pass_on_head [info] регрессия: rc=0 ... 549 passed, 2 skipped  PASSED
test_inv_6_site_builds PASSED   (python site/build_site.py, rc=0)
test_inv_6_adr_0011_exists_and_mentions_key_terms PASSED
```

## Непокрытые инварианты
Нет. Все шесть инвариантов покрыты машинными тестами.

## Полный прогон
- `pytest tests/test_B10d.py -v -m "not slow"`: 24 passed, 1 deselected, 20.3 s.
- `pytest tests/test_B10d.py -v -m slow`: 1 passed, 614.8 s.
- `pytest tests/ -q -m "not slow"`: 1157 passed, 2 skipped, 12 deselected, 122 s (прежние 1133 плюс 24 новых; 2 skip — существующие в других файлах).
- Проверка рабочей копии: `git status --short` показывает только `?? tests/test_B10d.py`. `site_build/` создан сборкой и игнорируется git.

## Отклонения от буквы спеки, которые я принял
- SMD-блок в `<details>`: тест требует, чтобы SMD-текст после `</summary>` равнялся BASE-хвосту (строго, а не «содержится»). Это соответствует «байт в байт» из раздела «Правки», и выполнено.
- Префикс `67fB18xlc3k8` до `**Стандартизированная`: абзац про корпус и `<details>` стоят между префиксом и SMD-текстом, поэтому проверка сделана как `startswith(prefix)` плюс проверка порядка.
