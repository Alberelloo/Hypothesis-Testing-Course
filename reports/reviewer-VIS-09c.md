# Ревью VIS-09c

**Задача:** VIS-09c (разметка `metadata.slideshow` пилотных лекций 02 и 16, перевыгонка фигур, слой
`PINNED_EDITS_VIS09C` для л02; круг 2 — чтение всегда auto (513) и hero-кегль SVG ≥ N) · **Спека:** `specs/VIS-09c.md`
(Т.1–Т.8; круг 2, строки 363–510; инварианты VIS-31…VIS-34, VIS-77…VIS-83), `specs/VIS-09.md` (решения заказчика
2026-12-18), `specs/VIS-09b.md` (VIS-27…30, VIS-35…37, VIS-70…72) · **Ветка:** `autonomous-merged` · **HEAD ревью:**
`5f99a75` (рабочее дерево: `M specs/VIS-09c.md` — архитектор круг 2, незакоммичен; `?? research/` — посторонний
untracked, не трогал) · **База границ (START):** `a6274d6` (коммит спеки VIS-09c) · **Закрывающий (заморожен):**
`cd77f9e` (круг 2 кодера) · **Коммиты задачи:** `a6274d6` (спека), `bff3a06` (круг 1), `cd77f9e` (круг 2) ·
**Коммит тестера:** `5f99a75` · **Роль:** ревьюер (`reviewer-vis09c`) · **Дата:** 2026-12-19 ·
**Навыки:** `course-pipeline`, `stats-review`, `lecture-authoring`, `visual-design`.

Прогоны: Docker `course-tests:latest` (Python 3.12) — регресс команды задания; нативно `.venv-tests` (`PYTHONUTF8=1`)
— `design/build_tokens.py --check` и `site/build_site.py` (после Docker, не одновременно). Браузерные тесты в Docker —
skip (нет Chrome в образе); для 09c нового браузерного кода нет (deck.js не менялся с 09b), ручная браузерная приёмка
вида «Слайды» 02/16 — за форманом/заказчиком на пилоте. Из файлов репозитория правил только этот отчёт; фигуры не
перевыгонялись; `--basetemp` не задавался. Утечек `python -m http.server 8010` не обнаружено (`Get-CimInstance
Win32_Process`); процесс на 8765 не трогался.

## Вердикт

**PASS.** Реализация соответствует спеке круга 1 и круга 2, без пунктов сверх спеки; каждый инвариант подтверждён
тестом с детектором; регресс зелёный. Docker-прогон команды задания — **365 passed / 23 skipped / 30 deselected**
(exit 0); нативно `site/build_site.py` rc 0 (`env: lessons 24, slides 513`) и `design/build_tokens.py --check` rc 0
(`design/tokens.json: OK`). Главный риск круга 1 (число слайдов чтения 513 → 497 из-за отключения авто-разбивки в
`mode='marked'`) снят правкой 1 круга 2 (чтение всегда auto через `_strip_slideshow`), а расхождение VIS-30
(hero-слайды л02 с кеглем SVG < N) — правкой 2 (условие hero дополнено `font_ok`, «кегль неизвестен — не отвергаем»);
оба подтверждены фактами: чтение 513 (л02 30, л16 19), колода 20/13 (`marked`/`draft:false`), `sum(deck_slides)=497`,
единственный hero в корпусе — `l08[18]`, л02 c15/c18/c101 → `text`.

## Критерии приёмки (1–9)

| № | Статус | Чем подтверждено |
|---|---|---|
| 1. Дифф ⊆ разрешённых путей (VIS-81) | **выполнен** | `git diff --name-only a6274d6 cd77f9e` — ровно 11 путей: ноутбуки 02/16, `env/build.py` (круг 2), `figures/l02|l16/manifest.json`, `reports/coder-VIS-09c.md`, `tests/README.md`, `tests/test_AI_core_untouched.py`, `tests/test_ENV01.py`, `tests/test_VIS09b.py`, `tests/test_VIS09c.py` — все ⊆ разрешённых (круг 1 + круг 2). Запрещённых путей (`env/js/**`, `design/**`, `site/**`, `course_viz/**`, `figures/build.py`, чужие ноутбуки/тесты, ADR, бэклог/PROGRESS) — 0. `tests/test_VIS09b.py`/`test_ENV01.py`/`test_AI_core_untouched.py` в `cd77f9e` не менялись (`git diff --name-only bff3a06 cd77f9e` — только `env/build.py`, `reports/coder-VIS-09c.md`, `tests/README.md`, `tests/test_VIS09c.py`). |
| 2. Только `metadata.slideshow`, байт-равно остальное (VIS-31/32) | **выполнен** | Сверено сам: л02 117 ячеек/39 помеченных (20 `slide`+19 `fragment`), л16 71/29 (13 `slide`+16 `fragment`); сравнение с базой `a6274d6` по `source`/`outputs`/`cell_type`/`id`/`execution_count`/прочим ключам `metadata` (кроме `slideshow`) — **0 расхождений**; `slideshow` добавлен ровно 39/29 ячейкам; `notes`/`skip`/`subslide` — 0; новых/удалённых ячеек нет, порядок тот же. |
| 3. `marked`/`draft:false` 02/16, 22 `auto`/`draft:true`; `deck_slides == len(deck.slides)` (VIS-77/78) | **выполнен** | Независимый зонд `_analyze`/`_strip_slideshow`: л02/16 `mode='marked'`, чтение 30/19; по всему корпусу `sum(reading slides)=513`, `marked_lessons=2`, `sum(deck_slides)=497`. Сборка: 02/16 `split='marked'`, `draft is False`, колода 20/13; остальные 22 `auto`/`draft:true`; `deck_slides == len(deck.slides)` у всех 24 (тест VIS-77). |
| 4. marked-слайд только из помеченных, порядок, `layout`, лесной график — единственная фигура (VIS-78) | **выполнен** | Тест `test_inv_vis78_*`: каждый `deck.slides[*].cells` ⊆ помеченных (`slide/subslide/fragment`), индексы возрастают, колода покрывает все 39/29 помеченных, число слайдов = числу `slide`-меток (20/13), `layout`/`figures`/`text_chars`/`title` согласованы с пересчётом `_deck_layout` (пересчёт берёт кегль из `cell['figure_min_fonts']` — согласован со сборкой); `b10d-estimate` — единственная фигура слайда 11 (layout `text`, `text_chars=1637>280`, рядом `b10d-estimate-res-md`). |
| 5. Манифесты свежие, `tool_sha256` единый, SVG байт-идентичны (VIS-34/79) | **выполнен** | `notebook_sha256` l02 `18a1051e…622b` / l16 `fccd9d92…a04f` = sha256 размеченных ноутбуков (сверено сам); `tool_sha256` 24 манифестов `25a05e1e…1cfa`; эталоны c101 light `e575a4ca…9304`/dark `a822d462…3aff`, gen026 light `89cb5877…4232`/dark `9f1a26c9…fab2` совпадают; по фигурам в диффе — только `figures/l02|l16/manifest.json` (SVG/PNG не менялись); `reports/viz-figures.json` totals `207/35/23/1252`, l02 19/2, l16 11/2 — неизменны. |
| 6. AI-04 критерий 1 зелёный через слой `PINNED_EDITS_VIS09C` (не ослабление), ядро/л16 не задеты (VIS-80/33) | **выполнен** | `PINNED_EDITS_VIS09C` — 39 записей, одна задача `VIS-09c`, ровно занятие `02` (в `CORE_KEYS`, не в `ADR_CORE`), роли 20 `slide`+19 `fragment`; правило `_metadata_errors(slideshow=<роль>)` — metadata = база либо база+аддитивный `slideshow`; защита `_pinned_vis09c_layer_errors` (мёртвая запись/лишняя разметка/роль вне списка — красное); `source`/`id`/`cell_type`/`execution_count` и markdown-`outputs` — равны базе. л16 вне `CORE_KEYS`/`CALC_KEYS`/`ADR_CORE` — слой не нужен; ядро 03/07/12/15/П1/П2 байт-равно базе (VIS-33). `test_AI_core_untouched.py` зелёный в Docker. Оговорка по code-`outputs` — см. замечание 1. |
| 7. `test_VIS09b.py` зелёный с ре-бейзлайном одной функции; VIS-70/71/72 без правок (VIS-81) | **выполнен** | Ре-бейзлайн ровно `test_vis29_layouts_are_computed_on_build` (круг 1): `PILOTS={'02','16'}` → `marked`/`draft is False`, остальные 22 `auto`/`draft is True`; сумма `deck_slides` = `sum(len(deck.slides))`; `deck_slides == len(deck.slides)` без равенства чтению. `draft == (split=='auto')` и `deck_slides == len(deck.slides)` не ослаблены. В круге 2 `test_VIS09b.py` **не менялся** (VIS-30/VIS-71 зелёные за счёт правок `env/build.py`, а не правок теста). |
| 8. Быстрый набор зелёный, сборка rc 0, `--check` rc 0 | **выполнен** | Docker (команда задания): **365 passed / 23 skipped / 30 deselected**, exit 0 (skip — только headless/`--verify`-docker). Нативно: `site/build_site.py` rc 0 (`env: lessons 24, slides 513`); `design/build_tokens.py --check` rc 0. |
| 9. Коммиты `VIS-09c: …`; PROGRESS/бэклог — форман | **выполнен** | `a6274d6`/`bff3a06`/`cd77f9e`/`5f99a75` с темой `VIS-09c:`; `docs/PROGRESS.md`/`IMPROVEMENT-BACKLOG.md` в диффе задачи — 0 (форман). `specs/VIS-09c.md` (архитектор, круг 2) в коммитах кодера/тестера не входил — закоммитит форман. |

## Инварианты (качество тестов; читал `tests/test_VIS09c.py`, 1461 строка, и слой в `test_AI_core_untouched.py`)

| Инвариант | Подтверждён тестером | Качество теста |
|---|---|---|
| VIS-31 — без второго текста | да | `_vis31_problems`/`_vis31_number_problems`: индекс колоды ⊆ `data.cells`, `source` == ноутбуку, `title` — ATX либо `Слайд N+1` (`c111` → «Слайд 20», допустимо Т.2), в `env/` нет файлов текста слайдов (кроме `js/deck.js`); числа 115520/0.01237/57.4/0.018 подтверждены `outputs`. Детекторы: подмена `source`/`title`, очистка `outputs`, файл `slides-l02.json` — красные. |
| VIS-32 — разметка не меняет чтение | да | Сравнение `build_lesson_data(nb)` vs `(nb без меток)`: `slides` (без служебного `subtitle`) и `cells` по `i/type/source/outputs/solution/role`; `skip==0`; `read.js`/`render.js`/`index.js` в диффе — 0. Детекторы: изменённый `source`, метки `skip`/`notes` — красные. |
| VIS-33 — ядро не задето | да | `ADR_CORE` байт-равно `a6274d6`; `metadata.slideshow`/`notes` в ядре нет; `core_files_errors(base, ROOT)==[]` (критерий 1 по всем `CORE_KEYS`); других ноутбуков, кроме 02/16, в диффе нет. |
| VIS-34 — не STALE | да | Нативный эквивалент `--verify`: `notebook_sha256`/`requirements_sha256`/`tool_sha256`/`cache_key`/`_manifest_ok`; `built_site.proc.returncode==0`. Детекторы: подмена `notebook_sha256`/`cache_key`/`tool_sha256` — красные. |
| VIS-77 — marked/draft, 513/497 | да | `_vis77_problems`: 02/16 marked/draft:false, 22 auto/draft:true, чтение 30/19, колода 20/13, `sum(slides)==513`, `sum(deck_slides)==497`, `schema_version==2`, строка сборки `env: lessons 24, slides 513`. Детекторы: пилот auto, чужой marked, schema 3, порча `deck_slides`/`slides` — красные. |
| VIS-78 — колода только из помеченных | да | Пересчёт `_deck_layout`/`figures`/`text_chars`/`title`; `figures=None, interact=None`, кегль из `cell['figure_min_fonts']` (согласован со сборкой после правки hero). Детекторы: непомеченная ячейка, обратный порядок, неверный `layout`, `notes`/`skip` — красные. |
| VIS-79 — фигуры перевыгнаны, байты неизменны | да | Все файлы фигур = манифестам по sha256; `tool_sha256` 24 единый; эталоны c101/gen026; `viz-figures.json` totals неизменны; дифф по фигурам — только 2 `manifest.json`. Детекторы: подменённый `light_sha256`/`tool_sha256` — красные. |
| VIS-80 — AI-04 слой л02 | да | `VIS09C_TASK/VIS09C_KEYS`, 39 записей, правило «только аддитивный `slideshow`», защита слоя, детекторы (source/postоронний metadata/неаддитивный slideshow/notes/skip/лишняя метка/мёртвая запись/не та роль). Тестер закрыл дыру: `outputs` markdown-записанной ячейки теперь красный (мутация `md_outputs` → «outputs изменён»). Оговорка по code-`outputs` — замечание 1. |
| VIS-81 — границы | да | START `a6274d6`, конец заморожен `cd77f9e`; дифф `a6274d6..cd77f9e` (11 путей) ⊆ разрешённых; `env/build.py` разрешён (круг 2), прочие `env/**`/`design/**`/`site/**`/`course_viz/**`/ADR запрещены. Детекторы списков + синтетическая история. Круг 2 виден (исправление тестера к кругу 1). |
| VIS-82 (круг 2) — hero-кегль | да | `hero ⟺ 1 фигура & text_chars≤280 & aspect>1.2 & (кегль неизвестен или ≥N)`. Корпус: hero ровно `l08[18]` (12.8549×1728/900=24.68≥24), л02 c15/c18/c101 → `text` (12.0/11.648/11.0 → 23.04/22.36/21.12<24, `figures=1`); `min_font`/`aspect` не в `c['figures']`, кегль в `figure_min_fonts`. Детекторы: синтетика `<12.5→text`, `≥12.5→hero`, SVG без font-size→hero, PNG→hero, квадрат→text; мутанты «c15→hero»/«l08 hero→text» — красные. |
| VIS-83 (круг 2) — чтение marked = auto | да | `build_lesson_data(nb) == build_lesson_data(nb без меток)` по `slides`/`cells(i/type/source/outputs/solution/role/slide)`; снятие меток→`deck auto`, `slide`-метка→`marked` при тех же слайдах; на всём корпусе (24) сумма 513, `deck.split` — marked только при `slide`-метке. Детекторы: legacy-разбивка по меткам отличается; подмена source — красная. |

## Соответствие спеке и границы

**Сверх спеки — нет.** Файлы задачи — ровно 11 путей (см. критерий 1), все в разрешённых. `env/build.py` изменён
только правками 1–2 круга 2 (спека, строки 381–450): `_strip_slideshow` + вызов «чтение всегда auto» в
`build_lesson_data` (правка 1) и `SLIDE_FIG_VB`/`_slide_limits`(+`font_min`/`canvas_w`/`canvas_pad`)/`_svg_min_font`/
`_cell_figure_min_font`/`_deck_layout`(`font_ok`)/`_load_figures`(`min_font`)/`_build_lesson`(`figure_min_fonts`)
(правка 2). `_analyze`/`split_slides` **не изменены** (ENV-3 зелёный — подтверждено зондом: `split_slides` на
синтетике marked сохраняет поведение `{split:'marked', slides:[{kind:'slide', cells:[0,1], fragments:1}]}`).

**Разметка 02/16** — только `metadata.slideshow` (JSON-модель): сверено байт-равенство `source`/`outputs`/
`cell_type`/`id`/`execution_count`/прочих `metadata` относительно `a6274d6` (0 расхождений). Id-less ячейки л02 в
слое записаны по позиции базы (`#0/#15/#18/#100/#102/#110` = `c0/c15/c18/c101/c103/c111`), роли по Т.2 дословно;
`c111` («### Итоги», пустая первая строка) даёт заголовок «Слайд 20» — допустимо Т.2.

**Правки `env/build.py` (круг 2).** `_strip_slideshow` — `copy.deepcopy`, снимает метки колоды `slide`/`subslide`/
`fragment`, **сохраняет `notes`/`skip`** (часть модели чтения, ENV-4) — расхождение с буквой спеки («удалить ключ
целиком»), но правильное обобщение: буквальное удаление валило `test_ENV01.py::test_ENV4_synthetic_notes_via_build`;
на 02/16 `notes`/`skip` нет, чтение совпадает с «ноутбуком без `metadata.slideshow`» полностью (ENV-4 зелёный).
Оценка — приемлемо, спеку поправить одной строкой (см. замечание 2). `_deck_layout`: `font_ok = (min_font is None) or
(min_font * slot_w / 900 >= font_min)` — «кегль неизвестен → не отвергаем» зеркалит `_hero_svg_font_problems` (VIS-30)
и сохраняет синтетику/PNG-фигуры; `slot_w = canvas_w − 2×canvas_pad = 1920−192 = 1728`, `N=24`, порог 12.5 px. `min_font`
изымается в `c['figure_min_fonts']` **до** `c['figures']` (ENV-31: ключи пары ⊆ `{light,dark,format}` — зелёный);
`figure_min_fonts` — аддитивный ключ ячейки (по образцу `figure_aspects`, ENV-45 зелёный). Кеш/`cache_key` не сломан
(`notebook_sha256`/`cache_key` свежие, сборка rc 0).

**Круг 2 тестов.** `tests/test_VIS09b.py`/`test_ENV01.py` **не менялись** в `cd77f9e`; VIS-30/VIS-71 зелёные за счёт
правок `env/build.py` (не ослаблением теста). `tests/test_VIS09c.py` — VIS-32/77 уточнены (513/497, чтение 30/19),
добавлены VIS-82/83 с детекторами.

## Замечания

### Блокирующие

**Нет.**

### Необязательные (не мешают PASS, к фиксу не относятся)

1. **VIS-80: `outputs` code-ячеек остаются свободными (ENV-09/ENV-43) — расхождение с буквой Т.5.** Спека Т.5/VIS-80
   требует «`source`/`outputs`/… равны базе, иное — красное». Реализовано: `source`/`id`/`cell_type`/`execution_count`
   и **markdown-`outputs`** — равны базе (тестер закрыл дыру: markdown-`outputs` теперь красный), а `outputs`
   **code**-ячеек — свободны. Это не ослабление слоя 09c: свободные code-`outputs` — действующее правило
   ENV-09/ENV-43 (перевыполнение), и `test_neg_env43_pinned_detectors` прямо требует этой свободы для пересекающихся
   code-ячеек л02 (58/74/81/100). Запирание code-`outputs` в слое 09c сломало бы этот действующий страж. **Оценка: не
   блокирует PASS** (source — главное для VIS-31/32 — байт-равен; code-`outputs` — отдельная ось перевыполнения).
   **Требуется уточнение спеки** (не отдельная задача): в Т.5/VIS-80 добавить оговорку «`outputs` markdown-ячейки
   равны базе; `outputs` code-ячейки — по общему правилу ENV-09/ENV-43 (перевыполнение)». Спеку правит форман при
   коммите `specs/VIS-09c.md` (она сейчас незакоммичена — удобно).
2. **`_strip_slideshow` сохраняет `notes`/`skip`** (спека предписывала удалять ключ целиком). Правильное обобщение
   (буквальное удаление валит ENV-4); на 02/16 эквивалентно «ноутбуку без меток». Рекомендуется поправить формулировку
   правки 1 в спеке: «снимает метки `slide`/`subslide`/`fragment`, сохраняет `notes`/`skip` как часть чтения».
3. **`tests/test_ENV01.py`: добавлено 3 строки `ALLOWED_RX`, а не 4.** `^specs/VIS-09c\.md$` уже была в HEAD (коммит
   спеки `a6274d6`); добавлены `test_VIS09c.py`, `reports/(coder|tester|reviewer)-VIS-09c.md`,
   `reports/cycles/VIS-09c-.*\.json`. Расхождение со спеки Т.7 («ровно 4») — off-by-one из-за коммита спеки, не дефект.
4. **Тестер правил `tests/test_AI_core_untouched.py`** (закрытие дыры VIS-80: markdown-`outputs` теперь красный). Это
   усиление теста (не ослабление), в мандате тестера; в дифф границы `a6274d6..cd77f9e` (заморожен на `cd77f9e`) не
   входит, VIS-81 его не покрывает — осознанно (иначе коммит тестера/ревьюера лез бы в границы). Docker-прогон
   `test_AI_core_untouched.py` зелёный. Ограничение VIS-81 принять как данность пилота, отдельной задачей не требуется.
5. **Forest plot 16 — `layout: text`, не `hero`** (`text_chars=1637 > 280`). Спека Т.2 называет его «фигурой-героем»
   смыслово, а правила 09b Т.4 дают `text` (рядом markdown-вывод). Спека 09c («Риски») допускает: «hero-ли layout —
   вычисляет сборка; текст-лимит 280 — цель, не жёсткое требование пилота». Слайд 11 — единственная фигура (`figures=1`,
   `b10d-estimate`), что VIS-78 и подтверждает. Не дефект; «герой-по-кеглю» появится после отдельной перевыгонки фигур
   с крупным кеглем (VIS-08/отдельно).
6. **Headless/browser-тесты в Docker — skip** (нет Chrome в образе). Для 09c это приемлемо: нового браузерного кода нет
   (`deck.js`/`read.js`/`render.js`/`index.js` не менялись с 09b), все критерии 09c — структурно/данными; ручная приёмка
   вида «Слайды» 02/16 — за форманом на живом пилоте (критерий выхода пилота — отдельный шаг).
7. **`subtitle` в сравнении чтения.** Тесты VIS-32/83 сравнивают модель чтения без служебного `subtitle` (его добавляет
   `_build_lesson::_add_subtitles` после `build_lesson_data`) — корректно, на уровне `build_lesson_data`; не дефект.
8. **`sum(deck_slides)=497`** — корректное значение (22 auto 464 + 20 + 13), спекой круга 2 зафиксировано; 513 — сумма
   `slides` чтения. Формулировка заказчика «513» для deck — ошибка чтения, разрешена спекой («Риски», строка 509).

## Прогоны (логи и факты)

- **Docker регресс** (`course-tests:latest`, команда задания — `test_VIS09c.py test_VIS09b.py test_VIS09a.py
  test_AI_core_untouched.py test_VIZ_figures.py test_VIS07.py test_VIS06.py test_ENV01.py test_ENV09.py test_ENV21.py
  test_ENV31.py test_ENV45.py test_ENV58.py test_ENV67.py test_ENV29c.py test_V1.py -q -m "not slow"`):
  **365 passed, 23 skipped, 30 deselected** (exit 0, 27:08). Skip — только «нет headless-браузера» (6×`test_VIS09b.py`,
  8×`test_ENV26.py` через `test_ENV31`/`45`) и `build.py --verify` без docker (3+3+3×`test_VIS07/06`).
- **Нативно** (`.venv-tests`, `PYTHONUTF8=1`, после Docker): `site/build_site.py` → `lessons: 24` / `env: lessons 24,
  slides 513`, rc=0; `design/build_tokens.py --check` → `design/tokens.json: OK`, rc=0.
- **Независимые зонды (stdlib, read-only):**
  - разметка: л02 117/39 (20+19), л16 71/29 (13+16), байт-равно `a6274d6` кроме `slideshow` (0 расхождений);
  - `notebook_sha256` l02 `18a1051e…622b` / l16 `fccd9d92…a04f` = sha256 размеченных файлов;
  - `_analyze`/`_strip_slideshow`: л02 чтение 30, л16 19; корпус 24 → `sum(slides)=513`, `marked_lessons=2`,
    `sum(deck_slides)=497`; `split_slides` на синтетике marked — прежнее поведение (ENV-3);
  - `viz-figures.json` totals `207/35/23/1252`, l02 19/2, l16 11/2 — неизменны.

## Что не проверено

- Полный корпус `tests/ -m "not slow"` не перепрогонялся (ограничение времени и объёма); опираюсь на целевой
  Docker-регресс команды задания (365 passed) + нативные проверки + независимые зонды. Прогон тестера (a) дал полный
  блок брифа: 418 passed / 24 skipped. `tests/test_B13h.py` не запускался по указанию задания (untracked `research/`).
- Браузерная приёмка вида «Слайды» для 02/16 на реальном Chrome не выполнялась (в Docker нет Chrome; для 09c нового
  браузерного кода нет) — ручной шаг остаётся за форманом на пилоте, как и в VIS-09b.
- Перевыгонка фигур не запускалась (по спеке запрещена); свежесть подтверждена неизменностью SVG/PNG и равенством
  `notebook_sha256` манифестов sha256 ноутбуков.

---

## Итог

**PASS.** Разметка 02/16 — только аддитивный `metadata.slideshow` (39/29 ячеек), байт-равно остальное; чтение не
изменилось (513 = л02 30 + л16 19), колода 20/13 (`marked`/`draft:false`), `sum(deck_slides)=497`; перевыгонка свежая,
SVG байт-идентичны; слой `PINNED_EDITS_VIS09C` (л02) — корректное расширение, не ослабление; hero-кегль: единственный
hero `l08[18]`, л02 c15/c18/c101 → `text`; VIS-82/83 с детекторами. Регресс зелёный, сборка rc 0. Остаются
документальные уточнения спеки (оговорка ENV-09/ENV-43 по code-`outputs`, формулировка `_strip_slideshow`) — за форманом
при коммите `specs/VIS-09c.md`; на вердикт не влияют.

---

## Круг 3 (2026-12-19) — вердикт

**Задача:** VIS-09c, круг 3 (поручение формана после визуальной приёмки пилота: слайд 16-11 переполнен — разбить метками,
проверить слайды 02/16, перевыгонка l16). **Спека:** `specs/VIS-09c.md` — раздел «Круг 3» в рабочем дереве присутствует
как незакоммиченное изменение (+23 строки, архитектор/форман; в коммиты кодера/тестера не входил). **Ветка:**
`autonomous-merged`. **HEAD ревью:** `e6f81ff` (тестер). **Коммиты круга 3:** `4c822f4` (кодер), `e6f81ff` (тестер).
**База круга 3:** `27bfc4a`. **Закрывающий VIS-81 (заморожен):** `cd77f9e`. **Роль:** ревьюер (`reviewer-vis09c-r3`).
**Навыки:** `course-pipeline`, `stats-review`, `lecture-authoring`, `visual-design`.

Прогоны: Docker `course-tests:latest` — регресс команды задания (нативно не одновременно); нативно `.venv-tests`
(`PYTHONUTF8=1`) — `site/build_site.py` и `design/build_tokens.py --check`. Утечек `python -m http.server 8010` нет
(`Get-CimInstance Win32_Process`); 8765 не трогался. Правил только этот отчёт; фигуры не перевыгонялись; ноутбуки/тесты/код
не менялись.

### Вердикт

**PASS.** Круг 3 решил поставленную задачу: слайд 16-11 разбит на три самостоятельных слайда, переполнение 16 сокращено
с 8 из 13 до 2 из 16; колода 16 — 16 слайдов / 21 пометка; `sum(deck_slides)` = 500 при неизменном чтении 513; дифф
ноутбука 16 — только `metadata.slideshow`, всё остальное байт-равно; перевыгонка l16 тронула только `manifest.json`
(SVG/PNG байт-идентичны); тесты VIS-77/78/81 обновлены по фактам и усилены round3-детектором VIS-81, не ослаблены;
регресс зелёный. Остаточное переполнение (16 — 2/16, 02 — 10/20) — честно документировано, корневая причина вне границ
09c (CSS/перевыгонка фигур/разбивка source), вынесено в `VIS-09d`.

### Критерии (что проверено, чем подтверждено)

| № | Критерий | Статус | Подтверждение (мой прогон/сверка) |
|---|---|---|---|
| 1 | Дифф ноутбука 16 — только `metadata.slideshow` (27bfc4a..4c822f4) | **выполнен** | Сверено `git show` обеих версий: 71 ячейка ↔ 71; расхождений key-level вне `metadata.slideshow` — **0** (`source`/`outputs`/`cell_type`/`id`/`execution_count`/прочие ключи `metadata` байт-равны); ключи ноутбука равны; `notes`/`skip`/`subslide` = 0; новых/удалённых ячеек нет. 14 клеток с изменённым `slideshow`: снято 9 (4, 5, 14, 24, 25, 39, 50, 67, 69), добавлена `fragment` 45 `gen037`, повышены `fragment→slide` 57/61/62/68. Итог 21 пометка (16 `slide` + 5 `fragment`) — дословно таблице отчёта кодера. |
| 2 | Сборка: 16 слайдов/21 пометка/чтение 19; 02 — 20/39/чтение 30; `sum(deck_slides)` 500; `sum(slides)` 513 | **выполнен** | `site_build/env` (моя сборка rc 0): занятий 24, `sum(slides)=513`, `sum(deck_slides)=500` (22 auto 464 + l02 20 + l16 16); l02 deck 20/чтение 30, l16 deck 16/чтение 19; 02/16 `split=marked`, `draft=False`; `deck_slides == len(deck.slides)` у всех 24; строка сборки `env: lessons 24, slides 513`. Раскладка l16 по `data/l16.json` дословно совпадает с таблицей кодера (n0 `gen000` title … n13 `b10d-estimate` text/1 фиг., n14 `b10d-estimate-res-md` text/1129, n15 `b10d-funnel` text/1 фиг.; заголовки n11/n13/n14/n15 — «Слайд 12/14/15/16»). |
| 3 | Фигуры: только `manifest.json`; SVG байт-идентичны; эталоны прежние; `tool_sha256` единый | **выполнен** | `git diff 27bfc4a 4c822f4 -- figures` = только `figures/l16/manifest.json` (`notebook_sha256` → `0fbbc3d4…` = sha256 файла ноутбука — сверено, `cache_key`, тайминги gen012/gen046; `tool_sha256`/`requirements_sha256`/`docker_image_id` не менялись). Все 24 манифеста — единый `tool_sha256` `25a05e1e…1cfa`; все файлы фигур = манифестам по sha256 (0 расхождений); эталоны c101 light `e575a4ca…9304`/dark `a822d462…3aff`, gen026 light `89cb5877…4232`/dark `9f1a26c9…fab2` — прежние; `reports/viz-figures.json` не изменён (totals 207/35/23/1252, l02 19/2, l16 11/2); l02 в диффе круга 3 нет. |
| 4 | Тесты 25 шт., VIS-77/78/81 по фактам, не ослаблены; round3-детектор добавлен | **выполнен** | `tests/test_VIS09c.py` — 25 функций. VIS-77: `PILOT_DECK={'l02':20,'l16':16}`, `DECK_SLIDES_TOTAL=500`, чтение 30/19, 513; VIS-78: `len(_marked_cells)={'l02':39,'l16':21}`, forest — `cells==[b10d-estimate]`, `figures==1`, вводный/вывод — отдельные слайды; VIS-81: старый заморожен на `cd77f9e` (`assert closing == ROUND2_CLOSING`), добавлены `test_inv_vis81_round3_commit_within_allowed` (выборка `_round3_commits` = ровно `4c822f4`) и `test_inv_vis81_round3_detector_mutant_caught` (тема не `VIS-09c:`, файл фигуры, `env/js/deck.js` — красные). Детекторы VIS-77/78/81 прежние, не ослаблены. `test_VIS09b.py`/`test_AI_core_untouched.py`/`test_ENV01.py` в круге 3 не менялись (дифф `4c822f4` = 5 путей, `e6f81ff` = 3 пути). |
| 5 | Ключевые числа VIS-31 на месте | **выполнен** | `0.01237`/`57.4` — в markdown c62 (`b10d-estimate-res-md`) и в outputs c61 (`b10d-estimate`); `0.018` — в markdown c45 (`gen037`) и в outputs c38/c40/c44. Комментарий `KEY_NUMBERS` исправлен тестером (источник `0.018` = `gen037`, не `l16-fisher-region-0051`); код проверки не менялся. |
| 6 | Регресс зелёный | **выполнен** | Docker: **264 passed, 15 skipped, 25 deselected** (exit 0); нативно `site/build_site.py` rc 0, `design/build_tokens.py --check` rc 0. Skip — только headless-браузер (6×) и `build.py --verify` без docker (3+3+3). |

### Остаточное переполнение и VIS-09d

Подтверждаю факты тестера (headless Chrome/CDP 1500×900 по 8765; сам не переизмерял, данные — из
`reports/tester-VIS-09c.md`, раздел «Круг 3», таблица) и независимо сверяю их корни по сборке/SVG:

- **16 — n13 forest 823/815 = 8 px.** Ячейка `b10d-estimate` одна: stream 217 + figure 558 + отступы 48 = 823. Фигура
  портретная (`figure_aspects = [0.8162] ≤ 1.2`) и кегль 8.0 px (`figure_min_fonts = [8.0]`; `8.0 × 1728/900 = 15.36 < 24`)
  → `layout: text` (hero не берётся по правилам 09b Т.4/VIS-82). Метками не лечится (stream — `outputs`, фигура и CSS — вне
  границ 09c). **Корень:** высота фигуры в text-слое + соседний stream-вывод; фиксы — перевыгонка forest с кеглем ≥ 12.5 и
  альбомной пропорцией либо CSS-лимит высоты фигуры.
- **16 — n14 `b10d-estimate-res-md` 1248/815 = 433 px.** Одна markdown-ячейка (1129 `text_chars`). Снять метку нельзя: VIS-31
  требует `0.01237`/`57.4` в markdown колоды, а они есть только в c62 (проверено). **Корень:** длинный markdown; фикс —
  редакторская разбивка source или авто-уменьшение кегля.
- **02 — 10/20 без изменений.** Метки закреплены `PINNED_EDITS_VIS09C` (39 записей); часть слайдов несёт по две фигуры или
  длинный текст в одной ячейке — метками не лечится. **Корень:** source/CSS, вне 09c.

**Оценка:** это **честно документированные остатки**, не «замазано»: кодер (п. 1–3 «Расхождения») и тестер (таблица) явно
фиксируют числа и причины, тесты не подогнаны (порог переполнения 815/783 не ослаблен, ожидания `VIS-77/78` — по фактам
разметки, а не по переполнению). Переполнение — не инвариант VIS-09c (09c — разметка и консистентность сборки), поэтому
остатки не валят PASS. `VIS-09d` (todo, в рабочем дереве `IMPROVEMENT-BACKLOG.md`) сформулирован корректно: авто-уменьшение
кегля до N, заголовки code-стартов, перевыгонка фигур пилота с кеглем ≥ 12.5 (правка `runner.py` — `TOOL_FILES` → полная
перевыгонка), редакторская разбивка markdown 02. Согласен с выносом; это отдельная M-задача.

### Расхождения (оценка)

1. **Спека без раздела «Круг 3».** На момент отчётов кодера/тестера раздела не было; сейчас он **есть** в рабочем дереве как
   незакоммиченное изменение `specs/VIS-09c.md` (+23 строки: причина, сделанное, инварианты VIS-77/78/81, остаточное
   переполнение, VIS-09d) — совпадает с фактической реализацией. **Форманy:** закоммитить спеку при закрытии (я не трогал —
   вне мандата). На вердикт не влияет: круг 3 задан поручением формана и полностью зафиксирован в `reports/coder-VIS-09c.md`.
2. **Остаточное переполнение** → отдельная задача `VIS-09d` (см. выше). Корректно.
3. **Заголовки «Слайд 12/14/15/16»** у code-стартовых слайдов (`gen049`/`b10d-estimate`/`b10d-estimate-res-md`/`b10d-funnel`).
   Допустимо Т.2 (прецедент `c111` «Слайд 20»), `_slide_title` даёт «Слайд N+1», source не менялся; VIS-31 допускает.
   Улучшение заголовков — в VIS-09d. Не дефект.
4. **Тайминги interact l16** (gen012/gen046) обновились при перевыгонке — след перезапуска `figures/runner.py`; тесты тайминги
   не пинят (ENV-21), SVG/PNG байт-идентичны. Не дефект.
5. **25-й тест** `test_inv_vis81_round3_detector_mutant_caught` добавлен тестером после прогона (a) кодера; проверен в (b)
   тестера (50 passed) и в моём регрессе (264 passed = 263 кодера + 1). Корректно.
6. **VIS-81 round3** проверяет ровно `4c822f4` (`git log cd77f9e..HEAD -- <watch-пути>` = один коммит); `e6f81ff` эти пути не
   трогает. Замороженный VIS-81 не ослаблен (`assert closing == cd77f9e`).

### Прогоны (дословные логи)

- **Docker** (`docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest
  python -m pytest tests/test_VIS09c.py tests/test_VIS09b.py tests/test_VIS09a.py tests/test_AI_core_untouched.py
  tests/test_VIZ_figures.py tests/test_VIS07.py tests/test_VIS06.py tests/test_ENV01.py tests/test_ENV67.py
  -q -m "not slow" -p no:cacheprovider -rfEs`, лог `site_out/vis09c-review-r3.log`):
  ```
  SKIPPED [6] tests/test_VIS09b.py:1602: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
  SKIPPED [3] tests/test_VIS07.py:444: build.py --verify сверяет id docker-образа (нужен docker)
  SKIPPED [3] tests/test_VIS07.py:655: build.py --verify сверяет id docker-образа (нужен docker)
  SKIPPED [3] tests/test_VIS06.py:181: build.py --verify сверяет id docker-образа (нужен docker)
  264 passed, 15 skipped, 25 deselected in 1357.42s (0:22:37)
  ```
  `docker_exit=0`. `tests/test_B13h.py` не гонялся (`research/`).
- **Нативно** (`.venv-tests`, `PYTHONUTF8=1`, после Docker):
  `site/build_site.py` → `lessons: 24` / `playbook pages: 5` / `bank pages: 9` / `env: lessons 24, slides 513` (rc 0);
  `design/build_tokens.py --check` → `design/tokens.json: OK` (rc 0).

### Замечания (не блокируют PASS)

1. **Спеку «Круг 3» закоммитить** (сейчас незакоммичена вместе с `IMPROVEMENT-BACKLOG.md` VIS-09d и `docs/PROGRESS.md` —
   правки формана/архитектора, я не трогал). После коммита ревьюера дерево не станет чистым: останутся эти три правки +
   `research/` — это ожидаемо, за форманом.
2. **VIS-09d — приоритет.** Остаточное переполнение 02 (10/20) существенно для пилота; принять решение по объёму (авто-кегль
   vs перевыгонка vs разбивка source) до раскатки пилота заказчику.
3. **Forest-фигура 16** (кегль 8.0, портретная 0.816) — кандидат на перевыгонку с кеглем ≥ 12.5 и альбомной пропорцией
   (VIS-09d/в); это же снимет 8 px. Без неё «герой-по-кеглю» для forest не появится.
4. **VIS-31 и `b10d-estimate-res-md`** — после разбивки числа `0.01237`/`57.4` остались в markdown колоды (c62), `0.018` — в
   `gen037` (fragment слайда 8). Удерживать в VIS-09d (не снимать c62, пока числа не перенесены в другой markdown колоды).
