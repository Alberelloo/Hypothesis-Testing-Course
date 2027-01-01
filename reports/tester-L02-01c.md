# L02-01c — отчёт тестера

**Спека:** `specs/L02-01c.md` v1.0 · **Стандарт:** `specs/STYLE-01.md` v1.0 · **Родитель:**
`specs/L02-01.md` v1.0. **База слоя:** `5189cfc2` (HEAD слоя b); **ветка/worktree:** `l02-01`,
`.course-tools/work/l02-01`; **проверяемый коммит кодера:** `efc71886`
(`L02-01c: слой STYLE-01 для лекции 02 — виды тестов, формализация A/B, метрики и боксы графиков`).
**Роль:** тестер-исполнитель; окончательный вердикт — за оркестратором GLM 5.4.

## 0. Сводка

**Все INV-L02-01C-01…05 подтверждены; провалов реализации и пробелов покрытия, требующих дописывания
тестов, не найдено.** Целевой контур `test_L02_01c + test_L02_01b + test_L02_01a + P1_04_lecture +
P1_05_lecture + P1_07_lecture` — **26 passed**; `test_AI_core_untouched` — **17 passed**; `test_P1_06`
fast — **15 passed, 1 failed** (только baseline `test_p106_practices_untouched`); `test_V1` без
`corpus_total` — **27 passed, 4 deselected**; `test_ENV06` — 13 passed; `test_V2 + test_V3` — 60 passed,
1 failed (baseline V3); `site/build_site.py` — rc 0 (24/503); `env/build.py --check` — **24 из 24 ok**.
`tests/test_L02_01c.py` тестером не изменялся: его 5 тестов покрывают INV-01…05; адаптации
`test_L02_01a.py`/`test_L02_01b.py` соответствуют §3.2–3.3 и не ослабляют проверки.

Независимо установлено:
- ноутбук 02 — **128 ячеек**; относительно `5189cfc2` изменён `source` **ровно у [19], [21], [23], [25],
  [28], [30]** (6 markdown); outputs, metadata, id, type, execution_count всех 128 ячеек совпадают с
  базой; 23 code-ячейки, 2 интерактива ([42] `explore_power`, [48] `conversion_sample_size`), PNG и
  [18]/[22] не менялись; защищённые [17]/[31]/[32] (id, source SHA, source равны базе), 6 ATX-якорей,
  30 слайдов сохранены;
- [19] — первый абзац-бокс `**Что показывает вывод.** ` про чтение графика для superiority/non-inferiority/
  equivalence + 3 bullet `Superiority`/`Non-inferiority`/`Equivalence` с формулами `H_0`/`H_1`/`\delta`;
  [23] — ровно один абзац-бокс про α/2 в хвостах, односторонний α и удвоение фактической ошибки I рода;
  [21] — ровно 6 display-блоков `$$…$$` (3 one-sided + 3 two-sided), bold-заголовки-абзацы (не ATX),
  продуктовые примеры (выдача, устройство, удовлетворённость; среднее, две версии, удержание),
  медицинские примеры/старый хвостовой абзац отсутствуют; [25] — 3 блока стратегий с bold-заголовками
  и по 3 bullet (`Когда применять`/`Методы`/`Пример`), таблица **4×5** (характеристика + 3 дизайна;
  шапка + 4 строки), все содержательные ячейки дизайнов — `• `, несколько через `<br>`, без `<ul>/<li>`,
  без строк «Кол-во анализов»/«Лучше всего для» и чисел-примеров; [28] — точный текст без `$$` (только
  inline), 5 нумерованных шагов с жирными метками, без «+10±5М»/длинного вступления/«Подробнее…»;
  [30] — 5 bullet без «занятие 04»/«линеаризация»/«позже в курсе», «дельта-метод» сохранён; [0]–[18],
  [20], [22], [24], [26], [27], [29], [31]–[127] не менялись;
- `tests/l0201_registry.json` — 128 cells; `notebook_meta_sha256` тот же, что в слое b; source sha
  изменились ровно у [19,21,23,25,28,30], metadata/id/type без изменений; `l0201_problems(nb)==[]`;
  мутации source/metadata/числа ячеек дают non-empty;
- `tests/p106_registry.json` l02: changed `[2,4,5,6,7,8,9,10,12,13,16,17,18,19,21,22,23,25,28,30,32,35,
  42,48,58,66,76,84,87,92,98,102,108,112]`; after 128 / only_removed 45 / before 173; sha
  [19,21,23,25,28,30] новые, `changed=true`, `before_sha256`/id/type как в `06d750a3`; остальные cells
  без изменений; totals 1282/343, visible 1753, slides 503, l02 visible 128/slides 30;
  `visible_sha256 = dc632035c8324cb76e80fb9304705e19c8f2ce7dc3c90823d716d53ed792ba90` совпал с
  пересчётом по l02.json; `slides_sha256 = bfdcd26e…` совпал с sha256 канонизированного `d['slides']`;
  `numcheck_before["02"]` без изменений; AI-core/P1-04/05/07/ENV01 код не менялся и стражи зелёные;
- build/env зелёные; `l02.json` — 128 ячеек, 30 слайдов, `frames`=0; независимый headless:
  **3** walkthrough-бокса (`cell-19`, `cell-23`, `cell-99`, у каждого label «Что показывает вывод» +
  1 содержательный `<p>`), **21** code-block, **35** `.katex-display`, **2** overflow ровно `#cell-32`
  (955/874) и `#cell-46` (994/906), **5** таблиц, `.frames-panel`=0, `input[type=range]`=0, kernel-URL=[],
  ошибок загрузки нет; новые фразы видны, старые длинные/удалённые фразы в [21]/[25]/[28]/[30]
  отсутствуют; таблица [25] в DOM — 5 `<tr>` × 4 столбца, все содержательные ячейки начинаются `• `,
  `<br>` отрендерен (сырого нет), `<ul>/<li>` = 0; якорь [20] «Направленность альтернативной гипотезы»
  присутствует.

Дополнений в `tests/test_L02_01c.py` не потребовалось. Дифф `tests/test_L02_01a.py` — только
`boxes >= 1`/`'cell-99' in boxIds`; `tests/test_L02_01b.py` — ровно §3.3 (`changed` через `⊆`, sha-цикл
через сверку с ноутбуком, боксы через вхождение `cell-99`); TARGETS/негативы/protected SHA/якоря/границы
сохранены.

## 1. Команды, rc и время

Окружение: `C:\Users\Ivano\Desktop\Hypothesis-Testing-Course\.venv-tests\Scripts\python.exe`;
`TEMP=TMP=TMPDIR=<worktree>/site_out/L02-01c-tester/tmp`. Время — фактическое (в скобках — pytest).

| Команда | rc | Фактический результат |
|---|---:|---|
| `pytest tests/test_L02_01c.py tests/test_L02_01b.py tests/test_L02_01a.py tests/test_P1_04_lecture.py tests/test_P1_05_lecture.py tests/test_P1_07_lecture.py -q` | 0 | **26 passed**; 16.14 с (16.94 с wall) |
| `pytest tests/test_AI_core_untouched.py -q --basetemp=\\?\...\bai` | 0 | **17 passed**; 6.40 с (7.23 с wall) |
| `pytest tests/test_P1_06.py -q -m "not slow and not aggregator"` | 1 | **15 passed, 1 failed, 18 deselected**; 10.46 с; только baseline `test_p106_practices_untouched` |
| `pytest tests/test_V1.py -q -m "not slow and not aggregator" -k "not corpus_total"` | 0 | **27 passed, 4 deselected**; 12.88 с |
| `pytest tests/test_ENV58.py -q` | 1 | 7 passed, 1 failed (`execution_count` у `l02-peeking-pvalue`); 4.90 с |
| `pytest tests/test_ENV06.py -q` | 0 | 13 passed; 5.70 с |
| `pytest tests/test_ENV57c.py -q` | 1 | 6 passed, 1 failed (`render.js`/`dupNote`); 39.27 с |
| `pytest tests/test_V2.py tests/test_V3.py -q` | 1 | **60 passed, 1 failed** (`test_V3.py::test_inv_5_test_b03_cell_lookup_green_on_rev`); 20.81 с |
| `python site/build_site.py` | 0 | `env: lessons 24, slides 503`; 4.07 с |
| `python env/build.py --check` | 0 | `Итог: 24 из 24 ok`; 0.83 с |
| `headless_audit.py` (независимый аудит `site_build`) | 0 | см. §2/§3; 3.34 с |
| `registry_audit.py` | 0 | 128/128 без ошибок; source sha изменились ровно у [19,21,23,25,28,30]; все хеши совпали |
| `pytest tests/test_ENV01.py -q -k diff_within_whitelist` | 1 | 1 failed, 22 deselected; 0.63 с; только давний чужой `.github/workflows/publish_versions.yml` |
| baseline `pytest tests/test_ENV58.py -q` в detached worktree `5189cfc2` | 1 | 7 passed, 1 failed; 4.26 с — то же падение |
| baseline `pytest tests/test_ENV57c.py -q` в `5189cfc2` | 1 | 6 passed, 1 failed; 40.65 с — то же падение |
| baseline `pytest tests/test_V3.py -q -k test_inv_5_test_b03_cell_lookup_green_on_rev` в `5189cfc2` | 1 | 1 failed; 1.13 с — то же падение |
| baseline `pytest tests/test_P1_06.py -q -m "not slow and not aggregator"` в `5189cfc2` | 1 | 15 passed, 1 failed, 18 deselected; 12.65 с — тот же `test_p106_practices_untouched` |

Логи: `site_out/L02-01c-tester/logs/{target,AI-core,P1_06,V1-no-corpus-total,ENV58,ENV06,ENV57c,V2-V3,ENV01-whitelist,build_site,env_check,headless_audit,registry_audit,baseline-*}.log`.
Временный baseline-worktree `site_out/L02-01c-tester/base5189` после проверок удалён.

## 2. Инварианты

### INV-L02-01C-01 — структура/защищённые: подтверждён
Тест: `test_l02_01c_01_structure_and_protected` (`tests/test_L02_01c.py:60–89`). Лог: `target.log`.

```python
assert len(cells) == len(bcells) == 128
changed = [i for i, (a, b) in enumerate(zip(bcells, cells)) if _src(a) != _src(b)]
assert changed == [19, 21, 23, 25, 28, 30]
assert all(cells[i]['cell_type'] == 'markdown' for i in CHANGED)
assert len([c for c in cells if c['cell_type'] == 'code']) == 23
```

Независимая сверка с `5189cfc2`: 128 → 128; changed source `[19,21,23,25,28,30]`; changed outputs `[]`;
changed metadata `[]`; changed id/type `[]`; 23 code; интерактивы [42]/[48]; [18]/[22] и PNG не менялись.
[17] `PsZii5EdGQID`, [31] `gM_Ap0KwRdda`, [32] `l02-delta-method`: source равен базе; SHA [31]
`3ef0b6bf…0ba7`, [32] `9553a1f7…84ae`; [17]/[32] совпали с `P107_CELLS`; не-source ключи защищённых
без изменений. 6 ATX-якорей `refs.toml` для l02 единственны; счётчик `len(refs02)==6` — в
`test_L02_01a.py` (база `9c7b7b1e`), прогон зелёный.

### INV-L02-01C-02 — тексты/боксы/таблица: подтверждён
Тест: `test_l02_01c_02_texts_boxes_table_formalization` (`tests/test_L02_01c.py:94–164`).
Лог: `target.log`; независимая сверка source с `5189cfc2`.

```python
for i, target in TARGETS.items():
    assert _src(cells[i]) == target, i
assert len(re.findall(r'\$\$(.*?)\$\$', s21, re.S)) == 6
assert len(rows) == 4 and all(len(r) == 4 for r in rows)
assert '$$' not in _src(cells[28])
```

[19] — первый абзац-бокс + 3 bullet с формулами; [23] — один абзац без переводов строки; [21] — ровно
6 display-блоков, 3 one-sided + 3 two-sided, bold-заголовки без ATX, продуктовые примеры, нет
«лечения»/«холестерин»/старого хвоста; [25] — 3 блока с 3 bullet каждый, шапка и 4 строки × 4
столбца точные, каждая ячейка дизайнов начинается `• `, каждый `<br>`-фрагмент начинается `• `, нет
`<ul>/<li>`, нет «Кол-во анализов»/«Лучше всего для» и чисел-примеров; [28] — без `$$`, 5 нумерованных
шагов, нет «+10±5М»/«Подробнее…»/ATX, финальный абзац про ДИ/незначимый результат сохранён; [30] —
5 bullet, нет «позже в курсе»/«занятие 04»/«линеаризация»/«2026», «дельта-метод» на месте. Длины
[19]/[21]/[23]/[25]/[28]/[30] = 676/1801/309/2469/1491/754 — в пределах 800/2600/450/3800/2300/850;
`http(s)://` и десятичных/процентных токенов в этих ячейках нет. [20]/[24]/[26]/[27]/[29] не менялись.

### INV-L02-01C-03 — реестры/стражи/кумулятивные тесты: подтверждён
Тест: `test_l02_01c_03_registries_and_guards` (`tests/test_L02_01c.py:169–230`). Логи: `target.log`,
`registry_audit.log`, `AI-core.log`.

```python
assert rec['source_sha256'] == _sha(_src(c))
assert (rec['source_sha256'] != old['source_sha256']) == (i in CHANGED)
assert ai.l0201_problems(nb) == []
assert l02['changed'] == expected_changed
```

l0201: 128 cells, `notebook_meta_sha256` совпал с ноутбуком и с `5189cfc2`; `cells_err=[]`; source sha
изменились ровно у `[19,21,23,25,28,30]`, metadata sha не изменились. `l0201_problems(nb)==[]`;
мутации source в CHANGED + [17,31,32], metadata ячейки/ноутбука, удаление ячейки → non-empty (тест);
AI-core 17 passed. P1-04/05/07 зелёные; их код в слое не менялся. `test_L02_01a.py`/`test_L02_01b.py`
адаптированы только по §3.2–3.3 (дифф проверен): боксы через `>=1`/вхождение `cell-99`, `changed`
через `⊆`, sha-цикл через сверку с ноутбуком; TARGETS/негативы/protected/якоря/границы сохранены.
Оба файла зелёные в составе 26 passed.

p106: changed точно `[2,4,5,6,7,8,9,10,12,13,16,17,18,19,21,22,23,25,28,30,32,35,42,48,58,66,76,84,87,92,
98,102,108,112]`; для [19,21,23,25,28,30] sha = sha256 нового source, `changed=true`, `before_sha256`
как в `06d750a3`/`5189cfc2`, id/type `markdown`; остальные cells без изменений. after 128 / only_removed
45 / before 173; totals 1282/343; total_visible 1753 / total_slides 503; l02 visible 128/slides 30;
`visible_sha256` = `dc632035…ba90` совпал с пересчётом по l02.json; `slides_sha256` = `bfdcd26e…09c`
совпал с sha256 канонизированного `d['slides']`; `reading.all.l02 == reading.lectures.l02`;
`numcheck_before["02"]` не изменён. ENV01 уже покрывает пути l02/l0201 и в слое не менялся.

### INV-L02-01C-04 — build/headless: подтверждён
Тест: `test_l02_01c_04_build_and_headless` (`tests/test_L02_01c.py:235–300`). Логи: `target.log`,
`build_site.log`, `env_check.log`, `headless_audit.log`.

```python
assert [b['id'] for b in got['boxes']] == ['cell-19', 'cell-23', 'cell-99']
assert got['codeBlocks'] == 21 and got['katex'] == 35
assert {x['id'] for x in got['overflow']} == {'cell-32', 'cell-46'}
assert got['tableRows'] == 5 and all(len(r) == 4 for r in got['rows'])
```

Сборка 24/503, env-check 24/24. Независимый headless (viewport 1258×802): `.cell` 125 (3 пустых md
опущены чтением; в `l02.json` 128), `details.code-block` 21, `.katex-display` 35, overflow ровно
`#cell-32` и `#cell-46` (значения как в базе, не чинились), таблиц 5, `.frames-panel`=0,
`input[type=range]`=0, kernel-URL=[], http-failure (кроме favicon) нет. Три бокса: `cell-19`, `cell-23`,
`cell-99`, у каждого label «Что показывает вывод» и по 1 содержательному `<p>` (у [19]/[23] — новый
бокс, [99] — как было). Фразы [19]/[23]/[25]/[28]/[30] и якорь «Направленность альтернативной
гипотезы» видны; старые фразы [21]/[25]/[28]/[30] отсутствуют. Таблица [25] в DOM: 5 `<tr>`, все
строки по 4 ячейки, каждая содержательная ячейка начинается `• `, `<br>` отрендерен (сырого `<br>` в
innerText нет), `<ul>/<li>` = 0; у строк «Основная черта»/«Главная цель» несколько `• `-пунктов через
`<br>`, у строк «Сложность»/«Статистический контроль» — по одному `• `-пункту.

### INV-L02-01C-05 — границы/отчёты: подтверждён
`git diff --name-status 5189cfc2..efc71886` — ровно 7 разрешённых путей:
`lecture.ipynb` лекции 02, `reports/coder-L02-01c.md`, `tests/l0201_registry.json`,
`tests/p106_registry.json`, `tests/test_L02_01a.py`, `tests/test_L02_01b.py`, `tests/test_L02_01c.py`.
`env/*`, `practice-kit/*`, `figures/l02`, `assets/*`, `tests/test_L01_*`, `tests/l0104_registry.json`,
`tests/test_P1_06.py`, `tests/test_AI_core_untouched.py`, `tests/test_P1_04_lecture.py`,
`tests/test_P1_05_lecture.py`, `tests/test_P1_07_lecture.py`, `tests/test_ENV01.py`, README/docs — не
менялись; Teacher/student/Lectoria не синхронизировались; слой не влит в main. Отчёт кодера на месте;
чужие `IMPROVEMENT-BACKLOG.md`, `specs/L02-01*.md`, `reports/orchestrator-L02-01*.md` не коммитятся.

## 3. Матрица INV / доказательства

| INV | Тест | Лог/доказательство | Статус |
|---|---|---|---|
| L02-01C-01 | `test_l02_01c_01_structure_and_protected` | `target.log`; независимая сверка с `5189cfc2` | подтверждён |
| L02-01C-02 | `test_l02_01c_02_texts_boxes_table_formalization` | `target.log`; независимая сверка source | подтверждён |
| L02-01C-03 | `test_l02_01c_03_registries_and_guards` + AI-core/P1 | `registry_audit.log`, `AI-core.log`, `target.log` | подтверждён |
| L02-01C-04 | `test_l02_01c_04_build_and_headless` | `build_site.log`, `env_check.log`, `headless_audit.log` | подтверждён |
| L02-01C-05 | `test_l02_01c_05_boundaries_and_reports` + git diff | `git diff --name-status 5189cfc2..efc71886` | подтверждён |

## 4. Математическая / смысловая сверка

Слой редакционный: меняется только проза шести markdown-ячеек; формулы [19]/[21]/[23]/[28] сохранены
по смыслу и знакам (H0/H1 для superiority/non-inferiority/equivalence; 6 display-кейсов one/two-sided;
α/2 в каждом хвосте vs весь α в одном; H0/H1, α/β, p-value/ДИ, трактовка незначимого результата),
[28] не содержит `$$`; [18]/[22] код и PNG не менялись. В [21] медицинские примеры заменены
продуктовыми (выдача, устройство, удовлетворённость); [25] сохраняет все три стратегии, их применение,
методы, примеры (Fixed-Horizon, Sequential, Adaptive), 4 характеристики сравнения и English-термины;
числа-примеры (2 недели, 1/2/3 месяца, 5 баннеров, 1000 заявок и т. п.) удалены по прямому указанию;
[30] сохраняет классификацию метрик (success/guardrail/deterioration/quality, user-level/ratio,
дельта-метод/бутстреп, чувствительность, связь с гипотезой) и убирает только временные отсылки и
«линеаризацию». Новых чисел/формул/ссылок/якорей нет; `numcheck_before["02"]` не изменился (в [8] годы
1995/2009/2011 сохранены, в [19..30] новых числовых токенов нет). Замечаний к математике/смыслу не
выявлено.

## 5. Baseline-падения и почему это не регрессия

- **`test_P1_06::test_p106_practices_untouched`** — в detached worktree `5189cfc2`: 15 passed, 1 failed,
  те же `practice-kit/cases/p2..p7/.../llm/blocks.json`; `practice-kit` в слое не менялся.
- **`test_ENV58::test_inv_58_1_new_cell_placement_source_and_outputs`** — в `5189cfc2` то же:
  7 passed, 1 failed (`execution_count` у `l02-peeking-pvalue`); не регрессия. Прочие проверки ENV58
  (включая image/asset) проходят.
- **`test_ENV57c::test_env177_render_skips_empty_stream_js`** — в `5189cfc2` то же: 6 passed, 1 failed
  (`render.js`/`dupNote`); `env/*` и render.js не менялись — не регрессия.
- **`test_V3.py::test_inv_5_test_b03_cell_lookup_green_on_rev`** — в `5189cfc2` то же: 1 failed
  (0 ячеек 01 с «(см. П1», исторический B03); `test_V3.py` не менялся — не регрессия.
- **`test_ENV01E_diff_within_whitelist`** — только давний F7 чужой `.github/workflows/publish_versions.yml`;
  ENV01 в слое не менялся, узкие пути l02 уже покрыты. F7/исторические падения не чинились.

## 6. Замечания / открытые вопросы оркестратору

1. **Пробелов покрытия не найдено:** `tests/test_L02_01c.py` (5 тестов, INV-01…05) и адаптированные
   `test_L02_01a.py`/`test_L02_01b.py` покрывают структуру, точные тексты/боксы, таблицу 4×5 в source
   и DOM, реестры, AI-core/P1-стражи, build/headless и границы. Тестером тесты в этом слое не
   изменялись; тестовый коммит не требуется — только отчёт.
2. **`main` ушёл вперёд:** `HEAD efc71886` основан на `5189cfc2` (цепочка от `06d750a3`), но на момент
   отчёта `main = 6aa147c2`; `main` не предок ветки; P1-10/чужие ветки не трогались. Перед вливанием
   L02-01c или финальным z нужен перенос на актуальный `main` и повтор затронутых проверок.
3. **Baseline-падения** ENV58/ENV57c/V3/P1_06 воспроизведены на `5189cfc2` (см. §5) — не регрессия
   слоя c.
4. **Headless-ширина:** фактический viewport помощника — 1258×802 (окно 1280×900); 2 overflow
   (`#cell-32`, `#cell-46`) соответствуют базе и спеке и в этом слое не чинились. Боксы `#cell-19`/
   `#cell-23` имеют по 1 содержательному `<p>`; `#cell-99` — как было.
5. **Синхронизация Teacher/student/Lectoria и merge в main** не выполнялись — только L02-01z; слой
   остаётся in progress до z и явного решения оркестратора. Чужие `IMPROVEMENT-BACKLOG.md` (M),
   `specs/L02-01*.md` и `reports/orchestrator-L02-01*.md` (untracked) не мои и не коммитятся.
