# L02-01a — отчёт тестера

**Спека:** `specs/L02-01a.md` v1.0 · **Стандарт:** `specs/STYLE-01.md` v1.0 · **План/аудит:**
`specs/L02-01.md` v1.0. **База:** `main 06d750a3`; **ветка/worktree:** `l02-01`,
`.course-tools/work/l02-01`; **проверяемый коммит кодера:** `3621961c`
(`L02-01a: слой STYLE-01 для лекции 02 — вступление и ключевая идея РКИ, регистрация слоя l0201`).
**Роль:** тестер-исполнитель; окончательный вердикт — за оркестратором GLM 5.4.

## 0. Сводка

**Все INV-L02-01A-01…05 подтверждены на проверенном дереве; провалов реализации не найдено.**
Целевой контур `test_L02_01a + P1_04_lecture + P1_05_lecture + P1_07_lecture` — **16 passed**
(после дополнения тестера — снова 16 passed); `test_AI_core_untouched` — **17 passed**;
`test_V1` без `corpus_total` — **27 passed, 4 deselected**; `test_ENV06` — 13 passed;
`site/build_site.py` — rc 0 (24 занятия / 503 слайда); `env/build.py --check` — **24 из 24 ok**.

Независимо установлено:
- ноутбук 02 — **128 ячеек**; относительно `06d750a3` изменён `source` **ровно у [2], [4], [5], [6], [7]**
  (5 markdown-ячеек); outputs, metadata, id, type, execution_count всех 128 ячеек совпадают с базой;
  23 code-ячейки, 2 интерактива ([42] `explore_power`, [48] `conversion_sample_size`), PNG-наборы [18]/[22]/
  [39]/[45]/[58]/[66]/[76]/[84]/[87]/[92]/[98]/[102]/[108]/[112] — базовые;
  защищённые [17]/[31]/[32], 6 ATX-якорей `refs.toml` для l02, `env/*`, `practice-kit/*`, `figures/l02`,
  `assets/*`, `tests/l0104_registry.json`, `tests/test_L01_*`, `tests/test_P1_06.py` — без изменений;
- [2], [4], [5], [6], [7] точно равны §2 спеки (с учётом допустимой расстановки пустых строк внутри
  абзацев); [2] ≤ 260 знаков; [5] ровно 4 bullet, [6]/[7] — по 5 bullet + 4 вложенных ограничения [7];
  заголовок [5] и ATX [6]/[7] сохранены; новых чисел/формул/боксов нет; старые маркетинговые фразы и
  дубли удалены;
- `tests/l0201_registry.json` — 128 cells, `notebook_meta_sha256` и все source/metadata sha совпадают;
  `l0201_problems(nb) == []`; мутации source/metadata/числа ячеек/удаление ячейки дают непустой список;
  `test_AI_core_untouched.py` (17), `test_P1_04_lecture.py`, `test_P1_05_lecture.py`,
  `test_P1_07_lecture.py` зелёные; protected SHA [17]/[31]/[32] сохранены; legacy-assert'ы не удалены;
- `tests/p106_registry.json` l02: `after_cells=128`, `only_removed=45`, `before_cells=173`; changed
  `[2,4,5,6,7,17,18,22,32,35,42,48,58,66,76,84,87,92,98,102,108,112]`; source sha [2,4,5,6,7] новые,
  `before_sha256`/id/type прежние; totals 1282/343, visible 1753, slides 503, l02 visible 128/slides 30;
  `visible_sha256` = `ce931d0c…` (пересчитан по source+`\0`), `slides_sha256` = `bfdcd26e…`
  (пересчитан по канонизированному `d['slides']`), `numcheck_before["02"]` без изменений;
- build/env зелёные; `site_build/env/data/l02.json` — 128 ячеек, 30 слайдов, `frames`=0;
- headless `read.html#l02`: **1** walkthrough-бокс (`#cell-99`), **21** `details.code-block` (20 `.cell-code`
  + 2 `.cell-interactive`; 125 `.cell` — чтение опускает 3 пустых md), **35** `.katex-display`,
  **2** overflow ровно `#cell-32` (955>874, защищённый) и `#cell-46` (994>906, как в базе), **5** таблиц,
  `.frames-panel`=0, `input[type=range]`=0, kernel-URL=[], ошибок загрузки нет; новые тексты видны,
  старых маркетинговых фраз и дублей в body нет.

**Дополнение тестера (один коммит с отчётом):** в `tests/test_L02_01a.py` добавлены (без удаления и
ослабления существующих assert'ов) точная проверка, что refs.toml для l02 даёт **ровно 6** ATX-якорей,
и пересчёт `visible_sha256`/`slides_sha256` по фактическому собранному `l02.json` с сверкой с
`p106_registry`. Это закрывает пробел: ранее `slides_sha256` только сравнивался `reading.all` vs
`reading.lectures`, но не пересчитывался тестом.

## 1. Команды, rc и время

Окружение: `C:\Users\Ivano\Desktop\Hypothesis-Testing-Course\.venv-tests\Scripts\python.exe`;
`TEMP=TMP=TMPDIR=<worktree>/site_out/L02-01a-tester/tmp`. Время — фактическое (в скобках — pytest).

| Команда | rc | Фактический результат |
|---|---:|---|
| `pytest tests/test_L02_01a.py tests/test_P1_04_lecture.py tests/test_P1_05_lecture.py tests/test_P1_07_lecture.py -q` (до дополнения) | 0 | **16 passed**; 12.04 с (12.98 с wall) |
| то же после добавления проверок хешей/6 якорей | 0 | **16 passed**; 9.23 с (9.80 с wall) |
| `pytest tests/test_AI_core_untouched.py -q --basetemp=\\?\...\bai2` | 0 | **17 passed**; 5.15 с (5.72 с wall) |
| `pytest tests/test_P1_06.py -q -m "not slow and not aggregator"` | 1 | **15 passed, 1 failed, 18 deselected**; 10.29 с; только baseline `test_p106_practices_untouched` |
| `pytest tests/test_ENV58.py -q` | 1 | 7 passed, 1 failed (`execution_count` у не относящейся к слою ячейки); 5.16 с |
| `pytest tests/test_ENV06.py -q` | 0 | 13 passed; 6.70 с |
| `pytest tests/test_ENV57c.py -q` | 1 | 6 passed, 1 failed (`render.js`/`dupNote`); 35.16 с |
| `pytest tests/test_V1.py -q -m "not slow and not aggregator" -k "not corpus_total"` | 0 | **27 passed, 4 deselected**; 13.57 с |
| `pytest tests/test_V2.py tests/test_V3.py -q` | 1 | **60 passed, 1 failed** (`test_V3.py::test_inv_5_test_b03_cell_lookup_green_on_rev`); 17.65 с |
| `python site/build_site.py` | 0 | `env: lessons 24, slides 503`; 4.74 с |
| `python env/build.py --check` | 0 | `Итог: 24 из 24 ok`; 0.85 с |
| `headless_audit.py` (независимый аудит `site_build`) | 0 | см. §2/§3; 3.14 с |
| `pytest tests/test_ENV01.py -q -k diff_within_whitelist` | 1 | 1 failed, 22 deselected; 0.74 с; только давний чужой `.github/workflows/publish_versions.yml` |
| baseline `pytest tests/test_P1_06.py -q -m "not slow and not aggregator"` в detached worktree `06d750a3` | 1 | **15 passed, 1 failed, 18 deselected**; 10.60 с — тот же `test_p106_practices_untouched` |
| baseline `tests/test_ENV58.py -q` в `06d750a3` | 1 | 7 passed, 1 failed; 5.24 с — то же падение |
| baseline `tests/test_ENV57c.py -q` в `06d750a3` | 1 | 6 passed, 1 failed; 40.68 с — то же падение |
| baseline `tests/test_V3.py -q -k test_inv_5_test_b03_cell_lookup_green_on_rev` в `06d750a3` | 1 | 1 failed; 1.15 с — то же падение |

Логи: `site_out/L02-01a-tester/logs/{target,target_final,AI-core,P1_06,ENV58,ENV06,ENV57c,V1-no-corpus-total,V2-V3,ENV01-whitelist,build_site,env_check,headless_audit,registry_audit,slides_hash_try,baseline-*}.log`.
Временный baseline-worktree `site_out/L02-01a-tester/base06` после проверок удалён.

## 2. Инварианты

### INV-L02-01A-01 — структура/защищённые: подтверждён
Тест: `test_l02_01a_01_structure_protected_anchors` (`tests/test_L02_01a.py:90–129`). Лог: `target_final.log`.

```python
assert len(cells) == len(bcells) == 128
assert {k: v for k, v in nb.items() if k != 'cells'} == {k: v for k, v in base.items() if k != 'cells'}
assert changed == [2, 4, 5, 6, 7]
for i, (b, c) in enumerate(zip(bcells, cells)):
    assert _cid(b) == _cid(c) and b['cell_type'] == c['cell_type']
    assert (b.get('metadata') or {}) == (c.get('metadata') or {})
    assert c.get('outputs') == b.get('outputs') and c.get('execution_count') == b.get('execution_count')
```

Независимая сверка с `06d750a3`: 128 → 128; changed source `[2,4,5,6,7]`; changed outputs `[]`;
changed metadata `[]`; changed id/type `[]`; changed cells all markdown; 23 code-ячейки; интерактивы
[42] (`explore_power`) и [48] (`conversion_sample_size`); PNG-наборы 14 code-ячеек тождественны базе.
Protected: [17] `PsZii5EdGQID`, [31] `gM_Ap0KwRdda`, [32] `l02-delta-method`; SHA [31] =
`3ef0b6bf…0ba7`, [32] = `9553a1f7…84ae`, [17]/[32] совпадают с `P107_CELLS`; все не-source ключи
[17]/[31]/[32] равны базе; [17]/[31]/[32] source равны базе (кроме зарегистрированных P1-07-изменений
[17]/[32] — проверяются protected SHA, как в спеке). 6 ATX-якорей из `refs.toml` (`delta-example`,
`ni-test`, `mde`, `srm-chi2`, `z-share`, `alt-direction`) присутствуют и единственны; после дополнения
тестером проверяется `len(refs02) == 6`.

### INV-L02-01A-02 — точные тексты: подтверждён
Тест: `test_l02_01a_02_exact_texts_bullets_and_negatives` (`tests/test_L02_01a.py:134–162`).
Лог: `target_final.log`; независимая печать source [2]/[4]/[5]/[6]/[7].

```python
for i in CHANGED:
    got = _src(cells[i]).replace('\r\n', '\n').strip('\n')
    assert got == TARGETS[i], (i, got)
assert '**Что показывает вывод.**' not in '\n'.join(_src(cells[i]) for i in CHANGED)
assert len(_src(cells[2])) <= 260
```

[2] — ровно 2 предложения: A/B-тестирование = РКИ; «Он позволяет отделить эффект изменения…»;
слов «золотым ключом», «маркетинговых», «нашего домена», «фундаменте» нет. [4] — вводная строка,
3 пронумерованных шага, финальная фраза «Точных копий у нас нет, поэтому сравниваем группы…»;
чистый текст без `'измененной'`; структура сохранена. [5] — жирный заголовок-строка как в базе,
4 top-level bullet; нет дубля «Без рандомизации эффект нового дизайна кнопки не отделить от того,
что пользователи…». [6] — ATX `### Ключевая идея РКИ` с ведущей пустой строкой как в базе,
5 top-level bullet; нет «Рандомизация распределяет…» и удалённого дубля про кнопку. [7] — ATX
`### Почему РКИ — золотой стандарт`, 5 top-level bullet, 4 вложенных `  - ` ограничения, фраза
«Откуда взялась идея „золотого стандарта“ — в справке ниже.» сохранена. Все 5 — markdown, без `$`,
чисел и формул; [8]–[127] не изменены (тест обходит все 128).

### INV-L02-01A-03 — реестры/стражи: подтверждён
Тест: `test_l02_01a_03_registries_and_guards` (`tests/test_L02_01a.py:167–222`); дополненные проверки
хешей в `test_l02_01a_04_build_and_headless`. Логи: `target_final.log`, `registry_audit.log`, `AI-core.log`.

```python
assert reg['lesson'] == '02' and len(reg['cells']) == 128 and reg['ported_outputs'] == {}
assert reg['notebook_meta_sha256'] == _sha(_canon({k: v for k, v in nb.items() if k != 'cells'}))
for i, (c, rec) in enumerate(zip(nb['cells'], reg['cells'])):
    assert rec['id'] == _cid(c) and rec['type'] == c['cell_type']
    assert rec['source_sha256'] == _sha(_src(c)) and rec['metadata_sha256'] == _sha(_canon(c.get('metadata') or {}))
```

Независимый аудит: l0201 — `lesson=02`, 128 записей, meta совпал, `cells_err=[]`. `l0201_problems(nb)==[]`;
мутации source (2,4,17,31,32,54), metadata ячейки, metadata ноутбука, удаление последней ячейки →
non-empty (тест); AI-core 17 passed, включая `test_p107_layer_is_registered_and_live` и негативные
контроли. P1-05/P1-07: жёсткое `changed == [17,32]` заменено на `l0201_problems(nb)==[]`; для
[17]/[32] сохранены проверки не-source ключей и protected SHA; [17]/[31]/[32] проверки сохранены;
P1-04 не менялся и 4 файла P1-лекций вместе с L02 прошли (16 passed). `test_L01_*`, `l0104_registry`,
`test_P1_06.py` не менялись; `test_P1_06` 15 passed + baseline failed.

p106 l02: changed `[2,4,5,6,7,17,18,22,32,35,42,48,58,66,76,84,87,92,98,102,108,112]`; after 128,
only_removed 45, before 173; source sha [2,4,5,6,7] = sha256 нового source, `changed=true`,
`before_sha256`/id/type равны базе; прежние changed-ячейки остались `changed=true`; totals 1282/343,
total_visible 1753, total_slides 503, l02 visible 128/slides 30; `reading.all.l02 == reading.lectures.l02`;
`numcheck_before["02"]` совпал с базой. Пересчёт по собранному `l02.json`: visible sha
`ce931d0c999c4f76877f1d29e9448636bc4f4a9dcce01bfb7249f6651fb2bdf8` совпал; slides sha
`bfdcd26e39f4184b2657a12629849fd8658d93c9e23d639a692c2d4cbedff09c` совпал (sha256 канонизированного
списка слайдов, тот же признак, что даёт значение в реестре). ENV01 whitelist содержит все пять
узких regex L02-01 (specs, tests/test_L02_01, reports, reports/cycles, l0201_registry).

### INV-L02-01A-04 — build/headless: подтверждён
Тест: `test_l02_01a_04_build_and_headless` (`tests/test_L02_01a.py:226–...`). Логи: `target_final.log`,
`headless_audit.log`, `build_site.log`, `env_check.log`, `registry_audit.log`.

```python
assert built_site.proc.returncode == 0 and 'slides 503' in built_site.proc.stdout
assert len(d['cells']) == 128 and len(d['slides']) == 30 and not any('frames' in c for c in d['cells'])
assert got['boxes'] == 1 and got['boxIds'] == ['cell-99']
assert got['codeBlocks'] == 21 and got['katex'] == 35 and got['tables'] == 5
```

`site/build_site.py`: rc 0, 24 занятия / 503 слайда; `env/build.py --check`: rc 0, «24 из 24 ok».
`l02.json`: 128 ячеек, 30 слайдов, `frames`=0, demo widget-view (не менялся). Независимый headless
(viewport 1258×802): `.cell` 125 (3 пустых md опущены чтением), `.cell-code` 20, `.cell-interactive` 2,
`details.code-block` 21, `.katex-display` 35; overflow ровно два — `#cell-32` (sw 955 / cw 874,
защищённый) и `#cell-46` (sw 994 / cw 906) — как в базе, не чинились; таблиц 5; walkthrough-бокс
ровно 1 (`#cell-99`); `.frames-panel` 0, `input[type=range]` 0; kernel-URL 0; http-failure (кроме
favicon) нет. В body видны новые фразы [2]/[4]/[5]/[6]/[7] (6 ключевых фрагментов — все True);
отсутствуют «золотым ключом к успеху», «фундаменте любого серьезного продуктового развития»,
«маркетинговых экспериментов», «как мы чаще называем его в нашем домене», «Точные копии вселенной»,
«Без рандомизации эффект нового дизайна кнопки не отделить от того, что пользователи» — все True.

### INV-L02-01A-05 — границы/отчёты: подтверждён
`git diff --name-status 06d750a3..3621961c` — ровно 9 разрешённых путей:
`lecture.ipynb` лекции 02, `reports/coder-L02-01a.md`, `tests/l0201_registry.json`,
`tests/p106_registry.json`, `tests/test_AI_core_untouched.py`, `tests/test_ENV01.py`,
`tests/test_L02_01a.py`, `tests/test_P1_05_lecture.py`, `tests/test_P1_07_lecture.py`.
`env/*`, `practice-kit/*`, `figures/l02`, `assets/*`, `tests/test_L01_*`, `tests/l0104_registry.json`,
`tests/test_P1_06.py`, Teacher/student/Lectoria — не менялись. Отчёты кодера и тестера на месте.
Слой не синхронизирован и не влит в main (это z); `test_L02_01a.py` проверяет границы по git diff.
Чужие `IMPROVEMENT-BACKLOG.md`, `specs/L02-01.md`, `specs/L02-01a.md` не коммитятся.

## 3. Матрица INV / доказательства

| INV | Тест | Лог/доказательство | Статус |
|---|---|---|---|
| L02-01A-01 | `test_l02_01a_01_structure_protected_anchors` | `target_final.log`; независимая сверка с базой; 6 якорей (дополнено тестером) | подтверждён |
| L02-01A-02 | `test_l02_01a_02_exact_texts_bullets_and_negatives` | `target_final.log`; печать source [2]/[4]/[5]/[6]/[7] | подтверждён |
| L02-01A-03 | `test_l02_01a_03_registries_and_guards` + дополненные хеш-проверки в `test_l02_01a_04_build_and_headless` | `registry_audit.log`, `AI-core.log`, `target_final.log` | подтверждён |
| L02-01A-04 | `test_l02_01a_04_build_and_headless` | `build_site.log`, `env_check.log`, `headless_audit.log` | подтверждён |
| L02-01A-05 | `test_l02_01a_05_boundaries` + git diff | `git diff --name-status 06d750a3..3621961c` | подтверждён |

## 4. Математическая / смысловая сверка

Слой редакционный: меняется только проза верхнего блока; формулы, код, выводы, PNG, данные, таблица
и активы не затронуты (128 cells, outputs/metadata/id/type без изменений; 23 code-ячейки, те же PNG).
Факты сохранены: идеальный эксперимент с двумя копиями мира; невозможность точных копий; РКИ как
случайное распределение по группам; A/B как частный случай; примеры изменений (версии страницы, выдача,
ценообразование); отсутствие рандомизации и смешивающие факторы; ограничения (время/затраты, конфликт
интересов, внешняя валидность, сетевые эффекты); справка-отсылка к [8] («ниже»), сам [8] не менялся.
Удалённые дубли не уносили новых фактов: [5] сохранил определение РКИ/A/B и примеры, [6] — рандомизацию,
смешивающие факторы и контроль известных/неизвестных различий, [7] — причинность, ограничения и справку.
`STYLE-01` ST-01/02/04/15/27/30/31 соблюдены в границах слоя; боксы/заголовки-якоря не менялись.
Замечаний к математике/смыслу не выявлено.

## 5. Baseline-падения и почему это не регрессия

- **`test_P1_06::test_p106_practices_untouched`** — воспроизведён в detached worktree `06d750a3`:
  15 passed, 1 failed, тот же `practice-kit/cases/p2..p7/.../llm/blocks.json`; L02-01a не меняет
  `practice-kit` (`git diff 06d750a3..3621961c -- practice-kit` пуст).
- **`test_ENV58::test_inv_58_1_new_cell_placement_source_and_outputs`** — в `06d750a3` то же:
  7 passed, 1 failed (`execution_count` у `l02-peeking-pvalue` вне изменённых 5 ячеек); не регрессия.
- **`test_ENV57c::test_env177_render_skips_empty_stream_js`** — в `06d750a3` то же:
  6 passed, 1 failed (`render.js`/`dupNote`); `env/*` и render.js не менялись — не регрессия.
- **`test_V3.py::test_inv_5_test_b03_cell_lookup_green_on_rev`** — в `06d750a3` то же:
  1 failed (0 ячеек 01 с «(см. П1», исторический TIP-тест B03); `tests/test_V3.py` не менялся — не регрессия.
- **`test_ENV01E_diff_within_whitelist`** — только давний F7 чужой `.github/workflows/publish_versions.yml`;
  L02-01a добавил узкие пути после литерала, иных файлов вне whitelist нет.
- F7/исторические падения не чинились.

## 6. Замечания / открытые вопросы оркестратору

1. **Дополнение тестера:** в `tests/test_L02_01a.py` добавлены проверка `len(refs02) == 6` и пересчёт
   `visible_sha256`/`slides_sha256` по собранному `l02.json` с сверкой с `p106_registry`; существующие
   assert'ы не удалялись и не ослаблялись. Итог повторного целевого прогона — 16 passed (9.23 с).
2. **`main` ушёл вперёд:** `HEAD 3621961c` основан на заявленной базе `06d750a3`, но на момент отчёта
   `main = 1cb35ec5` (P1-10 и docs), `main` не предок ветки; P1-10/чужие ветки не трогались. Перед
   вливанием L02-01a (или финального z) оркестратору нужен перенос на актуальный `main` и повтор
   затронутых проверок.
3. **Baseline-падения** ENV58/ENV57c/V3/P1_06 воспроизведены на `06d750a3` (см. §5), это не регрессия
   L02-01a; P1_06 — долг practice-kit p2..p7, ENV58/ENV57c/V3 — исторические падения вне слоя.
4. **Headless-ширина:** фактический viewport помощника — 1258×802 (окно 1280×900), не ровно 1280×800;
   2 overflow (`#cell-32`, `#cell-46`) соответствуют базе и спеке (не чинились в этом слое).
5. **Синхронизация Teacher/student/Lectoria и merge в main** не выполнялись — это L02-01z; слой
   остаётся in progress до z и до явного решения оркестратора. Рабочее дерево содержит чужие
   `IMPROVEMENT-BACKLOG.md` (M), `specs/L02-01.md` и `specs/L02-01a.md` (untracked) — не мои, не
   коммитятся.
