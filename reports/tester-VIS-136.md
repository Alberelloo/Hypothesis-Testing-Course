# Отчёт тестера — VIS-136 (VIS-137/138)

**Задача:** VIS-136 · Слайды: не показывать индикатор `.deck-overflow` до `document.fonts.status === 'loaded'`
(холодный deep-link); VIS-137 — поведение/UX, VIS-138 — границы и стражи. **Спека:** `specs/VIS-136.md`
(коммит спеки `0d84954`). **База байт-равенства:** `c8ed12f`. **Проверялся коммит кодера:** `8e3fd2a`
(9 файлов, +1255/−68). **Ветка:** `autonomous-merged`. **Дерево:** чистое, кроме untracked `research/`
(не трогалось). **Коммит тестера:** `VIS-136: тесты VIS-137/138 и отчёт тестера`.

## Итог

- **VIS-137 — PASS.** `env/js/deck.js:353` — единственная правка реализации (+1/−1):
  `if (contentOverflow() && (!document.fonts || document.fonts.status === 'loaded')) {`;
  `autoShrink`/`contentOverflow`/`fit` и три функции VIS-135 (`refreshSlideAfterFonts`/`awaitSlideFonts`/
  `watchSlideFonts`) байт-равны `c8ed12f` (независимая сверка тел функций + тест 1). До
  `document.fonts.status === 'loaded'` пометка не создаётся даже при реальном переполнении; после
  `fonts.ready`/`loadingdone` пересчёт по факту. Подтверждено структурным стражем с мутантами, холодными
  16-14/02-19/02-1, тёплым путём 02-1/`l11[5]`, поведенческими детекторами и **своим независимым CDP-замером**
  (см. ниже). URL/`hash`/тема/`scrollY`/`k`/текст не меняются; закрытое вью на `loadingdone` — no-op;
  повторные `loadingdone` идемпотентны; база `c8ed12f` страж не проходит.
- **VIS-138 — PASS.** Дифф коммитов `VIS-136:` (окно `0d84954..8e3fd2a`: 9 файлов) ⊆ разрешённых путей;
  обязательные пути в диффе; `tests/test_VIS09d.py` байт-равен `c8ed12f`; `tests/test_VIS09b.py` изменён
  ровно на 1 строку в `_open_slide`; `tests/test_VIS09e.py`/`tests/test_VIS09f.py` — только разрешённые Т.3
  места с точными множествами/счётчиками; `tests/test_ENV01.py` — 4 шаблона VIS-136 без комментариев
  (`+4/-0` от `c8ed12f`: 1 строка в коммите спеки + 3 у кодера), от `7edd436` ровно `+8/-0`, от `8ebcf37`
  ровно `+14/-0`; блоки VIS-09e/09f/135/136 — по одному разу; мутанты красные; VIS-135/136/100–104/124/125/
  130/132/133/28/29/101 не ослаблены (их файлы в диффе не менялись, целевые прогоны зелёные).
- **Расхождения (честно):**
  1. **`test_ENV01.py` «+4 строки».** Спека требует +4 строки шаблонов VIS-136; коммит спеки `0d84954` уже
     добавил `^specs/VIS-136\.md$` (+1), кодер `8e3fd2a` добавил 3 строки (`tests/test_VIS136.py`,
     отчёты ролей, циклы) — итог `+4/-0` от `c8ed12f`, как и записано в примечании спеки. Верно.
  2. **«Если шрифты не загрузятся — индикатор не появится».** Проверено отдельным сценарием: при **отказе**
     загрузки шрифтов (`Fetch.failRequest` → `Failed`) `document.fonts.ready` разрешается, `fonts.status`
     становится `'loaded'`, и индикатор считается по фактическим fallback-метрикам: 16-14 — `indicator true`
     (`contentBottom 862 > 832`), 02-19 — `indicator false` (`781 ≤ 826`, 56/28). То есть при ошибке загрузки
     индикатор в итоге появляется по факту, а не остаётся скрытым. При **зависшем** запросе (холд не отпущен)
     `status` остаётся `loading`, индикатор скрыт — это прямо заявленная цена решения без таймаута
     (`specs/VIS-136.md`, «Риски»). Оценка: **приемлемо**; для пользователя это недоступный/зависший сервер
     шрифтов, а не штатный холодный deep-link, и таймаут-фолбэк спека осознанно не вводит.
  3. **Chrome-прогон (b).** Команда из задания объединяет три файла: `16 passed, 36 deselected`
     (6 VIS-136 + 4 VIS-135 + 6 VIS-09b = 10 регресса 135/09b — совпадает с разбивкой кодера 6 + 10).
  4. **Мета-стражи `test_VIS09e/09f`.** Снятые с заморозки 09b/09e/09f переведены в allowlist с точными
     множествами функций/переменных (`_only_allowed_changes`, `_allowed_set_problems`, `_vis09b_only_open_slide_problems`);
     ослабления нет: лишний/изменённый узел вне allowlist, правка VIS-28/29, снятие ожидания шрифтов,
     возврат allowlist без `fn:_open_slide` — красные (тесты 1 и 9 `test_VIS136.py`, тест 8 `test_VIS135.py`).

## `tests/test_VIS136.py` — 9 тестов

Коллекция: `9 tests collected` (`python -m pytest tests/test_VIS136.py --collect-only -q`). Браузерных 6
(в Docker без Chrome — skip, в Chrome — зелёные), структурных/граничных 3.

| # | Тест | Что подтверждает |
|---|---|---|
| 1 | `test_inv_vis137_structure_and_mutants` | В `renderSlide` есть условие `contentOverflow() && (!document.fonts || document.fonts.status === 'loaded')` до `'deck-overflow'` и до `awaitSlideFonts();`; `autoShrink`/`contentOverflow`/`fit` и три функции VIS-135 байт-равны `c8ed12f`; `location.reload`/`setTimeout` в функциях перерисовки нет. База `c8ed12f` страж не проходит (не вакуумен). Мутанты: `if (contentOverflow())` (показ до ready), `&& false` («никогда»), удаление `contentOverflow()`, подмена `status === 'loading'`, правка `autoShrink`, правка `refreshSlideAfterFonts` — красные. |
| 2 | `test_inv_vis137_browser_cold_deep_link_16_14` | Свежий профиль, метрики 1280×900 до навигации, `Network.setCacheDisabled(true)`, `Fetch` держит `*vendor/fonts/*.woff2`, прямой URL `?view=slides&slide=14#l16`, без resize. До `ready`: `fonts == 'loading'`, индикатор `false` при реальном переполнении (`contentBottom > bodyClientHeight + 1`); после `fonts.ready`: title 2N (48), body N (24), 0 переполнения (803 ≤ 832, `scrollHeight ≤ clientHeight`), индикатор `false`, URL/hash/тема/`scrollY`/`k`/текст не изменились. |
| 3 | `test_inv_vis137_browser_cold_deep_link_02_19` | Отдельный свежий профиль, `Fetch`-холд, `?view=slides&slide=19#l02`: до `ready` `fonts loading`, индикатора нет; после `ready` — title−4/body−4 (60/32), 0 переполнения, индикатор `false`, URL сохранён. |
| 4 | `test_inv_vis137_browser_cold_deep_link_02_1` | Отдельный свежий профиль, `Fetch`-холд, `?view=slides&slide=1#l02`: до `ready` индикатора нет (при переполнении); после `ready` переполнение остаётся, индикатор `true`, URL сохранён. |
| 5 | `test_inv_vis137_browser_warm_path` | Свежий профиль → чтение → `#cell-3`/`#cell-17` в видимую область → `#btn-slides` без resize: 02-1 (`?view=slides&slide=1#l02`) и `l11[5]` (`?view=slides&slide=5#l11`) — индикатор `true`; закрытое вью на два `loadingdone` — no-op (нет `.deck-canvas`, `.deck-open`, URL/чтение не изменились). |
| 6 | `test_inv_vis137_browser_detector_shows_before_ready` | Копия бандла с `if (contentOverflow())`; холодный 16-14 с придержанными шрифтами до ready даёт видимый индикатор (`862 > 832`) → условие «до ready индикатора нет» красное; детектор не вакуумен. |
| 7 | `test_inv_vis137_browser_detector_never_shows` | Копия бандла с `contentOverflow() && false`; холодный 02-1 после `ready` — переполнение без индикатора (`921 > 832`, `indicator false`) → условие «после ready индикатор true» красное. |
| 8 | `test_inv_vis138_boundaries_and_guards` | Дифф `VIS-136:`-коммитов ⊆ разрешённых путей, запрещённых путей нет, обязательные пути в диффе; `test_VIS09d.py` байт-равен `c8ed12f`; `test_VIS09b.py` — только `_open_slide` (ждёт `document.fonts.status === 'loaded'`, VIS-28/29 байт-равны `7edd436`); `test_VIS09e.py` — только `_VIS09B_ALLOWED_FNS` (+`fn:_open_slide`), `VIS136_ENV01_RX/EXTRAS`, `_env01_guard_problems`; `test_VIS09f.py` — только `VIS09B_ALLOWED_FNS` (+`fn:_open_slide`) и VIS-134 (`(14,0)`); `test_ENV01.py` — `+8/-0` от `7edd436`, `+14/-0` от `8ebcf37`, блоки по одному разу, ровно 4 строки VIS-136 без комментариев; функции `deck.js` байт-равны базе. |
| 9 | `test_inv_vis138_detector_synthetic_history_and_mutants` | Синтетическая история: окно `VIS-136:` без учётных коммитов; коммит с запрещённым путём (`figures/runner.py`) ловится; мутанты `test_ENV01` (удаление/дубль/лишняя строка VIS-136) красные; правка `test_VIS09b` вне `_open_slide` и `test_VIS09e/09f` вне разрешённых мест — красная; снятие `fn:_open_slide` из allowlist 09e/09f — красное. |

Ожидаемые кегли — из `design/tokens.json` (`slide.font`), литерала числа слайдов в коде нет
(`test_ENV68.py -k env181` — 4 passed); импорта helper'ов других VIS-тестов и сборщика сайта нет; факты —
`site_out/vis136/` (ignored).

## Правки тестера

Дыр в стражах и ослаблений не найдено; `tests/test_VIS136.py` и `tests/test_VIS135.py`/`test_VIS09b.py`/
`test_VIS09e.py`/`test_VIS09f.py`/`test_ENV01.py` не правились. Изменены только `reports/tester-VIS-136.md`
(этот отчёт) и строка VIS-136 в `tests/README.md` (добавлена запись тестера: количество тестов, факты своего
замера, ссылки на прогоны).

## Прогоны

Утечки `python -m http.server 8010` перед прогонами проверены (`Get-CimInstance Win32_Process`, фильтр по
CommandLine, свой PID и оболочки исключены; `Get-NetTCPConnection -LocalPort 8010` пуст): процессов на 8010
нет. Существующие процессы на 8765 не трогались. `--basetemp` не задавался; `test_B13h` не запускался
(untracked `research/` не трогалось).

### (a) Docker — целевой набор + регресс

```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS136.py tests/test_VIS135.py tests/test_VIS09b.py tests/test_VIS09d.py tests/test_VIS09e.py tests/test_VIS09f.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider -rfEs
```

Последние строки (`%TEMP%\vis136-t-a.log`):

```
SKIPPED [1] tests/test_VIS09e.py:1150: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [3] tests/test_VIS09f.py:535: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
89 passed, 28 skipped in 262.97s (0:04:22)
```

(28 skipped — браузерные сценарии в Docker без Chrome; красных нет.)

### (b) Chrome нативно

```
.venv-tests\Scripts\python.exe -m pytest tests/test_VIS136.py tests/test_VIS135.py tests/test_VIS09b.py -k browser -q -p no:cacheprovider -rfE
```

```
................                                                         [100%]
16 passed, 36 deselected in 58.29s
```

(6 VIS-136 + 4 VIS-135 + 6 VIS-09b; лог — `%TEMP%\vis136-t-b.log`.)

Дополнительно — регресс браузерных стражей `09d`/`09e`/`09f` (VIS-100/101/123/124/125/130/132/133) в Chrome:

```
.venv-tests\Scripts\python.exe -m pytest tests/test_VIS09d.py tests/test_VIS09e.py tests/test_VIS09f.py -k browser -q -p no:cacheprovider -rfE
```

```
12 passed, 28 deselected in 554.14s (0:09:14)
```

(лог — `%TEMP%\vis136-t-chrome-regress.log`.)

### (c) После коммита тестера, чистое дерево

```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS136.py tests/test_ENV01.py -m "not slow" -q -p no:cacheprovider -rfEs
```

```
.ssssss...........................                                       [100%]
=========================== short test summary info ============================
SKIPPED [6] tests/test_VIS136.py:311: нет headless-браузера (Chrome/Edge/Chromium): браузерная проверка пропущена
28 passed, 6 skipped in 85.12s (0:01:25)
```

```
.venv-tests\Scripts\python.exe -m pytest tests/test_VIS136.py tests/test_ENV01.py -m "not slow" -q -p no:cacheprovider -rfE
```

```
..................................                                       [100%]
34 passed in 97.94s (0:01:37)
```

(Логи — `%TEMP%\vis136-t-c-docker.log`, `%TEMP%\vis136-t-c-native.log`.)

(Дерево чистое, кроме untracked `research/`.)

### (d) Сборка сайта и токены (нативно)

```
$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe site\build_site.py
```

```
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 513
```

(`rc 0`; лог — `%TEMP%\vis136-t-d-build.log`.)

```
.venv-tests\Scripts\python.exe design\build_tokens.py --check
```

```
design/tokens.json: OK
```

(`rc 0`; лог — `%TEMP%\vis136-t-d-tokens.log`.)

### (e) Свой независимый замер холодного deep-link (CDP)

Отдельный скрипт тестера `%TEMP%\vis136-t-measure.py` (не тесты кодера; свой `_MEASURE_JS`, инфраструктура
`test_ENV26`: свежий профиль `_headless()`, метрики 1280×900 до навигации, `Network.setCacheDisabled(true)`,
`Fetch`-холд `*vendor/fonts/*.woff2`, прямой URL, **без resize**); сайт собран в `site_out/vis136-t-site`
(ignored); факты — `site_out/vis136/tester-measure.json`; лог — `%TEMP%\vis136-t-measure.log`.

| Сценарий | fonts | title / body | contentBottom / bodyClientHeight | индикатор | URL |
|---|---|---|---|---|---|
| Холодный 16-14, **до** ready (шрифты придержаны) | `loading` | 48px / 24px | 862 / 832 (**переполнение**) | **false** | `?view=slides&slide=14#l16` |
| 16-14, два `loadingdone` при `loading` | `loading` | 48px / 24px | 862 / 832 | false | без изменений |
| Холодный 16-14, **после** `loaded` + `fonts.ready` | `loaded` | **48px / 24px** | **803 / 832** (0 переполнения) | **false** | `?view=slides&slide=14#l16` |
| 16-14, два `loadingdone` после успеха | `loaded` | 48px / 24px | 803 / 832 | false | без изменений |
| Холодный 02-19, **до** ready | `loading` | 56px / 28px | 781 / 826 | **false** | `?view=slides&slide=19#l02` |
| Холодный 02-19, **после** ready | `loaded` | **60px / 32px** | **795 / 821** (0 переполнения) | **false** | `?view=slides&slide=19#l02` |
| Холодный 02-1, **до** ready | `loading` | 24px / 24px | 954 / 832 (**переполнение**) | **false** | `?view=slides&slide=1#l02` |
| Холодный 02-1, **после** ready | `loaded` | 24px / 24px | 921 / 832 (переполнение) | **true** | `?view=slides&slide=1#l02` |
| Тёплый 02-1 (`#cell-3` → `#btn-slides`) | `loaded` | 24px / 24px | 921 / 832 | **true** | `?view=slides&slide=1#l02` |
| Тёплый `l11[5]` (`#cell-17` → `#btn-slides`) | `loaded` | 48px / 24px | 11368 / 832 | **true** | `?view=slides&slide=5#l11` |
| Отказ загрузки шрифтов (`failRequest`), 16-14 | `loaded` (после ready) | 48px / 24px | 862 / 832 (fallback) | **true** | `?view=slides&slide=14#l16` |
| Отказ загрузки шрифтов (`failRequest`), 02-19 | `loaded` (после ready) | 56px / 28px | 781 / 826 | **false** | `?view=slides&slide=19#l02` |

Прочее из фактов: в холодных 16-14/02-19/02-1 `search`/`hash`/`theme`/`scrollY`/`k`/`titleText` до и после
пересчёта совпадают (`theme = dark`, `k = 0.666667`, `scrollY = 0`); `bodyScrollHeight = bodyClientHeight`
после пересчёта 16-14 (832 = 832), `canvasScrollHeight = canvasClientHeight` (1080 = 1080); закрытое вью на
два `loadingdone` — no-op (`canvas: false`, `open: false`, `search: ''`, `hash` сохранён `#l02`/`#l11`).
Детекторы из прогона (b) (`site_out/vis136/detector-show-before-ready.json` / `detector-never-shows.json`):
показ до ready — `indicator true`, `contentBottom 862`, `fonts loading`; «никогда» — `indicator false`,
`contentBottom 921`, `fonts loaded`.

## Границы VIS-138 — перечень

`git diff --numstat 0d84954..8e3fd2a` (коммит кодера `8e3fd2a`, 9 файлов, +1255/−68): `env/js/deck.js`
(+1/−1), `tests/test_VIS136.py` (+945, новый), `tests/test_VIS135.py` (+194/−52), `tests/test_VIS09e.py`
(+31/−12), `tests/test_VIS09f.py` (+3/−3), `tests/test_VIS09b.py` (+1), `tests/test_ENV01.py` (+3),
`tests/README.md` (+1), `reports/coder-VIS-136.md` (+76). Коммит спеки `0d84954` (`c8ed12f..0d84954`):
`specs/VIS-136.md` (+110), `IMPROVEMENT-BACKLOG.md` (+20/−14), `tests/test_ENV01.py` (+1) — учётные/спековые
пути, в окно диффа задачи не входят (старт окна — коммит спеки).

- `env/js/deck.js` — только строка 353; тела `autoShrink`/`contentOverflow`/`fit` и
  `refreshSlideAfterFonts`/`awaitSlideFonts`/`watchSlideFonts` байт-равны `c8ed12f` (независимая сверка тел
  функций; тест 1).
- `tests/test_VIS09d.py` — `git diff c8ed12f HEAD -- tests/test_VIS09d.py` пуст, байт-равенство проверяет тест 8.
- `tests/test_VIS09b.py` — от `7edd436` ровно 1 вставка: `env26._wait(cdp, "document.fonts.status === 'loaded'",
  timeout=20)` в `_open_slide` до ожидания `.deck-cell`; `_FONT_FACTS_JS` и VIS-28/29 байт-равны `7edd436`.
- `tests/test_VIS09e.py` — только `_VIS09B_ALLOWED_FNS` (+`fn:_open_slide`), `VIS136_ENV01_RX`/`EXTRAS`
  (4+4), `_env01_guard_problems` (ветки `7edd436` `+8/-0`, `8ebcf37` `+14/-0`, блок VIS-136 по одному разу) и
  докстринги; АСТ-стражи теста 8 это подтверждают.
- `tests/test_VIS09f.py` — только `VIS09B_ALLOWED_FNS` (+`fn:_open_slide`) и VIS-134: комментарий
  «+14/-0 от 8ebcf37 (VIS-09f 3 + спека VIS-135 3 + VIS-135 4 + VIS-136 4)» и `_line_diff_counts == (14, 0)`.
- `tests/test_ENV01.py` — 4 строки VIS-136 в конце `ALLOWED_RX` без комментариев, блоки VIS-09e/09f/135/136
  по одному разу; независимый `git diff`: от `7edd436` `+8/-0` (комментарий + 3 шаблона VIS-135 + 4 VIS-136),
  от `8ebcf37` `+14/-0` (3 VIS-09f + 3 спеки VIS-135 + 4 VIS-135 + 4 VIS-136).
- В диффе нет ноутбуков, `figures/**`, `design/**`, `env/**` кроме `deck.js`, `env/css/app.css`,
  `env/build.py`, `env/js/render.js`/`read.js`, ADR, `specs/VIS-09*`, `docs/PROGRESS.md`, `site_build/`.
  `IMPROVEMENT-BACKLOG.md` менялся только в коммите спеки (`0d84954`) — учётный, в окно задачи не входит.
  `site_out/vis136/` не закоммичен (ignored), `research/` не трогалось.
- Не ослаблено: `test_VIS135.py` — детектор пересчёта переведён с 16-14 на холодный 02-19 (fallback 56/28
  vs 60/32: на 16-14 после VIS-136 финал совпал бы с правильным), проверки 16-14/02-19/тёплого пути,
  структурный страж и мутанты сохранены; `_env01_problems` ужесточён до `VIS-135 ∪ VIS-136` с `+8/-0`;
  `_vis09b_only_open_slide_problems` и мета-стражи 09e/09f расширены точными множествами; мутанты
  «удаление/дублирование строки VIS-136», «комментарий в блоке VIS-136», «снятие ожидания шрифтов в
  `_open_slide`», «правка VIS-28/29», «возврат allowlist без `fn:_open_slide`» — красные.
  VIS-100–104/124/125/130/132/133/28/29/101: файлы не изменялись; прогоны (a) (100–104, 124/125, 130–133 —
  89 passed), (b) (28/29 — зелёные), (b2) (100/101/123/124/125/130/132/133 browser — 12 passed) зелёные.

## Оценка ре-бейзлайнов и «если шрифты не загрузятся»

1. **Ре-бейзлайны allowlist (`test_VIS09e`/`test_VIS09f`/`test_VIS135`) — корректны и не ослабляют стражей.**
   Счётчики `+8/-0` (от `7edd436`) и `+14/-0` (от `8ebcf37`) подтверждены независимым `git diff --numstat`;
   точные списки добавленных строк совпадают с фактическими; блоки VIS-09e/09f/135/136 проверяются по
   одному разу с точным содержимым; `_VIS09B_ALLOWED_FNS`/`VIS09B_ALLOWED_FNS` проверяются равенством
   «база ∪ {`fn:_open_slide`}»; `VIS-134` `(14,0)` — единственно верное значение (3+3+4+4). Мутации в тестах
   (удаление/дубль/лишняя строка, комментарий, откат счётчика) — красные; `FROZEN_TEST_FILES` сужен до `09d`
   обоснованно: 09b/09e/09f теперь проверяются точными allowlist-правилами, а не байт-равенством.
2. **`_open_slide` в `test_VIS09b.py` — реальная дыра закрыта:** холодный путь чтения слайда без ожидания
   `fonts.status === 'loaded'` мог измерить окно загрузки шрифтов в VIS-28/29 (самый длинный формульный слайд
   `l11[5]`), теперь ожидание стоит до замера `.deck-cell`; assertions и VIS-28/29 не тронуты.
3. **«Шрифты не загрузились».** См. «Расхождения», п. 2: отказ загрузки → `FontFaceSet.ready` разрешается,
   `fonts.status === 'loaded'`, индикатор по fallback-метрикам (16-14 — `true`, 02-19 — `false`); зависший без
   ответа запрос → `status` остаётся `loading`, индикатор скрыт (заявленная цена отсутствия таймаута).
   Для задачи «не мигать до загрузки шрифтов» это приемлемо; таймаут-фолбэк не требуется.

## Вердикт

- **VIS-137 — PASS** (структурный страж + мутанты, холодные 16-14/02-19/02-1, тёплый путь 02-1/`l11[5]`,
  идемпотентность `loadingdone`, закрытое вью — no-op, детекторы, независимый CDP-замер).
- **VIS-138 — PASS** (границы, байт-равенства, точные ре-бейзлайны без ослабления, мутанты; целевые прогоны
  и сборка сайта зелёные).
- Открытых блокеров нет; задача может переходить к ревьюеру.
