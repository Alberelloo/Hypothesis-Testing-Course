> **Отменено ADR 0061** (P1-06: презентационный слой удалён).

# VIS-01: ADR 0047 «Визуальный язык курса» и единый источник токенов

## Зачем
Токены визуального стиля (цвета двух тем) живут в шести копиях литералов: `env/css/app.css :root` (источник),
`env/js/plotly-theme.js`, `figures/restyle.py`, `figures/fix_dark_svg.py`, `figures/restyle_gif.py`,
`figures/style/dark.mplstyle` (infra-audit §7: «5 копий», фактически 5 потребителей + источник). Любая правка
палитры — ручной перенос в 6 мест, который держат только тесты ENV-06/13/28/46. Одновременно мандат заказчика
(2026-12-17, бэклог «Трек VIS») требует зафиксировать визуальный язык до перевыгонки фигур. Пункты аудита
(`reviews/course-1-audit/CONSOLIDATED.md`): P1.5 «Разрыв „код — инструмент“» (стр. 216), E1 «Неоднородность
авторства» (стр. 437: «Нужен единый шаблон»), стр. 247 «Единая библиотека графиков», план 2.6 (стр. 516) — B25,
поглощённый треком VIS. Задача: `IMPROVEMENT-BACKLOG.md` → VIS-01. **Перенос, а не редизайн:** вид «Лектория»,
сайта и фигур не меняется ни на пиксель.

**Круг 2 (решение формана 2026-12-17 — бэклог VIS-01 п. 3 / VIS-02 п. 4, коммит `08d3469`).** `figures/restyle.py`
входит в `TOOL_FILES` → хеш инструмента 24 манифестов. Перевод `restyle.py`/`restyle_gif.py` на токены,
`TOOL_FILES += palette.py`, переклей манифестов и прогоны docker **переносятся в VIS-02b** (там манифесты всё равно
перевыпускаются). VIS-01 файлы хеша инструмента не трогает; лишнее из круга 1 (`ad343e5`) откатывается (§План);
`tests/test_ENV46.py` не правится и зеленеет автоматически. **Базы:** содержимого — `dace30a`; границ — `cb98712`
(= `dace30a` + ENV-67 «Источники»; `tool_sha256` всех 24 манифестов равен хешу `TOOL_FILES` обеих баз — проверено кодом).

## Границы
**Входит:** (1) черновик ADR 0047 (§Т.2); (2) `design/tokens.json` — единственный источник, генератор
`design/build_tokens.py` (stdlib); (3) перенос значений `app.css :root` (light, dark, дубль «как в системе») без
изменения значений; (4) генерируемые файлы: `env/css/app.css` (три блока), `env/js/plotly-theme.js` (регион),
`figures/style/dark.mplstyle`, `figures/style/light.mplstyle` (новый), `figures/palette.py` (новый),
`site/extra.css` (одна строка); (5) замена литералов в `figures/fix_dark_svg.py` чтением `palette.py` (единственный
Python-потребитель вне хеша инструмента); (6) `tests/test_VIS01.py` + фикстура, белый список ENV-01E, `tests/README.md`.

**Не входит** (запрещено; полный перечень — в VIS-24)
- **Файлы хеша инструмента:** `figures/restyle.py` и всё в `TOOL_FILES` (`figures/runner.py`, `figures/rc/*`,
  `figures/heavy.json|interact.json|timeouts.json`, `tests/exec_helpers.py`), сам `figures/build.py` (в т.ч.
  `TOOL_FILES += palette.py`) и `figures/restyle_gif.py` (в `TOOL_FILES` не входит, но та же палитра и тот же
  `ast.literal_eval` в ENV-46 — переносится вместе). Перевод на токены — VIS-02b. **Все `figures/<slug>/manifest.json`
  (24)** и прогон л06 с доказательством эквивалентности (§Р.1 круга 1 отменён) — VIS-02b. `figures/<slug>/*.{svg,png,gif}`,
  `numbers.md`, `run-outputs.json` — не меняются (ENV-1).
- `tests/test_ENV46.py` (читает `DARK_*` через `ast.literal_eval`; после отката `restyle_gif.py` зелёный без правок,
  ENV-94 сохраняется; чтение атрибутами — VIS-02b). Ноутбуки. `site/build_site.py` (заморожен ENV-01E вместе с
  `make_link_rewriter`), `env/build.py`, `env/js/*` кроме `plotly-theme.js`, `env/css/html-output.css`, `env/vendor/`, `env/*.html`.
- Ядра 03/07/12/15 и П1–П2; `docs/decisions/0001…0046`; ADR 0034/0036 не переписываются. Реализация решений ADR:
  шрифты (VIS-02), архетипы (VIS-03), типоразмеры в ноутбуках, слайды (VIS-09), удаление дублей (VIS-05/08).
  Новых зависимостей нет.

**Разрешённые пути изменений** (тело VIS-24; `figures/restyle*.py`, `figures/build.py`, `figures/<slug>/manifest.json`
в диффе от `cb98712` отсутствуют): `design/tokens.json`, `design/build_tokens.py`, `env/css/app.css`,
`env/js/plotly-theme.js`, `site/extra.css`, `figures/style/dark.mplstyle`, `figures/style/light.mplstyle`,
`figures/palette.py`, `figures/fix_dark_svg.py`, `docs/decisions/0047-*.md`, `specs/VIS-01.md`, `tests/test_VIS01.py`,
`tests/fixtures/vis-01-*.json`, `tests/test_ENV01.py`, `tests/README.md`, `reports/{coder,tester,reviewer}-VIS-01.md`,
`reports/cycles/VIS-01-*.json`; `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md` — только форман (учётные файлы DoD; коммит `08d3469`).
  Поправка круга 2 (2026-12-18): `docs/PROGRESS.md` добавлен в список — шаг 6 плана («Форман: `docs/PROGRESS.md`») без него ломал бы VIS-24.
## Требуемый результат
### Т.1. `design/tokens.json` — схема (обязательные ключи, порядок ключей = порядок вывода)
```json
{ "version": 1,
  "themes": { "light": { "<имя без -->": "<значение-строка>", "...": "30 имён" }, "dark": { "...": "те же 30 имён" } },
  "color-scheme": { "light": "light", "dark": "dark" }, "system": "dark",
  "figure": { "light": { "text": "#262626", "axes-edge": "#cccccc", "tick": "#262626", "grid": "#cccccc", "face": "#ffffff",
                         "plate-fills": ["#ffffff", "#f8f8f8", "#f0f0f0", "#eaeaea"] } },
  "palette": { "data": { "h0": "#4C72B0", "h1": "#C44E52", "target": "#55A868", "neutral": "#7F7F7F" } },
  "roles": { "figure.dark": { "text": "text", "muted": "muted", "border": "border", "plate": "bg-soft", "bg": "bg" },
             "mplstyle.light": { "text.color": "figure.light.text", "axes.edgecolor": "figure.light.axes-edge",
                                 "xtick.color": "figure.light.tick", "ytick.color": "figure.light.tick",
                                 "grid.color": "figure.light.grid", "figure.facecolor": "figure.light.face",
                                 "axes.facecolor": "figure.light.face" },
             "plotly.light": { "font.color": "text", "...": "см. текущий файл", "hoverlabel.bgcolor": "bg" },
             "extra.css": { "figure-bg": "figure-bg" } } }
```
- `themes.*` — ровно переменные трёх блоков `app.css` (light: 30 имён, включая `shadow`, `radius`, `font`, `mono`,
  `selection-text: var(--text)`); `system: dark` — дубль `@media` равен тёмной теме. Комментарии внутри блоков
  (ENV-32/44/66, их читают `tests/test_ENV44.py`, `tests/test_ENV51.py`) остаются: генератор меняет только значение
  в строке `--имя: значение;`. `figure.light` — фактический светлый стиль корпуса (seaborn `whitegrid`,
  `font_scale=1.1`; значения = `sns.axes_style("whitegrid")` в закреплённом окружении, seaborn 0.13.2).
  `roles.mplstyle.dark`, `roles.plotly.dark` — по тому же принципу: значение — имя токена `themes.dark`.
  Изменение токенов: правка `tokens.json` → `python design/build_tokens.py` → коммит сгенерированных файлов.

### Т.2. ADR 0047 — черновик на утверждение заказчиком (`docs/decisions/0047-visual-language.md`)
Статус в шапке: «черновик — на утверждение заказчиком». Разделы: Контекст · Решение (D1–D7) · Альтернативы ·
Последствия · Инварианты · Риски · Что НЕ решается · Открытые вопросы · История ревизий.
- **D1 Токены.** `tokens.json` — источник; потребители — по §Т.1; команда проверки; правило: литерал палитры вне
  токенов — дефект (VIS-2). *Поправка круга 2:* `palette.py` читает только `fix_dark_svg.py`; `restyle.py`/
  `restyle_gif.py` — литералы, равные токенам (ENV-28/46), до VIS-02b; `palette.py` в `TOOL_FILES` не входит.
- **D2 Типографика — две альтернативы, заказчик выбирает.** **A (рекомендация):** Inter + JetBrains Mono, OFL 1.1,
  кириллица, ≈0,5 МБ (*оценка*, перепроверить по файлам в VIS-02), вендоринг в `env/vendor/fonts/` с `vendor.json`.
  **B:** системный стек (текущий `--font`), без вендоринга; matplotlib/plotly выравниваются по метрикам; риск —
  разный вид у читателей и расхождение метрик SVG/страницы (в образе нет Liberation Sans, ENV-63b/V8).
  Таблица критериев: одинаковый вид, вес, офлайн (ENV-4), лицензия, кириллица, метрики.
- **D3 Типоразмеры фигур** (реализация — VIS-02/03): широкий 1×3 (aspect 3,0), широкий 1×2 (2,0), одиночный (1,8),
  квадрат (1,0); кегль ≥ 13 px при ширине колонки 900 px; порог TALL_ASPECT = 1,6 не меняется.
- **D4 Семантическая палитра:** `h0/контроль → #4C72B0`, `h1/тест → #C44E52`, `цель → #55A868`,
  `второстепенное → #7F7F7F`, `порог → --muted` (ахроматический пунктир), `плохо → #C44E52` (зона ошибки с
  прозрачностью; правило отличения от «теста» — открытый вопрос заказчику). Цвет — не единственный канал
  (маркер/штрих/подпись), контраст текста ≥ 4,5:1 в обеих темах (проверка — VIS-03/05).
- **D5 Каналы рендера — решение по ENV-58:** статика — SVG-пары light/dark из одного прогона (ADR 0036 D2); PNG —
  только `heavy.json` и кадры сверх `svg_call_mb`; интерактив — предрасчитанные кадры (ENV-21) и plotly-кадры
  (ADR 0040); HTML в sandboxed-iframe (`html-output.css`, палитра через `HTML_OUT_VARS`) — для статики/анимации
  без JS; JS-рендер из данных — не основной канал (только при готовой спецификации без вычислений на клиенте, ENV-2,
  и когда кадры не укладываются в бюджет); ENV-178 — отчёт VIS-05, ENV-179 — VIS-05/08; base64 (13) и GIF — VIS-08.
- **D6 Поправка ENV-20 п. 4** (решение заказчика 2026-12-17): `presenter.html`/`audience.html` возвращаются в
  интерфейс как режим «Вести» в составе презентационного режима (VIS-09); до его реализации — скрыты, ENV-84 в силе.
- **D7 Порядок перевыгонки (поправка круга 2):** VIS-01 — только токены и генераторы, файлы хеша инструмента и
  манифесты не трогаются (переклей по §Р.1 из круга 1 отменён решением формана 2026-12-17). **VIS-02b** — полная
  перевыгонка (смена шрифта, ≈3–4 ч по ENV-21 п. 7, блоками, манифесты один раз); в VIS-02b же — перевод
  `figures/restyle.py`/`figures/restyle_gif.py` на `figures/palette.py` и `TOOL_FILES += figures/palette.py`.
  → VIS-06 (пилот 06/07/09) → VIS-08 (пакеты) вместе с ENV-59.
- Согласовать с D1/D7 остальные разделы ADR: «Инварианты» (VIS-23), «Последствия», «Риски» (Р.1 «STALE-манифесты»
  снять; правку `tests/test_ENV46.py` не обещать — VIS-02b), «Что НЕ решается» (добавить: перевод `restyle*`,
  `TOOL_FILES += palette.py`, переклей манифестов — VIS-02b). «Открытые вопросы» сохранить. Число в ADR — только
  со ссылкой на источник (`reviews/visual-style/…` с параграфом, ADR, бэклог, отчёт) или с пометкой «оценка».

### Т.3. Правила генератора `design/build_tokens.py`
- Stdlib; без флагов — запись, `--check` — ничего не пишет, rc=1 и список `файл: что разошлось`. UTF-8 без BOM;
  переводы строк — как в текущем файле, новые файлы — LF. Идемпотентен.
- `app.css`: in-place, как `fix_dark_svg.py`: в каждом из трёх блоков (`:root, :root[data-theme="light"]`,
  `:root[data-theme="dark"]`, `:root:not([data-theme="light"]):not([data-theme="dark"])` внутри
  `@media (prefers-color-scheme: dark)`) каждая строка `--имя: значение;` приводится к значению токена; прочие строки
  не трогаются. Начиная с `:root,` файл байт-равен `dace30a`; шапка-комментарий может быть переписана (источник —
  `design/tokens.json`, команда проверки).
- `plotly-theme.js`: регион `// @tokens:begin … // @tokens:end` (строки 5–53: `PLOTLY_THEME_LIGHT`,
  `PLOTLY_THEME_DARK`, `TEXT_COLOR`) — вывод генератора; вне региона байт-равен `dace30a`.
- `dark.mplstyle` — целиком вывод генератора, байт-равен `dace30a`; `light.mplstyle` — аналогичный формат.
- `figures/palette.py` — целиком: `DARK_TEXT, DARK_MUTED, DARK_BORDER, DARK_PLATE, DARK_BG` (из `themes.dark`
  через `roles.figure.dark`), `THEME_TEXT = figure.light.text`, `LIGHT_FILLS = figure.light.plate-fills`.
- `site/extra.css`: строка `background: #ffffff; /* @token: figure-bg */` (было `#fff` — тот же цвет).

### Т.4. Потребители Python
Только `fix_dark_svg.py` загружает палитру из `figures/palette.py` по пути `Path(__file__).with_name("palette.py")`
через `importlib` (надёжно и в `runner.py` — Docker монтирует репозиторий в `/work`, и в тестах, грузящих модуль
по файлу). Имена констант остаются атрибутами модуля (их читает `tests/test_ENV28.py`):
`fix_dark_svg.DARK_TEXT/DARK_PLATE/THEME_TEXT/LIGHT_FILLS`. Тела функций не меняются (`rekey_manifest` остаётся
для VIS-02b). `restyle.py`, `restyle_gif.py`, `build.py` — байт-равны `cb98712` (свои литералы `DARK_*`:
`test_ENV28.py` читает атрибутами, `test_ENV46.py` — `ast.literal_eval`). `palette.py` генерируется целиком,
включая `DARK_BG` (прочитает `restyle_gif.py` в VIS-02b).

## Критерии приёмки
1. VIS-1: `python design/build_tokens.py --check` → rc=0; повторная запись не меняет ни байта.
2. VIS-3/Т.3: `app.css` с `:root,`, `plotly-theme.js` вне региона, `dark.mplstyle` байт-равны `dace30a`;
   `light.mplstyle` существует, его 7 значений = `sns.axes_style("whitegrid")` (seaborn 0.13.2; в `.venv-tests`
   seaborn нет — `pytest.skip` с причиной).
3. VIS-2, VIS-23в: в `fix_dark_svg.py` нет литералов палитры, константы-атрибуты равны токенам.
4. VIS-23а,б,г: `restyle.py`, `restyle_gif.py`, `build.py` и все 24 манифеста байт-равны `cb98712`;
   `tool_sha256` манифестов == `_env_hashes(занятие)[2]` без docker и переклея; `palette.py` не в `TOOL_FILES`.
5. VIS-22: ADR 0047 — D1–D7, статус черновика, альтернативы A/B с рекомендацией, «Открытые вопросы»; D1/D7/
   Инварианты/Последствия/Риски согласованы с §Т.2.
6. Тесты VIS-1…VIS-3, VIS-22…VIS-24 зелёные; ENV-06/10/13/20/28/32/44/46/51/58 зелёные без правок (`tests/test_ENV46.py` — без изменений в диффе).
7. VIS-24: `git diff --name-only cb98712 31027a8` ⊆ «Разрешённые пути» (дифф задачи заморожен на закрывающем коммите); `python site/build_site.py` без ошибок.
8. Коммит круга 2 один: `VIS-01: откат restyle.py/restyle_gif.py/build.py к базе, границы по решению формана (круг 2)`.

## Инварианты для тестов
Команда тестера (Windows, воркдрево `vis-01-visual-language`; docker в сессии доступен — образ `course-tests:latest`):
`.venv-tests\Scripts\python.exe -m pytest tests/test_VIS01.py -q`, затем быстрый набор
`.venv-tests\Scripts\python.exe -m pytest tests/ -q -m "not slow" -p no:cacheprovider`. В `.venv-tests` нет seaborn —
проверка `light.mplstyle` пропускается с причиной. В VIS-01 нет проверок, зависящих от docker: скип «нет docker» — дефект теста.

- **VIS-1** — сгенерированные части файлов байт-равны выводу генератора из `tokens.json`. Уровень: исполняемость +
  структурный. Для каждого F из {`app.css` (три блока), `plotly-theme.js` (регион), `dark.mplstyle`, `light.mplstyle`,
  `palette.py`, `extra.css` (строки `@token`)} вызвать функцию рендера `design/build_tokens.py` (импорт по пути) и
  сравнить с файлом; `--check` через `subprocess` → rc=0. Детектор: в копии репозитория во временном каталоге меняется
  одно значение (`--bg` light) → `--check` rc=1, вывод называет `env/css/app.css` и `bg`.
- **VIS-2** — вне токенов нет литералов палитры в `env/js/*.js`, `figures/*.py`, `figures/style/*`, `site/extra.css`.
  Уровень: структурный. Литерал цвета = `#rgb/#rrggbb/#rrggbbaa`, `rgb(`/`rgba(`, имена `white|black`. Не считаются:
  генерируемые файлы/регионы VIS-1; **закрытый список исключений-файлов — ровно два**: `figures/restyle.py`,
  `figures/restyle_gif.py` (литералы до VIS-02b); детекторы ахроматики *данных*: `plotly-theme.js`: `BLACKS`, `WHITES`,
  `'rgba(0,0,0,0)'`; `fix_dark_svg.py`: `_NAMED`, аргумент `"#000000"` в `is_role_dark`. Python разбирать через `ast`
  (без docstring). Тест обязан проверять, что множество файлов с литералом вне генерируемых регионов **равно ровно**
  `{figures/restyle.py, figures/restyle_gif.py}` (константа теста): новый файл с литералом падает, даже если его
  добавить в список исключений. Детектор 1: временный файл с `'#e8eaed'` вне исключений → нарушение называет файл,
  строку, литерал; детектор 2: третий файл-исключение → падение.
- **VIS-3** — палитра `app.css` (обе темы + дубль) сохранена. Уровень: контентный. Фикстура
  `tests/fixtures/vis-01-app-css-baseline.json` — упорядоченные пары (имя, значение) трёх блоков по разбору
  `git show dace30a:env/css/app.css`; тест сверяет фикстуру с этим разбором (нет объекта — skip с причиной), текущий
  `app.css` и `themes.light/dark` — с фикстурой, `themes.dark` — с дублем. Ожидание: 30/30/30 пар, 0 расхождений;
  `palette.data` — 4 цвета присутствуют в коде ноутбуков (вывод скрипта спеки: 18/18/17/16 ноутбуков из 24).
- **VIS-22** — ADR 0047 — черновик с полным набором решений. Уровень: структурный + контентный. Файл есть; в первых
  5 строках есть «черновик» и «утвержден» (корень); есть заголовки D1–D7; текст содержит: `tokens.json`; `Inter`,
  `JetBrains Mono`, `OFL`, `системн`; `1×3`, `1×2`, `квадрат`; `H0`, `H1`, `порог`, `цель`, `плохо`; `SVG`, `кадры`,
  `plotly`, `iframe`, `ENV-58`; `ENV-20`, `2026-12-17`; `VIS-02b`, `VIS-06`, `VIS-08`; `Открытые вопросы`. Числа
  с единицами (px, МБ, ч, %) — в абзаце со ссылкой-источником (`reviews/`, `ADR`, `ENV-`, `VIS-`) или словом «оценка».
- **VIS-23** — пайплайн фигур не затронут (без docker). (а) Структурный: 24 слага — манифест байт-равен `cb98712`
  и `manifest.tool_sha256 == figures/build.py::_env_hashes(занятие)[2]` (чистые хеши файлов `TOOL_FILES`; `_cache_key`
  не вызывается). (б) `figures/build.py` байт-равен `cb98712`; `'figures/palette.py' in build.TOOL_FILES` — `False`.
  (в) `fix_dark_svg.DARK_TEXT == themes.dark.text`, `fix_dark_svg.DARK_PLATE == themes.dark['bg-soft']`,
  `fix_dark_svg.THEME_TEXT == figure.light.text` (атрибуты модуля, импорт по пути; `restyle*` и ENV-46 не участвуют).
  (г) `git diff --name-only cb98712 31027a8` не содержит `figures/<slug>/manifest.json`, `figures/restyle*.py`, `figures/build.py`.
  (д) Контентный: `reports/coder-VIS-01.md` — статус «переклей, перевод `restyle*`, `TOOL_FILES` — VIS-02b», нет
  утверждений «переклей выполнен» / «манифесты актуальны после переклея» / «доказательство §Р.1». Детектор (а): в копии
  `build.py` изменён один байт `TOOL_FILES`-файла → хеш меняется; (б): список с добавленным `palette.py` → нарушение.
- **VIS-24** — границы задачи. Уровень: структурный. `git diff --name-only cb98712 31027a8` ⊆ «Разрешённые пути»
  (база границ — `cb98712`: ENV-67 «Источники» между `dace30a` и задачей; `IMPROVEMENT-BACKLOG.md` — коммит формана
  `08d3469`, учётный файл DoD, разрешён); в диффе нет ни одного пути из «Не входит» (`*.ipynb`, `figures/build.py`,
  `figures/restyle*.py`, `tests/test_ENV46.py`, `figures/<slug>/manifest.json`, `figures/<slug>/*.{svg,png,gif}` …).
  Детектор: путь вне списка (`README.md`) → нарушение.
  **Поправка после закрытия (2026-12-18, форман):** верхняя граница диффа — закрывающий коммит задачи `31027a8`
  («VIS-01: ревью PASS (круг 3)…»), а не HEAD: HEAD двигается каждой следующей задачей (ENV-68 правит `tests/test_B05.py`,
  `tests/test_Q29.py` и т.п.), и с HEAD проверка краснела бы по чужим причинам. То же — для VIS-23(г).

## Математическая корректность
Задача математику не меняет; формул и утверждений в материалах не добавляет. Числа в ADR 0047 — только из
перепроверенных источников (скрипт — `json.loads` по 24 ноутбукам, код в отчёте тестера). Подтверждено: 24 ноутбука;
`interact` 33; plotly 13; `set_theme`/`set_style` — 21 code-ячейка (infra-audit: 18 + 3); палитра данных
`#4C72B0/#C44E52/#55A868/#7F7F7F` — в 18/18/17/16 ноутбуках, `#DD8452` — 7, `#8172B3` — 5. Дефекты разбора inventory
§6 (в ADR не переносить): «`set_theme` только в l05/l07/l08/l17» и «`rcParams` в 4» — неверно (21 ячейка); «18 из 33»
пар «статика + interact» — эвристика, бэклог говорит «15 из 33» (решает VIS-05); «7 GIF» — уточнить в VIS-08;
«113 figsize» — не перепроверялось. «≈0,5 МБ» шрифтов — оценка. Хеш инструмента: `tool_sha256` = sha256 по `TOOL_FILES`
(`rel\0sha256(файл)\n`), от docker не зависит; `cache_key` дополнительно включает `docker_id` — в VIS-01 не проверяется.

## План изменений
Круг 2 — поверх `ad343e5`; порядок обязателен (шаги 1–2 снимают docker-зависимость всех проверок).
1. **Откат к `cb98712` байт-в-байт:** `git checkout cb98712 -- figures/restyle.py figures/restyle_gif.py
   figures/build.py` (перед этим `git status` чист; `git diff --name-only cb98712 HEAD` — 19 путей, среди них три
   файла хеша инструмента). Проверка: `git diff --quiet cb98712 -- <три файла>`; `build.TOOL_FILES` не содержит
   `palette.py`; `tool_sha256` 24/24 манифестов равен `_env_hashes(занятие)[2]` без переклея; ENV-46 зелёный без правок.
2. `tests/test_VIS01.py`: удалить `test_inv_5_vis23b_cache_key` (docker), `test_inv_5_vis23d_report_has_l06_proof`
   (§Р.1), проверку `restyle`/`restyle_gif` из `test_inv_5_vis23c_constants_equal_tokens` (оставить только
   `fix_dark_svg`); написать тесты VIS-23 (а–д) с детекторами (а), (б); VIS-2 — множество файлов с литералами равно
   ровно двум (константа), детектор 2; VIS-24 — база `cb98712`, расширенный список запретов; `ALLOWED_RX` теста —
   новый «Разрешённые пути». VIS-3 и фикстура (`dace30a`) — без изменений.
3. `tests/README.md`, строка `test_VIS01.py`: VIS-2 (исключения — ровно два файла до VIS-02b), VIS-23 («пайплайн
   фигур не затронут: манифесты и `build.py` байт-равны `cb98712`, `tool_sha256` = хешу инструмента без docker,
   `fix_dark_svg` = токенам; без `cache_key` и §Р.1»), VIS-24 (база `cb98712`). `tests/test_ENV01.py`: поправить
   комментарий блока VIS-01 в `ALLOWED_RX` (без `restyle*.py`, `build.py`, манифестов).
4. ADR 0047 по §Т.2: D1, D7, «Инварианты», «Последствия», «Риски», «Что НЕ решается»; «Открытые вопросы» сохранить;
   «История ревизий» — строка 2 «круг 2: границы по решению формана (2026-12-17)». `reports/coder-VIS-01.md`:
   статус — «перенос в VIS-02b по решению формана»; инструкцию «Р.1 — прогон л06 и переклей» оставить как вход
   для VIS-02b, не как шаг VIS-01.
5. Проверка: `python design/build_tokens.py --check` rc=0; `pytest tests/test_VIS01.py tests/test_ENV46.py
   tests/test_ENV28.py tests/test_ENV01.py -q`; `python site/build_site.py`; быстрый набор по команде §Инварианты.
6. Коммит один (критерий 8). Форман: `docs/PROGRESS.md`, статус бэклога.

## Риски и как их снять
- **Хеш инструмента.** `restyle.py` входит в `TOOL_FILES`; после отката к `cb98712` хеш равен базе, все 24 манифеста
  актуальны без переклея (проверено: 24/24 манифестов = хешу `TOOL_FILES` обеих баз). Контроль — VIS-23а/б; любая
  правка `TOOL_FILES` до VIS-02b — вне границ (VIS-24).
- **ADR расходится с фактом** («константы читают restyle.py», «`palette.py` в `TOOL_FILES`») — правится шагом 4 плана;
  ревьюер сверяет D1/D7/Инварианты с §Т.4. ADR принят заказчиком с правками → правки отдельной ревизией ADR,
  спека VIS-02 не стартует до утверждения.
- ~15 тестовых модулей парсят `app.css` по селекторам и комментариям (ENV-32/44/51) → in-place без изменения байтов.
  `extra.css` меняет байты (`#fff` → `#ffffff`) — цвет тот же; `test_Q10.FORBIDDEN_EXACT` — список задачи Q10,
  не запрет для VIS. Формат вывода генератора расходится с файлами → `--check` красный, чинится генератором, а не файлом.
- **VIS-02b наследует** (бэклог VIS-02 п. 4; повторить в спеке VIS-02b): перевод `restyle.py`/`restyle_gif.py` на
  `palette.py`, `TOOL_FILES += palette.py`, `tests/test_ENV46.py` → атрибуты модуля, прогон л06 с доказательством,
  переклей 24 манифестов.

## Документация
- `docs/decisions/0047-visual-language.md` — черновик (§Т.2); после утверждения статус меняет форман. `docs/PROGRESS.md`
  (форман): VIS-01 done — токены, генератор, ADR 0047 (черновик), `fix_dark_svg.py` на токенах; «переклей манифестов,
  перевод `restyle*`, `TOOL_FILES += palette.py`, прогоны docker — VIS-02b»; решения заказчика по ADR — «ждёт».
  `IMPROVEMENT-BACKLOG.md` (форман): статус VIS-01; в ENV-20 п. 4 — ссылка «поправлен ADR 0047 D6 (2026-12-17)».
  `tests/README.md`: строка `test_VIS01.py`. `ALLOWED_RX` (`tests/test_ENV01.py`): `^design/`, `^site/extra\.css$`,
  `^docs/decisions/0047-.*\.md$`, `^specs/VIS-01\.md$`, `^tests/test_VIS01\.py$`, `^tests/fixtures/vis-01-.*\.json$`,
  `^reports/(coder|tester|reviewer)-VIS-01\.md$`, `^reports/cycles/VIS-01-.*\.json$` — оставить (`^env/`, `^figures/` уже есть).

## Открытые вопросы
Вопросы круга 1 решены форманом (номера VIS-22…24, база границ `cb98712`). ADR 0047 остаётся черновиком на
утверждение заказчиком: D2 типографика A/B; D4 «плохо»/«тест» один цвет; D3 типоразмеры. Спека VIS-02 не стартует
до утверждения ADR.
