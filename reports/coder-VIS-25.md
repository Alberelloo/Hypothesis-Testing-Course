# Coder · VIS-25 — колода 02 по плану заказчика (28 слайдов, 16 тезисов, 6 схем)

Ветка `autonomous-merged`, база `65f83cd` (спека + белый список VIS-25 уже применены форманом).
Коммиты темы `VIS-25:` (без пуша). Спека — `specs/VIS-25.md`; инварианты VIS-187…VIS-192.

## 1. Что сделано

### Т.1–Т.2. Ноутбук 02: 28 слайдов, 24 переписанных и 22 новых ячейки
- Реализовано JSON-моделью: 24 существующие markdown-ячейки переписаны дословно по §3.2 (включая пустую первую
  строку у `uXne4pn7mQgA-2`, `uXne4pn7mQgA-3`, `c110`), вставлены 16 новых markdown-ячеек `vis25-02-*` по якорям §3.2
  и 6 новых code-ячеек-схем (`vis25-02-fig-ab`, `fig-universes`, `fig-pyramid`, `fig-randomization`, `fig-why-random`,
  `fig-criterion`). Метки: 15 сняты, 6/7 slide→fragment, 24/99 slide, 100/101 fragment, новые — по §3.2/§3.3.
- Итог: **149 ячеек** (127+22), **64 помеченных** (53−15+4+22), `metadata.id` существующих не менялись.
- Сборка (`python site/build_site.py`): `env: lessons 24, slides 512`, rc 0. **02 — 28 слайдов**:
  layouts 02 `{title 1, columns 0, text 19, hero 8}`, секции 6 H2 (S1–S6) + H1 титула, ячеек 149, deck 508 (02=28),
  чтение 512 (02=30).
- `text_chars` (замер сборки): с.0 **287**; герои **240/265/272/270/205/262/181/233** (с.1,2,3,4,8,9,14,24). Прочие:
  с.5 472, с.6 791, с.7 733, с.10 764, с.11 **825**, с.12 **1021**, с.13 328, с.15 787, с.16 583, с.17 354,
  с.18 431, с.19 432, с.20 491, с.21 604, с.22 517, с.23 **893**, с.25 716, с.26 1030, с.27 744.
  **Расхождение прогноза §3.2:** для text-слайдов 11/12/23 прогноз (791/986/859) дан без длины ATX-заголовка;
  замер с заголовком — 825/1021/893 (= прогноз + 34/35/34). Факт записан в тесты/отчёт, тексты не менялись.

### Т.3. Шесть новых схем (matplotlib, `figsize=(15,5)`, полнополотный `ax=fig.add_axes([0,0,1,1])`, `axis('off')`)
Цвета — только `cv.color('h0'|'h1'|'target'|'neutral')` + `'black'` (restyle в тёмную тему), русские подписи,
без осей/тиков/легенд/чисел; рисование внутри локальных функций `_vis25_*()`, без `savefig`/`setup('dark')`.
Замер по SVG (light=dark геометрия, файлы `figures/l02/<id>-{light,dark}.svg`):

| id | viewBox | aspect | min_font | light sha256 (первые 16) | dark sha256 (первые 16) |
|---|---|---:|---:|---|---|
| `vis25-02-fig-ab` | 1094,4×374,4 | 2,9231 | 15,0 | `1f6b41c8e494c621` | `82fe7ea9a033444a` |
| `vis25-02-fig-universes` | 1094,4×374,4 | 2,9231 | 15,0 | `4207de023557de19` | `2d0228271691d391` |
| `vis25-02-fig-pyramid` | 1094,4×374,4 | 2,9231 | 15,0 | `4bfa43feb2ef9d3a` | `8657d3c08af87375` |
| `vis25-02-fig-randomization` | 1094,4×374,4 | 2,9231 | 15,0 | `df3126155df63c61` | `c975dde2a544c95e` |
| `vis25-02-fig-why-random` | 1094,4×374,4 | 2,9231 | 15,84 | `8a3991c31cf3aa3c` | `186f2cf18ff976c5` |
| `vis25-02-fig-criterion` | 1094,4×374,4 | 2,9231 | 15,2 | `bfade6c0d775323f` | `bbc82f92d2d486f2` |

Все 6 ∈ D3 (3,0 ± 0,1), min_font ≥ 13,0; dark содержит `#e8eaed`, без белых заливок/контуров; легенд/осей/тиков
нет; после каждой фигуры — абзац ≥ 40 знаков (`missing_paragraph` 0). `figures/runner.py`/`course_viz` не менялись.

### Т.4–Т.5. Перевыгонка l02 (Docker `course-tests:latest`, только l02)
- `tool_sha256 = 732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458` (прежний),
  `requirements_sha256 = cc94c7c2…c008`, `docker_image_id sha256:b42878a2…e905`.
- `figures/l02/manifest.json`: **24 figures** (18 старых + 6 новых), 2 interact; `notebook_sha256 =
  6a819fe0e86ea10e3d32661f325a898a406c7fed63a293ab9186000ee254a307`, `cache_key = 10b6cf355f1a…`;
  `_verify_lesson('l02') == []`; старые 18 SVG байт-равны прежним (не менялись).
- outputs 6 новых code-ячеек перенесены из `figures/l02/run-outputs.json`; `execution_count` новых — 19…24
  (runner счётчик в run-outputs не пишет; назначены целыми по порядку после max существующих 18).
- `figures/viz/preview.html` пересобран: **74 пары / 71 SVG** (было 68/65), `== render()`.
- `reports/viz-figures.json` пересобран (`pytest tests/test_VIZ_figures.py -m slow -q -k report_rebuild`):
  **fingerprint 3690626f8e7c1b0fd262c8a3f0ced976578a257700819db638b9251f0115dca3**;
  totals **209/203/6/35/400/25/1256/23**; violations: `aspect_non_d3` static **141** / interact 375,
  `foreign_color` 40/42, `duplicate_static_interact` 9, `kegel` 0/0, `missing_paragraph` 0; l02 foreign_color 0.
- `tests/fixtures/viz-figures-baseline.json`: `after = "VIS-25"`, violations = факту.

### Т.6. Слой ядра `tests/test_AI_core_untouched.py`
- `VIS25_TASK='VIS-25'`, `VIS25_KEYS=['02']`, `PINNED_EDITS_VIS25 = {cells: 24, marks: 21 (2 slide, 4 fragment, 15
  снятых), new: 22 (16 md + 6 code)}`; `INSERTED_CELL_IDS` +22; слой имеет приоритет над
  VIS09C/VIS09F/VIS08A/VIS20/VIS22/ENV-43; счётчики старших слоёв не менялись (VIS07 8, VIS09C 39, VIS09F 19+2,
  VIS08A 46+4+18, VIS20 14+9, VIS22 12, VIS17 1). Добавлены `_pinned_vis25_cell_rec`, `_vis25_state_errors`,
  `_pinned_vis25_new_cell_errors`, `_pinned_vis25_layer_errors`, `test_vis25_pinned_layer_guards` + детекторы.
- Критерий 1 по 02 и слои VIS09C/VIS09F/VIS08A/VIS20/VIS22/VIS17/ENV-43 — зелёные.

### Т.7. Новый `tests/test_VIS25.py` (VIS-187…VIS-192, детекторы к каждому)
- VIS-187 состав колоды 28 (заголовки/layout/ячейки/секции/герои/text_chars/пересчёт), layouts 194/38/266/10,
  героев 10; VIS-188 формулировки/числа/эталонные sha/пустая первая строка; VIS-189 149/64/карта меток/слой/
  INSERTED/ENV-16/ENV-58; VIS-190 6 схем (manifest/sha/aspect/min_font/темы/без легенд)/отчёт/превью/тоталы;
  VIS-191 свежесть/tool_sha/прочие манифесты byte-equal 65f83cd/Chrome 02/скриншоты; VIS-192 реестр 466/ADR 16-10/1/
  границы §4. Без литерала «slides N».

### Т.8. ADR и документация
- ADR 0047 — **ревизия 16**: D8-аддендум VIS-25 (28 слайдов, 6 секций, 149 ячеек, 64 метки, layouts
  194/38/266/10, героев 10 списком, deck 508/02=28, чтение 512, 6 концептуальных схем — aspect 2,9231, min_font
  ≥ 13,0, легенд нет, статистику не считают), строка 16 истории, VIS-22-строка на ревизии 16, инвариант
  «VIS-25: ADR — принято (ревизия 16), D1–D8».
- ADR 0034 — **ревизия 10**: D3.1 — текущие факты VIS-25 (28/16, 508/512, 30/18, 149/85, 64/36,
  layouts 194/38/266/10, hero в корпусе 10 список, 6 новых имён секций, `text_chars` 02-0=287, слой VIS-25);
  прежние факты VIS-22 — исторические; пункт 13 истории.
- ADR 0048 — дополнение «### VIS-25 (2026-12-22)»: таблица 28 слайдов, 6 схем + правила геометрии/тем, таблица
  правило → механизм → инвариант → тест (VIS-187…VIS-192); исторические факты VIS-19/20/22 сохранены.
- `tests/README.md` — блок VIS-25 (test_VIS25, лёгкий контур, ре-бейзлайн, счётчики).

## 2. Замеры Chrome (1280×900, 02, 28 слайдов; `site_out/vis25/browser.json`)

- слайдов 28; layouts `{title 1, hero 8, columns 0, text 19}`; `k = 0.666667`; `body.clientWidth = 1824`;
  `minNonScript = 20`; точек **28**, номера `1 / 28 … 28 / 28`; block-label = section (H1 + S1–S6);
  `bodyVar` ∈ {28px, 32px}, `titleVar` ∈ {44px, 48px}.
- **`fill` min = 0,447 (слайд 10)**; список < 0,5: **[10]** → `FILL_BASELINE = {'l02': {10}, 'l16': set()}`
  (факт; порог 0,5 не понижен). Следующие: 27 — 0,526, 25 — 0,607, 11/26 — 0,738, 18 — 0,749.
  **Расхождение прогноза §3.6** (ожидалось ∅): слайд 10 «Fixed Horizon…» — текстовый, 764 видимых знака,
  заполнение 0,447; зафиксировано в реестре/тестах/ADR-отчёте.
- **`SHRUNK_OK = {'l02': {16}, 'l16': set()}`**: слайд 16 (выбор критерия) сжат autoShrink до body 28px
  (факт; ранее ожидалось ∅). `over = ∅` на всех 28; **`FIGURE_TEXT_DEBT = {'l02': {18, 20, 21}}`**:
  2-фигурные сетки (t-тест, MW, бутстреп) — текст выше блока фигуры (факт; ожидалось ∅).
- Скриншоты `site_out/vis25-shots/`: `l02-00-light.png`; light+dark для слайдов 1, 2, 3, 4, 5, 8, 9, 14, 16, 24
  (21 PNG).

## 3. Ре-бейзлайны каскада (§3.9; только фактические числа/слои/маркеры, проверки и детекторы сохранены)

- `tests/test_VIS19.py`: HEROES (10), GRID {18,20,21}, FILL_BASELINE {10}, SHRUNK_OK {16}, FIGURE_TEXT_DEBT
  {18,20,21}, want02 7 групп, layouts 194/38/266/10, 508, l02 28, детекторы 28, ADR-пины, `_cascade_problems`.
- `tests/test_VIS20.py`: PILOT_DECK 28, DECK_TOTAL 508, CELLS 149, MARKED 64, LAYOUTS_TOTAL/PILOT, HEROES 10,
  GRID, `_vis168_data_problems` (28 слайдов: заголовки/ layouts/секции/ячейки/герои), `CHANGED_02` = 24,
  `NEW_02` = 22 (+ `NEW_02_ALL` = 31 для `_summary_problems`), LATIN_EXTRA {fixed, horizon, always-valid},
  checks новых чисел, skip code-ячеек в числовой сверке, `_vis17_figures_changed_problems` (6 новых записей l02),
  `_adr_problems`, VIS25-слой проверки, `want_sec` 7 (H1 + S1–S6 — факт).
- `tests/test_VIS22.py`: LAYOUTS_TOTAL, HEROES 10, facts22 44, PLAN_02 §3.2 / 287, 28, l02 24 figures, ADR
  16/10/1, `_adr_problems`, блок диффа ноутбука 02 относительно 65f83cd (24 source + 21 метка + 22 новых).
- `tests/test_VIS16.py`: 512/508/28·16, layouts 194/38/266/10, heroes 10, 209/203/1256, pairs 74/71, 406 SVG,
  VIS-147/149 (VIS-25 +6 схем l02), GUARD_ALLOWED/whitelist VIS-25, `detector text→hero` на l02[8].
- `tests/test_VIS17.py`: layouts/heroes, totals 209/203/1256, baseline `after=VIS-25`, pairs 74/71, ревизии
  16/10, allowlist VIS-25, 02 вне VIS-17-диффа (состояние — VIS22/VIS25-слои), ADR-файлы не в FORBIDDEN.
- `tests/test_VIS11.py`: `vis84_problems` (508/512, 28/16, 64/36, 194/38/266/10, hero 10, l02[24], section),
  `vis85_problems` (VIS-25, 2,9231, 13,0, «легенд нет», строка 16, инвариант VIS-25), мутанты-литералы.
- `tests/test_VIS09c.py`: 64, l02 static_figures 24, HEROES 10, детекторы под VIS-25 (pCN3/docstring/hero 2×);
  `tests/test_VIS09d.py`: SHRUNK_OK {16}, EXPECTED_TITLES (2/3/27).
- `tests/test_VIS09e.py`: EXPECTED_TITLES/PRESERVED_LEADS/EXPECTED_WITH_TEXT/EXPECTED_GRID, text_chars 744 и
  240/265/272, heroes 10, SHRUNK_OK {16}, `_VIS09C_ALLOWED_FNS` + `test_inv_80_detector_…`, VIS-126 детектор
  (ссылка — в чтении: в колоде ссылок больше нет).
- `tests/test_VIS09f.py`: VIS09F_NB_SHA['02'] = 6a819fe0…, 149/28, `_vis130_data_problems` (stream 185,
  02-набор [14,17,18,19,20,21,22,24], only-tp (`l02`,14,57)), browser 130 (слайд 14 / `#cell-57`), heroes 10,
  `_vis128_problems`/`_vis131_problems`/`_vis144_problems`/`_vis20_subset_problems`/`_fig_tree_problems`
  (VIS-25 12 SVG) / totals 209/203/1256 / l02 24, `VIS09C_ALLOWED_FNS`/tokens 64, `test_ENV06.py` вне f2-заморозки.
- `tests/test_VIS13.py`: «== 64»; `tests/test_VIS15.py` + `tests/test_ENV06.py`: **ENV-16 56/124**, группы 02 =
  `[[11, 12], [114, 115, 116]]` (факт: две соседние code-схемы `fig-pyramid`/`fig-randomization` образуют группу;
  спека ожидала 55/122 — расхождение зафиксировано, проверки не сняты).
- `tests/test_VIS08a.py`: 64, `_vis99_slideshow_problems` (VIS-25 marks/new), VIS-97 skip VIS-25, детектор
  uXne-2 → slide; `tests/test_VIS06.py`: 74/71; `tests/test_VIS09b.py`: heroes 10; `tests/test_VIS18.py`
  (24, 508, 28/16, ревизии 16/10, строка 16).

## 4. Расхождения с прогнозом спеки (факты, не подгонялись)

1. `text_chars` text-слайдов 11/12/23: 825/1021/893 (прогноз 791/986/859 — без длины ATX-заголовка; с заголовком
   совпадает: +34/35/34). Тексты §3.2 дословно, ничего не менялось.
2. **FILL_BASELINE = {'l02': {10}}**: Chrome — fill 0,447 на слайде 10 (< 0,5); порог 0,5 не понижен.
3. **SHRUNK_OK = {'l02': {16}}**: body 28px на слайде 16 (autoShrink); остальные — 32px.
4. **FIGURE_TEXT_DEBT = {'l02': {18, 20, 21}}**: на 2-фигурных сетках текст выше блока фигуры (факт
   `_figure_page_problems`); реестр расширен по замеру, инвариант не снят.
5. **ENV-16: 56 групп / 124 ячейки** (не 55/122): в l02 две соседние code-схемы образуют группу [11, 12]
   (порядок §3.1 обязателен: `fig-pyramid` fragment слайда 3 → `fig-randomization` slide слайда 4).
   Обновлены `test_ENV06.py`, `test_VIS15.py`; логика ENV-06 не менялась.
6. **section-блоков у 02 — 7** (H1 титула + 6 H2 S1–S6), а не 6: `_deck_section` для слайда 0 даёт H1; в
   `_summary_problems` теста VIS-20 `want_sec` = 7 для l02. В ADR/отчёте зафиксировано «6 H2-секций (S1–S6)
   + H1 титула».
7. `execution_count` новых 6 code-ячеек: runner не возвращает счётчик в run-outputs.json — назначены целыми
   19…24 по порядку (после max существующих 18).

## 5. Проверки (последние строки логов)

- Коммиты темы: `c111ebc` (ноутбук 02 + figures/l02 + preview/report/baseline) → `9ca13cd` (слой ядра, тесты
  VIS-25 и каскад, ADR, README, отчёт) → `e524597` (доводка каскада: allowlist-маркеры, VIS-25-приоритет в
  истории, FILL/SHRUNK/долг сеток). Между `9ca13cd` и `e524597` в ветку лёг коммит формана `2a8a8ae`
  (VIS-26/27/28 в бэклоге/PROGRESS, к VIS-25 отношения не имеет). Итог дерева — `e524597`, `git status` чист.
- Перевыгонка l02 (Docker runner): `figures: 24 light + 24 dark -> /work/figures/l02`;
  `interact: ok 2 (40 кадров), static 0 -> /work/figures/l02/interact`; `rc=0`.
- `figures_finalize`: `l02 manifest_ok True verify_problems 0 []`; figures 24 interact 2;
  `nb_sha 6a819fe0…54a307`, `tool_sha 732dc7b66bb1…1458`, `key 10b6cf355f1a`.
- `python site/build_site.py`: `lessons: 24`, `playbook pages: 5`, `bank pages: 9`,
  `env: lessons 24, slides 512`; rc 0.
- `python -m pytest tests/test_VIZ_figures.py -m slow -q -k report_rebuild`: `1 passed, 44 deselected in 1.56s`.
- Chrome-замер (`site_out/vis25/tmp/measure25.py`): `l02 shrunk [16] over [] fill_min 0.447 bad_fill [10]`;
  `minNonScript 20 bodyClientW [1824]`; `dots [28] nums ['1 / 28', '2 / 28', '28 / 28']`.
- `tests/test_VIS25.py` (включая Chrome 28 слайдов и скриншоты): **6 passed in 31.30s**.
- Нативный прогон целевого контура на `9ca13cd` (22 файла, `-m "not slow and not aggregator"`,
  `site_out/vis25/tmp/pytest-native-all.log`): **398 passed, 28 failed in 880.23s**; из 28 падений 15 —
  `test_AI_core_untouched.py`, из них 13 окруженческие Windows-артефакты (shutil.Error копирования каталогов
  занятий в TEMP, `dateutil`/pandas в изолированном `-I` подпроцессе, cp1251 stderr, kagglehub-сеть) и 2
  реальных (`test_env58a_pinned_layer_guards` — `ids.index(new_id)` по HEAD-ноутбуку вместо `e_ids`, и
  `test_neg_env29d_text_detectors` — снимки до VIS-25 не должны требовать VIS-25-метки). Оба исправлены:
  `has_vis25` включает правила VIS-25 только для снимков с новыми ячейками; `pop(e_ids.index(new_id))`.
  Остальные 13 падений — каскадные ожидания старой колоды; после правок перепроверены поштучно и зелёные:
  VIS19 vis162/166/167, VIS20 vis168/173, VIS16 vis148/150, VIS17 vis153, VIS18 vis158, VIS09f vis134,
  VIS135 warm/cold, VIS13 vis106 ×2, VIS22 vis181, VIS09b/c/d/e/f, VIS16/17/19/20/22 — все проходят.
  Ключевой итог нативного прогона после правок: 13 оставшихся падений — только окруженческие Windows-артефакты
  `test_AI_core_untouched.py`; в Docker-блоке они проходят.
- **Docker-блок** (`course-tests:latest`, тот же список 22 файлов, `-m "not slow and not aggregator"`, без
  Chrome → браузерные skip; старт на чистом дереве `e524597`, во время прогона менялся только отчёт — разрешённый
  путь; лог `site_out/vis25/tmp/docker-vis25.log`):
  **rc=0, `380 passed, 46 skipped in 2765.74s (0:46:05)`, 0 failed, 0 errors**; skips — 4 VIS09f, 4 VIS135,
  6 VIS136 (нет headless-браузера) и 1 VIS08a (`build.py --verify` требует docker-образа), остальные —
  slow/aggregator и браузерные модули вне контура. Т.е. все окруженческие Windows-падения AI-core в Linux
  проходят, реальных падений нет.
- Итог нативного контура на финальном дереве: все не-AI-модули целевого списка зелёные (каскад исправлен),
  `tests/test_VIS25.py` — 6 passed (Chrome 28 слайдов, 21 скриншот).

## 6. Визуальная проверка (скриншоты `site_out/vis25-shots/`)

- Сняты light+dark для слайдов 1–5 (новые схемы), 8, 9, 14, 24 (герои) и 16 (критерий); light для 0 (титул).
- `vis25-02-fig-ab`: две карточки-макета A/B (шапки «A · контроль» / «B · изменение», серые строки, «Цена»,
  кнопки «Купить», бейдж «скидка» на B, подписи «как сейчас»/«новое»), стрелка к рамочке «Что измеряем:
  есть ли эффект и как он велик»; подписи внутри, не налезают.
- `fig-universes`: пользователь, два таймлайна «Мир без изменения»/«Мир с изменением», пунктир «изменение»,
  Y(0)/Y(1), скобка «эффект τ = Y(1) − Y(0)»; всё в viewBox.
- `fig-pyramid`: 6 слоёв от «Мнение эксперта» до «Систематические обзоры и мета-анализы РКИ», слой РКИ выделен
  `h1`, выноска «A/B-тест — это РКИ», стрелка «уверенность в причинном выводе» слева (повёрнутая подпись).
- `fig-randomization`: популяция → стрелки «случайное деление» → «Контроль (A)»/«Тест (B)» с одинаковым
  набором кружков → «Исходы Y(0)/Y(1)» → «Сравниваем исходы → эффект».
- `fig-why-random`: 4 карточки с пиктограммами (кубик, весы, сплиттер с перекосом, сеть) и тезисами; текст
  в пределах карточек (проверено bbox-скриптом локальной отрисовки: outside []), light/dark.
- `fig-criterion`: корневой бокс «Что за метрика и данные?» → «Параметрические» (z/t/Уэлч) и
  «Непараметрические» (χ²/Манн–Уитни/бутстреп) → «Проверка на A/A- и A/B-симуляциях».
- На всех 6: обе темы, мин. кегль ≥ 13,0, без осей/тиков/легенд/чисел; `geometry_problems` по SVG — 0 замечаний
  (перекрытий однострочных подписей нет), aspect 2,9231.
