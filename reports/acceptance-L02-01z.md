# Acceptance L02-01z — финальная приёмка L02-01 (STYLE-01 → лекция 02)

**Дата:** 2027-01-02 · **Решение оркестратора GLM 5.4: ПРИНЯТО (PASS).**
**Спека:** `specs/L02-01z.md` v1.1 (база `BASE_Z=59c71abd`) · **Стандарт:** `specs/STYLE-01.md`
v1.0 · **Родитель:** `specs/L02-01.md` v1.0 · **Ветка/worktree приёмки:**
`l02-01-final` (`.course-tools/work/l02-01-final`) от main `2190b010`.

## 1. Итог

**L02-01 — done (PASS, 2027-01-02).** L02-01a…h — accepted/done (PASS); L02-01z — done (PASS).
**`STYLE-01.md` v1.0 применён к лекции 02** (стандарт остаётся v1.0/done).
Лекция 02: **128 cells** (23 code, 2 интерактива [42]/[48]), **30 slides**, **14 walkthrough-боксов**
(`cell-19, cell-23, cell-40, cell-44, cell-49, cell-59, cell-67, cell-77, cell-85, cell-88, cell-93,
cell-99, cell-103, cell-114`), **21** `details.code-block`, **35** `.katex-display`, **overflow только
`cell-32`** (955/874), **5 таблиц**, frames/ranges=0; 6 ATX-якорей и protected
[17]/[31]/[32]/[18]/[22] сохранены; код/выводы/PNG/GIF/интерактивы не менялись; p106 l02 changed 73,
numcheck 12 ключей, l0201 128/128.

## 2. Коммиты и интеграция

| Репозиторий / ветка | Коммиты | Примечание |
|---|---|---|
| HTC `l02-01` (слои a–h) | a `3621961c`/`9c7b7b1e`; b `e8195400`/`5189cfc2`; c `efc71886`/`b12e5fb7`; d `fc943932`/`5c9ef505`; e `b5b2f009`/`fe6d4a1d`; f `72ca9d80`/`7f2f034f`; g `6e56d81e`/`1fb285da`; h `4fa4c428`/`59c71abd` | все слои приняты ранее |
| HTC `l02-01-integration` | merge `1d6efbc8`, docs `ee816fb0`, закрытие `ab9a6e92` | от main `a67de6f4`, без конфликтов/force/rebase |
| HTC main | `2190b010` (PLAN-REG-2b/3; `ab9a6e92` — его предок) → `b20c990a` (cherry-pick `d5920860`: только `reports/tester-L02-01z.md`) → docs; затем main ушёл на **`f0df5299`** и **`73b80a68`** (PF-00 → v1.1: `specs/PF-00.md`, `specs/PF-PLAN.md`; потомки `2190b010`) → три коммита z rebase-нуты на `73b80a68`: **`205a6e07`** (отчёт тестера), **`7a288882`** (адаптация границ L02-тестов к не-L02 изменениям PLAN-REG), docs-коммит `L02-01z:` (этот) | `git diff ab9a6e92..2190b010` не затрагивает лекцию 02, L02-реестры и `tests/test_L02_*`; чужие PF-файлы сохранены, без force/push |
| Teacher Version main | `6b89ded5a6adffe0e5f6babe41bf6c8b2e407b06` (`l02-01-sync` от `ee530a6`, ff-only) | только `lectures/02…/lecture.ipynb` |
| Студенческий AITH-2027 main | `e8468e098a54e5f368f62c2d5d9824ac77743acea02e1debf664c9cc8456dd63` (`l02-01-sync` от `e5b40db`, ff-only) | только тот же файл |

**sha256 `lecture.ipynb` во всех трёх репозиториях:**
`076E8771C8FCA518BD659E4F9D1D95E69FFB60051C249D2F60D6C9C76932F08D`.
Teacher/student diff от родителя — ровно один файл; `git status --porcelain` пуст. **Push не
выполнялся ни в одном репозитории.** HTC main: отслеживаемое дерево чистое; чужой untracked
`specs/PF-00.md` и `specs/PF-PLAN.md` закоммичены другими агентами в `f0df5299` и `73b80a68`; не трогались (не наши), наши коммиты rebase-нуты на `73b80a68` без конфликтов.

## 3. Проверки и доказательства

| Критерий / проверка | Результат | Доказательство |
|---|---|---|
| L02-тесты `test_L02_01a…h.py` | **41 passed** (25.98 с) | повтор оркестратора на `7a288882`; отчёт тестера z — 41 passed на `ab9a6e92` |
| L02 + `P1_04/05/07_lecture` | **52 passed** (26.35 с) | повтор оркестратора; тестер z — 52 passed |
| P1-стражи (6 файлов) | **36 passed** (45.12 с) | повтор оркестратора; тестер z — 36 passed |
| Границы L02-тестов на актуальном main | 8 boundary-тестов сначала падали из-за чужих PLAN-REG изменений (`env/schema_convert.py`, `practice-kit/kit/export.py`, bank-документы) — не дефект L02; точечно разрешены ровно эти не-L02 пути (`7a288882`), после чего 41/41 | diff `7a288882`; TARGETS/protected/якоря/числа/таблицы не ослаблены |
| `site/build_site.py` | rc 0, **24 занятия / 503 слайда** | повтор оркестратора и тестер z |
| `env/build.py --check` | rc 0, **24/24 ok** | повтор оркестратора и тестер z |
| Lectoria HTTP `/data/l02.json` | 200, **2 019 486 байт**, sha256 **`9B19E4EA88C62FAA73C4DB0BE2B9DC3CB1F0908ACB1815F62EB8745E5D14D96A`** = локальному `site_build/env/data/l02.json` (final) и корневому `site_build`; JSON 128 cells/30 slides, frames нет | `curl.exe` + `Get-FileHash` оркестратора; тестер z — тот же sha/размер |
| Headless live `read.html#l02` (CDP/Edge 1258×802) | 125 `.cell` (норма; JSON 128), **14 боксов** в порядке `19,23,40,44,49,59,67,77,85,88,93,99,103,114` (label+1 `<p>`), **21 code-block**, **35 katex**, overflow ровно **`cell-32`**, **5 таблиц**, **2 интерактива**, frames=0, ranges=0, kernel=0, новые тексты видны/старые удалены; `LECTORIA_CHECK: OK` | отчёт тестера z §3; независимый `test_l02_01h_04_build_and_headless` в 41 passed на final подтверждает те же боксы/счётчики на сборке |
| Реестры | `l0201_registry` 128/128; p106 changed 73, counts 173/45/128, totals 1753/503; `numcheck_before["02"]` = 12 ключей (удалено 9 из 21 фактическим пересчётом), 21.4%/4.3 подтверждены stdout [112] | тестер z §1; тесты L02 зелёные |
| Три репозитория, sha | HTC = Teacher = student = `076E8771…F08D`; Teacher `6b89ded5…`, student `e8468e09…`; только `lecture.ipynb`; main clean; push не было | §2; `Get-FileHash`; `git diff --name-only HEAD~1 HEAD`; отчёт `reports/sync-L02-01z.md` |
| Документы | `PROGRESS`, `IMPROVEMENT-BACKLOG`, `specs/L02-01*.md`, отчёты a–h/z, tester/coder/sync/orchestrator/acceptance z — на месте; статусы done/PASS; STYLE-01 отмечен применённым | этот коммит; §6 `orchestrator-L02-01z.md` |

## 4. Baseline vs new

Все падения на интегрированном HEAD воспроизведены тестером z на main `a67de6f4` до merge;
**новых падений, вызванных L02-01, нет.** Унаследованный baseline-долг main:
- **AI-core:** 16 passed, 1 failed с `core.longpaths` (`test_inv_1_core_bytes_equal_base`: 03/06/07
  source вне чисел относительно старого PIN); без `core.longpaths` — 12 passed, 5 failed, из них 4 —
  ошибки длины пути git show (среда), не смысловые регрессии.
- **P1_06 fast:** 13 passed, 3 failed (`practices_untouched`, `cells_registry` 03, `reading_model` l03).
- **L01 fast:** 44 passed, 15 failed (L01_03×8, L01_04, L01_06×2, L01_07×2, L01_08, L01_09).
- **ENV58/ENV06/ENV57c:** 25 passed, 3 failed (ENV58 `execution_count` у `l02-peeking-pvalue`, ENV06
  `test_ENV22_solution_head`, ENV57c `render.js`/`dupNote`).
- **V1:** 25 passed, 2 failed (alt/rasters, detectors).
- **V2/V3/V5/B22:** 118 passed, 4 failed (V3 исторический B03, V5 B07c, B22 named/mutants — B07c/README17).
- **ENV01E:** F7 чужой workflow. Всё это — не регрессия L02-01; в L02-01z не чинилось и не ослаблялось.

## 5. Lectoria (R5) и синхронизация (R4–R6)

- Lectoria пересобрана из main HTC; локальный сервер `127.0.0.1:8000` (существующий процесс PID 4796)
  отдаёт `/data/l02.json` побайтово равным локальной сборке (`2 019 486` байт, sha `9B19E4EA…4D96A`);
  headless live `read.html#l02` подтвердил все 14 боксов/счётчики → **`LECTORIA_CHECK: OK`**.
- R4–R6 выполнены локально: Teacher/student содержат тот же `lecture.ipynb` (sha `076E8771…F08D`),
  изменён только он, main ff-only и чист; Teacher-only/student-лишнее не переносилось.
- Ограничения: внешние инстансы Lectoria и push/деплой не проверялись; slow L02/fresh-ноутбука не
  запускались (slow L02-тестов нет, outputs не переписывались); slow L01/P1 не запускались.

## 6. Решение и статусы

**L02-01 — DONE (PASS, 2027-01-02); L02-01a…h — accepted/done; L02-01z — done; STYLE-01 —
применён в L02-01 (a–h,z), 2027-01-02.** Финальные отчёты:
`reports/orchestrator-L02-01z.md`, `reports/acceptance-L02-01z.md` (этот),
`reports/coder-L02-01z.md`, `reports/tester-L02-01z.md`, `reports/sync-L02-01z.md`.
Нерешённые хвосты: только унаследованный baseline-долг main и ограничения объёма проверки,
перечисленные в §4–§5; блокеров закрытия L02-01 нет.
