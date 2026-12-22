# VIS-27 — отчёт кодера: сервисные выводы (outputs-only чистка 10 ячеек l02/l10) + каскад

Спека: `specs/VIS-27.md` (вариант A) + уточнение формана (хвосты VIS-28) + решения формана в ходе цикла
(узкий хвост `tests/test_VIS16.py`; синхронизация outputs `l10-recursion-steps` из `figures/l10/run-outputs.json`).
Дата: 2026-12-22. Ветка: `autonomous-merged`. Не пушить.

## Коммиты (тема «VIS-27:»)

| Коммит | Что |
|---|---|
| `6d64804` | outputs-only чистка 10 ячеек l02/l10; манифесты sha/cache; `tests/test_VIS27.py` (VIS-197/198/202); ре-бейзлайн VIS09f/VIS17/ENV06/ENV57c/ENV17/ENV50; хвосты VIS-22/VIS-25/VIS-28 (total 474, END28); `tests/README.md` |
| `2f3d98e` | хвосты по решению формана: outputs `l10-recursion-steps` из `run-outputs.json` (ENV-151), финальный манифест l10; VIS-17 outputs-only для `l10-recursion-steps`; VIS-28-хвосты в `test_VIS16.py` (render.js == END28) и `test_VIS09f.py` (статический/браузерный VIS-130); `test_VIS25.py::test_vis191` — узкий допуск l10-манифеста |
| `42f08ee` | узкий `GUARD_ALLOWED['tests/test_VIS09f.py']` (VIS-130 тесты, `var:END28`, `doc:module`) — хвост VIS-16/VIS-28; END28-комментарий над узлом |

`git diff --numstat 1d0c90c..HEAD`: l02 `1031/6971` (git default alignment; `--patience` даёт **0 вставок / 5940 удалений**
— только удаление output-элементов), l10 `6/50` (6 шумовых строк + обновлённые outputs `l10-recursion-steps`),
`figures/l02/manifest.json` `2/2`, `figures/l10/manifest.json` `2/2`, `tests/README.md` `97/19`, `tests/test_ENV06.py`
`9/9`, `tests/test_ENV17.py` `5/3`, `tests/test_ENV50.py` `20/1`, `tests/test_ENV57c.py` `34/38`, `tests/test_VIS09f.py`
`48/28`, `tests/test_VIS16.py` `12/1`, `tests/test_VIS17.py` `23/6`, `tests/test_VIS22.py` `27/7`,
`tests/test_VIS25.py` `44/12`, `tests/test_VIS27.py` `683/0` (новый), `tests/test_VIS28.py` `27/14`.

## 1. Аудит и чистка (outputs-only)

Проверено на HEAD `7cf69d9` и воспроизведено скриптом `site_out/vis27/tmp/clean_vis27.py` (ignored). Десять ячеек,
удалены ровно сервисные output-элементы; **1195** элементов, как в спеке:

| slug | index | metadata.id | outputs было → стало | удалено | что удалено |
|---|---:|---|---:|---:|---|
| l02 | 82 | `iGIwYXzdEJtL` | 91 → 6 | 85 | 77 progress-чанков tqdm (`Симуляции t-теста: …`), 4 затирания пробелами, 4 `\r` (5789 симв.) |
| l02 | 93 | `JNAjYPDtFpqr` | 3 → 2 | 1 | `stream/stderr` UserWarning Tight layout (188 симв.) |
| l02 | 102 | `wSztvHafQ2z0` | 403 → 6 | 397 | 389 progress-чанков (`Симуляции U-теста: …`), 4 затирания, 4 `\r` (28232 симв.) |
| l02 | 111 | `Cqjv9hNrZXpa` | 623 → 6 | 617 | 609 progress-чанков (`Симуляции бутстрепа: …`), 4 затирания, 4 `\r` (43314 симв.) |
| l02 | 121 | `ccHNAKI-eeR2` | 90 → 2 | 88 | 86 progress-чанков (`A/A и A/B симуляции: …`), 1 затирание, 1 `\r` (6408 симв.) |
| l10 | 20 | `Av2rA3xrM_tL` | 2 → 1 | 1 | `execute_result/text/plain` `<function __main__.plot_cp_heatmap(…)>` (85 симв.) |
| l10 | 30 | `8b4ToC1BUr4u` | 2 → 1 | 1 | `execute_result/text/plain` `<function __main__.plot_ppos(…)>` (66 симв.) |
| l10 | 56 | `code-035` | 2 → 1 | 1 | `execute_result/text/plain` `<function __main__.plot_comparison(…)>` (85 симв.) |
| l10 | 61 | `code-heatmap` | 4 → 2 | 2 | `stream/stderr` `71it [06:57,  5.88s/it]\n` и `\n` (25 симв.) |
| l10 | 64 | `code-powerloss-heatmap` | 4 → 2 | 2 | `stream/stderr` `71it [05:50,  4.93s/it]\n` и `\n` (25 симв.) |

Итого: l02 — 1188 (1161 прогресс-чанк + 26 CR-затираний/`\r` + 1 warning; stream-текста 83 931 симв.), l10 — 7
(3 авто-repr + 2 строки темпа + 2 пустых `\n`; stream-текста 50 симв.), **всего 1195**. Факты совпали со спекой.
Детектор VIS-197 на базе `7cf69d9`: 1163 `progress` + 28 `whitespace-stream` + 1 `warning` + 3 `function-repr` = 1195
ровно в 10 ячейках; на текущих ноутбуках/чтении — 0.

**Сериализация сохранена:** l02 — `json.dumps(ensure_ascii=False, indent=1)` + LF→CRLF + завершающий `\r\n`
(до правки roundtrip байт-в-байт равен 3 557 694 байт; после — 3 338 452); l10 — `+ "\n"` (LF; roundtrip равен
1 386 411 → после чистки 1 385 358 → после sync outputs 1 548 862 байт). После записи проверено: `json.load`
валиден; все ячейки кроме целевых равны базе; у целевых равны все ключи кроме `outputs`, оставшиеся `outputs` —
подпоследовательность базовых; верхние ключи ноутбука равны.

**Сохранено дословно:** все stdout-сводки (включая 0.045/0.05/0.792 и 0.050/0.830, 0.052/0.941/0.780,
0.854/0.670/0.037), все PNG (`image/png`), plotly (`application/vnd.plotly.v1+json`) и widget-view
(`application/vnd.jupyter.widget-view+json`); совпадение с базой проверяется в `tests/test_VIS27.py`
(`test_vis197_reading_data_clean_and_summaries_kept`, `test_vis198_projection_only_outputs_ten_cells`).

## 2. Синхронизация outputs `l10-recursion-steps` из `run-outputs.json` (решение формана)

Причина: VIS-17 перевыполнил source фигурной ячейки l10 (плотные фигуры), `figures/l10/run-outputs.json`
(ignored; mtime 21.12 17:49, перевыгонка VIS-17) содержит свежие outputs, а сохранённые outputs ноутбука — старые.
Сверка всех 32 code-ячеек l10 с `run-outputs.json`: расхождения были только (а) авто-repr `<function __main__.…>`
в [20]/[30]/[56] в свежем артефакте (сервисные, не обновлялись) и (б) реальное расхождение фигурной ячейки
**index 33, id `l10-recursion-steps`**:

- stdout (620 симв.) — идентичен, не менялся;
- `Figure size`: `900x450` → **`900x560`**; `1200x460` → **`1200x450`**; `1000x720` → **`1150x900`**;
- PNG трёх `display_data` — обновлены из `run-outputs.json` (старые байты отличались);
- `source`/`metadata`/`id`/`cell_type`/`execution_count` (None) не тронуты; outputs [20]/[30]/[56] остались
  чистыми (без авто-repr).

Других реальных расхождений фигурных ячеек l10 с run-outputs нет (проверено `test_ENV50.compare_run_to_notebook`
— в `test_VIS27.py` и в `test_ENV50::test_env151_*`; `test_env151_l10_run_outputs_match_stored_notebook` и
`test_env151_compare_detects_shifted_arrays` зелёные). `rich()` не расширялся (ровно по спеке пропускает только
`execute_result` с единственным `text/plain` вида `<function __main__.…>`).

## 3. Манифесты (только `notebook_sha256` и `cache_key`)

`figures/build.py::_cache_key(nb_sha, req_sha, tool_sha, docker_id)`; `docker_id` берётся из уже записанного
манифеста (Docker не нужен); `requirements_sha256=cc94c7c2…c008`, `tool_sha256=732dc7b6…1458`,
`docker_image_id=sha256:b42878a2…e905`, поля `figures`/`interact` не тронуты.

| манифест | было | стало |
|---|---|---|
| l02 `notebook_sha256` | `6a819fe0…a307` | **`f6d6eb474290857d357ea04b2d84ef016f7dceddee3322074ea2b7904c56e8ca`** |
| l02 `cache_key` | `10b6cf35…7134` | **`278420068abcb885fdb3db7dc8e87f4461545cc41c8e99479c4fb56d9ce1668e`** |
| l10 `notebook_sha256` | `b58e843e…90cf` | **`88ed807a282155d208392e2a7c4f71e0fc99cd0ec8a93b942b18d7a1fe619052`** |
| l10 `cache_key` | `3439c469…a598` | **`b124248c73aefbeb9b11f1fc6c4a2c08c1138676de3061786c489a3c898df675`** |

(Промежуточный sha l10 после чистки outputs был `73092c58…5dd1`, cache `d12bf4fa…134c`; после sync outputs —
финальные значения выше.) Проверено `_env_hashes` / `_cache_key` / `_manifest_ok=True` / `_verify_lesson=[]`;
`git diff --name-only 7cf69d9 -- figures` = ровно два `manifest.json`; `reports/viz-figures.json` и
`tests/fixtures/viz-figures-baseline.json` байт-равны `7cf69d9`; `fingerprint_of(load_manifests()) == report['fingerprint']`;
totals `203/197/6/35/400/25/1256/23` (static_svg 203, static_figures 209, static_png_heavy 6, interact_sets 35,
interact_frames_svg 400, interact_ref_svg 25, svg_files 1256, lessons_with_figures 23).

## 4. Тесты

### Новый `tests/test_VIS27.py` (8 тестов; 683 строки)

- **VIS-197:** `test_vis197_no_service_noise_in_all_notebooks` — закрытый детектор `output_noise_kind`: progress
  (`\d+(?:\.\d+)?%\|…\|\s*\d+/\d+\s*\[`, `\b\d+(?:\.\d+)?(?:it/s|s/it)\b`, `\b\d+it\s*\[`), `\r` в stream,
  whitespace-only stream, сервисные repr (`<tqdm`, `ProgressBar`, `<generator object`, `IterableDataset`,
  `object at 0x…`), `<function __main__.` в text/plain, `UserWarning: Tight layout not applied`; 24 ноутбука
  (1793 ячейки) — 0; 0 вхождений desc-префиксов «Симуляции t-теста/U-теста/бутстрепа», «A/A и A/B симуляции».
  `test_vis197_detector_red_on_base_and_mutants` — база `7cf69d9`: 1195 в 10 ячейках (1163/28/1/3); мутанты
  (tqdm-строка, `\r`-затирание, `<function __main__.plot_x()>`, warning) красные; очищенные копии зелёные.
  `test_vis197_reading_data_clean_and_summaries_kept` — сборка rc 0; чтение 512 / колода 508 (l02 30/28, l10 25/25),
  ячеек l02 149 / l10 72, меток l02 64; в чтении 0 шума; outputs целевых ячеек в чтении равны выводам ноутбуков:
  l02 [82,102,111] — 6 (4 stdout + 2 PNG), [93] и [121] — 2 (1 stdout + 1 PNG), l10 [20,30,56] — 1 (widget-view),
  [61,64] — 2 (stdout + plotly); токены `0.045/0.05/0.792/0.050/0.830/0.052/0.941/0.780/0.854/0.670/0.037/2.3%/5.0%/
  1.1 п.п./24.5 п.п.` на месте; outputs `l10-recursion-steps` в чтении = ноутбук (900x560).
- **VIS-198:** `test_vis198_projection_only_outputs_ten_cells` — в l02/l10 изменены только outputs: 10 шумовых
  ячеек (удалено 85/1/397/617/88 и 1/1/1/2/2 = 1195; остальные outputs поэлементно равны базе; source/metadata/id/
  cell_type/execution_count равны) + `l10-recursion-steps` (outputs == run-outputs.json; прочие ключи равны);
  22 других ноутбука (ядро l03/l07/l12/l15/p1/p2) байт-равны `7cf69d9`; ENV-151 сравнение run-outputs ↔ ноутбук — пусто.
  `test_vis198_figures_report_manifests` — figures/отчёт/baseline/манифесты (см. §3). `test_vis198_rebaseline_by_fact`
  — VIS09F_NB_SHA['02'] == sha l02, `_vis130_data_problems` факты 185/75/2, `expected_only` {('l02',14,57),('l10',2,7)},
  stream_l02/l16, HTML 114/73; ENV06 — 0 tqdm/empty/mixed; ENV57c — legacy_empty/empty_in_data/mismatches == 0;
  ENV17 — мёртвых l10-log кейсов нет, l13/widget на месте; ENV50 — `_service_function_repr` и синтетика compare;
  VIS17 — `_notebook_diff_problems(START17, l10)` == [], мутанты source/metadata красные.
- **VIS-202:** `test_vis202_rebaseline_kept_tests_and_detectors` — в 9 ре-бейзлайн-тестах AST-набор `def test_` ⊇ базы
  `7cf69d9`; `test_ENV19_clean_outputs_synthetic`/`_stream_origin` (ENV06) и `output_empty`/`empty_outputs`/
  `_legacy_clean` (ENV57c) байт-равны базе; синтетика ENV57c/ENV06 на месте; l13/widget-кейсы ENV17; сравнения
  stdout/plotly/HTML ENV50; `staticOutputs`, 185/75/2/114/73, `stream_l02`/`stream_l16`, `2GdBVwDU2DAP` VIS09f;
  8 `VIS17_CELL_SHA` и `l10-recursion-steps`; собственный детектор. `test_vis202_registry_block_and_total` —
  блок VIS-27 из 4 строк, порядок VIS-17 → VIS-22 → VIS-25 → VIS-28 → VIS-27 → VIS-18, FROZEN без VIS-27,
  `registry_problems == []`, total 474, `'474'` в test_VIS18.

### Ре-бейзлайн существующих (факты; без удаления проверок/детекторов)

- `tests/test_VIS09f.py`: `VIS09F_NB_SHA['02']` → `f6d6eb47…e8ca`; `_vis130_data_problems` 77→**75**, 5→**2**,
  `expected_only` = {('l02',14,57),('l10',2,7)}; `stream_slides` 185, `stream_l02`/`stream_l16`, 2GdBVwDU2DAP, HTML
  114/73 — без изменений; докстринги/комментарии обновлены. Граничный тест VIS-134 f2 — узкий допуск
  `env/js/render.js` как изменённого VIS-28 (14e31fa) при равенстве снимку `END28=76423b4` (прочие f2-заморозки
  байт-равны, проверка не удалена). VIS-130 статический — эталон render.js = снимок `END28` (read.js — `8ebcf37`),
  мутанты красные. VIS-130 браузерный — факт после VIS-27: identity staticOutputs больше не переполняет 02-20
  (tqdm-потоки l02[82,102,111] вычищены); не-вакуумность: сырое число на 02-14, pre.stream на 18/20/21,
  переполнение 02-22 (stdout-сводка 121) и 02-24 (hero c100) — замерено Chrome.
- `tests/test_VIS17.py`: `VIS27_L10_OUTPUT_CELLS = {Av2rA3xrM_tL, 8b4ToC1BUr4u, code-035, code-heatmap,
  code-powerloss-heatmap}` — `diff == {'outputs'}` при неизменном source; у `l10-recursion-steps` allowed =
  {source, outputs} (source по-прежнему == `VIS17_CELL_SHA`); `want_n`/`n_changed` +5 для key='10';
  `VIS17_CELL_SHA` (8) не тронут; комментарии/докстринги обновлены.
- `tests/test_ENV06.py`: `removed["tqdm"] == []`, `removed["empty"] == []`; `removed["warnings"] == 2` (l13),
  `meaningful == []`, `mixed == []`, `hidden == 0`; `test_ENV19_clean_outputs_synthetic` и `_stream_origin` не тронуты
  (проверено AST-равенством в test_VIS27).
- `tests/test_ENV57c.py`: `legacy_empty == []`, `empty_in_data == []`, `mismatches == []`, `raw == {}`;
  `test_env177_detector_is_red` переписан на синтетику (tqdm + `\n` после него, пустой display_data, пустой error,
  непустые/не-текстовые контроли) без опоры на корпус; `_legacy_clean`/`empty_outputs`/`output_empty` не тронуты.
- `tests/test_ENV17.py`: удалены 2 мёртвых параметра `("log","10",("code-heatmap","57"))`,
  `("log","10",("code-powerloss-heatmap","50"))`; 9 кейсов на месте; в историческом
  `test_env_80_detector_parent_commit_is_red` l10-пары обновлены по факту (tqdm-строки вычищены; старый numcheck
  по-прежнему красный на авто-repr виджетов: `("8b4ToC1BUr4u","0.05")`, `("Av2rA3xrM_tL","2.4864748605243863")`,
  `("code-035","50")`).
- `tests/test_ENV50.py`: `FUNCTION_REPR_RE`/`_service_function_repr`; `rich()` пропускает `execute_result` с
  единственным `text/plain` вида `<function __main__.…>` и в stored, и в fresh; stdout/plotly/HTML/иной text/plain
  сравниваются как прежде; перевыгонка не делалась.
- **Хвосты после VIS-28:** `tests/test_VIS22.py::test_vis182_cascade_boundaries_adr` — total 466→**474**, порядок
  с VIS-28/VIS-27, FROZEN без VIS-22/27/28, `'474'` в test_VIS18; допуск outputs-only 5 ячеек l02 в слое VIS-25
  (у `ccHNAKI-eeR2` — вместе с меткой VIS-25 slideshow), frozen `env/js/render.js` == снимок `END28`.
  `tests/test_VIS25.py::test_vis192_boundaries_registry_adr` — total 474, порядок, FROZEN, `'474'`; `_changed`
  «1. Дизайн…» == `{l02, l10}`; frozen env — только `env/css/app.css` и `env/js/render.js` (оба == `END28`).
  `tests/test_VIS25.py::test_vis191_freshness_and_browser` — узкий допуск: в `figures/l10/manifest.json` изменены
  только `notebook_sha256`/`cache_key` (сверяется с файлом и `_cache_key`; `figures`/`interact`/tool/req/docker равны
  базе); остальные 22 манифеста байт-равны `65f83cd`.
  `tests/test_VIS28.py::test_vis200_scope_diff_and_frozen_bytes` — диапазон `BASE..END28` (`END28='76423b4'`):
  дифф ⊆ ALLOWED_RX, 24 ноутбука в диапазоне не тронуты (снимок END28 == BASE), figures/`FROZEN_PATHS` пусты;
  render.js/app.css разобраны по снимку `END28`, а текущие файлы обязаны быть равны `END28` (заморожены после);
  test_ENV66 — 4 строки диффа в диапазоне.
  `tests/test_VIS16.py::test_inv_vis148_boundaries_and_frozen_areas` — узкий допуск VIS-27: `env/js/render.js`
  равен снимку `END28` (изменён VIS-28; прочие замороженные пути байт-равны `BASE`); `GUARD_ALLOWED['tests/test_VIS09f.py']`
  дополнен узкими узлами `fn:test_inv_vis130_corpus_filter_facts`, `fn:test_inv_vis130_static_js_and_reading_unchanged`,
  `var:END28`, `doc:module` (страж `_guard_change_problems` остаётся красным на любых иных правках).
- `tests/README.md`: раздел «VIS-27 …» + история правок VIS-27.

## 5. Сборка, чтение, скриншоты

`SITE_BUILD_DIR=site_out/vis27-build python site/build_site.py` → rc 0, `env: lessons 24, slides 512` (24 занятия,
playbook 5, bank 9). `site_build/` не трогал (снимок «до» оставлен как есть для скриншотов).

- чтение **512**, колода **508**; l02 30/28, l10 25/25; ячеек l02 149, l10 72; меток l02 64.
- l02 outputs целевых ячеек в чтении: [82] 6, [93] 2, [102] 6, [111] 6, [121] 2 (было 83, 3, 395, 615, 88).
- l10: [20]/[30]/[56] 2→1 (widget-view); [61]/[64] 2 (stdout + plotly); `l10-recursion-steps` [33] — 4 outputs
  с обновлёнными `Figure size` (900x560/1200x450/1150x900).
- в данных чтения по всем 24 занятиям детектор VIS-197 — 0 нарушений.

Скриншоты (headless Chrome по CDP, 1280×900, light; свои `_static_server` на эфемерных портах; сервер 8765 не
трогался, висящего `python -m http.server 8010` перед запуском не было) — `site_out/vis27-shots/` (ignored):
`l02-cell{082,093,102,111,121}-{before,after}.png`, `l10-cell{020,030,056,061,064}-{before,after}.png` (20 файлов).
«До» — из `site_build/env` (снимок до чистки: l02 [82]=83, [102]=395, [111]=615, [121]=88; l10 [20/30/56]=2),
«после» — из `site_out/vis27-build/env`. На «до» видны полосы tqdm `Симуляции t-теста: …%|…| n/N [..it/s]` и
`A/A и A/B симуляции: …`, на «после» их нет, сводки и рисунки на месте; в l02-cell121-after видны сводка
`Ошибка I рода: 0.0454 … Мощность: 0.7918 … α = 0.045 … мощность = 0.792` и PNG.

## 6. Прогоны (нативно, `.venv-tests`, `PYTHONIOENCODING=utf-8`, `TEMP/TMP/TMPDIR=site_out/vis27/tmp`)

После финальных коммитов (`42f08ee`, рабочее дерево чистое):

- `pytest tests/test_VIS27.py -q` → `8 passed in 10.76s`.
- `pytest tests/test_VIS27.py tests/test_VIS28.py tests/test_VIS09f.py tests/test_VIS22.py tests/test_VIS25.py
  tests/test_VIS16.py tests/test_VIS17.py tests/test_ENV50.py -q -k "vis197 or vis198 or vis202 or vis199 or vis200
  or vis201 or vis130 or vis132 or vis133 or vis128 or vis131 or vis144 or vis145 or vis146 or vis134 or vis182 or
  vis188 or vis189 or vis190 or vis191 or vis192 or vis153 or vis154 or env151 or vis148 or vis147 or vis150"`
  → `58 passed, 21 deselected, 1 warning in 232.38s (0:03:52)`.
  (В том числе: VIS-27 8; VIS-28 12; VIS-09f 19; VIS-22 vis182; VIS-25 vis188–vis192 4; VIS-17 vis153+vis154 2;
  VIS-16 vis147/vis148/vis150; ENV-50 env151 4.)
- `pytest tests/test_ENV57c.py -q` → `6 passed in 41.47s`.
- `pytest tests/test_ENV17.py tests/test_ENV06.py tests/test_VIS18.py tests/test_ENV01.py
  tests/test_AI_core_untouched.py -q -k "env_80 or env_81 or ENV19 or vis155 or vis158 or ENV01E or vis25"`
  → `67 passed, 129 deselected in 21.56s`.

(Полный набор тестов, Docker, перевыгонка фигур, Run All ноутбуков не запускались.)

## 7. «Не ослаблено»

- Ре-бейзлайн — только факты и узкие исключения; ни один `def test_` не удалён и не уменьшился (AST-проверка в
  `test_VIS27.py`); синтетические тесты/детекторы ENV06, ENV57c, ENV17 (l13-log, widget), ENV50 (stdout, plotly
  arrays, HTML, обычный text/plain), VIS09f (`staticOutputs`, 185, `stream_l02/l16`, `2GdBVwDU2DAP`, 114/73),
  VIS17 (8 `VIS17_CELL_SHA`, `l10-recursion-steps`, source-пины) — на месте; `_stream_origin`, `_legacy_clean`,
  `empty_outputs`, `output_empty`, `test_ENV19_clean_outputs_synthetic`, `test_env177_build_drops_empty_outputs`
  байт-равны базе `7cf69d9`.
- Детектор VIS-197 — в новом тесте, на базе `7cf69d9` красный (1195), на мутантах красный, на текущих — 0.
- Реестр/ALLOWED_RX/METHOD-пины не трогались кодером (сделаны форманом в `1d0c90c`: блок VIS-27 из 4 строк,
  порядок VIS-17 → VIS-22 → VIS-25 → VIS-28 → VIS-27 → VIS-18, FROZEN без VIS-27, total 474).
- В test_VIS16 стражи остаются строгими: `_guard_change_problems` по GUARD_ALLOWED (добавлены только 4 узла
  test_VIS09f), `_equal_base_bytes` для всех прочих замороженных путей, render.js — пин `END28`.
- `rich()` ENV50 не расширялся; `rich()` пропускает только авто-repr `interact`.

## 8. Расхождения с текстом спеки / решения формана (факт)

1. **run-outputs.json ↔ l10**: спека (§3.3.6) ожидала единственное расхождение — авто-repr `<function …>` (3 ячейки).
   Факт: до VIS-27 в локальном ignored `figures/l10/run-outputs.json` (перевыгонка VIS-17) уже лежали новые
   `Figure size` для `l10-recursion-steps`, а сохранённые outputs ноутбука были старые (VIS-17 менял только source) —
   это НЕ от VIS-27 и было бы красным на `7cf69d9`. Решение формана: синхронизировать outputs
   `l10-recursion-steps` из run-outputs (сделано, §2); ENV-151 зелёный (4 passed).
2. **`test_VIS09f.py` VIS-130 статический**: спека считала, что проходит; факт — после VIS-28 render.js ≠ `8ebcf37`.
   Решение (по принципу уточнения формана про render.js): эталон render.js для исторической проверки — снимок `END28`
   (`read.js` — по-прежнему `8ebcf37`); мутанты красные.
3. **`test_VIS09f.py` VIS-130 браузерный**: после чистки tqdm-потоков `l02[82,102,111]` identity staticOutputs
   больше не переполняет 02-20; замер: переполнение на 02-22 (stdout-сводка 121) и 02-24 (hero c100), сырое число на
   02-14, pre.stream на 18/20/21. Детектор пере-бейзлайнен по замеру, остаётся не вакуумным.
4. **Хвосты, не названные в уточнении формана, но задетые VIS-28/VIS-27** (все исправлены узко, §4):
   `test_VIS25::test_vis191` (l10-манифест), `test_VIS16::test_inv_vis148_boundaries_and_frozen_areas`
   (render.js == BASE → == END28 + `GUARD_ALLOWED` test_VIS09f), `test_VIS17::test_vis153_report_baselines_preview`
   (через test_VIS16 — стал зелёным), `test_ENV17::test_env_80_detector_parent_commit_is_red` (l10-пары: tqdm-строки
   `code-heatmap` вычищены, старый numcheck красный на виджетах).
5. **Порядок удалённых элементов в спеке VIS-198** «(85/397/617/88/2/2/1/1/1/1)» — это мультимножество; фактически
   l02: 85 (82), 1 (93), 397 (102), 617 (111), 88 (121); l10: 1, 1, 1 (20/30/56), 2, 2 (61/64). Сумма 1195.
6. **P4 Pandas4Warning / l13 warning** — не входят в VIS-27, не трогались (как в спеке).
7. Остаток риска (как в спеке): `tqdm` в source остаётся (27 ячеек); повторный `Run All` + сохранение outputs
   снова принесёт бары — ловится тестом VIS-197; системное расширение `PROGRESS_LINE` — отдельная задача на `env/**`.
8. `site_build/` (рабочий, 8765) не пересобирался — пересоберёт форман после закрытия; наша сборка —
   `site_out/vis27-build/` (rc 0); `figures/l10/run-outputs.json` не перегенерировался и не коммитился.
