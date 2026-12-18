# Тест-отчёт VIS-06

**Задача:** VIS-06 (пилот фигур лекций 06/07/09: превью `figures/viz/preview.html`, попилотная база и храповик;
без правки `TOOL_FILES` и перевыгонки) · **Спека:** `specs/VIS-06.md` · **Роль:** тестер (`tester-vis06`) ·
**Ветка:** `autonomous-merged` · **HEAD кодера:** `fc4fd1b` · **База границ:** `cdd2e89` (закрывающий коммит VIS-05) ·
**Старт диффа:** `ea5647b` (коммит спеки VIS-06) · **Дата:** 2026-12-18.
**Окружение:** Docker `course-tests:latest` — все pytest-прогоны; нативно `.venv-tests\Scripts\python.exe` —
только вспомогательные сверки без pytest (хеши, канонический пересчёт отчёта, разбор превью/фикстуры).
Ничего не устанавливалось, фигуры не перевыгонялись, `--basetemp` не задавался.

## Сводка

- **Инварианты VIS-17, VIS-18, VIS-50, VIS-51, VIS-52, VIS-53, VIS-54 — все PASS. Итог: ALL_PASS.**
- `tests/test_VIS06.py`: **20 функций-тестов**, одна параметризована по 3 слотам → **22 тест-кейса**
  (**19 passed + 3 skipped** в быстром прогоне; skip — `build.py --verify` без docker внутри образа).
- Независимо подтверждено: **24/24** манифеста свежие (`tool_sha256`/`notebook_sha256`/`requirements_sha256` =
  `_env_hashes(занятие)` и `cache_key` = `_cache_key(хеши, docker_image_id)`); канонический пересчёт
  `reports/viz-figures.json` **байт-равен** (20 126 символов, sha256 `24896cb4…4ae3b4a`); попилотная база
  равна отчёту по 7 критериям и 4 счётчикам; превью — **7211 Б**, sha256
  `1b0062be…03770c8`, **19 пар** (18 SVG + 1 PNG) = 38 `<img>`, внешних URL 0, JS 0, все `src` локальны
  и файлы существуют; чужие цвета пилота: l06 — 239 hex (1 + 238), l07 — 1, l09 — 1, множество равно документу;
  `figures/viz/` без `manifest.json`/`interact/`; глоб манифестов = 24; границы диффа соблюдены.
- Тестер усилил **три** места в `tests/test_VIS06.py` (+11 / −2 строки, без ослабления):
  1) VIS-18: база сверяется с отчётом не только по 7 критериям, но и по 4 счётчикам, и имеет ровно
     7+4 ключа на слаг;
  2) VIS-51: детектор несуществующего локального файла при том же числе `<img>` (замена `src`, а не
     лишняя картинка) с проверкой сообщения «не существует»;
  3) VIS-53: явная проверка «без сокрытия» — `allowed_extra_colors == []`.
  Реализация, фикстура, отчёт-артефакт, конфиг, `tests/README.md`, `tests/test_ENV01.py` не правились.
- Прогон (a), Docker, дерево кодера: `134 passed, 7 skipped, 25 deselected in 268.55s (0:04:28)`.
- Прогон (b), slow-блок 25 тестов, Docker: `25 passed, 20 deselected in 25.33s`; артефакт
  `reports/viz-figures.json` не изменился (`git status` — только правка тестера).
- Прогон `test_VIS06.py -m "not slow"` после правок тестера: `19 passed, 3 skipped in 14.50s`.
- Прогон (c) после коммита тестера на чистом дереве: см. «Прогоны» (дословная последняя строка).
- Утечек `python -m http.server 8010` не обнаружено; процессы на 8765 не трогались.

## По инвариантам

### VIS-17: 3 пилотных манифеста свежие; `--verify` (или skip без docker)
- Тесты (`tests/test_VIS06.py`):
  - `test_inv_vis17_pilot_manifests_are_fresh` (стр. 146–154) — все три манифеста существуют; glob
    `figures/*/manifest.json` по слагам = 24; `pilot_freshness_problems == []`;
  - `test_inv_vis17_detector_tampered_pilot_manifest_caught` (стр. 157–173) — подмена `tool_sha256`/
    `notebook_sha256`/`requirements_sha256`/`cache_key`, пропажа манифеста;
  - `test_inv_vis17_verify_ok_without_rerun` (стр. 177–185, 3 параметра) — `build.py --lesson <slug> --verify`;
  - проверяющая функция `pilot_freshness_problems` (стр. 114–143).
- Статус: **PASS**.
- Факты (независимая нативная сверка `figures/build.py::_env_hashes`/`_cache_key`/`_manifest_ok`/`_verify_lesson`,
  без опоры на тест):
  - `tests/requirements-tests.txt`: sha256 `cc94c7c285d2…8c008` (совпал у всех трёх манифестов);
  - ноутбуки: l06 `74083e73bff7…a87f7`, l07 `15d4d0e55c44…`, l09 `b5356667524e…` — совпали с
    `notebook_sha256` манифестов и с `_env_hashes(lesson)[0]`;
  - `tool_sha256` всех трёх = `25a05e1ee596…1cfa` = `_env_hashes(lesson)[2]`; `cache_key` =
    `_cache_key(nb_sha, req_sha, tool_sha, docker_image_id)` (l06 `309a84e0937a…`, l07 `e02bf902498d…`,
    l09 `bbb249e68db7…`), `docker_image_id` манифестов = текущий id образа
    `sha256:b42878a2ac65…de905`;
  - `_manifest_ok` = True для всех трёх; тело `--verify` (`_verify_lesson`: тяжёлые ячейки, D4, interact)
    для l06/l07/l09 вернуло `[]` (OK). Дополнительно 24/24 манифеста проходят проверку хешей/`cache_key`/
    `_manifest_ok`.
- `--verify` в Docker: `shutil.which('docker')` внутри образа пуст → **3 skip** (строка 181):
  ```
  SKIPPED [3] tests/test_VIS06.py:181: build.py --verify сверяет id docker-образа (нужен docker)
  ```
  На хосте `figures/build.py --lesson 6 --verify` **не удалось выполнить**: python-подпроцесс получает
  `permission denied while trying to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine`
  (прямой `docker inspect` из оболочки в этой сессии работает и даёт тот же id образа; в песочнице
  python-потомок не получает доступ к named pipe Docker). Это ограничение окружения, не кода: при
  подставленном фактическом `docker_image_id` `cache_key`/`_manifest_ok`/`_verify_lesson` для всех трёх
  слагов OK (см. выше). Итог: **skip зафиксирован, 3/3 эквивалентные проверки пройдены** (24/24 манифестов
  по хешам).
- Детектор: подмена каждого из трёх хешей → нарушение с ключом в сообщении; подмена `cache_key` →
  нарушение; пропавший манифест l07 → нарушение. Проверено в прогоне (a).
- Лог: `19 passed, 3 skipped in 14.50s` (`test_VIS06.py -m "not slow"`).

### VIS-18: попилотный храповик (нарушения ≤ базы; база = отчёт)
- Тесты (`tests/test_VIS06.py`):
  - `test_inv_vis18_pilot_ratchet_not_above_baseline` (стр. 216–233);
  - `test_inv_vis18_detector_inflated_pilot_violation_caught` (стр. 235–249);
  - проверяющая функция `pilot_ratchet_problems` (стр. 190–213).
- Статус: **PASS**.
- Факты (база сверена с `reports/viz-figures.json` и с каноническим пересчётом; формат — 7 ключей-критериев +
  4 счётчика на слаг):

  | слаг | static_figures | static_svg | interact_sets | interact_svg_pairs | kegel_violations | foreign_color_figures | foreign_color_interact | aspect_non_d3 | aspect_non_d3_interact | duplicate_static_interact | missing_paragraph |
  |---|---|---|---|---|---|---|---|---|---|---|---|
  | l06 | 7 | 7 | 2 | 21 | 0 | 2 | 0 | 5 | 21 | 0 | 0 |
  | l07 | 5 | 5 | 2 | 21 | 0 | 1 | 0 | 4 | 21 | 0 | 0 |
  | l09 | 7 | 6 | 2 | 6 | 0 | 1 | 0 | 6 | 6 | 0 | 0 |

  Все 11 ключей каждого слага в базе равны отчёту; `foreign_color_interact` = 0, дубли/абзац/кегль = 0;
  факты Ф.1 спеки (2/5/21, 1/4/21, 1/6/6, Σ 19/18/4/15/48) совпали.
- Храповик строгий: `cur > base` → нарушение; уменьшение значения в отчёте допустимо (нужно для VIS-06);
  занижение базы на 1 → нарушение; завышение отчёта на +1 по каждому из 7 ключей и каждому из 3 слагов →
  нарушение. Тестер добавил проверку, что база — ровно срез отчёта: множество ключей =
  `7 критериев ∪ 4 счётчика`, значения всех 11 равны отчёту (раньше сверялись только 7 критериев, счётчики —
  лишь тип `int`; дыра «счётчик базы мог разойтись с отчётом» закрыта).
- Детектор: `+1` в отчёте (все 7 ключей × 3 слага) → нарушение; `-1` в отчёте → `[]`;
  `-1` в базе (все 7 × 3) → нарушение. Все 42 мутанта проверены.
- Лог: fast-прогон (a) — тесты VIS-18 PASSED.

### VIS-50: граница инструмента (`TOOL_FILES` и `figures/<slug>/` не тронуты; 24 `tool_sha256`)
- Тесты (`tests/test_VIS06.py`):
  - `test_inv_vis50_tool_files_and_figure_dirs_untouched` (стр. 277–296);
  - `test_inv_vis50_detector_tool_byte_change_changes_hash` (стр. 301–324);
  - `test_inv_vis50_detector_tool_paths_are_forbidden` (стр. 326–329);
  - константа `TOOL_FILES` (стр. 56–66, 9 путей — совпадает с `build.TOOL_FILES`).
- Статус: **PASS**.
- Факты (git и хеши):
  - `git diff --name-only ea5647b fc4fd1b` — ровно 7 путей: `figures/viz/build_preview.py`,
    `figures/viz/preview.html`, `reports/coder-VIS-06.md`, `tests/README.md`,
    `tests/fixtures/viz-figures-pilot-baseline.json`, `tests/test_ENV01.py`, `tests/test_VIS06.py`.
    `TOOL_FILES` в диффе — 0; `figures/(l\d\d|p\d)/` — 0;
  - `tool_sha256` **всех 24** манифестов = `_env_hashes(занятие)[2]` = `25a05e1ee596…1cfa`
    (независимо проверено по 24 манифестам; `build.TOOL_FILES ==` список теста);
  - детектор изменённого байта: копия `TOOL_FILES` + `requirements-tests.txt` + синтетический ноутбук,
    `monkeypatch.setattr(build, 'ROOT', tmp_path)`, хеш до правки = боевому `25a05e1e…`, после дописанного
    байта в `figures/runner.py` хеш меняется; `build.TOOL_FILES` не подменяется;
  - детектор списков: каждый из 9 `TOOL_FILES` и образцы `figures/l06/manifest.json`,
    `figures/l06/b11-weekly-light.svg` → `in_forbidden` и `outside_allowed` непусты.
- Лог: fast-прогон (a) — тесты VIS-50 PASSED.

### VIS-51: превью — пары light/dark пилота, локальные `src`, без URL/JS, детерминизм
- Тесты (`tests/test_VIS06.py`):
  - `test_inv_vis51_preview_pairs_local_and_files_exist` (стр. 396–408);
  - `test_inv_vis51_preview_is_generated_deterministically` (стр. 410–417);
  - `test_inv_vis51_detector_broken_preview_caught` (стр. 419–442);
  - проверяющая функция `preview_problems` (стр. 347–394).
- Статус: **PASS**.
- Факты (независимый разбор `figures/viz/preview.html` и манифестов):
  - файл существует, вес **7211 байт**, sha256
    `1b0062bea77b9c09ae611c9f3ffb0dbde09fd6281717015e3026ae45f03770c8` (совпал с отчётом кодера);
  - фигур в трёх манифестах: l06 — 7, l07 — 5, l09 — 7 (`TwqqpRb125sI` — PNG-heavy) → **19 фигур**
    (18 SVG + 1 PNG) → **38 `<img>` = 19 пар** light/dark; уникальных `src` — 38;
  - все `src` относительные (`../l06/…`, `../l07/…`, `../l09/…`), ни одного `http://`/`https://`, ни одного
    `<script`; каждый `src` разрешается в существующий файл (0 отсутствующих);
  - генератор `figures/viz/build_preview.py` (stdlib: `html`, `json`, `re`, `struct`, `pathlib`) —
    `module.render()` дважды даёт одинаковый текст, равный файлу; параметров времени/случайности нет;
    страница не инлайнит SVG (только `<img>`);
  - подпись каждой карточки — `слаг · cell · aspect` (проверено выборочно: `l06 · b11-weekly · aspect 3.38`,
    `l06 · viz_expectation · aspect 3.47`, `l06 · QliO3mPOXe0v · aspect 2.61`).
- Детектор: удалена строка `<img src="../l06/b11-weekly-dark.svg" …>` → нарушение (пропавшая пара);
  `src` заменён на `https://example.com/x.svg` → нарушение (внешний URL); добавлена лишняя
  `<img src="../l01/x-light.svg">` → нарушение; **новое тестером**: `../l06/b11-weekly-dark.svg` заменён на
  несуществующий локальный `../l06/b11-weekly-dark-missing.svg` при том же числе `<img>` → нарушение с
  сообщением «не существует»; добавлен `<script>1</script>` → нарушение. Все мутанты проверены.
- Лог: fast-прогон (a) — тесты VIS-51 PASSED.

### VIS-52: `figures/viz/` не ломает глоб манифестов
- Тесты (`tests/test_VIS06.py`):
  - `test_inv_vis52_viz_dir_does_not_break_manifest_glob` (стр. 455–464);
  - `test_inv_vis52_detector_viz_manifest_or_interact_caught` (стр. 466–481);
  - проверяющая функция `viz_dir_problems` (стр. 444–453).
- Статус: **PASS**.
- Факты:
  - `figures/viz/` содержит только `build_preview.py` и `preview.html` (плюс игнорируемый `__pycache__`);
    `figures/viz/manifest.json` нет, `figures/viz/interact/` нет;
  - `sorted(ROOT.glob('figures/*/manifest.json'))` = **24** (`l01…l17`, `p1…p7`);
  - `tests/test_VIS01.py::MANIFESTS` = **24** (стр. 78: `ROOT.glob('figures/*/manifest.json')` без фильтра;
    стр. 726: `assert len(MANIFESTS) == SLUGS`); слага `viz` среди них нет;
  - детектор на tmp: `figures/viz/manifest.json` → нарушение; `figures/viz/interact/` → нарушение;
    glob без фильтра с лишним манифестом даёт 2 вместо 1.
- Лог: fast-прогон (a) — тесты VIS-52 PASSED.

### VIS-53: чужие цвета пилота = документированному множеству; без сокрытия
- Тесты (`tests/test_VIS06.py`):
  - `test_inv_vis53_foreign_colors_equal_documented` (стр. 552–565);
  - `test_inv_vis53_detector_undocumented_and_stale_colors_caught` (стр. 568–596);
  - проверяющие функции `foreign_color_problems` (стр. 485–529), `exception_cell_problems` (стр. 531–549).
- Статус: **PASS**.
- Факты (независимо: отчёт, канонический детектор по светлому/тёмному SVG, фикстура):
  - `reports/viz-figures.json`: `foreign_colors` l06 — **239** hex (239 = 1 + 238), l07 — **1** (`#dd8452`),
    l09 — **1** (`#8172b3`); `foreign_color_figures` = 2 / 1 / 1; `foreign_color_interact` = 0 / 0 / 0;
  - фикстура: 4 записи `foreign_color_exceptions`:

    | слаг | cell | hexes | множество |
    |---|---|---|---|
    | l06 | `Gc_niXtqCy2M` | 238 | **237** шагов `RdBu` + `#edb120` (звезда) |
    | l06 | `QliO3mPOXe0v` | 1 | `#dd8452` |
    | l07 | `34777e7daf50` | 1 | `#dd8452` |
    | l09 | `T2ArvFTq1WZA` | 1 | `#8172b3` |

  - множества hex отчёта и документа равны по каждому слагу (l06 — 239 = 1 + 238, l07 — 1, l09 — 1);
    все 4 `cell` есть в `figures` манифестов и являются SVG-парами; `reason` непуст; hex — `#rrggbb`
    в нижнем регистре; сумма записей = 4 = Σ `foreign_color_figures`;
  - **без сокрытия**: `tests/viz-figures-config.json::allowed_extra_colors == []` (независимо и явной
    проверкой тестера в VIS-53; также закреплено `tests/test_VIZ_figures.py::test_inv_vis47_config_is_single_source_and_valid`,
    стр. 1181):
    ```
    assert cfg['allowed_extra_colors'] == []
    ```
  - цвета не «переименованы»: фикстура получена каноническим детектором `foreign_colors_in_text` по паре
    light/dark; перепроверка по каждой фигуре дала ровно те же множества.
- Детектор: новый чужой hex в отчёте l06 (`#123456`) → нарушение; лишний hex в документе → нарушение;
  подменённый hex l09 → нарушение; удалены записи l06 → нарушение; убран один hex из `Gc_niXtqCy2M` →
  нарушение.
- Лог: fast-прогон (a) — тесты VIS-53 PASSED.

### VIS-54: границы диффа (`START..<закрывающий>` ⊆ разрешённых; «Не входит» нет)
- Тесты (`tests/test_VIS06.py`):
  - `test_inv_vis54_boundary_task_diff_within_allowed_and_no_forbidden` (стр. 655–675);
  - `test_inv_vis54_boundary_detectors_lists` (стр. 678–704);
  - `test_inv_vis54_boundary_detector_synthetic_history` (стр. 731–749);
  - `test_inv_vis54_boundary_closing_commit_freezes_end` (стр. 752–768);
  - `test_inv_vis54_boundary_inherited_spec_commit_accounted` (стр. 771–789);
  - константы: `BASE = 'cdd2e89'`, `START = 'ea5647b'`, `INHERITED_PATHS` (7 путей), `ALLOWED_RX`,
    `FORBIDDEN_RX` (стр. 598–653); функции `_closing_commit`/`_task_paths`/`outside_allowed`/`in_forbidden`.
- Статус: **PASS**.
- Факты (git):
  - `git diff --name-only cdd2e89 ea5647b` — ровно 7 путей = `INHERITED_PATHS`:
    `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`, `reports/reviewer-VIS-05.md`, `reports/tester-VIS-05.md`,
    `specs/VIS-06.md`, `tests/test_ENV01.py`, `tests/test_VIZ_figures.py`;
  - дифф задачи `ea5647b..fc4fd1b` — 7 путей (см. VIS-50), все ⊆ `ALLOWED_RX`; `outside_allowed` = `[]`,
    `in_forbidden` = `[]`;
  - полный дифф `cdd2e89..fc4fd1b` = `INHERITED_PATHS ∪ task` (равенство множеств проверено);
  - закрывающий коммит: первый после `START`, добавивший `tests/test_VIS06.py` → **`fc4fd1b`**; правки
    тестера после него в замороженный дифф `START..fc4fd1b` не входят;
  - «Не входит» не тронуто: ноутбуков — 0, `figures/<slug>/` — 0, `figures/*.py` — 0, `env/**` — 0,
    `design/**` — 0, `site/**` — 0, `docs/decisions/**` — 0, `tests/test_VIS01.py` — 0,
    `tests/test_VIS02b.py` — 0, `IMPROVEMENT-BACKLOG.md`/`docs/PROGRESS.md` в диффе задачи — 0
    (только унаследованные).
- Детекторы: список разрешённых проходит (`specs/VIS-06.md`, `figures/viz/build_preview.py`,
  `figures/viz/preview.html`, фикстура, `tests/test_VIS06.py`, `tests/README.md`, `tests/test_ENV01.py`,
  `reports/viz-figures.json`, `reports/{coder,tester,reviewer}-VIS-06.md`, `reports/cycles/VIS-06-*.json`);
  30 запрещённых путей (ноутбуки, `TOOL_FILES`, фигуры, `figures/viz` вне двух файлов, `env/design/site`,
  `docs/decisions`, `test_VIS01/VIS02b`, backlog/PROGRESS) → `in_forbidden` и `outside_allowed`;
  синтетическая история: правка после закрывающего коммита не входит в дифф, запрещённый путь внутри задачи
  ловится; заморозка конца: правка `figures/palette.py` после `task` не входит; унаследованный коммит спеки
  не входит в дифф задачи, полный дифф = inherited ∪ task.
- Лог: fast-прогон (a) — тесты VIS-54 PASSED (git в образе есть).

## Независимый пересчёт (нативно, без импорта теста)

- **Манифесты (VIS-17/50):** 24/24: `tool_sha256 == _env_hashes(lesson)[2]`, `notebook_sha256` =
  sha256 ноутбука, `requirements_sha256` = sha256 `tests/requirements-tests.txt` (`cc94c7c285d2…8c008`),
  `cache_key` = `_cache_key(хеши, docker_image_id)`, `_manifest_ok` = True; `tool_sha256` всех 24 =
  `25a05e1ee596…1cfa`. Для l06/l07/l09 `_verify_lesson` = `[]`; id образа совпадает с
  `docker_image_id` манифестов (`sha256:b42878a2ac65…de905`).
- **Отчёт (VIS-05/46):** `test_VIZ_figures.py::build_report()` пересчитан нативно: `report_json(report)`
  байт-равен `reports/viz-figures.json` (`byte_equal True`, 20 126 символов, sha256
  `24896cb4ccfeacf1c5fbf1d244bd8b12256c1d02addfee57ed02fa1474ae3b4a`), два прогона равны
  (`two_runs_equal True`). Значения пилота (см. таблицу VIS-18) совпали.
- **Фикстура (VIS-18/53):** 3 слага × (7 критериев + 4 счётчика) равны отчёту; 4 записи чужих цветов;
  hex-множества отчёта = документу (239/1/1); `allowed_extra_colors` = `[]`.
- **Превью (VIS-51):** 7211 Б, sha256 `1b0062be…03770c8`; 38 `<img>` = 19 пар (18 SVG + 1 PNG l09
  `TwqqpRb125sI`); 0 внешних URL, 0 `<script>`, 0 отсутствующих файлов, все `src` — `../<slug>/…`.
- **Глоб (VIS-52):** `figures/*/manifest.json` = 24, `tests/test_VIS01.py::MANIFESTS` = 24,
  `figures/viz/manifest.json`/`interact/` отсутствуют.
- **Границы (VIS-54):** `cdd2e89..ea5647b` = 7 унаследованных путей; `ea5647b..fc4fd1b` = 7 путей задачи;
  `cdd2e89..fc4fd1b` = объединение.

## Прогоны

Утечки `python -m http.server 8010` перед прогонами проверены (`Get-CimInstance Win32_Process`, фильтр по
CommandLine, исключая свой PID и оболочки): не обнаружено; процессы на 8765 не трогались.

### (a) Целевой быстрый набор, Docker, дерево кодера
Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS06.py tests/test_VIZ_figures.py tests/test_VIS02b.py tests/test_VIS01.py tests/test_ENV01.py tests/test_ENV45.py tests/test_ENV58.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis06-a.log`; дословные последние строки:
```
SKIPPED [3] tests/test_VIS06.py:181: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [1] tests/test_VIS02b.py:657: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [3] tests/test_ENV26.py:371: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
134 passed, 7 skipped, 25 deselected in 268.55s (0:04:28)
```
(25 deselected — slow-тесты VIS-05: 24 параметризованных по слагам + пересборка. Прогон повторён на
дереве с правками тестера для `test_VIS06.py`: `19 passed, 3 skipped in 14.50s`, лог `vis06-test.log`.)

### (b) Slow-блок целиком, Docker
Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIZ_figures.py -q -m slow -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis06-b.log`; дословная последняя строка:
```
25 passed, 20 deselected in 25.33s
```
Итог: **25 из 25 прошли**, 20 быстрых deselected; `git status --short` после прогона — только
`M tests/test_VIS06.py` (правка тестера), `reports/viz-figures.json` не изменился (пересборка байт-равна).

### (c) После коммита тестера, чистое дерево
Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS06.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis06-c.log`; дословная последняя строка:
```
44 passed, 3 skipped in 96.97s (0:01:36)
```
Дерево чистое (`git status` пуст), один коммит тестера; закрывающий коммит остаётся `fc4fd1b`.

## Расхождения с кодером / спекой

1. **Число hex `RdBu` в отчёте кодера (уточнение, не нарушение инварианта).** В `reports/coder-VIS-06.md`
   (Т.2, таблица) для l06/`Gc_niXtqCy2M` написано «238 hex (RdBu) + `#edb120`» (и в расхождении 2 —
   «238 шагов `RdBu`»). Фактически канонический детектор по паре light/dark даёт для этой фигуры **238**
   чужих hex: **237** шагов `RdBu` + `#edb120` (проверено по `matplotlib` RdBu: `#edb120` в colormap
   отсутствует; пересечение с `RdBu` = 237). Фикстура и отчёт согласованы (l06: 1 + 238 = 239;
   `Gc_niXtqCy2M`: 238). Ошибка только в формулировке отчёта кодера; инварианты VIS-53/VIS-18 не нарушены.
2. **`--verify` на хосте.** В Docker-образе `course-tests:latest` docker CLI отсутствует → 3 skip по
   `test_VIS06.py:181` (как и предусмотрено спекой Т.5: «без docker — skip»). На хосте python-подпроцесс
   `figures/build.py --verify` не может обратиться к named pipe Docker (`permission denied while trying to
   connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine`), хотя прямой `docker inspect`
   из оболочки доступен и даёт тот же id образа; эквивалентные проверки (`_env_hashes`/`_cache_key`/
   `_manifest_ok`/`_verify_lesson` с фактическим `docker_image_id`) для l06/l07/l09 OK, 24/24 манифестов по
   хешам OK. Ограничение окружения зафиксировано; изменения кода не требуются.
3. **SKIPPED [3] `tests/test_ENV26.py:371` в сводке (a).** В команде (a) файл `test_ENV26.py` не указан, но
   skip воспроизводится и у кодера, и у тестера на той же команде (headless-браузер); на инварианты VIS-06
   не влияет, итог `134 passed, 7 skipped` совпал с ожиданием.
4. **Тестер усилил тесты** (не ослабление): VIS-18 — сверка 4 счётчиков базы с отчётом и точного набора
   ключей; VIS-51 — изолированный мутант несуществующего локального файла при том же числе `<img>`;
   VIS-53 — явный `allowed_extra_colors == []`. Числа, фикстура, отчёт, реализация, `tests/README.md`,
   `tests/test_ENV01.py` не менялись. `tests/README.md` не правился: описание VIS-06 у кодера сверено с
   командами/фактами и расхождений не имеет.
5. **Имя отчёта тестера: `reports/tester-VIS-06.md` (с дефисом), а не `reports/tester-VIS06.md`.**
   Спека (`reports/{coder,tester,reviewer}-VIS-06.md`), образец VIS-05 (`reports/tester-VIS-05.md`) и
   белый список `tests/test_ENV01.py::ALLOWED_RX` (`^reports/(coder|tester|reviewer)-VIS-06\.md$`) требуют
   дефис. Первый прогон (c) с `reports/tester-VIS06.md` дал ровно один красный —
   `test_ENV01E_diff_within_whitelist`: `файл вне белого списка: reports/tester-VIS06.md`
   (`1 failed, 43 passed, 3 skipped`); файл переименован в разрешённый `reports/tester-VIS-06.md` в рамках
   спекой разрешённых путей, повторный прогон (c) на чистом дереве — `44 passed, 3 skipped in 96.97s`.
   Код тестов при переименовании не менялся.

## Изменения тестера

| Файл | Изменение |
|---|---|
| `tests/test_VIS06.py` | +11 / −2 строки: VIS-18 — `set(base_lesson) == 7 критериев ∪ 4 счётчика` + равенство 4 счётчиков отчёту; VIS-51 — мутант несуществующего локального файла с проверкой «не существует»; VIS-53 — `allowed_extra_colors == []` |
| `reports/tester-VIS-06.md` | этот отчёт |

`tests/README.md` не менялся. Реализация (`figures/**`), манифесты/SVG/PNG, ноутбуки, `design/**`, `env/**`,
`site/**`, ADR, `tests/test_ENV01.py`, `tests/test_VIS01.py`, `tests/test_VIS02b.py`,
`tests/test_VIZ_figures.py`, `tests/viz-figures-config.json`, `tests/fixtures/*`,
`reports/viz-figures.json`, бэклог и `docs/PROGRESS.md` — не правились.

## Итог

**ALL_PASS.** VIS-17, VIS-18, VIS-50, VIS-51, VIS-52, VIS-53, VIS-54 — PASS (fast-тесты, детекторы,
независимый пересчёт, slow-прогон). Попилотная база равна отчёту по 7 критериям и 4 счётчикам; 4 «честных»
чужих цвета задокументированы и не скрыты; превью — 19 пар (18 SVG + 1 PNG), 7211 Б, sha256
`1b0062be…03770c8`, без внешних URL и JS; 24 манифеста свежие (`tool_sha256` = `25a05e1e…1cfa`); границы
диффа `ea5647b..fc4fd1b` ⊆ разрешённых, `TOOL_FILES`/`figures/<slug>/` не тронуты; пересборка отчёта
байт-равна. Провалов нет.
