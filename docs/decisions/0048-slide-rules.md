# ADR 0048 · Слайды: правила оформления

**Статус:** принято 2026-12-21 (решение заказчика 2026-12-21) · **Дата:** 2026-12-21 ·
**Задача:** VIS-19 (спека `specs/VIS-19.md`, инварианты VIS-159…VIS-167) ·
**Связанные решения:** [ADR 0047](0047-visual-language.md) D8 (типографика слайда, ревизия 12),
[ADR 0034](0034-lecture-environment.md) D3.1 (колода презентации, ревизия 7) ·
**Источники фактов:** `design/tokens.json`, `env/build.py`, `env/css/app.css`, `env/js/deck.js`, Chrome-замер
02/16 (`site_out/vis19/browser-facts.json`, ignored).

## Контекст

Заказчик 2026-12-21 сформулировал 15 правил слайдов и «размер текста слишком большой — сделать немного
поменьше». До VIS-19 каркас им не соответствовал: шкала 64/44/36/24/24 и поля 96 давали «много места», футера не
было, `.katex` набирался кеглем заголовка с костылём «пол title ≥ 2N», фигура в `text`-слайде с текстом была
ограничена 30% тела, у слайдов не было блок-подписи/прогресса/номера. VIS-19 — **каркас/стиль для всех 24
занятий** (без переписывания текстов/ноутбуков); содержание 02/16 (пункты вместо абзацев, планы, крупные фигуры,
удаление избыточных подписей, текст к image-only) — VIS-20.

**Правила заказчика (дословно):**

1. Строгая иерархия текста показывается в размере (заголовок не может быть меньше обычного текста на слайде).
2. Слайды не должны содержать сплошной пересказательный текст — он служит опорой для рассказа преподавателя; если на слайде текст, это не просто абзац, а список с основными последовательными мыслями или ключевая мысль/определение.
3. Слайды не должны быть пустыми или наполовину пустыми (сверху много, снизу ничего).
4. Если на слайде есть изображение/график, он не должен быть меньше текста — на него основной упор.
5. Все слайды должны быть пронумерованы.
6. Не должно быть ненужных (в виду избыточности/очевидности) подписей.
7. В плане занятий использовать многоуровневые (вложенные) списки.
8. Не бояться разных видов расположения объектов (несколько столбцов и др.).
9. Не должно быть на слайде только картинки: если есть изображение — должен быть и минимальный текст к нему.
10. Все слайды — в формате оксфордских математических презентаций: подпись, в рамках какого блока идёт слайд, и точками — сколько слайдов; блок-подпись не обязана дублироваться заголовком сверху.
11. Слайд — почти на полный экран (меньше полей, заголовок выше, тело на всю высоту).
12. Обязательное левое выравнивание текста (в 1 колонке; среднее — только при необходимости).
13. Графики должны хорошо читаться (пример: 16 «корпус A/B-тестов» маленький, хотя он единственный на слайде).
14. Не должно быть отдельно висячих слайдов с одним заголовком; обобщающий слайд — «план» или тезисы.
15. Математические символы должны быть одного размера с текстом (скрипты — естественно меньше).

Пункты 2, 3, 4 (контент), 6, 9, 13, 14 — долг VIS-20: каркас даёт механизм/метрику и **измеримый реестр**, а не
«зелёный тест на неправде». Пункты 1, 5, 7 (рендер), 8, 10, 11, 12, 15 — каркас VIS-19.

## Решение

### Числа (единый источник — `design/tokens.json::slide.*`)

| Токен | Было | Стало | На экране 1280×720 (k = 0,6667) |
|---|---:|---:|---:|
| `slide.font.title` | 64 | **56** | 37,3 px |
| `slide.font.lead` | 44 | **40** | 26,7 px |
| `slide.font.body` | 36 | **32** | 21,3 px |
| `slide.font.caption` | 24 | **20** | 13,3 px |
| `slide.font.min` (N) | 24 | **20** | 13,3 px |
| `slide.canvas.pad` | 96 | **48** | — |
| `slide.footer.height` | — | **44** | — |
| `slide.footer.gap` | — | **12** | — |
| `slide.figure.text_height` | — | **55** (cqh тела) | — |
| `slide.fill.min_ratio` | — | **0,7** | — |

`canvas.w` 1920, `canvas.h` 1080, `canvas.min_width` 1280, `hero.max_text_chars` 280, `hero.min_aspect` 1,2,
`layout.columns_max` 2, `layout.measure_chars` 70 — без изменений. `title > lead > body ≥ caption ≥ min`,
`title > body` строго; N = caption = min = 20 (**N = 20** px холста; на 1280×720 — 13,3 px ≥ 13 px). Итого
**17 переменных `--slide-*`** (было 13; добавлены `--slide-footer-height`, `--slide-footer-gap`,
`--slide-figure-text-height`, `--slide-fill-min-ratio`).

- **Полотно:** `body_h = canvas.h − 2·pad − font.title·1.15 − pad/4 − footer.height − footer.gap = 851,6`;
  `env/build.py::SLIDE_HERO_BODY_H = 851.6`; hero-слот `slot_w = min(1824, 0,65·body_h·aspect)` (1824 = canvas.w −
  2·pad), кегль SVG в слоте `min_font · slot_w / 900 ≥ N = 20` (SLIDE_FIG_VB = 900). При N=20 в корпусе **4
  героя**: `l02[6]` (`c15`), `l02[7]` (`c18`), `l16[10]` (`gen048`), `l16[16]` (`b10d-funnel`); layouts
  202/38/259/4 (было 202/38/261/2); 503 слайда (02 — 22, 16 — 17), чтение 513.
- **Футер (оксфордский):** `.deck-footer` (grid `1fr auto 1fr`, height 44, margin-top 12, border-top) на каждом
  слайде: `.deck-block` = `section` (новое поле `deck.slides[*]`; ближайший ATX H2 в ячейках колоды с индексом ≤
  первой ячейки слайда, иначе H1 там же, иначе `title`; `_deck_section`), `.deck-progress` = `.deck-dots` (ровно
  M `.deck-dot`; текущая `.deck-dot-current` + `aria-current="step"`) + `.deck-num` «N / M». Футер вне
  `.deck-body` (в `contentOverflow`/`autoShrink` не входит), `savedSlide`/переходы/URL не меняются. Блок-подпись:
  02 — 6 блоков, 16 — 5 блоков.
- **Фигура доминирует:** в `text` с текстом (`.deck-body-with-text`) — `min(calc(var(--slide-figure-text-height) *
  1cqh), calc(100cqw / var(--figure-aspect, 1.6)))` = 55% тела; сетка 2 фигур — тот же кап + ширина колонки
  `(100cqw − pad)/columns_max/aspect`; `hero` — 65cqh; `columns` — от ширины колонки; без текста — 100cqh; без
  `max-height` и обрезки фигур; `autoShrink` фигуры не масштабирует.
- **Заполненность:** `fill = (max_i(child_i.offsetTop + child_i.offsetHeight) − min_i(child_i.offsetTop)) /
  body.clientHeight` по непустым `.deck-cell`; порог `fill.min_ratio` 0,7; `layout=title` в fill не входит.
  Измеренный `FILL_BASELINE` (02/16, 1280×900; круг 2): `l02 {1,2,3,5,6,7,19}`, `l16 {3,4,8,9,10,11,13,14,15,16}`
  (`l16[7]` 0,709 ≥ 0,70) — долг **VIS-20**, который обязан привести его к пустому.
- **Математика = текст:** база `.deck-canvas .katex { font-size: var(--slide-font-body) }` (обычное тело);
  scoped-правила под кегль окружающего текста (круг 3): `[data-layout="title"] .deck-body .katex` → lead,
  `.deck-body h1/h2/h3 .katex` → title, `.deck-body h4/h5/h6 .katex` → lead, `.deck-title .katex` → title — только
  `var(--slide-*)` (автоуменьшение тянет формулы за собой). Computed `.katex` == computed-кеглю контекста: title 56,
  title-раскладка 40, h1–h3 56, h4–h6 40, тело 32; сжатые `l02[10]` — 48/32/24, `l02[13]` — 52/36/28.
  Скрипты `.mtight` — естественно меньше: правила `.mtight` в вендорном `katex.min.css` нет, замер min = **0,7·base**
  (22,4/32); осознанное исключение, контроль ≥ 0,5·base и < base; правило для `.mtight` в `app.css` не добавляется.
  KaTeX-пол `title ≥ 2N` и `hasKatex` удалены; VIS-28/132 пересмотрены (видимый текст вне скриптов ≥ N·k;
  скрипты отдельно).
- **Автокегль:** ступень 4 px; уменьшаются только `--slide-font-title/lead/body`; полы title `N + 2·4` = 28,
  lead `N + 4` = 24, body `N` = 20; caption не уменьшается; на каждом шаге `title > body`,
  `title ≥ lead ≥ body ≥ caption ≥ N`. Измеренный `SHRUNK_OK` на 02/16: `l02 {10, 13}`, `l16 ∅` (прогноз ∅ не
  подтвердился; тест пинит фактический замер); `over` = ∅, горизонтального скролла нет.
- **Выравнивание и списки:** `.deck-canvas`/`.deck-body`/`.markdown` — `text-align: left`; `center` только у
  `[data-layout="title"]`; `.deck-footer` — grid, left. Вложенные списки markdown-it (`li > ul/ol`, `li + li`,
  `li::marker` muted) — правило 7 для планов VIS-20; `render.js` не менялся.
- **Видимый заголовок (круг 2, правило 1):** `.deck-title` оборачивает `.markdown`, поэтому scoped-правила
  `.deck-canvas .deck-title .markdown/p/li/h1–h3` → `font-size: var(--slide-font-title)` и `line-height: 1.15`
  (иначе `.deck-canvas .markdown` перебивает кегль и приносит 1.35), `.deck-title .katex` → тот же кегль
  заголовка (математика в заголовке = заголовок, в теле `.katex` = body). Computed: 56/32 (52/28; 48/24 на
  сжатых); `body_h` замер = 852 ≈ 851,6 (формула сходится).
- **Реестры долга (не норма):**
  `TITLE_ONLY_BASELINE = {'l02': {4, 8, 9, 15}, 'l16': {1, 2, 5, 6}}` (8 висячих разделителей; обложки не входят);
  `IMAGE_ONLY_BASELINE`: замер Chrome 02/16 — `{'l02': {6, 7}, 'l16': {7, 10, 13, 16}}` (6 слайдов: у `l16[7]`
  markdown-ячейка — только заголовок `#### Метод Фишера…`, тело без текста; в спеке VIS-19 §4.5 перечислено 5
  без `l16[7]` — факт замера важнее прогноза, запись добавлена в реестр); новые пустые/image-only слайды
  запрещены. `FILL_BASELINE` (круг 2): `{'l02': {1, 2, 3, 5, 6, 7, 19}, 'l16': {3, 4, 8, 9, 10, 11, 13, 14, 15, 16}}`
  (`l16[7]` 0,709 ≥ 0,70 после заголовка 56 px — из реестра вышел). `FIGURE_TEXT_DEBT = {'l02': {14, 17, 18}}`: у
  трёх сеток 2 фигур (ширина колонки ограничивает высоту) текст выше блока фигуры (346/346/276 против
  355/443/443) — «фигура ≥ текста» на них не выполнено, долг VIS-20; одиночные фигуры с текстом и hero правило
  выполняют.
- **Раскладки:** набор `{title, hero, columns, text}`; новый `plan` не вводится; `columns` — grid 2 колонок;
  `.deck-figure-grid` — только в `text`; `layout_error` сохранён; JS раскладку не выбирает.

### Соответствие: правило → токен/механизм → инвариант → тест

| Правило | Токен/механизм | Инвариант | Тест |
|---|---|---|---|
| 1 иерархия | `font.*`, `title > body`, полы autoShrink | VIS-159 | `tests/test_VIS19.py::VIS-159` |
| 2 текст-список | контент VIS-20 (каркас: вложенные списки) | VIS-164/165 | `test_VIS19.py::VIS-164/165` |
| 3 полупустой | метрика `fill` ≥ `fill.min_ratio` 0,7, FILL_BASELINE | VIS-161 | `test_VIS19.py::VIS-161` |
| 4 фигура ≥ текста | `figure.text_height` 55%, hero 65%, FIGURE_TEXT_DEBT | VIS-162 | `test_VIS19.py::VIS-162` |
| 5 нумерация | `.deck-num` «N / M», `.deck-dots` | VIS-160 | `test_VIS19.py::VIS-160` |
| 6 лишние подписи | контент VIS-20 | VIS-165 (реестры) | `test_VIS19.py::VIS-165` |
| 7 вложенные списки | CSS `li > ul/ol`, markdown-it | VIS-164 | `test_VIS19.py::VIS-164` |
| 8 раскладки | `layout` {title, hero, columns, text}, columns_max 2 | VIS-165 | `test_VIS19.py::VIS-165` |
| 9 не только картинка | `IMAGE_ONLY_BASELINE` (долг) | VIS-165 | `test_VIS19.py::VIS-165` |
| 10 оксфордский футер | `.deck-footer`, `section` (`_deck_section`), dots | VIS-160 | `test_VIS19.py::VIS-160` |
| 11 полный экран | pad 48, `body_h` 851,6, footer 44/12 | VIS-161 | `test_VIS19.py::VIS-161` |
| 12 left-align | CSS `text-align: left`; center только title | VIS-164 | `test_VIS19.py::VIS-164` |
| 13 читаемость графиков | фигура 55%/65%/100%, ширина колонки; контент 16 VIS-20 | VIS-162 | `test_VIS19.py::VIS-162` |
| 14 висячие разделители | `TITLE_ONLY_BASELINE` (долг) | VIS-165 | `test_VIS19.py::VIS-165` |
| 15 математика = текст | `.katex` = computed-кегль контекста (body/title/title-layout lead/h1–h3 title/h4–h6 lead), `.mtight` min 0,7·base (контроль ≥ 0,5·base), KaTeX-пол удалён | VIS-163 | `test_VIS19.py::VIS-163` |

### Связь с ADR 0047 D8 (ревизия 15) и ADR 0034 D3.1 (ревизия 9)

ADR 0047 D8 — типографика/компоновка слайда (шкала, 17 переменных, полотно, футер, фигура, fill, hero-слот,
математика = текст, полы autoShrink, left-align); ADR 0034 D3.1 — колода/данные (поле `section`, `_deck_section`,
факты корпуса 503/513, 22/17, 44/23, layouts 202/38/259/4, hero 4, `l08[18]` text, `body_h = 851,6`). Оба
ADR в той же ревизии согласованы с этой записью; старые факты в них помечены историческими.

## Альтернативы

| Что | Альтернатива | Почему отклонено |
|---|---|---|
| Шкала | оставить 64/44/36/24/24 | «размер текста слишком большой»; 56/40/32/20/20 сохраняет пропорцию title/body = 1,75 и даёт 13,3 px ≥ 13 px при 1280×720 |
| Математика | оставить KaTeX-пол `title ≥ 2N` и `.katex` = title | формулы «раздуты» (правило 15); пол 2N был костылём ради скриптов; скрипты — осознанное исключение (замер min 0,7·base, контроль ≥ 0,5·base) |
| Футер | номер в правом углу | `.deck-controls` фиксированы справа-снизу и перекрыли бы номер; поэтому progress по центру (grid `1fr auto 1fr`), тест проверяет непересечение |
| Фигура | оставить 30% тела с текстом | правило 4/13: фигура — основной упор; 55% и ограничение шириной колонки; 16-13 (без текста) — 100cqh-ветка |
| Заполненность | «на глаз» | измеряемая метрика `fill` и порог 0,7; FILL_BASELINE — честный реестр долга до VIS-20 |
| План | новый `layout: plan` | висячие разделители — контент VIS-20; каркас даёт TITLE_ONLY_BASELINE и обычный текстовый слайд со списком |
| Раскладки | JS выбирает layout | layout вычисляется на сборке (`_deck_layout`), JS только читает `slide.layout` (VIS-29/165) |

## Последствия

- Плюсы: один каркас для всех 24 занятий; все числа — из `design/tokens.json`; проверяемость — тесты VIS-159…167
  и Chrome-замер 02/16; футер даёт блок/прогресс/номер без второго текста (`section` — подстрока source/title).
- Цена: видимый кегль на 1280×720 уменьшился (title 37,3 / body 21,3 / caption 13,3 px); скрипты KaTeX ≈10,7 px;
  на 02/16 часть слайдов остаётся полупустой/с переполнением текста поверх фигур — это долг VIS-20
  (`FILL_BASELINE`, `TITLE_ONLY_BASELINE`, `IMAGE_ONLY_BASELINE`, `FIGURE_TEXT_DEBT`).
- Измеренные расхождения с прогнозом спеки (зафиксированы в тестах и отчёте кодера): `SHRUNK_OK` = `l02 {10, 13}`
  (прогноз ∅; `l02[10]` — 48/32/24, `l02[13]` — 52/36/28); image-only включает `l16[7]` (6 слайдов); сетки
  02-14/17/18 — текст выше фигуры; 16-13 ограничен глобальным правилом `figure[data-aspect="tall"]` 62vh
  (558 px при 900) — «крупный» (65,5% тела), но не 100cqh; ENV01 — +5 строк VIS-19 (включая ADR 0048),
  счётчики 14/22/28/9. **Круг 2:** видимый заголовок исправлен (56 px, line-height 1.15), `body_h` замерен
  852 ≈ 851,6; FILL_BASELINE потерял `l16[7]` (0,709); над `over` по-прежнему ∅, `contentBottom` в норме.
- VIS-20 обязан обнулить реестры долга; VIS-17/18 — вне задачи.

### VIS-20 (2026-12-21): долг обнулён

- Реестры долга VIS-19 после переделки колод 02/16: `FILL_BASELINE` = ∅, `TITLE_ONLY_BASELINE` = ∅,
  `IMAGE_ONLY_BASELINE` = ∅, `FIGURE_TEXT_DEBT` = ∅; измеренный `SHRUNK_OK` — `l02 {13}`, `l16 ∅`; `over` = ∅.
- Факты (после VIS-20): 02/16 — 22/16 слайдов колоды, 22 auto (464); сумма `deck_slides` — 502; чтение — 512
  (л02 — 30, л16 — 18); помеченных ячеек 53/36; layouts 194/38/266/4; hero в корпусе 4 — `l02[6]` (`c15`),
  `l02[7]` (`c18`), `l16[10]` (`gen048`), `l16[15]` (`b10d-funnel`); блоков `section` 02/16 — 6/5.
- Факты VIS-19 (2026-12-21) — исторические: 02/16 — 22/17, 503/513, 44/23, layouts 202/38/259/4, hero `l16[16]`.
- Каркас VIS-19 (CSS/JS/токены/сборщик) не менялся; спека VIS-20 — `specs/VIS-20.md`; инварианты VIS-168…VIS-173 —
  `tests/test_VIS20.py`.

### VIS-22 (2026-12-21): слайды, круг 2 — единый кегль, заголовок 48, футер = строка навигации, полная ширина, title слева, легенды наружу

Заказчик после просмотра колод 02/16 (2026-12-21) дал 6 замечаний; `specs/VIS-22.md`, инварианты VIS-177…VIS-182
(`tests/test_VIS22.py`). Исторические факты VIS-19/20 выше сохранены как исторические.

**Числа (после VIS-22, единственный источник — `design/tokens.json::slide.*`):**

| Токен | VIS-19/20 (историч.) | VIS-22 |
|---|---:|---:|
| `slide.font.title` | 56 | **48** |
| `slide.font.lead` | 40 | **удалён** (отдельного токена нет) |
| `slide.font.body` | 32 | **32** |
| `slide.font.caption` | 20 | **20** (= N хрома: футер/кнопки/overflow/draft/error) |
| `slide.font.min` (N) | 20 | **20** |
| `slide.layout.measure_chars` | 70 | **удалён** |
| `slide.fill.min_ratio` | 0,7 | **0,5** |
| `slide.footer.height/gap` | 44/12 | 44/12 (роль — строка навигации) |
| `slide.figure.text_height` | 55 | 55 |

- **Шкала 48/32/20/20 (шапка — 48, тело — 32, caption/min — 20), единый кегль тела 32:** всё содержание
  `.deck-canvas` — `var(--slide-font-body)`: `p, li, td, th, strong, em`,
  `h1–h6` в теле, `pre, code` (включая inline), `.stream, .output, .error`, `.katex`; `.deck-title …` → 48
  (`line-height: 1.15`), `.deck-title .katex` → 48. Scoped-правила KaTeX «title-раскладка → lead», «h1–h3 → title»,
  «h4–h6 → lead» удалены; `.mtight` — без правок (min 0,7·base, контроль ≥ 0,5·base). Кеглей содержания два:
  заголовок `--slide-font-title` и тело `--slide-font-body`; иерархия только «заголовок слайда > текст».
- **15 переменных `--slide-*`** (было 17): удалены `--slide-font-lead` и `--slide-layout-measure-chars`.
  `design/build_tokens.py::SLIDE_VARS` — 15 строк; `python design/build_tokens.py --check` чист.
- **autoShrink:** `SHRINK_STEP = 4`; `SHRINK_VARS = ['--slide-font-title', '--slide-font-body']`; полы title
  `N + 2·4` = **28**, body `N` = **20**; caption (20) не уменьшается. Лестница: 48/32 → 44/28 → 40/24 → 36/20 →
  32/20 → 28/20; на каждом шаге `title > body` строго, `title ≥ N+8`, `body ≥ N`.
- **Полотно:** `body_h = 1080 − 2·48 − 48·1.15 − 12 − 44 − 12 = 860,8` (`env/build.py::SLIDE_HERO_BODY_H = 860.8`);
  hero-слот `slot_w = min(1824, 0,65·body_h·aspect)` = `min(1824, 559,52·aspect)`; cap 1824 при aspect ≥ 3,2599;
  порог hero-кегля при `min_font = 13,026` — aspect ≥ 2,4697 (при 13,52 — 2,3795).
- **Футер = строка навигации:** `.deck-footer` (grid `1fr auto 1fr`, 44, margin-top 12, border-top) — одна строка
  внутри `.deck-canvas`: `.deck-block` (section) слева, dots+номер по центру, `.deck-controls` справа (колонка 3,
  `justify-self: end`, height 100 %, не `position: fixed`; `renderSlide()` кладёт тот же узел в футер
  `footer.appendChild(controls)`, `buildLayer()` — не в `layer`). Кнопки: `font-size: var(--slide-font-caption)`
  (20 = N), `height: 100%`, `white-space: nowrap`, `padding: 0 .7em`. На `deck-too-narrow` кнопки скрыты вместе с
  холстом (переключение в чтение — `#btn-slides`).
- **Полная ширина строк:** правило `[data-layout="text"] .deck-body .markdown { max-width: calc(... * 1ch) }`
  удалено; `measure_chars` нет в токенах, `SLIDE_LIMIT_DEFAULTS`, `_slide_limits()`; `.markdown` тянется на всю
  ширину `.deck-cell` (в `text` — 1824 = `body.clientWidth`).
- **`title`-раскладка слева:** `.deck-canvas[data-layout="title"] { text-align: left }`; вертикальное
  центрирование остаётся (`margin-top: auto` у title, `margin-bottom: auto` у body), `align-items: center` и
  `text-align: center` убраны; `center` запрещён во всём блоке `@slide` (включая title).
- **План 02-0 / 16-0 (ячейки 0):** пункты — короткие названия тем без пояснительных хвостов; 02 — 6 пунктов,
  16 — 7 пунктов (точные списки — `specs/VIS-22.md` §3.5); `_text_chars` 02-0 = **282** (было 504), 16-0 = **300**
  (было 458). H1, `**План занятия**`, нумерация, порядок сохранены; слой ядра `PINNED_EDITS_VIS22` (12 ячеек:
  02 `#0`, `6Ef-yx3Tjbls`, `uDE0R3oOeeMP`, `iGIwYXzdEJtL`, `JNAjYPDtFpqr`, `wSztvHafQ2z0`, `Cqjv9hNrZXpa`, `c100`;
  16 `gen000`, `gen048`, `gen046`, `b10d-funnel`) имеет приоритет над VIS09C/VIS08A/VIS09F/VIS20.
- **Легенды фигур 02/16 наружу:** изменены только размещение легенд (`loc`/`bbox_to_anchor`/`ncol`/`frameon`,
  `tight_layout`) в ячейках 02: 34 (`plot_error_distributions`, `calculate_and_plot_mde`, `plot_pvalue_cdf`), 57, 65,
  75, 83, 91, 111 (`c100` — под оси), 16: 63 (`plot_funnel` — под оси), 65 (`gen048`: три легенды снимаются перед
  `tight_layout` и пересоздаются после него), 81 (`b10d-funnel` — справа); перевыгонка
  только 02/16; метки, handles, цвета, числа и данные не менялись; `tool_sha256 = 732dc7b6…1458` прежний.
  В яч. 91 (`Cqjv9hNrZXpa`) и 65 (`gen048`) легенды создаются после `tight_layout` (иначе `tight_layout` сжимает
  оси под внешние легенды: у Cqjv ось 113,9 px, aspect 4,07 и налезание на подписи x; у gen048 aspect 4,35 →
  hero-фигура < 55 % тела — VIS-162); после переноса — Cqjv aspect 2,7504/2,7430, gen048 — см. факты ниже.
  Замер после перевыгонки: `c100` (l02[20], tc 277 ≤ 280) дал aspect 2,2863 → **2,7015** ≥ 2,4697 → **hero**
  (факт, решение заказчика 2026-12-21 — вариант A: фигура крупнее, правило 4/13); `b10d-funnel` — `hero`
  (легенда справа aspect не уменьшает: 2,5351 → 2,5841). Итог: layouts **194/38/265/5**, героев **5** —
  `l02[6]` (`c15`), `l02[7]` (`c18`), `l02[20]` (`c100`), `l16[10]` (`gen048`), `l16[15]` (`b10d-funnel`).
- **fill 0,5:** после снятия `70ch` строки стали длиннее, высотная заполненность текстовых слайдов упала
  (оценка 0,55–0,70); порог 0,70 калиброван под колонку 70ch и перестал означать «наполовину пустой». Правило 3
  заказчика («не наполовину пустые») → порог **0,5**; метрика `fill` не меняется; `FILL_BASELINE` — измеренный
  реестр долга (ожидается ∅; минимум замера — в отчёте кодера и тестере); это калибровка компоновки, не статистика.

**Соответствие VIS-22: правило → механизм → инвариант → тест:**

| Правило VIS-22 | Токен/механизм | Инвариант | Тест |
|---|---|---|---|
| 1 футер = строка навигации | `.deck-footer` grid, `.deck-controls` колонка 3, `footer.appendChild(controls)` | VIS-178 | `tests/test_VIS22.py::VIS-178` |
| 2 единый кегль тела | `font.body` 32, `h1–h6/pre/code/.katex` = body, `.deck-title` 48 | VIS-177 | `tests/test_VIS22.py::VIS-177` |
| 3 легенды наружу (02/16) | `loc`/`bbox_to_anchor`/`ncol`/`frameon`, `tight_layout` | VIS-181 | `tests/test_VIS22.py::VIS-181` |
| 4 полная ширина строк | нет `measure_chars`/`max-width`/`ch` | VIS-179 | `tests/test_VIS22.py::VIS-179` |
| 5 заголовок 48 | `font.title` 48, полы 28/20 | VIS-177 | `tests/test_VIS22.py::VIS-177` |
| 6 план слева без «расписок» | title-раскладка left; тексты ячеек 0; слой VIS-22 | VIS-180 | `tests/test_VIS22.py::VIS-180` |
| каскад/границы/ADR | ре-бейзлайн §6, `tool_sha`, TOOL_FILES, VIS-1…176 | VIS-182 | `tests/test_VIS22.py::VIS-182` |

Исторические факты VIS-19 (56/40/32/20/20, 17 переменных, 851,6, 0,7 и т.п.) сохранены в разделах выше и в
ADR 0047/0034 как исторические; текущие числа — только в этом дополнении и D8 (ревизия 15) / D3.1 (ревизия 9).

## Что НЕ решается этим ADR

- Текст/ячейки/разбивка/метки 02/16 (bullet-points, «план» вместо висячих разделителей, минимальный текст к
  image-only, крупнее фигуры 16 «корпус»/02 «Цель тестирования», удаление избыточных подписей) — VIS-20.
- Перерисовка фигур, темы, палитра, Docker-образ, зависимости; `figures/**`, `runner.py`, `site/**`,
  `course_viz/**`, `render.js`/`read.js` — не меняются.
- Печать/PDF, заметки ведущего, «Вести» — по-прежнему нет (VIS-37, ADR 0047 D6).

### VIS-25 (2026-12-22): колода 02 по плану заказчика

Дополнение к правилам VIS-19/20/22 (ревизия 1; правила те же). Колода 02 переписана по плану заказчика:
**28 слайдов, 6 H2-секций (S1–S6), 149 ячеек, 64 метки**, layouts **194/38/266/10**, героев **10**:
`l02[1]` `vis25-02-fig-ab`, `l02[2]` `vis25-02-fig-universes`, `l02[3]` `vis25-02-fig-pyramid`,
`l02[4]` `vis25-02-fig-randomization`, `l02[8]` `c15`, `l02[9]` `c18`, `l02[14]` `2GdBVwDU2DAP`, `l02[24]` `c100`,
`l16[10]` `gen048`, `l16[15]` `b10d-funnel`; deck 508 (02=28), чтение 512, `text_chars` 02-0 = 287.

| n | заголовок | layout | ячейки (по порядку) |
|---:|---|---|---|
| 0 | 02. Введение в тестирование гипотез и дизайн A/B | title | `#0` slide |
| 1 | Зачем нужны эксперименты и рандомизация | hero | `pCN3YAobmTzY` slide → `vis25-02-fig-ab` → `vis25-02-intro` |
| 2 | Идеальный эксперимент: две параллельные вселенные | hero | `vis25-02-fig-universes` slide → `vis25-02-ideal` |
| 3 | Уровни уверенности доказательства | hero | `vis25-02-evidence` slide → `vis25-02-fig-pyramid` |
| 4 | Рандомизация как решение проблемы сравнения | hero | `vis25-02-fig-randomization` slide → `uXne4pn7mQgA-2` |
| 5 | Почему рандомизация работает и что может пойти не так | text | `vis25-02-fig-why-random` slide → `uXne4pn7mQgA-3` |
| 6 | Полный цикл и задачи тестирования | text | `rSIMbd32tDQs` slide → `vis20-02-pipeline-plan` |
| 7 | Разные задачи статистического тестирования | text | `TuElxZDcuxFN` slide → `ux2SehMCKRT6` |
| 8 | Проверка различий, эквивалентности и non-inferiority | hero | `R-nEelZILGkU` slide → `vis25-02-goals` → `c15` |
| 9 | Односторонние и двусторонние гипотезы | hero | `Yu17ZIC7SgiU` slide → `vis25-02-sides` → `c18` |
| 10 | Fixed Horizon, Sequential Testing, Adaptive Designs | text | `mrFtwesiSkdM` slide → `vis25-02-designs` |
| 11 | Формализация и дизайн эксперимента | text | `yrhf9Bwpp1ul` slide → `vis20-02-formalization-plan` |
| 12 | Метрики и единицы измерения эффекта | text | `C7EexPnndybG` slide → `vis20-02-metrics-plan` |
| 13 | Ошибки первого и второго рода | text | `q6VH4dXpdLVi` slide → `vis25-02-errors` → `E2tV7JY0ibGs` |
| 14 | MDE — минимально обнаруживаемый эффект | hero | `uTzY45NLdXCm` slide → `vis25-02-mde` → `2GdBVwDU2DAP` |
| 15 | Расчёт размера выборки | text | `vis25-02-sample-size` slide |
| 16 | Выбор и применение статистического критерия | text | `H3bKpU2gdh2H` slide → `ZM2mdk8vdkwn` → `vis25-02-fig-criterion` |
| 17 | $z$-тест | text | `OzbHpIzQUOvs` slide → `vis25-02-ztest` → `uDE0R3oOeeMP` |
| 18 | $t$-тест | text | `A-r6XjYfUTiB` slide → `vis25-02-ttest` → `iGIwYXzdEJtL` |
| 19 | $\chi^2$-тест | text | `JzbqcXGjUnYb` slide → `vis25-02-chi2` → `JNAjYPDtFpqr` |
| 20 | Mann–Whitney $U$ test | text | `ctYfLI8rUO9H` slide → `vis25-02-mw` → `wSztvHafQ2z0` |
| 21 | Бутстреп | text | `qyv9t7hDUztC` slide → `vis25-02-bootstrap` → `Cqjv9hNrZXpa` |
| 22 | Проверка корректности анализа | text | `UgEBVPWRdk0F` slide → `4qCsn_nmdoaq` → `ccHNAKI-eeR2` |
| 23 | Практические проблемы эксперимента | text | `mSGKrYOpd3Qx` slide → `0TbNDT6sd4LV` |
| 24 | Проблема подглядывания (peeking problem) | hero | `YDS4seyU6t9u` slide → `c100` → `c102` |
| 25 | Нарушение гомогенности | text | `vis25-02-homogeneity` slide |
| 26 | Нарушения рандомизации | text | `vis25-02-randomization-violations` slide |
| 27 | Итоги: от бизнес-гипотезы к обоснованному решению | text | `c110` slide |

6 новых схем — концептуальные иллюстрации в code-ячейках 02 (matplotlib, не архетипы `course_viz`): figsize (15, 5),
полнополотный `ax = fig.add_axes([0, 0, 1, 1])` + `axis('off')` → viewBox 1094,4×374,4, **aspect 2,9231** ∈ D3 (3,0 ± 0,1),
min_font ≥ 13,0, цвета — только `cv.color(...)` + `'black'` (restyle в тёмную тему), русские подписи, без осей, тиков,
легенд и чисел; после каждой фигуры — абзац ≥ 40 знаков (`missing_paragraph` 0). Схемы статистику не считают.

**Соответствие VIS-25: правило → механизм → инвариант → тест:**

| Правило VIS-25 | Механизм | Инвариант | Тест |
|---|---|---|---|
| колода 02 = 28 слайдов по §3.1 | ячейки/метки/anchors, `_recompute_layouts` | VIS-187 | `tests/test_VIS25.py::VIS-187` |
| тексты §3.2 дословно, числа из выводов | 24 source + 16 md, сверка VIS-170-подобная | VIS-188 | `tests/test_VIS25.py::VIS-188` |
| 149 ячеек, 64 метки, слой VIS-25 | `PINNED_EDITS_VIS25` 24/21/22, INSERTED_CELL_IDS +22 | VIS-189 | `tests/test_VIS25.py::VIS-189` |
| 6 схем: aspect 2,9231, min_font ≥ 13,0, темы, без легенд | matplotlib + restyle, манифест/отчёт/превью | VIS-190 | `tests/test_VIS25.py::VIS-190` |
| перевыгонка l02, Chrome 28 слайдов, свежесть | runner, `tool_sha`, fill/SHRUNK_OK/over | VIS-191 | `tests/test_VIS25.py::VIS-191` |
| границы §4, реестр, ADR 16/10/1, каскад | allowlist 466, ADR, тесты без ослабления | VIS-192 | `tests/test_VIS25.py::VIS-192` |

Исторические факты VIS-19/20/22 сохранены выше как исторические; текущие числа — только в этом дополнении и
ADR 0047 D8 (ревизия 16) / ADR 0034 D3.1 (ревизия 10).

### VIS-26 (2026-12-22): раскатка колод — лекция 01

Пакет 1 программы VIS-26 (`specs/VIS-26.md` §5): колода 01 «Статистика в Python. Бутстреп» — **26 слайдов**
(1 title + 22 text + 3 hero), **119 ячеек**, **52 метки** `metadata.slideshow` (26 slide + 26 fragment), 25 новых
markdown-тезисов (§5.4 дословно) и 3 новые code-схемы matplotlib (`vis26-01-fig-resample`, `vis26-01-fig-ci`,
`vis26-01-fig-tboot`). Чтение 01 — 30 слайдов, TOC 01 — 21 блок (17 требуемых + 4 служебных), непокрытых 0.
Корпус после пакета 1: чтение **512**, колода **504**, layouts **181/36/274/13**, героев **13** (3 у l01:
`l01[9]` `sMhHp7OSHyG4`, `l01[11]` `c60`, `l01[15]` `vis26-01-fig-tboot` + прежние 10).

Факт перевыгонки: позиционный id id-less ячеек после 12 вставок перед ними — `c48` → `c60` (фигура), `c46` → `c58`
(interact); файлы байт-в-байт (git видит R100), манифест l01 — 17 записей, interact 1 набор / 21 кадр.

| n | Титул | layout | Ячейки |
|---:|---|---|---|
| 0 | 01. Статистика в Python. Бутстреп | title | `#0` md H1 |
| 1 | Вводная (необязательная) часть: Статистика в Python | text | `V_4R2YA10pzJ` slide → `vis26-01-intro` |
| 2 | Создаём датафрейм | text | `bdXlcecncjKP` slide → `vis26-01-frame` |
| 3 | Дискретные и Непрерывные переменные | text | `IAFEk_LnGOL2` slide → `vis26-01-vars` → `nXpHz8_18cXK` |
| 4 | Возраст и доход: два типа распределения | text | `vis26-01-vars-plot` slide → `-9v9yTeR8pvy` |
| 5 | Метрики | text | `fhVWK53A9CRr` slide → `vis26-01-metrics` |
| 6 | Визуализации | text | `fUhlHgHh4qoH` slide → `vis26-01-viz` → `Gf7CoFW24qyR` |
| 7 | Задачки | text | `OdOF0MnQ1JC6` slide → `vis26-01-puzzles` |
| 8 | Основная часть: Бутстреп (Bootstrap) | text | `5Zc-DEqr0dMS` slide → `vis26-01-boot-idea` → `vis26-01-fig-resample` |
| 9 | Эмпирическая Функция Распределения (ЭФР) | hero | `0dofwq8UmFaN` slide → `vis26-01-ecdf` → `sMhHp7OSHyG4` |
| 10 | Наивный Бутстреп | text | `TP8g1455mBgE` slide → `vis26-01-naive` |
| 11 | B и n: что на что влияет | hero | `vis26-01-bn` slide → `c60` |
| 12 | Три способа построить 95% ДИ | text | `vis26-01-ci-types` slide → `vis26-01-fig-ci` |
| 13 | Покрытие: доверяй, но проверяй | text | `vis26-01-ci-coverage` slide |
| 14 | Когда наивный бутстреп не работает | text | `vis26-01-naive-breaks` slide |
| 15 | Бутстреп t-статистики | hero | `dL1uS1m6lRPu` slide → `vis26-01-tboot` → `vis26-01-fig-tboot` |
| 16 | Бутстреп в бутстрепе | text | `iu3BvJosDBxp` slide → `vis26-01-double` → `rWVQEMQKDMKY` |
| 17 | Парный Бутстреп (Paired Bootstrap) | text | `NGPHA_yo05aD` slide → `vis26-01-paired` → `1sHUYctqGG6B` |
| 18 | Дикий Бутстреп (Wild Bootstrap) | text | `jxH5cMfF7wrh` slide → `vis26-01-wild` → `weAzxvhS7ymZ` |
| 19 | Гетероскедастичность: покрытие 95% ДИ | text | `vis26-01-cov-reg` slide |
| 20 | Пуассоновский Бутстреп (Poisson Bootstrap) | text | `z5V72edZ78ei` slide → `vis26-01-poisson` → `M39Ha70c7zkY` |
| 21 | Бутстреп в A/B-тесте | text | `vis26-01-ab` slide |
| 22 | Бутстреп против Уэлча: что показал пример | text | `vis26-01-ab-results` slide |
| 23 | A/A-проверка бутстрепа | text | `vis26-01-aa` slide |
| 24 | Какой бутстреп когда применять | text | `vis26-01-which` slide |
| 25 | Заключение | text | `vis26-01-conclusion` slide |

3 новые схемы — figsize (15, 5), полнополотный bbox (aspect 2,9231 ∈ D3), min_font 15,0 ≥ 13,0, цвета — токены
`cv.color(...)` + `'black'`, русские подписи, без легенд-боксов; F2/F3 берут числа из переменных c52/c60 лекции.

**Соответствие VIS-26 (пакет 1): правило → механизм → инвариант → тест:**

| Правило VIS-26 | Механизм | Инвариант | Тест |
|---|---|---|---|
| полнота блоков оглавления, DONE/DEBT | `tests/test_VIS26.py` (VIS26_DONE/DEBT/ALIASES) | VIS-193 | `tests/test_VIS26.py::VIS-193` |
| стандарт слайда, 3 схемы, NUMBER-карта | 25 md + 3 code, NUM_SOURCES | VIS-194 | `tests/test_VIS26_01.py::VIS-194.01` |
| 119 ячеек, 95 id, 52 метки, слой VIS-26 | `PINNED_EDITS_VIS26` 0/24/28, INSERTED_CELL_IDS +28 | VIS-195 | `tests/test_VIS26_01.py::VIS-195.01` |
| границы, реестр, ADR 17/11 | allowlist VIS-26, frozen bytes | VIS-196 | `tests/test_VIS26_01.py::VIS-196.01` |

Текущие числа VIS-26 — в этом дополнении и ADR 0047 D8 (ревизия 18) / ADR 0034 D3.1 (ревизия 12).

#### VIS-26, пакет 2 — лекция 16 «Мета-анализ A/B-тестов» (2026-12-22, specs/VIS-26-16.md)

Пакет 2 закрывает 2 непокрытых блока оглавления 16: `Количественный синтез` (H3, c10) и `Заключение` (H2, c83).
Добавлены 2 новых markdown-слайда (без новых фигур, layout `text`), вставленных в конец колоды после `gen060`
(перед `l16-sources`); существующие 85 ячеек 16 не изменены.

| n | Титул (bold-лид) | layout | tc | cells (new i:id) | section |
|---:|---|---|---:|---|---|
| 16 | Количественный синтез | text | 659 | `84:vis26-16-quantitative` | Пример: корпус A/B-тестов компании |
| 17 | Заключение | text | 646 | `85:vis26-16-conclusion` | Пример: корпус A/B-тестов компании |

Колода 16 — **18 слайдов** (2 title + 14 text + 2 hero), 87 ячеек, 38 меток, секций 5; герои без изм.
(`l16[10]` `gen048`, `l16[15]` `b10d-funnel`); корпус: колода **506**, layouts **181/36/276/13**, чтение 512,
TOC 16 — 11 (9 требуемых + 2 служебных), непокрытых 0. Покрытие — по `title` = bold-лиду блока (правило 2 мастера).

Источники чисел: `0.477`, `0.915`, `0.949`, `0.95`, `0.8` — c17 (`gen014`); `3.54`, `6.26`, `0.22`, `2.28` — c72
(`b10d-estimate`); минус — U+2212. Слой `PINNED_EDITS_VIS26`: `VIS26_KEYS = ['01', '16']`, cells {}, marks 24 (только 01),
new 30 (27 md + 3 code: +2 md-слайда 16), INSERTED_CELL_IDS +2. Перевыгонка l16 штатная (`figures/build.py --lesson 16`):
манифест l16 — 11 figures / 2 interact; изменились `notebook_sha256`, `cache_key` и тайминги `interact[*].t_first/t_frames`;
SVG/кадры/`reports/viz-figures.json`/baseline/preview — байт-в-байт. ADR 0047 рев. 18, ADR 0034 рев. 12.
Тесты: `tests/test_VIS26_16.py` (VIS-193.16…VIS-196.16), мастер `tests/test_VIS26.py` (DONE 16, DEBT 14/218).
