# Тест-отчёт B30

> Отчёт перенесён форманом из финального сообщения тестера. П. 2 «Фактических замечаний»: посторонний процесс — зависший shell предыдущей сессии формана (ждал stdin, файлы не менял), завершён форманом.

Коммит кодера: `4adc402` (единственный коммит «B30:»). BASE = `4adc402^`, REV = `4adc402`. Коммиты не созданы, файлы курса и сборщик не правились. Worktree после прогонов: только основной.

## Сводка
- Инвариантов в спеке: 6 (INV-1…INV-6)
- Покрыто тестами: 6 (102 теста в `tests/test_B30.py`: быстрых 93, slow 9)
- Прошло / упало: 6 / 0 (все INV, slow и быстрые)
- Вердикт тестера: ALL_PASS

Основания для вердикта:
- Медленный прогон `tests/test_B30.py -m slow`: 9 passed, exit 0.
- Быстрый прогон `tests/ -m "not slow"`: 1674 passed, 2 skipped, exit 0. Оба пропуска в `test_B01.py:237` и `:331` (файл вне папки занятия; семинар без путей к данным), к B30 не относятся.

Выполнено по порядку: сначала быстрый набор, затем slow, затем проверки правки B17site и финальный быстрый набор. Параллельных pytest со стороны тестера не было.

## Одно решение тестера, которое нужно видеть

В первом быстром прогоне INV-2 (в) упал на 29 страницах. Причина: на каждой странице есть ссылка `./`. Она берётся из шапки ноутбука `[Исходник на GitHub](./)` и ведёт на саму страницу. Это не D3 и не `playbook/`, поэтому её нельзя считать R1-ссылкой из источника. Я исключил ссылки на саму страницу из счёта страницы и перезапустил тесты. Это изменение теста после увидения падения. Я его раскрываю, а не прячу. Формулировка ожидания в спеке не менялась.

## По инвариантам

### INV-1: 0 битых внутренних href на собранном сайте; контрольные ссылки работают; обход на BASE их ловит
- Тесты (slow, все PASS):
  - `test_inv_1_rev_mkdocs_build_exit_0_without_link_warnings`: PASS
  - `test_inv_1_rev_zero_broken_internal_links`: PASS
  - `test_inv_1_rev_control_links_resolve`: PASS
  - `test_inv_1_detector_base_build_finds_control_links_broken`: PASS
- Статус: PASS
- Устройство: сборки BASE и REV в `git worktree` во временной папке `tempfile`, удаляются в `finally`. `mkdocs` берётся из env `B30_MKDOCS`, иначе из `.venv-site/bin/mkdocs` (версия 1.6.1). Обход HTML через `html.parser`.
- Код тестов: `tests/test_B30.py`, функции `_crawl` и `test_inv_1_*`, строки около 180–330.
- Лог (хвост `-rA`, сокращённо; полный лог в `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/slow_b30.log`):

```
.........   [100%]
UserWarning: INV-1 REV: mkdocs код 0; строк WARNING: 1; со «contains a link»: 0
UserWarning: INV-1 REV: страниц 34, внутренних href 1441, разрешено 1441, битых 0; якорей с #: 0, без id на целевой странице: 0 (информация, не assert)
UserWarning: BASE: битых внутренних href 93; на course-1/l17/index.html битые: ['l02.ipynb', 'l04.ipynb', 'l05.ipynb', 'l06.ipynb', 'l07.ipynb', 'l09.ipynb', 'l16.ipynb', 'l17-playbook/design-doc-template.md', 'l17-playbook/lifecycle-and-roles.md', 'l17.ipynb', 'p1.ipynb']
PASSED test_inv_1_rev_mkdocs_build_exit_0_without_link_warnings
PASSED test_inv_1_rev_zero_broken_internal_links
PASSED test_inv_1_rev_control_links_resolve
PASSED test_inv_1_detector_base_build_finds_control_links_broken
9 passed in 147.00s
```

- Детектирующая сила: да. На BASE обход находит 93 битые ссылки, это совпадает с отчётом кодера. На `course-1/l17/index.html` среди битых есть `l04.ipynb` и `l17-playbook/lifecycle-and-roles.md`. На REV битых 0 из 1441 внутренних href.
- Якоря: ни одного `#…` в ссылках сайта (счётчик 0). Это информация, не assert.

### INV-2: ссылки md-ячеек страниц-ноутбуков в форме R1
- Тесты (быстрые, по 29 страницам × 3 вида, все PASS, 87 passed):
  - `test_inv_2_no_ipynb_or_md_paths_in_md_cells[...]` (а): PASS на 29
  - `test_inv_2_relative_links_resolve_by_r1[...]` (б): PASS на 29
  - `test_inv_2_r1_count_equals_source_site_links[...]` (в): PASS на 29 после исключения ссылок на саму страницу
- Статус: PASS
- Выбранный вариант (в): счёт по исходному ноутбуку в ROOT (D3 на папки занятий/курсов и `playbook/`), без сборки BASE.
- Код тестов: `tests/test_B30.py`, раздел «INV-2», строки около 330–380.
- Лог (хвост; полный лог прогона INV-2 в `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/`):

```
87 passed, 15 deselected in 2.65s
```

- Факт о падении первого прогона (до исключения ссылок на саму страницу): `29 failed, 1645 passed, 2 skipped`, все 29 падений — `test_inv_2_r1_count_equals_source_site_links`, сообщение `на странице R1: 1, в источнике: 0`. Источник расхождения: ссылка `./` из шапки исходного ноутбука. Она не менялась задачей B30.

### INV-3: состав и побайтность BASE/REV; изменились только ссылки
- Тесты (slow, все PASS):
  - `test_inv_3_site_file_set_equal`: PASS
  - `test_inv_3_mkdocs_yml_and_other_files_bytes_equal`: PASS
  - `test_inv_3_md_pages_equal_or_only_blob_lines_differ`: PASS
  - `test_inv_3_notebook_pages_differ_only_in_link_targets`: PASS (метаданные, число и типы ячеек, code-ячейки побайтно, md после `](…)` → `]()`)
  - `test_inv_3_changed_pages_equal_expected_set`: PASS
- Статус: PASS
- Код тестов: `tests/test_B30.py`, раздел «INV-3».
- Лог:

```
UserWarning: INV-3: страниц с изменёнными md-ячейками: 29 из 29
PASSED test_inv_3_site_file_set_equal
PASSED test_inv_3_mkdocs_yml_and_other_files_bytes_equal
PASSED test_inv_3_md_pages_equal_or_only_blob_lines_differ
PASSED test_inv_3_notebook_pages_differ_only_in_link_targets
PASSED test_inv_3_changed_pages_equal_expected_set
```

- Множество изменённых страниц совпало с ожидаемым: 29 из 29. Во всех страницах в BASE есть относительные `.ipynb`/`.md`-ссылки, поэтому такой результат ожидаем.

### INV-4: файлы коммитов «B30:» входят в список «Входит»
- Тесты (быстрые): `test_inv_4_task_files_within_allowed_list`, `test_inv_4_no_course_paths_or_notebooks_in_task_files`. Статус: PASS (в финальном быстром прогоне).
- Файлы коммита `4adc402`: `.gitignore`, `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`, `docs/decisions/0015-…md`, `docs/decisions/0016-site-link-scheme.md`, `reports/coder-B30.md`, `site/build_site.py`, `specs/B30.md`. Все в списке, курсовых путей и ноутбуков нет.

### INV-5: `build_site.py` с кодом 0 и `lessons: 29`; регрессия B01, B14a -k inv_5, B17site not-slow
- Тесты (быстрые): `test_inv_5_build_site_exit_0_and_lessons_29`, `test_inv_5_regression_nested_runs_green`. Статус: PASS (в финальном быстром прогоне).

### INV-6: ADR 0016 и фраза в ADR 0015
- Тесты (быстрые): `test_inv_6_adr_0016_on_rev_describes_r1_r2_r3_and_choice`, `test_inv_6_adr_0015_on_rev_refers_to_b30_and_0016`. Статус: PASS (в финальном быстром прогоне).

## Правка П1: `tests/test_B17site.py` (ожидание строже, не ослаблено)
- Что сделано: добавлена `_resolve_url(site, page, target)` по R1 (база `page_url(страница)`). Два теста INV-2 переведены на неё. `_resolve` оставлена для страниц плейбука (INV-3).
- Доказательство на BASE (сборка в worktree, `B17SITE_BUILT=<BASE>/site_build`):

```
FAILED tests/test_B17site.py::test_inv_2_relative_playbook_links_resolve[1.17]
FAILED tests/test_B17site.py::test_inv_2_links_cover_referenced_playbook_pages[1.17]
2 failed, 22 deselected
E  AssertionError: не разрешаются по R1: ['l17-playbook/lifecycle-and-roles.md', 'l17-playbook/design-doc-template.md', 'l17-playbook/design-doc-template.md']
E  AssertionError: не покрыты ссылками: ['course-1/l17-playbook/design-doc-template.md', 'course-1/l17-playbook/lifecycle-and-roles.md']
```

- Доказательство на REV (сборка ROOT): `2 passed, 22 deselected`.
- Строгость: `_resolve_url` на REV для старой формы `l17-playbook/lifecycle-and-roles.md` со страницы `course-1/l17.ipynb` возвращает `None`. Для R1-формы `../l17-playbook/lifecycle-and-roles/` возвращает `course-1/l17-playbook/lifecycle-and-roles.md`.
- `tests/README.md`: добавлены строка про `test_B30.py` и запись «История правок: B30» с обоснованием и фразой «ожидание не ослаблено».

## Полный лог прогонов
- Медленный: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/slow_b30.log`. Команда: `pytest tests/test_B30.py -q -m slow -rA` (к заданной команде добавлено `-rA`, чтобы в логе были предупреждения-информация и список PASSED). Результат: `9 passed, 93 deselected, 4 warnings in 147.00s`, exit 0.
- Быстрый финальный: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/fast_all.log`. Команда: `pytest tests/ -q -m "not slow" -rs -p no:cacheprovider`. Результат: `1674 passed, 2 skipped, 28 deselected in 444.68s`, exit 0.

## Непокрытые инварианты
Нет. Все шесть проверяются машинно.

## Фактические замечания (не анализ причин)
1. Ссылка `[Исходник на GitHub](./)` в шапке ноутбуков ведёт на саму страницу на сайте. Исходник не менялся задачей B30, а сборщик `./` не трогает. Это наблюдение на 29 страницах, вне спеки B30. Передаю форману как кандидата в бэклог.
2. В системе работали процессы, не мои: цикл, ждущий `pytest tests/test_B14a.py -v -m slow`, и скрипт, правящий `test_B02.py`, `test_B07a.py`, `test_B08.py`. В ROOT правок от них в `git status` не видно: только `tests/README.md`, `tests/test_B17site.py` и untracked `tests/test_B30.py`. `site_build` общий, поэтому прогоны шли строго по очереди.
3. Пропуски `test_B01.py` (2 шт.) существовали до B30.

Файлы: `/root/Hypothesis-Testing-Course/tests/test_B30.py` (новый), `/root/Hypothesis-Testing-Course/tests/test_B17site.py` (правка П1), `/root/Hypothesis-Testing-Course/tests/README.md` (строка и история правок).