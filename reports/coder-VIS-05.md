# Отчёт кодера — VIS-05: машинный контроль фигур (`tests/test_VIZ_figures.py`, отчёт `reports/viz-figures.json`)

**Задача:** VIS-05 (спека `specs/VIS-05.md`; ветка `autonomous-merged`, база границ `7f33c07` — закрывающий
коммит VIS-02b, коммит спеки `08c8f59`). **Статус:** реализовано в границах спеки Т.1–Т.9; фигуры не
перевыгонялись, ноутбуки и `figures/**` не менялись. Коммит один, сообщение:
`VIS-05: машинный контроль фигур (tests/test_VIZ_figures.py, конфиг, база после VIS-02b, reports/viz-figures.json; VIS-15/16, VIS-46…VIS-49)`.
`docs/PROGRESS.md`, `IMPROVEMENT-BACKLOG.md` — не трогались (только форман).

## Что сделано по пунктам спеки

### Т.1. Отчёт `reports/viz-figures.json`

Генератор — функции `tests/test_VIZ_figures.py` (`build_report`, `analyze_lesson`, `manifest_totals`,
`fingerprint_of`, `report_json`), отчёт строится по 24 `figures/<slug>/manifest.json` и SVG. Ключи `schema`,
`command`, `fingerprint`, `totals`, `violations`, `lessons` + `diagnostics` (B2, только отчёт). `lessons` —
ровно 23 слага с фигурами (`p5` исключён). Числа — только из разбора; `fingerprint` — sha256 канонической
сериализации sha256 фигур/кадров 24 манифестов (без чтения SVG).

Дословно `totals` из `reports/viz-figures.json`:

```json
{
  "interact_frames_svg": 396,
  "interact_ref_svg": 24,
  "interact_sets": 33,
  "lessons_with_figures": 23,
  "static_figures": 206,
  "static_png_heavy": 6,
  "static_svg": 200,
  "svg_files": 1240
}
```

Дословно `violations` из `reports/viz-figures.json`:

```json
{
  "aspect_non_d3": {"interact": 339, "static": 151},
  "duplicate_static_interact": 13,
  "foreign_color": {"interact": 126, "static": 76},
  "kegel": {"interact": 0, "static": 0},
  "missing_paragraph": 0
}
```

`diagnostics.duplicate_b2_above_threshold` = 6 из 9 не-SVG наборов (порог `dup_b2_jaccard_threshold` = 0.3):
l02 `c34` 0.90625, l06 `gen043` 0.653846, l07 `89a828b83d0e` 0.883721, l09 `gen007` 0.75, l12 `gen009` 0.473684,
l13 `gen015` 0.722222; три plotly-набора l10 — 0.0/0.0/0.057971. B2 — только в отчёт, не в «храповик».

### Т.2. Кегль (переиспользование VIS-6)

`kegel_violation` вызывает `tests/test_VIS02b.py::vis6_problems` (импорт внутри функции); второго красного теста
кегля нет. В отчёт идут нарушения `font-size`/`viewBox` (нарушения `font-family` остаются критерием VIS-6).
PNG-heavy (6) в кегле не участвуют. Сейчас 0/0. Пороги `kegel_min_px`/`kegel_column_px` — в конфиге;
`kegel_config_problems` пробой на синтетическом SVG сверяет, что действующее правило VIS-6 соответствует
числам конфига (подмена любого из них → красный детектор VIS-47).

### Т.3. Цвета данных

Допустимые = все `#rrggbb` из `design/tokens.json` рекурсивно (44 значения) ∪ ахроматика (`r==g==b`) ∪
`config.allowed_extra_colors` (пуст). Распознаются `#rrggbb` и `rgb()/rgba()`. Именованных хроматических цветов
в SVG нет (grep `fill|stroke|stop-color|color` по всем SVG: только `none`), классификатор не расширялся.
Единица — пара light/dark: чужие в light **или** dark → нарушение (данные в темах совпадают, расчёт даёт те же
76/126). Чужие hex по слагу — в `lessons[slug].foreign_colors`.

### Т.4. Aspect по D3 — в отчёт, не в красный набор

`aspect = viewBox_width / viewBox_height` light-SVG; цели `aspect_targets` = [3.0, 2.0, 1.8, 1.0], допуск
`aspect_tolerance` = 0.1 — из конфига. Нарушение — вне допуска всех целей; сейчас 151/339, критерий в
`violations`, быстрые тесты проверяют только «не растёт» (VIS-16).

### Т.5. Дубли «статика + interact»

Метод A: токены `<text>` (слова ≥ 3 букв, регистр нижний) эталонного `interact/…__ref-light.svg` против
статичных `*-light.svg` того же слага, Жаккард ≥ `dup_jaccard_threshold` (0.5). Применяется к 24 SVG-наборам
(после VIS-02b), сейчас 13 (l02 1, l04 3, l08 1, l11 1, l12 4, l15 2, l16 1). l01 `c46` после перевода в SVG:
J = 0.273 — не дубль. B2 (литералы исходника, окно ±`dup_b2_window_cells` = 6, порог 0.3) — только в
`diagnostics`, 9 наборов, 6 выше порога.

### Т.6. Абзац «что показывает вывод»

Единица — code-ячейка с графическим выводом (`image/png`/plotly) или зарегистрированная в `figures[]`/
`interact[]` (238 ячеек корпуса). Маппинг cell-id → индекс: `metadata.id`/`id`, иначе `c<idx>`/`#<idx>`
(манифесты — `c<idx>`, ENV-58 — `#idx`; в l12 id совпадают с ноутбуком). Проверяется ближайшая следующая
markdown-ячейка: строки-заголовки `#…` и HTML-теги снимаются; абзац есть, если проза матчится хотя бы с одним
`paragraph_signal` (включая зачин «Что показывает вывод») или её длина ≥ `paragraph_min_chars` (40). Исключения
— 49 записей (slug, cell, reason) в конфиге: 33 `interact[]`-ячейки (объяснение в виджете/кадре), 10 plotly-
ячеек l10 (вне `interact[]`), 6 иллюстраций/схем в конце раздела (l01 `nXpHz8_18cXK`, `-9v9yTeR8pvy`; l02
`c15`, `c18`; l04 `fY53dN_K1Mh5`; l08 `Y1zw5LXDk46D` — пояснение в предшествующем абзаце/подписях, следующий
markdown — заголовок нового раздела). Сейчас 0 нарушений (база 0).

### Т.7. Конфиг — единственный источник

`tests/viz-figures-config.json`: `aspect_targets`, `aspect_tolerance`, `dup_jaccard_threshold`,
`dup_b2_jaccard_threshold`, `dup_b2_window_cells`, `allowed_extra_colors` (`[]`),
`kegel_min_px`/`kegel_column_px`, `paragraph_min_chars`, `paragraph_signal`, `paragraph_exceptions`
(`{slug, cell, reason}`). Детектор `threshold_literal_problems` ловит в исходнике теста числовой литерал любого
порога из конфига (сверие по типу, чтобы `2` не путался с `2.0`); подмена каждого порога в конфиге меняет
вердикт своих детекторов (`test_inv_vis47_config_drives_detectors`).

### Т.8. Базовая линия

`tests/fixtures/viz-figures-baseline.json`: `violations` из Т.1 (`schema` 1, `after` VIS-02b): кегль 0/0,
цвета 76/126, aspect 151/339, дубли 13, абзац 0. VIS-16 — `ratchet_problems`: по каждому из пяти критериев
(для пар — по каждой компоненте static/interact) `текущий ≤ база`; мутанты (рост в отчёте / занижение базы →
красный; падение — зелёный) проверены.

### Т.9. Быстрый набор не тяжелеет

Все SVG читает только `analyze_lesson`; вызывается он из slow-теста по одному слагу (24 параметризованных
tests) и slow-пересборки отчёта (2 прогона генератора → байт-равный JSON, запись артефакта). Быстрый набор
читает только манифесты/конфиг/базу/отчёт/исходник и (для VIS-49) git. `vis48_problems` статически проверяет:
ни один быстрый тест (транзитивно) не доходит до SVG-читающей функции; нет вызовов на уровне модуля; есть
ровно один параметризованный slow-тест по `MANIFEST_SLUGS`. Детектор ловит быстрый тест с `build_report()` и
снятый `@pytest.mark.slow`.

### Инварианты и тесты

- **VIS-15** (fast): `report_problems` — схема, `command` = slow-команда, totals из манифестов, `lessons` = 23
  слага с фигурами; суммы по занятиям = агрегатам (`lesson_sum_problems`); детекторы мутантов. Slow:
  разбор каждого слага равен `lessons[slug]`; пересборка отчёта двумя прогонами байт-равна и записывает артефакт.
- **VIS-16** (fast): `ratchet_problems` против фикстуры; детекторы роста/занижения; эвристика абзаца на
  синтетике (заголовок без абзаца → нарушение, проза/сигнал/исключение — нет).
- **VIS-46** (fast): `fingerprint` = пересчёт по 24 манифестам (STALE-детектор); чистота генератора
  (`generator_purity_problems`: без времени/случайности, обход каталогов только через `sorted`, `sort_keys=True`
  в `fingerprint_of`/`report_json`) + детекторы. Slow: два независимых прогона → байт-равный JSON.
- **VIS-47** (fast): валидность конфига, `allowed_extra_colors` пуст, пороги управляют детекторами, литерал
  порога в исходнике ловится.
- **VIS-48** (fast): `vis48_problems` + детектор.
- **VIS-49** (fast): `ALLOWED_RX`/`FORBIDDEN_RX` по спеке, `BASE = 7f33c07`, `START = 08c8f59`,
  `INHERITED_PATHS` (BASE..START = 6 путей: `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`,
  `reviews/visual-style/env45-retint.md`, `specs/VIS-05.md`, `tests/test_ENV01.py`, `tests/test_VIS02b.py`);
  полный дифф = inherited ∪ задача; детекторы списков, синтетической истории, заморозки закрывающего коммита,
  учёта унаследованных путей.

`tests/test_ENV01.py`: в `ALLOWED_RX` добавлены строки из спеки (комментарий + `tests/test_VIZ_figures.py`,
`tests/viz-figures-config.json`, `tests/fixtures/viz-figures-baseline.json`, `reports/viz-figures.json`,
`reports/(coder|tester|reviewer)-VIS-05.md`, `reports/cycles/VIS-05-.*.json`; `^specs/VIS-05\.md$` уже был).
`tests/README.md`: строка `tests/test_VIZ_figures.py` в «Что уже есть» + раздел «Машинный контроль фигур
(VIS-05)» с командами отчёта/тестов и описанием конфига/фикстуры.

## Проверки (дословные последние строки)

1. **Целевой Docker-прогон** (команда задания; `course-tests:latest`, `-m "not slow"`, `-p no:cacheprovider`,
   `-rfEs`; до закрывающего коммита — дерево файлов совпадает с коммитом):

```
SKIPPED [1] tests/test_VIS02b.py:657: build.py --verify сверяет id docker-образа (нужен docker)
65 passed, 1 skipped, 25 deselected in 309.28s (0:05:09)
```

   25 deselected — slow-тесты VIS-05 (24 параметризованных по слагам + пересборка отчёта).

2. **Slow-тесты по одному (Docker, точечно; полный slow-прогон — за тестером):**

```
.                                                                        [100%]
1 passed in 2.13s
```

   (`tests/test_VIZ_figures.py::test_inv_vis15_slow_lesson_analysis_matches_report[l01]`)

```
.                                                                        [100%]
1 passed in 15.54s
```

   (`tests/test_VIZ_figures.py::test_inv_vis15_vis46_slow_report_rebuild_is_byte_identical`; артефакт
   перезаписан тем же содержимым — нативный дважды пересобранный JSON совпал с файлом байт-в-байт).

3. **Быстрый набор VIS-05 (Docker)**: `20 passed, 25 deselected in 10.31s` (повтор с `--durations`: 10.62s;
   до закрывающего коммита 7.34s из них — `test_inv_vis49_boundary_task_diff_*` с `git diff`/`ls-files` по
   несмещённому рабочему дереву на смонтированном volume; нативно прямые вызовы всех быстрых функций — 0.9s).
   **До/после:** до VIS-05 этих тестов в быстром наборе не было (вклад 0); после — вклад файла ~10 с в Docker
   до коммита (pytest-сессия) при 0.9 с полезной работы, без новых чтений SVG. Замер после закрывающего
   коммита — за тестером (boundary-тест читает только коммиты, `git diff` между коммитами ~0.15 с).

4. **Нативный генератор токенов** (`$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe design\build_tokens.py --check`):

```
design/tokens.json: OK
tokens rc=0
```

5. **Нативная сборка сайта** (`$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe site\build_site.py`, после
   Docker-прогонов, не одновременно):

```
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 510
site rc=0
```

6. **Утечки `http.server 8010`:** не обнаружено (`Get-CimInstance Win32_Process`, фильтр по CommandLine).

7. **Границы:** `git status --short` — только разрешённые спекой пути (`tests/test_VIZ_figures.py`,
   `tests/viz-figures-config.json`, `tests/fixtures/viz-figures-baseline.json`, `reports/viz-figures.json`,
   `tests/README.md`, `tests/test_ENV01.py`, `reports/coder-VIS-05.md`); ноутбуки, `figures/**`, `env/**`,
   `design/**`, `site/**`, ADR, `tests/test_VIS01.py`, `tests/test_VIS02b.py`, бэклог/PROGRESS не менялись.

## Файлы и строки

| Файл | +/− |
|---|---|
| `tests/test_VIZ_figures.py` | новый, 1426 строк (генератор отчёта Т.1–Т.6 + тесты VIS-15/16/46…49) |
| `tests/viz-figures-config.json` | новый, 281 строка (пороги, `paragraph_signal`, 49 исключений с причинами) |
| `tests/fixtures/viz-figures-baseline.json` | новый, 20 строк (база VIS-16 после VIS-02b) |
| `reports/viz-figures.json` | новый, 872 строки (артефакт, генерируется slow-командой) |
| `tests/README.md` | +18 / −0 (строка `test_VIZ_figures.py` + раздел «Машинный контроль фигур (VIS-05)») |
| `tests/test_ENV01.py` | +8 / −1 (`ALLOWED_RX`: 6 новых строк VIS-05 + комментарий) |
| `reports/coder-VIS-05.md` | этот отчёт |

## Расхождения со спекой

1. **Тёмная пара в скрипте архитектора.** `site_out/analysis/viz05_baseline.py::_pair_foreign` строил словарь
   по тёмным путям, а искал в нём light-путь (никогда не находил) — фактически считал «чужие» только по
   light-SVG. Канонический детектор VIS-05 по Т.3 объединяет light **и** dark (единица — пара); числа
   совпали (76/126): цвета данных в темах одинаковы (restyle не трогает данные). База не пересчитывалась.
2. **База/старт границ.** В спеке названы «закрывающий коммит VIS-02b (67da2a9/7f33c07…)» и «первый коммит
   после 7f33c07, добавивший `specs/VIS-05.md`». В истории ветки закрывающий VIS-02b — `7f33c07` (отчёт
   ревьюера PASS; далее `4203c16` — закрытие бэклога/PROGRESS, `223fd5d` — правка формулировки VIS-42), коммит
   спеки — `08c8f59`. Принято `BASE = 7f33c07`, `START = 08c8f59`; `BASE..START` = 6 унаследованных путей
   (`INHERITED_PATHS`), они не считаются диффом задачи.
3. **Эвристика абзаца и исключения.** Спека задаёт только категории исключений и «слова-сигналы + зачин».
   Реализовано: ближайшая следующая markdown-ячейка без строк-заголовков/HTML-тегов; абзац есть при сигнале
   из `paragraph_signal` или длине прозы ≥ `paragraph_min_chars`; в конфиг добавлены `paragraph_min_chars` (40)
   и `dup_b2_window_cells` (6) — это пороги, и по VIS-47 они лежат в конфиге, а не в коде. Исключений 49:
   33 `interact[]`, 10 plotly-ячеек l10 вне `interact[]`, 6 иллюстраций/схем в конце раздела (пояснение —
   в предшествующем абзаце/подписях, следующий markdown — заголовок нового раздела). Каждое — с причиной;
   список не подгонялся под прогон: с ним 238 проверяемых ячеек дают 0 нарушений.
4. **Расширение схемы отчёта.** Помимо ключей примера Т.1 в `lessons[slug]` добавлены явные разбивки
   `kegel_static`/`kegel_interact`, `foreign_color_interact`, `aspect_non_d3_interact`, `interact_svg_pairs`,
   `missing_paragraph_cells`, `foreign_colors` (чужие hex по слагу — требование Т.3), а на верхнем уровне
   `diagnostics` с B2 (9 наборов, 6 выше порога). Обязательные ключи Т.1 на месте; B2 в «храповик» не входит.
5. **Параметризация slow.** Выбрано 24 параметризованных теста по слагам + один slow-тест пересборки
   (два независимых прогона генератора, запись артефакта). Полный slow-прогон всех 25 в Docker кодера не
   запускался (по регламенту — по одному тесту; проверены `l01` и пересборка; нативный генератор всех 24
   слагов — 0.45 с на прогон).
6. **Замер «быстрого набора до/после»** выполнен на целевом наборе и на файле VIS-05 в Docker (см. «Проверки»
   п. 3); полный быстрый набор `tests/ -m "not slow"` не прогонялся (по README тестов его длительность
   ~46 мин, Q18). Вклад VIS-05 без новых чтений SVG.
