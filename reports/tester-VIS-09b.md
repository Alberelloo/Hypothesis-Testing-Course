# Тест-отчёт VIS-09b

**Задача:** VIS-09b (режим «Слайды» в «Лектории»: колода `deck`/`deck_slides`, холст 16:9 и типографика из токенов
`slide.*`, раскладка на сборке, вид «Слайды» и переключение с чтением; круг 2 — ре-бейзлайн VIS-3 под секцию
`slide`, инвариант VIS-73) · **Спека:** `specs/VIS-09b.md` (Т.1–Т.8, критерии приёмки, VIS-27…VIS-30, VIS-35…VIS-37,
VIS-70…VIS-73; VIS-31…VIS-34 — 09c, не проверяются) · **Роль:** тестер (`tester-vis09b`) ·
**Ветка:** `autonomous-merged` · **HEAD кодера/круга 2:** `ee2d221` (спека круга 2 — `6c9bbf8`) ·
**База границ (START):** `54b4ff4` = родитель первого реализационного коммита `3bb9ad1` ·
**Закрывающий (заморожен):** `ee2d221` · **Дата:** 2026-12-19.
**Окружение:** Docker `course-tests:latest` — все pytest-прогоны; нативно `.venv-tests` (`PYTHONUTF8=1`) — только
проверки (c) (`design/build_tokens.py --check`, `site/build_site.py`) после Docker. Ничего не устанавливалось,
`--basetemp` не задавался, фигуры не перевыгонялись, утечек `python -m http.server 8010` не обнаружено
(`Get-CimInstance Win32_Process`), процессы на 8765 не трогались.

## Сводка

- **Инварианты VIS-27, VIS-28, VIS-29, VIS-30, VIS-35, VIS-36, VIS-37, VIS-70, VIS-71, VIS-72, VIS-73 — все PASS.
  Итог: ALL_PASS.**
- `tests/test_VIS09b.py`: **32 функции-теста** (29 passed + 3 skipped в Docker — skip только браузерные:
  `tests/test_VIS09b.py:1587`, «нет headless-браузера … проверка структурная, браузерная пропущена»).
- Прогон (a), полный блок брифа, Docker: **`384 passed, 23 skipped, 2 deselected in 1070.83s (0:17:50)`**, EXIT=0;
  `tests/test_VIS01.py` зелёный (круг 2), `tests/test_VIS09b.py` зелёный, ENV-27/45/26/51/20/01 и прочие стражи —
  без правок.
- Прогон (c), нативно после Docker: `design/tokens.json: OK` (rc=0), `env: lessons 24, slides 513` (rc=0).
- Прогон (b) после коммита тестера (`e11a915`), чистое дерево, Docker: **`87 passed, 3 skipped in 144.45s
  (0:02:24)`**, EXIT=0 (см. «Прогоны», (b)).
- Тестер укрепил `tests/test_VIS09b.py` (без ослабления) и обновил `tests/README.md`:
  1. VIS-27 — канонический холст 1920×1080/шкала 64/44/36, `N = caption`, числа `slide.hero/layout.*`, запрет
     литерала 1920/1080 в слайдовом CSS и `scaleX/scaleY`.
  2. VIS-28 — проверка всех `--slide-font-*` (не только использованных в `font-size`).
  3. VIS-29 — согласованность `layout`/`figures`/`layout_error` (в т.ч. `columns_max` ровно при `figures >
     columns_max`), 24 колоды `auto`/`draft=true`, `deck_slides` == `len(deck.slides)` == `len(slides)`, сумма 513.
  4. VIS-30 — непустота hero и SVG-проверки (не «зелёная без проверки»), синтетика «неизвестная пропорция → не
     hero», мутант-детектор кегля SVG-героя (`< N` в слоте — красный).
  5. VIS-35 — порядок `<script>` (`deck.js` до `read.js`, `read.js` последний — ENV-104), запрет inline-`<script>`,
     `type="button"` у кнопки; детектор перестановки скриптов.
  6. VIS-36 — URL `?view=slides&slide=<n>#<slug>`, `pushState/replaceState/popstate` и чтение `data-slide` в
     scroll-spy; детекторы.
  7. VIS-37 — таймеры `setInterval/setTimeout`, `SharedWorker/EventSource/sendBeacon` в детекторе; `test_VIS01.py`
     убран из protected-списка (круг 2).
  8. VIS-70 — закрыта дыра: конец заморожен на `ee2d221` (круг 2), START `54b4ff4`, пути — объединение коммитов
     темы `VIS-09b:` в диапазоне (чужие коммиты `VIS-09a`, в т.ч. `5f31ce7` внутри диапазона, не входят),
     `tests/test_VIS01.py` добавлен в `ALLOWED_RX`/исключение `FORBIDDEN_RX`, проверяется вхождение круга 2.
  9. VIS-71 — 24 фигурных манифеста с единым `tool_sha256`, `site/build_site.py` и `read.js/render.js` не в диффе.
  10. VIS-73 — новые тесты: 8 ключей `tokens.json` = `SCHEMA_KEYS`; VIS-3 ожидает 8 и не ослаблен; правка
      `tests/test_VIS01.py` круга 2 — только докстринг + одна строка; поведенческий прогон VIS-3 на 9/7 ключах;
      мутанты «убран `slide`», «9-й ключ», «`SCHEMA_KEYS` без `slide`», «удалена проверка палитры».
- `tests/test_VIS01.py` тестером **не правился** (ре-бейзлайн круга 2 уже в `ee2d221`: ожидаемый список из 8 ключей,
  docstring; проверки палитры/шрифтов/`:root,` сохранены). Реализация (`env/`, `design/`), `specs/**`,
  `tests/test_ENV01.py`, ноутбуки, `figures/**`, ADR, бэклог, `docs/PROGRESS.md` — не правились.

## Факты `deck` (из собранного бандла, независимый разбор `site_build/env`)

- `env/manifest.json`: `schema_version = 2`, занятий **24**, `slides` = **513**, `deck_slides` = **513**;
  `env/data/*.json`: `schema_version = 2` у всех 24.
- Колода у всех 24: `split = "auto"`, `draft = true`; **513** слайдов колоды (1:1 чтению по `cells`/`title`).
- Раскладки: `title` **203**, `columns` **48**, `text` **261**, `hero` **1**; `layout_error = "columns_max"` —
  **21** слайд (ровно при `figures > 2`: 3/4/5/8 фигур).
- **Hero — 1 слайд:** `l08`, `n = 18`, `cells = [66, 67, 68]`, `title = "Обычный гейткипинг"`, `figures = 1`,
  `text_chars = 147` (≤ 280), `fragments = 0`; фигурная ячейка 67 (`IVjyDivJnJeg`, SVG
  `figures/l08/IVjyDivJnJeg-light.svg`, пропорция > 1.2 по манифесту). Кегль SVG: min `font-size = 12.854947 px`;
  слот `1920 − 2×96 = 1728 px`; `12.854947 × 1728 / 900 = 24.681 ≥ N = 24` (`N` = `slide.font.min` из токенов).
- Пример слайда `l08[18]`: `{"n": 18, "layout": "hero", "cells": [66, 67, 68], "title": "Обычный гейткипинг",
  "figures": 1, "text_chars": 147, "fragments": 0}`.
- Бандл: `env/js/deck.js` скопирован; `data/*.json` с ключом `deck`; `env/manifest.json` с `deck_slides`.
- `data/l16.json` — **3 751 029 Б** (≈ 3,75 МБ). Теста/лимита на размер `data/<slug>.json` в репозитории нет
  (`ENV-21/ENV-47` ограничивают `figures/*/interact`, не данные чтения); файл не превышает известных лимитов,
  оценено как приемлемое (крупнейший файл — насыщенные выводы l16).
- 24 файла `figures/*/manifest.json`: `tool_sha256` у всех один —
  `25a05e1ee5961279a49880c1b3e598978f7e0bab10c3c70657375ed8de571cfa`; в диффе задачи `figures/**` нет.

## По инвариантам

### VIS-27 — холст 16:9 из токенов
- Тесты (`tests/test_VIS09b.py`): `test_vis27_tokens_canvas_16_9_and_css_vars` (стр. 532, `_canvas_problems`
  стр. 155), `test_vis27_generator_check_rc0` (стр. 538), `test_vis27_deck_js_scales_by_min_axis_from_tokens`
  (стр. 545, `_scale_problems` стр. 216), `test_vis27_detectors_single_axis_literal_and_var_missing_are_caught`
  (стр. 551).
- Проверено: `slide.canvas.{w,h,pad,min_width}` = 1920/1080/96/1280, `w/h = 16/9` (допуск 1e-9), канонические
  1920×1080 и шкала 64/44/36 сохранены; `--slide-*` (13 имён) в `app.css` равны токенам и стоят до `:root,`;
  слайдовый блок использует только `var(--slide-*)` и `--bg/--text/--border/--muted/--font/--figure-aspect`,
  литерала 1920/1080 в CSS и `deck.js` нет; `deck.js` считает `Math.min(vw / width, vh / height)` из
  `--slide-canvas-*`, применяет `transform: scale(k)` и `transformOrigin: '0 0'`; `build_tokens.py --check` rc 0.
- Детекторы: масштаб по одной оси (`vw / width`), литерал `1920` вместо `--slide-canvas-w`, отсутствие
  `Math.min`, `scaleX/scaleY` — красные. **PASS.**

### VIS-28 — кегль ≥ N
- Тесты: `test_vis28_every_slide_font_size_is_token_at_least_n` (стр. 563, `_font_problems` стр. 234),
  `test_vis28_detector_literal_and_below_min_and_n_read_from_tokens` (стр. 570);
  браузерный `test_vis28_29_browser_font_scale_and_overflow_indicator` (стр. 1686; Docker — skip без Chrome).
- Проверено: `N = tokens['slide']['font']['min']` читается из `design/tokens.json` (литерал N в тесте не
  используется); все `--slide-font-{title,lead,body,caption,min}` — в px и ≥ N; каждое правило `font-size`
  слайдового блока — ровно `var(--slide-*)` со значением ≥ N (литералов и `em/rem` нет); шкала 64/44/36/24
  (caption == min). Браузерная часть структурная проверка не подменяет: computed `fontSize` текстовых узлов
  ≥ `N × k` — тест есть, в образе skip с причиной.
- Детекторы: `font-size: 18px` → «не var(--slide-*)»; `--slide-font-body: 10px` → «< N»; поднятие
  `slide.font.min` выше шкалы → красный (N действительно берётся из токенов). **PASS.**

### VIS-29 — раскладка на сборке, переполнение не молчит
- Тесты: `test_vis29_layouts_are_computed_on_build` (стр. 657, `_layout_data_problems` стр. 607),
  `test_vis29_js_does_not_choose_layout_and_overflow_is_visible` (стр. 672, `_js_layout_problems` стр. 265,
  `_overflow_problems` стр. 278), `test_vis29_detectors_layout_in_js_and_hidden_overflow_are_caught` (стр. 680).
- Проверено: `layout ∈ {title, hero, columns, text}` в `data/<slug>.json::deck.slides[*]` у всех 24; поля
  `n/layout/cells/title/figures/text_chars/fragments` на месте; `layout` согласован с `figures` (title — 0,
  hero — 1, ≥2 фигур — columns) и `layout_error` (`columns_max` ровно при `figures > columns_max`, иначе нет);
  auto-колода 1:1 чтению; 24 колоды `draft=true`; сумма `deck_slides` = 513 = сумме `slides`.
- `deck.js` читает `slide.layout` (`canvas.dataset.layout = slide.layout`) и не содержит литералов/сравнений
  раскладки; переполнение: в слайдовом CSS нет `overflow: hidden/clip`, `deck.js` измеряет `scrollHeight` и
  показывает `.deck-overflow` «Переполнение…»; браузерный тест видимого индикатора есть (skip без Chrome).
- Детекторы: выбор layout в JS (`figures > 1 ? 'columns' : 'text'`), `overflow: hidden` в CSS, пропавший
  `deck-overflow` — красные. **PASS.**

### VIS-30 — герой
- Тесты: `test_vis30_hero_conditions_on_built_data` (стр. 846, `_hero_data_problems` стр. 781,
  `_hero_svg_checks` стр. 811, `_hero_svg_font_problems` стр. 835), `test_vis30_synthetic_layout_rules`
  (стр. 895), `test_vis30_detector_mutant_hero_caught` (стр. 952),
  `test_vis30_detector_hero_svg_font_below_n_is_caught` (стр. 982).
- Проверено на корпусе: hero-слайд есть (1 — l08, n = 18), у него ровно 1 фигурная ячейка, `figures == 1`,
  `text_chars = 147 ≤ 280`, пропорция > 1.2; SVG-герой в бандле найден, его кегль в слоте 24.681 ≥ N;
  проверки не вакуумны (`assert heroes`, `assert checks`).
- Синтетика: `title` (0 фигур + ATX), `hero` (1 широкая фигура + короткий текст), квадрат не hero, текст сверх
  лимита не hero, неизвестная пропорция (PNG без размеров) не hero (fallback `text`), 2 фигуры → `columns` без
  ошибки, `> columns_max` → `columns` + `layout_error: "columns_max"`, plotly-пропорция из `layout.width/height`,
  marked-колода (только помеченные ячейки, `fragments`, `draft=false`).
- Детекторы: hero с 2 фигурами, квадрат, текст сверх лимита, SVG-кегль ниже порога слота — красные; на пороге
  `border = N × 900 / slot_w` — чисто. **PASS.**

### VIS-35 — переключение «Слайды ↔ Чтение»
- Тесты: `test_vis35_button_key_switch_and_static_reading` (стр. 1011, `_switch_problems` стр. 292,
  `_read_static_problems` стр. 336), `test_vis35_detectors_reload_app_destruction_and_read_static_are_caught`
  (стр. 1033), браузерный `test_vis35_browser_switch_scroll_theme_and_key` (стр. 1596; skip без Chrome).
- Проверено: в `read.html` кнопка `#btn-slides` (`type="button"`, текст «Слайды ↔ Чтение»), `<script
  type="module" src="js/deck.js">` стоит **до** `js/read.js`, `js/read.js` — последний скрипт (ENV-104), inline
  `<script>` нет; `deck.js` — отдельный ES-модуль, импортирует ровно `./render.js` и `./theme.js`, fetch ровно
  `manifest.json` и `data/' + s + '.json'`; в `deck.js` нет `location.reload`/`location.href`, клавиша `P`
  (`ev.key === 'p' || ev.key === 'P' || ev.code === 'KeyP'`) с защитой
  `textarea, input, select, button, a, summary, [contenteditable], [role="slider"]`; `scrollY` сохраняется и
  восстанавливается (`window.scrollTo`), DOM `#app` не разрушается; `read.js` остаётся статикой: импорты ровно
  `./render.js`+`./theme.js`, fetch ровно `manifest.json`+`data/' + s + '.json'`, `readStatic: true`, нет
  `kernel/server.json/▶/runControls/WebSocket/autorun`, `./deck.js` не импортируется; в `index.js` нет
  `presenter.html/audience.html/Вести/.lesson-action` (ENV-84).
- Детекторы: `location.reload`, разрушение `#app`, отключение клавиши P, перестановка `read.js`/`deck.js`,
  inline-`<script>`, новый импорт/fetch/ядро в `read.js` — красные. **PASS.**

### VIS-36 — переходы слайд ↔ чтение
- Тесты: `test_vis36_transitions_structural` (стр. 1057, `_transition_problems` стр. 355, `_history_problems`
  стр. 323), `test_vis36_target_cells_are_in_slide_and_exist` (стр. 1065),
  `test_vis36_detector_mutant_non_interactive_or_no_hook_is_caught` (стр. 1085), браузерный
  `test_vis36_browser_slide_to_reading_cell_and_back` (стр. 1648; skip без Chrome).
- Проверено: `deck.js` использует `data-cell`, `data-slide` (реальное чтение `getAttribute('data-slide')`),
  `#cell-`, `slide.cells`, `cell.interactive` и первую ячейку `cells[0]`; цель перехода — ячейка интерактива или
  первая ячейка слайда (на корпусе: у всех 513 слайдов цель внутри `slide.cells` и `data.cells`, пустых слайдов
  нет); URL `?view=slides&slide=<n>#<slug>` (`location.hash`), `pushState/replaceState/popstate`; на слайдах нет
  `kernel.js/widgets.js/server.json/▶/runControls/precomputedInteract`.
- Детекторы: без `cell.interactive`, без `data-cell`, без чтения `data-slide`, без первой ячейки, с `▶`/`runControls`,
  без `popstate`/`pushState`/URL — красные. **PASS.**

### VIS-37 — отсутствие лишнего
- Тесты: `test_vis37_no_print_sync_timer_and_protected_files` (стр. 1101, `_extra_product_problems` стр. 371),
  `test_vis37_detectors_print_broadcast_new_storage_are_caught` (стр. 1126).
- Проверено: в `app.css`, `deck.js`, `read.html` нет `@media print`, `@page`, `BroadcastChannel`, `localStorage`,
  `sessionStorage`, `WebSocket`, `IndexedDB`, `setInterval`, `setTimeout`, `SharedWorker`, `EventSource`,
  `sendBeacon`; `deck.js` без таймеров и хранилищ; `localStorage` в `read.js` — существующее поведение чтения
  (раскрытия/оглавление), не новое; новых зависимостей нет (`package.json`/`env/vendor` не в диффе — VIS-70).
  Protected-список путей задачи (presenter/audience/read/render/index/serve, ENV-07/20/26/45/27/10/23/51,
  `test_VIS09a.py`) не задет; `tests/test_VIS09a.py` и `reports/tester-VIS-09a.md` из чужого `5f31ce7` в задачу
  не входят.
- Детекторы: `@media print`, `@page`, `BroadcastChannel`, `localStorage`, `setInterval`, `setTimeout` — красные.
  **PASS.**

### VIS-70 — границы (включая круг 2)
- Тесты: `test_vis70_task_diff_within_allowed_paths` (стр. 1138), `test_vis70_detector_lists_and_synthetic_history`
  (стр. 1184, `_synth_repo` стр. 1163; helpers `_topical_commits` стр. 402, `_closing_commit` стр. 417,
  `_start_commit` стр. 429, `_task_commits` стр. 503, `_task_paths` стр. 517).
- Дыра круга 1 закрыта: старый `_closing_commit` = первый коммит с `tests/test_VIS09b.py` (`3bb9ad1`) не видел
  `4d855ab` и круг 2 `ee2d221`; теперь конец **заморожен** на `ROUND2_CLOSING = 'ee2d221'`, START —
  `TASK_START = '54b4ff4'` (родитель `3bb9ad1`), а пути задачи — объединение диффов коммитов темы `VIS-09b:` в
  диапазоне `START..ee2d221` (`3bb9ad1`, `4d855ab`, `ee2d221`), поэтому чужие коммиты `VIS-09a` внутри диапазона
  (`5f31ce7`, `tests/test_VIS09a.py`, `reports/tester-VIS-09a.md`) в дифф не попадают.
- `ALLOWED_RX` дополнен `^tests/test_VIS01\.py$` (круг 2), `FORBIDDEN_RX` исключает его из запрета прочих тестов;
  в тесте проверяется вхождение `tests/test_VIS01.py` в дифф и отсутствие `tests/test_VIS09a.py`/
  `reports/tester-VIS-09a.md`. Факт: дифф задачи = все пути ∈ разрешённых, запрещённых нет.
- Детекторы: списки путей; синтетическая история с чужими коммитами `VIS-09a` внутри диапазона (не входят),
  круг 2 (`tests/test_VIS01.py`) входит, путь после закрывающего не входит; мутант с `env/js/read.js` и
  `figures/l02/manifest.json` в коммитах задачи — красный. **PASS.**

### VIS-71 — данные чтения и сборка не задеты
- Тесты: `test_vis71_reading_data_and_manifest_unchanged` (стр. 1266, `_reading_data_problems` стр. 1239),
  `test_vis71_detector_mutants_schema_slides_deck_slides_are_caught` (стр. 1287).
- Проверено: `manifest["schema_version"] == 2`, `data["schema_version"] == 2` у всех 24; `sum(l['slides']) == 513`;
  `deck_slides == len(data['<slug>'].deck.slides)`; строка сборки `env: lessons 24, slides 513` в
  `built_site.proc.stdout`; 24 `figures/*/manifest.json` с единым `tool_sha256`; в диффе задачи нет `figures/**`,
  `site/build_site.py`, `env/js/read.js`, `env/js/render.js`.
- Детекторы: `schema_version=3`, `slides+1`, расхождение `deck_slides`, `schema_version=3` в data — красные.
  **PASS.**

### VIS-72 — колода только из ячеек
- Тесты: `test_vis72_deck_only_from_cells` (стр. 1323, `_deck_cell_problems` стр. 1308),
  `test_vis72_detector_cell_outside_and_second_text_are_caught` (стр. 1366).
- Проверено: каждый `deck.slides[*].cells` ⊆ индексов `data.cells`, ячеек роли `notes`/`skip` в колоде нет;
  `title` — ATX-заголовок первой markdown-ячейки либо `"Слайд {n+1}"`; `source` каждой ячейки колоды совпадает
  с ноутбуком (все 513 слайдов × все ячейки, 24 занятия); в `env/` нет файлов «текста для слайда» (единственный
  файл с `slide|deck` в имени — `env/js/deck.js`).
- Детекторы: индекс вне `data.cells`, ячейка `notes` в колоде — красные. **PASS.**

### VIS-73 / круг 2 — ре-бейзлайн VIS-3 под секцию `slide`
- Тесты (`tests/test_VIS09b.py`): `test_vis73_tokens_keys_and_vis3_rebase` (стр. 1511,
  `_schema_keys` стр. 1393, `_vis73_static_problems` стр. 1404, `_vis01_rebase_problems` стр. 1473,
  `_function_span` стр. 1454), `test_vis73_vis3_test_is_red_on_extra_top_key_and_missing_slide` (стр. 1526,
  `_load_vis01` стр. 1504), `test_vis73_detectors_removed_slide_and_weakened_palette_are_caught` (стр. 1547).
- Проверено: `list(tokens) == ['version', 'themes', 'color-scheme', 'system', 'figure', 'palette', 'roles',
  'slide']` (8 ключей), порядок = `SCHEMA_KEYS` в `design/build_tokens.py` (8, `slide` последний); секция
  `slide` — dict; `tests/test_VIS01.py::test_inv_3_vis3_tokens_equal_fixture` ожидает те же 8 ключей и сохраняет
  проверки палитры `themes.light/dark/system`, шрифтовых пар `FONT_PAIR_VALUES`, `system == 'dark'`,
  `version == 1`, байт-равенства `app.css` от `:root,`; стражи VIS-1/VIS-2/VIS-22 (ревизия 8)/VIS-23/VIS-24 на
  месте; правка `tests/test_VIS01.py` круга 2 (дифф от `4d855ab`) — только докстринг и одна строка
  `assert list(tokens) == [...]`, иных изменений нет.
- Детекторы: (1) убран `'slide'` из ожиданий VIS-3 → статический детектор красный; (2) 9-й верхний ключ в
  `tokens.json` → красный; (3) `SCHEMA_KEYS` без `slide` → красный; (4) удалена проверка палитры light в VIS-3 →
  красный статический и diff-детектор; поведенчески: сам `test_inv_3_vis3_tokens_equal_fixture` зелёный на
  исходных токенах и падает с `AssertionError` на 9 ключах и на 7 (без `slide`). **PASS.**

## Прогоны

### (a) Полный блок брифа, Docker
Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS09b.py tests/test_ENV01.py tests/test_VIS01.py tests/test_VIS02b.py tests/test_VIS06.py tests/test_VIS07.py tests/test_ENV10.py tests/test_ENV23.py tests/test_ENV26.py tests/test_ENV51.py tests/test_ENV20.py tests/test_ENV07.py tests/test_ENV34e_b.py tests/test_ENV56b.py tests/test_ENV55.py tests/test_ENV60.py tests/test_ENV45.py tests/test_ENV27.py tests/test_VIS03.py tests/test_VIS04.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis09b-a.log`; дословный хвост:
```
SKIPPED [3] tests/test_VIS09b.py:1587: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS02b.py:657: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [3] tests/test_VIS06.py:181: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [3] tests/test_VIS07.py:444: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [3] tests/test_VIS07.py:655: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [4] tests/test_ENV26.py:371: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
SKIPPED [4] tests/test_ENV51.py:566: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
SKIPPED [1] tests/test_ENV51.py:671: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
SKIPPED [1] tests/test_VIS03.py:204: docker недоступен: импорт в образе course-tests не проверить
384 passed, 23 skipped, 2 deselected in 1070.83s (0:17:50)
```
EXIT=0. Точечный прогон `tests/test_VIS09b.py` до полного блока: `29 passed, 3 skipped in 74.81s` (лог
`%TEMP%\vis09b-quick2.log`).

### (b) После коммита тестера (`e11a915`), чистое дерево, Docker
Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS09b.py tests/test_VIS01.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Дерево перед прогоном чистое (`git status --short` пуст). Лог `C:\Users\Ivano\AppData\Local\Temp\vis09b-b.log`;
дословный хвост:
```
SKIPPED [3] tests/test_VIS09b.py:1587: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
87 passed, 3 skipped in 144.45s (0:02:24)
```
EXIT=0.

### (c) Нативно после Docker (`.venv-tests`, `PYTHONUTF8=1`)
```
design/tokens.json: OK
RC_TOKENS=0
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 513
RC_SITE=0
```
(лог `site/build_site.py` — `%TEMP%\vis09b-c.log`; `design/build_tokens.py --check` — rc=0).

## Расхождения с кодером / спекой

1. **VIS-70 в круге 1 не видел круг 2 (дыра закрыта тестером).** `_closing_commit` замораживал конец на
   `3bb9ad1` (первый коммит с `tests/test_VIS09b.py`), поэтому `4d855ab` и `ee2d221` (ре-бейзлайн VIS-3) в дифф
   не входили, а `tests/test_VIS01.py` не был в `ALLOWED_RX`/исключении `FORBIDDEN_RX`. Исправлено: конец
   заморожен на `ee2d221`, START `54b4ff4`, пути — объединение коммитов темы `VIS-09b:` в диапазоне (чужой
   `5f31ce7` `VIS-09a` внутри диапазона не входит), `tests/test_VIS01.py` разрешён, тест проверяет вхождение
   круга 2 и отсутствие чужих путей `VIS-09a`.
2. **VIS-37: `tests/test_VIS01.py` в protected-списке круга 1.** С кругом 2 путь разрешён (одна строка
   ре-бейзлайна VIS-3), поэтому убран из protected; границы правки сторожит VIS-73 (diff от `4d855ab` — только
   докстринг + строка ожидаемых ключей; палитра/шрифты/`:root,` и VIS-1/2/22/23/24 на месте).
3. **Числа раскладок в `reports/coder-VIS-09b.md` не сходятся с фактом.** В отчёте кодера: «`title` 143,
   `columns` 46, `text` 202, `hero` 1» (сумма 392 ≠ 513). Фактически на HEAD: `title` 203, `columns` 48,
   `text` 261, `hero` 1 (сумма 513); `layout_error = "columns_max"` — 21; `draft` — 24; `deck_slides` — 513.
   Реализация от этого не страдает (тесты и `deck` корректны), расхождение — только в тексте отчёта кодера
   (не тестерский путь; рекомендовано поправить при ревью/закрытии).
4. **Браузерные части VIS-28/29/35/36 — skip в образе.** Как и предусмотрено спекой (в `course-tests` нет
   Chrome/Edge); структурные части всех инвариантов зелёные, браузерные тесты присутствуют и не подменены
   «зелёной без проверки» (в VIS-30 добавлены `assert heroes`/`assert checks`; структурные детекторы
   обязательны). Ручная проверка в Chrome — за форманом/ревьюером.
5. **`data/l16.json` ≈ 3,75 МБ.** Теста/лимита на размер `data/<slug>.json` нет; ENV-21/47 ограничивают
   `figures/*/interact` (не задеваются). Оценка: приемлемо; при желании — отдельная задача бюджета данных
   (вне 09b).
6. **`read.html` порядок скриптов** — `js/deck.js` до `js/read.js`, как требует ENV-26/ENV-104 (уточнение
   спеки круга 2 Т.5 п.1); `deck.js` от порядка не зависит. Проверено тестом VIS-35 и прогоном ENV-26/51.
7. **`tests/test_VIS01.py` тестером не правился.** Ре-бейзлайн (`'slide'` в ожиданиях, 7→8) уже внесён
   коммитом `ee2d221`; проверено, что проверки VIS-3 не ослаблены (diff от `4d855ab` — только docstring и одна
   строка), VIS-22/VIS-23/VIS-24/ VIS-1/2 зелёные в (a).

## Итог

**ALL_PASS.** VIS-27 (холст 16:9 из токенов, `--slide-*` до `:root,`, `k = min(vw/w, vh/h)`, `scale(k)`, без
литералов), VIS-28 (N из токенов, все `font-size` слайдов — `var(--slide-*)` ≥ N; headless skip), VIS-29
(`layout` на сборке, 24 колоды auto/draft, 513 слайдов, 21 `columns_max`, JS не выбирает layout, переполнение
видимо; headless skip), VIS-30 (hero 1 — l08/18, 1 фигура, текст ≤ 280, aspect > 1.2, SVG-кегль в слоте
24.681 ≥ 24; детекторы), VIS-35 (кнопка/P, без reload, состояние, `read.js` статика, «Вести» нет), VIS-36
(переходы по `data-cell`/`data-slide`/`#cell-N`, URL/история, ядра на слайдах нет), VIS-37 (нет печати/таймеров/
синхронизации/новых хранилищ; presenter/audience и стражи не тронуты), VIS-70 (дифф `54b4ff4..ee2d221` по
коммитам темы VIS-09b ⊆ разрешённых, круг 2 виден, чужой VIS-09a исключён), VIS-71 (чтение не изменилось:
schema 2, 513, `deck_slides` согласован, 24 фигурных манифеста с единым `tool_sha256`, `site/build_site.py` не
тронут), VIS-72 (колода только из ячеек, второго текста нет), VIS-73 (8 ключей `tokens.json` = `SCHEMA_KEYS`,
VIS-3 ожидает 8 и не ослаблен, детекторы мутантов и поведенческий прогон). Провалов нет.

## Круг 2 (2026-12-19) — браузерный тест кегля и KaTeX-распорки; VIS-35 после фикса кодера

**Повод:** FIX ревьюера (`reports/reviewer-VIS-09b.md`, блокирующее 2): браузерный тест VIS-28/29
(`test_vis28_29_browser_font_scale_and_overflow_indicator`) обходил TreeWalker'ом все текстовые узлы
`.deck-canvas`, включая внутренние распорки KaTeX `.vlist-s` (`\u200b`, `font-size: 1px`), и давал ложный
`minSize=1px`; реализация корректна (видимый текст 36/24/44.8 px ≥ 24×k). Блокирующее 1 (VIS-35, сохранение
слайда) исправлено кодером в `9ae9461`; проверено тем же браузерным тестом.

**HEAD при проверке:** `9ae9461` (фикс кодера VIS-35) + рабочая правка тестера в `tests/test_VIS09b.py`
(коммит тестера — ниже). Ветка `autonomous-merged`. Утечек `python -m http.server 8010` не обнаружено
(`Get-CimInstance Win32_Process`, свой PID и оболочки исключены); процессы на 8765 не трогались. Файлы
реализации (`env/`, `design/`), `specs/**`, `tests/test_ENV01.py` тестером не правились.

### Что исправлено в тесте VIS-28/29 (`tests/test_VIS09b.py`)

- Замер кегля вынесен в `_FONT_FACTS_JS`: TreeWalker по `.deck-canvas`, но в минимум попадает только
  **видимый** текст. Не считаются:
  - KaTeX-распорки `.vlist-s`/`.strut` (внутри нулевой пробел `\u200b`, `font-size: 1px`);
  - текстовые узлы, у которых после удаления zero-width/форматирующих символов (`\u200b-\u200f`,
    `\u2028-\u202f`, `\u2060`, `\ufeff`) и `trim()` не осталось видимых символов;
  - скрытая MathML-копия формулы `.katex-mathml` (`clip: rect(1px,1px,1px,1px)`, `position: absolute`);
  - узлы с `display: none` или `visibility: hidden|collapse` (на самом элементе или предке).
- `aria-hidden` намеренно **не** используется как признак невидимости: замер на реальных слайдах показал,
  что у KaTeX видимая HTML-копия формулы (`.katex-html`) сама помечена `aria-hidden="true"` (для
  скринридеров), а скрытая MathML-копия — нет; фильтр по `aria-hidden` выкинул бы видимый текст формулы и
  ослабил бы тест. Исключена именно скрытая копия `.katex-mathml`; видимый текст формулы проверяется.
- Тест не ослаблен: по-прежнему требуется `minSize ≥ N × k - 0.5`, где `N = tokens['slide']['font']['min']`
  (24), `k` — из `transform: scale(k)`. Слайд выбирается функцией `_formula_text_slide` — самый длинный
  `text`/`columns`-слайд, в markdown-исходнике которого есть формула (сейчас `l11`, слайд `5`,
  `text_chars = 11227`). Проверка не вакуумна: `assert facts['katex'] > 0 and facts['struts'] > 0` (на слайде
  реально есть KaTeX и его распорки), `assert facts['visibleCount'] > 0`.
- Новый браузерный тест-детектор `test_vis28_browser_visible_text_mutant_and_hidden_mutant` на том же
  слайде: базовый минимум ≥ N×k; мутант 1 — видимый `span` 10 px в `.deck-body` роняет минимум до 10 px
  (`< N×k`), тест красный; мутант 2 — тот же `span` с `display: none` не считается (`minSize` и
  `visibleCount` возвращаются к базовым); мутант 3 — видимый узел из одного `\u200b` (`font-size: 1px`, не
  `.vlist-s`) не считается. Ложный минимум 1 px из `.vlist-s` устранён.
- Прочие тесты файла не менялись; `tests/test_ENV01.py`, `tests/test_VIS01.py` не правились.

### Нативный Chrome (хост)

До правки теста (HEAD `82a43e1`, дефект теста воспроизведён; лог `%TEMP%\vis09b-t2-before.log`):
```
$ .venv-tests\Scripts\python.exe -m pytest tests/test_VIS09b.py -k "browser" -q -p no:cacheprovider -rfE
...
>               assert facts['minSize'] >= n * facts['k'] - 0.5, (facts, n)
E               AssertionError: ({'k': 0.666667, 'minSize': 1, 'overflow': 'visible', 'indicator': True}, 24)
E               assert 1 >= ((24 * 0.666667) - 0.5)

tests\test_VIS09b.py:1728: AssertionError
=========================== short test summary info ============================
FAILED tests/test_VIS09b.py::test_vis28_29_browser_font_scale_and_overflow_indicator
1 failed, 2 passed, 29 deselected in 21.48s
EXIT=1
```
Примечание: в этом исходном прогоне на неисправленном `82a43e1` браузерный VIS-35 прошёл (`2 passed`) —
падение ревьюера (`slide 2 → 3`) в этой сессии не воспроизвелось (scroll-spy в момент замера дал тот же
слайд; зависит от загрузки шрифтов/тайминга раскладки). Дефект реализации подтверждён диффом и фиксом
кодера; после фикса тест зелёный.

Только тесты кегля после правки (лог `%TEMP%\vis09b-t2-font.log`):
```
..                                                                       [100%]
2 passed, 31 deselected in 18.15s
EXIT=0
```
Все браузерные тесты после коммита кодера `9ae9461` (лог `%TEMP%\vis09b-t2-browser2.log`):
```
....                                                                     [100%]
4 passed, 29 deselected in 22.52s
EXIT=0
```
Т.е. `test_vis35_browser_switch_scroll_theme_and_key`, `test_vis36_browser_slide_to_reading_cell_and_back` и
оба VIS-28/29-браузерных — PASS. Прогон всех браузерных на рабочем дереве с фиксом кодера до его коммита —
тоже `4 passed, 29 deselected in 23.37s` (лог `%TEMP%\vis09b-t2-browser.log`).

### Docker (`course-tests:latest`)

Команда задания; дерево — `9ae9461` + правка теста (лог `%TEMP%\vis09b-t2-docker.log`):
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS09b.py tests/test_ENV01.py tests/test_VIS01.py -q -m "not slow" -p no:cacheprovider -rfEs
...
SKIPPED [4] tests/test_VIS09b.py:1587: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
87 passed, 4 skipped in 191.19s (0:03:11)
EXIT=0
```
Skip — только 4 браузерных теста VIS-09b (было 3; добавлен детектор-мутант). Структурные тесты
`tests/test_VIS09b.py`, `tests/test_ENV01.py`, `tests/test_VIS01.py` — зелёные.

### Вердикт

- **VIS-28/29: PASS.** Браузерный тест кегля теперь измеряет только видимый текст слайда: KaTeX-распорки
  `.vlist-s` (`\u200b`, 1 px) и скрытая `.katex-mathml` не дают ложного минимума; на реальном слайде с
  формулой `l11[5]` видимый минимум ≥ N×k (N = 24 из `tokens.json`, k ≈ 0.6667); мутант с видимым текстом
  10 px ловится, скрытый `display: none` и zero-width не считаются. Docker-набор зелёный (87 passed / 4
  skipped).
- **VIS-35: PASS** после фикса кодера `9ae9461` (нативный Chrome, `4 passed`; слайд при возврате из чтения
  сохраняется). Тестер правил только `tests/test_VIS09b.py`; фикс `env/js/deck.js` — коммит кодера.

---

## Круг 3 / усиление VIS-35-теста (2026-12-19)

**Повод:** необязательное замечание ревьюера круга 2 (`reports/reviewer-VIS-09b.md`, «Необязательные замечания»):
браузерный тест `test_vis35_browser_switch_scroll_theme_and_key` сверял `slide1 == slide0` на **одной** позиции
прокрутки (2500 px). На баге `82a43e1` оба входа звали scroll-spy при одном `scrollY`, поэтому тест мог пройти
на дефекте (на `82a43e1` VIS-35 однажды прошёл — см. круг 2 выше). Это дыра в регресс-защите именно дефекта
VIS-35 («состояние (слайд, scrollY чтения) сохраняется»), а не ослабление реализации.

**HEAD при проверке:** `f5fd0e4` (ветка `autonomous-merged`), дерево чистое, кроме untracked `research/`.
Правились только `tests/test_VIS09b.py` и этот отчёт. `env/js/deck.js` и прочие файлы реализации не менялись.
Утечек `python -m http.server 8010` не обнаружено (`Get-CimInstance Win32_Process`, свой PID и оболочки
исключены); процесс на 8765 не трогался. Логи — `%TEMP%\vis09b-t3-*.log`.

### Что добавлено в `tests/test_VIS09b.py`

1. **Усиленный браузерный тест `test_vis35_browser_return_keeps_slide_after_scroll_change`** (рядом с прежним
   `test_vis35_browser_switch_scroll_theme_and_key`; прежний не изменён — кнопка/клавиша P/тема/scrollY/без reload
   сохранены): сценарий `l06`, чтение прокручено на 2500 px (scroll-spy даёт слайд A = `2`), вход в «Слайды»
   кнопкой, уход в чтение клавишей `P` (проверяется, что чтение снова видно и `scrollY` восстановлен ≈ 2500),
   затем **смена позиции прокрутки** `window.scrollTo(0, 0)` (scroll-spy на верху дал бы слайд `0`), возврат
   клавишей `P` → открывается **сохранённый** слайд A (`slide=2` в URL), вид «Слайды» открыт (`deck-open`,
   `#app` скрыт), признак `window.__vis09b = 42` цел (без перезагрузки), `changed_y == 0`. Не вакуумно:
   проверяется `first['slide'] != '0'` — сценарий реально различает A и верх прокрутки.
2. **Детектор `test_vis35_browser_return_slide_detector_catches_bug`** — тот же сценарий на **копии бандла**
   в `tmp_path` (`read.html`, `manifest.json`, `js/`, `css/`, `vendor/`, `data/l06.json`, `figures/l06`), где в
   копии `deck.js` подставлено старое поведение `toggleSlides`: `openSlides(readingSlideIndex(), true)` (баг
   `82a43e1`). Тест утверждает, что на копии возврат после смены прокрутки даёт **другой** слайд (`0`, а не
   сохранённый `2`), т.е. проверка «возврат == сохранённый слайд» на баге красная. Исходный `env/js/deck.js`
   и собранный бандл не изменяются (правится только временная копия). В тесте проверяется наличие текущей
   строки `openSlides(hasSaved ? savedSlide : readingSlideIndex(), true);` в копируемом `deck.js` (если фикс
   пропадёт — детектор упадёт явно).
3. Обновлена шапка-покрытие файла (VIS-35: браузерный сценарий со сменой прокрутки и детектор-копия).

### Детерминированный детектор: на баге красный, на текущем коде зелёный

Разовый скрипт вне репозитория (`%TEMP%\vis09b_t3_detector.py`, `site_build` — во временном каталоге; лог
`%TEMP%\vis09b-t3-detector.log`, `.venv-tests`, нативный headless Chrome): тот же `_vis35_return_probe` на
текущем бандле и на копии с багом `openSlides(readingSlideIndex(), true)`; проверка усиленного теста
`returned_slide == first_slide`:
```
{
  "current": {
    "first_slide": "2",
    "left_y": 2500,
    "changed_y": 0,
    "returned_slide": "2",
    "returned_open": true,
    "returned_search": "?view=slides&slide=2",
    "strengthened_test": "GREEN"
  },
  "buggy": {
    "first_slide": "2",
    "left_y": 2500,
    "changed_y": 0,
    "returned_slide": "0",
    "returned_open": true,
    "returned_search": "?view=slides&slide=0",
    "strengthened_test": "RED: AssertionError(('возврат не сохранил слайд', '2', '0'))"
  }
}
DETECTOR_DONE
```
EXIT=0. Т.е. на баге смена прокрутки на 0 делает возврат равным `0` (пересчёт scroll-spy) — усиленная
проверка падает; на текущем коде возврат равен сохранённому `2` — проходит. Детерминированность: сравнение
идёт с `first_slide`, а не с литералом, и предварительно проверяется `first_slide != '0'`.

### Нативный Chrome (хост)

Новые тесты отдельно (лог `%TEMP%\vis09b-t3-new.log`):
```
..                                                                       [100%]
2 passed, 33 deselected in 19.41s
EXIT=0
```
Все браузерные тесты `tests/test_VIS09b.py` (лог `%TEMP%\vis09b-t3-browser.log`):
```
......                                                                   [100%]
6 passed, 29 deselected in 29.35s
EXIT=0
```
Шесть браузерных тестов: прежний VIS-35 (кнопка/клавиша/тема/scrollY), новый VIS-35 (возврат после смены
прокрутки), новый VIS-35-детектор (копия с багом), VIS-36, два VIS-28/29. Все зелёные.

### Docker (`course-tests:latest`)

Команда задания; дерево — `f5fd0e4` + правки круга 3 (лог `%TEMP%\vis09b-t3-docker.log`):
```
.............................ssssss.........................             [100%]
=========================== short test summary info ============================
SKIPPED [6] tests/test_VIS09b.py:1590: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
54 passed, 6 skipped in 146.24s (0:02:26)
EXIT=0
```
Skip — только 6 браузерных тестов VIS-09b (было 4; добавлены усиленный VIS-35 и его детектор-копия). Структурные
тесты `tests/test_VIS09b.py` и `tests/test_ENV01.py` — зелёные.

### Вердикт круга 3

- **VIS-35 (усиление теста): PASS.** Существующие проверки сохранены (прежний браузерный тест не менялся),
  добавлен детерминированный сценарий «уход в чтение → смена прокрутки на 0 → возврат открывает сохранённый
  слайд A (URL/номер, вид открыт)», и детектор на копии бандла с багом `openSlides(readingSlideIndex(), true)`.
  Приведено: на баге усиленная проверка красная (`2` → `0`), на текущем коде зелёная (`2` → `2`); нативный
  Chrome — `6 passed`; Docker — `54 passed, 6 skipped` (skip только браузерные без Chrome). Тестер правил
  только `tests/test_VIS09b.py` и этот отчёт; `env/js/deck.js` не менялся.
