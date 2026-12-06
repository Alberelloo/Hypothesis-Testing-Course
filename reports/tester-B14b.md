# Тест-отчёт B14b

> Отчёт перенесён форманом из финального сообщения тестера.

## Сводка
- Инвариантов в спеке: 7 (INV-1…INV-7)
- Покрыто тестами: 7 из 7 (тестов в `tests/test_B14b.py`: 67, из них 2 slow)
- Прошло / упало (быстрые, `-m "not slow"`): 65 / 0 (2 deselected)
- Прошло / упало (slow, `-m slow`): 2 / 0
- Детектирующая сила (`B14B_REV=9398198^`, быстрые): 56 падают, 9 проходят. Проходящие на родителе тесты проверяют HEAD или метаданные, которые родитель не меняет (сайт, `test_B05`, `notebook_metadata_equal`, файлы коммитов).
- Вердикт тестера: **ALL_PASS**

Замечание о ходе работы: в первом прогоне было 3 падения, все из-за дефектов моих тестов, а не реализации. Исправлено: сравнение `ast.unparse` для `0.20` (стало сравнением литералов), regex для «расходится», и MIME вывода графика для 10 (plotly, по спеке «Общее»). Также добавлена проверка непустоты блока в INV-5, иначе тест проходил вакуумно на родителе. Ни один из исправлений не ослабляет инвариант.


## По инвариантам

### INV-1: структура: блоки `b14-*` на месте, прочие ячейки равны BASE по dict (с outputs), id, metadata, файлы задачи
- Тесты: `test_inv_1_non_b14_cells_equal_base[10|12]`, `test_inv_1_single_block_before_anchor[10|12]`, `test_inv_1_cell_ids_and_types[10|12]`, `test_inv_1_notebook_metadata_equal[10|12]`, `test_inv_1_task_commit_files_within_allowed`
- Статус: **PASS**
- Лог (сокращённо, из полного прогона):
```
test_inv_1_non_b14_cells_equal_base[10] PASSED
test_inv_1_non_b14_cells_equal_base[12] PASSED
test_inv_1_single_block_before_anchor[10] PASSED
test_inv_1_single_block_before_anchor[12] PASSED
test_inv_1_cell_ids_and_types[10] PASSED
test_inv_1_cell_ids_and_types[12] PASSED
test_inv_1_notebook_metadata_equal[10] PASSED
test_inv_1_notebook_metadata_equal[12] PASSED
test_inv_1_task_commit_files_within_allowed PASSED
```

Код ключевого теста:
```python
@pytest.mark.parametrize("k", LECTURES)
def test_inv_1_non_b14_cells_equal_base(k):
    base = _cells(BASE, k)
    rev_all = _cells(REV, k)
    assert len(rev_all) == len(base) + 6, f"число ячеек: BASE {len(base)}, REV {len(rev_all)}"
    rev = [c for c in rev_all if not _is_new(c)]
    assert [_cid(c) for c in rev] == [_cid(c) for c in base], "список id без b14-* отличается от BASE"
    diff = [_cid(a) for a, b in zip(rev, base) if a != b]
    assert not diff, f"ячейки, отличающиеся от BASE: {diff[:10]}"
```

### INV-2: сигнатуры, `FutilityDecision`, идентичность `EffectResult`, запреты в `b14-func`, свободные имена, отсутствие `theta`
- Тесты: `test_inv_2_analyze_clusters_signature`, `test_inv_2_futility_decision_signature`, `test_inv_2_futility_decision_dataclass_frozen_fields`, `test_inv_2_effect_result_dataclass_fields_in_10_and_12`, `test_inv_2_effect_result_source_identical_02_05_10_12`, `test_inv_2_no_plot_or_print_names_in_func[10|12]`, `test_inv_2_free_names_defined_in_cell[10|12]`, `test_inv_2_no_theta_key_in_details[10|12]`
- Статус: **PASS**
- Лог: все 11 тестов INV-2 PASSED (см. полный лог ниже).

Код (сравнение `EffectResult` между ноутбуками):
```python
def test_inv_2_effect_result_source_identical_02_05_10_12():
    segs = {
        "02": _class_segment_at("HEAD", "02"),
        "05": _class_segment_at("HEAD", "05"),
        "10": _class_segment_at(REV, "10"),
        "12": _class_segment_at(REV, "12"),
    }
    ref = segs["02"]
    diff = [k for k, s in segs.items() if s != ref]
    assert not diff, f"класс EffectResult различается в: {diff}"
```

### INV-3: исполнение `b14-func` через `python -I` (код 0, валидность, ValueError, seed, 3+3 permutation)
- Тесты: `test_inv_3_a_func_alone_exit_zero[10|12]`, `test_inv_3_b_results_valid_12[cr2|wild|permutation]`, `test_inv_3_b_k_counts_and_details_12`, `test_inv_3_c_value_error_cases_12`, `test_inv_3_d_seed_reproducible_12`, `test_inv_3_e_permutation_3_plus_3_12`, `test_inv_3_b_valid_results_10[known_e0|known_e2|welch_e0|welch_e2]`, `test_inv_3_b_determinism_and_cp_monotone_10`, `test_inv_3_c_value_error_cases_10`
- Статус: **PASS** (все 27 тестов INV-3)
- Адаптация: у `futility_decision` нет параметра `seed`, поэтому INV-3(г) для 10 проверяется как детерминизм повторного вызова и монотонность CP по сдвигу. Это отмечено в тесте.
- Отступление кодера учтено: для 3+3 `permutation` проверяется только бесконечная граница и `n_assignments == 20`, строгого `p ≥ 0.1` нет.
- Лог фрагмент:
```
test_inv_3_e_permutation_3_plus_3_12 PASSED
test_inv_3_b_determinism_and_cp_monotone_10 PASSED
test_inv_3_c_value_error_cases_10 PASSED
```

Код (runner, запуск в отдельном процессе):
```python
def _run_in_tmp(code_text, runner, args=(), timeout=300):
    with tempfile.TemporaryDirectory(prefix="b14b_") as tmp:
        Path(tmp, "func.py").write_text(code_text, encoding="utf-8")
        Path(tmp, "run.py").write_text(runner, encoding="utf-8")
        return subprocess.run([sys.executable, "-I", "run.py", *args], cwd=tmp, capture_output=True, text=True,
                              encoding="utf-8", timeout=timeout, env={**os.environ, "MPLBACKEND": "Agg"})
```

### INV-4: эквивалентность cr2 (numpy и statsmodels), копии cell-028 (seed 0…49), согласование CI и p (40 наборов, B=999), формулы CP, slow-прогоны
- Тесты (быстрые): `test_inv_4_cr2_matches_numpy_and_statsmodels[11-5-7|12-9-4]`, `test_inv_4_copies_of_cell_028_seeds_0_49[wild|permutation]`, `test_inv_4_ci_p_consistency_40_sets`, `test_inv_4_futility_cp_known_sigma_formula`, `test_inv_4_futility_cp_welch_and_monotone`
- Тесты (slow): `test_inv_4_slow_full_execution_10_stream_matches_saved`, `test_inv_4_slow_prefix_12_stream_matches_saved_and_static_names`
- Статус: **PASS** (7 быстрых и 2 slow)
- Время: CI↔p на 40 наборах — 23.8 с (меньше порога 60 с, поэтому оставлен быстрым). Полный прогон 10 — 442.4 с. Префикс 12 (до gen026 + блок + ячейка тестера) — 54.6 с.
- Ничьи: копии cell-028 при seed 0…49 дали строки ±(1,…,1) для wild (условие «есть seed с n_tie > 0» выполнено). Результат по `wild` и `permutation` соответствует спеке.
- В slow-префиксе тестер добавил во временный ноутбук (не в репозиторий) независимую проверку копий на данных `cell-026` (seed 0…49, B=199, оба метода): `TESTER copy-026 OK`.
- Лог фрагмент:
```
[timing] INV-4 CI↔p, 40 наборов: 23.8 s, результатов: 120
[timing] полный прогон 10: 442.4 s
[timing] префикс 12 (до gen026 + блок + тестер): 54.6 s
test_inv_4_slow_full_execution_10_stream_matches_saved PASSED
test_inv_4_slow_prefix_12_stream_matches_saved_and_static_names PASSED
```

Код (согласование CI и p):
```python
def test_inv_4_ci_p_consistency_40_sets():
    mod = analyze_clusters_mod()
    for i in range(40):
        df = _set_df(i)
        for method in ("cr2", "wild", "permutation"):
            res = mod.analyze_clusters(df, "cluster", "group", "y", control=0, treatment=1,
                                       method=method, n_resamples=999, seed=i)
            alpha = 1 - res.conf_level
            zero_in_ci = res.ci_low <= 0 <= res.ci_high
            assert zero_in_ci == (res.p_value >= alpha), ...
            if method == "cr2":
                continue
            tol = res.details["ci_tol"]
            if math.isfinite(res.ci_high):
                assert _p_at(df, method, i, res.ci_high) >= alpha
                assert _p_at(df, method, i, res.ci_high + 2 * tol) < alpha
            # симметрично для ci_low
```

### INV-5: свёртка `b14-plot`, отсутствие графических вызовов вне неё, сайт (`<details>` перед `hide-input`), mkdocs
- Тесты: `test_inv_5_plot_cell_folded_with_output[10|12]`, `test_inv_5_no_plotting_outside_plot_cell[10|12]`, `test_inv_5_plot_cell_has_function[10|12]`, `test_inv_5_site_details_before_hide_input[10|12]`, `test_inv_5_mkdocs_remove_input_tags`
- Статус: **PASS**
- Замечание: для 10 вывод графика — `application/vnd.plotly.v1+json`, для 12 — `image/png`. Это соответствует спеке (раздел «Общее»).
- Лог фрагмент: все тесты INV-5 PASSED (полный лог ниже).

### INV-6: числа в md ⊂ выводам, детекторы B01/B03/B04, ключевые фразы, ADR `## B14b`, `test_B05` зелёный
- Тесты: `test_inv_6_numbers_in_md_are_in_outputs[10|12]`, `test_inv_6_no_old_numbering_in_new_md[10|12]`, `test_inv_6_forward_links_have_marker[10|12]`, `test_inv_6_no_paragraph_with_RA_and_RB[10|12]`, `test_inv_6_required_phrases_12`, `test_inv_6_required_phrases_10`, `test_inv_6_adr_b14b_section`, `test_inv_6_test_b05_numbers_green_without_new_allowed`
- Статус: **PASS** (все 12 тестов)
- Лог фрагмент: см. полный лог.

### INV-7: коммиты не трогают запрещённые файлы; `python3 site/build_site.py` — код 0; регрессия
- Тесты: `test_inv_7_build_site_exit_zero`, `test_inv_7_task_commits_do_not_touch_frozen_files`
- Статус: **PASS**
- Регрессия: полный прогон корпуса `pytest tests/ -q -m "not slow"` — **1525 passed, 2 skipped, 17 deselected**, 370 с, код 0.

## Непокрытые инварианты
Непокрытых нет. Два ограничения, которые я сознательно зафиксировал:
- INV-3(г) для 10 адаптирован (детерминизм вместо seed), см. выше.
- Проверка «примеры в md 10/12 соответствуют выводам» охватывает только числа по строковому сравнению (как в `test_B14a`). Совпадения по округлению, если они есть, тест не ловит как расхождение.

## Полный лог прогона

Быстрые тесты B14b (`pytest tests/test_B14b.py -q -m "not slow"`):
```
.................................................................        [100%]
65 passed, 2 deselected in 38.58s
```

Полный лог корпуса без slow (`tests/`, `-m "not slow"`):
```
1525 passed, 2 skipped, 17 deselected in 370.01s (0:06:10)
[exited with code 0]
```

Slow-прогон (`pytest tests/test_B14b.py -v -s -m slow`):
```
tests/test_B14b.py::test_inv_4_slow_full_execution_10_stream_matches_saved
[timing] полный прогон 10: 442.4 s
PASSED
tests/test_B14b.py::test_inv_4_slow_prefix_12_stream_matches_saved_and_static_names
[timing] префикс 12 (до gen026 + блок + тестер): 54.6 s
PASSED
================= 2 passed, 65 deselected in 498.53s (0:08:18) =================
```

Детектирующий прогон на родителе (`B14B_REV=9398198^`, быстрые):
```
56 failed, 9 passed, 2 deselected in 6.80s
```

Файлы, изменённые тестером: `/root/Hypothesis-Testing-Course/tests/test_B14b.py` (новый), `/root/Hypothesis-Testing-Course/tests/README.md` (строка о `test_B14b.py`). Коммита нет, ноутбуки, спека и файлы курса не менялись.