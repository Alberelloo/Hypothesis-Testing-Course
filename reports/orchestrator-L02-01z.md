# L02-01z — решение оркестратора GLM 5.4: финальная приёмка L02-01

**Дата:** 2027-01-02 · **Спека:** `specs/L02-01z.md` v1.1 (база `BASE_Z=59c71abd`) · **Стандарт:**
`specs/STYLE-01.md` v1.0 · **Родитель:** `specs/L02-01.md`.
**Проверяемые артефакты:** `reports/coder-L02-01z.md`, `reports/tester-L02-01z.md`,
`reports/sync-L02-01z.md`; коммиты интеграции `1d6efbc8` (merge a–h), `ee816fb0` (docs), `ab9a6e92`
(закрытие), тест-отчёт тестера `d5920860` (сначала cherry-pick на `2190b010` → `b20c990a`; после движения main и rebase → `205a6e07`),
адаптация границ `7a288882`, docs-коммит `L02-01z:` (этот).

## 0. Вердикт

**ПРИНЯТО (PASS). L02-01 завершена: L02-01a…h — accepted/done (PASS), L02-01z — done (PASS,
2027-01-02). `STYLE-01.md` v1.0 применён к лекции 02.** Замечаний, блокирующих закрытие, нет.
Ограничения (не блокеры): проверка Lectoria — только локальный инстанс `127.0.0.1:8000`; внешние
инстансы/деплой и push не выполнялись; slow L02/fresh-ноутбука не запускались, поскольку в целевом
наборе L02 slow-тестов нет, а z не переписывает outputs; baseline-долг main (см. §5) остаётся
чужим/унаследованным и в L02-01 не чинился.

## 1. Движение main и перенос только тест-отчёта

- На старте z `MAIN_HTC=a67de6f4` (PLAN-REG-1). Интеграция L02-01z: merge `1d6efbc8` (слои a–h),
  docs `ee816fb0`, закрывающий `ab9a6e92`; main HTC был переведён ff-only на `ab9a6e92` без push.
- К финальной приёмке main HTC ушёл вперёд: **`2190b010`** (`PLAN-REG-2b/3`; перед ним `33e5f2aa`,
  `a529c81e`, `90af3433`, `645b8822`). Проверено: **`ab9a6e92` — предок `2190b010`**
  (`git merge-base --is-ancestor ab9a6e92 main` → exit 0).
- `git diff --name-status ab9a6e92..2190b010 -- <лекция 02> tests/l0201_registry.json
  tests/p106_registry.json 'tests/test_L02_*' reports/tester-L02-01z.md` — **пусто**: ноутбук лекции 02,
  L02-реестры и все L02-тесты после интеграции не менялись. Чужие изменения PLAN-REG в дельте — bank,
  docs/HANDOFF/PROGRESS/ADR/бэклог, `env/schema_convert.py`, `practice-kit/kit/export.py`,
  `tests/test_AI_01/02`, `test_B01/02/03/B07a/B13*/ENV*` и др.; они не откатывались и не переписывались.
- В `l02-01-final` от `2190b010` сделан **только cherry-pick тест-коммита `d5920860`** →
  **`b20c990a`** (`L02-01z: отчёт тестера — интеграция, Lectoria, три репозитория и baseline
  подтверждены`); изменён ровно один файл `reports/tester-L02-01z.md` (260 строк). Иных чужих
  коммитов/файлов не переносили.
- **Второе движение main во время приёмки:** после создания отчёта и коммита docs оркестратора
  main HTC ушёл вперёд дважды: **`f0df5299`** (`PF-00: спека — кит для /4 на всех практиках`),
  затем **`73b80a68`** (`PF-00: спека v1.1 — решения lead приняты`); затронуты `specs/PF-00.md` и
  `specs/PF-PLAN.md`; оба коммита — потомки `2190b010`, чужие файлы не наши. Три собственных
  локальных коммита z (`b20c990a` отчёт, `7a288882` адаптация границ, docs) **rebase-нуты на
  `73b80a68` без конфликтов**; итоговые SHA: **`205a6e07`** (отчёт тестера), **`7a288882`**
  (адаптация границ), docs-коммит `L02-01z:` (этот, поверх `7a288882`). Чужие PF-файлы/коммиты
  сохранены; force/push не было.

## 2. Найденная граница тестов на актуальном main и её устранение

При первом прогоне L02 на `205a6e07` (main `2190b010` + отчёт) **8 тестов упали** —
`test_L02_01a…h_05_boundaries*`. Причина не в содержании L02: граничные проверки слоёв сравнивают
`git diff --name-only MAIN_HTC=a67de6f4` с текущим HEAD и ожидают `[]` для защищаемых зон и
`[REL]` для доменной папки; PLAN-REG-2/3 в main законно изменил **не-L02** файлы:
`env/schema_convert.py`, `practice-kit/kit/export.py`, а также bank-документы
`1. Дизайн и анализ экспериментов/bank/{05a-p5-clusters.md,05b-p6-bayes.md,index.md}`. На `ab9a6e92`
до PLAN-REG-2/3 эти тесты были зелёными (отчёт тестера z: 41/41).

**Решение (коммит `7a288882`):** в каждом из `tests/test_L02_01a…h.py` точечно расширены только
ожидания граничных тестов:
- `out` (env/practice-kit/figures/assets/L01/P1_06/README) — разрешены ровно два известных не-L02
  изменения PLAN-REG: `env/schema_convert.py`, `practice-kit/kit/export.py`;
- `touched` (доменная папка) — требуется наличие `REL` (лекция 02) и разрешены ровно три bank-файла
  PLAN-REG; иных файлов в папке нет.
TARGETS/негативы/точные тексты/protected [17]/[31]/[32]/[18]/[22]/6 якорей/числа/таблицы/реестры/
guard-проверки **не ослаблялись**. Это адаптация границ к чужим изменениям main, зафиксированная
прозрачно; после неё на `7a288882` все L02-тесты зелёные (§3). Тестер z проверял `ab9a6e92`;
настоящий отчёт фиксирует повторный прогон оркестратора уже на актуальном main.

## 3. Проверки на финальном HTC (повтор оркестратора после переноса и адаптации)

Команды — `.venv-tests` Python, `TEMP/TMP/TMPDIR` внутри `l02-01-final/site_out/l02-01z-orch/tmp`:

| Проверка | Результат на `7a288882` |
|---|---|
| `pytest tests/test_L02_01a…h.py -q` | **41 passed** (25.98 с) |
| `pytest tests/test_L02_01a…h.py tests/test_P1_04/05/07_lecture.py -q` | **52 passed** (26.35 с) |
| P1-стражи: `test_P1_04_lecture, P1_05_lecture, P1_05_teacher, P1_07_lecture, P1_07_teacher, P1_09_tools` | **36 passed** (45.12 с) |
| `python site/build_site.py` | rc 0, `env: lessons 24, slides 503` |
| `python env/build.py --check` | rc 0, `Итог: 24 из 24 ok` |
| Lectoria HTTP `http://127.0.0.1:8000/data/l02.json` | 200; **2 019 486 байт**, sha256 **`9B19E4EA88C62FAA73C4DB0BE2B9DC3CB1F0908ACB1815F62EB8745E5D14D96A`** = локальному `site_build/env/data/l02.json` (final) и корневому `site_build`; JSON 128 cells/30 slides, frames нет |
| Headless (live `read.html#l02`, CDP/Edge 1258×802) | по отчёту тестера z: 125 `.cell` (норма; JSON 128), **14 боксов** в порядке `19,23,40,44,49,59,67,77,85,88,93,99,103,114` (label+1 `<p>`), **21** `details.code-block`, **35** `.katex-display`, overflow ровно **`cell-32`** (955/874; `cell-46` нет), **5** таблиц, **2** интерактива [42]/[48], frames=0, ranges=0, 0 kernel-URL, [98]/[111]/[123]/[126]/[108]/[112]/[119]/[125] на месте, финальные тексты видны/старые удалены → **`LECTORIA_CHECK: OK`**; независимый `test_l02_01h_04_build_and_headless` в составе 41 passed подтверждает те же 14 боксов на сборке final |

Тестер z на `ab9a6e92` получил те же 41/52/36 passed, build 24/503, env 24/24, HTTP sha и
`LECTORIA_CHECK: OK`. Lectoria-сервер `127.0.0.1:8000` (PID 4796) — существующий локальный процесс;
чужие процессы не останавливались/не перезапускались; внешние инстансы не проверялись.

## 4. Три репозитория и sha

| Репозиторий | Ветка/commit main | Файл | sha256 |
|---|---|---|---|
| HTC | `main` → docs-коммит L02-01z (после `73b80a68 → 205a6e07 → 7a288882`; `73b80a68` — потомок `2190b010` через `f0df5299`) | `1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb` | **`076E8771C8FCA518BD659E4F9D1D95E69FFB60051C249D2F60D6C9C76932F08D`** |
| Teacher Version | `main` = `6b89ded5a6adffe0e5f6babe41bf6c8b2e407b06`; `l02-01-sync` от `ee530a6` → ff-only | `lectures/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb` | **`076E8771…F08D`** (совпадает) |
| Студенческий AITH-2027 | `main` = `e8468e098a54e5f368f62c2d5d9824ac77743acea02e1debf664c9cc8456dd63`; `l02-01-sync` от `e5b40db` → ff-only | `lectures/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb` | **`076E8771…F08D`** (совпадает) |

- Teacher/student: в каждом от родителя изменён **ровно один** файл `lecture.ipynb`; Teacher-only и
  лишние student-материалы не переносились; `git status --porcelain` в обоих пуст; main = sync-коммит.
- **Push не выполнялся ни в одном репозитории** (HTC main ahead of `origin/main`, push не делался;
  Teacher/student — локальные main). R4–R6 выполнены локально; Lectoria — только локальный инстанс.
- HTC main после ff: отслеживаемое дерево чистое. В начале приёмки в главном worktree был чужой
  untracked `specs/PF-00.md`; затем другие агенты закоммитили PF-00 в `f0df5299` и `73b80a68` (`specs/PF-00.md`,
  `specs/PF-PLAN.md`). Мы эти файлы не добавляли, не изменяли, не удаляли; наши три коммита
  rebase-нуты на `73b80a68`, main обновлён ff-only.

## 5. Baseline vs new (не регрессия L02-01)

Все падения на интегрированном HEAD воспроизведены тестером z на `a67de6f4` **до merge**:
- **L02:** 41 passed; L02+P1_04/05/07_lecture — 52 passed; **новых падений L02 нет**.
- **P1-стражи:** 36 passed.
- **AI-core:** **16 passed, 1 failed** с `core.longpaths` (`test_inv_1_core_bytes_equal_base`: 03/06/07
  source вне чисел относительно старого PIN) — идентично baseline `a67de6f4`; без `core.longpaths`
  baseline даёт 12/5, из них 4 — `RuntimeError: git show … Filename too long` (среда, не регрессия).
- **P1_06 fast:** **13 passed, 3 failed** — `test_p106_practices_untouched` (practice-kit p2..p7 и др.),
  `test_p106_cells_registry` (03), `test_p106_reading_model_identical` (l03); идентично baseline.
- **L01 fast:** **44 passed, 15 failed** — L01_03×8, L01_04×1, L01_06×2, L01_07×2, L01_08×1, L01_09×1
  (pin на env/build.py/старые счётчики); идентично baseline.
- **ENV58/ENV06/ENV57c:** **25 passed, 3 failed** — ENV58 `execution_count` у `l02-peeking-pvalue`,
  ENV06 `test_ENV22_solution_head`, ENV57c `render.js`/`dupNote`; идентично baseline.
- **V1:** 25 passed, 2 failed (`test_inv_2_post_audit_rasters_get_v1_alt`,
  `test_inv_2_post_audit_detectors`); идентично baseline.
- **V2/V3/V5/B22:** **118 passed, 4 failed** — V3 исторический
  `test_inv_5_test_b03_cell_lookup_green_on_rev`; V5 `test_inv_5_test_b07c_green_on_head`; B22
  `test_inv_7_a_named_tests_green_on_head`, `test_inv_7_b_mutants_fail_and_head_passes`
  (B07c/README17); воспроизведены на baseline `a67de6f4`.
- **ENV01E:** 1 failed — только чужой `.github/workflows/publish_versions.yml` (F7); идентично baseline.
- **Build/env:** rc0 (24/503), 24/24 ok.
- В отчёте тестера z эти падения перечислены с именами/временами; в `docs/PROGRESS.md` и
  `IMPROVEMENT-BACKLOG.md` исправлены неточные формулировки (ранее AI-core был указан как «5» без
  учёта longpaths; теперь — 16/1 с longpaths и 12/5 без, 4 env-ошибки длины пути).
- **Slow/fresh:** slow L02 не запускался (в целевом наборе L02 slow-тестов нет; z не переписывает
  outputs); slow L01/P1 не запускались. Это ограничение объёма, а не подмена проверок.

## 6. Документы и артефакты

- Созданы `reports/orchestrator-L02-01z.md` (этот) и `reports/acceptance-L02-01z.md`; в main
  перенесён `reports/tester-L02-01z.md` (`205a6e07`); `reports/coder-L02-01z.md` и
  `reports/sync-L02-01z.md` уже в main с интеграции.
- `docs/PROGRESS.md` — запись L02-01z/L02-01 от 2027-01-02; дополнена фактической финальной
  приёмкой/коммитами и исправленным baseline.
- `IMPROVEMENT-BACKLOG.md` — L02-01 done (PASS, 2027-01-02); L02-01a…h accepted/done; L02-01z
  done/PASS; STYLE-01 отмечен применённым в L02-01 (a–h,z), стандарт остаётся v1.0/done; baseline
  исправлен.
- `specs/L02-01.md` — статус done/PASS и таблица слоёв a–h/z; `specs/L02-01z.md` — статус
  done/PASS; specs a–h на месте.
- `reports/{coder,tester,orchestrator}-L02-01a…h.md`, `reports/coder-L02-01z.md`,
  `reports/tester-L02-01z.md`, `reports/sync-L02-01z.md`, `reports/orchestrator-L02-01z.md`,
  `reports/acceptance-L02-01z.md` — на месте; ADR не требовался (неочевидных архитектурных решений
  при интеграции не было; адаптация границ — зафиксированное исключение для чужих изменений main).
- Финальный docs-коммит `L02-01z:` добавляет acceptance/orchestrator отчёты и исправленные docs;
  после него HTC/Teacher/student main обновлены локально, push не было.

## 7. Итог

**Все критерии `specs/L02-01z.md` §8 выполнены:** интегрированный HTC содержит принятые a–h
(128 cells/30 slides/14 боксов/21 code-block/35 katex/overflow только cell-32/5 таблиц/2 интерактива,
protected/якоря/реестры/numcheck 12), L02-тесты и P1-стражи зелёные, новых падений нет; Lectoria
пересобрана и проверена (`LECTORIA_CHECK: OK`); Teacher/student синхронизированы (sha совпадает,
только `lecture.ipynb`, ff-only main, clean); docs и отчёты закрыты; push не было. **L02-01 — DONE
(PASS).** Нерешённые хвосты: только унаследованный baseline-долг main (§5) и ограничения объёма
проверки (slow L02 не запускался; Lectoria только локальная; внешние инстансы/push не проверялись).
