# Тест-отчёт VIS-13

**Задача:** VIS-13 (ре-бейзлайн стражей ENV-58 и VIS-09c после VIS-08a без ослабления; инварианты VIS-105…VIS-108) ·
**Спека:** `specs/VIS-13.md` (Т.1–Т.6 + уточнение формана) · **Роль:** тестер (`tester-vis13`) · **Ветка:** `autonomous-merged` ·
**HEAD кодера:** `7ca095c` (круг 2; круг 1 — `b2af1ff`) · **База границ:** `1953ff6` (коммит спеки) · **Дата:** 2026-12-19.
**Окружение:** Docker `course-tests:latest` — все pytest-прогоны; нативно `.venv-tests\Scripts\python.exe` — только
вспомогательные проверки без pytest (прямой вызов функций `test_VIS13`/`test_ENV58`/`test_VIS09c`, AST/JSON/sha256/git,
сборка сайта и токены). Ничего не устанавливалось, `--basetemp` не задавался, корпус и фигуры не перевыгонялись.

## Сводка

- **Инварианты VIS-105, VIS-106, VIS-107, VIS-108 — все PASS. Итог: ALL_PASS.**
- `tests/test_VIS13.py`: **13 функций-теста** (у кодера было 12; тестер добавил 1 —
  `test_vis106_detector_vis79_guard_catches_totals_substitution`, и усилил детектор VIS-105 прямой проверкой
  `illustration_file_errors` ENV-58). В прогонах (a)/(b) — все зелёные.
- Вспомогательный нативный прогон всех 13 функций `test_VIS13` — `failed 0 of 13`; мутанты ожиданий и
  ослабленных стражей — красные (список ниже).
- 6 целевых тестов критерия 1 — PASSED в Docker-прогоне (a).
- Независимо подтверждено (нативно):
  - sha256 `figures/l02/c100-light.svg` = `89fc273c3e4e0f27b67c1db99811313735ade58330e75e33464f85bfbec79966`,
    `c100-dark.svg` = `74a56d5ea20219904f7c8227c92169cd8595e8be5d0e9e112805e06494c0f8dd` — совпадают с записью
    `c100` `figures/l02/manifest.json`, `C100_SHA256` (`test_ENV58.py`), `C100_LIGHT`/`C100_DARK` (`test_VIS09c.py`);
  - `reports/viz-figures.json`: `totals` = `{'interact_frames_svg': 400, 'interact_ref_svg': 25, 'interact_sets': 35,
    'lessons_with_figures': 23, 'static_figures': 203, 'static_png_heavy': 6, 'static_svg': 197, 'svg_files': 1244}`;
    `lessons.l02`: `static_figures == 18`, `static_svg == 18`, `interact_sets == 2`;
  - markdown л02: `data:image/…;base64` — **0** вхождений; иллюстрации — файлы `assets/l02_evidence_pyramid.png`
    (ячейка `#6` без id) и `assets/l02_pregnancy_test.jpeg` (`EKCHvEqVdW_c`) — файлы существуют и упомянуты в своих
    ячейках; `base64_image_errors(nb) == []`, `illustration_file_errors(nb) == []`;
  - `test_ENV58.py`: `OLD_CELLS` — 13 ячеек (`2GdBVwDU2DAP`, `Cqjv9hNrZXpa`, `E2tV7JY0ibGs`, `JNAjYPDtFpqr`,
    `b14-plot`, `c100`, `c15`, `c18`, `c76`, `ccHNAKI-eeR2`, `iGIwYXzdEJtL`, `uDE0R3oOeeMP`, `wSztvHafQ2z0`), 16 пар,
    без `c41/c77/c101`, с `c76/c100`; `C100_SHA256` == sha файлов; `not glob("c101-*.svg")`;
  - `figures/`: 24 каталога (`l01…l17`, `p1…p7`), **0 сирот** (1677 файлов с учётом служебных `manifest.json`,
    `numbers.md`, `run-outputs.json`; независимый рекурсивный скан по 24 манифестам, включая `interact/` и
    `plotly`-кадры, — 0); удалённых/сдвинутых `c41/c77/c101/TUvTnG90daBO/c35/c51/c78/wpgH-4J28ndK` в
    `figures/l02`/`figures/l04` нет;
  - `tests/test_ENV01.py`: блок VIS-13 — все 4 пути спеки (`^specs/VIS-13\.md$` унаследована из `1953ff6`; добавлены
    `^tests/test_VIS13\.py$`, `^reports/(coder|tester|reviewer)-VIS-13\.md$`, `^reports/cycles/VIS-13-.*\.json$`);
    `^specs/VIS-13\.md$` — ровно 1 вхождение;
  - ENV-181: в `tests/test_VIS13.py` нет литерала `slides <число>`; `site/build_site.py` не импортируется и не
    исполняется (упоминание — только в докстринге и в списке запрещённых путей детектора).
- Коммиты: `b2af1ff` — 6 файлов (`reports/coder-VIS-13.md`, `tests/README.md`, `tests/test_ENV01.py`,
  `tests/test_ENV58.py`, `tests/test_VIS09c.py`, `tests/test_VIS13.py`); `7ca095c` — 20 файлов (16 удалений SVG
  `figures/l02|l04` + `reports/coder-VIS-13.md`, `specs/VIS-13.md`, `tests/README.md`, `tests/test_VIS13.py`);
  `1953ff6` — учётный коммит спеки (4 файла: `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`, `specs/VIS-13.md`,
  `tests/test_ENV01.py` +3 строки). Дифф `1953ff6..7ca095c` — 23 пути, все ⊆ разрешённых спекой (уточнение Т.6);
  `figures/**` — только 16 удалений.
- Прогоны: (a) `309 passed, 10 skipped, 27 deselected in 1479.73s (0:24:39)` (`rc=0`); (b) `76 passed in 207.28s
  (0:03:27)` (`rc=0`); (c) сборка сайта `env: lessons 24, slides 513`, `build_rc=0`; токены `design/tokens.json: OK`,
  `tokens_rc=0`.

## По инвариантам

### VIS-105: ENV-58 зелёный по факту (без ослабления)

Код и факты:

- `tests/test_ENV58.py:158-171` `test_inv_178_l02_markdown_has_no_base64_images`: `base64_image_errors(nb) == []`
  (перечень `ILLUSTRATIONS = {}` — было 2 base64-исключения, стало ∅: **ужесточение**), плюс
  `illustration_file_errors(nb) == []` и прямые ссылки на оба файла в `#6`/`EKCHvEqVdW_c`.
- `tests/test_ENV58.py:121-136` `base64_image_errors`: детектор сохранён; при пустом перечне любая вставка
  `data:image/…;base64` в любой markdown-ячейке — ошибка. `tests/test_ENV58.py:174-217`
  `test_inv_178_detector_returned_picture_is_red`: возврат base64 в `BkqrvZre9LbJ`, `W_q-Fxdq-JWW` и в ячейку
  иллюстрации `EKCHvEqVdW_c` — красный; удаление jpeg и переименование ссылки — красный; нетронутая копия — зелёная.
  PASSED в (a).
- `tests/test_ENV58.py:81-82` `OLD_CELLS` 13 (без `c41`, `c77→c76`, `c101→c100`);
  `:85-86` `C100_SHA256` = sha файлов `c100-{light,dark}.svg` (сверено независимо, см. Сводку);
  `:251-256` 16 пар, `by_cell["c100"]`, `not list(FIG.glob("c101-*.svg"))`. PASSED в (a).
- GIF-кадры `assets/l02_power_n.png` / `assets/l02_peeking.png` в ENV-178 не входят: `ILLUSTRATION_FILES`
  содержит ровно 2 файла, base64-сканер л02 не сканирует растровые файлы (их держит VIS-92 в `test_VIS08a.py`).
- Сверка с `specs/ENV-58.md`: исходный инвариант ENV-178 — «множество растровых вставок markdown равно перечню;
  деректор: новая `![](data:image/png;base64,…)` в markdown л02 → красный» (стр. 43–45). После Т.5 VIS-08a
  base64 в markdown л02 = 0, осталось иллюстрации-файлы и GIF-кадры; перечень base64 сужен до ∅, детектор возврата
  base64 сохранён и красный — проверка **ужесточена**, не «заглушена».

Детекторы/мутанты `test_VIS13.py` (VIS-105):

- `test_vis105_env58_guard_matches_fact`: `base64_offenders(nb) == []`, `env58.base64_image_errors(nb) == []`,
  `env58.ILLUSTRATIONS == {}`, `illustration_problems(...) == []`, `env58.illustration_file_errors(nb) == []`,
  `manifest_rebase_problems(OLD_CELLS, C100_SHA256, manifest, FIG/"l02") == []`, `not hasattr(env58, 'C101_SHA256')`,
  `OLD_CELLS <= set(by_cell)`.
- `test_vis105_detector_base64_return_is_red`: в **каждую** markdown-ячейку л02 вставляются `![x](data:image/png;base64,…)`
  и `<img src="data:image/png;base64,…">` — оба скана (`env58.base64_image_errors` и локальный `base64_offenders`)
  возвращают ошибки; после восстановления — `[]`.
- `test_vis105_detector_missing_or_renamed_illustration_is_red` (**усилен тестером**): отсутствие файла jpeg в копии
  `assets/` и переименование ссылки в ячейке `#6` — красные и для локального `illustration_problems`, и для
  **`env58.illustration_file_errors`** (было: только локальный скан; теперь страж ENV-58 проверяется напрямую).
- Мутанты (нативно, прямой вызов функций): `env58.C100_SHA256['light']='0'*64` → AssertionError
  («C100_SHA256['light'] != sha256 файла c100-light.svg»); `OLD_CELLS` с `c41` вместо `c100` → AssertionError
  (список проблем: не в манифесте / снятый id / нет c100 / 15 пар); `env58.ILLUSTRATIONS` непустой → AssertionError;
  `env58.illustration_file_errors` заглушен в `[]` → AssertionError.

### VIS-106: VIS-09c зелёный по факту (VIS-79/VIS-82; VIS-80/83/99 не тронуты)

Код и факты:

- `tests/test_VIS09c.py:80-81` `C100_LIGHT`/`C100_DARK` = sha файлов `c100-{light,dark}.svg` (сверено независимо);
  `:84` `REPORT_TOTALS` = `{static_figures: 203, interact_sets: 35, lessons_with_figures: 23, svg_files: 1244}` ==
  `reports/viz-figures.json` totals; `:792` `l02.static_figures == 18` (interact_sets == 2), `l16` не тронут; `:757`
  refs `{'c100': (C100_LIGHT, C100_DARK)}`; `:809` детектор `cell = 'c100' if slug == 'l02' else 'gen026'`.
- `tests/test_VIS09c.py:1090/1094` VIS-82 — кортеж `('c15', 'c18', 'c100')` (было `c101`); `c101` в VIS-82 нет.
- `GEN026_LIGHT/DARK` и `TOOL_SHA` в диффе `1953ff6..7ca095c` не менялись (строки — контекст, не `+`/`-`);
  `_task_paths` VIS-09c и `ROUND2_CLOSING = 'cd77f9e'` не тронуты (дифф `test_VIS09c.py`: только VIS-79/VIS-82,
  их helper `_figure_identity_problems`, докстринги/комментарии; строки 24–39/86–88 — комментарии).
- VIS-79 и VIS-82 PASSED в (a). VIS-80/VIS-83/VIS-99: функциональный дифф относительно `1953ff6` — 0 строк
  (`test_vis106_vis80_vis83_not_weakened`, `test_vis106_vis99_not_weakened`; видимый дифф `KEY_NUMBERS`-комментария
  — только комментарий; `test_VIS08a.py` в диффе отсутствует).

Детекторы/мутанты `test_VIS13.py` (VIS-106):

- `test_vis106_vis09c_guard_matches_fact`: `C100_*` == sha файлов; `not hasattr(vis, 'C101_LIGHT')`; `_figure_identity_problems('l02', manifest) == []`;
  `vis.REPORT_TOTALS == REPORT_TOTALS`; `report_totals_problems(report) == []`; `l02_static_problems(report) == []`;
  `report['lessons']['l02']['interact_sets'] == 2`; VIS-82 source — кортеж `('c15','c18','c100')` и без `c101`;
  `_figure_identity_problems` содержит `'c100'` и не содержит `c101`; детектор VIS-79 — `cell = 'c100' if slug == 'l02' else 'gen026'`.
- `test_vis106_detector_sha_and_totals_substitution_is_red`: подмена `light_sha256`/`dark_sha256` в копии манифеста →
  `_figure_identity_problems` непусто; подмена каждого из 4 `totals` отчёта и `l02.static_figures` → локальные
  проверщики непусты; откат VIS-82 на `c101` → `vis82_cell_problems` непусто.
- `test_vis106_detector_vis79_guard_catches_totals_substitution` (**добавлен тестером**): вызывается **настоящая**
  `test_inv_vis79_figures_rebuilt_bytes_unchanged` из `test_VIS09c.py` с `REPORT_PATH`, подменённым на копию отчёта:
  подмена `totals.static_figures`, `totals.svg_files`, `l02.static_figures` (±1) и `l02.interact_sets` — каждая даёт
  `AssertionError`; на исходном отчёте — зелёная. Закрывает дыру: раньше подмена totals проверялась только
  локальным helper-репликой, а не самим стражем VIS-79 (ослабление `==` в VIS-79 не ловилось).
- `test_vis106_vis80_vis83_not_weakened`: сравнение исходников функций относительно `1953ff6`; мутант
  `assert len(ai.PINNED_EDITS_VIS09C) == 39` → `>= 0` ловится (`test_inv_vis80_ai_core_layer` в проблемах);
  5 функций (VIS-80, VIS-83 ×2, детекторы) равны базовым. `test_vis106_vis99_not_weakened`: VIS-99 и его детектор
  в `test_VIS08a.py` равны базовым, ожидания `== 39` на месте.
- Мутанты (нативно): `vis.C100_LIGHT='0'*64` → AssertionError; `vis.REPORT_TOTALS` static 203→204 → AssertionError
  (виден весь dict); заглушенная VIS-79 (`lambda: None`) → новый детектор красный (`Failed: DID NOT RAISE AssertionError`);
  `vis82_cell_problems` на `c101` → непусто.

### VIS-107: границы VIS-13

- `tests/test_VIS13.py:585-609` `test_vis107_boundary_task_diff_within_allowed`: `START` = первый коммит
  `specs/VIS-13.md` == `rev-parse 1953ff6`; закрывающий — последний коммит после START, меняющий
  `tests/test_VIS13.py` (после коммита тестера — этот коммит; subject начинается с `VIS-13:`); дифф
  `START..closing` ⊆ `ALLOWED_RX`; `FORBIDDEN_RX` — 0; `figures_change_problems` — 0; в диффе обязательны
  `test_ENV58.py`, `test_VIS09c.py`, `test_VIS13.py`, `test_ENV01.py`, `tests/README.md`; все 16 `ORPHAN_FILES`
  входят как `D`.
- Детекторы: `test_vis107_detector_lists` — разрешённые пути проходят; запрещённые (`figures/l02/manifest.json`,
  `env/`, `design/`, `course_viz/`, `site/`, ADR, бэклог, `docs/PROGRESS.md`, чужие тесты, ноутбуки, чужие спеки) —
  ловятся; `D` 16 сирот — ок, `A`/`M` тех же путей — красные; `D` манифеста и `D` не-сироты — красные.
  `test_vis107_detector_synthetic_history` — синтетическая git-история: правка после закрывающего в дифф задачи
  не входит; запрещённый путь внутри задачи ловится; удаление сироты `figures/l02/c101-light.svg` (статус D)
  разрешено, добавление (A) — красное.
- Реальный дифф `1953ff6..7ca095c` (HEAD кодера): 23 пути — 16 `D figures/l02|l04/...` (ровно `ORPHAN_FILES`),
  `specs/VIS-13.md`, `reports/coder-VIS-13.md`, `tests/README.md`, `tests/test_ENV01.py`, `tests/test_ENV58.py`,
  `tests/test_VIS09c.py`, `tests/test_VIS13.py`. `env/**`, ноутбуки, манифесты, `reports/viz-figures.json`,
  `preview.html`, ADR, бэклог, `docs/PROGRESS.md`, `test_VIS08a.py`, `test_AI_core_untouched.py`, `test_V1.py`,
  `test_VIZ_figures.py` — не в диффе. Отдельно: `b2af1ff` — 6 файлов (все разрешённые), `7ca095c` — 20 файлов
  (16 удалений сирот + 4 разрешённых), `1953ff6` — учётный (бэклог, PROGRESS, спека, +3 строки `test_ENV01`).
- После коммита тестера: `tests/test_VIS13.py` меняется только тестерским коммитом; правки тестера
  (`tests/test_VIS13.py`, `tests/README.md`, `reports/tester-VIS-13.md`) ⊆ `ALLOWED_RX`.

### VIS-108: сироты в `figures/<slug>/`

- `tests/test_VIS13.py:760-783` `orphan_problems(FIG)`: 24 каталога `figures/<slug>/` (регулярка `(l\d{2}|p\d)`),
  рекурсивный `rglob('*')`, служебные `manifest.json`, `numbers.md`, `run-outputs.json` исключены; упомянутые —
  `figures[].light/dark`, `interact[].frames[].files.light/dark`, `frames[].plotly`, `interact[].ref.light/dark`,
  `ref.plotly`. `test_vis108_no_orphan_figures` — 0 проблем.
- Независимая проверка (свой скан, другой сбор имён): 24 каталога, 1677 файлов (включая служебные), 0 файлов вне
  манифестов; `manifest`-ссылки на диске присутствуют.
- `test_vis108_detector_orphan_in_copy_is_red`: копия 24 манифестов — зелёная; сирота `l02/c999-light.svg` в
  корне — ровно `['l02: файл c999-light.svg не упомянут в manifest.json']`; сирота `l02/interact/orphan-frame-light.png`
  — ровно `['l02: файл interact/orphan-frame-light.png не упомянут в manifest.json']`; копия без `l02/manifest.json`
  — красная (проблема с `manifest.json`); мутант с сиротой `l04/c35-light.svg` — красный.
- Спека: «24 `figures/lNN/`»; фактически 17 `lNN` + 7 `pN` = 24 каталога `figures/<slug>/` — VIS-108 проверяет
  все 24 (расхождение кодера п. 2, не ослабление). `plotly`-кадры `interact/` (л10) учтены — иначе 63 ложные сироты.

## Границы

Диффы `b2af1ff` (6 файлов), `7ca095c` (20 файлов) и полный учёт `1953ff6..7ca095c` (23 пути) — все ⊆ разрешённых
спекой (Т.1–Т.6, уточнение формана); `figures/**` — только 16 удалений сирот. Ноутбуки, `env/**`, `design/**`,
`course_viz/**`, `reports/viz-figures.json`, `preview.html`, манифесты, ADR, `specs/**` (кроме `specs/VIS-13.md`),
`IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`, прочие тесты — не в диффах. Untracked `research/` — чужой, не трогался.
Кодер не пушил; тестер не пушит. Правки тестера: `tests/test_VIS13.py`, `tests/README.md`, `reports/tester-VIS-13.md`
(реализация, ноутбуки, `figures/**`, `specs/**`, ADR, бэклог, PROGRESS — не правились).

## Прогоны

Утечки `python -m http.server 8010` перед прогонами проверены (`Get-CimInstance Win32_Process`, фильтр по
`CommandLine`, исключая свой PID и оболочки): процессов с 8010 нет; процессы на 8765 (два `http.server 8765`,
PID 24832/24720) не трогались.

### (a) Целевой блок, Docker, дерево кодера `7ca095c` + правки тестера

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_ENV58.py tests/test_VIS09c.py tests/test_VIS13.py tests/test_ENV01.py tests/test_VIS08a.py tests/test_VIS09b.py tests/test_AI_core_untouched.py tests/test_VIS01.py tests/test_VIZ_figures.py tests/test_VIS06.py tests/test_V1.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis13-t-a.log`; дословные последние строки:
```
SKIPPED [1] tests/test_VIS08a.py:720: build.py --verify требует docker-образа
SKIPPED [6] tests/test_VIS09b.py:1617: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [3] tests/test_VIS06.py:193: build.py --verify сверяет id docker-образа (нужен docker)
309 passed, 10 skipped, 27 deselected in 1479.73s (0:24:39)
```
`exit=0`; 6 целевых тестов критерия 1 — PASSED; `test_B13h` не гонялся (untracked `research/`).

### (b) После коммита тестера, Docker, чистое дерево

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_ENV58.py tests/test_VIS09c.py tests/test_VIS13.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis13-t-b.log`; дословные последние строки:
```
........................................................................ [ 94%]
....                                                                     [100%]
76 passed in 207.28s (0:03:27)
```
`exit=0`; дерево чистое (один коммит тестера, untracked `research/` — чужой); в составе прогона
`tests/test_VIS13.py` — 13 passed, `test_ENV01E_diff_within_whitelist` — PASSED.

### (c) Нативно после Docker: сборка сайта и токены

Команды:
```
$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe site\build_site.py
.venv-tests\Scripts\python.exe design\build_tokens.py --check
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis13-t-c.log`; дословные последние строки:
```
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 513
build_rc=0
design/tokens.json: OK
tokens_rc=0
```
`build_rc=0`, `tokens_rc=0`.

## Расхождения с кодером / спекой

1. **Т.4, «+4 строки» против 3 новых.** Спека перечисляет 4 строки, включая `^specs/VIS-13\.md$`, но эта строка
   уже была в HEAD (`1953ff6`, коммит спеки) — кодер добавил 3 регулярки + правку комментария; дубля нет
   (вхождение ровно 1). `^tests/test_ENV58\.py$` и `^tests/test_VIS09c\.py$` уже покрыты (подтверждено). Состав
   блока VIS-13 — все 4 пути спеки. Не ослабление.
2. **VIS-108, «24 `figures/lNN/`».** Фактически каталогов `lNN` 17 (`l01…l17`), с семинарами `p1…p7` — 24 занятия;
   VIS-108 проверяет 24 каталога `figures/<slug>/` (`l\d{2}|p\d`). Число 24 сходится, не ослабление.
3. **Т.1, `tests/test_ENV58.py` — иллюстрации.** Спека говорила «без sha-payload» — кодер не пиновал sha файлов
   иллюстраций (только присутствие и ссылка); GIF-кадры в ENV-178 не входят (VIS-92). Соответствует спеке.
4. **Т.2, комментарий источника 115 520.** Кодер заменил `c41/v3-02-sample-size` на вывод `c40` (после снятия дубля
   c41 позиция сдвинулась) — число `115520` и `KEY_NUMBERS` не менялись; поведение VIS-79/82 от комментария не
   зависит, ослабления нет.
5. **Видимый дифф `KEY_NUMBERS`-комментария в `test_VIS09c.py`** (стр. 86–88) — только комментарий; функции
   VIS-80/VIS-83/VIS-99, `GEN026_*`, `TOOL_SHA`, `ROUND2_CLOSING` и `_task_paths` VIS-09c — без изменений.
6. **Тестер усилил детекторы** (не ослабление): добавлен `test_vis106_detector_vis79_guard_catches_totals_substitution`
   (настоящая VIS-79 краснеет на подмене `totals`/`l02.static_figures`/`l02.interact_sets`), а
   `test_vis105_detector_missing_or_renamed_illustration_is_red` дополнен прямой проверкой
   `env58.illustration_file_errors`. Итог: `tests/test_VIS13.py` — 13 тестов.
7. **Нарушений инвариантов не найдено.** VIS-105…VIS-108 — PASS; ни одна проверка не ослаблена (ENV-178 — ужесточение
   до ∅ base64; sha/totals — точные `==`; детекторы возврата base64, подмены sha/totals, удаления файла
   иллюстрации, отката VIS-82, добавления в figures, сироты — красные).

## Изменения тестера

| Файл | Изменение |
|---|---|
| `tests/test_VIS13.py` | +1 тест `test_vis106_detector_vis79_guard_catches_totals_substitution` (настоящая VIS-79 с `REPORT_PATH` на копию отчёта); в `test_vis105_detector_missing_or_renamed_illustration_is_red` добавлена прямая проверка `env58.illustration_file_errors`; уточнён докстринг модуля (VIS-106). Итог: 13 тестов. |
| `tests/README.md` | в строку истории VIS-13 добавлена фраза о детекторах тестера и числе тестов (13). |
| `reports/tester-VIS-13.md` | этот отчёт. |

`tests/test_ENV58.py`, `tests/test_VIS09c.py`, `tests/test_ENV01.py`, реализация, ноутбуки, `figures/**`,
`specs/**`, ADR, бэклог, `docs/PROGRESS.md` — не правились.

## Итог

**ALL_PASS.** VIS-105 — PASS (ENV-58 зелёный по факту: 0 base64, 2 файла-иллюстрации, `C100_SHA256` = sha файлов,
`OLD_CELLS` 13/16 без c41/c77/c101, детектор возврата base64 красный; ужесточение, не ослабление); VIS-106 — PASS
(VIS-79/82 зелёные: `C100_*`, totals 203/35/23/1244, `l02.static_figures == 18`, VIS-82 c100; VIS-80/83/99 не
тронуты; детекторы sha/totals/static/отката VIS-82 красные, включая настоящую VIS-79); VIS-107 — PASS (дифф
задачи ⊆ разрешённых, запрещённых путей нет, `figures/**` — только 16 удалений сирот, детекторы списков и
синтетической истории); VIS-108 — PASS (0 сирот в 24 `figures/<slug>/`, детекторы сироты в корне и `interact/`
и копии без манифеста красные). Провалов нет.
