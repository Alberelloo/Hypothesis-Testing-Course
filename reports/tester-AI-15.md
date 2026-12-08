# Отчёт тестера AI-15 (коммит f23388e)

## Прогоны
- `pytest -v tests/test_AI_15.py` (slow включён): 23 passed, 97 с (Pandas4Warning из генератора П4 — вне задачи).
- Ручной запуск `ai-track/rehearsal/run.py` в каталог вне репозитория: p5/naive, p3/naive, p4/naive, p5/correct — rc 0,
  8 шагов `ok`, `all_ok = true`. `git status` после прогона и после pytest — чистый.
- Шаг 5 не заглушка: отчёты различаются по решению. correct → `all_passed`, `expected_fail = null`;
  naive → `some_failed`: П5 `cluster_p`/MC-trust-4a, П3 `yoy_effect`/MC-trust-5b, П4 `ni_upper_min`/MC-sequential-1a.
- Шаги 3–4 исполняются реально: smoke зелёный (5–11 с на кейс), снимок `transport = manual`, `status = ok`, по 2 группы.

## Инварианты
| INV | Тест | Итог |
|---|---|---|
| AI15-INV-1 | `test_inv1_end_to_end` ×6 (поле и misconception_id сверены с `known_errors` ключа, не литералом) | ok |
| AI15-INV-2 | `test_inv2_distribution_has_no_key` ×3 (клон на коммите раздачи) + `test_inv2_detector` | ok |
| AI15-INV-3 | `test_inv3_no_network` (счётчик `connect` = 0, remote — локальные абсолютные пути), `test_inv3_offline_env` | ok |
| AI15-INV-4 | `test_inv4_snapshot` ×6 (sha = rev-parse main, sha256 архива, пересборка bundle побайтно, тегов нет) | ok |
| AI15-INV-5 | `test_inv5_p4_final_and_retention` (p4-final по схеме, path manual, роль из конфига, 0 due) | ok |

Дополнительно: отказ при workdir внутри репозитория / непустом / неверном входе; негативный детектор «неверное решение при ожидании correct».
INV-6 (`git diff --name-status d74dd70..HEAD -- tests/`): M только у test_B13h/test_Q05 (DL-22, не этот коммит); коммит AI-15 добавил один тест.

## Замечания
- Тегов сдачи нет (DL-29): `sha` = `main`, сдача — bundle в `inbox/`. Расхождение со спекой задокументировано в README и PROGRESS.
- Дефектов в чужих модулях не найдено.
