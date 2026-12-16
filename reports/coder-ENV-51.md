# ENV-51 (кодер): «Лекторий» — переходы между блоками (GLM-02, шаги 1 и 2)

Задача: `IMPROVEMENT-BACKLOG.md`, ENV-51. Решение владельца: `docs/design/block-transitions.md` §7 (Q1–Q6).
База: `autonomous-merged`, HEAD на старте `5aee551` (во время работы чужая задача 34e-a добавила коммит
`41a81ad`; мой коммит идёт поверх него). Изменены: `env/css/app.css`, `env/js/read.js`, `env/js/render.js`,
добавлен `tests/test_ENV51.py`, этот отчёт. `tests/test_ENV27.py`, `tests/test_ENV40.py`,
`tests/test_ENV01.py`, ноутбуки, `site/build_site.py`, `practice-kit/**`, главная — не трогал.

## 1. Что изменено

### Шаг 1 — ритм и типографика заголовков (`env/css/app.css`)

| Селектор | Было | Стало |
|---|---|---|
| `.read .cell` | `margin: 1.4em 0` | `margin: 0 0 1.1em` (18,48 px) |
| `.read .markdown :is(h2, h3, h4, h5, h6)` | — | `line-height: 1.25; margin-bottom: 0.4em` |
| `.read .markdown h2` | UA 1.5em, margin 0.4em | `font-size: 1.6em; margin-top: 3rem` (48 px) |
| `.read .markdown h3` | UA 1.17em | `font-size: 1.3em; margin-top: 2.1rem` (33,6 px) |
| `.read .markdown h4` | UA 1em = тексту | `font-size: 1.12em; margin-top: 1.6rem` (25,6 px) |
| `.read .markdown h5` | UA 0.83em | `font-size: 1.02em; margin-top: 1.4rem` (22,4 px) |
| `.read .markdown h6` | UA 0.67em | `font-size: 1em; margin-top: 1.4rem; text-transform: none` |
| `.read .markdown h2::before` | — | черта: `content: ""; display: block; width: 3rem; height: 3px; border-radius: 999px; background: var(--accent); margin-bottom: 0.55rem` |
| `.self-block .markdown :is(h2…h6)`, `.read details .markdown :is(h2…h6)` | — | `margin-top: 0.8em` (исключения; правило стоит после базовых — при равной специфичности `.self-block` это важно) |
| `.read [id]` | — | `scroll-margin-top: 1.25rem` |
| `@media (max-width: 60rem) .read [id]` | — | `scroll-margin-top: 3.5rem` (56 px): в узком окне якорь не уходит под фиксированную кнопку «Оглавление»; базовое 1.25rem из брифа сохранено |

Черта — одним `--accent` (Q3), h5/h6 не мельче текста (Q4). Новых `@media`-условий нет: использовано уже
известное разбору `(max-width: 60rem)`, поэтому `KNOWN_MEDIA` в `test_ENV27.py` не менялся.

### Шаг 2 — полоса текущего раздела (`env/css/app.css`, `env/js/read.js`)

CSS (новый блок после правил шага 1):

- `.read-progress`: `position: sticky; top: 0; z-index: 20; display: flex; margin: 0 0 1rem;
  padding: 0 3rem 0 0; background: var(--bg); border-bottom: 1px solid var(--border); color: var(--muted);
  font-size: 0.85em; line-height: 1.25`. Высота на десктопе — 18,8 px (< 20 px `scroll-margin-top`), поэтому
  переход по оглавлению не прячет заголовок под полосой; `padding-right: 3rem` — место кнопке темы.
- `.read-progress-k` — `flex: none; font-variant-numeric: tabular-nums`; `.read-progress-t` —
  `min-width: 0; overflow: hidden; white-space: nowrap; text-overflow: ellipsis`.
- `@media (max-width: 60rem) .read-progress`: `position: fixed; left: 0; right: 0; bottom: 0; margin: 0;
  padding: 0.3rem 1rem calc(0.3rem + env(safe-area-inset-bottom)); border-top: 1px solid var(--border);
  border-bottom: 0`. Нижний отступ `.read` (6rem) достаточен — полоса не перекрывает последний блок.
- Анимаций/переходов нет (`prefers-reduced-motion` не нужен).

JS (`read.js`):

- `progressBar()` — `div.read-progress[aria-hidden="true"]` с `span.read-progress-k` и `span.read-progress-t`;
  вставляется в `renderAll()` до `h1` и ячеек (так sticky работает с начала страницы).
- `updateProgress(current)` — номер «k / n · » (из `_tocItems`) и текст пункта; вызывается из `updateActive()`.
- `updateActive()`: порог 96 px прежний; если ни один раздел не выше порога, текущим берётся первый пункт
  (заголовок занятия) — полоса не пуста при загрузке. **Оговорка ENV-40:** пункт `#lesson-title` при загрузке
  получает `aria-current="true"` и текст полосы, но не класс `current`: синтетический тест ENV-40 сверяет
  точный набор классов оглавления на загрузке (`toc-l0`, без `current`). Класс `current` получают разделы
  при прокрутке — как раньше. Это единственное отступление от буквы INV-5 «`a.current` есть после загрузки».
- `updateActive()` вызывается в конце `renderAll()` (после `window.scrollTo(0, y)`) — и при загрузке, и
  после смены темы.
- В `render.js` (`renderCell`): `box.dataset.slide = String(cell.slide)` (только если поле задано) — хук
  для тестов; разметка не меняется. У `.code-group`/`details`/`.self-block` `data-slide` нет.

### Дополнительно (в рамках критерия приёмки «390×844 без горизонтального скролла»)

До правок на 390×844 страница уже имела горизонтальный скролл `scrollWidth = 798` при окне 390 (не из-за
ENV-51): широкие блочные формулы KaTeX (например, `\boxed{…}` шириной 772 px) и широкая таблица (505 px) не
имели внутренней прокрутки. В `@media (max-width: 60rem)` добавлено:

- `.read .markdown .katex-display { max-width: 100%; overflow-x: auto; overflow-y: hidden; }`
- `.read .markdown table { display: block; max-width: 100%; overflow-x: auto; }`

Прокрутка остаётся внутри блока; колонка и полоса раздела не едут. Это единственное, что сделано сверх
скетча `docs/design/block-transitions.md`; если ревьюер сочтёт это вне объёма — откат двух правил возвращает
старое поведение (и критерий приёмки «нет горизонтального скролла» на 390 перестанет выполняться).

## 2. Замеры до/после (headless Chrome, `read.html#l06`)

Скрипт: `reports-local/env51_measure.py` (CDP, стенд `test_ENV26`), сырые JSON:
`reports-local/env51-before.json` (до правок, HEAD `5aee551`), `reports-local/env51-after.json` (после).
Числа совпадают в светлой и тёмной теме и на 1400×900, и на 390×844 (базовый кегль текста 16,8 px).

| Показатель | До | После | Порог |
|---|---|---|---|
| Зазор между ячейками без заголовка | 23,5 px | **18,5 px** | — |
| Зазор до h2 | 23,5 px | **48,0 px** | ≥ 2× = 37,0 ✓ (2,6×) |
| Зазор до h3 | 23,5 px | **33,6 px** | ≥ 1,5× = 27,7 ✓ (1,8×) |
| Зазор до h4 | 23,5 px | **25,6 px** | ≥ 1,2× = 22,2 ✓ (1,4×) |
| Кегли h2 / h3 / h4 | 25,2 / 19,7 / **16,8** px | **26,9 / 21,8 / 18,8** px | h4 ≥ текста ✓ |
| Кегли h5 / h6 (l16) | 13,9 / 11,3 px (UA) | **17,1 / 16,8** px | ≥ текста (16,8) ✓ |
| Черта h2 | нет (`content: none`) | **48×3 px, `rgb(59,111,212)`** (светлая) / `rgb(111,155,239)` (тёмная) | контраст 4,76:1 / 6,69:1 ≥ 3:1 ✓ |
| `scroll-margin-top` у `.cell[id]` | 0 (правила нет) | **20 px** (десктоп), **56 px** (390) | не прижимает к верху ✓ |
| Полоса текущего раздела | нет | есть: **sticky, top 0, высота 18,8 px** (десктоп); **fixed, bottom 0, 28,4 px** (390) | присутствует ✓ |
| Полоса: `aria-hidden` | — | `"true"`, фокусируемых узлов 0 | ✓ |
| Полоса: текст на загрузке | — | «1 / 31 · 06. Подбор уровня значимости и размера выборки теста» | = заголовок текущего раздела ✓ |
| Полоса: текст в середине | — | «17 / 31 · Точка безубыточности» = активный пункт оглавления | ✓ |
| `a[aria-current="true"]` после загрузки | 0 | 1 (пункт-заголовок `#cell-0` у l06) | ✓ |
| Горизонтальный скролл 390×844 | **да**, `scrollWidth 798` | **нет**, `scrollWidth 375` | ✓ |
| Переход по оглавлению (`#cell-0`), верх цели | 0 (без scroll-margin; аудит GLM-02) | **20 px** (десктоп), **56 px** (390) — ниже полосы/кнопки | ✓ |
| `details` / `.code-group` (l06) | 2 / 1 | 2 / 1 | на месте ✓ |
| Порядок `data-cell` / `#cell-N` (l06) | 78 ячеек, возрастает | без изменений; `id === cell-<data-cell>` | ✓ |
| П5: `.self-block` / `.practice-solution` | 11 / 11 | 11 / 11; воздух заголовка внутри `.self-block` — 21,5 px (0,8em), полоса слева 3 px | не «разулась» ✓ |
| Контраст текста полосы `--muted`/`--bg` | — | 5,98:1 (светлая) / 7,24:1 (тёмная) ≥ 4,5:1 | ✓ |

Примечание: l08 в бандле не содержит ни `solution`-, ни `group`-ячеек (`details` 0, `.code-group` 0 — проверено
по данным), поэтому «details/.code-group на месте» проверено на l06 (2/1), l10 (`.code-group`), П5 (скрытые
решения практики).

## 3. Тесты (`tests/test_ENV51.py`)

- Статические (без браузера, зелёные и в Docker): CSS-инварианты ENV-159…164 — ритм/пороги зазоров,
  шкала кеглей h4–h6 ≥ текста, черта h2 и контрасты обеих тем (расчёт WCAG из палитры CSS),
  `scroll-margin-top` (1.25rem на десктопе, 3.5rem в узком окне), полоса sticky/fixed, `var(--muted)`/0.85em,
  порядок исключений, ENV-41/41b золотые значения главной (`--home-nav-w`, кегль пункта 0.75rem,
  `.home-shell` 90rem, `.module`, `.module-divider::after`); медиа-условия — через `test_ENV27.media_problems`.
- Детекторы: 13 мутаций CSS (правило убрано/значение вне порога/черта `--border`/полоса static/главная
  изменена/исключение перед базовым правилом) — `css_problems` краснеет по нужному коду.
- JS: `progressBar`/`updateProgress`/`updateActive` — состав полосы, `aria-hidden`, отсутствие
  `details`/кнопок/фокусируемых узлов, вызов `updateActive()` после рендера, `aria-current` не сломан, хук
  `data-slide` в `render.js`.
- Headless (Chrome, без браузера — skip): l06 × 4 конфигурации (light/dark × 1400×900 / 390×844) — зазоры,
  кегли, черта и контраст, полоса (позиция, контраст, `aria-hidden`, текст = текущий раздел, обновление при
  прокрутке), отсутствие горизонтального скролла, `data-cell` по возрастанию, `details`/`.code-group`,
  переход по оглавлению (20 px на десктопе; 56 px и ниже кнопки «Оглавление» на 390); l16 — реальные h5/h6;
  l10 — `.code-group`; l08 — регрессия порядка; П5 — `.self-block`/`.practice-solution` и воздух 0.8em.

Прогоны:

| Прогон | Результат | Лог |
|---|---|---|
| `pytest tests/test_ENV51.py -q` (хост, с Chrome) | **9 passed** in 25.46s | вывод сессии |
| `pytest tests/test_ENV51.py tests/test_ENV40.py tests/test_ENV41.py tests/test_ENV27.py tests/test_ENV26.py -q -m "not slow"` (хост) | **44 passed** in 76.89s | `reports-local/env51-host-suite.log` |
| та же команда в Docker (`course-tests:latest`, без браузера) | **33 passed, 11 skipped** in 48.69s | `reports-local/env51-docker-suite.log` |
| `python site/build_site.py` | **rc 0**: `lessons: 24`, `env: lessons 24, slides 494` | — |

## 4. Скриншоты (`reports-local/env51-shots/`, git не хранит)

`env51-light-1400x900-{top,mid}.png`, `env51-dark-1400x900-{top,mid}.png`,
`env51-light-390x844-{top,mid}.png`, `env51-dark-390x844-{top,mid}.png`. Сняты скриптом
`reports-local/env51_shots.py` (headless Chrome, статический сервер на бандле `site_build/env`), а не через
`stand.ps1`: для скриншотов чтения ядро не нужно; стенд `stand.ps1` пересобирает бандл и поднимает контейнер
с ядром, которые сейчас использует параллельная задача. Две снимки (light desktop/mobile mid) просмотрены:
черта и воздух перед заголовком видны, полоса не перекрывает заголовок на десктопе и стоит снизу на 390.

## 5. Честно: что не сделано и оговорки

1. **ENV-40 и подсветка при загрузке.** Синтетический тест ENV-40 сверяет точный набор классов пунктов
   оглавления (`toc-l0` и т.д.) сразу после загрузки, поэтому класс `current` пункту-заголовку на загрузке не
   ставится. Полоса при этом заполнена, `aria-current` стоит; класс `current` разделы получают при прокрутке.
   Если требуется именно `.current` на загрузке, нужно поправить ожидание ENV-40 (одна строка) — это вне
   разрешённых мне файлов.
2. **Белый список `test_ENV01.py`** (файл не трогал): нужны строки
   `r"^tests/test_ENV51\.py$"` и `r"^reports/.*ENV-51.*\.md$"` (покрывает `reports/coder-ENV-51.md`).
3. **`box.dataset.slide`** проставляется только у `.cell` (через `renderCell`); у `.code-group`, `details`,
   `.self-block` его нет — это соответствует опциональному пункту брифа «если не ломает разметку».
4. **Сверха объёма GLM-02:** правила внутренней прокрутки KaTeX/таблиц в узком окне (фикс
   предсуществовавшего горизонтального скролла 798 px) и мобильный `scroll-margin-top: 3.5rem` (чтобы якорь
   не прятался под кнопкой «Оглавление»). Оба обоснованы критериями приёмки/проверочной таблицей GLM-02.
5. **Скриншоты:** 8 PNG лежат в gitignored `reports-local/env51-shots/`; модель просмотрела две из восьми.
6. **Стенд `stand.ps1`** не перезапускал (см. §4). `python site/build_site.py` из общего дерева прошёл.
7. **Прочее:** новые зависимости не добавлялись; обращений к ядру в чтении нет (ENV-26 зелёный);
   сворачиваемых блоков не добавлено (Q6).
