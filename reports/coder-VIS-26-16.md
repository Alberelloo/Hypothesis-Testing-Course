# VIS-26 · пакет 2 (лекция 16 «Мета-анализ A/B-тестов») — отчёт кодера

**Задача:** `specs/VIS-26-16.md` (ревизия 1, коммит `8a783ff`; база реализации — `ebfae16`).
**Ветка:** `autonomous-merged`. **Пуши нет.**
**Коммиты:** `e3ccf46` (реализация, тесты, ADR), `f82a8e5` (ре-бейзлайн-узлы), `+` коммит отчёта (см. `git log`).
**Контур:** лёгкий. Docker — только штатная перевыгонка l16 (`figures/build.py --lesson 16` + `--verify`); Docker-тесты
(pytest в контейнере) не гонялись. Сборка — только в `site_out/vis26-16-build`; `site_build/` не пересобирался, порт 8765 не трогался.

---

## 1. Что сделано

1. **Ноутбук 16** (`1. Дизайн и анализ экспериментов/16. Мета-анализ AB тестов/lecture.ipynb`):
   +2 markdown-ячейки `vis26-16-quantitative` (i=84) и `vis26-16-conclusion` (i=85) — **дословно §4** спеки,
   после `gen060` (c83) и перед `l16-sources` (теперь i=86). Обе: `metadata = {id, slideshow: {"slide_type": "slide"}}`,
   `source` — список строк без хвостового `\n`, без top-level `id`, 5 пунктов, bold-лид = блок оглавления, ATX нет.
   sha256 source: `8e0a713f8a180351d40be962da2adb816ab4ab75cd0a01517960c6f858f8e805` и
   `3423773aa09f1f4cb8ce056e9d3dc4221d76a43aee9f4d4b0eaf39b352158365` (совпали с §4).
   **Существующие 85 ячеек не изменены** (ни source, ни metadata, ни id).
2. **Манифест l16** — штатная перевыгонка в Docker `course-tests`:
   `python figures/build.py --lesson 16` (rc 0) и `--verify` → OK. Изменены только:
   - `notebook_sha256`: `f149786d…2115` → **`99c4bd6e67213b1b08f4754fe6a03827d4f330ce208b7bb46c07847bdd4dfa4e`**
   - `cache_key`: `7962d625…a5e4d` → **`737b157baf0d6e22c3cdc862498ff2861b68328753d4dae5cdd72ab5d87dff20`**
   - тайминги `interact[*].t_first/t_frames` (2 набора): 1.917/8.909 → 1.076/5.594; 2.699/12.818 → 1.636/7.437.
   `figures` (11 записей), все 22 SVG + 42 кадра interact, `tool_sha256` (`732dc7b6…1458`), `requirements_sha256`,
   `docker_image_id`, `reports/viz-figures.json`, `tests/fixtures/viz-figures-baseline.json`, `figures/viz/preview.html`
   — **байт-в-байт** `ebfae16` (проверено sha256 по каждому файлу). `figures/l16/run-outputs.json` изменён прогоном и
   не пинится (ignored).
3. **Тест `tests/test_VIS26_16.py`** (новый, 765 строк) — VIS-193.16…VIS-196.16:
   - VIS-193.16 — TOC 16 = 11 блоков (9 требуемых + 2 служ.: «Библиотеки» i=1, «Источники» i=86), покрытие 9/9
     (слайд 16 → «Количественный синтез», слайд 17 → «Заключение», оба по `title`), матрица §2, `_vis26_problems == []`,
     детекторы (пропажа/переименование любого из двух слайдов, ATX в новой ячейке → TOC 12 → красный);
   - VIS-194.16 — 18 слайдов (n=0–15 сверены с таблицей §1.3; n=16: text/cells [84]/tc 659/frag 0/figs 0/section
     «Пример…»; n=17: text/cells [85]/tc 646/…), 87 ячеек/87 id/38 меток (18 slide + 20 fragment), тексты == §4
     (sha, 5 пунктов, bold-лид, без ATX), `NUM_SOURCES` (10 токенов → c17 `gen014` и c72 `b10d-estimate`; U+2212
     нормализуется), `_text_chars` = пересчёту, новых фигур нет (записи `figures`/кадры == `ebfae16`); детекторы
     (подмена числа, 6 пунктов, удаление пункта, ATX, снятие метки, подмена id) — красные;
   - Chrome-замер 16 (`test_vis194_16_browser_fill_overflow`, 1280×900): 18 слайдов, layouts 2/14/0/2, over = ∅,
     SHRUNK = ∅, fill < 0,5 нет (минимум 0.519 на слайде 17; новые слайды: 16 — 0.523, 17 — 0.519), bodyVar = 32px,
     minNonScript = 20, bodyClientWidth = 1824, dots 18, «N / 18», block-label == section; порог
     `fill.min_ratio == 0.5` не понижен; детекторы (fill 0.49 на новом слайде, ужатие, переполнение) — красные.
     Факты: `site_out/vis26-16/tester-browser-facts.json` (ignored). Скриншоты: `site_out/vis26-16-shots/`
     (`l16-16/17/10/15/13/14` × light/dark).
   - VIS-195.16 — 87 ячеек, 87 id, 38 меток (36 старых меток те же), слой VIS-26: `VIS26_KEYS == ['01','16']`, cells {},
     marks 24 (все 01), new 30 (28+2), `INSERTED_CELL_IDS` ⊇ новые id, `_pinned_vis26_layer_errors == []`, счётчики
     старших слоёв прежние (VIS09C 39, VIS09F 19+2, VIS08A 46+4+18, VIS20 14+9, VIS22 12, VIS17 1, VIS25 24+21+22);
     манифест l16: 11 figures / 2 interact, `_verify_lesson == []`, notebook_sha256/cache_key сходятся, tool_sha прежний,
     SVG/кадры/отчёт/baseline/preview байт-в-байт `ebfae16`; ADR 0047 рев. **18**, 0034 рев. **12**, 0048 + пакет 2;
     отчёт 212/206/6/35/400/25/1262, aspect 141/375, fingerprint == пересчёту; allowlist 478; `tests/README.md`
     обновлён; детекторы (sha тезиса/слоя/манифеста, id из INSERTED, ревизии ADR) — красные.
   - VIS-196.16 — дифф от `PKG_BASE='ebfae16'` ⊆ разрешённых путей §8; в «1. Дизайн…» изменён только lecture.ipynb 16;
     существующие 85 ячеек 16 byte-equal `ebfae16` (cell_type/source/outputs/id/metadata); 2 новые — ровно
     `{cell_type, metadata {id, slideshow: slide}, source}`; TOC 11 / чтение 18 воспроизводятся из ноутбука; замороженные
     `course_viz/env/design/site/data/figures/(кроме manifest l16)/specs VIS-*/tests/test_B13h.py/research/docs/design`
     не тронуты; assert'ы ре-бейзлайн-узлов не уменьшены; слой VIS-26 и мастер зелёные; мастер ловит мутант покрытия.
4. **Слой `tests/test_AI_core_untouched.py`:** `VIS26_KEYS = ['01','16']`; `new` += 2 записи 16 (`after`: `gen060`,
   `vis26-16-quantitative`); marks — 24 без изм. (только 01); `_pinned_vis26_layer_errors` обобщён на ключи:
   `set(new) == set(VIS26_KEYS)`, `marks ⊆ VIS26_KEYS`, `len == 24/30`, `VIS26_KEYS ⊆ CORE_KEYS | {'16'}`,
   `VIS26_KEYS & ADR_CORE == ∅`, `late_nb` — одиночный nb (01) или `{key: nb}` (16); guard/детекторы дополнены 16
   (снятие slide-метки, подмена source/sha, сдвиг `vis26-16-conclusion`, удаление id из INSERTED, лишняя ячейка).
5. **Мастер `tests/test_VIS26.py`:** `VIS26_DONE += '16':'VIS-26'`; `'16'` удалён из `VIS26_DEBT`; сумма долга **218**
   (14 лекций); в `test_vis194` — `len(heroes['16']) == 2`; ревизии ADR 18/12; слой keys `['01','16']`, marks 24 / new 30;
   `changed_lec == [01, 16]`; `allowed_tests`/`REBASE_NODES` — по фактическому диффу; пакетный тест 16 на месте
   (18 слайдов / 87 ячеек / TOC 11).
6. **`tests/test_VIS26_01.py`:** ревизии 18/12; слой 0/24/**30**; `changed_lec == [01, 16]`; манифест l16 в обходе чужих
   манифестов — штатный допуск (меняются только `notebook_sha256`/`cache_key`/тайминги `interact`, фигуры и инструмент
   равны базе).
7. **ADR:** `0047` — ревизия **18** (шапка; строка 18 истории; D8 — абзац «VIS-26, пакет 2…»; строки VIS-22/VIS-25/VIS-26
   «принято (ревизия 18), D1–D8»); `0034` — ревизия **12** (шапка; пункт 15 «Что меняется относительно ревизии 11»;
   текущий блок «Факты корпуса (VIS-26… пакет 2)»; факты пакета 1 переведены в «Исторический факт VIS-26» после
   истории VIS-25); `0048` — подраздел «VIS-26, пакет 2 — лекция 16» (таблица n=16/17, tc 659/646, cells, section,
   источники чисел, слой/перевыгонка), финальная строка ревизий 18/12. Старые абзацы истории сохранены.
8. **`tests/README.md`:** раздел «VIS-26, пакет 2 (лекция 16)» + обновлены строки мастера (DONE 16, DEBT 14/218,
   слой 24/30, ADR 18/12).

## 2. Было → стало (факт сборки `site_out/vis26-16-build`, `env: lessons 24, slides 512`)

| Метрика | было (`ebfae16`) | стало |
|---|---:|---:|
| Ячеек / id 16 | 85 / 85 | **87 / 87** |
| Меток `slideshow` 16 | 36 (16 slide + 20 fragment) | **38 (18 slide + 20 fragment)** |
| Колода 16 | 16 (2 title / 12 text / 0 columns / 2 hero) | **18 (2 / 14 / 0 / 2)** |
| tc новых слайдов | — | **659 / 646** (text, cells [84]/[85], frag 0, figs 0) |
| Секций 16 | 5 | 5 (новые — section «Пример: корпус A/B-тестов компании») |
| Герои 16 | l16[10] gen048, l16[15] b10d-funnel | без изм. |
| TOC 16 / чтение 16 | 11 / 18 | 11 / 18 |
| Колода корпуса | 504 | **506** |
| Layouts корпуса T/Tx/C/H | 181/274/36/13 | **181/276/36/13** |
| Чтение корпуса | 512 | 512 |
| `VIS26_DONE` / `VIS26_DEBT` | `{02,01}` / 15 лекций, 220 блоков | `{02,01,16}` / **14 лекций, 218 блоков** |
| `PINNED_EDITS_VIS26` | cells 0 / marks 24 / new 28 | 0 / 24 / **30** |
| ADR 0047 / 0034 | рев. 17 / 11 | **18 / 12** |
| Манифест l16 | 11 figures / 2 interact; nb `f149786d…2115` | 11 / 2; nb **`99c4bd6e…fa4e`**, cache **`737b157b…ff20`** |
| Отчёт фигур | 212/206/6/35/400/25/1262; aspect 141/375 | **без изменений** |

## 3. Логи (дословные последние строки)

- Перевыгонка l16 (`python figures/build.py --lesson 16`, Docker `course-tests`):
  ```
  interact: ok 2 (22 кадров), static 0 -> /work/figures/l16/interact
  l16: запуск прогона в Docker (key 737b157baf0d…); индивидуальные лимиты по timeouts.json: нет
  l16: 11 figures -> C:\Users\Ivano\Desktop\Hypothesis-Testing-Course\figures\l16
  ```
  verify: `verify l16: key 737b157baf0d… OK` (rc 0).
- Сборка сайта (`SITE_BUILD_DIR=site_out/vis26-16-build python site/build_site.py`): rc 0; последние строки —
  `playbook pages: 5` / `bank pages: 9` / `env: lessons 24, slides 512`.
- Chrome-замер 16 (1280×900, `test_vis194_16_browser_fill_overflow`): 18 слайдов; `Counter(layout)` = `{'title': 2,
  'text': 14, 'hero': 2}`; over = `[]`; fill < 0,5 = `[]`; min fill = **0.519** (слайд 17); новые слайды: 16 — 0.523,
  17 — 0.519; `bodyVar` = `{'32px'}`; `minNonScript` = 20; `bodyClientWidth` = `{1824}`; dots 18; «N / 18»; block-label
  == section. Скриншоты: `site_out/vis26-16-shots/l16-{16,17,10,15,13,14}-{light,dark}.png`.
- Нативно (системный Python 3.13, pytest 8.4.2; `TEMP=TMP=TMPDIR=site_out/v26t` — см. §6 расхождения):
  - `test_VIS26.py test_VIS26_16.py test_VIS26_01.py -q` → `14 passed in 36.02s` (после коммитов — `57 passed in 141.47s` в связке с VIS16/17/27/28);
  - `test_AI_core_untouched.py -q -k vis26` → `2 passed, 85 deselected in 7.68s`;
  - `test_ENV40.py -q` → `12 passed in 47.98s`;
  - `test_VIS18.py test_VIS19.py test_VIS22.py test_VIS25.py -q` → `53 passed in 136.39s`;
  - `test_VIS26.py test_VIS26_16.py test_VIS26_01.py test_VIS16.py test_VIS17.py test_VIS27.py test_VIS28.py -q` → `57 passed in 141.47s`;
  - `test_VIS11.py test_VIS09c.py test_VIS09e.py test_VIS09f.py test_VIS08a.py -q` → `96 passed in 192.34s`;
  - `test_VIS09b.py test_VIS13.py test_VIS06.py -q` → `72 passed in 46.85s`;
  - `test_ENV40.py test_ENV29c.py test_ENV58b.py test_VIS135.py test_VIS136.py test_VIS15.py test_VIS09d.py -q` → `71 passed, 1 skipped in 196.80s`;
  - `test_ENV06.py -q -k ENV16` → `2 passed, 10 deselected in 6.60s`.
  Логи — `site_out/vis26-16/final-*.log`, `pytest-*.log` (ignored).

## 4. Ре-бейзлайны (кратко)

- `test_VIS09c.py`: l16 marks 36→38; **VIS-77** — l01 тоже marked (`_vis77_problems`), детектор «чужой marked» переведён
  на l03; **VIS-82** — список героев корпуса 13 (l01[9,11,15] + прежние 10).
- `test_VIS09e.py` / `test_VIS09f.py`: `VIS26_16_NB_SHA = 99c4bd6e…fa4e` (новый якорь 16; исторический
  `VIS09F_NB_SHA['16']` сохранён), переходы 85→87 ячеек, 16→18 слайдов, 38 меток; `_vis128_problems` 16→18;
  `_vis131_problems` (38, 18); `_vis144_problems` skip16 += 2 id VIS-26; `_vis20_subset_problems` new_ids += 2;
  `_vis146_manifest_problems`/`test_inv_vis146`/`test_inv_vis134_boundary` — якорь 16; `vis26_rx` += test_VIS09c,
  `vis26_pilots` += 16; `_vis08a_critical_problems` `==36`→`==38`; allowlist-узлы (VIS-77, test_vis29_layouts, VIS-82/83
  hero-список) добавлены в VIS09B/VIS09C allowlist; layouts 274→276.
- `test_VIS19.py`: `want16` range(12,18); layouts 276, deck 506, l16 18; `_adr34_problems`/`_adr47_problems` токены
  (506/276/64-38/28-18/87/38, «VIS-26, пакет 2», строка 18 истории), stale-проверка пакета 1 (`504`, `181/36/274/13`,
  `149/85`, `28/16`); маркеры heroes (13) для test_VIS09b/09c; 44→46 фактов; детекторы.
- `test_VIS20.py`: `PILOT_DECK['l16']=18`, `DECK_TOTAL=506`, `CELLS['l16']=87`, `MARKED['l16']=38`,
  `LAYOUTS_TOTAL.text=276`, `LAYOUTS_PILOT['l16'].text=14`, `NEW_16_VIS26=['vis26-16-quantitative','vis26-16-conclusion']`
  (в `_summary_problems` и `_vis170_problems`, но **не** в fragment-список `NEW_16`), len slides/facts 18, 44→46.
- `test_VIS22.py`: layouts 276; l16 deck (`28 if 02 else 18`); 44→46; `_adr_problems` ревизии 18/12 и токены пакета 2;
  детекторы литералов.
- `test_VIS25.py`: layouts 276, deck 506; манифест l16 — штатный допуск (как l10: только notebook/cache/тайминги
  interact); ADR 18/12; `_changed` — +l16.
- `test_VIS16.py`: 504→506, 274→276, l16 18; sha-якорь 16 → `VIS26_16_NB_SHA`; `GUARD_ALLOWED` дополнен фактически
  изменёнными узлами guarded-файлов (`test_inv_127_guards_not_weakened` e, `VIS26_16_NB_SHA` f, `_vis77_problems`/
  `test_inv_77_detector…` c, `test_vis29_layouts_are_computed_on_build` b, `doc:module`+`_raw_env_totals` 15, VIS-89/97/
  99-узлы 08a).
- `test_VIS17.py`: layouts 276, 506; `_vis17_notebooks_problems` — l16 исключён (его состояние держат VIS-26-16 и слой);
  ревизии ADR 18/12; `test_VIS18.py`: ревизии 18/12, строки истории 18/17/16/15/14, 506, pilot_deck l16 18,
  снимок `PILOT_DECK = {'l02': 28, 'l16': 18}`; `test_VIS27.py`: 504→506, сумма ячеек 1821→1823, l16 исключён из
  «не-VIS-27», `figures/l16/manifest.json` в списке штатных изменений + проверка его полей; `test_VIS28.py`: 504→506.
- `test_VIS11.py`: `vis84_problems` — текущие факты проверяются в `cur_facts` (до истории VIS-20; иначе дубли из
  истории VIS-26 пакета 1 маскировали бы мутанты), токены пакета 2, stale-проверка пакета 1; `vis85_problems` — строка 18,
  токены D8 пакета 2, строка VIS-26 на ревизии; детекторы-мутанты переякорены (18/12, 506, 276, 64/38, строка 18).
- `test_VIS08a.py`: `_vis99_slideshow_problems` — ветка 01 (PRE + 24 метки VIS-26), 16 — 38 и +2 slide VIS-26;
  VIS-89 c46→c58 (поиск по source; детектор правит найденную ячейку); VIS-95 interact l01 `c58`; VIS-96 baseline
  `after in {…, 'VIS-26'}`, превью 77/74; VIS-97 — ветка VIS-26 `_vis26_state_errors` для 24 меток; VIS-99 — 52 метки l01.
- `test_VIS06.py`: превью 74→77 figures, 71→74 svg (**устарело после пакета 1** — см. §6).
- `test_VIS09b.py`: VIS-29 — l01 тоже marked; VIS-30 — 13 героев. `test_VIS13.py`: `VIS09C_VIS26_FNS`
  (`_vis77_problems`, `test_inv_77_detector_mutants_marked_draft_schema_caught`), VIS-99 токен `== 38`.

## 5. «Не ослаблено»

- Ни один инвариант/детектор не удалён; `assert` в ре-бейзлайн-узлах не уменьшено (это проверяет `test_VIS196.16`).
- Изменения старых тестов — только: фактические числа/ревизии/якоря sha, allowlist узлов, переякоренные детекторы
  (литералы мутантов) и добавленные проверки (01-ветки VIS-99/VIS-97, `NEW_16_VIS26` в VIS-170).
- `test_AI_core_untouched` guard-тесты ужесточены: `marks ⊆ VIS26_KEYS`, `new == VIS26_KEYS`, 16-детекторы.
- Слой VIS-26 по-прежнему проверяет sha/якорь/metadata/source для всех 30 новых ячеек; `_pinned_vis26_layer_errors`
  возвращает пустой список на живом дереве.

## 6. Расхождения факта с прогнозом спеки и решения

1. **Пакет 1 оставил устаревшие проверки** (обнаружено при полном прогоне лёгкого контура; к моменту старта пакета 2
   они уже падали на `ebfae16`): `test_VIS09c` VIS-77/VIS-82 (l01 marked, 13 героев), `test_VIS08a` VIS-89/95/96/97/99
   (l01 c58, baseline `after=VIS-26`, превью 77/74, 52 метки l01), `test_VIS09b` VIS-29/30, `test_VIS13` VIS-106
   allowlist и VIS-99 `==36`, `test_VIS06` превью 74/71, `test_VIS16::GUARD_ALLOWED[test_VIS15]` (докстринг 57/126 и
   заголовок над `_raw_env_totals`). §7 спеки их не перечислял, но без починки «лёгкий контур» и границы не зелёные.
   Все исправлены **по факту** (значения/allowlist/якоря), без ослабления; перечислены в §4.
2. **ADR 0047 D8:** чтобы токен `28/18` (§7.11) был фактическим, в абзац пакета 2 добавлено «02/16 marked (28/18)».
   Остальные токены (506, 87, 38, 181/36/276/13) — в естественной формулировке.
3. **Docker из `.venv-tests`:** запуск `docker inspect` из подпроцесса `.venv-tests\Scripts\python.exe` в этой среде даёт
   `permission denied while trying to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine`
   (системный Python 3.13 и pwsh — работают). Поэтому Docker-зависимые узлы (`test_VIS06::test_inv_vis17_verify_ok_without_rerun`,
   `test_VIS08a::test_inv_vis95_build_verify`) и перевыгонка l16 прогнаны системным Python (те же pytest 8.4.2 и пакеты);
   всё остальное — как в лёгком контуре. Полный `test_AI_core_untouched.py` (вне контура) из-за длины temp-путей даёт
   `shutil.Error [WinError 3]` в копирующих тестах — это среда, не код; требуемый `-k vis26` зелёный.
4. **TEMP:** при `TEMP=site_out/vis26-16/tmp` `test_inv_vis145_layer_and_chaining` падает WinError 3 (MAX_PATH на копии
   `assets/`); с коротким `TEMP=site_out/v26t` — зелёный. Финальная батарея выполнена с коротким TEMP.
5. **`run-outputs.json`** l16 изменён перевыгонкой (ignored, не пинится) — как и предусмотрено спекой.

## 7. Границы

Тронуты только: ноутбук 16, `figures/l16/manifest.json`, тесты из §8 + ре-бейзлайн-узлы §7 (и перечисленные в §6
устаревшие узлы), ADR 0047/0034/0048, `tests/README.md`, этот отчёт, `site_out/vis26-16*` (ignored). Не тронуты:
ноутбуки 01/02 и прочие, существующие 85 ячеек 16, SVG/кадры l16, `reports/viz-figures.json`, baseline, `course_viz/**`,
TOOL_FILES, `env/**`, `design/**`, `site/**`, `render.js`/`read.js`, ядра, `specs/VIS-19/20/22/25/27/28.md`,
`specs/VIS-26*.md`, бэклог/PROGRESS, `research/`, `voice-defense*`.
