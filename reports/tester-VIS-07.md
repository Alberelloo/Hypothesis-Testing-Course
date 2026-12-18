# Тест-отчёт VIS-07

**Задача:** VIS-07 (объясняющие ячейки лекций 06/07/09 на `course_viz`: `l06-design-plane` + `l06-roi`,
`l07-s-cloud` interact(n), `l09-boundary` interact(method); перевыгонка трёх занятий; слой
`PINNED_EDITS_VIS07`; ре-бейзлайн пилотной базы/превью; VIS-19/20/21, VIS-64…VIS-68; круг 2 — ре-бейзлайн
ENV-67 и VIS-69) · **Спека:** `specs/VIS-07.md` (включая §Круг 2) · **Роль:** тестер (`tester-vis07`) ·
**Ветка:** `autonomous-merged` · **HEAD кодера:** `e5747a8` (круг 1 — `11c6176`) · **База границ:** `027243d`
(закрывающий коммит VIS-04) · **Старт диффа:** `d2246fe` (коммит спеки VIS-07) · **Дата:** 2026-12-19.
**Окружение:** Docker `course-tests:latest` — все pytest-прогоны; нативно `.venv-tests`/system Python — только
вспомогательные сверки без pytest (хелперы теста, хеши, канонический пересчёт, разбор JSON/HTML).
Ничего не устанавливалось, фигуры не перевыгонялись, `--basetemp` не задавался.

## Сводка

- **Инварианты VIS-19, VIS-20, VIS-21, VIS-64, VIS-65, VIS-66, VIS-67, VIS-68, VIS-69 — все PASS. Итог: ALL_PASS.**
- `tests/test_VIS07.py`: **26 функций-тестов**, две параметризованы по 3 слотам → **30 тест-кейсов**
  (24 passed + 6 skipped в Docker-прогоне: skip — только `build.py --verify` без docker, `tests/test_VIS07.py:444`
  и `:655`).
- Прогон (a), Docker, дерево с правками тестера: `301 passed, 11 skipped, 25 deselected in 1407.84s (0:23:27)`.
- Прогон (b), slow-блок 25 тестов, Docker: `25 passed, 20 deselected in 27.94s`; `reports/viz-figures.json`
  не изменился (`git status` — только правки тестера/спеки).
- Прогон (c), полный быстрый набор, Docker: **не завершён** — остановлен на 8% через ~17 мин (прогноз >3 ч;
  лимит времени); см. «Прогоны». Целевой блок (a) зелёный; прогон кодера круга 1 (`3 failed` только ENV-67) после
  круга 2 закрыт в (a): `tests/test_ENV67.py` зелёный.
- Прогон (d), после коммита тестера на чистом дереве: `85 passed, 6 skipped in 212.89s (0:03:32)`.
- Утечек `python -m http.server 8010` не обнаружено (проверка `Get-CimInstance Win32_Process` до прогонов);
  процессы на 8765 не трогались.
- Тестер усилил/поправил `tests/test_VIS07.py` (без ослабления) и `tests/README.md`:
  1. VIS-19 — проверка места блока (непрерывный блок перед якорем: 06 — `b11-appendix`, 07 — `57f7a9f9f0ed`
     «## 8. Выводы», 09 — `b16-conclusion` «## Заключение») и «## Источники» последней; детекторы правки
     `metadata` существующей ячейки, переноса/разрыва блока.
  2. VIS-20 — источник подтверждения чисел перенесён на **сохранённые выводы ноутбука** (в git);
     `figures/<slug>/run-outputs.json` (`.gitignore`) только сверяется с ними и при отсутствии не мешает.
  3. VIS-21 — быстрая проверка реальной формы кадров (l07: 20 PNG-фреймов + ref = 42 файла; l09: 4 SVG-кадра +
     ref = 10 файлов) и бюджетов `call/lesson/course/svg_call` через ту же `build._verify_interact`, что в
     `--verify` (без docker; `--verify` в образе — skip); детектор превышения лимитов.
  4. VIS-64 — сверка `TOOL_FILES == build.TOOL_FILES`.
  5. VIS-66 — детектор «слой не ослабляет критерий 1»: правка существующей ячейки 06/07 вне записи — красная.
  6. VIS-68 — закрыта дыра круг 2: `^tests/test_ENV67\.py$` в `ALLOWED_RX`/детекторе списков, закрывающий
     коммит заморожен на `e5747a8` (дифф включает ре-бейзлайн ENV-67), проверка вхождения `tests/test_ENV67.py`.
  7. VIS-69 — новые статический, поведенческий и мутантный детекторы + сверка сохранности assert'ов круга 1.
- Реализация (ноутбуки, `figures/**`, `reports/viz-figures.json`, фикстуры, `tests/test_AI_core_untouched.py`,
  `tests/test_ENV67.py`, `tests/test_VIS06.py`, `tests/test_ENV01.py`, `specs/VIS-07.md` — только коммит правки
  архитектора) не правилась.

## По инвариантам

### VIS-19: новые ячейки 06/07/09 с устойчивыми id; существующие байт-в-байт; место блока; «Источники» последняя
- Тесты (`tests/test_VIS07.py`):
  - `test_inv_vis19_new_cells_stable_and_existing_equal_base` (стр. 195) — по 06/07/09: `vis19_problems`
    (стр. 155) против базы `027243d` из git;
  - `test_inv_vis19_detector_existing_cell_or_new_id_mutation_caught` (стр. 207) — мутанты: правка `source`,
    `outputs`, `metadata` существующей ячейки; переименование id новой; лишняя/пропавшая новая; перенос блока
    в конец; разрыв блока.
- Статус: **PASS**.
- Факты (JSON-разбор, `git show`):
  - новые ячейки ровно списком спеки: 06 — `l06-design-plane-intro`, `l06-design-plane`,
    `l06-design-plane-result`, `l06-roi`, `l06-roi-result` (5); 07 — `l07-s-cloud-intro`, `l07-s-cloud`,
    `l07-s-cloud-result` (3); 09 — `l09-boundary-intro`, `l09-boundary`, `l09-boundary-result` (3); всего 11;
  - ячеек: база `027243d` → сейчас: 06 `81 → 86`, 07 `50 → 53`, 09 `51 → 54`; у новых ячеек `metadata.id`
    (и top-level `id` в 06) = id; префиксы `l06-`/`l07-`/`l09-`;
  - `git diff 11c6176^ 11c6176 -- <ноутбуки 06/07/09>`: только вставленные ячейки — все существующие ячейки
    равны (source/outputs/cell_type/metadata/id), проверительно: `insert-only = True` для всех трёх; тест
    VIS-19 дополнительно сверяет **все** существующие ячейки с базой `027243d` по полному JSON (включая
    `outputs`); `vis19_problems == []` для 06/07/09;
  - место блока: 06 — перед `b11-appendix` (в 06 нет заголовка «## Заключение»; блок стоит в конце основного
    тела после «Ограничения модели» и перед приложением — расхождение кодера №1, см. ниже); 07 — перед
    `57f7a9f9f0ed` («## 8. Выводы»); 09 — перед `b16-conclusion` («## Заключение»); «## Источники» —
    последняя ячейка во всех трёх (`l06-sources`/`l07-sources`/`l09-sources`).
- Детекторы: все мутанты дают непустой список проблем (проверено в прогоне (a), тест PASSED).
- Лог: тест PASSED в (a); см. «Прогоны».

### VIS-20: числа в markdown «Что показывает вывод» == выводу названной code-ячейки
- Тесты (`tests/test_VIS07.py`):
  - `test_inv_vis20_markdown_numbers_confirmed_by_code_output` (стр. 283) — `vis20_problems` (стр. 273),
    `numcheck`/Q11, допуск по последнему знаку, производная `id`;
  - `test_inv_vis20_run_outputs_agree_with_notebook_outputs` (стр. 296) — согласованность
    `run-outputs.json` с сохранёнными выводами (если файла нет — чистый клон — проверка не требуется);
  - `test_inv_vis20_detector_substituted_number_caught` (стр. 308) — подмена первого числа на `999` → красная.
- Статус: **PASS**.
- Факты (числа сверены с выводом; все подтверждены `numcheck.unconfirmed == []`):
  - 06 `l06-design-plane-result` → `l06-design-plane`: α = 0.5, n = 146 600, MDE 4.5%, мощность 0.800,
    стандартный дизайн n = 331 398, MDE 3% — вывод: `α = 0.5, n = 146 600 на группу`,
    `MDE при мощности 80%: 4.5%; мощность в этой точке: 0.800`,
    `Стандартный дизайн: n = 331 398 на группу, MDE = 3%`;
  - 06 `l06-roi-result` → `l06-roi`: 707 965 / 1 081 316 / −496 300 ₽ — вывод:
    `Стандартный дизайн: 707 965 ₽`, `Оптимум (максимум прибыли): 1 081 316 ₽`, `Без теста: -496 300 ₽`;
  - 07 `l07-s-cloud-result` → `l07-s-cloud`: n = 5 000, 2 000 повторов, SEED = 2026, значимых 6.5%,
    S-ошибок 20.8%, минимальный значимый |эффект| 1.18 п.п. — вывод совпадает дословно;
  - 09 `l09-boundary-result` → `l09-boundary`: пересечения 0.5/0.8/0.7/нет, экономия 50.0/20.0/30.0%,
    FPR 0.194/0.008/0.049/0.000, средний размер 50.1/83.9/75.5/100.0% плана — вывод совпадает;
  - у intro-ячеек `l06-design-plane-intro`, `l07-s-cloud-intro`, `l09-boundary-intro` числовых токенов нет
    (`NUM_RE` → `[]`), поэтому они не входят в `RESULT_MD`; числа есть только в result-абзацах;
  - **надёжность источника:** `figures/*/run-outputs.json` в `.gitignore`; тест теперь берёт выводы из
    сохранённых выводов code-ячеек ноутбука (они в git и их видит читатель), а `run-outputs.json` при наличии
    только сверяетcя: `_output_text` (RESULT-выводы) совпал для всех 4 code-ячеек (`l06-design-plane`,
    `l06-roi`, `l07-s-cloud`, `l09-boundary`); при отсутствии файла тест остаётся зелёным (fallback не нужен).
- Детектор: подмена числа → непустой список (PASSED в (a)).
- Лог: тесты PASSED в (a).

### VIS-21: interact-кадры в бюджетах `interact.json`; overrides пуст; форма кадров
- Тесты (`tests/test_VIS07.py`):
  - `test_inv_vis21_interact_budgets_and_no_overrides` (стр. 361) — `interact_problems` (стр. 324),
    `override_problems` (стр. 350): `interact.json` == базе `027243d` по JSON, `overrides == []`; статусы
    `ok`/`static`; сетка ≤ `grid`;
  - `test_inv_vis21_detector_bad_status_or_override_caught` (стр. 373) — статус вне множества, сетка > grid,
    лишний override;
  - `test_inv_vis21_new_interact_frames_shape_and_budgets_native` (стр. 394) — реальная форма новых наборов и
    `build._verify_interact` (та же функция, что в `--verify`: лимиты `call/lesson/course/svg_call`, сетка,
    sha256 файлов) без docker;
  - `test_inv_vis21_detector_budget_overrun_caught` (стр. 416) — в памяти лимиты `call/svg_call/lesson`
    уменьшены → проблемы `файлы вызова`/`файлы занятия`/`SVG-кадры`;
  - `test_inv_vis21_verify_interact_budgets` (стр. 441, 3 параметра) — `build.py --verify --lesson 6/7/9`
    (в Docker без CLI docker — 3 skip, как предусмотрено спекой).
- Статус: **PASS**.
- Факты:
  - `figures/interact.json`: `grid=20`, `overrides=[]`, `limits` = `file_mb 3`, `call_mb 18`, `lesson_mb 40`,
    `course_mb 60`, `svg_call_mb 1.5`; дифф `027243d..e5747a8 -- figures/interact.json` пуст;
  - `l07-s-cloud`: статус `ok`, ось `n` (`IntSlider`, default 5000), сетка 20, кадров 20, тип `png` + эталон
    `ref`; файлов в `figures/l07/interact` с префиксом `l07-s-cloud__` — **42** (20 PNG-пар + ref-пара), все
    `.png`; размер вызова 1 871 747 Б (< 18 МБ `call_mb`); PNG-набор, поэтому лимит `svg_call_mb` к нему не
    применяется (ENV-47: авто-пересъёмка PNG-парами вместо SVG-кадра, превысившего порог); размер файлов
    занятия 4 041 394 Б (< 40 МБ);
  - `l09-boundary`: статус `ok`, ось `method` (`Dropdown`, 4 варианта), сетка 4, кадров 4, тип `svg` + `ref`;
    файлов **10** (4 SVG-пары + ref-пара), все `.svg`; размер вызова 89 356 Б (< 1.5 МБ `svg_call_mb`); размер
    занятия 2 407 634 Б (< 40 МБ); всего по курсу `figures/*/interact` 40 515 487 Б (< 60 МБ `course_mb`);
  - `build._verify_interact` для l06/l07/l09 → `[]`; `--verify` в образе — skip (нет docker CLI).
- Лог: тесты PASSED/skipped в (a); skip-строки см. «Прогоны».

### VIS-64: граница инструмента (`TOOL_FILES`, `build.py`, `course_viz`) и `tool_sha256` 24 манифестов
- Тесты (`tests/test_VIS07.py`):
  - `test_inv_vis64_tool_boundary_and_tool_sha` (стр. 560) — `TOOL_FILES == build.TOOL_FILES`, дифф задачи не
    содержит `TOOL_FORBIDDEN_RX`; `tool_sha_problems` (стр. 544) для 24 манифестов;
  - `test_inv_vis64_detector_tool_paths_and_bad_tool_sha_caught` (стр. 576) — forbidden/outside для
    `runner.py`, `interact.json`, `build.py`, `restyle_gif.py`, `fix_dark_svg.py`, `build_preview.py`,
    `course_viz/archetypes.py`; подмена `tool_sha256` всех 24 → 24 проблемы.
- Статус: **PASS**.
- Факты: `TOOL_FILES` (9 путей) == `build.TOOL_FILES`; дифф `d2246fe..e5747a8` (73 пути) не содержит ни
  `figures/{runner,restyle,palette,build,restyle_gif,fix_dark_svg}.py`, ни `figures/rc/*`, `figures/style/*`,
  `figures/{heavy,interact,timeouts}.json`, ни `figures/viz/build_preview.py`, ни `course_viz/**`, ни
  `tests/exec_helpers.py`; `tool_sha256` **всех 24** манифестов =
  `25a05e1ee5961279a49880c1b3e598978f7e0bab10c3c70657375ed8de571cfa` = `_env_hashes(занятие)[2]`;
  `test_VIS01`/`test_VIS02b`/`test_VIS03` зелёные в (a) без правок.
- Детектор: PASSED в (a).
- Лог: PASSED в (a).

### VIS-65: свежесть трёх пилотных манифестов; 24 манифеста/24 ноутбука/23 слага
- Тесты (`tests/test_VIS07.py`):
  - `test_inv_vis65_pilot_manifests_are_fresh` (стр. 618), `manifest_freshness_problems` (стр. 592);
  - `test_inv_vis65_detector_stale_manifest_caught` (стр. 639);
  - `test_inv_vis65_verify_manifest_ok` (стр. 652, 3 параметра; без docker — skip).
- Статус: **PASS**.
- Факты (независимо):
  - `notebook_sha256` = sha256 ноутбуков: l06 `4011284e72ce…669ad7`, l07 `17558292f1ea…5bebc`,
    l09 `0cd7233b1719…02726`; `tool_sha256` = `25a05e1e…1cfa`; `requirements_sha256` =
    `cc94c7c285d2…8c008` (`tests/requirements-tests.txt`);
  - `cache_key`: l06 `6f9dc796699c…469e`, l07 `a916116f5784…e843`, l09 `0d98cd99b6a7…f1838` = 
    `_cache_key(хеши, docker_image_id)`; `_manifest_ok` = True; 24 манифеста, 24 ноутбука, 23 слага с
    фигурами (`report.totals.lessons_with_figures == 23`);
  - `--verify` в образе — skip (нет docker CLI), но `_verify_interact`/свежесть проверены в (a).
- Лог: PASSED/skipped в (a).

### VIS-66: ядро 06/07 и «## Источники»; слой `PINNED_EDITS_VIS07` не ослабляет критерий 1
- Тесты (`tests/test_VIS07.py`):
  - `test_inv_vis66_core_layer_and_sources_anchor` (стр. 664) — `VIS07_TASK == 'VIS-07'`, `VIS07_KEYS ==
    ['06','07']`, `_pinned_vis07_new_cells` == `NEW_CELLS`, `_pinned_vis07_new_cell_errors == []`,
    `_pinned_vis07_layer_errors == []`, `core_files_errors(BASE, ROOT, ['06','07']) == []`, «## Источники»
    последняя и на якоре (`gen056` для 06, `57f7a9f9f0ed` для 07), `env67.sources_errors == []`;
  - `test_inv_vis66_detector_shifted_or_deleted_new_cell_caught` (стр. 687) — сдвиг новой ячейки → критерий 1
    красный; удаление → `_pinned_vis07_layer_errors` видит; правка существующей ячейки (вне записи) →
    `core_files_errors` красный (слой не ослабляет критерий 1).
- Статус: **PASS**.
- Факты:
  - слой `PINNED_EDITS_VIS07` — 8 записей (5 в 06, 3 в 07), якоря цепочкой `Mm4jFhn1RXHT → l06-design-plane-intro
    → l06-design-plane → l06-design-plane-result → l06-roi → l06-roi-result` (06) и
    `c8628ac1d141 → l07-s-cloud-intro → l07-s-cloud → l07-s-cloud-result` (07); `09` не в `CORE_KEYS` — слою не
    нужен (`_pinned_vis07_new_cells('09') == {}`);
  - критерий 1 изымает из позиционного сравнения только зарегистрированные новые ячейки (sha256 `source`,
    `metadata == {'id': cid}`, `cell_type`, `exec`, top-level `id` в 06, `outputs` — только у markdown
    запрещены); все прочие ячейки и ключи ноутбука сравниваются с базой;
  - дифф `tests/test_AI_core_untouched.py` (`027243d..e5747a8`): удалённых строк-утверждений нет (только
    docstring/комментарий и одна строка сообщения расширена); `test_AI_core_untouched` целиком зелёный в (a);
  - 12/15/03 и П1–П2 не тронуты: дифф `027243d..e5747a8` меняет только ноутбуки 06/07/09 (три файла).
- Лог: PASSED в (a).

### VIS-67: отчёт, базы и превью согласованы; нарушения не выросли; `test_VIS06` не ослаблен
- Тесты (`tests/test_VIS07.py`):
  - `test_inv_vis67_report_baselines_preview_consistent` (стр. 786) — `vis67_report_problems` (стр. 758),
    `vis67_counter_problems` (стр. 730), `test_VIZ_figures.report_problems`/`fingerprint_of`,
    `test_VIS06.pilot_ratchet_problems`/`foreign_color_problems`/`preview_problems`;
  - `test_inv_vis67_detector_stale_report_baseline_preview_caught` (стр. 808) — подмена счётчика/fingerprint
    отчёта, счётчика базы, пропавшая пара превью.
- Статус: **PASS**.
- Факты:
  - `reports/viz-figures.json`: `fingerprint` `90b7808abd05…8b2a` == пересчёту по 24 манифестам; фильтры
    независимого пересчёта; `sha256` отчёта `a6d3d6510776…0264`; totals:
    `static_figures 207`, `static_svg 201`, `interact_sets 35`, `interact_frames_svg 400`,
    `interact_ref_svg 25`, `svg_files 1252`, `lessons_with_figures 23`, `static_png_heavy 6`;
  - `tests/fixtures/viz-figures-baseline.json` байт-равен базе `027243d` (VIS-16: нарушения не растут);
  - `tests/fixtures/viz-figures-pilot-baseline.json`: `after = VIS-07`, счётчики == отчёту:
    l06 `8/8/2/21`, l07 `5/5/3/21`, l09 `7/6/3/11` (`static_figures/static_svg/interact_sets/
    interact_svg_pairs`); `foreign_color_exceptions` — 4; нарушения: кегль 0/0, цвета 76/126 (l06 2/0, l07 1/0,
    l09 1/0), aspect 151/339 (l06 5/21, l07 4/21, l09 6/6), дубли 13 (пилот 0), абзац 0;
  - `figures/viz/preview.html`: 7531 Б, sha256 `87ed460dfdea…eda0`; `preview_problems == []`; 20 пар
    (19 SVG + PNG-пара l09) = 40 `<img>`; `build_preview.py` не менялся;
  - `tests/test_VIS06.py`: VIS-51 — изменены только литералы `figures == 20`, `svg_figures == 19` и
    комментарий VIS-18; VIS-53 (чужие цвета) не менялся; `test_VIS06.py` зелёный в (a).
- Детекторы: PASSED в (a).
- Лог: PASSED в (a).

### VIS-68: границы диффа VIS-07, включая круг 2
- Тесты (`tests/test_VIS07.py`):
  - `test_inv_vis68_boundary_task_diff_within_allowed` (стр. 836) — `START = d2246fe`, `_closing_commit()` ==
    `ROUND2_CLOSING = e5747a8` (тема коммита начинается с `VIS-07:`), `tests/test_ENV67.py` входит в дифф;
    `outside_allowed == []`, `in_forbidden == []`;
  - `test_inv_vis68_detector_lists` (стр. 857) — разрешённые/запрещённые пути, `tests/test_ENV67.py` в
    разрешённых;
  - `test_inv_vis68_detector_synthetic_history` (стр. 915) — синтетическая история: правка после
    закрывающего не входит в дифф; `tests/test_ENV67.py` внутри задачи допустим; заморозка конца.
- Статус: **PASS**.
- Факты:
  - `git diff --name-only d2246fe e5747a8` — **73 пути**, все ∈ `ALLOWED_RX`; путей из `FORBIDDEN_RX` нет;
    в диффе есть `tests/test_ENV67.py` (круг 2), нет `IMPROVEMENT-BACKLOG.md`/`docs/PROGRESS.md`
    (они в коммите спеки `d2246fe`, до START, как и в образце VIS-06);
  - `_closing_commit` для рабочего репозитория возвращает замороженный `e5747a8`; синтетическая история
    проверяет «первый коммит, добавивший test_VIS07.py» и заморозку; коммиты после `e5747a8` (ревьюер,
    закрытие, другие задачи) в дифф не попадают.
- Детекторы: PASSED в (a).
- Лог: PASSED в (a).

### VIS-69 (круг 2): ENV-67 читает `after` из git, а не с диска; проверки сохранены
- Тесты (`tests/test_VIS07.py`):
  - `env67_static_problems` (стр. 947), `test_inv_vis69_env67_reads_after_from_git_static` (стр. 1008):
    статически — в `test_env67_commit_adds_only_sources_cell` нет `after = nb(path)`/`before = nb(path)`,
    `before`/`after` из `_git_nb`/`git show`, есть `len(after["cells"]) == len(before["cells"]) + 1`,
    `after["cells"][:-1] == before["cells"]`, `sources_cell(before) is None`; поведенчески — git-вариант
    теста зелёный на 06/07/09, при этом диск длиннее коммита ENV-67;
  - `test_inv_vis69_env67_detector_disk_after_variant_is_red` (стр. 1026): мутант с `after = nb(path)` в
    загруженном модуле `test_ENV67` → `AssertionError` на 06/07/09;
  - `test_inv_vis69_detector_weakened_checks_caught` (стр. 1037): мутанты «убрать `+1`», «убрать
    `sources_cell(before) is None`», «`after = nb(path)`» → статический детектор краснеет;
  - `test_inv_vis69_round2_preserved_env67_assertions` (стр. 1052): все assert'ы версии `11c6176` сохранены
    (22 → 23, добавлен только `merge-base --is-ancestor`), ни один не пропал.
- Статус: **PASS**.
- Факты (сверка `git show 11c6176:tests/test_ENV67.py` с текущим):
  - коммит ENV-67 `cb98712`: ячеек в родителе → в коммите ENV-67 → на диске: 06 `80/81/86`, 07 `49/50/53`,
    09 `50/51/54`; `03` — `71/71/71` (не менялся);
  - в текущем `test_ENV67.py`: помощник `_git_nb(rev, rel)` (`git show {rev}:{rel}` → JSON), в тесте
    `before = _git_nb(f"{sha}^", path)`, `after = _git_nb(sha, path)`; добавлен assert
    `git merge-base --is-ancestor {sha} HEAD`; `nb(rel)` оставлен для других тестов;
  - все assert'ы ENV67-4 на месте: равенство ключей ноутбука кроме `cells`, «ровно +1», `after["cells"][:-1] ==
    before["cells"]`, `lNN-sources`/`markdown`/`id == metadata.id`, отсутствие `outputs`/`execution_count`,
    `sources_cell(before) is None`; ветка `l03` без изменений;
  - поведенчески (нативно, без pytest): мутант с `after = nb(path)` даёт `AssertionError` на 06/07/09, а
    git-вариант зелёный; статические мутанты ловятся.
- Лог: PASSED в (a); `tests/test_ENV67.py` в (a) зелёный (до круга 2 было 3 failed — теперь 0).

## Прогоны

### (a) Целевой быстрый блок, Docker
Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS07.py tests/test_AI_core_untouched.py tests/test_VIS06.py tests/test_ENV67.py tests/test_VIS01.py tests/test_ENV01.py tests/test_VIZ_figures.py tests/test_VIS03.py tests/test_VIS02b.py tests/test_VIS04.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Примечание: две последние правки тестера в `tests/test_VIS07.py` (`assert TOOL_FILES == build.TOOL_FILES` в VIS-64 и
детектор правки существующей ячейки в VIS-66) внесены через ~26 с после старта контейнера и могли не попасть в
собранную им версию; финальная версия `tests/test_VIS07.py` целиком проверена в (d), а обе правки дополнительно
сверены нативно. Остальные тесты блока (включая все новые VIS-19/20/21/68/69) — на финальной реализации.
Лог `C:\Users\Ivano\AppData\Local\Temp\vis07-a.log`; дословный хвост:
```
SKIPPED [3] tests/test_VIS07.py:444: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [3] tests/test_VIS07.py:654: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [3] tests/test_VIS06.py:181: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [1] tests/test_VIS03.py:204: docker недоступен: импорт в образе course-tests не проверить
SKIPPED [1] tests/test_VIS02b.py:657: build.py --verify сверяет id docker-образа (нужен docker)
301 passed, 11 skipped, 25 deselected in 1407.84s (0:23:27)
EXIT=0
```

### (b) Slow-блок `test_VIZ_figures.py`, Docker
Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIZ_figures.py -q -m slow -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis07-b.log`; дословная последняя строка:
```
25 passed, 20 deselected in 27.94s
```
EXIT=0; `reports/viz-figures.json` после прогона не изменился (sha256 остался `a6d3d651…0264`).

### (c) Полный быстрый набор, Docker — не завершён (слишком долго)
Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/ -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis07-full.log`. Прогон остановлен через ~17 мин на `[  8%]`
(прогноз по темпу — более 3 часов; лимит времени задачи). Дословный хвост лога на момент остановки:
```
SEED П2–П7: {'П2': 2035, 'П3': 2042, 'П4': 2027, 'П5': 4, 'П6': 3, 'П7': 4}; фикстура: s=990001, s+1=990002, студент=11
..................................................................... [  2%]
........................................................................ [  4%]
........................................................................ [  5%]
........................................................................ [  6%]
......................................................ss................ [  8%]
```
Падений в пройденной части нет (только точки и 2 skip). Вместо (c) приведены целевой блок (a)
(`301 passed, 11 skipped, 25 deselected in 1407.84s`) и прогон кодера круга 2 на том же быстром наборе
из 6 файлов: `205 passed, 9 skipped in 1072.91s` (лог `%TEMP%\vis07-r2-block1.log`; в круге 1 на 12 файлах
было `3 failed, 359 passed, 11 skipped` — все три падения только ENV-67 `[06]`/`[07]`/`[09]`, после круга 2
0 failed). Финальная версия тестов дополнительно проверена в (d).

### (d) После коммита тестера, чистое дерево
Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS07.py tests/test_ENV67.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis07-d.log`; дословный хвост:
```
SKIPPED [3] tests/test_VIS07.py:444: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [3] tests/test_VIS07.py:655: build.py --verify сверяет id docker-образа (нужен docker)
85 passed, 6 skipped in 212.89s (0:03:32)
EXIT=0
```
Дерево перед прогоном чистое (`git status` пуст); отчёт тестера входит в один коммит задачи VIS-07.

## Расхождения с кодером / спекой

1. **06: заголовка «## Заключение» нет.** Спека Т.2 называет вставку «непосредственно перед “## Заключение”
   (06, 09) / “## 8. Выводы” (07)». В 06 такого заголовка нет; кодер вставил блок в конец основного тела —
   после «Ограничения модели» (`Mm4jFhn1RXHT`) и перед приложением `b11-appendix` (расхождение кодера №1).
   Это сохраняет «## Источники» последней и на якоре ENV-67 (`gen056`), существующие ячейки не тронуты;
   тест VIS-19 фиксирует фактический якорь `b11-appendix` для 06. Инварианты не нарушены.
2. **VIS-68 в круге 1 не учитывал круг 2 (дыра закрыта тестером).** Старый `_closing_commit` замораживал
   конец на `11c6176` (первый коммит, добавивший `tests/test_VIS07.py`), поэтому `tests/test_ENV67.py` из
   круга 2 (`e5747a8`) в дифф VIS-68 не входил и `^tests/test_ENV67\.py$` отсутствовал в `ALLOWED_RX`.
   Исправлено: `ROUND2_CLOSING = 'e5747a8'`, путь добавлен в `ALLOWED_RX` и детектор списков/синтетику,
   в тесте границы проверяется вхождение `tests/test_ENV67.py` в дифф и тема закрывающего коммита.
3. **VIS-20 опирался на `.gitignore`-файл.** Бывший `_code_cell_outputs` брал `figures/<slug>/run-outputs.json`
   (не в git), если он есть, и только при отсутствии — сохранённые выводы. Теперь основной источник —
   сохранённые выводы ноутбука (в git), `run-outputs.json` лишь сверяется с ними (и может отсутствовать в
   чистом клоне). Числа в новых markdown от этого не изменились (все подтверждены, сверка совпала).
4. **`--verify` в Docker — skip.** В образе `course-tests:latest` нет docker CLI (`shutil.which('docker')` →
   None), поэтому 3+3 skip VIS-07 (и 1 в VIS-06/1 в VIS-02b/1 в VIS-03). Это предусмотрено спекой
   («без docker — skip»); эквивалентные проверки выполнены без docker: `_verify_interact` (форма/бюджеты/
   sha256) для l06/l07/l09 → `[]`, свежесть манифестов и `tool_sha` 24/24 — зелёные.
5. **l07: 20 PNG-кадров вместо SVG, кегль ×1.15.** Вызов `l07-s-cloud` из 20 SVG-кадров превышает
   `svg_call_mb` 1.5 МБ, раннер (ENV-47) автоматически снимает PNG-пары — это допустимо, `call_mb` 18 МБ
   соблюдён (1.87 МБ); в ячейке кегль текстов поднят ×1.15, чтобы раннер не масштабировал текст и ref
   совпадал с кадром по умолчанию (расхождение кодера №3). Проверено: кадров 20 + ref (42 файла), `_verify_interact`
   проблем не видит, дубль статика/interact = 0.
6. **l07/l09: вывод чисел после `interact(...)`.** Внутри `ipywidgets` `print` уходит в Output-виджет, поэтому
   в ячейках 07/09 сводка печатается ещё раз после `interact(...)` — именно она попала в сохранённые выводы
   и подтверждает VIS-20 (расхождение кодера №4). Числа совпали с `run-outputs.json`.
7. **`tests/test_ENV67.py` — правка круга 2.** `after` теперь `_git_nb(sha, path)` (из коммита ENV-67), добавлен
   `git merge-base --is-ancestor`; все assert'ы круга 1 сохранены (сверка `11c6176` → текущее: 22 → 23, пропавших
   нет). Ослабления нет; `test_VIS69_round2_preserved_env67_assertions` это сторожит.
8. **`tests/test_ENV01.py`.** Кодер добавил 4 разрешающие строки VIS-07 (spec, test_VIS07, отчёты ролей,
   cycles) + комментарий; `^tests/test_ENV67\.py$` и `^specs/VIS-07\.md$` уже были в белом списке — тестер
   файл не правил; `test_ENV01.py` зелёный в (a)/(d).
9. **`specs/VIS-07.md`** закоммичена тестером в том виде, в каком её оставил архитектор (раздел «Круг 2»,
   без изменений с нашей стороны); `IMPROVEMENT-BACKLOG.md`/`docs/PROGRESS.md` не правились (форман).
10. **`tests/README.md`** обновлён тестером (описание VIS-19/20/21/64…69, круг 2, `PINNED_EDITS_VIS07`,
    ре-бейзлайн) — разрешённый путь.

## Изменения тестера

| Файл | Изменение |
|---|---|
| `tests/test_VIS07.py` | + новые проверки/детекторы VIS-19 (место блока, «Источники» последняя, metadata/блок), VIS-20 (сверка с сохранёнными выводами + `run-outputs.json`), VIS-21 (форма/бюджеты `_verify_interact` без docker, детектор лимитов), VIS-64 (`TOOL_FILES == build.TOOL_FILES`), VIS-66 (детектор «слой не ослабляет критерий 1»), VIS-68 (круг 2: `test_ENV67` в разрешённых, закрывающий `e5747a8`), VIS-69 (статика/поведение/мутанты/сохранность assert'ов) |
| `tests/README.md` | строка `test_VIS07.py`: VIS-69, круг 2, место блока, источник VIS-20, бюджеты без docker |
| `reports/tester-VIS-07.md` | этот отчёт |
| `specs/VIS-07.md` | только коммит правки архитектора (круг 2), содержимое не менялось |

Ноутбуки, `figures/**`, `reports/viz-figures.json`, `tests/fixtures/*`, `tests/test_AI_core_untouched.py`,
`tests/test_ENV67.py`, `tests/test_VIS06.py`, `tests/test_ENV01.py`, ADR, бэклог, `docs/PROGRESS.md`,
`course_viz/**`, `TOOL_FILES` — не правились.

## Итог

**ALL_PASS.** VIS-19 (новые ячейки 11 шт. с устойчивыми id, существующие байт-в-байт, блок на месте,
«## Источники» последняя), VIS-20 (все числа подтверждены сохранёнными выводами; `run-outputs.json` согласован),
VIS-21 (`interact.json` не тронут, overrides пуст; кадры 20 PNG + ref и 4 SVG + ref в бюджетах 18/40/60/1.5 МБ),
VIS-64 (`TOOL_FILES`/`build.py`/`course_viz` не тронуты, `tool_sha256` 24 = `25a05e1e…1cfa`), VIS-65 (3 манифеста
свежие, 24/24/23), VIS-66 (критерий 1 + слой `PINNED_EDITS_VIS07` не ослабляет; 12/15/03/П1–П2 не тронуты), VIS-67
(отчёт/базы/превью согласованы, нарушения не выросли, превью 20 пар), VIS-68 (дифф `d2246fe..e5747a8` ⊆ разрешённых,
73 пути, круг 2 включён), VIS-69 (ENV-67 читает `after` из git; диск-мутант красный; ослабления ловятся; assert'ы
сохранены) — PASS. Провалов нет.
