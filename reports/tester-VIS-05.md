# Тест-отчёт VIS-05

**Задача:** VIS-05 (машинный контроль фигур корпуса: `tests/test_VIZ_figures.py`, `tests/viz-figures-config.json`,
`tests/fixtures/viz-figures-baseline.json`, `reports/viz-figures.json`) ·
**Спека:** `specs/VIS-05.md` · **Роль:** тестер (`tester-vis05`) · **Ветка:** `autonomous-merged` ·
**HEAD кодера:** `cdd2e89` · **База границ:** `7f33c07` (закрывающий VIS-02b) · **Старт диффа:** `08c8f59`
(коммит спеки VIS-05) · **Дата:** 2026-12-18.
**Окружение:** Docker `course-tests:latest` (Python 3.12, pytest 9.2.0) — все pytest-прогоны; нативно
`.venv-tests\Scripts\python.exe` — только вспомогательные проверки без pytest (независимый пересчёт чисел отчёта,
разбор ноутбуков/конфига, AST-подсчёт тестов). Ничего не устанавливалось, фигуры не перевыгонялись,
`--basetemp` не задавался.

## Сводка

- **Инварианты VIS-15, VIS-16, VIS-46, VIS-47, VIS-48, VIS-49 — все PASS. Итог: ALL_PASS.**
- `tests/test_VIZ_figures.py`: **22 функции-теста** = **20 быстрых** + **2 slow-функции** (одна параметризована
  по 24 слагам → 24 теста + пересборка = **25 slow-тестов**). Числа совпадают с отчётом кодера.
- Отчёт `reports/viz-figures.json` (23 занятия, `p5` исключён) сверен с независимым пересчётом по 24 манифестам
  и SVG: `totals` совпадают (206/1240 и разбивки), `violations` совпадают (кегль 0/0, цвета 76/126, aspect
  151/339, дубли 13, абзац 0), `fingerprint` совпадает, база VIS-16 равна отчёту 1:1.
- Тестер усилил **два** места в `tests/test_VIZ_figures.py` (+8 строк, без ослабления):
  1) `test_inv_vis15_lesson_sums_match_aggregates` — ровно пять критериев в `violations` (B2/`duplicate_b2`
     не попадает в храповик);
  2) `test_inv_vis15_detector_report_mutations_caught` — детектор пропущенной фигуры в разделе занятия
     (ловится `lesson_sum_problems`). Реализация, конфиг, фикстура, отчёт-артефакт, `tests/README.md`,
     `tests/test_ENV01.py` не правились.
- Прогон (a), Docker, дерево с правками тестера (только `tests/test_VIZ_figures.py`):
  `65 passed, 1 skipped, 25 deselected in 231.15s (0:03:51)` (skip — docker-id `test_VIS02b`).
- Прогон (b), slow-блок целиком (25 тестов), Docker: `25 passed, 20 deselected in 26.49s` (стенка 27.78 s;
  пересборка отчёта 13.90 s, самые долгие слаги — l12 1.36 s, l05 1.21 s). Артефакт после прогона не изменился
  (`git status` — только правка тестера).
- Быстрый набор VIS-05 отдельно (Docker, после закрывающего коммита): `20 passed, 25 deselected in 3.77s`
  (стенка 4.93 s), роста ≤ ~5 с; SVG в быстром наборе не читаются.
- Прогон (c) после коммита тестера на чистом дереве: `45 passed, 25 deselected in 88.81s (0:01:28)`
  (лог `C:\Users\Ivano\AppData\Local\Temp\vis05-c.log`).
- Утечек `python -m http.server 8010` не обнаружено (процессы на 8765 не трогались).

## По инвариантам

### VIS-15: отчёт строится одной командой, покрывает все занятия с фигурами; totals из манифестов
- Тесты (`tests/test_VIZ_figures.py`):
  - `test_inv_vis15_report_schema_lessons_and_totals` (стр. 1005–1018) — схема/`command`/`totals` из манифестов,
    `lessons` == слаги с фигурами, `fingerprint`;
  - `test_inv_vis15_lesson_sums_match_aggregates` (стр. 1020–1031) — суммы по занятиям = агрегатам;
  - `test_inv_vis15_detector_report_mutations_caught` (стр. 1033–1060) — детекторы мутантов;
  - slow: `test_inv_vis15_slow_lesson_analysis_matches_report` (стр. 1402–1414, 24 параметра),
    `test_inv_vis15_vis46_slow_report_rebuild_is_byte_identical` (стр. 1417–1434);
  - проверяющие функции: `manifest_totals` (стр. 81–106), `report_problems` (стр. 596–628),
    `lesson_sum_problems` (стр. 631–676).
- Статус: **PASS**.
- Факты (независимый пересчёт по 24 `figures/*/manifest.json`; ни одно число не взято из отчёта):
  - манифестов **24** (`l01…l17`, `p1…p7`), занятий с фигурами **23** (`p5` — `figures: 0`, `interact: 0`);
    `lessons` отчёта — ровно 23 слага: `l01…l17`, `p1, p2, p3, p4, p6, p7`;
  - `command` в отчёте = `python -m pytest tests/test_VIZ_figures.py -m slow -q` (как в спеке Т.1/критерий 1);
  - независимо посчитанные totals (совпали с `reports/viz-figures.json` 1:1):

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

    `206 = 200 SVG + 6 PNG-heavy`; `1240 = 2 × (200 + 396 + 24)` = 620 light + 620 dark; сумма светлых SVG
    из манифестов = 200 (`test_VIS6` в `test_VIS02b.py` проверяет те же 200). `interact_sets` 33 включают
    3 plotly-набора l10 без SVG-файлов (в `svg_files` не входят).
- Код (ключевое, стр. 610–622):
  ```python
  expected_totals = manifest_totals(manifests)
  for key in sorted(expected_totals):
      got = (report.get('totals') or {}).get(key)
      if got != expected_totals[key]:
          problems.append(f'totals.{key} = {got!r} != {expected_totals[key]!r}')
  expected_lessons = sorted(slug for slug, d, m in manifests if (m.get('figures') or m.get('interact')))
  ```
- Детектор: удаление слага из `lessons` → нарушение; `totals.static_figures += 1`, `totals.svg_files += 1`,
  подмена `command`/`schema`, лишний `p5` → нарушение. Тестер добавил мутант «пропущена фигура в разделе
  занятия»: `lessons[slug].static_figures -= 1` → `report_problems` пуст (totals из манифестов сходятся), но
  `lesson_sum_problems` непуст — дыра закрыта.
- Slow: 24 теста по слагам сверяют полный разбор SVG с `lessons[slug]` (включая `foreign_colors`,
  `missing_paragraph_cells`, разбивки static/interact); пересборка двумя прогонами даёт байт-равный JSON и
  пишет артефакт. В slow-прогоне все 25 PASSED; после прогона `reports/viz-figures.json` не изменён
  (`git status` чист по артефакту) — это и есть байт-равенство.
- Лог (Docker): прогон (b) `25 passed, 20 deselected in 26.49s`; детали в разделе «Прогоны».

### VIS-16: нарушения ≤ базовой линии по всем пяти критериям; база = отчёт 1:1; не ослаблено
- Тесты (`tests/test_VIZ_figures.py`):
  - `test_inv_vis16_violations_not_above_baseline` (стр. 1064–1073);
  - `test_inv_vis16_detector_inflated_violation_and_lowered_baseline_caught` (стр. 1075–1099);
  - `test_inv_16_detector_paragraph_heuristic_and_exceptions` (стр. 1102–1124);
  - проверяющая функция `ratchet_problems` (стр. 679–696), база —
    `tests/fixtures/viz-figures-baseline.json`.
- Статус: **PASS**.
- Факты (независимый пересчёт детекторами по Т.3/Т.4/Т.5/Т.6 и сравнение с базой и отчётом):
  - база `violations` совпадает с отчётом **1:1** (проверено сравнением JSON):

    ```json
    {"aspect_non_d3": {"interact": 339, "static": 151},
     "duplicate_static_interact": 13,
     "foreign_color": {"interact": 126, "static": 76},
     "kegel": {"interact": 0, "static": 0},
     "missing_paragraph": 0}
    ```

  - значения соответствуют спеке Т.8/фактам Ф.1–Ф.6: кегль 0/0, цвета 76/126, aspect 151/339, дубли 13,
    абзац 0; независимый разбор SVG (см. «Независимый пересчёт») дал те же 76/126, 151/339, 13, 0/0;
  - **не ослаблено**: `ratchet_problems` сравнивает строго `cur > base` → рост на +1 (static/interact и
    скалярные) краснит; занижение базы на 1 → краснит; уменьшение текущего значения (`cur -= 1`) допустимо
    (нужно для VIS-06); отсутствие критерия/подкритерия → нарушение. B2 (`duplicate_b2`) в `violations` не
    входит — тестер добавил проверку «в `violations` ровно 5 ключей `CRITERIA`», чтобы диагностика не
    просочилась в храповик.
- Код (ключевое, стр. 688–695):
  ```python
  if isinstance(base, dict):
      for sub in sorted(base):
          if not isinstance(cur, dict) or sub not in cur:
              problems.append(f'{key}.{sub}: нет в отчёте')
          elif cur[sub] > base[sub]:
              problems.append(f'{key}.{sub}: {cur[sub]} > базы {base[sub]}')
  elif cur > base:
      problems.append(f'{key}: {cur} > базы {base}')
  ```
- Эвристика абзаца (проверено независимым разбором ноутбуков, без опоры на реализацию):
  - кандидатов (code-ячейки с `image/png`/plotly или зарегистрированные в манифесте) — **238**;
  - `paragraph_exceptions` — **49** уникальных пар (slug, cell), у всех непустые `reason`, все слаги валидны,
    все ячейки существуют и являются code-ячейками: **33** — `interact[]`-ячейки, **10** — plotly l10 вне
    `interact[]`, **6** — иллюстрации/схемы в конце раздела (l01 `nXpHz8_18cXK`, `-9v9yTeR8pvy`; l02 `c15`,
    `c18`; l04 `fY53dN_K1Mh5`; l08 `Y1zw5LXDk46D`). Не «все подряд»: 6 не-interact/plotly исключений все
    реально не проходят эвристику (следующий markdown — заголовок); 25 из 49 (часть interact/plotly) прошли
    бы эвристику и без исключения, но список категорийный по Т.6 («все interact[] и plotly l10»), не подгонка
    под прогон;
  - после исключений проверяется **189** ячеек → **0** нарушений (`missing_paragraph` 0); без списка было бы
    24 нарушения (6 схем + 18 interact/plotly) — список не «маскирует» 238 подряд.
- Детектор абзаца: фигура перед заголовком без абзаца → `['#0']`; проза ≥ порога, зачин «Что показывает
  вывод», запись исключения → `[]`; отсутствие следующей markdown-ячейки → `['#0']`.
- Лог: fast-прогон (a) — тесты VIS-16 PASSED; slow-прогон — `25 passed`.

### VIS-46: детерминизм генератора и свежесть fingerprint (STALE-детектор)
- Тесты (`tests/test_VIZ_figures.py`):
  - `test_inv_vis46_report_fingerprint_is_fresh` (стр. 1126–1132);
  - `test_inv_vis46_detector_stale_fingerprint_and_manifest_change_caught` (стр. 1135–1150);
  - `test_inv_vis46_generator_is_pure_and_deterministic` (стр. 1153–1159);
  - `test_inv_vis46_detector_impure_generator_is_caught` (стр. 1162–1173);
  - slow: `test_inv_vis15_vis46_slow_report_rebuild_is_byte_identical` (стр. 1417–1434);
  - функции: `fingerprint_of` (стр. 130–132), `report_json` (стр. 585–586),
    `fingerprint_problems` (стр. 699–705), `generator_purity_problems` (стр. 801–850).
- Статус: **PASS**.
- Факты:
  - независимый пересчёт sha256 канонической сериализации sha256 фигур/кадров из 24 манифестов дал
    `be6a86e0695ba4767f3dea8f47b072b708baf9fcba7e8a45bea5b34b23ac210b` = `fingerprint` отчёта (совпадение);
  - два прогона генератора в slow-тесте дают байт-равный JSON (`text_first == text_second`), затем
    `write_report` записывает артефакт; после slow-прогона артефакт не изменился (git status чист по нему);
  - `report_json` — `json.dumps(..., ensure_ascii=False, indent=2, sort_keys=True) + '\n'`; `manifest_paths`
    идёт `sorted(FIG.glob(...))`, `load_notebooks` — `sorted(COURSE.glob(...))`, `analyze_lesson` обходит
    `static_tokens` через `sorted(...)`; импорты времени/случайности отсутствуют.
- Детекторы: подменённый `fingerprint` (`'0'*64`) → STALE-нарушение; изменение `light_sha256` в копии первого
  манифеста → `fingerprint_of(fake) != expected`; при этом реальные манифесты не мутируются; мутанты
  `import time`, `os.urandom`, `import datetime`, `glob` без `sorted`, `sort_keys=False` → нарушения;
  текущий исходник даёт `[]`.
- Лог: slow-блок `25 passed, 20 deselected in 26.49s` (пересборка 13.90 s); fast — PASSED.

### VIS-47: конфиг — единственный источник порогов/исключений; литерал порога ловится
- Тесты (`tests/test_VIZ_figures.py`):
  - `test_inv_vis47_config_is_single_source_and_valid` (стр. 1176–1183);
  - `test_inv_vis47_config_drives_detectors` (стр. 1186–1225);
  - `test_inv_vis47_detector_threshold_literal_in_test_source_caught` (стр. 1228–1239);
  - функции: `config_problems` (стр. 708–763), `threshold_literal_problems` (стр. 781–791),
    `kegel_config_problems` (стр. 228–241).
- Статус: **PASS**.
- Факты:
  - `tests/viz-figures-config.json`: `schema` 1, `aspect_targets` [3.0, 2.0, 1.8, 1.0], `aspect_tolerance` 0.1,
    `dup_jaccard_threshold` 0.5, `dup_b2_jaccard_threshold` 0.3, `dup_b2_window_cells` 6,
    `allowed_extra_colors` `[]`, `kegel_min_px` 13, `kegel_column_px` 900, `paragraph_min_chars` 40,
    `paragraph_signal` (15 паттернов, включая «что показывает вывод»), `paragraph_exceptions` 49 записей
    `{slug, cell, reason}`;
  - `allowed_extra_colors` пуст (проверено и тестом, и отдельно);
  - AST-детектор `threshold_literal_problems` ищет в исходнике теста числовые константы, совпадающие по
    **типу и значению** с любым порогом/целью из конфига (порог как литерал — дефект); на текущем файле
    `[]`, на добавленном литерале каждого порога (в тесте перебираются все 7 скаляров + 4 цели) — нарушение;
  - подмена `aspect_tolerance` 0.1→0.01, `aspect_targets`→[10.0], `dup_jaccard_threshold`→0.9,
    `allowed_extra_colors`→['#123456'], `paragraph_min_chars`→5, `paragraph_signal`→['просто'],
    `kegel_min_px`+1, `kegel_column_px`×2 — каждый меняет вердикт соответствующего детектора;
  - `kegel_config_problems` пробует синтетический SVG на правиле VIS-6: порог 13 px при колонке 900 px
    проходит, 12.99 px — нарушение; подмена любого из двух конфигов краснит (связь с VIS-6 без дублирования).
- Детектор: `kegel_min_px`/`kegel_column_px` в конфиге не совпадают с правилом VIS-6 → нарушение; порог,
  зашитый в код, ловится AST; текущий исходник — `[]`.
- Лог: fast-прогон (a) — все VIS-47 PASSED (`20 passed` по файлу в отдельном прогоне).

### VIS-48: slow-разбор только `@pytest.mark.slow`; быстрый набор SVG не читает и не тяжелеет
- Тесты (`tests/test_VIZ_figures.py`):
  - `test_inv_vis48_slow_markers_cover_svg_analysis_and_fast_set_does_not_read_svg` (стр. 1242–1255);
  - `test_inv_vis48_detector_fast_test_calling_slow_analyzer_caught` (стр. 1258–1267);
  - функция `vis48_problems` (стр. 879–927).
- Статус: **PASS**.
- Факты (AST):
  - SVG-читающая функция — `analyze_lesson` (в ней `read_text` и литерал `'.svg'`); она и `build_report`
    вызываются только из двух `@pytest.mark.slow` функций; параметризованных slow-тестов по
    `MANIFEST_SLUGS` ровно **1** (24 слага), пересборка — второй slow-тест;
  - в быстром наборе ни один тест транзитивно не достигает `analyze_lesson`/`build_report`; код уровня модуля
    их не вызывает; быстрые тесты читают только `manifest.json`, конфиг, базу, отчёт, исходник и git
    (VIS-49); `load_report` читает JSON отчёта, не SVG;
  - счётчики тестов: 22 `def`-функции = 20 быстрых + 2 slow-функции; в pytest — **20 быстрых** и
    **25 slow** (24 параметризованных + пересборка);
  - замер (Docker, после закрывающего коммита): быстрый набор файла VIS-05 —
    `20 passed, 25 deselected in 3.77s` (стенка 4.93 s; самый долгий — git-границы 0.69 s), т.е. вклад
    ~3.8 s ≤ ~5 s и **без чтения SVG**; до VIS-05 этих тестов в быстром наборе не было (вклад 0). Slow-блок
    (25 тестов, читает все 1240 SVG) — `25 passed, 20 deselected in 26.49s` (стенка 27.78 s; пересборка
    13.90 s, самые долгие слаги 0.9–1.4 s), т.е. тяжёлый разбор вне быстрого набора.
- Детектор: добавленный быстрый тест с `build_report()` → нарушение; снятый `@pytest.mark.slow` с
  параметризованного slow-теста → нарушение (он становится быстрым и через `analyze_lesson` читает SVG);
  текущий исходник — `[]`.
- Лог: `vis05-fast.log` (`20 passed, 25 deselected in 3.77s`), `vis05-b.log` (slow, `25 passed`).

### VIS-49: границы диффа задачи; «Не входит» не тронуто; конец заморожен
- Тесты (`tests/test_VIZ_figures.py`):
  - `test_inv_vis49_boundary_task_diff_within_allowed_and_no_forbidden` (стр. 1270–1290);
  - `test_inv_vis49_boundary_detectors_lists` (стр. 1293–1315);
  - `test_inv_vis49_boundary_detector_synthetic_history` (стр. 1338–1355);
  - `test_inv_vis49_boundary_closing_commit_freezes_end` (стр. 1358–1374);
  - `test_inv_vis49_boundary_inherited_spec_commit_accounted` (стр. 1377–1386);
  - константы: `BASE = '7f33c07'` (стр. 932), `START = '08c8f59'` (стр. 933),
    `INHERITED_PATHS` (стр. 934–937, 6 путей), `ALLOWED_RX` (стр. 938–948), `FORBIDDEN_RX` (стр. 949–956);
    функции `_closing_commit` (стр. 981–987), `_task_paths` (стр. 990–992), `outside_allowed`/`in_forbidden`
    (стр. 995–1000).
- Статус: **PASS**.
- Факты (git):
  - `git diff --name-only 7f33c07 08c8f59` — ровно 6 путей = `INHERITED_PATHS`:
    `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`, `reviews/visual-style/env45-retint.md`, `specs/VIS-05.md`,
    `tests/test_ENV01.py`, `tests/test_VIS02b.py` (унаследованные коммитом спеки/закрытия VIS-02b; изменений
    реализации VIS-05 в них нет: в `test_VIS02b.py` — правка комментария/докстринга из коммита спеки);
  - дифф задачи `git diff --name-only 08c8f59 cdd2e89` — 7 путей, все ⊆ «Разрешённых путей»:
    `reports/coder-VIS-05.md`, `reports/viz-figures.json`, `tests/README.md`,
    `tests/fixtures/viz-figures-baseline.json`, `tests/test_ENV01.py`, `tests/test_VIZ_figures.py`,
    `tests/viz-figures-config.json`; `outside_allowed` = `[]`, `in_forbidden` = `[]`;
  - полный дифф `7f33c07..cdd2e89` = унаследованные `BASE..START` ∪ задача (проверено равенством множеств);
  - «Не входит» не тронуто: ноутбуков — 0, `figures/**` — 0, `env/**` — 0, `design/**` — 0, `site/**` — 0,
    `docs/decisions/**` — 0, `tests/test_VIS01.py` — 0, `tests/test_VIS02b.py` в диффе задачи — 0 (только
    унаследованный), `IMPROVEMENT-BACKLOG.md`/`docs/PROGRESS.md` в диффе задачи — 0 (только унаследованные);
  - закрывающий коммит: первый после `START`, добавивший `tests/test_VIZ_figures.py` → `cdd2e89`; правки
    тестера после него (этот отчёт и +8 строк в тесте) в замороженный дифф `START..cdd2e89` не входят;
    детектор заморозки на синтетике подтверждает: правка после закрывающего коммита не входит в дифф, мутант
    внутри диапазона (`figures/palette.py`) ловится; синтетический учёт унаследованных путей: `BASE..START`
    не входит в дифф задачи, полный дифф = inherited ∪ task.
- Код (ключевое, стр. 1278–1282):
  ```python
  assert set(inherited) == set(INHERITED_PATHS), sorted(set(inherited) ^ set(INHERITED_PATHS))
  assert set(full) == set(inherited) | set(task), sorted(set(full) ^ (set(inherited) | set(task)))
  beyond = [p for p in full if p not in set(inherited)]
  assert outside_allowed(beyond) == [], f'вне разрешённых путей: {outside_allowed(beyond)}'
  assert in_forbidden(beyond) == [], f'пути из «Не входит»: {in_forbidden(beyond)}'
  ```
- Детектор списков: разрешённые пути (включая будущие `reports/tester-VIS-05.md`, `reviewer-VIS-05.md`,
  `cycles/VIS-05-*.json`) проходят; `README.md` вне списка → `outside_allowed`; ноутбук, `figures/**`,
  `env/**`, `design/**`, `site/**`, `docs/decisions/**`, `tests/test_VIS01.py`, `tests/test_VIS02b.py`,
  `tests/exec_helpers.py`, backlog/PROGRESS → `in_forbidden`.
- Лог: fast-прогон (a) — все VIS-49 PASSED; 4 синтетических git-теста зелёные (git в образе есть).

### VIS-6 (переиспользование, без второго красного теста)
- В `tests/test_VIZ_figures.py` отдельного корпусного теста кегля нет: `kegel_violation` (стр. 222–225)
  вызывает `tests/test_VIS02b.py::vis6_problems` (правило `max font-size × 900 / viewBox_width ≥ 13` +
  `font-family` Inter), в отчёт идёт счёт `font-size`/`viewBox` нарушений; `font-family` остаётся критерием
  VIS-6. `kegel_config_problems` (стр. 228–241) сверяет пороги конфига с действующим правилом VIS-6 на
  синтетике; подмена `kegel_min_px`/`kegel_column_px` краснит (VIS-47).
- Факт: `violations.kegel` = 0/0 (независимый пересчёт по светлым SVG: 0/0), VIS-6 в прогоне (a) зелёный
  (`test_VIS02b.py` 65 passed суммарно, 1 skip docker-id). Второй красный тест не добавлен — критерий 3
  спеки выполнен.

## Независимый пересчёт (нативно, без импорта теста)

Скрипт `%TEMP%\vis05-verify.py` (stdlib) читает 24 манифеста, `design/tokens.json`, все светлые/тёмные SVG и
считает по спеке Т.3–Т.5 заново:
- totals: 206/200/6/33/396/24/1240/23 — совпали с отчётом;
- `fingerprint`: `be6a86e0…ac210b` — совпал с отчётом;
- токенов в `design/tokens.json` — **44**; `allowed_extra_colors` = `[]`;
- «чужие» цвета (light ∪ dark, хроматические вне токенов): static **76**, interact **126** — совпали;
  ручная выборка: `l01/sMhHp7OSHyG4-light.svg` и `-dark.svg` — `#1f77b4,#2ca02c,#ff7f0e` (seaborn-deep);
  `l02/c15` — `#27ae60,#2980b9,#e67e22,#f39c12` (flat-UI); `l01/rWVQEMQKDMKY-1` — `#4169e1,#ff0000`
  (light ∪ dark даёт объединение; ахроматика вроде `#808080` не учитывается);
- aspect вне D3 ±0.1: static **151**, interact **339** — совпали; выборка: `l01/nXpHz8_18cXK` = 1.4866,
  `l01/-9v9yTeR8pvy-2` = 2.8746, `l01/sMhHp7OSHyG4` = 2.7534 (все вне {3.0, 2.0, 1.8, 1.0} ± 0.1);
- дубли методом A (Жаккард ≥ 0.5, токены `<text>` буквы ≥ 3): **13** — совпали; пары: l02 `c40` 1.0;
  l04 `c16` 1.0, `c37` 1.0, `c75` 1.0; l08 `gen069` 0.5; l11 `gen011` 0.6429; l12 `gen015`/`gen022`/`gen042`/
  `gen052` 1.0; l15 `gen012`/`gen030` 1.0; l16 `gen046` 1.0. l01 `c46` — J = 0.2727 (не дубль);
- B2 — только `diagnostics` (6 из 9 выше порога 0.3), в `violations`/храповин не входит (тестер закрепил
  проверкой «ровно 5 ключей»);
- абзац: 238 кандидатов, 49 исключений (все с причинами), проверено 189 → **0** нарушений;
- кегль: 0/0 (тем же правилом VIS-6; случаев без viewBox/font-size нет).

## Прогоны

Утечки `python -m http.server 8010` перед прогонами проверены (`Get-CimInstance Win32_Process`, фильтр по
CommandLine, исключая свой PID и оболочки): не обнаружено; процессы на 8765 не трогались.

### (a) Целевой быстрый набор, Docker, дерево с правками тестера
Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIZ_figures.py tests/test_ENV01.py tests/test_VIS02b.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis05-a.log`; дословные последние строки:
```
SKIPPED [1] tests/test_VIS02b.py:657: build.py --verify сверяет id docker-образа (нужен docker)
65 passed, 1 skipped, 25 deselected in 231.15s (0:03:51)
```
(25 deselected — slow-тесты VIS-05: 24 параметризованных по слагам + пересборка. До правок тестера тот же
набор дал `65 passed, 1 skipped, 25 deselected in 229.53s (0:03:49)` — правка +8 строк счёт не изменила.)

### (b) Slow-блок целиком, Docker
Решение: весь блок 25 тестов идёт ~27 с (<< 15 мин), поэтому прогнан блоком. Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIZ_figures.py -q -m slow -p no:cacheprovider -rfEs --durations=5
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis05-b.log`; дословные последние строки:
```
============================= slowest 5 durations ==============================
13.90s call     tests/test_VIZ_figures.py::test_inv_vis15_vis46_slow_report_rebuild_is_byte_identical
1.36s call     tests/test_VIZ_figures.py::test_inv_vis15_slow_lesson_analysis_matches_report[l12]
1.21s call     tests/test_VIZ_figures.py::test_inv_vis15_slow_lesson_analysis_matches_report[l05]
0.94s call     tests/test_VIZ_figures.py::test_inv_vis15_slow_lesson_analysis_matches_report[l04]
0.92s call     tests/test_VIZ_figures.py::test_inv_vis15_slow_lesson_analysis_matches_report[l01]
25 passed, 20 deselected in 26.49s
```
Стенка по `Stopwatch`: 27.78 s. Итог: **25 из 25 прошли**, 20 быстрых deselected; артефакт не изменился.
Самые долгие слаги — l12 1.36 s, l05 1.21 s, l04 0.94 s, l01 0.92 s; `p5` (без фигур) проверяет только
отсутствие в `lessons`; пересборка отчёта 13.90 s.

### Быстрый набор VIS-05 отдельно (замер вклада), Docker
Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIZ_figures.py -q -m "not slow" -p no:cacheprovider --durations=5
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis05-fast.log`; дословно:
```
20 passed, 25 deselected in 3.77s
```
Стенка 4.93 s; самый долгий тест — `test_inv_vis49_boundary_task_diff_within_allowed_and_no_forbidden`
0.69 s. До VIS-05 тестов в быстром наборе не было (вклад 0); после — ~3.8 s, рост ≤ ~5 s, SVG не читаются.

### (c) После коммита тестера, чистое дерево
Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIZ_figures.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis05-c.log`; дословная последняя строка:
```
45 passed, 25 deselected in 88.81s (0:01:28)
```
Дерево чистое (`git status` пуст), один коммит тестера; правки после закрывающего коммита `cdd2e89` в
замороженный дифф VIS-49 не входят — закрывающий коммит остаётся `cdd2e89`. (После прогона (c) в этом
отчёте поправлена только формулировка замеров slow-слагов; тест-код и артефакт не менялись.)

## Расхождения с кодером / спекой

1. **«238 проверяемых ячеек» в отчёте кодера.** Фактически 238 — это все кандидаты (code-ячейки с
   графическим выводом/регистрацией); после 49 исключений проверяется 189 ячеек. Формулировка кодера
   неточна, инвариант не нарушен: 0 нарушений и на 189 проверяемых, и в отчёте `missing_paragraph` 0.
2. **Кегль: `kegel_violation` считает только `font-size`/`viewBox`-нарушения VIS-6, не `font-family`.**
   Спека Т.2 явно переиспользует правило `13 × viewBox_width/900`, `font-family` — авторитетный критерий
   VIS-6 (`test_VIS02b.py`); в корпусе `font-family` нарушений 0, VIS-6 зелёный. Не дыра VIS-05.
3. **Исключения абзаца:** 25 из 49 (часть `interact[]`/plotly) прошли бы эвристику и без исключения, но
   список категорийный по Т.6; 6 не-category исключений (иллюстрации/схемы) все обоснованы (следующий
   markdown — заголовок). Каждое исключение — с `slug`, `cell`, `reason`; список не «все подряд» и не
   подогнан под прогон.
4. **База границ / `INHERITED_PATHS`.** Спека называет «67da2a9/7f33c07» и коммит спеки; приняты
   `BASE = 7f33c07`, `START = 08c8f59`, унаследованные `BASE..START` = 6 путей (включая `tests/test_VIS02b.py`
   — правка комментария/докстринга в коммите спеки, `tests/test_ENV01.py` — строка `specs/VIS-05.md`,
   `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`, `reviews/visual-style/env45-retint.md`, `specs/VIS-05.md`).
   Тест считает диффом задачи `START..<закрывающий>` и требует равенства `INHERITED_PATHS`; это не
   ослабление (унаследованное заморожено и проверяется равенством), аналогично VIS-44 в `test_VIS02b.py`.
5. **Расширение схемы отчёта** (`diagnostics` с B2, разбивки `kegel_static`/`kegel_interact`,
   `foreign_color_interact`, `aspect_non_d3_interact`, `interact_svg_pairs`, `missing_paragraph_cells`,
   `foreign_colors`) — сверх примера Т.1, но обязательные ключи Т.1 на месте; B2 в `violations` не входит
   (тестер закрепил проверкой ровно 5 ключей). Не нарушение.
6. **Тестер усилил тесты** (`+8` строк): проверка «в `violations` ровно `CRITERIA`» и детектор пропущенной
   фигуры в разделе занятия. Инварианты не ослаблялись, числа/база не менялись. `tests/README.md`,
   `tests/test_ENV01.py`, конфиг, фикстура, `reports/viz-figures.json` тестером не правились.
7. **Время быстрого набора.** После закрывающего коммита быстрый набор `tests/test_VIZ_figures.py` —
   3.77 s в Docker (стенка 4.93 s), в пределах ~5 s; до коммита кодера (рабочее дерево) git-границы на
   смонтированном volume были дороже — это устранено переходом к диффу коммитов после закрывающего коммита.

## Изменения тестера

| Файл | Изменение |
|---|---|
| `tests/test_VIZ_figures.py` | +8 строк: `test_inv_vis15_lesson_sums_match_aggregates` — `set(report['violations']) == set(CRITERIA)`; `test_inv_vis15_detector_report_mutations_caught` — мутант `lessons[slug].static_figures -= 1` → `lesson_sum_problems` ловит |
| `reports/tester-VIS-05.md` | этот отчёт |

`tests/README.md` не менялся (описание VIS-05 уже добавлено кодером и сверено с командами/порогами).
Реализация (`figures/**`), ноутбуки, `env/**`, `design/**`, `site/**`, ADR, `tests/test_ENV01.py`,
`tests/test_VIS01.py`, `tests/test_VIS02b.py`, `tests/viz-figures-config.json`,
`tests/fixtures/viz-figures-baseline.json`, `reports/viz-figures.json` (перегенерирован slow-прогоном
без изменений), бэклог и `docs/PROGRESS.md` — не правились.

## Итог

**ALL_PASS.** VIS-15, VIS-16, VIS-46, VIS-47, VIS-48, VIS-49 — PASS (fast-тесты, детекторы, slow-прогон,
независимый пересчёт). Отчёт `reports/viz-figures.json` покрывает 23 занятия, totals 206/1240, violations
0/0, 76/126, 151/339, 13, 0; база VIS-16 равна отчёту 1:1; fingerprint свеж; быстрый набор `65 passed,
1 skipped, 25 deselected in 231.15s`; slow `25 passed, 20 deselected in 26.49s`; быстрый набор VIS-05
`20 passed, 25 deselected in 3.77s`; границы диффа задачи соблюдены. Провалов нет.
