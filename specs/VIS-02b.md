> **Отменено ADR 0061** (P1-06: презентационный слой удалён).

# VIS-02b: перевыгонка фигур под шрифт A (Inter + JetBrains Mono) и перевод `restyle*` на токены

## Зачем
VIS-02 поставила шрифтовую пару A (Inter + JetBrains Mono, ADR 0047 D2) в страницу, код и plotly,
но **физически** фигуры matplotlib всё ещё набраны seaborn-стеком `Arial, DejaVu Sans, Liberation Sans…`
(DejaVu — фактический шрифт раскладки, ADR 0047 §Контекст, ревизия 7, решение 6). Файлы, которые
задают шрифт фигур (`figures/runner.py` SETUP_TEMPLATE, `figures/rc/matplotlibrc`) и палитру перекраски
(`figures/restyle.py`) входят в `TOOL_FILES` (`figures/build.py:37-46`) и хешируются в `tool_sha256`
24 манифестов; их правка делает все 24 манифеста STALE. Поэтому VIS-01/VIS-02 сознательно их не трогали
(VIS-23: «пайплайн фигур не затронут», база `cb98712`). Эта задача — **перевыгонка 24 манифестов** под
шрифт A (≈3–4 ч прогонов, блоками, манифесты переклеиваются один раз — ADR 0047 D7, ENV-21 п. 7) и
одновременный перевод `figures/restyle.py`/`figures/restyle_gif.py` на `figures/palette.py` с
`TOOL_FILES += figures/palette.py` — как только палитра инструмента попадёт в хеш, правка токенов снова
означает перевыгонку (ADR 0047 D1, D7.2).

## Статус и зависимости
- **Статус:** todo → in progress. **Зависит от** VIS-02 (закрыт 2026-12-18, ревью PASS), ADR 0047
  (утверждён 2026-12-18, ревизия 7: D2 = A, D3 подтверждён, D7 — порядок перевыгонки).
- **База границ диффа:** `fcf9046` (закрывающий коммит VIS-02, ревью PASS). Дифф задачи замораживается
  закрывающим коммитом VIS-02b (как VIS-02 замораживал `a550ae1..<close>`). База содержимого фигур
  для сверки «геометрия не изменилась» — `cb98712` (манифесты/фигуры на этой ревизии).
- **ADR 0047 не правится** (утверждён); VIS-22 (`tests/test_VIS01.py`) не трогается.

## Границы
**Входит (VIS-02b):**
1. `figures/runner.py` — `SETUP_TEMPLATE`: регистрация `font_manager.addfont` для `figures/fonts/*.ttf`,
   `font.family`/`font.sans-serif` = Inter (и моноширинный резолв `JetBrains Mono`), механизм кегля
   (типоразмеры D3, правило `pt ≥ 13 × viewBox_width_pt / 900`). `svg.fonttype: none` сохраняется.
2. `figures/rc/matplotlibrc` — если шрифтовой дефолт/кегль удобнее задать здесь (`MPLCONFIGDIR` ставит
   `runner.py:1308`; файл применяется к обеим темам). Сейчас в нём только `svg.hashsalt` и
   `svg.fonttype: none` (9 строк) — обе строки обязаны остаться без изменений.
3. `figures/style/dark.mplstyle` и `figures/style/light.mplstyle` — только если нужна правка кегля/шрифта;
   `dark.mplstyle` в `TOOL_FILES` (build.py:41), `light.mplstyle` — **не** в `TOOL_FILES` (Ф.1).
4. `figures/restyle.py`, `figures/restyle_gif.py` — перевод литералов палитры на `figures/palette.py`.
5. `figures/build.py` — ровно одна правка `TOOL_FILES += figures/palette.py` (Ф.1).
6. `figures/<slug>/manifest.json`, `figures/<slug>/*.{svg,png}`, `figures/<slug>/interact/*`,
   `figures/<slug>/run-outputs.json` — 24 занятия, полная перевыгонка (Ф.6).
7. `tests/test_VIS01.py` — ре-бейзлайнинг VIS-2 (снятие исключений `restyle*.py`) и VIS-23а/б
   (манифесты больше не байт-равны `cb98712`; новая формулировка «свежие хеши согласованы») (Ф.12, Ф.13).
8. `tests/test_ENV46.py` — ENV-94: константы `DARK_BG`/`DARK_TEXT` читаются атрибутами модуля вместо
   `ast.literal_eval` (Ф.11); инвариант ENV-94 сохраняется.
9. `tests/test_VIS02b.py` (новый) — инварианты VIS-6, VIS-38…VIS-44, границы.
10. `tests/README.md` (строка про `test_VIS02b.py`), `tests/test_ENV01.py` (`ALLOWED_RX`).
11. `specs/VIS-02b.md`, отчёты `reports/{coder,tester,reviewer}-VIS-02b.md`,
    `reports/cycles/VIS-02b-*.json`.
12. `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md` — только форман (учётные файлы DoD).

**Не входит (VIS-02b; тело граничного теста — в `tests/test_VIS02b.py`):**
- Ноутбуки `*.ipynb` (все 24) — перевыгонка не перевыполняет ноутбуки и не пишет outputs в `.ipynb`
  (ENV-1; Ф.6). Ядра 03/07/12/15 и П1–П2.
- `figures/palette.py` (генерируется `design/build_tokens.py`, «руками не править» — VIS-01); только
  включается в `TOOL_FILES` через `figures/build.py`.
- `figures/fonts/*` (6 TTF + лицензии + `fonts.json` — уже в VIS-02), `figures/fix_dark_svg.py`
  (уже читает `palette.py`), `figures/heavy.json`, `figures/interact.json`, `figures/timeouts.json`,
  `tests/exec_helpers.py`, `figures/<slug>/numbers.md` (реестр чисел ENV-09a — от шрифта не зависит).
- `env/**` (вендоринг/`@font-face`/plotly — VIS-02), `design/**` (токены/генератор), `site/**`,
  `docs/decisions/**` (ADR 0047 утверждён), `env/build.py`, `env/*.html`.
- `tests/test_ENV28.py`, `tests/test_V8.py`, `tests/test_ENV34e_b.py`, `tests/test_ENV56b.py` — не меняются
  (обоснование в Ф.10).

**Разрешённые пути изменений** (тело граничного теста VIS-02b): `figures/runner.py`,
`figures/rc/matplotlibrc`, `figures/style/dark.mplstyle`, `figures/style/light.mplstyle`,
`figures/restyle.py`, `figures/restyle_gif.py`, `figures/build.py`,
`figures/(l\d\d|p\d)/manifest\.json$`, `figures/(l\d\d|p\d)/.*\.(svg|png)$`,
`figures/(l\d\d|p\d)/interact/`, `figures/(l\d\d|p\d)/run-outputs\.json$`,
`tests/test_VIS01.py`, `tests/test_ENV46.py`, `tests/test_VIS02b.py`, `tests/README.md`,
`tests/test_ENV01.py`, `specs/VIS-02b.md`, `reports/(coder|tester|reviewer)-VIS-02b\.md`,
`reports/cycles/VIS-02b-.*\.json`; `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md` — только форман.

Точные строки `ALLOWED_RX` для `tests/test_ENV01.py` (кодер добавляет; `^figures/`,
`^tests/test_VIS01\.py$`, `^tests/test_ENV46\.py$`, `^tests/README\.md$` уже есть — Ф.11):
```python
# VIS-02b (перевыгонка фигур под шрифт A + перевод restyle* на palette.py): фигурная часть шрифта и
# палитры, TOOL_FILES += palette.py, переклей 24 манифестов. figures/ покрыт строкой `^figures/` выше;
# tests/test_VIS01.py, tests/test_ENV46.py, tests/README.md — строками выше.
r"^specs/VIS-02b\.md$",
r"^tests/test_VIS02b\.py$",
r"^reports/(coder|tester|reviewer)-VIS-02b\.md$",
r"^reports/cycles/VIS-02b-.*\.json$",
```

## Факты разведки (числа — из кода/файлов, с указанием места)
- **Ф.1 `TOOL_FILES`** (`figures/build.py:37-46`): `figures/runner.py`, `figures/restyle.py`,
  `figures/rc/matplotlibrc`, `figures/style/dark.mplstyle`, `figures/heavy.json`,
  `figures/interact.json`, `figures/timeouts.json`, `tests/exec_helpers.py`.
  **Не** в `TOOL_FILES`: `figures/fonts/`, `figures/palette.py`, `figures/style/light.mplstyle`,
  `figures/fix_dark_svg.py`, `figures/restyle_gif.py`, `env/**`. Проверено: `dark.mplstyle` — да (стр. 41),
  `light.mplstyle` — нет.
- **Ф.2 Хеш инструмента** (`figures/build.py:119-128`): `_env_hashes(занятие) = (sha256(ноутбук),
  sha256(requirements-tests.txt), tool)`; `tool` = sha256 по `rel\0sha256(файл)\n` для каждого
  `TOOL_FILES`. `_cache_key` (стр. 131-132) дополнительно включает `docker_id`. Значит `TOOL_FILES +=
  palette.py` меняет `tool_sha256` → все 24 манифеста STALE до перевыгонки.
- **Ф.3 Docker** (`figures/build.py:35` `DOCKER_IMAGE = "course-tests:latest"`; `main()` стр. 516-542
  запускает `docker run --rm -v <repo>:/work course-tests:latest python /work/figures/runner.py
  --lesson <slug> --nb-sha … --tool-sha … --docker-id … --out …`; для семинаров `--network none` +
  офлайн-кеш kagglehub). В сессии docker доступен: `Docker version 29.9.2`, образ
  `course-tests:latest` присутствует (проверено `docker images`).
- **Ф.4 Шрифт/кегль сейчас НЕ заданы.** `SETUP_TEMPLATE` (`figures/runner.py:94-191`) содержит только
  `svg.hashsalt`, `close_figures=False`, перехват `plt.show` и захват фигур — **нет** `font.family`,
  `figure.figsize`, `font.size`. `figures/rc/matplotlibrc` (9 строк) — только `svg.hashsalt: env09-pilot`
  и `svg.fonttype: none`. Регистрация шрифта и кегль — чистый лист для VIS-02b.
- **Ф.5 Как SETUP_TEMPLATE попадает в ноутбук:** `_setup_source` (runner.py:1040-1051) строит source
  setup-ячейки из `SETUP_TEMPLATE`; `_run_cells` (runner.py:1054-1072) ставит её **первой** code-ячейкой
  копии (`cells = [setup]`). Исполняется через `tests/exec_helpers.execute_notebook` (runner.py:1365-1369)
  в копии папки занятия. Значит `rcParams`/`font_manager` из SETUP_TEMPLATE действуют на весь ноутбук,
  пока ячейка сама их не переопределит (ноутбуки вызывают `sns.set_theme(..., font_scale=1.1)` — см. Ф.8).
- **Ф.6 Перевыгонка НЕ трогает ноутбуки.** `build.py` читает `.ipynb` только на чтение (`_nb_path`,
  `json.loads`); `runner.py:1318-1321` исполняет **копию** папки (`shutil.copytree(lesson, lesson_copy)`)
  и пишет только в `out = figures/<slug>/`: `manifest.json`, `run-outputs.json` (стр. 1470-1489),
  `<cell>-light/dark.{svg,png}` и `interact/`. Запись outputs в сам `.ipynb` — отдельный шаг ADR 0036
  D6.4, в `build.py`/`runner.py` его нет. Поэтому `notebook_sha256` манифестов не меняется, `.ipynb`
  байт-равны базе (ENV-1 зелёный). Меняются ровно: `manifest.json`, `*.{svg,png}`, `interact/*`,
  `run-outputs.json` (24 занятия; `figures/<slug>/run-outputs.json` есть у всех 24 — glob).
- **Ф.7 Структура манифеста** (`figures/l06/manifest.json`): `slug`, `lesson`, `notebook_sha256`,
  `requirements_sha256`, `tool_sha256`, `docker_image_id`, `figures[]` (cell, light/dark, sha256),
  `interact[]`, `cache_key`. После перевыгонки переписываются `tool_sha256`, `docker_image_id`,
  `cache_key` и все sha256 файлов фигур/кадров.
- **Ф.8 Кегль существующих SVG — ниже порога VIS-6.** Пример `figures/l06/b11-weekly-light.svg`:
  `viewBox="0 0 921.94625 272.950819"`, `font-family: 'Arial', 'DejaVu Sans', 'Liberation Sans',
  'Bitstream Vera Sans', sans-serif`, наибольший `font-size: 13.2px` (оси/заголовок), тики `12.1px`.
  `13.2 × 900 / 921.94625 = 12.88 px < 13` — VIS-6 красный до перевыгонки (ровно как предупреждает
  VIS-02 §VIS-6). Смена семейства DejaVu→Inter меняет метрики глифов, но **не** число `font-size`;
  для зелёного VIS-6 перевыгонка обязана поднять кегль (правило D3, см. Т.2).
- **Ф.9 Палитра** (`figures/palette.py`): `DARK_TEXT #e8eaed`, `DARK_MUTED #9aa3af`, `DARK_BORDER
  #2b313a`, `DARK_PLATE #181c22`, `DARK_BG #111418`, `THEME_TEXT #262626`,
  `LIGHT_FILLS ("#ffffff","#f8f8f8","#f0f0f0","#eaeaea")`. `restyle.py` держит собственные литералы
  `DARK_TEXT/DARK_MUTED/DARK_BORDER/DARK_PLATE` (стр. 26-29) + `_TOL` (36) и `"black"` (детектор
  ахроматики в `_is_black` стр. 55-56, `_recolor_black_edges`); `restyle_gif.py` — `DARK_TEXT/DARK_BG`
  (стр. 32-33) + числовые пороги алгоритма (`NEUTRAL_CHROMA` и т.д. — не цвета, не трогаются).
- **Ф.10 Тесты, которые НЕ ре-бейзлайнятся:** `tests/test_ENV28.py` — проверяет sha256 dark в манифесте
  == sha256 файлов и `build.py --verify` (docker, 24 skip без docker); после перевыгонки оба свойства
  верны без правок теста. `tests/test_ENV34e_b.py`/`test_ENV56b.py` сверяют `env/manifest.json`
  (число слайдов бандла среды) — фигуры на слайды не влияют; `figures/…/manifest.json` в этих тестах —
  путь внутри экспорта, а не `figures/<slug>/manifest.json`. Ре-бейзлайна не требуют.
- **Ф.11 `test_ENV46.py` ENV-94** (стр. 159-171): `ast.parse(TOOL)` + `ast.literal_eval` собирает
  `DARK_*` из `restyle_gif.py` и сверяет с `--bg`/`--text` app.css. После перевода `restyle_gif.py` на
  `palette.py` литералов `DARK_*` в файле не останется → тест переводится на атрибуты модуля
  (`_tool().DARK_BG`, `_tool().DARK_TEXT`), детектор-отрицание сохраняется (ENV-94: `restyle_gif(исходник)
  == -dark.gif` и палитра == токенам). `tests/test_ENV01.py::ALLOWED_RX`: `^figures/` (стр. 477),
  `^tests/test_ENV46.py$` (528), `^tests/test_VIS01.py$` (942), `^tests/README.md$` (572) уже есть;
  для VIS-02b не хватает только четырёх строк §Границы (`^specs/VIS-02b\.md$` и остальных трёх).
- **Ф.12 VIS-2 в `tests/test_VIS01.py`:** `VIS2_FILE_EXCEPTIONS = frozenset({restyle.py, restyle_gif.py})`
  (стр. 78); `_py_literals` разрешает детекторы ахроматики **только** для `figures/fix_dark_svg.py`
  (`_NAMED`, `#000000` в `is_role_dark`, стр. 330-347); `vis2_problems` требует «ровно два» (стр. 394-395).
  После перевода на `palette.py` множество файлов с литералами должно стать пустым, а `"black"` в
  `restyle.py` (`_is_black`/`_recolor_black_edges`) — детектор ахроматики данных (как `#000000` в
  `fix_dark_svg.is_role_dark`), его надо добавить в разрешённые `_py_literals`.
- **Ф.13 VIS-23а/б в `tests/test_VIS01.py`** — HEAD-состояние, устаревают после VIS-02b:
  `test_inv_5_vis23a_manifests_untouched_and_tool_sha` (стр. 711-728, «24 манифеста байт-равны cb98712»)
  и `test_inv_5_vis23b_build_py_untouched` (стр. 756-773, «build.py байт-равен cb98712, palette.py не в
  TOOL_FILES») переформулируются на «свежие хеши согласованы» (Т.6). `vis23c` (fix_dark_svg = токенам),
  `vis23g`/`vis23d` (замороженный дифф cb98712..31027a8, отчёт VIS-01) и VIS-24 — **не меняются**
  (заморожены закрывающим коммитом VIS-01, история не меняется).

## Требуемый результат

### Т.1. Регистрация шрифта в фигурах (SETUP_TEMPLATE / matplotlibrc)
`SETUP_TEMPLATE` (или `figures/rc/matplotlibrc`, где это глобальнее) добавляет до исполнения ячеек:
`font_manager.addfont` для каждого `figures/fonts/*.ttf`; `plt.rcParams['font.family'] = 'Inter'`;
`plt.rcParams['font.sans-serif'] = ['Inter', <fallback>]` (matplotlib резолвит `font.family` по списку
`sans-serif`; `findfont(FontProperties(family='Inter'))` после `addfont` находит Inter — VIS-5 уже это
доказывает в `tests/test_VIS02.py`). Моноширинный резолв: `font.monospace`/`font.family` для
`JetBrains Mono` (TTF есть, но фигуры курса моноширинного текста почти не используют — зафиксировать
фактическое использование). Строки `svg.hashsalt: env09-pilot` и `svg.fonttype: none` в
`figures/rc/matplotlibrc` остаются **без изменений** (текст пишется `<text>`-тегами, поэтому VIS-6
меряет `font-size` в SVG).

### Т.2. Кегль: типоразмеры D3 и правило font_scale
Четыре типоразмера (aspect → базовый pt, из VIS-02 Т.4/D3): широкий 1×3 (3,0) → 8,5 pt; широкий 1×2
(2,0) → 9,5 pt; одиночный (1,8) → 9,5 pt; квадрат (1,0) → 11,5 pt. Правило: `font.size_pt ≥
13 × viewBox_width_pt / 900` (рender в колонку 900 px даёт ≥13 px). **Механизм без правки ноутбуков:**
SETUP_TEMPLATE устанавливает (а) дефолт `figure.figsize` + `font.size` + производные
(`axes.titlesize`, `axes.labelsize`, `xtick.labelsize`, `ytick.labelsize`, `legend.fontsize`,
`figure.titlesize`) — действует на 45 фигур без явного `figsize` и на новые; (б) для 193 фигур с явным
`figsize` геометрия не меняется (D3), а кегль доводится до правила перехватом создания фигуры
(`plt.figure`/`plt.subplots` и производные), который по фактической ширине (`figsize[0] × 72` pt)
выставляет `font.size` и производные перед созданием осей. Точный способ перехвата и его покрытие
(в т.ч. `sns.*`-функции, которые часть фигур создают не через `plt.subplots`) кодер фиксирует в отчёте
с **доказательством на прогоне л06** (пилот): каждый `*-light.svg` л06 удовлетворяет VIS-6, светлая тема
не деградировала (регрессия ENV-28/VIS-5), геометрия (width/height/viewBox) не изменилась против базы
`cb98712` (аспект сохраняется). `TALL_ASPECT = 1,6` (`env/js/render.js`) **не меняется в круге 1**; в круге 2
порог поднят до 1,65 решением заказчика 2026-12-18 (D3, ревизия 8 — см. раздел «Круг 2»).

### Т.3. Перевод `restyle.py`/`restyle_gif.py` на `palette.py`; `TOOL_FILES += palette.py`
`figures/restyle.py`: `DARK_TEXT/DARK_MUTED/DARK_BORDER/DARK_PLATE` — из `palette.py` (импорт по пути, как
`fix_dark_svg.py:53-62`); `_TOL` и детектор `"black"` остаются (не палитра). `figures/restyle_gif.py`:
`DARK_TEXT/DARK_BG` — из `palette.py`; числовые пороги алгоритма не трогаются. `figures/build.py`:
`TOOL_FILES += 'figures/palette.py'` (ровно одна строка). После перевода ни `restyle.py`, ни
`restyle_gif.py` не содержат литералов палитры темы (VIS-2 без исключений). `figures/palette.py` сам
**не правится** (генерируется из `design/tokens.json`, VIS-1). Эквивалентность перевода доказывается
прогоном л06 (ADR 0047 D7.2): dark-SVG честного перевыгона переводом == dark-SVG старого restyle на том
же прогоне (байт-в-байт, где применимо — по образцу `reports/coder-ENV-28b.md`).

### Т.4. `tests/test_ENV46.py` — атрибуты модуля
ENV-94: чтение `DARK_BG`/`DARK_TEXT` из `restyle_gif.py` атрибутами модуля (`_tool().DARK_BG`,
`_tool().DARK_TEXT`) вместо `ast.parse`+`ast.literal_eval`; сверка с `--bg`/`--text` `app.css` и
воспроизводимость `restyle_gif(исходник) == -dark.gif` сохраняются (инвариант ENV-94 не ослабляется).

### Т.5. Полная перевыгонка 24 занятий
Команда (кодер, на хосте с docker): `python figures/build.py --lesson N` (build.py сам поднимает
`course-tests:latest`, Ф.3). Порядок: (1) **пилот л06** — доказательство Т.1–Т.3 (шрифт + кегль +
эквивалентность перевода); (2) остальные 23 занятия блоками по 2–4 (быстрые л01–л05, л07–л09, л11–л17,
п1–п2, п4–п7; тяжёлые л10 и п3 — отдельно, с учётом `figures/timeouts.json` и `figures/heavy.json`).
Критерий успеха занятия: `manifest.json` переписан (`tool_sha256 == _env_hashes(занятие)[2]` с
`palette.py` в `TOOL_FILES`, `notebook_sha256` без изменений, `docker_image_id` актуален), `*.svg`
содержат `font-family: 'Inter'`, `build.py --verify` OK. При падении/timeout: повтор занятия
(идемпотентно по `cache_key`); таймаут ячейки — разбор по процедуре ENV-18 (запись в
`figures/timeouts.json` с обоснованием и задачей), не «подгонка». Манифесты переклеиваются один раз —
закрывающим коммитом задачи (ADR 0047 D7: «манифесты переклеиваются один раз»). Оценка времени —
≈3–4 ч на все 24 (ADR 0047 D7/R.5, ENV-21 п. 7) — пометка «оценка».

### Т.6. Ре-бейзлайнинг тестов
- `tests/test_VIS01.py`:
  - **VIS-2** (стр. 78, 394-395, 412-423): `VIS2_FILE_EXCEPTIONS` → пусто (оба файла переведены);
    `vis2_problems` — «множество файлов с литералами == пустому множеству» (вместо «ровно два»);
    `_py_literals` — разрешить `"black"` в `figures/restyle.py` как детектор ахроматики (по образцу
    `fix_dark_svg._NAMED`/`#000000`, стр. 330-347). Детекторы (литерал вне исключений → файл/строка/
    литерал; третий файл → нарушение) сохраняются с новой константой.
  - **VIS-23а** (стр. 711-728): вместо «24 манифеста байт-равны `cb98712`» — «24 манифеста, у каждого
    `tool_sha256 == _env_hashes(занятие)[2]` (с `palette.py` в `TOOL_FILES`), `notebook_sha256 ==
    sha256(ноутбука)`, `requirements_sha256 == sha256(requirements-tests.txt)`». Детектор
    `_copy_tool_tree` (изменённый байт файла TOOL_FILES → хеш меняется) сохраняется.
  - **VIS-23б** (стр. 756-773): вместо «build.py байт-равен `cb98712`, palette.py не в TOOL_FILES» —
    «`figures/palette.py` в `build.TOOL_FILES`» (позитивное требование VIS-02b); детектор
    «palette.py в TOOL_FILES — не нарушение (после VIS-02b), отсутствие — нарушение» переворачивается.
  - VIS-23в/г/д и VIS-24 — **не меняются** (замороженный дифф/отчёт/ADR, Ф.13).
- `tests/test_ENV01.py::ALLOWED_RX` — четыре строки §Границы.
- `tests/test_VIS02b.py` (новый) — инварианты §Инварианты + граничный тест (дифф
  `fcf9046..<закрывающий VIS-02b>` ⊆ «Разрешённые пути», путей из «Не входит» нет; детекторы на
  списках и синтетической истории, по образцу `tests/test_VIS02.py`).
- `tests/README.md` — строка `test_VIS02b.py`.

### Т.7. Учётные и документационные файлы
`docs/PROGRESS.md`, статус `IMPROVEMENT-BACKLOG.md` (VIS-02b → done; в VIS-02 п. 3-4 — ссылка
«перевыгонка и перевод restyle* выполнены — VIS-02b») — форман. ADR 0047 не правится.

## Критерии приёмки
1. `VIS-38`/`VIS-5`-продолжение: `pytest tests/test_VIS02b.py` (или docker-эквивалент) — `findfont`
   находит `Inter` и `JetBrains Mono` после `addfont` (как это делает `runner.py`); `svg.fonttype: none`
   не изменён.
2. `VIS-6`: для каждого `figures/<slug>/*-light.svg` (24 занятия) `max_font_size × 900 / viewBox_width
   ≥ 13`; `font-family` в SVG — Inter. После перевыгонки зелёный на всём корпусе.
3. `VIS-39`/`VIS-2`: в `figures/restyle.py`/`figures/restyle_gif.py` нет литералов палитры темы
   (константы — атрибуты `palette.py`); `test_VIS01.py::VIS-2` зелёный с пустым списком исключений.
4. `VIS-40`/`VIS-41`: `figures/palette.py` в `build.TOOL_FILES`; 24 манифеста свежие —
   `tool_sha256 == _env_hashes(занятие)[2]`, `notebook_sha256 == sha256(ноутбука)`;
   `figures/build.py --verify` OK для всех 24 (на хосте с docker; в `course-tests` без docker —
   `test_ENV28` даёт 24 skip, как прежде).
5. `VIS-43`/ENV-1: ни один `.ipynb` не изменён (`git diff --name-only fcf9046 <close>` не содержит
   `*.ipynb`); `notebook_sha256` всех 24 манифестов равны sha256 источников.
6. `VIS-42`/ENV-94: `tests/test_ENV46.py` читает `DARK_*` атрибутами модуля, инвариант ENV-94 не
   ослаблен (детектор-отрицание сохранён).
7. Границы: дифф `fcf9046..<close>` ⊆ «Разрешённые пути», нет ни одного пути из «Не входит»
   (`*.ipynb`, `figures/palette.py`, `figures/fix_dark_svg.py`, `figures/heavy.json`,
   `figures/interact.json`, `figures/timeouts.json`, `tests/exec_helpers.py`, `env/**`, `design/**`,
   `site/**`, `docs/decisions/**`, `figures/<slug>/numbers.md`, `tests/test_ENV28.py` …).
8. Быстрый набор зелёный: `python -m pytest tests/ -q -m "not slow" -p no:cacheprovider` (или
   docker `course-tests:latest`); `python site/build_site.py` rc=0 (сборку в тестах — во временный каталог).
9. Коммит один, сообщение `VIS-02b: …`; `docs/PROGRESS.md`/бэклог — форман.

## Инварианты для тестов
Нумерация: `VIS-6` — существующий ID (кегль, момент — VIS-02b). Новые — `VIS-38…VIS-44`
(`VIS-1…VIS-24` заняты VIS-01/VIS-02, `VIS-25…VIS-37` — VIS-09). `VIS-7` (aspect) в VIS-02b
**не проверяется** — обоснование в «Что НЕ делается».

- **VIS-6** — для каждого light-SVG в `figures/` расчётный кегль при ширине колонки 900 px ≥ 13 px
  (по `viewBox` и наибольшему `font-size` в `<text style="…font-size: Npx…">`), и `font-family` в
  SVG — Inter. Уровень: контентный (корпус 24 занятий). Определение нарушения: для
  `figures/<slug>/*-light.svg` разобрать `viewBox` (ширина) и наибольший `font-size`;
  `N × 900 / viewBox_width < 13` — нарушение; `font-family` без `'Inter'` — нарушение. Момент — VIS-02b
  (после перевыгонки).
- **VIS-38** — регистрация шрифта в фигурах: `SETUP_TEMPLATE` содержит `font_manager.addfont` для
  `figures/fonts/*.ttf` и `font.family`/`font.sans-serif` = Inter; `figures/rc/matplotlibrc` сохраняет
  ровно `svg.hashsalt: env09-pilot` и `svg.fonttype: none`; подпроцесс, исполняющий
  `runner.SETUP_TEMPLATE`-эквивалент (addfont + family) в образе `course-tests`, находит `Inter`
  и `JetBrains Mono` (продолжение VIS-5). Структурный + исполняемость.
- **VIS-39** — `figures/restyle.py` и `figures/restyle_gif.py` не содержат литералов палитры темы:
  `DARK_TEXT/DARK_MUTED/DARK_BORDER/DARK_PLATE/DARK_BG` — атрибуты `figures/palette.py`, равные токенам
  (`themes.dark.text/muted/border/bg-soft/bg`); детектор: подмена константы в `palette.py` или возврат
  литерала в `restyle*` — красный. Структурный + контентный.
- **VIS-40** — `figures/palette.py` в `figures/build.py::TOOL_FILES`; `_env_hashes(занятие)[2]`
  меняется при изменении байта любого файла `TOOL_FILES` (включая `palette.py`) — детектор на копии
  дерева (как `test_inv_5_vis23a_detector_changed_tool_byte_changes_hash`). Структурный.
- **VIS-41** — свежесть манифестов: ровно 24 `figures/<slug>/manifest.json`; у каждого
  `tool_sha256 == _env_hashes(занятие)[2]`, `notebook_sha256 == sha256(ноутбука)`,
  `requirements_sha256 == sha256(tests/requirements-tests.txt)`; `figures/build.py --verify` OK для
  всех 24 (нужен docker; без docker — skip, `test_ENV28`-эквивалент). Структурный + исполняемость.
- **VIS-42** — `tests/test_ENV46.py` читает `DARK_BG`/`DARK_TEXT` атрибутами модуля (не
  `ast.literal_eval`); инвариант ENV-94 сохранён: `restyle_gif(исходник) == -dark.gif` для 6 GIF и
  `DARK_BG`/`DARK_TEXT` == `--bg`/`--text` тёмной темы `app.css`. Контентный + детектор.
- **VIS-43** — ENV-1: ни один `.ipynb` не изменён (дифф задачи без `*.ipynb`), `notebook_sha256`
  24 манифестов равны sha256 источников. Структурный.
- **VIS-44** — границы: дифф `fcf9046..<закрывающий VIS-02b>` ⊆ «Разрешённые пути», путей из
  «Не входит» нет; детекторы на списках и синтетической истории (по образцу `tests/test_VIS02.py`).
  Структурный.

## Математическая корректность
Задача математику курса не меняет. Вычислительные величины: (1) перевод кегля pt → px при рендере в
колонку 900 px — `px = pt × 900 / viewBox_width_pt` (VIS-02 §Математика; в планшете viewBox 576 pt,
масштаб 1,5625: 8,5→13,28, 9,5→14,84, 11,5→17,97 — `style-preview.md` §03); (2) правило
`pt ≥ 13 × viewBox_width_pt / 900` — нижняя граница кегля для VIS-6. Числа размеров шрифтов/хешей —
из фактических файлов (`figures/fonts/fonts.json`, `figures/palette.py`), не руками. Смена шрифта
DejaVu→Inter меняет **метрики глифов** (ширину текста в SVG, ADR 0047 рев. 7 решение 6: DejaVu шире
Arial на 11–17 %), поэтому светлые SVG изменятся байт-в-байт — это ожидаемо, не «дефект»; числа в
`figures/<slug>/numbers.md` (stream/text) от шрифта не зависят и остаются верными.

## План изменений
1. Кодер: регистрация шрифта + механизм кегля в `SETUP_TEMPLATE`/`matplotlibrc` (Т.1, Т.2); перевод
   `restyle.py`/`restyle_gif.py` на `palette.py` + `TOOL_FILES += palette.py` (Т.3); перевод
   `tests/test_ENV46.py` на атрибуты (Т.4).
2. Кодер: пилот `python figures/build.py --lesson 06` — доказательство шрифта, кегля (VIS-6 по л06) и
   эквивалентности перевода restyle* (Т.2, Т.3).
3. Кодер: перевыгонка остальных 23 занятий блоками (Т.5); по завершении — все 24 манифеста свежие.
4. Кодер: ре-бейзлайнинг `tests/test_VIS01.py` (VIS-2, VIS-23а/б), `tests/test_ENV01.py` (ALLOWED_RX),
   новый `tests/test_VIS02b.py`, `tests/README.md` (Т.6).
5. Тестер: VIS-6, VIS-38…VIS-44, `test_VIS01`, `test_ENV46`, `test_ENV28` (docker, 24 skip), быстрый
   набор, сборка сайта во временный каталог. Ревьюер: PASS по критериям приёмки.
6. Один коммит `VIS-02b: …` (манифесты переклеиваются один раз); форман: `docs/PROGRESS.md`, статус
   бэклога.

## Риски и как их снять
- **Долгий прогон (≈3–4 ч, оценка).** Блоками по 2–4 занятия; пилот л06 — первым; при падении —
  повтор занятия, при таймауте ячейки — запись в `figures/timeouts.json` (процедура ENV-18), не подгонка.
- **STALE-манифесты между кодом и прогоном.** После правки `TOOL_FILES` (palette.py, runner.py,
  restyle.py, rc) все 24 манифеста STALE, и быстрый набор красный до перевыгонки. Митигация: перевыгонка
  в том же цикле, один закрывающий коммит после полной перевыгонки; `--verify` подтверждает свежесть.
- **Механизм кегля (Т.2) может не покрыть `sns.*`-фигуры.** 193 фигуры создаются разными API
  (`plt.subplots`, `sns.*`, `plt.figure`); перехват только `plt.figure/subplots` может пропустить часть.
  Митигация: доказательство на л06 (VIS-6 зелёный на всех его SVG) + тестер VIS-6 по всему корпусу;
  если часть фигур не покрывается — кодер расширяет перехват (или фиксирует осознанное отступление с
  задачей), не оставляя красный VIS-6 молча.
- **Кегль вырастет для широких фигур.** Для viewBox 921,9 pt нужен `font.size ≥ 13,3 pt` — крупнее
  текущих 12,1/13,2 px. Это честный эффект D3 (≥13 px в колонке 900 px), вид меняется умеренно;
  геометрия (width/height) не меняется (VIS-43/«геометрия не изменилась»).
- **Перевод restyle* — эквивалентность.** Меняется `tool_sha256` и dark-SVG; эквивалентность
  доказывается прогоном л06 (dark-SVG перевода == dark-SVG старого restyle, где применимо), как в
  ENV-28b. Детектор `"black"` в restyle.py — не палитра, остаётся и разрешается в VIS-2 (Ф.12).
- **Размер диффа.** 24 манифеста + сотни SVG/PNG + `run-outputs.json` + кадры interact — большой, но
  ожидаемый (перевыгонка); `notebook_sha256` не меняется, поэтому ре-бейзлайн ноутбучных тестов не нужен.
- **docker-id / ENV-28.** `test_ENV28b_verify_ok` требует docker (24 skip в `course-tests`); кодер
  гоняет перевыгонку на хосте с docker (Ф.3), тестер фиксирует `--verify` результат на хосте.

## Что НЕ делается
- Не правится `VIS-7` (aspect из списка типоразмеров): в VIS-02b существующие фигуры сохраняют свои
  `figsize` (113 разных aspect по инвентарю — не входят в {3,0; 2,0; 1,8; 1,0}), поэтому VIS-7 на них
  краснел бы; aspect сверяется на **новых** фигурах пилота — VIS-06 (там же измерение aspect — VIS-05).
  Обоснование фиксируется в бэклоге при передаче (VIS-02 п. 4 уже указывает «VIS-7 — после VIS-06»).
- Не меняются: ноутбуки (перевыгонка не перевыполняет и не пишет outputs в `.ipynb`, ENV-1),
  `figures/palette.py` (генерируется), `figures/fonts/*`, `figures/fix_dark_svg.py`, `figures/heavy.json`,
  `figures/interact.json`, `figures/timeouts.json`, `tests/exec_helpers.py`, `figures/<slug>/numbers.md`,
  `env/**`, `design/**`, `site/**`, ADR 0047 и прочие ADR, ядра 03/07/12/15 и П1–П2,
  `tests/test_ENV28.py`/`test_V8.py`/`test_ENV34e_b.py`/`test_ENV56b.py`.
- Типоразмеры не применяются к существующим `figsize` как геометрия (D3 «figsize меняется только при
  касании») — меняется только кегль/шрифт.

## Документация
- `docs/decisions/0047-*.md` — **не правится**. `docs/PROGRESS.md` (форман): VIS-02b done — шрифт A в
  фигурах (addfont + font.family), типоразмеры/кегль D3, перевод `restyle*` на `palette.py`,
  `TOOL_FILES += palette.py`, перевыгонка 24 манифестов, `test_ENV46` на атрибуты, VIS-6 на перевыпущенных
  SVG; «VIS-7 (aspect) — VIS-06». `IMPROVEMENT-BACKLOG.md` (форман): статус VIS-02b; в VIS-02 п. 3-4 —
  ссылка «перевыгонка и перевод restyle* — VIS-02b». `tests/README.md` — `test_VIS02b.py`.
  `ALLOWED_RX` — строки §Границы.

## Открытые вопросы
Решений заказчика нет (ADR 0047 утверждён). Технический вопрос кодера круга 1: точный способ
перехвата кегля от ширины фигуры и его покрытие `sns.*`-функций — фиксируется отчётом кодера с
доказательством на л06 и проверкой VIS-6 по всему корпусу; не является блокером спеки, но обязан быть
закрыт до PASS (иначе VIS-6 красный на части корпуса — ревью FAIL).

---

## Круг 2 (2026-12-18) — регрессы ENV-58 и ENV-45

Круг 1 закрыл инварианты VIS-6, VIS-38…VIS-44, но перевыгонка сломала два существующих теста **вне разрешённых
путей** (отчёт тестера `reports/tester-VIS-02b.md`, раздел «Провалы/регресс»): ENV-58 (эталон байтов
`C101_SHA256` устарел после смены шрифта) и ENV-45 (пример заказчика перестал быть «квадратным»). Круг 2 —
минимальное исправление обоих регрессов. Факт-база — `reviews/visual-style/env45-retint.md` (счётный документ,
коммитит форман).

### Причина регрессов

- Корпус ENV-45: **718** записей = 206 статичных фигур + 512 кадров interact (`reviews/visual-style/env45-retint.md` §1.2).
  Число tall (aspect < 1,6) упало **42 → 39** после перевыгонки: порог 1,6 перешли ровно 3 записи
  (`reviews/visual-style/env45-retint.md` §2.1, §2.3), обратных 0:
  1. `l01:Gf7CoFW24qyR-1` (пример заказчика) — PNG heavy, aspect 1,5857 → **1,6341**;
  2. `l16:gen012 interact τ__1` — SVG-кадр, 1,5875 → 1,6111;
  3. `l16:gen012 interact τ__2` — SVG-кадр, 1,5782 → 1,6016.
  При пороге **1,65** tall = **54** (`reviews/visual-style/env45-retint.md` §2.2; все 15 «новых tall» выше 62vh
  на широком экране — §3.B).
- Причина сдвига aspect: `figures/runner.py` снимает PNG heavy с `bbox_inches='tight'` и `dpi=100`
  (`figures/runner.py:219/221`), поэтому aspect файла = aspect **tight-bbox**, а не `figsize`; `figsize` ноутбука
  не менялся (ENV-1/VIS-43: `.ipynb` в диффе 0, `notebook_sha256` неизменны). Перевыгонка сменила шрифт
  DejaVu→Inter и подняла кегль (для `figsize=(28,18)` — 29.12 pt по правилу `pt = 13 × width_pt / 900`),
  tight-bbox сжался неравномерно (высота сильнее ширины), и аспект пересёк порог. `_enforce_min_font21`
  применяется только к SVG, к PNG heavy — нет (`reviews/visual-style/env45-retint.md` §2.4).

### Решение заказчика 2026-12-18

`TALL_ASPECT` поднять **1,6 → 1,65** (вариант B рекомендации архитектора; альтернатива 5:3 = 1,6667 отклонена).
Это возвращает пример заказчика `l01:Gf7CoFW24qyR-1` (1,6341 < 1,65) в tall и сохраняет ограничение по высоте
62vh. ADR 0047 — ревизия 8 (D3, `docs/decisions/0047-visual-language.md`). Это меняет подтверждённый ранее
«порог 1,6 не меняется» (ревизия 7), поэтому решение продуктовое и зафиксировано ADR.

### Изменения круга 2

1. `env/js/render.js` — `TALL_ASPECT = 1.65` (вместо 1.6) + обновить комментарий «8:5» (стр. 323–329); CSS-предел
   62vh и механика классификации не меняются.
2. `tests/test_ENV58.py` — ре-бейзлайн `C101_SHA256` (строки 80–81) на текущие байты
   `figures/l02/c101-light.svg`/`c101-dark.svg` после перевыгонки (`reviews/visual-style/env45-retint.md` §5.1):
   - light: `e575a4ca81e20a6bb6a63988a0571b4908d2a62589aad1538901c7cc87859304`;
   - dark: `a822d4626ea34ead1c9be028bbbb3b4f4350296a09ad35590594e37cbc6e3aff`;
   плюс комментарий (строки 77, 80–81): «те же байты, что были в `c100-*.svg`» → «байты после перевыгонки VIS-02b
   (шрифт Inter)». Это ре-бейзлайн эпохи, не ослабление инварианта (согласованность манифест↔файлы проверяется
   отдельно и зелёная).
3. `docs/decisions/0047-visual-language.md` — ревизия 8 (D3, история ревизий, VIS-22).
4. `tests/test_ENV45.py` — **не правится**: порог читается динамически `_threshold()` (стр. 181–184), I3
   «обе гистограммы примера — tall» снова зелёный при 1,65 (1,6341 < 1,65).
5. `tests/test_VIS01.py` — ре-бейзлайн VIS-22 под ревизию 8: в `test_inv_4_vis22_adr_is_accepted_with_decisions`
   заменить `'ревизия 7' in head.lower()` → `'ревизия 8' in head.lower()` (стр. 698) и обновить docstring/заголовки
   (стр. 1, 31, 691, 694). Обязательный ре-бейзлайн (ADR переведён в ревизию 8), не ослабление инварианта —
   остальные проверки теста (статус «принято», «утвержд», заголовки D1–D7, термины, разделы) сохраняются.
   `tests/README.md` — строка 170: «ревизия 7» → «ревизия 8». Оба файла уже в разрешённых путях (§Границы).
6. Спека — этот раздел.

### Разрешённые пути круга 2 (расширение §Границы)

К разрешённым путям круга 1 добавляются: `env/js/render.js`, `tests/test_ENV58.py`,
`docs/decisions/0047-*.md` (круг 2), `tests/test_VIS02b.py` (если тестер добавит детектор порога),
`tests/README.md`, `reports/*-VIS-02b.md`. `reviews/visual-style/env45-retint.md` — счётный документ
(коммитит форман). `tests/test_ENV45.py` **не** расширяется (правка не нужна). Ноутбуки, `figures/**`
и перевыгонка в круге 2 не трогаются.

### Критерии и инварианты круга 2

- **VIS-45 (новый, структурный):** в `env/js/render.js` `TALL_ASPECT = 1.65` (ровно 2 знака после точки);
  CSS-предел 62vh для tall (`env/css/app.css`) не изменился; классификация по-прежнему
  `aspect < TALL_ASPECT ? 'tall' : 'wide'`. Литерал порога в тесте — из `render.js` (парсинг, как
  `_threshold()`), не захардкожен.
- **Детектор VIS-45:** порог `1.6` (или иное ≠ 1.65) в `render.js` → красный; `62vh` снят/изменён → красный.
- **ENV-45 I3:** зелёный — пример заказчика `l01:Gf7CoFW24qyR-1` снова tall (1,6341 < 1,65), обе категории
  непусты (tall 54 / wide 664).
- **ENV-58:** эталоны `C101_SHA256` в `tests/test_ENV58.py` = текущим байтам `figures/l02/c101-{light,dark}.svg`.
- **VIS-6, VIS-38…VIS-44, VIS-2/VIS-23а/б** — без изменений (регресса нет).

### Тесты для тестера после круга 2

- `tests/test_ENV45.py` — структурная I3 + `_threshold()` (headless-часть I4 — skip без браузера).
- `tests/test_ENV58.py` — целиком.
- `tests/test_VIS02b.py` — VIS-6/VIS-38…VIS-44 (подтвердить отсутствие регресса); сюда же — новый тест VIS-45
  (или отдельный `tests/test_VIS45.py` — решает кодер/тестер; при отдельном файле добавить строку в
  `tests/test_ENV01.py::ALLOWED_RX`: `^tests/test_VIS45\.py$`; `ALLOWED_RX` правит кодер/тестер).
- `tests/test_VIS01.py` — VIS-22 (ревизия 8) и ре-бейзлайны не ослаблены.
- `tests/test_ENV27.py` — виртуальный каскад широких фигур (подъём порога ничего не сломал).
- `tests/test_ENV01.py` — белый список (`render.js` под `env/**`; `test_ENV45.py`/`test_ENV58.py` уже в
  `ALLOWED_RX`; новые строки — только при отдельном `test_VIS45.py`).
