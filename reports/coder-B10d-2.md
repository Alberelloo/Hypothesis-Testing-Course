# Отчёт кодера: B10d-2

## Изменено
- `1. Дизайн и анализ экспериментов/06. .../lecture.ipynb`: ячейка `b10d2-06-corpus` после `expectation_dist` (формат: metadata.id + top-level id, source — список).
- `.../07. .../lecture.ipynb`: ячейка `b10d2-07-tau` после `6c1296ff7351` (source — одна строка, два абзаца, без top-level id).
- `.../13. .../lecture.ipynb`: ячейка `b10d2-13-prior` после `T_Z-2N9axnY-` (`<details>`, source — список, без top-level id).
- `docs/decisions/0011-b10d-meta-corpus.md`: раздел `## B10d-2`; в «Декомпозиции» B10d-2 помечен coded.
- `IMPROVEMENT-BACKLOG.md`: B10d-2 → coded.
- `specs/B10d-2.md`: включена в коммит.

Вставка текстовым блоком в сыром JSON (сериализация json не воспроизводит файлы байт-в-байт); diff трёх ноутбуков — только добавленные строки.

## Проверки
- `python3 site/build_site.py`: код 0.
- `pytest tests/ -q -m "not slow"`: 1157 passed, 2 skipped, 12 deselected; падений нет.

## Не сделано (вне задания форемана)
- `tests/test_B10d2.py`, `tests/README.md`, `docs/PROGRESS.md` не тронуты (тесты — за тестером; PROGRESS — после PASS).
- Числа в ячейках сверены с выводами 16 только вручную; детектор INV-5 ещё не написан.

## Круг 2
Причина: reports/reviewer-B10d-2.md (FAIL круг 1): «смещены на +1.3% и +2.5%» подавало шум как смещение (MCSE 2.1%).
- `specs/B10d-2.md`: добавлено `2.1%` в список чисел, заменена формулировка, раздел «Изменение спеки (круг 2)».
- Ноутбук 07, ячейка `b10d2-07-tau`: заменена только эта фраза (сырой JSON, остальное без изменений).
