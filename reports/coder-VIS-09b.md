# Кодер VIS-09b: режим «Слайды» в «Лектории» — отчёт

**Задача:** VIS-09b (режим «Слайды»: колода, холст 16:9, типографика, раскладка на сборке, вид и переключение
с чтением). **Спека:** `specs/VIS-09b.md` (Т.1–Т.8), `specs/VIS-09.md` (VIS-27…30, VIS-35…37), ADR 0047 D6/D2/D3/D4/D8
(ADR в 09b не правится — Т.7).
**Ветка:** `autonomous-merged`. **START** (база границ диффа VIS-70): коммит, предшествующий первому изменению
по задаче, — родитель закрывающего (реализационного) коммита. В истории между спеку-коммитом `5d3b817` (он менял
ещё и бэклог/PROGRESS — учёт формана) и реализацией прошёл чужой коммит `54b4ff4` (`VIS-09a: тесты инвариантов
VIS-25, VIS-26 и отчёт тестера`), поэтому START = `54b4ff4` (родитель закрывающего коммита):
`git diff 54b4ff4..<закрывающий>` содержит только файлы 09b. Реализация — коммит `3bb9ad1` `VIS-09b: режим
«Слайды» …`; после него в общую ветку другим агентом лёг чужой коммит `5f31ce7` (`VIS-09a: отчёт тестера …`,
`reports/tester-VIS-09a.md`), поэтому правки после прогона (комментарий `read.html`, удаление правила CSS под
ENV-27, тесты, этот отчёт) вынесены отдельным коммитом `4be0beb` с темой `VIS-09b:` (history не переписывалась,
`git commit --amend` на чужой родитель не делался). Оба коммита 09b меняют только разрешённые пути; при
закрытии форманом их можно объединить squash-ом.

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
(== 513 слайдов чтения), из них: `title` 203, `columns` 48, `text` 261, `hero` 1; `env/manifest.json` —
`deck_slides` у 24 занятий, сумма 513. `data/l16.json` ≈ 3,75 МБ (данные чтения + `deck`).

## Контур проверки

Docker-прогон и нативные проверки — см. «Логи прогонов» ниже.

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
11. **Противоречие VIS-3 (test_VIS01.py) со спекой 09b (не исправлено — запрещённый путь).**
    `tests/test_VIS01.py::test_inv_3_vis3_tokens_equal_fixture` (строка ~601) пинит точный список верхнеуровневых
    ключей `design/tokens.json`: `['version','themes','color-scheme','system','figure','palette','roles']`.
    Спека 09b Т.3 требует **новую секцию `slide`** в `design/tokens.json`, а `design/build_tokens.py` —
    `SCHEMA_KEYS += "slide"`; с `slide` в списке ключей этот сторож краснеет (проверено Docker-прогоном:
    `test_inv_3_vis3_tokens_equal_fixture` — единственное падение по VIS-01). Тест `test_VIS01.py` в 09b трогать
    запрещено (границы), поэтому конфликт не замазан: нужно решение архитектора/формана — ре-бейзлайн VIS-3
    (добавить `'slide'` в ожидаемый список ключей; одна строка) отдельной задачей/правкой спеки. Без этого
    критерий 11 «test_VIS01.py зелёный без правок» недостижим: спека 09b и замороженный VIS-3 взаимоисключающи.
12. **ENV-27: слайдовый CSS не добавляет второй пары `width: 100%; height: auto`.** Первая версия блока имела
    `.deck-canvas figure:not([data-aspect]) img { width: 100%; height: auto; }`; это ломало замороженный
    `test_ENV27.py` (ровно одно правило `width:100% + height:auto` в `app.css` и его мутационные детекторы).
    Правило убрано: фигуры слайда (в т.ч. без `data-aspect`) вписываются слотом через
    `height: min(100cqh, calc(100cqw / var(--figure-aspect, 1.6)))`, `width: auto`; ENV-27/ENV-45 зелёные.
13. **Команда контура:** `tests/test_VIS05.py` в репозитории отсутствует (есть `test_VIS06/07`, `test_VIZ_figures.py`);
    полный Docker-прогон выполнен без несуществующего файла. Остальные файлы команды — как в брифе.

## Логи прогонов

**Docker 1 (точечно: `test_VIS09b.py test_ENV01.py test_ENV26.py`, `-m "not slow"`):**
```
53 passed, 4 skipped in 119.53s (0:01:59)
SKIPPED [3] tests/test_VIS09b.py:1152: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_ENV26.py:371: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
```
**Docker 2 (полный набор брифа без отсутствующего `test_VIS05.py`):**
`tests/test_VIS09b.py test_ENV01.py test_VIS01.py test_VIS02b.py test_VIS06.py test_VIS07.py test_ENV10.py
test_ENV23.py test_ENV26.py test_ENV51.py test_ENV20.py test_ENV07.py test_ENV34e_b.py test_ENV56b.py test_ENV55.py
test_ENV60.py test_ENV45.py test_ENV27.py -q -m "not slow" -p no:cacheprovider -rfEs`
```
4 failed, 327 passed, 22 skipped, 2 deselected in 994.17s (0:16:34)
FAILED tests/test_VIS01.py::test_inv_3_vis3_tokens_equal_fixture
FAILED tests/test_ENV27.py::test_env105_all_figure_images_share_column_width_and_keep_aspect
FAILED tests/test_ENV27.py::test_env105_mutations_are_red[  height: auto;\n-  height: 240px;\n-height: '240px']
FAILED tests/test_ENV27.py::test_env105_mutations_are_red[  height: auto;\n-  height: auto;\n  max-height: 70vh;\n-max-height: '70vh']
```
Причина трёх падений ENV-27 — добавленная в слайдовый CSS пара `width: 100%; height: auto` (п. 12 выше);
после её удаления — Docker 3:
**Docker 3 (`test_ENV27.py test_ENV45.py test_VIS09b.py`, `-m "not slow"`):**
```
46 passed, 6 skipped in 77.43s (0:01:17)
```
**Docker 4 (повтор стражей CSS/чтения после удаления правила ENV-27):**
`tests/test_ENV10.py tests/test_ENV23.py tests/test_ENV26.py tests/test_VIS01.py tests/test_VIS02b.py
tests/test_ENV20.py tests/test_ENV07.py tests/test_ENV51.py -q -m "not slow" -p no:cacheprovider -rfEs`
```
1 failed, 81 passed, 7 skipped, 2 deselected in 324.18s (0:05:24)
FAILED tests/test_VIS01.py::test_inv_3_vis3_tokens_equal_fixture
```
Единственное падение — то же противоречие VIS-3 с секцией `slide` (п. 11); прочие стражи зелёные.
**Нативно после Docker (`.venv-tests`, `PYTHONUTF8=1`):**
```
design/tokens.json: OK            (design/build_tokens.py --check, rc=0)
env: lessons 24, slides 513       (site/build_site.py, rc=0)
course_viz OK 19                  (python -c "import course_viz", rc=0)
```
**Не закрыто:** `tests/test_VIS01.py::test_inv_3_vis3_tokens_equal_fixture` — единственное известное падение
контура (противоречие VIS-3 и Т.3, п. 11); требует решения формана/архитектора (ре-бейзлайн одной строки
замороженного теста или пересмотр требования «section slide»), вне разрешённых путей 09b.

## Круг 2 (2026-12-19) — ре-бейзлайн VIS-3 под секцию `slide`

**Причина.** VIS-09b (Т.3) добавил секцию `slide` в `design/tokens.json` и `SCHEMA_KEYS += "slide"` в
`design/build_tokens.py`. Сторож VIS-3 `tests/test_VIS01.py::test_inv_3_vis3_tokens_equal_fixture` пинил
точный список верхнеуровневых ключей `tokens.json` из 7 имён (строка 601), поэтому краснел с
`Left contains one more item: 'slide'` (расхождение 1, п. 11 выше). Спека 09b Т.3 и замороженный VIS-3
были взаимоисключающи; ре-бейзлайн — по решению формана (круг 2), `tests/test_VIS01.py` теперь разрешён.

**Правка.** `tests/test_VIS01.py`, `test_inv_3_vis3_tokens_equal_fixture`: в ожидаемый список ключей добавлен
`'slide'` в конец (7 → 8, порядок = `SCHEMA_KEYS` в `design/build_tokens.py`:
`('version', 'themes', 'color-scheme', 'system', 'figure', 'palette', 'roles', 'slide')`); docstring уточнён
одной фразой. Проверки VIS-3 не ослаблены и не изменены: `themes.light/dark` = фикстуре (в порядке имён),
`themes.dark` = дублю, `system = dark`, `version = 1`, шрифтовые пары Inter / JetBrains Mono; остальные
тесты VIS-3 (байт-равенство `app.css` от `:root,`, 30/30/30 пар палитры vs `dace30a`, `light.mplstyle`,
`palette.data` 18/18/17/16) не тронуты; VIS-22 («ревизия 8») не тронут. `design/build_tokens.py` не правился.

**Логи прогонов (Docker `course-tests:latest`, `--basetemp` не задавался):**

Docker, набор круга 2 (`tests/test_VIS01.py tests/test_VIS09b.py tests/test_ENV01.py tests/test_ENV27.py
tests/test_ENV45.py -q -m "not slow" -p no:cacheprovider -rfEs`):
```
..........................................................sss........... [ 65%]
...................................sss                                   [100%]
=========================== short test summary info ============================
SKIPPED [3] tests/test_VIS09b.py:1152: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [3] tests/test_ENV26.py:371: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
104 passed, 6 skipped in 202.75s (0:03:22)
```
Docker, `tests/test_VIS01.py -q -m "not slow" -p no:cacheprovider -rfEs`:
```
.................................                                        [100%]
33 passed in 13.87s
```
**Итог круга 2:** `test_inv_3_vis3_tokens_equal_fixture` зелёный, набор круга 2 — `104 passed, 6 skipped`
(пропуски — только отсутствие headless-браузера, как и в круге 1); VIS-3 не ослаблен.

## Круг 2 (2026-12-19) — VIS-35: сохранение слайда

**Причина (FIX ревьюера, `reports/reviewer-VIS-09b.md`, блокирующее 1).** `env/js/deck.js::toggleSlides()` при
каждом открытии «Слайдов» звал `openSlides(readingSlideIndex(), true)`: слайд пересчитывался scroll-spy'ем, а
сохранённый `current` игнорировался. На той же позиции прокрутки (2500 px в `l06`) scroll-spy даёт слайд 2 при
первом входе и 3 при возврате, поэтому браузерный тест
`tests/test_VIS09b.py::test_vis35_browser_switch_scroll_theme_and_key` падал (`assert '3' == '2'`). Это нарушает
VIS-35 «состояние (слайд, scrollY чтения) сохраняется» и решения заказчика п.3 «без потери места» / п.5 «на тот же
слайд, где я был».

**Правка (`env/js/deck.js`).**

| Место | Было | Стало |
|---|---|---|
| строка 67 (состояние модуля) | `let opened = false;` → `let readingScroll = 0;` | добавлена `let savedSlide = null;` — слайд на момент ухода в чтение |
| `closeSlides()`, строка 286 | `opened = false;` и сразу `removeError();` | добавлено `savedSlide = current;` — `current` сохраняется при уходе в чтение кнопкой/клавишей/переходом (`goToReadingCell` тоже идёт через `closeSlides`) |
| `toggleSlides()`, строки 373–383 | `if (opened) closeSlides(true); else openSlides(readingSlideIndex(), true);` | возврат из чтения открывает `savedSlide`, если он валиден (`Number.isFinite(savedSlide) && 0 <= savedSlide < deck.slides.length`); иначе (первый вход, сохранённого/валидного слайда нет) — `readingSlideIndex()` (scroll-spy) |
| шапка модуля, строки 9–10 | «scrollY чтения запоминается… и восстанавливается» | добавлено: возврат из чтения показывает сохранённый слайд (первый вход — scroll-spy; переход по URL/popstate — слайд из URL) |

`openSlides()` не менялся: прямой заход и `popstate` по `?view=slides&slide=n` по-прежнему открывают слайд из URL
(`openSlides(n, false)` в `main()`/обработчике `popstate`); смена темы перерисовывает текущий слайд и не трогает
`current`/URL; `readingScroll` запоминается при входе в слайды и восстанавливается в `closeSlides()`; DOM чтения
(`#app`) не разрушается; импорты/fetch/отдельный модуль не менялись.

**Сценарии (headless Chrome на хосте; проверено браузерным тестом VIS-35 и разовым скриптом в `%TEMP%`).**

| Сценарий | Ожидание | Факт |
|---|---|---|
| Первый вход из чтения (прокрутка 2500 px, `l06`) | слайд по scroll-spy | слайд `2` (`?view=slides&slide=2`) |
| Уход в чтение кнопкой/клавишей `P` | чтение, `scrollY` восстановлен, `#app` видим | `open: false`, `y=2500`, `app: block` |
| Возврат в «Слайды» после прокрутки чтения в 0 | сохранённый слайд `2`, не scroll-spy (он дал бы `0`) | слайд `2` |
| Листание (→) и смена темы | слайд `3` сохраняется при перерисовке темы | `after_theme slide=3`, вид открыт |
| Уход/возврат после листания | сохранён слайд `3` | `return_after_next slide=3` |
| `popstate`: назад в чтение, вперёд по `?view=slides&slide=3` | чтение закрывает слой; вперёд — слайд из URL `3` | `open:false`; затем `open:true, slide=3` |
| Прямой заход `?view=slides&slide=3#l06`; уход `P`; возврат `P` | слайд `3` из URL, затем сохранённый `3` | `direct_url slide=3`, `direct_leave_return slide=3` |

**Числа раскладок (необязательное замечание 1 ревьюера).** В разделе «Что в `deck`…» исправлено на факт:
`title` 203 / `columns` 48 / `text` 261 / `hero` 1 (сумма 513); было ошибочно 143 / 46 / 202 / 1 (сумма 392).
Реализация и тесты не менялись — только проза отчёта.

**Расхождения.** Нет: правился только `env/js/deck.js` и этот отчёт; `tests/**`, `specs/**`, `env/js/read.js` и
прочие запрещённые пути не трогались. На момент прогонов в рабочем дереве были незакоммиченные правки тестера в
`tests/test_VIS09b.py` (браузерный тест VIS-28/29 про распорки KaTeX, не VIS-35); в этот коммит они не входят.

**Логи прогонов.**

Нативный браузерный тест VIS-35 (Chrome на хосте, `.venv-tests\Scripts\python.exe`,
`pytest tests/test_VIS09b.py -k "vis35_browser" -q -p no:cacheprovider -rfE`; лог `%TEMP%\vis09b-r2b-native.log`):
```
.                                                                        [100%]
1 passed, 31 deselected in 15.84s
```
Структурные VIS-35/36/37 нативно (`-k "vis35_button or vis35_detectors or vis36_transitions_structural or vis37"`,
лог `%TEMP%\vis09b-r2b-struct.log`):
```
.....                                                                    [100%]
5 passed, 27 deselected in 0.80s
```
Docker `course-tests:latest` (команда задания: `tests/test_VIS09b.py test_ENV01.py test_VIS01.py test_ENV26.py
test_ENV27.py test_ENV45.py test_ENV51.py -q -m "not slow" -p no:cacheprovider -rfEs`; лог
`%TEMP%\vis09b-r2b-docker.log`):
```
.............................sss........................................ [ 56%]
.....................s.....................sss....sssss                  [100%]
=========================== short test summary info ============================
SKIPPED [3] tests/test_VIS09b.py:1587: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [4] tests/test_ENV26.py:371: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
SKIPPED [4] tests/test_ENV51.py:566: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
SKIPPED [1] tests/test_ENV51.py:671: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
115 passed, 12 skipped in 206.88s (0:03:26)
```
Разовый сценарий-скрипт (временный файл в `%TEMP%`, в репозиторий не добавлялся; сборка в tmp, headless Chrome;
лог `%TEMP%\vis09b-r2b-scenarios.log`):
```
build_rc 0
first_entry {'open': True, 'slide': '2', 'view': 'slides', 'y': 0, 'title': 'Часть 1. MDE и длительность на своих данных (≈40 мин)'}
after_leave {'y': 2500, 'app': 'block'}
return_saved_at_top {'open': True, 'slide': '2', 'view': 'slides', 'y': 0, 'title': 'Часть 1. MDE и длительность на своих данных (≈40 мин)'}
after_next {'open': True, 'slide': '3', 'view': 'slides', 'y': 0, 'title': 'Почему только полные недели'}
after_theme {'open': True, 'slide': '3', 'view': 'slides', 'y': 0, 'title': 'Почему только полные недели'}
return_after_next {'open': True, 'slide': '3', 'view': 'slides', 'y': 0, 'title': 'Почему только полные недели'}
popstate_back_read {'open': False, 'slide': None, 'view': None, 'y': 0, 'title': 'Почему только полные недели'}
popstate_forward_slides {'open': True, 'slide': '3', 'view': 'slides', 'y': 0, 'title': 'Почему только полные недели'}
direct_url {'open': True, 'slide': '3', 'view': 'slides', 'y': 0, 'title': 'Почему только полные недели'}
direct_leave_return {'open': True, 'slide': '3', 'view': 'slides', 'y': 0, 'title': 'Почему только полные недели'}
SCENARIOS_OK
```
**Итог:** браузерный тест VIS-35 нативно зелёный (`1 passed`); Docker-регресс — `115 passed, 12 skipped` (0 fail;
skip — только отсутствие headless-браузера в контейнере); сценарии «первый вход / уход / возврат / тема / URL»
подтверждены.
