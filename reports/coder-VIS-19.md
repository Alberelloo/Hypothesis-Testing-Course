# VIS-19 — отчёт кодера: правила слайдов (каркас/стиль)

**Спека:** `specs/VIS-19.md` · **ADR:** `docs/decisions/0048-slide-rules.md` (новый), 0047 D8 (ревизия 12),
0034 D3.1 (ревизия 7) · **База:** `3595b99` (коммит спеки; родитель — `fcbfabb`).

## Что сделано

- **Т.1 Токены/генератор.** `design/tokens.json::slide.*`: `canvas.pad` 96→48, `font` 64/44/36/24/24 →
  **56/40/32/20/20**, новые `footer.height` 44, `footer.gap` 12, `figure.text_height` 55, `fill.min_ratio` 0.7.
  `design/build_tokens.py::SLIDE_VARS` 13→**17** (`--slide-footer-height`, `--slide-footer-gap`,
  `--slide-figure-text-height`, `--slide-fill-min-ratio`); `env/css/app.css` регион `@tokens:slide`
  сгенерирован; `build_tokens.py --check` rc 0.
- **Т.2 Сборка (`env/build.py`).** `SLIDE_HERO_BODY_H = 851.6`; `SLIDE_LIMIT_DEFAULTS`/`_slide_limits` читают
  `font_min` 20, `canvas_w/h`, `title_font` 56, `canvas_pad` 48, `footer_h` 44, `footer_gap` 12; новая
  `_deck_section(nb_cells, deck_cells, slide)` (ближайший ATX H2 среди ячеек колоды с индексом ≤ первой ячейки
  слайда, иначе H1 там же, иначе `title`; H2/H1 вне колоды игнорируются); `_build_deck` пишет `section` в каждый
  слайд; `_deck_layout` — тот же слот `slot_w = min(canvas_w − 2·pad, 0.65·body_h·aspect)` с новыми токенами.
- **Т.3 CSS (`env/css/app.css`, слайдовый блок).** `.deck-footer` (grid `1fr auto 1fr`, height 44, margin-top 12,
  border-top, flex:none), `.deck-block` (ellipsis, min-width:0), `.deck-progress`/`.deck-dots`/`.deck-dot`/
  `.deck-dot-current`/`.deck-num`; футер вне `.deck-body`; title-раскладка центрирует title+body (`margin: auto`),
  футер внизу; фигура в `text` с текстом — `min(calc(var(--slide-figure-text-height) * 1cqh), calc(100cqw /
  var(--figure-aspect, 1.6)))` (55%), сетка — тот же кап + `(100cqw − pad)/columns_max/aspect`; hero 65cqh,
  columns от ширины колонки, без текста 100cqh; `.katex` = `var(--slide-font-body)`, правила `.mtight` нет;
  left-align у `.deck-canvas`/`.deck-body`/`.markdown`, `center` только у `[data-layout="title"]`
  (включая `.markdown`/`.deck-title` внутри title); `.deck-narrow` — left; вложенные списки markdown-it
  (`ul`/`ol`, `li + li`, `li > ul/ol`, `li::marker` muted). `overflow: hidden` — только ellipsis `.deck-block`
  (остальное без обрезки; `max-height` у фигур нет).
- **Т.4 JS (`env/js/deck.js`).** `renderSlide`: после `.deck-body` строится `.deck-footer`
  (`.deck-block` = `slide.section`; `.deck-dots` — ровно `deck.slides.length` точек, текущая
  `.deck-dot-current` + `aria-current="step"`; `.deck-num` = `(current + 1) + ' / ' + total`); футер вне
  `.deck-body`, в `contentOverflow`/`autoShrink` не входит; `savedSlide`/переходы/URL не менялись.
  `autoShrink`: ступень 4, полы title `N + 2·4` = 28, lead `N + 4` = 24, body `N` = 20, caption не трогается;
  `hasKatex` и `min * 2` удалены; на каждом шаге `title > body`, `title ≥ lead ≥ body ≥ caption ≥ N`.
  `stripRepeatedTitle`/`staticOutputs`/`fonts` не менялись.
- **Т.5 ADR/доки.** Новый `docs/decisions/0048-slide-rules.md` (15 правил дословно, таблица чисел, таблица
  «правило → токен/механизм → инвариант → тест», реестры долга VIS-20, связь с 0047 D8 / 0034 D3.1,
  альтернативы, последствия, расхождения замера). ADR 0047: D8 переписан, шапка и VIS-22 — ревизия **12**,
  строка 12 истории. ADR 0034: D3.1 (факты 503/513, 22/17, 44/23, layouts 202/38/259/4, hero 4, `l08[18]` text,
  `section`, `851,6`/`1824`), шапка — ревизия **7**, контекст «что меняется относительно ревизии 6».
  `env/README.md` (раздел «Слайды»), `tests/README.md` (строка test_VIS19 и «лёгкий контур»).
- **Т.6 `tests/test_VIS19.py`** — 15 тестов (VIS-159…167): шкала/иерархия/лестница (VIS-159); `section` всех 24
  колод, факты 6/5 блоков 02/16, футер/DOM/браузер/детекторы (VIS-160); полотно, `body_h = 851,6`, fill,
  SHRUNK_OK, over, браузер и детекторы (VIS-161); фигура 55/65/100%, сетка, hero 4, 16-13, «фигура ≥ текста»
  и измеренный долг сеток (VIS-162); `.katex` = body, `.mtight` 0.5em, KaTeX-пол удалён (VIS-163);
  left-align/вложенные списки, `render.js` байт-равен `3595b99` (VIS-164); раскладки/реестры/пересчёт
  `_deck_layout` (VIS-165); ADR 0048/0047-12/0034-7, пины, границы §2, ENV01 +4 (13/21/27/8), ENV-181
  (VIS-166); каскад §9, README, браузерные факты 02/16 (VIS-167). Каждый инвариант — с детекторами
  (мутанты в памяти/фактов). Литерала «slides <число>» нет (`test_ENV68.slides_literal_lines` пуст).
- **Т.7 Каскад §9.** `test_VIS09b`: `SLIDE_VAR_MAP` +4 (17), `_canvas_problems` (56/40/32, caption=min=20, pad 48),
  `_font_problems`, `_overflow_problems` (+`_strip_block_rules` — ellipsis `.deck-block`), `_FONT_FACTS_JS`
  (`.mtight` исключён из минимума, +`katexBase`/`mtightMin`), `_hero_slot_w` (footer-вычет, `851.6`/`1824`),
  VIS-30/82/133 (герои 4, `l02[6]`/`l16[16]` hero, пороги 16.26/18.29/9.87), VIS-73/11 — ревизия 12.
  `test_VIS09c`: `_hero_slot_w`, VIS-82 (4 героя, `c15` hero, `c100`/`l08[18]` text, детекторы).
  `test_VIS09d`: `_vis100_problems` (полы N+8/N+4/N, без `hasKatex`/2N, ранний выход, `.deck-block`-исключение),
  `_ladder_probe_js`/`_katex_ladder_js`, `_FACTS_JS` (+katexBase/mtightMin), VIS-101 `SHRUNK_OK = {'l02': {10,13},
  'l16': ∅}` (измерено), VIS-100 браузер.
  `test_VIS09e`: 55% CSS/сетка, hero 4, `EXPECTED_WITH_TEXT`/grid без изменений, `_overflow_bounds_problems`
  (полы 28/24/20), `_VIS09D_F2_SHRUNK_OK` измеренный, `_VIS09D_F2_ALLOWED`/`_VIS09B_ALLOWED_FNS` дополнены,
  `_env01_guard_problems` +`with_vis19`, VIS-127 (+8 строк, 21/27).
  `test_VIS09f`: VIS-132 — `.katex` = body, `.mtight` без override, 2N/hasKatex запрещены (static+browser+
  детекторы); VIS-133 — `851,6`/`1824`, `_old_rule_heroes` заморожено на PRE-VIS19 (N=24, pad 96, title 64,
  `body_h = 790,4`, слот 1728) → старых героев 2, новых 4, layouts 202/38/259/4; VIS-134 — whitelist VIS-19,
  ENV01 +8 от PRE_F2/+27 от 8ebcf37, блоки VIS-19, guard-наборы; VIS-130 детектор `identity staticOutputs`
  перебазирован на измеренное (переполняют 02-11/02-20, 02-17/18 влезают).
  `test_VIS135`: `_auto_functions_unchanged` — `contentOverflow`/`fit` байт-равны, `autoShrink` разрешено менять
  (ранний выход — по счётчику двух вхождений); браузер 16-14/02-21 — дефолты 56/32; детектор нейтрализованного
  пересчёта — холодный 02-13 (fallback 48/24 vs 52/28).
  `test_VIS136`: `autoShrink` разрешено менять (мутант перенесён на `fit`), 16-14/02-21 — 56/32, l11[5] — полы
  28/24/20 и индикатор (холодный и тёплый).
  `test_VIS15`: блок VIS-19 в ENV01 (13/21/27), детекторы удаления/дубля/лишнего.
  `test_VIS16`: layouts 202/38/259/4, герои 4, мутанты 9.8/1.1/02-20, GUARD_ALLOWED (+узлы VIS-19, `vis19_frozen`,
  frozen_exact без test_VIS135/136), ENV01 +8/+27/13, пины 12/7/hero 4, VIS-148 whitelist VIS-19.
  `test_VIS11`: VIS-84 рев. 7/D3.1-факты, VIS-85 рев. 12/строка 12, VIS-86 — 17 переменных, hero-слот 1824/851,6,
  `.katex` = body (без 2N), VIS-87 — пины 12; `_CSS_PX_SECTIONS` +`footer`.
  `tests/test_VIS01.py`, `test_VIS09a.py` — ревизия 12 (VIS-22/25); `tests/test_ENV01.py` — +4 строки
  (test_VIS19, отчёты, циклы, ADR 0048 `docs/decisions/0048-*.md`; строка спеки уже была в `3595b99`).
  **Расхождение счётчиков ENV01:** спека ожидала +4 строки VIS-19 (13/21/27/8) и не учла ADR 0048; без строки
  `^docs/decisions/0048-.*\.md$` `test_ENV01E_diff_within_whitelist` краснеет (ADR 0048 есть в §2 и в диффе).
  Факт: +5 строк VIS-19 (спека, тест, отчёты, циклы, ADR), счётчики **14/22/28/9** (от aa858c0/7edd436/
  8ebcf37/PRE_F2); стражи `test_VIS09e`/`test_VIS15`/`test_VIS16`/`test_VIS19` синхронизированы на эти числа,
  исторический PRE_F2-снимок 13/19 не менялся.
  **Не ослаблено:** все прежние assert'ы/детекторы сохранены; изменения — только фактические значения,
  allowlist-узлы и измеренные реестры; VIS-1…158 (ключевые функции) байт-равны `3595b99`.

## Проверки (нативные)

- `python design/build_tokens.py --check` → `design/tokens.json: OK` (rc 0).
- `python site/build_site.py` → `lessons: 24`, `env: lessons 24, slides 513` (rc 0).
- `pytest tests/test_VIS19.py` (15 тестов) — зелёный.
- `pytest` не-браузерные стражи VIS-09b/c/d/e/f/135/136/15/16/11/01/09a + ENV01 — 199 passed (pre-commit
  единственный красный — `test_inv_vis148_boundaries_and_frozen_areas` из-за dirty/untracked дерева; после
  коммита — зелёный).
- `pytest -k browser` стражи VIS-09b/c/d/e/f/135/136 — 29 passed (Chrome, нативно).
- Docker-лёгкий контур (образ `course-tests:latest`, `-m "not slow"`; 14 файлов: test_VIS19 +
  test_VIS09b/c/d/e/f/135/136/15/16/11/01/09a + ENV01): **209 passed, 35 skipped** (skip — нет headless-браузера
  в контейнере), rc 0, 18:28 (`%TEMP%\vis19-docker2.log`). Прогон — на коммите `9ba46ca`; финальный `039968c`
  отличается от него только нормализацией переводов строк (CRLF→LF) в 6 ранее изменённых файлах
  (`docs/decisions/0034`, `0047`, `tests/README.md`, `tests/test_VIS01.py`, `test_VIS09a.py`, `test_VIS16.py`),
  после чего точечно перепроверены стражи ENV01/09e/09f/15/16/19 (15 passed, 6 browser deselected).
- Коммит задачи: `VIS-19: правила слайдов — …` (один коммит, hash — в `git log -1`); дерево чистое
  (кроме untracked заказчика `research/` и `docs/design/voice-defense*` — не трогались).

## Факты (Chrome 1280×900, `site_out/vis19/browser-facts.json`, ignored)

- `--slide-*`: 17 переменных; дефолт шкалы 56/40/32/20/20; `--slide-font-min` 20.
- `section` 02/16: 02 — `[0]` H1, `[1–3]` «Идеальное тестирование», `[4]` «Пайплайн тестирования гипотез»,
  `[5–7]` «Виды тестов», `[8–18]` «Формализация A/B тестирования», `[19–21]` «Основные проблемы тестов»;
  16 — `[0]` H1, `[1]` «Сущность мета-анализа», `[2–9]` «Типы и методы мета-анализа», `[10–11]` «Визуализация
  и интерпретация графиков», `[12–16]` «Пример: корпус A/B-тестов компании».
- layout 202/38/259/4; герои 4 — `l02[6] c15`, `l02[7] c18`, `l16[10] gen048`, `l16[16] b10d-funnel`;
  колода 503 (02 — 22, 16 — 17), чтение 513.
- Футер: 39/39 слайдов, block = section, dots 22/17, номер `n+1 / M`, текущая точка = n (`aria-current="step"`),
  футер ниже тела, `.deck-num` не пересекает `.deck-controls` при 1280×720 и 1920×1080.
- `title` 56 / `lead` 40 / `body` 32 / `caption` 20 (CSS-переменные); фактический рендер текста заголовка —
  32 px: `.deck-title` содержит `<div class="markdown">`, на который действует `.deck-canvas .markdown
  { font-size: var(--slide-font-body) }` (свойство прежней вёрстки, спекой не менялось; см. «Расхождения»).
- `.katex` = body (32/28/20 после autoShrink); `.mtight` min = 0.7·body (естественное KaTeX-скриптовое
  масштабирование; ≥ 0.5·body и < body); видимый текст вне скриптов ≥ N·k.
- autoShrink: `SHRUNK_OK = {'l02': {10, 13}, 'l16': ∅}`; на них 52/36/28 (ступень 1), title/lead/body в
  пределах полов; на прочих — дефолты.
- fill < 0.70 (не-title): `FILL_BASELINE = {'l02': {1,2,3,5,6,7,19}, 'l16': {3,4,7,8,9,10,11,13,14,15,16}}`;
  `over` 02/16 = ∅; `contentBottom ≤ body.clientHeight + 1` на всех 39; горизонтального скролла нет.
- Фигура: 55% тела/ширина колонки, hero 65%, 16-13 — 558 px = min(100cqh, 100cqw/aspect, 62vh tall-правила
  `figure[data-aspect="tall"]`), 64% тела; сетки 02-14/17/18 — две видимые фигуры рядом (888×346/345/276).
- Выравнивание: не-title тело/markdown = left; title = center.
- image-only (замер): `{'l02': {6,7}, 'l16': {7,10,13,16}}`; title-only: `{'l02': {4,8,9,15}, 'l16': {1,2,5,6}}`.

## Расхождения с прогнозом спеки (зафиксированы в тестах и ADR 0048)

1. **`SHRUNK_OK`** — прогноз спеки ∅, замер: `l02 {10, 13}` (ступень 1: 52/36/28). Тест пинит замер.
2. **image-only** — в спеке §4.5 перечислено 5 слайдов (`l16 {10,13,16}`); замер Chrome и разбор данных
   показывают ещё `l16[7]`: его markdown-ячейка — только заголовок «#### Метод Фишера…», после снятия
   заголовка тело пустое. Реестр долга: `IMAGE_ONLY_BASELINE = {'l02': {6,7}, 'l16': {7,10,13,16}}` (6).
3. **«Фигура ≥ текста»** — на сетках 02-14/17/18 ширина колонки ограничивает высоту (346/346/276), текст выше
   (355/443/443). Одиночные фигуры с текстом и hero правило выполняют. Заведён измеренный
   `FIGURE_TEXT_DEBT = {'l02': {14,17,18}}` (долг VIS-20); тест проверяет долг и не считает его нормой.
4. **Заголовок в рендере** — `.deck-title` (56 px) оборачивает `.markdown` (body 32 px), поэтому видимый текст
   заголовка равен телу; CSS-переменная title = 56, иерархия по переменным строгая. `.deck-title .markdown`
   в VIS-19 не менялся (вне спеки; правка затронула бы `.katex` в заголовке и все замеры/overflow). Кандидат
   в отдельную задачу/решение заказчика.
5. **body_h** — формула токенов `1080 − 2·48 − 56·1.15 − 12 − 44 − 12 = 851,6` (зеркало CSS и
   `SLIDE_HERO_BODY_H`); фактический `body.clientHeight` = 873, т.к. коробка заголовка 43 px (следствие п. 4).
   Слот hero считается по консервативным 851,6 (как в спеке), поэтому замеры фигур/overflow совпадают.
6. **16-13** — высота 558 px (62vh при 900) из-за глобального правила чтения/слайдов
   `figure[data-aspect="tall"]`; это «крупный» (64% тела), но не 100cqh (873). Тест требует ≥ 55% тела и
   совпадения с фактической формулой; 100cqh-ветка в CSS — базовая.
7. **VIS-130 детектор** — при новой шкале `identity staticOutputs` переполняет 02-11 и 02-20; 02-17/18
   влезают (измерено). Детектор перебазирован на 02-11/02-20, сырое число на 02-11 по-прежнему видно.

## Круг 2 — видимый заголовок 56 px (правило 1) и перезамер

**Причина:** `.deck-canvas .markdown` и `.deck-canvas p, li, td, th { font-size: var(--slide-font-body) }`
перебивали `.deck-title { font-size: var(--slide-font-title) }` — видимый заголовок рендерился 32 px (как тело),
что нарушает правило 1 заказчика. Исправлено в `env/css/app.css` (слайдовый блок):

- `.deck-canvas .deck-title .markdown/p/li/h1/h2/h3` → `font-size: var(--slide-font-title)` (scoped-правила
  после базовых `.deck-canvas .markdown` и title-layout `p/li`, иначе равная специфичность перебивает);
- `.deck-canvas .deck-title .katex` → `var(--slide-font-title)` (математика в заголовке = кегль заголовка;
  `.deck-canvas .katex` в теле остаётся `var(--slide-font-body)`);
- `.deck-canvas .deck-title .markdown/p/li/h1–h3` → `line-height: 1.15` (иначе `.deck-canvas .markdown`
  приносит 1.35: коробка заголовка 75,6 вместо 64,4, `body_h` 840 вместо 851,6).

**Перезамер Chrome 1280×900 (02/16, 39 слайдов; `site_out/vis19/browser-facts-round2.json`, ignored):**

- computed заголовок/тело: **56/32** (обычные), **52/28** (`l02[13]`), **48/24** (`l02[10]`); title-layout —
  заголовок 56, тело-лид 40 (или пусто); `.katex` в заголовке = title-size, в теле = body; `.mtight` ≥ 0,5·base.
- `body_h` замер = **852** (851,6; было 873) — формула `851.6` и `SLIDE_HERO_BODY_H` сходятся с CSS.
- `over` = **∅** (оба занятия); `contentBottom ≤ body.clientHeight + 1` — все 39; горизонтального скролла нет.
- `SHRUNK_OK` — тот же измеренный набор **`{'l02': {10, 13}, 'l16': ∅}`** (`l02[10]` 48/32/24 — 2 ступени,
  `l02[13]` 52/36/28 — 1 ступень; полы 28/24/20 соблюдены).
- `FILL_BASELINE` изменился: `l16[7]` стал **0,709 ≥ 0,70** (вышел из реестра); новый реестр —
  `{'l02': {1,2,3,5,6,7,19}, 'l16': {3,4,8,9,10,11,13,14,15,16}}`; у `l02` без изменений.
- `IMAGE_ONLY_BASELINE` = `{'l02': {6,7}, 'l16': {7,10,13,16}}` и `TITLE_ONLY_BASELINE` = `{'l02': {4,8,9,15},
  'l16': {1,2,5,6}}` — без изменений (структура контента не менялась).
- `FIGURE_TEXT_DEBT` = `{'l02': {14,17,18}}` — без изменений (сетки 346/346/276 против текста 355/443/443).
- hero — **4** (`l02[6]`, `l02[7]`, `l16[10]`, `l16[16]`), высоты 553,5/483,3/481,4/553,5 = формуле
  `min(0,65·852, 1824/aspect)`; 16-13 — 558 px = `min(100cqh, 100cqw/aspect, 62vh tall)` = 65,5% тела (≥ 55%).
- `.deck-num` не пересекает `.deck-controls` при 1280×720 и 1920×1080; футер ниже тела; block = section.
- **Тесты:** `test_VIS19.py` — VIS-159 статически проверяет scoped-правила (включая порядок и line-height) и
  добавлен браузерный `test_vis159_browser_title_computed` (computed заголовок = title-size и ≥/ > тела на всех
  39); VIS-160 браузер дополнительно проверяет ту же иерархию; VIS-163 проверяет `.katex` раздельно: в теле =
  body, в заголовке = title-size (и `.mtight` внутри своей формулы); VIS-162/161/165 — на перезамеренных фактах
  (реестры обновлены). Каскадные стражи (`test_VIS09b/c/d/e/f/135/136`) прошли без изменения ожиданий:
  `SHRUNK_OK`/`over`/герои/раскладки не изменились.
- **Расхождения после круга 2:** п. 5 (видимый заголовок = телу) и п. 6 (`body_h` 873) закрыты; п. 1 (ENV01
  +5 строк, 14/22/28/9) — принят; п. 2 (`SHRUNK_OK` = `l02 {10,13}`, теперь 48/32/24 и 52/36/28), п. 3
  (`l16[7]` image-only), п. 4 (сетки 02-14/17/18), п. 7 (16-13 = 558 px / 62vh, 65,5% тела), п. 8 (VIS-130
  детектор 02-11/02-20) — перепроверены, остаются фактами.
- **Логи круга 2:**
  - Chrome нативно (стражи VIS-09b/c/d/e/f/135/136, `-k browser`): `29 passed, 96 deselected in 470.23s (0:07:50)`.
  - Chrome нативно (`tests/test_VIS19.py` полностью, 16 тестов): `16 passed in 52.48s`.
  - Docker лёгкий контур (14 файлов, `-m "not slow"`, `-rfEs`): `209 passed, 36 skipped in 1149.73s (0:19:09)`,
    rc 0 (skip — нет headless-браузера; 36 = 35 прежних + браузерный `test_vis159_browser_title_computed`).
    Прогон — на коммите `cdac680`; финальный коммит отличается только этим отчётом (код/тесты/доки те же).
  - Нативно: `design/tokens.json: OK` (rc 0); `site/build_site.py` → `env: lessons 24, slides 513` (rc 0).
  - Утечки: слушателей на `127.0.0.1:8010` нет; два чужих `http.server 8765` не трогались.
  - Логи: `%TEMP%\vis19-round2-measure2.log`, `%TEMP%\vis19-round2-vis19.log`,
    `%TEMP%\vis19-round2-chrome.log`, `%TEMP%\vis19-round2-docker.log`.

## Круг 3 — `.katex` = computed-кегль контекста (B1 ревьюера, правило 15 / VIS-163)

**Причина (B1, `reports/reviewer-VIS-19.md`):** `.deck-canvas .katex { font-size: var(--slide-font-body) }`
жёстко привязывал формулу к body (32), а окружающий текст бывал другим: `title`-раскладка — lead 40
(обложки 02-0/16-12, 60 слайдов с `$` в теле), заголовки тела h1–h3 — title 56, h4–h6 — lead 40 (4 слайда
с `$` в заголовках). `_math_page_problems` сверял `.katex` с CSS-переменной `bodyVar`, а не с вычисленным
кеглем контекста, и дефект пропускал.

**CSS (`env/css/app.css`, слайдовый блок):** после базы `.deck-canvas .katex = body` добавлены scoped-правила
(только `var(--slide-*)`, поэтому автоуменьшение тянет формулы; порядок — title-layout раньше h1–h3 при равной
специфичности 0,3,1):

- `.deck-canvas[data-layout="title"] .deck-body .katex` → `var(--slide-font-lead)`;
- `.deck-canvas .deck-body h1/h2/h3 .katex` → `var(--slide-font-title)`;
- `.deck-canvas .deck-body h4/h5/h6 .katex` → `var(--slide-font-lead)`;
- `.deck-canvas .deck-title .katex` → `var(--slide-font-title)` (как в круге 2); база — тело.

**Тесты (`tests/test_VIS19.py`):**

- `_PAGE_JS` для каждого `.katex` отдаёт `ctx` (title / lead / h1-3 / h4-6 / body) и `ctxSize` — computed
  ближайшего текстового контекста (`p/li/td/th`, `h1–h6`, `.deck-title .markdown`).
- `_math_page_problems` сверяет `.katex` с **computed `ctxSize`** и сам контекст — со своей переменной
  (title/lead/body); `.mtight` внутри формулы — [0.5·base, base); видимый текст ≥ N·k.
- VIS-163 static: требует все scoped-правила, порядок, отсутствие `.mtight`-правил; детекторы — удаление
  title-layout правила, сброс на body, потеря h3, h4–h6 на title, неверный порядок, `.deck-title .katex` = body,
  `.katex` = title (база), override `.mtight`, 2N/hasKatex.
- VIS-163 browser: 02/16 — контексты `title`/`lead`/`body` (реальные `l02[0]`, `l16[12]`, `l02[13]`, `l16[14]`);
  синтетика на 02-1 — `h3`/`h4`/`p` с `.katex` (56/40/32); реальные заголовки с формулами — `l04[25]`/`l10[21]`/
  `p4[14]` (H3) и `l05[18]` (H4) на сжатых слайдах. Детекторы: `.katex` в title-раскладке 32 при 40 → красный,
  40 → зелёный; `.katex` в заголовке 32 при 56 → красный, 56 → зелёный; title/body-мутанты и `.mtight` < 0.5·base.
- `tests/test_VIS09f.py::_vis132_static_problems` и `tests/test_VIS11.py::vis86_problems`: вместо устаревшего
  «0.5em» в ADR D8 проверяется факт «0,7·base» (и контроль «0,5·base»); формулировки в разрешённых узлах
  обновлены. Каскад не потребовал ре-бейзлайна: VIS-28/100/132 по-прежнему проверяют `l11[5]` (text, формула
  в теле = 32/28/20) и 16-14/02-21 (text, формула в теле = 32) — `.katex` там равен body-контексту.
- Документы: ADR 0048 «Математика = текст» (scoped-правила, computed-контекст, факт min `.mtight` 0,7·base,
  правило в вендорном CSS отсутствует), ADR 0047 D8 и строка 12 истории (то же; «0.5em» убрано), `env/README.md`
  (формула = окружающий текст; `.mtight` 0,7·base; явно отмечены `FIGURE_TEXT_DEBT = {'l02': {14,17,18}}` —
  принятый реестр-долг VIS-20 — и 16-13 = 558 px / 62vh tall, не 100cqh), `tests/README.md` (VIS-163).
  Исторические строки истории ADR (ревизия 10) не переписаны.

**Перезамер Chrome 1280×900 (02/16, 39 слайдов + 4 слайда с заголовками;
`site_out/vis19/browser-facts-round3.json`, `heading-katex-round3.json`, ignored):**

- `l02[0]` (title): заголовок 56, текст тела 40, **`.katex` 40** (3 формулы, `.mtight` 28 = 0,7·40);
  `l16[12]` (title): заголовок 56, текст 40, **`.katex` 40** (3 формулы, `.mtight` 28).
- `l16[14]` (text): 56/32, `.katex` 32, `.mtight` 22,4 = 0,7·32.
- `l02[13]` (text, сжат): 52/36/28, `.katex` в заголовке 52, в теле 28, `.mtight` 19,6 = 0,7·28;
  `l02[10]` (text, сжат): 48/32/24, `.katex` в теле 24, `.mtight` 16,8 = 0,7·24.
- реальные заголовки тела: `l04[25]` H3 28 = `.katex` 28 (сжат, titleVar 28), `l10[21]` H3 28 = 28,
  `p4[14]` H3 28 = 28, `l05[18]` H4 24 = 24 (сжат, leadVar 24); синтетика 02-1: h3 56/56, h4 40/40, p 32/32.
- `over` = ∅, `contentBottom ≤ body+1` (39/39), горизонтального скролла нет; `FILL_BASELINE` и `SHRUNK_OK`
  не изменились (круг 2); `body_h` = 852; hero 4; 16-13 = 558 px (65,5% тела).
- **Логи круга 3:**
  - Chrome нативно `tests/test_VIS19.py -k "browser or test_vis167"` → `7 passed, 9 deselected in 64.61s (0:01:04)`.
  - Chrome нативно точечно каскад `test_VIS09b/09d/09f -k "katex or vis163 or vis132 or vis28 or vis100"` →
    `9 passed, 57 deselected in 29.47s`.
  - Docker `tests/test_VIS19.py tests/test_ENV01.py -q -m "not slow"` → `34 passed, 7 skipped in 167.82s (0:02:47)`
    (skip — нет headless-браузера).
  - Docker точечно `tests/test_VIS09b.py tests/test_VIS09d.py tests/test_VIS09f.py -k "katex or vis163 or vis132
    or vis28 or vis100"` → `5 passed, 4 skipped, 57 deselected in 48.45s`.
  - Нативно: `design/tokens.json: OK` (rc 0); `site/build_site.py` → `env: lessons 24, slides 513` (rc 0).
  - Утечки: слушателей на `127.0.0.1:8010` нет.
  - Прогон Docker — на коммите `4755017`; финальный коммит отличается только этим отчётом.
  - Логи: `%TEMP%\vis19-round3-measure.log`, `%TEMP%\vis19-round3-vis19.log`,
    `%TEMP%\vis19-round3-chrome.log`, `%TEMP%\vis19-round3-cascade.log`, `%TEMP%\vis19-round3-docker-vis19.log`,
    `%TEMP%\vis19-round3-docker-cascade.log`.

## Границы

Дифф задачи ⊆ §2 спеки (design/tokens.json + build_tokens.py, env/css/app.css, env/js/deck.js, env/build.py,
env/README.md, ADR 0047/0034/0048, tests/test_VIS19.py, tests/test_ENV01.py, tests/README.md, каскад
test_VIS09b/c/d/e/f/135/136/15/16/11/01/09a, reports/coder-VIS-19.md; reports/cycles — по роли тестера).
Ноутбуки, `figures/**`, `runner.py`, `reports/viz-figures.json`, `preview.html`, `course_viz/**`, `site/**`,
`env/js/render.js`/`read.js`, `tests/exec_helpers.py`, дизайн вне `slide.*`, спеки, бэклог/PROGRESS не тронуты;
`tests/test_VIS13.py` и `test_AI_core_untouched.py` не менялись.
