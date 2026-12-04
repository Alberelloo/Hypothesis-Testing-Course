# Отчёт кодера: Q10

## Что изменено
- `site/build_site.py`: каталог сборки из `SITE_BUILD_DIR` (без переменной — прежний `site_build/`, дерево побайтно как на BASE); предохранитель `check_out_dir()` (код 2: корень репозитория, его предок, файл, чужой непустой каталог без `mkdocs.yml`/`docs/`); фраза в докстринге.
- `tests/exec_helpers.py` (новый): `SiteBuild`, `build_site(root, dest, timeout)`, `NOTEBOOK_BACKEND`, `NotebookTimeout`, `execute_notebook`.
- `tests/conftest.py`: сессионная фикстура `built_site`.
- 38 файлов `tests/test_*.py`: сборки сайта (ROOT — через `built_site`, worktree — `build_site(wt)`) и все 17 файлов с `NotebookClient`, включая код дочерних процессов `test_B07a`, `test_B10b`, `test_Q08`. Проверки перенесены дословно, меняется только корень пути (`B14a`/`B14b`: константы путей стали относительными к `built_site.out`; `test_B13design`: текст сообщения «каталог site_build не создан» — иначе литерал под regex INV-3).
- `tests/README.md`: раздел «Сборка сайта и исполнение в тестах».
- `docs/decisions/0027-q10-test-isolation.md`, `docs/PROGRESS.md`, `IMPROVEMENT-BACKLOG.md` (статус).
- `specs/Q10.md` не включён в коммит (по указанию формана).

## Отклонения от спеки (приняты форманом, кроме п. 3)
1. `client.timeout = ceil(min(cell_timeout, осталось))` вместо `int`: с `int` сценарий 6б падает на ячейке 0.
2. `total_timeout` отсчитывается после старта ядра; `kernel_info`/`language_info` не воспроизводятся.
3. `NOTEBOOK_BACKEND["16"] = "Agg"` по решению формана (спека: `None`). **Новые данные:** на ноутбуке с сохранёнными выводами (как в тестах) картина обратная: `Agg` — `test_B10d` 617 с (одно зависание на `cell_timeout=600`), `None` — 16 с. Подробности и таблицы — ADR 0027, «Дополнение к диагнозу». Рекомендую вернуть `None`.

## Диагноз C
Таблица — в ADR 0027. Причина зависаний — ячейки `ipywidgets.interact`: `execute_cell` возвращается через ровно `cell_timeout` без исключения. Детект не реализован; в PROGRESS — «ожидает решения».

## Проверки
- `python site/build_site.py` без переменной — код 0, дерево совпадает с BASE; с `SITE_BUILD_DIR` пишет только туда; 3 параллельные сборки — коды 0, по 22 `course-1/*.ipynb`, «lessons: 29»; предохранитель — код 2 в трёх случаях.
- Не-slow по каждому из 38 изменённых файлов по одному: все зелёные; исключены только вложенные полные наборы (`B12bank inv_6_`, `B16 inv_7`, `Q07 inv_4_regression`, `Q13 inv_7_suite`, `B17b regression_suites`, `B06a suites_green`, `B30 regression_nested`).
- Slow, по одному: B10d (617 с), B11 (17 с), B10c (88 с), Q06 (3 теста, 42 с), Q02 (183 с), B05 (587 с), B14b (572 с), B14a (21 мин) — passed. B04, B06a, B07a(3b), B10b, Q08, B15b, B16(executes), B22 — на этапе 1.
- `test_B06c::test_inv_1_head_executes…` (slow) падает: дрейф ГСЧ (0.050 → 0.049). Падает и на HEAD до Q10 (проверено в worktree), к задаче не относится; записано в PROGRESS.
- Не запускались по указанию: `B16 inv_7` и прочие с вложенным полным набором. `tests/test_Q10.py` — зона тестера.

## Не покрыто / риски
- Слот «строка 243 PROGRESS» в спеке — в файле это запись Q07 (ревью) о гонке; помечена закрытой.
- Бэкенд 16 — открытый вопрос (см. выше).

## Бэкенд 16 → None (отдельный коммит, ревизия 2 спеки)
По решению формана `NOTEBOOK_BACKEND["16"] = None` (данные в условиях тестов: `None` — 16 с, `Agg` — зависание). П. 3 раздела «Отклонения» выше снят. Обновлены `tests/exec_helpers.py`, ADR 0027, `tests/README.md`.
