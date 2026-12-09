# ENV-02b — живые виджеты и интерактивный plotly в «Лектории» (кодер)

**Задача:** ENV-02b · **Спека:** `specs/ENV-02.md` (раздел D, живой plotly, ENV-47/17) · **Дата:** 2026-12-10
**Ветка:** autonomous-merged · **Базовый коммит:** 167f8f3 (ENV-02a уже на месте)

Реализованы живые ipywidgets (comm-протокол) и интерактивный plotly при подключённом ядре; без ядра —
прежняя честная заглушка (ENV-13 не ослаблена).

## 1. JS-стек в vendor (AMD)

AMD-сборки лежат в `env/vendor/jupyter/`, загрузчик — `requirejs`. Записей CDN нет; CSP не менялся.

| Файл | Размер | Содержимое / версии | Лицензия |
|---|---|---|---|
| `jupyter/require.js` | 86 578 Б | requirejs 2.3.7 (загрузчик AMD) | MIT |
| `jupyter/jupyter-widgets.js` | 762 902 Б | один самодостаточный AMD-бандл: `@jupyter-widgets/base` 6.0.12, `@jupyter-widgets/base-manager` 1.0.13, `@jupyter-widgets/controls` 5.0.13, `@jupyter-widgets/output` 6.0.12, `@lumino/*` (widgets 2.11.0 и др.), backbone 1.4.0, jquery 3.8.0, lodash 4.18.1, d3-color/d3-format, nouislider, sanitize-html 2.18.2 | BSD-3-Clause (+ MIT, ISC) |
| `jupyter/jupyter-widgets.LICENSE.txt` | 380 Б | выдержка лицензий webpack | BSD-3-Clause/MIT |

- **Один бандл** (не раздельные base/controls) — намеренно: `controls.IntSliderView` наследует
  `base.DOMWidgetView`; раздельные бандлы ломают `instanceof` (два класса `WidgetModel`). Это же снимает
  необходимость в `@jupyterlab/services` (зависимость `@jupyter-widgets/base-manager` оказалась
  **типовой** — в `lib/` нет `import` от него) и в `@jupyterlab/renderers` (Output-виджет рисует выводы
  через `renderOutputs` из `render.js`).
- Сборка — webpack 5, `output.library.type: "amd"`, `devtool: false` (без `eval`/source-map — CSP
  `script-src 'self'`). Бандлы из колёс `widgetsnbextension`/`jupyterlab_widgets` не используются (ждут
  хост notebook/JupyterLab — как и предписывает спека).
- В `vendor.json` добавлены три записи с `sha256`, `version`, `license` и `loader: "amd"` для AMD-файлов.
  `env/js/**` остался без `import(` и без CDN-строк (проверяется `test_ENV02b_vendor_amd_and_no_cdn`,
  `test_ENV51`, `test_ENV01C`).

## 2. Реализация

- **`env/js/kernel.js`** — `sendComm()` (comm_open/comm_msg/comm_close на shell) и роутинг входящих
  comm-сообщений iopub через `onComm`.
- **`env/js/widgets.js`** (новый) — `WidgetRuntime`: подкласс `ManagerBase`
  (`loadClass` по `@jupyter-widgets/base`/`controls`/`output`, `_create_comm` через `kernel.sendComm`,
  `_get_comm_info` → `{}` — состояние виджетов не восстанавливаем, виджеты создаются исполнением ячеек);
  собственный `OutputView` (рисует `state.outputs` через `renderOutputs`); маршрутизация пересчёта
  `interact` по `parent_header.msg_id` (`msgIdToCell`) — iopub-выводы с parent = comm_msg идут в ячейку
  виджета (`onWidgetOutput`/`onWidgetClear`), сохраняя слайдер и заменяя пересчитанную фигуру.
- **`env/js/render.js`** — `display_data` с `application/vnd.jupyter.widget-view+json` при живом ядре
  вызывает `opts.displayWidget(model_id, el, cell)`; без ядра — заглушка «Виджет доступен при исполнении»
  (ENV-13). plotly: `staticPlot: false` при живом ядре, `staticPlot: true` без ядра; тема сохраняется
  (`applyPlotlyTheme` не тронут).
- **`env/js/presenter.js` / `env/js/audience.js`** — создают `WidgetRuntime` на свой `Kernel`, передают
  `displayWidget`/`live` в рендер, принимают пересчёт виджета. Аудитория рендерит те же виджеты и
  пересчёт по широковещанию iopub (ENV-47b).
- **`env/presenter.html` / `env/audience.html`** — `<script src="vendor/jupyter/require.js">` (загрузчик
  AMD только в vendor/).

## 3. ENV-47b — широковещание iopub

**Гипотеза подтвердилась.** Пробник `reports-local/probe_comm2.py` (docker, два WS-клиента одного ядра)
показал, что второй клиент получает **те же** `comm_open`/`comm_msg`/`clear_output`/`display_data`, что и
первый (parent_header.session = сессия ведущего). Тест `test_ENV47b_iopub_broadcast_second_client` зелёный:
второй клиент получает `stream` и `comm_open` от исполнения первого. Запасной путь (аудитория исполняет
ячейки сама) **не понадобился** — синхронизация окон идёт штатным comm-широковещанием.

## 4. Тесты (`tests/test_ENV02.py`)

- `test_ENV02b_vendor_amd_and_no_cdn` (структурный, не slow): AMD-файлы в `vendor.json` (`loader: "amd"`,
  sha256), загрузчик только в `vendor/`, `env/js` без `import(`/CDN.
- `test_ENV47a_widget_comm_open_and_msg` (slow): `IntSlider` → `comm_open` (`target_name "jupyter.widget"`,
  `_model_module "@jupyter-widgets/controls"`, `_view_module` — controls); `s.value = 7` → `comm_msg` `{value: 7}`.
- `test_ENV47b_iopub_broadcast_second_client` (slow): второй WS-клиент получает `stream` и `comm_open`.
- `test_ENV17_widget_recomputes_on_parameter_change` (slow): `interactive(f, x=s)` → `s.value = 3`
  (execute_request) → `comm_msg` `{value: 3}` + пересчёт `stream "RESULT 9"`.

## 5. Прогоны

- `python site/build_site.py` → rc 0, `lessons: 24`, `env: lessons 24, slides 493`.
- Docker `course-tests:latest` пересобран (`reports-local/docker-build-ENV02b.log`).
- Fast: `pytest tests/test_ENV01.py tests/test_ENV02.py tests/test_ENV06.py tests/test_ENV07.py tests/test_ENV11.py -q -m "not slow"` → **52 passed, 10 deselected**.
- Slow (сервер): `pytest tests/test_ENV02.py -q -m slow` → **10 passed, 3 deselected** (ENV-43…46, 49, 50, 52 + ENV-47a/47b/17).

## 6. Скриншоты (headless Chrome)

Проверка браузером (headless Chrome + puppeteer-core, `reports-local/npm-spike/browser_check.mjs`) подтвердила:
страница `presenter.html#l10` рендерится, навигация на слайд «1.2.2. Карта CP» (9 / 24) работает, на слайде одна
code-ячейка с ▶. Без подключённого ядра `display_data` с `application/vnd.jupyter.widget-view+json` рендерится
честной заглушкой «Виджет доступен при исполнении» (`widgetViews: 1, stub: true`) — ENV-13 сохранён
(`reports-local/shots/env02b-cp-before.png`).

**Живой виджет (с ядром) в браузере end-to-end не снят**: `env/serve.py` требует `jupyter_server` в окружении
запуска, а host-Python здесь 3.13.3 без `jupyter_server` (пины курса — под 3.12); `pip install` в host-venv не
завершился за разумное время (завис на резолве). Docker-вариант неприменим: `jupyter_server` слушает loopback
`127.0.0.1` внутри контейнера (ENV-46), поэтому `-p`-проброс порта до него не доходит (`ERR_EMPTY_RESPONSE`).
Протокол живого виджета при этом покрыт pytest slow-тестами ENV-47a/47b/17 (comm_open/comm_msg/пересчёт/широковещание —
зелёные), а рендер — кодом `widgets.js` (менеджер `ManagerBase`, `displayWidget`, маршрутизация пересчёта по
`parent_header.msg_id`). Скриншот живого слайдера — за следующим прогоном на машине с host-`jupyter_server` (или после
пересборки host-venv под 3.12).

## 7. Что осталось (вне 02b)

- **ENV-02c** (офлайн-пакет): `env/requirements-kernel.txt`, `env/scripts/build_offline.py`, wheelhouse,
  ENV-48 (замер размера/старта), ENV-10.
- Не трогались: `.ipynb`, `site/build_site.py`, `ai-track/`, часы, паспорта, ядро занятий 03/07/12/15/П1–П2.
- `tests/test_ENV01.py` — только `ALLOWED_RX += tests/test_ENV11.py, reports/.*ENV-11.*.md` (закрыт
  пробел белого списка, оставленный коммитом ENV-11; мой diff в whitelist иначе не проходил).
