# L02-01b — отчёт тестера

**Спека:** `specs/L02-01b.md` v1.0 · **Стандарт:** `specs/STYLE-01.md` v1.0 · **Родитель:**
`specs/L02-01.md` v1.0. **База слоя:** `9c7b7b1e` (HEAD слоя a); **ветка/worktree:** `l02-01`,
`.course-tools/work/l02-01`; **проверяемый коммит кодера:** `e8195400`
(`L02-01b: слой STYLE-01 для лекции 02 — ограничения, справка, пайплайн и виды тестов`).
**Роль:** тестер-исполнитель; окончательный вердикт — за оркестратором GLM 5.4.

## 0. Сводка

**Все INV-L02-01B-01…05 подтверждены; провалов реализации и пробелов покрытия, требующих дописывания
тестов, не найдено.** Целевой контур `test_L02_01b + test_L02_01a + P1_04_lecture + P1_05_lecture +
P1_07_lecture` — **21 passed**; `test_AI_core_untouched` — **17 passed**; `test_P1_06` fast —
**15 passed, 1 failed** (только baseline `test_p106_practices_untouched`); `test_V1` без `corpus_total` —
**27 passed, 4 deselected**; `test_ENV06` — 13 passed; `site/build_site.py` — rc 0 (24/503);
`env/build.py --check` — **24 из 24 ok**. `tests/test_L02_01b.py` тестером не изменялся: его 5 тестов
покрывают INV-01…05, включая реестры, негативы, headless и границы; дополнение L02-01a (6 якорей и
пересчёт visible/slides sha) уже в базе слоя `9c7b7b1e` и проходит.

Независимо установлено:
- ноутбук 02 — **128 ячеек**; относительно `9c7b7b1e` изменён `source` **ровно у [8], [9], [10], [12],
  [13], [16]** (6 markdown-ячеек); outputs, metadata, id, type, execution_count всех 128 ячеек совпадают
  с базой; 23 code-ячейки, 2 интерактива ([42] `explore_power`, [48] `conversion_sample_size`), PNG и
  всё остальное не менялись; защищённые [17]/[31]/[32] (id и SHA), 6 ATX-якорей, 30 слайдов сохранены;
- [8] `c6`: source = base-source минус ровно строка
  `*   Внешние классификации приведены по источникам из README; в курсе не проверяются.`;
  `<details>/<summary>/</details>` сбалансированы, строка изображения и alt побайтно совпадают с §2.1,
  3 содержательных `*   `-bullet (Guyatt/Sackett 1995; Оксфорд 2009/2011; GRADE) и абзац о blinding
  сохранены; `README`/«в курсе не проверяются» в [8] отсутствуют;
- [9] — точный сокращённый текст §2.2: 2 абзаца + 3 пронумерованных шага A/B + финальный абзац;
  сохранены корреляция vs причинность, смешивающие факторы, «трендовые товары», баннер, конверсия,
  «золотой стандарт»; исследований 2000-х/мета-анализов/`observational studies` нет; заголовок-строка
  без `###` точный;
- [10] — точный текст §2.3: заголовок-строка «**Ограничения на практике**», **6** коротких bullet с
  жирными метками (время/затраты, конфликт интересов, этические дилеммы, внешняя валидность,
  методологические ограничения, сетевые эффекты и загрязнение) + финальная фраза; старых длинных
  формулировок нет;
- [12] — точный текст §2.4: **7** bullet плана (последние «Роли» и «Итерация» сжаты); [13] — точный
  текст §2.5: вводный абзац, **7** нумерованных этапов с жирными метками, абзац «**Роли и цикл.**»;
  code-fence/«СПП»/«кошелька»/5%/20%/+1% и длинные повторы отсутствуют; [16] — ровно
  `### Цель тестирования` без завершающих пробелов; [11]/[14]/[15] и [0]–[7], [17]–[127] не менялись;
- `tests/l0201_registry.json` — 128 cells; `notebook_meta_sha256` тот же, что в слое a; source sha
  изменились ровно у [8,9,10,12,13,16], metadata/id/type без изменений; `l0201_problems(nb)==[]`;
  мутации source/metadata/числа ячеек дают непустой список;
- `tests/p106_registry.json` l02: changed `[2,4,5,6,7,8,9,10,12,13,16,17,18,22,32,35,42,48,58,66,76,
  84,87,92,98,102,108,112]`; after 128 / only_removed 45 / before 173; sha [8,9,10,12,13,16] новые,
  `changed=true`, `before_sha256`/id/type как в `06d750a3`; counts/totals 1282/343, visible 1753,
  slides 503, l02 visible 128/slides 30; `visible_sha256` = `c8307aa9…` пересчитан и совпал,
  `slides_sha256` = `bfdcd26e…` совпал (метаданные слайдов не изменились, но пересчитаны);
  `numcheck_before["02"]` без изменений; стражи AI-core/P1-04/05/07 не менялись и зелёные;
- build/env зелёные; `l02.json` — 128 ячеек, 30 слайдов, `frames`=0; headless: **1** бокс `#cell-99`,
  **21** `details.code-block`, **35** `.katex-display`, **2** overflow ровно `#cell-32` (955/874) и
  `#cell-46` (994/906), **5** таблиц, `.frames-panel`=0, `input[type=range]`=0, kernel-URL=[],
  ошибок загрузки нет; новые тексты видны, старые длинные фразы отсутствуют; в `#cell-8` DOM есть
  `<details>` (closed, summary точный) и `<img>` с точным alt и путём `…/assets/l02_evidence_pyramid.png`;
  `README` в `#cell-8` textContent отсутствует, Guyatt/Sackett (1995) и GRADE присутствуют.

Дополнений в `tests/test_L02_01b.py` не потребовалось. Изменения `tests/test_L02_01a.py` относительно
`9c7b7b1e` — ровно три разрешённых §3.4 кумулятивных места (`changed ==` → `⊆`, удалён устаревший
цикл равенства base для остальных ячеек, `l02['changed'] ==` → `⊆`); TARGETS/негативы/protected SHA/
якоря/границы сохранены.

## 1. Команды, rc и время

Окружение: `C:\Users\Ivano\Desktop\Hypothesis-Testing-Course\.venv-tests\Scripts\python.exe`;
`TEMP=TMP=TMPDIR=<worktree>/site_out/L02-01b-tester/tmp`. Время — фактическое (в скобках — pytest).

| Команда | rc | Фактический результат |
|---|---:|---|
| `pytest tests/test_L02_01b.py tests/test_L02_01a.py tests/test_P1_04_lecture.py tests/test_P1_05_lecture.py tests/test_P1_07_lecture.py -q` | 0 | **21 passed**; 14.12 с (15.00 с wall) |
| `pytest tests/test_AI_core_untouched.py -q --basetemp=\\?\...\bai` | 0 | **17 passed**; 5.92 с (6.93 с wall) |
| `pytest tests/test_P1_06.py -q -m "not slow and not aggregator"` | 1 | **15 passed, 1 failed, 18 deselected**; 10.83 с; только baseline `test_p106_practices_untouched` |
| `pytest tests/test_V1.py -q -m "not slow and not aggregator" -k "not corpus_total"` | 0 | **27 passed, 4 deselected**; 14.41 с |
| `pytest tests/test_ENV58.py -q` | 1 | 7 passed, 1 failed (`execution_count` у `l02-peeking-pvalue`); 5.75 с |
| `pytest tests/test_ENV06.py -q` | 0 | 13 passed; 5.73 с |
| `pytest tests/test_ENV57c.py -q` | 1 | 6 passed, 1 failed (`render.js`/`dupNote`); 48.71 с |
| `pytest tests/test_V2.py tests/test_V3.py -q` | 1 | **60 passed, 1 failed** (`test_V3.py::test_inv_5_test_b03_cell_lookup_green_on_rev`); 24.70 с |
| `python site/build_site.py` | 0 | `env: lessons 24, slides 503`; 4.59 с |
| `python env/build.py --check` | 0 | `Итог: 24 из 24 ok`; 0.87 с |
| `headless_audit.py` (независимый аудит `site_build`) | 0 | см. §2/§3; 4.27 с |
| registry-аудит (l0201/p106/l02.json) | 0 | 128/128 без ошибок; source sha изменились ровно у [8,9,10,12,13,16]; все хеши совпали |
| baseline `pytest tests/test_P1_06.py -q -m "not slow and not aggregator"` в detached worktree `9c7b7b1e` | 1 | **15 passed, 1 failed, 18 deselected**; 10.80 с — тот же `test_p106_practices_untouched` |
| baseline `tests/test_ENV58.py -q` в `9c7b7b1e` | 1 | 7 passed, 1 failed; 5.02 с — то же падение |
| baseline `tests/test_ENV57c.py -q` в `9c7b7b1e` | 1 | 6 passed, 1 failed; 46.82 с — то же падение |
| baseline `tests/test_V3.py -q -k test_inv_5_test_b03_cell_lookup_green_on_rev` в `9c7b7b1e` | 1 | 1 failed; 1.38 с — то же падение |

Логи: `site_out/L02-01b-tester/logs/{target,AI-core,P1_06,V1-no-corpus-total,ENV58,ENV06,ENV57c,V2-V3,build_site,env_check,headless_audit,registry_audit,baseline-*}.log`.
Временный baseline-worktree `site_out/L02-01b-tester/base9c` после проверок удалён.

## 2. Инварианты

### INV-L02-01B-01 — структура/защищённые: подтверждён
Тест: `test_l02_01b_01_structure_and_protected` (`tests/test_L02_01b.py:96–127`). Лог: `target.log`.

```python
assert len(cells) == len(bcells) == 128
changed = [i for i, (a, b) in enumerate(zip(bcells, cells)) if _src(a) != _src(b)]
assert changed == [8, 9, 10, 12, 13, 16]
assert all(cells[i]['cell_type'] == 'markdown' for i in CHANGED)
assert len(code) == 23
```

Независимая сверка с `9c7b7b1e`: 128 → 128; changed source `[8,9,10,12,13,16]`; changed outputs `[]`;
changed metadata `[]`; changed id/type `[]`; 23 code-ячейки; интерактивы [42]/[48]; 2 виджета в
`l02.json` (`c34`, `c40`); PNG/выводы не изменились. [17] `PsZii5EdGQID`, [31] `gM_Ap0KwRdda`,
[32] `l02-delta-method`: source равен `9c7b7b1e`; SHA [31] `3ef0b6bf…0ba7`, [32] `9553a1f7…84ae`;
[17]/[32] совпали с `P107_CELLS`; все не-source ключи защищённых без изменений. 6 ATX-якорей
`refs.toml` для l02 (`delta-example`, `ni-test`, `mde`, `srm-chi2`, `z-share`, `alt-direction`)
единственны; счётчик `len(refs02)==6` проверяется в `test_L02_01a.py` (база `9c7b7b1e`).

### INV-L02-01B-02 — тексты/актив: подтверждён
Тест: `test_l02_01b_02_texts_asset_negatives_and_lengths` (`tests/test_L02_01b.py:131–171`).
Логи: `target.log`; независимая печать source [8]/[9]/[10]/[12]/[13]/[16].

```python
assert _src(cells[8]) == b8.replace(T8_LINE, '', 1)
assert T8_LINE in b8
for i, target in ((9, T9), (10, T10), (12, T12), (13, T13)):
    assert _src(cells[i]).strip('\n') == target, i
assert _src(cells[16]) == '### Цель тестирования'
```

[8] — точное равенство base-source минус одна строка мета-хвоста; `<details>`/`</details>` и
`<summary>`/`</summary>` по одному; alt/путь изображения
`![Пирамида иерархии доказательности: …](assets/l02_evidence_pyramid.png)` точны; 3 содержательных
bullet с годами 1995/2009/2011, Guyatt/Sackett, Оксфордом, GRADE; в [8] нет `README` и «в курсе не
проверяются». [9]/[10]/[12]/[13] точно равны §2 после strip только ведущих/замыкающих переводов
строки; [16] ровно ATX без двух пробелов. [11]/[14]/[15] не изменены (и [0]–[7], [17]–[127]).
Негативы [9]: нет исследований 2000-х, «убедительные доказательства…», `observational studies`.
Негативы [10]: нет «Проведение РКИ может быть дорогим и трудоёмким», «В A/B-тестах пользователи
обычно вообще не знают…», «В сложных экосистемах». Негативы [13]: нет code-fence/СПП/кошелька/5%/20%/
+1%/длинного повтора. В [9]/[10]/[12]/[13]/[16] нет `$` и новых чисел; длины 9: ~1000 ≤1100,
10: 1382 ≤2300, 12: 779 ≤900, 13: 1264 ≤2300. Структуры: [9] 3 шага, [10] 6 bullet + финал, [12]
7 bullet, [13] вводный + 7 нумерованных этапов + «Роли и цикл.», [16] ATX.

### INV-L02-01B-03 — реестры/стражи: подтверждён
Тест: `test_l02_01b_03_registries_and_guards` (`tests/test_L02_01b.py:176–250`). Логи:
`target.log`, `registry_audit.log`, `AI-core.log`.

```python
assert reg['lesson'] == '02' and len(reg['cells']) == 128 and reg['ported_outputs'] == {}
assert rec['source_sha256'] == _sha(_src(c))
assert (rec['source_sha256'] != old['source_sha256']) == (i in CHANGED)
assert ai.l0201_problems(nb) == []
assert l02['changed'] == expected_changed
```

Аудит: l0201 — 128 записей, `notebook_meta_sha256` совпал с ноутбуком и с реестром `9c7b7b1e`;
`cells_err=[]`; source sha изменились ровно у `[8,9,10,12,13,16]`, metadata sha не изменились.
`l0201_problems(nb)==[]`; мутации source в [8,9,10,12,13,16,17,31,32], metadata ячейки/ноутбука,
удаление ячейки — non-empty (тест); AI-core 17 passed (включая protected/негативы). P1-04/05/07
зелёные; их код в этом слое не менялся (`diff_guards == []`). `test_L02_01a.py` адаптирован только
по §3.4 (diff проверен): `set(CHANGED) <= set(changed)`, удалён только устаревший цикл `base` для
остальных ячеек, `set(прежних changed) <= set(l02['changed'])`; все TARGETS/негативы/protected/якоря
и границы сохранены, тест зелёный в составе 21 passed.

p106: changed точно `[2,4,5,6,7,8,9,10,12,13,16,17,18,22,32,35,42,48,58,66,76,84,87,92,98,102,108,112]`;
для [8,9,10,12,13,16] sha = sha256 нового source, `changed=true`, `before_sha256` совпадает с
`06d750a3` и `9c7b7b1e`, id/type `markdown`; остальные cells (включая ранее изменённые 2,4,5,6,7 и
17,18,22,32,35,42,48,58,66,76,84,87,92,98,102,108,112) без изменений. after 128 / only_removed 45 /
before 173; totals 1282/343; total_visible 1753 / total_slides 503; l02 visible 128/slides 30;
`visible_sha256` = `c8307aa9800bf8740249811044dd42ca0106caf3c7c2b6a6f6778ef56d3f53e9` совпал с
пересчитанным по l02.json; `slides_sha256` = `bfdcd26e39f4184b2657a12629849fd8658d93c9e23d639a692c2d4cbedff09c`
совпал с sha256 канонизированного `d['slides']`; `reading.all.l02 == reading.lectures.l02`;
`numcheck_before["02"]` не изменён. ENV01 regex уже покрывают l02/l0201; ENV01 в слое не менялся.

### INV-L02-01B-04 — build/headless: подтверждён
Тест: `test_l02_01b_04_build_and_headless` (`tests/test_L02_01b.py:255–317`). Логи: `target.log`,
`build_site.log`, `env_check.log`, `headless_audit.log`.

```python
assert built_site.proc.returncode == 0 and 'slides 503' in built_site.proc.stdout
assert len(d['cells']) == 128 and len(d['slides']) == 30 and not any('frames' in c for c in d['cells'])
assert got['codeBlocks'] == 21 and got['katex'] == 35
assert len(got['overflow']) == 2 and {x['id'] for x in got['overflow']} == {'cell-32', 'cell-46'}
assert got['tables'] == 5 and got['boxes'] == 1 and got['boxIds'] == ['cell-99']
```

Сборка 24/503, env-check 24/24. Независимый headless (viewport 1258×802): `.cell` 125 (3 пустых md
опущены чтением; в `l02.json` 128), `.cell-code` 20, `.cell-interactive` 2, `details.code-block` 21,
`.katex-display` 35; overflow ровно `#cell-32` (955/874, защищённый) и `#cell-46` (994/906, как в базе,
не чинились); таблиц 5; walkthrough-бокс ровно 1 (`#cell-99`); `.frames-panel`=0, `input[type=range]`=0;
kernel-URL=[]; http-failure (кроме favicon) нет. Новые фразы [9]/[10]/[12]/[13]/[16] видны (6 проверок
— все True); старые длинные фразы [9]/[10]/[13] и мета-хвост [8] отсутствуют. В `#cell-8`: есть
`<details>` (`open=false` — нормально), summary ровно «Справка: иерархия доказательности (из
доказательной медицины)»; `<img>` с alt ровно «Пирамида иерархии доказательности: от описаний
отдельных случаев внизу к метаанализам и систематическим обзорам наверху» и src
`notebooks/l02/assets/l02_evidence_pyramid.png` (оканчивается на `assets/l02_evidence_pyramid.png`);
в textContent `#cell-8` нет `README`, есть `Guyatt и Sackett (1995)` и `GRADE`.

### INV-L02-01B-05 — границы/отчёты: подтверждён
`git diff --name-status 9c7b7b1e..e8195400` — ровно 6 разрешённых путей:
`lecture.ipynb` лекции 02, `reports/coder-L02-01b.md`, `tests/l0201_registry.json`,
`tests/p106_registry.json`, `tests/test_L02_01a.py`, `tests/test_L02_01b.py`.
`env/*`, `practice-kit/*`, `figures/l02`, `assets/*`, `tests/test_L01_*`, `tests/l0104_registry.json`,
`tests/test_P1_06.py`, `tests/test_AI_core_untouched.py`, `tests/test_P1_04_lecture.py`,
`tests/test_P1_05_lecture.py`, `tests/test_P1_07_lecture.py`, README/docs — не менялись; Teacher/student/
Lectoria не синхронизировались; слой не влит в main. Отчёт кодера на месте; чужие
`IMPROVEMENT-BACKLOG.md`, `specs/L02-01*.md`, `reports/orchestrator-L02-01a.md` не коммитятся.

## 3. Матрица INV / доказательства

| INV | Тест | Лог/доказательство | Статус |
|---|---|---|---|
| L02-01B-01 | `test_l02_01b_01_structure_and_protected` | `target.log`; независимая сверка с `9c7b7b1e` | подтверждён |
| L02-01B-02 | `test_l02_01b_02_texts_asset_negatives_and_lengths` | `target.log`; печать source [8]/[9]/[10]/[12]/[13]/[16] | подтверждён |
| L02-01B-03 | `test_l02_01b_03_registries_and_guards` + AI-core/P1 | `registry_audit.log`, `AI-core.log`, `target.log` | подтверждён |
| L02-01B-04 | `test_l02_01b_04_build_and_headless` | `build_site.log`, `env_check.log`, `headless_audit.log` | подтверждён |
| L02-01B-05 | `test_l02_01b_05_boundaries_and_reports` + git diff | `git diff --name-status 9c7b7b1e..e8195400` | подтверждён |

## 4. Математическая / смысловая сверка

Слой редакционный: меняется только проза шести markdown-ячеек; формулы, код, выводы, PNG, таблицы,
активы, интерактивы и структура не затронуты. Учебные факты сохранены: в [9] — корреляция vs
причинность, смешивающие факторы, «трендовые товары»/активные покупатели, случайное деление на
контроль/тест, стандарт/новый баннер, конверсия, рандомизация известных/неизвестных различий, связь
значимого изменения с баннером, «золотой стандарт»; в [10] — все 6 ограничений (время/затраты,
конфликт интересов/публикационное смещение/ранняя остановка, этика/риск, объяснительные vs
прагматические РКИ/внешняя валидность, внутригрупповая изменчивость, сетевые эффекты/загрязнение);
в [12]/[13] — все 7 этапов, поля гипотезы, пример с чистой ценой, роли трёх команд и итерационный
цикл; [8] — иерархия доказательности, blinding, Guyatt/Sackett, Оксфорд, GRADE; [16] — заголовок без
пробелов. Новых чисел/формул/якорей нет; 1995/2009/2011 сохранены; 5%/20%/+1% удалены как старые
числовые примеры по прямому указанию §2.5. Замечаний к математике/смыслу не выявлено.

## 5. Baseline-падения и почему это не регрессия

- **`test_P1_06::test_p106_practices_untouched`** — воспроизведён в detached worktree `9c7b7b1e`:
  15 passed, 1 failed, те же `practice-kit/cases/p2..p7/.../llm/blocks.json`; `practice-kit` в слое
  не менялся.
- **`test_ENV58::test_inv_58_1_new_cell_placement_source_and_outputs`** — в `9c7b7b1e` то же:
  7 passed, 1 failed (`execution_count` у `l02-peeking-pvalue`); не регрессия. Прочие проверки ENV58
  (включая image/asset для c6) проходят.
- **`test_ENV57c::test_env177_render_skips_empty_stream_js`** — в `9c7b7b1e` то же: 6 passed, 1 failed
  (`render.js`/`dupNote`); `env/*` и render.js не менялись — не регрессия.
- **`test_V3.py::test_inv_5_test_b03_cell_lookup_green_on_rev`** — в `9c7b7b1e` то же: 1 failed
  (0 ячеек 01 с «(см. П1», исторический TIP-тест B03); `test_V3.py` не менялся — не регрессия.
- F7 (`test_ENV01E` — чужой workflow) и исторические падения не чинились.

## 6. Замечания / открытые вопросы оркестратору

1. **Пробелов покрытия не найдено:** `tests/test_L02_01b.py` (5 тестов, INV-01…05) и обновлённый
   `tests/test_L02_01a.py` покрывают INV, точные тексты, актив c6, негативы, реестры, AI-core/P1-стражи,
   build/headless и границы. Тестером тесты в этом слое не изменялись; тестовый коммит не требуется —
   только отчёт.
2. **`main` ушёл вперёд:** `HEAD e8195400` основан на `9c7b7b1e` (цепочка от `06d750a3`), но на момент
   отчёта `main = 1cb35ec5` (P1-10/docs); `main` не предок ветки; P1-10/чужие ветки не трогались.
   Перед вливанием L02-01b или финальным z нужен перенос на актуальный `main` и повтор затронутых
   проверок.
3. **Baseline-падения** ENV58/ENV57c/V3/P1_06 воспроизведены на `9c7b7b1e` (см. §5) — не регрессия
   слоя b.
4. **Headless-ширина:** фактический viewport помощника — 1258×802 (окно 1280×900); 2 overflow
   (`#cell-32`, `#cell-46`) соответствуют базе и спеке и в этом слое не чинились. `details` в `#cell-8`
   закрыт по умолчанию — это нормально; alt/src проверены по атрибутам, как требует спека.
5. **Синхронизация Teacher/student/Lectoria и merge в main** не выполнялись — только L02-01z; слой
   остаётся in progress до z и явного решения оркестратора. Чужие `IMPROVEMENT-BACKLOG.md` (M),
   `specs/L02-01*.md` (untracked) и `reports/orchestrator-L02-01a.md` (untracked) не мои и не
   коммитятся.
