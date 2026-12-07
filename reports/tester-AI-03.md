# Отчёт тестера AI-03 (прогон ревьюером)

Коммит 893482f, ветка feat/ai-impl, база d74dd70.

| Инвариант | Тест (tests/test_AI_03.py) | Результат |
|---|---|---|
| AI03-INV-1 указатель (8 строк, ссылки = bank/0*.md, семинары П1–П7, «Занятия», «Вопросов») | test_inv1_index_table | PASSED |
| AI03-INV-2 время 10–12, нет 10–15/10-15 | test_inv2_time | PASSED |
| AI03-INV-3 минимальная правка 6 наборов (строка 3, replace) | test_inv3_old_sets_minimal[01…06] | 6 PASSED |
| AI03-INV-4 index.md: строки 7 и 20 побайтно, +2 строки таблицы | test_inv4_index_minimal | PASSED |
| AI03-INV-5 формат D3 для 8 наборов (INV-12) | test_inv5_format_all_sets | PASSED |
| AI03-INV-6 AI_RE, шкала DL-04, нет «скорее да»/«угадываю» | test_inv6_ai_words_and_scale, test_inv6_selfcheck_predicate | 2 PASSED |

## Логи (хвосты)
- `pytest -v tests/test_AI_03.py`: 12 passed in 0.16s.
- `pytest -q -m "not slow" tests/test_AI_01.py tests/test_AI_02.py tests/test_B12bank.py tests/test_Q01.py tests/test_Q04.py`: 150 passed, 3 deselected in 11.86s.
- `python site/build_site.py`: lessons: 24, playbook pages: 5, bank pages: 9, без ошибок.
- `grep -rnE "10[–-]15" bank/`: пусто; «10–12 минут» по 1 разу в 9 файлах.
- `git diff d74dd70..893482f` по наборам 01–06: по одной строке (строка 3, только 10–15 → 10–12).
- `git diff --name-status d74dd70..HEAD -- tests/`: только A.
- Замечание: в рабочем дереве есть незакоммиченная правка tests/test_AI_core_untouched.py (+73/−4), не из коммита 893482f; к AI-03 не относится.
