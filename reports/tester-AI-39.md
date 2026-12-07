# Тестер AI-39

## Прогон
- `pytest -q tests/test_AI_39.py` — 9 passed.
- `pytest -q -m "not slow" tests/test_AI_0*.py tests/test_AI_39.py tests/test_B12bank.py tests/test_Q01.py tests/test_Q04.py` — 185 passed, 3 deselected.
- `python site/build_site.py` — код 0.
- `git diff --name-status d74dd70..HEAD -- tests/` — только `A`.

## Независимые проверки (вне теста кодера)
- Добавленных строк с `*ID:* \`MC-…\`` в шести файлах: 63 (12+9+9+9+12+12); дублей по банку (8 наборов) — 0.
- Все остальные изменённые строки в `bank/01…06` — только строка 3 (`10–15` → `10–12`, правило AI-03).
- Темы: по одной на файл, совпадают с таблицей спеки.
- D4: в `05-p3`, вопрос 3, `_number_violations` даёт `['05']` и на базе d74dd70, и на HEAD (идентично).

## Инварианты
AI39-INV-1…4 — подтверждены (INV-4 параметризован по 6 наборам; самопроверки INV-2/INV-3 есть).
