# ENV-36 — истина пилота П3 вынесена из данных в `data/truth_pilot.csv`

**Задача:** [ENV-36](../IMPROVEMENT-BACKLOG.md) (S): `П3/data/pilot_stores.csv` содержал
`traffic_uplift`, `check_uplift`, `stockout_if_treated` — истину пилота, и она уезжала ученику
вместе с данными (ключ не отделён от данных, в отличие от П5/П6).

**Ветка:** `autonomous-merged`, база `c5a1ef6`. Спеки нет — работа по постановке ведущего.

## 1. Что вынесено и куда

| Файл | Было | Стало |
|---|---|---|
| `П3/data/pilot_stores.csv` | 855 × 6: `store, in_pool, business_list, traffic_uplift, check_uplift, stockout_if_treated` | 855 × 3: `store, in_pool, business_list` |
| `П3/data/truth_pilot.csv` | — | 855 × 4: `store, traffic_uplift, check_uplift, stockout_if_treated` (новый, в git) |
| `П3/data/generate_pilots.py` | писал один CSV | `__main__` пишет оба: `pilot_stores.csv` без истины и `truth_pilot.csv` с истиной; `generate()`, `weekly_panel()`, `check_scenario()`, `SEED`, `TRUE_PARAMS` не тронуты |
| `П3/practice.ipynb` | ячейка `cell-041` читала три столбца истины из `pilot` | та же ячейка читает их из `truth_pilot.csv` |
| `figures/p3/manifest.json` | ключ под старый ноутбук | перевыгнан (`--force`), ключ `c6c780d89670…` |

Имя выбрано под существующий механизм `env/practice.py`: `_copy_handout_data_src` не копирует
файлы `truth*`, а `key_numbers`/`_check_leaks` берут числа эталона именно из `data/truth*.{csv,json}`.
Ровно так же устроены П5/П6 (`data/truth.csv`). Строка `KEY_RX` (чтение ключа в ячейках
task/starter) здесь не срабатывает: у П3 нет разметки `metadata.practice` (раздача для П3
не собирается — см. аудит `reports/audit-practices-data.md`), у П5 чтение ключа живёт в
ячейке роли `check`, что разрешено.

`generate()` по-прежнему возвращает полную таблицу (с истиной): от неё зависят `check_scenario`
(C0 проверяет ровно 6 столбцов), slow-тест AI26-INV-5 и сборка вариантов `ai-track/variants/p3`
(они пишут свой `pilot_stores.csv` **с** эффектами). Разделение файлов сделано только в `__main__`.

## 2. Дифф ноутбука

Изменена **одна** code-ячейка — `cell-041` (индекс 42), только чтение данных; содержимое
между `LOCAL_PATH`/`pairs`/`apply_pilot` и остальными ячейками не тронуто:

```
git diff --stat -- ".../П3*/practice.ipynb"  →  8 insertions(+), 3 deletions(-)
python: cells old/new 108/108; changed cells [42] ('cell-041'); прочие ключи ячейки (outputs,
execution_count, metadata, id) равны; execution_count всех ячеек совпал побайтно
```

```diff
-    "traffic_up = pilot[\"traffic_uplift\"].to_numpy()\n",
-    "check_up = pilot[\"check_uplift\"].to_numpy()\n",
-    "stockout = pilot[\"stockout_if_treated\"].to_numpy().astype(bool)\n",
+    "TRUTH_PATH = Path(\"data/truth_pilot.csv\")\n",
+    "TRUTH_REPO_PATH = \"1. Дизайн и анализ экспериментов/П3. Тестирование в оффлайн/data/truth_pilot.csv\"\n",
+    "TRUTH_URL = \"https://raw.githubusercontent.com/Alberelloo/Hypothesis-Testing-Course/main/\" + quote(TRUTH_REPO_PATH)\n",
+    "\n",
+    "truth = pd.read_csv(TRUTH_PATH if TRUTH_PATH.exists() else TRUTH_URL).set_index(\"store\").loc[STORES]\n",
+    "traffic_up = truth[\"traffic_uplift\"].to_numpy()\n",
+    "check_up = truth[\"check_uplift\"].to_numpy()\n",
+    "stockout = truth[\"stockout_if_treated\"].to_numpy().astype(bool)\n",
```

**Почему блок внутри `cell-041`, а не отдельной ячейкой.** Вставка ячейки сдвинула бы индексы
всех последующих ячеек: имена файлов фигур — `cell-<индекс>` (`figures/p3/cell-048…cell-093`),
поэтому пришлось бы переименовать 10 пар фигур и переписать манифест, а `cell-041` получил бы
новый id. Постановка это предусматривает («если сдвигает индексы — верни вставку в конец
ячейки 42»); здесь сдвиг задевает не тесты, а артефакты фигур, поэтому блок оставлен в `cell-041`.
Порядок присваивания и имена переменных (`traffic_up`, `check_up`, `stockout`) сохранены:
ячейки 68, 97, 106 и далее читают те же объекты. Строка `Y1 = apply_pilot(...)` идёт сразу после.

## 3. Доказательство неизменности чисел

1. **Оба файла — побайтные проекции прежнего CSV** (сверка с копией до правки):

   ```
   pilot_stores.csv == old[["store","in_pool","business_list"]].to_csv()      True
   truth_pilot.csv  == old[["store","traffic_uplift","check_uplift","stockout_if_treated"]].to_csv()  True
   построчно: наблюдаемые столбцы совпадают True; истина совпадает True
   ```

2. **Воспроизводимость при том же сиде** (двойной прогон `python data/generate_pilots.py`):

   ```
   sha256 pilot_stores.csv  F3C84AE7…0E  →  F3C84AE7…0E   (одинаков)
   sha256 truth_pilot.csv   75F80DF0…CE  →  75F80DF0…CE   (одинаков)
   ```

   Генератор отработал офлайн из кэша `~/.cache/kagglehub` (образ без сети, ADR 0036 D8):
   `C0–C3 выполнены: n_stores 855, pool_a 60, pool_other 20, n_business 40, n_stockout 26,
   check_mean_a 0.049861, check_mean_other 0.024820, traffic_mean −0.011657`.

3. **Фигуры: все sha256 совпали с прежними** (`figures/p3/manifest.json`, база `c5a1ef6` → сейчас):

   ```
   cell-008 … cell-093 (10 фигур, light+dark = 20 файлов): same / same / … / same
   notebook_sha256 39fabc44ba2f… → e1fcb61e0fdf…   (ноутбук изменился — фигуры перевыгнаны)
   cache_key       8697322eb247… → c6c780d89670…
   ```

   `python figures/build.py --lesson p3 --force` → `p3: 10 figures -> figures/p3`;
   `python figures/build.py --lesson p3 --verify` → `verify p3: key c6c780d89670… OK` (rc 0).
   Совпадение sha256 всех 20 файлов — прямое доказательство, что сценарий (Y1, Y1_CUST, оценки,
   графики) не изменился: те же массивы `traffic_up`/`check_up`/`stockout` в том же порядке.

4. **Сборка сайта:** `python site/build_site.py` → rc 0, `lessons: 24`, `playbook pages: 5`,
   `bank pages: 9`, `env: lessons 24, slides 494`.

## 4. Тесты `tests/test_ENV36.py`

Инварианты (буквы — по постановке):

| Инвариант | Тест | Что проверяет |
|---|---|---|
| ENV-36 (а) | `test_ENV36_pilot_data_has_no_truth_columns` | столбцы `pilot_stores.csv` = закрытый список `store, in_pool, business_list`; ни одного имени истины; 855 строк |
| ENV-36 (б) | `test_ENV36_truth_file_present_in_git`, `test_ENV36_truth_file_is_truth`, `test_ENV36_truth_values_absent_from_data` | `truth_pilot.csv` есть и отслеживается git; те же магазины и порядок; три столбца; `stockout` = 26 = `int(80·STOCKOUT_SHARE)`; средний `traffic` в 4σ/√n от `TRUE_PARAMS["traffic_uplift"]`, средний `check` между параметрами a/прочих; числа эффектов не встречаются в `pilot_stores.csv` |
| ENV-36 (в) | `test_ENV36_handout_excludes_truth_file` | `env/practice.py::copy_handout_data` копирует `pilot_stores.csv` байт-в-байт и **не** копирует `truth_pilot.csv`; детектор утечки на раздаче пуст |
| ENV-36 (г) | `test_ENV36_detector_returned_column` | временная копия: `traffic_uplift` возвращён в `pilot_stores.csv` → закрытый список красный (`столбец истины в данных ученика: traffic_uplift`), и детектор утечки чисел эталона в раздаче красный |
| ENV-36 (д) | `test_ENV36_notebook_reads_truth_separately` | в коде нет `pilot["*_uplift"]`; `traffic_up/check_up/stockout = truth[...]`; 108 ячеек (состав не сдвинут) |
| ENV-36 (е) | `test_ENV36_figures_rebuilt_for_current_notebook` | `manifest.notebook_sha256` = sha256 текущего ноутбука; sha256 всех light/dark файлов = манифесту |

`TRUE_PARAMS` читается из источника через `ast` (импорт генератора тянет `kagglehub`), поэтому
тест не зависит от Kaggle.

Прогон (Docker `course-tests:latest`, пины `tests/requirements-tests.txt`):

```
docker run --rm -v ".../Hypothesis-Testing-Course:/work" -w /work course-tests:latest \
  python -m pytest tests/test_ENV01.py tests/test_ENV08.py tests/test_ENV36.py -q -m "not slow"
→ 55 passed, 2 deselected in 88.54s
```

`tests/test_ENV01.py` — в `ALLOWED_RX` добавлены пути ENV-36: `tests/test_ENV36.py`,
`reports/coder-ENV-36.md`, `П3*/data/{pilot_stores.csv,truth_pilot.csv,generate_pilots.py}`
(ноутбук покрыт строкой `nb_allowed`, `figures/p3/**` — строкой `^figures/`).

## 5. Что не закрыто (нужно решение ведущего/ревьюера)

**Три охранных теста AI-04 красные — они замораживают ровно то, что ENV-36 меняет.**
ENV-36 по определению меняет ячейку `cell-041`, `data/pilot_stores.csv` и `__main__` генератора,
а AI-04 (INV-13, база `d74dd70`) требует побайтного равенства:

```
pytest tests/test_AI_core_untouched.py -q -m "not slow" -k \
  "inv_3_calc_cells_preserved or inv_4_csv_and_readme_equal_base or inv_4_generators_ast"
→ 3 failed, 52 deselected in 15.56s
  test_inv_3_calc_cells_preserved            → «П3: ячейка cell-041: source изменён»
  test_inv_4_csv_and_readme_equal_base       → «П3: csv изменён: …/pilot_stores.csv»,
                                               «П3: новый csv: …/truth_pilot.csv»
  test_inv_4_generators_ast                  → «П3: тело __main__ не начинается с тела базы»
```

Границы задачи запрещают править `tests/test_AI_core_untouched.py`, поэтому я его не трогал.
Рекомендация: зарегистрировать слой ENV-36 по образцу `LATER_EDITS`/`PINNED_EDITS` (допуск
ровно трём состояниям: `source` ячейки `cell-041`; `data/pilot_stores.csv` + новый
`data/truth_pilot.csv`; хвост `__main__` генератора) — отдельной задачей или расширением
границ ENV-36 у тестера. Заодно уточнить формулировку CLAUDE.md §3.7/INV-13 для П3: ENV-36
противоречит ей по букве.

**Жёсткий slow-тест AI26-INV-5** (`tests/test_AI_26.py`, `@pytest.mark.slow`, включается только
при `AI_P3_PANEL_DIR`) сравнивает `generate().to_csv()` с закоммиченным `pilot_stores.csv` —
после ENV-36 эталон надо сверять с двумя файлами. В обычном прогоне (`-m "not slow"`) он SKIP.
Тоже вне границ задачи.

**README П3** (`П3/README.md`, строка про `data/pilot_stores.csv`) не упоминает `truth_pilot.csv`;
README заморожен гвардом AI-04 (критерий 5а) — правку надо делать вместе со слоем из пункта выше.

**Не утечка, а осознанное поведение:** `env/build.py::_copy_data` копирует `data/**` целиком в
`site_build/env/notebooks/<slug>/data/` — там `truth_pilot.csv` есть (как и `truth.csv` у П5):
ноутбук в браузере читает ключ из этой копии. Из *раздачи* (`handout/`) ключ вырезан — это и
есть критерий задачи; `env/**` и `site/build_site.py` вне границ правки.

## 6. Файлы правки

```
M 1. Дизайн и анализ экспериментов/П3. Тестирование в оффлайн/data/generate_pilots.py
M 1. Дизайн и анализ экспериментов/П3. Тестирование в оффлайн/data/pilot_stores.csv
A 1. Дизайн и анализ экспериментов/П3. Тестирование в оффлайн/data/truth_pilot.csv
M 1. Дизайн и анализ экспериментов/П3. Тестирование в оффлайн/practice.ipynb
M figures/p3/manifest.json
M tests/test_ENV01.py
A tests/test_ENV36.py
A reports/coder-ENV-36.md
```
