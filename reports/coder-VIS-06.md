# Отчёт кодера — VIS-06: пилот фигур 06/07/09 (превью, попилотная база и храповик; без правки TOOL_FILES)

**Задача:** VIS-06 (спека `specs/VIS-06.md`; ветка `autonomous-merged`; база границ `cdd2e89` — закрывающий
коммит VIS-05, старт `ea5647b` — коммит спеки VIS-06). **Статус:** реализовано в границах спеки Т.1–Т.7.
`figures/**` (включая `TOOL_FILES` и `figures/<slug>/`), ноутбуки, `design/**`, `env/**`, `site/**`,
`tests/test_VIZ_figures.py`, `tests/test_VIS01.py`, `tests/test_VIS02b.py`, конфиг/корпусная база VIS-05,
бэклог и `docs/PROGRESS.md` не менялись. Перевыгонка не запускалась. Коммит один, сообщение:
`VIS-06: пилот фигур 06/07/09 — превью figures/viz/preview.html (генератор stdlib), попилотная база и храповик, tests/test_VIS06.py (VIS-17, VIS-18, VIS-50…VIS-54)`.

## Что сделано по пунктам спеки

### Т.1. Никакой правки `TOOL_FILES` и перевыгонки

`figures/build.py::TOOL_FILES` (9 файлов: `figures/runner.py`, `figures/restyle.py`, `figures/palette.py`,
`figures/rc/matplotlibrc`, `figures/style/dark.mplstyle`, `figures/heavy.json`, `figures/interact.json`,
`figures/timeouts.json`, `tests/exec_helpers.py`) не менялся; `figures/<slug>/` не менялись. Проверено кодом:
`_env_hashes(занятие)[2]` совпадает с `tool_sha256` всех 24 манифестов (тест VIS-50), `tool_sha256` пилотных
l06/l07/l09 — в VIS-17. Перевыгонка/`--force` не запускались; `--verify` для трёх слагов — тест VIS-17
(в контейнере без docker — skip, как test_ENV28/test_VIS02b).

### Т.2. Попилотная база `tests/fixtures/viz-figures-pilot-baseline.json`

Фикстура собрана каноническим детектором VIS-05 (`tests/test_VIZ_figures.py::load_report`,
`foreign_colors_in_text`), не руками; числа — из `reports/viz-figures.json`:

| слаг | static_figures | static_svg | interact_sets | interact_svg_pairs | kegel | чужие static | чужие interact | aspect≠D3 static | aspect≠D3 interact | дубли | абзац |
|---|---|---|---|---|---|---|---|---|---|---|---|
| l06 | 7 | 7 | 2 | 21 | 0 | 2 | 0 | 5 | 21 | 0 | 0 |
| l07 | 5 | 5 | 2 | 21 | 0 | 1 | 0 | 4 | 21 | 0 | 0 |
| l09 | 7 | 6 | 2 | 6 | 0 | 1 | 0 | 6 | 6 | 0 | 0 |
| **пилот Σ** | **19** | **18** | **6** | **48** | **0** | **4** | **0** | **15** | **48** | **0** | **0** |

l09: 1 PNG-heavy (7 static_figures − 6 static_svg), в манифесте — `TwqqpRb125sI` (пара PNG). Вне D3 —
15 статичных + 48 interact; 4 статичные уже на D3. `kegel_violations` (static+interact) = 0/0/0,
`missing_paragraph` = 0/0/0, `foreign_color_interact` = 0/0/0.

Документ «честных» чужих цветов — `foreign_color_exceptions` (4 статичные фигуры; `hexes` получены
каноническим детектором по паре light/dark, причина — в `reason`):

| слаг | cell | hexes | почему не сводится к 4 ролям D4 без правки ноутбука |
|---|---|---|---|
| l06 | `QliO3mPOXe0v` | `#dd8452` | заливка зоны «ниже точки безубыточности» (`0 < эффект < break_even`) у плотности априорного эффекта: цвет — единственный канал различения трёх зон |
| l06 | `Gc_niXtqCy2M` | 238 hex (RdBu) + `#edb120` | дивергентный colormap `RdBu` у heatmap (шкала значений, не серия) и маркер-звезда `#EDB120` «лучшая точка» |
| l07 | `34777e7daf50` | `#dd8452` | пятая роль `ORANGE` — вертикальная линия «Средний модуль значимых» |
| l09 | `T2ArvFTq1WZA` | `#8172b3` | пятая spending-кривая (`SPENDING` × `[BLUE, RED, GREEN, GRAY, '#8172B3']`) |

Множество hex по каждому слагу совпадает с `lessons[slug].foreign_colors` отчёта (l06 — 239: 1 + 238;
l07 — 1; l09 — 1); число документированных фигур = `foreign_color_figures` (2/1/1). Схема фикстуры:
`schema`, `after: "VIS-02b"`, `pilot_slugs`, `lessons` (7 ключей-критериев + 4 счётчика на слаг),
`foreign_color_exceptions` (`{slug, cell, reason, hexes}`).

### Т.3. Палитра — «честные» отчёты, без сокрытия

`reports/viz-figures.json` не правился: нативный пересчёт `build_report()` дал байт-равный текст
(`report_json(first) == REPORT_PATH`, 20126 символов; повторный прогон — тоже равен), артефакт в коммит не
входит. `allowed_extra_colors` пуст (не трогали). Чужие цвета пилота остаются в отчёте (l06=2, l07=1,
l09=1). VIS-53 сверяет множество hex отчёта с документом в обе стороны; новый чужой цвет, забытый/лишний
цвет в документе, пропавшая запись или несуществующий `cell` — красный.

### Т.4. Просмотровый макет `figures/viz/preview.html`

`figures/viz/build_preview.py` (stdlib: `html`, `json`, `re`, `struct`, `pathlib`) детерминированно собирает
`figures/viz/preview.html`: 3 секции (l06/l07/l09) по манифестам, 19 пар light/dark статичных фигур
(18 SVG-пар + PNG-пара l09 `TwqqpRb125sI`), подписи `слаг · cell · aspect` (`aspect` = `viewBox_w/viewBox_h`
для SVG, IHDR `w/h` для PNG), `<img src="../l06/<cell>-light.svg">` и `-dark.svg`; без внешних URL, без JS,
без инлайна SVG; вес **7211 байт**. Два прогона дали одинаковый sha256
`1b0062bea77b9c09ae611c9f3ffb0dbde09fd6281717015e3026ae45f03770c8`; тест VIS-51 сверяет `preview.html`
с выводом генератора. В `figures/viz/` нет `manifest.json` и `interact/` (VIS-52), глоб
`figures/*/manifest.json` = 24. Пара PNG-heavy включена по открытому вопросу 2 спеки (решение кодера:
включать, важен набор SVG-фигур; PNG-пара — та же фигура пилота).

### Т.5. Пересборка отчёта и регресс

Нативно пересчёт `reports/viz-figures.json` байт-равен (см. Т.3); slow-пересборка
`tests/test_VIZ_figures.py -m slow` — за тестером (не запускалась). Регресс в целевом Docker-прогоне:
`test_VIZ_figures.py`, `test_VIS02b.py`, `test_VIS01.py`, `test_ENV01.py`, `test_ENV45.py`, `test_ENV58.py`,
`test_VIS06.py` — зелёные (см. «Проверки»).

### Т.6. Инварианты VIS-17, VIS-18, VIS-50…VIS-54 (`tests/test_VIS06.py`)

- **VIS-17** — `pilot_freshness_problems`: 3 пилотных манифеста: `slug`, `tool_sha256 == _env_hashes(занятие)[2]`,
  `notebook_sha256 == _env_hashes()[0] == sha256(ноутбука)` (ENV-1), `requirements_sha256 == _env_hashes()[1] ==
  sha256(tests/requirements-tests.txt)`, `cache_key = _cache_key(хеши, docker_image_id)`, `_manifest_ok`
  (файлы фигур/кадров на месте); детектор подмены tool/notebook/requirements sha256, `cache_key` и пропажи
  манифеста. Отдельный параметризованный тест — `build.py --verify` для l06/l07/l09 (без docker — skip).
- **VIS-18** — `pilot_ratchet_problems`: по каждому из l06/l07/l09 и всем 5 критериям (7 ключей: кегль;
  чужие static/interact; aspect static/interact; дубли; абзац) отчёт ≤ базы; сейчас равенство. Детектор:
  рост в отчёте или занижение базы → красный, падение — зелёный.
- **VIS-50** — `TOOL_FILES` = 9 путей; в диффе задачи нет `TOOL_FILES` и `figures/(l\d\d|p\d)/`;
  `tool_sha256` всех 24 манифестов = `_env_hashes(занятие)[2]`. Детектор: на копии дерева изменённый байт
  `figures/runner.py` меняет `_env_hashes(занятие)[2]` (и без изменения хеш равен боевому); детектор
  списков — каждый `TOOL_FILES` и файл фигур/манифеста запрещён.
- **VIS-51** — `preview_problems`: `preview.html` существует; `<img>` = ровно пары light/dark всех 19 фигур
  пилота; каждый `src` относительный, без схемы/`//`/абсолютного пути, разрешается в существующий файл;
  внешних `http(s)://`, `<script>` и лишних картинок нет. Тест детерминизма генератора: `render()` дважды
  равен и совпадает с файлом. Детектор: пропавшая пара, внешний URL, лишняя картинка, `<script>`.
- **VIS-52** — `viz_dir_problems`: в `figures/viz/` нет `manifest.json` и `interact/`; glob
  `figures/*/manifest.json` = 24, `tests/test_VIS01.py::MANIFESTS` = 24 (без `viz`). Детектор: синтетика с
  `manifest.json`/`interact/` в `figures/viz/` → нарушение, глоб без фильтра видит лишний манифест.
- **VIS-53** — `foreign_color_problems` + `exception_cell_problems`: множество чужих hex отчёта по 3 слагам
  == документированному (по слагу и hex), число документированных фигур == `foreign_color_figures`,
  каждая запись — существующая SVG-фигура манифеста, hex в нижнем регистре `#rrggbb`, `reason` непуст.
  Детектор: новый чужой hex в отчёте, лишний/заменённый/удалённый hex в документе, пропавшая запись.
- **VIS-54** — `BASE = cdd2e89`, `START = ea5647b`, `INHERITED_PATHS` (7 путей `BASE..START`:
  `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`, `reports/reviewer-VIS-05.md`, `reports/tester-VIS-05.md`,
  `specs/VIS-06.md`, `tests/test_ENV01.py`, `tests/test_VIZ_figures.py`); дифф `START..<закрывающий>` ⊆
  разрешённых путей, запрещённых нет; полный `BASE..<закрывающий>` = inherited ∪ task; закрывающий коммит —
  первый после `START`, добавивший `tests/test_VIS06.py` (заморозка конца). Детекторы: списки,
  синтетическая история (base → спека → задача → позже), заморозка закрывающим коммитом, учёт унаследованных
  путей.

`tests/test_ENV01.py::ALLOWED_RX`: добавлены строки VIS-06 из спеки (`^tests/test_VIS06\.py$`,
`^tests/fixtures/viz-figures-pilot-baseline\.json$`, `^reports/(coder|tester|reviewer)-VIS-06\.md$`,
`^reports/cycles/VIS-06-.*\.json$`; `^specs/VIS-06\.md$` уже была; `figures/viz/*` покрыт `^figures/`);
`tests/README.md`: строка `tests/test_VIS06.py` + раздел «Пилот фигур 06/07/09 (VIS-06)».

### Т.7. Учётные файлы

`docs/PROGRESS.md`, `IMPROVEMENT-BACKLOG.md`, ADR — не трогались (форман / VIS-06 ADR не требует).

## Проверки (дословные последние строки)

1. **Нативный генератор превью** (`$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe figures\viz\build_preview.py`,
   два прогона подряд):

```
figures/viz/preview.html: 7211 байт, 19 пар light/dark
figures/viz/preview.html: 7211 байт, 19 пар light/dark
same=True sha=1B0062BEA77B9C09AE611C9F3FFB0DBDE09FD6281717015E3026AE45F03770C8
```

2. **Нативная сверка отчёта VIS-05** (без записи; `build_report()` из `tests/test_VIZ_figures.py`):

```
byte_equal True chars 20126
two_runs_equal True
```

   `reports/viz-figures.json` не изменён и в коммит не входит.

3. **Нативный генератор токенов** (`design\build_tokens.py --check`):

```
design/tokens.json: OK
tokens rc=0
```

4. **Нативная сборка сайта** (`site\build_site.py`, до Docker-прогона, не одновременно):

```
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 510
site rc=0
```

5. **Целевой Docker-прогон** (команда задания; `course-tests:latest`, `-m "not slow"`, `-p no:cacheprovider`,
   `-rfEs`):

```
SKIPPED [3] tests/test_VIS06.py:181: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [1] tests/test_VIS02b.py:657: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [3] tests/test_ENV26.py:371: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
134 passed, 7 skipped, 25 deselected in 351.57s (0:05:51)
```

   25 deselected — slow-тесты VIS-05 (24 параметризованных по слагам + пересборка отчёта).

6. **Утечки `http.server 8010`:** не обнаружено (`Get-CimInstance Win32_Process`, фильтр по `CommandLine`;
   на 8765 работает чужой сервер — не трогался).

7. **Границы:** `git status --short` — только разрешённые спекой пути (см. «Файлы и строки»); `TOOL_FILES`,
   `figures/<slug>/`, ноутбуки, `design/**`, `env/**`, `site/**`, ADR, `tests/test_VIZ_figures.py`,
   `tests/test_VIS01.py`, `tests/test_VIS02b.py`, `tests/viz-figures-config.json`,
   `tests/fixtures/viz-figures-baseline.json`, бэклог/PROGRESS не менялись; `reports/viz-figures.json` не
   изменился (пересборка байт-равна).

## Файлы и строки

| Файл | +/− |
|---|---|
| `figures/viz/build_preview.py` | новый, 126 строк (генератор превью, stdlib) |
| `figures/viz/preview.html` | новый, 165 строк, 7211 байт (генерируется) |
| `tests/fixtures/viz-figures-pilot-baseline.json` | новый, 321 строка (база VIS-18 + 4 исключения чужих цветов) |
| `tests/test_VIS06.py` | новый, 780 строк (VIS-17, VIS-18, VIS-50…VIS-54 + детекторы) |
| `tests/README.md` | +17 / −0 (строка `test_VIS06.py` + раздел «Пилот фигур 06/07/09 (VIS-06)») |
| `tests/test_ENV01.py` | +6 / −1 (`ALLOWED_RX`: строки VIS-06 + комментарий) |
| `reports/coder-VIS-06.md` | этот отчёт |

## Расхождения со спекой

1. **Формат попилотной базы (открытый вопрос 1).** Спека оставила формат кодеру. Фикстура:
   `{schema, after, pilot_slugs, lessons: {slug: {7 ключей-критериев + 4 счётчика}}, foreign_color_exceptions:
   [{slug, cell, reason, hexes}]}`. Храповик VIS-18 идёт по 5 критериям через 7 ключей (пары static/interact
   разведены — так же, как в `violations` VIS-16); счётчики фигур/кадров лежат в базе для протокола (Ф.1) и
   в храповик не входят.
2. **Hex-список RdBu.** В документе у `l06/Gc_niXtqCy2M` перечислены все 238 шагов `RdBu` + `#edb120`
   (множество hex отчёта, VIS-53 сверяет по hex); это делает фикстуру на 321 строку. Сжатие RdBu в
   «диапазон» нарушило бы VIS-53 «по слагу и hex».
3. **PNG-heavy в превью (открытый вопрос 2).** Пара PNG включена (19 пар: 18 SVG + 1 PNG); VIS-51 проверяет
   пары по всем `figures` трёх манифестов, так что «ровно пилот» = 38 файлов.
4. **`--force`/`--verify`.** Перевыгонка не запускалась (Т.1: не обязательна); `--verify` для l06/l07/l09
   в контейнере без docker пропускается (3 skip), на хосте с docker его выполнит тестер/ревьюер.
5. **`reports/viz-figures.json`.** Нативная пересборка байт-равна, файл не входит в коммит; slow-пересборка
   в Docker — за тестером (по регламенту slow-набор гоняется по одному тесту, не одновременно с нативными
   сборками).
6. **`figures/viz/preview.html` в `ALLOWED_RX` VIS-54.** Под `^figures/` в ENV-01E, но в собственном
   `FORBIDDEN_RX` VIS-06 `^figures/(l\d\d|p\d)/` и `^figures/viz/(?!build_preview\.py$|preview\.html$)`
   не задевают разрешённые два файла `figures/viz/`; `TOOL_FILES` в них попадают явно.
