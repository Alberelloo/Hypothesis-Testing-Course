# Отчёт кодера — ENV-23: plotly не теряется при AMD (require.js)

Дата: 2026-12-11. Ветка `autonomous-merged`, база `3a284f2`. Спеки/пункта бэклога нет — работа по брифу ведущего.

## 1. Что сделано

| Файл | Правка |
|---|---|
| `env/js/render.js` | `loadPlotly`: если на странице AMD-загрузчик (`window.requirejs` — функция и `window.define.amd`), plotly грузится через `window.requirejs(['vendor/plotly/plotly.min'], ok, errback)` и модуль присваивается `window.Plotly`; иначе — как раньше, обычным `<script>` (появились `onerror`). Очередь вызовов сбрасывается и при успехе, и при неудаче. `renderPlotly`: после загрузки проверяет `window.Plotly`; если его нет — на месте графика `.plotly-error` с `role="alert"` и текстом «График не отобразился: …» (не зависает и не бросает в консоль). |
| `tests/test_ENV23.py` (новый) | структурные тесты без браузера: ENV-99 — загрузчик переживает AMD; ENV-100 — без plotly на месте графика ошибка, одна и та же правка на всех страницах; ENV-101 — CSP не ослаблен, бандл несёт правку. Для каждого инварианта — детектор, показанный красным на старом коде. |
| `tests/test_ENV01.py` | только белый список коммитов (`ALLOWED_RX`): +3 строки для `tests/test_ENV23.py` и `reports/*ENV-23*.md`. |
| `env/read.html`, `env/presenter.html`, `env/audience.html` | не менялись: все три страницы подключают один `js/render.js`, порядок скриптов не трогал. |

CSP во всех трёх страницах не менялся (проверяется тестом ENV-101 по исходникам и по собранному бандлу).

## 2. Почему такой подход

- Голова UMD-обёртки `plotly.min.js` (v2.35.2): при `define.amd` библиотека регистрируется как анонимный модуль `define([], e)` и **не** создаёт `window.Plotly`. С ENV-20 (`require.js` для виджетов) `read/presenter/audience` стали AMD-страницами, поэтому прежний `loadPlotly` (ждёт `onload`, берёт `window.Plotly`) получал `undefined`.
- Загружать через сам `requirejs([...])` — это тот же канал, что и у виджетов (`widgets.js` делает `window.requirejs([AMD_PATH], …)`): один загрузчик, один порядок, без второй копии файла.
- Вариант «временно спрятать `define.amd`» отверг: в окне подмены мог исполниться AMD-бандл виджетов и зарегистрироваться без имени — гонка, обратная той, что чиним.
- Ошибка на месте графика — вместо тихой потери: очередь раньше ждала вечно, если скрипт не загрузился.

## 3. Как проверено (headless Chrome, стенд)

Скрипт: `reports-local/npm-spike/env23_verify.mjs` (puppeteer-core, перехват запросов, репозиторий не меняется). Результаты: `reports-local/shots/env23-results.json`, лог `env23-verify.log`.

**Важно про стенд.** Рабочее дерево в момент проверки — в состоянии незакоммиченной ENV-22: с 04:43 `figures/l10/interact/` отсутствует (идёт перегенерация кадров: `reports-local/_env22/pool22.py`, `run10.py`), а `figures/l10/manifest.json` уже ссылается на кадры. Поэтому `python site/build_site.py` в рабочем дереве падает: `env: 1.10: ячейка Av2rA3xrM_tL: нет файла кадра interact/Av2rA3xrM_tL__theta__0.plotly.json` (`reports-local/_env23/build.log`), и `stand.ps1` сейчас не соберётся. Проверка сделана на **изолированной сборке HEAD `3a284f2` + мой `env/js/render.js`** (worktree `reports-local/_env23/tree`, сборка rc 0; `site_build/env/js/render.js` байт-в-байт равен исходнику, sha256 `8D714827…765A381`), статика на `127.0.0.1:8001`, ядро — тот же контейнер стенда (8765).

### 3.1. До правки (бандл, который стоял на стенде)

`read.html#l10`, без подмен запросов: 14 `div.plotly`, графиков 0, `window.Plotly` undefined, запрос к `plotly.min.js` один и успешный (200), в каждом div текст `График не отобразился: Cannot read properties of undefined (reading 'newPlot')`. Файлы: `env23-before-*`. 14 = 11 сохранённых plotly-выводов l10 + 3 предвычисленные карточки ENV-22 (в HEAD их нет).

### 3.2. После правки — `read.html#l10` без ядра

| Режим | `div.plotly` | нарисовано (`js-plotly-plot` + `main-svg`) | пустых | `.plotly-error` | `window.Plotly` | запросов plotly | запросов к ядру | ошибок в консоли |
|---|---|---|---|---|---|---|---|---|
| amd-ok (как в бандле) | 11 | **11** | 0 | 0 | object | 1 | 0 | 0 |
| amd-404 (plotly не отдался) | 11 | 0 | 0 | **11** | undefined | 1 | 0 | 0 |
| noamd-ok (без require.js) | 11 | **11** | 0 | 0 | object | 1 | 0 | 0 |
| noamd-404 (без AMD, plotly не отдался) | 11 | 0 | 0 | **11** | undefined | 1 | 0 | 0 |

11 — ровно число plotly-выводов в `data/l10.json` (ячейки 13, 17, 27, 34, 40, 44, 47, 53, 57, 60, 63). В каждом из 11 узлов режимов 404 текст: «График не отобразился: библиотека графиков не загрузилась (vendor/plotly/plotly.min.js)», `role="alert"`. Состояние устойчиво за 6.3 с (amd-ok), 5.5 с (noamd-ok), 2.2 с (режимы 404).

DOM-фрагмент первого графика (ячейка 13), `env23-a-read-l10-cell13.dom.html`:

```html
<div class="plotly js-plotly-plot"><div class="plot-container plotly"><div class="user-select-none svg-container" style="position: relative; width: 100%; height: 720px;"><svg class="main-svg" xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1148" height="720" style="background: rgba(0, 0, 0, 0);"><!-- svg: 3803 элементов --></svg><div class="gl-container"></div><svg class="main-svg" … width="1148" height="720"><!-- svg: 38 элементов --></svg><div class="modebar-container" style="position: absolute; top: 0px; right: 0px; width: 100%;"></div><svg class="main-svg" … width="1148" height="720"><!-- svg: 1 элементов --></svg></div></div></div>
```

(содержимое svg схлопнуто для отчёта; в узле 3826 svg-элементов, 502 trace в `gd.data`).

### 3.3. Совместно с виджетами (ENV-02b): `read.html#l05`, ответ plotly задержан на 4.3 с

Через `renderOutputs` добавлен probe-график (запускает `loadPlotly`), сразу нажата ▶ у ячейки 8. Хронология: запрос plotly на 1.83 с → ответ на 6.12 с; `jupyter-widgets.js` запрошен на 1.91 с, т.е. **бандл виджетов исполнился, пока plotly был в полёте**. Итог: виджет живой (1 представление, 4 `noUi-handle`, 10.0 с), probe-график нарисован, `define.amd` на месте, `requirejs(['vendor/jupyter/jupyter-widgets'])` резолвится объектом, запрос к plotly ровно один, ошибок в консоли и `pre.error` нет.

### 3.4. Presenter и аудитория: `presenter.html#l10`

Клавишами → слайд 6/24 (первый слайд с plotly): `#stage` — 1 из 1 нарисован, версия 2.35.2. Настоящий клик по «Аудитория» открывает `audience.html#l10`; аудитория следует за состоянием ведущего и рисует тот же слайд: 1 из 1 за 2.7 с. Ошибок нет.

### 3.5. Скриншоты

`reports-local/shots/env23-*.png`: `a-read-l10-cell13-plotly` (359 КБ против 3.8 КБ до правки), `a-read-l10-viewport`, `d-{amd-404,noamd-ok,noamd-404}-read-l10-cell13`, `b-read-l05-live-widget`, `b-read-l05-probe-plot`, `c-presenter-l10-plotly-slide`, `c-audience-l10-plotly-slide`. **Визуально я их не смотрел**: модель в этой сессии не принимает изображения (`read_image` вернул отказ). Доказательство — DOM и счётчики выше; снимки приложены для просмотра человеком.

## 4. pytest (Docker, `course-tests:latest`)

Команда: `python -m pytest tests/test_ENV01.py tests/test_ENV21.py tests/test_ENV23.py -q -m "not slow" -p no:cacheprovider`.

- **Рабочее дерево как есть** (смонтирован `/work`; выписка из вывода задания — `reports-local/_env23/pytest-docker-worktree.log`): `13 failed, 52 passed, 2 deselected` за 452 с. Все 13 падений — не из моей правки: 10 из-за упавшей сборки (нет кадров ENV-22, см. выше; в их числе `test_env101_bundle_carries_fix_and_csp` — сборка rc≠0), 2 — тесты ENV-21/22 по недописанному `figures/l10/manifest.json`, 1 — `test_ENV01E_diff_within_whitelist` (см. ниже).
- **Изолированный клон HEAD `3a284f2` + мои файлы** (тот же образ; лог `reports-local/_env23/pytest-docker-isolated.log`): `1 failed, 63 passed, 1 deselected` за 30 с. Единственное падение — `test_ENV01E_diff_within_whitelist`: `файл вне белого списка: docs/decisions/0041-number-confirmation.md`. Это **не ENV-23**: ADR 0041 закоммичен в ENV-17 (`eaaa390`) без строки в `ALLOWED_RX`, тест красный уже на `3a284f2` до моих правок.

Все 8 тестов `tests/test_ENV23.py` зелёные, включая детекторы «красный на старом коде» (ENV-99 — старый `loadPlotly`, ENV-100 — старый `renderPlotly`, ENV-101 — ослабленный CSP).

## 5. Состояние после работы

- Главный `site_build/env` сейчас недособран (моя попытка `build_site.py` в рабочем дереве упала на ENV-22: нет `data/`, `manifest.json`; `server.json` уцелел благодаря ENV-20). После завершения перегенерации кадров ENV-22 `reports-local/stand.ps1` соберёт заново — до этого стенд на 8000 отдаёт неполный бандл.
- Оставил для повторной проверки: worktree `reports-local/_env23/tree` (detached `3a284f2` + мой `render.js`, собранный бандл с `server.json` → 8765). Поднять: `python -m http.server 8001 --bind 127.0.0.1 --directory reports-local/_env23/tree/site_build/env`, затем `cd reports-local/npm-spike; $env:ENV23_BASE='http://127.0.0.1:8001'; node env23_verify.mjs`. Убрать: `git worktree remove --force reports-local/_env23/tree`.
- Локальные файлы (не коммитятся, каталог игнорируется): `reports-local/npm-spike/env23_verify.mjs`, `reports-local/shots/env23-*`, `reports-local/_env23/`.

## 6. Открытые вопросы и отклонения

1. **`test_ENV01E` красный на HEAD из-за ENV-17** (ADR 0041 вне белого списка). Не чинил: правка вне ENV-23. Однострочное решение для ведущего — добавить `r"^docs/decisions/0041-.*\.md$"` в `ALLOWED_RX`.
2. **Бюджет превышен**: ≈37 мин вместо 20 (ушло на изоляцию проверки из-за сломанной сборки рабочего дерева и на отладку puppeteer-скрипта).
3. **Идентификаторы инвариантов ENV-99/100/101 — предложение**: пункта ENV-23 в `IMPROVEMENT-BACKLOG.md` и спеки нет. Если у ведущего другие номера — переименую в `tests/test_ENV23.py`.
4. **Стили `.plotly-error`**: правила в `env/css/app.css` нет (файл вне границ), текст ошибки выводится обычным текстом блока. Если нужен вид «ошибки» — отдельная строка в CSS.
5. **Другие AMD-загрузчики** (не require.js): ветка с `define.amd`, но без `window.requirejs` уходит в обычный `<script>` и, если библиотека не станет глобальной, показывает явную ошибку на месте графика. В курсе такого загрузчика нет.
6. Проверка на стенде по брифу (`stand.ps1` → 8000) не выполнена по причине из п. 3 — заменена изолированной сборкой того же HEAD с той же правкой.
