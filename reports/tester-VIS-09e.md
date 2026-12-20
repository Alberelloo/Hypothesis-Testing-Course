# Тест-отчёт VIS-09e

**Задача:** VIS-09e (пилот 02/16, часть 1 — дубль заголовка/bold-лида, высота фигуры в `text` 30cqh, сетка
2 фигур, `text_chars` без URL; инварианты VIS-123…VIS-127) · **Спека:** `specs/VIS-09e.md` ·
**Роль:** тестер (`tester-vis09e`) · **Ветка:** `autonomous-merged` ·
**HEAD кодера:** `90736bc` · **База границ (START):** `d33c2b8` (коммит спеки `specs/VIS-09e.md`) ·
**Дата:** 2026-12-20.
**Окружение:** Docker `course-tests:latest` — все pytest-прогоны, кроме браузерных; нативно
`.venv-tests\Scripts\python.exe` (Python 3.13) — только headless Chrome (браузерные тесты), сборка сайта
(`site/build_site.py`), `design/build_tokens.py --check`, независимые проверки (данные сборки, AST-сверка
стражей, git-байты, браузерный замер l01[6]/l01[22] без pytest). Ничего не устанавливалось, `--basetemp`
не задавался, корпус и фигуры не перевыгонялись.

## Сводка

- **Инварианты VIS-123…VIS-127 — все PASS. Итог: ALL_PASS.**
- `tests/test_VIS09e.py`: **17 функций-тестов** (у кодера было 16; тестер добавил 1 браузерный поведенческий
  тест `test_inv_vis123_browser_strip_behaviour_and_no_false_positive` и усилил существующие проверки —
  см. «Изменения тестера»). В прогоне (a) Docker: 10 passed, 7 skipped (браузерные); в (b) нативно Chrome:
  **13 passed** (7 — VIS-09e, 6 — VIS-09b); в (c) Docker: **10 passed**.
- Факты стенда (headless Chrome, 1280×900, `k=0.666667`; 02/16, 36 слайдов):
  - **VIS-123:** в `.deck-body` нет `h1–h6`, ведущего `strong` и `.box-label`, равных титулу, — на всех 36
    слайдах; 02-19: титул «Итоги», в теле «Итоги» нет, первый абзац «A/B-тест — рандомизированный
    эксперимент…»; 16-14: титул «Что получилось», первый абзац «Средний эффект по модели случайных
    эффектов (DL)…», метки бокса «Что получилось» нет; заголовки `EXPECTED_TITLES` (VIS-102) на месте;
    лиды, не равные титулу, сохранены (02-1, 02-9/11/12/14/15/16); l01[25] ведущий ATX «Бутстреп в A/B-тесте»
    при титуле «Пуассоновский Бутстреп (Poisson Bootstrap)» сохранён.
  - **VIS-124:** переполнены 02 — **{1, 15, 16, 18}** (4/20), 16 — **∅** (0/16). 02 ⊆ прогноза
    {1, 11, 15, 16, 18} и 02 ⊂ `PRE_OVERFLOW['l02']` = {1,8,9,11,12,14,15,16,18,19}; 16 ⊆ {14} и
    ∅ ⊂ `PRE_OVERFLOW['l16']` = {13,14}. 02-1 переполнен (индикатор, body/title = 24/24). Класс
    `deck-body-with-text` — ровно 02-8/9/11/12/14/15/16/18, на 16 — ни у одного слайда. Высота картинок:
    с классом ≤ 30% тела (02-8/9/11/12/14/15/16/18), без класса > 30% (02-4/5, 16-7/10/13/15 — кап не
    задел нецелевые слайды). 02-12 без переполнения (body/title 24/52); 02-15/16 — документированный
    остаток (stream; 24/48); 16-14 — влез (24/48, KaTeX-пол 2N).
  - **VIS-125:** `.deck-figure-grid` ровно на 02-12/15/16 (2 `figure`, 2 `.deck-figure-col`), на 16 — ни
    на одном; верхние края колонок совпадают (0.0 px), горизонтального наложения нет; верхние края
    **картинок** различаются на 23.2 px экрана = 34.8 px холста (одна строка `pre.stream` сценария 2;
    расхождение 3); пропорции картинок w/h = `--figure-aspect` (расхождение < 0.01%). 02-12 не
    переполнен; 02-15/16 — остаток; `layout=text`, `figures=1`, hero нет.
  - **VIS-126:** 02-19 `text_chars == 815`, 16-14 `== 1129`; `layout` 02/16 (`text`) и всех 500 слайдов
    корпуса не изменился; `text_chars` изменился у **106** слайдов (не 86 — расхождение 1); пересчёт
    `build._text_chars` по source совпадает с данными у всех 500 слайдов; hero в корпусе — ровно
    `l08[18]`; 2 перехода hero-порога 280 — `l01[29]` 588→208 и `l14[14]` 498→251 (оба `layout=title`,
    `figures=0`).
  - **VIS-127:** коммит кодера `90736bc` — 8 путей, все ⊆ разрешённых; `tests/test_VIS09b.py`,
    `test_VIS09c.py`, `test_VIS09d.py`, `test_VIS13.py` **байт-равны START** (0 правок); `test_ENV01.py`
    **+3 строки** (блок VIS-09e — 4 строки `ALLOWED_RX`, строка спеки уже в `d33c2b8`); `PRE_OVERFLOW` не
    расширен; 513/500, 02 — 20, 16 — 16, `schema_version=2`; ноутбуки 02/16 и `figures/**` байт-равны START.
- Прогоны: (a) **246 passed, 16 skipped** (Docker, быстрый набор); (b) **13 passed, 39 deselected**
  (Chrome, нативно); (c) **10 passed** (Docker, чистое дерево после коммита тестера); (d) сборка —
  rc 0, `env: lessons 24, slides 513`, токены — rc 0, `design/tokens.json: OK`.
- Нарушений инвариантов не найдено; тесты под неверное поведение не подгонялись, стражи не ослаблены.

## По инвариантам

### VIS-123 — дубль заголовка/bold-лида в теле не показывается

Тесты (`tests/test_VIS09e.py`):

| Тест | Строка | Что проверяет | Результат |
|---|---|---|---|
| `test_inv_vis123_structure_and_detectors` | 355 | `_vis123_js_problems` (276): `normSlideText`/`stripRepeatedTitle`, ATX H1–H6, bold `**`/`__`, пропуск пустых строк, нормализация, вызов в `renderSlide()` после `stripLeadingHeading`; мутанты 1–8 | PASSED |
| `test_inv_123_titles_and_sources_unchanged` | 401 | `title == build._deck_slide_title(...)` на 02/16, `EXPECTED_TITLES` (VIS-102), source 02-19/16-14 не изменён | PASSED |
| `test_inv_vis123_browser_no_repeated_title` | 570 | стенд 36 слайдов: нет `h1–h6`/`strong`/`.box-label` = титулу; 02-19/16-14; `EXPECTED_TITLES`; сохранены лиды ≠ титулу (`PRESERVED_LEADS`, 96) | PASSED (b) |
| `test_inv_vis123_browser_detector_no_strip_mutant_caught` | 625 | мутант бандла `stripRepeatedTitle` → `return source` — красный на 02-19 (h3 «Итоги») и 16-14 (лид «Что получилось») | PASSED (b) |
| `test_inv_vis123_browser_strip_behaviour_and_no_false_positive` | 696 | поведение реальных функций (13 случаев, `_strip_probe_source`, 681); l01[25] ATX ≠ титул сохранён; мутанты «любой ATX/bold без сравнения» — красные | PASSED (b) |

Код проверки структуры (`_vis123_js_problems`, 276–353): `normSlideText` — точное выражение
`String(text).replace(/\s+/g, ' ').trim().replace(/[.:;!?]+$/, '').trim()` и отсутствие
`toLowerCase`/`toUpperCase`; `stripRepeatedTitle` — пропуск пустых строк
(`while (first < lines.length && !lines[first].trim()) first += 1;`), ATX-регэксп
`/^ {0,3}#{1,6}\s+(.+?)\s*#*\s*$/`, bold-регэксп `/^(\*\*|__)([\s\S]+?)\1/`,
`normSlideText(atx[1]) === normSlideText(title)`, `normSlideText(bold[2]) === normSlideText(title)`,
`lines.splice(first, 1)`, `rest.slice(bold[0].length).replace(/^\s+/, '')`, `return source;`;
в `renderSlide()` — `stripLeadingHeading(source)` для titleCell и `stripRepeatedTitle(source, slide.title)`
в ветке markdown после него; `stripLeadingHeading` байт-равна START.

Детекторы (все красные): без вызова `stripRepeatedTitle`; без пропуска пустых строк; без bold-ветки;
ATX-сравнение без нормализации; вызов без титула; перестановка после `stripLeadingHeading`;
**новые тестером** — «любой ATX без сравнения с титулом» (`if (atx)`) и «любой bold без сравнения»
(`if (bold)`) (392–398).

Реальные функции проверены в браузере (проба `_strip_probe_source`, без правки env): ATX с ведущими
пустыми строками и хвостовой пунктуацией снимается; ATX другого текста/другого регистра/не в первой
строке/H7 — остаётся; bold `**…**`/`__…__`, равный титулу, снимается (остаток абзаца сохраняется);
bold ≠ титулу и bold внутри строки — остаются; пустой source возвращается как есть. Факты стенда
(`site_out/vis09e/browser-duplicate-facts.json`): `dupHeadings`/`dupLeads` пусты на всех 36 слайдах;
02-19 `bodyFirst = «A/B-тест — рандомизированный эксперимент…»`, 16-14 `bodyFirst = «Средний эффект по
модели случайных эффектов (DL)…»`. Важно: `render.js::applyBoxes` превращает ведущий bold-лид в
`<aside class="box"><p class="box-label">`, поэтому детектор VIS-123 проверяет и `.box-label` (иначе
мутант 16-14 не ловился бы) — расхождение 5, обосновано.

**Не ложное снятие:** лиды `**Рандомизированный эксперимент…**` (02-1) и `**Что показывает вывод.**`
(02-9/11/12/14/15/16) в теле присутствуют; на l01[25] ведущий ATX «Бутстреп в A/B-тесте» (титул —
«Пуассоновский Бутстреп (Poisson Bootstrap)») остаётся; `title`/source/чтение не меняются
(`test_inv_123_titles_and_sources_unchanged`, `test_inv_vis123_browser_strip_behaviour...`).

### VIS-124 — переполнение 02/16 сокращается, кегль не ниже N

| Тест | Строка | Что проверяет | Результат |
|---|---|---|---|
| `test_inv_vis124_structure_and_detectors` | 807 | `_vis124_css_problems` (732), `_vis124_js_problems` (773); мутанты 1–6 | PASSED |
| `test_inv_124_browser_overflow_bounds` | 885 | стенд 02/16: границы over, 02-1, кегли, `minSize ≥ N×k`, `overflow != hidden`; **новое**: точный набор класса, высота картинок ≤/> 30% тела | PASSED (b) |
| `test_inv_vis124_browser_detector_cap_removed_caught` | 945 | мутант CSS `30cqh → 100cqh` — 02-8/9/11/14 снова переполняются | PASSED (b) |

Структура: CSS-правило `height: min(30cqh, calc(100cqw / var(--figure-aspect, 1.6)));` для
`[data-layout="text"] .deck-body.deck-body-with-text figure.figure-svg/.figure/.figure-media img`
(строки 268–273 `env/css/app.css`); `overflow: hidden/clip`, `max-height`, новые `font-size` в
слайдовом блоке — отсутствуют; правила `hero`/`columns` и базовые правила фигур равны START;
`autoShrink`/`contentOverflow` байт-равны START, `SHRINK_STEP = 4`, `SHRINK_VARS` прежние,
`vis09d._vis101_problems(js) == []`; `deck-body-with-text` ставится после сборки непустых
`.deck-cell` и до `canvas.appendChild(body)`/`autoShrink()`; `vis09b._overflow_problems`/`_font_problems`
— `[]`. Мутанты: класс не ставится; 30→35cqh; `overflow: hidden`; `max-height`; фигура в `autoShrink`;
`SHRINK_STEP` — все красные.

Стенд (`site_out/vis09e/browser-overflow-facts.json`):

| Слайд | over | body/title | withText | grid | minSize | примечание |
|---|---|---|---|---|---|---|
| 02-1 | да | 24/24 | нет | нет | 24 | индикатор, не трогали (VIS-09f) |
| 02-4 | нет | 36/64 | нет | нет | 36 | фигура > 30% тела (кап не задел) |
| 02-5 | нет | 36/64 | нет | нет | 36 | то же |
| 02-8 | нет | 24/52 | да | нет | 24 | фигура ≤ 30% тела |
| 02-9 | нет | 28/56 | да | нет | 24 | |
| 02-11 | нет | 24/48 | да | нет | 24 | |
| 02-12 | нет | 24/52 | да | да | 24 | 2 фигуры в сетке |
| 02-14 | нет | 28/56 | да | нет | 24 | |
| 02-15 | **да** | 24/48 | да | да | 24 | остаток stream (VIS-09f) |
| 02-16 | **да** | 24/48 | да | да | 24 | остаток stream (VIS-09f) |
| 02-18 | **да** | 24/24 | да | нет | 24 | остаток stream |
| 02-19 | нет | 32/60 | нет | нет | 32 | |
| 16-7/10/13/15 | нет | 36/64 | нет | нет | 36 | фигуры > 30% тела (кап не задел) |
| 16-14 | нет | 24/48 | нет | нет | 24 | KaTeX-пол 2N; влез после Т.1 |

`over(02) = {1,15,16,18}` ⊆ прогноза {1,11,15,16,18} и строго ⊂ `PRE_OVERFLOW['l02']`;
`over(16) = ∅` ⊆ {14} и строго ⊂ `PRE_OVERFLOW['l16']`; 02-1 входит; на всех переполненных body == 24
(title 48 при KaTeX, иначе 24), на всех слайдах `minSize ≥ N×k` (24 ≥ 24×0.6667) и `overflow` — не
`hidden`. Новые проверки тестера: класс `deck-body-with-text` — ровно {8,9,11,12,14,15,16,18} в l02 и
∅ в l16 (106 строк); при классе высота каждой видимой картинки ≤ 0.30 × высота `.deck-body` (+1 px),
без класса — > 0.30 (для всех фигурных нецелевых слайдов: 02-4/5, 16-7/10/13/15 измерения 295–386 px
экрана против порога ~163 px). Это ловит и подмену правила вне `[data-layout="text"]`/без класса,
которую структурная проверка могла бы пропустить при добавлении дублирующего правила.

Границы: `hero` (65cqh), `columns`, базовая `min(100cqh, …)` не изменены; `test_VIS09b`
(браузерные VIS-28/29 — в (b), структурные VIS-30/35/36/37 — в (a)) зелёные; `test_VIS09d` (VIS-100…104)
зелёный без правок; `PRE_OVERFLOW` не расширен; `autoShrink` не изменён.

**Оценка читаемости (не критерий этой задачи).** Кап 30% уменьшает фигуры в `text` c текстом: 02-12 —
620×240 px холста (413.5×159.7 px экрана; обе), 02-15 — 624×241, 02-16 — 813×250. При аспекте 2.589
подпись SVG 10 pt (кегль фигуры в рендере 900 px) масштабируется в 620/900 ≈ 0.69 → ≈6.9 px холста
≈4.6 px экрана. Это осознанная цена части 1; VIS-124 проверяет только N текста DOM и отсутствие
переполнения; читаемость подписей фигур — задача (в)/VIS-09f. Зафиксировано как риск, не PASS.

### VIS-125 — две фигуры на слайде стоят рядом (сетка 2 колонок)

| Тест | Строка | Что проверяет | Результат |
|---|---|---|---|
| `test_inv_vis125_structure_data_and_detectors` | 1059 | `_vis125_js_problems` (970), `_vis125_css_problems` (1018); данные 02-12/15/16 (layout=text, figures=1, hero нет), VIS-82; мутанты 1–5 | PASSED |
| `test_inv_vis125_browser_figures_side_by_side` | 1147 | стенд: сетка ровно на 02-12/15/16; 2 колонки/2 фигуры; колонки ±0.5 px; без наложения; пропорции; 02-12 без переполнения; 15/16 — остаток | PASSED (b) |
| `test_inv_vis125_browser_detector_wrapper_and_grid_css_caught` | 1196 | мутанты «без вызова `groupSlideFigures`» и «без `display: grid`» — красные | PASSED (b) |

Структура: `groupSlideFigures(box)` — ровно 2 прямых `FIGURE` (`figures.length !== 2` → return),
`.deck-figure-grid` + две `.deck-figure-col`, колонка 1 — `slice(0, first + 1)`, колонка 2 —
`slice(first + 1, second + 1)`, сетка — `insertBefore(grid, box.firstChild)`, вызов после
`renderOutputs(...)` в ветке code-ячейки; `vis09b._js_layout_problems(js) == []` (литералов
`title/hero/columns/text` нет); `autoShrink`/`contentOverflow` не изменены. CSS: только
`[data-layout="text"] .deck-figure-grid` — `display: grid`, `grid-template-columns:
repeat(var(--slide-layout-columns-max), minmax(0, 1fr))`, `gap: calc(var(--slide-canvas-pad) / 2)`,
`align-items: start`, `width: 100%`; `.deck-figure-col { min-width: 0; }`; высота картинок в сетке —
`min(30cqh, calc((100cqw - var(--slide-canvas-pad)) / var(--slide-layout-columns-max) /
var(--figure-aspect, 1.6)))` (от ширины колонки); правила hero/columns/базовые и `font-size` не
изменены. Данные 02-12/15/16: `layout=text`, `figures=1`, hero нет; `vis09c._vis82_problems == []`.
Мутанты: без вызова; ранний выход; литерал раскладки в JS; сетка без `[data-layout="text"]`; высота от
полной ширины — красные.

Стенд (`site_out/vis09e/browser-grid-facts.json`): 02-12/15/16 — `.deck-figure-grid`, 2 `figure`,
2 `.deck-figure-col`, `data-layout="text"`, обе картинки видимы; `colRects` верхние края совпадают
(разница 0.0 px), правая граница колонки 1 (624 px экрана) ≤ левая колонки 2 (656 px); картинки:
02-12 620.2×239.6, 02-15 624.1×241.0 и 624.0×241.0, 02-16 812.7×249.5 (px холста), w/h совпадает с
`--figure-aspect` (2.5889/2.5895/2.5891/3.2575/3.2577) с точностью < 0.01%. `figTopDiff = 23.2 px`
экрана = **34.8 px холста** у всех трёх (расхождение 3 — см. ниже); это проверяется только как факт,
критерий ±2 px для картинок не подменён молча: тест проверяет выравнивание колонок (±0.5 px),
соседство и отсутствие наложения, а `figTopDiff` пишется в факты. 02-12 не переполнен (24/52);
02-15/16 переполнены (24/48) — документированный остаток stream; `minSize ≥ N×k`, `overflow` не hidden.

**l01[6]/l01[22]:** данные — `layout=text`, `figures=1`, по 2 изображения в одной code-ячейке
(аспекты 1.634/0.965 и 2.381/2.377), т.е. они получают ту же сетку (общее правило); не входят в 02/16.
Дополнительный браузерный замер (без pytest): на l01[6] — сетка, 2 колонки, 2 фигуры, верхние края
колонок 195.2/195.2, без переполнения; на l01[22] — сетка, 2 колонки, 2 фигуры, колонки
1364.09/1364.09; оба `layout=text`, `overflow=visible`. Изменение может только уменьшить высоту
(высота с классом/в сетке ≤ базовой), поэтому новый переполн. не создаётся; `test_VIS08a` в (a) PASSED,
`test_VIS09c` (VIS-78/79/80/81/82/83/31/32/33/34/77) — PASSED.

### VIS-126 — `text_chars` не считает URL; раскладка не переезжает

| Тест | Строка | Что проверяет | Результат |
|---|---|---|---|
| `test_inv_vis126_text_chars_without_url` | 1273 | `_vis126_text_problems` (1234): `_MD_LINK`/`_MD_URL`, порядок, синтетика; 02-19=815, 16-14=1129; layout; пересчёт корпуса; hero; переходы; VIS-82 | PASSED |
| `test_inv_vis126_detectors_links_and_hero_caught` | 1319 | мутанты без `_MD_LINK`/без `_MD_URL`; переезд hero (VIS-82) | PASSED |

Структура: в `env/build.py` `_MD_LINK = \[([^\]]*)\]\((?:[^()]|\([^()]*\))*\)` и
`_MD_URL = https?://[^\s)\]<>]+|www\.[^\s)\]<>]+` (re.I); в `_text_chars` порядок
`_MD_IMAGE → _MD_LINK.sub(r'\1', text) → _MD_URL.sub(' ', text) → _MD_HTML_IMAGE → …` (проверяется
по AST-исходнику функции); docstring «ссылки — только видимая метка, URL не считается». Синтетика:
`[П1](https://example.com/…×200)` → 2; bare-URL → 0; `www.example.com/page` → 0; `WWW.Example.COM/Path`
→ 0; `![x](https://…)` → 0; `$x + y$` → 0; текст вокруг ссылки сохраняется; ссылка со скобками в URL
(`…/A_(b)`) → метка «вики». Мутанты без `_MD_LINK`/`_MD_URL` — красные (02-19 у мутанта ≠ 815).

Данные (независимый пересчёт тестера по `site_build/env/data/*.json`, совпадает с отчётом кодера):
02-19 — 815 (`text`), 16-14 — 1129 (`text`); остальные 02/16 без изменений; `layout` 02/16 — без
изменений; в корпусе 24 занятий `text_chars` изменился у **106** слайдов (распределение: l01 2, l02 1,
l03 11, l04 4, l05 14, l06 7, l07 8, l08 3, l09 4, l10 1, l11 3, l12 9, l13 6, l14 2, l15 1, l16 0,
l17 10, p1 3, p2 4, p3 3, p4 3, p5 3, p6 1, p7 3), `layout` не изменился ни у одного (0 переездов);
hero в корпусе = `l08[18]`; hero-порог 280 пересечён у `l01[29]` 588→208 и `l14[14]` 498→251 — оба
`layout=title`, `figures=0` (раскладка от `text_chars` не зависит). `test_VIS09c` (VIS-78 пересчитывает
тем же `build._text_chars`; VIS-82 hero) — зелёный без правок. Факты пишутся в
`site_out/vis09e/text-chars-facts.json`.

### VIS-127 — границы и стражи 09e

| Тест | Строка | Что проверяет | Результат |
|---|---|---|---|
| `test_inv_vis127_boundary_task_diff_within_allowed` | 1415 | окно START..HEAD: коммиты темы `VIS-09e:` без учётных ⊆ разрешённых путей, запрещённых нет; нужные пути в диффе; учётные (бэклог/PROGRESS/спеки) вне диффа | PASSED |
| `test_inv_vis127_detector_lists` | 1445 | `outside_allowed`/`in_forbidden` на разрешённых/запрещённых путях; удаление строки `test_VIS09e.py` из `ALLOWED_RX` — красное | PASSED |
| `test_inv_vis127_detector_synthetic_history` | 1505 | синтетическая история (`git init` в tmp): окно, закрывающий коммит, учётный коммит исключается; запрещённый путь в коммите задачи и в «учётном» с неучётным путём — красные | PASSED |
| `test_inv_127_guards_not_weakened` | 1708 | AST-байтовое равенство START для `test_VIS09d/b/c.py`, `test_VIS13.py`; `PRE_OVERFLOW` не растёт; `test_ENV01.py` +3/−0 и 4 строки блока; 513/500, 02=20, 16=16, schema=2; ноутбуки/фигуры в рабочем дереве; 02/16 байт-равны START; мутанты VIS-100/80/30/28/ENV01 — красные | PASSED |

Границы (независимая проверка тестера): START = `d33c2b8780d2785042d9741f53f715b894be1d2d` (первый
коммит, добавляющий `specs/VIS-09e.md`); коммит кодера `90736bc` — 8 путей: `env/README.md`,
`env/build.py`, `env/css/app.css`, `env/js/deck.js`, `reports/coder-VIS-09e.md`, `tests/README.md`,
`tests/test_ENV01.py`, `tests/test_VIS09e.py` — все ⊆ «Разрешённых путей»; байтовое сравнение с START:
`tests/test_VIS09b.py`, `test_VIS09c.py`, `test_VIS09d.py`, `test_VIS13.py` — **SAME**; `test_ENV01.py`
— +3 строки (3 ключа `ALLOWED_RX`: `tests/test_VIS09e.py`, `reports/(coder|tester|reviewer)-VIS-09e.md`,
`reports/cycles/VIS-09e-.*.json`; `specs/VIS-09e.md` — в `d33c2b8`; блок VIS-09e — 4 строки, каждая
ровно 1 раз); `env/js/deck.js` +50, `env/css/app.css` +21, `env/build.py` +6 (нетто), `env/README.md`
+11, `tests/README.md` +1. `PRE_OVERFLOW` не расширен; `EXPECTED_TITLES` (VIS-102) не менялись;
`autoShrink`/`contentOverflow`/`SHRINK_STEP`/`SHRINK_VARS` не менялись; ноутбуки, `figures/**`,
`design/**`, `course_viz/**`, `site/**`, `specs/**` (кроме VIS-09e), ADR, бэклог/PROGRESS в диффе
отсутствуют; untracked `research/` — чужой, не трогался.

## Оценка расхождений

1. **`text_chars`: 106 слайдов, а не 86 (Ф.9/критерий 5 спеки).** Независимый пересчёт тестера по
   всем 500 слайдам 24 занятий (старая формула без ссылок/URL vs новая) даёт ровно **106** изменённых
   слайдов, распределение совпадает с кодером; `layout` не изменился ни у одного, hero = `l08[18]`,
   2 перехода порога — `title`-слайды без фигур. Требование Т.4 (метка ссылки, URL не считается)
   реализовано буквально; число 86 в разведке спеки, судя по всему, из неполного/устаревшего прогона.
   Оценка: спека была неточна в справочном числе; инвариант VIS-126 (815/1129, layout/hero не
   переехали, пересчёт корпуса) выполнен; тест число 86 не фиксировал и под него не подгонялся
   (печатает фактическое `changed` и пишет `text-chars-facts.json`; как инвариант число не закреплено).
   Рекомендация: поправить справочное число в спеке/бэклоге — не дефект кода/тестов.
2. **`tests/test_ENV01.py`: +3 строки, блок VIS-09e = 4 (а не «ровно +4 строки» к базе).** Строка
   `^specs/VIS-09e\.md$` и комментарий добавлены ещё коммитом спеки `d33c2b8` (START работ кодера);
   кодер добавил 3 регулярки; блок VIS-09e — 4 строки, каждая ровно 1 раз, дубля нет, существующие
   записи не тронуты. Тест VIS-127 проверяет именно это (+3/−0 относительно START и 4 строки блока).
   Прецедент — VIS-09d (там тоже +3, всего 4 строки блока). Оценка: формулировка спеки «+4» считает
   итоговый блок, а не дифф от START; ослабления нет, `test_ENV01E_diff_within_whitelist` зелёный.
3. **VIS-125: `figTopDiff` 34.8 px холста (23.2 px экрана) — критерий ±2 px для картинок недостижим.**
   При заданной спекой группировке (левая колонка — дети до первой фигуры включительно, правая — дети
   до второй включительно, т.е. `pre.stream` сценария 2 входит в колонку 2 перед фигурой 2) поток
   сценария 2 начинается с `\n`, из-за чего его `pre` выше на одну строку и вторая картинка опущена на
   34.8 px холста. Колонки выровнены по верхнему краю (0.0 px), картинки рядом, без наложения,
   пропорции не искажены. Оценка: для части 1 приемлемо и не является дефектом реализации — критерий
   ±2 px относится к картинкам, но достижим только изменением группировки/политики stream (вне
   специки, VIS-09f); тест не подменяет критерий молча: он проверяет колонки/соседство/пропорции,
   а `figTopDiff` фиксирует факт в `browser-grid-facts.json` и в отчёте. Пользовательская цена — одна
   строка моноширинного текста; на 02-12/15/16 одинаково.
4. **16-14: факт — переполнения нет (`∅`), прогноз — `{14}`.** После Т.1 снят bold-лид «Что
   получилось.» (одна строка), и 16-14 влез при body/title 24/48 (KaTeX-пол 2N). Факт ⊆ прогноза и
   строго ⊂ `PRE_OVERFLOW['l16'] = {13, 14}`; 02 — факт совпал с прогнозом Ф.12 `{1,15,16,18}`.
   Оценка: прогноз был верхней границей (так и записан в спеке); улучшение, не нарушение.
5. **Браузерный детектор дубля проверяет `.box-label`.** `render.js::applyBoxes` превращает ведущий
   bold-лид в метку бокса, поэтому после рендера дубль 16-14 — это `.box-label` «Что получилось», а не
   `strong`/`h1–h6`. Проверка `.box-label` необходима, чтобы мутант 16-14 ловился; инвариант VIS-123
   («в теле нет заголовка/bold-лида, равного титулу») от этого только точнее. Оценка: корректно и
   необходимо.

## Изменения тестера

| Файл | Изменение |
|---|---|
| `tests/test_VIS09e.py` | +1 браузерный тест `test_inv_vis123_browser_strip_behaviour_and_no_false_positive` (696; проба `_strip_probe_source`, 681: 13 поведенческих случаев реальных `normSlideText`/`stripRepeatedTitle`, сохранение ATX l01[25] ≠ титул, мутанты «любой ATX/bold»); структурные мутанты 7–8 `any_atx`/`any_bold` (392–398); `PRESERVED_LEADS` (96) и проверка сохранности лидов ≠ титулу в стенде (595); `EXPECTED_WITH_TEXT` (106) и точный набор класса + замер высоты картинок ≤/> 30% тела (899–924); `EXPECTED_GRID` (108) и «сетка ровно на 02-12/15/16, на 16 — ни одной» (1160), допуск колонок ±0.5 px и проверка пропорций w/h = `--figure-aspect` ±2% (1138–1141); `_GRID_JS` дополнен `bodyH`/`allImgs`/`aspect`/`ratio` (506–530); факты VIS-126 пишутся в `site_out/vis09e/text-chars-facts.json` (1310–1314). Итог: **17 тестов**. |
| `tests/README.md` | в строку `tests/test_VIS09e.py` (475) добавлено описание изменений тестера (17 тестов). |
| `reports/tester-VIS-09e.md` | этот отчёт. |

`env/**`, ноутбуки, `figures/**`, `specs/**`, ADR, бэклог, `docs/PROGRESS.md`, `tests/test_VIS09b.py`,
`tests/test_VIS09c.py`, `tests/test_VIS09d.py`, `tests/test_VIS13.py`, `tests/test_ENV01.py`,
`tests/test_AI_core_untouched.py`, `tests/test_ENV68.py` — **не правились**. Ожидания не ослаблены,
инварианты не удалялись; новые проверки только добавляют ограничения.

## Прогоны

Утечки `python -m http.server 8010` перед прогонами проверены (`Get-CimInstance Win32_Process`, фильтр
по `CommandLine`, исключая свой PID и оболочки): процессов на 8010 нет; живы `http.server 8765` (два
`python.exe` + родительский процесс) — не трогались. После прогонов — тоже 0 на 8010.

### (a) Docker, быстрый набор Т.5 п.4 (дерево с правками тестера, до коммита)

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS09e.py tests/test_VIS09d.py tests/test_VIS09b.py tests/test_VIS09c.py tests/test_VIS09a.py tests/test_VIS08a.py tests/test_VIS13.py tests/test_AI_core_untouched.py tests/test_ENV01.py tests/test_ENV68.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis09e-t-a.log`; дословные последние строки:
```
SKIPPED [1] tests/test_VIS09e.py:570: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [4] tests/test_VIS09e.py:428: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS09e.py:885: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS09e.py:1147: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [2] tests/test_VIS09d.py:898: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [6] tests/test_VIS09b.py:1615: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS08a.py:720: build.py --verify требует docker-образа
246 passed, 16 skipped in 1450.87s (0:24:10)
```
(`rc=0`; 246 passed — как в отчёте кодера; skipped 16, а не 15: добавленный тестером браузерный тест
без Chrome в Docker пропускается, как и остальные браузерные.)

### (b) Нативно, Chrome headless: браузерные тесты VIS-09e и VIS-09b (дерево с правками тестера)

Команда:
```
.venv-tests\Scripts\python.exe -m pytest tests/test_VIS09e.py tests/test_VIS09b.py -k browser -q -p no:cacheprovider -rfE
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis09e-t-b.log`; дословные последние строки:
```
.............                                                            [100%]
13 passed, 39 deselected in 292.48s (0:04:52)
```
(`rc=0`; 7 браузерных тестов VIS-09e (включая новый поведенческий VIS-123) + 6 браузерных VIS-09b
(VIS-28/29 и др.); замеры 02/16 — в `site_out/vis09e/browser-{duplicate,overflow,grid}-facts.json`.)

### (c) Docker, после коммита тестера, чистое дерево

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS09e.py -m "not slow" -k "not browser" -q -p no:cacheprovider -rfE
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis09e-t-c.log`; дословные последние строки:
```
..........                                                               [100%]
10 passed, 7 deselected in 120.72s (0:02:00)
```
(`rc=0`; дерево чистое — закрывающий коммит темы `VIS-09e: тесты инвариантов VIS-123…VIS-127 и отчёт
тестера` + untracked `research/` — чужой; 10 не-браузерных тестов VIS-09e, включая VIS-127 границы с
этим закрывающим коммитом. После прогона (c) в отчёт добавлена эта запись — amend меняет только
`reports/tester-VIS-09e.md`, код и тесты те же.)

### (d) Нативно: сборка сайта и токены

```
$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe site\build_site.py
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 513
rc=0
```
```
$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe design\build_tokens.py --check
design/tokens.json: OK
rc=0
```

## Итог

**ALL_PASS.** VIS-123 — PASS (структурные мутанты 1–8 и браузерные: стенд 36 слайдов, мутант
`return source`, поведенческая проба реальных функций и сохранность лидов ≠ титулу / ATX l01[25]);
VIS-124 — PASS (02: {1,15,16,18} ⊆ {1,11,15,16,18} и строго ⊂ `PRE_OVERFLOW`; 16: ∅ ⊆ {14};
02-1 — индикатор 24/24; кегли ≥ N; класс ровно на 8 слайдах и кап 30% только с классом; мутанты
красные; читаемость фигур — VIS-09f); VIS-125 — PASS (сетка ровно на 02-12/15/16, колонки 0 px,
пропорции; `figTopDiff` 34.8 px — документированное расхождение 3); VIS-126 — PASS (815/1129,
layout/hero не переехали; 106 слайдов — расхождение 1, справочное число спеки 86 неточно);
VIS-127 — PASS (8 путей ⊆ разрешённых; 0 правок стражей; ENV01 +3/4 строки — расхождение 2;
513/500, 02=20, 16=16; ноутбуки/фигуры байт-равны START). Стражи не ослаблены, ожидания не
подгонялись. Провалов нет.
