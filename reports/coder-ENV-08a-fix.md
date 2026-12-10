# ENV-08a-fix: эталон не утекает в student (П5), детекторы и тесты — отчёт кодера

**Задача:** ENV-08a-fix (specs/ENV-08.md ревизия 1, §C.0–C.7; вердикт `reports/reviewer-ENV-08a.md` FAIL).
**Роль:** кодер. Правок вне границ задачи нет.

## Что сделано

### 1. Детекторы в `env/practice.py` (C.1/C.2)

- **C.1 (эталон + признаки ответа):** `key_numbers()` (S1 — числа `data/truth*.{csv,json}`),
  `_check_leaks()` — S2 (source markdown + текст outputs вырезанных ячеек), «дано» G (source
  task/starter и открывателей warmup/intro/checkpoint, outputs task/starter вне точек), числовое
  совпадение `x ≈ e` с масштабами 1/100/0.01 и правилом информативности, признаки ответа
  (`<details><summary>Ответ/Решение/Разбор/Эталон` в markdown, `# Проверка` в коде). Нарушение →
  `BuildError` (ячейка, число/признак).
- **C.2 (статические имена):** `_check_deps()` — ast-анализ имён student по ячейкам в порядке:
  модульные Load (связано раньше или builtin), свободные имена функций (связано где-либо в student
  на уровне модуля или builtin), «непроверяемо» для магии/`from … import *`/`exec`/`eval`/`globals`/`locals`.
  Нарушение → `BuildError` (имя и ячейки-источники).
- `check_student()` вызывается из `student_notebook(nb, key_dir=None)` до вставки заготовок;
  `write_handout()`/CLI передают `key_dir = <lesson>/data`.

### 2. Разметка и содержание П5 по C.7 (`practice.ipynb`)

- `cell-027` (`task`): только `store_table`, `three_pvalues`, `stores = store_table(…)`; outputs пусты.
- новая `cell-027b` (`check`): `# Проверка закрытых формул` + хвост `real = three_pvalues(…)` со сверкой
  и `assert`; вывод — прежние три p-value.
- `cell-041` (`task`): «### Проверьте себя» + 5 вопросов без `<details>`; новая `cell-041b` (`discussion`)
  с пятью `<details><summary>Ответ</summary>` дословно под заголовком «#### Ответы к „Проверьте себя“».
- `cell-044`: «дал p = 0.0004 при нулевом истинном эффекте» → «показал значимый эффект, хотя истинный эффект нулевой».
- `cell-026`: «…(готовые функции ниже); авторская проверка сверяет их с блоками 1 и 3 на настоящем назначении».
- `cell-000`: ключ «хранится отдельно от данных (`data/truth.csv` в полной версии ноутбука)»; «Как работать
  с ноутбуком» — формулировки, верные для обеих версий (Решение/Проверка/Разбор — только в полной версии,
  ответ группы — в «Ответ группы», «Run all» — с оговоркой «в полной версии»).
- `cell-003`, `cell-007` — ENV-69 уже был применён в `a59e254`, без изменений.
- «Run all» исполнен в памяти (docker, pinned env) — **без ошибок**, 47 ячеек; execution_count приведены
  к последовательным 1…24.

**Итог:** teacher 47 ячеек → удалено 24, вставлено 6 → student 29 (совпадает со спекой).

### 3. Тесты `tests/test_ENV08.py`

- ENV-29: `test_ENV29_part1_generator_reproducible` (slow, два прогона генератора → sha256 равен
  закоммиченным) и `test_ENV29_part2_handout_data_equals_source`.
- ENV-66: три функции — `test_ENV66_part1_removed_lines_not_in_student`,
  `test_ENV66_part2_no_solution_tag_or_role`, `test_ENV66_part3_assert_subset_of_task_starter`.
- `test_ENV67_…` переименован в `test_ENV68_unmarked_lessons_no_handout_and_build_ok`.
- ENV-71: `test_ENV71_leak_detector_empty_on_p5`, `test_ENV71_mutation_remove_role_leaks`
  (мутация «снять роль» у каждой вырезанной ячейки с числом ключа → BuildError),
  `test_ENV71_leak_detector_synthetic` (число/`<details>Ответ`/wrapup/69.0↔0.690/данное/допуск 1e-9).
- ENV-72: `test_ENV72_static_names_synthetic` (имя из вырезанной check → BuildError; параметры/локальные/
  import/имя-до-вызова — не ошибка; `from x import *`/`exec`/`eval`/`globals`/`locals` → «непроверяемо»).
- ENV-73: `test_ENV73_student_executes_to_first_checkpoint` (slow, student до первой точки rc 0).

## Детектор: до / после (П5)

| Проверка | До C.7 | После C.7 |
|---|---|---|
| Утечки эталона (C.1) | `cell-027` `0.0003854391`↔`naive_p`, `0.4835910145`↔`cluster_p`, `0.5308206759`↔`agg_p`; `cell-041` «69.0»↔`placebo_naive_rate=0.69`; `cell-044` «0.0004»↔`naive_p` | пусто |
| Признаки ответа (C.1) | `cell-041` `<details><summary>Ответ` | пусто |
| Статические имена (C.2) | `cell-027`: `naive` (cell-012), `crse`, `agg` (cell-022) | пусто |

## Дифф teacher → student (П5)

| Точка | удалено | вставлено |
|---|---|---|
| K1 | 6 | 2 |
| K2 | 7 | 2 |
| K3 | 11 | 2 |
| **Итого** | **24** | **6** |

student = 47 − 24 + 6 = **29 ячеек**; id вставленных `work-K1/answer-K1/…/answer-K3`.

## Проверки

- Детекторы C.1/C.2 на student — пусто (ENV-71/72); `student_notebook(teacher, key_dir=…)` — 29 ячеек.
- `pytest tests/test_ENV08.py -m "not slow" -k "synthetic or leak_detector or static_names or mutation or ENV71 or ENV72"` → **6 passed**.
- `pytest tests/test_ENV08.py -m slow -k "ENV29_part1 or ENV73"` (docker, pinned env) → **2 passed**.
- «Run all» teacher (docker, в памяти) → 47 ячеек, без ошибок; `cell-027` outputs пусты, `cell-027b`
  вывод `0.0003854391 / 0.4835910145 / 0.5308206759`.
- ENV-27/ENV-66/ENV-69 проверены вручную на student (teacher минус решения поэлементно; нет solution;
  ключ только в check) — все True.

## Данные: `truth.csv` (ENV-29 часть 1)

Прогон ENV-29(1) показал, что закоммиченный `cluster_p` не воспроизводится в закреплённом окружении
(numpy 2.5.5 / pandas 3.1.1 / statsmodels 0.15.0 / scipy 1.18.1): было `0.48359101452808007`, генератор
даёт `0.4835910145280843` (дрейф на уровне машинной точности в кластерно-робастной SE statsmodels).
`assignments.csv` и `orders.csv` воспроизводятся побайтно. `truth.csv` перегенерирован закреплённым
окружением (меняется только `cluster_p`); на выводы ноутбука не влияет (печатается с округлением,
`assert` идёт с `rtol=1e-9`).

## Блокер прогона полной сборки (не из этой задачи)

`python site/build_site.py` падает на **занятии 02**, до П5: `sha256 ноутбука расходится с
figures/l02/manifest.json`. Это незакоммиченные правки параллельного агента ENV-09b (в рабочем дереве
переисполнены `01/02/04/05…/lecture.ipynb`, обновлены `figures/l03|l06`, но `figures/l02` ещё не
приведён в соответствие). Я не трогал лекции и `figures/` (вне границ). Поэтому тесты на `built_site`
(ENV-27/28/29-ч2/65/66/68/69) написал, но в этой сессии не прогнал; их логику покрыл вручную выше.

## Что осталось

- **08b** — UI точек и таймер (ENV-30/40/67). **08c** — доска (ENV-39). **08d** — пилот П5.
- **08e** — раскатка П6, П7, П3, П4.
- После снятия блокера ENV-09b — прогнать полный `pytest … -m "not slow"` (включая built_site-тесты).
