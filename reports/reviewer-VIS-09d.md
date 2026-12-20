# VIS-09d — отчёт ревьюера

**Задача:** VIS-09d — (а) автокегль текста при переполнении до N = 24 (`env/js/deck.js`), (б) заголовки
code-стартовых слайдов 02/16 из существующего текста (`env/build.py`); инварианты VIS-100…VIS-104.
**Спека:** `specs/VIS-09d.md` (включая «Уточнение формана (2026-12-20)» — Т.7). **Ветка:** `autonomous-merged`.
**HEAD:** `6ec86c1`. **Коммиты задачи:** спека `68ed8f2`; реализация `b615f1d` (круг 1); круг 2 `5c905a8`;
тестер `6ec86c1`. **Планировочный/учётный коммит формана** `24470b6` (бэклог, PROGRESS, `specs/VIS-08b.md`,
`specs/VIS-14.md`, +4 строки `test_ENV01.py`; `specs/VIS-09d.md`) — не часть задачи. **Дата:** 2026-12-20.
**Окружение:** Docker `course-tests:latest` — pytest (быстрый набор 9 файлов, `test_VIS13.py`); нативно
`.venv-tests` — headless Chrome (браузерные тесты), `site/build_site.py`, `design/build_tokens.py --check`,
независимые проверки (git, AST, JSON). Ничего не устанавливалось; `test_B13h` не гонялся (`research/` не
трогалась); `tests/test_VIS14.py` в репозитории отсутствует (подтверждено `Test-Path` → False). Утечек
`python -m http.server 8010` перед прогонами не было (`Get-CimInstance Win32_Process`), порт 8765 не трогался.

## Вердикт: **FIX**

Реализация (а) и (б), ре-бейзлайн стражей и инварианты VIS-100…VIS-103 — в порядке. Блокирующий дефект один:
**граничный тест VIS-104 устарел относительно Т.7 и не покрывает круг 2/коммит тестера** (файл
`tests/test_VIS13.py`, разрешённый VIS-09d по Т.7, в списках теста по-прежнему запрещён, а окно диффа
закрывается `b615f1d`). Это не ослабление тестов и не дефект кода/поведения, но инвариант VIS-104 для
фактического диффа задачи не выполнен (п. 1 ниже). Дополнительно форман должен внести в Т.1 уточнение про
пол `2N` на KaTeX, чтобы спека соответствовала факту (п. 2).

## Критерий → доказательство → статус

| # | Критерий приёмки (спека) | Доказательство | Статус |
|---|---|---|---|
| 1 | Дифф задачи ⊆ «Разрешённые пути»; путей из «Не входит» нет (VIS-104) | Реализационный дифф `10ed737..b615f1d` — 9 путей, все ⊆ разрешённых (`env/README.md`, `env/build.py`, `env/js/deck.js`, `reports/coder-VIS-09d.md`, `tests/README.md`, `tests/test_ENV01.py`, `tests/test_VIS09b.py`, `tests/test_VIS09c.py`, `tests/test_VIS09d.py`). Круг 2 `5c905a8` — `reports/coder-VIS-09d.md` + `tests/test_VIS13.py` (разрешён Т.7). Тестер `6ec86c1` — `tests/test_VIS09d.py`, `tests/README.md`, `reports/tester-VIS-09d.md`. Ноутбуки (0 изменённых `*.ipynb`), `figures/**`, `course_viz/**`, `design/**`, `env/css/app.css`, `docs/decisions/**` — не в диффе задачи; `TOOL_FILES` не тронуты (`tool_sha256` 24/24 ≡ `25a05e1e…1cfa`); бэклог/PROGRESS — только в учётном коммите формана `24470b6`. **Но:** сам тест VIS-104 проверяет лишь `10ed737..b615f1d` и запрещает `tests/test_VIS13.py` (см. «Замечания», Б-1). | **FAIL (тест VIS-104)**; реализация — OK |
| 2 | (а) VIS-100: `autoShrink()`/`contentOverflow()`; ступени ≥ N; caption не трогается; фигуры не масштабируются; сброс; VIS-28/28-browser/VIS-29 зелёные | `deck.js:173–213` — `contentOverflow()` = прежняя формула в координатах холста; `autoShrink()` — `SHRINK_VARS` = title/lead/body, `SHRINK_STEP=4`, `value = Math.max(floor, defaults[name] - 4·s)`, `removeProperty` до первого замера, только `style.setProperty(name, value + 'px')`, без литералов px; вызов в `renderSlide()` до `.deck-overflow`; `layout`/фигуры/`stage` не трогаются; `overflow: hidden` нет. VIS-28 Docker: CSS не менялся, все `font-size` = `var(--slide-*)`. Chrome: `test_VIS09b.py -k browser` — 8 passed, включая неослабленный `test_vis28_29_browser_font_scale_and_overflow_indicator` и мутанты VIS-28. Пол `2N` на KaTeX — отступление от буквы Т.1, обосновано VIS-28 (см. «Замечания», Н-1); не ослабление. | **PASS** (с уточнением Т.1 форман) |
| 3 | (а) VIS-101: переполненные 02/16 после (а) ⊆ `PRE_OVERFLOW`; пометка только при N | Chrome-факт (`site_out/vis09d/browser-overflow-facts.json`, перегенерирован этим прогоном): l02 было 10 → **9** `{1,8,9,11,12,14,15,16,18}` (ушёл n19: body 28 / title 56); l16 было 2 → **1** `{14}` (n13 влез: body 28 / title 56). На всех оставшихся переполненных `--slide-font-body = 24px`; на непереполнявшихся сброс работает (l02 n0/n2/n10/n13: body 36 / title 64 / lead 44). `PRE_OVERFLOW` в тесте = Ф.9 спеки; тест проверяет `⊆`, `body == N` на помеченных и дефолт на непереполнявшихся — не подгонка. `contentOverflow()` в координатах холста, `autoShrink` не трогает фигуры/размеры; детекторы `getBoundingClientRect`/потерянного терма/масштаба фигуры — красные. | **PASS** |
| 4 | (б) VIS-102: 5 слайдов Т.2 получают заголовки; title ⊆ source; уже-ATX не изменились | Собранный бандл (`site_build/env/data/l02.json`, `l16.json`): l02 n19 — «Итоги»; l16 n11 — «Визуализация и интерпретация графиков», n13 — «Пример: корпус A/B-тестов компании», n14 — «Что получилось», n15 — «Эффект малых исследований». Каждый title — подстрока markdown-source ячейки (независимая проверка: l02 n19 — markdown-ячейка индекса 88 / cell 110; l16 n11 — 39/57; n13 — 0,43/61; n14 — 45,47/62; n15 — 48/68). Правило в `env/build.py:497–548`: ATX relaxed (первая непустая строка) → bold-лид → предшествующий ATX H2–H4 в окне 8 → «Слайд N+1». `_slide_title`/`_atx_title` AST-равны базе (тест). `_deck_marked_slides` использует `_deck_slide_title`, чтение — `_slide_title`. Дубли n11=n10, n13=n12 — осознанны (Т.2). Детекторы приоритета/окна/H1,H6/подмены/удаления — зелёные. | **PASS** |
| 5 | VIS-103: чтение/колода не задеты | `site_build/env/manifest.json`: schema 2, 24 занятия, `sum(slides)=513`, `sum(deck_slides)=500`, l02 — 30 чтения / 20 колоды, l16 — 19 / 16. Ноутбуки: `git diff --name-only ad3ad99 6ec86c1 -- "*.ipynb"` — 0 файлов (все 24 байт-равны базе; `metadata.slideshow` не трогался); `test_AI_core_untouched.py` в диффе отсутствует и passed в Docker. | **PASS** |
| 6 | Ре-бейзлайн стражей ровно по Т.4, без ослабления; VIS-77/78/82/83 зелёные | `git diff 10ed737 b615f1d -- tests/test_VIS09b.py` — один hunk (title-цикл VIS-72: ожидание `_deck_slide_title` + подстрока source); `tests/test_VIS09c.py` — изменены ровно 2 функции (`_expected_title`, `_vis78_problems`; независимая AST-сверка: changed = `['_expected_title','_vis78_problems']`, удалённых/добавленных функций нет); проверки cells/role/source/чисел (`_vis31_problems`, `_vis31_number_problems`, числа `0.01237`/`57.4`) не тронуты. Docker: `test_VIS09c.py` passed; VIS-77/78/82/83 — passed. | **PASS** |
| 7 | Быстрый набор, сборка, токены, браузер | Docker 9 файлов: **236 passed, 9 skipped** (skip — headless Chrome в контейнере + `build.py --verify` без docker-образа), rc 0. Chrome нативно `-k browser`: **8 passed, 39 deselected**, rc 0. `site/build_site.py`: rc 0, `env: lessons 24, slides 513`. `design/build_tokens.py --check`: rc 0. | **PASS** |
| 8 | Один коммит `VIS-09d: …`; PROGRESS/бэклог — форман | Коммиты задачи `b615f1d`, `5c905a8`, `6ec86c1` (плюс спека `68ed8f2`) — тема `VIS-09d:`; отдельные коммиты кругов/тестера — штатный ход пайплайна (как у VIS-13). `docs/PROGRESS.md`/бэклог в диффе задачи отсутствуют (учёт — `24470b6`, форман). | **PASS** |

## Замечания

### Блокирующие

**Б-1. VIS-104 не покрывает круг 2 и тестера; `tests/test_VIS13.py` запрещён списками теста вопреки Т.7.**

- `tests/test_VIS09d.py:626–636`: `_implementation_commit()` = первый коммит, трогающий
  `tests/test_VIS09d.py` → `b615f1d`; `_start_commit()` = `10ed737`; проверка VIS-104 идёт по
  `10ed737..b615f1d` (9 путей). Круг 2 `5c905a8` (`tests/test_VIS13.py` — разрешён Т.7) и коммит тестера
  `6ec86c1` в окно не входят.
- `tests/test_VIS09d.py:74–87` (`ALLOWED_RX`) не содержит `tests/test_VIS13.py`;
  `:88–97` (`FORBIDDEN_RX`, строка 95: `^tests/(?!test_VIS09d\.py$|test_VIS09b\.py$|test_VIS09c\.py$|test_ENV01\.py$|README\.md$)`)
  его запрещает; детектор `test_inv_vis104_detector_lists` (`:704`) прямо требует, чтобы
  `tests/test_VIS13.py` был banned. Это противоречит Т.7 («Границы VIS-09d: `tests/test_VIS13.py` (только этот
  allowlist)»).
- Воспроизведено на текущем HEAD (`_paths(start, HEAD)`): 16 путей, `outside_allowed` =
  `in_forbidden` = `['IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md', 'specs/VIS-08b.md', 'specs/VIS-14.md', 'tests/test_VIS13.py']`;
  для `['tests/test_VIS13.py']` обе функции непусты. Четыре первых пути — из учётного коммита формана
  `24470b6`, в дифф задачи не входят; `tests/test_VIS13.py` — файл, изменённый самой задачей (Т.7).
- VIS-107 в `tests/test_VIS13.py` этот пробел не закрывает: он про границы VIS-13 (`_closing_commit` теперь
  берёт только коммиты с темой `VIS-13:`), а VIS-106 проверяет лишь allowlist функций в `tests/test_VIS09c.py`.
- **Оценка:** не ослабление тестов и не дефект поведения, но инвариант VIS-104 («дифф задачи ⊆ разрешённых»)
  для фактического диффа задачи не проверен, а список запретов теста противоречит спеке.
  По правилу «инвариант без теста — задача не закрыта» — **блокирует PASS**.

**Как закрыть (круг 3, только `tests/test_VIS09d.py`; код не трогать):**
1. В `ALLOWED_RX` добавить `r'^tests/test_VIS13\.py$'` (по Т.7; содержательные ограничения этого файла уже
   сторожит VIS-106 в `tests/test_VIS13.py`); в `FORBIDDEN_RX` исключить `test_VIS13.py` из негативного
   lookahead; в `test_inv_vis104_detector_lists` перенести `tests/test_VIS13.py` из `banned` в `allowed`.
2. Расширить окно VIS-104 на все коммиты задачи. Осторожно: наивное «закрывающий = HEAD» или «последний
   коммит с темой `VIS-09d:`» захватит учётный `24470b6` (тема начинается с `VIS-09d:`, а в нём
   `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`, `specs/VIS-14.md`, `specs/VIS-08b.md` — запрещённые для
   VIS-09d пути). Вариант: считать коммитами задачи коммиты `START..<закрывающий>`, у которых тема
   начинается с `VIS-09d:` **и** которые меняют хотя бы один из файлов ядра задачи
   (`env/build.py`, `env/js/deck.js`, `tests/test_VIS09d.py`, `tests/test_VIS13.py`), и проверять каждый
   такой коммит по отдельности (объединение путей) — тогда `b615f1d`, `5c905a8`, `6ec86c1` проверяются,
   учётный `24470b6` (не трогает ядро) — нет. Простой вариант: закрывающий коммит = последний
   `VIS-09d:`-коммит, трогающий `tests/test_VIS09d.py` (`6ec86c1`), а дифф брать по коммитам задачи, как
   выше. Определение «закрывающего» и правило фильтрации согласовать с форманом и, если нужно, дописать
   в VIS-104 спеки.
3. Обновить детектор синтетической истории: добавить кейс «меж коммитами задачи — чужой/учётный коммит с
   запрещёнными путями» (не попадает в проверку задачи) и «коммит задачи с запрещённым путём» (красный).
   `test_inv_vis104_boundary_task_diff_within_allowed` должен на текущем дереве проверять все три
   коммита задачи (в т.ч. `tests/test_VIS13.py` в `task`).
4. Прогон: `tests/test_VIS09d.py tests/test_VIS13.py tests/test_VIS09b.py tests/test_VIS09c.py
   tests/test_ENV01.py` (Docker) + `tests/test_VIS09b.py -k browser` (Chrome).

### Неблокирующие / требует форман

**Н-1. Пол `2N` на KaTeX — отступление от буквы Т.1; требует уточнения спеки (не отката кода).**

- Буква Т.1: «заголовок (`.deck-title`/`h1-h3`) и KaTeX (`.katex`) уменьшаются через `--slide-font-title`»
  (до 24). Код (`deck.js:201–207`): на слайдах с `.katex` пол `--slide-font-title` = `2N = 48`, иначе
  `N = 24`. Это отступление от буквы, но **не ослабление**:
  - причина — существующее ограничение VIS-28-browser: `test_VIS28` требует `minSize ≥ N × k` для
    видимого текста, а KaTeX-скрипты (`.mtight`/`.sizing.size1`) — `0.5em` от `.katex`
    (`env/css/app.css:216`: `.katex { font-size: var(--slide-font-title) }`). При `title = 24` скрипты
    дают 12 px: при k = 0.6667 (1280×900) порог `N×k = 16`, при k = 1 (окно ≥ холста) порог 24 → нужно
    `.katex ≥ 48 = 2N`. Пол 2N — минимально достаточный для худшего k = 1;
  - CSS не менялся; VIS-28 структурный и браузерный не менялись и зелёные (Docker + Chrome); все ступени
    ≥ N (`max(floor, …)`); caption не трогается; пол привязан именно к `.katex`:
    `hasKatex = !!canvas.querySelector('.katex')` (`deck.js:203`), структурный детектор это требует, мутант
    `hasKatex = true` (пол на всех слайдах) — красный;
  - факт Chrome: не-KaTeX переполненные слайды l02 n1/n9/n18 — `title 24px`, KaTeX-слайды — `title 48px`;
    l16 n14 (формулы) остаётся переполненным (`body 24 / title 48`) — прогноз спеки «влезает» не
    подтвердился, но это ⊆ `PRE_OVERFLOW`, VIS-101 не ослаблен; n13 (forest) влез (body 28 / title 56),
    что лучше прогноза спеки.
- **Тест «пол только при KaTeX»:** структурный детектор есть (см. выше), браузерный тест VIS-101 явно
  проверяет `body == N` на переполненных и дефолт на непереполнявшихся, но не проверяет утверждение
  `title == 24` на не-KaTeX переполненном слайде. Факт есть в `browser-overflow-facts.json` (l02 n1/n9/n18),
  тестом не закреплён. Необязательно (можно добавить в VIS-101-browser или оставить как факт).
- **Обновлять ли Т.1:** да, форман вносит уточнение в `specs/VIS-09d.md`. Записать так, чтобы это не
  выглядело подгонкой: отдельный блок «Поправка Т.1 (KaTeX-пол)» с (1) источником ограничения — VIS-28-browser
  `minSize ≥ N×k` и `.mtight = 0.5em` от `.katex`; (2) выводом `title ≥ 2N` при k = 1; (3) явной областью
  действия — только `--slide-font-title` на слайдах с `.katex`, иначе `N`; лестница и clamp не меняются,
  VIS-28/29 и CSS не ослаблялись, тесты не менялись; (4) фактами замера: 02 — 10→9 (`{1,8,9,11,12,14,15,16,18}`),
  16 — 2→1 (`{14}`), n13 влез, n14 (формулы) остаётся; (5) обновлённым прогнозом/таблицей лестницы.
  В бэклоге/PROGRESS (форман) — остаточные переполнения **9 (02) и 1 (16, n14 формулы)**, а не «n13 forest»,
  как было в черновой записи «Документация» спеки.

**Н-2. Прочие расхождения — оценка.**

- **Прогноз переполнения** (Т.1 «Математическая корректность»): оценка, факт — браузерный замер. n13 влез
  вопреки прогнозу (в лучшую сторону); n14 остался из-за пола KaTeX. Оба факта задокументированы в
  отчёте кодера, `env/README.md`, отчёте тестера и здесь; в VIS-101 проверен `⊆ PRE_OVERFLOW`, а не
  подогнанный список. ОК.
- **Диапазон диффа.** `10ed737..b615f1d` — 9 путей; `10ed737..5c905a8` — 10 (добавлены
  `reports/coder-VIS-09d.md` и `tests/test_VIS13.py`; в постановке указано 11 — фактически 10);
  `10ed737..6ec86c1` — 16 путей: 12 путей задачи (9 + `tests/test_VIS13.py` + `reports/tester-VIS-09d.md`
  + `specs/VIS-09d.md`) и 4 чужих/учётных из `24470b6` (`IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`,
  `specs/VIS-14.md`, `specs/VIS-08b.md`). В постановке «12» — это как раз 12 путей задачи; фактические
  16 получаются из-за учётного коммита формана. ОК, если VIS-104 считает только коммиты задачи (см. Б-1).
- **`ALLOWED_RX` в `tests/test_ENV01.py`:** блок VIS-09d — ровно 4 строки (`specs/VIS-09d.md`,
  `tests/test_VIS09d.py`, отчёты, циклы); `^specs/VIS-09d\.md$` была добавлена коммитом спеки, кодер
  добавил 3. Позже `24470b6` добавил 4 строки для VIS-14/VIS-08b — вне задачи. ОК.
- **`test_VIS14.py` отсутствует** — подтверждено, из прогона исключён. `test_B13h` не гонялся (`research/`).
- **Фигуры не масштабируются:** подтверждено структурно (код `autoShrink` не трогает фигуры/размеры,
  CSS не менялся); попиксельного замера «до/после» в браузерном тесте нет — честно указано тестером.
  Необязательное замечание на будущее.
- **Именование** `test_inv_101_…` → `test_inv_vis101_…` (тестер) — косметика, ID в имени есть.

## VIS-13: allowlist и граница — PASS

- `tests/test_VIS13.py` (круг 2 `5c905a8`): `VIS09C_VIS09D_FNS = {'_expected_title', '_vis78_problems'}` —
  ровно изменённые VIS-09d функции `tests/test_VIS09c.py` (AST-сверка `10ed737..b615f1d`: changed =
  `['_expected_title','_vis78_problems']`, deleted/added = ∅; изменённый module-docstring функцией не
  является). Новый `test_vis106_vis09d_title_fns_allowed_but_vis80_vis83_guarded` проверяет: множество
  разрешённых == этим двум; изменённые функции относительно коммита спеки VIS-13 ==
  `VIS09C_REBASELINE_FNS | VIS09C_VIS09D_FNS`; мутанты `_expected_title`/`_vis78_problems` — зелёные;
  мутанты `test_inv_vis80_ai_core_layer`, `_vis83_reading_problems`,
  `test_inv_vis83_reading_marked_equals_auto` — красные. **VIS-80/83 не ослаблены.**
- `_closing_commit` (VIS-107): теперь последний коммит с темой `VIS-13:`, меняющий `tests/test_VIS13.py`;
  чужие коммиты (`VIS-09d:`) закрывающими не считаются. Это исправление ложной атрибуции, а не ослабление:
  закрывающий VIS-13 остаётся `9650691` («VIS-13: тесты инвариантов…»); VIS-80/83/VIS-99 защищены сверками
  с коммитом спеки VIS-13. Добавлен детектор синтетической истории
  `test_vis107_detector_foreign_commit_touching_test_not_closing`. Docker:
  `tests/test_VIS13.py -q -m "not slow"` — **15 passed in 16.22s**; в общем прогоне 9 файлов — passed.
- `tests/test_ENV01.py` для VIS-13 — без новых строк сверх блока задачи (Т.7). ОК.

## Прогоны (дословно)

### Docker: быстрый набор 9 файлов (`-m "not slow"`)

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS09d.py tests/test_VIS09b.py tests/test_VIS09c.py tests/test_VIS09a.py tests/test_ENV68.py tests/test_ENV01.py tests/test_AI_core_untouched.py tests/test_VIS08a.py tests/test_VIS13.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Последние строки:
```
......ss.............................ssssss......................... [ 29%]
........................................................................ [ 58%]
........................................................................ [ 88%]
..s..........................                                            [100%]
=========================== short test summary info ============================
SKIPPED [2] tests/test_VIS09d.py:763: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [6] tests/test_VIS09b.py:1615: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS08a.py:720: build.py --verify требует docker-образа
236 passed, 9 skipped in 1561.10s (0:26:01)
```
(`rc=0`.)

### Docker: отдельно `tests/test_VIS13.py`

```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS13.py -q -m "not slow" -p no:cacheprovider -rfEs
...............                                                          [100%]
15 passed in 16.22s
```

### Chrome нативно: браузерные тесты

```
.venv-tests\Scripts\python.exe -m pytest tests/test_VIS09d.py tests/test_VIS09b.py -k browser -q -p no:cacheprovider -rfE
........                                                                 [100%]
8 passed, 39 deselected in 272.81s (0:04:32)
```
(`rc=0`; в составе 2 браузерных VIS-09d + 6 VIS-09b, включая неослабленный VIS-28-browser и мутанты.)

### Нативно: сборка, токены, факты

```
$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe site\build_site.py
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 513
rc=0

.venv-tests\Scripts\python.exe design\build_tokens.py --check
design/tokens.json: OK
rc=0
```

Факты переполнения после прогона Chrome (`site_out/vis09d/browser-overflow-facts.json`):
```
l02 overflow: [1, 8, 9, 11, 12, 14, 15, 16, 18] count 9
  n 1 body 24px title 24px lead 24px minSize 24 k 0.666667
  n 8 body 24px title 48px lead 24px minSize 24 k 0.666667
  n 9 body 24px title 24px lead 24px minSize 24 k 0.666667
  n 11 body 24px title 48px lead 24px minSize 24 k 0.666667
  n 12 body 24px title 48px lead 24px minSize 24 k 0.666667
  n 14 body 24px title 48px lead 24px minSize 24 k 0.666667
  n 15 body 24px title 48px lead 24px minSize 24 k 0.666667
  n 16 body 24px title 48px lead 24px minSize 24 k 0.666667
  n 18 body 24px title 24px lead 24px minSize 24 k 0.666667
l16 overflow: [14] count 1
  n 14 body 24px title 48px lead 24px minSize 24 k 0.666667
l02 n19: indicator False body 28px title 56px lead 36px
l16 n13: indicator False body 28px title 56px lead 36px
l02 n0:  indicator False body 36px title 64px lead 44px
l02 n2:  indicator False body 36px title 64px lead 44px
l02 n10: indicator False body 36px title 64px lead 44px
l02 n13: indicator False body 36px title 64px lead 44px
```

Воспроизведение дефекта Б-1 (нативно, `_paths(start, HEAD)` из `tests/test_VIS09d.py`):
```
START 10ed737288ba7a814078827ef1f0081715910876 impl b615f1df6461487c1a8a9c48fbd80c6933837f20 HEAD 6ec86c1ecd5355b7d9f29c441ee01df1824b22cd
paths 10ed737..HEAD: 16 [... 'tests/test_VIS13.py']
outside_allowed: ['IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md', 'specs/VIS-08b.md', 'specs/VIS-14.md', 'tests/test_VIS13.py']
in_forbidden: ['IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md', 'specs/VIS-08b.md', 'specs/VIS-14.md', 'tests/test_VIS13.py']
test_VIS13 in outside_allowed: ['tests/test_VIS13.py']
test_VIS13 in in_forbidden: ['tests/test_VIS13.py']
```
(Первые четыре пути — из учётного `24470b6`, не из задачи; `tests/test_VIS13.py` — из круга 2 по Т.7.)

## Итог

**FIX.** Код (а)/(б), ре-бейзлайн VIS-31/72/78, VIS-13 allowlist, VIS-100…VIS-103 и все прогоны — PASS
(236 passed / 9 skipped Docker, 8 passed Chrome, 15 passed VIS-13, сборка и токены rc 0). Блокирует PASS
одно: **VIS-104 проверяет только `10ed737..b615f1d`, а `tests/test_VIS13.py` (изменён задачей, разрешён Т.7)
в `FORBIDDEN_RX`/banned-детекторе теста** — инвариант границ для фактического диффа не выполнен; нужно
поправить `tests/test_VIS09d.py` (круг 3, см. Б-1), код не трогать. Форману — уточнить Т.1 про пол `2N` на
KaTeX и записать в бэклог/PROGRESS фактические остатки (02 — 9, 16 — n14 формулы), а не «n13 forest».

## Круг 2 (2026-12-20) — вердикт по FIX Б-1

**Вход:** HEAD `a638632` (VIS-14, другая задача); коммиты VIS-09d: `b615f1d` (кодер к1), `5c905a8` (кодер к2 —
VIS-13 allowlist), `6ec86c1` (тестер к1/2), `5e71809` (ревьюер FIX), `96aad72` (спека — уточнения формана),
`713c5dc` (кодер к3 — VIS-104), `5882e34`, `65a931a` (тестер к3). Дерево чистое, кроме untracked `research/`
(не трогалось). **Окружение:** Docker `course-tests:latest` (6 файлов), нативно `.venv-tests` — импорт
`tests/test_VIS09d.py` и прямой прогон `-k vis104`, `site/build_site.py`, `design/build_tokens.py --check`,
AST-сверка, git. Ничего не устанавливалось; `test_B13h` не гонялся; утечек `http.server 8010` нет (в
`Win32_Process` только `http.server 8765` — не трогался).

### Вердикт: **PASS** (Б-1 закрыт)

### 1. Б-1 закрыт: VIS-104 покрывает круг 2 и не захватывает учётные коммиты

- `tests/test_VIS09d.py:91` — `r'^tests/test_VIS13\.py$'` в `ALLOWED_RX`; `:104` — `test_VIS13.py` добавлен в
  негативный lookahead `FORBIDDEN_RX` (т.е. больше не запрещён); `test_inv_vis104_detector_lists`
  (`:767–807`) переносит `tests/test_VIS13.py` из `banned` в `allowed` и проверяет детектор его отсутствия
  через `try/finally`.
- Импорт модуля на репозитории (нативно):
  ```
  START 10ed737288ba7a814078827ef1f0081715910876
  closing 5882e34332feefcafbdb5cf2d000bb91c52d7e40 VIS-09d: круг 3 — тесты VIS-104 (окно по коммитам задачи, test_VIS13.py разрешён) и отчёт
  commits [('65a931a31447e26903dd86661a147deeac30eebb', 'VIS-09d: круг 3 — отчёт тестера: прогон (b) на закоммиченном окне'), ('5882e34332feefcafbdb5cf2d000bb91c52d7e40', 'VIS-09d: круг 3 — тесты VIS-104 (окно по коммитам задачи, test_VIS13.py разрешён) и отчёт'), ('713c5dca011595bd77526d49df492f42e8c696c5', 'VIS-09d: круг 3 — VIS-104 покрывает круг 2 (tests/test_VIS13.py) и игнорирует учётные коммиты; детекторы'), ('5e718097718bcf2edbd1a86287a4f24b746b0905', 'VIS-09d: отчёт ревьюера (вердикт)'), ('6ec86c1ecd5355b7d9f29c441ee01df1824b22cd', 'VIS-09d: тесты инвариантов VIS-100…VIS-104 и отчёт тестера'), ('5c905a80e74ef11ba28042d8c6a9fff2f7230016', 'VIS-09d: круг 2 — VIS-13: разрешены title-функции VIS-09c для VIS-09d (_expected_title/_vis78_problems)'), ('b615f1df6461487c1a8a9c48fbd80c6933837f20', 'VIS-09d: (а)…')]
  paths ['env/README.md', 'env/build.py', 'env/js/deck.js', 'reports/coder-VIS-09d.md', 'reports/reviewer-VIS-09d.md', 'reports/tester-VIS-09d.md', 'tests/README.md', 'tests/test_ENV01.py', 'tests/test_VIS09b.py', 'tests/test_VIS09c.py', 'tests/test_VIS09d.py', 'tests/test_VIS13.py']
  outside_allowed(VIS13) []
  in_forbidden(VIS13) []
  ACCOUNTING in task ['tests/test_ENV01.py']
  24470b6 in commits? False
  96aad72 in commits? False
  ```
- `_task_commits` (`:674–696`): коммит задачи = тема `^VIS-09d:` в окне `START..HEAD`, кроме коммитов,
  `set(paths) ⊆ ACCOUNTING_PATHS` (бэклог/PROGRESS/`specs/VIS-08b.md`/`specs/VIS-14.md`/`specs/VIS-09d.md`/
  `tests/test_ENV01.py`). Фактические коммиты задачи — ровно 7: `b615f1d`, `5c905a8`, `6ec86c1`, `5e71809`,
  `713c5dc`, `5882e34`, `65a931a`; учётные `24470b6` (все 6 его путей `= ACCOUNTING_PATHS`, проверено
  `git diff-tree`) и `96aad72` (только `specs/VIS-09d.md`) пропущены. `tests/test_ENV01.py` в диффе задачи —
  из `b615f1d` (3 разрешённые строки белого списка VIS-09d), не из учётного коммита; четырёх учётных путей
  `24470b6` (`IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`, `specs/VIS-08b.md`, `specs/VIS-14.md`) в `task` нет.
- `_closing_commit` (`:651–664`): последний коммит темы `VIS-09d:`, меняющий `tests/test_VIS09d.py` →
  `5882e34`; `_commit_subject(closing).startswith('VIS-09d:')` — True. Граничный тест
  (`:737–764`) проверяет каждый коммит задачи отдельно и объединение путей, требует наличие в диффе
  `tests/test_VIS09d.py`, `env/js/deck.js`, `env/build.py`, **`tests/test_VIS13.py`** и отсутствие учётных
  путей — не вакуумен (в диффе есть `tests/test_VIS13.py`; учётных путей нет).
- `test_inv_vis104_boundary_task_diff_within_allowed` — PASS в Docker (в составе 114 passed).
- Мутанты (синтетика, `:870–890`): коммит задачи с `figures/runner.py` → `in_forbidden`/`outside_allowed` =
  `['figures/runner.py']` (красный); «учётный» коммит с `IMPROVEMENT-BACKLOG.md` + `figures/runner.py` не
  пропускается `_task_commits` → красный; `tests/test_VIS13.py` без строки в `ALLOWED_RX` →
  `outside_allowed == ['tests/test_VIS13.py']` (детектор `:798–807`).

### 2. Дефект дублей в `713c5dc` (нашёл тестер) — закрыт, не ослабление

- `713c5dc` вставил новый `_synthetic_repo`/`test_inv_vis104_detector_synthetic_history` перед старым, не
  удалив старый: вторая (старая) функция перекрывала новую, новые кейсы (окно по теме, закрывающий,
  учётные коммиты, мутанты) фактически не исполнялись. Это подтверждается диффом `5882e34`: тестер удалил
  дубли (`-48` строк: старые `_synthetic_repo` и `test_inv_vis104_detector_synthetic_history`) и оставил один
  новый блок.
- На HEAD дублей нет: подсчёт `^def ` по файлу — `dups: {}`; `pytest --collect-only` —
  `12 tests collected`, в т.ч. по одному `test_inv_vis104_detector_synthetic_history` (10 структурных + 2
  браузерных, как в круге 2). Тест исполняется: нативно `-k vis104` — `3 passed, 9 deselected in 6.77s`
  (rc 0).
- Правка двух ожиданий тестером (`5882e34`): не ослабление. Старое `assert in_forbidden(_paths(spec, 'HEAD',
  cwd=repo)) == ['figures/runner.py']` ложно, потому что полный дифф теперь видит и учётные пути
  коммита-«учёта»; проверка заменена на `'figures/runner.py' in full` +
  `set(in_forbidden(full)) - ACCOUNTING_PATHS == {'figures/runner.py'}`. В мутанте «учёт + figures» точное
  равенство `['figures/runner.py']` ложно из-за `IMPROVEMENT-BACKLOG.md`, заменено на проверку: мутант
  входит в `_task_commits` (не игнорируется) и `figures/runner.py` ∈ `in_forbidden`/`outside_allowed`.
  Суть (красный мутант задачи; учёт+запрещённый путь не игнорируется; правка после закрывающего не в
  диффе задачи) сохранена. Окно, фильтрация коммитов, граничный тест и детектор списков тестером не
  менялись (дифф `5882e34` — только 2 hunks в синтетическом тесте).
- Замечание форман (неблокирующее): кодер в `713c5dc` отчитался о зелёном прогоне, но новые кейсы не
  исполнялись из-за дублей — впредь кодерам проверять отсутствие дублей определений (или прогонять тест с
  `-k` до коммита).

### 3. VIS-100…VIS-103 и пол 2N — не изменились / задокументированы

- AST-сверка (`6ec86c1` → `713c5dc` → `5882e34` → HEAD): `_vis100_problems`, `_vis101_problems`,
  `_vis102_problems`, `_ladder_probe_js`, `_katex_ladder_js` и все `test_inv_vis100…103_*` (структурные,
  детекторные, браузерные) — **SAME**; изменённые функции — только VIS-104-блок (`_commit_*`,
  `_closing_commit`, `_task_commits`, `_task_paths`, `banned_effective`, `_implementation_commit` — docstring,
  `test_inv_vis104_boundary_task_diff_within_allowed`, `test_inv_vis104_detector_lists`,
  `test_inv_vis104_detector_synthetic_history`).
- Пол `2N` на KaTeX задокументирован в `specs/VIS-09d.md` (уточнение формана, `96aad72`: основание
  VIS-28-browser, `.mtight = 0.5em` от `.katex`, только при `.katex`, не-KaTeX → 24, остатки 02 — 9, 16 — 1,
  `⊆ PRE_OVERFLOW`). `tests/test_VIS09b.py` (VIS-28/29) этими коммитами не менялся; VIS-13 allowlist
  (`_expected_title`/`_vis78_problems`, `_closing_commit` по теме `VIS-13:`) не ослаблен.

### 4. Границы

- Пути всех 7 коммитов задачи ⊆ `ALLOWED_RX` (12 путей, см. выше): `env/README.md`, `env/build.py`,
  `env/js/deck.js`, `reports/{coder,tester,reviewer}-VIS-09d.md`, `tests/README.md`, `tests/test_ENV01.py`,
  `tests/test_VIS09b.py`, `tests/test_VIS09c.py`, `tests/test_VIS09d.py`, `tests/test_VIS13.py`; плюс
  `specs/VIS-09d.md` (`96aad72`). Ноутбуки, `figures/**`, `course_viz/**`, `env/css/app.css` (в диффе не
  менялся), `design/**`, ADR, бэклог/PROGRESS — не в диффе задачи (бэклог/PROGRESS — только `24470b6`,
  учётный, пропущен). `a638632` и `8cb290a` — тема `VIS-14:`, в выборку VIS-104 не входят.

### 5. Регресс (дословно)

#### Docker: 6 файлов, `-m "not slow"`

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS09d.py tests/test_VIS13.py tests/test_VIS09b.py tests/test_VIS09c.py tests/test_ENV01.py tests/test_VIS14.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог (`%TEMP%\vis09d-review-r2-docker.log`):
```
..........ss............................................ssssss.......... [ 59%]
..................................................                       [100%]
=========================== short test summary info ============================
SKIPPED [2] tests/test_VIS09d.py:898: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [6] tests/test_VIS09b.py:1615: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
114 passed, 8 skipped in 217.64s (0:03:37)
RC=0
```
(`tests/test_VIS14.py` — задача VIS-14, в прогоне по постановке; passed.)

#### Нативно: сборка сайта, токены, VIS-104

```
$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe site\build_site.py
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 513
rc=0

.venv-tests\Scripts\python.exe design\build_tokens.py --check
design/tokens.json: OK
rc=0

.venv-tests\Scripts\python.exe -m pytest tests/test_VIS09d.py -k vis104 -q -p no:cacheprovider -rfE
...                                                                      [100%]
3 passed, 9 deselected in 6.77s
rc=0
```

### 6. Расхождения — оценка

- **Окно шире исходной постановки.** VIS-104 берёт все коммиты темы `VIS-09d:` до HEAD (включая коммиты
  отчётов тестера/ревьюера), а не только реализацию/круг 2/закрывающий. Это соответствует уточнению
  формана (`96aad72`, `specs/VIS-09d.md`) и не ослабляет проверку: пути отчётов разрешены, а любой
  запрещённый путь в любом коммите темы (включая будущие) попадёт в выборку. `_closing_commit`
  используется для проверки темы/членства, а не для отсечения окна — строже, не слабее. ОК.
- **`tests/test_VIS14.py` — другая задача.** Включён в регресс по постановке; passed. В VIS-104 не входит
  (тема `VIS-14:`). ОК.
- **Учётные коммиты.** `24470b6` и `96aad72` пропущены по правилу `set(paths) ⊆ ACCOUNTING_PATHS`;
  `24470b6` действительно меняет ровно эти 6 путей. ОК.
- **Правка теста тестером** (удаление дублей и уточнение двух ожиданий собственной синтетики) — в рамках
  роли тестера, инварианты не ослаблены (см. п. 2). ОК.

### Итог круга 2

**PASS.** Б-1 закрыт: `ALLOWED_RX`/`FORBIDDEN_RX` и детектор списков приведены к Т.7 (`tests/test_VIS13.py`
разрешён), VIS-104 считает окно по коммитам темы `VIS-09d:` без учётных коммитов формана, закрывающий —
последний коммит темы с `tests/test_VIS09d.py` (`5882e34`), граничный тест не вакуумен и зелёный; дубли
`713c5dc` удалены тестером, синтетический детектор исполняется (3 passed `-k vis104`), мутанты красные;
VIS-100…VIS-103 — AST-SAME; границы соблюдены; регресс Docker 114 passed / 8 skipped (rc 0), сборка
(24 занятия, 513 слайдов) и токены rc 0. Неблокирующее: процессный промах кодера с дублями (закрыт тестером);
`_task_commits` по построению игнорирует коммит темы, меняющий только учётные пути, — запрещённый путь
скрыть нельзя, т.к. он не входит в `ACCOUNTING_PATHS`.
