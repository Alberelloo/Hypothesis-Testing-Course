# L02-02b — отчёт кодера

**Спека:** `specs/L02-02b.md` v1.1 · **База:** `b74d5489` (принятый a), ветка `l02-02`, worktree `.course-tools/work/l02-02`.
Только HTC; main/Teacher/student/Lectoria не менялись (синхронизация/merge — в L02-02z). Push не выполнялся.

## Что сделано

- **[17] `PsZii5EdGQID`** — source заменён целиком на точный текст §2.1 (72 строки, sha256 **`e1b8f21fbbd566886eec74eff9edc35dd0c06f32943a7bd67ac0af41371a1de3`**): первая строка `**Три типа тестов по цели:**` (не ATX), три `####` в порядке Superiority → Non-inferiority → Equivalence; удалены дублирующая нумерованная строка NI и весь блок Futility (Цель/формула/примеры) до `___`; формулы и примеры трёх типов сохранены; `#### Non-inferiority Tests (тест не меньшей эффективности)` — ровно один ATX (ref `ni-test`); metadata `{'id':'PsZii5EdGQID'}`, outputs `[]` (ключа outputs у markdown нет — как в базе). В [17] нет `Futility`/`бесперспективность`/`\Delta_{min}`/`2. **Non-inferiority`.
- **[68] `b15-session-break`** удалена целиком: 128→**127 cells**, 30→**29 slides**, 23 code, 2 интерактива ([42] c34, [48] c40), 21 `details.code-block`, 35→**34** `.katex-display`, 5 таблиц, overflow только `cell-32`, 14 боксов с новыми id `cell-19,23,40,44,49,59,67,76,84,87,92,98,102,113`, DOM `.cell`=**124**; survivor ids/порядок сохранены; код/выводы/PNG/metadata/execution_count всех survivor равны базе (TECH8 из a сохранены: новые индексы `{1,35,66,75,83,91,111,124}`). c34/c40, [18]/[22], [31]/[32], [33], [98]→[97] `hide-input` не менялись.
- **`tests/l0201_registry.json`** — 127 cells; source sha фактические; изменён относительно a только [17] (`e1b8…`); metadata sha/notebook_meta без изменений; `ported_outputs={}`.
- **`tests/p106_registry.json`** — l02: `changed` = remap старого 75 = **75 позиций**; `after_cells=127`, `only_removed=46`, `before_cells=173`; `ids_after` 127; `cells` 127 (id/type/sha фактические, before_sha по id из 06d750a3, changed true у 75); reading totals 1752/502, l02 visible 127/slides 29; visible_sha `4225810d…` пересчитан, slides_sha `ce4115b4…` фактический; `numcheck_before["02"]` — фактический пересчёт: **11 ключей** (удалён `PsZii5EdGQID` [`75`]), остальные 11 значений без изменений.
- **`tests/test_L02_01a…h.py`** — адаптированы кумулятивно: структура/id-alignment 127 vs base 128 по survivor-id, ожидается удалённая ровно `b15-session-break`; source изменён у своих CHANGED ∪ TECH8(новые) ∪ {17} в пределах общего слоя L02; protected `(31,32)` (17 проверяется как новый target/SHA), [42]/[48] outputs сохранены, [97] tags; реестровые проверки — 127/actual/75/11 ключей; headless — 124 DOM/29 slides/34 katex/новые боксы/21 code-block/5 таблиц/2 интерактива/overflow cell-32/TOC 34/новый [17]/нет Futility и «Конец первой пары»; content f/g/h — по старым id/индексам через align helper; TARGETS/негативы/якоря/таблицы сохранены.
- **`tests/test_L02_02a.py`** — переписаны INV-01…05 под b: TECH_CELLS в новых индексах/через base a, 127 cells, 29 slides, новый [17] — закономерное изменение b, numcheck 11, 14 боксов новых id, 34 katex, TOC; c34/c40 оба, [68] отсутствует, все запреты a сохранены.
- **Новый `tests/test_L02_02b.py`** — INV-L02-02B-01…05 (target [17], структура/защищённые, реестры/numcheck, build/headless/TOC, границы).
- **`tests/test_P1_05_lecture.py`** — i3: 127 vs 128, survivor id-alignment без b15; [17]/[32] non-source ключи равны базе; [31]/[32] SHA не менялись.
- **`tests/test_P1_07_lecture.py`** — заголовки [17] = три `####` S→NI→E; NI-ATX один; нет дубля Futility; [17] первая строка не ATX; всего `####` в [32]+[17] = 8; `only_cells`: 127 vs 128, survivor id-alignment, [17]/[32] non-source ключи равны базе; [32] и `HEADINGS` не менялись.
- **`tests/test_AI_core_untouched.py`** — только `P107_CELLS[("02","PsZii5EdGQID")]` → `e1b8f21f…a1de3`; `("02","l02-delta-method")` оставлен `9553a1f7…d284ae`; `P107_BASE`/ключи/правила не менялись.
- **`tests/test_ENV01.py`** — узкие regex L02-02 уже покрывают b (`specs/L02-02.*\.md`, `tests/test_L02_02.*\.py`, `reports/.*L02-02.*\.md`); дополнительных расширений не потребовалось.
- env/practice-kit/assets/README/ADR/refs.toml/другие лекции не менялись.

## Проверки (фактические)

Все прогоны — TEMP/TMP/TMPDIR внутри `site_out/L02-02b/tmp`; AI-core — короткий subst-basetemp + `core.longpaths`.

| Команда | rc | Результат |
|---|---:|---|
| `python site/build_site.py` | 0 | `env: lessons 24, slides 502`; l02.json 127 cells/29 slides |
| `python env/build.py --check` | 0 | «Итог: 24 из 24 ok» |
| `pytest L02_02b + L02_02a + L02_01a…h -q` | см. итоговый лог | ориентир 51 passed |
| pytest P1_04/05/07_lecture -q | 0 | **11 passed** (0.67 с); L02+P1_04/05/07_lecture = 62 |
| P1-стражи P1_04_lecture, P1_05_lecture, P1_05_teacher, P1_07_lecture, P1_07_teacher, P1_09_tools | 1 | **35 passed, 1 failed** (P1_07_teacher::test_i2_refs_table… — preexisting на main b9eccc08; 17.34 с) |
| pytest test_AI_core_untouched.py --basetemp=… (core.longpaths) | 1 | **16 passed, 1 failed** (test_inv_1_core_bytes_equal_base — baseline main; 5.82 с) |
| pytest test_ENV06 test_ENV40 -q | 1 | 23 passed, 1 failed (ENV06::test_ENV22_solution_head — baseline main; 47.60 с) |
| pytest test_P1_06 -q -m "not slow and not aggregator" | 1 | 12 passed, 4 failed (baseline main b9eccc08: cells_registry 03, reading_model l03, p106_p105_refs, practices_untouched; 9.70 с) |
| pytest test_Q17 test_B12a test_Q09 test_B15a -q | 1 | 207 passed, 14 failed (baseline subprocess/encoding; Q17 alias target test_q17_cells_on_head_equal_q17_rev зелёный; 147.98 с) |
| ENV01 | см. итоговый лог | только F7 `.github/workflows/publish_versions.yml` |

## Замечания

- [17] target sha и [17] в TOC: «Superiority Tests (тест на превосходство)»; NI-ATX ровно один; «Конец первой пары» удалён из тела и TOC; 6 refs-якорей (фактически 7 refs в актуальном main PF-00) уникальны.
- Синхронизация и merge — в L02-02z; слой не влит в main/Teacher/student.
