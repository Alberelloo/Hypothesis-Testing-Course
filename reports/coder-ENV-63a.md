# ENV-63a — отчёт кодера: старый долг B-трека (красные не из волны ENV-55…ENV-62)

Ветка `autonomous-merged`, база `dc0ebf2` (ENV-01: белый список — отчёт ENV-62), дерево на старте чистое. Задание —
закрыть красные из `reports-local/full-fast-2026-12-17.log`, не относящиеся к волне ENV-55…62: ENV-38 (л08, R2 детектора
B04 INV-1), B04 INV-4 (П2 после ENV-37c), B07a (3), B29/B08 (1) и их каскады (B06a, B10d2, B11, B17a, B17b, B18).

Границы: не трогать `tests/test_Q*.py`, `test_V*.py`, `tests/test_AI_*.py` (кроме `test_AI_core_untouched.py`), `ai-track/**`,
`tests/test_ENV01.py`, `env/**`, `site/**`, часы. В дереве параллельно работали соседние агенты (незакоммиченные правки
`tests/test_Q08.py`, `test_Q05.py`, `test_V5.py`, `test_V8.py`, `test_AI_29.py`, `ai-track/**`) — они не трогались и не входили
в коммиты.

## 1. Что сделано

| № | Пункт | Файлы | Коммит |
|---|---|---|---|
| 1 | ENV-38: л08/11 `LVN8rbUz-P-P` — оборот «незначимо ⇒ безопасно» переформулирован; фигуры l08 пересобраны; слой sha256 `PINNED_EDITS_38` в стороже ядра (ADR 0042, дополнение «Слой ENV-38») | `1. Дизайн и анализ экспериментов/08. Графическое Тестирование/lecture.ipynb`, `figures/l08/manifest.json`, `tests/test_AI_core_untouched.py`, `docs/decisions/0042-core-text-edit-layer.md`, `tests/README.md` | `c203434` |
| 2 | ENV-63a: B04 INV-4 — эталон outputs П2 с звеном ENV-37c и его защита; B29 INV-5 — параметры снятых строк пререквизитов (ENV-56a); B07a — зависимости генератора П7, интерпретатор закреплённого окружения, «ленивое» решение под схему practice-data/1 | `tests/test_B04.py`, `tests/test_B29.py`, `tests/test_B07a.py`, `tests/test_AI_core_untouched.py` (детектор ENV-38), `tests/README.md` | `fae0265` |
| 3 | Отчёт (+ кавычка в ADR 0042) | `reports/coder-ENV-63a.md`, `docs/decisions/0042-core-text-edit-layer.md` | следующий за `fae0265` коммит темы ENV-63a |

## 2. По пунктам: диагноз → правка → почему инвариант не ослаблен

### 2.1 ENV-38 — `test_B04.py::test_inv_1_no_незначимо_безопасно_in_corpus` (инвариант ENV-149)

**Диагноз.** R2 (RA «не значим» + RB «безопасност» в одном абзаце) срабатывал в л08, ячейка `LVN8rbUz-P-P` (11), абзац
«Неэффективное распределение α»: «…мы не должны «тратить» статистический бюджет на проверку безопасности того, у чего нет
значимого эффекта». Сам оборот принёс ENV-29d («ещё не значим!» вместо прежнего «не доказал превосходства») — формулировка
читается как «у незначимого эффекта безопасность проверять не нужно», то есть «незначимо ⇒ безопасно». Причина не в детекторе:
абзац говорил о гейткипинге, но словами — о безопасности незначимого эффекта.

**Правка (только текст, 1 строка JSON).** Абзац переформулирован по образцу ENV-29d: Холм тратит уровень α на проверку
вспомогательной метрики варианта A до того, как проверена его основная гипотеза; по правилу решения вспомогательная метрика
проверяется только после отвержения основной, иначе уровень тратится на гипотезу, которая не влияет на итоговое решение;
явная оговорка «Неотвержение основной гипотезы — не доказательство отсутствия эффекта; здесь речь только о том, какие
проверки и в каком порядке входят в правило решения». Чисел новых нет (только убывать — как в ENV-29d), код, выводы, состав,
порядок и metadata ячеек не менялись (`git diff --numstat`: 1/1). sha256 `source` после правки:
`fb9bb1e823ab6bae7f20c7d15ea2d090fb5287468cdd8ea5f46056c6c4546731`. Соседние ячейки (10 «Пример 2…», 12 «Формальный аппарат»)
согласованы: пример с вариантами интерфейса A/B/C и метриками не менялся.

**Сторож ядра.** Критерий 1 (`test_inv_1_core_bytes_equal_base`) замораживает л08 к базе, а текстовый слой ENV-29d
разрешает в записанной ячейке менять текст без новых чисел — но по свёртке, а не по смыслу. Ячейка входит и в `ENV_TEXT_EDITS`,
поэтому применён механизм ENV-43 (л02/24): новая запись `PINNED_EDITS_38 = {("08", "LVN8rbUz-P-P"): {task: "ENV-38", sha256}}`,
включена в `PINNED_ALL`; крюк сначала ищет запись по ожидаемому содержимому — к ячейке применяется **только** правило sha256,
текстовый допуск к ней больше не действует. Запись ожидает свой коммит (`_pinned_task_errors`: коммит темы «ENV-38: …» новее
базы, меняет ноутбук только в этой ячейке, запись зарегистрировала ровно его состояние) и жива (`_pinned_layer_errors`).
Добавлены `test_env38_pinned_layer_guards` (в том числе содержательно: ни в одном абзаце ячейки нет R1 и пары RA+RB детектора
B04, оговорка на месте, `_num_set(h) <= _num_set(b)`; детекторы защиты — по одной ошибке на мутацию коммита в памяти) и
`test_neg_env38_pinned_detectors` (символ в source, metadata, тип, outputs записанной ячейки; слово в markdown и строка кода
вне записи; мёртвая запись и удалённая ячейка — красные; число на копии базы и состояние ENV-29d той же ячейки — красные по
sha256; outputs code-ячеек — свободно). Приведены к слою без потери проверок: `test_env42a_pinned_layer_guards` держит
объединение четырёх записей; `test_neg_env29d_text_detectors` — нетронутая копия коммита ENV-29d л08 красна ровно одной
ошибкой sha256 в `LVN8rbUz-P-P` (known), «жертва» мутаций текстового слоя выбирается вне `PINNED_ALL` (для л08 это следующая
ячейка записи). Защита самой записи ENV-29d (`_text_layer_errors`, `test_env29d_text_layer_guards`) не изменилась.
ADR 0042 — дополнение «Слой ENV-38» со строкой решения слово в слово (`ENV38_ADR_LINE`); `tests/README.md` — строка истории.

**Фигуры.** `figures/build.py --lesson l08 --force` (оркестратор с хоста, исполнитель в Docker `course-tests`): 17 light +
17 dark, interact ok 2 (11 кадров), RC 0; `--verify l08`: `key 34d70a69585d… OK`, RC 0. В `figures/l08/manifest.json`
обновились `notebook_sha256` (`778160bb0fd7f2bff8be6fac203371b5db2085f41a903a2893c8d54dda2119e0`), `cache_key`
(`34d70a69585d1ae856a2441fee778f18b20f8b67f4e971d261a46dbdf19a298d`) и измеренные `t_first`/`t_frames` интерактива; SVG/PNG
байт-в-байт прежние (в diff только манифест).

### 2.2 B04 INV-4 — `test_inv_4_p2_outputs_match_parent_outside_new_cells`

**Диагноз.** Эталон outputs П2 — «эффективная версия» = самый поздний коммит цепочки «ENV-09e-p2 + ENV-09a…e» (`9d6b609`).
Но ENV-37c (`a0d778a`, ADR 0042 «Слой ENV-37c») законно перевыполнил П2 после перехода на единую схему данных, и HEAD П2 —
это состояние `a0d778a` (позже ноутбук не менялся): outputs отличны от `9d6b609` в 6 ячейках (`0cd2e362`, `f1c725cb`,
`2cabd51c`, `1502b775`, `84aec01f`, `5cdad773`; `516ba9a6` — в списке исключённых), плюс `execution_count` в `b04a5b02…04`,
`516ba9a6`, `491c830f`. Разбор коммита `a0d778a` по ячейкам (сверка с родителем `6575703`): 54 ячейки, те же id и порядок,
metadata ноутбука равны; source изменился ровно в 4 ячейках (`ba835665`, `e3594ca8` — markdown; `88e689fc`, `84aec01f` — code),
причём ровно заменой `revenue` → `revenue_rub` (`src_new == src_old.replace("revenue", "revenue_rub")` — True для всех четырёх).

**Правка.** `P2_LATER_EDITS = {П2: ("ENV-09e-p2", "ENV-37c")}` — цепочка звеньев, `_chain_commit` принимает кортеж задач;
эталон — новейшее звено (ENV-37c). Защита звена — `test_inv_4_p2_37c_layer_is_rename_only_and_live` + `_p2_37c_layer_violations`:
звено новее ENV-09e-p2 и есть эффективный эталон; относительно своего родителя меняет только outputs/execution_count
code-ячеек и source четырёх записанных ячеек `P2_37C_RENAMED` — ровно заменой `P2_37C_RENAME = ("revenue", "revenue_rub")`
(типы записанных ячеек проверены: markdown ×2, code ×2); id, порядок, тип, metadata и прочие source — как у родителя; запись
живая (outputs слоя отличаются от родителя; без слоя — `B04_LATER_FROM=<родитель слоя>` — INV-4 красный); детекторы в памяти:
строка кода (в т.ч. в записанной code-ячейке), слово в markdown (в т.ч. в записанной), metadata, тип, замена сверх записанной,
замена в незаписанной ячейке, удаление ячейки — ровно одна ошибка; outputs/execution_count любой code-ячейки, точная замена
и нетронутый source — свободно. Защита ENV-25 (`test_inv_4_p2_later_edit_is_outputs_only_and_live`) проверяет своё звено
по его коммиту, как прежде (правила не менялись). Сам INV-4 не менялся: сравнение outputs строгое, набор новых ячеек ровно
`b04a5b01…05`, детектор подмены outputs в памяти — тот же.

### 2.3 B29 INV-5 — `test_inv_5_collected_tests_not_fewer_than_parent[test_B08.py]`

**Диагноз.** Родитель B29 (`07fc528`) имел в `test_B08.py` таблицу пререквизитов из большего числа строк; параметризация
`test_inv_4_prereq_key_row_has_all_numbers` идёт по ключам `PREREQ_KEYS`. ENV-56a (`d9bf1d4`, спека ENV-56 §A) сократила
таблицу до трёх строк («статистик», «матанализ», «Python») — из коллекции HEAD пропали параметры `[Difference-in-Differences]`,
`[ML]`, `[байес]`, `[маркетинг]`, `[регресс]`. Это не потеря проверок: снятие строк — само инвариант HEAD (`PREREQ_REMOVED`,
`test_inv_4_prereq_section_placed_and_structured`).

**Правка.** Пропасть из коллекции могут ровно id этой параметризации с ключами, снятыми из `PREREQ_KEYS` (`RETIRED_PARAMS`,
`_retired_params`): литералы `PREREQ_KEYS` родителя и HEAD читаются по `ast` из экспортированных деревьев без импорта, id
экранированы как при сборке (`_pytest.compat.ascii_escaped`); HEAD обязан назвать снятые строки (`PREREQ_REMOVED`), держать
тест, снимающий их, и собирать параметры ровно по своим `PREREQ_KEYS`; снятый параметр не может вернуться в коллекцию; любой
иной пропавший id — красный, как прежде; `len(ids1) >= len(ids0) − |retired|`. Для остальных файлов `CHANGED_TESTS` правило
прежнее (ничего не пропало). Сколько параметров пропало — выводится из данных, а не набрано руками.

### 2.4 B07a — `test_inv_2_import_of_generator_writes_no_data_files`

**Диагноз.** `ModuleNotFoundError: No module named 'schema'`. С ENV-37c (`a0d778a`, specs/ENV-37 §E) `generate_data.py` П7
зависит от модулей репозитория `env/schema.py` и `env/schema_convert.py` (путь до корня — от `__file__`), а тест копировал
в изолированную папку только генератор.

**Правка.** В папку копируются ровно генератор и два модуля `GEN_REPO_DEPS` (`env/schema.py`, `env/schema_convert.py`; оба —
только stdlib). Проверка та же: код 0, csv не записаны, лишних файлов нет (разрешены генератор, два модуля и `__pycache__`).
Новая зависимость генератора от репозитория без правки записи = `ModuleNotFoundError` → красный. Генератор и `env/**` не менялись.

### 2.5 B07a — `test_inv_4_task1_check_rejects_lazy_clean_logs`, `…accepts_reference_solution`

**Диагноз 1 (среда).** `assert VENV_PY.exists()` с `VENV_PY = /work/.venv-tests/bin/python`: в Docker `course-tests` venv нет
(пины стоят в образе), а смонтированный `.venv-tests` хоста — Windows-раскладки (`Scripts/python.exe`), в Linux он непригоден.
**Правка.** `_pinned_python()`: venv репозитория в раскладке текущей платформы (`bin/python` на POSIX, `Scripts/python.exe`
на Windows); если каталога раскладки нет — интерпретатор самих тестов (`sys.executable`: в образе тесты и дочерние процессы
идут одним закреплённым интерпретатором); каталог раскладки есть, а интерпретатора в нём нет — ошибка, а не запасной путь.
Ассерты `VENV_PY.exists()` оставлены. На хосте Windows всё идёт в `.venv-tests/Scripts/python.exe`, как раньше.

**Диагноз 2 (содержание, виден только после устранения 1).** «Ленивое» решение теста разбирало `ts` как `pd.to_datetime(e["ts"])`;
по схеме practice-data/1 `ts` — с суффиксом Z (UTC), pandas даёт tz-aware столбец, сравнение с наивным `TEST_START` —
`TypeError: Invalid comparison between dtype=datetime64[us, UTC] and Timestamp` раньше проверки: тест проверял устаревший
разбор времени, а не дефект. Эталонная ячейка решения разбирает `pd.to_datetime(e["ts"], utc=True).dt.tz_localize(None)`.
**Правка.** В `LAZY_CLEAN_LOGS` разбор `ts` — строка в строку как в эталоне, и это держится ассертом (строка `ts = …` из ячейки
решения обязана входить в текст «ленивого» решения). Дефект прежний — пользователи в обеих группах не удаляются, `counts` пуст;
проверка задания 1 по-прежнему обязана упасть именно по «пользователи в обеих группах не удалены» (`AssertionError`), а
эталон — пройти. Ноутбук П7 не менялся.

### 2.6 Каскады

B06a (`test_inv_6_site_builds_and_b01_b05_suites_green`), B10d2/B11 (`test_inv_6_regression_pytest_on_head`), B17a
(`[B04]`, `[B29]`), B17b (`[B17a]`, `[B04]`), B18 (`…b01_b03_b04_pass_on_worktree`) — те же корневые причины (B04 INV-1/INV-4,
B29/B08); они читают HEAD/worktree, поэтому зеленеют только после коммитов. Результат — §3.

## 3. Прогоны (Docker `course-tests:latest`, `--network none`, `python -m pytest … -p no:cacheprovider`, `-m "not slow"`)

Промежуточные:

- `tests/test_B07a.py tests/test_B04.py` после правок §2.2–2.4 (до правки §2.5): 51 passed, 1 failed
  (`test_inv_4_task1_check_rejects_lazy_clean_logs` — TypeError по `ts`, диагноз 2 в §2.5), RC 1 → `reports-local/_env63a/docker-b07a-b04.log`.
- `tests/test_B07a.py tests/test_AI_core_untouched.py tests/test_B29.py -k "inv_4 or env38 or env42b or env29d or collected_tests_not_fewer"`
  после всех правок и коммита `c203434`: **27 passed, 280 deselected, RC 0** → `reports-local/_env63a/docker-chk2.log`.
- `figures/build.py --lesson l08 --verify` (хост): `key 34d70a69585d… OK`, RC 0.
- Сторож ядра на хосте до коммита ENV-38 (контроль, что запись ждёт именно коммит): `-k "inv_1_core_bytes_equal_base or env29d
  or env42a or env42b or env43 or env38 or env58a or env46"` — красны только `test_env38_pinned_layer_guards` (нет коммита
  ENV-38) и `test_neg_env42b_pinned_detectors`/`test_neg_env38_pinned_detectors` (копия HEAD по `git archive` без правки); после
  коммита — зелёные (см. выше). Хост: `.venv-tests` хоста — Windows-раскладка, в нём нет `seaborn` (B07a INV-4 на хосте
  красны по среде, канонический прогон — Docker).

Финальный (11 файлов): см. §3.1.

### 3.1 Финальный прогон — Docker `course-tests:latest`, HEAD на старте `fae0265` (13:52 МСК)

`python -m pytest tests/test_B04.py tests/test_B06a.py tests/test_B07a.py tests/test_B10d2.py tests/test_B11.py tests/test_B17a.py
tests/test_B17b.py tests/test_B18.py tests/test_B29.py tests/test_AI_core_untouched.py tests/test_ENV01.py -q -m "not slow"
-p no:cacheprovider` → **637 passed, 1 failed, 6 deselected, 1:20:57** (лог `reports-local/_env63a/docker-final.log`).

Все целевые красные и каскады зелёные: B04 (18 passed), B06a, B07a, B10d2, B11, B17a (`[B04]`, `[B29]`), B17b (`[B17a]`,
`[B04]`), B18, B29/B08, `test_AI_core_untouched.py` (в том числе `test_inv_1_core_bytes_equal_base` со слоем ENV-38,
`test_env38_pinned_layer_guards`, `test_neg_env38_pinned_detectors`, `test_neg_env42b_pinned_detectors`,
`test_neg_env29d_text_detectors`).

Единственный красный — `test_ENV01E_diff_within_whitelist`: «файл вне белого списка: reports/coder-ENV-63b.md». Это артефакт
параллельной работы, а не дефект: модуль теста загружен в 13:52, а тест выполнялся в ~15:10 и читал HEAD git’ом на момент
выполнения — уже с коммитами соседа `e253d61` (ENV-63b) и ведущего `c24d854`/`222d360` (строки белого списка для
`coder-ENV-63a/b/c`), которых не было в загруженном `ALLOWED_RX`. Контроль на актуальном HEAD: `tests/test_ENV01.py` в том же
образе → **25 passed, RC 0**. Сборка сайта в образе (`SITE_BUILD_DIR=/tmp/env63a_site_build python site/build_site.py`):
`lessons: 24, playbook pages: 5, bank pages: 9, env: lessons 24, slides 494`, **RC 0** (`reports-local/_env63a/site-build.log`).

## 4. Коммиты и что нужно от ведущего

- `c203434` — ENV-38: л08 — формулировка «незначимо ≠ безопасно» (ячейка `LVN8rbUz-P-P`), слой sha256 в стороже ядра (PINNED_EDITS_38,
  ADR 0042), фигуры l08 пересобраны. Коммит меняет ноутбук ровно в одной ячейке по source (требование `_pinned_task_errors`).
- `fae0265` — ENV-63a: B04 (звено ENV-37c), B29 (снятые параметры ENV-56a), B07a (генератор, интерпретатор, «ленивое» решение),
  детектор ENV-38 (сообщение правила для code-ячейки), `tests/README.md`.
- Отчёт — отдельный коммит «ENV-63a: отчёт кодера» (в нём же — кавычка в ADR 0042 приведена к исходному тексту ячейки: «у чего
  нет значимого эффекта»; строка решения `ENV38_ADR_LINE` не менялась).

Нужно от ведущего (вне моих границ):

1. `tests/test_ENV01.py::test_ENV01E_diff_within_whitelist`: строка `r"^reports/coder-ENV-63a\.md$"` уже добавлена ведущим
   (`c24d854`, строка 800) — больше ничего не нужно; остальные мои пути были покрыты и раньше (`^figures/`, `0042-.*`, л08,
   `tests/test_B04\.py`, `tests/test_B29\.py`, `tests/test_B07a[^\.]*\.py`, `tests/test_AI_core_untouched\.py`, `tests/README\.md`).
2. `IMPROVEMENT-BACKLOG.md`: ENV-38 — статус todo → done (критерии приёмки: формулировка по образцу ENV-29d, согласованность
   с соседями, `test_B04` зелёный, правка только markdown, `notebook_sha256`/`cache_key` l08 обновлены с доказательством — §2.1;
   инвариант ENV-149 держится); ENV-63a — статус done. `docs/PROGRESS.md` — запись.
3. Прочее, найденное попутно и не правившееся (вне границ): хостовый `.venv-tests` без `seaborn` — B07a INV-4 на хосте красны
   по среде (в Docker зелёные); в корне репозитория оказался `pytest-of-Ivano/` (tmp_path хостового pytest; игнорируется git).
