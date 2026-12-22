# Tester · VIS-28 — баг «Примеры» (пункт-заголовок вне бокса) + хвосты VIS-25 (пины ENV-66 18/20, скролл l02@390)

Ветка `autonomous-merged`, база белого списка `d58cd1e`, реализация — `14e31fa` (кодер). Спека `specs/VIS-28.md`
с уточнениями формана `cef304d` (k≥1 в продолжении, k=0) и `34a92c0` (канон B: первый пункт-заголовок с индекса 0,
k=0 — не режем; `start` нового `<ol>`). Проверялись инварианты **VIS-199, VIS-200, VIS-201** лёгкого контура.

**Вердикт тестера: VIS-199 — PASS, VIS-200 — PASS, VIS-201 — PASS** (нарушений инвариантов не найдено; итоговый
PASS/FAIL — за ревьюером). Найдены только косметические расхождения в формулировках отчёта кодера (см. §8),
код и тесты не затронуты.

Окружение: нативно, Windows, `.venv-tests\Scripts\python.exe` (Python 3.13.3), pytest 9.2.0; `TEMP`/`TMP`/`TMPDIR`
= `site_out/vis28/tmp`. `site_build/` и сервер 8765 не пересобирались и не трогались; сборки тестера — в
`site_out/vis28/tester-build` (ignored). Docker, полный набор, перевыгонка фигур не запускались.

## 1. Что сделал тестер

- Независимо воспроизвёл факты своими скриптами (`site_out/vis28/tester_verify.py`, `tester_verify2.py`,
  `tester_p56.py`; ignored, артефакты — `site_out/vis28/tester_facts.json`, `tester-verify*.log`): своя сборка,
  свой скан-JS (по определению спеки, со словарём `boxType` продукта), мутант «старый рендер» через свой
  HTTP-обработчик, замеры ENV-61 `MEASURE`, сверка пинов с DOM, git-границы, байт-равенство функций.
- Прогнал все назначенные команды (логи — `site_out/vis28/tester-*.log`) и полный `tests/test_ENV61.py`.
- **Усилил `tests/test_VIS28.py`** (единственная правка тестов по существу): в `test_vis200_source_guards_intact`
  добавлены проверки, что `t57.source_problems` по-прежнему ловит **все** мутанты ENV-57a (`MUTATIONS_JS` — 9,
  `MUTATIONS_CSS` — 10) — это закрывает «0 ослаблений» и для ENV-57a, а не только для ENV-66/ENV-61. Число тестов
  не изменилось (12). Докстринг теста обновлён. `tests/README.md`: в строке VIS-200 уточнено «мутанты
  ENV-57a/66/61 ловятся», добавлен перевод строки в конце файла (переводы строк блока оставлены как в HEAD).
- Новый отчёт — этот файл. Коммит: `VIS-28: тесты VIS-199…VIS-201 и отчёт тестера` (без пуша).

## 2. Таблица инвариант → тест → результат

| Инвариант спеки | Тест / проверка | Результат |
|---|---|---|
| **VIS-199.1** скан 24 страниц: 0 пунктов-заголовков в боксах | `test_vis199_scan_all_pages`; независимый скан | **0 нарушений** на 24 страницах; 132 бокса (`.cell .markdown aside.box`), l02=18, l04=20, example в l02=11 |
| **VIS-199.2** l02-36 по эталону | `test_vis199_l02_cell36_dom`; независимый замер | 3 бокса «Примеры», по **3 li**; `ol[start="2"]` после бокса 1, `ol[start="3"]` после бокса 2, оба вне `.box`; далее `p` «Что это: …» вне бокса; 3-й бокс — next `hr` |
| **VIS-199.3** детектор краснеет на старом рендере | `test_vis199_detector_red_on_old_render`, `test_vis199_source_detector_mutants`; независимый мутант | мутант (`cut = null`): **ровно 2** нарушения (Sequential, Adaptive; cell 36; `boxIndex` 0 и 1); текущий `render.js` — 0; статический детектор: 6/6 мутантов красные |
| **VIS-199.4** общее правило, unit-синтетика | `test_vis199_unit_synthetic` | literal → `ol[start="4"]`; external → `ol[start="2"]`; `cycle_k1` → `ol[start="4"]`; `cycle_k0` и all-bold/k0_single остаются в боксе; text_item/two_par/dict_item — в боксе; closed (ul вне бокса); three (третий бокс не тронут, start 4→5) |
| **VIS-200.1** границы диффа, замороженные зоны | `test_vis200_scope_diff_and_frozen_bytes`; git-проверка | дифф ⊆ разрешённых путей; замороженные пути не в диффе; 24 ноутбука и `figures/**` байт-равны `d58cd1e` |
| **VIS-200.2** `render.js` только раздел боксов; guard’ы | `test_vis200_scope_diff_and_frozen_bytes`, `test_vis200_source_guards_intact`; независимая сверка | hunks только в разделе боксов; 7 функций + `BOX_TYPES`/`BOX_CONTINUERS`/`LEAD_TAIL` байт-равны; `ENV57a/66.source_problems == []`; `continuesBox(` в `applyBoxes` = 2 |
| **VIS-200.3** существующие JS-тесты зелёные | прогоны | ENV-66 **11 passed** (в составе 23 passed вместе с VIS-28); ENV-57a+ENV-40 **39 passed**; ENV-61 структурные 10 passed, полный **14 passed**; `KNOWN` не расширен |
| **VIS-200.4** счётчики | `test_vis200_counters`, `test_vis199_scan_all_pages`; манифест | 24 занятия, slides **512**, deck_slides **508**, 24 json, боксов **132** (l02=18, l04=20), example в l02=11 |
| **VIS-200.5** 0 ослаблений | `test_vis200_source_guards_intact` (теперь ENV-57a/66/61), diff | `test_ENV66.py` — ровно 2 строки-пина (−2/+2, assert’ов 41 = 41); мутанты ENV-57a 19/19, ENV-66 9/9, ENV-61 8/8 красные; VIS-28 6/6 + 3/3 |
| **VIS-201.1** пины ENV-66 18/20 по факту | `test_vis201_env66_pins_match_dom`; независимый замер | DOM `#app aside.box`: l02=**18**, l04=**20** — совпадает с пинами; старых `== 24`/`== 16` в этих assert нет |
| **VIS-201.2** CSS-правило + мутанты + браузер | `test_vis201_css_rule_and_mutants`, `test_vis201_overflow_390_and_1400` (light/dark); независимый замер | правило вне `@media`; мутанты «убрать»/«в @media»/`overflow-x: visible` красные; `t61.scroll_problems(css) == []`; l02@390 light/dark **375/375**, `over=[]`; l02@1400 1385/1385, `over=[]`; l08@390 — только `precalc-slider-inline`; l01/l04/p2@390 — 375/375, `over=[]` |
| **VIS-201.3** долг не заводится | `KNOWN` не расширен; причина узкая | `ENV61.KNOWN == {('l08', 390): 'precalc-slider-inline'}`; правило — одна строка CSS |

## 3. Факты независимой проверки (своя сборка `site_out/vis28/tester-build`, headless Chrome)

Сборка: rc **0**, вывод `env: lessons 24, slides 512`.

**Скан 24 страниц (light, 1400×900, реальный `render.js`), свой JS-детектор:**

- нарушений (пунктов-заголовков в `aside.box` любой вложенности) — **0** (`violations = {}`);
- боксов `#app .cell .markdown aside.box` — **132**; по slug совпадает с §2.3 (l01 16, l02 18, l03 7, l04 20, l05 7,
  l06 7, l07 4, l08 17, l09 5, l10 1, l11 2, l12 1, l13 3, l14 1, l15 1, l16 1, l17 3, p1 1, p2 7, p3 0, p4 7,
  p5 1, p6 1, p7 1);
- `#app aside.box` всего — **134** (разница 2 — см. §8);
- l02: типы боксов example **11**, exercise 2, walkthrough 1, warning 4.

**l02, ячейка 36 (`data-cell="36"`), свой замер:**

| бокс | label/type | дети | li | следующий сиблинг | после него |
|---|---|---|---|---|---|
| 1 | Примеры / example | OL | **3** | `OL start="2"` «Последовательные Тесты (Sequential Designs)», `inBox=false` | `P` «Что это: Дизайны, в которых да…», `inBox=false` |
| 2 | Примеры / example | OL | **3** | `OL start="3"` «Адаптивные Тесты (Adaptive Designs)», `inBox=false` | `P` «Что это: Наиболее гибкий тип д…», `inBox=false` |
| 3 | Примеры / example | OL | **3** | `HR` | `P` «Сводная Таблица для Сравнения» |

В `li` боксов 1 и 2 нет текста «Sequential Designs»/«Adaptive Designs».

**Мутант «старый рендер»** (`tail.tagName === 'OL' ? cutBoxHeadings(aside, tail) : null` → `null`, отдача
`/js/render.js` своим HTTP-обработчиком поверх своей сборки), l02: 18 боксов, ровно **2 нарушения**:
`example`, cell 36, `boxIndex` 0 — «Последовательные Тесты (Sequential Designs)»; `example`, cell 36, `boxIndex` 1 —
«Адаптивные Тесты (Adaptive Designs)». Положительный контроль на текущем рендере — 0.

**Пины ENV-66 против DOM:** `#app aside.box` на l02 = 18, на l04 = 20; в `tests/test_ENV66.py` — `== 18` и `== 20`,
строк `== 24`/`== 16` в этих assert нет.

**Замер ENV-61 `MEASURE` (свои прогоны, оба темы):**

```
l02@390-light  deSW=375 deCW=375 bodySW=375 bodyCW=375 readSW=375 readCW=375 over=[]
l02@390-dark   deSW=375 deCW=375 bodySW=375 bodyCW=375 readSW=375 readCW=375 over=[]
l02@1400-light deSW=1385 deCW=1385 bodySW=1385 bodyCW=1385 readSW=1385 readCW=1385 over=[]
l02@1400-dark  deSW=1385 deCW=1385 bodySW=1385 bodyCW=1385 readSW=1385 readCW=1385 over=[]
l08@390-light  deSW=450 deCW=375 bodySW=450 bodyCW=375 readSW=450 readCW=375 over=[…precalc-slider-inline, …precalc-slider-inline > select.precalc-select#precalc-72-scheme]
l08@390-dark   deSW=450 deCW=375 bodySW=450 bodyCW=375 readSW=450 readCW=375 over=[…precalc-slider-inline, …precalc-slider-inline > select.precalc-select#precalc-72-scheme]
l01@390-light  375/375 over=[]   l04@390-light  375/375 over=[]   p2@390-light  375/375 over=[]
l01@390-dark   375/375 over=[]   l04@390-dark   375/375 over=[]   p2@390-dark   375/375 over=[]
```

**Манифест:** lessons 24, slides 512, deck_slides 508, data-json 24.

**Детекторы и мутанты (свой прогон):** на текущих файлах `vis28_source_problems == []`, `vis28_css_problems == []`,
`ENV57a.source_problems == []`, `ENV66.source_problems == []`, `ENV61.scroll_problems == []`. Мутанты:
VIS-28 статический **6/6** красные, VIS-28 CSS **3/3**, ENV-66 JS **4/4**, ENV-66 CSS **5/5**, ENV-61 **8/8**,
ENV-57a JS **9/9**, CSS **10/10**.

**Границы (git):**

- `git diff --name-only d58cd1e..14e31fa`: `env/css/app.css`, `env/js/render.js`, `reports/coder-VIS-28.md`,
  `specs/VIS-28.md`, `tests/README.md`, `tests/test_ENV66.py`, `tests/test_VIS28.py` — все в §7.
  Правки тестера: `tests/test_VIS28.py`, `tests/README.md`, `reports/tester-VIS-28.md` — тоже в §7.
- Замороженные пути (`1. Дизайн и анализ экспериментов`, `figures`, `design`, `env/build.py`, `env/js/read.js`,
  `env/js/deck.js`, `env/vendor`, `site`, `course_viz`, `tests/test_ENV61.py`, `tests/test_VIS18.py`,
  `tests/test_ENV01.py`, `tests/allowlist_registry.py`) — diff пуст.
- `render.js`, hunks: `@@ -486,0 +487,23 @@` (новые функции перед `applyBoxes`), `@@ -529,0 +553 @@`,
  `@@ -530,0 +555,5 @@` (`applyBoxes`). Функции `continuesBox`, `boxLead`, `boxBody`, `boxElement`, `isSubhead`,
  `boxType`, `renderMarkdown`, константы `BOX_TYPES`, `BOX_CONTINUERS`, `LEAD_TAIL` — байт-равны `d58cd1e`;
  префикс до `function continuesBox(` и суффикс от `export function renderMarkdown(` равны.
- `app.css`: единственная вставка после правила `p:has(.katex)` (строка 924) — комментарий `VIS-28` (3 строки) +
  `.read .markdown li:has(.katex):not(:has(.katex-display)) { overflow-x: auto; overflow-y: hidden; }` (строка 928),
  вне `@media`; правило `p:has(.katex)` и пять правил ENV-61 не тронуты.
- `tests/test_ENV66.py`: 2 удалённые строки (`== 24`, `== 16`) и 2 добавленные (`== 18`, `== 20`) + комментарии
  в тех же строках; число `assert` — 41 в базе и 41 сейчас; прочие тесты/мутанты ENV-66 не менялись.

## 4. Прогоны (нативно; `TEMP`/`TMP`/`TMPDIR=site_out/vis28/tmp`, `-p no:cacheprovider`)

| Команда | Дословные последние строки |
|---|---|
| `tests/test_VIS28.py tests/test_ENV66.py -q` | `.......................                                                  [100%]`<br>`23 passed in 80.23s (0:01:20)` |
| `tests/test_VIS28.py -q` (после усиления тестера) | `............                                                             [100%]`<br>`12 passed in 50.80s` |
| `tests/test_ENV57a.py tests/test_ENV40.py -q -m "not slow and not aggregator"` | `.......................................                                  [100%]`<br>`39 passed in 87.31s (0:01:27)` |
| `tests/test_ENV61.py -q -k "css_rules or detector"` | `..........                                                               [100%]`<br>`10 passed, 4 deselected in 0.08s` |
| `tests/test_ENV61.py -q` (полный, 4 браузерные параметризации) | `..............                                                           [100%]`<br>`14 passed in 85.76s (0:01:25)` |
| `tests/test_VIS18.py tests/test_ENV01.py -q -k "vis155 or vis158 or ENV01E"` | `.............                                                            [100%]`<br>`13 passed, 36 deselected in 13.38s` |

Логи: `site_out/vis28/tester-vis28-env66.log`, `tester-vis28-final.log`, `tester-env57a-env40.log`,
`tester-env61-struct.log`, `tester-env61-full.log`, `tester-vis18-env01.log` (ignored).

**Гигиена процессов и временных файлов.** До прогонов (и после): `Get-CimInstance Win32_Process` показывает только
два прежних `python -m http.server 8765 --directory site_build` (PID 29828, 24392 — не трогались); процессов
`http.server 8010` нет (порт не занимался); в корне репозитория нет `tmp*`; новых фоновых серверов после прогонов нет.

## 5. Визуальная приёмка (`site_out/vis28-shots/`, ignored)

Просмотрены глазами (скриншоты кодера, 1400×900 и 390×900, light и dark):

- `l02-36-before.png`: янтарный бокс «Примеры» содержит **4** пункта; четвёртый — «4. Последовательные Тесты
  (Sequential Designs)» — **внутри** бокса (дефект воспроизведён).
- `l02-36-after.png`: бокс закрыт после третьего примера; ниже — «2. Последовательные Тесты (Sequential Designs)»
  обычным текстом **вне** бокса; «Что это: …» и дальнейший текст тоже вне бокса. Нумерация «2.» совпадает с исходником.
- `l02-36-after-2.png`: второй бокс — 3 примера адаптивных дизайнов; ниже — «3. Адаптивные Тесты (Adaptive Designs)»
  **вне** бокса.
- `l02-36-after-dark.png` / `l02-390-after-dark.png`: то же в тёмной теме, контраст и границы бокса в порядке.
- `l02-390-before.png`: внизу видна горизонтальная полоса прокрутки всей страницы (переполнение 409/375).
- `l02-390-after.png`: горизонтальной полосы внизу нет, колонка 390 px, текст и нумерация пунктов читаемы,
  переносы внутри бокса.

Оценка: визуально баг закрыт и в light, и в dark; скриншоты согласуются с машинными замерами (§3). Визуальная
приёмка — субъективное подтверждение; машинная проверка — в `test_VIS28.py` (скан DOM, мутант, `MEASURE`).

## 6. Оценка ограничения «k = 0 в продолжении не режется»

Правило (канон B) ищет **первый** пункт-заголовок с индекса 0: если он стоит на `k = 0`, список не режется вовсе;
если на `k ≥ 1` — режется с него, бокс закрывается. Следствия:

- Список из одних жирных названий (`all-bold`, `k0_single`) остаётся в боксе целиком — это защищает легитимные
  списки-перечисления и не даёт получить пустой бокс. Это осознанный компромисс, а не дефект.
- OL-продолжение, **начинающееся** с пункта-заголовка (документирующий кейс `cycle_k0`), остаётся в боксе.
  В корпусе 24 страниц таких списков **0** (независимый скан: пунктов-заголовков в боксах 0, в т. ч. вложенных),
  поэтому ограничение сейчас не проявляется.
- Риск ограничен будущим контентом: любой появившийся в корпусе пункт-заголовок в боксе — в том числе на k = 0 —
  немедленно ловится сканом `test_vis199_scan_all_pages` (обходит все `li` в `#app aside.box`, любой вложенности),
  так что тихая деградация невозможна; ограничение задокументировано unit-тестом (`cycle_k0`, `all_bold`).
- Правило не использует словари/номера уроков — только DOM-признак; эвристик по словам нет.

Вывод: ограничение приемлемо (низкий риск, есть машинный страж и документирующий тест); блокирующим не является.

## 7. Замечания по `start` нового `<ol>` (в рамках уточнения №2, не дефект)

`start` отрезанного `<ol>` берётся из ближайшего предшествующего сиблинга-`<ol>` бокса (`start + children.length`),
иначе — `start(list) + k`. Если предшествующий `<ol>` не связан с внешней нумерацией (другой список), номер
унаследуется от него — это свойство выбранного правила, зафиксированного уточнением формана. В корпусе правило
срабатывает только в l02-36 и даёт ожидаемые 2 и 3; оба пути (`external` → 2, `literal` → 4) покрыты unit-тестом.

## 8. Расхождения и наблюдения

1. **132 vs 134 боксов.** `#app .cell .markdown aside.box` = **132** (счёт §2.3), `#app aside.box` = **134**.
   Лишние 2 — по одному `aside.box[solution]` («Решение») на **p5** и **p6** внутри `<details>` **вне `.cell`**
   (summary «Эталон письменного вывода (раскройте после…», класс у `details` пустой). Это не боксы чтения и в
   счёт 132 не входят; ENV-66 считает `#app aside.box` (18/20 на l02/l04, где оба счёта совпадают). Скан нарушений
   VIS-199 идёт по всем 134 и даёт 0.
2. **Неточность формулировки в отчёте кодера:** там сказано «`aside.box[solution]` внутри `details.practice-solution`»;
   замер показывает обычный `<details>` (без класса `practice-solution`) с тем же summary. Только текст отчёта,
   на код/тесты не влияет.
3. **literal `start=4` vs l02 `start=2/3`** — не противоречие: в literal перед боксом нет сиблинга-`ol`
   (позиционный fallback 1 + 3 = 4), в l02-36 есть внешняя нумерация (2 и 3). Тесты и отчёт кодера согласованы
   с уточнением №2.
4. **Ветка `body.tagName === 'OL'`** в `applyBoxes` недостижима (body — `P` или null; OL идёт через `while`) — правка
   только в `while`, как согласовано уточнением формана.
5. **Буквальная строка спеки Т.4 п.4** про `3. **Новый раздел**` исправлена уточнениями `cef304d`/`34a92c0`
   (CommonMark даёт отдельный `ol[start=3]` из одного li → k=0); тесты проверяют обе ветки: `cycle_k0` (остаётся,
   документирующий кейс) и `cycle_k1` (режется, `start=4`).
6. Иных расхождений с фактами кодера нет: 18/20, 3/3/3, start=2/3, мутант 2, l02@390 375/375 (light+dark),
   l08@390 только known, счётчики 512/508/24 — воспроизведены независимо.

## 9. Что не проверялось

- Docker-контур, полный набор тестов (вне лёгкого контура), перевыгонка фигур, `python site/build_site.py` в
  `site_build/` (не пересобирался — его раздаёт 8765); сборка проверена в изолированных каталогах
  (`site_out/vis28/tester-build`, tmp pytest), rc 0.
- Человеческая приёмка заказчиком скриншотов (приложение к отчёту кодера).
