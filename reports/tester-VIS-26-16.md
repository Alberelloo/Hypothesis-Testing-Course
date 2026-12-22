# VIS-26 · пакет 2 (лекция 16 «Мета-анализ A/B-тестов») — отчёт тестера

**Задача:** `specs/VIS-26-16.md` (ревизия 1, `8a783ff`); база пакета — `ebfae16`.
**Ветка:** `autonomous-merged`; тестируемый HEAD — `7379e88` (`e3ccf46` реализация, `f82a8e5` ре-бейзлайн-узлы, `7379e88` отчёт кодера). Пуши нет.
**Роль:** тестер, лёгкий контур (полный набор и Docker-тесты не гонялись; перевыгонку не повторял).
**Мои правки:** только этот отчёт. Тесты кодера `tests/test_VIS26_16.py` (765 строк, 5 тестов, 143 `assert`) проверены
независимым пересчётом и прогонами; изменять/ослаблять в них ничего не потребовалось. `tests/test_VIS26.py`,
`tests/test_VIS26_01.py`, `tests/README.md` не менял.
**Окружение:** системный Python 3.13.3 / pytest 8.4.2 (все логи ниже); `TEMP=TMP=TMPDIR=site_out/v26t`
(короткий путь). Сборка для проверок — `site_out/vis26-16-build` (кодер), плюс свежие сборки внутри `built_site`
каждого pytest-процесса.

---

## 1. Вердикт

| Инвариант | Вердикт | Основание |
|---|---|---|
| **VIS-193.16** — покрытие 16 | **PASS** | TOC 16 = 11 блоков (9 треб. + «Библиотеки» i=1, «Источники» i=86); покрытие 9/9, «Количественный синтез» → n=16, «Заключение» → n=17 (по `title`); `_vis26_problems == []`; DONE {02, 01, 16}; DEBT 14/218 == required\covered; детекторы в тесте и мой прогон |
| **VIS-194.16** — тексты/композиция/числа | **PASS** | 18 слайдов (2 title / 14 text / 0 columns / 2 hero), n=0–15 = таблица §1.3; n=16/17: text, cells [84]/[85], tc 659/646, frag 0, figs 0, section «Пример…»; sha256 source == §4; 5 пунктов, bold-лид, без ATX; 85 старых ячеек byte-equal; числа → c17/c72; новых фигур нет; Chrome: over ∅, fill<0,5 ∅, min fill 0,519 |
| **VIS-195.16** — производство | **PASS** | 87 ячеек, 87 id, 38 меток (18 slide + 20 fragment); слой VIS-26: `VIS26_KEYS=['01','16']`, cells {}, marks 24 (только 01), new 30 (28+2), записи 16 совпадают с nb (after/sha/metadata), ids в `INSERTED_CELL_IDS`; `_pinned_vis26_layer_errors == []`; старшие слои 39 / 19+2 / 46+4+18 / 14+9 / 12 / 1 / 24+21+22; манифест l16 свеж; ADR 18/12, 0048 + пакет 2; отчёт 212/206/6/35/400/25/1262, aspect 141/375, fingerprint == пересчёту; allowlist 478; tests/README обновлён |
| **VIS-196.16** — границы/регресс | **PASS** | дифф от `ebfae16` — 29 файлов, все ⊆ §8; в «1. Дизайн…» изменён только `16…/lecture.ipynb`; 85 старых ячеек 16 byte-equal; 2 новые — ровно `{cell_type, metadata{id, slideshow}, source}`; замороженные области не тронуты (кроме штатного `figures/l16/manifest.json`: только `notebook_sha256`/`cache_key`/тайминги `interact`); `assert`-токенов в ре-бейзлайн-файлах не меньше (все дельты ≥ 0); слой VIS-26/мастер зелёные; мастер ловит мутант покрытия |

Итог: **VIS-193.16 PASS, VIS-194.16 PASS, VIS-195.16 PASS, VIS-196.16 PASS.** Нарушенных инвариантов нет.

---

## 2. Независимая сверка фактов

Скрипты тестера (в ignored `site_out/vis26-16-tester/`): `verify_facts.py` → `verify_facts_u8.json`, `verify_nums.py`,
`assert_counts.py`. Они читают собранный `env` (`site_out/vis26-16-build`), ноутбук, манифест, `git show ebfae16:…`,
модули `tests/test_VIS26.py`, `tests/test_AI_core_untouched.py`, `figures/build.py`, `tests/test_VIZ_figures.py` —
без опоры на ассерты `test_VIS26_16.py`.

### 2.1 Сборка и корпус (`env/manifest.json`, `env/data/*.json`)

| Метрика | Факт (мой пересчёт) |
|---|---:|
| Занятий в env | 24 |
| Чтение корпуса | **512** |
| Колода корпуса | **506** (l01 26, l02 28, l16 18) |
| Layouts T / Tx / C / H | **181 / 276 / 36 / 13** |
| Герои корпуса | **13** (l01[9,11,15], l02[1,2,3,4,8,9,14,24], l16[10,15]) |

### 2.2 Лекция 16

- **87 ячеек, 87 id, 87 уникальных id**; **38 меток** = 18 `slide` + 20 `fragment`.
- Колода: **18 слайдов**, `marked`, `draft=false`, layouts **2 title / 14 text / 0 columns / 2 hero**, секций **5**.
- Чтение 16 — 18 слайдов (новых ATX нет); TOC: H2/H3-блоков **11** = 9 требуемых + `Библиотеки` (i=1) + `Источники` (i=86);
  всего пунктов оглавления 21 (прочие — H4+).
- Новые ячейки: `vis26-16-quantitative` — i=84 после `gen060`, `vis26-16-conclusion` — i=85 после
  `vis26-16-quantitative`, `l16-sources` — i=86. Ключи ровно `{cell_type, metadata, source}`, top-level `id` нет,
  `metadata = {"id": …, "slideshow": {"slide_type": "slide"}}`; source без хвостового `\n`.
- **n=16**: title «Количественный синтез», layout text, cells `[84]`, tc **659**, frag 0, figs 0,
  section «Пример: корпус A/B-тестов компании»; sha256 source `8e0a713f…e805`; **5 пунктов**, bold-лид
  `**Количественный синтез**`, ATX нет; source **== §4 дословно**.
- **n=17**: title «Заключение», layout text, cells `[85]`, tc **646**, frag 0, figs 0, section «Пример…»;
  sha256 source `3423773a…8365`; **5 пунктов**, bold-лид `**Заключение**`, ATX нет; source **== §4 дословно**.
- `tc` n=0–15: 300, 781, 629, 877, 766, 803, 712, 342, 748, 833, 237, 792, 508, 196, 841, 212; frag: 0,1,1,2,2,1,1,2,2,2,2,1,0,1,1,1,0,0;
  figs: 0,0,0,0,0,0,0,1,0,0,1,0,0,1,0,1,0,0 — совпадают с §1.3/§3.
- **Существующие 85 ячеек 16** (без 2 новых): `cell_type/source/outputs/metadata` и id **byte-equal `ebfae16`**.
- **Числа новых тезисов** (мой парс): в тексте 2 новых md токены `0`, `0.22%`, `0.477`, `0.8`, `0.915`, `0.949`, `0.95`,
  `1`, `2`, `2.28%`, `6.26%`, `95%`, `−3.54%`; нетокеновые `0/1/2` исключены, остальные 10 подтверждены:
  `0.477`, `0.915`, `0.949`, `0.95` (подстрока `0.950`/`0.95`), `95%`, `0.8` — в c17 (`gen014`, вывод: строки
  `0.0 0.950 0.961 0.949` и `0.8 0.477 0.915 0.949`); `−3.54%`, `6.26%`, `0.22%`, `2.28%` — в c72 (`b10d-estimate`,
  вывод: `HK: [0.22%, 2.28%]`, `PI: [-3.54%, 6.26%]`; U+2212 нормализован). Других чисел нет.
- Мастер: `VIS26_DONE = {'02':'VIS-25','01':'VIS-26','16':'VIS-26'}`; `VIS26_DEBT` — **14 лекций, 218 блоков**;
  сумма непокрытых required\covered по DEBT-лекциям — ровно **218**; `_vis26_problems(datas, manifest) == []`;
  `_covered_map(l16)` = 9 блоков без `None` (Количественный синтез→16, Заключение→17; остальные 7 — как в §2).

### 2.3 Манифест l16 и фигуры

- `notebook_sha256` манифеста == sha256 файла ноутбука = **`99c4bd6e67213b1b08f4754fe6a03827d4f330ce208b7bb46c07847bdd4dfa4e`**
  (≠ `OLD_SHA16 f149786d…2115`).
- `cache_key` манифеста == `figures/build._cache_key(...)` = **`737b157baf0d6e22c3cdc862498ff2861b68328753d4dae5cdd72ab5d87dff20`**;
  `_manifest_ok == True`; `_verify_lesson('l16', …) == []`.
- `tool_sha256` = `732dc7b6…1458` == `_facts.tool_sha()` == базе; `requirements_sha256`, `docker_image_id` == базе.
- `figures` 11 записей и `interact` 2 (без таймингов `t_first/t_frames`) **== `ebfae16`**; изменённые ключи манифеста —
  только `cache_key`, `interact`, `notebook_sha256`.
- **Байт-в-байт `ebfae16`**: все 22 SVG фигур l16, все кадры interact, `reports/viz-figures.json`,
  `figures/viz/preview.html`, `tests/fixtures/viz-figures-baseline.json` — список расхождений пуст.
- Отчёт `reports/viz-figures.json`: totals `{lessons_with_figures:23, static_figures:212, static_svg:206,
  static_png_heavy:6, interact_sets:35, interact_frames_svg:400, interact_ref_svg:25, svg_files:1262}`;
  `aspect_non_d3 = {static:141, interact:375}`; `fingerprint` == `test_VIZ_figures.fingerprint_of(load_manifests())`.

### 2.4 Слой VIS-26, ADR, allowlist

- `VIS26_KEYS == ['01','16']`; `PINNED_EDITS_VIS26['cells'] == {}`; `marks` — **24**, ключи **только 01**;
  `new` — **30** (01: 28, 16: 2); записи 16: `('16','vis26-16-quantitative')` after `gen060`, sha `8e0a713f…e805`;
  `('16','vis26-16-conclusion')` after `vis26-16-quantitative`, sha `3423773a…8365`; metadata — id + slideshow slide.
  Оба id ∈ `INSERTED_CELL_IDS`; `_pinned_vis26_layer_errors(resolve_base()) == []`.
- Старшие слои (счётчики): VIS09C 39; VIS09F cells 19 / new 2; VIS08A cells 46 / deleted 4 / files 18;
  VIS20 cells 14 / new 9; VIS22 cells 12; VIS17 1; VIS25 cells 24 / marks 21 / new 22.
- ADR: 0047 ревизия **18**, 0034 ревизия **12**; 0048 содержит «VIS-26, пакет 2», `vis26-16-quantitative`,
  `vis26-16-conclusion`, 659, 646, VIS-193.16, VIS-196.16.
- Allowlist: 478 строк, `registry_problems == []`, `block_problems('VIS-26') == []`; `tests/README.md` — раздел
  «VIS-26, пакет 2 (лекция 16)» и обновлённые строки мастера есть.

### 2.5 Дифф от `ebfae16` (29 файлов)

`1. Дизайн…/16. Мета-анализ AB тестов/lecture.ipynb`; `figures/l16/manifest.json`; `specs/VIS-26-16.md`;
`docs/decisions/0034`, `0047`, `0048`; `reports/coder-VIS-26-16.md`; `tests/README.md`;
`tests/test_AI_core_untouched.py`, `test_VIS26.py`, `test_VIS26_01.py`, `test_VIS26_16.py`,
`test_VIS06.py`, `test_VIS08a.py`, `test_VIS09b.py`, `test_VIS09c.py`, `test_VIS09e.py`, `test_VIS09f.py`,
`test_VIS11.py`, `test_VIS13.py`, `test_VIS16.py`, `test_VIS17.py`, `test_VIS18.py`, `test_VIS19.py`,
`test_VIS20.py`, `test_VIS22.py`, `test_VIS25.py`, `test_VIS27.py`, `test_VIS28.py`.
Все — в разрешённых §8. В «1. Дизайн и анализ экспериментов» изменён только ноутбук 16; практики не тронуты;
замороженные `course_viz/env/design/site/data/figures/*(кроме l16/manifest)/specs VIS-19/20/22/25/27/28/26/tests/test_B13h.py/research/docs/design`
— 0 изменений. `figures/l16/manifest.json` — только 3 ключа (см. 2.3).

---

## 3. Прогоны (дословные последние строки)

Команды — из корня, `TEMP=TMP=TMPDIR=site_out/v26t`, системный Python 3.13.3 / pytest 8.4.2. Логи —
`site_out/vis26-16-tester/log-*.txt` (ignored).

1. `python -m pytest tests/test_VIS26.py tests/test_VIS26_16.py tests/test_VIS26_01.py -q -m "not slow and not aggregator"`
   ```
   ..............                                                           [100%]
   14 passed in 37.59s
   ```
2. `python -m pytest tests/test_AI_core_untouched.py -q -k "vis26"`
   ```
   ..                                                                       [100%]
   2 passed, 85 deselected in 6.32s
   ```
3. `python -m pytest tests/test_ENV40.py -q`
   ```
   ............                                                             [100%]
   12 passed in 45.94s
   ```
4. `python -m pytest tests/test_VIS19.py tests/test_VIS20.py tests/test_VIS22.py tests/test_VIS25.py -q -m "not slow and not aggregator"`
   ```
   .....................................                                    [100%]
   37 passed in 244.83s (0:04:04)
   ```
5. Узлы, бывшие красными после пакета 1 (19 узлов: VIS09c VIS-77/78/82, VIS09b VIS-29/30, VIS13 VIS-106/99,
   VIS06 VIS-51, VIS08a VIS-89/95/96/97/99, VIS15 VIS-141):
   ```
   ...................                                                      [100%]
   19 passed in 20.11s
   ```
6. `python -m pytest tests/test_VIS09b.py tests/test_VIS13.py tests/test_VIS06.py -q --deselect tests/test_VIS06.py::test_inv_vis17_verify_ok_without_rerun`
   (Docker-узел исключён — Docker-тесты вне контура; `--deselect` снял 3 параметризации)
   ```
   .....................................................................    [100%]
   69 passed, 3 deselected in 44.65s
   ```
7. `python -m pytest tests/test_VIS11.py tests/test_VIS09c.py tests/test_VIS09e.py tests/test_VIS09f.py tests/test_VIS08a.py -q --deselect tests/test_VIS08a.py::test_inv_vis95_build_verify`
   (Docker-узел `build_verify` исключён)
   ```
   ........................................................................ [ 75%]
   .......................                                                  [100%]
   95 passed, 1 deselected in 209.09s (0:03:29)
   ```
8. `python -m pytest tests/test_VIS18.py tests/test_VIS15.py -q -m "not slow and not aggregator"`
   ```
   ......................................                                   [100%]
   38 passed in 46.51s
   ```
9. `python -m pytest tests/test_ENV06.py -q -k ENV16`
   ```
   ..                                                                       [100%]
   2 passed, 10 deselected in 5.97s
   ```

Коллекция `tests/test_VIS26_16.py`: **5 тестов** (`test_vis193_16_coverage_and_deck`,
`test_vis194_16_texts_composition_figures`, `test_vis194_16_browser_fill_overflow`, `test_vis195_16_production`,
`test_vis196_16_boundaries`), 765 строк, 143 `assert`. Первый прогон пакета с `.venv-tests` (pytest 9.2.0) дал
тот же результат 14 passed (36.28 s); после этого все логи пересняты системным Python для единообразия.

Утечки: `http.server` на 8010 нет (в `Win32_Process` только 8765 — не трогал); в корне после прогонов
каталогов `tmp*` нет; `git status` чист (мой отчёт — единственный новый файл до коммита).

---

## 4. Качество тестов `tests/test_VIS26_16.py` (что именно проверяется)

- **VIS-193.16** (`test_vis193_16_coverage_and_deck`): marked/draft=false; 18 слайдов, `n` 0–17, полный список
  TITLES/LAYOUTS/SECTIONS; секций 5; титул 0 == H1; blocks 11 / required 9 / service == {Библиотеки, Источники}
  с индексами 1 и 86; `cov == COVER` (9/9, новые — по title); `_vis26_problems == []`; матрица §2.
  Детекторы: `pop(17)`, `pop(16)`, переименование title 16/17, ATX в новой ячейке (`build_lesson_data` → 12 блоков
  → мутант `_vis26_problems` красный) — все срабатывают (assert'ы на непустой результат).
- **VIS-194.16** (`test_vis194_16_texts_composition_figures` + `_vis194_16_problems`): 87/87/38 (18+20);
  85 базовых; source == §4 и sha256 == §4 (двойная сверка текста и хэша); metadata/состав/отсутствие top-level id;
  bold-лид, пустая строка, все строки после лида — пункты, 5 пунктов, нет ATX; `_text_chars` == TC (659/646);
  10 числовых токенов подтверждены c17/c72 и лишних токенов нет; положение после якорей; c86 == `l16-sources`;
  `text_chars` каждого слайда == пересчёту `env/build._text_chars`; герои == [(10, gen048), (15, b10d-funnel)];
  манифест: 11 figures / 2 interact, `figures` == базе, `interact` без таймингов == базе, новые id не в figures.
  Детекторы: подмена числа, 6 пунктов, удаление пункта, ATX, подмена metadata.slideshow, подмена id.
- **Chrome** (`test_vis194_16_browser_fill_overflow`, 1280×900, 18 слайдов): порог fill.min_ratio == 0,5 **не понижен**;
  layouts `{title:2, text:14, hero:2}`; `_page_contract_problems == []`; fill<0,5 == ∅; bodyVar == {32px};
  minNonScript == 20; bodyClientWidth == {1824}; dots 18 и «N / 18»; blockText == section; indicator False и
  fill ≥ 0,5 у 16/17. Детекторы: fill 0,49 / bodyVar 28px / indicator True — красные.
- **VIS-195.16** (`test_vis195_16_production` + `_vis195_16_problems`): 87/87/38, kinds, INSERTED, keys,
  24/30/0, marks только 01, new 01+16, `_pinned_vis26_layer_errors == []`, `_pinned_vis26_new_cell_errors == []`,
  sha/metadata/after обеих записей 16; 85 старых ячеек byte-equal; 36 старых меток те же; счётчики старших слоёв;
  манифест (свежесть, cache, verify, tool_sha, байт-равенство SVG/кадров/report/baseline/preview); отчёт
  (totals/aspect/fingerprint); ADR 0047 rev.18 + D8-токены, 0034 rev.12 + D3.1-токены, 0048 + VIS-26 пакет 2;
  allowlist 478; README. Детекторы: подмена sha тезиса → `_vis195_16_problems` красный; подмена sha записи
  слоя; удаление id из INSERTED; подмена notebook_sha256 и cache_key манифеста; ревизии ADR.
- **VIS-196.16** (`test_vis196_16_boundaries`): 85 старых ячеек byte-equal; ровно 2 новые с точным составом;
  чтение 18 / TOC 11 / required 9 / TITLES; дифф ⊆ `ALLOWED_DIFF_RX`; changed_lec == [nb16]; frozen ==
  [figures/l16/manifest.json]; манифест diff-ключи ⊆ {notebook_sha256, cache_key, interact} и обязательно
  {notebook_sha256, cache_key}; figures/tool/requirements/docker == базе; interact без таймингов == базе;
  счётчик `assert` по 22 файлам не меньше базы; `_pinned_vis26/22/20_layer_errors == []`; KEYS/new;
  DONE 16, '16' not in DEBT; мутант title/section → `_covered_map` теряет «Количественный синтез».

**«Assert'ы не уменьшены» — реально ли?** Проверка в тесте — это подсчёт токена `assert` по 22 файлам
(`len(re.findall(r'\bassert\b', cur)) >= … base`), т.е. грубый храповик, а не доказательство смысловой
неослабленности. Мой пересчёт: ни в одном файле счётчик не уменьшился — AI_core 978→987 (+9), VIS26 53→58 (+5),
VIS26_01 86→92 (+6), VIS26_16 0→143 (новый), VIS19 246→247, VIS25 93→101, VIS18 197→198, VIS27 130→132,
VIS11 130→132, VIS08a 146→149; остальные (VIS09b 257, VIS09c 176, VIS09e 169, VIS09f 280, VIS06 97, VIS13 112,
VIS20 150, VIS22 134, VIS16 167, VIS17 149, VIS28 133, tests/README 45) — дельта 0. Смысловая выборочная
ревизия диффов ре-бейзлайн-узлов: изменения — только литералы фактов/ревизий/якорей sha (274→276, 504→506,
36→38, 16→18, 44→46, 17→18, 11→12, 504→506, 1821→1823 и т.п.), добавленные проверки (`NEW_16_VIS26` в VIS-170,
01-ветки VIS-97/99), и расширение allowlist-ов (`GUARD_ALLOWED`, `VIS09C_VIS26_FNS`), требуемое переякориванием.
Примеры: в VIS-09c детектор «чужой marked» переведён с l01 на l03 (l01 теперь marked); в VIS-08a VIS-89
для l01 сверяет c46 по source вместо позиции (вставки сдвинули её на c58) при том же полном сравнении
`new != old`; VIS-17 исключает l16 из «нетронутых» (его состояние держит VIS-26-16); VIS-27 добавляет
l16/manifest в штатные изменения и проверяет у него те же поля. Ослаблений инвариантов не нашёл.
Замечание: allowlist-расширения (`VIS09C_VIS26_FNS`, `GUARD_ALLOWED`) формально снимают защиту VIS-106/16
с этих функций/узлов — это неизбежная плата за ре-бейзлайн; функции перепроверены своими тестами и прогонами
(см. §3 пп. 5–7).

**Замечание по слою VIS-26:** условие «marks == ключи» заменено на `marks ⊆ VIS26_KEYS` (у 16 меток нет),
но `new == VIS26_KEYS` осталось строгим, а guard-тест `test_vis26_pinned_layer_guards` пинит
`marks keys == {'01'}` и `new keys == {'01','16'}` — ослабления защиты нет.

**Чего тест не покрывает (честно):** «одна идея / эстетика» и читаемость — только человеческая оценка
(§5); «assert'ы не уменьшены» — грубый счётчик (§4); проверка README в тесте минимальна (файл + заголовок);
`test_vis193_16_coverage_and_deck` для матрицы §2 проверяет `t in (title, section)`, а не явно правило
покрытия — но конкретные пары покрытия уже проверены через `cov == COVER`.

---

## 5. Chrome-замер и визуальная оценка (мои прогоны и скриншоты)

Chrome-замер воспроизведён в моём прогоне `test_VIS26_16.py` (факты перезаписаны в
`site_out/vis26-16/tester-browser-facts.json`): 18 слайдов; `fill` по слайдам (доля): 1:1, 0,827; 2:0,667;
3:0,909; 4:0,713; 5:0,755; 6:0,711; 7:0,870; 8:0,757; 9:0,683; 10:0,844; 11:0,624; 12:1; 13:0,761;
14:0,728; 15:0,859; **16:0,523; 17:0,519**; minfill по не-title = **0,519**; over = `[]`; `bodyVar = {'32px'}`;
`minNonScript = 20`; `dots = 18`; `numText` = «1 / 18» … «18 / 18»; `blockText` == section. Скриншоты
`site_out/vis26-16-shots/` (кодер, 1280×900) просмотрел все 12 штук:
- **l16-16 light/dark** («Количественный синтез», 17/18): лид и 5 пунктов с выделенными лид-инами читаются,
  формулы ($w_i=1/\mathrm{SE}(d_i)^2$, $w_i^*$, $I^2$, $t_{k-1}$, $\max(1,q)$) отрисованы KaTeX, строки
  переносятся без обрезки; в тёмной теме текст и формулы контрастны; футер — «Пример: корпус A/B-тестов компании».
- **l16-17 light/dark** («Заключение», 18/18): всё читается, интервал [−3.54%, 6.26%] и HK [0.22%, 2.28%]
  с U+2212 отрисованы корректно, $H_0$/$\\hat\\tau$/$\\tau^2$ на месте; контраст в обеих темах хороший;
  нижняя половина слайда — пустое пространство, но fill 0,519 выше порога 0,5.
- **l16-10** (hero, gen048, 11/18) и **l16-15** (hero, b10d-funnel, 16/18) — light/dark: фигуры на месте,
  подписи/легенды не сломаны, номера и счётчик «11 / 18», «16 / 18»; тёмная тема читаема. На l16-15-dark
  контурная воронка имеет светло-серую/белую заливку на тёмном фоне — это свойство существующего SVG
  (байт-равен `ebfae16`), не регресс пакета 2.
- **l16-13** (лесной график, 14/18) и **l16-14** («Что получилось», 15/18) — light: без сдвигов/обрезки,
  числа на слайде 14 (HK [0.22%, 2.28%], интервал предсказания [−3.54%, 6.26%]) согласуются с новым слайдом 17.

Визуальный вердикт: новые слайды читаемы в обеих темах, герои и ключевые старые слайды не сломаны,
переполнений и сжатия нет.

---

## 6. Оценка расхождений

1. **Устаревшие проверки после пакета 1 (расхождение 1 кодера).** На `ebfae16` часть старых стражей ещё
   ждала довизитных фактов: VIS-09c VIS-77/82 (l01 не marked; 10 героев), VIS-09b VIS-29/30 (PILOTS без l01;
   10 героев), VIS-08a VIS-89/95/96/97/99 (l01 c46; interact c46; превью 74/71; baseline `after` ≤ VIS-25;
   36 меток l16), VIS-13 VIS-106 allowlist и VIS-99 `== 36`, VIS-06 превью 74/71, VIS-16 `GUARD_ALLOWED`
   (`test_VIS15` docstring/`_raw_env_totals`). Причина пропуска: мастер `test_VIS26.py` проверяет колоды/покрытие/
   манифесты DONE/слой, но **не запускает** эти зависимые узлы и не читает их литералы; §7 спеки пакета 1 их
   не перечислял; лёгкий контур пакета 1 (VIS26/26_01/AI_core/ENV40) их не касался; VIS-106 защищает только
   тела функций VIS-09c от изменений против базы, а не фактические значения l16/l01, поэтому «устаревшие
   константы» не всплывали. Ревьюер пакета 1 уже отмечал, что мастер не гоняет зависимые узлы. Это пробел
   Definition of Done пакета 1 («тесты зелёные» — только на узком контуре), а не дефект пакета 2. Теперь:
   все 19 целевых узлов зелёные (20.11 s), полные VIS09b/13/06 — 69 passed / 3 deselected (Docker), VIS11/09c/09e/09f/08a
   — 95 passed / 1 deselected (Docker). Рекомендация процессу: в спеке пакета перечислять *все* зависимые
   инвариант-файлы (включая VIS-09b/09c/13/06/08a/15/16) и гонять их в лёгком контуре до закрытия.
2. **Docker из `.venv-tests` (расхождение 3 кодера).** Факт кодера: `docker inspect` из подпроцесса
   `.venv-tests\Scripts\python.exe` → `permission denied … npipe:////./pipe/dockerDesktopLinuxEngine`;
   системный Python 3.13 и pwsh работают. Я Docker-узлы не гонял (вне контура) и перевыгонку не повторял —
   Docker-факты (11 figures, verify key OK) приняты по логу кодера и независимо подтверждены свежестью
   манифеста (`_manifest_ok`, `_cache_key`, `_verify_lesson == []`, sha SVG/кадров == манифесту == `ebfae16`).
   Оценка: среда/ACL, не код; для Docker-узлов использовать системный Python.
3. **MAX_PATH / TEMP (расхождение 4 кодера).** С `TEMP=site_out/vis26-16/tmp` тест `test_inv_vis145`
   падает `WinError 3` на копии `assets/`; с коротким `TEMP=site_out/v26t` всё зелёное (мои прогоны — только
   с коротким TEMP). Оценка: среда Windows, не код; рекомендация — короткий TEMP в инструкции.
4. **ADR 0047 D8 «02/16 marked (28/18)»** — добавлено кодером, чтобы токен `28/18` из §7.11 был фактическим;
   проверено мной (`d8` содержит токены `VIS-26, пакет 2`, `87 ячеек`, `38 меток`, `181/36/276/13`, `506`; ADR 0034
   D3.1 — `28/18`, `64/38`, `181/36/276/13`, `506`, `87 ячеек`, `38 меток`, новые id). Замечаний нет.
5. **`figures/l16/run-outputs.json`** изменён перевыгонкой (ignored, не пинится) — как и предусмотрено спекой.
6. **Мелкое расхождение формулировок:** в брифе «27+5+1 файлов»; фактический дифф от `ebfae16` — 29 файлов
   (перечислены в §2.5), все в §8. Спека §7 упоминала VIS135/136 как «проверить» — они не изменились
   (нужен был только прогон; в мой контур не входили, кодер гонял: 71 passed / 1 skipped в связке).

---

## 7. Границы тестера

Изменён/создан только `reports/tester-VIS-26-16.md` (этот отчёт); реализация, ноутбуки, манифесты, ADR,
бэклог, PROGRESS, старые тесты не трогались. Вспомогательные проверки — в ignored `site_out/vis26-16-tester/`,
`site_out/v26t/`. Docker/перевыгонка/полный набор не запускались; `git worktree/prune/gc/stash/checkout/reset`
не использовались; порт 8765 не трогался, 8010 не остался.
