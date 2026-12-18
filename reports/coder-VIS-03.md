# Отчёт кодера — VIS-03: библиотека архетипов `course_viz` + демо-ноутбук

**Задача:** VIS-03 (спека `specs/VIS-03.md`; ветка `autonomous-merged`; база границ `9554937` — закрывающий
коммит VIS-06, старт `4870fb7` — коммит спеки VIS-03). **Статус:** реализовано в границах спеки Т.1–Т.5.
24 ноутбука корпуса, `figures/<slug>/`, `TOOL_FILES`, `design/**`, `env/**`, `site/**`, ADR, `tests/test_VIS01.py`,
`test_VIS02b.py`, `test_VIZ_figures.py`, `test_VIS06.py`, `tests/viz-figures-config.json`,
`tests/fixtures/viz-figures-*.json`, `reports/viz-figures.json`, бэклог и `docs/PROGRESS.md` не менялись.
Перевыгонка не запускалась. Коммит один, сообщение: `VIS-03: библиотека архетипов course_viz (ядро, 8 архетипов,
демо figures/viz/demo.ipynb + 16 SVG), tests/test_VIS03.py (VIS-8…VIS-11, VIS-55…VIS-59), nb_allowed для demo.ipynb`.

## Что сделано по пунктам спеки

### Т.1. Пакет `course_viz/` — самодостаточный, без статистики, без дублирования значений

Модули: `course_viz/__init__.py` (публичный API, `__version__ = "0.1.0"`), `course_viz/_tokens.py` (однократное чтение
`design/tokens.json`; точечный доступ `token_path`), `course_viz/core.py`, `course_viz/archetypes.py`.
Зависимости: stdlib (`json`, `pathlib`, `re`), `numpy`, `matplotlib`; `scipy`/`pandas`/`statsmodels` не импортируются,
`numpy.random` не используется (VIS-11). Литералов `#rrggbb` в `course_viz/*.py` нет (тест
`test_core_no_hex_literals_and_reads_tokens`); hex-значения — только из `design/tokens.json` (`palette.data`,
`themes.light/dark`, `figure.light`, `roles.figure.dark`, `roles.mplstyle.*`). Шрифты —
`figures/fonts/*.ttf` через `font_manager.addfont`. `figures/runner.py`, `restyle.py`, `palette.py`, `build.py`
не импортируются (AST-проверка VIS-8: корни импортов ⊆ stdlib+numpy+matplotlib+seaborn). Импорт
`import course_viz` работает из корня нативно (`.venv-tests`, rc 0) и в образе `course-tests` без установки пакета.

### Т.2. Ядро `course_viz.core`

- `setup(theme='light')` — `addfont` всех `figures/fonts/*.ttf`, `font.family='Inter'`, `font.sans-serif`
  `['Inter','DejaVu Sans']`, `font.monospace` JetBrains Mono, mathtext = Inter (`fallback='None'`);
  роли темы из `roles['mplstyle.<тема>']` (light: `figure.light.text/axes-edge/tick/grid/face`; dark: `themes.dark.*`,
  фон `none`), `legend.edgecolor` = `border`; `axes.prop_cycle = [h0, h1, target, neutral]`; `svg.fonttype='none'`,
  `svg.hashsalt='course-viz'`; дефолтный размер `single` и кегль D3. Идемпотентна (повторный вызов — без ошибок).
- `fig(kind='single') -> (Figure, Axes)` — `wide3` (9×3), `wide2` (9×4.5), `single` (9×5), `square` (5×5); кегль
  `13 × width_in·72 / 900` (для 9×5 — 9,36 pt); чужая форма — `KeyError`.
- `color(role)` — `h0|h1|target|neutral` из `palette.data`; роли темы `text|muted|border|bg|plate` по текущей теме
  (light: `figure.light.text`, `themes.light.muted`, `figure.light.grid`, `figure.light.face`, `themes.light.bg-soft`;
  dark: `themes.dark.text/muted/border/bg/bg-soft` по карте `roles.figure.dark`); чужая роль — `KeyError`.
- `title_takeaway(ax, text, **kw)` — `set_title(loc='left', color=text, fontweight='semibold')`.
- `stamp_assumption(ax, text, **kw)` — подпись мелким текстом (0,85 кегля) в `ax.transAxes` под областью данных
  (y=-0,18), цвет `muted`.
- `log_axis(ax, which='x', ticks=None)` — лог-шкала + «(лог. шкала)» в подписи, `minorticks_off`, опциональные тики.
- `legend_outside(ax_or_fig, **kw)` — `bbox_to_anchor=(1.01, 1.0)`, `loc='upper left'`, без рамки.
- `save_pair(fig, stem, formats=('svg',)) -> list[Path]` — светлая SVG с белым фоном (`facecolor=bg`), пост-проход
  кегля: `max font-size × 900 / viewBox_width ≥ 13` со масштабированием текстов фигуры и пересохранением (до 8 итераций),
  затем перекраска только ролей темы (light→dark; данные не трогаются) и тёмная SVG с `transparent=True`;
  `metadata={'Date': None}`; возвращает `[<stem>-light.svg, <stem>-dark.svg]`.

### Т.3. Архетипы `course_viz.archetypes` (8 функций)

Все принимают готовые массивы/списки, рисуют на `fig(kind)` при `ax=None`, возвращают `Figure`, при `save=<stem>`
пишут пару light/dark через `save_pair`. Обязательные подписи и роли — по таблице Т.3:

| функция | размер | обязательные элементы |
|---|---|---|
| `two_bells(dist0, dist1, threshold=None, labels=('H0','H1'))` | wide2 | кривые H0 (`h0`) / H1 (`h1`), пунктир порога (`neutral`), заливки α (H0 за порогом), β (H1 до порога), мощность (H1 за порогом); title «…мощность = площадь под H1 за порогом», оси `θ`/`плотность`, `stamp_assumption`, `legend_outside` |
| `power_curve(n, power, mde=None, target=0.8)` | wide2 | кривая (`h0`), горизонталь цели (`target`, пунктир), вертикаль точки достижения (`neutral`), оси `n`/`мощность`, `log_axis('x')` при n на декады (max/min ≥ 10), `legend_outside` |
| `design_plane(n_grid, mde_grid, power_grid, point=None)` | square | `contourf` две зоны (`h0`→`target`), линия уровня (`neutral`, пунктир), `colorbar`, точка «текущий дизайн» (`h1`), оси `n`/`MDE`, `stamp_assumption` |
| `aa_barometer(labels, fpr, nominal=0.05)` | wide2 | столбики `h1` при > α, иначе `h0`; линия α (`target`, пунктир); оси `метод`/`доля ложных срабатываний`, `stamp_assumption`, `legend_outside` |
| `trajectory_boundary(t, stat, boundary)` | wide2 | траектория (`h0`), граница (`h1`, пунктир), точки пересечений (`h1`), оси `доля данных`/`статистика`, `stamp_assumption`, `legend_outside` |
| `forest(estimates, ci_low, ci_high, labels=None, pooled=None)` | single | точки+интервалы (`h0`), ромб общего эффекта (`h1`; скаляр или (est, lo, hi)), линия нуля (`neutral`), ось `эффект`, `legend_outside` |
| `effect_ci(estimates, ci_low, ci_high, labels=None, threshold=None)` | single | точки+интервалы (`h0`), порог (`target`, пунктир; по умолчанию 0), title «Вывод — интервал, не p…», ось `эффект`, `legend_outside` |
| `funnel(effect, se, contour=None)` | single | точки (`h0`), контуры воронки (`neutral`, пунктир; `contour` — dict `{center, curves}` или список пар), вертикаль общего эффекта (`h1`), ось SE инвертирована, оси `эффект`/`SE`, `stamp_assumption`, `legend_outside` |

Пакет не считает статистику: порог/границы/интервалы/эффекты/мощности/FPR приходят готовыми; `two_bells`
принимает готовую кривую `(x, плотность)` или выборку (плотность — детерминированная гистограмма numpy, без
случайности); при `threshold=None` порог берётся как точка пересечения переданных кривых (геометрия, не проверка
гипотезы; демо передаёт порог готовым). `design_plane` использует дискретную `ListedColormap` `[h0, target]`
(две зоны, граница 0,8) и линию уровня `neutral`: непрерывная интерполяция `h0→target` породила бы hex вне
`design/tokens.json` и нарушила бы VIS-9.

### Т.4. Демо-ноутбук и генератор

- `figures/viz/build_demo.py` (stdlib + numpy + matplotlib, импортирует `course_viz`): 8 builders готовых данных
  с фиксированным `SEED = 20261218` (`np.random.default_rng` — в генераторе, не в пакете) и формульными массивами;
  `render(name, builder=None, save=None)`; `main()` пишет 16 `figures/viz/demo-<имя>-{light,dark}.svg`
  (плоская раскладка) и печатает `course_viz demo: архетипов 8, SVG 16`. Два прогона байт-равны (проверено
  `Get-FileHash` всех 16 SVG и тестом `test_build_demo_is_deterministic`).
- `figures/viz/demo.ipynb` (вне корпуса): 20 ячеек — markdown-введение, setup (`%matplotlib inline`, импорт
  `course_viz` и `build_demo`, `setup('light')`), 8 пар «markdown + код» (светлая тема inline, 8 `image/png`
  в outputs, `execution_count` 1…10), markdown со ссылками на 16 SVG-файлов (тёмные пары + светлые), финальная
  ячейка со списком и счётчиком (`SVG демо: 16 (светлых 8, тёмных 8)`). Исходник 8 606 Б, после исполнения
  `nbconvert` — **377 219 Б** (outputs с 8 `image/png`); исполнен в Docker `course-tests` командой
  `python -m nbconvert --to notebook --execute --inplace figures/viz/demo.ipynb` (nbconvert 7.17.2 в образе;
  `%matplotlib inline` обязателен — без него ядро берёт Agg и `plt.show()` не даёт outputs). `figures/viz/`
  без `manifest.json`, `interact/`, `demo.html`.
- 16 SVG: суммарно 327 640 Б; чужих цветов нет (`foreign_colors_in_text == []` при `allowed_extra_colors == []`);
  `font-family` — только Inter; `max font-size × 900 / viewBox_width` = 13,009…14,333 (≥ 13).

### Т.5. Тесты и учётные файлы

- `tests/test_VIS03.py` (963 строки): VIS-8 (импорт в процессе + Docker при наличии docker; AST корней импортов;
  детектор), VIS-9 (16 SVG через канонический `foreign_colors_in_text`/`token_colors`/`load_config`; детектор),
  VIS-10 (8 архетипов × `save=<tmp>/<имя>` → 16 файлов; геометрия = viewBox + число `<path>` + мультимножество
  текстов `<text>`; цвета данных совпадают и ⊆ хроматической части `palette.data`; роли `text` light/dark
  различаются; детекторы подмены текста/пути/цвета данных/роли), VIS-11 (AST: импорты, scipy/statsmodels/pandas,
  `numpy.random`/`np.random.*`, Name-алиас random; детектор по мутантам `stats.ttest_ind`, `np.random.normal`,
  `np.random.default_rng`, `from numpy import random`, `import numpy.random as rnd`, `pandas`, `statsmodels`,
  `import numpy as rnd; rnd.random`), VIS-55 (TOOL_FILES/`figures/<slug>/` не в диффе, `tool_sha256` и
  `notebook_sha256` 24 манифестов = источникам, детектор изменённого байта на копии дерева + детектор путей),
  VIS-56 (MANIFESTS VIS-01 == 24, ноутбуков корпуса 24, слагов отчёта VIS-05 == 23, demo.ipynb/16 SVG не
  добавляют манифеста/слага; детектор), VIS-57 (`figures/viz/` без `manifest.json`/`interact/`/`demo.html`,
  глоб манифестов == 24; детектор через `test_VIS06.viz_dir_problems`), VIS-58 (`vis6_problems` для 8 light,
  Inter для 8 dark; детектор), VIS-59 (границы с BASE/START/INHERITED_PATHS, детекторы списков, синтетической
  истории, заморозки закрывающим коммитом, учёта унаследованных путей). Дополнительно — тесты ядра T.1/T.2/T.4:
  нет hex-литералов, роли/`KeyError`, размеры D3 и кегль, `title_takeaway`/`stamp_assumption`/`log_axis`/
  `legend_outside`, `save_pair` из одной фигуры, приём выборок `two_bells`, детерминизм генератора.
- `tests/test_ENV01.py`: в `ALLOWED_RX` добавлены 3 недостающие строки (`^tests/test_VIS03\.py$`,
  `^reports/(coder|tester|reviewer)-VIS-03\.md$`, `^reports/cycles/VIS-03-.*\.json$`; `^specs/VIS-03\.md$` и
  `^course_viz/` уже были в коммите спеки) и точечно расширен `nb_allowed` на `figures/viz/demo\.ipynb$`.
- `tests/README.md`: строка про `tests/test_VIS03.py`; `course_viz` в `TOOL_FILES` не добавлялся.

## Расхождения со спекой и решения

1. **VIS-10 «мультимножество `<path>`/`<text>` light == dark».** Побайтное равенство `<path d>` не выполняется
   даже в корпусных парах (matplotlib для тёмной фигуры с `facecolor=none` дописывает явную закрывающую
   `L`-линию вместо `z`: проверено на `figures/l06/b11-weekly-{light,dark}.svg`, 4 пути из 115 различаются).
   Тест сравнивает `viewBox`, число `<path>` и мультимножество текстов `<text>` (как ENV-58c-3 «наборы текстов
   в паре равны»); для демо совпадает всё, `viewBox` в паре одинаков.
2. **VIS-10 «данные (не-ахроматические цвета) совпадают».** В тёмной теме `themes.dark.text` (`#e8eaed`) и
   `themes.dark.muted` (`#9aa3af`) сами не ахроматичны, поэтому «не-ахроматический» набор в dark содержит
   роли темы. Тест исключает hex ролей темы соответствующей темы и сравнивает остаток; он равен и ⊆
   `palette.data` (хроматические `h0/h1/target`). `neutral` (`#7f7f7f`) ахроматичен и в сравнение данных не входит.
3. **`design_plane`: «шкала h0→target».** Непрерывный `LinearSegmentedColormap` дал бы промежуточные hex,
   не входящие в `tokens.json`, и нарушил бы VIS-9. Использованы две зоны `ListedColormap([h0, target])`
   с границей 0,8 и линия уровня `neutral`; colorbar подписан «мощность».
4. **`two_bells`: вход «выборки».** Плотность выборки — детерминированная `np.histogram(density=True)` (numpy,
   без `np.random`/scipy); демо и основные тесты передают готовые кривые `(x, плотность)` и готовый порог.
   При `threshold=None` порог — точка пересечения переданных кривых (геометрия; Т.3 «порог передаётся готовым»
   соблюдён в демо и тестах).
5. **Способ исполнения ноутбука.** `nbconvert 7.17.2` есть в образе `course-tests` (проверено
   `python -c "import nbconvert"`); выполнение — `python -m nbconvert --to notebook --execute --inplace`;
   outputs получены исполнением (8 `image/png` + 2 stream), не набраны.
6. **Точка в подсчёте путей VIS-8.** Ожидаемый список модулей в тесте VIS-8 — `__init__.py`, `_tokens.py`,
   `archetypes.py`, `core.py` (`_tokens.py` предусмотрен спекой; T.1).
7. **`test_Q05.py::test_inv_4_corpus_imports_are_in_requirements`.** На рабочем дереве до коммита падает на
   `course_viz` (`_corpus_imports_are_in_requirements`: `course_viz` ещё не отслеживается `git ls-files`, поэтому
   `repo_local_modules()` его не видит); после коммита `course_viz/__init__.py` отслеживается и пакет
   определяется локальным (Ф.1 спеки). Проверено после коммита (см. «Проверки»).

## Проверки

- Docker-контур (`course-tests:latest`, `-w /work`, `-m "not slow"`, `-p no:cacheprovider`):
  `tests/test_VIS03.py tests/test_ENV01.py tests/test_VIS06.py tests/test_VIZ_figures.py tests/test_VIS02b.py` —
  **112 passed, 5 skipped in 245.00s** (skip: docker-id в VIS-6-подобных `--verify` и импорт Docker изнутри
  контейнера); `rc=0`.
- `tests/test_VIS01.py tests/test_Q05.py` (Docker, до коммита): 66 passed, 1 failed, 2 deselected —
  единственное падение `test_inv_4_corpus_imports_are_in_requirements` из-за неотслеживаемого `course_viz`
  (см. п. 7); `test_VIS01.py` — зелёный.
- После коммита (Docker, `-m "not slow"`, `-p no:cacheprovider`):
  `tests/test_VIS03.py tests/test_ENV01.py tests/test_Q05.py::test_inv_4_corpus_imports_are_in_requirements` —
  **54 passed, 1 skipped in 141.53s**, `rc=0` (VIS-59 с закрывающим коммитом и полным диффом; INV-4 Q05 с
  отслеживаемым `course_viz/` зелёный).
- Нативно (`.venv-tests`, `PYTHONUTF8=1`): `python figures/viz/build_demo.py` → rc 0,
  `course_viz demo: архетипов 8, SVG 16`, два прогона байт-равны; `python design/build_tokens.py --check` →
  `design/tokens.json: OK`, rc 0; `python site/build_site.py` → `env: lessons 24, slides 510`, rc 0;
  `python -c "import course_viz"` → `import ok 0.1.0`.
- Утечки: процессов `http.server` на 8010 нет (проверено `Get-CimInstance Win32_Process`; чужие процессы на
  8765 не трогались).
- `reports/viz-figures.json` и 24 ноутбука/манифеста не менялись (VIS-55/56).
