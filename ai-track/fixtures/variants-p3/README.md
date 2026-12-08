ФИКСТУРА — не рабочий вариант: синтетическая панель вместо Rossmann, entropy публична.

# Фикстура вариантов П3

Спека: `specs/AI-27.md` (AI-27b). Для тестов (`tests/test_AI_27b.py`) и как образец выхода
`ai-track/variants/p3/build.py`. Числа здесь посчитаны на **тестовой синтетической панели**
(`ai-track/variants/p3/synthetic_rossmann.py`), а не на Rossmann: это не данные курса и не ключ варианта.
Рабочие ключи, реестр, легенды вариантов и энтропия в репозиторий не попадают.

## Как получена

Выход команды (в каталог вне репозитория — внутри `build.py` отказывает), скопированный сюда без изменений:

```bash
python ai-track/variants/p3/build.py --out DIR --synthetic-panel 7 --entropy 20261209 --n-accepted 1 --allow-dirty
```

Энтропия 20261209 не совпадает с `SEED = 2027` генератора П3. scikit-learn доступен, поэтому в ключе есть поля
`adv_*`, `psi_*` (`self_checks.adv_fields_included = true`). Пересборка даёт те же файлы, кроме `generator.commit`
в ключе и `generator_commit` в реестре (коммит, на котором собрана фикстура).
`reason = "tolerated:cell-012"` у принятого кандидата: допускаемый assert `cell-012` (855 магазинов Rossmann)
на синтетической панели срабатывает (specs/AI-24c.md, C3).

`task.json` — **тестовая** задача со всеми полями ключа (`make_key.task_fixture(variant_id, manifest)`), нужна для
`check_key`; условие кейса и настоящий `task.json` — задача AI-28.

## Состав

| Путь | Что |
|---|---|
| `registry.csv` | реестр: строка на каждого кандидата |
| `keys/p3-group-offline/<variant_id>.json` | ключ принятого варианта |
| `data/<variant_id>/pilot_stores.csv` | легенда варианта (≈ 300 строк; панель Rossmann в вариант не входит) |
| `data/<variant_id>/manifest.json` | `[{path, sha256, rows}]` для `task.json.data` |
| `task.json` | тестовая задача со всеми полями `reference` |
