# Тестер AI-07 (прогон ревьюера)

- `pytest -v tests/test_AI_07.py`: 26 passed (0.58 с).
- not slow: test_AI_05, test_AI_06, test_AI_core_untouched: 55 passed.
- INV-6: `git diff --name-status d74dd70..HEAD -- tests/` — только A.
- Покрытие: AI07-INV-1 (фикстуры + 8 подложенных + NaN + student_pooled + GraderInputError), INV-2 (двойной grade, идемпотентность dumps,
  сортировка ключей), INV-3 (leak_errors с самопроверкой `/tmp/x`), INV-4 (ключи оценки, student_view), INV-5 (порядок validate -> key).
