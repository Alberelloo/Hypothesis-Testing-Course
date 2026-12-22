# Тестер VIS-26, пакет 4 — лекция 04 «Множественное тестирование гипотез» (не ядро)

**Дата:** 2026-12-22 · **Роль:** тестер (лёгкий контур, не полный набор; Docker-тесты и `test_VIZ_figures -m slow` не запускались)
**Ветка/HEAD на входе:** `autonomous-merged`, `038d7fa` (кодер пакета 4: `b38187a`, `8e5ae13`, `46649aa`, `038d7fa`)
**База пакета:** `PKG_BASE = 92979cb` · **Спека:** `specs/VIS-26-04.md` (10e983e) + уточнение формана `65ee7be` (вариант A)
**Среда:** Windows, Python 3.13.3 (системный, нативно; playwright есть, Chrome `C:\Program Files\Google\Chrome\Application\chrome.exe` найден), `TEMP=TMP=TMPDIR=C:\v26t`, `PYTHONUTF8=1`. Docker/перевыгонка/пересборка отчёта не запускались.
**Правки тестов:** не потребовались (все инварианты спеки реализованы; код `tests/test_VIS26_04.py` и мастер-тестов не менялся). Изменён только этот отчёт.

## 0. Вердикт по инвариантам

| Инвариант | Вердикт | Коротко |
|---|---|---|
| **VIS-193.04** — покрытие/колода | **PASS** | 04 — `marked`, `draft=false`, 23 слайда (1 title / 22 text / 0 columns / 0 hero), 8 секций, TOC 22 (17 треб. + 5 служ.), покрытие 17/17, непокрытых 0; три блока (18/20/22) покрыты по `title`, `section` наследует «На какую метрику смотреть?»; c39/c41/c76/c78/c79 и все фигурные ячейки вне колоды; `_vis26_problems == []`; детекторы (пропажа слайдов 6/18/20/22, переименование bold-лида, ATX→TOC 23, метки c76/c78, метка фигурной c7) красные. |
| **VIS-194.04** — тексты/композиция/фигуры | **PASS** | 107 ячеек, 82 id (25 существующих id-less), 35 меток (23 slide + 12 fragment), 85 существующих + 22 новых md; 22 тезиса == §4 дословно (source/sha/tc/bold-лид/без ATX/2–5 пунктов/якорь `after`); `NUM_SOURCES` 98 токенов подтверждены (нормализация §4.3), лишних нет; 0 фигур в колоде; манифест l04 — 6 figures / 3 interact, sha фигур/кадров/ref == `PKG_BASE`; 12 static SVG + 126 interact + numbers.md/report/baseline/preview байт-в-байт `92979cb`. |
| **VIS-194.04 (Chrome, 1280×900)** | **PASS** | 23 слайда: layouts `title` 1 / `text` 22 / `hero` 0; `_page_contract_problems == []` (over = ∅); `SHRUNK_OK_04 = {}` (body 32px, title 48px); `FILL_DEBT_04` = 19 не-title слайдов `{1,2,3,5,6,7,8,9,10,11,12,13,14,15,16,18,19,20,21}`, минимум **0.186** на слайде 14; `minNonScript = 20`; `bodyClientWidth = 1824`; dots 23; «N / 23»; `blockText == section`; пилотные реестры 02/16 и реестры 01/03 не расширены. |
| **VIS-195.04** — производство | **PASS** (с оговоркой) | Слой VIS-26: keys `['01','16','03','04']`, `cells == {}`, marks **58** (24+21+13), new **77** (28+2+25+22), `INSERTED_CELL_IDS` +22; `_pinned_vis26_layer_errors == []`; `core_files_errors(keys=['04']) == []`; старшие слои — прежние счётчики (VIS07 8, VIS09C 39, VIS09F 19+2, VIS08A 46+4+18, VIS20 14+9, VIS22 12, VIS17 1, VIS25 24+21+22); манифест l04: `notebook_sha256 7ac02f7d…8327`, `cache_key e66127f5…3c9b`, `tool_sha256 732dc7b6…1458`, `_verify_lesson('l04') == []`, diff ⊆ `{sha, cache, figures, interact}`, имена фигур сдвинуты (c8/c60/c97; c18/c42/c88), sha содержимого == базе; ADR 0047 рев. 20 / 0034 рев. 14 / 0048 + «VIS-26, пакет 4»; allowlist 478; README обновлён. **Оговорка:** byte-equal отчёта/preview и fingerprint достигнуты нормализацией имён l04 в `tests/_facts.py` (см. §5–6) — проверка fingerprint/preview для l04 static ослаблена. |
| **VIS-196.04** — границы | **FAIL (по букве §8)** | `git diff --name-only 92979cb` = 167 файлов, из них **4 вне разрешённого §8 списка**: `tests/_facts.py`, `tests/test_ENV31.py`, `tests/test_VIS06.py`, `tests/test_VIS07.py`. Тест `test_vis196_04_boundaries` зелёный только потому, что сам `ALLOWED_DIFF_RX` расширен на эти файлы (строка 1005 `_facts`, 1004 `test_ENV31|test_VIS06|test_VIS07`) — то есть граница ослаблена в пользу реализации. Остальное в границах: ноутбук 04 — единственный изменённый ноутбук; практики, 01/02/03/16 и прочие 19 — равны `PKG_BASE`; существующие 85 ячеек 04 байт-в-байт (metadata кроме `slideshow` у 13); 22 новых md — ровно `{cell_type, metadata, source}`; TOC 22 / чтение 29 / ENV-06 g1=[80,81]; figures/l04 изменены ровно 133 пути (manifest + 3×2 static + 3×21×2 interact = 132 R100-переименования), лишних изменений в `figures/l04` нет; `course_viz/env/design/site/data` не тронуты; `research/`, `docs/design/voice-defense*`, `test_B13h` не тронуты; assert'ы ре-бейзлайн-узлов не уменьшены (REBASE_NODES_04 26 узлов). |

**Итог:** пакет по содержанию (193/194/195) проходит; **границы VIS-196.04 формально нарушены** четырьмя файлами, а VIS-194/195 достигнуты ценой узкой нормализации `_facts.py`, скрывающей дефект dev-артефакта `figures/viz/preview.html` (мёртвые ссылки на l04 static). Решение — за форманом (§6): задним числом легализовать 4 файла + завести долг/задачу на preview либо вернуть кодеру.

## 1. Ноутбук 04, слой, манифест, корпус — подтверждённые факты

- **04:** ячеек **107** (85 существующих + 22 md), id **82** (25 существующих без id), меток **35** (23 slide + 12 fragment; 13 существующих — все slide), колода **23** `marked`/`draft=false`: **title 1 / text 22 / columns 0 / hero 0**, уникальных `section` 8, фрагментов 12, фигур в колоде 0, героев `[]`; чтение 29, TOC 22 (17+5), покрытие **17/17** (`COVER` == `_covered_map`), непокрытых 0; `c39/c41/c76/c78/c79` (в сборке c48/c50/c98/c100/c101) и фигурные c8/c18/c42/c60/c88/c97 — вне колоды.
- **Корпус** (из `site_out/vis26-04-build/env/`): чтение **512**, колода **515**, layouts **title 176 / text 286 / columns 35 / hero 18** (сумма 515), героев **18** (список: l01[9,11,15], l02[1,2,3,4,8,9,14,24], l03[7,16,23,29,33], l16[10,15]), ячеек **1870**; 24 занятия.
- **Мастер:** `VIS26_DONE` = {02, 01, 16, 03, 04}, `'04' not in VIS26_DEBT`, сумма долга **186**, лекций в долге **12**; 01/02/16/03 не пострадали (26/28/18/40 слайдов — проверено тестами).
- **Манифест l04:** 6 static / 3 interact; `notebook_sha256 = 7ac02f7d8bdc4568c3111b69f71878ab44627e9d0d667b3a4c881e2e6e178327`, `cache_key = e66127f5f35bdfee0525009a532f2752f452522a84c9c3989fb367074bee3c9b`, `tool_sha256 = 732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458`; `requirements_sha256`/`docker_image_id` прежние; `_manifest_ok` True, `_verify_lesson('l04') == []`. Переименования: static c7→**c8**, c49→**c60**, c75→**c97**; interact c15→**c18**, c35→**c42**, c72→**c88**; 12 static SVG + 126 кадров/ref байт-в-байт `92979cb` (sha те же). diff манифеста ⊆ `{notebook_sha256, cache_key, figures, interact}`, `_strip_t(interact)` учитывает только тайминги.
- **`numbers.md` / `reports/viz-figures.json` / `tests/fixtures/viz-figures-baseline.json` / `figures/viz/preview.html`** — байт-в-байт `92979cb`; totals 212/206/6/35/400/25/1262, aspect 141/375.
- **ADR:** 0047 рев. **20**, 0034 рев. **14**, 0048 содержит «VIS-26, пакет 4» и токены VIS-193.04/VIS-196.04/FILL_DEBT_04; allowlist `len(flatten(BLOCKS)) == 478`; `tests/README.md` содержит `test_VIS26_04.py` и «VIS-26, пакет 4».
- **Дифф:** 167 файлов, из них 132 R100-переименования `figures/l04/**` (+1 manifest) и 4 вне §8 (см. §0/§5).

### 1.1 Выборочная сверка чисел с выводами (независимо от `_base_text` теста)

Взяты только `outputs` базовых ячеек (`git show 92979cb:…lecture.ipynb`), нормализация как §4.3:
`c62` 8/8 (0.208, 0.026, 0.033, 0.089, 0.519, 0.213, 0.387, 0.497); `c64` 8/8 (9155, +45.8%, 9345, +48.8%, 10653, +69.6%, 15858, +152.5%);
`c35` 6/6 (0.7%, 0.8%, 3.1%, 6.3, 3.8, 3.9); `c49` 7/7 (0.526, 0.040, 0.141, 0.559, 0.421, 0.409, 0.800);
`c77` 9/9 (1,237, 2,199, 4,947, 19,785, 1.8, 4.0, 16.0, 2.5%, 90%); `c72` 4/4 (5.1%, 0.1002, 0.1056, 11.3%);
`c75` 2/2 (8.6%, 2.26); `c42` 6/6 (0.006, 0.015, 0.246, 0.123, 0.062, 0.151); `c11` 2/2 (0.9241, 0.9231); `c47` 2/2 (0.285, 0.401).
`c27` (0.00512, 0.005) — в **source** markdown-ячейки (не в outputs) — допустимо: `NUM_SOURCES` в §4.3 сверяется по `source + outputs`; тест так и делает.
Симуляционные утверждения в тезисах помечены словом «Симуляция»; условия (независимость/PRDS/неравенство Буля) указаны в `formal`/`fwer`/`fdr`; новых чисел сверх лекции нет (все 98 токенов имеют источник).

## 2. Chrome-замер (1280×900, 23 слайда)

Основано на `site_out/vis26-04-shots/tester-browser-facts.json` (перезаписан моим прогоном `test_vis194_04_browser_fill_overflow` в составе `24 passed`) и на самом тесте:
layouts `{'title': 1, 'text': 22}`; over = ∅ (`_page_contract_problems == []`, indicator ни у одного слайда); `SHRUNK_OK_04 = {}` — `bodyVar` у всех `32px`, `titleVar` `48px`; `fill < 0.5` ровно у `FILL_DEBT_04` (19 слайдов), минимум **0.186** на слайде 14 (следующие 0.195 на 8/9/16); `minNonScript = 20`; `bodyClientWidth = 1824`; `dots = 23`, `numText = '{n+1} / 23'` (1 / 23 … 23 / 23); `blockText == section` для всех 23; `fill.min_ratio` в `design/tokens.json` == 0.5 (не понижен).

**Оценка долга.** `FILL_DEBT_04` зарегистрирован отдельным реестром в `tests/test_VIS26_04.py` (строки 183–186), не растворён в пилотных `FILL_BASELINE/SHRUNK_OK/FIGURE_TEXT_DEBT` (02/16) и не расширяет реестры 01/03; тест-храповик ловит рост долга (слайд 4 вне реестра), новое сжатие, overflow, сдвиг layout. Природа долга — осознанно короткие тезисные слайды (tc 216–576, без фигур/героев): 2–5 пунктов на 16:9 дают fill 0.19–0.44. Это **приемлемый зарегистрированный долг**, аналогичный `FILL_DEBT_01/03`; порог не снижался, лечение (уплотнение/добавление визуала) — отдельная задача, не пакет 4.

## 3. Визуальная оценка (просмотрено 8 скриншотов: 00-light, 01-light, 01-dark, 03-light, 06-dark, 15-light, 15-dark, 22-dark)

- Читаемость: заголовок, bold-лид и пункты списка хорошо различимы, подписи не налезают друг на друга и на текст; длинные пункты (слайд 15 — сценарии выборки; слайд 22 — «Заключение») переносятся по словам, без обрезания и горизонтального скролла (согласуется с over = ∅).
- Темы: light и dark — обе контрастны, фон/текст/акценты корректны, нижняя панель (название секции, точки 23, «N / 23», кнопки ← →, «К ячейке в чтении») видна в обеих темах.
- Замечание (не дефект по спеке, §11 Р1): у слайдов 18/20/22 подпись-footnote `section` — «На какую метрику смотреть?» (видно на 22-dark), тогда как title — «Заключение»/«6. Множественность и гейткипинг»/«Позиция курса по guardrail-метрикам». Это осознанное решение (покрытие по `title`, ближайший H2 в колоде); для UX выглядит как несоответствие футера заголовку — кандидат в отдельную задачу, не блокер.
- Пустое пространство ниже текста на text-слайдах — проявление зарегистрированного FILL-долга (см. §2), не обрезка/переполнение.
- Фигур и героев в колоде нет (0 везде) — это соответствует §2 спеки; сами static/interact-фигуры остались в чтении байт-в-байт базе (12+126 файлов).
- Автотестом «одна идея / эстетика» не проверяется; замечания выше — оценка тестера по скриншотам.

## 4. Оценка `tests/_facts.py` и мёртвых ссылок `figures/viz/preview.html`

**Что изменено в `tests/_facts.py` (diff от 92979cb, +74/−2):**
- `_L04_SHIFT_CELL` + `_l04_base_name` — перевод новых позиционных имён l04 (c8/c60/c97/c18/c42/c88) к базовым (c7/c49/c75/c15/c35/c72) в именах файлов/ячейках (не в sha-строках);
- `_l04_base_manifest` — копия манифеста l04 с базовыми именами (для fingerprint);
- `preview_text_normalized(html)` — в копии текста preview.html заменяет `../l04/c7-`→`../l04/c8-`, `c49-`→`c60-`, `c75-`→`c97-`;
- `preview_render_normalized(mod)` — `mod.render()` для `build_preview.py` с манифестом l04, возвращённым к базовым именам (подменяет `load_pilot`/`figure_aspect` только для l04);
- `report_fingerprint()` — по-прежнему пересчитывает отпечаток из 24 манифестов (не из отчёта), но манифест l04 перед хешированием нормализуется по именам.

**Насколько это ослабляет проверку.**
- *Fingerprint:* нормализация узкая — только слаг `l04`, только 6 известных ячеек, только поля `cell`/имена файлов; sha и содержимое не трогаются. Подмена sha/файла/новой фигуры/другого имени (не из карты) меняет fingerprint → будет пойман; `test_vis194_04_texts_composition_figures`/`test_vis195_04_production` независимо сверяют sha каждого файла с манифестом и байты с `PKG_BASE`. Существенного сокрытия реальных расхождений здесь нет.
- *Preview:* `preview_text_normalized` **скрывает реальный дефект артефакта**: сырой `preview.html` (байт-в-байт `92979cb`) ссылается на удалённые `../l04/c7-light.svg` и `../l04/c7-dark.svg` (на диске их нет — теперь `c8-*`). Мой независимый прогон `test_VIS06.preview_problems` по **сырому** тексту: **14 проблем** (2 «файл не существует» для c7-light/dark, 6 «нет `<img>` для файлов манифестов» c8/c60/c97, «повтор `<img>`», пары c8 не найдены); по нормализованному тексту — **0**. Гварды VIS-51/67/96/88a/99 (VIS-06/07/08a/25/20/22/09f) теперь проверяют только нормализованную копию, а `preview_render_normalized` сравнивает `preview.html` с рендером по базовым именам. Т.е. инвариант «preview.html актуален манифесту и все ссылки существуют» для l04 static фактически не проверяется.
- *Влияние на продукт:* `preview.html` — dev-инструмент (human preview фигур), не сайт/чтение/колода; сайт, deck и чтение строятся из ноутбука/outputs и работают (сборка/env-факты выше, визуал §3). `reports/viz-figures.json` от имён не зависит (только счётчики) и тоже байт-в-байт. `figures/build.py --verify` по манифесту проходит.

**Рекомендация (форман решает):**
1. **Признать `preview.html` дефектом dev-артефакта** и завести отдельную задачу (FIX): в задаче, где разрешён slow-контур, пересобрать `figures/viz/preview.html` (и при необходимости отчёт/baseline) штатным генератором по новому манифесту; после этого убрать `preview_text_normalized`/`preview_render_normalized` из `_facts.py` (или свести к отсутствию) и вернуть гвардам VIS-51/67/96/99 прямую проверку сырого preview; нормализацию fingerprint можно оставить как явно документированную (или тоже убрать после пересборки отчёта).
2. **Пока задача не сделана — держать нормализацию как зарегистрированный долг** с явной пометкой в тесте/отчётах, что она маскирует 2 мёртвые ссылки l04 static в preview; не расширять её на другие лекции и не трогать `design/tokens.json`/пороги.
3. По букве §8 (`tests/_facts.py` в §7.33 назван «без изменений», не входит в §8) и по факту `ALLOWED_DIFF_RX` в `test_VIS26_04.py` включает `_facts`, `test_ENV31`, `test_VIS06`, `test_VIS07` вопреки §8: **либо** форман вносит уточнение спеки (ретро-разрешение этих 4 файлов как необходимого следствия варианта A + byte-equal preview + переякоривания ENV31), **либо** пакет возвращается кодеру на сужение диффа/спеки. Как тестер я не подгонял `ALLOWED_DIFF_RX` и не удалял проверки — фиксирую нарушение.

Прочее по каскаду: `test_ENV31.py` (l04 c35→c42) — прямое переякоривание по уточнению A (приемлемо). `test_VIS07.py` расширил `baseline['after']` до `VIS-25`/`VIS-26` — это исправление устаревшего гварда: в `tests/fixtures/viz-figures-baseline.json` (и на `92979cb`) `after` уже равен `VIS-26`, т.е. старый assert на базе был красным; не ослабление пакета 4. `ENV-42a` индексы 04 62/63→78/79 в `test_AI_core_untouched.py` — фактический сдвиг после 22 вставок.

## 5. Прогоны (нативно, системный Python 3.13.3, `TEMP=TMP=TMPDIR=C:\v26t`, `PYTHONUTF8=1`)

Перед прогонами: `http.server` на 8010 не запущен (в `Win32_Process` только чужие `http.server 8765`, не трогал). После прогонов: в корне `tmp*` нет (предсуществовавший untracked `tmpfcqlui0u/` от 12:36 — до моей сессии — удалён; `git status --short` чист на момент отчёта). Полные логи — `site_out/vis26-04-shots/tester-logs/*.txt` (ignored).

| Прогон | Команда (сокращённо) | Последние строки |
|---|---|---|
| Основной пакет | `pytest tests/test_VIS26.py tests/test_VIS26_04.py tests/test_VIS26_01.py tests/test_VIS26_16.py tests/test_VIS26_03.py -q -m "not slow and not aggregator"` | `........................ [100%]` / **`24 passed in 73.92s (0:01:13)`** |
| AI-core (vis26) | `pytest tests/test_AI_core_untouched.py -q -k "vis26"` | `.. [100%]` / **`2 passed, 85 deselected in 10.73s`** |
| VIS09c | `pytest tests/test_VIS09c.py -q` | `25 passed in 22.20s` |
| VIS09f | `pytest tests/test_VIS09f.py -q -m "not slow and not aggregator"` | `19 passed in 117.68s (0:01:57)` |
| VIS27/28 | `pytest tests/test_VIS27.py tests/test_VIS28.py -q` | `20 passed in 55.02s` |
| VIS18/ENV01 | `pytest tests/test_VIS18.py tests/test_ENV01.py -q -k "vis155 or vis158 or ENV01E"` | `13 passed, 36 deselected in 14.11s` |
| B04 (полный) | `pytest tests/test_B04.py -q` (мой `-k t2` не совпал ни с одним именем → 20 deselected; прогнал файл целиком) | `20 passed, 1 warning in 32.96s` |
| Q11 | `pytest tests/test_Q11.py -q` (без `-m "not slow"`, поэтому подхватился slow-тест) | `FAILED tests/test_Q11.py::test_inv_5_full_non_slow_suite_exit_zero - Assertio...` / `1 failed, 12 passed in 35.89s` — **среда, не пакет**: slow-тест `test_inv_5_full_non_slow_suite_exit_zero` запускает весь non-slow набор и падает на сборе `tests/test_ENV02.py: ModuleNotFoundError: No module named 'websocket'` (системный Python без пакета websocket); 12 остальных Q11 — passed |
| VIS15 | `pytest tests/test_VIS15.py -q` | `14 passed in 35.78s` |
| VIS19/20/22/25 | `pytest tests/test_VIS19.py tests/test_VIS20.py tests/test_VIS22.py tests/test_VIS25.py -q -m "not slow and not aggregator"` | `37 passed in 239.87s (0:03:59)` |
| VIS08a (подмножество 04) | `pytest tests/test_VIS08a.py -q -k "vis99 or vis95 or vis96 or slideshow"` | `7 passed, 19 deselected in 5.35s` |
| Каскад (доп.) | `pytest tests/test_VIS09b.py tests/test_VIS09e.py tests/test_ENV06.py tests/test_ENV40.py tests/test_ENV66.py tests/test_ENV67.py tests/test_ENV31.py tests/test_VIS16.py tests/test_VIS17.py tests/test_VIS18.py -q -m "not slow and not aggregator"` | `178 passed in 257.96s (0:04:17)` |

`tests/test_VIS26_04.py`: **5 тестов** (`test_vis193_04_coverage_and_deck`, `test_vis194_04_texts_composition_figures`, `test_vis194_04_browser_fill_overflow`, `test_vis195_04_production`, `test_vis196_04_boundaries`); все прошли в основном прогоне (включая Chrome-замер). `test_VIZ_figures -m slow`, Docker, полный набор, перевыгонка — не запускались (запрещено контуром). `test_visual` содержимое: `tests/test_VIS26_04.py` — 1129 строк, новые инварианты с детекторами; проверка assert'ов ре-бейзлайн-узлов в `test_vis196_04_boundaries` зелёная.

**Не вакуумен ли VIS-195.04/196.04?** VIS-195.04 проверяет не только `== []`: явно сверяет `man['notebook_sha256'] == sha(nb) и != OLD`, `cache_key == _cache_key(...) и != OLD`, `_manifest_ok`, `_verify_lesson`, diff-поля, побайтовую сверку каждого static/interact-файла с `PKG_BASE` по sha из манифеста, имена по сдвигу (`_manifest_04_problems`), `fingerprint == _viz_fp(viz)`, ADR-ревизии/заголовки/токены, allowlist, README, детекторы подмены sha манифеста/слоя/ADR. VIS-196.04 проверяет точное множество путей `figures/l04` (133), равенство всех прочих ноутбуков/практик, побайтовое равенство 85 существующих ячеек, состав 22 новых, группы g1=[80,81], отсутствие меток у c39/c41/c76/c78/c79 и фигурных, замороженные каталоги, неуменьшение assert'ов, слой/мастер и мутант покрытия. Слабое место ровно одно — `ALLOWED_DIFF_RX` расширен шире §8 (см. §0/§4).

## 6. Расхождения (сводка)

1. **Границы VIS-196.04:** 4 файла вне §8 — `tests/_facts.py` (в §7.33 указан «без изменений»), `tests/test_ENV31.py`, `tests/test_VIS06.py`, `tests/test_VIS07.py`; `ALLOWED_DIFF_RX` в `test_VIS26_04.py` расширен на них же (строка 1004–1005). `test_ENV31` — переякоривание c42 по варианту A (приемлемо по смыслу уточнения); VIS06/07/_facts — нормализация имён l04 для fingerprint/preview.
2. **`figures/viz/preview.html`** (byte-equal `92979cb`) содержит 2 мёртвые ссылки `../l04/c7-light.svg`/`c7-dark.svg` (static c7→c8); сырой `preview_problems` = 14, нормализованный = 0. Дефект dev-превью, маскируется `_facts.preview_text_normalized`/`preview_render_normalized`; на сайт/чтение/колоду не влияет. Нужна отдельная задача с пересборкой preview/report/baseline (slow-контур) и снятием нормализации.
3. **`tests/_facts.py`** изменён вопреки §7.33; нормализация fingerprint узкая и sha-безопасная, нормализация preview — ослабляет проверку существования ссылок l04 static.
4. **Тесты сверх §7:** `test_ENV31.py` (в §7 не назван; покрыт уточнением A), `test_VIS06.py`, `test_VIS07.py`, `tests/_facts.py`; `ENV-42a` индексы 62/63→78/79 (не названы в §7, но нужны по факту сдвига); `test_VIS07` `baseline['after']` расширен на VIS-25/VIS-26 (латентный красный гвард на базе, т.к. baseline уже `after=VIS-26`).
5. **Среда:** Q11 slow `test_inv_5_full_non_slow_suite_exit_zero` падает на сборе `test_ENV02` из-за отсутствия `websocket` в системном Python (полный прогон не делался, это не пакет 4; 12 non-slow Q11 — passed). Docker/перевыгонка/full-набор — не запускались по контуру. Предсуществовавший `tmpfcqlui0u/` в корне удалён как мусор от прошлых прогонов.
6. **Мелочь:** в отчёте кодера указано 166 файлов диффа — фактически 167 (включает добавленный `tests/test_VIS26_04.py`; 132 R100-переименования подтверждены). У слайдов 18/20/22 подпись секции — «На какую метрику смотреть?» при других title (решение §11 Р1, UX-нюанс).

## 7. Что тестер не менял и что осталось

- Реализация, ноутбук, манифест, ADR, README, бэклог, PROGRESS — не правились. Тесты не правились (все инварианты и так отражены; подгонять/ослаблять не стал).
- Осталось на решение формана: легализация 4 файлов вне §8 (уточнение спеки) и задача на пересборку `preview.html` со снятием нормализации; UX-нюанс footer у 3 слайдов — при желании отдельной задачей.
- Коммит: `VIS-26: пакет 4 — тесты VIS-193.04…196.04 и отчёт тестера` (только `reports/tester-VIS-26-04.md`; не пушилось).

---

## Круг 2 — после FIX

**Дата:** 2026-12-22 · **Роль:** тестер (круг 2, лёгкий контур)
**Вход:** уточнения формана №2/№3 в `specs/VIS-26-04.md` (`4eac348`, `52329f4`); коммиты кодера круга 2: `04aa565` (preview/report пересобраны, нормализация `_facts` откачена, ENV31 ратифицирован), `e812ff7` (VIS08a fingerprint-строки возвращены к базе, отчёт кодера), `7c086ae` (логи), `0e5798e` (`test_VIS07` after-набор по факту), `5195726` (логи после уточнения №3); **HEAD `5195726`**. База пакета по-прежнему `PKG_BASE = 92979cb`.
**Правки тестов тестером:** не требовались. Изменён только этот отчёт.

### Вердикт круга 2

| Инвариант | Вердикт | Коротко |
|---|---|---|
| **VIS-193.04** | **PASS** | без изменений относительно круга 1: 23 слайда (1/22/0/0), 8 секций, TOC 22, покрытие 17/17, `_vis26_problems == []`, детекторы красные. |
| **VIS-194.04** | **PASS** | 107/35/22 md, 98 токенов, 0 фигур в колоде; **raw** `preview_problems == 0` (ссылки на фактические c8/c60/c97, старых c7-ссылок нет); report/preview пересобраны штатно и закреплены sha/fingerprint; Chrome-замер — без изменений (23 слайда, over = ∅, `SHRUNK_OK_04 = {}`, `FILL_DEBT_04` 19 слайдов, min 0.186 на 14). |
| **VIS-195.04** | **PASS** (строго, оговорка круга 1 снята) | Слой VIS-26: keys `['01','16','03','04']`, cells `{}`, marks 58, new 77, INSERTED +22; `_pinned_vis26_layer_errors == []`, `core_files_errors(keys=['04']) == []`; манифест l04: `notebook_sha256 7ac02f7d…8327`, `cache_key e66127f5…3c9b`, `_verify_lesson == []`; 12 static SVG + 126 interact + ref — sha содержимого == базе при новых именах (c8/c60/c97; c18/c42/c88), `numbers.md` и baseline байт-в-байт `92979cb`; отчёт: fingerprint `8b878a4b…caa8` (строгий пересчёт по 24 манифестам без нормализации), totals 212/206/6/35/400/25/1262, aspect 141/375; preview sha `d19993bc…829d`; ADR 20/14/0048; allowlist 478; README. |
| **VIS-196.04** | **PASS** | `git diff --name-only 92979cb` = **168** файлов; вне ратифицированного набора §8 (уточнения №2/№3) — **0**. В диффе нет `tests/_facts.py` и `tests/test_VIS06.py` (байт-в-байт `92979cb`). Единственные ратифицированные расширения §8: `tests/test_ENV31.py` (переякоривание interact c35→c42 по варианту A) и `tests/test_VIS07.py` (только after-набор `VIS-25`/`VIS-26` — латентный гвард: baseline `after=VIS-26` уже на базе); плюс факт круга 2 — `figures/viz/preview.html`, `reports/viz-figures.json`. 132 R100-переименования `figures/l04/**` + manifest; прочие ноутбуки/практики равны базе; 85 существующих ячеек byte-equal; g1=[80,81]; `course_viz/env/design/site/data` не тронуты; `research/`, `docs/design/voice-defense*`, `test_B13h` не тронуты; assert'ы ре-бейзлайн-узлов не уменьшены. |

**Итог круга 2: VIS-193.04…VIS-196.04 — все PASS.** Вердикт круга 1 (VIS-196.04 FAIL по букве §8 и оговорка к VIS-195.04 о нормализации) снят: замечания тестера круга 1 закрыты — preview/report пересобраны штатно по новому манифесту, нормализация `_facts.py`/`test_VIS06.py` откачена, сырой preview-инвариант снова строгий; `_facts.py` и `test_VIS06.py` совпадают с `92979cb` (не входят в `git diff`). §0–§7 выше — исторический отчёт круга 1.

### Проверено в круге 2 (независимые пробы и тесты)

- **`reports/viz-figures.json`:** sha256 = `cbbe2ed3de0a388f8e7a4c10b9810e915d3e1b9445799ba3c4b091e072e4e36b`; `fingerprint = 8b878a4b34bb915c6fcba4195a62123940be30bb9ae958aab417dd226e66caa8`; totals `{'lessons_with_figures': 23, 'static_figures': 212, 'static_svg': 206, 'static_png_heavy': 6, 'interact_sets': 35, 'interact_frames_svg': 400, 'interact_ref_svg': 25, 'svg_files': 1262}`; `aspect_non_d3 = {'static': 141, 'interact': 375}`. Отличается от `92979cb` только fingerprint (одна строка).
- **`figures/viz/preview.html`:** 25232 байта, sha256 = `d19993bcdfb74d4e0a1f10a78f35600e6da8dbea44c5bbd1500ae7d07adb829d`; 154 `<img>` (77 пар); ссылки `../l04/c8-*` ×2, `c60-*` ×2, `c97-*` ×2, старых `../l04/c7-*` — **0**; сырой `test_VIS06.preview_problems(...)` по текущему тексту и текущим манифестам — **0** (было 14 в круге 1).
- **`tests/_facts.py`, `tests/test_VIS06.py`:** идентичны `92979cb` (в `git diff --name-only 92979cb` отсутствуют); `report_fingerprint()` снова строгий пересчёт по 24 манифестам без нормализации; `preview_text_normalized`/`preview_render_normalized`/`_l04_base_manifest` в `_facts.py` нет.
- **`tests/test_VIS07.py`:** единственное отличие от базы — `baseline.get('after') in {…, 'VIS-25', 'VIS-26'}` (строгая проверка множеством фактических значений; `'*'`/любого значения нет); `baseline['after'] == 'VIS-26'` уже в `92979cb`.
- **`_norm_l04_for_fp` в `tests/test_VIS26.py`:** остался как helper для сверки *содержимого* манифеста l04 с базой (unshift имён → сравнение `figures`/`interact` без таймингов) в VIS17/VIS25/VIS26_01/VIS27; fingerprint и preview им не пользуются — `_viz_fp` строгий (`viz.fingerprint_of(viz.load_manifests())`), сырой preview проверяется напрямую. Это не ослабление fingerprint/preview.
- **Границы:** `git diff --name-only 92979cb` = 168 путей; автоматическая проверка против §8 + ратифицированные `tests/test_ENV31.py`, `tests/test_VIS07.py`, `figures/viz/preview.html`, `reports/viz-figures.json` → **0 путей вне**. `git diff --stat 92979cb`: `168 files changed, 3988 insertions(+), 561 deletions(-)`; 132 R100-переименования `figures/l04/**` + `manifest.json`.

### Прогоны круга 2 (нативно, Python 3.13.3, `TEMP=TMP=TMPDIR=C:\v26t`, `PYTHONUTF8=1`)

| Прогон | Команда (сокращённо) | Последние строки |
|---|---|---|
| Основной пакет | `pytest tests/test_VIS26.py tests/test_VIS26_04.py tests/test_VIS26_01.py tests/test_VIS26_16.py tests/test_VIS26_03.py -q -m "not slow and not aggregator"` | `........................ [100%]` / **`24 passed in 81.07s (0:01:21)`** |
| VIS07 | `pytest tests/test_VIS07.py -q -m "not slow and not aggregator"` | **`30 passed in 11.35s`** |
| VIS06 | `pytest tests/test_VIS06.py -q` | **`22 passed in 6.29s`** |
| VIS27/28 | `pytest tests/test_VIS27.py tests/test_VIS28.py -q` | **`20 passed in 55.36s`** |
| VIS18/ENV01 | `pytest tests/test_VIS18.py tests/test_ENV01.py -q -k "vis155 or vis158 or ENV01E"` | **`13 passed, 36 deselected in 14.46s`** |
| VIS09c | `pytest tests/test_VIS09c.py -q` | **`25 passed in 22.97s`** |

Логи — `site_out/vis26-04-shots/tester-logs/round2-*.txt` (ignored). `test_VIZ_figures -m slow` тестером не запускался (пересборку выполнял кодер); Docker/полный набор — нет. Утечек нет: `http.server 8010` не запущен, в корне `tmp*` нет, `git status --short` до правки этого отчёта пуст.
**Коммит круга 2:** `VIS-26: пакет 4, круг 2 — тестер: VIS-196.04 PASS (дифф 0 вне §8+ENV31/VIS07/report/preview; raw preview 0; fingerprint 8b878a4b…caa8; 24/30/22/20/13/25 passed)` — только `reports/tester-VIS-26-04.md`; не пушилось.
