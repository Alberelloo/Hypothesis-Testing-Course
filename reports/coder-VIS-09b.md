# Кодер VIS-09b: режим «Слайды» в «Лектории» — отчёт

**Задача:** VIS-09b (режим «Слайды»: колода, холст 16:9, типографика, раскладка на сборке, вид и переключение
с чтением). **Спека:** `specs/VIS-09b.md` (Т.1–Т.8), `specs/VIS-09.md` (VIS-27…30, VIS-35…37), ADR 0047 D6/D2/D3/D4/D8
(ADR в 09b не правится — Т.7).
**Ветка:** `autonomous-merged`. **START** (база границ диффа VIS-70): коммит, добавивший спеку, — `5d3b817`
(`VIS-09b: спека режима «Слайды» …`); первое изменение по задаче идёт после него. Закрывающий коммит — один
коммит `VIS-09b: режим «Слайды» …` (этот отчёт входит в него).

## Что реализовано (Т.1–Т.8)

- **Т.1/Т.2 — колода.** `env/build.py::build_lesson_data` добавляет аддитивный ключ `deck` в `data/<slug>.json`:
  `{'split': 'auto'|'marked', 'draft': bool, 'slides': [...]}`; `draft = (split == 'auto')`; для всех 24 занятий.
  `auto` — 1:1 проекция слайдов чтения (`data['slides']`: те же `cells`/`title`, `fragments = 0`), `marked` —
  только помеченные ячейки (`slide`/`subslide`/`fragment`; непомеченные, `skip`, `notes` в колоду не входят).
  Слайд колоды: `n`, `layout`, `cells` (подмножество индексов `data.cells`), `title` (ATX-заголовок первой
  markdown-ячейки, иначе `"Слайд {n+1}"` — `_slide_title`), `figures` (число фигурных ячеек), `text_chars`
  (видимая длина markdown), `fragments`. `_build_lesson` пишет `deck_slides = len(deck['slides'])` в
  `env/manifest.json::lessons[*]` (не в `figures/<slug>/manifest.json`). `schema_version` остаётся 2; `slides`
  и строка сборки не меняются. Фигурный манифест/interact читаются до данных — колоде нужен полный признак
  фигурной ячейки (outputs `image/png`, `image/svg(+xml)`, plotly или запись в манифесте).
- **Т.3 — токены/генератор/CSS.** `design/tokens.json` — секция `slide` (`canvas.{w,h,pad,min_width}`, `font.{title,
  lead,body,caption,min}`, `hero.{max_text_chars,min_aspect}`, `layout.{columns_max,measure_chars}`).
  `design/build_tokens.py`: `SCHEMA_KEYS += "slide"`; `render_slide_region` пишет `--slide-*` (13 имён) в
  отдельный блок `app.css` между маркерами `@tokens:slide:begin/end` **до** `:root,` (байт-равенство от `:root,`
  и далее — VIS-3 сохранено). Слайдовый блок `@slide:begin/end` (тоже до `:root,`): слой, холст 1920×1080 из
  `--slide-*`, слоты/сетка, темы через `var(--bg/--text/--border/--muted)`, семейство `var(--font)`, фигуры по
  `--figure-aspect` без `max-height`; `@media print`/`@page` нет. `deck.js` читает размеры из CSS-переменных,
  считает `k = Math.min(vw / width, vh / height)`, ставит `transform: scale(k)`, `transformOrigin: '0 0'`,
  центрирует; при окне уже `--slide-canvas-min-width` — сообщение «Нужен экран шире».
- **Т.4 — раскладка на сборке.** `env/build.py::_build_deck`/`_deck_layout`: `title` (0 фигурных ячеек и ровно
  одна markdown-ячейка с ATX-заголовком), `hero` (ровно 1 фигурная ячейка, `text_chars ≤ hero.max_text_chars`,
  aspect > `hero.min_aspect`), `columns` (≥ 2 фигурных ячеек; при `> columns_max` — `layout_error: "columns_max"`
  и видимая пометка `.deck-error` в виде «Слайды»), `text` (иначе). `text_chars` — детерминированное приближение:
  source минус разметка `#*_`|`, формулы `$$…$$`/`$…$`, картинки/base64, пробелы схлопнуты. Aspect — из
  фигурного манифеста/кадров interact, иначе из outputs (PNG IHDR, SVG width/height/viewBox, plotly
  layout.width/height). `deck.js` только читает `slide.layout` и выставляет `data-layout`; логики выбора нет.
  Переполнение холста не обрезается (`overflow` не hidden) и не масштабируется ниже N — измеряется
  (`offsetTop/offsetHeight` + `scrollHeight`) и показывается `.deck-overflow` «Переполнение…».
- **Т.5 — вид и переключение.** `env/js/deck.js` — отдельный ES-модуль (импортирует только `./render.js` и
  `./theme.js`, не импортируется из `read.js`); `env/read.html` — кнопка `#btn-slides` «Слайды ↔ Чтение» и
  `<script type="module" src="js/deck.js">`. Слайд-слой — собственный контейнер `.deck-layer` поверх страницы,
  DOM чтения не разрушается (`body.slides-view` скрывает `#app`/оглавление CSS); scrollY чтения запоминается и
  восстанавливается; текущий слайд — состояние модуля, сохраняется при смене темы (подписка `theme.js`) и
  возврате в чтение. `P` (и `KeyP`) переключает вид, не перехватывается в
  `textarea, input, select, button, a, summary, [contenteditable], [role="slider"]`; стрелки/PageUp/PageDown/Home/End
  листают слайды. URL: `read.html?view=slides&slide=<n>#<slug>`, `history.pushState/replaceState`, `popstate`.
  Переходы: со слайда — кнопка `#deck-to-read` «К ячейке в чтении» → ячейка интерактива
  (`data.cells[i].interactive`) иначе первая ячейка слайда → `#cell-<i>`; из чтения при входе в «Слайды» —
  scroll-spy по `#app .cell[data-cell]` (быстрый путь по `data-slide`, затем `deck.slides[*].cells`), иначе
  ближайший слайд по порядку. Слайд статичен: фильтр widget-view выводов, без precomputed-слайдеров, ядра,
  ▶ и `runControls`; код ячеек не выводится (только статические выводы и markdown). «Вести» не появляются
  (`index.js` не трогался).
- **Т.6 — сборка.** `build_bundle` уже копирует `env/js/` целиком (`copytree`) — `deck.js` попадает в бандл без
  правки; `site/build_site.py` не тронут; `ENTRY_JS`/`ENTRIES` не пополнены.
- **Т.7 — ADR.** `docs/decisions/**`, `tests/test_VIS01.py`, `tests/test_VIS09a.py` не тронуты; D3.1/D8 — отдельной
  задачей (передано форману в отчёте).
- **Т.8 — тесты/учёт.** `tests/test_VIS09b.py` — VIS-27, VIS-28, VIS-29, VIS-30, VIS-35, VIS-36, VIS-37, VIS-70,
  VIS-71, VIS-72 + детекторы мутантов; VIS-31…34 помечены как 09c; браузерные — headless по CDP
  (`test_ENV26`), без Chrome skip с причиной. `tests/test_ENV01.py` — 4 строки `ALLOWED_RX`; `tests/README.md`
  — строка `test_VIS09b.py`; `env/README.md` — раздел «Режим презентации „Слайды“ (VIS-09b)».

## Файлы (дифф START..закрывающий)

| Файл | Что |
|---|---|
| `design/tokens.json` | +секция `slide` (13 значений) |
| `design/build_tokens.py` | `SCHEMA_KEYS += "slide"`, `render_slide_region`, вставка блока до `:root,` |
| `env/css/app.css` | +блок `--slide-*` (генерируемый) и слайдовый CSS-блок до `:root,` (стили вида, холст, слоты, темы) |
| `env/build.py` | `_build_deck`/`_deck_layout`/`_text_chars`/фигурные ячейки/aspect, `deck` в данных, `deck_slides` в манифесте; загрузка figures/interact до данных |
| `env/js/deck.js` | **новый**: слой «Слайды», масштаб, рендер из ячеек, переключение, URL/история, переходы |
| `env/read.html` | +кнопка `#btn-slides`, +`<script type="module" src="js/deck.js">` |
| `env/README.md` | +раздел «Режим презентации „Слайды“» и описание `deck` в раскладке бандла |
| `tests/test_VIS09b.py` | **новый**: VIS-27…30, 35…37, 70…72 + детекторы |
| `tests/test_ENV01.py` | +3 строки `ALLOWED_RX` (строка спеки уже была) |
| `tests/README.md` | +строка про `test_VIS09b.py` |
| `reports/coder-VIS-09b.md` | этот отчёт |

## Что в `deck` (пример слайда)

`data/l08.json` (auto, `draft: true`) — слайд-герой:

```json
{"n": 18, "layout": "hero", "cells": [66, 67, 68], "title": "…", "figures": 1,
 "text_chars": 147, "fragments": 0}
```

Слайд с 3 фигурами (`l01`, слайд 20) — `layout: "columns"`, `"figures": 3`, `"layout_error": "columns_max"`
(видимая пометка в виде «Слайды»); в колоде авторазбивки 21 такой слайд. Всего на HEAD: 513 слайдов колоды
(== 513 слайдов чтения), из них: `title` 143, `columns` 46, `text` 202, `hero` 1; `env/manifest.json` —
`deck_slides` у 24 занятий, сумма 513. `data/l16.json` ≈ 3,75 МБ (данные чтения + `deck`).

## Контур проверки

Docker-прогон и нативные проверки — см. «Логи прогонов» ниже (заполнено после прогона).

## Расхождения со спекой / решения

1. **Порядок `<script>` в `read.html`.** Спека Т.5 п.1 требует `js/deck.js` **после** `js/read.js`, но сторож
   ENV-26 (`tests/test_ENV26.py:223`) требует, чтобы последним `<script src>` чтения оставался `js/read.js`
   (править страж нельзя, критерий 11 — зелёный без правок). `deck.js` подключён **до** `read.js`; модуль
   независим от порядка (свои fetch/подписка), функциональное требование выполнено.
2. **Число слайдов чтения: 510 в спеке vs 513 фактически.** В спеке 09a/T.8/VIS-71 указано 510 и строка
   `env: lessons 24, slides 510`; на HEAD сборка печатает `env: lessons 24, slides 513` (корпус вырос после
   базы разведки 09a; чтение в 09b не менялось). Тест VIS-71 фиксирует фактическое 513 и строку
   `env: lessons 24, slides 513` (как и бриф).
3. **`columns_max` без `BuildError`.** «Ошибка разметки (видимая, не глушится)» для `> columns_max` не может
   быть исключением сборки: в авторазбивке 21 слайд с ≥ 3 фигурными ячейками (иначе 24 занятия не собрать).
   Решение: `layout` остаётся `columns`, добавляется аддитивное `layout_error: "columns_max"`, вид «Слайды»
   показывает видимую пометку `.deck-error` «Ошибка разметки: фигур N — колонок не больше 2». В marked-колоде
   09c это будет видно на пилоте.
4. **`hero` и неизвестный aspect.** `hero` требует `aspect > hero.min_aspect`; если пропорция не определяется
   (нет записи манифеста и нет размеров в выводах, например plotly без `layout.width`) — слайд не герой.
   Для plotly пропорция берётся из `layout.width/layout.height`.
5. **Переход «слайд → чтение».** Явная кнопка `#deck-to-read` «К ячейке в чтении»; переключатель (кнопка/P)
   возвращает чтение на сохранённой позиции (scrollY), как требует Т.5 п.6. «Чтение → слайд» — scroll-spy по
   ячейке в кадре (Т.5 п.8, VIS-36); при возврате из чтения без прокрутки тот же слайд восстанавливается через
   тот же scroll-spy.
6. **Repo-режим без `design/`.** `tests/test_ENV34e_b.py` копирует только `site/`, `env/`, `practice-kit/` — без
   `design/tokens.json`; `env/build.py::_slide_limits` читает токены, а при отсутствии файла берёт те же
   значения по умолчанию (иначе данные repo-сборки разошлись бы с source-сборкой). В source-режиме значения —
   из `design/tokens.json`.
7. **`layout_error` — аддитивное поле** сверх перечисленных в Т.2 полей слайда колоды; обязательные поля
   (`n`, `layout`, `cells`, `title`, `figures`, `text_chars`, `fragments`) на месте.
8. **`text_chars`** — документированное приближение (не точный замер вёрстки); `layout` детерминирован и
   проверяется на синтетике без браузера.
9. **Пометка draft** — нестираемая плашка «черновая разбивка — не для показа» в слое слайдов при `draft: true`
   (в 09b — все 24 занятия, `metadata.slideshow` = 0/24).
10. **Браузерная часть** VIS-28/29/35/36 в `course-tests` (без Chrome) — skip с причиной; структурные тесты
    быстрые. Ручная проверка в Chrome — на хосте (по возможности формана).

## Логи прогонов

(заполняется после Docker-прогона и нативных проверок)
