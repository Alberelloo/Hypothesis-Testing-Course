# L02-02b — отчёт тестера

**Спека:** `specs/L02-02b.md` v1.1 · **Родитель:** `specs/L02-02.md` v1.4 · **База слоя:** `b74d5489` (принятый a);
**ветка/worktree:** `l02-02`, `.course-tools/work/l02-02`; **проверяемый HEAD:** `55c0451b`
(основной коммит `4485ce8d`: `[17]` три типа тестов без дубля/Futility, удаление `[68]` «Конец первой
пары»; `55c0451b`: отчёт кодера). **Роль:** тестер-исполнитель; окончательный вердикт — за
оркестратором GLM 5.4.

## 0. Сводка

**Все INV-L02-02B-01…05 подтверждены; дефектов реализации не найдено.** Целевой контур
`test_L02_02b + test_L02_02a + test_L02_01a…h.py` — **51 passed**; `P1_04/05/07_lecture` — **11 passed**;
P1-стражи (6 файлов) — 35 passed, 1 failed (baseline `P1_07_teacher::test_i2_refs_table…`);
AI-core (с `core.longpaths`) — **16 passed, 1 failed** (`test_inv_1_core_bytes_equal_base`, baseline);
P1_06 fast — **12 passed, 4 failed** (baseline); ENV06+ENV40 — 23 passed, 1 failed
(`ENV06::test_ENV22_solution_head`, baseline); Q-группа `Q17+B12a+Q09+B15a` — **207 passed, 14 failed**
(baseline subprocess/encoding); ENV01E — только давний F7 workflow; `site/build_site.py` — rc 0
(**24 занятия, 502 слайда**); `env/build.py --check` — **24 из 24 ok**.

Независимо установлено:
- ноутбук 02 — **127 cells** (было 128), удалена ровно `b15-session-break` (`[68]` в базе); порядок и
  id остальных 127 сохранены; `source` изменён ровно у `[17]`; outputs/metadata/execution_count/id/type
  всех survivor совпадают с базой (с учётом сдвига индексов −1 после 68); 23 code, 104 markdown,
  2 `interact` [42]/[48] (c34/c40 сохранены), **29 slides**, 6 ATX/refs-якорей, 14 боксов, 21 code-block,
  34 `.katex-display`, 5 таблиц, overflow только `cell-32` (955/874), frames/ranges=0;
- `[17]` `PsZii5EdGQID`: source точно §2.1, sha256
  **`e1b8f21fbbd566886eec74eff9edc35dd0c06f32943a7bd67ac0af41371a1de3`**, 72 строки; первая строка
  `**Три типа тестов по цели:**` (не ATX); ровно три `####`: Superiority → Non-inferiority → Equivalence;
  `#### Non-inferiority Tests (тест не меньшей эффективности)` — ровно один ATX в ноутбуке (ref `ni-test`);
  дубль `2. **Non-inferiority…` и блок Futility (цель/формула `\Delta_{min}`/примеры) удалены;
  формулы/примеры трёх типов и финальная фраза «Вот визуализация, показывающая разницу…» сохранены;
  metadata `{'id':'PsZii5EdGQID'}`, outputs `[]`/нет — как в базе; [17] остаётся в слайде 4 (`n=4`) с
  [16,18,19];
- `[68]` удалена целиком; `b15-session-break`, «Конец первой пары», «Вторая пара начинается», «Run before»,
  «Run All Above», «Две пары» в ноутбуке и body/TOC отсутствуют; TOC — **34 входа**, содержит
  «Superiority Tests (тест на превосходство)», не содержит NI-заголовок и «Конец первой пары»;
- защищённые [31]/[32] и [18]/[22] source/outputs равны базе; sha [31] `3ef0b6bf…23c0ba7`,
  [32] `9553a1f7…dd284ae` не менялись; [33]/[42]/[48]/[97] (`tags=["hide-input"]`)/[98]→[97] и outputs
  сохранены; survivor code/outputs/PNG/metadata/execution_count без изменений; TECH8 из a сохранены в
  новых индексах `{1,35,66,75,83,91,111,124}`;
- `tests/l0201_registry.json` — **127 cells**, id/type/order соответствуют survivor-ids, source sha
  фактические (изменён только [17] vs a), metadata sha/notebook_meta без изменений, `ported_outputs={}`,
  `l0201_problems(nb)==[]`; мутации source/metadata/удаления ячейки ловятся;
- `tests/p106_registry.json` l02: `changed` = remap старого 75 (i<68 — i, иначе i−1) = **75 позиций**;
  `after_cells=127`, `only_removed=46`, `before_cells=173`, slideshow_before 64/after 0/nononly 19/vis_ids
  сохранены; `cells`/`ids_after` 127, `b15-session-break` отсутствует; sha всех 127 фактические; before/
  id/type по survivor; totals **1752 visible / 502 slides**, l02 **127/29**, `reading.all.l02 == lectures.l02`;
  `visible_sha256 = 4225810dd9b17cd1e172f9904925f1e399ad4e056dfdeaaa41aced71a6befec0` совпал;
  `slides_sha256 = ce4115b4fda1ed03d92dfa5589b1747d9d84f3ad3ccfeefb5c1872ffc6e96821` совпал;
- `numcheck_before["02"]` — **11 ключей** (удалён `PsZii5EdGQID` [`75`]); остальные 11 и значения
  совпадают с базой; фактический пересчёт == registry; ключи: `HXdp-KImUzvw`, `b12a-02-check`,
  `b12a-02-task-md`, `c6`, `gM_Ap0KwRdda`, `j0OXltWf48J`, `l02-delta-method`, `l02-sources`,
  `oXITCJx9DuiD`, `v3-02-mw`, `v3-02-ztest`;
- build/env зелёные; `l02.json` 127 cells/29 slides, frames=0; независимый headless (см. §2/§4).

**Дополнение тестера:** в `tests/test_L02_02b.py` в `allowed` теста `test_l02_02b_05_boundaries_and_reports`
добавлен ровно `reports/tester-L02-02b.md` — иначе обязательный отчёт тестера после коммита сам нарушал
бы граничный тест (`git diff --name-only BASE_B` включает его, а в allowed были только
`reports/coder-L02-02b.md` и др.). Ослабления production-проверок нет; после добавления отчёта тест
`test_l02_02b_05` проходит.

## 1. Команды, rc и время

Окружение: `C:\Users\Ivano\Desktop\Hypothesis-Testing-Course\.venv-tests\Scripts\python.exe`;
`TEMP=TMP=TMPDIR=<worktree>/site_out/L02-02b-tester/tmp`; AI-core — короткий basetemp + `core.longpaths`.
Логи: `site_out/L02-02b-tester/logs/`.

| Команда | rc | Факт |
|---|---:|---|
| `pytest tests/test_L02_02b.py tests/test_L02_02a.py tests/test_L02_01a.py … tests/test_L02_01h.py -q` | 0 | **51 passed**; 41.54 с (42.33 с wall) |
| `pytest tests/test_P1_04_lecture.py tests/test_P1_05_lecture.py tests/test_P1_07_lecture.py -q` | 0 | **11 passed**; 0.40 с |
| `pytest P1_04_lecture P1_05_lecture P1_05_teacher P1_07_lecture P1_07_teacher P1_09_tools -q` | 1 | **35 passed, 1 failed** `P1_07_teacher::test_i2_refs_table_and_headings_exist_and_unique_in_lecture`; 19.40 с |
| `pytest tests/test_AI_core_untouched.py -q --basetemp=\\?\...\bai` (`core.longpaths=true`) | 1 | **16 passed, 1 failed** `test_inv_1_core_bytes_equal_base` (03/06/07 vs PIN); 5.15 с |
| `pytest tests/test_P1_06.py -q -m "not slow and not aggregator"` | 1 | **12 passed, 4 failed**, 18 deselected: `test_p106_cells_registry`, `test_p106_reading_model_identical`, `test_p106_p105_refs`, `test_p106_practices_untouched`; 8.70 с |
| `pytest tests/test_ENV06.py tests/test_ENV40.py -q` | 1 | **23 passed, 1 failed** `ENV06::test_ENV22_solution_head`; 47.60 с |
| `pytest tests/test_Q17.py tests/test_B12a.py tests/test_Q09.py tests/test_B15a.py -q` | 1 | **207 passed, 14 failed**, 12 warnings; 154.48 с (см. §5) |
| `pytest tests/test_Q17.py -q -k cells_on_head_equal_q17_rev` | 0 | **1 passed, 16 deselected**; 5.71 с |
| `pytest tests/test_ENV01.py -q -k diff_within_whitelist` | 1 | 1 failed, 22 deselected: только `.github/workflows/publish_versions.yml` (F7); 0.68 с |
| `python site/build_site.py` | 0 | 24 занятия, **502 слайда**; l02 127/29; 6.29 с |
| `python env/build.py --check` | 0 | «Итог: 24 из 24 ok»; 0.94 с |
| `headless_audit.py` | 0 | см. §2/§4; 3.67 с |
| `structure_audit.py` | 0 | см. §2; сверил 127/128, [17], реестры/reading/numcheck |

## 2. Инварианты

### INV-L02-02B-01 — [17] точный target: подтверждён
Тест: `test_l02_02b_01_cell17_target` (`tests/test_L02_02b.py:62–80`). Лог: `L02_02b_all.log`; `structure_audit.log`.

```python
assert _cid(c) == 'PsZii5EdGQID' and c['cell_type'] == 'markdown'
assert (c.get('metadata') or {}) == {'id': 'PsZii5EdGQID'} and c.get('outputs', []) == []
assert _sha(s) == 'e1b8f21fbbd566886eec74eff9edc35dd0c06f32943a7bd67ac0af41371a1de3'
assert s.split('\n')[0] == '**Три типа тестов по цели:**' and not s.split('\n')[0].startswith('#')
assert _h4(s) == ['Superiority Tests (тест на превосходство)', 'Non-inferiority Tests (тест не меньшей эффективности)', 'Equivalence Tests (тест на эквивалентность)']
assert sum(1 for x in nb['cells'] for ln in _atx(_src(x)) if ln == 'Non-inferiority Tests (тест не меньшей эффективности)') == 1
```

Независимо: sha [17] = `e1b8f21f…a1de3`; первая строка не ATX; три `####` в точном порядке; NI-ATX один
в ноутбуке; `Futility`, `бесперспективность`, `\Delta_{min}`, `2. **Non-inferiority`, `1. **Superiority`,
`3. **Equivalence` в [17] отсутствуют; `**Формулировка:**`, формулы H0/H1 трёх типов и финальная фраза
сохранены; [17] — единственный изменённый source среди survivor.

### INV-L02-02B-02 — структура/защищённые/удаление [68]: подтверждён
Тест: `test_l02_02b_02_structure_and_protected` (`tests/test_L02_02b.py:85–127`). Логи: `L02_02b_all.log`, `structure_audit.log`.

```python
assert len(actual) == 127 and len(old) == 128
assert [_cid(c) for c in actual] == [_cid(c) for c in [c for c in old if _cid(c) != 'b15-session-break']]
assert not any(_cid(c) == 'b15-session-break' for c in actual)
# source изменён только [17]; outputs/metadata/exec/type/id survivor равны базе
assert [i for i, (b, c) in enumerate(zip(old_surv, actual)) if _src(b) != _src(c)] == [17]
```

Независимая сверка: 127 vs 128; удалён ровно `b15-session-break`; id/порядок survivor совпали; source
изменён только [17]; outputs/metadata/id/type/execution_count изменений нет; 23 code, 104 markdown,
`interact` [42]/[48]; TECH-new `{1,35,66,75,83,91,111,124}` source равен a; protected [31]/[32]/[18]/[22]
не менялись; [97] tags `["hide-input"]`; [33] ATX точный; `refs.toml` lecture 02 (7 refs в актуальном main
PF-00) — каждый заголовок ровно один; [42]/[48] widget-view outputs; [17] в слайде 4 (`n=4`, cells
[16,17,18,19]); `slide` без «Конец первой пары»; 29 slides.

### INV-L02-02B-03 — реестры/numcheck: подтверждён
Тест: `test_l02_02b_03_registries_and_numcheck` (`tests/test_L02_02b.py:132–201`). Логи: `L02_02b_all.log`, `structure_audit.log`.

```python
assert expected_changed == [1,2,4,5,...,121,124] and len(l02['changed']) == 75
assert l02['after_cells'] == 127 and l02['only_removed'] == 46 and l02['before_cells'] == 173
assert reg_len == 127 and 'b15-session-break' not in l02['ids_after']
expected_nc = {k: v for k, v in base_pr['numcheck_before']['02'].items() if k != 'PsZii5EdGQID'}
assert actual_nc == pr['numcheck_before']['02'] == expected_nc and len(actual_nc) == 11
```

l0201 — 127 cells; id/type/order по survivor; source sha все фактические, изменён только [17] относительно
a; metadata sha/notebook_meta без изменений; `ported_outputs={}`; `l0201_problems(nb)==[]`; мутации source
[1,17,31,32,35,66,75,83,91,111,124], metadata, notebook metadata, удаление ячейки → non-empty.
p106 l02: changed 75, равен remap; after 127/only 46/before 173; slideshow 64/0/19 и vis_ids сохранены;
cells/ids_after 127; each cell sha/тип/id/before_sha/changed соответствуют; totals 1752/502; l02 127/29;
`reading.all.l02 == reading.lectures.l02`; visible sha `4225810d…fec0` совпал с sha256(source+`\0`);
slides sha `ce4115b4…6821` совпал с канонизированным `l02.json`; numcheck 11 ключей (список §0), удалён
только `PsZii5EdGQID` (`75`), остальные значения без изменений; фактический пересчёт == registry.

### INV-L02-02B-04 — build/headless/TOC: подтверждён
Тест: `test_l02_02b_04_build_and_headless` (`tests/test_L02_02b.py:206–278`). Логи: `build_site.log`, `env_check.log`, `headless_audit.log`.

```python
assert 'slides 502' in built_site.proc.stdout
assert len(d['cells']) == 127 and len(d['slides']) == 29 and not any('frames' in c for c in d['cells'])
assert len(env40.toc_entries(d, None)) == 34
assert got['cells'] == 124 and got['codeBlocks'] == 21 and got['katex'] == 34
assert {x['id'] for x in got['overflow']} == {'cell-32'}
assert got['tables'] == 5 and got['pan'] == 0 and got['ranges'] == 0 and got['interactive'] == 2
```

Build 24/502, env-check 24/24. `l02.json`: 127 cells, 29 slides, frames=0. TOC через
`tests/test_ENV40.py::toc_entries(d,None)`: **34** входа, содержит «Superiority Tests (тест на
превосходство)», не содержит «Non-inferiority Tests…» и «Конец первой пары». Независимый headless
(viewport 1258×802, свежий профиль, `site_build/env`):
- `.cell` = **124** (3 пустых md опущены чтением; JSON 127 — норма);
- **14 walkthrough-боксов** ровно в порядке `cell-19, cell-23, cell-40, cell-44, cell-49, cell-59,
  cell-67, cell-76, cell-84, cell-87, cell-92, cell-98, cell-102, cell-113`; label «Что показывает
  вывод», у каждого 1 содержательный `<p>`;
- **21** `details.code-block`, **34** `.katex-display`, overflow **ровно `cell-32`** (955/874),
  **5** таблиц, `.frames-panel`=0, `input[type=range]`=0, `.cell-interactive`=2 ([42],[48]),
  widget-view `[1,1]`, kernel-URL=[], HTTP-ошибок кроме favicon 404 нет;
- [17] виден: innerText начинается «Три типа тестов по цели:», содержит три заголовка S/NI/E; в body
  отсутствуют `Futility`, `бесперспективность`, `2. **Non-inferiority`, «Конец первой пары», «Вторая
  пара начинается», «Run before», «Run All Above», `SEED_B12A_02`, `b15-session-break`; при этом
  видны «Подглядывание (peeking)», «Peeking (подглядывание)», `21.4%`, «Итоги», `SEED_TASK`;
- [98]→[97]: `details.code-block` раскрывается, исходник с `def plot_effects`; [108]→[107] — 2 `<img>`,
  [111]→[110] — GIF с src `notebooks/l02/assets/l02_peeking.gif`, alt «Анимация: в A/A-тестах доля
  ложных прокрасов растёт с каждым днём подглядывания», width `100%`; [112]→[111] — 1 `<img>`;
  [123]→[122] — 4 `<details>`; [126]→[125] — 1 `<details>` с summary «Разбор»; [42]/[48] outputs на месте.

### INV-L02-02B-05 — границы/отчёты: подтверждён
Тест: `test_l02_02b_05_boundaries_and_reports` (`tests/test_L02_02b.py:283–294`; после дополнения тестера
в allowed добавлен `reports/tester-L02-02b.md`). Лог: `L02_02b_all.log`; `structure_audit.log`.

Дифф `b74d5489..55c0451b` — ровно разрешённые пути: `lecture.ipynb` лекции 02, `tests/l0201_registry.json`,
`tests/p106_registry.json`, `tests/test_L02_01a…h.py`, `tests/test_L02_02a.py`, `tests/test_L02_02b.py`,
`tests/test_P1_05_lecture.py`, `tests/test_P1_07_lecture.py`, `tests/test_AI_core_untouched.py`,
`tests/test_ENV01.py` (если менялся — проверено, что фактически в списке `git diff --name-status` его нет),
`reports/coder-L02-02b.md`; `env/*`, `practice-kit/*`, `figures/*`, `assets/*`, `README.md`, `docs` не
менялись. `test_AI_core_untouched.py`: изменён только `P107_CELLS[('02','PsZii5EdGQID')]` → target sha;
`P107_BASE`/прочие ключи не менялись; AI-core принимает (16/1 baseline). `P1_05_lecture`/`P1_07_lecture`
адаптированы точечно под 127 cells/id-alignment и новые заголовки [17]/[32] (`[32]` и HEADINGS не
менялись); `P1_04_lecture` зелёный; 11 passed по lecture-стражам. TARGETS/негативы/protected/якоря/числа
не ослаблены (тесты L02 51 passed).

## 3. Математическая/смысловая сверка

Слой структурно-редакционный: меняется только [17] (три типа тестов по цели) и удаляется [68] (разделитель
«Конец первой пары»). Формулы трёх типов сохранены дословно: Superiority H0 μ_new−μ_ref≤δ / H1>δ;
Non-inferiority H0≤−δ / H1>−δ; Equivalence H0: разность≤−δ или ≥+δ / H1: −δ<разность<+δ (TOST, α не
делится пополам). Удалён Futility (`\Delta_{min}`), не относящийся к трём оставшимся типам; примеры
трёх типов и финальная фраза на месте. Пропажа одной display-формулы Futility объясняет 35→34 katex.
Удаление [68] не меняет учебное содержание и часы; код/выводы/PNG/GIF/интерактивы/защищённые ячейки не
тронуты. Замечаний к математике/смыслу нет.

## 4. Baseline vs new

| Набор | HEAD `55c0451b` | Baseline `b9eccc08` (detached, до слоя) | Вывод |
|---|---|---|---|
| L02_02b+02a+01a–h | **51 passed** | — | зелёный |
| P1_04/05/07_lecture | **11 passed** | — | зелёный |
| P1_04/05/05_teacher/07_lecture/07_teacher/09_tools | 35 passed, 1 failed `P1_07_teacher::test_i2_refs_table…` | 15 passed, 1 failed тот же (14.19 с при отдельном запуске) | baseline PF-00 refs; не L02 |
| AI-core (`core.longpaths=true`) | **16 passed, 1 failed** `test_inv_1_core_bytes_equal_base` | 16 passed, 1 failed тот же (6.33 с) | baseline 03/06/07 vs PIN; не L02 |
| P1_06 fast | **12 passed, 4 failed**: cells_registry, reading_model, p106_p105_refs, practices_untouched | 12 passed, 4 failed те же (14.98 с) | baseline main; не L02 |
| ENV06+ENV40 | 23 passed, 1 failed `ENV06::test_ENV22_solution_head` | 23 passed, 1 failed тот же (45.15 с) | baseline main; не L02 |
| Q-group `Q17+B12a+Q09+B15a` | **207 passed, 14 failed**: Q17 3 + B12a 11 | 204 passed, 17 failed в длинном worktree: те же 14 смысловых + Q17 `test_inv_7_boundaries`, Q09 `test_inv_1_no_break_cell_elsewhere`, B15a `test_inv_1_no_break_cell_in_other_notebooks` — все три `RuntimeError/subprocess` из-за `git show` длинного пути; без longpaths | новых падений нет; Q09/B15a на HEAD зелёные; 207/14 совпадает с baseline-сводкой main |
| Q17 target | 1 passed | — | узкий alias зелёный |
| ENV01E | 1 failed | — | только F7 `.github/workflows/publish_versions.yml` |

Все падения на HEAD воспроизведены на baseline либо входят в его failure set; L02-регрессий нет.

## 5. Замечания / открытые вопросы оркестратору

1. **Дополнение тестера:** в `tests/test_L02_02b.py` в `allowed` добавлен `reports/tester-L02-02b.md`
   (иначе обязательный отчёт тестера после коммита нарушал бы `test_l02_02b_05`). Единственная правка
   теста тестером; production/реестры не менялись; тест после добавления отчёта зелёный.
2. **main ушёл:** на момент проверки HTC main = **`3e6dafdc`** (PF-2-1/PF-2-2/P2-01: practice-kit
   kit/cases/skeletons/reviews, specs, tests PF; 52 файла), тогда как база/worktree — от `b74d5489`;
   `main` не предок ветки. В дельте `b9eccc08..main` нет файлов лекции 02, `tests/test_L02*`, `l0201/p106`,
   `test_Q17`, `test_AI_core_untouched`; но перед вливанием L02-02b нужен перенос и повтор затронутых
   проверок; возможны пересечения docs/backlog.
3. **Q-group baseline:** в нашем длинном baseline-worktree получено 204/17; 3 дополнительных падения —
   `git show` long-path (та же среда, что AI-core без `core.longpaths`), не смысловые. На HEAD 207/14,
   target Q17 зелёный; B12a/Q17/Q09/B15a прочие проверки не ослаблены; alias a остаётся узким.
4. **Ограничения:** slow-прогоны/fresh-ноутбук не запускались (spec b не требует); Lectoria/Teacher/
   student не проверялись и не синхронизировались — это L02-02z; push не выполнялся. `IMPROVEMENT-BACKLOG.md`
   (M), `specs/L02-02*.md` (untracked), `reports/orchestrator-L02-02a.md` (untracked) — чужие/оркестраторские,
   не коммитятся. `tests/test_ENV01.py` фактически не менялся в `4485ce8d` (в списке diff его нет).
5. **Рекомендация:** по L02-02b — принять (все INV подтверждены, новых падений нет); окончательное
   решение и вопрос переноса на актуальный main — за оркестратором GLM 5.4.
