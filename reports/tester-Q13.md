> Отчёт перенесён форманом из текстового ответа тестера (тестеру запрещено писать файлы отчётов). Последний круг сверху, предыдущие ниже `---`.

# Тест-отчёт Q13 (круг 2)

## Что изменено в тесте

Изменения только в `/root/Hypothesis-Testing-Course/tests/test_Q13.py`, блок INV-3. Остальные тесты не менялись.

1. Новый помощник `_adr7_prefix_matches_base(rev_prefix, base_text)`. Он сравнивает `prefix.rstrip("\n") + "\n"` с BASE, строки `**Статус:**` фильтруются с обеих сторон. Любое другое отличие текста до `## Ревизия Q13` даёт False.
2. `test_inv_3_adr7_text_before_q13_heading_equals_base_without_status` вызывает помощник. Пустая строка-разделитель перед заголовком трактуется как часть вставки, как указано координатором.
3. Новый детектор `test_inv_3_detector_changed_word_before_heading_fails`: в тексте REV до заголовка заменяется `## Контекст` на `## Контекст2`, и сравнение обязано дать False.

Итого в файле 46 тестов: 45 из круга 1 и один новый детектор.

## Итоги прогона

**Полный `tests/test_Q13.py` (включая slow): 46 passed, 0 failed, 1:05:17.** Лог: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q13t/k2_t1_full.log`

Ключевые строки лога:
```
tests/test_Q13.py::test_inv_3_adr7_text_before_q13_heading_equals_base_without_status PASSED [ 26%]
tests/test_Q13.py::test_inv_3_detector_changed_word_before_heading_fails PASSED [ 28%]
tests/test_Q13.py::test_inv_7_named_q07_inv4_regression_files_not_slow_pass PASSED [ 95%]
tests/test_Q13.py::test_inv_7_build_site_returns_zero PASSED             [ 97%]
tests/test_Q13.py::test_inv_7_suite_not_slow_no_failures_on_head PASSED  [100%]
======================= 46 passed in 3917.21s (1:05:17) ========================
```

Каскад INV-7 из круга 1 исчез. Причиной было падение INV-3 во вложенных прогонах (`test_B12bank`, `test_Q07`). Сейчас INV-3 проходит, и вложенные прогоны зелёные. Пять поимённых тестов INV-7 и suite-проверка PASS.

**Детектор на BASE (`Q13_REV=1128f22^`, без slow): 30 failed, 10 passed, 6 deselected.** Лог: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q13t/k2_t2_base.log`

Единственное изменение относительно круга 1 на BASE: появился новый FAILED у `test_inv_3_detector_changed_word_before_heading_fails`. Причина в том, что мутант строится из префикса REV, а `rev.index("## Ревизия Q13")` на BASE падает с ValueError, так как заголовка там нет. Это не показатель работы сравнения. Проверка самого сравнения на BASE не выполняется.

## Замечания
- Полный прогон `tests/ -q -m "not slow"` в этом круге не повторялся, по указанию координатора. Прогон круга 1 (`t3_full_suite.log`) показал 3 падения, и все три связаны с INV-3. Теперь INV-3 проходит, но новый полный прогон корпуса не делался.
- Файл `reports/tester-Q13.md` по-прежнему не записан, отчёт возвращён текстом.
- Коммитов нет, `specs/B22.md` и файлы кодера не трогались.

---

# Тест-отчёт Q13

## Сводка
- Инвариантов в спеке: 7 (INV-1…INV-7; INV-6 и INV-7 содержат поднаборы проверок, каждый проверен отдельным тестом)
- Покрыто тестами: 7 из 7. Всего тестов в `tests/test_Q13.py`: 45 (39 быстрых и 6 с пометкой `slow`: пять поимённых INV-7 и suite-проверка)
- Прогон `tests/test_Q13.py` (финальный, с полным набором, включая slow): прошло 42, упало 3
- Детектор на BASE (`Q13_REV=1128f22^`, без slow): упало 29, прошло 10
- Полный прогон `tests/ -q -m "not slow"` на HEAD: упало 3, прошло 2327, пропущено 2, не выбрано 54
- Вердикт тестера: **SOME_FAIL**

Причина единственного исходного FAIL: литеральная проверка INV-3 (побайтное равенство текста до `## Ревизия Q13`). Два FAIL в INV-7 вызваны ей же через вложенные прогоны (см. ниже).

Пути:
- Тесты: `/root/Hypothesis-Testing-Course/tests/test_Q13.py`
- Строка в README тестов: `/root/Hypothesis-Testing-Course/tests/README.md` («Что уже есть», после `test_Q09`)
- Логи: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q13t/t1_full.log` (прогон test_Q13), `t2_base_detector.log` (BASE), `t3_full_suite.log` (полный прогон)

Коммитов не делал. `specs/B22.md` и файлы кодера не трогал. Файл `reports/tester-Q13.md` не записывал: отчёт возвращён текстом, как просили.

## По инвариантам

### INV-1: канон часов (структурный)
Тесты:
- `test_inv_1_canon_pairs_17_is_2_others_unchanged`: PASS
- `test_inv_1_canon_literal_lines_and_itog_equal_spec_r1`: PASS
- `test_inv_1_canon_sums_and_numbers_from_text`: PASS

Фрагмент:
```python
cr, cb = canon(REV), canon(BASE)
assert cr["PAIRS"]["17"] == 2, cr["PAIRS"]["17"]
assert cb["PAIRS"]["17"] == 1, cb["PAIRS"]["17"]
...
objem = [(int(n), float(h)) for n, h in re.findall(r"(\d+) \w+ · ([\d.]+) ч", cr["OBJEM_LINE"])]
```
Лог:
```
tests/test_Q13.py::test_inv_1_canon_pairs_17_is_2_others_unchanged PASSED [  2%]
tests/test_Q13.py::test_inv_1_canon_literal_lines_and_itog_equal_spec_r1 PASSED [  4%]
tests/test_Q13.py::test_inv_1_canon_sums_and_numbers_from_text PASSED [  6%]
```

### INV-2: копии часов (структурный)
Тесты:
- `test_inv_2_passport_17_has_single_3h_and_rest_unchanged`: PASS
- `test_inv_2_course_readme_row_17_time_objem_and_norm_lines`: PASS
- `test_inv_2_plan_rule_line_i17_and_itog_kurs1_equal_canon_kurs2_unchanged`: PASS
- `test_inv_2_hour_sums_course_readme_and_plan_equal_canon`: PASS
- `test_inv_2_diff_course_readme_exactly_three_lines_plan_exactly_four`: PASS
- `test_inv_2_diff_readme_17_passport_and_one_insert_only`: PASS

Фрагмент:
```python
course_ops = changes(blob(BASE, COURSE_README), blob(REV, COURSE_README))
new = [l for _, _, n in course_ops for l in n]
assert len(new) == 3, new
```
Лог:
```
tests/test_Q13.py::test_inv_2_passport_17_has_single_3h_and_rest_unchanged PASSED [  8%]
tests/test_Q13.py::test_inv_2_course_readme_row_17_time_objem_and_norm_lines PASSED [ 11%]
tests/test_Q13.py::test_inv_2_plan_rule_line_i17_and_itog_kurs1_equal_canon_kurs2_unchanged PASSED [ 13%]
tests/test_Q13.py::test_inv_2_hour_sums_course_readme_and_plan_equal_canon PASSED [ 15%]
tests/test_Q13.py::test_inv_2_diff_course_readme_exactly_three_lines_plan_exactly_four PASSED [ 17%]
tests/test_Q13.py::test_inv_2_diff_readme_17_passport_and_one_insert_only PASSED [ 20%]
```
Примечание: в первом прогоне `test_inv_2_diff_readme_17...` падал из-за ошибки моего теста. difflib относит пустую строку-разделитель к вставке, а тест ожидал, что вставка начнётся с заголовка. Проверку исправил: сравниваются только непустые строки вставки. Это не расхождение со спекой.

### INV-3: ADR 0007, ревизия Q13 (контентный)
Тесты:
- `test_inv_3_adr7_status_line_mentions_revision_q13`: PASS
- `test_inv_3_adr7_heading_q13_once_and_after_b29`: PASS
- `test_inv_3_adr7_text_before_q13_heading_equals_base_without_status`: **FAIL**
- `test_inv_3_adr7_q13_section_terms_and_row_17`: PASS
- `test_inv_3_adr7_b29_table_with_q13_row_17_equals_canon`: PASS

Фрагмент падающего теста:
```python
base, rev = blob(BASE, ADR7), blob(REV, ADR7)
prefix = rev[:rev.index("## Ревизия Q13")]
def drop(t):
    return "\n".join(l for l in t.split("\n") if not l.startswith("**Статус:**"))
assert drop(prefix) == drop(base), "текст до «## Ревизия Q13» отличается от BASE (кроме строки статуса)"
```
Лог (финальный прогон):
```
tests/test_Q13.py::test_inv_3_adr7_text_before_q13_heading_equals_base_without_status FAILED [ 26%]
E       AssertionError: текст до «## Ревизия Q13» отличается от BASE (кроме строки статуса)
E       assert '# ADR 0007 ·... 2 пары».\n\n' == '# ADR 0007 ·...ли 2 пары».\n'
```
Расхождение проверено через git (`od -c`): BASE заканчивается на `2 пары».\n`, в REV перед `## Ревизия Q13` стоит пустая строка, то есть `\n\n`. Это единственное отличие. По спеке (INV-3) текст до заголовка должен быть побайтно равен BASE, поэтому тест оставлен литеральным и результат FAIL. Какой текст правится (разделитель или формулировка спеки), решают ревьюер и форман.

Остальные четыре теста INV-3 PASS на REV. На BASE все пять падают (раздела Q13 нет).

### INV-4: разрез `b15-session-break` (структурный и контентный)
Тесты:
- `test_inv_4_one_break_cell_in_17_fields_and_source`: PASS
- `test_inv_4_break_cell_position_between_cell054_and_cell055`: PASS
- `test_inv_4_shares_on_base_match_adr_range_and_threshold`: PASS
- `test_inv_4_adr19_section_terms_and_three_shares_match_recomputed`: PASS
- `test_inv_4_other_notebooks_break_count_equal_base`: PASS

Фрагмент:
```python
assert set(c) == {"cell_type", "id", "metadata", "source"}, sorted(c)
assert _src(c) == TEMPLATE.format(X=X17), "source ячейки разреза не равен шаблону Q09 с X"
...
sh = shares(BASE)  # A 0.2687, B 0.3424, C 0.6632
assert 0.40 <= sh["C"] <= 0.70, sh
```
Лог:
```
tests/test_Q13.py::test_inv_4_one_break_cell_in_17_fields_and_source PASSED [ 33%]
tests/test_Q13.py::test_inv_4_break_cell_position_between_cell054_and_cell055 PASSED [ 35%]
tests/test_Q13.py::test_inv_4_shares_on_base_match_adr_range_and_threshold PASSED [ 37%]
tests/test_Q13.py::test_inv_4_adr19_section_terms_and_three_shares_match_recomputed PASSED [ 40%]
tests/test_Q13.py::test_inv_4_other_notebooks_break_count_equal_base PASSED [ 42%]
```
Доли, пересчитанные на BASE: A 0.2687, B 0.3424, C 0.6632, всего 84090 символов. Совпадают с ADR 0019 и спекой.

### INV-5: раздел «## Две пары» в README 17 (структурный)
Тесты:
- `test_inv_5_section_two_pairs_follows_goals_and_has_two_lines`: PASS
- `test_inv_5_pairs_concatenate_to_H_and_pair2_starts_with_X`: PASS

Фрагмент:
```python
H = _h_titles(cells_of(REV))
assert len(H) == 13, f"H на REV: {len(H)}"
assert p1 + p2 == H, (p1, p2, H)
assert p2[0] == X17, p2[0]
```
Лог:
```
tests/test_Q13.py::test_inv_5_section_two_pairs_follows_goals_and_has_two_lines PASSED [ 44%]
tests/test_Q13.py::test_inv_5_pairs_concatenate_to_H_and_pair2_starts_with_X PASSED [ 46%]
```

### INV-6: регрессия и границы (включая детектор мутантов `check_head_prefix`)
Тесты, все PASS на REV:
- `test_inv_6_nb17_without_break_and_b17task_back_to_base_bytes`
- `test_inv_6_b17task_on_rev_has_new_phrase_without_1_5h`
- `test_inv_6_code_cell_count_equal_base`
- `test_inv_6_q13_commit_files_within_whitelist_and_no_b29_or_site`
- `test_inv_6_test_files_changed_only_plan_literals_no_skip[tests/test_B07a.py | test_B07c.py | test_B08.py | test_B29.py]` (4 шт.)
- `test_inv_6_b07c_commit_c3a5c44_removed_lines_only_in_inv1_body`
- `test_inv_6_detector_b07c_check_head_prefix_passes_on_rev`
- `test_inv_6_detector_b07c_mutants_raise_assertion[a0 | a30 | a_last | b10 | c_other_id | d_dup]` (6 шт.)
- `test_inv_6_detector_b07c_is_session_break_true_for_exactly_one_cell`

Фрагмент детектора:
```python
mod = load_b07c_module()  # tests/test_B07c.py из коммита c3a5c44
mut = _mutant(name, _cur_nb(), mod)
with pytest.raises(AssertionError):
    mod.check_head_prefix(old, mut, REV)
```
Лог (финальный прогон):
```
tests/test_Q13.py::test_inv_6_nb17_without_break_and_b17task_back_to_base_bytes PASSED [ 48%]
tests/test_Q13.py::test_inv_6_b17task_on_rev_has_new_phrase_without_1_5h PASSED [ 51%]
tests/test_Q13.py::test_inv_6_code_cell_count_equal_base PASSED [ 53%]
tests/test_Q13.py::test_inv_6_q13_commit_files_within_whitelist_and_no_b29_or_site PASSED [ 55%]
tests/test_Q13.py::test_inv_6_test_files_changed_only_plan_literals_no_skip[tests/test_B07a.py] PASSED [ 57%]
tests/test_Q13.py::test_inv_6_test_files_changed_only_plan_literals_no_skip[tests/test_B07c.py] PASSED [ 60%]
tests/test_Q13.py::test_inv_6_test_files_changed_only_plan_literals_no_skip[tests/test_B08.py] PASSED [ 62%]
tests/test_Q13.py::test_inv_6_test_files_changed_only_plan_literals_no_skip[tests/test_B29.py] PASSED [ 64%]
tests/test_Q13.py::test_inv_6_b07c_commit_c3a5c44_removed_lines_only_in_inv1_body PASSED [ 66%]
tests/test_Q13.py::test_inv_6_detector_b07c_check_head_prefix_passes_on_rev PASSED [ 68%]
tests/test_Q13.py::test_inv_6_detector_b07c_mutants_raise_assertion[a0] PASSED [ 71%]
tests/test_Q13.py::test_inv_6_detector_b07c_mutants_raise_assertion[a30] PASSED [ 73%]
tests/test_Q13.py::test_inv_6_detector_b07c_mutants_raise_assertion[a_last] PASSED [ 75%]
tests/test_Q13.py::test_inv_6_detector_b07c_mutants_raise_assertion[b10] PASSED [ 77%]
tests/test_Q13.py::test_inv_6_detector_b07c_mutants_raise_assertion[c_other_id] PASSED [ 80%]
tests/test_Q13.py::test_inv_6_detector_b07c_mutants_raise_assertion[d_dup] PASSED [ 82%]
tests/test_Q13.py::test_inv_6_detector_b07c_is_session_break_true_for_exactly_one_cell PASSED [ 84%]
```

### INV-7: исполняемость suite
Тесты:
- `test_inv_7_named_b07c_inv1_green_on_head`: PASS (slow)
- `test_inv_7_named_b17a_inv3_b07c_green_on_head`: PASS (slow)
- `test_inv_7_named_b17b_inv3_b07c_green_on_head`: PASS (slow)
- `test_inv_7_named_b17b_inv5_regression_suites_green_b17a`: PASS (slow)
- `test_inv_7_named_q07_inv4_regression_files_not_slow_pass`: **FAIL** (slow)
- `test_inv_7_build_site_returns_zero`: PASS
- `test_inv_7_suite_not_slow_no_failures_on_head`: **FAIL** (slow)

Фрагмент:
```python
@pytest.mark.slow
def test_inv_7_suite_not_slow_no_failures_on_head():
    r = _run_pytest("tests/", "-m", "not slow", "--ignore=tests/test_Q13.py")
    assert r.returncode == 0, r.stdout[-3000:]
```
Лог (финальный прогон):
```
tests/test_Q13.py::test_inv_7_named_q07_inv4_regression_files_not_slow_pass FAILED [ 95%]
tests/test_Q13.py::test_inv_7_build_site_returns_zero PASSED [ 97%]
tests/test_Q13.py::test_inv_7_suite_not_slow_no_failures_on_head FAILED [100%]
```
Причина FAIL: вложенные прогоны корпуса включают `tests/test_Q13.py` (не-slow тесты). Внутри них падает `test_inv_3_adr7_text_before...`, и это же видно в выводе `test_Q07` и `test_B12bank`. В логе suite-прогона: `FAILED tests/test_B12bank.py::test_inv_6_nested_not_slow_suite_without_this_file_exit_0` и `FAILED tests/test_Q07.py::test_inv_4_regression_files_not_slow_pass`. Единственное исходное падение в подпрогонах одно: INV-3. По спеке «если хоть один из пяти падает, INV-7 не выполнен».

Сборка сайта: `test_inv_7_build_site_returns_zero` PASS, rc = 0.

## Детектор на BASE (`Q13_REV=1128f22^`, без slow)
Итог: 29 FAILED, 10 PASSED, 6 deselected (4 с с.с. секунд). Лог: `t2_base_detector.log`.

Ожидаемые падения на BASE: INV-1 (3 из 3), INV-2 (6 из 6), INV-3 (5 из 5), INV-4 (3 из 5: поля разреза, позиция, ADR 0019), INV-5 (2 из 2), INV-6 (nb17, b17task, код-ячейки, 4 теста файлов, два мутанта `c_other_id`/`d_dup`, `is_session_break`).

Проходят на BASE, и это не ошибка детектора:
- `test_inv_4_shares_on_base_match_adr_range_and_threshold`: проверяет только BASE.
- `test_inv_4_other_notebooks_break_count_equal_base`: сравнивает два состояния, на BASE они равны.
- `test_inv_6_q13_commit_files_within_whitelist_and_no_b29_or_site`: уровень коммитов.
- `test_inv_6_b07c_commit_c3a5c44_removed_lines_only_in_inv1_body`: уровень коммита.
- `test_inv_6_detector_b07c_check_head_prefix_passes_on_rev`: на BASE префикс тот же, что у родителя.
- Мутанты `a0`, `a30`, `a_last`, `b10`: чекер ловит их на любой ревизии.
- `test_inv_7_build_site_returns_zero`: сборка на BASE работает.

Отклонение от спеки: ожидалось, что детектор B07c на BASE падает с `AttributeError` (нет `check_head_prefix`). Это не происходит, потому что модуль берётся из коммита `c3a5c44`, где функция есть. Причина: в REV (`1128f22`) функции нет. Детектор на BASE падает через проверку `is_session_break` («ячеек разреза на REV: 0»).

## Полный прогон `tests/ -q -m "not slow"` (HEAD)
Итог: 3 failed, 2327 passed, 2 skipped, 54 deselected, 50:08. Лог: `t3_full_suite.log`.
- `tests/test_Q13.py::test_inv_3_adr7_text_before_q13_heading_equals_base_without_status` (исходный FAIL)
- `tests/test_B12bank.py::test_inv_6_nested_not_slow_suite_without_this_file_exit_0` (каскад через вложенный `tests/`, в нём падает INV-3)
- `tests/test_Q07.py::test_inv_4_regression_files_not_slow_pass` (каскад, то же)

В `test_Q13.py` нет skip и xfail. Два пропуска в полном прогоне из других тестов корпуса, их источник я не выяснял.

## Непокрыто и отклонения от соглашения
- REV: по соглашению это `1128f22`. Для детектора B07c взят модуль из `c3a5c44`, потому что в `1128f22` нет `check_head_prefix`. Так же проверяется `c3a5c44` через `git diff`.
- INV-7 «REV ⊆ BASE» автоматически не проверяется. Проверено, что на HEAD падений нет; сравнение с BASE — отдельный прогон.
- Обнаружена рекурсия: без пометки `slow` поимённые INV-7 тесты запускают `test_B17b`, тот запускает `test_B17site`, а тот — `tests/` с `test_Q13.py`, и цикл не заканчивается. Пометил подпроцессные тесты `slow`; в корпусе вложенные вызовы `tests/` уже есть (`test_B12bank`, `test_B17c`, `test_B17site`), и их полный прогон занимает около часа.
- В `tests/README.md` строка добавлена в середину списка «Что уже есть». Тестов, читающих содержимое README, нет.
- Во время прогона в `git status` появились `specs/Q04.md` и `specs/Q08.md`. Не мои, не трогал.
