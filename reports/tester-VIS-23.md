# Тестер VIS-23 — проверка инвариантов VIS-183/VIS-184

Дата: 2026-12-23. Спека: `specs/VIS-23.md`. Тест: `tests/test_VIS23.py` (9 тестов). Среда: нативно
`.venv-tests\Scripts\python.exe -m pytest`, `PYTHONUTF8=1`, `TEMP/TMP/TMPDIR=site_out\v23t`, `-p no:cacheprovider`.
Docker-pytest и полный набор не запускались.

## 1. Соответствие «инвариант → тест»

| инвариант | тест(ы) | что проверяется |
|---|---|---|
| VIS-183(a,b) | `test_vis183_step2_aspect_d3_fonts_and_steps_unchanged` | `l10-recursion-steps-2` light+dark: aspect ∈ [2,9; 3,1] (факт 3,0133), `min(font-size)` ≥ 13,0 (13,026), VIS-6 `max×900/viewBox` ≥ 13 (26,23); шаги 1/3 byte-equal базе b682209; шаг 2 изменён, sha == пину `NEW_STEP2`; тексты «Efficacy/Futility/Шаг 2» на месте |
| VIS-183(c) | `test_vis183_geometry_no_overlap_and_detectors` | `test_VIS17.geometry_problems` для шага 2 light+dark == [] (тексты внутри viewBox, однострочные на одной базовой линии не пересекаются); все needle-тексты; детекторы: суженный viewBox → непустые проблемы и aspect вне D3 |
| VIS-183(d,e) | `test_vis183_built_data_fonts_aspects_layouts_heroes(built_site)` | сборка rc 0; `figure_min_fonts` (3 значения ≥ 13,0), `figure_aspects` (3, равны SVG с точностью 1e-3, второе ∈ [2,9; 3,1]); `_layout_problems == []`; layouts 161/297/32/19 (509), герои 19, `l10[13]` — columns, `_recompute_layouts` совпадает |
| VIS-184(a) | `test_vis184_manifest_l10_fresh_and_only_step2_changed` | `_manifest_ok`, `_verify_lesson == []`, `notebook_sha256` == ноутбуку, `cache_key` пересчитан, tool/requirements/docker прежние; изменились sha ровно `l10-recursion-steps-2` light+dark (== пины, != базе); шаги 1/3 и interact byte-equal; 23 прочих манифеста byte-equal базе |
| VIS-184(b,c) | `test_vis184_report_baselines_preview` | отчёт: sha256 == пину, fingerprint == `_facts.report_fingerprint()` == пину, totals 212/206/6/35/400/25/1262/23, violations: static 140, interact 375, foreign 40/42, kegel 0/0, duplicate 9, missing 0, `lessons.l10.aspect_non_d3 == 0`; база `after == 'VIS-23'`, violations == отчёту, `ratchet_problems == []`; пилотная база byte-equal; preview == `render()` и `preview_problems == []`; детекторы: static 141 → ratchet красный, foreign 41 → красный, fingerprint `0…0` != пересчёт |
| VIS-184(d) | `test_vis184_registry_vis23_block_and_frozen` | `registry_problems == []`, `allowed_rx_of == flatten(BLOCKS)`, 498 уникальных, блок `VIS-23` = 4 rx, хвост `[-1]=VIS-18`, `[-2]=VIS-23`, `[-3]=VIS-29`, `[-4]=VIS-30`, `block_problems(VIS-23) == []`; FROZEN == дедупликация ALLOWED_RX f4a19f6 (439), без VIS-23; `test_ENV01E_diff_within_whitelist()` зелёный |
| VIS-184(e) | `test_vis184_boundaries_only_vis23_paths` | дифф b682209..рабочее дерево ⊆ `ALLOWED_RX` VIS-23; замороженные 20 файлов byte-equal; ядро 03/07/12/15/П1–П2 byte-equal; ноутбук 10: изменена только ячейка `l10-recursion-steps`, `diff <= {'source'}`, sha == `VIS23_CELL_SHA`, прочие ячейки byte-equal; `figsize=(13.9, 4.5)` есть, `(12.0, 4.5)` нет; детекторы: `figures/l06/...`/`env/build.py` вне whitelist, возврат figsize → sha != VIS-23; ADR ревизия 23 и упоминает VIS-23 |
| VIS-184(f) | `test_vis184_no_weakening_vs_base` | ни один `tests/test_*.py` базы не удалён; сумма test-функций корпуса не меньше базы; в каждом изменённом test-файле набор test-функций ⊇ базы b682209; в `test_VIS17.py` живы VIS-151/152/153/154 и `geometry_problems` |
| служебное | `test_facts_placeholder_guard` | пины `NEW_STEP2`/`REPORT_SHA`/`PREVIEW_SHA`/`REPORT_FP` заполнены (не None/не короче 64 hex); `_facts.report_fingerprint() == REPORT_FP` |

Ключевые числа в тестах — только из вывода кода/сборки: aspect/`min_font`/viewBox — из SVG; `figure_*` — из
`built_site`; sha/fingerprint/totals/violations — из манифеста/отчёта/`_facts`; факты перевыгонки — из
`figures/l10/manifest.json` и `reports/viz-figures.json` (пины `NEW_STEP2`, `REPORT_SHA`, `REPORT_FP`).
Проверка «VIS-1…182 не ослаблены» — по AST-множествам test-функций базы `b682209` и по живым детекторам VIS-17.

## 2. Логи прогонов (последние строки)

```
$ .venv-tests\Scripts\python.exe -m pytest tests/test_VIS23.py -q -p no:cacheprovider
.........                                                                [100%]
9 passed in 47.00s

$ .venv-tests\Scripts\python.exe -m pytest tests/test_VIS17.py -q -m "not slow and not aggregator" -p no:cacheprovider
..........                                                               [100%]
10 passed in 81.49s (0:01:21)

$ .venv-tests\Scripts\python.exe -m pytest tests/test_VIS18.py -q -m "not slow and not aggregator" -p no:cacheprovider
........................                                                 [100%]
24 passed in 30.70s

$ .venv-tests\Scripts\python.exe -m pytest tests/test_VIS30.py -q -p no:cacheprovider
.......                                                                  [100%]
7 passed in 20.64s

$ .venv-tests\Scripts\python.exe -m pytest tests/test_VIS29.py -q -p no:cacheprovider
......                                                                   [100%]
6 passed in 5.71s

$ .venv-tests\Scripts\python.exe -m pytest tests/test_ENV01.py -q -k ENV01E -p no:cacheprovider
..                                                                       [100%]
2 passed, 23 deselected in 1.43s

$ .venv-tests\Scripts\python.exe -m pytest tests/test_VIS07.py -q -k "not verify" -p no:cacheprovider
........................                                                 [100%]
24 passed, 6 deselected in 16.81s

$ .venv-tests\Scripts\python.exe -m pytest tests/test_VIS16.py -q -m "not slow and not aggregator" -p no:cacheprovider
.............                                                            [100%]
13 passed in 38.57s

$ .venv-tests\Scripts\python.exe -m pytest tests/test_VIS27.py -q -m "not slow and not aggregator" -p no:cacheprovider
........                                                                 [100%]
8 passed in 18.45s

$ .venv-tests\Scripts\python.exe -m pytest tests/test_VIS30.py tests/test_VIS29.py tests/test_ENV01.py -k "not ENV01E" -q -p no:cacheprovider
....................................                                     [100%]
36 passed, 2 deselected in 94.83s (0:01:34)

$ .venv-tests\Scripts\python.exe -m pytest tests/test_VIZ_figures.py -m slow -k report_rebuild -q -p no:cacheprovider
.                                                                        [100%]
1 passed, 44 deselected in 1.71s
```

`tests/test_VIS22.py -q -m "not slow and not aggregator"`: **6 passed, 1 failed** —
`test_vis181_browser_figures_and_screenshots` падает на `site_out/vis22-shots/l02-16-light.png is_file()`:
нужны ignored-снимки браузерного прогона VIS-22, которых в этой среде нет; к диффу VIS-23 отношения не
имеет (тест не касается l10/отчёта/реестра; до VIS-23 в этом дереве снимков тоже не было).

## 3. Детекторы (проверено, что краснеют)

- VIS-183: `_narrow_viewbox` (0,6×) → `geometry_problems` непуст и aspect вне [2,9; 3,1].
- VIS-184: возврат `figsize=(12.0, 4.5)` в source → sha != `VIS23_CELL_SHA`; путь `figures/l06/...` и
  `env/build.py` вне whitelist; `aspect_non_d3.static = 141` → `ratchet_problems` непуст; `foreign_color 41` →
  непуст; fingerprint `0…0` != пересчёту; суженный/чужой viewBox шага 1/3 → byte-equality к базе красное.
- Реестр: `registry_problems`/`block_problems` проверяют литерал `ALLOWED_RX` против `BLOCKS`; 498 и хвост
  `…VIS-30 → VIS-29 → VIS-23 → VIS-18`; `FROZEN` — ровно 439 исторических.

## 4. Границы прогонов

Docker-pytest, браузерный VIS-22, полный набор — не запускались (по заданию). Сборка сайта —
`python site/build_site.py` (см. `reports/coder-VIS-23.md` / лог цикла). Остаточные временные каталоги в
корне (`pytest-of-Ivano`, `tmp*`) после прогонов удалены.
