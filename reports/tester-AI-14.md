# Тестер AI-14 (прогон ревьюера)

- `pytest tests/test_AI_14.py`: 24 passed, 15 с.
- not slow test_AI_06…09, 12, 17: 156 passed, 1 failed — `test_AI_17::test_inv5_readme_content` (в `ai-track/p4/README.md`
  число «30»). README — незакоммиченная правка AI-18 в рабочем дереве, к AI-14 не относится.
- INV-6: `git diff --name-status d74dd70..HEAD -- tests/` — M только test_B13h, test_Q05 (ревизия DL-22).
- Пробы на временных каталогах (zip-бомба, вариации zip-slip) не запускались: запуск не разрешён средой.
  Вывод о zip-slip сделан чтением `transport.py` (`_zip_name_ok`, проверка симлинка по external_attr, resolve()).
