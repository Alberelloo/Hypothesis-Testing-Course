> Отчёт перенесён форманом из текстового ответа тестера (тестеру запрещено писать файлы отчётов). Последний круг сверху, предыдущие ниже `---`.

# Тест-отчёт Q10 (круг 2)

## Сводка
- Инвариантов в спеке: 8 (INV-1…INV-8, INV-8 добавлен ревизией 3). Покрыто: 8 из 8.
- Тестов в `tests/test_Q10.py`: 30 (с INV-8 и новыми случаями INV-2).
- Не-slow `test_Q10`: **20 passed, 0 failed** (лог `06-notslow-r3.log`, перепрогон на зафиксированном REV: `09-notslow-r3-pin.log`, 20 passed).
- Детекторы на BASE (`-k detector`): **4 passed**, в том числе новый детектор INV-2 по R-g.
- Вложенные наборы, по одному:
  - `test_B12bank.py::test_inv_6_nested_not_slow_suite_without_this_file_exit_0`: **passed** (1342 с).
  - `test_Q07.py::test_inv_4_regression_files_not_slow_pass`: **passed** (688 с).
- Вердикт тестера по кругу 2: **ALL_PASS** по сути, при одном отклонении от спеки (см. «Изменения» ниже).
- Коммитов не было. Отчёт текстом, файл `reports/tester-Q10.md` я не писал. Он уже есть в рабочем дереве, его писал кто-то другой.

## Что изменено в `tests/test_Q10.py` по ревизии 3
1. **Детектор INV-2 на BASE (R-g)**, `test_inv_2_detector_base_no_guard`. Два assert, оба выполнены:
   - (а) BASE с `SITE_BUILD_DIR=<wt>` даёт код 0, `wt/site_build` создан. Лог: `[Q10] BASE SITE_BUILD_DIR=<wt>: code=0 site_build_created=True`.
   - (б) В `git show <BASE>:site/build_site.py` нет `SITE_BUILD_DIR`. Лог: `[Q10] BASE build_site.py содержит SITE_BUILD_DIR: False`.
   - Старый assert «keep.txt удалён на BASE» снят.
2. **INV-2, случай (в), R-i**, `test_inv_2_guard_refuses_existing_file`: `SITE_BUILD_DIR` указывает на существующий файл. Код 2, файл на месте, содержимое не изменилось. PASS.
3. **INV-2, случай (г), R-i**, `test_inv_2_guard_refuses_worktree_parent`: `SITE_BUILD_DIR = wt.parent`. Код 2, снимок `os.listdir(wt.parent)` до и после совпадает, `wt/README.md` не изменён. PASS.
4. **INV-8, R-i/ревизия 3**, три теста, без реальной сборки. Подмена сделана через `monkeypatch.setattr(rev_helpers, "subprocess", SimpleNamespace(run=fake, DEVNULL=...))`. Заглушка `run` записывает `args` и `env`, код 0.
   - `test_inv_8_build_site_root_without_dest_refused`: `build_site(ROOT, dest=None)` даёт `ValueError`, вызовов `run` нет. PASS.
   - `test_inv_8_build_site_dest_sets_env_and_keeps_os_environ`: в env `SITE_BUILD_DIR == dest`, `os.environ` до и после равен. PASS.
   - `test_inv_8_build_site_no_dest_drops_var_from_child_env_only`: при `SITE_BUILD_DIR` в `os.environ` с `dest=None` ключа нет в env дочернего процесса, `os.environ` его сохранил, `out == root/site_build`. PASS.
5. **Строка в `tests/README.md`** обновлена: INV-2 (детектор на BASE, новые случаи), INV-8. Чужие staged-правки в README не трогал, правил только свою строку, в индекс не добавлял.

## Изменение, которое нужно подтвердить форману: REV по умолчанию
Спека задаёт REV = HEAD. Первый вложенный прогон B12bank (`08-b12bank-inv6-r3.log`) упал не на детекторе, а на `test_Q10::test_inv_7_diff_within_whitelist`. Причина: HEAD ушёл вперёд коммитами Q11 (`specs/Q11.md`, `tests/numcheck.py`, `tests/test_Q11.py`, отчёты Q11). `BASE..HEAD` включил их, и белый список Q10 их не пропускает. Это не нарушение Q10.

Исправление: по умолчанию REV = последний коммит с темой «Q10:» (сейчас `0f9cb1d`). Переопределение через `Q10_REV` работает как раньше. Это отступление от «REV = HEAD» из спеки. Если форман хочет строго HEAD, INV-7 надо решать иначе, например диапазоном коммитов Q10.

## Вложенные прогоны и Q11
- Во время прогонов Q11-кодер параллельно держал свои pytest (`test_B11`, `test_B01`…), на мои прогоны это не повлияло.
- Один из вложенных прогонов (`test_B12bank`) перепроверял файлы Q11 (B04, B06c, B10d2, B11, B16). После коммита Q11 (`2beb1fe`) оба вложенных набора прошли. Перезапускал после коммита, как просил координатор.

## Что не делал
- Полный `pytest tests/ -m "not slow"` в круге 2 не запускал, не просили. Итог круга 1 (3 failed, из них два каскада от детектора) не перепроверен. По логике должен быть зелёным, но это не доказано.
- Slow-прогон `test_Q10` в круге 2 не повторял. В круге 1 он был зелёным (11 passed, 2390 с).
- Таблица R-h в ADR 0027 — работа кодера, коммит `0f9cb1d`. Я её не проверял.

## Пути к логам
Каталог `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q10t/`:
- `05-notslow-r3.log`: первый прогон, 2 failed из-за моей ошибки в заглушке (нет `DEVNULL`). Исправлено.
- `05b-inv8.log`: INV-8 после исправления, 3 passed.
- `06-notslow-r3.log`: чистый не-slow, 20 passed.
- `07-detector-base-r3.log`: детекторы на BASE, 4 passed.
- `08-b12bank-inv6-r3.log`: вложенный B12bank, падение на INV-7 из-за HEAD (см. выше).
- `09-notslow-r3-pin.log`: не-slow после фиксации REV, 20 passed.
- `10-b12bank-inv6-r3-pin.log`: вложенный B12bank, 1 passed.
- `11-q07-inv4-r3-pin.log`: вложенный Q07, 1 passed.

## Состояние репозитория
- Мои worktree удалены. В `git worktree list` остались worktree Q12 (`scratchpad/q12/wt`), он не мой, я его не трогал.
- Мои изменения: `tests/test_Q10.py` (новый, не в индексе) и строка в `tests/README.md` (неиндексированная правка). Ничего не закоммичено.

---

# Тест-отчёт Q10

## Сводка
- Инвариантов в спеке: 7 (INV-1…INV-7). Покрыто тестами: 7 из 7, всего 26 тестов в `tests/test_Q10.py`.
- Уникальных тестов: прошло 25, упало 1 (детектор INV-2 на BASE).
- Вердикт тестера: **SOME_FAIL**.
- BASE = `c94cfae` (родитель `3f77a1e`), REV = `3732083` (HEAD). Worktree создавались в scratchpad и удалены в `finally`.
- Полный `pytest tests/ -q -m "not slow"`: **3 failed, 2408 passed, 2 skipped, 75 deselected за 2722.80 с (45:22)**. Прошлый чистый прогон на `c94cfae`: 2396 passed за 3501 с. Набор тестов разный (появился `test_Q10`), поэтому сравнение времени приблизительное.
- Из трёх падений одно является собственным FAIL Q10 (детектор INV-2). Два других каскадные: вложенные прогоны `tests/` внутри `test_B12bank` и `test_Q07` подхватывают `test_Q10` и падают на нём. Подробности в разделе «Полный прогон».

## Причина FAIL: ошибка предпосылки спеки, а не кода
Спека (INV-2) утверждает, что на BASE `SITE_BUILD_DIR=<tmp>/foreign` с `keep.txt` удаляет `keep.txt`. Это неверно. BASE-скрипт переменную не читает: он пишет в `wt/site_build`, а чужой каталог не трогает. Факт из лога:
```
[Q10] BASE foreign: code=0 keep_exists=True foreign=['keep.txt']
```
Тест написан буквально по спеке и падает. Я его не ослаблял. Решение о ревизии спеки за форманом. Сам детектор изоляции на BASE (INV-1 б) работает: `x` не создан, `wt/site_build` создан.

## По инвариантам

| INV | Тесты | Статус | Что показал прогон |
|---|---|---|---|
| INV-1 (крит. 1–3, slow) | 5 тестов + детектор + info | PASS | Все сборки и параллельные прогоны прошли |
| INV-2 (крит. 4) | 2 теста + детектор | PASS / **FAIL (детектор)** | Предохранитель работает, детектор на BASE ложный |
| INV-3 (крит. 5, динамика slow) | 3 регулярки + детектор + динамика | PASS | 0 нарушений на REV, 34/34/8/7 на BASE |
| INV-4 (крит. 5) | 3 теста | PASS | 0 вне помощника, 17 файлов импортируют `execute_notebook` |
| INV-5 (крит. 6) | 3 теста | PASS | Таймауты и `ValueError` как в спеке |
| INV-6 (крит. 7, slow) | таблица + 3 занятия | PASS | 02 Agg 1102 с, 05 Agg 163 с, 16 None 918 с |
| INV-7 (крит. 8) | 1 тест | PASS | Все пути в белом списке, `pages.yml` и `1./2.` не затронуты |

### INV-1: сборка сайта в worktree REV
Тесты: `test_inv_1_a_default_build_creates_site_build`, `…_b_env_build_writes_only_dest`, `…_c_default_and_env_trees_equal`, `…_d_rev_default_tree_equals_base_default`, `…_e_three_parallel_builds_on_rev` (slow).
- (а) PASS. Без переменной `wt/site_build` создан, код 0.
- (б) PASS. С `SITE_BUILD_DIR` появился `x/mkdocs.yml`, `wt/site_build` не появился.
- (в) PASS. Деревья (а) и (б) совпали по путям и sha256.
- (г) PASS. Дерево REV (а) побайтно совпало с BASE (а). Пропуска не понадобилось, изменений в `1./2./README.md/site/extra.css` между BASE и REV нет.
- (д) PASS. Лог:
```
[Q10] parallel x1: code=0 course-1/*.ipynb=22 lessons_line=True
[Q10] parallel x2: code=0 course-1/*.ipynb=22 lessons_line=True
[Q10] parallel x3: code=0 course-1/*.ipynb=22 lessons_line=True
```

**Детектор на BASE** (`test_inv_1_detector_base_ignores_env_and_writes_site_build`, PASS): `[Q10] BASE с SITE_BUILD_DIR: code=0`. `x` не создан, `wt/site_build` создан.

**Info (без assert):** `test_inv_1_info_base_parallel_builds_log`. Три параллельные сборки BASE: `code=0` ×3, stderr пуст. Гонка `Errno 39` в этом запуске не воспроизвелась. Спека называет её недетерминированной, поэтому это не проверка.

### INV-2: предохранитель (крит. 4)
- `test_inv_2_guard_refuses_foreign_nonempty_dir` PASS: код 2, `keep.txt` цел, содержимое каталога не изменилось.
- `test_inv_2_guard_refuses_repo_root` PASS: код 2, `README.md` на месте, `site_build` не создан.
- **Детектор** `test_inv_2_detector_base_foreign_keep_txt_deleted` **FAIL**:
```
E       AssertionError: на BASE keep.txt не удалён (детектор по спеке)
E       assert not True
[Q10] BASE foreign: code=0 keep_exists=True foreign=['keep.txt']
```

### INV-3: запрет прямой сборки и `ROOT/site_build` в тестах (крит. 5)
- `test_inv_3_no_build_subprocess_in_tests_rev` PASS: `[Q10] REV exec=0 exec_multiline=0`.
- `test_inv_3_no_root_site_build_path_rev` PASS: 0 совпадений `ROOT / 'site_build'`.
- `test_inv_3_no_site_build_string_literal_rev` PASS: 0 литералов `site_build/…`.
- **Детектор на BASE** `test_inv_3_detector_base_each_regex_matches` PASS: `[Q10] BASE counts: exec=34 exec_multiline=34 root_site=8 literal=7`. Все признаки ≥ 1.
- **Динамика (slow)** `test_inv_3_dynamic_nested_run_leaves_root_site_build_untouched` PASS:
```
[Q10] ROOT/site_build/mkdocs.yml до: (830057, 1796413140013226122)
[Q10] ROOT/site_build/mkdocs.yml после: (830057, 1796413140013226122); вложенный pytest code=0
613 passed, 2 skipped, 11 deselected in 188.05s
```

### INV-4: `NotebookClient` только в помощнике (крит. 5)
- `test_inv_4_notebookclient_only_in_helper_rev` PASS: проверка через ast, нарушений нет.
- `test_inv_4_base_notebook_files_import_execute_notebook_rev` PASS: все 17 файлов импортируют `execute_notebook` (в том числе код дочерних процессов в B07a, B10b, Q08).
- **Детектор на BASE** `test_inv_4_detector_base_17_files_with_notebookclient` PASS: `[Q10] BASE файлов с NotebookClient (подстрока): 17`. Состав совпадает со списком R-c.

### INV-5: помощник исполнения на синтетических ноутбуках (крит. 6, не slow)
- (а) `test_inv_5_a_cell_timeout_names_cell` PASS:
```
[Q10] INV-5a: NotebookTimeout: ячейка 1, id=c-sleep: таймаут ячейки (cell). лимит 3 с ; 4.5 с
```
- (б) `test_inv_5_b_notebook_timeout_names_cell` PASS:
```
[Q10] INV-5b: NotebookTimeout: ячейка 1, id=s1: таймаут всего ноутбука (notebook). лимит 3 с ; 4.0 с
```
- (в) `test_inv_5_c_backend_mismatch_valueerror` PASS: `ValueError` для `02/None` и `16/Agg`.

Все три сценария короче 30 с.

### INV-6: таблица бэкендов и полное исполнение (крит. 7)
- `test_inv_6_backend_table_rev2` PASS: `NOTEBOOK_BACKEND == {"02": "Agg", "05": "Agg", "16": None}` (разбор AST из REV).
- Slow, по одному на занятие (`cell_timeout=900`, `total_timeout=2400`, `cwd` в worktree REV):
```
[Q10] 02 Agg 1102 с      PASSED
[Q10] 05 Agg 163 с       PASSED
[Q10] 16 None 918 с      PASSED
```
Наблюдение для формана: 16/None занял 918 с, а не «16 с» из таблицы ревизии 2. Это согласуется с замером кодера (`test_B10d` с None: 618 с при `cell_timeout=600`): одна ячейка ждёт весь `cell_timeout`. Строка «16 | None | 16 с» в таблице ревизии 2 здесь не воспроизводится.

### INV-7: белый список изменений (крит. 8)
`test_inv_7_diff_within_whitelist` PASS. Все пути `git diff --name-only c94cfae 3732083` в белом списке. `.github/workflows/pages.yml`, `1. …/`, `2. …/` не затронуты. Полный прогон в тест не входит, его лог приведён ниже.

## Полный прогон (`pytest tests/ -q -m "not slow"`)
Итоговая строка:
```
3 failed, 2408 passed, 2 skipped, 75 deselected, 37 warnings in 2722.80s (0:45:22)
```
Все FAILED:
1. `tests/test_Q10.py::test_inv_2_detector_base_foreign_keep_txt_deleted`. Причина описана выше.
2. `tests/test_B12bank.py::test_inv_6_nested_not_slow_suite_without_this_file_exit_0`. Вложенный `pytest tests/ -m "not slow" --ignore=tests/test_B12bank.py` вернул код 1. В его выводе:
```
1 failed, 2335 passed, 3 skipped, 74 deselected in 645.69s
FAILED tests/test_Q10.py::test_inv_2_detector_base_foreign_keep_txt_deleted
```
3. `tests/test_Q07.py::test_inv_4_regression_files_not_slow_pass`. Вложенный прогон: `2 failed, 2335 passed ... in 1348.84s`, среди них тот же `test_Q10`-детектор.

Вывод: падения 2 и 3 вызваны только детектором INV-2. Других новых падений нет. Исправление предпосылки спеки (ревизия 3) должно снять каскад, но я это не проверял. Перепрогон не делал.

Прочие наблюдения (не падения):
- В логе INV-5 есть `zmq.error.ZMQError: Socket operation on non-socket` после `NotebookTimeout` (очистка ядра nbclient). Тесты зелёные, шум.
- При чтении ноутбука 02 nbformat пишет `Notebook JSON is invalid: Additional properties are not allowed ('id' was unexpected)`. Это материал курса, я его не трогал.

## Непокрытые инварианты и пробелы
- Формально все 7 инвариантов покрыты, но INV-2 детектор на BASE не может быть выполнен по тексту спеки (см. выше). Нужна ревизия 3 спеки: убрать требование «keep.txt удаляется на BASE» или заменить его детектором, который BASE в принципе может показать.
- INV-3: регулярка спеки не ловит `wt / "site_build"`. В HEAD это 4 места (test_B12bank, B13design, B17c, B30), все в сборках worktree, что спекой разрешено. Поэтому считаю это пробелом регулярки, а не нарушением.
- INV-2: проверены только 2 случая из критерия 4. Не проверены «OUT — файл» и «OUT — предок ROOT».
- Функция `build_site` из `exec_helpers` (ValueError при `dest=None` для ROOT, `os.environ` не меняется) отдельным инвариантом не описана, не тестировалась напрямую. Тесты используют прямой вызов `subprocess`.
- Гонка на BASE (`Errno 39`) недетерминирована, не проверяется.
- Ручные параллельные сборки в `ROOT/site_build` спекой не покрываются (правило в ADR).
- Полный прогон проверен по логу, не тестом (как и требует INV-7).

## Изменения и состояние репозитория
- Новый файл: `/root/Hypothesis-Testing-Course/tests/test_Q10.py` (26 тестов). Код в ответе не приведён, см. файл.
- В `/root/Hypothesis-Testing-Course/tests/README.md` добавлена одна строка для `test_Q10.py` в «Что уже есть».
- `reports/tester-Q10.md` не записан: по правилам сессии отчёт возвращён текстом.
- Ничего не закоммичено.
- Worktree: мои удалены. В `git worktree list` остался чужой worktree `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q11/wt`, он принадлежит Q11. Я его не трогал.

## Пути к логам
Все в `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q10t/`:
- `01-notslow.log`: не-slow, 14 passed, 1 failed.
- `02-detector-base.log`: `-k detector`, 3 passed, 1 failed.
- `03-slow.log`: `-m slow`, 11 passed за 2390 с.
- `04-full.log`: полный `tests/ -m "not slow"`, 3 failed, 2408 passed.
