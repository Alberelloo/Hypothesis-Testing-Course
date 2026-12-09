# ENV-06a (M1a-fix-2) — отчёт кодера: группы кода, оглавление, подача выводов, тема графиков

**Роль:** CODER · **Задача:** ENV-06a · **Спека:** `specs/ENV-06.md` · **Ветка:** autonomous-merged · **HEAD:** 4b8dacf.

## Итог

Реализованы пункты 1, 3, 4, 5, 6, 7 и статическая часть 8 (подача plotly/HTML/matplotlib) спеки ENV-06.
Пункт 2 (живые расчёты) и интерактивная часть 8 — за ENV-06b (зависит от ENV-02/03), здесь не тронуты.
Правки только в `env/**`, `tests/test_ENV01.py` (три переформулировки) и новый `tests/test_ENV06.py`;
ноутбуки, `site/build_site.py`, часы и паспорта не тронуты. CSP не ослаблен, Python-зависимостей нет.

- Сборка: `lessons: 24`, `env: lessons 24, slides 493` (rc 0).
- Тесты `tests/test_ENV01.py` + `tests/test_ENV06.py` в `course-tests:latest`: **37 passed**.
- Группы: **54** (120 ячеек, 17 занятий; л03 — 9, л10 — 8, П4 — 8, л17 — 7) — совпадает со спекой.
- Свёрнутые решения: **61** блок (55 теговых П1–П7 + 5 разделов л01 + 1 раздел П6).
- Удалённые потоки прогресс-баров: **2** (л10, ячейки 60 и 63).

### Расхождение со спекой (важно для ревьюера/формана)

Спека F.1 и ENV-22 пишут «л01: `##### Решение` ×3 → 9 ячеек (21–23, 25–27, 33–35)». Фактически в
`01. Статистика в Python. Бутстрап/lecture.ipynb` (не менялся, `git diff cba9eb7..HEAD` пуст) **пять**
заголовков `##### Решение`: ячейки **17, 21, 25, 29, 33** → **15** ячеек решения
(17–19, 21–23, 25–27, 29–31, 33–35). Правило F.1 детерминировано и не различает эти разделы;
реализовано буквально, тест `test_ENV22_solution_head` проверяет факт (15). Это ошибка счётчика в
спеке, а не расхождение реализации — предлагаю поправить спека-факт на «×5 → 15 ячеек».

## Что сделано — по пунктам

### 1. Группы кода (A)
- `env/build.py::_compute_groups`: группируемая ячейка = code + role content + code `show` + не решение;
  группа = максимальная последовательность соседних индексов внутри одного слайда, длина ≥ 2; метка
  `metadata.lecture.group` ∈ {imports, functions, plotting, code} (иное → `BuildError`) начинает группу;
  авто-вид по `ast` (магия `^\s*[%!]{1,2}\w` отбрасывается, `SyntaxError` → `code`). Заголовок и вид —
  в `render.js` («Библиотеки»/«Функции»/«Функции визуализации»/«Код» + «N ячеек · M строк»).
- Манифест занятия и данные получают `groups: [{id, kind, cells}]`, code-ячейка — `group: "gK"|null`.
- Рендер (три окна): `<div class="code-group" data-group="gK">` с одной `.code-toggle`, `code-collapsed`
  прячет только `.code`, вывод виден; по умолчанию свёрнута ⟺ M > 15.
- Проверено: `test_ENV16_groups_consistent` (54/120, согласованность манифеста и данных) и
  `test_ENV16_groups_synthetic` (3 подряд → 1 группа; markdown/solution/hide-input/fragment/slide —
  разрыв; неверная метка → `BuildError`). DOM: л10 — 8 `.code-group`.

### 2. Оглавление (B)
- Глубина `d = min(level,4) − 1` → `toc-l0…toc-l3` (padding 0.4/1.3/2.2/3.1rem, font 0.95/0.90/0.86/0.82em);
  ведущий — уровень заголовка слайда (`firstTitleCell` + `headingOf`), `subslide` — `min(родитель+1,3)`;
  чтение — `headingOf` ячейки. Активный пункт: ведущий — `aria-current="step"` + `scrollIntoView(nearest)`;
  чтение — последний заголовок с `top ≤ 96` на скролле (`requestAnimationFrame`).
- Кнопка `.toc-toggle` общая (fixed, top/left 0.6rem, z-index 40), подпись «▾/▸ Оглавление»; панель
  `padding-top 3.6rem`, `aria-label="Оглавление"`, `overflow-y:auto; overscroll-behavior:contain;
  scrollbar-gutter:stable`; `<h3>Оглавление</h3>` и `#btn-toc` из Controls убраны. Окно < 60rem —
  панель накладывается (`margin-left:0`); без сохранённого состояния открыта ⟺ `(min-width:60rem)`.
- Проверено: `test_ENV18_toc_levels`; DOM л10 — 24 `toc-l…`.

### 3. Прогресс-бары tqdm (C)
- `env/build.py::clean_outputs` + `PROGRESS_LINE` (закрытое множество: `NN%|…| k/n […]`, `NNit […]`,
  `k/n […]`): текст `stream` делится по `\r`/`\n`, совпавшие сегменты удаляются, остальное склеивается,
  пустой поток отбрасывается; применяется в `build_lesson_data`. `ENV-01-B` переформулирован
  (`outputs == clean_outputs(… ноутбука)`).
- Проверено: `test_ENV19_no_progress_lines`, `test_ENV19_clean_outputs_synthetic`,
  `test_ENV19_two_streams_removed` (ровно 2); л10 ячейки 60/63 — stderr tqdm исчез, stdout pandas остался.

### 4. Подсветка Python (D)
- `env/vendor/highlight.js/highlight.min.js` (11.12.0, BSD-3-Clause, 129 254 байта, баннер лицензии в
  файле, `LICENSE` рядом, sha256 `8ab71eb0…`) + записи в `vendor/vendor.json`; `<script src>` на трёх
  страницах. Рендер: `hljs.highlight(…, {language:'python', ignoreIllegals:true})` → `<pre class="code
  hljs"><code class="language-python">`; fences `python`/`py` — `highlightElement`; нет `window.hljs` —
  прежний `<pre>`. Токены — `--tok-*` (8 классов `.hljs-*`) в `app.css`. CSP не менялся.
- Проверено: `test_ENV21_highlight_vendor`; DOM л10 — 296 токенов `hljs-keyword`.

### 5. Таблицы и подача выводов (E)
- `looksLikeTable` и класс `table` удалены; `text/plain`/`stream`/`error` — всегда `<pre>`
  (`white-space: pre; overflow-x: auto`), `pre-wrap` в `env/` нет.
- `text/html` — iframe `srcdoc` с `<meta charset>`, `<style>:root{HTML_OUT_VARS + --html-out-font-size}</style>`
  и `<link rel="stylesheet" href="css/html-output.css">`; новый `css/html-output.css` (`table.dataframe`
  без рамок, линии `--border`, шапка/зебра `--bg-soft`, `tabular-nums`, только `var(--…)`-цвета).
  `iframe.html-output { background: var(--panel); … }` (без `#fff`).
- Проверено: `test_ENV23_html_output_css`; DOM л10 — 4 `iframe.html-output`.

### 6. Скрытие решений (F, H)
- `env/build.py::_solution_flags`: тег `solution` (любой тип) ИЛИ раздел решения (markdown-заголовок
  `Решение`/`Эталон`/`Ответ` → до заголовка уровня ≤ L). Рендер: подряд идущие решения слайда → один
  `<details class="solution">` (закрыт), summary «Решение», внутрь код + вывод + markdown; ячейка-заголовок
  раздела заменяется summary; правило 15 строк к решениям не применяется. Явные `<details>` из markdown —
  ключ `<i>.<k>`.
- Единое состояние: `state.reveal` (store.js) — ведущий переключает и сбрасывает на смене слайда/занятия,
  аудитория применяет и не переключает; чтение — `localStorage['lectorium.reveal.v1']`.
- Проверено: `test_ENV22_solution_synthetic`, `test_ENV22_solution_head` (55 теговых, л01 — 15, П6 —
  `### Эталон`), `test_ENV24_reveal_state`; DOM л01 — 5 `details.solution`.

### 7. Визуализации (G)
- `env/js/plotly-theme.js`: `PLOTLY_THEME_LIGHT`/`PLOTLY_THEME_DARK` (закрытые ключи; тёмные литералы
  `#111418`/`#e8eaed`/`#2b313a`/`#9aa3af`); `applyPlotlyTheme` — глубокая копия, слияние в
  `layout.template.layout` (шаблон/`colorway` сохраняется), ахроматические `black/white` → цвет текста
  (белый — только в тёмной) в слотах `line.color`/`marker.color`/`marker.line.color`/`error_x/y.color`/
  `annotations[*].font.color`/`shapes[*].line.color`/`title.font.color`; данные x/y/z не трогаются.
  `renderPlotly` вызывает `applyPlotlyTheme` до `newPlot`, `staticPlot: true` сохраняется; смена схемы —
  повторный рендер (`watchScheme`). matplotlib PNG — `figure.figure` (белая подложка + рамка + радиус + тень).
- Проверено: `test_ENV20_plotly_theme`; DOM л10 — plotly без ошибок, л08 — 17 `figure.figure`.

### 8. Версионирование
- `schema_version: 2` в `manifest.json` и `data/<slug>.json` (проверено в `test_ENV16_groups_consistent`).

## Скриншоты

В `reports-local/shots/` (gitignored), headless Chrome 1600×1200, сервер на `127.0.0.1:8000`:
`after-read-l10.png`, `after-read-l01.png`, `after-read-l08.png`, `after-presenter-l10.png`,
`after-audience-l10.png`. DOM-проверка (headless `--dump-dom`) подтверждает: л10 — 8 групп, 296 токенов
подсветки, 4 HTML-таблицы, plotly без ошибок; л01 — 5 свёрнутых решений; л08 — 17 карточек `figure`.
«До» — состояние коммита 4b8dacf (ENV-05), визуально зафиксировано в отчёте ENV-05; детальный
before/after в двух темах и тёмный plotly — процедура тестера (ENV-06 критерии 1–7).

## Что не сделано и почему

- **Пункт 2 (живые расчёты) и интерактивная часть 8** — ENV-06b, зависит от ENV-02 (ядро, comm, кнопка ▶)
  и ENV-03 (ipywidgets). Заглушка «Виджет доступен при исполнении» в ENV-06a не меняется (DOM л10 — 3).
- ENV-17 (виджет пересчитывается) — за ENV-06b, здесь не проверяется.
- Полный набор тестов курса не запускался (граница — `test_ENV01.py` + `test_ENV06.py`).

## Изменённые файлы

- `env/build.py` — `PROGRESS_LINE`, `clean_outputs`, `_solution_flags`, `_compute_groups`, `schema_version 2`.
- `env/vendor/highlight.js/{highlight.min.js,LICENSE}`, `env/vendor/vendor.json`.
- `env/css/html-output.css` (новый); `env/css/app.css` — `--tok-*`, `toc-l*`, группы, решения, `figure`, iframe, узкое окно.
- `env/js/plotly-theme.js` (новый); `env/js/render.js`, `store.js`, `presenter.js`, `read.js`, `audience.js`.
- `env/presenter.html`, `read.html`, `audience.html` — подсветка, `.toc-toggle`, `aria-label`.
- `env/README.md`; `tests/test_ENV01.py` (ENV-01-B, ENV-14, ALLOWED_RX); `tests/test_ENV06.py` (новый).

## Выводы прогонов

Сборка (системный Python 3.13): `lessons: 24` · `playbook pages: 5` · `bank pages: 9` · `env: lessons 24, slides 493`.

Тесты (`docker run … course-tests:latest python -m pytest tests/test_ENV01.py tests/test_ENV06.py -q -m "not slow"`): **37 passed in 29.44s**.
