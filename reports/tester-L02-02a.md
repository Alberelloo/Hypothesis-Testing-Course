# L02-02a — отчёт тестера

**Спека:** `specs/L02-02a.md` v1.1 · **Родитель:** `specs/L02-02.md` v1.1 · **База слоя:** `main b9eccc08`;
**ветка/worktree:** `l02-02`, `.course-tools/work/l02-02`; **проверяемый коммит кодера:** `b3cf7076`
(`L02-02a: технические записи курса/спек убраны из 8 code-ячеек лекции 02`).
**Роль:** тестер-исполнитель; окончательный вердикт — за оркестратором GLM 5.4.

## 0. Сводка

**Все INV-L02-02A-01…05 подтверждены; дефектов реализации не найдено.** Целевой контур
`test_L02_02a + test_L02_01a…h.py` — **46 passed**; P1-стражи — 35 passed, 1 baseline failed
(`P1_07_teacher::test_i2_refs_table…`); Q17 полный — 14 passed, 3 failed (те же baseline-имена; target
`test_q17_cells_on_head_equal_q17_rev` — **1 passed**); AI-core (с `core.longpaths`) — **16 passed, 1
failed** (`test_inv_1_core_bytes_equal_base`, baseline); P1_06 fast — **12 passed, 4 failed**
(baseline); ENV06+ENV40 — 23 passed, 1 failed (`ENV06::test_ENV22_solution_head`, baseline);
`site/build_site.py` — rc 0 (**24 занятия, 503 слайда**); `env/build.py --check` — **24 из 24 ok**.

Независимо установлено:
- ноутбук 02 — **128 cells**; относительно `b9eccc08` изменён `source` **ровно у 8 code-ячеек**
  `[1,35,66,76,84,92,112,125]`; outputs, metadata, id, type, execution_count всех 128 ячеек совпадают
  с базой; 23 code, 2 `interact` [42]/[48] (c34/c40 сохранены), 30 слайдов, 14 боксов, 21 code-block,
  35 katex, 5 таблиц, overflow только `cell-32`, frames/ranges=0 — без изменений;
- [1] удалён только комментарий → `SEED = 2026`; [35] удалена строка `# ENV-43… (ADR 0041)`, смысловой
  комментарий «при верной H0 доля отвержений = α» сохранён; [66] и [84] `print(subtitle)` без inline
  ENV-43; [76] удалены обе строки VIS-24; [92] `print(subtitle)` без inline ENV-43 и удалена строка
  VIS-22; [112] удалена строка `# ENV-43: те же доли текстом…`, смысловые `# z-статистика A/A-теста`
  и `# Одна A/A-траектория…` сохранены; [125] `SEED_B12A_02` → `SEED_TASK` в двух строках, число 1202,
  rng и остальной код не изменены; все 8 ячеек компилируются; запрещённые ADR 0036/ADR 0041/ENV-43/
  VIS-24/VIS-22/`SEED_B12A_02` в них отсутствуют, `SEED_TASK` присутствует;
- `[112]` outputs не менялись: в базе `b9eccc08` и на HEAD это **stdout + ровно 1 PNG** (display_data
  `text/plain`+`image/png`), не 2 PNG. Формулировка §4.6 спеки «[112] stdout/2 PNG» **не соответствует
  фактической базе**; кодёр справедливо отметил расхождение, его замечание подтверждено независимо.
  Это ошибка текста спеки/сводки, не production-дефект; outputs [112] побайтно равны базе, и test_02a_01
  это проверяет (плюс headless `img112 >= 1`; фактически 1);
- `tests/l0201_registry.json` — 128 cells; meta/id/type/metadata sha без изменений; source_sha
  изменились ровно у TECH8; `l0201_problems(nb)==[]`; мутации source/metadata/числа ячеек → non-empty;
- `tests/p106_registry.json` l02: `changed = old_changed | TECH8` (новые только 1 и 125), **75 позиций**;
  sha всех 128 фактические; `changed=true` у 75; before/id/type не менялись; counts 128/45/173,
  totals 1282/343, total_visible 1753, total_slides 503, l02 visible 128/slides 30; `visible_sha256`
  пересчитан (`d0a6315c…`) и равен sha256(source+`\0`) по l02.json; `slides_sha256` совпал с `bfdcd26e…`
  и не изменился; `numcheck_before["02"]` — фактический пересчёт, **12 ключей**, совпадает с базой/
  `numcheck.confirm` (см. §4);
- build/env зелёные; `l02.json` — 128 cells, 30 slides, `frames`=0; независимый headless:
  `.cell` 125 (норма чтения; JSON 128), **14 боксов** в порядке `19,23,40,44,49,59,67,77,85,88,93,99,
  103,114` (label «Что показывает вывод», у всех 1 содержательный `<p>`), **21** code-block, **35**
  `.katex-display`, **overflow ровно `cell-32`** (955/874), **5** таблиц, `.frames-panel`=0,
  `input[type=range]`=0, `.cell-interactive`=2 ровно [42]/[48], kernel-URL=[], ошибок загрузки нет
  (favicon 404 допустим); в раскрытом коде TECH-ячеек нет ADR/ENV-43/VIS-24/VIS-22/`SEED_B12A_02`,
  есть `SEED_TASK`; [108]/[112]/[111] изображения на месте;
- Q17 alias узкий: `HEAD_ALIASES == {(LEC02, TASK): (("SEED_B12A_02","SEED_TASK"),)}`; `_alias_source`
  применяется только к этой паре и только в `_q17_cells_differ_on_head` к обеим сторонам; для
  `(LEC02,'c34')` и другого path возвращается исходный объект; `_q17_cells_differ_on_head()==[]`;
  прочие Q17-проверки не ослаблены (в коде Q17 остальные сравнения строгие `!=`).

**Дополнение тестера:** в `tests/test_L02_02a.py` в белый список `test_l02_02a_05_boundaries_and_q17_alias`
добавлен ровно `reports/tester-L02-02a.md` — иначе обязательный отчёт тестера сам нарушал бы граничный
тест после коммита (ранее в allowed были только `reports/coder-L02-02a.md` и `reports/orchestrator-*`).
Это не ослабление production-проверок; тест после добавления отчёта проходит.

## 1. Команды, rc и время

Окружение: `C:\Users\Ivano\Desktop\Hypothesis-Testing-Course\.venv-tests\Scripts\python.exe`;
`TEMP=TMP=TMPDIR=<worktree>/site_out/L02-02a-tester/tmp`. Время фактическое; в скобках — pytest.
Логи: `site_out/L02-02a-tester/logs/`.

| Команда | rc | Факт |
|---|---:|---|
| `pytest tests/test_L02_02a.py tests/test_L02_01a.py … tests/test_L02_01h.py -q` | 0 | **46 passed**; 37.94 с (38.71 с wall) |
| `pytest tests/test_P1_04_lecture.py tests/test_P1_05_lecture.py tests/test_P1_05_teacher.py tests/test_P1_07_lecture.py tests/test_P1_07_teacher.py tests/test_P1_09_tools.py -q` | 1 | **35 passed, 1 failed**: `test_P1_07_teacher.py::test_i2_refs_table_and_headings_exist_and_unique_in_lecture`; 17.37 с |
| `pytest tests/test_Q17.py -q` | 1 | **14 passed, 3 failed**, 1 warning: `test_inv_1_saved_stdout_equals_fresh_run_and_source_is_b12a`, `test_inv_4_b12a_green_and_detector_red_on_base`, `test_r2_inv_4_q08_slow_06_green_and_detector_red`; 135.86 с |
| `pytest tests/test_Q17.py -q -k cells_on_head_equal_q17_rev` | 0 | **1 passed, 16 deselected**; 8.94 с |
| `pytest tests/test_AI_core_untouched.py -q --basetemp=\\?\...\bai` (`GIT_CONFIG core.longpaths=true`) | 1 | **16 passed, 1 failed** (`test_inv_1_core_bytes_equal_base`: 03/06/07 vs PIN); 4.83 с |
| `pytest tests/test_P1_06.py -q -m "not slow and not aggregator"` | 1 | **12 passed, 4 failed**, 18 deselected: `test_p106_cells_registry`, `test_p106_reading_model_identical`, `test_p106_p105_refs`, `test_p106_practices_untouched`; 11.09 с |
| `pytest tests/test_ENV06.py tests/test_ENV40.py -q` | 1 | **23 passed, 1 failed**: ENV06 `test_ENV22_solution_head`; 47.69 с |
| `python site/build_site.py` | 0 | 24 занятия, 503 слайда; l02 128/30; 4.25 с |
| `python env/build.py --check` | 0 | «Итог: 24 из 24 ok»; 0.84 с |
| `headless_audit.py` | 0 | см. §0; 3.11 с |
| `test_L02_02a_05_boundaries_and_q17_alias` после добавления отчёта и правки allowed | 0 | 1 passed (повторный точечный прогон) |

## 2. Инварианты

### INV-L02-02A-01 — точные source и отсутствие TECH-записей: подтверждён
Тест: `test_l02_02a_01_exact_sources_of_tech_cells` (`tests/test_L02_02a.py:99–121`). Лог: `L02_02a_all.log`; независимая сверка с `b9eccc08`.

```python
expected = _expected_tech_sources()
for i in TECH:
    assert c['cell_type'] == 'code' and _src(c) == expected[i]
    assert c.get('outputs') == base['cells'][i].get('outputs')
    assert (c.get('metadata') or {}) == (base['cells'][i].get('metadata') or {})
for bad in ('ADR', 'ENV-43', 'VIS-24', 'VIS-22', 'SEED_B12A_02', '@title'):
    assert bad not in _src(c)
for i in TECH: compile(_src(nb['cells'][i]), f'cell-{i}', 'exec')
```

`expected` строится из base-строк с удалением ровно указанных комментариев/строк и заменой `print(subtitle)`/
`SEED_TASK`: [1] строка 1 → `SEED = 2026`; [35] удалена l76 ENV-43/ADR 0041; [66] l112 → `print(subtitle)`;
[76] удалены l103–104 VIS-24; [84] l105 → `print(subtitle)`; [92] l142 → `print(subtitle)`, удалена l144
VIS-22; [112] удалена l14 ENV-43; [125] l24–25 → `SEED_TASK = 1202` и `default_rng(SEED_TASK)`.
Смысловые комментарии [35]/[112] сохранены; `@title` в [98] не входит в TECH и не менялся; все 8
ячеек компилируются; outputs/metadata/execution_count [112]/[125] равны базе.

### INV-L02-02A-02 — структура/неизменность остального: подтверждён
Тест: `test_l02_02a_02_structure_unchanged` (`tests/test_L02_02a.py:126–155`). Лог: `L02_02a_all.log`.

```python
assert len(cells) == len(bcells) == 128
changed = [i for i, (a, b) in enumerate(zip(bcells, cells)) if _src(a) != _src(b)]
assert changed == [1, 35, 66, 76, 84, 92, 112, 125]
assert len([c for c in cells if c['cell_type'] == 'code']) == 23
assert [i for i, c in enumerate(cells) if c['cell_type'] == 'code' and 'interact(' in _src(c)] == [42, 48]
```

Независимая сверка с `b9eccc08`: изменён source ровно у TECH8; outputs/metadata/id/type/execution_count
всех 128 равны; 23 code, 2 интерактива [42]/[48] с widget-view outputs; [17]/[31]/[32]/[18]/[22]/[42]/
[48]/[98] (`tags=["hide-input"]`)/[33]/[34]/[36]/[41]/[43]/[68]/[47]/[49]/[94]–[97]/[99] source равны
базе; 6 ATX-якорей `refs.toml` единственны; [33] ATX «Матрица ошибок (Confusion matrix), ошибки 1 и 2
рода»; 105 markdown + 23 code; `env/frames/l02` нет. c34/c40 не удалялись и не менялись (по §3/решению
ведущего c40 будет удалён только в L02-02e).

### INV-L02-02A-03 — реестры/numcheck: подтверждён
Тест: `test_l02_02a_03_registries_and_numcheck` (`tests/test_L02_02a.py:160–233`). Логи: `L02_02a_all.log`; независимый `headless_audit.py`/`numcheck`.

```python
assert (rec['source_sha256'] != old['source_sha256']) == (i in TECH)
assert l02['changed'] == sorted(set(old_l02['changed']) | set(TECH)) and len(l02['changed']) == 75
assert actual == pr['numcheck_before']['02'] == old_pr['numcheck_before']['02'] and len(actual) == 12
```

l0201 — 128 cells; meta/id/type/metadata sha без изменений; source sha изменились ровно у TECH8;
`l0201_problems(nb)==[]`; мутации source TECH+[17,31,32], metadata ячейки/ноутбука, удаление ячейки →
non-empty; AI-core принимает `l0201` (16 passed/1 baseline fail). p106 l02: changed 75 (old 73 + 1,125;
35/66/76/84/92/112 уже были changed), sha всех 128 фактические, before/id/type стабильны; counts/totals
128/45/173, 1282/343, 1753/503, l02 128/30; `visible_sha256` = sha256(source+`\0`) по l02.json и
изменился; `slides_sha256` не изменился и совпал с фактическим sha канонизированных slides; numcheck
фактический — 12 ключей, совпадает с d/e/f/g/h-состоянием; значения не менялись; комментарии/переименование
seed не добавили markdown-чисел.

### INV-L02-02A-04 — build/headless: подтверждён
Тест: `test_l02_02a_04_build_and_headless` (`tests/test_L02_02a.py:238–292`). Логи: `build_site.log`, `env_check.log`, `headless_audit.log`.

```python
assert 'slides 503' in built_site.proc.stdout
assert len(d['cells']) == 128 and len(d['slides']) == 30 and not any('frames' in c for c in d['cells'])
assert got['codeBlocks'] == 21 and got['katex'] == 35
assert {x['id'] for x in got['overflow']} == {'cell-32'}
assert got['tables'] == 5 and got['pan'] == 0 and got['ranges'] == 0 and got['interactive'] == 2
```

Build 24/503, env-check 24/24. Headless (integration worktree, `site_build`): `.cell` 125 (3 пустых md
опущены; JSON 128), 14 боксов точного порядка, у всех label и 1 `<p>`, 21 code-block, 35 katex, overflow
только `cell-32`, 5 таблиц, 2 `.cell-interactive` [42]/[48], frames/ranges=0, kernel-URL=[], ошибок
загрузки нет. В `details.code-block` TECH8 раскрываются; в их тексте нет `ADR 0036`, `ADR 0041`,
`ENV-43`, `VIS-24`, `VIS-22`, `SEED_B12A_02`, есть `SEED_TASK`, `SEED = 2026`, смысловой комментарий
[35], `# z-статистика A/A-теста` [112]. `img112` фактически = **1**, `img108`/`img111` >=1.

### INV-L02-02A-05 — границы/Q17 alias: подтверждён
Тест: `test_l02_02a_05_boundaries_and_q17_alias` (`tests/test_L02_02a.py:297–322`; после дополнения тестера
в allowed добавлен `reports/tester-L02-02a.md`). Логи: `L02_02a_all.log`, `Q17_full.log`, `Q17_target.log`.

```python
assert set(q17.HEAD_ALIASES) == {(q17.LEC02, q17.TASK)}
assert q17.HEAD_ALIASES[(q17.LEC02, q17.TASK)] == (('SEED_B12A_02', 'SEED_TASK'),)
assert q17._alias_source(task, q17.LEC02, q17.TASK) != task
assert q17._alias_source(task, q17.LEC02, 'c34') is task
assert q17._q17_cells_differ_on_head() == []
```

Дифф `b9eccc08..b3cf7076` — ровно разрешённые пути: lecture 02, `tests/l0201_registry.json`,
`tests/p106_registry.json`, `tests/test_ENV01.py`, `tests/test_L02_01a…h.py`, `tests/test_L02_02a.py`,
`tests/test_Q17.py`, `reports/coder-L02-02a.md`. `env/*`, `practice-kit/*`, `assets/*`, `figures/*`,
`README`, `docs`, `test_P1_05_lecture.py`, `test_P1_07_lecture.py`, `test_AI_core_untouched.py` не менялись.
Q17 alias узкий (только `(LEC02,TASK)`, только замена `SEED_B12A_02`→`SEED_TASK` в `_q17_cells_differ_on_head`);
исторические чтения/`Q17_REV` не менялись; target `test_q17_cells_on_head_equal_q17_rev` — 1 passed.

## 3. Baseline vs new

| Набор | HEAD `b3cf7076` | Baseline `b9eccc08` | Вывод |
|---|---|---|---|
| L02_02a + L02_01a–h | **46 passed** | — | зелёный |
| P1 guards (6 файлов) | 35 passed, 1 failed `P1_07_teacher::test_i2_refs_table…` | 15 passed, 1 failed тот же тест | baseline PF-00 refs; не L02 |
| AI-core (с `core.longpaths=true`) | **16 passed, 1 failed** `test_inv_1_core_bytes_equal_base` | 16 passed, 1 failed тот же | baseline main (03/06/07 vs PIN); не L02 |
| AI-core без `core.longpaths` (ранее) | — | 12 passed, 5 failed: 4 `RuntimeError: git show … Filename too long` + тот же 1 | среда длинного пути; не 5 смысловых регрессий |
| P1_06 fast | **12 passed, 4 failed**: cells_registry 03, reading_model l03, p106_p105_refs, practices_untouched | 12 passed, 4 failed те же | baseline main b9eccc08; не L02 |
| Q17 full | **14 passed, 3 failed**: inv_1 saved stdout/fresh, inv_4 B12a/detector, r2 inv_4 Q08/06 | 13 passed, 4 failed: те же три + `test_inv_7_boundaries` (subprocess, длинный путь baseline worktree) | current failure set ⊆ baseline; target Q17 alias зелёный |
| ENV06+ENV40 | 23 passed, 1 failed `ENV06::test_ENV22_solution_head` | ENV06 12 passed, 1 failed тот же | baseline main; не L02 |
| build/env-check | rc0 (24/503; 24/24 ok) | — | зелёный |

Все падения на HEAD воспроизведены на baseline `b9eccc08` (или содержатся в его failure set); новых
L02-падений нет. Отдельно проверено, что `[112]` outputs побайтно равны базе (stdout + 1 PNG).

## 4. Замечания / открытые вопросы оркестратору

1. **PNG [112]:** спека §4.6 (строка 269) говорит «[112] stdout/2 PNG», но фактическая база `b9eccc08`
   и HEAD содержат **1 PNG** + stdout; outputs не менялись. Замечание кодера верное; production не
   правился, тест сверяет equality outputs и наличие PNG. Оркестратору учесть неточность текста спеки
   (это не дефект слоя).
2. **Q17 baseline:** на `b9eccc08` в длинном worktree получено 13 passed/4 failed (дополнительный
   `test_inv_7_boundaries` — `subprocess.CalledProcessError` из-за длины пути/worktree), на HEAD — 14/3;
   три смысловых Q17-падения совпадают, target `cells_on_head_equal_q17_rev` зелёный. Алиас узкий и
   не ослабляет прочие сравнения; `test_Q17.py` не расширялся вне разрешённого.
3. **Дополнение тестера:** в `tests/test_L02_02a.py` добавлен `reports/tester-L02-02a.md` в allowed
   `test_l02_02a_05`; без этого обязательный отчёт тестера сам нарушал бы граничный тест. Это
   единственная правка теста тестером (без ослабления проверок); production/реестры не менялись.
4. **main ушёл:** на момент проверки main HTC = `72ca823a` (PF-2-1/P2-01, practice-kit/P2 specs/tests),
   тогда как база и worktree проверены от `b9eccc08`; `main` не предок ветки. Эти коммиты не трогают
   лекцию 02/`l02`-реестры/`tests/test_L02*` (только practice-kit/kit, specs P2/PF, test_PF_2_tools,
   reports/coder-PF-2-1), но перед вливанием L02-02a нужен перенос/повтор проверок; возможны пересечения
   в docs/backlog при последующих слоях.
5. **Ограничения:** slow-прогоны не запускались; Lectoria/Teacher/student не проверялись и не
   синхронизировались (это L02-02z); push не выполнялся. Чужие `IMPROVEMENT-BACKLOG.md` (M),
   `specs/L02-02*.md` (untracked) не коммитятся.
6. **Рекомендация:** по L02-02a — принять (все INV подтверждены; новых падений нет); окончательное
   решение и вопрос переноса на актуальный main — за оркестратором GLM 5.4.
