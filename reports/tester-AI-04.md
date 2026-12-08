# Тестер AI-04 (круг 2, проверка ревьюером)

Окружение: `.venv-tests`, ветка feat/ai-impl @ 2e451ff, база d74dd70 (разрешается, коммит найден). Сеть не использовалась.

## Таблица инвариант → тест → результат

| Инвариант | Тест | Результат |
|---|---|---|
| AI04-INV-1 (кр. 1) | test_inv_1_core_bytes_equal_base | PASS |
| AI04-INV-1 (кр. 3) | test_inv_1_stopwords_absent | PASS |
| AI04-INV-2 (кр. 2) | test_inv_2_solution_assert_not_decreased | PASS |
| AI04-INV-3 (кр. 4) | test_inv_3_calc_cells_preserved | PASS |
| AI04-INV-4 (а) | test_inv_4_csv_and_readme_equal_base | PASS |
| AI04-INV-4 (б) | test_inv_4_generators_ast | PASS |
| AI04-INV-4 (в) П4 | test_inv_4_generator_run_p4 | PASS |
| AI04-INV-4 (в) П3, DL-05 | test_inv_4_generator_run_p3, test_neg_8_p3_stub_and_socket_block_network, test_neg_9_p3_generate_branching_guard | PASS |
| AI04-INV-5 (кр. 6) | test_inv_5_hours_canon_blob, test_inv_5_base_is_tag_content_accepted | PASS |
| AI04-INV-6 (кр. 7) | tests/test_AI_no_pii_media.py (3 теста: рабочее дерево, негатив, позитив) | PASS |
| AI04-INV-7 (негатив 1–7) | test_neg_baseline_clean_copy, neg_1, neg_2, neg_3, neg_3b, neg_4, neg_4b, neg_5, 5b, 5c, 5d, neg_6 x4, neg_7 | PASS |

## Логи

```
pytest -v tests/test_AI_core_untouched.py tests/test_AI_no_pii_media.py
31 passed in 5.27s   (самые долгие: generator_run_p4 1.47 с, neg_5c 1.34 с)

pytest -q -m "not slow" tests/test_B07a.py tests/test_meta_structure.py tests/test_B29*.py
331 passed, 2 deselected in 18.11s

git diff --name-status d74dd70..HEAD -- tests/   (INV-6)
A tests/ai_bank_helpers.py, test_AI_01/02/03.py, test_AI_core_untouched.py, test_AI_no_pii_media.py   (только A)
```

## Независимая проверка INV-13 (разрешённые дополнения)

Клон репозитория в scratchpad, в П3 в конец practice.ipynb добавлены markdown- и code-ячейка (новые id, `assert`), в генераторы П3 и П4 добавлена функция с `assert` и строка в конец `__main__`. Оба файла тестов: 31 passed. Дополнения под будущие AI-26/AI-29 проходят.

## Закрытие пробелов первого круга

1. Подмена socket: закрыто (socket.socket подменён, тест neg_8 проверяет, что создание сокета падает).
2. Тест заглушки kagglehub: закрыто (neg_8).
3. AST-страховка ветвлений в базовой generate: закрыто (neg_9).
4. Перечень покрытия ветвей П3 (80/40/26, пересечение пусто, окна): закрыто (внутри test_inv_4_generator_run_p3; формулировка «эквивалентность на синтетической панели»).

## Замечание

В docs/PROGRESS.md указано «29 тестов», фактически 31 (круг 2 добавил два). Незначительно; обновить при коммите.
