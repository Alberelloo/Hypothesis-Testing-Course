# L02-02a — отчёт кодера

**Спека:** `specs/L02-02a.md` v1.1 · **Родитель:** `specs/L02-02.md` v1.1 · **База:** `main b9eccc08`, ветка `l02-02`, worktree `.course-tools/work/l02-02`.
Только HTC; main/Teacher/student/Lectoria не менялись (синхронизация/merge — в L02-02z). Push не выполнялся.

## Что сделано

- **Ноутбук 02 — 128 ячеек, изменён source ровно у 8 code-ячеек** [1], [35] `6Ef-yx3Tjbls`, [66] `iGIwYXzdEJtL`,
  [76] `JNAjYPDtFpqr`, [84] `wSztvHafQ2z0`, [92] `Cqjv9hNrZXpa`, [112] `c100`, [125] `b12a-02-task`:
  - [1] `SEED = 2026` — удалён технический комментарий про константу курса/ADR 0036 D5;
  - [35] удалена строка `# ENV-43: … (ADR 0041)`; смысловой комментарий «при верной H0 доля отвержений = α» сохранён;
  - [66] `print(subtitle)` без inline `# ENV-43: …`;
  - [76] удалены обе строки `# VIS-24: …` (кегли/легенды);
  - [84] `print(subtitle)` без inline `# ENV-43: …`;
  - [92] `print(subtitle)` без inline ENV-43; удалена строка `# VIS-22: …`;
  - [112] удалена строка `# ENV-43: те же доли текстом…`; outputs (stdout + PNG) не менялись;
  - [125] `SEED_B12A_02` → `SEED_TASK` в двух строках (`SEED_TASK = 1202`, `default_rng(SEED_TASK)`); outputs не менялись.
  - Все остальные 120 ячеек (source/metadata/outputs/execution_count) не менялись; 23 code, 2 интерактива [42]/[48] (c34/c40), 128 cells, 30 slides, 14 боксов, 21 code-block, 35 katex, 5 таблиц, overflow только cell-32 — без изменений. **1.4 — аудит без изменений:** обе интерактивности c34/c40 сохранены; c40 будет удалён только в L02-02e по 5.9.
- **`tests/l0201_registry.json`** — 128 cells; source_sha изменились ровно у TECH8; metadata_sha/notebook_meta/id/type не менялись; `ported_outputs={}`; `l0201_problems(nb)==[]`.
- **`tests/p106_registry.json` (l02)** — `changed = old_changed | TECH8` = **75 позиций** (новые только 1 и 125; 35/66/76/84/92/112 уже были changed ранее); sha всех 128 фактические; counts 128/45/173, totals 1282/343, total_visible 1753, total_slides 503, l02 visible 128/slides 30 не менялись; visible_sha `d0a6315c…` пересчитан; slides_sha `bfdcd26e…` не изменился (проверено фактически); `numcheck_before["02"]` — фактический пересчёт, **12 ключей**, совпадает с прежним/фактическим.
- **`tests/test_L02_01a…h.py`** адаптированы кумулятивно: введён `TECH_CELLS = {1,35,66,76,84,92,112,125}`; structure допускает `changed` = свои markdown-ячейки ∪ TECH8 (для h — точное `set(CHANGED)|TECH_CELLS`); TECH — code, metadata/outputs/execution_count равны базе; source sha-условия учитывают TECH8; `MAIN_HTC='b9eccc08'` для граничных проверок; из source-unchanged списков e/f/h убраны TECH-ячейки; a: `refs02 >= 6` (в актуальном main PF-00 добавил новые refs); прочие TARGETS/негативы/protected/якоря/таблицы сохранены.
- **`tests/test_Q17.py`** — узкий alias: `HEAD_ALIASES = {(LEC02, TASK): (("SEED_B12A_02","SEED_TASK"),)}` и `_alias_source(cell,path,cid)`, применяемый в `_q17_cells_differ_on_head` к обеим сторонам сравнения; для прочих ячеек возвращается исходный cell (строгое `==`); `Q17_REV`/исторические чтения не менялись. Цель Q17 `cells_differ_on_head()==[]` достигнута.
- **`tests/test_ENV01.py`** — добавлены узкие разрешения `specs/L02-02.*.md`, `tests/test_L02_02.*.py`, `reports/.*L02-02.*.md`, `reports/cycles/L02-02.*.json`; литерал ALLOWED_RX не менялся.
- **Новый `tests/test_L02_02a.py`** — INV-L02-02A-01…05 (точные source 8 ячеек, структура/неизменность, реестры/numcheck, build/headless, границы и Q17 alias).
- `env/*`, `practice-kit/*`, `figures/*`, `assets/*`, README, ADR, другие лекции, `test_P1_05/07`, AI-core код не менялись.

## Команды и фактические результаты

Все прогоны — с `TEMP/TMP/TMPDIR` внутри `site_out/L02-02a/tmp`; AI-core — короткий subst-basetemp + `core.longpaths`.

| Команда | rc | Результат |
|---|---:|---|
| `python site/build_site.py` | 0 | 24 занятия, 503 слайда; l02 — 128 ячеек, 30 слайдов |
| `python env/build.py --check` | 0 | «Итог: 24 из 24 ok» |
| `pytest tests/test_L02_02a.py tests/test_L02_01a…h.py -q` | 0 | **46 passed** (31.99 с) |
| `pytest tests/test_Q17.py -q` | 1 | 14 passed, 3 failed (baseline subprocess/encoding; `test_q17_cells_on_head_equal_q17_rev` — зелёный; `test_inv_1…` воспроизведён на main b9eccc08) |
| `pytest tests/test_P1_04_lecture.py tests/test_P1_05_lecture.py tests/test_P1_05_teacher.py tests/test_P1_07_lecture.py tests/test_P1_07_teacher.py tests/test_P1_09_tools.py -q` | 1 | 35 passed, 1 failed (`P1_07_teacher::test_i2_refs_table…` — preexisting на main b9eccc08; PF-00 добавил refs) |
| `pytest tests/test_AI_core_untouched.py -q --basetemp=…` (core.longpaths) | 1 | **16 passed, 1 failed** (`test_inv_1_core_bytes_equal_base` — baseline main; новых падений нет) |
| `pytest tests/test_ENV06.py tests/test_ENV40.py -q` | 1 | 23 passed, 1 failed (`ENV06::test_ENV22_solution_head` — preexisting на main) |
| `pytest tests/test_P1_06.py -q -m "not slow and not aggregator"` | 1 | 12 passed, 4 failed (baseline main b9eccc08: cells_registry 03, reading_model l03, p106_p105_refs, practices_untouched — воспроизведены на main без L02-02a) |

## Замечания

- В `[112]` фактически **1 PNG** + stdout (не 2 PNG, как формулирует §4.6 спеки); outputs [112] побайтно равны базе, слой их не менял; тест проверяет `outputs`-равенство и наличие PNG.
- Фактический `main b9eccc08` содержит чужие изменения PF-00/PF-PLAN/P2-01 после L02-01z; QA-контуры P1_07_teacher/P1_06/AI-core/Q17/ENV06 на нём имеют указанные baseline-падения, воспроизведённые до правок L02-02a и не связанные с TECH8.
- Headless `read.html#l02`: `.cell`=125, 14 боксов (19,23,40,44,49,59,67,77,85,88,93,99,103,114), label+1 `<p>` у всех, 21 code-block, 35 katex, overflow только cell-32, 5 таблиц, 2 `.cell-interactive`, widget-view outputs [42]/[48] на месте, frames/ranges=0, kernel-URL=0; в раскрытом коде TECH-ячеек нет ADR/ENV-43/VIS-24/VIS-22/SEED_B12A_02, есть SEED_TASK; [108]/[112] изображения и [111] изображение на месте.
- Синхронизация и merge — в L02-02z; слой не влит в main.
