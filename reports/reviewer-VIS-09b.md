# Ревью VIS-09b

**Задача:** VIS-09b (режим «Слайды» в «Лектории»: колода `deck`/`deck_slides`, холст 16:9 из токенов `slide.*`,
типографика 64/44/36/24 (N=24), раскладка `layout` на сборке, вид «Слайды» и переключение с чтением; круг 2 —
ре-бейзлайн VIS-3 под секцию `slide`, инвариант VIS-73) · **Спека:** `specs/VIS-09b.md` (Т.1–Т.8, критерии,
VIS-27…30, VIS-35…37, VIS-70…73; VIS-31…34 — 09c), `specs/VIS-09.md` (решения заказчика 2026-12-18) ·
**Ветка:** `autonomous-merged` · **HEAD ревью:** `102c315` (рабочее дерево чистое, кроме `reports/reviewer-VIS-09b.md`
и постороннего untracked `research/`) · **База границ (START):** `54b4ff4` · **Закрывающий (заморожен):** `ee2d221` ·
**Коммиты задачи:** `3bb9ad1` (реализация), `4d855ab` (исправления), `ee2d221` (круг 2) · **Коммиты тестера:**
`e11a915`, `2c257b1` · **Роль:** ревьюер (`reviewer-vis09b`) · **Дата:** 2026-12-19 ·
**Навыки:** `stats-review`, `course-pipeline`, `visual-design`.

Прогоны: Docker `course-tests:latest` (Python 3.12) — регресс команды задания; нативно `.venv-tests` (`PYTHONUTF8=1`)
— `design/build_tokens.py --check` и `site/build_site.py` (не одновременно с Docker); браузерные проверки — **нативно,
headless Chrome на хосте** (`C:\Program Files\Google\Chrome\Application\chrome.exe`, по CDP-хелперу `test_ENV26`).
Из файлов репозитория правил только этот отчёт; фигуры не перевыгонялись; `--basetemp` не задавался. Утечек
`python -m http.server 8010` не обнаружено (`Get-CimInstance Win32_Process`); процесс на 8765 не трогался.

## Вердикт

**FIX.** Структурная часть задачи (токены, генератор, `--slide-*` до `:root,`, раскладка на сборке, `deck`/
`deck_slides`, границы, VIS-70…73) корректна и подтверждена Docker-регрессом **128 passed / 12 skipped** (0 fail) и
нативными проверками (rc 0, `env: lessons 24, slides 513`). Однако **ручная проверка в Chrome на хосте** (шаг, который
в Docker недоступен — браузерные тесты там всегда skip) вскрыла **два блокирующих дефекта**, которые Docker-контур
в принципе не мог поймать:

1. **VIS-35 (реализация):** при переключении «Слайды → Чтение → Слайды» кнопкой/клавишей `P` **текущий слайд не
   сохраняется** — `toggleSlides()` при возврате в слайды снова вызывает `readingSlideIndex()` (scroll-spy), который
   на той же позиции прокрутки даёт другой слайд (тест: слайд `2` → `3`). Это нарушает VIS-35 «состояние (слайд,
   scrollY чтения) сохраняется» и решения заказчика п.3 «без потери места» / п.5 «на тот же слайд, где я был».
2. **VIS-28/29 (тест):** `test_vis28_29_browser_font_scale_and_overflow_indicator` обходит TreeWalker'ом **все**
   текстовые узлы, включая внутренние распорки KaTeX `.vlist-s` с нулевой шириной (`\u200b`, `font-size: 1px`), и
   даёт ложное `minSize = 1px`. Сама реализация корректна (видимый текст слайда — 36/24/44.8 px ≥ 24×k). Тест ни разу
   не запускался (в Docker всегда skip), поэтому дефект латентный.

Остальные инварианты (VIS-27, VIS-28/29 структурно, VIS-30, VIS-36, VIS-37, VIS-70…73, VIS-71/72) — PASS; VIS-36
браузерно **прошёл** (переход «слайд → чтение → ячейка» работает). Подробности и корневые причины — ниже.

## Критерии приёмки (1–12)

| № | Статус | Чем подтверждено |
|---|---|---|
| 1. VIS-27: холст 16:9 из токенов, `--slide-*` до `:root,`, `k=min(vw/w,vh/h)` | **выполнен** | `tokens.json` `slide.canvas.{w,h,pad,min_width}` = 1920/1080/96/1280, `w/h=16/9`; `slide.font.*` = 64/44/36/24/24; `build_tokens.py` `SCHEMA_KEYS += "slide"`, `render_slide_region` пишет 13 имён `--slide-*` отдельным блоком **до** `:root,` (байт-равенство VIS-3 от `:root,` сохранено — `test_VIS01.py` зелёный в моём Docker-прогоне). `deck.js::fit` считает `k = Math.min(vw/width, vh/height)` из CSS-переменных, `transform: scale(k)`, `transformOrigin:'0 0'`; литералов 1920/1080 в `deck.js` и слайдовом CSS нет. `--check` rc 0. |
| 2. VIS-28: N из токенов, каждое `font-size` слайда — `var(--slide-*)` ≥ N | **структурно выполнен** | `_min_font()` читает N из `tokens.json` (литерала нет); все `--slide-font-*` в px и ≥ N; каждое слайдовое `font-size` — `var(--slide-*)` (без литералов/em/rem). **Браузерная часть — FIX (см. блокирующий дефект 2):** стендовый тест даёт ложный `minSize=1px` из-за распорок KaTeX `.vlist-s`. |
| 3. VIS-29: `layout` на сборке, JS не выбирает, переполнение видимо | **выполнен** | `_build_deck`/`_deck_layout` в `env/build.py` (правила Т.4: title/hero/columns/text, `layout_error:"columns_max"` аддитивно без `BuildError`); `data/<slug>.json::deck.slides[*].layout` у всех 24; `deck.js` только читает `slide.layout` (`canvas.dataset.layout`), логики выбора нет; переполнение — `scrollHeight`/`offsetHeight` + `.deck-overflow` (не обрезается, `overflow` не hidden). Независимо: title 203 / columns 48 / text 261 / hero 1 (сумма 513); `layout_error=columns_max` — 21. |
| 4. VIS-30: hero — 1 фигура, текст ≤ 280, aspect > 1.2, SVG-кегль ≥ N | **выполнен** | Hero ровно 1: `l08` n=18, cells [66,67,68], title «Обычный гейткипинг», `figures=1`, `text_chars=147` (≤280), фрагментов 0. SVG `figures/l08/IVjyDivJnJeg-light.svg` aspect 976.99968/549.488186 = 1.778 (>1.2); min `font-size=12.854947px`; слот 1920−2×96=1728 px; `12.854947×1728/900 = 24.68 ≥ 24` — сверено сам. «Фигура-герой» = слайд ровно с одной фигурной ячейкой — соответствует продуктовой спеке (Т.4 «ровно одна фигурная ячейка»). |
| 5. VIS-35: кнопка+P, без reload, состояние сохраняется, чтение статика | **FIX** | Кнопка `#btn-slides` (`type="button"`, «Слайды ↔ Чтение»), `P`/`KeyP` с защитой `textarea,input,select,button,a,summary,[contenteditable],[role=slider]`; `deck.js` — отдельный ES-модуль (импорты ровно `./render.js`+`./theme.js`, fetch ровно `manifest.json`+`data/<slug>.json`), **не** импортируется из `read.js` (который не тронут, ENV-98/103/104 зелёные); `read.html` — `<script type="module" src="js/deck.js">` **до** `js/read.js` (последний — `read.js`, ENV-104); без `location.reload`; scrollY сохраняется/восстанавливается; DOM `#app` не разрушается. **НО: слайд при возврате из чтения не сохраняется** — см. блокирующий дефект 1 (браузерный тест `test_vis35_browser_switch_scroll_theme_and_key` падает: `slide1='3' != slide0='2'`). |
| 6. VIS-36: переходы слайд ↔ чтение | **выполнен** | `deck.js` использует `data-cell`/`data-slide` (хуки `render.js:1726-1727`) и `#cell-`; «слайд → чтение» — кнопка `#deck-to-read` → `cell.interactive` иначе `cells[0]` → `#cell-<i>` (`scrollIntoView`); «чтение → слайд» — scroll-spy по `.cell[data-cell]` + `deck.slides[*].cells`; URL `?view=slides&slide=<n>#<slug>`, `pushState/replaceState/popstate`; на слайдах нет ядра/▶/`runControls`/precomputed-interact (виджет-выводы фильтруются `staticOutputs`). **Браузерный тест VIS-36 прошёл** (переход открывает чтение на ячейке-цели, ячейка в кадре). |
| 7. VIS-37: нет таймера/заметок/синхронизации/печати/новых хранилищ | **выполнен** | В `app.css`/`deck.js`/`read.html` нет `@media print`/`@page`, `BroadcastChannel`, новых `localStorage`/`sessionStorage`, `setInterval`/`setTimeout`, `WebSocket`, `IndexedDB`, `SharedWorker`, `EventSource`, `sendBeacon`; `presenter/audience.html` и `presenter/audience.js` не тронуты (0 в диффе); `index.js` не тронут («Вести» нет, ENV-84). |
| 8. VIS-70: дифф ⊆ разрешённых, «Не входит» нет | **выполнен** | `_closing_commit` заморожен на `ee2d221`, START `54b4ff4`; `_task_commits` — только тема `VIS-09b:` в диапазоне (чужой `5f31ce7` `VIS-09a` исключён); `tests/test_VIS01.py` в `ALLOWED_RX` (круг 2), `tests/test_VIS09a.py`/`reports/tester-VIS-09a.md` явно не в диффе. Независимо: файлы задачи = ровно 12 (`design/{tokens.json,build_tokens.py}`, `env/{css/app.css,js/deck.js,read.html,build.py,README.md}`, `tests/{test_VIS09b.py,test_ENV01.py,test_VIS01.py,README.md}`, `reports/coder-VIS-09b.md`), все ⊆ `ALLOWED_RX`, forbidden = []. Дыра круга 1 (конец = первый коммит с `test_VIS09b.py`, не видел `4d855ab`/`ee2d221`) закрыта. |
| 9. VIS-71: чтение не изменилось, schema 2, 513, `deck_slides` согласован | **выполнен** | `manifest.schema_version=2`, `data.schema_version=2` у всех 24; `sum(slides)=513`; `deck_slides == len(deck.slides)` (513=513); строка сборки `env: lessons 24, slides 513`; 24 `figures/*/manifest.json` с единым `tool_sha256=25a05e1e…1cfa`, `figures/**`/`site/build_site.py`/`read.js`/`render.js` в диффе — 0. |
| 10. VIS-72: колода только из ячеек, второго текста нет | **выполнен** | `deck.slides[*].cells ⊆ data.cells[*].i`; `title` — ATX-заголовок первой markdown-ячейки либо `"Слайд {n+1}"`; `source` ячеек колоды == ноутбуку (513 слайдов × ячейки × 24 занятия); в `env/` единственный файл с `slide|deck` в имени — `env/js/deck.js`. |
| 11. Быстрый набор зелёный; `--check` rc 0; `build_site.py` rc 0 | **выполнен (структурно)** | Мой Docker-регресс команды задания: **128 passed / 12 skipped** (0 fail; skip — только headless). Нативно: `design/build_tokens.py --check` rc 0 (`design/tokens.json: OK`), `site/build_site.py` rc 0 (`env: lessons 24, slides 513`). **Браузерная часть VIS-35/VIS-28-29 — FIX** (см. блокирующие дефекты). |
| 12. Один коммит `VIS-09b: …`; PROGRESS/бэклог — форман | **выполнен** | Коммиты задачи `3bb9ad1`/`4d855ab`/`ee2d221` с темой `VIS-09b:` (в т.ч. круг 2); `docs/PROGRESS.md`/`IMPROVEMENT-BACKLOG.md` в диффе задачи — 0 (форман). |

## Инварианты (качество тестов, читал `tests/test_VIS09b.py`, 1730 строк)

| Инвариант | Подтверждён тестером | Качество теста |
|---|---|---|
| VIS-27 | да — 4 fast | `_canvas_problems` (16:9 допуск 1e-9, 13 `--slide-*` до `:root,`, только разрешённые `var()`); `_scale_problems` (нет `scaleX/scaleY`, есть `Math.min`, литерала 1920/1080 нет); детекторы (масштаб по одной оси, литерал, пропавшая переменная) — красные. |
| VIS-28 | да — 2 fast + 1 браузерный | `_font_problems`: N из токенов (литерал — дефект), все `--slide-font-*` ≥ N, каждое слайдовое `font-size` — `var(--slide-*)`; детекторы `18px`/`10px`/поднятый `min`. **Браузерный тест дефектен** — см. блокирующий дефект 2. |
| VIS-29 | да — 3 fast + 1 браузерный | `_layout_data_problems` (layout∈{title,hero,columns,text}, согласованность figures/layout_error, 1:1 чтению, 24 auto/draft, сумма 513); `_js_layout_problems` (в `deck.js` нет литералов/сравнений раскладки); `_overflow_problems` (нет `overflow:hidden/clip`, есть `deck-overflow` + `scrollHeight`); детекторы. |
| VIS-30 | да — 4 fast | `_hero_data_problems` (ровно 1 фигура, `text_chars≤280`, `aspect>1.2`, непусто `assert heroes`); `_hero_svg_font_problems` (`font×slot_w/900≥N`); синтетика (title/hero/квадрат/длинный текст/неизвестная пропорция→text/columns/`columns_max`/plotly/marked); детекторы (2 фигуры, квадрат, длинный текст, SVG-кегль < порога). |
| VIS-35 | да — 2 fast + 1 браузерный | `_switch_problems` (кнопка `type=button`, текст, `P`+`KeyP`, защита фокуса, порядок `<script>` deck.js до read.js/read.js последний, без inline-`<script>`, без `location.reload`/`location.href`); `_read_static_problems` (read.js импорты ровно `./render.js`+`./theme.js`, fetch ровно манифест/данные, `readStatic:true`, без kernel/server.json/▶, `./deck.js` не импортируется, index.js без «Вести»); детекторы. **Браузерный тест ловит реальный дефект сохранения слайда — см. блокирующий дефект 1.** |
| VIS-36 | да — 3 fast + 1 браузерный | `_transition_problems` (`data-cell`/`data-slide`/`#cell-`, `cell.interactive`, `cells[0]`, `popstate`/`pushState`/URL); `test_vis36_target_cells_are_in_slide_and_exist` (на корпусе 513 слайдов цель внутри `slide.cells` и `data.cells`); детекторы. Браузерный тест — прошёл (см. критерий 6). |
| VIS-37 | да — 2 fast | `_extra_product_problems` (нет print/page/BroadcastChannel/localStorage/sessionStorage/WebSocket/IndexedDB/setInterval/setTimeout/SharedWorker/EventSource/sendBeacon; protected-пути не задеты); детекторы. |
| VIS-70 | да — 2 fast | `_start_commit`/`_closing_commit`/`_task_commits`/`_task_paths`; конец заморожен `ee2d221`, тема `VIS-09b:`, чужие `VIS-09a` исключены; `tests/test_VIS01.py` входит, `test_VIS09a.py`/`reports/tester-VIS-09a.md` — нет; детекторы списков + синтетическая история (мутант `env/js/read.js`/`figures/l02/manifest.json` — красный). |
| VIS-71 | да — 2 fast | `_reading_data_problems` (schema 2, 513, `deck_slides==len(deck.slides)`); 24 манифеста, единый `tool_sha256`; дифф без `figures/**`/`site/build_site.py`/`read.js`/`render.js`; детекторы (schema 3, slides+1, расхождение deck_slides). |
| VIS-72 | да — 2 fast | `_deck_cell_problems` (cells ⊆ data.cells, нет notes/skip); `title`/`source` == ноутбуку; в `env/` единственный файл `slide|deck` — `deck.js`; детектор индекса вне/notes. |
| VIS-73 (круг 2) | да — 3 fast | 8 ключей `tokens.json` == `SCHEMA_KEYS` (порядок, `slide` последний); VIS-3 в `test_VIS01.py` ожидает 8, палитра/шрифты/`:root,` сохранены; правка `test_VIS01.py` (дифф от `4d855ab`) — только docstring + одна строка списка ключей; детекторы (убран `slide`, 9-й ключ, `SCHEMA_KEYS` без `slide`, удалена проверка палитры) + поведенческий прогон VIS-3 на 7/9 ключах. |

## Соответствие спеке и границы

**Сверх спеки — нет.** Файлы задачи — ровно 12: `design/tokens.json`, `design/build_tokens.py`,
`env/css/app.css`, `env/js/deck.js`, `env/read.html`, `env/build.py`, `env/README.md`, `tests/test_VIS09b.py`,
`tests/test_ENV01.py` (4 строки `ALLOWED_RX`), `tests/test_VIS01.py` (круг 2, 1 строка+docstring), `tests/README.md`,
`reports/coder-VIS-09b.md` — все ⊆ `ALLOWED_RX`. `read.js`/`render.js`/`index.js`/`index.html`, `presenter/audience`,
`serve.py`, `site/**`, `course_viz/**`, `figures/**`, `docs/decisions/**`, ноутбуки — 0 в диффе (проверено
`git diff --name-only` по каждому коммиту задачи).

**`read.html`** — добавлена кнопка `#btn-slides` (`type="button"`) и `<script type="module" src="js/deck.js">`
перед `js/read.js`; комментарий — обычный HTML-комментарий (без `<script>`), inline-скриптов нет (CSP не меняется).
`read.js` остался последним скриптом (ENV-104).

**`--slide-*` до `:root,` и байт-равенство VIS-3.** Генерируемый блок `@tokens:slide:begin/end` и слайдовый
`@slide:begin/end` стоят до первой строки `:root,`; от `:root,` и далее `app.css` байт-равен базе — `test_VIS01.py`
(33 passed) и `test_VIS09b.py::test_vis27_generator_check_rc0` зелёные в моём Docker-прогоне.

**ENV-27 (одно правило `width:100%; height:auto`).** Слайдовый блок использует для фигур `width: auto;
max-width: 100%; height: min(100cqh, calc(100cqw / var(--figure-aspect)))` с селекторами под `.deck-canvas` — в
каскад чтения (`figure.figure img` без `.deck-canvas`) правило не попадает, второй пары `width:100% + height:auto`
нет, ENV-27 зелёный. **Оценка «не ломает ли слайдовый вид»:** нет — фигуру вписывает слот через container-query
(`container-type: size` на `.deck-body`), пропорции сохраняются по `--figure-aspect`; это корректная замена
`width:100%;height:auto` для фиксированного холста, а не заглушка.

**Круг 2 (VIS-73).** Ре-бейзлайн VIS-3 под секцию `slide` — ровно одна строка `assert list(tokens) == [..., 'slide']`
+ docstring; проверки палитры/шрифтов/`:root,` и VIS-1/2/22/23/24 не ослаблены. `design/build_tokens.py` в круге 2
не правился. Соответствует Т.7 (ADR D3.1/D8 — отдельной задачей, не здесь).

## Блокирующие замечания (причина FIX)

### 1. VIS-35: при возврате в «Слайды» не сохраняется текущий слайд (реализация)

**Где.** `env/js/deck.js::toggleSlides()` (строки 370–374): при открытии всегда `openSlides(readingSlideIndex(), true)`,
т.е. слайд **пересчитывается** scroll-spy'ем (`readingSlideIndex`, строки 305–343) и сохранённая переменная `current`
игнорируется. `readingSlideIndex()` берёт первую ячейку, пересекающую верх кадра, — на одной и той же позиции
прокрутки 2500 px в `l06` результат недетерминирован относительно границы слайдов: при первом открытии — слайд `2`,
при возврате — слайд `3`.

**Доказательство.** Браузерный тест `tests/test_VIS09b.py::test_vis35_browser_switch_scroll_theme_and_key`
(нативно, Chrome): `slide0='2'`, после P→чтение→P `slide1='3'` → `AssertionError: assert '3' == '2'`. В Docker тест
skip («нет headless-браузера»), поэтому контур его никогда не ловил; это и есть ручной шаг, отложенный на ревьюера.

**Нарушение.** VIS-35 «состояние (слайд, scrollY чтения) сохраняется» и решения заказчика п.3 «без потери места»
/ п.5 «на тот же слайд, где я был». `scrollY` при этом сохраняется корректно (`readingScroll`), а слайд — нет.

**Правка (кодеру).** Различать «первый вход в слайды из чтения» (scroll-spy) и «возврат» (сохранить `current`).
Минимально — флаг `everOpened` (ставить в `openSlides`), а в `toggleSlides()` открывать
`openSlides(everOpened ? current : readingSlideIndex(), true)`. Первый вход по-прежнему открывает слайд ячейки в
кадре (Т.5 п.8), возврат — тот же слайд (Т.5 п.6). Проверить тем же браузерным тестом.

### 2. VIS-28/29: браузерный тест даёт ложный `minSize=1px` из-за распорок KaTeX (тест)

**Где.** `tests/test_VIS09b.py::test_vis28_29_browser_font_scale_and_overflow_indicator` (строка 1708–1728):
TreeWalker обходит все текстовые узлы `.deck-canvas` и берёт `getComputedStyle(parent).fontSize`; распорки KaTeX
`.vlist-s` содержат нулевой пробел `\u200b` и имеют `font-size: 1px` (внутренний трюк вертикального выравнивания
KaTeX, не видимый текст).

**Доказательство.** Нативный Chrome-замер слайда `l08` (hero): минимальные узлы — `SPAN.vlist-s`, текст `\u200b`,
`font-size: 1px` (4 шт.); весь видимый текст — `.markdown` 36px, `.deck-overflow` 24px, `.katex .mord` 44.8px. Итог
теста: `{'k':0.6667,'minSize':1,'overflow':'visible','indicator':True}` → `assert 1 >= 15.5` — ложный красный.

**Нарушение.** Тест не проверяет то, что декларирует («кегль видимого текста слайда ≥ N×k»), и потому невалиден:
он бы падал на любом слайде с формулами KaTeX, независимо от реализации. Реализация корректна (видимый текст ≥ 24px).

**Правка (кодеру).** В обходе пропускать нулевые/пустые текстовые узлы (`nodeValue.trim() === ''` уже отсеивает
обычные пробелы, но `\u200b` — не пробел) и/или внутренние распорки KaTeX (классы `.vlist-s`, `.vlist-t`, `.strut`,
`.katex-svg`, либо вообще узлы внутри `.katex` с `font-size: 1px`). Надёжно — фильтровать `el.closest('.vlist-s, .vlist-t, .strut')`
или проверять `nodeValue.replace(/[\u200b\u200e\u200f]/g, '').trim() === ''` до `continue`.

## Необязательные замечания (не мешают сами по себе, к FIX не относятся)

1. **Числа раскладок в отчёте кодера устарели.** `reports/coder-VIS-09b.md:97` — «title 143 / columns 46 / text 202
   / hero 1» (сумма 392) ≠ факту title 203 / columns 48 / text 261 / hero 1 (сумма 513). Реализация и тесты
   корректны (независимо сверено по собранному бандлу), расхождение — только проза отчёта; поправить при закрытии.
2. **`data/l16.json` ≈ 3,75 МБ** (3 751 029 Б). Лимита на размер `data/<slug>.json` в репозитории нет (ENV-21/47
   ограничивают `figures/*/interact`, не данные чтения); приемлемо. При желании — отдельная задача бюджета данных.
3. **Нарратив «Математическая корректность» спеки упоминает слот 1680/1662 px**, посчитанные для `pad=120`; при
   фактическом `pad=96` слот 1728 px и порог `24×900/1728 = 12.5 px`. Формула и тест (`font×slot_w/900≥N`,
   `slot_w = w−2·pad`) внутренне согласованы, число 24.68 верно; это неточность текста спеки, не реализации.
4. **`columns_max` без `BuildError`** (21 слайд авторазбивки с ≥3 фигурами, аддитивное `layout_error:"columns_max"`
   + видимая пометка `.deck-error`) — корректное разрешение Т.4 п.3, не «костыль»; на marked-пилоте 09c будет видно.
5. **Ручная проверка на реальном Chrome** теперь выполнена мной (не откладывается): VIS-36 браузерный — PASS;
   VIS-35 и VIS-28/29 — FIX (см. выше).

## Прогоны (логи и факты)

- **Docker регресс** (`course-tests:latest`, команда задания: `test_VIS09b.py test_ENV01.py test_VIS01.py
  test_ENV26.py test_ENV27.py test_ENV45.py test_ENV51.py test_ENV10.py test_ENV23.py -m "not slow"`):
  **128 passed, 12 skipped** (0 fail, exit 0). Skip — только «нет headless-браузера» (3×`test_VIS09b.py:1587`,
  4×`test_ENV26.py:371`, 5×`test_ENV51.py`).
- **Нативно** (`.venv-tests`, `PYTHONUTF8=1`, после Docker): `design/build_tokens.py --check` → `design/tokens.json: OK`,
  rc=0; `site/build_site.py` → `lessons: 24` / `env: lessons 24, slides 513`, rc=0.
- **Браузерно на хосте (Chrome)** — три браузерных теста `test_VIS09b.py`:
  `test_vis36_browser_slide_to_reading_cell_and_back` — **PASS**; `test_vis35_browser_switch_scroll_theme_and_key` —
  **FAIL** (slide `2`→`3`); `test_vis28_29_browser_font_scale_and_overflow_indicator` — **FAIL** (`minSize=1px`,
  распорки KaTeX `.vlist-s`).
- **Независимая сверка фактов колоды** (собранный бандл `site_build/env`): `schema_version=2`, 24 занятия,
  `slides_sum=513`, `deck_slides_sum=513`; раскладки title 203 / columns 48 / text 261 / hero 1 (сумма 513);
  `layout_error=columns_max` 21; hero `l08` n=18 cells [66,67,68] «Обычный гейткипинг» figures=1 text_chars=147;
  `data/l16.json` = 3 751 029 Б.

## Что не проверено

- Полный корпус `tests/ -m "not slow"` не перепрогонялся (ограничение времени); опираюсь на целевой Docker-регресс
  команды задания (128 passed / 12 skipped) + нативные проверки + браузерные три теста. Прогон тестера (a) уже дал
  полный блок брифа: 384 passed / 23 skipped.
- Браузерные тесты `test_ENV26.py`/`test_ENV51.py` (ENV-104 в стенде) на хосте не запускал — не входят в скоуп
  браузерной части VIS-09b; их структурная часть зелёная в Docker.
- Перевыгонка фигур не запускалась (по спеке запрещена); свежесть подтверждена неизменностью `figures/**` и единым
  `tool_sha256=25a05e1e…1cfa`.

---

## Круг 2 (2026-12-19) — вердикт

**Вердикт: PASS.** Оба блокирующих замечания круга 1 закрыты; фикс реализации и фикс теста проверены мной
нативно (headless Chrome на хосте) и Docker-регрессом команды задания. Проверялся только дифф круга 2
(`82a43e1..5adae24` = HEAD `5adae24`); круг 1 уже принят.

**HEAD ревью:** `5adae24` (фикс тестера). Дифф круга 2 — ровно 4 файла:
`env/js/deck.js` + `reports/coder-VIS-09b.md` (коммит кодера `9ae9461`), `tests/test_VIS09b.py` +
`reports/tester-VIS-09b.md` (коммит тестера `5adae24`). `specs/**`, `env/js/read.js`, `design/**`, ноутбуки,
`figures/**`, ADR, `site/**`, `course_viz/**` — 0 в диффе (проверено `git diff --name-only 82a43e1 5adae24`);
чужой `VIS-09a` не входит. Прогон: нативно `design/build_tokens.py --check` rc 0, `site/build_site.py` rc 0
(`env: lessons 24, slides 513`); утечек `python -m http.server 8010` нет (`Get-CimInstance Win32_Process`),
порт 8765 не трогался.

### Блокирующее 1 — VIS-35 (сохранение слайда): PASS

**Правка (`env/js/deck.js`, `9ae9461`).** Добавлено состояние `savedSlide` (строка 67); `closeSlides()` пишет
`savedSlide = current` (строка 286) — это единственная точка ухода в чтение (кнопка/клавиша `P` через
`toggleSlides`, кнопка «К ячейке в чтении» через `goToReadingCell`, `popstate` назад — все идут через
`closeSlides`). `toggleSlides()` при открытии берёт `savedSlide`, если он валиден
(`Number.isFinite(savedSlide) && 0 <= savedSlide < deck.slides.length`), иначе `readingSlideIndex()` (первый
вход — scroll-spy). `openSlides()` не менялся: прямой заход и `popstate` по `?view=slides&slide=n` по-прежнему
открывают слайд из URL. Корректность логики подтверждена чтением кода: первый вход — scroll-spy; возврат —
сохранённый слайд, без пересчёта scroll-spy; тема/листание не трогают `savedSlide` (меняют только `current`).

**Прогоны.** Нативный браузерный тест (`.venv-tests`, `PYTHONUTF8=1`,
`pytest tests/test_VIS09b.py -k "browser" -q -p no:cacheprovider -rfE`):
```
....                                                                     [100%]
4 passed, 29 deselected in 21.92s
```
Отдельно проверил сценарии сам (headless Chrome, разовый скрипт в `%TEMP%`, не в репозитории; собранный бандл
`site_build/env`; лог `%TEMP%\vis09b-r2-reviewer-scenarios.log`):
```
first_entry {'slide': '2', 'title': 'Часть 1. MDE и длительность на своих данных (≈40 мин)'}
after_leave {'y': 2500}
return_after_scroll0 {'slide': '2', 'title': 'Часть 1. MDE и длительность на своих данных (≈40 мин)', 'expected_saved': '2'}
direct_url {'slide': '3'}
direct_leave_return {'slide': '3'}
SCENARIOS_OK
```
Ключевой сценарий — `return_after_scroll0`: после ухода в чтение прокрутка чтения сброшена в 0, возврат в
«Слайды» даёт **слайд 2** (сохранённый), а не 0 (что дал бы scroll-spy на верху). Это детерминированное
доказательство фикса: на баге `82a43e1` тот же сценарий дал бы `0`.

**Недетерминированность теста VIS-35 (оценка, не блокирует).** Существующий браузерный тест
`test_vis35_browser_switch_scroll_theme_and_key` проверяет `slide1 == slide0` **на одной и той же позиции
прокрутки** (2500 px): на баге оба входа зовут `readingSlideIndex()` при том же `scrollY`, поэтому если
scroll-spy детерминирован, тест на баге **может пройти** (что тестер и отметил: на `82a43e1` VIS-35 прошёл один
раз). Это дыра в регресс-защите именно этого дефекта. Рекомендация (не блокирует, т.к. фикс верен и подтверждён
кодом + скриптом): усилить тест — после ухода в чтение **сменить позицию прокрутки** (например, `window.scrollTo(0, 0)`),
затем вернуться и проверить, что слайд равен сохранённому (а не scroll-spy на новой позиции). Мой сценарий выше —
готовый образец такого усиления. Отдельной задачей/в следующем круге.

### Блокирующее 2 — VIS-28/29 (браузерный замер кегля): PASS

**Правка (`tests/test_VIS09b.py`, `5adae24`).** Замер вынесен в `_FONT_FACTS_JS`: TreeWalker по `.deck-canvas`,
но в минимум попадает только **видимый** текст. Исключены: KaTeX-распорки `.vlist-s`/`.strut` (`\u200b`,
`font-size: 1px`); скрытая MathML-копия `.katex-mathml` (`clip: rect(1px,1px,1px,1px)`); узлы, пустые после
удаления zero-width/форматирующих символов (`\u200b-\u200f`, `\u2028-\u202f`, `\u2060`, `\ufeff`) и `trim()`;
узлы с `display:none` / `visibility:hidden|collapse` (на самом элементе или предке). `aria-hidden` намеренно **не**
используется — верно: у KaTeX именно видимая HTML-копия формулы (`.katex-html`) помечена `aria-hidden="true"`
(для скринридеров), фильтр по `aria-hidden` выкинул бы видимый текст формулы и ослабил бы тест; исключена только
скрытая `.katex-mathml`.

**Тест не ослаблен.** Порог прежний: `minSize ≥ N × k − 0.5`, `N = tokens['slide']['font']['min']` (24) из
`tokens.json` (литерала нет), `k` из `transform: scale(k)`. Слайд — `_formula_text_slide` (самый длинный
`text`/`columns`-слайд с формулой; сейчас `l11`, слайд 5). Проверка не вакуумна:
`assert facts['katex'] > 0 and facts['struts'] > 0` (на слайде реально KaTeX и его распорки),
`assert facts['visibleCount'] > 0`. Новый детектор `test_vis28_browser_visible_text_mutant_and_hidden_mutant`
на том же слайде: базовый минимум ≥ N×k; мутант 1 — видимый `span` 10 px роняет минимум до 10 px
(`< N×k`, тест красный); мутант 2 — тот же `span` с `display:none` не считается (`minSize`/`visibleCount`
возвращаются к базовым); мутант 3 — видимый узел из одного `\u200b` (`font-size: 1px`, не `.vlist-s`) не
считается. Ложный `minSize=1px` из `.vlist-s` устранён; видимый текст формулы (`.katex-html`) по-прежнему
считается. Оба браузерных теста кегля нативно — PASS (см. «4 passed» выше). Тестер воспроизвёл дефект на
`82a43e1` до правки (`AssertionError: assert 1 >= ((24 * 0.666667) - 0.5)`, `minSize: 1`) — тест действительно
пинит именно видимый текст, а не «зелёная без проверки».

### Регресс

Docker `course-tests:latest` (команда задания: `test_VIS09b.py test_ENV01.py test_VIS01.py test_ENV26.py
test_ENV27.py test_ENV45.py test_ENV51.py -q -m "not slow" -p no:cacheprovider -rfEs`):
```
.............................ssss....................................... [ 56%]
......................s.....................sss....sssss                 [100%]
SKIPPED [4] tests/test_VIS09b.py:1587: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [4] tests/test_ENV26.py:371: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
SKIPPED [4] tests/test_ENV51.py:566: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
SKIPPED [1] tests/test_ENV51.py:671: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
115 passed, 13 skipped in 167.59s (0:02:47)
```
Exit 0. Skip — только отсутствие headless-браузера в контейнере. Число skip выросло с 12 (у кодера на `9ae9461`)
до 13: добавлен 4-й браузерный тест `test_vis28_browser_visible_text_mutant_and_hidden_mutant` (детектор-мутант),
что ожидаемо. Все целевые структурные тесты и стражи ENV-26/27/45/51, VIS-01 зелёные без правок.

### Необязательные замечания (не блокируют)

1. **Числа раскладок** в отчёте кодера исправлены на факт `title 203 / columns 48 / text 261 / hero 1`
   (сумма 513) — подтверждено (`reports/coder-VIS-09b.md:270–271`), сверено по собранному бандлу независимо.
2. **`data/l16.json` ≈ 3,75 МБ** — лимита на `data/<slug>.json` нет (ENV-21/47 ограничивают `figures/*/interact`);
   приемлемо.
3. **Нарратив слота в спеке (`specs/VIS-09b.md:328,361`)** — «слот 1680 px / порог 1662 px = 24 × 900 / 13»
   посчитаны для `pad=120`; при фактическом `pad=96` слот `1920 − 2×96 = 1728 px`, порог `24 × 900 / 1728 = 12.5 px`.
   Формула и тест (`svg_font_px × slot_w / 900 ≥ N`, `slot_w = w − 2·pad`) внутренне согласованы и верны
   (факт hero `12.854947 × 1728 / 900 = 24.68 ≥ 24`); расхождение — только проза спеки. Спеку править не
   разрешено (скоуп — `reports/reviewer-VIS-09b.md`); рекомендуется поправить одной строкой при следующем
   касании спеки, на приёмку не влияет.

### Итог круга 2

Оба блокирующих замечания закрыты: (1) реализация VIS-35 сохраняет слайд при возврате из чтения — код корректен,
браузерный тест и независимые сценарии подтверждают (в т.ч. детерминированный сценарий «прокрутка в 0 → возврат
на сохранённый слайд»); (2) браузерный тест VIS-28/29 измеряет только видимый текст, не ослаблен, антивакуумен,
мутанты ловятся. Границы круга 2 соблюдены, регресс зелёный. **PASS.**
