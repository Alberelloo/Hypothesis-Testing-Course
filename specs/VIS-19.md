> **Отменено ADR 0061** (P1-06: презентационный слой удалён).

# VIS-19 — Правила слайдов для всех лекций: каркас и стиль

**Статус:** спека архитектора (реализация — VIS-19, после неё VIS-20) · **Дата:** 2026-12-21 ·
**База:** `autonomous-merged`, HEAD `fcbfabb` (дерево чистое; не трогать untracked `research/` и `docs/design/voice-defense*`,
правку заказчика `docs/design/README.md`) · **Основание:** `IMPROVEMENT-BACKLOG.md` VIS-19 (решение заказчика
2026-12-21, 15 правил ниже), ADR 0047 D8 (ревизия 11), ADR 0034 D3.1 (ревизия 6).

Задача — **каркас/стиль для ВСЕХ лекций**, без переписывания текстов. Проверка содержания (пустые/полупустые,
image-only, пункты вместо абзацев, вложенные планы, избыточные подписи, крупные фигуры 02/16) — VIS-20. В VIS-19
проверяем то, что делаем: шкалу, футер, полотно, фигуру, математику, раскладки, измеримую заполненность
и честный реестр долга 02/16.

## 1. Зачем

Заказчик 2026-12-21 сформулировал 15 правил слайдов и «размер текста слишком большой — сделать немного поменьше».
Сегодня (HEAD `fcbfabb`) каркас им не соответствует: шкала 64/44/36/24/24 и поля 96 дают «много места», футера
нет вообще, `.katex` набран кеглем заголовка с костылём «пол title ≥ 2N», фигура в `text`-слайде с текстом
ограничена 30% тела, текст по умолчанию не имеет единого правила выравнивания/иерархии, у слайдов нет
блок-подписи/прогресса/номера. Нужен один каркас для всех 24 занятий и осмысленная проверка на 02/16.

**Правила заказчика (дословно, из бэклога):**

1. Строгая иерархия текста показывается в размере (заголовок не может быть меньше обычного текста на слайде).
2. Слайды не должны содержать сплошной пересказательный текст — он служит опорой для рассказа преподавателя; если на
   слайде текст, это не просто абзац, а список с основными последовательными мыслями или ключевая мысль/определение.
3. Слайды не должны быть пустыми или наполовину пустыми (сверху много, снизу ничего).
4. Если на слайде есть изображение/график, он не должен быть меньше текста — на него основной упор.
5. Все слайды должны быть пронумерованы.
6. Не должно быть ненужных (в виду избыточности/очевидности) подписей.
7. В плане занятий использовать многоуровневые (вложенные) списки.
8. Не бояться разных видов расположения объектов (несколько столбцов и др.).
9. Не должно быть на слайде только картинки: если есть изображение — должен быть и минимальный текст к нему.
10. Все слайды — в формате оксфордских математических презентаций: подпись, в рамках какого блока идёт слайд,
    и точками — сколько слайдов; блок-подпись не обязана дублироваться заголовком сверху.
11. Слайд — почти на полный экран (меньше полей, заголовок выше, тело на всю высоту).
12. Обязательное левое выравнивание текста (в 1 колонке; среднее — только при необходимости).
13. Графики должны хорошо читаться (пример: 16 «корпус A/B-тестов» маленький, хотя он единственный на слайде).
14. Не должно быть отдельно висячих слайдов с одним заголовком; обобщающий слайд — «план» или тезисы.
15. Математические символы должны быть одного размера с текстом (скрипты — естественно меньше).

Пункты 2, 3, 4 (контент), 6, 9, 13, 14 — долг VIS-20; каркас VIS-19 даёт механизм/метрику и **измеримый реестр**,
а не «зелёный тест на неправде». Пункты 1, 5, 7 (рендер), 8, 10, 11, 12, 15 — каркас VIS-19.

## 2. Границы

**Разрешённые пути (реализация VIS-19):**

| Путь | Что можно |
|---|---|
| `specs/VIS-19.md` | эта спека (архитектор) |
| `design/tokens.json` | только `slide.*` |
| `design/build_tokens.py` | только `SLIDE_VARS` (новые `--slide-*`), генератор |
| `env/css/app.css` | сгенерированный регион `@tokens:slide`, слайдовый блок `@slide:begin…@slide:end` |
| `env/js/deck.js` | `renderSlide` (футер), `autoShrink` (ступени/полы), без новой логики раскладки |
| `env/build.py` | только слайд-часть: `_slide_limits`, `_deck_layout`, `_build_deck`, новый `_deck_section`, константы hero |
| `env/README.md` | раздел «Слайд» |
| `docs/decisions/0047-visual-language.md` | D8 (ревизия 12) и история ревизий |
| `docs/decisions/0034-lecture-environment.md` | D3.1 (ревизия 7) и история ревизий |
| `docs/decisions/0048-slide-rules.md` | новый ADR «Слайды: правила оформления» |
| `tests/test_VIS19.py` | новый тест (VIS-159…167) |
| `tests/test_ENV01.py` | `ALLOWED_RX` +4 строки блока VIS-19 |
| `tests/README.md` | строка test_VIS19 и «лёгкий контур» |
| `tests/test_VIS09b.py`, `test_VIS09c.py`, `test_VIS09d.py`, `test_VIS09e.py`, `test_VIS09f.py`, `test_VIS135.py`, `test_VIS136.py`, `test_VIS15.py`, `test_VIS16.py`, `test_VIS11.py`, `test_VIS01.py`, `test_VIS09a.py` | только ре-бейзлайн по списку §9 (инварианты не ослаблять) |
| `reports/coder-VIS-19.md`, `reports/tester-VIS-19.md`, `reports/reviewer-VIS-19.md`, `reports/cycles/VIS-19-*.json` | отчёты/циклы |

**Не входит:** ноутбуки и контент 02/16 (VIS-20), `figures/**`, `figures/runner.py`, `reports/viz-figures.json`,
`figures/viz/preview.html`, `course_viz/**`, `site/**`, `env/js/render.js`, `env/js/read.js`, `env/build_site.py`,
`design` вне `slide.*`, `tests/exec_helpers.py`, агрегаторы/иные тесты, бэклог/PROGRESS, VIS-17/18/20,
тема/палитра, Docker-образ, зависимости. Не менять исторические факты в ADR (только добавлять новые/помечать
старые как исторические).

## 3. Факты разведки (проверено на `fcbfabb`)

- `design/tokens.json` 174–196: `slide.canvas` 1920×1080, pad 96, min_width 1280; `slide.font` title 64, lead 44,
  body 36, caption 24, min 24; hero max_text_chars 280, min_aspect 1.2; layout columns_max 2, measure_chars 70.
- `design/build_tokens.py` 50–64, 155–168: `SLIDE_VARS` — 13 переменных `--slide-*`; регион `@tokens:slide`
  генерируется в `env/css/app.css`; `--check` сверяет байты.
- `env/css/app.css` 82–100: 13 `--slide-*`; 145–159 `.deck-canvas` (flex column, pad, text-align:left, font body);
  160–169 `.deck-title`; 170–178 `.deck-body` (container-type:size, flex:1); 216 `.katex` = title;
  217–228 `title`-раскладка центрирует; 232–237 `columns` — grid 2 колонки; 257–267 hero 65cqh, columns — от ширины
  колонки; 268–273 `text` + `.deck-body-with-text` — **30cqh**; 274–288 сетка 2 фигур (тоже 30cqh); 289–300
  `.deck-overflow`; 328–345 `.deck-controls` фиксированы справа-снизу.
- `env/js/deck.js`: `buildLayer` 77–121; `staticOutputs` 130–142; `stripRepeatedTitle` 176–192;
  `groupSlideFigures` 196–213; `contentOverflow` 255–262; `autoShrink` 270–295 (ступень 4 px, `SHRINK_VARS` =
  title/lead/body, пол `N`, на слайдах с `.katex` пол title `2N`); `renderSlide` 297–361 (title → body → stage;
  футера нет); `fit` 364–378; `savedSlide` 67/411.
- `env/build.py`: `_atx_heading` 500–509; `_deck_slide_title` 525–547 (ATX → bold-лид → предшествующий ATX
  H2–H4 в окне 8 → «Слайд N+1»); `SLIDE_FIG_VB = 900`, `SLIDE_HERO_HEIGHT_FRAC = 0.65`,
  `SLIDE_HERO_BODY_H = 790.4` (висячий литерал-зеркало CSS); `_slide_limits` 598–625; `_deck_layout` 800–823;
  `_build_deck` 859–889 — ключи слайда: `n, layout, cells, title, figures, text_chars, fragments`
  (+ `layout_error`), поля `section` **нет**.
- Данные `site_build/env/data/l02.json`, `l16.json` (HEAD): 02 — 22 слайда, 16 — 17; всего 503; чтение 513;
  layout 202 title / 38 columns / 261 text / 2 hero; герои `l02[7]` (`c18`) и `l16[10]` (`gen048`);
  `l02[6]` (`c15`) — text (17 знаков = только заголовок), `l16[16]` (`b10d-funnel`) — text (0 знаков);
  `l02[20]` (`c100`) — text (277 знаков); `l08[18]` — text; 2-фигурные `l02[14,17,18]`.
- Пустые title-слайды 02/16: `l02 {4,8,9,15}`, `l16 {1,2,5,6}` (8); у них `text_chars` = длина заголовка
  (29/29/11/23 и 21/26/25/18). Обложки `l02[0]`/`l16[0]` — title-layout с содержательным текстом (504/458).
- Image-only тело (после снятия заголовка): `l02[6]`, `l02[7]`, `l16[10]`, `l16[13]`, `l16[16]`.
- Шкала на экране 1280×720: `k = min(1280/1920, 720/1080) = 0.6667`; при 64/44/36/24/24 это 42.7/29.3/24/16/16 px;
  min 16 px. Фигурный минимум VIS-16 — 13.0 px в колонке 900 px (не меняется).
- ADR 0047 D8 (185–221, ревизия 11): 13 переменных, slot `min(1728, 0,65·790,4·aspect)`, KaTeX-пол `title ≥ 2N`
  только на `.katex`, `.mtight` 0.5em. ADR 0034 D3.1 (75–98, ревизия 6): 503/22/17, 44/23, hero 2, layouts 202/38/261/2.
- Стражи, которые уже пинят старые значения: `tests/test_VIS09b.py` (`_canvas_problems` 64/44/36, `_font_problems`,
  `_hero_slot_w` 790.4/1728, VIS-28/30, VIS-73/11), `test_VIS09c.py` (VIS-82, `_hero_slot_w`), `test_VIS09d.py`
  (VIS-100 пол 2N, SHRUNK_OK, браузерные кегли), `test_VIS09e.py` (30cqh, EXPECTED_WITH_TEXT/GRID, hero 2, VIS-127,
  `_env01_guard_problems`), `test_VIS09f.py` (VIS-132/133, layouts/heroes, VIS-134/150, guard-множества),
  `test_VIS135.py`/`test_VIS136.py` (браузерные 64/36, 60/32, autoShrink/contentOverflow/fit байт-равны),
  `test_VIS15.py`/`test_VIS16.py` (ALLOWED_RX +4, VIS-147/148/150, ENV01-счётчики), `test_VIS11.py` (rev 6/11, D8),
  `test_VIS01.py`/`test_VIS09a.py` (rev 11), `test_ENV01.py` (ALLOWED_RX).

## 4. Решения по числам (единый источник — `design/tokens.json::slide.*`)

### 4.1 Шкала и иерархия

| Токен | Было | Стало | 1280×720 (k=0.6667) |
|---|---:|---:|---:|
| `font.title` | 64 | **56** | 37.3 px |
| `font.lead` | 44 | **40** | 26.7 px |
| `font.body` | 36 | **32** | 21.3 px |
| `font.caption` | 24 | **20** | 13.3 px |
| `font.min` | 24 | **20** | 13.3 px |

- `title > lead > body ≥ caption ≥ min`, `title > body` строго; `caption = min = N = 20` сохраняет прежний инвариант
  VIS-27 «N = caption» и даёт 13.3 px на 1280×720 (≥ 13 px). `title/body = 1.75` — прежняя пропорция.
- `pad` **96 → 48**; `canvas` 1920×1080 (16:9) и `min_width` 1280 не меняются.
- Новые токены: `footer.height: 44`, `footer.gap: 12` (px), `figure.text_height: 55` (число cqh),
  `fill.min_ratio: 0.7` (доля). Итог: **17** переменных `--slide-*` (было 13): добавляются
  `--slide-footer-height: 44px`, `--slide-footer-gap: 12px`, `--slide-figure-text-height: 55`,
  `--slide-fill-min-ratio: 0.7`. `hero.max_text_chars 280`, `hero.min_aspect 1.2`, `layout.columns_max 2`,
  `layout.measure_chars 70` не меняются.
- `design/build_tokens.py` генерирует все 17; `env/build.py::_slide_limits` читает `font_min`, `canvas_w`,
  `canvas_h`, `title_font`, `canvas_pad`, `footer_h`, `footer_gap`; значения по умолчанию совпадают с токенами.
- **Автокегль (VIS-100):** ступень 4 px, уменьшаются только `--slide-font-title/lead/body`; полы:
  title `N + 2·SHRINK_STEP` = 28, lead `N + SHRINK_STEP` = 24, body `N` = 20; caption (20) не уменьшается.
  На каждом шаге `title > body`, `title ≥ lead ≥ body ≥ caption ≥ N`. KaTeX-пол `2N` и `hasKatex` **удаляются**.

### 4.2 Футер, полотно, полный экран

- `.deck-canvas`: padding 48, flex column, text-align left; `.deck-title` (56, line-height 1.15, margin-bottom 12);
  `.deck-body` flex:1; `.deck-footer` flex:none, height 44, margin-top 12 (gap), border-top 1px `var(--border)`.
- `body_h` (зеркало CSS для hero) = `1080 − 2·48 − 56·1.15 − 12 − 44 − 12 = 851.6`. В `env/build.py`:
  `SLIDE_HERO_BODY_H = 851.6` (было 790.4), `SLIDE_HERO_HEIGHT_FRAC = 0.65` без изменений; тесты сверяют
  константу с формулой токенов, а не с литералом.
- **Футер (в DOM каждого слайда, включая `title`):**
  ```
  .deck-footer
    .deck-block            — section (block-label), не пустой
    .deck-progress
      .deck-dots           — ровно M `.deck-dot`; текущая — `.deck-dot-current` + aria-current="step"
      .deck-num            — текст «N / M» (N = current+1, M = deck.slides.length)
  ```
  Футер собирается в `renderSlide()` каждый раз после `.deck-body`; M — число слайдов колоды (02 — 22, 16 — 17).
  `savedSlide`, `showSlide`, URL/история не меняются. Футер вне `.deck-body`: в `contentOverflow`/`autoShrink`
  не входит; высота/отступ зарезервированы flex-ом.
- **Раскладка футера:** `.deck-footer` — grid `1fr auto 1fr`: `.deck-block` слева (ellipsis, `min-width:0`),
  `.deck-progress` по центру (точки + номер рядом), правая колонка пустая. Причина: `.deck-controls` остаются
  фиксированными справа-снизу и не должны перекрывать номер; тест проверяет непересечение `.deck-num`
  и `.deck-controls` при 1280×720 и 1920×1080. `title`-раскладка центрирует title+body (margin auto), футер
  остаётся внизу; `text-align:center` только у `[data-layout="title"]` (см. 4.4).
- **Block-label (`section`):** новое поле `section` у каждого слайда в `data/<slug>.json::deck.slides[*]`.
  Источник — существующий текст ноутбука (нового текста нет): ближайший ATX **H2** в ячейках, входящих
  в колоду, с индексом ≤ первой ячейки слайда (собственный H2 слайда считается); если H2 нет — ближайший
  H1 там же; иначе — `title` слайда. H3–H6 — заголовки слайдов/подпунктов, блоком не являются. H2/H1
  из ячеек, не входящих в колоду (например, «Конец первой пары» в 02), не учитываются. Функция `_deck_section`
  в `env/build.py`; `_build_deck` пишет `section` в каждый элемент `slides`.
  Факт 02: `[0]` «02. Введение в тестирование гипотез и дизайн A/B» (H1), `[1–3]` «Идеальное тестирование»,
  `[4]` «Пайплайн тестирования гипотез», `[5–7]` «Виды тестов», `[8–18]` «Формализация A/B тестирования»,
  `[19–21]` «Основные проблемы тестов». Факт 16: `[0]` «16. Мета-анализ A/B-тестов» (H1), `[1]` «Сущность
  мета-анализа», `[2–9]` «Типы и методы мета-анализа», `[10–11]` «Визуализация и интерпретация графиков»,
  `[12–16]` «Пример: корпус A/B-тестов компании». На слайде-разделителе/обложке `section` может совпадать
  с `title` — это не «дубль заголовка сверху»; JS не добавляет блок-подпись в `.deck-title`/`.deck-body`.
- Точки: размер/зазор — в em от caption, цвета `var(--border)`/`var(--text)`/`var(--muted)`; фон — `var(--bg)`;
  новых цветов нет. Количество точек = число слайдов (не «сколько осталось»); номер — 1-based.
- Футер есть на всех слайдах всех колод (включая `title`, `hero`, `columns`, `text`).

### 4.3 Фигура доминирует (правила 4/13)

- `text`-слайд с текстом (`.deck-body-with-text`): высота изображения
  `min(calc(var(--slide-figure-text-height) * 1cqh), calc(100cqw / var(--figure-aspect, 1.6)))` = **55% тела**
  (было 30% — 268–273). То же для сетки двух фигур одной code-ячейки, но дополнительно ограничение шириной
  колонки: `min(calc(var(--slide-figure-text-height) * 1cqh), calc((100cqw - var(--slide-canvas-pad)) /
  var(--slide-layout-columns-max) / var(--figure-aspect, 1.6)))`. Без `max-height`, без обрезки, фигуры
  не масштабируются `autoShrink`.
- `hero` — 65cqh (как было) и формула слота ниже; `columns` — высота от ширины колонки (как было);
  однофигурный `text`-слайд без текста — `min(100cqh, 100cqw/aspect)` (как было; 16-13 остаётся крупным).
- «Фигура не меньше текста» на 02/16: высота блока фигуры (изображения/сетки) ≥ высоты текстового блока
  `.deck-cell` в том же теле; для одиночной фигуры с текстом — ≥ 55% `body_h` (если не ограничена шириной
  `100cqw/aspect`); `hero` — по 65% (или шириной); сетка — по высоте колонки. Замер браузером (§6 VIS-162).
- **Hero при N=20.** `layout == hero` ⟺ 1 фигурная ячейка, 1 изображение, `text_chars ≤ 280`, `aspect > 1.2`,
  кегль SVG в слоте `min_font · slot_w / 900 ≥ 20`, где `slot_w = min(1824, 0,65·851,6·aspect)`
  (было `min(1728, 0,65·790,4·aspect)`; `N` 24→20). Факты пересчёта (data HEAD, `_deck_layout` с новыми
  токенами; тестер подтверждает сборкой):
  | Слайд | id | kind | aspect | min_font | slot_w | min_font·slot_w/900 | было → стало |
  |---|---|---|---:|---:|---:|---:|---|
  | `l02[6]` | `c15` | text→**hero** | 2.9834 | 13.026 | 1651.4 | 23.90 | text → hero |
  | `l02[7]` | `c18` | hero | 3.7744 | 13.026 | 1824.0 | 26.40 | hero |
  | `l16[10]` | `gen048` | hero | 3.7892 | 13.026 | 1824.0 | 26.40 | hero |
  | `l16[16]` | `b10d-funnel` | text→**hero** | 2.5351 | 13.026 | 1403.3 | 20.31 | text → hero |
  | `l02[20]` | `c100` | text | 2.2863 | 13.026 | 1265.6 | 18.32 | text (не hero) |
  | `l08[18]` | `IVjyDivJnJeg` | text | 1.7769 | 13.026 | 983.6 | 14.24 | text (не hero) |
  `text_chars` 02/16 и `figures` не меняются; порог `min_font` при aspect 2.0 — 16.26, при 1.778 — 18.28,
  при 4.0 — 9.87. **Итог:** layouts 202 title / 38 columns / 259 text / **4 hero** (было 202/38/261/2);
  герои `l02[6]`, `l02[7]`, `l16[10]`, `l16[16]`; 02 — 22, 16 — 17, всего 503, чтение 513. `l02[6]` и `l16[16]`
  — image-only (реестр VIS-165), VIS-20 добавит к ним текст (тогда layout может измениться — VIS-20 обновит факты).
- **Порог N и читаемость:** `N=20` в px холста; на 1280×720 — 13.3 px; фигурный минимум 13.0 px (VIS-16) не
  меняется. `hero.min_aspect`, `hero.max_text_chars`, `SLIDE_FIG_VB=900`, `0.65` не меняются.

### 4.4 Математика = текст (правило 15)

- `.deck-canvas .katex { font-size: var(--slide-font-body); }` (было `var(--slide-font-title)`).
  Скрипты KaTeX — естественные `.mtight` 0.5em от `.katex` (в вендорном `katex.min.css`); **правило для
  `.mtight` в `env/css/app.css` не добавляется** (никаких переопределений).
- KaTeX-пол `title ≥ 2N`, `hasKatex` и ветка `min * 2` в `autoShrink` **удаляются**; VIS-28/132 пересматриваются:
  - VIS-28 (static): все `font-size` слайдового блока — `var(--slide-*)` и ≥ N; `--slide-font-*` из токенов;
  - VIS-28 (browser): минимальный computed кегль **видимого текста вне математических скриптов** ≥ N·k;
    `.mtight`/`.katex-mathml`/`.vlist-s`/`.strut` исключаются из минимума; отдельно проверяется, что
    скрипты `.mtight` ≥ 0.5·(computed `.katex`) и < `.katex`, а `.katex` == computed `body`;
  - VIS-132: «.katex base = body; скрипты естественно 0.5em; пола title ≥ 2N нет»; старые тесты
    переименовываются по смыслу (ID VIS-132 сохраняется), детекторы: `.katex` = title, `.mtight` override,
    `hasKatex`/2N → красные.
- Статические размеры на 1280×720: body 21.3 px, скрипты ≈ 10.7 px (0.5·body) — это осознанное исключение
  для скриптов; базовый текст формулы равен обычному тексту (21.3 px).

### 4.5 «Не пустой / не полупустой» — измеримая метрика (правило 3)

- В браузере для слайдов `layout ∈ {text, hero, columns}`:
  `fill = (max_i(child_i.offsetTop + child_i.offsetHeight) − min_i(child_i.offsetTop)) / body.clientHeight`,
  дети — непустые `.deck-cell` в `.deck-body`; пустой `body` → fill=0. Порог `fill.min_ratio = 0.70`
  (≤ 30% пустой высоты). `layout=title` в fill не входит: это явная центрированная раскладка (правило 12);
  пустые title-слайды отдельно — VIS-165 (реестр, правило 14).
- В `tests/test_VIS19.py` — **измеренный** `FILL_BASELINE` (словарь slug → set номеров слайдов) на момент VIS-19:
  заполняется тестером по фактическому замеру 02/16 (числа в спеку не выдумываются). Инвариант: множество
  нарушений (`fill < 0.70`) ⊆ `FILL_BASELINE`; новых нарушений нет. `FILL_BASELINE` — долг контента,
  VIS-20 обязан привести его к пустому; до VIS-20 слайды из реестра не считаются «исправленными».
- В том же тесте — измеренный `SHRUNK_OK` (02/16): множество слайдов, где `--slide-font-body` < дефолта
  (сработал `autoShrink`). Прогноз по геометрии: пусто (при 32 px и 55% фигуры 02/16 влезают); тест пинит
  **фактический** замер, не прогноз; `over` (`.deck-overflow`) на 02/16 = ∅; `contentBottom ≤ body.clientHeight+1`.
- Реестры контента 02/16 (факты data HEAD, фиксируются тестом и остаются до VIS-20):
  `TITLE_ONLY_BASELINE = {'l02': {4, 8, 9, 15}, 'l16': {1, 2, 5, 6}}` (8 пустых разделителей; обложки не входят);
  `IMAGE_ONLY_BASELINE = {'l02': {6, 7}, 'l16': {10, 13, 16}}` (5 слайдов, тело без текста после снятия
  заголовка: «Цель тестирования», hero-слайды и `b10d-*`). Новые пустые/image-only слайды запрещены;
  VIS-20 обнуляет оба реестра. `TITLE_ONLY_BASELINE` и `IMAGE_ONLY_BASELINE` — не «разрешённое оформление»,
  а зафиксированный долг; в ADR 0048 это сказано прямо.

### 4.6 Выравнивание и вложенные списки

- `.deck-canvas` и `.deck-body` — `text-align: left`; только `[data-layout="title"]` (и его `.deck-title`/
  `.deck-body`) — `center`; в блоке `@slide` нет других `text-align: center/right`. `.deck-footer` — свой
  grid-футер, `text-align:left`.
- Вложенные списки: markdown-it (`env/js/render.js::makeMarkdown`) уже рендерит `<ul>/<ol>` вложенно; каркас
  добавляет в слайдовый блок CSS: `.deck-canvas .markdown ul/ol` (margin, padding-left), `li + li`,
  `li > ul, li > ol` (вложенный отступ/зазор), `li::marker { color: var(--muted) }`. JS не «сплющивает»
  списки; `renderMarkdown` не меняется. Правило 7 — для планов VIS-20, каркас даёт отображение.

### 4.7 Раскладки

- Набор `layout` остаётся `{title, hero, columns, text}`; новый `plan` **не вводится** (висячие разделители —
  контент VIS-20; каркас даёт реестр `TITLE_ONLY_BASELINE` и шаблон обычного текстового слайда со списком).
- `columns` — grid 2 колонки (`columns_max`), элементы — текст и/или фигуры; 2 фигуры одной code-ячейки —
  `.deck-figure-grid` (только `text`); `layout_error` для > `columns_max` не меняется; JS раскладку не выбирает.
- `title` — только явный шаблон (обложка/разделитель/план-заглушка до VIS-20); центрирование разрешено только здесь.

## 5. Требуемый результат (Т.1–Т.9)

- **Т.1. Токены и генератор.** В `design/tokens.json` `slide.*` — значения §4.1; `design/build_tokens.py`
  `SLIDE_VARS` +4 (17 переменных) с именами/единицами §4.1; `python design/build_tokens.py --check` = 0;
  `env/css/app.css` регион `@tokens:slide` — сгенерирован, не править руками; `:root,` и палитра не сдвигаются
  (VIS-3/ENV-35/38).
- **Т.2. Сборка.** `env/build.py`: `SLIDE_LIMIT_DEFAULTS`/`_slide_limits` — новые токены и дефолты
  (font_min 20, title 56, canvas_pad 48, footer 44/12); `SLIDE_HERO_BODY_H = 851.6`, формула hero §4.3;
  `_deck_section` и поле `section` в каждом слайде `_build_deck`; старые `_deck_slide_title`/`_deck_layout`
  (правила title/columns/text, «одно изображение», `text_chars`) сохраняются. `section` — подстрока
  существующего source/title; второго текста нет.
- **Т.3. CSS.** В слайдовом блоке: полотно/заголовок/футер §4.2; масштаб фигур §4.3; `.katex` = body и никаких
  `.mtight`-правил §4.4; left-align и вложенные списки §4.6; без `overflow:hidden/clip` и `max-height` у фигур;
  все `font-size` — `var(--slide-*)`; футер с точками/номером; футер не перекрывает тело, `.deck-num` не
  пересекается с `.deck-controls`; `title`-раскладка центрирует title+body при футере внизу.
- **Т.4. JS.** `renderSlide`: `.deck-footer` (§4.2) на каждом слайде, пересборка при каждом рендере;
  `autoShrink`: полы §4.1, без `hasKatex`/`2N`; `SHRINK_STEP=4`, caption не уменьшается; `contentOverflow`,
  `fit`, `savedSlide`, переходы/URL — без изменений; в `autoShrink` нет фигур; JS не выбирает `layout`.
- **Т.5. ADR.** Новый `docs/decisions/0048-slide-rules.md` (заголовок, статус «принято 2026-12-21», 15 правил
  заказчика дословно/с сохранением смысла, таблица чисел §4, соответствие правил → токены → инварианты → тесты,
  что каркас/что VIS-20, реестры долга, связь с ADR 0047 D8 и ADR 0034 D3.1, альтернативы/последствия).
  ADR 0047 D8 — ревизия **12**: 17 переменных, шкала 56/40/32/20/20, pad 48, footer 44/12, figure 55,
  fill 0.7, hero slot `min(1824, 0,65·851,6·aspect)`/N=20/4 героя, `.katex` = body, KaTeX-пол удалён, скрипты
  0.5em, autoShrink-полы, left-align/футер; история ревизий +строка 12. ADR 0034 D3.1 — ревизия **7**:
  факты 503/513/22/17/44/23, layouts 202/38/259/4, hero 4 (`l02[6]`, `l02[7]`, `l16[10]`, `l16[16]`),
  `l08[18]` text, «hero в корпусе 4», формула/константы; старые факты — как исторические.
- **Т.6. Тесты.** Новый `tests/test_VIS19.py` (VIS-159…167) — структурные/данные/браузерные/детекторы §6;
  тест не содержит литерала «slides <число>» (ENV-181); `tests/test_ENV01.py` — +4 строки ALLOWED_RX
  (`specs/VIS-19.md`, `tests/test_VIS19.py`, `reports/(coder|tester|reviewer)-VIS-19.md`,
  `reports/cycles/VIS-19-.*\.json$`) в конец; cascade §9.
- **Т.7. Ре-бейзлайн каскада.** §9, точно; старые инварианты не удалять и не ослаблять; детекторы сохраняются
  (мутанты красные).
- **Т.8. Документация.** `env/README.md` — раздел «Слайды» под новую шкалу/футер/фигуру/математику/данные;
  `tests/README.md` — строка `test_VIS19.py` и «лёгкий контур» (свой тест + задетые стражи; полный набор —
  по команде); отчёты ролей и циклы — по регламенту; `docs/PROGRESS.md`/бэклог обновляет форман после PASS.
- **Т.9. Границы.** Дифф `fcbfabb..HEAD` (коммиты `VIS-19:`) ⊆ §2; ноутбуки/`figures/**`/`site/**`/
  `course_viz/**`/`runner.py`/`reports/viz-figures.json`/`preview.html`/`env/js/render.js`/`read.js`/
  `site/build_site.py`/`tests/exec_helpers.py` не изменены; ADR-история и палитра не переписаны; ядро
  03/07/12/15 и П1–П2 не тронуто.

## 6. Инварианты VIS-159…167

> Нумерация — новая (`tests/test_VIS19.py`), ID 159–167. Каждый инвариант — минимум один тест с ID и детекторы
> (мутант → красный). Числа берутся из токенов/данных/замера, а не из литералов в теле теста (кроме объявленных
> решений/реестров). «Все 39 слайдов 02/16» = 22+17.

**VIS-159 — шкала и иерархия.**
(а) `slide.font` = {title 56, lead 40, body 32, caption 20, min 20}; `title > lead > body ≥ caption ≥ min`,
`title > body`; `--slide-font-*` в app.css равны токенам; `env/build.py` дефолт/чтение N=20; каждое `font-size`
слайдового блока — `var(--slide-*)` и ≥ N; (б) лестница `autoShrink`: полы title `N+2·4`, lead `N+4`,
body `N`, caption не трогается; на каждом шаге title > body и порядок не нарушен; в `deck.js` нет `hasKatex`,
`min * 2`; (в) детекторы: шкала/иерархия нарушена в tokens, CSS-переменная не равна токену, N в build не 20,
лестница ниже N/ломает иерархию/уменьшает caption/содержит KaTeX-пол → красные.

**VIS-160 — нумерация, футер, block-label, dots, номер.**
(а) у каждого слайда всех 24 колод в `deck.slides[*]` есть непустой `section`; `section` выводится по §4.2 и
совпадает с фактами 02/16 (6 и 5 блоков); новых заголовков/текста нет; (б) `renderSlide` создаёт
`.deck-footer` на каждом слайде (включая title): `.deck-block` = section, `.deck-dots` содержит ровно
`deck.slides.length` `.deck-dot`, ровно одна `.deck-dot-current` с `aria-current="step"` в позиции current,
`.deck-num` = `(current+1) + ' / ' + M`; футер пересобирается при каждом рендере; `savedSlide`/переходы не
изменены; (в) браузер 02/16, все 39: футер есть, block = data.section, M = 22/17, номер = `n+1 / M`, текущая
точка = n, футер видим и ниже тела (не перекрывает), `.deck-num` не пересекается с `.deck-controls` при
1280×720 и 1920×1080; нет дублирующего блок-заголовка в `.deck-title`/`.deck-body` (совпадение section с
title на разделителе допустимо); (г) детекторы: нет футера, нет футера на title, block пуст/не из данных,
точек ≠ M, номер 0-based/не тот, current не выделен, футер поверх тела, номер под controls, второй
блок-заголовок в body, сломали savedSlide → красные.

**VIS-161 — полотно, полный экран, заполненность.**
(а) `canvas` 1920×1080 (16:9); `pad = 48`; `.deck-canvas`/`.deck-body` flex, title сверху, футер внизу,
резерв футера `height 44`/`gap 12`; `body_h`-формула = 851.6 и совпадает с `SLIDE_HERO_BODY_H`; `k = min(vw/w,
vh/h)` и `scale(k)` по VIS-27 сохранены; (б) метрика `fill` §4.5 и порог `0.70` из токена; браузер 02/16,
все 39: `over = ∅`, `contentBottom ≤ body.clientHeight + 1`, горизонтального скролла нет, `fill` не ниже
порога для всех не-title, кроме `FILL_BASELINE` (измеренного); `SHRUNK_OK` — измеренный (прогноз ∅);
`FILL_BASELINE`/`SHRUNK_OK` — точные измеренные константы, не расширять без замера; (в) детекторы: pad > 48,
футер без резерва/перекрывает, body_h не по токенам, fill-порог занижен, новый слайд ниже порога, «уменьшили
текст вручную»/масштабирование фигур, overflow-индикатор на 02/16 → красные.

**VIS-162 — фигура доминирует.**
(а) CSS `text` + `.deck-body-with-text`: 55% тела (`calc(var(--slide-figure-text-height) * 1cqh)`) и
`100cqw/aspect`; сетка 2 фигур — тот же кап и ограничение шириной колонки; `hero` 65cqh; `columns` от ширины
колонки; однофигурный text без текста — 100cqh; нет `max-height`/`overflow`/масштабирования фигур в JS;
(б) браузер 02/16: для `text`/`hero`/`columns` с фигурами высота изображения в координатах холста = формуле
(±2 px/±2% аспекта), блок фигуры ≥ текстового блока; одиночная фигура с текстом ≥ 55% `body_h` (если не
ограничена шириной); 02-7/16-10 hero; `l02[6]`/`l16[16]` hero; 16-13 — крупный (100cqh-ветка), 16-16 — hero;
сетка 02-14/17/18 — две видимые фигуры без наложения; (в) детекторы: вернули 30cqh, сняли кап/ширину,
уменьшили 16-13, hero→text у 02-7/16-10, 02-6/16-16 → text, 2-фигурную grid сломали, `max-height` → красные.
Image-only/TITLE-ONLY — VIS-165.

**VIS-163 — математика = текст.**
(а) `.deck-canvas .katex` font-size = `var(--slide-font-body)`; правила `.mtight` в `app.css` нет; в `deck.js`
нет `hasKatex`/`min * 2`/KaTeX-пола; (б) браузер на слайдах 02/16 с `.katex`: computed `.katex` == computed
`body` (в том числе после autoShrink), min computed `.mtight` ≥ 0.5·base и < base, видимый текст вне
mathml/strut/скриптов ≥ N·k; VIS-28/132 пересмотрены: static font-size ≥ N, browser min вне скриптов ≥ N·k,
скрипты ≥ 0.5·body; (в) детекторы: `.katex` = title, override `.mtight`, 2N-пол/hasKatex, скрипты < 0.5·body,
исключение скриптов из проверки скриптов → красные.

**VIS-164 — left-align и вложенные списки.**
(а) в блоке `@slide` `text-align:left` у `.deck-canvas`/`.deck-body`/markdown; `center` только у
`[data-layout="title"]`; футер left/grid; нет других center/right; (б) браузер 02/16: для всех не-title
computed `text-align` тела/markdown = left/start; title-слайды — center; вложенные списки: CSS-правила
`li > ul/ol` в слайдовом блоке есть, `render.js` не менялся, markdown-it используется, JS не сплющивает;
(в) детекторы: center вне title, body-centered, удалили вложенные CSS-правила, JS flatten → красные.
Правило 7 (вложенные планы) — контент VIS-20; каркас проверяет отображение.

**VIS-165 — раскладки и реестры контента.**
(а) `layout` ∈ {title, hero, columns, text}; нового layout нет; 02/16 layouts = 202/38/259/4, герои = 4
(список §4.3); title-слайды — обложки (`l02[0]`, `l16[0]`) или содержательные, или `TITLE_ONLY_BASELINE`;
image-only = `IMAGE_ONLY_BASELINE` (точное равенство); `columns` — grid 2 колонок (columns_max); grid 2 фигур
только в `text`; `layout_error` сохраняется; JS не выбирает layout; (б) `section`/ключи данных (§4.2);
`_deck_layout` пересчёт совпадает с данными; 02-14/17/18 — text + grid; (в) детекторы: layout вне набора/
новый plan, title-only новый/пропал, image-only новый/пропал, columns_max/сетка вне text, literals layout в JS,
hero-список/раскладка не совпадает с пересчётом → красные. `TITLE_ONLY_BASELINE`/`IMAGE_ONLY_BASELINE` —
долг VIS-20; тест не считает их нормой.

**VIS-166 — ADR, пины и стражи.**
(а) ADR 0048 существует и содержит 15 правил (все 15 нумерованно), числа §4, таблицу «правило → токен →
инвариант → тест», связь с ADR 0047 D8 и ADR 0034 D3.1, долг VIS-20, альтернативы; ADR 0047 D8 ревизия 12
(17 переменных, новая шкала/полотно/футер/фигура/математика/полы), ADR 0034 D3.1 ревизия 7 (503/513/22/17,
44/23, layouts 202/38/259/4, hero 4, `l08[18]` text, slot/body_h), история ревизий дополнена; старые факты —
исторические, не текущие; (б) пины `tests/test_VIS01.py`/`test_VIS09a.py`/`test_VIS09b.py`/`test_VIS11.py`/
`test_VIS09f.py`/`test_VIS16.py` переведены на 12/7 без ослабления; VIS-1…158 не удалены/не ослаблены
(детекторы); (в) границы §2: дифф VIS-19 ⊆ ALLOWED_RX, запрещённых путей нет, ENV01 +4, ENV-181 чист;
(г) детекторы: ADR без правила/числа/таблицы, старые 64/96/790.4/1728/2N/30cqh как текущие, ревизия 11/6,
неверный hero-список/счётчики, снятая проверка → красные.

**VIS-167 — каскад ре-бейзлайнов и лёгкий контур.**
(а) §9 выполнен точно: перечисленные файлы/функции изменены только в разрешённых узлах; все прежние
инварианты сохранены (детекторы мутантов красные; ни один assert не снят/не ослаблен); (б) браузер 02/16:
факты VIS-160…165 сходятся (39/39, M=22/17, 4 героя, layouts 202/38/259/4, title/image-only реестры,
fill/SHRUNK_OK/over, katex=body, фигура-доля, left-align, футер); (в) `tests/README.md`/`env/README.md`
обновлены; лёгкий контур (test_VIS19 + задетые стражи + test_ENV01/test_ENV68) зелёный, полный набор — по
команде; (г) детекторы: любое ослабление/пропуск узла каскада, реестр без замера, подмена браузерного факта
→ красные.

## 7. Математическая корректность

- Все числа §4 — производные от токенов/данных: `body_h = h − 2·pad − title·1.15 − pad/4 − footer.h − footer.gap`;
  `slot_w = min(w − 2·pad, 0.65·body_h·aspect)`; `min_font·slot_w/900 ≥ N`; `k = min(vw/w, vh/h)`;
  `fill = extent/body.clientHeight`; `min_screen = N·k`. Единицы: px холста — кегли/размеры; `cqh` —
  доля высоты тела; `aspect` — безразмерная w/h; `min_font` — px viewBox (не путать с px холста).
- N=20 принят как минимальный кегль любого (не-скриптового) текста слайда в px холста; на 1280×720 это
  13.3 px ≥ 13 px. Скрипты KaTeX — исключение по природе (0.5em ≈ 10.7 px на 1280×720), прямо названо
  в ADR 0048/0047 D8 и в тестах; это не «скрытое» нарушение VIS-28, а пересмотренное правило.
- Проверка краёв: при `aspect → 0` слот → 0 → hero не проходит по кеглю/аспекту; при `aspect ≥ 3.296`
  слот упирается в `1824`; при `s → steps` полы держат `28/24/20`; при пустом теле fill=0 (не-title → нарушение).
- Условия применимости hero/фигуры/заполненности проверяются на данных HEAD; для 02/16 числа фиксируются
  тестером после сборки и Chrome-замера; расхождение с прогнозом §4 — не «подгонять тест», а зафиксировать
  фактический замер и, если он меняет решения (числа/порог), STOP и эскалация форману/архитектору.

## 8. План и лёгкий контур

- Кодер (flash) — Т.1–Т.5, Т.8; тестер (flash) — `tests/test_VIS19.py`, ре-бейзлайн §9, браузерный замер
  02/16 (39 слайдов, 1280×720 и 1280×900, при возможности 1920×1080), отчёт с кодами и логами; ревьюер (pro) —
  PASS/FAIL по критериям, не «тесты зелёные».
- **Лёгкий контур:** `tests/test_VIS19.py` + задетые стражи: `test_VIS09b.py`, `test_VIS09c.py`,
  `test_VIS09d.py`, `test_VIS09e.py`, `test_VIS09f.py`, `test_VIS135.py`, `test_VIS136.py`, `test_VIS15.py`,
  `test_VIS16.py`, `test_VIS11.py`, `test_VIS01.py`, `test_VIS09a.py`, `test_ENV01.py`, `test_ENV68.py`.
  Полный набор — только по команде/перед закрытием; `python site/build_site.py` — фикстурой `built_site` /
  по DoD; архитектор сборку не запускает.
- Перед браузерными прогонами — проверить отсутствие чужих `python -m http.server 8010` (8765 не трогать);
  Docker-тесты — в окружении роли, не архитектором; утечки не оставлять.

## 9. Ре-бейзлайн каскада (файл → узел → было → стало)

Общее правило: **не удалять проверки и не ослаблять детекторы**; менять только ожидаемые значения/разрешённые
узлы. Все «байт-равенства» ниже — исторические снимки (PRE_F2 и др.); текущие файлы сравниваются с базой
через явные allowlist-множества VIS-19; в них добавляются **ровно** перечисленные узлы. После правки
`_guard_change_problems`/`_vis09b_guard_problems`/`_vis09c_guard_problems`/`_vis09d_guard_problems`/
`_env01_guard_problems`/`_env01_allowlist_problems`/`_only_allowed_changes` должны быть зелёными.

| Файл | Узлы (функции/константы) | Было → стало |
|---|---|---|
| `tests/test_VIS09b.py` | `SLIDE_VAR_MAP` | +4: footer-height/gap, figure-text-height, fill-min-ratio (13→17) |
| | `_canvas_problems` | шкала 64/44/36→56/40/32; N=caption=20; pad 48; новые var-ы |
| | `_FONT_FACTS_JS` | minSize исключает `.mtight`; + `katexBase`, `mtightMin` |
| | `_font_problems` (использование) | литерал 36px→32px в детекторе; N из токенов |
| | `_hero_slot_w` | `body_h = h−2pad−title·1.15−pad/4−footer.h−footer.gap`; 790.4→851.6; cap 1728→1824 |
| | `test_vis28_detector_literal_and_below_min...` | `--slide-font-body: 36px`→`32px` |
| | `test_vis28_29_browser_font_scale_and_overflow_indicator`, `test_vis28_browser_visible_text_mutant_and_hidden_mutant` | non-script ≥ N·k; `.katex`==body; `.mtight` ≥ 0.5·body; пары-мутанты |
| | `test_vis30_hero_conditions_on_built_data` | герои 2→4 (`l02[6]`, `l02[7]`, `l16[10]`, `l16[16]`); `l08[18]` text; числа из токенов |
| | `test_vis30_synthetic_layout_rules`, `test_vis30_detector_mutant_hero_caught`, `test_vis30_detector_hero_svg_font_below_n_is_caught` | пороги N=20/body 851.6/cap 1824: aspect 2 — 16.26, 1.778 — 18.28, 4 — 9.87; старые 21.02/23.65/12.5/12.4/12.6 заменить |
| | `_vis73_static_problems`, `_vis11_rebase_line` | «ревизия 11»→«ревизия 12» |
| | allowlist-множества в стражах | добавить все перечисленные vars/fns (см. `test_VIS09e`/`test_VIS16` GUARD_ALLOWED) |
| `tests/test_VIS09c.py` | `_hero_slot_w` | 790.4→851.6, cap 1824, footer-вычет |
| | `test_inv_vis82_hero_requires_svg_font_at_least_n` | герои 2→4; `c15` text→hero; `c100`/`l08[18]` text; `l16[16]` hero |
| | `test_inv_82_detector_hero_low_svg_font_caught` | пороги/мутанты под N=20; «c15→hero» больше не мутант (c15 — hero), взять `c100`/`l08[18]`; аспект-примеры пересчитать |
| `tests/test_VIS09d.py` | `_FACTS_JS` | minSize без `.mtight`; + math-факты; VIS-100/101/124/125 используют его же |
| | `_vis100_problems`, `_katex_ladder_js`, `test_inv_vis100_autoshrink_structure_and_floor`, `test_inv_vis100_detectors...` | пол 2N/KaTeX → полы title N+8/lead N+4/body N; без hasKatex; ступени 56→…→28, 40→…→24, 32→…→20; новые мутанты (2N, caption, пол ниже N) |
| | `test_inv_vis100_browser_font_floor_on_overflow_slide` | non-script ≥ N·k; индикатор на длинном формуле-слайде (l11[5]) |
| | `test_inv_vis101_browser_pilots_overflow_subset_and_n` | `SHRUNK_OK` {l02:{10,12,13,17,21}, l16:∅} → измеренный (прогноз ∅); title/body — из токенов; `over=∅` |
| | `EXPECTED_TITLES`, `PRE_OVERFLOW` | без изменений (только не расти) |
| `tests/test_VIS09e.py` | `_vis124_css_problems`, `test_inv_vis124_structure_and_detectors`, `test_inv_vis124_browser_detector_cap_removed_caught` | 30cqh → `calc(var(--slide-figure-text-height) * 1cqh)` (55%); мутанты 55→35/100; сетка/без max-height |
| | `_vis125_css_problems`, `test_inv_vis125_structure_data_and_detectors`, `test_inv_vis125_browser_detector_wrapper_and_grid_css_caught` | высота сетки 55%; героев 2→4; data 02-14/17/18 — text+grid; 02-6/16-16 — hero |
| | `test_inv_vis126_text_chars_without_url`, `test_inv_vis126_detectors_links_and_hero_caught` | hero=4; layout 02/6 и 16/16 text→hero; text_chars без изменений; мутанты hero |
| | `_VIS09B_ALLOWED_FNS`, `_VIS09C_ALLOWED_FNS`, `_VIS09D_F2_ALLOWED`, `_VIS09D_F2_SHRUNK_OK` | дополнить узлами VIS-19 (b/c/d); SHRUNK_OK — новый измеренный |
| | `_env01_guard_problems`, `test_inv_127_guards_not_weakened` | + блок VIS-19 в ALLOWED_RX; live-счётчики 17→21 (от 7edd436), 23→27 (от 8ebcf37); PRE_F2-история 13/19 не менять |
| `tests/test_VIS09f.py` | `_vis132_static_problems`, `test_inv_vis132_katex_floor_static_and_detectors` | «пол 2N/.mtight override» → «`.katex`=body; `.mtight` только вендорный 0.5em; 2N/hasKatex запрещены»; детекторы |
| | `test_inv_vis132_browser_katex_floor_and_detector` | 16-14/02-21: `.katex`==body (не title), скрипты ≥0.5·body; без переполнения |
| | `_vis133_static_problems`, `_hero_slot_w`, `_old_rule_heroes`, `test_inv_vis133_hero_formula_and_corpus`, `test_inv_vis133_browser_l08_text_and_slot_width` | 790.4→851.6, 1728→1824, formula strings; old rule заморозить на PRE-VIS19 (pad96/title64/N24/body790.4) → old heroes 2; new heroes 4; layouts 202/38/259/4; `l08[18]` text; синтетика/мутанты |
| | `_guard_problems`, `VIS09B_ALLOWED_FNS`, `VIS09C_ALLOWED_FNS`, `test_inv_vis134_guards_not_weakened_and_detectors` | точные множества под новые узлы test_VIS09b/c/e |
| | `test_inv_vis134_boundary_task_diff_and_frozen_corpus` | в текущий whitelist (vis16_rx) добавить пути VIS-19 (§2); ENV01 от PRE_F2: +4/-0 → +8/-0, от 8ebcf37 23→27 (и 7edd436 17→21), блоки VIS-19 по одному разу |
| `tests/test_VIS135.py` | `_auto_functions_unchanged`, `_structure_problems` | autoShrink разрешено менять (VIS-19); `contentOverflow`/`fit` — байт-равны 7edd436; проверки VIS-135 не сняты |
| | `test_inv_vis135_structure_and_detectors` | мутант «правка autoShrink» перенести на VIS-100/новый пол; без вакуумных проверок |
| | `test_inv_vis135_browser_cold_deep_link_16_14`, `..._02_19`, `..._warm_path`, `..._detector_neutralized_refresh` | 16-14: 64/36→56/32 (или измеренный); 02-21: 60/32→измеренный (прогноз 56/32); если сценарий «холодный шрифт» исчез — выбрать слайд с фактическим сжатием (l11[5] / измеренный) и сохранить проверку/детектор |
| `tests/test_VIS136.py` | `_structure_problems`, `test_inv_vis137_structure_and_mutants` | autoShrink разрешено менять; условие шрифтов/`.deck-overflow`/`awaitSlideFonts` в `renderSlide` сохранить; renderSlide может содержать футер; мутанты актуальны |
| | `test_inv_vis137_browser_cold_deep_link_16_14`, `..._02_19`, `..._l11_5`, `..._warm_path`, детекторы | 16-14: 56/32; 02-21: измеренный (прогноз 56/32); l11[5] — фактические полы/кегли (20/24/28), индикатор; без литералов не из токенов |
| `tests/test_VIS15.py` | `VIS19_ENV01_RX`, `VIS19_ENV01_EXTRAS`, `_env01_allowlist_problems`, `test_inv_vis142_env01_allowlist` | блоки VIS-15+VIS-16+VIS-19; от aa858c0 9→13 строк; от 7edd436 17→21; от 8ebcf37 23→27; новые строки ровно по одному разу; детекторы дублей/лишних |
| `tests/test_VIS16.py` | `VIS16_ENV01_RX`/`EXTRAS` + `VIS19_ENV01_RX`/`EXTRAS`; `test_inv_vis150_env01_allowlist_exact`, `test_inv_vis150_detectors_allowlist_blocks` | от d9d7f07 +4→+8; aa 9→13; 7edd436 17→21; 8ebcf37 23→27; PRE_F2-история 13/19; VIS19-блок удаление/дубль/лишнее/комментарий — красные |
| | `test_inv_vis147_layouts_heroes_and_fact`, `test_inv_vis147_detectors_hero_mutants` | layouts 202/38/261/2→202/38/259/4; hero 2→4; `l02[6]`/`l16[16]` из text в hero; мутант min_font 12.0→ниже порога (9.8 для 02-7), aspect 1.1→text; слоты считаются с footer |
| | `test_inv_vis148_boundaries_and_frozen_areas`, `test_inv_vis148_detectors_paths_and_guards` | заморозка env/design/… и frozen_exact — исключить ровно пути VIS-19 (§2); GUARD_ALLOWED дополнить узлами test_VIS09b/c/e/f/15; остальные файлы — байт-равны BASE; VIS-01 ревизия 11→12 в детекторе |
| | `test_inv_vis150_adr_pins_and_detectors` | 0047 rev 11→12, 0034 rev 6→7, «hero в корпусе 2»→4; VIS-01/09a rev 11→12; мутанты под новые значения |
| `tests/test_VIS11.py` | `_CSS_PX_SECTIONS` (+footer), `vis84_problems`, `vis85_problems`, `vis87_problems`, тесты/детекторы | rev 6→7; 2→4 героя; D8: 17 var, новая шкала/pad/footer/figure/fill, hero 1824/851.6/N20, `.katex`=body (18+5), без 2N; rev 11→12 |
| `tests/test_VIS01.py`, `tests/test_VIS09a.py` | `test_inv_4_vis22_adr_is_accepted_with_decisions`, `vis25_adr_problems` и пины | «ревизия 11»→«ревизия 12»; D1–D8/история не тронуты; VIS-25 без ослабления |
| `tests/test_ENV01.py` | `ALLOWED_RX` | +4 строки VIS-19 в конец (spec, test, reports, cycles); счётчики в стражах — см. выше |
| `tests/test_VIS19.py` | новый | VIS-159…167 + детекторы; браузер 02/16; `FILL_BASELINE`/`SHRUNK_OK` — измеренные |

**Важно:** строки `test_ENV01` в тестах считаются от баз: `aa858c0` — 9→13, `7edd436` — 17→21,
`8ebcf37` — 23→27, `d9d7f07` — 4→8; исторический снимок `PRE_F2` (для `test_VIS09e/f/135/136`) остаётся
13/19 и не пересчитывается. Если фактический счёт иной — STOP: значит, задет лишний файл.

## 10. Риски

1. **Каскад стражей — главный риск.** Байт-равенства и точные allowlist-множества зашиты в
   `test_VIS09e/f/135/136/15/16`; любой пропущенный узел — красный полный набор. Митигация: §9 как чек-лист,
   лёгкий контур после каждого шага, детекторы не удалять.
2. **Переполнение/автокегль.** Меньший кегль и большие поля-less уменьшают переполнение; SHRUNK_OK на 02/16,
   вероятно, станет пустым, но это **замер**, а не аксиома. На длинных занятиях 55% фигуры + текст может
   вызвать сжатие до полов; индикатор переполнения остаётся видимым (не обрезаем). Не подгонять тесты:
   фактические размеры/наборы фиксируются после Chrome-замера.
3. **Hero-каскад.** N=20 меняет hero-список (4 вместо 2), `l02[6]`/`l16[16]` — image-only; VIS-20 добавит
   им текст и может снова изменить layout/факты. Тесты VIS-19 пинят состояние HEAD; VIS-20 обновит.
4. **Футер/controls.** `.deck-controls` фиксированы справа-снизу; поэтому progress-группа центрируется,
   а тест проверяет непересечение. Не вернуть номер в правый угол без проверки.
5. **Математика.** Удаление KaTeX-пола и уменьшение `.katex` до body снижает скрипты до ~10.7 px на 1280×720;
   это осознанное правило (математика = текст), VIS-28/132/ADR должны явно называть исключение для `.mtight`.
6. **Реестры долга.** `FILL_BASELINE`/`TITLE_ONLY_BASELINE`/`IMAGE_ONLY_BASELINE` — не «норма»; их нельзя
   расширять без замера/решения. VIS-20 обязан их обнулить; VIS-19 не делает вид, что 02/16 уже идеален.
7. **ADR-ревизии.** 0047 D8/counters и 0034 D3.1 пинятся в 4+ тестах; менять согласованно; старые факты
   оставлять историческими, не удалять.
8. **ENV-181** — не писать «slides <число>» в новом тесте/документации; числа — из данных/токенов.

## 11. Что НЕ делается

- Не переписываются тексты, ячейки, разбивка и метки 02/16; не добавляются тезисы/планы/image-only-фиксы/
  увеличение конкретных фигур/удаление подписей — это VIS-20.
- Не вводится layout `plan`, не меняются правила `_deck_slide_title` и состав колоды, не меняются
  `render.js`/`read.js`/`env/build_site.py`/`figures/**`/`runner.py`/манифесты/`reports/viz-figures.json`/
  `preview.html`/`course_viz/**`/`site/**`.
- Не меняются `design/tokens.json` вне `slide.*`, палитра/темы/шрифты, ядро 03/07/12/15 и П1–П2, ноутбуки,
  зависимости, Docker; не печатается PDF; не ослабляются/не удаляются старые инварианты и детекторы.
- Не трогаются `IMPROVEMENT-BACKLOG.md`/`docs/PROGRESS.md` (форман закроет после PASS), VIS-17/18/20,
  `research/` и `docs/design/voice-defense*`/`docs/design/README.md` (заказчик).

## 12. Документация и приёмка

- Артефакты: эта спека; `docs/decisions/0048-slide-rules.md`; ADR 0047 (ревизия 12), ADR 0034 (ревизия 7);
  `env/README.md`; `tests/README.md`; `tests/test_VIS19.py`; отчёты `reports/coder-VIS-19.md`,
  `reports/tester-VIS-19.md`, `reports/reviewer-VIS-19.md`, циклы `reports/cycles/VIS-19-*.json`.
- Критерии приёмки: (1) Т.1–Т.9 выполнены; (2) VIS-159…167 подтверждены кодом теста и логом, браузерный
  замер 02/16 — с фактами; (3) ревьюер — PASS по критериям/инвариантам, а не по «зелёным»; (4) лёгкий контур
  зелёный, сборка сайта по DoD зелёная; (5) доки/ADR/README обновлены; (6) отдельный коммит `VIS-19: …`,
  границы §2 соблюдены; (7) в закрытии честно перечислены реестры долга (`FILL_BASELINE`, `TITLE_ONLY_BASELINE`,
  `IMAGE_ONLY_BASELINE`, `SHRUNK_OK`) и что именно остаётся VIS-20.
