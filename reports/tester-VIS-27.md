# VIS-27 — отчёт тестера: VIS-197 / VIS-198 / VIS-202 (лёгкий контур)

**Задача:** VIS-27 «Сервисные выводы: вычистить tqdm/прогресс-бары и шум из outputs ноутбуков l02/l10» +
хвосты пинов после VIS-28, решение формана: outputs `l10-recursion-steps` из `run-outputs.json`.
**База:** `1d0c90c` (спека + whitelist) → HEAD `24651ea` (кодер); ветка `autonomous-merged`.
**Дата:** 2026-12-22. **Роль:** тестер. Docker/перевыгонка/полный набор не запускались; пуш не делался.

## Вердикт

| Инвариант | Вердикт | Основание (кратко) |
|---|---|---|
| **VIS-197** — сервисного шума нет ни в одном ноутбуке и в чтении, смысл сохранён, детектор красный | **PASS** | Независимый детектор: 24 ноутбука (1793 ячейки) — 0; чтение 24 занятия — 0; на базе `7cf69d9` — 1195 в 10 ячейках (1163 progress/темп + 28 пробельных + 1 warning + 3 function-repr); мутанты красные; сводки/PNG/plotly/widget на месте; `test_VIS27.py` 8 passed |
| **VIS-198** — границы, каскад и факты | **PASS** | в ноутбуках изменены только outputs 10 шумовых ячеек (+ `l10-recursion-steps` [33] из `run-outputs.json`); 1195 удалено; прочие ключи и 22 ноутбука байт-равны; фигуры/report/baseline байт-равны; sha/cache пересчитаны; чтение 512/508; `test_ENV50` и `VIS17` зелёные |
| **VIS-202** — ре-бейзлайн не ослабил стражи | **PASS** | AST: 10 ре-бейзлайн-тестов (включая `test_VIS16.py`) без уменьшения числа `def test_` и без пропавших функций; синтетика/детекторы/токены на месте; реестр 474, порядок VIS-17 → VIS-22 → VIS-25 → VIS-28 → VIS-27 → VIS-18, FROZEN без VIS-27 |

## Что сделано тестером

1. Свой независимый скрипт `site_out/vis27/tmp/tester_verify.py` (ignored; свой детектор по закрытому списку
   §5, свой обход, **не импортирует** `test_VIS27`): шум по 24 ноутбукам и по чтению, база `7cf69d9`, мутанты,
   проекция `1d0c90c..HEAD`, сохранность сводок/PNG, манифесты, `run-outputs.json`, чтение, реестр, AST.
   Результат — `site_out/vis27/tmp/tester_verify_utf8.json`.
2. Прочитаны спека, отчёт кодера, диффы ре-бейзлайнов (`test_VIS09f`, `test_VIS16`, `test_VIS28`), `conftest.py`
   и `figures/build.py` (`_manifest_ok`, `_verify_lesson`, `_cache_key`, `_env_hashes`) — на не-вакуумность.
3. **Найдена дыра в VIS-202 и закрыта:** в `REBASED_TESTS` было 9 файлов, `tests/test_VIS16.py` отсутствовал,
   хотя задача прямо перечисляет его в AST-проверке. Добавлен `tests/test_VIS16.py` (стало 10), плюс проверка
   пина: `"END28 = '76423b4'" in test_VIS16.py` и `env/js/render.js == git show 76423b4:env/js/render.js`.
   Докстринги и `tests/README.md` (9→10) обновлены. Правки только в `tests/test_VIS27.py`, `tests/README.md`,
   `reports/tester-VIS-27.md`.
4. Взяты собственные скриншоты чтения (см. «Визуал»): скрины кодера для l10 сняты не с той страницы.
5. Прогоны — нативно, `.venv-tests`, `TEMP/TMP/TMPDIR=site_out/vis27/tmp`, `PYTHONIOENCODING=utf-8`; логи —
   `site_out/vis27/tmp/tester-logs/*.log` (ignored). Висящего `python -m http.server 8010` до/после не было
   (`Get-CimInstance Win32_Process`), 8765 не трогался, `tmp*` в корне нет.

## VIS-197 — факты

**Детектор (независимый, закрытый список §5):** прогресс/темп `\d+(?:\.\d+)?%\|…\|\s*\d+/\d+\s*\[`,
`\b\d+(?:\.\d+)?(?:it/s|s/it)\b`, `\b\d+it\s*\[`; `\r` в `stream.text`; whitespace-only stream;
`<tqdm`, `ProgressBar`, `<generator object`, `IterableDataset`, `object at 0x…`; `text/plain`,
начинающийся с `<function __main__.`; `UserWarning: Tight layout not applied`.

- **HEAD:** 24 ноутбука, **1793** ячейки → **0** нарушений; 0 вхождений desc-префиксов «Симуляции t-теста»,
  «Симуляции U-теста», «Симуляции бутстрепа», «A/A и A/B симуляции» в outputs.
- **Чтение** (`site_out/vis27-build/env/data/*.json`, 24 занятия) → **0** нарушений; то же в свежей сборке
  фикстуры `built_site` (собирается в tmp заново, не из `site_out`).
- **База `7cf69d9`** (`git show`): **1195** шумовых output-элементов ровно в 10 ячейках —
  l02 [82, 93, 102, 111, 121], l10 [20, 30, 56, 61, 64].
  Классификация «одна категория на элемент»: **1163 progress/темп** (1161 tqdm-чанк l02 + 2 строки темпа l10)
  + **28 whitespace-only** (26 CR-затираний l02 + 2 пустых `\n` l10) + **1 warning** (l02[93]) +
  **3 function-repr** (l10[20,30,56]) = **1195**. (Критерий `\r` совпадает на 1187 элементах, т.к. каждый
  tqdm-чанк содержит `\r`; при классификации по приоритету двойного счёта нет — так же устроен `output_noise_kind` теста.)
- **Мутанты** (на чистой копии): tqdm-строка `Симуляции:  38%|…| 188/500 [..it/s]` → `progress`; `вывод\r` → `CR`;
  `UserWarning: Tight layout not applied…` → `warning`; `<function __main__.plot_x()>` (execute_result) →
  `function-repr`; очищенная ячейка l02[82] → пусто. Детектор не вакуумен.
- **Смысл сохранён дословно** (стдout целевых ячеек l02, чтение == ноутбук): `ccHNAKI-eeR2` — `0.0454`,
  `0.7918`, `0.792`; `wSztvHafQ2z0` — `0.050`, `0.830`, `0.800`; `JNAjYPDtFpqr` — `0.050`, `0.997`;
  `iGIwYXzdEJtL` — `0.052`, `0.941`, `0.780`; `Cqjv9hNrZXpa` — `0.060`, `0.854`, `0.037`, `0.670`.
  PNG-выводы l02 поэлементно равны базе (`Figure size 1600x600`/`2000x600`, 2×/1× PNG на ячейку).
  l10: [20]/[30]/[56] — 1 `display_data` (widget-view + text/plain interactive); [61] stdout
  «экономия на диагонали: от 2.3% до 5.0% от N_max» + plotly; [64] stdout «падение мощности на диагонали
  у θ_MDE: 1.1 п.п.; максимум по карте: 24.5 п.п.» + plotly.

## VIS-198 — факты

**Проекция (`1d0c90c..HEAD`, `git diff --name-only` — 17 файлов, все разрешённые):**
`1. Дизайн…/02…/lecture.ipynb`, `1. Дизайн…/10…/lecture.ipynb`, `figures/l02/manifest.json`,
`figures/l10/manifest.json`, `reports/coder-VIS-27.md`, `tests/README.md`, `tests/test_ENV06.py`,
`tests/test_ENV17.py`, `tests/test_ENV50.py`, `tests/test_ENV57c.py`, `tests/test_VIS09f.py`,
`tests/test_VIS16.py`, `tests/test_VIS17.py`, `tests/test_VIS22.py`, `tests/test_VIS25.py`,
`tests/test_VIS27.py`, `tests/test_VIS28.py`. Ничего вне whitelist (docs/PROGRESS, BACKLOG, спеки, ADR, env/**,
site/**, course_viz/** и т.п.) не тронуто.

- **l02** (изменены ячейки [82, 93, 102, 111, 121]): removed 85 / 1 / 397 / 617 / 88 = **1188**; outputs было→стало
  91→6, 3→2, 403→6, 623→6, 90→2. **l10** (изменены [20, 30, 33, 56, 61, 64]): removed 1/1/1/2/2 = **7** (33 —
  синхронизация из `run-outputs.json`); 2→1, 2→1, 2→1, 4→2, 4→2. Итого **1195**.
- Все не-`outputs` ключи ячеек (`source`, `metadata`, `id`, `cell_type`, `execution_count`) равны базе; верхние
  ключи ноутбуков равны; оставшиеся outputs целевых ячеек поэлементно равны базовым (удаление без переписывания).
  22 других ноутбука (в т.ч. ядро l03/l07/l12/l15/p1/p2) **байт-равны `7cf69d9`**.
- Сериализация: l02 — только CRLF, `\r\n` в конце, roundtrip `json.dumps(indent=1)+LF→CRLF+'\r\n'` байт-в-байт;
  l10 — только LF, `\n` в конце (не двойной), roundtrip `json.dumps(indent=1)+'\n'` байт-в-байт.
- **`figures/`:** `git diff --name-only 7cf69d9 -- figures` = ровно 2 файла (`figures/l02/manifest.json`,
  `figures/l10/manifest.json`); все SVG/PNG/кадры/`run-outputs.json` не в диффе. В манифестах изменены только
  `cache_key`, `notebook_sha256`; `figures`/`interact`/`requirements_sha256`/`tool_sha256`/`docker_image_id`
  равны базе. `_manifest_ok=True`, `_verify_lesson=[]` для l02 и l10; у всех 24 манифестов
  `notebook_sha256 == sha256(файла)` и `cache_key == _cache_key(...)`; `tool_sha256` у всех 24 =
  `732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458`.
- Манифесты: l02 `notebook_sha256 = f6d6eb474290857d357ea04b2d84ef016f7dceddee3322074ea2b7904c56e8ca`,
  `cache_key = 278420068abcb885fdb3db7dc8e87f4461545cc41c8e99479c4fb56d9ce1668e`; l10
  `notebook_sha256 = 88ed807a282155d208392e2a7c4f71e0fc99cd0ec8a93b942b18d7a1fe619052`,
  `cache_key = b124248c73aefbeb9b11f1fc6c4a2c08c1138676de3061786c489a3c898df675` — совпали с файлом и формулой.
- `reports/viz-figures.json` и `tests/fixtures/viz-figures-baseline.json` байт-равны `7cf69d9`;
  `fingerprint_of(load_manifests()) == report['fingerprint']`; totals `lessons_with_figures 23, static_figures 209,
  static_svg 203, static_png_heavy 6, interact_sets 35, interact_frames_svg 400, interact_ref_svg 25, svg_files 1256`
  — прежние.
- **Чтение** (`site_out/vis27-build/env`): 24 занятия, **512** страниц / **508** слайдов, l02 30/28, l10 25/25;
  ячеек l02 149 / l10 72 (в ноутбуках и в чтении), меток `metadata.slideshow` в ноутбуке l02 — **64**;
  outputs целевых ячеек в чтении: l02 [82] 6, [93] 2, [102] 6, [111] 6, [121] 2; l10 [20] 1, [30] 1, [56] 1,
  [61] 2, [64] 2; outputs целевых ячеек и [33] в чтении равны ноутбуку.
- **`l10-recursion-steps` [33]:** id `l10-recursion-steps`, 4 outputs, `outputs == run-outputs.json[33]`
  поэлементно (включая PNG base64), не-`outputs` ключи равны `7cf69d9`; `Figure size` стало
  900x560 / 1200x450 / 1150x900 (было 900x450 / 1200x460 / 1000x720); stdout ячейки равен базе дословно.
  В чтении [33] — те же новые `Figure size`.
- **ENV-151 (не вакуумен):** `compare_run_to_notebook(l10, run)` == `[]`; мутант «старые outputs [33] из
  `7cf69d9`» → `[33] l10-recursion-steps: различаются text/html или text/plain результатов`; мутант stdout
  [61] (`5.0%`→`6.0%`) → `stdout различается`; штатный мутант массивов plotly в `test_ENV50` зелёный. Важно:
  сам `compare_run_to_notebook` **не сравнивает PNG** (только plotly-массивы, stdout, rich text) — синхронизация
  PNG [33] держится строгим `h['outputs'] == run_outs[33]` в `test_VIS27.py` (проекция), а не ENV-151.
- **Границы VIS-202 (выборочно):** `test_VIS16.py` — `END28='76423b4'`, `env/js/render.js` равен снимку `END28`
  (узкий допуск), прочие замороженные пути проверяются `_equal_base_bytes`; `GUARD_ALLOWED['tests/test_VIS09f.py']`
  расширен только 4 узлами (`fn:test_inv_vis130_corpus_filter_facts`, `fn:test_inv_vis130_static_js_and_reading_unchanged`,
  `var:END28`, `doc:module`); `test_VIS28.py` — диапазон `BASE..END28`; в `test_VIS09f.py` статический VIS-130
  сверяет `render.js` со снимком `END28` (read.js — `8ebcf37`), f2-граница — узкий допуск `render.js == END28`.

## VIS-202 — факты (AST по базе `7cf69d9`)

| Файл | `def test_` база → HEAD | пропавших |
|---|---:|---|
| tests/test_VIS09f.py | 19 → 19 | — |
| tests/test_VIS17.py | 10 → 10 | — |
| tests/test_ENV06.py | 12 → 12 | — |
| tests/test_ENV57c.py | 5 → 5 | — |
| tests/test_ENV17.py | 14 → 14 | — |
| tests/test_ENV50.py | 4 → 4 | — |
| tests/test_VIS22.py | 7 → 7 | — |
| tests/test_VIS25.py | 6 → 6 | — |
| tests/test_VIS28.py | 11 → 11 | — |
| tests/test_VIS16.py | 13 → 13 | — |

- Детекторы/синтетика: `test_ENV19_clean_outputs_synthetic`, `_stream_origin` (ENV06) и `output_empty`,
  `empty_outputs`, `_legacy_clean` (ENV57c) — исходники функций равны базе; `test_env177_build_drops_empty_outputs`,
  `test_env177_detector_is_red` на месте (ENV57c 6 passed). ENV17: l13-log 49/24/4 и widget-кейсы 0.02/0.05/50 на
  месте, сняты ровно 2 мёртвых l10-log (`code-heatmap` 57, `code-powerloss-heatmap` 50), исторический
  `parent_commit_is_red` на месте (ENV17 `-k "env_80 or env_81"` 50 passed). ENV50: `_service_function_repr`
  пропускает только `execute_result` с единственным `text/plain` `<function __main__.…>`; stdout, plotly-массивы,
  HTML и обычный text/plain сравниваются (4 passed, включая `test_env151_compare_detects_shifted_arrays`).
  VIS09f: `staticOutputs`, 185 stream-слайдов, `stream_l02=[14,17,18,19,20,21,22,24]`, `stream_l16=[7,13,15]`,
  `2GdBVwDU2DAP`, HTML 114/73, факты 75/2, `expected_only {('l02',14,57),('l10',2,7)}` на месте.
  VIS17: `VIS17_CELL_SHA` — 8 записей, `('10','l10-recursion-steps')` на месте; 5 outputs-only ячеек l10
  принимаются, мутанты source/metadata — красные.
- Реестр: total **474**, блок VIS-27 — 4 строки, порядок `VIS-17, VIS-22, VIS-25, VIS-28, VIS-27, VIS-18`,
  `VIS-27 not in FROZEN`, `registry_problems == []`, `block_problems(env01,'VIS-27') == []`.
- `tests/README.md`: раздел VIS-27 и история правок на месте; тестером добавлены пометки о 10 ре-бейзлайн-тестах
  (включая `test_VIS16.py`) и о лёгком контуре.

## Прогоны (нативно; TEMP/TMP/TMPDIR=site_out/vis27/tmp; логи `site_out/vis27/tmp/tester-logs/`)

| Команда | Итог (дословно последняя строка) |
|---|---|
| `pytest tests/test_VIS27.py -q -m "not slow and not aggregator"` (первый) | `8 passed in 9.92s` |
| `pytest tests/test_VIS27.py -q -m "not slow and not aggregator"` (после правки AST) | `8 passed in 10.01s` |
| `pytest tests/test_VIS09f.py -q -m "not slow and not aggregator"` | `19 passed in 99.19s (0:01:39)` |
| `pytest tests/test_VIS28.py -q` | `12 passed in 49.02s` |
| `pytest tests/test_ENV50.py -q -k env151` | `4 passed, 1 warning in 10.09s` (warning: zmq/ProactorEventLoop в `test_env151_frames_leave_generator_state_untouched`, не дефект) |
| `pytest tests/test_VIS17.py -q -k "vis153 or vis154"` | `3 passed, 7 deselected in 41.34s` |
| `pytest tests/test_ENV57c.py -q` | `6 passed in 44.11s` |
| `pytest tests/test_VIS22.py tests/test_VIS25.py -q -k "vis182 or vis192"` | `2 passed, 11 deselected in 2.92s` |
| `pytest tests/test_ENV06.py -q -k ENV19` | `3 passed, 9 deselected in 8.36s` |
| `pytest tests/test_VIS18.py tests/test_ENV01.py -q -k "vis155 or vis158 or ENV01E"` | `13 passed, 36 deselected in 17.87s` |
| `pytest tests/test_AI_core_untouched.py -q -k vis25` | `1 passed, 84 deselected in 6.52s` |
| `pytest tests/test_ENV17.py -q -k "env_80 or env_81"` | `50 passed in 0.63s` |
| `pytest tests/test_VIS16.py -q -k vis148` (после коммита тестера, чистое дерево) | `2 passed, 11 deselected in 9.75s` |
| `pytest tests/test_VIS27.py -q -m "not slow and not aggregator"` (после коммита тестера) | `8 passed in 10.14s` |

`tests/test_VIS27.py` — **8 тестов** (VIS-197: 3, VIS-198: 3, VIS-202: 2), все зелёные.
Отдельно про `test_VIS16.py -k vis148`: до коммита правок тестера (грязное дерево, `tests/test_VIS27.py`
в unstaged) он падал **не по делу** — `дифф VIS-16 вне разрешённых путей: ['tests/test_VIS27.py']` (страж VIS-16
смотрит unstaged `git diff`); это не регрессия VIS-27: после коммита дерево чистое — `2 passed, 11 deselected
in 9.75s` (лог `vis16_vis148_post.log`). Кодер с чистым деревом получал VIS16 зелёным.

## Визуал

- **Скрины кодера `site_out/vis27-shots/` (20 PNG) — l02 (10) годные:** `l02-cell082/102/111-before` показывают
  красные полосы `Симуляции t-теста/U-теста/бутстрепа: …%|… n/N [..it/s]`, `l02-cell121-before` —
  `A/A и A/B симуляции: …`, `l02-cell093-before` — `UserWarning: Tight layout not applied` + `plt.tight_layout()`;
  на `-after` этого нет, а stdout-сводки и PNG на месте: 082 — `0.052 / 0.941`, парный `0.051`; 102 — `0.050 /
  0.830` (normal) и `0.050 / 0.800` (exp); 111 — `0.060 / 0.854` и `0.037 / 0.670`; 121 — «Сводка по ошибкам:
  Ошибка I рода: 0.0454 (CI: 0.0396, 0.0512) … Мощность: 0.7918 (CI: 0.7805, 0.8031) … эмпирическое α = 0.045 …
  мощность = 0.792» и рисунок; 093 — `0.050 … 0.997` и рисунок. Это подтверждает главное «до/после» VIS-27.
- **Скрины кодера для l10 (10 PNG) невалидны:** `l10-cell020-*`, `l10-cell030-*`, `l10-cell056-*`,
  `l10-cell061-*`, `l10-cell064-*` показывают **страницу l02** (в оглавлении «02. Введение в тестирование гипотез…»,
  слайды 4/15 от l02), а не l10. Причина: `shots_vis27.py` делает `Page.navigate(read.html#l02)` → `…read.html#l10`,
  а `read.js::slug()` читает `location.hash` только при загрузке — смена hash без reload не переключает занятие.
- **Свои скрины тестера — `site_out/vis27-shots/tester/` (20 PNG; ignored)** через `about:blank` перед каждой
  навигацией: `tester_verify`-скрипт `site_out/vis27/tmp/tester_shots.py`. l10-скрины показывают целевые ячейки
  (020 — «1.2.2. Карта CP» с виджетом-слайдером `theta 2.486…`; 056 — «Сравнение методов» с `K=5`; 061 —
  stdout «экономия на диагонали: от 2.3% до 5.0% от N_max» + plotly-heatmap; 064 — аналогично).
  **Пары l10 before/after байт-идентичны (одинаковый sha256):** в чтении l10 визуально нечего было менять —
  tqdm-строки `[61]/[64]` уже отфильтрованы `clean_outputs` при сборке (до VIS-27 в `data` их не было), а
  `execute_result` с `<function __main__.…>` в `[20]/[30]/[56]` рядом с widget-view **не рисуется**:
  `render.js::renderOutputs` считает `hasWidget` по всей ячейке и `renderRich(..., suppressText=hasWidget)`
  подавляет `text/plain` (ENV-05 п.5). Проверено по DOM: `innerText` `#cell-{20,30,56,61,64}` до и после
  совпадает посимвольно (384/438/787/245/276 симв.), `<function` в DOM отсутствует в обоих вариантах.
  l02-скрины тестера (своя прокрутка) тоже подтверждают: 121-after — сводка + рисунок без полос.
- **Вывод по визуалу:** визуально подтверждено «до/после» для l02 (5 ячеек); для l10 в чтении изменений нет
  (и это ожидаемо по сборке), шум `<function>` был только в `data`/ноутбуке, а не в DOM. Заявление спеки §1.4
  «в чтении l10 он виден как pre.output» **не подтвердилось** на текущем `render.js` (ENV-05 п.5 подавляет
  text/plain рядом с widget-view) — факт зафиксирован, инвариант VIS-197 от этого не страдает (в данных чтения
  после чистки 0 шума, outputs [20]/[30]/[56] 2→1). Скрины кодера для l10 стоит заменить/переснять (артефакт
  ignored, на коммит не влияет).

## Расхождения и оценки

1. **`l10-recursion-steps` [33] — синхронизация outputs из `run-outputs.json`** (решение формана, не было в
   исходной спеке): выполнена точно (`outputs == run-outputs[33]`, PNG и `Figure size` новые, stdout и
   source/metadata/execution_count не тронуты); `run-outputs.json` — ignored, не перегенерирован, в git не входит.
   Это же закрыло реальное (не от VIS-27) расхождение ноутбука с артефактом прогона VIS-17 — согласен с оценкой
   кодера. Сравнение ENV-50 `rich()` авто-repr `<function>` пропускает, как предписано спекой.
2. **VIS-130 браузерный (ре-бейзлайн по замеру):** после чистки tqdm-потоков l02[82,102,111] identity
   `staticOutputs` больше не переполняет 02-20; переполнение на 02-22 (stdout-сводка 121) и 02-24 (hero c100),
   сырое число на 02-14, `pre.stream` на 18/20/21 — детектор не вакуумен; тест `test_VIS09f.py` (19 passed)
   это подтверждает. Оценка: законный ре-бейзлайн по факту, не ослабление.
3. **Хвосты VIS-28:** `test_VIS22::vis182`/`test_VIS25::vis192` total 466→474, порядок и FROZEN — зелёные (2 passed);
   `test_VIS28` диапазон BASE..END28 — 12 passed; `test_VIS09f` f2 `render.js` — узкий допуск равенства снимку
   END28 (остальные заморозки строгие) — 19 passed; `test_VIS16` vis148 `render.js` == END28 + узкий
   `GUARD_ALLOWED` — `2 passed, 11 deselected in 9.75s` после коммита тестера (на чистом дереве); `test_VIS25::vis191` узкий допуск
   l10-манифеста. Всё в пределах уточнений формана; шире не ослаблено.
4. **Сырое JSON-сравнение l10 с `run-outputs.json`** (мой скрипт) даёт отличия в [47], [52] (нормализация
   `text/html`/`text/plain` — ENV-50 rich сравнивает по-своему), [61], [64] (в артефакте прогона свежие tqdm-stderr
   потоки, сборка/компаратор их отбрасывают), [20], [30], [56] (авто-repr `<function>`). Компаратор ENV-50 даёт
   `[]`; реальных содержательных расхождений нет.
5. **Скрины кодера l10** — невалидны (страница l02, см. «Визуал»); заменены своими в
   `site_out/vis27-shots/tester/` (ignored). На реализацию/инварианты не влияет.
6. **Спека §1.4**: `<function>` в чтении l10 фактически не отображался (ENV-05 п.5 подавляет `text/plain` рядом
   с widget-view) — «шум в данных чтения» был, «видимый шум в DOM» — нет; выводы VIS-197/198 не меняются.
7. **Дыра теста VIS-202** (9 ре-бейзлайн-тестов без `test_VIS16.py`) — найдена и закрыта тестером; после правки
   `test_VIS27.py` 8 passed. README обновлён (9→10).
8. **Остатки по спеке:** P4 Pandas4Warning и l13 warnings не тронуты; `tqdm` в source 27 ячеек остаётся —
   ловится VIS-197 при повторном сохранении outputs; полный набор/Docker/перевыгонка не запускались.

## Коммит тестера

`VIS-27: тесты VIS-197…VIS-202 и отчёт тестера` — файлы: `tests/test_VIS27.py` (AST + пин VIS16, докстринги),
`tests/README.md` (9→10 + пометка тестера), `reports/tester-VIS-27.md`. Не push.
После этого коммита дерево чистое; контрольные прогоны `test_VIS16.py -k vis148` → `2 passed, 11 deselected in
9.75s` и `test_VIS27.py -q -m "not slow and not aggregator"` → `8 passed in 10.14s` (логи
`site_out/vis27/tmp/tester-logs/vis16_vis148_post.log`, `vis27_post.log`).
