# L02-02z — отчёт тестера (интегрированный результат)

**Спека:** `specs/L02-02z.md` v1.5 · **Родитель:** `specs/L02-02.md` v2.10 · **Стандарт:** `specs/STYLE-01.md` v1.0.
**Проверяемый HTC:** integration worktree `.course-tools/work/l02-02-integration`, ветка
`l02-02-integration`, **HEAD `75a3ba4f`** (было `93cbe511`; v1.5 test-only доработка поверх merge main
`8f5badea`); **MAIN_PRE** для сравнения — `b3874b4f`; main = `b3874b4f`. **Роль:** тестер z;
окончательный PASS выносит оркестратор GLM 5.4.

## 0. Сводка и рекомендация

**Production-содержимое, сборка, Lectoria и синхронизация подтверждены. В первой проверке `93cbe511`
были новые падения AI-core (14/3 vs 16/1) и L01 fast (41/18 vs 44/15); доработка v1.5 (HEAD `75a3ba4f`)
— test-only адаптация стражей — их устранила. На `75a3ba4f` новых падений относительно baseline нет:
AI-core **16 passed/1 failed** (только baseline inv1), L01 fast **44 passed/15 failed/5 deselected**
(те же 15 baseline-имён), L02 **71 passed**, P1_04/05/07_lecture **11 passed**, P1_06 **12 passed/4 failed**
(те же 4 baseline-имени), ENV06+ENV40 **23 passed/1 failed** (только baseline ENV22), build **24/501**,
env-check **24/24**, Lectoria HTTP/headless — **OK**. Рекомендация: **принять** (окончательный PASS —
за оркестратором).

**История первой проверки `93cbe511` (до v1.5; для протокола):** на `93cbe511` без test-only адаптации
AI-core давал 14/3 (новые `test_p107_layer_is_registered_and_live` и `test_neg_p107_layer_detectors`
падали на `core_files_errors: 02 README.md изменён` — z закономерно изменил README 02), а L01 fast —
41/18 (новые L01_06 slides 503 vs 501; L01_08/L01_09 sum after_cells 1282 vs 1273). На MAIN_PRE
`1ffc8872` было AI-core 16/1 и L01 44/15. Доработка v1.5 точечно адаптировала именно эти стражи
(README allowlist 25d430/7496 + негатив README+байт; L01/P1_06 totals; boundary MAIN_PRE→`b3874b4f`),
production/лекция/README/реестры не меняла — см. §8.

**Текущие (на `75a3ba4f`) подтверждённые контуры:** P1-стражи 35/1 (`P1_07_teacher` refs),
P1_06 12/4 (те же 4 имени), ENV06+ENV40 23/1 (только `ENV22_solution_head`; ENV16 53/117 зелёный),
Q17 target passed; ENV58 7/1 и V1 25/2 — известные baseline (перепроверены на `93cbe511`, production
между `93cbe511` и `75a3ba4f` не менялся); ENV01E только F7. Cм. §5/§8.

**Подтверждено (независимо):**
- HTC lecture 02: **119 cells** (18 code + 101 markdown), **28 slides**, **1 interact** c34/cell-42,
  **12 боксов** в порядке `cell-19, cell-23, cell-40, cell-43, cell-57, cell-65, cell-74, cell-82,
  cell-85, cell-90, cell-94, cell-105`; `cell-40` label+`<ul>` 3 `<li>` без содержательного `<p>`-тела
  (plain `<p>` критического значения вне `.box`), `cell-43` и `cell-94` label+1 `<p>`, остальные 9 —
  label+1 `<p>`; **18** `details.code-block`, **34** `.katex-display`, **5** таблиц, **overflow ровно
  `cell-32` 955/874 и `cell-47` 994/906**, frames/ranges=0, **8** `toc:false` ([32,34,36,51,58,68,75,86]),
  TOC **25**, DOM `.cell` **119** (= JSON 119);
- `[17]` target b (`e1b8f21f…a1de3`), `[32]` target d (`ea2d66d3…fbdf7`), `[35]`/`[40]`/new43/`[45]`/
  `[46]` e-targets, `[46]` PNG-only (execution_count 7), `[47]` old PPG (`24e30f5e…eba0`, habr),
  `[48]` H3b, `[49]` ZM2, `[91–94]` = `UgEB…`, `4qCs…`, `ccHNA…`, `ez5pp…` (бывшие `[100–103]`)
  нетронуты; b14-блок, калькулятор, `[68]`, Futility, `0.167`/`0.166797…` отсутствуют;
- `lecture.ipynb` sha256 **`b27c81e877820182c2c0ece89b579e926113d87cf9be8eacd0673c0c10f38158`**
  (1 992 437 байт); `README.md` HTC sha256 **`25d43077408902251a8f90792779aba20a95f49f9e8b4705d69888e269a56201`**
  (7496 байт; `## Две пары`/`Пара 1`/`Пара 2`/`Функция…` отсутствуют, `## Содержание` есть);
- build/env: rc0 **24 занятия, 501 слайд**, env-check **24/24**;
- Lectoria (PID 4796, существующий локальный сервер): HTTP `data/l02.json` — **1 999 254 байта**, sha256
  **`2fceb5ecd378798c8cc1e61db4a040ade59b8c80b797b842329c3b2ed94bc5e4`** = локальному
  `site_build/env/data/l02.json` = main site_build; headless/CDP на `http://127.0.0.1:8000/read.html#l02`
  (1258×802) подтверждает все числа выше, TOC 25, отсутствие b14/калькулятора/«Конца пары»/Futility/
  старых MDE-выводов, наличие new43/45/46/47/91–94; kernel-URL 0, ошибок загрузки нет (favicon 404
  допустим) → **`LECTORIA_CHECK: OK`**;
- синхронизация: Teacher main **`1a91228673ac0612b6c5d98d5d1c9091979da9c1`**, student main
  **`74fe516ecd26b07f6ef36b2ce49d8a52cd15f0e3da016c015103b2ffd46e0f78`**; в каждом diff родителя —
  ровно два M-файла (`lecture.ipynb`, `README.md`), main clean, sync-ветки `l02-02-sync` на тех же
  коммитах; git-blob lecture `b27c…` во всех трёх, README `25d4…` во всех трёх; push не было.
  Нюанс: в main-worktree Teacher/student (`work/teacher`, `work/student`) рабочий README из-за
  `core.autocrlf=true` имеет CRLF 7551 байт/A0E2…, но **git-blob HEAD** — 7496/25D4…; в sync-worktree
  `work/l02-02-teacher/student` файл 7496/25D4… байт-в-байт.

## 1. Факты по интегрированному HTC main `93cbe511`

- Integration worktree: branch `l02-02-integration`, HEAD `93cbe511`; `MAIN_PRE=1ffc8872` (PF-3-1).
  История: merge `494655f7` (a–f, без конфликтов), README/docs `ec3627bf`, docs/PROGRESS `6d95af53`,
  boundary docs `93cbe511`. Main HTC на момент старта проверки был `93cbe511`; **во время проверки main
  ушёл вперёд до `cd6c6025`** (PF-3-2 `7b9a9741`/`cd6c6025`: practice-kit/cases p3-offline, specs P3-01/PF-PLAN,
  reports/coder-PF-3-2; 61+ файлов, L02-файлов в дельте нет). См. §6.
- Ноутбук: 119 cells, 28 slides, 18 code, 101 md, 1 interact [42]; 8 toc-false; 12 боксов; 18 codeBlocks;
  34 katex; 5 таблиц; overflow только `{cell-32 955/874, cell-47 994/906}`; frames/ranges=0; DOM 119.
- Ключевые таргеты/ячейки — как указано в §0; `[17]`/`[32]`/`[31]`/`[33]`/`[42]`/`[43]`/`[45]`/`[46]`/
  `[47]`/`[48]`/`[49]`/`[91–94]` сохранены; `[68]`/`b15-session-break` отсутствует; 7 refs-якорей
  (`ni-test`, `delta-example`, `z-share`, `srm-chi2`, `mde`, `alt-direction`, `pipeline`) целы/уникальны;
  восстановленные c-тексты видны (в т.ч. [2] «Сегодня мы поговорим…», [9] Wildberries, [10] «воздействия»
  без лечения, [25] старая таблица без `•`/`<br>`, [28] `+10±5М рублей`, [46]/[47] old PPG с habr).
- `l0201_registry.json`: 119 cells; `p106_registry.json`: changed 50, only_removed 55, after 119,
  before 173, totals 1744/501, l02 119/28, `ported` 31 (24 color + 7 archetype), `numcheck_before["02"]`
  13 ключей (OUs `["150","90"]`, oXITC `["17","81","82"]`, l02-sources с `"12"`,`"17"`; `PsZii5EdGQID`
  отсутствует). Это проверено независимым `structure_audit.py` (см. логи) и тестами L02 (71 passed).
- README 02: 7496 байт, sha `25d43077…56201`; заменён только блок `## Две пары`/`Пара 1`/`Пара 2` на
  `## Содержание`; `Функция…` отсутствует; часы/прочие разделы не менялись.

## 2. Команды, rc, время (integration HEAD `93cbe511`)

Окружение: `C:\Users\Ivano\Desktop\Hypothesis-Testing-Course\.venv-tests\Scripts\python.exe`;
`TEMP=TMP=TMPDIR=<integration>/site_out/L02-02z-tester/tmp`; AI-core — короткий basetemp + `core.longpaths`.
Логи: `site_out/L02-02z-tester/logs/`.

| Команда | rc | Факт |
|---|---:|---|
| `pytest tests/test_L02_02f…02a.py tests/test_L02_01a…h.py -q` | 0 | **71 passed**; 41.22 с (41.78 с wall) |
| `pytest tests/test_P1_04_lecture.py tests/test_P1_05_lecture.py tests/test_P1_07_lecture.py -q` | 0 | **11 passed**; 0.42 с (L02+P1 = 82) |
| `pytest P1_04_lecture P1_05_lecture P1_05_teacher P1_07_lecture P1_07_teacher P1_09_tools -q` | 1 | **35 passed, 1 failed** `P1_07_teacher::test_i2_refs_table…`; 16.30 с (baseline; на MAIN_PRE 15/1 same) |
| `pytest tests/test_P1_09_tools.py -q` | 0 | **5 passed**; 5.39 с |
| `pytest tests/test_AI_core_untouched.py -q --basetemp=\\?\...\bai` (`core.longpaths`) | 1 | **14 passed, 3 failed**: baseline `test_inv_1_core_bytes_equal_base` + **новые** `test_p107_layer_is_registered_and_live`, `test_neg_p107_layer_detectors` (README 02 изменён в z); 4.29 с |
| `pytest tests/test_P1_06.py -q -m "not slow and not aggregator"` | 1 | **12 passed, 4 failed**, 18 deselected: `cells_registry` 03, `reading_model` l03, `p106_p105_refs`, `practices_untouched`; 8.58 с — baseline имена |
| `pytest tests/test_ENV06.py tests/test_ENV40.py -q` | 1 | **23 passed, 1 failed** — только baseline `ENV22_solution_head`; ENV16 53/117 зелёный; 44.76 с |
| `pytest tests/test_Q17.py -q -k cells_on_head_equal_q17_rev` | 0 | 1 passed, 16 deselected; 7.35 с |
| `pytest tests/test_ENV01.py -q -k diff_within_whitelist` | 1 | 1 failed, 22 deselected — только `.github/workflows/publish_versions.yml` (F7); 0.94 с |
| `pytest tests/test_ENV58.py -q` | 1 | 7 passed, 1 failed `test_inv_58_1_new_cell_placement_source_and_outputs` (baseline); 4.24 с |
| `pytest tests/test_V1.py -q -m "not slow and not aggregator" -k "not corpus_total" --basetemp=S:\bv1z` | 1 | **25 passed, 2 failed**, 4 deselected — alt/detectors (baseline); 12.92 с |
| `pytest tests/test_L01_03.py … test_L01_09.py -q -m "not slow and not aggregator"` | 1 | **41 passed, 18 failed**, 5 deselected; 106.83 с — 15 прежних baseline + **3 новых** (см. §0/§5) |
| `python site/build_site.py` | 0 | 24 занятия, **501 слайд**; l02 119/28; 4.75 с |
| `python env/build.py --check` | 0 | «Итог: 24 из 24 ok»; 1.00 с |
| `headless_audit.py` (живой `http://127.0.0.1:8000/read.html#l02`) | 0 | DOM119/12 боксов/18 codeBlocks/34 katex/overflow exact/TOC25; 2.11 с |
| `structure_audit.py` | 0 | 119/28, [17]/[32]/[46]/[47]/[91–94], реестры/numcheck OK (f-аудит) |
| baseline `test_AI_core_untouched.py` на detached `1ffc8872` | 1 | **16 passed, 1 failed** (тот же inv1); 5.42 с |
| baseline `test_P1_07_teacher.py` на `1ffc8872` | 1 | 15 passed, 1 failed (та же функция); 6.77 с |
| baseline `L01 fast` на `1ffc8872` | 1 | **44 passed, 15 failed**, 5 deselected; 119.68 с |

## 3. Lectoria (локальный инстанс)

- Процесс PID **4796**, уже существовавший: `…\.venv-tests\Scripts\python.exe -m http.server 8000 --bind
  127.0.0.1 --directory site_build/env`; не запускался/не останавливался.
- `curl.exe` HTTP `GET http://127.0.0.1:8000/data/l02.json`: **200**, **1 999 254 байта**, sha256
  **`2FCEB5ECD378798C8CC1E61DB4A040ADE59B8C80B797B842329C3B2ED94BC5E4`**; совпал с локальным
  `site_build/env/data/l02.json` (integration build) и main `site_build`: те же 1 999 254 / `2FCEB5EC…`.
  В JSON 119 cells/28 slides, frames нет, `toc:false` 8 ([32,34,36,51,58,68,75,86]).
- Headless/CDP (свежий профиль, 1258×802, живой HTTP): **DOM `.cell` 119** (= JSON 119);
  **12 боксов** в порядке `cell-19, cell-23, cell-40, cell-43, cell-57, cell-65, cell-74, cell-82,
  cell-85, cell-90, cell-94, cell-105`; cell-40 label+UL 3 li/no body p (plain p вне бокса=1);
  cell-43/cell-94 label+1 p; остальные 9 label+1 p; **18** `details.code-block`; **34** katex;
  **overflow ровно `[('cell-32',955,874),('cell-47',994,906)]`**; 5 таблиц; `.cell-interactive`=1
  (cell-42, widget-view=1); frames/ranges=0; kernel-URL=[]; ошибок загрузки нет (favicon 404 допустим).
- DOM TOC `#toc a` — **ровно 25** пунктов §5; после «Типы метрик» сразу «Матрица ошибок…»; 9 скрытых/
  удалённых пунктов (включая «Функция…») в TOC отсутствуют. В DOM нет b14-заголовка/имён/чисел,
  калькулятора/115 520/57 760/sample_size_calculator/conversion_sample_size, «Конца первой пары»,
  Futility/бесперспективности, `0.16679780437430508`/`MDE ≈ 0.167`; new43 «Чем больше эффект…» виден,
  [45] MDE-текст (не бокс), [46] 1 PNG, [47] old PPG, [91–94] (заголовок/вводный/код/бокс) видны,
  [95] «Основные проблемы тестов», [99] peeking-код; [17] target b, [32] target d.
- **`LECTORIA_CHECK: OK`** (локальный инстанс; внешние не проверялись).

## 4. Синхронизация (R4–R6) и чистота

| Репозиторий | main HEAD | sync-ветка/коммит | lecture sha | README sha (git blob) |
|---|---|---|---|---|
| HTC (integration) | `93cbe511` (main advanced to `cd6c6025`, см. §6) | — | `b27c81e8…158` (1 992 437) | `25d43077…56201` (7496) |
| Teacher Version | `1a91228673ac0612b6c5d98d5d1c9091979da9c1` | `l02-02-sync` = `1a912286…` | `b27c81e8…158` | `25d43077…56201` |
| Student AITH-2027 | `74fe516ecd26b07f6ef36b2ce49d8a52cd15f0e3da016c015103b2ffd46e0f78` | `l02-02-sync` = `74fe516e…` | `b27c81e8…158` | `25d43077…56201` |

- Teacher/student: `git diff --name-status HEAD~1 HEAD` — ровно `M lectures/02. Введение…/README.md` и
  `M lectures/02. Введение…/lecture.ipynb`; `git status --porcelain` пуст; `git status --short --branch`
  показывает `main...origin/main [ahead 2]`; push не выполнялся (наши коммиты локально впереди origin).
- **Нюанс README в main-worktree:** `work/teacher` и `work/student` (`core.autocrlf=true`) имеют
  рабочий файл README 7551 байт/A0E2… (CRLF, 55 пар), но `git show HEAD:…/README.md` — 7496 байт/
  `25d43077…56201` (git-blob совпадает с HTC); в `work/l02-02-teacher` и `work/l02-02-student`
  рабочий README 7496/`25d43077…56201` байт-в-байт. То есть коммиты синхронизированы корректно,
  различие main-checkout — только checkout-нормализация autocrlf, не расхождение содержимого.
- `git worktree list`: integration/l02-02/main и Teacher/student worktrees на месте; старые
  `l02-01-*` не трогались. Push не выполнялся.

## 5. Baseline vs new (сводно)

| Набор | MAIN_PRE `1ffc8872` / известный baseline | Integration `93cbe511` | Вывод |
|---|---|---|---|
| L02 a–f | — | **71 passed** | OK |
| P1_04/05/07_lecture | — | **11 passed** | OK (L02+P1 82) |
| P1-стражи 6 файлов | P1_07_teacher 15/1 (воспроизведено на MAIN_PRE) | 35/1, тот же `P1_07_teacher::test_i2_refs_table…` | baseline, новых нет |
| AI-core (`core.longpaths`) | **16 passed, 1 failed** (inv1) | **14 passed, 3 failed** (inv1 + P107-live + P107-neg) | **2 новых**: README 02 изменён в z, guard AI-core/P107 не адаптирован |
| P1_06 fast | 12/4 baseline (известные 4 имени) | 12/4, те же 4 имени | baseline, новых нет |
| ENV06+ENV40 | ENV06 12/1 (ENV22), ENV40 зелёный; вместе 23/1 | 23/1, только `ENV22_solution_head` | baseline, ENV16 53/117 зелёный |
| Q17 target | — | 1 passed | OK |
| ENV58 | 7/1 baseline | 7/1 | baseline |
| V1 (short) | 25/2 baseline | 25/2 | baseline |
| L01 fast | **44 passed, 15 failed** (MAIN_PRE) | **41 passed, 18 failed** | **3 новых**: L01_06 slides 503→501; L01_08/09 сумма after_cells 1282→1273 |
| ENV01E | F7 workflow | 1 failed/22 des — только workflow | давний baseline |

Новые падения AI-core/L01 — следствие законных изменений z/f (README 02, удаление b14-ячеек), но
тесты-стражи не были адаптированы в z; по правилу z «новые падения = FAIL/стоп», поэтому это вопросы
к приёмке, а не к production-содержимому. Неперепроверенные в z группы: `ENV57c`, `V2`, `V3`, `V5`,
`B22` (не запускались в этот раз; ранее на b9/D были известные baseline: ENV57c render.js, V3 B03,
V5 B07c, B22 named/mutants и др.) — зафиксировано как ограничение, не как PASS.

## 6. Замечания/ограничения

1. **Блокеры приёмки (новые падения, не baseline):** AI-core `14/3` вместо `16/1` (2 P107-теста из-за
   изменённого README 02) и L01 fast `41/18` вместо `44/15` (L01_06 slides 503→501, L01_08/L01_09
   sum after_cells 1282→1273). Требуется решение оркестратора: точечно адаптировать константы/guard
   (README 02 как разрешённое изменение z; L01-агрегаты 501/1273) или вернуть на доработку.
2. **HTC main:** на первой проверке main=`93cbe511` (с чужими untracked `specs/P3-01.md`/`PF-PLAN.md`,
   не трогались), затем ушёл до `cd6c6025`; в доработке v1.5 integration влил main `b3874b4f`
   (merge `8f5badea`) и получил HEAD `75a3ba4f`; сейчас main = **`b3874b4f`** (PF-3-3), L02-файлов
   в дельте main нет; main worktree clean. Проверен HEAD `75a3ba4f`, см. §8.
3. **Документы:** `reports/coder-L02-02z.md`, `reports/sync-L02-02z.md` есть; `reports/orchestrator-L02-02z.md`,
   `reports/acceptance-L02-02z.md` на момент проверки отсутствуют; `docs/PROGRESS.md` содержит запись
   «z-часть кодера; ожидает финальной приёмки оркестратора», т.е. PASS ещё не объявлен — корректно.
   Оркестратору подписать acceptance/закрытие и ff main.
4. **README CRLF:** см. §4 — git-blob README во всех трёх репозиториях `25d43077…56201` (7496 байт),
   отличие рабочего файла в main checkout Teacher/student (7551/A0E2…) — только CRLF-autocrlf.
5. Slow/fresh-прогоны не выполнялись; Lectoria проверена только локально; push не выполнялся.
   Чужие изменения и worktree не трогались; временный baseline-worktree `1ffc8872` удалён.

## 7. Рекомендация

**На HEAD `75a3ba4f` (после test-only v1.5) новых падений относительно baseline нет; production-
содержимое, сборка, Lectoria и синхронизация подтверждены — рекомендую принять L02-02 и разрешить
оркестратору ff main/подписать PASS.** Окончательный вердикт — за оркестратором GLM 5.4.

## 8. Доработка v1.5 (test-only) — проверка на HEAD `75a3ba4f`

**Состав:** merge main `b3874b4f` → `8f5badea`, затем коммит `75a3ba4f`. Дифф `8f5badea..75a3ba4f` —
ровно 8 тестовых файлов + 2 отчёта (`reports/coder-L02-02z.md`, `reports/sync-L02-02z.md`):
`tests/test_AI_core_untouched.py` (README02_TARGET_SHA256=`25d43077…`, точный allowlist key02/README/len 7496/sha;
негатив README+байт; `P107_CELLS`/`P107_BASE` не тронуты), `tests/test_L01_04/06/07/08/09.py`
(глобальные тоталы 1282→1273, 343→353; slides 503→501; total_visible 1753→1744; total_slides 503→501;
локальные L01-значения не тронуты), `tests/test_P1_06.py` (reading_model 382→380, total_slides 503→501,
docs/slow builds 503→501), `tests/test_L02_02f.py::check_05` (MAIN_PRE→`b3874b4f`, allowed + L01-файлы).
`git diff b3874b4f..75a3ba4f` — только эти тесты и отчёты (production/ноутбук/README/реестры/спеки не
отличаются от main); `b3874b4f..HEAD` не затрагивает env/лекцию/README. Проверено чтением диффа:
README-allowlist узкий (только key `02`, путь README 02, len 7496, sha `25d43077…`; любое изменение
README — негатив), P107 SHA [17]/[32] не менялись.

**Результаты на `75a3ba4f`:**
- `pytest test_AI_core_untouched.py -q --basetemp=\\?\...` (`core.longpaths`) → **16 passed, 1 failed**
  (единственное — baseline `test_inv_1_core_bytes_equal_base`); `test_p107_layer_is_registered_and_live`
  и `test_neg_p107_layer_detectors` (включая новый README-негатив) зелёные. 4.73 с.
- `pytest test_L01_03/04/06/07/08/09.py -q -m "not slow and not aggregator"` → **44 passed, 15 failed,
  5 deselected** (119.05 с; 119.66 с wall) — ровно те же 15 baseline-имён, что на MAIN_PRE `1ffc8872`
  (L01_03 ×8, L01_04 ×1, L01_06 ×2, L01_07 ×2, L01_08 ×1, L01_09 ×1); новых нет.
- L02 (`02a–f` + `01a–h`) → **71 passed** (49.20 с; 49.84 с wall);
  P1_04/05/07_lecture → **11 passed** (0.64 с); L02+P1 = 82.
- P1_06 fast → **12 passed, 4 failed, 18 deselected** (9.17 с) — те же baseline-имена `cells_registry` 03,
  `reading_model`, `p106_p105_refs`, `practices_untouched`.
- ENV06+ENV40 → **23 passed, 1 failed** (46.43 с) — только baseline `ENV22_solution_head`; ENV16 53/117
  зелёный.
- `site/build_site.py` → rc0, **24 занятия, 501 слайд** (5.29 с); `env/build.py --check` → **24/24**
  (0.82 с). `curl` HTTP `data/l02.json`: **1 999 254 байта**, sha **`2FCEB5EC…C5E4`** = локальному
  `site_build/env/data/l02.json`; свежий headless на живом `http://127.0.0.1:8000/read.html#l02`
  (1258×802) → DOM 119, 12 боксов, 18 codeBlocks, 34 katex, overflow ровно `cell-32 955/874` и
  `cell-47 994/906`, 5 таблиц, 1 interact, TOC 25 (после «Типы метрик» — «Матрица ошибок…»),
  9 скрытых пунктов в TOC нет, b14/калькулятор/«Конец пары»/Futility/старые MDE-выводы отсутствуют,
  [43]/[45]/[46]/[47]/[91–94] и restored old texts на месте; kernel-URL 0, ошибок загрузки нет →
  **`LECTORIA_CHECK: OK`**.
- Не перепроверялись в v1.5: P1-стражи/AI-прочие/P1_09/Q17/ENV58/V1/ENV57c/V2/V3/V5/B22 — их
  результаты на `93cbe511` (P1-стражи 35/1 baseline, P1_09 5 passed, Q17 target passed, ENV58 7/1,
  V1 25/2; остальные не запускались) остаются в силе, т.к. `b3874b4f..75a3ba4f` production/эти тесты
  не меняет, а main-коммиты `7b9a9741`/`cd6c6025`/`b3874b4f` L02-файлов не затрагивают.

**Вывод v1.5:** прежние новые падения AI-core (2 P107) и L01 fast (3 тотала/слайда) устранены
точечной test-only адаптацией; baseline не ослаблен (README-allowlist узкий, суммы соответствуют
фактическим реестрам f, P107/P1-06 baseline-имена не тронуты). На `75a3ba4f` новых падений нет —
L02-02 готова к окончательному PASS/ff оркестратором.
