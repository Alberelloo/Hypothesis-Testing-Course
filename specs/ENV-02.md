# ENV-02: «Лекторий», M1b — локальное ядро, исполнение кода и живые виджеты (ENV-02a/b/c)

## Зачем
Заказчик: «нужно сделать интерактивными расчёты прямо на площадке» (ENV-06, п. 2); среда работает только у преподавателя
на ноутбуке, офлайн, без бэкенда (ADR 0034). Сейчас кнопки ▶ нет, `run` — только метаданные, widget-view — заглушка.
Факты — статический разбор 24 ноутбуков на `538ede3` и замеры 2026-12-09 (без запуска тестов): 614 code-ячеек; `interact(` — 33
ячейки в 15 лекциях (л12 — 5, л05 — 4, л04/л10 — 3 …), из них 30 без сохранённого вывода; widget-view — 3 вывода (л10, ячейки 20, 30,
55 — те же `interact`), `metadata.widgets` л10 — формат v2 **без моделей** ⇒ сохранённые виджеты невосстановимы даже в Jupyter;
`FigureWidget` — 3 (внутри тех же `interact`); `pymc` — 1 ячейка импорта (л13); `lecture.run` — 0 меток (всё `auto`); `%matplotlib` — 0
(в ядре ipykernel бэкенд inline ⇒ PNG); сеть: `kagglehub.dataset_download` + `%pip install` — по 1 ячейке в П1 (4) и П3 (6),
`urllib` в П2–П7 — только `urllib.parse.quote` (сети нет; закрывает вопрос ADR 0034 D8); `!`-команд — 0, `input(` — 0.
Окружение: в пинах тестов (`tests/requirements-tests.txt`, полный freeze, py3.12) есть `ipykernel 7.4.0`, `ipywidgets 8.1.9`,
`jupyter_client 8.10.0`, `widgetsnbextension 4.0.16`, `jupyterlab_widgets 3.0.17`; **нет** `jupyter_server`, `tornado`, `anyio`,
`websocket-client`. Wheelhouse `jupyter_server+ipykernel+ipywidgets` для win64/py3.12 (`pip download --only-binary`): 78 колёс,
23,57 МБ, версии `jupyter_server 2.21.2`, `ipykernel 7.4.0`, `ipywidgets 8.1.9`, `websocket_client 1.9.2` (транзитивно). Импорт
научного стека в `course-tests` (Docker, Windows): сумма ≈ 4,5 с (ipykernel 0,39 · sklearn 0,96 · arviz 1,13 · seaborn 0,51 …; `pymc`
импортируется транзитивно через `preliz`). JS-драйвер виджетов в колесах: `widgetsnbextension/static/extension.js` — один AMD-бандл
967 КБ под классический notebook (ждёт `window.Jupyter`); `jupyterlab_widgets` — федеративные чанки под хост JupyterLab 4.

## Границы
- **Входит:** ядро и его запуск (`env/serve.py`, `env/jupyter_config.py`, `env/requirements-kernel.txt`); клиент ядра и рендер живых
  выводов (`env/js/kernel.js`, `render.js`, `presenter.js`, `audience.js`, `store.js`); виджеты (`env/js/widgets.js`,
  `env/vendor/jupyter/**`); офлайн-пакет (`env/scripts/build_offline.py`); `build.py` — только флаг `exec_blocked` и копия `data/`;
  `tests/test_ENV02.py`; `env/README.md`; ADR 0037; `tests/requirements-tests.txt` — только добавление замыкания `jupyter-server`.
- **Не входит:** правка любого `.ipynb` (в т. ч. `run: manual` — автор занятия, метаданные), перевыполнение ноутбуков, ENV-07/08,
  MkDocs, студенческая среда, браузерное ядро, редактор кода (правка — `<textarea>`), `%matplotlib widget`/`ipympl` (0 ячеек, нет пина).
- **Запрещено:** `site/**` (кроме вызова из `main()`, уже есть), `tests/**`, кроме `test_ENV02.py` и `test_ENV01.py` (`ALLOWED_RX`),
  README занятий, `PLAN.md`, часы; Node, `package.json`, CDN; коммит `wheelhouse/`, `.venv-kernel/`, `dist/`.

## Требуемый результат

### A. Ядро — `jupyter_server` + `ipykernel` (рекомендация; ADR 0037)
| Критерий | **A1. `jupyter_server 2.21.2` + `ipykernel 7.4.0`** (выбрано) | A2. Свой шлюз на stdlib + ZMQ (`jupyter_client`) |
|---|---|---|
| Новые зависимости | замыкание `jupyter_server` ≈ 30 колёс, 23,6 МБ (замер); пины тестов расширяются через ADR 0028/0037 | 0 новых (ipykernel, jupyter_client уже в пинах) |
| Виджеты (comm) | штатный протокол: `comm_open/msg/close` по iopub, `@jupyterlab/services` и `@jupyter-widgets/base` написаны под него | свой шлюз = свой comm: ~0,5–1 К строк Python+JS [оценка], все «зависшие» `interact` — наша поддержка |
| Офлайн | wheelhouse + `--no-index` | то же минус 23,6 МБ |
| Сопровождение одним человеком | готовый сервер, документация Jupyter; запасной путь JupyterLab — тот же сервер и токен | второй продукт в репозитории |
| Тестируемость pytest | нужен `websocket-client` (уже транзитивен) | `http.client` stdlib |
Почему A1: разница только в весе и одной тестовой зависимости; всё остальное — в пользу готового. Поверхность A1 закрыта
конфигом: `ip = "127.0.0.1"`, `port` (по умолчанию 8765, `0` — свободный), `token` — `secrets.token_urlsafe(32)` на запуск,
`password = False`, `allow_remote_access = False`, `open_browser = False`, `root_dir = <OUT>` (бандл = `env/` внутри),
`jpserver_extensions = {"jupyter_server_terminals": False}`, `ContentsManager.pre_save_hook` — отказ (API содержимого только
читает). Ядро — одно на занятие, `name: "python3"`; **cwd ядра — `notebooks/<slug>/` в бандле** (копия занятия, не репозиторий);
`build.py` копирует туда же `data/**` занятия (30 файлов в git). Лекция 13 — то же ядро: прогрев = импорты (≈ 4,5 с [Docker]);
тяжёлые MCMC-ячейки автор помечает `run: manual` (на HEAD меток 0 — среда их не ставит).

### B. Транспорт — стандартный WebSocket Jupyter
- Клиент: `ws://127.0.0.1:<port>/api/kernels/<id>/channels?session_id=<uuid>&token=<token>`; ядро — `POST /api/kernels`,
  перезапуск — `POST /api/kernels/<id>/restart`, остановка — `DELETE`. Исполнение — `execute_request` (shell), вывод — iopub:
  `execute_input`, `stream`, `display_data`, `execute_result`, `error`, `clear_output`, `status: busy|idle`; `execute_reply` — shell.
- Comm: `comm_open`/`comm_msg`/`comm_close` от ядра приходят по iopub **каждому** подключённому клиенту ядра [Гипотеза —
  проверяется тестом ENV-47b]; от клиента к ядру `comm_*` идут по shell. Виджеты синхронны: слайдер у ведущего → comm_msg → ядро →
  iopub → вид в аудитории.
- Два окна: **ведущий — исполнитель** (единственный, кто шлёт `execute_request`); аудитория держит своё подключение к тому же
  `kernel.id` (из `state.kernel`), рендерит только iopub-сообщения с `parent_header.session == state.kernel.session` и comm.
  Запасной путь (если ENV-47b ложен): аудитория исполняет ячейки слайда сама по команде `state.run` ведущего, каждый рендерит
  только свою сессию — решение фиксируется в отчёте кодера, не «подгонкой».
- CSP: в `<head>` добавляется `connect-src 'self' ws://127.0.0.1:*`; инлайн-скриптов по-прежнему нет.

### C. Что исполняется
1. **▶** — только в окне ведущего, на каждой code-ячейке ролей `content`/`fragment` (в аудитории кнопок нет). Очередь исполнения
   последовательная (`state.queue`), состояние ячейки — `idle|running|done|error|blocked`, `[n]` = `execution_count`.
2. **«↺ слайд»** — code-ячейки текущего слайда в порядке ноутбука с `run == auto`; **«↺ всё»** — все code-ячейки занятия с
   `role ∉ {skip, notes}` и `run == auto`; **«■ Стоп»** — interrupt ядра; **«⟳ ядро»** — restart: состояние и живые выводы
   очищаются, ячейки возвращаются к сохранённому выводу, очередь пустеет. `manual` — только по ▶.
3. **Правка**: клик по коду в окне ведущего → `<textarea>` (подсветка выключена), применение — `state.edits[<i>]` (память ведущего +
   канал, аудитория показывает изменённый текст). В `.ipynb` не пишется, после «⟳» сохраняется до смены занятия.
4. **Выводы**: до запуска — сохранённые (как сейчас); после — только новые с пометкой «исполнено сейчас · ЧЧ:ММ» (в обоих окнах);
   ошибка — `pre.error` (`ename: evalue` + traceback без ANSI) с той же пометкой; `stream` живого вывода чистится от прогресс-строк
   `PROGRESS_LINE` (то же регулярное выражение, зеркально в JS — ENV-19). Среда ничего не считает: вывод — дословно iopub.

### D. Виджеты (ENV-02b)
- С ядром: `display_data` с `application/vnd.jupyter.widget-view+json` → `env/js/widgets.js` (менеджер на `@jupyter-widgets/base`,
  `display_view` вставляет DOM в `.outputs` ячейки); модель приходит по `comm_open` (`state._model_module ==
  "@jupyter-widgets/controls"`). `interact` с matplotlib: фигура — PNG из ядра (бэкенд inline) внутри `Output`-виджета —
  рендер через фабрики `@jupyterlab/renderers` (`image/png`, `text/html`, plotly → vendored `plotly.min.js`, `staticPlot: false`).
- Без ядра и до запуска: заглушка «Виджет доступен при исполнении» без изменений (сохранённый widget-view без состояния — л10).
- JS-стек: AMD-сборки `@jupyterlab/services`, `@jupyter-widgets/base`, `@jupyter-widgets/controls`, `@jupyterlab/renderers`,
  `@lumino/*` и загрузчик `requirejs` — в `env/vendor/jupyter/`, версии закреплены, `vendor.json` (`loader: "amd"`, sha256).
  Список модулей и версий — **шаг 1 ENV-02b** (спайк по дереву зависимостей npm, одна фиксация в `vendor.json`), `env/js/` остаётся
  без `import(`; бандлы из колёс `widgetsnbextension`/`jupyterlab_widgets` не используются (ждут хост notebook/JupyterLab).

### E. Безопасность и границы
- Только loopback, токен в URL (`?token=`), без пароля, терминалы выключены, содержимое read-only, ядро работает в копии бандла.
- `%pip`/`!pip`/`%conda` — **статический запрет** на сборке (`build.py`, `^\s*[%!]{1,2}\s*(pip|conda)\b`): поле `exec_blocked: "pip"`,
  ячейка не отправляется ядру, вывод «Установка пакетов в среде запрещена (пины, ADR 0028): уберите строку N». На HEAD — 2 ячейки
  (П1: 4, П3: 6); `kagglehub 1.0.3` в окружении есть — строка не нужна. Ячейки с сетью (`kagglehub`) — пометка «нужна сеть», данных
  нет — честная ошибка ядра; файрвола нет (ОС ноутбука преподавателя).
- Лимит на ячейку — 300 с по умолчанию (ведущий: 60/300/900/∞); по истечении — interrupt и «⏱ Превышен лимит N с — исполнение
  прервано». `input()` — пустой ответ на `input_request` и пометка «input() в среде не поддерживается».

### F. Офлайн-пакет (ENV-02c)
`env/requirements-kernel.txt` = `tests/requirements-tests.txt` + замыкание `jupyter-server==2.21.2`. `env/scripts/build_offline.py`
→ `dist/lectorium-offline-<дата>/`: `wheelhouse/` (все колёса `requirements-kernel.txt` под ОС ноутбука, `--only-binary`),
`bundle/env/` (копия `site_build/env`), `README.txt`. Установка и запуск — две команды: `pip install --no-index --find-links
wheelhouse -r requirements-kernel.txt` и `python env/serve.py` (одна команда пары: сервер + открытие `presenter.html`).
Проверка «пара без сети» — процедура ENV-10 при отключённом адаптере; размер и время старта — в отчёте кодера (гейт M1).

### G. Тесты (pytest без браузера) — `tests/test_ENV02.py`
Фикстура `server` (session, маркер `slow`): `subprocess` `jupyter_server` с конфигом A на свободном порту, токен из stdout;
клиент — `websocket-client` (пин добавляется). Ноутбуки — только `json.loads`; `.ipynb` не меняются.
- **ENV-43** исполняемость: `/api/status` без токена → 403, с токеном → 200; WS handshake → 101; `kernel_info_request` → `status: ok`.
- **ENV-44** контентный: `print(6*7)` → iopub `stream` `42\n`, затем `status: idle`; `execute_reply.status == "ok"`; `execution_count` — int.
- **ENV-45** контентный (= ENV-5): sha256 всех 24 `.ipynb` равны до и после сессии; `PUT /api/contents/…` → отказ (read-only).
- **ENV-46** структурный (= ENV-6): `server.json`/лог: `ip == 127.0.0.1`; TCP-соединение с адреса не-loopback на порт refused;
  конфиг с иным `ip` → `serve.py` rc ≠ 0.
- **ENV-47** контентный (= ENV-8/17): `w.IntSlider()` → `comm_open` (`target_name "jupyter.widget"`, `_model_module
  "@jupyter-widgets/controls"`); `s.value = 5` → `comm_msg` в логе; **47b**: второй WS-клиент того же ядра получает `stream` и
  `comm_open` от исполнения первого.
- **ENV-48** структурный: в `wheelhouse/` есть колесо `name-version` для каждой строки `requirements-kernel.txt`; версии в
  `manifest.json.kernel` (`jupyter_server`, `ipykernel`, `ipywidgets`) равны пинам; `vendor.json` перечисляет все AMD-файлы.
- **ENV-49** структурный: `exec_blocked` стоит ровно на ячейках с `%pip`/`!pip`/`%conda` (HEAD: П1: 4, П3: 6); такая ячейка не
  даёт `execute_request` (лог клиента); `input()`-ячейка → `input_reply` с пустой строкой, ядро отвечает `idle`.
- **ENV-50** контентный: `while True: pass` при лимите 3 с → interrupt ≤ 3 + 5 с, вывод `KeyboardInterrupt`; следующая ячейка исполняется.
- **ENV-51** структурный: CSP содержит `connect-src 'self' ws://127.0.0.1:*`, без инлайн-скриптов (ENV-01-C сохранён); `env/js/` без
  `import(`; загрузчик AMD — только в `vendor/`; `state.kernel`, `state.queue`, `state.edits` описаны в `store.js`.
- **ENV-52** контентный: `x = 1`, restart, `print(x)` → `NameError`; очередь после restart пуста.

## Критерии приёмки
1. `python env/serve.py` из корня репозитория: одно окно ведущего, аудитория, ядро `idle`; `Ctrl+C` останавливает сервер и ядра.
2. Лекция 06 без сети: «↺ слайд» исполняет ячейки слайда, вывод совпадает со сохранённым по значению, пометка «исполнено сейчас».
3. Лекция 05/10: `interact`-виджет живой у ведущего и в аудитории (слайдер пересчитывает фигуру — лог comm, ENV-17); л10 — 3 виджета.
4. П1/П3: ячейка 4/6 блокируется с объяснением; «⟳ ядро» возвращает сохранённые выводы; `.ipynb` не изменены (`git status` чист).
5. `wheelhouse/` устанавливается в чистый venv без сети; размер пакета, время старта сервера и ядра — в отчёте.
6. `pytest tests/test_ENV02.py` зелёный (`slow` — по одному), `test_ENV01.py`/`test_ENV06.py` не сломаны.

## Инварианты для тестов
ENV-43…ENV-52 (раздел G) + **не ослабляются:** ENV-1, ENV-3 (числа — из выводов ядра), ENV-4/ENV-9 (офлайн: `ws://127.0.0.1` не
внешний ресурс), ENV-6 (в `env/` нет записи в каталоги занятий), ENV-13 (заглушка без ядра), ENV-19 (чистка живого `stream`),
ENV-01-C/E (`ALLOWED_RX` += `specs/ENV-02.md`, `env/serve.py`, `env/jupyter_config.py`, `env/requirements-kernel.txt`,
`env/scripts/**`, `env/js/kernel.js`, `env/js/widgets.js`, `env/vendor/jupyter/**`, `tests/test_ENV02.py`,
`tests/requirements-tests.txt`, `reports/.*ENV-02.*.md`, `reports/cycles/ENV-02-.*.json`, `docs/decisions/0037-.*.md`).

## Декомпозиция (пары; зависимости)
| Часть | Состав | Оценка |
|---|---|---|
| **ENV-02a** ядро + исполнение | A, B (без виджетов), C, E; `serve.py`, `jupyter_config.py`, `kernel.js`, `render.js`/`presenter.js`/`audience.js`/`store.js`, `exec_blocked`, ADR 0037, пины, ENV-43…46, 49–52 | **M, 3–4** ← ENV-01 |
| **ENV-02b** виджеты | D, живой plotly, `widgets.js`, `vendor/jupyter/**`, ENV-47 (а, b), ENV-17; закрывает ENV-03 и ENV-06b п. 2/8 | **M, 3–4** (риск L) ← ENV-02a |
| **ENV-02c** офлайн-пакет и запуск | F, README «как провести пару», чек-лист, ENV-48, ENV-10, замеры; закрывает ENV-04 | **S/M, 1–2** ← ENV-02a |
Итого 7–10 пар. Порядок: 02a → 02b ∥ 02c → гейт M1.

## Математическая корректность
Изменений в математике нет: ноутбуки, часы, паспорта — без правок; среда не считает — показывает iopub дословно (ENV-3), правка кода
живёт в сессии ядра и не пишется в `.ipynb` (ENV-45). Если вывод живой ячейки расходится с текстом markdown — дефект материала или
окружения, кодер не правит ни то, ни другое, а эскалирует.

## План изменений по файлам
1. `env/requirements-kernel.txt`, `env/jupyter_config.py`, `env/serve.py` (конфиг A, токен, cwd, остановка), `env/scripts/build_offline.py`.
2. `env/js/kernel.js` (WS-клиент: очередь, iopub → outputs, interrupt/restart, comm-роутинг), `env/js/widgets.js`, `render.js`
   (▶/■/↺/⟳, пометка, textarea, `exec_blocked`), `presenter.js`, `audience.js`, `store.js` (`kernel`, `queue`, `edits`), `presenter.html`.
3. `env/build.py`: `exec_blocked`, копия `data/**`, `manifest.kernel`; `env/vendor/jupyter/**`, `vendor.json`.
4. `tests/test_ENV02.py`; `tests/test_ENV01.py` — `ALLOWED_RX`; `tests/requirements-tests.txt` — замыкание `jupyter-server`.
5. `env/README.md`; `docs/decisions/0037-kernel-jupyter-server.md` (текст — раздел A; пишет кодер 02a, ревизия — архитектор).

## Риски
| Риск | Снятие |
|---|---|
| Вес пакета (+23,6 МБ wheelhouse, AMD-бандлы ≈ 2–3 МБ [оценка]) | замер в 02c; порог — заказчик (ADR 0034 D2) |
| Время старта (сервер + ядро + импорты ≈ 4,5 с [Docker]) | замер; ядро стартует при открытии занятия; л13 — `manual` |
| Драйверы виджетов (AMD-стек, `Output` + PNG, iopub-широковещание) [Гипотеза] | шаг 1 02b — спайк; при провале — отчёт и эскалация, заглушка ENV-13 остаётся |
| «Зависшие» ячейки (`interact`, MCMC) | очередь, «■ Стоп», лимит ячейки, `manual` автором; ENV-50 |
| Локальный сервер (токен в URL, содержимое read-only) | loopback + токен, `pre_save_hook`, cwd в копии, ENV-45/46 |
| Сопровождение одним человеком | готовый сервер, полный freeze, ADR 0037, запасной JupyterLab — тот же сервер |
| Замыкание `jupyter_server` меняет freeze тестов (ADR 0028) | только добавление строк, через ADR 0037; пересборка тест-образа |

## Документация
`env/README.md`: запуск одной командой, кнопки и клавиши (▶/↺/⟳), лимиты, что блокируется и почему, виджеты, ограничения.
`docs/PROGRESS.md`, бэклог: ENV-02 → 02a/b/c, ENV-03 и ENV-06b закрыты с 02b, ENV-04 слит в 02c. ADR 0034 — ревизия D1 (гипотеза
о comm закрыта ENV-47), D8 (`urllib` проверён — сети нет).
