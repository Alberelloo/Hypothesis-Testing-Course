# L02-01e — отчёт тестера

**Спека:** `specs/L02-01e.md` v1.1 · **Стандарт:** `specs/STYLE-01.md` v1.0 · **Родитель:**
`specs/L02-01.md` v1.0. **База слоя:** `5c9ef505` (принятый L02-01d); **ветка/worktree:** `l02-01`,
`.course-tools/work/l02-01`; **проверяемый коммит кодера:** `b5b2f009`
(`L02-01e: слой STYLE-01 для лекции 02 — параметрические z/t-критерии, подписи, формулы и боксы`).
**Роль:** тестер-исполнитель; окончательный вердикт — за оркестратором GLM 5.4.

## 0. Сводка

**Все INV-L02-01E-01…05 подтверждены; провалов реализации и пробелов покрытия, требующих дописывания
тестов, не найдено.** Целевой контур `test_L02_01e + test_L02_01d + test_L02_01c + test_L02_01b +
test_L02_01a + P1_04_lecture + P1_05_lecture + P1_07_lecture` — **37 passed** (32 после d, включая numcheck-тест тестера + 5 новых e);
`test_AI_core_untouched` — **17 passed**;
`test_P1_06` fast — **15 passed, 1 failed** (только baseline `test_p106_practices_untouched`); `test_V1`
без `corpus_total` — **27 passed, 4 deselected**; `test_ENV06` — 13 passed; `test_V2 + test_V3` — 60
passed, 1 failed (baseline V3); `site/build_site.py` — rc 0 (24/503); `env/build.py --check` — **24 из 24
ok**. `tests/test_L02_01e.py` тестером не изменялся: его 5 тестов покрывают INV-01…05; дополнений не
потребовалось.

Независимо установлено:
- ноутбук 02 — **128 ячеек**; относительно `5c9ef505` изменён `source` **ровно у [51], [54], [55], [56],
  [57], [59], [62], [63], [64], [65], [67]** (11 markdown); outputs, metadata, id, type, execution_count
  всех 128 ячеек совпадают с базой; 23 code-ячейки, 2 интерактива ([42]/[48]), PNG/[58]/[66]/[41]/[37]
  и остальные outputs не менялись; [50]/[52]/[53]/[58]/[60]/[61]/[66]/[68]/[17]/[31]/[32]/[18]/[22]
  source равны базе; [17]/[31]/[32] SHA сохранены; 6 ATX-якорей (включая `$z$-тест` [53]) единственны,
  30 слайдов сохранены;
- [51] — 6 bullet про статзначимость/p-value/параметрические критерии/ДИ/онлайн-обзоры, ссылки не
  внутренние; [54] — определение z-теста и 4 направления, без порога «более 30»/длинного вступления;
  [55] — `**Предпосылки $z$-теста:**`, 3 предпосылки, ссылка на ЦПТ, без чисел-порогов; [56] —
  `**Формулировка $z$-критерия:**`, ровно **1** display-формула Z, гипотезы/обозначения сохранены;
  [57] — `**Критерий принятия решения:**`, 2 метода, ровно **1** display-формула ДИ z; [59] — verdict-
  бокс `**Что показывает вывод.** ` (FPR A/A ≈0.05, мощность A/B, ±2·MCSE ≈ ±0.014 при 1 000 повторах)
  + второй обычный абзац о панелях/цветах; [62] — определение t-теста и 3 направления, без `(n<30)` и
  длинных повторов; [63] — `**Предпосылки $t$-теста:**`, 3 предпосылки (нормальность/независимость/
  гомогенность, Welch), без «50 на 50» и внешней ссылки ЦПТ; [64] — `**Формулировка $t$-критерия:**`,
  ровно **5** display-формул (одновыборочный t, Стьюдент, Welch t, df Саттертуэйта, paired t), все
  формулы/обозначения сохранены; [65] — `**Критерий принятия решения:**`, 2 метода, ровно **1**
  display-формула ДИ Welch; [67] — verdict-бокс `**Что показывает вывод.** ` (A/A-диагональ, разные
  условия 10 000 наблюдений vs 3 000 пар, левый график — разница внутри пары). Все 55–57/63–65 —
  жирные метки с двоеточием, не ATX; `_atx` у всех 11 e-ячеек пуст;
- `tests/l0201_registry.json` — 128 cells; `notebook_meta_sha256` тот же, что в `5c9ef505`; source sha
  изменились ровно у 11 e-ячеек; metadata/id/type без изменений; `l0201_problems(nb)==[]`; мутации
  source/metadata/числа ячеек дают non-empty;
- `tests/p106_registry.json` l02: changed `[2,4,5,6,7,8,9,10,12,13,16,17,18,19,21,22,23,25,28,30,32,35,
  37,38,40,42,44,46,47,48,49,51,54,55,56,57,58,59,62,63,64,65,66,67,76,84,87,92,98,102,108,112]`;
  after 128 / only_removed 45 / before 173; sha [51,54,55,56,57,59,62,63,64,65,67] новые,
  `changed=true`, `before_sha256`/id/type как в `06d750a3`; остальные cells без изменений; totals
  1282/343, total_visible 1753, total_slides 503, l02 visible 128/slides 30;
  `visible_sha256 = 39e86e804349dfad39256c9316bf6d4a8eeccf0213d7270b99d0ab1f38f36da5` совпал;
  `slides_sha256 = bfdcd26e…09c` совпал; `reading.all.l02 == reading.lectures.l02`; `numcheck_before["02"]`
  равен d-состоянию (16 ключей), фактический пересчёт совпал (см. §5);
- build/env зелёные; `l02.json` — 128 ячеек, 30 слайдов, `frames`=0; независимый headless:
  **8** walkthrough-боксов в порядке `cell-19`, `cell-23`, `cell-40`, `cell-44`, `cell-49`, `cell-59`,
  `cell-67`, `cell-99` (label «Что показывает вывод», у каждого 1 содержательный `<p>`), **21**
  code-block, **35** `.katex-display`, **overflow ровно `cell-32`** (955/874; `cell-46` не overflow),
  **5** таблиц, `.frames-panel`=0, `input[type=range]`=0, `.cell-interactive`=2, kernel-URL=[],
  ошибок загрузки нет;
- новые фразы [51]/[54]/[55]/[56]/[57]/[59]/[62]/[63]/[64]/[65]/[67] отрендерены и видны; в
  [51]/[54]/[62]/[63] отсутствуют «более 30», `n<30`, «50 на 50», «лечения», «холестерин»; ошибок/
  kernel-URL нет. (В innerText KaTeX разбивает математические буквы в заголовках [56]/[64] на
  отдельные span-ы — это нормальный рендер; исходные тексты/метки в source точны по §2.)

Дополнений в `tests/test_L02_01e.py` не потребовалось. `tests/test_L02_01d.py` адаптирован ровно по
§3.4 (кумулятивные `changed`/source_sha/`l02['changed']`, sha-цикл всех 128 с ноутбуком, боксы
`>=6`/подмножество 6 старых + новые, overflow остался `{cell-32}`, numcheck/TARGETS/негативы/protected
сохранены); a/b/c не менялись и зелёные. Наш `test_l02_01d_03_numcheck_before_equals_actual` остался и
проверяет фактический пересчёт `numcheck_before` на текущем ноутбуке.

## 1. Команды, rc и время

Окружение: `C:\Users\Ivano\Desktop\Hypothesis-Testing-Course\.venv-tests\Scripts\python.exe`;
`TEMP=TMP=TMPDIR=<worktree>/site_out/L02-01e-tester/tmp`. Время — фактическое (в скобках — pytest).

| Команда | rc | Фактический результат |
|---|---:|---|
| `pytest tests/test_L02_01e.py tests/test_L02_01d.py tests/test_L02_01c.py tests/test_L02_01b.py tests/test_L02_01a.py tests/test_P1_04_lecture.py tests/test_P1_05_lecture.py tests/test_P1_07_lecture.py -q` | 0 | **37 passed**; 19.69 с (20.32 с wall) |
| `pytest tests/test_AI_core_untouched.py -q --basetemp=\\?\...\bai` | 0 | **17 passed**; 4.68 с (5.32 с wall) |
| `pytest tests/test_P1_06.py -q -m "not slow and not aggregator"` | 1 | **15 passed, 1 failed, 18 deselected**; 8.50 с; только baseline `test_p106_practices_untouched` |
| `pytest tests/test_V1.py -q -m "not slow and not aggregator" -k "not corpus_total"` | 0 | **27 passed, 4 deselected**; 12.12 с |
| `pytest tests/test_ENV58.py -q` | 1 | 7 passed, 1 failed (`execution_count` у `l02-peeking-pvalue`); 3.69 с |
| `pytest tests/test_ENV06.py -q` | 0 | 13 passed; 4.95 с |
| `pytest tests/test_ENV57c.py -q` | 1 | 6 passed, 1 failed (`render.js`/`dupNote`); 32.49 с |
| `pytest tests/test_V2.py tests/test_V3.py -q` | 1 | **60 passed, 1 failed** (`test_V3.py::test_inv_5_test_b03_cell_lookup_green_on_rev`); 15.85 с |
| `python site/build_site.py` | 0 | `env: lessons 24, slides 503`; 4.50 с |
| `python env/build.py --check` | 0 | `Итог: 24 из 24 ok`; 1.00 с |
| `headless_audit.py` (независимый аудит `site_build`) | 0 | см. §2/§3; 3.99 с |
| `registry_audit.py` | 0 | 128/128 без ошибок; source sha изменились ровно у 11 e-ячеек; все хеши и счётчики совпали |
| `numcheck_audit.py` | 0 | фактический пересчёт current == registry (16 ключей) |
| `pytest tests/test_ENV01.py -q -k diff_within_whitelist` | 1 | 1 failed, 22 deselected; 0.80 с; только давний чужой `.github/workflows/publish_versions.yml` |
| baseline `tests/test_ENV58.py -q` в detached worktree `5c9ef505` | 1 | 7 passed, 1 failed; 3.61 с — то же падение |
| baseline `tests/test_ENV57c.py -q` в `5c9ef505` | 1 | 6 passed, 1 failed; 38.13 с — то же падение |
| baseline `tests/test_V3.py -q -k test_inv_5_test_b03_cell_lookup_green_on_rev` в `5c9ef505` | 1 | 1 failed; 0.89 с — то же падение |
| baseline `tests/test_P1_06.py -q -m "not slow and not aggregator"` в `5c9ef505` | 1 | 15 passed, 1 failed, 18 deselected; 9.50 с — тот же `test_p106_practices_untouched` |

Логи: `site_out/L02-01e-tester/logs/{target,AI-core,P1_06,V1-no-corpus-total,ENV58,ENV06,ENV57c,V2-V3,ENV01-whitelist,build_site,env_check,headless_audit,registry_audit,numcheck_audit,baseline-*}.log`.
Временный baseline-worktree `site_out/L02-01e-tester/base5c9` после проверок удалён.

## 2. Инварианты

### INV-L02-01E-01 — структура/защищённые: подтверждён
Тест: `test_l02_01e_01_structure_and_protected` (`tests/test_L02_01e.py:60–89`). Лог: `target.log`.

```python
assert len(cells) == len(bcells) == 128
changed = [i for i, (a, b) in enumerate(zip(bcells, cells)) if _src(a) != _src(b)]
assert changed == [51, 54, 55, 56, 57, 59, 62, 63, 64, 65, 67]
assert all(cells[i]['cell_type'] == 'markdown' for i in CHANGED)
assert len([c for c in cells if c['cell_type'] == 'code']) == 23
```

Независимая сверка с `5c9ef505`: 128 → 128; changed source `[51,54,55,56,57,59,62,63,64,65,67]`;
changed outputs `[]`; changed metadata `[]`; changed id/type `[]`; 23 code; интерактивы [42]/[48]; PNG/
[58]/[66] не менялись. [17] `PsZii5EdGQID`, [31] `gM_Ap0KwRdda`, [32] `l02-delta-method`: source равен
базе; SHA [31] `3ef0b6bf…0ba7`, [32] `9553a1f7…84ae`; [17]/[32] совпали с `P107_CELLS`; не-source
ключи защищённых без изменений. [50]/[52]/[53]/[58]/[60]/[61]/[66]/[68]/[18]/[22] равны базе; [53]
ATX-якорь `$z$-тест` на месте; 6 ATX-якорей `refs.toml` для l02 единственны; `len(refs02)==6`
проверяется в `test_L02_01a.py`.

### INV-L02-01E-02 — тексты/заголовки/формулы/боксы: подтверждён
Тест: `test_l02_01e_02_texts_headings_formulas_boxes` (`tests/test_L02_01e.py:94–139`).
Лог: `target.log`; независимая сверка source/lengths с базой.

```python
for i, target in TARGETS.items():
    assert _src(cells[i]) == target, i
for i, n in ((56, 1), (57, 1), (64, 5), (65, 1)):
    assert len(re.findall(r'\$\$(.*?)\$\$', _src(cells[i]), re.S)) == n
```

Все 11 e-ячеек точно равны §2; 55/56/57/63/64/65 начинаются ровно жирными метками с двоеточием
`**Предпосылки $z$-теста:**`, `**Формулировка $z$-критерия:**`, `**Критерий принятия решения:**`,
`**Предпосылки $t$-теста:**`, `**Формулировка $t$-критерия:**`, `**Критерий принятия решения:**` и
не содержат ATX; у всех 11 `_atx` пуст. [51]/[54]/[62] — 6/4/3 bullet; [59]/[67] начинаются
`**Что показывает вывод.** `, у [59] 2 абзаца, у [67] 1; [59] содержит FPR/A-A/A-B/мощность/0.014;
[67] — A/A, «разные условия», «левом графике», 10 000/3 000; в [51]/[54]/[62]/[63] нет «более 30»,
`n<30`, «50 на 50», «лечения», «холестерин», «30 наблюдений». Длины [51]/[54]/[55]/[56]/[57]/[59]/
[62]/[63]/[64]/[65]/[67] = 852/702/883/1002/1208/639/507/1265/2000/1236/321 — в пределах 1050/1000/
1500/1450/1900/950/750/2400/3200/1900/500. Формулы: [56] Z для разности средних, [57] ДИ z, [64] пять
display (одновыборочный t, Стьюдент, Welch t, df Саттертуэйта, paired t), [65] ДИ Welch; обозначения
и смысл сохранены; новых чисел/ссылок/ATX нет.

### INV-L02-01E-03 — реестры/стражи/кумулятивные тесты: подтверждён
Тест: `test_l02_01e_03_registries_and_numcheck` (`tests/test_L02_01e.py:144–209`). Логи: `target.log`,
`registry_audit.log`, `numcheck_audit.log`, `AI-core.log`.

```python
assert rec['source_sha256'] == _sha(_src(c))
assert (rec['source_sha256'] != old['source_sha256']) == (i in CHANGED)
assert ai.l0201_problems(nb) == []
assert l02['changed'] == expected_changed
assert pr['numcheck_before']['02'] == old_pr['numcheck_before']['02']
assert len(pr['numcheck_before']['02']) == 16
```

l0201: 128 cells; `notebook_meta_sha256` совпал с ноутбуком и с `5c9ef505`; `cells_err=[]`; source sha
изменились ровно у 11 e-ячеек, metadata sha не изменились. `l0201_problems(nb)==[]`; мутации source в
CHANGED + [17,31,32], metadata ячейки/ноутбука, удаление ячейки → non-empty; AI-core 17 passed.
P1-04/05/07 зелёные; их код в слое не менялся. `test_L02_01a/b/c` не менялись и зелёные;
`test_L02_01d.py` адаптирован ровно по §3.4 (дифф проверен); все 37 тестов зелёные.

p106: changed точно `[2,4,5,6,7,8,9,10,12,13,16,17,18,19,21,22,23,25,28,30,32,35,37,38,40,42,44,46,47,48,
49,51,54,55,56,57,58,59,62,63,64,65,66,67,76,84,87,92,98,102,108,112]`; для 11 e-ячеек sha = sha256
нового source, `changed=true`, `before_sha256` как в `06d750a3`/`5c9ef505`, id/type `markdown`;
остальные cells без изменений. after 128 / only_removed 45 / before 173; totals 1282/343; total_visible
1753 / total_slides 503; l02 visible 128/slides 30; `visible_sha256` = `39e86e80…6da5` совпал;
`slides_sha256` = `bfdcd26e…` совпал; `numcheck_before["02"]` — 16 ключей, совпадает с d-состоянием
(фактический пересчёт current == registry подтверждён `numcheck_audit.py` и добавленным в d тестом
`test_l02_01d_03_numcheck_before_equals_actual`, входящим в целевой прогон; старых 5 ключей нет).

### INV-L02-01E-04 — build/headless: подтверждён
Тест: `test_l02_01e_04_build_and_headless` (`tests/test_L02_01e.py:214–268`). Логи: `target.log`,
`build_site.log`, `env_check.log`, `headless_audit.log`.

```python
assert [b['id'] for b in got['boxes']] == ['cell-19', 'cell-23', 'cell-40', 'cell-44', 'cell-49', 'cell-59', 'cell-67', 'cell-99']
assert got['codeBlocks'] == 21 and got['katex'] == 35
assert {x['id'] for x in got['overflow']} == {'cell-32'}
assert got['tables'] == 5 and got['pan'] == 0 and got['ranges'] == 0 and got['interactive'] == 2
```

Сборка 24/503, env-check 24/24. Независимый headless (viewport 1258×802): `.cell` 125 (3 пустых md
опущены чтением; в `l02.json` 128), **8 боксов** ровно в порядке `19,23,40,44,49,59,67,99`, у каждого
label «Что показывает вывод» и 1 содержательный `<p>`; `details.code-block` 21; `.katex-display` 35;
overflow ровно `cell-32` (955/874), `cell-46` не overflow; таблиц 5; `frames-panel` 0;
`input[type=range]` 0; `.cell-interactive` 2; kernel-URL=[]; http-failure (кроме favicon) нет. Новые
фразы [51]/[54]/[55]/[56]/[57]/[59]/[62]/[63]/[64]/[65]/[67] отрендерены; в [51]/[54]/[62]/[63] нет
«более 30»/`n<30`/«50 на 50»/«лечения»/«холестерин». KaTeX в заголовках [56]/[64] разбивает буквы
`z`/`t` на отдельные span-ы — это нормальный рендер, не дефект; точные source-метки проверены тестом.

### INV-L02-01E-05 — границы/отчёты: подтверждён
`git diff --name-status 5c9ef505..b5b2f009` — ровно 6 разрешённых путей:
`lecture.ipynb` лекции 02, `reports/coder-L02-01e.md`, `tests/l0201_registry.json`,
`tests/p106_registry.json`, `tests/test_L02_01d.py`, `tests/test_L02_01e.py`.
`env/*`, `practice-kit/*`, `figures/l02`, `assets/*`, `tests/test_L01_*`, `tests/l0104_registry.json`,
`tests/test_P1_06.py`, `tests/test_AI_core_untouched.py`, `tests/test_P1_04_lecture.py`,
`tests/test_P1_05_lecture.py`, `tests/test_P1_07_lecture.py`, `tests/test_ENV01.py`, README/docs — не
менялись; a/b/c-тесты не менялись; Teacher/student/Lectoria не синхронизировались; слой не влит в
main. Отчёт кодера на месте; чужие `IMPROVEMENT-BACKLOG.md`, `specs/L02-01*.md`,
`reports/orchestrator-L02-01*.md` не коммитятся.

## 3. Матрица INV / доказательства

| INV | Тест | Лог/доказательство | Статус |
|---|---|---|---|
| L02-01E-01 | `test_l02_01e_01_structure_and_protected` | `target.log`; независимая сверка с `5c9ef505` | подтверждён |
| L02-01E-02 | `test_l02_01e_02_texts_headings_formulas_boxes` | `target.log`; source/длины/дисплеи/негативы | подтверждён |
| L02-01E-03 | `test_l02_01e_03_registries_and_numcheck` + `test_l02_01d_03_numcheck_before_equals_actual` + AI-core/P1 | `registry_audit.log`, `numcheck_audit.log`, `AI-core.log`, `target.log` | подтверждён |
| L02-01E-04 | `test_l02_01e_04_build_and_headless` | `build_site.log`, `env_check.log`, `headless_audit.log` | подтверждён |
| L02-01E-05 | `test_l02_01e_05_boundaries_and_reports` + git diff | `git diff --name-status 5c9ef505..b5b2f009` | подтверждён |

## 4. Математическая / смысловая сверка

Слой редакционный: меняются только тексты 11 markdown-ячеек; код/выводы/PNG/интерактивы сохранены.
[51] корректно различает статистическую значимость, p-value (не вероятность H0), параметрические/
непараметрические критерии и ДИ. [54]/[55]/[56]/[57] сохраняют определение z-теста, 4 направления,
3 предпосылки (нормальность/ЦПТ, независимость, известная σ или большой n без универсального порога),
гипотезы H0/H1, формулу Z и ДИ с z-квантилем; смысл и знаки не изменены. [62]/[63]/[64]/[65] сохраняют
определение t-теста, 3 направления, 3 предпосылки (включая Student vs Welch и поведение ошибки I рода
при разных дисперсиях/малых выборках), 5 формул (t одно-, Стьюдент, Welch t, df Саттертуэйта, paired t),
df, σ_D для случайного/парного подбора и ДИ Welch с t-квантилем; формулы/обозначения эквивалентны
базе. [59] корректно разделяет FPR (A/A при H0 ≈0.05) и мощность (A/B с эффектом), указывает ±2·MCSE
≈ ±0.014 при 1 000 повторах как шум симуляции и описывает панели/цвета. [67] корректно фиксирует
A/A-диагональ (FPR под контролем), несравнимость мощностей из-за разных условий (10 000 наблюдений vs
3 000 пар) и левый график как разницу внутри пары. Новых чисел/ссылок/ATX/якорей нет; `numcheck_before`
остался 16-ключевым и совпал с фактическим пересчётом. Замечаний к математике/смыслу не выявлено.

## 5. Baseline-падения и почему это не регрессия

В detached worktree `5c9ef505` воспроизведены ровно те же падения, что на текущем HEAD (см. таблицу):

- **`test_P1_06::test_p106_practices_untouched`** — 15 passed / 1 failed, те же
  `practice-kit/cases/p2..p7/.../llm/blocks.json`; `practice-kit` в слое не менялся.
- **`test_ENV58::test_inv_58_1_new_cell_placement_source_and_outputs`** — 7 passed / 1 failed
  (`execution_count` у `l02-peeking-pvalue`); не регрессия.
- **`test_ENV57c::test_env177_render_skips_empty_stream_js`** — 6 passed / 1 failed (`render.js`/
  `dupNote`); `env/*`/render.js не менялись — не регрессия.
- **`test_V3.py::test_inv_5_test_b03_cell_lookup_green_on_rev`** — 1 failed (0 ячеек 01 с «(см. П1»,
  исторический B03); `test_V3.py` не менялся — не регрессия.
- **`test_ENV01E_diff_within_whitelist`** — только давний F7 чужой `.github/workflows/publish_versions.yml`;
  ENV01 в слое не менялся. F7/исторические падения не чинились.

## 6. Замечания / открытые вопросы оркестратору

1. **Пробелов покрытия не найдено:** `tests/test_L02_01e.py` (5 тестов, INV-01…05) и адаптированный
   `tests/test_L02_01d.py` покрывают структуру, точные тексты/метки/дисплеи/боксы, реестры, numcheck,
   AI-core/P1-стражи, build/headless и границы. Тестером тесты в этом слое не изменялись; тестовый
   коммит не требуется — только отчёт.
2. **`numcheck_before["02"]`:** 16 ключей, без изменений относительно `5c9ef505`; фактический пересчёт
   current == registry подтверждён (`numcheck_audit.py`; тест тестера из d-слоя входит в целевой прогон).
   Пять ранее удалённых устаревших ключей отсутствуют.
3. **`main` ушёл вперёд:** `HEAD b5b2f009` основан на `5c9ef505` (цепочка от `06d750a3`), но на момент
   отчёта `main = 1822e6cb`; `main` не предок ветки; P1-10/чужие ветки не трогались. Перед вливанием
   L02-01e или финальным z нужен перенос на актуальный `main` и повтор затронутых проверок.
4. **Headless-ширина:** viewport помощника 1258×802 (окно 1280×900); overflow ровно `#cell-32` (955/874,
   защищённый); `#cell-46` не overflow. Боксы: 8, у каждого label «Что показывает вывод» и 1
   содержательный `<p>` (включая [59]/[67] и [99]).
5. **Синхронизация Teacher/student/Lectoria и merge в main** не выполнялись — только L02-01z; слой
   остаётся in progress до z и явного решения оркестратора. Чужие `IMPROVEMENT-BACKLOG.md` (M),
   `specs/L02-01*.md`, `reports/orchestrator-L02-01*.md` (untracked) не мои и не коммитятся.
