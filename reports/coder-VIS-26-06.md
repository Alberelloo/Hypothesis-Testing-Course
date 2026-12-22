# Отчёт кодера VIS-26, пакет 6 — лекция 06 «Подбор уровня значимости и размера выборки теста»

**Задача:** VIS-26, пакет 6 (`specs/VIS-26-06.md`, уточнение формана `b1e20cc`). **База:** `PKG_BASE = '18b6ccb'`; рабочая
ветка `autonomous-merged`. Реализация — строго §8 спеки (+ ратифицированное уточнением `b1e20cc` расширение на
`tests/test_ENV09.py`). Бэклог/PROGRESS, `research/`, `docs/design/voice-defense*` не трогались.

## Что сделано

1. **Ноутбук 06** (`lecture.ipynb`): +25 новых markdown-ячеек `vis26-06-*` (9 `slide` + 16 `fragment`) дословно §4
   (sha256(source) == `SPEC_SHA`, bold-лид, без ATX, 2–5 пунктов, `metadata = {id, slideshow}`, без top-level `id`),
   +18 меток `metadata.slideshow` (все `slide`) существующих ячеек. Существующие 86 ячеек (`cell_type/source/outputs/
   execution_count/id/type` и прочие `metadata`) — байт-в-байт (проверено `_base_cells` и тестами пакета). Итог: **111
   ячеек, 43 метки (27 slide + 16 fragment)**. Позиции якорей совпали со спекой: `O4avEBYmF7et`/`Gc_niXtqCy2M` →
   [70,71], `l06-sources` последняя (110), `gen056` → 109, `Mm4jFhn1RXHT`…`l06-roi-result` 88–93 не разорваны,
   `vis26-06-conclusion` 94, `vis26-06-design-plane` 95. sha256 ноутбука:
   `12fc72c9c36c8a64a31ca943bd344e224ffae4ae1930e806929d2f6da9b1d722`.
2. **Манифест l06 перевыгнан штатно** (`python figures/build.py --lesson 06`, Docker `course-tests`, системный Python
   3.13, TEMP `site_out/v26t`): изменились только `notebook_sha256` (новый, выше), `cache_key`
   (`87c3a55d9908fa285288bd5d7c0f838274d0dea01b5409518a9d0a2b3fc687ac`) и тайминги `interact[*].t_first/t_frames`
   (2 записи: `gen043`, `gen056`). 8 figures / 2 interact, имена `cell` — устойчивые id, переименований нет; 16
   static SVG, 78 файлов interact, `numbers.md`, `reports/viz-figures.json`, baseline, `preview.html`, `tool_sha256`
   — байт-в-байт `18b6ccb`. `--verify` — OK (`verify l06: key 87c3a55d9908… OK`, rc=0).
3. **Сборка** `SITE_BUILD_DIR=site_out/vis26-06-build python site/build_site.py` → rc 0; stdout:
   `lessons: 24 / playbook pages: 5 / bank pages: 9 / env: lessons 24, slides 512`. В `env/data/l06.json`: 111 ячеек,
   чтение 32, колода 27 (`marked`, `draft=false`), layout 2 title / 25 text / 0 columns / 0 hero, 11 секций, TOC 29,
   группа ENV-06 `g1=[70,71]` (`O4avEBYmF7et`, `Gc_niXtqCy2M`). `site_build/` не пересобирался (8765 не трогали).
4. **Chrome-замер 06** (headless Chromium, 1280×900, `_PAGE_JS` test_VIS19, окружение `site_out/vis26-06-build/env`):
   - `over = []` (`_page_contract_problems` == [])
   - layouts: `{'title': 2, 'text': 25, 'hero': 0}`
   - `FILL_DEBT_06 = {1, 2, 3, 4, 5, 10, 12, 15, 19, 21, 22, 24, 25}` (13 не-title), минимум **0.302** на слайде 3
   - `SHRUNK_OK_06 = {0: '24px'}` (title 40px); bodyVar ∈ {32px, 24px}, titleVar ∈ {48px, 40px}
   - `minNonScript = 20`, `bodyClientWidth = 1824`, dots 27, «N / 27», `blockText == section` для всех 27.
   Факты: `site_out/vis26-06-shots/coder-browser-facts.json` (кодер) и `tester-browser-facts.json` (из теста);
   26 скриншотов `l06-{00,01,04,06,07,12,17,18,21,22,23,24,26}-{light,dark}.png` в `site_out/vis26-06-shots/` (ignored).
5. **Слой и тесты:**
   - `tests/test_AI_core_untouched.py`: `VIS26_KEYS = ['01','16','03','04','05','06']`; `PINNED_EDITS_VIS26`:
     +18 marks 06 (все slide) и +25 new 06 (sha по §4, `after` по §4.1, metadata `{id, slideshow}`); `cells {}`;
     marks **95**, new **123** (120 md + 3 code); guard/negative-детекторы 06 (снятие `KcBAScD7_CiB`, подмена sha
     `vis26-06-part1`, удаление id из `INSERTED_CELL_IDS`, сдвиг, лишние метки `setup`/`l06-sources`, лишний md,
     нечисловая правка `success_def`/`b11-gen`).
   - `tests/test_VIS26.py` (мастер): `VIS26_DONE += '06':'VIS-26'`, `VIS26_DEBT` — 10 лекций / 146 блоков, факты 06
     (29/25/27/111), `heroes['06']==[]`, ADR 22/16, слой 95/123/keys+06, `changed_lec` + nb06, `allowed_tests` +
     `test_VIS26_06.py` (и `test_ENV09.py` по уточнению `b1e20cc`), `REBASE_NODES` + `test_VIS26_06.py`, детектор DEBT
     переведён на `debt['07']`.
   - `tests/test_VIS26_06.py` (новый, VIS-193.06…196.06): покрытие 25/25, 29 блоков TOC, 27 слайдов §3 (TITLES/
     LAYOUTS/SECTIONS/TC/FRAGMENTS/FIGS/CARDS), 11 секций, 0 фигур/code в колоде, 8 блоков по title новых md,
     sect-аномалии (1–6 = H1, 21–22 = «Ограничения модели», 12 = «Распределение ожидаемых эффектов»), 111 ячеек/43
     метки, 25 md == §4 (sha), `NUM_SOURCES` 87, `text_chars` == пересчёту, Chrome-факты (`over=∅`, layouts,
     `FILL_DEBT_06`, `SHRUNK_OK_06`, minNonScript 20, dots 27, blockText==section), слой 95/123, манифест l06,
     ADR 22/16, границы от `PKG_BASE='18b6ccb'`, 86 старых ячеек byte-equal кроме 18 slideshow, 25 новых
     `{cell_type, metadata, source}` без top-level id, VIS-07 цепочка, ENV-67, ENV-06 [70,71], TOC 29/чтение 32,
     assert'ы ре-бейзлайн-узлов не уменьшены; детекторы — на полной in-memory модели `_build_data_full` с фигурами и
     interact из манифеста (`problems == []` на базе; мутанты: пропажа слайдов 1/11/17/21, переименование
     title/section, ATX → TOC 30, метки `setup`/`l06-design-plane`/`PLDkBUOUP0_y`, снятие `KcBAScD7_CiB`/`alpha_half`,
     перестановка `vis26-06-prior-scenarios`, перенос conclusion/design-plane в VIS-07-цепочку — VIS-07-слой красный).
   - `tests/test_VIS26_01/16/03/04/05.py`: ADR 22/16, слой 95/123/keys+06, DEBT 146, changed_lec + nb06, AI-границы
     `core_files_errors(..., keys+06)`, `ALLOWED_DIFF_RX` + пути пакета 6 (ноутбук 06, `specs/VIS-26-06.md`,
     `tests/test_VIS26_06.py`, `reports/*VIS-26-06*`, `reports/cycles/VIS-26-06*`, `figures/l06/manifest.json`,
     реально изменённые тесты §7, `tests/test_ENV09.py` по уточнению `b1e20cc`), манифест-исключения l06,
     `REBASE_NODES_*` + `test_VIS26_06.py`, детекторы-мутанты ADR/ревизии обновлены на 16→15 и т.п.
6. **Каскад §7 (все узлы прогнаны):**
   - `tests/test_VIS07.py`: узкая фактическая правка `vis19_problems` для 06 (база + ровно 18 зарегистрированных
     `metadata.slideshow`; новые id 06 = 5 VIS-07 + 25 VIS-26; 5 VIS-07 по-прежнему непрерывным блоком в проекции
     без VIS-26-новых перед `b11-appendix`, `metadata == {"id": cid}`, top-level id, sha; новые VIS-26 — по слою;
     07/09 не менялись). `GUARD_ALLOWED['tests/test_VIS07.py']` в `test_VIS16.py`: `fn:vis19_problems`, `doc:module`.
   - `tests/test_VIS09b.py` (`pilot_slugs` + l06, «остальные 17 — auto»), `test_VIS09c.py` (marked-ветка + l06,
     детектор чужого marked → `bad['l07']`, VIS-78 меток 06 43/27/16, VIS-80 слой 95/123, 06 в CORE_KEYS и не в
     ADR_CORE), `test_VIS09e.py` — без изменений (allowlists не потребовали), `test_VIS09f.py` (VIS-130
     134/67/2/101/65, `stream_l06 == []`, layouts 161/297/32/19, VIS-134: `vis26_pilots` + l06, manifest-exception
     + l06, ветка ноутбуков (`01`,`03`,`04`,`05`,`06`) вместо VIS-17; `VIS09F_NB_SHA`/`VIS26_16_NB_SHA` без изм.).
   - `tests/test_VIS08a.py`: `_vis99` VIS-26-ветка + 06, тест 06 (43 метки, 27 slide + 16 fragment, `vis26-06-part1`),
     детекторы 06 (роль `KcBAScD7_CiB`, роль `vis26-06-part1`, лишние метки `setup`/`l06-sources`; добавлена проверка,
     что ячейки вне проекции/слоя VIS-26 не меняют slideshow — ловит `l06-sources` из `INSERTED_CELL_IDS`).
   - `tests/test_VIS11.py`: ADR 0034 рев. 16 и D3.1-факт пакета 6, ADR 0047 рев. 22/D8-абзац пакета 6, история 22,
     «устаревшие» пакета 5 (кроме hero 19 — остаётся текущим), термины и мутанты; детекторы обновлены.
   - `tests/test_VIS16.py`: deck 509, layouts 161/297/32/19, by_slug l06=27, VIS16_ALLOWED_RX + пути 06,
     GUARD_ALLOWED VIS07; `test_VIS17.py`: layouts 509/161/297/32/19, ветка manifest l06 (сверка к `18b6ccb`:
     только sha/cache/тайминги; к BASE `f4a19f6` дополнительно figures — это VIS-17, видно в manifest), skip 06 в
     `_vis17_notebooks_problems`, rev 22/16, ALLOWED_RX + пути 06.
   - `tests/test_VIS18.py`: rev 22/16, индексы строк истории, `corpus()['deck_slides_total'] == 509`.
   - `tests/test_VIS19.py`: layouts 509/161/297/32/19, ADR-токены/D8/D3.1 пакета 6, история 22, мутанты; VIS-163 без
     изм. `tests/test_VIS20.py`: DECK_TOTAL 509, LAYOUTS_TOTAL 161/32/297/19. `tests/test_VIS22.py`: LAYOUTS_TOTAL,
     ADR 22/16, D8/D3.1-термины, строка 22, мутанты. `tests/test_VIS25.py`: layouts/509, ADR 22/16, manifest l06,
     changed_leс + nb06. `tests/test_VIS27.py`: total_cells 1916, changed_fig + l06 manifest, VIS-130 134/67/2/101/65,
     `stream_l06`, токены '!= 134/67/101/65'. `tests/test_VIS28.py`: deck 509, боксы l06=7 без изм.
   - `tests/test_ENV09.py` (ратифицировано уточнением `b1e20cc`): в `ALLOWED_06` добавлены ровно 6 токенов
     `['1000','315.68','331398','755.53','947','965.48']` с комментарием про пробельные разделители тысяч (числа
     подтверждены выводами базовых ячеек: 947755.530, 1081315.679, 707965.48, 331398); прочие проверки/токены не
     менялись.
   - `docs/decisions/0047-visual-language.md` (рев. 22: шапка, D8-абзац пакета 6, история 22, инварианты),
     `0034-lecture-environment.md` (рев. 16: п. 19 «Что меняется…», текущий блок D3.1 по §7a, прежний — исторический),
     `0048-slide-rules.md` (+ подраздел «VIS-26, пакет 6 — лекция 06», таблица 27 слайдов, матрица 25/25, слой,
     перевыгонка, Chrome-факты), `tests/README.md` (+ раздел «VIS-26, пакет 6», обновлены строки мастера).
7. Отчёт кодера — этот файл; тестер/ревьюер/цикл — отдельными ролями.

## Было → стало

| Метрика | HEAD 18b6ccb | После пакета 6 |
|---|---:|---:|
| Ячеек 06 | 86 | **111** (+25 md) |
| Меток `slideshow` 06 | 0 | **43** (27 slide + 16 fragment; 18 существующих slide + 9 новых md slide + 16 новых md fragment) |
| Колода 06 | 32 (auto, draft; 14/17/1/0) | **27** (marked, draft=false; 2 title / 25 text / 0 columns / **0 hero**) |
| Секции 06 (уникальные) | 13 | **11** |
| Фрагменты 06 | 0 | **16** |
| Чтение 06 / TOC 06 | 32 / 29 | **32 / 29** (без изм.; всего пунктов TOC 33) |
| ENV-06 группа 06 | g1 [53,54] | **g1 [70,71]** |
| Колода корпуса | 514 | **509** |
| Layouts корпуса T/Tx/C/H | 173/289/33/19 | **161/297/32/19** |
| Герои корпуса / 06 | 19 / — | **19** (без изм.) / **[]** |
| Ячеек в 24 ноутбуках | 1891 | **1916** |
| `VIS26_DONE` | 02, 01, 16, 03, 04, 05 | **+ '06':'VIS-26'** |
| `VIS26_DEBT` | 11 лекций / 171 | **10 / 146** |
| Слой `PINNED_EDITS_VIS26` | cells 0 / marks 77 / new 98 / keys 01,16,03,04,05 | **cells 0 / marks 95 / new 123 / keys 01,16,03,04,05,06** |
| ADR 0047 / 0034 | рев. 21 / 15 | **22 / 16** |
| Манифест l06: notebook sha / cache | `497310e7…1fd82` / `81c01ba5…382c3` | **`12fc72c9…d722` / `87c3a55d9908…687ac`** |
| `reports/viz-figures.json`, baseline, preview | fingerprint `8b878a4b…caa8` | **без изм.** (байт-в-байт) |
| VIS-130 stream / er text/plain / only / html / html slides | 143 / 71 / 2 / 108 / 69 | **134 / 67 / 2 / 101 / 65**; `stream_l06 == []` |
| `test_VIS27.total_cells` | 1891 | **1916** |
| Allowlist строк | 478 | **478** (без изм.) |

## Логи (дословные последние строки)

**Перевыгонка l06** (`python figures/build.py --lesson 06`; TEMP/TMP/TMPDIR = `site_out/v26t`):
```
figures: 8 light + 8 dark -> /work/figures/l06
interact: ok 2 (37 кадров), static 0 -> /work/figures/l06/interact
l06: запуск прогона в Docker (key 87c3a55d9908…); индивидуальные лимиты по timeouts.json: нет
l06: 8 figures -> C:\Users\Ivano\Desktop\Hypothesis-Testing-Course\figures\l06
```
`python figures/build.py --lesson 06 --verify`:
```
verify l06: key 87c3a55d9908… OK
rc=0
```

**Сборка** (`SITE_BUILD_DIR=site_out/vis26-06-build python site/build_site.py`, rc=0):
```
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 512
```

**Chrome-замер 06** (`measure06.py`, 1280×900, built env):
```
over: []
layouts: {'title': 2, 'text': 25}
FILL_DEBT_06: [1, 2, 3, 4, 5, 10, 12, 15, 19, 21, 22, 24, 25]
fill min: 0.302 [3]
SHRUNK_OK_06: {0: '24px'}
titleVar: {0: '40px'}
minNonScript: 20
bodyClientWidth: {1824}
dots: {27}
numText ok: True
blockText==section: True
```

**Нативные тесты** (`.venv-tests`, TEMP `site_out/v26t`; pytest -q):
```
tests/test_VIS26.py tests/test_VIS26_06.py tests/test_VIS26_01.py tests/test_VIS26_16.py tests/test_VIS26_03.py tests/test_VIS26_04.py tests/test_VIS26_05.py
34 passed in 175.48s
```
(после правки ENV09/allowlists — см. «Повторные прогоны» ниже)

```
tests/test_VIS09f.py tests/test_VIS16.py tests/test_VIS13.py
47 passed in 219.15s
tests/test_VIS19.py
16 passed in 102.14s
tests/test_VIS17.py
10 passed in 86.08s
tests/test_VIS11.py
9 passed in 0.75s
tests/test_VIS27.py
8 passed in 14.72s
tests/test_ENV09.py
12 passed, 1 warning in 48.67s
tests/test_ENV06.py ... test_ENV46.py (9 файлов)
115 passed in 131.53s
tests/test_ENV13.py tests/test_ENV21.py tests/test_ENV09.py tests/test_ENV51.py tests/test_ENV26.py tests/test_ENV41.py tests/test_ENV02.py tests/test_ENV27.py tests/test_ENV11.py tests/test_ENV57b.py
2 failed, 107 passed, 1 warning, 10 errors in 307.14s
```
В этом блоке до правки ENV09 падали `test_ENV09::test_env_33_markdown_numbers_confirmed` (исправлено уточнением
`b1e20cc`, после — `12 passed`) и `test_ENV21::test_env_22_figure_widget_frames_match_live_widget`
(`Timeout waiting for execute reply (5s)` — снято отдельным повтором, см. «Повторные прогоны»); 10 ошибок
`test_ENV02` — `RuntimeError: serve.py ...` (среда: локальный сервер не стартует в этой сессии; вне диффа пакета).

## Не ослаблено

- Существующий `source`/`outputs`/`execution_count`/`id`/`type`/прочие `metadata` 86 ячеек 06 — байт-в-байт (кроме
  аддитивного `slideshow` 18); существующий source при правке не сокращался.
- Ни один `assert`/инвариант/детектор не удалён; счётчики assert у ре-бейзлайн-узлов не уменьшены (проверка в
  `test_vis196_06_boundaries`, VIS-196.01/16/03/04/05, VIS-196 мастера, VIS-154/VIS-158/VIS-192). Детекторы-мутанты
  обновлены на новые литералы, не убраны.
- В колоду 06 не вошла ни одна figure/interact/code-ячейка (figs=0, code в колоде — 0), героев 06 нет; 8 static + 2
  interact остаются в чтении. `foreign_color_figures` / `aspect_non_d3` / легенды в осях — стилевой долг (не чинился).
- `reports/viz-figures.json`, `tests/fixtures/viz-figures-baseline.json`, `figures/viz/preview.html`, все SVG/кадры
  l06, `figures/l06/numbers.md` — байт-в-байт `18b6ccb`; `tool_sha256` прежний; переименований нет.
- `course_viz/**`, `env/**`, `design/**`, `site/**`, `data/**`, `figures/runner.py|build.py|restyle*|palette.py`,
  `specs/VIS-19/20/22/25/27/28.md`, `specs/VIS-26.md`, `specs/VIS-26-01/16/03/04/05.md`, `tests/_facts.py`,
  `tests/allowlist_registry.py`, `tests/test_ENV01.py`, `tests/test_B13h.py`, `research/**`, `voice-defense*` — не
  трогались. Allowlist 478 строк без изм.
- Узкая правка VIS-07 не ослабляет слои 07/09: проверки `vis19_problems` для них идут прежней веткой; для 06
  `core_files_errors(base, ROOT, keys=['06','07']) == []`, VIS-66 и цепочка VIS-07 зелёные.
- `test_ENV09.py`: расширены только `ALLOWED_06` (+6 токенов, ратифицировано `b1e20cc`) и ни одна проверка не снята.

## Расхождения фактов со спекой (зафиксированы, не подгонялись)

1. **Опечатка id в §3:** `OLD_MARKS` спеки содержит `vPy_J0wQcQcUm`; фактический `metadata.id` ячейки c22 —
   **`vPy_J0wCQcUm`** (так же в CARDS/AFTER/§4.1/§5 спеки). В коде/тестах использован фактический id; опечатка
   зафиксирована уточнением формана `b1e20cc`.
2. **Мастер vs пакетная для слайда 11:** удаление слайда 11 («Распределение ожидаемых эффектов») мастер
   `_vis26_problems` не ловит: у слайда 12 тот же `section` («Распределение ожидаемых эффектов»), и покрытие блока
   сохраняется. Пакетная `_vis193_06_problems` краснеет по составу/titles; в тесте это закреплено фактом
   (`if n != 11: assert master…; else: assert master == []`), детектор пакетной проверки — на 1/11/17/21.
3. **Перенос conclusion/design-plane в VIS-07-цепочку:** `vis26-06-conclusion` и `vis26-06-design-plane` —
   единственные `slide`-метки в этом отрезке, между ними только непомеченные ячейки VIS-07; перенос в середину
   цепочки не меняет колоду и `_vis26_problems`/`_vis193_06_problems` (оба пусты — факт). Нарушение ловит
   VIS-07-слой `_pinned_vis07_new_cell_errors` (проверено тестом и `test_VIS07.py`).
4. **`test_VIS17` l06-манифест vs BASE `f4a19f6`:** манифест l06 отличается от BASE не только sha/cache/interact,
   но и `figures` — это законная правка VIS-17 (`l06-design-plane`, `VIS17_CHANGED['l06']`), уже входившая в BASE-эпоху.
   Для пакета 6 сверка «только sha/cache/тайминги interact» сделана к состоянию непосредственно перед пакетом
   `PKG_BASE='18b6ccb'` (факт из манифеста; в ветке `slug == 'l06'` обе сверки), а к `f4a19f6` допускается отличие
   `figures` (VIS-17).
5. **`ENV-09` (ENV-33) и новые md §4:** `numcheck.NUM_RE` не группирует пробельные разделители тысяч, а тексты §4
   дословны (sha). 6 токенов `['1000','315.68','331398','755.53','947','965.48']` ратифицированы уточнением
   `b1e20cc` в `ALLOWED_06`; их значения подтверждены выводами базовых ячеек (`947755.530`, `1081315.679`, `707965.48`,
   `331398`).
6. **Окружение (не дифф пакета):** `docker` в промежутке отдавал `permission denied` на `npipe:////./pipe/dockerDesktopLinuxEngine`
   (тесты `test_VIS07::vis21/vis65`, `test_VIS08a::test_inv_vis95_build_verify`, `test_VIS06::vis17` падают на
   `build.py --verify`; перевыгонка l06 и `--verify` успели пройти до этого и после — см. логи). Для
   `test_AI_core_untouched` часть тестов копирует длинные пути лекций в `tmp_path` и на `TEMP=site_out/v26t` ловит
   `WinError 206` (MAX_PATH) — при коротком `--basetemp` внутри корня репо (например `p26/t`, удалён после) эти тесты
   проходят; это ограничение среды, не кода пакета. `test_ENV02` — `RuntimeError: serve.py ...` (локальный сервер);
   `kagglehub` в `test_neg_8_p3_stub_and_socket_block_network` — сеть; `test_inv_4_generator_run_p4` — «окружение»
   (STOP базового генератора П4), всё это вне диффа пакета 6. `test_neg_env42b_pinned_detectors` красный и на
   HEAD-версии теста без наших изменений (проверено копией HEAD-теста) — предсуществующий конфликт ENV-42b с
   VIS-26-слоем 05 (сообщение VIS-26 вместо ENV-42b для `c82d5e19276f`), в пакет 6 не входит.
7. `test_VIS26_01.py` не содержит `ALLOWED_DIFF_RX`/списка allowed-тестов (его границы проверяют changed_lec,
   манифесты и замороженные пути) — включать `tests/test_ENV09.py` там было некуда; в `test_VIS26_16/03/04/05/06.py`
   и в `test_VIS26.py` (allowed_tests) он включён.

## Повторные прогоны после правки ENV09/allowlists и коммита

- `tests/test_ENV09.py` после ратифицированной правки `ALLOWED_06`: `12 passed, 1 warning in 48.67s`.
- `tests/test_ENV13.py ENV21 ENV51 ENV26 ENV41 ENV27 ENV11 ENV57b`: `1 failed, 93 passed` — красный
  `test_ENV21::test_env_22_figure_widget_frames_match_live_widget` (Timeout waiting for execute reply (5s)) при
  параллельном прогоне; отдельный повтор — ниже.
- `tests/test_ENV06.py ENV40 ENV66 ENV67 ENV31 ENV29c ENV58 ENV58b ENV46`: `115 passed in 131.53s`.
- `tests/test_VIS20/22/25/27/28`: `39 passed, 2 failed` до фиксов — `test_VIS25::test_vis192_boundaries_registry_adr`
  (до коммита: changed_lec читает закоммиченный HEAD без 06) и `test_VIS27::test_vis197_reading_data_clean_and_summaries_kept`
  (оставался литерал 514 в проверке `sum(deck_slides)` — исправлен на 509, после фикса `tests/test_VIS27.py` →
  `8 passed in 14.72s`). `VIS25`-граница перепроверяется после коммита.
- `tests/test_VIS08a.py -k "99 or slideshow"`: `2 passed, 24 deselected in 2.68s`; `tests/test_VIS11.py`: `9 passed in 0.75s`.
- `tests/test_AI_core_untouched.py -k "vis26 or vis25 or vis09c or env42 or env67 or env46 or core or vis07"`
  с коротким `--basetemp` (корень репо): `4 failed, 83 passed in 322.26s`. Красные: `test_neg_vis07_pinned_detectors`
  (до коммита HEAD-снимок ноутбука 06 — 86 ячеек против 111 в рабочем дереве; после коммита — ниже),
  `test_neg_env42b_pinned_detectors` (предсуществующий конфликт ENV-42b/VIS-26-05 — тот же красный на HEAD-версии
  теста, проверено), `test_inv_4_generator_run_p4` (STOP окружения П4), `test_neg_8_p3_stub_and_socket_block_network`
  (kagglehub/сеть). При TEMP=`site_out/v26t` часть тестов падает `shutil.Error` WinError 206 (MAX_PATH) — ограничение
  среды, не кода; с коротким basetemp проходит.
- §7.31 неизменённые узлы: `tests/test_ENV06/40/66/67/31/29c/58/58b/46` — `115 passed`; `test_ENV02` — 10 ошибок
  среды (`RuntimeError: serve.py ...`), не дифф пакета; группа B (см. выше) — 93 passed + ENV21-таймаут; группа D
  (`test_B04/Q11/Q16/Q08/Q17/V15/B06a/B06b/VIS14/ENV01/VIZ_figures`) — итог см. в конце отчёта.
- **После коммита `7dfd390`:** `test_VIS18::test_vis158_diff_within_spec_and_required_paths`,
  `test_vis156_adr_revision_from_header_and_pins`, `test_vis156_corpus_counts_and_consumers`,
  `test_VIS25::test_vis192_boundaries_registry_adr` → **`4 passed in 2.60s`**; все VIS-196-границы пакетов
  (`-k vis196` по семи файлам VIS26) → **`7 passed, 27 deselected in 26.25s`**; полный набор VIS-26 (мастер +
  06/01/16/03/04/05) → **`34 passed in 130.44s`**.
- **`test_AI_core_untouched.py` после коммита** (короткий `--basetemp`, TEMP в корне репо): подмножество
  `-k "vis26 or vis25 or vis09c or env42 or env67 or env46 or core or vis07"` → **`3 failed, 84 passed in 289.22s`**;
  красные: `test_inv_4_generator_run_p4` (STOP окружения П4), `test_neg_8_p3_stub_and_socket_block_network`
  (kagglehub/сеть), `test_neg_env42b_pinned_detectors` (предсуществующий конфликт ENV-42b/VIS-26-05; тот же красный
  на HEAD-версии теста — проверено). `test_neg_vis07_pinned_detectors` после коммита стал красным по-новому: удаление
  последней VIS-07-ячейки `l06-roi-result` (якорь `vis26-06-conclusion`) теперь даёт критерию 1 законную ошибку
  `06: lecture.ipynb: запись vis26-06-conclusion: новая ячейка стоит не после l06-roi-result`; тест узко обновлён
  (для 06 ожидается ровно эта ошибка, для 07 — по-прежнему `[]`; проверка слоя VIS-07 не изменена). После правки
  `test_vis26_pinned_layer_guards`, `test_neg_vis26_pinned_detectors`, `test_neg_vis07_pinned_detectors`,
  `test_vis07_pinned_layer_guards` → **`4 passed in 28.17s`**.
- **`test_ENV21.py` отдельно:** `1 failed, 34 passed in 36.99s` — `test_env_22_figure_widget_frames_match_live_widget`
  падает `NotebookTimeout: ячейка 2, id=fw: таймаут ячейки (cell). лимит 5 с` (`Timeout waiting for execute reply (5s)`):
  тест исполняет собственный синтетический ноутбук (`fw`) с лимитом 5 с на ячейку; медленный старт ядра на этой
  машине, к l06 отношения не имеет (файл не менялся).
- Группа D (`test_B04/Q11/Q16/Q08/Q17/V15/B06a/B06b/VIS14/ENV01/VIZ_figures`) с `-m "not slow"`:
  **`8 failed, 231 passed, 38 deselected, 2 warnings in 322.44s`**. Красные — вне диффа пакета 6 / среда:
  `test_Q08.py` (3: закреплённый Python в `.venv-tests` — 3.13 вместо 3.12; `UnicodeDecodeError` подпроцесса на Windows),
  `test_Q17.py` (2: `UnicodeDecodeError`/subprocess-среда), `test_B06a::test_inv_6_site_builds_and_b01_b05_suites_green`
  (мета-тест полной сборки/под-наборов), `test_B06b::test_inv_1_conditional[16-…]` (предсуществующее: ячейка 47
  ноутбука 16 без «глобальн», ноутбук 16 не трогали), `test_VIS14::test_vis122_env31_guard_matches_fact`
  (предсуществующее: ENV31 `NEAR_MISSES` содержит `('l01','c60')` после R100-переименования VIS-26 пакета 1, а
  тест ждёт `('l01','c48')`; l06 не участвует). 38 `slow` (исполнение ноутбуков/сетевые) не запускались — вне
  лёгкого контура; полный `pytest -m "not slow"`-подпроцесс из мета-тестов Q11/Q16/Q17/B06a не доводился (часы).
  Ранее без `-m "not slow"` тот же набор уходил в долгие kernel-тесты и был остановлен по таймауту среды (не из-за
  ошибок пакета).
