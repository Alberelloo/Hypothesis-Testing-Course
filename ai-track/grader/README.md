# Грейдер AI-трека (AI-07: каркас, validate, report; AI-08: execute)

Только stdlib и `jsonschema`. Импорт: `sys.path.insert(0, "ai-track"); import grader`.

## Стадии

1. **validate** (`validate.validate(submission_dir, task)`) — формат `results.json`. Ошибка формата не
   равна неверному ответу. Проверки: файл есть; UTF-8 JSON без `NaN`/`Infinity`; схема `results`;
   `contract_version`; `task_id`/`variant_id`; множество полей `values` = поля задачи; для MC-поля
   `reps` и `seed`, `reps == mc.reps`. Метод вне `allowed_methods` — не ошибка формата (его оценивает
   `compare`, AI-09). Тексты ошибок не содержат значений сдачи и путей, кроме `results.json`.
2. **execute** (`execute.execute(submission_dir, variant_dir, timeout_s)`, AI-08) — два прогона
   `src/solution.py::run(data_dir)` в песочнице на копии данных **варианта** (`data/` сдачи игнорируется).
   Статусы: `ok`, `error`, `timeout`, `nondeterministic` (байты канонического вывода двух прогонов
   различаются; чисел в отчёте нет). Таймаут — `ppa_11.value` секунд из `config/pre_pilot.toml` на **каждый**
   прогон (DL-15), худший случай — 2 × `ppa_11.value` на сдачу. `ExecResult.detail` — диагностика для
   преподавателя, в отчёт не попадает. В `pipeline.grade` после `execute ok` — `NotImplementedError("compare —
   AI-09")`; при прочих статусах пишется отчёт с `fields = []`.
3. **compare** — AI-09.
4. **report** — `report.build_report`, `dumps`, `student_view`, `write`.

Ключ читается только **после** `validate` и `execute`. `GraderInputError` — сломан вход преподавателя (задача, ключ,
конфиг, метаданные, поле `kind = "category"`): отчёт не пишется.

## Отчёт

`report.full.json` и `report.student.json` — одинаковая схема `grader-report`, детерминированные байты
(`sort_keys`, `indent=2`, `repr(float)`, `allow_nan=False`, LF в конце). Оценки нет, только наблюдения.
Студенческий вид (DL-14) — без `fields[*].reference` и без `tolerance.value` у `tolerance.kind = "mc"`.

Правило счёта `summary`: при `validate = invalid` — `{0, 0, "invalid"}`; иначе
`checks_total = 1 + Σ_поля (1 + [correctness ≠ not_checked])`, `checks_passed` — число `ok`
(execute `ok` = 1, `consistency == ok` = 1, `correctness == ok` = 1); `all_passed` iff passed == total.

## Песочница: что гарантирует и чего нет

Реализация — `execute.py` (родитель) и `_runner.py` (дочерний процесс), только stdlib, Linux.

**Что делается.**

- Каждый прогон — в новой папке `grader-*` (`tempfile.mkdtemp`): `src/` — копия `src/` сдачи, `data/` — копия
  данных варианта, `tmp/`. Папка удаляется после прогона. Сдача с любой символической ссылкой в `src/` —
  `error` (`detail = "symlink"`) до копирования. Ни ключ, ни путь к нему, ни `results.json` в папку, argv и
  окружение не передаются.
- Процесс: `python -s -P _runner.py <work>`, `cwd = work`, `stdin = /dev/null`, отдельная группа процессов
  (`start_new_session`); при таймауте вся группа убивается `SIGKILL`. Окружение строится с нуля: `PATH`,
  `HOME = work`, `TMPDIR = work/tmp`, `LANG`/`LC_ALL = C.UTF-8`, `PYTHONHASHSEED = 0`,
  `PYTHONDONTWRITEBYTECODE = 1`, `OMP/OPENBLAS/MKL/NUMEXPR_NUM_THREADS = 1` — переменные родителя (токены,
  API-ключи) не наследуются. `-I`/`-E` не используются: они отключили бы `PYTHONHASHSEED`.
- Аудит-хук (`sys.addaudithook`) бросает `PermissionError("песочница грейдера: <событие>")` на чтение вне
  разрешённых корней (`_runner.allowed_roots(work)`: `work`, `sys.prefix`, `sys.base_prefix`,
  `sys.exec_prefix`, `sys.base_exec_prefix`, `/dev/null`, `/dev/urandom`, `/usr/share/zoneinfo`,
  `/etc/localtime`), на запись/удаление/переименование/создание папок вне `work`, на листинг и `glob` вне
  корней, на любое событие `socket.*`, `urllib.Request`, а также на порождение процессов
  (`subprocess.Popen`, `os.system`, `os.exec`, `os.posix_spawn`, `os.spawn`, `os.fork`, `os.forkpty`). Пути
  сравниваются после `Path.resolve()`. Дополнительных системных путей не понадобилось: фикстура `correct`
  (numpy + pandas) проходит с этим списком.
- Ответ — последняя строка stdout (на время `run()` `sys.stdout` подменён на stderr); `values` проверяются
  подсхемой `results.properties.values`, `decisions` — объект строк, иначе `error` (`bad output`).

**Чего песочница не гарантирует.**

- Аудит-хук видит только Python-уровень. Нативный код — `ctypes`, C-расширения с прямыми `open`/`fopen`/
  `connect`, системные вызовы через `ctypes.CDLL` — его **обходит**. Блокировать `ctypes.dlopen` нельзя: его
  вызывает импорт `ctypes`, нужный numpy. Студенческий код может также снять хук косвенно (например, через
  `ctypes` изменить память интерпретатора).
- Нет лимитов памяти и диска, нет отдельного пользователя ОС: код читает всё, что читает Python-уровень
  внутри разрешённых корней (в том числе окружение Python целиком), и работает с правами грейдера.
- Поэтому песочница защищает от **обычного кода и случайностей** (сеть в библиотеке, чтение «соседних»
  файлов, утечка переменных окружения, зависание), но **не от целенаправленного обхода**. Сильная изоляция
  — отдельный пользователь ОС без доступа к ключам, контейнер без сети или виртуальная машина у
  преподавателя — внешняя зависимость, вне AI-08. Ключ варианта не должен лежать внутри разрешённых корней
  (в частности, внутри окружения Python).
- `nondeterministic` — достаточное, не необходимое условие: код, случайно совпавший в двух прогонах, пройдёт.
  Однопоточный BLAS убирает различие порядка суммирования между прогонами, но не между машинами (это — допуски
  AI-09).
