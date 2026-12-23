# Отчёт кодера VIS-26, пакет 7 — лекция 07 «Опасность малой мощности. Ошибки S и M типов»

**Задача:** VIS-26, пакет 7 (`specs/VIS-26-07.md`). **База:** `PKG_BASE = '6464642b'`; ветка `main`.
Реализация — строго §3–§8 спеки. Бэклог/PROGRESS форман не трогал; `research/`, `docs/design/voice-defense*`,
`docs/design/course-presentation.*` не трогались.

**Коммиты:**

- `95718c1a` — VIS-26: пакет 7 — лекция 07: колода marked 21 слайд (slides-only 19 md), слой VIS-26 +07, ре-бейзлайн
  фактов, спека и тест (19 файлов, +2635/−228).
- `525c6c9a` — каскад ре-бейзлайнов VIS-07/09b/c/e/f/11/16/17/18/30 и слой ядра (layers 109/142).
- `875132a2` — каскад VIS-18/19/20/21/22/23/24/25/27/28/08a/11/16/17 и ADR 0048 (ревизии 25/18), факты layouts.
- `1a0e312f` — границы VIS-21/23/24 в whitelist VIS-196.07.
- отчёты ролей — отдельный коммит после этого файла.

Итог диффа `6464642b..HEAD` (до коммита отчётов): 37 файлов, +2937/−392.

## 1. Реализация (что и как)

### 1.1 Ноутбук 07 (ядро ADR_CORE, slides-only)

- 53 → **72 ячейки**; **+19 новых markdown-ячеек** `vis26-07-*` (`metadata = {id, slideshow}`; `slideshow` =
  `{slide_type: slide|fragment, only: true}`), **без top-level `id`**, без ATX-заголовка (титул слайда — bold-лид).
  7 slide (`why-power`, `classic`, `design-analysis`, `paper`, `both-cases`, `shrink`, `cloud`) + 12 fragment
  (`errors`, `type-s`, `type-m`, `why-ab`, `how-calc`, `plausible`, `simulations`, `sim2`, `sim3`, `real-ab`,
  `practice`, `dont`). Тексты — дословно §4.2 спеки (sha256(source) == SPEC_SHA, тест `_spec_md()` парсит §4.2).
- **14 меток** `metadata.slideshow = {slide_type: slide}` на существующих ячейках:
  `a0d1d3cc1a38, ac9645a44c1c, 2a467f8c3b97, 59bf4ae97719, 2000cb67a132, d382fe3ad7eb, e2cc3cb7bad5, 6f53d3b5981a,
  e7b7763f3bc9, 6a5116c2ae00, 1d7b81267fcb, d6b04f58a94e, c8628ac1d141, 57f7a9f9f0ed`. Все прежние поля и метаданные
  существующих ячеек — байт-в-байт (кроме добавленного `slideshow`).
- **Не помечены:** служебные `4ce8efcce99b`, `l07-sources`; все code; VIS-07-ячейки (`l07-s-cloud-intro`,
  `l07-s-cloud`, `l07-s-cloud-result`; их metadata строго `{id}`); тяжёлые `5fcab2a8dfaa`, `da48edfd4f63`, `1378ef49a9ef`,
  `3276a8967741`, `a852beac30b7`, `5933142bb896`.
- **Якоря** (`after`): why-power→5fcab2a8dfaa; classic→da48edfd4f63; errors→ac9645a44c1c; type-s→2a467f8c3b97;
  type-m→59bf4ae97719; why-ab→2000cb67a132; how-calc→d382fe3ad7eb; design-analysis→1378ef49a9ef;
  plausible→e2cc3cb7bad5; simulations→6f53d3b5981a; sim2→e7b7763f3bc9; sim3→6a5116c2ae00; real-ab→1d7b81267fcb;
  paper→3276a8967741; both-cases→a852beac30b7; practice→d6b04f58a94e; shrink→5933142bb896; dont→l07-s-cloud-result;
  cloud→vis26-07-dont.
- **VIS-07-цепочка не разорвана:** `c8628ac1d141 → l07-s-cloud-intro → l07-s-cloud → l07-s-cloud-result`;
  `l07-sources` — по-прежнему последняя и сразу после `57f7a9f9f0ed`.
- **Чтение не изменилось:** 53 видимые строки байт-равны HEAD; digest чтения
  `cca33252aba96d485a6fb890ec731dfb92dffc20815e7144a2df84b6b768bf77`; 22 слайда чтения; TOC 07 — 22 блока
  (20 требуемых + 2 служебных) / 24 пункта (H1 1, H2 11, H3 11, H4 1); ENV-06 g1 07 → `[28, 29]`
  (`aad4cda11bc5`, `588eb637ee34`).
- sha256 ноутбука: `9f57026b77234ad56c7fd4943e4a48deb6221f9e2ebdab1bd922d65a40d4871e` (было
  `17558292f1eab99578100166f2731dd17eb602139eb943f00c0f65e6cbb5bebc`).
- Файл записан LF, JSON `indent=2, ensure_ascii=False` + `\n`.

### 1.2 Колода после

**21 слайд**: layouts **title 2 / text 19 / columns 0 / hero 0**; 6 секций (1–2 H1; 3–9 «2. Ошибки Type S и Type M»;
10–12 «4. Симуляции»; 13–15 «5. Как это использовать в реальном A/B-тесте»; 16–19 «7. Что делать на практике»;
20 «8. Выводы»); 12 фрагментов; 0 фигур/кода в колоде; **33 метки** (21 slide + 12 fragment; 14 существующих + 19
новых), `only` — 19.

Карта слайдов (n: ячейки) и TC (text_chars):

| n | ячейки | TC |
|---|---|---|
| 0 | a0d1d3cc1a38 | 587 |
| 1 | vis26-07-why-power | 654 |
| 2 | vis26-07-classic | 364 |
| 3 | ac9645a44c1c + errors | 358 |
| 4 | 2a467f8c3b97 + type-s | 695 |
| 5 | 59bf4ae97719 + type-m | 999 |
| 6 | 2000cb67a132 + why-ab | 1058 |
| 7 | d382fe3ad7eb + how-calc | 1057 |
| 8 | vis26-07-design-analysis | 548 |
| 9 | e2cc3cb7bad5 + plausible | 1306 |
| 10 | 6f53d3b5981a + simulations | 1145 |
| 11 | e7b7763f3bc9 + sim2 | 788 |
| 12 | 6a5116c2ae00 + sim3 | 1195 |
| 13 | 1d7b81267fcb + real-ab | 905 |
| 14 | vis26-07-paper | 559 |
| 15 | vis26-07-both-cases | 519 |
| 16 | d6b04f58a94e + practice | 1275 |
| 17 | vis26-07-shrink | 675 |
| 18 | c8628ac1d141 + dont | 781 |
| 19 | vis26-07-cloud | 625 |
| 20 | 57f7a9f9f0ed | 1044 |

(Полные массивы TITLES/LAYOUTS/SECTIONS/TC/FRAGMENTS/CARDS/COVER_SLIDES — в `tests/test_VIS26_07.py` и §3 спеки.)

### 1.3 Корпус после

чтение **512**, колода **508**, ячеек **1958**, меток **351**, `only` **187**, layouts **151 title / 308 text / 30 columns /
19 hero**, героев **19** (без изменений), 0 новых фигур.

### 1.4 Манифест l07 (перевыгонка Docker, только sha/cache/тайминги)

`python figures/build.py --lesson 07` (Docker `course-tests`, системный Python 3.13, TEMP `C:\v2607t`), затем `--verify`.
Изменились только: `notebook_sha256` → `9f57026b…871e`; `cache_key` → `466cddc0fa193a2cfbe03c56d7417e380ccdd4952b99547d98eb40dd4716f38c`;
тайминги `interact[*].t_first/t_frames` (3 набора, 120 файлов). `tool_sha256` (`732dc7b6…1458`), `figures` (5), `interact`
(120 файлов), 10 static SVG, `numbers.md`, отчёт, baseline, preview — байт-в-байт. Старые значения: sha `17558292…bebc`,
cache `fc1ced5e…e698`.

### 1.5 Слой `PINNED_EDITS_VIS26` и мастера

- `tests/test_AI_core_untouched.py`: `VIS26_KEYS = ['01','16','03','04','05','06','07']`; `PINNED_EDITS_VIS26['marks']`
  +14 (07, все slide), `['new']` +19 (sha256 по §4, `after` по §4.1, metadata `{id, slideshow}`), `cells {}`; marks
  **109**, new **142**; `INSERTED_CELL_IDS` +19; `ADR_CORE ∩ VIS26_KEYS == {'03','07'}`; для 07 — детекторы
  (подмена sha `vis26-07-dont`, удаление id, сдвиг, лишние метки `l07-sources`/`setup`, лишний md и т.п.).
- `tests/test_VIS30.py`: корпус 512/508/1958/351/187/151-308-30-19/19; `ONLY`/`MARKS` +07 (19/33); DONE 8, DEBT 126/9;
  слой 109/142; `want_lec` +07; ADR 25/18.
- `tests/test_VIS26.py` (мастер): `VIS26_DONE` +07 (8/…), `VIS26_DEBT` −07 (9 лекций / 126 блоков), факты 07, heroes 07 == [],
  ADR 25/18, `VIS26_KEYS` +07, 109/142, `core_files_errors('07')`, `changed_lec` +l07, allowed_tests/Rebase + `test_VIS26_07`.

### 1.6 Спека, ADR, README

- `specs/VIS-26-07.md` (новый, 620 строк).
- `docs/decisions/0047-visual-language.md` — рев. **25** (шапка, D8-абзац пакета 7, строка 25 истории, «принято (ревизия 25)»).
- `docs/decisions/0034-lecture-environment.md` — рев. **18** (шапка, пункт 21, текущий блок фактов пакета 7; блок пакета 6
  стал «Исторический факт — …VIS-26, пакет 6…»).
- `docs/decisions/0048-slide-rules.md` — дополнение «VIS-26, пакет 7 — лекция 07…» (+ ссылка на текущие ревизии 25/18).
- `docs/decisions/0049-slides-only-layer.md` — дополнение с фактами after.
- `tests/README.md` — раздел «VIS-26, пакет 7 (лекция 07 …)».
- `tests/test_VIS26_07.py` — 5 тестов: `test_vis193_07_coverage_and_deck`, `test_194_07_texts_composition_figures`,
  `test_vis194_07_browser_fill_overflow`, `test_vis195_07_production`, `test_vis196_07_boundaries`.

### 1.7 Chrome-замер

Headless Chromium, 1280×900, `_PAGE_JS` test_VIS19, окружение build: `over = []` (`_page_contract_problems == []`),
layouts 2/19, `FILL_DEBT_07 = {2,3,8,14,15,19}`, min fill **0.360** (слайд 2), `SHRUNK_OK_07 = {5:'28px',6:'28px',7:'24px',
9:'28px',10:'24px',16:'24px'}` (titleVar 44/40), minNonScript 20, bodyClientWidth 1824, dots 21, «N / 21»,
`blockText == section` для всех 21. Факты: `site_out/vis26-07-shots/tester-browser-facts.json`.

Скриншоты (Chrome, 1600×900, build2, ignored): `site_out/vis26-07-shots/l07-{02,10,19}-{light,dark}.png` (6 шт.) +
`screenshots.json`; проверен визуально `l07-02-light.png` — титул «1. Классическая постановка A/B-теста», «3 / 21»,
светлая тема, без переполнений.

### 1.8 Сборка

`SITE_BUILD_DIR=site_out/v2607/build2 TMP=site_out/v2607/temp python site/build_site.py` → rc 0; stdout:
`lessons: 24 / playbook pages: 5 / bank pages: 9 / env: lessons 24, slides 512`.

## 2. Каскад ре-бейзлайнов (факты, не ослабления)

Ни один инвариант/детектор не удалён и не ослаблен; менялись только числа-факты, допуски на законные изменения
слоёв VIS-26/VIS-30/VIS-21 и списки разрешённых путей. Перечень по файлам:

- `tests/test_VIS07.py`: `vis19_problems` обобщён на `key in ('06','07')` (метки ±, новые id = NEW_CELLS[key] +
  vis26_new; для 07 metadata `{id}`; VIS26-новые — по слою VIS-26).
- `tests/test_VIS09b.py`: l07 в `pilot_slugs` (marked); `_deck_cell_problems` — `role=='skip'` при `slides_only is True`
  допустим (VIS-30); docstring 16 auto.
- `tests/test_VIS09c.py`: `_core_bytes_problems` — ветка VIS-33 для 07: «базовая часть» = состояние до VIS-26
  (`VIS26_07_BASE='6464642b'`, 53 ячейки, т.к. база AI-04 d74dd70 — 49); `_vis77_problems` +l07; детектор `bad['l08']`
  вместо `bad['l07']` (07 стал marked); `test_inv_vis80_ai_core_layer`: VIS26_KEYS +07, marks/new 109/142, 07 — 14/19.
- `tests/test_VIS09e.py`: `_VIS09B_ALLOWED_FNS` + `_deck_cell_problems`; `_VIS09C_ALLOWED_FNS` + VIS-30-узлы
  (`_strip_slideshow`, `_vis32_reading_problems`, `_vis83_reading_problems`, детекторы чтения) и `var:VIS26_07_BASE`;
  `test_inv_123_titles_and_sources_unchanged` — 02 c110 снова «### Итоги» (VIS-30 вернул текст чтения); детектор
  `mut_c` перенацелен на защищённую `_vis31_problems` (VIS-83-функция законно в allowlist после VIS-30).
- `tests/test_VIS09f.py`: VIS-130 факты — stream-слайдов **125** (134−9 от l07: в колоде 07 нет code), execute_result
  text/plain 67, only-text/plain 2, HTML 101/65 — без изм.; `stream_l07 == []` добавлено; layouts 151/308/30/19;
  `vis26_pilots` +'07'; `vis26_rx` + `figures/l07/manifest.json`; цикл ноутбуков +'07'.
- `tests/test_VIS11.py`: `vis84_problems` — текущие факты D3.1 = пакет 7 (07 marked 21 слайд 2/19/0/0, 72 ячейки,
  33 метки, 19 новых md, 151/308/30/19, 508, 6 секций, 109 меток, 142 новых, ядро ADR_CORE); старые числа пакета 6 —
  «устаревшие как текущие»; детекторы-мутанты переведены на новые токены (508/509/151/308…).
- `tests/test_VIS16.py`: манифест l07 исключён из «sha прежние»; layouts/deck 151/308/30/19, 508; l07[21] слайд;
  `VIS16_ALLOWED_RX` +07 (ноутбук, манифест, VIS-26-07, отчёты/циклы); `GUARD_ALLOWED`: 09b +`_deck_cell_problems`,
  09c +`var:VIS26_07_BASE`; `_vis17_notebooks`/`vis148` skip 07; детектор «байт-равный BASE ноутбук» — теперь 12 (07 изменён).
- `tests/test_VIS17.py`: layouts/deck; манифест l07 — ветка «только cache_key/notebook_sha256/тайминги interact»
  (к `6464642b`); `_vis17_notebooks_problems` skip 07; rev47/rev34 25/18; `ALLOWED_RX` +07/`l0[134567]`.
- `tests/test_VIS18.py`: rev47 25, rev34 18; `deck_slides_total` 508; история ревизий ADR 0047: 25=VIS-26(7), 24=VIS-21,
  23=VIS-30, 22…17=VIS-26(6…1), 16=VIS-25, 15=VIS-22, 14=VIS-17.
- `tests/test_VIS19.py`: layouts/deck 151/308/30/19, 508; `_adr47_problems`/`_adr34_problems` — новые токены пакета 7,
  «старые как текущие» (508 у VIS-25 снят из «старых», 509/161/297/32/19 — старые теперь); маркеры `'text': 308, 'hero': 19`;
  детекторы-мутанты на 508/151/308.
- `tests/test_VIS20.py`: `DECK_TOTAL` 508, `LAYOUTS_TOTAL` 151/308/30/19; допуски: `site/build_site.py` == снимок
  `cb3676e` (README-PR, принятый слой), фигуры VIS-21 (l01 heavy PNG, l08/l15/p3), манифесты l07 + l08/l15/p3, skip
  ноутбуков 07/08/15/П3. (Ранее не отражённые VIS-21/README-PR допуски — факт, не ослабление.)
- `tests/test_VIS21.py`: layouts/deck; skip манифестов l03–l07; `changed_nbs` для VIS-21-ключей (07 и др. — состояние
  держат их тесты); core: 07 skip (ядро изменено слоем VIS-26), 15 по-прежнему только gen027; rev 25; `ALLOWED_RX` +пакет 7.
- `tests/test_VIS22.py`: `LAYOUTS_TOTAL`; `_adr_problems` rev 25/18, шапки/инварианты; токены пакета 7.
- `tests/test_VIS23.py`: layouts/deck; манифесты l03–l07 skip; skip 07 в цикле ядра; `ALLOWED_RX` +пакет 7/ADR 0049 и
  каскадные тесты; rev 25.
- `tests/test_VIS24.py`: `EXPECTED_LAYOUTS`/508; skip манифестов l03–l07; skip 07 в ядре; rev 25; `ALLOWED_RX` +пакет 7.
- `tests/test_VIS25.py`: `_vis187_problems` layouts/deck; манифест l07 — ветка «sha/cache/тайминги» + nb-мапа; `_D30` +'07'
  (22 чтения / 21 колода), only 07 → 19; ячеек 1958, only 187, колода 508; layouts 07 слотов; rev 25/18; changed_lec +07.
- `tests/test_VIS27.py`: `total_cells` 1958; deck 508; skip 07 в «ноутбуках вне VIS-27», core set {l12,p1,p2};
  `figures/l07/manifest.json` в expected changed; VIS-130 факты 125; `stream_l07 == []`; токен `!= 125`.
- `tests/test_VIS28.py`: `deck_slides` 508.
- `tests/test_VIS08a.py`: `_vis99_slideshow_problems` — 07 в ветке VIS-26 (метки слоя + новые md); проверки 07: 33 метки,
  21 slide, 12 fragment, 19 only, `vis26-07-classic` есть.
- `tests/test_VIS26_01/03/04/05/06/16`, `test_VIS30`, `test_VIS26` — общие факты: keys +07, 109/142, marks_by/new_by/types 139,
  DEBT 126, DONE 8, ADR 25/18, layouts/deck/cells/only, changed_lec +l07, frozen-списки + `figures/l07/manifest.json`,
  REBASE_NODES + `test_VIS26_07`/`test_VIS30`.

## 3. Что НЕ делалось

- Ядро 07: существующие 53 ячейки (source/outputs/execution_count) — байт-в-байт; чтение не изменилось.
- PROGRESS/бэклог не правились (учёт формана).
- Долг после пакета: `VIS26_DONE` = 8 лекций (02, 01, 16, 03, 04, 05, 06, 07); `VIS26_DEBT` = 9 лекций / 126 блоков
  (08, 09, 10, 11, 12, 13, 14, 15, 17).
- Известные пре-существующие красные (не наши, не чинились): `test_VIS09f::test_inv_vis134_boundary_task_diff_and_frozen_corpus`
  (только `site/build_site.py` — README-PR), docker-тесты `test_VIS07`/`test_VIS06`/`test_VIS08a::vis95` (permission denied
  docker из .venv-tests), `test_VIS22::test_vis181_browser_figures_and_screenshots` (нет ignored `site_out/vis22-shots`),
  `test_VIS25::test_vis191_freshness_and_browser` (нет ignored `site_out/vis25-shots`),
  `test_VIS28::test_vis199_l02_cell36_dom`/`test_vis199_detector_red_on_old_render` (следствие VIS-30: боксы 02 переехали
  в клоны, чтение 02 восстановлено к базе; к 07 отношения не имеют), `test_VIS09f` `test_inv_vis134_guards…` — закрыт правкой
  allowlist-эталонов в 525c6c9a.

## 4. Логи ключевых прогонов (хвосты)

```
$ .venv-tests\Scripts\python.exe -m pytest tests\test_VIS26_07.py tests\test_VIS26.py tests\test_VIS30.py tests\test_VIS18.py -q
........................................                                 [100%]
40 passed in 100.88s (0:01:40)

$ ... tests\test_AI_core_untouched.py -k "vis26 or vis30 or vis25 or vis07"   (TEMP=C:\v2607t)
.....                                                                    [100%]
5 passed, 82 deselected in 42.00s

$ ... tests\test_VIS26_07.py -q
.....                                                                    [100%]
5 passed in 54.08s
```

Полные таблицы прогонов каскада — в `reports/tester-VIS-26-07.md`.
