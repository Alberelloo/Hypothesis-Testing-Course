# Тест-отчёт VIS-09f (круг 1, f1)

**Задача:** VIS-09f, круг 1 (f1) — stream/`execute_result` text/plain на слайдах, hero по фактическому слоту,
ADR 0047 рев. 10 (инварианты VIS-130, VIS-132, VIS-133, VIS-134; VIS-128/129/131 — f2) ·
**Спека:** `specs/VIS-09f.md` (раздел «Круг 1 (f1, 2026-12-20)») · **Роль:** тестер (`tester-vis09f`) ·
**Ветка:** `autonomous-merged` · **HEAD кодера:** `77f983a` · **База границ:** `8ebcf37` (коммит, добавивший
`specs/VIS-09f.md`) · **Дата:** 2026-12-20.
**Окружение:** Docker `course-tests:latest` — pytest-прогоны (a) и (c); нативно
`.venv-tests\Scripts\python.exe` (Python 3.13) — только браузерный прогон (b), сборка сайта и `tokens --check`
(d), вспомогательные проверки без pytest (git/AST/чтение фактов). `--basetemp` не задавался, пакеты не
устанавливались, ноутбуки/фигуры не перевыгонялись, `research/` не трогался.

## Сводка

- **VIS-130 — PASS, VIS-132 — PASS, VIS-133 — PASS, VIS-134 — PASS. Итог: ALL_PASS** (прогоны (a)–(c)
  зелёные; (d) rc 0).
- `tests/test_VIS09f.py`: **11 функций-тестов** (как у кодера; тестер новых тестовых функций не добавлял —
  расширил VIS-130 и VIS-134, см. «Изменения тестера»).
- Прогон (a), Docker, 12 файлов, `-m "not slow"`: **286 passed, 17 skipped in 1627.83s (0:27:07)** (`rc=0`).
- Прогон (b), нативно Chrome, `-k browser` (VIS-09f/b/e): **16 passed, 47 deselected in 327.97s (0:05:27)**
  (`rc=0`).
- Прогон (c), Docker, `tests/test_VIS09f.py -m "not slow" -k "not browser"`, после коммита тестера, чистое дерево:
  **8 passed, 3 deselected in 53.91s** (`rc=0`).
- Прогон (d), нативно: `site/build_site.py` → `env: lessons 24, slides 513` (`RC_BUILD=0`);
  `design/build_tokens.py --check` → `design/tokens.json: OK` (`RC_TOKENS=0`).
- Ключевые факты (прогон a/b + `site_out/vis09f/`): stream-слайдов корпуса 184, слайдов с `execute_result`
  text/plain 77, только text/plain — 5 (`l02[9]`, `l10[2/8/11/17]`), слайдов без markdown/вывода после фильтра
  — 0; HTML-таблицы `execute_result` с `text/html` остаются — **114 выводов на 73 слайдах** (118 по всем
  `data.cells` — расхождение спеки); браузер 02/16: `pre.stream`/`pre.output` = 0 на всех 36 слайдах,
  `over(02) = {1}`, `over(16) = ∅`, 02-9 без `0.16679780437430508` и с «115 520», 16-13 с forest, чтение
  `#cell-37` — `pre.output` с сырым числом и `pre.stream`; hero в корпусе `[]`, layouts title 206 / columns 38 /
  text 256 / hero 0, `l08[18]` → `text` (slot 913.47 px, `min_font` 12.854947 → 13.05 < 24; браузер
  w=434.91 → 6.21), переезд только `l08[18]`; 16-14 48/24 (`.katex` 9), 02-19 60/32 (`.katex` 4).

## По инвариантам

### VIS-130 — stream и `execute_result` только с `text/plain` не показываются на слайдах; чтение сохранено

Код (`tests/test_VIS09f.py`):

- `_vis130_js_problems` (327–350): тело `staticOutputs` в `env/js/deck.js` содержит `if (out.output_type ===
  'stream') return false;`, ветку `execute_result` с `own(data, 'text/plain') && keys.every((k) => k ===
  'text/plain')`, прежний фильтр widget-view; в теле нет `display_data`/`error`/`text/html`/`image/`
  (значит, эти выводы не отбрасываются); `env/js/render.js`/`read.js` байт-равны `8ebcf37`.
- `_static_outputs_py` (353–368): Python-зеркало фильтра для данных; `_vis130_data_problems` (371–461):
  по 24 колодам 184 stream-слайда, 77 слайдов с `execute_result` + text/plain, 5 только text/plain (точные
  `(slug, n, cell)`), 0 слайдов без markdown/вывода, HTML-выводов на слайдах 114 / слайдов 73; 02 stream-слайды
  `[9,11,12,14,15,16,18]`, 16 — `[7,13,15]`; outputs `2GdBVwDU2DAP` в данных 02 сохранены (stream +
  `execute_result` text/plain).
- `test_inv_vis130_static_js_and_reading_unchanged` (464–504): проверяет чистое дерево + детекторы `no_stream`,
  `no_er`, `drop_dd`, `drop_error`, `drop_html` (по одному мутанту `deck.js`), изменённый `render.js`/`read.js` —
  все красные; `render.js` рисует `pre.stream` и `pre.output`.
- `test_inv_vis130_corpus_filter_facts` (507–518): факты и проверки данных выше; `site_out/vis09f/stream-data-facts.json`.
- `test_inv_vis130_browser_slides_and_reading` (590–686): headless Chrome, 1280×900, все 36 слайдов 02/16
  (`_open_slide`): `pre.stream == 0`, `pre.output == 0`; `over(02) = [1]`, `over(16) = []`; 02-9 `rawNum ==
  false`, `has115520 == true`; 16-13 — видимая картинка `b10d-estimate-*`; чтение `#cell-37` — `pre.output` с
  `0.16679780437430508` и `pre.stream >= 1`; детектор (добавлен тестером): копия бандла с **identity
  `staticOutputs`** (обе ветки → `return true;`) — 02-9 снова `rawNum=true`, 02-15/16/18 снова
  `indicator=true`.

Код ключевого детектора (590, 647–676):
```python
identity = _mutant_env(
    env_dir, tmp_path, 'js/deck.js',
    "    if (out.output_type === 'stream') return false;\n"
    "    if (out.output_type === 'execute_result') {\n"
    ... "    }\n    return true;",
    '    return true;')
...
if not mut_facts['l02[9]']['rawNum']:
    problems.append('детектор VIS-130: identity staticOutputs не вернул сырое число на 02-9')
for k in (15, 16, 18):
    if not mut_facts[f'l02[{k}]']['indicator']:
        problems.append(f'детектор VIS-130: identity staticOutputs не дал переполнения 02-{k}')
```

Факты (`site_out/vis09f/browser-stream-facts.json`, прогон (b)): `over_l02: [1]`, `over_l16: []`;
`l02_9: {rawNum: false, has115520: true, stream: 0, output: 0}`; `l16_13_imgs` — `b10d-estimate-dark.svg`
455×558 px; `reading_cell37: {outputs: ["0.16679780437430508"], hasRaw: true, streams: 1}`;
`detector_identity_static_outputs`: `l02[9] {stream: 1, output: 1, rawNum: true, indicator: false}`,
`l02[15] {stream: 2, indicator: true}`, `l02[16] {stream: 2, indicator: true}`, `l02[18] {stream: 1, indicator: true}`.

**Вердикт: PASS.** Фильтр не ослаблен, чтение не тронуто, детекторы красные; 114/73 — факт HTML-таблиц
(сверка: 114 уникальных выводов на слайдах, 118 — по всем `data.cells`, включая ячейки вне слайдов).

### VIS-132 — KaTeX-пол сохранён; исключения `.mtight` нет

Код:

- `_vis132_static_problems` (690–721): `FLOOR_EXPR = "name === '--slide-font-title' && hasKatex ? min * 2 : min"`
  в `deck.js`; `hasKatex` привязан к `.katex`; CSS `.deck-canvas .katex { font-size:
  var(--slide-font-title); }`; правила `.mtight` в CSS нет; в `design/tokens.json` `slide.font` — ровно
  `{title, lead, body, caption, min}`; ADR 0047 D8 содержит `.katex`, `.mtight`, `0.5em`, `2N`, `VIS-28` и
  «пол `title ≥ 2N` — только на слайдах с `.katex`»; `_FONT_FACTS_JS` и
  `test_vis28_29_browser_font_scale_and_overflow_indicator` в `tests/test_VIS09b.py` байт-равны `8ebcf37`.
- `test_inv_132_..` (724–754): чистый источник + детекторы: снятый floor (`? min * 2 : min` → `min`), пол 2N
  для всех слайдов (`hasKatex = true`), `.mtight`-правило в CSS, правка `_FONT_FACTS_JS`, ADR без `.mtight`,
  ADR с полом «на всех слайдах» — красные.
- `test_inv_vis132_browser_katex_floor_and_detector` (757–807): 16-14 — title 48 px = 2N, body 24 px = N,
  `.katex` 9, `minSize` 24, индикатора нет; 02-19 — title 60 px, body 32 px, `.katex` 4, `minSize` 32,
  индикатора нет; `size >= N×k − 0.5` (k = 0.666667); детектор: в копии бандла floor снят → на самом длинном
  текстовом слайде с формулой (`_formula_text_slide` → `l11[5]`) `.mtight` уходит ниже `N×k − 0.5`.

Факты (`site_out/vis09f/browser-katex-facts.json`): `l16[14] {title: 48px, body: 24px, katex: 9, minSize: 24,
k: 0.666667, indicator: false}`, `l02[19] {title: 60px, body: 32px, katex: 4, minSize: 32, indicator: false}`.

**Оценка «холодного» рендера 16-14 (отдельный замер тестера, `site_out/vis09f/cold-render-facts.json`,
`cold-render-facts2.json`).** Сценарий: свежий профиль Chrome, `Network.setCacheDisabled`, прямой переход
`read.html?view=slides&slide=14#l16` (deep link). Факт: первый рендер — `title 52px`, `body 24px`, `.katex` 9,
`document.fonts.status === 'loading'`, индикатор переполнения **отсутствует**; после `fonts.ready` **без
resize** — по-прежнему `title 52px`, содержимое переполнено (`body.clientHeight` 832 vs `body.scrollHeight`/
`contentBottom` 836, 4 px), индикатора нет; `resize` → `renderSlide/autoShrink` заново — `title 48px`,
`body 24px`, переполнения нет. Тёплый заход/обычный путь (сначала чтение, шрифты загружены, затем
«Слайды») — сразу `48/24`, без переполнения. 02-19 холодный — сразу `60/32`, без переполнения.
Причина: `renderSlide()` в `env/js/deck.js` вызывает `autoShrink()` до загрузки шрифтов (`font-display:
swap`, замер идёт по fallback), а перерисовки на `document.fonts.ready` нет — это свойство
**пре-существующего** порядка «рендер → загрузка шрифтов» (VIS-09d/VIS-09e; в f1 `renderSlide`/`autoShrink`/
`contentOverflow` не менялись, изменён только `staticOutputs`). Вывод: resize в `_open_slide` — не
подгонка значения, а приведение к установившемуся состоянию после загрузки шрифтов (факт спеки 48/24
подтверждён, формулы на месте, переполнения нет); но **замечание**: холодный прямой deep link на слайд
16-14 показывает реальное видимое состояние 52/24 с переполнением на 4 px и без индикатора до
resize/смены темы. Это дефект до-VIS-09f объёма; в границах тестера (`env/**` не правится) не исправлялся —
рекомендация: отдельная задача/ADR — перерисовывать/пересчитывать `autoShrink` по `document.fonts.ready`
(или ждать шрифты до первого `renderSlide`).

**Вердикт: PASS** (VIS-132; с замечанием о холодном рендере, не входящим в инвариант f1).

### VIS-133 — hero по фактической ширине слота; `l08[18]` → text; ровно одно изображение

Код:

- `_vis133_static_problems` (809–842): `SLIDE_HERO_HEIGHT_FRAC == 0.65`, `SLIDE_HERO_BODY_H == 790.4`,
  `SLIDE_FIG_VB == 900.0`, `_cell_figure_count`; `body_h` по токенам = `canvas.h − 2·pad − title·1.15 − pad/4`
  = 790.4, `canvas.w − 2·pad` = 1728; в `env/build.py` есть `slot_w = min(limits['canvas_w'] − 2 *
  limits['canvas_pad'], SLIDE_HERO_HEIGHT_FRAC * SLIDE_HERO_BODY_H * aspect)`, условие `min_font * slot_w /
  SLIDE_FIG_VB >= limits['font_min']`, `_cell_figure_count(cell, figures, interact) == 1`,
  `'figures': len(fig_idx)` (число фигурных ячеек).
- `test_inv_vis133_hero_formula_and_corpus` (950–1058): в корпусе `heroes == []`, `layouts == {'title': 206,
  'columns': 38, 'text': 256}`; по старому правилу (слот 1728, без «одного изображения») hero ровно
  `[('l08', 18)]` и переезд — только он; `l08[18]` — `text`, aspect 1.778 ± 0.001, `slot_w` 913.5 ± 1.0,
  `12.854947·913.5/900 = 13.05 < 24` (по старому слоту 24.67 ≥ 24); 02-12/15/16 и слайд `c100` (02-18) —
  `text`, у 12/15/16 по 2 изображения; синтетика: порог по слоту aspect 2 — 21.02 (ниже → text, выше →
  hero), aspect 1.778 font 13 → text, aspect 3.9 font 12.6 → hero, cap 1728 (aspect 3.9 font 12.4 → text),
  2 изображения одной клетки → text при `figures == 1`, квадрат → text, `min_font` неизвестен → hero.
- Детекторы мутантов `build.py` (в памяти): слот 1728 → узкая фигура 12.854947 снова hero; без условия
  «одно изображение» → 2-изображенческая клетка hero; без `min(1728, …)` → aspect 3.9 / font 12.4 hero;
  чистый build на тех же входах — text/hero по правилу.
- `test_inv_vis133_browser_l08_text_and_slot_width` (1075–1104): `l08[18]` — `data-layout="text"`, фактическая
  ширина картинки в координатах холста `w`, `12.854947·w/900 < 24`.

Факты (`site_out/vis09f/hero-facts.json`, `browser-hero-l08-18-facts.json`): `heroes: []`, `layouts: {title:
206, columns: 38, text: 256}`, `old_rule_heroes: [["l08", 18]]`, `l08_18: {layout: "text", aspect: 1.778,
min_font: 12.854947, slot_w: 913.46528, font_in_slot: 13.047275…}`; браузер: `layout: "text"`, `k: 0.666667`,
`w: 434.9060`, `h: 244.6092`, `min_font: 12.854947`, `font_in_slot: 6.21188… < 24`.

**Вердикт: PASS.**

### VIS-134 — границы и стражи VIS-09f

Код и проверки:

- `_start_commit` (1118–1125) — первый коммит, добавивший `specs/VIS-09f.md` → `8ebcf37` (`assert
  start.startswith(BASE)`); `_closing_commit` (1127–1140) — последний коммит темы `VIS-09f:`, меняющий
  `tests/test_VIS09f.py`; `_task_commits` (1142–1160) — коммиты `^VIS-09f:`, кроме чисто учётных
  (`IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`, `specs/VIS-09f.md`).
- `test_inv_vis134_boundary_task_diff_and_frozen_corpus` (1283–1356): каждый коммит задачи и объединённый
  дифф ⊆ `ALLOWED_RX` (разрешённые пути f1) и не содержит `FORBIDDEN_RX`; `REQUIRED_PATHS` (в т.ч.
  `reports/coder-VIS-09f.md`) в диффе; учётные пути в дифф задачи не попали; `git diff --name-only 8ebcf37
  HEAD` не трогает замороженные префиксы (`1. Дизайн…/`, `figures/`, `design/`, `course_viz/`, `site/`,
  `reports/viz-figures.json`, `tests/exec_helpers.py`); sha `c100-light/dark.svg` и `reports/viz-figures.json`
  равны `8ebcf37`; `tool_sha256` l02 == `25a05e1e…` и `TOOL_SHA` в `test_VIS09c.py` прежний; счётчики:
  schema 2, 24 занятия, 513 чтение, 500 колода, 02 20 / 16 16, помеченных 39/21; `test_ENV01` — блок VIS-09f
  ровно 4 строки (каждая по 1 разу), diff от `8ebcf37` ровно `+3/-0`.
- `test_inv_vis134_detector_synthetic_history` (1359–1399): синтетический git-репозиторий: коммит задачи с
  запрещённым путём (`figures/runner.py`) ловится; «учётный» коммит с не-учётным путём не игнорируется;
  окно `VIS-09f:` исключает учётные коммиты и «после»-коммиты.
- `test_inv_vis134_detector_lists` (1402–1431): разрешённые пути проходят; запрещённые (ноутбуки, figures,
  design, `env/css|js/render|read|manifest`, чужие тесты/спеки/отчёты, бэклог/PROGRESS) — forbidden.
- `test_inv_vis134_guards_not_weakened_and_detectors` (1434–1490) + `_guard_problems` (1220–1281):
  `_VIS09B_ALLOWED_FNS` == точному множеству `VIS09B_ALLOWED_FNS`, `_VIS09C_ALLOWED_FNS` == `VIS09C_ALLOWED_FNS`,
  `VIS09F_ENV01_BASE == '8ebcf37'`, `VIS09C_VIS09F_FNS` == `VIS13_VIS09F_FNS`, `VIS09C_REBASELINE_FNS` и
  `VIS09C_VIS09D_FNS` не расширены; `_vis09c_guard_problems` ловит правку VIS-80 и новую функцию вне
  allowlist; `_vis09b_guard_problems` ловит правку VIS-35, `_FONT_FACTS_JS`, новую функцию; VIS-106 ловит
  правку VIS-80 и лишнюю функцию; `_env01_guard_problems`: удаление строки VIS-09e/VIS-09f и лишняя строка —
  красные; `_FONT_FACTS_JS` и браузерная функция VIS-28 байт-равны `8ebcf37`; `vis82_cell_problems(src82) == []`
  (кортеж `('c15','c18','c100')`, без `c101`); protected-функции VIS-79/80/83/99 и переменные
  `C100_LIGHT/C100_DARK/TOOL_SHA/REPORT_TOTALS` байт-равны `8ebcf37`; VIS-99-функции `test_VIS08a.py` не
  тронуты; детекторы ослабления: расширение `_VIS09C_ALLOWED_FNS`, расширение `VIS09C_VIS09F_FNS`,
  `return []` в `_vis09c_guard_problems` и в `vis106_unchanged_problems`, правка VIS-28, правка VIS-80 —
  красные. Дополнительно (тестер): `_vis13_guard_problems` (test_VIS09e) при правке test_VIS09c требует
  `VIS09C_VIS09F_FNS` и при отсутствии ловит, а правку test_VIS13 без test_VIS09c не пропускает.

Подтверждение `VIS09C_VIS09F_FNS` по диффу (`git diff 8ebcf37 77f983a -- tests/test_VIS09c.py`, AST
верхнеуровневых узлов): изменены/добавлены ровно **6** функций —
`_cell_image_count`, `_deck_of_svg`, `_hero_slot_w`, `_vis82_problems`,
`test_inv_vis82_hero_requires_svg_font_at_least_n`, `test_inv_82_detector_hero_low_svg_font_caught` — совпадает
с `tests/test_VIS13.py::VIS09C_VIS09F_FNS` до имени (проверено независимым AST-диффом; `vis82_cell_problems == []`).
_(Замечание: `test_inv_vis82_hero_requires_svg_font_at_least_n` входит и в `VIS09C_REBASELINE_FNS` — пересечение
безвредно, множество изменённых `_expected_title` ∪ `_vis78_problems` ∪ ... всё равно точное; `test_VIS13`
`test_vis106_vis09d_title_fns_allowed_but_vis80_vis83_guarded` зелёный.)_

Дифф темы: `338be82` — только `specs/VIS-09f.md` (учётный, в дифф задачи не входит); `77f983a` — 16 путей,
все ⊆ разрешённых f1: `docs/decisions/0034-lecture-environment.md`, `docs/decisions/0047-visual-language.md`,
`env/README.md`, `env/build.py`, `env/js/deck.js`, `reports/coder-VIS-09f.md`, `tests/README.md`,
`tests/test_ENV01.py`, `tests/test_VIS01.py`, `tests/test_VIS09a.py`, `tests/test_VIS09b.py`,
`tests/test_VIS09c.py`, `tests/test_VIS09e.py`, `tests/test_VIS09f.py`, `tests/test_VIS11.py`,
`tests/test_VIS13.py`; `tests/test_VIS09d.py`, `tests/test_AI_core_untouched.py`, `tests/test_ENV58.py`,
`tests/test_ENV68.py`, `tests/test_VIS08a.py`, ноутбуки, `figures/**`, `design/**`, `course_viz/**`, ADR вне
0047 D8/0034 D3.1, бэклог/PROGRESS — не в диффе.

**Вердикт: PASS.**

## Прогоны

Утечки `python -m http.server 8010` перед прогонами проверены (`Get-CimInstance Win32_Process`, фильтр по
`CommandLine`, исключая свой PID и оболочки): процессов с портом 8010 нет; единственные найденные
`http.server` — `8765` (не трогались).

### (a) Целевой блок, Docker, дерево кодера + текущие правки тестера

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS09f.py tests/test_VIS09b.py tests/test_VIS09c.py tests/test_VIS09e.py tests/test_VIS11.py tests/test_VIS01.py tests/test_VIS09a.py tests/test_VIS13.py tests/test_ENV01.py tests/test_AI_core_untouched.py tests/test_ENV68.py tests/test_VIS08a.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `%TEMP%\vis09f-t-a.log`; дословные последние строки:
```
SKIPPED [3] tests/test_VIS09f.py:529: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [6] tests/test_VIS09b.py:1725: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS09e.py:573: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [4] tests/test_VIS09e.py:431: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS09e.py:888: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS09e.py:1150: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS08a.py:720: build.py --verify требует docker-образа
286 passed, 17 skipped in 1627.83s (0:27:07)
```
(`rc=0`; прогон (a) начат до финальных правок тестера в `tests/test_VIS09f.py` (`_guard_problems` —
детекторы `_vis13_guard_problems`, ожидание `.deck-title` в `_open_slide`); они проверены прогоном (c).)

### (b) Chrome нативно, браузерные проверки VIS-09f/b/e

Команда:
```
$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe -m pytest tests/test_VIS09f.py tests/test_VIS09b.py tests/test_VIS09e.py -k browser -q -p no:cacheprovider -rfE
```
Лог `%TEMP%\vis09f-t-b.log`; дословные последние строки:
```
................                                                         [100%]
16 passed, 47 deselected in 327.97s (0:05:27)
```
(`rc=0`; факты — `site_out/vis09f/`.)

### (c) После коммита тестера, Docker, чистое дерево

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS09f.py -q -m "not slow" -k "not browser" -p no:cacheprovider -rfEs
```
Лог `%TEMP%\vis09f-t-c.log`; дословные последние строки:
```
........                                                                 [100%]
8 passed, 3 deselected in 53.91s
```
(`rc=0`; дерево чистое — коммит тестера `VIS-09f: круг 1 — тесты VIS-130/132/133/134 и отчёт тестера`,
untracked `research/` — чужой.)

### (d) Нативно: сборка сайта и токены

Команда:
```
$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe site\build_site.py
$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe design\build_tokens.py --check
```
Лог `%TEMP%\vis09f-t-d.log`; дословные последние строки:
```
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 513
RC_BUILD=0
design/tokens.json: OK
RC_TOKENS=0
```

## Изменения тестера

| Файл | Изменение |
|---|---|
| `tests/test_VIS09f.py` | VIS-130: в `_vis130_data_problems` добавлены проверки факта HTML-таблиц (114 выводов `text/html` на 73 слайдах остаются) и поля фактов; в `test_inv_vis130_browser_slides_and_reading` — браузерный детектор «бандл с identity `staticOutputs`» (02-9 снова показывает сырое число, 02-15/16/18 снова переполнены) и его факты; VIS-134: в `_guard_problems` — две проверки `_vis13_guard_problems` (требует `VIS09C_VIS09F_FNS` при правке test_VIS09c; ловит правку test_VIS13 без test_VIS09c); `_open_slide` ждёт `.deck-title` вместо `.deck-cell` (на title-only слайдах 02/16 `.deck-cell` нет — старый `_wait` всегда ждал 20 с впустую на каждом таком слайде; инварианты не менялись, браузерный прогон (b) ускорился с 545.58 с у кодера до 327.97 с); докстринги. Итог: 11 тестов, ни один инвариант/детектор не ослаблен. |
| `tests/README.md` | в строку истории VIS-09f добавлена фраза о правках тестера (HTML-факты 114/73, детектор identity `staticOutputs`, 11 тестов). |
| `reports/tester-VIS-09f.md` | этот отчёт. |

Иные файлы (`tests/test_VIS09b/c/d/e/11/01/09a/13.py`, `test_ENV01.py`, `env/**`, ADR, ноутбуки, `figures/**`,
`specs/**`, бэклог, PROGRESS) — не правились; `tests/test_VIS09d.py` не менялся (зелёный в (a)).

## Расхождения и замечания

1. **HTML-таблицы: 114 против 118.** Спека (У.1) называет 118 `execute_result` `text/html`+`text/plain` на 73
   слайдах; по собранным данным на слайдах — **114 уникальных выводов на 73 слайдах** (118 — по всем
   `data.cells`, включая ячейки, не входящие в слайды). Фильтр их не затрагивает; тест VIS-130 пинит 114/73
   как факт «остались», 184/77/5/0 — как фильтр. Расхождение спеки, не дефект.
2. **Холодный рендер 16-14 (см. VIS-132).** Прямой cold deep link `?view=slides&slide=14#l16` даёт 52/24 +
   переполнение 4 px без индикатора до resize (получается по `document.fonts.ready` — нет); после `resize` и в
   тёплом сеансе — 48/24, без переполнения. Не `подгонка` теста, а пре-существующий дефект порядка
   «рендер → шрифты» (в f1 `deck.js::renderSlide/autoShrink` не менялись). Замечание для ревьюера/формана:
   отдельная задача — перерисовка/пересчёт `autoShrink` по `document.fonts.ready`; в границах тестера
   `env/**` не правится.
3. **Каскадная таблица спеки** не называла `_vis13_guard_problems` и проверки VIS-126 (`hero == []`); кодер
   обновил их без ослабления (проверено: `_vis13_guard_problems` теперь требует `VIS09C_VIS09F_FNS`, VIS-126
   ждёт `heroes == []` и ловит мутант `l08[18]` text→hero). Тестер добавил детекторы к `_vis13_guard_problems`.
4. **`_open_slide` и title-only слайды.** Старое ожидание `.deck-cell` на 12 пустых title-слайдах 02/16
   всегда упиралось в 20-секундный таймаут (не ошибка, но лишние ~4 мин в браузерном прогоне); заменено на
   `.deck-title` (есть на любом слайде; `renderSlide` синхронный).
5. **Детектор KaTeX-пола** (VIS-132) проверяет связывающий пол слайд `l11[5]` (на 16-14 снятие пола не
   меняет исход: слайд и так останавливается на 48 = 2N) — как и описано в спеке/отчёте кодера.
6. Ноутбуки, фигуры, `TOOL_FILES`, `design/**`, `course_viz/**`, `tests/test_AI_core_untouched.py`,
   `tests/test_ENV58.py`, `tests/test_ENV68.py`, `tests/test_VIS08a.py`, `reports/viz-figures.json` — не
   изменены (подтверждено `git diff --name-only 8ebcf37 HEAD` и прогоном (a)).

## Итог

**ALL_PASS.** VIS-130 — PASS (фильтр, чтение, данные 184/77/5/0 + 114/73, браузер 02/16, детекторы включая
новый браузерный identity `staticOutputs`); VIS-132 — PASS (пол 2N только при `.katex`, `.mtight` 0.5em,
VIS-28 байт-равен базе, ADR D8 рев. 10, 16-14 48/24, 02-19 60/32, детектор floor; замечание о холодном
рендере); VIS-133 — PASS (формула/константы, `l08[18]` → text, hero `[]`, layouts 206/38/256/0, синтетика,
браузер w=434.91 → 6.21, детекторы); VIS-134 — PASS (границы 8ebcf37..закрывающий ⊆ разрешённых путей, замороженные
области и счётчики, `test_ENV01` +3/-0, стражи не ослаблены, `VIS09C_VIS09F_FNS` = 6 функций точно).
Провалов нет; единственное замечание — холодный deep link 16-14 (пре-существующее, вне границ f1).

---

## Круг 2 (f2, 2026-12-20): разбивка 02-1/16-14, 4 метки, 15 `metadata.id`, слой `PINNED_EDITS_VIS09F`, перевыгонка 02/16

**Задача:** VIS-09f, круг 2 (f2); спека `specs/VIS-09f.md` (раздел «Круг 2 (f2, 2026-12-20)»); база `1ab6539` (f1),
коммит спеки f2 `35bab50`, коммит кодера `24eda7b` (19 файлов, +2023/−501); дерево чистое, кроме untracked
`research/` (не трогался). Навыки `course-pipeline`, `stats-review`, `lecture-authoring`, `visual-design` загружены.

### Сводка

**Вердикт: PASS по всем инвариантам f2 — VIS-128 PASS, VIS-131 PASS, VIS-134 PASS, VIS-144 PASS, VIS-145 PASS,
VIS-146 PASS.** Тесты `tests/test_VIS09f.py` (19 тестов), каскад `test_AI_core_untouched.py`/`test_VIS09c/d/e/11/13/15/
135/136/08a`/`test_ENV58` и `test_B04/B14a/ENV06/Q11/ENV01` — зелёные в Docker; Chrome — зелёный; сборка сайта и
токены — rc 0. Независимо перепроверены ноутбуки против `35bab50`, манифесты/фигуры, числа корпуса и браузерные факты.

### По инвариантам

#### VIS-128 — разбивка 02-1 → 3, 16-14 → 2 без потери текста; чтение/колода сходятся

Независимая сверка (скрипт по `git show 35bab50:<nb>` и HEAD, до/после по каждой ячейке):

- 02: 116 → **118** ячеек; 16: 71 → **72**. sha файлов: 02 `659582c0…24b73c8`, 16 `d3afcf65…348306c`.
- 02-1 `uXne4pn7mQgA` (база 5): исходный source = 5 абзацев через `\n\n` (59/450/713/441/58 знаков);
  head — `1a` (`P0+"\n\n"+P1`, sha `f5e12c6f…02bd7`, fragment), `1b` (`P2`, sha `9acd9165…68d514`, slide),
  `1c` (`P3+"\n\n"+P4`, sha `2f8b6d21…ed839cd1`, slide); `'\n\n'.join(частей) == исходный source` байт-в-байт.
- 16-14 `b10d-estimate-res-md` (база 62): 493/377/363; head — `Q0` (sha `8b0f516f…9394a`, slide) и
  `Q1+"\n\n"+Q2` (sha `5003a919…6bfe`, slide); concat == исходный source байт-в-байт.
- Новые ячейки — markdown, `metadata == {"id", "slideshow": {"slide_type": "slide"}}`, ключи ровно
  `{cell_type, metadata, source}` (нет outputs/счётчика); все прочие ячейки 02/16: `cell_type`/`source`/`outputs`/
  прочие ключи равны базе (для 02 — с учётом сдвига +2 после базы 5; для 16 — +1 после базы 62).
- 02-19 не разбит: `c110` (head 112) — source равен базе, `metadata.id="c110"`, `slideshow: slide`,
  `text_chars` 815, титул «Итоги».
- Заголовки (`_deck_slide_title`, факт сборки): 02-1 «Идеальное тестирование» (528), 02-2 «Ключевая идея РКИ
  заключается в случайном распределении участников» (705), 02-3 «Идеальное тестирование» (488), 16-14 «Что
  получилось» (426), 16-15 «Пример: корпус A/B-тестов компании» (702).
- Чтение **513** (02 — 30, 16 — 19), колода **503** (02 — 22, 16 — 17), schema 2, 24 занятия.

Тест: `test_inv_vis128_split_bytes_titles_and_counts` (плюс детекторы: изменённое число/текст, новый ATX, иной
id/slideshow, разбивка 02-19 — красные; порядок/якоря новых ячеек держит слой VIS09F в `test_AI_core_untouched.py`).
**PASS.**

#### VIS-131 — 4 метки `fragment`, 8 пустых title-слайдов, 44/23 помеченных

- Метки `slideshow: {"slide_type": "fragment"}` у 02 `ux2SehMCKRT6`, `ZM2mdk8vdkwn`, `0TbNDT6sd4LV` и 16
  `ObB5JDRHXL_Z`; source этих 4 ячеек равен базе.
- Помеченных ячеек: 02 **44** (slide 22 / fragment 22), 16 **23** (slide 17 / fragment 6).
- Пустые title-слайды: 02 `{4,8,9,15}`, 16 `{1,2,5,6}` — ровно **8**; `text_chars` меток 231/860/262/100;
  слайды `layout=text`.
- Chrome: переполненных 02 — **∅**, 16 — **∅**; видимый текст ≥ N×k на всех 39 слайдах; 02-12 (860 знаков) —
  title/body **52/24**, `minSize` 24, `indicator=false` (метка оставлена); `SHRUNK_OK` по VIS-101 —
  ровно 02 `{10,12,13,17,21}`, 16 `∅` (браузерный замер test_VIS09d `-k browser`: 2 passed).

Тест: `test_inv_vis131_marks_and_empty_slides`, `test_inv_vis131_browser_marks_no_overflow` + детекторы (роль `slide`
вместо `fragment`, снятая метка, наполненный длинный раздел `mvArOYEezZwu`, удалённый пустой слайд — красные).
**PASS.**

#### VIS-144 — `metadata.id` 15 ячеек 02 аддитивно, без сдвига data-id

- `metadata.id` = `c6,c15,c18,c33,c34,c39,c40,c75,c76,c77,c99,c100,c102,c107,c110` у ячеек с базовыми
  индексами 6,15,18,33,34,39,40,75,76,77,99,100,102,107,110 (head-индексы 8,17,20,35,36,41,42,77,78,79,101,102,
  104,109,112); source и прочие ключи metadata этих 15 ячеек равны базе.
- Все **116** прежних data-id 02 и **71** — 16 сохранены по порядку; дублей нет; новые id `uXne4pn7mQgA-2/-3`,
  `b10d-estimate-res-md-2`; в 16 metadata не тронута, кроме `ObB5JDRHXL_Z` (fragment, VIS-131).
- Манифесты `figures/l02|l16` ссылаются только на существующие id (c15/c18/c76/c100 и др.); `C100_SHA256` — те же
  (SVG байт-идентичны).

Тест: `test_inv_vis144_metadata_ids_15_cells` + детекторы (удаление/подмена/дубль id, перестановка c75↔c76, смена id у
нетронутой ячейки, смена id в 16 — красные). **PASS.**

#### VIS-145 — слой `PINNED_EDITS_VIS09F`: 19 записей + 2 новые, сцепление без ослабления

- `VIS09F_TASK="VIS-09f"`, `VIS09F_KEYS=["02"]`; 19 записей существующих (15 id + 3 fragment + 1 sha
  `uXne4pn7mQgA`) и 2 новые (`uXne4pn7mQgA-2`, `uXne4pn7mQgA-3`, якоря `uXne…` → `-2`, sha по Т.1, metadata
  `{id, slideshow: slide}`); `INSERTED_CELL_IDS` += 3 (включая `b10d-estimate-res-md-2`).
- `PINNED_EDITS_VIS09C` — 39 записей (20 slide / 19 fragment) цел; `_pinned_vis09c_layer_errors`,
  `_pinned_vis08a_layer_errors`, `_pinned46_layer_errors`, `core_files_errors(base, REPO, keys=['02'])` и
  `keys=['03','07','П1','П2']` — `[]`.
- `_metadata_errors(label,b,h,slideshow,extra_id)` и `_pinned_cell_errors(..., extra_id)` допускают ровно
  «база + id (+ slideshow)»; посторонние ключи/чужая роль/чужой id — красные; вызовы в `_notebook_errors` передают
  `role`/`extra_id` во все pinned-ветки.
- `test_vis09c_pinned_layer_guards` — карта 44 (39 VIS09C + 3 fragment + 2 slide), `len(PINNED_EDITS_VIS09C)==39`.
- Мутанты слоя (`test_vis09f_pinned_layer_guards`, `test_neg_vis09f_pinned_detectors`: удаление/подмена id c15/c100,
  подмена source `uXne…`, удаление/перестановка/подмена metadata новых ячеек, лишний slideshow/id/ключ metadata,
  снятие роли, роль `notes`, новая ячейка без `metadata.id`, возврат 02-1 к базе — красные; старая защита
  VIS09C/VIS08A на своих мутантах красная). Тестером добавлен детектор записи
  `test_inv_vis145_layer_record_mutants_red` (недостающая/лишняя запись существующей ячейки, недостающая/лишняя
  новая ячейка, роль вне допустимых, чужая задача — красные `_pinned_vis09f_layer_errors`).

Тест: `test_inv_vis145_layer_and_chaining` + новый детектор; полный набор `test_AI_core_untouched.py` зелёный.
**PASS.**

#### VIS-146 — перевыгонка 02/16: только манифесты; фигуры байт-идентичны

- `figures/l02/manifest.json` и `figures/l16/manifest.json`: различаются с базой `35bab50` ровно ключами
  `notebook_sha256`/`cache_key`; `notebook_sha256` = sha файлов ноутбуков (`659582c0…`, `d3afcf65…`);
  `cache_key` = `_cache_key(nb_sha, req_sha, tool_sha, docker_image_id)` (пересчитано независимо);
  `tool_sha256` = `25a05e1ee5961279a49880c1b3e598978f7e0bab10c3c70657375ed8de571cfa`, `requirements_sha256` и
  `docker_image_id` прежние; `t_first`/`t_frames` байт-равны базе.
- `_manifest_ok` True и `_verify_lesson` `[]` для l02/l16 (эквивалент `--verify`, см. расхождение 1).
- `git diff 35bab50..24eda7b -- figures` — только два `manifest.json`; все SVG/interact/`numbers.md`,
  `figures/viz/preview.html`, `reports/viz-figures.json` байт-равны базе; 22 чужих манифеста не тронуты.
- Тест `test_inv_vis146_rebuild_only_manifests` (детекторы: подмена `notebook_sha256`/`tool_sha256`, лишний
  изменённый ключ (тайминг), подмена `docker_image_id`, STALE `_manifest_ok` с чужим ключом, подмена SVG, лишний
  файл фигур — красные). **PASS.**

#### VIS-134 — границы, заморозки, стражи не ослаблены

- `git diff --name-only 35bab50..24eda7b` — ровно **19 файлов** (02/16 lecture.ipynb, `figures/l02|l16/manifest.json`,
  `docs/decisions/0034-lecture-environment.md`, `tests/README.md`, `tests/test_AI_core_untouched.py`,
  `test_VIS08a/09c/09d/09e/09f/11/13/15/135/136.py`, `test_ENV58.py`, `reports/coder-VIS-09f.md`) — все в
  разрешённых путях f2; запрещённых путей нет. `tests/test_ENV01.py` в диффе отсутствует (0 строк f2, байт-равен
  `35bab50`).
- 22 чужих ноутбука, все фигуры кроме двух манифестов, `env/**`, `design/**`, `course_viz/**`, `site/**`, ADR 0047,
  `reports/viz-figures.json`, `preview.html`, `runner.py`/`build.py`/`interact.json` — не изменены.
- Не ослаблено (тесты + живая сверка): 503/22/17, 44/23, 8 пустых, hero 0, 513/30/19, ENV-16 55/122 и группы 02
  `[[85,86,87]]`, `PRE_F2='1ab6539'` для исторических стражей, `ROUND3_CLOSING='4c822f4'`, VIS-79/83/99 не тронуты,
  `VIS09C_VIS09F2_FNS` = ровно 4 функции, `_VIS09D_F2_ALLOWED`/`_VIS09D_F2_SHRUNK_OK` точны, `test_ENV01` +19/−0 от
  `8ebcf37`, VIS-11/VIS-84 рев. 5 (ADR 0034), VIS-15/VIS-142, VIS-135/136 (64/36, 02-21 60/32, `l11[5]`), B04/Q11/B14a/
  ENV06/ENV58 — зелёные; мутанты стражей/allowlist/снятия проверок — красные.
- ADR 0034: шапка «ревизия 5», D3.1 — факты 503/22/17, 513/30/19, 44/23, hero 0, `l08[18]` → text, исторический
  факт VIS-09c сохранён; ADR 0047 не менялся.

Тест: `test_inv_134_boundary_f2_paths`, `test_inv_vis134_boundary_task_diff_and_frozen_corpus`,
`test_inv_vis134_detector_synthetic_history`, `test_inv_vis134_detector_lists`,
`test_inv_vis134_guards_not_weakened_and_detectors`. **PASS.**

### Прогоны

Утечки `python -m http.server 8010` перед прогонами проверены (`Get-CimInstance Win32_Process`, фильтр по
`CommandLine`, исключая свой PID и оболочки): процессов с портом 8010 нет; найденные `http.server` — только
`8765` (не трогались).

#### (a) Целевой блок, Docker, дерево кодера

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS09f.py tests/test_AI_core_untouched.py tests/test_VIS09c.py tests/test_VIS09d.py tests/test_VIS09e.py tests/test_VIS11.py tests/test_VIS13.py tests/test_VIS15.py tests/test_VIS135.py tests/test_VIS136.py tests/test_VIS08a.py tests/test_ENV58.py tests/test_ENV01.py tests/test_B04.py tests/test_B14a.py tests/test_ENV06.py tests/test_Q11.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `%TEMP%\vis09f2-t-a.log`; дословные последние строки:
```
SKIPPED [4] tests/test_VIS09f.py:597: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [2] tests/test_VIS09d.py:905: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS09e.py:575: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [4] tests/test_VIS09e.py:433: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS09e.py:888: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS09e.py:1151: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [4] tests/test_VIS135.py:336: нет headless-браузера (Chrome/Edge/Chromium): браузерная проверка пропущена
SKIPPED [6] tests/test_VIS136.py:312: нет headless-браузера (Chrome/Edge/Chromium): браузерная проверка пропущена
SKIPPED [1] tests/test_VIS08a.py:720: build.py --verify требует docker-образа
344 passed, 24 skipped, 5 deselected in 2068.30s (0:34:28)
```
(`rc=0`; B04/Q11/B14a/ENV06/ENV58/ENV01 — зелёные; 5 deselected — маркер `slow` в наборе. Прогон (a) начат
до правок тестера в `tests/test_VIS09f.py`; правки (новый детектор VIS-145, детекторы VIS-146, `tests/README.md`)
проверены предкоммитным Docker-прогоном `-k "vis145 or vis146"` — 3 passed, 16 deselected — и прогоном (c).)

#### (b) Chrome нативно

Команды:
```
$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe -m pytest tests/test_VIS09f.py -k browser -q -p no:cacheprovider -rfEs
$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe -m pytest tests/test_VIS136.py -k browser -q -p no:cacheprovider -rfEs
$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe -m pytest tests/test_VIS135.py -k browser -q -p no:cacheprovider -rfEs
```
Логи `%TEMP%\vis09f2-t-b1.log`, `-b2.log`, `-b3.log`; дословные последние строки:
```
4 passed, 14 deselected in 52.24s
6 passed, 3 deselected in 35.21s
4 passed, 4 deselected in 32.16s
```
Дополнительно (для факта VIS-101 `SHRUNK_OK`): `pytest tests/test_VIS09d.py -k browser -q -p no:cacheprovider -rfEs`
— лог `%TEMP%\vis09f2-t-b4-extra.log`:
```
2 passed, 10 deselected in 182.44s (0:03:02)
```
Факты (Chrome 1280×900, `site_out/` ignored): переполненных 02 **∅** / 16 **∅**; 16-14 — **64/36** (katex 6,
minSize 24, indicator false), 02-21 — **60/32** (katex 4), 02-12 — **52/24** (860 знаков, indicator false);
02-1/2/3 — 64/36; холодный 16-14: до ready 64/36, `contentBottom` 561 ≤ 815 (на fallback не переполнен), после
ready 513 ≤ 815; холодный 02-21: 56/28 → 60/32; `l11[5]` (11227 знаков): до ready `indicator=false`
(`contentBottom` 11856 > 832), после ready 11368 > 832, `indicator=true`; тёплый `l11[5]` (cell-17, slide 5) —
`indicator=true`; тёплый 16-14 — 64/36, тёплый 02-21 (cell-112, slide 21) — 60/32; 02-11 без сырого
`0.16679780437430508` и с «115 520»; чтение `#cell-39` содержит `pre.output` с сырым числом и `pre.stream`;
16-13 — forest (SVG 455×558); `SHRUNK_OK` = 02 `{10,12,13,17,21}`, 16 `∅`.

#### (c) После коммита тестера, Docker, чистое дерево

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS09f.py -q -m "not slow" -k "not browser" -p no:cacheprovider -rfEs
```
Лог `%TEMP%\vis09f2-t-c.log`; дословные последние строки:
```
...............                                                          [100%]
15 passed, 4 deselected in 386.02s (0:06:26)
```
(`rc=0`; дерево чистое по tracked-файлам — коммит тестера `VIS-09f: круг 2 (f2) — тесты VIS-128/131/134/144/145/146 и
отчёт тестера`; untracked `research/` и появившиеся в ходе сессии чужие untracked `docs/design/voice-defense*` — не
трогались и в коммит не входят.)

#### (d) Нативно: сборка сайта и токены

Команды:
```
$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe site\build_site.py
$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe design\build_tokens.py --check
```
Дословные последние строки:
```
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 513
RC_BUILD=0
design/tokens.json: OK
RC_TOKENS=0
```

### Изменения тестера

| Файл | Изменение |
|---|---|
| `tests/test_VIS09f.py` | VIS-145: добавлен детектор записи слоя `test_inv_vis145_layer_record_mutants_red` (недостающая/лишняя запись существующей ячейки, недостающая/лишняя новая ячейка, роль вне допустимых, чужая задача в существующей и новой записи — красные, глобал восстанавливается); VIS-146: в `test_inv_vis146_rebuild_only_manifests` добавлены детекторы лишнего изменённого ключа (тайминг `t_first`), подмены `docker_image_id` и STALE (`_manifest_ok` с чужим ключом — False). Итог: 19 тестов (15 без браузера + 4 браузерных), ни один инвариант/детектор не ослаблен. |
| `tests/README.md` | в строку истории VIS-09f f2 добавлена фраза о правках тестера (детекторы записи слоя VIS09F и VIS-146, 19 тестов, прогоны в отчёте). |
| `reports/tester-VIS-09f.md` | этот раздел. |

Иные файлы (реализация, ноутбуки, `figures/**`, `specs/**`, ADR, бэклог, PROGRESS, `tests/test_ENV01.py`,
остальные тесты) — не правились; `tests/test_ENV01.py` в диффе тестера отсутствует.

### Расхождения и замечания

1. **`--verify` из CLI падает на `docker inspect` (окружение).** Воспроизведено: `python figures/build.py --lesson 2
   --verify` и `--lesson 16 --verify` → rc 1, `docker inspect course-tests:latest не удался: permission denied …
   npipe:////./pipe/dockerDesktopLinuxEngine` (Python-подпроцесс не допущен к npipe; `docker run` из PowerShell
   работает). Кодер поступил эквивалентно: перевыгонка через `docker run … runner.py`, а проверка — теми же
   `build._manifest_ok`/`build._verify_lesson`. Тестер независимо пересчитал `_cache_key` и вызвал
   `_manifest_ok` (True) и `_verify_lesson` (`[]`) для l02/l16 — эквивалент `--verify` зелёный. Расхождение
   окружения, не дефект кода.
2. **Тайминги манифестов восстановлены из базы.** `t_first`/`t_frames` в l02/l16 байт-равны `35bab50`; манифесты
   отличаются ровно `notebook_sha256`/`cache_key`. Оценка: это не подгонка содержимого — SVG/кадры/`numbers.md`
   байт-идентичны, перевыгонка не изменила ни одной фигуры; тайминги не входят в `cache_key` и не проверяются
   `--verify`, а спека/тест VIS-146 требуют изменения только двух ключей, поэтому восстановление — единственный
   способ соблюсти дифф. Замечание: фактические тайминги нового прогона в git не сохранены (и не наблюдаемы;
   `run-outputs.json` ignored и перезаписан раннером — сверка байтов невозможна).
3. **16-14 в браузере — 64/36 (в f1 было 48/24).** Следствие разбивки: текст уменьшился 1129 → 426 знаков,
   `autoShrink` не срабатывает; подтверждено Chrome в VIS-132/135/136 (title 64 ≥ 2N, body 36 ≥ N, minSize 24 ≥
   N×k, `indicator=false`). На fallback-шрифте 16-14 больше не переполняется (`contentBottom` 561 ≤ 815), поэтому
   эталон реального переполнения для холодного/тёплого индикатора переведён на `l11[5]` (11227 знаков) —
   подтверждено фактами (до ready `indicator=false` при 11856 > 832; после ready 11368 > 832, `indicator=true`).
   Не ослабление: заголовок/тело выше полов, переполнений нет.
4. **Нормализация `\r\n`→`\n` в `_git_text` (test_VIS135/136/15/09e).** Добавлена в f2 для стабильных сравнений
   git-снимков на Windows; байтовые сравнения идут через `_git_bytes`, семантика проверок не меняется.
5. **`test_VIS13.py::test_vis106_vis99_not_weakened`.** Вместо байт-равенства VIS-99 (законно изменён f2: 44/23,
   новые части) проверяет токены/детекторы; неослабление VIS-99 дополнительно держат `_vis08a_critical_problems` и
   мутанты VIS-134 (`== 44`/`== 23` → `>= 0` — красные). Ослабления нет.
6. **Докстринг модуля `tests/test_VIS09f.py`** описывает f1 («Инварианты (f1)»); f2-инварианты — в докстрингах
   тестов и `tests/README.md`. Историческая справка, не дефект.
7. **`tests/test_ENV01.py`** — 0 строк f2, байт-равен `35bab50`; блок VIS-09f 4 строки, `+19/−0` от `8ebcf37`.

### Итог

**ALL_PASS (VIS-128/131/134/144/145/146).** Блокировка и ослабление не обнаружены; независимые сверки ноутбуков,
манифестов, фигур, чисел корпуса и браузерных фактов совпали с отчётом кодера и спекой; расхождения касаются только
окружения (`--verify`/npipe), бухгалтерии таймингов и законно изменившихся фактов 16-14 (64/36) и `l11[5]`.

---

## Круг 2, раунд 2 (f2, после FIX ревьюера, 2026-12-20)

**Повод:** вердикт ревьюера FIX (`reports/reviewer-VIS-09f.md`, «Круг 2 (f2)»): Б-1 (VIS-145 — мёртвые записи трёх
fragment-меток не ловились), М-1 (лишний допуск `fn:test_inv_vis102_titles_from_existing_text`), М-2 (устаревшие
f1-числа в `tests/README.md:476`). Коммит кодера `0913a46` (5 файлов, +62/−4): `tests/test_AI_core_untouched.py`
(+25/−1), `tests/test_VIS09f.py` (+12/−1), `tests/test_VIS09e.py` (−1), `tests/README.md`, `reports/coder-VIS-09f.md`.
Дерево чистое по tracked-файлам; чужие untracked `research/`, `docs/design/voice-defense*` — не трогались.

### Б-1 (VIS-145) — исправление и независимая проверка

- Код: `_vis09f_state_errors` при роли в записи VIS09F теперь требует её наличия на дереве: если
  `metadata.slideshow != {"slide_type": role}` и `_metadata_errors` не дал ошибки про `slideshow`, добавляется
  «запись мертва: роль metadata.slideshow … снята или не найдена». `_metadata_errors` не менялся (допуск базы
  `bm == hm → []` для критерия 1 сохранён); прочие слои не тронуты (`git show 0913a46` — только
  `_vis09f_state_errors` и тесты).
- Независимый прогон (скрипт `site_out/vis09f/tmp-r2-check.py`, ignored; копии 02 через
  `_pinned_vis09f_layer_errors`, `_pinned_vis09c_layer_errors`, `_pinned_vis08a_layer_errors`, `_pinned46_layer_errors`,
  `core_files_errors`):
  - живое дерево: VIS09F `[]`, VIS09C `[]`, VIS08A `[]`, ENV-46 `[]`, core(02) `[]`;
  - снятие `slideshow` у `ux2SehMCKRT6`, `ZM2mdk8vdkwn`, `0TbNDT6sd4LV`: VIS09F = ровно
    `02: запись <cid> (VIS-09f): запись мертва: роль metadata.slideshow 'fragment' снята или не найдена`;
    VIS09C = `[]`, VIS08A = `[]`, core = `[]` (живость держит именно слой VIS09F, старые защиты зелёные законно);
  - снятие роли у `c15` (#15): VIS09F — `metadata изменён` + «запись мертва», VIS09C — `metadata изменён`, core —
    `metadata изменён` (как и было);
  - лишний `slideshow` у непомеченной `L1I-ZjVVpJYB`: VIS09F и core — `metadata изменён`;
  - старые мутанты по-прежнему красные: VIS09C — снятие роли `pCN3YAobmTzY` (мертва), VIS08A — правка source `#6`
    (sha256; ловится и VIS09F);
  - нетронутая копия: VIS09F/VIS09C/core — `[]`.
- Мутанты в тестах: `drop_role_ux2`/`drop_role_zm2`/`drop_role_0tb` в
  `test_vis09f_pinned_layer_guards` (слой красный с «мертва», `core_files_errors == []`) и такой же цикл в
  `test_inv_vis145_layer_and_chaining`; существующие мутанты (`#15`, новые ячейки, незарегистрированная разметка,
  `extra_sw/extra_id/extra_meta_key`, недостающая/лишняя запись, чужая задача) сохранены; сцепление
  VIS09C/VIS08A/ENV-43/46/58a/67 не ослаблено (их слои и мутанты — зелёные/красные как прежде).
- Замечание (не блокирующее): докстринг `_vis09f_state_errors` не дополнен фразой о новом условии живости роли;
  поведение и сообщение ошибки однозначны.

### М-1 (allowlist VIS-102) — проверка

- `fn:test_inv_vis102_titles_from_existing_text` удалён из `_VIS09D_F2_ALLOWED` (`tests/test_VIS09e.py`) и
  `VIS09D_F2_ALLOWED` (`tests/test_VIS09f.py`); оба множества равны и содержат ровно 5 имён:
  `var:PILOT_DECK`, `var:DECK_SLIDES_TOTAL`, `var:EXPECTED_TITLES`,
  `fn:test_inv_vis101_browser_pilots_overflow_subset_and_n`, `fn:test_inv_vis103_reading_deck_and_notebooks_untouched`.
- AST-сверка: `test_inv_vis102_titles_from_existing_text` в `tests/test_VIS09d.py` байт-равна `1ab6539` — допуск
  убран законно; правка функции теперь будет красной (guard VIS-134/VIS-127 не ослаблен, а ужесточён).

### М-2 (README) — сверка с фактами

Проверено по фактам f2: 513/503, 22/17, 44/23, `over(02) = ∅`, `over(16) = ∅`, 02-11 без сырого числа и с
«115 520» / чтение `#cell-39`, 16-14 64/36, 02-21 60/32 — все совпадают; `tests/test_ENV01.py`: +19/−0 от
`8ebcf37`, +13/−0 от `7edd436`, +5/−0 от `aa858c0`, 0 строк f2 (пересчитано difflib); VIS-79/83 не тронуты,
критические проверки VIS-80/99 сохранены. Дополнительно тестер дописал в перечень allowlist недостающее имя
`VIS09C_VIS09F2_FNS` (в отчёте кодера оно указано, в строке README его не было) — уточнение документации, инварианты
не затронуты.

### Прогоны

#### Docker, 4 файла (до правки README тестером)

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_AI_core_untouched.py tests/test_VIS09f.py tests/test_VIS09e.py tests/test_VIS13.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `%TEMP%\vis09f2-r2-a.log`; дословные последние строки:
```
SKIPPED [4] tests/test_VIS09f.py:596: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS09e.py:575: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [4] tests/test_VIS09e.py:433: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS09e.py:888: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS09e.py:1151: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
120 passed, 11 skipped in 2273.80s (0:37:53)
```
(`rc=0`; headless skip; `test_B13h` не запускался; утечек `http.server 8010` и headless-Chrome до/после нет.)

#### После коммита тестера, чистое дерево

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_AI_core_untouched.py -q -m "not slow" -k "vis09f or vis145" -p no:cacheprovider -rfEs
```
Лог `%TEMP%\vis09f2-r2-b.log`; дословные последние строки:
```
..                                                                       [100%]
2 passed, 78 deselected in 62.96s (0:01:02)
```
(`rc=0`; дерево чистое по tracked-файлам — коммит тестера `VIS-09f: круг 2 (f2), раунд 2 — VIS-145 после фикса и
отчёт тестера`; untracked `research/` и `docs/design/voice-defense*` — чужие, не трогались.)

### Итог

**ALL_PASS: VIS-145 PASS (Б-1 снят: мёртвые записи трёх fragment-меток ловятся слоем VIS09F, мутанты красные, сцепление
VIS09C/VIS08A/ENV-43/46/58a/67 не ослаблено), М-1 PASS (лишний допуск убран, VIS-102 байт-равна `1ab6539`),
М-2 PASS (README сверен с фактами; дописан `VIS09C_VIS09F2_FNS`).** Остальные инварианты f2 без изменений (PASS).
