# L02-02a — приёмка слоя оркестратором GLM 5.4

**Дата:** 2027-01-02 · **Спека:** `specs/L02-02a.md` v1.2 (требования не менялись; исправлена
неточность §4.6 по [112]) · **Родитель:** `specs/L02-02.md` v1.2 · **Основание:** правки заказчика
`правки лекция.txt` строка 2 / п. 1.1; решения ведущего по вопросам L02-02 (2027-01-02).
**База слоя:** `main b9eccc08`, ветка `l02-02`, worktree `.course-tools/work/l02-02`.
**Проверяемые коммиты:** `b3cf7076` (кодер), `b74d5489` (тестер: `reports/tester-L02-02a.md` +
правка allowed в `tests/test_L02_02a.py`). **Вердикт: ПРИНЯТО (PASS), слой L02-02a —
accepted/done.** L02-02 в целом in progress; main/Teacher/student/Lectoria не трогались;
перенос/merge — только в L02-02z. Коммитов оркестратора нет.

## 1. Что проверено самостоятельно

1. Прочитаны `reports/coder-L02-02a.md` и `reports/tester-L02-02a.md` (214 строк).
   `git show --stat b74d5489`: `reports/tester-L02-02a.md` (+214) и `tests/test_L02_02a.py`
   (1 строка: в allowed добавлен `reports/tester-L02-02a.md`); `git diff --name-status
   b74d5489^..b74d5489` — ровно эти два пути. Правка тестера признаётся законной: иначе
   обязательный отчёт тестера сам нарушал бы граничный тест; production-проверки не ослаблены.
2. Прочитан дифф `b9eccc08..b3cf7076`: 15 разрешённых путей — ноутбук, `reports/coder-L02-02a.md`,
   `tests/l0201_registry.json`, `tests/p106_registry.json`, `tests/test_ENV01.py`,
   `tests/test_L02_01a…h.py`, новый `tests/test_L02_02a.py`, `tests/test_Q17.py`; иных путей нет.
   `env/*`, `practice-kit/*`, `figures/*`, `assets/*`, README, docs, P1-05/P1-07, AI-core код не
   менялись.
3. Независимо пересчитано относительно `b9eccc08`: ноутбук 02 — 128 cells; source изменён ровно
   у `[1,35,66,76,84,92,112,125]` (8 code); **non-source изменений 0** (id/type/metadata/outputs/
   execution_count всех 128 равны базе). [1] `SEED = 2026` без комментария; [35] удалена строка
   ENV-43/ADR 0041, смысловой комментарий «при верной H0 доля отвержений = α» сохранён; [66]/[84]/
   [92] `print(subtitle)` без ENV-43; [76] удалены обе строки VIS-24; [92] удалена строка VIS-22;
   [112] удалена строка ENV-43, смысловые комментарии z-статистики/траектории сохранены; [125]
   `SEED_B12A_02`→`SEED_TASK` в двух строках, число 1202 и rng не изменены. Все 8 ячеек
   компилируются (тест `test_l02_02a_01`), запрещённые ADR/ENV/VIS/B12A в них отсутствуют.
4. **Замечание тестера о [112] подтверждено:** в базе `b9eccc08` и на HEAD outputs [112] — это
   **stream (stdout, 1325 симв.) + ровно 1 display_data с `image/png`**, не 2 PNG. `outputs [112]`
   побайтно равны базе; `outputs [125]` также равны базе. Это была неточность текста спеки §4.6,
   не дефект слоя; `specs/L02-02a.md` исправлена до **v1.2** (формулировка «stdout + 1 PNG»,
   требования не менялись). Production/выводы не правились.
5. Реестры (независимо): `tests/l0201_registry.json` — 128 cells; `source_sha256` изменились
   ровно у 8 TECH-ячеек; `metadata_sha256` — ни у одной; `notebook_meta` без изменений;
   `ported_outputs={}`. `tests/p106_registry.json` l02 — `changed` = **75** (`old 73 ∪ TECH8`;
   новые только `1` и `125`, т.к. 35/66/76/84/92/112 уже были changed); `after_cells=128`,
   `only_removed=45`, `before_cells=173`, totals 1753/503, l02 visible 128/slides 30; reading
   visible sha `d0a6315c…` пересчитан; slides sha `bfdcd26e…` не изменился; `numcheck_before["02"]`
   — **12 ключей**, фактические значения совпадают с базой/пересчётом (markdown не менялся;
   переименование seed и комментарии чисел не добавили).
6. Самостоятельно запущено:
   `pytest tests/test_L02_02a.py tests/test_L02_01a.py … tests/test_L02_01h.py -q`
   → **46 passed in 31.95s** (41 старых + 5 новых). Тестером зафиксированы: P1-стражи
   35 passed/1 failed (`P1_07_teacher::test_i2_refs_table…` — baseline PF-00 refs на main b9),
   Q17 full 14 passed/3 failed (baseline subprocess/encoding; целевой
   `test_q17_cells_on_head_equal_q17_rev` — 1 passed), AI-core с `core.longpaths` — 16 passed/
   1 failed (baseline `test_inv_1_core_bytes_equal_base`), AI-core без longpaths 12/5 (4 ошибки
   длины пути), P1_06 fast — 12 passed/4 failed (baseline main b9), ENV06+ENV40 — 23 passed/
   1 failed (`ENV22_solution_head` — baseline), build rc0 24/503, env-check 24/24. Новых
   L02-падений нет; все отличия от прежних ориентиров — движение main (PF-00/P2-01) и известные
   baseline, а не регрессия слоя.

## 2. INV-L02-02A-01…05 — подтверждение

| INV | Вердикт | Доказательство |
|---|---|---|
| **INV-L02-02A-01** точные source 8 code | **подтверждён** | `test_l02_02a_01_exact_sources_of_tech_cells`: 8 точных source по §2; все code; metadata/outputs/execution_count равны базе; нет ADR/ENV-43/VIS-22/VIS-24/SEED_B12A_02/@title; `SEED_TASK = 1202`/`default_rng(SEED_TASK)`; все компилируются; независимый пересчёт changed = TECH8. |
| **INV-L02-02A-02** структура/неизменность | **подтверждён** | `test_l02_02a_02_structure_unchanged`: 128 cells, 23 code, 2 `interact(` [42]/[48] c34/c40, 30 слайдов; changed ровно TECH8; outputs/metadata/id/type/execution_count всех 128 равны базе; protected [17]/[31]/[32]/[18]/[22]/[33]/[42]/[48]/[98]/[100]–[103]/[105]–[127] (кроме TECH) не менялись; 14 боксов, 21 codeBlock, 35 katex, 5 таблиц, overflow cell-32. |
| **INV-L02-02A-03** реестры/numcheck | **подтверждён** | `test_l02_02a_03_registries_and_numcheck`: l0201 128 cells, source sha ровно TECH8, metadata sha без изменений, `l0201_problems==[]`, мутации non-empty; p106 changed 75, sha 128, totals 1753/503, l02 128/30, visible sha пересчитан, slides sha без изменений; numcheck == actual == 12 ключей; AI-core/P107 не дают новых падений. |
| **INV-L02-02A-04** build/headless | **подтверждён** | `test_l02_02a_04_build_and_headless`: build rc0 24/503; env 24/24; l02.json 128/30; headless `.cell` 125 (reading опускает 3 пустых md), 14 боксов в порядке `19,23,40,44,49,59,67,77,85,88,93,99,103,114`, label+1 `<p>`, 21 codeBlock, 35 katex, overflow только cell-32 (955/874), 5 таблиц, 2 `.cell-interactive` [42]/[48], frames/ranges=0, kernel-URL=0; в раскрытом коде TECH-ячеек нет ADR/ENV/VIS/SEED_B12A_02, есть SEED_TASK; [112] — stdout + 1 PNG; [108]/[111] изображения на месте. |
| **INV-L02-02A-05** границы/Q17 alias | **подтверждён** | `test_l02_02a_05_boundaries_and_q17_alias` (после правки тестера allowed включает его отчёт); Q17 alias узкий: `HEAD_ALIASES == {(LEC02,TASK): (("SEED_B12A_02","SEED_TASK"),)}`, применяется только в `_q17_cells_differ_on_head` к обеим сторонам; для c34/другого path объект без изменений; `cells_differ_on_head()==[]`; остальные Q17-сравнения строгие; ENV01 whitelist расширен узкими regex `specs/L02-02.*`, `tests/test_L02_02.*`, `reports/*L02-02*`, литерал не менялся; дифф только разрешённые пути. |

**Адаптация тестов a–h проверена по диффу:** введены `TECH_CELLS`; changed/registries/sha условия
учитывают `CHANGED ∪ TECH_CELLS`; `MAIN_HTC` обновлён с `a67de6f4` на `b9eccc08` (новая база ветки
включает PLAN-REG/bank; поэтому `touched == {REL}` корректно); `refs02 >= 6` вместо `== 6` —
в main PF-00 добавил новые refs; TARGETS/негативы/protected/якоря/таблицы/числа сохранены;
headless-инварианты сохранены. Ослабления, скрывающего дефекты, не выявлено.

## 3. Замечания тестера и их учёт

1. **[112] 1 PNG, не 2** — неточность текста спеки §4.6; outputs [112] не менялись. Исправлено:
   `specs/L02-02a.md` v1.2, `reports/orchestrator-L02-02a.md`; production/тесты не менялись.
2. **Q17 baseline** — на `b9eccc08` полный Q17 13/4 (доп. длинный путь в baseline-worktree), на HEAD
   14/3; три смысловых падения совпадают; целевой `cells_on_head_equal_q17_rev` зелёный; alias узкий,
   прочие проверки строгие. Принято как известный baseline main, не регрессия L02-02a.
3. **Правка allowed тестером** — добавлен только `reports/tester-L02-02a.md` в
   `test_l02_02a_05`; обязательный отчёт тестера иначе нарушал бы граничный тест; проверки
   production не ослаблены. Принято.
4. **main ушёл (72ca823a)** — проверено: `b9eccc08` — предок `72ca823a`; `git diff b9eccc08..main`
   меняет только `practice-kit/kit/{build,tools,validate}.py`, `reports/coder-PF-2-1.md`,
   `specs/P2-01.md`, `specs/PF-PLAN.md`, `tests/test_PF_2_tools.py` и **не затрагивает** лекцию 02,
   `tests/l0201_registry.json`, `tests/p106_registry.json`, `tests/test_L02_*`. Ветка `l02-02` не
   влита в main; перенос/merge/повтор полного контура — в L02-02z. Main worktree чист.
5. **Ограничения:** slow-прогоны не запускались; Lectoria/Teacher/student не проверялись и не
   синхронизировались (z); push не выполнялся. Q17/P1_07_teacher/P1_06/AI-core/ENV06 baseline
   относится к актуальному main b9/PF-00/P2-01; полный набор не перепроверялся оркестратором —
   использованы независимый целевой прогон 46 passed и отчёт тестера с воспроизведением на базе.

## 4. Состояние и база следующего слоя

- **L02-02a: accepted/done (PASS)**, коммиты `b3cf7076` (кодер), `b74d5489` (тестер); HEAD ветки
  `l02-02` = **`b74d5489`**. Оркестраторские `IMPROVEMENT-BACKLOG.md`, `specs/L02-02*.md`,
  `reports/orchestrator-L02-02a.md` — не коммитить.
- **База L02-02b подтверждена: `b74d5489`.** Между `b3cf7076` и `b74d5489` — только
  `reports/tester-L02-02a.md` и разрешённая правка allowed в `tests/test_L02_02a.py` (1 строка);
  production-файлы/ноутбук/реестры/остальные тесты идентичны `b3cf7076`. `specs/L02-02b.md`
  обновлена до **v1.1**: `BASE_B = b74d5489`, примечание о тест-коммите; требования b не менялись.
- **L02-02c:** `specs/L02-02c.md` v1.0 (ready) — база будет подтверждена после приёмки b; c идёт
  после b (b: 127/29, [68] удалён, [17] новый). План `specs/L02-02.md` v1.2.
- **main HTC 72ca823a** (PF-2-1) — предок ветки b9eccc08, L02-файлы не затронуты; main чист;
  слой a не влит; z — позже.

## 5. Итог

**L02-02a — ПРИНЯТО (PASS), accepted/done.** Все INV-L02-02A-01…05 подтверждены отчётами,
диффом и независимым прогоном **46 passed**; source изменён ровно у 8 code-ячеек (технические
ADR/ENV/VIS-записи и `SEED_B12A_02`→`SEED_TASK`), outputs/metadata/id/type/структура (128/30,
14 боксов, 21 codeBlock, 35 katex, 5 таблиц, overflow cell-32, 2 интерактива) не менялись;
l0201/p106/numcheck (75/128/45/173, 1753/503, 12 ключей) согласованы; Q17 alias узкий; ENV01
whitelist узкий; тест-коммит содержит только отчёт и разрешённую правку allowed; [112] — stdout +
1 PNG (неточность спеки исправлена в v1.2). **База L02-02b — `b74d5489`**; спецификация b v1.1
готова к передаче в реализацию. Открытых вопросов нет.
