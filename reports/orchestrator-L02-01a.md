# L02-01a — приёмка слоя оркестратором GLM 5.4

**Дата:** 2027-01-02 · **Спека:** `specs/L02-01a.md` v1.0 · **Стандарт:** `specs/STYLE-01.md` v1.0 ·
**Родитель:** `specs/L02-01.md` v1.0 · **Ветка/worktree:** `l02-01`,
`.course-tools/work/l02-01` · **База слоя:** `main 06d750a3`.
**Проверяемые коммиты:** `3621961c` (кодер), `9c7b7b1e` (тестер: тест-отчёт и дополнения теста).
**Вердикт: ПРИНЯТО (PASS), слой L02-01a — accepted/done.** Замечаний, требующих доработки, нет.
L02-01 в целом остаётся **in progress**: в main/Teacher/student/Lectoria пока ничего не вливается и не
синхронизируется (это `L02-01z`).

## 1. Что проверено самостоятельно

1. Прочитаны `reports/coder-L02-01a.md` (70 строк) и `reports/tester-L02-01a.md` (242 строки).
2. Прочитан дифф `06d750a3..HEAD` по ноутбуку, тестам и стражам; `git diff --stat` — 10 файлов:
   `lecture.ipynb` (+38/-? строк), `reports/coder-L02-01a.md`, `reports/tester-L02-01a.md`,
   `tests/l0201_registry.json` (775 строк), `tests/p106_registry.json`, `tests/test_AI_core_untouched.py`,
   `tests/test_ENV01.py`, `tests/test_L02_01a.py`, `tests/test_P1_05_lecture.py`,
   `tests/test_P1_07_lecture.py`.
3. Независимо пересчитаны по `06d750a3`: 128 ячеек; изменены **только source [2,4,5,6,7]** (5 markdown);
   metadata/id/type/outputs/execution_count всех 128 ячеек совпадают с базой; 23 code-ячейки, 2
   интерактива (c34/c40), PNG не изменились; [17]/[31]/[32] source и не-source ключи побайтно как в базе;
   SHA [17] `f10b8aa0…a9b2ae`, [31] `3ef0b6bf…3c0ba7`, [32] `9553a1f7…d284ae`; 6 ATX-якорей
   (`refs.toml`) присутствуют и единственны.
4. Самостоятельно перечитаны source [2]/[4]/[5]/[6]/[7] — точно совпадают с §2 спеки (включая число
   bullet: [5] — 4, [6]/[7] — по 5, у [7] 4 вложенных ограничения; bold-заголовок [5] и ATX [6]/[7]
   сохранены; ведущая пустая строка [6]/[7] как в базе).
5. Независимо сверены `tests/l0201_registry.json` (lesson=02, 128 cells, `ported_outputs={}`) и
   `tests/p106_registry.json` l02: changed
   `[2,4,5,6,7,17,18,22,32,35,42,48,58,66,76,84,87,92,98,102,108,112]`; before/only_removed/after =
   173/45/128; reading l02: visible 128, slides 30, sha `ce931d0c…fb2bdf8`/`bfdcd26e…ff09c`;
   totals 1753/503; `numcheck_before["02"]` — 21 ключ, без изменений.
6. Самостоятельно запущен целевой контур:
   `pytest tests/test_L02_01a.py tests/test_P1_04_lecture.py tests/test_P1_05_lecture.py tests/test_P1_07_lecture.py -q`
   → **16 passed in 10.44s** (включая build/headless в `test_L02_01a.py`).
   `tests/test_AI_core_untouched.py` по отчёту тестера — **17 passed** (short `--basetemp`; 5.15 с);
   код и негативные контроли проверены по диффу.
7. Просмотрены изменения стражей: `l0201_problems(nb)` проверяет meta/128/id/type/source_sha/metadata_sha;
   ветка `key=="02"` в `_notebook_errors`; в `test_p107_layer_is_registered_and_live` жёсткое
   `changed==[17,32]` заменено `l0201_problems(now)==[]` + `{17,32} <= set(changed)`; SHA `P107_CELLS`
   для [17]/[32] и code-files-проверки сохранены. В `test_P1_05_lecture::test_i3` и
   `test_P1_07_lecture::test_only_cells...` жёсткое `changed==[17,32]` заменено
   `ai.l0201_problems(nb)==[]`; проверки [17]/[31]/[32], SHA `SHA256_55`/`SHA256_BLOCK`, не-source
   ключей, структуры/ссылок сохранены. `test_P1_04_lecture.py` не изменялся.

## 2. INV-L02-01A-01…05 — подтверждение

| INV | Вердикт | Доказательство (независимое/отчёт) |
|---|---|---|
| **INV-L02-01A-01** структура/защищённые/якоря | **подтверждён** | `test_l02_01a_01_structure_protected_anchors`; независимая сверка: 128 → 128, changed full-object ровно [2,4,5,6,7], non-source изменений 0; [17]/[31]/[32] source равны базе и protected SHA; 6 якорей единственны; тестер добавил `len(refs02)==6`. |
| **INV-L02-01A-02** точные тексты | **подтверждён** | `test_l02_01a_02_exact_texts_bullets_and_negatives`; source 5 ячеек сверен оркестратором с §2; [2] ≤260 знаков; старые маркетинговые фразы/дубли отсутствуют; новых чисел/формул/боксов нет; [8]–[127] не изменены. |
| **INV-L02-01A-03** реестры/стражи | **подтверждён** | `test_l02_01a_03_registries_and_guards` + хеш-проверки в `test_l02_01a_04`; l0201 128 cells совпадает с ноутбуком, мутации non-empty; AI-core 17 passed; P1-04/05/07 зелёные; p106 l02 обновлён, before/only_removed/totals/numcheck_before не изменились; ENV01 whitelist — узкие regex L02-01. |
| **INV-L02-01A-04** build/headless | **подтверждён** | `test_l02_01a_04_build_and_headless` + `site_build/env/data/l02.json`; build rc0 (24 занятия/503 слайда), env-check 24/24; l02: 128 ячеек/30 слайдов; headless 1258×802: 1 walkthrough-бокс (`#cell-99`), 21 `details.code-block`, 35 `.katex-display`, 2 overflow ровно `#cell-32` (защищённый) и `#cell-46` (как в базе), 5 таблиц, `.frames-panel`=0, `input[type=range]`=0; новые тексты видны, старых фраз нет; ошибок/kernel-URL нет. |
| **INV-L02-01A-05** границы/отчёты | **подтверждён** | `git diff --name-status 06d750a3..3621961c`: 9 разрешённых путей (ноутбук, 2 отчёта, l0201, p106, AI-core, ENV01, test_L02_01a, P1-05, P1-07); `env/*`, `practice-kit/*`, `figures/l02`, `assets/*`, `test_L01_*`, `l0104_registry`, `test_P1_06.py`, Teacher/student/Lectoria, README/ADRs не менялись; слой не влит в main и не синхронизирован. |

## 3. Тексты [2,4,5,6,7] — приняты

- [2] `j6qO7TW6mdP_`: 2 предложения про A/B-тестирование как РКИ; без «золотого ключа», маркетинга и
  «нашего домена». Смысл сохранён.
- [4] `L1I-ZjVVpJYB`: идеальный эксперимент — 3 шага + одна фраза про отсутствие точных копий; `'измененной'`
  и пунктуационные дефекты убраны.
- [5] `uXne4pn7mQgA`: **4 bullet**, bold-заголовок сохранён; определение РКИ/A/B, примеры изменений и
  роль рандомизации сохранены; дубль про идеальный эксперимент не повторяется.
- [6] `uXne4pn7mQgA-2`: ATX `### Ключевая идея РКИ` + **5 bullet**, 4 вложенных ограничения в [7]
  сохранены; дубли рандомизации объединены, смысл про смешивающие факторы/корреляцию сохранён.
- [7] `uXne4pn7mQgA-3`: ATX `### Почему РКИ — золотой стандарт` + **5 bullet**, ограничения (время/затраты,
  конфликт интересов, внешняя валидность, сетевые эффекты) и фраза про справку ниже сохранены.

Замечаний по смыслу/корректности нет: слой редакционный, формулы/код/выводы/данные/активы не затронуты.

## 4. Baseline-падения (не регрессия)

Воспроизведены тестером в отдельном detached worktree `06d750a3`; код L02-01a их не касается:
- `test_P1_06::test_p106_practices_untouched` — 15 passed, 1 failed; тот же долг `practice-kit` p2..p7
  `blocks.json` (L02-01a не меняет `practice-kit`; `git diff ... -- practice-kit` пуст).
- `test_ENV58::test_inv_58_1_new_cell_placement_source_and_outputs` — 7 passed, 1 failed (`execution_count`
  у `l02-peeking-pvalue`, не изменённой); на базе то же.
- `test_ENV57c::test_env177_render_skips_empty_stream_js` — 6 passed, 1 failed (`render.js`/`dupNote`);
  `env/*` не менялись; на базе то же.
- `test_V3::test_inv_5_test_b03_cell_lookup_green_on_rev` — 60 passed, 1 failed (исторический B03 ищет
  «(см. П1» в ячейке 01); на базе то же.
- `test_ENV01E_diff_within_whitelist` — только давний F7 чужой `.github/workflows/publish_versions.yml`;
  новых файлов вне whitelist нет.
- `test_ENV06` 13 passed; `test_V1` без corpus_total 27 passed/4 deselected; `test_V2` проходит в
  общем прогоне (60 passed вместе с V3).

## 5. Состояние и следующие шаги

- **Слой L02-01a: accepted/done**; коммиты `3621961c`, `9c7b7b1e`; worktree `l02-01` содержит
  незакоммиченные `IMPROVEMENT-BACKLOG.md`, `specs/L02-01*.md` — это оркестраторские документы, не
  коммитить исполнителю.
- **main ушёл вперёд:** на момент приёмки `main = 1cb35ec5` (P1-10 и docs); ветка `l02-01` основана на
  `06d750a3`, не является предком текущего main. Слияние/перенос на актуальный main и повтор
  затронутых проверок — только в `L02-01z`; сейчас main не трогаем (у него есть чужие незакоммиченные
  `tmp*` файлы — не наши).
- **L02-01 в целом in progress**: Teacher/student/Lectoria не синхронизировались; Lectoria и три
  репозитория — в z.
- **Следующий слой:** `L02-01b` — `specs/L02-01b.md` v1.0: РКИ — ограничения, справка, пайплайн, виды
  тестов; ячейки 8–16. Спека готова, реализация не начата.

## 6. Итог

**L02-01a — ПРИНЯТО (PASS), accepted/done.** Все INV-L02-01A-01…05 подтверждены отчётами и
независимой проверкой; тексты [2,4,5,6,7] соответствуют спеке; 128 ячеек, защищённые [17]/[31]/[32],
6 ATX-якорей, 23 code/2 интерактива/активы сохранены; стражи адаптированы без ослабления; реестры и
headless зелёные; baseline-падения не являются регрессией.
