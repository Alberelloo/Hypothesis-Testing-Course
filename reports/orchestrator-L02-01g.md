# L02-01g — приёмка слоя оркестратором GLM 5.4

**Дата:** 2027-01-02 · **Спека:** `specs/L02-01g.md` v1.1 · **Стандарт:** `specs/STYLE-01.md` v1.0 ·
**Родитель:** `specs/L02-01.md` v1.0 · **Ветка/worktree:** `l02-01`,
`.course-tools/work/l02-01` · **База слоя:** `7f2f034f` (принятый L02-01f).
**Проверяемые коммиты:** `6e56d81e` (кодер), `1fb285da` (тестер — только
`reports/tester-L02-01g.md`, 276 строк). **Вердикт: ПРИНЯТО (PASS), слой L02-01g — accepted/done.**
Замечаний, требующих доработки, нет. L02-01 в целом остаётся **in progress**: в main/Teacher/student/
Lectoria не вливается и не синхронизируется (только `L02-01z`).

## 1. Что проверено самостоятельно

1. Прочитаны `reports/coder-L02-01g.md` и `reports/tester-L02-01g.md` (276 строк). `git show --stat
   1fb285da`: добавлен только `reports/tester-L02-01g.md` (276 строк); `git diff --name-status
   6e56d81e..1fb285da` — один путь `A reports/tester-L02-01g.md`; производственные файлы/ноутбук/
   тесты/реестры тест-коммит не менял.
2. Прочитан дифф `7f2f034f..6e56d81e`: 6 разрешённых путей — ноутбук, `reports/coder-L02-01g.md`,
   `tests/l0201_registry.json`, `tests/p106_registry.json`, `tests/test_L02_01f.py` (адаптация
   кумулятивных проверок), новый `tests/test_L02_01g.py`; иных путей нет.
3. Независимо пересчитано относительно `7f2f034f`: 128 → 128 ячеек; source изменён ровно у
   **[94,99,101,103]** (4 markdown); non-source изменений 0; 23 code, 2 интерактива ([42],[48]);
   PNG/[96]/[97]/[98]/[102] и outputs не менялись; защищённые **[17]/[31]/[32]** source совпадает с
   базой и SHA `f10b8aa0…a9b2ae` / `3ef0b6bf…3c0ba7` / `9553a1f7…d284ae`; [95]/[96]/[97]/[98]/[102]/
   [100]/[42]/[48]/[18]/[22] source и metadata равны базе (у [98] сохранены
   `tags=["hide-input"]`, `jupyter.source_hidden=True`); 6 ATX-якорей сохранены; 30 слайдов.
4. Тексты [94,99,101,103] сверены с §2 спеки (подробно — отчёт тестера):
   - [94] — сокращённая документация `compare_groups`/`EffectResult` (поля/методы welch/z/bootstrap/
     ограничения/SRM/ValueError/ковариаты), без «занятие 01», «занятие 05, позже в курсе», «раздел
     ниже»; заголовок `### Функция: сравнение двух групп по своему логу` сохранён;
   - [99] — verdict-бокс: оценка 217.08, истинная разница 92.70, все три интервала накрывают, один
     прогон — иллюстрация; детали plain вне бокса (4 bullet + последний абзац про plot_effects);
     числа 2000/72.17–362.00/72.21–361.96/0.0033/68.74–357.11/0.0045/NaN/seed/n_resamples и строка
     сверки сохранены;
   - [101] — без ATX и без дубля «Проверка корректности критерия» (заголовок только в [100]); A/A
     (FPR/ошибка I рода) vs A/B (MDE/мощность/ошибка II рода), data-drift, два выхода;
   - [103] — новый verdict-бокс: равномерность p-value при H0, точка (α,1−β) при H1; plain-вывод и
     ровно 1 display-формула `\mathbb{P}(... \mid H_0)=\alpha`; одна display-формула.
5. Реестры: `l0201_registry` — lesson=02, 128 cells, `ported_outputs={}`, source sha изменены ровно у
   [94,99,101,103]; p106 l02 changed
   `[2,4,5,6,7,8,9,10,12,13,16,17,18,19,21,22,23,25,28,30,32,35,37,38,40,42,44,46,47,48,49,51,54,55,56,57,58,59,62,63,64,65,66,67,73,74,75,76,77,81,82,83,84,85,87,88,91,92,93,94,98,99,101,102,103,108,112]`;
   counts 173/45/128; reading l02 128/30, visible sha
   `1b2175f10a2b101f8a5bb2d6fb80608328e3495248514f958d92b6a2113b47cc`, slides sha `bfdcd26e…ff09c`;
   totals 1753/503; `numcheck_before["02"]` — 16 ключей, равен d/e/f-состоянию (фактический пересчёт
   тестера совпал).
6. Самостоятельно запущено:
   `pytest tests/test_L02_01g.py tests/test_L02_01f.py tests/test_L02_01e.py tests/test_L02_01d.py tests/test_L02_01c.py tests/test_L02_01b.py tests/test_L02_01a.py tests/test_P1_04_lecture.py tests/test_P1_05_lecture.py tests/test_P1_07_lecture.py -q`
   → **47 passed in 34.85s** (включая build/headless). `test_AI_core_untouched.py` — **17 passed** по
   отчёту тестера (short basetemp).

## 2. INV-L02-01G-01…05 — подтверждение

| INV | Вердикт | Доказательство |
|---|---|---|
| **INV-L02-01G-01** структура/защищённые | **подтверждён** | `test_l02_01g_01_structure_and_protected`; независимая сверка: changed ровно 4 ячейки, non-source изменений 0; 128 cells, 23 code, 2 интерактива; protected SHA [17]/[31]/[32] и source равны базе; [95]/[96]/[97]/[98]/[102]/[100]/[42]/[48] без изменений; [98] metadata/tags сохранены; 6 ATX-якорей; 30 слайдов. |
| **INV-L02-01G-02** тексты/боксы/формулы/функция | **подтверждён** | `test_l02_01g_02_texts_boxes_formula_function`; [94] API/поля/методы/ValueError; [99]/[103] verdict-боксы; [99] детали plain вне бокса; [103] одна display-формула; [101] без ATX-дубля; старые фразы/URL отсутствуют; новых чисел/ссылок нет. |
| **INV-L02-01G-03** реестры/стражи/кумулятивные тесты | **подтверждён** | `test_l02_01g_03_registries_and_guards`; l0201 128 cells совпадает; мутации non-empty; p106 changed/sha/reading; counts/totals/visible/slides без изменений; numcheck 16 ключей; AI-core 17 passed; P1-04/05/07 зелёные; test_L02_01f адаптирован кумулятивно, a–e не менялись и зелёные; ENV01 не менялся. |
| **INV-L02-01G-04** build/headless | **подтверждён** | `test_l02_01g_04_build_and_headless`; build rc0 (24/503), env-check 24/24; l02.json 128/30; headless 1258×802: **13** боксов в порядке `cell-19`, `cell-23`, `cell-40`, `cell-44`, `cell-49`, `cell-59`, `cell-67`, `cell-77`, `cell-85`, `cell-88`, `cell-93`, `cell-99`, `cell-103` (label «Что показывает вывод»; у каждого 1 содержательный `<p>`), 21 `details.code-block`, 35 `.katex-display`, **overflow ровно `cell-32`**, 5 таблиц, frames=0, ranges=0, interactive=2; [98] `details.code-block` (collapse) и исходник после раскрытия; [42]/[48] на месте; новые фразы видны, старые удалены; ошибок/kernel-URL нет. |
| **INV-L02-01G-05** границы/отчёты | **подтверждён** | `git diff --name-status 7f2f034f..6e56d81e` — 6 разрешённых путей; `1fb285da` — только `reports/tester-L02-01g.md`; `env/*`, `practice-kit/*`, `figures/l02`, `assets/*`, `test_L01_*`, `l0104_registry`, `test_P1_06`, AI-core/P1-04/05/07 код, ENV01, Teacher/student/Lectoria, README/ADR не менялись; слой не влит в main и не синхронизирован. |

## 3. Baseline-падения (не регрессия)

Воспроизведены тестером на базе `7f2f034f`: `test_P1_06::test_p106_practices_untouched` (15 passed/1
failed, practice-kit p2..p7 blocks), `test_ENV58::test_inv_58_1...` (7/1, execution_count у
`l02-peeking-pvalue`), `test_ENV57c::test_env177_render_skips_empty_stream_js` (6/1, render.js/dupNote),
`test_V3::test_inv_5_test_b03_cell_lookup_green_on_rev` (исторический B03; V2+V3 60/1), `test_ENV01E` —
только давний F7 чужой workflow. `test_ENV06` 13 passed; `test_V1` (без corpus_total) 27 passed,
4 deselected. Это те же baseline-падения, что в a–f; файлы вне слоя не менялись.

## 4. Состояние, база следующего слоя

- **L02-01g: accepted/done**, коммиты `6e56d81e`, `1fb285da`; HEAD ветки `l02-01` = **`1fb285da`**.
  Незакоммиченные `IMPROVEMENT-BACKLOG.md`, `specs/L02-01*.md`, `reports/orchestrator-L02-01*.md` —
  оркестраторские, не коммитить.
- **База L02-01h подтверждена: `1fb285da`.** Между `6e56d81e` и `1fb285da` добавлен **только**
  `reports/tester-L02-01g.md` (276 строк); производственные файлы (ноутбук, тесты, реестры) идентичны
  `6e56d81e`. Спека `specs/L02-01h.md` обновлена в части базы/примечания (BASE_H = `1fb285da`);
  требования h не менялись.
- **main ушёл вперёд:** на момент приёмки g — `a67de6f4` (PLAN-REG-1); ветка `l02-01` не его предок.
  Перенос/merge/повтор проверок — только в `L02-01z`; main и чужие `tmp*` не трогаем.
- **L02-01 в целом in progress**; Teacher/student/Lectoria — в z.
- **Следующий слой:** `L02-01h` — `specs/L02-01h.md` v1.1 (база `1fb285da`): «Peeking, RCT/SRM,
  итоги, Проверьте себя, задание, источники: 104–127»; спека готова, реализация не начата.
  `L02-01z` — `specs/L02-01z.md` v1.0 (база будет подтверждена после h).

## 5. Итог

**L02-01g — ПРИНЯТО (PASS), accepted/done.** Все INV-L02-01G-01…05 подтверждены отчётами и
независимой проверкой; тексты 4 ячеек/боксы [99]/[103]/формула/функция соответствуют спеке; 128 ячеек,
защищённые [17]/[31]/[32], [18]/[22], 6 ATX-якорей, 23 code/2 интерактива/[98] metadata/PNG/активы
сохранены; l0201/p106 обновлены; numcheck_before["02"] = 16 ключей; test_L02_01f адаптирован без
ослабления; build/headless зелёные; baseline-падения не регрессия. **База L02-01h — `1fb285da`**
(производственно = `6e56d81e` + только отчёт тестера g).
