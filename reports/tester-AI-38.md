# Тестер AI-38 (прогон ревьюера)

Команда: `.venv-tests/bin/python -m pytest -q tests/test_AI_38.py tests/test_AI_17.py tests/test_AI_05.py tests/test_AI_35.py tests/test_AI_37.py tests/test_AI_no_pii_media.py tests/test_AI_core_untouched.py tests/test_Q05*.py -m "not slow"`
Результат: 165 passed, 2 deselected. `-v tests/test_AI_38.py tests/test_AI_17.py`: 44 PASSED, падений нет.
`git diff d74dd70..HEAD -- tests/`: M только у test_B13h и test_Q05 (ревизия DL-22, не из этого коммита); коммит 8bf5275 добавляет только tests/test_AI_38.py. `interfaces.py` и `ai-track/config` в 8bf5275 не менялись.
Ручные проверки: термины глоссария (даркстор, единица рандомизации, ICC, MCSE, независимая проверка, перестановок, эффект дизайна) найдены в материалах кейса П5.
