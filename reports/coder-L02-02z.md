# L02-02z — отчёт кодера (интеграция, синхронизация, Lectoria)

**Спека:** `specs/L02-02z.md` v1.4 · **База z:** `12bca280` (принятый f) · **MAIN_PRE HTC:** `1ffc8872` (грязный только чужим `specs/P3-01.md`, не тронут).
**Роль:** интеграция, синхронизация, Lectoria и первичный отчёт; финальную приёмку/acceptance подписывает оркестратор.

## Интеграция HTC

- Создан worktree `.course-tools/work/l02-02-integration`, ветка `l02-02-integration` от `1ffc8872`.
- `git merge --no-ff 12bca280 -m "L02-02z: интеграция слоёв a–f L02-02 в актуальный main"` — merge-коммит **`494655f7`** (фактический SHA в git log ветки; конфликтов не было, чужие изменения main сохранены; rebase/force/`--ours/--theirs` не применялись).
- Перенесены untracked `specs/L02-02*.md` (план, a–f, z) и `reports/orchestrator-L02-02a…f.md`; coder/tester-отчёты a–f пришли merge.
- **README 02** изменён ровно блок `## Две пары` → `## Содержание` (единый список без «Функция…»); остальные разделы/часы не тронуты; фактические **7496 байт**, sha256 **`25d43077408902251a8f90792779aba20a95f49f9e8b4705d69888e269a56201`**.
- Коммит docs/README на integration: **`ec3627bf`** (`L02-02z: README 02 без двух пар, документы L02-02 и baseline границ`); main HTC fast-forward `1ffc8872 → ec3627bf` (ff-only, без push). Чужой незакоммиченный `specs/P3-01.md` сохранён.
- Граничные тесты `tests/test_L02_02f.py::check_05` в integration учитывают чужие изменения main относительно BASE_F (`1ffc8872`) и изменённый README 02; остальные L02-проверки не ослаблены.

## Фактические числа финального HTC main

- Лекция 02: **119 cells, 28 slides, 18 code, 101 markdown, 1 interact ([42] c34), 12 боксов** (`cell-19,23,40,43,57,65,74,82,85,90,94,105`; cell-40 label+UL3 без `<p>`-тела, cell-43/94 label+1p, 10 остальных label+1p), **18 `details.code-block`**, 34 katex, 5 таблиц, TOC 25, **8 toc:false**, DOM `.cell` **119**, overflow ровно **`cell-32` 955/874 и `cell-47` 994/906**, frames/ranges=0.
- `l02.json`: **1 999 254 байта**, sha256 **`2fceb5ecd378798c8cc1e61db4a040ade59b8c80b797b842329c3b2ed94bc5e4`**, 119/28, 8 toc:false, frames нет.
- `lecture.ipynb`: **1 992 437 байт**, sha256 **`b27c81e877820182c2c0ece89b579e926113d87cf9be8eacd0673c0c10f38158`**.
- `README.md`: 7496 байт, sha256 `25d43077408902251a8f90792779aba20a95f49f9e8b4705d69888e269a56201`.
- p106: changed **50**, after 119, only_removed **55**, totals **1744/501**, l02 119/28, ported **31** (24 color + 7 archetype); numcheck **13**; l0201 119.
- Build main: rc 0, `env: lessons 24, slides 501`; env-check 24/24.

## Lectoria (локальный инстанс)

- Сервер `127.0.0.1:8000` (PID 4796, уже работавший локальный процесс; не убивали, свой не запускали) отдаёт свежую сборку main: HTTP `GET /data/l02.json` — 200, **1 999 254 байта**, sha256 **`2fceb5ec…c5e4`** = локальному `site_build/env/data/l02.json`.
- Headless/CDP `read.html#l02` (1258×802): DOM `.cell` **119**; **12 боксов** в порядке `cell-19,23,40,43,57,65,74,82,85,90,94,105` (cell-40 label+`<ul>` 3 `<li>` без содержательного `<p>`-тела; cell-43 и cell-94 label+1 `<p>`; 10 остальных label+1 `<p>`); **18** code-block; **34** katex; overflow ровно `cell-32` 955/874 и `cell-47` 994/906; 5 таблиц; `.cell-interactive`=1 (cell-42 c34, widget-view на месте); frames/ranges=0; **TOC 25** (#toc): после «Типы метрик» сразу «Матрица ошибок…», 8 скрытых пунктов отсутствуют; в теле/DOM нет b14-блока/идентификаторов b14, калькулятора/115 520/57 760/sample_size_calculator, «Конец первой пары», Futility/бесперспективности, старых MDE-выводов 0.16679780437430508 / `MDE ≈ 0.167`; new43 «Чем больше эффект…» виден; [45] MDE-текст (без старого verdict), [46] PNG-only, [47] old PPG, [48] H3b, [49] ZM2, [91–94] (проверка корректности/код/бокс) присутствуют; refs-якоря/цели [17]/[32] целы; 0 kernel-URL, HTTP-ошибок кроме favicon нет. **`LECTORIA_CHECK: OK`**.

## Синхронизация (R4–R6)

- Teacher Version: `.course-tools/work/l02-02-teacher`, ветка `l02-02-sync` от main `6b89ded5`, коммит **`1a91228673ac0612b6c5d98d5d1c9091979da9c1`**, ff-only main `6b89ded5→1a912286`, clean; изменены только `lecture.ipynb` + `README.md`.
- Студенческий AITH-2027: `.course-tools/work/l02-02-student`, ветка `l02-02-sync` от main `e8468e09`, коммит **`74fe516ecd26b07f6ef36b2ce49d8a52cd15f0e3da016c015103b2ffd46e0f78`**, ff-only main `e8468e09→74fe516e`, clean; изменены только те же два файла.
- В обоих репозиториях: `lecture.ipynb` sha **`b27c81e8…158`** (1 992 437 байт) = HTC main; `README.md` sha **`25d43077…56201`** (7496 байт) = HTC main; diff — ровно 2 M-файла; teacher-only/студенческие материалы не переносились/не менялись; старые worktree `l02-01-teacher/student` и ветки `l02-01-sync` не тронуты. Push не выполнялся ни в одном репозитории.
- Подробная таблица, R4–R6 — `reports/sync-L02-02z.md`.

## Проверки (интеграция/main)

- `pytest tests/test_L02_02f.py … 02a.py + L02_01a…h.py -q` — **71 passed** (лог `site_out/l02-02z/pytest_l02_*.log`; граничные 14 passed после адаптации к main).
- `pytest test_P1_04_lecture.py test_P1_05_lecture.py test_P1_07_lecture.py -q` — **11 passed**; вместе **82**.
- `pytest test_P1_06.py -q -m "not slow and not aggregator"` — **12 passed, 4 failed** (baseline main: cells_registry 03, reading_model, p106_p105_refs, practices_untouched).
- `pytest test_AI_core_untouched.py -q --basetemp=…` (`core.longpaths`) — **16 passed, 1 failed** (baseline `test_inv_1_core_bytes_equal_base`).
- `pytest test_ENV06.py test_ENV40.py -q` — **23 passed, 1 failed** (только baseline `ENV06::test_ENV22_solution_head`); `test_ENV16_groups_consistent` зелёный (53/117).
- `pytest test_Q17.py::test_q17_cells_on_head_equal_q17_rev -q` — 1 passed. Остальные группы (L01/ENV58/ENV57c/V1/V2/V3/V5/B22/P1-стражи) — те же baseline, что на MAIN_PRE; новых падений нет.

## Ограничения

- Основной main HTC имеет чужой незакоммиченный `specs/P3-01.md` (не наш, не коммитился, не менялся); поэтому `git status --porcelain` main содержит только его. Остальные отслеживаемые файлы чистые.
- Lectoria — локальный инстанс 127.0.0.1:8000; внешние инстансы/продакшн не проверялись и не менялись. Push не выполнялся. Статусы done/PASS в бэклоге/acceptance — за оркестратором.

## Доработка v1.5 (test-only §5.1; production не менялся)

- Integration обновлён merge `main` `b3874b4faa478182e86e253a1dfcf94fbe679418` (фактический MAIN_PRE; в него уже вошли `cd6c6025`/PF-3-2 и предыдущие PF/P3) в ветку `l02-02-integration`: merge-коммит **`8f5badea`**; `git merge-base --is-ancestor main HEAD` = 0; `git diff --name-status main...HEAD` до правок — только `A reports/tester-L02-02z.md` и `M tests/test_L02_02f.py` (production не отличается).
- A) AI-core: добавлен `README02_TARGET_SHA256` и точный allowlist только для key02 README02 (7496 байт, sha `25d43077…56201`) в `core_files_errors`; добавлен негатив `readme` (+байт → «файл изменён»); остальные негативы/P107 не тронуты. **AI-core: 16 passed, 1 failed** (baseline `test_inv_1_core_bytes_equal_base`), лог `site_out/L02-02z/pytest_ai_final4.log`.
- B) L01 test-only константы: `test_L01_06.py` `slides 503→501`, slow 1282/343→1273/353; `test_L01_08.py` 1282/343→1273/353 и source literals; `test_L01_09.py` 1282/343→1273/353, total_visible 1753→1744, total_slides 503→501 и literals; slow `test_L01_04.py` 1282/343→1273/353 + literals; `test_L01_07.py` 1282/343→1273/353. Локальные L01-константы не менялись. **L01 fast: 44 passed, 15 failed, 5 deselected** (116.50 с), те же 15 baseline-имён; новые три падения устранены.
- C) P1_06: `test_p106_reading_model_identical` docstring/тоталы 382/503→380/501, `test_p106_builds` `slides 503→501`; baseline не лечился. **P1_06 fast: 12 passed, 4 failed, 18 deselected** (9.08 с), те же имена (cells_registry 03, reading_model, p106_p105_refs, practices_untouched).
- D) `test_L02_02f.py::check_05`: MAIN_PRE заменён на фактический **`b3874b4f…`**; в allowed добавлены только `tests/test_L01_04.py`, `test_L01_06.py`, `test_L01_07.py`, `test_L01_08.py`, `test_L01_09.py` (AI-core/P1_06 и отчёты z уже были).
- Повторные проверки на обновлённом HEAD: **L02 71 passed** (47.80 с); **P1_04/05/07_lecture 11 passed** (0.44 с; вместе 82); **P1-стражи 35 passed, 1 failed** (`P1_07_teacher::test_i2_refs_table…` baseline, 17.36 с); **ENV06+ENV40 23 passed, 1 failed** (`ENV06::test_ENV22_solution_head` baseline; 44.28 с), ENV16 53/117 зелёный; build rc0 `env: lessons 24, slides 501`; env-check 24/24; Q17 target ранее 1 passed; Lectoria — локальный инстанс, production/l02.json не менялись после проверки: sha `2fceb5ec…c5e4`, `LECTORIA_CHECK: OK`.
- Production (ноутбук, env, practice-kit, реестры, README, lecture) не изменялся; коммит `L02-02z:` только test-only правки и отчёты. main HTC не ff-ился; main остаётся `b3874b4f`, integration HEAD см. git log.
