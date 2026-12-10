# coder-ENV-09e-fix — тестовая база под перевыполненные семинары П1–П7

Задача: перевести красные тесты базы под правки ENV-09e (ADR 0036 D7/D8) без послаблений «на всякий случай».
Границы: только `tests/**` и этот отчёт. Ноутбуки, `figures/**` (включая `heavy.json` и манифесты), `env/**`,
`site/build_site.py`, `ai-track/`, часы не тронуты.

## 1. Что переведено и почему

| Тест | Причина красного | Правка |
|---|---|---|
| `test_ENV01.py::test_ENV01E_diff_within_whitelist` | С базы ENV-01 (`3cb4ec4`) изменились `practice.ipynb` семинаров и сторожа, которых нет в `ALLOWED_RX` | Дополнено ровно путями правок ENV-09e: `П[1-7][^/]*/practice\.ipynb` (44c4ac6, 9d6b609, ad28436, 3ea4960, 53c4dc0, ae33f09; П5 уже закрыт строкой ENV-08), `tests/test_Q17.py`, `tests/test_AI_core_untouched.py` (ede2a1f «ENV-09e: сторожа Q17 и ядра» и этот коммит). `^figures/p[1-7]/` и `reports/.*ENV-09e.*\.md$` не добавлял — уже покрыты строками `^figures/` и `.*ENV-09.*\.md$`. В `nb_allowed` — `П[3-7]` → `П[1-7]` (П1, П2 — ядро: ровно SEED + outputs, защищено критерием 1 `test_AI_core_untouched.py`). |
| `test_ENV09.py::test_env_76_heavy_json_valid` | `startswith("c")` отвергало устойчивый id П3 `cell-008` | Запрещён только позиционный id: предикат `_positional_cell_id` = `re.fullmatch(r"c\d+", …)`. Наличие id в ноутбуке по-прежнему проверяет `test_env_76_heavy_cells_exist_in_notebooks`. |
| `test_ENV09.py::test_env_76_heavy_cells_exist_in_notebooks`, `test_env_75_d4_threshold_per_lesson` | `_lesson_dir('p1')` не знала семинарские слаги и открывала `lecture.ipynb` | `_lesson_dir`: `p<N>` → «ПN. …» (как `figures/build.py::_num`); новый `_lesson_nb`: у `p<N>` — `practice.ipynb`, у `l<N>` — `lecture.ipynb` (как `build.py::_nb_path`). |
| `test_AI_core_untouched.py::test_inv_3_calc_cells_preserved` | Перевыполнение П3/П4 (ENV-09e-p3 `ad28436`, ENV-09e-p4 `3ea4960`) перенесло `outputs` в базовые code-ячейки: П3 — 28 из 56, П4 — 29 из 58; в П4 в первую code-ячейку `cell-002` добавлена строка `SEED = 2026` (specs/ENV-09, блок e: «в П4 допустима одна строка SEED в первой code-ячейке»; в П3 строка была в `cell-004`, source не менялся) | Критерий 4 переведён по механизму `LATER_EDITS` из `test_Q17.py`: `LATER_EDITS = {"П3": "ENV-09e", "П4": "ENV-09e"}`. Базовая code-ячейка на HEAD **строго равна** эффективной — версии из самого позднего коммита семейства ENV-09a…e, меняющего ноутбук и достижимого из `AI04_LATER_FROM` (по умолчанию HEAD), если он новее базы; без записи — базе. Сверяются все ключи: `source`, `metadata` (тег `solution` — отдельное сообщение), `outputs`, `execution_count`, тип, порядок. Факты сверены скриптом по JSON: относительно базы `d74dd70` у базовых ячеек изменились только `outputs` (28/29) и source `cell-002` П4 (+1 строка SEED); `execution_count`, `metadata`, порядок — без изменений. |

Факты посчитаны скриптами по `git show <ревизия>:<путь>` (не руками): `reports-local/_env09e-fix/facts.py`, `whitelist_left.py`, `p5_cause.py`.

Положительные контроли, которые стояли на копии базы П3/П4, переведены на копию HEAD (`test_neg_baseline_clean_copy` — критерий 4 вынесен, `test_neg_7_positive_control_additions` — добавления поверх копии HEAD): после ENV-09e копия базы красна по `outputs` слоя — это и есть детектор «без слоя».

## 2. Детекторы, проверенные мутациями (все зелёные в прогоне)

- `test_neg_env09e_calc_detectors` — на копиях HEAD П3 и П4, ровно одна ошибка на мутацию: подмена `outputs`; `execution_count`; `metadata`; снятие тега `solution`; строка кода в первой и в последней code-ячейке; лишняя строка SEED в первой (П4 — вторая строка; П3 — где её слой не добавлял) и в последней ячейке; удаление базовой ячейки; перестановка ячеек.
- `test_neg_env09e_later_edit_guards` — защита записи (версия слоя подменяется в памяти): слой, меняющий `metadata` или строку кода, добавляющий вторую строку SEED (П4) либо строку SEED туда, где она уже есть (П3), удаляющий базовую ячейку или совпадающий с базой (мёртвая запись), — красный; запись без коммита задачи (`later_from=base`) — красный; **без слоя** (`later_from` = родитель коммита ENV-09e-p3/p4) HEAD красный ровно по ячейкам и ключам, которые слой изменил: П3 — 28 × «outputs изменены», П4 — 29 × «outputs изменены» + «source изменён» в `cell-002`.
- `test_env09e_calc_copies_pass` — нетронутая копия HEAD проходит критерию 4, запись живая, слой меняет относительно базы только `outputs`/`execution_count` и одну строку SEED в первой code-ячейке там, где её не было.
- Прежние детекторы критерия 4 сохранены и зелёные: `test_neg_1_p3_source_changed`, `test_neg_2_p3_outputs_changed`, `test_neg_3_p3_missing_tag_order`, `test_neg_3b_duplicate_id`.
- `test_ENV09.py::test_env_76_positional_cell_id_detected` — `c0`, `c1`, `c07`, `c12` запрещены; `cell-008`, `gen038`, `6138f219`, `Gf7CoFW24qyR`, `TwqqpRb125sI`, `q06-p3-mcse` проходят; слоги `p3`/`l09` открывают нужные папки, `p1` → `practice.ipynb`, `l12` → `lecture.ipynb`, неизвестный `p8` — ошибка.
- Детекторы критерия 1 (source/metadata вне слоя, лишняя строка SEED, правка слова в markdown) не менялись и зелёные: `test_neg_env09_*`, `test_pos_env09_*`.

## 3. Прогон

Docker `course-tests:latest`, чистый клон `HEAD` (`c60636c`) с правкой (рабочее дерево репозитория занято правками других задач), команда из задания:

```
pytest tests/test_ENV01.py tests/test_ENV09.py tests/test_AI_core_untouched.py tests/test_Q17.py tests/test_B01.py tests/test_ENV08.py -q -m "not slow"
```

- До (клон `c60636c`): `6 failed, 562 passed, 2 skipped, 5 deselected in 265.90s`.
- После: `2 failed, 570 passed, 2 skipped, 5 deselected in 380.09s` (+4 теста — новые детекторы и контроли; время выросло из-за загрузки машины соседними контейнерами).

Хвост прогона «после» (`reports-local/_env09e-fix/docker-after.log`):

```
FAILED tests/test_ENV01.py::test_ENV01E_diff_within_whitelist - AssertionErro...
FAILED tests/test_B01.py::test_inv_3a_seminar_data_paths[П5] - Assertion...
2 failed, 570 passed, 2 skipped, 5 deselected in 380.09s (0:06:20)
```

## 4. Остаток — красные вне ENV-09e (не правил)

1. `test_ENV01.py::test_ENV01E_diff_within_whitelist` — единственный файл вне белого списка после правки: `specs/ENV-21.md` (коммит `e8f58de` «ENV-21: спека предрасчитанной интерактивности», задача ENV-21). Это долг ENV-21, а не ENV-09e; строка для его задачи — `r"^specs/ENV-21\.md$"`. Что других файлов вне списка нет, проверено скриптом `whitelist_left.py` (594 файла, включая этот отчёт).
2. `tests/test_B01.py::test_inv_3a_seminar_data_paths[П5]` — «в ячейке REPO_PATH нет базового raw-URL». Причина — ENV-08a-fix (`f18ec5a`): в П5 появилась вторая ячейка с `REPO_PATH` (проверка `data/truth.csv`, `cell-007`), а `_parse_seminar_paths` берёт последнюю; до `a59e254` (ENV-08a) последней была `cell-003` с raw-URL, на всех трёх коммитах ENV-08a* и ENV-09e-p5 — `cell-007` без него (`p5_cause.py`). Настоящий дефект теста после ENV-08a: править в задаче ENV-08 (например, сверять raw-URL в ячейке загрузки данных, а не в последней ячейке `REPO_PATH`).
3. `tests/test_ENV08.py` — зелёный и до, и после: правок не потребовал.

Окружение: образ без `/work/.venv-tests` на slow-тесты не влияет — `-m "not slow"` их снимает (5 deselected).

## 5. История правок

В `tests/README.md` добавлены две записи: слой ENV-09a…e и `LATER_EDITS` (Q17 — `b12a-02-task` → ENV-09b; ядро AI-04 — правило ENV-60; П3/П4 — этот коммит).
