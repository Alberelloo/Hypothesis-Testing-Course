# P1-10-4 — отчёт кодера: порог высоты оси K2 8·hw → 10·hw

Ветка **`P1-10-4`**, worktree `.course-tools/work/p110-b4`, от `main` `1cb35ec5`.
Коммит — `P1-10-4: порог высоты оси K2 — 10·hw; docs и тесты под 10·hw`. Не push.

## Причина

При перевыдаче тестовому студенту сборка с сидом **2028684726** (перебор от 2028684725 и 2028684726)
падала на `check/K2.py: assert yhi - ylo <= 8.0 * hw` («ось слишком высокая — усы интервалов
схлопываются»): у конверсии размах A/B зависит от оценки эффекта, height/hw = **8.5133** при пороге 8.
Принят был 2028684728 (7.6303·hw ≤ 8). Решение lead: порог **10·hw** (усы ≥ 10 % высоты оси; «от нуля»
было бы ≈2.4 %).

## Что изменено

- `practice-kit/skeletons/p1-clt-delta/check/K2.py`: `assert yhi - ylo <= 10.0 * hw` (было `8.0 * hw`),
  сообщение → «…усы интервалов занимают меньше 10 % высоты оси», комментарий с причиной (сид 2028684726).
- `tests/test_P1_10_teacher.py`: ожидание `10.0 * hw` (assert в `test_i7_k2_row1_bars_axis`), строка
  проверки `check_src` → `"10.0 * hw"`, докстринг/комментарий — 10·hw.
- Документы (8·hw → 10·hw, по смыслу, кратко):
  `specs/P1-10.md` (статус v1.3, §4.4.1 текст, код-блок §4.4.4, §4.4.5, I7),
  `docs/decisions/0068-…md` (D4; историческое «было 8·hw» сохранено как факт),
  `docs/HANDOFF.md` (2 места), `docs/PROGRESS.md` (запись P1-10 + приписка P1-10-4),
  `practice-kit/README.md`, `IMPROVEMENT-BACKLOG.md` (статус P1-10).
- **Не менялись:** `tests/p1_02_baseline.py`, `practice-kit/reviews/p1-clt-delta-ecom@1.json` —
  teacher sha не изменился (check в тетрадь не входит), numbers sha не изменился. Значения совпадают:
  `CANONICAL_TEACHER_NB_SHA256 = 0a6bae4c9326cd4ff932b97e46da84f982b3a63b667d174be621caeba0f96f72`,
  `CANONICAL_NUMBERS_SHA256 = c27f788a644734a04d0ef610a41f5a9a74b5f09025b1eaa20e9337fbf1a9f297`.
- Исторические отчёты (`reports/coder-P1-10-2.*`, `reports/coder-P1-10-3.md`, `reports/P1-10.md`)
  не правил: они фиксируют состояние на момент P1-10-2/3; актуальный порог — 10·hw в spec/docs/README/check/tests.

## Сборки и числа (height/hw = (yhi − ylo)/hw_max, отступы 1.5·hw)

| сборка | принятый сид | conv | reg | aov | 8·hw | 10·hw |
|---|---|---|---|---|---|---|
| `w4` (канон) | 5101 | 7.2905 (hw 0.594233) | 5.3001 (hw 0.696665) | 5.3317 (hw 53.552627) | ok | ok |
| `--seed 2028684725` | 2028684726 (2028684725 отсеян P6:primary_significant) | 8.5133 (hw 0.597796) | 5.7675 (hw 0.697189) | 5.6209 (hw 53.786626) | **FAIL** | ok |
| `--seed 2028684726` | 2028684726 | 8.5133 | 5.7675 | 5.6209 | FAIL | ok |
| `--seed 2028684728` | 2028684728 | 7.6303 (hw 0.595950) | 5.8035 (hw 0.696311) | 5.1220 (hw 56.843926) | ok | ok |

Все 4 сборки после правки: OK, 51 ячейка, 79 чисел, `manifest.checks.K2 == true`, `axis_from_zero == False`
на всех трёх панелях. Для сравнения, сырой сид 2028684725 (до `check/K2` не доходит: DGP отбрасывает
`P6:primary_significant`) по его truth дал бы conv 6.2338·hw, reg 5.0432·hw, aov 6.4176·hw — 8·hw бы прошло;
именно принятый 2028684726 даёт 8.5133·hw.
`--seed 2028684725` и `--seed 2028684726` оба → принятый 2028684726; `--seed 2028684728` → 2028684728.

## Проверки

- `validate --strict`: ошибок 0, предупреждений 0.
- canonical `w4`: 51 ячейка, 79 чисел, сид 5101; teacher sha `0a6bae4c…` (без изменений), numbers sha
  `c27f788a…` (без изменений), student `a8a39744…`, truth `cec09952…`.
- pytest `tests/test_P1_10_teacher.py tests/test_P1_10_kit.py` → **30 passed in 32.66s**.
- доп. регресс `tests/test_P1_05_kit.py tests/test_P1_05_case.py tests/test_ENV34c_p1.py` → **38 passed in 109.82s**.
- `python site/build_site.py` → rc 0.
- Временные `pt10/`, `pt10b/` (basetemp) удалены, `subst X:` снят.
