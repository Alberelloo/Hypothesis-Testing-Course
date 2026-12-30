> **Отменено ADR 0061** (P1-06: презентационный слой удалён).

# VIS-09b: режим «Слайды» в «Лектории» — холст 16:9, типографика слайда, колода, вид и переключение с чтением

## Зачем

VIS-09a зафиксировал продуктовое решение заказчика (2026-12-18): «Вести» отменены, вместо них — **режим
презентации «Слайды»** в едином интерфейсе «Лектория» (`specs/VIS-09.md`). 09b — первая реализационная
подзадача: из тех же ячеек ноутбука собрать **колоду презентации** (`deck` в данных занятия) и показать её
в виде «Слайды» — холст 16:9 с типографикой шкалы 64/44/36/24 (N = 24 px), раскладкой `layout`, вычисляемой
на сборке, и мгновенным переключением «Слайды ↔ Чтение» без перезагрузки и без потери места. Числа на
слайдах — только из выводов ячеек; **код на слайдах не показывается**; `notes`-ячеек нет; печати/PDF нет;
ядро/▶ на слайдах нет. 09c разметит пилоты 02/16 — здесь только структура колоды и вид, демонстрируемые на
авторазбивке с пометкой «черновая разбивка — не для показа».

## Статус и зависимости

- **Статус:** todo → in progress. **Зависит от** VIS-09a (закрыт: решения заказчика 2026-12-18 — в силе,
  `tests/test_VIS09a.py` закоммичен), VIS-02 (закрыт), утверждения ADR 0047 (выполнено 2026-12-18, ревизия 8).
- **ADR в этой задаче НЕ правится** (см. Т.7): D8/D3.1 — отдельная мелкая задача после 09b, с координацией
  ре-бейзлайна `test_VIS01.py` (VIS-22) и `test_VIS09a.py` (VIS-25).
- **База разведки:** HEAD `51f8084`, ветка `autonomous-merged`. База границ диффа — коммит,
  предшествующий первому изменению по задаче (фиксирует кодер в отчёте, как `START` в VIS-06/VIS-02b).

## Границы

**Входит (VIS-09b):**
1. `specs/VIS-09b.md`, `reports/{coder,tester,reviewer}-VIS-09b.md`, `reports/cycles/VIS-09b-*.json`.
2. `design/tokens.json` — новая секция `slide` (холст, кегль, раскладка, лимиты).
3. `design/build_tokens.py` — `SCHEMA_KEYS` + генерация `--slide-*` в `env/css/app.css`.
4. `env/css/app.css` — слайдовый блок (переменные `--slide-*` и стили вида «Слайды»).
5. `env/build.py` — ключ `deck` в `data/<slug>.json`, `deck_slides` в `env/manifest.json` (вход занятия).
6. `env/js/deck.js` (новый) — вид «Слайды» и переключение; `env/read.html` — кнопка и `<script type="module">`.
7. `env/README.md` — описание режима «Слайды».
8. `tests/test_VIS09b.py` (новый), `tests/test_ENV01.py` (4 строки `ALLOWED_RX`), `tests/README.md`.

**Не входит (запрещено; тело граничного теста VIS-70):**
- Ноутбуки (разметка `metadata.slideshow` 02/16 — 09c); `figures/<slug>/` и `figures/build.py` (перевыгонка — 09c).
- `env/{presenter,audience}.html`, `env/js/{presenter,audience,kernel,widgets,store,notes}.js`, `env/serve.py`,
  `env/jupyter_config.py` — «Вести»/ядро/синхронизация не трогаются.
- Тесты `test_ENV07.py`, `test_ENV20.py`, `test_ENV26.py`, `test_ENV27.py`, `test_ENV45.py`, `test_ENV10.py`,
  `test_ENV23.py`, `test_ENV06.py`, `test_ENV34e_b.py`, `test_ENV55.py`, `test_ENV56b.py`, `test_ENV60.py`,
  `test_VIS01.py` (круг 2: ре-бейзлайн VIS-3, одна строка), `test_VIS09a.py`, `test_VIS02b.py`,
  `test_VIS06.py`, `test_VIS07.py`, `test_VIZ_figures.py`,
  `test_ENV51.py`, `test_ENV01.py` (кроме 4 строк).
- `site/` (в т.ч. `site/build_site.py`), `course_viz/**`, `figures/*/manifest.json`, `reports/viz-figures.json`,
  `docs/decisions/**` (все ADR, включая 0047/0034 — см. Т.7).
- Бэклог/`docs/PROGRESS.md` — только форман.

**Разрешённые пути изменений** (тело граничного теста VIS-70):
`^specs/VIS-09b\.md$`, `^design/tokens\.json$`, `^design/build_tokens\.py$`, `^env/css/app\.css$`,
`^env/js/deck\.js$`, `^env/read\.html$`, `^env/build\.py$`, `^env/README\.md$`,
`^tests/test_VIS09b\.py$`, `^tests/test_ENV01\.py$`, `^tests/README\.md$`, `^tests/test_VIS01\.py$` (круг 2),
`^reports/(coder|tester|reviewer)-VIS-09b\.md$`, `^reports/cycles/VIS-09b-.*\.json$`.
`IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md` — только форман.

**Коррекция к предварительному списку 09a (обоснована ниже в Т.1/Т.2/Т.7):** `env/js/{read,render,index}.js` и
`env/index.html` **не меняются** (ENV-98/ENV-104/ENV-84); `figures/*/manifest.json` **не меняются**
(`deck_slides` идёт в `env/manifest.json`, а не в фигурный манифест); `docs/decisions/**` **не меняются** и
`tests/test_VIS01.py` (кроме одной строки ре-бейзлайна VIS-3, круг 2)/`tests/test_VIS09a.py` **не меняются**
(ADR — отдельная задача, Т.7).

## Факты разведки (числа и строки — из кода/файлов на HEAD `51f8084`)

| # | Факт | Значение / источник |
|---|---|---|
| Ф.1 | Слайд-модель чтения | `env/build.py:26` `SLIDE_TYPES = ('slide','subslide','fragment','skip','notes')`; `:157` `_cell_meta` валидирует; `:401` `_analyze` → `mode = 'marked' if 'slide' in slide_types else 'auto'`; `:500` `build_lesson_data` пишет `data`; `:553` `data = {'schema_version': 2, ..., 'slides': slides, ...}` |
| Ф.2 | Манифест сборки | `env/build.py:1305` `build_bundle`; `:1333` `manifest = {'schema_version': 2, 'product': 'Лекторий', 'lessons': [...], ...}`; вход занятия `_build_lesson` возвращает `{'split': data_split(nb), 'slides': len(data['slides']), ...}` (`:1282,1285`); `:1296` `data_split(nb)` |
| Ф.3 | Токены | `design/tokens.json:2` `"version": 1`; секции `themes/color-scheme/system/figure/palette/roles`; **`slide.*` нет**. `design/build_tokens.py:42` `SCHEMA_KEYS = ("version","themes","color-scheme","system","figure","palette","roles")`; `:36` `APP_CSS`; `:48` `PALETTE_SELECTORS` (3 блока) |
| Ф.4 | Чтение — статика, импорты заморожены | `env/js/read.js:15-16` импортирует только `./render.js`, `./theme.js`; `:315-324` `renderOpts` → `readStatic: true`, `foldCode: true`; `:326` fetch только `manifest.json` и `data/<slug>.json` |
| Ф.5 | Хуки ячеек для переходов | `env/js/render.js:1726` `box.setAttribute('data-cell', String(cell.i))`; `:1727` `box.dataset.slide = String(cell.slide)` (ENV-51) |
| Ф.6 | Главная — один режим, «Вести» нет | `env/js/index.js:14-15` импортирует `render.js`/`theme.js`; `tests/test_ENV20.py:86-88` (ENV-84): в `index.js` нет `"Вести"`/`presenter.html`/`audience.html`/`.lesson-action` |
| Ф.7 | Сторож ENV-98/ENV-103/ENV-104 (главное ограничение 09b) | `tests/test_ENV20.py:320-326`: в `read.js` нет `kernel`/`server.json`/`▶`/`runControls`/`WebSocket`/`autorun`; `:325` `sorted(re.findall(r"from '([^']+)'", rjs)) == ["./render.js", "./theme.js"]`; `:326` `fetch(...) == ["'manifest.json'", "'data/' + s + '.json'"]`. `tests/test_ENV26.py:107` `_import_graph` (транзитивное замыкание); `:210-211` `graph == {"js/read.js","js/render.js","js/theme.js","js/plotly-theme.js"}`; `:218-219` fetch только манифест/данные; `:120-135` `read_problems` запрещает `kernel`/`server.json`/`▶`/`kernel-strip`/`127.0.0.1` в `read.html` |
| Ф.8 | Схема данных заморожена | `tests/test_ENV06.py:68` `manifest["schema_version"] == 2`; `:73` `data["schema_version"] == 2`; `tests/test_ENV01.py:101-132` ENV-2 проверяет `slides/cells/notes/slide` (аддитивный `deck` не ломает) |
| Ф.9 | Строка сборки | `site/build_site.py:768-769` `env: lessons {n}, slides {total}` из `l['slides']` (не `deck_slides`) |
| Ф.10 | CSP страниц заморожен | `tests/test_ENV23.py:34-36` `CSP`; `:389-391` `_csp_problems` требует байт-равенство; `tests/test_ENV20.py:340-341` CSP read == presenter == audience; inline-`<script>` и `on*` запрещены |
| Ф.11 | VIS-22 (ADR 0047) | `tests/test_VIS01.py:693-720`: голова — `принято`+`утвержд`+`ревизия 8`; `for n in range(1,8)` — заголовки D1–D7; `:713-720` числа с единицами требуют источник. Прецедент ревизионного ре-бейзлайна — VIS-02b круг 2 (`specs/VIS-02b.md:415-418`) |
| Ф.12 | Фигурный манифест | `figures/l02/manifest.json` — `slug/lesson/notebook_sha256/requirements_sha256/tool_sha256/docker_image_id/figures/interact/cache_key`; **`deck_slides` нет**; его хеши проверяют VIS-23/41/65 (значения полей, не байты файла) |
| Ф.13 | Граф импортов entry | `tests/test_ENV10.py:28` `ENTRY_JS = ("index.js","read.js","audience.js","presenter.js")` — `deck.js` не entry; `tests/test_ENV23.py:32` `ENTRIES = {"read.html":"read.js",...}` |
| Ф.14 | Белый список путей | `tests/test_ENV01.py:446` `^env/`; `:938` `^design/`; `:572` `^tests/README\.md$` — **уже покрывают** env/design/README. Новых строк — ровно 4 (Т.8); `^docs/decisions/`/`^tests/test_VIS01\.py$` в 09b не используются (ADR не правится, Т.7) |

## Требуемый результат

### Т.1. Решение по авторазбивке: draft-колода (ключевое продуктовое уточнение 09b)

09a Т.2 п.1 говорит «у auto-ноутбука `deck: null`», а Т.5 — «кнопка активна только у занятия с колодой
(`deck != null`; у авторазбивки — в 09b отключена с пометкой)». До 09c нет ни одного `marked`-ноутбука
(факт: `metadata.slideshow` = 0 из 24), поэтому дословное «`deck: null` → кнопка отключена» оставляет 09b
без демонстрации. **Решение (фиксируется здесь, аддитивно к 09a):**

1. `build_lesson_data` строит колоду **для всех 24 занятий**. Колода — объект:
   `deck = {'split': 'marked'|'auto', 'draft': bool, 'slides': [...]}`, где `draft = (split == 'auto')`.
2. **`marked`** (появится в 09c): слайды колоды — только помеченные ячейки (`slide`/`subslide`/`fragment`;
   `skip`/`notes` в размеченном ноутбуке не используются — 09a Т.2 п.2–3). Непомеченные ячейки остаются в чтении.
3. **`auto`** (все 24 сейчас): `draft: true`, слайды колоды — **1:1 проекция слайдов чтения** (`data['slides']`,
   каждый → один слайд колоды с теми же `cells` и `title`). Это и есть «черновая разбивка — не для показа»
   (09a факт 4: 437/510 слайдов не влезают в холст — VIS-29 показывает индикатор переполнения).
4. **Кнопка «Слайды» активна всегда** (`deck != null`), но при `deck.draft` вид показывает нестираемую пометку
   «черновая разбивка — не для показа». После 09c 02/16 станут `marked` (пометка исчезает), остальные 22 останутся
   draft-колодой. Это снимает противоречие: «кнопка активна только у занятия с колодой» выполнено, а 09b имеет
   демонстрацию. Дословное «у auto — в 09b отключена» заменяется на «у auto — в 09b активна с пометкой
   draft» (обоснование — невозможность демонстрации иначе; заказчик одобрил демонстрацию на авторазбивке, 09a Т.1).

### Т.2. Модель данных/колода (`env/build.py`)

- `build_lesson_data` добавляет ключ `deck` в `data/<slug>.json` (Т.1). Поля слайда колоды
  `deck.slides[*]`: `n` (индекс в колоде), `layout` ∈ {`title`,`hero`,`columns`,`text`} (Т.4), `cells`
  (список индексов ячеек ноутбука — подмножество `data.cells[*].i`), `title` (ATX-заголовок первой markdown-ячейки,
  иначе `"Слайд {n+1}"` — как `_slide_title` `env/build.py:484`), `figures` (число фигурных ячеек, Т.4),
  `text_chars` (видимая длина markdown, Т.4), `fragments` (число fragment-ячеек; для auto-draft = 0).
- `_build_lesson` добавляет `deck_slides = len(deck['slides'])` в **`env/manifest.json` `lessons[*]`** (а не в
  `figures/<slug>/manifest.json`). **Обоснование:** `read.js`/`deck.js` читают `manifest.json` (= `env/manifest.json`)
  и `data/<slug>.json` — фигурный манифест фронтенд не читает; фигурный манифест принадлежит `figures/build.py`,
  и его правка рискует STALE (VIS-23/41/65). 09a Т.2 «манифест занятия» = вход занятия `env/manifest.json`.
- **`schema_version` не повышается** (остаётся 2): `deck`/`deck_slides` — аддитивные ключи; `test_ENV06.py:68,73`
  пинит 2, а 09a Т.2 разрешает повышать только если этого требует ENV-01 (не требует). **Данные чтения не меняются:**
  `slides` (модель чтения) и строка `env: lessons 24, slides 513` остаются (Ф.9; в 09a было 510 — см. «Круг 2»); `deck` — отдельный ключ рядом с
  `slides`.
- Из чего слайд (marked): `slide` — начало/заголовок; `subslide` — шаг с родителем-`slide`; `fragment` — раскрытие
  внутри слайда; `notes`/`skip` **не используются** (09a Т.2 п.2–3). `layout`/`text_chars` вычисляются **на сборке**,
  детерминированно (JS не выбирает `layout` — VIS-29).

### Т.3. Холст 16:9 и типографика (токены + генератор + CSS + `deck.js`)

- **Токены** — новая секция `slide` в `design/tokens.json` (значения px холста 1920×1080, не зависят от темы):

| Ключ | Значение | Назначение |
|---|---|---|
| `slide.canvas.w` | 1920 | ширина холста |
| `slide.canvas.h` | 1080 | высота холста (16:9) |
| `slide.canvas.pad` | 96 | поля холста |
| `slide.canvas.min_width` | 1280 | ниже — сообщение «нужен экран шире» |
| `slide.font.title` | 64 | заголовок |
| `slide.font.lead` | 44 | подзаголовок/титул |
| `slide.font.body` | 36 | тело |
| `slide.font.caption` | 24 | подписи фигур, колонтитул |
| `slide.font.min` (**N**) | 24 | нижняя граница кегля любого текста слайда |
| `slide.hero.max_text_chars` | 280 | лимит текста героя |
| `slide.hero.min_aspect` | 1.2 | квадрат (aspect ≤ 1.2) не герой |
| `slide.layout.columns_max` | 2 | максимум колонок (больше — ошибка разметки) |
| `slide.layout.measure_chars` | 70 | ширина строки `text` |

  Значения (кроме канонических 1920/1080/64/44/36/24 из решения заказчика) — предложение, проверяются тестом,
  редактируются после пилота (09c). `slide.font.min` — единственный канон N; тест читает N из `tokens.json` (литерал — дефект).
- **Генератор `design/build_tokens.py`:** `SCHEMA_KEYS` + `"slide"`; новый вывод — `--slide-*` CSS-переменные в
  **отдельном блоке `app.css` до `:root,`** (шапка, как `@font-face` VIS-02 — `test_VIS01.py::test_inv_3_vis3_transfer_is_byte_exact_vs_base`
  требует байт-равенство `app.css` от `:root,` и далее). Имена: `--slide-canvas-w`, `--slide-canvas-h`,
  `--slide-canvas-pad`, `--slide-canvas-min-width`, `--slide-font-title/lead/body/caption/min`,
  `--slide-hero-max-text-chars`, `--slide-hero-min-aspect`, `--slide-layout-columns-max`,
  `--slide-layout-measure-chars`. Блок темо-независим (один `:root {}` без селектора палитры) — ENV-35/38/VIS-1/2/3
  не задеваются (значения без цветов, вне трёх блоков палитры).
- **CSS `app.css` (слайдовый блок):** стили вида «Слайды» используют только `var(--slide-*)` (кегли) и `var(--bg)`/
  `var(--text)`/`var(--border)`/`var(--muted)` (тема). Семейство — `var(--font)` (Inter, ADR 0047 D2). `@media print`/
  `@page` **не добавляются** (печать — нет, VIS-37). Фигуры — по `data-aspect`/`--figure-aspect` (ENV-45), без
  `max-height` (ENV-27); в холсте фигуру ограничивает слот, а не `62vh`.
- **Масштаб `deck.js`:** `k = min(viewport_w / slide.canvas.w, viewport_h / slide.canvas.h)`; холст
  `transform: scale(k)`, `transform-origin: 0 0`, центрируется (полей/левый-правый расщепителей нет — «колонки» это
  2 колонки **внутри** холста). При `viewport_w < slide.canvas.min_width` — сообщение вместо холста (мобильный вид
  не проектируется). Обе темы — тот же `initTheme()`/подписка на смену темы (`deck.js` импортирует `theme.js`).

### Т.4. Раскладка слайда на сборке (`layout`, `text_chars`, «фигурная ячейка»)

- **Фигурная ячейка** — ячейка, чьи `data.cells[i].outputs` содержат `image/png`, `image/svg`, plotly
  (`application/vnd.plotly.v1+json`) или у которой есть запись в фигурном манифесте занятия (cell id → фигура/кадр
  interact). Определение — детерминированная функция сборки, тестируемая без браузера.
- **`text_chars`** — сумма по markdown-ячейкам слайда «видимой» длины: `source` минус разметка (`#`, `*`, `_`,
  `` ` ``, `|` таблиц), минус блоки `$$…$$`/`$…$`, минус вставки `![...](...)`/base64. Приближение (как в 09a Т.4);
  документируется как «приближение, не точный замер»; детерминированно.
- **Правила (приоритет):**
  1. `title` — 0 фигурных ячеек И ровно одна markdown-ячейка, чья первая строка — ATX-заголовок (она же заголовок
     слайда; subtitle ENV-41).
  2. `hero` — ровно 1 фигурная ячейка И `text_chars ≤ slide.hero.max_text_chars` И aspect фигуры
     `> slide.hero.min_aspect` (не квадрат); **неизвестная пропорция** (нет размеров ни в фигурном манифесте, ни в выводах) — слайд **не**
     `hero` (fallback на `text`).
  3. `columns` — ≥ 2 фигурных ячеек; при `> slide.layout.columns_max` сборка **не падает** (иначе 21 слайд авторазбивки не собрать): `layout` остаётся
      `columns`, добавляется аддитивное поле `layout_error: "columns_max"`, вид «Слайды» показывает видимую пометку
      (не глушится).
  4. `text` — иначе (одна колонка ≤ `slide.layout.measure_chars` знаков в строке).
  `layout` кладётся в `data/<slug>.json` (`deck.slides[*].layout`); `deck.js` только читает его, не вычисляет (VIS-29).
  Переполнение (тело выше 1080) не обрезается и не масштабируется ниже N — видимый индикатор (VIS-29).

### Т.5. Вид «Слайды» и переключение «Слайды ↔ Чтение» (архитектура, замороженная сторожами)

**Ключевое ограничение (Ф.7):** `read.js` обязан импортировать ровно `./render.js` и `./theme.js`
(ENV-98 `:325`, ENV-104 `:210-211`) и fetch только `manifest.json`/`data/<slug>.json` (ENV-98 `:326`, ENV-104 `:218`).
Поэтому **`deck.js` — отдельный ES-модуль, подключаемый `read.html`, и НЕ импортируется из `read.js`** (иначе граф
импортов `read.js` краснеет). Отсюда:

1. **`read.html`** (минимальные изменения, CSP не меняется — Ф.10): рядом с `#btn-theme`/`#btn-toc` — кнопка
   `#btn-slides` (текст «Слайды ↔ Чтение», `type="button"`); `<script type="module" src="js/deck.js"></script>`
   **до** `js/read.js` — сторож ENV-104 (`tests/test_ENV26.py:223`) требует, чтобы последним `<script src>` чтения
   оставался `js/read.js` (`scripts[-1] == "js/read.js"`); `deck.js` — модуль, независим от порядка (свои
   fetch/подписка). Никаких `on*`-атрибутов, inline-`<script>` и литералов `kernel`/`127.0.0.1`/`▶`.
2. **`deck.js`** рендерит слайды в **собственный контейнер** (создаётся им, скрыт по умолчанию), **не разрушая
   DOM чтения** (`#app`): переключение в «Слайды» = скрыть `#app`, показать/отрисовать контейнер слайдов; обратно =
   скрыть слайды, показать `#app`. DOM чтения не перерисовывается ⇒ `scrollY`, раскрытия (`reveal`), оглавление
   сохраняются без дополнительного кода. Это уточнение VIS-35: «перерисовка #app» в 09a → «переключение слоёв без
   разрушения DOM чтения» (строже: нет потери места по построению). `location.reload`/`location.href` не используются.
3. **`read.js`** не меняется (импорты/fetch заморожены); при необходимости координации — только через DOM/события,
   без новых импортов. (Если кодеру потребуется глобальный мост, он обязан не добавлять импортов и запрещённых
   токенов — критерий приёмки № 3.)
4. **Клавиша `P`** переключает виды; не перехватывается в `textarea, input, select, button, a, summary,
   [contenteditable], [role="slider"]`. Обработчик — в `deck.js` (не в `read.js`).
5. **Кнопка и клавиша активны** когда `deck != null` (в 09b — всегда); при `deck.draft` — пометка
   «черновая разбивка — не для показа» (Т.1).
6. **Состояние:** текущий слайд — переменная `deck.js`; сохраняется при смене темы (перерисовка слайда) и при
   возврате из чтения. Scroll чтения — сохраняется по построению (п. 2).
7. **URL/история:** чтение по умолчанию — прежний deep-link `read.html#<slug>` (не меняется, ENV-84). Слайдовый вид —
   `read.html?view=slides&slide=<n>#<slug>` через `history.pushState`/`replaceState` без перезагрузки; «назад»/«вперёд»
   возвращают чтение/слайд. Хеш остаётся слагом занятия.
8. **Переходы (используют хуки Ф.5, без новых хранилищ):**
   - «слайд → чтение»: к ячейке интерактива этого слайда (`data.cells[i].interactive` внутри `deck.slides[k].cells`),
     иначе к первой ячейке слайда; скролл к `#cell-<i>` (`render.js:1726`).
   - «чтение → слайд»: scroll-spy по `.cell[data-cell]` (номер ячейки) → ближайший `deck.slides[k]`, содержащий
     этот индекс; соответствие — из `deck.slides[*].cells` (тот же источник, что у обоих видов).
9. **Слайд — статика без ядра:** `deck.js` не импортирует `kernel.js`/`widgets.js`, не читает `server.json`, не
   делает запросов к ядру; нет `▶`/интерактива (ENV-88/ENV-14); фигуры/кадры — статические файлы бандла. Код на
   слайде не показывается (code-ячейки в колоду входят, но рендер слайда код не выводит — 09a Т.2 п.4).
10. **«Вести» не появляются** — `index.js` не меняется (Ф.6, ENV-84); presenter/audience и их тесты не тронуты (VIS-37).

### Т.6. Сборка (`env/build.py` + бандл)

- `build_bundle` уже копирует `env/js/` целиком (`shutil.copytree`, `env/build.py:1312-1313`) — `deck.js` попадает
  в бандл без правки `build_bundle`. `ENTRY_JS` (`test_ENV10.py:28`) не пополняется (`deck.js` не entry — Ф.13).
- `site/build_site.py` **не меняется** (Ф.9); `env: lessons 24, slides 513` остаётся (ENV-67/ENV-68 не задеваются).
- **Repo-режим без `design/`:** `tests/test_ENV34e_b.py` собирает бандл из копии только `site/`+`env/`+`practice-kit/`
  (без `design/tokens.json`); `env/build.py::_slide_limits` при отсутствии `design/tokens.json` берёт **те же
  значения по умолчанию** (иначе repo-сборка разошлась бы с source-сборкой). В source-режиме значения — из
  `design/tokens.json`.
- `env/README.md`: раздел «Режим презентации „Слайды“» — как открыть, переключение (кнопка + `P`), что на слайде
  (заголовок, фигура/тезис, статика; кода нет), пометка draft для авторазбивки, переходы слайд ↔ ячейка, печати нет.
- Граф импортов: `deck.js` импортирует `render.js` (рендер markdown/фигур/plotly) и `theme.js` (тема); он **не**
  входит в граф `read.js` (ENV-104) и не является entry (ENV-10). `test_ENV23.py` `_csp_problems`/`ENTRIES` не меняются.

### Т.7. ADR: D3.1/D8 — **отдельная мелкая задача** (в 09b не правятся)

09a Т.7 требует внести ADR 0034 D3.1 («Колода презентации») и ADR 0047 D8 («Типографика слайда») «после
утверждения заказчиком» (утверждено 2026-12-18). **Решение 09b: не править ADR в этой задаче, вынести D3.1/D8
отдельной мелкой задачей сразу после 09b.** Обоснование (проверено по коду):

1. Заголовок ADR 0047 «… ревизия 8» пинят **два** сторожевых теста: `tests/test_VIS01.py::VIS-22`
   (`test_inv_4_vis22_adr_is_accepted_with_decisions`, строка `'ревизия 8' in head`) **и**
   `tests/test_VIS09a.py::VIS-25` (`vis25_adr_problems`, строка `'ревизия 8' not in head`). Повышение до
   «ревизии 9» требует ре-бейзлайна **обоих** тестов; `tests/test_VIS09a.py` — граничный тест **чужой (09a)**
   задачи, и его правка в 09b нарушает атомарность и границы.
2. `test_VIS02.py`, `test_VIS02b.py`, `test_VIS03.py`, `test_VIS04.py`, `test_VIS06.py`, `test_VIS07.py`,
   `test_VIZ_figures.py` держат `docs/decisions/0047-visual-language.md` в своих `FORBIDDEN`-списках — правка ADR
   в чужой задаче создаёт риск и путаницу.
3. D3.1/D8 — это фиксация **уже принятых в этой спеке** решений (draft-колода, `deck`/`deck_slides` в
   `env/manifest.json`, токены `slide.*`, шкала 64/44/36/24, кегль героя). Они документируются здесь (спека) и в
   PROGRESS/бэклоге (форман); перенос в `docs/decisions/` — механический, не меняет реализацию.

**Содержание отдельной задачи (для передачи форманом; не входит в 09b):**
- ADR 0047: новый **D8 «Типографика слайда»** (токены `slide.*`, N = `slide.font.min`, холст 16:9, кегль героя
  `svg_font_px × slot_w / 900 ≥ N`); **ревизия → 9**, строка в «Истории ревизий»; числа — со ссылкой
  `specs/VIS-09.md`/`design/tokens.json`.
- ADR 0034: новый **D3.1 «Колода презентации (VIS-09)»** (колода = помеченные ячейки marked; draft для auto;
  `skip`/`notes` не используются; разметка не меняет чтение; нового текста нет); **ревизия → 4**.
- Ре-бейзлайн: `tests/test_VIS01.py` VIS-22 и `tests/test_VIS09a.py` VIS-25 («ревизия 8» → «ревизия 9»;
  проверки заголовков D1–D7 не меняются, D8 аддитивен).

### Т.8. Тесты 09b (`tests/test_VIS09b.py` + `ALLOWED_RX`)

- **`tests/test_VIS09b.py`** (новый; stdlib + pytest; без docker; браузерные — headless, `skip` без Chrome как
  ENV-26/45; структурные — быстрые, не тяжелеть): тесты на VIS-27…VIS-30, VIS-35…VIS-37, VIS-70…VIS-72.
- **VIS-31…VIS-34 помечаются** в докстринге теста как «09c, здесь не проверяются» (не реализуются).
- **`tests/test_ENV01.py` `ALLOWED_RX`** — ровно 4 новые строки (остальные пути покрыты Ф.14):
  ```python
  r"^specs/VIS-09b\.md$",
  r"^tests/test_VIS09b\.py$",
  r"^reports/(coder|tester|reviewer)-VIS-09b\.md$",
  r"^reports/cycles/VIS-09b-.*\.json$",
  ```
- **`tests/README.md`** — строка про `test_VIS09b.py`.

## Критерии приёмки

1. **VIS-27:** в `tokens.json` есть `slide.canvas.{w,h,pad}` с `w/h = 16/9` (допуск 1e-9) и `slide.font.*`;
   `app.css` содержит `--slide-*` из токенов; `deck.js` вычисляет `k = min(vw/w, vh/h)` и применяет
   `transform: scale(k)`; литерала размера слайда вне `tokens.json` нет.
2. **VIS-28:** N = `slide.font.min` читается из `tokens.json` (литерал N в тесте — дефект); каждое слайдовое
   правило `font-size` — `var(--slide-*)` со значением ≥ N (px холста); (стенд) `getComputedStyle` текстовых узлов
   слайда ≥ N × k.
3. **VIS-29:** `layout` ∈ {`title`,`hero`,`columns`,`text`} вычислен в `env/build.py` и лежит в
   `data/<slug>.json::deck.slides[*].layout`; `deck.js` не содержит логики выбора `layout`; (стенд) переполнение
   > 1080 даёт видимый индикатор, не обрезается и не масштабируется ниже N.
4. **VIS-30:** `hero` — ровно 1 фигурная ячейка, `text_chars ≤ slide.hero.max_text_chars`, aspect > 1.2;
   кегль SVG-героя ≥ N в слоте (`svg_font_px × slot_w / 900 ≥ N`; опорная ширина 900 — ADR 0047 D3).
5. **VIS-35:** `read.html`/`deck.js` содержат кнопку «Слайды ↔ Чтение» и клавишу `P` (без перехвата фокуса в полях
   ввода); переключение без `location.reload`; состояние (слайд, scrollY чтения) сохраняется; **`read.js` остаётся
   статикой** — импорты ровно `./render.js`+`./theme.js`, fetch ровно `manifest.json`+`data/<slug>.json`,
   `readStatic: true`, без `kernel`/`server.json`/`▶` (ENV-98/ENV-103/ENV-104 зелёные без правок); **«Вести» не
   появляются** (ENV-84 без правок).
6. **VIS-36:** переходы слайд ↔ чтение по `data-cell`/`data-slide` (хуки `render.js:1726-1727`); со слайда — к
   ячейке интерактива/первой ячейке слайда; из чтения — на слайд ячейки в кадре; интерактив/ядро/▶ только в чтении
   (на слайдах нет).
7. **VIS-37:** в продукте нет таймера/заметок ведущего/синхронизации (новых `BroadcastChannel`/ключей
   `localStorage`)/печати (`@media print`/`@page`)/новых каналов; `env/{presenter,audience}.html`,
   `env/js/{presenter,audience}.js` и их тесты не тронуты.
8. **VIS-70:** дифф `START..<закрывающий VIS-09b>` ⊆ «Разрешённые пути», путей из «Не входит» нет.
9. **VIS-71:** данные чтения не изменились — `sum(l['slides'])` = 513, `schema_version` = 2 (manifest и data),
   `deck_slides` в манифесте == `len(data['<slug>'].deck.slides)`, манифесты фигур не тронуты, строка
   `env: lessons 24, slides 513` в сборке; `test_ENV06/ENV34e_b/ENV55/ENV56b/ENV60/ENV68` зелёные без правок.
10. **VIS-72:** `deck` только из ячеек — каждый `deck.slides[*].cells` ⊆ индексов `data.cells`; текст слайда —
    `source` существующих ячеек; в `env/` нет файлов «текста для слайда» (второго текста нет).
11. Быстрый набор зелёный: `tests/test_VIS09b.py`, `test_ENV26.py`, `test_ENV51.py`, `test_ENV10.py`,
    `test_ENV23.py`, `test_ENV01.py`, `test_VIS01.py`, `test_VIS02b.py`, `test_VIS06.py`, `test_VIS07.py`,
    `test_ENV34e_b.py`, `test_ENV56b.py`, `test_ENV55.py`, `test_ENV60.py`, `test_ENV45.py`, `test_ENV27.py`,
    `test_ENV20.py`, `test_ENV07.py`; `site/build_site.py` rc 0; `design/build_tokens.py --check` rc 0.
12. Коммит один, сообщение `VIS-09b: …`; `docs/PROGRESS.md`/бэклог — форман.

## Инварианты для тестов

Нумерация: VIS-27…VIS-30 и VIS-35…VIS-37 — из 09a (09b-скоуп); VIS-31…VIS-34 — **09c** (не здесь);
новые — **VIS-70…VIS-72** (первый свободный; `VIS-1…69` заняты — подтверждено grep: `VIS-6[0-9]` максимум 69).

- **VIS-27** — холст 16:9 из токенов. Структурный (09b). `slide.canvas.{w,h,pad}` в `tokens.json`, `w/h = 16/9`
  (допуск 1e-9); в `app.css` слайдовый блок использует только `var(--slide-*)`; `deck.js` вычисляет
  `k = min(vw/w, vh/h)` и применяет `transform: scale(k)`. Нарушение: литерал размера слайда вне `tokens.json`,
  масштаб по одной оси, `--slide-*` вне `app.css`.
- **VIS-28** — кегль слайда ≥ N px на 1920×1080. Структурный + браузерный (стенд). N = `slide.font.min` из
  `tokens.json`; каждое слайдовое правило `font-size` — `var(--slide-*)` со значением ≥ N; (стенд)
  `getComputedStyle` текстовых узлов ≥ N × k. Нарушение: кегль < N или литерал N в тесте.
- **VIS-29** — раскладка на сборке, переполнение не молчит. Структурный + браузерный (стенд). `layout` ∈
  {`title`,`hero`,`columns`,`text`} вычислен в `env/build.py` и лежит в `data/<slug>.json::deck.slides[*].layout`;
  `deck.js` не содержит логики выбора `layout`; (стенд) переполнение > 1080 даёт видимый индикатор. Нарушение:
  `layout` выбран в JS, переполнение обрезано/умолчано.
- **VIS-30** — герой. Структурный (09b). `hero` только при ровно одной фигурной ячейке, `text_chars ≤
  slide.hero.max_text_chars`, aspect > 1,2; кегль текста SVG-героя ≥ N в слоте (`svg_font_px × slot_w / 900 ≥ N`,
  опорная ширина 900 px — ADR 0047 D3; порог слота 1662 px = 24 × 900 / 13). Нарушение: `hero` с двумя фигурами,
  с текстом сверх лимита, квадрат как `hero`, кегль < N.
- **VIS-35** — переключение видов. Структурный + браузерный (стенд) (09b). Кнопка «Слайды ↔ Чтение» + клавиша `P`
  (без перехвата фокуса в полях ввода); переключение без `location.reload`; состояние (слайд, scrollY чтения)
  сохраняется; чтение остаётся статикой — `read.js` импортирует ровно `./render.js`+`./theme.js`, fetch ровно
  `manifest.json`+`data/<slug>.json`, `readStatic: true`, без `kernel`/`server.json`/`▶` (ENV-26/ENV-103/ENV-104 без
  правок); «Вести» не появляются (ENV-20 п. 4/ENV-84 без правок). Нарушение: нет кнопки/клавиши, перезагрузка,
  потеря состояния, правка ENV-26/ENV-84/ENV-104-строк, появление «Вести», новый импорт в `read.js`.
- **VIS-36** — переходы слайд ↔ чтение. Структурный + браузерный (стенд) (09b). Со слайда — в чтение к ячейке
  интерактива слайда (если есть) или первой ячейке слайда (`#cell-<i>`); из чтения — на слайд, содержащий ячейку в
  кадре (scroll-spy по `data-cell`, ближайший по порядку); интерактив/ядро/▶ — только в чтении (на слайдах нет).
  Нарушение: переход в никуда/на другой слайд, интерактив/ядро на слайде.
- **VIS-37** — отсутствие лишнего. Структурный (09b/09c). Нет таймера, заметок ведущего, синхронизации (новых
  `BroadcastChannel`/ключей `localStorage` — существующие `lectorium.*` в presenter/audience/store не наши и не
  трогаются), печати/PDF (`@media print`/`@page`), новых каналов/хранилищ; `env/{presenter,audience}.html`,
  `env/js/{presenter,audience}.js` и их тесты не тронуты. Нарушение: появление любого из перечисленного или правка
  presenter/audience/их тестов.
- **VIS-70** — границы 09b. Структурный. `git diff --name-only START..<закрывающий>` ⊆ «Разрешённые пути»; путей из
  «Не входит» нет. Детекторы списков + синтетической истории (образец `test_VIS07.py::test_inv_vis68_*`).
- **VIS-71** — данные чтения и сборка не задеты. Структурный + контентный. `sum(l['slides']) == 513`,
  `manifest["schema_version"] == 2` и `data["schema_version"] == 2` для всех 24; `deck_slides ==
  len(data['<slug>'].deck.slides)`; `figures/*/manifest.json` не в диффе; строка `env: lessons 24, slides 513` в
  сборке (`built_site.proc.stdout`). Нарушение: изменение числа/схемы чтения, расхождение `deck_slides`, трогание
  фигурного манифеста.
- **VIS-72** — колода только из ячеек (структурная часть VIS-31). Структурный. Каждый `deck.slides[*].cells` —
  подмножество индексов `data.cells`; текст/числа слайда — из `source`/`outputs` существующих ячеек (нет второго
  текста: в `env/` нет файлов с текстом слайдов). Нарушение: индекс вне ячеек, текст слайда вне ноутбука.

## Математическая корректность

Расчёты курса задача не меняет (stats-review). Величины 09b: масштаб `k = min(vw/w, vh/h)` — преобразование
подобия: кегли заданы в px холста, поэтому относительные пропорции и читаемость не зависят от размера окна;
N = `slide.font.min` = 24 px — нижняя граница на холсте 1920×1080. Кегль героя: `svg_font_px × slot_w / 900 ≥ N`
(опорная ширина 900 px — ADR 0047 D3; при слоте 1680 px достаточно 13 px, порог слота 1662 px = 24 × 900 / 13).
`text_chars`/`layout` — детерминированные приближения раскладки (не точный замер текста), проверяемы на синтетике
без браузера. Числа на слайдах — только из выводов ячеек (ENV-3; структурно — VIS-72, контентно — 09c/VIS-31).

## План изменений

1. **Кодер (flash):** `design/tokens.json` (`slide.*`) → `design/build_tokens.py` (`SCHEMA_KEYS` + `--slide-*`) →
   `env/css/app.css` (слайдовый блок до `:root,`) → `env/build.py` (`deck`, `deck_slides`, `_deck_*`/`_layout`/
   `_text_chars`) → `env/js/deck.js` + `env/read.html` (кнопка/скрипт) → `env/README.md` → `tests/test_VIS09b.py`
   → `tests/test_ENV01.py` (4 строки) → `tests/README.md`; `design/build_tokens.py --check` rc 0.
2. **Тестер (flash):** VIS-27…30, VIS-35…37, VIS-70…72 + детекторы (литерал N, layout в JS, новый импорт read.js,
   `@media print`, новый `BroadcastChannel`, синтетические git-границы); регресс быстрого набора (критерий 11);
   `site/build_site.py` rc 0 (в Docker `course-tests` / `.venv-tests`, не нативно); headless — skip без Chrome.
3. **Ревьюер (pro):** PASS по критериям приёмки (не «тесты зелёные»); один коммит `VIS-09b: …`; форман —
   PROGRESS/бэклог (включая передачу отдельной задачи D3.1/D8 из Т.7).
4. **Ручная проверка в Chrome** — по возможности на хосте (в образе Chrome нет); форман отмечает в отчёте.

## Риски и как их снять

| Риск | Снятие |
|---|---|
| **Главный: ENV-98/ENV-103/ENV-104 замораживают импорты/fetch `read.js`** | Т.5: `deck.js` — отдельный модуль, не импортируется из `read.js`; DOM чтения не разрушается; VIS-35/критерий 5 |
| Дословное «deck: null → кнопка отключена» оставляет 09b без демонстрации | Т.1: draft-колода (`deck.draft`), кнопка активна с пометкой; противоречие зафиксировано и разрешено |
| Правка `app.css` ломает VIS-1/2/3, ENV-35/38 | Т.3: `--slide-*` — отдельный блок **до** `:root,`, без цветов; `design/build_tokens.py --check` |
| Правка `env/build.py` меняет все 24 `data/*.json`/манифест | Т.2/Ф.8: `deck`/`deck_slides` аддитивны; `schema_version` 2; `slides`/`env: … 513` не меняются; VIS-71 |
| Случайное трогание `figures/*/manifest.json` → STALE | Т.2: `deck_slides` в `env/manifest.json`, фигурный манифест **не в диффе** (VIS-70/VIS-71) |
| ADR D3.1/D8 | **вынесено отдельной задачей** (Т.7): «ревизия 8» пинят `test_VIS01.py` VIS-22 и `test_VIS09a.py` VIS-25 — их правка в 09b нарушила бы атомарность/границы |
| Числа в D8 ADR без источника → VIS-22 красный | не актуально в 09b (ADR не правится); требование переносится в задачу D3.1/D8 |
| Кегль существующих SVG < N на слайде | VIS-30: герой только aspect > 1.2 и D3-типоразмеры; квадрат не герой; 16 перевыгоняется в 09c |
| Переполнение авторазбивки (437/510) глушится CSS | VIS-29: индикатор, не обрезается/не масштабируется ниже N; draft-пометка |
| Новые зависимости / литералы палитры в `deck.js` | VIS-2 (корпус `env/js/*.js`) + VIS-37 + «нет package.json» |
| Печать/PDF «заодно» | VIS-37: `@media print`/`@page` запрещены |
| «Вести» появляются | `index.js` не меняется; ENV-84/ENV-20 не тронуты; VIS-35/VIS-37 |

## Что НЕ делается

- Разметка `metadata.slideshow` ноутбуков 02/16 и перевыгонка фигур пилотов — **09c**.
- `notes`-ячейки, второй текст слайдов, числа руками, печать/PDF, «Вести»/presenter/audience, ядро/▶ на слайдах.
- Изменения `read.js`/`render.js`/`index.js`/`index.html`, `figures/**`, `site/**`, `course_viz/**`,
  `env/js/{presenter,audience,kernel,widgets,store,notes}.js`, `env/serve.py`.
- Правка ADR (`docs/decisions/**`, в т.ч. 0047/0034) и ре-бейзлайн `test_VIS01.py` VIS-22 / `test_VIS09a.py`
  VIS-25 («ревизия 8» → «ревизия 9») — D3.1/D8 отдельной задачей (Т.7); это НЕ тот ре-бейзлайн, что в круге 2
  (круг 2 добавляет только ключ `slide` в список верхних ключей VIS-3, ревизию не трогает).
- Новые зависимости (npm/pip), сборщики, `package.json`.
- Правка тестов-стражей ENV-20/26/27/45/10/23/06/07/51/34e_b/55/56b/60/68 и VIS-01 (кроме одной строки
  ре-бейзлайна VIS-3, круг 2)/09a/02b/06/07 (кроме 4 строк `ALLOWED_RX`).

## Документация

- `docs/PROGRESS.md` (форман): VIS-09b done — колода `deck`/`deck_slides`, холст 16:9 из токенов `slide.*`,
  типографика 64/44/36/24 (N=24), раскладка `layout` на сборке, вид «Слайды» (draft на авторазбивке) и
  переключение кнопкой/`P`; **открыта отдельная задача: ADR 0047 D8 + ADR 0034 D3.1 + ре-бейзлайн VIS-22/VIS-25**
  (Т.7).
- `IMPROVEMENT-BACKLOG.md` (форман): статус VIS-09b; пометка о решении «draft-колода для auto» и «`deck_slides`
  в `env/manifest.json`, не в фигурном манифесте»; новая задача «VIS-09d: ADR D3.1/D8» (Т.7).
- `tests/README.md` — строка `test_VIS09b.py`.

## Круг 2 (2026-12-19) — ре-бейзлайн VIS-3 под секцию `slide`

### Причина

Круг 1 реализовал Т.3 (`slide` в `design/tokens.json`, `SCHEMA_KEYS += "slide"` в `design/build_tokens.py`).
Замороженный в 09b тест `tests/test_VIS01.py::test_inv_3_vis3_tokens_equal_fixture` (строка **601** на HEAD
`4d855ab`) пинит точный список верхнеуровневых ключей `tokens.json` из 7 элементов; теперь их 8 (`+slide`) —
тест красный: `Left contains one more item: 'slide'`. Это **единственное** падение контура (подтверждено
Docker-прогонами круга 1, `reports/coder-VIS-09b.md` п. 11, 187–195).

### Решение — ре-бейзлайн, не ослабление

`tests/test_VIS01.py` — одна правка: в ожидаемый список верхнеуровневых ключей добавить `'slide'`
(7 → 8, в порядке `SCHEMA_KEYS`). **Не ослабляются** проверки VIS-1/VIS-2/VIS-3:

- палитра/шрифты/значения внутри `test_inv_3_vis3_tokens_equal_fixture` (строки 595–601 на HEAD) — без изменений;
- `test_inv_3_vis3_app_css_palette_unchanged` (30/30/30 пар) — без изменений;
- `test_inv_3_vis3_transfer_is_byte_exact_vs_base` (байт-равенство `app.css` от `:root,`) — без изменений;
- VIS-22 «ревизия 8» (`test_inv_4_vis22_adr_is_accepted_with_decisions`) — без изменений (D3.1/D8 — отдельная
  задача, Т.7).

**Строки для правки в `tests/test_VIS01.py` (HEAD `4d855ab`):**

- строка **601**: `assert list(tokens) == ['version', 'themes', 'color-scheme', 'system', 'figure', 'palette',
  'roles']` → добавить `'slide'` перед `]`;
- строки **590–591** (докстринг): дополнить «верхние ключи tokens.json — ровно 8 = SCHEMA_KEYS (VIS-09b круг 2:
  ре-бейзлайн под секцию `slide`)».

### Разрешённые пути круга 2

К списку «Разрешённые пути» добавлен `^tests/test_VIS01\.py$` (круг 2). Дифф круга 2 ⊆ {`specs/VIS-09b.md`,
`tests/test_VIS01.py`}. `test_VIS01.py` выходит из «Не входит» только для этой одной правки; VIS-22 «ревизия 8»
не меняется, а ре-бейзлайн VIS-22/VIS-25 «ревизия 9» остаётся в отдельной задаче D3.1/D8 (Т.7). Тестер круга 2
обновляет список путей граничного теста VIS-70 (`tests/test_VIS09b.py`), чтобы круг 2 прошёл.

### Инвариант VIS-73 — верхние ключи `tokens.json` = 8 (7 + `slide`)

Структурный + детекторы (мутанты). `design/tokens.json` содержит секцию `slide`; `SCHEMA_KEYS` в
`design/build_tokens.py` — 8 ключей в порядке `version, themes, color-scheme, system, figure, palette, roles,
slide`; тест VIS-3 ожидает тот же упорядоченный список из 8 ключей и по-прежнему сверяет палитру/шрифты/значения
(строки 595–601) и байт-равенство `:root,` (VIS-3). Детекторы:

1. убрать `'slide'` из списка ожиданий → **красный** (в `tokens.json` 8 ключей, список из 7 не равен);
2. добавить в `tokens.json` ещё один верхнеуровневый ключ → **красный** (9 ≠ 8);
3. убрать/ослабить проверку палитры в VIS-3 (например, удалить
   `assert [list(kv) for kv in tokens['themes']['light'].items()] == fx['light']`) → **красный** (детектор
   ослабления теста).

(Структурная часть «в `tokens.json` есть `slide.canvas.*`» уже покрыта VIS-27; VIS-73 добавляет именно
ре-бейзлайн списка верхних ключей и запрет ослабления VIS-3.)

### Тесты тестера после круга 2

`tests/test_VIS01.py`, `tests/test_VIS09b.py`, `tests/test_ENV01.py`, `tests/test_ENV27.py`,
`tests/test_ENV45.py` (Docker `course-tests`, `-m "not slow"`); плюс регресс быстрого набора (критерий 11) и
`design/build_tokens.py --check` rc 0. Ожидается: `test_VIS01.py` зелёный (33 passed), `test_VIS09b.py` зелёный
с обновлённым VIS-70, ENV-27/ENV-45/ENV-01 зелёные без правок.

### Несогласованность с продуктовой спекой (не менять 09a)

`specs/VIS-09.md` (продуктовая, 09a) в факте 3 фиксирует `510` слайдов чтения и строку `env: lessons 24,
slides 510`. Фактически на HEAD `513` (независимо: `site_build/env/manifest.json` — `lessons=24`,
`slides_sum=513`, `deck_slides_sum=513`, `schema=2`; сборка печатает `env: lessons 24, slides 513`). Причина —
VIS-07 добавил 3 markdown-заголовка после базы разведки 09a (HEAD `51f8084`). **Спеку 09a не менять** (её проверяет
VIS-25); расхождение фиксируется здесь, а `510 → 513` в `specs/VIS-09.md` — отдельной задачей, только если
заказчик переутвердит 09a.

### Уточнения спеки по расхождениям кодера (круг 1 → круг 2)

1. **Порядок `<script>`:** `read.js` — последним (ENV-104, `test_ENV26.py:223` `scripts[-1] == "js/read.js"`);
   `deck.js` — **до** `read.js` (исправлено в Т.5 п. 1).
2. **Слайдов чтения — 513** (не 510): VIS-07 добавил 3 markdown-заголовка; исправлено в Т.2/Т.6/VIS-71/критерии 9.
3. **`columns_max` без `BuildError`:** `layout` остаётся `columns`, аддитивное `layout_error: "columns_max"` и
   видимая пометка в виде «Слайды» (21 слайд авторазбивки); исправлено в Т.4 п. 3.
4. **`hero` с неизвестной пропорцией** (нет размеров в манифесте/выводах) — не `hero`; исправлено в Т.4 п. 2.
5. **Repo-режим без `design/`** (ENV-34e_b копирует только `site/`+`env/`+`practice-kit/`): `_slide_limits`
   берёт те же значения по умолчанию; добавлено в Т.6.
6. **`tests/test_VIS05.py` не существует** (в контуре — `test_VIS06.py`, `test_VIS07.py`, `test_VIZ_figures.py`);
   список тестов исправлен (убрано `test_VIS05`).

`specs/VIS-09b.md` уже в белом списке `test_ENV01.py` (`ALLOWED_RX`, строка `^specs/VIS-09b\.md$` — подтверждено
`tests/test_ENV01.py:1013`); новых строк белого списка круг 2 не требует.
