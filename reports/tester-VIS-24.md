# Тестер VIS-24 — χ² на 02-19: читаемость после выноса легенд

Дата: 2026-12-23. База: `e0466f4e`. Коммит реализации: `5d011537` (+`VIS-24: test_VIS22 — outputs χ²-ячейки…`).
Спека: `specs/VIS-24.md`. Тест: `tests/test_VIS24.py` (9 тестов: VIS-185 — 4, VIS-186 — 4, служебный guard).
Окружение: `.venv-tests\Scripts\python.exe -m pytest … -p no:cacheprovider`, `PYTHONUTF8=1`,
`TEMP/TMP/TMPDIR=site_out\v24t`; Docker-перевыгонка — системный `py -3.13`, `TEMP=C:\v24t`.

## 1. Что проверено (инвариант → тест)

| инвариант | тест | что утверждает |
|---|---|---|
| VIS-185(a–c) | `test_vis185_chi2_figure_aspect_fonts_legends_render` | light+dark: aspect ∈ [2,9; 3,1] (факт 3,0024 = viewBox 1624,16×540,96), `min(font-size)` = 21,142944 ≥ 13, VIS-6 = 13,018 ≥ 13; `_vis185_svg_problems` == [] (3 оси, 3 легенды, `geometry_problems` пуст, легенды вне clipPath-осей, подписи == `WANT_LEGENDS` VIS-181); размер на слайде по CSS-формуле 1421,3×473,4 canvas-px (≥ 60 % ширины тела; 55 % высоты), min-кегль при 1280×900 = 12,33 CSS px ≥ 10; sha == NEW_FIG; ключевые тексты панелей/легенд на месте |
| VIS-185 детекторы | `test_vis185_detectors_narrow_font_legend_axes` | суженный viewBox (×0,6) → красный; `font-size: 12` → красный (min_font); подмена «Ожидание (контроль)» → красный (подписи); первая clipPath-ось растянута до полосы легенды → красный («пересекает оси») |
| VIS-185(d) | `test_vis185_layout_hero_deck_unchanged` | `built_site`: `_layout_problems` == []; 28 слайдов 02; слайд 19 = text/1/432 и ячейки [JzbqcXGjUnYb, vis25-02-chi2, JNAjYPDtFpqr]; layouts 02 == VIS-25 LAYOUTS; layouts корпуса 161/297/32/19 (509); герои == 19 (список VIS-25, χ² нет); `_recompute_layouts` == данным по всем 24; `figure_aspects[0]` ≈ 3,0024, `figure_min_fonts` ≥ 13; deck-digest 02 == `3bbb240a…` и при базовом source χ²-ячейки == эталону dd16765 `9d3511c4…` |
| VIS-186(a) | `test_vis186_manifest_l02_fresh_only_chi2_changed` | l02-манифест свежий (`_manifest_ok`, `_verify_lesson` == [], notebook_sha256 == sha ноутбука == `6d3a7e9d…`, cache_key == `4cd73b8c…`); tool/req/docker как в базе; изменились sha ровно JNAjYPDtFpqr light `6e87f533…` / dark `3afcbd42…` (OLD → NEW); прочие 23 фигуры, interact и манифесты 23 других занятий byte-equal `e0466f4e` |
| VIS-186(b,c) | `test_vis186_report_baselines_preview` | report sha == `a3bba70f…`, preview sha == `c1191e8b…`, fingerprint == `_facts.report_fingerprint()` == `d6eef311…`; totals 212/206/6/35/400/25/1262/23; violations 140/375, 40/42, 0/0, 9, 0; `lessons.l02.aspect_non_d3` == базе (χ² остаётся в D3); baseline sha == `c722824e…`, `after == 'VIS-24'`, violations == отчёту, `ratchet_problems` == []; пилотная база byte-equal; `preview == build_preview.render()`, `preview_problems == []`; детекторы превышения базы/fingerprint → красные |
| VIS-186(d) | `test_vis186_registry_vis24_block_and_frozen` | 502 уникальных rx, `ALLOWED_RX` == `flatten(BLOCKS)`; блок VIS-24 = 4 rx перед VIS-18; хвост `[-1]=VIS-18, [-2]=VIS-24, [-3]=VIS-23, [-4]=VIS-29, [-5]=VIS-30`; FROZEN == 439 исторических без VIS-24; `test_ENV01E` зелёный |
| VIS-186(e) | `test_vis186_boundaries_only_vis24_paths` | дифф от `e0466f4e` ⊆ `ALLOWED_RX` (без `ACCOUNTING_PATHS`); 25 замороженных путей byte-equal; ядро 03/07/12/15/П1–П2 byte-equal; в ноутбуке 02 изменена ровно source-ячейка JNAjYPDtFpqr (diff == {'source'}, sha == `c5936eae…`), прочие ячейки byte-equal; в source есть `figsize=(21.5, 6)`, `bbox_to_anchor=(0.5, -0.52)`, `fontsize=0.9 * plt.rcParams['legend.fontsize']`; детекторы: c100-light и env/build.py вне whitelist → красные; мутант source → sha не совпал; ADR 0047 ревизия 23 + 'VIS-24'; `tests/test_VIS24.py` в tests/README |
| VIS-186(f) | `test_vis186_no_weakening_vs_base` | все базовые test-файлы на месте; в изменённых test-файлах наборы `test_*` ⊇ базы `e0466f4e`; суммарное число test-функций ≥ базы; VIS-151…154 в test_VIS17; `geometry_problems` жив; VIS-181/WANT_LEGENDS в test_VIS22 |
| Guard | `test_facts_placeholder_guard` | факты NEW_FIG/OLD_FIG/REPORT_SHA/PREVIEW_SHA/REPORT_FP/BASELINE_SHA/VIS24_CELL_SHA/NB02_SHA — 64-hex; `report_fingerprint() == REPORT_FP` |

## 2. Логи (нативные прогоны, последние строки)

```
.venv-tests\Scripts\python.exe -m pytest tests/test_VIS24.py -q -p no:cacheprovider
  ..........                                                               [100%]
  9 passed in 66.27s (0:01:06)

.venv-tests\Scripts\python.exe -m pytest tests/test_VIS30.py -q -p no:cacheprovider
  7 passed in 22.72s

.venv-tests\Scripts\python.exe -m pytest tests/test_VIS29.py -q -p no:cacheprovider
  6 passed in 7.93s

.venv-tests\Scripts\python.exe -m pytest tests/test_VIS18.py -q -m "not slow and not aggregator" -p no:cacheprovider
  24 passed in 31.81s

.venv-tests\Scripts\python.exe -m pytest tests/test_VIS23.py -q -p no:cacheprovider
  9 passed in 55.86s

.venv-tests\Scripts\python.exe -m pytest tests/test_VIS17.py -q -m "not slow and not aggregator" -p no:cacheprovider
  10 passed in 87.64s (0:01:27)

.venv-tests\Scripts\python.exe -m pytest tests/test_ENV01.py -q -k ENV01E -p no:cacheprovider
  2 passed, 23 deselected in 1.66s

.venv-tests\Scripts\python.exe -m pytest tests/test_VIS07.py -q -m "not slow and not aggregator" -k "not verify" -p no:cacheprovider
  24 passed, 6 deselected in 16.93s

.venv-tests\Scripts\python.exe -m pytest tests/test_VIS16.py -q -m "not slow and not aggregator" -p no:cacheprovider
  13 passed in 40.17s

.venv-tests\Scripts\python.exe -m pytest tests/test_VIS27.py -q -m "not slow and not aggregator" -p no:cacheprovider
  8 passed in 16.63s

.venv-tests\Scripts\python.exe -m pytest tests/test_VIS26.py tests/test_VIS26_01.py tests/test_VIS26_03.py \
  tests/test_VIS26_04.py tests/test_VIS26_05.py tests/test_VIS26_06.py tests/test_VIS26_16.py -q -p no:cacheprovider
  34 passed in 223.07s (0:03:43)

.venv-tests\Scripts\python.exe -m pytest tests/test_ENV33.py tests/test_ENV06.py -q -p no:cacheprovider
  34 passed in 12.31s

.venv-tests\Scripts\python.exe -m pytest tests/test_AI_core_untouched.py -q -p no:cacheprovider -k \
  "vis22_pinned or vis25_pinned or vis09c_pinned or vis09f_pinned or vis08a_pinned or vis17_pinned or vis20_pinned or core_bytes"
  11 passed, 76 deselected in 50.41s

.venv-tests\Scripts\python.exe -m pytest tests/test_VIZ_figures.py -m slow -k report_rebuild -q -p no:cacheprovider
  1 passed, 44 deselected in 2.37s

python figures/viz/build_preview.py
  figures/viz/preview.html: 25232 байт, 77 пар light/dark

SITE_BUILD_DIR=site_out/vis24-build python site/build_site.py
  env: lessons 24, slides 512
```

### Пре-существующие красные (не VIS-24; воспроизведены)

```
.venv-tests\Scripts\python.exe -m pytest tests/test_VIS25.py -q -m "not slow and not aggregator" -p no:cacheprovider
  1 failed, 5 passed in 38.86s
  FAILED tests/test_VIS25.py::test_vis191_freshness_and_browser — AssertionError: l02-00
  (нет ignored site_out/vis25-shots/l02-00-light.png; не пересоздавались)
  до браузерной части: ветка l10 в test_VIS25 приведена к факту VIS-23 (l10-шаг 2 + тайминги interact) —
  ранее падала на figures/l10/manifest.json (VIS-23 не обновил ветку)

.venv-tests\Scripts\python.exe -m pytest tests/test_VIS22.py -q -m "not slow and not aggregator" -p no:cacheprovider
  1 failed, 6 passed in 86.31s
  FAILED tests/test_VIS22.py::test_vis181_browser_figures_and_screenshots — ('l02-16', 'light'):
  нет ignored site_out/vis22-shots/*.png (не пересоздавались)
```

Замечено и исправлено узко по фактам VIS-23 (без ослабления): пакеты `test_VIS26_*` и `test_VIS25` не были
ре-бейзлайнены после VIS-23 (baseline `after`, l10-манифест/l10 в boundary). Подробности — в
`reports/coder-VIS-24.md` §4.

`test_VIS09f.py` (бонус): 18 passed, 1 failed — `test_inv_vis134_boundary_task_diff_and_frozen_corpus`:
`site/build_site.py` изменён README-PR (пре-существующее, вне VIS-24).

## 3. Визуальная проверка (Chrome headless, 1280×900, обе темы)

Скриншоты: `site_out/vis24-shots/l02-19-chi2-light.png`, `…-dark.png`; факты — `site_out/vis24-shots/facts.json`.
- light: `layout=text`, `fill=0,961`, `numText="20 / 28"`, заголовок слайда «χ²-тест», 4 тезиса;
  `img` = **939,45 × 312,91 CSS px** (1409,2 × 469,4 canvas-eq; 77,3 % ширины тела 1824 canvas-px);
  min-кегль на слайде = 21,143 × 939,45 / 1624,16 = **12,23 CSS px** (порог ≥ 10); `katexCount=5`, minNonScript=20.
- dark: те же панели и подписи цветами тёмной темы; легенды под осями, раздельно; налезаний/обрезки нет.
- Легенды: 3 группы, bbox в SVG `legend_1 [15,5; 444,5; 564,6; 495,4]`, `legend_2 [652,6; 443,5; 951,0; 464,7]`,
  `legend_3 [1016,8; 444,2; 1606,5; 525,6]` — зазоры 88 / 66 pt; клип-оси y 115,5…327,0 — пересечения нет;
  подписи осей («Категория», «Значение p-value») не накрыты.

Итог: VIS-185/186 подтверждены; не-блокирующие пре-существующие красные — только ignored-снимки и VIS-09f
(README-PR).
