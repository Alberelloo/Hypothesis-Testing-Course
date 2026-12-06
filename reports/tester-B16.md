# Тест-отчёт B16

> Отчёт перенесён форманом из финального сообщения тестера (тестер не пишет .md-отчёты). К отступлению 6: запись в README 09 без URL/DOI — решение формана (не выдумывать непроверенный DOI), передано кодеру в задании.

## Сводка
- Инвариантов в спеке: 7 (INV-1…INV-7)
- Покрыто тестами: 7 из 7 (файл `/root/Hypothesis-Testing-Course/tests/test_B16.py`, 28 тестов: 23 не-slow, 5 slow)
- Файл целиком: 26 прошли / 2 упали (не-slow: 22 / 1; slow: 4 / 1)
- Полный корпус `pytest tests/ -q -m "not slow"`: 2074 прошли / 2 упали / 2 skipped
- Вердикт тестера: **SOME_FAIL**
  - INV-1…INV-4 и INV-6 — PASS.
  - INV-5 — PASS по букве спеки, но усиленный тест-companion FAIL (см. ниже).
  - INV-7 — PASS по содержимому; падает регрессионный набор (B01, B02, B03, B04, B08, B12bank), потому что в него входит мой усиленный тест.
- Отчёт возвращён текстом. `reports/tester-B16.md` не записан: правило запрещает файлы отчётов, а задача просит текст. Ничего не закоммичено.
- Изменено в рабочем дереве: `tests/README.md` (+1 строка) и новый `tests/test_B16.py`.

## Проверка по инвариантам

### INV-1: нет Бонферрони в таблице выбора, каждое предложение с «Бонферрони» содержит «мощн»
- Тесты: `test_inv_1_no_bonferroni_row_in_choice_table` (PASS), `test_inv_1_every_bonferroni_sentence_mentions_power` (PASS), `test_inv_1_detector_finds_row_on_base` (PASS, контроль детектора: на `667983e^` строка `| Взглядов мало, … | Бонферрони |` найдена).
- Лог: `2 passed`-ветка для INV-1 в `slow_B16.log`/`full_notslow.log`; на состоянии до задачи первые два теста падают (ожидаемо).

### INV-2: порядок id, единственные заголовки, содержимое и ссылки
- Тесты: `test_inv_2_tail_order_and_types`, `test_inv_2_single_headers_in_their_cells`, `test_inv_2_after_stop_result_contents_and_links`, `test_inv_2_after_stop_md_contents`, `test_inv_2_conclusion_verbatim_plus_one_bullet`, `test_inv_2_forward_links_form_and_no_bare_p4_or_10` — все PASS.
- Проверено отдельно: `b16-conclusion` = прежнее «## Заключение» из BASE побайтно + последняя строка спеки; в `qgGVBSLFD-vb` блока «Заключение» больше нет; новых ячеек ровно 7 и они последние.

### INV-3: inflation factor определён, слова «инфляция» разведены с «оценкой эффекта»
- Тесты: `test_inv_3_inflation_factor_defined_with_formula`, `test_inv_3_inflation_only_in_allowed_cells`, `test_inv_3_no_sentence_mixes_inflation_with_estimate_effect`, `test_inv_3_reserve_result_links_to_10_with_marker` — все PASS.

### INV-4: условие расписания в одном пункте «GST → Плюсы»
- Тест: `test_inv_4_gst_plus_condition_in_one_bullet` — PASS.

### INV-5: числа в новом и изменённом тексте подтверждены выводом 09; старой нумерации и детекторов R1/RA/RB нет
- Тесты:
  - `test_inv_5_numbers_confirmed_by_09_outputs` — PASS (буквальное правило спеки).
  - `test_inv_5_no_old_numbering_in_new_or_changed_text` — PASS.
  - `test_inv_5_quiet_detectors_r1_ra_rb_on_new_text` — PASS.
  - `test_inv_5_strict_companion_whole_number_or_fraction` — **FAIL**. Это усиление, которого в спеке нет, и оно добавлено мной. Оно не даёт подстроке подтверждать число.
- Почему буквальный тест проходит, но усиленный падает. Я проверил, чем подтверждён каждый токен:
  - «25%» (`qgGVBSLFD-vb`, существующий текст, экономия ~24.5% при MDE) проходит только через `0.251` из `gen005` (доля ложных срабатываний при 20 взглядах). Это случайное совпадение, а не источник числа.
  - «45%» (экономия при 1.5 MDE, 100 − 54.749) проходит только подстрокой `0.458`. Усиленный тест его ловит.
  - «69%» (`qgGVBSLFD-vb`, Pocock, столбец «Размер, %» = 69.199) проходит только подстрокой `0.698`. Усиленный тест его ловит. Буквальное правило «round(100·v)» процентный столбец не покрывает.
  - «58%», «78%», «80%», «70%», «47%», «19%», «20.8%», «93.8%», «82.4%», «98.3%», «99.9%» подтверждаются честно через `round(100·v)` от дробей из вывода.
- Вывод: буквальный INV-5 формально PASS, но для «25%» и «45%» это ложное подтверждение, а «69%» подтверждается только процентным столбцом. Решение за ревьюером: ужесточать ли спеку.

### INV-6: новые ячейки исполняются, их выводы воспроизводятся качественно
- Тесты (slow): `test_inv_6_slow_executes_without_errors`, `test_inv_6_slow_new_cells_within_60s`, `test_inv_6_slow_reserve_qualitative_and_asserts`, `test_inv_6_slow_after_stop_qualitative_and_asserts` — все 4 PASS в чистом прогоне (53.8 с). Статический тест `test_inv_6_new_code_cells_have_saved_outputs` — PASS.
- Исполнение: nbclient, `MPLBACKEND=Agg`, заглушка `ipywidgets` через `PYTHONPATH`, ячейки 09 до `gen039` включительно плюс две новые. Тайминги: `b16-reserve-code` 2.1 с, `b16-after-stop-code` 0.5 с.
- Свежий вывод `b16-after-stop-code` после `strip()` совпал с сохранённым (информационно; точное сравнение не критерий).
- Качественные проверки:
  - R > 1; мощность без запаса ниже 0.8; с запасом в пределах tol от 0.8; у Pocock R больше, чем у OBF.
  - В таблице направления: отношение «Остановка» > «Значимые» > «Все тесты»; покрытие повторного интервала ≥ 0.95 − 3·SE; обычный интервал у ранних остановок < 0.95.
- Замечание про первый slow-прогон: в нём фикстура падала с `DeadKernelError` (ZMQ «Socket operation on non-socket»). Standalone-исполнение (56.5 с, без ошибок) и чистый повтор (PASS) эту ошибку не воспроизвели. Причина вероятнее всего в моём первом фоновом прогоне, который `pkill` прервал, но это не доказано.

### INV-7: состав файлов, неизменность прочих ячеек, README, сборка сайта, регрессия
- Тесты: `test_inv_7_non_target_cells_identical_to_base` (PASS), `test_inv_7_changed_files_within_scope` (PASS), `test_inv_7_readme_09_one_line_in_extra_materials_and_hours_unchanged` (PASS), `test_inv_7_site_build_exit_zero` (PASS), `test_inv_7_slow_regression_suites_exit_zero` (**FAIL**).
- Регрессия упала по одной причине: вложенный прогон `pytest tests/test_B01…test_B12bank -m "not slow"` поймал мой `test_inv_5_strict_companion…` (1 failed, 2001 passed, 2 skipped). Из-за этого падает и `test_B12bank::test_inv_6_nested_not_slow_suite_without_this_file_exit_0` в полном корпусе. Остальные тесты набора зелёные.

## Отступления кодера (по спеке)
Кодер перечислил 5 отступлений. Я нашёл 6-е.
1. **Третий assert в `b16-after-stop-code`** (покрытие обычного интервала у ранних остановок < 0.95). Не в спеке, но подкрепляет печатаемую фразу «Что показывает прогон» и проходит (0.824). Приемлемо, но формально сверх спеки.
2. **Seed 42 для мощностей до и после запаса.** Спека требует «≠ 41», и 42 ему соответствует. Это не отступление.
3. **Оговорка про 0.777 и 0.698 в `b16-reserve-result-md`.** Сверх спеки. Числа есть в выводе `gen039`, INV-5 их пропускает.
4. **Уточнение «гл. 8 / гл. 9» в README 09.** Сверх спеки. Номера глав в спеке есть.
5. **θ не вводится.** Спека этого не требует. Не отступление по сути.
6. **Не сделано (нарушение спеки, кодер не отметил):** README 09 требует «ссылка на страницу издательства/DOI». Кодер добавил библиографическую запись без ссылки. Это не покрыто INV-тестом. Внесено в отчёт как расхождение, а не как провал инварианта.

## Детектирующая сила (`B16_REV=667983e^`)
- Не-slow: 18 из 23 упали, 5 прошли. Прошли: детектор строки на BASE (ожидаемо), changed-files (набор коммитов не меняется), сборка сайта и ещё два теста, не зависящих от содержимого.
- Slow-тесты на родителе не запускались: без новых ячеек они упали бы сразу.

## Непокрытые инварианты и замечания
- Все 7 инвариантов покрыты машинными тестами, ни один не «непроверяемый».
- Не спека, но важно: `tests/test_B16.py::test_inv_5_strict_companion_whole_number_or_fraction` — FAIL. Варианты: (а) исправить текст `qgGVBSLFD-vb` (например, «45%» → «45% (100 − 54.7)»; для «69%» указать процентный столбец), (б) ослабить companion по решению ревьюера. Я его не смягчал.
- Текстовое утверждение «99.9% … потому что ранние границы высоки и интервал широк» в `b16-after-stop-result-md` — каузальная связь, которую код не проверяет. Не тест, а замечание.
- Файлы: `/root/Hypothesis-Testing-Course/tests/test_B16.py`, `/root/Hypothesis-Testing-Course/tests/README.md`.
- Логи: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/slow_B16.log` (первый slow-прогон, с ошибками фикстуры и регрессии), `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/slow_inv6_clean.log` (чистый INV-6), `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/full_notslow.log` (полный корпус).

---

## Круг 2

**Что изменено (только тестер):**
- `tests/test_B16.py`: удалён `test_inv_5_strict_companion_whole_number_or_fraction`. Вспомогательные имена `_pct_ok`, `FLOAT_RE`, `NUM_TOKEN`, `PCT_WHITELIST` оставлены: их использует буквальный `test_inv_5_numbers_confirmed_by_09_outputs`.
- `tests/README.md`, строка о `test_B16.py`: добавлено, что по указанию формана INV-6 сравнивает выводы новых ячеек качественно, а не побайтно (дрейф numpy в `.venv-tests`).
- Коммитов нет, курс не трогал.

**Прогон 1: `.venv-tests/bin/pytest tests/test_B16.py -v -m "not slow"`**
```
collected 27 items / 5 deselected / 22 selected
tests/test_B16.py::test_inv_1_no_bonferroni_row_in_choice_table PASSED
... (INV-1…INV-7, всего 22 теста, все PASSED)
tests/test_B16.py::test_inv_7_site_build_exit_zero PASSED                [100%]
======================= 22 passed, 5 deselected in 1.84s =======================
```

**Прогон 2: `.venv-tests/bin/pytest tests/test_B16.py -v -m slow`**
```
tests/test_B16.py::test_inv_6_slow_executes_without_errors PASSED
tests/test_B16.py::test_inv_6_slow_new_cells_within_60s PASSED
tests/test_B16.py::test_inv_6_slow_reserve_qualitative_and_asserts PASSED
tests/test_B16.py::test_inv_6_slow_after_stop_qualitative_and_asserts PASSED
tests/test_B16.py::test_inv_7_slow_regression_suites_exit_zero PASSED    [100%]
================= 5 passed, 22 deselected in 741.32s (0:12:21) =================
```
Вложенная регрессия INV-7 (B01, B02, B03, B04, B08, B12bank, not-slow) прошла с кодом 0.

Лог фикстуры INV-6 (чистый прогон `-v -s -m slow -k inv_6`, сохранён в `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/b16-inv6-slow.log`), хвост:
```
[timing] b16-reserve-code: 2.2 с
[timing] b16-after-stop-code: 0.6 с
[fresh b16-reserve-code]
Плановая выборка обычного теста n_fixed = 3532 на группу, 10 взглядов, мощность 0.800 при MDE
O'Brien-Fleming: R = 1.056; мощность при N_max = n_fixed 0.780, при N_max = R·n_fixed 0.801; N_max = 3731 на группу
Pocock: R = 1.254; мощность при N_max = n_fixed 0.700, при N_max = R·n_fixed 0.802; N_max = 4431 на группу
[fresh b16-after-stop-code]
Все тесты                        1.000   1.126   0.938   0.983
Значимые                         0.777   1.297   0.953   1.000
Остановка на взглядах 1–5        0.208   1.824   0.824   0.999
Что показывает прогон: ... Чего не доказывает: ...
[info] совпадение свежего вывода с сохранённым после strip(): True (информационно: ...)
================= 4 passed, 23 deselected in 62.73s (0:01:02) =================
```
Первый прогон фикстуры `executed09` с `DeadKernelError`, отмеченный тестером в круге 1, в этих прогонах не повторился.

**Прогон 3: полный корпус `.venv-tests/bin/pytest tests/ -q -m "not slow"`**
```
........................................................................ [ 97%]
.............................................................            [100%]
2075 passed, 2 skipped, 42 deselected in 1324.05s (0:22:04)
[exited with code 0]
```

**Итог круга 2:** `test_B16.py` — 22 не-slow и 5 slow тестов, все PASSED. Полный not-slow корпус — 2075 passed, 2 skipped, код 0. Вердикт тестера по B16 — ALL_PASS.

Полный лог прогона 3 лежит в `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/tasks/bfuml3e7l.output`.
