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
