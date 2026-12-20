# Отчёт тестера — VIS-135 (VIS-135/136)

**Задача:** VIS-135 · Слайды: пересчёт `autoShrink` после загрузки шрифтов (холодный deep-link 16-14 — 4 px);
VIS-136 · границы и стражи. **Спека:** `specs/VIS-135.md` (стартовый коммит `7edd436`; уточнение формана Т.5).
**Ветка:** `autonomous-merged`. **Проверялись коммиты:** `9e1e300` (круг 1), `c6a2389` (круг 2, ре-бейзлайн стражей).
**Дерево:** чистое, кроме untracked `research/` (не трогалось). **Коммит тестера:** `VIS-135: тесты VIS-135/136 и отчёт тестера`.

## Итог

- **VIS-135 — PASS.** Поведение подтверждено структурным стражем, холодным deep-link 16-14 (48/24, 0 переполнения,
  индикатор `false`, без resize), холодным 02-19 (60/32), тёплым путём (48/24 и 60/32); пересчёт идемпотентен,
  не меняет URL/тему/`scrollY`/`k`/текст; закрытое вью — no-op; мутанты и поведенческий детектор красные,
  структурный страж не вакуумен.
- **VIS-136 — PASS.** Дифф `VIS-135:`-коммитов = 8 файлов, все в разрешённых путях; замороженные
  `test_VIS09b/09d.py` байт-равны `7edd436`; `test_VIS09e/09f.py` изменены только в разрешённых Т.5 местах;
  ноутбуки/`figures/**`/`design/**`/`env/**` кроме `deck.js`/ADR/бэклог/PROGRESS в дифф не входят;
  ре-бейзлайн Т.5 не ослабляет стражей (см. «Оценка ре-бейзлайна»).
- **Расхождения:** (1) детектор при придержанных шрифтах даёт 48/24 + индикатор `true`, а не 52/24
  (52/24 — гонка без удержания; докстринги теста исправлены на факт, условие красноты выполнено);
  (2) Т.5 ждало `(7,0)`, фактический diff `8ebcf37 → HEAD` — `(10,0)` (учтены 3 строки коммита спеки `7edd436`);
  `(10,0)` — корректно. Инварианты не нарушены.

## `tests/test_VIS135.py` — 8 тестов

| # | Тест | Что подтверждает |
|---|---|---|
| 1 | `test_inv_vis135_structure_and_detectors` | Три функции `refreshSlideAfterFonts`/`awaitSlideFonts`/`watchSlideFonts`, guard'ы `opened`/`canvas`/`status === 'loaded'`, `document.fonts.ready.then`, `fontsWait`, `loadingdone`, `awaitSlideFonts();` после блока `.deck-overflow`, ровно один `watchSlideFonts();` в `main()` между `buildLayer()` и `resize`, `autoShrink`/`contentOverflow`/`fit` байт-равны `7edd436`, нет `location.reload` и литералов кегля. 7 мутантов (нет `watchSlideFonts();`, нет `awaitSlideFonts();`, нет `renderSlide()` в `refresh`, снят guard `status`, потерян `loadingdone`, правка `autoShrink`, вызов `awaitSlideFonts()` до пометки) — красные; база `7edd436` страж не проходит. |
| 2 | `test_inv_vis135_browser_cold_deep_link_16_14` | Свежий профиль, `Network.setCacheDisabled(true)`, метрики 1280×900 до навигации, прямой `?view=slides&slide=14#l16`, шрифты `*vendor/fonts/*.woff2` придержаны `Fetch` до `.deck-title`; без resize. До загрузки `loadingdone` ничего не меняет; после `fonts.status === 'loaded'` — title 48 = 2N, body 24 = N, `contentBottom 803 ≤ 832`, `scrollHeight ≤ clientHeight`, индикатор `false`, URL/тема/`scrollY`/`k`/текст не изменились; после `fonts.ready` — то же; два `loadingdone` — состояние идемпотентно. |
| 3 | `test_inv_vis135_browser_cold_deep_link_02_19` | Отдельный свежий профиль, `?view=slides&slide=19#l02`, без resize — 60/32, без переполнения и индикатора, URL сохранён. |
| 4 | `test_inv_vis135_browser_warm_path` | Свежий профиль → чтение → `#cell-62`/`#cell-110` в видимую область → `#btn-slides` без resize: 16-14 — 48/24, 02-19 — 60/32, индикатор `false`; закрытое вью на два `loadingdone` — no-op (нет `.deck-canvas`, URL/чтение не изменились). |
| 5 | `test_inv_vis135_browser_detector_neutralized_refresh` | Копия бандла с нейтрализованным `refreshSlideAfterFonts()` (ранний `return`): холодный 16-14 — 48/24 + индикатор `true` + `scrollHeight` (см. факты) → приёмочное условие «48/24 без переполнения и индикатора» красное; детектор не вакуумен. |
| 6 | `test_inv_vis136_task_boundaries` | Окно `VIS-135:` от коммита, добавившего `specs/VIS-135.md`; дифф ⊆ разрешённых путей; обязательные пути в диффе; `test_VIS09b/09d.py` байт-равны `7edd436`; `test_VIS09e/09f.py` — только разрешённые Т.5 места; `autoShrink`/`contentOverflow`/`fit` не изменены; `test_ENV01.py` ровно `+4/-0` и ровно три новых шаблона VIS-135; замороженные области не в диффе. |
| 7 | `test_inv_vis136_detector_synthetic_history` | Синтетическая история: учётный коммит исключается; коммит задачи с запрещённым путём ловится; «учётный» коммит с не-учётным путём не игнорируется. |
| 8 | `test_inv_vis136_detector_allowlist_and_checks_removed` | Детекторы ослабления: лишний шаблон `ALLOWED_RX`, удаление шаблона VIS-135, лишняя строка `test_ENV01`, правка `test_VIS09b/09d`, правка `test_VIS09e/09f` вне разрешённых Т.5 мест, откат `(10,0)`→`(3,0)`, удаление строки `VIS135_ENV01_EXTRAS`, лишняя строка в VIS-134 `test_VIS09f`, правка `autoShrink`, снятие `renderSlide()` в `refresh` — красные; `test_VIS09e._env01_guard_problems` на мутантах `test_ENV01` (удаление строк VIS-09e/09f/VIS-135, лишняя строка) — красный. |

Тест — 8 тестов (`python -m pytest tests/test_VIS135.py --collect-only -q`: `8 tests collected`), браузерных 4
(в Docker без Chrome — skip), структурный/VIS-136 идут всегда. Литерала числа слайдов нет; N и дефолты кеглей —
из `design/tokens.json`; `_open_slide` из `test_VIS09f.py` не используется; факты — `site_out/vis135/` (ignored).

## Правки тестера (только `tests/test_VIS135.py`, `tests/README.md`)

1. Докстринги поведенческого детектора приведены к фактическому поведению: при придержанных шрифтах fallback-замер
   даёт **48/24 + видимый индикатор переполнения** (52/24 + 4 px — состояние гонки без удержания); логика и условие
   красноты не менялись.
2. В холодный 16-14 добавлена сверка неизменности `search`/`hash`/`theme`/`scrollY`/`k`/`titleText` **до и после**
   пересчёта по шрифтам (раньше эти поля сверялись только между повторами `loadingdone`).
3. В детектор ре-бейзлайна добавлены мутанты «удаление строки `VIS135_ENV01_EXTRAS`» и «лишняя строка внутри
   разрешённой функции VIS-134 `test_VIS09f`» — оба красные (дыр в стражах не найдено, покрытие Т.5 расширено).
   `tests/test_VIS09e.py`/`test_VIS09f.py`/`test_ENV01.py` не правились — ослабления не обнаружено.

## Прогоны

Утечки `python -m http.server 8010` перед прогонами проверены (`Get-CimInstance Win32_Process`, фильтр по
CommandLine): процессов на 8010 нет; существующие четыре на 8765 не трогались.

### (a) Docker — целевой набор + регресс

```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS135.py tests/test_VIS09f.py tests/test_VIS09e.py tests/test_VIS09d.py tests/test_VIS09b.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider -rfEs
```

Последние строки (`%TEMP%\vis135-t-a.log`):

```
86 passed, 22 skipped in 277.71s (0:04:37)
```

(22 skipped — браузерные сценарии в Docker без Chrome; красных нет, `test_B13h` не запускался.)

### (b) Chrome нативно

```
.venv-tests\Scripts\python.exe -m pytest tests/test_VIS135.py -k browser -q -p no:cacheprovider -rfE
```
```
4 passed, 4 deselected in 21.81s
```

```
.venv-tests\Scripts\python.exe -m pytest tests/test_VIS09f.py tests/test_VIS09e.py tests/test_VIS09b.py -k browser -q -p no:cacheprovider -rfE
```
```
16 passed, 47 deselected in 320.85s (0:05:20)
```

### (c) После коммита тестера, чистое дерево

```
.venv-tests\Scripts\python.exe -m pytest tests/test_VIS135.py tests/test_ENV01.py -m "not slow" -q -p no:cacheprovider -rfE
```

```
33 passed in 96.44s (0:01:36)
```

(Чистое дерево, кроме untracked `research/`; прогон выполнен после коммита `VIS-135: тесты VIS-135/136 и отчёт тестера`.)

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
(`rc 0`)

```
.venv-tests\Scripts\python.exe design\build_tokens.py --check
```
```
design/tokens.json: OK
```
(`rc 0`)

### (e) Свой замер холодного deep-link (факты из `site_out/vis135/`)

| Сценарий | title | body | contentBottom / body.clientHeight | индикатор | URL |
|---|---|---|---|---|---|
| Холодный 16-14 (шрифты придержаны, до `fonts.ready`) | 48px | 24px | — (индикатор `true`) | **true** | `?view=slides&slide=14#l16` |
| Холодный 16-14 (после `fonts.status === 'loaded'`, без resize) | **48px = 2N** | **24px = N** | 803 / 832 | **false** | `?view=slides&slide=14#l16` |
| Холодный 16-14 после `fonts.ready` / двух `loadingdone` | 48px | 24px | 803 / 832 | false | то же |
| Холодный 02-19 (отдельный профиль) | **60px** | **32px** | 795 / 821 | false | `?view=slides&slide=19#l02` |
| Тёплый 16-14 (`#cell-62` → `#btn-slides`) | 48px | 24px | 803 / 832 | false | `?view=slides&slide=14#l16` |
| Тёплый 02-19 (`#cell-110` → `#btn-slides`) | 60px | 32px | 795 / 821 | false | `?view=slides&slide=19#l02` |
| Детектор (пересчёт нейтрализован) | 48px | 24px | 803 / 832 | **true** | `?view=slides&slide=14#l16` |

Прочее из фактов: `bodyScrollHeight 832 = bodyClientHeight`, `canvasScrollHeight 1080 = canvasClientHeight`,
`k = 0.666667`, `theme = dark`, `scrollY = 0`; в холодном 16-14 до и после пересчёта `search/hash/theme/scrollY/k/titleText`
совпадают.

## Границы VIS-136 — перечень

Дифф коммитов `VIS-135:` (`7edd436..c6a2389`, `git diff --stat`): **8 файлов** — `specs/VIS-135.md` (+17, Т.5),
`env/js/deck.js` (+25), `reports/coder-VIS-135.md` (+125), `tests/README.md` (+1), `tests/test_ENV01.py` (+4),
`tests/test_VIS135.py` (+1056), `tests/test_VIS09e.py` (+81/−), `tests/test_VIS09f.py` (+4/−) — все в разрешённых
путях (Т.5 добавил `test_VIS09e.py`/`test_VIS09f.py`). В диффе нет ноутбуков, `figures/**`, `design/**`,
`env/css/app.css`, `env/build.py`, `env/js/render.js`/`read.js`, ADR, `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`.
`tests/test_VIS09b.py`/`test_VIS09d.py` байт-равны `7edd436` (`git diff 7edd436 c6a2389 -- <файлы>` пуст);
`test_VIS09e/09f.py` проверены на «только разрешённые Т.5 места» (AST + построчные диапазоны + точное ожидание
VIS-134). VIS-130/132/133/124/125/28/29/100/101 не ослаблены: их файлы заморожены или ограничены Т.5, прогоны (a), (b2) зелёные.

## Оценка ре-бейзлайна Т.5

1. **`tests/test_VIS09e.py::_env01_guard_problems` — база `7edd436`, `+4/-0`. Верно.**
   В `7edd436` уже есть `^specs/VIS-135\.md$` и 2 строки комментария; кодер VIS-135 добавил ровно 4 строки
   (`VIS135_ENV01_EXTRAS`: комментарий + 3 шаблона) — независимая проверка `difflib` даёт `+4/-0`, добавленные строки
   совпадают по порядку с `VIS135_ENV01_EXTRAS`. Блоки VIS-09e (4), VIS-09f (4), VIS-135 (4) обязаны встречаться в
   `ALLOWED_RX` ровно по одному разу; лишние/недостающие строки — красные (мутанты в тесте 8). `VIS09F_ENV01_BASE =
   '8ebcf37'` сохранён (нужен `test_VIS09f`), `VIS09F_ENV01_EXTRAS` переименован в `VIS09F_ENV01_RX` без потери
   содержимого, ветка базы `8ebcf37` требует ровно `+10/-0` с точным списком строк — ослабления нет.
2. **`tests/test_VIS09f.py` VIS-134 `_line_diff_counts` — `(10,0)`. Корректно; Т.5 `(7,0)` — арифметическая ошибка.**
   Независимый подсчёт `8ebcf37 → HEAD` для `tests/test_ENV01.py`: **+10/−0** = 3 строки VIS-09f (3 шаблона) +
   **3 строки коммита спеки `7edd436`** (2 комментария + `^specs/VIS-135\.md$`) + 4 строки VIS-135. `8ebcf37` —
   коммит спеки VIS-09f, поэтому его 3 строки VIS-09f считаются добавленными, а строки спеки VIS-135 — нет.
   `(7,0)` требует удалить 3 реально существующие строки; `(10,0)` — единственное фактически верное значение.
   Страж сохранён: `VIS-09f`-блок (4 строки) по-прежнему проверяется по содержимому, откат к `(3,0)` — красный
   (мутант в тесте 8). Строка `VIS135_ENV01_RX`/`VIS135_ENV01_SPEC_LINES` в `test_VIS09e.py` меняет только
   замороженную проверку allowlist, а не логику VIS-134.

## Расхождения (честно)

1. **52/24 vs 48/24 + индикатор.** Спека (и докстринг детектора кодера) ожидали при нейтрализованном пересчёте
   холодный 16-14 = 52/24 + 4 px. В этом окружении при придержанных `Fetch` шрифтах fallback-замер до шрифтов
   доходит по лестнице `autoShrink` до полов 2N/N (**48/24**), но переполнение остаётся — **индикатор `true`**
   (`contentBottom 803 ≤ 832`, но видимая пометка переполнения); 52/24 + 4 px — состояние гонки без удержания.
   Детектор от этого не ослабевает: без пересчёта приёмочное условие «48/24 + нет переполнения и индикатора»
   нарушено (индикатор `true`), тест зелёный только с пересчётом. Докстринги теста приведены к факту (правка тестера).
2. **Т.5 `(7,0)` → факт `(10,0)`.** См. «Оценка ре-бейзлайна», п. 2; `(10,0)` принято, Т.5 `(7,0)` невыполнимо
   без удаления строк.
3. **Т.4 «ровно +4 строки».** В базе `7edd436` уже есть `^specs/VIS-135\.md$`; кодер добавил 3 шаблона + 1 строку
   комментария = ровно `+4/-0`; `test_inv_vis136_task_boundaries` фиксирует ровно три новых шаблона и `+4/-0`. Верно.
4. **Тёплый путь.** `scroll-margin-top` чтения оставляет сверху предыдущую ячейку; тест после
   `scrollIntoView({block:'start'})` доводит прокрутку на `rect.top + 2`, resize не шлётся; ожидания 48/24 и 60/32
   не менялись. Поведение подтверждено фактами (b).

## Вердикт

- **VIS-135 — PASS** (поведение, идемпотентность, no-op закрытого вью, холодный/тёплый пути, детекторы, Т.5).
- **VIS-136 — PASS** (границы, замороженные файлы, ре-бейзлайн без ослабления, детекторы).
- Задача может переходить к ревьюеру; открытых блокеров нет.
