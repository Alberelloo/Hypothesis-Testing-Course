# ENV-65 — отчёт кодера: утечка опций pandas из AI-трека и независимость сборки кита от состояния процесса

Ветка `autonomous-merged`, база на момент старта `e868a73` («ENV-01: белый список — отчёты ENV-64/64b»), дерево
чистое. Окружение прогонов — каноническое: Docker `course-tests:latest`, Python 3.12, pandas 3.1.1, numpy 2.5.5,
`-m "not slow"`, `-p no:cacheprovider`. Спека — задание ведущего (диагноз проверен и подтверждён, §1).

## 1. Причина (точная)

`ai-track/variants/common/nbexec.py::run_cells` исполнял code-ячейки ноутбука в одном пространстве имён, но
глобальное состояние процесса не трогал. `cell-002` П4 (импорты; входит в список `plan` `ai-track/variants/p4/cells.toml`,
исполняется в `Session.__init__`) вызывает `pd.set_option("display.float_format", lambda v: f"{v:,.3f}")` — опция
остаётся в процессе pytest после `test_AI_30`. Дальше по алфавиту `test_ENV34b::kit` и `test_ENV34c_p1…p7` собирают
комплект **in-process** (`practice-kit/kit/build.py::build` → `exec_cell` → `_repr` → `DataFrame.to_string()`), а
`to_string` форматирует float через `display.float_format`: `0.319 / 3,020.538` вместо `0.318780 / 3020.538044` —
sha256 `practice.ipynb` `991552…` вместо записи ревью `7b1ffa…` (= CLI-сборка во свежем процессе). Изолированно тест
зелёный, потому что в свежем процессе опция — `None`. Попутно утекали и `rcParams` matplotlib из той же ячейки
(`sns.set_theme(...)`, `plt.rcParams[...] = …`).

Воспроизведение на коде HEAD (Docker, `reports-local/diag_env65.py`): после `run_cells(П4, ["cell-002"])`
`display.float_format = <lambda>`; сборка p2 в том же процессе → sha `99155257950c…`, в выводе cell-024 — `3,020`;
после сборки опция — по-прежнему lambda. (Диагностика ведущего `reports-local/diag_env34b_state2.py` — та же картина.)

## 2. Что изменено

### 2.1 `ai-track/variants/common/nbexec.py` (+34/−1) — утечка закрыта

- Новый контекст `_process_state()`: снимок **всех** опций pandas — `copy.deepcopy(pd._config.config._global_config)`,
  тот же приём, что `pd.reset_option("all")` (перебор `set_option` по ключам не годится: валидаторы и предупреждения
  устаревших опций), — печать numpy (`get_printoptions()` / `set_printoptions(**snap)`) и фильтры warnings
  (`warnings.catch_warnings()`). Возврат — в `finally`, поэтому действует и при `CellError`.
- `_quiet_plots()`: дополнительно возвращает `rcParams` matplotlib — снимок `dict(matplotlib.rcParams)` до
  `matplotlib.use("Agg", force=True)`; ключ `backend` не возвращается (Agg остаётся, как прежде). Порядок импортов
  прежний: `matplotlib` → `use` → `pyplot`.
- `run_cells`: `with _chdir(cwd), _process_state(), _quiet_plots() as plt:`. Изоляция — **вокруг** `run_cells`, а не
  между ячейками: ячейки видят опции предыдущих ячеек, иначе метод ноутбука исполнялся бы не так, как в ноутбуке
  (это проверяет детектор `test_env65_inv_1_run_cells_returns_process_state`: `seen == (True, 2)`).
- Действует для всех потребителей `run_cells`: `variants/p4/build.py::Session` (plan- и data-ячейки),
  `variants/p3/make_key.py::exec_cells`, `tests/test_AI_30.py` (`q06-p4-ni-min`), а через них — AI_15, AI_24c,
  AI_24_parity, AI_31 (`figures/runner.py::_run_cells` — другая функция, не затронута).

### 2.2 `practice-kit/kit/build.py` (+69/−16) — сборка кита каноническая

- Новый контекст `_canonical_options()`: **внутри** блока — умолчания, как во свежем интерпретаторе:
  `pd.reset_option("all")` (под `warnings.simplefilter("ignore")` — в pandas 3.1 он предупреждает о пяти устаревших
  опциях), печать numpy — таблица `_NUMPY_PRINT_DEFAULTS` (открытых умолчаний numpy не хранит; ключи фильтруются по
  `get_printoptions()` установленной версии), фильтры warnings изолированы (`catch_warnings`). **На выходе** —
  состояние вызывающего процесса (`_global_config`, printoptions), в `finally` — в том числе при `BuildError`
  из-за упавшей ячейки.
- Сброс — один раз на сборку, вокруг цикла исполнения ячеек `build()`, а не на каждую ячейку: это и есть «Run all во
  свежем ядре» — опции, выставленные ранними ячейками ноутбука, действуют для поздних, как в CLI. Docstring модуля
  дополнен строкой контракта. `exec_cell` не менялся.
- Почему для кита мало сохранить/восстановить: сборка обязана **не зависеть** от опций вызывающего процесса, а не
  только вернуть их; поэтому внутри — канонические умолчания (= свежий процесс = CLI), снаружи — как было.

### 2.3 `tests/test_ENV65.py` (новый, 6 тестов)

INV-1 — `run_cells` возвращает состояние (все опции pandas, печать numpy, фильтры warnings, `rcParams`) штатно и при
`CellError`, ячейки видят свои опции; INV-2 — реальная cell-002 П4 не оставляет опцию, а сборка p2 после неё — с sha
записи ревью (последовательность «AI-30, затем ENV-34»); INV-3 — сборка из грязного процесса (`float_format`,
`precision=3, suppress=True`): sha = ревью, опции вызывающего процесса переживают сборку, в том числе при упавшей
ячейке (monkeypatch `exec_cell` → `BuildError`); INV-4 — `_NUMPY_PRINT_DEFAULTS` равна `np.get_printoptions()`
свежего интерпретатора (subprocess). Правки AI-тестов не потребовались: `test_inv_1_parity_default_seed` сравнивает
`repr(report)`, а `report` П4 собран из f-строк (`status()`), от `float_format` не зависит.

## 3. Доказательство

### 3.1 До/после (Docker, p2, один процесс)

| Сценарий | sha256 `practice.ipynb` | `display.float_format` после |
|---|---|---|
| CLI / свежий процесс — эталон `practice-kit/reviews/p2-checkout-ecom@1.json` | `7b1ffae34783…` | — |
| HEAD без фикса: `run_cells(П4 cell-002)` → `B.build` in-process | `99155257950c…` | `<lambda>` — утекла |
| С фиксом: то же | `7b1ffae34783…` | `None` |

### 3.2 Все 7 практик (`reports-local/diag_env65_all.py`, rc 0)

Сборка каждой in-process из грязного процесса (`float_format = lambda`, numpy `precision=3, suppress=True`), sha256
`practice.ipynb` против `practice-kit/reviews/<case>@1.json`: p1 `cd8e36b2c894…`, p2 `7b1ffae34783…`,
p3 `89d4bfc41d61…`, p4 `b554bd9a12ad…`, p5 `799aa1b35afd…`, p6 `357a258b1d1a…`, p7 `784fb7a04c5e…` — **семь
совпадений**; после сборок `float_format = <lambda>`, `precision = 3` — состояние вызывающего процесса пережило
семь сборок. Прежние сборки не изменились: те же хеши, что в записях ревью (ENV-54).

### 3.3 Детектор: без фикса красный, с фиксом зелёный

`git stash push -- ai-track/variants/common/nbexec.py practice-kit/kit/build.py` (тест остаётся):
`python -m pytest tests/test_ENV65.py -q -m "not slow"` → **5 failed, 1 passed** — INV-1 ×2 (состояние не
возвращено), INV-2 (опция утекла), INV-3 (`'991552…' == '7b1ffa…'`), INV-4 (нет `_NUMPY_PRINT_DEFAULTS`); зелёный
только сторож «состояние после упавшей ячейки» — до фикса возвращать было нечего. С фиксом: **6 passed**.

## 4. Прогоны

| № | Что | Команда (Docker `course-tests:latest`, `-p no:cacheprovider`) | Результат |
|---|---|---|---|
| A | детектор **без фикса** (stash исходников) | `python -m pytest tests/test_ENV65.py -q -m "not slow"` | rc 1: **5 failed, 1 passed in 19.24s** |
| B | набор ведущего | `python -m pytest tests/test_AI_30.py tests/test_ENV34b.py tests/test_ENV34c_p1.py tests/test_ENV65.py tests/test_ENV01.py -q -m "not slow"` | rc 0: **77 passed, 1 deselected in 265.59s** |
| C | весь AI-трек — все потребители `run_cells` | `python -m pytest tests/test_AI_*.py -q -m "not slow"` | rc 0: **682 passed, 11 skipped, 14 deselected in 1385.13s** |
| D | сборка сайта (хост, Python 3.13) | `python site/build_site.py` | rc 0: `lessons: 24`, `playbook pages: 5`, `bank pages: 9`, `env: lessons 24, slides 494` |
| E | набор ведущего на **итоговом** коде (после возврата порядка импортов в `_quiet_plots`) | то же, что B | rc 0: **77 passed, 1 deselected in 291.67s** |
| F | все 7 практик из грязного процесса | `python reports-local/diag_env65_all.py` | rc 0: семь sha = ревью (§3.2) |

В B/E `test_env136_build_reproducible_and_cli` зелёный **после** `test_AI_30` — это и есть закрытая регрессия
(в прошлом полном прогоне `reports-local/full-fast-2026-12-17b.log` красили `test_ENV34b`, `test_ENV34c_p1…p7`).
Логи: `reports-local/env65-pytest-docker.log`, `env65-pytest-ai-docker.log`, `env65-pytest-docker-final.log`.

## 5. Файлы, белый список, остаточное

Файлы (sha256 после правки): `ai-track/variants/common/nbexec.py` —
`ca064adcd76e07d8856f08eb49a50b414ffc197042e6c574b46cbf16443069e4`; `practice-kit/kit/build.py` —
`2203adb8099f49a1efb4c8481ff791b07659b2295033a322d7f355f20dd341ce`; `tests/test_ENV65.py` —
`fbc79c6ad8f2fc718beb4f97c25fed073ec70ce1689a14dee8fa1a6af9fbf2f2`; этот отчёт.

**Белый список.** `tests/test_ENV01.py` не трогал. До коммита `test_ENV01E_diff_within_whitelist` зелёный (сравнивает
`base..HEAD`); после коммита он красный — проверено в Docker: `файл вне белого списка: ai-track/variants/common/nbexec.py`
(тест видит любую правку файла после base, даже если сам файл в base есть). Нужны три строки `ALLOWED_RX` — на решение
ведущего:

```python
    r"^ai-track/variants/common/nbexec\.py$",
    r"^tests/test_ENV65\.py$",
    r"^reports/coder-ENV-65\.md$",
```

`practice-kit/**` покрыт строкой `^practice-kit/`.

**Не изолировано (вне границ, названо честно).** (1) Глобальный RNG `numpy`/`random`: ячейка, зовущая
`np.random.seed()` без нужды, всё ещё меняла бы процесс; на вывод кита не влияет — DGP считает через собственные
Generator'ы (ENV-136 а), П4 — `generate_data.py` со своим SEED. (2) Список фильтров warnings внутри сборки кита —
копия вызывающего процесса, а не «умолчания свежего интерпретатора»: сегодня вывод совпадает с CLI (семь sha =
ревью), потому что ячейки кита предупреждений не печатают; если появятся — сравнение in-process/CLI в `test_env136…`
это покажет.

Не тронуто: `tests/test_ENV01.py`, AI-тесты, ноутбуки, `env/**`, `figures/**`, `site/**`, часы.
