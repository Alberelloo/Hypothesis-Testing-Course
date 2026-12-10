# coder-ENV-09e (часть 1) — сторожа Q17 и ядра на базе после перевыполнения

- Границы: только `tests/test_Q17.py`, `tests/test_AI_core_untouched.py` и этот отчёт. Ноутбуки, `env/**`, `figures/**`,
  прочие тесты, спеки и ADR не тронуты. Пропусков, xfail и допусков нет (specs/ENV-09 R3, R5).
- База сравнения: `d74dd70` (AI-04), ревизии Q17 — как в `test_Q17.py`. Числа ниже — вывод одноразового скрипта
  (вне репозитория; считает через предикаты самих сторожей на `git show HEAD`), полный вывод — в приложении.

## Почему краснели (до правки, Docker, `-m "not slow"`)

`2 failed, 40 passed, 2 deselected`:
- `test_Q17.py::test_q17_cells_on_head_equal_q17_rev` — `['b12a-02-task'] == []`;
- `test_AI_core_untouched.py::test_inv_1_core_bytes_equal_base` — «файл изменён» у `lecture.ipynb` л01–л08.

Причина не дефект, а законные правки ENV-09 (ADR 0036 D5/D7/D8): `b12a-02-task` отличается от ревизии Q17 только
ключом `outputs` (текст вывода тот же, 218 символов; список `text` потока перерезан 5 строк → 1) — коммит
`9fe7f02 ENV-09b-02: фигуры и сверка чисел (л02)`; `b12a-02-task-review` и `gen032` ревизии равны. Ядро против базы:
142 code-ячейки с изменёнными только `outputs`, 8 строк `SEED` (по одной в первой code-ячейке л01–л08), 4 строки явного
сида вызова в л01 (`np.random.seed(SEED)`, `random.seed(SEED)`, `seed=SEED,` ×2 — класс `seed`, ADR 0036 D5,
specs/ENV-09 «Границы»), 3 markdown-ячейки л07 с изменёнными только числами, иных отличий 0; П1, П2 — 0 отличий.
Состав ячеек (90/115/71/87/81/80/49/133/51/54), порядок, `id`, `metadata` и `execution_count` — как на базе.

## 1. `tests/test_Q17.py` — слой ENV-09 по правилу дрейфа (ADR 0028, прецедент B22/Q21/Q08)

- `LATER_EDITS = {(LEC02, TASK): "ENV-09b"}` — единственная запись: `9fe7f02` перенёс `outputs` ячейки `b12a-02-task`.
  Для `b12a-02-task-review` (л02) и `gen032` (л06) записей нет — они равны ревизии; мёртвые записи запрещены.
- Эффективная ячейка (`_effective_cell`): версия из самого позднего коммита задач цепочки (задача ячейки `Q17` +
  семейство `ENV-09a…e`, темы «<task>: …» / «<task>-<блок>: …»), достижимого из `Q17_LATER_FROM` (по умолчанию HEAD),
  если он новее ревизии; иначе — ревизия. Ячейка без записи сравнивается с ревизией напрямую.
- `test_q17_cells_on_head_equal_q17_rev`: сравнение строгое (`!=` по JSON целиком) сохранено. Детекторы в тесте —
  подмена `outputs` в копии каждой из трёх ячеек (для markdown-разбора — числа в `source`) даёт красный с её именем.
- Защиты записи — `test_q17_later_edits_keep_source_and_are_live` (`_later_edit_errors`):
  1) запись называет задачу, чей коммит — последний в цепочке ячейки и новее ревизии;
  2) версия исключения отличается от ревизии только `outputs` и целой строкой `SEED` (markdown — только числами);
     `source` (построчно), `metadata`, `id`, `execution_count` и прочие ключи равны; строк `SEED` не более одной сверх базы;
  3) запись живая: без неё ячейка на HEAD отличается от ревизии.
  Детекторы в памяти: лишняя строка `source` → красный; правка `metadata` → красный; вторая строка `SEED` → красный;
  одна строка `SEED` → зелёный. Настоящий детектор: `Q17_LATER_FROM=fdb97d3` (родитель `9fe7f02`) →
  `test_q17_cells_on_head_equal_q17_rev` красный `['b12a-02-task'] == []` (прогон на хосте, 2 failed / без env 2 passed).
- Поведение на будущее: если поздний коммит семейства `ENV-09a…e` снова тронет л02/л06, эффективная ячейка берётся
  из него; запись `LATER_EDITS` обязана называть задачу этого коммита (иначе красный «запись называет …, а последнее
  изменение сделал <sha>»), а если ячейка изменилась — защита (2) проверит её отличие от ревизии. Правка ячейки
  коммитом вне цепочки (не `Q17`, не ENV-09a…e) остаётся красной без возможности «записать исключение».
- Не менялись: INV-1…INV-7, R2-INV-1…7, `ALLOWED`/`ALLOWED_RE`, таймаут 5400. У `_cell` добавлен необязательный
  параметр `path` (по умолчанию л02) — прежние вызовы работают как раньше.

## 2. `tests/test_AI_core_untouched.py` — правило «только разрешённое» вместо побайтного

`core_files_errors` (критерий 1; имя теста `test_inv_1_core_bytes_equal_base` сохранено — по нему ссылаются ADR 0036
и specs/AI-04, docstring переписан):
- новых и удалённых файлов нет (переименованный ноутбук = удалённый + новый); всё, кроме ноутбуков занятия, побайтно
  равно базе (blob-oid);
- ноутбук (`_notebook_errors`): ключи уровня ноутбука (`metadata`, `nbformat`, `nbformat_minor`) равны; ячейки —
  то же число, порядок, `id`, тип; в каждой ячейке все ключи, кроме `outputs` и `source`, равны базе (`metadata`,
  `execution_count`); raw — побайтно; markdown — `source` равен после маски чисел (`\d+(?:[.,]\d+)?`, та же маска,
  что в INV-2 `test_Q17`);
- source code-ячейки (`_code_source_errors`, построчно): всё, кроме целых строк `SEED = <целое>` (с комментарием) и
  строк явного сида вызова, построчно равно базе. `SEED` — только в первой code-ячейке, не более одной, строка базы
  не изменена и не удалена. Явный сид вызова — закрытый список целых строк только с именем `SEED`
  (`np.random.seed(SEED)`, `numpy.random.seed(SEED)`, `random.seed(SEED)`, `seed=SEED,`, `random_seed=SEED,`),
  только добавление (строки базы не удаляются), и только вне ядра ADR 0036; для 03, 07, П1, П2 — жёстко.
- Детекторы (мутации во временных копиях лекций 03 — ядро, 01 — вне ядра; `git archive HEAD`; нетронутая копия
  проходит — `test_env09_pristine_copies_pass`):
  - `test_neg_env09_seed_predicate_unit` — предикат на ручных ячейках: изменить/удалить/задублировать `SEED`; `SEED`
    вне первой code-ячейки; `np.random.seed(SEED)` в ядре; удаление строки сида базы; `np.random.seed(7)`,
    `seed=SEED, ci=None`, `np.random.seed(SEED); x = 1`, `my.seed(SEED)`, `SEED = 2026; x = 1` — красный;
  - `test_neg_env09_source_outside_seed` — строка кода в первой и в последней code-ячейке;
  - `test_neg_env09_seed_line_outside_first_cell`, `test_neg_env09_seed_call_core_vs_noncore` (л03 — красный, л01 — зелёный);
  - `test_neg_env09_cells_and_metadata` — `metadata` ячейки и ноутбука, новый ключ ноутбука, `execution_count`, `id`,
    тип, добавление, удаление и перестановка ячеек;
  - `test_neg_env09_markdown_only_numbers` — числа зелёные, слово красное;
  - `test_pos_env09_allowed_edits_on_base_copy` — положительный контроль на копии базы: ровно разрешённый набор
    проходит, он же плюс строка кода — красный;
  - `test_neg_6_core_p1_changed_and_added` дополнен переименованием ноутбука.
- Прочие предикаты файла (solution/assert, П3/П4, CSV, генераторы, часы) не менялись.

## Прогоны

- Рабочее дерево (Docker `course-tests:latest`, bind mount), `-m "not slow"`: `51 passed, 2 deselected in 446.56s`
  (было `2 failed, 40 passed`); 2 deselected — slow-тесты Q17 (INV-5, R2-INV-4).
- Полная команда из задания — на чистой локальной копии (дерево грязное от параллельных агентов): `git clone
  -c core.autocrlf=false` HEAD `f095989` + два изменённых файла (`git status` в копии: только они).

  Хвост (`docker run --rm -v <копия>:/work course-tests:latest python -m pytest tests/test_Q17.py
  tests/test_AI_core_untouched.py -q`):

  ```
  E           subprocess.TimeoutExpired: Command '[... '-m', 'pytest', 'tests', '-q', '-m', 'not', 'slow', '--ignore=tests/test_Q17.py', '-p', 'no:cacheprovider']' timed out after 5400 seconds
  ...
  E       AssertionError: нет /work/.venv-tests/bin/python
  ...
  FAILED tests/test_Q17.py::test_inv_5_not_slow_suite_has_no_named_reds - subpr...
  FAILED tests/test_Q17.py::test_r2_inv_4_q08_slow_06_green_and_detector_red - ...
  2 failed, 51 passed in 5539.82s (1:32:19)
  ```

  Оба красных — slow-тесты Q17, оба не связаны с правкой (все 51 не-slow тест зелёные, в том числе 8 новых
  `test_*env09_*` и оба переведённых сторожа):
  - INV-5 — вложенный полный не-slow набор не уложился в 5400 с: машина делилась с 4–7 чужими контейнерами
    `course-tests` (на 84-й минуте вложенный прогон был ещё в тройных вложенных наборах `test_B17site`, B01…B29);
    прецедент на свободной машине — 2644 с (docs/PROGRESS.md, Q17 ревизия 2). Моя правка добавляет в набор
    ≈10 с (8 тестов с `git archive` и мутациями);
  - R2-INV-4 — `test_Q08._execute_nb` требует POSIX-venv `/work/.venv-tests/bin/python`; его нет ни в образе, ни в
    mount (хостовый `.venv-tests` — Windows, `Scripts/`). Тот же тест на чистой копии HEAD `f095989` **без** моих
    файлов (stash → прогон → pop) падает так же: `1 failed, 15 deselected in 4.17s`.
- Соседние файлы, читающие сторожа по имени/AST (Docker, та же копия, `-m "not slow"`): `test_meta_structure.py
  test_Q30.py test_Q31.py test_V2.py test_AI_29.py test_Q05.py test_B12a.py test_Q08.py` → `298 passed, 5 failed,
  9 deselected, 2 errors`. Все 7 — окружение образа, не правка: Q08 — `нет /work/.venv-tests/bin/python`; Q05 —
  «в корпусе есть импорты без распределения в файле: websocket (test_ENV02.py), runner (test_ENV09.py)» и сверка
  требований с базой. Те же 7 на чистом HEAD без моих файлов: `5 failed, 55 deselected, 2 errors`.
- Детектор живости на хосте (`.venv-tests`): `Q17_LATER_FROM=fdb97d3` → 2 failed (`['b12a-02-task'] == []`); без env — 2 passed.

## Приложение — вывод скрипта-свидетельства (чистая копия HEAD `f095989`)

```
HEAD f095989 base d74dd70

== Ядро: HEAD vs база, по ноутбукам (правило test_AI_core_untouched) ==
key nb cells | outputs-only | +SEED (первая code) | +seed-call | markdown числа | иных отличий | ошибок правила
     добавленные строки сида вызова: ячейка 3 (ipDNxaFQGN93), первая code: True: ['np.random.seed(SEED)', 'random.seed(SEED)']
     добавленные строки сида вызова: ячейка 13 (Gf7CoFW24qyR), первая code: False: ['seed=SEED,', 'seed=SEED,']
 01 lecture.ipynb   90 |  21 |   1 |   4 |   0 |   0 | 0  SEED в ячейках [(3, True, 'ipDNxaFQGN93')]
 02 lecture.ipynb  115 |  20 |   1 |   0 |   0 |   0 | 0  SEED в ячейках [(1, True, None)]
 03 lecture.ipynb   71 |  28 |   1 |   0 |   0 |   0 | 0  SEED в ячейках [(2, True, 'gen002')]
 04 lecture.ipynb   87 |  17 |   1 |   0 |   0 |   0 | 0  SEED в ячейках [(2, True, None)]
 05 lecture.ipynb   81 |  22 |   1 |   0 |   0 |   0 | 0  SEED в ячейках [(2, True, 'ca58aa370a30')]
 06 lecture.ipynb   80 |   6 |   1 |   0 |   0 |   0 | 0  SEED в ячейках [(2, True, 'imports')]
 07 lecture.ipynb   49 |   9 |   1 |   0 |   3 |   0 | 0  SEED в ячейках [(2, True, '71d329ac7fd8')]
 08 lecture.ipynb  133 |  19 |   1 |   0 |   0 |   0 | 0  SEED в ячейках [(2, True, '1SJ03tGlgZvo')]
 П1 practice.ipynb  51 |   0 |   0 |   0 |   0 |   0 | 0
 П2 practice.ipynb  54 |   0 |   0 |   0 |   0 |   0 | 0
ИТОГ {'out': 142, 'seed': 8, 'call': 4, 'md': 3, 'other': 0}

== Ячейки Q17: HEAD vs ревизии Q17 ==
b12a-02-task: отличается от ревизии по ключам ['outputs']; text вывода равен: True; строк text: 5/1; символов: 218/218; числа source равны: True; равна эффективной: True; запись: ENV-09b; последний коммит цепочки: 9fe7f02 ENV-09b-02: фигуры и сверка чисел (л02)
b12a-02-task-review: отличается от ревизии по ключам []; равна эффективной: True; запись: None
gen032: отличается от ревизии по ключам []; равна эффективной: True; запись: None; последний коммит цепочки: 7b7fb84 ENV-09a: пилот фигур — сид, SVG в двух темах, сверка чисел (л06)
ошибки слоя: []
без слоя (Q17_LATER_FROM=родитель 9fe7f02): ['b12a-02-task']
```

## Вне моих границ — форману

- `tests/README.md`: строка «История правок: ENV-09e» и абзац о `LATER_EDITS`/`Q17_LATER_FROM` в описании
  `test_Q17.py`; ревизия ADR 0028 (слой ENV-09a…e) — файлы не входили в границы.
- Значение `SEED` (2026, ровно одна строка) эти сторожа не проверяют — на HEAD это `SEED` первой code-ячейки против
  базы без `SEED`; значение и единственность закреплены за ENV-31.
- Вне ядра (л01) правило разрешает ровно то, что разрешил заказчик для класса `seed`; это шире формулировки
  «только SEED/outputs/числа» из постановки — иначе л01 красный при законных правках ENV-09a.
