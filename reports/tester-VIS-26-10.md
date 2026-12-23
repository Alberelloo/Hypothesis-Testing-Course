# Тестер · VIS-26, пакет 10 — лекция 10 «Futility-анализ»

**База:** `main`, HEAD `aed606c3`. **Спека:** [specs/VIS-26-10.md](../specs/VIS-26-10.md).
**Пакетный тест:** [tests/test_VIS26_10.py](../tests/test_VIS26_10.py) (VIS-193.10…VIS-196.10).

## 1. Прогоны (нативно, `.venv-tests`, `PYTHONUTF8=1`, `-p no:cacheprovider`)

```
.venv-tests\Scripts\python.exe -m pytest tests\test_VIS26_10.py -q -p no:cacheprovider
.....                                                                    [100%]
5 passed in 48.49s
```

```
.venv-tests\Scripts\python.exe -m pytest tests\test_VIS26.py tests\test_VIS26_01.py ... tests\test_VIS26_10.py \
  -q -p no:cacheprovider -m "not slow and not aggregator"
49 passed in 377.11s (0:06:17)
```

```
$env:TEMP='C:\v2610t'; .venv-tests\Scripts\python.exe -m pytest tests\test_AI_core_untouched.py \
  -q -p no:cacheprovider -k "vis26 or vis30 or vis25 or vis09"
6 passed, 81 deselected in 57.73s
```

Каскадные узлы (VIS09b/c/e/f, VIS11/13/16/17/18/19/20/21/22/23/24/25/27/28/08a/29, ENV06/40/67/31/33/57c, ENV01E,
VIS07, VIS30, VIS18) прогнаны после ре-бейзлайнов; результаты — в §5 и в `reports/reviewer-VIS-26-10.md`.
`tests/test_VIS18.py::test_vis158_diff_within_spec_and_required_paths` проверяет чистоту рабочего дерева — до коммита
пакета закономерно красный (в диффе ещё нет коммита VIS-26; после коммита зелёный).

Известные пре-существующие красные не чинились: `test_VIS09f::test_inv_vis134…` (site/build_site.py после
README-PR), `test_VIS22::test_vis181_browser_figures_and_screenshots` и `test_VIS25::test_vis191_freshness_and_browser`
(нет ignored site_out-скриншотов), `test_VIS28::test_vis199_l02_cell36_dom` (следствие VIS-30 по 02), docker-тесты из
`.venv-tests`.

## 2. Инварианты VIS-193.10…196.10

- **VIS-193.10 (покрытие, `test_vis193_10_coverage_and_deck`)**: TOC 26 пунктов (H1 1 + H2 9 + H3 9 + H4 7), блоков
  H2/H3 18 = 15 требуемых + 3 служ. («Библиотеки» i=2, «Функция: …» i=23, «Источники» i=71); матрица покрытия
  **15/15** (10 блоков — существующими ATX-ячейками, 5 — новыми md-слайдами `title`); колода `marked`, `draft=false`,
  **16** слайдов (2 title + 14 text + 0 columns + 0 hero); 8 `section`, наследование проверено (`SECTIONS`); служебные
  `Ta74aL4VNdpM`/`b14-func-md`/`l10-sources`, тяжёлые `md-005`/`md-008`/`md-016`/`md-031`/`md-037` и все
  code/фигурные/interact в колоду не входят; `figures == 0` на всех слайдах. Детекторы: пропажа слайдов 1/4/10/12/15,
  переименование title/section, новый ATX (TOC 19), метка служебной/тяжёлой, снятие `slide` с `md-001`/`2b4affdb`,
  перестановка `vis26-10-when` — красные.
- **VIS-194.10 (тексты/композиция, `test_194_10_texts_composition_figures` + Chrome
  `test_vis194_10_browser_fill_overflow`)**: 86 ячеек, 86 уникальных `_cell_id`, 25 меток (16 slide + 9 fragment),
  14 новых md (5 slide + 9 fragment, `only: true`), 11 помеченных существующих (все slide); `TITLES/LAYOUTS/SECTIONS/
  TC/FRAGMENTS/FIGS/CARDS` совпали; 14 тезисов == §4 спеки (sha256, `text_chars`, bold-лид у slide, 3–5 пунктов,
  без ATX, якорь `after`); `NUM_SOURCES` — 21 токен, все подтверждены `source+outputs` базовых ячеек, лишних нет;
  манифест l10: 3 figures / 3 interact, `figures` и `_strip_t(interact)` равны `aed606c3`; 6 static-файлов,
  60 plotly-кадров + 3 ref, `numbers.md`, report (`2e74d426…e9f7`), baseline (`b4bd6b8c…07f`), preview
  (`c1191e8b…4a51`) байт-в-байт; fingerprint `e65132cd…dc6e`; отчёт 212/206/6/35/400/25/1262, aspect 140/375.
  Детекторы: подмена числа/пункта/ATX/метки/якоря/id — красные.
  Chrome (1280×900, 16 слайдов): `_page_contract_problems == []`; layouts 2/14/0; over = ∅; `SHRUNK_OK_10 == {}`
  (body 32px / title 48px на всех); `FILL_DEBT_10 == {2,3,4,5,6,7,9,10,11,13,14,15}` (12 не-title с fill < 0,5;
  порог 0,5 не понижен), `FILL_MIN_10 == 0.297` (слайд 2); `minNonScript == 20`, `bodyClientWidth == 1824`,
  dots 16, «N / 16», `blockText == section`; пилотные реестры 02/16 не расширены; детекторы роста долга/сжатия/
  overflow — красные. Факты: `site_out/vis26-10-shots/tester-browser-facts.json`.
- **VIS-195.10 (производство, `test_vis195_10_production`)**: слой VIS-26 — `VIS26_KEYS ==
  ['01','16','03','04','05','06','07','09','10']`, `cells == {}`, marks **129** (+11 у 10), new **165** (+14 md у 10;
  162 md + 3 code), 10 — не ядро, `{cid} ⊆ INSERTED_CELL_IDS`, `_pinned_vis26_layer_errors == []`,
  `_pinned_vis26_new_cell_errors('10') == []`; старшие слои без изм. (VIS07 8, VIS09C 39, VIS09F 19+2, VIS08A 46+4+18,
  VIS20 14+9, VIS22 12, VIS17 1, VIS25 0/16/22, VIS30 24/24/23); манифест l10: `notebook_sha256` == sha ноутбука ==
  `18f29d346d707599f268f9cbcd0e2f8a35f957b07cc36c0e0120504639cee939` (≠ `2a1a24bd…6d24`), `cache_key` ==
  `_cache_key(...)` == `bf1b3d2d1a0e16f647375a956b5a484d1d1d19f2c2c4d5c5a174fd712a9a7fb7` (≠ `440f2135…4e73`),
  `tool_sha256` `732dc7b6…1458`, `requirements_sha256`/`docker_image_id` прежние, `_verify_lesson('l10') == []`;
  ADR 0047 рев. **27**, 0034 рев. **20**, 0048 + «VIS-26, пакет 10», 0049 + дополнение; allowlist 506; README обновлён.
  Детекторы: подмена sha тезиса/записи слоя, удаление id из `INSERTED_CELL_IDS`, подмена sha/cache манифеста,
  ревизии ADR — красные.
- **VIS-196.10 (границы, `test_vis196_10_boundaries`)**: `git diff --name-only aed606c3` ⊆ разрешённых путей §8;
  ноутбук 10 — единственный изменённый в папке курса; существующие 72 ячейки 10 (cell_type/source/outputs/
  execution_count/id) байт-в-байт, metadata байт-в-байт кроме `slideshow` у 11 (все slide), прочих меток нет;
  14 новых md — `{cell_type, metadata{id, slideshow{slide_type, only}}, source}`, без top-level id, без ATX;
  служебные/тяжёлые/code-ячейки без меток; последняя — `l10-sources`, предпоследняя — `vis26-10-passed`;
  `figures/l10` изменён только `manifest.json`; замороженные области (course_viz/env/design/site/data/тулчейн/
  `specs/VIS-26.md`/research/voice-defense) не тронуты; assert'ы ре-бейзлайн-узлов не уменьшены; слой VIS-26 жив;
  мастер не ослаблен (`_covered_map` ловит пропажу покрытия 10).

## 3. Факты корпуса (сборка после пакета)

чтение **512** (без изм.), колода **493** (502−25+16), ячеек **1981** (+14), меток **394** (+25), slides-only
**210** (+14), layouts **142/306/26/19** (title 149−9+2; text 306−14+14; columns 28−2; сумма 493), героев **19**
(без изм.); `VIS26_DONE` — 10 лекций, `VIS26_DEBT` — **7 лекций / 101 блок**; чтение 10 — 25 слайдов, TOC 26
пунктов (18 блоков), digest чтения `4ee60ea218ca26616bc97f4ebc0d3db1db162de5386770995dd42ea373ba34b6` == базе;
групп ENV-06 у 10 — 8.

## 4. L10-факты

86 ячеек; 25 меток (16 slide + 9 fragment); 14 only; deck 16 (2/14/0/0); 8 секций; 9 фрагментов; text_chars
`[19, 358, 397, 426, 293, 369, 338, 536, 1174, 564, 424, 378, 739, 557, 549, 511]`; figures в колоде 0.

## 5. Каскад (итог)

- `test_VIS26.py` (мастер) — зелёный (в 49 passed); `test_VIS30.py` — зелёный; `test_AI_core_untouched.py`
  (-k vis26/vis30/vis25/vis09) — 6 passed.
- `test_VIS09b/c/e/f`, `test_VIS11/13/16/17/18/19/20/21/22/23/24/25/27/28/08a/29`, `test_ENV06/40/67/31/33/57c`,
  `test_ENV01 -k ENV01E`, `test_VIS07` — после точечных ре-бейзлайнов (факты §7 спеки) зелёные; известные
  пре-существующие красные (VIS09f::vis134 и др.) остались как были и не чинились.
- `test_VIS18` — после коммита пакета: дерево чистое, 493/история 27/ADR 27-20 зелёные.
