# ENV-09b-fix2: фигуры в «Лектории» и выравнивание счётчиков после ENV-08a — отчёт кодера

**Задача:** довести интеграцию SVG-фигур (ENV-09b) и выровнять тесты после ENV-08a. Спекa
[specs/ENV-09.md](../../specs/ENV-09.md), решение [ADR 0036](../../docs/decisions/0036-course-refresh-figures.md),
диагноз формана (3 падения) и границы — в задании. Правок вне границ нет.

## 1. `env/build.py` — id ячейки и мульти-фигуры

### 1.1. Новый помощник `_cell_id(cell, i)`

`build_lesson_data` читал только верхний `cell.id` (`'id': cell.get('id')`). У л01/02/04/05 id живёт
в `metadata.id` (верхний пуст), поэтому манифест фигур не находил ячейки. Добавлен `_cell_id`:

```python
def _cell_id(cell, i=None):
    cid = cell.get('id') or ((cell.get('metadata') or {}).get('id'))
    if cid:
        return cid
    return f'c{i}' if i is not None else None
```

Правило — **верхний `cell.id` → `metadata.id` → `c<индекс>`**. Это зеркало `figures/runner.py::_cell_id`
плюс fallback `c<индекс>` для ячеек без id (как `c48` в л01, `c100`/`c15` в л02): именно так
`runner.py` именует безымянные ячейки (`f'c{nb_idx - 1}'`). Порядок «верхний id первым» совпадает
с конвенцией `tests/exec_helpers.py`/`num_explained.py`; на текущем корпусе верхний id и `metadata.id`
не расходятся (у л03/л06 равны, у л01/02/04/05 верхний пуст), поэтому порядок не влияет на результат.

`build_lesson_data` теперь пишет `'id': _cell_id(cell, i)`. Манифест `cell_ids` (верхний `cell.id`)
не тронут — его проверяет ENV-01B как `[c.get("id") for c in nb["cells"]]`.

### 1.2. `_load_figures` — список пар на ячейку

Прежняя версия сворачивала манифест в `{cell_id: {light, dark}}` и теряла вторую фигуру
мульти-ячейки (`<cell>-1.svg`, `<cell>-2.svg`). Теперь пары копятся списком, а **одиночная** пара
сворачивается обратно в `{light, dark}`:

```python
figures.setdefault(cell, []).append({'light': …, 'dark': …})
…
for cell, pairs in figures.items():
    if len(pairs) == 1:
        figures[cell] = pairs[0]
```

Обратная совместимость сохранена: у л03/л06 (одна фигура на ячейку) поле `figures` осталось объектом
`{light, dark}`, поэтому `tests/test_ENV09.py::test_env_34_site_build_reads_artifact`
(`c["figures"]["light"]`) и прежний контракт данных не меняются.

## 2. `env/js/render.js` — приём списка фигур

`renderRich` для `image/png` рендерил ровно одну пару на вывод. Для мульти-ячейки (2 `image/png`
вывода, 2 пары) это дало бы дубли. Добавлены:

- `figureList(figures)` — нормализует объект/список в список пар;
- курсор в `renderOutputs`: фигура выдаётся **по порядку** `image/png`-выводов (одна пара — один вывод),
  без дублей:

```js
const figures = figureList(opts.figures);
let figCursor = 0;
…
if (type === 'execute_result' || type === 'display_data') {
  const data = o.data || {};
  const isImage = Object.prototype.hasOwnProperty.call(data, 'image/png');
  const fig = isImage ? figures[figCursor] : undefined;
  if (isImage) figCursor += 1;
  renderRich(el, data, hasWidget, Object.assign({}, opts, { figures: fig }));
}
```

`renderFigureSvg` (одна пара) не менялся. `node --check env/js/render.js` → rc 0.

## 3. Выравнивание тестов

### 3.1. `test_ENV06.py` — ENV-16: групп 55, ячеек 122

ENV-08a разбил П5 `cell-027` на task `cell-027` + check `cell-027b` (specs/ENV-08.md §C.7). Две
подряд группируемые code-ячейки образовали **новую группу `g2 = [27, 28]`** (раньше `cell-027` стоял
один перед markdown «Задание 4» и не группировался). Проверено по данным сборки:

| | до ENV-08a (проверено на `0bf2947`) | после |
|---|---|---|
| П5 групп / ячеек в группах | 1 / 2 (`g1=[2,3]`) | 2 / 4 (`g1=[2,3]`, `g2=[27,28]`) |
| корпус, групп | 54 | **55** |
| корпус, ячеек в группах | 120 | **122** |

Ожидания обновлены с комментарием, инвариант «число групп = фактическому» остался проверкой.

### 3.2. `test_ENV08.py` — ENV-66 часть 1: исключение строк, входящих в оставшиеся ячейки

Правило ловило `rng = np.random.default_rng(seed)` — эта строка вырезанного решения `cell-030` целиком
входит в формулировку задания 4 (`cell-028`, markdown, оставлен): `… \`rng = np.random.default_rng(seed)\`,
затем \`treated = …\` …`. Прежняя проверка исключала только **точные** строки оставшихся ячеек
(`kept_lines`), поэтому подстрока не исключалась.

Правка теста (не инварианта): строка вырезанной ячейки считается не-утечкой, если целиком входит
в текст оставшихся ячеек (`kept_text`). Смысл инварианта «текст вырезанных решений не утёк» сохранён:
проверка `s not in student_text` остаётся для строк, которых в оставшихся ячейках нет.

### 3.3. `test_ENV01.py` — `ALLOWED_RX` + `tests/exec_helpers.py`

`test_ENV01E_diff_within_whitelist` падал на `tests/exec_helpers.py` — файл изменён коммитом ENV-09b
`80b3e3d` (поячеечный `cell_timeout`), это санкционировано `specs/ENV-09.md` («лимит interact»), но белый
список не был дополнен. Добавлен `r"^tests/exec_helpers\.py$"`. Инвариант границ не ослаблен: файл —
в разрешённом перечне спеки ENV-09.

## 4. Проверка, что фигуры показываются

- `python site/build_site.py` → rc 0, `lessons: 24`, `env: lessons 24, slides 494` (контракт слайдов
  не изменился; 494 — от ENV-08a, ожидаемо).
- `site_build/env/data/l01.json` / `l04.json`: у ячеек есть `figures` с парами SVG.
  По занятиям (число ячеек с фигурами → single/multi): l01 11 (8/3), l02 14 (11/3), l03 10 (10/0),
  l04 9 (9/0), l05 10 (10/0), l06 7 (7/0). Мульти-ячейки л01: `-9v9yTeR8pvy`, `Gf7CoFW24qyR`,
  `rWVQEMQKDMKY` — по 2 пары (`-1`, `-2`).
- В `site_build/env/figures/` — **134 SVG** (67 фигур × light/dark: 14 л01 + 17 л02 + 10 л03 + 9 л04 +
  10 л05 + 7 л06).
- `node --check env/js/render.js` → rc 0. Headless-скриншот не снимался (не обязателен по заданию);
  рендер подтверждён структурно: пары в данных + CSS переключения light/dark (`.figure-svg-*`) не менялись.

## 5. Проверки

- `python site/build_site.py` → rc 0, `lessons: 24`, `env: lessons 24, slides 494`.
- Docker `course-tests:latest`:
  `pytest tests/test_ENV01.py … test_ENV11.py -q -m "not slow"` → **85 passed, 14 deselected**.
- Docker `pytest tests/test_ENV09.py -m slow -q` → **1 passed** (два прогона л06 равны).
- Локально `.venv-tests`: `test_ENV16_groups_consistent`, `test_ENV66_part1_removed_lines_not_in_student`,
  `test_env_34_site_build_reads_artifact` — 3 passed.

## 6. Границы

Изменены только разрешённые файлы: `env/build.py`, `env/js/render.js`, `tests/test_ENV06.py`,
`tests/test_ENV08.py`, `tests/test_ENV01.py` (только `ALLOWED_RX`), `reports/coder-ENV-09b-fix2.md`.
Ноутбуки, `figures/**`, `site/build_site.py`, `ai-track/`, часы — не тронуты. Инварианты не ослаблены:
ENV-16 остаётся проверкой фактического числа групп, ENV-66(1) — проверкой «текст решений не утёк».
