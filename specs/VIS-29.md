> **Отменено ADR 0061** (P1-06: презентационный слой удалён).

# VIS-29 · Техдолг VIS-27: `test_VIS27` без ignored `run-outputs.json`; `PROGRESS_LINE` ловит tqdm с desc-префиксом; warnings P4/l13

**Источник:** `IMPROVEMENT-BACKLOG.md` → `### VIS-29` (найдено ревьюером VIS-27, не блокирует PASS).
**Трудоёмкость:** S. **Ветка:** `main`. **База задачи:** `cb3676e` (HEAD на старте VIS-29).
**Роль:** полный цикл в одном лице (спека → код → тесты → отчёт → коммит), без под-агентов.

## 1. Зачем

Два техдолга VIS-27:

1. `tests/test_VIS27.py::test_vis198_projection_only_outputs_ten_cells` **безусловно** читает
   `figures/l10/run-outputs.json` — игнорируемый артефакт прогона фигур
   (`.gitignore:16 figures/*/run-outputs.json`). В чистом клоне файла нет → `FileNotFoundError`
   (воспроизведено: без файла тест падает за 0.83 с). Тест-страж проекции VIS-27 обязан работать
   в чистом клоне, не ослабевая проверку закоммиченных outputs ячейки `l10-recursion-steps`.
2. `env/build.py::PROGRESS_LINE` якорится на `^\s*\d+%\|` — tqdm с `desc` печатает строку с
   префиксом («Симуляции t-теста:  38%|███▊ | 188/500 [00:01<00:02, 61.2it/s]»), и такой бар
   проходит в чтение, если outputs снова сохранят tqdm. Сейчас outputs вычищены VIS-27
   (`tests/test_VIS27.py` VIS-197 ловит сырые ноутбуки), но фильтр сборки обязан быть боевым.

Третий пункт бэклога (warnings P4 `Pandas4Warning` и l13) — **только диагностика без правки**:
outputs П4 заморожены INV-13, outputs ноутбуков не трогаем (см. §5).

## 2. Что сделать

### 2.1. `tests/test_VIS27.py` — VIS-203

- Ввести модульную константу `RUN_OUTPUTS = FIG / 'l10' / 'run-outputs.json'` и
  `_l10_run_outputs()`, которая возвращает `{cell_index: outputs}` **только если** файл существует
  (`RUN_OUTPUTS.is_file()`), иначе `None`. Безусловных `read_text` больше нет.
- Ввести чистый статический оракул `l10_fig_output_problems(outputs)` для **закоммиченных**
  outputs ячейки `l10-recursion-steps` (index 33): 4 вывода — `stream/stdout` и три
  `display_data` с `image/png` и `text/plain`; сверяет:
  - строки `Figure size` в порядке выводов: `900x560` (1 Axes), `1200x450` (2 Axes),
    `1150x900` (2 Axes) — полные строки `<Figure size … with … Axes>`;
  - sha256 **декодированных** PNG по порядку: `6d3b5e92…c9f41`, `b1d34f52…cec7d`,
    `f6f362ed…15bc0` (закреплены в тесте константой `L10_FIG_PNG_SHA256`);
  - оракул не читает `run-outputs.json` и ничего не пишет.
- `test_vis198_projection_only_outputs_ten_cells`:
  - для ячейки 33 **всегда** проверяет статический оракул (и неизменность всех не-outputs
    ключей, и `outputs != base outputs`);
  - сравнение `h['outputs'] == run_outs[i]` выполняет **только если** `run-outputs.json` есть;
  - в конце: сверка `test_ENV50.compare_run_to_notebook` (ENV-151) выполняется **только если**
    артефакт есть; без артефакта тест остаётся зелёным (не skip всего стража: проверка проекции
    относительно git-базы `7cf69d9` и 22 ноутбуков не зависит от ignored-файла).
- Существующие проверки VIS-197/VIS-198/VIS-202 в `tests/test_VIS27.py` не ослабляются; число
  тест-функций не уменьшается.

### 2.2. `env/build.py::PROGRESS_LINE` — VIS-204

- Расширить **только** регулярное выражение `PROGRESS_LINE`: перед каждой из трёх прежних форм
  бара разрешить префикс `desc` — `.*?` без перевода строки (строки уже режутся по `[\r\n]` в
  `_clean_streams`). Полная структура бара остаётся обязательной и должна занимать строку целиком:

  ```
  ^\s*(?:.*?\d+%\|[^|\r\n]*\|\s*\d+/\d+\s*\[[^\]\r\n]*\][^\r\n]*
        |.*?\d+it\s+\[[^\]\r\n]*\]
        |.*?\d+/\d+\s+\[[^\]\r\n]*\])\s*$
  ```

  - ловятся desc-префиксные `%`-бары (`…: 38%|…| 188/500 [00:01<00:02, 61.2it/s]`), бары без
    total (`…: 500it [00:01, 61.2it/s]`) и `n/n [...]`-формы;
  - голые бары (без префикса) ловятся по-прежнему — префикс может быть пустым;
  - содержательные строки, где есть только `%`, `it/s`, `n/n` или `[` без полной структуры
    tqdm-бара, **не** матчатся → не удаляются;
  - `PROGRESS_LINE` остаётся закрытым списком; `_clean_streams`, `NOISE_LINE`, `clean_outputs`,
    `_drop_empty_outputs` не меняются. `body` фильтра — единственная правка в `env/build.py`.

### 2.3. Синтетика в тестах ENV-33 / ENV-06 / ENV-57c

- `tests/test_ENV33.py`: новый тест (VIS-204) — `_removed_origins([desc-строка]) == {'tqdm'}`,
  `env.clean_outputs` снимает desc-префиксные строки и сохраняет содержательные; отрицательные
  контроли; старые голые бары — по-прежнему `tqdm`.
- `tests/test_ENV06.py`: новый тест (VIS-204) — `_stream_origin` для desc-префиксного потока даёт
  `'tqdm'`, `env.clean_outputs` удаляет такой поток, сохраняя смысловые строки; голые бары —
  как прежде. **Не менять** `test_ENV19_clean_outputs_synthetic` и `_stream_origin` (их исходник
  пинит VIS-202: равен базе `7cf69d9`).
- `tests/test_ENV57c.py`: новый тест (VIS-204) — `_legacy_clean([desc-префиксный tqdm])` даёт
  пустой поток → `empty_outputs` находит его (детектор красный), а `env.clean_outputs` —
  отбрасывает; смысловые строки рядом остаются. **Не менять** `output_empty`, `empty_outputs`,
  `_legacy_clean` (их исходник пинит VIS-202).

### 2.4. `tests/test_VIS29.py` — VIS-203, VIS-204, VIS-205

Новый файл; тесты без браузера/Docker, быстрые (git + чтение JSON/исходников; без сборки сайта).

- **VIS-203** `test_vis203_projection_green_without_run_outputs`: monkeypatch
  `test_VIS27.RUN_OUTPUTS` на несуществующий путь во `tmp_path` → `_l10_run_outputs() is None`, и
  прямой вызов `test_vis198_projection_only_outputs_ten_cells()` проходит (зелёный, не читает
  отсутствующий файл). Плюс с исходным путём (если файл есть) — функция возвращает словарь.
- **VIS-203** `test_vis203_static_oracle_red_on_mutants`: закоммиченные outputs[33] чистые;
  мутанты — подмена байта PNG (base64), подмена строки `Figure size` (`900x560`→`900x450`),
  удаление вывода, замена PNG на текст — красные; оракул не зависит от `RUN_OUTPUTS`
  (monkeypatch на отсутствующий файл — по-прежнему чистый).
- **VIS-204** `test_vis204_progress_line_catches_desc_prefixed_tqdm`: матрица синтетических
  положительных строк (4 desc-префикса из `NOISE_MARKERS`: «Симуляции t-теста:», «Симуляции
  U-теста:», «Симуляции бутстрепа:», «A/A и A/B симуляции:»; `s/it`; суффикс после `]`),
  голые бары (3 прежние формы) и отрицательные контроли (только `%`, только `it/s`, `n/n` без
  скобок, пустая строка).
- **VIS-204** `test_vis204_clean_outputs_drops_desc_prefixed_keeps_meaningful`: `env.clean_outputs`
  на синтетике; голые бары по-прежнему чистятся; не-stream выводы не тронуты.
- **VIS-204** `test_vis204_env_detectors_see_desc_prefix`: `test_ENV06._stream_origin`,
  `test_ENV57c._legacy_clean`/`empty_outputs`, `test_ENV33._removed_origins` — видят desc-строку
  как tqdm (детекторы тестов-стражей боевые); в исходниках трёх файлов есть новые тест-функции
  VIS-204.
- **VIS-205** `test_vis205_boundaries_and_nonweakening`:
  - `git diff --name-only cb3676e` (working tree vs база задачи) не содержит ноутбуков, `figures/`,
    `env/js/`, `env/css/`, `site/`, `docs/`, `course_viz/`, `IMPROVEMENT-BACKLOG.md`,
    `docs/PROGRESS.md`; 24 ноутбука байт-равны `cb3676e`;
  - в `env/build.py` относительно `cb3676e` изменено **только** присваивание `PROGRESS_LINE`
    (AST-вырезка: остальной текст файла совпадает байт-в-байт);
  - в `tests/test_VIS27.py` сохранены все `def test_` базы (8) и не уменьшено их число; ключевые
    пины (`TOTAL_REMOVED = 1195`, `assert total_removed == TOTAL_REMOVED == 1195`,
    `L10_FIG_PNG_SHA256`, `L10_FIG_SIZE_LINES`) на месте;
  - в `test_ENV33.py`/`test_ENV06.py`/`test_ENV57c.py` число `def test_` не меньше базы, все
    базовые тест-функции сохранены; исходники замороженных VIS-202 функций равны базе;
  - реестр: `block_names()[-1] == 'VIS-18'` (VIS-18 остаётся последним — конвенция реестра),
    `[-2] == 'VIS-29'` (3 rx), `[-3] == 'VIS-30'` (13 rx), `[-4] == 'VIS-26'` (4 rx);
    `'VIS-29' not in FROZEN` (FROZEN — 439 исторических), `registry_problems(test_ENV01)==[]`,
    `len(flatten()) == 494`.

### 2.5. Реестр и пины

- `tests/allowlist_registry.py`: блок
  ```
  ('VIS-29', (
      '^specs/VIS-29\\.md$',
      '^tests/test_VIS29\\.py$',
      '^reports/coder-VIS-29\\.md$',
  )),
  ```
  после блока `VIS-30`, перед `VIS-18`; `FROZEN` исключает `VIS-29` (новый блок не в заморозке).
- `tests/test_ENV01.py`: те же 3 строки в конец `ALLOWED_RX` (перед `VIS-18`-блоком), в том же
  порядке.
- `tests/test_VIS18.py`: счётчик 491→**494** (в двух `assert` и докстрингах), исключение `VIS-29`
  из `FROZEN`-сравнения, индексы блоков: `[-1] VIS-18`, `[-2] VIS-29 (3)`, `[-3] VIS-30 (13)`,
  `[-4] VIS-26`, `[-5] VIS-27`, `[-6] VIS-28`, `[-7] VIS-25`, `[-8] VIS-22`, `[-9] VIS-17`,
  `block_problems(live,'VIS-29') == []`.
- Следствие нового счётчика/порядка (обнаруживается прогоном, правится **только литерал пина**):
  `tests/test_VIS22.py` (total 491→494, `'494' in t18`), `tests/test_VIS25.py` (то же),
  `tests/test_VIS27.py` (total 491→494, `'494' in t18`), `tests/test_VIS26.py`, `test_VIS26_01.py`,
  `test_VIS26_03.py`, `test_VIS26_04.py`, `test_VIS26_05.py`, `test_VIS26_06.py`,
  `test_VIS26_16.py` (total), `tests/test_VIS30.py` (total 491→494; порядок хвоста
  `block_names()[-4:] == ('VIS-26','VIS-30','VIS-29','VIS-18')`).
- Следствие нового блока для старых граничных whitelist-тестов (обнаружено прогоном, правится **только
  аддитивное расширение списков**, прежние пути/шаблоны не снимаются): `test_VIS26.py::allowed_tests`
  += `tests/test_VIS29.py`, `tests/test_ENV33.py`, `tests/test_ENV57c.py`; `ALLOWED_DIFF_RX` в
  `test_VIS26_16.py`, `test_VIS26_03.py`, `test_VIS26_04.py`, `test_VIS26_05.py`, `test_VIS26_06.py`
  += `^specs/VIS-29\.md$`, `^tests/test_VIS29\.py$`, `^tests/test_ENV33\.py$`, `^tests/test_ENV57c\.py$`,
  `^reports/coder-VIS-29\.md$`.
- `tests/README.md`: новый раздел «VIS-29» (что сделано, инварианты, команды, факты).

### 2.6. Диагностика warnings (без правки)

- **P4 `Pandas4Warning`** — сохранённый вывод П4[79] содержит
  `Pandas4Warning: DatetimeIndex.dayofweek is deprecated … Use DatetimeIndex.day_of_week`:
  источник — базовая строка ячейки `generate`/`simulate_rules` (П4 cell-076), `.dayofweek`.
  Причина в коде занятия; её исправление требует перевыполнения П4, а outputs П4 заморожены
  INV-13 → без согласования не трогаем. Прятать предупреждение в сборке неверно: ENV-33 —
  закрытый список шума окружения, а здесь предупреждение о коде курса. В рамках VIS-29 — не
  править; зафиксировать в отчёте.
- **l13 warnings** — `FutureWarning` preliz (`pytensor.graph.basic.ancestors`) в ноутбуке l13[2]
  видны в сохранённых outputs; в сервисе их нет — их удаляет штатный фильтр ENV-33 (`NOISE_LINE`).
  Это соответствует дизайну ENV-33 (`test_ENV33_A_*`, `test_ENV06` warnings=2): notebooks хранят
  сырые outputs, сборка чистит. Не трогаем.

## 3. Границы (что можно менять)

`tests/test_VIS27.py`, `tests/test_ENV33.py`, `tests/test_ENV06.py`, `tests/test_ENV57c.py`,
`tests/test_VIS29.py` (новый), `tests/test_VIS18.py`, `tests/test_VIS22.py`, `tests/test_VIS25.py`,
`tests/test_VIS26*.py` (литерал пина total/порядка + аддитивные whitelist-списки `allowed_tests`/
`ALLOWED_DIFF_RX` — по факту падения), `tests/test_VIS30.py` (только пин порядка/счётчика), `tests/allowlist_registry.py`, `tests/test_ENV01.py` (ALLOWED_RX),
`tests/README.md`, `env/build.py` (только `PROGRESS_LINE`), `specs/VIS-29.md`,
`reports/coder-VIS-29.md`.

**Не трогать:** outputs ноутбуков и сами ноутбуки, `figures/**`, `env/js/**`, `env/css/**`,
`site/**`, `course_viz/**`, `docs/**`, `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`, ядро,
другие тесты (вне перечисленных выше пинов).

## 4. Инварианты (итог)

- **VIS-203** — `test_VIS27::test_vis198_projection_only_outputs_ten_cells` не падает без ignored
  `figures/l10/run-outputs.json`: артефакт читается только при наличии; закоммиченные outputs
  `l10-recursion-steps` (index 33) проверяются статическим оракулом (sha256 трёх PNG + строки
  `Figure size 900x560/1200x450/1150x900`); оракул красный на мутантах; голый прогон теста без
  файла — зелёный (проверено переименованием файла и возвратом).
- **VIS-204** — `PROGRESS_LINE` ловит desc-префиксные tqdm-строки (все формы), синтетика в
  ENV-33/ENV-06/ENV-57c и `test_VIS29.py`; старые голые бары ловятся по-прежнему; содержательные
  строки не удаляются; фильтр — единственная правка в `env/build.py`.
- **VIS-205** — границы/неослабление: список файлов, неизменность ноутбуков/фигур/env-js/css/docs/
  бэклога/PROGRESS, неослабленные страж-тесты и пины, реестр 494 с корректным порядком.

## 5. Критерии приёмки и проверка

1. `pytest tests/test_VIS27.py tests/test_ENV33.py tests/test_ENV57c.py tests/test_VIS29.py -q`
   (TEMP/TMP/TMPDIR=`site_out\v29t`, PYTHONUTF8=1, `-p no:cacheprovider`) — все зелёные;
   отдельно — с временно убранным `run-outputs.json` `test_VIS27` не падает (зелёный), файл
   возвращён.
2. `pytest tests/test_ENV06.py -q -k "ENV16 or ENV19"` — зелёные.
3. `pytest tests/test_VIS18.py -q -m "not slow and not aggregator"` — зелёные (отдельная сессия).
4. `pytest tests/test_ENV01.py -q -k ENV01E` — зелёные.
5. Точечно — тесты, чьи пины обновлены (`test_VIS22`/`test_VIS25`/`test_VIS26*`/`test_VIS30`),
   зелёные; полный быстрый набор (если время позволяет) — без новых падений по причине VIS-29.
6. `python site/build_site.py` — rc 0 (сборка сайта).
7. Отчёт `reports/coder-VIS-29.md`: что сделано, логи прогонов (последние строки), «не
   ослаблено», диагностика P4/l13.
8. Коммиты `VIS-29: …` от имени задачи; не пушить.
