# L02-01d — отчёт тестера

**Спека:** `specs/L02-01d.md` v1.1 · **Стандарт:** `specs/STYLE-01.md` v1.0 · **Родитель:**
`specs/L02-01.md` v1.0. **База слоя:** `b12e5fb7` (производственно = `efc71886`, слой c); **ветка/worktree:**
`l02-01`, `.course-tools/work/l02-01`; **проверяемый коммит кодера:** `fc943932`
(`L02-01d: слой STYLE-01 для лекции 02 — ошибки I/II рода, мощность, MDE и размер выборки`).
**Роль:** тестер-исполнитель; окончательный вердикт — за оркестратором GLM 5.4.

## 0. Сводка

**Все INV-L02-01D-01…05 подтверждены; провалов реализации не найдено.** Целевой контур
`test_L02_01d + test_L02_01c + test_L02_01b + test_L02_01a + P1_04_lecture + P1_05_lecture +
P1_07_lecture` — **32 passed** после добавления тестером одного numcheck-теста (до него 31 passed);
`test_AI_core_untouched` — **17 passed**; `test_P1_06` fast — **15 passed, 1 failed** (только baseline
`test_p106_practices_untouched`); `test_V1` без `corpus_total` — **27 passed, 4 deselected**;
`test_ENV06` — 13 passed; `test_V2 + test_V3` — 60 passed, 1 failed (baseline V3);
`site/build_site.py` — rc 0 (24/503); `env/build.py --check` — **24 из 24 ok**.

**Главное по numcheck:** фактический пересчёт подтвердил: `numcheck_before["02"]` в новом реестре
**равен** фактически вычисленному словарю (16 ключей). Относительно `b12e5fb7` удалено 5 ключей, новых
нет, общие значения не изменились. `PPGmHecq2ujp` (`["2.2","707816"]`) исчез из-за правки d; `OUs12ravYdAN`
(`["90"]`) — устаревший ключ слоя c (на `5189cfc2` до c он ещё вычислялся, на `b12e5fb7` уже нет);
три ключа `vis30-02-t-0TbNDT6sd4LV`/`vis30-02-t-c102`/`vis30-02-t-c110` (`["09"]`) — ещё более ранние
устаревшие ключи: в пересчёте они отсутствуют уже на `5189cfc2` (до c) и на `b12e5fb7`. В текущем
ноутбуке этих unconfirmed-токенов нет. **Реестр тестером не изменялся** — факт зафиксирован; вопрос
о приёмке фактического результата относится к оркестратору (см. §5).

Независимо установлено:
- ноутбук 02 — **128 ячеек**; относительно `b12e5fb7` изменён `source` **ровно у [37], [38], [40], [44],
  [46], [47], [49]** (7 markdown); outputs, metadata, id, type, execution_count всех 128 ячеек совпадают
  с базой; 23 code-ячейки, 2 интерактива ([42]/[48]), PNG/[41] GIF/[37] JPEG не изменены; защищённые
  [17]/[31]/[32] (source, id, SHA), [18]/[22], [33]/[34]/[36]/[41]/[43] равны базе; 6 ATX-якорей,
  30 слайдов сохранены;
- [37] — точный сокращённый текст: определения α/FPR и β/мощности, **обе markdown-матрицы 2×2**
  (3×3 включая шапку), строка изображения и alt побайтно
  `![Популярная иллюстрация ошибок I и II рода на примере теста на беременность](assets/l02_pregnancy_test.jpeg)`;
  длинных примеров (безопасность/спам/беременность в тексте), старых 0.01/0.005/0.001 и ссылок нет;
- [38] — короткий мост про распределения статистики/ЦПТ без `**Что показывает вывод.**`;
  [40] — точный verdict-бокс (FPR/α, β, мощность 1−β, A/A vs A/B) + второй обычный абзац о критическом
  значении; [44] — verdict-бокс, определение MDE, одна display-формула MDE, заключение о 1/√n/дисперсии;
  [46] — точный сокращённый текст, одна display-формула N **без «где…»/`w_i`/квантиля внутри `$$`**,
  абзац «где $N$ — общий размер выборки…» сразу после формулы; нет `707816`, `2.2`, `habr.com`, `n > 30`,
  «практику П1», «позже в курсе»; [47] — один абзац «**Калькулятор для конверсии.** … В Jupyter или
  Colab…»; [49] — один абзац-бокс с 115 520/57 760/12 дней/10 000/80% (числа как в базе);
- `tests/l0201_registry.json` — 128 cells; `notebook_meta_sha256` тот же, что в базе; source sha
  изменились ровно у [37,38,40,44,46,47,49], metadata/id/type без изменений; `l0201_problems(nb)==[]`;
  мутации source/metadata/числа ячеек дают non-empty;
- `tests/p106_registry.json` l02: changed `[2,4,5,6,7,8,9,10,12,13,16,17,18,19,21,22,23,25,28,30,32,35,
  37,38,40,42,44,46,47,48,49,58,66,76,84,87,92,98,102,108,112]`; after 128 / only_removed 45 / before 173;
  sha [37,38,40,44,46,47,49] новые, `changed=true`, `before_sha256`/id/type как в `06d750a3`; остальные
  cells без изменений; totals 1282/343, total_visible 1753, total_slides 503, l02 visible 128/slides 30;
  `visible_sha256 = e53c19372311b74235763d2f01983017cbfcb1057c0057af6b7347367c57bf65` совпал;
  `slides_sha256 = bfdcd26e39f4184b2657a12629849fd8658d93c9e23d639a692c2d4cbedff09c` совпал;
  `numcheck_before["02"]` — фактический (см. §5); AI-core/P1-04/05/07/ENV01 код не менялся;
- build/env зелёные; `l02.json` — 128 ячеек, 30 слайдов, `frames`=0; независимый headless:
  **6** walkthrough-боксов `cell-19`, `cell-23`, `cell-40`, `cell-44`, `cell-49`, `cell-99` (label
  «Что показывает вывод», у каждого 1 содержательный `<p>`), **21** code-block, **35** `.katex-display`,
  **overflow ровно `cell-32`** (955/874; `cell-46` больше не overflow), **5** таблиц,
  `.frames-panel`=0, `input[type=range]`=0, `.cell-interactive`=2, kernel-URL=[], ошибок загрузки нет;
- в DOM [37] — **2 таблицы** 3×3 (шапка+2 строки, 3 столбца, без `<ul>/<li>`) и `<img>` с точным alt
  и путём `…/assets/l02_pregnancy_test.jpeg`; в [41] `<img>` с прежним alt и путём
  `…/assets/l02_power_n.gif`; новые фразы [37]/[38]/[40]/[44]/[46]/[47]/[49] видны, старые длинные/
  удалённые фразы в [37]/[44]/[46] отсутствуют; таблица [25] осталась 5×4 с `• `/`<br>`, `<ul>/<li>`=0.

**Дополнение тестера:** в `tests/test_L02_01d.py` добавлен
`test_l02_01d_03_numcheck_before_equals_actual`: он фактически пересчитывает `numcheck.unconfirmed` по
текущему ноутбуку и требует точного равенства `p106_registry["numcheck_before"]["02"]`, а также
отсутствия в фактическом словаре пяти удалённых ключей. Это закрывает пробел: прежний
`test_l02_01d_03` проверял только `new == old минус пять`, а `test_P1_06` — лишь «нет новых токенов»,
но не фактическое равенство реестра пересчёту. Тест проходит; реестр не изменялся.

## 1. Команды, rc и время

Окружение: `C:\Users\Ivano\Desktop\Hypothesis-Testing-Course\.venv-tests\Scripts\python.exe`;
`TEMP=TMP=TMPDIR=<worktree>/site_out/L02-01d-tester/tmp`. Время — фактическое (в скобках — pytest).

| Команда | rc | Фактический результат |
|---|---:|---|
| `pytest tests/test_L02_01d.py tests/test_L02_01c.py tests/test_L02_01b.py tests/test_L02_01a.py tests/test_P1_04_lecture.py tests/test_P1_05_lecture.py tests/test_P1_07_lecture.py -q` (до дополнения) | 0 | **31 passed**; 21.54 с (22.43 с wall) |
| `pytest tests/test_L02_01d.py -q -k numcheck_before_equals_actual` (новый тест) | 0 | **1 passed, 5 deselected**; 0.50 с |
| тот же целевой контур после дополнения | 0 | **32 passed**; 34.22 с (36.16 с wall) |
| `pytest tests/test_AI_core_untouched.py -q --basetemp=\\?\...\bai` | 0 | **17 passed**; 11.81 с (12.94 с wall) |
| `pytest tests/test_P1_06.py -q -m "not slow and not aggregator"` | 1 | **15 passed, 1 failed, 18 deselected**; 13.25 с; только baseline `test_p106_practices_untouched` |
| `pytest tests/test_V1.py -q -m "not slow and not aggregator" -k "not corpus_total"` | 0 | **27 passed, 4 deselected**; 21.97 с |
| `pytest tests/test_ENV58.py -q` | 1 | 7 passed, 1 failed (`execution_count` у `l02-peeking-pvalue`); 10.31 с |
| `pytest tests/test_ENV06.py -q` | 0 | 13 passed; 8.58 с |
| `pytest tests/test_ENV57c.py -q` | 1 | 6 passed, 1 failed (`render.js`/`dupNote`); 40.17 с |
| `pytest tests/test_V2.py tests/test_V3.py -q` | 1 | **60 passed, 1 failed** (`test_V3.py::test_inv_5_test_b03_cell_lookup_green_on_rev`); 18.51 с |
| `python site/build_site.py` | 0 | `env: lessons 24, slides 503`; 7.14 с |
| `python env/build.py --check` | 0 | `Итог: 24 из 24 ok`; 2.18 с |
| `headless_audit.py` (независимый аудит `site_build`) | 0 | см. §2/§3; 5.35 с |
| `registry_audit.py` | 0 | 128/128 без ошибок; source sha изменились ровно у [37,38,40,44,46,47,49]; все хеши и счётчики совпали |
| `numcheck_audit.py` | 0 | фактический пересчёт: current==registry; см. §5 |
| `pytest tests/test_ENV01.py -q -k diff_within_whitelist` | 1 | 1 failed, 22 deselected; 1.65 с; только давний чужой `.github/workflows/publish_versions.yml` |
| baseline `tests/test_ENV58.py -q` в detached worktree `b12e5fb7` | 1 | 7 passed, 1 failed; 11.16 с — то же падение |
| baseline `tests/test_ENV57c.py -q` в `b12e5fb7` | 1 | 6 passed, 1 failed; 74.35 с — то же падение |
| baseline `tests/test_V3.py -q -k test_inv_5_test_b03_cell_lookup_green_on_rev` в `b12e5fb7` | 1 | 1 failed; 1.85 с — то же падение |
| baseline `tests/test_P1_06.py -q -m "not slow and not aggregator"` в `b12e5fb7` | 1 | 15 passed, 1 failed, 18 deselected; 15.46 с — тот же `test_p106_practices_untouched` |

Логи: `site_out/L02-01d-tester/logs/{target,target_final,added_numcheck_test,AI-core,P1_06,V1-no-corpus-total,ENV58,ENV06,ENV57c,V2-V3,ENV01-whitelist,build_site,env_check,headless_audit,registry_audit,numcheck_audit,baseline-*}.log`.
Временный baseline-worktree `site_out/L02-01d-tester/baseb12` после проверок удалён.

## 2. Инварианты

### INV-L02-01D-01 — структура/защищённые: подтверждён
Тест: `test_l02_01d_01_structure_and_protected` (`tests/test_L02_01d.py:61–90`). Лог: `target_final.log`.

```python
assert len(cells) == len(bcells) == 128
changed = [i for i, (a, b) in enumerate(zip(bcells, cells)) if _src(a) != _src(b)]
assert changed == [37, 38, 40, 44, 46, 47, 49]
assert all(cells[i]['cell_type'] == 'markdown' for i in CHANGED)
assert len([c for c in cells if c['cell_type'] == 'code']) == 23
```

Независимая сверка с `b12e5fb7`: 128 → 128; changed source `[37,38,40,44,46,47,49]`; changed outputs `[]`;
changed metadata `[]`; changed id/type `[]`; 23 code; интерактивы [42]/[48]; [37] JPEG, [41] GIF и все
PNG/выводы не менялись. [17] `PsZii5EdGQID`, [31] `gM_Ap0KwRdda`, [32] `l02-delta-method`: source равен
базе; SHA [31] `3ef0b6bf…0ba7`, [32] `9553a1f7…84ae`; [17]/[32] совпали с `P107_CELLS`; не-source
ключи защищённых без изменений. [33] точный ATX «Матрица ошибок (Confusion matrix), ошибки 1 и 2 рода»
(не римские), [34]/[36]/[41]/[43]/[18]/[22] source равны базе. 6 ATX-якорей `refs.toml` для l02
единственны; `len(refs02)==6` проверяется в `test_L02_01a.py`.

### INV-L02-01D-02 — тексты/боксы/FPR-power/таблицы/актив: подтверждён
Тест: `test_l02_01d_02_texts_boxes_fpr_tables_asset` (`tests/test_L02_01d.py:95–162`).
Лог: `target_final.log`; независимая сверка source/lengths с базой.

```python
for i, target in TARGETS.items():
    assert _src(cells[i]) == target, i
assert len([ln for ln in s37.split('\n') if ln.startswith('|')]) == 8
assert len(re.findall(r'\$\$(.*?)\$\$', s46, re.S)) == 1
disp = blocks[0]
assert '\\text{где}' not in disp and 'w_i' not in disp and 'квантиль' not in disp
```

[37] — точный текст: α/FPR и β/мощность, 2 матрицы 2×2 (всего 8 строк `|`, шапка+2 строки каждая,
без `<ul>/<li>`), строка изображения/alt `Популярная иллюстрация ошибок I и II рода на примере теста
на беременность` и путь `assets/l02_pregnancy_test.jpeg`; нет «Компьютерная безопасность»/«Фильтрация
спама»/«Тесты на беременность»/0.01/0.005/0.001/`http`; 5%/0.05/False Positive/False Negative/1−β/α/β
на месте. [38] — без box-вводной, ЦПТ/`\sqrt{n}`/`\delta` сохранены. [40]/[44]/[49] начинаются точно
`**Что показывает вывод.** `; [40] — 2 абзаца (бокс + критическое значение), [44] — 3 абзаца + одна
display-формула MDE, [49] — 1 абзац; [40] содержит FPR/A/A/A/B/мощность/1−β/α/β; [49] — 115 520/57 760/
12 дней/10 000/80%. [44] без «занятие 05»/«позже в курсе». [46] — одна display-формула N без «где…»/
`w_i`/квантиля внутри `$$`, «где $N$ — общий размер выборки…» отдельным абзацем после формулы; нет
707816/2.2/habr.com/n > 30/«практику П1»/«позже в курсе»/2.1; [47] — один абзац с «В Jupyter или Colab»;
[46] — 2 пути/условия нормальности/равные группы/конверсии/«неприятные» метрики/симуляция мощности.
Длины [37]/[38]/[40]/[44]/[46]/[47]/[49] = 1282/615/680/987/2680/225/360 — в пределах 2200/850/1000/1500/
3800/300/500; новых ATX/ссылок/чисел нет (условия/обозначения сохранены).

### INV-L02-01D-03 — реестры/стражи/кумулятивные тесты: подтверждён
Тесты: `test_l02_01d_03_registries_and_numcheck` (`tests/test_L02_01d.py:167–232`) и добавленный
`test_l02_01d_03_numcheck_before_equals_actual`. Логи: `target_final.log`, `registry_audit.log`,
`numcheck_audit.log`, `AI-core.log`.

```python
assert rec['source_sha256'] == _sha(_src(c))
assert (rec['source_sha256'] != old['source_sha256']) == (i in CHANGED)
assert ai.l0201_problems(nb) == []
assert l02['changed'] == expected_changed
```

l0201: 128 cells; `notebook_meta_sha256` совпал с ноутбуком и с `b12e5fb7`; `cells_err=[]`; source sha
изменились ровно у `[37,38,40,44,46,47,49]`, metadata sha не изменились. `l0201_problems(nb)==[]`;
мутации source в CHANGED + [17,31,32], metadata ячейки/ноутбука, удаление ячейки → non-empty (тест);
AI-core 17 passed. P1-04/05/07 зелёные; их код в слое не менялся. `test_L02_01a/b/c` адаптированы
только по §3.3–3.5 (дифф проверен): overflow `{'cell-32'}`, `changed`/source_sha через кумулятивные
`⊆` и сверку всех 128 source sha с ноутбуком, боксы c через подмножество `{19,23,99}` + label/paras,
numcheck-ожидание — фактическое d-состояние без пяти ключей; TARGETS/негативы/protected/якоря/
таблицы/границы сохранены; все 32 теста зелёные.

p106: changed точно `[2,4,5,6,7,8,9,10,12,13,16,17,18,19,21,22,23,25,28,30,32,35,37,38,40,42,44,46,47,48,
49,58,66,76,84,87,92,98,102,108,112]`; для [37,38,40,44,46,47,49] sha = sha256 нового source,
`changed=true`, `before_sha256` как в `06d750a3`/`b12e5fb7`, id/type `markdown`; остальные cells без
изменений. after 128 / only_removed 45 / before 173; totals 1282/343; total_visible 1753 / total_slides
503; l02 visible 128/slides 30; `visible_sha256` = `e53c1937…bf65` совпал; `slides_sha256` = `bfdcd26e…`
совпал; `reading.all.l02 == reading.lectures.l02`. Подробности numcheck — §5; `test_ENV01.py` в слое
не менялся, ENV01 whitelist проверен (только давний workflow вне whitelist).

### INV-L02-01D-04 — build/headless: подтверждён
Тест: `test_l02_01d_04_build_and_headless` (`tests/test_L02_01d.py:262–345`). Логи: `target_final.log`,
`build_site.log`, `env_check.log`, `headless_audit.log`.

```python
assert [b['id'] for b in got['boxes']] == ['cell-19', 'cell-23', 'cell-40', 'cell-44', 'cell-49', 'cell-99']
assert got['codeBlocks'] == 21 and got['katex'] == 35
assert {x['id'] for x in got['overflow']} == {'cell-32'}
assert got['tables'] == 5 and got['pan'] == 0 and got['ranges'] == 0 and got['interactive'] == 2
```

Сборка 24/503, env-check 24/24. Независимый headless (viewport 1258×802): `.cell` 125 (3 пустых md
опущены чтением; в `l02.json` 128), **6 боксов** `cell-19/23/40/44/49/99`, у каждого label «Что
показывает вывод» и 1 содержательный `<p>`; `details.code-block` 21; `.katex-display` 35; **overflow
ровно `cell-32`** (955/874), `cell-46` больше не overflow (как и требовалось); таблиц 5; `frames-panel`
0; `input[type=range]` 0; `.cell-interactive` 2; kernel-URL=[]; http-failure (кроме favicon) нет.
Фразы [37]/[38]/[40]/[44]/[46]/[47]/[49] видны; в [37] нет «Компьютерная безопасность»/«Фильтрация
спама»/0.01/0.005/0.001; в [44] нет «занятие 05»/«позже в курсе»; в [46] нет 707816/habr.com/n > 30/
«практику П1»/«позже в курсе»/2.2. В DOM [37] — ровно 2 таблицы, каждая 3 строки × 3 столбца, `<ul>/<li>`=0;
`<img>` alt точно «Популярная иллюстрация ошибок I и II рода на примере теста на беременность», src
оканчивается `assets/l02_pregnancy_test.jpeg`. В [41] `<img>` alt совпал с базовым «Анимация: с ростом
выборки распределения статистики сужаются, а мощность растёт», src оканчивается `assets/l02_power_n.gif`.
Таблица [25] в DOM осталась 5×4 (`• `-ячейки, `<br>` отрендерен, `<ul>/<li>`=0).

### INV-L02-01D-05 — границы/отчёты: подтверждён
`git diff --name-status b12e5fb7..fc943932` — ровно 8 разрешённых путей:
`lecture.ipynb` лекции 02, `reports/coder-L02-01d.md`, `tests/l0201_registry.json`,
`tests/p106_registry.json`, `tests/test_L02_01a.py`, `tests/test_L02_01b.py`, `tests/test_L02_01c.py`,
`tests/test_L02_01d.py`. `env/*`, `practice-kit/*`, `figures/l02`, `assets/*`, `tests/test_L01_*`,
`tests/l0104_registry.json`, `tests/test_P1_06.py`, `tests/test_AI_core_untouched.py`,
`tests/test_P1_04_lecture.py`, `tests/test_P1_05_lecture.py`, `tests/test_P1_07_lecture.py`,
`tests/test_ENV01.py`, README/docs — не менялись; Teacher/student/Lectoria не синхронизировались;
слой не влит в main. Отчёт кодера на месте; чужие `IMPROVEMENT-BACKLOG.md`, `specs/L02-01*.md`,
`reports/orchestrator-L02-01*.md` не коммитятся.

## 3. Матрица INV / доказательства

| INV | Тест | Лог/доказательство | Статус |
|---|---|---|---|
| L02-01D-01 | `test_l02_01d_01_structure_and_protected` | `target_final.log`; независимая сверка с `b12e5fb7` | подтверждён |
| L02-01D-02 | `test_l02_01d_02_texts_boxes_fpr_tables_asset` | `target_final.log`; source/длины/негативы | подтверждён |
| L02-01D-03 | `test_l02_01d_03_registries_and_numcheck` + добавленный `test_l02_01d_03_numcheck_before_equals_actual` + AI-core/P1 | `registry_audit.log`, `numcheck_audit.log`, `AI-core.log`, `target_final.log` | подтверждён |
| L02-01D-04 | `test_l02_01d_04_build_and_headless` | `build_site.log`, `env_check.log`, `headless_audit.log` | подтверждён |
| L02-01D-05 | `test_l02_01d_05_boundaries_and_reports` + git diff | `git diff --name-status b12e5fb7..fc943932` | подтверждён |

## 4. Математическая / смысловая сверка

Слой редакционный: меняется только проза семи markdown-ячеек; код/выводы/PNG/интерактивы не
затронуты. В [37] определения сохранены: α — отвергнуть верную H0 (FPR), β — не отвергнуть верную H1,
мощность 1−β; обе матрицы ошибок 2×2 согласованы (эффекта нет/есть × решение); False Positive/False
Negative — корректные аналоги; 5%/α=0.05 — стандартный уровень. [38] корректно напоминает условия
ЦПТ (независимость, конечная дисперсия, оговорка о тяжёлых хвостах) и различие распределений при H0/H1.
[40] разделяет ошибки I/II рода и мощность, A/A vs A/B с эффектом; критическое значение — квантиль
1−α (двусторонний — 1−α/2, α/2 в каждом хвосте). [44] MDE определён через заданные α, β/мощность;
формула `(z_{1-α}+z_{1-β})σ√(2/n)` и вывод MDE ∝ 1/√n / уменьшение σ² сохранены; ошибка II рода
уменьшается с ростом эффекта — верно. [46] — display N для неравных групп с весами w_i, доли в группе
и z для одно-/двустороннего; «где…» вынесено за display, поэтому overflow исправлен без изменения
смысла формулы; равные группы/конверсии p(1−p)/«неприятные» метрики/симуляция с независимыми C_j/T_j
и сдвигом эффекта сохранены; старая нумерация/URL/порог n>30 удалены по прямому указанию. [47] —
только уточнение про Jupyter/Colab; интерактив c40 не менялся. [49] — числа 115 520/57 760/12 дней/
10 000/80% из существующего текста/вывода c40/c45, новые не добавлены. `numcheck_before` обновлён
фактическим пересчётом (см. §5). Замечаний к математике/смыслу не выявлено.

## 5. Numcheck: фактический пересчёт и расхождение с ожиданием спеки

Скрипт `site_out/L02-01d-tester/numcheck_audit.py` повторил логику `test_P1_06` (`numcheck.NUM_RE` +
`numcheck.unconfirmed(tokens, code, ("id","pct"))` только по markdown, ключи по id) на текущем ноутбуке
и на ревизиях из git.

- **Текущий ноутбук:** фактически вычисленный словарь unconfirmed-токенов **точно равен**
  `tests/p106_registry.json["numcheck_before"]["02"]` (16 ключей): `0TbNDT6sd4LV`, `HXdp-KImUzvw`,
  `PsZii5EdGQID`, `b12a-02-check`, `b12a-02-task-md`, `c102`, `c110`, `c6`, `gM_Ap0KwRdda`,
  `iLnluVA0693_`, `j0OXlt0Wf48J`, `l02-delta-method`, `l02-sources`, `oXITCJx9DuiD`, `v3-02-mw`,
  `v3-02-ztest`. `test_l02_01d_03_numcheck_before_equals_actual` это закрепляет.
- **Удалено относительно `b12e5fb7` ровно 5 ключей** (новых нет, значения общих не изменились):
  `PPGmHecq2ujp: ["2.2","707816"]`, `OUs12ravYdAN: ["90"]`, `vis30-02-t-0TbNDT6sd4LV: ["09"]`,
  `vis30-02-t-c102: ["09"]`, `vis30-02-t-c110: ["09"]`.
- **`PPGmHecq2ujp`** — ожидаемо: на `b12e5fb7` и `5189cfc2` токены `2.2`/`707816` вычислялись из [46],
  после d их в тексте нет.
- **`OUs12ravYdAN`** — устаревший ключ именно слоя c: на `5189cfc2` (до c) unconfirmed `["90"]` ещё
  вычислялся из [25], на `b12e5fb7` (после c, до d) в пересчёте уже отсутствует (`["90"]` из текста
  [25] удалён слоем c), но в реестре c остался. Реестр d его законно убрал.
- **Три `vis30-02-t-*`** — ещё более ранние устаревшие ключи: в фактическом пересчёте они отсутствуют
  уже на `5189cfc2` (до c) и на `b12e5fb7`; это не токены текущего ноутбука (актуальные ключи для
  этих ячеек — `0TbNDT6sd4LV`/`c102`/`c110`, они в реестре есть и совпадают). Формулировку кодера
  «устаревшими ещё после слоя c» уточняю: они были устаревшими уже до c, а не появились из-за c.
- **Вывод:** текущий `numcheck_before["02"]` — фактический, без потерянных актуальных токенов и без
  новых; удаление 4 дополнительных ключей (сверх ожидаемого `PPGmHecq2ujp`) обосновано пересчётом.
  Реестр тестером не менялся; вопрос о приёмке фактического результата — оркестратору.

## 6. Baseline-падения и почему это не регрессия

В detached worktree `b12e5fb7` воспроизведены ровно те же падения, что на текущем HEAD (см. таблицу):

- **`test_P1_06::test_p106_practices_untouched`** — 15 passed / 1 failed, те же
  `practice-kit/cases/p2..p7/.../llm/blocks.json`; `practice-kit` в слое не менялся.
- **`test_ENV58::test_inv_58_1_new_cell_placement_source_and_outputs`** — 7 passed / 1 failed
  (`execution_count` у `l02-peeking-pvalue`); не регрессия; image/asset-проверки c6/pregnancy/power_n
  проходят.
- **`test_ENV57c::test_env177_render_skips_empty_stream_js`** — 6 passed / 1 failed (`render.js`/
  `dupNote`); `env/*`/render.js не менялись — не регрессия.
- **`test_V3.py::test_inv_5_test_b03_cell_lookup_green_on_rev`** — 1 failed (0 ячеек 01 с «(см. П1»,
  исторический B03); `test_V3.py` не менялся — не регрессия.
- **`test_ENV01E_diff_within_whitelist`** — только давний F7 чужой `.github/workflows/publish_versions.yml`;
  ENV01 в слое не менялся. F7/исторические падения не чинились.

## 7. Замечания / открытые вопросы оркестратору

1. **Numcheck-расхождение:** см. §5 — фактический `numcheck_before["02"]` (16 ключей) корректен; удалено
   5 ключей, а не 1. `PPGmHecq2ujp` — d; `OUs12ravYdAN` — устаревший ключ c; три `vis30-02-t-*` были
   устаревшими уже до c. Новых/потерянных актуальных токенов нет. Оркестратору подтвердить приёмку
   фактического реестра (кодер просил об этом в отчёте); тестер реестр не менял.
2. **Дополнение тестера:** добавлен `test_l02_01d_03_numcheck_before_equals_actual` (в
   `tests/test_L02_01d.py`) — фактический пересчёт == реестр; целевой контур после дополнения
   **32 passed**. Иных пробелов покрытия не найдено.
3. **`main` ушёл вперёд:** `HEAD fc943932` основан на `b12e5fb7` (цепочка от `06d750a3`), но на момент
   отчёта `main = 0738c171`; `main` не предок ветки; P1-10/чужие ветки не трогались. Перед вливанием
   L02-01d или финальным z нужен перенос на актуальный `main` и повтор затронутых проверок.
4. **Headless-ширина:** viewport помощника 1258×802 (окно 1280×900); overflow теперь только `#cell-32`
   (защищённый, 955/874), `#cell-46` исчез из overflow. Боксы: 6 (`19,23,40,44,49,99`), у `99` один
   содержательный `<p>` как фактически было в базе.
5. **Синхронизация Teacher/student/Lectoria и merge в main** не выполнялись — только L02-01z; слой
   остаётся in progress до z и явного решения оркестратора. Чужие `IMPROVEMENT-BACKLOG.md` (M),
   `specs/L02-01*.md`, `reports/orchestrator-L02-01*.md` (untracked) не мои и не коммитятся.
