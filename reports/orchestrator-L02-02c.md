# L02-02c — приёмка слоя оркестратором GLM 5.4

**Дата:** 2027-01-02 · **Спека:** `specs/L02-02c.md` v1.2 (включая §0: direct-customer exception
для [46], overflow-baseline ровно `{cell-32, cell-46}` = 955/874 и 994/906) · **Родитель:**
`specs/L02-02.md` v2.0 · **Основание:** правки заказчика `правки лекция.txt` строки 4 (1.3), 8
(2.1), 12–13 (4.1–4.2), 15 (5.1), 28 (5.8), 30 (5.10); решения ведущего 2027-01-02; решение по
блокеру overflow 2027-01-02. **База слоя:** `ced33029` (принятый b), ветка `l02-02`, worktree
`.course-tools/work/l02-02`. **Проверяемые коммиты:** `c644a8fa` (кодер: 23 восстановленных
markdown-источника, тесты, реестры, отчёт кодера; включает overflow-baseline cell-46),
`a2a05c66` (тестер: **только** `reports/tester-L02-02c.md`, +213 строк; production/тесты/реестры
не менялись). **Вердикт: ПРИНЯТО (PASS), слой L02-02c — accepted/done.** L02-02 в целом in
progress (d/e/f/z впереди); main/Teacher/student/Lectoria не трогались; перенос/merge — только в z;
коммитов оркестратора нет.

## 1. Что проверено самостоятельно

1. Прочитаны `reports/coder-L02-02c.md`, `reports/tester-L02-02c.md` (213 строк). `git show --stat
   a2a05c66` — только `reports/tester-L02-02c.md` (+213); `git diff --name-status a2a05c66^..a2a05c66`
   — ровно один A-путь. Тестер ничего не правил в тестах/коде/спеке/реестрах; `tests/test_L02_02c.py`
   уже включал `reports/tester-L02-02c.md` в allowed.
2. Дифф `ced33029..c644a8fa` — 15 разрешённых путей: ноутбук лекции 02, `reports/coder-L02-02c.md`,
   `tests/l0201_registry.json`, `tests/p106_registry.json`, `tests/test_L02_01a…h.py`,
   `tests/test_L02_02a.py`, `tests/test_L02_02b.py`, новый `tests/test_L02_02c.py`. `env/*`,
   `ENV40`, `practice-kit/*`, `figures/*`, `assets/*`, README/docs, refs.toml, P1-05/P1-07/AI-core/
   P1-09/Q17/B12a/Q09/B15a, `test_ENV01.py` не менялись. Слой не влит в main/Teacher/student/
   Lectoria; push не выполнялся.
3. Независимый аудит относительно принятого b (`ced33029`): **127 cells** (без изменений);
   `source` изменён ровно у **23** markdown-ячеек, индексы
   `[2,4,5,6,7,8,9,10,25,28,46,51,54,55,56,57,62,63,64,65,73,74,82]`; **non-source изменений 0**
   (id/type/metadata/outputs/execution_count всех 127 равны базе); 23 code, 2 `interact`
   ([42] c34, [48] c40 сохранены), 29 slides, 14 боксов, 21 codeBlock, 34 katex, 5 таблиц,
   frames/ranges=0.
4. Точные цели независимо: **[10] `7F9zZYycm_wV`** — len **4379**, sha256
   **`c46519630230f5c509a3c5b44a635d779614116605b5a73da4ebb1a1ffda48e3`**; `воздействия` есть,
   `лечения`/`холестерин` отсутствуют. **[46] `PPGmHecq2ujp`** — len **4899**, sha256
   **`24e30f5e4cc8154336ba4aaffe3c60db0a1e622d75968422115322273a42eba0`**; `habr`/`707816`
   присутствуют, `П1`/`позже в курсе`/`занятие`/`практику` отсутствуют. Тестер подтвердил все
   23 target sha/len из таблицы §2 c (21 old verbatim + curated [10]/[46]); kept-current 10
   (`v3-02-ztest`, `v3-02-ttests`, `77q5NTfHezr2`, `v3-02-chi2`, `o4XW0S6Kf58G`, `9ts1c0vxgEpu`,
   `v3-02-mw`, `c77`, `HXdp-KImUzvw`, `v3-02-bootstrap`) равны b и не откатаны к старым коротким
   версиям; [17]/[68]/[31]/[32]/[18]/[22]/[33]/[42]/[48]/[97] не тронуты.
5. Реестры независимо: `tests/l0201_registry.json` — **127 cells**; source sha фактические
   (относительно b изменены ровно 23 id); metadata sha/notebook_meta без изменений;
   `ported_outputs={}`. `tests/p106_registry.json` l02: **changed = 54** (75→54; 21 old-verbatim
   вернулись к `before_sha256`, [10] и [46] остались changed=true; список совпал с §3.2 c);
   `after_cells=127`, `only_removed=46`, `before_cells=173`; `slideshow 64/0/19`, `vis_ids`/
   `ids_after` 127; totals **1752/502**, l02 **127/29**; `visible_sha256`
   `a363fd1b92f1ddfd33b79e983afeac5a8a4d4089805f65ec657eb61fc5db8299` и `slides_sha256`
   `ce4115b4…6821` (равен b) совпали. `numcheck_before["02"]` — **13 ключей**: 11 из b +
   возвращены `OUs12ravYdAN ["90"]` и `PPGmHecq2ujp ["2.2","707816"]`; `PsZii5EdGQID`
   отсутствует; остальные значения не менялись; фактический пересчёт == registry.
6. Самостоятельно запущено: `pytest tests/test_L02_02c.py tests/test_L02_02b.py
   tests/test_L02_02a.py tests/test_L02_01a.py … tests/test_L02_01h.py -q` → **56 passed in
   45.70s** (41 старых + 5 02a + 5 02b + 5 02c). Тестером зафиксировано: P1_04/05/07_lecture —
   **11 passed** (L02+P1 = 67); P1-стражи (6 файлов) — **35 passed/1 failed**
   (`P1_07_teacher::test_i2_refs_table…` — baseline PF-00); AI-core с `core.longpaths` —
   **16 passed/1 failed** (`test_inv_1_core_bytes_equal_base` — baseline); P1_06 fast —
   **12 passed/4 failed** (baseline: cells_registry 03, reading_model l03, p106_p105_refs,
   practices_untouched); Q17 target `cells_on_head_equal_q17_rev` — **1 passed**; ENV01E —
   только давний F7 workflow; build rc0 **24/502**; env-check **24/24**. Новых L02-падений нет.
7. **[46] и overflow — по решению ведущего v1.2:** [46] остаётся old-verbatim (sha `24e30f5e…eba0`,
   len4899) с длинной display-формулой; headless 1258×802 даёт ровно
   **`[('cell-32', 955, 874), ('cell-46', 994, 906)]`** — два зарегистрированных overflow-baseline
   (cell-32 защищённый; cell-46 — old-verbatim [46], direct-customer exception, приоритет прямого
   требования заказчика 5.8 над STYLE-01 ST-12). Третьего элемента нет; тесты a–h/02a/02b/02c
   требуют точный список и точные замеры (не contains/≥1). Текст [46] не сокращался/не
   переформатировался ради устранения overflow. Прежняя неточность спеки c «overflow только
   cell-32» исправлена в v1.2; coder's report c в раннем блоке содержит устаревшую фразу «overflow
   только cell-32», но в конце отчёта добавлены раздел решения v1.2 и финальные результаты;
   фактические код/тесты/замеры — ровно два элемента (проверено тестером и тестом c).
8. Headless (тестер, подтверждено тестом c): `.cell` **124**; **14 боксов** в порядке b
   (`cell-19,23,40,44,49,59,67,76,84,87,92,98,102,113`), label+1 `<p>`; 21 codeBlock; 34 katex;
   5 таблиц; 2 `.cell-interactive` [42]/[48]; frames/ranges=0; kernel-URL=0; TOC **34** (без
   «Конец первой пары»/NI, с «Superiority Tests…»); восстановленные тексты видны (в т. ч. [2],
   [4], [9], [10] `воздействия`, [25] старая таблица без `•`/`<br>`, [28] `+10±5М рублей`, [46]
   habr-ссылка href, без П1; [51], [63], [73], [74]/[82]); kept-current — текущие боксы; старые
   сокращения/медицина/внутренние ссылки не вернулись; [17] S/NI/E и SEED_TASK/peeking/Итоги
   видны; [97] hide-input/peeking outputs на месте. `LECTORIA`/Teacher/student не проверялись —
   это z.

## 2. INV-L02-02C-01…05 — подтверждение

| INV | Вердикт | Доказательство |
|---|---|---|
| **INV-L02-02C-01** 23 target + kept-current | **подтверждён** | `test_l02_02c_01_exact_23_targets_and_kept_current`: 23 id source == old 06d750a3 (21 verbatim) / curated [10]/[46]; sha/len совпали; kept-current 10 == b и ≠ old short; остальные 94 == b; независимый пересчёт [10]/[46]. |
| **INV-L02-02C-02** структура/неизменное | **подтверждён** | `test_l02_02c_02_structure_equal_base_c`: 127 cells; id/order/type/metadata/outputs/execution_count = b (c-база) у всех; source изменён ровно у 23; [17]/[18]/[22]/[31]/[32]/[33]/[42]/[48]/[97] равны b; [68] отсутствует; 23 code, 2 interact, 29 slides, 14 боксов, 21 codeBlock, 34 katex, 5 таблиц; TOC 34; независимый аудит: non-source изменений 0. |
| **INV-L02-02C-03** реестры/numcheck | **подтверждён** | `test_l02_02c_03_registries_and_numcheck`: l0201 127, source sha изменены ровно у 23 id, metadata sha/notebook meta без изменений, `ported_outputs={}`, `l0201_problems==[]`, мутации; p106 changed 54, 127/46/173, slideshow/vis_ids, totals 1752/502, l02 127/29, visible/slides sha; numcheck == actual == 13 ключей (OUs `["90"]`, PPG `["2.2","707816"]` возвращены; PsZii отсутствует). |
| **INV-L02-02C-04** build/headless/overflow/TOC | **подтверждён** | `test_l02_02c_04_build_and_headless`: build 24/502, env 24/24; l02.json 127/29; TOC 34; DOM 124; 14 боксов b-id; 21 codeBlock; 34 katex; 5 таблиц; 2 интерактива; overflow ровно `{cell-32: 955/874; cell-46: 994/906}` (direct-customer exception); восстановленные тексты/kept-current/отсутствие старого контента; [46] habr href есть, П1/практику нет. |
| **INV-L02-02C-05** границы/отчёты | **подтверждён** | `test_l02_02c_05_boundaries_and_reports`: дифф `ced33029..c644a8fa` — только разрешённые 15 путей; env/practice-kit/figures/assets/README/docs/refs/P1/AI-core не менялись; тест-коммит `a2a05c66` — только `reports/tester-L02-02c.md`; production не менялся; commit `L02-02c:`; не влит в main/Teacher/student/Lectoria; push нет. |

**Замечания/ограничения:** (1) overflow — зарегистрированное исключение v1.2, не дефект;
(2) [46] habr URL — в href, видимый текст «тут», поэтому поиск URL в innerText не обязателен;
(3) main HTC на момент проверки тестера/приёмки — `b1edab53` (PF-2-1/2-2/2-3/P2-01); `b9eccc08` —
предок main; `git diff b9eccc08..main` по лекции 02/l0201/p106/tests_L02/test_Q17/
test_AI_core_untouched — пуст; L02-файлы не затронуты; a/b/c в main не влиты — только в ветке;
(4) slow/fresh не запускались; Lectoria/Teacher/student — z; push не выполнялся; baseline
P1_07_teacher/AI-core/P1_06/ENV06/Q — известные main b9/PF-00, воспроизведены тестером.

## 3. Состояние и база следующего слоя

- **L02-02c: accepted/done (PASS)**, коммиты `c644a8fa` (кодер), `a2a05c66` (тестер — только
  отчёт). **HEAD ветки `l02-02` = `a2a05c66`.** L02-02 в целом in progress.
- **База L02-02d подтверждена: `a2a05c66`.** Между `c644a8fa` и `a2a05c66` — только
  `reports/tester-L02-02c.md` (+213); production/ноутбук/реестры/тесты/код не менялись. Между
  `ced33029` и `c644a8fa` — 15 разрешённых путей c. `specs/L02-02d.md` обновлена до **v1.2**:
  `BASE_D = a2a05c66`, примечание о тест-коммите, overflow-baseline c/d ровно
  `{cell-32 955/874; cell-46 994/906}`; требования d не менялись.
- **L02-02d** — v1.2 ready (база `a2a05c66`); **L02-02e** v1.1 ready (база — будущий принятый d;
  overflow `{cell-32, cell-47}`); **L02-02f** v1.1 ready (baseline `{cell-32, cell-47}`); **L02-02z**
  v1.0 ready (после f). План `specs/L02-02.md` v2.0; a/b/c accepted/done, d/e/f/z не реализованы.
- main HTC `b1edab53` (на момент приёмки; тестер фиксировал тот же) — L02-файлы не затронуты;
  main чист; a/b/c не влиты; перенос/merge — z.

## 4. Итог

**L02-02c — ПРИНЯТО (PASS), accepted/done.** Все INV-L02-02C-01…05 подтверждены отчётами,
диффом и независимым аудитом; самостоятельный целевой прогон **56 passed**. В ноутбуке 02
восстановлены ровно 23 markdown-ячейки из 06d750a3 (21 verbatim; [10] `лечения`→`воздействия`,
[46] old с habr 707816 без внутренней П1); 10 kept-current сохранены как более полные; остальные
127 cells/metadata/outputs/execution_count не менялись; 127 cells/29 slides/23 code/2 интерактива/
14 боксов/21 codeBlock/34 katex/5 таблиц; TOC 34; overflow ровно `{cell-32: 955/874; cell-46:
994/906}` — direct-customer exception; l0201 127, p106 changed 54/counts 127/46/173/totals
1752/502/l02 127/29, numcheck 13; тесты 56 passed; тест-коммит — только отчёт тестера.
**База L02-02d — `a2a05c66`**; спека d v1.2 готова к передаче в реализацию. Открытых вопросов нет.
