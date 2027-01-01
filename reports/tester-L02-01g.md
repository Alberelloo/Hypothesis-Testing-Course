# L02-01g — отчёт тестера

**Спека:** `specs/L02-01g.md` v1.1 · **Стандарт:** `specs/STYLE-01.md` v1.0 · **Родитель:**
`specs/L02-01.md` v1.0. **База слоя:** `7f2f034f` (принятый L02-01f); **ветка/worktree:** `l02-01`,
`.course-tools/work/l02-01`; **проверяемый коммит кодера:** `6e56d81e`
(`L02-01g: слой STYLE-01 для лекции 02 — compare_groups, демо, корректность и p-value`).
**Роль:** тестер-исполнитель; окончательный вердикт — за оркестратором GLM 5.4.

## 0. Сводка

**Все INV-L02-01G-01…05 подтверждены; провалов реализации и пробелов покрытия, требующих дописывания
тестов, не найдено.** Целевой контур `test_L02_01g + test_L02_01f + test_L02_01e + test_L02_01d +
test_L02_01c + test_L02_01b + test_L02_01a + P1_04_lecture + P1_05_lecture + P1_07_lecture` —
**47 passed** (37 после e + 5 f + 5 g; включая numcheck-тест тестера в d-слое); `test_AI_core_untouched`
— **17 passed**; `test_P1_06` fast — **15 passed, 1 failed** (только baseline `test_p106_practices_untouched`);
`test_V1` без `corpus_total` — **27 passed, 4 deselected**; `test_ENV06` — 13 passed; `test_V2 +
test_V3` — 60 passed, 1 failed (baseline V3); `site/build_site.py` — rc 0 (24/503); `env/build.py
--check` — **24 из 24 ok**. `tests/test_L02_01g.py` тестером не изменялся: его 5 тестов покрывают
INV-01…05; дополнений не потребовалось.

Независимо установлено:
- ноутбук 02 — **128 ячеек**; относительно `7f2f034f` изменён `source` **ровно у [94], [99], [101],
  [103]** (4 markdown); outputs, metadata, id, type, execution_count всех 128 ячеек совпадают с базой;
  23 code-ячейки, 2 интерактива ([42]/[48]), PNG/[96]/[97]/[98]/[102] и остальные outputs не менялись;
  [95]/[96]/[97]/[98]/[102]/[100]/[42]/[48]/[17]/[31]/[32]/[18]/[22] source и metadata равны базе
  (у [98] сохранены `tags:["hide-input"]` и `jupyter.source_hidden:true`); [17]/[31]/[32] SHA сохранены;
  6 ATX-якорей (включая `$\chi^2$-тест`, `$z$-тест`, `MDE & sample size calculation`) единственны;
  30 слайдов сохранены;
- [94] — точный сокращённый текст: `### Функция: сравнение двух групп по своему логу` сохранён;
  `compare_groups(df, group_col, value_col, control, treatment, method=...)`, `EffectResult`, поля
  `estimate`/`ci_low`/`ci_high`/`p_value`/`se`/`n_control`/`n_treatment`/`details`, методы `'welch'`/
  `'z'`/`'bootstrap'`, предупреждения о единице рандомизации/заказе/сессии, SRM, `ValueError`, ковариаты;
  нет «занятие 01», «занятие 05», «позже в курсе», «раздел „Несоблюдение…“ ниже»; длина 1880 ≤ 2300;
- [99] — verdict-бокс начинается `**Что показывает вывод.** `, первый абзац заканчивается «…иллюстрация,
  а не проверка покрытия.»; содержит 217.08, 92.70, «внутри всех трёх интервалов», «один прогон»;
  все детали plain-текстом вне бокса: 4 bullet (Данные; Уэлч и z; Бутстреп; Сверка) + последний абзац
  про `plot_effects`; числа 2000, 72.17, 362.00, 72.21, 361.96, 0.0033, 68.74, 357.11, 0.0045, `NaN`,
  `seed`, `n_resamples`, «B14 сверка с лекцией: OK» сохранены; длина 1423 ≤ 1700;
- [101] — без ATX и без повтора «Проверка корректности критерия» (заголовок только в [100] `###`);
  содержит A/A-тест, FPR/ошибку I рода, A/B-тест, мощность/ошибку II рода, MDE, data-drift, два выхода
  при сомнениях; длина 1263 ≤ 1800;
- [103] — новый verdict-бокс: первый абзац про равномерность p-value при H0 и точку (α,1−β) при H1;
  далее plain-вывод/пояснения; ровно **1** display-формула с `\mid`, `\mathbb{P}`, `[0,1]`;
  длина 1149 ≤ 1700; [94]/[99]/[101]/[103] без новых чисел/ссылок/ATX (кроме сохранённого ATX [94]);
- `tests/l0201_registry.json` — 128 cells; `notebook_meta_sha256` тот же, что в `7f2f034f`; source sha
  изменились ровно у `[94,99,101,103]`; metadata/id/type без изменений; `l0201_problems(nb)==[]`;
  мутации source/metadata/числа ячеек дают non-empty;
- `tests/p106_registry.json` l02: changed `[2,4,5,6,7,8,9,10,12,13,16,17,18,19,21,22,23,25,28,30,32,35,
  37,38,40,42,44,46,47,48,49,51,54,55,56,57,58,59,62,63,64,65,66,67,73,74,75,76,77,81,82,83,84,85,87,
  88,91,92,93,94,98,99,101,102,103,108,112]`; after 128 / only_removed 45 / before 173; sha
  [94,99,101,103] новые, `changed=true`, `before_sha256`/id/type как в `06d750a3`; остальные cells без
  изменений; totals 1282/343, total_visible 1753, total_slides 503, l02 visible 128/slides 30;
  `visible_sha256 = 1b2175f1…47cc` совпал; `slides_sha256 = bfdcd26e…09c` совпал;
  `reading.all.l02 == reading.lectures.l02`; `numcheck_before["02"]` — 16 ключей, равен d/e/f-состоянию,
  фактический пересчёт совпал (см. §5);
- build/env зелёные; `l02.json` — 128 ячеек, 30 слайдов, `frames`=0; независимый headless:
  **13** walkthrough-боксов в порядке `cell-19`, `cell-23`, `cell-40`, `cell-44`, `cell-49`, `cell-59`,
  `cell-67`, `cell-77`, `cell-85`, `cell-88`, `cell-93`, `cell-99`, `cell-103` (label «Что показывает
  вывод», у каждого 1 содержательный `<p>`), **21** code-block, **35** `.katex-display`, **overflow
  ровно `cell-32`** (955/874; `cell-46` не overflow), **5** таблиц, `.frames-panel`=0, `input[type=range]`=0,
  `.cell-interactive`=2, kernel-URL=[], ошибок загрузки нет;
- [98] `b14-plot` в DOM: `<details class="code-block">` присутствует, summary «Код · 21 строка»,
  изначально `open=false`; после открытия в тексте виден исходник с `def plot_effects`; metadata
  `hide-input`/`source_hidden` не изменена;
- новые фразы [94]/[99]/[101]/[103] отрендерены и видны; старые внутренние отсылки в [94]
  («занятие 01», «занятие 05», «позже в курсе», «раздел „Несоблюдение…“ ниже») отсутствуют; в [101]
  нет дубля «Проверка корректности критерия» (глобально заголовок есть в [100]).

Дополнений в `tests/test_L02_01g.py` не потребовалось. `tests/test_L02_01f.py` адаптирован ровно по
§3.4 (кумулятивные `changed`/source_sha/`l02['changed']`, sha-цикл всех 128 с ноутбуком, боксы
`>=12`/подмножество 12 старых + новые, overflow `{cell-32}`, numcheck/TARGETS/негативы/protected
сохранены); a–e не менялись и зелёные. Наш `test_l02_01d_03_numcheck_before_equals_actual` остался и
проверяет фактический пересчёт `numcheck_before` на текущем ноутбуке.

## 1. Команды, rc и время

Окружение: `C:\Users\Ivano\Desktop\Hypothesis-Testing-Course\.venv-tests\Scripts\python.exe`;
`TEMP=TMP=TMPDIR=<worktree>/site_out/L02-01g-tester/tmp`. Время — фактическое (в скобках — pytest).

| Команда | rc | Фактический результат |
|---|---:|---|
| `pytest tests/test_L02_01g.py tests/test_L02_01f.py tests/test_L02_01e.py tests/test_L02_01d.py tests/test_L02_01c.py tests/test_L02_01b.py tests/test_L02_01a.py tests/test_P1_04_lecture.py tests/test_P1_05_lecture.py tests/test_P1_07_lecture.py -q` | 0 | **47 passed**; 33.87 с (35.22 с wall) |
| `pytest tests/test_AI_core_untouched.py -q --basetemp=\\?\...\bai` | 0 | **17 passed**; 6.03 с (6.84 с wall) |
| `pytest tests/test_P1_06.py -q -m "not slow and not aggregator"` | 1 | **15 passed, 1 failed, 18 deselected**; 11.57 с; только baseline `test_p106_practices_untouched` |
| `pytest tests/test_V1.py -q -m "not slow and not aggregator" -k "not corpus_total"` | 0 | **27 passed, 4 deselected**; 14.56 с |
| `pytest tests/test_ENV58.py -q` | 1 | 7 passed, 1 failed (`execution_count` у `l02-peeking-pvalue`); 5.73 с |
| `pytest tests/test_ENV06.py -q` | 0 | 13 passed; 7.16 с |
| `pytest tests/test_ENV57c.py -q` | 1 | 6 passed, 1 failed (`render.js`/`dupNote`); 45.93 с |
| `pytest tests/test_V2.py tests/test_V3.py -q` | 1 | **60 passed, 1 failed** (`test_V3.py::test_inv_5_test_b03_cell_lookup_green_on_rev`); 18.71 с |
| `python site/build_site.py` | 0 | `env: lessons 24, slides 503`; 5.60 с |
| `python env/build.py --check` | 0 | `Итог: 24 из 24 ok`; 0.93 с |
| `headless_audit.py` (независимый аудит `site_build`) | 0 | см. §2/§3; 5.85 с |
| `registry_audit.py` | 0 | 128/128 без ошибок; source sha изменились ровно у [94,99,101,103]; все хеши и счётчики совпали |
| `numcheck_audit.py` | 0 | фактический пересчёт current == registry (16 ключей) |
| `pytest tests/test_ENV01.py -q -k diff_within_whitelist` | 1 | 1 failed, 22 deselected; 1.47 с; только давний чужой `.github/workflows/publish_versions.yml` |
| baseline `tests/test_ENV58.py -q` в detached worktree `7f2f034f` | 1 | 7 passed, 1 failed; 8.39 с — то же падение |
| baseline `tests/test_ENV57c.py -q` в `7f2f034f` | 1 | 6 passed, 1 failed; 46.65 с — то же падение |
| baseline `tests/test_V3.py -q -k test_inv_5_test_b03_cell_lookup_green_on_rev` в `7f2f034f` | 1 | 1 failed; 0.88 с — то же падение |
| baseline `tests/test_P1_06.py -q -m "not slow and not aggregator"` в `7f2f034f` | 1 | 15 passed, 1 failed, 18 deselected; 10.61 с — тот же `test_p106_practices_untouched` |

Логи: `site_out/L02-01g-tester/logs/{target,AI-core,P1_06,V1-no-corpus-total,ENV58,ENV06,ENV57c,V2-V3,ENV01-whitelist,build_site,env_check,headless_audit,registry_audit,numcheck_audit,baseline-*}.log`.
Временный baseline-worktree `site_out/L02-01g-tester/base7f2` после проверок удалён.

## 2. Инварианты

### INV-L02-01G-01 — структура/защищённые: подтверждён
Тест: `test_l02_01g_01_structure_and_protected` (`tests/test_L02_01g.py:60–94`). Лог: `target.log`.

```python
assert len(cells) == len(bcells) == 128
changed = [i for i, (a, b) in enumerate(zip(bcells, cells)) if _src(a) != _src(b)]
assert changed == [94, 99, 101, 103]
assert all(cells[i]['cell_type'] == 'markdown' for i in CHANGED)
assert len([c for c in cells if c['cell_type'] == 'code']) == 23
```

Независимая сверка с `7f2f034f`: 128 → 128; changed source `[94,99,101,103]`; changed outputs `[]`;
changed metadata `[]`; changed id/type `[]`; 23 code; интерактивы [42]/[48]; PNG/[96]/[97]/[98]/[102] не
менялись. [17] `PsZii5EdGQID`, [31] `gM_Ap0KwRdda`, [32] `l02-delta-method`: source равен базе; SHA [31]
`3ef0b6bf…0ba7`, [32] `9553a1f7…84ae`; [17]/[32] совпали с `P107_CELLS`; не-source ключи защищённых без
изменений. [95]/[96]/[97]/[98]/[102]/[100]/[42]/[48]/[18]/[22] равны базе; [100] ATX «Проверка
корректности критерия»; [101] ATX пуст; у [98] metadata `hide-input`/`source_hidden` совпадает с базой;
6 ATX-якорей `refs.toml` для l02 единственны; `len(refs02)==6` проверяется в `test_L02_01a.py`.

### INV-L02-01G-02 — тексты/боксы/формулы/функция: подтверждён
Тест: `test_l02_01g_02_texts_boxes_formula_and_function` (`tests/test_L02_01g.py:99–141`).
Лог: `target.log`; независимая сверка source/lengths с базой.

```python
for i, target in TARGETS.items():
    assert _src(cells[i]) == target, i
assert len(_paras(_src(cells[99]))) == 3
assert _atx(s101) == [] and 'Проверка корректности критерия' not in s101
blocks = re.findall(r'\$\$(.*?)\$\$', s103, re.S)
assert len(blocks) == 1 and '\\mid' in blocks[0] and '\\mathbb{P}' in blocks[0]
```

[94] — точный текст с сохранённым ATX-заголовком, API/полями `estimate`/`ci_low`/`ci_high`/`p_value`/
`se`/`details`, методами `welch`/`z`/`bootstrap`, `ValueError`, SRM, единицей рандомизации; без
«занятие 01»/«занятие 05»/«позже в курсе»/«раздел „Несоблюдение…“ ниже». [99] — первый абзац-бокс
(217.08, 92.70, внутри всех трёх интервалов, один прогон-иллюстрация), затем 4 bullet (Данные; Уэлч и z;
Бутстреп; Сверка) и последний plain-абзац про `plot_effects`; все числа/факты базы сохранены (2000,
72.17, 362.00, 72.21, 361.96, 0.0033, 68.74, 357.11, 0.0045, `NaN`, `seed`, `n_resamples`, «B14 сверка
с лекцией: OK»). [101] — без ATX/дубля заголовка, A/A-FPR, A/B-мощность, ошибка II рода, MDE, data-drift,
два выхода при сомнениях. [103] — verdict-бокс, plain-пояснения, ровно 1 display-формула с `\mid`,
равномерность p-value при H0 и точка (α,1−β) при H1. Длины [94]/[99]/[101]/[103] = 1880/1423/1263/1149 —
в пределах 2300/1700/1800/1700; новых ссылок/ATX (кроме сохранённого [94]) нет.

### INV-L02-01G-03 — реестры/стражи/кумулятивные тесты: подтверждён
Тест: `test_l02_01g_03_registries_and_numcheck` (`tests/test_L02_01g.py:146–210`). Логи: `target.log`,
`registry_audit.log`, `numcheck_audit.log`, `AI-core.log`.

```python
assert rec['source_sha256'] == _sha(_src(c))
assert (rec['source_sha256'] != old['source_sha256']) == (i in CHANGED)
assert ai.l0201_problems(nb) == []
assert l02['changed'] == expected_changed
assert pr['numcheck_before']['02'] == old_pr['numcheck_before']['02']
assert len(pr['numcheck_before']['02']) == 16
```

l0201: 128 cells; `notebook_meta_sha256` совпал с ноутбуком и с `7f2f034f`; `cells_err=[]`; source sha
изменились ровно у `[94,99,101,103]`, metadata sha не изменились. `l0201_problems(nb)==[]`; мутации
source в CHANGED + [17,31,32], metadata ячейки/ноутбука, удаление ячейки → non-empty; AI-core 17 passed.
P1-04/05/07 зелёные; их код в слое не менялся. `test_L02_01a/b/c/d/e` не менялись и зелёные;
`test_L02_01f.py` адаптирован ровно по §3.4 (дифф проверен); все 47 тестов зелёные.

p106: changed точно `[2,4,5,6,7,8,9,10,12,13,16,17,18,19,21,22,23,25,28,30,32,35,37,38,40,42,44,46,47,48,
49,51,54,55,56,57,58,59,62,63,64,65,66,67,73,74,75,76,77,81,82,83,84,85,87,88,91,92,93,94,98,99,101,
102,103,108,112]`; для 4 g-ячеек sha = sha256 нового source, `changed=true`, `before_sha256` как в
`06d750a3`/`7f2f034f`, id/type `markdown`; остальные cells без изменений. after 128 / only_removed 45 /
before 173; totals 1282/343; total_visible 1753 / total_slides 503; l02 visible 128/slides 30;
`visible_sha256` = `1b2175f1…47cc` совпал; `slides_sha256` = `bfdcd26e…` совпал; `numcheck_before["02"]`
— 16 ключей, совпадает с d/e/f-состоянием; фактический пересчёт current == registry подтверждён
`numcheck_audit.py` и тестом `test_l02_01d_03_numcheck_before_equals_actual`, входящим в целевой прогон;
5 старых устаревших ключей отсутствуют.

### INV-L02-01G-04 — build/headless: подтверждён
Тест: `test_l02_01g_04_build_and_headless` (`tests/test_L02_01g.py:215–274`). Логи: `target.log`,
`build_site.log`, `env_check.log`, `headless_audit.log`.

```python
assert [b['id'] for b in got['boxes']] == ['cell-19', 'cell-23', 'cell-40', 'cell-44', 'cell-49', 'cell-59', 'cell-67', 'cell-77', 'cell-85', 'cell-88', 'cell-93', 'cell-99', 'cell-103']
assert got['codeBlocks'] == 21 and got['katex'] == 35
assert {x['id'] for x in got['overflow']} == {'cell-32'}
assert got['tables'] == 5 and got['pan'] == 0 and got['ranges'] == 0 and got['interactive'] == 2
assert got['d98'] and 'def plot_effects' in got['t98']
```

Сборка 24/503, env-check 24/24. Независимый headless (viewport 1258×802): `.cell` 125 (3 пустых md
опущены чтением; в `l02.json` 128), **13 боксов** ровно в порядке `19,23,40,44,49,59,67,77,85,88,93,99,103`,
у каждого label «Что показывает вывод» и 1 содержательный `<p>`; `details.code-block` 21;
`.katex-display` 35; overflow ровно `cell-32` (955/874); таблиц 5; `frames-panel` 0;
`input[type=range]` 0; `.cell-interactive` 2; kernel-URL=[]; http-failure (кроме favicon) нет.
`#cell-98` (`b14-plot`): `<details class="code-block">` есть, summary «Код · 21 строка», изначально
`open=false`; после раскрытия текст содержит `def plot_effects` и исходник (коллапс, не hide).
Новые фразы [94]/[99]/[101]/[103] видны (compare_groups, EffectResult, `'welch'`, ValueError, 217.08,
«истинная разница средних генератора — 92.70», «B14 сверка с лекцией: OK», data-drift, «равномерно на»,
«точку», «Проверка корректности критерия»); в [94] отсутствуют «занятие 01»/«занятие 05»/«позже в курсе»/
«раздел „Несоблюдение…“ ниже»; в [101] нет дубля «Проверка корректности критерия».

### INV-L02-01G-05 — границы/отчёты: подтверждён
`git diff --name-status 7f2f034f..6e56d81e` — ровно 6 разрешённых путей:
`lecture.ipynb` лекции 02, `reports/coder-L02-01g.md`, `tests/l0201_registry.json`,
`tests/p106_registry.json`, `tests/test_L02_01f.py`, `tests/test_L02_01g.py`.
`env/*`, `practice-kit/*`, `figures/l02`, `assets/*`, `tests/test_L01_*`, `tests/l0104_registry.json`,
`tests/test_P1_06.py`, `tests/test_AI_core_untouched.py`, `tests/test_P1_04_lecture.py`,
`tests/test_P1_05_lecture.py`, `tests/test_P1_07_lecture.py`, `tests/test_ENV01.py`, README/docs — не
менялись; a–e-тесты не менялись; Teacher/student/Lectoria не синхронизировались; слой не влит в main.
Отчёт кодера на месте; чужие `IMPROVEMENT-BACKLOG.md`, `specs/L02-01*.md`,
`reports/orchestrator-L02-01*.md` не коммитятся.

## 3. Матрица INV / доказательства

| INV | Тест | Лог/доказательство | Статус |
|---|---|---|---|
| L02-01G-01 | `test_l02_01g_01_structure_and_protected` | `target.log`; независимая сверка с `7f2f034f` | подтверждён |
| L02-01G-02 | `test_l02_01g_02_texts_boxes_formula_and_function` | `target.log`; source/длины/формула/негативы | подтверждён |
| L02-01G-03 | `test_l02_01g_03_registries_and_numcheck` + `test_l02_01d_03_numcheck_before_equals_actual` + AI-core/P1 | `registry_audit.log`, `numcheck_audit.log`, `AI-core.log`, `target.log` | подтверждён |
| L02-01G-04 | `test_l02_01g_04_build_and_headless` | `build_site.log`, `env_check.log`, `headless_audit.log` | подтверждён |
| L02-01G-05 | `test_l02_01g_05_boundaries_and_reports` + git diff | `git diff --name-status 7f2f034f..6e56d81e` | подтверждён |

## 4. Математическая / смысловая сверка

Слой редакционный: меняются только тексты 4 markdown-ячеек; код/выводы/PNG/интерактивы/метаданные
[98] сохранены. [94] корректно документирует `compare_groups`: абсолютный эффект treatment−control,
относительный эффект не считается; `ci_low/ci_high` — двусторонний интервал `conf_level`; `p_value` —
двусторонний для H0 о равенстве средних; `se` для bootstrap `None`; welch с SE и df Уэлча–Саттертуэйта
и оговоркой о недооценке покрытия при тяжёлых хвостах/малых группах; z с той же SE и нормальным
квантилем; bootstrap — перцентильный интервал и p-value по сдвинутым к общему среднему группам; единица
рандомизации/агрегация до пользователя; SRM функция не проверяет; пропуски/неизвестный method/малая
группа → ValueError; ковариаты не учитываются. [99] верно читает демо: оценка 217.08 при истинной
разнице средних 92.70; все три интервала накрывают истину; оценка отличается из-за случайной ошибки,
решение по интервалу; один прогон — иллюстрация; Уэлч 72.17–362.00 и z 72.21–361.96, p=0.0033; на
малых группах z уже; bootstrap 68.74–357.11, p=0.0045, `se=NaN`, зависит от seed/n_resamples; сверка
с `two_sample_t_test`/`two_sample_z_test`/`bootstrap_compare_means` OK; `plot_effects` применим к списку
результатов. [101] корректно различает A/A (FPR/ошибка I рода при H0) и A/B с эффектом MDE (мощность,
ошибка II рода = 1−мощность), описывает исторические данные и data-drift с двумя стратегиями. [103]
корректно связывает контроль ошибки I рода при всех α с равномерностью p-value при H0 (непрерывная
статистика) и точку (α,1−β) F(p) при H1 через P(p≥α|H1)=β; формула сохранена с `\mid`. Новых чисел/
ссылок/ATX нет; `numcheck_before` 16 ключей совпал с фактическим пересчётом. Замечаний к математике/
смыслу не выявлено.

## 5. Baseline-падения и почему это не регрессия

В detached worktree `7f2f034f` воспроизведены ровно те же падения, что на текущем HEAD (см. таблицу):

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

1. **Пробелов покрытия не найдено:** `tests/test_L02_01g.py` (5 тестов, INV-01…05) и адаптированный
   `tests/test_L02_01f.py` покрывают структуру, точные тексты/боксы/формулу/функцию, реестры, numcheck,
   AI-core/P1-стражи, build/headless (включая раскрытие `b14-plot`) и границы. Тестером тесты в этом
   слое не изменялись; тестовый коммит не требуется — только отчёт.
2. **`numcheck_before["02"]`:** 16 ключей, без изменений относительно `7f2f034f`; фактический пересчёт
   current == registry подтверждён (`numcheck_audit.py`; тест тестера из d-слоя входит в целевой прогон).
3. **`main` ушёл вперёд:** `HEAD 6e56d81e` основан на `7f2f034f` (цепочка от `06d750a3`), но на момент
   отчёта `main = a67de6f4`; `main` не предок ветки; P1-10/чужие ветки не трогались. Перед вливанием
   L02-01g или финальным z нужен перенос на актуальный `main` и повтор затронутых проверок.
4. **Headless-ширина:** viewport помощника 1258×802 (окно 1280×900); overflow ровно `#cell-32` (955/874,
   защищённый); `#cell-46` не overflow. Боксы: 13, у каждого label «Что показывает вывод» и 1
   содержательный `<p>`; у `b14-plot` (`#cell-98`) `<details class="code-block">` изначально закрыт
   (collapse), после открытия виден `def plot_effects`; metadata/теги не менялись.
5. **Синхронизация Teacher/student/Lectoria и merge в main** не выполнялись — только L02-01z; слой
   остаётся in progress до z и явного решения оркестратора. Чужие `IMPROVEMENT-BACKLOG.md` (M),
   `specs/L02-01*.md`, `reports/orchestrator-L02-01*.md` (untracked) не мои и не коммитятся.
