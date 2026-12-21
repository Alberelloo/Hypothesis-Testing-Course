# VIS-19 — отчёт тестера: правила слайдов (лёгкий контур)

**Спека:** `specs/VIS-19.md` (`3595b99`) · **Код:** `0812e46` (круг 1), `1410ed3` (круг 2) · **Ветка:** `autonomous-merged` ·
**Решение заказчика:** «проверяем только то, что делаем» — широкие блоки, агрегаторы и полный набор не запускались.

## Вердикт по инвариантам

| ID | Вердикт | Тесты (`tests/test_VIS19.py`) |
|---|---|---|
| VIS-159 | **PASS** | `test_vis159_scale_tokens_css_build`, `test_vis159_autoshrink_ladder_and_detectors`, `test_vis159_browser_title_computed` |
| VIS-160 | **PASS** | `test_vis160_section_and_footer_static`, `test_vis160_browser_footer_all_slides` |
| VIS-161 | **PASS** | `test_vis161_canvas_contract_static`, `test_vis161_browser_fill_overflow_shrunk` |
| VIS-162 | **PASS** | `test_vis162_figure_css_and_detectors`, `test_vis162_browser_figures_all_slides` |
| VIS-163 | **PASS** | `test_vis163_math_equals_text_static_and_detectors`, `test_vis163_browser_math_on_formula_slides` |
| VIS-164 | **PASS** | `test_vis164_left_align_and_nested_lists`, `test_vis164_browser_left_align` |
| VIS-165 | **PASS** | `test_vis165_layouts_and_registries` |
| VIS-166 | **PASS** | `test_vis166_adr_and_pins_and_boundaries` |
| VIS-167 | **PASS** | `test_vis167_cascade_and_light_contour` |

`tests/test_VIS19.py`: **16 тестов** (VIS-159×3, VIS-160…164×2, VIS-165…167×1); нарушений инвариантов нет.
Тесты не ослаблялись; детекторные блоки двух тестов усилены (см. «Что правил»).

## Что проверено независимо (свой Chrome-замер, не код тестов)

Отдельный скрипт `%TEMP%\vis19-probe.py` (CDP, `test_ENV26` только как транспорт браузера/сервер; своя JS-метрика),
02/16 — все 39 слайдов, 1280×900 + пересечение номера/controls на 1280×720 и 1920×1080; лог `%TEMP%\vis19-t-probe.log`,
факты `site_out/vis19-tmp/vis19-t-probe.json` (ignored).

- **Шкала/иерархия (VIS-159).** `computed` заголовок/тело: **56/40** — 3 title-layout (`l02[0]`, `l16[0]`, `l16[12]`,
  тело — lead), **56/32** — 20, **52/28** — `l02[13]`, **48/24** — `l02[10]`; на 14 слайдах тела с текстом нет
  (8 title-only + 6 image-only), заголовок там 56. Заголовок строго > тела на всех слайдах, где есть оба.
  `--slide-*` 17, токены = CSS = build (`_slide_limits`/дефолты = 56/40/32/20/20, pad 48, footer 44/12, figure 55,
  fill 0.7). `tokens.json: OK` (rc 0).
- **Футер (VIS-160).** `.deck-footer` видим **39/39**, block = `data.section` **39/39**, точек **22/17**,
  номер `n+1 / M` **39/39**, `.deck-dot-current` + `aria-current="step"` ровно в позиции n **39/39**,
  футер ниже тела **39/39**; пересечений `.deck-num` с `.deck-controls` — **0** при 1280×720 и **0** при 1920×1080.
  `section`: 02 — 6 блоков (совпадают со спекой), 16 — 5 блоков; у всех 24 колод `section` непуст и равен пересчёту.
- **Полотно/заполненность (VIS-161).** `body_h` hero/рабочий **852** (формула 851,6; у title-layout body сжимается
  `margin:auto`: 498/573/637, у 8 title-only — 0); `over` = **∅**; `contentBottom ≤ body.clientHeight+1` — **39/39**;
  горизонтального скролла нет. `fill < 0,70` (не-title) ровно
  `{'l02': {1,2,3,5,6,7,19}, 'l16': {3,4,8,9,10,11,13,14,15,16}}` = `FILL_BASELINE` (минимум 0,278/0,126).
  `SHRUNK_OK` = `{'l02': {10, 13}, 'l16': ∅}`; кегли `l02[10]` 48/32/24, `l02[13]` 52/36/28 — в полах 28/24/20.
- **Фигура (VIS-162).** Слоты/формулы 55% text+text, 55% сетка + ширина колонки, hero 65%, 100cqh без текста;
  CSS-правила на месте, `max-height`/`overflow` у фигур нет, `autoShrink` фигуры не масштабирует. Высоты всех
  изображений 02/16 в допуске ±2 px формулы и ±2% аспекта. Hero — ровно **4**: `l02[6]`, `l02[7]`, `l16[10]`,
  `l16[16]` (`data-layout="hero"`). **16-13**: `text`, изображение **474×558 px**, `body_h` 852 → **65,5% тела**
  (≥ 55%; 558 = min(100cqh, 100cqw/aspect, 62vh tall-правило)). Сетки `l02[14/17/18]` — `text` + `.deck-figure-grid`,
  по 2 видимые фигуры рядом; высоты блок «фигура/текст» = 346/355, 346/443, 276/443 → долг `FIGURE_TEXT_DEBT`
  `{'l02': {14,17,18}}`, остальные одиночные фигуры ≥ текста.
- **Математика (VIS-163).** `.katex`: в теле = body (32 — 34 случая, 24 — 9, 28 — 2 после autoShrink), в заголовке =
  title (56 — 3, 52 — 1); `min .mtight` = **0,7·base** (≥ 0,5·base и < base); правила `.mtight` в `app.css` нет;
  `hasKatex`/`min * 2` в `deck.js` нет. Пересмотр VIS-28/132 по коду не ослабил инвариант: статический
  `font-size ≥ N`, браузерный минимум видимого текста вне скриптов ≥ N·k, `.katex == body`, `.mtight` ≥ 0,5·body.
- **Выравнивание/списки (VIS-164).** `text`: canvas/body/markdown = left **20/20**; `hero` = left **4/4**; `title` =
  center **11/11**; `center/right` в CSS только у `[data-layout="title"]`; вложенные списки (`ul/ol`, `li + li`,
  `li > ul/ol`, `li::marker`) в CSS; `env/js/render.js` байт-равен `3595b99`, `deck.js` списки не сплющивает.
- **Раскладки/реестры (VIS-165).** Данные сборки: 24 колоды, **503** слайда, чтение **513**, `l02` 22 / `l16` 17;
  layouts **202 title / 38 columns / 259 text / 4 hero**; ключи слайда
  `{n, layout, cells, title, section, figures, text_chars, fragments}`; `_deck_layout`-пересчёт совпадает;
  `TITLE_ONLY_BASELINE` = `{'l02': {4,8,9,15}, 'l16': {1,2,5,6}}`, `IMAGE_ONLY_BASELINE` =
  `{'l02': {6,7}, 'l16': {7,10,13,16}}` (точное равенство). `l16[7]` подтверждён по данным: markdown-ячейка — только
  `#### Метод Фишера…`, после снятия заголовка тело пусто.
- **ADR/границы (VIS-166, VIS-167).** ADR 0048 есть (15 нумерованных правил, числа, таблица, связь с 0047 D8 /
  0034 D3.1, долг VIS-20, альтернативы); 0047 — ревизия 12, 0034 — ревизия 7; пины 12/7 и hero 4 в
  `test_VIS01/09a/09b/11/16`. Дифф `3595b99..1410ed3` — 25 файлов, все ⊆ §2; запрещённых (ноутбуки, `figures/**`,
  `site/**`, `course_viz/**`, `runner.py`, `env/js/render.js`/`read.js`, `env/build_site.py`, `tests/exec_helpers.py`,
  реестры визуализации) — **0**. ENV01: `git diff --numstat` от `aa858c0/7edd436/8ebcf37/d9d7f07` = **14/0, 22/0,
  28/0, 9/0** (+4 строки от `3595b99`: тест, отчёты, циклы, ADR 0048; строка спеки уже в коммите спеки). ENV-181:
  литерала «slides <число>» в `test_VIS19.py` нет.

## Что проверено чтением кода (без полного прогона стражей)

По решению заказчика стражи VIS-09b/c/d/e/f/135/136 не запускались вне перечисленных ниже команд; их ре-бейзлайн
проверен по диффу и по `test_VIS19` (VIS-166/167: ключевые маркеры, байт-равенство незатронутых функций, точные
реестры `SHRUNK_OK`/`over`/героев/раскладок; тесты VIS-166/167 прошли). `savedSlide`, история/URL и переходы в
`env/js/deck.js` не изменены (дифф только `autoShrink` + футер в `renderSlide`; `contentOverflow`/`fit` байт-равны).
`env/build.py` изменён только в слайд-части (`SLIDE_HERO_BODY_H` 851.6, лимиты, `_deck_section`, поле `section`).
Приняты из отчёта кодера (не перепрогонялись лёгким контуром): VIS-130 детектор перебазирован на 02-11/02-20;
стражи VIS-09b/c/d/e/f/135/136 в Chrome — 29 passed.

## Что правил (только `tests/test_VIS19.py`, инварианты не ослаблены)

1. **VIS-162 (браузер):** два «мёртвых» мутанта `hero→text` заменены на реальную проверку
   (`_figure_page_problems(mut, datas, tokens)`) для `l02[6]` и `l16[16]` — теперь мутант действительно красный.
2. **VIS-165:** добавлен помощник `_grid_scope_problems(css)` — все правила `.deck-figure-grid` (контейнер и img)
   должны быть под `[data-layout="text"]` и контейнер с `display: grid` должен существовать; раньше мутант
   «убрать `[data-layout="text"]` у сетки» проверялся только на `bad_css != css` и не вызывал проверку.
   Оба мутанта (контейнер и img-правило) теперь проверяются.

`tests/README.md` менять не потребовалось (описание VIS-159…167 и лёгкого контура уже есть).

## Прогоны (лёгкий контур; логи в `%TEMP%`)

**a. Docker (`course-tests:latest`, `-m "not slow"`, `-p no:cacheprovider -rfEs`):**
- `tests/test_VIS19.py`: `9 passed, 7 skipped in 85.63s (0:01:25)` (rc 0; skip — в контейнере нет headless-браузера;
  лог `%TEMP%\vis19-t-docker-vis19-r2.log`; до усиления детекторов было `9 passed, 7 skipped in 80.61s`).
- `tests/test_ENV01.py`: `25 passed in 184.03s (0:03:04)` (rc 0; `%TEMP%\vis19-t-docker-env01.log`).
- `tests/test_VIS15.py tests/test_VIS16.py -k "env01 or allowlist or vis150 or vis167"`:
  `4 passed, 23 deselected in 13.95s` (rc 0; `%TEMP%\vis19-t-docker-vis15-16.log`).

**b. Chrome нативно:**
- `tests/test_VIS19.py -k browser -q -p no:cacheprovider -rfE` (финальный файл):
  `6 passed, 10 deselected in 68.39s (0:01:08)` (лог `%TEMP%\vis19-t-chrome-browser-final.log`; до усиления
  детекторов — `6 passed, 10 deselected in 88.04s`).
- Полный `tests/test_VIS19.py` (16 тестов, финальный файл): `16 passed in 71.88s (0:01:11)` (rc 0;
  `%TEMP%\vis19-t-chrome-full-final.log`).
- Мой независимый замер — см. «Что проверено независимо» (`%TEMP%\vis19-t-probe.log`, rc 0).

**c. Нативно (сборка/токены):**
- `design\build_tokens.py --check` → `design/tokens.json: OK`, rc 0.
- `site\build_site.py` → последние строки: `bank pages: 9` / `env: lessons 24, slides 513`, rc 0
  (`lessons: 24`, `playbook pages: 5` выше).

## Расхождения (зафиксированы, не новые нарушения)

1. **ENV01 +5 строк, не +4:** 14/22/28/9 от `aa858c0/7edd436/8ebcf37/PRE_F2` — строка `0048-*.md` обязательна
   (ADR 0048 в §2 и в диффе); спека не учла её. Принято, стражи и `test_VIS19` синхронизированы на 14/22/28/9.
2. **`SHRUNK_OK = {'l02': {10, 13}, 'l16': ∅}`** (прогноз спеки — ∅): измерено, подтверждено (48/32/24 и 52/36/28).
3. **`IMAGE_ONLY_BASELINE`:** 6 слайдов, включая `l16[7]` (в спеке 5) — подтверждено данными и замером.
4. **`FIGURE_TEXT_DEBT = {'l02': {14, 17, 18}}`:** сетки ограничены шириной колонки, текст выше (355/443/443 против
   346/346/276) — подтверждено независимым замером.
5. **16-13 = 558 px (65,5% тела):** в спеке сказано «100cqh-ветка», но глобальное правило `figure[data-aspect="tall"]`
   ограничивает 62vh; «крупный ≥ 55% тела» выполнено, формула в тесте учитывает tall.
6. **Круг 2:** видимый заголовок 56 px исправлен; `body_h` замера 852 (851,6) — расхождения п. 5/6 круга 1 закрыты.

## Утечки

`python -m http.server 8010` — не запускался и не найден (чужие процессы `8765` не трогались). Временные файлы
Chrome/сборки — только в `%TEMP%` и ignored `site_out/vis19*`; рабочее дерево после коммита чистое.

## Раунд 2 — после FIX ревьюера (код `d36128b`, отчёт ревьюера `edba36e`)

**Вердикт: ALL_PASS.** VIS-163 после фикса — PASS; VIS-159/160/161/162/164/165/166/167 не пострадали
(проверка по диффу `88a5713..d36128b` + прогоны лёгкого контура). Тесты VIS-163 стали строже, не ослаблены.

### Дифф и границы

- Коммит кодера `d36128b` — **9 файлов** (`docs/decisions/0047`, `0048`, `env/README.md`, `env/css/app.css`,
  `reports/coder-VIS-19.md`, `tests/README.md`, `tests/test_VIS09f.py`, `tests/test_VIS11.py`,
  `tests/test_VIS19.py`), +381/−92; диапазон `88a5713..d36128b` — 10 файлов (плюс `reports/reviewer-VIS-19.md`
  из `edba36e`). Все пути ⊆ §2 спеки; запрещённых нет.
- `tests/test_ENV01.py` относительно `1410ed3` — **0 изменений**; счётчики 14/22/28/9 не менялись.
- В `tests/test_VIS19.py` изменены только `_PAGE_JS` (в `katexList` добавлены `ctx`/`ctxSize`; остальные
  метрики — футер/fill/фигуры/выравнивание/кегли — не тронуты) и регион VIS-163 (новые хелперы
  `_heading_katex_problems`, `_synth_problems`, `_find_katex`). Тесты VIS-159/160/161/162/164/165/166/167
  по коду не изменены; число тестов — **16**.
- `env/css/app.css`: база `.deck-canvas .katex` = body; scoped-правила `[data-layout="title"] .deck-body .katex`
  → lead, `.deck-body h1–h3 .katex` → title, `.deck-body h4–h6 .katex` → lead, `.deck-title .katex` → title;
  правила `.mtight` нет; `hasKatex`/`min * 2` в `deck.js` нет.

### VIS-163 — что проверено независимо (свой мини-замер, CDP 1280×900)

`%TEMP%\vis19-probe2.py`, лог `%TEMP%\vis19-t-r2-probe.log`; A/B до/после CSS (`%TEMP%\vis19-probe3.py`,
лог `%TEMP%\vis19-t-r2-ab.log`; «до» = CSS из `88a5713` в копии собранного `env/`, дерево не менялось).

- **title-раскладка:** `l02[0]` — 3 формулы `.katex` = **40**, текст контекста = **40** (vars 56/40/32);
  `l16[12]` — 3 формулы `.katex` = **40**, контекст = **40**. Индикатора переполнения нет (до/после).
- **реальные заголовки тела:** `l04[25]` (autoShrink до полов 28/24/20) — H3 28 / `.katex` 28 (до фикса 20);
  `l05[18]` — H4 24 / `.katex` 24 (до 20); `l10[21]` — H3 28 / `.katex` 28 (3 формулы, до 20); `p4[14]` —
  H3 28 / `.katex` 28 (до 20). На сжатых слайдах формулы следуют переменным (28/24/20), а не дефолтам.
- **`.mtight`:** везде, где есть текст скриптов, min = **0,7·base** (≥ 0,5·base и < base). В вендорном
  `env/vendor/katex/katex.min.css` правил `.mtight` нет (0 вхождений; 0,7em даёт класс KaTeX `.sizing…{font-size:.7em}`) —
  формулировка ADR/README соответствует факту.
- **A/B переполнения:** на длинных `l04[25]`/`l05[18]`/`l10[21]`/`p4[14]` индикатор `deck-overflow` был видим
  **до и после** фикса (переполнение этих слайдов пре-существовало; не VIS-163 и не 02/16); `body.scrollHeight`
  вырос незначительно (3770→3774, 1665→1667, 3858→3869, 1640→1787). На 02/16 `over` = ∅ (раунд 1).
- **VIS-163 static/browser строже, не ослаблен:** `_math_page_problems` теперь сверяет `.katex` с
  **computed-кеглем контекста** и сам контекст — со своей CSS-переменной (`title`/`lead`/`h1-3`/`h4-6`/`body`);
  старые проверки (title `= titleVar`, body, `.mtight` ≥ 0,5·base, видимый текст ≥ N·k) сохранены; static
  проверяет базу body, все 8 scoped-селекторов, отсутствие `.mtight`/`hasKatex`/2N, порядок; браузер добавлены
  синтетика h3/h4/p на 02-1 и реальные `l04[25]`/`l10[21]`/`p4[14]` (H3), `l05[18]` (H4); мутанты
  (title-layout `.katex` 32 при 40, h3 `.katex` 32 при 56, размер в заголовке ≠ тексту, `.mtight` < 0,5·base,
  удаление/сброс scoped-правил, неверный порядок) — красные; позитивные пары (40/56/24) — зелёные.
- **Стражи VIS-132/86 не ослаблены:** `test_VIS09f::_vis132_static_problems` по-прежнему требует
  `.deck-canvas .katex = var(--slide-font-body)`, запрещает old title-правило, `.mtight`-правила, 2N/`hasKatex`,
  проверяет `_FONT_FACTS_JS` (`.mtight`, `katexBase`, `mtightMin`) и VIS-28-браузер; в D8-токенах `0.5em`
  заменён на факт `0,7·base` + контроль `0,5·base` (не удаление контроля: `≥ 0,5·base и < base` остаётся в
  VIS-28-браузере и VIS-163). `test_VIS11::vis86_problems` — те же токены D8 + прежние детекторы; мутант
  «D8 без математика = текст» сохранён.

### Прогоны раунда 2 (лёгкий контур)

- Docker `tests/test_VIS19.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider -rfEs`:
  `34 passed, 7 skipped in 192.18s (0:03:12)` (rc 0; skip — 7 браузерных тестов VIS-19 в контейнере без
  headless-браузера; `%TEMP%\vis19-t-r2-docker.log`).
- Chrome нативно `tests/test_VIS19.py -k browser -q -p no:cacheprovider -rfE`:
  `6 passed, 10 deselected in 113.07s (0:01:53)` (rc 0; `%TEMP%\vis19-t-r2-chrome.log`).
- Chrome нативно дополнительно `tests/test_VIS19.py::test_vis167_cascade_and_light_contour`:
  `1 passed in 56.92s` (rc 0; `%TEMP%\vis19-t-r2-vis167.log`).
- Свой мини-замер: см. выше (`%TEMP%\vis19-t-r2-probe.log`, `%TEMP%\vis19-t-r2-ab.log`, rc 0).
- Утечки: `http.server 8010` не запускался; чужие `8765` не трогались.
