# Ревьюер VIS-09f — круг 1 (f1): stream на слайдах, hero по фактическому слоту, ADR 0047 рев. 10

**Задача:** VIS-09f, круг 1 (f1) — `specs/VIS-09f.md` (раздел «Круг 1 (f1, 2026-12-20)»), инварианты
VIS-130, VIS-132, VIS-133, VIS-134. **Ветка:** `autonomous-merged`, HEAD на входе `75efc86`.
**Коммиты темы:** `338be82` (спека f1), `77f983a` (кодер), `75efc86` (тестер). **База f1:** `8ebcf37`
(коммит, добавивший `specs/VIS-09f.md`). **Дата:** 2026-12-20.
**Роль:** ревьюер (`reviewer-vis09f`). Код, тесты, ADR, бэклог и PROGRESS не правились; записан только этот отчёт.

**Вердикт: PASS.**

Проверено не «тесты зелёные», а по существу: диффы и границы коммитов, независимый пересчёт фактов по
`site_build/env/data` (сборка после моего прогона `site/build_site.py`), независимый AST-дифф стражей,
Docker-регресс контура, Chrome-регресс, нативная сборка/токены и собственный холодный замер 16-14.
Блокирующих замечаний нет; замечания к объёму/отдельным задачам — в конце.

## Критерий → доказательство → статус

| Критерий (спека/инвариант) | Доказательство (моя проверка) | Статус |
|---|---|---|
| **VIS-130.** `deck.js::staticOutputs` отбрасывает `stream` и `execute_result` только с `data ⊆ {text/plain}`; `display_data`/`error`/`execute_result` с `text/html`/изображением остаются; `render.js`/`read.js` не тронуты | `git diff 8ebcf37 75efc86 -- env/js/deck.js`: изменён только `staticOutputs` (ветки `stream`, `execute_result` с `own(data,'text/plain') && keys.every(k==='text/plain')`, прежний widget-view); `render.js`/`read.js`/`app.css` — пустой дифф к `8ebcf37` (байт-равны); чтение в браузере сохраняет `pre.output` с `0.16679780437430508` и `pre.stream` | PASS |
| **VIS-130 (данные).** 184 stream-слайда, 77 слайдов с `execute_result`+`text/plain`, 5 только text/plain, 0 слайдов без содержимого; HTML-таблицы остаются | Независимый пересчёт по `site_build/env/data`: stream — **184**, `execute_result`+`text/plain` — **77**, только text/plain — **5**: `(l02,9,37)`, `(l10,2,7)`, `(l10,8,20)`, `(l10,11,30)`, `(l10,17,56)`; слайдов без markdown/изображения после фильтра — **0**; HTML: **118** выводов по всем `data.cells`, **114** на **73** слайдах (см. «Расхождения», п. 1); 02 stream `[9,11,12,14,15,16,18]`, 16 — `[7,13,15]`; outputs `2GdBVwDU2DAP` в `data.cells` сохранены | PASS |
| **VIS-130 (браузер).** `pre.stream`/`pre.output` = 0 на слайдах 02/16; `over(02)={1}`, `over(16)=∅`; 02-9 без сырого числа и с «115 520»; 16-13 с forest; чтение с сырым числом | Мой Chrome-прогон (16 passed, см. логи) и факты `site_out/vis09f/browser-stream-facts.json`: `over_l02:[1]`, `over_l16:[]`, `l02_9 {rawNum:false, has115520:true, stream:0, output:0}`, `l16_13` — видимая `b10d-estimate-dark.svg` 455×558, `reading_cell37 {outputs:["0.16679780437430508"], hasRaw:true, streams:1}`; мой холодный замер: 02-9 `rawNum:false`, `has115520:true`; 16-13 stream/output 0, forest видим | PASS |
| **VIS-130 (детекторы).** Вернуть stream/execute_result → красный; отбросить display_data/error/HTML → красный | `test_VIS09f.py::test_inv_vis130_static_js_and_reading_unchanged` (мутанты `no_stream`, `no_er`, `drop_dd`, `drop_error`, `drop_html`, правка `render.js`/`read.js`), `test_inv_vis130_browser_slides_and_reading` (бандл с identity `staticOutputs`: 02-9 снова `rawNum`, 02-15/16/18 снова `indicator`); зелёные в Docker/Chrome | PASS |
| **VIS-132.** Floor `title ≥ 2N` только при `.katex`; `.deck-canvas .katex` = `var(--slide-font-title)`; `.mtight`-правила/токена нет; VIS-28 байт-равен `8ebcf37`; ADR 0047 D8 рев. 10 фиксирует | `deck.js`: `name === '--slide-font-title' && hasKatex ? min * 2 : min` и `hasKatex = !!canvas.querySelector('.katex')`; `app.css`: `.deck-canvas .katex { font-size: var(--slide-font-title); }`, подстроки `.mtight` в CSS нет; `design/tokens.json` `slide.font` = ровно `{body, caption, lead, min, title}`, N=24; независимое AST-сравнение: `_FONT_FACTS_JS` и `test_vis28_29_browser_font_scale_and_overflow_indicator` байт-равны `8ebcf37` и `d33c2b8`; ADR 0047 D8 содержит `.katex`, `.mtight`, `0.5em`, `2N`, `VIS-28`, «пол `title ≥ 2N` — только на слайдах с `.katex`»; код в f1 не менялся (решение зафиксировано, VIS-28 не ослаблен) | PASS |
| **VIS-132 (браузер).** 16-14 48/24, 02-19 60/32, без переполнения, формулы на месте; детекторы floor/`.mtight` | Факты `browser-katex-facts.json`: 16-14 `{title:48px, body:24px, katex:9, minSize:24, indicator:false}`, 02-19 `{title:60px, body:32px, katex:4, minSize:32, indicator:false}`; мой холодный замер 02-19 — сразу 60/32 без переполнения; мой холодный замер 16-14 — см. «Замечания», п. 1 (до resize 52/24 + 4 px без индикатора, после resize 48/24); детектор снятия floor — `l11[5]` (пол связывает), `.mtight`-исключение/правка ADR/правка VIS-28 — красные (`test_inv_132_*`) | PASS |
| **VIS-133.** `SLIDE_HERO_HEIGHT_FRAC=0.65`, `SLIDE_HERO_BODY_H=790.4`, `_cell_figure_count`, `slot_w=min(canvas_w−2·pad, frac·body_h·aspect)`, `min_font·slot_w/900≥N`; hero ⟺ 1 фигурная ячейка & 1 изображение & tc≤280 & aspect>1.2 & font_ok; `min_font None` — как прежде | `env/build.py`: константы и формула в `_deck_layout`, условие `_cell_figure_count(cell, figures, interact) == 1`; `body_h` по токенам = 1080−2·96−64·1.15−24 = **790.4**; порог слота 1728 при aspect ≥ **3.3634**; `slide['figures'] = len(fig_idx)` не изменился; `SLIDE_FIG_VB = 900.0` | PASS |
| **VIS-133 (корпус/браузер).** hero `[]`, `l08[18]` → text (13.05 < 24), layouts 206/38/256/0, единственный переезд; 02-12/15/16 (2 изображения) и `c100` — text; браузер `l08[18]` `data-layout="text"` | Независимый пересчёт по данным сборки: hero **[]**, layouts `{title:206, columns:38, text:256}`, `l08[18]` text, aspect 1.778, `min_font` 12.854947, `slot_w` **913.46528**, `12.854947·913.465/900 = 13.047 < 24`; по старому слоту 1728 было бы 24.68 ≥ 24; `old_rule_heroes == [('l08',18)]` (переезд ровно один); у 02-12/15/16 клетки `figures` — список из **2** записей (`iGIwYXzdEJtL`, `wSztvHafQ2z0`, `Cqjv9hNrZXpa`), layout text; браузер: `browser-hero-l08-18-facts.json` `{layout:"text", w:434.906, min_font:12.854947, font_in_slot:6.2119}` | PASS |
| **VIS-133 (синтетика/детекторы).** Порог по слоту, 2 изображения → text, cap 1728, `min_font None` → hero; мутанты: 1728-слот, без «одного изображения», без `min(1728,…)` — красные | `test_inv_vis133_hero_formula_and_corpus` (синтетика: aspect 2 → порог 21.02, aspect 1.778 font 13 → text, aspect 3.9 font 12.6 → hero, font 12.4 → text; 2 изображения → text при `figures=1`; квадрат → text; `min_font None` → hero; мутанты build: 1728-слот → l08-подобная узкая фигура снова hero, без «одного изображения» → 2-изображенческая клетка hero, без cap → hero), `test_vis30_synthetic_layout_rules`, `test_inv_82_detector_hero_low_svg_font_caught` — зелёные (Docker) | PASS |
| **VIS-134 (границы).** Дифф темы ⊆ разрешённых путей f1; запрещённых путей нет | `git diff --name-only 338be82 75efc86` — **17 путей**, все ⊆ «Разрешённые пути f1»: `docs/decisions/0034-lecture-environment.md`, `docs/decisions/0047-visual-language.md`, `env/README.md`, `env/build.py`, `env/js/deck.js`, `reports/coder-VIS-09f.md`, `reports/tester-VIS-09f.md`, `tests/README.md`, `tests/test_ENV01.py`, `tests/test_VIS01.py`, `tests/test_VIS09a.py`, `tests/test_VIS09b.py`, `tests/test_VIS09c.py`, `tests/test_VIS09e.py`, `tests/test_VIS09f.py`, `tests/test_VIS11.py`, `tests/test_VIS13.py`; `git diff --name-only 8ebcf37 75efc86` добавляет только `specs/VIS-09f.md` (учётный, разрешён). Ноутбуки, `figures/**`, `design/**`, `course_viz/**`, `site/**`, `TOOL_FILES` (`tests/exec_helpers.py`), `reports/viz-figures.json`, `tests/test_AI_core_untouched.py`, `tests/test_VIS09d.py`, `tests/test_ENV58.py`, `tests/test_ENV68.py`, `tests/test_VIS08a.py`, `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md` — не в диффе | PASS |
| **VIS-134 (замороженные факты/счётчики).** c100 sha, `TOOL_SHA`, `reports/viz-figures.json`, `tool_sha256` прежние; 513/500, 20/16, 39/21, schema 2; `test_ENV01` +3/-0 | Сборка: `env: lessons 24, slides 513`; манифест: schema 2, чтение **513**, колода **500**, l02 20 / l16 16; помеченных ячеек 02 — **39** (116 ячеек), 16 — **21** (71 ячейка); `git diff` по замороженным путям пуст; `test_VIS134` пинит sha `c100-light/dark.svg`, `tool_sha256 = 25a05e1e…`, `TOOL_SHA`; `test_ENV01` от `8ebcf37`: `+3/-0`, блок VIS-09f ровно 4 строки (`specs/VIS-09f.md`, `tests/test_VIS09f.py`, отчёты, циклы) | PASS |
| **VIS-134 (стражи не ослаблены).** Точные allowlist-множества; VIS-28-токены, кортеж VIS-82 `('c15','c18','c100')`, VIS-79/80/83/99 не тронуты; `_vis13_guard_problems` | Независимый AST-дифф к `8ebcf37` (и к `d33c2b8`): `test_VIS09b.py` изменены/добавлены ровно 12 функций (`_cell_image_count`, `_hero_slot_w`, `_hero_data_problems`, `_hero_svg_checks`, `_hero_svg_font_problems`, `_svg_output_font`, `test_vis30_*` ×4, `_vis73_static_problems`, `_vis11_rebase_line`) = `_VIS09B_ALLOWED_FNS` минус pre-existing `test_vis28_29_browser…`; `test_VIS09c.py` — ровно 6 (`_cell_image_count`, `_hero_slot_w`, `_deck_of_svg`, `_vis82_problems`, `test_inv_vis82_hero_requires_svg_font_at_least_n`, `test_inv_82_detector_hero_low_svg_font_caught`) = `VIS09C_VIS09F_FNS` и добавления `_VIS09C_ALLOWED_FNS` (pre-existing `_vis78_problems` — от VIS-09d); `VIS09C_REBASELINE_FNS`/`VIS09C_VIS09D_FNS` не расширены; `vis82_cell_problems == []` (`'c15'`,`'c18'`,`'c100'` на месте, `c101` нет); VIS-79/80/83/99 и `C100_LIGHT/DARK`, `TOOL_SHA`, `REPORT_TOTALS` байт-равны `8ebcf37`; VIS-28 не изменён; `_vis13_guard_problems` требует `VIS09C_VIS09F_FNS` при правке `test_VIS09c.py` и ловит правку `test_VIS13.py` без неё; детекторы расширения allowlist, `return []` в guard/VIS-106, правки VIS-80 — красные; зелёное в Docker | PASS |
| **VIS-134 (база `test_ENV01`).** База переведена на `8ebcf37`, не ослабление | Воспроизведено: `git diff --numstat d33c2b8 8ebcf37 -- tests/test_ENV01.py` = **+6/-0** (VIS-09e-блок +1 строка `specs/VIS-09f.md` +2 комментария); старый guard с базой `d33c2b8` и ожиданием `+3/-0` на `8ebcf37` давал бы «добавлены не те строки»/`+6/-0`; новая база `8ebcf37` → текущее дерево `+3/-0` ровно, guard возвращает `[]`; VIS-09e-блок (4 строки) проверяется и в базе, и в текущем файле; детекторы удаления строки VIS-09e/VIS-09f и лишней строки — красные | PASS |
| **Ре-бейзлайны не ослаблены.** VIS-30/82/124/125/126/72/85/86/87/22/25/106 | `test_VIS09b.py` VIS-30: hero-условия проверяются по данным (`_hero_data_problems`, «ровно одно изображение»), факт `heroes == []`, `l08[18]` text с кеглем `< N` в фактическом слоте, синтетика порога/2 изображений/cap; VIS-73 rev 10; `_vis11_rebase_line` цепочка 8→9→10 (мутант VIS-22 → красный). `test_VIS09c.py` VIS-82: `all_heroes == []`, формула по `aspect`, `images == 1`, кортеж `('c15','c18','c100')` сохранён, мутанты `l08[18] text→hero`, `l02 c15→hero`, `02-12 (2 изображения)→hero` — красные. `test_VIS09e.py`: `POST_OVERFLOW {'l02':{1},'l16':set()}`, VIS-125 — 02-12/15/16 без переполнения (grid-проверки прежние), VIS-126 — `hero == []` + мутанты `text→hero`; allowlist-VIS-127 с веткой «добавлено только по allowlist». `test_VIS11.py`: ревизия 10, строка 10 истории, D8↔формула/`body_h=790,4`/stream/KaTeX, детекторы; `test_VIS01.py` — 5 вхождений rev 10, D1–D8/`range(1,9)` не тронуты; `test_VIS09a.py` — 4 вхождения; `test_VIS13.py` — `VIS09C_VIS09F_FNS` = 6. `tests/test_VIS09d.py` не тронут | PASS |
| **Документация.** ADR 0047 D8 рев. 10 (hero/stream/KaTeX, строка 10, VIS-22); ADR 0034 D3.1 — пометка (ревизия 4 сохранена); `env/README.md`, `tests/README.md` | Дифф ADR 0047: шапка «ревизия 10», D8 с формулой `slot_w = min(1728, 0,65·body_h·aspect)`, `body_h = 790,4`, «ровно одно изображение», stream-политикой, KaTeX-полом, строка VIS-22 «ревизия 10», добавлены VIS-130/132/133, строка 10 истории; строки 1–9 истории не изменены; ADR 0034: только пометка в D3.1 (шапка/остальное не тронуты); `env/README.md`: stream, hero, KaTeX-пол; `tests/README.md`: строка `test_VIS09f.py`, ревизия 10 в текущих описаниях, история правок VIS-09f; исторические записи не переписаны | PASS |

## Регресс — фактические логи

Среда: Windows, `.venv-tests\Scripts\python.exe` (нативно) и `course-tests:latest` (Docker); пакеты не
устанавливались; ноутбуки/фигуры не перевыгонялись; `research/` не трогался. Утечек `python -m http.server 8010`
до/после прогонов нет (единственные `http.server` — порт 8765, не трогались); headless-Chrome после прогонов не
осталось.

### Docker (10 файлов, `-m "not slow"`)

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS09f.py tests/test_VIS09b.py tests/test_VIS09c.py tests/test_VIS09e.py tests/test_VIS11.py tests/test_VIS01.py tests/test_VIS09a.py tests/test_VIS13.py tests/test_ENV01.py tests/test_AI_core_untouched.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Дословные последние строки:
```
SKIPPED [3] tests/test_VIS09f.py:535: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [6] tests/test_VIS09b.py:1725: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS09e.py:573: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [4] tests/test_VIS09e.py:431: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS09e.py:888: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS09e.py:1150: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
242 passed, 16 skipped in 1651.08s (0:27:31)
```
`rc=0`. (Тестер гонял 12 файлов — 286 passed/17 skipped; здесь по команде формана 10 файлов, без
`test_ENV68.py`/`test_VIS08a.py`, поэтому 242/16; `test_VIS09d.py` не входил в команду, но он байт-равен
базе и его неизменность проверяет VIS-127.)

### Chrome нативно (VIS-09f/b/e, `-k browser`)

Команда:
```
$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe -m pytest tests/test_VIS09f.py tests/test_VIS09b.py tests/test_VIS09e.py -k browser -q -p no:cacheprovider -rfE
```
Дословно:
```
................                                                         [100%]
16 passed, 47 deselected in 337.87s (0:05:37)
```
`rc=0`; факты перезаписаны в `site_out/vis09f/` (ignored).

### Нативно: сборка и токены (после Docker)

```
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 513
RC_BUILD=0
design/tokens.json: OK
RC_TOKENS=0
```

### Собственный холодный замер 16-14 (Chrome, свежий профиль, `Network.setCacheDisabled`, deep link без resize)

`read.html?view=slides&slide=14#l16`; `_headless()` тестера (`test_ENV26`), одноразовый temp-профиль; мой
скрипт вне репозитория. Дословные ключевые факты:
```
cold_first:              layout "text", title "52px", body "24px", katex 9, minSize 24, indicator false,
                         body.clientHeight 832 / body.scrollHeight 836 (координаты холста, +4 px), bodyH 832
cold_after_fonts_no_resize: то же: title "52px", body "24px", indicator false, 832 / 836
cold_after_resize:       title "48px", body "24px", indicator false, 832 / 832 (переполнения нет)
warm_l16_14 (чтение → слайды): title "48px", body "24px", indicator false, 832 / 832
l02_19_cold:             title "60px", body "32px", katex 4, minSize 32, indicator false
cold_l02_9:              rawNum false, has115520 true, stream 0, output 0
cold_l16_13:             stream 0, output 0, imgs: light w=0; dark b10d-estimate-dark.svg w=455.4 h=558.0
```
Это воспроизводит замечание тестера: первый рендер 16-14 (и состояние после `document.fonts.status ===
'loaded'` без resize) — title **52 px**, body 24, переполнение **+4 px** (`body.clientHeight` 832 vs
`scrollHeight` 836, `contentBottom` 836.25), индикатор переполнения не показан; после `resize` — 48/24,
переполнения нет; тёплый путь (шрифты уже загружены) — сразу 48/24; 02-19 холодный — сразу 60/32.

Причина (подтверждено кодом): `renderSlide()` в `env/js/deck.js` вызывает `autoShrink()` и затем
`contentOverflow()` до загрузки веб-шрифтов (`font-display: swap`, замер по fallback-метрикам), а перерисовки по
`document.fonts.ready` нет (поиск `fonts.ready` в `deck.js` — 0 совпадений). В f1 `renderSlide`/`autoShrink`/
`contentOverflow` не изменялись: в `env/js/deck.js` изменена только функция `staticOutputs` (это же показывает
дифф к `8ebcf37`); поведение восходит к VIS-09d/VIS-09e, не к VIS-09f.

## Оценка замечания тестера и расхождений

1. **Холодный deep-link 16-14 — НЕ блокирует PASS; отдельная задача.** Это пре-существующий дефект порядка
   «рендер → загрузка шрифтов» (`renderSlide → autoShrink` до `fonts.ready`), не внесён f1 и не входит в
   границы f1 (правка `renderSlide`/`autoShrink`/`contentOverflow` в f1 не разрешена — Т.1 f1 меняет только
   `staticOutputs`). Инвариант VIS-132 «16-14 48/24, без переполнения» подтверждён в установившемся состоянии
   (после загрузки шрифтов и перерисовки), тёплый путь — сразу 48/24; тёстер честно описал холодный путь и
   не «подгонял» факт: `_open_slide` в тесте после `document.fonts.status === 'loaded'` диспатчит `resize` —
   это приведение к установившемуся состоянию, а не подмена значения. Рекомендую зарегистрировать отдельной
   задачей **VIS-135** (свободно; VIS-15 уже занят инвариантом `tests/test_VIZ_figures.py`): «слайды: пересчёт
   `autoShrink` после `document.fonts.ready`; cold deep-link 16-14 — 4 px без индикатора», с браузерным
   тестом холодного deep-link (без resize) и без ослабления VIS-28/132. В f1 не чинится.
2. **HTML-таблицы: 114 против 118.** Спека (У.1) называет «118 `execute_result` `text/html`+`text/plain`
   (таблицы DataFrame) на 73 слайдах»; факт: **118** — по всем `data.cells[*].outputs` (включая ячейки вне
   слайдов), **114** — на слайдах (73 слайда). Фильтр HTML не затрагивает; тест VIS-130 пинит 114/73 как
   факт «остались на слайдах», 184/77/5/0 — как фильтр; моё независимое вычисление совпало. Расхождение
   текста спеки, не дефект кода; стоит поправить формулировку спеки (или зафиксировать в отчёте f2).
3. **Каскадная таблица спеки** не называла `_vis13_guard_problems` и проверки VIS-126 (`hero == []`);
   кодер обновил их без ослабления: `_vis13_guard_problems` теперь требует `VIS09C_VIS09F_FNS` при правке
   `test_VIS09c.py` (плюс тестер добавил детекторы в `tests/test_VIS09f.py::_guard_problems`), VIS-126 ждёт
   `heroes == []` и ловит мутанты `l08[18] text→hero`, `l02[19] text→hero`. Проверено по коду и прогонами.
4. **Детектор KaTeX-пола на `l11[5]`.** На 16-14 снятие пола не меняет исход (слайд и сам останавливается на
   title 48 = 2N/body 24), поэтому детектор VIS-132 снимает floor в копии бандла и проверяет самый длинный
   текстовый слайд с формулой (`l11[5]`), где пол связывает: `.mtight` уходит ниже N×k. Это корректный
   выбор; не ослабление.
5. **`_open_slide`: `.deck-cell` → `.deck-title` + `resize` после `fonts.ready`.** Замена ожидания корректна:
   на 12 пустых title-слайдах 02/16 нет `.deck-cell`, старое ожидание всегда упиралось в 20-секундный таймаут
   (не проверяя ничего); `.deck-title` есть на любом слайде, `renderSlide` синхронный. Инварианты не
   менялись; браузерный прогон ускорился. `resize` — см. п. 1. Замечание необязательное: в тексте теста стоит
   явно писать, что браузерные проверки измеряют установившееся (тёплое) состояние, а холодный deep-link — в
   отдельной задаче.
6. **Allowlist'ы.** `_VIS09B_ALLOWED_FNS` и `_VIS09C_ALLOWED_FNS` помимо новых имён VIS-09f содержат по одной
   пре-существующей записи прошлых задач (`test_vis28_29_browser_font_scale_and_overflow_indicator` от VIS-09e;
   `_vis78_problems` от VIS-09d). Добавления VIS-09f совпадают с независимым AST-диффом ровно; важно, что
   VIS-28/29-токены по-прежнему проверяются (в `_vis09b_guard_problems` — для своей функции, плюс
   байт-равенство в VIS-132) — это не ослабление. `VIS09C_VIS09F_FNS` = 6 функций точно.
7. **Тестер: `VIS-09f` — 11 тестов**, оба коммита (`77f983a`, `75efc86`) в границах f1; тестер добавил только
   факты HTML 114/73, браузерный детектор identity `staticOutputs`, детекторы `_vis13_guard_problems`, смену
   ожидания `_open_slide` и докстринги — ни один инвариант/детектор не ослаблен (сверено по диффу `75efc86`).

## Итог

VIS-130, VIS-132, VIS-133, VIS-134 — **PASS**. Реализация соответствует спеке f1 (Т.1–Т.4), выходов за
разрешённые пути нет, стражи не ослаблены, сборка/токены зелёные, Docker 242 passed / 16 skipped, Chrome
16 passed, факты пересчитаны независимо и совпали (184/77/5/0; 114/73 HTML; 184 stream; hero `[]`, layouts
206/38/256/0; `l08[18]` text 13.05 < 24; 16-14 48/24; 02-19 60/32; браузер `l08[18]` w=434.91 → 6.21).
Единственное наблюдение — пре-существующий холодный deep-link 16-14 (52/24 + 4 px без индикатора до resize) —
не блокирует f1 и выносится отдельной задачей VIS-135. **Вердикт: PASS** (круг 1 f1).

---

## Круг 2 (f2, 2026-12-20) — вердикт

**Задача:** VIS-09f, круг 2 (f2) — разбивка 02-1/16-14, 4 метки, 15 `metadata.id`, слой `PINNED_EDITS_VIS09F`,
перевыгонка 02/16. **Спека:** `specs/VIS-09f.md`, раздел «Круг 2 (f2, 2026-12-20)».
**Ветка:** `autonomous-merged`, HEAD на входе `3d4481e`; база f2 `1ab6539`. **Коммиты темы:** `35bab50` (спека f2),
`24eda7b` (кодер, 19 файлов, +2023/−501), `3d4481e` (тестер, 3 файла). **Роль:** ревьюер (`reviewer-vis09f-f2`);
правился только этот отчёт; код/тесты/ноутбуки/фигуры не трогались, перевыгонка не запускалась, пакеты не
устанавливались. **Дата:** 2026-12-20.
**Окружение:** Docker `course-tests:latest` (регресс), нативно `.venv-tests\Scripts\python.exe` (Chrome, сборка сайта,
токены). Навыки `course-pipeline`, `stats-review`, `lecture-authoring`, `visual-design` загружены.

**Вердикт: FIX.** VIS-128, VIS-131, VIS-144, VIS-146, VIS-134 — PASS; **VIS-145 — FAIL** (блокирующее замечание Б-1:
слой `PINNED_EDITS_VIS09F` не ловит мёртвую запись/снятие роли у трёх fragment-записей без `id`/`sha256`). Плюс два
мелких замечания (М-1, М-2). Сами по себе факты f2, числа корпуса, разбивка, метки, `metadata.id`, перевыгонка и
границы подтверждены независимо и совпали с отчётами; регресс зелёный.

### Критерий → доказательство → статус

| Критерий (спека/инвариант) | Доказательство (моя независимая проверка) | Статус |
|---|---|---|
| **VIS-128 — разбивка 02-1/16-14 байт-в-байт.** 02-1 = 3, 16-14 = 2; `'\n\n'.join(частей) == исходный source`; новые ячейки markdown с `metadata={id, slideshow: slide}`, без outputs/счётчика; 02-19 не разбит; чтение 513 (30/19), колода 503 (22/17), ячеек 118/72; заголовки по правилу | Независимый скрипт по `git show 1ab6539`/HEAD: 02 116→**118**, 16 71→**72**; `'\n\n'.join(...) == source` базы — **True** для 02 (`uXne4pn7mQgA` = P0+P1, `-2` = P2, `-3` = P3+P4) и 16 (`b10d-estimate-res-md` = Q0, `-2` = Q1+Q2); sha256 source: 02 `f5e12c6f…02bd7`/`9acd9165…68d514`/`2f8b6d21…ed839cd1`, 16 `8b0f516f…9394a`/`5003a919…6bfe` — совпали с Т.1; новые ячейки — ключи ровно `{cell_type, metadata, source}`, metadata ровно `{id, slideshow:{slide_type:slide}}`; 02-19 (`c110`): source = база, `metadata.id=c110`, `slideshow=slide`, `text_chars` **815**, титул «Итоги»; `build.build_lesson_data`: чтение **30/19**, колода **22/17**; заголовки 02-1/2/3 = «Идеальное тестирование» / «Ключевая идея РКИ заключается в случайном распределении участников» / «Идеальное тестирование» (528/705/488), 16-14/15 = «Что получилось» (426) / «Пример: корпус A/B-тестов компании» (702); `test_inv_vis128_split_bytes_titles_and_counts` (мутанты текст/число/ATX/id/slideshow/02-19) — Docker зелёный | PASS |
| **VIS-131 — 4 метки `fragment`, 8 пустых title-слайдов.** `ux2SehMCKRT6`, `ZM2mdk8vdkwn`, `0TbNDT6sd4LV`, `ObB5JDRHXL_Z` — fragment, source не тронут; помеченных 44/23; пустых 02 `{4,8,9,15}`, 16 `{1,2,5,6}`; `text_chars` 231/860/262/100; браузер — без переполнения | В HEAD метки `fragment` ровно у 3 ячеек 02 и `ObB5JDRHXL_Z` (16); source всех 4 равен базе (дифф существующих ячеек: только 15 `id`, 4 `slideshow`, 2 source-разбивки); помеченных: 02 **44** (slide 22/fragment 22), 16 **23** (17/6); пустых ровно 02 `{4,8,9,15}` / 16 `{1,2,5,6}` = **8**; `text_chars` 02-5=231, 02-12=860, 02-19=262, 16-4=100; Chrome (мой прогон, факты `browser-marks-facts.json`): на всех 39 слайдах `indicator=false`; `browser-overflow-facts.json` (мой прогон VIS-09d browser): `over(02)=[]`, `over(16)=[]`; `SHRUNK_OK` = 02 `{10,12,13,17,21}` (52/24, 52/24, 60/32, 60/32, 60/32), 16 `∅`; 02-12 — 52/24; `test_inv_vis131_marks_and_empty_slides`, `test_inv_vis131_browser_marks_no_overflow` + мутанты — зелёные (Docker/Chrome) | PASS |
| **VIS-144 — 15 аддитивных `metadata.id` 02.** c6,c15,c18,c33,c34,c39,c40,c75,c76,c77,c99,c100,c102,c107,c110; 116+71 прежних data-id сохранены; дублей нет; 16 — без изменений id; манифесты валидны; поведение сборки не изменилось | Независимый обход: у 15 базовых индексов (6,15,18,33,34,39,40,75,76,77,99,100,102,107,110) `metadata.id` = `cN`; source и прочие metadata этих ячеек равны базе; все **116** прежних data-id 02 и **71** — 16 сохранены по порядку (`_data_ids`), дублей нет (118/72 уникальных); 16 изменена только метка `ObB5JDRHXL_Z`; в 02 прочих изменений, кроме 15 `id`, 4 `slideshow` и 2 source-разбивки, нет; `build_lesson_data` `data.cells[*].id` совпал с data-id ноутбуков; все ссылки манифестов l02/l16 (`c15,c18,c34,c40,c76,c100,…`) существуют; `test_inv_vis144_metadata_ids_15_cells` + мутанты (удаление/подмена/дубль/перестановка/16) — зелёный (Docker) | PASS |
| **VIS-145 — слой `PINNED_EDITS_VIS09F`: 19 записей + 2 новые ячейки; сцепление без ослабления; мёртвая запись — красная** | Структура: `PINNED_EDITS_VIS09F`: 19 cells (15 id + 3 fragment + 1 sha `uXne4pn7mQgA`) + 2 new (`uXne4pn7mQgA-2/-3`, якоря и sha по Т.1); `PINNED_EDITS_VIS09C` — **39** (20 slide / 19 fragment); `INSERTED_CELL_IDS` +3 (всего 20); `_pinned_vis09f_layer_errors`/`_pinned_vis09c_layer_errors`/`_pinned_vis08a_layer_errors`/`_pinned46_layer_errors` и `core_files_errors(base, ROOT)` на дереве — `[]`; `test_vis09c_pinned_layer_guards` ожидает карту **44** (39 VIS09C + 3 fragment + 2 slide) и по-прежнему `len(VIS09C)==39`, роли 20/19 — это не ослабление (полное равенство карты стало шире); детекторы слоя (drop_id/wrong_id/drop_new/swap_new/new_bad_meta/new_no_id/new_changed_src/new_outputs/extra_sw/extra_id/extra_meta_key/drop_role #15/drop_new_slide; недостающая/лишняя запись, роль вне допустимых, чужая задача) — красные, Docker зелёный. **НО:** см. Б-1 — для трёх fragment-записей без `id`/`sha` (`ux2SehMCKRT6`, `ZM2mdk8vdkwn`, `0TbNDT6sd4LV`) снятие `metadata.slideshow` (возврат ячейки к базе = мёртвая запись) **не ловится** ни `_pinned_vis09f_layer_errors`, ни `_pinned_vis09c_layer_errors`, ни `core_files_errors`; нарушение Т.3 («metadata = база + ровно slideshow…», «все 19 записей живы», «мёртвая запись… красные») и списка детекторов Т.3 («снять роль — красные») | **FAIL** |
| **VIS-146 — перевыгонка 02/16: только манифесты; SVG/кадры байт-идентичны; `--verify` зелёный** | `git diff 1ab6539..3d4481e -- figures` — только `figures/l02/manifest.json` и `figures/l16/manifest.json`; различие ровно в ключах `notebook_sha256`/`cache_key`; `notebook_sha256` = sha256 файлов ноутбуков (`659582c0…`, `d3afcf65…`); `cache_key` независимо пересчитан по `figures.build._cache_key` — совпал; `tool_sha256` = `25a05e1e…`, `requirements_sha256`/`docker_image_id` прежние, `t_first`/`t_frames` байт-равны базе; `_manifest_ok` = True, `_verify_lesson` = `[]` для l02/l16; все прочие файлы `figures/l02|l16` (SVG/interact/`numbers.md`), `figures/viz/preview.html`, `reports/viz-figures.json` (totals 203/35/23/1244, l02 18, l16 11), 22 чужих манифеста байт-равны `8ebcf37`/`1ab6539`; `test_inv_vis146_rebuild_only_manifests` + детекторы — Docker зелёный. **Тайминги восстановлены из базы:** приемлемо — код фигур не менялся, все SVG/кадры байт-идентичны, тайминги не входят в `cache_key`/`--verify`, а Т.4 требует ровно два изменённых ключа; фактический прогон был, но его новые тайминги в git не сохранены (`run-outputs.json` ignored/перезаписан) — это бухгалтерская потеря, не подгонка содержимого; отмечаю | PASS |
| **VIS-134 — границы, заморозки, стражи не ослаблены.** Дифф f2 ⊆ разрешённых путей; `test_ENV01` 0 строк f2; чужие ноутбуки/фигуры/env/design/course_viz/site/ADR 0047/preview/report/`TOOL_FILES` не тронуты; счётчики 513/503, 22/17, 44/23, 8 пустых, hero 0, ENV-16 55/122 `[[85,86,87]]`; VIS-09c/d/e/13/15/135/136 не ослаблены | `git diff --name-status 35bab50..3d4481e` — **20 путей**, все ⊆ разрешённых f2 (2 ноутбука, 2 манифеста, ADR 0034, `tests/README.md`, `test_AI_core_untouched`, `test_VIS08a/09c/09d/09e/09f/11/13/15/135/136`, `test_ENV58`, отчёты coder/tester); `test_ENV01.py` в диффе отсутствует (0 строк f2; `git diff --numstat 8ebcf37..3d4481e` = **19/0**, блок VIS-09f 4 строки); замороженные области (22 чужих ноутбука, все фигуры кроме двух манифестов, `design/**`, `course_viz/**`, `site/**`, `env/**`, `docs/decisions/0047…`, `reports/viz-figures.json`, `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`) — пустой дифф; 22 чужих ноутбука байт-равны `1ab6539`; независимая сборка: `env: lessons 24, slides 513`; сборка данных: колода **503**, 02 **22**/16 **17**, помеченных **44/23**, чтение 513 (30/19); ENV-16 **55/122**, группы 02 `[[85,86,87]]`; ADR 0034 — шапка «ревизия 5», D3.1 с 503/22/17, 513/30/19, 44/23, hero 0, `l08[18]` → text, исторический факт VIS-09c сохранён; ADR 0047 не менялся. AST-дифф тестов: `test_VIS09c` — ровно 4 функции + `ROUND3_CLOSING`; `test_VIS09d` — 2 функции + 3 переменные (VIS-102 не менялся); `test_VIS09e` — функции/переменные по Т.6 + `_git_text` (нормализация `\r\n`, семантика та же) + `_top_value`/`_shrunk_ok_value`; `test_VIS13` — c6, `VIS09C_VIS09F2_FNS` = ровно 4, VIS-99-тест переписан (см. ниже); `test_VIS15/135/136` — снимок `PRE_F2=1ab6539` для исторических стражей, факты 64/36, 02-21 60/32, `l11[5]`, warm `cell-112`/21; `test_VIS08a` — VIS-97 через `_vis09f_state_errors`, VIS-99 44/23; `test_ENV58` — `#6`→`c6`; `test_VIS11` — VIS-84 рев. 5 и детекторы; VIS-79/80/83 не тронуты (у VIS-80 только 39→44), `C100` sha и `REPORT_TOTALS` прежние. `test_VIS13::test_vis106_vis99_not_weakened` переписан под законно изменившийся VIS-99: локальный страж стал токенным (`== 44`, `== 23`, id новых частей, `VIS09F`), но неослабление держат VIS-134 (`_vis08a_critical_problems` + мутант `== 44`→`>= 0`, `== 23`→`>= 0`) и собственные проверки VIS-99 (полная карта `slideshow` + детектор) — ослабления нет. Docker/Chrome зелёные | PASS |
| **Браузерные факты f2.** over 02/16 = ∅/∅; hero `[]`; 16-14 64/36; 02-21 60/32; 02-12 52/24; 02-11 без `0.166797…` и с «115 520»; 16-13 forest; `l11[5]` — эталон переполнения; `SHRUNK_OK` | Мой Chrome-прогон (логи ниже): `browser-katex-facts.json` — 16-14 `{title:64, body:36, katex:6, minSize:24, indicator:false}`, 02-21 `{title:60, body:32, katex:4, minSize:32, indicator:false}`; `browser-stream-facts.json` — `over_l02: []`, `over_l16: []`, 02-11 `{rawNum:false, has115520:true, stream:0, output:0}`, 16-13 dark SVG 455×558, чтение `#cell-39` — `pre.output` с `0.16679780437430508` и `pre.stream`; `browser-marks-facts.json` — 0 индикаторов на 39 слайдах, `minSize ≥ 24·k`; `browser-hero-l08-18-facts.json` — `l08[18]` text, font_in_slot 6.21; `browser-overflow-facts.json` (мой VIS-09d) — over ∅/∅, `SHRUNK_OK` 02 `{10,12,13,17,21}` (в т.ч. 02-12 52/24), 16 ∅; факты кодера `f2-browser-facts.json`: 02-12 52/24, 02-10 52/24, 16-15 64/36; тесты `test_inv_vis130/131/132/133` browser и VIS-135/136 browser — зелёные | PASS |

### Замечания

1. **Б-1 (блокирующее, VIS-145; файл `tests/test_AI_core_untouched.py`).** `_pinned_vis09f_layer_errors` не считает
   мёртвой записью запись с одной ролью (`slideshow`), у которой нет `id` и `sha256`: `_vis09f_state_errors` вызывает
   `_metadata_errors`, а та при `bm == hm` (ячейка равна базе) возвращает `[]`; отдельной проверки «запись мертва»
   для VIS09F нет (в отличие от `_pinned_vis09c_layer_errors`, где есть ветка `else: … мертва`). Воспроизведено на
   копиях л02: снятие `metadata.slideshow` у любой из `ux2SehMCKRT6`, `ZM2mdk8vdkwn`, `0TbNDT6sd4LV` даёт
   `_pinned_vis09f_layer_errors(base, head=mutant) == []`, `_pinned_vis09c_layer_errors == []` и
   `core_files_errors == []`:
   ```
   ux2SehMCKRT6 VIS09F layer: [] | VIS09C layer: [] | core: []
   ZM2mdk8vdkwn VIS09F layer: [] | VIS09C layer: [] | core: []
   0TbNDT6sd4LV VIS09F layer: [] | VIS09C layer: [] | core: []
   ```
   (для контраста: снятие роли у `c15` (#15) ловится обеими защитами — `metadata изменён`). Это нарушает Т.3:
   «metadata = база + ровно `{"slideshow": …}` (если роль в записи)», «все 19 записей живы», «мёртвая запись … —
   красные», и список обязательных детекторов Т.3 («снять роль — красные»). Тест-детектор «снять роль» покрывает
   только `#15` (VIS09C), для трёх VIS09F-only меток детектора нет; тестерский
   `test_inv_vis145_layer_record_mutants_red` проверяет удаление/подмену записей, но не снятие роли на дереве.
   Замечание: на уровне всего набора снятие метки всё же упало бы (`test_inv_vis131_marks_and_empty_slides`,
   `test_vis09c_pinned_layer_guards` — карта 44), но контракт слоя VIS-145 из Т.3 не выполнен. **Что исправить:**
   в `_vis09f_state_errors`/`_pinned_vis09f_layer_errors` для записи с `slideshow` требовать наличия роли на дереве
   (иначе «мертва»), не ломая допуск «нетронутая копия базы» в `_metadata_errors` для критерия 1; добавить мутант
   «снять `slideshow`» для каждой из трёх fragment-записей в `test_vis09f_pinned_layer_guards`/`test_neg_…` с
   проверкой красного слоя (не ослабляя VIS09C/VIS08A/ENV-46).
2. **М-1 (мелкое, VIS-134/VIS-09d).** В `tests/test_VIS09e.py` `_VIS09D_F2_ALLOWED` (и пин в `tests/test_VIS09f.py`)
   включает `fn:test_inv_vis102_titles_from_existing_text`, хотя эта функция в f2 не менялась (AST-сравнение:
   байт-равна `1ab6539`). Т.6 разрешает это имя только «если менялся докстринг». Лишний допуск расширяет guard
   VIS-102 без фактической причины; лучше убрать имя из allowlist (и из пина VIS-134) либо явно закрепить
   неизменность функции.
3. **М-2 (мелкое, документация).** В `tests/README.md:476` в обновлённом описании `test_VIS09f.py` остались
   f1-числа в фразе про VIS-134: «`test_ENV01` +3/-0 от `8ebcf37`, 513/500, 20/16, 39/21, schema 2» — рядом с
   новыми f2-фактами в той же строке. Для f2 верно 513/503, 22/17, 44/23, `test_ENV01` +19/-0 от `8ebcf37`
   (0 строк f2). Поправить формулировку (это не код и не инвариант).
4. **Принятые расхождения (не дефекты f2).** (а) `figures/build.py --verify`/`docker inspect` из Python-подпроцесса
   падают на npipe (`permission denied`) — окружение; кодер/тестер эквивалентно перевыгнали через `docker run …
   runner.py` и проверили `_manifest_ok`/`_verify_lesson` (мой независимый пересчёт: True/`[]`). (б) Тайминги
   манифестов восстановлены из базы — см. VIS-146, приемлемо. (в) 16-14 в браузере 64/36 (в f1 было 48/24) —
   следствие разбивки, факт подтверждён Chrome, полы соблюдены (`title ≥ 2N`, `minSize ≥ N`); эталон реального
   переполнения переведён на `l11[5]` — не ослабление. (г) Чужие untracked `research/`, `docs/design/voice-defense*`
   — не трогались, в коммиты не входят. (д) `_git_text` в VIS-135/136/15/09e нормализует `\r\n`→`\n` — сравнения
   git-снимков на Windows, байтовые проверки идут через `_git_bytes`; семантика прежняя. (е) Докстринг модуля
   `tests/test_VIS09f.py` описывает f1 («Инварианты (f1)») — историческая справка; f2-инварианты — в докстрингах
   тестов и `tests/README.md`. (ж) `tests/test_ENV01.py` — 0 строк f2, 19/0 от `8ebcf37`. (з) Архитектор/кодер не
   обновляли `docs/PROGRESS.md`/`IMPROVEMENT-BACKLOG.md` — верно (только форман).

### Регресс — фактические логи

Утечки `python -m http.server 8010` до прогонов: процессов с портом 8010 нет; найденные `http.server` — только
порт 8765 (не трогались). После прогонов: headless-Chrome не осталось, `http.server 8010` нет.

#### Docker, 17 файлов, `-m "not slow"`

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS09f.py tests/test_AI_core_untouched.py tests/test_VIS09c.py tests/test_VIS09d.py tests/test_VIS09e.py tests/test_VIS11.py tests/test_VIS13.py tests/test_VIS15.py tests/test_VIS135.py tests/test_VIS136.py tests/test_VIS08a.py tests/test_ENV58.py tests/test_ENV01.py tests/test_B04.py tests/test_B14a.py tests/test_ENV06.py tests/test_Q11.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Дословные последние строки (лог `pwsh-526867e481474e27`):
```
SKIPPED [4] tests/test_VIS09f.py:597: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [2] tests/test_VIS09d.py:905: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS09e.py:575: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [4] tests/test_VIS09e.py:433: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS09e.py:888: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS09e.py:1151: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [4] tests/test_VIS135.py:336: нет headless-браузера (Chrome/Edge/Chromium): браузерная проверка пропущена
SKIPPED [6] tests/test_VIS136.py:312: нет headless-браузера (Chrome/Edge/Chromium): браузерная проверка пропущена
SKIPPED [1] tests/test_VIS08a.py:720: build.py --verify требует docker-образа
345 passed, 24 skipped, 5 deselected in 3580.90s (0:59:40)
```
`rc=0`. (345, а не 344 у тестера: его прогон (a) начат до добавления тестерского
`test_inv_vis145_layer_record_mutants_red`; в текущем HEAD 19 тестов `test_VIS09f.py`.)

#### Chrome нативно (`-k browser`)

Команда:
```
$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe -m pytest tests/test_VIS09f.py tests/test_VIS136.py tests/test_VIS135.py -k browser -q -p no:cacheprovider -rfE
```
Дословно:
```
..............                                                           [100%]
14 passed, 22 deselected in 155.20s (0:02:35)
```
Дополнительно (для факта VIS-101 `SHRUNK_OK`/переполнения):
```
$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe -m pytest tests/test_VIS09d.py -k browser -q -p no:cacheprovider -rfE
..                                                                       [100%]
2 passed, 10 deselected in 202.58s (0:03:22)
```
Факты обновлены в `site_out/vis09f/` и `site_out/vis09d/` (ignored): `over 02/16 = ∅/∅`, 16-14 64/36,
02-21 60/32, 02-12 52/24, `SHRUNK_OK` 02 `{10,12,13,17,21}` / 16 `∅`.

#### Нативно: сборка сайта и токены (после Docker)

```
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 513
RC_BUILD=0
design/tokens.json: OK
RC_TOKENS=0
```

### Итог

VIS-128, VIS-131, VIS-144, VIS-146, VIS-134 — **PASS**. **VIS-145 — FAIL** (Б-1): слой `PINNED_EDITS_VIS09F` не
ловит мёртвую запись/снятие роли у трёх fragment-записей `ux2SehMCKRT6`, `ZM2mdk8vdkwn`, `0TbNDT6sd4LV`, что
прямо требует Т.3; на уровне набора снятие метки пока ловят `test_VIS131` и `test_vis09c_pinned_layer_guards`, но
контракт слоя VIS-145 не выполнен. Дополнительно — М-1 (лишний допуск VIS-102 в `_VIS09D_F2_ALLOWED`) и М-2
(устаревшие f1-числа в строке `tests/README.md:476`). После исправления Б-1 (и желательно М-1/М-2) прогнать
`test_AI_core_untouched.py`/`test_VIS09f.py` и повторить ревью. **Вердикт: FIX** (круг 2 f2).

---

## Круг 2 (f2), раунд 2 — вердикт

**Повод:** FIX ревьюера (раздел выше): Б-1 (VIS-145 — мёртвые записи трёх fragment-меток не ловились), М-1 (лишний
допуск VIS-102), М-2 (устаревшие f1-числа в `tests/README.md:476`). **HEAD:** `12e2318`; коммиты раунда:
`0913a46` (кодер, 5 файлов +62/−4: `tests/test_AI_core_untouched.py` +25/−1, `tests/test_VIS09f.py` +12/−1,
`tests/test_VIS09e.py` −1, `tests/README.md`, `reports/coder-VIS-09f.md`), `12e2318` (тестер:
`reports/tester-VIS-09f.md`, `tests/README.md`; отчёт — § «Круг 2, раунд 2»). **Роль:** ревьюер; правился только
этот отчёт. **Дата:** 2026-12-20.

**Вердикт: PASS.** Б-1 снят, М-1 и М-2 исправлены; VIS-128/131/144/146/134 не тронуты; регресс зелёный.

### Критерий → доказательство → статус

| Критерий (замечание/инвариант) | Доказательство (моя независимая проверка) | Статус |
|---|---|---|
| **Б-1 (VIS-145): мёртвая запись/снятие роли VIS09F-only меток — красные; допуск базы в `_metadata_errors` и старые слои не сломаны** | Дифф `0913a46`: изменена только `_vis09f_state_errors` (плюс тесты): после `_metadata_errors` при `role is not None`, если `metadata.slideshow != {"slide_type": role}` и в ошибках `_metadata_errors` нет слова `slideshow`, добавляется «запись мертва: роль metadata.slideshow … снята или не найдена». `_metadata_errors` не менялся (допуск `bm == hm → []` для критерия 1 сохранён). Независимое репро на копиях л02 через `_pinned_vis09f_layer_errors`/`_pinned_vis09c_layer_errors`/`_pinned_vis08a_layer_errors`/`_pinned46_layer_errors`/`core_files_errors`: живое дерево — VIS09F `[]`, VIS09C `[]`, VIS08A `[]`, ENV-46 `[]`, core(02) `[]`; снятие `slideshow` у `ux2SehMCKRT6`/`ZM2mdk8vdkwn`/`0TbNDT6sd4LV` — VIS09F ровно `02: запись <cid> (VIS-09f): запись мертва: роль metadata.slideshow 'fragment' снята или не найдена`, VIS09C `[]`, VIS08A `[]`, core `[]`; снятие роли у `c15` — VIS09F `metadata изменён` + «мертва», VIS09C `metadata изменён`, core `metadata изменён` (как прежде); лишний `slideshow` у непомеченной `L1I-ZjVVpJYB` — VIS09F и core `metadata изменён`; нетронутая копия — все `[]`. Мутанты `drop_role_ux2`/`drop_role_zm2`/`drop_role_0tb` добавлены в `test_vis09f_pinned_layer_guards` (слой красный с «мертва», `core_files_errors == []`) и цикл в `test_inv_vis145_layer_and_chaining`; прежние мутанты (`#15`, новые ячейки, незарегистрированная разметка, `extra_sw/extra_id/extra_meta_key`, недостающая/лишняя запись, роль/чужая задача, source/id) сохранены; сцепление слоёв VIS09C/VIS08A/ENV-43/46/58a/67 не ослаблено (их защиты и мутанты — как прежде). Docker (4 файла): `120 passed, 11 skipped in 2545.94s (0:42:25)`, `rc=0` | PASS |
| **М-1 (VIS-134/VIS-09d): лишний допуск VIS-102 убран; guard не ослаблен** | `fn:test_inv_vis102_titles_from_existing_text` удалён из `_VIS09D_F2_ALLOWED` (`tests/test_VIS09e.py`) и `VIS09D_F2_ALLOWED` (`tests/test_VIS09f.py`); независимая AST-сверка: оба множества равны и содержат ровно 5 имён (`var:PILOT_DECK`, `var:DECK_SLIDES_TOTAL`, `var:EXPECTED_TITLES`, `fn:test_inv_vis101_…`, `fn:test_inv_vis103_…`); `test_inv_vis102_titles_from_existing_text` в `tests/test_VIS09d.py` байт-равна `1ab6539`; правка VIS-102 теперь снова красная guard'ам VIS-127/VIS-134 — допуск не расширен, а сужен. `tests/test_VIS09d.py` относительно `3d4481e` не изменился | PASS |
| **М-2 (документация): `tests/README.md:476` — f2-факты** | В строке 476 текущего файла есть `513/503`, `22/17`, `44/23`, `+19/-0` от `8ebcf37`, `VIS09C_VIS09F2_FNS`; устаревших `513/500`, `20/16`, `39/21`, `+3/-0` в ней нет (проверено поиском подстрок). Тестер дополнительно дописал `VIS09C_VIS09F2_FNS` в перечень allowlist — уточнение документации, инварианты не затронуты | PASS |
| **Остальное не тронуто (VIS-128/131/144/146/134).** Дифф раунда ⊆ разрешённых путей; `test_ENV01.py` 0 строк; VIS-13/15/11/135/136/09c/09d/08a/ENV58 не правились; ноутбуки/фигуры/`env`/`design`/`course_viz`/`site`/docs не тронуты | `git diff --name-only 3d4481e..12e2318` — 7 путей (включая этот отчёт из `2e5af69`): `reports/coder|tester|reviewer-VIS-09f.md`, `tests/README.md`, `tests/test_AI_core_untouched.py`, `tests/test_VIS09e.py`, `tests/test_VIS09f.py` — все ⊆ разрешённых f2; `test_ENV01.py` — пустой дифф (0 строк); `tests/test_VIS13.py`, `test_VIS15.py`, `test_VIS11.py`, `test_VIS135.py`, `test_VIS136.py`, `test_VIS09c.py`, `test_VIS09d.py`, `test_VIS08a.py`, `test_ENV58.py`, ноутбуки, `figures/**`, `docs/**`, `env/**`, `design/**`, `course_viz/**`, `site/**` — пустой дифф. AST-характер правок: `test_AI_core_untouched.py` — только `_vis09f_state_errors` + тесты слоя; `test_VIS09e.py` — только удаление одного имени из `_VIS09D_F2_ALLOWED`; `test_VIS09f.py` — удаление имени из `VIS09D_F2_ALLOWED` + мутанты снятия трёх ролей в `test_inv_vis145_layer_and_chaining`; `tests/README.md` — строка 476. Прежние доказательства VIS-128/131/144/146/134 (раунд 1) остаются в силе; Docker-прогон раунда (`test_AI_core_untouched`, `test_VIS09f`, `test_VIS09e`, `test_VIS13`) зелёный | PASS |

### Замечания

1. **Не блокирующее:** докстринг `_vis09f_state_errors` не дополнен фразой о новом условии живости роли (отмечено
   тестером); поведение и текст ошибки однозначны, инвариант проверен мутантами. Можно поправить при следующей
   правке файла.
2. **Наблюдение (не дефект):** при снятой роли у `c15` (VIS09C-ячейка) слой VIS09F теперь выдаёт две строки —
   `metadata изменён` и «запись мертва»; это не ломает существующие проверки (они ждут непустой список и/или
   конкретные старые сообщения от VIS09C/core) и подтверждено Docker-прогоном.
3. **Принятые ранее расхождения** (npipe/`--verify`, восстановление таймингов манифестов, 16-14 64/36, чужие
   untracked `research/` и `docs/design/voice-defense*`, `_git_text` CRLF, переписанный тест VIS-99, докстринг
   модуля f1, 0 строк `test_ENV01.py` f2) — без изменений, не дефекты раунда 2.

### Регресс — фактические логи (раунд 2)

Утечки `http.server 8010` до/после прогона не обнаружены (найденные `http.server` — только порт 8765, не трогались);
headless-Chrome не запускался.

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_AI_core_untouched.py tests/test_VIS09f.py tests/test_VIS09e.py tests/test_VIS13.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Дословные последние строки (лог `pwsh-c4b4ba6725ca4ad3`):
```
SKIPPED [4] tests/test_VIS09f.py:596: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS09e.py:575: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [4] tests/test_VIS09e.py:433: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS09e.py:888: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS09e.py:1151: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
120 passed, 11 skipped in 2545.94s (0:42:25)
```
`rc=0`. Независимое репро Б-1 (мои копии л02, скрипт вне репозитория):
```
live: VIS09F [] | VIS09C [] | VIS08A [] | ENV46 [] | core []
ux2SehMCKRT6 VIS09F: ["02: запись ux2SehMCKRT6 (VIS-09f): запись мертва: роль metadata.slideshow 'fragment' снята или не найдена"] | VIS09C: [] | VIS08A: [] | core: []
ZM2mdk8vdkwn VIS09F: ["02: запись ZM2mdk8vdkwn (VIS-09f): запись мертва: роль metadata.slideshow 'fragment' снята или не найдена"] | VIS09C: [] | VIS08A: [] | core: []
0TbNDT6sd4LV VIS09F: ["02: запись 0TbNDT6sd4LV (VIS-09f): запись мертва: роль metadata.slideshow 'fragment' снята или не найдена"] | VIS09C: [] | VIS08A: [] | core: []
c15 drop role VIS09F: ['02: запись #15 (VIS-09f): metadata изменён', "02: запись #15 (VIS-09f): запись мертва: роль metadata.slideshow 'fragment' снята или не найдена"] | VIS09C: ['02: запись #15 (VIS-09c): запись #15: metadata изменён'] | core: ['02: lecture.ipynb: ячейка 15: metadata изменён']
extra sw VIS09F: ['02: ячейка 4 (L1I-ZjVVpJYB): metadata изменён'] | core: ['02: lecture.ipynb: ячейка 4 (L1I-ZjVVpJYB): metadata изменён']
clean copy VIS09F: [] | VIS09C: [] | core: []
```

### Итог

Б-1 (VIS-145) — **PASS** (мёртвые записи трёх fragment-меток ловятся слоем VIS09F; допуск базы в
`_metadata_errors` и старые защиты VIS09C/VIS08A/ENV-46 сохранены; мутанты красные); М-1 — **PASS** (лишний допуск
VIS-102 убран, guard ужесточён); М-2 — **PASS** (README без f1-чисел, с f2-фактами). VIS-128/131/144/146/134 не
затронуты; границы и заморозки соблюдены; Docker `120 passed, 11 skipped` (`rc=0`). **Вердикт: PASS** (круг 2 f2,
раунд 2).
