> **Отменено ADR 0061** (P1-06: презентационный слой удалён).

# VIS-03: библиотека архетипов `course_viz` + демо-ноутбук (пакет рисует, ноутбук считает)

## Зачем
Бэклог VIS-03 (развитие B25a) и мандат трека VIS требуют единую библиотеку архетипов: чтобы новые
объясняющие фигуры курса (VIS-07/VIS-08) рисовались одной функцией с одним стилем, а не копировали
палитру/типографику/подписи по 24 ноутбукам (дефект, названный в `reviews/visual-style/infra-audit.md` §7
п. 3). Библиотека **только рисует** (принимает готовые данные, не считает статистику) — расчёт остаётся
в ноутбуке (ADR 0047, границы трека VIS, CLAUDE.md §3.2 «числа из вывода ячейки»). Стиль — из единого
источника `design/tokens.json` (ADR 0047 D1) + шрифтовая пара Inter/JetBrains Mono (D2) + типоразмеры D3
(3,0 / 2,0 / 1,8 / 1,0) + семантическая палитра данных D4 (`h0 #4C72B0`, `h1 #C44E52`, `target #55A868`,
`neutral #7F7F7F`). Пакет — локальный верхнего уровня (прецедент `practice_kit`, Q05), импортируется в
`.venv-tests` и в образе `course-tests` без новых зависимостей. Демо-ноутбук `figures/viz/demo.ipynb`
(вне корпуса) — эталон ревью и иллюстрация будущего скилла `visual-design` (VIS-04).

Ключевое решение этой спеки (по коду): демо-ноутбук — **`.ipynb` вне корпуса**, и это первый такой файл;
его ловит граничный тест `test_ENV01E_diff_within_whitelist` (см. Ф.2), поэтому спека **явно разрешает**
точечную правку этого теста (добавить `figures/viz/demo\.ipynb$` в `nb_allowed`). Второе решение:
`course_viz` **самодостаточен** — читает `design/tokens.json` (единый источник hex), переиспользует
`figures/fonts/*.ttf` (те же файлы, что регистрирует `figures/runner.py`), и **не импортирует**
`figures/runner.py`, `figures/restyle.py`, `figures/palette.py` (это внутренности раннера; `figures/` не
пакет — `__init__.py` нет, Ф.6). Числа в тексте — только из разбора файлов.

## Статус и зависимости
- **Статус:** todo → in progress. **Зависит от** VIS-01 (закрыт), VIS-02 (закрыт); ADR 0047 утверждён
  (ревизия 8) и **не правится**.
- Не правятся: `design/tokens.json`, `design/build_tokens.py`, `figures/palette.py`, `figures/runner.py`,
  `figures/restyle*.py`, `figures/fix_dark_svg.py`, `figures/rc/*`, `figures/style/*`, `figures/build.py`,
  `figures/heavy.json`, `figures/interact.json`, `figures/timeouts.json`, `tests/exec_helpers.py` —
  всё это в `TOOL_FILES` или генерируется; их правка меняет `tool_sha256` и делает 24 манифеста STALE.
  `course_viz` читает токены/шрифты **на чтение**, ничего из перечисленного не пишет.
- **База границ диффа:** закрывающий коммит VIS-06 (`9554937`). Старт диффа задачи — первый коммит после
  него, добавивший `specs/VIS-03.md` (образец — VIS-06/VIS-02b `START`/`INHERITED_PATHS`).

## Границы
**Входит (VIS-03):**
1. `course_viz/` (новый пакет верхнего уровня): `__init__.py`, `core.py`, `archetypes.py`
   (+ при необходимости `_tokens.py`; имена модулей кодер вправе уточнить, публичный API — §Требуемый
   результат). Только stdlib + numpy + matplotlib (seaborn допускается, пин есть; scipy/pandas/statsmodels —
   запрещены, VIS-11).
2. `tests/test_VIS03.py` (новый) — инварианты VIS-8…VIS-11, VIS-55…VIS-59 + тесты-рисунки VIS-10.
3. `figures/viz/demo.ipynb` (новый, вне корпуса) — все 8 архетипов, обе темы.
4. `figures/viz/build_demo.py` (новый, stdlib+numpy+matplotlib) — детерминированная генерация SVG демо.
5. `figures/viz/demo-<архетип>-light.svg` и `-dark.svg` (новые, 8×2 = 16 файлов) — артефакты демо.
6. `tests/test_ENV01.py` — `ALLOWED_RX` (строки ниже) + точечная правка `nb_allowed` в
   `test_ENV01E_diff_within_whitelist` (Ф.2).
7. `tests/README.md` — строка про `test_VIS03.py`.
8. `specs/VIS-03.md`, `reports/{coder,tester,reviewer}-VIS-03.md`, `reports/cycles/VIS-03-*.json`.

**Не входит (VIS-03; тело граничного теста VIS-59):**
- 24 ноутбука корпуса (`1. Дизайн и анализ экспериментов/**/*.ipynb`), `figures/<slug>/` (манифесты,
  SVG/PNG/interact) — **не правятся, не перевыгоняются**.
- `figures/{runner,restyle,restyle_gif,fix_dark_svg,build,palette}.py`, `figures/rc/*`, `figures/style/*`,
  `figures/{heavy,interact,timeouts}.json`, `tests/exec_helpers.py` (файлы хеша инструмента / генераторы).
- `design/**`, `env/**`, `site/**`, `docs/decisions/**` (все ADR, в т.ч. 0047), `README.md`,
  `tests/test_VIS01.py`, `tests/test_VIS02b.py`, `tests/test_VIZ_figures.py`, `tests/test_VIS06.py`,
  `tests/viz-figures-config.json`, `tests/fixtures/viz-figures-*.json`, `reports/viz-figures.json`.
- Ядра 03/07/12/15 и П1–П2. `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md` — только форман.

**Разрешённые пути изменений** (тело граничного теста VIS-59):
`^course_viz/`, `^specs/VIS-03\.md$`, `^tests/test_VIS03\.py$`, `^tests/test_ENV01\.py$`,
`^tests/README\.md$`, `^figures/viz/demo\.ipynb$`, `^figures/viz/build_demo\.py$`,
`^figures/viz/demo-[^/]+-(light|dark)\.svg$`, `^reports/(coder|tester|reviewer)-VIS-03\.md$`,
`^reports/cycles/VIS-03-.*\.json$`; `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md` — только форман.

**Точные строки `ALLOWED_RX` для `tests/test_ENV01.py`** (кодер добавляет; `figures/viz/*` уже покрыт
строкой `^figures/` на стр. 477, `tests/README.md` — строкой выше; новых — **пять**):
```python
# VIS-03 (библиотека архетипов course_viz — локальный пакет верхнего уровня, как practice_kit Q05;
# демо figures/viz/demo.ipynb + demo-*-{light,dark}.svg; figures/viz/* покрыт строкой `^figures/`,
# tests/README.md — строками выше):
r"^course_viz/",
r"^specs/VIS-03\.md$",
r"^tests/test_VIS03\.py$",
r"^reports/(coder|tester|reviewer)-VIS-03\.md$",
r"^reports/cycles/VIS-03-.*\.json$",
```
Плюс точечная правка `nb_allowed` в `test_ENV01E_diff_within_whitelist` (стр. 998–1000): разрешить
некорпусный демо-ноутбук:
```python
nb_allowed = re.compile(
    r"^(?:1\. Дизайн и анализ экспериментов/"
    r"(?:0[1-9][^/]*/lecture|1[0-7][^/]*/lecture|П[1-7][^/]*/practice)|figures/viz/demo)\.ipynb$")
```
`course_viz/` в `TOOL_FILES` (`figures/build.py`) **не добавляется** — пакет не участвует в перевыгонке
занятий и не входит в хеш инструмента; иначе правка пакета делала бы STALE все 24 манифеста.

## Факты разведки (числа — из кода/файлов, с указанием места)
- **Ф.1 Локальный пакет верхнего уровня уже поддержан тестами.** `tests/test_Q05.py:177-193`
  `repo_local_modules()` опознаёт пакет верхнего уровня `<пакет>/__init__.py` через `git ls-files`;
  `course_viz/__init__.py` автоматически попадает в `local_modules()` → исключается из
  `missing_distributions` (проверка INV-4 «сторонние импорты без пина»). `test_inv_4_local_repo_modules_and_dist_map_are_proven`
  (`test_Q05.py:708-731`) не фиксирует точное множество локальных модулей (только `{"runner","practice_kit"}`,
  `"__init__" not in local`, `local <= local_modules()`), поэтому добавление `course_viz` его **не ломает**.
- **Ф.2 Демо-ноутбук ловит `test_ENV01E_diff_within_whitelist`.** `tests/test_ENV01.py:988-1002`: тест
  считает `git diff --name-only _env_base()..HEAD` (кумулятивно от базы ENV-01) и требует (а) каждый путь
  в `ALLOWED_RX`, (б) каждый `*.ipynb` — под `nb_allowed` (только `lecture.ipynb`/`practice.ipynb` корпуса).
  `figures/viz/demo.ipynb` проходит (а) по строке `^figures/` (стр. 477), но **падает на (б)**. Поэтому
  спека явно разрешает расширить `nb_allowed` на `figures/viz/demo\.ipynb$`. `ALLOWED_RX` не имеет
  обобщающих строк `^specs/`, `^course_viz/`, `^tests/` — только точные (ср. `^specs/VIS-06\.md$` на стр. 974),
  поэтому `^specs/VIS-03\.md$` и `^course_viz/` — **обязательные новые строки**.
- **Ф.3 Счётчики «24» не видят `figures/viz/`.** `tests/test_VIS01.py:78-79,681-682,726`: `MANIFESTS =
  glob('figures/*/manifest.json')` (без фильтра по слагу, `assert == 24`) и `COURSE.glob('*/*.ipynb')
  assert == 24` — обе живут внутри `figures/` и `1. Дизайн и анализ экспериментов/`; `figures/viz/` без
  `manifest.json` и `demo.ipynb` вне корпуса их не меняют. `tests/test_B13h.py:84-104` тоже считает только
  `COURSE_DIR` (корпус).
- **Ф.4 VIS-05 не сканирует `figures/viz/`.** `tests/test_VIZ_figures.py:40,51` `SLUG_RX = ^(l\d{2}|p\d)$`;
  `manifest_paths()` фильтрует `FIG.glob('*/manifest.json')` по слагу. Отчёт `reports/viz-figures.json`
  покрывает 23 слага с фигурами (p5 исключён, у него 0 графических ячеек). Детектор «чужого цвета» —
  `foreign_colors_in_text` (`test_VIZ_figures.py:190-194`): `#rrggbb`/`rgb()/rgba()` → хроматические
  (не `r==g==b`) и вне `token_colors()` (`:154-168`, все hex из `design/tokens.json`) ∪ `allowed_extra_colors`.
- **Ф.5 Пины** (`tests/requirements-tests.txt:50,61,92`): `matplotlib==3.10.9`, `numpy==2.5.5`,
  `seaborn==0.13.2`; `scipy==1.18.1` (стр. 91) и `pandas==3.1.1` (стр. 63) тоже запнуты, но `course_viz` их
  **не использует** (VIS-11). Новых зависимостей нет.
- **Ф.6 `figures/` не пакет, `figures/palette.py` не несёт палитру данных.** В `figures/` нет `__init__.py`
  (`figures/*.py`: build, fix_dark_svg, palette, restyle, restyle_gif, runner), поэтому `import figures.palette`
  невозможен. `figures/palette.py` (18 строк) — только `DARK_*`, `THEME_TEXT`, `LIGHT_FILLS` (роли темы);
  четырёх `h0/h1/target/neutral` в нём нет — они в `design/tokens.json` `palette.data`. Вывод: `course_viz`
  читает `design/tokens.json` напрямую (`Path(__file__).resolve().parents[1] / "design/tokens.json"`).
- **Ф.7 Стиль/шрифт/типоразмеры уже закреплены кодом.** `figures/runner.py:108-123` (Inter/JetBrains Mono из
  `figures/fonts/*.ttf`, `addfont`, `font.family`); `:127-133,143-152` (D3: `_DEFAULT_FIGSIZE21=(9.0,5.0)`,
  кегль `13 × width_pt/900`); `:226-247` (`_enforce_min_font21` — пост-проход «кегль ≥ 13 px»);
  `figures/style/{light,dark}.mplstyle` — роли темы из токенов (VIS-01). `course_viz` воспроизводит эти
  значения из `tokens.json` + той же формулы D3, не импортируя `runner.py`.
- **Ф.8 Мотивы → архетипы** (`reviews/visual-style/narrative.md` §3): мотив 1 (два распределения H0/H1 и
  мощность как площадь) → `two_bells`; 2 (обмен α/β/n/MDE) → `power_curve`, `design_plane`; 3 (прямая
  честности, A/A держит 5%) → `aa_barometer`; 4 (подглядывание, граница и траектория) →
  `trajectory_boundary`; 5 (отбор по значимости, воронка) → `funnel`; 6/11 (интервал, не p; forest) →
  `forest`, `effect_ci`.
- **Ф.9 Находка стилевого планшета** (`reviews/visual-style/style-preview.md`): `target #55A868` на белом
  `#ffffff` — 2,92:1 (ниже нетекстового 3:1); `accent` на `bg-soft` — 4,44:1. Это наблюдение, **не исправление**
  здесь: палитра D4 меняется только решением заказчика (вопрос 2 ADR 0047), VIS-03 значения не трогает.

## Требуемый результат

### Т.1. Пакет `course_viz` — самодостаточный, без статистики, без дублирования значений
Локальный пакет верхнего уровня `course_viz/` (`__init__.py`, `core.py`, `archetypes.py`; при
необходимости `_tokens.py`). Контракт:
- **Зависимости:** stdlib + numpy + matplotlib (seaborn допускается, но не обязателен). scipy/pandas/
  statsmodels — **запрещены** (VIS-11). Новых пинов нет.
- **Единый источник значений:** `design/tokens.json` читается один раз (`_tokens`-модуль); литералов
  `#rrggbb` в `course_viz/*.py` нет. Шрифты — `figures/fonts/*.ttf` (`font_manager.addfont`), те же файлы,
  что у раннера. Значения `palette.data`/ролей темы — из токенов, не из `figures/palette.py`.
- **Не импортирует** `figures/runner.py`, `figures/restyle.py`, `figures/palette.py`, `figures/build.py`.
- Импорт `import course_viz` работает из корня репозитория (host `.venv-tests` и Docker `course-tests`,
  прецедент `practice_kit`, Q05): пакет лежит в корне, `python -m pytest` из корня кладёт корень в `sys.path`.

### Т.2. Ядро `course_viz.core` (7 функций + вспомогательная)
Публичный API (сигнатуры кодер вправе уточнить, семантика обязательна):
- `setup(theme='light')` — применяет глобальный стиль: шрифт Inter/JetBrains Mono (addfont + `font.family`),
  роли темы light/dark из токенов (эквивалент `figures/style/{light,dark}.mplstyle`), D3-типоразмеры,
  дефолтный `axes.prop_cycle` = `[h0, h1, target, neutral]`. Идемпотентна; не считает.
- `fig(kind='single') -> (Figure, Axes)` — фигура типоразмера D3: `'wide3'`→(9.0, 3.0) aspect 3,0,
  `'wide2'`→(9.0, 4.5) 2,0, `'single'`→(9.0, 5.0) 1,8 (дефолт), `'square'`→(5.0, 5.0) 1,0; кегль по правилу
  `13 × width_pt/900` (VIS-6).
- `color(role) -> str` — семантический hex из токенов: `'h0'|'h1'|'target'|'neutral'` → `palette.data`;
  роли темы `'text'|'muted'|'border'|'bg'|'plate'` → `themes.<тема>`/`figure.light` (по текущей теме).
  Неизвестная роль → `KeyError`.
- `title_takeaway(ax, text, **kw)` — заголовок-вывод в `ax.set_title` (вывод, не описание; `VISUAL-AUDIT` §6).
- `stamp_assumption(ax, text, **kw)` — «печать допущения»: видимая сдержанная подпись («свойство модели,
  не константа») мелким текстом вне данных (низ/угол), обе темы читаемы.
- `log_axis(ax, which='x', ticks=None)` — лог-шкала, пометка «(лог. шкала)» в подписи, `minorticks_off`.
- `legend_outside(ax_or_fig, **kw)` — легенда вне области данных (`bbox_to_anchor`), не перекрывает кривые.
- `save_pair(fig, stem, formats=('svg',)) -> list[Path]` — вспомогательная: из **одной** светлой фигуры
  сохраняет `<stem>-light.svg` (фон белый), затем перекрашивает роли темы в тёмную (данные не трогаются,
  ENV-28/ADR 0036 D2; эквивалент `restyle_dark`, значения из токенов) и `<stem>-dark.svg` (прозрачный фон);
  возвращает пути. Здесь же — пост-проход «кегль ≥ 13 px» (аналог `_enforce_min_font21`).
Всё ядро **не считает**: только применяет стиль/подписи/оси/легенду и сохраняет; никаких тестов,
распределений, выборок (VIS-11).

### Т.3. Архетипы v1 `course_viz.archetypes` (8 функций)
Каждая функция принимает **готовые данные** (numpy-массивы/списки; расчёт — в ноутбуке), рисует на `ax`
(если `ax=None` — создаёт через `fig(kind)`), наносит обязательные подписи (`title_takeaway`, оси,
`stamp_assumption` где нужно, `legend_outside` где нужно) и возвращает `Figure`; при `save=<stem>` сохраняет
пару light/dark (`save_pair`). Роли/цвета — только через `color(role)`.

| Функция | Входные данные (готовые) | Что рисует | D3 | Обязательные подписи |
|---|---|---|---|---|
| `two_bells` | `dist0`, `dist1` (массивы `(x, плотность)` или выборки), `threshold=None`, `labels=('H0','H1')` | два колокола H0 (`h0`) и H1 (`h1`), заштрихованные зоны α/β, вертикальный порог (нейтральный пунктир); мощность — площадь H1 за порогом (`h1` + α-прозрачность) | wide2 | title_takeaway «мощность = площадь…», оси «θ»/«плотность», stamp_assumption |
| `power_curve` | `n`, `power` (массивы), `mde=None` | кривая мощности (`h0`) против n; горизонталь цели 80 % (`target`, пунктир), вертикаль MDE/точки достижения (нейтральный) | wide2 | title_takeaway, оси «n»/«мощность», `log_axis('x')` если n на декады |
| `design_plane` | `n_grid`, `mde_grid`, `power_grid` (матрица), `point=None` | дизайн-плоскость n × MDE: контуры/heatmap мощности (шкала h0→target), точка «текущий дизайн» (`h1`) | square | title_takeaway, colorbar, оси «n»/«MDE», stamp_assumption |
| `aa_barometer` | `labels`, `fpr` (массивы), `nominal=0.05` | столбики FPR по методам/единицам (`h1` при >α, `h0` иначе), линия α=`nominal` (`target`, пунктир) | wide2 | title_takeaway, оси «метод»/«доля ложных срабатываний», stamp_assumption |
| `trajectory_boundary` | `t`, `stat` (массивы), `boundary` (массив, готовая граница) | траектория статистики (`h0`) во времени с границей остановки (`h1`/нейтральный пунктир), пересечения | wide2 | title_takeaway, оси «доля данных»/«статистика», stamp_assumption |
| `forest` | `estimates`, `ci_low`, `ci_high` (массивы), `labels=None`, `pooled=None` | лес мета-анализа: точка+интервал на исследование (`h0`), общий эффект-«ромб» (`h1`), линия нуля (нейтральный) | single | title_takeaway, ось «эффект», `legend_outside` |
| `effect_ci` | `estimates`, `ci_low`, `ci_high` (массивы), `labels=None`, `threshold=None` | «шаблон вывода»: точка+интервал (`h0`), порог окупаемости/0 (`target`, пунктир) | single | title_takeaway «интервал, не p», ось «эффект», `legend_outside` |
| `funnel` | `effect`, `se` (массивы), `contour=None` | воронка: эффект против SE (ось y инвертирована), контурные линии воронки (нейтральный пунктир), вертикаль общего эффекта (`h1`) | single | title_takeaway, оси «эффект»/«SE», stamp_assumption |

### Т.4. Демо-ноутбук `figures/viz/demo.ipynb` + генератор
- `figures/viz/build_demo.py` (stdlib+numpy+matplotlib, импортирует `course_viz`): для каждого из 8
  архетипов готовит простые детерминированные данные (фиксированный `np.random.default_rng(SEED)` или
  формульные массивы — **в генераторе/ноутбуке, не в пакете**) и вызывает архетип с
  `save=figures/viz/demo/<имя>`; пишет `figures/viz/demo-<имя>-light.svg` + `-dark.svg`. Прогон детерминирован
  (байт-равен повторному). Это единственный источник SVG демо.
- `figures/viz/demo.ipynb` (вне корпуса): тот же код, что `build_demo.py` (или импорт его функции), все 8
  архетипов; **коммитится с исполненными outputs** (светлая тема inline; тёмная — SVG-файлы + ссылки в
  markdown). Ноутбук — «иллюстрация скилла» (VIS-04), не занятие; числа в нём — из вывода ячеек (демо не
  курс, ENV-3 «числа из вывода» не проверяется на `figures/viz/`).
- `figures/viz/` **не содержит** `manifest.json` и `interact/` (VIS-57); `demo.html` не создаётся
  (превью пилота уже есть у VIS-06; пары демо — SVG-файлы + ноутбук).

### Т.5. Тесты `tests/test_VIS03.py` и учётные файлы
Новый `tests/test_VIS03.py`: VIS-8 (импорт в обоих окружениях), VIS-9 (цвета SVG демо), VIS-10 (8×2
тест-рисунка), VIS-11 (AST «не считает»), VIS-55 (24 занятия/манифеста/TOOL_FILES не тронуты), VIS-56
(демо вне корпуса), VIS-57 (`figures/viz/` без `manifest.json`/`interact/`), VIS-58 (шрифт/кегль демо),
VIS-59 (границы). Определения — §Инварианты. `tests/test_ENV01.py` — `ALLOWED_RX` + `nb_allowed` (§Границы).
`tests/README.md` — строка. `docs/PROGRESS.md`/бэклог — форман (DoD). ADR 0047 не правится.

## Критерии приёмки
1. `VIS-8`: `import course_viz` зелёный в host `.venv-tests` и в Docker `course-tests` (без docker — skip);
   импорты пакета ⊆ {stdlib, numpy, matplotlib, seaborn}.
2. `VIS-9`: для каждого `figures/viz/demo-*-light.svg` и `-dark.svg` `foreign_colors_in_text(text, cfg) == []`
   при `allowed_extra_colors == []` (канонический детектор VIS-05, не переписывается).
3. `VIS-10`: у каждого из 8 архетипов вызов с `save=<tmp>/<имя>` создаёт `<имя>-light.svg` **и**
   `<имя>-dark.svg` одним вызовом (16 файлов); тёмная — из той же фигуры (геометрия равна, роли
   перекрашены, данные не тронуты).
4. `VIS-11`: AST по `course_viz/*.py` — нет `scipy`/`statsmodels`/`pandas`-импортов и нет обращений
   `np.random`/`numpy.random`; детектор — внесение `scipy.stats.ttest_ind` или `np.random.normal` → красный.
5. `VIS-55/56/57`: `test_VIS01.py` MANIFESTS == 24, ноутбуков корпуса 24, слагов с фигурами в отчёте
   VIS-05 — 23; `figures/viz/` без `manifest.json`/`interact/`; `tool_sha256` 24 манифестов не изменился.
6. `VIS-58`: каждая демо-фигура (обе темы) — font-family Inter и кегль ≥ 13 px (правило VIS-6).
7. `VIS-59`: дифф `START..<закрывающий VIS-03>` ⊆ «Разрешённые пути», путей из «Не входит» нет.
8. Быстрый набор зелёный (`test_VIS03.py`, `test_VIS01.py`, `test_VIS02b.py`, `test_VIZ_figures.py`,
   `test_VIS06.py`, `test_ENV01.py`, `test_Q05.py`); `site/build_site.py` rc 0 (24 занятия не меняются);
   `design/build_tokens.py --check` rc 0 (токены не тронуты). `reports/viz-figures.json` байт-равен.
9. Коммит один, сообщение `VIS-03: …`; `docs/PROGRESS.md`/бэклог — форман.

## Инварианты для тестов
Нумерация: `VIS-8`…`VIS-11` — из бэклога; новые — `VIS-55`…`VIS-59` (VIS-1…VIS-54 заняты — подтверждено
grep'ом по репозиторию: VIS-55+ не встречаются).

- **VIS-8** — импорт пакета: `import course_viz` в текущем pytest-процессе (host) и в подпроцессе Docker
  `course-tests` (`docker run … python -c "import course_viz; …"`, без docker — skip, как `test_ENV28`);
  множество корней импортов `course_viz/*.py` (AST) ⊆ {stdlib, numpy, matplotlib, seaborn}. Структурный +
  исполняемость.
- **VIS-9** — цвета SVG демо: `foreign_colors_in_text(svg_text, cfg, token_colors()) == []` для каждого из
  16 `figures/viz/demo-*.svg` при `allowed_extra_colors == []` (детектор канонический VIS-05). Контентный (fast).
- **VIS-10** — у каждого архетипа есть тест-рисунок: для всех 8 имён вызов `f(data, save=<tmp>/<имя>)`
  создаёт оба файла `<имя>-light.svg` и `<имя>-dark.svg` (16 файлов); у каждой пары геометрия равна
  (мультимножество `<path>`/`<text>` light == dark, ENV-62), данные (не-ахроматические цвета) совпадают
  между темами, роли темы различаются. Исполняемость (нужен matplotlib, MPLBACKEND=Agg).
- **VIS-11** — пакет не считает статистику: AST `course_viz/*.py` — (а) все `Import`/`ImportFrom` (уровень 0)
  с корнем из {stdlib, numpy, matplotlib, seaborn}; (б) нет `Attribute` с полным именем `numpy.random.*`/
  `np.random.*` и нет `Name`-алиаса `random` на numpy; (в) детектор: добавить `scipy.stats.ttest_ind` или
  `np.random.normal` в пакет → красный. Разрешена numpy-арифметика (`np.mean`, `np.linspace`, `np.exp`,
  `np.linspace` …) — она нужна для отрисовки. Структурный (fast) + детектор.
- **VIS-55** — граница инструмента: дифф задачи не трогает ни один `TOOL_FILES`-файл
  (`figures/runner.py`, `restyle.py`, `palette.py`, `rc/matplotlibrc`, `style/dark.mplstyle`, `heavy.json`,
  `interact.json`, `timeouts.json`, `tests/exec_helpers.py`), ни `figures/(l\d\d|p\d)/`; `tool_sha256` всех
  24 манифестов равен `_env_hashes(занятие)[2]`; 24 ноутбука корпуса байт-равны источникам (ENV-1).
  Структурный (fast) + детектор (изменённый байт TOOL_FILES → хеш меняется).
- **VIS-56** — демо вне корпуса: `test_VIS01.py::MANIFESTS == 24`, ноутбуков корпуса (`COURSE.glob('*/*.ipynb')`)
  == 24, слагов с фигурами в `reports/viz-figures.json` == 23; `figures/viz/demo.ipynb` и 16 SVG не добавляют
  ни манифеста, ни слага. Структурный (fast, два JSON + glob).
- **VIS-57** — `figures/viz/` не ломает глоб: нет `figures/viz/manifest.json` и `figures/viz/interact/`
  (ср. VIS-52); глоб `figures/*/manifest.json` даёт ровно 24. Структурный (fast).
- **VIS-58** — шрифт/кегль демо: у каждого `demo-*-light.svg` max `font-size × 900 / viewBox_width ≥ 13` и
  `font-family` содержит Inter (правило VIS-6, детектор `test_VIS02b.py::vis6_problems`); у `demo-*-dark.svg`
  font-family — Inter. Контентный (fast, без headless).
- **VIS-59** — границы: дифф `START..<закрывающий VIS-03>` ⊆ «Разрешённые пути», путей из «Не входит» нет;
  детекторы списков + синтетической истории (по образцу `test_VIS02b.py::test_inv_vis44_*`). Структурный (fast).

## Математическая корректность
Математику курса задача не меняет (stats-review: библиотека рисует, не считает — прецедент ADR 0047 «расчёт
в ноутбуке, библиотека только рисует»). Вычислительные величины, которые задача использует: (1) aspect
`= viewBox_width/viewBox_height`, цели D3 {3,0; 2,0; 1,8; 1,0} (±0,1 — как VIS-05 Т.4); (2) кегль
`max font-size × 900/viewBox_width ≥ 13` (VIS-6); (3) классификация «чужой цвет» — точное сравнение hex
`tokens.json` ∪ ахроматика (VIS-05 Т.3); (4) `tool_sha256`/`_env_hashes` — как в `figures/build.py`.
Архетипы принимают **готовые** эффекты/мощности/FPR/границы — они не вычисляют p-value, β, MDE, DE, τ² и не
генерируют выборки; все такие величины считаются в ноутбуке/генераторе демо. «Мощность = площадь под H1 за
порогом» в `two_bells` — **геометрическая заливка** по переданным кривым (не численное интегрирование и не
проверка гипотезы); порог передаётся готовым. Значения палитры D4 и порог `TALL_ASPECT` не меняются.

## План изменений
1. Кодер: `course_viz/` (Т.1–Т.3), `figures/viz/build_demo.py` + генерация 16 `demo-*.svg`, исполнение
   `figures/viz/demo.ipynb` (в Docker `course-tests`, outputs в коммит — Т.4).
2. Кодер: `tests/test_VIS03.py` (VIS-8…11, VIS-55…59), `tests/test_ENV01.py` (ALLOWED_RX + `nb_allowed`),
   `tests/README.md` (Т.5).
3. Тестер: VIS-8…11 + VIS-55…59 + детекторы (мутант «чужий цвет», мутант `np.random`/`scipy.stats`,
   изменённый байт TOOL_FILES, синтетические git-границы); регресс `test_VIS01`/`test_VIS02b`/
   `test_VIZ_figures`/`test_VIS06`/`test_ENV01`/`test_Q05`; `site/build_site.py` rc 0;
   `design/build_tokens.py --check` rc 0; пересборка `reports/viz-figures.json` байт-равна.
4. Ревьюер: PASS по критериям приёмки (не «тесты зелёные»). Один коммит `VIS-03: …`; форман — PROGRESS/бэклог.

## Риски и как их снять
- **Главный: `test_ENV01E_diff_within_whitelist` и демо-ноутбук.** Снят явной правкой `nb_allowed`
  (§Границы): `figures/viz/demo\.ipynb$` — разрешённый некорпусный ноутбук; первый проход по `ALLOWED_RX`
  (`^figures/`) не страдает. Без этой правки тест красный (Ф.2).
- **`course_viz/` и белый список ENV-01.** Нет обобщающей строки под новый корневой каталог → обязательная
  строка `^course_viz/` (и `^specs/VIS-03\.md$` — тоже обязательна; обобщающей `^specs/` нет, Ф.2).
- **Q05 (INV-4 «сторонние импорты»).** Снят Ф.1: `repo_local_modules()` опознаёт `course_viz` как локальный
  пакет автоматически; тест не фиксирует точное множество локальных модулей. Пакет импортирует только
  numpy/matplotlib/seaborn (все в пинах) → `missing_distributions` пуст.
- **TOOL_FILES/24 манифеста.** Снят Т.1/Ф.6: `course_viz` не трогает `TOOL_FILES`, читает токены/шрифты на
  чтение; `course_viz/` в `TOOL_FILES` не добавляется (иначе 24 манифеста STALE). VIS-55 это держит.
- **VIS-9-цвета (антиалиасинг/hex).** SVG — вектор: антиалиасинга нет, цвета точные `#rrggbb`/`rgb()/rgba()`;
  `course_viz` использует только токены + ахроматику (`#cccccc` сетка, `#000`/`rgba(0,0,0,0)`); 8-значный hex
  matplotlib в SVG не пишет (`RGB_RX`/`HEX_RX` VIS-05 покрывают оба вида). Проверка — каноническим детектором.
- **VIS-11-AST слишком строг/мягок.** Разрешена numpy-арифметика (нужна `np.mean`/`np.linspace`), запрещены
  `scipy.*` (тесты/распределения) и `numpy.random.*` (выборки) — ровно то, что отделяет «рисует» от «считает»;
  определение в §Инварианты, детектор доказывает срабатывание.
- **Ноутбук вне корпуса и счётчики.** Снят Ф.3/Ф.4: все счётчики «24»/«23» живут в `figures/` и `1. Дизайн…/`
  и не видят `figures/viz/`; `test_B13h` считает только корпус.
- **`figures/viz/` размер.** 16 SVG простых фигур — единицы–десятки КБ каждый (в масштабе 1240 SVG курса
  34 МБ это пренебрежимо); `preview.html`/`build_preview.py` VIS-06 не трогаются (VIS-06 тест зелёный без
  правок).
- **Outputs демо-ноутбука.** Коммитятся с outputs (конвенция корпуса — ноутбуки с выводами); исполнение в
  Docker `course-tests` через `figures/runner`-подобный прогон или `python -m nbconvert --execute`
  (nbconvert в пинах? — кодер проверяет; иначе тот же `tests/exec_helpers.execute_notebook`).

## Что НЕ делается
- Не меняются 24 ноутбука корпуса, `figures/<slug>/`, `TOOL_FILES`, `design/**`, `env/**`, `site/**`,
  ADR (в т.ч. 0047), `tests/test_VIS01.py`, `tests/test_VIS02b.py`, `tests/test_VIZ_figures.py`,
  `tests/test_VIS06.py`, `tests/viz-figures-config.json`, `tests/fixtures/viz-figures-*.json`,
  `reports/viz-figures.json`, ядра 03/07/12/15 и П1–П2.
- Не перевыгоняются занятия, не перекрашиваются данные корпуса (VIS-07/VIS-08 — отдельно).
- Не вводятся новые зависимости (scipy/pandas/statsmodels и т.п.) в `course_viz` и в демо.
- Не правится палитра D4 (значения `h0/h1/target/neutral`) и `TALL_ASPECT` — решение заказчика (ADR 0047).
- Не создаётся `figures/viz/manifest.json`, `figures/viz/interact/`, `figures/viz/demo.html`.
- Не добавляется `course_viz/` в `TOOL_FILES`.

## Документация
- `docs/PROGRESS.md` (форман): VIS-03 done — пакет `course_viz` (рисует, не считает; токены/шрифт из единого
  источника), 8 архетипов v1, демо `figures/viz/demo.ipynb` + 16 SVG, правка `nb_allowed` в `test_ENV01E`.
- `IMPROVEMENT-BACKLOG.md` (форман): статус VIS-03; пометка о решении «демо-ноутбук вне корпуса разрешён
  точечной правкой `nb_allowed`».
- `tests/README.md` — `test_VIS03.py` (+ строка про `course_viz/` и демо). ADR не требуется (решений
  заказчика нет; выборы «пакет читает tokens.json» и «nb_allowed» фиксируются в PROGRESS/бэклоге и этой спеке).

## Открытые вопросы
Технические, не блокеры: (1) точные имена модулей `course_viz/` (`_tokens.py` vs в `core.py`) и сигнатуры
архетипов (кодер фиксирует, тестер сверяет семантику Т.2/Т.3); (2) способ исполнения демо-ноутбука с
outputs (nbconvert в пинах или `exec_helpers.execute_notebook`) — кодер проверяет фактический состав пинов;
(3) форма/источник демо-данных (детерминированный `default_rng(SEED)` или формульные массивы) — в
генераторе/ноутбуке, не в пакете; (4) раскладка SVG (`figures/viz/demo-*.svg` плоской, как решено здесь, или
подкаталог `figures/viz/demo/`) — плоская предпочтительна (проще VIS-9/VIS-58-глоб и границы).
