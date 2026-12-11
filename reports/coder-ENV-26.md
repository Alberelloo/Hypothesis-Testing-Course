# ENV-26 — отчёт кодера: режим чтения без запуска ячеек

Дата: 2026-12-11. Постановка — IMPROVEMENT-BACKLOG.md, ENV-26 (спеки нет, бриф ведущего). Решение
заказчика: «Мне не нужна возможность запускать заново ячейки с визуализацией (код нельзя поменять и новые
визуализации я не поменяю), поэтому убери вообще это. Но мне нужно, чтобы интерактивные графики (с ползунками)
были интерактивными и при смене ползунка менялись сразу».

База: в брифе указан `32fb9c7`, фактически работа начата от `edfc847` (запись ENV-26/27/28 в бэклоге);
к моменту коммита HEAD — `dcc40ba` (ENV-25, чужой коммит; файлы задачи он не трогал).

## Что сделано

| Файл | Правка |
|---|---|
| `env/read.html` | Убраны полоса ядра (`#kernel-strip`, `#kernel-notice`), кнопки «■ прервать» и «⟳ перезапустить ядро». Мета-CSP не менялась (байт-в-байт, ENV-101). Скрипты: markdown-it, KaTeX, highlight.js, `vendor/jupyter/require.js`, модуль `js/read.js`. |
| `env/js/read.js` | Переписан как статический (592 → 206 строк): импортирует только `render.js` и `theme.js`. Клиент ядра и живых виджетов (`kernel.js`, `widgets.js`), чтение `server.json`, очередь запуска/догон, полоса ядра, `?kernel=off`/`?autorun=1`, обработчики `pagehide` ядра — удалены. Остались оглавление, раскрытия решений, тема, рендер; в опции рендера передаётся `readStatic: true`. Запросы страницы — ровно два `fetch`: `manifest.json` и `data/<slug>.json`. |
| `env/js/render.js` | Минимально (общий для чтения, ведущего и аудитории): новая опция `readStatic` — в чтении вместо подсказок о запуске спокойные пометки: «Интерактив доступен в ноутбуке занятия», «Интерактив · доступен в ноутбуке занятия», «… · интерактив доступен в ноутбуке», «Тип <mime> в чтении не отображается». Кнопка запуска ставится только при `runControls` (ведение), как и раньше. Строки ведущего/аудитории не менялись. |
| `env/css/app.css` | Удалены правила только чтения с запуском: `.read.kernel-busy …`, `.kernel-strip`, `.kernel-btn` (+ media query). Правила ведущего (`.kernel-notice`, `.run-button`, `.widget-card`) и стили кадров (`precalc`) на месте. |
| `env/README.md` | Чтение описано как полностью статичное; добавлен раздел «Чтение без запуска ячеек (ENV-26)»; запуск кода описан только для служебных окон (ведущий, аудитория); ядро — служебное (служебные окна и разработка). |
| `tests/test_ENV26.py` (новый) | ENV-103 (структурный), ENV-104 (структурный + исполняемый в headless-браузере по CDP, stdlib; без браузера — skip). Детектор обязателен и красный на прежнем чтении `edfc847`. |
| `tests/test_ENV20.py` | `test_env98_read_mode_is_the_single_interface` — обратный инвариант (комментарий: замена по решению заказчика от 2026-12-11, не ослабление — запрет сети строже). |
| `tests/test_ENV21.py` | Вынужденная минимальная правка `test_env95_slider_replaces_stubs_and_never_touches_kernel` — вне объявленных границ (см. «Решения»). |
| `tests/test_ENV01.py` | Только `ALLOWED_RX`: `tests/test_ENV26.py`, `reports/*ENV-26*.md`. |

`presenter.html`, `audience.html`, `presenter.js`, `audience.js`, `kernel.js`, `widgets.js` не тронуты.

### Что удалено из чтения

▶ на code-ячейках (одиночных, в группах кода и в раскрытых решениях); полоса ядра и кнопки ■/⟳; индикация
«расчёт идёт» и «исполнено сейчас»; плашка «Ядро не запущено»; подсказки о запуске («нажмите ▶», «ведущий
запустит код», «виджет доступен при исполнении»); параметры `?kernel=off`, `?autorun=1`.

### Что осталось работать

- Карточки предрасчитанных кадров ENV-21: слайдер (у `Dropdown` — `<select>`, у `Checkbox` — флажок), при
  движении мгновенно подставляется готовый кадр; темы light/dark; оглавление, раскрытия решений, код
  (показать/скрыть).
- Ячейка с виджетом без кадров: сохранённый вывод либо пометка «Интерактив доступен в ноутбуке занятия» —
  без кнопок запуска.
- Ядро: окно ведущего, аудитория, разработка — как раньше.

## Решения

1. **`vendor/jupyter/require.js` в `read.html` оставлён.** ENV-100 (ENV-23): без AMD-загрузчика plotly
   перестаёт грузиться тем же путём, что на служебных страницах. Это статический файл бандла, бандл живых
   виджетов (`widgets.js`) в чтении им не подхватывается — проверяет ENV-104.
2. **CSP не менялся**: мета-CSP закреплена байт-в-байт одинаковой на четырёх страницах (ENV-101); её
   директива `ws://127.0.0.1:* http://127.0.0.1:*` лишь разрешает источники и не создаёт запросов. Тест
   вырезает мета-CSP перед проверкой адресов.
3. **`tests/test_ENV21.py` — выход за объявленные границы.** Тест `test_env95` требовал, чтобы граф чтения
   содержал `kernel.js`/`widgets.js` и `fetch('server.json')` — это прямое отрицание ENV-26. Правка
   минимальна: граф чтения == графу слайдера без модулей ядра, `server.json`/`requestRun`/`▶` в `read.js`
   отсутствуют; остальные проверки теста не тронуты. Прошу ведущего подтвердить это отступление.
4. **`tests/test_ENV14.py` правок не потребовал**: он проверяет строки `render.js` для ведущего/аудитории,
   которые сохранены.
5. **«0 запросов к 127.0.0.1» прочитан как 0 запросов к ядру.** Сама страница со своими файлами отдаётся
   статическим сервером на `127.0.0.1` (другого способа открыть ES-модули нет). Инвариант ENV-104: ни одного
   запроса с `/api/`, `server.json`, `:8765`, `ws://`, `kernel.js`, `widgets.js`; все запросы идут только
   к источнику, раздающему бандл (плюс `data:`-картинки из данных занятия).
6. **Headless-браузер в тесте**: `--no-sandbox` (страница грузит только локальную статику; в ограниченном
   Job-объекте агентской песочницы Windows брокер песочницы Chrome падает на старте с `0x80000003`).

## Проверка

### Сборка

`python site/build_site.py` (Windows, до начала чужой пересборки `figures/`): код 0, `lessons: 24`,
`env: lessons 24, slides 494`. В чистом клоне сборка внутри тестов (Docker) тоже проходит с кодом 0.
Бандл `site_build/env/` несёт `read.html`, `js/read.js`, `js/render.js`,
`css/app.css` байт-в-байт с исходниками (проверяет ENV-103).

### pytest (Docker `course-tests:latest`, `-q -m "not slow" -p no:cacheprovider`)

Канонический прогон — на чистом клоне HEAD (`dcc40ba`) с ровно тем содержимым, что уходит в коммит
(10 файлов из индекса, сверка по хешам блобов). Рабочее дерево репозитория на время работы было занято
чужой пересборкой `figures/` (ENV-27): сборка в тестах обрывалась «нет файла кадра» (l05, затем l01, l04),
поэтому прогон по рабочему дереву нестабилен и не показателен.

Набор приёмки `tests/test_ENV01.py tests/test_ENV20.py tests/test_ENV21.py tests/test_ENV26.py` плюс
потребители общего рендера `tests/test_ENV14.py tests/test_ENV23.py tests/test_ENV13.py tests/test_ENV02.py
tests/test_ENV10.py`: **1 failed, 96 passed, 1 skipped, 15 deselected** (508 с).

- Единственный красный — не из ENV-26: `test_ENV01E_diff_within_whitelist` — в HEAD `dcc40ba` лежит
  `reports/coder-ENV-25.md` без записи в `ALLOWED_RX`. Правка автора ENV-25 есть в рабочем дереве, но не
  закоммичена; в мой коммит не включена (чужая задача).
- Skip — `test_env104_headless_…`: в образе нет браузера; исполняемая часть подтверждена локально (следующий
  раздел).
- `tests/test_ENV26.py`: ENV-103 — инвариант и детектор passed; ENV-104 — структурная часть passed.
  Детектор на первом прогоне был красным по моей вине (в «чистом» фрагменте оставался `kernel`) — исправлен:
  чистый фрагмент задан явно (`CLEAN_READ`).

### Headless-проверка `read.html#l06` (Chrome 159, CDP, локально на готовом бандле)

Локальный прогон (`tests/test_ENV26.py::test_env104_headless_read_makes_no_kernel_requests_slider_changes_frame`
на `site_build/env`): **OK**. Артефакты — `reports-local/env26/` (каталог игнорируется git):
`headless-report.json`, `evidence.txt`, скриншоты `env26-read-l06-slider.png`, `env26-read-l06-dark.png`.

DOM: 78 ячеек, 20 code-ячеек, узлов запуска — 0, полосы ядра нет, подсказок нет; кнопки страницы — только
`code-toggle` (показать/скрыть код), `theme-toggle`, `toc-toggle`. Ячейка кода:

```html
<div class="cell cell-code" data-cell="2" id="cell-2">
  <div class="code-block code-collapsed">
    <button type="button" class="code-toggle" aria-expanded="false">Показать код</button>
    <pre class="code hljs">…</pre>
  </div>
  <div class="outputs" data-cell-out="2"></div>
</div>
```

Карточка интерактива (2 шт., пометка «Интерактив · предрасчитан при сборке (9 значений)»):

```html
<div class="outputs precalc" data-precalc="prior_mean" data-cell-out="60">
  <div class="precalc-media"><figure class="figure-svg">
    <img class="figure-svg-light" alt="" src="figures/l06/interact/gen043__prior_mean__4-light.svg">
    <img class="figure-svg-dark" alt="" src="figures/l06/interact/gen043__prior_mean__4-dark.svg">
  </figure></div>
  <pre class="stream precalc-text" hidden=""></pre>
  <div class="precalc-control"><span class="precalc-name">prior_mean</span>
    <output class="precalc-value" for="precalc-60-prior_mean">0.0</output>
    <input type="range" class="precalc-range" min="0" max="8" step="1" id="precalc-60-prior_mean"
           aria-label="prior_mean = 0.0" style="--precalc-fill: 50%;"></div>
  <div class="precalc-fixed">зафиксировано при сборке: prior_std = 3.0 · horizon_months = 12 · rollback = 250</div>
</div>
```

Сеть за сессию — 73 запроса, все к источнику бандла: `read.html`, `css/*`, `js/read.js`, `js/render.js`,
`js/theme.js`, `js/plotly-theme.js`, `vendor/{markdown-it,katex,highlight.js,jupyter/require.js}`,
`manifest.json`, `data/l06.json`, `figures/l06/*.svg`, `figures/l06/interact/*`, `css/html-output.css`
(iframe таблиц), шрифты KaTeX и 2 `data:`-картинки. Запросов с `/api/`, `server.json`, `:8765`, `ws://`,
`kernel.js`, `widgets.js` — **0**; ошибок HTTP (кроме `favicon.ico`) — 0; исключений в странице — 0.

Слайдер (`prior_mean`, сетка 0…8): шаг на соседний кадр 0.0 → 0.5 — кадр готов через **8 мс** (сосед
предзагружен, без запроса); шаг через три кадра 0.5 → 2.0 — **213 мс**, страница сама запросила новые файлы
`gen043__prior_mean__8-light.svg`, `__8-dark.svg` и предзагрузила `__7-light.svg` (GET статики). Темы:
светлая — фон `rgb(255, 255, 255)`, показан light-кадр; тёмная — `rgb(17, 20, 24)`, показан dark-кадр,
он загружен; возврат к светлой — работает.

## Не закрыто / вне границ (на решение ведущего)

- `env/scripts/build_offline.py` (README офлайн-пакета, строки 200–207) всё ещё предлагает «нажмите ▶ на
  code-ячейке» в `read.html#l06` и называет режим «чтением с живым исполнением» — устарело после ENV-26.
- `test_ENV01E` красный на чистом HEAD из-за ENV-25 (`reports/coder-ENV-25.md` вне `ALLOWED_RX`).
- Локально на Windows fixture `built_site` не собирает (`python -I` в дочернем процессе: вывод не UTF-8,
  `UnicodeDecodeError`); канонический прогон — Docker.
- Для канонического прогона создан и удалён одноразовый клон репозитория в соседнем каталоге
  (`htc-env26-verify`):HEAD + индекс; в репозитории ничего не изменилось.
- Запись решения в `docs/decisions/` не делалась (вне границ задачи): отмена ENV-98 («▶ на всех code-ячейках
  чтения») по решению заказчика — кандидат на ADR.
