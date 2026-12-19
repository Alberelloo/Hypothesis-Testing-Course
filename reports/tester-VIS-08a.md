# Тест-отчёт VIS-08a

**Задача:** VIS-08a (раскатка дизайн-системы на пакет 01/02/04/05: `interact`→архетипы, снятие дублей ENV-179,
GIF→кадры, base64→`assets/`, перекраска D4, перевыгонка, слой `PINNED_EDITS_VIS08A`, VIS-89…VIS-99) ·
**Спека:** `specs/VIS-08.md` (Т.1–Т.11; решение формана 2026-12-19 по 02: `E2tV7JY0ibGs` остаётся) ·
**Роль:** тестер (`tester-vis08a`) · **Ветка:** `autonomous-merged` · **HEAD кодера:** `9cd68b7`
(реализация VIS-08a; учётный коммит формана `9114b3f` — бэклог/PROGRESS — в дифф задачи не входит) ·
**База границ (PRE):** `ccd0c6f` · **Дата:** 2026-12-19.
**Окружение:** Docker `course-tests:latest` — все pytest-прогоны; нативно `.venv-tests` — только
вспомогательные сверки (хеши, JSON, `build_site.py`, `build_tokens.py --check`). Ничего не устанавливалось,
фигуры не перевыгонялись, `--basetemp` не задавался.

## Сводка

- **Инварианты VIS-89, VIS-90, VIS-91, VIS-92, VIS-93, VIS-94, VIS-95, VIS-96, VIS-97, VIS-98, VIS-99 — все PASS.
  Итог: ALL_PASS.**
- `tests/test_VIS08a.py`: **26 тест-функций** (в Docker-самопрогоне: `25 passed, 1 skipped in 67.11s`; skip — только
  `build.py --verify` без docker, `tests/test_VIS08a.py:720`). Тестер добавил 3 функции и усилил проверки/детекторы
  (см. «Изменения тестера»).
- Прогон (a), Docker, 16 файлов: **`6 failed, 427 passed, 18 skipped, 30 deselected in 2031.97s (0:33:51)`**.
  Все 6 падений — вне границ VIS-08a и зарегистрированы в **VIS-13**: `tests/test_VIS09c.py` — 3
  (VIS-79 ×2, VIS-82), `tests/test_ENV58.py` — 3 (ENV-178 ×2, ENV-58-2). `test_VIS08a.py` и стражи —
  зелёные, кроме этих 6.
- Прогон (b), после коммита тестера на чистом дереве: `128 passed, 1 skipped in 1332.48s (0:22:12)` (EXIT=0;
  skip — `build.py --verify` без docker).
- Прогон (c), нативно после Docker: `site/build_site.py` — rc 0 (`env: lessons 24, slides 513`),
  `design/build_tokens.py --check` — rc 0 (`design/tokens.json: OK`).
- Дополнительно (вне списка (a)): `tests/test_ENV67.py` в Docker — `36 passed in 50.75s` (VIS-97).
- Утечек `python -m http.server 8010` не обнаружено (проверка `Get-CimInstance Win32_Process` до прогонов:
  только процессы `http.server 8765`; их не трогали).
- Реализация (ноутбуки, `figures/**`, `reports/viz-figures.json`, фикстуры, `tests/test_AI_core_untouched.py`,
  `tests/test_VIS06.py`, `tests/test_V1.py`, `tests/test_ENV01.py`, `specs/**`, ADR, бэклог, PROGRESS)
  не правилась. Тестер правил только `tests/test_VIS08a.py`, `tests/README.md`, `reports/tester-VIS-08a.md`.

## По инвариантам

### VIS-89: пять `interact`-ячеек → архетипы; ось и `interact(` сохранены; l01 c46 и l05 ×4 байт-в-байт
- Тесты (`tests/test_VIS08a.py`):
  - `test_inv_vis89_interact_to_archetypes` (стр. 285) — `vis89_problems` (стр. 200) по всем 4 занятиям;
  - `test_inv_vis89_detector_unconverted_or_touched_cell_caught` (стр. 291) — мутанты: убран вызов архетипа,
    добавлен `save_pair(save=…)`, заменена ось, прямой вызов `title_takeaway(`, убрано определение функции
    расчёта, изменены l01 c46 и l05 `interact(cuped_demo`.
- Статус: **PASS**.
- Факты (JSON-разбор ноутбуков, `git show ccd0c6f`):
  - переписаны ровно 5 ячеек (после сдвига позиционных id у l04 — c15/c35/c72):
    02 `c34` (`interact(explore_power`, `delta`, `cv.archetypes.two_bells`), 02 `c40`
    (`interact(sample_size_calculator`, `base_rate`, `cv.archetypes.power_curve`), 04 `c15` (было c16;
    `interact(fwer_fdr_demo`, `alpha`, `cv.archetypes.aa_barometer`), 04 `c35` (было c37;
    `interact(plot_thresholds`, `m`, `cv.archetypes.aa_barometer`), 04 `c72` (было c75;
    `interact(allocation_demo`, `N`, `cv.archetypes.power_curve`);
  - в каждой: `import course_viz as cv`, ровно один `interact(`, определение функции расчёта осталось в ячейке
    (`def explore_power/sample_size_calculator/fwer_fdr_demo/plot_thresholds/allocation_demo`), расчёт на
    `np.`/`stats.`/`rng`/`simulate_pvalues`, нет `save_pair(save=…)`, нет `setup('dark')`, нет прямых
    `title_takeaway(`/`stamp_assumption(` (заголовок/допущение приходят из архетипа);
  - l01 `c46` и l05 ×4 (`7306ba9b0e17`, `894333b71090`, `658a38773c2c`, `885ff11f31ac`) — полное JSON-равенство
    базе `ccd0c6f`; прочие ячейки вне записи `PINNED_EDITS_VIS08A` — байт-в-байт (см. VIS-97);
  - `figures/interact.json` байт-равен PRE (`overrides == []`), `TOOL_FILES` байт-равны PRE; `tool_sha256` всех
    24 манифестов = `25a05e1ee5961279a49880c1b3e598978f7e0bab10c3c70657375ed8de571cfa` (см. VIS-95, VIS-98).
- Детекторы: PASSED в (a) (все мутанты дают непустой список проблем).
- Лог: PASSED в (a); self-run `25 passed, 1 skipped`.

### VIS-90: числа в markdown переписанных/новых ячеек == выводу названной code-ячейки
- Тесты (`tests/test_VIS08a.py`):
  - `test_inv_vis90_markdown_numbers_confirmed_by_code_output` (стр. 343) — 9 абзацев/подписей `RESULT_MD`
    против **сохранённых выводов** code-ячеек (`numcheck`/Q11);
  - `test_inv_vis90_run_outputs_agree_with_notebook_outputs` (стр. 375) — те же числа против
    `figures/<slug>/run-outputs.json` (если файла нет — чистый клон — skip);
  - `test_inv_vis90_detector_substituted_number_caught` (стр. 355) — подмена числа на `999` → красный.
- Статус: **PASS**.
- Факты (все `unconfirmed == []` и по сохранённым выводам, и по `run-outputs.json`):
  - 02: «При конверсии 10% и относительном MDE 5%…» → `sample_size_calculator` (115 520 / 57 760 / 12 дней);
    alt `l02_power_n` (δ=1, σ=5, n=500, α=0.05, SE 0.316, мощность 93.5%, MDE 0.786) → `explore_power`;
    alt `l02_peeking` (14 взглядов → 21.4%) → `false_positive_rate = []`;
  - 04: «Столбики выше пунктира номинала…» → `fwer_fdr_demo` (FWER 84.2%, FDR 12.4%), «Без поправки семейная
    ошибка FWER 84.2%…» → `fwer_fdr_demo`, «Теперь сравним методы…» / «Столбики — доля ложных открытий…» /
    «При m = 50 и 10 реальных эффектах…» → `plot_thresholds` (0.7%, 0.8%, 3.1%; 6.3 против 3.8–3.9),
    «При N = 10000 и k = 4 правило корня…» → `allocation_demo` (5.1%, 0.1002 против 0.1056, 11.3% при k=10);
  - охват: все переписанные/новые абзацы «что показывает вывод» и подписи кадров; markdown-ячейки,
    изменённые только выносом base64 (02/05) или заменой GIF-ссылки (01), текст не переписывали — их числа
    не входят в VIS-90 (и не менялись); `01` «12 наблюдений» — старый текст, не «что показывает вывод».
- Детектор: PASSED в (a).
- Лог: PASSED в (a).

### VIS-91: сняты 4 статичных дубля; `E2tV7JY0ibGs` остаётся; `duplicate_static_interact` 13→9
- Тесты (`tests/test_VIS08a.py`):
  - `test_inv_vis91_duplicates_removed_four_and_b2_kept` (стр. 428) — `vis91_problems` (стр. 377): нет
    needle снятых ячеек, их фигур нет в манифестах, `duplicate_static_interact` l02/l04 = 0, корпус = 9,
    `E2tV7JY0ibGs` в ноутбуке 02 и манифесте l02, B2 l02 в diagnostics (`jaccard 0.027027`, `duplicate:false`);
  - `test_inv_vis91_detector_returned_duplicate_caught` (стр. 449) — возврат l02 #41 и l04 #35, счётчик 10 → красный.
- Статус: **PASS**.
- Факты:
  - сняты: 02 `#41` (`sample_size_calculator(base_rate=0.10, mde_relative=0.05)`), 04 `wpgH-4J28ndK` (индекс 14),
    04 `#35` (индекс 35), 04 `TUvTnG90daBO` (индекс 73) — в ноутбуках и манифестах их нет; id `wpgH-4J28ndK`,
    `TUvTnG90daBO` в ноутбуке 04 отсутствуют (позиционный `c35` переиспользован переписанной interact-ячейкой);
  - `E2tV7JY0ibGs` (ячейка 31, `metadata.slideshow = fragment`) осталась в 02 и в манифесте l02;
  - `reports/viz-figures.json`: l02 `duplicate_static_interact` 1 → 0, l04 3 → 0, корпус 13 → 9;
    `diagnostics.duplicate_b2` l02 c34↔`E2tV7JY0ibGs` Jaccard 0.027, `duplicate:false` (в violations не входит);
  - markdown-абзацы снятых дублей переписаны под новый вывод и подтверждены VIS-90 (02 `v3-02-sample-size`,
    04 #11/#12/#25/#28/#52/#53; новых «осиротевших» абзацев нет).
- Детекторы: PASSED в (a).
- Лог: PASSED в (a).

### VIS-92: 4 GIF → кадры-пары тем; `<img src="assets/…gif">` в чтении пакета нет
- Тесты (`tests/test_VIS08a.py`):
  - `test_inv_vis92_gifs_replaced_by_theme_frame_pairs` (стр. 486) — `vis92_gif_ref_problems` (стр. 465),
    наличие `assets/<stem>.png`, `-light.png`, `-dark.png`, ровно одна ссылка `src="assets/<stem>.png"`,
    непустой alt, числа alt 02 подтверждены выводом;
  - `test_inv_vis92_detector_left_gif_img_caught` (стр. 511) — возврат `src="…gif"` → красный.
- Статус: **PASS**.
- Факты:
  - 4 GIF: l01 `l01_bootstrap`, l02 `l02_power_n`, l02 `l02_peeking`, l04 `l04_bh`; механизм — последний кадр
    `assets/<stem>.png` + пара `-light`/`-dark` (12 новых PNG), markdown: `<img src="assets/<stem>.png" alt="…">`;
  - в markdown 01/02/04/05 нет `<img src="assets/…gif">` и `![](assets/…gif)`; GIF-файлы на диске оставлены
    (12 `.gif`: 4 стема × 3 — запись ENV-46);
  - alt: l02_power_n — δ=1, σ=5, n=500, α=0.05, SE 0.316, мощность 93.5%, MDE 0.786 (вывод `explore_power`);
    l02_peeking — 14 взглядов → 21.4% (вывод FWER-ячейки); l01/l04 alt без чисел.
- Детекторы: PASSED в (a).
- Лог: PASSED в (a).

### VIS-93: 6 base64 → `assets/`; вес JSON упал
- Тесты (`tests/test_VIS08a.py`):
  - `test_inv_vis93_base64_moved_to_assets` (стр. 542) — `vis93_base64_problems` (стр. 528): нет
    `base64,`/`data:image/` в markdown пакета; 6 файлов существуют, упомянуты в markdown, на базе их не было;
    падение веса JSON 02/05 ≥ 0,8 веса вынесенных файлов;
  - `test_inv_vis93_detector_left_base64_caught` (стр. 560) — возврат `data:image/png;base64,…` → красный.
- Статус: **PASS**.
- Факты:
  - файлы (байт): l02 `l02_evidence_pyramid.png` 64 508, `l02_pregnancy_test.jpeg` 78 185;
    l05 `l05_stratified.webp` 31 614, `l05_poststrat.webp` 25 076, `l05_cupac.webp` 9 890, `l05_mlrate.png` 28 620;
    сумма 237 893 Б; на базе (`git ls-tree ccd0c6f`) их не было;
  - вес JSON: 02 — 2 649 173 → 2 379 034 Б (−270 139), 05 — 1 325 437 → 1 198 251 Б (−127 186); падение больше
    веса base64 (в т.ч. за счёт снятой статики/переписанных выводов); base64/`data:image/` в markdown нет;
  - контентные иллюстрации — одна тема (пары light/dark не требовались, зафиксировано кодером).
- Детектор: PASSED в (a).
- Лог: PASSED в (a).

### VIS-94: перекраска D4 — `foreign_color_figures` 36→0, корпус 76→40 / 126→42; без чужих hex и со вторым каналом
- Тесты (`tests/test_VIS08a.py`):
  - `test_inv_vis94_recolor_d4_no_foreign_colors` (стр. 633) — `vis94_problems` (стр. 577): отчёт пакета
    `foreign_color_figures/interact = 0` и пустые `foreign_colors`; в изменённых code-ячейках нет хроматических
    hex-литералов, у перекрашенных ролей есть второй канал (`_has_second_channel`); `_svg_foreign_problems`
    (стр. 600) — ни один статичный SVG и ref-SVG интерактива пакета не содержит чужих цветов (VIS-05-классификатор);
  - `test_inv_vis94_detector_foreign_hex_caught` (стр. 648) — `#ff0000` в SVG → `['#ff0000']`; `#ff0000` в
    изменённой ячейке → красный; роль без второго канала → красный.
- Статус: **PASS**.
- Факты:
  - `foreign_color_figures`: до — l01 7, l02 19, l04 9, l05 1 (36); после — 0/0/0/0; `foreign_color_interact` 0;
  - корпус: `foreign_color` static 76 → 40, interact 126 → 42; `aspect_non_d3` 151 → 147 / 339 → 318;
  - 23 изменённые plot-ячейки перекрашены через `cv.color(role)` (`h0`, `h1`, `target`, `neutral`), hex→hex нет;
    второй канал: `linestyle`/`ls=`/`marker`/`hatch`/`label=`/`ax.text`/палитра `(cv.color(role), маркер)` —
    у всех 23; хроматических hex-литералов нет;
  - `_svg_foreign_problems` — пусто (статика 48 фигур ×2 + ref-пары интерактивов пакета).
- Детекторы: PASSED в (a).
- Лог: PASSED в (a).

### VIS-95: манифесты 01/02/04/05 свежие; `tool_sha256` 24 = `25a05e1e…1cfa`; `--verify`
- Тесты (`tests/test_VIS08a.py`):
  - `test_inv_vis95_manifests_fresh_and_tool_sha` (стр. 673) — 24 манифеста, `tool_sha256 == {TOOL_SHA}` и
    `_env_hashes`; для l01/l02/l04/l05 — `slug`, `notebook_sha256` (= `_env_hashes` и sha256 файла),
    `requirements_sha256` (= sha256 `tests/requirements-tests.txt`), `tool_sha256`, `cache_key`, `_manifest_ok`;
    interact-наборы пакета — точный список и `status == 'ok'`, сетка 20; `interact.json` и `TOOL_FILES` байт-равны PRE;
  - `test_inv_vis95_build_verify` (стр. 721) — `build.py --verify --lesson 1/2/4/5` (в Docker — skip, нет docker CLI).
- Статус: **PASS** (структурная часть; CLI `--verify` — skip, см. «Расхождения»).
- Факты:
  - `notebook_sha256`: l01 `de8d4b737879…`, l02 `d2039b9a596f…`, l04 `b2f5498968b9…`, l05 `53c0d0a3e07e…` —
    совпадают с sha256 ноутбуков и `_env_hashes`; `requirements_sha256` `cc94c7c285d2…`; `tool_sha256` всех 24 —
    `25a05e1ee5961279a49880c1b3e598978f7e0bab10c3c70657375ed8de571cfa`;
  - `cache_key`: l01 `218ab0ff029c…`, l02 `674d7b9cdbd7…`, l04 `23cc919e24c5…`, l05 `25614479c219…` =
    `_cache_key(хеши, docker_image_id)`; `_manifest_ok` = True для всех 4; `_verify_lesson` (тело `--verify`:
    тяжёлые ячейки, D4, interact-сетка, sha кадров) по всем 24 манифестам проверяет
    `tests/test_VIS02b.py::test_inv_vis41_manifests_fresh_hashes` — зелёный в (a);
  - interact: l01 `c46`; l02 `c34`, `c40`; l04 `c15`, `c35`, `c72`; l05 `7306ba9b0e17`, `894333b71090`,
    `658a38773c2c`, `885ff11f31ac` — все `status ok`, `len(grid) == 20`.
- Детектор: мутанты manifest в VIS-41/VIS-02b (в (a)); самотест `test_inv_vis95` детектора не имеет отдельной
  функции, но проверяет точные значения; см. VIS-96 (fingerprint/preview) и VIS-98 (TOOL_FILES).
- Лог: PASSED/skipped в (a).

### VIS-96: отчёт/базы/превью; VIS-51 68/65 не ослаблен; VIS-52 не изменён; V1 192/202
- Тесты (`tests/test_VIS08a.py`):
  - `test_inv_vis96_report_baselines_preview` (стр. 731) — fingerprint/totals == пересчёту по 24 манифестам;
    точные totals (203/1244/35…) и violations (kegel 0/0, colors 40/42, aspect 147/318, dups 9, paragraph 0);
    обе базовые фикстуры байт-равны PRE; храповик VIS-16 (`ratchet_problems == []`); preview.html содержит пары
    01–05 + пилота, равен `build_preview.render()`;
  - `test_inv_vis96_detector_stale_report_or_preview_caught` (стр. 768) — подмена fingerprint → расхождение;
    пропавшая пара превью (`../l01/` → `../missing/`) → `preview_problems` непуст;
  - `test_inv_vis96_rebaselines_exact_not_weakened` (стр. 784) — `preview_manifests()` = 7 слагов, ровно 68 пар и
    65 SVG; в `test_VIS06.py` есть точные `figures == 68`/`svg_figures == 65`; обе функции VIS-52 байт-равны PRE;
    `test_V1`: `AUDIT_TOTAL == 192`, `EXPECTED_TOTAL == 202`, `VIS08A_REMOVED` = 4 ячейки (по 1 растровому
    выводу, замерено `raster_count` на базе), `EXPECTED_TOTAL == AUDIT_TOTAL + Σ(ENV58_RASTERS)`.
- Статус: **PASS**.
- Факты:
  - `reports/viz-figures.json` (sha256 `ad3b6885…1551`, fingerprint `1f9583d9…5855`): totals `static_figures 203`,
    `static_svg 197`, `interact_sets 35`, `interact_frames_svg 400`, `interact_ref_svg 25`, `svg_files 1244`,
    `lessons_with_figures 23`, `static_png_heavy 6`; violations — как выше; на базе было 207/1252/35, colors 76/126,
    aspect 151/339, dups 13;
  - `tests/fixtures/viz-figures-baseline.json` sha256 `cb315935…7e36` == PRE; `viz-figures-pilot-baseline.json`
    sha256 `06b85e69…1de` == PRE (пилот 06/07/09 не тронут);
  - `figures/viz/preview.html`: 22 162 Б, sha256 `9da48414…6e14`, 136 `<img>` = 68 пар light/dark
    (48 фигур пакета: 14+18+6+10, 20 пилота; 65 SVG-пар = 45 + 20);
  - `tests/test_VIS06.py` VIS-51: `figures == 68`, `svg_figures == 65`; VIS-18 (пилотная база) не тронут;
    VIS-52 не изменён (сравнение исходника функций с PRE); `preview_problems` расширен на `known`-манифесты
    (иначе VIS-67 с пилотным подмножеством не проходил бы) — строгость для превью закрыта равенством
    `html == render()` в VIS-96;
  - `tests/test_V1.py`: `AUDIT_TOTAL = 196 − 4 = 192`, `EXPECTED_TOTAL = 192 + 10 = 202`; `VIS08A_REMOVED` — явный
    список 4 снятых ячеек (по одному PNG-выводу), детекторы ±1/0 сохранены; base64→`assets/` — markdown-вставки,
    счёт code-растров не меняют (ENV58_RASTERS = 10, как прежде); в комментарии строки 636 осталось старое
    «итог 205» (косметика; на точные равенства не влияет; тестеру `test_V1.py` не разрешён).
- Детекторы: PASSED в (a).
- Лог: PASSED в (a).

### VIS-97: слой `PINNED_EDITS_VIS08A` (46 cells, 4 deleted, 18 files); исторические слои сцеплены
- Тесты (`tests/test_VIS08a.py`):
  - `test_inv_vis97_core_layer_and_sources` (стр. 819) — `VIS08A_TASK/KEYS`, `_pinned_vis08a_layer_errors == []`,
    `core_files_errors(base, ROOT, keys=VIS08A_KEYS) == []`, 46 cells / 4 deleted / 18 files, наличие
    исторических guard-функций, «## Источники» последняя, существующие ячейки вне записи байт-в-байт,
    ровно 5 interact-ячеек записи;
  - `test_inv_vis97_detector_unregistered_cell_change_caught` (стр. 862) — правка ячейки 01 вне записи → красный.
- Статус: **PASS**.
- Факты:
  - слой: 46 изменённых ячеек (41 + 3 абзаца l04 + 2 ячейки перекраски l04 `#7`/`fY53dN_K1Mh5`), 4 удаления
    (с `sha256`/`sha256_base` у `#41`), 18 новых файлов `assets/` по sha256; `_notebook_errors` — приоритет
    VIS-08a по точному sha256, проекция удалённых — `None` на базовой позиции; тесты слоя
    `test_vis08a_pinned_layer_guards`/`test_neg_vis08a_pinned_detectors` зелёные;
  - исторические стражи проверены в (a) и зелёные: `test_neg_env43_pinned_detectors`,
    `test_neg_env46_pinned_detectors`, `test_env42a_shared_layer_guards`, `test_env42a_pinned_layer_guards`,
    `test_env58a_pinned_layer_guards`, `test_vis09c_pinned_layer_guards`; `tests/test_ENV67.py` — `36 passed in 50.75s`;
  - по диффу `test_AI_core_untouched.py` (`ccd0c6f..9cd68b7`) ослабления нет, адаптации — цепочка состояний:
    ENV-43 исключает удалённый `#41` из живой записи (остальные 4 ячейки: sha/отличие от базы как прежде;
    детекторы — все случаи, кроме `#41`); ENV-46 принимает следующее зарегистрированное состояние VIS-08a
    (`_vis08a_supersedes`: GIF→кадр-пара) и мутирует png-кадр, если gif-ссылок нет; ENV-58a принимает
    зарегистрированное следующее состояние `l02-peeking-pvalue`; ENV-42a — индексы 64/65 → 62/63 (сняты 2
    ячейки до них), содержание не менялось; VIS-09c пропускает `None` удалённых в `_base_pos_cells`;
  - существующие ячейки вне списка байт-в-байт; `## Источники` последняя во всех 4; `test_ENV67` зелёный.
- Детекторы: PASSED в (a).
- Лог: PASSED в (a).

### VIS-98: границы — дифф `PRE..9cd68b7` (485 путей) ⊆ разрешённых; запрещённых нет
- Тесты (`tests/test_VIS08a.py`):
  - `test_inv_vis98_boundary_task_diff` (стр. 934) — закрывающий коммит заморожен на `9cd68b7` (тема начинается
    `VIS-08a:`), дифф `ccd0c6f..9cd68b7` — 485 путей, все ∈ `ALLOWED_RX`, путей из `FORBIDDEN_RX` нет,
    `tests/test_VIS08a.py` входит, бэклог/PROGRESS в диффе нет (учётный `9114b3f` вне задачи);
  - `test_inv_vis98_boundary_detectors_lists` (стр. 952) — TOOL_FILES (`runner.py`, `restyle.py`, `palette.py`,
    `rc/*`, `style/*`, `heavy/interact/timeouts.json`, `tests/exec_helpers.py`), `build.py`, `course_viz`,
    `design`, `env`, `site`, ADR, чужие занятия, фикстуры, `test_VIS09c.py` — forbidden/outside; разрешённые
    (включая `figures/viz/build_preview.py` и новые `assets/` пакета) — проходят;
  - `test_inv_vis98_boundary_detector_synthetic_history` (стр. 994) — синтетическая история: правка после
    закрывающего не входит в дифф задачи; запрещённый путь внутри задачи ловится;
  - `test_inv_98_boundary_detector_synthetic_history_lists` (стр. 1018) — списки на синтетике/примерах.
- Статус: **PASS**.
- Факты:
  - `git diff --name-only ccd0c6f 9cd68b7` — **485 путей** (figures 454, ноутбуки/ассеты 22, tests 7, reports 2),
    outside_allowed = [], in_forbidden = []; specs/docs/PROGRESS/бэклог не входят;
  - `ALLOWED_RX` включает строку новых `assets/` пакета
    `^1\. Дизайн и анализ экспериментов/(01|02|04|05)[^/]*/assets/[^/]*\.(?:png|jpe?g|webp)$`
    (расхождение кодера №4: спека не включила новые файлы `assets/` в разрешённые пути, а Т.4/Т.5 их требуют;
    та же строка добавлена в `tests/test_ENV01.py`);
  - `tests/README.md` содержал цифру «41 изменённая ячейка» — исправлено тестером на 46 (факт слоя).
- Детекторы: PASSED в (a).
- Лог: PASSED в (a).

### VIS-99: `metadata.slideshow` всех 24 ноутбуков байт-равен базе; test_VIS09b/c
- Тесты (`tests/test_VIS08a.py`):
  - `test_inv_vis99_slideshow_unchanged` (стр. 1046) — 24 ноутбука; для пакета — сравнение `slideshow`
    клетка-в-клетку на базовых позициях (`_base_pos_cells`, удалённые — `None`), для остальных — список по
    ячейкам; 02 — 39 пометок;
  - `test_inv_vis99_detector_changed_slideshow_caught` (стр. 1072) — смена роли `E2tV7JY0ibGs` на `slide` → карта
    отличается.
- Статус: **PASS**.
- Факты:
  - `metadata.slideshow` во всех 24 ноутбуках равен `ccd0c6f` (независимая сверка: 0 расхождений); 02 — 39 пометок,
    `E2tV7JY0ibGs` на месте (`fragment`);
  - `tests/test_VIS09b.py` в (a) зелёный (6 skip — нет headless-браузера, это предусмотрено);
  - `tests/test_VIS09c.py` в (a): зелёные VIS-80 (слой `PINNED_EDITS_VIS09C`, критерий 1), VIS-83 (чтение 513),
    VIS-31/32, VIS-81 и прочие; **красные 3** — `test_inv_vis79_figures_rebuilt_bytes_unchanged`,
    `test_inv_79_detector_changed_svg_or_tool_sha_caught`, `test_inv_vis82_hero_requires_svg_font_at_least_n`:
    VIS-79 — `нет фигуры c101 в манифесте` (c101→c100 после снятия c41), totals 207/1252 против 203/1244,
    `l02.static_figures` 19 против 18; VIS-79-детектор — тот же `assert _figure_identity_problems == []`;
    VIS-82 — `KeyError: 'c101'` (`cells['c101']`, стало c100). Это вне границ VIS-08a (файл
    `tests/test_VIS09c.py` запрещён к правке), не подгонялось → **VIS-13**.
- Детектор: PASSED в (a).
- Лог: PASSED в (a); 3 красных VIS-09c — см. «Расхождения».

## Прогоны

### (a) Целевой Docker-прогон, 16 файлов (`-m "not slow"`)
Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS08a.py tests/test_AI_core_untouched.py tests/test_VIS06.py tests/test_V1.py tests/test_ENV01.py tests/test_VIS07.py tests/test_VIS09b.py tests/test_VIS09c.py tests/test_VIZ_figures.py tests/test_ENV09.py tests/test_ENV21.py tests/test_VIS01.py tests/test_VIS02b.py tests/test_VIS03.py tests/test_VIS04.py tests/test_ENV58.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis08a-t-a.log`; дословный хвост:
```
FAILED tests/test_VIS09c.py::test_inv_vis79_figures_rebuilt_bytes_unchanged
FAILED tests/test_VIS09c.py::test_inv_79_detector_changed_svg_or_tool_sha_caught
FAILED tests/test_VIS09c.py::test_inv_vis82_hero_requires_svg_font_at_least_n
FAILED tests/test_ENV58.py::test_inv_178_l02_markdown_has_no_base64_images - ...
FAILED tests/test_ENV58.py::test_inv_178_detector_returned_picture_is_red - A...
FAILED tests/test_ENV58.py::test_inv_58_2_manifest_matches_notebook_and_files
SKIPPED [1] tests/test_VIS08a.py:720: build.py --verify требует docker-образа
SKIPPED [3] tests/test_VIS06.py:193: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [3] tests/test_VIS07.py:444: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [3] tests/test_VIS07.py:655: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [6] tests/test_VIS09b.py:1617: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS02b.py:657: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [1] tests/test_VIS03.py:204: docker недоступен: импорт в образе course-tests не проверить
6 failed, 427 passed, 18 skipped, 30 deselected in 2031.97s (0:33:51)
EXIT=1
```
`test_VIS08a.py` в этом прогоне зелёный (25 passed + 1 skip `--verify`); зелёные также
`test_AI_core_untouched.py`, `test_ENV01.py`, `test_VIS07.py`, `test_VIS09b.py`, `test_VIZ_figures.py`,
`test_ENV09.py`, `test_ENV21.py`, `test_VIS01.py`, `test_VIS02b.py`, `test_VIS03.py`, `test_VIS04.py`,
`test_VIS06.py`, `test_V1.py`. Красные 6 — только `test_VIS09c.py` (3) и `test_ENV58.py` (3), см. «Расхождения».

### (b) После коммита тестера, чистое дерево
Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS08a.py tests/test_AI_core_untouched.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis08a-t-b.log`; дословный хвост:
```
..............s......................................................... [ 55%]
.........................................................                [100%]
=========================== short test summary info ============================
SKIPPED [1] tests/test_VIS08a.py:720: build.py --verify требует docker-образа
128 passed, 1 skipped in 1332.48s (0:22:12)
EXIT=0
```
Дерево по отслеживаемым файлам чистое (`git status --short` — только untracked `research/` и `specs/VIS-13.md`,
не относящиеся к коммиту тестера и не тронутые им).

### (c) Нативно после Docker: сборка сайта и токены
Команды:
```
$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe site\build_site.py
.venv-tests\Scripts\python.exe design\build_tokens.py --check
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis08a-t-c.log`; дословный хвост:
```
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 513
EXIT_SITE=0
design/tokens.json: OK
EXIT_TOKENS=0
```

### (d) Дополнительно: `tests/test_ENV67.py` (VIS-97), Docker
Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_ENV67.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis08a-t-env67.log`; дословный хвост:
```
....................................                                     [100%]
36 passed in 50.75s
EXIT=0
```

## Не ослаблено

- `tests/test_V1.py`: `AUDIT_TOTAL` 196 → 192 и `EXPECTED_TOTAL` 206 → 202 — точные равенства, снятые ячейки
  зарегистрированы явным списком `VIS08A_REMOVED` (4 × 1 PNG), детекторы (+1/−1/0) сохранены; `ENV58_RASTERS` (10)
  не менялся; base64→`assets/` счёт не меняет.
- `tests/test_VIS06.py`: VIS-51 — точные литералы 68/65 (факт 48 + 20 пар, 45 + 20 SVG), инвариант «пары
  локальны и существуют» и детекторы сохранены; VIS-18 (пилотная база) не тронут; функции VIS-52 байт-равны PRE.
- `tests/test_VIZ_figures.py`: храповик VIS-16 — база байт-равна PRE, текущие нарушения ниже/равны базе
  (40 ≤ 76, 42 ≤ 126, 147 ≤ 151, 318 ≤ 339, 9 ≤ 13, kegel 0/0, paragraph 0); детектор роста/занижения базы
  адаптирован на «выше max(cur, base)» без потери смысла (точные равенства остальных тестов не тронуты).
- Слой ядра: исторические стражи ENV-43/46/42a/58a/09c не удалены, проверки не ослаблены — адаптированы
  цепочкой состояний (см. VIS-97); `test_neg_env43_pinned_detectors` и `test_neg_env46_pinned_detectors` зелёные.
- `tests/test_ENV01.py`: +4 строки VIS-08a (spec, test, отчёты, cycles) + строка новых `assets/` пакета.
- `tests/README.md`: исправлено «41» → «46» и добавлена строка тестера.

## Расхождения с кодером / спекой

1. **`tests/test_ENV58.py` — 3 падения (вне границ VIS-08a → VIS-13).** ENV-178 требует в markdown 02 ровно две
   base64-иллюстрации (`#6` image/png, `EKCHvEqVdW_c` image/jpeg), а Т.5 вынесла их в `assets/` (проверка
   `base64_image_errors`: «иллюстрация перечня ENV-178 отсутствует: #6 (image/png)» и jpeg; детектор стартует с
   `assert base64_image_errors(nb) == []`). ENV-58-2 `OLD_CELLS` содержит `c41`, `c77`, `c101` — `c41` снята,
   позиции `c77→c76`, `c101→c100` после снятия, `c101` перекрашена (sha). Файл запрещён к правке в VIS-08a; нужен
   ре-бейзлайн ENV-178/ENV-58 (список иллюстраций — `assets/l02_*.{png,jpeg}`, `OLD_CELLS` без `c41`, `c101→c100`,
   sha по факту). Зарегистрировано в VIS-13.
2. **`tests/test_VIS09c.py` — 3 падения (вне границ VIS-08a → VIS-13).**
   `test_inv_vis79_figures_rebuilt_bytes_unchanged`: `l02: нет фигуры c101 в манифесте` (c101→c100), totals
   207/1252 против факта 203/1244, `l02.static_figures` 19 против 18; `test_inv_79_detector_changed_svg_or_tool_sha_caught`:
   тот же `assert _figure_identity_problems == []`; `test_inv_vis82_hero_requires_svg_font_at_least_n`:
   `KeyError: 'c101'` (`cells['c101']`). VIS-80 и VIS-83 (и VIS-31/32/81) зелёные; `metadata.slideshow` не менялся.
   Файл запрещён к правке; не подгонялось → VIS-13.
3. **Позиционные id сдвинулись** (спека предполагала сохранение адреса, факт иной): снятие `c41` в 02 дало
   `c77→c76`, `c101→c100`; снятие 3 ячеек в 04 — `c16→c15`, `c37→c35`, `c51→c49`, `c75→c72`, `c78→c75`.
   Это же отключило config exceptions VIS-16 для l04 (c16/c37/c75) — кодер добавил абзацы «Что показывает вывод»
   в следующие markdown-ячейки (без правки `tests/viz-figures-config.json`, он вне границ); `missing_paragraph == 0`.
4. **Новые `assets/` пакета не входили в «Разрешённые пути» спеки**, но требуются Т.4/Т.5; кодер добавил строку
   в `tests/test_ENV01.py` и `ALLOWED_RX` `tests/test_VIS08a.py`. Тестер подтверждает: 18 новых файлов (6 base64 +
   12 кадров GIF), сумма 767 463 Б; иначе ENV-01E/граничный тест краснели бы.
5. **`tests/test_VIS08a.py` до тестера использовал `PRE..HEAD`** — после учётного коммита формана `9114b3f`
   (бэклог/PROGRESS) граничный тест стал красным (`outside_allowed == ['IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md']`).
   Тестер заморозил закрывающий коммит на `9cd68b7` (485 путей) и добавил синтетическую историю — учётные
   коммиты в дифф задачи не входят; это не ослабление: запрещённые пути в задаче ловятся.
6. **`--verify` в этом окружении не выполняется как CLI.** В образе `course-tests:latest` нет docker CLI → skip
   (как и в VIS-07); на хосте Python не получает доступ к Docker npipe (`docker inspect course-tests:latest`:
   `permission denied while trying to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine`),
   `build.py --verify` вернул rc=1. Эквивалент проверен без docker: `_manifest_ok`/`cache_key`/хеши в VIS-95,
   `_verify_lesson` по всем 24 манифестам — `test_VIS02b.py::test_inv_vis41_manifests_fresh_hashes` зелёный в (a).
   Перевыгонка не запускалась.
7. **Сид переписанных симуляций.** `fwer_fdr_demo` использует `np.random.default_rng(42)` (4000 симуляций),
   `plot_thresholds` — seed по ползунку (по умолчанию 7); это существующий сид исходных ячеек, а не `SEED = 2026`.
   Воспроизводимость сохранена (фиксированный сид на кадр), числа вывода подтверждены VIS-90; на инварианты
   VIS-89…99 не влияет, но ревьюеру стоит знать как отклонение от §2.8 спеки.
8. **`tests/test_VIS06.py` `preview_problems`** расширен: «лишние» `<img>` теперь сверяются с парами всех
   манифестов (`known`), а не только переданного подмножества — иначе VIS-67 (вызов с пилотным подмножеством,
   файл вне границ) краснел бы. Для превью VIS-08a строгость закрыта равенством `preview.html == render()`
   (VIS-96); VIS-52 не изменён. Ослабления инварианта «пары локальны/существуют» нет.
9. **`tests/README.md`** содержал «41 изменённая ячейка» слоя вместо 46 — исправлено тестером (факт 46).
10. **Косметика:** в `tests/test_V1.py:636` комментарий «итог 205» устарел от прежнего 206 (точные равенства
    используют `EXPECTED_TOTAL`); файл тестеру не разрешён, не правился.

## Изменения тестера

| Файл | Изменение |
|---|---|
| `tests/test_VIS08a.py` | 26 тест-функций (было 23): VIS-89 — проверка импорта `course_viz`, определения функции расчёта, отсутствия прямых `title_takeaway(`/`stamp_assumption(`, новые мутанты; VIS-90 — новый `run-outputs.json`-тест; VIS-91 — проверка B2 l02 (J 0.027, duplicate false) и возврата l04 #35; VIS-92/93 — выделены `vis92_gif_ref_problems`/`vis93_base64_problems`, детекторы реально вызывают проверку; VIS-94 — второй канал (`_has_second_channel`), скан SVG пакета (`_svg_foreign_problems`), детекторы hex/канала; VIS-95 — точные `tool_sha256`/`requirements_sha256`/`cache_key`/`_manifest_ok`, неизменность `interact.json`/`TOOL_FILES`, все interact-наборы пакета; VIS-96 — точные totals/violations и храповик VIS-16, новый тест ре-бейзлайна (68/65, VIS-52 без изменений, V1 192/202, `VIS08A_REMOVED`=4); VIS-97 — 46 cells и наличие исторических guard-функций; VIS-98 — заморозка закрывающего коммита `9cd68b7` (485 путей), `tests/exec_helpers.py` в `FORBIDDEN_RX`, синтетическая история; VIS-99 — сравнение slideshow клетка-в-клетку на базовых позициях |
| `tests/README.md` | «41» → «46» изменённых ячеек; добавлена строка о проверках тестера VIS-08a и результатах (26 тест-функций) |
| `reports/tester-VIS-08a.md` | этот отчёт |

## Итог

**ALL_PASS по VIS-89…VIS-99.** VIS-89 (5 interact→архетипы, оси/`interact(` сохранены, l01 c46 и l05 ×4 байт-в-байт,
`interact.json`/`TOOL_FILES` не тронуты), VIS-90 (9 абзацев/подписей подтверждены сохранёнными выводами и
`run-outputs.json`, детектор подмены), VIS-91 (сняты 4 дубля, `E2tV7JY0ibGs` на месте, `duplicate_static_interact`
l02/l04 = 0 и корпус 9, B2 0.027 в diagnostics), VIS-92 (4 GIF → 12 PNG-кадров, gif-`<img>` нет, alt с числами
подтверждены), VIS-93 (6 base64 → `assets/`, вес JSON упал, детектор), VIS-94 (`foreign_color` пакета 36→0,
корпус 76→40/126→42, aspect 147/318, второй канал, чужих hex нет), VIS-95 (манифесты свежие, `tool_sha256`
24 = `25a05e1e…1cfa`, interact ok/20; `--verify` skip/ограничение окружения, `_verify_lesson` зелёный через
VIS-02b), VIS-96 (отчёт 203/1244/35, fingerprint == пересчёту, базы байт-равны, храповик VIS-16, превью 68/65,
VIS-51/VIS-52/V1 не ослаблены), VIS-97 (слой 46/4/18, критерий 1 и «## Источники» зелёные, исторические стражи
сцеплены и зелёные), VIS-98 (дифф `ccd0c6f..9cd68b7` 485 путей ⊆ разрешённых, запрещённых нет), VIS-99
(`metadata.slideshow` 24/24 байт-равен базе, 02 — 39 пометок; VIS-09b зелёный). Красные 6 (ENV-58 ×3, VIS-09c
VIS-79 ×2 + VIS-82) — вне границ VIS-08a, зарегистрированы в **VIS-13**; не подгонялись.
