# Тестер · VIS-26, пакет 12 — лекция 12 «Кластерные A/B-тесты» (ядро ADR_CORE)

**База:** `main`, HEAD `d6ad7512`. **Спека:** [specs/VIS-26-12.md](../specs/VIS-26-12.md).
**Пакетный тест:** [tests/test_VIS26_12.py](../tests/test_VIS26_12.py) (VIS-193.12…VIS-196.12).

## 1. Прогоны (нативно, `.venv-tests`, `PYTHONUTF8=1`, `-p no:cacheprovider`)

```
.venv-tests\Scripts\python.exe -m pytest tests\test_VIS26_12.py -q -p no:cacheprovider
.....                                                                    [100%]
5 passed in 45.47s
```

```
.venv-tests\Scripts\python.exe -m pytest tests\test_VIS26.py tests\test_VIS30.py tests\test_VIS18.py \
  -q -p no:cacheprovider -m "not slow and not aggregator"
```
`test_VIS26.py` и `test_VIS30.py` — зелёные (27 passed в первом прогоне тройки до устранения рабочих
untracked-файлов; после коммита `test_VIS18.py` также зелёный: `test_vis158_diff_within_spec_and_required_paths`
чувствителен к рабочему дереву — после коммита VIS-26 он зелёный).

```
$env:TEMP='C:\v2612t'; .venv-tests\Scripts\python.exe -m pytest tests\test_AI_core_untouched.py \
  -q -p no:cacheprovider -k "vis26 or vis30 or vis25 or vis09"
6 passed, 81 deselected in 58.83s
```

Все `tests/test_VIS26_*.py` — 5+5+10 пакетных и мастер; после ре-бейзлайнов зелёные (`test_VIS26_10` 5 passed,
`test_VIS26_01/16/03/04/05/06/07/09/10` — production/boundary зелёные).
Каскадные узлы прогнаны: VIS09b/c/e/f (VIS-130/VIS-133/VIS-33/VIS-77/VIS-80 зелёные; пре-существующий
`test_inv_vis134…` не чинился), VIS11 (9 passed), VIS13, VIS16/17/18/19/20/21/22/23/24/25/27/28/08a/29,
ENV06/40/67/31/33/57c, ENV01E, VIS07 (кроме docker-тестов), VIS30, VIS18 — после точечных ре-бейзлайнов.
Границы «только свои коммиты» (`VIS16/17/21/23/24/29/18`) чувствительны к рабочему дереву и зелены после коммита.

Известные пре-существующие красные не чинились: `test_VIS09f::test_inv_vis134…` (site/build_site.py после
README-PR), `test_VIS22::test_vis181_browser_figures_and_screenshots` и `test_VIS25::test_vis191_freshness_and_browser`
(нет ignored site_out-скриншотов), `test_VIS28::test_vis199_l02_cell36_dom` и детектор (следствие VIS-30 по 02),
docker-тесты из `.venv-tests` (VIS06/VIS07/VIS08a::vis95).

## 2. Инварианты VIS-193.12…196.12

- **VIS-193.12 (покрытие)**: TOC 18 пунктов (H1 1 + H2 11 + H3 6), блоков H2/H3 17 = 13 требуемых + 4 служ.
  («Библиотеки» i=1, «Функция: …» i=34, «Конец первой пары» i=40, «Источники» i=71); матрица покрытия **13/13**
  (7 — существующими заголовочными ячейками, 6 — новыми md-слайдами `title`); колода `marked`, `draft=false`,
  **14** слайдов (5 title + 9 text + 0 columns + 0 hero); 7 `section`, наследование проверено (`SECTIONS`);
  служебные `gen001`/`b14-func-md`/`b15-session-break`/`l12-sources`, особые `gen014/gen018/gen025/gen045/gen055/gen057`
  и все code/фигурные/interact в колоду не входят; `figures == 0` на всех слайдах. Детекторы: пропажа слайдов
  2/4/8/10/12, переименование title/section, новый ATX (TOC 18 блоков), метка служебной `gen001`/тяжёлой `gen018`
  (15 слайдов), снятие `slide` с `gen003`/`gen032`, перестановка `vis26-12-residual` — красные.
- **VIS-194.12 (тексты/композиция)**: 81 ячейка, 81 уникальный `_cell_id`, 17 меток (14 slide + 3 fragment),
  9 новых md (6 slide + 3 fragment, `only: true`), 8 помеченных существующих (все slide); `TITLES/LAYOUTS/SECTIONS/
  TC/FRAGMENTS/FIGS/CARDS` совпали; 9 тезисов == §4 спеки (sha256, `text_chars`, bold-лид у slide, 3–5 пунктов,
  без ATX, якорь `after`); `NUM_SOURCES` — 66 токенов, все подтверждены `source+outputs` базовых ячеек, лишних нет;
  манифест l12: 14 figures / 5 interact, `figures` и `_strip_t(interact)` равны `d6ad7512`; 28 static-файлов,
  100 plotly-кадров + 5 ref, `numbers.md`, report (`2e74d426…e9f7`), baseline (`b4bd6b8c…07f`), preview
  (`c1191e8b…4a51`) байт-в-байт; fingerprint `e65132cd…dc6e`; отчёт 212/206/6/35/400/25/1262, aspect 140/375.
  Детекторы: подмена числа/пункта/ATX/метки/якоря/id — красные.
  Chrome (1280×900, 14 слайдов): `_page_contract_problems == []`; layouts 5/9/0; over = ∅; `SHRUNK_OK_12 ==
  {2: '20px', 6: '28px', 8: '28px', 9: '24px', 11: '20px'}` (titleVar 36/44/44/40/36px), у прочих body 32px /
  title 48px; `FILL_DEBT_12 == {4,5,13}` (3 не-title с fill < 0,5; порог 0,5 не понижен), `FILL_MIN_12 == 0.324`
  (слайд 4); `minNonScript == 20`, `bodyClientWidth == 1824`, dots 14, «N / 14», `blockText == section`; пилотные
  реестры 02/16 не расширены; детекторы роста долга/сжатия/overflow — красные. Факты:
  `site_out/vis26-12-shots/tester-browser-facts.json`; скриншоты light/dark слайдов 2, 9, 14 —
  `site_out/vis26-12-shots/l12-*.png`.
- **VIS-195.12 (производство)**: слой VIS-26 — `VIS26_KEYS == ['01','16','03','04','05','06','07','09','10','12']`,
  cells {}, marks **137** (+8 у 12), new **174** (+9 md у 12; 171 md + 3 code); 12 — ядро, source 72 ячеек
  байт-в-байт (строгий `_vis26_source_ok`); `core_files_errors(12)` не применяется (конвенция 07/09/10), границы
  держит `test_vis196_12_boundaries`. Манифест l12: `_verify_lesson` пуст, notebook_sha256 == `baf0cb93…2494`,
  cache_key == `eb1f9735…d378`, tool/requirements/docker прежние; ADR 0047 рев. 28, 0034 рев. 21, 0048/0049;
  allowlist 506; tests/README. Детекторы: подмена sha тезиса/записи слоя/манифеста, удаление id из
  INSERTED_CELL_IDS, подмена ревизии — красные.
- **VIS-196.12 (границы)**: дифф от `d6ad7512` ⊆ §8; другие ноутбуки/практики байт-в-байт; существующие 72 ячейки 12
  (cell_type/source/outputs/execution_count/id) байт-в-байт, metadata = база + slideshow у 8 (все slide); 9 новых md —
  ровно `{cell_type, metadata{id, slideshow}, source}`; TOC 18, чтение 12, групп 2; `l12-sources` последняя,
  `vis26-12-avito` предпоследняя; `figures/l12` изменён только manifest.json; замороженные зоны не тронуты;
  assert'ы ре-бейзлайн-узлов не уменьшены; мастер и слой не ослаблены.

## 3. Не ослаблено

Детекторы-мутанты пакета 12 (покрытие, тексты/числа, манифест, слой, границы) сохранены и проверены;
мастер `test_VIS26.py` ловит пропажу покрытия/титула/новый H3; `test_AI_core_untouched.py` ловит подмену записей
слоя; порог fill 0.5 не понижен; пилотные реестры 02/16 не расширены; старые слои (VIS07 8, VIS09C 39,
VIS09F 19+2, VIS08A 46+4+18, VIS20 14+9, VIS22 12, VIS17 1, VIS25 0/16/22, VIS30 24/24/23) — без изм.
