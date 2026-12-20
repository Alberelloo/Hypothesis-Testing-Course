# Отчёт кодера VIS-09e (пилот 02/16, часть 1 — код)

**Статус:** реализовано по `specs/VIS-09e.md` (Т.1–Т.6), ветка `autonomous-merged`, START — коммит спеки `d33c2b8`
(добавляет `specs/VIS-09e.md`). Ре-бейзлайн стражей не понадобился (0 правок `test_VIS09b.py`/`test_VIS09c.py`/
`test_VIS09d.py`/`test_VIS13.py`).

## Что сделано (файлы и строки)

| Файл | Что | Строки |
|---|---|---|
| `env/js/deck.js` | Т.1: `normSlideText(text)` — `String(t).replace(/\s+/g,' ').trim().replace(/[.:;!?]+$/,'').trim()`, регистр сохраняется | 157–160 |
| `env/js/deck.js` | Т.1: `stripRepeatedTitle(source, title)` — пропуск ведущих пустых строк; ATX H1–H6 `^ {0,3}#{1,6}\s+(.+?)\s*#*\s*$` при равенстве после нормализации удаляется; иначе bold-лид `^(\*\*|__)([\s\S]+?)\1` при равенстве снимается вместе со следующими пробелами; иначе `source` без изменений | 163–180 |
| `env/js/deck.js` | Т.1: вызов в `renderSlide()` в ветке markdown после `stripLeadingHeading` для всех markdown-ячеек (`source = stripRepeatedTitle(source, slide.title);`) | 288–289 |
| `env/js/deck.js` | Т.3: `groupSlideFigures(box)` — ровно 2 прямых `FIGURE` → `.deck-figure-grid` с двумя `.deck-figure-col` (кол. 1 — до первой фигуры включительно, кол. 2 — до второй включительно, хвост после сетки, сетка первым ребёнком) | 183–200 |
| `env/js/deck.js` | Т.3: вызов после `renderOutputs(...)` в ветке code-ячейки | 306 |
| `env/js/deck.js` | Т.2: `body.classList.toggle('deck-body-with-text', body.children.length > 1)` после цикла по ячейкам, до `canvas.appendChild(body)` и `autoShrink()` | 311 |
| `env/css/app.css` | Т.2: `[data-layout="text"] .deck-body.deck-body-with-text figure.figure-svg/.figure/.figure-media img { height: min(30cqh, calc(100cqw / var(--figure-aspect, 1.6))); }` | 268–273 |
| `env/css/app.css` | Т.3: `.deck-canvas[data-layout="text"] .deck-figure-grid { display:grid; grid-template-columns: repeat(var(--slide-layout-columns-max), minmax(0,1fr)); gap: calc(var(--slide-canvas-pad)/2); align-items:start; width:100%; }`, `.deck-figure-col { min-width:0 }`, высота картинки в сетке `min(30cqh, calc((100cqw − pad)/columns_max/aspect))` | 274–289 |
| `env/build.py` | Т.4: `_MD_LINK = re.compile(r'\[([^\]]*)\]\((?:[^()]|\([^()]*\))*\)')`, `_MD_URL = re.compile(r'https?://[^\s)\]<>]+|www\.[^\s)\]<>]+', re.I)` | 586–587 |
| `env/build.py` | Т.4: `_text_chars` — после `_MD_IMAGE`: `_MD_LINK.sub(r'\1', text)` → `_MD_URL.sub(' ', text)`, далее прежний порядок; docstring «ссылки — только видимая метка, URL не считается» | 622–635 (628, 632–633) |
| `tests/test_VIS09e.py` | VIS-123…127 + детекторы (16 тестов, браузерные — через `test_ENV26`, без браузера skip) | новый |
| `tests/test_ENV01.py` | `ALLOWED_RX`: блок VIS-09e — 4 строки (`specs/VIS-09e.md` уже в коммите спеки), кодер добавил 3 строки: `test_VIS09e.py`, `reports/...-VIS-09e.md`, `reports/cycles/VIS-09e-.*.json` | 1076–1079 |
| `env/README.md` | Т.6: пули «Повтор заголовка (VIS-09e)», «Фигуры в `text` (VIS-09e)», уточнение `text_chars` без URL | 74–90 |
| `tests/README.md` | Т.6: строка про `tests/test_VIS09e.py` (VIS-123…127) после блока VIS-09d | 475 |
| `reports/coder-VIS-09e.md` | этот отчёт | — |

`title`, build-заголовки (`_deck_slide_title`), `env/js/render.js`, `firstTitleCell`, чтение, source, `layout`/`figures`,
`figure`/`hero`-правила (`280`/`1.2`/`1728`), `autoShrink`/`contentOverflow`, `env/manifest.json`, `design/tokens.json`,
ноутбуки, `figures/**`, `TOOL_FILES`, ADR, бэклог/PROGRESS — **не изменялись**.

## Т.1 — дубль заголовка/bold-лида (решение и проверка)

- Правило: `stripRepeatedTitle` снимает только ведущий ATX H1–H6 или bold-лид `**…**`/`__…__`, если после пропуска
  пустых строк и `normSlideText` (пробелы схлопнуты, хвост `.:;!?` снят, регистр сохранён) текст равен `slide.title`.
  Вызывается для всех markdown-ячеек слайда после существующего `stripLeadingHeading` (для titleCell).
- 02-19 (`c110`, source `\n### Итоги\n…`, title «Итоги»): ATX-строка удалена, титул остаётся «Итоги», в теле — список/ссылки.
- 16-14 (`b10d-estimate-res-md`, source `**Что получилось.** Средний эффект…`, title «Что получилось»): bold-фрагмент
  снят, первый абзац начинается с «Средний эффект…»; `render.js::applyBoxes` при не срезанном лиде делал из него
  `<aside class="box"><p class="box-label">Что получилось</p>` — поэтому браузерный детектор проверяет и `.box-label`.
- 02-8/9/11/12/14/15/16/18 (ATX в 1-й строке): снимает прежний `stripLeadingHeading`, второй раз не срабатывает.
  Остальные 02/16 — без изменений; `EXPECTED_TITLES` (VIS-102) не изменились; source/чтение не менялись.
- Мутанты в тесте: без вызова; без пропуска пустых строк; без bold-ветки; сравнение без нормализации; без титула;
  перестановка после `stripLeadingHeading` — красные. Браузерный мутант (копия бандла с `stripRepeatedTitle`,
  возвращающей `source`) — красный на 02-19 (`h3 «Итоги»`) и 16-14 (метка бокса «Что получилось»).

## Т.2 — фигура в `text` при тексте (30cqh)

- Класс `.deck-body-with-text` ставится при `body.children.length > 1` (только непустые `.deck-cell`, пустые после strip
  не добавляются), после сборки тела, до `autoShrink()`.
- CSS: только `[data-layout="text"]` + `.deck-body-with-text`, три вида `figure` (`.figure-svg`, `.figure`,
  `.figure-media`): `height: min(30cqh, calc(100cqw / var(--figure-aspect, 1.6)))`. Hero (65cqh), columns и базовая
  `height: min(100cqh, …)` не тронуты; `overflow: hidden/clip`, `max-height`, новые `font-size` не вводились;
  `autoShrink`/`contentOverflow` байт-равны START; фигуры JS не масштабирует (VIS-101).
- 30cqh — из замера Ф.12 спеки (40/50cqh не сокращают, 35cqh → {1,11,12,15,16,18}, 30cqh → {1,15,16,18}).
- Мутанты: класс не ставится; 30cqh→35cqh; `overflow: hidden`; `max-height`; фигура в `autoShrink`; `SHRINK_STEP` — красные.
  Браузерный мутант 30cqh→100cqh — 02-9/14/8/11 снова переполняются (граница прогноза нарушена).

## Т.3 — сетка 2 фигур

- `groupSlideFigures(box)` после `renderOutputs`: при ровно 2 прямых `figure` в `.deck-cell` оборачивает детей в
  `.deck-figure-grid` с двумя `.deck-figure-col`; колонка 1 — дети от начала до первой фигуры включительно, колонка 2 —
  после первой до второй включительно, хвост остаётся в `.deck-cell` после сетки; сетка вставляется первым ребёнком.
  Иначе (0/1/3+) — ничего не делает; `layout`/`figures` в данных и чтении не меняются; JS читает только `slide.layout`
  (литералов `title/hero/columns/text` нет — VIS-29 зелёный).
- CSS сетки — только `[data-layout="text"]`: `display: grid`, `grid-template-columns: repeat(var(--slide-layout-columns-max),
  minmax(0, 1fr))`, gap `calc(var(--slide-canvas-pad) / 2)`, `align-items: start`, `width: 100%`, `.deck-figure-col
  { min-width: 0 }`, высота картинки от ширины колонки `min(30cqh, calc((100cqw − pad)/columns_max/aspect))`.
- Данные: 02-12/15/16 — `layout=text`, `figures=1`, hero нет (VIS-82/30 зелёные); `layout`/`figures` не менялись.
- Мутанты: без вызова `groupSlideFigures`; ранний выход (нет обёртки); литерал layout в JS; сетка без
  `[data-layout="text"]`; высота картинки от полной ширины — красные. Браузерные мутанты: без вызова (нет сетки) и без
  `display: grid` в правиле `.deck-figure-grid` (колонки/фигуры столбиком) — 02-12 красный.

## Т.4 — `text_chars` без URL

| Слайд | Было | Стало | layout |
|---|---|---|---|
| 02-19 | 1952 | **815** | `text` |
| 16-14 | 1129 | **1129** (URL нет) | `text` |

- Синтетика VIS-126: `_text_chars('[П1](https://example.com/…×200)') == 2`; bare `https://…` = 0; `www.…` = 0;
  `WWW.…` = 0 (регистр); `![x](https://…)` = 0; `$x + y$` = 0; текст вокруг ссылки сохраняется; ссылка со скобками
  в URL `[вики](…/A_(b))` → «вики».
- Построчно по данным (сверка скриптом по `site_build/env/data/*.json` после сборки): `text_chars` изменился у
  **106 слайдов** из 500 (не 86 из Ф.9 спеки — см. «Расхождения»); из них пилотный только 02-19 (`l02` — 1, `l16` — 0).
  `layout` не изменился ни у одного слайда; hero — ровно `l08[18]`; `vis09c._vis82_problems == []`.
  Два перехода порога hero `280` (старое > 280 ≥ новое): `l01[29]` 588→208 и `l14[14]` 498→251 — оба `title`-слайды
  без фигур (`figures=0`), раскладка от `text_chars` у них не зависит, `layout` остался `title`.
  Пересчёт `build._text_chars` по source совпадает с `slide['text_chars']` у всех 500 слайдов 24 занятий.
- По занятиям (изменённые слайды): l01 2, l02 1, l03 11, l04 4, l05 14, l06 7, l07 8, l08 3, l09 4, l10 1, l11 3,
  l12 9, l13 6, l14 2, l15 1, l16 0, l17 10, p1 3, p2 4, p3 3, p4 3, p5 3, p6 1, p7 3; итого 106.
  `l11[5]` (самый длинный текстовый слайд с формулой для VIS-28/101) остался 11227 — выбор тестов не изменился.
- VIS-78/82 пересчитывают через `build._text_chars`/`slide['text_chars']` — зелёные без правок; `source`, показ,
  `title`, «второй текст» не менялись.

## Т.5 — тесты, стражи, белый список

- `tests/test_VIS09e.py` — 16 тестов: VIS-123 (структура+детекторы; браузер 36 слайдов; браузерный мутант),
  VIS-124 (структура+детекторы; браузер 36 слайдов; браузерный мутант), VIS-125 (структура+данные+детекторы; браузер
  02-12/15/16; браузерные мутанты), VIS-126 (структура+синтетика+данные; детекторы мутантов `_MD_LINK`/`_MD_URL`/
  переезда hero), VIS-127 (границы; детектор списков; синтетическая история; стражи и их мутанты).
- `tests/test_ENV01.py`: добавлено **3 строки** `ALLOWED_RX` (блок VIS-09e — 4 строки: `specs/VIS-09e.md` уже добавлен
  коммитом спеки `d33c2b8`). Иных правок файла нет (детектор VIS-127 проверяет +3/−0 и ровно 4 строки блока).
- `tests/test_VIS09b.py`, `tests/test_VIS09c.py`, `tests/test_VIS09d.py`, `tests/test_VIS13.py` — **0 правок**
  (проверено VIS-127: верхнеуровневые узлы байт-равны START; `PRE_OVERFLOW` не расширен; `VIS-78/82` зелёные).

## Браузерный замер 02/16 (Chrome, 1280×900, k=0.666667)

До (VIS-09d/разбор, `site_out/analysis/pilot_rows.json`): 02 — **9/20** `{1,8,9,11,12,14,15,16,18}`; 16 — **1/16** `{14}`.
После VIS-09e (факт, `site_out/vis09e/browser-overflow-facts.json`):

| Лекция | Переполненные после | Кегли переполненных (body/title) | Примечание |
|---|---|---|---|
| 02 | **{1, 15, 16, 18}** (4/20) | 02-1 24/24; 02-15 24/48; 02-16 24/48; 02-18 24/24 | 02-8/9/11/12/14 влезают: body/title 24/52, 28/56, 24/48, 24/52, 28/56; 02-1 остаётся переполненным |
| 16 | **∅** (0/16) | — | 16-14 влез (body 24/title 48): Т.1 снял строку bold-лида «Что получилось.» |

- 02 ⊆ прогноза `{1,11,15,16,18}` (факт совпал с Ф.12), 16 ⊆ `{14}`; оба ⊆/⊂ `PRE_OVERFLOW` VIS-09d (02 — строго).
- Видимый текст на всех слайдах ≥ N×k; `overflow` не `hidden`; 02-1 — индикатор переполнения.
- Сетка 02-12/15/16 (`site_out/vis09e/browser-grid-facts.json`): `.deck-figure-grid` есть, 2 `.deck-figure-col`, 2 `figure`,
  обе видимые картинки ненулевые; колонки в одну строку (верхние края совпадают), не налагаются. **Верхние края
  КАРТИНОК** различаются на 23.2 px экрана ≈ 34.8 px холста = одна строка `pre.stream` (у сценария 2 текст начинается
  с `\n`), — см. «Расхождения». 02-12 без переполнения; 02-15/16 — документированный остаток (stream).

## Тесты и прогоны

- Нативно (Chrome, `.venv-tests`), до коммита: `tests/test_VIS09e.py -k "browser"` — 4 passed (после правки детекторов —
  6 passed, `-k browser`), структурные/контентные — 9 passed, 1 skipped (граница — до коммита).
- Docker `course-tests` (полный быстрый набор Т.5 п.4) — см. «Логи прогонов» ниже.
- `python site/build_site.py` — rc 0, `env: lessons 24, slides 513`.
- `design/build_tokens.py --check` — rc 0.
- Утечки `python -m http.server 8010` перед прогонами — не обнаружены (живы только два сервера на 8765, их не трогал).

## Не ослаблено

- `VIS-28/29/30/35/36/37` (`test_VIS09b.py`), `VIS-100…104` (`test_VIS09d.py`), `VIS-78/79/80/81/82/83/31/32/33/34/77`
  (`test_VIS09c.py`), `test_VIS13.py` — без изменений (байт-равны START; VIS-127 проверяет и мутанты).
- `PRE_OVERFLOW` VIS-09d не расширен; VIS-82 hero = l08[18] сохранён; l11[5] (11227) — тот же выбор VIS-28/101.
- Запреты: без `overflow: hidden/clip`, без `max-height`, без новых `font-size`, без литералов кегля/layout в `deck.js`,
  `autoShrink`/`contentOverflow`/`SHRINK_STEP`/`SHRINK_VARS` не изменены, фигуры JS не масштабируются.
- Ноутбуки, `figures/**`, `design/**`, `course_viz/**`, `TOOL_FILES`, `runner.py`, ADR, бэклог/PROGRESS — не тронуты
  (VIS-127: рабочее дерево ноутбуки/figures не меняло; 02/16 ноутбуки байт-равны START).

## Расхождения со спекой (честно)

1. **Число слайдов с изменённым `text_chars`: 106, а не 86 (Ф.9/критерий 5).** Сверено скриптом по свежей сборке:
   старая формула vs новая на source всех 500 слайдов 24 занятий → 106 изменений (список по занятиям — выше),
   из них в пилоте только 02-19. `layout` не меняется (hero ровно `l08[18]`; 2 перехода порога — `title`-слайды без
   фигур), все остальные требования Т.4 выполнены. Тест не фиксирует число 86 (не подгонялся); проверяются 815/1129,
   неизменность `layout`/hero и пересчёт по корпусу. Число 86 в спеке, по-видимому, из иного/устаревшего прогона
   разведки — прошу тестера/ревьюера учесть.
2. **`tests/test_ENV01.py` — «ровно +4 строки» vs фактические +3.** Строка `^specs/VIS-09e\.md$` уже добавлена
   коммитом спеки `d33c2b8` (до START работ кодера). Добавлены 3 строки (тест/отчёты/циклы), блок VIS-09e = 4 строки,
   как в коде Т.5; прецедент VIS-09d — «+3 строки, всего 4 строки блока». Тест VIS-127 проверяет блок из 4 строк
   (каждая ровно 1 раз) и дифф +3/−0; дубль строки спеки не добавлялся.
3. **VIS-125 «верхние края [картинок] в пределах ±2 px» недостижимо при заданной спекой группировке.** Колонка 2
   включает `pre.stream` сценария 2 перед фигурой 2; его текст начинается с `\n`, поэтому `pre` выше на одну строку
   (4 строки vs 5; 162 px vs 196 px экрана), и верх картинки 2 ниже верха картинки 1 на 23.2 px экрана = 34.8 px
   холста. Колонки сетки выровнены по верхнему краю (±0 px), фигуры рядом, без наложения; группировку и CSS спеке
   менять нельзя. Тест проверяет выравнивание КОЛОНОК ±2 px, соседство и отсутствие наложения, фиксирует `figTopDiff`
   в `site_out/vis09e/browser-grid-facts.json`; критерий ±2 px для картинок не ослаблен молча, а отражён здесь.
4. **16-14 после Т.1 влезает** (`over(16) = ∅`): прогноз спеки `{14}` — верхняя граница; факт ⊆ `{14}` и строго ⊂
   `PRE_OVERFLOW['l16'] = {13,14}`. 02 — факт совпал с прогнозом Ф.12 `{1,15,16,18}`.
5. **Браузерный детектор дубля.** В реальном рендере (`render.js::applyBoxes`) ведущий bold-лид превращается в
   `<aside class="box"><p class="box-label">…</p>`; детектор VIS-123 проверяет кроме ведущего `strong` и `h1–h6`
   также `.box-label`, равный титулу (иначе мутант 16-14 не ловился).

## Логи прогонов

### Нативно (Chrome), обязательный прогон

```
CMD: .venv-tests\Scripts\python.exe -m pytest tests/test_VIS09e.py tests/test_VIS09b.py -k browser -q -p no:cacheprovider -rfE
............                                                             [100%]
12 passed, 39 deselected in 291.70s (0:04:51)
```

(в том числе 6 браузерных тестов VIS-09e: VIS-123 стенд+мутант, VIS-124 стенд+мутант, VIS-125 стенд+2 мутанта;
без браузера они skip — как в Docker ниже.)

### Docker (быстрый набор Т.5 п.4)

```
CMD: docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS09e.py tests/test_VIS09d.py tests/test_VIS09b.py tests/test_VIS09c.py tests/test_VIS09a.py tests/test_VIS08a.py tests/test_VIS13.py tests/test_AI_core_untouched.py tests/test_ENV01.py tests/test_ENV68.py -q -m "not slow" -p no:cacheprovider -rfEs
SKIPPED [1] tests/test_VIS09e.py:523: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [3] tests/test_VIS09e.py:395: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS09e.py:751: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS09e.py:975: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [2] tests/test_VIS09d.py:898: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [6] tests/test_VIS09b.py:1615: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS08a.py:720: build.py --verify требует docker-образа
246 passed, 15 skipped in 1442.85s (0:24:02)
```

Прогон сделан на коммите `f8e7fc8` (после него правки только в этом отчёте — amend без изменения кода/тестов;
граница VIS-127 после amend перепроверена отдельным прогоном `tests/test_VIS09e.py -k "not browser"` в Docker).

### Нативно: сборка и токены

```
python site/build_site.py  → rc 0, `env: lessons 24, slides 513`
python design/build_tokens.py --check  → rc 0, `design/tokens.json: OK`
```
