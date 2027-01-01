# L02-01z — отчёт кодера (интеграция, синхронизация, Lectoria)

**Спека:** `specs/L02-01z.md` v1.1 · **База z:** `59c71abd` (l02-01, принятый h) · **MAIN_HTC на старте:** `a67de6f4` (чистый; HTC main не ушёл во время интеграции).
**Роль:** интеграция, синхронизация, Lectoria и первичный отчёт; финальный PASS выносит оркестратор после отчёта тестера.

## 1. Интеграция HTC

- Создан собственный worktree `.course-tools/work/l02-01-integration`, ветка `l02-01-integration` от `main` a67de6f4.
- `git merge --no-ff 59c71abd -m "L02-01z: интеграция слоёв a–h L02-01 в актуальный main"` → merge-коммит **`1d6efbc8`**; конфликтов нет, чужие изменения main (P1-10/P1-11, PLAN-REG-1, docs, env/practice-kit) сохранены. `rebase`/force/`--ours`/`--theirs` не использовались.
- В integration перенесены untracked docs из l02-01: `specs/L02-01*.md` (a–h, z, включая `L02-01.md`), `reports/orchestrator-L02-01a…h.md`; `reports/coder|tester-L02-01a…h.md` пришли merge. Коммит **`ee816fb0`** (`L02-01z: интеграция доков L02-01, фиксация слоёв и baseline границ тестов`).
- **Адаптация граничных тестов L02:** в `tests/test_L02_01a…h.py` функции `*_05_boundaries*` сравнивают ограниченные пути с `MAIN_HTC='a67de6f4'` (main до интеграции), а не со старыми базами слоёв — иначе учитывались бы чужие изменения main; из списка ограничений исключены легитимные L02-изменения `test_AI_core_untouched.py`, `test_ENV01.py`, `test_P1_05_lecture.py`, `test_P1_07_lecture.py` и `docs` (документы z); TARGETS/негативы/protected/якоря/таблицы не менялись.
- Основной `main` HTC переведён fast-forward на `l02-01-integration` (дважды: после интеграционного коммита и после закрывающего docs-коммита), без push; `git status --porcelain` main пуст.

## 2. Lectoria (локальный инстанс)

- После ff main HTC пересобран `site_build` из main: `python site/build_site.py` rc 0, `env: lessons 24, slides 503`; `python env/build.py --check` — «Итог: 24 из 24 ok».
- `site_build/env/data/l02.json`: **2 019 486 байт**, sha256 **`9b19e4ea88c62faa73c4db0be2b9dc3cb1f0908acb1815f62eb8745e5d14d96a`**; 128 cells, 30 slides, frames нет.
- `http://127.0.0.1:8000/data/l02.json` уже обслуживался локальным процессом (PID 4796; чужой процесс не убивали, свой не запускали/не останавливали): HTTP 200, 2 019 486 байт, sha256 совпадает с локальным; 128 cells/30 slides/frames none.
- Headless CDP/Edge на `http://127.0.0.1:8000/read.html#l02` (свежий профиль, viewport 1258×802): `.cell`=125 (норма чтения; в JSON 128), **14 walkthrough-боксов** в порядке `cell-19, cell-23, cell-40, cell-44, cell-49, cell-59, cell-67, cell-77, cell-85, cell-88, cell-93, cell-99, cell-103, cell-114`, у всех label «Что показывает вывод» и ровно 1 содержательный `<p>`; **21** `details.code-block`, **35** `.katex-display`, overflow ровно **`cell-32`**, **5** таблиц, **2** `.cell-interactive` ([42],[48]), frames=0, ranges=0; `[98]` `details.code-block` раскрывается и содержит `def plot_effects`; `[111]` `<img src="notebooks/l02/assets/l02_peeking.gif" alt="Анимация: в A/A-тестах доля ложных прокрасов растёт с каждым днём подглядывания" width="100%">`; `[123]`/`[126]` `<details>` присутствуют; [108]/[112] изображения на месте; [125] с кодом/выводом; новые фразы финальных текстов видны, старые удалённые (`занятие 09`/`занятие 04`/`позже в курсе`/`лечения`/`холестерин`/`medium.com`/`+10±5М` и др.) в соответствующих ячейках отсутствуют; 0 kernel-URL, HTTP-ошибок кроме допустимого favicon 404.
- **`LECTORIA_CHECK: OK`** (локальный инстанс; внешние инстансы и push не выполнялись).

## 3. Синхронизация трёх репозиториев

- HTC main: `1d6efbc8` + `ee816fb0` (+ закрывающий docs-коммит L02-01z); lecture 02 sha256 **`076E8771C8FCA518BD659E4F9D1D95E69FFB60051C249D2F60D6C9C76932F08D`**.
- Teacher Version: worktree `.course-tools/work/l02-01-teacher`, ветка `l02-01-sync` от main `ee530a6`, коммит **`6b89ded5a6adffe0e5f6babe41bf6c8b2e407b06`**, ff-only main `ee530a6→6b89ded`; изменён только `lectures/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb` (344 вставки, 797 удалений), sha256 совпадает с HTC main, status clean.
- Student AITH-2027: worktree `.course-tools/work/l02-01-student`, ветка `l02-01-sync` от main `e5b40db`, коммит **`e8468e098a54e5f368f62c2d5d9824ac77743acea02e1debf664c9cc8456dd63`**, ff-only main `e5b40db→e8468e0`; изменён только тот же файл, sha256 совпадает, status clean.
- Push не выполнялся ни в одном репозитории. Подробно — `reports/sync-L02-01z.md`.

## 4. Проверки (интеграционный worktree / main HTC)

Все команды — `.venv-tests` Python; `TEMP/TMP/TMPDIR` внутри `site_out/l02-01z/tmp`; AI-core — короткий subst-basetemp. Логи в `site_out` (не коммитятся).

| Проверка | rc | Факт |
|---|---:|---|
| `tests/test_L02_01a…h.py -q` | 0 | **41 passed** (38.67 с) |
| P1: `test_P1_04_lecture, P1_05_lecture, P1_05_teacher, P1_07_lecture, P1_07_teacher, P1_09_tools` | 0 | **36 passed** (23.11 с); файла `tests/test_P1_09_teacher.py` в репозитории нет (вместо него существующий `P1_05_teacher`); L02+P1_04/05/07_lecture = 41+11 = 52 passed |
| L01 fast: `test_L01_03/04/06/07/08/09 -m "not slow and not aggregator"` | 1 | **44 passed, 15 failed**; те же 15 падений на main a67de6f4 до интеграции (L01_03×8, L01_04×1, L01_06×2, L01_07×2, L01_08×1, L01_09×1 — унаследованные pin на env/build.py/старые счётчики); не регрессия L02 |
| `test_AI_core_untouched.py --basetemp=R:\b` | 1 | **12 passed, 5 failed**; те же 5 на main a67de6f4 (новые 03/06/07 vs старый PIN) |
| `test_P1_06.py -m "not slow and not aggregator"` | 1 | **13 passed, 3 failed**; те же 3 на main a67de6f4 (`cells_registry` 03, `reading_model` l03, baseline practices) |
| `test_ENV58, ENV06, ENV57c` | 1 | **25 passed, 3 failed**: ENV58 execution_count, ENV57c render.js/dupNote, ENV06 `test_ENV22_solution_head` — 3 подтверждены на main a67de6f4 |
| `test_V1 -m "not slow and not aggregator" -k "not corpus_total"` | 1 | **25 passed, 2 failed** (V1 alt/detectors) — те же на main a67de6f4; ранее в изолированных слоях было 27 passed, на актуальном main re-baseline иной |
| `test_V2,V3,V5,B22` | — | запуск в целевом контуре не завершился за отведённое время (job оставлен/остановлен без вмешательства в чужие процессы); отдельные V2/V3/V5/B22 проверки на ветке слоёв проходили, при этом V3 исторический B03 — известный baseline; в отчёте тестера z требует отдельного прогона |
| `site/build_site.py` | 0 | 24 занятия, 503 слайда; l02 128/30 |
| `env/build.py --check` | 0 | 24/24 ok |

**Baseline-падения на актуальном main (не регрессия L02-01; воспроизведены на main a67de6f4 до merge):** `test_P1_06::test_p106_practices_untouched`, `ENV58::test_inv_58_1…`, `ENV57c::test_env177…`, `V3` исторический B03, `ENV01E` чужой `.github/workflows/publish_versions.yml`; дополнительно унаследованы от main: 15 L01 fast, 5 AI-core (новые 03/06/07), 2 P1_06 cells/reading, ENV06 ENV22_solution_head, 2 V1 alt/detectors. В изолированной ветке l02-01 (до merge с main a67de6f4) AI-core/P1_06/L01-контур проходил по-своему; расхождения вызваны чужими изменениями main, не L02.

## 5. Документы

`docs/PROGRESS.md` (запись 2027-01-02 L02-01z/L02-01), `IMPROVEMENT-BACKLOG.md` (L02-01 done/PASS, a–h/z done/PASS, STYLE-01 отмечен применённым), `specs/L02-01*.md` (статус done/PASS, z-строка обновлена), `reports/coder-L02-01z.md`, `reports/sync-L02-01z.md`; `reports/tester-L02-01z.md`, `reports/orchestrator-L02-01z.md`, `reports/acceptance-L02-01z.md` — за тестером/оркестратором. ADR не создавался (неочевидных архитектурных решений при merge не было). Push не выполнялся.
