# ENV-02a — локальное ядро и исполнение кода в среде (кодер)

**Задача:** ENV-02a · **Спека:** `specs/ENV-02.md` (разделы A, B без виджетов, C, E) · **Дата:** 2026-12-10
**Коммит:** `ENV-02a: локальное ядро и исполнение кода в среде`

Реализовано ровно ядро и исполнение кода; виджеты (ENV-02b) и офлайн-пакет (ENV-02c) **не входят**.

## Что сделано

### 1. ADR 0037 — `docs/decisions/0037-lecture-kernel.md`
Выбор `jupyter_server 2.21.2` + `ipykernel 7.4.0` (вариант A1) против собственного шлюза на stdlib + ZMQ (A2):
готовый сервер, штатный comm для виджетов (ENV-02b), запасной JupyterLab — тот же сервер и токен. Закрытая
поверхность конфига (loopback, токен `secrets`, терминалы off, `pre_save_hook` read-only, cwd ядра — копия занятия).
Риски и митигации, инварианты ENV-43…52.

### 2. Пины — `tests/requirements-tests.txt`
Только добавление: замыкание `jupyter_server==2.21.2` — **36 новых строк** (существующие строки не менялись),
в конце файла с комментарием. Состав (замер `pip freeze` в Docker, Python 3.12): `jupyter_server 2.21.2`,
`websocket-client 1.9.2`, `jupyter-events 0.12.1`, `nbconvert 7.17.2`, `jupyter_server_terminals 0.5.4`,
`terminado 0.19.0`, `prometheus_client 0.26.0`, `anyio 4.16.0`, `argon2-cffi 25.1.0`, `bleach 6.4.0` и др.
Примечание: в спеке оценка «≈30 колёс» — фактическое замыкание 36 строк (включая nbconvert-дерево).
Тест-образ пересобран: `docker build -f reports-local/Dockerfile.tests -t course-tests:latest .` (Dockerfile уже
существовал: `FROM ai-track-runner:latest` + `pip install -r tests/requirements-tests.txt` + `safe.directory /work` + `MPLBACKEND=Agg`).

### 3. Сервер — `env/serve.py` + `env/jupyter_config.py`
`python env/serve.py` одной командой: `ip=127.0.0.1` (иной адрес → rc 2), токен `secrets.token_urlsafe(32)`,
`allow_remote_access=False`, терминалы выключены (`jpserver_extensions = {"jupyter_server_terminals": False}`),
`ContentsManager.pre_save_hook` — отказ (`tornado.web.HTTPError(403)`: jupyter_server пробрасывает HTTPError и
отклоняет сохранение; прочие исключения хука он глотает), `root_dir` — бандл, `open_browser=False`. Статический
сервер бандла + `server.json` (ip/port/token для браузера), окна ведущего/аудитории, `Ctrl+C` останавливает сервер.
`--no-browser --no-static --port 0` — режим для тестов; токен/порт печатаются строкой `LECTORIUM_READY {…}`.
cwd ядра = `notebooks/<slug>/` (клиент создаёт ядро `POST /api/kernels` с `path`), туда `build.py` копирует `data/`.

### 4. Клиент — `env/js/kernel.js`
WS `/api/kernels/<id>/channels`, `execute_request` по shell, приём iopub (`stream`/`display_data`/`error`/`status`)
и shell (`execute_reply`); `input()` → пустой `input_reply` по stdin; `interrupt_request` по control; restart через
`POST /api/kernels/<id>/restart`. Единый исполнитель — ведущий; аудитория подключается к тому же `kernel.id` и
фильтрует iopub по `parent_header.session == state.kernel.session`.

### 5. UI — `render.js`, `presenter.js`, `audience.js`, `store.js`, `app.css`, `presenter.html`
- Кнопки: **▶** (на каждой code-ячейке ведущего), **↺ слайд** / **↺ всё** (`run: auto`), **■** (interrupt),
  **⟳** (restart); лимит ячейки 60/300/900/∞ (по умолчанию 300 с) с interrupt по истечении.
- `state.kernel` (id/session/lesson), `state.queue` (`{i, status, n, at}`), `state.edits` (`{"<i>": source}`) — описаны
  в `store.js`; правка кода — `<textarea>` в окне ведущего, живёт в `state.edits`, в `.ipynb` не пишется.
- До запуска — сохранённые выводы; после — только новые с пометкой «исполнено сейчас · ЧЧ:ММ»; ошибка — `ename:
  evalue` + traceback + кнопка «⟳ перезапустить ядро»; живой `stream` чистится тем же `PROGRESS_LINE` (зеркало в JS).
- Аудитория — без кнопок исполнения (spec C.1: «в аудитории кнопок нет»), рендерит живые выводы из iopub ведущего.

### 6. exec_blocked — `env/build.py`
`exec_blocked: "pip"` ровно на ячейках `^\s*[%!]{1,2}\s*(pip|conda)\b` (на HEAD: П1:4, П3:6); такие ячейки не
отправляются ядру, плашка «сеть отключена: установка пакетов заблокирована». Копия `data/**` занятия в
`notebooks/<slug>/data/` (`.pyc`/`__pycache__` пропускаются; на HEAD 20 файлов данных в git).

### 7. CSP — четыре HTML-страницы
`connect-src 'self' ws://127.0.0.1:* http://127.0.0.1:*` (http нужен для REST-создания/перезапуска ядра); инлайн-скриптов нет.

## Выводы прогонов

- Сборка сайта: `python site/build_site.py` → rc 0, `lessons: 24`, `env: lessons 24, slides 493`.
- Docker-образ пересобран (`course-tests:latest`, +36 колёс jupyter_server).
- Fast (`-m "not slow"`): `pytest tests/test_ENV01.py tests/test_ENV06.py tests/test_ENV07.py tests/test_ENV02.py -q`
  → **44 passed, 7 deselected**.
- Slow (сервер): `pytest tests/test_ENV02.py -q -m slow` → **7 passed** (ENV-43/44/45/46/49/50/52).
- Полный набор: `pytest tests/test_ENV01.py tests/test_ENV06.py tests/test_ENV07.py tests/test_ENV02.py -q`
  → **51 passed**.

Хвост slow-прогона (`reports-local/slow-ENV02a.log`): `7 passed, 2 deselected in 19.46s` (ENV-43 kernel_info `status:
ok`, ENV-44 `print(6*7)` → `42\n`, ENV-45 PUT read-only → 403 + хеши `.ipynb` равны, ENV-46 `127.0.0.2` refused +
`--ip 0.0.0.0` rc≠0, ENV-49 `input()` → пустой `input_reply`, ENV-50 interrupt ≤5 с + следующая ячейка, ENV-52 restart
→ `NameError`).

## Что осталось (вне 02a)

- **ENV-02b** (виджеты): `env/js/widgets.js`, `env/vendor/jupyter/**`, comm-протокол, ENV-47 (a/b), ENV-17, живой plotly.
- **ENV-02c** (офлайн-пакет): `env/requirements-kernel.txt`, `env/scripts/build_offline.py`, wheelhouse, ENV-48, ENV-10,
  замер размера и времени старта.

## Границы соблюдены

Не менялись: `.ipynb`, `site/build_site.py`, `ai-track/`, часы, паспорта; в `tests/requirements-tests.txt` — только
добавление строк; в `tests/test_ENV01.py` — только CSP-константа и `ALLOWED_RX` (переформулировки). Новые файлы —
только в `env/`, `docs/decisions/0037-*.md`, `tests/test_ENV02.py`, `reports/coder-ENV-02a.md`.
