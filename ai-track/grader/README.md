# Грейдер AI-трека (AI-07: каркас, validate, report)

Только stdlib и `jsonschema`. Импорт: `sys.path.insert(0, "ai-track"); import grader`.

## Стадии

1. **validate** (`validate.validate(submission_dir, task)`) — формат `results.json`. Ошибка формата не
   равна неверному ответу. Проверки: файл есть; UTF-8 JSON без `NaN`/`Infinity`; схема `results`;
   `contract_version`; `task_id`/`variant_id`; множество полей `values` = поля задачи; для MC-поля
   `reps` и `seed`, `reps == mc.reps`. Метод вне `allowed_methods` — не ошибка формата (его оценивает
   `compare`, AI-09). Тексты ошибок не содержат значений сдачи и путей, кроме `results.json`.
2. **execute** — AI-08 (в `pipeline.grade` для валидных сдач: `NotImplementedError("execute — AI-08")`).
3. **compare** — AI-09.
4. **report** — `report.build_report`, `dumps`, `student_view`, `write`.

Ключ читается только **после** `validate`. `GraderInputError` — сломан вход преподавателя (задача, ключ,
конфиг, метаданные, поле `kind = "category"`): отчёт не пишется.

## Отчёт

`report.full.json` и `report.student.json` — одинаковая схема `grader-report`, детерминированные байты
(`sort_keys`, `indent=2`, `repr(float)`, `allow_nan=False`, LF в конце). Оценки нет, только наблюдения.
Студенческий вид (DL-14) — без `fields[*].reference` и без `tolerance.value` у `tolerance.kind = "mc"`.

Правило счёта `summary`: при `validate = invalid` — `{0, 0, "invalid"}`; иначе
`checks_total = 1 + Σ_поля (1 + [correctness ≠ not_checked])`, `checks_passed` — число `ok`
(execute `ok` = 1, `consistency == ok` = 1, `correctness == ok` = 1); `all_passed` iff passed == total.
