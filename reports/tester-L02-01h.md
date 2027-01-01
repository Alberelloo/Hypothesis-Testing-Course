# L02-01h — отчёт тестера

**Спека:** `specs/L02-01h.md` v1.1 · **Стандарт:** `specs/STYLE-01.md` v1.0 · **Родитель:**
`specs/L02-01.md` v1.0. **База слоя:** `1fb285da` (принятый L02-01g); **ветка/worktree:** `l02-01`,
`.course-tools/work/l02-01`; **проверяемый коммит кодера:** `4fa4c428`
(`L02-01h: слой STYLE-01 для лекции 02 — peeking, RCT/SRM, итоги, задание и источники`).
**Роль:** тестер-исполнитель; окончательный вердикт — за оркестратором GLM 5.4.

## 0. Сводка

**Все INV-L02-01H-01…05 подтверждены; провалов реализации и пробелов покрытия, требующих дописывания
тестов, не найдено.** Целевой контур `test_L02_01h + test_L02_01g + test_L02_01f + test_L02_01e +
test_L02_01d + test_L02_01c + test_L02_01b + test_L02_01a + P1_04_lecture + P1_05_lecture +
P1_07_lecture` — **52 passed** (47 после g, включая numcheck-тест тестера в d-слое, + 5 новых h);
`test_AI_core_untouched` — **17 passed**; `test_P1_06` fast — **15 passed, 1 failed** (только baseline
`test_p106_practices_untouched`); `test_V1` без `corpus_total` — **27 passed, 4 deselected**;
`test_ENV06` — 13 passed; `test_V2 + test_V3` — 60 passed, 1 failed (baseline V3); `site/build_site.py`
— rc 0 (24/503); `env/build.py --check` — **24 из 24 ok**. `tests/test_L02_01h.py` тестером не
изменялся: его 5 тестов покрывают INV-01…05; дополнений не потребовалось.

Независимо установлено:
- ноутбук 02 — **128 ячеек**; относительно `1fb285da` изменён `source` **ровно у [105], [110], [114],
  [116], [121], [122]** (6 markdown); outputs, metadata, id, type, execution_count всех 128 ячеек
  совпадают с базой; 23 code-ячейки, 2 интерактива ([42]/[48]), PNG/[108]/[112]/[119]/[125] и их
  outputs, [111] GIF, [123]/[126] details, [127] источники не менялись; [104]/[106]/[107]/[108]/[109]/
  [111]/[112]/[113]/[115]/[117]/[118]/[119]/[120]/[123]/[124]/[125]/[126]/[127]/[17]/[31]/[32]/[18]/
  [22] source и metadata равны базе; [17]/[31]/[32] SHA сохранены; 6 ATX-якорей и 30 слайдов сохранены;
- [105] — 4 пункта (peeking; нарушения RCT с подпунктами рандомизация/гомогенность/независимость;
  SRM с χ²-тестом согласия и ежедневной проверкой; A/A/B с двумя контролями/объединением/подгруппами),
  без «занятие 09»/«позже в курсе»; длина 833 ≤ 900;
- [110] — 2 абзаца: Peeking (подглядывание), FWER и рост ошибки I рода, 5%/α; длина 563 ≤ 1100;
- [114] — новый verdict-бокс: один абзац `**Что показывает вывод.** `, 21.4% за две недели, в 4.3 раза
  выше 5%, «последовательное тестирование»; без «занятие 09»/«позже в курсе»; длина 260 ≤ 400;
  21.4% и 4.3 подтверждены `numcheck.confirm` по stdout [112] и `numcheck_audit`;
- [116] — RCT: независимые гомогенные группы, полная рандомизация, 3 вида нарушений и remedies
  (гомогенность/мэтчинг/причинный вывод; независимость/switchback/кластеры; рандомизация/сплиттер/
  интеграция), SRM и A/A/B; без URL/«занятие 11»/«занятие 12»/«позже в курсе»/«Курс II»; длина 1178 ≤ 1800;
- [121] — A/A/B: две контрольные группы, 3 пункта (больше выборки; подгруппы адекватного размера;
  объединение контролей), без medium.com/URL; длина 907 ≤ 1600;
- [122] — `### Итоги` с сохранённой ведущей пустой строкой (`\n### Итоги\n\n`), 6 пунктов, `$1/\sqrt{n}$`,
  SRM/последовательные методы, без «занятие 09»/«позже в курсе»/П1/П2/URL; длина 842 ≤ 1500;
- `tests/l0201_registry.json` — 128 cells; `notebook_meta_sha256` тот же, что в `1fb285da`; source sha
  изменились ровно у `[105,110,114,116,121,122]`; metadata/id/type без изменений; `l0201_problems(nb)==[]`;
  мутации source/metadata/числа ячеек дают non-empty;
- `tests/p106_registry.json` l02: changed `[2,4,5,6,7,8,9,10,12,13,16,17,18,19,21,22,23,25,28,30,32,35,
  37,38,40,42,44,46,47,48,49,51,54,55,56,57,58,59,62,63,64,65,66,67,73,74,75,76,77,81,82,83,84,85,87,
  88,91,92,93,94,98,99,101,102,103,105,108,110,112,114,116,121,122]`; after 128 / only_removed 45 /
  before 173; sha [105,110,114,116,121,122] новые, `changed=true`, `before_sha256`/id/type как в
  `06d750a3`; остальные cells без изменений; totals 1282/343, total_visible 1753, total_slides 503;
  l02 visible 128/slides 30; `visible_sha256 = 965b4fce0a017abe4cf6b94d930cab04a95cdf8616199b367f42bfe8b206bea6`
  совпал; `slides_sha256 = bfdcd26e…09c` совпал; `reading.all.l02 == reading.lectures.l02`;
- **numcheck:** фактический пересчёт даёт ровно **12 ключей** и точно совпадает с реестром; относительно
  `1fb285da` удалены 4 ключа (`0TbNDT6sd4LV`, `c102`, `iLnluVA0693_`, `c110`), ранее (в d) уже были
  удалены 5 — итого 9; новых ключей нет, значения общих 12 не изменились; 21.4% и 4.3 подтверждены
  stdout [112] (см. §5);
- build/env зелёные; `l02.json` — 128 ячеек, 30 слайдов, `frames`=0; независимый headless:
  **14** walkthrough-боксов в порядке `cell-19`, `cell-23`, `cell-40`, `cell-44`, `cell-49`, `cell-59`,
  `cell-67`, `cell-77`, `cell-85`, `cell-88`, `cell-93`, `cell-99`, `cell-103`, `cell-114` (label
  «Что показывает вывод», у каждого 1 содержательный `<p>`), **21** code-block, **35** `.katex-display`,
  **overflow ровно `cell-32`** (955/874), **5** таблиц, `.frames-panel`=0, `input[type=range]`=0,
  `.cell-interactive`=2, kernel-URL=[], ошибок загрузки нет;
- в DOM [111] `<img>` с src `…/assets/l02_peeking.gif`, точным alt «Анимация: в A/A-тестах доля ложных
  прокрасов растёт с каждым днём подглядывания» и width="100%"; [123]/[126] `<details>` присутствуют,
  summary [126] — «Разбор»; [108] — 2 PNG + stdout, [112] — 1 PNG + stdout, [119] — stdout (PNG в базе
  не было), [125] — `details.code-block` «Код · 43 строки» и stdout с числами 14749/57760/3.916/0.796/
  0.019/0.049/0.010/«Все проверки пройдены»; [125] и [119] outputs в ноутбуке равны базе;
- новые фразы [105]/[110]/[114]/[116]/[121]/[122] отрендерены и видны; старые «занятие 09»/«занятие 11»/
  «занятие 12»/«позже в курсе»/«Курс II»/medium.com/URL/П1/П2 в соответствующих ячейках отсутствуют.
  В [114] фраза «последовательное тестирование» начинается со строчной буквы (как в §2.3), поэтому
  регистрозависимый поиск «Последовательное тестирование» в body даёт False — это нормально; фраза
  в тексте присутствует. Пользовательский текст и числа проверены тестом точно.

Дополнений в `tests/test_L02_01h.py` не потребовалось. `tests/test_L02_01g.py` адаптирован ровно по
§3.4 (кумулятивные `changed`/source_sha/`l02['changed']`, sha-цикл всех 128 с ноутбуком, боксы
`>=13`/подмножество 13 старых + новый `cell-114`, overflow `{cell-32}`, numcheck 12 ключей,
TARGETS/негативы/protected сохранены); a–f адаптированы по §3.3 только в numcheck-ожиданиях (12 ключей
по формуле §3.1, удалённые 9 ключей отсутствуют) и в боксах там, где нужно; TARGETS/негативы/protected/
якоря/границы сохранены. Наш `test_l02_01d_03_numcheck_before_equals_actual` остался и проверяет
фактический пересчёт `numcheck_before` на текущем ноутбуке.

## 1. Команды, rc и время

Окружение: `C:\Users\Ivano\Desktop\Hypothesis-Testing-Course\.venv-tests\Scripts\python.exe`;
`TEMP=TMP=TMPDIR=<worktree>/site_out/L02-01h-tester/tmp`. Время — фактическое (в скобках — pytest).

| Команда | rc | Фактический результат |
|---|---:|---|
| `pytest tests/test_L02_01h.py tests/test_L02_01g.py tests/test_L02_01f.py tests/test_L02_01e.py tests/test_L02_01d.py tests/test_L02_01c.py tests/test_L02_01b.py tests/test_L02_01a.py tests/test_P1_04_lecture.py tests/test_P1_05_lecture.py tests/test_P1_07_lecture.py -q` | 0 | **52 passed**; 33.31 с (33.95 с wall) |
| `pytest tests/test_AI_core_untouched.py -q --basetemp=\\?\...\bai` | 0 | **17 passed**; 7.53 с (8.57 с wall) |
| `pytest tests/test_P1_06.py -q -m "not slow and not aggregator"` | 1 | **15 passed, 1 failed, 18 deselected**; 12.73 с; только baseline `test_p106_practices_untouched` |
| `pytest tests/test_V1.py -q -m "not slow and not aggregator" -k "not corpus_total"` | 0 | **27 passed, 4 deselected**; 16.62 с |
| `pytest tests/test_ENV58.py -q` | 1 | 7 passed, 1 failed (`execution_count` у `l02-peeking-pvalue`); 5.03 с |
| `pytest tests/test_ENV06.py -q` | 0 | 13 passed; 5.37 с |
| `pytest tests/test_ENV57c.py -q` | 1 | 6 passed, 1 failed (`render.js`/`dupNote`); 47.10 с |
| `pytest tests/test_V2.py tests/test_V3.py -q` | 1 | **60 passed, 1 failed** (`test_V3.py::test_inv_5_test_b03_cell_lookup_green_on_rev`); 19.88 с |
| `python site/build_site.py` | 0 | `env: lessons 24, slides 503`; 4.75 с |
| `python env/build.py --check` | 0 | `Итог: 24 из 24 ok`; 1.02 с |
| `headless_audit.py` (независимый аудит `site_build`) | 0 | см. §2/§3; 4.67 с |
| `registry_audit.py` | 0 | 128/128 без ошибок; source sha изменились ровно у 6 h-ячеек; все хеши и счётчики совпали |
| `numcheck_h_audit.py` | 0 | actual == registry == 12 ключей; removed 4 (+5 ранее), added []; common values equal; 21.4%/4.3 confirm True от [112] |
| `pytest tests/test_ENV01.py -q -k diff_within_whitelist` | 1 | 1 failed, 22 deselected; 1.80 с; только давний чужой `.github/workflows/publish_versions.yml` |
| baseline `tests/test_ENV58.py -q` в detached worktree `1fb285da` | 1 | 7 passed, 1 failed; 5.53 с — то же падение |
| baseline `tests/test_ENV57c.py -q` в `1fb285da` | 1 | 6 passed, 1 failed; 47.35 с — то же падение |
| baseline `tests/test_V3.py -q -k test_inv_5_test_b03_cell_lookup_green_on_rev` в `1fb285da` | 1 | 1 failed; 1.41 с — то же падение |
| baseline `tests/test_P1_06.py -q -m "not slow and not aggregator"` в `1fb285da` | 1 | 15 passed, 1 failed, 18 deselected; 11.82 с — тот же `test_p106_practices_untouched` |

Логи: `site_out/L02-01h-tester/logs/{target,AI-core,P1_06,V1-no-corpus-total,ENV58,ENV06,ENV57c,V2-V3,ENV01-whitelist,build_site,env_check,headless_audit,registry_audit,numcheck_h_audit,baseline-*}.log`.
Временный baseline-worktree `site_out/L02-01h-tester/base1fb` после проверок удалён.

## 2. Инварианты

### INV-L02-01H-01 — структура/защищённые: подтверждён
Тест: `test_l02_01h_01_structure_and_protected` (`tests/test_L02_01h.py:71–107`). Лог: `target.log`.

```python
assert len(cells) == len(bcells) == 128
changed = [i for i, (a, b) in enumerate(zip(bcells, cells)) if _src(a) != _src(b)]
assert changed == [105, 110, 114, 116, 121, 122]
assert all(cells[i]['cell_type'] == 'markdown' for i in CHANGED)
assert len([c for c in cells if c['cell_type'] == 'code']) == 23
```

Независимая сверка с `1fb285da`: 128 → 128; changed source `[105,110,114,116,121,122]`; changed outputs
`[]`; changed metadata `[]`; changed id/type `[]`; 23 code; интерактивы [42]/[48]; PNG/[108]/[112]/[119]/
[125] и их outputs не менялись. [17] `PsZii5EdGQID`, [31] `gM_Ap0KwRdda`, [32] `l02-delta-method`: source
равен базе; SHA [31] `3ef0b6bf…0ba7`, [32] `9553a1f7…84ae`; [17]/[32] совпали с `P107_CELLS`;
не-source ключи защищённых без изменений. [104]/[106]/[107]/[108]/[109]/[111]/[112]/[113]/[115]/[117]/
[118]/[119]/[120]/[123]/[124]/[125]/[126]/[127]/[18]/[22] равны базе; в [111] точный `<img
src="assets/l02_peeking.gif" alt="Анимация: в A/A-тестах доля ложных прокрасов растёт с каждым днём
подглядывания" width="100%">`; в [118] B22-пин `0.001` и `playbook/srm-runbook.md`; в [123]/[126]
`<details>` и `<summary>Разбор</summary>`; [112] stdout содержит 21.4/4.3; [125] source и outputs
непусты. 6 ATX-якорей `refs.toml` для l02 единственны; `len(refs02)==6` проверяется в `test_L02_01a.py`.

### INV-L02-01H-02 — тексты/бокс/числа/термины: подтверждён
Тест: `test_l02_01h_02_texts_box_terms_numbers` (`tests/test_L02_01h.py:112–154`).
Лог: `target.log`; независимая сверка source/lengths с базой.

```python
for i, target in TARGETS.items():
    assert _src(cells[i]) == target, i
assert s114.startswith('**Что показывает вывод.** ') and len(_paras(s114)) == 1 and '\n' not in s114
assert s122.startswith('\n### Итоги\n\n')
assert len([ln for ln in s122.split('\n') if ln.startswith('- **')]) == 6
```

Все 6 h-ячеек точно равны §2. [105] — 4 пункта с подпунктами RCT, SRM, A/A/B; без «занятие 09»/
«позже в курсе». [110] — 2 абзаца (Peeking/FWER/5%/α). [114] — один абзац-бокс, 21.4%, 4.3, 5%,
«последовательное тестирование»; без «занятие 09»/«позже в курсе». [116] — RCT, гомогенность/
независимость/рандомизация + remedies, SRM/A/A/B; без URL/«занятие 11»/«занятие 12»/«позже в курсе»/
«Курс II». [121] — A/A/B, две контрольные, подгруппы, объединение контролей; без medium.com/URL.
[122] — ведущая пустая строка, `### Итоги`, 6 пунктов, `$1/\sqrt{n}$`, SRM/последовательные методы;
без «занятие 09»/«позже в курсе»/П1/П2/URL. Длины [105]/[110]/[114]/[116]/[121]/[122] =
833/563/260/1178/907/842 — в пределах 900/1100/400/1800/1600/1500. У [105]/[110]/[114]/[116]/[121]
ATX нет; у [122] ATX только `Итоги`; новых чисел/ссылок/якорей нет.

### INV-L02-01H-03 — реестры/стражи/numcheck: подтверждён
Тест: `test_l02_01h_03_registries_and_numcheck` (`tests/test_L02_01h.py:159–237`). Логи: `target.log`,
`registry_audit.log`, `numcheck_h_audit.log`, `AI-core.log`.

```python
assert rec['source_sha256'] == _sha(_src(c))
assert (rec['source_sha256'] != old['source_sha256']) == (i in CHANGED)
assert ai.l0201_problems(nb) == []
assert l02['changed'] == expected_changed
expected_nc = {k: v for k, v in old_pr['numcheck_before']['02'].items()
               if k not in NUMCHECK_D_REMOVED | NUMCHECK_H_REMOVED}
assert len(expected_nc) == 12
assert actual == expected_nc == pr['numcheck_before']['02']
```

l0201: 128 cells; `notebook_meta_sha256` совпал с ноутбуком и с `1fb285da`; `cells_err=[]`; source sha
изменились ровно у `[105,110,114,116,121,122]`, metadata sha не изменились. `l0201_problems(nb)==[]`;
мутации source в CHANGED + [17,31,32], metadata ячейки/ноутбука, удаление ячейки → non-empty; AI-core
17 passed. P1-04/05/07 зелёные; их код в слое не менялся. `test_L02_01a–f` адаптированы только в
numcheck-ожиданиях (12 ключей, 9 отсутствующих) и в нужных боксах; `test_L02_01g.py` адаптирован по
§3.4; TARGETS/негативы/protected/якоря/границы сохранены; все 52 теста зелёные.

p106: changed точно `[2,4,5,6,7,8,9,10,12,13,16,17,18,19,21,22,23,25,28,30,32,35,37,38,40,42,44,46,47,48,
49,51,54,55,56,57,58,59,62,63,64,65,66,67,73,74,75,76,77,81,82,83,84,85,87,88,91,92,93,94,98,99,101,
102,103,105,108,110,112,114,116,121,122]`; для 6 h-ячеек sha = sha256 нового source, `changed=true`,
`before_sha256` как в `06d750a3`/`1fb285da`, id/type `markdown`; остальные cells без изменений.
after 128 / only_removed 45 / before 173; totals 1282/343; total_visible 1753 / total_slides 503;
l02 visible 128/slides 30; `visible_sha256` = `965b4fce…bea6` совпал; `slides_sha256` = `bfdcd26e…`
совпал. `numcheck_before["02"]` — 12 ключей (фактический пересчёт, §5); ENV01 не менялся.

### INV-L02-01H-04 — build/headless: подтверждён
Тест: `test_l02_01h_04_build_and_headless` (`tests/test_L02_01h.py:242–312`). Логи: `target.log`,
`build_site.log`, `env_check.log`, `headless_audit.log`.

```python
assert [b['id'] for b in got['boxes']] == ['cell-19', 'cell-23', 'cell-40', 'cell-44', 'cell-49', 'cell-59', 'cell-67', 'cell-77', 'cell-85', 'cell-88', 'cell-93', 'cell-99', 'cell-103', 'cell-114']
assert got['codeBlocks'] == 21 and got['katex'] == 35
assert {x['id'] for x in got['overflow']} == {'cell-32'}
assert got['tables'] == 5 and got['pan'] == 0 and got['ranges'] == 0 and got['interactive'] == 2
```

Сборка 24/503, env-check 24/24. Независимый headless (viewport 1258×802): `.cell` 125 (3 пустых md
опущены чтением; в `l02.json` 128), **14 боксов** ровно в порядке `19,23,40,44,49,59,67,77,85,88,93,99,
103,114`, у каждого label «Что показывает вывод» и 1 содержательный `<p>`; `details.code-block` 21;
`.katex-display` 35; overflow ровно `cell-32` (955/874); таблиц 5; `frames-panel` 0; `input[type=range]`
0; `.cell-interactive` 2; kernel-URL=[]; http-failure (кроме favicon) нет. В DOM: [111] `<img>` с
`notebooks/l02/assets/l02_peeking.gif`, точным alt и `width="100%"`; [123] — 4 `<details>`, [126] — 1
`<details>` с summary «Разбор»; [108] — 2 `<img>`, [112] — 1 `<img>`; [119] — stdout (PNG в базе не
было); [125] — `details.code-block` «Код · 43 строки» и stdout с 14749/57760/3.916/0.796/0.019/0.049/
0.010/«Все проверки пройдены». Новые фразы [105]/[110]/[114]/[116]/[121]/[122] видны; старые «занятие 09»/
«занятие 11»/«занятие 12»/«позже в курсе»/«Курс II»/medium.com/URL/П1/П2 в соответствующих ячейках
отсутствуют.

### INV-L02-01H-05 — границы/отчёты: подтверждён
`git diff --name-status 1fb285da..4fa4c428` — ровно 13 разрешённых путей:
`lecture.ipynb` лекции 02, `reports/coder-L02-01h.md`, `tests/l0201_registry.json`,
`tests/p106_registry.json`, `tests/test_L02_01a.py`…`tests/test_L02_01g.py` (точечные адаптации),
`tests/test_L02_01h.py`. `env/*`, `practice-kit/*`, `figures/l02`, `assets/*`, `tests/test_L01_*`,
`tests/l0104_registry.json`, `tests/test_P1_06.py`, `tests/test_AI_core_untouched.py`,
`tests/test_P1_04_lecture.py`, `tests/test_P1_05_lecture.py`, `tests/test_P1_07_lecture.py`,
`tests/test_ENV01.py`, README/docs — не менялись; Teacher/student/Lectoria не синхронизировались;
слой не влит в main. Отчёт кодера на месте; чужие `IMPROVEMENT-BACKLOG.md`, `specs/L02-01*.md`,
`reports/orchestrator-L02-01*.md` не коммитятся.

## 3. Матрица INV / доказательства

| INV | Тест | Лог/доказательство | Статус |
|---|---|---|---|
| L02-01H-01 | `test_l02_01h_01_structure_and_protected` | `target.log`; независимая сверка с `1fb285da` | подтверждён |
| L02-01H-02 | `test_l02_01h_02_texts_box_terms_numbers` | `target.log`; source/длины/числа/негативы | подтверждён |
| L02-01H-03 | `test_l02_01h_03_registries_and_numcheck` + `test_l02_01d_03_numcheck_before_equals_actual` + AI-core/P1 | `registry_audit.log`, `numcheck_h_audit.log`, `AI-core.log`, `target.log` | подтверждён |
| L02-01H-04 | `test_l02_01h_04_build_and_headless` | `build_site.log`, `env_check.log`, `headless_audit.log` | подтверждён |
| L02-01H-05 | `test_l02_01h_05_boundaries_and_reports` + git diff | `git diff --name-status 1fb285da..4fa4c428` | подтверждён |

## 4. Математическая / смысловая сверка

Слой редакционный: меняются только тексты 6 markdown-ячеек; код/выводы/PNG/GIF/stdout/интерактивы/
details не тронуты. [105] корректно перечисляет основные проблемы: peeking повышает ошибку I рода
(нужны последовательные методы), нарушения RCT (рандомизация/гомогенность/независимость; switchback или
кластерные тесты при сетевых эффектах), SRM (χ²-тест согласия, более строгий порог, ежедневная
кумулятивная проверка, поиск причины в сплиттере/разрезах), A/A/B (две контрольные, рост выборки,
объединение контролей, подгруппы при невозможности увеличить контроль). [110] верно определяет
peeking и FWER: многократные взгляды увеличивают вероятность хотя бы одной ошибки I рода; при α=5%
FWER выше α одного теста. [114] верно читает график: при ежедневных взглядах за две недели ошибка I рода
21.4% — в 4.3 раза выше 5%; при необходимости промежуточных анализов — последовательное тестирование;
числа подтверждены stdout [112]. [116] корректно объясняет RCT: независимые гомогенные группы полной
рандомизации; нарушения рандомизации/независимости/гомогенности и remedies (выравнивание/мэтчинг,
причинный вывод или перезапуск; switchback/кластеры; проверка сплиттера и назначения групп); SRM и
A/A/B для проверки рандомизации. [121] верно описывает A/A/B: сравнение двух контролей между собой и B
с контролем; больший размер выборки; подгруппы адекватного размера с ограничениями; объединение
контролей лучше сравнения с каждой/«лучшей». [122] — корректные 6 итогов: рандомизация → причинный
эффект; фиксация дизайна до запуска (гипотеза/метрики/роли/критерий/α/β/MDE/n/длительность); ошибки
I/II контролируемы, MDE ∝ 1/√n; p-value не вероятность H0, незначимый результат не доказывает
отсутствие эффекта, лучше эффект с ДИ; критерий под метрику и проверяется на A/A и A/B симуляциях,
дисперсия на уровне единицы рандомизации; SRM до анализа, промежуточные результаты — только со
специальными методами. Новых чисел/ссылок/ATX нет; numcheck 12 ключей и 21.4%/4.3 подтверждены
фактическим пересчётом. Замечаний к математике/смыслу не выявлено.

## 5. Numcheck: фактический пересчёт

`site_out/L02-01h-tester/numcheck_h_audit.py` повторил логику `test_P1_06`/`test_L02_01h`:

- **actual == registry**, 12 ключей: `HXdp-KImUzvw`, `PsZii5EdGQID`, `b12a-02-check`, `b12a-02-task-md`,
  `c6`, `gM_Ap0KwRdda`, `j0OXltWf48J`, `l02-delta-method`, `l02-sources`, `oXITCJx9DuiD`, `v3-02-mw`,
  `v3-02-ztest`.
- Относительно `1fb285da` удалены 4 ключа: `0TbNDT6sd4LV`, `c102`, `iLnluVA0693_`, `c110`; ранее
  (в d) уже были удалены 5 (`PPGmHecq2ujp`, `OUs12ravYdAN`, три `vis30-02-t-*`) — итого 9. Новых
  ключей нет, значения общих 12 не изменились.
- 21.4% и 4.3 подтверждены stdout [112]: `numcheck.confirm('21.4%', [112], ('id','pct')) == True`,
  `numcheck.confirm('4.3', [112], ('id','pct','neg','abs')) == True`; в `numcheck_before` они не попали.
- Удалённые ключи соответствуют исчезнувшим токенам: `09` из [105]/[114]/[122], `1010.5586`/`11` из
  [116], `81/82/86/87` из [122]; новых чисел в [105]/[110]/[114]/[116]/[121]/[122] нет.

## 6. Baseline-падения и почему это не регрессия

В detached worktree `1fb285da` воспроизведены ровно те же падения, что на текущем HEAD (см. таблицу):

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

## 7. Замечания / открытые вопросы оркестратору

1. **Пробелов покрытия не найдено:** `tests/test_L02_01h.py` (5 тестов, INV-01…05) и адаптированные
   `tests/test_L02_01g.py`/a–f покрывают структуру, точные тексты/бокс/числа, реестры, фактический
   numcheck, AI-core/P1-стражи, build/headless (14 боксов, [111] GIF/alt/width, [123]/[126] details,
   [108]/[112] PNG, [125] код/stdout), границы и отчёты. Тестером тесты в этом слое не изменялись;
   тестовый коммит не требуется — только отчёт.
2. **`numcheck_before["02"]`:** 12 ключей — фактический, совпадает с пересчётом; удалены 4 h-ключа
   (плюс 5 ранее в d); 21.4%/4.3 подтверждены stdout [112]. Реестр тестером не менялся.
3. **`main` ушёл вперёд:** `HEAD 4fa4c428` основан на `1fb285da` (цепочка от `06d750a3`), но на момент
   отчёта `main = a67de6f4`; `main` не предок ветки; P1-10/чужие ветки не трогались. Перед вливанием
   L02-01h или финальным z нужен перенос на актуальный `main` и повтор затронутых проверок.
4. **Headless-ширина:** viewport помощника 1258×802 (окно 1280×900); overflow ровно `#cell-32` (955/874,
   защищённый); `#cell-46` не overflow. [111] GIF/alt/width и [123]/[126] `<details>` присутствуют;
   [119] в базе — только stdout (PNG нет), выводы равны базе.
5. **Синхронизация Teacher/student/Lectoria и merge в main** не выполнялись — только L02-01z; слой
   остаётся in progress до z и явного решения оркестратора. Чужие `IMPROVEMENT-BACKLOG.md` (M),
   `specs/L02-01*.md`, `reports/orchestrator-L02-01*.md` (untracked) не мои и не коммитятся.
