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
