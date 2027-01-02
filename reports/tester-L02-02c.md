# L02-02c — отчёт тестера

**Спека:** `specs/L02-02c.md` v1.2 (включая §0: direct-customer exception для [46], overflow-baseline
`{cell-32, cell-46}` = 955/874 и 994/906) · **Родитель:** `specs/L02-02.md` v1.8 · **База слоя:**
`ced33029` (принятый b); **ветка/worktree:** `l02-02`, `.course-tools/work/l02-02`; **проверяемый HEAD:**
`c644a8fa` (`L02-02c: возврат 23 markdown-ячеек (old 06d750a3; [10]/[46] curated), overflow-baseline
cell-46`). **Роль:** тестер-исполнитель; окончательный вердикт — за оркестратором GLM 5.4.

## 0. Сводка

**Все INV-L02-02C-01…05 подтверждены; дефектов реализации не найдено.** Целевой контур
`test_L02_02c + test_L02_02b + test_L02_02a + test_L02_01a…h.py` — **56 passed**; `P1_04/05/07_lecture`
— **11 passed**; P1-стражи (6 файлов) — 35 passed, 1 failed (baseline `P1_07_teacher::test_i2_refs_table…`);
AI-core с `core.longpaths=true` — **16 passed, 1 failed** (baseline `test_inv_1_core_bytes_equal_base`);
P1_06 fast — **12 passed, 4 failed** (baseline); Q17 target `test_q17_cells_on_head_equal_q17_rev` —
**1 passed**; ENV01E — только давний F7 workflow; `site/build_site.py` — rc 0 (**24 занятия, 502 слайда**);
`env/build.py --check` — **24 из 24 ok**.

Независимо установлено:
- восстановлены ровно **23 markdown-ячейки** по id из `06d750a3`; 21 — побайтно old verbatim; [10] —
  `лечения`→`воздействия` (1 замена), target sha `c4651963…48e3`, len 4379; [46] — удалена только
  внутренняя П1-отсылка (`ориентир (см. практику П1, позже в курсе). Насколько` → `ориентир. Насколько`),
  target sha `24e30f5e…eba0`, len 4899; все 23 sha/len совпали с таблицей §2 (см. §1);
- **10 kept-current** (`v3-02-ztest`, `v3-02-ttests`, `77q5NTfHezr2`, `v3-02-chi2`, `o4XW0S6Kf58G`,
  `9ts1c0vxgEpu`, `v3-02-mw`, `c77`, `HXdp-KImUzvw`, `v3-02-bootstrap`) source равны принятому b и
  отличаются от старых коротких версий; их боксы/длины не менялись; [17]/[68] и остальные 94 ячейки
  не тронуты;
- относительно `ced33029` source изменён ровно у 23 ячеек (индексы `[2,4,5,6,7,8,9,10,25,28,46,51,54,
  55,56,57,62,63,64,65,73,74,82]`); 127 cells, 29 slides, 23 code, 104 markdown, 2 `interact`
  [42]/[48], 6 refs-якорей, 14 боксов, 21 code-block, 34 katex, 5 таблиц, frames/ranges=0 сохранены;
  outputs/metadata/id/type/execution_count всех 127 ячеек равны базе c;
- protected [17]/[31]/[32]/[18]/[22]/[33]/[42]/[48]/[97] (`tags=["hide-input"]`) source/outputs равны
  базе c; [17] sha `e1b8f21f…a1de3`; [68] отсутствует; [31] sha `3ef0b6bf…0ba7`, [32] `9553a1f7…84ae`;
- `l0201_registry.json` — 127 cells; source sha изменены ровно у 23 восстановленных id; metadata sha и
  `notebook_meta_sha256` без изменений; `ported_outputs={}`; `l0201_problems(nb)==[]`; мутации ловятся;
- `p106_registry.json` l02: `changed` = **54** (`75→54`; 21 old-verbatim вернулись к `before_sha256`,
  [10] и [46] остаются changed=true): `[1,10,12,13,16,17,18,19,21,22,23,30,32,35,37,38,40,42,44,46,47,
  48,49,58,59,66,67,72,75,76,80,81,83,84,86,87,90,91,92,93,97,98,100,101,102,104,107,109,111,113,115,
  120,121,124]`; after 127/only_removed 46/before 173, slideshow 64/0/19, vis_ids/ids_after 127; totals
  **1752/502**, l02 **127/29**; `visible_sha256 = a363fd1b92f1ddfd33b79e983afeac5a8a4d4089805f65ec657eb61fc5db8299`
  совпал; `slides_sha256 = ce4115b4…6821` совпал и равен b;
- `numcheck_before["02"]` — **13 ключей** (11 после b + возвращены `OUs12ravYdAN`: `["90"]` и
  `PPGmHecq2ujp`: `["2.2","707816"]`); `PsZii5EdGQID` по-прежнему отсутствует; остальные 11 и значения
  не изменились; фактический пересчёт == registry == expected;
- build/env зелёные; `l02.json` 127 cells/29 slides, frames=0; TOC 34 (без «Конец первой пары», без NI;
  «Superiority Tests…» есть); независимый headless: `.cell` 124, 14 боксов в порядке b, 21 code-block,
  34 katex, **overflow ровно `{cell-32: 955/874, cell-46: 994/906}`** (точные замеры, 1258×802),
  5 таблиц, 2 interactive [42]/[48], frames/ranges=0, kernel-URL=0; восстановленные тексты видны,
  [46] habr-ссылка есть, П1/позже в курсе нет; kept-current — текущие боксы; дубли/Futility/«Конец
  первой пары» отсутствуют.

Тесты `test_L02_02c.py` написаны с учётом v1.2: требуют ровно два overflow с точными tuple; дополнений
тестера не потребовалось (в allowed уже включён `reports/tester-L02-02c.md`). Тесты/код/спека/реестры
тестером не правились; коммит — только этот отчёт.

## 1. Точные цели 23 ячеек (фактически проверено)

| id | новый idx | len | sha256 target | результат |
|---|---:|---:|---|---|
| `j6qO7TW6mdP_` | 2 | 464 | `f4961e4d…f40885` | old verbatim ✓ |
| `L1I-ZjVVpJYB` | 4 | 561 | `873525ef…db515a` | old verbatim ✓ |
| `uXne4pn7mQgA` | 5 | 740 | `39f01a79…3e1abb` | old verbatim ✓ |
| `uXne4pn7mQgA-2` | 6 | 882 | `cb5d28f8…ce5941` | old verbatim ✓ |
| `uXne4pn7mQgA-3` | 7 | 833 | `7478debb…68f89` | old verbatim ✓ |
| `c6` | 8 | 2139 | `334dc16d…52f6df` | old verbatim ✓ |
| `5RScBctTpGLQ` | 9 | 2637 | `a177ac76…a922ba` | old verbatim ✓ |
| `7F9zZYycm_wV` | 10 | 4379 | `c4651963…da48e3` | curated [10] ✓ |
| `OUs12ravYdAN` | 25 | 8795 | `b5a88cdd…8b5b7096` | old verbatim ✓ |
| `noTrRxbrvB5m` | 28 | 4560 | `6c143b4f…040567` | old verbatim ✓ |
| `PPGmHecq2ujp` | 46 | 4899 | `24e30f5e…2eba0` | curated [46] ✓ |
| `ZM2mdk8vdkwn` | 51 | 859 | `8f5f3196…3566bf` | old verbatim ✓ |
| `pirTWcjvYxbI` | 54 | 959 | `468b2337…95665` | old verbatim ✓ |
| `8Q3UXQ3dYxbI` | 55 | 1407 | `5d1273f5…5972b4` | old verbatim ✓ |
| `zwKFHQQhYxbI` | 56 | 1254 | `8e9cb2a4…ed6082` | old verbatim ✓ |
| `eVpXBJeJUTah` | 57 | 1489 | `0991e0d9…77c103` | old verbatim ✓ |
| `ufMjpO1KZzcX` | 62 | 672 | `c180f9ae…3b976bc` | old verbatim ✓ |
| `h9HGaM6VZ9IX` | 63 | 2636 | `b7a2ae73…332226` | old verbatim ✓ |
| `owmHK_duKiwG` | 64 | 2338 | `ab6be6eb…02300ca` | old verbatim ✓ |
| `64r9LoXmaoBf` | 65 | 1598 | `35e95283…96f21ada` | old verbatim ✓ |
| `FvaAS43xez2e` | 73 | 1199 | `afca4f06…ae9c14` | old verbatim ✓ |
| `o9S61L8YUv5X` | 74 | 794 | `3d11fbbc…9c9d3c06` | old verbatim ✓ |
| `oCHWuHYIUzqg` | 82 | 916 | `a10f2273…c0b35b` | old verbatim ✓ |

Полные sha — в `tests/test_L02_02c.py::TARGET` и `structure_audit.log`; сокращения выше только для
читаемости таблицы, сравнение шло по полным значениям. [10]: `воздействия` есть, `лечения`/`холестерин`/
`пациент`/`лекарств`/`болезн` отсутствуют. [46]: начинается «Для дизайна теста MDE и размер выборок
являются такими же важными параметрами…», habr href
`https://habr.com/ru/companies/lamoda/articles/707816/` присутствует, `П1`/`позже в курсе`/`занятие`/
`практику` отсутствуют; [46] не изменялся ради overflow (overflow — зарегистрированное исключение).

## 2. Команды, rc, время

Окружение: `C:\Users\Ivano\Desktop\Hypothesis-Testing-Course\.venv-tests\Scripts\python.exe`;
`TEMP=TMP=TMPDIR=<worktree>/site_out/L02-02c-tester/tmp`; AI-core — короткий basetemp + `core.longpaths`.
Логи: `site_out/L02-02c-tester/logs/`.

| Команда | rc | Факт |
|---|---:|---|
| `pytest tests/test_L02_02c.py tests/test_L02_02b.py tests/test_L02_02a.py tests/test_L02_01a.py … tests/test_L02_01h.py -q` | 0 | **56 passed**; 47.50 с (48.50 с wall) |
| `pytest tests/test_P1_04_lecture.py tests/test_P1_05_lecture.py tests/test_P1_07_lecture.py -q` | 0 | **11 passed**; 0.56 с |
| `pytest P1_04_lecture P1_05_lecture P1_05_teacher P1_07_lecture P1_07_teacher P1_09_tools -q` | 1 | **35 passed, 1 failed** `P1_07_teacher::test_i2_refs_table_and_headings_exist_and_unique_in_lecture`; 19.78 с |
| `pytest tests/test_AI_core_untouched.py -q --basetemp=\\?\...\bai` (`core.longpaths=true`) | 1 | **16 passed, 1 failed** `test_inv_1_core_bytes_equal_base`; 6.44 с |
| `pytest tests/test_P1_06.py -q -m "not slow and not aggregator"` | 1 | **12 passed, 4 failed**, 18 deselected: `test_p106_cells_registry`, `test_p106_reading_model_identical`, `test_p106_p105_refs`, `test_p106_practices_untouched`; 9.23 с |
| `pytest tests/test_Q17.py -q -k cells_on_head_equal_q17_rev` | 0 | **1 passed, 16 deselected**; 7.72 с |
| `pytest tests/test_ENV01.py -q -k diff_within_whitelist` | 1 | 1 failed, 22 deselected: только `.github/workflows/publish_versions.yml` (F7); 0.81 с |
| `python site/build_site.py` | 0 | 24 занятия, **502 слайда**; l02 127/29; 5.11 с |
| `python env/build.py --check` | 0 | «Итог: 24 из 24 ok»; 0.86 с |
| `headless_audit.py` | 0 | см. §3; 3.29 с |
| `structure_audit.py` | 0 | 23/23 target OK, changed 23, реестры/13 numcheck OK |

## 3. Инварианты и независимые доказательства

### INV-L02-02C-01 — точные 23 target и kept-current: подтверждён
Тест: `test_l02_02c_01_exact_23_targets_and_kept_current` (`tests/test_L02_02c.py:54–98`).
Независимо (`structure_audit.log`): для всех 23 id `source == expected` (21 old, [10]/[46] curated),
sha/len = таблица §2; все 23 markdown; metadata/outputs равны base c; kept-current 10 равны base c и
отличаются от `06d750a3`; остальные 94 source равны base c. Характерные old-фразы: «золотым ключом к
успеху», «Несмотря на то, что некоторые исследования 2000-х»/Wildberries, «+10±5М рублей»/«Процесс
формализации», «Критериев огромное множество», «50 на 50», «**Формулировки χ² критериев**»,
«**Критерий принятия решения**» [74]/[82]. [10]/[46] — см. §1.

### INV-L02-02C-02 — структура/неизменное: подтверждён
Тест: `test_l02_02c_02_structure_equal_base_c` (`tests/test_L02_02c.py:101–129`).
Независимо: 127 cells; id/order/type/metadata/outputs/execution_count всех 127 равны base c; source
изменён ровно у 23 (индексный список §0); 23 code, 104 markdown, interact [42]/[48]; [17]/[18]/[22]/
[31]/[32]/[33]/[42]/[48]/[97] source/outputs равны base c; [17] sha `e1b8f21f…a1de3`; [31]/[32] sha
прежние; [97] tags hide-input; [68] отсутствует; refs.toml lecture 02 (7 refs) заголовки уникальны;
14 боксов/21 code-block/34 katex/5 таблиц/2 interactive/frames-ranges=0/29 slides — как b; TOC 34.

### INV-L02-02C-03 — реестры/numcheck: подтверждён
Тест: `test_l02_02c_03_registries_and_numcheck` (`tests/test_L02_02c.py:132–209`).
Независимо: l0201 127 cells, source sha все фактические, изменены ровно 23 id; metadata sha/notebook
meta без изменений; `ported_outputs={}`; `l0201_problems(nb)==[]`; мутации source 23/metadata/удаление
ловятся. p106 changed **54**, равен списку §0; after 127/only 46/before 173/slideshow 64/0/19/vis_ids;
cells/ids_after 127; `changed == (sha != before_sha)`; 21 old-verbatim changed=false; [10]/[46]
changed=true; totals 1752/502; l02 127/29; visible sha `a363fd1b…8299` и slides sha `ce4115b4…6821`
совпали; numcheck фактический == registry == 13 ключей: 11 из b + `OUs12ravYdAN:["90"]`,
`PPGmHecq2ujp:["2.2","707816"]`; `PsZii5EdGQID` отсутствует; прочие значения не изменились.

### INV-L02-02C-04 — build/headless/overflow/TOC: подтверждён
Тест: `test_l02_02c_04_build_and_headless` (`tests/test_L02_02c.py:212–283`).
Build 24/502, env-check 24/24, `l02.json` 127/29 frames=0. TOC `env40.toc_entries(d,None)` — **34**,
без «Конец первой пары» и NI, с «Superiority Tests…». Headless (1258×802, свежий профиль):
- `.cell` = **124**; 14 боксов b-id (`cell-19,23,40,44,49,59,67,76,84,87,92,98,102,113`), label+1 `<p>`;
- **21** code-block, **34** `.katex-display`, **5** таблиц, 2 `.cell-interactive` ([42],[48]),
  widget-view [1,1], frames/ranges=0, kernel-URL=0, HTTP-ошибок кроме favicon 404 нет;
- **overflow ровно два, с точными замерами:** `[('cell-32', 955, 874), ('cell-46', 994, 906)]` —
  соответствует §0 v1.2 (direct-customer exception; [46] old target не менялся). Третьего элемента нет;
- восстановленные тексты видны: [2] «Сегодня мы поговорим…», «фундаменте любого серьезного продуктового
  развития и маркетинговых экспериментов», «золотым ключом к успеху»; [4] «Когда мы проводим
  тестирование какой-либо гипотезы»; [9] «Несмотря…2000-х», Wildberries; [10] «воздействия» без
  «лечения/холестерин/пациент/лекарств/болезн»; [25] «Сводная Таблица для Сравнения», без `• `/`<br>`;
  [28] «Процесс формализации» и `"+10±5М рублей"`; [46] «Для дизайна теста MDE…», ссылка href
  `https://habr.com/ru/companies/lamoda/articles/707816/` (видимый текст ссылки «тут», поэтому сам URL
  в innerText не обязан присутствовать), без `П1`/`позже в курсе`/`занятие`/`практику`; [51] «Критериев
  огромное множество»; [63] «50 на 50»; [73] «Формулировки χ² критериев» (без `**` в innerText);
  decision-тексты [74]/[82]; kept-current [59,67,76,84,87,92] содержат «Что показывает вывод» (текущие
  боксы), source kept 10 равен b; в body отсутствуют Futility/бесперспективность/дубль NI/«Конец
  первой пары»/«Вторая пара начинается»/Run before/Run All Above/SEED_B12A_02/b15-session-break;
  [17] S/NI/E и peeking/21.4%/Итоги/SEED_TASK видны; [97] code-block раскрывается (`def plot_effects`),
  [107] 2 `<img>`, [110] GIF с точным alt/width, [111] 1 `<img>`, [122] 4 `<details>`, [125] summary
  «Разбор».

### INV-L02-02C-05 — границы/отчёты: подтверждён
Тест: `test_l02_02c_05_boundaries_and_reports` (`tests/test_L02_02c.py:286–296`; `reports/tester-L02-02c.md`
уже был включён кодёром в allowed). Дифф `ced33029..c644a8fa` — ровно разрешённые пути: `lecture.ipynb`
лекции 02, `tests/l0201_registry.json`, `tests/p106_registry.json`, `tests/test_L02_01a…h.py`,
`tests/test_L02_02a.py`, `tests/test_L02_02b.py`, `tests/test_L02_02c.py`, `reports/coder-L02-02c.md`;
`env/*`, `practice-kit/*`, `figures/*`, `assets/*`, `README.md`, `docs`, `refs.toml`, P1-05/P1-07/AI-core/
P1-09/Q17/B12a/Q09/B15a, `test_ENV01.py` не менялись (ENV01 regex уже покрывал c); production-код/
outputs/PNG/interact не тронуты. Слой не влит в main/Teacher/student/Lectoria; push не выполнялся.

## 4. Математическая/смысловая сверка

Возвращены старые полные учебные тексты: «общие моменты» [2], «Идеальное тестирование» [4]–[9],
старая таблица дизайнов [25], процесс формализации [28], MDE-текст [46] (формула/списки/примеры,
внешняя habr-ссылка), старые определения/предпосылки/формулы статистических критериев [51,54–57,62–65,
73,74,82]. [10] — единственная медицинская метафора заменена на «воздействия», другие медицинские
слова отсутствуют. [46] сохраняет старую формулу N/условия/примеры, внутренняя П1-отсылка удалена,
внешний источник habr оставлен. 10 kept-current не откатаны к старым коротким версиям. Изменения
только текстовые (23 markdown); числа/выводы/графики/код не менялись, numcheck 13 согласован с
фактическим пересчётом. Замечаний к математике/смыслу нет.

## 5. Baseline vs new

Baseline-падения на main `b9eccc08`/PF-00 воспроизведены в том же worktree перед слоем c (см. логи
`site_out/L02-02b-tester/logs/baseline-*.log`): P1_07_teacher refs — 15 passed/1 failed (та же функция);
AI-core с `core.longpaths` — 16 passed/1 failed (`test_inv_1_core_bytes_equal_base`, 03/06/07 vs PIN;
без longpaths — 12/5, 4 из них RuntimeError длинного пути); P1_06 — 12 passed/4 failed (те же
`cells_registry`, `reading_model`, `p106_p105_refs`, `practices_untouched`); ENV06+ENV40 — 23 passed/1
failed (`ENV06::test_ENV22_solution_head`); Q-group — 207 passed/14 failed на HEAD и 204/17 в длинном
baseline (те же 14 + 3 RuntimeError/subprocess длинного пути: Q17 boundaries, Q09, B15a). В c текущие
результаты: P1-стражи 35/1, AI-core 16/1, P1_06 12/4, Q17 target 1 passed; новых падений нет; ENV01E —
только F7 workflow. Код/выводы/тесты P1/AI/Q17 в c не менялись, поэтому baseline-статус сохраняется.

## 6. Замечания / ограничения

1. **Overflow** — ровно `{cell-32: 955/874, cell-46: 994/906}` при 1258×802; это зарегистрированное
   §0 v1.2 исключение (old [46], sha `24e30f5e…eba0`, не сокращался); третьего overflow нет. Тесты
   a–h/02a/02b/02c обновлены на точное множество и точные замеры, без ослабления.
2. **[46] habr:** DOM-ссылка присутствует (href в `links46`), её видимый текст — «тут», поэтому поиск
   URL в `innerText` даёт false; это не дефект. `П1`/`позже в курсе`/`занятие`/`практику` в [46] нет.
3. **main ушёл:** на момент проверки main HTC = **`b1edab53`** (PF-2-1/2-2/2-3 и P2-01: practice-kit,
   specs, PF-тесты; 61 файл в дельте `b9eccc08..main`), тогда как проверенный HEAD ветки — `c644a8fa` от
   `ced33029`; `main` не предок ветки. В дельте нет файлов лекции 02/`tests/test_L02*`/`l0201`/`p106`/
   `test_Q17`/`test_AI_core_untouched`. Перед вливанием нужен перенос и повтор затронутых проверок;
   возможны пересечения docs/backlog.
4. **Ограничения:** slow/fresh-ноутбук не запускались (спека c не требует); Lectoria/Teacher/student
   не проверялись и не синхронизировались — это L02-02z; push не выполнялся. `IMPROVEMENT-BACKLOG.md`
   (M), `specs/L02-02*.md`, `reports/orchestrator-L02-02*.md` — чужие/оркестраторские, не коммитятся.
5. **Рекомендация:** по L02-02c — принять (все INV подтверждены, новых падений нет; overflow — по
   решению v1.2); окончательное решение и вопрос переноса на актуальный main — за оркестратором
   GLM 5.4.
