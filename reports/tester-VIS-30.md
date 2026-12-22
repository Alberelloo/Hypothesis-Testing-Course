# Tester · VIS-30 — текст чтения = оригинальные ноутбуки; тезисы слайдов = slides-only слой

Ветка `autonomous-merged`, база `2c9d773` (спека + белый список), реализация — `ae65ba3` (+ `2398840`), ратификация
`b189c01`; HEAD на момент проверки `b189c01`. Спека `specs/VIS-30.md`, отчёт кодера `reports/coder-VIS-30.md`.
Проверялись инварианты **VIS-205…VIS-208** лёгкого контура (Docker/перевыгонка не запускались).

**Вердикт тестера: VIS-205 — PASS, VIS-206 — PASS, VIS-207 — PASS, VIS-208 — PASS (круг 2, после FIX `d5fe06a`;
в круге 1 было FAIL — см. §9).** Реализация механизма и данные всех семи лекций корректны; в круге 1 провал VIS-208
был незакрытым каскадом тестов после VIS-30 (2 падения в `test_AI_core_untouched.py` по вине VIS-30-перекрытия +
1 падение `test_VIS27.py`), а не дефектом `env/build.py`, ноутбуков или колод. В круге 2 кодер пере-бейзлайнил эти
3 теста (+ предсуществовавшее пересечение VIS-26/ENV-42b), ничего не ослабив; повторная проверка — зелёная (§9).
Последний PASS/FAIL — за ревьюером.

Окружение: нативно, Windows, `.venv-tests\Scripts\python.exe` (Python 3.13.3), pytest 9.2.0, `PYTHONUTF8=1`;
`TEMP`/`TMP`/`TMPDIR` = `site_out/v30t` (полный AI_core перепрогнан ещё раз с коротким `C:\v30t` — см. §5).
Своя сборка — `SITE_BUILD_DIR=site_out/vis30-tester-build python site/build_site.py` → rc **0**, лог
`site_out/vis30-logs/tester-build.log`: `env: lessons 24, slides 512`. `site_build/` и сервер 8765 не трогались;
Docker, полный набор, перевыгонка фигур не запускались.

## 1. Что сделал тестер

- **Независимая проверка** (`site_out/vis30-tester/verify.py`, `facts.json`; не коммитится): сравнение всех 7 текущих
  ноутбуков с git-базами (`git show`), чистая модель чтения без `env/build.py`, сверка с собранными `data/*.json`,
  deck-проекция против `dd16765`, корпус, клоны/orig-ячейки 02, `only` в 01/16/03–06, слои, реестр, границы git,
  манифесты, отчёт/превью, число assert/def test.
- **Алиасы/покрытие** — отдельный скрипт (`check_coverage.py`): 18/18 и якоря буквально в md-source слайдов.
- **Chrome (headless, CDP, свой скрипт `chrome_check.py`)** по своей сборке: чтение 02/01/06/16, TOC 02/01/06/16,
  все слайды 02 (28), 01 (26), 06 (27), 16 (18), скриншоты — `site_out/vis30-shots/` (18 PNG, ignored).
- **Усилил `tests/test_VIS30.py`** (число тестов не изменилось — 7; ослаблений нет, детекторы сохранены):
  VIS-205 — прямая сверка видимого чтения с git-базами (`BASES` — `65f83cd/09611a2/8a783ff/da80e9c/65ee7be/651e1b7/b1e20cc`,
  pure-модель чтения, а не только digest); VIS-207 — `only` на raw-ячейке → BuildError, `only` в auto для `subslide`,
  only-индексы не в `groups` чтения по всему корпусу, обычные `skip/notes` без `source/outputs` по всему корпусу,
  метки 318 (64/52/38/46/35/40/43), множество `only`-индексов ноутбука == `slides_only` в data; VIS-208 — реестр 491,
  блок VIS-30 = 13 rx, порядок `VIS-26 → VIS-30 → VIS-18`, `render.js` байт-равен `dd16765`, sha отчёта/превью,
  fingerprint, `preview_problems == []`, ратификация исключения `vis25-02-fig-criterion`.
- **`tests/README.md`**: раздел VIS-30 — исправлено устаревшее `56/124` → **54/120** (два места), добавлен абзац об
  усилении тестера. **`reports/tester-VIS-30.md`** — этот файл. Коммит: `VIS-30: тесты VIS-205…VIS-208 и отчёт тестера`.

## 2. Верификация по инвариантам

| Инвариант | Тест/проверка | Результат |
|---|---|---|
| **VIS-205** чтение 7 лекций == git-базам | `test_vis205_reading_restored`; `verify.py` (git show vs ноутбук); Chrome | **PASS**: digest чтения = §2.2 для всех 7; видимых 127/91/85/71/85/82/86; слайдов чтения 30/30/18/25/29/27/32; прямая сверка последовательности `(тип, source)` видимых ячеек с базой — равна; построенные data совпадают с pure-моделью ноутбука; only не в `data.slides`/TOC; корпус 512 |
| **VIS-206** колоды 1:1 | `test_vis206_decks_preserved`; `verify.py` (проекция deck vs `dd16765`) | **PASS**: deck marked/draft=false, 28/26/18/40/23/26/27 (509), канонические deck-digest совпали с `dd16765` для всех 7; заголовки/секции/тексты/figures/fragments-проекция равна `dd16765`; layouts по лекциям и корпус 161/297/32/19, героев 19; 168 only в колоде, не solution |
| **VIS-207** механизм slides-only | `test_vis207_mechanism_synthetic`, `test_vis207_validation_only`, `test_vis207_data_and_filters` | **PASS**: синтетика slide/fragment/subslide/code — чтение skip/slide=None, колода видит, layout/text_chars по ним; валидация не-bool/false/без slide_type/notes/skip/raw/auto (fragment и subslide) → BuildError; 168 only (45/28/2/25/22/21/25) role=skip + slides_only + source/outputs; обычные skip/notes без source/outputs; content/fragment без ключа; только 7 ноутбуков; только-наличие: 0 в слайдах чтения, 0 в groups, 0 solution; `read.js`/`render.js`/CSS байт-равны `dd16765`, `deck.js` — только условие `slides_only`; env-дифф ⊆ `env/build.py`+`env/js/deck.js` |
| **VIS-208** каскад, слои, границы, неослабление | `test_vis208_cascade_layers_boundaries`, `test_vis208_pin_items`; прогоны | **PASS (круг 2)**: после FIX `d5fe06a` целевые 5 passed, `test_VIS27.py` 8 passed, `test_VIS30.py` 7 passed; полный `test_AI_core_untouched.py` 85 passed / 2 failed — оба только среда (генератор П4; cp1251-вывод `python -I`), к VIS-30 не относятся. В круге 1 было FAIL — см. §5 и §9 |

### VIS-205: 02 — текст чтения равен оригиналу базы

- 24 оригинала восстановлены (`PINNED_EDITS_VIS30['cells']`, 24 sha = база `65f83cd`), метки сняты; 23 клона
  `vis30-02-t-*` стоят сразу после своих оригиналов, source клона = source прототипа до VIS-30 (`dd16765`), метка =
  роль прототипа + `only: true`; у `--d4eWgNUL7o` клона нет. `verify.py`: `clone_ok = 23`, `thesis_in_reading = 0`
  (ни один source клона не встречается среди видимых ячеек чтения).
- Выборочно (как в `65f83cd`): `j6qO7TW6mdP_` — «Сегодня мы поговорим о фундаменте любого серьезного продуктового
  развития…» (не тезис); `PsZii5EdGQID` — «1. **Superiority Tests (тест на превосходство)**…»; оба source байт-равны
  базе. В чтении 02 — 127 видимых ячеек, 30 слайдов; TOC 23 всего / **18 требуемых** (+5 служебных: «Конец первой
  пары», «Функция: сравнение двух групп по своему логу», «Проверьте себя», «Задание», «Источники»).
- 01/16/03/04/05/06: diff с `dd16765` в ноутбуках — только `only: true` у 123 ячеек (28/2/25/22/21/25); других правок 0;
  видимые ячейки и их source совпадают с базами.

| Лекция | Ячеек база→тек | Видимых чтения | Слайдов чтения | TOC всего/треб. | Digest чтения (совпал) |
|---|---:|---:|---:|---:|---|
| 02 | 127→172 | 127 | 30 | 23 / 18 | `c9d82ff2893d…fd16` |
| 01 | 91→119 | 91 | 30 | 21 / 17 | `ee3e373a928d…7f72` |
| 16 | 85→87 | **85** | 18 | **11 / 9** | `86402343490d…244d` |
| 03 | 71→96 | 71 | 25 | 24 / 15 | `12a79c908130…c8de` |
| 04 | 85→107 | 85 | 29 | 22 / 17 | `aad7b179ace6…8a67` |
| 05 | 82→103 | 82 | 27 | 19 / 15 | `523f8a03ccac…939e` |
| 06 | 86→111 | 86 | 32 | 29 / 25 | `50ba036ecee7…6dc6` |

**Уточнение по брифу:** у лекции 16 видимых ячеек чтения **85** (а не 87: 87 — всего ячеек ноутбука = 85 видимых +
2 only), TOC **11 всего / 9 требуемых** (а не 17). Layouts 16 — **2/14/0/2** (не 2/12/2). Для 01 layouts 1/22/0/3.

### VIS-206: колоды, покрытие, алиасы

| Лекция | Колода | Layouts (title/text/columns/hero) | Покрыто требуемых | Колода-проекция == dd16765 | Deck-digest |
|---|---:|---|---:|---|---|
| 02 | 28 | 1/19/0/8 | 18/18 (18 алиасов) | да | `9d3511c4adaf64b2…` |
| 01 | 26 | 1/22/0/3 | 17/17 | да | `be60215da76f8f10…` |
| 16 | 18 | 2/14/0/2 | 9/9 | да | `eccb600233e8870e…` |
| 03 | 40 | 15/20/0/5 | 15/15 | да | `4c5c69a6dd28c545…` |
| 04 | 23 | 1/22/0/0 | 17/17 | да | `87886175635a2c13…` |
| 05 | 26 | 4/21/0/1 | 15/15 | да | `a2c22c10b127b268…` |
| 06 | 27 | 2/25/0/0 | 25/25 | да | `028f0ee9830eac24…` |

- 02: 143 md + 29 code = **172** ячейки, 64 метки, 45 only (22 VIS-25 new + 23 клона), видимых 127, чтение 30, колода 28.
- `VIS26_DONE = {02: VIS-25, 01/16/03/04/05/06: VIS-26}`, `VIS26_DEBT` — 10 лекций / 146 блоков; `_vis26_problems` на
  собранных данных пуст. 18 алиасов `VIS26_ALIASES['02']` — 18/18 покрытие, оба якоря каждого алиаса буквально входят
  в md-source слайда (независимая проверка: `bad anchors = []`); проверены выборочно, напр. «Идеальное тестирование» →
  слайд 2 (`Идеальный эксперимент`, `Потенциальные исходы`), «Ключевая идея РКИ» → 4 (`две случайные группы`,
  `из одной популяции`), «Несоблюдение требований RCT» → 26 (`SRM`, `A/A/B-тест`), «Итоги» → 27 (`Итоги:`,
  `обоснованному решению`). Детекторы `_vis26_problems`: «алиас без якорей», «отсутствующий якорь» — красные (тест).
- Корпус (24 занятия, собранные data): cells **1939**, меток **318** (по ноутбукам 64/52/38/46/35/40/43 + остальные),
  only **168** (45/28/2/25/22/21/25, в остальных 17 — 0), чтение **512**, колода **509**, layouts **161/297/32/19**,
  героев **19**. Группы **54 / 120** ячеек; 02 — ровно `[{'id':'g1','kind':'code','cells':[131,132,133]}]`;
  only-code в группах чтения — 0 по всему корпусу.

### VIS-207: данные и фильтры

- 168 only: у всех `metadata.slideshow.only is True`; в data — `role='skip'`, `slides_only=True`, `source` и `outputs`,
  `slide=None`; обычные `skip/notes` — без `source/outputs` (по всем 24 занятиям); у обычных content/fragment ключа
  `slides_only` нет. Множество only-индексов ноутбука == множество `slides_only` в data (по 7 лекциям).
- Только-наличие: only-ячеек нет в `data.slides` чтения (0), в TOC чтения (0), в группах чтения (0), в `solution` (0);
  все 168 входят в deck-слайды; `data.slides` не содержит их индексов; групп чтения 02 = `g1 [131,132,133]`.
- `env/build.py` дифф от `2c9d773`: только `_slides_only`, вызов в `_cell_meta`, auto-guard в `_analyze`, ветка only в
  `_strip_slideshow`, `slides_only` в `_deck_marked_slides`, `slides_only`/source-outputs в `build_lesson_data` — ровно
  §3.2. `env/js/deck.js`: ровно одна строка 318 (`… (cell.role === 'skip' && cell.slides_only !== true) …`). `read.js`,
  `render.js`, `env/css/app.css` — без диффа от `dd16765`/`2c9d773`.
- Слои `test_AI_core_untouched.py`: `PINNED_EDITS_VIS25` = 0/16/22, `VIS26` = 0/95/123, `VIS30` = 24/24/23,
  `INSERTED_CELL_IDS` = 197 (23 id клонов входят). Детекторы слоя VIS-30 (чужая sha клона, пропажа only, сдвиг клона,
  возврат метки, удаление id из INSERTED_CELL_IDS) и VIS-25/26 — красные (тест `test_vis208_cascade_layers_boundaries`).

## 3. Chrome-проверка (headless Chrome по CDP, своя сборка; `site_out/vis30-shots/`, ignored)

Скрипт `site_out/vis30-tester/chrome_check.py`, факты — `chrome-facts.json`, лог — `site_out/vis30-logs/tester-chrome.log`.
**PROBLEMS: []** (JS-исключений нет; единственный 404 — `favicon.ico`).

**Чтение 02 (`read.html#l02`, 1400×900):**
- 124 DOM-блока `.cell` = 127 видимых − 2 ячейки, свёрнутые в группу кода `g1 [131,132,133]` − титульная ячейка (h1);
  у группы нет отдельных `cell-132`/`cell-133` — это нормальная группировка, не потеря текста.
- `#cell-3` (`j6qO7TW6mdP_`) показывает оригинал: «Сегодня мы поговорим о фундаменте любого серьезного продуктового
  развития и маркетинговых экспериментов — об A/B-тестировании…»; `#cell-33` (`PsZii5EdGQID`) — «Superiority Tests
  (тест на превосходство)…».
- `document.getElementById('cell-'+i)` для всех **45** only-индексов — **null** (only-ячеек в DOM чтения нет).
- Тезисы-строки клонов (≥35 символов), не общие с видимыми оригиналами, в `#app.innerText` — **0 совпадений**
  (`thesisHits: []`); тезис «A/B-тест сравнивает две версии продукта: контроль и изменение.» виден только в колоде
  (слайд 2).
- TOC: в сайдбаре 33 ссылки (все уровни заголовков: h1/…/h6, как строит `buildToc`); все **23** пункта H2/H3 из
  `toc_entries` присутствуют, все **18** требуемых — тоже, битых целей (`#…` без элемента) — **0**.
- Скриншоты: `read-02-top.png` (восстановленный текст «План занятия», «Сегодня мы поговорим…», «Идеальное
  тестирование»; TOC 02 слева), `read-02-j6q.png`, `read-02-pszii.png`.

**Чтение 01/06/16:** DOM-блоков 76/84/85 (с учётом групп и титульной ячейки), TOC: все H2/H3 из data присутствуют
(21/17, 29/25, 11/9), требуемые — все, битых целей 0. Скриншоты `read-l01-top.png`, `read-l06-top.png`, `read-l16-top.png`.

**Колода 02 (все 28 слайдов, `read.html?view=slides&slide=N#l02`):**
- на каждом слайде 28 точек `.deck-dot`, футер «N / 28», заголовки DOM совпали с data (с учётом рендера KaTeX:
  `$z$-тест` → `𝑧 z-тест` и т.п.); 1-й — title `02. Введение в тестирование гипотез и дизайн A/B` с тезисами «План
  занятия», 2-й — hero «Зачем нужны эксперименты и рандомизация» (схема A/B + тезисы «A/B-тест сравнивает две версии
  продукта…»), 6-й — text «Почему рандомизация работает и что может пойти не так» (4 схемы + тезисы), hero-слайды 3, 4,
  9, 10, 15, 25 — на месте. Скриншоты `slide-02-00-title.png`, `slide-02-01-hero.png`, `slide-02-02-hero.png`,
  `slide-02-05-text.png`, `slide-02-08-hero.png`, `slide-02-14-hero.png`, `slide-02-24-hero.png`.
**Колода 01 (26), 06 (27), 16 (18):** число слайдов/точек и футеры «N / 26», «N / 27», «N / 18»; заголовки DOM = data;
скриншоты `slide-01-00-title.png`, `slide-01-01.png`, `slide-06-00-title.png`, `slide-06-01.png`,
`slide-16-00-title.png`. Визуально колоды до/после не изменились (сравнение — по контенту/структуре: deck-digest и
проекция 1:1 к `dd16765`), чтение вернулось к оригиналу.

## 4. Оценка ратификации `tests/viz-figures-config.json`

Исключение `paragraph_exceptions` для `{slug: l02, cell: vis25-02-fig-criterion}` — узкое (один cell), с осмысленной
причиной: после VIS-30 следующий markdown за code-схемой — восстановленный оригинал `--d4eWgNUL7o` («#### Параметрические
тесты»), тезисы-абзацы ушли в клоны колоды. Правило `missing_paragraph` для остальных не тронуто. Отчёт/превью после
`report_rebuild` **байт-равны** `dd16765`/HEAD: sha отчёта `cbbe2ed3…e4e36b`, превью `d19993bc…db829d`,
fingerprint `8b878a4b…e66caa8`; `preview_problems == []` (сырой прогон через `test_VIS06.preview_problems` в тесте
VIS-30). `tests/fixtures/viz-figures-baseline.json` не менялся. Оценка: **корректная узкая ратификация, не ослабление.**

## 5. Прогоны (нативно; `TEMP`/`TMP`/`TMPDIR` — короткий, `-p no:cacheprovider`; логи `site_out/vis30-logs/`)

| Команда | Дословные последние строки | Итог |
|---|---|---|
| `tests/test_VIS30.py -q` (после усиления тестером) | `.......`<br>`7 passed in 12.27s` | 7 тестов: VIS-205…VIS-208 |
| `tests/test_VIS30.py tests/test_VIS25.py tests/test_VIS26*.py -q` | `...............................................`<br>`47 passed in 156.27s (0:02:36)` | зелёный |
| `tests/test_VIS25.py -q -m "not slow and not aggregator"` | `......`<br>`6 passed in 27.70s` | зелёный |
| `tests/test_VIS26*.py -q` | `..................................`<br>`34 passed in 139.43s (0:02:19)` | зелёный |
| `tests/test_AI_core_untouched.py -q -k "vis30 or vis26 or vis25 or vis09c or vis09f or vis20 or vis22"` | `.........`<br>`9 passed, 78 deselected in 29.09s` | зелёный |
| `tests/test_AI_core_untouched.py -q` (TEMP `site_out/v30t`) | `11 failed, 76 passed in 198.64s (0:03:18)` | см. ниже |
| `tests/test_AI_core_untouched.py -q` (TEMP `C:\v30t`) | `5 failed, 82 passed in 230.55s (0:03:50)` | см. ниже |
| `tests/test_VIS18.py -q -m "not slow and not aggregator"` (сессия 1, до коммита) | `FAILED tests/test_VIS18.py::test_vis158_diff_within_spec_and_required_paths`<br>`1 failed, 23 passed in 20.01s` | на грязном дереве (мои несохранённые правки `tests/test_VIS30.py`); см. §5.2 |
| `tests/test_VIS18.py -q -m "not slow and not aggregator"` (сессия 2, после коммита, TEMP=`site_out/v30t`) | `........................`<br>`24 passed in 18.35s` | зелёный |
| `tests/test_VIS16.py tests/test_VIS17.py -q -m "not slow and not aggregator"` | `.......................`<br>`23 passed in 69.09s (0:01:09)` | зелёный |
| `tests/test_VIS07.py -q -m "not slow and not aggregator" -k "not verify"` | `........................`<br>`24 passed, 6 deselected in 12.11s` | зелёный |
| `tests/test_ENV06.py -q -k "ENV16 or ENV19"` | `.....`<br>`5 passed, 7 deselected in 7.03s` | зелёный |
| `tests/test_ENV40.py -q` | `............`<br>`12 passed in 48.74s` | зелёный |
| `tests/test_VIS09c.py -q` | `.........................`<br>`25 passed in 22.21s` | зелёный |
| `tests/test_VIS27.py -q` | `FAILED tests/test_VIS27.py::test_vis198_projection_only_outputs_ten_cells - A...`<br>`1 failed, 7 passed in 9.69s` | **FAIL** (VIS-30-каскад, см. ниже) |
| `tests/test_VIS13.py -q` | `...............`<br>`15 passed in 11.55s` | зелёный |
| `tests/test_ENV33.py -q` | `....................`<br>`20 passed in 7.47s` | зелёный |
| `tests/test_ENV57c.py -q` | `......`<br>`6 passed in 43.09s` | зелёный |
| `tests/test_VIS08a.py -q -m "not slow and not aggregator"` | `FAILED tests/test_VIS08a.py::test_inv_vis95_build_verify - AssertionError: do...`<br>`1 failed, 25 passed in 12.59s` | только среда (Docker npipe); см. ниже |
| `python -m pytest tests/test_VIS08a.py -q -k "test_inv_vis95_build_verify"` (системный Python 3.13, pytest 8.4.2) | `1 passed, 25 deselected in 1.66s` | vis95 проходит вне venv — среда, не код |
| `tests/test_ENV01.py -q -k "ENV01E"` | `..`<br>`2 passed, 23 deselected in 1.26s` | белый список: 491 строка, блок VIS-30 — 13 rx |

### 5.1. Падения и их причины (VIS-208 → FAIL)

**`tests/test_AI_core_untouched.py -q`, короткий TEMP `C:\v30t`: 5 failed, 82 passed.** Без короткого TEMP было
11 failed, 76 passed: 6 падений — MAX_PATH (`shutil.Error: WinError 3` в `env37d/env56a/env60` на длинном TEMP
`site_out/v30t/pytest-of-Ivano/…`), лечатся коротким `C:\v30t` и к VIS-30 отношения не имеют.

Из оставшихся 5:
1. **`test_vis08a_pinned_layer_guards` — дефект каскада VIS-30 (реальный).**
   `['02: запись #100: source на дереве не совпадает с зарегистрированным VIS-08a (sha256)', '02: запись #33: …',
   '02: запись #99: …']`. 24 оригинала 02 восстановлены VIS-30 к базе `65f83cd`, но защита слоя VIS-08a
   (`_pinned_vis08a_layer_errors` / цикл в `test_vis08a_pinned_layer_guards` строка ~10445) не получила исключения
   VIS-30, в отличие от VIS-09c/09f/20/22 (`_vis30_overlap`). Правки test_AI_core_untouched кодером делались, но этот
   guard не пере-бейзлайнен; полный файл кодером не прогонялся.
2. **`test_neg_env43_pinned_detectors` — дефект каскада VIS-30 (реальный).**
   `md = next(_cell_id(c) for c …)` (строка ~7680) выбирает как «markdown-ячейку вне записи» clone **`vis30-02-t-c0`**
   (id теперь в head_nb); мутация даёт `02: lecture.ipynb: запись vis30-02-t-c0: source не совпадает с
   зарегистрированным VIS-30 (sha256)`, а тест ждёт общий хвост `(vis30-02-t-c0): source изменён вне чисел`.
   Выбор `md`/`code` должен исключать VIS-30-клоны (`INSERTED_CELL_IDS`/`PINNED_EDITS_VIS30['new']`), как он
   исключал записи ENV-43.
3. **`test_neg_env42b_pinned_detectors` — пересечение VIS-26-метки с ENV-42b (не из-за VIS-30).**
   `('05', '(c82d5e19276f): source не совпадает с зарегистрированным ENV-42b (sha256)', ['05: lecture.ipynb: ячейка 78
   (c82d5e19276f): source изменён вне чисел'])`. Ячейка 05/78 — markdown-тезис VIS-26 (`PINNED_EDITS_VIS26['marks']`),
   одновременно записанная ENV-42b; ветка `_notebook_errors` для VIS-26 (строка ~459–468) перехватывает её раньше
   `_pinned_rec` и даёт другое сообщение. Diff VIS-30 не меняет ни эту ветку, ни `_pinned_vis26_cell_rec`/
   `_vis26_state_errors`, ни тест — падение существовало на `dd16765`; полный AI_core тогда не прогонялся.
4. **`test_inv_4_generator_run_p4` — среда:** `П4: STOP: базовый генератор не воспроизводит закоммиченный CSV
   (окружение)` — не связано с VIS-30 (генератор/версии библиотек на хосте).
5. **`test_neg_8_p3_stub_and_socket_block_network` — среда:** дочерний `python -I` не читает `PYTHONUTF8`, сообщение
   `RuntimeError: kagglehub.dataset_download …` приходит в cp1251/кракозябрах, тест ищет UTF-8 подстроку; плюс
   `kagglehub` офлайн. К VIS-30 не относится.

**`tests/test_VIS27.py::test_vis198_projection_only_outputs_ten_cells` — дефект каскада VIS-30 (реальный).**
`AssertionError: ('l02', 82, 'ячейка вне 10 изменилась')` (`tests/test_VIS27.py:450`). Тест в этом месте сам изымает
23 клона VIS-30 из `cur` (`cur = {…, 'cells': [c for c in cur['cells'] if _cid(c) not in v30_new]}`) и zipper-сравнивает
с базой `7cf69d9`; поэтому индексы TARGETS в этой проверке обязаны остаться старыми **82/93/102/111/121**, а не
сдвинутыми +15 (99/110/119/128/140 — верно для тестов, читающих ноутбук напрямую). Сейчас i=82 (id
`iGIwYXzdEJtL`, VIS-27-цель) не попадает в `idxs` и валится на `assert b == h` (outputs с очищенным tqdm vs база).
Остальные 7 тестов VIS-27 зелёные.

**`tests/test_VIS08a.py`:** `test_inv_vis95_build_verify` падает в `.venv-tests` на
`docker inspect course-tests:latest: permission denied … npipe:////./pipe/dockerDesktopLinuxEngine`; тем же узлом
через системный Python (pytest 8.4.2) — **1 passed**. Среда, к VIS-30 не относится; 25 остальных тестов зелёные.

**`tests/test_VIS18.py`:** первая сессия — 1 failed (`test_vis158_diff_within_spec_and_required_paths`: дифф VIS-18 вне
§2.1: `['tests/test_VIS30.py']`) из-за моих **несохранённых** правок `tests/test_VIS30.py` (тест включает рабочее
дерево в дифф). Это не дефект VIS-30 и не дефект ре-бейзлайна.

### 5.2. Повтор `test_VIS18.py` после коммита тестера

После коммита тестера (этот коммит: `tests/test_VIS30.py`, `tests/README.md`, `reports/tester-VIS-30.md`) — на чистом дереве
(кроме чужих `docs/design/course-presentation.*`, исключённых самим тестом), TEMP=`site_out/v30t`:
`24 passed in 18.35s` (лог `site_out/vis30-logs/tester-vis18-postcommit2.log`). Промежуточный прогон с TEMP=`C:\v30t`
упал иначе (`дифф VIS-18 вне §2.1: ['tmpe0og9bn2', 'tmpxo9syobp']`): на этом хосте `tempfile.gettempdir()` для
`C:\v30t` откатывается в корень репозитория (`_get_default_tempdir` не может писать в `C:\v30t`), и временные каталоги
других тестов сессии попадают в untracked-фильтр VIS-18. С TEMP=`site_out/v30t` `gettempdir()` корректен — тест зелёный.
Это особенность среды/инфраструктуры тестов, не VIS-30.

## 6. Границы, неослабление, манифесты

- `git diff --name-only 2c9d773 HEAD` — 48 путей: 7 ноутбуков целевых лекций, `env/build.py`, `env/js/deck.js`,
  7 манифестов l01/l02/l03/l04/l05/l06/l16, ADR 0034/0047/0048/0049, `reports/coder-VIS-30.md`, `specs/VIS-30.md`,
  `tests/README.md`, `tests/allowlist_registry.py`, 22 тестовых файла, `tests/test_VIS30.py`,
  `tests/viz-figures-config.json` — всё ⊆ §10 спеки + ратификация `b189c01`; `FOREIGN`-файлы
  `docs/design/course-presentation.{md,docx,pdf}` в дифф не входят (они только в рабочем дереве как чужие).
- Замороженные пути (`course_viz`, `design`, `site`, `figures/runner.py`, `figures/build.py`, `research`,
  `docs/PROGRESS.md`, `IMPROVEMENT-BACKLOG.md`, `specs/VIS-19/20/22/25/26.md`) — дифф от `dd16765` пуст.
- Ноутбуки: изменены только 7 целевых лекций (дифф от `dd16765` — 7 файлов), 17 прочих и все практики — без изменений;
  в 02 — только 24 восстановления source + снятие меток, 22 only, 23 клона; в 01/16/03–06 — только `only` у 123 ячеек
  (проверено снятием `only` в копии: других отличий от `dd16765` — 0).
- Манифесты 7 лекций: diff каждого `figures/lNN/manifest.json` к `dd16765` — только `notebook_sha256`/`cache_key`
  (+ тайминги `interact`), `figures` списки и `interact` (без таймингов) байт-равны; `_verify_lesson == []` для всех 7;
  sha манифестов совпадают с отчётом кодера (напр. l02 `32a0e6ff…77b871`/`509f59ec…75ad52`, l01 `3485a46d…3b630`/
  `13dd0792…8ab073`, l06 `922b2099…e5305`/`0887eb97…1cd03`).
- Отчёт/превью/базовые фикстуры — дифф от `dd16765` пуст; sha отчёта/превью равны HEAD (см. §4).
- Реестр белого списка: `allowlist_registry.flatten()` = **491**, блок VIS-30 — **13 rx**, порядок
  `… VIS-26 → VIS-30 → VIS-18`; `test_ENV01E` — 2 passed.
- Неослабление: число `def test_` в каждом изменённом тест-файле не уменьшилось; число `assert` ни в одном файле не
  уменьшилось (в 15 файлах выросло, в остальных равно; `test_VIS30.py` — 90 assert); нормализации имён фигур нет —
  `figures` в манифестах 1:1, имена совпадают с `dd16765`. Мои правки `tests/test_VIS30.py` добавили 18 `assert`
  (90 → 108) и 0 удалили; детекторы сохранены.
- `_facts.adr_revision(47) == 23`, `(34) == 17`; ADR 0049 существует и содержит needles; ADR 0048 упоминает VIS-30;
  `tests/README.md` содержит раздел VIS-30 (исправлено 56/124 → 54/120).

## 7. Расхождения с брифом/отчётом кодера

1. Бриф: «16 — видимых 87, TOC 17» — фактически **видимых 85** (87 — всего ячеек: 85 видимых + 2 only), **TOC 11
   всего / 9 требуемых**; layouts 16 = 2/14/0/2. Остальные числа брифа совпали.
2. `tests/README.md` (кодер): «ENV-16 … по корпусу 56/124» — устаревшее (до VIS-30); фактически и в `test_ENV06`
   пины **54/120**; исправлено тестером.
3. Кодер заявил, что полный `test_AI_core_untouched.py` и `test_VIS07.py -k "not verify"` не перепрогонялись;
   `test_VIS27.py` в отчёте значится пере-бейзлайненным, но его проекционный тест `test_vis198` падает (§5.1).
   `test_VIS18.py` и прочие границы у кодера были зелёными на чистом дереве.
4. Отчёт кодера/бриф: «test_VIS08a — 25 passed, 1 failed (vis95)» — воспроизведено; vis95 проходит под системным
   Python (среда, npipe в `.venv-tests`), а не под venv.

## 8. Что не проверялось

- Docker-контур, перевыгонка фигур, полный набор тестов (вне лёгкого контура), `report_rebuild` (отчёт/превью проверены
  на байт-равенство HEAD и `preview_problems == []`).
- `site_build/` не пересобирался (его раздаёт 8765); сборка проверена в `site_out/vis30-tester-build` (rc 0).
- Человеческая приёмка визуала заказчиком (скриншоты — приложение к отчёту; машинные факты — §3).

## 9. Круг 2 — VIS-208 после FIX (`d5fe06a`)

FIX кодера `d5fe06a`: 3 файла (+89/−7) — `tests/test_AI_core_untouched.py`, `tests/test_VIS27.py`,
`reports/coder-VIS-30.md`; `env/`, ноутбуки, фигуры, манифесты, ADR между `e29f645` и `d5fe06a` не менялись
(`git diff --name-only e29f645 d5fe06a -- env figures "1. Дизайн и анализ экспериментов" design site course_viz` пуст).
Дифф просмотрен: assert в `test_AI_core_untouched.py` 1059 → **1060**, `test_VIS27.py` 159 → 159; число `def test_`
не изменилось (87 и 8); ослаблений/пропусков нет.

- **test_vis08a_pinned_layer_guards:** мутант `restore_deleted` теперь вставляет удалённую `#41` на её **базовую
  позицию 41** (`kept[41]` после изъятия `INSERTED_CELL_IDS`), а не по raw-индексу 61, сдвинутому 23 клонами.
  **Уточнение диагноза круга 1:** сама защита `_pinned_vis08a_layer_errors(base)` была зелёной; падал этот же guard-тест
  на мутанте (вставка не на базовую позицию → список ошибок был про `#100/#33/#99` вместо ожидаемого «удалена
  записью VIS-08a…»). Проверки мутантов и сообщений в тесте не ослаблены (требуются те же хвосты).
- **test_neg_env43_pinned_detectors:** выбор `md`/`code` «вне записи» исключает id клонов VIS-30 (`v30_new`);
  мутация не-клона снова проверяет общий хвост `(cid): source изменён вне чисел`; поведение VIS-30-слоя на клонах
  по-прежнему держат `test_AI_core_untouched` VIS-30-детекторы и `test_VIS30.py`.
- **test_vis198_projection_only_outputs_ten_cells (test_VIS27):** в этой проверке (zip с `7cf69d9` после изъятия
  клонов) для l02 берутся старые ключи `82/93/102/111/121`, значения — из сдвинутых `TARGETS` (в остальных VIS27-узлах
  остаются новые `99/110/119/128/140`); `changed`-сверка исключает VIS-25-new (`only:true`) и VIS-30-оригиналы, при этом
  для VIS-25-new внутри цикла сохранены явные assert'ы: source == база, `metadata.slideshow.only is True`, metadata
  после снятия `only` == база, прочие ключи == база; для v30-оригиналов — source sha VIS-30 и `slideshow is None`.
  Итого «изменения вне 10» по-прежнему ровно `idxs | extra`.
- **test_neg_env42b_pinned_detectors:** для предсуществующего пересечения VIS-26-метки 05/78 (`c82d5e19276f`) с записью
  ENV-42b ожидания приведены к фактическим хвостам ветки VIS-26 (по одному на мутацию), при этом по-прежнему требуется
  ровно одна ошибка с указанным хвостом; ветка VIS-26 не менялась. Это не VIS-30-регрессия (падало и на `dd16765`).

**Повторные прогоны (нативно, `.venv-tests`, `TEMP=site_out/v30t` для целевых; для полного AI_core — `C:\v30t`,
как в круге 1; логи `site_out/vis30-logs/tester-r2-*.log`):**

| Команда | Дословные последние строки | Итог |
|---|---|---|
| `tests/test_AI_core_untouched.py -q -k "vis08a_pinned_layer_guards or env43_pinned or env42b_pinned or vis30"` | `.....`<br>`5 passed, 82 deselected in 47.71s` | все 4 причины круга 1 зелёные |
| `tests/test_VIS27.py -q` | `........`<br>`8 passed in 10.14s` | зелёный |
| `tests/test_VIS30.py -q` | `.......`<br>`7 passed in 12.24s` | зелёный |
| `tests/test_AI_core_untouched.py -q` (полный, TEMP `C:\v30t`) | `FAILED tests/test_AI_core_untouched.py::test_inv_4_generator_run_p4`<br>`FAILED tests/test_AI_core_untouched.py::test_neg_8_p3_stub_and_socket_block_network`<br>`2 failed, 85 passed in 241.59s (0:04:01)` | **85 passed / 2 failed — только среда** (генератор П4 не воспроизводит CSV в окружении; cp1251-вывод `python -I` vs UTF-8 ожидание), к VIS-30 не относятся; VIS-30-перекрытых падений нет |

**Вердикт круга 2: VIS-208 — PASS** (VIS-205/206/207 — PASS без изменений: реализация/ноутбуки/данные между
`b189c01` и `d5fe06a` не менялись; повторный `test_VIS30.py` — 7 passed). Оставшиеся 2 падения полного AI_core —
известные средовые (зафиксированы ещё в круге 1), не инварианты VIS-30. Итоговый PASS/FAIL — за ревьюером.
