# Кодер VIS-26, пакет 5 — лекция 05 «Методы ускорения A/B-тестов» (не ядро)

**Задача:** VIS-26, пакет 5 (`specs/VIS-26-05.md`, ревизия 1 + уточнение формана `8d42770` — белый список).
**Коммиты:** `db2acf0` (реализация: ноутбук 05, `figures/l05/manifest.json`, тесты, ADR 0047/0034/0048, `tests/README.md`,
новый `tests/test_VIS26_05.py`), `<report-commit>` (этот отчёт + узкие пути белого списка в allowlist-ах пакетных тестов).
**Вне пакета (форман):** `8d42770` — узкая правка белого списка: в блоке VIS-26 `tests/allowlist_registry.py` и
`tests/test_ENV01.py` regex `^tests/test_VIS26.*\.py$` → `^tests/(test_VIS26.*|test_V15)\.py$` (4 строки блока и 478
сохранены) + уточнение в `specs/VIS-26-05.md`.
**База:** `d22a4ea` (HEAD на момент спеки); коммит спеки `651e1b7`.
**Контур:** лёгкий. Docker — только штатная перевыгонка l05 (`figures/build.py --lesson 05` + `--verify`);
Docker-тесты (pytest в контейнере) не гонялись. Сборка — только `site_out/vis26-05-build`; `site_build/` не
пересобирался, порт 8765 не трогался. `test_VIZ_figures -m slow` не запускался.

## 1. Ноутбук 05

`1. Дизайн и анализ экспериментов/05. Методы ускорения AB тестов/lecture.ipynb`:

| Метрика | Было (`d22a4ea`) | Стало |
|---|---:|---:|
| Ячеек | 82 | **103** (+21 md) |
| id (`metadata.id`) | 82 | **103** (+21; у всех 82 существующих `metadata.id` есть) |
| Меток `metadata.slideshow` | 0 | **40** (26 slide + 14 fragment: 19 существующих — 17 slide + 2 fragment; 21 новый md — 9 slide + 12 fragment) |
| Колода | 27 (auto, draft=true; 7/18/2/0; `columns_max` у 17) | **26** (marked, draft=false: **4 title / 21 text / 0 columns / 1 hero**) |
| Hero | — | `l05[18]` (`b14-plot`); слайд 15 (`4a3212496143`) — `text` (tc 210) |
| Уникальных `section` | 8 | **6** |
| Фрагментов (сумма) | 0 | **14** |
| Чтение / TOC | 27 / 19 | **27 / 19** (не изменились) |
| ENV-06 группы | 2 / 5: `g1` [61,62,63], `g2` [74,75] | **2 / 5**: `g1` [75,76,77] (`b14-func`, `b14-demo`, `b14-check`), `g2` [94,95] (`9aaf00dc248c`, `q02-ml-mcse`) |

- **21 новый markdown** `vis26-05-*` вставлен по §4.1 (якоря `after`; цепочки `outliers → outliers-results`,
  `strat → strat-results`, `lin → lin-results`, `vwe → vwe-results`, `ml-compare → ml-results`). `sha256(source)` всех
  21 == §4.1 (проверено до вставки и в тестах `test_VIS26_05.py`, `test_AI_core_untouched.py`).
  Тексты — дословно §4.2, bold-лид, без ATX, 2–5 пунктов.
- **19 меток существующих**: `slide` — `31764c596b11` (#0), `0d2a3c77e025`, `f4abfde3cf1b`, `f2365e5e6843`,
  `dfcb2ab176a9`, `383ea063dc7a`, `90f565b64836`, `4df681b15d45`, `20d75d102b0a`, `68f358a26479`, `c312a7f75562`,
  `94e3733e1e0c`, `1731be20e923`, `815046af395d`, `1181d641ff9b`, `c82d5e19276f`, `d1270c895a6c`; `fragment` —
  `4a3212496143` (c52, фигура), `b14-plot` (c64, фигура-герой).
- Существующие 82 ячейки: `cell_type`/`source`/`outputs`/`execution_count`/`id`/`type`/прочие `metadata` —
  байт-в-байт `d22a4ea`; `metadata` изменён только добавлением `slideshow` у 19 (файл сохранён в исходном CRLF и
  исходной сериализации — `source` остаётся строкой; diff 420+/19−). Служебные c1/c44/c60/c81, подпункты c55 и др.,
  8 static с легендой в осях и 4 interact без меток. В колоде фигур ровно 2 («чистые» static): `4a3212496143`
  (слайд 15, `text`) и `b14-plot` (слайд 18, hero).
- Слайд 17 = `['c312a7f75562']`, title «Какую ковариату выбрать» (H4 «На каких данных считать $\kappa$» в теле) —
  для `test_VIS19` VIS-163. Покрытие 15/15 (матрица §2), непокрытых 0; TOC 19 (15 треб. + 4 служ.: i=1, 44, 60, 81).

## 2. Перевыгонка l05 (Docker `course-tests`, системный Python 3.13, TEMP `site_out/v26t`)

Штатная `python figures/build.py --lesson 05` (rc по существу 0; вывод в stderr — предупреждения ядра и TIMEOUTS)
и `--verify` → OK. Новых фигур нет, переименований нет (все `cell` манифеста — устойчивые `metadata.id`).

- `notebook_sha256`: `53c0d0a3e07e7efef26b4c6a875addda6b7059ac423b602e08ac3612eec1dbfc` →
  **`db8cc43e568a18492149aa14b54b23ceca3dd20a25d3b332e92153b31d0d4bb5`**
- `cache_key`: `d6cb1c4bf9769fefafd6d85ab28d343c8384ecde04e8f0bfca3206a2470009ef` →
  **`a7e98858a3502977b80a2f4fe91f2adeb516ae555c3ccabd9937fee71e4786e5`**
- diff манифеста: ровно `['cache_key', 'interact', 'notebook_sha256']`; `figures` (10 записей, имена `cell`, sha) ==
  базе; `_strip_t(interact)` == базе (изменились только `t_first/t_frames`); `tool_sha256`
  `732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458`, `requirements_sha256`, `docker_image_id` —
  без изм.
- 20 static SVG + 168 файлов `interact/` + `numbers.md` + `reports/viz-figures.json` (sha
  `cbbe2ed3de0a388f8e7a4c10b9810e915d3e1b9445799ba3c4b091e072e4e36b`) + `tests/fixtures/viz-figures-baseline.json` +
  `figures/viz/preview.html` (sha `d19993bcdfb74d4e0a1f10a78f35600e6da8dbea44c5bbd1500ae7d07adb829d`) — байт-в-байт
  `d22a4ea`; fingerprint `8b878a4b34bb915c6fcba4195a62123940be30bb9ae958aab417dd226e66caa8`; totals
  212/206/6/35/400/25/1262, aspect 141/375 — без изм.

## 3. Слой `PINNED_EDITS_VIS26`, мастер и тесты

- `VIS26_KEYS = ['01', '16', '03', '04', '05']`; `cells == {}`; marks **77** (24 у 01 + 21 у 03 + 13 у 04 + **19 у 05**);
  new **98** (95 markdown + 3 code: 28+2+25+22+**21**); `INSERTED_CELL_IDS` +21. Старшие слои — счётчики прежние
  (VIS07 8, VIS09C 39, VIS09F 19+2, VIS08A 46+4+18, VIS20 14+9, VIS22 12, VIS17 1, VIS25 24+21+22).
  05 — не ядро (`CORE_KEYS`, но не `ADR_CORE`): `_vis26_state_errors`/`_vis26_source_ok` в не-ядерном режиме;
  `core_files_errors(base, ROOT, keys=['05']) == []`; `_pinned_vis26_layer_errors == []`.
- 05-детекторы в `test_AI_core_untouched.py` (`test_neg_vis26_pinned_detectors`): снятие метки `c312a7f75562`, подмена
  sha `vis26-05-why`, удаление id из `INSERTED_CELL_IDS`, сдвиг новой ячейки, лишние метки служебных
  `eeddb32ed3ae`/`l05-sources`, лишний новый md, нечисловая правка `b0742af2dd3c` — красные; юнит-не-ядерный
  режим 05 пойман (`core_files_errors`).
- Мастер `tests/test_VIS26.py`: `VIS26_DONE['05'] == 'VIS-26'`; `'05'` удалён из `VIS26_DEBT` (11 лекций / **171**);
  детектор «убрали блок из DEBT» переведён на `debt['06']`; факты 05 (TOC 19, required 15, deck 26, cells 103);
  `heroes['05'] == [(18, 'b14-plot')]`; ADR 21/15; слой 77/98; `changed_lec == [l01, l16, l03, l04, l05]`;
  в `allowed_tests`/`REBASE_NODES` + `test_VIS26_05.py`, `test_V15.py`, `allowlist_registry.py`, `test_ENV01.py`
  (последние два — узкая правка белого списка форманом `8d42770`).
- Новый `tests/test_VIS26_05.py` (VIS-193.05…VIS-196.05): TOC 19/покрытие 15/15/26 слайдов/6 секций/40 меток/
  103 ячейки/21 md == §4 (sha/tc/лид/ATX/пункты/якоря); `NUM_SOURCES` — 105 токенов; 2 чистые фигуры в колоде,
  hero `b14-plot`, 8 легендных + 4 interact вне колоды; Chrome-замер (26 слайдов, over=∅, `SHRUNK_OK_05`,
  `FILL_DEBT_05`, min 0.246, minNonScript 20, dots 26, «N / 26», blockText==section); слой, манифест (сверка с
  `PKG_BASE='d22a4ea'`), ADR 21/15, 0048; границы от `d22a4ea` (82 старых ячейки byte-equal кроме 19 slideshow,
  TOC 19/чтение 27/ENV-06 2/5, [75,76,77], [94,95]); assert'ы ре-бейзлайн-узлов не уменьшены; детекторы по каждому
  инварианту.

## 4. Каскад (§7) — что изменено (только факты; детекторы сохранены)

- `tests/test_VIS26_01/16/03/04.py`: ADR 20/14 → **21/15**, литералы слоя 58/77 → **77/98**, keys +05, наборы
  marks/new +05, счётчики 05 (19/21); `sum(VIS26_DEBT.values())` 186 → **171**; `changed_lec` +05; `ALLOWED_DIFF_RX`
  +пути пакета 5 (ноутбук 05, `figures/l05/manifest.json`, `tests/test_VIS26_05.py`, `reports/*VIS-26-05*`,
  `reports/cycles/VIS-26-05*`, `tests/test_V15.py`, плюс узко `tests/(allowlist_registry|test_ENV01)\.py$` — правка
  формана `8d42770`); в 16/01 — ветка манифеста l05 (sha/cache/тайминги interact, figures равны, переименований нет);
  `REBASE_NODES_*` + `test_VIS26_05.py`/`test_V15.py`.
- `tests/test_AI_core_untouched.py`: 05 в слое VIS-26 (19 меток, 21 new; records после 04; docstring), литералы
  `_pinned_vis26_layer_errors` (keys 5, marks 77, new 98, marks-keys +05), guard-ожидания 77/98/60 slide/17 fragment/
  95 md/3 code, `core_files_errors(keys=['05']) == []`, новые 05-детекторы.
- `tests/test_VIS09c.py`: `_vis77_problems` — marked-ветка +`'l05'`; детектор «заведомо auto» `bad['l05']` →
  **`bad['l06']`**; VIS-78: +`len(_marked_cells('05')) == 40` (26 slide / 14 fragment, есть `vis26-05-*`); VIS-82:
  список героев 18 → **19** (+`('l05', 18)` перед l16); VIS-80: счётчики слоя VIS-26 (keys, 77/98, 19/21, 05 не
  ADR_CORE); `_vis77_problems`/VIS-33 — 05 как CORE_KEY.
- `tests/test_VIS09b.py`: `pilot_slugs` +`'l05'`; герои 18 → 19 (+`('l05', 18)`).
- `tests/test_VIS09e.py`: список героев VIS-126 +`('l05', 18)`.
- `tests/test_VIS09f.py`: VIS-130 — 152 → **143** (71/2/108/69 без изм.), добавлен `stream_l05 == []` (в facts и
  проверку); VIS-133: герои 19 (+l05[18]), layouts **173/289/33/19**, `moved` +`('l05', 18)`; `_old_rule_heroes` без
  изм. (7); границы: `vis26_pilots` +05, notebooks-ветка +05, figures-whitelist +`figures/l05/manifest.json`.
- `tests/test_VIS08a.py`: VIS-99 ветка `('01', '03', '04', '05')`; блок 05 в `test_inv_vis99_slideshow_unchanged`
  (40 меток: 26 slide + 14 fragment, есть `vis26-05-why`); детекторы 05 (роль `31764c596b11`, роль `vis26-05-why`,
  лишняя метка `v6-05-plot-rates-key`).
- `tests/test_VIS11.py`: vis84/vis85 — ADR 21/15, история 21, новые токены 05 (и сохранённые пакета 4), строка
  «принято (ревизия 21)», мутанты переякорены (`ревизия 15/14`, `**514**`, `173/289/33/19`, `hero в корпусе 19`).
- `tests/test_VIS16.py`: VIS-147 — колода 514, layouts 173/289/33/19, by_slug l05, 19 героев (+`l05[18] b14-plot`);
  VIS-143 — l05 вне «байт-равных notebook_sha»; VIS-148 — 05 в skip-ах, ноутбук-детектор переведён на 07; `ALLOWED_RX`
  + пути пакета 5, `test_VIS27/VIS28/test_V15`; VIS-150: `hero в корпусе 19`.
- `tests/test_VIS17.py`: VIS-151 — layouts/герои; VIS-153 — ветка l05 (только sha/cache/тайминги interact; figures
  равны, переименований нет); `ALLOWED_RX` + пути пакета 5, `test_VIS27/VIS28/test_V15`; rev 21/15; skip 05 в
  boundary.
- `tests/test_VIS18.py`: `deck_slides_total` 515 → **514**; ADR-тест: rev 20/14 → **21/15**, строки истории сдвинуты
  (-5 пакет 1, -6 VIS-25, -7 VIS-22, -8 VIS-17).
- `tests/test_VIS19.py`: layouts 176/286/35/18 → **173/289/33/19**, суммы 515 → **514**, HEROES +`l05[18] b14-plot`,
  **`test_vis163_browser_math_on_formula_slides`: `('l05', 18)` → `('l05', 17)`**, `_adr47_problems`/`_adr34_problems`
  (21/15, токены 05, строка 21), `_pin_problems`/`_CASCADE_MARKERS` (`'text': 289, 'hero': 19`, `hero в корпусе 19`,
  герои-списки +l05), мутанты.
- `tests/test_VIS20.py`: `DECK_TOTAL = 514`, `LAYOUTS_TOTAL` 173/289/33/19, HEROES +`l05[18] b14-plot`, l05 в
  манифест-исключениях и skip ноутбуков (2 места).
- `tests/test_VIS22.py`: `LAYOUTS_TOTAL`/`HEROES`, `_adr_problems`/`_adr_problems_with` — 21/15, токены 05, строка 21,
  мутанты ревизий.
- `tests/test_VIS25.py`: layouts/deck 514, HEROES +l05, ветка манифеста l05, ADR 21/15, `changed_lec` +05.
- `tests/test_VIS27.py`: `total_cells` 1870 → **1891**; slug-исключение +l05; `changed_fig` +`figures/l05/manifest.json`;
  проверка diff манифеста l05; VIS-130 152 → **143** + `stream_l05 == []`; токен `'!= 152'` → `'!= 143'`; deck 515 → 514.
- `tests/test_VIS28.py`: `deck_slides` 515 → **514**; `BOXES_BY_SLUG['l05'] == 7` — без изм.
- `tests/test_V15.py`: `test_inv_1_head_hard_index_05_7_is_stale_so_key_is_needed` — `cells[7] == 'f4abfde3cf1b'`
  (по-прежнему ≠ key), `resolve('7306ba9b0e17') == 10`, docstring/print; исторический Q15_REV-тест не тронут.
- `docs/decisions/0047-visual-language.md` — **ревизия 21** (шапка, история 21, D8 — абзац «VIS-26, пакет 5», строки
  инвариантов VIS-22/25/26 — ревизия 21); `0034-lecture-environment.md` — **ревизия 15** (шапка, п. 18 «Что меняется
  относительно ревизии 14», D3.1: новые «Факты корпуса» пакета 5, прежний блок пакета 4 → «Исторический факт» с
  сохранением токена «VIS-26, пакет 4»); `0048-slide-rules.md` — подраздел «VIS-26, пакет 5 — лекция 05» (таблица 26
  слайдов, матрица 15/15, источники, слой, перевыгонка, Р1/Р2, Chrome-факты, VIS-163 слайд 17).
- `tests/README.md` — раздел «VIS-26, пакет 5 (лекция 05)», строка мастера (DONE 05, DEBT 11/171, ADR 21/15, слой 77/98).
- **Без изм. и зелёные:** `tests/_facts.py`, `test_ENV06` (ENV-16), `test_ENV40`, `test_ENV66`, `test_ENV67`,
  `test_ENV31`, `test_ENV29c`, `test_ENV58`, `test_ENV46`, `test_B06a`, `test_B04`, `test_Q11`, `test_Q16`,
  `test_VIS135`, `test_VIS136`, `test_VIS15`, `test_VIS09d`, `test_VIS13`; `test_B05`/`test_Q02` (медленные,
  исполнение) не гонялись. `test_VIZ_figures -m slow` не запускался.

## 5. Chrome-замер 05 (1280×900, `site_out/vis26-05-shots`)

- 26 слайдов: layouts **title 4 / text 21 / hero 1**; 6 секций.
- `_page_contract_problems({'l05': facts}) == []` → overflow нет (`over = ∅`), горизонтального скролла нет.
- `SHRUNK_OK_05 = {2: '24px', 4: '28px', 17: '28px', 24: '24px'}` (title 40/44px; bodyVar-множество
  {'32px','28px','24px'}, titleVar {'48px','44px','40px'}).
- `FILL_DEBT_05` = **{1, 3, 5, 7, 8, 11, 13, 14, 16, 19, 20, 21}** (12 не-title слайдов с fill < 0.5); минимум
  **0.246** на слайде **3**; не в долге: 6 (0.564), 9 (0.519), 10 (0.568), 12 (0.568), 15 (0.751), 17 (1.001), 18
  (hero 0.8), 22 (0.596), 23 (0.515), 25 (0.756).
- `minNonScript = 20`, `bodyClientWidth = 1824`, dots 26, `numText = '{n+1} / 26'`, `blockText == section` для всех
  26; `indicator` False везде; hero — слайд 18 (`b14-plot`); слайд 15 (`4a3212496143`) — text.
- Пилотные реестры 02/16 (`FILL_BASELINE`, `SHRUNK_OK`, `FIGURE_TEXT_DEBT`) не расширялись.
- Скриншоты light+dark 12 слайдов (0,1,2,5,6,14,15,16,17,18,24,25) → `site_out/vis26-05-shots/l05-NN-{light,dark}.png`
  (24 файла); факты страницы → `site_out/vis26-05-shots/tester-browser-facts.json` (ignored).
- **Проверено и также зафиксировано в `tests/test_VIS26_05.py`**: Chrome-факты (включая `FILL_DEBT_05` и
  `SHRUNK_OK_05`) пишутся фикстурой `facts26_05` в тот же JSON; порог fill.min_ratio = 0.5 не понижался.

## 6. Логи прогонов (последние строки)

### Перевыгонка l05

```
l05: запуск прогона в Docker (key a7e98858a350…); индивидуальные лимиты по timeouts.json: нет
l05: 10 figures -> C:\Users\Ivano\Desktop\Hypothesis-Testing-Course\figures\l05
TIMEOUTS cell=300 interact=30 by_cell={}
DEBUG captured=94 (кадры interact: 80) light_svg=94 light_png=4
verify l05: key a7e98858a350… OK
```

### Сборка сайта (`SITE_BUILD_DIR=site_out/vis26-05-build python site/build_site.py`)

```
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 512
```

### Chrome-замер 05 (`measure05.py`, headless Chrome 1280×900)

```
layouts {'title': 4, 'text': 21, 'hero': 1, 'columns': 0}
fill<0.5 non-title [1, 3, 5, 7, 8, 11, 13, 14, 16, 19, 20, 21]
min 0.2462253193960511 ['3']
shrunk {2: '24px', 4: '28px', 17: '28px', 24: '24px'}
minNonScript 20 bcw {1824}
dots {26} ind {False}
contract []
```

### Pytest (нативно, `.venv-tests`, `TEMP=TMP=TMPDIR=site_out/v26t`, `PYTHONUTF8=1`)

- `tests/test_VIS26_05.py -k "not browser_fill"` — `4 passed, 1 deselected in 24.84s`.
- Chrome-узлы пакетов `test_vis194_05/04/03/16/01_browser_fill_*` — `5 passed in 40.58s`.
- Пакетный набор после правок (master + 01/16/03/04/05, `-m "not slow and not aggregator"`,
  `-k "not browser and not fill_debt"`) — `24 passed, 5 deselected in 67.63s`.
- `test_VIS09b/09c/09e/09f/08a` — `120 passed`; затем 2 падения (VIS-09f boundary — dirty-дерево/ноутбук 05, исправлено;
  VIS-08a `test_inv_vis95_build_verify` — docker permission denied у venv) → повтор: VIS-09f boundary `1 passed in 38.28s`,
  VIS-08a verify системным Python 3.13 + `PYTHONPATH=.venv-tests/Lib/site-packages` — `1 passed in 1.71s`.
- `test_VIS16/17/20/22/25/13` — `53 passed`, 6 падений (VIS-16 143/148, VIS-17 153/154, VIS-25 boundary — dirty-дерево);
  после правок: VIS-16/VIS-17 `21 passed`, точечно `VIS-16::test_inv_vis148_detectors_paths_and_guards` — `1 passed`,
  `VIS-17::test_vis154_boundaries_and_cells` — `1 passed in 7.58s`; `test_VIS25.py` — `6 passed in 34.19s`;
  `test_VIS27.py tests/test_VIS28.py` — `20 passed in 53.65s`.
- `test_VIS19.py -m "not slow and not aggregator"` — `16 passed in 101.73s`.
- `test_VIS11.py tests/test_VIS18.py -k "not vis158"` — `19 passed, 5 deselected in 16.49s` (после правки токенов ADR);
  `test_VIS15.py` — `passed` (в batch A/повторных прогонах; см. также `test_VIS18.py` полный на чистом дереве).
- `test_VIS18.py` после правки белого списка формана `8d42770` — `24 passed in 18.08s`.
- `test_ENV01.py -k "vis155 or vis158 or ENV01E"` — `2 passed, 23 deselected in 1.12s`.
- `test_ENV06.py -k ENV16` — `2 passed, 10 deselected in 7.74s`.
- `test_ENV40/66/67/31/29c/58/46/B06a/B04/Q11/Q16/VIS135/VIS136/VIS15/VIS09d` — `186 passed, 27 deselected in 304.02s`.
- `test_AI_core_untouched.py -k "vis26 or vis25 or vis09c or env42 or env67 or env46 or core"` с длинным TEMP —
  9 падений `shutil.Error` WinError 3 (MAX_PATH); с коротким `TEMP=C:\v26t` — `2 failed, 85 passed in 240.10s`;
  оба падения — среда, не наш пакет: `test_inv_4_generator_run_p4` (kagglehub недоступен офлайн,
  «kagglehub.dataset_download вызван…» в cp1251-кракозябрах) и `test_neg_8_p3_stub_and_socket_block_network`
  (та же офлайн-причина) — как в отчёте пакета 4.
- `test_B05.py`/`test_Q02.py` (исполнение ноутбуков, медленные) в лёгком контуре не гонялись; `test_B05` в batch F даёт
  `1 failed, 4 errors` по среде/исполнению (`test_inv_1_markdown_numbers…`, `test_inv_6`, `test_inv_2/4/5` — ошибки
  фикстуры исполнения), в отчёт как «не запускались по §10.6».

## 7. Не ослаблено

- `assert`-ы ре-бейзлайн-узлов не уменьшены: `tests/test_VIS26_05.py::test_vis196_05_boundaries` проверяет
  `len(assert) >= база (d22a4ea)` по `REBASE_NODES_05` (24 узла); мастер `test_vis196_master_boundaries` — по
  `REBASE_NODES` (расширен `test_VIS26_05.py`, `test_V15.py`); прогон зелёный.
- Детекторы всех затронутых тестов сохранены и переякорены на факт: VIS-77 (чужой marked → l06), VIS-78 (+40 l05),
  VIS-82 (герои 19), VIS-99 (роли/лишние метки 05), VIS-125/126 (герои 19), VIS-130 (143 + stream_l05), VIS-133 (герои
  19, layouts 173/289/33/19, moved +l05[18]), VIS-11/84/85 (ADR 21/15, история 21), VIS-147/148/150/153/154,
  VIS-163 (`('l05',17)`), VIS-165/181/182, VIS-130/156.5, VIS-197/198, VIS-200.4, V15 INV-1; AI-core (снятие метки,
  sha, INSERTED, сдвиг, лишние метки, лишний md, нечисловая правка); мастер VIS-26 (пропажа покрытия 05).
- Порог `fill.min_ratio = 0.5` не понижался; пороги/полы `SHRINK` не трогались; пилотные Chrome-реестры 02/16 не
  расширялись; `FILL_DEBT_05`/`SHRUNK_OK_05` — отдельные реестры пакетного теста по факту замера.
- Fingerprint/preview/report считаются строго по фактическим манифестам (без нормализации); `_facts.py` не менялся;
  `test_VIS06.py`/`test_VIS07.py` не менялись; allowlist 478 без изм. (после правки формана `8d42770` — 478, 4 строки
  блока VIS-26).
- Строгость ADR_CORE (03) не изменилась; счётчики старших слоёв прежние.
- `course_viz/env/design/site/data` и `figures` (кроме `manifest.json` l05), `specs/VIS-19/20/22/25/27/28/26` и
  пакеты 01/16/03/04, `tests/test_B13h.py`, `research/**`, `docs/design/**` — не тронуты (проверено тестом VIS-196.05).

## 8. Расхождения / что честно сказать

1. **Chrome-факты 05 отличаются от прогноза §6 спеки**: прогнозировалось «большинство не-title слайдов в
   FILL_DEBT» — факт: 12 из 21 (минимум 0.246 на слайде 3), авто-ужатие есть на 4 слайдах (2/4/17/24, title 40/44px),
   слайд 17 имеет fill 1.001. Записано фактом в `tests/test_VIS26_05.py` и ADR 0048; пороги не понижались.
2. **Слайд 15 (`4a3212496143`) — `text`, не hero** (подтверждено сборкой сайта: min_font 13.026, aspect 2.2382 →
   slot 1252.4 → 18.12 < 20); hero ровно один — `b14-plot` (слайд 18; 1392.9 → 20.16 ≥ 20, запас 0.16 px).
3. **Мастер `_vis26_problems` не ловит удаление только hero-слайда 18** (блоки оглавления при этом остаются
   покрытыми): в `test_VIS26_05.py` пропажа слайда 5 и 24 проверяется мастером и пакетной проверкой, слайда 18 —
   пакетной (состав §3/титулы/26 слайдов). Инвариант не ослаблен: все три удаления красные.
4. **Белый список ENV-01**: `tests/test_V15.py` (законная правка §7.24, resolve 8→10) не покрывался
   `tests/test_ENV01.py::ALLOWED_RX`/`tests/allowlist_registry.py` → `test_VIS18::test_vis158_env01e_and_build_green`
   падал. По решению формана (`8d42770`) regex блока VIS-26 в ENV01 и реестре расширен до
   `^tests/(test_VIS26.*|test_V15)\.py$` (478 строк, 4 строки блока сохранены); в allowlist-ы `test_VIS26.py`,
   `test_VIS26_05.py`, `test_VIS26_16/03/04.py` эти два пути (`allowlist_registry.py`, `test_ENV01.py`) добавлены
   узко с комментарием «правка белого списка форманом 8d42770». После этого: `test_VIS18.py` — 24 passed,
   `test_ENV01.py -k "vis155 or vis158 or ENV01E"` — 2 passed.
5. **Среда Windows**: `.venv-tests` Python не имеет доступа к docker-пайпу (`permission denied`), поэтому
   Docker-verify узел `test_VIS08a::test_inv_vis95_build_verify` прогнан системным Python 3.13 +
   `PYTHONPATH=.venv-tests/Lib/site-packages` (`1 passed`). AI-core env-тесты требуют короткий `TEMP` (`C:\v26t`, иначе
   `shutil.Error` WinError 3); 2 падения — офлайн kagglehub (как в пакете 4), не связаны с пакетом 5.
   Временные каталоги — `site_out/v26t` (ignored), pytest tmp не оставлен в корне.
6. **Форма файлов**: ноутбук 05 сохранён в исходной сериализации и CRLF (diff 420+/19− — только метки и новые
   ячейки); новый `tests/test_VIS26_05.py` — LF; изменённые тесты/ADR/README сохранили исходные окончания строк
   (CRLF у большинства, LF у `test_VIS26.py`, `test_VIS26_01/03/16.py`, `test_VIS27.py`, `test_VIS28.py`,
   `test_V15.py`).
7. **`test_B05.py`** в batch F (не обязателен по §10.6) дал падения/ошибки по исполнению/среде (`test_inv_1_markdown_numbers…`
   и 4 error фикстуры исполнения); `test_Q02.py` в этом же прогоне прошёл. Тяжёлые исполнения ноутбуков в лёгком
   контуре не перепроверялись; новые md-ячейки — только markdown без кода (подтверждено тестами).
8. **Порт 8010** не был занят на момент прогонов (проверки `Get-CimInstance Win32_Process` по http.server —
   чужие 8765 не трогались; свои временные серверы — только контекстные `test_ENV26._static_server`, закрыты).
