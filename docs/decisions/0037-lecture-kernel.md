# ADR 0037 · Ядро «Лектория»: `jupyter_server` + `ipykernel`

**Дата:** 2026-12-10 · **Статус:** черновик (пишет кодер ENV-02a, ревизия — архитектор) ·
**Связанные документы:** [ADR 0034](0034-lecture-environment.md) (среда «Лекторий», D1 — готовое ядро на
`127.0.0.1`), [ADR 0028](0028-q05-test-environment.md) (пины окружения тестов), [specs/ENV-02.md](../../specs/ENV-02.md)
(§A — выбор ядра, §G — инварианты ENV-43…ENV-52).

## Контекст

«Лекторий» исполняет code-ячейки занятий на ноутбуке преподавателя, офлайн, без бэкенда (ADR 0034 D1).
Нужно готовое Python-ядро со стандартным протоколом Jupyter: исполнение `execute_request` по shell,
вывод iopub (`stream`, `display_data`, `execute_result`, `error`, `status`), comm для ipywidgets (ENV-02b),
interrupt/restart. Альтернатива — собственный шлюз на stdlib + ZMQ (`jupyter_client`, уже в пинах).

## Решение

**Вариант A1: `jupyter_server 2.21.2` + `ipykernel 7.4.0`** — готовый сервер, закрытый конфигом
(`env/jupyter_config.py`). Вариант A2 (свой шлюз на stdlib + ZMQ) отклонён.

### Почему A1, а не A2

| Критерий | A1 (`jupyter_server` + `ipykernel`) | A2 (свой шлюз на stdlib + ZMQ) |
|---|---|---|
| Новые зависимости | замыкание `jupyter_server` ≈ 36 колёс (замер 2026-12-10); пины тестов расширяются через ADR 0028/0037 | 0 новых (ipykernel, jupyter_client уже в пинах) |
| Виджеты (comm) | штатный протокол `comm_open/msg/close` по iopub — под него написаны `@jupyterlab/services` и `@jupyter-widgets/base` | свой шлюз = свой comm: ~0,5–1 К строк Python+JS [оценка], вся поддержка «зависших» `interact` — на нас |
| Офлайн | wheelhouse + `--no-index` (ENV-02c) | то же минус 23,6 МБ |
| Сопровождение одним человеком | готовый сервер, документация Jupyter; запасной путь JupyterLab — тот же сервер и токен | второй продукт в репозитории |
| Тестируемость pytest | нужен `websocket-client` (транзитивен) | `http.client` stdlib |

Разница — только в весе пакета и одной тестовой зависимости; всё остальное в пользу готового сервера.

### Поверхность конфига (закрытие, ADR 0034 D1/D8)

`env/jupyter_config.py` задаёт и `env/serve.py` применяет на запуск:

- `ip = "127.0.0.1"` — только loopback (ENV-46); иной адрес → `serve.py` завершается с ненулевым кодом;
- `port` — по умолчанию 8765, `0` — свободный; `token` — `secrets.token_urlsafe(32)` на запуск;
- `password = False`, `allow_remote_access = False`, `open_browser = False`;
- `root_dir = <OUT>/env` (бандл = копия `env/` внутри);
- `jpserver_extensions = {"jupyter_server_terminals": False}` — терминалы выключены;
- `ContentsManager.pre_save_hook` — отказ: API содержимого только читает (ENV-6, ENV-45).

Ядро одно на занятие, `name: "python3"`; **cwd ядра — `notebooks/<slug>/` в бандле** (копия занятия, не
репозиторий); `build.py` копирует туда же `data/**` занятия (на HEAD 21 файл в git). Лекция 13 — то же ядро:
прогрев = импорты (≈ 4,5 с [Docker]); тяжёлые MCMC-ячейки автор помечает `run: manual`.

### Пины (ADR 0028, ревизия)

В `tests/requirements-tests.txt` добавляется только замыкание `jupyter_server==2.21.2`
(36 новых строк; существующие строки не меняются): `websocket-client 1.9.2`, `jupyter-events 0.12.1`,
`nbconvert 7.17.2` и транзитивные (anyio, argon2-cffi, bleach, terminado, prometheus_client и др.).

## Инварианты

Новые инварианты ENV-43…ENV-52 (specs/ENV-02.md §G), тесты — `tests/test_ENV02.py` (pytest без браузера,
фикстура сервера — маркер `slow`, клиент `websocket-client`): ENV-43 исполняемость сервера, ENV-44 исполнение
кода, ENV-45 неизменность `.ipynb` + read-only contents, ENV-46 только loopback, ENV-49 `exec_blocked` +
`input()`, ENV-50 лимит ячейки → interrupt, ENV-51 CSP/`state.kernel`/`queue`/`edits`, ENV-52 restart очищает
состояние. ENV-47/48 и ENV-17 — за ENV-02b/02c (виджеты, офлайн-пакет).

Не ослабляются: ENV-1 (ноутбук байт-в-байт), ENV-3 (числа — из выводов ядра), ENV-4/ENV-9 (офлайн: `ws://127.0.0.1`
не внешний ресурс), ENV-6 (в `env/` нет записи в каталоги занятий), ENV-19 (чистка живого `stream`).

## Риски и митигации

| Риск | Снятие |
|---|---|
| Вес пакета (+23,6 МБ wheelhouse) | замер в ENV-02c; порог — заказчик (ADR 0034 D2) |
| Время старта (сервер + ядро + импорты ≈ 4,5 с) | ядро стартует при открытии занятия; л13 — `manual` |
| Локальный сервер (токен в URL, содержимое read-only) | loopback + токен, `pre_save_hook`, cwd в копии, ENV-45/46 |
| Сопровождение одним человеком | готовый сервер, полный freeze, запасной JupyterLab — тот же сервер |
| Замыкание `jupyter_server` меняет freeze тестов (ADR 0028) | только добавление строк, через ADR 0037; пересборка тест-образа |
