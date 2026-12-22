# VIS-26 · пакет 3 (лекция 03 «Метрики и доверие к тесту», ЯДРО) — отчёт кодера

**Задача:** `specs/VIS-26-03.md` (ревизия 1, коммит `da80e9c`; база реализации — `8d5517d`).
**Ветка:** `autonomous-merged`. **Пуши нет.**
**Коммиты:** `56ed1b0` (реализация, тесты, ADR), `a392939` (ре-бейзлайн узлов по факту: ENV-67, VIS-99/03, VIS-130, ADR 19/13,
детекторы AI-core), `+` коммит отчёта (см. `git log`).
**Контур:** лёгкий. Docker — только штатная перевыгонка l03 (`figures/build.py --lesson 03` + `--verify`); Docker-тесты
(pytest в контейнере) не гонялись. Сборка — только в `site_out/vis26-03-build`; `site_build/` не пересобирался, порт 8765
не трогался.

---

## 1. Что сделано

1. **Ноутбук 03** (`1. Дизайн и анализ экспериментов/03. Метрики и доверие к тесту/lecture.ipynb`):
   +**25 markdown-ячеек** `vis26-03-*` (дословно §4 спеки; `metadata = {id, slideshow: {slide_type: slide}}`, без top-level
   `id`, без outputs/execution_count, первая строка — bold-лид, ATX нет, 2–5 пунктов; `source` — список строк без хвостового
   `\n`); sha256(source) всех 25 совпали с таблицей §4. Якоря — по §4 (вставка **до** code-групп; `takeaways` — **после
   `gen067`**, не после `gen066`); цепочка только `vis26-03-segments-post` после `vis26-03-segments-multiplicity`.
   +**21 метка** существующих: `slide` — `gen000, gen003, gen005, gen010, gen015, gen022, gen027, gen031, gen034, gen037,
   gen044, gen048, gen057, gen061, gen066`; `fragment` — `gen004, gen012, gen029, gen039, gen054, gen059`.
   **Существующие 71 ячейка не изменены** (cell_type/source/outputs/execution_count/id — байт-в-байт HEAD `8d5517d`;
   `metadata` — байт-в-байт, кроме `slideshow` у 21; прочих меток нет). Итог: **96 ячеек**, 96 уникальных id, **46 меток**
   (40 slide + 6 fragment), чтение 25, TOC 24. `gen065` и 4 «легендные» фигуры (`gen007/019/024/046`) — без меток.
2. **Манифест l03** — штатная перевыгонка в Docker `course-tests` (системный Python 3.13, TEMP `site_out/v26t`):
   `python figures/build.py --lesson 03` (rc 0) и `--verify` → OK. Изменены **только**:
   - `notebook_sha256`: `7d681b1688…0017` → **`749f1fe2e82b3033b5c4c9faa3007c2e0d8a5a3fcda4e37535d31a5fb32cab5e`**
   - `cache_key`: `017c2d7f86…0250` → **`fc506f39c32df45f9fc36e6521e74a0e5b0c41a4b2367fd827f154d8b81c6597`**
   `figures` (10 записей) / `interact` (0) / `tool_sha256` (`732dc7b6…1458`) / `requirements_sha256` / `docker_image_id` — без
   изм.; 20 SVG l03, `reports/viz-figures.json`, `tests/fixtures/viz-figures-baseline.json`, `figures/viz/preview.html` —
   байт-в-байт `8d5517d` (проверено sha256 по каждому файлу). `figures/l03/run-outputs.json` изменён прогоном и не пинится
   (ignored).
3. **Ноутбук → факт сборки** (`site_out/vis26-03-build`, `env: lessons 24, slides 512`): колода 03 — **40 слайдов**
   (title 15, text 20, columns 0, hero 5), секций 15, `marked`, `draft=false`; корпус — колода 521, layouts
   185/36/282/18, героев 18; чтение 512; всего ячеек 1848. Все 40 слайдов совпали с таблицей §3 (title/layout/tc/
   frag/cells/figs/section); герои — `(7, gen012)`, `(16, gen029)`, `(23, gen039)`, `(29, gen054)`, `(33, gen059)`.
4. **Тест `tests/test_VIS26_03.py`** (новый, 1045 строк) — VIS-193.03…VIS-196.03:
   - VIS-193.03 — TOC 03 = 24 блока (15 треб. + 9 служ.), покрытие 15/15 (`Чек-лист доверия к тесту` — по `title` слайда 37,
     `section` наследует «Закон Твайман»), колода 40, 15 секций, `gen065` и 4 «легендные» фигуры не в колоде;
     детекторы (пропажа слайда 37 → `_vis26_problems`; пропажа 29, переименование bold-лида чек-листа, ATX → TOC 25,
     метка `gen065` → 41 слайд, метка `gen007` → пакетная проверка колоды);
   - VIS-194.03 — 96 ячеек/96 id/46 меток, 40 слайдов §3, герои, 25 md == §4 (sha/tc/bold-лид/без ATX/2–5 пунктов/якорь
     `after`), `NUM_SOURCES` 108 токенов (нормализация §4.1) подтверждены, лишних нет; новых фигур нет (манифест l03:
     10 figures / 0 interact, записи и 20 SVG == `PKG_BASE`); детекторы (число, удаление пункта, 6 пунктов, ATX,
     лишняя/снятая метка, сдвиг якоря, подмена id);
   - VIS-194.03 (Chrome 1280×900, `test_vis194_03_browser_fill_overflow`) — 40 слайдов, over = ∅, `SHRUNK_OK_03 =
     {1:'28px', 6:'28px'}` (title 44px; у остальных body 32px/title 48px), `FILL_DEBT_03` = 18 не-title слайдов
     `{4,5,8,10,11,13,14,17,19,21,24,26,27,30,31,34,36,39}`, минимум 0.195 (слайды 4/10/13/19/26/34), hero fill 0.800–0.859,
     title fill 1.000, `minNonScript = 20`, `bodyClientWidth = 1824`, dots 40, «N / 40», block-label == section;
     пилотные реестры 02/16 не расширены; детекторы (рост fill-долга, новое сжатие, переполнение, сдвиг hero);
   - VIS-195.03 — 96 ячеек, 96 id, 46 меток (21 существующая — 15 slide + 6 fragment), слой VIS-26: `VIS26_KEYS ==
     ['01','16','03']`, cells {}, marks 45 (24 у 01 + 21 у 03), new 55 (28+2+25), `_pinned_vis26_layer_errors == []`,
     `core_files_errors(03) == []`, строгость ADR_CORE; счётчики старших слоёв прежние; манифест l03: 10/0, `_verify_lesson
     == []`, `notebook_sha256`/`cache_key`/`tool_sha256`, diff манифеста ровно `['cache_key','notebook_sha256']`;
     20 SVG + отчёт + baseline + preview байт-в-байт; отчёт 212/206/6/35/400/25/1262, aspect 141/375; ADR 0047 рев. 19,
     0034 рев. 13, 0048 + «VIS-26, пакет 3»; allowlist 478; `tests/README.md`; детекторы (sha тезиса/слоя/манифеста,
     INSERTED_CELL_IDS, ревизии ADR, id манифеста);
   - VIS-196.03 — дифф от `PKG_BASE='8d5517d'` ⊆ разрешённых путей; ноутбуки 01/02/16 и других 21 не тронуты, практики не
     тронуты; существующие 71 ячейка 03 — cell_type/source/outputs/execution_count/id байт-в-байт, metadata байт-в-байт
     кроме `slideshow` у 21; 25 новых md — ровно `{cell_type, metadata{id, slideshow: slide}, source}` без top-level id;
     TOC 24, чтение 25, ENV-06 группы 03 — 9 групп / 19 ячеек (факт, см. §6); `course_viz/env/design/site/data/figures`
     (кроме manifest l03) не тронуты; test_B13h, research/**, voice-defense* не тронуты; assert'ы ре-бейзлайн-узлов не
     уменьшены; слой и мастер не ослаблены; мастер ловит пропажу покрытия 03.
5. **Слой `tests/test_AI_core_untouched.py`:** `VIS26_KEYS = ['01','16','03']`; marks **45** (21 запись 03 — строки
   `gen000…gen066` + 6 fragment), new **55** (25 записей 03 с sha §4 и якорями); `cells` {}; `VIS26_KEYS & ADR_CORE ==
   {'03'}`, в `cells` ключей 03 нет; `{k for k,_ in marks} == {'01','03'}`. **Строгость ADR_CORE:** в `_vis26_source_ok`
   для `key in ADR_CORE` допускаются только «source == база» или зарегистрированные старшие состояния
   (`_vis09f_source_ok`: ENV-42a gen002/008/030, ENV-67 gen067) — без числовых, seed- и level-допусков; сообщение
   `_vis26_state_errors` для 03 — «source изменён (ядро ADR_CORE, без допусков)». Guard-тест обновлён (2→45/55-литералы и
   ключи); negative-детекторы дополнены 03: снятие метки `gen012`, чужая sha `vis26-03-roles`, удаление id из
   `INSERTED_CELL_IDS`, сдвиг нового тезиса (`late_nb={'03': mut}`), лишняя метка `gen065`, лишний новый md, подмена
   source существующей 03 (числовая правка markdown `gen003` и seed в размеченной code-ячейке `gen012` — строгий
   ADR_CORE) → красные. Ре-бейзлайн детекторов под строгость 03: ENV-09 «markdown только числа» и «слово» исключают 21
   размеченную md-ячейку 03; пропажа `vis26-03-takeaways` (критерий 1 её не видит) ловится слоем VIS-26; ENV-42a-индексы
   03 `[2, 8, 30]` → `[2, 11, 41]`; ENV-67 «последняя ячейка» — теперь «последняя ячейка базового состава» (после gen067 —
   `vis26-03-takeaways`).
6. **Мастер и пакетные тесты:** `test_VIS26.py` — `VIS26_DONE += '03':'VIS-26'`, `'03'` удалён из `VIS26_DEBT` (13
   лекций / 203 блока), asserts/детекторы 03 (TOC 24, колода 40, ячеек 96, слайд 37/«Чек-лист», H2-ячейка «Сегменты»),
   `heroes['03'] == 5` (точный список), ADR 19/13, слой 45/55, `changed_lec == [NB01, NB16, NB03]`, `allowed_tests`
   (+test_VIS26_03.py, test_ENV67.py), `REBASE_NODES` дополнен фактически изменёнными узлами; `test_VIS26_01.py` и
   `test_VIS26_16.py` — ревизии 19/13, литералы слоя 45/55 и ключи, `changed_lec` (+NB03), манифест l03 в границах (01 —
   только l03-манифест: изменены notebook_sha256/cache_key; 16 — взаимодействие с пакетом 2), allowlist путей VIS-26.
7. **Каскад §7** (полный список прогнан; что именно изменено — §4 ниже): `test_AI_core_untouched`, `test_VIS09b/c/e/f`,
   `test_VIS11/13/16/17/18/19/20/22/25/27/28`, `test_VIS08a`; в `test_ENV67.py` — узкое исключение хвоста слоя VIS-26
   (см. §6, п. 4).
8. **ADR:** `0047` — ревизия **19** (шапка, строка 19 истории: 2026-12-22, D8, VIS-26, пакет 3; в D8 — абзац «VIS-26,
   пакет 3…» с 40 слайдами 15/20/0/5, 96 ячеек, 46 меток, 25 новых md, 185/36/282/18, 521, героев 18, слой marks 45/new 55,
   4 «легендные» фигуры, чек-лист по title, ужатие 1/6; строки VIS-22/25/26 «принято (ревизия 19), D1–D8»); `0034` —
   ревизия **13** (шапка, пункт 16 «Что меняется относительно ревизии 12», новый блок «Факты корпуса (VIS-26, пакет 3…)»
   с 521 / 185/36/282/18 / hero в корпусе 18 / 96 ячеек / 46 меток / 25 новых md / 15 секций; прежний блок пакета 2
   переведён в «Исторический факт VIS-26 (пакет 2…)», старые абзацы не переписаны); `0048` — подраздел «VIS-26, пакет 3 —
   лекция 03» (таблица 40 слайдов, матрица покрытия 15/15, источники чисел, слой, перевыгонка, Р1/Р2, Chrome-факты,
   финальная строка «ADR 0047 D8 (ревизия 19) / ADR 0034 D3.1 (ревизия 13)»). `tests/README.md` — раздел «VIS-26, пакет 3
   (лекция 03)» + строки мастера (DONE 03, DEBT 13/203, слой 45/55, ADR 19/13) + заметка ENV-67.

## 2. Было → стало (факт сборки `site_out/vis26-03-build`, `env: lessons 24, slides 512`)

| Метрика | было (`8d5517d`) | стало |
|---|---:|---:|
| Ячеек / id 03 | 71 / 71 | **96 / 96** |
| Меток `slideshow` 03 | 0 | **46 (40 slide + 6 fragment)** |
| Новая md-ячейки 03 | — | **25** (`vis26-03-*`) |
| Колода 03 | 25 (11 title / 14 text / 0 columns / 0 hero, auto, draft) | **40 (15 title / 20 text / 0 columns / 5 hero, marked, draft=false)** |
| Герои 03 | — | **(7,gen012), (16,gen029), (23,gen039), (29,gen054), (33,gen059)** |
| Секций 03 (уникальные `section`) | 18 | **15** (H1 + 14 H2; «Чек-лист» покрыт по title, section «Закон Твайман») |
| Фрагменты 03 (сумма) | 0 | **6** |
| Чтение 03 / TOC 03 | 25 / 24 | 25 / 24 (без изм.) |
| Группы ENV-06 03 | 9 групп / 19 ячеек (факт и на базе) | **9 / 19** (состав тот же; индексы сдвинуты) |
| Колода корпуса | 506 | **521** |
| Layouts корпуса T/Tx/C/H | 181/36/276/13 | **185/36/282/18** |
| Героев корпуса | 13 | **18** |
| Чтение корпуса | 512 | 512 |
| Ячеек во всех ноутбуках | 1823 | **1848** |
| `VIS26_DONE` / `VIS26_DEBT` | 02,01,16 / 14 лекций, 218 | **+ '03':'VIS-26' / 13 лекций, 203** |
| `PINNED_EDITS_VIS26` | cells 0 / marks 24 / new 30 / keys ['01','16'] | **0 / 45 / 55 / ['01','16','03']** |
| `INSERTED_CELL_IDS` | +30 VIS-26 | **+25** (`vis26-03-*`) |
| ADR 0047 / 0034 | рев. 18 / 12 | **19 / 13** |
| Манифест l03 | 10 figures / 0 interact; nb `7d681b16…0017`; cache `017c2d7f…0250` | 10 / 0; nb **`749f1fe2…ab5e`**; cache **`fc506f39…6597`** |
| `tool_sha256` | `732dc7b6…1458` | без изм. |
| `reports/viz-figures.json`/baseline/preview; 20 SVG l03 | — | **без изменений (байт-в-байт `8d5517d`)** |
| Отчёт фигур | 212/206/6/35/400/25/1262; aspect 141/375 | **без изменений** |
| allowlist строк | 478 | 478 |
| stream-слайдов корпуса (VIS-130) | 176 | **163** (l03 marked → 0 stream-слайдов; −13) |

**Chrome-замер 03 (1280×900, `site_out/vis26-03/tester-browser-facts.json`):** 40 слайдов; `over = ∅` (indicator False у
всех); `SHRUNK_OK_03 = {1:'28px', 6:'28px'}` (title 44px; у остальных body 32px/title 48px); `FILL_DEBT_03` — 18
не-title слайдов `{4,5,8,10,11,13,14,17,19,21,24,26,27,30,31,34,36,39}`; минимум **0.195** на 4/10/13/19/26/34; hero fill
0.859/0.800/0.859/0.859/0.800; title fill 1.000; `minNonScript = 20`; `bodyClientWidth = 1824`; dots 40; «N / 40»;
block-label == section. Скриншоты: `site_out/vis26-03-shots/l03-{00,02,07,16,23,29,33,37,39}-{light,dark}.png` (18 шт.,
ignored).

## 3. Логи (дословные последние строки)

- Перевыгонка l03 (`python figures/build.py --lesson 03`, Docker `course-tests`, системный Python 3.13, TEMP `site_out/v26t`):
  ```
  DEBUG captured=10 (кадры interact: 0) light_svg=10 light_png=0
  figures: 10 light + 10 dark -> /work/figures/l03
  l03: запуск прогона в Docker (key fc506f39c32d…); индивидуальные лимиты по timeouts.json: нет
  l03: 10 figures -> C:\Users\Ivano\Desktop\Hypothesis-Testing-Course\figures\l03
  ```
  verify: `verify l03: key fc506f39c32d… OK` (rc 0).
- Сборка сайта (`SITE_BUILD_DIR=site_out/vis26-03-build python site/build_site.py`): rc 0; последние строки —
  `lessons: 24` / `playbook pages: 5` / `bank pages: 9` / `env: lessons 24, slides 512`.
- Нативно (`.venv-tests`, pytest 9.2.0; `TEMP=TMP=TMPDIR=site_out/v26t`):
  - `test_VIS26.py test_VIS26_03.py test_VIS26_01.py test_VIS26_16.py -q -m "not slow and not aggregator"` →
    `19 passed in 46.62s` (включая Chrome-замеры 01/03/16).
  - `test_AI_core_untouched.py -q -k "vis26 or vis25 or vis09c or env42a or env67"` → `9 passed, 78 deselected in 27.52s`
    (отдельно `-k vis26`: `2 passed, 85 deselected`; `-k "core"` — 9 падений среды, см. §6 п. 6).
  - `test_VIS09c.py test_VIS09b.py test_VIS09e.py test_VIS09f.py test_VIS11.py test_VIS13.py -q` →
    `120 passed in 204.03s`.
  - `test_VIS16.py test_VIS17.py test_VIS18.py test_VIS19.py test_VIS20.py test_VIS22.py test_VIS25.py test_VIS27.py
    test_VIS28.py test_VIS08a.py -q` (системный Python 3.13 — Docker для VIS-95) → `130 passed in 371.99s`.
  - `test_ENV06.py -q -k ENV16` → `2 passed, 10 deselected in 8.28s`;
    `test_ENV40.py test_ENV67.py test_ENV31.py test_ENV58b.py test_ENV29c.py test_VIS09d.py test_VIS135.py
    test_VIS136.py -q` → `102 passed in 191.34s`.
  - `test_B12a.py -q` → `11 failed, 88 passed, 10 warnings in 28.55s` — падения среды Windows (кодировка stdout
    child-процесса `python -I`, см. §6 п. 6); тест не менялся; на неизменённых лекциях 01/02/04 падения те же.
  - Логи — `site_out/vis26-03/final-*.log`, `site_out/vis26-03/tester-browser-facts.json` (ignored).
- `test_VIZ_figures.py -m slow` — **не запускался** (фигуры не менялись).

## 4. Ре-бейзлайны (кратко)

- `test_AI_core_untouched.py`: слой VIS-26 (03), строгий ADR_CORE, guard/negative-детекторы 03; ENV-42a индексы
  `[2,8,30]`→`[2,11,41]`; ENV-67 «gen067 — последняя ячейка базового состава»; ENV-09 «только числа»/«слово» и
  ENV-42a-«word» исключают 21 размеченную md-ячейку 03 (строгий ADR_CORE), пропажа `vis26-03-takeaways` ловится слоем
  VIS-26; docstring.
- `test_VIS26.py`: DONE/DEBT 13/203, facts/detectors 03, `heroes['03']`, ADR 19/13, слой 45/55, `changed_lec`
  `[NB01,NB16,NB03]`, `allowed_tests`/`REBASE_NODES` (+test_VIS26_03, +test_ENV67 и фактически изменённые узлы), TOC 24 /
  колода 40 / ячеек 96 / чтение 25.
- `test_VIS26_01.py`: ревизии 19/13, литералы слоя 45/55 и ключи marks/new, `changed_lec` +NB03, манифест l03 в
  границах чужих манифестов (diff == `['cache_key','notebook_sha256']`, interact пуст), детекторы исправны.
- `test_VIS26_16.py`: слой 45/55 и `VIS26_KEYS ['01','16','03']`, ревизии 19/13 и детекторы, `changed_lec [NB16, NB03]`,
  `frozen` + `figures/l03/manifest.json`, allowed-дифф (nb03, манифест l03, тесты VIS-26, отчёты; +учётные пути
  бэклог/PROGRESS, обновлённые форман-коммитом `8d5517d`), строка `дубль`.
- `test_VIS09c.py`: `_vis77_problems` — l03 тоже marked; детектор «чужой marked» переведён с l03 на l04; `_core_bytes_problems`
  — для 03 ветка VIS-26 (source 71 ячейки через `ai._vis26_source_ok` — строго; metadata = `ai._vis26_expected_meta`; новые
  md — `ai._pinned_vis26_new_cell_errors`; 07/12/15/П1/П2 — прежняя байт-строгость); `_marked_cells` l03=46; список героев
  18 (l03 после l02); docstring.
- `test_VIS09b.py`: VIS-29 marked-множество +l03 (`остальные 20 auto`), VIS-30 героев 18.
- `test_VIS09e.py`: VIS-126 героев 18 (+l03), `_VIS09C_ALLOWED_FNS` += изменённые функции VIS-09c (`_core_bytes_problems`,
  `test_inv_vis33_adr_core_untouched`).
- `test_VIS09f.py`: VIS-130 — 163 stream-слайда (было 176; l03 marked → 0), `stream_l03 == []`, execute_result 74/2 и
  HTML 113/72 без изм.; VIS-133 — героев 18, layouts 185/36/282/18, moved 11 (l03[7,16,23,29,33] добавлены); границы:
  визируемые ноутбуки +03, `figures/l03/manifest.json` допустим (только sha/cache), 03 — ветка VIS-26 в цикле ноутбуков;
  `VIS09C_ALLOWED_FNS` += 2 имени; docstring.
- `test_VIS11.py`: `vis84_problems` — 521, cur_facts до первой «Исторический факт…», новые токены 03 (96 ячеек, 46 меток,
  25 новых md, 185/36/282/18, hero в корпусе 18, l03-герои), устаревшие VIS-26 пакет 1/2; `vis85_problems` — строка 19
  истории, токены D8 пакета 3; детекторы-мутанты переякорены (19/13, 521/96/46/185/36/282/18/hero 18, строка 19).
- `test_VIS13.py`: `VIS09C_VIS26_FNS` += `_core_bytes_problems`, `test_inv_vis33_adr_core_untouched` (и описание VIS-26
  пакетов 1–3).
- `test_VIS16.py`: исключение sha ноутбука `l03` в VIS-143; VIS-147 — колода 521, layouts 185/36/282/18, герои 18,
  l03 40 слайдов, пересчёт text_chars и для l03; VIS-148 — разрешённые пути VIS-26 (nb01/03, l02/l16 манифесты,
  test_VIS26*, specs/reports/cycles VIS-26), ноутбук 03 пропущен, детектор «чужой ноутбук» переведён с 03 на 04,
  `GUARD_ALLOWED` VIS-09c += 2 функции; VIS-150 — «hero в корпусе 18» и мутант; докстринги.
- `test_VIS17.py`: VIS-151 — layouts 185/36/282/18, колода 521, герои 18 (l03[7,16,23,29,33]); VIS-153 — манифест l03
  (только notebook_sha256/cache_key, 10/0), прочие ассеты байт-в-байт; VIS-154 — ноутбук 03 пропущен, `ALLOWED_RX` +=
  рабочие пути VIS-26 (dirty/untracked); ревизии 19/13.
- `test_VIS18.py`: ревизии 19/13; `deck_slides_total == 521`; история ревизий 0047 — строки 19/18/17 (VIS-26 ×3) перед
  16 (VIS-25).
- `test_VIS19.py`: `HEROES` 18; layouts 185/36/282/18, сумма 521; `_adr47_problems` — токены пакета 3 и строка 19,
  `_adr34_problems` — 521/185/36/282/18/hero 18/l03-герои, cur до «Исторический факт», устаревшие пакета 2; `_pin_problems`
  и `_CASCADE_MARKERS` — новые списки героев, маркеры test_VIS16 (`'text': 282, 'hero': 18`, `hero в корпусе 18`);
  детекторы ADR/истории/мутанты переякорены; браузерный тест — layouts 185/36/282/18.
- `test_VIS20.py`: `DECK_TOTAL 521`, `LAYOUTS_TOTAL 185/36/282/18`, `HEROES` 18; в границах допущены манифест l03 и
  ноутбук 03; докстринги.
- `test_VIS22.py`: `LAYOUTS_TOTAL`/`HEROES`; `_adr_problems` — 19/13, шапки, токены пакета 3 в D8/D3.1, строка 19,
  инварианты VIS-25/26 на ревизии 19; `_adr_problems_with` и детекторы мутантов 19/13.
- `test_VIS25.py`: `_vis187_problems` — layouts 185/36/282/18, 521, герои 18; `HEROES` 18; манифест l03 — штатная
  перевыгонка (только notebook_sha256/cache_key, figures/interact == base); ревизии 19/13; в диффе ноутбуков +l03.
- `test_VIS27.py`: total_cells 1848; колода 521; проекция — исключение `l03` (и `l01`,`l16`), `core` без l03
  (`{'l07','l12','l15','p1','p2'}`); `changed_fig` + `figures/l03/manifest.json` и проверка «только sha/cache»; VIS-130 —
  `(163, 74, 2)`, `stream_l03 == []`, токен `!= 163`.
- `test_VIS28.py`: сумма `deck_slides` 521, докстринг.
- `test_VIS08a.py`: VIS-99 — ветка `key in ('01','03')` (проекция `_base_pos_cells`, PRE + 21 метка слоя VIS-26 для 03;
  новые md-ячейки — сверка slideshow с записью `new`), итог 03 — **46 меток** (40 slide + 6 fragment), 01 — 52;
  детектор 03: роль `gen012`, роль нового тезиса `vis26-03-roles`, лишняя метка `gen065` → красные; докстринг.
- `test_ENV67.py`: `sources_cell` допускает после «## Источники» хвост из `PINNED_EDITS_VIS26['new']` (только
  зарегистрированные новые md; для 03 — `vis26-03-takeaways`); остальные 16 лекций и детекторы ENV-67 без изм.;
  докстринг. (См. §6 п. 4.)

## 5. «Не ослаблено»

- Ни один инвариант/детектор не удалён; число `assert` в ре-бейзлайн-узлах не уменьшено (проверено `test_VIS196.03`
  для `REBASE_NODES_03` и мастером `test_VIS196` для своего списка).
- Изменения старых тестов — только: фактические числа/ревизии/якоря sha, allowlist фактически изменённых узлов/путей,
  переякоренные детекторы (литералы мутантов) и добавленные проверки (03-ветки VIS-33/VIS-99, 46 меток l03, VIS-130
  `stream_l03`, negative-детекторы 03 в слое VIS-26, ENV-67-исключение хвоста).
- Слой VIS-26 по-прежнему проверяет sha/якорь/metadata/source для всех 55 новых ячеек; `_pinned_vis26_layer_errors` на
  живом дереве пуст. Строгость ADR_CORE для 03 — сильнее прежнего (никаких числовых/seed-допусков для 21 размеченной и
  71 существующей ячейки; `core_files_errors(03) == []`).
- `_pinned_vis09f_layer_errors`, `_pinned_vis09c_layer_errors`, `_pinned_vis20_layer_errors`, `_pinned_vis22_layer_errors`,
  `_pinned_vis17_layer_errors`, счётчики старших слоёв — без изм.

## 6. Расхождения факта с прогнозом спеки и решения

1. **Индексы блоков TOC 03 после вставок.** В §1.1 спеки `i` — нумерация ноутбука до вставок: «Библиотеки» 1,
   «Проверьте себя» 9,21,26,43,56,64, «Задание» 67, «Источники» 70. После 25 вставок `_blocks(d)` даёт `i` = 1; 12,28,35,
   58,76,87; 91; 94 (сдвиг на число вставок до ячейки). Число блоков TOC = **24** не изменилось (15 треб. + 9 служ.);
   тест VIS-193.03 использует факт после вставок (комментарий в тесте), прогнозные индексы не «подгонялись».
2. **ENV-06 группы 03: ячеек 19, не 21.** На `8d5517d` и в текущем дереве: 9 групп `[2,3,2,2,2,2,2,2,2]` = 19 ячеек
   (факт `build_lesson_data`; корпус 57/126 без изм., `test_ENV06 -k ENV16` зелёный). Вставки групп не меняли (не внутри
   code-групп). Тест VIS-196.03 фиксирует 9/19 с комментарием.
3. **Детекторы, где мастер `_vis26_problems` НЕ красный (факт):**
   - «убрать слайд 29 (сегменты)»: блок «Сегменты…» покрыт `section` и H2-ячейкой слайда 28 — мастер-покрытие остаётся
     полным; пропажу тезиса-слайда 29 ловит пакетная проверка состава (`_vis193_03_problems`: колода != 40 / титулы !=
     §3), а не `_vis26_problems`. Для слайда 37 (`Чек-лист`, покрыт по title) мастер красный, как и ожидалось.
   - ATX в новом md → TOC 25: heading лежит в markdown-ячейке слайда 2, её `i` входит в `cells` слайда → мастер считает
     блок покрытым; краснеет пакетная проверка (`_vis193_03_problems`: TOC != 24).
   - Метка `gen065` → 41 слайд / метка `gen007`: мастер (`_vis26_problems`) проверяет полноту, а не состав; краснеет
     пакетная проверка (`_vis193_03_problems`: титулы/layouts/sections/состав, запрет gen065 и 4 «легендных»).
   Эти детекторы реализованы в `_vis193_03_problems` (тест VIS-193.03); ничего не «зеленилось» задним числом.
4. **`test_ENV67.py` пришлось изменить (в §7.29 значился «без изменений»).** ENV67-1 требует, чтобы «## Источники» был
   последней ячейкой; постановка §4/§5 спеки ставит `vis26-03-takeaways` **после** `gen067` (иначе ломается `test_B12a`,
   блок задания между gen066 и gen067). Изменение узкое: `sources_cell` считает «последней» ячейку базового состава,
   пропуская хвост только из зарегистрированных `PINNED_EDITS_VIS26['new']` (для 03 это ровно `vis26-03-takeaways`);
   секция, ссылки, README-сверка и все детекторы ENV-67 сохранены; остальные 16 лекций не затронуты. Файл добавлен в
   `allowed_tests`/`REBASE_NODES` мастера, `REBASE_NODES_03` и allowlist-дифф VIS-26-16/03.
5. **Естественные счётчиковые следствия, которых §7 не перечислял явно, но которые пришлось переякорить по факту:**
   `test_VIS09f` VIS-130 — stream-слайдов корпуса 176 → **163** (l03 стал marked: code-ячейки с stream не помечены и в
   колоду не входят; `stream_l03 == []`; execute_result text/plain 74/2 и HTML 113/72 без изм.);
   `test_VIS09e` allowlist изменённых функций VIS-09c (+`_core_bytes_problems`, `test_inv_vis33_adr_core_untouched`);
   `test_VIS16` GUARD_ALLOWED VIS-09c; `test_VIS09f` `VIS09C_ALLOWED_FNS`; `test_VIS26_01` манифест l03 в обходе чужих
   манифестов; `test_VIS17` `ALLOWED_RX` += рабочие пути VIS-26 (его `_changed_paths` включает dirty/untracked).
   `test_VIS26_16` — в allowed-дифф добавлены учётные `IMPROVEMENT-BACKLOG.md`/`docs/PROGRESS.md` (изменены форман-коммитом
   закрытия пакета 2 `8d5517d`, не нами).
6. **Среда Windows (не код и не наш пакет):** `test_B12a.py` — 11 падений `UnicodeDecodeError` / `TypeError` из-за
   `subprocess.run([sys.executable, "-I", ...], encoding="utf-8")`: дочерний Python в `-I` пишет cp1251 (ACP 1251), родитель
   декодирует utf-8; падения те же для неизменённых лекций 01/02/04 (тест не менялся). Широкий фильтр
   `test_AI_core_untouched.py -k "core"` — 9 падений: `test_inv_4_generator_run_p4`, `test_neg_8_p3_stub_and_socket_block_network`
   (та же кодировка stdout) и 7 копирующих тестов ENV-37c/37d/56a/60 (`shutil.Error … [WinError 3]` — длина пути
   temp-копий, как и в отчёте пакета 2); все — вне затронутых мест. Целевой фильтр (`vis26 or vis25 or vis09c or env42a or
   env67`) — 9 passed.
7. **ADR 0048:** в подраздел пакета 3 добавлена финальная строка «ADR 0047 D8 (ревизия 19) / ADR 0034 D3.1 (ревизия 13)» —
   её пинит `test_VIS18` (`(ревизия 19)` и `(ревизия 13)` в 0048); старые абзацы пакетов 1–2 не переписаны.
8. **`test_VIS18`/граничные тесты с dirty-деревом:** их `_changed_paths` включает рабочее дерево; финальные прогоны
   выполнены на чистом дереве после коммитов (до коммита `test_VIS18::test_vis158…` видит наши незакоммиченные файлы —
   это особенность теста, не регресс).
9. **`test_VIS09f` VIS-130 в `facts`:** добавлен ключ `stream_l03` (для отчёта; тест проверяет `[]`).

## 7. Границы

Тронуты только: ноутбук 03, `figures/l03/manifest.json`, `tests/test_VIS26.py`, `tests/test_VIS26_03.py` (новый),
`tests/test_VIS26_01.py`, `tests/test_VIS26_16.py`, `tests/test_AI_core_untouched.py`, ре-бейзлайн-узлы §7
(`test_VIS09b/c/e/f`, `test_VIS11/13/16/17/18/19/20/22/25/27/28`, `test_VIS08a`) + `test_ENV67.py` (см. §6 п. 4),
ADR 0047/0034/0048, `tests/README.md`, этот отчёт, `site_out/vis26-03*`, `site_out/v26t` (ignored). Не тронуты:
ноутбуки 01/02/16 и других 19 занятий, существующий source 71 ячейки 03, SVG/кадры l03, `reports/viz-figures.json`,
baseline, preview, `course_viz/**`, `env/**`, `design/**`, `site/**`, `TOOL_FILES`, `render.js`/`read.js`, ядра 07/12/15/П1–П2,
`specs/VIS-19/20/22/25/27/28.md`, `specs/VIS-26.md`/`VIS-26-16.md`, `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`,
`research/`, `voice-defense*`, `tests/allowlist_registry.py`, `tests/test_B13h.py`, `tests/test_B12a.py`.
`test_VIZ_figures.py -m slow` не запускался.
