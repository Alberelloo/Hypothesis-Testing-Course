# L02-02e — отчёт тестера

**Спека:** `specs/L02-02e.md` v1.5 · **Родитель:** `specs/L02-02.md` v2.5 · **База слоя:** `bf946f01`
(принятый d + allowed-правка b) · **ветка/worktree:** `l02-02`, `.course-tools/work/l02-02`; **проверяемый
HEAD:** `fcda2afc` (`L02-02e: [40] 3 bullet, split MDE [43]/[45], [46] PNG-only, удаление калькулятора`).
**Роль:** тестер-исполнитель; окончательный вердикт — за оркестратором GLM 5.4.

## 0. Сводка

**Все INV-L02-02E-01…05 подтверждены; дефектов реализации не найдено.** Обнаружены и исправлены
**два дефекта тестовой обвязки** (не production):
1. 13 boundary-тестов e падали на чистом HEAD, потому что `allowed` в `test_L02_02e.py::check_05` не
   включал четыре файла стражей, точечно адаптированных по §6.3 v1.5 (`test_P1_06.py`,
   `test_P1_05_lecture.py`, `test_P1_07_lecture.py`, `test_AI_core_untouched.py`). До правки:
   `53 passed, 13 failed`; после добавления этих путей — **66 passed**.
2. При переходе 02d→e старый DOM-тест TOC был заменён тонкой обёрткой над `check_04`, а в `check_04`
   DOM-проверка TOC отсутствовала (осталось только Python-зеркало `env40.toc_entries`). Тестер вернул
   в `check_04` DOM-проверки: `#toc a` == ровно 25 пунктов §5, отсутствие 9 скрытых пунктов в `#toc`,
   «Типы метрик» → сразу «Матрица ошибок…», отсутствие «Конец первой пары».
Обе правки — только в `tests/test_L02_02e.py`, без ослабления production-проверок; после них полный
L02-контур — **66 passed**. Коммит тестера — отдельный `L02-02e:` (см. финальное сообщение).

**Итоговые результаты:**
- `test_L02_02e + 02d + 02c + 02b + 02a + test_L02_01a…h` — **66 passed** (после исправления обвязки;
  36.18 с, 36.74 с wall).
- `P1_04/05/07_lecture` — **11 passed**; вместе с L02 — ориентир **77** (66+11).
- P1-стражи (6 файлов) — **35 passed, 1 failed** (baseline `P1_07_teacher::test_i2_refs_table…`).
- `P1_09_tools` — **5 passed**.
- AI-core с `core.longpaths=true` — **16 passed, 1 failed** (baseline `test_inv_1_core_bytes_equal_base`).
- P1_06 fast — **12 passed, 4 failed**, 18 deselected (baseline имена; `test_p106_ported_cells` после
  адаптации §6.3 — зелёный, `ported` 32).
- `Q17::test_q17_cells_on_head_equal_q17_rev` — **1 passed**.
- ENV06 — 12 passed, 1 failed (baseline `test_ENV22_solution_head`); ENV01E — только давний F7 workflow.
- `site/build_site.py` — rc 0 (**24 занятия, 502 слайда**); `env/build.py --check` — **24 из 24 ok**.

**Независимо установлено:**
- `[35] 6Ef-yx3Tjbls`: source len **4717**, sha **`6845e74f…ef715`**; удалена ровно print-строка
  `print(f'При n=… MDE ≈ …')`; `return float(mde)` один; `print(f'При n=`/`MDE ≈ 0.167`/`0.16679780437430508`
  в outputs/выводе отсутствуют; outputs `[]`, metadata/execution_count не менялись; подпись легенды
  `MDE ≈ {mde:.3f}` в коде построения PNG сохранена (это не печатный вывод).
- `[40] F5iuu1ofk41B`: target len **649**, sha **`9ccf9bf7…60ea0`**; label отдельным первым абзацем,
  ровно 3 bullet в порядке Ошибка I рода → Ошибка II рода → Мощность теста; plain-абзац «Критическое
  значение — квантиль…» после списка; `FPR`, `A/A`, `A/B` отсутствуют; metadata `{id}`, outputs `[]`.
- Split MDE: новая markdown-ячейка `mde-effect-takeaway` ровно на **43** (сразу после c34, до
  `uTzY…`), metadata `{'id':'mde-effect-takeaway'}`, outputs `[]`, execution_count отсутствует, не ATX;
  source len **214**, sha **`275ce3de…14957`**; старая [44] `25FE4zGfdhzl` → [45], остаток MDE len **771**,
  sha **`7a10a5e8…20e75`**, начинается `**MDE (Minimum Detectable Effect)**`, old verdict-абзаца нет;
  порядок 42 `c34` → 43 new → 44 `uTzY45NLdXCm` (`### MDE & sample size calculation`) → 45 `25FE…` →
  46 `2GdB…` → 47 `PPG…` → 48 `H3b…` → 49 `ZM2…`;
- `[45]→[46] 2GdBVwDU2DAP`: source — одна строка `mde = calculate_and_plot_mde(n=1000, sigma=1.5, alpha=0.05, target_power=0.8)`,
  len **77**, sha **`a0d9dd21…1e973c`**; outputs — ровно один `display_data` (`text/plain` + `image/png`),
  побайтно равен display_data бывшей [45] (PNG не перегенерирован); stream/execute_result отсутствуют;
  execution_count **7**, metadata `{id}`;
- `[46] old PPG` → [47]: target len **4899**, sha **`24e30f5e…eba0`** (не изменён); [42] `c34` остался
  единственным интерактивом (`interact(` только [42], `.cell-interactive`=1), outputs/widget-view [42]
  равны базе; удалены ровно `c39`, `c40`, `v3-02-sample-size`;
- структура: **125 cells**, 22 code, 103 markdown, **29 slides**, 9 `toc:false` на новых индексах
  `[32,34,36,51,58,68,75,86,91]`, metadata существующих survivor не менялись (сравнение по id), новая
  43 `{id}`; outputs отличаются от базы только у `2GdB…`; execution_count/id/type/order survivor
  сохранены; `[17]` sha `e1b8f21f…a1de3`, `[32]` sha `ea2d66d3…fbdf7`, `[31]` sha `3ef0b6bf…0ba7`
  не менялись; `[68]` отсутствует; 7 refs-якорей целы;
- `l0201_registry.json`: 125 cells; source sha изменён относительно d у `6Ef…` ([35]), `F5iu…` ([40]),
  `25FE…` ([45, rest]), `2GdB…` ([46]) и у новой `mde-effect-takeaway` ([43]); metadata_sha изменён
  только у новой 43 (у 9 d-флагов metadata-значения/хеши те же, сместились только индексы); notebook
  meta тот же; `ported_outputs={}`; `l0201_problems(nb)==[]`; мутации ловятся;
- `p106_registry.json`: `changed` = **53** (список §5.2 v1.3 + [46]); 43 new `{before_sha256:None,
  changed:True, sha256:TNEW}`; 46 `changed=True`, sha target; after_cells 125 / only_removed **49** /
  before 173, slideshow 64/0/19, vis_ids 9, ids_after/cells 125; totals **1750/502**, l02 **125/29**;
  `visible_sha256 = fb861c86a92c9251b1b2872546e9ccf02025398ae4e241c88d2eb07ab0ea19c1` (изменился vs d);
  `slides_sha256 = f62e1925e95015106d7a5ad18ee6111c5a7d609581a09c9a9f1a21668b7c67b2` (фактический,
  изменился vs d из-за сдвига числовых индексов `slides[].cells`; 29 слайдов и заголовки те же);
  оба совпали с фактическим `l02.json`;
- numcheck фактический == registry == **13 ключей**: `OUs12ravYdAN ["150","90"]`,
  `oXITCJx9DuiD ["17","81","82"]`, `l02-sources` с добавленными `"12"` и `"17"` (24 значения), остальные
  значения как d; `PsZii5EdGQID` отсутствует; ключи: `c6`, `OUs12ravYdAN`, `gM_Ap0KwRdda`,
  `l02-delta-method`, `PPGmHecq2ujp`, `v3-02-ztest`, `j0OXltW0f48J`, `v3-02-mw`, `HXdp-KImUzvw`,
  `oXITCJx9DuiD`, `b12a-02-check`, `b12a-02-task-md`, `l02-sources`;
- build/env зелёные; `l02.json` 125 cells, 29 slides, frames=0; headless (1258×802): DOM `.cell`=**122**,
  **13 боксов** в порядке `cell-19, cell-23, cell-40, cell-43, cell-57, cell-65, cell-74, cell-82,
  cell-85, cell-90, cell-96, cell-100, cell-111`; **cell-40**: label + `<ul>` 3 `<li>`, `p:not(.box-label)`=0,
  plain `<p>` критического значения — 1 вне `.box`; **cell-43**: label + 1 содержательный `<p>`;
  остальные 11 — label+1 `<p>`; **20** `details.code-block`, **34** `.katex-display`, **5** таблиц,
  **overflow ровно `[('cell-32',955,874), ('cell-47',994,906)]`**, `.cell-interactive`=**1** (cell-42,
  widget-view 1), frames/ranges=0, kernel-URL=0, ошибок загрузки нет (favicon 404 допустим);
- DOM TOC `#toc a` — ровно **25** пунктов §5; после «Типы метрик» сразу «Матрица ошибок…»; 9 скрытых
  d-пунктов в TOC отсутствуют; `[17]` target b виден; `[44]` innerText «MDE & sample size calculation»;
  `[45]` начинается «MDE (Minimum Detectable Effect)…», бокса нет; `[46]` — «Код · 1 строка» и 1 `<img>`,
  в тексте нет `0.16679780437430508`/`MDE ≈ 0.167`/`При n=1000`; `[47]` old PPG виден, habr href в DOM;
  в body нет «Калькулятор для конверсии», `115 520`, `57 760`, `sample_size_calculator`,
  `conversion_sample_size`, «Конец первой пары», `Futility`, «бесперспективность»; `[35]` код без print,
  `return float(mde)` на месте.

## 1. Команды, rc, время

Окружение: `C:\Users\Ivano\Desktop\Hypothesis-Testing-Course\.venv-tests\Scripts\python.exe`;
`TEMP=TMP=TMPDIR=<worktree>/site_out/L02-02e-tester/tmp`; AI-core — короткий basetemp + `core.longpaths`.
Логи: `site_out/L02-02e-tester/logs/`.

| Команда | rc | Факт |
|---|---:|---|
| `pytest tests/test_L02_02e.py tests/test_L02_02d.py tests/test_L02_02c.py tests/test_L02_02b.py tests/test_L02_02a.py tests/test_L02_01a.py … tests/test_L02_01h.py -q` (до правки обвязки) | 1 | **53 passed, 13 failed**, все 13 — `test_*_05_boundaries` из-за неполного `allowed` (не production); 37.49 с |
| `pytest tests/test_L02_02e.py -q` (после правки) | 0 | **5 passed**; 7.49 с |
| тот же полный L02-контур после правки | 0 | **66 passed**; 36.18 с (36.74 с wall) |
| `pytest tests/test_P1_04_lecture.py tests/test_P1_05_lecture.py tests/test_P1_07_lecture.py -q` | 0 | **11 passed**; 0.40 с |
| `pytest P1_04_lecture P1_05_lecture P1_05_teacher P1_07_lecture P1_07_teacher P1_09_tools -q` | 1 | **35 passed, 1 failed** `P1_07_teacher::test_i2_refs_table_and_headings_exist_and_unique_in_lecture`; 14.40 с |
| `pytest tests/test_P1_09_tools.py -q` | 0 | **5 passed**; 4.92 с |
| `pytest tests/test_AI_core_untouched.py -q --basetemp=\\?\...\bai` (`core.longpaths=true`) | 1 | **16 passed, 1 failed** `test_inv_1_core_bytes_equal_base`; 4.33 с |
| `pytest tests/test_P1_06.py -q -m "not slow and not aggregator"` | 1 | **12 passed, 4 failed**, 18 deselected: `cells_registry` (03), `reading_model` (l03), `p106_p105_refs`, `practices_untouched`; 7.35 с |
| `pytest tests/test_Q17.py -q -k cells_on_head_equal_q17_rev` | 0 | **1 passed, 16 deselected**; 5.51 с |
| `pytest tests/test_ENV06.py -q` | 1 | 12 passed, 1 failed — baseline `test_ENV22_solution_head`; 4.74 с |
| `pytest tests/test_ENV01.py -q -k diff_within_whitelist` | 1 | 1 failed, 22 deselected: только `.github/workflows/publish_versions.yml` (F7); 0.64 с |
| `python site/build_site.py` | 0 | 24 занятия, **502 слайда**; l02 125/29; 4.13 с |
| `python env/build.py --check` | 0 | «Итог: 24 из 24 ok»; 0.84 с |
| `headless_audit.py` | 0 | DOM122/13 боксов/TOC25/overflow exact; ~2.7 с |
| `structure_audit.py` | 0 | по id: changed source [35,40,45,46]+new43; реестры/numcheck OK |

## 2. Инварианты и доказательства

### INV-L02-02E-01 — [40] 3 bullet без FPR: подтверждён
Тест: `test_L02_02e_01_targets` → `check_01` (`tests/test_L02_02e.py:31–49`); независимо `structure_audit.log`/`headless_audit.log`.
`[40]` source sha `9ccf9bf7…60ea0`, len 649; `FPR`/`A/A`/`A/B` отсутствуют; 3 bullet ровно в порядке
Ошибка I рода → Ошибка II рода → Мощность теста; label отдельным первым абзацем; plain-абзац
«Критическое значение…» после списка. DOM `cell-40`: один `.box[data-box=walkthrough]` с label и
`<ul>` из 3 `<li>`, `p:not(.box-label)` внутри бокса = 0; plain `<p>` критического значения = 1 и находится
вне `.box` (в `div.markdown` ячейки, не прямым ребёнком `#cell-40` — поэтому селектор `#cell-40 > p`
не является корректным, тест его и не использует; проверено через `.closest('.box')`).

### INV-L02-02E-02 — split MDE/[35]/[46]: подтверждён
Тест: `check_01`/`check_02`; независимо `structure_audit.log`/`headless_audit.log`.
Новая `mde-effect-takeaway` на 43: len 214, sha `275ce3de…14957`, metadata `{'id':'mde-effect-takeaway'}`,
outputs `[]`, execution_count отсутствует, не ATX; [45] `25FE…`: len 771, sha `7a10a5e8…20e75`, metadata
`{id}`, outputs `[]`, начинается `**MDE (Minimum Detectable Effect)**`, старого verdict-абзаца нет;
[44] `uTzY…` — «MDE & sample size calculation»; [35] len 4717, sha `6845e74f…ef715`, print удалён,
`return float(mde)` один; [46] source len 77, sha `a0d9dd21…1e973c`, outputs ровно `[display_data PNG]`
(= бывший display_data d), execution_count 7, metadata `{id}`; `0.16679780437430508`/`MDE ≈ 0.167` в
выводах/тексте [46] и DOM отсутствуют; [47] old PPG sha `24e30f5e…eba0`, не изменён.

### INV-L02-02E-03 — удаление калькулятора/структура: подтверждён
Тесты: `check_02` (+ тонкие обёртки 02a–02d); независимо `structure_audit.log`.
125 cells, 22 code, 103 markdown, 1 `interact(` ([42]), 29 slides; удалены `c39`, `c40`,
`v3-02-sample-size`; `[42]` c34 outputs равны базе; все остальные outputs равны базе, кроме [46]; id/
type/metadata/execution_count survivor не менялись (по id); 9 d-флагов на новых индексах
`32,34,36,51,58,68,75,86,91`; новая 43 metadata `{id}`; [17]/[31]/[32] source равны базе; [68] нет;
7 refs-якорей уникальны; в JSON/исходниках нет `conversion_sample_size`/`sample_size_calculator`/
`SAMPLE_SIZE_SUMMARY`/`115 520`/`57 760`/«Калькулятор для конверсии».

### INV-L02-02E-04 — реестры/numcheck: подтверждён
Тесты: `check_03`; независимо `structure_audit.log`.
l0201 125; source sha изменён vs d по id у `6Ef…`/`F5iu…`/`25FE…`/`2GdB…` + новая 43; metadata_sha
изменён только у новой 43 (d-флаги сохранены, смещены индексы); notebook meta/ported сохранены;
`l0201_problems==[]`; мутации source [35,40,43,45,46,17,32]/metadata/удаления ловятся. p106 changed 53
(точный список §5.2 v1.3 + 46; в `structure_audit.log`), after 125/only 49/before 173; 43 new
`before_sha=None changed=true`; 46 changed true; totals 1750/502; l02 125/29; visible sha `fb861c86…19c1`
и slides sha `f62e1925…c67b2` фактически совпали и оба изменились относительно d; numcheck 13 ключей со
значениями §5.3 (OUs `["150","90"]`, oXITC `["17","81","82"]`, l02-sources +`"12"`,`"17"`);
`PsZii5EdGQID` отсутствует. P1_05/P1_07/AI-core adaptированы точечно по §6.3 (len 125, упорядоченный
id-list с new43/без удалённых; P107_CELLS/P107_BASE не менялись); P1_06 new-cell-aware формула
(125=173−49+1), суммы 347/1279 и ported 32/25 color/7 archetype; P1_09/ENV40/env не менялись.

### INV-L02-02E-05 — build/headless/границы: подтверждён
Тест: `check_04`/`check_05` (+ обёртки 02a–02d); после правки тестера check_04 также проверяет DOM TOC;
независимо `headless_audit.log`/`structure_audit.log`.
Build 24/502, env-check 24/24, `l02.json` 125/29/frames=0. DOM: `.cell` 122; 13 боксов §4 (cell-40:
label+UL3 без `<p>`-тела; cell-43: label+1 `<p>`; остальные 11 label+1 `<p>`); 20 codeBlocks; 34 katex;
overflow ровно `{cell-32 955/874, cell-47 994/906}`; 5 таблиц; 1 `.cell-interactive` (cell-42,
widget-view 1); frames/ranges 0; kernel-URL 0; ошибок загрузки нет (favicon 404 допустим). TOC `#toc a`
= ровно 25 пунктов §5 d/e; после «Типы метрик» сразу «Матрица ошибок…»; 9 скрытых пунктов в TOC нет,
их контент/заголовки остаются в DOM; [43] текст «Чем больше эффект…» виден; [44] MDE-заголовок виден;
[45] MDE-текст виден, не бокс; [46] 1 `<img>` PNG, код `mde = calculate…`, печатных MDE-выводов нет;
[47] old PPG виден, habr href `https://habr.com/ru/companies/lamoda/articles/707816/` присутствует;
калькулятор/115 520/57 760/0.167 в DOM отсутствуют; [17] target b виден; «Конец первой пары»/Futility/
бесперспективность отсутствуют. `git diff --name-status bf946f01..fcda2afc` — только разрешённые §1/§6.3
файлы: ноутбук, l0201/p106, test_AI_core_untouched (только len 125), test_L02_01a–h, test_L02_02a–e,
test_P1_05_lecture, test_P1_06, test_P1_07_lecture, reports/coder-L02-02e.md; env, P1_04, P1_09, ENV40,
README, refs, assets, practice-kit, другие лекции не менялись; слой не влит в main/Teacher/student/Lectoria.

## 3. Тестовые правки тестера

- `tests/test_L02_02e.py::check_05`: в `allowed` добавлены `tests/test_P1_06.py`,
  `tests/test_P1_05_lecture.py`, `tests/test_P1_07_lecture.py`, `tests/test_AI_core_untouched.py` —
  файлы, которые §6.3 v1.5 разрешает адаптировать; без этого boundary-тест ложно падал на собственном
  легитимном диффе. Никакие production-инварианты не ослаблены.
- `tests/test_L02_02e.py::check_04`: добавлены `tocLinks` (`#toc a`) и `toc` (`#toc`) и проверки
  25 пунктов/скрытых/соседства; константа `TOC25`/`HIDDEN_TOC`; сохраняет прежние проверки 13 боксов,
  overflow, MDE/PNG и т.д. Это восстанавливает DOM TOC-покрытие, утраченное при замене 02d тонкой
  обёрткой. Правка теста — отдельный коммит `L02-02e:`; production/спека/реестры не менялись.

## 4. Baseline vs new

Ранее в этом же worktree на main `b9eccc08`/PF-00 воспроизведены baseline-падения (логи
`site_out/L02-02b-tester/logs/baseline-*.log`): `P1_07_teacher` refs 15/1 (та же функция); AI-core с
`core.longpaths` 16/1 (`test_inv_1_core_bytes_equal_base`; без longpaths 12/5 из-за длинных путей);
P1_06 12/4 (те же 4 имени); ENV06+ENV40 23/1 (`ENV06::test_ENV22_solution_head`); Q-group 207/14 /
204/17 long-path. В e после адаптации §6.3: P1-стражи 35/1 (только teacher refs), AI-core 16/1
(baseline), P1_06 12/4 (только baseline-имена; L02-проверки `cells_registry`/`ported`/`numcheck`
проходят), Q17 target 1 passed, ENV06 12/1, ENV01E только F7 workflow. **Новых падений нет.**

## 5. Замечания/ограничения

1. **Дефекты тестовой обвязки e** (13 boundary из-за неполного `allowed`; пропавшая DOM TOC-проверка)
   исправлены тестером в `test_L02_02e.py`; production-дефектов нет. До правки полный L02-контур был
   53 passed/13 failed, после — **66 passed**.
2. `slides_sha256` в e закономерно изменился относительно d (`f62e1925…c67b2` vs `ce4115b4…6821`):
   изменились числовые индексы `slides[].cells` после вставки new43/удаления [47]–[49], при тех же
   29 слайдах и заголовках; p106/фактический l02.json совпали. Это соответствует v1.4.
3. `[35]` содержит подпись легенды `label=f'MDE ≈ {mde:.3f}'` — она часть построения PNG и не является
   печатным выводом; `print(f'При n=…')` удалён, в outputs/выводе [46]/DOM `MDE ≈ 0.167` и
   `0.16679780437430508` отсутствуют.
4. **main ушёл:** на момент проверки HTC main = `94f257d0` (PF-2-1/2-2/2-3/2-4, P2-01: practice-kit/
   specs/PF-тесты), тогда как проверенный HEAD ветки — `fcda2afc` от `bf946f01`; `main` не предок ветки.
   В дельте `b9eccc08..main` нет файлов лекции 02, `test_L02*`, `l0201/p106`, `env/build.py`/`read.js`,
   `test_ENV40`, `test_AI_core_untouched`; перед вливанием нужен перенос и повтор затронутых проверок.
5. Slow/fresh не запускались; Lectoria/Teacher/student не синхронизировались — это L02-02z; push не
   выполнялся. `IMPROVEMENT-BACKLOG.md` (M), `specs/L02-02*.md`, `reports/orchestrator-L02-02*.md` —
   чужие/оркестраторские, не коммитятся.
6. **Рекомендация:** по L02-02e — принять после учёта исправленной тестовой обвязки; окончательное
   решение и вопрос переноса на актуальный main — за оркестратором GLM 5.4.
