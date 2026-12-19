# Отчёт кодера — VIS-09c: разметка `metadata.slideshow` лекций 02 и 16, перевыгонка фигур, слой `PINNED_EDITS_VIS09C`

**Задача:** VIS-09c (спека `specs/VIS-09c.md`, Т.1–Т.8; инварианты VIS-31…VIS-34, VIS-77…VIS-81). **Ветка:**
`autonomous-merged`. **База границ:** START = `a6274d6` (коммит спеки VIS-09c; база разведки `2758875`).
**Коммит реализации:** `b9ba44e` (+ этот отчёт amend-ом, сообщение то же). **Статус:** Т.1–Т.5, Т.7–Т.8
выполнены; Т.6 выполнен ровно в границах «одна функция». Целевой Docker-блок: **5 failed, 421 passed,
16 skipped, 30 deselected** — 4 падения из 5 — противоречия самой спеки с кодом/стражами (раздел
«Расхождения со спекой»), 1 — чужой untracked `research/` (B13h, не курс; не трогал). Новые тесты
`tests/test_VIS09c.py` — 16 passed, 2 failed (оба — VIS-77, число слайдов чтения 497 вместо 513).
Нативные `design/build_tokens.py --check` и `site/build_site.py` — rc 0. Примечание: на момент
целевого прогона отчёт ещё был untracked, поэтому B13h к `research/` добавил и `reports/coder-VIS-09c.md`;
после amend-а отчёт в коммите, и B13h красный только на `research/`.

## Что сделано по пунктам спеки

| Пункт | Файл | Что |
|---|---|---|
| **Т.1** | ноутбуки 02 и 16 (`lecture.ipynb`) | Только `metadata.slideshow = {"slide_type": "<role>"}` на существующих ячейках (JSON-модель, stdlib `json`, без nbformat). Формат файла сохранён: л02 — CRLF/indent 1, л16 — LF/indent 2 (roundtrip `json.dumps` до байта равен исходнику до правки). `source`/`outputs`/`cell_type`/`id`/`execution_count`/прочие ключи `metadata` равны базе, новых/удалённых ячеек нет, порядок тот же, `notes`/`skip` не используются, ролей `subslide` нет. Проверено скриптом сравнения с `HEAD~1`: л02 — 117 ячеек, 39 помеченных; л16 — 71 ячейка, 29 помеченных; `notes`/`skip` — 0 по всем 24 ноутбукам. |
| **Т.2** | ноутбуки 02 и 16 | План Т.2 применён по id/индексам без расхождений: **л02 — 20 слайдов / 39 помеченных ячеек** (20 `slide`, 19 `fragment`); **л16 — 13 слайдов / 29 помеченных ячеек** (13 `slide`, 16 `fragment`). Ячейки без id (`c0`, `c15`, `c18`, `c101`, `c103`, `c111` — это индексы 0/15/18/101/103/111 в именовании сборки) помечены по индексу; в слое ядра (Т.5) они записаны по позиции на базе `#0`, `#15`, `#18`, `#100`, `#102`, `#110` (как ENV-43: после вставки `l02-peeking-pvalue` индекс 101 на дереве = позиция 100 на базе). `c111` («### Итоги» с пустой первой строкой) даёт заголовок «Слайд 20» — как и допускает Т.2. |
| **Т.3** | `figures/l02/**`, `figures/l16/**` | Перевыгонка `python figures/build.py --lesson 2` и `--lesson 16` (системный python, docker `course-tests:latest`), логи `site_out/vis09c-logs/lesson-l02.log`, `lesson-l16.log` (ignored). l02: 19 figures, rc 0; l16: 11 figures, rc 0. Изменены **только** `manifest.json`: новые `notebook_sha256` (l02 `18a1051e…622b`, l16 `fccd9d92…a04f`) и `cache_key` (l02 `33035c12…a6f`, l16 `2afc163d…d9dc`); `tool_sha256` = `25a05e1e…1cfa` не менялся. Сверх этих полей в манифестах обновились тайминги `interact` `t_first`/`t_frames` (естественный след перезапуска runner; см. «Расхождения» п. 5). SVG/PNG, `numbers.md`, `run-outputs.json` — байт-идентичны (`git diff` по `figures/l02|l16` — только `manifest.json`; все sha256 файлов фигур совпадают с манифестами). `reports/viz-figures.json` не менялся. |
| **Т.4** | сборка | После разметки: 02/16 — `deck.split == "marked"`, `deck.draft is False`, `deck_slides == len(deck.slides)` (20 и 13); остальные 22 — `auto`/`draft: true`; `schema_version` 2 (manifest и data); `sum(l['slides'])` = **497** вместо 513 (см. «Расхождения» п. 1); сумма `deck_slides` = 497; строка сборки `env: lessons 24, slides 497`. |
| **Т.5** | `tests/test_AI_core_untouched.py` | Новый слой `PINNED_EDITS_VIS09C` (39 записей, `(«02», id|«#позиция») -> {"task": "VIS-09c", "slideshow": {"slide_type": роль}}`), правило `_metadata_errors(..., slideshow=роль)` (metadata = база **или** база + аддитивный `slideshow` ровно зарегистрированной роли; нетронутая база проходит критерий 1, как прежде), защита `_pinned_vis09c_layer_errors` (мёртвая запись / лишняя разметка / роль вне `slide/subslide/fragment` / занятие не 02 — красное), встроено в `_notebook_errors` и `_pinned_cell_errors` (`slideshow=`-допуск для записанных ячеек ENV-43 и др.). л16 вне `CORE_KEYS`/`CALC_KEYS`/`ADR_CORE` — слой не нужен. Защитный тест `test_vis09c_pinned_layer_guards` и детекторы: мёртвая запись, не та роль, `notes`/`skip`, лишняя разметка незарегистрированной ячейки, посторонний ключ metadata, изменённый source (критерий 1), неаддитивный slideshow — красные. Критерий 1 (`test_inv_1_core_bytes_equal_base`) зелёный; прочие слои не ослаблены. |
| **Т.6** | `tests/test_VIS09b.py` | Ре-бейзлайн ровно `test_vis29_layouts_are_computed_on_build`: добавлен `PILOTS = {'02', '16'}` (множество-зеркало спеки, слаги `l02`/`l16`); пилоты — `marked`/`draft is False`, остальные 22 — `auto`/`draft is True`; сумма `deck_slides` заменена на `sum(len(d['deck']['slides']))`; `deck_slides == len(deck.slides)` — без равенства числу слайдов чтения. `draft == (split == auto)` и `deck_slides == len(deck.slides)` в `_layout_data_problems`/`_reading_data_problems` не ослаблены; VIS-70/VIS-71/VIS-72 не правились. |
| **Т.7** | `tests/test_VIS09c.py` (новый, 1056 строк), `tests/test_ENV01.py`, `tests/README.md` | VIS-31 (текст/заголовок слайда из source ячейки, второго текста в `env/` нет, ключевые числа 115 520 / 0.01237 / 57.4 / 0.018 подтверждены `outputs`), VIS-32 (cells по `i/type/source/outputs/solution` не меняются разметкой, `skip == 0`, `read.js`/`render.js`/`index.js` в дифф не входят), VIS-33 (ядро 03/07/12/15/П1–П2 байт-равно START, `metadata.slideshow`/notes в нём нет, AI-04 критерий 1 зелёный), VIS-34 (свежесть манифестов 02/16 нативным эквивалентом `--verify`: notebook/requirements/tool sha и `cache_key`, `_manifest_ok`; сборка rc 0), VIS-77, VIS-78 (колода только из помеченных по возрастанию, покрыты все помеченные, пересчёт `layout`/`figures`/`text_chars`/`title` по правилам 09b Т.4, forest plot 16 — единственная фигура своего слайда), VIS-79 (эталоны c101/gen026, все файлы фигур = манифестам, `tool_sha256` 24 манифестов = `25a05e1e…1cfa`, totals отчёта 207/35/23/1252, дифф не трогает файлы фигур кроме manifest.json и отчёт), VIS-80 (слой л02, правило «только аддитивный slideshow», л16 вне ядра, детекторы), VIS-81 (границы START..закрывающий ⊆ разрешённых путей; детекторы списков и синтетической истории). К каждому — детектор(ы) мутантов. `tests/test_ENV01.py`: добавлены 3 строки (`tests/test_VIS09c.py`, `reports/(coder|tester|reviewer)-VIS-09c.md`, `reports/cycles/VIS-09c-.*.json`); `^specs/VIS-09c\.md$` уже была в HEAD (см. «Расхождения» п. 4). `tests/README.md` — строка про `test_VIS09c.py`. |
| **Т.8** | — | `env/**`, `design/**`, `site/**`, `course_viz/**`, `docs/decisions/**` не менялись; «Вести»/таймер/заметки/печать не появлялись (VIS-37 и стражи ENV-20/84/97/26/103/104 — в целевом блоке зелёные без правок). |
| Отчёт | `reports/coder-VIS-09c.md` | Этот файл. |

`git show --numstat` коммита реализации (до amend-а с этим отчётом): ноутбук 02 `+162/−39`, ноутбук 16 `+116/−29`,
`figures/l02/manifest.json` `+6/−6`, `figures/l16/manifest.json` `+6/−6`, `tests/README.md` `+1`, `tests/test_AI_core_untouched.py` `+276/−16`,
`tests/test_ENV01.py` `+5/−2`, `tests/test_VIS09b.py` `+17/−5`, `tests/test_VIS09c.py` `+1056` (новый).
Других путей нет (кроме untracked `research/` — чужой, не трогал).

## Layout слайдов (вывод сборки, `site_build/env/data/l0*.json`)

- **Л02 (20 слайдов):** `title` — 0, 2, 3, 6, 7, 10, 13, 17 (8); `hero` — 4 («Цель тестирования», c15), 5
  («Направленность альтернативной гипотезы», c18), 18 («Проблема подглядывания», c101) (3); `text` — 1, 8, 9, 11,
  12, 14, 15, 16, 19 (9). Заголовок слоя 19 — «Слайд 20» (c111).
- **Л16 (13 слайдов):** `title` — 0, 2, 4, 6, 8 (5); `text` — 1, 3, 5, 7, 9, 10, 11, 12 (8); `hero` — 0.
  **Forest plot `b10d-estimate` — слайд 11 «Пример: корпус A/B-тестов компании», layout `text`** (не `hero`:
  `text_chars = 1637 > 280`; `figures = 1` — единственная фигурная ячейка, рядом markdown-вывод
  `b10d-estimate-res-md`). Правило `hero` вычисляется сборкой (09b Т.4), текст-лимит 280 — цель, не жёсткое
  требование пилота (спека 09c, «Риски»).

## Проверки (числа — вывод команд)

| Что | Команда | Результат (дословно) |
|---|---|---|
| Утечки `http.server 8010` | `Get-CimInstance Win32_Process` по `CommandLine`, фильтр 8010 (исключая свой PID/оболочки) | пусто; 8765 не трогал |
| Перевыгонка l02 | `python figures/build.py --lesson 2` → `site_out/vis09c-logs/lesson-l02.log` | `l02: 19 figures -> C:\Users\Ivano\Desktop\Hypothesis-Testing-Course\figures\l02`, `rc2=0` |
| Перевыгонка l16 | `python figures/build.py --lesson 16` → `site_out/vis09c-logs/lesson-l16.log` | `l16: 11 figures -> C:\Users\Ivano\Desktop\Hypothesis-Testing-Course\figures\l16`, `rc16=0` |
| Байт-идентичность фигур | `git diff --name-only -- figures` (кроме `manifest.json`) + sha256 всех файлов по манифестам + эталоны c101/gen026 | непустых путей нет; расхождений sha256 — 0; c101 light `e575a4ca…9304`/dark `a822d462…3aff`, gen026 light `89cb5877…4232`/dark `9f1a26c9…fab2` |
| Отчёт фигур | `git status --short` | `reports/viz-figures.json` не изменён |
| Токены (нативно) | `$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe design\build_tokens.py --check` | `design/tokens.json: OK`, `tokens rc=0` |
| Сборка сайта (нативно, после Docker) | `$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe site\build_site.py` | последние строки: `bank pages: 9` / `env: lessons 24, slides 497` / `rc=0` |
| Docker: только `tests/test_VIS09c.py` (b9ba44e) | `docker run --rm -v "...:/work" -w /work course-tests:latest python -m pytest tests/test_VIS09c.py -q -m "not slow" -p no:cacheprovider -rfEs` → `site_out/vis09c-logs/docker-vis09c.log` | последние строки: `FAILED tests/test_VIS09c.py::test_inv_vis77_marked_draft_and_consistency - As...` / `FAILED tests/test_VIS09c.py::test_inv_77_detector_mutants_marked_draft_schema_caught` / `2 failed, 16 passed in 75.97s (0:01:15)` |
| Docker: целевой блок (задание формана, b9ba44e) | команда из задания → `site_out/vis09c-logs/docker-full-final.log` | см. блок ниже |

### Целевой Docker-блок — последние строки (`docker-full-final.log`)

```
FAILED tests/test_VIS09c.py::test_inv_vis77_marked_draft_and_consistency - As...
FAILED tests/test_VIS09c.py::test_inv_77_detector_mutants_marked_draft_schema_caught
FAILED tests/test_VIS09b.py::test_vis30_hero_conditions_on_built_data - Asser...
FAILED tests/test_VIS09b.py::test_vis71_reading_data_and_manifest_unchanged
FAILED tests/test_B13h.py::test_inv_6_changed_paths_within_allowed_set - Asse...
SKIPPED [6] tests/test_VIS09b.py:1602: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [3] tests/test_VIS07.py:444: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [3] tests/test_VIS07.py:655: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [3] tests/test_VIS06.py:181: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [1] tests/test_VIS02b.py:657: build.py --verify сверяет id docker-образа (нужен docker)
5 failed, 421 passed, 16 skipped, 30 deselected in 1688.02s (0:28:08)
docker_exit=1
```

(Прогон шёл на коммите `b9ba44e` до amend-а с этим отчётом; `reports/coder-VIS-09c.md` тогда был
untracked, поэтому B13h перечислил `['reports/coder-VIS-09c.md', 'research/']` — после amend-а остаётся
только `research/`.)

## Расхождения со спекой

1. **Главное: число слайдов чтения 513 не сохраняется — стало 497.**
   Т.4/Т.6/VIS-77 требуют «слайдов чтения (data.slides) по-прежнему 513 суммарно; строка сборки
   `env: lessons 24, slides 513` не меняется», `sum(l['slides']) == 513`; VIS-71 `test_VIS09b.py`
   «не трогается» и должен остаться зелёным. Факт после разметки: `_analyze` в `env/build.py` при
   `mode == 'marked'` не запускает авто-разбивку чтения по ATX-заголовкам (условие
   `elif mode == 'auto' and ctype == 'markdown' and _is_atx(...)`, строка 467), поэтому модель чтения
   marked-ноутбука строится по меткам: л02 30 → 20 слайдов, л16 19 → 13, сумма 513 → **497**,
   строка сборки — `env: lessons 24, slides 497`. Это же валит `test_VIS09b.py::test_vis71_reading_data_and_manifest_unchanged`
   (`['слайдов чтения 497, а не 513']`) и VIS-77 в `tests/test_VIS09c.py` (2 теста: ожидание спеки 513,
   тесты не подгонял под 497). Чинится только правкой `env/build.py` (разрешить авто-разбивку чтения
   в marked-режиме) — **запрещено границами 09c** (`env/**` вне задачи), либо ре-бейзлайном VIS-71 и
   VIS-77/Т.4 спеки (решение формана/архитектора). В `tests/test_VIS09c.py` VIS-32 проверяет ровно
   формулировку VIS-09.md (cells по `i/type/source/outputs/solution`, `skip == 0`), а не модель
   слайдов чтения.
2. **VIS-30 краснеет на трёх hero-слайдах л02.** План Т.2 делает слайды 4 (`c15`), 5 (`c18`) и 18
   (`c101`) `hero` (ровно 1 фигура, `text_chars` 17/38/277 ≤ 280, aspect > 1.2). `test_VIS09b.py::test_vis30_hero_conditions_on_built_data`
   требует кегль SVG-героя ≥ N = 24 в слоте: `['l02:4: кегль SVG 12.0 × 1728 / 900 < 24', 'l02:5: кегль SVG 11.648 × 1728 / 900 < 24', 'l02:18: кегль SVG 11.0 × 1728 / 900 < 24']`.
   Разметку по плану Т.2 не менял; SVG байт-идентичны (Т.3/VIS-79), `test_VIS09b.py` сверх VIS-29 не
   правил. Варианты решения — вне границ кодера: добавить в эти слайды текст-ячейки (изменит план
   Т.2: 39 → больше помеченных), либо поднять кегль SVG (ломает VIS-79), либо ре-бейзлайн/исключение
   VIS-30 (решение формана/архитектора).
3. **Forest plot 16 — layout `text`, не `hero`.** Спека Т.2 называет его «фигурой-героем», но по
   правилам 09b Т.4 `hero` требует `text_chars ≤ 280`, а на слайде 11 `text_chars = 1637` (рядом
   markdown-вывод `b10d-estimate-res-md`). Сборка даёт `text`; `figures = 1` и это единственная фигурная
   ячейка слайда (VIS-78). Спека 09c («Риски») допускает: «hero-ли layout — вычисляет сборка
   (текст-лимит 280 не жёсткое требование пилота, а цель)».
4. **`tests/test_ENV01.py`: новых строк 3, а не 4.** `^specs/VIS-09c\.md$` уже присутствовала в HEAD
   (строка 1032, добавлена коммитом спеки), дублировать не стал; добавлены
   `^tests/test_VIS09c\.py$`, `^reports/(coder|tester|reviewer)-VIS-09c\.md$`, `^reports/cycles/VIS-09c-.*\.json$`
   (4-я строка — уже существующая спека).
5. **Манифесты l02/l16: сверх `notebook_sha256`/`cache_key` обновились тайминги interact**
   (`t_first`, `t_frames` — l02 c34/c40: 1.859→1.540, 27.757→26.865; 2.188→1.890, 17.006→16.912; l16
   gen012/gen046: 1.117→0.920, 4.746→3.930; 1.910→1.603, 7.367→6.017). Это след перезапуска
   `figures/runner.py` (манифест пишется заново); `tool_sha256`/`requirements_sha256`/`docker_image_id`
   и все sha256 фигур не менялись, `numbers.md` не менялся, `run-outputs.json` (ignored) — тоже байт-в-байт.
   Тесты значения таймингов не пинят (ENV-21 проверяет только наличие/неотрицательность).
6. **Id-less ячейки л02 в слое ядра.** В плане Т.2 они названы `c0`, `c15`, `c18`, `c101`, `c103`, `c111` —
   это имена сборки `c<индекс>`; в `test_AI_core_untouched.py` у ячеек без id ключ записи — позиция на
   базе (`#0`, `#15`, `#18`, `#100`, `#102`, `#110`), как в ENV-43 (`#41`, `#100`). После вставки
   ENV-58a `l02-peeking-pvalue` (индекс 97) `c101` на дереве = база-позиция 100. Роли и состав совпадают
   с Т.2 дословно.
7. **Коммит один, отчёт — amend-ом.** Сообщение коммита ровно как в задании; `reports/coder-VIS-09c.md`
   вошёл в тот же коммит amend-ом (прецедент VIS-10). Целевой Docker-блок (см. выше) прогнан до
   добавления отчёта — код в коммите после amend-а не менялся.

## Что не закрыто (для формана)

- `test_VIS09b.py::test_vis71_reading_data_and_manifest_unchanged` и `tests/test_VIS09c.py` VIS-77 (2 теста)
  — падают из-за п. 1 (513 → 497); нужно решение: правка `env/build.py` (вне границ 09c) или
  ре-бейзлайн VIS-71/Т.4/VIS-77.
- `test_VIS09b.py::test_vis30_hero_conditions_on_built_data` — падает из-за п. 2 (кегль SVG hero-слайдов
  л02 < 24); нужно решение по плану Т.2 / кеглю SVG / VIS-30.
- `test_B13h.py::test_inv_6_changed_paths_within_allowed_set` — падает на untracked `research/` (чужой
  каталог, не курс; тем же падал полный набор до задачи — `docs/PROGRESS.md`). Не трогал по указанию.
- `tests/test_VIS09b.py::test_vis30_*` и VIS-71 — единственные красноты в целевом блоке сверх VIS-77
  (2) и B13h; остальные 421 passed / 16 skipped.
