# Тестер AI-35 (прогон ревьюера)

Окружение: .venv-tests, python 3.12.

- `pytest -v tests/test_AI_35.py` — 22 passed.
- `test_AI_05`, `test_AI_17`, `test_AI_no_pii_media` (not slow) — 47 passed.
- `test_AI_10` — 1 failed (`ai-track/variants/p4/key.py`, INV-1 имён). Это известный долг AI-24c (переименование
  в `keybuild.py` отложено форману), к AI-35 не относится.
- INV-6 по коммитам: изменены (M) только `tests/test_B13h.py`, `tests/test_Q05.py` — коммит a3b29f1 (AI-04b, DL-22), не AI-35.

Ручные обходы `apply` (временные каталоги в scratchpad, `--confirm`):

| Попытка | Результат |
|---|---|
| `audio/` — симлинк на каталог вне `--local-root` | код 2 «файл вне --local-root», внешний файл цел |
| файл-симлинк на внешний файл | удалён только симлинк, цель цела |
| `repo_id` = `..`, `../outside`, `/tmp`, `a/../../outside` | код 2, недопустимый repo_id |
| один из due-файлов отслеживается git | код 2, ни один файл (включая прочие due) не удалён |
| `--local-root` — симлинк внутрь репозитория курса | код 2 |
