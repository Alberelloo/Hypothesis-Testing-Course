# L02-02d — приёмка слоя оркестратором GLM 5.4: ПРИНЯТО (PASS, accepted/done)

**Дата:** 2027-01-02 · **Спека:** `specs/L02-02d.md` v1.3 (требования v1.2 не менялись; принято
по v1.3) · **Родитель:** `specs/L02-02.md` v2.2 · **Основание:** правки заказчика `правки
лекция.txt` строки 16–18 (5.2–5.4); решения ведущего; overflow-решение v1.2 (c).
**База слоя:** `a2a05c66` (принятый c), ветка `l02-02`, worktree `.course-tools/work/l02-02`.
**Коммиты слоя d:** `fe347eda` (кодер: TOC-флаги 9 ячеек, [32] без «Где ошибаются»,
`env/build.py`/`env/js/read.js`/ENV40, тесты/реестры/отчёт кодера), `b0bf5ba0` (тестер:
`reports/tester-L02-02d.md` +220 и усиление DOM TOC-проверки в `tests/test_L02_02d.py` +8/−2),
`bf946f01` (минимальная доработка: в `allowed` boundary-тестов 02b/02c добавлен
`reports/tester-L02-02d.md`, ровно 2 строки). **HEAD ветки = `bf946f01`.** **Вердикт: ПРИНЯТО
(PASS), слой L02-02d — accepted/done.** L02-02 в целом in progress (e/f/z впереди); main/Teacher/
student/Lectoria не трогались; перенос/merge — только в z; коммитов оркестратора нет.

## 1. История приёмки: первый прогон — rework, затем PASS

- **Первичная проверка на HEAD `b0bf5ba0`:** самостоятельный запуск оркестратора
  `pytest tests/test_L02_02d.py tests/test_L02_02c.py tests/test_L02_02b.py tests/test_L02_02a.py
  tests/test_L02_01a.py … tests/test_L02_01h.py -q` дал **2 failed, 59 passed in 39.14s**:
  * `test_L02_02b.py::test_l02_02b_05_boundaries_and_reports` — `tests/test_L02_02b.py:301:
    AssertionError: ['reports/tester-L02-02d.md'] == []`;
  * `test_L02_02c.py::test_l02_02c_05_boundaries_and_reports` — `tests/test_L02_02c.py:301:
    AssertionError: ['reports/tester-L02-02d.md'] == []`.
  Причина: в `allowed` обоих boundary-тестов был добавлен `reports/coder-L02-02d.md`, но не
  `reports/tester-L02-02d.md`, который стал отслеживаемым файлом после коммита тестера
  `b0bf5ba0` и закономерно попадал в `git diff --name-only BASE_B/BASE_C`. Отчёт тестера о
  «61 passed» относился к прогону до попадания его собственного отчёта в diff. Слой был
  возвращён на доработку (`reports/orchestrator-L02-02d.md` от 2027-01-02, первая редакция);
  d — rework, база e не подтверждалась.
- **Доработка `bf946f01`:** `git show --stat bf946f01` — только `tests/test_L02_02b.py` (2 строки:
  1 замена) и `tests/test_L02_02c.py` (2 строки: 1 замена); `git diff --name-status
  b0bf5ba0..bf946f01` — ровно `M tests/test_L02_02b.py`, `M tests/test_L02_02c.py`. Диффом
  проверено: в `allowed` каждого из двух тестов добавлен ровно `'reports/tester-L02-02d.md'`
  (рядом с `'reports/coder-L02-02d.md'`), прочих изменений нет; ослабления проверок нет.
- **Повторная проверка оркестратора на HEAD `bf946f01`:**
  `pytest tests/test_L02_02d.py tests/test_L02_02c.py tests/test_L02_02b.py tests/test_L02_02a.py
  tests/test_L02_01a.py … tests/test_L02_01h.py -q` → **61 passed in 43.37s**. Оба ранее
  падавших boundary-теста зелёные; целевой контур полностью зелёный. Блокер снят.
- **Production после `fe347eda` не менялся:** `git diff --name-status fe347eda..bf946f01` —
  ровно четыре пути: `A reports/tester-L02-02d.md`, `M tests/test_L02_02d.py` (DOM TOC-усиление
  тестера), `M tests/test_L02_02b.py`, `M tests/test_L02_02c.py` (allowed). Ноутбук, env,
  реестры, отчёты кодера/тестера не менялись после `fe347eda`; код/выводы/PNG/интерфейс — нет.

## 2. Что проверено по существу (отчёты/дифф/аудит)

1. Прочитаны `reports/coder-L02-02d.md`, `reports/tester-L02-02d.md` (220 строк). Коммит
   тестера `b0bf5ba0`: `reports/tester-L02-02d.md` (+220) и `tests/test_L02_02d.py` (+8/−2) —
   заменена no-op строка `assert ... or True` на реальные проверки DOM TOC: `#toc a` == `TOC25`,
   отсутствие 9 скрытых заголовков в `#toc`, соседство «Типы метрик» → «Матрица ошибок…»,
   сохранены проверки контента [32]/[34]/[53]/[93]. Усиление покрытия правильное; production/
   реестры тестером не менялись.
2. Дифф `a2a05c66..fe347eda` — 22 разрешённых пути: ноутбук 02, `env/build.py`,
   `env/js/read.js`, `reports/coder-L02-02d.md`, `tests/l0201_registry.json`,
   `tests/p106_registry.json`, `tests/test_AI_core_untouched.py`, `tests/test_ENV40.py`,
   `tests/test_L02_01a…h.py`, `tests/test_L02_02b.py`, `tests/test_L02_02c.py`, новый
   `tests/test_L02_02d.py`, `tests/test_P1_04_lecture.py`, `tests/test_P1_05_lecture.py`,
   `tests/test_P1_07_lecture.py`. `practice-kit/figures/assets/README/docs/refs.toml/другие
   лекции` не менялись. Итоговый дифф `a2a05c66..bf946f01` = те же 22 пути + отчёт тестера + три
   тестовых файла (02b/02c allowed, 02d DOM TOC).
3. **INV-L02-02D-01 — metadata.toc=false ровно у 9:** подтверждён (`test_l02_02d_01_toc_flags_9`,
   структура/аудит тестера): id/индексы c — [32] `l02-delta-method`, [34] `pfZpt4kjjeJj`,
   [36] `rfatG62ejbxw`, [53] `OzbHpIzQUOvs`, [60] `A-r6XjYfUTiB`, [70] `JzbqcXGjUnYb`,
   [77] `ctYfLI8rUO9H`, [88] `qyv9t7hDUztC`, [93] `b14-func-md`; metadata у всех девяти ровно
   `{"id": ..., "toc": false}`; у остальных 118 metadata совпадает с c; id/type/order/outputs/
   execution_count всех 127 равны c; 127 cells/29 slides/23 code/2 interact [42]/[48] — как c.
4. **INV-L02-02D-02 — [32] target:** подтверждён (`test_l02_02d_02_cell32_target`): source [32]
   получен из c удалением ровно `[#### Где ошибаются … **Когда дельта-метод работает плохо:**)`;
   len **9757**, sha256 **`ea2d66d39af9bd3e2c1189b9459975ed4cdc973e33f7c27955b3ca960c9fbdf7`**;
   source изменён относительно c только у [32]; нет «Где ошибаются»/«Считать события (сессии,
   заказы, показы)»; сохранены «Когда дельта-метод работает плохо:» + 3 bullet (нелинейность/
   знаменатель/малая выборка), `#### Условия применимости и проверка`, «**Рецепт.**», «**Главные
   выводы**»; ровно 4 `####` в порядке «Сквозной пример…», «Эффект между группами», «Таблица
   «Когда какой метод»», «Условия применимости и проверка»; 8 display-формул; `<details open>`=1,
   внутренний `<details>`=1; 7 refs-заголовков `refs.toml` уникальны, `delta-example` — первый
   ATX [32]; [17] sha `e1b8f21f…a1de3`; [68] отсутствует; [18]/[22]/[31]/[33]/[42]/[48]/[97] не
   тронуты.
5. **INV-L02-02D-03 — env/build.py/read.js/ENV40:** подтверждён (`test_l02_02d_03_build_and_read_js`
   + ENV40 зелёный). `env/build.py`: только `toc = (cell.get('metadata') or {}).get('toc', True)`
   и `if toc is False: d['toc'] = False`; `schema_version=2`. `env/js/read.js::buildToc`: после
   `if (cell.type !== 'markdown') continue;` — комментарий и `if (cell.toc === false) continue;`;
   `anchorHeadings`/`renderCellList`/`relativeDepths`/CSS не менялись. `tests/test_ENV40.py`:
   `toc_entries` пропускает `toc is False`, JS-тест проверяет точную строку, `test_b_depth…`
   исключает toc-false из visible; ENV40 все зелёные; ENV06 — только baseline
   `ENV22_solution_head` (23 passed/1 failed вместе с ENV40). `l02.json`: 127 cells/29 slides,
   frames=0, `toc` ровно у 9 ids и все `false`, у 118 остальных поля нет.
6. **INV-L02-02D-04 — реестры/numcheck:** подтверждён (`test_l02_02d_04_registries` + аудит):
   l0201 — 127 cells; source sha изменён относительно c только у [32]; metadata sha изменён ровно у
   9 flagged id; notebook meta без изменений; `ported_outputs={}`; `l0201_problems==[]`; мутации
   ловятся; `P107_CELLS[("02","l02-delta-method")]` = `ea2d66d3…fbdf7`, `PsZii5EdGQID` hash b не
   менялся. p106: `changed` остался **54** (список c); cells[32] sha target; after 127/only_removed
   46/before 173; totals **1752/502**; l02 **127/29**; `visible_sha256`
   `7c34b5a86721fecd60d28469d85477b3a98c672764929a6f73223e3e5d6fc172`; `slides_sha256`
   `ce4115b4…6821` не изменился. `numcheck_before["02"]` — **13 ключей**, значения те же, что в c
   (OUs `["90"]`, PPG `["2.2","707816"]`, PsZii отсутствует); actual == registry.
7. **INV-L02-02D-05 — build/headless/DOM TOC/границы:** подтверждён (`test_l02_02d_05` с
   усиленными DOM-проверками + headless/structure audit): build rc0 **24/502**; env-check 24/24;
   headless 1258×802: `.cell` **124**; **14 боксов** в порядке c (`cell-19,23,40,44,49,59,67,76,
   84,87,92,98,102,113`), label+1 `<p>`; 21 codeBlock; 34 `.katex-display`; **overflow ровно
   `[('cell-32',955,874), ('cell-46',994,906)]`** (direct-customer exception c/d; [46] не менялся,
   третьего нет); 5 таблиц; 2 `.cell-interactive` [42]/[48]; frames/ranges=0; kernel-URL=0;
   ошибок загрузки кроме favicon нет.
   **DOM TOC `#toc a`: ровно 25 пунктов в порядке §5:** «02. Введение…», «Идеальное тестирование»,
   «Ключевая идея РКИ», «Почему РКИ — золотой стандарт», «Пайплайн тестирования гипотез», «Виды
   тестов», «Цель тестирования», «Superiority Tests (тест на превосходство)», «Направленность
   альтернативной гипотезы», «Стратегия проведения», «Формализация A/B тестирования», «Типы
   метрик», **«Матрица ошибок (Confusion matrix), ошибки 1 и 2 рода»**, «MDE & sample size
   calculation», «Статистические критерии», «Параметрические тесты», «Непараметрические тесты»,
   «Проверка корректности критерия», «Основные проблемы тестов», «Проблема подглядывания (peeking
   problem)», «Несоблюдение требований RCT», «Итоги», «Проверьте себя», «Задание», «Источники»;
   после «Типы метрик» сразу «Матрица ошибок…»; 9 скрытых/служебных пунктов в TOC отсутствуют
   («Сквозной пример…», «Код для демонстрации», «Объяснение», `$z$-тест`, `$t$-тест`,
   `$\chi^2$-тест`, «Mann–Whitney $U$ test», «Бутстреп», «Функция: сравнение двух групп по своему
   логу»); их контент и якоря в DOM остаются ([32] len≈9942, [34], [36], [53], [60], [70], [77],
   [88], [93] видны); [32] innerText без «Где ошибаются»/«Считать события…», с «Когда дельта-метод
   работает плохо», «нелинейна», «знаменатель близок к нулю», «выборка мала», «Условия
   применимости и проверка», «Рецепт», «Главные выводы»; [17] начинается «Три типа тестов по
   цели:» с тремя заголовками S/NI/E; в body отсутствуют Futility/бесперспективность/дубль NI/
   «Конец первой пары»/«Вторая пара начинается»/Run before/Run All Above/SEED_B12A_02; видны
   21.4%/Итоги/SEED_TASK; [97] `details.code-block` раскрывается (`def plot_effects`), [107] 2
   `<img>`, [110] GIF с точным alt/width, [111] 1 `<img>`, [122] 4 `<details>`, [125] summary
   «Разбор»; `refs.toml` не менялся.
   Границы: `git diff --name-only` — только разрешённые файлы (§2.2 + отчёт тестера + правки
   тестов 02b/02c/02d); `practice-kit`, `figures`, `assets`, README, docs, refs.toml не менялись;
   других лекций/кода/outputs/PNG нет; слой не влит; push нет.

## 3. Baseline и ограничения

- Тестером на d (кроме исправленного boundary-блокера): P1_04/05/07_lecture — **11 passed**;
  P1-стражи (6 файлов) — **35 passed/1 failed** (`P1_07_teacher::test_i2_refs_table…`, baseline
  PF-00); AI-core с `core.longpaths` — **16 passed/1 failed** (`test_inv_1_core_bytes_equal_base`,
  baseline); P1_06 fast — **12 passed/4 failed** (baseline: cells_registry 03, reading_model l03,
  p106_p105_refs, practices_untouched); Q17 target — **1 passed**; ENV01E — только давний F7
  workflow; ENV40 зелёный; ENV06 — baseline `ENV22_solution_head`. Новых смысловых падений нет;
  целевой контур после `bf946f01` — 61 passed (проверено оркестратором).
- P1_05/P1_07/AI-core/Q17 в d не ослаблялись: P1_05/P1_07 адаптированы под удалённую секцию/4 ATX
  и `toc:false` у [32], AI-core P107_CELLS обновлён только для [32], P1_04 protected-список
  адаптирован; остальные проверки сохранены. Tester усилил DOM TOC вместо no-op — принято.
- Slow/fresh не запускались; Lectoria/Teacher/student не проверялись/не синхронизировались — z;
  push не выполнялся. **main HTC** на момент проверки — `94f257d0` (PF-2-4; включает
  PF-2-1/2-2/2-3/P2-01), чист; `b9eccc08` — предок main; `git diff b9eccc08..main` по лекции 02,
  l0201/p106, `tests/test_L02_*`, `test_ENV40`, `test_P1_0[57]_lecture`,
  `test_AI_core_untouched`, `env/build.py`, `env/js/read.js` — пуст; L02-файлы не затронуты; ветка
  `l02-02` не влита в main; перенос/merge — только в z.

## 4. Состояние и база следующего слоя

- **L02-02d: accepted/done (PASS)**, коммиты `fe347eda` (кодер), `b0bf5ba0` (тестер: отчёт +
  DOM TOC-усиление), `bf946f01` (allowed-правка boundary-тестов 02b/02c). **HEAD ветки `l02-02` =
  `bf946f01`.** L02-02 в целом in progress.
- **База L02-02e подтверждена: `bf946f01`.** После `fe347eda` production не менялся: между
  `fe347eda` и `bf946f01` — только `reports/tester-L02-02d.md` (A), `tests/test_L02_02d.py` (M,
  DOM TOC-усиление), `tests/test_L02_02b.py` и `tests/test_L02_02c.py` (M, allowed-строки).
  Ноутбук/env/реестры/остальные тесты/код/выводы/PNG не менялись. `specs/L02-02e.md` обновлена
  до **v1.2**: `BASE_E = bf946f01`, примечание о тест-коммитах/доработке; требования e не
  менялись.
- **L02-02e** — v1.2 ready (база `bf946f01`; overflow в e ровно `{cell-32, cell-47}` — 955/874;
  994/906); **L02-02f** v1.1 ready; **L02-02z** v1.0 ready. План `specs/L02-02.md` v2.2; a–d
  accepted/done; e/f/z не реализованы. main `94f257d0` — L02-файлы не затронуты; a–d не влиты;
  z — позже.

## 5. Итог

**L02-02d — ПРИНЯТО (PASS), accepted/done.** Первичный блокер (boundary-тесты 02b/02c не
разрешали `reports/tester-L02-02d.md`; 59 passed/2 failed на `b0bf5ba0`) устранён коммитом
`bf946f01`, изменившим ровно две строки allowed; повторный самостоятельный прогон оркестратора —
**61 passed in 43.37s**. Все INV-L02-02D-01…05 подтверждены отчётами/диффом/аудитом: 9
`metadata.toc=false`, [32] target len9757 sha `ea2d66d3…fbdf7`, build.py/read.js/ENV40, DOM TOC
ровно 25 с 9 скрытыми пунктами, headless `.cell` 124/14 боксов/21 codeBlock/34 katex/5 таблиц/2
интерактива, overflow ровно `[('cell-32',955,874),('cell-46',994,906)]`, l0201 127/p106 changed
54/totals 1752/502/l02 127/29/numcheck 13, build 24/502/env 24/24; тест-коммиты добавляли только
отчёт/тесты; production после `fe347eda` не менялся. **База L02-02e — `bf946f01`**; спека e
v1.2 готова к передаче в реализацию. Открытых вопросов нет.
