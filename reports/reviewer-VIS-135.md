# Ревьюер VIS-135 — пересчёт `autoShrink` после `document.fonts.ready` (холодный deep-link 16-14) и VIS-136

**Задача:** VIS-135 (поведение/код) и VIS-136 (границы/стражи). **Спека:** `specs/VIS-135.md` (стартовый коммит `7edd436`, уточнение формана Т.5).
**Ветка:** `autonomous-merged`, HEAD на входе `cc998ec`. **База VIS-135:** `7edd436`. **Дата:** 2026-12-20.
**Коммиты темы:** `7edd436` (спека), `9e1e300` (кодер, круг 1), `c6a2389` (кодер, круг 2 — Т.5), `cc998ec` (тестер).
**Роль:** ревьюер (`reviewer-vis135`). Код, тесты, спека, бэклог и PROGRESS не правились; записан только этот отчёт.

**Вердикт: PASS (VIS-135 — PASS, VIS-136 — PASS).** Блокирующих замечаний нет.

Проверено по существу, а не «тесты зелёные»: диффы коммитов и границы, независимый пересчёт счётчиков
allowlist, свой холодный deep-link (Chrome, свежий профиль, cache off, метрики до навигации, без resize,
шрифты придержаны `Fetch`), прогон в Docker и Chrome нативно.

## Критерий → доказательство → статус

| Критерий (спека/инвариант) | Доказательство (моя проверка) | Статус |
|---|---|---|
| **Т.1, `deck.js`.** Три функции и вызовы: `refreshSlideAfterFonts()` (guard `!opened`/`!canvas`/`document.fonts.status !== 'loaded'` → `renderSlide()`), `awaitSlideFonts()` (`status === 'loaded'`/`fontsWait` — выход, иначе `document.fonts.ready.then` со сбросом `fontsWait` и `refreshSlideAfterFonts()`), `watchSlideFonts()` (`loadingdone` → `refreshSlideAfterFonts`, guard в колбэке); `awaitSlideFonts();` в конце `renderSlide()` после блока `.deck-overflow`; `watchSlideFonts();` ровно один раз в `main()` между `buildLayer()` и `resize` | `git diff 7edd436 cc998ec -- env/js/deck.js`: только `+25` строк — `fontsWait` (:75), три функции (:234/:239/:248), вызовы (:360/:564); тела функций совпадают со спекой (Т.1); `git diff --numstat` по `deck.js` = `25 0`; `location.reload` в файле нет | PASS |
| **Т.1, неизменность ядра.** `autoShrink`/`contentOverflow`/`fit` байт-равны `7edd436`; `openSlides`/`showSlide`/`closeSlides` не тронуты; `current`/URL/тема/`scrollY`/`k` при пересчёте не меняются | Дифф — только новые функции/вызовы; `_auto_functions_unchanged` (test_VIS135) зелёный; мой замер холодного 16-14: `search` `?view=slides&slide=14`, `hash` `#l16`, тема `dark`, `scrollY 0`, `k 0.666667` до и после пересчёта совпали; после двух `loadingdone` — те же значения и те же кегли | PASS |
| **Т.1, no-op закрытого вью и идемпотентность.** При `opened=false` пересчёт ничего не делает; повторные `loadingdone` не меняют состояние | `refreshSlideAfterFonts` возвращается при `!opened`; тест тёплого пути: в чтении до клика два `loadingdone` — `.deck-canvas` нет, URL/чтение не изменились; в холодном 16-14 два `loadingdone` после успеха — `title/body/переполнение/индикатор/URL/тема/scrollY/k/текст` без изменений (мой прогон + факты `site_out/vis135/browser-cold-16-14.json`) | PASS |
| **VIS-135 (холодный 16-14).** Свежий профиль, `Network.setCacheDisabled(true)` до навигации, метрики 1280×900 до навигации, прямой `?view=slides&slide=14#l16`, без resize: после `fonts.status === 'loaded'` — title 48=2N, body 24=N, 0 переполнения, индикатор `false`, URL сохранён | **Мой независимый замер** (свой скрипт в `%TEMP%`, вне репозитория, на свежей сборке; шрифты придержаны `Fetch` до `.deck-title`, затем отпущены, **resize не отправлялся**): после шрифтов `title 48px`, `bodyFont 24px`, `bottom 803 ≤ bodyClient 832`, `bodyScroll 832`, `indicator false`, `search ?view=slides&slide=14`, `hash #l16`, `k 0.666667`; после `fonts.ready` без resize — то же; до шрифтов (придержаны) `48/24`, `bottom 862 > 832`, `indicator true` — переходное состояние до `ready` (см. «Замечания», п. 1). Прогон Chrome-теста: 4 passed | PASS |
| **VIS-135 (холодный 02-19).** Отдельный свежий профиль, `?view=slides&slide=19#l02`, без resize — 60/32, без переполнения и индикатора | Мой замер (тот же скрипт: `Fetch` придерживает шрифты, затем отпускает): до шрифтов `56/28` (fallback), после `fonts.status === 'loaded'` — `title 60px` (64−4), `bodyFont 32px` (36−4), `bottom 795 ≤ bodyClient 821`, `indicator false`, `search ?view=slides&slide=19`, `hash #l02`; факты тестера `browser-cold-02-19.json`: 60/32, 795/821, `false` | PASS |
| **VIS-135 (тёплый путь).** Чтение → `#cell-62`/`#cell-110` в видимую область → `#btn-slides`, без resize: 16-14 — 48/24, 02-19 — 60/32, индикатор `false` | `test_inv_vis135_browser_warm_path` зелёный (Chrome 4 passed); факты `browser-warm-path.json`: `warm_l16_14` 48/24, 803/832, `false`; `warm_l02_19` 60/32, 795/821, `false`, URL `?view=slides&slide=14#l16` / `19#l02`; закрытое вью на два `loadingdone` — no-op | PASS |
| **Детекторы VIS-135.** Структурный страж не вакуумен, мутанты красные; поведенческий детектор с нейтрализованным пересчётом красный | `test_inv_135_structure_and_detectors`: три функции/guard'ы/порядок/`autoShrink`-байт-равенство; мутанты (нет `watchSlideFonts`, нет `awaitSlideFonts`, нет `renderSlide()` в refresh, снят guard `status`, потерян `loadingdone`, правка `autoShrink`, ранний `awaitSlideFonts` до пометки) — красные; база `7edd436` страж не проходит. `test_inv_vis135_browser_detector_neutralized_refresh`: копия бандла с ранним `return` в `refreshSlideAfterFonts` — 48/24 + **индикатор `true`** (`bottom 803`, `bodyScroll 832`), приёмочное условие «48/24 без переполнения и индикатора» красное; прогон Chrome зелёный | PASS |
| **Т.2/Т.4, тесты и учёт.** `tests/test_VIS135.py` — 8 тестов (4 браузерных skip без браузера), свои helper'ы, `_open_slide` из `test_VIS09f.py` не используется, факты в `site_out/vis135/` (ignored), нет литерала `slides <число>`; `test_ENV01.py` — ровно +4/-0; `tests/README.md` обновлён | `--collect-only`: 8 tests; `grep` по `slides\s+\d+` — пусто; `_open_slide` в файле только в докстринге; `git diff --numstat 7edd436 cc998ec -- tests/test_ENV01.py` = `4 0`; `tests/test_ENV01.py:1089-1092` — 3 шаблона + комментарий VIS-135 (`^specs/VIS-135\.md$` уже в базе `7edd436`); в `tests/README.md:479` — запись VIS-135 с Т.5; `test_ENV01E` и `test_ENV01.py` зелёные в Docker | PASS |
| **VIS-136 (границы).** Дифф коммитов `VIS-135:` ⊆ разрешённых путей; обязательные пути в диффе; ноутбуки, `figures/**`, `design/**`, `env/**` кроме `deck.js`, ADR, бэклог/PROGRESS не тронуты; `test_VIS09b/09d.py` байт-равны `7edd436` | `git diff --stat 7edd436 cc998ec` — **9 файлов**: `specs/VIS-135.md`, `env/js/deck.js`, `tests/test_VIS135.py`, `tests/test_ENV01.py`, `tests/test_VIS09e.py`, `tests/test_VIS09f.py`, `tests/README.md`, `reports/coder-VIS-135.md`, `reports/tester-VIS-135.md` — все в разрешённых путях/Т.5; дифф по ноутбукам/`figures`/`design`/`env` (кроме `deck.js`)/`site`/`IMPROVEMENT-BACKLOG.md`/`docs/PROGRESS.md`/`docs/decisions` пуст; `git diff --numstat 7edd436 cc998ec -- tests/test_VIS09b.py tests/test_VIS09d.py` пуст (байт-равны); `test_inv_vis136_task_boundaries` зелёный в Docker | PASS |
| **VIS-136 (Т.5, `test_VIS09e.py::_env01_guard_problems`).** База `7edd436`, diff от неё ровно `+4/-0`; блоки VIS-09e (4) + VIS-09f (4) + VIS-135 (4) по одному разу; лишние/недостающие строки — красные; `VIS09F_ENV01_BASE = '8ebcf37'` сохранён; для вызова из замороженного `test_VIS09f` — ровно `+10/-0` с точным списком строк | `git diff --numstat 7edd436 cc998ec -- tests/test_ENV01.py` = `4 0`; независимо: `git diff --numstat 8ebcf37 cc998ec -- tests/test_ENV01.py` = `10 0`, `8ebcf37..7edd436` = `6 0` (VIS-09f 3 + спека VIS-135: 2 комментария + `^specs/VIS-135\.md$`); `ALLOWED_RX` (:1074-1092) содержит блоки VIS-09e (4), VIS-09f (4), VIS-135 (4) по одному разу; `_env01_guard_problems` сверяет точный список добавленных строк и запрещает удаления; детекторы в `test_VIS135.py` (удаление строк VIS-09e/09f/VIS-135, лишняя строка) — красные; `test_inv_127_guards_not_weakened` переведён на базу `VIS135_ENV01_BASE` (см. «Замечания», п. 4) | PASS |
| **VIS-136 (Т.5, `test_VIS09f.py` VIS-134).** `_line_diff_counts` `(3,0)` → `(10,0)`; VIS-09f-блок (4 строки) проверяется по-прежнему; откат/лишняя строка — красные | Дифф `test_VIS09f.py` — только комментарий и `(3,0)`→`(10,0)` в `test_inv_vis134_boundary_task_diff_and_frozen_corpus`; `(10,0)` — единственное фактически верное значение: `8ebcf37 → HEAD` = 3 (VIS-09f) + 3 (коммит спеки `7edd436`: 2 комментария + `specs/VIS-135.md`) + 4 (VIS-135); Т.5 `(7,0)` арифметически невыполнимо без удаления реальных строк; `_vis09f_rebaseline_problems` и мутант отката к `(3,0)` — красные; тест зелёный в Docker | PASS |
| **VIS-136 (детекторы).** Синтетическая история, расширение allowlist, снятие проверок — красные; ре-бейзлайн не ослабляет стражей | `test_inv_vis136_detector_synthetic_history` (учётный коммит исключается; задача с запрещённым путём и «учётный» с не-учётным путём ловятся), `test_inv_vis136_detector_allowlist_and_checks_removed` (лишний шаблон, удаление шаблона, лишняя строка, правка 09b/09d, правка 09e/09f вне разрешённых мест, удаление строки `VIS135_ENV01_EXTRAS`, лишняя строка в VIS-134, правка `autoShrink`, снятие `renderSlide()` — красные) — зелёные в Docker; `test_VIS09e`/`test_VIS09f` заморожены кроме разрешённых Т.5 мест (AST/диапазоны) | PASS |
| **Регресс не ослаблен.** VIS-130/132/133/124/125/28/29/100/101; `test_VIS09d.py` не тронут | `test_VIS09b/09d.py` байт-равны `7edd436`; `test_VIS09e.py` изменён только в `_env01_guard_problems`/константах и base-строке `test_inv_127`; `test_VIS09f.py` — только ожидание `(10,0)`; Docker: 86 passed / 22 skipped; Chrome: VIS-135 4 passed, VIS-09f/09e/09b browser 16 passed | PASS |
| **Документация.** `tests/README.md` — запись VIS-135 с Т.5; `env/README.md`, ADR, бэклог/PROGRESS по спеке не меняются | `git diff 7edd436 cc998ec -- tests/README.md`: одна строка-история VIS-135 (обновлена в круге 2 Т.5); `env/README.md`, `docs/decisions/`, `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md` в диффе отсутствуют — соответствует «Что НЕ делается» | PASS |

## Расхождения — оценка

1. **52/24 vs 48/24 + индикатор `true` до шрифтов.** Факт подтверждён моим замером: при придержанных `Fetch`
   шрифтах холодный 16-14 до `ready` даёт **48/24 + видимый индикатор переполнения** (`contentBottom 862 > 832`),
   а после `ready` — 48/24, 803/832, индикатор `false`. Без удержания (реальная гонка, мой отдельный прогон
   3 свежих профилей без `Fetch`) первый замер: в одном случае `52/24`, `contentBottom 836 > 832`, индикатор
   `false` (то самое «+4 px без индикатора» из бэклога), в двух — уже `48/24`, 803, `false`; после `fonts.ready`
   во всех трёх — 48/24, 803, `false`. То есть 52/24 и 48/24+индикатор — два переходных допороговых состояния
   одной и той же гонки; приёмочное условие (после `fonts.ready`, без resize) выполнено в обоих режимах.
   Детектор не ослабевает: при нейтрализованном пересчёте остаётся индикатор `true` (условие «48/24 без
   переполнения и индикатора» красное). Спеку/докстринги теста кодер/тестер привели к факту. **Не блокер.**
2. **Т.5 `(7,0)` → факт `(10,0)`.** Ошибка в Т.5: не учтены 3 строки коммита спеки `7edd436`
   (`8ebcf37 → 7edd436` = +6: 3 VIS-09f + 2 комментария + `^specs/VIS-135\.md$`). Независимый пересчёт
   `git diff --numstat`: `8ebcf37..HEAD` = **10/-0**, `7edd436..HEAD` = **4/-0**. `(10,0)` — корректно,
   страж VIS-134 сохранён (VIS-09f-блок по содержимому, откат/лишняя строка красные). **Не блокер.**
3. **Т.4 «ровно +4 строки».** Проверено: `7edd436..HEAD` по `tests/test_ENV01.py` = `+4/-0` (3 шаблона +
   1 строка комментария); строка `^specs/VIS-135\.md$` уже была в базе. Верно. **Не блокер.**
4. **`scroll-margin-top` в тёплом пути.** В чтении `scroll-margin-top` оставляет предыдущую ячейку первой
   видимой; тест после `scrollIntoView({block:'start'})` доводит прокрутку на `rect.top + 2`, resize не шлёт.
   Это особенность стенда, а не обход проверки: ожидания 48/24 и 60/32 не менялись, факты тёплого пути
   совпали с моим холодным замером и фактами тестера. **Не блокер.**

## Замечания (не блокируют PASS; на будущее / отдельными задачами)

1. **Мигание индикатора переполнения до `fonts.ready` (UX-замечание).** На холодном deep-link при
   медленной загрузке шрифтов (в тесте — искусственно придержаны) пользователь на время загрузки видит
   «Переполнение: содержимое выше холста — не обрезано»; после `fonts.ready` индикатор исчезает и слайд
   становится 48/24 без переполнения. До исправления дефект был хуже (залипшие 52/24 + 4 px без индикатора).
   Спека и критерии приёмки требуют состояние **после** загрузки шрифтов, поэтому это не нарушение
   инварианта VIS-135. Если хочется убрать мигание, это отдельная задача (скрывать пометку, пока
   `document.fonts.status !== 'loaded'`, или стабилизировать первичный замер) — менять `renderSlide` сверх
   Т.1 в рамках VIS-135 было нельзя. Рекомендую завести пункт бэклога/наблюдение, а не блокировать задачу.
2. **Устаревший докстринг `tests/test_VIS135.py:21-26`.** Модульный докстринг всё ещё говорит, что
   `tests/test_VIS09b/09d/09e/09f.py` «байт-равны базе»; после Т.5 это верно только для 09b/09d, а 09e/09f
   ограничены разрешёнными местами (проверка в коде именно такая — `FROZEN_TEST_FILES` vs
   `RESTRICTED_TEST_FILES`). Косметическое расхождение документации теста с фактической логикой; поправить
   при следующей правке файла.
3. **`test_inv_127_guards_not_weakened` в `tests/test_VIS09e.py`.** Кроме `_env01_guard_problems`/констант
   изменены base-строка (`VIS09F_ENV01_BASE` → `VIS135_ENV01_BASE`) и докстринг этого теста — формально
   шире буквального «только `_env01_guard_problems`/extras-константы» из Т.5, но это необходимый вызов
   перебазированного guard'а; проверка не ослаблена (+4/-0 от `7edd436`, ветка `8ebcf37` — +10/-0 с точным
   списком), что подтверждено мутантами. Замечание на будущее: в Т.5 стоило явно назвать и вызывающий тест.

## Логи прогонов (дословно)

Утечки `python -m http.server 8010` перед прогонами нет; существующие процессы на 8765 не трогались
(фильтр `Get-CimInstance Win32_Process` по `http.server` — только 8765). Пакеты не устанавливались;
`research/` не трогался; ноутбуки/фигуры не перевыгонялись.

### Сборка сайта и токены (нативно)

```
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 513
BUILD_RC=0
design/tokens.json: OK
TOKENS_RC=0
```

### Chrome нативно — VIS-135 (браузер)

Команда:
```
.venv-tests\Scripts\python.exe -m pytest tests/test_VIS135.py -k browser -q -p no:cacheprovider -rfE
```
```
....                                                                     [100%]
4 passed, 4 deselected in 21.24s
```

### Chrome нативно — регресс VIS-09f/09e/09b (браузер)

Команда:
```
.venv-tests\Scripts\python.exe -m pytest tests/test_VIS09f.py tests/test_VIS09e.py tests/test_VIS09b.py -k browser -q -p no:cacheprovider -rfE
```
```
................                                                         [100%]
16 passed, 47 deselected in 314.72s (0:05:14)
```

### Docker — целевой набор + регресс

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS135.py tests/test_VIS09f.py tests/test_VIS09e.py tests/test_VIS09d.py tests/test_VIS09b.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Дословные последние строки:
```
. ssss.....s.s.s......sss.ss.ss................ss........................ [ 66%]
.....ssssss.........................                                     [100%]
=========================== short test summary info ============================
SKIPPED [4] tests/test_VIS135.py:309: нет headless-браузера (Chrome/Edge/Chromium): браузерная проверка пропущена
SKIPPED [3] tests/test_VIS09f.py:535: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS09e.py:573: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [4] tests/test_VIS09e.py:431: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS09e.py:888: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS09e.py:1150: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [2] tests/test_VIS09d.py:898: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [6] tests/test_VIS09b.py:1725: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
86 passed, 22 skipped in 236.85s (0:03:56)
```
(`test_B13h` не запускался — `research/` не трогался.)

### Свой независимый холодный замер (скрипт в `%TEMP%`, вне репозитория; Chrome, свежий профиль)

Сценарий как в спеке: метрики 1280×900 до навигации, `Network.setCacheDisabled(true)`, прямой
`/read.html?view=slides&slide=14#l16` и `/read.html?view=slides&slide=19#l02`, `Fetch` придерживает
`*vendor/fonts/*.woff2` до `.deck-title`, затем отпускает; resize не отправляется.

| Сценарий | до шрифтов (придержаны) | после `fonts.status === 'loaded'`, без resize | после `fonts.ready` / двух `loadingdone` |
|---|---|---|---|
| 16-14 | title 48, body 24, `bottom 862 > bodyClient 832`, индикатор `true`, `fonts loading` | title **48**, body **24**, `bottom 803 ≤ 832`, `bodyScroll 832`, `indicator false`, URL `?view=slides&slide=14#l16` | то же; `search/hash/k/theme/scrollY/titleText` не меняются |
| 02-19 | title 56, body 28 (fallback), индикатор `false` | title **60**, body **32**, `bottom 795 ≤ bodyClient 821`, `indicator false`, URL `?view=slides&slide=19#l02` | то же |

Итог скрипта: `REVIEWER_INDEPENDENT_COLD_CHECK: OK`.
Без удержания шрифтов (3 свежих профиля, реальная гонка): первый замер — `52/24`, `bottom 836 > 832`,
индикатор `false` (профиль 1) и `48/24`, 803, `false` (профили 2–3); после `fonts.ready` во всех трёх —
`48/24`, 803, `false`.

## Вердикт

- **VIS-135 — PASS.** Поведение (холодный 16-14: 48/24, 0 переполнения, индикатор `false`, без resize;
  холодный 02-19: 60/32; тёплый путь: 48/24 и 60/32), идемпотентность, no-op закрытого вью, неизменность
  `current`/URL/темы/`scrollY`/`k`, детекторы (структурный не вакуумен, поведенческий красный при
  нейтрализации) подтверждены — независимым замером ревьюера, Docker- и Chrome-прогонами.
- **VIS-136 — PASS.** Границы диффа `7edd436..cc998ec` (9 файлов ⊆ разрешённых), замороженные
  `test_VIS09b/09d.py` байт-равны базе, `test_VIS09e/09f.py` изменены только в разрешённых Т.5 местах;
  ре-бейзлайн Т.5 не ослабляет стражей (`_env01_guard_problems`: база `7edd436`, +4/-0, блоки 4/4/4,
  мутанты красные; VIS-134: `(10,0)` — корректный пересчёт вместо ошибочного `(7,0)`); VIS-130/132/133/
  124/125/28/29/100/101 не ослаблены.
- Открытых блокеров нет. Замечания — в разделе «Замечания» (мигание индикатора до `fonts.ready`,
  устаревший докстринг `test_VIS135.py`, расширение Т.5 на вызов `test_inv_127`), все не блокирующие.
