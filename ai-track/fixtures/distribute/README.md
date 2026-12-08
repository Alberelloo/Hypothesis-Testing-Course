# Фикстуры раздачи (AI-14)

Минимальные входы для `tests/test_AI_14.py`. Каталог кейса и вариантов тест собирает в `tmp_path`:
`task.template.json` — это `fixtures/variant/task.json` без `variant_id` и `data`; данные варианта —
`fixtures/variant/data/`. Здесь лежат только `case/rubric.toml`, `case/results.case.schema.json` (достаточные
для `cases.common.load_case`) и образец `roster.csv`. Логинов, токенов и ключей нет.
