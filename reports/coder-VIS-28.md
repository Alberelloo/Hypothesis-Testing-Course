# Coder · VIS-28 — баг «Примеры»: пункт-заголовок следующего раздела вне бокса + хвосты VIS-25 (пины ENV-66 18/20, скролл l02@390)

Ветка `autonomous-merged`, база `d58cd1e`; спека `specs/VIS-28.md` (`6e378cd`) с уточнениями формана
`cef304d` (k≥1 в продолжении, k=0) и `34a92c0` (канон B: первый пункт-заголовок с индекса 0, k=0 — не режем;
start нового ol). Коммит темы `VIS-28:` (без пуша). Инварианты VIS-199…VIS-201.
`site_build/` (сервер 8765) не пересобирался и не трогался; сборка «после» — `site_out/vis28-build` (ignored).

## 1. Что изменено

### Т.1. `env/js/render.js` (+29/−0; изменён только раздел боксов)

- После `isSubhead(p)` (строки 487–505) — две новые функции с комментариями `VIS-28`:
  - `boxHeadingItem(li)` (стр. 489): `LI` & `li.children.length === 1` & единственный ребёнок `P` &
    `isSubhead(p)` & `!boxLead(p)` — «пункт-заголовок» (один `<strong>` без словарной вводной).
  - `cutBoxHeadings(aside, list)` (стр. 496): среди прямых `li` (`list.children`) ищется **первый** пункт-заголовок
    с индекса 0 (`let k = 0`); если `k === 0` или не найден (`k >= items.length`) → `null` (список не режется);
    иначе новый `<ol>`; его `start`: ближайший предшествующий сиблинг-`OL` бокса — `start + children.length`,
    иначе `start(list) + k`; `li[k…]` переносятся в новый `<ol>` (`moved.appendChild(li)`), функция возвращает его.
- `applyBoxes`, цикл `while (tail && continuesBox(aside, tail))` (стр. 551–561): до `aside.appendChild(tail)`
  для `tail.tagName === 'OL'` вызывается `cutBoxHeadings(aside, tail)` (стр. 553); при отрезанном —
  `aside.after(cut)` (стр. 556), `tail = n`, `break` (бокс закрыт; продолжатели после заголовка не забираются).
  Число вхождений `continuesBox(` в `applyBoxes` — по-прежнему 2.
- Ветка `body.tagName === 'OL'` не вводилась: в текущем `applyBoxes` она недостижима (body — только `P` или
  `null`, OL всегда идёт через while) — согласовано уточнением формана.
- `continuesBox`, `boxLead`, `boxBody`, `isSubhead`, `boxElement`, `BOX_TYPES`, `boxType`, `renderMarkdown` —
  байт-равны базе (проверяет `test_vis200_scope_diff_and_frozen_bytes`).

### Т.2. `env/css/app.css` (+4/−0; одно правило + комментарий)

- После правила ENV-51 `p:has(.katex)` (строка 924) — комментарий `VIS-28` (стр. 925–927) и правило
  (стр. 928), вне `@media`:

```css
.read .markdown li:has(.katex):not(:has(.katex-display)) { overflow-x: auto; overflow-y: hidden; }
```

- Существующее правило `p:has(.katex):not(:has(.katex-display))` и пять правил ENV-61 не тронуты;
  `tests/test_ENV61.py` и `ENV61.KNOWN` (`{('l08', 390): 'precalc-slider-inline'}`) не менялись.

### Т.3. `tests/test_ENV66.py` (+2/−2, только две цифры-пина + комментарии)

- Стр. 242: `assert len(r["l02"]) == 3 and r["boxes"] == 18, r  # VIS-28: пересчёт после VIS-25 (переписать 02); до VIS-25 было 24`
  (было `== 24`).
- Стр. 248: `... and r["boxes"] == 20, r  # VIS-28: пересчёт после VIS-25; было 16` (было `== 16`).
- Остальные проверки ENV-66 (l02-строки, l04 takeaway, formula_scroll, colors_dom, source, мутанты) не менялись.

### Т.4. `tests/test_VIS28.py` (новый, 641 строка) и `tests/README.md` (+19)

12 тестов (имена содержат VIS-199/200/201):

| Тест | Что проверяет |
|---|---|
| `test_vis199_scan_all_pages` | 24 страницы чтения (реальный `render.js`, headless Chrome, 1400×900): 0 пунктов-заголовков в боксах (все `#app aside.box`, любой уровень вложенности); боксов по §2.3 (`#app .cell .markdown aside.box`): сумма 132, l02=18, l04=20, example в l02 = 11 |
| `test_vis199_l02_cell36_dom` | l02, яч. 36: три `aside.box[example]` «Примеры» по 3 `li`; у 1-го `next` — `ol[start="2"]` «Последовательные Тесты (Sequential Designs)», у 2-го — `ol[start="3"]` «Адаптивные Тесты (Adaptive Designs)», оба вне `.box`; за каждым — `p` «Что это: …»; 3-й бокс — 3 `li`, next `hr`; боксов в l02 = 18, example = 11 |
| `test_vis199_source_detector_mutants` | статический детектор `vis28_source_problems` чист на текущем `render.js` и краснеет на 6 мутантах (снять вызов разреза, снять k=0-guard, скан с k=1, убрать `aside.after(cut)`, снять `!boxLead`, ослабить `children.length === 1`) |
| `test_vis199_detector_red_on_old_render` | мутант `render.js` «старое поведение» (`const cut = null`) через HTTP-обработчик поверх `built_site.out/env`: скан l02 даёт ровно 2 нарушения (Sequential, Adaptive; яч. 36, `box=example`, индексы 0 и 1); положительный контроль на текущем `render.js` — 0; статический детектор на мутанте непуст |
| `test_vis199_unit_synthetic` | синтетика через `renderMarkdown`: literal → `aside.box[example]` (3 li) + `ol[start="4"]` + `p` (позиционный fallback); external (перед боксом `1. **Фикс.**`) → `ol[start="2"]` (внешняя нумерация); `cycle_k1` (`1. шаг`, `2. шаг`, `$$x$$`, `3. ещё шаг`, `4. **Новый раздел**`) → `ol[start="4"]` вне бокса, 1–2 и katex в боксе; `cycle_k0` и all-bold `1. **A** 2. **B** 3. **C**` и одиночный заголовок — остаются в боксе (k=0); текст/два абзаца/словарный жирный — в боксе; `closed` — `ul` после заголовка не забирается; `three` — третий бокс не затронут, start второго разреза 5 |
| `test_vis200_source_guards_intact` | `test_ENV57a/66/61.source_problems == []`; мутанты ENV-66 `MUTATIONS_JS`/`MUTATIONS_CSS` ловятся; мутанты пяти правил ENV-61 ловятся; `KNOWN` не расширен |
| `test_vis200_scope_diff_and_frozen_bytes` | дифф от `d58cd1e` (HEAD + рабочее дерево + untracked в specs/tests/reports/env) ⊆ §7; замороженные пути не в диффе; 24 ноутбука и `figures/**` байт-равны базе; `render.js` изменён только между `continuesBox` и `renderMarkdown`, защищённые функции байт-равны; `app.css` — ровно один вставленный блок (комментарий + правило Т.2, вне `@media`); `test_ENV66.py` — 4 строки диффа (2 минуса `== 24`/`== 16`, 2 плюса `== 18`/`== 20`) |
| `test_vis200_counters` | сборка: 24 занятия, `sum(slides) == 512`, `sum(deck_slides) == 508`, 24 `data/*.json` |
| `test_vis201_env66_pins_match_dom` | пины из `tests/test_ENV66.py` (regex по строкам assert) == 18/20; старых `== 24`/`== 16` в этих строках нет; фактический DOM l02/l04 (`#app aside.box`) == 18/20 |
| `test_vis201_css_rule_and_mutants` | правило `li:has(.katex)…` вне `@media` с `overflow-x:auto; overflow-y:hidden`; мутанты (убрать / в `@media` / `visible`) краснят детектор; пять правил ENV-61 и их мутанты целы; `KNOWN` прежний |
| `test_vis201_overflow_390_and_1400[light|dark]` | l02@390: `deSW<=deCW`, `body`, `.read`, `over == []`; l02@1400: без переполнения; l08@390: `deSW>deCW`, `over` только `precalc-slider-inline` (без katex/box); l01/l04/p2@390: без перегресса/переполнения |

`tests/README.md` — добавлен раздел «VIS-28 — баг бокса «Примеры»…» (инварианты VIS-199…201, состав проверок).

## 2. Факты DOM l02, яч. 36 (`OUs12ravYdAN`), headless Chrome 1400×900, light

Перед правкой (снято с текущего `site_build/env`, `render.js`/`app.css` байт-равны базе до правки):

- `#app aside.box` = 18; в яч. 36 три `aside.box[example]` «Примеры»; `:scope > ol > li` = **4 / 4 / 3**;
  последний `li` бокса 1 — `<p><strong>Последовательные Тесты (Sequential Designs)</strong></p>` (strongOnly),
  бокса 2 — `<p><strong>Адаптивные Тесты (Adaptive Designs)</strong></p>`; `nextElementSibling` обоих — `<p>`
  («Что это: …»); бокс 3 — 3 `li`, next `hr`.

После правки (`site_out/vis28-build/env`):

- `#app aside.box` = 18; в яч. 36 три бокса «Примеры»; `ol > li` = **3 / 3 / 3**; тексты `li` боксов не содержат
  «Sequential Designs»/«Adaptive Designs»;
- бокс 1: `nextElementSibling` = `ol[start="2"]` с одним `li` «Последовательные Тесты (Sequential Designs)»
  (`<strong>`), вне `.box`; за ним — `p` «Что это: Дизайны, в которых данные анализируются…» вне бокса;
- бокс 2: `nextElementSibling` = `ol[start="3"]` с одним `li` «Адаптивные Тесты (Adaptive Designs)», вне `.box`;
  за ним — `p` «Что это: Наиболее гибкий тип дизайнов…» вне бокса;
- бокс 3 — без изменений: 3 `li`, next `hr`;
- прямые дети `.markdown` яч. 36 (начало): `ol, p, p, p.subhead, ul, …, aside.box[example], ol[start=2], p,
  p.subhead, …, aside.box[example], ol[start=3], p, …, aside.box[example], hr, p.subhead, table`;
- l02: 18 боксов, `example` = 11 (в т.ч. 3 в яч. 36); l04: 20 боксов.

Скан 24 страниц (VIS-199.1): нарушений **0**; сумма боксов 132, по slug == таблице §2.3 (l02=18, l04=20).
Мутант «старый рендер»: **2** нарушения — «Последовательные Тесты (Sequential Designs)» и «Адаптивные Тесты
(Adaptive Designs)» в яч. 36 (boxIndex 0 и 1, `box=example`); на текущем рендере — 0.

Синтетика (VIS-199.4, факт): literal → `aside.box[example]`, `ol[start="4"]`, `p` (fallback `start(list)+k = 1+3`);
external (`1. **Фикс.**` перед боксом) → `ol[start="2"]`; `cycle_k1` → в боксе `ol` (2 li), `span.katex-display`,
`ol[start="3"]` (1 li), вне бокса `ol[start="4"]` «Новый раздел»; `cycle_k0` → `ol[start="3"]` с заголовком остаётся
в боксе; all-bold `A/B/C` и `k0_single` — в боксе; `two_par` — у первого li 2 дочерних `<p>`; `closed` → shape
`aside.box[example], ol[start=3], ul`; `three` → `… ol[start=4] … ol[start=5] … hr, aside.box[example]`, третий бокс
3 li без разреза.

Примечание к счёту боксов: `#app aside.box` на p5/p6 = 2 (второй — `aside.box[data-box="solution"]` внутри
`details.practice-solution` вне `.cell`, `closest('[data-cell]') === null`), поэтому всего `#app aside.box` = 134;
счёт §2.3 (и пины/счётчики 132) — по `#app .cell .markdown aside.box`. Детектор нарушений VIS-199 прогоняется по
**всем** `#app aside.box` (строже) — нарушений 0.

## 3. Факты 390 px и CSS (headless Chrome, `Emulation.setDeviceMetricsOverride` 390×900)

До правки (`site_build/env`), l02, light: `deSW=409, deCW=375` (+34), `bodySW=409, bodyCW=375`,
`readSW=409, readCW=375`, `over` = 40 путей (первый — `div.markdown > ol > li > span.katex`), т.е. строковая
формула KaTeX в tight-`<li>` яч. 62/96. Скриншот `l02-390-before.png` — видна нижняя горизонтальная полоса.

После правки (`site_out/vis28-build/env`), l02: light и dark — `deSW=deCW=375`, `bodySW=bodyCW=375`,
`readSW=readCW=375`, `over=[]`; l02@1400 — без переполнения (`over=[]`); l01/l04/p2@390 — `over=[]`,
`scrollWidth ≤ clientWidth`; l08@390 — `deSW>deCW`, `over` только `precalc-slider-inline` (KNOWN не расширялся).
`test_ENV61.scroll_problems(css) == []`, `test_ENV57a.source_problems(render, css) == []`,
`test_ENV66.source_problems(render, css) == []`.

Сборка «после»: `SITE_BUILD_DIR=site_out/vis28-build python site/build_site.py` →
`lessons: 24`, `playbook pages: 5`, `bank pages: 9`, `env: lessons 24, slides 512`, rc 0

```
playbook pages: 5
bank pages: 9
env: lessons 24, slides 512
```

## 4. Скриншоты (`site_out/vis28-shots/`, ignored, не коммитились)

| Файл | Что видно |
|---|---|
| `l02-36-before.png` | light 1400×900: янтарный бокс «Примеры» с «4. Последовательные Тесты (Sequential Designs)» внутри |
| `l02-36-before-2.png` | второй бокс «Примеры» с «4. Адаптивные Тесты (Adaptive Designs)» внутри |
| `l02-36-before-dark.png` | тёмная тема: то же (первый бокс + «4. …») |
| `l02-390-before.png`, `l02-390-before-dark.png` | 390 px: нижняя горизонтальная полоса прокрутки страницы |
| `l02-36-after.png` | light 1400×900: бокс закрыт после 3 примеров; «2. Последовательные Тесты (Sequential Designs)» — вне бокса |
| `l02-36-after-2.png` | второй бокс закрыт после 3 примеров; «3. Адаптивные Тесты (Adaptive Designs)» — вне бокса |
| `l02-36-after-dark.png` | тёмная тема: то же, «2. …» вне бокса |
| `l02-390-after.png`, `l02-390-after-dark.png` | 390 px: горизонтальной полосы страницы нет |

## 5. Прогоны (нативно; `TEMP/TMP/TMPDIR=site_out/vis28/tmp`, `PYTHONUTF8=1`, `-p no:cacheprovider`)

Перед прогонами: `Get-CimInstance Win32_Process` — `http.server 8010` не найден (занят только 8765, не трогали);
тесты поднимают эфемерные порты.

Дословные последние строки логов:

- `tests/test_VIS28.py tests/test_ENV66.py -q` → `23 passed in 79.55s (0:01:19)` (VIS-28: 12 тестов, ENV-66: 11).
- `tests/test_ENV66.py -q` (отдельно, после коммита) → `11 passed in 37.67s`.
- `tests/test_ENV57a.py tests/test_ENV40.py -q -m "not slow and not aggregator"` → `39 passed in 85.54s (0:01:25)`.
- `tests/test_ENV61.py -q -k "css_rules or detector"` → `10 passed, 4 deselected in 0.08s`.
- `tests/test_ENV61.py -q` (полный, включая браузерный скан 24×{1400,390}×{light,dark}) → `14 passed in 76.41s (0:01:16)`.
- `tests/test_VIS18.py tests/test_ENV01.py -q -k "vis155 or vis158 or ENV01E"`:
  - до коммита (рабочее дерево грязное): `1 failed, 12 passed, 36 deselected in 13.29s` —
    `test_vis158_diff_within_spec_and_required_paths`: незакоммиченные `env/css/app.css`, `env/js/render.js`,
    `tests/test_ENV66.py`, `tests/README.md`, untracked `tests/test_VIS28.py` попадали в «дифф VIS-18» как dirty‑дерево;
  - после коммита (чистое дерево): `13 passed, 36 deselected in 13.10s` (база — 13 passed).

## 6. Не ослаблено

- `tests/test_ENV66.py`: изменены только два пина 24→18 и 16→20 (+ комментарии); все проверки и мутанты
  (`MUTATIONS_JS`/`MUTATIONS_CSS`) не тронуты и прогоняются в `test_vis200_source_guards_intact` + зелёный ENV-66.
- `tests/test_ENV61.py`, `tests/test_ENV57a.py`, `tests/test_ENV40.py`, `tests/test_VIS18.py`, `tests/test_ENV01.py`,
  `tests/allowlist_registry.py` — не изменялись; `ENV61.KNOWN` не расширялся; пять правил ENV-61 не тронуты.
- Ноутбуки, `figures/**`, `design/**`, `env/build.py`, `env/js/read.js`, `deck.js`, `env/vendor/**`, `site/**`,
  `course_viz/**`, `TOOL_FILES` — не изменялись (проверка `test_vis200_scope_diff_and_frozen_bytes`).
- Новый `tests/test_VIS28.py` покрывает каждый пункт VIS-199/200/201; детекторы VIS-199/201 имеют мутантов.

## 7. Расхождения и решения (уточнения формана в `specs/VIS-28.md`)

1. **Т.4 п.4, литеральный пример** `**Вывод** … $$x$$ … 3. **Новый раздел**`: реальный markdown-it даёт
   отдельный `<ol start="3">` из одного `li` (display-формула на нулевой колонке закрывает список, как в ENV-66 l04).
   Заголовок на позиции k=0 → по правилу не режется. Уточнение `cef304d`: буквальное ожидание «вне бокса» ошибочно;
   ветка «продолжение через while» тестируется синтетикой `… $$x$$ … 3. ещё шаг\n\n4. **Новый раздел**` → OL start=3
   из 2 li, k=1 → новый `ol[start="4"]` вне бокса; случай k=0 в продолжении зафиксирован как «остаётся».
2. **Канон k=0** (уточнение `34a92c0`): искать первый пункт-заголовок с индекса 0; если он на k=0 — не резать список
   вовсе (all-bold `1. **A** 2. **B** 3. **C**` и OL-продолжение с заголовка остаются в боксе); если на k≥1 — резать.
   Код: `let k = 0; … if (k === 0 || k >= items.length) return null;`. Буквальное «скан с индекса 1» в Т.1 читается
   с этой поправкой; «ограничение правила» для all-bold-списка снято — такой список остаётся в боксе.
3. **start в литеральной синтетике**: без предшествующего сиблинг-`ol` формула даёт `start(list)+k = 1+3 = 4`,
   а не 2. По решению формана в тесте: синтетика с предшествующим `1. **Фикс**` → `ol[start="2"]` (внешняя нумерация),
   литеральная строка → `ol[start="4"]` (позиция). Для l02-36 факт — `ol[start="2"]` и `ol[start="3"]`.
4. **Ветка `body.tagName === 'OL'`** в текущем `applyBoxes` недостижима — разрез встроен в `while` до `appendChild`
   (п.2 спеки; согласовано уточнением).
5. **Счёт `#app aside.box` = 134 vs 132**: два `aside.box[solution]` на p5/p6 лежат в `details.practice-solution`
   вне `.cell`; §2.3 и счётчики 132/18/20 — по `#app .cell .markdown aside.box`; детектор нарушений — по всем
   `aside.box` (0 нарушений).
