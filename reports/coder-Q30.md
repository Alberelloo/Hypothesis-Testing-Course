# coder-Q30
- tests/test_Q11.py:338, tests/test_Q12.py:598: timeout 3600 -> 5400 (по одной строке).
- tests/test_B12bank.py: добавлена @pytest.mark.slow на test_inv_6_nested_not_slow_suite_without_this_file_exit_0 (решение формана); тело прежнее.
- tests/README.md: раздел «Таймауты вложенных полных прогонов (Q30)»: правило, T_meas 2644, T_ref 3173, MIN 4443, таблица из 7 строк.
- Проверки: сбор Q11/Q12/B12bank/B29/Q18 без slow: 294/303; test_B29 + test_Q18 not slow: 191 passed. Вложенные наборы не запускались.
- Не сделано: test_Q30.py (тестер); PROGRESS/бэклог не правились (чужие незакоммиченные правки Q24), запись Q30 и статус done оставлены форману.
