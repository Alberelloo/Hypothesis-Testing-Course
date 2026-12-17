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

Пересобрана в ENV-63c (долг AI-трека после ENV-37c — данные П4 по единой схеме practice-data/1): та же команда в образе
`course-tests`; зёрна кандидатов идут от entropy, поэтому ID и число кандидатов прежние — принят 16-й, `v-f92affea5b89`,
данные, ключ и реестр посчитаны по новым данным (CSV 168 455 строк, sha256 `1c0c4061…`). `--allow-dirty` — как в исходной
сборке: в дереве были незакоммиченные правки `ai-track/variants/p4/build.py` (запись `data/truth.csv` во временный
рабочий каталог `Session`). Ключ: `stop_day_gst` = 4, `harm_day` = 12, `ni_upper_min` = 0.00338 (день 26),
`cancel_p1_d14` = 0.00036.
