# Тестирование AI-41 (прогон ревьюера)

Коммит `60fa014` (ветка `feat/ai-impl`), интерпретатор `/root/Hypothesis-Testing-Course/.venv-tests/bin/python`.

## Прогоны

| Набор | Команда | Итог |
|---|---|---|
| Быстрые | `pytest -m "not slow" tests/test_AI_01.py test_AI_02.py test_AI_03.py test_AI_39.py test_AI_41.py test_AI_27a.py test_AI_27b.py test_AI_28.py test_B12bank.py test_Q01.py test_Q04.py test_AI_05.py test_AI_10.py` | **237 passed, 7 deselected, 41.6 с** |
| Slow | `pytest -m slow tests/test_AI_28.py -rA` | **1 passed, 10.2 с**; вывод: `misconception_id yoy_effect = MC-trust-5b` |

`test_AI_05` и `test_AI_10` добавлены сверх списка формана: первый — критерий приёмки 5 спеки, второй — обязателен
по брифу для ревьюеров.

## Инварианты → тесты

| Инвариант | Тест | Итог |
|---|---|---|
| AI41-INV-1 (5 вопросов, A верный, ID 5b/5c/5d, схема `p2-question`, префикс файла не изменён) | `test_AI_41::test_AI41_INV1_structure` | pass |
| AI41-INV-2 (подстроки условий, «при отборе» в заблуждении B, детекторы чисел/R1/RB/OLD_RE) | `test_AI_41::test_AI41_INV2_content` | pass |
| AI41-INV-3 (`known_errors.toml` — одна секция; ключ фикстуры = `naive_did_effect`; прочий JSON без изменений) | `test_AI_41::test_AI41_INV3_known_errors_and_fixture_key`, `test_AI_27a::test_inv_7` | pass |
| AI41-INV-4 (`test_AI_39`: 63 → 66, хвост вопроса 5, детекторы по ключам базы, самопроверки) | `test_AI_39::test_AI39_INV1/INV3/INV4` | pass |
| AI41-INV-5 (сквозной: `naive-yoy` → `MC-trust-5b`) | `test_AI_28::test_inv4_end_to_end` (slow) | pass |
| Решение формана 2 (`test_AI_03` inv3/inv4 со свидетелями) | `test_AI_03::test_inv3_old_sets_minimal[*]`, `test_inv4_index_minimal`, `test_inv1_index_table` | pass |

## Мутационная проверка (клон в scratchpad, рабочее дерево не трогалось)

| Мутация | Падает |
|---|---|
| Лишняя строка после `</details>` вопроса 5 | `test_AI_03::test_inv3[05-p3]` |
| Дописан второй вопрос (`## Вопрос 6.`) | 5 тестов (AI_03, AI_39, AI_41) |
| Правка строки 9 (вопрос 1) в 05-p3 | `test_AI_03::test_inv3[05-p3]`, `test_AI_39::INV3`, `test_AI_41::INV1` |
| Ячейка «Вопросов» П1 в индексе 4 → 5 | 2 теста (AI_03 inv1, inv4) |
| В `known_errors.toml` `MC-trust-5b` → `MC-trust-5c` | `test_AI_41::INV3` |

Свидетели работают: каждая из мутаций, которые запрещает решение формана 2, приводит к падению.

## Логи
`/tmp/claude-0/s/784499173140/scratchpad/ai41-fast.log`, `/tmp/claude-0/s/784499173140/scratchpad/ai41-slow.log`.
