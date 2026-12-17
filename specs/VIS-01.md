# VIS-01: ADR 0047 «Визуальный язык курса» и единый источник токенов

## Зачем
Токены визуального стиля (цвета двух тем) живут в шести копиях литералов: `env/css/app.css :root` (источник),
`env/js/plotly-theme.js`, `figures/restyle.py`, `figures/fix_dark_svg.py`, `figures/restyle_gif.py`,
`figures/style/dark.mplstyle` (infra-audit §7: «5 копий», фактически 5 потребителей + источник). Любая правка
палитры — ручной перенос в 6 мест, который держат только тесты ENV-06/13/28/46. Одновременно мандат заказчика
(2026-12-17, бэклог «Трек VIS») требует зафиксировать визуальный язык до перевыгонки фигур.
Пункты аудита: `reviews/course-1-audit/CONSOLIDATED.md` — P1.5 «Разрыв „код — инструмент“» (стр. 216: «Код отрисовки
занимает больше половины экрана», подтверждает E1), E1 «Неоднородность авторства» (стр. 437: «Каждое занятие для
слушателя — новый „интерфейс“. Нужен единый шаблон»), стр. 247 «Единый шаблон ноутбука … Нужна единая библиотека
графиков», план 2.6 (стр. 516) — задача B25, поглощённая треком VIS. Задача: `IMPROVEMENT-BACKLOG.md` → VIS-01.

**Перенос, а не редизайн:** после задачи вид «Лектория», сайта и фигур не меняется ни на пиксель.

## Границы
**Входит**
1. Черновик ADR 0047 (на утверждение заказчиком) — структура в §Т.2.
2. `design/tokens.json` — единственный источник; генератор `design/build_tokens.py` (только stdlib).
3. Перенос значений `app.css :root` (light, dark, дубль «как в системе») в токены без изменения значений.
4. Генерируемые/управляемые файлы: `env/css/app.css` (три блока палитры), `env/js/plotly-theme.js` (регион),
   `figures/style/dark.mplstyle`, `figures/style/light.mplstyle` (новый), `figures/palette.py` (новый),
   `site/extra.css` (одна аннотированная строка).
5. Замена литералов в `figures/restyle.py`, `figures/fix_dark_svg.py`, `figures/restyle_gif.py` чтением
   `figures/palette.py`; `figures/build.py` — только `TOOL_FILES += figures/palette.py`.
6. Переклей `tool_sha256`/`cache_key` в 24 `figures/<slug>/manifest.json` после доказанной эквивалентности (§Р.1).
7. Тесты `tests/test_VIS01.py` + фикстура; белый список ENV-01E; строка в `tests/README.md`.

**Не входит** (запрещено)
- Ноутбуки, `figures/<slug>/*.{svg,png,gif}` и `numbers.md`/`run-outputs.json` — не меняются (ENV-1).
- `site/build_site.py` (функции заморожены ENV-01E, `make_link_rewriter` тоже не трогаем), `env/build.py`,
  `env/js/*` кроме `plotly-theme.js`, `env/css/html-output.css`, `env/vendor/`, `env/*.html`.
- `figures/runner.py`, `figures/rc/*`, `figures/heavy.json|interact.json|timeouts.json`.
- Ядра 03/07/12/15 и П1–П2; `docs/decisions/0001…0046`; ADR 0034/0036 не переписываются.
- Реализация решений ADR: шрифты (VIS-02), архетипы (VIS-03), типоразмеры в ноутбуках, слайды (VIS-09),
  удаление дублей (VIS-05/08). Новых зависимостей нет.

**Разрешённые пути изменений** (этот же список — тело VIS-24):
`design/tokens.json`, `design/build_tokens.py`, `env/css/app.css`, `env/js/plotly-theme.js`, `site/extra.css`,
`figures/style/dark.mplstyle`, `figures/style/light.mplstyle`, `figures/palette.py`, `figures/restyle.py`,
`figures/fix_dark_svg.py`, `figures/restyle_gif.py`, `figures/build.py`, `figures/<slug>/manifest.json` (24),
`docs/decisions/0047-*.md`, `specs/VIS-01.md`, `tests/test_VIS01.py`, `tests/fixtures/vis-01-*.json`,
`tests/test_ENV01.py`, `tests/README.md`, `reports/{coder,tester,reviewer}-VIS-01.md`,
`reports/cycles/VIS-01-*.json`; `IMPROVEMENT-BACKLOG.md` и `docs/PROGRESS.md` — только форман.

## Требуемый результат

### Т.1. `design/tokens.json` — схема (обязательные ключи, порядок ключей = порядок вывода)
```json
{ "version": 1,
  "themes": { "light": { "<имя без -->": "<значение-строка>", "...": "30 имён" },
              "dark":  { "...": "те же 30 имён" } },
  "color-scheme": { "light": "light", "dark": "dark" },
  "system": "dark",
  "figure": { "light": { "text": "#262626", "axes-edge": "#cccccc", "tick": "#262626",
                         "grid": "#cccccc", "face": "#ffffff",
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
  `selection-text: var(--text)`); `system: dark` — дубль `@media` равен тёмной теме.
- Комментарии внутри блоков (ENV-32/44/66, их читают `tests/test_ENV44.py`, `tests/test_ENV51.py`) остаются
  в `app.css` как есть: генератор меняет только значение в строке `--имя: значение;`, остальное не трогает.
- `figure.light` — фактический светлый стиль корпуса (seaborn `whitegrid`, `font_scale=1.1`); значения равны
  `sns.axes_style("whitegrid")` в закреплённом окружении (seaborn 0.13.2).
- `roles.mplstyle.dark`, `roles.plotly.dark` задаются кодером по тому же принципу: значение — имя токена `themes.dark`.
- Изменение токенов: правка `tokens.json` → `python design/build_tokens.py` → коммит сгенерированных файлов.

### Т.2. ADR 0047 — черновик на утверждение заказчиком (`docs/decisions/0047-visual-language.md`)
Статус в шапке: «черновик — на утверждение заказчиком». Разделы: Контекст · Решение (D1–D7) · Альтернативы ·
Последствия · Инварианты · Риски · Что НЕ решается · Открытые вопросы · История ревизий.
- **D1 Токены.** `tokens.json` — источник; потребители — по §Т.1; команда проверки; правило: литерал палитры вне
  токенов — дефект (VIS-2).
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
- **D5 Каналы рендера — решение по ENV-58:** статические фигуры — SVG-пары light/dark из одного прогона (ADR 0036 D2);
  PNG — только `heavy.json` и кадры сверх `svg_call_mb`; интерактив — предрасчитанные кадры (ENV-21) и plotly-кадры
  (ADR 0040); HTML в sandboxed-iframe (`html-output.css`, палитра через `HTML_OUT_VARS`) — для статики/анимации
  без JS; JS-рендер из данных — не основной канал: только при готовой спецификации без вычислений на клиенте
  (ENV-2) и когда кадры не укладываются в бюджет; ENV-178 закрывается отчётом VIS-05, ENV-179 — VIS-05/08;
  base64 (13) и GIF — VIS-08.
- **D6 Поправка ENV-20 п. 4** (решение заказчика 2026-12-17): `presenter.html`/`audience.html` возвращаются в
  интерфейс как режим «Вести» в составе презентационного режима (VIS-09); до его реализации — скрыты, ENV-84 в силе.
- **D7 Порядок перевыгонки:** VIS-01 (переклей без прогона, §Р.1) → VIS-02b (полная, смена шрифта, ≈3–4 ч по
  ENV-21 п. 7, блоками, манифесты один раз) → VIS-06 (пилот 06/07/09) → VIS-08 (пакеты) вместе с ENV-59.
- Число в ADR допустимо только со ссылкой на источник (`reviews/visual-style/…` с параграфом, ADR, бэклог, отчёт)
  или с пометкой «оценка» в том же абзаце.

### Т.3. Правила генератора `design/build_tokens.py`
- Stdlib; команды: без флагов — запись; `--check` — ничего не пишет, rc=1 и список `файл: что разошлось`.
- UTF-8 без BOM; переводы строк — как в текущем файле, новые файлы — LF. Идемпотентен.
- `app.css`: in-place, как `fix_dark_svg.py`: в каждом из трёх блоков (селекторы `:root, :root[data-theme="light"]`,
  `:root[data-theme="dark"]`, `:root:not([data-theme="light"]):not([data-theme="dark"])` внутри
  `@media (prefers-color-scheme: dark)`) каждая строка `--имя: значение;` приводится к значению токена; прочие
  строки не трогаются. Строки файла начиная с `:root,` — байт-равны `dace30a`. Шапка-комментарий (до `:root,`)
  может быть переписана: источник — `design/tokens.json`, команда проверки.
- `plotly-theme.js`: регион между `// @tokens:begin` и `// @tokens:end` (строки 5–53: `PLOTLY_THEME_LIGHT`,
  `PLOTLY_THEME_DARK`, `TEXT_COLOR`) — вывод генератора; вне региона файл байт-равен `dace30a`.
- `dark.mplstyle` — целиком вывод генератора, байт-равен `dace30a`; `light.mplstyle` — аналогичный формат.
- `figures/palette.py` — целиком: `DARK_TEXT, DARK_MUTED, DARK_BORDER, DARK_PLATE, DARK_BG` (из `themes.dark`
  через `roles.figure.dark`), `THEME_TEXT = figure.light.text`, `LIGHT_FILLS = figure.light.plate-fills`.
- `site/extra.css`: строка `background: #ffffff; /* @token: figure-bg */` (было `#fff` — тот же цвет).

### Т.4. Потребители Python
`restyle.py`, `fix_dark_svg.py`, `restyle_gif.py` загружают палитру из `figures/palette.py` по пути
`Path(__file__).with_name("palette.py")` через `importlib` (надёжно и в `runner.py` — Docker монтирует репозиторий
в `/work`, и в тестах, грузящих модуль по файлу). Имена констант остаются атрибутами модулей (их читают
`tests/test_ENV28.py`, `tests/test_ENV46.py`): `restyle.DARK_*`, `fix_dark_svg.DARK_TEXT/DARK_PLATE/THEME_TEXT/LIGHT_FILLS`,
`restyle_gif.DARK_TEXT/DARK_BG`. Тела функций не меняются.

## Критерии приёмки
1. `python design/build_tokens.py --check` → rc=0; повторная запись не меняет ни байта.
2. `env/css/app.css` начиная со строки `:root,` и `env/js/plotly-theme.js` вне маркер-региона байт-равны `dace30a`.
3. `figures/style/dark.mplstyle` байт-равен `dace30a`; `figures/style/light.mplstyle` существует, его 7 значений
   равны `sns.axes_style("whitegrid")` в `.venv-tests` (`face` → `white` = `#ffffff`).
4. В `restyle.py`, `fix_dark_svg.py`, `restyle_gif.py` нет литералов палитры; константы-атрибуты равны токенам.
5. `figures/build.py`: отличие от `dace30a` — только добавление `figures/palette.py` в `TOOL_FILES`.
6. Все 24 манифеста актуальны по `tool_sha256`; `figures/build.py --lesson <slug> --verify` → OK (docker).
7. ADR 0047 содержит D1–D7, статус черновика, альтернативы A/B с рекомендацией; числа — по правилу §Т.2.
8. Тесты VIS-1…VIS-3, VIS-22…VIS-24 написаны и зелёные; ENV-06/10/13/20/28/32/44/46/51/58 зелёные без правок.
9. Диф `dace30a..HEAD` не выходит за «Разрешённые пути»; `python site/build_site.py` без ошибок.
10. Коммит один: `VIS-01: ADR 0047 (черновик), design/tokens.json, генераторы токенов`.

## Инварианты для тестов
Команда тестера (Windows, воркдрево `vis-01-visual-language`, база `dace30a`):
`.venv-tests\Scripts\python.exe -m pytest tests/test_VIS01.py -q`, затем быстрый набор `-m "not slow"`.

- **VIS-1** — сгенерированные части файлов байт-равны выводу генератора из `tokens.json`.
  - Уровень: исполняемость + структурный.
  - Проверка: для каждого F из {`app.css` (три блока), `plotly-theme.js` (регион), `dark.mplstyle`,
    `light.mplstyle`, `palette.py`, `extra.css` (строки `@token`)} вызвать функцию рендера `design/build_tokens.py`
    (импорт по пути) и сравнить с файлом; `--check` через `subprocess` → rc=0.
  - Детектор: во временном каталоге копия репозитория меняется в одном значении (`--bg` light) → `--check` rc=1,
    вывод называет `env/css/app.css` и `bg`.
- **VIS-2** — вне токенов нет литералов палитры в `env/js/*.js`, `figures/*.py`, `figures/style/*`, `site/extra.css`.
  - Уровень: структурный. Литерал цвета = `#rgb/#rrggbb/#rrggbbaa`, `rgb(`/`rgba(`, имена `white|black`.
  - Не считаются: генерируемые файлы/регионы VIS-1 и закрытый список исключений — детекторы ахроматики данных:
    `plotly-theme.js`: `BLACKS`, `WHITES`, `'rgba(0,0,0,0)'`; `fix_dark_svg.py`: `_NAMED`, аргумент `"#000000"`
    в `is_role_dark`; `restyle.py`: `"black"` в `_is_black`. Python разбирать через `ast` (без docstring).
  - Детектор: временный файл с `'#e8eaed'` вне исключений → нарушение называет файл, строку, литерал.
- **VIS-3** — палитра `app.css` (обе темы + дубль) сохранена.
  - Уровень: контентный. Фикстура `tests/fixtures/vis-01-app-css-baseline.json` — упорядоченные пары
    (имя, значение) трёх блоков, полученные разбором `git show dace30a:env/css/app.css`; тест сверяет фикстуру
    с этим разбором (нет объекта — skip с причиной), текущий `app.css` — с фикстурой, `themes.light/dark` —
    с фикстурой, `themes.dark` — с дублем. Ожидание: 30/30/30 пар, 0 расхождений; `palette.data` — 4 цвета
    присутствуют в коде ноутбуков (вывод скрипта спеки: 18/18/17/16 ноутбуков из 24).
- **VIS-22** — ADR 0047 — черновик с полным набором решений.
  - Уровень: структурный + контентный. Файл есть; в первых 5 строках есть «черновик» и «утвержден» (корень);
    есть заголовки D1–D7; текст содержит: `tokens.json`; `Inter`, `JetBrains Mono`, `OFL`, `системн`; `1×3`, `1×2`,
    `квадрат`; `H0`, `H1`, `порог`, `цель`, `плохо`; `SVG`, `кадры`, `plotly`, `iframe`, `ENV-58`; `ENV-20`,
    `2026-12-17`; `VIS-02b`, `VIS-06`, `VIS-08`; `Открытые вопросы`.
  - Числа с единицами (px, МБ, ч, %) — в абзаце со ссылкой-источником (`reviews/`, `ADR`, `ENV-`, `VIS-`) или словом «оценка».
- **VIS-23** — переклей манифестов законен: инструмент даёт тот же результат.
  - Уровень: структурный + исполняемость. (а) 24 слага: `manifest.tool_sha256 == figures/build.py::_env_hashes(занятие)[2]`.
    (б) `cache_key == _cache_key(nb, req, tool, docker_id)` — без docker skip с причиной. (в) `restyle.DARK_TEXT/MUTED/BORDER/PLATE`,
    `fix_dark_svg.DARK_TEXT/DARK_PLATE`, `fix_dark_svg.THEME_TEXT`, `restyle_gif.DARK_TEXT/DARK_BG` равны
    `themes.dark.text/muted/border/bg-soft` и `figure.light.text`. (г) `reports/coder-VIS-01.md` содержит
    доказательство §Р.1: число пар l06 до/после равно числу записей `figures` манифеста l06 и «расхождений: 0».
- **VIS-24** — границы задачи. Уровень: структурный. `git diff --name-only dace30a HEAD` ⊆ «Разрешённые пути»;
  в диффе нет `*.ipynb`, `site/build_site.py`, `env/build.py`, `figures/runner.py`, `figures/rc/*`,
  `env/css/html-output.css` и файлов фигур `figures/<slug>/*.{svg,png,gif}`.

## Математическая корректность
Задача математику не меняет; формул и утверждений в материалах не добавляет. Числа в ADR 0047 — только из
перепроверенных источников. Перепроверка черновиков (скрипт — `json.loads` по 24 ноутбукам, код в отчёте тестера):
- Подтверждено: 24 ноутбука; `interact` 33; plotly 13; `set_theme`/`set_style` — 21 code-ячейка (infra-audit: 18 + 3);
  палитра данных `#4C72B0/#C44E52/#55A868/#7F7F7F` — в 18/18/17/16 ноутбуках, `#DD8452` — 7, `#8172B3` — 5.
- Дефекты разбора inventory §6 (в ADR не переносить): «`set_theme` только в l05/l07/l08/l17» и «`rcParams` в 4» —
  неверно (21 ячейка); «18 из 33» пар «статика + interact» — эвристика, бэклог говорит «15 из 33» (решает VIS-05);
  «7 GIF» markdown-regex не подтвердил формат вставки — уточнить в VIS-08; «113 figsize» — не перепроверялось,
  VIS-01 не использует. «≈0,5 МБ» шрифтов — оценка.

## План изменений
0. `git status` чист; база `dace30a`; копия `figures/l06/manifest.json` в `%TEMP%`.
1. `design/tokens.json` (значения — перенос `app.css`, `dark.mplstyle`, литералов трёх модулей) → `design/build_tokens.py`
   → прогон; проверить: `app.css`, `plotly-theme.js` вне региона, `dark.mplstyle` байт-равны базе; `--check` rc=0.
2. `palette.py` → `restyle.py`, `fix_dark_svg.py`, `restyle_gif.py` (импорта по файлу), `extra.css`, `build.py` (`TOOL_FILES`).
   Проверка: `pytest tests/test_ENV28.py tests/test_ENV46.py tests/test_ENV06.py -q` без правок тестов.
3. **Р.1 — доказательство эквивалентности:** `python figures/build.py --lesson 06 --force` (docker); sha256 всех
   `light`/`dark` файлов l06 == значениям в копии манифеста (0 расхождений). Иначе — стоп, эскалация форману.
4. Переклей остальных 23 манифестов: `fix_dark_svg.rekey_manifest(slug)`; `--verify` OK для 24.
5. ADR 0047 по §Т.2. 6. Тесты, фикстура, `ALLOWED_RX`, `tests/README.md`. 7. Сборка сайта; быстрый набор.

## Риски и как их снять
- **Р.1 STALE-манифесты.** `restyle.py` входит в `TOOL_FILES`: после правки `tool_sha256` меняется у всех занятий.
  Переклей законен только потому, что константы не изменились (VIS-3, VIS-23в) и доказан прогон l06 (VIS-23г).
  Docker недоступен → не переклеивать вручную, эскалация (бэклог-статус «ждёт прогона»).
- ~15 тестовых модулей парсят `app.css` по селекторам и комментариям (ENV-32/44/51) → in-place без изменения байтов.
- `runner.py` делает `import restyle` внутри контейнера → палитра по `__file__`, проверяется шагом 3.
- `extra.css` меняет байты (`#fff` → `#ffffff`) — цвет тот же; `test_Q10.FORBIDDEN_EXACT` — список задачи Q10,
  не запрет для VIS.
- Формат вывода генератора расходится с файлами → `--check` красный, чинится генератором, а не файлом.
- ADR принят заказчиком с правками → правки отдельной задачей/ревизией ADR, спека VIS-02 не стартует до утверждения.

## Документация
- `docs/decisions/0047-visual-language.md` — черновик (см. §Т.2); после утверждения статус меняет форман.
- `docs/PROGRESS.md`: VIS-01 done, переклей манифестов (24, без прогона), доказательство l06, решения заказчика
  по ADR (типографика A/B) — «ждёт». `IMPROVEMENT-BACKLOG.md`: статус VIS-01; в ENV-20 п. 4 — ссылка
  «поправлен ADR 0047 D6 (2026-12-17)». `tests/README.md`: строка `test_VIS01.py` (инварианты, команда).
- `ALLOWED_RX` (`tests/test_ENV01.py`), только отсутствующие: `^design/`, `^figures/palette\.py$`, `^figures/style/`,
  `^figures/(restyle|restyle_gif|fix_dark_svg|build)\.py$`, `^figures/(l\d\d|p\d)/manifest\.json$`,
  `^docs/decisions/0047-.*\.md$`, `^specs/VIS-01\.md$`, `^tests/test_VIS01\.py$`, `^tests/fixtures/vis-01-.*\.json$`,
  `^reports/(coder|tester|reviewer)-VIS-01\.md$`, `^reports/cycles/VIS-01-.*\.json$` (`^env/` уже есть).
