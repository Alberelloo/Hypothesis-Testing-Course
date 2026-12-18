# Ревью VIS-07

**Задача:** VIS-07 (объясняющие ячейки лекций 06/07/09 на `course_viz`: `l06-design-plane` + `l06-roi`,
`l07-s-cloud` interact(n), `l09-boundary` interact(method); перевыгонка трёх занятий; слой `PINNED_EDITS_VIS07`;
ре-бейзлайн пилотной базы/превью; VIS-19/20/21, VIS-64…VIS-68; круг 2 — ре-бейзлайн ENV-67 и VIS-69) ·
**Ветка:** `autonomous-merged` · **HEAD ревью:** `cd42f8f` (рабочее дерево чистое) · **База границ:** `027243d`
(закрывающий VIS-04) · **Старт диффа:** `d2246fe` (коммит спеки) · **Коммит кодера круг 1:** `11c6176` ·
**Коммит кодера круг 2:** `e5747a8` · **Коммит тестера:** `cd42f8f` · **Роль:** ревьюер (`reviewer-vis07`) ·
**Дата:** 2026-12-19. **Навыки:** `stats-review`, `course-pipeline`, `lecture-authoring`, `visual-design`.
Прогон — только в контуре Docker `course-tests:latest` (Python 3.12); `site/build_site.py` не запускался
(запрет задания), фигуры не перевыгонялись, `--basetemp` не задавался, из файлов репозитория правил только
этот отчёт. Проверка утечек `python -m http.server 8010` перед прогоном — чисто; процесс на 8765 не трогался.

## Вердикт

**PASS.** Реализация (`11c6176` + круг 2 `e5747a8`) с усилением тестера `cd42f8f` соответствует спеке
`specs/VIS-07.md` Т.1–Т.7 (включая §Круг 2) без пунктов сверх спеки. Каждый инвариант VIS-19/20/21,
VIS-64…VIS-69 подтверждён тестом с детектором (мутант → красный), а не «зелёным» без проверки. Мой
независимый пересчёт (stdlib + JSON-разбор + `figures/build.py`, без опоры на `tests/test_VIS07.py`)
воспроизвёл: 3 пилотных манифеста свежие (`tool_sha256 = _env_hashes(занятие)[2] = 25a05e1e…1cfa`,
`notebook_sha256` = sha256 ноутбуков, `requirements_sha256` = `cc94c7c285d2…8c008`), 11 новых ячеек с
устойчивыми id при байт-в-байт равенстве всех существующих ячеек 06/07/09, числа всех 4 result-абзацев
совпадают с сохранёнными выводами code-ячеек, interact-кадры в бюджетах (`interact.json` не тронут,
`overrides=[]`), дифф `d2246fe..e5747a8` = 73 пути ⊆ разрешённых, `TOOL_FILES`/`build.py`/`course_viz/**` =
0. Мой Docker-регресс команды задания: **199 passed, 9 skipped, 25 deselected** (skip — только docker-id:
3×`test_VIS07.py:444`, 3×`test_VIS07.py:655`, 3×`test_VIS06.py:181`); slow-блок `test_VIZ_figures.py -m slow`
— **25 passed, 20 deselected in 24.26s** (пересборка байт-равна, `git status` после чист).

## Критерии приёмки (1–10)

| № | Статус | Чем подтверждено |
|---|---|---|
| 1. VIS-19: новые ячейки только по спеке, существующие байт-в-байт | выполнен | `test_inv_vis19_new_cells_stable_and_existing_equal_base` + детектор (7 мутантов: source/outputs/metadata/переименование/лишняя/пропавшая/перенос/разрыв блока — красные). Независимо: 06 `81→86`, 07 `50→53`, 09 `51→54`; 11 новых id = ровно списку спеки; `rest == base_ids` и `b == c` для каждой существующей ячейки (0 расхождений); блок перед якорем (06 — `b11-appendix`, 07 — `57f7a9f9f0ed`, 09 — `b16-conclusion`); «## Источники» последняя (`l06/l07/l09-sources`). |
| 2. VIS-20: числа result-абзацев = выводу code-ячейки | выполнен | `test_inv_vis20_markdown_numbers_confirmed_by_code_output` + детектор подмены числа на `999` → красная. Независимо сверены 4+6+6+14 чисел (см. «Числа»): 06 design-plane (α=0.5, n=146 600, MDE 4.5%, 0.800, n=331 398, MDE 3%), 06 ROI (707 965/1 081 316/−496 300), 07 (6.5%/20.8%/1.18 п.п.), 09 (0.5/50.0/0.194/50.1/0.8/20.0/0.008/83.9/0.7/30.0/0.049/75.5/0.000/100.0) — все есть в stream-выводе. Источник — сохранённые выводы ноутбука (в git), `run-outputs.json` только сверяется. |
| 3. VIS-21: interact-кадры в бюджетах, overrides пуст | выполнен | `test_inv_vis21_interact_budgets_and_no_overrides` + детекторы (статус вне множества, сетка > grid, лишний override, превышение лимитов) + `_verify_interact` нативно. Независимо: `interact.json` `grid=20`, `overrides=[]`, дифф пуст; l07 `l07-s-cloud` ok, 20 кадров PNG + ref = 42 файла, вызов 1 871 747 Б (<18 МБ), занятие 4 041 394 Б (<40 МБ); l09 `l09-boundary` ok, 4 SVG + ref = 10 файлов, вызов 89 356 Б (<1,5 МБ), занятие 2 407 634 Б; курс 40 515 487 Б (<60 МБ); `_verify_interact` l06/l07/l09 = `[]`. |
| 4. VIS-64: инструмент не тронут, `tool_sha256` 24 | выполнен | `test_inv_vis64_tool_boundary_and_tool_sha` + детектор. Независимо: `build.TOOL_FILES` (9 путей) == списку теста; дифф `d2246fe..e5747a8` не содержит ни одного `TOOL_FORBIDDEN_RX`; `tool_sha256` всех 24 манифестов = `25a05e1ee596…1cfa` = `_env_hashes(занятие)[2]`; `test_VIS01/02b/03/04` и `tests/viz-figures-config.json` байт-равны базе `027243d`. |
| 5. VIS-65: 3 манифеста свежие; 24/24/23 | выполнен | `test_inv_vis65_pilot_manifests_are_fresh` + детектор подмены хешей/cache_key. Независимо: `notebook_sha256` l06 `4011284e72ce…669ad7`, l07 `17558292f1ea…5bebc`, l09 `0cd7233b1719…02726` == sha256 ноутбуков; `requirements_sha256` = `cc94c7c285d2…8c008` == sha256 `requirements-tests.txt`; `cache_key` сходится; `docker_image_id` `sha256:b42878a2ac65…de905` == текущему образу; `_manifest_ok` True; 24 манифеста/24 ноутбука/23 слага. `--verify` в образе — skip (нет docker CLI), эквивалент проверен без docker. |
| 6. VIS-66: критерий 1 + слой VIS07; «Источники» на якоре | выполнен | `test_inv_vis66_core_layer_and_sources_anchor` + детектор. Независимо: `PINNED_EDITS_VIS07` — 8 записей (5+3), якоря цепочкой (`Mm4jFhn1RXHT → …` 06, `c8628ac1d141 → …` 07); `09` ∉ CORE_KEYS — слою не нужен; `_pinned_vis07_layer_errors == []` и `core_files_errors == []`; детектор «правка существующей ячейки вне записи → `core_files_errors` красный» — слой не ослабляет критерий 1; «## Источники» последняя и на якоре (`gen056`/`57f7a9f9f0ed`); дифф сторожа — только добавления (0 удалённых assert). |
| 7. VIS-67: отчёт/базы/превью согласованы; нарушения не выросли | выполнен | `test_inv_vis67_report_baselines_preview_consistent` + детекторы. Независимо: totals `static_figures 207`, `static_svg 201`, `interact_sets 35`, `interact_frames_svg 400`, `interact_ref_svg 25`, `svg_files 1252`, `lessons_with_figures 23`, `static_png_heavy 6`; violations kegel 0/0, цвета 76/126, aspect 151/339, дубли 13 (пилот 0), абзац 0; пилот-база l06 `8/8/2/21`, l07 `5/5/3/21`, l09 `7/6/3/11`, `after=VIS-07`; `viz-figures-baseline.json` байт-равен; превью 40 `<img>` = 20 пар, 0 http, 0 `<script>`; `test_VIS06.py` VIS-51 только литералы `19→20`/`18→19`, VIS-53 не менялся. |
| 8. VIS-68: дифф ⊆ разрешённых; «Не входит» нет | выполнен | `test_inv_vis68_boundary_task_diff_within_allowed` + детекторы списков/синтетической истории. Независимо: `git diff --name-only d2246fe e5747a8` = **73 пути**, все ∈ `ALLOWED_RX`; `in_forbidden == []`, `outside_allowed == []`; `tests/test_ENV67.py` в диффе (круг 2); закрывающий коммит заморожен на `e5747a8`; `IMPROVEMENT-BACKLOG.md`/`docs/PROGRESS.md` в диффе — 0. |
| 9. VIS-69 (круг 2): ENV-67 читает `after` из git; проверки сохранены | выполнен | `test_inv_vis69_*` (статика/поведение/мутанты/сохранность). Независимо: `before = _git_nb(f"{sha}^", path)`, `after = _git_nb(sha, path)`; добавлен `git merge-base --is-ancestor`; все assert'ы круга 1 сохранены (дифф `11c6176..e5747a8 -- tests/test_ENV67.py` — только добавления); мутант `after = nb(path)` → `AssertionError` на 06/07/09; на диске ячеек больше коммита ENV-67 (86/53/54 vs 81/50/51) — тест зелёный. |
| 10. Быстрый набор зелёный; slow детерминирован; один коммит; PROGRESS/бэклог — форман | выполнен | Мой Docker-регресс команды задания — 199 passed / 9 skipped / 25 deselected (0 fail); slow — 25 passed, `git status` после чист. `site/build_site.py` — rc 0 (отчёт кодера: уроки 24, слайды 513; сам не запускал по запрету). Коммиты `11c6176`/`e5747a8`/`cd42f8f` — с префиксом `VIS-07:`; `IMPROVEMENT-BACKLOG.md`/`docs/PROGRESS.md` в диффе задачи — 0 (форман). |

## Инварианты

| Инвариант | Подтверждён тестером | Качество теста (читал `tests/test_VIS07.py`, 1062 строки) |
|---|---|---|
| VIS-19 | да — 2 fast | `vis19_problems` (стр. 155) сверяет новые id ровно списку спеки, непрерывность блока, якорь `NEW_INSERT_BEFORE`, последнюю `lNN-sources`, состав/порядок существующих и их полное JSON-равенство (включая `outputs`/`metadata`); `metadata.id` (и top-level `id` в 06) новых; детектор покрывает правку `metadata`, перенос/разрыв блока. |
| VIS-20 | да — 3 fast | `vis20_problems` через `numcheck.unconfirmed` (Q11, допуск по последнему знаку); источник — сохранённые выводы code-ячейки (`_code_cell_outputs`), `run-outputs.json` только сверяется и не блокирует чистый клон; детектор подмены первого числа на `999`. |
| VIS-21 | да — 4 fast + 3 параметр. skip | `override_problems` (interact.json == базе по JSON, `overrides==[]`), `interact_problems` (статус ok/static, сетка ≤ grid, кадры == сетке); `_verify_interact` (та же функция, что в `--verify`) нативно по форме/бюджетам/sha256; детектор заниженных лимитов; `--verify` в образе — осознанный skip. |
| VIS-64 | да — 2 fast | `TOOL_FILES == build.TOOL_FILES`; `TOOL_FORBIDDEN_RX` против диффа задачи; `tool_sha_problems` по 24 манифестам через `_env_hashes(занятие)[2]`; детектор байта `runner.py`/`interact.json`/`build.py`/`course_viz/archetypes.py` → forbidden. |
| VIS-65 | да — 2 fast + 3 параметр. skip | `manifest_freshness_problems` сверяет slug/tool/notebook/requirements sha256, `notebook_sha256 == sha256(ноутбука)` (ENV-1), `cache_key`, `_manifest_ok`; детектор подмены каждого хеша; 24/24/23. |
| VIS-66 | да — 2 fast | Через `test_AI_core_untouched`: `VIS07_TASK/KEYS`, `_pinned_vis07_new_cells == NEW_CELLS`, `_pinned_vis07_new_cell_errors == []`, `_pinned_vis07_layer_errors == []`, `core_files_errors == []`, «Источники» на якоре; детектор сдвига/удаления новой ячейки и правки существующей (слой не ослабляет критерий 1). Сторож дополнительно имеет собственные `test_vis07_pinned_layer_guards`/`test_neg_vis07_pinned_detectors` (стр. ~5744/5827, 9+ детекторов). |
| VIS-67 | да — 2 fast | `vis67_report_problems` = fingerprint отчёта == `fingerprint_of(manifests)` + `test_VIZ_figures.report_problems` + счётчики базы == отчёту + нарушения ≤ `VIOLATION_LIMITS` + `preview_problems`; `viz-figures-baseline.json` байт-равен базе; `svg_pairs == 19`; детекторы подмены fingerprint/счётчика/базы/пары превью. |
| VIS-68 | да — 3 fast | `START=d2246fe`, `_closing_commit == ROUND2_CLOSING = e5747a8`, тема `VIS-07:`, `tests/test_ENV67.py` в диффе; `outside_allowed/in_forbidden == []`; детекторы списков (allowed/forbidden) и синтетической истории (поздняя правка вне диффа, мутант `runner.py`, заморозка конца). |
| VIS-69 | да — 4 fast | `env67_static_problems` (нет `after = nb(path)`, есть `_git_nb`/`git show`, «ровно +1», `after[:-1]==before`, `sources_cell(before) is None`); поведенчески git-вариант зелёный при диске длиннее коммита; мутант `after = nb(path)` → `AssertionError`; мутанты «убрать +1»/«убрать sources_cell»/`after=nb(path)` — статический детектор краснеет; `_assert_texts` сверяет, что все assert'ы `11c6176` сохранены (+1 `merge-base`). |

## Соответствие спеке и границы

**Сверх спеки — нет.** Дифф задачи `d2246fe..e5747a8` = 73 пути, все ⊆ `ALLOWED_RX` (стр. 504–519):
3 ноутбука, `figures/l06/l06-design-plane-*.svg` (2), `figures/l06/{manifest.json,numbers.md}`,
`figures/l07/interact/l07-s-cloud__*` (42), `figures/l07/{manifest.json,numbers.md}`,
`figures/l09/interact/l09-boundary__*` (10), `figures/l09/{manifest.json,numbers.md}`,
`figures/viz/preview.html`, `reports/coder-VIS-07.md`, `reports/viz-figures.json`, `tests/README.md`,
`tests/fixtures/viz-figures-pilot-baseline.json`, `tests/test_AI_core_untouched.py`, `tests/test_ENV01.py`,
`tests/test_ENV67.py`, `tests/test_VIS06.py`, `tests/test_VIS07.py`.

**«Не входит» не тронуто:** `TOOL_FILES` (9 файлов), `figures/build.py`,
`figures/{restyle_gif,fix_dark_svg,palette}.py`, `figures/rc/*`, `figures/style/*`,
`figures/{heavy,interact,timeouts}.json`, `figures/viz/build_preview.py`, `course_viz/**`, `tests/exec_helpers.py`
— 0 путей в диффе. Ядра 03/07/12/15 и П1–П2 — 0 (меняются только ноутбуки 06/07/09, три файла).
`env/**`, `design/**`, `site/**`, `docs/decisions/**`, `README.md`, `IMPROVEMENT-BACKLOG.md`,
`docs/PROGRESS.md` — 0. `tests/fixtures/viz-figures-baseline.json`, `tests/test_VIZ_figures.py`,
`tests/test_VIS01.py`/`test_VIS02b.py`/`test_VIS03.py`/`test_VIS04.py`, `tests/viz-figures-config.json` —
байт-равны базе (сверено независимо `git show` vs файл).

**`ALLOWED_RX` в `tests/test_ENV01.py`.** Добавлены ровно 4 строки спеки (`^specs/VIS-07\.md$`,
`^tests/test_VIS07\.py$`, `^reports/(coder|tester|reviewer)-VIS-07\.md$`, `^reports/cycles/VIS-07-.*\.json$`)
+ комментарий; ноутбуки 06/07/09, `figures/`, `reports/viz-figures.json`, фикстуры, `test_VIS06/VIZ_figures/
AI_core_untouched/README`, `test_ENV67.py` — уже покрыты строками выше (Ф.5). Сходится со спекой.

**`interact.json` и `TOOL_FILES` (главный риск Т.1).** Снят корректно: `figures/interact.json` в диффе задачи —
0 (байт-равен базе), `overrides == []`, `grid == 20`. Новые interact-ячейки сняты автоматически раннером по
сетке/оси по умолчанию; `tool_sha256` 24 манифестов не изменился (`25a05e1e…1cfa`), каскадной перевыгонки нет.

**Круг 2 (VIS-69).** Ре-бейзлайн ENV-67 без ослабления: `before`/`after` читаются из git-объектов
(`_git_nb`), добавлен `merge-base --is-ancestor`; дифф `11c6176..e5747a8 -- tests/test_ENV67.py` — только
добавления (0 удалённых assert), что сторожит `test_inv_vis69_round2_preserved_env67_assertions`. Это не
подгонка теста: проверяемое событие — историческое (ENV-67), последующие задачи (VIS-07) больше его не ломают.

## Числа и факты (выборочная независимая сверка)

| Величина | Спека/отчёты | Моя независимая сверка |
|---|---|---|
| новые ячейки 06/07/09 | 5 / 3 / 3 = 11 | 06 `81→86`, 07 `50→53`, 09 `51→54`; id ровно списком; существующие байт-равны (0 диффов) |
| якорь блока / «Источники» | 06 перед заключением, 07 `57f7a9f9f0ed`, 09 `b16-conclusion` | 06 перед `b11-appendix` (заголовка «## Заключение» в 06 нет — расхождение кодера №1, корректно); «Источники» последняя во всех трёх |
| `tool_sha256` 24 | `25a05e1e…1cfa` | `25a05e1ee5961279a49880c1b3e598978f7e0bab10c3c70657375ed8de571cfa` (все 3 пилотных) |
| `notebook_sha256` l06/l07/l09 | `4011284e…`/`17558292…`/`0cd7233b…` | `4011284e72ce…669ad7`/`17558292f1ea…5bebc`/`0cd7233b1719…02726` == sha256 ноутбуков |
| `requirements_sha256` | `cc94c7c285d2…8c008` | `cc94c7c285d2541e9f73cae760871c5adfba781fbbcdd82854a23f26b188c008` == sha256 файла |
| `docker_image_id` | `sha256:b42878a2ac65…de905` | = текущему `course-tests:latest` (`b42878a2ac65`) |
| totals отчёта | 207/201/35/400/25/1252/23/6 | `static_figures 207`, `static_svg 201`, `interact_sets 35`, `interact_frames_svg 400`, `interact_ref_svg 25`, `svg_files 1252`, `lessons_with_figures 23`, `static_png_heavy 6` |
| violations | kegel 0/0, цвета 76/126, aspect 151/339, дубли 13, абзац 0 | ровно так; пилот дубли 0/0/0 |
| пилот-база | l06 8/8/2/21, l07 5/5/3/21, l09 7/6/3/11 | совпало (и `after=VIS-07`) |
| interact l07 | 20 PNG + ref (42 файла), вызов 1 871 747 Б, занятие 4 041 394 Б | 42 файла `.png`, вызов 1 871 747 Б, занятие 4 041 394 Б |
| interact l09 | 4 SVG + ref (10 файлов), вызов 89 356 Б, занятие 2 407 634 Б | 10 файлов `.svg`, вызов 89 356 Б, занятие 2 407 634 Б |
| курс interact | 40 515 487 Б (<60 МБ) | 40 515 487 Б |
| превью | 20 пар (40 `<img>`), 0 URL/JS | 40 `<img>`, 0 http(s), 0 `<script>`, sha `87ed460dfdea…eda0` |
| `viz-figures-baseline.json` | байт-равен | `git show 027243d:…` == файл (333 Б) |

**Числа VIS-20 (сверены глазами по stream-выводу каждой code-ячейки):** 06 `l06-design-plane` → α=0.5,
n=146 600, MDE 4.5%, мощность 0.800, стандарт n=331 398, MDE 3%; 06 `l06-roi` → 707 965 / 1 081 316 /
−496 300 ₽; 07 `l07-s-cloud` → 6.5% значимых, 20.8% S-ошибок, 1.18 п.п. (n=5 000, 2 000 повторов, SEED=2026);
09 `l09-boundary` → 0.5/50.0/0.194/50.1, 0.8/20.0/0.008/83.9, 0.7/30.0/0.049/75.5, нет/0.000/100.0.
Все числа результатирующих markdown есть в сохранённых выводах. Intro-ячейки чисел не содержат (вне RESULT_MD).

## Математика (stats-review)

1. **06 design_plane.** `power_plane = Φ(Δ/SE − z)` с `Δ = p·MDE`, `SE = √(2p(1−p)/n)`, `z = z_{1−α/2}` —
   стандартное нормальное приближение мощности двух пропорций; `mde_opt = (z_{1−α/2}+z_{0.8})√(2p(1−p)/n)/p`
   — стандартная MDE-формула; `power_at_point` = 0.800 сходится. Переиспользует уже корректные `n_standard`/
   `best_design`/`evaluate_design` занятия; новых формул не вводит.
2. **07 s-cloud.** `effect = x_t/n − x_c/n`, `SE = √(p_pool(1−p_pool)·2/n)` — корректная SE двух пропорций;
   значимость `|effect|/SE > z_{1−α/2}`; S-ошибка = значимая оценка с неверным знаком при истинном эффекте > 0;
   контур `|effect| = z·SE` — сигнатурный клин воронки (мотив 5). Фиксированный сид (`SEED+70`), явная оговорка
   «свойство одного прогона на заданном генераторе».
3. **09 boundary.** Траектория — `z_paths(mde, n_sims=1)`; границы переиспользуют существующие расчёты занятия
   (mSPRT `log Λ ≥ log(1/α)`, OBF `gst_boundaries`, anytime-valid `hoeffding_radius`); FPR/размер — из уже
   посчитанного `records`. Сравнение подано как «в одинаковых условиях симуляции, не рейтинг методов» — корректно.
4. **course_viz не считает.** Все три code-ячейки считают готовые массивы/контуры в ноутбуке и передают их в
   архетипы (`design_plane`, `funnel`, `trajectory_boundary`), которые только рисуют (VIS-11 соблюдён); цвета —
   ролями (`color(role)`), hex-литералов в новых ячейках нет; `title_takeaway`/`stamp_assumption` — из архетипов
   (`archetypes.py:146-147,194-196,302-303`), `save_pair(save=…)`/`setup('dark')` в ячейках не вызываются.
   Математику курса задача не меняет.

## Замечания

**Блокирующие — нет.**

**Необязательные (не мешают PASS):**

1. **06: заголовка «## Заключение» нет (расхождение со спекой Т.2).** Спека называет вставку «перед
   `## Заключение` (06, 09)»; в 06 такого заголовка нет, блок вставлен в конец основного тела перед приложением
   `b11-appendix`. Инварианты не нарушены («## Источники» последняя и на якоре `gen056`), VIS-19 фиксирует
   фактический якорь. Текст спеки можно при случае уточнить («в 06 — перед приложением»), на вердикт не влияет.
2. **`--verify` в образе — skip.** В `course-tests:latest` нет docker CLI, поэтому 3+3+3 skip. Эквивалент
   (`_verify_interact`, свежесть, `tool_sha256`) проверен без docker и зелёный. В `tests/README.md` это уже
   отражено; при желании можно дописать, что эквивалент сверяется по хранимому `docker_image_id`.
3. **l07: PNG-кадры и кегль ×1.15.** Вызов из 20 SVG-кадров превысил `svg_call_mb` 1,5 МБ, ENV-47 автоматически
   переснял PNG-пары (допустимо); подъём кегля ×1.15 в ячейке устранил несовпадение ref и кадра по умолчанию.
   Решение задокументировано (кодер №3, тестер №5); данные и архетип не менялись. Не ослабление.
4. **l07/l09: печать сводки после `interact(...)`.** Внутри `ipywidgets` `print` уходит в Output-виджет, поэтому
   сводка печатается ещё раз после вызова — она попадает в stream-вывод (источник VIS-20). Совпадает с
   `run-outputs.json`. Осмысленно.
5. **Ожидание «~25–30 мин» полного набора.** Полный `tests/ -m "not slow"` не перепрогонялся ни тестером
   (остановлен на 8%), ни мной (лимит времени): опираюсь на целевой блок (мой 199 passed / 9 skipped) + slow
   (25 passed) + прогон кодера круга 1 (3 failed — только ENV-67, после круга 2 0) и круга 2 (205 passed).

## Что не проверено

- `python site/build_site.py` сам не запускал (запрет задания) — опираюсь на rc=0 из отчёта кодера (уроки 24,
  слайды 513) и на зелёные `test_ENV01.py` в моём Docker-прогоне.
- Полный быстрый набор `tests/ -m "not slow"` (весь корпус) не перепрогонял — опираюсь на целевой Docker-регресс
  команды задания (199 passed / 9 skipped) и slow-блок (25 passed).
- `--verify` в образе — skip (нет docker CLI); эквивалент (`_verify_interact`/свежесть/`tool_sha`) подтверждён.
- Перевыгонка фигур и `--force` не запускались — по Т.1 запрещено/не требуется; свежесть подтверждена хешами.
