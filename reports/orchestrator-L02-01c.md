# L02-01c — приёмка слоя оркестратором GLM 5.4

**Дата:** 2027-01-02 · **Спека:** `specs/L02-01c.md` v1.0 · **Стандарт:** `specs/STYLE-01.md` v1.0 ·
**Родитель:** `specs/L02-01.md` v1.0 · **Ветка/worktree:** `l02-01`,
`.course-tools/work/l02-01` · **База слоя:** `5189cfc2` (HEAD L02-01b).
**Проверяемые коммиты:** `efc71886` (кодер), `b12e5fb7` (тестер — только
`reports/tester-L02-01c.md`). **Вердикт: ПРИНЯТО (PASS), слой L02-01c — accepted/done.**
Замечаний, требующих доработки, нет. L02-01 в целом остаётся **in progress**: в main/Teacher/student/
Lectoria не вливается и не синхронизируется (только `L02-01z`).

## 1. Что проверено самостоятельно

1. Прочитаны `reports/coder-L02-01c.md` и `reports/tester-L02-01c.md` (246 строк); проверен
   `git show --stat b12e5fb7` — добавлен **только** `reports/tester-L02-01c.md`; `git diff
   --name-status efc71886..b12e5fb7` — один путь `A reports/tester-L02-01c.md`; производственный код,
   ноутбук, тесты, реестры в тест-коммите не менялись.
2. Прочитан дифф `5189cfc2..efc71886`: 7 файлов — `lecture.ipynb`, `reports/coder-L02-01c.md`,
   `tests/l0201_registry.json`, `tests/p106_registry.json`, `tests/test_L02_01a.py`,
   `tests/test_L02_01b.py`, `tests/test_L02_01c.py`. Иных путей нет.
3. Независимо пересчитано относительно `5189cfc2`: 128 → 128 ячеек; source изменён ровно у
   **[19,21,23,25,28,30]** (6 markdown); non-source изменений 0; 23 code, 2 интерактива ([42],[48]),
   PNG/активы/[18]/[22] не менялись; защищённые **[17]/[31]/[32]** source совпадают с базой и SHA
   `f10b8aa0…a9b2ae` / `3ef0b6bf…3c0ba7` / `9553a1f7…d284ae`; 6 ATX-якорей `refs.toml` сохранены;
   [20] «Направленность альтернативной гипотезы» не изменён.
4. Сверены тексты [19,21,23,25,28,30] с §2 спеки (подробно — отчёт тестера): [19] — бокс
   «Что показывает вывод.» + 3 bullet гипотез; [23] — один абзац-бокс про α/2 и удвоение ошибки I рода;
   [21] — 6 display-блоков, продуктовые примеры без медицинских; [25] — три блока стратегий + таблица
   4×5 с `• `/`<br>` (без `<ul>/<li>`, без «Кол-во анализов»/«Лучше всего для»/чисел-примеров);
   [28] — формализация с 5 нумерованными шагами, без `$$`, без «+10±5М»; [30] — 5 bullet без
   «занятие 04»/«линеаризация»/«позже в курсе».
5. Независимо сверены реестры: `tests/l0201_registry.json` — lesson=02, 128 cells, `ported_outputs={}`;
   `tests/p106_registry.json` l02: changed
   `[2,4,5,6,7,8,9,10,12,13,16,17,18,19,21,22,23,25,28,30,32,35,42,48,58,66,76,84,87,92,98,102,108,112]`;
   before/only_removed/after = 173/45/128; reading l02 visible 128/slides 30, visible sha
   `dc632035c8324cb76e80fb9304705e19c8f2ce7dc3c90823d716d53ed792ba90`, slides sha `bfdcd26e…ff09c`;
   totals 1753/503; `numcheck_before["02"]` без изменений.
6. Самостоятельно запущено:
   `pytest tests/test_L02_01c.py tests/test_L02_01b.py tests/test_L02_01a.py tests/test_P1_04_lecture.py tests/test_P1_05_lecture.py tests/test_P1_07_lecture.py -q`
   → **26 passed in 16.73s** (включая build/headless в test_L02_01a/b/c). `test_AI_core_untouched.py` —
   **17 passed** по отчёту тестера (short basetemp).

## 2. INV-L02-01C-01…05 — подтверждение

| INV | Вердикт | Доказательство |
|---|---|---|
| **INV-L02-01C-01** структура/защищённые | **подтверждён** | `test_l02_01c_01_structure_and_protected`; независимая сверка: changed ровно [19,21,23,25,28,30], non-source изменений 0; 128 cells, 23 code, 2 интерактива; protected SHA [17]/[31]/[32] и source равны базе; 6 ATX-якорей; [18]/[22] не менялись. |
| **INV-L02-01C-02** тексты/боксы/таблица | **подтверждён** | `test_l02_01c_02_texts_boxes_table_formalization`; [19]/[23] начинаются `**Что показывает вывод.** `; [21] 6 display-блоков; [25] таблица 4×5, `• `/`<br>` без `<ul>/<li>`; [28] без `$$`/старых чисел; [30] без временных отсылок; старые фразы отсутствуют. |
| **INV-L02-01C-03** реестры/стражи/кумулятивные тесты | **подтверждён** | `test_l02_01c_03_registries_and_guards`; l0201 128 cells совпадает; мутации non-empty; p106 changed/sha/reading обновлены, counts/totals/numcheck_before без изменений; AI-core 17 passed; P1-04/05/07 зелёные; `test_L02_01a.py`/`test_L02_01b.py` адаптированы по §3.2–3.3 (только кумулятивные `⊆`, sha/боксы) и зелёные; TARGETS/protected/якоря сохранены. |
| **INV-L02-01C-04** build/headless | **подтверждён** | `test_l02_01c_04_build_and_headless`; build rc0 (24 занятия/503 слайда), env-check 24/24; l02.json 128/30; headless 1258×802: **3** walkthrough-бокса `cell-19`, `cell-23`, `cell-99` (label «Что показывает вывод», каждый label+1 `<p>`), 21 `details.code-block`, 35 `.katex-display`, 2 overflow ровно `#cell-32` (955/874) и `#cell-46` (994/906), 5 таблиц, frames=0, ranges=0; таблица [25] 5×4, все содержательные ячейки дизайнов начинаются `• `, `<br>` отрендерен, `<ul>/<li>`=0; новые фразы видны, старые удалены; ошибок/kernel-URL нет. |
| **INV-L02-01C-05** границы/отчёты | **подтверждён** | `git diff --name-status 5189cfc2..efc71886` — 7 разрешённых путей; `b12e5fb7` — только отчёт тестера; `env/*`, `practice-kit/*`, `figures/l02`, `assets/*`, `test_L01_*`, `l0104_registry`, `test_P1_06`, AI-core/P1-04/05/07 код, ENV01, Teacher/student/Lectoria, README/ADR не менялись; слой не влит в main и не синхронизирован. |

## 3. Baseline-падения (не регрессия)

Воспроизведены тестером на `5189cfc2`: `test_P1_06::test_p106_practices_untouched` (15 passed/1 failed,
practice-kit p2..p7 blocks), `test_ENV58::test_inv_58_1...` (7/1, execution_count у
`l02-peeking-pvalue`), `test_ENV57c::test_env177_render_skips_empty_stream_js` (6/1, render.js/dupNote),
`test_V3::test_inv_5_test_b03_cell_lookup_green_on_rev` (исторический B03; V2+V3 60/1), `test_ENV01E` —
только давний F7 чужой workflow. `test_ENV06` 13 passed; `test_V1` (без corpus_total) 27 passed,
4 deselected. Это те же baseline-падения, что в L02-01a/b; файлы вне слоя не менялись.

## 4. Состояние, база следующего слоя

- **L02-01c: accepted/done**, коммиты `efc71886`, `b12e5fb7`; HEAD ветки `l02-01` = **`b12e5fb7`**.
  Незакоммиченные `IMPROVEMENT-BACKLOG.md`, `specs/L02-01*.md`, `reports/orchestrator-L02-01*.md` —
  оркестраторские, не коммитить.
- **База L02-01d подтверждена:** `b12e5fb7`; между `efc71886` и `b12e5fb7` изменён **только**
  `reports/tester-L02-01c.md`, производственные файлы (ноутбук, тесты, реестры) идентичны `efc71886`.
  Спека `specs/L02-01d.md` обновлена до **v1.1**: база `b12e5fb7`, примечание о тест-коммите; текст
  требований d не изменён.
- **main ушёл вперёд:** на момент приёмки c — `6aa147c2` (P1-10/чужие docs); ветка `l02-01` не его
  предок. Перенос/merge/повтор проверок — только в `L02-01z`; main и чужие `tmp*` не трогаем.
- **L02-01 в целом in progress**; Teacher/student/Lectoria — в z.
- **Следующий слой:** `L02-01d` — `specs/L02-01d.md` v1.1 (read, база `b12e5fb7`): «Ошибки I/II рода,
  мощность, MDE, размер выборки», ячейки 33–49; реализация не начата.

## 5. Итог

**L02-01c — ПРИНЯТО (PASS), accepted/done.** Все INV-L02-01C-01…05 подтверждены отчётами и
независимой проверкой; тексты 6 ячеек/боксы/таблица 4×5 соответствуют спеке; 128 ячеек, защищённые
[17]/[31]/[32], 6 ATX-якорей, 23 code/2 интерактива/PNG/активы сохранены; l0201/p106 обновлены;
test_L02_01a/b адаптированы без ослабления; build/headless зелёные; baseline-падения не регрессия.
**База L02-01d — `b12e5fb7`** (подтверждено: только тест-отчёт сверх `efc71886`).
