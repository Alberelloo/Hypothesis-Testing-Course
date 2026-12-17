# ENV-62 — отчёт кодера: устаревшие ожидания тестов после волны читателя (ENV-55…ENV-61)

Ветка `autonomous-merged`, база `163be61`. Задание — п. 1–5 ниже (16 красных на чистом HEAD,
`reports-local/env-subset-check.log`: 16 failed / 223 passed / 27 skipped / 11 deselected).

## 1. Что сделано

| № | Пункт | Файлы |
|---|---|---|
| 1 | `test_ENV28.py` (7 параметров): подсчёт dark-файлов учитывает PNG (ENV-47c) и `ref` интерактива | `tests/test_ENV28.py` |
| 2 | `test_ENV53.py`: README кита — схема `course-export/2` (ENV-56b), новые пункты состава экспорта | `tests/test_ENV53.py` |
| 3 | `test_ENV55.py` (4): пути `practices/<NN. название>/`, путь стража из `items` экспорта, сигнатура `_readme(cfg, commit, rows)` | `tests/test_ENV55.py` |
| 4 | `test_ENV37b.py` (2): `__pycache__/` в `data/` не считается данными | `tests/test_ENV37b.py` |
| 5 | `test_ENV27.py` + `test_ENV45.py` (3): разбор селекторов решает условия положения среди соседей (`:last-child`, `+`) | `tests/test_ENV27.py`, `tests/test_ENV45.py` |

Не тронуто: `tests/test_ENV01.py`, ноутбуки, `1. …/**`, `env/**`, `practice-kit/**`, `figures/**`, `site/**`,
`ai-track/**`, часы. Меняются только ожидания тестов и их разбор — код курса не менялся.

## 2. По пунктам: диагноз → правка → почему инвариант не ослаблен

### 2.1 `test_ENV28.py::test_env28b_manifest_dark_sha_matches_files` — `32 == 12` (7 слагов)

Диагноз. ENV-47c перевёл тяжёлые вызовы интерактива и часть фигур в PNG (`format: "png"`, кадры `kind: "png"`).
Тест считал «файлы на диске» как `rglob("*-dark.svg")`, а «записи манифеста» — обходом `_dark_entries`, который
принимал только `-dark.svg`. Для л01: `seen = 32` (SVG-фигуры + кадры интерактива через ветку `files`), на диске
SVG — 12 → `32 == 12`. Хуже: PNG-фигуры (`dark_sha256`) и `ref` кадра (`sha256.dark`) обход **не видел вовсе** —
их sha не проверялись (л01: 12 SVG + 23 PNG = 35 dark-файлов, проверялось 32).

Правка. `_dark_entries` принимает `endswith(('-dark.svg', '-dark.png'))` в ветке `dark`/`dark_sha256`/`sha256.dark`
— покрывает PNG-фигуры и `ref`; кадры идут прежней веткой `files`. Тест сверяет **множества**: список путей из
манифеста без дублей == множеству dark-файлов на диске (`*.svg` и `*.png`), каждая запись — файл с совпадающим sha.

Не ослаблено — усилено: раньше проверялись sha только найденных обходом записей и **число** SVG; теперь — sha всех
35 (л01) dark-файлов, включая PNG и `ref`, и равенство множеств (ловит пропуск, дубль и запись без файла).
Проверено скриптом на всех 24 манифестах: записи == диск, дублей 0, неверных sha 0. `test_env28b_pass_restores_dark_and_leaves_light`
и `_break` не тронуты: мутация по-прежнему только SVG, восстановление сверяется по всем записям (включая PNG).

### 2.2 `test_ENV53.py::test_env53_readme_describes_kit_commands` — «в README нет "course-export/1"»

Диагноз. ENV-56b (`63413a7`) перевёл экспорт на схему `course-export/2`, ENV-61 (`e04f000`) дописал «из канона
PLAN.md». Ожидание `course-export/1` устарело.

Правка. `README_REQUIRED`: `course-export/2`, `items[].hours`, «`hours` — только у лекций и практик»,
«`practices/<17+N. название>/`», «каталожный номер — идентификатор, не порядок прохождения», «`(<../practices/18. X/>)`»,
«**без строки паспорта**», «`practices/<NN. …>`» (правило verify). `README_FORBIDDEN` += `course-export/1`
(в README 0 вхождений; `course-export-config/1` — иная подстрока, 2 вхождения, не задета). Тест дополнительно
требует новые пункты внутри раздела «Репозиторий читки» и отсутствие старых путей `practices/<ПN>/`.

Не ослаблено: RD1 (описаны `export`/`verify`/`publish_reader`, коды выхода, «лишних файлов», Pages) — весь на месте;
добавлены два детектора в `test_env53_readme_detectors_are_red`: возврат `course-export/1` → «в README нет
"course-export/2"» + «устаревшее утверждение "course-export/1"»; удаление правила каталожных номеров → «в README нет …».

### 2.3 `test_ENV55.py` (4)

Диагноз. ENV-56b: практики экспортируются в `practices/<17+N. название>/` (П1 → `practices/18. ЦПТ. Дельта метод…/`),
README читки строит `_readme(cfg, commit, rows)`, где `rows` — элементы `items` (`id`, `kind`, `name`, `path`, `hours`).

Правка. `test_env166_practice_export_has_no_figures_and_guard`: строка структуры по префиксу
`practices/<NN. название>/` + утверждение, что пути всех 7 практик — каталожные номера 18…24. `test_env169_decision_documented`:
`_readme` вызывается с `rows` (лекция + практика), строка «без фигур», «отдельных фигур у практик нет», строка таблицы
`| П1 | [18. t](<practices/18. t/>) | практика | 1.5 ч |`. `test_env166_guard_stops_export` (2): ожидаемый путь
строится из `exported["doc"]["items"]` (id `П1` → `path`), с закреплением `path.startswith("practices/18. ")`
и `assert "practices/П1/" not in stderr`. `GUARD_CASES`/`guard_detects_media`/`guard_clean_notebook_passes`: фиктивный
`where` заменён с `practices/П1/practice.ipynb` на реальный каталог `P1_WHERE` (сообщения стража форматом не менялись).

Не ослаблено: страж (`_practice_media_guard`: 7 вариантов вывода/импорта + чистый ноутбук), «без фигур» в файловом
составе, в ноутбуках (`_image_mimes == []`, `_plot_imports == []`) и в README — всё сохранено; ожидания только
переведены на новые пути/сигнатуру, плюс закреплён каталожный номер и запрет старого пути в stderr.

### 2.4 `test_ENV37b.py` (2) — `IsADirectoryError: …data/__pycache__`

Диагноз. `generate_data.py` импортируется как модуль (`importlib`) → в `data/` появляется `__pycache__/` (ignored,
untracked), `shutil.copytree` переносит его в рабочую копию, а `{p.name: p.read_bytes() for p in d.iterdir()}` падает
на каталоге. Данные и манифест ни при чём.

Правка. Хелпер `_files(dir)`: пропускает **только** `__pycache__/` (`p.name == "__pycache__" and p.is_dir()`), всё
остальное читается как раньше. Тесты сверяют наборы имён с ожидаемым составом (`GRAIN` + `manifest.json` +
`generate_data.py`), чтобы пропуск не скрыл пропажу файла данных.

Не ослаблено: любая иная не-файловая запись по-прежнему роняет тест (`read_bytes` на каталоге → `IsADirectoryError`)
— это находка; байты всех файлов данных сверяются как прежде (check не меняет файлы; apply дважды = закоммиченные).

### 2.5 `test_ENV45.py` (2) + `test_ENV27.py` — `NotImplementedError: :last-child` (и, после него, `+`)

Диагноз. ENV-57a принёс в `env/css/app.css` правила о положении среди соседей: `.read .box > :last-child`
(стр. 510), `.home-nav .toc-l0:first-child` (756), `.read .box > .box-label + *` (511), `details.code-block >
summary + .code` (326). Разбор test_ENV27 не знал структурных псевдоклассов и комбинаторов `+`/`~` (безусловный
`raise`). `computed()` глотал `raise` для селекторов без img/svg, а `_cascade` в test_ENV45 зовёт `_match_complex`
напрямую — 2 падения. Первое правило маскировало второе: после `:last-child` выявился `+` (`.box-label + *`).

Правка (`test_ENV27.py`). Условие положения — то, чего виртуальное дерево не знает (у картинки нет соседей), поэтому
разбор оценивает селектор дважды — положение «выполнено» и «не выполнено» (`_match(tokens, el, structural)`; внутри
`:not()` значение инвертируется). Ответы совпали → селектор от положения не зависит, результат верен (`.read .box >
:last-child` для картинки — `False`: `.box` в её цепочке нет, `render.js` кладёт `figure` в выводы ячейки, а `.box` —
`<aside>` из абзацев markdown); разошлись → `NotImplementedError(селектор)`, и `computed()` красит его как
неверифицируемое (флаг `STRUCTURAL_RX` — как прежде для hover/focus у img/svg). Для `+`/`~` — необходимое условие
`_sibling_context`: брат делит родителя с элементом, значит контекст брата (`>` — родитель, ` ` — предок, `+`/`~` —
следующий гипотетический брат) обязан ложиться на цепочку родителей элемента; не ложится → `False` (`.read .box >
.box-label + *`: у `figure`/`main.read` нет `.box`), ложится → `raise`. Новый тест `test_env105_structural_pseudo_is_decided`:
оба структурных правила и все 4 правила с `+`/`~` app.css → `False` для всех `TARGETS` × 3 тем; 6 мутант-селекторов
(`figure > :last-child`, `figure :first-child`, `:where(figure) > :only-child`, `.figure-svg-light:last-child`,
`figure > :not(:first-child)`, `:is(:last-child, .nope) img`) и `figure > * + img` → `NotImplementedError` ровно
с селектором в сообщении и красный `figure_problems` («непроверяемые селекторы»).

Правка (`test_ENV45.py`). `_cascade` не менялся (docstring: без try/except намеренно — неверифицируемое роняет, а не
пропускается). По ходу найден **латентный дефект с ENV-45** (`aad7369`): «старый CSS» в `test_env45_detector_is_red_on_old_css`
вырезался до первого `}` после `--figure-aspect` — а то встречается в **комментарии** блока, поэтому удалялись только
комментарий и правило `container-type`, правило размера (width auto / height / max-height) оставалось; `!= []` это скрывал
(детектор был красен лишь из-за `container-type`). Теперь `_without_env45` режет по селектору и `var(--figure-aspect)`
в объявлении с контролем «вырезаны ровно 2 правила», а тест требует красного по существу: `("tall width", "100%")`,
`("tall max-height", None)`, `("tall container-type", None)` и ни одной находки «без tall».

Не ослаблено: инварианты ENV-27 (same width light/dark, no fixed height, cap) и ENV-45 (tall: width auto, height
`min(62vh, 100cqw/…)`, `max-height`, `container-type`; wide/без атрибута — как ENV-27) и их мутации на месте; ни одно
правило о положении среди соседей не пропускается молча — доказуемо неприменимое даёт `False`, неверифицируемое — красный.

## 3. Прогоны (Docker `lectorium-stand`, `course-tests:latest`, pytest 9.2.0, `-m "not slow"`)

- Базовая линия до правок: **16 failed, 35 passed, 3 skipped** (113.87 s) — воспроизведена точно.
- `pytest tests/test_ENV28.py tests/test_ENV53.py tests/test_ENV55.py tests/test_ENV37b.py tests/test_ENV45.py
  tests/test_ENV27.py tests/test_ENV01.py -q -m "not slow"` → **135 passed, 27 skipped, 1 deselected** (2:58), 0 failed.
  Skip — как в базовой линии: 24 × `test_ENV28.py:262` `test_env28b_verify_ok_without_rerun` (в контейнере нет
  бинарника `docker` — `shutil.which`), 3 × `test_ENV26.py:371` «нет headless-браузера: ENV-104 проверен структурно».
- Соседи, разделяющие разбор CSS: `tests/test_ENV51.py tests/test_ENV57a.py` → **25 passed, 11 skipped** (36 s).
- `test_env45_detector_is_red_on_old_css` после правки разбора первый раз стал красным по существу (`[('tall
  container-type', None), …]` без width/max-height) — это и вскрыло дефект вырезки из п. 2.5; после `_without_env45` — зелёный.
- `python site/build_site.py` → rc 0 (`lessons: 24, playbook pages: 5, bank pages: 9, env: lessons 24, slides 494`);
  в контейнере с `SITE_BUILD_DIR=/tmp/env62_site_build`, чтобы не трогать `site_build/env`, который раздаёт стенд.

## 4. Коммит и что нужно от ведущего

Коммит: только `tests/test_ENV27.py`, `tests/test_ENV28.py`, `tests/test_ENV37b.py`, `tests/test_ENV45.py`,
`tests/test_ENV53.py`, `tests/test_ENV55.py`, `reports/coder-ENV-62.md`; хеш — в финальном сообщении.

`tests/test_ENV01.py` не трогал. После коммита `test_ENV01E_diff_within_whitelist` будет красным, пока в `ALLOWED_RX`
не добавлена строка (шесть тестовых файлов в списке уже есть):

```python
    r"^reports/coder-ENV-62\.md$",
```

Наблюдение вне границ (не правил): `practice-kit/README.md` в абзаце `verify` говорит «`path` по виду (`lectures/<NN>`,
`practices/<ПN>`, `bank/…`)» — без слэша и со старым обозначением, тогда как правилом проверяется `practices/<NN. …>`
(строка 84 того же README). Мелкая несогласованность текста, не кода; тесты ENV-53/55 её не задевают.
