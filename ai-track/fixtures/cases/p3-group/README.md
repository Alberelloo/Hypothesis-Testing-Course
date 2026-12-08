ФИКСТУРА — эталонное решение для теста кейса, не раздаётся студентам.

# Фикстура решений кейса P1 на П3 (вторая пара)

Спека: `specs/AI-28.md` (критерий 4, AI28-INV-4, AI28-INV-7). Решение DL-23: эталонное и одно неверное решение лежат
в репозитории курса только для сквозного теста грейдера **на синтетической панели** (`ai-track/variants/p3/synthetic_rossmann.py`,
`write(dir, seed=7)` — не данные курса и не Rossmann) и фикстурной легенде `ai-track/fixtures/variants-p3/`. В раздачу
студентам (`ai-track/cases/p3-group/` без `teacher.md`, `ai-track/template/`, выход `make_task`) эти файлы не
попадают — это проверяет `cases.common.case_errors`.

| Путь | Что | Ожидание грейдера |
|---|---|---|
| `correct/src/solution.py` | эталонное решение: 8 полей кейса, функции — копия ячеек ноутбука П3 | `summary.status = all_passed` |
| `naive-yoy/src/solution.py` | то же, но в `yoy_effect` — наивный DiD второй волны | `yoy_effect`: `correctness = fail`; `misconception_id` — из `ai-track/variants/p3/known_errors.toml`, пока там пусто — `null` |

`results.json` и панель не хранятся: тест пишет синтетическую панель во временный каталог, собирает папку варианта
(`task.json` из `make_task`, легенда фикстуры, `train.csv`, `store.csv`) и папку сдачи, `results.json` — запуском
`python src/solution.py`, как группа. Эталонное решение копирует функции ноутбука (песочница грейдера ноутбук не
читает): дрейф ноутбука против копии ловит AI28-INV-4 — значения решения сверяются с ключом фикстуры и с исполнением
ячеек ноутбука (`variants/p3/make_key.py::run_candidate`) на той же синтетической панели.
