# L02-02f — отчёт тестера

**Спека:** `specs/L02-02f.md` v1.7 · **Родитель:** `specs/L02-02.md` v2.8 · **База слоя:** `0a1403b1`
(принятый e) · **ветка/worktree:** `l02-02`, `.course-tools/work/l02-02`; **проверяемый HEAD:**
`a5e0209c` (`L02-02f: удаление b14-блока, реестры 119/changed 50 и адаптация стражей`).
**Роль:** тестер-исполнитель; окончательный вердикт — за оркестратором GLM 5.4.

## 0. Сводка

**Все INV-L02-02F-01…05 по production-содержимому подтверждены; дефектов ноутбука/реестров/сборки
не найдено.** В первой проверке HEAD `a5e0209c` обнаружено новое падение вне baseline:
`ENV06::test_ENV16_groups_consistent` — `assert 53 == 54` (жёстко зашитый агрегат общего числа групп
чтения): удаление b14-блока (четыре подряд code-ячейки составляли одну группу) закономерно дало
54→53 групп и 120→117 ячеек. **Доработка v1.8 (HEAD `295ba7b6`) это устранила:** изменены только
`tests/test_ENV06.py` (`total_groups 54→53`, `total_cells 120→117`, комментарий) и
`reports/coder-L02-02f.md`; на `295ba7b6` ENV06+ENV40 — **23 passed / 1 failed** (только baseline
`ENV22_solution_head`), L02-контур — **71 passed** (после добавления `tests/test_ENV06.py` в allowed
`test_L02_02f.py`, см. §6). Итог: открытых вопросов по f нет.

**Тестовая обвязка f также требовала правок (сделаны тестером):**
1. 14 boundary-тестов падали на чистом HEAD: `check_05` в `tests/test_L02_02f.py` не включал
   `reports/coder-L02-02f.md` (и `reports/tester-L02-02f.md`), хотя §1/§6 разрешают оба отчёта.
   До правки — `57 passed, 14 failed`; после — **71 passed**.
2. `tests/test_L02_02f.py` был почти копией e-теста: функции назывались `test_l02_02e_*`, docstring
   ссылался на e, отсутствовали явные f-проверки отсутствия b14-текстов/имён/чисел и присутствия
   `[100]–[103]→[91–94]`. Тестер переименовал функции в `test_l02_02f_*`, обновил docstring, добавил
   проверки на отсутствие `### Функция…`, `EffectResult`, `compare_groups`, `plot_effects`, `ab_log`,
   `ab_results`, `ab_table`, `B14 сверка…`, `217.08`, `92.70`, `72.17`, `362.00`, `68.74`, `357.11`,
   `0.0045` (в JSON ноутбука/коде и DOM), проверил id/непустоту `[91–94]`, наличие
   `HistoricalSimulationScenario`/`plot_pvalue_cdf`; `allowed` дополнен отчётами f. Все production-
   проверки сохранены; правки только в `tests/test_L02_02f.py` (коммит тестера `L02-02f:`).

**Итоговые результаты (HEAD `a5e0209c`, после правок тестера):**
- `test_L02_02f + 02e + 02d + 02c + 02b + 02a + test_L02_01a…h` — **71 passed** (39.99 с; 40.57 с wall).
- `P1_04/05/07_lecture` — **11 passed**; L02+P1 = **82**.
- P1-стражи (6 файлов) — **35 passed, 1 failed** (baseline `P1_07_teacher::test_i2_refs_table…`);
  `P1_09_tools` — **5 passed**.
- AI-core с `core.longpaths=true` — **16 passed, 1 failed** (baseline `test_inv_1_core_bytes_equal_base`).
- P1_06 fast — **12 passed, 4 failed**, 18 deselected (baseline имена; L02-адаптации по §6.3 работают:
  new-cell-aware 119=173−55+1, суммы 353/1273, `ported` 31=24+7; `test_p106_ported_cells` зелёный).
- Q17 target — **1 passed**.
- ENV06+ENV40 (HEAD `295ba7b6`, v1.8) — **23 passed, 1 failed** (только baseline `test_ENV22_solution_head`);
  первая проверка `a5e0209c` давала ENV06 11 passed/2 failed из-за необновлённого `ENV16_groups_consistent`
  (53 == 54), устранено в v1.8. ENV01E — только давний F7 `.github/workflows/publish_versions.yml`.
- `site/build_site.py` — rc 0 (**24 занятия, 501 слайд**); `env/build.py --check` — **24 из 24 ok**.

**Независимо установлено:**
- удалены целиком ровно 6 id: `b14-func-md`, `b14-func`, `b14-demo`, `b14-check`, `b14-plot`,
  `b14-demo-md`; новых id нет; порядок survivor совпадает с e; **119 cells** (18 code + 101 markdown),
  **28 slides**, `interact(` ровно `[42]` (`c34`), 8 `toc:false` на новых индексах
  `[32,34,36,51,58,68,75,86]`; source/metadata/outputs/execution_count/type всех survivor **по id**
  равны e; `[17]`/`[31]`/`[32]`/`[42]`/`[43]`/`[45]`/`[46]`/`[47]` не изменились; `[68]` отсутствует;
- `[100]–[103]` базы b9 → f91–94: `UgEBVPWRdk0F` (markdown, `### Проверка корректности критерия`),
  `4qCsn_nmdoaq` (markdown), `ccHNAKI-eeR2` (code, 4664 символа, outputs 2: stream+PNG),
  `ez5ppyVNwQRD` (markdown-бокс); их source/metadata/outputs/execution_count равны e; все code-ячейки
  компилируются; имена b14 (`EffectResult`, `compare_groups`, `plot_effects`, `ab_log`, `ab_results`,
  `ab_table`, `lecture_bootstrap`) отсутствуют в коде survivor; `HistoricalSimulationScenario` и
  `plot_pvalue_cdf` присутствуют; [93] `ccHN…` — тот же код A/A-B-симуляции, outputs сохранены;
- в ноутбуке/коде/DOM отсутствуют b14-контент и выводы: `### Функция: сравнение двух групп по своему
  логу`, `class EffectResult`, `def compare_groups`, `def plot_effects`, `ab_log`, `ab_results`,
  `ab_table`, `B14 сверка с лекцией: OK`, `B14 сверка`, `217.08`, `92.70`, `72.17`, `362.00`, `68.74`,
  `357.11`, `0.0045`; также нет калькулятора/`115 520`/`57 760`/`0.16679780437430508`/`MDE ≈ 0.167`;
- `[42–49]` id: `c34`, `mde-effect-takeaway`, `uTzY45NLdXCm`, `25FE4zGfdhzl`, `2GdBVwDU2DAP`,
  `PPGmHecq2ujp`, `H3bKpU2gdh2H`, `ZM2mdk8vdkwn`; MDE-новая 43, PNG-only [46] (1 display_data PNG,
  execution_count 7), old PPG [47], H3b [48], ZM2 [49] на месте; [48]/[49]/[91–94] сохранены;
- `l0201_registry.json` — **119 cells**; survivor id/type/source/metadata sha совпадают с e (и с
  текущим ноутбуком), `notebook_meta_sha256` без изменений, `ported_outputs={}`; удалённых b14-id нет;
  `l0201_problems(nb)==[]`; мутации ловятся;
- `p106_registry.json`: `changed` = **50** (список §5.2, включая [46] `2GdB…`); `after_cells=119`,
  `only_removed=55`, `before_cells=173`, slideshow 64/0/19, vis_ids 9, `ids_after`/`cells` 119;
  new43 `{before_sha256:None, changed:True, sha256:TNEW}`; [46] `changed=true`; b14-id отсутствуют;
  reading totals **1744/501**, l02 **119/28**; `visible_sha256 = 50e67fe64da385681fc976f33cf6402d8090de23d67cb2305f4b43dbcda64f35`
  и `slides_sha256 = 9f3943754b789689021bfff64a23246d50e101baa5de8c6ed906c7219a462588` — фактические,
  совпали с `l02.json` и изменились относительно e; `ported` — **31** (24 color + 7 archetype); запись
  `b14-plot` лекции 02 удалена (в ported остаётся одноимённая запись лекции 05 — не L02, не трогать);
- `numcheck_before["02"]` — **13 ключей**, фактические == registry == e: `OUs12ravYdAN ["150","90"]`,
  `oXITCJx9DuiD ["17","81","82"]`, `l02-sources` с `"12"`,`"17"`, прочие как e; `PsZii5EdGQID`
  отсутствует;
- сборка: `l02.json` 119 cells, 28 slides, frames=0, 8 `toc:false`; headless (1258×802):
  `.cell` = **119** (= JSON 119), **12 боксов** в порядке
  `cell-19, cell-23, cell-40, cell-43, cell-57, cell-65, cell-74, cell-82, cell-85, cell-90, cell-94, cell-105`;
  cell-40 — label + `<ul>` 3 `<li>`, содержательных `<p>` внутри `.box` = 0, plain `<p>` критического
  значения = 1 вне `.box`; cell-43 и cell-94 — label+1 `<p>`; остальные 9 — label+1 `<p>`;
  **18** `details.code-block`, **34** `.katex-display`, **5** таблиц, **overflow ровно
  `[('cell-32',955,874), ('cell-47',994,906)]`**, `.cell-interactive`=**1** (cell-42, widget-view 1),
  frames/ranges=0, kernel-URL=0, ошибок загрузки нет (favicon 404 допустим);
- DOM TOC `#toc a` — ровно **25** пунктов §5 d/e; после «Типы метрик» сразу «Матрица ошибок…»;
  9 скрытых пунктов (включая удалённый «Функция…») в TOC отсутствуют; в body/DOM нет b14-имён/чисел/
  заголовка/PNG; видны `[91]` «Проверка корректности критерия», `[92]` вводный текст, `[93]` код
  `HistoricalSimulationScenario`/`plot_pvalue_cdf`, `[94]` бокс, `[95]` «Основные проблемы тестов»,
  `[99]` peeking-код; `[43]` MDE-бокс, `[45]` MDE-текст, `[46]` 1 PNG, `[47]` PPG old; `[17]` target b,
  `[32]` target d; «Конец первой пары»/Futility отсутствуют.

## 1. Команды, rc, время

Окружение: `C:\Users\Ivano\Desktop\Hypothesis-Testing-Course\.venv-tests\Scripts\python.exe`;
`TEMP=TMP=TMPDIR=<worktree>/site_out/L02-02f-tester/tmp`; AI-core — короткий basetemp + `core.longpaths`.
Логи: `site_out/L02-02f-tester/logs/`.

| Команда | rc | Факт |
|---|---:|---|
| полный L02-контур `02f + 02e + 02d + 02c + 02b + 02a + 01a…h` (до правки теста) | 1 | **57 passed, 14 failed** — все 14 `test_*_05_boundaries` из-за отсутствия `reports/coder-L02-02f.md` в allowed; 39.91 с |
| `pytest tests/test_L02_02f.py -q` (после правки) | 0 | **5 passed**; 7.43 с |
| полный L02-контур после правки | 0 | **71 passed**; 39.99 с (40.57 с wall) |
| `pytest tests/test_P1_04_lecture.py tests/test_P1_05_lecture.py tests/test_P1_07_lecture.py -q` | 0 | **11 passed**; 0.40 с |
| `pytest P1_04_lecture P1_05_lecture P1_05_teacher P1_07_lecture P1_07_teacher P1_09_tools -q` | 1 | **35 passed, 1 failed** `P1_07_teacher::test_i2_refs_table…`; 15.71 с |
| `pytest tests/test_P1_09_tools.py -q` | 0 | **5 passed**; 5.67 с |
| `pytest tests/test_AI_core_untouched.py -q --basetemp=\\?\...\bai` (`core.longpaths=true`) | 1 | **16 passed, 1 failed** `test_inv_1_core_bytes_equal_base`; 4.60 с |
| `pytest tests/test_P1_06.py -q -m "not slow and not aggregator"` | 1 | **12 passed, 4 failed**, 18 deselected: `cells_registry` (03), `reading_model` (l03), `p106_p105_refs`, `practices_untouched`; 7.74 с |
| `pytest tests/test_Q17.py -q -k cells_on_head_equal_q17_rev` | 0 | **1 passed, 16 deselected**; 6.25 с |
| `pytest tests/test_ENV06.py -q` (HEAD `a5e0209c`, до v1.8) | 1 | **11 passed, 2 failed**: `test_ENV16_groups_consistent` (53 == 54 — новое), `test_ENV22_solution_head` (baseline); 5.24 с |
| `pytest tests/test_ENV06.py tests/test_ENV40.py -q` (HEAD `295ba7b6`, v1.8) | 1 | **23 passed, 1 failed** — только baseline `test_ENV22_solution_head`; 45.06 с (45.72 с wall) |
| полный L02-контур после v1.8 и добавления `test_ENV06.py` в allowed | 0 | **71 passed**; 40.47 с (41.06 с wall) |
| `pytest tests/test_ENV01.py -q -k diff_within_whitelist` | 1 | 1 failed, 22 deselected: только `.github/workflows/publish_versions.yml` (F7); 0.94 с |
| `python site/build_site.py` | 0 | 24 занятия, **501 слайд**; l02 119/28; 4.21 с |
| `python env/build.py --check` | 0 | «Итог: 24 из 24 ok»; 0.87 с |
| `headless_audit.py` | 0 | DOM119/12 боксов/18 codeBlocks/TOC25/overflow exact; 2.93 с |
| `structure_audit.py` | 0 | удалены 6/добавлено 0; survivor равны e; реестры/numcheck OK |

## 2. Инварианты и доказательства

### INV-L02-02F-01 — удаление b14-блока: подтверждён
Тест: `check_01`/`check_02` (`tests/test_L02_02f.py`), независимо `structure_audit.log`/`headless_audit.log`.
В ноутбуке нет id `b14-func-md`, `b14-func`, `b14-demo`, `b14-check`, `b14-plot`, `b14-demo-md`; новых id
нет; удалены ровно они (сравнение множecтв id с base e). В JSON ноутбука/коде/DOM отсутствуют
заголовок «### Функция: сравнение двух групп по своему логу», `class EffectResult`,
`def compare_groups`, `def plot_effects`, `ab_log`, `ab_results`, `ab_table`,
`B14 сверка с лекцией: OK`, `B14 сверка`, числа `217.08`, `92.70`, `72.17`, `362.00`, `68.74`, `357.11`,
`0.0045`; в коде нет `EffectResult`/`compare_groups`/`plot_effects`/`ab_log`/`ab_results`/`ab_table`/
`lecture_bootstrap`. В l0201/p106 cells/ids_after удалённых id нет.

### INV-L02-02F-02 — структура/неизменность: подтверждён
Тесты: `check_01`/`check_02`; независимо `structure_audit.log`.
119 cells, 18 code, 101 markdown; порядок survivor = base e без 6 id; для каждого survivor по id равны
type/source/metadata/outputs/execution_count (расхождений 0); 1 `interact` [42] c34 (widget-view outputs
равны e); 28 slides; 8 `toc:false` на индексах `[32,34,36,51,58,68,75,86]`; metadata прочих survivor и
new43 `{id}` сохранены; `[91–94]` id/source/outputs соответствуют бывшим `[100–103]` и равны e;
`[17]`/`[31]`/`[32]`/`[42]`/`[43]`/`[45]`/`[46]`/`[47]` равны e; 7 refs-якорей уникальны; `[68]` нет.

### INV-L02-02F-03 — зависимости: подтверждён
Тесты: `check_01`/`check_02`/`check_03`; независимо `structure_audit.log`.
Все code-ячейки компилируются (compile errors=[]). Имена, определённые в удалённых code, отсутствуют в
code survivor: `EffectResult`, `compare_groups`, `plot_effects`, `ab_log`, `ab_results`, `ab_table`,
`lecture_bootstrap` (проверено по всему коду survivor; список §3.1). `[93]` `ccHNAKI-eeR2` содержит
`HistoricalSimulationScenario` и вызывает `plot_pvalue_cdf`, определённую в [35]; `[35]` не изменён и
содержит `plot_pvalue_cdf`; [93] outputs (stream+PNG) сохранены; [91]/[92]/[94] markdown равны e;
`[99]` peeking-код виден и не пуст. Скрытых зависимостей от b14 не обнаружено.

### INV-L02-02F-04 — реестры/numcheck: подтверждён
Тесты: `check_03`; независимо `structure_audit.log`.
l0201 119 cells; survivor source/metadata sha равны e/текущему ноутбуку; notebook meta без изменений;
удалённых b14-id нет; `l0201_problems==[]`; мутации source/metadata/удаления ловятся. p106 changed
**50** (точный список §5.2, включая [46]), after 119/only_removed 55/before 173, slideshow 64/0/19,
vis_ids 9, ids_after/cells 119; new43 `before_sha256=None`, `changed=true`; 46 `changed=true`; totals
1744/501, l02 119/28; visible sha `50e67fe6…4f35`, slides sha `9f394375…2588` — фактические, совпали
с `l02.json` и изменились vs e; numcheck 13 ключей со значениями e (OUs `["150","90"]`, oXITC
`["17","81","82"]`, l02-sources +`"12"`,`"17"`; `PsZii5EdGQID` отсутствует), actual==registry==e.
`ported` 31 (24 color + 7 archetype); запись `b14-plot` лекции 02 удалена. P1_05/P1_07/AI-core: только
len 125→119 и упорядоченный id-list/агрегаты §6.3; protected SHA/P107_CELLS/HEADINGS/негативы не
менялись; P1_09/ENV40/env не менялись.

### INV-L02-02F-05 — build/headless/границы: подтверждён
Тесты: `check_04`/`check_05` (+ тонкие обёртки 02a–02e); независимо `headless_audit.log`/`structure_audit.log`.
Build 24/501, env-check 24/24, `l02.json` 119 cells/28 slides/frames=0/8 toc-false. DOM: `.cell`=**119**
(= JSON), **12 боксов** §4 (`cell-40` label+UL3, содержательных `<p>` в боксе 0, plain `<p>` вне бокса=1;
`cell-43` и `cell-94` label+1 `<p>`; остальные 9 label+1 `<p>`); **18** codeBlocks, **34** katex,
**5** таблиц, **overflow ровно `{cell-32 955/874, cell-47 994/906}`**, `.cell-interactive`=**1**
(cell-42, widget-view 1), frames/ranges=0, kernel-URL=0, ошибок загрузки нет. DOM TOC `#toc a` —
ровно **25** пунктов; после «Типы метрик» сразу «Матрица ошибок…»; 9 скрытых пунктов отсутствуют;
b14-заголовок/имена/числа/PNG отсутствуют в DOM; видны `[43]` mde-бокс, `[45]` MDE-текст (не бокс),
`[46]` 1 PNG, `[47]` PPG old, `[91–94]` (заголовок/вводный текст/код/бокс), `[95]` «Основные проблемы
тестов», `[99]` peeking-код; `[17]` target b, `[32]` target d; «Конец первой пары»/Futility нет.
`git diff --name-status 0a1403b1..a5e0209c` — только разрешённые файлы (ноутбук, l0201/p106,
test_AI_core_untouched только len, test_L02_01a…h, test_L02_02a–f, test_P1_05_lecture, test_P1_06,
test_P1_07_lecture, reports/coder-L02-02f.md); env/assets/practice-kit/refs/README/другие лекции не
менялись; слой не влит в main/Teacher/student/Lectoria.

## 3. Тестовые правки тестера

- `tests/test_L02_02f.py`: в `allowed` добавлены `reports/coder-L02-02f.md` и
  `reports/tester-L02-02f.md`; `exists` проверяет `reports/coder-L02-02f.md`. Это устраняет ложные
  падения 14 boundary-тестов (включая обёртки 02a–02e) на легитимном отчёте кодера.
- Функции переименованы `test_l02_02e_*` → `test_l02_02f_*`, docstring исправлен на f; добавлены
  f-специфичные проверки отсутствия b14-контента/имён/чисел в JSON/коде/DOM, наличия и равенства
  e `[91–94]`, ключевых имён `[93]`/`[35]`. Прежние проверки target/структуры/реестров/headless/TOC
  сохранены; ослабления production-инвариантов нет.
- Иных production/тестовых файлов тестер не менял.

## 4. Baseline vs new

Baseline-падения на main `b9eccc08`/PF-00 воспроизведены ранее в этом worktree (логи
`site_out/L02-02b-tester/logs/baseline-*.log`): P1_07_teacher refs — 15/1; AI-core с `core.longpaths`
— 16/1 (`test_inv_1_core_bytes_equal_base`; без longpaths 12/5 из-за длинных путей); P1_06 — 12/4
(`cells_registry` 03, `reading_model` l03, `p106_p105_refs`, `practices_untouched`); ENV06 — 12/1
(`ENV22_solution_head`; `ENV16_groups_consistent` на e проходил: в `site_out/L02-02e-tester/logs/ENV06.log`
— 12 passed/1 failed); Q-group 207/14 / 204/17 long-path; ENV01E — только F7 workflow.

В f (HEAD `a5e0209c`): P1_07_teacher 35/1, AI-core 16/1, P1_06 12/4, Q17 target 1 passed, ENV01E
только F7 — это baseline/OK. ENV06 `test_ENV16_groups_consistent` дал 53 != 54 (в e проходил); причина —
удаление одной code-группы b14 (4 code-ячейки), не дефект ноутбука/реестров. Это устранено доработкой
v1.8 (HEAD `295ba7b6`): ENV06+ENV40 — 23 passed/1 failed (только baseline ENV22), см. §6.

## 5. Замечания/ограничения

1. **ENV06 groups (53 vs 54) — новое падение на `a5e0209c`, устранено в v1.8 (`295ba7b6`).** В e было
   12/1 (только ENV22); после f на `a5e0209c` — 11/2 (+ENV16). Удаление четырёх подряд code-ячеек b14
   закономерно снимает одну группу чтения. Доработка изменила только `tests/test_ENV06.py`
   (`total_groups 54→53`, `total_cells 120→117`, комментарий) и `reports/coder-L02-02f.md`; на
   `295ba7b6` ENV06+ENV40 — 23 passed/1 failed (только baseline ENV22), L02 — 71 passed (см. §6).
2. **Slides sha в f** `9f394375…2588` изменился vs e `f62e1925…c67b2` закономерно: удалён слайд
   `b14-func-md` (29→28), индексы `slides[].cells` сдвинуты; 28 слайдов/заголовки фактически совпали.
   `visible_sha` `50e67fe6…4f35` также фактический.
3. **DOM `.cell` 119** = JSON 119 (в e было 122 при JSON 125; три нечитаемые md входили в b14 и
   удалены) — соответствует v1.6/v1.7, не регресс. **CodeBlocks 18**, не 19/20: e20 − два
   рендерившихся b14 code-block (включая b14-plot hide-input); survivor 17 code-block + c34 = 18.
4. **ported:** удалена запись `b14-plot` лекции 02; в ported остаётся одноимённая запись лекции 05
   (`lecture: 05, i: 64, kind: color`) — это не L02 и не должно удаляться. Итог 31=24+7.
5. **main** на момент проверки = `94f257d0` (PF-2-1…2-4/P2-01: practice-kit/specs/PF-тесты); HEAD
   ветки `a5e0209c` от `0a1403b1`; main не предок ветки, L02-файлов в дельте `b9eccc08..main` нет.
   Перед вливанием нужен перенос и повтор затронутых проверок.
6. Slow/fresh не запускались; Lectoria/Teacher/student не синхронизировались — это L02-02z; push не
   выполнялся. `IMPROVEMENT-BACKLOG.md` (M), `specs/L02-02*.md`, `reports/orchestrator-L02-02*.md` —
   чужие/оркестраторские, не коммитятся.
7. **Рекомендация:** production-часть f принять (все INV подтверждены); вопрос ENV06 `ENV16_groups_consistent`
   закрыт доработкой v1.8 (см. §6). Окончательный вердикт — за оркестратором GLM 5.4.

## 6. Доработка v1.8 (ENV06) — проверка на HEAD `295ba7b6`

**Дифф `375315ae..295ba7b6`:** ровно два файла — `tests/test_ENV06.py` (+3/−2: обновлены
`assert total_groups == 54` → `53`, `assert total_cells == 120` → `117`, добавлен комментарий
L02-02f) и `reports/coder-L02-02f.md` (+4). Production-файлы, ноутбук, реестры, другие тесты не
менялись.

**Проверки на `295ba7b6`:**
- `pytest tests/test_ENV06.py tests/test_ENV40.py -q` → **23 passed, 1 failed** (45.06 с; 45.72 с wall) — единственное падение baseline `test_ENV22_solution_head`; `test_ENV16_groups_consistent`
  проходит с `53` группами / `117` ячейками.
- Полный L02-контур (`02f+02e+02d+02c+02b+02a+01a…h`): после доработки v1.8 снова проявился
  boundary-эффект — `tests/test_ENV06.py` теперь входит в `git diff 0a1403b1..HEAD`, но отсутствовал
  в `allowed` `test_L02_02f.py`; первый прогон на `a5e0209c`+v1.8 дал 57 passed/14 failed (только
  `test_*_05_boundaries`). Тестер добавил `tests/test_ENV06.py` в `allowed` `test_L02_02f.py` (без
  ослабления проверок); после этого — **71 passed** (40.47 с; 41.06 с wall).
- Иные проверки (P1, AI-core, P1_06, Q17, build/env, headless) на `295ba7b6` не перезапускались:
  дифф v1.8 не затрагивает production/эти тесты; результаты на `a5e0209c` зафиксированы выше.
- **Итог:** новых падений на `295ba7b6` нет; ENV06 — 12 passed/1 failed (23/1 вместе с ENV40), только
  baseline `ENV22_solution_head`; L02 — 71 passed. Открытых вопросов по f нет.
