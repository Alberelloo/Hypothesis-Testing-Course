# G1. Сдача, лог, автопроверка, грейдер, голосовая защита как оценка

**Дата:** 2026-12-25. **Роль:** лёгкий агент-инвентаризатор G1 (DeepSeek Flash).
**Зона:** `ai-track/` (grader, p4, distribute, template, contracts, rehearsal, approbation), `practice-kit/kit/`, оценка устного билета и голосовой защиты, интеграции. **Не трогал** `env/`, контент практик (кроме вынужденных точек пересечения: `env/practice.py` читал для понимания student-версии), `voice-defence` не изменял.
**Метод:** чтение кода/документов, выборочные pytest-прогоны. Внешние сервисы не поднимал, пакеты не устанавливал.

---

## 0. Короткий вывод

- **P4/грейдер/снимок — старый AI-трек и он существует**: `ai-track/grader` (validate → execute → compare → report), `ai-track/p4` (пакет, банк, транскрипция, финализация человеком, аналитик), `distribute` (ростер → снимок → `batch_grade`), `template`, контракты, `rehearsal`, `approbation`. Это **не** контур под ADR 0050: всё построено вокруг групповых кейсов `p*-group`/`p5-group` и `results.json` формата `src/solution.py::run()`.
- **Нового лога агента нет**: каталога `ai-track/agentlog/` и файла `agent-log.json` в коде нет (упоминания только в `docs/decisions/0035`, `docs/design/product-architecture.md` и брифе). Шаблон по-прежнему знает лишь свободный `submission/agent_transcript.md`; P4 требует `agent-dialog.md`.
- **Новового P4 v2 нет**: `p4/package.py:15` `PACKAGE_VERSION = 1`; `contracts/p4-package.schema.json:55-79` — `defense` без `kind`, только `transcript_path/duration_s/sha_link`; `async_note` и `defense.kind` в коде не встречаются. `nbcheck`/блока `notebook` в `grader-report` нет.
- **Голосовая защита как оценка**: сервис `voice-defence` умеет критерии с настраиваемыми уровнями (0–2), черновик оценки от LLM и финализацию человеком (`app/models.py:173-186`, `app/verifier_worker.py:39-62`). Но это **общий** контур «защита по загруженным материалам»; отдельного «устного билета по лекции» (без материалов, 5–7 минут, накопительный вес ~10%) нет, связи с оценкой курса/журналом оценок нет.
- **Автопроверка шагов**: в `practice-kit` check-ячейки встроены в ноутбук и исполняются на **эталонной** сборке (`build.py:575-610`). В student-версии остаются только self-проверки согласованности без ключа; checkpoint-решения/проверки вырезаны (`env/practice.py:226-231`). Отдельного раннера «прогнать чек-ячейки по сдаче студента» нет. Связей `practice-kit ↔ ai-track` в коде нет (поиск по ссылкам пуст).
- **Оценки за практику в новом формате нет**: рубрики `practice-kit` — markdown-таблицы (3 уровня), `P4 finalize` — уровни 0–2 без суммарного балла и весов (`p4/finalize.py:45-92`), журнала оценок/взвешивания нет (`docs/decisions/0050-practice-format.md:231` прямо оставляет «рубрика и журнал оценок — отдельной задачей»).
- **Сборка практик ещё в старом формате**: `practice-kit/kit/schema.py:27-31` — `WARMUP_MINUTES=10`, `CHECKPOINT_COUNT=3`, `CHECKPOINT_MIN=10/max=15`; `practice-kit/README.md:180-194` описывает `self → warmup → checkpoint ×3 → wrapup`. Это **противоречит C11** и не содержит нового сценария (билет/разбор/окно сдачи).
- **Работает ли**: `grader` validate/report — 9 выбранных тестов прошли; валидатор practice-kit — 3 выбранных теста прошли, 18/25 в одном файле прошли при 73 ошибках `tmp_path` из-за sandbox (не дефект). Исполнение `grader.execute` в этой среде не проверено: `tempfile`-каталоги дают `PermissionError`; по `docs/PROGRESS.md:582-583` AI-трек на Windows вне контейнера не работает по построению (POSIX).

---

## 1. Что есть и что реально работает

### 1.1 `practice-kit/kit/` — сборка практик, ключи, числа, «автопроверка»

**Что есть (чтение кода + история тестов):**

- `practice-kit/kit/build.py` — сборщик: DGP → эталоны/проверки → реестр чисел → текст → исполнение ноутбука → student-версия → манифест.
  - Эталон каждого шага исполняется как ячейка ноутбука; его `publish()` пополняет `REGISTRY`. Сборка проверяет, что эталон опубликовал **ровно** объявленные `NUMBERS` (`build.py:575-610`, `declared_numbers`, `_strip_docstring`).
  - Check-ячейки не являются отдельной стадией: они встроены в ноутбук и выполняются просто как код в общем прогоне (исключение → `BuildError`).
  - `numbers.json` (список записей реестра: key/value/fmt/kind/cell/text) пишется в `out/<кейс>@<версия>/numbers.json` (`build.py:643-648`).
  - `data/truth.json` — ключ; пишется в `data/` и **не копируется** в `student/data` (`build.py:634`; `env/practice.py:351-369` `_copy_handout_data_src` исключает `truth*`).
  - Манифест фиксирует сид, устойчивость, sha таблиц/ключа/реестра/ноутбуков, версии окружения (`build.py:657-686`).
  - Сборка воспроизводима в одном окружении, ноутбук исполняется детерминированно (`_canonical_options`).
- Скелеты `practice-kit/skeletons/p1…p7`: у каждого шага `solution/<id>.py` (с `NUMBERS`) и `check/<id>.py` (assert'ы, некоторые читают `data/truth.json`). Рубрики — `rubrics/<тип>.md`, таблица «не достигнут/частично/достигнут» (3 уровня), 4–6 критериев.
- `practice-kit/out/` содержит 8 собранных комплектов (`p1-test`, `p2…p7 @1`, `p3@1b`): `practice.ipynb`, `student/practice.ipynb`, `numbers.json`, `numbers.md`, `manifest.json`, `report.md`, `rubrics.md`, `data/truth.json`. Т.е. сборка для P1–P7 фактически выполнялась.
- Модули `practice_kit/__init__.py` — прокладка на `practice-kit/kit`.

**Как устроена автопроверка (фактически):**

1. **На эталонной сборке.** Check-ячейки выполняются при `build()`; если assert падает — `BuildError`, комплект не пишется. Это проверка реализуемости эталона/ключа и консистентности, а не проверка произвольной сдачи студента.
2. **В student-ноутбуке.** `student_notebook()` (`env/practice.py:310-348`) вырезает из checkpoint ячейки с ролями solution/check/discussion (`env/practice.py:226-231`) и вставляет 2 заготовки на точку. Self-ячейки с тегами `solution`/`check` остаются, но их role в metadata — `task`, поэтому не вырезаются. При этом в student-версии **нет `data/truth.json`**, и self-check'и — это проверки внутренней согласованности (assert'ы на свои же переменные), а не сверка с ключом (проверено на `practice-kit/out/p1-test/student/practice.ipynb`: 0 вхождений `truth`, 34 `assert`; check-ячейки K1 в student отсутствуют).
3. **Checkpoint-проверки с ключом** остаются только в teacher-ноутбуке (например, `skeletons/p1-clt-delta/check/K1.py` читает `data/truth.json`).
4. **Отдельной функции/CLI «проверить сдачу студента» нет.** Поиск по `practice-kit/kit/*.py` не нашёл `run_check`/`check_student`/подобного; в `ai-track` нет ссылок на `practice_kit`/`numbers.json`/`truth.json`.

**Вердикт по автопроверке (C4):** `ЧАСТИЧНО`. Ключи и инварианты есть, но:
- проверить **индивидуальную сдачу** автоматически сейчас нельзя без ручного запуска teacher-ноутбука/копирования assert'ов;
- студент не получает сигнал «сходится / не сходится» по ключу — только self-consistency своих self-шагов;
- в student-версии checkpoint-проверки отсутствуют.

**Инварианты/тесты, которые это покрывают (выборочно):**
- `tests/test_ENV34a.py` — схема каркаса, 3 уровня рубрик, отсутствие чисел вне реестра (`ENV34a` 25 тестов);
- `tests/test_ENV34c_p1.py:70-134` — раскладка: `self=[25,30]`, `warmup=10`, `checkpoint×3` суммы 42, «90 минут» (`test_skeleton_layout_and_steps_large`);
- `tests/test_ENV34c_p1.py:233-258` — student-версия без truth/solution чекпоинтов; решения self-фаз остаются; в student-коде нет `truth`;
- `tests/test_ENV34b.py` — DGP-детерминизм, ключ воспроизводится, числа только из реестра (15 тестов);
- `tests/test_ENV34c_p1…p7.py` — по 9–10 тестов на каждый каркас.
- Многое требует `tmp_path`; в этой среде такие тесты падают **до** кода на `PermissionError` в pytest-temp (см. §2).

**Соответствие новому формату:** сборка/валидатор закрепляют старую раскладку (C11). Под ADR 0050 нужно менять схему фаз и тайминг (это зона контента/env, но `practice-kit/kit/schema.py` и `validate.py` — часть той же связки).

### 1.2 `ai-track/grader/` — грейдер AI-трека

**Что есть:** `ai-track/grader/{validate,execute,compare,report,pipeline}.py`, `__main__.py`, `_runner.py`, README.
- Вход: `--submission DIR --variant DIR --key FILE --repo-id --sha --transport --out`. Сдача должна содержать `results.json` и `src/solution.py::run(data_dir)` (`grader/pipeline.py::grade`, `grader/README.md:5-41`).
- `validate.validate` → `execute.execute` (два прогона `run()`, копия `data/` варианта, аудит-хук, таймаут) → `compare.compare_fields` (consistency/correctness/misconception) → `report`.
- Отчёт `grader-report` — **наблюдения, не оценка**; в нём `summary.checks_*`, `fields[]`; нет `notebook` и нет `agent_log` (схема закрыта, `contracts/grader-report.schema.json`, `additionalProperties: false`).
- Песочница — только stdlib + POSIX (`README.md:55`: «Linux»); `execute.py:103-132` использует `start_new_session`, `os.killpg` (POSIX).
- `docs/PROGRESS.md:582-583`: «AI-трек (грейдер, репетиция) на Windows вне контейнера не работает по построению (POSIX…)».

**Проверки (что запускалось):**
- `pytest tests/test_AI_07.py` (validate/report, без исполнения) — 9 выбранных тестов: **9 passed** (4.9 c).
- `tests/test_AI_08.py::test_inv3_fixtures_ok[correct]` — pytest упал на `tmp_path` (`PermissionError`), не на коде.
- Прямой вызов `grader.execute.execute(fixtures/submissions/correct, fixtures/variant, 60)` в этой среде: `PermissionError` в `shutil.copytree` при копировании в `tempfile.mkdtemp` (`execute.py:108`). **Не проверено** исполнение; причина среды/платформы (см. выше), не вывод о логике.

**Вывод:** рабочий инструмент для **старого** формата `results.json` AI-трека. Не умеет: читать практику-ноутбук, `numbers.json`, `truth.json`, `agent-log.json`; запускать `practice-kit` check-ячейки; давать блоки `notebook`/`agent_log`. Для ADR 0050 не подходит без адаптера.

### 1.3 `ai-track/p4/` — защита, пакет, финализация человеком, аналитик

**Что есть:** `package.py`, `batch.py`, `finalize.py`, `analyst.py`, `calibrate.py`, `interfaces.py`, `bank.py`, `transcribe.py`, `retention.py`, `question_bank/p5-group.toml`, `prompts/*.md`, схемы.
- `package.build_package()` (`package.py:33-58`): `PACKAGE_VERSION = 1`; требует `decisions.md` и **`agent-dialog.md` в корне**; `files = {code: src/*.py, decisions, agent_transcript: agent-dialog.md}`; `defense = {transcript_path, duration_s, sha_link}`; без `consent.given` — `ValueError`. Пакет без отчёта грейдера не строится (тесты `test_AI_17`).
- `finalize.build_final()` (`finalize.py:56-92`): уровни 0/1/2 по всем критериям рубрики, `path` = manual/ai_assisted, `overrides` с причинами; **суммарного балла нет** (`p4/README.md:81`).
- `analyst.py`/`batch.py`: модель-аналитик — черновик сводки; `status=draft`; `grader_ref` только на поля отчёта; режим `summative` отвергается; провайдер по умолчанию `manual`.
- `calibrate.py` — калибровка PPA-01…03; `question_bank/` — **только `p5-group.toml`**; `prompts` — 2 шаблона; `glossary/p5-group.txt`. Т.е. P4 настроен на **P5-group**, не на индивидуальные кейсы.
- Статус по README: пилот P4 — «внешняя проверка после финализации»; AI-17/AI-18 реализованы, но нужны внешние провайдеры; офлайн-транскрипция (faster-whisper) — вне CI; облачные провайдеры — заглушка.

**Чего нет для ADR 0050:**
- `defense.kind` (`slot`/`async_note`), `sha_link` без kind; асинхронной записки в модели пакета нет (только тексты в docs).
- Нормализованного `submission/agent-log.json` и `agent-log.raw/`: P4 по-прежнему ищет `agent-dialog.md` в корне; хеша сырого лога в пакете нет.
- Ноутбука/кода решений в пакете нет: `files.code` — только `src/*.py`, `notebooks/*.ipynb` не включаются (`package.py:39`), `nbcheck`/экстракта ноутбука нет.
- Нет вопросов типа `material` по ноутбуку/логу; банк один — `p5-group`.
- Нет привязки «голос записан до разбора»: нет поля времени записи и проверки относительно разбора; `sha_link` только связывает с SHA.

**Проверки:** `tests/test_AI_17.py` (28 тестов), `test_AI_18.py` (13), `test_AI_38.py` (14) не запускались (часть требует внешних моделей/транскрипции/`tmp_path`). Внешние сервисы не поднимались.

### 1.4 `ai-track/distribute/` — раздача, снимок, батч

- `roster.csv`: `repo_id,variant_id,group_id,transport` (`fixtures/distribute/roster.csv`; `read_roster` в `distribute.py` требует уникальный `repo_id`; `group_id` не валидируется на «групповость»).
- `snapshot.py`: пишет `snapshots/<task_id>/<deadline>.csv` с колонками `repo_id,sha,transport,archive_sha256,status` и `.log`, архивы bundle/zip. **Колонки студента/группы в самом снимке нет** — только `repo_id`; сопоставление со студентом — через ростер/`assignments.csv`.
- `batch_grade.py`: для `status=ok` сверяет sha256 архива, выгружает дерево SHA, вызывает `python -m grader` в `ai-track`, пишет отчёты `<out>/<repo_id>/`; stdout — `<repo_id>: <summary.status>`. **Агрегатора по всем студентам (распределение ошибок/типичные ошибки) нет**: только построчные статусы и `batch.log`.
- `transport.py` — manual (bundle/zip из inbox) и github (API, требует токен); по README внешний GitHub-контур не проверен на живой организации.
- `snapshot` — единственный «акт сдачи» (DL-29), работает по `repo_id`; **индивидуальный ростер технически возможен** (одна строка = один `repo_id`), но старые кейсы/банк — `p*-group`; отдельного поля `student_id` и модели «студент → работа» нет.

**Проверки:** `tests/test_AI_14.py` (23 теста) не запускались. `test_AI_15.py` (12) — репетиция.

### 1.5 `ai-track/template/`, `student/WORKFLOW.md`

- В шаблоне: `src/solution.py`, `decisions.md`, `tools/smoke.py`, `tools/results.schema.json`, `.github/workflows/smoke.yml`, `requirements.txt`, `.gitignore` (исключает аудио). **Нет `notebooks/`, нет `submission/`, нет `agent-log.json`**.
- `README.md` шаблона и `WORKFLOW.md` упоминают только `submission/agent_transcript.md` (`README.md:21`, `WORKFLOW.md:30`). Это не нормализованный лог и не проверяется грейдером.
- Smoke проверяет `results.json`, исполнение `run()`, consistency — не ключ; «smoke не знает правильных ответов».
- Шаблон рассчитан на старый AI-трек (`task.json` + `results.json` + `src/solution.py`), а не на практику-ноутбук `practice-kit`.

### 1.6 `ai-track/contracts/`

Схемы: `task`, `results`, `variant-key`, `registry-row`, `grader-report`, `p4-package`, `p4-summary`, `p4-final`, `appeal`, `p2-question`. Плюс `examples/` (валидные/невалидные). Есть `contracts/README.md`.
- `grader-report.schema.json` — без `notebook`/`agent_log`.
- `p4-package.schema.json` — v1, без `defense.kind`; `agent_transcript` — строка пути.
- `p4-summary` — `criteria[].proposed_level` 0–2, `evidence.kind ∈ {code, decisions, agent_transcript, defense}`, `grader_ref`; нет балла.
- Отдельного контракта `agent-log`/`agent_log` нет.

### 1.7 `rehearsal/`, `approbation/`

- `ai-track/rehearsal/run.py` (и README): офлайн-репетиция **старого** цикла `P5/P3/P4-group`: ключ → раздача → снимок → грейдер → P4 replay → retention. Не покрывает ADR 0050 (нет индивидуального практикума, лога, билета, окна). Проверки — `tests/test_AI_15.py` (12 тестов), не запускались; на Windows — см. §2.
- `ai-track/approbation/` — чек-листы/инструкции (`p1-p3.md`, `p1-p4.md`, `p1-p5.md`, `p2.md`, `p4.md`), формы PPA. Описывают старый формат (P2-разминка, P1, групповые защиты P4), не новый. Проектные артефакты; не тесты.

### 1.8 `agentlog/` — отсутствует

- Каталога `ai-track/agentlog/` нет; `normalize.py` не существует.
- Поиск по репозиторию (код+документы): `agent-log.json|agent-log.raw|agentlog` встречается только в `docs/decisions/0035-submission-without-mr.md:58`, `docs/design/product-architecture.md:303/325`, брифе. Т.е. **только проектные документы**.
- Следствие: SUB-4/5/7 (детерминированные наблюдения лога, `agent_log: missing`, хеш сырого лога) не реализованы; P4 v2 не существует.

### 1.9 Голосовая защита как оценка (`C:\Users\Ivano\Desktop\voice-defence`, только чтение)

Что подтверждено кодом:
- `app/models.py:173-186` — `Assessment` (`status` по умолчанию `draft`, `criteria_results` JSON, `finalized_by`, `finalized_at`).
- `app/verifier_worker.py:39-62` — проверка выхода по критериям: `level` целое, допустимый диапазон берётся из `levels` конфигурации; т.е. **0–2 настраивается** (в админке дефолт-подсказка `0 — не раскрыто / 1 — частично / 2 — полностью`, `app/static/admin.js:903-910`).
- `app/models.py:80-98` — `Pipeline`: `name`, модели, `dialog_config`/`verifier_config`, `default_duration_s`, лимиты файлов; **поля «тип»/«билет» нет**. Пайплайн «билет» можно лишь эмулировать конфигурацией (вопросы+пустые материалы+короткая длительность).
- `app/routers/student_ws.py:421-457` — `question_bank` и `probing_instructions` берутся из snapshot диалоговой модели; файлы опциональны (`_build_session_config` просто склеивает загруженные; обязательности файлов в коде не увидел). Т.е. контур «вопросы без материалов» технически возможен.
- README: «финальное решение всегда принимает человек»; есть экспорт ZIP (транскрипт, метаданные, файлы, аудио, оценка).

Чего нет для C2/C6:
- отдельного типа «устный билет по лекции N», привязки «лекция → банк билетов», распределения билетов, хронометража 5–7 минут (есть `default_duration_s` в конфиге пайплайна, но дефолт 900 с и это не регламент);
- накопительного веса/суммарной оценки курса; журнала оценок; связи `assessment` с `submission_id`/`sha`/практикой (в моделях `voice-defence` нет полей курса/практики — только `Link`/`Session`);
- кода интеграции курса с `voice-defence`: в репозитории курса ссылок на сервис в коде нет (только `docs/design/voice-defense/*`); в `voice-defence` — нет импортов/клиентов курса;
- тесты сервиса (`tests/` — 21 файл) не запускались: нужен PostgreSQL/внешние провайдеры; не проверялось.

Вывод по голосу как оценке: **ЧАСТИЧНО**. Механика «критерии 0–2 + черновик LLM + финализация человеком» есть; «устный билет» как отдельный короткий контур и его вклад в оценку — нет.

---

## 2. Что запускалось (и результаты)

Окружение: `.venv-tests\Scripts\python.exe -m pytest`, `PYTHONDONTWRITEBYTECODE=1`, `-p no:cacheprovider`; пакеты не устанавливались.

| Команда/тесты | Результат | Толкование |
|---|---|---|
| `tests/test_ENV34a.py` (валидатор practice-kit) | **18 passed, 73 errors** | Ошибки — `PermissionError` на `pytest-of-Ivano` в `tmp_path` (WinError 5), тесты не дошли до кода. Не дефект продукта. |
| `tests/test_ENV34c_p1.py::test_skeleton_valid_strict` + `test_ENV34a.py::test_env127_skeleton_schema` + `test_env128_skeleton_has_no_context` | **3 passed** | Валидатор/схема работают. |
| `test_ENV34c_p1.py::test_student_version_has_no_truth_or_solution` | **error** (tmp_path PermissionError) | не проверялся прогоном; факт student-версии дополнительно проверен чтением `out/p1-test/student/practice.ipynb` → `truth` 0 вхождений. |
| `tests/test_AI_07.py` (6 имён, параметризация → 9) | **9 passed** | `grader` validate/report (без execute) работает. |
| `tests/test_AI_08.py::test_inv3_fixtures_ok[correct]` | error (tmp_path) | не проверено. |
| прямой `grader.execute(...)` на `fixtures/submissions/correct` | `PermissionError` в `execute.py:108` (`copytree` в `tempfile`) | в этой среде execute не проверить; POSIX-зависимость задокументирована. |
| `tests/test_AI_08` (23), `AI_09` (17), `AI_15` (12), `AI_17` (28), `AI_18` (13), `AI_38` (14), `ENV34b/c_*` | **не запускались** (время/внешние/`tmp_path`) | см. соответствующие разделы. |
| тесты `voice-defence` | **не запускались** | нужен PostgreSQL/внешние провайдеры. |

**Побочный эффект среды (честно):** попытка задать pytest `--basetemp` внутри `.cache\` создала пустой каталог `.cache\g1-pytest-87b99706`; удалить его не удалось (sandbox `PermissionError`). Файлов репозитория не менял.

---

## 3. Матрица соответствия ADR 0050 (C4–C6, C8, C10–C11)

| ID | Требование (в части моей зоны) | Статус | Основание |
|---|---|---|---|
| **C4** | Индивидуальный кейс; свой агент/сессия/лог/результат; кейс целиком; автопроверка возможна | **ЧАСТИЧНО** | Ростер/снимок адресуются по `repo_id` (можно по строке на студента), но `group_id` и все AI-кейсы/банк — `p*-group`/`p5-group`; идентичности студента и per-student контура нет. Автопроверка сдачи — только build-time эталона; CLI для сдачи студента нет; в student-ноутбуке есть self-consistency, но не сверка с ключом. |
| **C5** | Сдача: результат/код + лог сессии + голосовая защита; голос до разбора; лог не балл | **НЕ ГОТОВО** | Лога нет (`agentlog` отсутствует; шаблон — `agent_transcript.md`; P4 — `agent-dialog.md`). P4 package v1 без notebook, без kind записки; голос — только старый слот-транскрипт. Проверки «голос до разбора» нет. Формально лог не входит в балл — потому что его вообще нет. |
| **C6** | Билет 0–2; кейс+голос — основная оценка; разбор формирующий; первая сдача; скорость не оценивается; первый кейс учебный | **НЕ ГОТОВО** (есть кирпичи) | Voice-defence умеет критерии с уровнями 0–2 и финализацию человеком; P4 `finalize` — уровни 0–2 по критериям. Но нет весов, накопительного журнала, ticket-контура, политики первой сдачи/пересдачи; суммарного балла нет нигде. Формально скорость нигде не оценивается — это «не реализовано», а не «соблюдено». |
| **C8** | Преподаватель не ведёт всю пару; после дедлайна проверяет и готовит следующий разбор | **ЧАСТИЧНО** (данные есть, инструмента нет) | `batch_grade` даёт отчёты по `repo_id`; но нет агрегатора «распределение ошибок по всем студентам» для разбора и нет сводки логов/транскриптов. Роль/каналы помощи — организационно, кода нет. |
| **C10** | Сохранены крупные шаги, DGP, каркас+кейс, ключи, инварианты, рубрики, материалы/лог/голос, сервис голосовой защиты | **ЧАСТИЧНО** | Шаги, DGP, ключи, инварианты, рубрики (3 уровня), `voice-defence` — есть. Нормализованного лога нет; ноутбук в P4-пакет не попадает; голосовой сервис не связан с курсом программно. |
| **C11** | Отменены: групповой P1, разминка 10–12, self-фаза 55–90, три контрольные точки как обязательный тайминг, оценка скорости, обязательная переделка | **ПРОТИВОРЕЧИТ** | `practice-kit/kit/schema.py:27-31` (`WARMUP_MINUTES=10`, `CHECKPOINT_COUNT=3`), `practice-kit/README.md:180-194`, `tests/test_ENV34c_p1.py:70-134` (требуют 3 checkpoint и self 55), скелеты/сборки; `ai-track` кейсы `p*-group`; `env` group-answer ячейки. Валидатор требует старую раскладку. |

**Примечание:** C2 (билет), C7 (окно), C9 (первый кейс) вне моей зоны; в части голоса C2 — `НЕ ГОТОВО` как отдельный контур (см. §1.9).

---

## 4. Контур оценки за практику: что есть и чего не хватает

**Есть:**
- `practice-kit` — рубрики по шагам в markdown (3 уровня: не достигнут/частично/достигнут), 4–6 критериев; никакого машинного балла/веса. `rubrics.md` — просто склейка.
- `ai-track/p4/finalize.py` — уровни 0/1/2 по критериям рубрики P5-group с `overrides`; **без суммарного балла**; `p4-summary` — черновик с `proposed_level` 0–2.
- `voice-defence` — `Assessment.criteria_results` с настраиваемыми уровнями (0–2), `draft` → человек.
- `ai-track/grader` — наблюдения (checks_total/passed, fields) без оценки и без веса.

**Нет:**
- ни одной формулы/схемы `score`/`weighted`/`weight` для курса; `gradebook`/журнала оценок нет. Подтверждено поиском и прямо: `docs/decisions/0050-practice-format.md:231` — «рубрика и журнал оценок — отдельной задачей»; `:174-175` — веса не решены.
- Нет полей: билет (0–2 + вес ~10%), кейс + голос (основная), первая сдача, учебный первый кейс, пересдача; нет агрегации.
- Нет связи P4 final / `voice-defence` assessment с вуз-журналом/`submission_id`.

**Итог:** контур оценки нового формата **не реализован**; есть отдельные кирпичи (уровни 0–2, ручная финализация). Нужен отдельный дизайн весов + схема журнала (ADR/решение заказчика), затем минимальный валидируемый реестр и агрегатор.

---

## 5. Интеграционные разрывы (что не связано)

1. `practice_kit` → `ai-track/grader`: нет адаптера. Грейдер ждёт `results.json` + `src/solution.py::run()`, а практика — `practice.ipynb` + `numbers.json` + `truth.json`. Ключи несовместимы (variant-key vs numbers/truth).
2. `practice_kit` → `distribute`: снимок/ростер рассчитаны на `task.json` + `results.json`; нет раздачи/сдачи практика-ноутбука с `numbers.json`/`truth.json` (truth скрыт).
3. `template` → новый формат: нет `notebooks/`, нет `submission/agent-log.json`; сдача в новой форме не собрана.
4. `agentlog` → `grader`/`p4`/`snapshot`: модуля нет, поэтому ни `agent_log: missing`, ни хеша, ни `agent_log`-блока, ни `defense.kind`.
5. `voice-defence` → курс: нет кода связи; нет полей student/lecture/practice/submission/sha в `voice-defence`; нет привязки «голос до разбора».
6. `voice-defence` → оценка: нет sum/weight/журнала; «билет» не отличается от «защиты по материалам».
7. `practice-kit` → `env`: student-версия и group-ячейки старого формата; чек-ячейки self проверяют только согласованность.
8. `batch_grade` → разбор: нет агрегатора по всем студентам (распределение ошибок, типичные ошибки).
9. `practice-kit` ↔ `ai-track`: в коде ноль перекрёстных ссылок (поиск).

---

## 6. Доработки и проверки (предложения; P — приоритет, оценка S/M/L)

| # | Что сделать | Закрывает | P | Оценка | Зависимости/риски |
|---|---|---|---|---|---|
| 1 | Контракт и модуль лога: `ai-track/agentlog/` — JSON-схема `agent-log`, `normalize.py`, детерминированные наблюдения (число сессий/ролей/длина/порядок, `unknown` при отсутствии полей); шаблон `submission/agent-log.json` + `agent-log.raw/`; хеш сырого лога в пакете; `agent_log: missing` в отчёте; без лога — не допущен (исключение — ручная запись преподавателя) | C5, SUB-1…5, C4 | **P0** | M | Нет внешних сервисов; нужна фикстура экспорта; учитывать SUB-7 (пути/имена). |
| 2 | Гейт «лог + голос до разбора»: per-submission запись `submission_id`, `sha`, `voice.kind` (`slot`/`async_note`), `voice.recorded_at`, `voice.transcript_sha256`; проверка наличия лога и записи голоса до времени разбора; журнал ручного исключения. | C5, PRA-4 | **P0** | M | Требует решения канала записки и PPA длительности (открыто в 0035). |
| 3 | Индивидуальный контур сдачи: `roster` с одной строкой на студента (`student_id`/`repo_id`/`variant_id`), убрать смысл `group_id` для практикума; привязка результата к студенту в snapshot/отчётах. | C4 | **P0** | S–M | Не ломать `distribute` (уникальный `repo_id` уже есть); согласовать с контентной зоной. |
| 4 | Оценка за практику: утвердить веса и поля (билет 0–2/вес, кейс+голос, первая сдача, пересдача, учебный первый кейс); минимальный машинно-читаемый журнал оценок + валидатор; агрегатор. | C6 | **P0** (решение), **P1** (реестр) | M–L | Нужно решение заказчика (ADR 0050 оставляет открытым); без него нельзя кодировать. |
| 5 | Автопроверка индивидуальной сдачи: CLI/функция «подать student-ноутбук + numbers → прогнать check-ячейки против truth/чисел»; минимум для пилотного кейса; сигнал «сходится/не сходится». | C4, C10 | **P0** | M–L | Ключ `truth.json`; нельзя отдавать его студенту; сверка в изолированном прогоне. |
| 6 | Привести `practice-kit` к ADR 0050: убрать/переопределить `WARMUP/CHECKPOINT_COUNT/SELF`-раскладку (C11), добавить новый сценарий (билет→разбор→кейс→окно), пересобрать скелеты и тесты. | C11, C1 | **P0** (в контентной зоне) | L | Меняет `validate.py`, `schema.py`, `skeleton.toml` всех P1–P7, тесты `ENV34*`. |
| 7 | P4 v2 / ноутбучный слой: `defense.kind`+`sha_link`, экстракт ноутбука с лимитами и хешем, блоки `notebook`(nbcheck) и `agent_log` в `grader-report`, вопросы типа `material`/`process`, порядок `protocol_order`; блокировки при отсутствии лога/голоса. | C5, C10, §5 | **P1** | L | Зависит от №1–2; меняет `contracts`, `grader`, `p4`, промпты, фикстуры. |
| 8 | Контур устного билета в `voice-defence` (конфигурация/тип): банк вопросов по лекции N, без материалов, 5–7 минут, один критерий 0–2, накопительный вес; персональные ссылки потока; нагрузочный прогон «все одновременно». | C2, C6 | **P1** | M–L | Внешний сервис/владелец; лимиты и БД; см. зону voice-defence. |
| 9 | Агрегатор для разбора: сводка по всем сдачам — ошибки/`misconception_id`, распределение, наблюдения лога, транскрипты; выгрузка преподавателю. | C8, C3 | **P1** | M | На базе `batch`-отчётов; без новой модели. |
| 10 | E2E-репетиция нового цикла: снимок → грейдер/чек → лог → голос → P4 v2 → финализация → журнал; заменить/дополнить `rehearsal` (сейчас только старые P1/P3/P4). | C4–C6, C10 | **P1** | M | Зависит от №1–5. |
| 11 | Пересмотр `approbation` и PPA под ADR 0050 (билет, окно, лог, вес, нагрузка) | C5–C8 | **P1** | S–M | Документы. |
| 12 | Правовое основание/сроки хранения лога и записок; вычистка путей; согласие v2 | C5, приватность | **P2** | S | Открыто в 0035 (152-ФЗ). |
| 13 | Калибровка банка билетов/весов и качества транскрипции; конвертеры экспорта логов агентов; асинхронные записки | C2, C5 | **P2** | L | Внешние/пилотные данные. |

**Проверки, которые надо сделать (не код):** (а) прогнать `test_AI_08/09` в Linux-контейнере; (б) E2E rehearsal; (в) прогнать `voice-defence` тесты с PostgreSQL; (г) замерить одновременную нагрузку билета; (д) проверить, что в student-версии не остаётся `truth`-значений (уже есть тест `test_ENV34c_p1:233`); (е) после изменений — детерминизм `agent_log` на одной фикстуре.

---

## 7. Не проверялось / ограничения

- `grader.execute` (песочница) — не executed: `PermissionError` среды на `tempfile` + документированная POSIX-зависимость. Логика compare/validate/report проверена тестами AI_07.
- Тесты P4 (AI_17/18/38), rehearsal (AI_15), distribute (AI_14), транспорты — не запускались.
- `voice-defence` тесты — не запускались (нужен PostgreSQL/внешние провайдеры); выводы по модели/коду чтением.
- Внешние сервисы (GitHub, faster-whisper, LLM-провайдеры) не поднимались.
- Статусы «реализовано» в `docs/PROGRESS.md` (AI-05…AI-38) — исторические записи и опираются на контейнер/внешние проверки; я их не воспроизводил.
- Оценки S/M/L в §6 — ориентир по брифу (S ≤ 1 пара, M 2–4, L > 4), не измерение.

---

### Приложение: ключевые пути

- `ai-track/grader/{pipeline,execute,validate,compare,report}.py`, `ai-track/grader/README.md`
- `ai-track/p4/{package,finalize,analyst,batch,calibrate,interfaces,transcribe}.py`, `ai-track/p4/README.md`
- `ai-track/distribute/{distribute,snapshot,batch_grade,transport}.py`, `ai-track/distribute/README.md`
- `ai-track/template/**` (без `notebooks/`, `submission/`; `agent_transcript.md` только в тексте)
- `ai-track/contracts/*.schema.json`
- `ai-track/rehearsal/run.py`, `ai-track/approbation/README.md`
- `practice-kit/kit/{build,validate,schema,tools,dgp,export}.py`
- `practice-kit/skeletons/p1-clt-delta/{check,solution,rubrics}/*`
- `practice-kit/out/*/{practice.ipynb,student/practice.ipynb,numbers.json,data/truth.json}`
- `env/practice.py` (`student_notebook`, `_copy_handout_data_src`)
- `C:\Users\Ivano\Desktop\voice-defence\app\{models.py,verifier_worker.py,routers/student_ws.py}`; `app/static/admin.js`
- `docs/decisions/0050-practice-format.md`, `docs/decisions/0035-submission-without-mr.md`, `docs/design/product-architecture.md` §1A, §5–§6.
