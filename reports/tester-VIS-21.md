# Тестер VIS-21 — чернила аннотаций на плашках: корпусной остаток (VIS-174…VIS-176)

Дата: 2026-12-23. База: `9c049ccc`. Коммит реализации: `007f97d7` (+ фиксы ре-бейзлайна после коммита).
Спека: `specs/VIS-21.md`. Тест: `tests/test_VIS21.py` (13 тестов: VIS-174 — 5, VIS-175 — 3, VIS-176 — 4,
служебный guard).
Окружение: `.venv-tests\Scripts\python.exe -m pytest … -p no:cacheprovider`, `PYTHONUTF8=1`,
`TEMP/TMP/TMPDIR=site_out\v21t`; Docker-перевыгонка — системный `py -3.13`, `TEMP=C:\v21t`.

## 1. Что проверено (инвариант → тест)

| инвариант | тест | что утверждает |
|---|---|---|
| VIS-174(a) | `test_vis174_static_svg_l15_p3_contrast` | l15 `gen027` — 9 пар × 2 темы, p3 `cell-038` — 20 пар × 2: все ≥ 4,5:1 (факт min 11,237 / 5,331; было dark 1,138 / 1,023, light 9,771 / 3,169), чернила ∈ {#1a1a1a,#ffffff}, в dark нет #e8eaed; sha == NEW_FIG; viewBox/все тексты/все заливки `<path>` == базе; детектор: `#1a1a1a`→`#e8eaed` в dark → пары < 3 |
| VIS-174(b) | `test_vis174_l01_heavy_png_contrast_and_detectors` | l01 `Gf7CoFW24qyR`: фактический source ячейки исполняется на данных ноутбука (генерация df: `np.random.seed(42)`), heatmap секции 6 + `restyle_dark`; 3 пары в light и dark ≥ 4,5 (min 12,70, `#1a1a1a`); PNG 2577×1577, sha new, отличны от базы; базовая ячейка в dark даёт 1,13 (< 3); удаление вызова `_annot_ink` → снова нарушение |
| VIS-174(c) | `test_vis174_l08_interact_frames_contrast` | l08 `gen105`: 14 файлов × 15 = 210 пар; фон — цвет встроенного PNG кадра в 4 точках ячейки; все ≥ 4,5 (min 4,84), чернила ∈ {#1a1a1a,#ffffff}, dark без #e8eaed; viewBox/тексты/base64 PNG == базе; старый dark — 7 пар < 3 на файл, min 1,02; мутант `#e8eaed` → < 3 |
| VIS-174(d) | `test_vis174_corpus_scan_zero_debt` | `_corpus_bad()` по 24 static light/dark SVG == {}; `DEBT == {}`; `_debt_problems(bad) == []`; детектор: новая фигура/старый долг → проблема |
| VIS-174(e) | `test_vis174_ink_source_rule_and_detectors` | в 4 ячейках определены `_wcag_contrast`/`_cell_ink` (+ `_annot_ink` с вызовом в l15/p3/l01, `_cell_ink(to_rgb(cell_fills[…]))` в l08); нет `#262626`/`#e8eaed`/`color='black'/'white'`; юнит `_cell_ink` на 6 фонах (≥ 4,5); детекторы: перевёрнутое правило, «всегда тёмный» → красные; source-скан плашек == PLATE_EXPECTED VIS-152 |
| VIS-175(a) | `test_vis175_manifests_fresh_and_only_expected_changed` | манифесты l01/l08/l15/p3: `notebook_sha256` == ноутбуках == NB_SHA, `cache_key` == `_cache_key` == CACHE_KEY, `tool_sha256` == 732dc7…1458, req/docker прежние, `_manifest_ok`, `_verify_lesson == []`; изменены ровно gen027 / cell-038 / Gf7CoFW24qyR-1 PNG / 14 кадров gen105 (ref), прочие фигуры и кадры byte-equal базе (тайминги — вне сверки); 20 других манифестов byte-equal |
| VIS-175(b) | `test_vis175_report_baseline_preview_and_facts` | report sha == REPORT_SHA, preview sha == PREVIEW_SHA, fingerprint == `_facts.report_fingerprint()` == REPORT_FP; totals 212/206/6/35/400/25/1262/23; violations 140/375, 40/42, 0/0, 9, 0; `lessons.{l01,l08,l15,p3}` == базе; baseline sha == BASELINE_SHA, `after == 'VIS-21'`, violations == отчёту, ratchet == []; пилотная база byte-equal; preview == render(), `preview_problems == []`; `built_site`: `_layout_problems == []`, layouts 161/297/32/19 (509), герои 19 == списку, deck-digest 01 изменён только source Gf7CoFW24qyR (с базовым source == `be60215d…`), колода 01 — 26, чтение 512 / колода 509; детекторы: превышение базы/fingerprint → красные |
| VIS-175(c) | `test_vis175_registry_vis21_block_and_frozen` | реестр: 506 уникальных rx, `ALLOWED_RX == flatten(BLOCKS)`; блок VIS-21 = 4 rx перед VIS-18; хвост `[-1]=VIS-18, [-2]=VIS-21, [-3]=VIS-24, [-4]=VIS-23, [-5]=VIS-29, [-6]=VIS-30, [-12]=VIS-17`; FROZEN == 439 без VIS-21; `test_ENV01E` зелёный |
| VIS-176(a) | `test_vis176_boundaries_only_vis21_paths` | дифф от `9c049ccc` ⊆ ALLOWED_RX (без ACCOUNTING_PATHS); замороженные файлы byte-equal; 24 ноутбука: изменены ровно 4 ячейки (01 Gf7CoFW24qyR, 08 gen105, 15 gen027, П3 cell-038; diff == {'source'}, sha == CELL_SHA), прочие 20 ноутбуков и прочие ячейки byte-equal; ядро 03/07/12/П1/П2 byte-equal, в 15 — только gen027; ADR 0047 ревизия 24 + строка истории 24 (VIS-21); `tests/README.md` упоминает test_VIS21; детекторы: путь вне whitelist/чужая ячейка/мутант source → красные |
| VIS-176(b) | `test_vis176_only_ink_lines_changed_in_source` | source каждой ячейки = старый source + вставка правил/строки цвета аннотаций; обратная замена даёт байт-в-байт старый source (числа/подписи/вызовы не изменены); viewBox/тексты/заливки l15/p3 == базе |
| VIS-176(c) | `test_vis176_ai_core_layer_vis21` | `PINNED_EDITS_VIS21`: одна запись ('15','gen027') = CELL_SHA, new 0; `_pinned_vis21_layer_errors(base) == []`; `core_files_errors(base, ROOT) == []`; прочие слои существуют; детекторы: возврат source, подмена sha, лишняя запись, новая ячейка → красные |
| VIS-176(d) | `test_vis176_no_weakening_vs_base` | все базовые test-файлы на месте; в изменённых test-файлах наборы `test_*` ⊇ базы `9c049ccc`; суммарное число test-функций ≥ базы; VIS-151…154 в test_VIS17 и `DEBT = {}`; `geometry_problems`/`cell_annotations` живы; VIS-185/186 в test_VIS24 |
| Guard | `test_facts_placeholder_guard` | факты — 64-hex, заполнены; `report_fingerprint() == REPORT_FP`; `tool_sha() == TOOL_SHA` |

## 2. Логи (нативные прогоны; последние строки)

Итоговый прогон после коммитов `007f97d7`/`85c9776a`/`fde500d3` и фиксов ре-бейзлайна (VIS-21:
`tests/test_VIS09c.py` добавлен в whitelist VIS-21/23/24; `rev47 == 24`, хвост истории ADR 0047 и ссылка ADR 0048
на ревизию 24):

```
.venv-tests\Scripts\python.exe -m pytest tests/test_VIS21.py -q -p no:cacheprovider
  13 passed

.venv-tests\Scripts\python.exe -m pytest tests/test_VIS17.py -q -m "not slow and not aggregator" -p no:cacheprovider
  10 passed

.venv-tests\Scripts\python.exe -m pytest tests/test_VIS18.py -q -m "not slow and not aggregator" -p no:cacheprovider
  24 passed

.venv-tests\Scripts\python.exe -m pytest tests/test_ENV01.py -q -k ENV01E -p no:cacheprovider
  2 passed, 23 deselected

.venv-tests\Scripts\python.exe -m pytest tests/test_VIS23.py -q -p no:cacheprovider
  9 passed

.venv-tests\Scripts\python.exe -m pytest tests/test_VIS24.py -q -p no:cacheprovider
  9 passed

.venv-tests\Scripts\python.exe -m pytest tests/test_VIS29.py -q -p no:cacheprovider
  6 passed

.venv-tests\Scripts\python.exe -m pytest tests/test_VIS30.py -q -p no:cacheprovider
  7 passed

.venv-tests\Scripts\python.exe -m pytest tests/test_VIS26.py tests/test_VIS26_01.py tests/test_VIS26_03.py tests/test_VIS26_04.py tests/test_VIS26_05.py tests/test_VIS26_06.py tests/test_VIS26_16.py -q -p no:cacheprovider
  34 passed

.venv-tests\Scripts\python.exe -m pytest tests/test_VIS25.py -q -m "not slow and not aggregator" -p no:cacheprovider
  5 passed, 1 failed (test_vis191_freshness_and_browser: нет ignored site_out/vis25-shots/l02-00-light.png — пре-существующее)

.venv-tests\Scripts\python.exe -m pytest tests/test_VIS22.py -q -m "not slow and not aggregator" -p no:cacheprovider
  6 passed, 1 failed (test_vis181_browser_figures_and_screenshots: нет ignored site_out/vis22-shots/*.png — пре-существующее)

.venv-tests\Scripts\python.exe -m pytest tests/test_VIS16.py -q -m "not slow and not aggregator" -p no:cacheprovider
  13 passed

.venv-tests\Scripts\python.exe -m pytest tests/test_VIS07.py -q -m "not slow and not aggregator" -k "not verify" -p no:cacheprovider
  24 passed, 6 deselected

.venv-tests\Scripts\python.exe -m pytest tests/test_VIS27.py -q -m "not slow and not aggregator" -p no:cacheprovider
  8 passed

.venv-tests\Scripts\python.exe -m pytest tests/test_VIS09c.py -q -p no:cacheprovider
  25 passed

.venv-tests\Scripts\python.exe -m pytest tests/test_AI_core_untouched.py -q -k "vis21 or vis17 or vis16 or vis22 or vis23 or vis24 or vis25 or vis26 or vis29 or vis30 or vis08a" -p no:cacheprovider
  7 passed, 80 deselected

.venv-tests\Scripts\python.exe -m pytest tests/test_VIS09f.py -q -p no:cacheprovider
  18 passed, 1 failed (test_inv_vis134_boundary_task_diff_and_frozen_corpus: изменён site/build_site.py после README-PR — пре-существующее, не VIS-21)

.venv-tests\Scripts\python.exe -m pytest tests/test_VIS08a.py -q -p no:cacheprovider
  25 passed, 1 failed (test_inv_vis95_build_verify: docker inspect из .venv-tests — среда; в Docker-блоке зелёный)
```

Docker-тесты pytest не запускались (по указанию среды). `tests/test_VIZ_figures.py -m slow -k report_rebuild` —
1 passed (пересборка отчёта). `python figures/viz/build_preview.py` — `preview.html: 25232 байт, 77 пар light/dark`.

## 3. Пре-существующие красные (воспроизведены на базе, не VIS-21)

- `test_VIS22.py::test_vis181_browser_figures_and_screenshots` — нет ignored-снимков `site_out/vis22-shots/*.png`.
- `test_VIS25.py::test_vis191_freshness_and_browser` — нет ignored-снимков `site_out/vis25-shots/*.png`.
- `test_VIS09f.py::test_inv_vis134_boundary_task_diff_and_frozen_corpus` — `site/build_site.py` после README-PR
  (в VIS-21 не трогали; VIS-21-пути и ноутбуки 08/15/П3 из `bad` убраны).
- `test_VIS08a.py::test_inv_vis95_build_verify` — `docker inspect` из `.venv-tests` (permission denied; среда).

## 4. Не ослаблено

- Детекторы VIS-174/175/176 живут в `tests/test_VIS21.py` (мутанты на копиях/в памяти).
- В изменённых страж-файлах проверки только расширены на факты VIS-21 (whitelist-пути, sha/хеши, хвост
  реестра, `after`), ни одна базовая test-функция не удалена, `assert` не убавлены (test_VIS16 guard-тест
  и `test_VIS26._assert`-счётчики зелёные).
