> **Отменено ADR 0061** (P1-06: презентационный слой удалён).

# VIS-02: Типографика — одна пара в странице, коде, SVG и plotly; типоразмеры фигур

## Зачем
Визуальный язык курса (мандат заказчика 2026-12-17, трек VIS) требует одну шрифтовую пару во всех каналах:
страница «Лектория», код, SVG-фигуры и plotly. Сейчас `--font`/`--mono` — системный стек
(`env/css/app.css` стр. 24–25), SVG-подписи рисуются DejaVu Sans (seaborn-стек разрешается в DejaVu,
`reviews/visual-style/adr-0047-facts.md` §3.2), plotly-тема не задаёт семейство вовсе (встроенный
`Open Sans` из `plotly.min.js`). ADR 0047 (утверждён заказчиком 2026-12-18, ревизия 7) фиксирует **вариант A**:
Inter + JetBrains Mono, вендоринг, 4 woff2-сабсета 0,24 МБ. Эта задача ставит шрифтовую пару в трёх каналах
(страница/код/plotly) и **специфицирует** типоразмеры фигур (D3); физическая смена шрифта фигур и перевыгонка
24 манифестов — **VIS-02b** (см. §Границы и §Т.4).

**Граница VIS-02 / VIS-02b (главное решение, обоснование в §Факты разведки, п. Ф.6).** Файлы фигурной части
шрифта (`figures/runner.py` — `SETUP_TEMPLATE`, `figures/rc/matplotlibrc`) входят в `TOOL_FILES`
(`figures/build.py` стр. 37–46) и хешируются в `tool_sha256` 24 манифестов. Их правка в VIS-02 сделала бы все
24 манифеста STALE и покрасила `tests/test_VIS01.py::VIS-23` и быстрый набор до перевыгонки. Поэтому VIS-02
меняет **только не-хешируемую** часть (страница/код/вендоринг/токены/plotly + сами файлы шрифтов как ассеты),
а регистрацию шрифтов в фигурах (`addfont`/`font.family`), типоразмеры в `rc` и перевыгонку оставляет VIS-02b.
TTF-файлы фигур (`figures/fonts/`, не в `TOOL_FILES`) ложатся уже в VIS-02 — это позволяет проверить
инвариант `VIS-5` (`findfont`) здесь же, не трогая хеш инструмента.

## Статус и зависимости
- **Статус:** todo → in progress. **Зависит от** VIS-01 (закрыт), ADR 0047 (утверждён 2026-12-18, ревизия 7:
  D2 = A).
- **База границ диффа:** `31027a8` (закрывающий коммит VIS-01). Дифф задачи замораживается закрывающим
  коммитом VIS-02 (как VIS-01 замораживал `cb98712..31027a8` — см. `tests/test_VIS01.py` стр. 55–59).
- **ADR 0047 не правится** (уже утверждён); `VIS-22` (`tests/test_VIS01.py`) не трогается.

## Границы
**Входит (VIS-02):**
1. Веб-вендоринг: `env/vendor/fonts/` — 8 woff2 (Inter latin/latin-ext/cyrillic/cyrillic-ext,
   JetBrains Mono latin/latin-ext/cyrillic/cyrillic-ext) + файл(ы) лицензии; `env/vendor/vendor.json` — 8+ записей
   (file, version, license, url, sha256). Схема — как у katex/plotly (`env/vendor/vendor.json`).
2. `@font-face` (8 объявлений с `font-weight: 100 900` для Inter и `100 800` для JetBrains Mono, один файл на
   сабсет, `unicode-range`) в `env/css/app.css` **вне трёх блоков палитры** (перед `:root,`), чтобы
   in-place-генератор (`design/build_tokens.py::render_app_css`, стр. 119–144) их не трогал и `VIS-1`/`VIS-3`
   оставались зелёными.
3. `design/tokens.json`: значения `themes.{light,dark}.font` / `.mono` → стек с `"Inter"` / `"JetBrains Mono"`
   первым элементом + системный fallback; `roles.plotly.{light,dark}.font.family` (и, при необходимости,
   `font.size`) — из токенов. Число и имена токенов палитры не меняются (30 имён в каждом блоке); меняются
   только **значения** двух имён `font`, `mono`.
4. `env/js/plotly-theme.js` — регион `@tokens` получает `font.family` (и `font.size`) в `PLOTLY_THEME_LIGHT/DARK`.
5. `figures/fonts/` — 6 TTF (Inter 400/500/600/700, JetBrains Mono 400/700) + лицензии + метаданные
   `figures/fonts/fonts.json` (sha256/размеры/версии). **Не** `manifest.json` — иначе glob
   `figures/*/manifest.json` в `tests/test_VIS01.py` стр. 73 сломает `SLUGS = 24`.
6. Ре-бейзлайнинг `VIS-3` (`tests/test_VIS01.py` + `tests/fixtures/vis-01-app-css-baseline.json`) под новые
   значения `font`/`mono` (28 цветовых пар без изменений, 2 шрифтовые — новые). `VIS-1`, `VIS-2`, `VIS-22`,
   `VIS-23`, `VIS-24` не меняются (хеш инструмента и манифесты не тронуты).
7. `tests/test_VIS02.py` (инварианты `VIS-4`, `VIS-5`, границы), `tests/README.md`, `ALLOWED_RX`
   (`tests/test_ENV01.py`).
8. Спека `specs/VIS-02.md`, отчёты `reports/{coder,tester,reviewer}-VIS-02.md`, `reports/cycles/VIS-02-*.json`.

**Не входит (VIS-02; полный список — тело граничного теста в `tests/test_VIS02.py`):**
- **Файлы хеша инструмента и фигурная регистрация — VIS-02b:** `figures/runner.py` (SETUP_TEMPLATE:
  `font_manager.addfont`, `font.family`), `figures/rc/matplotlibrc` (типоразмеры, `font.family`),
  `figures/style/dark.mplstyle`, `figures/style/light.mplstyle`, `figures/heavy.json`,
  `figures/interact.json`, `figures/timeouts.json`, `tests/exec_helpers.py`, `figures/build.py`,
  `figures/restyle.py`, `figures/restyle_gif.py`, `figures/palette.py`, `figures/fix_dark_svg.py`.
- **Все `figures/<slug>/manifest.json` (24)** и `figures/<slug>/*.{svg,png,gif}`, `numbers.md`,
  `run-outputs.json` — не меняются (ENV-1); перевыгонка — VIS-02b.
- `tests/test_ENV46.py` (читает `DARK_*` из `restyle_gif.py` через `ast.literal_eval` — VIS-02b),
  `tests/test_ENV28.py`, `tests/test_V8.py` (шлюз Liberation Sans — не трогается).
- Ноутбуки (`*.ipynb`), `site/build_site.py`, `env/build.py`, `env/*.html`, `env/css/html-output.css`,
  `env/js/*` кроме `plotly-theme.js`. Ядра 03/07/12/15 и П1–П2. `docs/decisions/0047-*.md` (ADR утверждён —
  не переписывается), ADR 0001…0046, 0034/0036. Новых зависимостей нет.

**Разрешённые пути изменений** (тело граничного теста VIS-02): `env/vendor/fonts/*`,
`env/vendor/vendor.json`, `env/css/app.css`, `env/js/plotly-theme.js`, `design/tokens.json`,
`design/build_tokens.py`, `figures/fonts/*` (без `manifest.json`), `tests/test_VIS02.py`,
`tests/test_VIS01.py`, `tests/fixtures/vis-01-*.json`, `tests/README.md`, `tests/test_ENV01.py`,
`specs/VIS-02.md`, `reports/{coder,tester,reviewer}-VIS-02.md`, `reports/cycles/VIS-02-*.json`;
`IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md` — только форман (учётные файлы DoD).

Точные строки `ALLOWED_RX` для `tests/test_ENV01.py` (кодер добавляет; `^env/`, `^figures/`, `^design/`,
`^tests/test_VIS01\.py$`, `^tests/fixtures/vis-01-.*\.json$`, `^tests/README\.md$`, `^docs/PROGRESS\.md$`,
`^IMPROVEMENT-BACKLOG\.md$` уже есть):
```python
# VIS-02 (типографика A, ADR 0047 D2): вендоринг woff2/ttf, @font-face, --font/--mono, plotly font.*,
# типоразмеры. env/ (vendor.json, vendor/fonts/*, app.css, plotly-theme.js), figures/ (fonts/*), design/
# (tokens.json, build_tokens.py), tests/test_VIS01.py и tests/fixtures/vis-01-*.json покрыты строками выше.
r"^specs/VIS-02\.md$",
r"^tests/test_VIS02\.py$",
r"^reports/(coder|tester|reviewer)-VIS-02\.md$",
r"^reports/cycles/VIS-02-.*\.json$",
```

## Факты разведки (числа — из кода/файлов, с указанием места)
- **Ф.1 `TOOL_FILES`** (`figures/build.py` стр. 37–46): `figures/runner.py`, `figures/restyle.py`,
  `figures/rc/matplotlibrc`, `figures/style/dark.mplstyle`, `figures/heavy.json`,
  `figures/interact.json`, `figures/timeouts.json`, `tests/exec_helpers.py`.
  `figures/fonts/`, `figures/palette.py`, `figures/style/light.mplstyle`, `figures/fix_dark_svg.py`,
  `figures/restyle_gif.py`, `env/**` — **не** в `TOOL_FILES`.
- **Ф.2 Хеш инструмента** (`figures/build.py` стр. 119–128): `tool_sha256 = _env_hashes(занятие)[2]` —
  sha256 по `rel\0sha256(файл)\n` для каждого `TOOL_FILES`. От docker не зависит (`_cache_key`,
  стр. 131–132, дополнительно включает `docker_id`). Значит: правка любого файла из Ф.1 меняет
  `tool_sha256` → 24 манифеста STALE; `tests/test_VIS01.py::test_inv_5_vis23a_manifests_untouched_and_tool_sha`
  (стр. 613–630) сверяет `manifest.tool_sha256 == _env_hashes(занятие)[2]` и байт-равенство манифестов `cb98712`.
- **Ф.3 woff2-сабсеты** (`reviews/visual-style/adr-0047-facts.md` §2.3–2.4, замер 18.12.2026): Google отдаёт
  **один вариативный файл на сабсет** с полным диапазоном весов. Четыре сабсета latin + latin-ext + cyrillic +
  cyrillic-ext = **248 036 Б = 0,24 МБ**; файлов — 8 (4 Inter + 4 JetBrains Mono). Веса по файлу:
  Inter latin 48 368, latin-ext 85 164, cyrillic 18 780, cyrillic-ext 25 988;
  JetBrains Mono latin 40 404, latin-ext 15 196, cyrillic 12 108, cyrillic-ext 2 028.
  `@font-face` обязаны объявлять диапазон `font-weight: 100 900` (Inter) / `100 800` (JetBrains Mono)
  (§2.5). sha256 на 18.12.2026 посчитан только для Inter latin (`7607354F…`, совпал у 400 и 600, §2.2);
  остальные 7 sha256 — вычислить при загрузке (не руками).
- **Ф.4 TTF фигур** (`site_out/style-preview/fonts.json`, есть на диске; источник — GitHub-релизы, не Google):
  Inter 4.1 (rsms/inter) — Regular 411 640 Б / Medium 417 300 Б / SemiBold 419 744 Б / Bold 420 428 Б,
  sha256 `40d692fc…`/`97ad806f…`/`78a843fa…`/`28831609…`;
  JetBrains Mono 2.304 — Regular 273 900 Б / Bold 277 828 Б, sha256 `a0bf60ef…`/`5590990c…`.
  Итого 6 TTF = 2 220 840 Б = 2,118 МиБ, все `cyrillic_ok: true`. Лицензии — SIL OFL 1.1
  (`Inter-LICENSE.txt` sha256 `262481e8…`, `JetBrainsMono-OFL.txt` sha256 `30f0c136…`).
  **Нюанс версий:** woff2 (веб) и TTF (фигуры) — два разных набора файлов из разных источников с разными
  строками версий (Google «Inter v21 / JetBrains Mono v24» vs GitHub «Inter 4.1 / JBM 2.304»). Это нормально:
  matplotlib не читает woff2, браузеру не нужен TTF. В `vendor.json` для woff2 пишется версия Google
  (`21`/`24`), в `figures/fonts/fonts.json` — версия GitHub (`4.1`/`2.304`).
- **Ф.5 Шрифт в образе `course-tests`** (`adr-0047-facts.md` §3.1): в образе только шрифты matplotlib
  (DejaVu/STIX/CM); `findfont('Inter')` и `findfont('JetBrains Mono')` → NOT FOUND **без `addfont`**.
  `MPLCONFIGDIR=figures/rc` ставит `runner.py` стр. 1308; `svg.fonttype: none` (`figures/rc/matplotlibrc`
  стр. 8–9) — текст пишется тегами `<text>`, а не путями (поэтому VIS-6 меряет `font-size` в SVG).
  Текущий стек SVG — `'Arial','DejaVu Sans','Liberation Sans','Bitstream Vera Sans',sans-serif`
  (seaborn), разрешается в DejaVu (§3.2). `test_V8.py` (шлюз Liberation Sans) — отдельный вопрос, не трогается.
- **Ф.6 Типоразмеры D3** (`style-preview.md` §03, «Ключевые числа»): четыре aspect 3,0 / 2,0 / 1,8 / 1,0;
  кегли при width 8,0 in (dpi 72, viewBox 576 px) в колонке 900 px: 8,5 pt → 13,28 px; 9,5 pt → 14,84 px;
  11,5 pt → 17,97 px; `ok_13px=True` для всех четырёх; `MPL_FONT_USED=Inter`, `MPL_FONT_FALLBACK=False`.
  Масштаб `900/576 = 1,5625`, правило кегля: `pt ≥ 13 × viewBox_width_pt / 900`. `TALL_ASPECT = 1,6` —
  в `env/js/render.js` (`data-aspect="tall"`, `app.css` стр. 235–253) — **не меняется** (D3).
- **Ф.7 Кто что сверяет (grep):** `tests/test_VIS01.py` — VIS-23а/б: `tool_sha256`, `TOOL_FILES`,
  байт-равенство 24 манифестов/`build.py`; `tests/test_ENV01.py` — `test_ENV01A_vendor_json` (sha256 каждой
  записи `vendor.json`, `actual == listed`, нет осиротевших файлов), `test_ENV01A_css_js_no_external`
  (нет http/`@import`/`url(http)` в css/js), `test_ENV01A_html_no_external_urls`;
  `tests/test_ENV46.py` — `DARK_*` из `restyle_gif.py` через `ast.literal_eval`; `tests/test_ENV28.py` —
  `DARK_*` из `fix_dark_svg.py` атрибутами; `tests/test_V8.py` — `findfont` Liberation Sans (skip без шрифта);
  `tests/test_ENV21.py::_tool_stale`/`_interact_manifests` — `tool_sha256` и перебор `figures/*/manifest.json`.
- **Ф.8 Вендоринг в бандле:** `test_ENV01A_vendor_json` уже проверяет, что каждый файл `env/vendor/*` (кроме
  `vendor.json`) имеет запись с совпадающим sha256 — значит лицензионные файлы в `env/vendor/fonts/` тоже должны
  получить записи в `vendor.json` (как `highlight.js/LICENSE`, стр. 177–183). `app.css` с `@font-face`
  `url('fonts/…woff2')` (относительный) проходит `test_ENV01A_css_js_no_external`; внешний `https://` — нет.

## Требуемый результат

### Т.1. Веб-вендоринг шрифтов (Inter + JetBrains Mono, woff2)
`env/vendor/fonts/` — 8 файлов (один вариативный woff2 на сабсет):
`Inter-latin.woff2` (100 900), `Inter-latin-ext.woff2`, `Inter-cyrillic.woff2`, `Inter-cyrillic-ext.woff2`,
`JetBrainsMono-latin.woff2` (100 800), `JetBrainsMono-latin-ext.woff2`, `JetBrainsMono-cyrillic.woff2`,
`JetBrainsMono-cyrillic-ext.woff2`; + лицензии OFL (файлы с записями в `vendor.json`).
`env/vendor/vendor.json` — по одной записи на файл (в т.ч. на лицензии): `file`, `version` (Google: `21` / `24`),
`license` (`SIL OFL 1.1`), `url` (gstatic-URL с сабсетом), `sha256` (из фактического файла, не руками).
Итого вес 4 нужных сабсетов ≈ 0,24 МБ (248 036 Б) — в ADR 0047 D2 уже стоит 0,24 МБ (не «≈0,5 МБ»).

### Т.2. `@font-face` и `--font`/`--mono` в `app.css`
В `env/css/app.css` перед блоком `:root,` добавляются 8 объявлений `@font-face`
(`src: url('fonts/Inter-latin.woff2') format('woff2'); font-weight: 100 900; font-display: swap; unicode-range: …`),
по одному на файл; `font-family: 'Inter'` / `'JetBrains Mono'`. Лицензионные/версионные комментарии — сверху.
`design/tokens.json`: `themes.light.font` и `themes.dark.font` → `"Inter", -apple-system, BlinkMacSystemFont,
"Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif`; `themes.*.mono` → `"JetBrains Mono", ui-monospace,
SFMono-Regular, "Cascadia Mono", "Segoe UI Mono", Consolas, monospace`. Дубль «как в системе» (`system` = dark)
меняется автоматически (генератор, `_theme`). `--selection-text: var(--text)` и все прочие токены не меняются.
После `python design/build_tokens.py` три блока палитры получают новые значения `--font`/`--mono`; `@font-face`
(вне блоков) генератор не трогает.

### Т.3. Токены шрифтов и plotly-тема
- `design/tokens.json` — **топ-ключи не добавляются** (`SCHEMA_KEYS` в `build_tokens.py` стр. 42 и
  `list(tokens)`-assert в `tests/test_VIS01.py` стр. 519 остаются без изменений). Шрифтовые имена живут в
  существующих `themes.*.font`/`.mono`; `roles.plotly.{light,dark}` дополняются ключом `font.family`
  (значение — имя токена `font`, резолвится в стек Inter) и, при необходимости, `font.size` (значение кегля
  plotly в px, по ADR D2; это независимо от VIS-6, который про matplotlib-SVG).
- `env/js/plotly-theme.js`: регион `@tokens` (строки 5–54) получает `font: { color: …, family: …, size: … }`.
  `design/build_tokens.py::render_plotly_region` (стр. 179–188) уже строит `font` из `roles.plotly.*` через
  `_nest`/`_js_inline`; если нужен **числовой** `font.size`, генератор дополняется числовой ролью
  (аналог `RESERVED`), иначе размер передаётся строкой. Вне региона файл байт-равен базе.

### Т.4. Типоразмеры фигур (D3) — спецификация и механизм
Фиксируются четыре типоразмера (aspect → базовый кегль, из `style-preview.md` §03; viewBox 576 px, колонка
900 px): широкий 1×3 (3,0) → 8,5 pt (→13,28 px); широкий 1×2 (2,0) → 9,5 pt (→14,84 px); одиночный (1,8) →
9,5 pt; квадрат (1,0) → 11,5 pt (→17,97 px). Правило `font_scale`: базовый pt выбирается так, что
`pt × 900 / viewBox_width_pt ≥ 13`, т.е. `pt ≥ 13 × viewBox_width_pt / 900`. `TALL_ASPECT = 1,6` не меняется.
**Механизм без правки ноутбуков (честно):** `matplotlibrc`/`SETUP_TEMPLATE` задают **один** дефолт
`figure.figsize` + `font.size` (и `font.family` = Inter после `addfont`); он действует на фигуры **без явного
`figsize`** (по инвентарю — 45 ячеек) и на новые. У 193 ячеек `figsize` задан явно → их геометрия не меняется
(ADR D3 «существующие figsize меняются только при касании»). Четыре aspect **не** выводятся одним rc-дефолтом:
выбор «широкий/квадрат» — в коде (`course_viz.fig(kind)`, VIS-03) и в новых фигурах; в VIS-02b перевыгонка
меняет шрифт и кегль (не геометрию) существующих фигур, и `VIS-6` (≥13 px) проверяется после неё.
**Реализация rc/SETUP_TEMPLATE и перевыгонка — VIS-02b** (входят в `TOOL_FILES`).

### Т.5. Ре-бейзлайнинг `VIS-3` под шрифтовую пару
`tests/test_VIS01.py` (VIS-3) и `tests/fixtures/vis-01-app-css-baseline.json` обновляются так, чтобы:
28 цветовых пар (имя, значение) каждого блока остались равными `dace30a`; 2 пары (`font`, `mono`) — новые
значения Inter/JetBrains Mono. Конкретно: фикстура хранит 30/30/30 пар с новыми `font`/`mono`; тесты
`test_inv_3_vis3_*` сверяют цветовые пары с базой и шрифтовые — с ожидаемыми новыми строками;
`test_inv_3_vis3_transfer_is_byte_exact_vs_base` переформулируется: app.css с `:root,` байт-равен `dace30a`
кроме строк `--font:`/`--mono:`. `list(tokens)`-assert (30 имён, топ-ключи) не меняется.
`VIS-1`, `VIS-2`, `VIS-22`, `VIS-23`, `VIS-24` в `tests/test_VIS01.py` **не меняются** (без правок зелёные:
хеш инструмента и манифесты не тронуты; `@font-face` не содержит цветовых литералов и вне скоупа VIS-2;
ADR не правился).

### Т.6. `tests/test_VIS02.py`
Новые тесты на каждый инвариант `VIS-4`, `VIS-5` (§Инварианты) + граничный тест «разрешённые пути»
(дифф `31027a8..<закрывающий коммит VIS-02>` ⊆ «Разрешённые пути», нет ни одного пути из «Не входит»),
по образцу `tests/test_VIS01.py::VIS-24`.

### Т.7. Учётные и документационные файлы
`tests/README.md` — строка `test_VIS02.py` (VIS-4/VIS-5/границы). `ALLOWED_RX` — строки из §Границы.
`docs/PROGRESS.md`, статус бэклога — форман.

## Критерии приёмки
1. `VIS-4`: `python site/build_site.py` зелёная; `tests/test_ENV01A_*` зелёные; в `env/vendor/vendor.json`
   есть запись на каждый файл `env/vendor/fonts/*`, sha256 совпадают, внешних `http(s)://`-ссылок на шрифты в
   `app.css`/`plotly-theme.js` нет.
2. `VIS-5`: `pytest tests/test_VIS02.py` — `findfont` (через `font_manager.addfont` на `figures/fonts/*.ttf`)
   находит `Inter` и `JetBrains Mono` в свежем подпроцессе; без `addfont` — NOT FOUND (отрицательный детектор).
3. Типографика: `python design/build_tokens.py --check` rc=0; `--font`/`--mono` = Inter/JetBrains Mono-стек;
   `plotly-theme.js` регион содержит `family`; `@font-face` — 8 объявлений с диапазонами весов.
4. `VIS-3` ре-бейзлайнен: 28 цветовых пар = базе, `font`/`mono` = новым; `VIS-1`, `VIS-2`, `VIS-22`, `VIS-23`,
   `VIS-24` зелёные без изменения логики (кроме оговорённых правок VIS-3).
5. Границы: `git diff --name-only 31027a8 <VIS-02 close>` ⊆ «Разрешённые пути»; в диффе нет ни одного пути из
   «Не входит» (`figures/runner.py`, `figures/rc/`, `figures/build.py`, `figures/restyle*.py`,
   `figures/<slug>/manifest.json`, `figures/<slug>/*.{svg,png,gif}`, `tests/test_ENV46.py`, `*.ipynb`, …).
6. Быстрый набор зелёный: `python -m pytest tests/ -q -m "not slow" -p no:cacheprovider` (или docker-эквивалент);
   `tool_sha256` и 24 манифеста не изменились (VIS-23а/б).
7. Коммит один, сообщение `VIS-02: …`; `docs/PROGRESS.md`/бэклог — форман.

## Инварианты для тестов
Команда тестера: быстрый набор `python -m pytest tests/ -q -m "not slow" -p no:cacheprovider` (или
`.venv-tests\Scripts\python.exe -m pytest …`); для docker-зависимых — точечно
`docker run --rm -v "<repo>:/work" -w /work course-tests:latest python -m pytest tests/test_VIS02.py -q -p no:cacheprovider`.
Проверки `VIS-4`/`VIS-5` от docker не зависят (шрифты — в репозитории; `findfont` работает и в `.venv-tests`,
и в образе `course-tests`, где `/work` смонтирован).

- **VIS-4** — в бандле нет внешних ссылок на шрифты, файлы — из `vendor.json` с sha256.
  Уровень: структурный + исполняемость (сборка). Момент проверки: **VIS-02**.
  Определение нарушения: (а) в `env/css/app.css`/`env/js/plotly-theme.js` есть `http://`/`https://` или
  `url(...)` на внешний хост; (б) в `env/vendor/fonts/` есть файл без записи в `vendor.json` или sha256 в записи
  ≠ sha256 файла (покрыто также `tests/test_ENV01.py::test_ENV01A_vendor_json`); (в) `@font-face` ссылается на
  отсутствующий файл. Тест: читает `vendor.json`, сверяет sha256; парсит `app.css` на `@font-face` и проверяет,
  что все `src: url(...)` — относительные пути в `env/vendor/fonts/` и каждый есть на диске.
- **VIS-5** — в образе тестов `findfont` находит оба семейства.
  Уровень: исполняемость (подпроцесс). Момент проверки: **VIS-02** (TTF в `figures/fonts/` уже здесь).
  Определение нарушения: подпроцесс (`python -c`) с `from matplotlib import font_manager as fm;
  for f in glob('figures/fonts/*.ttf'): fm.fontManager.addfont(f)`, затем
  `fm.findfont(fm.FontProperties(family='Inter'))` и `… family='JetBrains Mono'` — должны вернуть пути в
  `figures/fonts/`; без `addfont` — NOT FOUND (детектор-отрицание, как `test_V8.py` стр. 172–200). Тест обязан
  вызывать `addfont` **как это сделает `runner.py`** (VIS-02b), а не полагаться на системную установку.
- **VIS-6** — для каждого light-SVG в `figures/` расчётный кегль при ширине колонки ≥ 13 px (по `viewBox` и
  `font-size`). Уровень: контентный. **Момент проверки: после VIS-02b** (полная перевыгонка со шрифтом Inter);
  в VIS-02 **не проверяется** (существующие SVG набраны DejaVu/8,5–11,5 pt и будут красными до перевыгонки;
  новых фигур VIS-02 не добавляет). Определение нарушения: для `figures/<slug>/*-light.svg` разобрать `viewBox`
  (ширина) и наибольший `font-size` в `<text style="…font-size: Npx…">`; `N × 900 / viewBox_width < 13` — нарушение.
  Перенос момента проверки зафиксировать в `IMPROVEMENT-BACKLOG.md` (VIS-02 п. 4) при передаче.
- **VIS-7** — aspect фигур — из списка типоразмеров. Уровень: контентный. **Момент проверки: после VIS-06**
  (пилот 06/07/09, где aspect фигур сверяется со списком {3,0; 2,0; 1,8; 1,0}; измерения aspect — в VIS-05).
  Определение нарушения: `viewBox`-aspect фигуры (ширина/высота) не входит в список типоразмеров D3
  (с допуском, зафиксированным в VIS-05/06); `TALL_ASPECT = 1,6` (высокие) не считается «нарушением типоразмера».

## Математическая корректность
Задача математику курса не меняет (формул/утверждений в материалах не добавляет). Единственная вычислительная
величина — перевод кегля pt → px при рендере в колонку: `px = pt × 900 / viewBox_width_pt`
(`viewBox_width_pt = 8,0 in × 72 = 576` в планшете, масштаб 1,5625). Проверено кодом планшета
(`style-preview.md` §03, `site_out/style-preview/preview-out.txt`): 8,5→13,28; 9,5→14,84; 11,5→17,97;
`ok_13px=True` для всех четырёх aspect. Числа размеров/весов шрифтов — из `adr-0047-facts.md` §2.3–2.4 и
`site_out/style-preview/fonts.json`; sha256 woff2 (кроме Inter latin) вычисляются кодом при загрузке, не руками.

## План изменений
1. Скачать woff2 (8) с Google Fonts современным UA и TTF (6) с GitHub-релизов (Inter 4.1, JBM 2.304) во
   временный каталог вне репозитория; вычислить sha256 всех файлов.
2. Положить файлы: `env/vendor/fonts/*.woff2` + лицензии; `figures/fonts/*.ttf` + лицензии +
   `figures/fonts/fonts.json` (метаданные). Обновить `env/vendor/vendor.json` (8 + лицензии).
3. `design/tokens.json`: новые `font`/`mono` значения + `roles.plotly.*.font.family` (и `font.size`);
   `python design/build_tokens.py` → обновить `app.css` (три блока) и `plotly-theme.js` (регион). Добавить
   `@font-face` в `app.css` перед `:root,`.
4. Ре-бейзлайнинг `VIS-3` (`tests/test_VIS01.py` + фикстура) — только `font`/`mono`.
5. `tests/test_VIS02.py`: `VIS-4`, `VIS-5`, границы. `ALLOWED_RX` в `tests/test_ENV01.py` (§Границы);
   `tests/README.md`.
6. Проверка: `python design/build_tokens.py --check`; `pytest tests/test_VIS02.py tests/test_VIS01.py
   tests/test_ENV01.py tests/test_ENV28.py tests/test_ENV46.py -q`; быстрый набор; `python site/build_site.py`.
7. Коммит один. Форман: `docs/PROGRESS.md`, статус бэклога (в т.ч. перенос `VIS-6` на VIS-02b, `VIS-7` на VIS-06).

## Риски и как их снять
- **STALE-манифесты.** Любая правка файла из `TOOL_FILES` (Ф.1) краснит VIS-23а/б и быстрый набор. VIS-02 их не
  трогает; граничный тест (п. 5) явно запрещает `figures/runner.py`, `figures/rc/`, `figures/build.py`,
  `figures/restyle*.py`, манифесты и файлы фигур.
- **VIS-3 ре-бейзлайнинг.** Изменение `--font`/`--mono` ломает 4 теста VIS-3 (фикстуру и `byte_exact`). Снимается
  явной правкой Т.5; ревьюер сверяет, что 28 цветовых пар не изменились, а поменялись ровно `font`/`mono`.
- **`@font-face` и генератор.** `render_app_css` проходит файл целиком; `@font-face` вне трёх блоков
  сохраняется байт-в-байт. Если `@font-face` случайно попадёт внутрь блока палитры — `VIS-1 --check` красный.
- **Версии шрифтов расходятся** (Google v21/v24 vs GitHub 4.1/2.304) — фиксируется в `vendor.json`/`fonts.json`
  раздельно (Ф.4), чтобы не смешивать источники.
- **Осиротевшие файлы vendor/** — `test_ENV01A_vendor_json` требует запись на каждый файл (включая лицензии);
  пропущенная запись краснит.
- **`figures/fonts/manifest.json` запрещён** (glob `figures/*/manifest.json`). Метаданные — `fonts.json`.
- **VIS-6/VIS-7 переносятся** (VIS-02b/VIS-06): в VIS-02 их тесты не пишутся; передача фиксируется в бэклоге.

## Что НЕ делается
- Регистрация шрифтов в фигурах (`runner.py` `addfont`/`font.family`), типоразмеры в `matplotlibrc`,
  перевыгонка 24 манифестов, перевод `restyle.py`/`restyle_gif.py` на `palette.py`, `TOOL_FILES += palette.py`,
  `tests/test_ENV46.py` на атрибуты модуля — **VIS-02b** (наследует бэклог VIS-02 п. 4 и VIS-01 п. 3).
- Не меняются: ноутбуки, ADR 0047, палитра цветов, `TALL_ASPECT`, тесты ENV-28/46/V8, ядра 03/07/12/15 и П1–П2.
- Типоразмеры не применяются к существующим `figsize` (193 ячейки) — только дефолт для новых фигур и фигур без
  `figsize`; полное применение — VIS-03 (`course_viz`) и VIS-06/08.

## Документация
- `docs/decisions/0047-*.md` — **не правится** (утверждён). `docs/PROGRESS.md` (форман): VIS-02 done —
  вендоринг woff2/ttf, `@font-face`, `--font`/`--mono` = Inter/JBM, plotly font.*, типоразмеры D3
  специфицированы; «регистрация в фигурах, rc-типоразмеры, перевыгонка — VIS-02b». `IMPROVEMENT-BACKLOG.md`
  (форман): статус VIS-02; в VIS-02 п. 3–4 — ссылка «реализация типоразмеров и VIS-6/VIS-7 — VIS-02b/VIS-06».
  `tests/README.md` — `test_VIS02.py`. `ALLOWED_RX` — строки §Границы.

## Открытые вопросы
Решений нет — ADR 0047 утверждён (D2 = A, D3 подтверждён). Открыт только точный `font.size` для plotly
(число по ADR D2; независимо от VIS-6) — фиксируется кодером по ADR, не является блокером спеки.
