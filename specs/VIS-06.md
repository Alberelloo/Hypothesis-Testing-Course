> **Отменено ADR 0061** (P1-06: презентационный слой удалён).

# VIS-06: пилот — фигуры лекций 06, 07, 09 в новом стиле (замер + превью + решение; без правки ноутбуков)

## Зачем
VIS-02b перевыгнал все фигуры под шрифт A (Inter + JetBrains Mono) и поднял кегль (VIS-6, 0 нарушений);
VIS-05 дал машинный отчёт `reports/viz-figures.json` и базовую линию нарушений. Бэклог VIS-06 формулирует
пилот как «перекрасить seaborn-deep → семантическую палитру (D4) restyle-слоем и перевыгнать 06/07/09».
Разведка этой спеки (по коду и фактическим цветам ноутбуков) показывает, что **предпосылка устарела**:

- Лекции 06/07/09 **уже рисуют семантическими константами** `BLUE/RED/GREEN/GRAY = #4C72B0/#C44E52/#55A868/#7F7F7F`
  (= h0/h1/target/neutral, ADR 0047 D4). «Чужих» цветов в пилоте — 4 статичные фигуры из 19, и это
  **осознанные** цвета (зона «ниже безубыточности» `#DD8452`, пятая spending-кривая `#8172B3`, дивергентный
  colormap `RdBu` heatmap, маркер-звезда `#EDB120`), а не «шум seaborn-deep».
- Полная перекраска этих 4 фигур в 4 роли D4 **невозможна без правки ноутбуков**: D4 требует «цвет — не
  единственный канал» (штрих/маркер/подпись различают серии), а добавить этот канал можно только правкой
  plot-кода (ноутбуки), которую VIS-06 запрещает. Пост-фактная перекраска hex→hex (restyle/fix_dark_svg-приём)
  сведёт оранжевое/пурпурное к серому и **потеряет смысл** (две неразличимые серые линии), т.е. нарушит D4.
- Типоразмеры D3 **уже применены в VIS-02b** (`_DEFAULT_FIGSIZE21=(9,5)`=1.8 для 45 фигур без `figsize`,
  правило кегля `_enforce_min_font21`, перехват `plt.figure`); существующие `figsize` (193) не меняются по D3
  («меняются только при касании»).

Поэтому VIS-06 — **не перевыгонка с перекраской**, а честный пилот-замер: (1) зафиксировать факт «стиль уже
почти семантический в пилоте», (2) построить просмотровый макет `figures/viz/preview.html` (пары light/dark)
для ревью заказчиком, (3) заморозить **попилотную** базу и документально оформить оставшиеся «честные» чужие
цвета, (4) принять решение: полная семантическая перекраска данных — VIS-07 (новые ячейки со стилем) +
VIS-08 (раскатка), а не VIS-06. Числа в тексте — только из разбора файлов.

## Статус и зависимости
- **Статус:** todo → in progress. **Зависит от** VIS-02b (закрыт), VIS-05 (закрыт).
- **ADR 0047 не правится** (утверждён, ревизия 8); `design/tokens.json`, `figures/palette.py`,
  `figures/runner.py`, `figures/restyle*.py`, `figures/rc/*`, `figures/style/*`, `figures/heavy.json`,
  `figures/interact.json`, `figures/timeouts.json`, `tests/exec_helpers.py` **не правятся** (все в `TOOL_FILES`
  или генерируются; см. Ф.2, Т.1).
- **База границ диффа:** закрывающий коммит VIS-05 (`cdd2e89`). Старт диффа — первый коммит после него,
  добавивший `specs/VIS-06.md` (образец — VIS-05 `START`/`_closing_commit`).

## Границы
**Входит (VIS-06):**
1. `specs/VIS-06.md`, отчёты `reports/{coder,tester,reviewer}-VIS-06.md`, `reports/cycles/VIS-06-*.json`.
2. `figures/viz/build_preview.py` (новый, stdlib) и `figures/viz/preview.html` (новый, генерируется) — макет
   пар light/dark пилотных лекций (Т.4).
3. `tests/fixtures/viz-figures-pilot-baseline.json` (новый) — попилотная база нарушений (Т.3, Т.6).
4. `tests/test_VIS06.py` (новый) — инварианты VIS-17/18/50…54.
5. `tests/test_ENV01.py` — `ALLOWED_RX` (строки ниже).
6. `tests/README.md` — строка про `test_VIS06.py`.
7. `reports/viz-figures.json` — пересборка (не меняется: фигуры не меняются; пересборка обязана дать
   байт-равный артефакт, VIS-46).

**Не входит (VIS-06; тело граничного теста — в `tests/test_VIS06.py`):**
- `figures/**` целиком, кроме `figures/viz/` (новое) — `figures/<slug>/` (манифесты/SVG/PNG/interact) и
  `figures/{runner,restyle,restyle_gif,fix_dark_svg,build,palette}.py`, `figures/rc/*`, `figures/style/*`,
  `figures/heavy.json`, `figures/interact.json`, `figures/timeouts.json` **не правятся**.
- Ноутбуки `*.ipynb` (только читаются для «абзац после фигуры» и маппинга cell→idx).
- `design/**`, `env/**`, `site/**`, `docs/decisions/**`, `tests/test_VIZ_figures.py`,
  `tests/viz-figures-config.json`, `tests/fixtures/viz-figures-baseline.json`, `tests/test_VIS01.py`,
  `tests/test_VIS02b.py`, `tests/test_ENV28.py`, `figures/<slug>/numbers.md`.
- Ядра 03/07/12/15 и П1–П2. `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md` — только форман.

**Разрешённые пути изменений** (тело граничного теста VIS-54): `specs/VIS-06.md`,
`figures/viz/build_preview\.py`, `figures/viz/preview\.html`, `tests/fixtures/viz-figures-pilot-baseline\.json`,
`tests/test_VIS06\.py`, `tests/README.md`, `tests/test_ENV01.py`, `reports/viz-figures.json`,
`reports/(coder|tester|reviewer)-VIS-06\.md`, `reports/cycles/VIS-06-.*\.json`;
`IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md` — только форман.

Точные строки `ALLOWED_RX` для `tests/test_ENV01.py` (кодер добавляет; `^figures/` уже покрывает
`figures/viz/*`, а `^reports/viz-figures\.json$`, `^tests/README\.md$`, `^tests/fixtures/viz-figures-.*\.json$`…
— уже есть; новых — пять строк):
```python
# VIS-06 (пилот 06/07/09: замер + превью + решение; фигуры не перевыгоняются, ноутбуки не правятся):
# figures/viz/* покрыт строкой `^figures/`; reports/viz-figures.json, tests/README.md — строками выше.
r"^specs/VIS-06\.md$",
r"^tests/test_VIS06\.py$",
r"^tests/fixtures/viz-figures-pilot-baseline\.json$",
r"^reports/(coder|tester|reviewer)-VIS-06\.md$",
r"^reports/cycles/VIS-06-.*\.json$",
```

## Факты разведки (числа — из кода/файлов, с указанием места)
- **Ф.1 Попилотные нарушения** (`reports/viz-figures.json`, срез `lessons`; база после VIS-02b):
  | слаг | static_figures | static_svg | foreign_color_figures | aspect_non_d3 | aspect_non_d3_interact | interact_svg_pairs | dup | абзац | кегль |
  |---|---|---|---|---|---|---|---|---|---|
  | l06 | 7 | 7 | **2** | 5 | 21 | 21 | 0 | 0 | 0/0 |
  | l07 | 5 | 5 | **1** | 4 | 21 | 21 | 0 | 0 | 0/0 |
  | l09 | 7 | **6** (1 PNG-heavy `TwqqpRb125sI`) | **1** | 6 | 6 | 6 | 0 | 0 | 0/0 |
  | **пилот Σ** | **19** | **18** | **4** | **15** | **48** | **48** | 0 | 0 | 0/0 |
  Итого по пилоту: статичных 19, SVG 18, interact-наборов 6, interact-кадров 48, чужих цветов **0 в interact**,
  дублей 0, абзац 0, кегль 0. Вне D3 — 15 статичных + 48 interact; **4 статичные уже на D3** (аспект 1.8,
  дефолт `figsize=(9,5)` из VIS-02b). `foreign_color_interact == 0` у всех трёх.
- **Ф.2 `TOOL_FILES`** (`figures/build.py:37-47`): `runner.py`, `restyle.py`, `palette.py`, `rc/matplotlibrc`,
  `style/dark.mplstyle`, `heavy.json`, `interact.json`, `timeouts.json`, `tests/exec_helpers.py`.
  **Не** в `TOOL_FILES`: `figures/fonts/`, `figures/style/light.mplstyle`, `figures/fix_dark_svg.py`,
  `figures/restyle_gif.py`. `_env_hashes` (`build.py:120-129`) хеширует `TOOL_FILES`; правка любого из них
  меняет `tool_sha256` → все 24 манифеста STALE (`_manifest_ok`, `build.py:136-153`). Прецедент обхода —
  `fix_dark_svg.py` (ENV-28b, **не** в `TOOL_FILES`): пост-проход по SVG + переклей sha256/cache_key без
  перевыгона.
- **Ф.3 Типоразмеры уже в VIS-02b.** `runner.py:127-133` (`_DEFAULT_FIGSIZE21=(9.0,5.0)`, `_DEFAULT_FONT_SIZE21=9.5`),
  `runner.py:155-166` (`_figure_font21` перехватывает `plt.figure`, кегль по `figsize[0]`), `runner.py:226-247`
  (`_enforce_min_font21`), `runner.py:111-123` (Inter, `mathtext`). Значит для пилота менять aspect нечего:
  45 без `figsize` уже 1.8, 193 с явным `figsize` не меняются по D3.
- **Ф.4 Цвета пилота — семантические константы.** l07 строка 48: `BLUE, RED, GREEN, ORANGE, GRAY = '#4C72B0',
  '#C44E52', '#55A868', '#DD8452', '#7F7F7F'` (то же в l06/l09). Чужие в пилоте (по `reports/viz-figures.json`
  и grep ноутбуков): l06 `#DD8452` (заливка «ниже θ_BE», `lecture.ipynb:1217`) + `cmap='RdBu'` (`:1849`) +
  `#EDB120` (звезда `:1855`) — 2 фигуры; l07 `#DD8452` (пятая роль) — 1 фигура; l09 `'#8172B3'` (пятая
  spending-кривая, `lecture.ipynb:961`) — 1 фигура. RdBu — дивергентный colormap heatmap (D3 «квадрат»), а не
  серия данных; в `foreign_colors` l06 он даёт ~250 hex-шагов. Итого чужих **4 статичные фигуры** (не 76/126,
  которые — корпусные агрегаты).
- **Ф.5 `restyle.py` не перекрашивает данные.** Docstring `restyle.py:1-8`, `restyle_dark` (`:152-196`):
  перекрашиваются только роли темы (фон/оси/подписи/сетка/легенда) и «чёрный» цвет ролей; цвета данных
  остаются авторскими (`:5-7`, `:180-183`). Вызывается из `runner.py:271` (`restyle.restyle_dark(fig)`).
- **Ф.6 `palette.data` в `figures/palette.py` отсутствует.** `figures/palette.py` (18 строк) — только
  `DARK_*`, `THEME_TEXT`, `LIGHT_FILLS` (тема); четырёх `h0/h1/target/neutral` в нём нет (они в
  `design/tokens.json`, ADR 0047 D1/D4). Ввести их в `palette.py` (или `axes.prop_cycle` в `SETUP_TEMPLATE`)
  — правка `TOOL_FILES` → перевыгонка 24 (это работа VIS-07/VIS-08, не пилота).
- **Ф.7 `figures/viz/` и glob.** `tests/test_VIS01.py:78-79` `MANIFESTS = sorted(ROOT.glob('figures/*/manifest.json'))`
  и `assert len(MANIFESTS) == 24` (стр. 726) — **без фильтра по слагу**. `tests/test_VIZ_figures.py:40,51`
  фильтрует `SLUG_RX = ^(l\d{2}|p\d)$`, поэтому `figures/viz/` там не попадёт. Вывод: в `figures/viz/` не должно
  быть `manifest.json` и подкаталога `interact/` (иначе `test_VIS01` красный); `preview.html` и
  `build_preview.py` глоб не ломают.
- **Ф.8 Инвентарь** (`reviews/visual-style/inventory.md` §1): 238 графических ячеек; явный `figsize` в 193,
  без него 45; в пилоте l06 9 граф. ячеек (7 статичных + 2 interact), l07 7 (5+2), l09 9 (7+2).

## Требуемый результат

### Т.1. Никакой правки `TOOL_FILES` и перевыгонки (главное решение)
VIS-06 **не меняет** `figures/runner.py`, `restyle.py`, `palette.py`, `rc/matplotlibrc`, `style/dark.mplstyle`,
`heavy.json`, `interact.json`, `timeouts.json`, `tests/exec_helpers.py` и **не перевыгоняет** занятия
(`tool_sha256` 24 манифестов не меняется). Обоснование: типоразмеры уже в VIS-02b (Ф.3), а семантическая
перекраска данных пилота невозможна без правки ноутбуков (D4 «цвет — не единственный канал»; Ф.4/Ф.5).
Поэтому «перевыгонка 3 занятий» из бэклога **переопределяется**: 24 манифеста остаются свежими
(`tool_sha256 == _env_hashes(занятие)[2]`), и VIS-41/VIS-23 остаются зелёными; никакой каскадной
перевыгонки 24 и никакого «ре-бейзлайна VIS-41» не требуется. `build.py --lesson 6/7/9` в этом состоянии —
cache-hit (байт-равные манифесты, идемпотентность); принудительный `--force` прогон не обязателен, но если
кодер его сделает — манифесты обязаны остаться байт-равными (иначе нарушение VIS-46/ENV-1).

### Т.2. Попилотная база `tests/fixtures/viz-figures-pilot-baseline.json` (VIS-18)
Замораживается срез «пилот 06/07/09» из текущего `reports/viz-figures.json` (числа Ф.1) **плюс** документ
«честных чужих цветов»: список `{slug, cell, reason, hexes}` для 4 статичных фигур (l06: prior-плотность с
`#DD8452`; l06: heatmap `RdBu` + `#EDB120`; l07: `#DD8452`; l09: `#8172B3`), где `reason` объясняет, почему
цвет не сводится к 4 ролям D4 без правки ноутбука (зона «ниже безубыточности», пятая серия, дивергентная
шкала heatmap, маркер-выделение). Числа — из разбора, не руками; кодер обязан воспроизвести их каноническим
детектором (по `analyze_lesson` из `test_VIZ_figures.py`, не переписывая его).

### Т.3. Палитра — «честные» отчёты, без сокрытия (VIS-53)
`reports/viz-figures.json` **не переписывается вручную и не «зеленеет» через `allowed_extra_colors`**: чужие
цвета пилота остаются в отчёте как есть (l06=2, l07=1, l09=1). Вместо сокрытия — документ Т.2. Инвариант
VIS-53: множество чужих цветов пилота из отчёта == документированному множеству Т.2 (по слагу и по hex);
появление нового чужого цвета в пилоте → красный; «забытый» в документе цвет → красный.

### Т.4. Просмотровый макет `figures/viz/preview.html` (VIS-50/51)
`figures/viz/build_preview.py` (stdlib, как `fix_dark_svg.py`) собирает `figures/viz/preview.html`:
одна страница, пары `<img>` light/dark рядом для каждой SVG-фигуры пилота (l06/l07/l09; PNG-heavy l09
`TwqqpRb125sI` — пара PNG), с подписями `слаг · cell · aspect`; ссылки — относительные (`../l06/<cell>-light.svg`
и `-dark.svg`), **без внешних URL** (ENV-01A/ENV-4); статичная/офлайн, без JS. Вес `preview.html` — единицы КБ
(не инлайнит SVG). `figures/viz/` **не содержит** `manifest.json` и `interact/` (Ф.7).

### Т.5. Пересборка отчёта и регресс-страховка (VIS-17, VIS-50)
Тестер: `python -m pytest tests/test_VIZ_figures.py -m slow -q` (пересборка) даёт байт-равный
`reports/viz-figures.json` (фигуры не менялись); `tests/test_VIS02b.py` (VIS-6), `tests/test_VIS01.py`
(VIS-23/41), `tests/test_ENV01.py`, `tests/test_ENV45.py`, `tests/test_ENV58.py`, `tests/test_VIZ_figures.py`
(VIS-15/16/46…49) — зелёные без изменений. `figures/build.py --verify` для l06/l07/l09 (на хосте с docker;
без docker — skip, как `test_ENV28`).

### Т.6. Инварианты VIS-17, VIS-18, VIS-50…VIS-54
Новый `tests/test_VIS06.py`: VIS-17 (свежесть 3 манифестов), VIS-18 (попилотный храповик + документ чужих),
VIS-50 (без правки `TOOL_FILES` и `tool_sha256` 24 не изменился), VIS-51 (превью: пары light/dark, локальные
src, ровно пилот), VIS-52 (`figures/viz/` без `manifest.json`), VIS-53 (чужие пилота == документу), VIS-54
(границы). Определения — §Инварианты.

### Т.7. Учётные файлы
`docs/PROGRESS.md`, статус `IMPROVEMENT-BACKLOG.md` — форман (DoD). ADR 0047 не правится.

## Критерии приёмки
1. `VIS-50`: дифф задачи не трогает `TOOL_FILES` (`runner.py`/`restyle.py`/`palette.py`/`matplotlibrc`/
   `dark.mplstyle`/`heavy.json`/`interact.json`/`timeouts.json`/`exec_helpers.py`) и `figures/<slug>/`; 
   `tool_sha256` всех 24 манифестов равен `_env_hashes(занятие)[2]` — VIS-41/VIS-23 зелёные без ре-бейзлайна.
2. `VIS-17`: 3 пилотных манифеста свежие — `tool_sha256`/`notebook_sha256`/`requirements_sha256` равны
   источникам; `notebook_sha256` == sha256 ноутбуков (ENV-1); `build.py --verify` OK для l06/l07/l09
   (или skip без docker).
3. `VIS-18`: для каждого пилотного слага и каждого из 5 критериев число из `reports/viz-figures.json` ≤
   значению попилотной базы (равенство, т.к. фигуры не менялись); детектор — завышение → красный.
4. `VIS-51/52`: `preview.html` существует, содержит пары light/dark всех SVG-фигур пилота, все `src`
   локальны и файлы существуют, внешних URL нет; `figures/viz/` без `manifest.json`.
5. `VIS-53`: множество чужих цветов пилота == документированному (Т.2); мутант (недокументированный чужой
   цвет в пилоте) → красный.
6. `VIS-54`: дифф `START..<закрывающий VIS-06>` ⊆ «Разрешённые пути», путей из «Не входит» нет.
7. Быстрый набор зелёный (`test_VIS06.py`, `test_VIZ_figures.py`, `test_VIS02b.py`, `test_VIS01.py`,
   `test_ENV01.py`, `test_ENV45.py`, `test_ENV58.py`); slow-пересборка `reports/viz-figures.json` байт-равна.
8. Коммит один, сообщение `VIS-06: …`; `docs/PROGRESS.md`/бэклог — форман.

## Инварианты для тестов
Нумерация: `VIS-17`/`VIS-18` — существующие (бэклог), новые — `VIS-50…VIS-54` (`VIS-1…49` заняты).

- **VIS-17** — свежесть пилотных манифестов: ровно 3 манифеста `figures/{l06,l07,l09}/manifest.json`, у каждого
  `tool_sha256 == _env_hashes(занятие)[2]`, `notebook_sha256 == sha256(ноутбука)`, `requirements_sha256 ==
  sha256(tests/requirements-tests.txt)`; `figures/build.py --verify` OK для трёх (нужен docker; без docker —
  skip). Структурный + исполняемость.
- **VIS-18** — попилотный храповик: для каждого из `{l06,l07,l09}` и каждого из 5 критериев
  `report.lessons[slug][критерий] ≤ pilot_baseline[slug][критерий]` (равенство сейчас); детектор — завышение
  числа → красный. Контентный (fast, два JSON).
- **VIS-50** — граница инструмента: дифф `START..<закрывающий>` не содержит ни одного `TOOL_FILES`-файла и ни
  одного пути `figures/<slug>/` (`figures/(l\d\d|p\d)/…`); `tool_sha256` всех 24 манифестов равен
  `_env_hashes(занятие)[2]`. Структурный (fast) + детектор (изменённый байт `TOOL_FILES`-файла → хеш меняется).
- **VIS-51** — превью: `figures/viz/preview.html` существует; содержит `src`-атрибуты, все они относительные
  и без `http://`/`https://`; для каждого SVG-файла фигур пилота (по 3 манифестам) есть `<img>` со ссылкой и
  на light, и на dark; каждый `src` разрешается в существующий файл. Структурный (fast).
- **VIS-52** — `figures/viz/` не ломает глоб: нет `figures/viz/manifest.json` и `figures/viz/interact/`;
  `tests/test_VIS01.py::MANIFESTS` по-прежнему даёт 24 манифеста. Структурный (fast).
- **VIS-53** — честные чужие цвета пилота: множество hex чужих цветов по 3 слагам из `reports/viz-figures.json`
  равно документированному множеству `viz-figures-pilot-baseline.json` (по слагу и hex); недокументированный
  чужой цвет в пилоте → красный; цвет в документе, отсутствующий в отчёте → красный. Контентный (fast).
- **VIS-54** — границы: дифф `START..<закрывающий VIS-06>` ⊆ «Разрешённые пути», путей из «Не входит» нет;
  детекторы списков + синтетической истории (по образцу `test_VIS02b.py::test_inv_vis44_*`). Структурный (fast).

## Математическая корректность
Математику курса задача не меняет. Вычислительные величины: (1) aspect `= viewBox_width / viewBox_height`
(то же, что VIS-05 Т.4, цели {3,0; 2,0; 1,8; 1,0} ± 0,1); (2) классификация «чужой цвет» — точное сравнение
hex (без допуска), как VIS-05 Т.3; (3) `tool_sha256`/`_env_hashes` — как в `figures/build.py` (sha256 по
`rel\0sha256(файл)\n`). Числа Ф.1 — из `reports/viz-figures.json` (замер), не руками; кодер воспроизводит их
детектором, расхождение — баг детектора/спеки, не «перебазирование под детектор». Правка палитры D4 (значения
токенов) — вне VIS-06 (решение заказчика, ADR 0047 вопрос 2).

## План изменений
1. Кодер: `figures/viz/build_preview.py` + генерация `figures/viz/preview.html` (Т.4);
   `tests/fixtures/viz-figures-pilot-baseline.json` (Т.2, каноническим детектором); `tests/test_VIS06.py`
   (VIS-17/18/50…54); `tests/test_ENV01.py` ALLOWED_RX; `tests/README.md`.
2. Кодер: `python figures/build.py --verify --lesson 6/7/9` (свежесть; без docker — зафиксировать skip) и
   пересборка отчёта `python -m pytest tests/test_VIZ_figures.py -m slow -q` → байт-равный артефакт.
3. Тестер: VIS-17/18/50…54 + детекторы (мутант завышения, мутант чужого цвета, изменённый байт TOOL_FILES,
   синтетические git-границы), регресс `test_VIZ_figures`/`test_VIS02b`/`test_VIS01`/`test_ENV01`/`test_ENV45`/
   `test_ENV58`, быстрый набор, slow-пересборка.
4. Ревьюер: PASS по критериям приёмки (не «тесты зелёные»). Один коммит `VIS-06: …`; форман — PROGRESS/бэклог.

## Риски и как их снять
- **Главный: TOOL_FILES/24 манифеста.** Снят решением Т.1 — VIS-06 не трогает `TOOL_FILES`, поэтому каскадной
  перевыгонки 24 нет, VIS-41/23 зелёные без ре-бейзлайна. Риск вернётся в VIS-07/VIS-08 (ввод `palette.data`/
  `prop_cycle` → перевыгонка 24), где и будет решаться.
- **«Перевыгонка 3» из бэклога невыполнима как перекраска.** Честно переопределено (Т.1): перевыгонка дала бы
  байт-равные манифесты (нет изменения пайплайна). В спеке и PROGRESS фиксируется расхождение с предпосылкой
  бэклога.
- **76/126 корпусных цветов не сводятся к 4 ролям.** Для пилота это 4 статичные фигуры (Ф.4); они остаются
  «честными» в отчёте и документируются (Т.2/Т.3), не скрываются через `allowed_extra_colors`. Сведение к 4
  ролям — VIS-07/VIS-08 (с правкой plot-кода на штрих/маркер).
- **`figures/viz/` и глоб манифестов.** Снят Ф.7/VIS-52: в `figures/viz/` нет `manifest.json`/`interact/`.
- **`preview.html` вес/оффлайн.** Относительные `<img>` (не инлайн SVG) → единицы КБ; внешних URL нет (ENV-01A);
  проверка структурная (VIS-51), headless-рендер не требуется.
- **VIS-16 база не пересчитывается.** Корпусная база `viz-figures-baseline.json` не меняется (фигуры не
  менялись); для пилота заводится отдельная попилотная фикстура (Т.2), корпусный храповик не трогается.
- **ENV-01E whitelist.** `figures/viz/*` покрыт `^figures/`; `specs/VIS-06.md`, `tests/test_VIS06.py`,
  `tests/fixtures/viz-figures-pilot-baseline.json`, `reports/*-VIS-06.md`, `reports/cycles/VIS-06-*` — новые
  пять строк (см. §Границы).

## Что НЕ делается
- Не перекрашиваются данные фигур (hex→hex) и не перевыгоняются занятия: полная семантическая перекраска D4
  требует правки ноутбуков (штрих/маркер/подпись как второй канал), что запрещено VIS-06; она — VIS-07
  (новые ячейки со стилем) + VIS-08 (раскатка).
- Не меняются: `figures/{runner,restyle,restyle_gif,fix_dark_svg,build,palette}.py`, `figures/rc/*`,
  `figures/style/*`, `figures/heavy.json`, `figures/interact.json`, `figures/timeouts.json`,
  `tests/exec_helpers.py`, манифесты/SVG/PNG `figures/<slug>/`, ноутбуки, `design/**`, `env/**`, `site/**`,
  ADR 0047 и прочие ADR, `tests/test_VIZ_figures.py`, `tests/viz-figures-config.json`,
  `tests/fixtures/viz-figures-baseline.json`, `tests/test_VIS01.py`, `tests/test_VIS02b.py`, ядра 03/07/12/15
  и П1–П2, `figures/<slug>/numbers.md`.
- Не вводится `palette.data`/`axes.prop_cycle` (правка `TOOL_FILES`) — это VIS-07/VIS-08.
- Не добавляются зависимости; скрипты/тесты — stdlib + pytest (как `fix_dark_svg.py`/`test_VIZ_figures.py`).

## Документация
- `docs/PROGRESS.md` (форман): VIS-06 done — пилот 06/07/09 уже почти семантический (4 «честных» чужих
  статичных фигуры из 19, 0 в interact), типоразмеры — VIS-02b, перекраска данных — VIS-07/08;
  `figures/viz/preview.html` для ревью заказчика; попилотная база `viz-figures-pilot-baseline.json`.
- `IMPROVEMENT-BACKLOG.md` (форман): статус VIS-06; в VIS-06 п. 1 пометка «перекраска seaborn-deep →
  семантическую палитру невозможна без правки ноутбуков — перенесено в VIS-07/08».
- `tests/README.md` — `test_VIS06.py` (+ строка про попилотную фикстуру и превью). ADR не требуется
  (решений заказчика нет; расхождение с предпосылкой бэклога фиксируется в PROGRESS/бэклоге).

## Открытые вопросы
Технические, не блокеры: (1) точный формат `viz-figures-pilot-baseline.json` (плоский `{slug: {критерий: n}}`
+ `foreign_color_exceptions: [{slug, cell, reason, hexes}]`) — кодер фиксирует, тестер сверяет числа Ф.1
детектором; (2) превью: пара PNG-heavy l09 (`TwqqpRb125sI`) — `<img>` на PNG-пару или пропуск (решает кодер,
важно «ровно все SVG-фигуры пилота» из VIS-51); (3) `--force`-прогон 3 занятий — не обязателен (cache-hit),
если кодер сделает для доказательства идемпотентности, манифесты обязаны остаться байт-равными.
