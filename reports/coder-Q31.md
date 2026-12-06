# coder-Q31
- Предпроверка: `git diff --quiet <родитель первого Q17:> <последний Q17:> -- PLAN.md README.md tests/hours_canon.py` -> 0.
- tests/test_Q17.py: константа `Q17_INV7_REV`; test_inv_7_boundaries и test_r2_inv_6_boundaries переведены на неё; блок B31 удалён, PLAN.md/README.md в frozen; расхождения собираются списком `changed`; docstring/комментарий обновлены.
- tests/README.md: строка в «История правок».
- `pytest tests/test_Q17.py -q -m "not slow"`: 13 passed, 2 deselected.
- test_Q31.py не создавался (тестер).
