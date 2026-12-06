# coder-Q26

Изменено:
- лекция 07, ячейка `3b9de2059c82`: одна замена (old -> new из specs/Q26.md), сырой заменой; old встречался 1 раз; `json.loads` проходит; diff по ноутбуку: 1 строка.
- `tests/test_Q26.py` (INV-1...INV-4 + детектор на BASE), строка в `tests/README.md`.

Проверено: `pytest tests/test_Q26.py` 5 passed; `python site/build_site.py` rc 0.

Не сделано: `docs/PROGRESS.md` и `IMPROVEMENT-BACKLOG.md` не правились (ведёт форман; спека требует строку Q26 и закрытие кандидата Q03 «3b9de2059c82»). Полный `pytest -m "not slow"` не запускался.
