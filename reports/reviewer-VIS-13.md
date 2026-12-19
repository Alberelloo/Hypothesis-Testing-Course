# Отчёт ревьюера — VIS-13: ре-бейзлайн стражей ENV-58 и VIS-09c после VIS-08a (без ослабления)

**Задача:** VIS-13 (спека `specs/VIS-13.md`, Т.1–Т.6 + уточнение формана; инварианты VIS-105…VIS-108).
**Роль:** ревьюер (`reviewer-vis13`) · **Ветка:** `autonomous-merged` · **HEAD на приёмке:** `9650691`
(тестер; круг 1 — `b2af1ff`, круг 2 — `7ca095c`) · **База границ:** `1953ff6` (коммит спеки) · **Дата:** 2026-12-19.
**Окружение:** Docker `course-tests:latest` — регресс-блок; нативно `.venv-tests\Scripts\python.exe` — sha256/JSON/сканы,
сборка сайта и токены (не одновременно с Docker). Ничего не устанавливалось, корпус и фигуры не перевыгонялись.

## Вердикт

**PASS.** Реализация соответствует спеке (Т.1–Т.6), «не ослаблено» выполнено (ENV-178 — ужесточение до ∅ base64;
sha/totals — точные `==`; детекторы сохранены и усилены), границы не нарушены, регресс зелёный.

## Проверки по инвариантам (критерий → доказательство → статус)

### VIS-105 — ENV-58 зелёный по факту (без ослабления) — PASS

- **base64 в markdown л02 = 0.** Независимый скан `lecture.ipynb`: `data:image/…;base64` в markdown-ячейках — **0**
  вхождений. `tests/test_ENV58.py` `ILLUSTRATIONS == {}` (было 2 base64-исключения → пусто: **ужесточение**, не заглушка);
  `base64_image_errors(nb) == []`. ✅
- **Иллюстрации — файлы `assets/`.** Файлы `…/02. …/assets/l02_evidence_pyramid.png` и `…/assets/l02_pregnancy_test.jpeg`
  существуют; ссылки в ячейках `#6` (без id) и `EKCHvEqVdW_c` — на месте (скан ноутбука). `ILLUSTRATION_FILES` содержит
  ровно эти 2 файла; GIF-кадры `l02_power_n.png`/`l02_peeking.png` **вне** ENV-178 (их держит VIS-92 в `test_VIS08a.py:468`
  `GIF_STEMS`, подтверждено grep). ✅
- **`C100_SHA256` = sha файлов.** `sha256(figures/l02/c100-light.svg)` = `89fc273c3e4e0f27b67c1db99811313735ade58330e75e33464f85bfbec79966`,
  `c100-dark.svg` = `74a56d5ea20219904f7c8227c92169cd8595e8be5d0e9e112805e06494c0f8dd` — совпадают с `C100_SHA256`
  (`test_ENV58.py:85-86`), `C100_LIGHT/DARK` (`test_VIS09c.py:80-81`) и записью `c100` манифеста `figures/l02/manifest.json`. ✅
- **`OLD_CELLS` 13 / 16 пар.** `test_ENV58.py:81-82` — 13 ячеек, без `c41/c77/c101`, с `c76/c100`; `test_inv_58_2` —
  `OLD_CELLS <= by_cell`, `sum(...) == 16`, `by_cell["c100"]`, `not list(FIG.glob("c101-*.svg"))`. Манифест l02 содержит
  `c76`/`c100`, не содержит `c41/c77/c101` (независимая проверка). Файлы `c101-*.svg` удалены (`.exists() == False`). ✅
- **Детектор возврата base64 — красный.** `test_inv_178_detector_returned_picture_is_red` и
  `test_vis105_detector_base64_return_is_red` вставляют base64 в любую markdown-ячейку л02 → красный; кейсы
  «удаление/переименование файла иллюстрации» — красные. ✅
- **Сверка со спекой ENV-58.** `specs/ENV-58.md:36` «в base64/`assets/` — только иллюстрации и GIF»; `:45` детектор
  «новая `![](data:image/png;base64,…)` в markdown л02 → красный» — оба требования сохранены/ужесточены. ✅

### VIS-106 — VIS-09c зелёный по факту (VIS-79/82; VIS-80/83/99 не тронуты) — PASS

- **`C100_*` = sha файлов.** Подтверждено независимо (см. VIS-105); `C101_LIGHT/DARK` отсутствуют
  (`not hasattr(vis, 'C101_*')` в тесте). ✅
- **Totals.** `reports/viz-figures.json` `totals` = `{static_figures: 203, interact_sets: 35, lessons_with_figures: 23,
  svg_files: 1244}`; `l02.static_figures == 18` (и `static_svg == 18`, `interact_sets == 2`) — совпадает с
  `REPORT_TOTALS`/`== 18` в `test_VIS09c.py`. ✅
- **VIS-82 → `c100`.** Кортеж `('c15', 'c18', 'c100')` (`test_VIS09c.py:1094`); в VIS-82 нет `c101`. ✅
- **VIS-79 refs/детектор `c100`.** `refs = {'l02': {'c100': (C100_LIGHT, C100_DARK)}}`; детектор
  `cell = 'c100' if slug == 'l02' else 'gen026'`. ✅
- **`GEN026_*`/`TOOL_SHA`/`_task_paths`/заморозка не тронуты.** Дифф `test_VIS09c.py` (`1953ff6..HEAD`) меняет только
  VIS-79/VIS-82 (sha C100, totals, refs, static_figures, детектор, кортеж), докстринги и комментарий `115 520 c41→c40`
  (числа `KEY_NUMBERS` не менялись). `GEN026_LIGHT/DARK`, `TOOL_SHA`, `ROUND2_CLOSING='cd77f9e'`, `_task_paths` — без
  изменений. ✅
- **VIS-80/83/99 не ослаблены.** `test_vis106_vis80_vis83_not_weakened` и `test_vis106_vis99_not_weakened` сравнивают
  исходники функций относительно `1953ff6` (побайтно для VIS-80/83/99 и детекторов); мутант `== 39` → `>= 0` ловится.
  `test_VIS08a.py` в диффе VIS-13 отсутствует. ✅
- **Дыра закрыта тестером.** `test_vis106_detector_vis79_guard_catches_totals_substitution` вызывает **настоящую**
  `test_inv_vis79_figures_rebuilt_bytes_unchanged` с `REPORT_PATH` на копию отчёта: подмена `totals.static_figures`,
  `totals.svg_files`, `l02.static_figures` (±1) и `l02.interact_sets` → `AssertionError`; исходный отчёт — зелёный. ✅

### VIS-107 — границы VIS-13 — PASS

- **Дифф ⊆ разрешённых.** `git diff --name-status --no-renames 1953ff6..7ca095c` — 23 пути; `1953ff6..HEAD` — 24 пути
  (+`reports/tester-VIS-13.md`). Все пути — в «Разрешённых путях» спеки (Т.1–Т.6): 16 `D` сирот `figures/l02|l04`,
  `specs/VIS-13.md`, `reports/coder|tester-VIS-13.md`, `tests/README.md`, `tests/test_ENV01.py`, `tests/test_ENV58.py`,
  `tests/test_VIS09c.py`, `tests/test_VIS13.py`. ✅
- **`figures/**` — только 16 удалений.** В диффе `figures/**` только `D` (16 файлов = `ORPHAN_FILES`); `A`/`M` — нет.
  Ровно перечисленные: `l02/{c41,c77,c101}-{light,dark}.svg` (6) и
  `l04/{TUvTnG90daBO,c35,c51,c78,wpgH-4J28ndK}-{light,dark}.svg` (10). ✅
- **Closing = последний коммит, меняющий `tests/test_VIS13.py`.** `9650691` (тестер); subject начинается с `VIS-13:`. ✅
- **Детекторы.** `test_vis107_detector_lists` (запрещённые пути ловятся; `D` 16 сирот — ок, `A`/`M` — красные) и
  `test_vis107_detector_synthetic_history` (правка после closing не входит; запрещённый путь внутри задачи ловится;
  удаление сироты — ок, добавление — красное). ✅

### VIS-108 — 0 сирот в `figures/<slug>/` — PASS

- **24 каталога, 0 сирот.** Независимый рекурсивный скан `figures/`: 24 каталога (`l01…l17` = 17, `p1…p7` = 7),
  1677 файлов (со служебными `manifest.json`/`numbers.md`/`run-outputs.json`), **0** файлов вне манифестов (учитывались
  пары `figures[].light/dark`, кадры/ref `interact[].frames[].files.{light,dark}` и `plotly`). ✅
- **Детекторы.** `test_vis108_detector_orphan_in_copy_is_red`: копия 24 манифестов — зелёная; сирота в корне (`c999-light.svg`)
  и в `interact/` (`interact/orphan-frame-light.png`) — красные ровно одной ошибкой; копия без `l02/manifest.json` — красная. ✅

### Границы / не тронуто — PASS

`env/**`, ноутбуки (`lecture|practice.ipynb`), манифесты `figures/*/manifest.json`, `reports/viz-figures.json`,
`preview.html`, ADR (`docs/decisions/`), `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`, `test_VIS08a.py`,
`test_AI_core_untouched.py`, `test_V1.py`, `test_VIZ_figures.py`, `test_VIS06.py`, `test_VIS09b.py`, `test_VIS01.py`,
`test_VIS02b.py`, `test_VIS03.py`, `test_VIS04.py`, `test_VIS07.py`, `env/`, `design/`, `course_viz/`, `site/` — **не в
диффе** `1953ff6..HEAD`. `specs/VIS-13.md` — только уточнение формана (Т.6, круг 2) — в разрешённых путях. ✅

## Регресс

| Что | Команда | Результат (дословно) |
|---|---|---|
| Утечки `http.server 8010` | `Get-CimInstance Win32_Process` | только два `http.server 8765` (PID 24832/24720) — не трогались; 8010 — пусто |
| Регресс-блок (Docker) | `docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_ENV58.py tests/test_VIS09c.py tests/test_VIS13.py tests/test_ENV01.py tests/test_VIS08a.py tests/test_VIS09b.py tests/test_AI_core_untouched.py tests/test_VIS01.py -q -m "not slow" -p no:cacheprovider -rfEs` | `SKIPPED [1] tests/test_VIS08a.py:720: build.py --verify требует docker-образа` / `SKIPPED [6] tests/test_VIS09b.py:1617: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена` / `241 passed, 7 skipped in 1409.55s (0:23:29)` / exit=0 |
| Сборка сайта (нативно, после Docker) | `$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe site\build_site.py` | `lessons: 24` / `playbook pages: 5` / `bank pages: 9` / `env: lessons 24, slides 513` / rc=0 |
| Токены (нативно) | `.venv-tests\Scripts\python.exe design\build_tokens.py --check` | `design/tokens.json: OK` / rc=0 |

6 целевых тестов критерия приёмки 1 — PASSED в составе блока (`test_inv_178_*`, `test_inv_58_2_*` из `test_ENV58.py`;
`test_inv_vis79_*`, `test_inv_79_detector_*`, `test_inv_vis82_*` из `test_VIS09c.py`). ENV-181: в `tests/test_VIS13.py`
нет литерала `slides <число>`, `site/build_site.py` не импортируется и не исполняется (упоминания — только в докстринге и
списке запрещённых путей). `test_ENV01E_diff_within_whitelist` — PASSED (пути VIS-13 покрыты `ALLOWED_RX`;
`^figures/` уже в белом списке — отдельные строки для удалений не нужны, Т.6).

## Замечания (не блокеры)

1. **Иллюстрации `assets/` проверяются по присутствию и ссылке, без sha-pin** («без sha-payload» — требование спеки Т.1).
   Молчаливая подмена содержимого `l02_evidence_pyramid.png`/`l02_pregnancy_test.jpeg` ENV-178 не ловит. Это соответствует
   спеке (сознательное решение), но контент двух файлов ничем не закреплён — стоит помнить при будущих задачах ENV-трека.
2. **Спека: «24 `figures/lNN/`» (VIS-108).** Фактически каталогов `lNN` 17, с семинарами `p1…p7` — 24 занятия. Реализация
   проверяет 24 каталога `figures/<slug>/` (`l\d{2}|p\d`) — число 24 сходится, проверка **шире** формулировки, не уже.
3. **Спека Т.4: «+4 строки `ALLOWED_RX`».** Фактически добавлено 3 новые регулярки (строка `^specs/VIS-13\.md$` уже была
   в `1953ff6`, дубль не создан). Состав блока — все 4 пути спеки; не ослабление, расхождение формулировки.
4. **Тестер усилил тесты** (+1 `test_vis106_detector_vis79_guard_catches_totals_substitution`, усиление
   `test_vis105_detector_missing_or_renamed_illustration_is_red` прямой проверкой `env58.illustration_file_errors`).
   Итог `tests/test_VIS13.py` — 13 функций-теста. Ужесточение, не ослабление; в границах задачи (правки теста контроля).

## Итог

Все четыре инварианта (VIS-105…VIS-108) — PASS с независимой сверкой фактов на диске и зелёным регрессом; критерии
приёмки 1–5 выполнены. Ни одна проверка не ослаблена: ENV-178 ужесточён (перечень base64 → ∅, детектор возврата красный),
sha/totals — точные равенства, детекторы подмены sha/totals/static/отката VIS-82/сирот — красные, границы и «не тронуто»
соблюдены. **Вердикт: PASS.**
