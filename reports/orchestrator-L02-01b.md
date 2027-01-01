# L02-01b — приёмка слоя оркестратором GLM 5.4

**Дата:** 2027-01-02 · **Спека:** `specs/L02-01b.md` v1.0 · **Стандарт:** `specs/STYLE-01.md` v1.0 ·
**Родитель:** `specs/L02-01.md` v1.0 · **Ветка/worktree:** `l02-01`,
`.course-tools/work/l02-01` · **База слоя:** `9c7b7b1e` (HEAD L02-01a).
**Проверяемые коммиты:** `e8195400` (кодер), `5189cfc2` (тестер; тест-отчёт, без изменений тестов).
**Вердикт: ПРИНЯТО (PASS), слой L02-01b — accepted/done.** Замечаний, требующих доработки, нет.
L02-01 в целом остаётся **in progress**: в main/Teacher/student/Lectoria не вливается и не
синхронизируется (только `L02-01z`).

## 1. Что проверено самостоятельно

1. Прочитаны `reports/coder-L02-01b.md` (72 строки) и `reports/tester-L02-01b.md` (257 строк).
2. Прочитан дифф `9c7b7b1e..5189cfc2`: 7 файлов — `lecture.ipynb`, `reports/coder-L02-01b.md`,
   `reports/tester-L02-01b.md`, `tests/l0201_registry.json`, `tests/p106_registry.json`,
   `tests/test_L02_01a.py`, `tests/test_L02_01b.py`. Иных путей нет; `env/*`, `practice-kit/*`,
   `assets/*`, `test_L01_*`, `l0104_registry`, `test_P1_06`, AI-core/P1-04/05/07, ENV01, Teacher/
   student/Lectoria, README/ADR не менялись.
3. Независимо пересчитано относительно `9c7b7b1e`: 128 → 128 ячеек; source изменён ровно у
   **[8,9,10,12,13,16]** (6 markdown); metadata/id/type/outputs/execution_count всех 128 совпадают с
   базой; 23 code-ячейки, 2 интерактива (c34/c40), PNG/активы/таблицы/код не менялись; защищённые
   [17]/[31]/[32] source совпадает с базой и SHA `f10b8aa0…a9b2ae` / `3ef0b6bf…3c0ba7` /
   `9553a1f7…d284ae`; 6 ATX-якорей `refs.toml` сохранены.
4. Перечитаны source [8,9,10,12,13,16] — точно соответствуют §2 спеки:
   - [8] `c6`: ровно удалена строка `*   Внешние классификации приведены по источникам из README; в курсе не проверяются.`;
     `<details>/<summary>Справка: иерархия доказательности (из доказательной медицины)</summary>`,
     строка изображения с alt «Пирамида иерархии доказательности: от описаний отдельных случаев внизу к
     метаанализам и систематическим обзорам наверху» и путём `assets/l02_evidence_pyramid.png`, blinding и
     3 содержательных bullet (Guyatt/Sackett 1995, Оксфорд 2009/2011, GRADE) сохранены; `README`/
     «в курсе не проверяются» отсутствуют.
   - [9] — сокращённый текст про корреляцию/смешивающие факторы, «трендовые товары», A/B (3 шага),
     рандомизацию и «золотой стандарт»; длинные абзацы про исследования 2000-х/мета-анализы удалены;
     bold-заголовок как в базе.
   - [10] — `**Ограничения на практике**` + 6 коротких bullet с жирными метками (время/затраты; конфликт
     интересов; этика; внешняя валидность; методологические ограничения; сетевые эффекты/загрязнение) +
     финальная фраза; старых длинных абзацев нет.
   - [12] — 7 bullet плана, последние «Роли»/«Итерация» сжаты; [13] — вводная строка с примером чистой
     цены, 7 нумерованных этапов с жирными метками, абзац `**Роли и цикл.**`; code-fence/СПП/кошелёк/
     5%/20%/+1% и длинные повторы удалены; [16] — ровно `### Цель тестирования` без завершающих пробелов.
   - [11]/[14]/[15] не изменены.
5. Независимо сверены реестры: `tests/l0201_registry.json` — lesson=02, 128 cells, `ported_outputs={}`,
   source sha изменены у [8,9,10,12,13,16], metadata/id/type/notebook_meta без изменений;
   `tests/p106_registry.json` l02: changed
   `[2,4,5,6,7,8,9,10,12,13,16,17,18,22,32,35,42,48,58,66,76,84,87,92,98,102,108,112]`;
   before/only_removed/after = 173/45/128; reading l02 visible 128/slides 30, visible sha
   `c8307aa9…3f53e9`, slides sha `bfdcd26e…ff09c`; totals 1753/503; `numcheck_before["02"]` без изменений.
6. Прочитан дифф `tests/test_L02_01a.py`: ровно три разрешённых §3.4 изменения — `changed == CHANGED` →
   `set(CHANGED) <= set(changed)`; удалён устаревший цикл равенства base для остальных ячеек; p106
   `l02['changed'] == [...]` → `set([...]) <= set(l02['changed'])`. TARGETS/негативы [2,4,5,6,7],
   protected SHA [17]/[31]/[32], 6 якорей и границы сохранены; ослабления protected-проверок нет.
7. Самостоятельно запущено:
   `pytest tests/test_L02_01b.py tests/test_L02_01a.py tests/test_P1_04_lecture.py tests/test_P1_05_lecture.py tests/test_P1_07_lecture.py -q`
   → **21 passed in 11.59s** (включая build/headless в test_L02_01a/b).
   `test_AI_core_untouched.py` — **17 passed** по отчёту тестера (short basetemp; 5.92 с).

## 2. INV-L02-01B-01…05 — подтверждение

| INV | Вердикт | Доказательство |
|---|---|---|
| **INV-L02-01B-01** структура/защищённые/якоря | **подтверждён** | `test_l02_01b_01_structure_and_protected`; независимая сверка: changed ровно [8,9,10,12,13,16], non-source изменений 0; 128 cells, 23 code, 2 интерактива; [17]/[31]/[32] байт-в-байт; 6 ATX-якорей; [11]/[14]/[15] без изменений. |
| **INV-L02-01B-02** тексты/актив/негативы/длины | **подтверждён** | `test_l02_01b_02_texts_asset_negatives_and_lengths`; source 6 ячеек перечитан оркестратором и совпал с §2; c6 = base минус одна строка, `<details>`/summary/alt/путь/3 bullet сохранены; старые длинные фразы и числовые примеры отсутствуют; новых чисел/формул нет. |
| **INV-L02-01B-03** реестры/стражи | **подтверждён** | `test_l02_01b_03_registries_and_guards`; l0201 128 cells совпадает; мутации non-empty; AI-core 17 passed; P1-04/05/07 зелёные; p106 changed/sha/reading обновлены, counts/totals/numcheck_before без изменений; test_L02_01a адаптирован только по §3.4 и зелёный. |
| **INV-L02-01B-04** build/headless | **подтверждён** | `test_l02_01b_04_build_and_headless`; build rc0 (24 занятия/503 слайда), env-check 24/24; l02.json 128 cells/30 slides; headless 1258×802: 1 walkthrough-бокс `#cell-99`, 21 `details.code-block`, 35 `.katex-display`, 2 overflow ровно `#cell-32`/`#cell-46`, 5 таблиц, frames=0, ranges=0; новые фразы [9]/[10]/[12]/[13]/[16] видны, старых нет; в DOM c6 есть `<details>` и `<img>` с точным alt и путём `assets/l02_evidence_pyramid.png`; ошибок/kernel-URL нет. |
| **INV-L02-01B-05** границы/отчёты | **подтверждён** | `git diff --name-status 9c7b7b1e..5189cfc2`: 7 разрешённых путей; `env/*`, `practice-kit/*`, `figures/l02`, `assets/*`, `test_L01_*`, `l0104_registry`, `test_P1_06`, AI-core/P1-05/P1-07 код, ENV01, Teacher/student/Lectoria, README/ADR не менялись; слой не влит в main и не синхронизирован. |

## 3. Baseline-падения (не регрессия)

Воспроизведены тестером в detached worktree `9c7b7b1e`: `test_P1_06::test_p106_practices_untouched`
(practice-kit p2..p7 blocks, 15 passed/1 failed), `test_ENV58::test_inv_58_1...` (execution_count у
`l02-peeking-pvalue`, 7/1), `test_ENV57c::test_env177_render_skips_empty_stream_js` (render.js/dupNote,
6/1), `test_V3::test_inv_5_test_b03_cell_lookup_green_on_rev` (исторический B03, 1 failed; V2+V3 60/1);
`test_ENV01E` — только давний F7 чужой workflow. `test_ENV06` 13 passed; `test_V1` (без corpus_total)
27 passed, 4 deselected. Это те же baseline-падения, что и в L02-01a; код/файлы вне слоя не менялись.

## 4. Состояние и следующий слой

- **L02-01b: accepted/done**, коммиты `e8195400`, `5189cfc2`; worktree `l02-01` HEAD `5189cfc2`;
  незакоммиченные `IMPROVEMENT-BACKLOG.md`, `specs/L02-01*.md`, отчёты оркестратора — не коммитить.
- **main = 1cb35ec5** (P1-10/docs) ушёл вперёд; ветка `l02-01` не его предок; перенос/merge/повтор
  проверок — только в `L02-01z`; сейчас main и чужие `tmp*` не трогаем.
- **L02-01 в целом in progress**; Teacher/student/Lectoria — в z.
- **Следующий слой:** `L02-01c` — `specs/L02-01c.md` v1.0: «Виды тестов, формализация A/B, метрики,
  графики 18–30, исключая защищённые 17/31/32» (боксы/интерпретация 18/22; якорь 20 сохранить;
  таблица 25 — минималистичные bullet-ячейки; 31/32 не трогать). Спека готова, реализация не начата.

## 5. Итог

**L02-01b — ПРИНЯТО (PASS), accepted/done.** Все INV-L02-01B-01…05 подтверждены; тексты 6 ячеек
соответствуют спеке; c6 сохранил `<details>/summary/alt/asset`; 128 ячеек, защищённые [17]/[31]/[32],
6 ATX-якорей, 23 code/2 интерактива сохранены; l0201/p106 обновлены; test_L02_01a адаптирован без
ослабления layer-a проверок; build/headless зелёные; baseline-падения не регрессия.
