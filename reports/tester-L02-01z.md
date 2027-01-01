# L02-01z — отчёт тестера (интегрированный результат)

**Спека:** `specs/L02-01z.md` v1.1 · **Стандарт:** `specs/STYLE-01.md` v1.0 · **Родитель:** `specs/L02-01.md`.
**Проверяемый HTC:** integration worktree `.course-tools/work/l02-01-integration`, ветка
`l02-01-integration`, **HEAD `ab9a6e9239db62b1e29360190899a0adf7162cbe`**. **Роль:** тестер z;
окончательный PASS выносит оркестратор GLM 5.4.

## 0. Сводка и рекомендация

**Готово по содержательной части L02-01.** Все обязательные проверки §3–§5 спеки выполнены:
- L02-тесты `test_L02_01a…h.py` — **41 passed**; вместе с `P1_04/05/07_lecture` — **52 passed**;
- P1-стражи (`P1_04_lecture`, `P1_05_lecture`, `P1_05_teacher`, `P1_07_lecture`, `P1_07_teacher`,
  `P1_09_tools`) — **36 passed**; файла `tests/test_P1_09_teacher.py` в репозитории нет (это
  существующий факт main: P1-09 teacher-защита представлена `P1_09_tools`/`P1_05_teacher`);
- интегрированный ноутбук — **128 cells, 30 slides, 14 боксов** в порядке
  `19,23,40,44,49,59,67,77,85,88,93,99,103,114`, **21** `details.code-block`, **35** `.katex-display`,
  overflow **ровно `cell-32`** (955/874), **5** таблиц, **2** интерактива, frames/ranges=0, 6 ATX-якорей,
  protected [17]/[31]/[32] и [18]/[22] сохранены; реестры `l0201`/`p106`/numcheck (12 ключей) согласованы;
- Lectoria (существующий локальный процесс на `127.0.0.1:8000`): HTTP `data/l02.json` **2 019 486 байт**,
  sha256 **`9B19E4EA88C62FAA73C4DB0BE2B9DC3CB1F0908ACB1815F62EB8745E5D14D96A`** = локальному
  `site_build/env/data/l02.json` (built из `ab9a6e92`); headless `read.html#l02` подтверждает 125 `.cell`
  (норма; JSON 128), 14 боксов, 21 code-block, 35 katex, overflow только `cell-32`, 5 таблиц, 2 интерактива,
  [98]/[111]/[123]/[126]/[108]/[112]/[119]/[125] и финальные тексты → **`LECTORIA_CHECK: OK`**;
- синхронизация: HTC lecture sha256 = Teacher = student = **`076E8771C8FCA518BD659E4F9D1D95E69FFB60051C249D2F60D6C9C76932F08D`**;
  Teacher main `6b89ded5`, student main `e8468e09`, в каждом относительно родителя изменён **только**
  `lectures/02…/lecture.ipynb`, все три main чистые, push не выполнялся (R4–R6 локально);
- все падения на интегрированном HEAD **воспроизведены на базе main `a67de6f4` до merge** (см. §5):
  новых падений, вызванных L02-01, не обнаружено; TARGETS/protected/якоря/числа/ограничения не ослаблены.

**Вопросы/оговорки для оркестратора (не окончательный PASS):**
1. **HTC main ушёл во время проверки.** На старте `main = ab9a6e92`; во время прогонов другой работой
   main стал **`2190b010`** (`PLAN-REG-2/2b/3`: bank, docs, env/schema_convert, practice-kit/kit/export,
   тесты B03/B13/ENV/AI; L02-ноутбук, L02-реестры и `tests/test_L02_*` в этом дельте не затронуты).
   Я тестировал **integration HEAD `ab9a6e92`**, как поручено; main `2190b010` отдельно не перепроверялся.
   Перед закрытием оркестратору нужно решить, достаточно ли неизменности L02-файлов или требуется
   перенос/merge интеграции на `2190b010` с повтором ключевых проверок (возможны конфликты в
   `docs/PROGRESS.md`/`IMPROVEMENT-BACKLOG.md`).
2. **Документы уже объявляют PASS до подписи оркестратора.** `docs/PROGRESS.md` и
   `IMPROVEMENT-BACKLOG.md` в `ab9a6e92` уже содержат «L02-01 done (PASS, …)», а также ссылаются на
   `reports/acceptance-L02-01z.md`; на момент проверки этот файл и `reports/orchestrator-L02-01z.md`
   **отсутствуют** (Test-Path false). Кодер действовал по §6 спеки (обновить docs), но фактическое
   закрытие/PASS должно быть подтверждено оркестратором; иначе статусы в docs опережают приёмку.
3. **AI-core baseline 12/5 — артефакт длинного пути.** Интеграция: `16 passed, 1 failed`; baseline
   `a67de6f4` без `core.longpaths`: `12 passed, 5 failed` (4 падения — `RuntimeError: git show …:
   Filename too long`), а с `GIT_CONFIG core.longpaths=true` baseline даёт те же **16 passed, 1 failed**,
   что и интеграция (тот же тест `test_inv_1_core_bytes_equal_base`, те же сообщения 03/06/07). Новых
   AI-падений L02 не добавил; «5 failed» — среда запуска, а не отдельные смысловые регрессии.
4. **V5/B22 baseline:** спека z перечисляла только V3 как baseline, но на `a67de6f4` до merge уже падают
   `test_V5::test_inv_5_test_b07c_green_on_head` и оба `test_B22::test_inv_7_a/_b` (источник ячейки 21
   изменён относительно родителя B07c; README курса строка 17 без `Время (ч)`). Я воспроизвёл их на
   baseline отдельно; это не L02-регрессия. V2/V5/B22 — не полностью зелёные на актуальном main;
   зафиксировано как унаследованный долг main, не L02.
5. **L01 fast / P1_06 / ENV / V1 baseline:** все падения на HEAD совпали по именам с `a67de6f4`
   (L01 44/15, P1_06 13/3, ENV 25/3, V1 25/2). P1_06 practices в текущем main содержит уже 9 лишних
   файлов practice-kit (было 6 ранее) — тот же baseline-долг, не L02.
6. **Slow/fresh:** в z отдельный slow-прогон L02 не выполнялся (в целевом наборе L02 slow-тестов нет;
   ноутбук и outputs не перезаписывались); slow L01/P1 не запускались. Проверены fast/headless/build/
   registry; это ограничение объёма проверки, не подмена зелёными.
7. Lectoria проверена только на локальном инстансе `127.0.0.1:8000`; внешние инстансы и push не
   проверялись/не выполнялись. Процесс PID 4796 уже существовал (командная строка — `python -m
   http.server 8000 --bind 127.0.0.1 --directory site_build/env`); я его не запускал, не убивал и не
   перезапускал; свой сервер не создавал.

## 1. Интеграция HTC и факты по ноутбуку/реестрам

- integration worktree: branch `l02-01-integration`, HEAD `ab9a6e92`; `git status --porcelain` пуст
  (на момент проверок; после написания этого отчёта будет один коммит тестера).
- История интеграции: `a67de6f4` (MAIN_HTC на старте) → merge `1d6efbc8` (слои a–h, без конфликтов,
  без force/rebase/--ours/--theirs) → docs `ee816fb0` → закрывающий `ab9a6e92`.
- `git diff --name-status a67de6f4..ab9a6e92`: изменены `lecture.ipynb` лекции 02, `IMPROVEMENT-BACKLOG.md`,
  `docs/PROGRESS.md`, `tests/p106_registry.json`, `tests/test_AI_core_untouched.py`, `tests/test_ENV01.py`,
  `tests/test_P1_05_lecture.py`, `tests/test_P1_07_lecture.py`; добавлены `tests/l0201_registry.json`,
  `tests/test_L02_01a…h.py`, specs/reports L02. Иных лекций/env/practice-kit/assets/README/PLAN нет.
- Ноутбук лекции 02: **128 cells** (23 code, 2 `interact` [42]/[48]), **30 слайдов**; 6 ATX-якорей
  (`$z$-тест`, `$\chi^2$-тест`, `MDE & sample size calculation`, «Направленность альтернативной
  гипотезы» и protected [17]/[32]); [33] точный ATX «Матрица ошибок (Confusion matrix), ошибки 1 и 2 рода»;
  protected [17]/[31]/[32] и [18]/[22] source/SHA равны базе main.
- `tests/l0201_registry.json`: 128 cells; notebook meta/source/metadata sha совпадают с итоговым
  ноутбуком; `l0201_problems(nb)==[]`, мутации дают non-empty (входит в `test_L02_01h`).
- `tests/p106_registry.json` l02: changed
  `[2,4,5,6,7,8,9,10,12,13,16,17,18,19,21,22,23,25,28,30,32,35,37,38,40,42,44,46,47,48,49,51,54,55,56,57,58,59,62,63,64,65,66,67,73,74,75,76,77,81,82,83,84,85,87,88,91,92,93,94,98,99,101,102,103,105,108,110,112,114,116,121,122]`;
  after 128 / only_removed 45 / before 173; totals 1282/343; total_visible 1753, total_slides 503;
  l02 visible 128/slides 30; `reading.all.l02 == reading.lectures.l02`.
- `site_build/env/data/l02.json` (integration, built at `ab9a6e92`): 128 cells, 30 slides, `frames`=0;
  visible sha256 `965b4fce0a017abe4cf6b94d930cab04a95cdf8616199b367f42bfe8b206bea6` совпал с p106;
  slides sha256 `bfdcd26e39f4184b2657a12629849fd8658d93c9e23d639a692c2d4cbedff09c` совпал; byte size
  2 019 486, sha256 `9B19E4EA88C62FAA73C4DB0BE2B9DC3CB1F0908ACB1815F62EB8745E5D14D96A`.
- **numcheck фактический:** current computed == `p106_registry["numcheck_before"]["02"]` == **12 keys**:
  `c6`, `PsZii5EdGQID`, `gM_Ap0KwRdda`, `l02-delta-method`, `v3-02-ztest`, `j0OXltW0f48J`, `v3-02-mw`,
  `HXdp-KImUzvw`, `oXITCJx9DuiD`, `b12a-02-check`, `b12a-02-task-md`, `l02-sources`. Относительно
  `1fb285da` удалены четыре h-ключа (`0TbNDT6sd4LV`, `c102`, `iLnluVA0693_`, `c110`); ранее в d удалены
  пять (`PPGmHecq2ujp`, `OUs12ravYdAN`, три `vis30-02-t-*`) — всего 9; новых нет, общие значения равны.
  21.4% и 4.3 подтверждены stdout [112] (`numcheck.confirm` true).
- `test_l02_01d.py::test_l02_01d_03_numcheck_before_equals_actual` — 1 passed (0.18 с).

## 2. Команды, rc и время (интегрированный HEAD `ab9a6e92`)

Окружение: `C:\Users\Ivano\Desktop\Hypothesis-Testing-Course\.venv-tests\Scripts\python.exe`;
`TEMP=TMP=TMPDIR=<integration>/site_out/L02-01z-tester/tmp`. Время фактическое; в скобках — pytest.
Полные логи: `site_out/L02-01z-tester/logs/`.

| Команда | rc | Факт |
|---|---:|---|
| `pytest tests/test_L02_01a.py … tests/test_L02_01h.py -q` | 0 | **41 passed**, 42.00 с (43.98 с wall) |
| `pytest tests/test_L02_01a…h.py tests/test_P1_04_lecture.py tests/test_P1_05_lecture.py tests/test_P1_07_lecture.py -q` | 0 | **52 passed**, 28.47 с (29.14 с wall) |
| `pytest tests/test_P1_04_lecture.py tests/test_P1_05_lecture.py tests/test_P1_05_teacher.py tests/test_P1_07_lecture.py tests/test_P1_07_teacher.py tests/test_P1_09_tools.py -q` | 0 | **36 passed**, 23.30 с (25.00 с wall) |
| `pytest tests/test_AI_core_untouched.py -q --basetemp=\\?\...\bai` | 1 | **16 passed, 1 failed** (`test_inv_1_core_bytes_equal_base`: 03/06/07 source вне чисел), 6.29 с |
| `pytest tests/test_P1_06.py -q -m "not slow and not aggregator"` | 1 | **13 passed, 3 failed**, 18 deselected: `test_p106_cells_registry`, `test_p106_reading_model_identical`, `test_p106_practices_untouched`; 11.08 с |
| `pytest tests/test_L01_03.py tests/test_L01_04.py tests/test_L01_06.py tests/test_L01_07.py tests/test_L01_08.py tests/test_L01_09.py -q -m "not slow and not aggregator"` | 1 | **44 passed, 15 failed**, 5 deselected; L01_03 ×8, L01_04 ×1, L01_06 ×2, L01_07 ×2, L01_08 ×1, L01_09 ×1; 149.53 с |
| `pytest tests/test_ENV58.py tests/test_ENV06.py tests/test_ENV57c.py -q` | 1 | **25 passed, 3 failed**: ENV58 `test_inv_58_1_new_cell_placement_source_and_outputs`, ENV06 `test_ENV22_solution_head`, ENV57c `test_env177_render_skips_empty_stream_js`; 53.16 с |
| `pytest tests/test_V1.py -q -m "not slow and not aggregator" -k "not corpus_total" --basetemp=S:\bv1` (short subst basetemp) | 1 | **25 passed, 2 failed**, 4 deselected: `test_inv_2_post_audit_rasters_get_v1_alt`, `test_inv_2_post_audit_detectors`; 15.15 с |
| `pytest tests/test_V2.py tests/test_V3.py tests/test_V5.py tests/test_B22.py -q` | 1 | **118 passed, 4 failed**, 1 warning; 523.81 с: V3 `test_inv_5_test_b03_cell_lookup_green_on_rev`, V5 `test_inv_5_test_b07c_green_on_head`, B22 `test_inv_7_a_named_tests_green_on_head`, `test_inv_7_b_mutants_fail_and_head_passes` |
| `pytest tests/test_ENV01.py -q -k diff_within_whitelist` | 1 | **1 failed, 22 deselected**: только `.github/workflows/publish_versions.yml` (F7); 0.73 с |
| `python site/build_site.py` | 0 | 24 занятия, 503 слайда; l02 128 cells/30 slides; 4.73 с |
| `python env/build.py --check` | 0 | «Итог: 24 из 24 ok»; 0.89 с |
| `curl.exe -sS -o http_l02.json http://127.0.0.1:8000/data/l02.json` + SHA256 | 0 | HTTP 200 (curl), 2 019 486 байт, sha256 `9B19E4EA…4D96A` = local |
| `headless_audit.py` (живой `http://127.0.0.1:8000/read.html#l02`, 1258×802) | 0 | см. §3; rc 0; 2.57 с |
| `registry_audit.py` / `numcheck_audit.py` | 0 | 128/128, meta/sha совпали; 12 ключей, actual==registry |
| `pytest tests/test_L02_01d.py::test_l02_01d_03_numcheck_before_equals_actual -q` | 0 | 1 passed, 0.18 с |

## 3. Lectoria: HTTP + headless (локальный инстанс)

- **Процесс:** порт `127.0.0.1:8000` уже слушал PID 4796: `…\.venv-tests\Scripts\python.exe -m http.server
  8000 --bind 127.0.0.1 --directory site_build/env`. Процесс не мой; я его не останавливал/не запускал.
  `site_build/env/data/l02.json` в главном HTC worktree (`C:\Users\Ivano\Desktop\Hypothesis-Testing-Course`)
  имеет тот же размер/sha `2 019 486 / 9B19E4EA…4D96A`, что и integration `site_build`.
- **HTTP:** `curl.exe` вернул 200, скачанный файл `site_out/L02-01z-tester/http_l02.json`: 2 019 486 байт,
  sha256 `9B19E4EA88C62FAA73C4DB0BE2B9DC3CB1F0908ACB1815F62EB8745E5D14D96A`; совпал с local
  `site_build/env/data/l02.json` (integration, built из `ab9a6e92`) и с main site_build.
  JSON: 128 cells, 30 slides, `frames` нет ни у одной cell. (PowerShell `Invoke-WebRequest` при чтении
  строки дал другой размер из-за перекодировки; авторитетная побайтовая проверка — `curl` + SHA256.)
- **Headless (свежий профиль, живой HTTP, viewport 1258×802):**
  - `.cell` = **125** (чтение опускает 3 пустых md; в JSON 128 — базовая норма);
  - walkthrough-боксы = **14** ровно в порядке `cell-19, cell-23, cell-40, cell-44, cell-49, cell-59,
    cell-67, cell-77, cell-85, cell-88, cell-93, cell-99, cell-103, cell-114`; у всех label «Что
    показывает вывод» и ровно **1** содержательный `<p>`;
  - `details.code-block` = **21**; `.katex-display` = **35**; overflow **ровно `cell-32`** (955/874),
    `cell-46` отсутствует; таблиц **5**; `.frames-panel`=**0**; `input[type=range]`=**0**;
    `.cell-interactive`=**2**; kernel-URL (`/api/`, ws/wss, server.json) = **[]**; HTTP-ошибок, кроме
    допустимого favicon 404, нет (`BAD_FAILURES=[]`);
  - [98] `b14-plot`: `<details class="code-block">`, summary «Код · 21 строка», изначально `open=false`;
    после раскрытия виден исходник с `def plot_effects` (collapse, не hide);
  - [111] `<img>` src `notebooks/l02/assets/l02_peeking.gif`, alt «Анимация: в A/A-тестах доля ложных
    прокрасов растёт с каждым днём подглядывания», width `100%`; [123] — 4 `<details>`; [126] — 1
    `<details>` с summary «Разбор»;
  - [108] — 2 `<img>`, [112] — 1 `<img>`; [119] в DOM — `details.code-block` «Код · 7 строк» и stdout
    «Разница групп: 1.28% … p-value SRM: 5.2e-05 -> есть SRM…»; [125] — «Код · 43 строки» и stdout с
    14749/57760/3.916/0.796/0.019/0.049/0.010/«Все проверки пройдены» (PNG у [119]/[125] в базе нет);
  - новые фразы всех слоёв (31 контроль) видны: тексты [2]/[4]/[5]/[6]/[7]/[9]/[10]/[12]/[13]/[19]/
    [23]/[40]/[44]/[49]/[59]/[67]/[77]/[99]/[103]/[114]/[116]/[121]/[122] и др.; старые удалённые
    фразы (32 контроля: «золотым ключом к успеху», «маркетинговых экспериментов», «Несмотря на то, что
    некоторые исследования 2000-х», «В сложных экосистемах», «Визуально разница…», «Кол-во анализов»,
    «Лучше всего для», «+10±5М», «линеаризация», «Компьютерная безопасность», «Фильтрация спама»,
    `707816`, `habr.com`, `n > 30`, «лечения», «холестерин», «Адекватный объём выборки», «Пунктир между
    точками — только ориентир для глаза», «Общий пайплайн:», «Эмпирическое α отличается», «занятие 09»,
    «занятие 11», «занятие 12», «Курс II», `medium.com`, «раздел „Несоблюдение…“» и др.) отсутствуют.
    `занятие 04` встречается только как легитимная ссылка в protected [31] (`gM_Ap0KwRdda`), не в [30];
    «Проверка корректности критерия» — только как ATX [100], в [101] её нет.
- **`LECTORIA_CHECK: OK`.**

## 4. Синхронизация трёх репозиториев (R4–R6)

Проверено чтением через `git -C` и `Get-FileHash`; main/Teacher/student не изменялись мной.

| Репозиторий | main HEAD | worktree/ветка | lecture.ipynb sha256 | diff родителя |
|---|---|---|---|---|
| HTC | `ab9a6e9239db62b1e29360190899a0adf7162cbe` (integration HEAD; см. оговорку о движении main) | `.course-tools/work/l02-01-integration`, `l02-01-integration` | `076E8771C8FCA518BD659E4F9D1D95E69FFB60051C249D2F60D6C9C76932F08D` | — |
| Teacher Version | `6b89ded5a6adffe0e5f6babe41bf6c8b2e407b06` | `.course-tools/work/teacher` (`main`), sync `.course-tools/work/l02-01-teacher` (`l02-01-sync`) | `076E8771…F08D` | `M lectures/02…/lecture.ipynb` — **только один файл**; parent `ee530a6…` |
| Student AITH-2027 | `e8468e098a54e5f368f62c2d5d9824ac77743acea02e1debf664c9cc8456dd63` | `.course-tools/work/student` (`main`), sync `.course-tools/work/l02-01-student` (`l02-01-sync`) | `076E8771…F08D` | `M lectures/02…/lecture.ipynb` — **только один файл**; parent `e5b40db…` |

- Teacher sync commit: `6b89ded5…` (`L02-01z: синхронизация лекции 02 (STYLE-01)`), parent `ee530a6…`;
  student sync commit: `e8468e09…`, parent `e5b40db…`.
- `git status --porcelain` пуст в main HTC (на момент проверки; HTC main уже `2190b010`), в Teacher main и
  student main; Teacher/student `main` = sync-коммит (ff-only); в каждом diff от родителя — ровно один
  `lectures/02…/lecture.ipynb`, никаких teacher-only/student-лишних файлов.
- Push не выполнялся ни в одном репозитории; внешние инстансы Lectoria не проверялись. **R4–R6 — локально
  выполнены.**

## 5. Baseline vs new: что падает и почему

### 5.1. Падения на интегрированном HEAD `ab9a6e92`

| Набор | Результат HEAD | Имена/причина |
|---|---|---|
| L02_01a–h | 41 passed | зелёный |
| L02 + P1_04/05/07_lecture | 52 passed | зелёный |
| P1 guards (6 файлов) | 36 passed | зелёный |
| AI-core | 16 passed, 1 failed | `test_inv_1_core_bytes_equal_base`: 03 (5 ячеек), 06 (1), 07 (1) source вне чисел относительно старого PIN |
| P1_06 | 13 passed, 3 failed | cells_registry (`03`), reading_model (`l03`), practices_untouched (practice-kit p2..p7 и др.) |
| L01 fast (6 файлов) | 44 passed, 15 failed | L01_03 ×8 (cell36/layout, 4 темы×2), L01_04 ×1, L01_06 ×2, L01_07 ×2, L01_08 ×1, L01_09 ×1 — pin на env/build.py/старые счётчики |
| ENV58/ENV06/ENV57c | 25 passed, 3 failed | ENV58 execution_count `l02-peeking-pvalue`; ENV06 `test_ENV22_solution_head`; ENV57c render.js/dupNote |
| V1 (not slow, not corpus_total) | 25 passed, 2 failed | alt/rasters и detectors (П6) |
| V2/V3/V5/B22 | 118 passed, 4 failed | V3 исторический B03; V5 B07c на head; B22 named/mutants (родитель B07c, README17 `Время (ч)`) |
| ENV01E | 1 failed | только чужой `.github/workflows/publish_versions.yml` (F7) |
| build / env-check | rc 0 | 24/503; 24/24 ok |

### 5.2. Воспроизведение на базе main `a67de6f4` до merge (detached worktree)

| Набор | Результат baseline `a67de6f4` | Сопоставление с HEAD |
|---|---|---|
| AI-core (без longpaths) | 12 passed, 5 failed; 4 из них — `RuntimeError: git show … Filename too long`, одно — тот же `test_inv_1_core_bytes_equal_base` | 5 failed — среда длинного пути; см. ниже |
| AI-core (`GIT_CONFIG core.longpaths=true`) | **16 passed, 1 failed** — тот же `test_inv_1_core_bytes_equal_base` и те же 03/06/07 | **идентично HEAD 16/1** |
| P1_06 fast | 13 passed, 3 failed — те же три имени | идентично HEAD 13/3 |
| L01 fast | 44 passed, 15 failed — те же 15 имён | идентично HEAD 44/15 |
| ENV58+ENV06+ENV57c | 25 passed, 3 failed — те же имена | идентично HEAD 25/3 |
| V1 (короткий basetemp) | 25 passed, 2 failed — те же имена alt/detectors | идентично HEAD 25/2 |
| V5 `test_inv_5_test_b07c_green_on_head` | 1 failed, 4.76 с — то же падение B07c/ячейка 21 | идентично HEAD (V5 failed) |
| B22 `test_inv_7_a` + `test_inv_7_b` | 2 failed, 510.86 с — те же B07c/README17 | идентично HEAD (оба failed) |

**Вывод:** на интегрированном HEAD нет падений, которых не было бы на `a67de6f4`; L02-регрессий и
ослаблений не выявлено. Отдельно: AI-core `12 passed/5 failed` из baseline-сводки — следствие запуска
без `core.longpaths` (4 `RuntimeError` на длинных путях git show), а не 5 независимых смысловых
дефектов; при одинаковой конфигурации baseline и HEAD дают одинаковый 1 смысловой fail. V5/B22 в
списке baseline спеки z не были перечислены, но фактически падают уже на `a67de6f4`; это долг main
(B07c/README17), не L02.

## 6. STYLE-01: применимость и итог по слоям

Слои a–h покрывают все MUST-группы STYLE-01 в границах задачи (ST-01/02 — тексты для практика без
служебных отсылок; ST-03/17 — числа из кода/numcheck; ST-04–07/09 — verdict-боксы 14 шт. и смысл, не
пересказ; ST-08/13/15 — метки/формулы/обозначения; ST-11 — пайплайн [91] 3 шага + вложенность; ST-16–18
— FPR/мощность/MDE; ST-21 — таблица [25] 4×5 с `• `/`<br>`; ST-24/26 — видимый код, `[98]` collapse,
2 интерактива; ST-27/28 — связность/кейс; ST-29 — три репозитория и Lectoria; ST-30/31 — тесты/реестры
без ослабления, исключения зафиксированы). Остальные ST-критерии либо н/п (таблицы методов L01-типа,
кадры L01), либо SHOULD; отдельных содержательных дефектов при проверке не найдено. Тесты всех слоёв
зелёные; 14 боксов/21 code-block/35 katex/overflow cell-32/5 таблиц/2 интерактива подтверждены на
живом headless. Окончательную приёмку STYLE-01 делают оркестратор/владелец по MUST/SHOULD.

## 7. Ограничения и что осталось непроверенным

- **HTC main `2190b010`** (появился во время проверки после `ab9a6e92`) не перепрогонялся; проверенный
  HEAD — `ab9a6e92`. Дельта `ab9a6e92..2190b010` не затрагивает `lecture.ipynb` лекции 02, L02-реестры,
  `tests/test_L02_*`; затронуты bank, docs, env/schema_convert, practice-kit/kit/export, тесты B03/B13/
  ENV/AI и др. Решение о переносе/повторном прогоне — за оркестратором.
- Slow L02/fresh-ноутбука не запускались: в целевом наборе z L02 slow-тестов нет, а z не переписывает
  outputs. Slow L01/P1 не запускались. B22/V5/V3 запускались полностью, но заняли ~8.7 мин (B22
  named/mutants — самые долгие).
- Lectoria — только существующий локальный инстанс `127.0.0.1:8000` (PID 4796); внешние инстансы,
  push и деплой не проверялись. Свой сервер не запускался/не останавливался.
- `reports/acceptance-L02-01z.md` и `reports/orchestrator-L02-01z.md` отсутствовали на момент проверки,
  хотя `docs/PROGRESS.md`/`IMPROVEMENT-BACKLOG.md` уже содержали PASS/done; оркестратору необходимо
  подписать/исправить статусы и закрыть этот разрыв.
- `tests/test_P1_09_teacher.py` отсутствует в репозитории; запущен существующий `tests/test_P1_09_tools.py`
  и `P1_05_teacher`/`P1_07_teacher` (36 passed).
- Временный baseline worktree `site_out/L02-01z-tester/base-a67` удалён; `site_out`/логи не коммитятся.
  Тесты/производство/спеки/реестры тестер не менял; коммит — только этот отчёт.

## 8. Рекомендация

**Рекомендую принять L02-01 по существу** (содержание, тесты L02, сборка, Lectoria, синхронизация,
реестры — в порядке; новых падений нет), **при условии, что оркестратор:**
1. зафиксирует решение по движению HTC main `ab9a6e92 → 2190b010` (достаточно ли отсутствия L02-изменений
   или нужен перенос интеграции/повтор проверок);
2. подпишет/создаст `reports/acceptance-L02-01z.md` и `reports/orchestrator-L02-01z.md` и приведёт
   статусы docs/PROGRESS/бэклога в соответствие с фактическим моментом PASS (сейчас они уже объявляют PASS);
3. учтёт baseline-долг main: AI-core 1 смысловой fail (03/06/07 vs PIN) + 4 env-ошибки longpath без
   longpaths, P1_06 3, L01 fast 15, ENV 3, V1 2, V3/V5/B22 4, F7 workflow — не L02-регрессии;
4. подтвердит ограничения: slow L02 не запускался, Lectoria только локальная, push не было.

Это **рекомендация тестера, не окончательный PASS**; окончательное решение — за оркестратором GLM 5.4.
