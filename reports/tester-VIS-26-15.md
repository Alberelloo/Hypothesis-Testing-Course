# Тестер · VIS-26, пакет 15 — лекция 15 «Interleaving тестирование»

**Спека:** [specs/VIS-26-15.md](../specs/VIS-26-15.md) §9. **Тест:** [tests/test_VIS26_15.py](../tests/test_VIS26_15.py).
**База:** `main`, HEAD `138dfa84`. **Окружение:** `.venv-tests` (Python), `PYTHONUTF8=1`,
`TEMP/TMP = site_out\v2615\temp` для .venv-tests, `TEMP=C:\v2615t` для AI-core; Chrome headless 1280×900; Docker — системный Python 3.13.

## 1. Что проверяет пакетный тест (5 тестов, VIS-193.15…VIS-196.15)

1. **`test_vis193_15_coverage_and_deck`** — TOC 15: 12 пунктов (H1 1 + H2 10 + H3 1), 11 блоков H2/H3 = 9 требуемых +
   2 служебных; `COVER_SLIDES == [1,2,4,6,8,10,12,15,17]`; колода marked/draft=false, 19 слайдов, 8 секций,
   `Counter(layout) == {'title': 2, 'text': 17}`; `gen001`/`l15-sources`/`gen039`/`gen049`/code/фигурные вне колоды;
   `figures == 0`; детекторы (in-memory `_build_data_full` с фигурами/кадрами): пропажа слайдов 1/12/15 ловится и мастером
   и пакетом, остальных 16 — пакетом; переименование title/секции, ATX в видимой md (TOC 12), метка `gen001`/`gen039`
   (20 слайдов), снятие `slide` с `gen003`/`gen052` (18), перестановка `vis26-15-methods` — красные.
2. **`test_vis194_15_texts_composition_figures`** — 73 ячейки, 73 id; 25 меток (19 slide + 6 fragment; 8 существующих
   slide + 17 новых md: 11 slide + 6 fragment); `TITLES/LAYOUTS/SECTIONS/TC/FRAGMENTS/FIGS/CARDS` == §3; 17 новых md ==
   §4 по sha/tc/bold-лид/slide/fragment/3–5 пунктов/без ATX/якорь after; `NUM_SOURCES` — 55 токенов, все подтверждены
   `source+outputs` указанных базовых ячеек, лишних токенов нет; `text_chars` каждого слайда == пересчёту;
   манифест l15: 13 figures / 2 interact, `figures`/имена/sha == базе, `_strip_t(interact)` == базе; 26 static-файлов
   + 23 кадра + 2 ref + `numbers.md` + report/baseline/preview — байт-в-байт `138dfa84`; детекторы: подмена числа
   (27→28 в `vis26-15-noise`), удаление пункта, 6 пунктов, ATX, лишняя/снятая метка, сдвиг якоря, подмена id — красные.
3. **`test_vis194_15_browser_fill_overflow`** — Chrome 1280×900: 19 слайдов, `_page_contract_problems == []`, layouts
   title 2 / text 17 / hero 0; `FILL_DEBT_15 == {3,5,7,9,13,14,18}`, min fill 0.405 (слайд 3); `SHRUNK_OK_15 ==
   {1:'20px',2:'20px',4:'20px',6:'20px',8:'24px',10:'24px',17:'28px'}`, `SHRUNK_TITLE_15 == {1:'36px',2:'36px',4:'36px',
   6:'36px',8:'40px',10:'40px',17:'44px'}`; `minNonScript == 20`, `bodyClientWidth == 1824`, dots 19, «N / 19»,
   `blockText == section`; пилотные реестры 02/16 не расширены; детекторы: рост fill-долга (слайд 11), новое сжатие
   (слайд 3), overflow — красные.
4. **`test_vis195_15_production`** — слой VIS-26: `VIS26_KEYS` (14, +'15'), cells {}, marks 166 (+8 у 15), new 226
   (+17 у 15; 223 md + 3 code), key sets, marks_by/new_by/types_by; `_pinned_vis26_layer_errors == []`,
   `_pinned_vis26_new_cell_errors == []`; существующие 56 ячеек байт-в-байт (metadata — база + 8 slide); старшие слои
   (VIS07/09C/09F/08A/20/22/17/25/30) и `gen027` VIS-21 — прежние; манифест l15: notebook sha == `d7bd3b09…b804`
   (≠ `e7702022…91f8`), cache == `baeed209…7e5c`, `_verify_lesson('l15') == []`, diff == {cache_key, notebook_sha256,
   interact}; ADR 0047 рев. 31 / 0034 рев. 24, 0048/0049 обновлены; allowlist 506; `tests/README.md` обновлён.
   Детекторы: подмена sha тезиса/слоя, удаление id, битый notebook_sha/cache манифеста — красные.
5. **`test_vis196_15_boundaries`** — `git diff --name-only 138dfa84` ⊆ разрешённых путей §8; тронут только ноутбук 15
   (прочие ноутбуки и практики — байт-в-байт); существующие 56 ячеек (cell_type/source/outputs/execution_count/id)
   байт-в-байт, metadata — база + slide у 8; 17 новых md — ровно `{cell_type, metadata, source}`; `l15-sources`
   последняя, `vis26-15-checklist` предпоследняя; TOC 12 пунктов / 11 блоков, чтение 11, ENV-06 группы ==
   `[8,9]`,`[16,17]`,`[39,40]`; `figures/l15` — изменён только `manifest.json`; замороженные зоны не тронуты;
   assert'ы ре-бейзлайн-узлов не уменьшены; мастер и слой не ослаблены; `gen027` source == базе.

## 2. Логи прогонов

```
tests/test_VIS26_15.py -q -p no:cacheprovider
.....                                                                    [100%]
5 passed in 49.52s

tests/test_AI_core_untouched.py -q -k "vis26 or vis30 or vis25 or vis09"   (TEMP=C:\v2615t)
......                                                                   [100%]
6 passed, 81 deselected in 65.29s

tests/test_VIS26.py tests/test_VIS26_01..16.py -q -m "not slow and not aggregator"
(все пакетные тесты и мастер зелёные после точечного ре-бейзлайна; первичный прогон 65 passed / 4 boundary
 fixed, затем точечный прогон boundary: 6 passed; единственный оставшийся test_VIS18::test_vis158 проверяет
 «грязный» рабочий дифф и проходит после коммита пакета)

tests/test_VIS09b/c/f.py tests/test_VIS11.py tests/test_VIS16.py tests/test_VIS17.py tests/test_VIS19.py
tests/test_VIS20.py tests/test_VIS22.py tests/test_VIS23.py tests/test_VIS24.py tests/test_VIS25.py
tests/test_VIS27.py tests/test_VIS28.py tests/test_VIS21.py tests/test_VIS08a.py -q -m "not slow and not aggregator"
→ 212 passed, 13 failed → после точечных ре-бейзлайнов остались только известные пре-существующие красные
(VIS09f vis134, VIS22 browser, VIS25 freshness/browser, VIS28 2 node, VIS08a docker)

tests/test_VIS13.py tests/test_VIS29.py tests/test_VIS07.py tests/test_ENV40.py tests/test_ENV67.py
tests/test_ENV31.py tests/test_ENV33.py tests/test_ENV57c.py -q -m "not slow and not aggregator"
129 passed, 6 failed (все 6 — docker-проверки test_VIS07 из .venv-tests, известные пре-существующие)

tests/test_ENV06.py -k ENV16  → 2 passed
tests/test_ENV01.py -k ENV01E → 2 passed
```

Точечные перепрогоны после ре-бейзлайнов: `tests/test_VIS09f.py::test_inv_vis130_corpus_filter_facts`,
`::test_inv_vis133_hero_formula_and_corpus`, `tests/test_VIS11.py::test_vis84_detectors_mutants_are_caught`,
`tests/test_VIS21.py::test_vis176_boundaries_only_vis21_paths`, `tests/test_VIS27.py::test_vis198_rebaseline_by_fact`,
`::test_vis202_rebaseline_kept_tests_and_detectors`, `tests/test_VIS08a.py::test_inv_vis99_slideshow_unchanged`
— **7 passed**.

## 3. Машинные факты Chrome (1280×900)

`site_out/vis26-15-shots/tester-browser-facts.json` (ignored):
- 19 слайдов; layouts title 2 / text 17 / hero 0; over = ∅;
- `FILL_DEBT_15 = {3,5,7,9,13,14,18}`; min fill 0.405 (слайд 3);
- `SHRUNK_OK_15 = {1:'20px',2:'20px',4:'20px',6:'20px',8:'24px',10:'24px',17:'28px'}`;
  `SHRUNK_TITLE_15 = {1:'36px',2:'36px',4:'36px',6:'36px',8:'40px',10:'40px',17:'44px'}`;
- `minNonScript = 20`; `bodyClientWidth = 1824`; dots 19; «N / 19»; blockText == section.

Чтение 15 не изменилось: 11 слайдов, TOC 12 пунктов (11 блоков), digest `7d7c67b1…de20` == базе.
Корпус: 512 / 504 / 2042 / 492 / 271; layouts 130/342/13/19; героев 19; слой VIS-26 marks 166 / new 226;
ADR 0047 рев. 31, 0034 рев. 24. `VIS26_DONE` 14, `VIS26_DEBT` 3/58.

## 4. Известные пре-существующие красные (не чинились)

- `tests/test_VIS09f.py::test_inv_vis134_boundary_task_diff_and_frozen_corpus` — `site/build_site.py` после README-PR;
- `tests/test_VIS09e` self-guard `var:VIS26_12_BASE`;
- docker-тесты из `.venv-tests` (VIS06, VIS07 verify, VIS08a::vis95 — permission denied docker API);
- `test_VIS22::test_vis181_browser_figures_and_screenshots` и `test_VIS25::test_vis191_freshness_and_browser`
  (нет ignored скриншотов `site_out/vis22-shots`, `site_out/vis25-shots`);
- `test_VIS28::test_vis199_l02_cell36_dom` и `test_vis199_detector_red_on_old_render` (следствие VIS-30 по 02).
