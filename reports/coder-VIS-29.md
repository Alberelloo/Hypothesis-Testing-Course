# Отчёт кодера VIS-29 — техдолг VIS-27

**Задача:** VIS-29 из `IMPROVEMENT-BACKLOG.md` (трудоёмкость S; полный цикл в одном лице: спека → код → тесты →
отчёт → коммит). **Ветка:** `main`. **База задачи:** `cb3676e` (HEAD на старте). **Спека:** `specs/VIS-29.md`.
**Коммит реализации:** `6d9c1ab` (`VIS-29: техдолг VIS-27 — test_VIS27 без ignored run-outputs.json (статический
оракул l10[33]); PROGRESS_LINE ловит desc-префикс tqdm (VIS-203…205); блок VIS-29 (реестр 494); пины/whitelist
VIS-18/22/25/26*/30`). Коммит с этим отчётом — следующий `VIS-29: отчёт кодера`. **Не пушилось.**
`docs/PROGRESS.md` / `IMPROVEMENT-BACKLOG.md` не правились (закрытие — форман).

## 1. Что сделано

### VIS-203 — `test_VIS27` не зависит от ignored `run-outputs.json`

- `tests/test_VIS27.py`:
  - `RUN_OUTPUTS = FIG / 'l10' / 'run-outputs.json'`; `_l10_run_outputs()` возвращает словарь **только если**
    `RUN_OUTPUTS.is_file()` (иначе `None`). Безусловного `read_text` нет.
  - новый чистый статический оракул `l10_fig_output_problems(outputs)` для **закоммиченных** outputs ячейки
    `l10-recursion-steps` (index 33): 4 вывода (stream/stdout с непустой печатью + три `display_data` с `image/png`
    и `text/plain`); сверяет sha256 **декодированных** PNG (`L10_FIG_PNG_SHA256`:
    `6d3b5e92d897d1f5600b545f2264234aeb711c11ff92933ffa7282f8338c9f41`,
    `b1d34f523fc31478de66db152a6f9090d7121e9baab7254b51edf0505cebec7d`,
    `f6f362ed54a63b67915acf3402554c7253861c191c84f970171f06ccfca15bc0`) и полные строки
    `L10_FIG_SIZE_LINES` (`<Figure size 900x560 with 1 Axes>`, `<Figure size 1200x450 with 2 Axes>`,
    `<Figure size 1150x900 with 2 Axes>`). `run-outputs.json` оракул не читает.
  - `test_vis198_projection_only_outputs_ten_cells`: для ячейки 33 **всегда** проверяет статический оракул
    (плюс неизменность не-outputs ключей и `outputs != base outputs`); сравнение с `run_outs[i]` — только при
    наличии артефакта. В конце ENV-151-сверка `compare_run_to_notebook` — тоже под `if artifact_outs is not None`.
    Без артефакта тест **зелёный** (не skip всего стража: проекция против git-базы `7cf69d9` и 22 ноутбука
    проверяются как прежде).
  - модульный докстринг и докстринг VIS-198.1 дополнены описанием VIS-203.
- `tests/test_VIS29.py::test_vis203_projection_green_without_run_outputs`: monkeypatch `RUN_OUTPUTS` на
  несуществующий путь во `tmp_path` → `_l10_run_outputs() is None`, прямой вызов
  `test_vis198_projection_only_outputs_ten_cells()` проходит; с исходным путём (файл есть) — словарь артефакта
  и страж снова зелёный.
- `tests/test_VIS29.py::test_vis203_static_oracle_red_on_mutants`: закоммиченные outputs[33] чистые; оракул
  не зависит от `RUN_OUTPUTS` (monkeypatch на отсутствующий файл — чистый); факты ноутбука = пины (3 sha256,
  3 строки Figure size); мутанты — подмена байта PNG (base64), `1200x450`→`1200x460`, пропавший output,
  пропавший `image/png`, пустой stdout — красные. Статически: `RUN_OUTPUTS.is_file()` в `_l10_run_outputs`,
  оба потребления под проверкой на `None`.

### VIS-204 — `env/build.py::PROGRESS_LINE` ловит desc-префиксные tqdm-строки

- `env/build.py`, только присваивание `PROGRESS_LINE` (остальной файл байт-в-байт `cb3676e` — проверено AST-вырезкой
  в `test_VIS29.py::test_vis205_boundaries_and_nonweakening`):

  ```
  ^\s*(?:.*?\d+%\|[^|\r\n]*\|\s*\d+/\d+\s*\[[^\]\r\n]*\][^\r\n]*
        |.*?\d+it\s+\[[^\]\r\n]*\]
        |.*?\d+/\d+\s+\[[^\]\r\n]*\])\s*$
  ```

  Перед каждой из трёх прежних форм бара допускается префикс `desc` (`.*?` без перевода строки; строки уже
  режутся по `[\r\n]` в `_clean_streams`). Полная структура бара и конец строки обязательны; голые бары ловятся
  по-прежнему (префикс может быть пустым). `_clean_streams`, `noise_line`, `NOISE_LINE`, `clean_outputs`,
  `_drop_empty_outputs`, `_output_empty` не менялись.
- В корпусе outputs новых совпадений **0** (скан 24 ноутбуков: `newly matched 0`), т.е. расширение фильтра
  не меняет текущую сборку чтения (outputs вычищены VIS-27).
- Синтетика VIS-204:
  - `tests/test_ENV33.py::test_vis204_desc_prefixed_progress_is_tqdm_noise` — `_removed_origins` (независимый
    проход по `env.PROGRESS_LINE`), `env.noise_line`, `env.clean_outputs`: desc-префиксные строки (7 форм) и голые
    бары (3) → `tqdm`/удалены; 5 смысловых контролей → `meaningful`/сохранены.
  - `tests/test_ENV06.py::test_vis204_desc_prefixed_progress_cleaned_and_classified` — `_stream_origin` на
    desc-префиксном потоке → `'tqdm'`; `env.clean_outputs` снимает desc- и голые бары, сохраняет смысловое;
    смысловые контроли → `'meaningful'`. **Не изменены** `test_ENV19_clean_outputs_synthetic` и `_stream_origin`
    (исходник равен `cb3676e`/`7cf69d9` — пин VIS-202 жив).
  - `tests/test_ENV57c.py::test_vis204_desc_prefixed_tqdm_legacy_clean_and_detector` — `_has_progress_line`,
    `_legacy_clean` (через `env.PROGRESS_LINE`) снимают desc-tqdm; поток без смысловых строк отбрасывается;
    детектор `empty_outputs` по-прежнему красный на `'\n'` после tqdm; `env.clean_outputs` отбрасывает оба;
    голые бары — как прежде. **Не изменены** `output_empty`, `empty_outputs`, `_legacy_clean` (пин VIS-202).
- `tests/test_VIS29.py::test_vis204_progress_line_catches_desc_prefixed_tqdm` — матрица: 8 desc-префиксных строк
  (4 desc из `NOISE_MARKERS` VIS-27 «Симуляции t-теста:», «Симуляции U-теста:», «Симуляции бутстрепа:»,
  «A/A и A/B симуляции:»; `s/it`; суффикс после `]` — `loss=0.512`; `it [...]` без total; `n/n [...]`) и
  3 голых бара матчатся; 7 смысловых контролей (в т.ч. «Симуляции t-теста завершены: 500/500 наблюдений»,
  «скорость 61.2it/s», «500it прошло», «итого: 5 [штук]», «текст про 50%| и 10/20 без скобок»,
  «Симуляции t-теста: 3.5s/it») — нет.
- `tests/test_VIS29.py::test_vis204_clean_outputs_drops_desc_prefixed_keeps_meaningful` — `env.clean_outputs`
  на синтетике: desc-бары и голые бары сняты, смысловая строка рядом сохранена, nbformat-список строк в `text`
  чистится, не-stream вывод не тронут.
- `tests/test_VIS29.py::test_vis204_env_detectors_see_desc_prefix` — боевые детекторы тестов-стражей
  (`test_ENV33._removed_origins`, `test_ENV06._stream_origin`, `test_ENV57c._has_progress_line`/`_legacy_clean`/
  `empty_outputs`) видят desc-строку как tqdm (и голый бар — как tqdm); новые тест-функции VIS-204 есть в
  исходниках трёх файлов.

### Реестр, пины, каскад (VIS-205 — границы/неослабление)

- `tests/allowlist_registry.py`: блок `VIS-29` из **3** rx (`^specs/VIS-29\.md$`, `^tests/test_VIS29\.py$`,
  `^reports/coder-VIS-29\.md$`) вставлен после `VIS-30`, **перед `VIS-18`** (VIS-18 остаётся последним —
  конвенция реестра, подтверждено lead). `FROZEN`: в исключение добавлен `'VIS-29'`; содержимое FROZEN не
  изменилось (439 исторических rx). `tests/test_ENV01.py::ALLOWED_RX` — те же 3 строки в том же порядке.
- Итог реестра: **494** уникальных rx (было 491; +3). Порядок хвоста:
  `block_names()[-4:] == ('VIS-26', 'VIS-30', 'VIS-29', 'VIS-18')`; `[-1]='VIS-18'`, `[-2]='VIS-29'` (3),
  `[-3]='VIS-30'` (13), `[-4]='VIS-26'` (4).
- `tests/test_VIS18.py`: 491→**494** в обоих `assert` и докстрингах; исключение VIS-29 в FROZEN-сравнении; индексы
  `[-1] VIS-18`, `[-2] VIS-29 (3)`, `[-3] VIS-30 (13)`, `[-4] VIS-26`, …, `[-9] VIS-17`; добавлены
  `block_problems(live,'VIS-29') == []` и `'VIS-29' not in names(FROZEN) and len(frozen) == 439`.
- Пины по факту (только литералы):
  `test_VIS22.py` (total 491→494, `'494' in t18`), `test_VIS25.py` (то же), `test_VIS27.py` (total 491→494,
  `'494' in t18`), `test_VIS26.py`, `test_VIS26_01.py`, `test_VIS26_03.py`, `test_VIS26_04.py`,
  `test_VIS26_05.py`, `test_VIS26_06.py`, `test_VIS26_16.py` (total 491→494), `test_VIS30.py` (total 491→494;
  `block_names()[-4:] == ('VIS-26','VIS-30','VIS-29','VIS-18')`).
- Аддитивные расширения старых граничных whitelist-списков (обнаружено прогоном; прежние пути не снимались):
  `test_VIS26.py::allowed_tests` += `tests/test_VIS29.py`, `tests/test_ENV33.py`, `tests/test_ENV57c.py`;
  `ALLOWED_DIFF_RX` в `test_VIS26_16.py`, `test_VIS26_03.py`, `test_VIS26_04.py`, `test_VIS26_05.py`,
  `test_VIS26_06.py` += `^specs/VIS-29\.md$`, `^tests/test_VIS29\.py$`, `^tests/test_ENV33\.py$`,
  `^tests/test_ENV57c\.py$`, `^reports/coder-VIS-29\.md$`.
- `tests/test_VIS29.py::test_vis205_boundaries_and_nonweakening`: `git diff --name-only cb3676e` ⊆ файлы задачи
  (env — только `env/build.py`; тесты — только перечисленные; spec/report VIS-29); ноутбуки (24) байт-равны
  `cb3676e`; нет `figures/`, `env/js/`, `env/css/`, `site/`, `docs/`, `course_viz/`, `research/`,
  `IMPROVEMENT-BACKLOG.md`; в `env/build.py` изменено только присваивание `PROGRESS_LINE` (остаток файла
  байт-в-байт базе) и функции фильтра равны базе; в `test_VIS27.py` все 8 базовых `def test_` сохранены, число
  `assert` не уменьшилось, детекторы `output_noise_kind`/`notebook_noise_problems`/`desc_noise_problems` равны
  базе, пины `TOTAL_REMOVED = 1195` на месте; в `test_ENV33/ENV06/ENV57c` все базовые `def test_` сохранены
  (число не меньше), замороженные VIS-202 функции равны базе; реестр 494/порядок/FROZEN как выше;
  `registry_problems == []`.
- `tests/README.md`: новый раздел «VIS-29» (что сделано, команды, факты).

## 2. P4 `Pandas4Warning` / l13 warnings — диагностика, без правки

- **П4 `Pandas4Warning`** — сохранённый вывод П4[79] (stream/stderr) содержит
  `/tmp/ipykernel_7/3869973175.py:5: Pandas4Warning: DatetimeIndex.dayofweek is deprecated and will be removed in
  a future version. Use DatetimeIndex.day_of_week instead`. Причина — базовая строка кода занятия
  (`generate`/`simulate_rules`, П4 cell-076) использует `.dayofweek`. Это предупреждение о коде курса, а не шум
  окружения: закрытый список ENV-33 (`NOISE_LINE`) для шума библиотек/среды, прятать его там неверно. Починка
  требует изменения source cell-076 и перевыполнения П4 → outputs П4 заморожены INV-13 (согласование вне
  VIS-29). **Не трогал; outputs П4 не изменены.** (См. также `reports/coder-B06c.md`, `reports/coder-ENV-33.md`,
  `specs/VIS-27.md` §….)
- **l13 warnings** — в сохранённых outputs ноутбука l13 (ячейка 2, stream/stderr) видны `FutureWarning` preliz
  (`pytensor.graph.basic.ancestors`) + строка исходника и `WARNING (pytensor.configdefaults): g++ not detected!`;
  в сервисе их нет — сборка удаляет их штатным фильтром ENV-33 (`NOISE_LINE`, `warnings=2` в
  `test_ENV06::test_ENV19_two_streams_removed`), `test_ENV33_A_lecture13_log_without_warnings_keeps_sampling`
  проходит (в прогонах ENV-33). Это дизайн ENV-33 (ноутбуки хранят сырые outputs, сборка чистит); **не трогал.**

## 3. Логи прогонов (последние строки; Windows, из корня, `.venv-tests\Scripts\python.exe -m pytest`,
`-p no:cacheprovider`, `TEMP/TMP/TMPDIR` в `site_out\v29t`, `PYTHONUTF8=1`)

**До изменений (база `cb3676e`):**

- `tests/test_VIS27.py tests/test_ENV33.py tests/test_ENV57c.py -q` → `34 passed in 84.76s (0:01:24)`.
- Воспроизведение дефекта (run-outputs.json временно переименован, затем возвращён):
  `tests/test_VIS27.py::test_vis198_projection_only_outputs_ten_cells -q` →
  `FAILED tests/test_VIS27.py::test_vis198_projection_only_outputs_ten_cells - FileNotFoundError ... figures\l10\run-outputs.json`
  `1 failed in 0.83s`.

**После изменений:**

- `tests/test_VIS27.py tests/test_ENV33.py tests/test_ENV57c.py tests/test_VIS29.py -q` →
  `42 passed in 94.52s (0:01:34)`.
- `tests/test_VIS29.py -q` → `6 passed in 12.73s`.
- `tests/test_VIS27.py -q` с **временно убранным** `figures/l10/run-outputs.json` (файл возвращён, `Test-Path → True`) →
  `8 passed in 14.67s`.
- `tests/test_ENV06.py -q -k "ENV16 or ENV19"` → `5 passed, 8 deselected in 14.71s`.
- `tests/test_VIS18.py -q -m "not slow and not aggregator"` (отдельная сессия, дерево после коммита `6d9c1ab`) →
  `24 passed in 42.46s`.
- `tests/test_ENV01.py -q -k ENV01E` → `2 passed, 23 deselected in 2.82s` (до коммита; итоговый прогон после
  коммита отчёта — см. ниже).
- Пины (выборочно, тест-функции, содержащие пины; одна сессия):
  `tests/test_VIS26.py::test_vis195_master_production`, `test_VIS26_01/03/04/05/06/16::test_vis195_*_production`,
  `tests/test_VIS30.py::test_vis208_pin_items` → все 8 passed; в той же сессии
  `tests/test_VIS30.py::test_vis208_cascade_layers_boundaries` — FAILED (пре-существующее, см. §4):
  `8 passed, 1 failed in 90.05s`.

**Итоговые прогоны после коммита отчёта** (заполнены в конце, дерево чистое) — см. §6.

## 4. Пре-существующие красные тесты (не из-за VIS-29)

Проверено на чистом worktree `cb3676e` (`git worktree add --detach site_out/wt-vis29-base cb3676e`, затем удалён):
- `tests/test_VIS25.py::test_vis192_boundaries_registry_adr` — FAILED («тронут ноутбук кроме 02/l10/l01/l16/l03/l04/l05/l06»).
- `tests/test_VIS26_03.py::test_vis196_03_boundaries`, `test_VIS26_04.py::test_vis196_04_boundaries`,
  `test_VIS26_05.py::test_vis196_05_boundaries`, `test_VIS26_16.py::test_vis196_16_boundaries` — FAILED; списки
  «вне разрешённых путей» состоят из файлов позднее (`README.md`, `1. …/README.md`, `site/build_site.py`,
  `practice-kit/kit/export.py`, `tests/test_B02.py`…`tests/test_meta_structure.py`) — их нет в whitelist этих
  тестов; ни одного пути VIS-29 в списках нет.
- `tests/test_VIS30.py::test_vis208_cascade_layers_boundaries` — FAILED на `tests\test_VIS30.py:603`
  (`changed_lec` содержит лишний `1. Дизайн и анализ экспериментов/README.md` — поздний README-PR); на базовом
  worktree — тот же FAILED.
- `tests/test_VIS22.py::test_vis182_cascade_boundaries_adr` — passed и на базе, и после VIS-29.
- На базовом worktree те же 5 boundary-тестов + VIS30 дали те же падения ⇒ VIS-29 их не вызвал и не мог
  исправить (вне границ). В рамках VIS-29 в этих файлах только пины total/порядка и аддитивные whitelist-пути
  VIS-29 (см. §1).

## 5. «Не ослаблено»

- `tests/test_VIS27.py`: все 8 базовых `def test_` сохранены; `assert` не стало меньше; детекторы VIS-197
  (`output_noise_kind`, `notebook_noise_problems`, `desc_noise_problems`) байт-в-байт равны `cb3676e`;
  `TOTAL_REMOVED = 1195` и `assert total_removed == TOTAL_REMOVED == 1195` на месте; проверка проекции против
  git-базы `7cf69d9` и 22 ноутбуков не изменена; сравнение с `run-outputs.json` стало **условным**, но
  закоммиченные outputs[33] проверяются статическим оракулом всегда (sha256 3 PNG + 3 строки Figure size).
- `tests/test_ENV06.py`: `test_ENV19_clean_outputs_synthetic` и `_stream_origin` равны базе; добавлен только
  новый тест VIS-204 (+1 `def test_`).
- `tests/test_ENV57c.py`: `output_empty`, `empty_outputs`, `_legacy_clean` равны базе; добавлен только новый
  тест VIS-204 (+1 `def test_`).
- `tests/test_ENV33.py`: все базовые тесты сохранены; добавлен только новый тест VIS-204 (+1 `def test_`).
- `env/build.py`: функции фильтра (`_clean_streams`, `noise_line`, `clean_outputs`, `_drop_empty_outputs`,
  `_output_empty`) равны базе; изменено только присваивание `PROGRESS_LINE` (AST-вырезка + сравнение остатка).
- Ноутбуки/фигуры/env-js/css/site/docs/бэклог/PROGRESS не тронуты (см. VIS-205-тест).
- Реестр: 494 уникальных rx; FROZEN — 439 исторических; VIS-29 не в FROZEN; порядок хвоста
  `VIS-26 → VIS-30 → VIS-29 → VIS-18` (VIS-18 последний).

## 6. Итоговые прогоны после коммита отчёта (дерево чистое)

- `tests/test_ENV01.py -q -k ENV01E` → `2 passed, 23 deselected in 2.06s` (коммиты `6d9c1ab` + отчёт уже в HEAD;
  дифф base..HEAD ⊆ ALLOWED_RX).
- `tests/test_VIS18.py -q -m "not slow and not aggregator"` → `24 passed in 35.76s` (дерево чистое; diff-тест
  VIS-158.1 видит только коммиты VIS-18 и не видит грязи рабочего дерева).
- `tests/test_VIS29.py -q` → `6 passed in 8.23s`.
- `git status --short` → пусто; worktree `site_out/wt-vis29-base` (для сверки базы) удалён (`git worktree list` —
  только основной).

## 7. Что осталось / примечания

- `docs/PROGRESS.md`, `IMPROVEMENT-BACKLOG.md` — не правились (закрытие — форман). Push — не делался.
- Пре-существующие красные boundary-тесты VIS-25/26*/30 (см. §4) — отдельная задача/решение формана; VIS-29 их
  не вызывает (доказано base-worktree) и не чинил.
- P4 `Pandas4Warning` — требует согласования (INV-13) и отдельного перевыполнения П4; l13 warnings — штатно
  чистятся сборкой ENV-33, в ноутбуках остаются по дизайну ENV-33.
