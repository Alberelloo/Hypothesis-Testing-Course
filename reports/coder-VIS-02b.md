# Отчёт кодера — VIS-02b: шрифт A в фигурах, типоразмеры D3, restyle* на palette.py, перевыгонка 24 занятий

**Задача:** VIS-02b (спека `specs/VIS-02b.md`; база границ `fcf9046` — закрывающий коммит VIS-02, коммит спеки
`d8f829e`; ветка `autonomous-merged`). **Статус:** реализовано в границах спеки Т.1–Т.7; полная перевыгонка
24 занятий выполнена, Docker-прогон целевых тестов зелёный (175 passed / 25 skipped; `test_ENV28` — 24 skip по
docker-id, `test_VIS02b::verify` — 1 skip по docker, как и предусмотрено спекой). Коммит один, сообщение:
`VIS-02b: шрифт A в фигурах (addfont/font.family), типоразмеры D3, restyle* на palette.py, перевыгонка 24 занятий, VIS-2/VIS-23 ре-бейзлайн; VIS-6 зелёный`.
`docs/PROGRESS.md`, `IMPROVEMENT-BACKLOG.md` — не трогались (только форман).

## Что сделано по пунктам спеки

### Т.1. Регистрация шрифта в фигурах (`figures/runner.py`, `SETUP_TEMPLATE`)

`figures/runner.py` (`SETUP_TEMPLATE`, строки 94–306): перед исполнением ячеек
- `font_manager.fontManager.addfont` для каждого `figures/fonts/*.ttf` (glob, сортировка);
- `plt.rcParams['font.family'] = 'Inter'`, `font.sans-serif = ['Inter', 'DejaVu Sans']`,
  `font.monospace = ['JetBrains Mono', 'DejaVu Sans Mono']`;
- mathtext переведён на тот же Inter: `mathtext.fontset='custom'`, `mathtext.rm/it/sf/cal='Inter'`,
  `mathtext.bf='Inter:bold'`, `mathtext.tt='JetBrains Mono'`, **`mathtext.fallback='None'`** — иначе
  расширяемые математические символы пишутся в SVG с `font-family: 'cmex10'` (проверено на л01 `c48-light.svg`
  до фикса: `families ["'Inter'", "'cmex10'"]`, после — только `"'Inter'"`); см. «Расхождения со спекой» п. 1;
- `figures/rc/matplotlibrc` **не менялся** — сохраняет ровно `svg.hashsalt: env09-pilot` и `svg.fonttype: none`
  (VIS-38 проверяет некомментарные строки файла); `svg.fonttype: none` сохраняется, текст в SVG — `<text>`.

### Т.2. Кегль: типоразмеры D3, правило `pt ≥ 13 × viewBox_width_pt / 900`

Механизм без правки ноутбуков — два уровня (оба в `SETUP_TEMPLATE`):

1. **Дефолт и перехват создания фигуры** (`runner.py:121–166`): `figure.figsize = (9, 5)` (одиночный, аспект 1,8)
   и `font.size = 9.5` + производные (`axes.titlesize`, `axes.labelsize`, `xtick.labelsize`, `ytick.labelsize`,
   `legend.fontsize`, `legend.title_fontsize`, `figure.titlesize`). `plt.figure` заменён обёрткой
   `_figure_font21`: перед созданием фигуры заново ставит `font.family/sans-serif/monospace` (важно: `sns.set_theme`
   сбрасывает `font.family` в `sans-serif`/Arial — 18 ноутбуков вызывают его в первой ячейке) и выставляет
   `font.size` и производные по фактической ширине: `pt = 13 × (figsize[0] × 72) / 900 = 1.04 × figsize[0]`
   (при отсутствии `figsize` — дефолт 9,5 pt, но не меньше правила). `plt.subplots` (`pyplot.py`: `fig = figure(**fig_kw)`)
   и всё, что создаёт фигуру через `plt.figure`/`plt.gca`/`plt.gcf` (в т.ч. `sns.histplot/kdeplot/heatmap/...`
   без `ax`), проходит через перехват; `sns.pairplot` строит сетку через `plt.subplots`. `TALL_ASPECT` и ноутбуки
   не менялись.
2. **Доводка по фактическому SVG на захвате** (`runner.py:200–286`, `_svg_font_ratio21` + `_enforce_min_font21`
   в `_capture_open`): после сохранения светлой SVG считается фактический `max font-size × 900 / viewBox_width`;
   если он < 13, все тексты фигуры масштабируются одним множителем (`13/ratio × 1.002`, иерархия кеглей
   сохраняется) и снимок пересохраняется (до 8 итераций; `figsize` не меняется). Это покрывает два случая,
   которые одним `rcParams` не закрыть (см. «Расхождения со спекой» п. 2–3):
   - фигуры с **явным `fontsize`** в ноутбуке при выключенных осях (л08 `show_procedure`/`draw_graph`:
     `ax.axis('off')`, все подписи и заголовки `fontsize=11/10/9`, `max font-size` был 11,0 при viewBox 977 pt →
     ratio 10,13);
   - фигуры, у которых `bbox_inches='tight'` **шире figsize** (л05 `c4411ef6d009`: figsize 17 in = 1224 pt,
     viewBox 1344,4 pt → ratio 11,84 при базе 17,68; л09 `gen039`: viewBox 1229,7 pt → ratio 12,94).
   Тот же путь применяется к кадрам interact (они снимаются через `_capture_open`).

**Доказательство на пилоте л06:** 7 light-SVG, все удовлетворяют VIS-6 (таблица ниже), шрифт — `Inter`;
светлая тема не деградировала (ENV-28 зелёный), `figsize` не менялись. **Покрытие `sns.*`:** все функции
seaborn проходят через `plt.figure`/`plt.gca`/`plt.subplots` (проверено прогоном л01 с 12 light-SVG, л02 с 19,
л08 с 17, где есть `sns.histplot/kdeplot/heatmap/boxplot/scatterplot/regplot/barplot/violinplot/pairplot`).
**Итог по корпусу:** 200 light-SVG из 24 занятий — нарушений VIS-6 нет, минимальный ratio 13,0004,
`font-family` во всех — `'Inter'` (см. ниже).

### Т.3. Перевод `restyle.py`/`restyle_gif.py` на `figures/palette.py`; `TOOL_FILES += palette.py`

- `figures/restyle.py` (строки 28–43): импорт `figures/palette.py` по пути через `importlib.util` (как
  `fix_dark_svg.py`); `DARK_TEXT/DARK_MUTED/DARK_BORDER/DARK_PLATE = _palette.*`; `_TOL` и детектор `"black"`
  остались (не палитра). Литералов палитры темы в файле нет.
- `figures/restyle_gif.py` (строки 32–45): `DARK_TEXT/DARK_BG = _palette.*`; числовые пороги алгоритма
  (`NEUTRAL_CHROMA`, `CORE_CHROMA`, `HUE_GAP_DEG`, `CORE_TIE`, `MIN_INK`) не тронуты.
- `figures/build.py:40`: в `TOOL_FILES` добавлена одна строка `'figures/palette.py'`.
- `figures/palette.py` не менялся (генерируется `design/build_tokens.py`).
- **Эквивалентность перевода доказана:** (а) старый `restyle.py` из `git show HEAD` и новый на одной и той же
  репрезентативной фигуре (линии, scatter, contour-подобные коллекции, `annotate` с bbox, `fig.text`, маттекст,
  legend) дают **побайтно одинаковый** dark-SVG (16 137 байт); множество функций совпадает (8 из 8 тел равны,
  добавлена только `_load_palette`); (б) старый и новый `restyle_gif.py` на всех 7 GIF дают побайтно одинаковый
  результат; для 6 GIF (кроме `l10_recursion` — генератор ENV-13) он равен существующим `-dark.gif`.

### Т.4. `tests/test_ENV46.py` — атрибуты модуля

`tests/test_ENV46.py:161–164`: `consts = {'DARK_BG': rg.DARK_BG, 'DARK_TEXT': rg.DARK_TEXT}` вместо
`ast.parse` + `ast.literal_eval`; неиспользуемый `import ast` удалён. Сверка с `--bg`/`--text` тёмной темы
`app.css` и `restyle_gif(исходник) == -dark.gif` для 6 GIF сохранены (ENV-94 не ослаблен).

### Т.5. Полная перевыгонка 24 занятий

Команда: `python figures/build.py --lesson <slug>` из корня репозитория (`build.py` сам поднимает
`course-tests:latest`; docker через системный python, т.к. `.venv-tests\Scripts\python.exe` в этой сессии не
получал доступ к docker-пайпу — см. «Расхождения со спекой» п. 5). Пилот л06 — первым, затем остальные; логи
каждого занятия — в `site_out/vis02b-logs/lesson-<slug>.log` (каталог ignored, не коммитится).

| Занятие | Старт | Конец | Время | rc |
|---|---|---:|---:|---:|
| l06 (пилот) | 14:42:37 | 14:44:04 | 87 с | 0 |
| l01 | 14:44:04 | 14:45:39 | 96 с | 0 |
| l02 | 14:45:39 | 14:48:46 | 186 с | 0 |
| l03 | 14:48:46 | 14:49:11 | 25 с | 0 |
| l04 | 14:49:11 | 14:52:53 | 223 с | 0 |
| l05 | 14:52:53 | 14:56:26 | 213 с | 0 |
| l07 | 14:56:26 | 14:57:19 | 53 с | 0 |
| l08 | 14:57:19 | 14:58:08 | 49 с | 0 |
| l09 | 14:58:08 | 14:59:49 | 101 с | 0 |
| l11 | 14:59:49 | 15:00:36 | 47 с | 0 |
| l12 | 15:00:36 | 15:05:17 | 281 с | 0 |
| l13 | 15:05:17 | 15:10:19 | 302 с | 0 |
| l14 | 15:10:19 | 15:11:43 | 84 с | 0 |
| l15 | 15:11:43 | 15:14:14 | 151 с | 0 |
| l16 | 15:14:14 | 15:15:02 | 47 с | 0 |
| l17 | 15:15:02 | 15:16:01 | 59 с | 0 |
| l10 | 15:16:01 | 15:30:40 | 879 с | 0 |
| p1 | 15:30:40 | 15:31:00 | 19 с | 0 |
| p2 | 15:31:00 | 15:31:09 | 9 с | 0 |
| p3 | 15:31:09 | 15:31:58 | 49 с | 0 |
| p4 | 15:31:58 | 15:32:36 | 38 с | 0 |
| p5 | 15:32:36 | 15:32:40 | 5 с | 0 |
| p6 | 15:32:40 | 15:32:46 | 6 с | 0 |
| p7 | 15:32:46 | 15:32:53 | 7 с | 0 |

**Итого:** 24 занятия, 3016 с = 50 мин 16 с (финальный проход; до него было два промежуточных прохода с
правками `SETUP_TEMPLATE`, их манифесты перезаписаны финальным проходом). После прохода:
- 24 `figures/<slug>/manifest.json` свежие: `tool_sha256 == _env_hashes(занятие)[2]` с `palette.py` в
  `TOOL_FILES`, `notebook_sha256` всех 24 равны sha256 ноутбуков и **не изменились** против `HEAD` (ENV-1),
  `requirements_sha256` = sha256 `tests/requirements-tests.txt`;
- `run-outputs.json` не изменились (выводы и числа от шрифта не зависят);
- изменено/добавлено/удалено в `figures/<slug>/`: 24 манифеста, 1240 SVG, 298 PNG в статусе git (включая кадры
  interact); `figures/l01/interact/c46__n__*` пересняты порогом ENV-47 как SVG-пара вместо PNG-пары (42 старых
  PNG удалены, 42 новых SVG: 40 кадров + ref-пара), все манифесты обновлены;
- `--verify` на хосте (проверено для l06 до финального прохода): `verify l06: key 40c7919103f8… OK`; в Docker
  `test_VIS02b::test_inv_vis41_verify_ok_without_rerun` — skip (нет docker в образе), `test_ENV28` — 24 skip.

### Т.6. Ре-бейзлайнинг тестов

- `tests/test_VIS01.py`:
  - VIS-2: `VIS2_FILE_EXCEPTIONS = frozenset()` (строка 82); `_py_literals` разрешает `"black"` только в
    `_is_black`/`_recolor_black_edges` `figures/restyle.py` (строки 342–347), в другой функции — литерал;
    `vis2_problems` (строки 396–411): «список исключений пуст», литерал → файл/строка/литерал, любой
    файл-исключение → нарушение; тест `test_inv_2_vis2_files_with_literals_are_empty_after_restyle_to_palette`
    (строка 421), детекторы (строки 434, 470) обновлены;
  - VIS-23а: `test_inv_5_vis23a_manifests_fresh_hashes` (строка 730) — 24 манифеста свежие: tool/notebook/
    requirements sha256 = текущим; детектор изменения байта `TOOL_FILES` (строка 749) сохранён;
  - VIS-23б: `vis23b_problems(tool_files)` (строка 764) — позитивное требование «`figures/palette.py` в
    `build.TOOL_FILES`»; тест (772) и перевёрнутый детектор «без palette.py — нарушение» (779);
  - VIS-23в/г/д, VIS-22, VIS-24 не менялись.
- `tests/test_ENV46.py`: ENV-94 переведён на атрибуты модуля (строки 161–164).
- `tests/test_ENV01.py`: `ALLOWED_RX` дополнен строками `^tests/test_VIS02b\.py$`,
  `^reports/(coder|tester|reviewer)-VIS-02b\.md$`, `^reports/cycles/VIS-02b-.*\.json$` и комментарием (строки
  956–961); `^specs/VIS-02b\.md$` уже была.
- `tests/test_VIS02b.py` — новый файл: инварианты VIS-6 (кегль и font-family 24 занятий + детектор), VIS-38
  (структура SETUP_TEMPLATE/matplotlibrc + исполняемость addfont/findfont и доводка кегля на фигуре с явным
  `fontsize=11` + детектор), VIS-39 (константы restyle* = palette.py = токенам, нет литералов; детекторы
  подмены palette.py и возврата литерала), VIS-40 (palette.py в TOOL_FILES; изменение байта любого файла
  TOOL_FILES меняет `_env_hashes[2]`), VIS-41 (24 свежих манифеста; `--verify` skip без docker), VIS-42
  (test_ENV46 без `literal_eval`, ENV-94 сохранён: 6 GIF, палитра = app.css), VIS-43 (в диффе нет `*.ipynb`,
  notebook_sha 24 манифестов = источникам), VIS-44 (границы диффа `d8f829e..<закрывающий>` ⊆ разрешённых,
  «Не входит» нет; детекторы списков, синтетической истории и заморозки закрывающего коммита).
- `tests/README.md`: добавлена строка `tests/test_VIS02b.py` (строка 172); в строке `test_VIS01.py` обновлено
  описание VIS-2 и VIS-23а/б под VIS-02b.

### Т.7. Учётные файлы — форман

`docs/PROGRESS.md`, `IMPROVEMENT-BACKLOG.md`, ADR 0047 не трогались.

## Проверки (дословные последние строки)

1. **Целевой Docker-прогон** (команда задания; образ `course-tests:latest`, `-m "not slow"`,
   `-p no:cacheprovider`, `-rfEs`; выполнен на дереве с закрывающим коммитом — см. «Расхождения» п. 4; в
   репозитории-клоне `site_out/vis02b-verify-repo`, закрывающий коммит `0c65bd0`, дерево файлов идентично
   рабочему):

```
SKIPPED [1] tests/test_VIS02b.py:559: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [24] tests/test_ENV28.py:262: build.py --verify сверяет id docker-образа
175 passed, 25 skipped in 360.10s (0:06:00)
```

   До закрывающего коммита тот же прогон в рабочем дереве: `1 failed, 174 passed, 25 skipped in 338.43s` —
   единственное падение `test_ENV34e_b.py::test_env163_bundle_matches_source_for_same_materials`: фикстура
   экспорта клонирует `HEAD` (`git clone`), а фигуры в `HEAD` ещё старые; после закрывающего коммита зелёный.
   `test_ENV28` — 24 skip по docker-id (норма), `test_VIS02b::verify` — 1 skip по docker (норма).

2. **Нативный генератор токенов** (`$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe design\build_tokens.py --check`):

```
design/tokens.json: OK
tokens rc=0
```

3. **Нативная сборка сайта** (`$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe site\build_site.py`, после
   Docker-прогона, не одновременно):

```
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 510
site rc=0
```

4. **Утечки `http.server 8010`:** не обнаружено (`Get-CimInstance Win32_Process`, фильтр по CommandLine);
   найдены только два давних процесса `http.server 8765` (запущены до этой сессии, не трогались).

5. **Границы:** `git status --porcelain -uall` рабочего дерева — 1572 пути (с этим отчётом), все в `figures/**`,
   `tests/**`, `reports/**`; тесты VIS-44 (`outside_allowed`/`in_forbidden`, списки и синтетическая история) и ENV01E
   (белый список) зелёные. Ноутбуки, `figures/palette.py`, `fix_dark_svg.py`, `fonts/**`, rc, `style/**`,
   `env/**`, `design/**`, `site/**`, `docs/decisions/**`, `tests/test_ENV28/V8/ENV34e_b/ENV56b` — не менялись.

## Файлы и строки

| Файл | +/− |
|---|---|
| `figures/runner.py` | +119 / −4 (`SETUP_TEMPLATE`: addfont/family/mathtext, типоразмеры, перехват `plt.figure`, доводка кегля на захвате) |
| `figures/restyle.py` | +18 / −5 (импорт palette.py, `DARK_*` из palette) |
| `figures/restyle_gif.py` | +14 / −3 (импорт palette.py, `DARK_TEXT/DARK_BG` из palette) |
| `figures/build.py` | +1 / −0 (`'figures/palette.py'` в `TOOL_FILES`) |
| `tests/test_VIS01.py` | +85 / −72 (VIS-2, VIS-23а/б ре-бейзлайн) |
| `tests/test_ENV46.py` | +2 / −4 (ENV-94 на атрибуты модуля) |
| `tests/test_ENV01.py` | +6 / −1 (`ALLOWED_RX`) |
| `tests/README.md` | +2 / −1 (строка `test_VIS02b.py`, описание VIS-2/23) |
| `tests/test_VIS02b.py` | новый, VIS-6, VIS-38…VIS-44 + границы |
| `reports/coder-VIS-02b.md` | этот отчёт |
| `figures/<slug>/` ×24 | 24 `manifest.json`, 1240 SVG, 298 PNG (в т.ч. `interact/*`; 42 старых PNG удалены, 43 новых SVG-кадра l01), `run-outputs.json` не изменились |

Файлы из `TOOL_FILES` (`palette.py`, `rc/matplotlibrc`, `style/dark.mplstyle`, `heavy.json`, `interact.json`,
`timeouts.json`, `tests/exec_helpers.py`) и запрещённые спекой пути не менялись; `style/light.mplstyle` не
менялся (не понадобилось).

## Фактические кегли и шрифты в новых SVG (выборка, `viewBox` и `font-size` — из файлов)

| Файл | viewBox width, pt | max font-size, pt | ratio (×900/w) | font-family |
|---|---:|---:|---:|---|
| `figures/l06/b11-weekly-light.svg` | 920.96 | 13.52 | 13.212 | `'Inter'` |
| `figures/l06/viz_expectation-light.svg` | 1060.82 | 15.60 | 13.235 | `'Inter'` |
| `figures/l01/c48-light.svg` | 991.30 | 17.34 | 15.742 | `'Inter'` |
| `figures/l05/c4411ef6d009-light.svg` | 1422.98 | 20.58 | 13.016 | `'Inter'` |
| `figures/l08/1LG56Kw_mIZq-light.svg` | 977.00 | 14.14 | 13.026 | `'Inter'` |
| `figures/l09/gen039-light.svg` | 1235.18 | 17.85 | 13.008 | `'Inter'` |
| `figures/l10/l10-recursion-steps-1-light.svg` | 642.33 | 10.00 | 14.011 | `'Inter'` |
| `figures/p6/cell-017-light.svg` | 920.72 | 13.52 | 13.216 | `'Inter'` |
| `figures/l12/gen017-light.svg` | 991.53 | 14.56 | 13.216 | `'Inter'` |

Корпус: 200 light-SVG (24 занятия) — `bad 0`, минимальный ratio 13.0004; `font-family` во всех — только
`'Inter'` (включая маттекст). Геометрия против `HEAD` (старые фигуры): л06 `b11` 921.95×272.95 → 920.96×272.38
(−0,11% / −0,21%), `viz_expectation` 1065.80×304.56 → 1060.82×306.00 (−0,47% / +0,47%); л05 `c4411ef6d009`
1271.31×330.00 → 1422.98×328.67 (+11,93% / −0,40%); л08 `1LG56Kw_mIZq` 979.49×266.20 → 977.00×268.83
(−0,25% / +0,99%); л09 `gen039` 1210.09×315.83 → 1235.18×307.02 (+2,07% / −2,79%); л01 `c48` 993.91×342.98 →
991.30×340.39 (−0,26% / −0,76%). `figsize` в ноутбуках не менялись; меняется только tight-bbox SVG.

## Расхождения со спекой

1. **Маттекст и `font-family: 'Inter'`.** Т.1 не упоминает mathtext. Без настройки маттекст пишется
   `font-family: 'DejaVu Sans'` (старое поведение), а при `mathtext.fontset='custom'` расширяемые символы
   получают `'cmex10'` — это нарушило бы VIS-6 («font-family без 'Inter' — нарушение») на части SVGs. Добавлено
   `mathtext.fontset='custom'`, `mathtext.rm/it/sf/cal='Inter'`, `mathtext.bf='Inter:bold'`,
   `mathtext.tt='JetBrains Mono'` и `mathtext.fallback='None'`; после этого маттекст в SVG — только `'Inter'`
   (проверено на л01 `c48`, л06, л10, всех 200 light-SVG).
2. **Явный `fontsize` в ноутбуках (л08).** Перехват `plt.figure`/`plt.subplots` + `rcParams` не влияет на
   явные `fontsize=11/10/9` в `show_procedure`/`draw_graph` при `ax.axis('off')`: max font-size был 11,0 →
   ratio 10,13 (VIS-6 красный). Спека допускает расширение перехвата; добавлена доводка на захвате
   (`_enforce_min_font21`): все тексты фигуры масштабируются до выполнения правила по фактическому SVG
   (иерархия кеглей сохраняется, figsize не меняется). Это идёт дальше буквы Т.2 («выставляет font.size и
   производные перед созданием осей»), но без правки ноутбуков и без ослабления VIS-6.
3. **`bbox_inches='tight'` шире figsize (л05, л09).** Правило по `figsize[0] × 72` не гарантирует VIS-6, если
   tight-bbox выходит за figsize: л05 `c4411ef6d009` — figsize 17 in (1224 pt), viewBox 1344,4 pt при базе
   17,68 → ratio 11,84; л09 `gen039` — ratio 12,94. Та же доводка на захвате по фактическому `viewBox`
   поднимает кегль до ≥13 (итог 13,016 и 13,008); viewBox при этом меняется (л05 +11,93% по ширине к пустой
   базе, л09 +2,07%) — это неизбежное следствие requirement «≥13 px в колонке 900 px» и `tight`-bbox; `figsize`
   и структура фигур не менялись.
4. **`test_ENV34e_b` и закрывающий коммит.** Фикстура `exported` делает `git clone` (т.е. читает `HEAD`);
   до закрывающего коммита в `HEAD` ещё старые фигуры, поэтому единственное падение пред-коммитного прогона —
   `test_env163_bundle_matches_source_for_same_materials` (расхождение кадров interact). На дереве с
   закрывающим коммитом (копия репозитория, коммит `0c65bd0` с тем же набором файлов) — `175 passed, 25 skipped`.
5. **Python для `build.py`.** В этой сессии `.venv-tests\Scripts\python.exe` получал `permission denied` при
   доступе к docker-пайпу (при этом системный `python` — Python 3.13 — и прямая команда `docker` работают;
   `figures/build.py` — только stdlib). Перевыгонка запускалась системным `python figures\build.py --lesson N`;
   это не меняет результат (`build.py` поднимает тот же `course-tests:latest`).
6. **Дефолт для фигур без `figsize`.** Выбрано `figsize=(9, 5)` (одиночный аспект 1,8) и `font.size=9.5`
   (одиночный D3); по правилу от ширины 9 in было бы 9,36, но типографский типоразмер одиночного — 9,5 pt.
   45 фигур без явного `figsize` получают новый дефолт (геометрия их SVG меняется — это предусмотрено Т.2:
   дефолт действует на фигуры без `figsize`).
7. **`figures/l01/interact`:** при перевыгонке кадры `c46` сняты как SVG-пара (порог ENV-47 `svg_call_mb`
   1,5 МБ пройден после смены шрифта), 42 старых PNG удалены; манифест обновлён, `build.py --verify` проверяет
   соответствие sha256.

## Что не завершено

Нет. Вне границ кодера остались только учётные файлы: форман обновляет `docs/PROGRESS.md`, статус
`IMPROVEMENT-BACKLOG.md` (VIS-02b → done; в VIS-02 п. 3–4 — ссылка на VIS-02b) и при необходимости переносит
`VIS-7` на VIS-06. `specs/VIS-02b.md` не правился.

---

## Круг 2 (2026-12-18)

**Причина.** Тестер VIS-02b дал ALL_PASS по инвариантам VIS-02b, но нашёл два регресса вне границ задачи:
1. `tests/test_ENV58.py::test_inv_58_2_manifest_matches_notebook_and_files` — эталон `C101_SHA256` байтов
   `figures/l02/c101-{light,dark}.svg` устарел после перевыгонки под шрифт Inter (прежние значения — байты
   `c100-*.svg` эпохи ENV-58a);
2. `tests/test_ENV45.py::test_env45_js_classifies_by_one_threshold_and_the_customer_example_is_tall` — пример
   заказчика `l01:Gf7CoFW24qyR-1` стал aspect 1,6341 (tight-bbox при Inter) при `TALL_ASPECT = 1.6`; класс
   сменили 3 объекта (он и `l16:gen012` `τ__1`/`τ__2`). Анализ — `reviews/visual-style/env45-retint.md`.
   **Заказчик 2026-12-18 выбрал `TALL_ASPECT = 1,65`** (вариант B анализа; 8:5 = 1,6 — значение до смены шрифта).

**Правки.**
- `env/js/render.js`: `const TALL_ASPECT = 1.6;` → `const TALL_ASPECT = 1.65;`; комментарий блока ENV-45 переписан:
  убрано «(8:5)», добавлено «Порог 1,65 — решение заказчика 2026-12-18 (круг 2 VIS-02b): после перехода фигур
  на шрифт Inter пример заказчика l01:Gf7CoFW24qyR-1 стал 1,634 по tight-bbox, и порог 1,6 (8:5) перестал считать
  его tall». Условие `aspect < TALL_ASPECT ? 'tall' : 'wide'` не менялось; других вхождений `TALL_ASPECT` в
  `env/js/render.js` нет; `1.6` в `env/css/app.css` — комментарий ENV-45 (файл не трогался по границам) и
  несвязанные `1.6rem/em`; блок 62vh от числа не зависит.
- `tests/test_ENV58.py`: `C101_SHA256` = light `e575a4ca81e20a6bb6a63988a0571b4908d2a62589aad1538901c7cc87859304`,
  dark `a822d4626ea34ead1c9be028bbbb3b4f4350296a09ad35590594e37cbc6e3aff` (сверено sha256 файлов и
  `figures/l02/manifest.json`); комментарий — ре-бейзлайн круга 2 после перехода на шрифт Inter; старых sha256
  в репозитории больше нет.
- `tests/README.md`: добавлена строка истории правок про круг 2; в описании `test_VIS01.py` — «ревизия 8».
- `tests/test_VIS01.py` (дополнение ведущего из-за ревизии 8 ADR 0047, внесённой архитектором в параллель):
  VIS-22 — «ревизия 7» → «ревизия 8» в шапке, докстрингах, комментарии и проверке (стр. 1, 31, 691, 694, 698);
  статус «принято», слово «утверждён» и раздел «Решения заказчика» проверяются по-прежнему.
- `docs/decisions/0047-visual-language.md`, `specs/VIS-02b.md` — правки архитектора (ревизия 8,
  `TALL_ASPECT = 1,65`), включены в коммит круга 2.
- `tests/test_ENV45.py` не менялся: порог читается из `render.js` (`_threshold`), при 1,65 тест зелёный.

**Проверки (дословно).**

1. Утечки `http.server 8010` (`Get-CimInstance Win32_Process`, фильтр по CommandLine): не обнаружено.

2. Первый полный прогон задания (`tests/test_ENV45.py tests/test_ENV58.py tests/test_VIS02b.py
   tests/test_VIS01.py tests/test_ENV27.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider -rfEs`)
   до ре-бейзлайна VIS-22: единственное падение — `test_VIS01.py::test_inv_4_vis22_adr_is_accepted_with_decisions`
   (ADR 0047 уже ревизия 8 от архитектора, тест ждал «ревизия 7»; к правкам круга 2 отношения не имеет):

```
1 failed, 109 passed, 4 skipped in 245.63s (0:04:05)
```

3. Точечный прогон правленых тестов:

```
tests/test_ENV45.py::test_env45_js_classifies_by_one_threshold_and_the_customer_example_is_tall PASSED [ 50%]
tests/test_ENV58.py::test_inv_58_2_manifest_matches_notebook_and_files PASSED [100%]

============================== 2 passed in 41.56s ==============================
```

4. Прогон после ре-бейзлайна VIS-22 (`tests/test_VIS01.py tests/test_ENV45.py tests/test_ENV58.py -q -m "not slow"`):

```
50 passed, 3 skipped in 50.39s
```

(3 skip — headless-тесты ENV-45 без браузера, `tests/test_ENV26.py:371`.)

5. Итоговый полный прогон того же набора задания после всех правок:

```
SKIPPED [3] tests/test_ENV26.py:371: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
SKIPPED [1] tests/test_VIS02b.py:651: build.py --verify сверяет id docker-образа (нужен docker)
110 passed, 4 skipped in 253.89s (0:04:13)
```

`test_ENV45.py::test_env45_js_classifies_by_one_threshold_and_the_customer_example_is_tall` — зелёный
(входит в 110 passed).
