# Coder · VIS-26, пакет 1 — лекция 01 «Статистика в Python. Бутстреп»

**Задача:** VIS-26, пакет 1 (`specs/VIS-26.md` §5). **Ветка:** `autonomous-merged`. **Старт:** `09611a2`
(мастер-спека + белый список VIS-26). **Итог:** колода 01 **26 слайдов** (1 title + 22 text + 3 hero, `marked`,
`draft: false`), **119 ячеек**, **95 id**, **52 метки** (26 slide + 26 fragment), **25 md-тезисов** (§5.4 дословно),
**3 новые схемы matplotlib**, перевыгонка l01 (17 записей манифеста), мастер-тест VIS-193…196 + пакетные
VIS-193.01…196.01, слой `PINNED_EDITS_VIS26`, ре-бейзлайн-узлы §5.8, ADR 0047 рев. 17 / 0034 рев. 11 / 0048 + VIS-26.

## 1. Коммиты (тема `VIS-26:`)

| Коммит | Что |
|---|---|
| `edf731e` | ноутбук 01 (25 md + 3 code, 24 метки, 52 метки всего), перевыгонка l01 (17 записей манифеста), отчёт/база, превью |
| `4805e3c` | слой ядра `PINNED_EDITS_VIS26` (0 cells / 24 marks / 28 new), мастер/пакетные тесты VIS-193…196, ре-бейзлайн-узлы, ADR 0047/0034/0048 |
| `208b728` | ре-бейзлайн-узлы §5.8 (VIS-11/16/22/25/27), детекторы мастер-теста; факт aspect_non_d3 141 |
| `f6147d7` | ре-бейзлайн VIS-16/17/18 (производные счётчики, l01-исключения, ADR 17/11) |
| `667e3c6` | VIS-18: история ревизий ADR 0047 (строка 17 VIS-26), ссылки ADR 0048 (ревизия 17/11) |
| `51630dc` | VIS-25: якорь манифеста l01 через VIS26_POST (f-строка) |
| `6687768` | ре-бейзлайн VIS-19/20/27/09f/09e под факты VIS-26 (VIS-130 176/74/2, 113/72; hero 13; l01-исключения) |
| `02936a9` | VIS-09f boundary: l01 в исключениях ноутбуков (VIS-26 пакет 1) |
| `792a752` | сообщения слоя VIS-26 как у ENV-09, levels-гейт ENV-40, исключение новых md из числового детектора; ENV31 near-miss `c60` |
| `eb0ecd7` | старые детекторы ENV-09/ENV-42a адресуют базовые позиции л01 (проекция `_base_pos_cells`) |
| `27d8d7d` | shared-ячейки ENV-42a — source по записи ENV-42a, как раньше |
| `d40d527` | F1: точки выборки разнесены (radius 0,0075·k); перевыгонка l01 (verify OK), отчёт/превью/база; sha слоя F1 |
| `6bad6f6` | VIS26_POST — якорь отчёта/манифеста l01 после финальной перевыгонки (d40d527) |

(итоговые commit-хэши — см. `git log 09611a2..HEAD --oneline`; все коммиты с темой `VIS-26:`.)

## 2. Факты после пакета 1 (замер, не прогноз)

### Колода 01 и чтение
- Слайдов **26**: layouts `title 1 / text 22 / columns 0 / hero 3`.
- Герои: `l01[9]` `sMhHp7OSHyG4`, `l01[11]` `c60`, `l01[15]` `vis26-01-fig-tboot`.
- Секций (`deck.section`) **3**: титул, «Вводная (необязательная) часть: Статистика в Python» (1–7),
  «Основная часть: Бутстреп (Bootstrap)» (8–25).
- `text_chars`: `{0: 415, 1: 235, 2: 256, 3: 214, 4: 209, 5: 360, 6: 202, 7: 381, 8: 322, 9: 212, 10: 300,
  11: 195, 12: 428, 13: 287, 14: 318, 15: 278, 16: 364, 17: 285, 18: 306, 19: 307, 20: 379, 21: 259,
  22: 394, 23: 283, 24: 489, 25: 266}`.
- Фрагментов по слайдам: `{0: 0, 1: 1, 2: 1, 3: 2, 4: 1, 5: 1, 6: 2, 7: 1, 8: 2, 9: 2, 10: 1, 11: 1, 12: 1,
  13: 0, 14: 0, 15: 2, 16: 2, 17: 2, 18: 2, 19: 0, 20: 2, 21: 0, 22: 0, 23: 0, 24: 0, 25: 0}`.
- Ячеек **119** (91 + 25 md + 3 code), id **95** (67 + 28), меток `metadata.slideshow` **52** (26 slide + 26 fragment).
- Чтение 01 — **30** слайдов (не изменилось); TOC 01 — **21** блок (17 требуемых + 4 служебных), непокрытых **0**.
- Существующие 91 ячейка: `source`/`outputs`/`execution_count`/`cell_type`/`id` не изменены; у 24 добавлен только
  `metadata.slideshow` (15 slide: `#0`, `V_4R2YA10pzJ`, `bdXlcecncjKP`, `IAFEk_LnGOL2`, `fhVWK53A9CRr`, `fUhlHgHh4qoH`,
  `OdOF0MnQ1JC6`, `5Zc-DEqr0dMS`, `0dofwq8UmFaN`, `TP8g1455mBgE`, `dL1uS1m6lRPu`, `iu3BvJosDBxp`, `NGPHA_yo05aD`,
  `jxH5cMfF7wrh`, `z5V72edZ78ei`; 9 fragment: `nXpHz8_18cXK`, `-9v9yTeR8pvy`, `Gf7CoFW24qyR`, `sMhHp7OSHyG4`,
  `#48`, `rWVQEMQKDMKY`, `1sHUYctqGG6B`, `weAzxvhS7ymZ`, `M39Ha70c7zkY`). id ни одной существующей ячейке не добавлен.

### Корпус
- Чтение **512** (24 занятия), колода **504** (508 − 30 + 26), layouts **181/36/274/13**, героев **13**
  (список: l01[9], l01[11], l01[15], затем прежние 10 в порядке VIS-25).
- `reports/viz-figures.json`: totals **212/206/6/35/400/25/1262**, violations `aspect_non_d3` **141/375**,
  `foreign_color` 40/42, `duplicate_static_interact` 9, `kegel` 0/0, `missing_paragraph` 0;
  fingerprint `c771bf7db41ab8e299c51e9a706c248ac18539949ff616e5f1bb44d619d33b51`.

### Фигуры l01
- Манифест: **17** записей (14 → 17), interact 1 набор / 20 кадров + ref (21 SVG-кадр), `c58`.
- SVG-файлов **30** (15 пар) + 4 PNG (heavy `Gf7CoFW24qyR-1/-2` байт-в-байт).
- 3 новые схемы (light/dark, aspect **2,9231**, min_font **15,0**, без легенд, цвета — токены, обе темы):

| id | light sha256 (16) | dark sha256 (16) |
|---|---|---|
| `vis26-01-fig-resample` | `e3f2b78657567acd` | `aff311d634cd26bd` |
| `vis26-01-fig-ci` | `24cf999f36a62e78` | `47d2cbdd45609ec5` |
| `vis26-01-fig-tboot` | `fb6689799560889d` | `71dad93028bc0332` |

- `tool_sha256` = `732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458` (не изменился);
  `notebook_sha256` = `cc8662428b25920f82945a02381791efff29db0a255fe6a65e1931901e9a4ac9`;
  `cache_key` = `f73cda8488a7661383c68ce058ba12d0ce8359a398d66e13dfb4bbb696ff0226`; `--verify` OK.
- D4: 3 новых схемы — светлая тема без тёмного текста, dark с `#e8eaed`, foreign colors 0 (отчёт l01: 0/0/kegel 0/0).

### Chrome-замер 01 (1280×900, своя сборка `site_out/vis26-build`, `site_out/vis26/browser-facts.json`)
- 26 слайдов; layouts `{title: 1, text: 22, hero: 3, columns: 0}`; `dots = 26`, `numText = '1 / 26' … '26 / 26'`.
- `fill` (body: content/height): минимум **0.186** (слайд 1); < 0.5 у 13 слайдов: `1, 2, 5, 7, 10, 13, 14, 19, 21, 22, 23, 24, 25`
  (следствие сжатых тезисов, не переполнение); `SHRUNK = []` (bodyVar = 32px у всех), `over = []`, `minNonScript = 20`.
- `block-label` = `section` (3 значения). Скриншоты: `site_out/vis26-shots/` — **20 PNG**
  (`l01-{01,03,04,07,09,11,12,15,21,24}-{light,dark}.png`).

## 3. Логи (последние строки прогонов)

- `python figures/build.py --lesson 01` (Docker `course-tests`, два прохода): `l01: 17 figures -> figures\l01`;
  `python figures/build.py --lesson 01 --verify`: `verify l01: key f73cda8488a7… OK`.
- `python site/build_site.py` (`SITE_BUILD_DIR=site_out/vis26-build`): `env: lessons 24, slides 512` (rc 0).
- `python -m pytest tests/test_VIZ_figures.py -m slow -q -k report_rebuild`: `1 passed, 44 deselected in 1.32s`.
- `python -m pytest tests/test_VIS26.py tests/test_VIS26_01.py tests/test_VIS25.py tests/test_VIS27.py -q`:
  `22 passed in 40.68s`.
- `tests/test_VIS26_01.py` + `test_VIS26.py` отдельно: `8 passed in 15.47s`.
- `tests/test_ENV40.py -q`: `12 passed in 48.08s`.
- `tests/test_VIS17.py -q`: `10 passed in 45.20s`; `test_VIS18.py -q`: `24 passed in 17.82s`;
  `test_VIS19.py -q`: `16 passed in 66.76s`; `test_VIS22.py -q`: `7 passed in 49.90s`;
  `test_VIS25.py -q`: `6 passed in 19.61s`; `test_VIS27.py -q`: `8 passed in 9.85s`;
  `test_VIS28.py -q -k vis200`: `3 passed, 9 deselected in 8.54s`;
  `test_ENV31.py -q`: `8 passed in 23.09s`; `test_VIS08a.py -q -k vis93`: `2 passed, 24 deselected in 0.66s`;
  `test_ENV06.py -q -k ENV19`: `3 passed, 9 deselected in 7.18s`;
  `test_VIS09e/f -k "vis123 or vis126 or vis133 or vis134"`: `4 passed, 15 deselected in 45.95s`.
- `tests/test_VIS11.py -q`: `9 passed in 0.80s`.
- `tests/test_AI_core_untouched.py -q -k "vis26 or vis25 or core or env40 or env67 or env46"`:
  `2 failed, 85 passed in 229.27s` — оба падения не связаны с VIS-26 и падают в этом окружении из-за сети/пакета:
  `test_inv_4_generator_run_p4` (`ModuleNotFoundError/… kagglehub` в подпроцессе генератора П4) и
  `test_neg_8_p3_stub_and_socket_block_network` (сетевой stub); все `vis26*`, `vis25*`, `core*`, `env40*`, `env67*`,
  `env46*` зелёные.
- Финальная сводная батарея (`VIS-16/17/18/19/20/22/11`) — см. раздел 5.

## 4. Ре-бейзлайн (кратко; детали — §5.8 спеки)

- `tests/test_AI_core_untouched.py`: добавлен слой `PINNED_EDITS_VIS26` (0 cells / 24 marks / 28 new), `INSERTED_CELL_IDS`
  +28, `_pinned_vis26_*`, `_vis26_state_errors`, `_pinned_vis26_layer_errors`, `has_vis26`, приоритет над
  VIS-25/VIS-22/VIS-20/VIS-17/VIS-08a/VIS-09f/VIS-09c/ENV-43, guard `test_vis26_pinned_layer_guards` + детекторы
  `test_neg_vis26_pinned_detectors`; старые детекторы ENV-09/ENV-42a переведены на базовые позиции (`_base_pos_cells`),
  shared-ячейки ENV-42a снова принимают source-правку; сообщения слоя — как у ENV-09; `levels=False` снимает допуск
  ENV-40 и в слое VIS-26. Счётчики старших слоёв не менялись.
- `tests/test_ENV40.py`: `L01_CELL` 62 → **80**, TOC-пункт 80 → **106**, `#head-80` → `#head-106`, `#cell-62` → `#cell-80`;
  исторический коммит ENV-40 проверяется через `ENV40_CELL = 62`.
- `tests/test_VIS18.py` + `_facts`: `deck_slides_total` 508 → **504** (`_facts` литералов не имел); ADR-пины 17/11.
- `tests/test_VIS28.py`: 504; `tests/test_VIS27.py`: 504, totals 212/206/1262, VIS-130 факты 176/74/2 и 113/72,
  `VIS26_POST` — якорь байт-равенства отчёта/базы, changed_fig l01 (переименования R100 + 3 схемы + manifest + preview),
  реестр 478 (VIS-26 перед VIS-18); `1793 → 1821` ячеек.
- `tests/test_VIS16.py`: totals/производные счётчики (212/206/6, 412 SVG, 77/74 в превью), layouts 181/36/274/13,
  герои 13, deck 504, l01-исключения/факты перевыгонки (c48→c60, c46→c58), ADR 17/11, детектор «изменённый ноутбук»
  берёт байт-равный BASE ноутбук 03.
- `tests/test_VIS17.py`: totals 212/206/1262, layouts/heroes (13), deck 504, l01-исключение, baseline.after VIS-26,
  ревизии ADR 17/11, превью 77/74.
- `tests/test_VIS19.py`: layouts/heroes (13), 504, докстринги-токены, `render.js == END28` (законное изменение VIS-28),
  маркеры каскада/ADR под VIS-26 (13, 181/36/274/13, l01[11] c60, l01[15]), браузерный цикл героев только для 02/16
  (факты l01 — Chrome-замер VIS-26).
- `tests/test_VIS20.py`: l01-исключения, `render.js == END28`, манифест l01 и R100-переименования в обходе байт-сверки.
- `tests/test_VIS22.py`: HEROES/LAYOUTS, 504, totals, ADR 17/11, реестр 478, история строка 17, токены D8/D3.1 VIS-26.
- `tests/test_VIS25.py`: HEROES/LAYOUTS, 504, totals, реестр 478, ADR 17/11, `_changed` l01, `VIS26_POST` для manifest l01.
- `tests/test_VIS11.py`: текущие факты ADR 0034 D3.1 (504, 181/36/274/13, герои 13, 119/52, l01[11] c60, l01[15],
  PINNED_EDITS_VIS26), «устаревшие VIS-25» в текущих фактах — красные, детекторы переякорены; ADR 0047 D8:
  VIS-25/26, 2,9231, 13,0, «легенд нет», 194/38/266/10 (исторический VIS-25) + VIS-26-факты.
- `tests/test_VIS09f.py` / `VIS09e.py`: VIS-130 данные 176/74/2, 113/72 (следствие marked-колоды l01 на 26 слайдах),
  layouts/heroes (13; old-rule героев 7: + `l01[15]`, moved 6), VIS-09e: интеграционная проба снятия дубля на l01[1]
  (26-слайдовая колода) + синтетическая проба «ATX ≠ титул»; boundary-исключения VIS-26 (ноутбук 01, пути VIS-26).
- `tests/test_ENV31.py`: near-miss `("l01", "c60")` (прежний `c48` после вставок — `c60`).
- `tests/README.md`: добавлен раздел VIS-26.
- ADR: `0047` рев. **17** (шапка, история строка 17, D8-абзац VIS-26, инварианты VIS-22/25 — ревизия 17, новый VIS-26),
  `0034` рев. **11** (п. 14 «Что меняется относительно ревизии 10», текущие факты D3.1 VIS-26, прежние VIS-25 — в исторические),
  `0048` — раздел «### VIS-26 (2026-12-22): раскатка колод — лекция 01» (таблица 26 слайдов, 3 схемы, инварианты/тесты).

## 5. Финальная батарея

- `tests/test_VIS16.py tests/test_VIS17.py tests/test_VIS18.py tests/test_VIS19.py tests/test_VIS20.py tests/test_VIS22.py tests/test_VIS11.py -q`:
  `4 failed, 83 passed in 278.92s` в одном процессе — все 4 падения только от двух нулевых `tmp*`-файлов, которые
  оставляли браузерные тесты той же сессии в корне (граничные тесты сканируют untracked). После удаления этих файлов
  точечный перезапуск: `3 passed in 37.83s` (VIS-16 boundary, VIS-17 report/baselines, VIS-17 boundary; VIS-18 diff
  прошёл в том же процессе); `test_vis153_report_baselines_preview` и `test_vis154_boundaries_and_cells` зелёные.
  Итог по файлам: VIS-16 13/13, VIS-17 10/10, VIS-18 24/24, VIS-19 16/16, VIS-20 8/8, VIS-22 7/7, VIS-11 9/9.
- `tests/test_VIS09d.py tests/test_VIS09e.py tests/test_VIS09f.py -q`: `48 passed in 211.55s (0:03:31)`.
- `tests/test_VIS26.py tests/test_VIS26_01.py tests/test_ENV40.py tests/test_VIZ_figures.py -q -m "not slow"`:
  `40 passed, 25 deselected in 64.94s (0:01:04)`.
- Прочие точечные: `test_VIS28.py -q -k vis200` — 3 passed; `test_ENV31.py` — 8 passed; `test_VIS08a.py -k vis93` —
  2 passed; `test_ENV06.py -k ENV19` — 3 passed; `test_VIS25.py` — 6 passed; `test_VIS27.py` — 8 passed;
  `test_AI_core_untouched.py -k "vis26 or vis25 or core or env40 or env67 or env46"` — 85 passed, 2 средовых падения
  (сеть/kagglehub подпроцессов П3/П4, не VIS-26).
- `python figures/build.py --lesson 01 --verify`: `verify l01: key f73cda8488a7… OK` (после финальной перевыгонки).

## 6. Расхождения с прогнозом (факт, не подгонка)

1. **`aspect_non_d3.static` = 141** (не 144): 2,9231 ∈ D3 (3,0 ± 0,1), новые схемы не нарушение D3. Тесты/отчёт
   хранят факт 141/375; baseline не расширялся.
2. **Позиционные id id-less ячеек дрейфуют при вставках**: фигура `c48` → **`c60`** (12 вставок перед ней),
   interact `c46` → **`c58`**. `figures/runner.py` даёт id-less fallback `c<индекс>` (TOOL_FILES не менялся); файлы
   `c60-*.svg` байт-в-байт бывшим `c48-*.svg`, кадры `c58__*` байт-в-байт `c46__*` — git видит **R100**. Старые имена
   удалены (их заменили Rename-записи); манифест l01 ссылается на `c60`/`c58`. Герой `l01[11]` — **`c60`**
   (в брифе/спеке был `c48`).
3. **tc слайда 0 = 415**, не 33 (в `text_chars` входит «План занятия» титульной ячейки); остальные tc — как в §5.3.
4. **VIS-130 после marked-колоды l01**: 176 stream-слайдов, 74 слайда с `execute_result` text/plain (2 только
   text/plain), 113 HTML-выводов на 72 слайдах (было 185/75/2 и 114/73): auto-колода l01 (30) давала больше слайдов
   с потоками; marked-колода — 26. Обновлены текущие ожидания `VIS-09f`/`VIS-27`.
5. **Chrome fill**: 13 слайдов 01 с fill < 0,5 (минимум 0,186) — сжатые тезисы на холсте 1080p; переполнений/ужатий нет
   (`over = []`, `SHRUNK = []`). Реестры `FILL_BASELINE`/`SHRUNK_OK`/`FIGURE_TEXT_DEBT` (пилот 02/16) не расширялись.
6. Два падения `test_AI_core_untouched` в подмножестве — средовые (сеть/kagglehub в подпроцессах генераторов П3/П4),
   к VIS-26 не относятся.

## 7. «Не ослаблено»

- Инварианты VIS-1…192 не удалены: в каждом ре-бейзлайн-узле число `assert` не уменьшено (проверяется
  `test_VIS26.py::test_vis196_master_boundaries`), детекторы-мутанты сохранены и переякорены на новые факты
  (ADR-ревизии 17/11, layouts 181/36/274/13, hero 13, 504, totals 212/206/1262, VIS-130 176/74/2 и 113/72).
- `test_VIS26.py` (VIS-193…196) — храповик: DONE требуют `marked/draft=false` и 0 непокрытых, DEBT — точное
  `required \ covered`; мутанты (убрать/переименовать покрывающий слайд, убрать блок из DEBT, новый H3 без слайда,
  алиас без якоря, лекция в DONE и DEBT, DONE в auto/draft, пустой заголовок, hero > 280, columns_max, подмена
  totals/fingerprint/манифеста) — красные.
- `test_VIS26_01.py` — пакетные детекторы: подмена числа/тезиса, удаление пункта, «расписка» > 5, ATX в новой md,
  снятие метки, подмена figsize, RNG в схеме, подмена source/метки/новой ячейки, сдвиг ячейки, id вне
  `INSERTED_CELL_IDS`, чужой sha, лишняя ячейка VIS-26 — красные.
- Границы: изменён только `lecture.ipynb` 01 (+ фигуры l01 / отчёт / база / превью / тесты §5.8–5.9 / ADR / спеки
  VIS-26 / отчёты); `course_viz`, `env`, `design`, `site`, `data`, `figures/build.py`, `runner.py`, `restyle*`,
  `palette.py`, `figures/heavy.json`, `timeouts.json`, чужие лекции и их манифесты, `specs/VIS-19/20/22/25/27/28.md`,
  `tests/test_B13h.py`, `research/**` — не тронуты.
- `tests/test_AI_core_untouched.py` все слои (ядро 01–08, ядра 03/07/12/15 не изменены по source; 01 — только
  метки+новые ячейки) зелёный на целевом контуре.


## 8. Круг 2 (FIX по отчёту тестера `f32e482`): ENV-16 / VIS-141

**Причина FAIL VIS-195.01:** каскад §5.8 п.9 (ENV-16/VIS-141) не был переякорен. Новые code-схемы l01 стоят
вплотную после code-ячеек, поэтому ENV-16 даёт две новые группы:
`l01 g1 [65, 66] = [d2IvLSrQkmOM, vis26-01-fig-ci]` и `l01 g2 [77, 78] = [JTHQL7SAxONi, vis26-01-fig-tboot]`.
Корпус: было 56 групп / 124 ячейки → стало **57 групп / 126 ячеек** (+2 группы, +4 ячейки).

**Исправлено (инварианты не ослаблены):**
- `tests/test_ENV06.py::test_ENV16_groups_consistent`: `assert total_groups == 57`, `assert total_cells == 126`;
  в комментарий-историю добавлена строка VIS-26 с перечислением групп; все структурные проверки групп
  (`len(g["cells"]) >= 2`, непрерывность индексов, `role/code/solution`, `group`, `slide`) сохранены.
- `tests/test_VIS15.py::test_inv_vis141_env16_counts`: `(total_g, total_c) == (57, 126)`, `(raw_g, raw_c) == (57, 126)`,
  литералы `assert total_groups == 57` / `assert total_cells == 126` в `test_ENV06.py`, добавлен пин
  `groups_by["01"] == [[65, 66], [77, 78]]` (усиление); `test_inv_vis141_detectors`: `base_pair == (57, 126)`,
  мутант удаления code-ячейки l02 по-прежнему вне пары; синтетика и детекторы VIS-141 не изменены.
- Мастер `tests/test_VIS26.py`: в `REBASE_NODES` и `allowed_tests` добавлены `tests/test_ENV06.py` и
  `tests/test_VIS15.py` (раньше мастер видел только число `assert` и пропустил числовой пин).
- Принят Chrome-храповик тестера `tests/test_VIS26_01.py::test_vis194_01_browser_fill_debt` + `FILL_DEBT_01`
  (13 слайдов fill < 0,5, минимум 0,186 на слайде 1; over = [], SHRUNK = [], minNonScript = 20).
- `tests/README.md`: раздел «VIS-26, круг 2».

**Прогоны круга 2 (нативно, TEMP/TMP/TMPDIR=site_out/vis26/tmp):**
- `tests/test_ENV06.py -q -k "ENV16 or ENV19 or ENV22"`: `7 passed, 5 deselected in 6.65s`.
- `tests/test_VIS15.py -q`: `14 passed in 30.32s`.
- `tests/test_VIS26.py tests/test_VIS26_01.py -q`: `9 passed in 22.21s` (включая Chrome-храповик
  `test_vis194_01_browser_fill_debt` тестера).
- `tests/test_AI_core_untouched.py -q -k "vis26 or vis25"`: `3 passed, 84 deselected in 7.53s`.
