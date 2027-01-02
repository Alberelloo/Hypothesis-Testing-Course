# L02-02e — приёмка слоя оркестратором GLM 5.4: ПРИНЯТО (PASS, accepted/done)

**Дата:** 2027-01-02 · **Спека:** `specs/L02-02e.md` v1.5 (реализация), приёмка по v1.6
(исправлено умолчание v1.5 о `ported`; требования e/цели не менялись) · **Родитель:**
`specs/L02-02.md` v2.6 · **Основание:** правки заказчика `правки лекция.txt` строки 19–27
(5.5–5.7), 29 (5.9); решения ведущего; решения оркестратора v1.3 (changed=53), v1.4
(codeBlocks=20, slides_sha фактический), v1.5 (§6.3 — точечная адаптация стражей), v1.6
(ported 32/7). **База e:** `bf946f01` (принятый d), ветка `l02-02`, worktree
`.course-tools/work/l02-02`.
**Коммиты e:** `fcda2afc` (кодер: ноутбук, реестры, тесты/стражи, отчёт кодера) и `0a1403b1`
(тестер: `reports/tester-L02-02e.md` +220 и правки `tests/test_L02_02e.py`). **HEAD ветки =
`0a1403b1`.** **Вердикт: ПРИНЯТО (PASS), L02-02e — accepted/done.** L02-02 в целом in progress
(дальше f, затем z); main/Teacher/student/Lectoria не трогались; перенос/merge — только в z;
коммитов оркестратора нет.

## 1. Границы и коммиты

- `git diff --name-status bf946f01..fcda2afc` — ровно 21 разрешённый путь:
  * ноутбук лекции 02 (`M`);
  * `A reports/coder-L02-02e.md`;
  * `M tests/l0201_registry.json`, `M tests/p106_registry.json`;
  * точечно стражи по §6.3: `M tests/test_AI_core_untouched.py` (только len 127→125),
    `M tests/test_P1_05_lecture.py` (len 125 + упорядоченный id-список),
    `M tests/test_P1_07_lecture.py` (len 125 + id-список),
    `M tests/test_P1_06.py` (new-cell-aware формула для l02, суммы 347/1279, ported 33→32/8→7);
  * `M tests/test_L02_01a…h.py` (8 файлов) и `M tests/test_L02_02a…d.py` (4), `A tests/test_L02_02e.py`.
  `env/*`, `practice-kit`, `figures`, `assets`, `README.md`, `docs`, `STYLE-01.md`,
  `test_ENV40`, `test_P1_04_lecture`, `test_P1_09_tools`, другие лекции — не менялись
  (`git diff --name-only ... --` по этим путям пуст). Production-код/env не менялись.
- `git show --stat 0a1403b1`: ровно `reports/tester-L02-02e.md` (+220) и `tests/test_L02_02e.py`
  (+10/−1); `git diff --name-status 0a1403b1^..0a1403b1` — только эти два файла. **Production
  после `fcda2afc` не менялся**; тестер работал только с тестом/отчётом.
- Дифф тестера `tests/test_L02_02e.py`: (a) в `check_05` в `allowed` добавлены четыре файла,
  законно адаптированных по §6.3 (`test_P1_06.py`, `test_P1_05_lecture.py`,
  `test_P1_07_lecture.py`, `test_AI_core_untouched.py`) — без этого boundary-тест ложно падал
  на собственном разрешённом диффе (до правки тестер получил 53 passed/13 failed); (b) в
  `check_04` возвращена реальная DOM TOC-проверка: `#toc a` == ровно 25 пунктов §5 (TOC25),
  отсутствие 9 скрытых d-пунктов в `#toc`, соседство «Типы метрик» → «Матрица ошибок…»,
  отсутствие «Конец первой пары»; прочие проверки (13 боксов, overflow, MDE/PNG, тексты,
  negatives) сохранены. Ослабления production-проверок нет; это законное усиление тестовой
  обвязки. Тестер также независимо проверил, что после правки полный L02-контур — 66 passed.

## 2. Независимая проверка оркестратора

- **Целевой L02-контур** на HEAD `0a1403b1`:
  `pytest tests/test_L02_02e.py tests/test_L02_02d.py tests/test_L02_02c.py tests/test_L02_02b.py
  tests/test_L02_02a.py tests/test_L02_01a.py … tests/test_L02_01h.py -q` →
  **66 passed in 35.49s** (все 66 зелёные; 41 по a–h + 5×5 a–e).
- **Адаптированные стражи:** `pytest tests/test_P1_04_lecture.py tests/test_P1_05_lecture.py
  tests/test_P1_07_lecture.py -q` → **11 passed in 0.39s** (оркестратор, независимо).
  `pytest tests/test_P1_06.py -q -k ported_cells` → **1 passed, 33 deselected** (оркестратор).
- **Диффы `test_P1_06.py`, `test_P1_05_lecture.py`, `test_P1_07_lecture.py`,
  `test_AI_core_untouched.py`** просмотрены: изменения ровно по §6.3 + законная правка ported
  (см. §3); protected SHA [17]/[31]/[32], `P107_CELLS`/`P107_BASE`, `l0201_problems`, тексты
  проверок [17]/[32], циклы `(17,32)`, metadata[32] (`toc:false`), негативные детекторы не
  изменены. `test_P1_05/P1_07` используют эквивалентную §6.3 формулу: base ids без
  `b15-session-break`, `c39`, `c40`, `v3-02-sample-size`, затем `[:43] + ["mde-effect-takeaway"]
  + [43:]` → 125 id, new43 после c34; проверено — c34 idx42, new idx43.
- **Аудит ноутбука/реестров на `0a1403b1` (оркестратор, Python):**
  * cells **125** = 22 code + 103 markdown; slides **29**; порядок 41..49: `c33` [41], `c34`
    [42], `mde-effect-takeaway` [43] (markdown), `uTzY45NLdXCm` [44], `25FE4zGfdhzl` [45],
    `2GdBVwDU2DAP` [46] (code), `PPGmHecq2ujp` [47], `H3bKpU2gdh2H` [48], `ZM2mdk8vdkwn` [49];
  * удалены `c39`, `c40`, `v3-02-sample-size`; [68] `b15-session-break` отсутствует;
  * 9 `metadata.toc=false` на новых индексах `[32,34,36,51,58,68,75,86,91]` (id: l02-delta-method,
    pfZpt4kjjeJj, rfatG62ejbxw, OzbHpIzQUOvs, A-r6XjYfUTiB, JzbqcXGjUnYb, ctYfLI8rUO9H,
    qyv9t7hDUztC, b14-func-md); у survivor metadata по id сохранены (9 d-флагов сместились
    только индексами), new43 metadata `{id}`;
  * target-хеши (независимо пересчитаны по source): [35] `6Ef-yx3Tjbls` len **4717**, sha
    **`6845e74f13e8a2b63dd8b91806541385aa54eb14d1588c54f6186864726ef715`**, outputs 0;
    [40] `F5iuu1ofk41B` len **649**, sha **`9ccf9bf75bdcc6ebbbfd052f59eee511655ead3f4c3de5eb6f9a77ba71560ea0`**,
    outputs 0; [43] new len **214**, sha **`275ce3dec727d5542ea7e0700dd1ac69f70c7995f88e1b2dfa39aaf4bea14957`**,
    outputs 0; [45] `25FE4zGfdhzl` len **771**, sha **`7a10a5e82a1155b67c08ba231f8793fe12c173b3153b1998f023d2301b420e75`**,
    outputs 0; [46] `2GdBVwDU2DAP` len **77**, sha **`a0d9dd2134472113d8a730cabc807b90e5a593db27d32d7613016cc8c61e973c`**,
    outputs 1 (ровно display_data PNG), execution_count 7; [47] old PPG len **4899**, sha
    **`24e30f5e4cc8154336ba4aaffe3c60db0a1e622d75968422115322273a42eba0`**, outputs 0 (old-verbatim
    не изменён);
  * в source ноутбука отсутствуют `conversion_sample_size`, `sample_size_calculator`,
    `SAMPLE_SIZE_SUMMARY`, `115 520`, `57 760`, «Калькулятор для конверсии»,
    `0.16679780437430508`, `MDE ≈ 0.167` (проверено по всем source);
  * l0201: 125 cells; source sha изменён vs d по id у [35],[40],[45],[46] + new43; metadata_sha —
    только у new43; notebook_meta без изменений; `ported_outputs={}`; `l0201_problems==[]`
    (тесты/тестер); мутации ловятся;
  * p106: `changed` = **53**; независимо сверен полный список:
    `[1,10,12,13,16,17,18,19,21,22,23,30,32,35,37,38,40,42,43,45,46,47,56,57,64,65,70,73,74,78,79,81,82,84,85,88,89,90,91,95,96,98,99,100,102,105,107,109,111,113,118,119,122]`
    (список v1.3 + [46]); `after_cells=125`, `only_removed=49`, `before_cells=173`, slideshow
    64/0/19, vis_ids 9; new43 `before_sha256=None`, `changed=True`; [46] `changed=True`, sha
    target [46]; `reading`: `total_visible=1750`, `total_slides=502`; l02 `visible=125`,
    `slides=29`; `visible_sha256=fb861c86a92c9251b1b2872546e9ccf02025398ae4e241c88d2eb07ab0ea19c1`
    и `slides_sha256=f62e1925e95015106d7a5ad18ee6111c5a7d609581a09c9a9f1a21668b7c67b2` —
    фактические (slides_sha закономерно изменён vs d из-за сдвига числовых индексов в
    `slides[].cells`; 29 слайдов/заголовки те же); оба совпали с фактическим l02.json (тестер);
  * numcheck: 13 ключей, фактические значения — `OUs12ravYdAN ["150","90"]`,
    `oXITCJx9DuiD ["17","81","82"]`, `l02-sources` +`"12"`,`"17"` (24 значения), остальные как d;
    `PsZii5EdGQID` отсутствует (тестер/структурный аудит);
  * P1_06-совместимость: `sum(before_cells)=1625`, `sum(only_removed)=347`, `sum(after_cells)=1279`;
    l02 `new_l02=[('mde-effect-takeaway')]` (before None) → 173−49+1=125; порождённые записи
    l02 в портфеле см. §3.

## 3. Исправление спеки v1.6: `ported` 33→32 (archetype 8→7)

При аудите выявлено, что при удалении `c40` удалена не только код-ячейка калькулятора, но и
**ported-archetype-запись** в `tests/p106_registry.json` (`lecture:"02", old i:48, id:"c40",
kind:"archetype"`). Кодер `fcda2afc` закономерно обновил `REG["ported"]` (запись c40 удалена,
остальные l02-записи сдвинуты на новые индексы с сохранением `base_i`/id/kind) и
`tests/test_P1_06.py::test_p106_ported_cells`: `len(ported)` 33→**32**, color 25 без изменений,
archetype 8→**7**. Независимый аудит подтвердил: до e `ported` 33 (25 color + 8 archetype),
после e **32 (25 color + 7 archetype)**; различия множеств по (lecture, i, id, kind) —
только удаление c40 archetype и сдвиги i у остальных color-записей l02 (id/kind/base_i
сохранены); записи других лекций не менялись. Это не ослабление: счётчики остаются строгими
(32/25/7), проверки kinds/stream/text/png/noout по каждой записи сохранены.

**Действие оркестратора:** наша v1.5 в §6.3 ошибочно сказала «`test_p106_ported_cells` — не
менять/baseline»; это умолчание исправлено в **`specs/L02-02e.md` v1.6** (§5.2 и §6.3): правка
ported 33→32/8→7 и соответствующая запись реестра считаются разрешёнными и обязательными
следствиями удаления c40; требования/цели e, protected SHA, негативы не менялись. Косметическое
замечание: docstring `test_p106_ported_cells` всё ещё содержит старые «33 … 8 cv.archetypes»
(ассерты уже 32/7) — на проверки не влияет, не блокер; рекомендуется поправить при следующем
касании файла. Для f в v1.5 предусмотрено продолжение: удаление `b14-plot` (ported color) →
ported **31** (24 color + 7 archetype), `test_p106_ported_cells` 31/24/7.

## 4. Соответствие INV-L02-02E (сводка)

- **INV-L02-02E-01 — [40] 3 bullet без FPR: подтверждён.** Target len649 sha `9ccf9bf7…60ea0`;
  label первым абзацем; ровно 3 bullet в порядке Ошибка I рода → Ошибка II рода → Мощность
  теста; plain-абзац «Критическое значение — квантиль…» после списка, вне бокса; `FPR`/`A/A`/
  `A/B` отсутствуют; в DOM cell-40 один `.box[data-box=walkthrough]` label+`<ul>` 3 `<li>`,
  `p:not(.box-label)`=0, plain `<p>`=1 вне `.box`; metadata `{id}`, outputs `[]`.
- **INV-L02-02E-02 — split MDE/[35]/[46]: подтверждён.** new43 len214 sha `275ce3de…14957`,
  metadata `{id}`, outputs `[]`, не ATX, ровно на 43 после c34; [45] len771 sha `7a10a5e8…20e75`,
  начинается `**MDE (Minimum Detectable Effect)**`, старого verdict-абзаца нет; [35] len4717
  sha `6845e74f…ef715`, print-строка удалена, `return float(mde)` один, outputs `[]` (подпись
  легенды `MDE ≈ {mde:.3f}` — часть построения PNG, не печатный вывод); [46] len77 sha
  `a0d9dd21…1e973c`, source — одна строка присваивания `mde = calculate_and_plot_mde(n=1000,
  sigma=1.5, alpha=0.05, target_power=0.8)`, outputs — ровно один display_data (text/plain +
  image/png), побайтно равен display_data бывшей [45], stream/execute_result/0.167/0.16679
  отсутствуют; execution_count 7, metadata `{id}`; [47] old PPG sha `24e30f5e…eba0` не изменён.
- **INV-L02-02E-03 — удаление калькулятора/структура: подтверждён.** 125 cells (22 code +103 md),
  29 slides; `c39`/`c40`/`v3-02-sample-size` удалены; [42] c34 — единственный интерактив
  (`interact(` только [42], `.cell-interactive`=1), его outputs/widget-view равны базе; outputs
  остальных survivor равны базе, кроме [46]; id/type/metadata/execution_count survivor
  сохранены по id; 9 d-флагов на новых индексах §1/§2; [17]/[31]/[32] source равны базе; [68]
  отсутствует; 7 refs-якорей уникальны; в JSON/source нет calculator-строк; `STYLE-01` не
  переписывался; `ported` — см. §3.
- **INV-L02-02E-04 — реестры/numcheck: подтверждён.** l0201 125, source sha изменён только у
  [35],[40],[45],[46]+new43, metadata_sha только new43, meta/ported_outputs как d,
  `l0201_problems==[]`, мутации ловятся; p106 changed53 (список §5.2 + [46]), after125/
  only49/before173, new43 before None changed true, [46] changed true sha target, totals
  1750/502, l02 125/29, visible/slides sha фактические совпали с l02.json; numcheck 13
  значения §5.3; PsZii отсутствует; P1_05/P1_07/AI-core адаптированы по §6.3 (len/id 125,
  P107_CELLS/P107_BASE не менялись); P1_06 new-cell-aware формула 125=173−49+1, суммы
  347/1279, ported 32/25 color/7 archetype; P1_09/ENV40/env не менялись.
- **INV-L02-02E-05 — build/headless/границы: подтверждён.** build 24/502, env-check 24/24,
  l02.json 125/29/frames=0; headless 1258×802: `.cell` **122**, **13 боксов** в порядке
  `cell-19,23,40,43,57,65,74,82,85,90,96,100,111` (cell-40 label+UL3, `p:not(.box-label)`=0,
  plain критического значения 1 вне `.box`; cell-43 label+1 `<p>`; остальные 11 label+1 `<p>`);
  **20 `details.code-block`** (v1.4: c40 тоже был code-block; не 21), **34 `.katex-display`**,
  **5 таблиц**, **overflow ровно `[('cell-32',955,874),('cell-47',994,906)]`**, `.cell-interactive`=1
  (cell-42, widget-view 1), frames/ranges 0, kernel-URL 0, ошибок загрузки нет (favicon 404
  допустим); DOM TOC `#toc a` ровно **25** пунктов §5, после «Типы метрик» сразу «Матрица
  ошибок…», 9 скрытых d-пунктов в TOC отсутствуют (их контент/заголовки остаются в DOM);
  [43] текст «Чем больше эффект…» виден; [44] «MDE & sample size calculation»; [45] MDE-текст
  виден, не бокс; [46] 1 `<img>` PNG, код `mde = calculate…`, печатных MDE-выводов/0.167 нет;
  [47] old PPG виден, habr href присутствует; калькулятор/115 520/57 760/слово «Калькулятор
  для конверсии» в DOM отсутствуют; [17] target b виден; «Конец первой пары»/Futility/
  бесперспективность отсутствуют. `git diff --name-status bf946f01..0a1403b1` — только
  разрешённые файлы §1/§6.3 + `reports/tester-L02-02e.md` и `tests/test_L02_02e.py`; слой не
  влит; push нет.

## 5. Baseline и ограничения

- Тестер: **66 passed** L02-контур (36.18 с; после устранения дефектов тестовой обвязки; до
  правки — 53 passed/13 failed); P1_04/05/07_lecture — **11 passed**; вместе 77; P1-стражи
  (6 файлов) — **35 passed/1 failed** (`P1_07_teacher::test_i2_refs_table_and_headings_exist_and_unique_in_lecture`,
  baseline PF-00); P1_09_tools — **5 passed**; AI-core с `core.longpaths=true` — **16 passed/
  1 failed** (baseline `test_inv_1_core_bytes_equal_base`; без longpaths 12/5 — 4 ошибки длины
  пути среды); P1_06 fast — **12 passed/4 failed**, 18 deselected: baseline `cells_registry`
  (03), `reading_model` (l03), `p106_p105_refs`, `practices_untouched`; L02-проверки
  `cells_registry`/`ported`/`numcheck` проходят, `test_p106_ported_cells` зелёный (проверено
  оркестратором: 1 passed); Q17 target `cells_on_head_equal_q17_rev` — **1 passed**; ENV06 —
  12 passed/1 failed (baseline `ENV22_solution_head`); ENV40 зелёный; ENV01E — только давний F7
  `.github/workflows/publish_versions.yml`. Новых падений нет.
- Slow/fresh не запускались; Lectoria/Teacher/student не проверялись и не синхронизировались —
  z; push не выполнялся.
- **main HTC** на момент проверки — `94f257d0013bee37828fc8f3f86f583ec3094dd6` (PF-2-4; включает
  PF-2-1/2-2/2-3/P2-01), чист; `b9eccc08` — предок main; `git diff b9eccc08..main` по лекции 02,
  `tests/l0201_registry.json`, `tests/p106_registry.json`, `tests/test_L02_*` — пуст; ветка
  `l02-02` не влита в main; перенос/merge — только в z.

## 6. Состояние и база следующего слоя

- **L02-02e: accepted/done (PASS)**, коммиты `fcda2afc` (кодер) и `0a1403b1` (тестер: отчёт +
  правки `test_L02_02e.py`). **HEAD ветки `l02-02` = `0a1403b1`.** L02-02 in progress.
- **База L02-02f подтверждена: `0a1403b1`.** После `fcda2afc` production не менялся: между
  `fcda2afc` и `0a1403b1` — только `reports/tester-L02-02e.md` (A) и `tests/test_L02_02e.py`
  (M: allowed четырёх стражей + восстановленная DOM TOC-проверка). Ноутбук/env/реестры/
  production-код/PNG/остальные тесты не менялись. `specs/L02-02f.md` обновлена до **v1.5**:
  база `0a1403b1`, `BASE_F=0a1403b1`; f-требования не менялись (кроме унаследованного
  ported-уточнения e v1.6: после f ported 32→31, color25→24, archetype7).
- **L02-02f** — v1.5 ready (база `0a1403b1`): удалить b14-блок (6 id, e91–96); 119 cells/28
  slides/18 code/1 interact/12 боксов/19 codeBlocks/34 katex/5 таблиц/DOM116/TOC25; changed50/
  only_removed55/totals1744/501/l02 119/28; overflow `{cell-32 955/874; cell-47 994/906}`;
  ported31 (24 color+7 archetype); P1_05/P1_07/AI-core → len/id119; P1_06 formula/sums353/1273,
  reading380/501. **L02-02z** v1.0 ready (база — будущий принятый f). f/z не реализованы.
  План `specs/L02-02.md` v2.6; a–e accepted/done. main `94f257d0` — L02-файлы не затронуты;
  a–e не влиты; z — позже.

## 7. Итог

**L02-02e — ПРИНЯТО (PASS), accepted/done.** Оркестратор независимо прогнал L02-контур —
**66 passed in 35.49s**, P1_04/05/07_lecture — **11 passed**, ported-тест — **1 passed**;
подтвердил по диффу/аудиту все INV-L02-02E-01…05 и ключевые числа: 125 cells/29 slides/22 code/
1 interact/13 боксов/20 codeBlocks/34 katex/5 таблиц/DOM122/TOC25/overflow ровно `{cell-32
955/874; cell-47 994/906}`, changed53 (список + [46])/only_removed49/totals1750/502/l02 125/29/
numcheck13, visible_sha `fb861c86…19c1`, slides_sha `f62e1925…c67b2` фактический, 9 toc-флагов
`[32,34,36,51,58,68,75,86,91]`, ported32 (25 color+7 archetype). Тест-коммит `0a1403b1` менял
только отчёт тестера и `tests/test_L02_02e.py` (allowed для 4 стражей + DOM TOC-проверка);
production после `fcda2afc` не менялся. Спека e версионирована до **v1.6** (ратифицирована
закономерная адаптация `ported` 33→32/8→7 после удаления c40; косметический устаревший
docstring теста — не блокер). **База L02-02f — `0a1403b1`**; спека f v1.5 готова к передаче
в реализацию. Открытых блокирующих вопросов нет.
