# Тест-отчёт VIS-02b

**Задача:** VIS-02b (шрифт A в фигурах, типоразмеры D3, `restyle*` на `palette.py`, перевыгонка 24 занятий) ·
**Спека:** `specs/VIS-02b.md` · **Роль:** тестер (`tester-vis02b`) · **Ветка:** `autonomous-merged` ·
**HEAD кодера:** `67da2a9` · **База границ:** `fcf9046` (закрывающий коммит VIS-02) ·
**Коммит спеки / старт диффа VIS-02b:** `d8f829e` · **Дата:** 2026-12-18.
**Окружение:** Docker `course-tests:latest` (Python 3.12, pytest 9.2.0) — все pytest-прогоны; нативно
`.venv-tests\Scripts\python.exe` — только вспомогательные проверки без pytest (статистика корпуса, `build.py
--verify` с системным `python`, sanity-вызовы функций теста). Ничего не устанавливалось, фигуры не перевыгонялись.

## Сводка

- Инварианты VIS-02b **VIS-6, VIS-38…VIS-44 — все PASS**; границы VIS-44 — PASS; ре-бейзлайн VIS-2/VIS-23а/б
  в `tests/test_VIS01.py` — PASS (не ослаблен), VIS-23в/г/д и VIS-24 не менялись.
- `tests/test_VIS02b.py`: **19 тестов** (17 у кодера + 2 добавлено тестером: детектор подмены манифеста VIS-41,
  детектор учёта унаследованных путей VIS-44; ряд проверок усилен без подгонки под зелёный).
- **Но итог тестера — не ALL_PASS:** перевыгонка сломала два существующих теста вне разрешённых путей VIS-02b
  (быстрый набор красный, критерий 8 спеки):
  1. `tests/test_ENV58.py::test_inv_58_2_manifest_matches_notebook_and_files` — устаревший эталон байтов
     `C101_SHA256` для `figures/l02/c101-light.svg` (эталон = байты базы `fcf9046`, после перевыгонки шрифт
     A изменил SVG);
  2. `tests/test_ENV45.py::test_env45_js_classifies_by_one_threshold_and_the_customer_example_is_tall` — пример
     заказчика `figures/l01/Gf7CoFW24qyR-1-light.png` перестал быть «квадратным»: aspect 2577/1577 = 1,6341
     ≥ `TALL_ASPECT` 1,6 (на базе 2710/1709 = 1,5857 < 1,6).
  Подробности и минимальное воспроизведение — раздел «Провалы / регресс». Оба файла тестов и фигуры вне
  разрешённых тестеру правок; тесты не подгонялись.
- Прогон (a), Docker, чистое дерево `67da2a9` (до правок тестера):
  `175 passed, 25 skipped in 298.30s (0:04:58)` (скипы: 1 docker-id `test_VIS02b`, 24 docker-id `test_ENV28`).
- Прогон (b), Docker, фигурно-интерактивная окрестность: `2 failed, 127 passed, 3 skipped, 5 deselected in
  331.00s (0:05:30)` (2 падения — указанные ENV-45/ENV-58; 3 skip — нет headless-браузера).
- Прогон (b2), Docker (`test_ENV58b.py test_ENV40.py`): `15 passed, 4 skipped in 41.95s`.
- После правок тестера `tests/test_VIS02b.py` в Docker: `18 passed, 1 skipped in 125.50s (0:02:05)`.
- Прогон (c) после коммита тестера (`tests/test_VIS02b.py tests/test_ENV01.py`, чистое дерево) — команда и
  результат в финальном сообщении; лог `C:\Users\Ivano\AppData\Local\Temp\vis02b-c.log`.
- Что изменено тестером: `tests/test_VIS02b.py` (усилены детекторы VIS-6/VIS-38/VIS-39/VIS-40/VIS-41/VIS-42/
  VIS-43/VIS-44 и VIS-41 без docker; добавлены 2 детектора), `tests/README.md` (строка `test_VIS02b.py`),
  этот отчёт. `tests/test_VIS01.py` **не менялся** — ре-бейзлайн VIS-2/VIS-23а/б кодера проверен и признан
  неослабленным. Реализация (`figures/`, `env/`, `design/`), ADR, бэклог, PROGRESS, ноутбуки не правились.

## По инвариантам

### VIS-6: light-SVG — кегль в колонке 900 px ≥ 13 и font-family Inter; мутанты ловятся
- Тесты (`tests/test_VIS02b.py`):
  - `test_inv_vis6_light_svgs_font_size_and_family` (стр. 225–232) + `vis6_problems` (стр. 198–222);
  - `test_inv_vis6_detector_small_font_and_foreign_family_are_caught` (стр. 235–251) — добавлен случай маттекста
    (второе семейство `cmex10` при `Inter` в первом тексте).
- Статус: **PASS**.
- Факты корпуса (независимый подсчёт по файлам, `figures/*/*-light.svg` слагов `l\d\d|p\d`):
  - файлов **200** (совпадает с суммой светлых SVG в 24 манифестах = 200), но они лежат в **23** слагах из 24:
    у `p5` в манифесте `figures: 0`, `interact: 0` — light-SVG нет физически (проверять нечего);
  - нарушений `ratio < 13` — **0**; минимум **13.000445** у `figures/l13/gen081-light.svg`
    (16.072107 × 900 / 1112.64622); второй сверху — `l06`/`p6`/`l12` ≈ 13.21;
  - во всех 200 light-SVG (и во всех 620 light-SVG, включая 420 кадров `interact`) `font-family` — только
    `'Inter'` (6961 объявление); файлов с несколькими семействами — 0.
  - Правило теста — ровно спекино: `max font-size × 900 / viewBox_width ≥ 13` (обратная форма
    `pt ≥ 13 × viewBox_width / 900`), `font-size` берётся из `<text style="…font-size: Npx…">` при
    `svg.fonttype: none` в `figures/rc/matplotlibrc:8-9` (строки сохранены без изменений, проверено VIS-38).
  - Маттекст: кодер перевёл `mathtext` на Inter и поставил `mathtext.fallback='None'`
    (`figures/runner.py:114-123`); в корпусе `cmex10`/`DejaVu Sans` в светлых SVG нет. Детектор ловит
    второе семейство (`cmex10`) в том же SVG — тест не «смотрит только первый font-family».
- Код (ключевое, `tests/test_VIS02b.py:198-222`):
  ```python
  width = float(parts[2])
  sizes = [float(x) for x in re.findall(r'font-size:\s*([0-9.]+)px', text)]
  ratio = max(sizes) * 900.0 / width
  if ratio < 13:
      problems.append(f'{rel}: max font-size {max(sizes)} × 900 / viewBox {width} = {ratio:.4f} < 13')
  families = re.findall(r'font-family:\s*([^;"]+)', text)
  for fam in families:
      if 'Inter' not in fam:
          problems.append(f'{rel}: font-family без Inter: {fam.strip()!r}')
  ```
- Детектор: `13.2 × 900 / 921.94625 = 12.885 < 13` → нарушение; `DejaVu Sans` → нарушение; `Inter`+`cmex10` →
  нарушение; `13.52` при том же viewBox + `'Inter'` → `[]`.
- Лог (Docker, прогон (a), `tests/test_VIS02b.py`): тесты VIS-6 в составе `175 passed` (V общий лог
  `vis02b-a.log`; отдельный прогон после правок — `18 passed, 1 skipped in 125.50s`, лог `vis02b-edit.log`).
- Оценка качества: проверка идёт по всему корпусу (не по одному примеру), ловит и малый кегль, и чужое
  семейство, и второе семейство в маттексте; порог и формула — как в спеке.

### VIS-38: регистрация шрифта (addfont + font.family), matplotlibrc цел, findfont находит Inter и JetBrains Mono
- Тесты (`tests/test_VIS02b.py`):
  - `vis38_template_problems` (стр. 339–359) — вынесена проверяющая функция (добавлено тестером);
  - `test_inv_vis38_setup_template_registers_fonts_and_family` (стр. 362–371);
  - `test_inv_vis38_setup_template_executes_addfont_and_finds_families` (стр. 373–394) + скрипт
    `VIS38_SCRIPT` (стр. 253–323) + `_run_vis38` (стр. 326–337);
  - `test_inv_vis38_detector_foreign_family_and_no_font_settings` (стр. 397–413) — усилен: мутанты прогоняются
    через `vis38_template_problems` (раньше «детектор» лишь проверял, что `.replace()` в строке сработал).
- Статус: **PASS**.
- Структура: `SETUP_TEMPLATE` (`figures/runner.py:94-306`) содержит `_font_manager.fontManager.addfont` для
  `fonts/*.ttf` (стр. 108–109), `font.family = 'Inter'`, `font.sans-serif = ['Inter', 'DejaVu Sans']`,
  `font.monospace = ['JetBrains Mono', 'DejaVu Sans Mono']` (стр. 111–113), mathtext на Inter с
  `fallback='None'` (стр. 115–123). `figures/rc/matplotlibrc` не менялся: некомментарные строки ровно
  `['svg.hashsalt: env09-pilot', 'svg.fonttype: none']` (стр. 8–9).
- Исполняемость (подпроцесс, `VIS38_SCRIPT`): `findfont(FontProperties(family=...), fallback_to_default=False)`
  находит **Inter** и **JetBrains Mono**, оба файла — в `figures/fonts/`; `font.family == ['Inter']`,
  `font.sans-serif[0] == 'Inter'`, `font.monospace[0] == 'JetBrains Mono'`, дефолт `figure.figsize == [9.0, 5.0]`;
  перехват `plt.figure` на `figsize=(15, 4.5)` даёт `font.size = axes.titlesize = xtick.labelsize = 15.6`
  (`13 × 15 × 72 / 900`); фигура без осей с явным `fontsize=11` после захвата/доводки
  `_enforce_min_font21` даёт ratio ≥ 13 и `max font-size > 11.0` (случай л08).
- Детекторы: `font.family = 'Arial'` → `"font.family != 'Inter'"`; без `addfont` → `'нет addfont…'`; без
  `mathtext.fallback='None'` → нарушение; matplotlibrc без `svg.fonttype: none` → нарушение.
  Отрицательный контроль: текущий шаблон и rc дают `[]`.
- Лог (Docker, `vis02b-edit.log`): `tests/test_VIS02b.py ... 18 passed, 1 skipped in 125.50s` (все VIS-38 —
  PASSED; skip — только VIS-41 verify без docker).
- Примечание: docstring `VIS38_SCRIPT` упоминает «font-family после sns.set_theme возвращается перехватом»,
  но сам скрипт seaborn не вызывает (`_apply_font_style21` в шаблоне есть, стр. 136–140). Инварианту VIS-38
  (addfont/family/findfont) это не противоречит; в прогоне фигур `sns.set_theme` вызывают 18 ноутбуков — то,
  что перехват возвращает Inter, подтверждено фактическими SVG корпуса (VIS-6: 0 нарушений). Отмечено как
  расхождение docstring/скрипта, не провал.

### VIS-39: restyle*/restyle_gif без литералов палитры темы; константы = palette.py = токенам
- Тесты (`tests/test_VIS02b.py`):
  - `palette_literal_problems` (стр. 422–454), `vis39_problems` (стр. 457–475);
  - `test_inv_vis39_restyle_constants_from_palette_and_no_literals` (стр. 483–498);
  - `test_inv_vis39_detector_palette_mutation_and_literal_return_caught` (стр. 501–536).
- Статус: **PASS**.
- Факт: `figures/restyle.py:29-42` и `figures/restyle_gif.py:33-44` импортируют `figures/palette.py` по пути
  (`importlib.util`, как `fix_dark_svg.py`) и берут `DARK_TEXT/DARK_MUTED/DARK_BORDER/DARK_PLATE`
  (restyle) и `DARK_TEXT/DARK_BG` (gif) атрибутами; hex-литералов темы в исходниках нет; `_TOL = 0.005` и
  детектор ахроматики `"black"` в `_is_black`/`_recolor_black_edges` остались (не палитра); числовые пороги
  `restyle_gif` (`NEUTRAL_CHROMA` и др.) не тронуты. `figures/palette.py:12-16` = `themes.dark.text/muted/
  border/bg-soft/bg` из `design/tokens.json`.
- Детекторы: подмена `DARK_TEXT` в копии `palette.py` (`#e8eaed` → `#e8eaeb`) → `vis39_problems` даёт
  `palette.DARK_TEXT ≠ themes.dark.text`; возврат `LEGACY = "#e8eaed"` в копию `restyle.py` → литерал с
  номером строки; `"black"` в `_is_black`/`_recolor_black_edges` — норма, в `paint()` — литерал `(2, 'black')`;
  `"white"/"black"` в `restyle_gif.py` — литерал.
- Код (ключевое, `tests/test_VIS02b.py:457-475`):
  ```python
  for name, key in RESTYLE_ATTRS.items():
      if getattr(restyle_mod, name, None) != dark[key]: ...
      if getattr(restyle_mod, name, None) != getattr(palette_mod, name, None): ...
  for name, key in GIF_ATTRS.items():
      ...
  ```
- Лог: в составе `18 passed, 1 skipped` (`vis02b-edit.log`).

### VIS-40: `figures/palette.py` в `TOOL_FILES`; хеш инструмента реагирует на байт любого файла TOOL_FILES
- Тест (`tests/test_VIS02b.py`): `test_inv_vis40_palette_in_tool_files_and_changes_tool_hash` (стр. 554–581) +
  `_copy_tool_tree` (стр. 539–551).
- Статус: **PASS**.
- Факт: `figures/build.py:37-47` — `TOOL_FILES` = 9 файлов, `'figures/palette.py'` на стр. 40 (ровно одна
  добавленная строка; спека Т.3). Усилено тестером: мутируется последний байт **каждого** из 9 файлов
  `TOOL_FILES` (раньше 4) — хеш `_env_hashes(lesson)[2]` меняется и возвращается к исходному после
  восстановления байта; снятие `figures/palette.py` из списка тоже меняет хеш (раньше это было только в
  комментарии, без проверки).
- Код (ключевое, стр. 569–578):
  ```python
  for rel in sorted(set(copy.TOOL_FILES)):
      victim = copy.ROOT / rel
      data = victim.read_bytes()
      victim.write_bytes(data[:-1] + bytes([data[-1] ^ 1]))
      assert copy._env_hashes(lesson)[2] != before, rel
      victim.write_bytes(data)
      assert copy._env_hashes(lesson)[2] == before, rel
  ```
- Лог: `18 passed, 1 skipped` (`vis02b-edit.log`).

### VIS-41: 24 свежих манифеста; `--verify` (в Docker — skip docker-id); без docker — остальное тело verify
- Тесты (`tests/test_VIS02b.py`):
  - `vis41_manifest_problems` (стр. 584–606);
  - `test_inv_vis41_manifests_fresh_hashes` (стр. 609–625) — усилен: `cache_key == _cache_key(хеши,
    docker_image_id)`, `_manifest_ok` (файлы фигур/кадров на месте), без docker исполняется тело `--verify`
    — `build._verify_lesson` (тяжёлые ячейки, порог D4, interact-сетка/sha) для всех 24;
  - `test_inv_vis41_detector_tampered_manifest_is_caught` (стр. 628–644) — новый: подмена `tool_sha256`/
    `notebook_sha256`/`requirements_sha256`/`cache_key`/`slug` в копии манифеста ловится;
  - `test_inv_vis41_verify_ok_without_rerun` (стр. 647–657) — `build.py --verify` всех 24; без docker — skip.
- Статус: **PASS**.
- Факты: ровно 24 `figures/<slug>/manifest.json` (слаги = `SLUGS`); у всех 24 `slug`, `tool_sha256 ==
  _env_hashes(lesson)[2]` (с `palette.py` в `TOOL_FILES`), `notebook_sha256 == sha256(ноутбука)`,
  `requirements_sha256 == sha256(tests/requirements-tests.txt)`, `cache_key` сходится с
  `_cache_key(хеши, docker_image_id)`, `_manifest_ok` истинен, `_verify_lesson` — `[]` для всех 24;
  `docker_image_id` у всех 24 один: `sha256:b42878a2ac6556eb5e4995576c89e364487d7529d0b577089d215c3ac49de905` = id
  текущего образа `course-tests:latest` (проверено `docker inspect`).
- Skip в Docker: `shutil.which('docker')` в образе нет → `--verify` (он сверяет id образа через `docker
  inspect`) пропущен осознанно (1 skip, как и предусмотрено спекой и `test_ENV28`). Это не дыра: всё остальное
  тело `--verify` (проверка кэш-ключа, `_manifest_ok`, `_verify_lesson`) исполняется без docker и зелёное;
  отдельно на хосте (системный `python figures\build.py --lesson <slug> --verify`, docker доступен) —
  **24/24 OK**, включая id образа (лог `C:\Users\Ivano\AppData\Local\Temp\vis02b-verify.log`, вывод команды
  `verify ok=24 bad=0`; пример строки: `verify p7: key 7abdf65d95e9… OK`).
- Детектор: подмена любого из 4 хешей/ключа/slug в dict манифеста → соответствующая жалоба видна (проверено
  на `figure/l01`); свежий манифест — `[]`.
- Лог: прогон (a): `SKIPPED [1] tests/test_VIS02b.py:559: build.py --verify сверяет id docker-образа (нужен
  docker)`; после правок — `SKIPPED [1] tests/test_VIS02b.py:651: …` (строка 651 — `pytest.skip` внутри
  `test_inv_vis41_verify_ok_without_rerun`), остальные VIS-41 PASSED.

### VIS-42: `test_ENV46.py` читает DARK_* атрибутами; ENV-94 не ослаблен
- Тесты (`tests/test_VIS02b.py`):
  - `env46_env94_problems` (стр. 666–693) — новый: функция ENV-94 обязана существовать, не иметь
    skip/xfail и содержать ключевые утверждения (`DARK_BG/DARK_TEXT`, `--bg/--text`, `restyle_gif`,
    `-dark.gif`, `assert`);
  - `vis42_problems` (стр. 696–706) — теперь включает проверку сохранности ENV-94;
  - `test_inv_vis42_env46_reads_attributes_and_env94_preserved` (стр. 717–737) — по-прежнему исполняет
    ENV-94 по существу: `gif.DARK_BG/DARK_TEXT == --bg/--text` тёмной `app.css` и
    `restyle_gif(исходник) == -dark.gif` для 6 GIF;
  - `test_inv_vis42_detector_literal_eval_in_source_is_caught` (стр. 740–767) — расширен мутантами реального
    `test_ENV46.py`: skip-декоратор, пропажа `-dark.gif`, удаление функции.
- Статус: **PASS**.
- Факт (дифф `67da2a9^..67da2a9 -- tests/test_ENV46.py`): изменены ровно 2 места — удалён неиспользуемый
  `import ast` и `consts` собран из `rg.DARK_BG`/`rg.DARK_TEXT` (`tests/test_ENV46.py:158-169`); сравнение с
  `--bg/--text` и цикл `restyle_gif(...) == ...-dark.gif` для 6 GIF (`GIFS[:-1]`) сохранены, skip-маркеров в
  файле нет. `tests/ENV46` прогнан в прогоне (a) — зелёный.
- Детекторы: `ast.literal_eval` → нарушение; skip-декоратор → «декоратор ослабляет тест»; замена `-dark.gif`
  на `-light.gif` → «нет '-dark.gif'»; удаление функции → «нет test_env94_…»; текущий исходник → `[]`.

### VIS-43: ENV-1 — ноутбуки не изменены; notebook_sha256 = sha256 источников
- Тест (`tests/test_VIS02b.py`): `test_inv_vis43_notebooks_untouched_and_manifest_nb_sha_equal_sources`
  (стр. 770–794); усилен проверкой **полного** диффа `fcf9046..<закрывающий>` (раньше только дифф от
  коммита спеки).
- Статус: **PASS**.
- Факты:
  - `git diff --name-only fcf9046 67da2a9` — **1575** путей, `.ipynb` — **0**; дифф задачи
    `d8f829e..67da2a9` — 1572 пути, `.ipynb` — 0; `numbers.md` в диффе задачи — 0.
  - `notebook_sha256` всех 24 манифестов = sha256 соответствующих ноутбуков (и в VIS-41, и здесь).
  - Другой тест, подтверждающий ENV-1: `tests/test_ENV01.py::test_ENV1_notebooks_byte_for_byte`
    (в прогоне (a) зелёный; проверяет sha256 ноутбуков в собранном бандле и полноту дерева ноутбуков).
- Лог: прогон (a) — зелёный; `git`-факты — выше.

### VIS-44: границы диффа VIS-02b; «Не входит» не тронуто; унаследованные пути учтены; конец заморожен
- Тесты (`tests/test_VIS02b.py`):
  - `outside_allowed`/`in_forbidden` (стр. 798–805), `ALLOWED_RX`/`FORBIDDEN_RX` (стр. 79–105),
    `INHERITED_PATHS` (стр. 61–63);
  - `test_inv_vis44_boundary_task_diff_within_allowed_and_no_forbidden` (стр. 808–830) — усилен проверкой
    полного диффа `fcf9046..<закрывающий>` = унаследованные `BASE..START` ∪ задача и заморозкой
    унаследованного множества;
  - `test_inv_vis44_boundary_detectors_lists` (стр. 833–858) — добавлено, что разрешённые пути не попадают
    в `FORBIDDEN_RX`;
  - `test_inv_vis44_boundary_detector_synthetic_history` (стр. 884–902);
  - `test_inv_vis44_boundary_closing_commit_freezes_end` (стр. 905–922);
  - `test_inv_vis44_boundary_inherited_spec_commit_accounted` (стр. 925–944) — новый: детектор учёта
    унаследованных путей (синтетическая история).
- Статус: **PASS**.
- Факты:
  - дифф задачи `git diff --name-only d8f829e 67da2a9` — **1572** пути; `outside_allowed(task) == []`,
    `in_forbidden(task) == []`;
  - унаследованные `BASE..START` (`fcf9046..d8f829e`, коммит спеки форман) — ровно
    `['IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md', 'specs/VIS-02b.md', 'tests/test_ENV01.py']`, все в
    `INHERITED_PATHS`; полный дифф `fcf9046..67da2a9` — 1575 путей = 4 унаследованных ∪ 1572 задачи (один
    общий путь `tests/test_ENV01.py`);
  - среди 1572 путей задачи нет ни одного из «Не входит»: `*.ipynb` — 0, `figures/palette.py` — 0,
    `fix_dark_svg.py` — 0, `fonts/**` — 0, `heavy/interact/timeouts.json` — 0, `tests/exec_helpers.py` — 0,
    `numbers.md` — 0, `env/**`/`design/**`/`site/**`/`docs/decisions/**` — 0, `test_ENV28/V8/ENV34e_b/ENV56b` —
    0, `IMPROVEMENT-BACKLOG.md`/`docs/PROGRESS.md` в диффе задачи — 0;
  - закрывающий коммит определяется как первый после базы, добавивший `tests/test_VIS02b.py` → `67da2a9`;
    правки тестера после него в замороженный дифф не входят (детектор заморозки на синтетике подтверждает).
- Расхождение с буквой спеки: спека называет базу диффа `fcf9046`, но в `fcf9046..d8f829e` лежит коммит
  спеки формана, который правит `docs/PROGRESS.md` и `IMPROVEMENT-BACKLOG.md` (для кодера — «Не входит»).
  Тест (как и в VIS-02) считает задачей `d8f829e..<закрывающий>`, а полный дифф от `fcf9046` обязан быть
  ровно унаследованные `BASE..START` ∪ задача. Это не ослабление: унаследованное множество заморожено
  константой `INHERITED_PATHS` и проверяется равенством, всё остальное — ⊆ разрешённых и без «Не входит».
  Отмечено для ревьюера (ср. п. 2 расхождений tester-VIS-02).
- Лог: прогон (a)/`vis02b-edit.log` — тесты VIS-44 зелёные.

### Ре-бейзлайн VIS-2/VIS-23а/б (`tests/test_VIS01.py`) — не ослаблен
- Проверено по коду и диффу `fcf9046..67da2a9 -- tests/test_VIS01.py` (менялись только docstring/константы
  VIS-2, VIS-23а/б; ниже строки ~789 `tests/test_VIS01.py` — `vis23c`, `vis23g`, `vis23d`, `vis24`,
  детекторы — без изменений; `tests/test_VIS01.py` тестером не правился):
  - VIS-2: `VIS2_FILE_EXCEPTIONS = frozenset()` (стр. 82); `_py_literals` (стр. 318–355) разрешает `"black"`
    только в `_is_black`/`_recolor_black_edges` `figures/restyle.py`; `vis2_problems` (стр. 396–409) требует
    пустой список исключений и отсутствие литералов; тест (стр. 421–431) — `hits == []`; детекторы
    (стр. 434–467, 470–503) ловят `#e8eaed` в новом файле/`fix_dark_svg.py`/`restyle_gif.py`, `"black"` в
    другой функции restyle.py, непустой список исключений. Список литералов по корпусу — пуст (в прогоне (a)
    VIS-2 зелёный).
  - VIS-23а: `test_inv_5_vis23a_manifests_fresh_hashes` (стр. 730–746) — 24 манифеста: tool/notebook/
    requirements sha256 = текущим (с `palette.py` в `TOOL_FILES`); `_cache_key`/`_docker_id` запрещены
    monkeypatch-ем (docker не нужен); детектор изменения байта `TOOL_FILES` (стр. 749–761) сохранён.
  - VIS-23б: `vis23b_problems` (стр. 764–769) — позитивное требование `figures/palette.py in
    build.TOOL_FILES`; тест (стр. 772–776) и перевёрнутый детектор «без palette.py — нарушение»
    (стр. 779–786).
  - VIS-23в (стр. 789–797), VIS-23г (стр. 800–832), VIS-23д (стр. 842–853), VIS-24 (стр. 858–908) — логика
    не изменена (замороженный дифф `cb98712..31027a8`, отчёт VIS-01, границы VIS-01).
- Статус: **PASS** (в прогоне (a) все тесты `tests/test_VIS01.py` зелёные; счётчик — 28 def-функций, часть
  параметризована).

## Факты перевыгонки (сверка с логами `site_out/vis02b-logs/`)

- 24 лога `lesson-<slug>.log` (кроме раннего пилота `lesson-06.log` от 14:19 — до финального прохода):
  все заканчиваются `END … rc=0`; сумма длительностей START→END = **3016 с = 50 мин 16 с**, совпадает с
  `done.txt`: `ALL DONE 2026-12-18T15:32:53.8666847+03:00 total=3016s`.
- `l06` (пилот): `figures: 7 light + 7 dark`, `interact: ok 2 (37 кадров)`, rc=0.
- `l10`: `figures: 3 light + 3 dark`, `interact: ok 3 (60 кадров)`, rc=0.
- Дифф `d8f829e..67da2a9`: 1572 пути = 44 добавлено + 42 удалено + 1486 изменено:
  - 24 `manifest.json` (все изменились), 24 × `figures/<slug>/run-outputs.json` — **не менялись** (0);
  - SVG: 1198 изменено + 42 добавлено = **1240**; PNG: 256 изменено + 42 удалено = **298**;
  - 42 удалённых PNG — `figures/l01/interact/*.png`, 42 добавленных SVG — там же (`c46__n__*`, кадры
    interact `c46` пересняты порогом ENV-47 1,5 МБ как SVG-пара);
  - прочее: 7 изменённых `.py` (`figures/runner.py`, `restyle.py`, `restyle_gif.py`, `build.py`,
    `tests/test_VIS01.py`, `test_ENV46.py`, `test_ENV01.py`), 1 новый `.py` (`tests/test_VIS02b.py`),
    1 изменённый `.md` (`tests/README.md`), 1 новый `.md` (`reports/coder-VIS-02b.md`);
  - `.ipynb` — 0; `figures/palette.py`, `fix_dark_svg.py`, `fonts/**`, `rc/matplotlibrc`, `style/**`,
    `env/**`, `design/**`, `site/**`, `docs/decisions/**` — 0 изменений.
- 200 светлых SVG: VIS-6 — 0 нарушений (мин. ratio 13.000445, только `'Inter'`); 620 светлых SVG с кадрами
  interact — тоже 0 нарушений и только `'Inter'`.
- Манифесты: 24 свежих (VIS-41); на хосте `python figures\build.py --lesson <slug> --verify` — 24/24 OK
  (включая id образа `sha256:b42878a2…`, совпадающий с текущим `course-tests:latest`).

## Прогоны

### (a) Целевой набор, Docker, чистое дерево `67da2a9` (до правок тестера)
Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS02b.py tests/test_VIS01.py tests/test_VIS02.py tests/test_ENV46.py tests/test_ENV01.py tests/test_ENV28.py tests/test_ENV34e_b.py tests/test_ENV56b.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis02b-a.log`; дословные последние строки:
```
SKIPPED [1] tests/test_VIS02b.py:559: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [24] tests/test_ENV28.py:262: build.py --verify сверяет id docker-образа
175 passed, 25 skipped in 298.30s (0:04:58)
```
(до правок тестера тестов в `test_VIS02b.py` было 17; после правок — 19, строка skip сдвинулась на 651.)

### (b) Фигурно-интерактивная окрестность, Docker (`-m "not slow"`)
Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_ENV09.py tests/test_ENV13.py tests/test_ENV18.py tests/test_ENV21.py tests/test_ENV45.py tests/test_ENV47.py tests/test_ENV50.py tests/test_ENV55.py tests/test_ENV58.py tests/test_ENV23.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis02b-b.log`; дословные последние строки:
```
FAILED tests/test_ENV45.py::test_env45_js_classifies_by_one_threshold_and_the_customer_example_is_tall
FAILED tests/test_ENV58.py::test_inv_58_2_manifest_matches_notebook_and_files
SKIPPED [3] tests/test_ENV26.py:371: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
2 failed, 127 passed, 3 skipped, 5 deselected in 331.00s (0:05:30)
```
Зелёные в этом же прогоне: ENV-09 (артефакт l06), ENV-13 (GIF/медиа), ENV-18 (timeouts/профиль),
ENV-21 (interact-сетка/кадры/манифесты), ENV-47 (сетка 20/порог 1,5 МБ/бюджет), ENV-50 (ГСЧ кадров),
ENV-55 (экспорт практик), ENV-23 (plotly). Провалы — ENV-45 и ENV-58 (см. ниже).
Дополнительно (b2): `tests/test_ENV58b.py tests/test_ENV40.py` → `15 passed, 4 skipped in 41.95s`
(лог `vis02b-b2.log`; skip — нет node/headless-браузера).

### (c) После коммита тестера
Команда: `docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work
course-tests:latest python -m pytest tests/test_VIS02b.py tests/test_ENV01.py -q -m "not slow"
-p no:cacheprovider -rfEs`; результат — в финальном сообщении тестера и в логе
`C:\Users\Ivano\AppData\Local\Temp\vis02b-c.log` (дерево чистое, один коммит тестера).

## Провалы / регресс (вне разрешённых путей VIS-02b)

### 1. `tests/test_ENV58.py::test_inv_58_2_manifest_matches_notebook_and_files` — FAIL
- Дословно (`vis02b-b.log`):
  ```
  >       assert (shifted["light_sha256"], shifted["dark_sha256"]) == (C101_SHA256["light"], C101_SHA256["dark"])
  E       AssertionError: assert ('e575a4ca81e...e37cbc6e3aff') == ('60a1925f077...f4b54fb54270')
  tests/test_ENV58.py:214: AssertionError
  ```
- Факт: `C101_SHA256["light"] = 60a1925f0779…` — это sha256 `figures/l02/c101-light.svg` **на базе
  `fcf9046`** (`git show fcf9046:figures/l02/c101-light.svg | sha256` = `60a1925f…`); после перевыгонки
  текущий файл = `e575a4ca81e20a6bb6a63988a0571b4908d2a62589aad1538901c7cc87859304` — совпадает с
  `figures/l02/manifest.json` (VIS-41 зелёный). Причина — смена шрифта DejaVu/Arial → Inter меняет байты
  SVG (метрики глифов), а тест сравнивает байты с эталоном эпохи ENV-58. Это устаревший эталон, а не
  порча фигур: манифест/файлы согласованы, `test_VIS01` VIS-23 и `test_ENV28`-подобные проверки зелёные.
  `tests/test_ENV58.py` не входит в разрешённые пути VIS-02b — тестер его не правил; требуется решение
  (ре-бейзлайн эталона в рамках VIS-02b-расширения или отдельная задача).
- Минимальное воспроизведение:
  `docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_ENV58.py::test_inv_58_2_manifest_matches_notebook_and_files -q -p no:cacheprovider`.

### 2. `tests/test_ENV45.py::test_env45_js_classifies_by_one_threshold_and_the_customer_example_is_tall` — FAIL
- Дословно (`vis02b-b.log`):
  ```
  E       AssertionError: (['l01:Gf7CoFW24qyR:Gf7CoFW24qyR-1-light.png', 'l01:Gf7CoFW24qyR:Gf7CoFW24qyR-2-light.png'], 1.6)
  E       assert (2 == 2 and False)
  tests/test_ENV45.py:197: AssertionError
  ```
- Факт: `TALL_ASPECT = 1.6` (`env/js/render.js`, спека VIS-02b его не меняет); `_file_aspect` для
  `figures/l01/Gf7CoFW24qyR-1-light.png` (PNG 2577×1577) = **1.6341 ≥ 1.6** → «широкая», а тест ENV-45 I3
  требует, чтобы обе фигуры примера заказчика (`Gf7CoFW24qyR-1/-2`) были «квадратными» (aspect < 1.6).
  На базе `fcf9046` тот же файл 2710×1709 → 1.5857 < 1.6 (проходил). Ячейка л01 `Gf7CoFW24qyR` задаёт
  `figsize=(28, 18)` явно; `figsize` не менялся, но снимок PNG с `bbox_inches='tight'` при шрифте Inter
  стал 2577×1577 (высота сжалась сильнее ширины), и пропорция пересекла порог 1.6. Это реальное нарушение
  инварианта ENV-45 I3 (пример заказчика «квадратный») перевыгонкой, а не устаревание эталона; в
  разрешённых путях VIS-02b нет ни `tests/test_ENV45.py`, ни права перевыгонять фигуры заново без задачи.
  Требуется решение кодера/архитектора (сохранить пропорцию/аспект тяжёлых фигур при новом шрифте либо
  явно пересмотреть пример заказчика — но это уже не «зелёный» тест).
- Минимальное воспроизведение:
  `python -c "from PIL import Image; im=Image.open('figures/l01/Gf7CoFW24qyR-1-light.png'); print(im.size, im.size[0]/im.size[1])"` → `(2577, 1577) 1.6341…` (база: `git show fcf9046:figures/l01/Gf7CoFW24qyR-1-light.png` → 2710×1709 = 1.5857);
  `docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_ENV45.py::test_env45_js_classifies_by_one_threshold_and_the_customer_example_is_tall -q -p no:cacheprovider`.

## Расхождения с кодером / спекой

1. **База диффа VIS-44 (`d8f829e` вместо `fcf9046`).** Спека называет базу `fcf9046`, но `fcf9046..d8f829e`
   — коммит спеки формана с `IMPROVEMENT-BACKLOG.md`/`docs/PROGRESS.md` (для кодера «Не входит»). Тест
   считает задачей `d8f829e..<закрывающий>`, а полный дифф `fcf9046` — ровно унаследованные `BASE..START`
   (заморожены `INHERITED_PATHS`) ∪ задача. Аналогично VIS-02 (tester-VIS-02, п. 2). Принято как
   корректная трактовка; отмечено ревьюеру.
2. **«200 light-SVG (24 занятия)» — фактически 23 слага.** `p5` в манифесте не имеет фигур (`figures: 0`,
   `interact: 0`), light-SVG там нет; 200 светлых SVG — в 23 занятиях, сумма светлых SVG манифестов тоже
   200. VIS-6 проверяет все имеющиеся 200 (0 нарушений). Формулировка кодера неточна, инвариант не нарушен.
3. **`test_ENV45`/`test_ENV58` не были в периметре кодера.** Кодер гонял целевой набор (a) и не видел
   фигурную окрестность; перевыгонка сломала 2 существующих теста (раздел «Провалы/регресс»). Это провал
   критерия 8 «быстрый набор зелёный» и, следовательно, повод для FAIL ревьюера до решения по этим двум
   тестам/фигурам.
4. **VIS-41 skip docker-id.** В образе `course-tests` нет docker → `test_inv_vis41_verify_ok_without_rerun`
   skip (1, как и `test_ENV28` — 24 skip). Не дыра: без docker проверяются все 24 манифеста (hashes,
   `cache_key`, `_manifest_ok`, `_verify_lesson`), а на хосте `--verify` 24/24 OK. Кодер в отчёте честно
   назвал это skip.
5. **VIS-38 docstring скрипта vs скрипт.** Docstring `VIS38_SCRIPT` упоминает сброс `font.family` через
   `sns.set_theme` и возврат перехватом, но вызова seaborn в скрипте нет (перехват `_apply_font_style21` в
   шаблоне есть). На инвариант не влияет: Inter в 200+420 SVG корпуса фактически (VIS-6). Отмечено.
6. **Устаревший docstring `figures/palette.py:6-8`** («restyle* пока держат собственные литералы… перейдут
   в VIS-02b»). Файл генерируемый, спекой запрещён к правке — не является дефектом реализации; при
   следующей генерации токенов стоит поправить текст в генераторе.
7. **Тестер: усилены тесты VIS-6/VIS-38/VIS-40/VIS-41/VIS-42/VIS-43/VIS-44** без ослабления инвариантов:
   добавлены проверка второго семейства маттекста, мутанты VIS-38 через `vis38_template_problems`, обход
   всех 9 `TOOL_FILES`, `cache_key`/`_manifest_ok`/`_verify_lesson` без docker и детектор подмены манифеста,
   статическая проверка сохранности ENV-94 и её мутанты, полный дифф от `fcf9046`, учёт унаследованных
   путей. Тесты, завязанные на конкретные числа кодера (200 SVG, 13.0004), не «подгонялись» — числа
   получены из файлов/корпуса.

## Итог

**По инвариантам VIS-02b (VIS-6, VIS-38…VIS-44): PASS.** Ре-бейзлайн VIS-2/VIS-23а/б — PASS, не ослаблен.
**Общий вердикт тестера: FAIL по регрессу** — быстрый набор красный на двух существующих тестах вне
разрешённых путей VIS-02b: `tests/test_ENV58.py::test_inv_58_2_manifest_matches_notebook_and_files`
(устаревший эталон `C101_SHA256` после смены шрифта) и
`tests/test_ENV45.py::test_env45_js_classifies_by_one_threshold_and_the_customer_example_is_tall`
(пример заказчика `l01/Gf7CoFW24qyR-1-light.png` получил aspect 1.6341 ≥ 1.6 после перевыгонки; на базе
1.5857). Пока по ним нет решения (ре-бейзлайн/сохранение пропорции/отдельная задача), задача VIS-02b не
закрывает критерий 8 спеки; тесты не подгонялись.

---

# Круг 2 (2026-12-18) — регрессы ENV-58 и ENV-45, инвариант VIS-45

**HEAD кодера круга 2:** `6915843` («VIS-02b: круг 2 — TALL_ASPECT 1,65 …»); круг 1 закрыт `8536c56`.
**Спека:** `specs/VIS-02b.md`, раздел «Круг 2 (2026-12-18) — регрессы ENV-58 и ENV-45».
**Факт-база:** `reviews/visual-style/env45-retint.md` (untracked, коммитит форман). **Правки тестера:**
`tests/test_VIS02b.py` (+2 теста VIS-45, 19 → 21), этот отчёт. Реализация, ADR, спека, `tests/test_ENV45.py`,
`tests/test_ENV58.py`, `tests/test_VIS01.py`, бэклог, PROGRESS — не правились.

## VIS-45 (новый, структурный + детектор)

- Тесты (`tests/test_VIS02b.py`):
  - константы и функция `vis45_problems(js, css)` — стр. 952–990: `TALL_ASPECT` парсится из
    `env/js/render.js` (`^const TALL_ASPECT = ([\d.]+);`, как `_threshold()` ENV-45) и сверяется с
    утверждённым `VIS45_TALL_ASPECT = 1.65` (решение заказчика 2026-12-18, ADR 0047 ревизия 8, D3,
    `specs/VIS-02b.md` «Круг 2»); требуется ровно одна константа и ровно 2 знака после точки; условие
    `aspect < TALL_ASPECT ? 'tall' : 'wide'` на месте; CSS-предел 62vh берётся из `_tall_problems`
    `tests/test_ENV45.py` (виртуальный каскад ENV-45/ENV-27, без дублирования логики);
  - `test_inv_vis45_tall_aspect_is_1_65_and_css_cap_62vh_unchanged` (стр. 992–1005);
  - `test_inv_vis45_detector_threshold_and_css_cap_mutations_are_caught` (стр. 1007–1038).
- Факты (вывод кода): `env/js/render.js:331` — `const TALL_ASPECT = 1.65;`; `render.js:339` —
  `fig.setAttribute('data-aspect', aspect < TALL_ASPECT ? 'tall' : 'wide');`. Других вхождений `TALL_ASPECT` в
  коде нет (строка 324 — комментарий), отдельного числового порога `1.6` (не часть `1.65`) в `render.js` нет
  (поиск `(?<![\d.])1\.6(?![\d])` — 0 строк). `env/css/app.css` в диффе круга 2 не менялся (0 строк);
  `_tall_problems(app.css)` — `[]` (height `min(62vh, calc(100cqw / var(--figure-aspect)))`, `max-height: 62vh`,
  `width: auto`, `container-type: inline-size`; без tall — как ENV-27).
- Детектор (внутри теста, отрицательный контроль `problems == []` на текущих файлах):
  - `TALL_ASPECT = 1.6` → нарушение с сообщением «TALL_ASPECT = 1.6 ≠ 1.65 — решение заказчика 2026-12-18
    (ADR 0047 ревизия 8, specs/VIS-02b.md «Круг 2»): порог поднят 1,6 → 1,65»;
  - `1.66` → нарушение (≠ 1.65); `1.650` → нарушение («ожидается ровно 2 знака после точки»);
  - условие заменено на `aspect < 1.6 ? 'tall' : 'wide'` → «нет классификации …»;
  - CSS `62vh` → `80vh` и снятие блока ENV-45 (`_without_env45`) → нарушения `_tall_problems`;
  - мутации строятся подстановкой в распарсенный литерал (не зависят от жёстко прописанной строки константы).
- Лог: прогон (a) — `tests/test_VIS02b.py` целиком в составе `112 passed, 4 skipped`, включая оба теста
  VIS-45; skip — только docker-id `test_VIS02b.py:657` и 3 headless-теста ENV-45 (`test_ENV26.py:371`).

## ENV-45 I3 — зелёный при 1,65

- `tests/test_ENV45.py` в диффе `8536c56..6915843` **не менялся** (`git diff … -- tests/test_ENV45.py` пуст).
  `_threshold()` (стр. 181–184) читает `TALL_ASPECT` из `render.js` динамически → 1.65.
- `test_env45_js_classifies_by_one_threshold_and_the_customer_example_is_tall` — PASSED в прогоне (a).
  Пример заказчика: `figures/l01/Gf7CoFW24qyR-1-light.png` — PNG 2577×1577 → aspect **1.6341 < 1.65** (вывод:
  разбор IHDR PNG); обе категории непусты (`tall` и `wide`). Порог 1.65 возвращает пример в «квадратные»,
  как и требует инвариант I3; headless-часть I4 — 3 skip без браузера (`test_ENV26.py:371`), структурная
  часть (I1/I2/I3) — зелёная.

## ENV-58 — эталон байтов зелёный, не ослаблен

- `C101_SHA256` (`tests/test_ENV58.py:82-83`) = фактическим байтам файлов (`Get-FileHash -Algorithm SHA256`):
  - `figures/l02/c101-light.svg` — `E575A4CA…759304` = `e575a4ca81e20a6bb6a63988a0571b4908d2a62589aad1538901c7cc87859304`;
  - `figures/l02/c101-dark.svg` — `A822D462…C6E3AFF` = `a822d4626ea34ead1c9be028bbbb3b4f4350296a09ad35590594e37cbc6e3aff`;
  - те же значения — в `figures/l02/manifest.json` (записи `c101-light.svg`/`c101-dark.svg`).
- Старых sha256 (`60a1925f…`, `03d656ac…`) в отслеживаемых файлах репозитория нет (`git grep` — 0).
- Дифф `tests/test_ENV58.py`: изменены только комментарий (77) и значения `C101_SHA256` (80–83); сравнение
  `assert (shifted["light_sha256"], shifted["dark_sha256"]) == (C101_SHA256["light"], C101_SHA256["dark"])`
  (стр. 216) и остальные проверки сохранены. `test_inv_58_2_manifest_matches_notebook_and_files` — PASSED в
  прогоне (a) и в прогоне (b).

## VIS-22 — ревизия 8 зелёная, проверки не ослаблены

- Дифф `tests/test_VIS01.py` (8536c56..6915843): ровно 4 места «ревизия 7» → «ревизия 8» (стр. 1, 31, 691,
  694 — шапка/докстринги/комментарий) и стр. 698 — `'ревизия 8' in head.lower()`. Статус «принято»,
  `утвержд`, заголовки D1–D7, термины, «Решения заказчика», числа с единицами — без изменений; skip/xfail не
  добавлено.
- `test_inv_4_vis22_adr_is_accepted_with_decisions` — PASSED в прогоне (a). ADR 0047 — ревизия 8
  (`docs/decisions/0047-visual-language.md:3`, история ревизий стр. 304; D3 — «TALL_ASPECT = 1,65»).

## Границы круга 2

- `git diff --name-only 8536c56 6915843` — 7 файлов: `docs/decisions/0047-visual-language.md`,
  `env/js/render.js`, `reports/coder-VIS-02b.md`, `specs/VIS-02b.md`, `tests/README.md`,
  `tests/test_ENV58.py`, `tests/test_VIS01.py`. Все ⊆ «Разрешённые пути круга 2» (круг 1 + `env/js/render.js`,
  `tests/test_ENV58.py`, `docs/decisions/0047-*.md`, `tests/test_VIS02b.py`, `tests/README.md`,
  `reports/*-VIS-02b.md`); путей из «Не входит» нет: ноутбуки — 0, `figures/**` — 0, `env/css/**` — 0,
  `tests/test_ENV45.py` — 0, `tests/test_ENV01.py` — 0, `IMPROVEMENT-BACKLOG.md`/`docs/PROGRESS.md` — 0.
- `git status`: после коммита тестера чисто (кроме untracked `reviews/visual-style/env45-retint.md` — счётный
  документ формана); тест по-прежнему проверяет замороженный дифф `d8f829e..8536c56` (закрывающий коммит —
  `8536c56`), правки круга 2 в него не входят, VIS-44 зелёный.
- `tests/test_ENV27.py` и `tests/test_ENV01.py` — зелёные в прогоне (a) (подъём порога и ре-бейзлайн ничего не
  сломали).
- Замечание (не нарушение): комментарий ENV-45 в `env/css/app.css:308` по-прежнему говорит «ширина/высота
  файла < 1.6» — это текст комментария, не логика; `env/css/app.css` в круг 2 не входит и не менялся. Стоит
  поправить комментарий при следующем касании CSS.

## Прогоны круга 2 (Docker, `course-tests:latest`, нативный pytest не запускался, `--basetemp` не задавался)

Утечек `python -m http.server 8010` перед прогонами нет (`Get-CimInstance Win32_Process`, фильтр по
CommandLine, исключая свой PID и оболочки).

### (a) Целевой набор, дерево с правками тестера (VIS-45)

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS02b.py tests/test_ENV45.py tests/test_ENV58.py tests/test_VIS01.py tests/test_ENV27.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis02b-r2-a.log`; дословные последние строки:
```
SKIPPED [1] tests/test_VIS02b.py:657: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [3] tests/test_ENV26.py:371: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
112 passed, 4 skipped in 248.92s (0:04:08)
```

### (b) После коммита тестера, чистое дерево

Команда: `docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work
course-tests:latest python -m pytest tests/test_VIS02b.py tests/test_ENV01.py tests/test_ENV45.py -q -m "not slow"
-p no:cacheprovider -rfEs`; лог `C:\Users\Ivano\AppData\Local\Temp\vis02b-r2-b.log`; результат — в финальном
сообщении тестера (отчёт закоммичен до прогона (b), чтобы дерево было чистым).

## Итог круга 2

**PASS.** VIS-45 — PASS (тест + детектор 1.6/1.66/1.650 и CSS 62vh); ENV-45 I3 — PASS (пример 1.6341 < 1.65,
`tests/test_ENV45.py` не менялся); ENV-58 — PASS (эталон = текущим байтам и манифесту, не ослаблен);
VIS-22 ревизия 8 — PASS (проверки не ослаблены); границы круга 2 — PASS (7 файлов ⊆ разрешённых путей);
VIS-6/VIS-38…VIS-44, ENV-27, ENV-01 — регресса нет (112 passed, 4 skipped в прогоне (a)). Оба регресса
круга 1 закрыты без подгонки тестов.
