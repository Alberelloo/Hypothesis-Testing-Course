# Тестер AI-32 (прогон ревьюера)

Команда: `python -m pytest -v tests/test_AI_32.py tests/test_AI_14.py` (.venv-tests, Python 3.12.3) -> 29 passed, 17.4 с.

| Инвариант | Тест | Результат |
|---|---|---|
| AI32-INV-1 | test_inv1_headings | PASS |
| AI32-INV-2 | test_inv2_scenario (bare-репозитории, один `bash -e`; ручной путь отдельно) | PASS |
| AI32-INV-3 | test_inv3_no_secrets_no_terms, test_inv3_placeholders | PASS |
| AI32-INV-4 | test_inv4_publish_puts_workflow | PASS |
| test_AI_14 (регрессия, в т.ч. EXTRA_TEMPLATE_FILES == ()) | 24 теста | PASS |

Сверка числа блоков (вручную): в WORKFLOW.md 8 блоков `bash` (разд. 1: 2, из них 1 manual; 2: 1; 3: 1; 4: 2, 1 manual;
5: 1; 7: 1) + 1 блок `text` (не исполняется). Тест исполняет все 8: разд. 1, 2, 3, 4 (дважды), 5, 7 одним скриптом,
manual-блоки разд. 1 и 4 отдельно. Блоков вне сценария нет. Тест число блоков не утверждает (если добавят блок
в раздел 6, он молча не исполнится) - замечание, не дефект.

Дополнительная проверка ревьюера (вне теста): клон из bundle (`git clone -b main X.bundle`) имеет `origin` = путь к
bundle-файлу; `git push` падает ("failed to push some refs"), `git fetch` молчит, `rev-parse HEAD origin/main` совпадает
тривиально. Тест это не ловит: ручной путь проверен только для `bundle create`/`clone`.
