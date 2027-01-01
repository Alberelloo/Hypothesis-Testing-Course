# PLAN-REG-2 — отчёт кодера B1 (REG-2, тесты под новый порядок)

Ветка **`PLAN-REG-2`**, worktree `.course-tools/work/p111-reg2` от `main` `a67de6f4` (PLAN-REG-1).
Спека: `specs/PLAN-REG.md` v1.1 (§1 Р-3/Р-7, §2, §6 волна REG-2, I2–I4). Не push.

## Что сделано

### Тесты, переписанные под новый порядок/имена

- **`tests/test_B03.py`** (главное, Р-3):
  - `ORDER_EXPECTED` — 6 кортежей по §2 PLAN-REG: M1 «Основы A/B тестов» (01→02→П1), M2
    «Множественное тестирование гипотез» (04→08→П2), M3 «Подробнее о компонентах тестов»
    (05→03→06→07→П3), M4 «Последовательные дизайны» (09→10→П4), M5 «Альтернативные дизайны»
    (11→13→П5→14→15→12→П6), M6 «Культура экспериментов» (16→17→П7);
  - `DEPS_EXPECTED`: П5 ← {13} (Байес), П6 ← {12} (кластеры);
  - `INSIDE_MODULE_EXCEPTIONS` удалён; `inv2_problems` переписан: правило «семинар после всех своих
    опор (deps)», «семинар в своём модуле», «П7 последний»; правило «семинары подряд в конце модуля»
    и исключение B13-P6 отменены (Р-3). Отрицательные примеры детектора — `p5_before_13`,
    `p6_before_12`, `p7_not_last`, `p5_wrong_module`;
  - `KNOWN_FORWARD` пересчитан прогоном `forward_report(None)` на новом порядке: **43 ссылки вперёд**
    (было 35 в списке): их 43, все с маркером, `failures == []`; порог INV-3 `>= 25` выполняется
    (число печатается в логе теста). Из старого списка ушли 01→П1, 03→04, 03→05, 03→П2, 12→15,
    добавилась П5→12;
  - `THEME_NAME_EXPECTED` → 6 новых имён (равны именам модулей PLAN);
  - контрольная пара INV-3 01→П1 (ячейка 78 лекции 01) удалена вместе с переписанной лекцией 01
    (L01-04); заменена живой парой **02→П1** (`test_inv_3_control_pair_02_to_P1`);
  - `test_inv_1_*`, `test_inv_4_*`, `test_inv_5_*` — на новых POS/MODULE_OF (NUMBERING от REG-1).
- **`tests/test_B02.py`** — `TARGET` П5/П6 после смены номеров: П5 «Байесовские» опора 13,
  П6 «Кластерные» опора 12.
- **`tests/test_B01.py`** — `ALLOW` дополнен двумя точными фрагментами лекции 01 («перцентильного
  (0.94, 1.07) шириной 0.13», «кластерный — 1.05: 95% ДИ») — это числа вывода переписанной лекции
  01 (L01-04), не номера занятий; без них `test_B03::test_inv_6_b01_b02_green` красный.
- **`tests/test_ENV56.py`** — `THEMES` (6 имён), `DEPS` П5↔П6, новый «Рекомендуемый порядок» в
  `test_env174_route_linear_and_culture_last`, `len(card)==6`, `subgraph==6`; `DISPLAY` + П2;
  `test_env174_tables_match_presentation_and_folder_links`: строки презентации переставлены под
  новые номера (П5=Байес, П6=кластеры), имя П2 — после В-6 (`PRAC_TITLE_V6`).
- **`tests/test_ENV56b.py`** — «по шести темам», `M1..M6` (range(1,7)).
- **`tests/test_ENV56c.py`** — тот же сдвиг строк презентации + `reader_title` (01 → «01. Бутстреп»,
  П2 → имя В-6); порядок строк `click` в README REG-1 не совпадает с порядком узлов карты —
  сверка по множеству (покрытие), не по порядку; `subgraph==6`.
- **`tests/test_ENV60.py`** — `DEPS` П5↔П6.
- **`tests/test_B07a.py`** — `p7[2] == "M6"` (П7 в M6; остальные ожидания ADR 0004 не тронуты —
  ADR 0004 исторический).
- **`tests/test_ENV37.py`** — два теста кластерной практики (бывш. П5 → новая П6): `П5`→`П6`
  (папка/практика), `practice П5`→`practice П6` в выводе `--check`.
- **`tests/test_ENV37b.py`** — `P5_FOLDER`/`P6_FOLDER` теперь смотрят на новые папки (P5 = кластерная
  = `П6. …`, P6 = байесовская = `П5. …`), семантика ожиданий прежняя.
- **`practice-kit/kit/export.py`** — шаблон README репозитория читки: «карта прохождения **по шести
  темам**» в двух местах (807, 820; замечание кодера); `tests/test_ENV34e_b.py` — соответствующая
  строка ожидания.

### Вне объёма / осталось красным

После правок зелёные: `test_B03.py` (кроме входящего в него subprocess-`test_inv_6_b01_b02_green`,
он зелёный при `PYTHONUTF8=1`), `test_B01.py`, `test_B02.py`, `test_ENV56.py`, `test_ENV56b.py`,
`test_ENV56c.py`, `test_ENV60.py`, `test_B07a.py`, `test_P1_10_teacher.py`.

Остались красными (в основном — прямое следствие переименования П5↔П6/нового порядка, но объём
сел за край тайм-бокса; **не доведено**):

- `tests/test_B13_P5.py` (29) и `tests/test_B13_P6.py` (32) — внутри тестов старые имена/номера
  практик, пути папок, строки «10 → 11 → 12 → П5 → 13», M5/M6, ADR-ревизии и т.п. Нужен
  систематический свап П5↔П6 в семантике (и правка модульных строк);
- `tests/test_AI_01.py` (3), `tests/test_AI_02.py` (1), `tests/test_AI_12.py` (5) — старые пути
  папок П5/П6 и порядок `course_order`; ВАЖНО: `bank/05a-p5-clusters.md`, `bank/05b-p6-bayes.md`,
  `bank/index.md` в REG-1 **не переименованы** (внутри банка остались «Разминка к П5 (кластеры)» и
  ссылки на старые папки) — это дыра REG-1 (в §4 банк не значился), тестами не лечится;
- `tests/test_ENV08.py` (18) — `_p5_folder()` и slug `p5` привязаны к кластерной практике (текла
  — теперь П6); нужен перенос семантики на p6/новые пути;
- `tests/test_ENV37.py` — 2 осталось: `conv.table_spec('П6', …)` и `--check` на новой П6 не находят
  `assignments.csv`/`orders.csv`: **`env/schema_convert.py` (CONV_TABLE/TRUTH_META) REG-1 не
  переставил** (П5 всё ещё = кластерная карта) — это код, не тест, в §4 не значился; нужна
  правка `env/schema_convert.py` (свап ключей П5↔П6) или отдельное решение lead;
- `tests/test_ENV37b.py::test_env37b_generators_reproduce_committed_data` — падало и на родителе
  до REG-1 (см. ниже);
- **предсуществующие (были красными на `a67de6f4^` до REG-1 — прогнан тот же список тестов на
  родительском worktree: 16 failed, 523 passed)**: `test_V1.py` — 4 теста (корпус растра 189≠192,
  из-за L01-04); `test_ENV01.py` — 2 (whitelist диффа); `test_B13h.py` — 1 (untracked/pytest tmp);
  `test_B13_P5.py` — 2 (`generator_reproducible_bytes`, `generator_runs_c0_c5`);
  `test_AI_12.py` — 2 (`end_to_end`); `test_ENV08.py` — 1 (`ENV29_part1_generator_reproducible`);
  `test_ENV37b.py` — 1 (`generators_reproduce_committed_data`). Эти не чинились — вне объёма.
- `tests/test_ENV34e_b.py` — поправлено ожидание строки шаблона, отдельно не перегонялось.
- `tests/test_ENV56*` — зелёные (прогон до/после точечных правок).
- Прочее: `tests/test_P1_10_teacher.py` зелёный.

## Как гонял

`$env:PYTHONUTF8='1'` (без него часть тестов, читающих `subprocess(..., text=True)` без encoding,
падает на Windows cp1251 — `test_B03::test_inv_6_b01_b02_green`, `test_B01::inv_8/inv_11`).

- `pytest tests/test_B03.py` → 22 passed (после этого `test_inv_6_b01_b02_green` — 1 passed
  вместе с B01/B02 при PYTHONUTF8=1).
- `pytest tests/test_B01.py tests/test_B03.py::test_inv_6_b01_b02_green` → 470 passed, 3 skipped.
- `pytest tests/test_ENV56.py tests/test_ENV56b.py tests/test_ENV56c.py` → 93 passed, затем
  точечно 3 passed (после 2-й правки).
- `pytest tests/test_ENV60.py tests/test_B07a.py` → 126 passed.
- `pytest tests/test_ENV37.py tests/test_ENV37b.py` → 37 passed, 3 failed (см. выше).
- родитель `a67de6f4^` (тот же список 18 файлов): 16 failed, 523 passed — отсюда список
  предсуществующего.

## Догон (второй коммит в PLAN-REG-2, по указанию lead)

Сделано после первого коммита:

- **`env/schema_convert.py`** — свап ключей `П5`↔`П6` в `CONV_TABLE` и `TRUTH_META` (4 ключа):
  теперь П5 = Байесовские (users.csv/second_run.csv/plan.csv/truth.csv), П6 = Кластерные
  (assignments.csv/orders.csv/truth.csv). `tests/test_ENV37.py` — в `test_env37_convert_table_is_idempotent`
  `'П6'`→`'П5'` (эталон для Байеса). Итог: `pytest tests/test_ENV37.py` → **22 passed**.
- **Банк разминок** (дыра REG-1): `bank/05a-p5-clusters.md` — H1 «к П6…», `[П6](URL новой папки
  П6. Кластерные…)`; `bank/05b-p6-bayes.md` — H1 «к П5…», `[П5](URL новой папки П5. Байесовские…)`;
  `bank/index.md` — строки 05a/05b (заголовки, ссылки, URL) на новые номера, хвостовая фраза про
  нумерацию переписана (П5 — после 13, П6 — после 12). `tests/test_AI_01.py` — H1/SEM_FOLDER/regex
  на П6, порядок: `order.index("12") < order.index("П6") < order.index("16")`, «late» — П6;
  `tests/test_AI_02.py` — H1/SEM_FOLDER/regex на П5, `S["seminar"]=="П5"`, late — П5.
  Итог: `pytest tests/test_AI_01.py tests/test_AI_02.py` → **32 passed**.
- **`tests/test_ENV08.py`** — сквозная замена `p5`→`p6` и `П5`→`П6` (слаг/хендаут/путь папки
  кластерной практики теперь П6; в файле не было строк, где встречаются оба номера).
  Итог: **25 passed, 1 failed** — `test_ENV29_part1_generator_reproducible` (предсуществующее,
  было на родителе).
- **`tests/test_B13_P5.py` / `tests/test_B13_P6.py`** — механический свап `П5`↔`П6` в тексте
  (семантика прежняя: B13_P5 = кластерная, B13_P6 = байесовская).
  Итог: `test_B13_P5.py` → **25 passed, 8 failed**; `test_B13_P6.py` → **36 passed, 9 failed + 2 errors**
  (было 0 passed / 29 и 32 failed).
  Осталось (не доведено): исторические проверки — `test_inv_6_hours_canon_transitional_state`
  (KeyError на старом `hours_canon` ревизии), `test_inv_6_reserved_seminars_is_p6`,
  `test_adr_0004_revision_*` (ADR 0004 не переписывался — исторический), `test_inv_6_course_readme_row_*`,
  `test_inv_6_plan_row_*` (цифровые номера строк «| 5 |»/«| 6 |» и порядок «→» после свапа букв не
  переставлены), `test_inv_5_course_readme_row_p6_and_hours_pair`, `test_inv_3_generate_*`
  (`KeyError` ключей truth после свапа) и `test_detectors_*`; плюс предсуществующие
  `test_inv_2a_generator_reproducible_bytes`, `test_inv_3_generator_runs_c0_c5`.
- Предсуществующие (V1, ENV01, B13h, generators_reproduce) — не трогались.

### Прогоны догона (PYTHONUTF8=1)

- `pytest tests/test_ENV37.py -q` → 22 passed.
- `pytest tests/test_AI_01.py tests/test_AI_02.py -q` → 32 passed.
- `pytest tests/test_ENV08.py -q` → 25 passed, 1 failed (предсуществующее).
- `pytest tests/test_B13_P5.py -q` → 25 passed, 8 failed; `tests/test_B13_P6.py -q` → 36 passed,
  9 failed, 2 errors.
- `tests/test_ENV37b.py` — 1 failed (`generators_reproduce_committed_data`, предсуществующее).
