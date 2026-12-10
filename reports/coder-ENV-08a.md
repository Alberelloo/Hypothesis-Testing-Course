# ENV-08a: разметка практик и generator student-версии (handout) — отчёт кодера

**Задача:** ENV-08a (specs/ENV-08.md §A–C) — ключ `metadata.practice` на ячейках и генератор
student-версии (handout) для практик; пилот — П5. Без UI/доски (08b/08c).

**Решения формана:** П1–П2 не раскатываются; П3/П4/П7 — вторая пара (`self` первая); «Проверка» и
«Разбор» вырезаются из student; PDF/zip на доске — не в 08a; минуты точки — **12**; разминка **10**.

## Что сделано

### 1. `env/practice.py` (новый, stdlib)
- `analyze_practice(nb)` — разметка по spec B: открыватели `{id, title, minutes, kind}`,
  неоткрыватели `{role}`; валидация закрытых множеств `kind`/`role`, порядка фаз
  (`[self]* → warmup(10) → intro(5) → checkpoint ×3 → wrapup → [self]*`), id (`^[A-Za-z0-9_-]{1,16}$`),
  минут (warmup=10, intro=5, checkpoint∈[10,15], сумма=90), ключа (`KEY_RX`) и банка. Ошибки — `BuildError`.
- `student_notebook(nb) -> (student, report)` — чистая функция: удаляет `solution`/`check`/`discussion`
  внутри checkpoint, вставляет по 2 заготовки на точку (`work-<K>` code + `answer-<K>` markdown с маркером
  `<!-- GROUP_ANSWER:<K> -->`); остальные ячейки — поэлементно равны teacher; `nb.metadata`/`nbformat`/`nbformat_minor`
  равны. Файл — `json.dumps(indent=1, ensure_ascii=False) + "\n"`.
- `copy_handout_data(lesson, dest)` — `data/**` без `truth*`, `generate*.py`, `__pycache__`, `*.pyc`.
- `write_handout(nb, lesson, env_dst)` — пишет `handout/<slug>/practice.ipynb` + `data/`, возвращает sha256.
- CLI: `python env/practice.py student <practice.ipynb> --out <dir>`.

### 2. `env/build.py`
- Загрузка `env/practice.py` (importlib, рядом с build.py).
- `build_lesson_data(nb, lesson, practice_info=None)` — добавляет `phase`/`prole` на ячейку.
- `_build_lesson` — анализирует практику, собирает `lesson.practice` (null для остальных), пишет
  `handout/<slug>/`, копирует банк разминки в `env/bank/<file>`.
- `build_bundle` не менялся; handout — в `env/handout/`, отдельно от `notebooks/` (ENV-1/ENV-45 не задеты).

### 3. Разметка П5 (`practice.ipynb`)
По фактическому содержанию (45 ячеек; маппинг спеки §C совпал с реальными `cell.id`):

| Фаза | opener (cell.id) | minutes | состав |
|---|---|---|---|
| W warmup | cell-000 | 10 | банк `05a-p5-clusters.md` |
| I intro | cell-001 | 5 | 001–003 |
| K1 «Наивный анализ и его цена» | cell-004 | 12 | starter 005,010; solution 006,011; check 007,012; discussion 008,013 |
| K2 «ICC, дизайн-эффект и корректный вывод» | cell-014 | 12 | starter 015,020; solution 016,021,024; check 017,022; discussion 018,025 |
| K3 «Решение для продакта» | cell-026 | 12 | starter 029,034; solution 030,035,039; check 031,036; discussion 032,037,040,043 |
| S wrapup | cell-044 | 9 | 044 |

**ENV-69 (перенос ключа):** загрузка `truth.csv` перенесена из `cell-003` в `check`-ячейку `cell-007`
(единственная правка `source`; остальные правки — только `metadata.practice`).

### 4. Тесты
- `tests/test_ENV08.py` — ENV-27 (student = teacher минус решения; diff только удаления/вставки),
  ENV-28 (ровно 3 точки × 12 мин, warmup 10, intro 5, total 90, phase/prole совпадают с манифестом),
  ENV-65 (handout без `truth*`/`generate*.py`, данные побайтно равны источнику), ENV-66 (маркер
  `GROUP_ANSWER` в каждой точке; нет тега solution; assert-строки ⊆ task/starter), ENV-67 (без разметки
  — нет handout, сборка цела), ENV-69 (ключ только в check/solution) + синтетика BuildError.
- `tests/test_ENV01.py` — ALLOWED_RX: `^env/practice\.py$`, `^tests/test_ENV08\.py$`,
  `^reports/.*ENV-08.*\.md$`, `^1\. Дизайн и анализ экспериментов/П5[^/]*/practice\.ipynb$`;
  `nb_allowed` дополнен П5.

## Дифф teacher → student (П5)

| Точка | удалено | вставлено | индексы удалённых |
|---|---|---|---|
| K1 | 6 | 2 | 006, 007, 008, 011, 012, 013 |
| K2 | 7 | 2 | 016, 017, 018, 021, 022, 024, 025 |
| K3 | 9 | 2 | 030, 031, 032, 035, 036, 037, 039, 040, 043 |
| **Итого** | **22** | **6** | student = 45 − 22 + 6 = **29 ячеек** |

Вставленные id: `work-K1`, `answer-K1`, `work-K2`, `answer-K2`, `work-K3`, `answer-K3`.
Совпадает со спекой §C («удалено 22, вставлено 6, в student 29»).

## Проверки

- **Анализатор/генератор (вне сборки):** `analyze_practice` → plan из 6 фаз, `total=90`,
  `warmup_bank='05a-p5-clusters.md'`, `removed`=22; `student_notebook` → 29 ячеек, поэлементное равенство
  оставшихся ячеек, `nb.metadata`/`nbformat` равны; `cell-003` ключ не читает, `cell-007` — читает.
- **`pytest tests/test_ENV08.py -m "not slow"`** → **9 passed** (прогон выполнен до появления блокера ниже).
- **Сборка `python site/build_site.py`** → `lessons: 24`, `env: lessons 24, slides 493` (до блокера);
  `handout/p5/` = `practice.ipynb` + `data/assignments.csv` + `data/orders.csv` (без `truth.csv`,
  `generate_data.py`); teacher-ноутбук в `notebooks/p5/` байт-в-байт источнику.

## Блокер (вне ENV-08a)

Полная сборка и `pytest` **на текущем HEAD заблокированы на занятии 03**, не из-за этой задачи:
параллельный агент `ENV-09b` закоммитил `b92f805` (л03), где `figures/l03/manifest.json` содержит
`notebook_sha256 = c9089ee…`, а закоммиченный `03…/lecture.ipynb` — `7b55e03…`. Сборка падает на
`env: 1.03: … sha256 ноутбука расходится с figures/l03/manifest.json`. Это `_load_figures` (код ENV-09,
не тронут мной); `git status` подтверждает, что л03 и `figures/l03` я не менял. Ответственный — ENV-09b.

## Что осталось

- **08b** — UI точек и таймер (`env/js/practice.js`, панель, карточка задания, эталон, разминка из банка).
- **08c** — доска (`env/js/board.js`, dropzone, сетка, BroadcastChannel).
- **08d** — пилот П5 (живая пара, замер, отчёт `reports/ENV-08d-pilot.md`).
- **08e** — раскатка П6, П7, П3, П4 (вторая пара).
