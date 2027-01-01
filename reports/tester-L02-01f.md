# L02-01f — отчёт тестера

**Спека:** `specs/L02-01f.md` v1.1 · **Стандарт:** `specs/STYLE-01.md` v1.0 · **Родитель:**
`specs/L02-01.md` v1.0. **База слоя:** `fe6d4a1d` (принятый L02-01e); **ветка/worktree:** `l02-01`,
`.course-tools/work/l02-01`; **проверяемый коммит кодера:** `72ca9d80`
(`L02-01f: слой STYLE-01 для лекции 02 — непараметрические критерии, бутстреп и боксы`).
**Роль:** тестер-исполнитель; окончательный вердикт — за оркестратором GLM 5.4.

## 0. Сводка

**Все INV-L02-01F-01…05 подтверждены; провалов реализации и пробелов покрытия, требующих дописывания
тестов, не найдено.** Целевой контур `test_L02_01f + test_L02_01e + test_L02_01d + test_L02_01c +
test_L02_01b + test_L02_01a + P1_04_lecture + P1_05_lecture + P1_07_lecture` — **42 passed**
(37 после e, включая numcheck-тест тестера в d-слое, + 5 новых f); `test_AI_core_untouched` — **17
passed**; `test_P1_06` fast — **15 passed, 1 failed** (только baseline `test_p106_practices_untouched`);
`test_V1` без `corpus_total` — **27 passed, 4 deselected**; `test_ENV06` — 13 passed; `test_V2 +
test_V3` — 60 passed, 1 failed (baseline V3); `site/build_site.py` — rc 0 (24/503); `env/build.py
--check` — **24 из 24 ok**. `tests/test_L02_01f.py` тестером не изменялся: его 5 тестов покрывают
INV-01…05; дополнений не потребовалось.

Независимо установлено:
- ноутбук 02 — **128 ячеек**; относительно `fe6d4a1d` изменён `source` **ровно у [73], [74], [75], [77],
  [81], [82], [83], [85], [88], [91], [93]** (11 markdown); outputs, metadata, id, type, execution_count
  всех 128 ячеек совпадают с базой; 23 code-ячейки, 2 интерактива ([42]/[48]), PNG/[58]/[66]/[41]/[37]
  и остальные outputs не менялись; [69]/[70]/[71]/[72]/[76]/[78]/[79]/[80]/[84]/[86]/[87]/[89]/[90]/[92]/
  [17]/[31]/[32]/[18]/[22] source равны базе; [17]/[31]/[32] SHA сохранены; 6 ATX-якорей (включая
  `$\chi^2$-тест` [71] и `$z$-тест` [53]) единственны, 30 слайдов сохранены;
- [73] — `**Предпосылки $\chi^2$-теста:**`, 3 условия (независимость, достаточный объём/E_i≥5,
  взаимоисключающие категории); [74] — `**Формулировки $\chi^2$-критериев:**`, ровно **2** display-
  формулы (Goodness-of-Fit и независимость), H0/H1/df сохранены; [75] — `**Критерий принятия решения:**`,
  3 пункта p-value без дублей; [77] — verdict-бокс про χ² (A/B → 1, A/A-диагональ, ошибка I рода,
  сдвиг категорий) + обычный абзац вне бокса про панели и пунктир-ориентир; [81] — `**Предпосылки
  $U$-теста:**`, 3 условия (независимость, медианы при одинаковой форме/сдвиге, порядковый уровень);
  [82] — `**Формулировка $U$-теста:**`, ровно **1** display-формула U (H0/H1/U-статистика сохранены);
  [83] — `**Критерий принятия решения:**`, критические значения/нормальное приближение/p-value;
  [85] — verdict-бокс U-теста: A/A-диагональ, α, два условия мощности (нормальные: сдвиг 2, σ=15,
  1 000; экспоненциальные: 10→10.5, 9 000), KDE-хвост; [88] — verdict-бокс U-vs-средние (форма
  распределения vs средние, нельзя отчитываться о росте среднего чека); [91] — вводный абзац, жирная
  метка `**Пайплайн бутстрепа:**`, **3** нумерованных шага с жирными подписями и **3** вложенных
  `- `-пункта у шага 3, ссылка на лекцию 01 и смысл сдвига к H0/нельзя объединять группы; [93] —
  verdict-бокс: R=500/300, α≠0.05, MCSE 0.0097/0.0126, полоса 0.05±2·MCSE, KDE. Все метки 73–75/81–83
  — жирные с двоеточием, не ATX; `_atx` у всех 11 f-ячеек пуст;
- `tests/l0201_registry.json` — 128 cells; `notebook_meta_sha256` тот же, что в `fe6d4a1d`; source sha
  изменились ровно у 11 f-ячеек; metadata/id/type без изменений; `l0201_problems(nb)==[]`; мутации
  source/metadata/числа ячеек дают non-empty;
- `tests/p106_registry.json` l02: changed `[2,4,5,6,7,8,9,10,12,13,16,17,18,19,21,22,23,25,28,30,32,35,
  37,38,40,42,44,46,47,48,49,51,54,55,56,57,58,59,62,63,64,65,66,67,73,74,75,76,77,81,82,83,84,85,87,
  88,91,92,93,98,102,108,112]`; after 128 / only_removed 45 / before 173; sha 11 f-ячеек новые,
  `changed=true`, `before_sha256`/id/type как в `06d750a3`; остальные cells без изменений; totals
  1282/343, total_visible 1753, total_slides 503, l02 visible 128/slides 30;
  `visible_sha256 = c9b37fb7383c23ca8093de208e1d9a02220f274312eb380edefb57a32051c226` совпал;
  `slides_sha256 = bfdcd26e…09c` совпал; `reading.all.l02 == reading.lectures.l02`; `numcheck_before["02"]`
  равен d/e-состоянию (16 ключей), фактический пересчёт совпал (см. §5);
- build/env зелёные; `l02.json` — 128 ячеек, 30 слайдов, `frames`=0; независимый headless:
  **12** walkthrough-боксов в порядке `cell-19`, `cell-23`, `cell-40`, `cell-44`, `cell-49`, `cell-59`,
  `cell-67`, `cell-77`, `cell-85`, `cell-88`, `cell-93`, `cell-99` (label «Что показывает вывод», у
  каждого 1 содержательный `<p>`), **21** code-block, **35** `.katex-display`, **overflow ровно
  `cell-32`** (955/874; `cell-46` не overflow), **5** таблиц, `.frames-panel`=0, `input[type=range]`=0,
  `.cell-interactive`=2, kernel-URL=[], ошибок загрузки нет;
- новые фразы [73]/[74]/[75]/[77]/[81]/[82]/[83]/[85]/[88]/[91]/[93] отрендерены и видны; старые
  удалённые фразы в соответствующих f-ячейках отсутствуют (проверены 11 негативов: «Адекватный объём
  выборки», «Формулировки χ² критериев», «отвергать ли нулевую гипотезу», «Пунктир между точками —
  только ориентир для глаза», `Предпосылки $U$-теста**`, «Формулировки U-теста», «критериями
  распределения статистики», «U-тест держит», «честно проверяет», «Общий пайплайн:», «Эмпирическое α
  отличается» — все отсутствуют).

Дополнений в `tests/test_L02_01f.py` не потребовалось. `tests/test_L02_01e.py` адаптирован ровно по
§3.4 (кумулятивные `changed`/source_sha/`l02['changed']`, sha-цикл всех 128 с ноутбуком, боксы
`>=8`/подмножество 8 старых + новые, overflow `{cell-32}`, numcheck/TARGETS/негативы/protected
сохранены); a–d не менялись и зелёные. Наш `test_l02_01d_03_numcheck_before_equals_actual` остался и
проверяет фактический пересчёт `numcheck_before` на текущем ноутбуке.

## 1. Команды, rc и время

Окружение: `C:\Users\Ivano\Desktop\Hypothesis-Testing-Course\.venv-tests\Scripts\python.exe`;
`TEMP=TMP=TMPDIR=<worktree>/site_out/L02-01f-tester/tmp`. Время — фактическое (в скобках — pytest).

| Команда | rc | Фактический результат |
|---|---:|---|
| `pytest tests/test_L02_01f.py tests/test_L02_01e.py tests/test_L02_01d.py tests/test_L02_01c.py tests/test_L02_01b.py tests/test_L02_01a.py tests/test_P1_04_lecture.py tests/test_P1_05_lecture.py tests/test_P1_07_lecture.py -q` | 0 | **42 passed**; 22.43 с (23.04 с wall) |
| `pytest tests/test_AI_core_untouched.py -q --basetemp=\\?\...\bai` | 0 | **17 passed**; 4.73 с (5.34 с wall) |
| `pytest tests/test_P1_06.py -q -m "not slow and not aggregator"` | 1 | **15 passed, 1 failed, 18 deselected**; 8.84 с; только baseline `test_p106_practices_untouched` |
| `pytest tests/test_V1.py -q -m "not slow and not aggregator" -k "not corpus_total"` | 0 | **27 passed, 4 deselected**; 12.80 с |
| `pytest tests/test_ENV58.py -q` | 1 | 7 passed, 1 failed (`execution_count` у `l02-peeking-pvalue`); 3.83 с |
| `pytest tests/test_ENV06.py -q` | 0 | 13 passed; 5.50 с |
| `pytest tests/test_ENV57c.py -q` | 1 | 6 passed, 1 failed (`render.js`/`dupNote`); 34.59 с |
| `pytest tests/test_V2.py tests/test_V3.py -q` | 1 | **60 passed, 1 failed** (`test_V3.py::test_inv_5_test_b03_cell_lookup_green_on_rev`); 18.46 с |
| `python site/build_site.py` | 0 | `env: lessons 24, slides 503`; 5.21 с |
| `python env/build.py --check` | 0 | `Итог: 24 из 24 ok`; 1.06 с |
| `headless_audit.py` (независимый аудит `site_build`) | 0 | см. §2/§3; 3.56 с |
| `registry_audit.py` | 0 | 128/128 без ошибок; source sha изменились ровно у 11 f-ячеек; все хеши и счётчики совпали |
| `numcheck_audit.py` | 0 | фактический пересчёт current == registry (16 ключей) |
| `pytest tests/test_ENV01.py -q -k diff_within_whitelist` | 1 | 1 failed, 22 deselected; 0.63 с; только давний чужой `.github/workflows/publish_versions.yml` |
| baseline `tests/test_ENV58.py -q` в detached worktree `fe6d4a1d` | 1 | 7 passed, 1 failed; 4.53 с — то же падение |
| baseline `tests/test_ENV57c.py -q` в `fe6d4a1d` | 1 | 6 passed, 1 failed; 40.52 с — то же падение |
| baseline `tests/test_V3.py -q -k test_inv_5_test_b03_cell_lookup_green_on_rev` в `fe6d4a1d` | 1 | 1 failed; 0.93 с — то же падение |
| baseline `tests/test_P1_06.py -q -m "not slow and not aggregator"` в `fe6d4a1d` | 1 | 15 passed, 1 failed, 18 deselected; 9.45 с — тот же `test_p106_practices_untouched` |

Логи: `site_out/L02-01f-tester/logs/{target,AI-core,P1_06,V1-no-corpus-total,ENV58,ENV06,ENV57c,V2-V3,ENV01-whitelist,build_site,env_check,headless_audit,registry_audit,numcheck_audit,baseline-*}.log`.
Временный baseline-worktree `site_out/L02-01f-tester/basefe6` после проверок удалён.

## 2. Инварианты

### INV-L02-01F-01 — структура/защищённые: подтверждён
Тест: `test_l02_01f_01_structure_and_protected` (`tests/test_L02_01f.py:60–89`). Лог: `target.log`.

```python
assert len(cells) == len(bcells) == 128
changed = [i for i, (a, b) in enumerate(zip(bcells, cells)) if _src(a) != _src(b)]
assert changed == [73, 74, 75, 77, 81, 82, 83, 85, 88, 91, 93]
assert all(cells[i]['cell_type'] == 'markdown' for i in CHANGED)
assert len([c for c in cells if c['cell_type'] == 'code']) == 23
```

Независимая сверка с `fe6d4a1d`: 128 → 128; changed source `[73,74,75,77,81,82,83,85,88,91,93]`;
changed outputs `[]`; changed metadata `[]`; changed id/type `[]`; 23 code; интерактивы [42]/[48]; PNG/
[76]/[84]/[87]/[92]/[58]/[66] не менялись. [17] `PsZii5EdGQID`, [31] `gM_Ap0KwRdda`, [32]
`l02-delta-method`: source равен базе; SHA [31] `3ef0b6bf…0ba7`, [32] `9553a1f7…84ae`; [17]/[32] совпали
с `P107_CELLS`; не-source ключи защищённых без изменений. [69]/[70]/[71]/[72]/[76]/[78]/[79]/[80]/[84]/
[86]/[87]/[89]/[90]/[92]/[18]/[22] равны базе; [71] ATX-якорь `$\chi^2$-тест` на месте; 6 ATX-якорей
`refs.toml` для l02 единственны; `len(refs02)==6` проверяется в `test_L02_01a.py`.

### INV-L02-01F-02 — тексты/метки/формулы/боксы/пайплайн: подтверждён
Тест: `test_l02_01f_02_texts_labels_formulas_boxes_pipeline` (`tests/test_L02_01f.py:94–144`).
Лог: `target.log`; независимая сверка source/lengths с базой.

```python
for i, target in TARGETS.items():
    assert _src(cells[i]) == target, i
b74 = re.findall(r'\$\$(.*?)\$\$', _src(cells[74]), re.S)
assert len(b74) == 2 and '\\chi^2 = \\sum_{i=1}^k' in b74[0]
b82 = re.findall(r'\$\$(.*?)\$\$', _src(cells[82]), re.S)
assert len(b82) == 1 and 'U = \\sum_{i=1}^{N_T} \\sum_{j=1}^{N_C}' in b82[0]
```

Все 11 f-ячеек точно равны §2; 73/74/75/81/82/83 начинаются ровно жирными метками с двоеточием и не
содержат ATX; у всех 11 `_atx` пуст. [74] — 2 display (χ² goodness-of-fit, χ² независимости), [82] —
1 display U; H0/H1/df/U-статистика сохранены. [77]/[85]/[88]/[93] начинаются `**Что показывает
вывод.** `; [77] — 2 абзаца (бокс + plain, как требует точный §2.4; в боксе 1 `<p>`), [85]/[88]/[93] —
по 1 абзацу. [77] содержит A/A, ошибку I рода, сдвиг категорий, пунктир; [85] — A/A/α/два условия
мощности/числа базы (2, 15, 1 000, 10.5, 9 000, KDE); [88] — форму распределения vs средние/нельзя
отчитываться о росте среднего чека; [93] — R=500/300, 0.05, 0.0097/0.0126, MCSE/KDE. [91] —
`**Пайплайн бутстрепа:**`, 3 шага с подписями `Ресэмплировать`/`Посчитать метрику`/`Сделать вывод`,
3 вложенных пункта, URL лекции 01 (существующий), смысл сдвига к H0/«объединять группы нельзя».
Длины [73]/[74]/[75]/[77]/[81]/[82]/[83]/[85]/[88]/[91]/[93] = 352/1163/656/525/316/628/728/336/318/
1261/379 — в пределах 650/1800/950/850/550/1000/1100/650/500/2600/650. Новых чисел/ссылок/ATX нет.

### INV-L02-01F-03 — реестры/стражи/кумулятивные тесты: подтверждён
Тест: `test_l02_01f_03_registries_and_numcheck` (`tests/test_L02_01f.py:149–213`). Логи: `target.log`,
`registry_audit.log`, `numcheck_audit.log`, `AI-core.log`.

```python
assert rec['source_sha256'] == _sha(_src(c))
assert (rec['source_sha256'] != old['source_sha256']) == (i in CHANGED)
assert ai.l0201_problems(nb) == []
assert l02['changed'] == expected_changed
assert pr['numcheck_before']['02'] == old_pr['numcheck_before']['02']
assert len(pr['numcheck_before']['02']) == 16
```

l0201: 128 cells; `notebook_meta_sha256` совпал с ноутбуком и с `fe6d4a1d`; `cells_err=[]`; source sha
изменились ровно у 11 f-ячеек, metadata sha не изменились. `l0201_problems(nb)==[]`; мутации source в
CHANGED + [17,31,32], metadata ячейки/ноутбука, удаление ячейки → non-empty; AI-core 17 passed.
P1-04/05/07 зелёные; их код в слое не менялся. `test_L02_01a/b/c/d` не менялись и зелёные;
`test_L02_01e.py` адаптирован ровно по §3.4 (дифф проверен); все 42 теста зелёные.

p106: changed точно `[2,4,5,6,7,8,9,10,12,13,16,17,18,19,21,22,23,25,28,30,32,35,37,38,40,42,44,46,47,48,
49,51,54,55,56,57,58,59,62,63,64,65,66,67,73,74,75,76,77,81,82,83,84,85,87,88,91,92,93,98,102,108,112]`;
для 11 f-ячеек sha = sha256 нового source, `changed=true`, `before_sha256` как в `06d750a3`/`fe6d4a1d`,
id/type `markdown`; остальные cells без изменений. after 128 / only_removed 45 / before 173; totals
1282/343; total_visible 1753 / total_slides 503; l02 visible 128/slides 30; `visible_sha256` =
`c9b37fb7…c226` совпал; `slides_sha256` = `bfdcd26e…` совпал; `numcheck_before["02"]` — 16 ключей,
совпадает с d/e-состоянием; фактический пересчёт current == registry подтверждён `numcheck_audit.py`
и добавленным ранее тестом `test_l02_01d_03_numcheck_before_equals_actual`, входящим в целевой прогон;
5 старых устаревших ключей отсутствуют.

### INV-L02-01F-04 — build/headless: подтверждён
Тест: `test_l02_01f_04_build_and_headless` (`tests/test_L02_01f.py:218–277`). Логи: `target.log`,
`build_site.log`, `env_check.log`, `headless_audit.log`.

```python
assert [b['id'] for b in got['boxes']] == ['cell-19', 'cell-23', 'cell-40', 'cell-44', 'cell-49', 'cell-59', 'cell-67', 'cell-77', 'cell-85', 'cell-88', 'cell-93', 'cell-99']
assert got['codeBlocks'] == 21 and got['katex'] == 35
assert {x['id'] for x in got['overflow']} == {'cell-32'}
assert got['tables'] == 5 and got['pan'] == 0 and got['ranges'] == 0 and got['interactive'] == 2
```

Сборка 24/503, env-check 24/24. Независимый headless (viewport 1258×802): `.cell` 125 (3 пустых md
опущены чтением; в `l02.json` 128), **12 боксов** ровно в порядке `19,23,40,44,49,59,67,77,85,88,93,99`,
у каждого label «Что показывает вывод» и 1 содержательный `<p>`; `details.code-block` 21;
`.katex-display` 35; overflow ровно `cell-32` (955/874), `cell-46` не overflow; таблиц 5;
`frames-panel` 0; `input[type=range]` 0; `.cell-interactive` 2; kernel-URL=[]; http-failure (кроме
favicon) нет. Новые фразы [73]–[93] отрендерены; 11 негативных старых фраз в f-ячейках отсутствуют.
В innerText KaTeX разбивает `χ²`/`U`/`H_0`/`R` на отдельные span-ы — это нормальный рендер; точные
source-тексты проверены тестом.

### INV-L02-01F-05 — границы/отчёты: подтверждён
`git diff --name-status fe6d4a1d..72ca9d80` — ровно 6 разрешённых путей:
`lecture.ipynb` лекции 02, `reports/coder-L02-01f.md`, `tests/l0201_registry.json`,
`tests/p106_registry.json`, `tests/test_L02_01e.py`, `tests/test_L02_01f.py`.
`env/*`, `practice-kit/*`, `figures/l02`, `assets/*`, `tests/test_L01_*`, `tests/l0104_registry.json`,
`tests/test_P1_06.py`, `tests/test_AI_core_untouched.py`, `tests/test_P1_04_lecture.py`,
`tests/test_P1_05_lecture.py`, `tests/test_P1_07_lecture.py`, `tests/test_ENV01.py`, README/docs — не
менялись; a–d-тесты не менялись; Teacher/student/Lectoria не синхронизировались; слой не влит в main.
Отчёт кодера на месте; чужие `IMPROVEMENT-BACKLOG.md`, `specs/L02-01*.md`,
`reports/orchestrator-L02-01*.md` не коммитятся.

## 3. Матрица INV / доказательства

| INV | Тест | Лог/доказательство | Статус |
|---|---|---|---|
| L02-01F-01 | `test_l02_01f_01_structure_and_protected` | `target.log`; независимая сверка с `fe6d4a1d` | подтверждён |
| L02-01F-02 | `test_l02_01f_02_texts_labels_formulas_boxes_pipeline` | `target.log`; source/длины/дисплеи/негативы | подтверждён |
| L02-01F-03 | `test_l02_01f_03_registries_and_numcheck` + `test_l02_01d_03_numcheck_before_equals_actual` + AI-core/P1 | `registry_audit.log`, `numcheck_audit.log`, `AI-core.log`, `target.log` | подтверждён |
| L02-01F-04 | `test_l02_01f_04_build_and_headless` | `build_site.log`, `env_check.log`, `headless_audit.log` | подтверждён |
| L02-01F-05 | `test_l02_01f_05_boundaries_and_reports` + git diff | `git diff --name-status fe6d4a1d..72ca9d80` | подтверждён |

## 4. Математическая / смысловая сверка

Слой редакционный: меняются только тексты 11 markdown-ячеек; код/выводы/PNG/интерактивы сохранены.
[73] сохраняет условия применимости χ² (независимость, ожидаемые частоты/ориентир E_i≥5, категории);
[74] — обе формулы χ² (сумма по k и двойная сумма по r×c), H0/H1, df=k−1−m и (r−1)(c−1); [75] — правило
p-value без дублей. [81] — независимость, условие сравнения медиан (сдвиг/одинаковая форма) и
порядковый уровень; [82] — H0/H1 через P(T>C)+½P(T=C), F_T=F_C и U-статистику с весами ½; [83] —
критические значения/нормальное приближение/p-value. [77] корректно описывает χ²-графики: A/A-
диагональ/контроль ошибки I рода, A/B→1, панели/пунктир как ориентир при дискретных категориях.
[85] корректно различает A/A (α) и мощность при двух условиях (сдвиг 2, σ=15, n=1 000; экспоненциальные
10→10.5, 9 000), отмечает KDE-артефакт. [88] корректно объясняет, что U-тест чувствителен к форме
распределения, а не к среднему, и не является ошибкой критерия, но отчитываться им о росте среднего
чека нельзя. [91] — 3 шага pipeline с CI/p-value/решением, сдвиг групп к H0 и предупреждение против
простого объединения групп (проверяется равенство распределений, а не средних; при разных дисперсиях
ошибка I рода растёт). [93] — MCSE=√(0.05·0.95/R) ≈ 0.0097 при R=500 и ≈0.0126 при R=300; α отклоняется
от 0.05, но в полосе 0.05±2·MCSE; по одной симуляции нельзя отделить шум от свойства бутстрепа;
KDE-хвост — артефакт. Новых чисел/ссылок/ATX/якорей нет; `numcheck_before` остался 16-ключевым и
совпал с фактическим пересчётом. Замечаний к математике/смыслу не выявлено.

## 5. Baseline-падения и почему это не регрессия

В detached worktree `fe6d4a1d` воспроизведены ровно те же падения, что на текущем HEAD (см. таблицу):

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

1. **Пробелов покрытия не найдено:** `tests/test_L02_01f.py` (5 тестов, INV-01…05) и адаптированный
   `tests/test_L02_01e.py` покрывают структуру, точные тексты/метки/дисплеи/боксы/пайплайн, реестры,
   numcheck, AI-core/P1-стражи, build/headless и границы. Тестером тесты в этом слое не изменялись;
   тестовый коммит не требуется — только отчёт.
2. **Уточнение к §3.5 спеки:** обобщение «[77]/[85]/[88]/[93] … каждый — один абзац» неверно для [77]:
   точный §2.4 требует у [77] **два** абзаца (verdict-бокс + обычный абзац вне бокса), и реализация с
   тестами делает именно это (в DOM бокс `cell-77` содержит 1 `<p>`, второй абзац вне бокса). У
   [85]/[88]/[93] — по одному абзацу. Это внутреннее противоречие сводки спеки, не дефект слоя;
   оркестратору учесть при приёмке.
3. **`numcheck_before["02"]`:** 16 ключей, без изменений относительно `fe6d4a1d`; фактический пересчёт
   current == registry подтверждён (`numcheck_audit.py`; тест тестера из d-слоя входит в целевой прогон).
4. **`main` ушёл вперёд:** `HEAD 72ca9d80` основан на `fe6d4a1d` (цепочка от `06d750a3`), но на момент
   отчёта `main = 31a0f182`; `main` не предок ветки; P1-10/чужие ветки не трогались. Перед вливанием
   L02-01f или финальным z нужен перенос на актуальный `main` и повтор затронутых проверок.
5. **Headless-ширина:** viewport помощника 1258×802 (окно 1280×900); overflow ровно `#cell-32` (955/874,
   защищённый); `#cell-46` не overflow. Боксы: 12, у каждого label «Что показывает вывод» и 1
   содержательный `<p>`.
6. **Синхронизация Teacher/student/Lectoria и merge в main** не выполнялись — только L02-01z; слой
   остаётся in progress до z и явного решения оркестратора. Чужие `IMPROVEMENT-BACKLOG.md` (M),
   `specs/L02-01*.md`, `reports/orchestrator-L02-01*.md` (untracked) не мои и не коммитятся.
