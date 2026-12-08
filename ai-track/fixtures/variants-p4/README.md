ФИКСТУРА — не рабочий вариант: entropy публична, ключ восстанавливается из кода.

# Фикстура вариантов П4

Спека: `specs/AI-30.md`. Для тестов (`tests/test_AI_30*.py`) и как образец выхода
`ai-track/variants/p4/build.py`.

Получено командой (выход вне репозитория, затем скопировано сюда **без CSV варианта** — ≈ 4.4 МБ):

```bash
python ai-track/variants/p4/build.py --out DIR --entropy 20261208 --n-accepted 1 --allow-dirty
```

| Путь | Что |
|---|---|
| `registry.csv` | строка на каждого кандидата до первого принятого (`status`, `reason` по первому нарушению M0–M8) |
| `keys/p4-group-sequential/<variant_id>.json` | ключ принятого варианта |
| `data/<variant_id>/manifest.json` | `[{path, sha256, rows}]` CSV варианта (сам CSV не хранится; восстанавливается сборкой) |
| `task.json` | тестовый `task` (все поля `reference`, `allowed_methods` по таблице спеки); условие кейса — AI-31 |

`generator.commit` и `generator_commit` в реестре — коммит рабочего дерева на момент сборки фикстуры.
