# Ревью VIS-28 — баг «Примеры» (пункт-заголовок вне бокса) + хвосты VIS-25 (пины ENV-66 18/20, скролл l02@390)

**Ревьюер:** pro (лёгкий режим: чтение кода/спеки/отчётов, 4 скриншота, точечные нативные прогоны; широкие прогоны и Docker не запускались).
**Ветка:** `autonomous-merged`, HEAD `76423b4`. **База диффа:** `d58cd1e` (белый список VIS-28). **Дата:** 2026-12-22.
**Вход:** `specs/VIS-28.md` (6e378cd) + «Уточнение формана» `cef304d` + «Уточнение формана №2» `34a92c0`;
кодер `14e31fa` (`reports/coder-VIS-28.md`), тестер `76423b4` (`reports/tester-VIS-28.md`).

## ВЕРДИКТ: PASS

Реализация соответствует спеке с обоими уточнениями формана: правило границы бокса общее (DOM-признак пункта-заголовка,
без частных случаев), канон B соблюдён (`k=0` не режем, `k≥1` режем; `start` — внешняя нумерация либо `start(list)+k`),
CSS-правка — одно правило вне `@media`, пины ENV-66 пересчитаны по факту (18/20) без иных изменений, тесты VIS-199…VIS-201
не вакуумны (мутанты и реальный мутант-сервер), границы §7 и замороженные зоны соблюдены, визуально баг закрыт в обеих темах.
Ограничение «k=0 в продолжении не режется» и расхождение 132 vs 134 — не дефекты (обоснование ниже).

Обоснование PASS — не «тесты зелёные», а сверка критериев приёмки с фактами (ниже).

---

## 1. Что проверено лично

### 1.1. Код (`git diff d58cd1e..76423b4`)

| Файл | Факт (личная проверка) | Статус |
|---|---|---|
| `env/js/render.js` +29/−0 | `boxHeadingItem(li)` (стр. 489): `li.tagName==='LI' && li.children.length===1 && li.firstElementChild.tagName==='P' && isSubhead(li.firstElementChild) && !boxLead(li.firstElementChild)` — ровно определение Т.1. `cutBoxHeadings(aside, list)` (стр. 496): скан с индекса 0 (`let k = 0`), `if (k === 0 \|\| k >= items.length) return null;` (канон B: k=0 не режем), `moved.start` = ближайший предшествующий сиблинг-OL `start + children.length`, иначе `parseInt(list.start \|\| '1') + k`; `li[k…]` → `moved` (`moved.appendChild(li)`). В `applyBoxes` (стр. 551–561): `cut` считается для `tail.tagName === 'OL'` **до** `aside.appendChild(tail)`, при отрезе — `aside.after(cut); tail = n; break;` (бокс закрыт, продолжатели после заголовка не забираются), затем `el = tail`. `continuesBox`/`boxLead`/`boxBody`/`isSubhead`/`boxElement`/`BOX_TYPES`/`boxType`/`renderMarkdown` не тронуты (дифф: только 2 hunk’а — новые функции перед `applyBoxes` и вставка в `while`). | **PASS** |
| `env/css/app.css` +4/−0 | Одна вставка после `p:has(.katex)` (стр. 924): комментарий VIS-28 (3 строки) + `.read .markdown li:has(.katex):not(:has(.katex-display)) { overflow-x: auto; overflow-y: hidden; }` (стр. 928), вне `@media`. Существующее правило `p:has(.katex)` и пять правил ENV-61 не изменены; `tests/test_ENV61.py` и `KNOWN` не тронуты. | **PASS** |
| `tests/test_ENV66.py` +2/−2 | Дифф: только `== 24` → `== 18` (l02) и `== 16` → `== 20` (l04) + комментарии в тех же строках; других изменений нет. Число `assert` в файле 41 = 41 к базе. Остальные проверки/мутанты ENV-66 не тронуты. | **PASS** |
| `tests/test_VIS28.py` (новый, 649 строк, 12 тестов) | VIS-199: скан 24 страниц (реальный рендер, 1400×900), l02-36 точечно, статический детектор (6 мутантов), мутант-сервер «старый рендер» (ровно 2 нарушения), unit-синтетика (literal/ external/ cycle_k1/ cycle_k0/ text_item/ two_par/ dict_item/ all_bold/ k0_single/ closed/ three). VIS-200: `source_problems` ENV-57a/66/61 пусты, мутанты ENV-57a (9 JS + 10 CSS, усиление тестера), ENV-66 (4+5), ENV-61 (8) ловятся; границы диффа, байт-равенство 24 ноутбуков и `figures/**`, неизменность защищённых функций, только 2 строки-пина ENV-66; счётчики 24/512/508/24 json. VIS-201: пины 18/20 == DOM, CSS-правило + 3 мутанта, l02@390 (light/dark), l02@1400, l08@390 только `precalc-slider-inline`, l01/l04/p2@390. Детекторы не самоссылочные: статический детектор — позитивные проверки подстрок + 6 мутантов, браузерный скан — независимый JS по DOM с мутант-сервером (положительный контроль 0, мутант 2), браузерные замеры — `test_ENV61.MEASURE`. | **PASS** |
| `tests/README.md` | Блок VIS-28 с описанием VIS-199…VIS-201 и правилом CSS (19 строк). Косметика: перед заголовком блока две пустые строки — не дефект. | **PASS** |

### 1.2. Факты и инварианты (мои прогоны, нативно)

Окружение: Windows, `.venv-tests\Scripts\python.exe`, `TEMP`/`TMP`/`TMPDIR = site_out/vis28/tmp`, `-p no:cacheprovider`.
Перед прогонами проверено `Get-CimInstance Win32_Process`: процессов `http.server 8010` нет (только прежние 8765 — PID 29828/24392,
не трогались). После прогонов новых серверов нет, `git status` чист (до отчёта).

| Команда | Результат |
|---|---|
| `pytest tests/test_VIS28.py -q -p no:cacheprovider` | **12 passed in 47.06s** (лог `site_out/vis28/reviewer-vis28-tests.log`) |
| `pytest tests/test_ENV66.py -q -p no:cacheprovider` | **11 passed in 37.55s** (лог `site_out/vis28/reviewer-env66.log`) |
| `pytest tests/test_ENV61.py -q -k "css_rules or detector"` | **10 passed, 4 deselected in 0.09s** (лог `site_out/vis28/reviewer-env61.log`) |
| `pytest tests/test_VIS18.py tests/test_ENV01.py -q -k "vis155 or vis158 or ENV01E"` | **13 passed, 36 deselected in 13.65s** (лог `site_out/vis28/reviewer-registry.log`) |

Моим прогоном `test_VIS28.py` заново подтверждены (реальный headless Chrome + сборка pytest в tmp):
- **VIS-199.1**: скан 24 страниц — `violations == {}`; боксов по slug = `BOXES_BY_SLUG`, сумма **132**, l02=**18**, l04=**20**, `example` в l02=**11**.
- **VIS-199.2**: l02-36 — три `aside.box[example]` с label «Примеры», по **3 li**; `nextElementSibling` бокса 1 — `OL start="2"`
  «Последовательные Тесты (Sequential Designs)», бокса 2 — `OL start="3"` «Адаптивные Тесты (Adaptive Designs)», оба `inBox=false`,
  за каждым — `p` «Что это…» вне бокса; бокс 3 — `next` `HR`; «Sequential/Adaptive Designs» в `li` боксов нет.
- **VIS-199.3**: мутант «старый рендер» (`cut = null`) — ровно **2** нарушения (`example`, cell `36`, `boxIndex` 0 и 1, тексты заголовков);
  текущий `render.js` — 0. Статический детектор: 6/6 мутантов красные.
- **VIS-199.4**: unit-синтетика — `literal` → `ol[start=4]` (позиционный fallback 1+3, как требует уточнение №2 при отсутствии
  сиблинга-OL); `external` (предшествующий `1. **Фикс.**`) → `ol[start=2]` (внешняя нумерация); `cycle_k1` (OL start=3 из 2 li,
  заголовок на k=1) → в боксе 1–2 и `ol[start=3]` «ещё шаг», вне бокса `ol[start=4]` «Новый раздел»; `cycle_k0` и `all_bold`/`k0_single`
  остаются в боксе (документирующее ограничение); `text_item`/`two_par`/`dict_item` — в боксе; `closed` — `ul` после заголовка вне бокса;
  `three` — третий бокс не тронут, `start` 4→5.
- **VIS-200**: `ENV57a/66/61.source_problems == []`; все мутанты ENV-57a (9 JS + 10 CSS), ENV-66 (JS+CSS), ENV-61 (8) краснеют;
  дифф от `d58cd1e` ⊆ разрешённых путей; 24 ноутбука и `figures/**` байт-равны базе; `render.js` изменён только между
  `function continuesBox(` и `export function renderMarkdown(`; 7 функций + `BOX_TYPES` байт-равны; `continuesBox(` в `applyBoxes` = 2;
  `app.css` — единственная вставка (1 `{`, 1 `}`, вне `@media`); `test_ENV66.py` — 2 «−» и 2 «+»; счётчики 24 занятия / slides 512 /
  deck_slides 508 / 24 json. **VIS-201**: пины в `test_ENV66.py` = 18/20 и совпадают с фактическим DOM l02/l04, старых 24/16 нет;
  CSS-правило вне `@media`, 3 мутанта (убрать / в `@media` / `overflow-x: visible`) красные; `t61.KNOWN == {('l08', 390): 'precalc-slider-inline'}`
  (не расширен); l02@390 light и dark — `_fits` (375/375) и `over == []`; l02@1400 — без переполнения; l08@390 — переполнение только
  по `precalc-slider-inline`, без `katex`/`box`; l01/l04/p2@390 — без регресса.

Отдельно сверено вручную: `git diff --name-status d58cd1e..76423b4` — только 8 файлов, все ∈ §7
(`env/css/app.css`, `env/js/render.js`, `reports/coder-VIS-28.md`, `reports/tester-VIS-28.md`, `specs/VIS-28.md`,
`tests/README.md`, `tests/test_ENV66.py`, `tests/test_VIS28.py`); дифф замороженных путей (24 ноутбука, `figures`, `design`,
`env/build.py`, `env/js/read.js`, `env/js/deck.js`, `env/vendor`, `site`, `course_viz`, `tests/test_ENV61.py`, `tests/test_VIS18.py`,
`tests/test_ENV01.py`, `tests/allowlist_registry.py`) пуст; `assert` в `test_ENV66.py` 41 = 41. Реестр (в базе `d58cd1e`, не менялся):
блок VIS-28 между VIS-25 и VIS-18, `FROZEN` исключает VIS-28, порядок VIS-17 → VIS-22 → VIS-25 → VIS-28 → VIS-18; тесты реестра — 13 passed.

**Не перезапускалось мной (лёгкий режим):** полные `test_ENV57a.py + test_ENV40.py` (39 passed), полный `test_ENV61.py` (14 passed) —
по логам тестера; их стражи (`source_problems`, мутанты ENV-57a/61) покрыты моим прогоном `test_VIS28.py`. Сборка сайта — в изолированных
каталогах (`site_out/vis28-build`, `site_out/vis28/tester-build`, tmp pytest), rc 0 по отчётам кодера/тестера; `site_build` и 8765 не тронуты.

### 1.3. Визуальная приёмка (скриншоты `site_out/vis28-shots/`, просмотрены 4)

| Скриншот | Что видно | Статус |
|---|---|---|
| `l02-36-before.png` (1400×900, light) | янтарный бокс «Примеры» содержит **4** пункта; четвёртый — «4. Последовательные Тесты (Sequential Designs)» **внутри** бокса | дефект воспроизведён |
| `l02-36-after.png` (1400×900, light) | бокс закрыт после третьего примера (3 li); ниже — «2. Последовательные Тесты (Sequential Designs)» обычным текстом **вне** бокса; далее «Что это: …» и раздел вне бокса | баг закрыт |
| `l02-390-before.png` (390×900) | внизу страницы горизонтальная полоса прокрутки (переполнение) | дефект воспроизведён |
| `l02-390-after.png` (390×900) | горизонтальной полосы нет, текст и нумерация читаемы, переносы внутри колонки | баг закрыт |

Тёмные темы (`l02-36-after-dark.png`, `l02-390-after-dark.png`) и `l02-36-after-2.png` (второй бокс → «3. Адаптивные…» вне бокса)
описаны тестером как просмотренные; машинно обе темы проверены в моём прогоне `test_vis201_overflow_390_and_1400` (light/dark).

---

## 2. Критерии приёмки → доказательство → статус

| Критерий | Доказательство | Статус |
|---|---|---|
| **VIS-199.1** 0 пунктов-заголовков в боксах на 24 страницах | `test_vis199_scan_all_pages` — PASS в моём прогоне (0 нарушений, 132 бокса) | **PASS** |
| **VIS-199.2** l02-36 по эталону | `test_vis199_l02_cell36_dom` — PASS; скриншоты before/after | **PASS** |
| **VIS-199.3** детектор краснеет на старом рендере | `test_vis199_detector_red_on_old_render` (2 нарушения) + `test_vis199_source_detector_mutants` (6/6) — PASS | **PASS** |
| **VIS-199.4** правило общее, синтетика | `test_vis199_unit_synthetic` — PASS (все кейсы Т.1/Т.4 + уточнения №1/№2) | **PASS** |
| **VIS-200.1** границы диффа, замороженные зоны | `test_vis200_scope_diff_and_frozen_bytes` — PASS; ручная сверка `git diff --name-status` и замороженных путей | **PASS** |
| **VIS-200.2** `render.js` только раздел боксов; guard’ы | `test_vis200_scope_diff_and_frozen_bytes`, `test_vis200_source_guards_intact` — PASS (побайтное равенство 7 функций + `BOX_TYPES`; `continuesBox(` = 2) | **PASS** |
| **VIS-200.3** существующие JS-тесты зелёные | мой прогон: ENV-66 **11 passed**, ENV-61 структурные **10 passed**, VIS18+ENV01 **13 passed**; полные ENV-57a/ENV-40 (39) и ENV-61 (14) — по логам тестера; мутанты ENV-57a 19/19, ENV-66 9/9, ENV-61 8/8 — в моём прогоне `test_vis200_source_guards_intact` | **PASS** |
| **VIS-200.4** счётчики 512/508/132/18/20 | `test_vis200_counters` + `test_vis199_scan_all_pages` — PASS в моём прогоне | **PASS** |
| **VIS-200.5** 0 ослаблений | дифф `test_ENV66.py` −2/+2, assert’ов 41=41; тестер усилил ENV-57a-мутанты (9 JS + 10 CSS); `ENV61.KNOWN` не расширен; ни один тест не удалён | **PASS** |
| **VIS-201.1** пины ENV-66 18/20 по факту | `test_vis201_env66_pins_match_dom` — PASS; старых 24/16 в assert нет | **PASS** |
| **VIS-201.2** CSS-правило + l02@390 | `test_vis201_css_rule_and_mutants`, `test_vis201_overflow_390_and_1400[light/dark]` — PASS (375/375, `over=[]`; l08 — только known; l01/l04/p2 без регресса; l02@1400 ок) | **PASS** |
| **VIS-201.3** долг не заводится | причина узкая (inline KaTeX в tight-`li`), одно правило CSS, `KNOWN` не расширен | **PASS** |

---

## 3. Замечания (не блокирующие приёмку)

1. **Ограничение «k = 0 в продолжении не режется».** По канону B список, начинающийся с пункта-заголовка (k=0), не режется
   (`all_bold`, `k0_single`, `cycle_k0`). В корпусе 24 страниц таких случаев 0 (мой прогон скана: 0 пунктов-заголовков в боксах),
   если появятся — их поймает `test_vis199_scan_all_pages` (обходит все `li` в `#app aside.box`, включая k=0). Ограничение
   задокументировано unit-тестом `cycle_k0`. Приемлемо.
2. **132 vs 134 боксов.** 132 — `#app .cell .markdown aside.box` (счёт §2.3, по slug = `BOXES_BY_SLUG`); ещё 2 — `aside.box[solution]`
   на p5/p6 внутри `<details>` вне `.cell` (не боксы чтения). В отчёте кодера они названы `details.practice-solution` — в замере
   у `details` класса нет; расхождение только в тексте отчёта, на код/тесты не влияет. Не дефект.
3. **`start` нового `<ol>`** — внешняя нумерация по ближайшему предшествующему сиблинг-OL (`start + children.length`), иначе
   `start(list) + k`. Это выбранное уточнением №2 правило; в корпусе срабатывает только l02-36 (2 и 3), оба пути покрыты
   синтетикой (`external` → 2, `literal` → 4). Не дефект.
4. **Косметика `tests/README.md`**: две лишние пустые строки перед заголовком блока VIS-28. Не блокер.

---

## 4. Что не проверялось

- Docker-контур, полный набор тестов, перевыгонка фигур, `python site/build_site.py` в `site_build/` (его раздаёт 8765; сборка
  тестами идёт в tmp/`site_out`, rc 0 по отчётам кодера и тестера).
- Полные `tests/test_ENV57a.py`, `tests/test_ENV40.py`, `tests/test_ENV61.py` — в лёгком режиме не перезапускались (логи тестера:
  39 passed / 39 passed и 14 passed); их исходниковые стражи и мутанты перепроверены моим прогоном `test_VIS28.py`.
- Человеческая приёмка заказчиком.

**Итог: PASS.** Блокирующих замечаний нет; задача готова к закрытию форманом (обновление `docs/PROGRESS.md` и статуса в бэклоге).
