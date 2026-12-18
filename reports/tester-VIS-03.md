# Тест-отчёт VIS-03

**Задача:** VIS-03 (библиотека архетипов `course_viz` + демо `figures/viz/demo.ipynb`; VIS-8…VIS-11,
VIS-55…VIS-59) · **Спека:** `specs/VIS-03.md` · **Роль:** тестер (`tester-vis03`) ·
**Ветка:** `autonomous-merged` · **HEAD кодера:** `c118ee1` · **База границ:** `9554937` (закрывающий коммит
VIS-06) · **Старт диффа:** `4870fb7` (коммит спеки VIS-03) · **Дата:** 2026-12-18.
**Окружение:** Docker `course-tests:latest` — все pytest-прогоны; нативно `.venv-tests\Scripts\python.exe`
(Python 3.13.3, matplotlib 3.10.9, numpy 2.5.5) — только вспомогательные проверки без pytest (запуск
`figures/viz/build_demo.py`, `design/build_tokens.py --check`, `site/build_site.py`, `import course_viz`,
разбор SVG/ноутбука/манифестов). Ничего не устанавливалось, корпус не перевыгонялся, `--basetemp` не
задавался.

## Сводка

- **Инварианты VIS-8, VIS-9, VIS-10, VIS-11, VIS-55, VIS-56, VIS-57, VIS-58, VIS-59 — все PASS. Итог: ALL_PASS.**
- `tests/test_VIS03.py`: **30 функций-тестов** = **30 тест-кейсов** (без параметризации); в Docker
  **29 passed + 1 skipped** (skip — `docker` CLI внутри образа недоступен: импорт в образе `course-tests`
  проверяется на хосте отдельной командой, см. VIS-8).
- Независимо подтверждено:
  - `figures/viz/`: **16** `demo-*.svg` суммарно **327 640 Б**; чужих цветов **0** (`foreign_colors_in_text == []`
    для всех 16 при `allowed_extra_colors == []`); уникальных hex в 16 файлах **10** — все из `design/tokens.json`
    ∪ ахроматика; `font-family` — только `Inter`; `max font-size × 900 / viewBox_width` = **13,0092…14,333**
    (обе темы одинаково);
  - **8** архетипов → **16** файлов light/dark; D3-размеры по Т.3; геометрия всех 8 пар равна по
    viewBox + нормализованному `d` путей + мультимножеству `<text>`; цвета данных light == dark и ⊆
    `{h0, h1, target}` (хроматическая часть `palette.data`); роли текста различаются (`#262626` vs `#e8eaed`);
  - `course_viz/*.py`: абсолютные корни импортов = `{json, pathlib, re, numpy, matplotlib}` ⊆
    {stdlib, numpy, matplotlib, seaborn}; `scipy`/`statsmodels`/`pandas`/`numpy.random`/подпроцессов нет;
    hex-литералов нет;
  - **24/24** манифеста свежие: `tool_sha256` = `25a05e1ee596…1cfa` = `_env_hashes(занятие)[2]`,
    `notebook_sha256` = sha256 ноутбука; `tool_sha256` и манифесты не менялись относительно `4870fb7`/`fc4fd1b`;
  - 24 занятия/24 ноутбука корпуса/24 манифеста, слагов в `reports/viz-figures.json` — 23 (`l01…l17`,
    `p1…p4`, `p6`, `p7`; `p5` исключён); `figures/viz/` без `manifest.json`, `interact/`, `demo.html`;
  - демо-ноутбук `figures/viz/demo.ipynb` — **377 219 Б**, 20 ячеек (10 code), `execution_count` 1…10,
    `%matplotlib inline`, 8 `image/png` с сигнатурой PNG, stream-выводы соответствуют `print`-кодам;
  - `build_demo.py`: нативно два прогона rc 0, 16/16 хешей неизменны (и совпадают с закоммиченными);
  - границы диффа задачи `4870fb7..c118ee1` — **26** путей, все ⊆ разрешённых; унаследованные
    `9554937..4870fb7` — 4 пути = `INHERITED_PATHS`; закрывающий коммит (первый после `START`, добавивший
    `tests/test_VIS03.py`) — `c118ee1`.
- Тестер усилил **пять** мест в `tests/test_VIS03.py` (+107 / −20 строк, без ослабления инвариантов):
  1. VIS-10: геометрия пары сравнивается по **нормализованному `d` каждого `<path>`** (мультимножество), а не
     только по числу `<path>`; детектор добавляет мутант координаты при том же числе путей; дополнительно
     проверяются тип возврата `Figure` и D3-размер каждого архетипа по Т.3;
  2. VIS-58: правило `vis6_problems` применяется к **обеим темам** (`demo-*-light.svg` и `demo-*-dark.svg`),
     детектор малого кегля — в обеих темах (критерий 6 «обе темы»);
  3. T.4: новый `test_demo_notebook_executed_inline_with_8_png` — ноутбук исполнен, `%matplotlib inline`,
     8 `image/png` (PNG-сигнатура), вызовы 8 архетипов, вне корпуса;
  4. T.2: `stamp_assumption` — мелко, вне данных (`y < 0`), цвет `muted`; `log_axis` — минорные деления
     выключены; роли `text`/`muted` читаемы в тёмной теме;
  5. VIS-55, детектор: изменённый байт **каждого** из 9 `TOOL_FILES` меняет `tool_sha256` (было — только
     `figures/runner.py`).
  Реализация (`course_viz/**`, `figures/**`), ноутбук, `tests/test_ENV01.py`, `tests/README.md`,
  `tests/test_VIS01.py`, `tests/test_VIS02b.py`, `tests/test_VIZ_figures.py`, `tests/test_VIS06.py`,
  `tests/viz-figures-config.json`, `tests/fixtures/*`, `reports/viz-figures.json`, `design/**`, `env/**`,
  `site/**`, ADR, бэклог, `docs/PROGRESS.md` не правились.
- Прогон (a), Docker, дерево кодера: **179 passed, 5 skipped, 27 deselected in 847.13s (0:14:07)**;
  skip — docker-id (3+1) и docker CLI в образе (1).
- Целевой прогон `tests/test_VIS03.py` после правок тестера, Docker: **29 passed, 1 skipped in 35.07s**.
- Нативно: `build_demo.py` rc 0 дважды (`course_viz demo: архетипов 8, SVG 16`), `design/build_tokens.py --check`
  rc 0 (`design/tokens.json: OK`), `site/build_site.py` rc 0 (`env: lessons 24, slides 510`),
  `python -c "import course_viz"` → `import ok 0.1.0`.
- Прогон (b) после коммита тестера на чистом дереве, Docker: **54 passed, 1 skipped in 109.16s (0:01:49)**
  (30 тест-кейсов VIS-03 + 25 ENV-01).
- Утечек `python -m http.server 8010` не обнаружено (процессы на 8765 не трогались).

## По инвариантам

### VIS-8: импорт пакета в host и Docker; корни импортов ⊆ разрешённых
- Тесты (`tests/test_VIS03.py`):
  - `test_inv_vis8_import_in_process_and_docker` (стр. 196–215) — `import course_viz` в процессе pytest
    (API: 8 функций ядра + 8 архетипов, `__version__`), Docker `course-tests:latest` (без docker — skip);
  - `test_inv_vis8_import_roots_within_allowed` (стр. 218–226) — модули ровно `__init__.py`, `_tokens.py`,
    `archetypes.py`, `core.py`; корни импортов каждого ⊆ `ALLOWED_ROOTS`;
  - `test_inv_vis8_detector_foreign_import_caught` (стр. 229–236) — `scipy.stats`, `pandas`, `figures.runner`
    вне разрешённых; `numpy`/`matplotlib`/`json` — норма; относительный `from .core` игнорируется;
  - `import_roots` (стр. 183–193) — AST `Import`/`ImportFrom` уровня 0.
- Статус: **PASS**.
- Код (ключевое, стр. 183–193, 218–226):
  ```python
  def import_roots(source):
      roots = set()
      tree = ast.parse(source)
      for node in ast.walk(tree):
          if isinstance(node, ast.Import):
              for alias in node.names:
                  roots.add(alias.name.split(".")[0])
          elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
              roots.add(node.module.split(".")[0])
      return roots
  ...
  ALLOWED_ROOTS = set(sys.stdlib_module_names) | {"numpy", "matplotlib", "seaborn"}
  ```
- Факты (AST по 4 файлам, независимо):
  - `__init__.py` — только относительные (`.`, `.archetypes`, `.core`); `_tokens.py` — `json`, `pathlib`;
    `archetypes.py` — `numpy`, `matplotlib.colors/lines/patches`, `.core`; `core.py` — `re`, `pathlib`,
    `matplotlib`, `matplotlib.pyplot/colors/text`, `numpy`, `._tokens`;
  - множество абсолютных корней = **`{json, pathlib, re, numpy, matplotlib}`** ⊆ разрешённых; `scipy`,
    `statsmodels`, `pandas`, `subprocess` в пакете не импортируются; `figures.*` не импортируются (корень
    `figures` не входит в `ALLOWED_ROOTS` и был бы красным);
  - `figures/` не пакет (`__init__.py` нет), пакет читает `design/tokens.json` и `figures/fonts/*.ttf`
    только как файлы (`_tokens.py`, `core.py`).
- Docker-проверка на хосте:
  ```
  docker run --rm --network none -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -c "import course_viz; print('VIS8-OK', course_viz.__version__); print(len(course_viz.__all__))"
  VIS8-OK 0.1.0
  19
  ```
  (внутри образа `docker` CLI нет, поэтому собственный подтест в Docker-прогоне — `SKIPPED [1]
  tests/test_VIS03.py:204: docker недоступен: импорт в образе course-tests не проверить`).
  Нативно из корня: `import ok 0.1.0`.
- Детектор: три чужих импорта → `import_roots` вне `ALLOWED_ROOTS`; положительный контроль — `np`/`plt`/`json`.
- Лог: (a) `VIS-8` PASSED (импорт в процессе) + skip Docker-части; (b) — см. «Прогоны».

### VIS-9: цвета 16 демо-SVG — токены ∪ ахроматика; без «сокрытия»
- Тесты (`tests/test_VIS03.py`):
  - `test_inv_vis9_demo_svgs_foreign_colors_empty` (стр. 239–254) — ровно 16 файлов
    `demo-<архетип>-{light,dark}.svg`, `cfg["allowed_extra_colors"] == []`, для каждого
    `foreign_colors_in_text(text, cfg, token_colors()) == []`;
  - `test_inv_vis9_detector_foreign_color_caught` (стр. 257–270) — `#123456` ловится, `#808080` (ахроматика)
    и hex из токенов — нет.
- Статус: **PASS**.
- Канонический детектор **переиспользован**, а не переписан: импорт из `tests/test_VIZ_figures.py`
  (`foreign_colors_in_text`, `load_config`, `token_colors`, через `_svg_colors`/`_achromatic`). `VIS-05`
  `token_colors()` — все hex из `design/tokens.json`; `foreign_colors_in_text` — хроматические и вне
  токенов ∪ `allowed_extra_colors`.
- Факты (независимый проход по 16 SVG):
  - файлов ровно **16** (8 архетипов × light/dark), суммарный вес **327 640 Б**;
  - уникальных hex на все 16 — **10**: `#4c72b0` (h0), `#c44e52` (h1), `#55a868` (target), `#7f7f7f`
    (neutral), `#262626` (figure.light.text), `#5c6470` (themes.light.muted), `#cccccc` (grid/axes-edge),
    `#9aa3af` (themes.dark.muted), `#e8eaed` (themes.dark.text), `#ffffff` (face) — все в `tokens.json`;
    ахроматические `#ffffff`, `#cccccc`, `#262626`, `#7f7f7f` допустимы независимо; остальные — токены;
  - ручная выборка: `demo-aa_barometer-light.svg` — `#4c72b0, #c44e52, #55a868` + тема
    `#262626/#5c6470/#cccccc/#ffffff`; `demo-funnel-dark.svg` — `#4c72b0, #c44e52, #7f7f7f` + тема
    `#9aa3af/#e8eaed`; `demo-design_plane-light.svg` — только зоны `#4c72b0/#55a868` (два цвета
    `ListedColormap([h0, target])`, промежуточных hex нет) + `#7f7f7f`;
  - `foreign_colors_in_text == []` по каждому из 16; `allowed_extra_colors == []` (не «подкрашено»).
- Детектор: синтетический SVG с `fill: #123456` → `["#123456"]`; `#808080` → `[]`; hex токена → `[]`.
- Лог: (a) VIS-9 PASSED; (b) — см. «Прогоны».

### VIS-10: 8 архетипов × save → пара light/dark; геометрия и данные
- Тесты (`tests/test_VIS03.py`):
  - `test_inv_vis10_each_archetype_saves_light_dark_pair` (стр. 332–375) — 8 вызовов `f(..., save=<tmp>/<имя>)`
    → 16 файлов; возвращается `Figure`; D3-размер по Т.3 (wide2/square/single); для каждой пары:
    `_svg_geometry(light) == _svg_geometry(dark)`, цвета данных light == dark и ⊆ хроматической части
    `palette.data`, роль `text` светлой темы есть в light, тёмной — в dark, тёмной нет в light;
  - `test_inv_vis10_detector_geometry_data_and_role_changes_caught` (стр. 378–411) — мутанты: подмена текста,
    удаление `<path>`, сдвиг координаты в `d` (число путей то же), подмена цвета данных (dark `h0` →
    `#123456`), подмена роли `text` dark на light;
  - помощники: `_norm_path_d` (стр. 150–162), `_svg_geometry` (стр. 164–180), `_data_colors` (стр. 311–328),
    `_sample_kwargs` (стр. 273–308), `ARCHETYPE_KINDS`/`KIND_SIZES` (стр. 324–329).
- Статус: **PASS**.
- Код (ключевое, стр. 150–180):
  ```python
  def _norm_path_d(d):
      s = re.sub(r"\s+", " ", d).strip()
      m = re.match(r"^M ([-0-9.eE]+) ([-0-9.eE]+) L (.*) L ([-0-9.eE]+) ([-0-9.eE]+) z$", s)
      if m and m.group(4) == m.group(1) and m.group(5) == m.group(2):
          s = f"M {m.group(1)} {m.group(2)} L {m.group(3)} z"
      return s

  def _svg_geometry(text):
      match = VIEWBOX_RX.search(text)
      viewbox = match.group(1) if match else None
      paths = []
      for tag in PATH_TAG_RX.findall(text):
          d = PATH_D_RX.search(tag)
          paths.append(_norm_path_d(d.group(1)) if d else "")
      texts = sorted(re.sub(r"<[^>]+>", "", body).strip() for body in TEXT_BODY_RX.findall(text))
      return viewbox, sorted(paths), texts
  ```
- Факты:
  - 8 архетипов, 16 файлов; все 8 — `isinstance(figure, Figure)`; размеры:
    `two_bells/power_curve/aa_barometer/trajectory_boundary` — `wide2` (9×4,5), `design_plane` — `square`
    (5×5), `forest/effect_ci/funnel` — `single` (9×5) — совпали с Т.3;
  - геометрия: у каждой из 8 пар `viewBox` одинаков, мультимножество нормализованных `d` путей одинаково,
    мультимножество текстов `<text>` одинаково;
  - данные (хроматические цвета вне ролей темы): совпадают light == dark и лежат в `{#4c72b0, #c44e52,
    #55a868}`: `two_bells` {h0,h1}, `power_curve` {h0,target}, `design_plane` {h0,h1,target},
    `aa_barometer` {h0,h1,target}, `trajectory_boundary` {h0,h1}, `forest` {h0,h1}, `effect_ci`
    {h0,target}, `funnel` {h0,h1}; `neutral` (#7f7f7f) ахроматичен и в сравнение данных не входит;
  - роли темы: в light есть `#262626` (`figure.light.text`), в dark есть `#e8eaed` (`themes.dark.text`) и
    в light его нет — роли перекрашены.
- Оценка «геометрия та же»: исходная проверка кодера сравнивала только **число** `<path>` (и тексты/viewBox),
  т.е. сдвиг координаты при том же числе путей прошёл бы — это было ослабление относительно формулировки
  «path d» и Т.5. Фактическое отличие пар light/dark: при прозрачном фоне тёмной пары matplotlib перед `z`
  дописывает явную линию возврата в начальную точку (`L <старт> z`); побайтно `d` поэтому не совпадает
  (у кодера: «4 пути из 115 различаются» на `figures/l06/b11-weekly-{light,dark}.svg` — подтверждено).
  После нормализации этого единственного дублирующего сегмента: **8/8** демо-пар и **207/208** пар корпуса
  (`figures/*/*-{light,dark}.svg`) совпадают по `d` полностью; единственное расхождение корпуса —
  `figures/l06/Gc_niXtqCy2M-{light,dark}.svg`, 2 пути со сдвигом по y (реальное отличие пары, не артефакт
  закрытия). Значит, нормализация не «ослабляет до зелёного»: любые иные изменения `d` ловятся. Тестер
  заменил счёт путей на сравнение нормализованных `d` и добавил мутант координаты.
- Детектор: текст/удалённый путь/сдвиг координаты → `_svg_geometry` различается; подмена `h0` в dark →
  `_data_colors` различается; подмена роли `text` → набор цветов меняется. Все мутанты проверены.
- Лог: (a) VIS-10 PASSED; (b) — см. «Прогоны».

### VIS-11: пакет не считает статистику (AST) + детекторы
- Тесты (`tests/test_VIS03.py`):
  - `test_inv_vis11_package_ast_does_not_compute` (стр. 477–485) — `ast_problems` по всем `course_viz/*.py`
    пуст; разрешённый сниппет с `np.mean`/`np.asarray` — пуст;
  - `test_inv_vis11_detector_scipy_and_numpy_random_caught` (стр. 488–506) — мутанты `scipy.stats`,
    `stats.ttest_ind`, `np.random.normal`, `np.random.default_rng`, `from numpy import random`,
    `import numpy.random as rnd`, `import numpy as rnd; rnd.random.normal`, `pandas`, `statsmodels` —
    красные; `np.linspace/np.exp/np.mean` — зелёные;
  - `ast_problems` (стр. 417–474): (а) все `Import`/`ImportFrom` уровня 0 — корень из
    {stdlib, numpy, matplotlib, seaborn}; (б) нет `scipy`/`statsmodels`/`pandas`; (в) `numpy.random`/
    `np.random.*` (в т.ч. через алиас numpy) и Name-алиас `random` на numpy — запрещены.
- Статус: **PASS**.
- Факты (AST + чтение кода):
  - `core.py`: `np.asarray`, `np.allclose` — только рекраска RGB; статистики нет; модуль — стиль, размеры,
    подписи, легенда, сохранение;
  - `archetypes.py`: `np.asarray`, `np.arange`, `np.linspace`, `np.interp`, `np.argmin`, `np.abs`, `np.where`,
    `np.any`, `np.vstack`, `np.histogram`, `np.mean` — рисование/геометрия: плотность выборки в `two_bells`
    — детерминированная `np.histogram(density=True)` (numpy-арифметика, без случайности); `threshold=None` —
    точка пересечения переданных кривых; `funnel` при `contour.center is None` — `np.mean(effect)` как
    центр вертикали; порог/границы/интервалы/мощности/FPR приходят готовыми;
  - расчётов статистики (тестов, p-value, β, MDE, DE, τ², генерации выборок) в пакете нет; генерация
    демо-данных — вне пакета (`figures/viz/build_demo.py`: `statistics.NormalDist`, `np.random.default_rng`);
  - в `course_viz/*.py` нет импортов `scipy`/`statsmodels`/`pandas`/`numpy.random`.
- Детектор: все перечисленные мутанты дают непустой `ast_problems`; разрешённая numpy-арифметика — `[]`.
- Лог: (a) VIS-11 PASSED; (b) — см. «Прогоны».

### VIS-55: TOOL_FILES / `figures/<slug>/` не тронуты; 24 манифеста свежие
- Тесты (`tests/test_VIS03.py`):
  - `test_inv_vis55_tool_files_and_figures_untouched` (стр. 683–707) — `build.TOOL_FILES ==` списку из 9
    путей; дифф задачи не трогает `TOOL_FILES` и `figures/(l\d\d|p\d)/`; 24 манифеста:
    `tool_sha256 == _env_hashes(занятие)[2]`, `notebook_sha256 == _env_hashes(занятие)[0] ==
    sha256(_nb_path(занятие))`;
  - `test_inv_vis55_detector_tool_byte_change_changes_hash` (стр. 710–734) — копия `TOOL_FILES` +
    `requirements-tests.txt` + синтетический ноутбук, `monkeypatch ROOT`; хеш до правки = боевому; изменённый
    байт **каждого** из 9 `TOOL_FILES` меняет `_env_hashes(...)[2]` (тестер расширил с одного `runner.py` до
    всех 9);
  - `test_inv_vis55_detector_tool_and_figure_paths_are_forbidden` (стр. 737–746) — `tool_hits` и
    `in_forbidden`/`outside_allowed` для 9 `TOOL_FILES` и `figures/l06/manifest.json`, `figures/p5/x-light.svg`;
  - `TOOL_FILES` (стр. 67–77), `tool_hits` (стр. 679–681).
- Статус: **PASS**.
- Факты (git и хеши, независимо):
  - `git diff --name-only 4870fb7 c118ee1` — **26** путей, среди них нет `TOOL_FILES`, нет
    `figures/(l\d\d|p\d)/`, нет ноутбуков корпуса и манифестов;
  - `build.TOOL_FILES` = 9 путей: `figures/runner.py`, `restyle.py`, `palette.py`, `rc/matplotlibrc`,
    `style/dark.mplstyle`, `heavy.json`, `interact.json`, `timeouts.json`, `tests/exec_helpers.py` — совпадает
    со списком теста;
  - `tool_sha256` **всех 24** манифестов = `25a05e1ee5961279a49880c1b3e598978f7e0bab10c3c70657375ed8de571cfa`
    = `_env_hashes(l06)[2]` (независимо проверено циклом по 24 манифестам);
  - манифесты и `TOOL_FILES` не менялись между `fc4fd1b`, `4870fb7` и `c118ee1`: `git diff` по ним пуст;
    выборочно l01/l06/l12/p5 — `tool_sha256` одинаков в `4870fb7`, `fc4fd1b`, `c118ee1`;
  - `notebook_sha256` 24 манифестов = sha256 соответствующих ноутбуков (тест сверяет и `_env_hashes`, и
    прямой `_sha256(_nb_path(lesson))`).
- Детектор: изменённый байт каждого TOOL_FILES меняет хеш; пути TOOL_FILES и фигур — в `in_forbidden` и
  `outside_allowed`.
- Лог: (a) VIS-55 PASSED; (b) — см. «Прогоны».

### VIS-56: демо вне корпуса; счётчики 24/24/23 не сломаны
- Тесты (`tests/test_VIS03.py`):
  - `test_inv_vis56_demo_outside_corpus_counters_unchanged` (стр. 749–765) — `test_VIS01.MANIFESTS == 24`;
    `COURSE.glob("*/*.ipynb") == 24` (ноутбуки считаются только в `1. Дизайн и анализ экспериментов/`); в
    `reports/viz-figures.json` 23 слага (`p5` и `viz` отсутствуют); `figures/viz/demo.ipynb` есть; 16 демо-SVG;
    среди `MANIFESTS` и глоба манифестов нет `viz`;
  - `test_inv_vis56_detector_extra_manifest_or_notebook_caught` (стр. 767–780) — лишний
    `figures/viz/manifest.json` виден глобу; лишний ноутбук корпуса ломает счётчик 24.
- Статус: **PASS**.
- Факты:
  - `tests/test_VIS01.py::MANIFESTS` — 24; `COURSE.glob('*/*.ipynb')` — 24; `figures/*/manifest.json` — 24;
  - `reports/viz-figures.json`: `lessons` — 23 слага: `l01…l17`, `p1, p2, p3, p4, p6, p7` (нет `p5` —
    исключён, 0 графических ячеек; нет `viz`);
  - `figures/viz/demo.ipynb` — вне корпуса (`figures/viz/`), 16 `demo-*.svg`; слага `viz` нет ни в
    манифестах, ни в отчёте.
- Детектор: синтетический `figures/viz/manifest.json` → glob видит `viz`; второй ноутбук в синтетическом
  курсе → счётчик 2 ≠ 24.
- Лог: (a) VIS-56 PASSED; (b) — см. «Прогоны».

### VIS-57: `figures/viz/` без `manifest.json`/`interact/`; глоб манифестов = 24
- Тесты (`tests/test_VIS03.py`):
  - `test_inv_vis57_viz_dir_does_not_break_manifest_glob` (стр. 783–793) — `test_VIS06.viz_dir_problems(VIZ)
    == []`, нет `manifest.json`, `interact/`, `demo.html`; `ROOT.glob("figures/*/manifest.json")` — 24, без `viz`;
  - `test_inv_vis57_detector_viz_manifest_or_interact_caught` (стр. 795–807) — детектор VIS-06 на tmp:
    manifest/interact — нарушение.
- Статус: **PASS**.
- Факты:
  - содержимое `figures/viz/` (без игнорируемого `__pycache__`): `build_demo.py`, `build_preview.py`,
    `demo.ipynb`, 16 `demo-*-{light,dark}.svg`, `preview.html`; `manifest.json`/`interact/`/`demo.html` нет;
  - `sorted(ROOT.glob('figures/*/manifest.json'))` = 24 (`l01…l17`, `p1…p7`), `viz` отсутствует;
  - `test_VIS06.py` (VIS-52) в прогоне (a) зелёный.
- Детектор: `figures/viz/manifest.json` и `figures/viz/interact/` ловятся `viz_dir_problems`.
- Лог: (a) VIS-57 PASSED; (b) — см. «Прогоны».

### VIS-58: шрифт Inter и кегль ≥ 13 px у демо-фигур (обе темы)
- Тесты (`tests/test_VIS03.py`):
  - `test_inv_vis58_demo_svgs_inter_and_min_font_size` (стр. 821–834) — `vis6_problems` (правило VIS-6,
    `tests/test_VIS02b.py`) для 8 light **и** 8 dark; для dark дополнительно `dark_font_problems`
    (`font-family` содержит Inter); ровно 8+8 файлов;
  - `test_inv_vis58_detector_small_font_and_foreign_family_caught` (стр. 836–852) — малый кегль ловится в
    обеих темах; чужое семейство ловится `vis6_problems` и `dark_font_problems`; корректный SVG — `[]`.
- Статус: **PASS**.
- Факты (независимый расчёт по 16 SVG):
  - `font-family` во всех 16 = `'Inter'` (одно семейство, маттекст-второго нет);
  - `max font-size × 900 / viewBox_width`: минимум **13,0092** (`demo-aa_barometer-{light,dark}.svg`,
    viewBox width 682.854013), максимум **14,333** (`demo-design_plane-{light,dark}.svg`, viewBox width
    326.519687) — все ≥ 13; у light и dark отношения совпадают, отсортированный ряд:
    `13.0092, 13.0103, 13.0116, 13.0156, 13.0157, 13.0159, 13.0185, 14.333`;
  - `vis6_problems` = `[]` для каждого из 16 файлов.
- Тестер применил правило VIS-6 к обеим темам (критерий 6 «каждая демо-фигура (обе темы) — Inter и кегль
  ≥ 13 px»); инвариант VIS-58 в §Инварианты называл для dark только `font-family` — это усиление до
  критерия 6, не ослабление; фактические значения dark те же, что light.
- Детектор: `font-size: 12px` при viewBox 900 → нарушение в light и dark; `DejaVu Sans` → нарушение в light и
  dark; `Inter` + 13,5 px при 900 → `[]`.
- Лог: (a) VIS-58 PASSED; (b) — см. «Прогоны».

### VIS-59: границы диффа `START..<закрывающий>` ⊆ разрешённых; «Не входит» нет
- Тесты (`tests/test_VIS03.py`):
  - `test_inv_vis59_boundary_task_diff_within_allowed_and_no_forbidden` (стр. 913–932);
  - `test_inv_vis59_boundary_detectors_lists` (стр. 934–988);
  - `test_inv_vis59_boundary_detector_synthetic_history` (стр. 991–1009);
  - `test_inv_vis59_boundary_closing_commit_freezes_end` (стр. 1012–1028);
  - `test_inv_vis59_boundary_inherited_spec_commit_accounted` (стр. 1031–1050);
  - константы/функции: `BASE = "9554937"`, `START = "4870fb7"`, `INHERITED_PATHS` (4 пути), `ALLOWED_RX`,
    `FORBIDDEN_RX` (стр. 857–888), `_closing_commit`/`_task_paths` (стр. 891–903),
    `outside_allowed`/`in_forbidden` (стр. 905–911).
- Статус: **PASS**.
- Факты (git):
  - `git diff --name-only 9554937 4870fb7` — ровно 4 пути = `INHERITED_PATHS`: `IMPROVEMENT-BACKLOG.md`,
    `docs/PROGRESS.md`, `specs/VIS-03.md`, `tests/test_ENV01.py`;
  - дифф задачи `4870fb7..c118ee1` — 26 путей: 4 `course_viz/*.py`, `figures/viz/build_demo.py`,
    `figures/viz/demo.ipynb`, 16 `figures/viz/demo-*-{light,dark}.svg`, `reports/coder-VIS-03.md`,
    `tests/README.md`, `tests/test_ENV01.py`, `tests/test_VIS03.py`; `outside_allowed` = `[]`,
    `in_forbidden` = `[]`;
  - полный дифф `9554937..c118ee1` = `INHERITED_PATHS ∪ task`; унаследованное (бэклог/PROGRESS/spec) в дифф
    задачи не входит;
  - закрывающий коммит — первый после `START`, добавивший `tests/test_VIS03.py`: **`c118ee1`**; правки
    тестера после него (этот отчёт и правки `tests/test_VIS03.py`) в замороженный дифф не входят;
  - «Не входит» не тронуто: ноутбуков корпуса — 0, `figures/<slug>/` — 0, `TOOL_FILES` — 0, `figures/*.py`
    инструмента — 0, `env/**` — 0, `design/**` — 0, `site/**` — 0, `docs/decisions/**` — 0,
    `tests/test_VIS01.py`/`test_VIS02b.py`/`test_VIZ_figures.py`/`test_VIS06.py` — 0, `reports/viz-figures.json`
    — 0; `IMPROVEMENT-BACKLOG.md`/`docs/PROGRESS.md` — только унаследованные.
- Код (ключевое, стр. 923–931):
  ```python
  assert set(inherited) == set(INHERITED_PATHS), sorted(set(inherited) ^ set(INHERITED_PATHS))
  assert set(full) == set(inherited) | set(task), sorted(set(full) ^ (set(inherited) | set(task)))
  beyond = [p for p in full if p not in set(inherited)]
  assert outside_allowed(beyond) == [], f"вне разрешённых путей: {outside_allowed(beyond)}"
  assert in_forbidden(beyond) == [], f"пути из «Не входит»: {in_forbidden(beyond)}"
  ```
- Детекторы: разрешённые пути (включая `reports/tester-VIS-03.md`, `reports/reviewer-VIS-03.md`,
  `reports/cycles/VIS-03-*.json`) проходят; 40 запрещённых путей (корпус, TOOL_FILES, фигуры, `figures/viz`
  сверх демо, `env/design/site`, `docs/decisions`, `test_VIS*`, config/fixtures, `reports/viz-figures.json`,
  README/бэклог/PROGRESS) → `in_forbidden` и `outside_allowed`; синтетическая история: правка после
  закрывающего коммита не входит в дифф, мутант внутри диапазона ловится; заморозка конца: правка
  `figures/palette.py` после `task` не входит; унаследованный коммит спеки не входит в дифф задачи, полный
  дифф = inherited ∪ task.
- Лог: (a) VIS-59 PASSED; (b) — см. «Прогоны».

### `tests/test_ENV01.py` — `ALLOWED_RX` и `nb_allowed`
- Дифф кодера (`git show c118ee1 -- tests/test_ENV01.py`): в `ALLOWED_RX` добавлены 3 строки
  (`^tests/test_VIS03\.py$`, `^reports/(coder|tester|reviewer)-VIS-03\.md$`,
  `^reports/cycles/VIS-03-.*\.json$`); строки `^specs/VIS-03\.md$` и `^course_viz/` унаследованы из коммита
  спеки `4870fb7`; `nb_allowed` расширен ровно на литерал `figures/viz/demo`:
  ```python
  nb_allowed = re.compile(
      r"^(?:1\. Дизайн и анализ экспериментов/"
      r"(?:0[1-9][^/]*/lecture|1[0-7][^/]*/lecture|П[1-7][^/]*/practice)|figures/viz/demo)\.ipynb$")
  ```
- Проверка регулярки (независимо): `figures/viz/demo.ipynb` — True; `figures/viz/other.ipynb`,
  `figures/viz/lecture.ipynb`, `figures/viz/demo.ipynb2` — False; корпусные
  `1. Дизайн и анализ экспериментов/06. …/lecture.ipynb` и `…/П3. …/practice.ipynb` — True;
  `…/18. …/lecture.ipynb`, `…/06. …/practice.ipynb`, `figures/l06/lecture.ipynb`,
  `other/figures/viz/demo.ipynb` — False. Регулярка для корпуса не ослаблена: `figures/viz/demo.ipynb` не
  открывает «любой `.ipynb` в `figures/viz/`».
- `test_ENV01E_diff_within_whitelist` в прогоне (a) и (b) зелёный (см. «Прогоны»); отдельного детектора не
  добавлялось (в спеке не требуется).

### Прочее: T.1–T.4 и контракты ядра
- `course_viz` не импортирует `figures/runner.py`, `restyle.py`, `palette.py`, `build.py` — следует из
  VIS-8 AST (корень `figures` вне `ALLOWED_ROOTS`); в `course_viz/*.py` нет hex-литералов
  (`test_core_no_hex_literals_and_reads_tokens`, стр. 510–531), значения читаются из `design/tokens.json`.
- Контракты ядра (`tests/test_VIS03.py`):
  - `test_core_no_hex_literals_and_reads_tokens` — роли `h0/h1/target/neutral` = `palette.data`; `text/muted/
    border/bg/plate` в light и dark = точным путям токенов; неизвестная роль → `KeyError`; `setup` идемпотентна;
  - `test_core_fig_sizes_and_font_rule` — `fig(kind)`: 9×3, 9×4.5, 9×5, 5×5; `font.size = 13 × width_pt / 900`;
    чужой kind → `KeyError`;
  - `test_core_labels_log_axis_and_legend_outside` — `title_takeaway` в `ax.title` (loc=left, цвет `text`);
    `stamp_assumption` — `fontsize < font.size`, `y = -0.18` (< 0), цвет `muted`; `log_axis` — log-шкала и
    «(лог. шкала)» в подписи, минорные деления выключены; `legend_outside` — `bbox` легенды правее осей;
    в тёмной теме `text`/`muted` = `themes.dark.*` (роли читаемы);
  - `test_core_save_pair_from_one_figure` — `save_pair` из одной фигуры: `pair-light.svg` + `pair-dark.svg`,
    геометрия равна, фон light = `figure.light.face`, в dark нет `fill` этим цветом, данные `h0` в обеих,
    роли `text` разные;
  - `test_archetype_two_bells_accepts_samples` — `two_bells` принимает готовые выборки и рисует.
- Демо-ноутбук `figures/viz/demo.ipynb` (T.4):
  - **377 219 Б**, sha256 `af107f21206f73b1ca8d6496976e80c983d53c5ecd279503481585d00532a210`;
  - 20 ячеек, 10 code-ячеек с `execution_count` 1…10; первая code-ячейка содержит `%matplotlib inline`
    (без него ядро берёт Agg и `plt.show()` не даёт outputs; ячейки с `plt.show()` тогда без `image/png`);
  - 8 `image/png` (ячейки 3,5,7,9,11,13,15,17), все декодируются с сигнатурой `\x89PNG\r\n\x1a\n`
    (размеры 54 068 / 24 230 / 19 253 / 32 660 / 44 318 / 31 202 / 23 302 / 43 505 Б); stream-выводы:
    `course_viz 0.1.0: архетипов 8` и `SVG демо: 16 (светлых 8, тёмных 8)`; ошибок в outputs нет;
  - вызовы всех 8 архетипов: `build_demo.render("<имя>", build_demo.data_<имя>)`;
  - файл вне корпуса (`figures/viz/`, не в `1. Дизайн…/`); outputs получены исполнением (`execution_count`
    1…10, валидные PNG, stream-тексты соответствуют `print`-кодам) — вручную не набирались;
  - новый тест `test_demo_notebook_executed_inline_with_8_png` (стр. 646–672) закрепляет это.
- `build_demo.py` (T.4): нативно два прогона rc 0, `course_viz demo: архетипов 8, SVG 16`; хеши всех 16 SVG
  до/после/после второго прогона совпадают (diffs 0), `git status` по `figures/viz/` чист — закоммиченные
  SVG байт-равны нативному прогону (Windows CRLF). `test_build_demo_is_deterministic` (стр. 622–643) —
  два прогона в tmp байт-равны, набор имён = 16 закоммиченных.
  - Наблюдение: в образе `course-tests` (Python 3.12) свежий рендер отличается от закоммиченного (native
    Python 3.13) переводами строк (LF vs CRLF) и в `demo-forest-*.svg` форматом `-0`/`0` в `id`/`d` маркера
    `D` (2 байта); поэтому побайтовая сверка с коммитом в Docker не добавлялась (падала бы на среде, а не на
    коде); детерминизм по T.4 проверен внутри одной среды, а совпадение с коммитом — нативно (16/16).
- `figures/viz/preview.html` и `build_preview.py` (VIS-06) не тронуты: `git diff --name-only 4870fb7 c118ee1`
  и `fc4fd1b c118ee1` по ним пуст; `tests/test_VIS06.py` в прогоне (a) зелёный (19 passed, 3 skipped).
- `figures/viz/` не ломает VIS-52/57: VIS-52 (`test_VIS06.py`) и VIS-57 зелёные; глоб манифестов 24.

## Независимый пересчёт (нативно, без импорта теста)

- **SVG (VIS-9/58):** 16 файлов, 327 640 Б; 10 уникальных hex — все из `design/tokens.json`; чужих цветов 0;
  `foreign_colors_in_text` на 16 файлах = `[]`; `font-family` = `'Inter'`; отношения кегля — см. VIS-58.
- **Ноутбук (T.4):** 377 219 Б; 20 ячеек (10 code), `execution_count` 1…10, `%matplotlib inline`, 8 PNG
  (сигнатуры валидны), stream-выводы; вне корпуса.
- **Манифесты (VIS-55/56):** 24/24; `tool_sha256` = `25a05e1e…1cfa`; `notebook_sha256` = sha256 ноутбуков;
  `git diff` по TOOL_FILES/манифестам/ноутбукам относительно `4870fb7`/`fc4fd1b` пуст.
- **Отчёт VIS-05/слаги (VIS-56):** 23 слага; `p5` и `viz` отсутствуют; totals 206/200/6/33/396/24/1240/23.
- **Границы (VIS-59):** `9554937..4870fb7` = 4 унаследованных; `4870fb7..c118ee1` = 26 путей задачи; полный
  дифф = объединение; закрывающий коммит `c118ee1`; `figures/viz/` — 21 запись (без `__pycache__`), без
  manifest/interact/demo.html.
- **Регулярка `nb_allowed`:** см. раздел `tests/test_ENV01.py` — корпус не ослаблен.

## Прогоны

Утечки `python -m http.server 8010` перед прогонами проверены (`Get-CimInstance Win32_Process`, фильтр по
CommandLine, исключая свой PID и оболочки): не обнаружено; процессы на 8765 не трогались.

### (a) Целевой быстрый набор, Docker, дерево кодера
Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS03.py tests/test_ENV01.py tests/test_VIS06.py tests/test_VIZ_figures.py tests/test_VIS02b.py tests/test_VIS01.py tests/test_Q05.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis03-a.log`; дословные последние строки:
```
SKIPPED [1] tests/test_VIS03.py:183: docker недоступен: импорт в образе course-tests не проверить
SKIPPED [3] tests/test_VIS06.py:181: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [1] tests/test_VIS02b.py:657: build.py --verify сверяет id docker-образа (нужен docker)
179 passed, 5 skipped, 27 deselected in 847.13s (0:14:07)
```
(27 deselected — slow-тесты VIS-05 и медленные блоки; прогон выполнен на дереве кодера до правок тестера,
поэтому строка skip VIS-8 указывает исходную строку 183. `rc=0`.)

### Целевой `test_VIS03.py` после правок тестера, Docker
Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS03.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis03-test2.log`; дословные последние строки:
```
SKIPPED [1] tests/test_VIS03.py:204: docker недоступен: импорт в образе course-tests не проверить
29 passed, 1 skipped in 35.07s
```
(`rc=0`; 30 функций-тестов = 29 passed + 1 skip Docker-части VIS-8. До правок тестера тот же файл давал
`28 passed, 1 skipped` — ожидаемо, добавлен `test_demo_notebook_executed_inline_with_8_png`.)

### Нативные проверки (после Docker)
Команды (cwd = корень репозитория, `$env:PYTHONUTF8='1'`):
```
.venv-tests\Scripts\python.exe figures\viz\build_demo.py   (дважды)
.venv-tests\Scripts\python.exe design\build_tokens.py --check
.venv-tests\Scripts\python.exe site\build_site.py
.venv-tests\Scripts\python.exe -c "import course_viz; print('import ok', course_viz.__version__)"
```
Дословные последние строки:
```
course_viz demo: архетипов 8, SVG 16
rc1=0
course_viz demo: архетипов 8, SVG 16
rc2=0
files=16 diffs=0

design/tokens.json: OK
tokens_rc=0
...
env: lessons 24, slides 510
site_rc=0
import ok 0.1.0
import_rc=0
```
(16/16 хешей SVG до/после/после второго прогона совпали; `git status` — только `M tests/test_VIS03.py`;
`site/build_site.py` rc 0, 24 занятия/510 слайдов.)

### (b) После коммита тестера, чистое дерево
Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS03.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis03-b.log`; дословные последние строки:
```
SKIPPED [1] tests/test_VIS03.py:204: docker недоступен: импорт в образе course-tests не проверить
54 passed, 1 skipped in 109.16s (0:01:49)
```
(`rc=0`; 30 тест-кейсов VIS-03 + 25 ENV-01 = 55; дерево чистое, один коммит тестера;
закрывающий коммит задачи остаётся `c118ee1`.)

## Расхождения с кодером / спекой

1. **VIS-10 «геометрия равна»: проверка кодера была слабее заявленной.** Докстринг теста и Т.5 говорят
   «`path d`», но `_svg_geometry` сравнивал только **число** `<path>` — сдвиг координаты при том же числе
   путей проходил. Тестер заменил на сравнение мультимножества `d` с нормализацией единственного
   дублирующего закрывающего `L` (тёмная пара), добавил мутант координаты и проверку D3-размеров. Это не
   ослабление: нормализация проверена на 208 парах корпуса (207 равны, 1 реальное отличие l06).
2. **Формулировка кодера о закрытии пути (уточнение, не нарушение).** В расхождении 1 отчёта кодера:
   «matplotlib для тёмной фигуры с `facecolor=none` дописывает явную закрывающую `L`-линию вместо `z`».
   Фактически она дописывается **перед** `z` (в `d` тёмной пары есть и `L <старт>`, и `z`); побайтно `d`
   поэтому и не совпадает. Нормализация это учитывает; инвариант не нарушен.
3. **VIS-58: спека сама расходится между §Инварианты и критерием 6.** В §Инварианты для `demo-*-dark.svg`
   назван только `font-family` Inter, в критерии 6 и в задаче — «обе темы: Inter и кегль ≥ 13 px». Тестер
   применил `vis6_problems` к обеим темам; тёмные SVG проходят (отношения те же, что у light: 13,0092…14,333).
   Это усиление до критерия 6, не ослабление.
4. **Побайтовая воспроизводимость демо-SVG в Docker vs host.** Нативно `build_demo.py` воспроизводит
   закоммиченные 16 SVG байт-в-байт (Windows CRLF, включая `forest`), но в образе (Python 3.12) рендер
   отличается переводами строк LF и в `demo-forest-{light,dark}.svg` форматом `-0`/`0` в маркере (`D`, 2
   байта). Поэтому тест не сравнивает закоммиченные SVG с рендером в Docker (это проверка среды, а не кода);
   T.4 «байт-равен повторному» проверяется внутри среды, а совпадение с коммитом подтверждено нативно.
   На инварианты VIS-9/10/58 это не влияет (цвета/геометрия/шрифт — по свойствам, не по байтам).
5. **`VIS-8` Docker-часть в Docker-прогоне — skip.** Внутри образа `course-tests` нет `docker` CLI, поэтому
   `test_inv_vis8_import_in_process_and_docker` даёт `SKIPPED [1] tests/test_VIS03.py:204`; импорт в образе
   проверен на хосте отдельной командой (`VIS8-OK 0.1.0`, `19` имён API). Это предусмотрено спекой («без
   docker — skip»).
6. **Счётчик тестов.** У кодера было 29 функций; тестер добавил 1 (`test_demo_notebook_executed_inline_with_8_png`)
   → 30 функций/30 кейсов (29 passed + 1 skipped в Docker). Остальные правки — усиление существующих проверок.
7. **`figures/viz/__pycache__`** появляется после импортов, но игнорируется git и не входит ни в один
   манифест/список; VIS-57 проверяет только `manifest.json`/`interact/`/`demo.html`.

## Изменения тестера

| Файл | Изменение |
|---|---|
| `tests/test_VIS03.py` | +107 / −20 строк: VIS-10 — нормализованные `d` путей в `_svg_geometry` + мутант координаты + `isinstance(Figure)` + D3-размеры по Т.3; VIS-58 — `vis6_problems` для light и dark + детектор малого кегля в dark; VIS-55 — детектор изменённого байта по всем 9 `TOOL_FILES`; T.4 — новый тест исполненного демо-ноутбука (`%matplotlib inline`, execution_count, 8 PNG, render-вызовы); T.2 — stamp (мелко/вне данных/`muted`), log_axis (минорные деления off), тёмные роли `text`/`muted`; determinism — набор имён = 16 закоммиченных |
| `reports/tester-VIS-03.md` | этот отчёт |

`tests/README.md` не менялся: строка про `tests/test_VIS03.py` уже добавлена кодером и сверена с фактическими
тестами/инвариантами. Реализация (`course_viz/**`), `figures/**` (включая демо-SVG/ноутбук/`preview.html`/
`build_preview.py`), `design/**`, `env/**`, `site/**`, ADR, `tests/test_ENV01.py`, `tests/test_VIS01.py`,
`tests/test_VIS02b.py`, `tests/test_VIZ_figures.py`, `tests/test_VIS06.py`, `tests/viz-figures-config.json`,
`tests/fixtures/*`, `reports/viz-figures.json`, бэклог и `docs/PROGRESS.md` — не правились.

## Итог

**ALL_PASS.** VIS-8, VIS-9, VIS-10, VIS-11, VIS-55, VIS-56, VIS-57, VIS-58, VIS-59 — PASS (быстрый Docker-набор
179 passed / 5 skipped, целевой `test_VIS03.py` 29 passed / 1 skipped после правок, детекторы, независимый
пересчёт, нативные проверки). Демо: 8 архетипов, 16 SVG (327 640 Б), демо-ноутбук 377 219 Б исполнен с 8 PNG;
цвета — без чужих (`allowed_extra_colors == []`); 24 манифеста свежие (`tool_sha256` = `25a05e1e…1cfa`);
границы `4870fb7..c118ee1` ⊆ разрешённых, закрывающий коммит `c118ee1`; `nb_allowed` не ослаблен; сборка
сайта rc 0 (24 занятия, 510 слайдов), токены rc 0. Провалов нет.
