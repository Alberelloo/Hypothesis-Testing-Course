# coder-Q21
- П4 `cell-087`: «что вдвое ниже MDE» → «что меньше половины MDE» (одна подстановка, остальное в ноутбуке побайтно прежнее).
- tests/test_Q05.py: `LATER_EDITS = {"cell-087": "Q21"}`, `Q05_LATER_FROM`, `_later_cells`, `later=` в `nb_boundary_violations`; A-INV-3 передаёт `later=_later_cells(REV)`.
- tests/README.md: строка истории Q21 про `LATER_EDITS` в test_Q05. docs/PROGRESS.md: пункт зачёркнут, запись Q21. Бэклог: Q21 — code.
- Не покрыто: `tests/test_Q21.py` и строка про него в tests/README.md — работа тестера.

## Круг 2

Причина FAIL (отчёт ревьюера): в `tests/test_Q05.py::_later_cells` проверка предка была инвертирована.
Правка: `_is_ancestor(rev, found)` -> `_is_ancestor(found, rev)`; больше ничего не менялось.

Прогоны (.venv-tests/bin/pytest, < /dev/null):
- `tests/test_Q05.py -m "not slow"` на HEAD: 28 passed, 2 deselected.
- `tests/test_Q21.py`: 10 passed.
- `Q05_REV=3dff9c1` (коммит Q21): 28 passed.
- `Q05_REV=aec3915` (коммит Q22): 28 passed.
- Детектор `Q05_LATER_FROM=21ece5a` (родитель 3dff9c1): красный, нарушения: cell-082, cell-084 (записи Q22 тоже отключены) и `cell-087: различаются ['source']`.
- `tests/test_Q22.py` отсутствует.
